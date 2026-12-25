#!/usr/bin/env python3
"""
Fotos de estudo do túnel da casa (Config.Tunnel): o alçapão do salão com o Doutor Tatu e a viagem no carrinho (Shared/TunnelLook e TunnelPose).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/tunel.py mapa.json <pasta> [segundo ...] [--estado=cavando|parado|pronta|completa|escondido] [--parada=2] [--obra=0.5] [--embarque]
        [--nivel=3] [--cam=x,y,z:x,y,z[:lente]] [--pessoa=x,z] [--tamanho=960x540] [--colunas=2] [--nome=saida] [--blocos] [--limpo] [--folha=mapa.png]
        o alçapão (a câmera no quadro dele; a obra e a parada são o que está escrito e o tamanho do monte; folha = o desenho do TunnelMap.Paper)
    python3 avenida/tools/preview/tunel.py mapa.json <pasta> [segundo ...] --viagem [--ouro] [--parada=2] ...      a cena da viagem
--blocos = as peças simples do TunnelLook mesmo com o modelo pronto. É ESTUDO DE COMPOSIÇÃO: o boneco é de peças redondas (no jogo é o avatar de quem
joga) e a luz é a da prévia. A prova é no Roblox.
"""
import base64
import json
import math
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import casa  # noqa: E402
import mala  # noqa: E402
import roubo  # noqa: E402

HERE, ROOT, mul, place = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place
NAMES = ("Alcapao", "DoutorTatu", "Carrinho", "CarrinhoOuro", "TunelTrecho", "MapaLinhas")
STATES = dict(cavando=dict(Digging=True, Level=1), parado=dict(Digging=False, Level=2), pronta=dict(Digging=False, News=True, Level=2), completa=dict(Digging=False, Full=True, Level=6), escondido=dict(Digging=False, Hidden=True, Level=2), novo=dict(Digging=False, Level=0))
CREAM, OPEN, GOLD = 0xFFF1D6, 0x8CF59A, 0xFFE27A


def stops():
    """A cor de cada parada, no TunnelRules."""
    with open(os.path.join(ROOT, "avenida/src/ReplicatedStorage/Shared/TunnelRules.luau"), encoding="utf-8") as f:
        found = re.search(r"TunnelRules\.Color = \{([^}]*)\}", f.read())
    return [int(v, 16) for v in re.findall(r"0x([0-9A-Fa-f]{6})", found.group(1))] if found else [0xFFFFFF] * 6


def made():
    path = os.path.join(os.environ.get("AVENIDA_MODELS_DIR") or casa.OUT, "models.json")
    with open(path, encoding="utf-8") as f:
        rows = {m["name"]: m for m in json.load(f)}
    return {n: [b - a for a, b in zip(rows[n]["min"], rows[n]["max"])] + [(a + b) / 2 for a, b in zip(rows[n]["min"], rows[n]["max"])] for n in NAMES if n in rows}


def written(frame, spot, text, color, under=False):
    """Um escrito virado para +Z do quadro (a placa), ou na face de baixo da tampa (under)."""
    x, y, z, w, h = spot
    at = mul(frame, place(x, y - 0.03, z) if under else place(x, y, z + 0.05))
    up = [at[5], at[8], at[11]] if under else [at[4], at[7], at[10]]
    return dict(c=at[:3], u=[at[3], at[6], at[9]], v=up, w=w * 0.94, h=h * 0.88, text=text, color=color, font=32)


