#!/usr/bin/env python3
"""
Fotos e filme de estudo da fuga da cadeia (Config.Jail): a cela, o Sargento Bigode, os três desafios e as saídas (Shared/JailLook e JailActs).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/cadeia.py mapa.json <pasta> <Enter|Dig|Saw|Key|OutDig|OutSaw|OutKey|Fail> [segundo ...] [--fugas=3] [--semente=7] [--erro=2]
        [--facil] [--cam=x,y,z:x,y,z[:lente]] [--tamanho=960x540] [--colunas=3] [--limpo] [--menos] [--leve] [--blocos] [--filme] [--fps=24] [--trecho=a:b] [--partes=2]
        [--da=ui.json:cel_Dig]
Sem os segundos: 6 instantes espalhados. --da = o fundo de uma tela da conferência ao vivo, no mesmo instante. --blocos = as peças simples do JailLook mesmo com o modelo do Blender pronto. É ESTUDO DE COMPOSIÇÃO: o boneco é de
peças redondas (no jogo é o avatar de quem joga) e a luz é a da prévia. A prova é no Roblox.
"""
import json
import math
import os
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
NAMES = ("Cela", "SargentoBigode", "ColherPau", "ColherFerro", "ColherOuro", "ColherDiamante", "Serrote", "VaraAnzol", "ChaveDelegacia", "TampaFlor")
AT = [0, 40, 0]  # longe do chão do mapa


