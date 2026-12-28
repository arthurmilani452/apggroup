#!/usr/bin/env python3
"""
Fotos de estudo dos mini-jogos da esteira (Config.TreadmillPlay): a base da prévia, com o corredor, o que vem pela lona, as letras e a câmera.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/esteira.py mapa.json <pasta> <jogo:semente:segundo[:nada|:misto][:en][:e7|:g7]> ...   (e7 = no modelo Esteira7; g7 = no EsteiraGuarda7)
        [--tamanho=960x540] [--celular=844x390] [--hora=14.5] [--base=1] [--longe=12.5] [--lado=1] [--yaw= --pitch= --fov=] [--alvo=x,y,z]
        [--medalhas=3,2,1,0,0,3] [--de-fora] [--modelos=<pasta com os .fbx das esteiras que ainda não estão aqui>]
        (jogo = Hop, Catch, Laser, Safe, Slap, Stack ou Run: só correndo; misto = errando de vez em quando; --celular = a tela de toque, em pixels: a
        barra e o dinheiro cobrem mais dela e a câmera desce; Run mostra o quadro dos jogos, com a câmera de sempre atrás dele e as --medalhas, ou, com
        --de-fora, no lugar em que os outros veem)

É ESTUDO DE COMPOSIÇÃO: o boneco é de peças redondas e a luz é a da prévia. As contas são as do jogo (esteira.luau lê o TreadmillPlay, o
TreadmillToys e o Config; as poses são as do BeltClips). A câmera é a do jogo (Play.View). A prova é no Roblox.
"""
import json
import math
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from abertura import AVENIDA, HIP, body, lune, mul, part, place, run_pose  # noqa: E402
from roubo import turn  # noqa: E402

SHAPES = {"Ball": 0, "Cylinder": 2, "Block": 5}


def hexed(rgb):
    return "%02X%02X%02X" % tuple(int(v) for v in rgb)


def around(at):
    """{ x, y, z, rx, ry, rz } do TreadmillToys.Place: CFrame.new * Angles(0, ry, 0) * Angles(rx, 0, rz)."""
    x, y, z, rx, ry, rz = at
    return place(x, y, z, rx, ry, rz)


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def looking(at, eye, up=(0, 1, 0)):
    """O quadro em `at` com o +Z virado para `eye`."""
    z = [e - a for e, a in zip(eye, at)]
    n = math.sqrt(sum(v * v for v in z)) or 1
    z = [v / n for v in z]
    x = cross(up, z)
    n = math.sqrt(sum(v * v for v in x)) or 1
    x = [v / n for v in x]
    y = cross(z, x)
    return [*at, x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]


def pieces(cf, rows, k=1.0):
    out = []
    for p in rows:
        x, y, z, rx, ry, rz = p["At"]
        size = [v * k for v in p["Size"]]
        at = mul(cf, place(x * k, y * k, z * k, rx, ry, rz))
        shape = SHAPES[p["Shape"]]
        out.append(part(shape, at, size, hexed(p["Color"]), "Neon" if p.get("Neon") else "SmoothPlastic", radius=0.03 if shape == 5 else 0))
    return out


def grown(cf, rows, k):
    """As peças de um modelo esticado em cada eixo dele (o TreadmillParts.Stretch)."""
    out = []
    for p in rows:
        x, y, z, rx, ry, rz = p["At"]
        own = place(0, 0, 0, rx, ry, rz)
        size = [v * math.sqrt(sum((own[3 + 3 * j + i] * k[j]) ** 2 for j in range(3))) for i, v in enumerate(p["Size"])]
        shape = SHAPES[p["Shape"]]
        out.append(part(shape, mul(cf, place(x * k[0], y * k[1], z * k[2], rx, ry, rz)), size, hexed(p["Color"]), "Neon" if p.get("Neon") else "SmoothPlastic", radius=0.05 if shape == 5 else 0))
    return out


