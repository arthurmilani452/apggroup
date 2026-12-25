#!/usr/bin/env python3
"""
Fotos e filme de estudo da oficina do Zé Gazua (a bancada das malas trancadas, dentro de casa) e das cenas de abrir (Shared/MalaPose e MalaActs).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/mala.py mapa.json <pasta> [--nivel=2] [--malas=Rara,Lendaria*,-] [--achados=PatoReal,...] [--servicos=Ouvir,Gazua,Martelo]
        [--cam=x,y,z:x,y,z[:lente]] [--pessoa=x,z] [--ouro] [--tamanho=960x540] [--blocos]     a bancada (um serviço por foto; * = destrancada, - = vaga, Rara:6130 = faltam
        6130 segundos; a câmera no frame da bancada)
    python3 avenida/tools/preview/mala.py mapa.json <pasta> <Comum|Rara|Epica|Lendaria> [segundo ...] [--lugar=2] [--achado=CoxinhaDeDiamante] [--colunas=4]
        [--valor=12400] [--menos] [--leve] [--tarja] [--filme] [--fps=24] [--trecho=a:b] [--partes=3]      a cena de abrir: a folha dos instantes, ou o filme com os sons do jogo
A do amanhã é Amanha/<achado> (o vulto na janela e a plaquinha com o nome); a quarta de --malas é a que espera na cabeça do Zé: --malas=Comum,Rara,Epica,Amanha/PatoReal
--blocos = as peças simples do MalaLook mesmo com o modelo pronto. É ESTUDO DE COMPOSIÇÃO: o boneco é de peças redondas (no jogo é o avatar de quem
joga) e a luz é a da prévia. A prova é no Roblox.
"""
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
import roubo  # noqa: E402

HERE, ROOT, mul, place = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place
GOLD = {"Corpo": "FFC634", "Painel": "E9A21C", "Gaveta": "FFDA66"}
TINT = {"Comum": "#D08A45", "Rara": "#2F9BFF", "Epica": "#A24BFF", "Lendaria": "#FFB82E", "Amanha": "#7C8CFF"}  # as cores do MalaPanel
LIGHT = {"Comum": 0xFFD9A8, "Rara": 0xA9DBFF, "Epica": 0xE3C4FF, "Lendaria": 0xFFE27A, "Amanha": 0xCBD4FF}  # e as do número na placa (MalaBench)
LEFT = {"Comum": 1094, "Rara": 6130, "Epica": 17405, "Lendaria": 41022, "Amanha": 41022}


