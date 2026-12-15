"""
Peças e cores do gerador do Avenida do Assalto.
  part(...)  peça pelo CFrame          box(...)  peça pelo centro, tamanho e giro em Y
  vary(...)  cor com ±6% de brilho      BOXES     toda peça criada (para o teste de cintilação)
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "tools"))

from rbxlx import CF, Color8, Inst, Token, V3  # noqa: E402

SEED = 20261215
RNG = random.Random(SEED)

# Números do mapa. Têm de bater com Config.Map / Config.Shops / Config.Zones (o pytest confere).
MAP = dict(
    PlazaRadius=45, PlotRadius=160, PlotWidth=60, PlotDepth=70, PlotAngles=[90, 120, 150, 180, 210, 240, 270],
    AvenueStartX=45, AvenueLength=1600, AvenueWidth=36, ZoneLength=200, ZoneWidth=240, ZoneCount=8,
)
# estabelecimentos construídos no teste: id -> (zona, distância a partir da praça)
SHOPS = dict(Pastelaria=(1, 150), Quiosque=(2, 350), Posto=(3, 550), Eletronicos=(4, 750), Joalheria=(5, 950))
# paletas por zona (Config.Zones[i].Colors)
ZONE_COLORS = {
    1: [(96, 170, 80), (245, 232, 200), (200, 60, 50)],
    2: [(240, 220, 160), (46, 214, 200), (255, 255, 255)],
    3: [(235, 150, 70), (190, 100, 70), (90, 150, 80)],
    4: [(22, 22, 32), (163, 91, 255), (46, 230, 214), (255, 111, 181)],
    5: [(40, 90, 50), (255, 255, 255), (255, 200, 61)],
    6: [(120, 130, 150), (60, 70, 90)],
    7: [(240, 245, 255), (140, 170, 210)],
    8: [(50, 30, 30), (255, 90, 30)],
}

# Materiais (Enum.Material.*.Value)
M = {
    "Plastic": 256, "SmoothPlastic": 272, "Neon": 288, "Wood": 512, "WoodPlanks": 528, "Marble": 784,
    "Slate": 800, "Concrete": 816, "Granite": 832, "Brick": 848, "Pebble": 864, "Cobblestone": 880,
    "Rock": 896, "Sandstone": 912, "CorrodedMetal": 1040, "DiamondPlate": 1056, "Metal": 1088,
    "Grass": 1280, "LeafyGrass": 1284, "Sand": 1296, "Fabric": 1312, "Ground": 1360,
    "Asphalt": 1376, "Glass": 1568,
}
CYL, BALL = 2, 0  # Enum.PartType

GAP = 0.05  # afastamento (studs) entre peças que quase se tocam, para não cintilar (z-fighting)

# (nome, centro, tamanho, giro Y em graus, ignorar) de toda peça criada; o teste de cintilação lê isto.
# "ignorar" = invisível, cilindro/bola ou girada fora do eixo (não dá para conferir face a face).
BOXES = []


def reset():
    """Zera o registro e a semente (cada build começa igual)."""
    BOXES.clear()
    RNG.seed(SEED)


def vary(color, rng):
    """Cor com ±6% de variação no brilho (tira o ar de plástico igual)."""
    k = 1 + rng.uniform(-0.06, 0.06)
    return tuple(max(0, min(255, round(c * k))) for c in color)


def part(name, size, cframe, color, material="SmoothPlastic", cls="Part", shape=None, collide=True, transparency=0.0, **kw):
    props = dict(
        Anchored=True,
        Size=V3(*size),
        CFrame=cframe,
        Color=Color8(*color),
        Material=Token(M[material]),
        TopSurface=Token(0),
        BottomSurface=Token(0),
    )
    if shape is not None:
        props["Shape"] = Token(shape)
    if not collide:
        props["CanCollide"] = False
    if transparency:
        props["Transparency"] = float(transparency)
    props.update(kw)
    x, y, z = cframe.p
    BOXES.append((name, (x, y, z), tuple(size), 0.0, True))
    return Inst(cls, name, **props)


def box(name, cx, cy, cz, sx, sy, sz, color, material="SmoothPlastic", ry=0.0, **kw):
    """Peça com centro (cx, cy, cz), tamanho (sx, sy, sz) e giro ry (graus) em volta do eixo Y."""
    p = part(name, (sx, sy, sz), CF.angles(cx, cy, cz, 0, math.radians(ry), 0), color, material, **kw)
    BOXES[-1] = (name, (cx, cy, cz), (sx, sy, sz), ry, kw.get("transparency", 0) >= 1 or kw.get("shape") is not None)
    return p


def vbox(parent, name, cx, cy, cz, sx, sy, sz, color, material="SmoothPlastic", ry=0.0, **kw):
    """box com cor variada em ±6% (semente fixa) já dentro de `parent`."""
    p = box(name, cx, cy, cz, sx, sy, sz, vary(color, RNG), material, ry, **kw)
    parent.add(p)
    return p


def pbox(parent, name, cx, cy, cz, sx, sy, sz, color, material="SmoothPlastic", ry=0.0, **kw):
    """box com a cor exata (neon, letreiros) já dentro de `parent`."""
    p = box(name, cx, cy, cz, sx, sy, sz, color, material, ry, **kw)
    parent.add(p)
    return p


def ghost(parent, name, cx, cy, cz, sx, sy, sz, **kw):
    """Peça invisível, sem colisão, sem toque e fora das consultas (zonas, limites, pontos)."""
    p = box(name, cx, cy, cz, sx, sy, sz, (255, 255, 255), transparency=1, collide=False, CanTouch=False, CanQuery=False, **kw)
    parent.add(p)
    return p


def cyl(parent, name, cx, cy, cz, height, diameter, color, material="SmoothPlastic", vary_color=True, **kw):
    """Cilindro em pé."""
    c = vary(color, RNG) if vary_color else color
    p = part(name, (height, diameter, diameter), CF.angles(cx, cy, cz, 0, 0, math.radians(90)), c, material, shape=CYL, **kw)
    parent.add(p)
    return p


def ball(parent, name, cx, cy, cz, diameter, color, material="SmoothPlastic", **kw):
    p = part(name, (diameter, diameter, diameter), CF(cx, cy, cz), vary(color, RNG), material, shape=BALL, **kw)
    parent.add(p)
    return p


def _faces(entry):
    name, (cx, cy, cz), (sx, sy, sz), ry, skip = entry
    if skip:
        return []
    r = ry % 180.0
    if abs(r - 90.0) < 1e-4:
        sx, sz = sz, sx
    elif not (r < 1e-4 or abs(r - 180.0) < 1e-4):
        return []
    lo = (cx - sx / 2, cy - sy / 2, cz - sz / 2)
    hi = (cx + sx / 2, cy + sy / 2, cz + sz / 2)
    faces = []
    for axis in range(3):
        a, b = [i for i in range(3) if i != axis]
        span = ((lo[a], hi[a]), (lo[b], hi[b]))
        faces.append((axis, -1, lo[axis], span, name))
        faces.append((axis, +1, hi[axis], span, name))
    return faces


def check_overlaps(boxes):
    """Acusa pares de peças com faces coplanares, viradas para o mesmo lado, cujas áreas se cruzam (z-fighting)."""
    buckets = {}
    for entry in boxes:
        for axis, sign, plane, span, name in _faces(entry):
            buckets.setdefault((axis, sign, round(plane, 3)), []).append((span, name))
    problems = []
    for (axis, sign, plane), faces in buckets.items():
        if len(faces) < 2:
            continue
        faces.sort(key=lambda f: f[0][0][0])
        for i, (s1, n1) in enumerate(faces):
            for s2, n2 in faces[i + 1:]:
                if s2[0][0] >= s1[0][1] - 1e-3:
                    break
                if min(s1[1][1], s2[1][1]) - max(s1[1][0], s2[1][0]) > 1e-3:
                    problems.append(f"{n1} x {n2}: face {'XYZ'[axis]}{'+' if sign > 0 else '-'} em {plane}")
    return problems
