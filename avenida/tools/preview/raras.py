#!/usr/bin/env python3
"""
Fotos e filmes de estudo da arma rara aparecendo (Shared/RareActs): o malote treme, abre, a arma sobe, faz a graça dela e vai para a mão de quem ganhou.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/raras.py mapa.json <pasta> tira  [--n=4] [--tempos=0.3,0.9] [--colunas=4] [--lado=1]     uma folha com um quadro por instante
    python3 avenida/tools/preview/raras.py mapa.json <pasta> filme [--n=4,8] [--fps=30] [--tamanho=1280x720] [--partes=2]  o filme, com os sons de art/sons/raras

É ESTUDO: a pessoa é de peças redondas (no jogo é o avatar de quem joga), a luz e a fumaça são as da prévia. As contas são as do jogo. A prova é no Roblox.
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import cenas  # noqa: E402
import guardas  # noqa: E402
import mala  # noqa: E402
import presente  # noqa: E402

mul, place = abertura.mul, abertura.place
SONS = os.path.join(abertura.AVENIDA, "art", "sons", "raras")
LIGHT = {"Raro": (0x7FB4FF, "7FB4FF"), "Epico": (0xC88BFF, "C88BFF"), "Lendario": (0xFFDC78, "FFDC78")}
BAG = 0.85  # do meio do modelo do malote até a base


def frame(at, row, info, puffs, t):
    models, parts, lights, clouds = [], [], [], puffs.at(t)
    hexa, name = LIGHT[info["kind"]]
    bag, arm = row.get("bag"), row.get("arm")
    if bag:
        models.append(dict(name="Malote", at=mul(at, mul(bag["at"], place(0, BAG * bag["stretch"][1], 0))), scale=bag["stretch"],
                           moves={k: presente.AWAY for k in ("Rope", "Bill", "BillBand")} if bag["open"] > 0 else {}, colors={}, alphas={}))
        shine = bag["open"] * (1 - min(1, max(0, (t - info["beats"]["Act"]) / 0.4)))
        if shine > 0.02:
            p = mul(at, place(0, 1.6, 0))[:3]
            lights.append([*p, hexa, 12, 1.2 * shine])
            clouds.append(dict(at=p, size=1.6 * shine, color=name, alpha=0.4 * shine, glow=True))
    if arm:
        models.append(dict(name=info["id"], at=mul(at, arm["at"]), scale=arm["scale"], moves={k: v if v else presente.AWAY for k, v in arm["moves"].items()}, colors={}, alphas={}))
        lights.append([*mul(at, arm["at"])[:3], hexa, 9, 0.7 * arm["glow"]])
    for b in row["bits"]:
        parts.append([presente.SHAPES[b["shape"]], *mul(at, b["at"]), *b["size"], b["color"], "Neon" if b["neon"] else "SmoothPlastic", 1 - b["alpha"], 1 if b["alpha"] > 0.9 and not b["neon"] else 0])
    parts += abertura.body(dict(who="Robber", bare=True), mul(at, place(0, cenas.HIP, -6, 0, 180)), row["body"], presente.SIZES)[0]
    cam = guardas.aim(at, row["cam"][:3], row["cam"][3:6], row["cam"][6])
    light = dict(pos=cam[:3], target=mul(at, place(0, 1, -2))[:3], zone=0, sombra=presente.SHADE)
    return dict(models=models, parts=parts, cam=cam, puffs=clouds, lights=(lights + [[*at[:3], hexa, 9, 0]] * 2)[:2], tris=mala.shafts(row["rays"], at, cam[:3]), luz=light)


def make(data, n, times, opts, folder):
    at = presente.spot_of(data, opts)
    side = int(opts.get("lado", 1))
    answer = abertura.lune("raras.luau", [dict(n=n, t=max(t, 0), lado=side) for t in times], folder)
    info, puffs = answer["kinds"][n - 1], presente.Smoke(5)
    for d in info["dust"]:
        puffs.add(d["t"], mul(at, place(d["at"][0] * side if d["puff"][:5] != "Catch" else d["at"][0], *d["at"][1:]))[:3], answer["puffs"][d["puff"]], [0, 1, 0])
    frames = [frame(at, row, info, puffs, t) for t, row in zip(times, answer["rows"])]
    return guardas.shoot(data, frames, [""] * len(times), folder, opts, at), info


def strip(data, out, opts):
    for n in [int(v) for v in opts.get("n", "4").split(",")]:
        length = {1: 3.6, 2: 3.6, 3: 4.4, 5: 4.4, 6: 4.4}.get(n, 5.4)
        times = [float(v) for v in opts["tempos"].split(",")] if opts.get("tempos") else [length * (i + 0.5) / 16 for i in range(16)]
        with tempfile.TemporaryDirectory() as folder:
            files, _ = make(data, n, times, dict(opts, tamanho=opts.get("tamanho", "640x360")), folder)
            for f, t in zip(files, times):
                if "limpo" not in opts:
                    guardas.write(f, "%.2f" % t)
            guardas.sheet(files, int(opts.get("colunas", 4)), os.path.join(out, "tira_%d.jpg" % n))


def sounds(n, b):
    """(segundo, som, volume): a pauta que a cena toca."""
    return [(b["Shake"], "tremor", 0.9), (b["Open"], "abre", 1), (b["Act"], "arma%d" % n, 1)]


def film(data, out, opts):
    fps = int(opts.get("fps", 30))
    for n in [int(v) for v in opts.get("n", "4").split(",")]:
        with tempfile.TemporaryDirectory() as folder:
            length = {1: 3.6, 2: 3.6, 3: 4.4, 5: 4.4, 6: 4.4}.get(n, 5.4)
            files, info = make(data, n, [i / fps for i in range(round(length * fps))], dict(opts, tamanho=opts.get("tamanho", "1280x720")), folder)
            args, chain, cues = [], [], sounds(n, info["beats"])
            for i, (t, name, volume) in enumerate(cues):
                args += ["-i", os.path.join(SONS, name + ".ogg")]
                chain.append("[%d:a]aformat=channel_layouts=mono,aresample=48000,volume=%.2f,adelay=%d[a%d]" % (i + 1, 0.8 * volume, t * 1000, i))
            chain.append("".join("[a%d]" % i for i in range(len(cues))) + "amix=inputs=%d:normalize=0,alimiter=limit=0.8:level=disabled,apad[a]" % len(cues))
            path = os.path.join(out, "cena_%d.mp4" % n)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(os.path.dirname(files[0]), "q%04d." + files[0].rsplit(".", 1)[1]), *args,
                            "-filter_complex", ";".join(chain), "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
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