def made():
    """Os modelos do Zé que já têm FBX, com a caixa de cada um: { nome: [largura, altura, fundo, meio x, y, z] }."""
    path = os.path.join(os.environ.get("AVENIDA_MODELS_DIR") or casa.OUT, "models.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        rows = {m["name"]: m for m in json.load(f)}
    names = [n for n in rows if n.startswith(("Mala", "Gazua", "Achado", "ZeGazua")) and n not in ("Malote",)]
    return {n: [b - a for a, b in zip(rows[n]["min"], rows[n]["max"])] + [(a + b) / 2 for a, b in zip(rows[n]["min"], rows[n]["max"])] for n in names}


def labels_of(name):
    """Os rótulos das peças de um modelo (o que vem antes do primeiro traço)."""
    with open(os.path.join(os.environ.get("AVENIDA_MODELS_DIR") or casa.OUT, "models.json"), encoding="utf-8") as f:
        return sorted({p.split("_")[0] for m in json.load(f) if m["name"] == name for p in m["parts"]} - {"Pivot"})


def shafts(rows, place_, eye):
    """Os feixes de luz (no jogo, Beams que olham para a câmera): um leque de vértices com a transparência."""
    v, c = [], []
    for ax, ay, az, bx, by, bz, w0, w1, color, a0, a1 in rows:
        a, b = mul(place_, place(ax, ay, az))[:3], mul(place_, place(bx, by, bz))[:3]
        d = [b[i] - a[i] for i in range(3)]
        mid = [eye[i] - (a[i] + b[i]) / 2 for i in range(3)]
        side = [d[1] * mid[2] - d[2] * mid[1], d[2] * mid[0] - d[0] * mid[2], d[0] * mid[1] - d[1] * mid[0]]
        n = math.sqrt(sum(s * s for s in side)) or 1
        side = [s / n for s in side]
        rgb = [((color >> s) & 255) / 255 for s in (16, 8, 0)]
        p = [[a[i] + side[i] * w0 / 2 for i in range(3)], [a[i] - side[i] * w0 / 2 for i in range(3)], [b[i] - side[i] * w1 / 2 for i in range(3)], [b[i] + side[i] * w1 / 2 for i in range(3)]]
        # do meio para as beiradas ele some, como a imagem do feixe no jogo
        ma, mb = a, b
        for quad in ((p[0], ma, mb, p[3], 0, 1), (ma, p[1], p[2], mb, 1, 0)):
            q0, q1, q2, q3, left, right = quad
            for q, k, edge in ((q0, a0, left), (q1, a0, right), (q2, a1, right), (q0, a0, left), (q2, a1, right), (q3, a1, left)):
                v += q
                c += [*rgb, (1 - k) * (0.25 + 0.75 * edge)]
    return dict(v=v, c=c)


def frame_of(row, data, level, model, sizes, bench, cam, boxes, extra):
    behind = cam[2] >= -data["fixed"]["inside"]["Wall"]
    swaps, parts, lights = casa.dress(data, [], level, model, row["t"], behind)
    parts = list(parts)
    models = [dict(name=s["name"], at=[*s["pos"], *s["rot"]], scale=s["scale"], moves={}, colors=s["colors"], alphas=s["alphas"]) for s in swaps]
    if not behind:
        parts += casa.hall(data, model, front=True)
    for p in row["parts"]:
        parts.append([p[0], *mul(bench, p[1:13]), *p[13:]])
    for m in row["models"]:
        one = dict(name=m["name"], at=mul(bench, m["at"]), scale=m["scale"], moves=m["moves"] or {})
        if m.get("gold"):
            one["colors"] = GOLD
        if m.get("dark"):
            one["colors"] = {label: "1B2145" for label in labels_of(m["name"])}
        models.append(one)
    if row.get("body"):
        shape, _ = abertura.body(dict(who="Robber", bare=True), bench, row["body"], sizes)
        parts += shape
    dim = 1 - (row.get("dim") or 0)
    lamps = [[*v[:5], v[5] * dim] for v in lights]
    for l in row["lights"]:
        lamps.append([*mul(bench, place(*l[:3]))[:3], l[3], l[4], l[5]])
    if extra:
        lamps += [[*v[:5], v[5] * dim] for v in extra]
    return dict(cam=cam, parts=parts, models=models, puffs=[], lights=lamps, tris=shafts(row["shafts"], bench, cam[:3]), escuro=row.get("dim") or 0)


def say(key):
    """O texto do Strings (português)."""
    with open(os.path.join(ROOT, "avenida/src/ReplicatedStorage/Shared/Strings.luau"), encoding="utf-8") as f:
        return re.search(r"\b%s = \"([^\"]+)\"" % key, f.read()).group(1)


def written(bench, spot, text, color):
    """Um escrito da bancada, virado para quem chega (MalaBench: o letreiro e a placa)."""
    x, y, z, w, h = spot
    at = mul(bench, place(x, y, z - 0.05))
    return dict(c=at[:3], u=[-at[3], -at[6], -at[9]], v=[at[4], at[7], at[10]], w=w * 0.92, h=h * 0.84, text=text, color=color, font=32)


def strip(im, kind, find, value, k):
    """A tarjinha do prêmio, dentro da faixa de baixo: o nome dele e o dinheiro (no jogo, o MalaScene). k = o quanto ela já subiu."""
    name = say(("ACHADO_" + find) if find else ("MALA_NAME_" + kind))
    bar = im.height * 0.11
    font = ImageFont.truetype(abertura.FONT, round(bar * 0.56))
    d = ImageDraw.Draw(im)
    cash = "+$" + f"{value:,}".replace(",", ".")
    w0, w1, h, gap = d.textlength(name, font=font), d.textlength(cash, font=font), bar * 0.84, bar * 0.5
    w = w0 + w1 + 3 * gap
    x, y = (im.width - w) / 2, im.height - bar / 2 - h / 2 + (1 - k) * bar
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill="#20264F", outline=TINT[kind], width=max(2, round(h * 0.09)))
    d.text((x + gap, y + h / 2), name, fill="white", font=font, anchor="lm")
    d.text((x + w - gap, y + h / 2), cash, fill="#7CF08A", font=font, anchor="rm")