def node(row, cf, swaps):
    """Uma coisa do cenário dos quatro jogos novos: o modelo, se o .fbx já existe, ou as nossas peças. Devolve as peças."""
    k = [v * row["scale"] for v in (row.get("stretch") or (1, 1, 1))]
    name = row.get("model")
    if name and os.path.exists(os.path.join(AVENIDA, "art", "blender", "out", name + ".fbx")):
        base = row["base"]
        swaps.append(dict(name=name, model="Jogo/%d" % len(swaps), pos=mul(cf, place(0, row["lift"] * k[1], 0))[:3], rot=cf[3:], yaw=0, scale=[v * base for v in k], colors={},
                          alphas={other: 1 for other in ONLY.get(name, ()) if other != row.get("only")}, moves=[]))
        return []
    out = grown(cf, row["pieces"], k)
    if row.get("alpha"):
        for p in out:
            p[18] = row["alpha"]
    return out


ONLY = dict(JogoCabecas=("Bigode", "Coxinha", "Lurdinha", "Novato", "Magrela", "Caramelo"), JogoSacola=("Verde", "Clara"))  # os rótulos de cada um no modelo que traz vários
SPARK = dict(Spark=("FFE278", 0.5, 14, 0.45, 12, 2, True), Dust=("ECE8F0", 1.4, 6, 0.45, 7, 4, False))  # cor, tamanho, velocidade, vida, quantas, arrasto, acesa


MENU = ("Hop", "Catch", "Laser", "Safe", "Slap", "Stack")


def menu(row, frame, swaps):
    """O quadro dos jogos (o TreadmillPicker): o modelo com um aro por botão, na cor da medalha, ou a placa em blocos. Devolve as peças."""
    p, k = row["place"], row["place"]["K"]
    cf = mul(frame, place(p["X"], p["Y"], p["Z"], p["Tilt"], p["Yaw"], 0))
    if not os.path.exists(os.path.join(AVENIDA, "art", "blender", "out", row["model"] + ".fbx")):
        out = grown(cf, row["rows"], (k, k, k))
        for key in row["keys"]:
            x, y, z, rx, ry, rz = key["thing"]["at"]
            out += node(dict(key["thing"], scale=key["thing"]["scale"] * k), mul(cf, place(x * k, y * k, z * k, rx, ry, rz)), swaps)
        return out
    labels = ["Quadro", "Claro", *MENU, "MolduraLado", "MolduraAlta", "Aro", "AroMedalha", "Coroa"]

    def one(keep, at, colors=None):
        swaps.append(dict(name=row["model"], model="Jogo/%d" % len(swaps), pos=at[:3], rot=cf[3:], yaw=0, scale=k, colors=colors or {}, alphas={v: 1 for v in labels if v not in keep}, moves=[]))
    one(["Quadro", "Claro", *MENU, "MolduraAlta" if p["High"] else "MolduraLado"] + (["Coroa"] if row["crown"] else []), cf)
    first = row["keys"][0]
    for key in row["keys"]:
        ring = "AroMedalha" if key["medal"] else "Aro"
        one([ring], mul(cf, place((key["x"] - first["x"]) * k, (key["y"] - first["y"]) * k, 0)), {ring: hexed(key["color"])})
    return []


def puffs(cue, frame):
    """As faíscas ou a poeira do acontecimento (o FX.Puff), sorteadas do mesmo jeito em todos os quadros."""
    kind, share = cue["puff"]
    color, size, speed, life, count, drag, glow = SPARK[kind]
    out, rng = [], random.Random(int(cue["seed"] * 1000))
    for _ in range(math.ceil(count * share)):
        a, b, v, own = rng.uniform(0, 2 * math.pi), math.radians(rng.uniform(0, 75)), rng.uniform(speed * 0.4, speed), rng.uniform(life * 0.6, life)
        if cue["age"] >= own:
            continue
        far, u = v * (1 - math.exp(-drag * cue["age"])) / drag, cue["age"] / own
        at = [cue["at"][0] + far * math.sin(b) * math.cos(a), cue["at"][1] + far * math.cos(b), cue["at"][2] + far * math.sin(b) * math.sin(a)]
        out.append(dict(at=mul(frame, place(*at))[:3], size=size * (1 - u if glow else 0.4 + 0.6 * u) * (1.5 if glow else 1), color=color, alpha=(1 - u) * (1 if glow else 0.5), glow=glow))
    return out