def clock(seconds):
    s = int(seconds)
    return "%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60) if s >= 3600 else "%d:%02d" % (s // 60, s % 60)


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, times = os.path.abspath(args[0]), os.path.abspath(args[1]), [float(v) for v in args[2:]] or [1.2]
    os.makedirs(out, exist_ok=True)
    level, size = int(opts.get("nivel", 3)), opts.get("tamanho", "960x540")
    w, h = map(int, size.split("x"))
    ride, stop = "viagem" in opts, int(opts.get("parada", 2))
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    boxes = {} if "blocos" in opts else made()
    name = opts.get("estado", "cavando")
    state = dict(STATES[name], Share=float(opts.get("obra", 0.5)))
    ask = dict(mode="viagem" if ride else "salao", times=times, made=list(boxes), boxes=boxes, state=state, depart="embarque" in opts, level=level, gold="ouro" in opts, less="menos" in opts, aspect=w / h, stop=stop)
    if "pessoa" in opts:
        ask["look"] = [float(v) for v in opts["pessoa"].split(",")]
    with tempfile.TemporaryDirectory() as tmp:
        hall = abertura.lune("casa", dict(kind="Own", time=1.1, first=True, **{"from": [2.4, 7.5]}, back=12.5, level=level, neon=casa.neon(level), times=[0], w=w, h=h, locks=0), tmp)
        data = abertura.lune("tunel", ask, tmp)
        T = hall["fixed"]["layout"]["Tunnel"]
        bench = place(T["X"], 0, T["Z"], 0, T["Yaw"])
        world = casa.scene_of(base, hall, dict(level=level, kind="Own", model=True))
        lamps, world["lights"] = world["lights"], []
        colors, texts, signed = stops(), [], False
        frames = []
        for row in data["rows"]:
            if row.get("cam"):
                c = mul(bench, row["cam"])
                cam = [*c[:3], *[c[i] - c[5 + 3 * i] * 10 for i in range(3)], row["fov"], math.degrees(math.asin(max(-1, min(1, c[6]))))]
            else:
                c = opts.get("cam", "-3.2,5.4,9.6:-0.1,1.5,-0.2:46").split(":")
                p, q = mul(bench, place(*(float(v) for v in c[0].split(","))))[:3], mul(bench, place(*(float(v) for v in c[1].split(","))))[:3]
                cam = [*p, *q, float(c[2]) if len(c) > 2 else 60, 0]
            row.setdefault("shafts", [])
            frames.append(mala.frame_of(row, hall, level, True, sizes, bench, cam, boxes, [] if row.get("alone") else lamps))
            if row.get("alone"):  # dentro do túnel não há salão
                frames[-1]["alone"] = True
        if not ride:
            digging = state["Digging"]
            count = clock(1741) if digging else mala.say({"pronta": "TUNNEL_SIGN_DONE", "completa": "TUNNEL_FULL"}.get(name, "TUNNEL_SIGN_JOB"))
            tone = colors[stop - 1] if digging else {"pronta": OPEN, "completa": GOLD}.get(name, CREAM)
            sx, sy, sz, sw, sh = data["sign"]
            texts = [written(bench, [sx, sy + sh * 0.27, sz, sw * 0.88, sh * 0.32], mala.say("TUNNEL_SIGN_NAME"), 0x2B2D48), written(bench, [sx, sy - sh * 0.18, sz, sw * 0.86, sh * 0.4], count, tone)]
            if digging:
                lid = mul(bench, data["rows"][0]["lid"])
                ux, uy, uz, uw, uh = data["under"]
                for f in frames:
                    f["parts"].append(abertura.part(5, mul(lid, place(ux, uy, uz)), (uw, 0.06, uh), "FFC634", radius=0.03))
                    f["parts"].append(abertura.part(5, mul(lid, place(ux, uy - 0.02, uz)), (uw - 0.16, 0.06, uh - 0.16), "1D2140", radius=0.03))
                texts += [written(lid, [ux, uy - 0.03, uz + uh * 0.27, uw * 0.84, uh * 0.24], mala.say("TUNNEL_STOP_%d" % stop), colors[stop - 1], True),
                          written(lid, [ux, uy - 0.03, uz - uh * 0.12, uw * 0.86, uh * 0.46], count, CREAM, True)]
        if "folha" in opts:
            with open(opts["folha"], "rb") as f:
                picture = "data:image/png;base64," + base64.b64encode(f.read()).decode()
            texts.append(dict(written(mul(bench, data["map"]), [0, 0, 0.1 * data["mapScale"], 3.72 * data["mapScale"] / 0.94, 2.2 * data["mapScale"] / 0.88], "", 0), img=picture))
        for row in data["rows"]:
            if row.get("sign") and not signed:
                signed = True
                texts.append(written(mul(bench, row["sign"]), [0, 0, 0, 4.4, 0.86], mala.say("TUNNEL_STOP_%d" % stop), 0xFFFFFF))
        world["texts"] = [*world.get("texts", []), *texts]
        most = max(len(f["lights"]) for f in frames)
        for f in frames:
            f["lights"] += [[0, -50, 0, 0, 1, 0]] * (most - len(f["lights"]))
        cena, filme, shots = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json"), os.path.join(tmp, "q")
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(world, f)
        spot = mul(bench, place(-4, 9, 9))
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=spot[:3], target=mul(bench, place(0, 0, 0))[:3], zone=1), frames=frames), f)
        parts = min(int(opts.get("partes", 2)), len(frames))
        with roubo.turn():
            runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, "--clock=" + str(hall["world"]["Clock"]), "--filme=%s:%d/%d" % (filme, i, parts)],
                                     cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(parts)]
            for r in runs:
                text = r.communicate()[0]
                if r.returncode or "erro" in text.lower():
                    print(text[-900:])
        names = sorted(os.listdir(shots))
        assert len(names) == len(frames), (len(names), len(frames))
        cols = min(int(opts.get("colunas", 2)), len(names))
        rows = (len(names) + cols - 1) // cols
        big = Image.new("RGB", (cols * w, rows * h))
        for i, (n, r) in enumerate(zip(names, data["rows"])):
            im = Image.open(os.path.join(shots, n)).convert("RGB")
            if "limpo" not in opts:
                ImageDraw.Draw(im).text((14, 8), "%.2f s" % r["t"], fill="white", stroke_width=4, stroke_fill="black", font=ImageFont.truetype(abertura.FONT, h // 14))
            if ride and r.get("glare"):
                im = Image.blend(im, Image.new("RGB", im.size, (255, 242, 216)), min(0.9, r["glare"]))
            big.paste(im, ((i % cols) * w, (i // cols) * h))
        big.thumbnail((2400, 2400))
        target = os.path.join(out, opts.get("nome", ("viagem" if ride else name)) + ".jpg")
        big.save(target, quality=90)
        print(target)


if __name__ == "__main__":
    main(sys.argv[1:])
