#!/usr/bin/env python3
"""
Fotos e filmes de estudo da entrega do presente (Shared/GiftActs, a cena do GiftScene): o pombo-correio traz a embalagem, a tampa estoura e o prêmio voa para a pessoa.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/presente.py mapa.json <pasta> tira [--n=12] [--tempos=0.3,0.9] [--colunas=4] [--lado=1]      uma folha com um quadro por instante
        (--lado = de 1 a 6, a GiftActs.Stages: de onde o pombo vem e de que lado fica a câmera; --icones=<pasta> = outra pasta de figurinhas, para as que ainda não estão aqui)
    python3 avenida/tools/preview/presente.py mapa.json <pasta> filme [--n=12,3,8] [--fps=30] [--tamanho=1280x720] [--partes=2]  o filme, com os sons de art/sons/entrega
        (começa e acaba com a câmera de quem joga: --de=-0.5 --ate=6; a cena vai de 0 a 5)

É ESTUDO: a pessoa é de peças redondas (no jogo é o avatar de quem joga) e a luz e a fumaça são as da prévia. As contas são as do jogo. A prova é no Roblox.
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
import cenas  # noqa: E402
import guardas  # noqa: E402
import mala  # noqa: E402

mul, place, SIZES = abertura.mul, abertura.place, guardas.SIZES
ICONS = os.path.join(abertura.AVENIDA, "art", "icons")
SHAPES = {"Ball": 6, "Block": 1, "Cylinder": 2}
STUDS = 2.5, 2.1  # o tamanho do desenho do prêmio, sozinho e quando são dois (GiftScene)
# o que sai de cada uma no estudo: o desenho e a quantidade (Config.Gifts tem os de verdade; o dinheiro muda com a casa de cada um)
PRIZES = {1: [("malote", "$900")], 2: [("fumaca", ""), ("casca_banana", "")], 3: [("biscoito_ouro", "")], 4: [("malote", "$1.200")], 5: [("malote", "$1.500")],
          6: [("casca_banana", "x2")], 7: [("biscoito_ouro", "")], 8: [("malote", "$1.800")], 9: [("pecas", "+10"), ("decod_comum", "")], 10: [("malote", "$2.400")],
          11: [("malote", "$3.000")], 12: [("biscoito_ouro", "x2"), ("decod_raro", "")]}
SONS = os.path.join(abertura.AVENIDA, "art", "sons", "entrega")
AWAY = place(0, 4000, 0)
SHADE = 50  # a sombra: até tantos studs do pacote
MINE = (0, 8.2, -17.8), (0, 4.6, -6), 70  # a câmera de quem joga, atrás da pessoa: a cena sai dela e volta para ela (nos tempos do GiftScene)
BLEND, BACK = 0.3, 0.5
SPOT = (2, 8, 0, 19, -30)  # a base da prévia, e o lugar e o giro no quintal dela


def spot_of(data, opts):
    n, x, y, z, yaw = (float(v) for v in opts["onde"].split(",")) if opts.get("onde") else SPOT
    if not n:  # fora das bases: direto no mapa
        return place(x, y, z, 0, yaw)
    return mul(guardas.frame_of_plot(data, int(n)), place(x, y, z, 0, yaw))


def clip_of(t, beats):
    """O que o corpo da pessoa faz, como no GiftScene: olha o pombo chegar, o pulinho da batida, o passo para trás do estouro (GiftClips) e o soco no ar na hora de receber."""
    for name, start, seconds in (("GiftSee", 0.1, 1.5), ("GiftStart", beats["Thud"], 0.55), ("GiftBack", beats["Burst"], 1.35), ("CheerPunch", beats["Catch"], 1)):
        if start <= t < start + seconds:
            return dict(base=cenas.STAND, clip=name, t=t - start, seconds=seconds, soft=True)
    return dict(base=cenas.STAND)


class Smoke(cenas.Puffs):
    """A fumaça do FX.Puff com cara de nuvem, cada uma virada para um lado, como a do jogo (as faíscas continuam redondas)."""

    def at(self, t):
        out, every = [], self.list
        for i, one in enumerate(every):
            self.list = [one]
            out += [p if p["glow"] else dict(p, turn=2.4 * i) for p in super().at(t)]
        self.list = every
        return out


def blend(a, b, u):
    """De uma câmera (olho, alvo, lente) para outra."""
    def ahead(eye, look, _):
        d = [look[i] - eye[i] for i in range(3)]
        far = math.sqrt(sum(v * v for v in d))
        return [v / far for v in d]
    (p, q), (c, d) = (ahead(*a), ahead(*b)), (a[0], b[0])
    eye = [c[i] + (d[i] - c[i]) * u for i in range(3)]
    return [*eye, *[eye[i] + 9 * (p[i] + (q[i] - p[i]) * u) for i in range(3)], a[2] + (b[2] - a[2]) * u]


def shown(row, t, length):
    """O que está na tela no segundo t: antes e depois da cena, só a pessoa e a câmera de quem joga."""
    cam = row["cam"][:3], row["cam"][3:6], row["cam"][6]
    if t < 0 or t >= length:
        row = dict(pack=None, bits=[], rays=[])
    u = min(1, max(0, t / BLEND)) if t < length else 1 - min(1, (t - length) / BACK)
    return dict(row, cam=blend(MINE, cam, u if t < length else u * u * (3 - 2 * u)))


def frame(at, row, pose, puffs, t):
    pack, models, parts = row["pack"], [], []
    if pack:
        moves = {k: v if v else AWAY for k, v in pack["moves"].items()}
        body = dict(name=pack["name"], at=mul(at, pack["at"]), scale=pack["scale"], colors={}, alphas={})
        if pack["loose"] < 1 and pack["moves"].get("Corda"):  # a corda arrebentou e vai sumindo: outra cópia do modelo, só com ela, meio transparente
            rope = dict(dict.fromkeys(("Corpo", "Tampa", "Tampa2", "Dentro"), AWAY), Corda=moves["Corda"])
            models += [dict(body, moves=dict(moves, Corda=AWAY)), dict(body, moves=rope, alpha=pack["loose"])]
        else:
            models.append(dict(body, moves=moves))
    if row.get("bird"):
        models.append(dict(name="PomboCorreio", at=mul(at, row["bird"]["at"]), scale=1, moves=row["bird"]["moves"], colors={}, alphas={}))
    if row.get("rope"):
        a, b = row["rope"][:3], row["rope"][3:]
        d = [b[i] - a[i] for i in range(3)]
        far = math.sqrt(sum(v * v for v in d)) or 1e-3
        x = [v / far for v in d]
        side = [x[1], -x[0], 0] if abs(x[2]) < 0.9 else [0, x[2], -x[1]]
        n = math.sqrt(sum(v * v for v in side)) or 1
        y = [v / n for v in side]
        z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
        cf = [(a[i] + b[i]) / 2 for i in range(3)] + [v for i in range(3) for v in (x[i], y[i], z[i])]
        parts.append([2, *mul(at, cf), far, 0.13, 0.13, 0xEBCF8E, "SmoothPlastic", 0, 1])
    for b in row["bits"]:
        parts.append([SHAPES[b["shape"]], *mul(at, b["at"]), *b["size"], b["color"], "SmoothPlastic", 1 - b["alpha"], 1 if b["alpha"] > 0.9 else 0])
    parts += abertura.body(dict(who="Robber", bare=True), mul(at, place(0, cenas.HIP, -6, 0, 180)), pose, SIZES)[0]
    cam = guardas.aim(at, row["cam"][:3], row["cam"][3:6], row["cam"][6])
    lights, clouds = [], puffs.at(t)
    if row.get("glow"):
        g = row["glow"]
        p = mul(at, place(*g["at"]))[:3]
        clouds.append(dict(at=p, size=0.6 * g["size"], color="FFE6A0", alpha=0.3 * g["alpha"], glow=True))  # (no jogo, a luz estoura no brilho da tela)
        lights.append([*p, 0xFFD98A, 11, 0.8 * g["alpha"]])
    light = dict(pos=cam[:3], target=mul(at, place(0, 1, 0))[:3], zone=0, sombra=SHADE)  # sempre a mesma caixa, em volta do pacote: a sombra nasce nele e não treme
    return dict(models=models, parts=parts, cam=cam, puffs=clouds, lights=lights or [[*at[:3], 0xFFD98A, 12, 0]], tris=mala.shafts(row["rays"], at, cam[:3]), luz=light)


def icon_of(name, opts):
    folder = next((f for f in (ICONS, opts.get("icones", "")) if os.path.isfile(os.path.join(f, name + ".png"))), None)
    return Image.open(os.path.join(folder, name + ".png")).convert("RGBA") if folder else icon_of("pecas", opts)


def paste(path, at, row, icons, opts):
    """O desenho do prêmio, que no jogo é um BillboardGui virado para a câmera."""
    if not row.get("prize"):
        return
    im = Image.open(path).convert("RGBA")
    cam = guardas.aim(at, row["cam"][:3], row["cam"][3:6], row["cam"][6])
    eye, aim = cam[:3], cam[3:6]

    def unit(v):
        n = math.sqrt(sum(c * c for c in v))
        return [c / n for c in v]
    f = unit([aim[i] - eye[i] for i in range(3)])
    r = unit([-f[2], 0, f[0]])
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    p = mul(at, place(*row["prize"]["at"]))[:3]
    d = [p[i] - eye[i] for i in range(3)]
    deep = sum(d[i] * f[i] for i in range(3))
    k = im.height / 2 / math.tan(math.radians(cam[6] / 2)) / deep
    x, y = im.width / 2 + k * sum(d[i] * r[i] for i in range(3)), im.height / 2 - k * sum(d[i] * u[i] for i in range(3))
    size = STUDS[min(len(icons), 2) - 1] * row["prize"]["scale"] * k
    over = Image.new("RGBA", im.size)
    for i, (name, amount) in enumerate(icons):
        cx = x + (i - (len(icons) - 1) / 2) * size * 1.02
        icon = icon_of(name, opts).resize((max(1, round(size * row["prize"]["wide"])), max(1, round(size))), Image.LANCZOS)
        over.paste(icon, (round(cx - icon.width / 2), round(y - icon.height / 2)), icon)
        if amount and size > 20:
            font = ImageFont.truetype(abertura.FONT, round(size * 0.44))
            ImageDraw.Draw(over).text((cx, y + size * 0.61), amount, fill="#FFD63D" if i == 0 else "white", stroke_width=max(1, round(size * 0.035)), stroke_fill="#2A1220", font=font, anchor="mm")
    im.alpha_composite(over)
    im.convert("RGB").save(path)


def make(data, n, times, opts, folder):
    at = spot_of(data, opts)
    answer = abertura.lune("presente.luau", [dict(n=n, t=min(max(t, 0), 4.99), lado=int(opts.get("lado", 1))) for t in times], folder)
    beats, length = answer["beats"], answer["length"]
    rows = [shown(row, t, length) for t, row in zip(times, answer["rows"])]
    poses = cenas.poses([clip_of(t, beats) for t in times], folder)
    puffs = Smoke(5)
    for i in range(8):  # a poeira em roda, na batida
        a = math.radians(45 * i)
        p, q = mul(at, place(math.cos(a), 0.3, math.sin(a)))[:3], mul(at, place(2 * math.cos(a), 0.55, 2 * math.sin(a)))[:3]
        puffs.add(beats["Thud"], p, answer["puffs"]["Thud"], [b - c for b, c in zip(q, p)])
    puffs.add(beats["Burst"], mul(at, place(*answer["mouths"][n - 1]))[:3], answer["puffs"]["Burst"], [0, 1, 0])
    puffs.add(beats["Catch"], mul(at, place(0, 3.1, -5.3))[:3], answer["puffs"]["Shine"])
    puffs.add(length - 0.14, mul(at, place(0, 0.8, 0))[:3], answer["puffs"]["Burst"], [0, 1, 0])  # no fim a embalagem encolhe dentro de uma nuvem
    frames = [frame(at, row, pose, puffs, t) for t, row, pose in zip(times, rows, poses)]
    files = guardas.shoot(data, frames, [""] * len(times), folder, opts, at)
    for path, row in zip(files, rows):
        paste(path, at, row, PRIZES[n], opts)
    return files, beats


def strip(data, out, opts):
    for n in [int(v) for v in opts.get("n", "12").split(",")]:
        times = [float(v) for v in opts.get("tempos", "0.1,0.4,0.75,1.05,1.34,1.5,1.62,1.85,2.1,2.45,2.95,3.1,3.2,3.35,3.6,3.8,4.1,4.45,4.72,4.95").split(",")]
        with tempfile.TemporaryDirectory() as folder:
            files, _ = make(data, n, times, dict(opts, tamanho=opts.get("tamanho", "640x360")), folder)
            for f, t in zip(files, times):
                if "limpo" not in opts:
                    guardas.write(f, "%.2f" % t)
            guardas.sheet(files, int(opts.get("colunas", 4)), os.path.join(out, "tira_%02d.jpg" % n))


def sounds(n, b):
    """(segundo, som, volume, velocidade): a pauta do GiftScene."""
    late = 0.66 if n == 12 else 0
    return [(0.04, "asas", 0.8, 1), (0.56, "pombo", 0.8, 1.18), (b["Drop"] + 0.02, "asas", 0.5, 1.4), (b["Thud"], "tampa", 1, 0.62), (b["Salute"] + 0.06, "pombo", 1, 0.92),
            (b["Burst"], "tampa", 1, 1), (b["Burst"] + late + 0.05, "pombo", 1, 1.45), (b["Prize"], "premio", 1, 1), (b["Pass"] + 0.1, "asas", 0.35, 1.15)]


def film(data, out, opts):
    fps, start, end = int(opts.get("fps", 30)), float(opts.get("de", -0.5)), float(opts.get("ate", 6))
    for n in [int(v) for v in opts.get("n", "12,3,8").split(",")]:
        with tempfile.TemporaryDirectory() as folder:
            files, beats = make(data, n, [start + i / fps for i in range(round((end - start) * fps))], dict(opts, tamanho=opts.get("tamanho", "1280x720")), folder)
            args, chain, cues = [], [], sounds(n, beats)
            for i, (t, name, volume, speed) in enumerate(cues):  # (começo antes de zero: os sons andam junto)
                args += ["-i", os.path.join(SONS, name + ".ogg")]
                chain.append("[%d:a]aformat=channel_layouts=mono,asetrate=%d,aresample=48000,volume=%.2f,adelay=%d[a%d]" % (i + 1, 44100 * speed, 0.8 * volume, max(0, t - start) * 1000, i))
            chain.append("".join("[a%d]" % i for i in range(len(cues))) + "amix=inputs=%d:normalize=0,alimiter=limit=0.8:level=disabled,apad[a]" % len(cues))
            path = os.path.join(out, "entrega_%02d%s.mp4" % (n, "" if opts.get("lado", "1") == "1" else "_lado%s" % opts["lado"]))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(os.path.dirname(files[0]), "q%04d." + files[0].rsplit(".", 1)[1]), *args,
                            "-filter_complex", ";".join(chain), "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k",
                            "-movflags", "+faststart", "-t", "%.3f" % (len(files) / fps), path], check=True)
            print(path, flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    with open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    out = os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    dict(tira=strip, filme=film)[args[2]](data, out, opts)


if __name__ == "__main__":
    main()