def tossed(cue, frame, toys, swaps):
    """O que a tela joga no ar: a trava que espirra e o ouro que voa do cofre (o FX.Toss: cai, dá um pulinho e some)."""
    out, rng = [], random.Random(int(cue["seed"] * 1000) + len(cue["key"]))
    many = {"Bolt": 1, "Burst": math.ceil(16 * cue["n"] / 5)}.get(cue["what"], 0)
    for i in range(many):
        a, fast = rng.uniform(-1.1, 1.1), rng.uniform(6, 20)
        v = [rng.uniform(5, 11), rng.uniform(8, 16), -cue["at"][2] * 2.4] if cue["what"] == "Bolt" else [fast * math.cos(a), rng.uniform(14, 26), fast * math.sin(a)]
        at = list(cue["at"]) if cue["what"] == "Bolt" else [cue["at"][0], cue["at"][1] + rng.uniform(-1, 1), rng.uniform(-1.4, 1.4)]
        spin, life, floor = [rng.uniform(-9, 9) for _ in range(3)], (1.2 if cue["what"] == "Bolt" else 1.6), 0.3
        if cue["age"] >= life:
            continue
        t, turned = 0, 0
        while t < cue["age"]:
            dt = min(1 / 60, cue["age"] - t)
            t += dt
            v[1] -= 70 * dt
            at = [p + q * dt for p, q in zip(at, v)]
            if at[1] < floor:
                at[1], v, spin = floor, [v[0] * 0.4, abs(v[1]) * 0.35, v[2] * 0.4], [s * 0.4 for s in spin]
            turned += dt
        name = "JogoTrava" if cue["what"] == "Bolt" else ("Moeda", "Nota", "Moeda")[(i + 1) % 3]
        toy = toys[name]
        out += node(dict(toy, scale=1 if cue["what"] == "Bolt" else 0.8), mul(frame, place(*at, *(math.degrees(s * turned) for s in spin))), swaps)
    return out


def text(cf, sign, board, k):
    """As letras no placar: cada uma um pouco torta."""
    out, size = [], sign["fit"] * k
    for n, g in enumerate(sign["glyphs"]):
        at = mul(cf, place((sign["x"] + g["X"] * sign["fit"]) * k, 0.05 * math.sin(n * 1.3 + 1) - sign["tall"] / 2 * size, 0, 0, 0, 3 * math.sin((n + 1) * 1.9 + 0.6)))
        out += pieces(at, g["Rows"], size)
    return out


def struck(thing, age, frame, head, torso, sizes, top, look):
    """Onde está a coisa que bateu nele (a conta do TreadmillGames.stumble) e o tamanho dela; None = já sumiu."""
    x, y, z, rx, ry, rz = thing["at"]
    name, high = thing["thing"], sizes["Head"][1]
    if name == "Cone" and age < 1:  # vira chapéu
        return mul(head, place(0, high * 0.4, 0, -7, 0, 9 * math.sin(age * 16))), 1
    if name == "Boleto" and age < 1:  # monta nas costas
        return mul(torso, place(0, -1.15, sizes["UpperTorso"][2] / 2 + 0.2, 0, 0, 8 * math.sin(age * 18))), 0.78
    if name == "Caramelo":  # acorda e vai embora pulando
        u = age / 1.1
        if u >= 1:
            return None
        n = math.hypot(0.7, look)
        sx, sz, hop = -0.7 / n, look / n, (u * 2) % 1
        up = max(0, top + y - 3 * u) + math.sin(hop * math.pi) * (2.6 if u < 0.5 else 1.4)
        return mul(frame, place(x + sx * 8.5 * u, up, z + sz * 8.5 * u, 20 * math.cos(hop * math.pi), math.degrees(math.atan2(-sx, -sz)), 0)), 1
    fly = {"Chinelo": (9, 28, 6, 14), "Banana": (-4, 30, 5, 9), "Cone": (8, 24, 5, 8), "Boleto": (8, 24, 5, 8)}[name]
    age -= 1 if name in ("Cone", "Boleto") else 0
    up = top + y + fly[1] * age - 35 * age * age
    if age > 1.1 or up < 0:
        return None
    return mul(frame, place(x + fly[0] * age, up, z + fly[2] * look * age, rx + math.degrees(fly[3] * 0.6 * age), ry + math.degrees(fly[3] * 0.4 * age), rz)), 1