def made():
    path = os.path.join(os.environ.get("AVENIDA_MODELS_DIR") or casa.OUT, "models.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [m["name"] for m in json.load(f) if m["name"] in NAMES]


def world_of(base, light):
    """O mundo da foto: nada do mapa, só a cela, com a luz dela."""
    out = {k: (v if k in ("lighting", "zones", "marks", "weather") else [] if isinstance(v, list) else None) for k, v in base.items()}
    L = json.loads(json.dumps(base["lighting"]))
    L.setdefault("Lighting", {}).update(Ambient=light["Ambient"], OutdoorAmbient=light["Ambient"], Brightness=light["Brightness"], ClockTime=light["Clock"])
    L.setdefault("Atmosphere", {}).update(Color=light["Air"], Density=0)
    L.setdefault("ColorCorrectionEffect", {}).update(TintColor=light["Tint"], Saturation=light["Saturation"], Contrast=light["Contrast"], Brightness=light["Bright"])
    L.setdefault("BloomEffect", {}).update(Intensity=light["Bloom"])
    out["lighting"] = L
    for k in ("terrain", "life"):
        out[k] = None
    return out


def board(data):
    """O escrito da lousa: quantas fugas faltam para a próxima colher (no jogo, o JailScene)."""
    now, left, coming = data["spoon"][1], data["left"], data["spoon"][3] if data["left"] else None
    x, y, z, w, h = data["board"]
    name = mala.say("JAIL_SIGN_SPOON").replace("{name}", mala.say((coming or now)["Name"]))
    lines = [mala.say("JAIL_SIGN_ONE" if left == 1 else "JAIL_SIGN_LEFT").replace("{n}", str(left)), name] if left else [name, mala.say("JAIL_SIGN_BEST")]
    out = []
    for i, line in enumerate(lines):
        spot = mul(place(*AT), place(x - 0.02, y + h * (0.23 - 0.46 * i), z))
        out.append(dict(c=spot[:3], u=[0, 0, 1], v=[0, 1, 0], w=w * 0.9, h=h * 0.4, text=line, color=0xF4F1E6 if i == 0 else 0xFFE27A, font=32))
    return out


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, scene, times = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2], [float(t) for t in args[3:]]
    os.makedirs(out, exist_ok=True)
    size = opts.get("tamanho", "960x540")
    w, h = map(int, size.split("x"))
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    film, fps = "filme" in opts, float(opts.get("fps", 24))
    fugas = int(opts.get("fugas", 3))
    ask = dict(made=[] if "blocos" in opts else made(), scene=scene, times=times or [0], aspect=w / h, escapes=fugas, spoon=1 + sum(fugas >= n for n in (5, 15, 40)), less="menos" in opts, low="leve" in opts, easy="facil" in opts,
               seed=int(opts.get("semente", 7)))
    for key, name in (("erro", "slip"), ("ritmo", "pace"), ("relogio", "from")):
        if key in opts:
            ask[name] = float(opts[key])
    if "vazia" in opts:
        ask["body"] = False
    if "da" in opts:  # um instante da conferência ao vivo (cadeia_check.py --dump): a mesma semente e os mesmos toques
        path, shot = opts["da"].rsplit(":", 1)
        with open(path, encoding="utf-8") as f:
            shot = json.load(f)["shots"][shot]
        fugas = shot["escapes"]
        times = times or [shot["t"]]
        ask.update(seed=shot["seed"], taps=shot["taps"], easy=shot["easy"], escapes=fugas, spoon=1 + sum(fugas >= n for n in (5, 15, 40)), times=times)
        ask["from"] = shot["t"]
    with tempfile.TemporaryDirectory() as tmp:
        data = abertura.lune("cadeia", ask, tmp)
        if not times:
            a, b = (float(v) for v in opts.get("trecho", "0:%g" % data["length"]).split(":"))
            n = int((b - a) * fps) + 1 if film else 6
            ask["times"] = [a + (i / fps if film else (b - a) * (i + 0.5) / n) for i in range(n)]
            data = abertura.lune("cadeia", ask, tmp)
        here = place(*AT)
        world = world_of(base, data["light"])
        world["texts"] = board(data)
        frames = []
        for row in data["rows"]:
            if "cam" in opts:
                c = opts["cam"].split(":")
                p, q = mul(here, place(*(float(v) for v in c[0].split(","))))[:3], mul(here, place(*(float(v) for v in c[1].split(","))))[:3]
                cam = [*p, *q, float(c[2]) if len(c) > 2 else 50, 0]
            else:
                c = mul(here, row["cam"])
                cam = [*c[:3], *[c[i] - c[5 + 3 * i] * 10 for i in range(3)], row["fov"], math.degrees(math.asin(max(-1, min(1, c[6]))))]
            parts = [[p[0], *mul(here, p[1:13]), *p[13:]] for p in row["parts"]]
            models = [dict(name=m["name"], at=mul(here, m["at"]), scale=m["scale"], moves=m["moves"] or {}) for m in row["models"]]
            if row.get("body"):
                shape, _ = abertura.body(dict(who="Robber", bare=True), here, row["body"], sizes)
                parts += shape
            lamps = [[*mul(here, place(*v[:3]))[:3], v[3], v[4], v[5]] for v in row["lights"]]
            frames.append(dict(cam=cam, parts=parts, models=models, puffs=[], lights=lamps, tris=mala.shafts(row["shafts"], here, cam[:3]), escuro=0))
        most = max(len(f["lights"]) for f in frames)
        for f in frames:
            f["lights"] += [[0, -50, 0, 0, 1, 0]] * (most - len(f["lights"]))
        cena, filme, shots = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json"), os.path.join(tmp, "q")
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(world, f)
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=mul(here, place(0, 4, -12))[:3], target=mul(here, place(0, 2, 0))[:3], zone=1), frames=frames), f)
        parts = min(int(opts.get("partes", 2 if film else 1)), len(frames))
        with roubo.turn():
            runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, "--clock=" + str(data["light"]["Clock"]), "--filme=%s:%d/%d" % (filme, i, parts)],
                                     cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(parts)]
            for r in runs:
                text = r.communicate()[0]
                if r.returncode or "erro" in text.lower():
                    print(text[-1200:])
        names = sorted(os.listdir(shots))
        assert len(names) == len(frames), (len(names), len(frames))
        for r in data["rows"]:
            bad = {k: round(v, 2) for k, v in (r.get("miss") or {}).items() if v > 0.25}
            if bad and not film:
                print("%.2f s: a mão ou o pé não chegou: %s" % (r["t"], bad))
        name = opts.get("nome", scene)
        if film:
            target, wav = os.path.join(out, name + ".mp4"), os.path.join(tmp, "som.wav")
            beats = [dict(t=b[0], sounds=data["sounds"].get(b[1]) or []) for b in data.get("beats") or []]
            roubo.soundtrack(beats, len(names) / fps, wav)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(shots, "q%04d.png"), "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)
            print(target, len(frames), "quadros")
            return
        cols = min(int(opts.get("colunas", 3)), len(names))
        rows = (len(names) + cols - 1) // cols
        big = Image.new("RGB", (cols * w, rows * h))
        for i, (n, r) in enumerate(zip(names, data["rows"])):
            im = Image.open(os.path.join(shots, n)).convert("RGB")
            if "limpo" in opts:
                im.save(os.path.join(out, "%s_%02d.jpg" % (name, i)), quality=93)
            else:
                ImageDraw.Draw(im).text((14, 8), "%.2f s" % r["t"], fill="white", stroke_width=4, stroke_fill="black", font=ImageFont.truetype(abertura.FONT, h // 12))
            big.paste(im, ((i % cols) * w, (i // cols) * h))
        big.thumbnail((2400, 2400))
        big.save(os.path.join(out, name + ".jpg"), quality=90)
        print(os.path.join(out, name + ".jpg"))


if __name__ == "__main__":
    main(sys.argv[1:])
