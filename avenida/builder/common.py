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
    AvenueStartX=45, AvenueLength=1920, AvenueWidth=48, ZoneLength=240, ZoneWidth=262, ZoneCount=8, ActiveZones=6,
)
# estabelecimentos construídos no teste: id -> (zona, distância a partir da praça)
SHOPS = dict(Pastelaria=(1, 150), Quiosque=(2, 430), Posto=(3, 670), Eletronicos=(4, 910), Joalheria=(5, 1150))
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

# Chão de terreno do Roblox (Config.Terrain; o pytest confere). Alturas de SUPERFÍCIE (o que aparece no jogo): topo do
# chão (0,1 abaixo do FLOOR das peças), nível da água, fim da areia da praia, até onde vai o mar e os lagos retangulares
# (x, z, tamanho em x, tamanho em z; os dois do lado da praça saíram na Task 19b: world.PLAZA_LAWNS). Extent = (oeste,
# leste, meia largura) do chão; FallbackTop = topo do chão reserva (FallbackGround, só no modo de edição).
TERRAIN = dict(Top=-0.05, WaterTop=-0.8, Shore=92, Far=600, Ponds=[],
               Extent=(-272, 2032, 284), FallbackTop=-0.5)

# Materiais (Enum.Material.*.Value)
M = {
    "Plastic": 256, "SmoothPlastic": 272, "Neon": 288, "Wood": 512, "WoodPlanks": 528, "Marble": 784,
    "Slate": 800, "Concrete": 816, "Granite": 832, "Brick": 848, "Pebble": 864, "Cobblestone": 880,
    "Rock": 896, "Sandstone": 912, "CorrodedMetal": 1040, "DiamondPlate": 1056, "Metal": 1088,
    "Grass": 1280, "LeafyGrass": 1284, "Sand": 1296, "Fabric": 1312, "Snow": 1328, "Ground": 1360,
    "Asphalt": 1376, "Glass": 1568,
}
CYL, BALL = 2, 0  # Enum.PartType

GAP = 0.05  # afastamento (studs) entre peças que quase se tocam, para não cintilar (z-fighting)

# (nome, centro, tamanho, giro Y em graus, motivo) de toda peça criada; o teste de cintilação lê isto.
# motivo = None (conferida), "invisible" (Transparency 1), "round" (cilindro/bola), "wedge" (cunha: a face inclinada não é a da caixa) ou
# "other" (girada em X/Z).
BOXES = []

# (modelo, (x, y0, z), giro Y em graus, escala) de toda âncora de modelo 3D criada por swap.anchor
ANCHORS = []


def reset():
    """Zera o registro e a semente (cada build começa igual)."""
    BOXES.clear()
    ANCHORS.clear()
    RNG.seed(SEED)


# Sementes por parte (fase 3, Task 16c): cada parte do mapa que sorteia começa da sua semente fixa, SEED * 10 + k, então
# mudar o que uma parte sorteia (uma zona, uma loja, as bases...) não embaralha as outras. k: cada zona usa o número dela
# (1 a ZoneCount); cada terreno, 200 + o número dele; cada loja, 300 + a ordem dela em SHOPS; as outras partes, PART_SEEDS.
# O xadrez do chão e as peças das zonas não sorteiam nada.
PART_SEEDS = dict(plaza=100, main_arch=101, avenue=102, bases_decor=103, boulevard=104, street=105, edges=106, skyline=107,
                  lawn_bases=108, lawn_zona1=109, lawn_zona5=110,  # o gramado (lawn.py): um de cada lugar, dentro da parte dele
                  boardwalk=113)  # as passarelas da Praia (world.open_map; 111 e 112 são do ruas.py e do carros.py)


def reseed(k):
    """Põe o sorteio (RNG) na semente fixa da parte k (veja PART_SEEDS)."""
    RNG.seed(SEED * 10 + k)


def vary(color, rng):
    """Cor com ±6% de variação no brilho (tira o ar de plástico igual)."""
    k = 1 + rng.uniform(-0.06, 0.06)
    return tuple(max(0, min(255, round(c * k))) for c in color)


def _reason(transparency, shape):
    if transparency >= 1:
        return "invisible"
    return "round" if shape is not None else None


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
    BOXES.append((name, (x, y, z), tuple(size), 0.0, _reason(transparency, shape) or ("wedge" if cls == "WedgePart" else "other")))
    return Inst(cls, name, **props)


def box(name, cx, cy, cz, sx, sy, sz, color, material="SmoothPlastic", ry=0.0, **kw):
    """Peça com centro (cx, cy, cz), tamanho (sx, sy, sz) e giro ry (graus) em volta do eixo Y."""
    p = part(name, (sx, sy, sz), CF.angles(cx, cy, cz, 0, math.radians(ry), 0), color, material, **kw)
    BOXES[-1] = (name, (cx, cy, cz), (sx, sy, sz), ry, _reason(kw.get("transparency", 0), kw.get("shape")))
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


def wall(parent, name, cx, cy, cz, sx, sy, sz, **kw):
    """Muro invisível que BLOQUEIA (CanCollide padrão), sem toque nem consulta."""
    p = box(name, cx, cy, cz, sx, sy, sz, (255, 255, 255), transparency=1, CanTouch=False, CanQuery=False, **kw)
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


