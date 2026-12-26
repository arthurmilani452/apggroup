#!/usr/bin/env python3
"""
Fotos e filmes de estudo dos guardas da casa (Config.HomeGuards): os cachorros se mexendo no quintal, a chegada na caixa e o ladrão jogado na rua.

    AVENIDA_MODELS_DIR=<pasta dos FBX> python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> jeitos [--niveis=1,2] [--so=home,chase] [--colunas=6]      cada cachorro em cada estado
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> chegada [--niveis=1] [--tempos=0.3,1.1] [--limpo]          a caixa
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> quintal [--niveis=1,2,3,4,5]                               cada um na sua casinha

É ESTUDO: as pessoas são de peças redondas (no jogo é o avatar de quem joga) e a luz é a da prévia. As contas são as do jogo. A prova é no Roblox.
"""
import json
import math
import os
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import cenas  # noqa: E402

mul, place = abertura.mul, abertura.place
KINDS = ["Caramelo", "Salsicha", "Marombeiro", "Agente", "TresCabecas"]
PLOT_OF = {1: 1, 2: 2, 3: 3, 4: 5, 5: 4}  # a base da prévia em que cada cachorro mora (plots.luau)
KENNEL = (21, 21, 113, 5.2)  # Config.HomeGuards.Dog.Kennel: X, Z, giro e a que distância ele deita
STATES = [  # nome na folha, estado, t, relógio, passo, quanto falta
    ("em casa", "home", 3, 10.4, 0, None), ("dormindo", "sleep", 5, 12, 0, None), ("rosnando", "warn", 0.5, 4.01, 0, None), ("correndo", "chase", 1, 1, 1.25, None),
    ("correndo 2", "chase", 1, 1, 4.1, None), ("mordendo", "hold", 0.56, 1, 0, None), ("latindo", "bark", 0.16, 1, 0, None), ("voltando", "back", 1, 1, 1.5, None),
    ("procurando", "look", 0.7, 1, 0, None), ("tonto", "down", 6, 6.3, 0, 20), ("escorregou", "slip", 0.35, 1, 0, None), ("carinho", "pet", 1.4, 1.42, 0, 1.4),
]


def frame_of_plot(data, n):
    """O quadro do terreno (X = tangente, +Z = a rua), pela casa dele: a âncora Door fica em Z = -2."""
    house = next(s for s in data["swaps"] if s["name"].startswith("Casa") and s["model"].startswith("Plot%d/Built/Casa" % n))
    return mul(place(*house["pos"], 0, house["yaw"]), place(0, 0, 2))


def around(data, at, reach=95):
    return dict(data, swaps=[s for s in data["swaps"] if math.dist((s["pos"][0], s["pos"][2]), (at[0], at[2])) < reach])


def aim(at, eye, look, lens):
    return [*mul(at, place(*eye))[:3], *mul(at, place(*look))[:3], lens, 0]


def dog(level, at, row):
    return dict(name="Cao" + KINDS[level - 1], at=at, scale=1, moves=row["moves"], colors={}, alphas={})


