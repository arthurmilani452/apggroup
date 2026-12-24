#!/usr/bin/env python3
"""
Fotos e filme de estudo das cenas curtas (Config.BaseUp, MugShot, Crowd, LiveBody e Cheer): o mapa da prévia, com os bonecos nas poses do BodyClips.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/cenas.py mapa.json <pasta> <cena> [segundo ...] [--tamanho=960x540] [--hora=14]    uma foto por instante
    python3 avenida/tools/preview/cenas.py mapa.json <pasta> <cena> --filme [--fps=24] [--partes=2]                  o filme sem som (.mp4)

    cenas: casa e maquina (a base melhorou; pedem os segundos; a maquina vale enquanto ela morar no quintal), queda (o tombo antes da foto da delegacia), balcao e rua (o povo reage), vivo (o boneco
    parado), entrega1 a entrega4 (as comemorações) e zona1 a zona5 (a chegada). As paradas aceitam várias da mesma hora de uma vez: balcao,rua,vivo

É ESTUDO: o boneco é de peças redondas (no jogo é o avatar de quem joga) e a luz e a fumaça são as da prévia. As contas são as do jogo (cenas.luau lê o
BaseUpRules e o Config; as poses saem do BodyClips pelo poses.luau). A prova é no Roblox.
"""
import json
import math
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco é o mesmo da cena de abertura
from roubo import at, turn  # noqa: E402

mul, HIP, STAND = abertura.mul, abertura.HIP, abertura.STAND
HOUSE = ("Casa", "Porta", "Trava", "PlacaDono")
SHOWS = dict(  # peça do Config.BaseUp, a base onde acontece, a base de onde vem a peça nova, os modelos dela e onde a pessoa fica (no frame da base)
    casa=("House", "Plot2", "Plot3", HOUSE, (-5, 8, -27)),
    maquina=("Farm", "Plot2", "Plot3", ("Maquina",), (-9, 20, 40)),
)


def hexa(rgb):
    return "%02X%02X%02X" % tuple(rgb)


def number(rgb):
    return int(hexa(rgb), 16)


def inverse(a):
    r = a[3:]
    t = [r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]]
    return [*(-sum(t[i * 3 + k] * a[k] for k in range(3)) for i in range(3)), *t]


def scaled(a, tall, wide):
    """O CFrame `a` esticado no quadro da peça (y por tall, x e z por wide): a posição e as três linhas da matriz."""
    k = (wide, tall, wide)
    return [a[i] * k[i] for i in range(3)] + [a[3 + i * 3 + c] * k[i] for i in range(3) for c in range(3)]


def plot_of(data, name):
    p = next(p for p in data["marks"]["plots"] if p["name"] == name)
    return abertura.place(*p["pos"], 0, math.degrees(math.atan2(p["front"][0], p["front"][2])))


def take(data, plot, names):
    """As peças da base que começam com um destes nomes, no frame dela."""
    base = inverse(plot_of(data, plot))
    return [(s, mul(base, abertura.place(*s["pos"], 0, s["yaw"]))) for s in data["swaps"] if s["model"].startswith(plot + "/Built/") and s["name"].startswith(names)]