def alarm_base(parent, alarm):
    """A base redonda e escura da lâmpada de alarme (a peça Alarm, uma bola) de uma loja: ela fica meio enterrada nela, como um
    giroflex, em vez de um cubo no telhado."""
    name, (x, y, z), (sx, sy, sz), *_ = next(b for b in reversed(BOXES) if b[0] == alarm)
    wide = min(sx, sy, sz)
    return cyl(parent, alarm + "Base", x, y - sy / 2 + 0.2 * wide, z, 0.4 * wide, 1.15 * wide, (44, 46, 58), vary_color=False, collide=False,
               CanTouch=False, CanQuery=False)


def _norm_yaw(ry):
    g = round(ry % 90.0, 3)
    return 0.0 if g >= 89.999 else g


def _local(entry):
    """(grupo de giro, centro e meio-tamanho no referencial girado do grupo) de uma peça conferível."""
    name, (cx, cy, cz), (sx, sy, sz), ry, reason = entry
    g = _norm_yaw(ry)
    k = round((ry - g) / 90.0)
    if k % 2:
        sx, sz = sz, sx
    r = math.radians(g)
    u = cx * math.cos(r) - cz * math.sin(r)
    w = cx * math.sin(r) + cz * math.cos(r)
    return g, name, (u, cy, w), (sx, sy, sz)


def _faces(g, name, c, size):
    lo = [c[i] - size[i] / 2 for i in range(3)]
    hi = [c[i] + size[i] / 2 for i in range(3)]
    faces = []
    for axis in range(3):
        a, b = [i for i in range(3) if i != axis]
        span = ((lo[a], hi[a]), (lo[b], hi[b]))
        faces.append((axis, -1, lo[axis], span, name))
        faces.append((axis, +1, hi[axis], span, name))
    return faces


def _corners(entry):
    name, (cx, cy, cz), (sx, sy, sz), ry, reason = entry
    r = math.radians(ry)
    xa, za = (math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r))
    pts = []
    for a in (-1, 1):
        for b in (-1, 1):
            pts.append((cx + a * sx / 2 * xa[0] + b * sz / 2 * za[0], cz + a * sx / 2 * xa[1] + b * sz / 2 * za[1]))
    return pts, (xa, za)


def _footprints_intersect(e1, e2):
    """Teste de eixos separadores entre dois retângulos girados; só áreas que se cruzam de verdade contam."""
    p1, axes1 = _corners(e1)
    p2, axes2 = _corners(e2)
    for ax in (*axes1, *axes2):
        d1 = [p[0] * ax[0] + p[1] * ax[1] for p in p1]
        d2 = [p[0] * ax[0] + p[1] * ax[1] for p in p2]
        if min(max(d1), max(d2)) - max(min(d1), min(d2)) <= 1e-3:
            return False
    return True


def overlap_stats(boxes):
    """Quantas peças o teste de cintilação confere e quantas ignora (por motivo)."""
    skipped = {}
    checked = 0
    for entry in boxes:
        if entry[4]:
            skipped[entry[4]] = skipped.get(entry[4], 0) + 1
        else:
            checked += 1
    return checked, skipped


def check_overlaps(boxes):
    """Acusa pares de peças com faces coplanares, viradas para o mesmo lado, cujas áreas se cruzam (z-fighting).

    Qualquer giro em Y vale: as peças com o mesmo giro (módulo 90) são conferidas no referencial girado delas;
    entre giros diferentes, faces horizontais no mesmo plano são conferidas pela sobreposição dos retângulos.
    Peças invisíveis, cilindros/bolas e giradas em X/Z ficam de fora (ver overlap_stats)."""
    buckets = {}
    horizontal = {}
    for entry in boxes:
        if entry[4]:
            continue
        g, name, c, size = _local(entry)
        for axis, sign, plane, span, nm in _faces(g, name, c, size):
            buckets.setdefault((g, axis, sign, round(plane, 3)), []).append((span, nm))
            if axis == 1:
                horizontal.setdefault((sign, round(plane, 3)), []).append((g, entry))
    problems = []
    for (g, axis, sign, plane), faces in buckets.items():
        if len(faces) < 2:
            continue
        faces.sort(key=lambda f: f[0][0][0])
        for i, (s1, n1) in enumerate(faces):
            for s2, n2 in faces[i + 1:]:
                if s2[0][0] >= s1[0][1] - 1e-3:
                    break
                if min(s1[1][1], s2[1][1]) - max(s1[1][0], s2[1][0]) > 1e-3:
                    problems.append(f"{n1} x {n2}: face {'XYZ'[axis]}{'+' if sign > 0 else '-'} em {plane} (giro {g})")
    for (sign, plane), items in horizontal.items():
        for i, (g1, e1) in enumerate(items):
            for g2, e2 in items[i + 1:]:
                if g1 != g2 and _footprints_intersect(e1, e2):
                    problems.append(f"{e1[0]} x {e2[0]}: face Y{'+' if sign > 0 else '-'} em {plane} (giros {g1}/{g2})")
    return problems