def main(args):
    options = {a.split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, asks = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2:]
    os.makedirs(out, exist_ok=True)
    size = options.get("--tamanho") or "960x540"
    side = int(options.get("--lado") or 1)
    far = float(options.get("--longe") or 12.5)
    wide, high = (int(v) for v in size.split("x"))
    screen = [round(720 * wide / high), 720, False]
    if options.get("--celular"):
        screen = [*(int(v) for v in options["--celular"].split("x")), True]
    with open(source, encoding="utf-8") as f:
        data = json.load(f)
    which = "Plot%s/Built/Treadmill/" % (options.get("--base") or 4)
    mat = next(s for s in data["swaps"] if (s.get("model") or "").startswith(which))
    bx, by, bz = mat["pos"]
    frame = place(bx, by, bz, 0, mat["yaw"])
    data["swaps"].remove(mat)  # a esteira vai em cada foto: dá para trocar o modelo
    # só a base dele: o resto do mapa quase não aparece e pesa em cada foto
    reach = float(options.get("--raio") or 62)
    data["swaps"] = [s for s in data["swaps"] if math.hypot(s["pos"][0] - bx, s["pos"][2] - bz) < reach]
    data["lights"] = [v for v in data["lights"] if math.hypot(v[0] - bx, v[2] - bz) < reach]
    for key in ("texts", "textures", "pictures"):
        data[key] = [t for t in data[key] if math.hypot(t["c"][0] - bx, t["c"][2] - bz) < reach]
    data["terrain"] = data["life"] = None
    # o letreiro da esteira também: ele diz o nome do modelo que está na foto
    panel = [t for t in data["texts"] if math.hypot(t["c"][0] - bx, t["c"][2] - bz) < 7]
    data["texts"] = [t for t in data["texts"] if t not in panel]
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    parsed = []
    for a in asks:
        bits = a.split(":")
        belt_name = next(({"e": "Esteira", "g": "EsteiraGuarda"}[b[0]] + b[1:] for b in bits[3:] if b[0] in "eg" and b[1:].isdigit()), mat["name"])
        parsed.append(dict(kind="Hop" if bits[0] == "Run" else bits[0], run=bits[0] == "Run", seed=int(bits[1]), t=float(bits[2]), play=next((b for b in bits if b in ("nada", "misto")), "certo"), lang="en" if "en" in bits else "pt", look=side, far=far, screen=screen,
                           esteira=belt_name, belt=belt_name, limbs=sizes, medals=[int(v) for v in options["--medalhas"].split(",")] if options.get("--medalhas") else None, stand="--de-fora" in options))
    with tempfile.TemporaryDirectory() as tmp:
        answer = lune("esteira", parsed, tmp)
        V, P, belt = answer["fixos"]["V"], answer["fixos"]["P"], answer["fixos"]["Belt"]
        poses = []
        for ask, row in zip(parsed, answer["quadros"]):
            pose = {"base": run_pose(ask["t"] * 2 * math.pi * 1.7, 5)}
            press = row.get("press")
            if ask["run"]:
                pass
            elif press and ask["kind"] == "Hop" and ask["t"] - press["T"] < 0.66:
                pose.update(clip="BeltHop", t=ask["t"] - press["T"])
            elif press and ask["kind"] == "Catch" and ask["t"] - press["T"] < 0.3:
                pose.update(clip="BeltLeft" if row["lane"] > 0 else "BeltRight", t=ask["t"] - press["T"])
            hits = [h for h in (row["hits"] or []) if h] if isinstance(row["hits"], list) else list(row["hits"].values())
            missed = [h for h in hits if h["result"] == "Miss" and h["thing"] in ("Cone", "Chinelo", "Banana", "Caramelo", "Boleto") and 0 <= ask["t"] - h["at"] < 0.95]
            if missed:
                pose.update(clip="BeltTrip", t=ask["t"] - missed[-1]["at"])
            if row.get("clip") and not ask["run"]:
                pose.update(clip=row["clip"]["name"], t=row["clip"]["t"])
            if row.get("over") is not None and row["perfect"]:
                pose.update(clip="Escaped", t=min(1.3, row["over"]))
            poses.append(pose)
        rows = []
        for a, ask, row, posed in zip(asks, parsed, answer["quadros"], lune("poses", poses, tmp)):
            parts, smoke, swaps = [], [], [dict(name=ask["esteira"], model="Jogo/Esteira", pos=mat["pos"], rot=frame[3:], yaw=0, scale=1, colors={}, alphas={}, moves=[])]
            top = belt["Top"]
            run = 0.4 if ask["run"] else row["runX"]
            z = 0 if ask["run"] else row["lane"] * P["Catch"]["Lane"]
            root = mul(frame, place(run, top + HIP, z, 0, 90))  # de frente para o painel (-X)
            if row.get("bones"):  # o raio-x do LASER!
                for limb, bones in row["bones"].items():
                    parts += pieces(mul(root, posed["parts"][limb]), bones)
            else:
                parts += body({"who": "Robber", "bare": True}, root, posed["parts"], sizes)[0]
            for one in row.get("nodes") or []:
                parts += node(one, mul(mul(root, posed["parts"]["RightHand"]) if one.get("hand") else frame, around(one["at"])), swaps)
            if row.get("menu"):
                parts += menu(row["menu"], frame, swaps)
            for cue in row.get("cues") or []:
                if cue.get("puff"):
                    smoke += puffs(cue, frame)
                parts += tossed(cue, frame, answer["fixos"]["Toys"], swaps)
            if not ask["run"] and not row.get("nodes"):
                for thing in row["things"]:
                    x, y, tz, rx, ry, rz = thing["at"]
                    cf, k, lift, age = mul(frame, place(x, top + y, tz, rx, ry, rz)), 1, thing.get("lift") or 0, thing.get("missed")
                    if age is not None:
                        spot = struck(thing, age, frame, mul(root, posed["parts"]["Head"]), mul(root, posed["parts"]["UpperTorso"]), sizes, top, side)
                        if not spot:
                            continue
                        (cf, k), lift = spot, 0
                    if thing.get("model"):
                        swaps.append(dict(name=thing["model"], model="Jogo/%d" % len(swaps), pos=mul(cf, place(0, lift, 0))[:3], rot=cf[3:], yaw=0, scale=thing["scale"], colors={}, alphas={}, moves=[]))
                    else:
                        parts += pieces(cf, thing["pieces"], k)
                    if age is None and thing["at"][1] < 6 and x > belt["X0"]:  # a sombra
                        wide = 1.9 if ask["kind"] == "Hop" else 1.2
                        parts.append(part(2, mul(frame, place(x, top + 0.03, tz, 0, 0, 90)), (0.03, wide, wide), "101018", "SmoothPlastic", 0.6, 0))
                if ask["kind"] == "Hop":
                    a0, a1 = row["zone"]
                    C = V["Cross"]
                    for n in range(int(C["Bars"])):
                        lane = (n - (C["Bars"] - 1) / 2) * C["Step"]
                        parts.append(part(5, mul(frame, place((a0 + a1) / 2, top + C["High"] / 2, lane)), (a1 - a0, C["High"], C["Width"]), hexed(C["Now"] if row["near"] else C["Color"]), "Neon" if row["near"] else "SmoothPlastic", C["Fade"] if row["near"] else 0, 0, 0.02))
                else:
                    S = V["Strip"]
                    for lane in (-1, 0, 1):
                        on = lane == row["lane"]
                        parts.append(part(5, mul(frame, place((S["X0"] + S["X1"]) / 2, top + 0.03, lane * P["Catch"]["Lane"])), (S["X1"] - S["X0"], 0.04, S["Width"]), hexed(S["Color"]), "Neon", S["On"] if on else S["Off"], 0, 0.02))
            view = dict(Yaw=0, Pitch=-17, Fov=70, Far=far, X=run, Y=5.3 - top) if ask["run"] else row["view"]
            if options.get("--alvo"):
                view = dict(view, **dict(zip("XYZ", (float(v) for v in options["--alvo"].split(",")))), Far=far)
            yaw, pitch, fov = float(options.get("--yaw") or view["Yaw"]), float(options.get("--pitch") or view["Pitch"]), float(options.get("--fov") or view["Fov"])
            ry, rp, dist = math.radians(yaw), math.radians(-pitch), view["Far"]
            back = (math.cos(rp) * math.cos(ry), math.sin(rp), math.cos(rp) * math.sin(ry))
            focus = (view["X"], top + view["Y"], view.get("Z") or 0)
            pos, look = (mul(frame, place(*(f + b * k for f, b in zip(focus, back))))[:3] for k in (dist, 0))
            lights = []
            if not ask["run"]:  # o placar no poste, de frente para a câmera, e a luz do jogo em cima da lona
                board, B, L = row["board"], V["Board"], V["Lamp"]
                k = board["k"]
                fat, X = B["Post"][2], [mul(frame, place(*axis))[:3] for axis in ((0, 0, 0), (1, 0, 0))]
                here = mul(frame, place(*board["at"][:3]))[:3]
                parts += pieces(looking(here, pos), board["plate"], k)
                parts += pieces(looking(here, pos), board["bulbs"], k)
                for sign in board["texts"]:
                    parts += text(looking(here, pos), sign, board, k)
                if board.get("stem"):  # no poste; sem ele, pendurado no guindaste
                    foot, bend = (mul(frame, place(board["stem"][0], y, board["stem"][1]))[:3] for y in (0, board["at"][1] - 0.6))
                    face = looking(here, pos)
                    along = sum((a - b) * -face[5 + 3 * j] for j, (a, b) in enumerate(zip(here, bend))) / max(0.01, math.dist(here, bend))
                    behind = mul(face, place(0, 0, -(0.12 + B["Thick"] * 0.8) * k - fat / 2 * math.sqrt(max(0, 1 - along * along))))[:3]  # o Sets.Grip
                    for low, high_, up in ((foot, bend, [v - u for u, v in zip(*X)]), (bend, behind, (0, 1, 0))):
                        pipe = mul(looking([(p + q) / 2 for p, q in zip(low, high_)], high_, up), place(0, 0, 0, 0, 90))
                        parts.append(part(SHAPES["Cylinder"], pipe, (math.dist(low, high_), fat, fat), hexed(B["Frame"]), "SmoothPlastic", 0))
                    parts.append(part(SHAPES["Ball"], place(*bend), [fat * 1.25] * 3, hexed(B["Frame"]), "SmoothPlastic", 0))
                if "--sem-luz" not in options:
                    over = L["Over"][ask["kind"]]
                    lights.append([*mul(frame, place(over[0], over[1], over[2] * side))[:3], int(hexed(L["Color"]), 16), L["Range"], L["Bright"]])
            wrote = [dict(t, text=row["sign"]["title" if "Nv" in t["text"] else "speed"]) if t.get("text") else t for t in panel]
            rows.append(dict(name=a.replace(":", "_"), texts=wrote, pos=pos, look=look, fov=fov, roll=0, parts=parts, swaps=swaps, lights=lights, cones=[], spots=[], puffs=smoke))
        cut, path = os.path.join(tmp, "mapa.json"), os.path.join(tmp, "quadros.json")
        with open(cut, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f)
        # as esteiras que ainda não estão aqui, emprestadas de outra pasta só enquanto a foto sai
        ours, lent = os.path.join(AVENIDA, "art", "blender", "out"), []
        for name in {ask["esteira"] for ask in parsed} if options.get("--modelos") else ():
            there, here_ = (os.path.join(d, name + ".fbx") for d in (options["--modelos"], ours))
            if os.path.exists(there) and not os.path.exists(here_):
                os.symlink(there, here_)
                lent.append(here_)
        try:
            with turn():
                subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), cut, out, "--tamanho=" + size, "--quadros=" + path, "--clock=" + (options.get("--hora") or "14.5")], cwd=AVENIDA, check=True)
        finally:
            for link in lent:
                os.unlink(link)


if __name__ == "__main__":
    main(sys.argv[1:])