def grade(path, row, bars_, plate=None):
    """O clarão da tela (no jogo, a ColorCorrection da cena), as beiradas escuras, as faixas de cinema e a tarjinha do prêmio."""
    im = Image.open(path).convert("RGB")
    glare = row.get("glare") or 0
    if glare > 0.01:
        tone = Image.new("RGB", im.size, tuple(int(v) for v in ((row.get("tint") or 0xFFFFFF) >> 16 & 255, (row.get("tint") or 0xFFFFFF) >> 8 & 255, (row.get("tint") or 0xFFFFFF) & 255)))
        white = Image.blend(tone, Image.new("RGB", im.size, "white"), 0.6)
        im = Image.blend(im, white, min(0.85, glare))
    d, h = ImageDraw.Draw(im), round(im.height * 0.11 * bars_)
    if h > 0:
        d.rectangle([0, 0, im.width, h - 1], fill="black")
        d.rectangle([0, im.height - h, im.width, im.height], fill="black")
    if plate:
        strip(im, *plate)
    im.save(path)


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    kind, times = (args[2] if len(args) > 2 else None), [float(t) for t in args[3:]]
    os.makedirs(out, exist_ok=True)
    level, size, model = int(opts.get("nivel", 2)), opts.get("tamanho", "960x540"), "simples" not in opts
    w, h = map(int, size.split("x"))
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    boxes = {} if "blocos" in opts else made()
    malas = []
    for i, name in enumerate(opts.get("malas", "Comum,Rara,Epica").split(",")):
        if name not in ("", "-"):
            one, _, left = name.rstrip("*").partition(":")
            one, _, find = one.partition("/")  # Amanha/PatoReal: o achado prometido; a quarta da lista espera na cabeça do Zé
            malas.append(dict(Slot=(i + 1) % 4, Kind=one, Ready=name.endswith("*") or None, Left=float(left or LEFT[one]), Find=find or None))
    ask = dict(made=list(boxes), boxes=boxes, malas=malas, found=[v for v in opts.get("achados", "").split(",") if v], golden="ouro" in opts)
    film, fps = "filme" in opts, float(opts.get("fps", 24))
    if kind:
        ask.update(kind=kind, slot=int(opts.get("lugar", 2)), find=opts.get("achado"), aspect=w / h, home=[0.6, -2.9, -5.2, 175], less="menos" in opts, low="leve" in opts, times=times or [0])
    else:
        jobs = opts.get("servicos", "Ouvir,Gazua,Martelo,Cochilo").split(",")
        ask.update(times=[float(opts.get("t", 2.2))] * len(jobs), jobs=jobs, clock=0)
        if "pessoa" in opts:
            ask["look"] = [float(v) for v in opts["pessoa"].split(",")]
    with tempfile.TemporaryDirectory() as tmp:
        hall = abertura.lune("casa", dict(kind="Own", time=1.1, first=True, **{"from": [2.4, 7.5]}, back=12.5, level=level, neon=casa.neon(level) if model else [], times=[0], w=w, h=h, locks=0), tmp)
        data = abertura.lune("mala", ask, tmp)
        if kind and not times:
            a, b = (float(v) for v in opts.get("trecho", "0:%g" % data["length"]).split(":"))
            n = int((b - a) * fps) + 1 if film else 12
            ask["times"] = [a + (b - a) * (i / fps / (b - a) if film else (i + 0.5) / n) for i in range(n)]
            data = abertura.lune("mala", ask, tmp)
        M = hall["fixed"]["layout"]["Malas"]
        bench = place(M["X"], 0, M["Z"], 0, M["Yaw"])
        world = casa.scene_of(base, hall, dict(level=level, kind="Own", model=model))
        lamps, world["lights"] = world["lights"], []  # as lâmpadas do salão vão em cada quadro: a cena apaga elas
        count = data["count"]
        world["texts"] = [*world.get("texts", []), written(bench, data["sign"], say("MALA_SIGN_NAME"), 0xD8362A)]
        for m in malas:
            if m["Kind"] == "Amanha" and m["Slot"] and m["Find"]:
                y, z, w_, h_ = data["tag"]
                world["texts"].append(written(bench, [data["slots"][m["Slot"] - 1], y, z - 0.03, w_, h_], say("ACHADO_" + m["Find"]), 0x2B2D48))
        if not kind:  # na cena, a placa fica apagada
            color = {"MALA_DONE": 0x8CF59A, "MALA_SIGN_JOB": 0xFFF1D6}.get(count.get("Key")) or LIGHT[count["Kind"]]
            world["texts"].append(written(bench, data["board"], count.get("Text") or say(count["Key"]), color))
        frames = []
        for row in data["rows"]:
            if "cam" in opts or not row.get("cam"):
                c = opts.get("cam", "1.5,5.6,-8.5:0,3.6,1.2:62").split(":")
                p, q = mul(bench, place(*(float(v) for v in c[0].split(","))))[:3], mul(bench, place(*(float(v) for v in c[1].split(","))))[:3]
                cam = [*p, *q, float(c[2]) if len(c) > 2 else 60, 0]
            else:
                c = mul(bench, row["cam"])
                cam = [*c[:3], *[c[i] - c[5 + 3 * i] * 10 for i in range(3)], row["fov"], math.degrees(math.asin(max(-1, min(1, c[6 + 0]))))]
                cam[7] = math.degrees(math.asin(max(-1, min(1, mul(bench, row["cam"])[6]))))
            frames.append(frame_of(row, hall, level, model, sizes, bench, cam, boxes, lamps))
        most = max(len(f["lights"]) for f in frames)
        for f in frames:
            f["lights"] += [[0, -50, 0, 0, 1, 0]] * (most - len(f["lights"]))
        cena, filme, shots = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json"), os.path.join(tmp, "q")
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(world, f)
        spot = mul(bench, place(0, 4, -8))
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=spot[:3], target=mul(bench, place(0, 3, 0))[:3], zone=1), frames=frames), f)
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
        for n, r in zip(names, data["rows"]):
            if kind:
                t = r["t"]
                late = (t - data["grab"] - 0.1) / 0.16
                value = int(opts.get("valor", {"Comum": 1200, "Rara": 5400, "Epica": 18000, "Lendaria": 64000, "Amanha": 6000}[kind]))  # só um exemplo: no jogo depende da máquina da pessoa
                grade(os.path.join(shots, n), r, max(0, min(1, t / 0.35)) if film else (1 if "tarja" in opts else 0), (kind, opts.get("achado"), value, min(1, late)) if late > 0 and (film or "tarja" in opts) else None)
        name = kind or "bancada"
        if film:
            target, wav = os.path.join(out, name + ".mp4"), os.path.join(tmp, "som.wav")
            beats = [dict(t=b[0], sounds=data["sounds"].get(b[1]) or []) for b in data["beats"]]
            roubo.soundtrack(beats, len(names) / fps, wav)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(shots, "q%04d.png"), "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)
            print(target, len(frames), "quadros")
            return
        cols = int(opts.get("colunas", 4 if kind else 2))
        cols = min(cols, len(names))
        rows = (len(names) + cols - 1) // cols
        big = Image.new("RGB", (cols * w, rows * h))
        for i, (n, r) in enumerate(zip(names, data["rows"])):
            im = Image.open(os.path.join(shots, n)).convert("RGB")
            if "limpo" not in opts:
                text = "%.2f s" % r["t"] if kind else ask["jobs"][i]
                ImageDraw.Draw(im).text((14, 8), text, fill="white", stroke_width=4, stroke_fill="black", font=ImageFont.truetype(abertura.FONT, h // 12))
            else:
                im.save(os.path.join(out, "%s_%02d.png" % (name, i)))
            big.paste(im, ((i % cols) * w, (i // cols) * h))
        big.thumbnail((2400, 2400))
        big.save(os.path.join(out, name + ".jpg"), quality=88)
        print(os.path.join(out, name + ".jpg"))


if __name__ == "__main__":
    main(sys.argv[1:])
