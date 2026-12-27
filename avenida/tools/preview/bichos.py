#!/usr/bin/env python3
"""
Fotos de estudo dos bichos da rua e do mar (Config.CritterLook) no mapa da prévia: os de juntas, nas poses do CritterMoves, e os de hoje, de corpo duro.

    AVENIDA_MODELS_DIR=<pasta dos FBX> python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/bichos.py mapa.json <pasta> retratos [--so=Pombo,Gato]     bichos.jpg: cada um de perto, fazendo o que é dele
    python3 avenida/tools/preview/bichos.py mapa.json <pasta> antes [--so=...]               antes_e_depois.jpg: no mesmo lugar, o de hoje e o novo
    python3 avenida/tools/preview/bichos.py mapa.json <pasta> filme [--so=...]               em_movimento.jpg: oito quadros do passo, do voo ou do salto
    python3 avenida/tools/preview/bichos.py mapa.json <pasta> manias [--so=...]              manias.jpg: o que cada um faz além de andar
    python3 avenida/tools/preview/bichos.py mapa.json <pasta> natal [--so=...]               natal.jpg: os da rua e da areia de gorro

É ESTUDO: a luz é a da prévia. As poses são as do jogo (bichos.luau lê o CritterMoves e o Config). A prova é no Roblox.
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

mul, place, part = abertura.mul, abertura.place, abertura.part
FONT = os.path.join(abertura.AVENIDA, "art", "blender", "fontes", "LuckiestGuy-Regular.ttf")
NAVY, WHITE, CORAL, GREEN, GOLD = "#141A30", "#FFFFFF", "#FF8573", "#86EF86", "#FFD23C"
ORDER = ["Pombo", "Caranguejo", "Cachorro", "Gato", "Gaivota", "Golfinho", "Peixe"]
NAMES = {"Pombo": "POMBO", "Caranguejo": "CARANGUEJO", "Cachorro": "CÃO DE RUA", "Gato": "GATO DE RUA", "Gaivota": "GAIVOTA", "Golfinho": "GOLFINHO",
         "Peixe": "PEIXE"}
# onde cada um é fotografado: o chão (ou a linha d'água, ou o ar), para onde ele olha (graus) e a zona da luz
SPOTS = {"Pombo": ((0.6, 0.2, -37.4), 145, 0), "Caranguejo": ((386, 0, -79.5), 135, 2), "Cachorro": ((224.6, 0.3, -30.7), 135, 2), "Gato": ((-15.2, 0.3, -9), 70, 0),
         "Gaivota": ((355, 36, -124), 110, 2), "Golfinho": ((396, -0.8, 156), 90, 2), "Peixe": ((404, -0.8, 132), 90, 2)}
LEAPS = {"Golfinho": dict(Length=16, Height=6, Depth=3), "Peixe": dict(Length=7, Height=3.2, Depth=1.2)}  # Config.WorldLife.Dolphin e Fish
FISH = ["FF9628", "FFD232", "46AAFF", "FF69A0", "78DC6E"]
SCALE = {"Gaivota": 1.1}  # Config.WorldLife.Gulls.Size


def looks():
    with tempfile.TemporaryDirectory() as folder:
        return abertura.lune("bichos.luau", [], folder)


def poses(asks, folder):
    """[ (bicho, [ [estado, t, speed], ... ], gordo?) ] -> as peças de cada pose, no quadro do modelo."""
    return abertura.lune("bichos.luau", [dict(kind=a[0], acts=a[1], fat=len(a) > 2 and a[2]) for a in asks], folder)["frames"]


def leap(kind, at, yaw, u):
    """O lugar no arco do salto (as contas do WorldLifeRules.Leap), com o nariz na direção do voo."""
    c = LEAPS[kind]
    rise = c["Height"] + c["Depth"]
    up, along = -c["Depth"] + rise * 4 * u * (1 - u), c["Length"] * (u - 0.5)
    pitch = math.degrees(math.atan2(rise * 4 * (1 - 2 * u), c["Length"]))
    return mul(mul(place(*at, 0, yaw), place(0, up, -along)), place(0, 0, 0, pitch))


def model(kind, at, moves, tones=None, extra=False):
    """O bicho novo em `at`, na pose. O que só um em cada OneIn leva (o chinelo da gaivota) some dos outros."""
    look = LOOKS[kind]
    return dict(name=look["Model"], at=at, scale=SCALE.get(kind, 1), moves=moves, colors={}, alphas={look["Extra"]: 1} if look.get("Extra") and not extra else {},
                tones=tones or {})


def hat(kind, at, moves):
    """O gorro de Natal na cabeça dele, que vai junto com a junta (a conta do Critters.addHat)."""
    h = LOOKS[kind]["Hat"]
    head = moves.get(h.get("On", "Cabeca"), place(0, 0, 0))
    return dict(name="GorroNatal", at=mul(mul(at, head), place(*h["At"], h["Tilt"])), scale=h["Scale"], moves={}, colors={}, alphas={})


def today(kind, at):
    """O de hoje: duro, na pose do desenho."""
    return dict(name=LOOKS[kind]["Old"], at=at, scale=1, moves={}, colors={}, alphas={})


def painted(color):
    """As cores do peixe do cardume (Config.CritterLook.Peixe.Paint: o quanto cada tom escurece a cor dele)."""
    rgb = [int(color[i:i + 2], 16) for i in (0, 2, 4)]
    return {tone: "%02X%02X%02X" % tuple(round(v * (1 - dark)) for v in rgb) for tone, dark in LOOKS["Peixe"]["Paint"].items()}


def old_gull(at, wing, size=1.1):
    """A gaivota de hoje, de peças simples (WorldLife.luau): wing = o quanto a asa subiu, em graus."""
    def put(shape, cf, box, color):
        spot = mul(at, [v * size for v in cf[:3]] + cf[3:])
        return part(shape, spot, [v * size for v in box], color)

    out = [put(0, place(0, 0, 0), (0.75, 0.7, 2.3), "F6F6F2"), put(0, place(0, 0.22, -1.05), (0.62, 0.62, 0.62), "F6F6F2"),
           put(1, place(0, 0.16, -1.5), (0.14, 0.12, 0.5), "FFBE28"), put(1, place(0, 0.05, 1.3), (0.55, 0.08, 0.7), "CCD2DC")]
    for side in (1, -1):
        hinge = mul(place(side * 0.3, 0.18, -0.15), place(0, 0, 0, 0, 0, side * wing))
        out += [put(1, mul(hinge, place(side * 1, 0, 0)), (2, 0.09, 0.85), "CCD2DC"), put(1, mul(hinge, place(side * 2.5, 0, 0)), (1, 0.08, 0.62), "343842")]
    return out


def around(data, at, reach=110):
    """O mapa em volta do lugar, sem os bichos do mar que a prévia já põe (são os de hoje)."""
    return dict(data, swaps=[s for s in data["swaps"] if math.dist((s["pos"][0], s["pos"][2]), (at[0], at[2])) < reach], life=dict(data["life"], gulls=[], leaps=[]))


def shoot(data, kind, frames, size, folder):
    """frames = [ dict(models, parts, eye, look, lens) ], com a câmera no quadro do lugar do bicho. Devolve as fotos."""
    at, yaw, zone = SPOTS[kind]
    base = place(*at, 0, yaw)
    out = []
    for f in frames:
        cam = [*mul(base, place(*f["eye"]))[:3], *mul(base, place(*f["look"]))[:3], f["lens"], 0]
        out.append(dict(parts=f.get("parts", []), models=f.get("models", []), puffs=f.get("puffs", []), lights=[], cam=cam,
                        luz=dict(pos=cam[:3], target=cam[3:6], zone=zone, brilho=1, neon=1.5)))
    shots = tempfile.mkdtemp(dir=folder)
    cenas.shoot(around(data, at), out, out[0]["luz"], shots, dict(tamanho="%dx%d" % size, partes=1, hora="14"))
    return [Image.open(os.path.join(shots, n)).convert("RGB") for n in sorted(os.listdir(shots))]


# ------------------------------------------------------------------ o letreiro

def text(im, words, x, y, size, fill=WHITE):
    font = ImageFont.truetype(FONT, size)
    ImageDraw.Draw(im).text((x, y), words, fill=fill, font=font, anchor="mm", stroke_width=max(2, size // 9), stroke_fill=NAVY)


def band(width, words, fill, height=64):
    im = Image.new("RGB", (width, height), NAVY)
    text(im, words, width // 2, height // 2 + 3, int(height * 0.66), fill)
    return im


def stack(rows, gap=4):
    width = max(r.width for r in rows)
    big = Image.new("RGB", (width, sum(r.height for r in rows) + gap * (len(rows) - 1)), NAVY)
    y = 0
    for r in rows:
        big.paste(r, ((width - r.width) // 2, y))
        y += r.height + gap
    return big


def line(ims, gap=4):
    big = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), NAVY)
    x = 0
    for i in ims:
        big.paste(i, (x, 0))
        x += i.width + gap
    return big


def save(im, out, name):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, name)
    im.save(path, quality=91)
    print(path, im.size)


LOOKS = {}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    with open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    LOOKS.update(looks()["looks"])
    only = [k for k in ORDER if not opts.get("so") or k in opts["so"].split(",")]
    with tempfile.TemporaryDirectory() as folder:
        SHEETS[args[2]](data, args[1], only, folder, opts)


# ------------------------------------------------------------------ as cenas

# o retrato: os bichos de cada foto (onde, giro, o que faz) e a câmera, no quadro do lugar (o bicho olha para -Z)
HEROES = {
    "Pombo": dict(cast=[((-0.05, 0, -0.6), -24, [["Walk", 0.33, 0]]), ((-1.22, 0, 1.6), 6, [["Walk", 0.56, 0], ["Look", 0.5, 0]], True),
                        ((1.8, 0, 1.5), -132, [["Walk", 0.06, 0], ["Peck", 0.29, 0]])], eye=(-1.0, 1.9, -6.0), look=(0.15, 0.74, 0.4), lens=33),
    "Caranguejo": dict(cast=[((0, 0, 0), 16, [["Walk", 0.2, 0], ["Threat", 0.3, 1]])], eye=(-1.2, 1.7, -4.5), look=(-0.05, 0.78, 0), lens=38),
    "Cachorro": dict(cast=[((0, 0, 0), -26, [["Trot", 0.36, 1]])], eye=(-1.3, 1.75, -4.9), look=(-0.05, 0.98, 0.05), lens=36),
    "Gato": dict(cast=[((0, 0, 0), -52, [["Sit", 1.2, 1], ["Lick", 0.36, 1]])], eye=(1.5, 1.4, -3.7), look=(0.0, 0.82, 0.1), lens=36),
    "Gaivota": dict(cast=[((0, 0, 0), 80, [["Flap", 0.25, 1]], "extra")], eye=(-2.2, 1.9, -6.4), look=(-0.25, 0.35, 0), lens=40, bank=-6),
    "Golfinho": dict(cast=[(0.47, [["Leap", 0.47, 1]])], eye=(11.5, 7.2, -5.5), look=(0, 5.6, 0), lens=44),
    "Peixe": dict(cast=[(0.45, [["Leap", 0.45, 1]], 0, (0, 0, 0)), (0.27, [["Leap", 0.27, 1]], 1, (-0.8, 0, 1.9)), (0.66, [["Leap", 0.66, 1]], 3, (-1.6, 0, -1.3))],
                  eye=(8.6, 3.5, -2.6), look=(-0.4, 2.3, 0.25), lens=42),
}


def hero(kind, folder, take=None):
    """O quadro (sem a câmera do mundo) de um retrato."""
    take = take or HEROES[kind]
    at, yaw, _ = SPOTS[kind]
    base = place(*at, 0, yaw)
    models = []
    if kind in LEAPS:
        rows = poses([(kind, c[1]) for c in take["cast"]], folder)
        for c, moves in zip(take["cast"], rows):
            spot = mul(base, leap(kind, (0, 0, 0), 0, c[0]))
            if len(c) > 2:
                spot = mul(mul(base, place(*c[3])), leap(kind, (0, 0, 0), 0, c[0]))
            models.append(model(kind, spot, moves, painted(FISH[c[2]]) if len(c) > 2 else None))
    else:
        rows = poses([(kind, c[2], len(c) > 3 and c[3] is True) for c in take["cast"]], folder)
        for c, moves in zip(take["cast"], rows):
            models.append(model(kind, mul(base, place(*c[0], 0, c[1], take.get("bank", 0))), moves, extra=len(c) > 3 and c[3] == "extra"))
            if take.get("hat"):
                models.append(hat(kind, models[-1]["at"], moves))
    return dict(models=models, eye=take["eye"], look=take["look"], lens=take["lens"])


def retratos(data, out, only, folder, opts):
    tiles = {}
    for kind in only:
        size = tile(kind)
        tiles[kind] = shoot(data, kind, [hero(kind, folder)], (size[0] * 2, size[1] * 2), folder)[0].resize(size, Image.LANCZOS)
        text(tiles[kind], NAMES[kind], size[0] // 2, size[1] - 30, 34)
    save(grid(tiles), out, "bichos.jpg")


# de lado e de três quartos, sozinho, no mesmo lugar e com a mesma câmera: o de hoje e o novo
PAIRS = {
    "Pombo": dict(cast=[((0, 0, 0), -34, [["Walk", 0.33, 0]])], eye=(-1.0, 1.35, -3.3), look=(0, 0.7, 0.05), lens=34),
    "Caranguejo": dict(cast=[((0, 0, 0), 10, [["Walk", 0.2, 0], ["Threat", 0.3, 1]])], eye=(-1.0, 1.6, -4.1), look=(0, 0.72, 0), lens=38),
    "Cachorro": dict(cast=[((0, 0, 0), -30, [["Trot", 0.36, 1]])], eye=(-1.3, 1.75, -4.9), look=(-0.05, 0.95, 0.05), lens=36),
    "Gato": dict(cast=[((0, 0, 0), -34, [["Walk", 0.3, 1]])], eye=(-1.0, 1.4, -4.1), look=(0, 0.75, 0.1), lens=36),
    "Gaivota": dict(cast=[((0, 0, 0), 0, [["Flap", 0.3, 1]])], eye=(-3.6, 1.5, -6.4), look=(0, 0.5, 0), lens=46, bank=-10),
    "Golfinho": HEROES["Golfinho"],
    "Peixe": dict(cast=[(0.45, [["Leap", 0.45, 1]])], eye=(5.8, 3.8, -2.2), look=(0, 2.95, 0.15), lens=38),
}


def before(kind):
    """O bicho de hoje no lugar e com a câmera do PAIRS."""
    take, (at, yaw, _) = PAIRS[kind], SPOTS[kind]
    c, base = take["cast"][0], place(*SPOTS[kind][0], 0, SPOTS[kind][1])
    spot = mul(base, leap(kind, (0, 0, 0), 0, c[0])) if kind in LEAPS else mul(base, place(*c[0], 0, c[1], take.get("bank", 0)))
    cam = dict(eye=take["eye"], look=take["look"], lens=take["lens"])
    return dict(cam, parts=old_gull(spot, 24)) if kind == "Gaivota" else dict(cam, models=[today(kind, spot)])


def tile(kind):
    return (400, 400) if ORDER.index(kind) < 4 else (534, 400)


def grid(tiles):
    return stack([line([tiles[k] for k in row if k in tiles]) for row in (ORDER[:4], ORDER[4:]) if any(k in tiles for k in row)])


def antes(data, out, only, folder, opts):
    old, new = {}, {}
    for kind in only:
        size = tile(kind)
        a, b = shoot(data, kind, [before(kind), hero(kind, folder, PAIRS[kind])], (size[0] * 2, size[1] * 2), folder)
        for tiles, im in ((old, a), (new, b)):
            tiles[kind] = im.resize(size, Image.LANCZOS)
            text(tiles[kind], NAMES[kind], size[0] // 2, size[1] - 30, 32)
    a, b = grid(old), grid(new)
    save(stack([band(a.width, "ANTES", CORAL), a, band(a.width, "DEPOIS", GREEN), b]), out, "antes_e_depois.jpg")


# oito quadros de cada um: o que ele faz em cada quadro, e a câmera
def reel(kind):
    n = 8
    if kind == "Pombo":
        return [dict(cast=[((0, 0, 0), 76, [["Walk", 0.06 + i / n, 0]])], eye=(0, 1.0, -3.9), look=(0, 0.66, 0), lens=30) for i in range(n)]
    if kind == "PomboVoa":
        # a asa abre (0 a 1) na primeira batida; depois bate, e no fim plana
        acts = [["Fly", 0.0, 0.15], ["Fly", 0.25, 0.7], ["Fly", 0.5, 1], ["Fly", 0.75, 1], ["Fly", 1.0, 1], ["Fly", 1.25, 1], ["Fly", 1.5, 1], ["Glide", 0.5, 1]]
        return [dict(cast=[((0, 0.16 * i, 0), 38, [a])], eye=(0, 1.5, -5.6), look=(0, 1.2, 0), lens=34) for i, a in enumerate(acts)]
    if kind == "Caranguejo":
        return [dict(cast=[((0, 0, 0), 0, [["Walk", i / n, 1]])], eye=(0, 1.25, -4.6), look=(0, 0.6, 0), lens=34) for i in range(n)]
    if kind in ("Cachorro", "Gato"):
        far = 5.6 if kind == "Cachorro" else 5.0
        return [dict(cast=[((0, 0, 0), 70, [["Trot", i / n, 1]])], eye=(0, 1.3, -far), look=(0, 0.95 if kind == "Cachorro" else 0.8, 0), lens=30) for i in range(n)]
    if kind == "Gaivota":
        return [dict(cast=[((0, 0, 0), 30, [["Flap", i / n, 1]], "extra")], eye=(0, 1.6, -7.6), look=(0, 0.1, 0), lens=42) for i in range(n)]
    span = {"Golfinho": (0.12, 0.88), "Peixe": (0.14, 0.86)}[kind]
    out = []
    for i in range(n):
        u = span[0] + (span[1] - span[0]) * i / (n - 1)
        middle = leap(kind, (0, 0, 0), 0, u)
        eye = {"Golfinho": (15, 1.4, -2.5), "Peixe": (6.0, 0.7, -1.4)}[kind]
        out.append(dict(cast=[(u, [["Leap", u, 1]])], eye=(eye[0], middle[1] + eye[1], middle[2] + eye[2]), look=(0, middle[1], middle[2]), lens=36))
    return out


# (na tira, um fundo que não briga com a silhueta)
REEL_SPOTS = {"Pombo": ((0.6, 0.2, -37.4), 163, 0), "PomboVoa": ((0.6, 0.2, -37.4), 163, 0), "Cachorro": ((224.6, 0.3, -30.7), 144, 2), "Gaivota": ((355, 36, -124), 121, 2)}
REELS = ["Pombo", "PomboVoa", "Caranguejo", "Cachorro", "Gato", "Gaivota", "Golfinho", "Peixe"]
CALLED = dict(NAMES, Pombo="POMBO: O PASSO", PomboVoa="POMBO: O VOO", Caranguejo="CARANGUEJO: DE LADO", Cachorro="CÃO DE RUA: O TROTE", Gato="GATO DE RUA: O TROTE",
              Gaivota="GAIVOTA: A BATIDA DA ASA", Golfinho="GOLFINHO: O SALTO", Peixe="PEIXE: O SALTO")


def filme(data, out, only, folder, opts):
    rows = []
    for name in [r for r in REELS if r.replace("Voa", "") in only]:
        kind = name.replace("Voa", "")
        keep = SPOTS[kind]
        SPOTS[kind] = REEL_SPOTS.get(name, keep)
        ims = shoot(data, kind, [hero(kind, folder, take) for take in reel(name)], (450, 400), folder)
        SPOTS[kind] = keep
        row = line([im.resize((225, 200), Image.LANCZOS) for im in ims], 3)
        rows += [band(row.width, CALLED[name], GOLD, 40), row]
    save(stack(rows, 3), out, "em_movimento.jpg")


# o que cada um faz além de andar: { legenda, bicho, quadro }
MANIAS = [
    ("BICA O CHÃO", "Pombo", dict(cast=[((0.25, 0, 0), 66, [["Walk", 0.06, 0], ["Peck", 0.29, 0]])], eye=(-0.4, 1.2, -3.9), look=(-0.12, 0.42, 0), lens=34)),
    ("COME TODAS", "Pombo", dict(cast=[((0, 0, 0), 14, [["Walk", 0.56, 0], ["Look", 0.5, 0]], True)], eye=(-1.0, 1.2, -3.6), look=(0, 0.74, 0), lens=35)),
    ("CLAC, CLAC", "Caranguejo", dict(cast=[((0, 0, 0), 34, [["Walk", 0.1, 0], ["Stop", 0.155, 1]])], eye=(-1.2, 1.9, -4.2), look=(0, 0.6, 0), lens=36)),
    ("ESPERA O DONO", "Cachorro", dict(cast=[((0, 0, 0), -16, [["Sit", 1.2, 1]])], eye=(-1.3, 1.6, -4.7), look=(0, 0.95, 0.1), lens=36)),
    ("COÇA A ORELHA", "Cachorro", dict(cast=[((0, 0, 0), -62, [["Sit", 1.2, 1], ["Scratch", 0.5, 1]])], eye=(-1.0, 1.5, -4.7), look=(0.02, 0.88, 0.1), lens=37)),
    ("FAZ POSE", "Gato", dict(cast=[((0, 0, 0), 30, [["Sit", 1.2, 1]])], eye=(-0.9, 1.3, -4.1), look=(0, 0.88, 0.1), lens=36)),
    ("LAMBE A PATA", "Gato", dict(cast=[((0, 0, 0), 38, [["Sit", 1.2, 1], ["Lick", 0.66, 1]])], eye=(-0.9, 1.4, -4.1), look=(0, 0.88, 0.1), lens=36)),
    ("PROCURA O QUE ROUBAR", "Gaivota", dict(cast=[((0, 0, 0), 48, [["Flap", 0.1, 0.15], ["Glide", 8.2, 1]])], eye=(-1.0, -0.7, -6.4), look=(-0.1, 0.0, 0), lens=44, bank=10)),
    ("CAMBALHOTA", "Golfinho", dict(cast=[(0.52, [["Flip", 0.5, 1]])], eye=(12.5, 6.4, -3.5), look=(0, 5.6, 0), lens=42)),
    ("SE DEBATE", "Peixe", dict(cast=[(0.4, [["Leap", 0.32, 1]], 2, (0, 0, 0))], eye=(5.4, 3.7, -2.6), look=(0, 2.85, 0), lens=38)),
]


def manias(data, out, only, folder, opts):
    tiles = []
    for words, kind, take in MANIAS:
        if kind in only:
            im = shoot(data, kind, [hero(kind, folder, take)], (640, 640), folder)[0].resize((320, 320), Image.LANCZOS)
            text(im, words, 160, 296, 24)
            tiles.append(im)
    save(stack([line(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]), out, "manias.jpg")


# de gorro: no passo, na bicada, sentado (ele vai com a cabeça)
NATAL = [
    ("Pombo", dict(PAIRS["Pombo"], hat=True, look=(0, 0.8, 0.05), lens=37)),
    ("Pombo", dict(cast=[((0.25, 0, 0), 66, [["Walk", 0.06, 0], ["Peck", 0.255, 0]])], eye=(-0.4, 1.2, -3.9), look=(-0.12, 0.42, 0), lens=36, hat=True)),
    ("Caranguejo", dict(PAIRS["Caranguejo"], hat=True, look=(0, 0.86, 0), lens=42)),
    ("Cachorro", dict(HEROES["Cachorro"], hat=True, look=(-0.05, 1.1, 0.05), lens=40)),
    ("Gato", dict(PAIRS["Gato"], hat=True, look=(0, 0.9, 0.1), lens=40)),
]


def natal(data, out, only, folder, opts):
    save(line([shoot(data, kind, [hero(kind, folder, take)], (640, 640), folder)[0].resize((320, 320), Image.LANCZOS) for kind, take in NATAL if kind in only]),
         out, "natal.jpg")


SHEETS = {"retratos": retratos, "antes": antes, "filme": filme, "manias": manias, "natal": natal}

if __name__ == "__main__":
    main()
