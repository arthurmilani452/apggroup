"""
Peças e cores do gerador do Avenida do Assalto.
  part(...)  peça pelo CFrame          box(...)  peça pelo centro, tamanho e giro em Y
  vary(...)  cor com ±6% de brilho      BOXES     toda peça criada (para o teste de cintilação)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "tools"))

from rbxlx import CF, Color8, Inst, Token, V3  # noqa: E402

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

# (nome, centro, tamanho, giro Y em graus) de toda peça criada; o teste de cintilação lê isto
BOXES = []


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
    BOXES.append((name, (x, y, z), tuple(size), 0.0))
    return Inst(cls, name, **props)


def box(name, cx, cy, cz, sx, sy, sz, color, material="SmoothPlastic", ry=0.0, **kw):
    """Peça com centro (cx, cy, cz), tamanho (sx, sy, sz) e giro ry (graus) em volta do eixo Y."""
    p = part(name, (sx, sy, sz), CF.angles(cx, cy, cz, 0, math.radians(ry), 0), color, material, **kw)
    BOXES[-1] = (name, (cx, cy, cz), (sx, sy, sz), ry)
    return p