def box_of(pieces):
    """O meio das peças no chão e o tamanho delas (como o rigOf do BaseUp.luau)."""
    with open(os.path.join(abertura.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        shapes = {m["name"]: m for m in json.load(f)}
    lo, hi = [1e9] * 3, [-1e9] * 3
    for s, rel in pieces:
        m = shapes[s["name"]]
        for c in range(8):
            p = mul(rel, at(*(m["max" if c >> i & 1 else "min"][i] for i in range(3))))[:3]
            lo, hi = [min(a, b) for a, b in zip(lo, p)], [max(a, b) for a, b in zip(hi, p)]
    return at((lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2), (hi[0] - lo[0], hi[1], hi[2] - lo[2])


class Puffs:
    """As partículas do FX.Puff, com as contas dele: direção, velocidade, freio, subida, tamanho e transparência."""

    def __init__(self, seed):
        self.dice, self.list = random.Random(seed), []

    def add(self, t0, where, kind, forward=None):
        for _ in range(kind["Count"]):
            if forward:
                d = [f + self.dice.uniform(-1, 1) * math.tan(math.radians(min(80, kind["Spread"]))) for f in forward]
            else:
                d = [self.dice.gauss(0, 1) for _ in range(3)]
            n = math.sqrt(sum(v * v for v in d)) or 1
            self.list.append((t0, where, [v / n for v in d], kind["Speed"] * self.dice.uniform(0.4, 1), kind["Life"] * self.dice.uniform(0.6, 1), kind))

    def at(self, t):
        out = []
        for t0, where, d, speed, life, kind in self.list:
            u = (t - t0) / life
            if 0 <= u < 1:
                held = (1 - math.exp(-kind["Drag"] * (t - t0))) / kind["Drag"]
                p = [where[i] + d[i] * speed * held + (kind["Rise"] * (t - t0) ** 2 / 2 if i == 1 else 0) for i in range(3)]
                size = kind["Size"][0] + (kind["Size"][1] - kind["Size"][0]) * u
                out.append(dict(at=p, size=max(0.05, size), color=hexa(kind["Color"]), alpha=(1 - kind["Alpha"]) * (1 - u), glow=kind["Glow"] > 0.5))
        return out


def poses(asks, folder):
    return [r["parts"] for r in abertura.lune("poses.luau", asks, folder)]


def notes_of(rows, where, note):
    out = []
    for x, y, z, yaw, tilt, left in rows:
        cf = mul(at(where[0] + x, where[1] + y, where[2] + z), mul(abertura.place(0, 0, 0, math.degrees(tilt)), mul(abertura.place(0, 0, 0, 0, math.degrees(yaw)), abertura.place(0, 0, 0, 0, 0, math.degrees(tilt * 0.6)))))
        w, h, d = note["Size"]
        out.append([1, *cf, w, h, d, number(note["Color"]), "SmoothPlastic", 1 - left, 1])
        out.append([1, *cf, w * 0.42, h * 1.35, d * 0.56, number(note["Face"]), "SmoothPlastic", 1 - left, 0])
    return out


def base_up(data, name, times, folder, sizes, aspect):
    """Melhorou a base: a peça antiga treme e some num puf, a nova (a do nível seguinte, da base ao lado) cai do alto."""
    kind, here, there, names, (px, pz, turned) = SHOWS[name]
    base = plot_of(data, here)
    old, new = take(data, here, names), take(data, there, names)
    gone = [s for s, _ in old]
    out = dict(data)
    out["swaps"] = [s for s in data["swaps"] if s not in gone]
    if name == "casa":  # a máquina e o cofre vão morar dentro da casa: no estudo o quintal já aparece sem eles
        out["swaps"] = [s for s in out["swaps"] if not s["model"].startswith(here + "/Built/Mint/")]
        safe = mul(base, at(0, 0, -14))
        # as peças do cofre descem para fora da vista (tirar da lista mudaria o número das outras, e as luzes apontam por número)
        out["parts"] = [[*q[:2], -500, *q[3:]] if max(q[13], q[15]) < 8 and math.dist((q[1], q[3]), (safe[0], safe[2])) < 4 else q for q in data["parts"]]
    if "PlacaDono" in names:  # a placa do dono conta no tamanho, mas aqui não aparece: o nome é de quem joga, e vazia ela parece defeito
        sign = next(mul(base, rel) for s, rel in old if s["name"] == "PlacaDono")
        out["texts"] = [t for t in data["texts"] if math.dist((t["c"][0], t["c"][2]), (sign[0], sign[2])) > 7]
    (mid_old, _), (mid, size) = box_of(old), box_of(new)
    rig_old, rig = mul(base, mid_old), mul(base, mid)
    ask = abertura.lune("cenas.luau", dict(kind=kind, times=times, floor=-size[1] * 0.5), folder)
    B, row = ask["B"], ask["row"]
    note = dict(B["Note"])
    fx = Puffs(3)
    box_old = box_of(old)[1]
    for _ in range(row["Puffs"]):
        spot = mul(rig_old, at((fx.dice.random() - 0.5) * box_old[0] * 0.8, fx.dice.uniform(0.15, 0.85) * box_old[1], (fx.dice.random() - 0.5) * box_old[2] * 0.8))
        fx.add(B["Shake"], spot[:3], B["Smoke"])
    for i in range(row["Puffs"] + 3):
        a = (i + fx.dice.uniform(-0.3, 0.3)) / (row["Puffs"] + 3) * 2 * math.pi
        side = (math.cos(a), math.sin(a))
        edge = min(size[0] / 2 / max(0.01, abs(side[0])), size[2] / 2 / max(0.01, abs(side[1])))
        p, q = mul(rig, at(side[0] * edge * 0.94, 0.4, side[1] * edge * 0.94)), mul(rig, at(side[0] * edge * 1.94, 0.4 + edge * 0.35, side[1] * edge * 1.94))
        fx.add(ask["land"], p[:3], B["Dust"], [q[k] - p[k] for k in range(3)])
    fx.add(ask["land"], mul(rig, at(0, size[1] * 0.55, 0))[:3], B["Spark"])
    # a câmera do shotOf: de frente, um pouco de lado, girando e chegando perto
    fit = max(1, min(2.1, 1.25 / max(0.3, aspect)))
    far = (max(size[0], size[2], size[1] * 1.2) * row["Eye"]["Far"] + row["Eye"]["Add"]) * fit
    up, look = math.radians(row["Eye"]["Up"]), mul(rig, at(0, size[1] * 0.4, 0))[:3]
    who = poses([{"base": STAND}], folder)[0]
    frames = []
    for t, r in zip(times, ask["rows"]):
        u = max(0, min(1, (t + B["Blend"]) / (ask["total"] + B["Blend"])))
        eased = u * u * (3 - 2 * u)
        side = math.radians(24) - math.radians(B["Drift"]) * (eased - 0.5)
        eye = mul(rig, at(math.sin(side) * math.cos(up), 0, math.cos(side) * math.cos(up)))
        k = far * (1 - B["Push"] * eased)
        eye = [look[0] + (eye[0] - rig[0]) * k, look[1] + math.sin(up) * k, look[2] + (eye[2] - rig[2]) * k]
        roll, hit = 0, t - ask["land"]
        if 0 < hit < 0.4:
            q = B["Quake"] * (1 - hit / 0.4) ** 2
            eye[1] += math.sin(t * 90) * q * 0.4
            roll = math.sin(t * 70) * q * 0.9
        models, parts = [], []

        def put(pieces, frame, middle, extra, tall, wide):
            back = inverse(middle)
            for s, rel in pieces:
                if s["name"] == "PlacaDono":
                    continue
                cf = mul(mul(frame, extra), scaled(mul(back, rel), tall, wide))
                models.append(dict(name=s["name"], at=cf, scale=s.get("scale") or 1, moves={}, colors=s.get("colors") or {}, alphas=s.get("alphas") or {}))
        if r["old"]["size"] > 0:
            o = r["old"]
            put(old, rig_old, mid_old, abertura.place(o["x"], 0, o["z"], o["rx"], o["ry"], o["rz"]), o["size"], o["size"])
        if r.get("new"):
            n = r["new"]
            put(new, rig, mid, at(0, n["lift"], 0), n["tall"], n["wide"])
        if 0 <= hit < B["Ring"]["Time"]:  # o anel de luz no chão
            v = 1 - (1 - hit / B["Ring"]["Time"]) ** 2
            wide = max(size[0], size[2]) * 1.1 * (0.5 + (B["Ring"]["Grow"] - 0.5) * v)
            parts.append([2, *mul(at(rig[0], 0.42, rig[2]), abertura.place(0, 0, 0, 0, 0, 90)), 0.1, wide, wide, number(B["Ring"]["Color"]), "Neon", 0.35 + 0.65 * v, 0])
        parts += notes_of(r["notes"], (rig[0], rig[1] + size[1] * 0.5, rig[2]), note)
        body, _ = abertura.body(dict(who="Robber", bare=True), mul(base, abertura.place(px, HIP, pz, 0, turned)), who, sizes)
        parts += body
        glow = B["Light"]["Brightness"] * max(0, 1 - (max(0, hit) / B["Light"]["Time"]) ** 2) if hit >= 0 else 0
        lights = [[rig[0], rig[1] + size[1] * 0.5 + 2, rig[2], number(B["Light"]["Color"]), min(60, max(size[0], size[2]) + 14), glow]]
        frames.append(dict(cam=[*eye, *look, B["Fov"], roll], parts=parts, models=models, puffs=fx.at(t), lights=lights))
    return out, frames, dict(pos=frames[0]["cam"][:3], target=look, zone=0)


PEOPLE = dict(  # as roupas de quem passa: camisa, calça, cabelo, pele
    laranja=("F08A2E", "2F4A78", "3A2620", "C98A5E"), roxo=("8A56D8", "3A3A46", "1E1A1C", "F0C088"), verde=("3FA86A", "5A4A3A", "7A4A2A", "E8B27E"), azul=("3C8CE0", "2B2F4A", "2A1C16", "8A5A3C"),
    rosa=("F2609C", "3B3F5E", "5A2E1C", "F0C088"), amarelo=("F7C437", "2F4A78", "201816", "B97A50"),
)


def person(base, parts, sizes, look):
    """Uma pessoa de blocos redondos (no jogo, os pedestres e o avatar de cada um), com as peças na pose."""
    shirt, pants, hair, skin = PEOPLE[look]
    out = []
    for name, cf in parts.items():
        if name == "HumanoidRootPart":
            continue
        limb = "Arm" in name or "Leg" in name
        color = skin if name == "Head" or "Hand" in name or "LowerArm" in name else "F4F1E6" if "Foot" in name else pants if "Leg" in name or name == "LowerTorso" else shirt
        size = [sizes[name][0] * (0.96 if limb else 1), sizes[name][1] * (1.12 if limb else 1), sizes[name][2] * (0.96 if limb else 1)]
        out.append(abertura.part(5, mul(base, cf), size, color, radius=0.42 if name == "Head" else 0.14 if "Hand" in name or "Foot" in name else 0.26))
    head = mul(base, parts["Head"])
    for x, y, z, size, color, r in ((-0.25, 0.1, -0.58, (0.2, 0.28, 0.06), "14182C", 0.03), (0.25, 0.1, -0.58, (0.2, 0.28, 0.06), "14182C", 0.03), (0, -0.26, -0.575, (0.34, 0.2, 0.05), "7A3B2E", 0.02),
                                    (0, 0.5, 0.05, (1.28, 0.42, 1.28), hair, 0.18), (0, 0.18, 0.5, (1.26, 0.7, 0.34), hair, 0.14)):
        out.append(abertura.part(5, mul(head, at(x, y, z)), size, color, radius=r))
    return out


def palm(base, parts, sizes, side):
    return mul(mul(base, parts[side + "Hand"]), at(0, -sizes[side + "Hand"][1] * 0.55, 0))


def yard(plot, x, z, yaw):
    """Um ponto do quintal de uma base (no frame dela: +z = a rua)."""
    return ("Plot%d" % plot, x, 0, z, yaw)


RUN = abertura.run_pose
STAGES = dict(  # câmera (de onde, para onde, lente), hora, luzes e quem está na foto: { onde (x, chão, z, giro), roupa, pose }
    balcao=dict(cam=(119.6, 5.9, -34.6, 115.7, 4.5, -46, 46), hour=14, lights=[(113.5, 10, -36, 0xFF6A5A, 26, 0.9)],
                who=[dict(at=(116.5, 0.2, -46, 180), look="laranja", clip="HandsUp", t=0.12, base=STAND)]),
    rua=dict(cam=(106.5, 5.4, -7.5, 113.5, 4.2, -24, 56), hour=14, lights=[(113.5, 9, -25, 0xFF4A40, 34, 2.6)],
             who=[dict(at=(108.2, 0.3, -20.6, 62), look="roxo", clip="Panic", t=0.1, base=RUN(0.9, 12)), dict(at=(117.4, 0.3, -21.6, -74), look="verde", clip="Panic", t=0.32, base=RUN(3.7, 12))],
             models=[("Cachorro", (112.6, 1.35, -18.6, 150), 1)]),
    vivo=dict(cam=(113.8, 4.9, -5.4, 113.8, 3.1, -24, 58), hour=14, lights=[],
              who=[dict(at=(103.4, 0.3, -20.6, 186), look="thief", clip="CountCash", t=0.42, base=STAND, prop="maco"), dict(at=(108.6, 0.3, -20.6, 172), look="rosa", clip="CoinFlip", t=0.7, base=STAND, prop="moeda"),
                   dict(at=(113.8, 0.3, -20.6, 238), look="azul", clip="Winded", t=0.5, base=STAND), dict(at=(119, 0.3, -20.6, 118), look="amarelo", clip="TipToe", t=0.3, base=STAND),
                   dict(at=(124.6, 0.3, -20.6, 112), look="verde", clip="RollLand", t=0.3, base=STAND)]),
    # as quatro comemorações, da menor para a maior, cada uma na casa do nível dela
    entrega1=dict(cam=("Plot1", 4.6, 3.4, 24.5, -0.5, 4, 14, 50), hour=14, lights=[], who=[dict(at=yard(1, -0.6, 14.5, 204), look="rosa", clip="CheerPunch", t=0.4, base=STAND, notes=(5, 0.5))]),
    entrega2=dict(cam=("Plot2", -3.6, 3, 24.5, 0.6, 4.2, 14, 50), hour=14, lights=[], who=[dict(at=yard(2, 0.6, 14.5, 172), look="thief", clip="CheerRain", t=0.95, base=STAND, notes=(26, 0.62))]),
    entrega3=dict(cam=("Plot3", -3.4, 8.2, 26.5, 0.3, 4.2, 15.6, 50), hour=14, lights=[], who=[dict(at=yard(3, 0.2, 14, 192), look="azul", clip="KneeSlide", t=0.96, base=STAND, notes=(16, 0.72))]),
    entrega4=dict(cam=("Plot4", 3.2, 3, 23.4, 0, 3.6, 14, 50), hour=14, lights=[], who=[dict(at=yard(4, 0, 14.5, 192), look="amarelo", clip="ChineloDance", t=1.15, base=STAND, prop="chinelo")]),
    queda=dict(cam=(180.6, 4.8, 5, 188.8, 3.4, 13, 46), hour=21, lights=[(183.5, 7.5, 8.5, 0xFFF0D0, 26, 1.7), (185.6, 6, 17, 0x3F7BFF, 22, 2.2), (190.5, 6, 14.5, 0xFF3A3A, 20, 2)],
               who=[dict(at=(187.6, 0.1, 11.8, 40), look="masked", clip="Dizzy", t=0, base=STAND, stars=True), dict(at=(187.9, 0.1, 15.3, 24), look="cop", clip="Melee", t=0, base=STAND, prop="cassetete")],
               models=[("Malote", (188.1, 0.92, 9.4, 30), 1)], money=((188.1, 1.5, 9.7), 16, 0.26)),
)


for n_, hour_ in ((1, 14), (2, 14), (3, 14), (4, 18.5), (5, 14)):  # quem acabou de entrar em cada zona: o fundo do nome da zona (ZoneTitle)
    x_ = 45 + 200 * (n_ - 1)
    STAGES["zona%d" % n_] = dict(cam=(x_ + 11, 9.5, 4, x_ + 66, 8.5, -4, 62), hour=hour_, lights=[], who=[dict(at=(x_ + 27, 0.1, 0.5, -84), look="thief", base=RUN(0.9, 12))])


def still(data, name, folder, sizes):
    """Uma foto parada: gente nas poses dos clipes, com o que têm na mão, no mapa de verdade."""
    S = STAGES[name]

    def spot(p):
        if isinstance(p[0], str):
            return mul(plot_of(data, p[0]), abertura.place(p[1], p[2], p[3], 0, p[4]))
        return abertura.place(p[0], p[1], p[2], p[4] if len(p) > 4 else 0, p[3])
    c = S["cam"]
    if isinstance(c[0], str):
        base = plot_of(data, c[0])
        cam = [*mul(base, at(*c[1:4]))[:3], *mul(base, at(*c[4:7]))[:3], c[7], 0]
    else:
        cam = [*c, 0]
    who, parts, models = S["who"], [], []
    posed = poses([{k: w[k] for k in ("base", "clip", "t") if k in w} for w in who], folder)
    info = abertura.lune("cenas.luau", dict(kind="House", times=[0.98 + w.get("notes", (0, 0))[1] for w in who] + [0.98 + S.get("money", (0, 0, 0))[2]], floor=-3.1), folder)
    note = dict(info["B"]["Note"], Size=[1.1, 0.06, 0.56])
    for w, pose, row in zip(who, posed, info["rows"]):
        floor = spot(w["at"])
        root = mul(floor, at(0, HIP, 0))
        if w["look"] in ("thief", "masked", "cop"):
            parts += abertura.body(dict(who="Cop" if w["look"] == "cop" else "Robber", bare=w["look"] == "thief"), root, pose, sizes)[0]
        else:
            parts += person(root, pose, sizes, w["look"])
        right, left = palm(root, pose, sizes, "Right"), palm(root, pose, sizes, "Left")
        lay = abertura.place(0, 0, 0, 90)
        if w.get("prop") == "maco":
            parts += [abertura.part(1, mul(left, lay), (0.95, 0.36, 0.5), "46C96B"), abertura.part(1, mul(left, lay), (0.3, 0.39, 0.53), "FAECBE"), abertura.part(1, mul(right, lay), (0.95, 0.05, 0.5), "46C96B")]
        elif w.get("prop") == "moeda":
            u = (w["t"] - 0.34) / 0.8
            parts.append(abertura.part(2, mul(mul(at(right[0], right[1] + 0.3 + 4 * 3.4 * u * (1 - u), right[2]), [0, 0, 0, *floor[3:]]), abertura.place(0, 0, 0, 0, 62)), (0.12, 0.62, 0.62), "FFC83D", "Metal"))
        elif w.get("prop") == "chinelo":
            grip = mul(mul(root, pose["RightHand"]), mul(at(0, -sizes["RightHand"][1] / 2 - 0.45, 0), lay))
            models.append(dict(name="Chinelo", at=grip, scale=1, moves={}))
        elif w.get("prop") == "cassetete":  # como a farda do policial segura (Config: Cassetete)
            models.append(dict(name="Cassetete", at=mul(mul(root, pose["RightHand"]), abertura.place(0, 0, 0, -60)), scale=1, moves={}))
        if w.get("stars"):  # as estrelinhas de quem está tonto (Config.FX.Dizzy)
            for k in range(3):
                a = math.radians(k * 120 + 35)
                spot3 = at(root[0] + math.cos(a) * 1.4, root[1] + 2.6, root[2] + math.sin(a) * 1.4)
                face = mul(spot3, abertura.place(0, 0, 0, 0, math.degrees(math.atan2(cam[0] - spot3[0], cam[2] - spot3[2]))))
                parts += [abertura.part(1, mul(face, abertura.place(0, 0, 0, 0, 0, spin + k * 9)), (0.66, 0.17, 0.08), "FFD63D", "Neon") for spin in (0, 60, 120)]
        if w.get("notes"):
            head = mul(root, at(0, 1.6, 0))
            parts += notes_of([[v[0] * 0.42, v[1] * 0.42, v[2] * 0.42, *v[3:]] for v in row["notes"][:w["notes"][0]]], head, note)
    for model, where, scale in S.get("models", ()):
        models.append(dict(name=model, at=spot(where), scale=scale, moves={}))
    if S.get("money"):
        where, count, _ = S["money"]
        parts += notes_of([[v[0] * 0.5, max(-1.2, v[1] * 0.3), v[2] * 0.5, *v[3:]] for v in info["rows"][-1]["notes"][:count]], where, note)
    frame = dict(cam=cam, parts=parts, models=models, puffs=[], lights=[list(v) for v in S["lights"]])
    return frame, dict(pos=cam[:3], target=cam[3:6], zone=1 if not isinstance(c[0], str) else 0)


def shoot(data, frames, light, out, opts):
    w, h = opts.get("tamanho", "960x540").split("x")
    with tempfile.TemporaryDirectory() as folder:
        scene, film = os.path.join(folder, "mapa.json"), os.path.join(folder, "filme.json")
        with open(scene, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with open(film, "w", encoding="utf-8") as f:
            json.dump(dict(luz=light, frames=frames), f)
        parts = int(opts.get("partes", 1))
        with turn():
            jobs = [subprocess.Popen(["nice", "node", os.path.join(abertura.HERE, "render.mjs"), scene, out, "--tamanho=%sx%s" % (w, h), "--clock=" + opts.get("hora", "14"),
                                      "--filme=%s:%d/%d" % (film, i, parts)], stdout=subprocess.DEVNULL) for i in range(parts)]
            for job in jobs:
                assert job.wait() == 0, "o desenho falhou"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    with open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    out, name = args[1], args[2]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(abertura.HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = {k: v for k, v in json.load(f)["parts"].items()}
    w, h = (int(v) for v in opts.get("tamanho", "960x540").split("x"))
    fps = int(opts.get("fps", 24))
    times = [float(v) for v in args[3:]]
    with tempfile.TemporaryDirectory() as folder:
        if "filme" in opts:
            times = [i / fps - 0.25 for i in range(round(2.75 * fps))]
        stills = name.split(",") if name.split(",")[0] in STAGES else []
        if stills:  # as fotos paradas da mesma hora saem de uma carga só do mapa: balcao,rua,vivo,entrega
            opts.setdefault("hora", str(STAGES[stills[0]]["hour"]))
            scene, frames = data, []
            for one in stills:
                frame, light = still(data, one, folder, sizes)
                frames.append(dict(frame, luz=light))
        else:
            scene, frames, light = base_up(data, name, times, folder, sizes, w / h)
    shots = os.path.join(out, name) if "filme" in opts else out
    os.makedirs(shots, exist_ok=True)
    shoot(scene, frames, light, shots, opts)
    if "filme" in opts:
        target = os.path.join(out, name + ".mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(shots, "q%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-movflags", "+faststart", target], check=True)
        print(target, len(frames), "quadros")
        return
    names = stills or [name + "_" + ("%.2f" % t).replace(".", "") for t in times]
    for i, one in enumerate(names):
        os.replace(os.path.join(shots, "q%04d.png" % i), os.path.join(out, one + ".png"))
    print(len(names), "fotos em", out)


if __name__ == "__main__":
    main()
