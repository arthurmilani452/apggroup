#!/usr/bin/env python3
"""
Fotos de estudo da cena de abertura (Config.Opening): o mapa da prévia, com a câmera, os atores, os modelos e os efeitos de cada quadro.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/abertura.py mapa.json <pasta> [quadro:segundo ...]     # sem nada: dois instantes de cada quadro
        [--tamanho=390x844] [--hora=21] [--folha=folha.jpg] [--limpa]
    --hora = a hora do dia na base (no jogo é a da vez); --folha = junta todas numa folha só; --limpa = sem as palavras por cima

É ESTUDO DE COMPOSIÇÃO: os bonecos são de peças redondas (no jogo é o próprio avatar de quem joga, de máscara, e os policiais do mapa), a luz é
a da prévia e as palavras são desenhadas por cima. As contas são as do jogo (abertura.luau lê o OpeningRules e o Config; as poses são as do
BodyClips). A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.dirname(AVENIDA)
LUNE = os.path.expanduser("~/.local/bin/lune")
FONT = os.path.join(AVENIDA, "art", "capa", "Bangers-Regular.ttf")  # parente da LuckiestGuy do jogo, que é do Roblox

SHOTS = ["1:0.6", "1:1.4", "2:0.7", "2:1.7", "3:0.45", "3:1.6", "4:0.6", "4:1.75", "5:0.5", "5:1.75", "6:1.6", "6:3.45"]
WORDS = {"OPENING_ROB": "ROUBE!", "OPENING_RUN": "FUJA!"}
SKIN, SHOE, INK, WHITE = "F0C088", "3A2A28", "14182C", "FFFFFF"
HIP = 3.1  # do chão ao meio do boneco R15 padrão
ROBBER = dict(shirt="F4F1E6", pants="3B3F5E", stripe="2B2F4A")
COP = dict(shirt="2E63C8", pants="1E2A55", stripe=None)
FIX = {}  # os números do Config.Opening que o abertura.luau manda (as faixas, o saco, as luzes, a hora)


def lune(script, ask, folder):
    a, b = os.path.join(folder, "ida.json"), os.path.join(folder, "volta.json")
    with open(a, "w", encoding="utf-8") as f:
        json.dump(ask, f)
    subprocess.run([LUNE, "run", "avenida/tools/preview/" + script, a, b], cwd=ROOT, check=True)
    with open(b, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ contas

def mul(a, b):
    o = [0] * 12
    for r in range(3):
        m = a[3 + r * 3:6 + r * 3]
        o[r] = a[r] + sum(m[k] * b[k] for k in range(3))
        for c in range(3):
            o[3 + r * 3 + c] = sum(m[k] * b[3 + k * 3 + c] for k in range(3))
    return o


def place(x, y, z, rx=0, ry=0, rz=0):
    """CFrame.new(x, y, z) * CFrame.Angles(0, ry, 0) * CFrame.Angles(rx, 0, rz), em graus."""
    out = [x, y, z, 1, 0, 0, 0, 1, 0, 0, 0, 1]
    for axis, deg in (("y", ry), ("x", rx), ("z", rz)):
        if deg:
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            turn = {"y": [c, 0, s, 0, 1, 0, -s, 0, c], "x": [1, 0, 0, 0, c, -s, 0, s, c], "z": [c, -s, 0, s, c, 0, 0, 0, 1]}[axis]
            out = mul(out, [0, 0, 0, *turn])
    return out


def facing(at, look):
    """Um CFrame em `at` com o -Z apontando para `look` (o CFrame.lookAt)."""
    f = [look[i] - at[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in f)) or 1
    f = [v / n for v in f]
    side = [-f[2], 0, f[0]]
    n = math.hypot(side[0], side[2]) or 1
    side = [v / n for v in side]
    up = [side[1] * f[2] - side[2] * f[1], side[2] * f[0] - side[0] * f[2], side[0] * f[1] - side[1] * f[0]]
    return [*at, side[0], up[0], -f[0], side[1], up[1], -f[1], side[2], up[2], -f[2]]


# ------------------------------------------------------------------ peças

def part(shape, cf, size, color, material="SmoothPlastic", alpha=0, cast=1, radius=None):
    return [shape, *cf, *size, int(color, 16), material, alpha, cast] + ([radius] if radius is not None else [])


def run_pose(phase, lean=8):
    """Uma passada da corrida (no jogo é a animação de correr do Roblox)."""
    s, c = math.sin(phase), math.cos(phase)
    return {
        "Root": [-lean, 0, 0, 0, 0.12 * abs(c), 0], "Waist": [-6, 10 * s, 0], "Neck": [10, -8 * s, 0],
        "RightHip": [18 + 52 * s, 0, 0], "RightKnee": [-(24 + 66 * max(0, -s) + 20 * max(0, c)), 0, 0],
        "LeftHip": [18 - 52 * s, 0, 0], "LeftKnee": [-(24 + 66 * max(0, s) + 20 * max(0, -c)), 0, 0],
        "RightShoulder": [-58 * s, 0, 8], "RightElbow": [84, 0, 0], "LeftShoulder": [58 * s, 0, -8], "LeftElbow": [84, 0, 0],
    }


STAND = {"RightShoulder": [4, 0, 6], "LeftShoulder": [4, 0, -6], "RightElbow": [10, 0, 0], "LeftElbow": [10, 0, 0]}


def body(actor, base, parts, sizes):
    """As peças de um ator, no mundo, e o tronco dele (bare: já é o boneco de verdade, sem a máscara)."""
    look = ROBBER if actor["who"] == "Robber" else COP
    out = []
    for name, cf in parts.items():
        if name == "HumanoidRootPart":
            continue
        color = SKIN if name == "Head" or "Hand" in name else SHOE if "Foot" in name else look["pants"] if "Leg" in name or name == "LowerTorso" else look["shirt"]
        k = 0.96 if "Arm" in name or "Leg" in name else 1
        size = [sizes[name][0] * k, sizes[name][1] * (1.12 if "Arm" in name or "Leg" in name else 1), sizes[name][2] * k]
        out.append(part(5, mul(base, cf), size, color, radius=0.42 if name == "Head" else 0.14 if "Hand" in name or "Foot" in name else 0.26))

    def on(limb, x, y, z, size, color, shape=5, radius=0.1, material="SmoothPlastic", turn=0):
        out.append(part(shape, mul(mul(base, parts[limb]), place(x, y, z, 0, 0, turn)), size, color, material, radius=radius))

    if actor["bare"]:
        for k in (-0.25, 0.25):
            on("Head", k, 0.1, -0.58, (0.2, 0.28, 0.06), INK, radius=0.03)
        on("Head", 0, 0.5, 0.04, (1.26, 0.4, 1.26), "6B4030", radius=0.18)
    elif look is ROBBER:
        on("Head", 0, 0.14, 0, (1.2, 0.4, 1.2), INK, radius=0.18)
        for k in (-0.25, 0.25):
            on("Head", k, 0.14, -0.6, (0.3, 0.26, 0.06), WHITE, radius=0.03)
            on("Head", k * 0.86, 0.12, -0.635, (0.13, 0.16, 0.04), INK, radius=0.02)
        on("Head", 0, 0.52, 0, (1.24, 0.34, 1.24), "2B2F4A", radius=0.16)
        on("Head", 0, 0.74, 0, (1.0, 0.3, 1.0), "2B2F4A", radius=0.14)
    if look is ROBBER:
        for k in (-0.5, 0.02, 0.54):
            on("UpperTorso", 0, k, 0, (1.98, 0.24, 1.04), look["stripe"], radius=0.1)
        for side in ("Left", "Right"):
            for limb, k in (("UpperArm", 0.1), ("LowerArm", 0.0)):
                on(side + limb, 0, k, 0, (1.0, 0.24, 1.0), look["stripe"], radius=0.1)
    if look is COP:
        for k in (-0.25, 0.25):
            on("Head", k, 0.1, -0.58, (0.2, 0.28, 0.06), INK, radius=0.03)
        on("Head", 0, 0.6, 0, (1.36, 0.4, 1.36), "16204A", radius=0.18)
        on("Head", 0, 0.42, -0.72, (1.1, 0.12, 0.6), "0E1430", radius=0.05)
        on("Head", 0, 0.62, -0.68, (0.34, 0.28, 0.08), "FFC83D", radius=0.04)
        on("UpperTorso", -0.5, 0.3, -0.5, (0.36, 0.42, 0.08), "FFC83D", radius=0.04)
        on("LowerTorso", 0, 0.12, 0, (2.04, 0.3, 1.06), INK, radius=0.08)
        on("LowerTorso", 0, 0.12, -0.52, (0.4, 0.3, 0.08), "FFC83D", radius=0.04)
    on("Head", 0, -0.24, -0.575, (0.42, 0.09, 0.05), "7A3B2E", radius=0.02)
    return out, mul(base, parts["UpperTorso"])


def lid_parts(cf):
    """A tampa do bueiro: aro claro, miolo escuro e as barras (a do Opening.luau)."""
    flat = mul(cf, place(0, 0, 0, 0, 0, 90))
    out = [part(2, flat, (0.26, 2.9, 2.9), "A2A4AC"), part(2, flat, (0.3, 2.4, 2.4), "3A3C46")]
    for x in (-0.84, -0.42, 0, 0.42, 0.84):
        out.append(part(5, mul(cf, place(x, 0, 0)), (0.2, 0.36, 2 * math.sqrt(1.12 ** 2 - x * x)), "80828F", radius=0.05))
    return out


# ------------------------------------------------------------------ um quadro

def frame_of(f, posed, sizes, home):
    parts, swaps, lights, cones, spots = [], [], [], [], []
    base = home if f["base"] else place(0, 0, 0)

    def spot(p):  # um ponto do quadro, no mundo
        return mul(base, place(*p))[:3]

    def model(name, cf, scale=1, moves=()):
        swaps.append(dict(name=name, model="Abertura/%d" % len(swaps), pos=cf[:3], rot=cf[3:], yaw=0, scale=scale, colors={}, alphas={}, moves=list(moves)))

    for actor, pose in zip(f["actors"], posed):
        x, y, z = actor["at"]
        root = mul(base, place(x, y + HIP, z, 0, actor["yaw"]))
        rows, torso = body(actor, root, pose["parts"], sizes)
        parts += rows
        if actor["who"] == "Robber" and not actor["bare"]:
            bx, by, bz = FIX["bag"]["At"]  # o fundo do saco; o modelo da foto é posto pelo meio
            model("Malote", mul(torso, place(bx, by + 0.85 * FIX["bag"]["Scale"], bz)), FIX["bag"]["Scale"])
    if f.get("fill"):  # a luz que anda com ele, do lado da câmera
        fill = FIX["fill"]
        lights.append([*spot(f["fill"]), int("%02X%02X%02X" % tuple(fill["Color"]), 16), fill["Range"], fill["Brightness"]])
    first = f["first"]
    where = {}
    for p in f["props"]:
        x, y, z = p["at"]
        tilt = p.get("tilt") or [0, 0]
        cf = mul(mul(base, place(x, y, z, tilt[0], p["yaw"], tilt[1])), place(0, 0, 0, 0, p["turn"]))
        where[p["key"]] = cf
        k = p["scale"]
        model(p["model"], cf, k, p["moves"])
        if p.get("siren") and p["model"] == "Helicoptero":
            for side, color, lit in ((-1.36, 0xFF2828, first), (1.36, 0x2F6BFF, not first)):
                if lit:
                    lights.append([*mul(cf, place(side, 5.6, 0.35))[:3], color, 16, 1.2])
        elif p.get("siren"):
            for side, color, lit in ((-0.74, "FF2828", first), (0.74, "2F6BFF", not first)):
                parts.append(part(5, mul(cf, place(side * k, 3.98 * k, -0.6 * k)), (1.36 * k, 0.62 * k, 0.9 * k), color, "Neon" if lit else "SmoothPlastic", 0 if lit else 0.15, radius=0.2 * k))
                if lit:
                    lights.append([*mul(cf, place(side * k, 5.2 * k, -0.6 * k))[:3], int(color, 16), 24, 1.7])
    for x, y, z, size, *color in f["puffs"]:
        tone = "%02X%02X%02X" % tuple(color[0]) if color and color[0] else "F2EFEA"
        parts.append(part(0, [*spot([x, y, z]), 1, 0, 0, 0, 1, 0, 0, 0, 1], (size, size, size), tone, "SmoothPlastic", 0, 0))
    for x, y, z, vx, vy, vz, size in f["sparks"]:
        cf = facing(spot([x, y, z]), spot([x + vx, y + vy, z + vz]))
        parts.append(part(5, cf, (0.16 * size, 0.16 * size, 1.5 * size), "FFC246", "Neon", 0, 0, 0.05))
    w, h, d = FIX["note"]
    for x, y, z, rx, ry, rz in f["cash"]:
        cf = mul(base, place(x, y, z, rx, ry, rz))
        parts.append(part(5, cf, (w, h, d), "46C96B", radius=0.04))
        parts.append(part(5, cf, (w * 0.62, h * 1.5, d * 0.62), "D8F7C8", radius=0.04))
    if f.get("lid"):
        (x, y, z), rx, ry, rz = f["lid"]
        hx, hy, hz = f["hole"]
        parts.append(part(2, mul(base, place(hx, hy - 0.1, hz, 0, 0, 90)), (0.2, 3.5, 3.5), "8F8A82", "Concrete"))
        parts.append(part(2, mul(base, place(hx, hy - 0.02, hz, 0, 0, 90)), (0.2, 2.75, 2.75), "0A0B12"))
        parts += lid_parts(mul(mul(base, place(x, y, z, 0, ry)), place(0, 0, 0, rx, 0, rz)))
    beam = f.get("beam")
    if beam:
        a, b = mul(where[beam["who"]], place(*beam["at"]))[:3], spot(beam["to"])
        for k, alpha in ((1, 0.045), (0.7, 0.04), (0.4, 0.04)):
            cones.append({"from": a, "to": b, "r0": 0.7 * k, "r1": beam["wide"] * k, "color": "FFF3C8", "alpha": alpha, "end": 0.35})
        parts.append(part(2, [b[0], b[1] + 0.05, b[2], *place(0, 0, 0, 0, 0, 90)[3:]], (0.06, beam["wide"] * 2, beam["wide"] * 2), "FFF0B8", "Neon", 0.88, 0))
        spots.append({"from": a, "to": b, "color": "FFF3D0", "power": 170, "angle": math.degrees(math.atan(beam["wide"] / math.dist(a, b))) * 1.05})
    if f["alarm"]:
        for lamp in f.get("lamps") or []:
            lights.append([*lamp, 0xFF2828, 40, 1.2])
    return dict(pos=spot(f["pos"]), look=spot(f["look"]), fov=f["fov"], roll=f["roll"], parts=parts, swaps=swaps, lights=lights, cones=cones, spots=spots)


# ------------------------------------------------------------------ por cima da foto: o que a tela do jogo mostra

def word(draw, text, x, y, size, fill="#FFFFFF", stroke="#14102A"):
    font = ImageFont.truetype(FONT, int(size))
    draw.text((x, y), text, font=font, fill=fill, anchor="mm", stroke_width=max(2, int(size * 0.075)), stroke_fill=stroke)


def project(photo, frame, point):
    """Onde um ponto do mundo cai na foto (pixels)."""
    cf = facing(frame["pos"], frame["look"])
    d = [point[i] - frame["pos"][i] for i in range(3)]
    x, y, z = (sum(d[i] * cf[3 + i * 3 + c] for i in range(3)) for c in range(3))
    k = photo.size[1] / 2 / math.tan(math.radians(frame["fov"] / 2)) / -z
    return photo.size[0] / 2 + x * k, photo.size[1] / 2 - y * k


def overlay(photo, f, frame, sign):
    w, h = photo.size
    k = min(w / 1280, h / 720) if w > h else w / 620
    layer = Image.new("RGBA", photo.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    if f["alarm"]:
        glow = Image.new("L", (64, 64), 0)
        for i in range(64):
            for j in range(64):
                edge = max(0, 1 - i / 10, 1 - (63 - i) / 10, 1 - j / 13, 1 - (63 - j) / 13)
                glow.putpixel((i, j), int(150 * min(1, edge)))
        layer.paste(Image.new("RGBA", photo.size, (255, 40, 40, 255)), (0, 0), glow.resize(photo.size, Image.BILINEAR))
    if f.get("verb"):
        burst = Image.open(os.path.join(AVENIDA, "art", "kit", "kit_estouro.png")).convert("RGBA")
        bw = int(330 * k)
        burst = burst.resize((bw, int(burst.height * bw / burst.width)), Image.LANCZOS)
        tag = Image.new("RGBA", (bw, burst.height), (0, 0, 0, 0))
        tag.alpha_composite(burst)
        word(ImageDraw.Draw(tag), WORDS[f["verb"]], bw / 2, burst.height / 2, 78 * k)
        tag = tag.rotate(4, resample=Image.BICUBIC, expand=True)
        layer.alpha_composite(tag, (int(w / 2 - tag.width / 2), int(h * FIX["wordY"] - tag.height / 2)))
    if f["base"]:  # o nome do dono na moldura de neon (o WorldSigns põe no jogo)
        x, y = project(photo, frame, sign)
        if 0 < y < h:
            draw.rounded_rectangle((x - 100 * k, y - 24 * k, x + 100 * k, y + 24 * k), 14 * k, fill=(30, 33, 58, 235))
            word(draw, "SEU NOME", x, y, 34 * k)
    bar = int(h * FIX["bar"])
    draw.rectangle((0, 0, w, bar), fill=(0, 0, 0, 255))
    draw.rectangle((0, h - bar, w, h), fill=(0, 0, 0, 255))
    if f["logo"]:  # o logo do título no lugar em que o Cutscenes o põe: menor (Mark), logo abaixo da faixa, com a frase embaixo
        S = FIX["scale"]
        s = FIX["mark"]["Wide" if w > h else "Tall"] * min(S["Max"], max(S["Min"], min(w / S["RefW"], h / S["RefH"])))
        mark = Image.new("RGBA", (int(760 * s), int(400 * s)), (0, 0, 0, 0))
        pen = ImageDraw.Draw(mark)
        # as contas do Config.Cutscenes.Title: ROUBE A à esquerda, em ouro; AVENIDA maior, branca com o lado vermelho
        for text, x, y, size, fill in (("ROUBE A", 252, 53, 100, "#FFC83D"), ("AVENIDA", 310, 160, 124, "#FF3455"), ("AVENIDA", 310, 166, 124, "#FF3455"),
                                       ("ESSA É A SUA BASE", 310, 258, 56, "#FFFFFF")):
            word(pen, text, (x + 70) * s, (y + 60) * s, size * s, fill=fill)
        pen.text((380 * s, 220 * s), "AVENIDA", font=ImageFont.truetype(FONT, int(124 * s)), fill="#FFFFFF", anchor="mm")
        mark = mark.rotate(4, resample=Image.BICUBIC)
        layer.alpha_composite(mark, (int(w / 2 - 380 * s), int(bar + 4 - 60 * s)))
    photo = photo.convert("RGBA")
    photo.alpha_composite(layer)
    return photo.convert("RGB")


def sheet(files, out, cols):
    photos = [Image.open(p) for p in files]
    w, h = photos[0].size
    gap = 14
    rows = math.ceil(len(photos) / cols)
    page = Image.new("RGB", (cols * w + (cols + 1) * gap, rows * h + (rows + 1) * gap), "#14162A")
    for i, p in enumerate(photos):
        page.paste(p, (gap + (i % cols) * (w + gap), gap + (i // cols) * (h + gap)))
    page.save(out, quality=90)
    return page.size


def main(args):
    options = {a.split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, asks = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2:] or SHOTS
    os.makedirs(out, exist_ok=True)
    size = options.get("--tamanho") or "960x540"
    aspect = float(size.split("x")[0]) / float(size.split("x")[1])
    with open(source, encoding="utf-8") as f:
        plot = json.load(f)["marks"]["plots"][0]
    fx, _, fz = plot["front"]
    home = place(*plot["pos"], 0, math.degrees(math.atan2(fx, fz)))  # o +Z do terreno é a frente dele
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    files = []
    with tempfile.TemporaryDirectory() as tmp:
        answer = lune("abertura", [[int(a.split(":")[0]), float(a.split(":")[1]), aspect] for a in asks], tmp)
        FIX.update(answer["fixos"])
        frames = answer["quadros"]
        poses = []
        for f in frames:
            for i, a in enumerate(f["actors"]):
                pose = {"base": run_pose(f["t"] * 2 * math.pi * 1.9 + i * 2.1) if a["speed"] > 2 else STAND}
                if a.get("clip"):
                    pose.update(clip=a["clip"]["name"], t=a["clip"]["t"], seconds=a["clip"].get("seconds"))
                poses.append(pose)
        posed = iter(lune("poses", poses, tmp))
        groups = {}
        for ask, f in zip(asks, frames):
            row = frame_of(f, [next(posed) for _ in f["actors"]], sizes, home)
            row["name"] = "%s_%s" % (f["id"], ask.split(":")[1])
            clock = options.get("--hora") if f["base"] else str(FIX["clock"])
            groups.setdefault(clock, []).append(row)
            files.append((os.path.join(out, row["name"] + ".png"), f, row))
        for clock, rows in groups.items():
            path = os.path.join(tmp, "quadros.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rows, f)
            extra = ["--clock=" + clock] if clock else []
            subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), source, out, "--tamanho=" + size, "--quadros=" + path, "--portas", "Joalheria=aberta", *extra],
                           cwd=AVENIDA, check=True)
    if "--limpa" not in options:
        for path, f, row in files:
            overlay(Image.open(path), f, row, mul(home, place(0, 24, 2))[:3]).save(path)
    if options.get("--folha"):
        print("folha", sheet([p for p, *_ in files], options["--folha"], 2 if aspect > 1 else 6))


if __name__ == "__main__":
    main(sys.argv[1:])
