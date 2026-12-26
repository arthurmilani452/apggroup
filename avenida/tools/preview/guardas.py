#!/usr/bin/env python3
"""
Fotos e filmes de estudo dos guardas da casa (Config.HomeGuards): os cachorros se mexendo no quintal, a chegada na caixa, a transformação num visual raro e o
ladrão jogado na rua.

    AVENIDA_MODELS_DIR=<pasta dos FBX> python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> jeitos [--niveis=1,2] [--so=home,chase] [--colunas=6]      cada cachorro em cada estado
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> chegada [--niveis=1] [--tempos=0.3,1.1] [--limpo]          a caixa
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> transforma [--de=1] [--niveis=6,7] [--tempos=0.4,0.85]     o biscoito de ouro e o visual raro
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> transforma [--de=1] [--niveis=6,7] --filme [--fps=30]      a mesma cena em filme, com os sons
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> quintal [--niveis=1,2,3,4,5]                               cada um na sua casinha
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> posto [--niveis=1,2,3,4,5] [--tempos=0.3,1.4] [--ato=Idle] os seguranças no posto
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> perto [--niveis=2] [--tempos=0.3,1.09] [--ato=Dust]        um de cada vez, de perto
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> voo [--niveis=3] [--tempos=0.1,0.5] [--filme] [--fps=24]   o ladrão jogado pela porta
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> cena [--niveis=3]                                          dentro e fora num filme só, com os sons
    python3 avenida/tools/preview/guardas.py mapa.json <pasta> dentro [--niveis=3] [--casa=2] [--tempos=0.05,0.45]        a câmera de quem caiu, no salão

É ESTUDO: as pessoas são de peças redondas (no jogo é o avatar de quem joga) e a luz é a da prévia. As contas são as do jogo. A prova é no Roblox.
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
import cenas  # noqa: E402

mul, place = abertura.mul, abertura.place
KINDS = ["Caramelo", "Salsicha", "Marombeiro", "Agente", "TresCabecas", "Cristal", "Anjo", "Dragao", "Carneiro", "Galaxia"]  # do 6 ao 10, os visuais raros
PLOT_OF = {1: 1, 2: 2, 3: 3, 4: 5, 5: 4, 6: 1, 7: 2, 8: 3, 9: 4, 10: 5}  # a base da prévia em que cada cachorro mora (plots.luau)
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


def shoot(data, frames, names, folder, opts, at):  # at = o centro do que aparece (None = o mundo já veio só com o que aparece)
    shots = os.path.join(folder, "q")
    frames = [dict(dict(parts=[], models=[], puffs=[], lights=[]), **f) for f in frames]
    for f in frames:
        f.setdefault("luz", dict(pos=f["cam"][:3], target=f["cam"][3:6], zone=0, brilho=float(opts.get("brilho", 1)), neon=float(opts.get("neon", 1.5))))
        if opts.get("sombra"):
            f["luz"]["sombra"] = float(opts["sombra"])
    cenas.shoot(around(data, at) if at else data, frames, frames[0]["luz"], shots, dict(tamanho=opts.get("tamanho", "560x420"),
        partes=min(len(frames), int(opts.get("partes", 2))), hora=opts.get("hora", "14")))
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
        k = max(1, {1: 1, 2: 1.12, 3: 1.12, 4: 1.25, 5: 1.45}.get(n, 1.3))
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


KEEPERS = ["CasaZe", "CasaNeide", "CasaTonhao", "CasaTrovao", "CasaCavaleiro"]
with open(os.path.join(abertura.HERE, "boneco_r15.json"), encoding="utf-8") as _f:
    SIZES = json.load(_f)["parts"]
LEG = 3.0  # do chão ao meio da raiz no boneco padrão, sem escala


def keeper(kind, floor, row, parts):
    """Um segurança da casa vestido: os membros de blocos redondos (no jogo, o boneco do Roblox) e as peças do Blender nos lugares do GuardLook."""
    look = row["look"]
    tall, wide, deep = look["Scale"]
    head = look.get("Head", 1)
    color = lambda c: "%02X%02X%02X" % tuple(c)
    skin, shirt, pants = color(look["Skin"]), color(look["Shirt"]), color(look["Pants"])
    base = mul(floor, place(0, LEG * tall, 0))
    out, models, limbs = [], [], {}
    for name, cf in parts.items():
        if name == "HumanoidRootPart":
            continue
        x, y, z = SIZES[name]
        limbs[name] = [x * head, y * head, z * head] if name == "Head" else [x * wide, y * tall, z * deep]
        if "UpperArm" in name:
            tint = skin if look.get("BareArms") else shirt
        elif "LowerArm" in name:
            tint = skin if look.get("BareArms") or look.get("ShortSleeves") else shirt
        elif "Hand" in name:
            tint = color(look["Gloves"]) if look.get("Gloves") else skin
        elif "Foot" in name:
            tint = color(look["Shoes"])
        elif "LowerLeg" in name:
            tint = color(look["Boots"]) if look.get("Boots") else skin if look.get("Shorts") else pants
        elif name == "LowerTorso":
            tint = color(look.get("Hips") or look["Pants"])
        else:
            tint = skin if name == "Head" else pants if "Leg" in name else shirt
        out.append(abertura.part(5, mul(base, cf), limbs[name], tint, radius=0.36 if name == "Head" else 0.12))
    for g in row["gear"]:
        for side in ("Right", "Left") if g.get("both") else ("",):
            limb = g["part"].replace("Right", side) if side else g["part"]
            by = [a / b for a, b in zip(limbs[limb], g["base"])]
            spot = mul(mul(base, parts[limb]), place(*(o * k for o, k in zip(g["offset"], by))))
            turn = place(0, 0, 0, 0, 180) if side == "Left" and g["both"] == "Turn" else place(0, 0, 0)
            rx, ry, rz = g["rot"]
            models.append(dict(name=g["name"], at=mul(mul(spot, turn), place(0, 0, 0, rx, ry, rz)), scale=by, moves={}, colors={}, alphas={}))
    return out, models


def dressed(asks, folder):
    """[ (kind, chão, ato, t) ] -> [ (peças, modelos) ]"""
    rows = abertura.lune("guardas.luau", [dict(keeper=k, act=act, t=t) for k, _, act, t in asks], folder)
    posed = abertura.lune("poses.luau", [dict(base=r["pose"], scale=r["look"]["Scale"]) for r in rows], folder)
    return [keeper(k, floor, r, p["parts"]) for (k, floor, _, _), r, p in zip(asks, rows, posed)]


def post(data, out, opts, folder, levels):
    """Os seguranças no posto, um do lado do outro (na foto, no gramado)."""
    plot = frame_of_plot(data, 2)
    act = opts.get("ato", "Idle")
    times = [float(v) for v in opts.get("tempos", "0.3").split(",")]
    frames = []
    for t in times:
        bodies = dressed([(KEEPERS[n - 1], mul(plot, place(3.6 * (i - (len(levels) - 1) / 2), 0, 14, 0, 180)), act, t) for i, n in enumerate(levels)], folder)
        far = 9 + 2.6 * len(levels)
        frames.append(dict(parts=[p for b in bodies for p in b[0]], models=[m for b in bodies for m in b[1]], cam=aim(plot, (0.8, 4.4, 14 + far), (0, 3, 14), 36)))
    files = shoot(data, frames, ["" if "limpo" in opts else "%.2f s" % t for t in times], folder, dict(opts, tamanho=opts.get("tamanho", "1200x560")), plot)
    sheet(files, int(opts.get("colunas", 1)), os.path.join(out, "posto_%s.jpg" % act))


def close(data, out, opts, folder, levels):
    """Cada segurança de perto, em alguns momentos do que ele faz parado."""
    plot = frame_of_plot(data, 2)
    act = opts.get("ato", "Idle")
    times = [float(v) for v in opts.get("tempos", "0.3,0.95,1.09").split(",")]
    side = float(opts.get("lado", 2.2))
    asks, frames, names = [(KEEPERS[n - 1], mul(plot, place(6, 0, 17, 0, 180)), act, t) for n in levels for t in times], [], []
    for (kind, *_, t), b in zip(asks, dressed(asks, folder)):
        frames.append(dict(parts=b[0], models=b[1], cam=aim(plot, (6 + side, 3.7, 25.6), (6, 2.9, 17), 40)))
        names.append("" if "limpo" in opts else "%s %.2f" % (kind[4:], t))
    sheet(shoot(data, frames, names, folder, dict(opts, tamanho=opts.get("tamanho", "420x420")), plot), int(opts.get("colunas", len(times))), os.path.join(out, "perto_%s.jpg" % act))


def door(plot, row, colors):
    """A porta da casa aberta (row["door"], 0 a 1), com a luz de dentro no vão."""
    at = mul(plot, place(0, 0, -2))
    leaf = mul(mul(mul(at, place(0, 3.4, -0.4)), place(-2, 0, 0, 0, row["swing"] * row["door"])), place(2, 0, 0))
    x, y, z, w, h = row["plane"]
    return [dict(name="Porta", at=leaf, scale=1, moves={}, colors=colors, alphas={})], [abertura.part(1, mul(at, place(x, y, z)), (w, h, 0.1), "FFD98A", "Neon", 0.1, 0)]


def stars(head, cam, t):
    """As estrelinhas de quem está tonto (FX.Dizzy)."""
    out = []
    for k in range(3):
        a = math.radians(k * 120) + t * 5
        spot = [head[0] + math.cos(a) * 1.5, head[1] + 1.5 + 0.2 * math.sin(a * 2), head[2] + math.sin(a) * 1.5]
        face = place(*spot, 0, math.degrees(math.atan2(cam[0] - spot[0], cam[2] - spot[2])))
        out += [abertura.part(1, mul(face, place(0, 0, 0, 0, 0, spin + k * 9)), (0.62, 0.16, 0.08), "FFD63D", "Neon") for spin in (0, 60, 120)]
    return out


def flight(data, out, opts, folder, levels):
    """O ladrão jogado para fora: na rua, com o segurança na soleira. O corpo do ladrão é o de estudo; no jogo é o avatar da pessoa."""
    n = levels[0] if "niveis" in opts else 3
    plot = frame_of_plot(data, 2)
    fps = int(opts.get("fps", 24))
    times = [i / fps for i in range(int(2.3 * fps))] if "filme" in opts else [float(v) for v in opts.get("tempos", "0.06,0.3,0.6,0.9,1.25,1.8").split(",")]
    rows = abertura.lune("guardas.luau", [dict(toss=t) for t in times], folder)
    posed = abertura.lune("poses.luau", [dict(base=r["pose"]) for r in rows], folder)
    come = lambda t: max(0, min(1, (t - 0.25) / 0.35)) * (1 - max(0, min(1, (t - 1.48) / 0.28)))  # como o HomeToss
    guards = dressed([(KEEPERS[n - 1], mul(plot, place(0, 0.35, -4.6 + 3.4 * come(t), 0, 180)), "Dust", max(0, t - 0.95)) for t in times], folder)
    frames = []
    built = "Plot2/Built/"
    colors = next(s["colors"] for s in data["swaps"] if s["model"] == built + "Porta")
    data = dict(data, swaps=[s for s in data["swaps"] if not (s["model"].startswith(built) and s["name"].startswith(("Porta", "Trava")) and s["name"] != "Portao1")])
    for t, r, p, g in zip(times, rows, posed, guards):
        c = r["cam"]
        leaf, glow = door(plot, r, colors)
        root, cam = mul(plot, r["at"]), aim(plot, c[:3], c[3:6], c[6])
        g = (g[0] + glow + stars(mul(root, p["parts"]["Head"])[:3], cam, t), g[1] + leaf)
        frames.append(dict(parts=abertura.body(dict(who="Robber", bare=False), mul(plot, r["at"]), p["parts"], SIZES)[0] + g[0], models=g[1], cam=aim(plot, c[:3], c[3:6], c[6])))
    files = shoot(data, frames, ["" if "limpo" in opts or "filme" in opts else "%.2f s" % t for t in times], folder, dict(opts, tamanho=opts.get("tamanho", "720x405")), plot)
    if "filme" in opts:
        return files
    else:
        sheet(files, int(opts.get("colunas", 3)), os.path.join(out, "voo.jpg"))


def indoors(data, out, opts, folder, levels):
    """A primeira metade: no salão, a câmera no chão ao lado de quem caiu e o segurança enchendo a tela (o golpe acabou de ser dado)."""
    home = int(opts.get("casa", 2))
    w, h = map(int, opts.setdefault("tamanho", "720x405").split("x"))
    hall = abertura.lune("casa", dict(kind="Raid", time=1.1, first=True, **{"from": [2.4, 7.5]}, back=12.5, level=home, neon=casa.neon(home), times=[0], w=w, h=h, locks=0), folder)
    world = casa.scene_of(data, hall, dict(level=home, kind="Raid", model=True))
    swaps, parts, lamps = casa.dress(hall, casa.hero_items(hall, ["QuadroFamoso", "CoroaReal", "AneldeDiamante"]) if "trofeus" in opts else [], home, True, 0, raid=True)
    world["swaps"], world["lights"] = swaps, world["lights"] + lamps
    world["parts"] += parts
    times = [i / int(opts.get("fps", 24)) for i in range(round(0.9 * int(opts.get("fps", 24))))] if "filme" in opts else [float(v) for v in opts.get("tempos", "0.05,0.45,0.85").split(",")]
    frames, names = [], []
    fallen, stand = [1.2, 0, -14.4], [0, 0, -19.4]
    asks = [(KEEPERS[n - 1], place(stand[0], 0, stand[2], 0, 180 + math.degrees(math.atan2(fallen[0] - stand[0], fallen[2] - stand[2]))), "Loom", t) for n in levels for t in times]
    for (kind, floor, _, _), body, i in zip(asks, dressed(asks, folder), range(len(asks))):
        t = times[i % len(times)]
        tall = 5.2 * SCALES[kind]
        row = abertura.lune("guardas.luau", [dict(inside=t, fallen=fallen, guard=stand, tall=tall), dict(toss=2)], folder)
        lying = abertura.lune("poses.luau", [dict(base=row[1]["pose"])], folder)[0]["parts"]
        c = row[0]["cam"]
        thief = abertura.body(dict(who="Robber", bare=False), mul(place(fallen[0], 0.62, fallen[2], 0, 20), place(0, 0, 0, 90, 0, 0)), lying, SIZES)[0]
        frames.append(dict(parts=thief + body[0], models=body[1], cam=[*c[:3], *c[3:6], c[6], 0]))
        names.append("" if "limpo" in opts or "filme" in opts else "%s %.2f" % (kind[4:], t))
    files = shoot(world, frames, names, folder, dict(opts, hora=str(hall["world"]["Clock"])), None)
    if "filme" in opts:
        return files
    sheet(files, int(opts.get("colunas", len(times))), os.path.join(out, "dentro.jpg"))


SCALES = dict(CasaZe=0.86, CasaNeide=0.76, CasaTonhao=1.28, CasaTrovao=1.04, CasaCavaleiro=1.2)


HITS = dict(CasaZe="taco_madeira", CasaNeide="chinelo", CasaTonhao="soco", CasaTrovao="soco", CasaCavaleiro="taco_aluminio")
CUES = [(0, "golpes/arremesso", 0.8, 0.62), (0.02, "golpes/taco_madeira", 0.5, 0.55), (0.12, "golpes/apito_voo", 0.55, 1), (0.95, "golpes/maos", 0.5, 1),
        (1.0, "golpes/taco_madeira", 0.75, 0.7), (1.25, "boing", 0.35, 0.8), (2.0, "golpes/taco_madeira", 0.45, 0.45)]  # os CUES do HomeToss


def scene(data, out, opts, folder, levels):
    """A cena inteira em filme, com os sons: dentro (0,9 s) e fora."""
    fps = int(opts.setdefault("fps", "24"))
    opts = dict(opts, filme="", tamanho=opts.get("tamanho", "1280x720"))
    level = levels[0] if "niveis" in opts else 3
    files, inside = [], os.path.join(folder, "dentro")
    os.makedirs(inside)
    for part in (indoors(data, out, dict(opts), inside, [level]), flight(data, out, dict(opts, niveis=str(level)), folder, [level])):
        files += part
    pictures = os.path.join(folder, "todos")
    os.makedirs(pictures)
    for i, f in enumerate(files):
        os.rename(f, os.path.join(pictures, "q%04d.%s" % (i, f.rsplit(".", 1)[1])))
    cues = [(0, "golpes/" + HITS[KEEPERS[level - 1]], 0.9, 1)] + [(0.9 + t, *row) for t, *row in CUES]
    movie(pictures, len(files), files[0].rsplit(".", 1)[1], cues, fps, os.path.join(out, "cena_%d.mp4" % level))


def movie(pictures, count, kind, cues, fps, path):
    """Os quadros da pasta (q0000...) viram um mp4 com os sons: cues = [(segundo, arquivo de art/sons, volume, velocidade)]."""
    sons = os.path.join(abertura.HERE, "..", "..", "art", "sons")
    args, chain = [], []
    for i, (t, name, volume, speed) in enumerate(cues):
        args += ["-i", os.path.join(sons, name + ".ogg")]
        chain.append("[%d:a]aformat=channel_layouts=mono,asetrate=%d,aresample=48000,volume=%.2f,adelay=%d[a%d]" % (i + 1, 44100 * speed, volume, t * 1000, i))
    chain.append("".join("[a%d]" % i for i in range(len(cues))) + "amix=inputs=%d:normalize=0,volume=4dB,alimiter=limit=0.5:level=disabled[a]" % len(cues))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(pictures, "q%04d." + kind), *args, "-filter_complex", ";".join(chain),
                    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-t", "%.3f" % (count / fps), path], check=True)
    print(path)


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


GRASS = -0.15  # a grama fica um tiquinho abaixo do piso do terreno (no jogo, o Show.Sink afunda a pata nela)


def turns(data, out, opts, folder, levels):
    """O biscoito de ouro: ele abocanha, sobe girando e cai transformado. --de = quem ele era; --niveis = em quem ele se transforma (6 a 10, ou 1 a 5 de volta)."""
    was, fps = int(opts.get("de", 1)), int(opts.get("fps", 30))
    info = abertura.lune("guardas.luau", [dict(beats=1)], folder)[0]
    beats = info["beats"]
    for n in levels:
        plot = frame_of_plot(data, PLOT_OF[was])
        x, z, yaw = rest()
        home = mul(plot, place(x, GRASS, z, 0, yaw))
        times = [i / fps for i in range(round(info["length"] * fps))] if "filme" in opts else [float(v) for v in opts.get("tempos",
            "0,0.3,0.52,0.7,0.85,1.1,1.3,1.5,1.95,2.5,2.85,3,3.15,3.3,3.5,3.75,4,4.3,4.7,5.3").split(",")]
        frames, after = [], float(opts.get("depois", 0))
        asks = [dict(change=[was, n], t=t) for t in times]
        if "filme" in opts:  # --depois=3: mais três segundos dele em casa, com a câmera dando uma volta nele
            asks += [dict(after=[was, n], t=i / fps, last=after, turn=float(opts.get("volta", 58))) for i in range(round(after * fps))]
        for row in abertura.lune("guardas.luau", asks, folder):
            models, parts, lamps = [], [], []
            for key, level in (("old", was), ("new", n)):
                if row.get(key):
                    models.append(dict(dog(level, mul(home, row[key]["at"]), row[key]), scale=row[key]["scale"]))
            if row.get("biscuit"):
                models.append(dict(name="BiscoitoOuro", at=mul(home, row["biscuit"]), scale=1, moves={}, colors={}, alphas={}))
            tint = "%06X" % row.get("tint", 0)
            if row.get("glow"):  # como o HomeDogs: uma bola Neon e a luz dela
                g = row["glow"]
                spot = mul(home, place(*g["at"]))
                parts.append(abertura.part(0, spot, [g["size"]] * 3, tint, "Neon", 1 - g["alpha"], 0))
                lamps.append([*spot[:3], int(tint, 16), 26, 5 * g["alpha"]])
            if row.get("ring"):
                g = row["ring"]
                parts.append(abertura.part(2, mul(home, place(0, 0.12, 0, 0, 0, 90)), (0.08, g["size"], g["size"]), tint, "Neon", 1 - g["alpha"], 0))
            for g in row.get("sparks") or []:
                if "leve" in opts and g.get("extra"):  # como num celular fraco: metade das faíscas
                    continue
                parts.append(abertura.part(0, mul(home, place(*g["at"])), [g["size"]] * 3, "%06X" % g["color"] if g.get("color") else tint,
                    "SmoothPlastic" if g.get("matte") else "Neon", 1 - g["alpha"], 0))
            c = row["cam"]
            frames.append(dict(models=models, parts=parts, lights=lamps, cam=aim(home, c[:3], c[3:6], c[6])))
        name = "transforma_%d_%d" % (was, n)
        some = tempfile.mkdtemp(dir=folder)
        size = opts.get("tamanho", "1280x720" if "filme" in opts else "480x270")
        names = [""] * len(frames) if "limpo" in opts or "filme" in opts else ["%.2f s" % t for t in times]
        files = shoot(data, frames, names, some, dict(dict(brilho=0.3, neon=0.85, sombra=60), **dict(opts, tamanho=size)), plot)
        if "filme" in opts:
            cues = [(beats["Bite"], "golpes/fera_croc", 1, 1), (beats["Rise"], "golpes/fera_sobe", 1, 1), (beats["Born"], "golpes/fera_nasce", 1, 1), (beats["Land"], "golpes/caixa_cai", 0.5, 1),
                    (beats["Pose"], "golpes/latido", 1, info["voice"][n - 1])]
            movie(os.path.join(some, "q"), len(files), files[0].rsplit(".", 1)[1], cues, fps, os.path.join(out, name + ".mp4"))
        else:
            sheet(files, int(opts.get("colunas", 5)), os.path.join(out, name + ".jpg"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    with open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    out = os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    levels = [int(v) for v in opts.get("niveis", "1,2,3,4,5").split(",")]
    with tempfile.TemporaryDirectory() as folder:
        dict(jeitos=ways, quintal=yard, chegada=arrive, transforma=turns, posto=post, perto=close, voo=flight, dentro=indoors, cena=scene)[args[2]](data, out, opts, folder, levels)


if __name__ == "__main__":
    main()
