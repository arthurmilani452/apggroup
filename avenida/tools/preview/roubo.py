#!/usr/bin/env python3
"""
Fotos e filme de estudo da cena do roubo do caixa (Shared/RobActs): a loja da prévia, o boneco, o caixa, o dinheiro e a câmera de cada instante.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> [--tamanho=1280x720] [--colunas=4] [segundo ...]    a folha com esses instantes
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> --filme [--fps=24] [--partes=3] [--tarja]           o filme inteiro (.mp4), com os sons do jogo
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> --confere    só a conta: mãos e pés que não chegam, o caixa ou o ladrão fora da
                                                                               tela (celular, 16:9 e tablet), a câmera dentro de alguma coisa
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> --ajusta     procura a inclinação do corpo que faz as mãos chegarem (sugestões)
    opções: --cam=x,y,z:x,y,z[:lente]  outra câmera (no quadro do caixa), parada: para conferir a pose de outro lado
            <Loja>:<n>       no lugar do caixa, o item n da vitrine (o Slot do LootSpots ou do SmallLootSpots): a cena da raridade dele (Shared/RobItems)
            --lado=0|90|180|270   de que lado do pedestal está o ladrão (0 = o da porta da loja); --espelho = a câmera espelhada
            --jogo                a câmera do item como o jogo escolhe naquele lugar: espelhada, girada ou mais perto (o Fits do RobberyScene)

É ESTUDO: o boneco é de blocos (no jogo é o avatar de quem joga) e a luz é a da prévia. As contas são as do jogo (roubo.luau lê o RobPose e o
RobActs). A prova é no Roblox.
"""
import contextlib
import fcntl
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco é o mesmo da cena de abertura

HERE, ROOT, LUNE, mul = abertura.HERE, abertura.ROOT, abertura.LUNE, abertura.mul
FLOOR = 0.2  # o chão das lojas
BARS = 0.11  # Config.Cutscenes.BarFrac: as faixas pretas de cinema
SONS = os.path.join(ROOT, "avenida", "art", "sons")
FILES = dict(Hit_TacoMadeira="golpes/taco_madeira", Hit_PeDeCabra="golpes/pe_de_cabra", Hit_Soco="golpes/soco", Hit_Chinelo="golpes/chinelo", Hit_TacoAluminio="golpes/taco_aluminio",
             Glass_Crack="golpes/vidro_trinca", Glass_Break="golpes/vidro_estouro", Glass_Cut="golpes/vidro_corte", Glass_Pop="golpes/vidro_solta",
             Throw="golpes/arremesso", Decoder="golpes/decodificador", Pistons="golpes/pistoes", Slip="golpes/escorrega", Dizzy="golpes/tonto", Smoke="golpes/fumaca", Tracer="golpes/tiro",
             Gaveta="fx/gaveta", Notas="fx/notas", Tchaching="fx/tchaching", Heist="fx/assalto", LevelUp="fx/nivel", Legendary="fx/lendario_apareceu", Grab_Comum="fx/pegar_comum",
             Grab_Raro="fx/pegar_raro", Grab_Epico="fx/pegar_epico", Grab_Lendario="fx/pegar_lendario")


def at(x, y, z, yaw=0):
    return abertura.place(x, y, z, 0, yaw)


@contextlib.contextmanager
def turn(slots=2):
    """No máximo `slots` desenhos ao mesmo tempo na máquina: cada um abre vários navegadores."""
    files = [open(os.path.join(tempfile.gettempdir(), "roubo-%d.lock" % i), "w") for i in range(slots)]
    try:
        while True:
            for f in files:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    continue
                yield
                return
            time.sleep(1)
    finally:
        for f in files:
            f.close()


GRADE = (-0.07, 0.14, 0.14, 0.45)  # Config.RobberyFX.Scene.Grade: claro, contraste, cor e os lados da tela
SHEET = dict(Glass=(0xCDF0FF, 0.97, 0.05), Shine=(0xFFFFFF, 0.6, 0.07), Edge=(0xE8F8FF, 0.12, 0.09))
GLOW = dict(Comum=0x65E074, Raro=0x5C9AFD, Epico=0xB96EFD, Lendario=0xFFCF48)  # Config.Loot.Glow, um tico para o branco (como no RobCase)
CUTS = [0, 0, 0]  # o corte do maçarico (Act.Cut) da cena de agora


def near(data, x, z, reach):
    """Só a loja: o resto do mapa não aparece lá dentro e pesa em cada quadro."""
    def ok(px, pz, size=0):
        return abs(px - x) < reach + size and abs(pz - z) < reach + size
    out = dict(data)
    out["swaps"] = [s for s in data["swaps"] if ok(s["pos"][0], s["pos"][2])]
    out["lights"] = [v for v in data["lights"] if ok(v[0], v[2])]
    out["texts"] = [t for t in data["texts"] if ok(t["c"][0], t["c"][2])]
    out["textures"] = [t for t in data["textures"] if ok(t["c"][0], t["c"][2])]
    out["pictures"] = [t for t in data["pictures"] if ok(t["c"][0], t["c"][2])]
    for k in ("terrain", "life"):
        out[k] = None
    return out


