#!/usr/bin/env python3
"""
Fotos e filme de estudo da cena de entrar em casa (Config.Home.Scene) e do salão de cada nível (Shared/HomeRooms, ou o modelo CasaDentro<n>).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/casa.py mapa.json <pasta> [segundo ...] [--nivel=2] [--jeito=Own|Raid] [--tempo=1.1] [--volta] [--tamanho=960x540]
        [--hora=18] [--nome=saida] [--modelo] [--lingua=pt] [--limpa]
        segundos desde o pedido aceito (0); de --tempo em diante já é o salão. --volta = não é a primeira visita; --modelo = o CasaDentro<n> do Blender
    python3 avenida/tools/preview/casa.py mapa.json <pasta> --salao=x,y,z:x,y,z[:lente] [--nivel=1]      só o salão, dessa câmera (no quadro dele)
    python3 avenida/tools/preview/casa.py mapa.json <pasta> --filme [--fps=24] [--trecho=a:b] [--partes=3] [--guarda=pasta]      o filme (.mp4), com os
        sons do jogo; --guarda = os quadros crus ficam na pasta, e o filme que parou no meio continua de onde estava

É ESTUDO DE COMPOSIÇÃO: o boneco é de peças redondas (no jogo é o avatar de quem joga), a luz é a da prévia e o que é da tela (a passagem, o nome) é
desenhado por cima, com as mesmas contas (casa.luau lê o HomeSceneRules). A prova é no Roblox.
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco e as contas são os da cena de abertura
import roubo  # noqa: E402

HERE, ROOT, mul, place = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place
OUT = os.path.join(ROOT, "avenida", "art", "blender", "out")
SHAPES = dict(Ball=0, Block=1, Cylinder=2)
DOOR = [0, 0, -2.0]  # a âncora da porta no terreno (Anchors.Door): o meio do vão, no chão
PAPER = (246, 238, 206)
EDGES = (((0, -0.6, 20), (180, 1, 40)), ((-61, 20, 0.6), (70, 80, 1)), ((61, 20, 0.6), (70, 80, 1)), ((0, 40.5, 0.6), (54, 40, 1)))  # a moldura do corte, como no HomeInside


def rgb(c):
    return "%02X%02X%02X" % tuple(int(v) for v in c)


def hall(data, model, front=False):
    """O salão em peças simples, no quadro dele (a origem do mundo da foto). front = só a parede da porta (Frente_), que some com a câmera atrás dela."""
    rows = []
    for p in data["parts"]:
        if p["Name"].startswith("Frente_") != front:
            continue
        t = p.get("Turn") or [0, 0, 0]
        cf = [*p["At"], *angles(*t)]
        rows.append([SHAPES[p["Kind"]], *cf, *p["Size"], p["Color"], p["Material"], p["Alpha"], 0 if p["Material"] == "Neon" or p["Name"].startswith("Ceu_") else 1])
    return [] if model else rows


def angles(x, y, z):
    """A matriz do CFrame.Angles(x, y, z), em graus (o Turn das peças do HomeRooms)."""
    out = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
    for axis, deg in (("x", x), ("y", y), ("z", z)):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        turn = {"y": [c, 0, s, 0, 1, 0, -s, 0, c], "x": [1, 0, 0, 0, c, -s, 0, s, c], "z": [c, -s, 0, s, c, 0, 0, 0, 1]}[axis]
        out = mul(out, [0, 0, 0, *turn])
    return out[3:]


def exists(name):
    return os.path.exists(os.path.join(OUT, name + ".fbx"))


def facts(name):
    """O que o Blender contou do modelo (models.json ou o json ao lado do .fbx): as peças, o centro de cada uma e os pontos do que se mexe."""
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        found = next((m for m in json.load(f) if m["name"] == name), None)
    side = os.path.join(OUT, name + ".json")
    if os.path.exists(side):
        with open(side, encoding="utf-8") as f:
            found = json.load(f)
    return found or {}


def neon(level):
    """As peças de neon do cenário do Blender (nome e cor, sem o _Neon do fim), lidas do próprio .fbx."""
    with open(os.path.join(OUT, "CasaDentro%d.fbx" % level), "rb") as f:
        return sorted({v.decode() for v in re.findall(rb"([A-Za-z0-9]+(?:_[A-Za-z0-9]+)*_[0-9A-F]{6})_Neon", f.read())})


def calm(world, names):
    """O neon do cenário, mais fraco (Worlds.Glow), como o HomeInside: { peça: cor }."""
    glow = world.get("Glow", 1)
    return {name: "".join("%02X" % round(int(name[-6:][k:k + 2], 16) * glow) for k in (0, 2, 4)) for name in names}


def moving(level, data, t):
    """O que gira e balança no cenário do Blender, como o HomeInside: pelo nome da peça."""
    out, I = [], data["fixed"]["inside"]
    for i, (label, spin) in enumerate((facts("CasaDentro%d" % level).get("spin_axes") or {}).items()):
        deg = t * I["Turn"] if label.startswith("Gira") else I["Swing"][0] * math.sin((t * I["Swing"][1] + i * 0.37) * 2 * math.pi)
        out.append(dict(label=label, pivot=spin["point"], axis="xyz"[max(range(3), key=lambda k: abs(spin["axis"][k]))], deg=deg))
    return out


STAGE = (2, 4, 7, 10)  # a máquina de cada foto: uma do tamanho da casa


def machine(layout):
    return layout.get("Machine") or {"X": 18.2, "Z": -23.5, "Yaw": 180, "Scale": 0.76}


def dress(data, heroes, level, model, t, behind=False, raid=False, words=False):
    """O que o HomeInside põe no salão: o cofre, as pilhas, os pedestais com os troféus e a estante. behind = a câmera está atrás da parede da porta."""
    L, swaps, parts, lights = data["fixed"]["layout"], [], [], []

    def put(name, cf, scale=1, colors=None, alphas=None, moves=None):
        swaps.append(dict(name=name, model="Casa/%d" % len(swaps), pos=cf[:3], rot=cf[3:], yaw=0, scale=scale, colors=colors or {}, alphas=alphas or {}, moves=moves or []))
    if model:
        put("CasaDentro%d" % level, place(0, 0, 0), colors=data["dusk"] if raid else calm(data["world"], neon(level)), alphas={"Frente": 1} if behind else {}, moves=moving(level, data, t))
        if words and exists("CasaDentro%dEn" % level):  # em inglês: os letreiros por cima dos de sempre, como no HomeInside
            put("CasaDentro%dEn" % level, place(0, 0, 0), alphas={"Frente": 1} if behind else {})
    v = L["Vault"]
    put("Cofre", place(v["X"], L["Stage"]["Top"] + 1.85 * v["Scale"], v["Z"]), v["Scale"])
    for i, (x, z) in enumerate(L["Piles"]):
        size = (3, 3, 2, 2)[i]
        if exists("PilhaGrana%d" % size):
            put("PilhaGrana%d" % size, place(x, L["Stage"]["Top"], z, 0, i * 40))
            continue
        for a in range((0, 4, 8, 14)[size]):
            col, row = a % 4, a // 4
            cf = place(x + (col % 2 - 0.5) * 1.5, L["Stage"]["Top"] + 0.32 + row * 0.62, z + (col // 2 - 0.5) * 1.0, 0, (a * 37) % 17 - 8)
            parts.append(abertura.part(5, cf, (1.36, 0.58, 0.86), "57C976" if a % 3 else "45B566", radius=0.08))
            parts.append(abertura.part(5, cf, (0.42, 0.62, 0.9), "FFF1C9", radius=0.05))
    put("Estante", place(L["Shelf"]["X"], 0.0, L["Shelf"]["Z"], 0, L["Shelf"]["Yaw"]))
    m = machine(L)  # a máquina de dinheiro (a Built.Mint, posta pelo servidor)
    put("Maquina%d" % STAGE[level - 1], place(m["X"], 0, m["Z"], 0, m["Yaw"]), m["Scale"])
    H = data["fixed"]["inside"]["Hero"]
    for i, (x, z) in enumerate(L["Heroes"]["At"]):
        top = L["Heroes"]["Top"]
        if exists("PedestalTrofeu"):
            put("PedestalTrofeu", place(x, 0, z, 0, 90), alphas={"Vidro": H["Glass"]})
        else:
            for y0, y1, w, color in ((0, 0.5, 3.2, "F2C14E"), (0.5, 2.8, 2.5, "2B2F4A"), (2.8, 3.2, 3.0, "F2C14E")):
                parts.append(abertura.part(2, place(x, (y0 + y1) / 2, z, 0, 0, 90), (y1 - y0, w, w), color))
            parts.append(abertura.part(2, place(x, top + 0.05, z, 0, 0, 90), (0.1, 2.5, 2.5), "FFF3C8", "Neon", 0.2, 0))
            parts.append(abertura.part(5, place(x + 1.36, 1.7, z, 0, 0), (0.16, 0.9, 2.1), "FFC83D", radius=0.06))
        item = heroes[i] if i < len(heroes) else None
        if item:
            lift = top + H["Lift"] + math.sin(t * 1.6 + i) * H["Bob"]
            put(item["name"], mul(place(x, lift, z, 0, t * H["Turn"] + i * 40), place(*[-v * item["scale"] for v in item["base"]])), item["scale"])
        glow = H["Light"]
        lights.append([x + glow["Out"], top + glow["Up"], z, int("".join("%02x" % c for c in glow["Color"]), 16), glow["Range"], glow["Brightness"]])
    return swaps, parts, lights


def hero_items(data, names):
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        shapes = {m["name"]: m for m in json.load(f)}
    fit, out = data["fixed"]["inside"]["Hero"]["Fit"], []
    for i, name in enumerate(names):
        m = shapes[name]
        low = [m["min"][0], max(m["min"][1], 0.0), m["min"][2]]
        size = [b - a for a, b in zip(low, m["max"])]
        out.append(dict(name=name, scale=min(f / s for f, s in zip(fit, size)) * (data["fixed"]["inside"]["Hero"]["Middle"] if i == 1 else 1), base=[(low[0] + m["max"][0]) / 2, low[1], (low[2] + m["max"][2]) / 2]))
    return out


# ------------------------------------------------------------------ o que é da tela, por cima da foto

ROUND = 0.22  # o canto do alto da porta, em partes da largura (HomeScene)


def door_shape(size, x0, y0, wide, tall, radius, round_all=False):
    """A máscara de uma porta (o alto redondo, o pé reto) ou, com round_all, de um retângulo de cantos redondos, lisa nas beiradas."""
    z = 2
    big = Image.new("L", (size[0] * z, size[1] * z), 0)
    draw = ImageDraw.Draw(big)
    box = [x0 * z, y0 * z, (x0 + wide) * z - 1, (y0 + tall) * z - 1]
    if box[2] > box[0] and box[3] > box[1]:
        draw.rounded_rectangle(box, max(0, min(radius, wide / 2, tall / 2)) * z, fill=255, corners=(True, True, round_all, round_all))
    return big.resize(size, Image.BILINEAR)


def motes(photo, t, count, show, color):
    """A poeirinha da passagem (HomeScene, Gate.motes)."""
    w, h = photo.size
    if show <= 0.02 or not color:  # quem invade não tem poeirinha
        return photo
    layer = Image.new("L", photo.size, 0)
    draw = ImageDraw.Draw(layer)
    for i in range(1, count + 1):
        s = 0.5 + (i * 0.27) % 1
        x, y, r = (i * 0.7549) % 1 * w + math.sin(t * 2 + i) * h * 0.02, (((i * 0.5698 + 0.13) % 1 - t * (0.14 + 0.1 * s)) % 1) * h, max(3, h * 0.016 * s) / 2
        draw.ellipse((x, y, x + r * 2, y + r * 2), fill=int(255 * 0.9 * show))
    photo.paste(Image.new("RGB", photo.size, tuple(color)), (0, 0), layer)
    return photo


def tint(photo, mask, color, alpha):
    photo.paste(Image.new("RGB", photo.size, tuple(int(v) for v in color)), (0, 0), mask.point(lambda v: int(v * alpha)))


def blend(a, b, t):
    return [u + (v - u) * t for u, v in zip(a, b)]


def gate_close(photo, p, rect, scene, t):
    """A porta de luz que chega, com o corredor de portas dentro: o mesmo do Gate.close (HomeScene)."""
    w, h = photo.size
    x, y, wide, tall, alpha = plate(p, rect, w, h)

    def door(dw, dh, color, a):
        dw, dh = int(dw), int(dh)
        tint(photo, door_shape(photo.size, int(x - dw / 2), int(y - dh / 2), dw, dh, int(dw * ROUND)), color, a)

    halo = h * 0.03
    door(wide + halo * 4.8, tall + halo * 4, scene["Rim"], alpha * 0.22)
    door(wide + halo * 2, tall + halo * 1.8, scene["Rim"], alpha * 0.5)
    door(wide, tall, scene["Color"], alpha)
    ring = scene["Ring"]
    for come in sorted(((i / ring["Count"] + t * ring["Speed"]) % 1 for i in range(1, ring["Count"] + 1)), reverse=True):  # a do fundo por cima
        k = ring["From"] ** (1 - come)
        door(min(wide, tall * 0.62) * k, tall * k, blend(scene["Core"], scene["Color"], come), alpha)
    return motes(photo, t, scene["Count"], max(0, min(1, (p - 0.55) / 0.35)), scene.get("Dust"))


def gate_open(photo, row, scene, opts, t):
    """A última porta do corredor, que se abre para o salão (ou o círculo da lanterna): o mesmo do Gate.open (HomeScene)."""
    w, h = photo.size
    raid = bool(row.get("torch"))
    if raid:
        x, y, r = (v * w / opts["w"] for v in row["torch"])
        wide = tall = r * 2
    else:
        x, y, wide, tall = row["hole"][0] * w / opts["w"], row["hole"][1] * h / opts["h"], row["hole"][2] * w / opts["w"], row["hole"][3] * h / opts["h"]
    for i, (size, mix) in enumerate(scene["Steps"]):
        if raid:
            grow = i * h * 0.02
            hole = door_shape(photo.size, int(x - r - grow), int(y - r - grow), int((r + grow) * 2), int((r + grow) * 2), r + grow, True)
            tint(photo, ImageChops.invert(hole), scene["Color"], 1 if i == 2 else 0.42)
        else:
            dw, dh = int(wide * size), int(tall * size)
            tint(photo, ImageChops.invert(door_shape(photo.size, int(x - dw / 2), int(y - dh / 2), dw, dh, dw * ROUND)), blend(scene["Core"], scene["Color"], mix), 1)
    return motes(photo, t, scene["Count"], 1 - row["open"], scene.get("Dust"))


def overlay(photo, row, data, frame, home, opts):
    size = photo.size
    w, h = size
    fixed = data["fixed"]["scene"]
    k = min(w / 1280, h / 720) if w > h else w / 620
    photo = photo.convert("RGB")
    raid = opts["kind"] == "Raid"
    if row["where"] == "fora" and row["plate"] > 0:
        corners = [abertura.project(photo, frame, mul(home, place(DOOR[0] + x, y, DOOR[2]))[:3]) for x in (-2, 2) for y in (0.4, 6.4)]
        xs, ys = [c[0] for c in corners], [c[1] for c in corners]
        rect = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys)]
        photo = gate_close(photo, row["plate"], rect, fixed, row["t"])
    if row["where"] == "dentro" and (row.get("hole") or row.get("torch")):
        photo = gate_open(photo, row, fixed, opts, row["t"])
    first = not opts["back"]
    if row["where"] == "dentro" and first and not raid and row["after"] < 3.1:  # as faixas de cinema e o PULAR
        draw = ImageDraw.Draw(photo)
        bar = int(h * data["fixed"]["bar"] * min(1, row["after"] / 0.35, max(0, (3.05 - row["after"]) / 0.3)))
        draw.rectangle((0, 0, w, bar), fill=(0, 0, 0))
        draw.rectangle((0, h - bar, w, h), fill=(0, 0, 0))
    if row["where"] == "dentro" and first:
        photo = title(photo, row, data, opts, k)
    return photo


def plate(p, door, w, h):  # a mesma conta do Rules.Plate
    j = max(0, min(1, p)) ** 1.8
    wide, tall = max(door[2], 8), max(door[3], 12)
    goal_w, goal_h = max(w * 1.5, h * 1.2), max(h * 1.6, w * 0.9)
    return door[0] + (w / 2 - door[0]) * j, door[1] + (h / 2 - door[1]) * j, wide * (goal_w / wide) ** j, tall * (goal_h / tall) ** j, max(0, min(1, p / 0.3))


def title(photo, row, data, opts, k):
    """O nome do lugar, no estilo do nome das zonas: o letreiro torto e a frase no papel de caderno."""
    N, T = data["fixed"]["scene"]["Name"], data["texts"][opts["lang"]]
    t = row["after"] - data["fixed"]["open"]
    if t <= 0 or t >= N["In"] + N["Hold"] + N["Out"]:
        return photo
    show = min(1, t / N["In"], (N["In"] + N["Hold"] + N["Out"] - t) / N["Out"])
    raid = opts["kind"] == "Raid"
    name = T["HOME_OF"].replace("{name}", "MR BINHO") if raid else T["HOME_NAME_%d" % opts["level"]]
    joke = T["HOME_JOKE_RAID"] if raid else T["HOME_JOKE_%d" % opts["level"]]
    color = data["fixed"]["scene"]["RaidColor"] if raid else data["fixed"]["scene"]["NameColors"][opts["level"] - 1]
    w, h = photo.size
    wide = min(N["W"] * k, w - 28)
    tag = Image.new("RGBA", (int(wide), int(190 * k)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tag)
    size = N["Size"] * k
    while draw.textlength(name, font=ImageFont.truetype(abertura.FONT, int(size))) > wide * 0.94:
        size *= 0.95
    abertura.word(draw, name, wide / 2, 54 * k, size, fill="#" + rgb(color))
    paper = Image.new("RGBA", (int(min(560 * k, wide)), int(50 * k)), (0, 0, 0, 0))
    pen = ImageDraw.Draw(paper)
    edge = [(x, (3 if i % 2 else 0) * k) for i, x in enumerate(range(0, paper.width + 9, 9))]
    pen.polygon(edge + [(paper.width, paper.height - 4 * k)] + [(x, paper.height - (5 if i % 2 else 1) * k) for i, x in enumerate(range(paper.width, -9, -11))], fill=(*PAPER, 255))
    hand = ImageFont.truetype(abertura.FONT, int(N["Joke"] * k * 0.9))
    pen.text((paper.width / 2, paper.height / 2), joke, font=hand, fill=(44, 34, 52), anchor="mm")
    paper = paper.rotate(2, resample=Image.BICUBIC, expand=True)
    tag.alpha_composite(paper, (int((wide - paper.width) / 2), int(108 * k)))
    tag = tag.rotate(-N["Tilt"], resample=Image.BICUBIC, expand=True)
    tag.putalpha(tag.getchannel("A").point(lambda v: int(v * max(0, show))))
    photo = photo.convert("RGBA")
    slide = -0.12 * w * (1 - min(1, t / (N["In"] * 1.6))) ** 3
    photo.alpha_composite(tag, (max(0, int(w / 2 - tag.width / 2 + slide)), int(h * (N["Y"] if raid or opts["back"] else N["FlyY"]) + 12 * k - tag.height / 2)))
    return photo.convert("RGB")


# ------------------------------------------------------------------ a foto

def outside(row, data, home, sizes, pose, raid, door_colors, locks, cam):
    """Um quadro da rua: a porta, as travas, o boneco, a luz que sai e a câmera."""
    fixed, at = data["fixed"], mul(home, place(*DOOR))
    parts, swaps, lights, puffs = [], [], [], []
    leaf = mul(mul(mul(at, place(0, 3.4, -0.4)), place(-2, 0, 0, 0, fixed["swing"] * row["door"])), place(2, 0, 0))
    swaps.append(dict(name="Porta", model="Casa/porta", pos=leaf[:3], rot=leaf[3:], yaw=0, scale=1, colors=door_colors, alphas={}, moves=[]))
    for k, (name, y) in enumerate(locks):
        cf = mul(at, place(0, y, 0.875))
        out = 0 if name == "TravaVazia" else (1 if raid else row["locks"][k])
        moves = [] if name == "TravaVazia" else [dict(label="Haste", offset=[-out * fixed["pull"], 0, 0])]
        swaps.append(dict(name=name, model="Casa/trava%d" % k, pos=cf[:3], rot=cf[3:], yaw=0, scale=1, colors={}, alphas={}, moves=moves))
        if not raid and 0.12 < out < 0.98:
            for j in range(5):
                p = mul(cf, place(-2.2 - 0.5 * j * out, 0.3 + 0.5 * j * out, 0.7 + 0.3 * j))[:3]
                puffs.append(dict(at=p, size=0.9 + 1.3 * out + j * 0.2, color="F2F2F8", alpha=0.34 * (1 - out), glow=False))
    # o vão: a luz de dentro (ou o escuro), o facho no chão e a poeirinha
    glow = row["glow"]
    tone = rgb(fixed["scene"]["Color"] if raid else fixed["scene"]["Light"]["Glow"])
    px, py, pz, pw, ph = fixed["scene"]["Light"]["Plane"]
    parts.append(abertura.part(1, mul(at, place(px, py, pz)), (pw, ph, 0.1), tone, "SmoothPlastic" if raid else "Neon", 0 if raid else 0.12, 0))
    if not raid and row["door"] > 0.02:
        wide = min(1, row["door"])
        c = int(rgb(fixed["scene"]["Light"]["Color"]), 16)
        lights.append([*mul(at, place(*fixed["scene"]["Light"]["At"]))[:3], c, fixed["scene"]["Light"]["Range"], fixed["scene"]["Light"]["Brightness"] * 0.5 * glow])
        for i in range(5):
            parts.append(abertura.part(1, mul(at, place(0.4 * wide, 0.42 + i * 0.01, 1.6 + i * 1.1)), (3.4 * wide + i * 0.9, 0.02, 2.4 + i * 0.5), "FFD98A", "Neon", 0.72 + 0.05 * i + 0.2 * (1 - glow), 0))
        rnd = random.Random(8)
        for i in range(26):
            u = (rnd.random() + row["t"] * 0.7) % 1
            p = mul(at, place((rnd.random() - 0.5) * (3.4 + 2 * u), 0.6 + rnd.random() * 5.4, -0.6 + u * 3.6))[:3]
            puffs.append(dict(at=p, size=0.08 + 0.12 * rnd.random(), color="FFF3C0", alpha=0.95 * glow * math.sin(math.pi * u), glow=True))
    if raid and row["red"]:
        lights.append([*mul(at, place(3.4, 7.6, 2.2))[:3], 0xFF2C28, 30, 2.4])
        parts.append(abertura.part(5, mul(at, place(3.1, 7.2, 0.5)), (0.9, 0.9, 0.6), "FF2C28", "Neon", 0, 0, 0.2))
    root = mul(at, place(row["x"], abertura.HIP, row["z"], 0, 0))
    shape, _ = abertura.body(dict(who="Robber", bare=not raid), root, pose["parts"], sizes)
    parts += shape
    if row.get("key", 1) < 1 and not raid:
        cf = mul(at, place(1.5, 3.3, 0, 0, 0, -90 * row["key"]))
        parts.append(abertura.part(5, mul(cf, place(0, 0, 0.2)), (0.14, 0.14, 0.9), "FFC83D", "Metal", radius=0.05))
        parts.append(abertura.part(2, mul(cf, place(0, 0, 0.75, 0, 0, 0)), (0.14, 0.62, 0.62), "FFC83D", "Metal"))
    e, lead = row["eye"], row["lead"]
    pos, look = [cam["pos"][i] + (e[i] - cam["pos"][i]) * smooth(lead) for i in range(3)], [cam["look"][i] + (e[3 + i] - cam["look"][i]) * smooth(lead) for i in range(3)]
    fov = 70 + (e[6] - 70) * smooth(lead)
    out = dict(pos=mul(at, place(*pos))[:3], look=mul(at, place(*look))[:3], fov=fov, roll=e[7] * smooth(lead), parts=parts, swaps=swaps, lights=lights, puffs=puffs, cones=[], spots=[])
    if raid:
        lantern(out, root, pose, fixed["scene"]["Torch"])
    return out


def lantern(frame, root, pose, T):
    """A lanterna de quem invade, como a do HomeInside.Lantern: a peça na mão direita, o facho e a luz, para onde a pessoa vai."""
    body = mul(root, [*T["At"], *angles(-T["Tilt"], 0, 0)])
    hand = [*mul(root, pose["parts"]["RightHand"])[:3], *body[3:]]
    long, color = T["Body"][1], rgb(T["Color"])
    frame["parts"].append(abertura.part(2, mul(hand, place(0, 0, -long * 0.2, 0, 90)), (long, T["Body"][0], T["Body"][0]), "2B2F4A"))
    frame["parts"].append(abertura.part(2, mul(hand, place(0, 0, -long * 0.72, 0, 90)), (T["Glass"][1], T["Glass"][0], T["Glass"][0]), color, "Neon", 0, 0))
    w0, w1, far, alpha = T["Beam"]
    a, b = mul(hand, place(0, 0, -long * 0.85))[:3], mul(hand, place(0, 0, -long * 0.72 - far))[:3]
    frame["cones"].append({"from": a, "to": b, "r0": w0 / 2, "r1": w1 / 2, "color": color, "alpha": 1 - alpha, "end": 0})
    frame["spots"].append({"from": body[:3], "to": mul(body, place(0, 0, -T["Range"]))[:3], "color": color, "power": 7 * T["Brightness"], "angle": T["Angle"] / 2})


def smooth(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def inside(row, data, heroes, sizes, pose, opts, camera=None):
    e = camera or row["eye"]
    behind = e[2] >= -data["fixed"]["inside"]["Wall"]
    swaps, parts, lights = dress(data, heroes, opts["level"], opts["model"], row["t"], behind, opts["kind"] == "Raid", opts["lang"] == "en")
    root = place(row["x"], abertura.HIP, row["z"], 0, 0)
    raid = opts["kind"] == "Raid"
    if camera is None:
        shape, _ = abertura.body(dict(who="Robber", bare=not raid), root, pose["parts"], sizes)
        parts += shape
    if not behind:
        parts += hall(data, opts["model"], front=True)
    for at, size in EDGES:  # a moldura do corte (Config.Home.Inside.Edge)
        parts.append(abertura.part(1, place(*at), size, rgb(data["fixed"]["inside"]["Edge"]), "SmoothPlastic", 0, 0))
    frame = dict(pos=e[:3], look=e[3:6], fov=e[6] if len(e) > 6 else 70, roll=0, parts=parts, swaps=swaps, lights=lights, puffs=[], cones=[], spots=[])
    if raid:
        dim = data["fixed"]["inside"]["Raid"]["Dim"]
        frame["lights"] = [[*v[:5], v[5] * dim] for v in lights] + [[-20, 15, -36, 0xFF2C28, 40, 1.8 if row["red"] else 0.05], [20, 15, -14, 0xFF2C28, 40, 1.6 if row["red"] else 0.05]]
        if camera is None:
            lantern(frame, root, pose, data["fixed"]["scene"]["Torch"])
    return frame


def scene_of(base, data, opts):
    """O mundo da foto lá de dentro: só o salão, com a luz do nível."""
    W = data["world"]
    raid = opts["kind"] == "Raid"
    dim = data["fixed"]["inside"]["Raid"]["Dim"] if raid else 1
    out = {k: (v if k in ("lighting", "zones", "marks", "weather") else [] if isinstance(v, list) else None) for k, v in base.items()}
    out["parts"] = hall(data, opts["model"])
    door = data["fixed"]["inside"]["Door"]
    spot, m = data["fixed"]["inside"]["Machine"], machine(data["fixed"]["layout"])
    corner = [m["X"] - spot["Out"], spot["Up"], m["Z"], spot["Range"], spot["Brightness"], *spot["Color"]]
    rows = [[*door["At"], door["Range"], door["Brightness"], *W["Lamp"]], corner] + data["lights"]
    if opts["model"] and not data["real"]:  # como o HomeInside sem HomeLayout.Lights: uma em cima do cofre e as lâmpadas (Luz_) do cenário
        tone = W["Lamp"]
        rows = [*rows[:2], [0, 12, -35, 30, 1.5, *tone]]
        for part, at in (facts("CasaDentro%d" % opts["level"]).get("part_centers") or {}).items():
            if part.startswith("Luz_"):
                c = part.split("_")[2]
                rows.append([at[0], at[1] - 0.6, at[2], 24, 1.1, *(int(c[k:k + 2], 16) for k in (0, 2, 4))])
        rows += [[x, y, z, 28, 1.1, *tone] for x, y, z in ((-14, 13, -20), (16, 13, -18), (0, 14, -10))][:max(0, 6 - len(rows))]
        rows = rows[:data["fixed"]["inside"]["Lamps"]]
    out["lights"] = [[v[0], v[1], v[2], int(v[5]) << 16 | int(v[6]) << 8 | int(v[7]), v[3], v[4] * dim] for v in rows]
    L = json.loads(json.dumps(base["lighting"]))
    hexa = lambda c: int(c[0]) << 16 | int(c[1]) << 8 | int(c[2])  # noqa: E731
    if raid:  # madrugada em qualquer casa (Config.Home.Inside.Raid)
        W = dict(W, **{k: v for k, v in data["fixed"]["inside"]["Raid"].items() if k not in ("Dim", "Tint")})
    L.setdefault("Lighting", {}).update(Ambient=hexa(W["Ambient"]), OutdoorAmbient=hexa(W["Outdoor"]), Brightness=W["Brightness"], ClockTime=W["Clock"])
    L.setdefault("Atmosphere", {}).update(Color=hexa(W["Air"]["Color"]), Density=W["Air"]["Density"])
    L.setdefault("ColorCorrectionEffect", {}).update(TintColor=hexa(W["Grade"]["Tint"]), Saturation=W["Grade"]["Saturation"], Contrast=W["Grade"]["Contrast"], Brightness=W["Grade"]["Brightness"])
    L.setdefault("BloomEffect", {}).update(Intensity=W["Bloom"])
    out["lighting"] = L
    for k in ("terrain", "life"):
        out[k] = None
    return out


def main(args):
    flags = {a[2:].split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, folder, times = os.path.abspath(args[0]), os.path.abspath(args[1]), [float(v) for v in args[2:]]
    os.makedirs(folder, exist_ok=True)
    size = flags.get("tamanho", "960x540")
    w, h = (int(v) for v in size.split("x"))
    level, kind, walk = int(flags.get("nivel", 2)), flags.get("jeito", "Own"), float(flags.get("tempo", 1.1))
    opts = dict(level=level, kind=kind, back="volta" in flags, model="modelo" in flags, lang=flags.get("lingua", "pt"), w=w, h=h)
    film, fps = "filme" in flags, int(flags.get("fps", 24))
    if film:
        a, b = (float(v) for v in flags.get("trecho", "-0.5:%g" % (walk + 4)).split(":"))
        times = [a + i / fps for i in range(int((b - a) * fps))]
    times = times or [0]
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    plot = base["marks"]["plots"][level - 1]
    fx, _, fz = plot["front"]
    home = place(*plot["pos"], 0, math.degrees(math.atan2(fx, fz)))
    near = [s for s in base["swaps"] if math.dist(s["pos"][::2], plot["pos"][::2]) < 12]
    door_colors = next(s for s in near if s["name"] == "Porta")["colors"]
    locks = sorted(((s["name"], s["pos"][1] - plot["pos"][1]) for s in near if s["name"].startswith("Trava")), key=lambda v: -v[1])
    locks = [v for v in locks if v[0] != "TravaVazia"] + [v for v in locks if v[0] == "TravaVazia"]
    street = roubo.near(dict(base), plot["pos"][0], plot["pos"][2], 95)
    street["swaps"] = [s for s in street["swaps"] if not (math.dist(s["pos"][::2], plot["pos"][::2]) < 12 and (s["name"] == "Porta" or s["name"].startswith("Trava") or s["name"] == "Cofre"))]
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    name = flags.get("nome", "%s%d" % (kind.lower(), level))
    with tempfile.TemporaryDirectory() as tmp:
        ask = dict(kind=kind, time=walk, first=not opts["back"], **{"from": [2.4, 7.5]}, back=12.5, level=level, neon=neon(level) if opts["model"] else [], times=times, w=w, h=h, locks=sum(1 for v in locks if v[0] != "TravaVazia"))
        data = abertura.lune("casa", ask, tmp)
        heroes = hero_items(data, ["Skate", "Lampiao"][:0] or flags.get("herois", "Coroa,Trofeu,Colar").split(",")) if flags.get("herois") else []
        poses = []
        for r in data["rows"]:
            moving = r["where"] == "fora"
            speed = 2 * math.pi * 1.25
            if kind == "Raid" and (moving or r["after"] < data["fixed"]["open"]):  # agachado até a passagem acabar de abrir; depois, na ponta dos pés
                poses.append(dict(base=abertura.STAND, clip="HomeSneak", t=max(r["t"], 0) % 0.72))
            elif kind == "Raid":
                poses.append(dict(base=abertura.STAND, clip="TipToe", t=(r["after"] - data["fixed"]["open"]) * 1.2 % 1))
            else:
                p = dict(base=walk_pose(r["t"] * speed, 1 if moving else 0))
                if moving and r["t"] >= 0:
                    p.update(clip="HomeKey", t=r["t"], seconds=walk)
                poses.append(p)
        posed = abertura.lune("poses", poses, tmp)
        cam = dict(pos=[2.4 + 3.4, 7.2, 7.5 + 11.4], look=[2.0, 4.4, 6.5])
        groups = {"fora": [], "dentro": []}
        camera = None
        if "salao" in flags:
            c = flags["salao"].split(":")
            camera = [float(v) for v in (c[0] + "," + c[1]).split(",")] + [float(c[2]) if len(c) > 2 else 70]
            data["rows"] = [dict(data["rows"][0], where="dentro", x=0, z=-5, after=9, red=True, open=1)]
        for i, r in enumerate(data["rows"]):
            f = inside(r, data, heroes, sizes, posed[i], opts, camera) if r["where"] == "dentro" else outside(r, data, home, sizes, posed[i], kind == "Raid", door_colors, locks, cam)
            f["name"] = "%s_%04d" % (name, i)
            groups[r["where"]].append((r, f))
        shots, done = flags.get("guarda") or os.path.join(tmp, "q"), os.path.join(tmp, "pronto")
        os.makedirs(shots, exist_ok=True)
        os.makedirs(done)
        jobs = []
        for where, rows in groups.items():
            if not rows:
                continue
            scene = os.path.join(tmp, where + ".json")
            with open(scene, "w", encoding="utf-8") as f:
                json.dump(street if where == "fora" else scene_of(base, data, opts), f)
            clock = flags.get("hora", "21" if kind == "Raid" else "17.9") if where == "fora" else str(data["fixed"]["inside"]["Raid"]["Clock"] if kind == "Raid" else data["world"]["Clock"])
            jobs.append((where, scene, clock, [v[1] for v in rows]))
        slots = int(flags.get("partes", 1))
        for where, scene, clock, frames in jobs:
            for turn in range(4):  # máquina cheia: a foto que passou do tempo tenta de novo
                left = [f for f in frames if not os.path.exists(os.path.join(shots, f["name"] + ".png"))]
                runs = []
                for n in range(min(slots, len(left))):
                    path = os.path.join(tmp, "%s%d.json" % (where, n))
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(left[n::slots], f)
                    runs.append(subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), scene, shots, "--tamanho=" + size, "--clock=" + clock, "--quadros=" + path],
                                                 cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
                for r in runs:
                    text = r.communicate()[0]
                    if r.returncode or "erro" in text.lower():
                        print(text[-300:])
        files = []
        for where, rows in groups.items():
            for r, f in rows:
                path = os.path.join(shots, f["name"] + ".png")
                photo = Image.open(path).convert("RGB")
                if "limpa" not in flags and "salao" not in flags:
                    photo = overlay(photo, r, data, f, home, opts)
                if film:
                    photo.save(os.path.join(done, f["name"] + ".png"))
                else:
                    target = os.path.join(folder, f["name"] + ".png")
                    photo.save(target)
                    files.append(target)
        if film:
            target, wav = os.path.join(folder, name + ".mp4"), os.path.join(tmp, "som.wav")
            sound = ["-i", wav] if soundtrack(data["beats"], times[0], len(times) / fps, wav) else []
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(done, name + "_%04d.png"), *sound, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                            *(["-c:a", "aac", "-b:a", "160k"] if sound else []), "-movflags", "+faststart", target], check=True)
            print(target, len(times), "quadros")
        else:
            print("\n".join(files))


def walk_pose(phase, amount):
    """Um passo de andar (no jogo é a animação do Roblox); amount = 0: parado."""
    s, c = math.sin(phase) * amount, math.cos(phase) * amount
    return {
        "Root": [0, 0, 0, 0, 0.06 * abs(c), 0], "Waist": [-2, 5 * s, 0], "Neck": [2, -4 * s, 0],
        "RightHip": [30 * s, 0, 1], "RightKnee": [-(6 + 34 * max(0, -s) + 14 * max(0, c)) * amount, 0, 0], "LeftHip": [-30 * s, 0, -1], "LeftKnee": [-(6 + 34 * max(0, s) + 14 * max(0, -c)) * amount, 0, 0],
        "RightShoulder": [4 - 26 * s, 0, 5], "RightElbow": [16, 0, 0], "LeftShoulder": [4 + 26 * s, 0, -5], "LeftElbow": [16, 0, 0],
    }


def soundtrack(beats, start, length, wav):
    """Os sons do jogo na hora deles (os números vêm do Config, pelo casa.luau); o de fundo do lugar entra devagar e toca até o fim."""
    calls, chains = [], []
    for b in beats:
        path = os.path.join(roubo.SONS, (roubo.FILES.get(b["name"]) or b["name"].replace("som_", "")) + ".ogg")
        ms = max(0, int((b["t"] - start) * 1000))
        if not os.path.exists(path):
            print("sem o som", b["name"])
        elif ms < length * 1000:
            calls += (["-stream_loop", "-1"] if b["loop"] else []) + ["-i", path]
            chains.append("[%d:a]aresample=44100,asetrate=%d,aresample=44100,aformat=channel_layouts=stereo,volume=%.3f%s,adelay=%d|%d[s%d]" % (
                len(chains), 44100 * b["speed"], b["volume"], ",afade=t=in:d=0.7" if b["loop"] else "", ms, ms, len(chains)))
    if not chains:
        return False
    mix = ";".join(chains) + ";" + "".join("[s%d]" % i for i in range(len(chains))) + "amix=inputs=%d:normalize=0,alimiter=limit=0.9,apad,atrim=0:%.3f[out]" % (len(chains), length)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *calls, "-filter_complex", mix, "-map", "[out]", "-ac", "2", wav], check=True)
    return True


if __name__ == "__main__":
    main(sys.argv[1:])