def write(path, text):
    im = Image.open(path).convert("RGB")
    font = ImageFont.truetype(abertura.FONT, im.height // 11)
    ImageDraw.Draw(im).text((12, 6), text, fill="white", stroke_width=4, stroke_fill="black", font=font)
    im.save(path)


def sheet(files, cols, out):
    ims = [Image.open(f).convert("RGB") for f in files]
    w, h = ims[0].size
    big = Image.new("RGB", (w * cols, h * math.ceil(len(ims) / cols)))
    for i, im in enumerate(ims):
        big.paste(im, (i % cols * w, i // cols * h))
    big.thumbnail((2400, 3600))
    big.save(out, quality=90)
    print(out)


def shoot(data, frames, names, folder, opts, at):
    shots = os.path.join(folder, "q")
    frames = [dict(dict(parts=[], models=[], puffs=[], lights=[]), **f) for f in frames]
    for f in frames:
        f.setdefault("luz", dict(pos=f["cam"][:3], target=f["cam"][3:6], zone=0))
    cenas.shoot(around(data, at), frames, frames[0]["luz"], shots, dict(tamanho=opts.get("tamanho", "560x420"), partes=min(len(frames), int(opts.get("partes", 2))), hora=opts.get("hora", "14")))
    files = [os.path.join(shots, f) for f in sorted(os.listdir(shots))]
    for f, n in zip(files, names):
        if n:
            write(f, n)
    return files


def rest():
    x, z, yaw, far = KENNEL
    return x - math.sin(math.radians(yaw)) * far, z - math.cos(math.radians(yaw)) * far, yaw


def ways(data, out, opts, folder, levels):
    """Cada cachorro em cada jeito, no gramado."""
    only = opts["so"].split(",") if opts.get("so") else None
    states = [s for s in STATES if not only or s[1] in only]
    plot = frame_of_plot(data, 2)
    files = []
    asks = [dict(dog=n, state=s[1], t=s[2], clock=s[3], phase=s[4], left=s[5]) for n in levels for s in states]
    rows = iter(abertura.lune("guardas.luau", asks, folder))
    frames, names = [], []
    for n in levels:
        k = max(1, {1: 1, 2: 1.12, 3: 1.12, 4: 1.25, 5: 1.45}[n])
        for s in states:
            row, spot = next(rows), mul(plot, place(8, 0, 19, 0, 150))
            frames.append(dict(models=[dog(n, spot, row)], cam=aim(spot, (3.2 * k, 2.6 * k, -5.2 * k), (0, 1.15 * k, 0), 40)))
            names.append(s[0])
    files = shoot(data, frames, names, folder, opts, plot)
    sheet(files, int(opts.get("colunas", 6)), os.path.join(out, "jeitos_%s.jpg" % "".join(map(str, levels))))


def yard(data, out, opts, folder, levels):
    """Cada um na sua casinha, visto de quem chega pelo portão."""
    files = []
    for n in levels:
        plot = frame_of_plot(data, PLOT_OF[n])
        x, z, yaw = rest()
        row = abertura.lune("guardas.luau", [dict(dog=n, state=opts.get("estado", "home"), t=3, clock=10.4)], folder)[0]
        spot = mul(plot, place(x, 0, z, 0, yaw))
        frames = [dict(models=[dog(n, spot, row)], cam=aim(plot, (4.5, 5.6, 28.5), (18.6, 1.9, 21.6), 46))]
        some = tempfile.mkdtemp(dir=folder)
        files += shoot(data, frames, [""], some, dict(opts, tamanho=opts.get("tamanho", "960x640")), plot)
    sheet(files, int(opts.get("colunas", 2)), os.path.join(out, "quintal.jpg"))


def arrive(data, out, opts, folder, levels):
    """A caixa cai, treme, abre e ele pula."""
    for n in levels:
        plot = frame_of_plot(data, PLOT_OF[n])
        x, z, yaw = rest()
        home = mul(plot, place(x, 0, z, 0, yaw))
        times = [float(v) for v in opts.get("tempos", "0.35,0.55,1.45,2.2,2.6,3.15,3.6,4.3").split(",")]
        frames = []
        for t, row in zip(times, abertura.lune("guardas.luau", [dict(box=n, t=t) for t in times], folder)):
            models = []
            if row.get("caixa"):
                models.append(dict(name="CaixaPet", at=home, scale=row["scale"], moves=row["caixa"], colors={}, alphas={}))
            if row.get("dog"):
                models.append(dog(n, mul(home, row["dog"]["at"]), row["dog"]))
            c = row["cam"]
            frames.append(dict(models=models, cam=aim(home, c[:3], c[3:6], c[6])))
        files = shoot(data, frames, ["" if "limpo" in opts else "%.2f s" % t for t in times], tempfile.mkdtemp(dir=folder), dict(opts, tamanho=opts.get("tamanho", "720x405")), plot)
        sheet(files, int(opts.get("colunas", 4)), os.path.join(out, "chegada_%d.jpg" % n))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    with open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    out = os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    levels = [int(v) for v in opts.get("niveis", "1,2,3,4,5").split(",")]
    with tempfile.TemporaryDirectory() as folder:
        dict(jeitos=ways, quintal=yard, chegada=arrive)[args[2]](data, out, opts, folder, levels)


if __name__ == "__main__":
    main()