def item_of(base, shop, slot):
    """O item `slot` da vitrine da loja: a raridade, o modelo, o lugar no mapa (que sai dele: a cena leva uma cópia) e as medidas dele."""
    text = ""
    for name in ("LootSpots", "SmallLootSpots"):
        with open(os.path.join(ROOT, "avenida", "src", "ReplicatedStorage", "Shared", name + ".luau"), encoding="utf-8") as f:
            text += f.read()
    spot = re.search(r'ShopId = "%s", Slot = %d, Rarity = "(\w+)", Item = "(\w+)", Position = \{ X = ([\d.-]+), Y = ([\d.-]+), Z = ([\d.-]+)' % (shop, slot), text)
    assert spot, "sem o item %s:%s" % (shop, slot)
    rarity, item, x, y, z = spot[1], spot[2], *(float(v) for v in spot.groups()[2:])
    here = next(s for s in base["swaps"] if s["name"] in (item, "Item" + item) and abs(s["pos"][0] - x) < 1 and abs(s["pos"][2] - z) < 1)
    base["swaps"] = [s for s in base["swaps"] if s is not here]
    with open(os.path.join(ROOT, "avenida", "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        shape = next(m for m in json.load(f) if m["name"] == here["name"])
    low = [shape["min"][0], 0.3 if here["name"] != item else 0.0, shape["min"][2]]  # (a caixa do models.json conta a peça Pivot, na origem)
    return dict(rarity=rarity, name=here["name"], pos=[x, y, z], yaw=here["yaw"], size=[b - a for a, b in zip(low, shape["max"])],
                base=[(low[0] + shape["max"][0]) / 2, low[1], (low[2] + shape["max"][2]) / 2])


def stick(place, a, b, thick, color, material="SmoothPlastic", alpha=0):
    """Um cilindro comprido de um ponto a outro (corda, linha, laser)."""
    p, q = mul(place, at(*a))[:3], mul(place, at(*b))[:3]
    d = [q[i] - p[i] for i in range(3)]
    far = math.sqrt(sum(v * v for v in d)) or 1e-3
    x = [v / far for v in d]
    up = [0, 1, 0] if abs(x[1]) < 0.95 else [1, 0, 0]
    z = [x[1] * up[2] - x[2] * up[1], x[2] * up[0] - x[0] * up[2], x[0] * up[1] - x[1] * up[0]]
    n = math.sqrt(sum(v * v for v in z))
    z = [v / n for v in z]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    c = color if isinstance(color, int) else int(color[0]) << 16 | int(color[1]) << 8 | int(color[2])
    return [2, *[(p[i] + q[i]) / 2 for i in range(3)], x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2], far, thick, thick, c, material, alpha, 0]


def shop_window(row, place, item, parts, models, eye):
    """O que só as cenas das vitrines têm: o item, a outra peça, o vidro, as cordas, os lasers e as notinhas."""
    if row.get("item"):
        k = row["itemScale"]
        models.append(dict(name=item["name"], at=mul(mul(place, row["item"]), at(*[-v * k for v in item["base"]])), scale=k, moves={}))
    if row.get("prop") and row.get("propModel"):
        models.append(dict(name=row["propModel"], at=mul(place, row["prop"]), scale=row["propScale"], moves={}))
    for cf, size in row["glass"]:
        parts.append([3, *mul(place, cf), 0.05, size, size * 0.8, 0xCDF0FF, "SmoothPlastic", 0.12, 0])
    for cf, size in row["glints"]:  # a luz que pisca num caco
        for i in range(2):
            parts.append([1, *mul(mul(place, cf), at(0, 0, 0, 0) if i == 0 else [0, 0, 0, 0, -1, 0, 1, 0, 0, 0, 0, 1]), size * (1.3 - 0.4 * i), 0.07 * size + 0.015, 0.03, 0xFFFFFF, "Neon", 0, 0])
    for kind, cf, w, h in row["sheets"]:  # as cores e as transparências do StarterPlayerScripts/RobCase
        color, alpha, thick = SHEET[kind]
        parts.append([1, *mul(place, cf), w, h, thick, color, "SmoothPlastic", alpha, 0])
    for a, b, thick, cf, size in row["cracks"]:
        parts.append(stick(place, a, b, thick, 0xF0FBFF, "SmoothPlastic"))
        parts.append([1, *mul(place, cf), *size, 0x3E6892, "SmoothPlastic", 0.35, 0])
    for cf, size, bright, body in row["shards"]:
        color = sum(round(a + (255 - a) * bright) << s for a, s in ((120, 16), (205, 8), (246, 0)))
        cf = mul(place, cf)
        gap = math.dist(cf[:3], eye)  # o que passa rente à câmera fica transparente
        parts.append([3, *cf, *size, color, "SmoothPlastic", 1 - (0.3 + 0.55 * bright) * body * row["solid"] * max(0, min(1, (gap - 0.6) / 1.2)), 0])
    for cf, size, hit in row["stars"]:
        parts.append([3, *mul(place, cf), *size, 0xFFF4C4 if hit else 0xE0F8FF, "Neon", 0, 0])
    for cf, size in row["rays"]:
        parts.append([3, *mul(place, cf), *size, GLOW[item["rarity"]], "Neon", 0.45, 0])
    for a, b, thick, color in row["lines"]:
        parts.append(stick(place, a, b, thick, color))
    for a, b, thick in row["beams"]:
        parts.append(stick(place, a, b, thick, 0xFF3040, "Neon"))
    if row.get("glassDisc"):
        d = row["glassDisc"]
        parts.append([2, *mul(place, d[:12]), 0.08, 2 * d[12], 2 * d[12], 0xCDF0FF, "SmoothPlastic", 0.68, 0])
    for cf, u, double in row["tunes"]:
        k = 1.6 * min(1, u * 8) * (1 - max(0, min(1, u * 2 - 1)))
        w = mul(place, cf)
        for i in range(2 if double else 1):
            parts.append([1, *mul(w, at(i * 0.42 * k, 0, 0)), 0.3 * k, 0.22 * k, 0.12 * k, 0xFFD63C, "SmoothPlastic", 0, 0])
            parts.append([1, *mul(w, at((0.13 + i * 0.42) * k, 0.3 * k, 0)), 0.07 * k, 0.62 * k, 0.07 * k, 0xFFD63C, "SmoothPlastic", 0, 0])
        if double:
            parts.append([1, *mul(w, at(0.34 * k, 0.58 * k, 0)), 0.49 * k, 0.12 * k, 0.07 * k, 0xFFD63C, "SmoothPlastic", 0, 0])


def ball(x, y, z, size, color, material="SmoothPlastic", alpha=0):
    return [0, x, y, z, 1, 0, 0, 0, 1, 0, 0, 0, 1, size, size, size, int(color, 16), material, alpha, 0]


def puffs_of(row, place):
    """Os efeitos de uma vez: no jogo são partículas; aqui, discos na mesma hora e lugar."""
    out = []

    def add(p, size, color, alpha, glow=False):
        q = mul(place, at(*p))
        if alpha > 0.02 and size > 0.02:
            out.append(dict(at=q[:3], size=size, color=color, alpha=min(1, alpha), glow=glow))
    for n, b in enumerate(row["beats"]):
        age, power, spot = b["age"], b["power"], b.get("at") or [0, 0, 0]
        if b["kind"] in ("Hit", "Burst"):
            k = 1 - math.exp(-7 * age)
            for i in range(0 if row.get("icy") else 9 if b["kind"] == "Hit" else 16):
                a = i * 2.4 + n
                r = k * (1.1 + 0.5 * (i % 3)) * (0.8 + 0.5 * power)
                add((spot[0] + 0.3 + abs(math.cos(a)) * r * 0.7, spot[1] + math.sin(a) * r * 0.8 + age * 0.8, spot[2] - 0.3 - abs(math.sin(a * 1.7)) * r * 0.8),
                    (0.5 + 1.3 * k) * (0.6 + 0.4 * power), "FFF6E4", 0.75 * (1 - age / 0.6) ** 1.4)
            if age < 0.12:
                add((spot[0], spot[1], spot[2] - 0.4), 3.6 * power * (1 - age / 0.16), "DDF4FF" if row.get("icy") else "FFE9A8", 0.9, True)
            if b["kind"] == "Burst" and b.get("out"):
                add([b["mouth"][i] + 2 * b["out"][i] for i in range(3)], 5 * (1 - age / 0.7), "CFEFFF" if row.get("icy") else "FFD24A", 0.26 * (1 - age / 0.6), True)
        elif b["kind"] == "Step" and age < 0.4:
            foot = row["mark"]
            for i in range(6):
                a = i * 1.05
                add((foot[0] + math.cos(a) * (0.6 + 2.2 * age), foot[1] + 0.2, foot[2] + math.sin(a) * (0.6 + 2.2 * age)), 0.5 + age, "F4EAD8", 0.6 * power * (1 - age / 0.4))
        elif b["kind"] == "Shock" and age < 0.45:  # o choque: o clarão azul e as faíscas (Config.RobberyFX.Scene.Zap)
            add((spot[0], spot[1], spot[2] - 0.3), 3.4 * (1 - age / 0.5), "BFE6FF", 0.55 * (1 - age / 0.45), True)
            for i in range(26):
                a, r = i * 2.4, (1 - math.exp(-5 * age)) * (1.1 + 0.6 * (i % 4))
                add((spot[0] + math.cos(a) * r, spot[1] + math.sin(a) * r, spot[2] - 0.4 - 0.3 * (i % 3)), 0.42 * (1 - age / 0.5), "78C8FF", 0.95, True)
        elif b["kind"] == "Open" and age < 0.9:  # a fumaça pelos quatro cantos do pedestal (Scene.Steam)
            for x in (-1, 1):
                for z in (-1, 1):
                    for i in range(7):
                        r = (1 - math.exp(-3 * age)) * (1.1 + 0.55 * i)
                        add((x * (2.2 + 0.7 * r) + 0.25 * math.sin(i * 2.1), 0.15 + 0.25 * r + 2 * age * age + 0.2 * math.cos(i * 1.7), z * (2.2 + 0.7 * r)), 0.7 + 1.9 * age + 0.12 * i, "F4F6FC", 0.42 * (1 - age / 0.9))
        elif b["kind"] == "Drop" and age < 0.3:
            g = row["bagAt"]
            add((g[0], g[1] + 1.9 * row["bag"], g[2]), 2.4 * (1 - age / 0.3), "BFFFB0", 0.5, True)
        elif b["kind"] == "Spark" and age < 0.12:
            add(spot, 1.6 * power * (1 - age / 0.12), "FFE2A0", 0.9, True)
        elif b["kind"] == "Click" and age < 0.4:
            add(spot, 1.8 * (1 - age / 0.4), "8CFFB4", 0.8 * (1 - age / 0.4), True)
    for p, size in row["sparks"]:
        add(p, size * 2.2, "FFB24A", 0.8, True)
        add(p, size, "FFF3C4", 1)
    for p, _, age in row["keys"]:
        add(p, 0.5, "5BFF9A", 1 - age / 0.6, True)
    if row.get("torch") and row["cut"]:
        c = row["cut"][-1]
        add(c[:3], 1.5, "7FC8FF", 0.8, True)
        add(c[:3], 0.7, "FFFFFF", 0.9, True)
    return out


def frame_of(row, place, sizes, scale, extra, item=None):
    """Um quadro do filme, no mundo. place = o quadro do caixa no mundo."""
    world = {k: mul(place, v) for k, v in row["parts"].items()}
    row["mark"] = [row["parts"]["LowerTorso"][0], min(row["parts"]["LeftFoot"][1], row["parts"]["RightFoot"][1]) - 0.15, row["parts"]["LowerTorso"][2]]
    parts, _ = abertura.body(dict(who="Robber", bare=False), at(0, 0, 0), world, sizes)
    if row.get("hair"):  # o susto do choque: a touca pula da cabeça (no jogo, o chapéu e o cabelo da pessoa)
        up = [0.55 * row["hair"] * world["Head"][i] for i in (4, 7, 10)]
        for p in parts:
            if p[16] == 0x2B2F4A:
                p[1:4] = [p[1 + i] + up[i] for i in range(3)]
    register = mul(place, row["register"])
    models = [] if item else [dict(name="Caixa", at=mul(register, at(0, 1.1 * scale, 0.045 * scale)), scale=scale, moves={"Gaveta": [0, 0, -row["drawer"] / scale]})]
    if item:
        shop_window(row, place, item, parts, models, mul(place, row["cam"])[:3])
    if row["bag"] > 0.05:
        k = row["bag"]
        models.append(dict(name="Malote", at=mul(mul(place, row["bagAt"]), at(0, 0.925 * k, 0)), scale=k, moves={}))
    if row["phase"] == "Leave" and item and not row.get("item"):  # e, no jogo, o item roubado vai nas costas, pequeno (Config.Carry.ItemBackSize)
        k = 1.7 / max(item["size"])
        mid = [item["base"][0] * k, (item["base"][1] + item["size"][1] / 2) * k, item["base"][2] * k]
        models.append(dict(name=item["name"], at=mul(world["UpperTorso"], at(-mid[0], -mid[1], 1.0 - mid[2])), scale=k, moves={}))
    elif row["phase"] == "Leave" and not item:  # no jogo o saco nas costas é o malote de verdade, que o servidor põe
        models.append(dict(name="Malote", at=mul(world["UpperTorso"], at(0, -0.1, 1.2)), scale=1, moves={}))
    if row.get("tool") and row.get("model"):
        models.append(dict(name=row["model"], at=mul(place, row["tool"]), scale=1, moves={}))
    z = row.get("noteSize", 1)  # Money.Scale: a nota menor, nas lojinhas
    for cf in row["bills"]:
        w = mul(place, cf)
        parts.append([1, *w, 1.15 * z, 0.05, 0.58 * z, 0x46C96B, "SmoothPlastic", 0, 1])
        parts.append([1, *w, 0.46 * z, 0.07, 0.32 * z, 0xD8F7C8, "SmoothPlastic", 0, 0])
    for cf in row["wads"]:
        for k in range(4):
            w = mul(mul(place, cf), mul(at(0.12 * (k % 2) - 0.06, -0.25 - 0.13 * k, -0.35, 14 * k - 20), at(0, 0, 0)))
            parts.append([1, *w, 1.15 * z, 0.1, 0.62 * z, 0x46C96B if k % 2 == 0 else 0x5AD67D, "SmoothPlastic", 0, 1])
    for cf in row["coins"]:
        w = mul(place, cf)
        parts.append([2, *w, 0.08, 0.42 * z, 0.42 * z, 0xFFC83D, "Metal", 0, 1])
    for p, size in row["drops"]:  # o suor
        parts.append(ball(*mul(place, at(*p))[:3], size, "96DEFF"))
    for cf, k in row["bangs"]:  # o "!" do susto
        w = mul(place, cf)
        parts.append(ball(*mul(w, at(0, 0.14 * k, 0))[:3], 0.27 * k, "FFCE28", "Neon"))
        parts.append([1, *mul(w, at(0, 0.72 * k, 0)), 0.24 * k, 0.66 * k, 0.24 * k, 0xFFCE28, "Neon", 0, 0])
    for cf, c in row["bits"]:
        parts.append([1, *mul(place, cf), 0.3, 0.04, 0.2, int(c[0]) << 16 | int(c[1]) << 8 | int(c[2]), "SmoothPlastic", 0, 0])
    for cf in row["cut"]:
        c = row.get("cutColor") or [255, 196, 107]
        parts.append([0, *mul(place, cf), 0.17, 0.17, 0.17, int(c[0]) << 16 | int(c[1]) << 8 | int(c[2]), "Neon", 0, 0])
    score = row.get("score") or []  # o risco do corte no vidro
    for p, q in zip(score, score[1:]):
        if p != q:
            parts.append(stick(place, p, q, 0.1, row.get("cutColor") or [255, 196, 107], "Neon"))
    if row.get("disc"):
        d, r = row["disc"], row["disc"][12]
        parts.append([2, *mul(place, d[:12]), 0.16, 2 * r, 2 * r, 0xE0A81C, "SmoothPlastic", 0, 1])
        for i, s in enumerate(row["cut"][:-1]):
            if i % 28 == 0:  # o buraco: um disco escuro na parede
                parts.append([2, *mul(mul(place, row["register"]), at(s[0] * 0 + CUTS[0] + 0.01, CUTS[1], CUTS[2])), 0.06, 2 * r, 2 * r, 0x1A1418, "SmoothPlastic", 0, 0])
    c = mul(place, row["cam"])
    look = [c[0] - c[5] * 10, c[1] - c[8] * 10, c[2] - c[11] * 10]
    roll = math.degrees(math.asin(max(-1, min(1, c[6]))))  # o tombo: o quanto o lado da câmera sai da horizontal
    cam = [*c[:3], *look, row["fov"], roll]
    if extra:
        p, q = mul(place, at(*extra[0])), mul(place, at(*extra[1]))
        cam = [*p[:3], *q[:3], extra[2], 0]
    lights = []
    if item:  # as luzes de cinema (Act.Lights) e o clarão do estouro (Config.RobberyFX.Scene.Flash)
        for v in row["lamps"]:
            lights.append([*mul(place, at(*v[:3]))[:3], int(v[5]) << 16 | int(v[6]) << 8 | int(v[7]), v[3], v[4]])
        flash = [0, 0, 0, 0xFFDE82, 18, 0]
        for b in row["beats"]:
            if b["kind"] == "Burst" and b["age"] < 0.35 and b.get("mouth") and not row.get("icy"):
                flash[:3] = mul(place, at(*[b["mouth"][i] + 1.5 * b["out"][i] for i in range(3)]))[:3]
                flash[5] = 5 * b["power"] * (1 - b["age"] / 0.35) ** 2
            if b["kind"] == "Shock" and b["age"] < 0.35:
                flash = [*mul(place, at(b["at"][0], b["at"][1] + 0.5, b["at"][2] - 1.4))[:3], 0x78C8FF, 18, 7 * b["power"] * (1 - b["age"] / 0.35) ** 2]
        lights.append(flash)
    return dict(cam=cam, parts=parts, models=models, puffs=puffs_of(row, place), lights=lights)


def soundtrack(beats, total, target):
    """Os sons do jogo na hora de cada batida (sem a música da loja)."""
    calls, chains = [], []
    for b in beats:
        for name, volume, speed in b["sounds"]:
            if name in FILES and b["t"] < total:
                k = len(chains)
                calls += ["-i", os.path.join(SONS, FILES[name] + ".ogg")]
                ms = int(b["t"] * 1000)
                chains.append("[%d:a]aresample=44100,asetrate=%d,aresample=44100,volume=%.2f,adelay=%d|%d[s%d]" % (k, 44100 * speed, volume, ms, ms, k))
    mix = ";".join(chains) + ";" + "".join("[s%d]" % i for i in range(len(chains))) + "amix=inputs=%d:normalize=0,alimiter=limit=0.9,apad,atrim=0:%.3f[out]" % (len(chains), total)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *calls, "-filter_complex", mix, "-map", "[out]", "-ac", "2", target], check=True)


def bars(path, k, grade=None):
    """As faixas pretas do cinema (k de 0 a 1: entrando); grade = a cor de cinema das vitrines (Config.RobberyFX.Scene.Grade, ou a da cena)."""
    from PIL import Image, ImageDraw, ImageEnhance
    im = Image.open(path).convert("RGB")
    if grade and k > 0:
        bright, contrast, color, side = (v * k for v in grade)
        im = ImageEnhance.Color(im).enhance(1 + color)
        im = im.point([max(0, min(255, round(((v / 255 - 0.5) * (1 + contrast) + 0.5 + bright) * 255))) for v in range(256)] * 3)
        w = round(im.width * 0.3)
        fade = Image.new("L", (im.width, 1))
        fade.putdata([round(255 * side * max(0, 1 - min(x, im.width - 1 - x) / w)) for x in range(im.width)])
        im.paste(Image.new("RGB", im.size), mask=fade.resize(im.size))
    d, h = ImageDraw.Draw(im), round(im.height * BARS * k)
    if h > 0:
        d.rectangle([0, 0, im.width, h - 1], fill="black")
        d.rectangle([0, im.height - h, im.width, im.height], fill="black")
    im.save(path)


def solids(data, hide, here):
    """As caixas do mapa que tapam a câmera: as peças e a caixa de cada modelo (menos os ocos: a loja em volta do caixa)."""
    with open(os.path.join(ROOT, "avenida", "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        shapes = {m["name"]: m for m in json.load(f)}
    out = []
    for i, p in enumerate(data["parts"]):
        if i not in hide and p[18] < 0.9:
            out.append((p[1:13], [v / 2 for v in p[13:16]], "peça %s" % p[17]))
    for s in data["swaps"]:
        m = shapes.get(s["name"])
        if m:
            k = s["scale"] if isinstance(s["scale"], (int, float)) else max(s["scale"])
            mid = [(a + b) / 2 * k for a, b in zip(m["min"], m["max"])]
            box = (mul(at(*s["pos"], s["yaw"]), at(*mid)), [(b - a) / 2 * k for a, b in zip(m["min"], m["max"])], s["name"])
            if not inside(box[0], box[1], here, 1):
                out.append(box)
    return out


def local(box, p):
    d = [p[i] - box[i] for i in range(3)]
    return [sum(box[3 + r * 3 + c] * d[r] for r in range(3)) for c in range(3)]


def inside(box, half, p, pad):
    q = local(box, p)
    return all(abs(q[i]) < half[i] + pad for i in range(3))


def crosses(box, half, a, b):
    p, q = local(box, a), local(box, b)
    lo, hi = 0.0, 1.0
    for i in range(3):
        d = q[i] - p[i]
        if abs(d) < 1e-9:
            if abs(p[i]) > half[i]:
                return False
            continue
        u, v = sorted(((-half[i] - p[i]) / d, (half[i] - p[i]) / d))
        lo, hi = max(lo, u), min(hi, v)
        if lo > hi:
            return False
    return True


def space(boxes, look, eye):
    """Do ponto olhado até a câmera, quanto do caminho está livre, de 0 a 1 (a bola de Config.RobberyFX.Scene.Lens studs do jogo)."""
    free = 1
    for box, half, _ in boxes:
        fat = [h + 0.35 for h in half]
        if inside(box, fat, look, 0) or not crosses(box, fat, look, eye):
            continue
        p, q = local(box, look), local(box, eye)
        free = min(free, max((abs(p[i]) - fat[i]) / abs(q[i] - p[i]) for i in range(3) if abs(p[i]) > fat[i]))
    return free


def fits(shots, boxes, place):
    """O RobberyScene.Fits do jogo: (espelhada?, o giro de cada câmera, quanto da distância sobra na pior)."""
    sides = []
    for k in (1, -1):
        turns, score, worst = [], 1, 1
        for shot in shots:
            best = (-9, 0, 0)
            for turn in (0, 15, -15, 30, -30, 45, -45, 60, -60, 80, -80, 100, -100):
                if abs(turn) > shot.get("Turn", 100):
                    continue
                left = 1
                for v in (shot["A"], shot.get("B", shot["A"])):
                    look, eye = [v["Look"][0] * k, *v["Look"][1:]], [v["Pos"][0] * k, *v["Pos"][1:]]
                    eye = mul(mul(at(*look), at(0, 0, 0, turn)), at(*[eye[i] - look[i] for i in range(3)]))
                    left = min(left, space(boxes, mul(place, at(*look))[:3], mul(place, eye)[:3]))
                best = max(best, (left - abs(turn) * 0.003, turn, left))
                if left > 0.95:
                    break
            other = shot.get("Else")
            if other and (best[2] < 0.95 or abs(best[1]) > 45):
                left = 1
                for v in (other["A"], other.get("B", other["A"])):
                    look, eye = [v["Look"][0] * k, *v["Look"][1:]], [v["Pos"][0] * k, *v["Pos"][1:]]
                    left = min(left, space(boxes, mul(place, at(*look))[:3], mul(place, at(*eye))[:3]))
                best = max(best, (left - 0.1, 360, left))
            turns.append(best[1])
            score, worst = min(score, best[0]), min(worst, best[2])
        sides.append((score, k < 0, turns, worst))
    return sides[1][1:] if sides[1][0] > sides[0][0] + 0.05 else sides[0][1:]


def conferir(data, base, hide, place):
    """O que a cena tem de cumprir; devolve a lista do que está errado (vazia = tudo certo)."""
    bad, rep = [], data["report"]
    for m in rep["miss"]:
        bad.append("%s T=%.2f: %s não chega (faltam %.2f)" % (m["phase"], m["at"], m["limb"], m["far"]))
    for name, gap in rep["seam"].items():
        if gap > 0.25:
            bad.append("Enter acaba longe do fim da Work: %s %.2f" % (name, gap))
    boxes = solids(base, hide, [place[0], place[1] + 1, place[2]])
    near_boxes = [b for b in boxes if sum((b[0][i] - place[i]) ** 2 for i in (0, 2)) < (45 + max(b[1])) ** 2]
    seen = set()
    for v in rep["view"]:
        eye = mul(place, at(*v["cam"]))[:3]
        for b in near_boxes:
            if inside(b[0], b[1], eye, 0.35) and (v["phase"], b[2]) not in seen:
                seen.add((v["phase"], b[2]))
                bad.append("câmera dentro de %s: %s aos %.2f s (%.1f, %.1f, %.1f)" % (b[2], v["phase"], v["at"], *v["cam"]))
        for view in v["view"]:
            x, y, z = view["box"]
            if v["phase"] in ("Enter", "Work", "WorkB", "Last") and (z > -0.5 or abs(x) > 0.9 or abs(y) > 0.75) and (v["phase"], view["ratio"], "caixa") not in seen:
                seen.add((v["phase"], view["ratio"], "caixa"))
                bad.append("o caixa sai da tela %.2f: %s aos %.2f s (x %.2f, y %.2f)" % (view["ratio"], v["phase"], v["at"], x, y))
            x, y, z = view["chest"]
            if (z > -0.5 or abs(x) > 0.95 or abs(y) > 0.78) and (v["phase"], view["ratio"], "peito") not in seen:
                seen.add((v["phase"], view["ratio"], "peito"))
                bad.append("o ladrão sai da tela %.2f: %s aos %.2f s (x %.2f, y %.2f)" % (view["ratio"], v["phase"], v["at"], x, y))
    hidden = {}
    for v in rep["view"]:
        eye, chest = mul(place, at(*v["cam"]))[:3], mul(place, at(*v["chest"]))[:3]
        hit = [b[2] for b in near_boxes if crosses(b[0], b[1], eye, chest)]
        n, k, names = hidden.get(v["phase"], (0, 0, set()))
        hidden[v["phase"]] = (n + 1, k + bool(hit), names | set(hit))
    for phase, (n, k, names) in hidden.items():
        if k > n * 0.3:
            bad.append("alguma coisa pode tapar o ladrão na %s (%d de %d): %s" % (phase, k, n, ", ".join(sorted(names))))
    return bad


def main(args):
    """--tarja: as faixas pretas de cinema do jogo por cima da foto ou do filme."""
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, shop, times = args[0], os.path.abspath(args[1]), args[2], [float(t) for t in args[3:]]
    size = opts.get("tamanho", "1280x720")
    w, h = map(int, size.split("x"))
    os.makedirs(out, exist_ok=True)
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    shop, _, slot = shop.partition(":")
    item = item_of(base, shop, int(slot)) if slot else None
    info = base["robbery"]["shops"][shop]
    pos, reg = info["register"]["pos"], info["register"]["size"]
    hide = set() if item else set(info["hide"])
    full = dict(base)
    base["parts"] = [p for i, p in enumerate(base["parts"]) if i not in hide]
    base["robbery"] = None
    reach = 62 if reg[0] > 4 else 34
    base["parts"] = [p for p in base["parts"] if abs(p[1] - pos[0]) < reach + min(60, max(p[13:16]) / 2) and abs(p[3] - pos[2]) < reach + min(60, max(p[13:16]) / 2)]
    base = near(base, pos[0], pos[2], reach)
    yaw = 0 if pos[2] > 0 else 180
    place = at(pos[0], pos[1] - reg[1] / 2, pos[2], yaw)
    if item:  # o quadro: o meio do tampo do pedestal, a frente para o lado do ladrão
        pos = item["pos"]
        for p in base["parts"]:  # os lasers do chão da Joalheria, apagados (no jogo eles piscam; Config.Lasers.OffTransparency)
            if p[17] == "Neon" and p[16] == 0xFF283C and p[13] > 40:
                p[17], p[18] = "SmoothPlastic", 0.85
        for s in base["swaps"]:  # o vidro da loja (uma malha para todas as vitrines) some: a cena desenha o dela (Config.RobberyFX.Scene.Glass)
            if s["name"] == "Interior" + shop:
                s["alphas"] = {"Vidro_FFECAA": 0.55, "Vidro_B0E2F8": 1}
        place = at(*pos, item["yaw"] + float(opts.get("lado", 0)))
    scale = max(reg[0], reg[2]) / 4
    home = [float(v) for v in opts["casa"].split(",")] if "casa" in opts else [0.7, FLOOR - place[1], -4.3, 172] if item else [4.5 * scale / 2, FLOOR - place[1], -3.2 * scale - 0.6, 150]
    film = "filme" in opts
    CUTS[:] = [0, 0, 0]
    fps = float(opts.get("fps", 24))
    with tempfile.TemporaryDirectory() as tmp:
        ask = dict(shop=shop, hold=float(opts["hold"]) if "hold" in opts else None, aspect=w / h, home=home, times=times or [0], high=reg[1], check="confere" in opts, tune="ajusta" in opts, flip="espelho" in opts)
        if item:
            ask["item"] = dict(rarity=item["rarity"], size=item["size"])
            full["swaps"] = [s for s in full["swaps"] if s in base["swaps"] or abs(s["pos"][0] - pos[0]) > 1 or abs(s["pos"][2] - pos[2]) > 1]
        data = abertura.lune("roubo", ask, tmp)
        total = data["hold"] + data["length"]
        if data.get("cut"):
            CUTS[:] = data["cut"][:3]
        if data.get("light"):  # Act.Light = { x, y, z, alcance, brilho, r, g, b }: a luz de cinema de uma loja escura, no quadro do caixa
            v = data["light"]
            base["lights"].append([*mul(place, at(*v[:3]))[:3], int(v[5]) << 16 | int(v[6]) << 8 | int(v[7]), v[3], v[4]])
        if "ajusta" in opts:
            return None
        walls = []
        if "jogo" in opts:
            walls = [b for b in solids(full, hide, [place[0], place[1] + 1, place[2]]) if not any(inside(b[0], b[1], [place[0], place[1] + y, place[2]], 0.85) for y in (-1, 1.5))]
            ask["flip"], ask["turns"], worst = fits(data["shots"], walls, place)
            print("%s%s lado %s: %s, giros %s, sobra %.2f%s" % (shop, slot, opts.get("lado", 0), "espelhada" if ask["flip"] else "normal", ask["turns"], worst, "" if worst >= 0.55 else ": A CÂMERA NÃO ENTRA"))
            data = abertura.lune("roubo", ask, tmp)
        if "confere" in opts:
            bad = conferir(data, full, hide, place)
            print("%s: segurar %.1f s, a cena toda %.2f s; batidas: %s" % (shop, data["hold"], total, " ".join("%s %.2f" % (b["kind"], b["t"]) for b in data["beats"])))
            print("\n".join("  ! " + b for b in bad) or "  tudo certo")
            return bad
        if film:
            first, last = (float(v) for v in opts.get("trecho", "0:%g" % total).split(":"))
            ask["times"] = [first + i / fps for i in range(int((last - first) * fps) + 1)]
            data = abertura.lune("roubo", ask, tmp)
        elif not times:
            ask["times"] = [total * (i + 0.5) / 12 for i in range(12)]
            data = abertura.lune("roubo", ask, tmp)
        extra = None
        if "cam" in opts:
            c = opts["cam"].split(":")
            extra = ([float(v) for v in c[0].split(",")], [float(v) for v in c[1].split(",")], float(c[2]) if len(c) > 2 else 60)
        for r in data["rows"] if walls else []:  # com alguma coisa no meio, ela chega mais perto
            c, d = r["cam"], r["far"]
            back = d * (1 - space(walls, mul(place, at(*[c[i] - c[5 + 3 * i] * d for i in range(3)]))[:3], mul(place, c)[:3]))
            r["cam"] = [c[i] - c[5 + 3 * i] * back for i in range(3)] + c[3:]
        frames = [frame_of(r, place, sizes, scale, extra, item) for r in data["rows"]]
        zone = min(range(1, 6), key=lambda n: abs((n - 1) * 200 + 160 - pos[0]))
        cena, filme = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json")
        front = -1 if pos[2] > 0 else 1
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(base, f)
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=[pos[0] + 8, place[1] + 4, pos[2] + front * 30], target=[pos[0], place[1] + 2, pos[2]], zone=zone), frames=frames), f)
        shots = os.path.join(tmp, "q")
        parts = min(int(opts.get("partes", 3)), len(frames))
        with turn():
            runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, "--portas", shop + "=fechada", "--filme=%s:%d/%d" % (filme, i, parts)],
                                     cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(parts)]
            for r in runs:
                text = r.communicate()[0]
                if r.returncode or "erro" in text.lower():
                    print(text[-600:])
        names = sorted(os.listdir(shots))
        assert len(names) == len(frames), (len(names), len(frames))
        if "tarja" in opts:
            tone = [data["grade"][v] for v in ("Brightness", "Contrast", "Saturation", "Side")] if data.get("grade") else GRADE
            for n, r in zip(names, data["rows"]):
                bars(os.path.join(shots, n), max(0, min(1, r["t"] / 0.35, (total - r["t"]) / 0.35)) if film else 1, tone if item else None)
        if film:
            target, wav = os.path.join(out, shop + slot + ".mp4"), os.path.join(tmp, "som.wav")
            soundtrack(data["beats"], len(names) / fps, wav)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(shots, "q%04d.png"), "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)
            print(target, len(frames), "quadros")
            return
        from PIL import Image, ImageDraw
        cols = int(opts.get("colunas", 4))
        rows = (len(names) + cols - 1) // cols
        big = Image.new("RGB", (cols * w, rows * h))
        for i, (n, r) in enumerate(zip(names, data["rows"])):
            im = Image.open(os.path.join(shots, n)).convert("RGB")
            if "limpo" not in opts:
                ImageDraw.Draw(im).text((8, 6), "%.2f %s %.2f" % (r["t"], r["phase"], r["at"]), fill="white", stroke_width=2, stroke_fill="black", font_size=max(12, h // 24))
            else:
                im.save(os.path.join(out, "%s_%02d.png" % (shop + slot, i)))
            big.paste(im, ((i % cols) * w, (i // cols) * h))
        big.thumbnail((2000, 2000))
        big.save(os.path.join(out, shop + slot + ".jpg"), quality=88)
        print(os.path.join(out, shop + slot + ".jpg"))


if __name__ == "__main__":
    main(sys.argv[1:])
