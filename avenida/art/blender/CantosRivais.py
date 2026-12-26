"""O canto de cada ladrão rival, no palco redondo do lado de fora da casa dele (no lugar da esteira), e o monte de sacos roubados do quintal.

  CantoMaoLeve   o varal de camisas listradas, o carrinho de mercado abarrotado, a escada encostada e o caixote de maços
  CantoFumaca    a poltrona de concha, o gato gordo mascarado dormindo no braço dela, a chaleira no liquinho e o abajur de franja
  CantoPantufa   o sofá afundado com o tijolo no lugar do pé, a televisão de tubo no engradado, as caixas de pizza e o tapete
  MonteSacos     Monte1, Monte2 e Monte3: o jogo mostra o 1, o 1 e o 2, ou os três
  NotasMaoLeve, LequeFumaca, PizzaPantufa      o que cada um tem na mão enquanto descansa

A origem é o meio do palco, no chão dele, e a frente (a praça) é o -Z. Cada canto cabe em 13 de largura, 9 de fundo e 9 de altura; nada voa nem gira.
Fumo = o bico da chaleira, de onde sai a fumacinha; Luz e Tela = o que brilha (Neon). Onde o dono fica, e para onde olha, é o Corner da ficha dele
(Config.RivalLook): o assento daqui e o de lá são o mesmo (o test_ladroes.py confere).

Rodar: python3 avenida/art/blender/build_all.py CantosRivais      (as fotos com o dono descansando: avenida/tools/preview/ladroes.py --com=Corner)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Ladroes import BILL, BILL_PALE, EYE, GOLD, INK, WHITE, cifrao, shape_bill  # noqa: E402
from Pedestres import Loft, add_open  # noqa: E402

CORNER_TRIS = 2600  # o que chega no jogo
CORNER_DRAWN = 3000  # como desenhado: as faces encostadas umas nas outras e no chão saem sozinhas (hidden.py)
PILE_TRIS, PILE_DRAWN = 1300, 1500
HAND_TRIS = 260  # o que vai na mão de quem descansa
VIEW = (0.45, 0.42, -1.4)

WOOD, WOOD_DARK, WOOD_PALE = lp.rgb(196, 134, 78), lp.rgb(142, 88, 50), lp.rgb(228, 176, 116)
STEEL, STEEL_DARK = lp.rgb(206, 214, 226), lp.rgb(120, 128, 146)
RED, YELLOW = lp.rgb(230, 62, 54), lp.rgb(255, 196, 66)

# onde fica quem descansa sentado (o Corner da ficha dele): embaixo do quadril, no chão do palco
SEAT = {"Fumaca": (0, 0, -0.05), "Pantufa": (1.75, 0, 1.45)}


# ---------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------

def shape_pillow(bm, size, n=3.4, segments=12, rings=5, sag=0.0, puff=0.0):
    """Um bloco estufado e sem quina (almofada, braço de sofá, caixa gorda): size = (largura, altura, fundo); n maior = mais quadrado. sag = quanto o meio
    de cima afunda; puff = quanto ele estufa."""
    w, h, d = (s / 2 for s in size)

    def power(v, k):
        return math.copysign(abs(v) ** k, v)
    rows = []
    for j in range(1, rings):
        up = math.pi * (j / rings - 0.5)
        y, out = h * power(math.sin(up), 2 / n), math.cos(up) ** (2 / n)
        row = []
        for i in range(segments):
            a = 2 * math.pi * (i + 0.5) / segments
            x, z = power(math.cos(a), 2 / n) * out, power(math.sin(a), 2 / n) * out
            row.append(bm.verts.new((w * x, y + (puff - sag) * (max(0.0, 1 - max(abs(x), abs(z)) ** 2) if y > 0 else 0), d * z)))
        rows.append(row)
    low, high = bm.verts.new((0, -h, 0)), bm.verts.new((0, h + puff - sag, 0))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((low, rows[0][i], rows[0][j]))
        bm.faces.new((rows[-1][j], rows[-1][i], high))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))


def shape_cone(bm, foot, tip):
    """Um bico: a volta do pé e a ponta."""
    ring, top = [bm.verts.new(p) for p in foot], bm.verts.new(tip)
    for i in range(len(ring)):
        bm.faces.new((ring[i], ring[(i + 1) % len(ring)], top))
    bm.faces.new(ring[::-1])


class Pedaco:
    """Um pedaço do canto com o lugar e o giro dele: tudo o que se desenha nele vai junto."""

    def __init__(self, m, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        self.m, self.where = m, lp.place(pos, rot, scale)

    def at(self, *p):
        return self.where @ Vector(p)

    def put(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), stretch=None, material="", **kw):
        self.m.add(label, color, shape, self.where @ lp.place(pos, rot, stretch), material, **kw)

    def pillow(self, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), material="", **kw):
        self.put(label, color, shape_pillow, pos, rot, None, material, size=size, **kw)

    def box(self, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
        self.put(label, color, lp.shape_box, pos, rot, None, material, size=size, bevel=bevel, segments=segments)

    def lathe(self, label, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), stretch=None, segments=12, material=""):
        self.put(label, color, lp.shape_lathe, pos, rot, stretch, material, profile=profile, segments=segments)

    def ball(self, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), segments=8, rings=5, material=""):
        self.put(label, color, lp.shape_sphere, pos, rot, None, material, radius=1, scale=size if isinstance(size, tuple) else (size,) * 3, segments=segments, rings=rings)

    def bar(self, label, color, points, radius, segments=4, material="", caps=True):
        self.put(label, color, lp.shape_sweep, material=material, points=points, radius=radius, segments=segments, caps=caps)

    def tube(self, label, color, points, radius, segments=6, cap_rings=2, material=""):
        self.put(label, color, lp.shape_tube, material=material, points=points, radius=radius, segments=segments, cap_rings=cap_rings)

    def bill(self, pos, rot, wide=0.8, tall=0.44, depth=0.12):
        self.put("Nota", BILL, shape_bill, pos, rot, wide=wide, tall=tall, depth=depth)
        self.put("NotaFaixa", BILL_PALE, shape_bill, pos, rot, wide=wide * 0.3, tall=tall * 1.04, depth=depth + 0.03)


# ---------------------------------------------------------------------------
# Mão Leve: o varal, o carrinho e a escada
# ---------------------------------------------------------------------------

GREEN, DEEP, CREAM = lp.rgb(34, 168, 96), lp.rgb(18, 116, 68), lp.rgb(250, 242, 220)


def shirt(p, tint, wind=0.0, n=9):
    """A camisa listrada presa pelos ombros: o pano estufado de vento, a gola caída entre os pregadores e as mangas. A origem é a linha do varal."""
    rows = [(-0.04, 0.36, 0.1), (-0.15, 0.66, 0.26), (-0.42, 0.78, 0.37), (-0.76, 0.72, 0.42), (-1.1, 0.71, 0.45), (-1.44, 0.73, 0.45), (-1.78, 0.77, 0.43), (-2.12, 0.83, 0.38), (-2.4, 0.87, 0.31)]

    def point(j, i):
        y, w, d = rows[j]
        a = 2 * math.pi * (i + 0.5) / n
        x, z = math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)) * w, math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)) * d
        down = -y / 2.4
        neck = 0.2 * (1 - (x / w) ** 2) * max(0.0, 1 - 3 * down)
        return p.at(x + 0.05 * math.sin(4 * down), y - neck + 0.07 * math.sin(3 * a) * down * down, z + wind * down * down + 0.12 * down * math.sin(5 * x + 0.6))

    def bands(bm, which):
        for j in which:
            low = [bm.verts.new(point(j, i)) for i in range(n)]
            high = [bm.verts.new(point(j + 1, i)) for i in range(n)]
            for i in range(n):
                bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]))

    def end(bm, j, up):
        ring = [bm.verts.new(point(j, i)) for i in range(n)]
        middle = bm.verts.new(sum((v.co for v in ring), Vector()) / n + Vector((0, up, 0)))
        for i in range(n):
            bm.faces.new((ring[i], ring[(i + 1) % n], middle))
    middle = p.at(0, -1.2, wind * 0.3)
    add_open(p.m, "Camisa", CREAM, bands, middle=middle, which=(0, 2, 4, 6))
    add_open(p.m, "CamisaListra", tint, bands, middle=middle, which=(1, 3, 5, 7))
    add_open(p.m, "CamisaDentro", DEEP, end, middle=middle, j=0, up=-0.05)
    add_open(p.m, "CamisaDentro", DEEP, end, middle=middle, j=len(rows) - 1, up=0.22)
    for s in (-1, 1):
        a, b, c = (s * 0.56, -0.36, 0), (s * 0.98, -0.78, wind * 0.1), (s * 1.14, -1.04, wind * 0.16)
        p.bar("Camisa", CREAM, [a, b], [0.29, 0.31], 5, caps=False)
        p.bar("CamisaListra", tint, [b, c], [0.33, 0.34], 5)
        p.box("Pregador", YELLOW, (0.14, 0.42, 0.2), (s * 0.44, 0.02, 0))


def sock(p, tint, lean=0.0):
    """A meia listrada, pendurada pelo cano: um pedaço de cada cor, do cano até a ponta do pé."""
    line = [((0, 0.05, 0), 0.2), ((0, -0.22, 0), 0.2), ((0, -0.48, 0), 0.185), ((0, -0.72, 0.01), 0.185), ((0.03 + lean, -1.08, 0), 0.215), ((0.36 + lean, -1.25, 0), 0.19), ((0.62 + lean, -1.27, 0), 0.11)]
    for k, (i, j) in enumerate(((0, 1), (1, 2), (2, 3), (3, 5), (5, 6))):
        p.bar("CamisaListra" if k % 2 == 0 else "Camisa", tint if k % 2 == 0 else CREAM, [q for q, _ in line[i:j + 1]], [r for _, r in line[i:j + 1]], 5, caps=k in (0, 4))
    p.box("Pregador", YELLOW, (0.14, 0.36, 0.2), (0, 0.08, 0))


def cart(p):
    """O carrinho de mercado: o cesto de grade, mais largo em cima, a barra de empurrar e as rodinhas."""
    low, high = [(-1.3, 1.75, -0.8), (-1.3, 1.75, 0.8), (1.15, 1.6, 0.86), (1.15, 1.6, -0.86)], [(-1.75, 3.2, -1.0), (-1.75, 3.2, 1.0), (1.4, 3.3, 1.08), (1.4, 3.3, -1.08)]
    for t, r, n in ((0.0, 0.08, 4), (0.36, 0.055, 3), (0.7, 0.055, 3)):
        ring = [tuple(a + (b - a) * t for a, b in zip(u, v)) for u, v in zip(low, high)]
        p.bar("Carrinho", STEEL, ring + ring[:1], r, n, caps=False)
    p.bar("CarrinhoVermelho", RED, high + high[:1], 0.1, 5, caps=False)
    for side in range(4):
        a, b, c, d = low[side], low[(side + 1) % 4], high[side], high[(side + 1) % 4]
        n = 4 if side % 2 == 0 else 3  # em cada canto, um só
        for i in range(n):
            t = i / n
            p.bar("Carrinho", STEEL, [[a[k] + (b[k] - a[k]) * t for k in range(3)], [c[k] + (d[k] - c[k]) * t for k in range(3)]], 0.05, 3, caps=False)
    p.box("Carrinho", STEEL, (2.5, 0.1, 1.62), (-0.08, 1.7, 0), (0, 0, -3))
    for z in (-0.72, 0.72):
        p.bar("CarrinhoFerro", STEEL_DARK, [(1.75, 4.0, z), (1.3, 3.1, z), (1.1, 1.6, z), (1.25, 0.55, z), (-1.35, 0.55, z * 0.9)], 0.085, 4, caps=False)
        p.bar("CarrinhoFerro", STEEL_DARK, [(-1.25, 0.55, z * 0.9), (-1.05, 1.7, z)], 0.075, 4, caps=False)
        for x in (1.15, -1.25):
            p.put("CarrinhoRoda", INK, lp.shape_cylinder, (x, 0.27, z * 0.95), length=0.22, radius=0.27, segments=7, axis="Z")
    p.tube("CarrinhoVermelho", RED, [(1.77, 4.02, -0.95), (1.77, 4.02, 0.95)], 0.15, 6)


def bear(p):
    """O urso de pelúcia roubado, sentado em cima de tudo de braço aberto."""
    fur, pale, bow = lp.rgb(206, 138, 78), lp.rgb(250, 216, 166), lp.rgb(240, 66, 80)
    p.ball("Urso", fur, (0.62, 0.66, 0.56), (0, 0.55, 0), segments=8, rings=4)
    p.ball("UrsoClaro", pale, (0.42, 0.46, 0.2), (0, 0.52, -0.44), segments=7, rings=3)
    p.ball("Urso", fur, (0.58, 0.52, 0.5), (0, 1.52, -0.04), (0, 0, 7), segments=9, rings=6)
    for s in (-1, 1):
        p.ball("Urso", fur, (0.22, 0.22, 0.13), (s * 0.45 - 0.06, 1.98 + s * 0.05, 0), segments=6, rings=3)
        p.tube("Urso", fur, [(s * 0.48, 0.9, -0.05), (s * 0.86, 1.02, -0.2), (s * 1.06, 1.24, -0.28)], [0.2, 0.19, 0.2], 6, cap_rings=1)
        p.ball("UrsoOlho", INK, (0.08, 0.1, 0.06), (s * 0.2 - 0.02, 1.6 + s * 0.02, -0.49), segments=5, rings=3)
        p.ball("UrsoLaco", bow, (0.25, 0.18, 0.13), (s * 0.24, 1.06, -0.48), (0, 0, s * 20), segments=6, rings=3)
    p.ball("UrsoClaro", pale, (0.24, 0.19, 0.18), (-0.02, 1.42, -0.46), segments=7, rings=4)
    p.ball("UrsoOlho", INK, (0.1, 0.075, 0.07), (-0.03, 1.5, -0.62), segments=5, rings=3)


def clock(p):
    """O relógio de parede: a caixa redonda, o mostrador e os ponteiros."""
    p.put("Relogio", YELLOW, lp.shape_torus, rot=(90, 0, 0), radius=0.86, tube=0.18, segments=12, tube_segments=4)
    p.put("RelogioFace", WHITE, lp.shape_cylinder, length=0.22, radius=0.84, segments=12, axis="Z")
    for a in (0, 90, 180, 270):
        p.box("RelogioPonteiro", INK, (0.1, 0.2, 0.06), (0.6 * math.sin(math.radians(a)), 0.6 * math.cos(math.radians(a)), -0.12), (0, 0, -a))
    for a, long in ((-50, 0.34), (52, 0.52)):
        x, y = -math.sin(math.radians(a)), math.cos(math.radians(a))
        p.box("RelogioPonteiro", INK, (0.11, long, 0.07), (x * long / 2, y * long / 2, -0.14), (0, 0, a))


def pastel(p):
    """O pastel gigante: a meia-lua estufada, com a beirada marcada de garfo."""
    gold, crust = lp.rgb(246, 190, 92), lp.rgb(222, 146, 54)
    arc = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 181, 18)]

    def body(bm):
        rim = [bm.verts.new((1.15 * u, 0.86 * v, 0)) for u, v in arc]
        for side in (-1, 1):
            mid = [bm.verts.new((0.78 * u, 0.1 + 0.54 * v, side * 0.32)) for u, v in arc[::2]]
            for i in range(len(mid) - 1):
                f = [rim[2 * i], rim[2 * i + 1], rim[2 * i + 2], mid[i + 1], mid[i]]
                bm.faces.new(f if side < 0 else f[::-1])
            bm.faces.new(mid if side < 0 else mid[::-1])
            f = [rim[0], mid[0], mid[-1], rim[-1]]
            bm.faces.new(f if side < 0 else f[::-1])
    p.put("Pastel", gold, body)
    edge = [(1.17 * math.cos(math.radians(a)), 0.88 * math.sin(math.radians(a)), 0) for a in range(0, 181, 18)]
    p.bar("PastelBorda", crust, edge, [0.17 if k % 2 == 0 else 0.1 for k in range(len(edge))], 4)


def radio(p):
    """O rádio de feira: a caixa gorda, as duas bocas de som, a alça e a antena."""
    blue = lp.rgb(66, 130, 226)
    p.pillow("Radio", blue, (1.7, 0.95, 0.6), (0, 0.48, 0), n=6, segments=8, rings=4)
    for s in (-1, 1):
        p.put("RadioSom", INK, lp.shape_cylinder, (s * 0.46, 0.45, -0.3), length=0.1, radius=0.28, segments=8, axis="Z")
    p.bar("Radio", blue, [(-0.6, 0.8, 0), (-0.5, 1.22, 0), (0.5, 1.22, 0), (0.6, 0.8, 0)], 0.08, 4, caps=False)
    p.bar("RadioAntena", STEEL, [(0.62, 0.9, 0.15), (1.0, 1.95, 0.24)], [0.045, 0.07], 4)


def canto_mao_leve():
    m = lp.Model("CantoMaoLeve", limit=CORNER_DRAWN, view=VIEW)
    back, orange = 2.75, lp.rgb(240, 104, 60)
    # o varal: dois paus tortos fincados em latas de tinta e o arame cedendo com o peso
    for s in (-1, 1):
        p = Pedaco(m, (s * 5.5, 0, back))
        p.lathe("Lata" + ("Azul" if s < 0 else "Laranja"), lp.rgb(94, 170, 235) if s < 0 else lp.rgb(255, 150, 60), [(0.75, 0.0), (0.75, 1.0)], segments=8)
        p.lathe("LataAro", STEEL, [(0.85, 0.9), (0.85, 1.06), (0.0, 1.08)], segments=8)
        p.tube("Pau", WOOD, [(0, 0.5, 0), (s * 0.08, 3.0, 0.04), (-s * 0.06, 5.6, 0), (s * 0.02, 8.2, 0)], [0.26, 0.24, 0.22, 0.2], 6, cap_rings=1)
        p.bar("PauNo", WOOD_DARK, [(-s * 0.02, 7.6, 0), (-s * 0.02, 7.84, 0)], 0.29, 6)

    def line(x):
        return 6.85 + 0.87 * (x / 5.5) ** 2
    m.sweep("PauNo", WOOD_DARK, [(x, line(x), back) for x in (-5.5, -3.6, -1.8, 0, 1.8, 3.6, 5.5)], 0.065, segments=3)

    def hung(x, yaw=0, k=1.0):
        return Pedaco(m, (x, line(x), back), (0, yaw, math.degrees(math.atan(2 * 0.87 * x / 5.5 ** 2))), k)
    shirt(hung(2.75, 6, 1.14), GREEN, -0.3)
    shirt(hung(-3.0, -8, 1.08), orange, -0.24, 8)
    for x, yaw, tint in ((1.0, 160, GREEN), (-1.05, 14, GREEN), (-4.75, 10, orange)):
        sock(hung(x, yaw, 1.2), tint, 0.03)
    # a escada encostada no pau
    foot, top, half = Vector((4.7, 0.12, -0.5)), Vector((5.3, 7.9, back - 0.38)), 0.64
    for s in (-1, 1):
        side = Vector((s * half, 0, 0))
        m.tube("Escada", WOOD_PALE, [foot + side, top + side * 0.8], 0.14, segments=6, cap_rings=1)
    for i in range(1, 8):
        c, w = foot.lerp(top, i / 8), half * (1 - 0.2 * i / 8)
        m.sweep("EscadaDegrau", WOOD, [c + Vector((-w, 0, 0)), c + Vector((w, 0, 0))], 0.11, segments=4, caps=False)
    # o carrinho abarrotado
    p = Pedaco(m, (-3.7, 0, -1.5), (0, 24, 0))
    cart(p)

    def inside(pos, rot, k=1.0):
        q = Pedaco(m)
        q.where = p.where @ lp.place(pos, rot, k)
        return q
    bear(inside((-0.05, 2.75, 0.1), (4, -20, -4), 1.12))
    clock(inside((-1.05, 3.3, -0.62), (-14, 8, 10)))
    pastel(inside((0.9, 3.15, -0.62), (-16, -10, -10), 0.9))
    radio(inside((0.72, 3.05, 0.62), (0, 14, -12), 0.95))
    # o caixote de feira com os maços que ele já contou
    q = Pedaco(m, (2.55, 0, -1.9), (0, -14, 0))
    for y in (0.25, 0.86):
        q.box("Caixote", WOOD, (1.9, 0.5, 1.36), (0, y, 0), bevel=0.07)
    q.box("CaixoteVao", WOOD_DARK, (1.7, 0.6, 1.16), (0, 0.56, 0))
    for x, z, yaw, n in ((-0.46, -0.1, 12, 3), (0.5, 0.12, -14, 1)):
        for k in range(n):
            q.box("Nota", BILL, (0.86, 0.22, 0.5), (x, 1.21 + 0.23 * k, z), (0, yaw + 9 * (-1) ** k, 0), bevel=0.06)
            q.box("NotaFaixa", BILL_PALE, (0.26, 0.24, 0.52), (x, 1.21 + 0.23 * k, z), (0, yaw + 9 * (-1) ** k, 0))
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# Dona Fumaça: a poltrona, o gato, a chaleira e o abajur
# ---------------------------------------------------------------------------

PLUM, PLUM_LIGHT, PINK = lp.rgb(92, 34, 128), lp.rgb(132, 58, 176), lp.rgb(255, 92, 190)


def armchair(p):
    """A poltrona de veludo com o encosto de concha: os gomos abrem em leque atrás do cabelão. A origem é embaixo de quem senta: o assento fica a 1,05 do
    chão e a beirada dele logo atrás do joelho dela, que é baixinha."""
    p.pillow("Poltrona", PLUM, (4.1, 0.9, 3.5), (0, 0.6, 1.3), n=4.5, segments=10, rings=4)
    p.pillow("PoltronaAssento", PLUM_LIGHT, (2.66, 0.66, 2.9), (0, 0.84, 1.12), n=4, segments=10, rings=4, sag=0.12)
    for s in (-1, 1):
        p.pillow("Poltrona", PLUM, (1.0, 1.0, 3.2), (s * 1.78, 1.02, 1.2), n=3, segments=8, rings=5)
        p.put("PoltronaOuro", GOLD, lp.shape_dome, (s * 1.78, 1.12, -0.26), (-90, 0, 0), radius=0.29, height=0.24, segments=7, rings=2)
        p.lathe("PoltronaOuro", GOLD, [(0.13, 0.0), (0.27, 0.3)], (s * 1.6, 0, -0.1), segments=6)

    def bend(x, y):
        """Quanto o encosto vem para a frente nos lados e deita em cima."""
        return 2.35 + 0.1 * y - 0.08 * x * x

    def rib(bm, a):
        """Um gomo da concha: fino embaixo, gordo e redondo em cima, encostado nos vizinhos."""
        up = Vector((3.05 * math.sin(a), 5.35 * math.cos(a) ** 0.8, 0))
        foot, side = Vector((0.5 * math.sin(a), 0.95, 0)), Vector((up.y, -up.x, 0)).normalized()
        n, rows = 6, [(0.1, 0.2), (0.7, 0.68), (0.91, 0.68), (1.0, 0.36)]
        ring = [[bm.verts.new(foot + up * t + side * r * math.cos(b) + Vector((0, 0, 0.42 * r ** 0.7 * math.sin(b)))) for b in (2 * math.pi * (k + 0.5) / n for k in range(n))] for t, r in rows]
        tip = bm.verts.new(foot + up * 1.015)
        for i in range(n):
            j = (i + 1) % n
            for q, w in zip(ring, ring[1:]):
                bm.faces.new((q[i], q[j], w[j], w[i]))
            bm.faces.new((ring[-1][i], ring[-1][j], tip))
        bm.faces.new(ring[0][::-1])
        for v in bm.verts:
            v.co.z += bend(v.co.x, v.co.y)
    for i in range(-3, 4):
        p.put("Encosto" if i % 2 == 0 else "EncostoClaro", PLUM if i % 2 == 0 else PLUM_LIGHT, rib, a=math.radians(26 * i))
    # o friso dourado por trás da concha, de braço a braço, e o forro que fecha os vãos
    edge = []
    for k in range(-5, 6):
        a = math.radians(16.8 * k)
        x, y = 3.02 * math.sin(a), 0.95 + 5.3 * max(0.0, math.cos(a)) ** 0.8
        edge.append((x, y, bend(x, y) + 0.22))
    p.bar("PoltronaOuro", GOLD, edge, 0.2, 3)

    def lining(bm):
        front = [bm.verts.new((0.95 * x, 0.95 + 0.95 * (y - 0.95), z - 0.02)) for x, y, z in edge]
        rear = [bm.verts.new((0.95 * x, 0.95 + 0.95 * (y - 0.95), z + 0.24)) for x, y, z in edge]
        a, b = bm.verts.new((0, 0.95, bend(0, 0.95) + 0.2)), bm.verts.new((0, 0.95, bend(0, 0.95) + 0.46))
        for i in range(len(edge) - 1):
            bm.faces.new((a, front[i], front[i + 1]))
            bm.faces.new((b, rear[i + 1], rear[i]))
            bm.faces.new((front[i], rear[i], rear[i + 1], front[i + 1]))
        bm.faces.new((a, b, rear[0], front[0]))
        bm.faces.new((a, front[-1], rear[-1], b))
    p.put("Encosto", PLUM, lining)


def cat(p):
    """O gato laranja gordo, de máscara, dormindo de bruços: a origem é a barriga, no braço da poltrona; a cara é o -Z."""
    fur, dark, pale = lp.rgb(255, 156, 58), lp.rgb(214, 104, 30), lp.rgb(255, 236, 206)
    p.ball("Gato", fur, (0.72, 0.52, 1.0), (0, 0.36, 0.3), segments=9, rings=5)
    p.ball("Gato", fur, (0.6, 0.48, 0.5), (0, 0.42, -0.82), segments=9, rings=6)
    for z in (0.12, 0.56):
        k = math.sqrt(max(0.0, 1 - (z - 0.3) ** 2))
        p.bar("GatoListra", dark, [(0.72 * k * math.cos(a), 0.36 + 0.52 * k * math.sin(a), z) for a in (math.radians(v) for v in (22, 62, 90, 118, 158))], 0.1, 3, caps=False)
    for s in (-1, 1):
        p.put("Gato", fur, shape_cone, foot=[(s * 0.12, 0.78, -0.86), (s * 0.32, 0.74, -1.02), (s * 0.54, 0.6, -0.84), (s * 0.32, 0.72, -0.68)], tip=(s * 0.45, 1.14, -0.82))
        # o olho fechado, por cima da máscara
        p.bar("GatoClaro", pale, [(s * 0.4, 0.47, -1.26), (s * 0.27, 0.385, -1.355), (s * 0.13, 0.45, -1.39)], 0.04, 3)
        p.ball("GatoClaro", pale, (0.18, 0.13, 0.13), (s * 0.12, 0.23, -1.25), segments=6, rings=3)
        p.tube("Gato", fur, [(s * 0.32, 0.16, -0.75), (s * 0.36, 0.02, -1.34), (s * 0.36, -0.22, -1.52)], [0.18, 0.18, 0.17], 6, cap_rings=1)
        p.ball("GatoClaro", pale, (0.19, 0.15, 0.18), (s * 0.36, -0.3, -1.52), segments=6, rings=3)
    p.ball("GatoMascara", INK, (0.665, 0.26, 0.57), (0, 0.47, -0.82), segments=10, rings=5)
    p.ball("GatoNariz", PINK, (0.075, 0.055, 0.05), (0, 0.32, -1.36), segments=5, rings=3)
    p.tube("Gato", fur, [(-0.1, 0.3, 1.15), (-0.7, 0.3, 1.3), (-0.98, 0.0, 1.0), (-0.96, -0.5, 0.72)], 0.18, 5, cap_rings=1)
    p.tube("GatoListra", dark, [(-0.96, -0.46, 0.74), (-1.02, -0.78, 0.52)], [0.2, 0.14], 5, cap_rings=1)


def kettle(p):
    """A chaleira gorda, com o bico soltando a fumacinha (Fumo). A origem é o fundo dela; o bico aponta para o -X."""
    mint, deep = lp.rgb(70, 206, 186), lp.rgb(34, 146, 140)
    p.lathe("Chaleira", mint, [(0.98, 0.0), (1.22, 0.3), (1.18, 0.74), (0.86, 1.14), (0.66, 1.24)], segments=10)
    p.lathe("ChaleiraAro", deep, [(0.82, 1.12), (0.82, 1.24), (0.4, 1.42)], segments=10)
    p.ball("ChaleiraAro", deep, (0.21, 0.2, 0.21), (0, 1.55, 0), segments=6, rings=3)
    p.bar("Chaleira", mint, [(-0.9, 0.34, 0), (-1.42, 0.66, 0), (-1.62, 1.14, 0), (-1.86, 1.42, 0)], [0.36, 0.25, 0.18, 0.21], 6, caps=False)
    p.bar("Fumo", INK, [(-1.83, 1.385, 0), (-1.88, 1.44, 0)], 0.175, 6)
    p.bar("ChaleiraAlca", WOOD_DARK, [(-0.7, 1.08, 0), (-0.76, 1.86, 0), (-0.32, 2.32, 0), (0.32, 2.32, 0), (0.76, 1.86, 0), (0.7, 1.08, 0)], [0.1, 0.11, 0.15, 0.15, 0.11, 0.1], 4, caps=False)


def stove(p):
    """O liquinho: o botijãozinho azul de alça, com a boca do fogareiro acesa em cima. A chaleira pousa a 1,95 do chão."""
    blue, deep = lp.rgb(58, 122, 224), lp.rgb(36, 84, 176)
    p.lathe("Liquinho", blue, [(0.7, 0.1), (0.94, 0.26), (0.94, 0.98), (0.66, 1.26), (0.3, 1.32)], segments=10)
    p.lathe("LiquinhoAro", deep, [(0.8, 0.0), (0.84, 0.2)], segments=10)
    p.lathe("Boca", STEEL_DARK, [(0.2, 1.24), (0.2, 1.44), (0.58, 1.5), (0.58, 1.64)], segments=8)
    for k in range(3):
        a = math.radians(120 * k + 20)
        u, v = math.cos(a), math.sin(a)
        p.bar("Boca", STEEL_DARK, [(0.3 * u, 1.48, 0.3 * v), (1.02 * u, 1.6, 1.02 * v), (0.88 * u, 2.0, 0.88 * v)], 0.1, 3)
    for k in range(8):
        a = 2 * math.pi * k / 8
        u, v = math.cos(a), math.sin(a)
        p.put("Fogo", lp.rgb(255, 150, 44) if k % 2 else lp.rgb(90, 176, 255), shape_cone, material="Neon", foot=[(0.42 * u + 0.17 * math.cos(b), 1.6, 0.42 * v + 0.17 * math.sin(b)) for b in (0, 2.1, 4.2)], tip=(0.66 * u, 2.0, 0.66 * v))


def lamp(p):
    """O abajur de pé: a cúpula de sino com a franja e a luz acesa por dentro."""
    p.lathe("AbajurPe", GOLD, [(1.04, 0.0), (1.02, 0.2), (0.32, 0.48), (0.13, 0.9), (0.13, 5.6)], segments=7)
    p.lathe("Luz", lp.rgb(255, 224, 150), [(0.5, 5.12), (1.4, 5.36), (1.72, 5.56)], segments=8, material="Neon")
    p.lathe("Cupula", PINK, [(1.86, 5.42), (1.74, 5.8), (1.24, 6.5), (0.88, 7.5)], segments=12)
    p.lathe("CupulaFriso", GOLD, [(1.9, 5.36), (1.98, 5.44), (1.9, 5.54)], segments=12)
    p.lathe("CupulaFriso", GOLD, [(0.95, 7.42), (0.95, 7.58), (0.16, 7.72), (0.0, 8.02)], segments=8)
    for k in range(11):
        a = 2 * math.pi * (k + 0.5) / 11
        u, v = 1.84 * math.cos(a), 1.84 * math.sin(a)
        p.put("Franja", lp.rgb(255, 206, 232), shape_cone, foot=[(u + 0.27 * math.cos(b + a), 4.84, v + 0.27 * math.sin(b + a)) for b in (0, 2.1, 4.2)], tip=(u, 5.46, v))


def bombs(p):
    """O caixote das bombinhas de fumaça que ela faz."""
    shell, rope = lp.rgb(76, 84, 140), lp.rgb(240, 220, 176)
    p.box("Caixote", WOOD, (2.0, 0.8, 1.6), (0, 0.42, 0), bevel=0.07)
    p.box("CaixoteVao", WOOD_DARK, (1.72, 0.1, 1.32), (0, 0.79, 0))
    for x, y, z, r in ((-0.47, 0.94, -0.12, 0.52), (0.49, 0.92, -0.06, 0.48), (0.04, 1.58, 0.02, 0.44)):
        p.ball("Bombinha", shell, r, (x, y, z), segments=8, rings=5)
        p.bar("BombinhaPavio", rope, [(x, y + r * 0.9, z), (x + 0.06, y + r + 0.16, z - 0.03), (x + 0.24, y + r + 0.28, z - 0.05)], 0.065, 3)


def rug_round(p, rx, rz):
    """O tapete redondo de crochê: a beirada de onda e a volta de cor."""
    def disc(bm, r1, y, wave, n):
        def ring(h, k):
            return [bm.verts.new((rx * (k + wave * (-1) ** i) * math.cos(2 * math.pi * i / n), h, rz * (k + wave * (-1) ** i) * math.sin(2 * math.pi * i / n))) for i in range(n)]
        low, high = ring(0.0, r1), ring(y, r1 - 0.02)
        for i in range(n):
            bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]))
        bm.faces.new(low[::-1])
        bm.faces.new(high)
    p.put("Tapete", lp.rgb(255, 170, 220), disc, r1=0.97, y=0.12, wave=0.025, n=24)
    p.put("TapeteEscuro", lp.rgb(196, 84, 184), disc, r1=0.8, y=0.17, wave=0.0, n=18)
    p.put("Tapete", lp.rgb(255, 170, 220), disc, r1=0.64, y=0.22, wave=0.0, n=16)


def canto_fumaca():
    m = lp.Model("CantoFumaca", limit=CORNER_DRAWN, view=VIEW)
    m.separate("Fumo")
    rug_round(Pedaco(m, (0, 0, -0.3)), 5.2, 4.0)
    armchair(Pedaco(m, SEAT["Fumaca"]))
    x, _, z = SEAT["Fumaca"]
    cat(Pedaco(m, (x - 1.82, 1.46, z + 0.82), (0, 8, 0)))
    # o pufe do pé que não alcança o chão
    m.add("PoltronaAssento", PLUM_LIGHT, shape_pillow, lp.place((x - 0.36, 0.23, z - 1.05)), size=(1.3, 0.46, 1.0), n=2.6, segments=8, rings=4)
    stove(Pedaco(m, (4.35, 0, -1.5)))
    kettle(Pedaco(m, (4.35, 1.97, -1.5), (0, 28, 0)))
    lamp(Pedaco(m, (-4.36, 0, 2.3)))
    bombs(Pedaco(m, (-4.5, 0, -2.1), (0, -18, 0)))
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# Beto Pantufa: o sofá, a televisão e a pizza
# ---------------------------------------------------------------------------

TEAL, TEAL_DARK, TEAL_LIGHT = lp.rgb(48, 142, 146), lp.rgb(30, 100, 110), lp.rgb(84, 178, 176)


def sofa(p):
    """O sofá velho de três lugares: o do meio afundou de vez (o assento fica a 1,1 do chão), a mola escapou e o tijolo faz o pé que falta. A origem é
    embaixo de quem senta."""
    p.pillow("Sofa", TEAL_DARK, (7.4, 0.7, 3.2), (0, 0.72, 0.35), n=5, segments=12, rings=4)
    p.pillow("Sofa", TEAL_DARK, (7.1, 3.5, 1.0), (0, 2.3, 1.95), (9, 0, 0), n=6, segments=12, rings=5)
    for s in (-1, 1):
        p.pillow("SofaBraco", TEAL, (1.2, 2.2, 3.5), (s * 3.5, 1.55, 0.3), n=3.2, segments=10, rings=5)
        p.pillow("SofaAlmofada", TEAL_LIGHT, (2.02, 0.92, 2.7), (s * 2.0, 1.36, 0.05), (0, 0, s * 5), n=3.6, segments=12, rings=4, puff=0.14)
        p.pillow("SofaAlmofada", TEAL_LIGHT, (2.05, 2.2, 0.9), (s * 2.0, 2.85, 1.3), (12, 0, -s * 5), n=3.2, segments=10, rings=5)
    p.pillow("SofaAlmofada", TEAL_LIGHT, (2.2, 0.6, 2.7), (0, 0.92, 0.05), n=3.6, segments=12, rings=4, sag=0.2)
    p.pillow("SofaAlmofada", TEAL_LIGHT, (2.1, 1.9, 0.8), (0, 2.45, 1.6), (18, 0, 4), n=3.2, segments=10, rings=4)
    p.lathe("SofaPe", WOOD_DARK, [(0.16, 0.0), (0.3, 0.56)], (3.3, 0, -1.0), segments=7)
    for y, yaw in ((0.13, 6), (0.38, -9)):
        p.box("Tijolo", lp.rgb(206, 92, 58), (1.1, 0.24, 0.6), (-3.35, y, -1.12), (0, yaw, 0), bevel=0.05)
    # a mola que escapou e os remendos
    coil = [(-2.3 + 0.21 * math.cos(a), 1.72 + 0.11 * a, -0.62 + 0.21 * math.sin(a)) for a in (2 * math.pi * k / 6 for k in range(13))]
    p.bar("Mola", STEEL, coil, 0.065, 3)
    p.pillow("SofaRemendo", YELLOW, (0.9, 0.8, 0.14), (2.1, 1.38, -1.31), (0, 0, 9), n=5, segments=8, rings=3)
    p.pillow("SofaRemendo", YELLOW, (0.8, 0.9, 0.14), (-3.45, 1.7, -1.46), (4, 0, -8), n=5, segments=8, rings=3)


def tv(p):
    """A televisão de tubo passando futebol, com a toalhinha de crochê e a palha de aço na ponta da antena, em cima do engradado."""
    wood, face = lp.rgb(178, 108, 58), lp.rgb(64, 44, 52)
    for y in (0.24, 0.98):
        p.box("Engradado", RED, (2.5, 0.44, 1.9), (0, y, 0), bevel=0.08)
    p.box("EngradadoVao", lp.rgb(150, 30, 36), (2.3, 0.5, 1.7), (0, 0.6, 0))
    for x in (-1.12, 0, 1.12):
        p.box("Engradado", RED, (0.24, 0.5, 1.84), (x, 0.6, 0))
    p.pillow("Tv", wood, (3.3, 2.7, 1.5), (0, 2.56, -0.2), n=7, segments=12, rings=6)
    p.pillow("Tv", wood, (2.3, 1.9, 1.5), (0, 2.5, 0.75), n=4, segments=10, rings=4)
    p.pillow("TvFrente", face, (2.35, 2.1, 0.4), (0.34, 2.58, -0.84), n=6, segments=12, rings=4)
    p.pillow("Tela", lp.rgb(64, 168, 104), (2.02, 1.74, 0.5), (0.34, 2.6, -0.92), n=4.5, segments=12, rings=5, material="Neon")

    def glow(x, y):
        """A altura do vidro no ponto (x, y) da tela."""
        return -0.93 - 0.25 * (max(0.0, 1 - abs(x / 1.01) ** 4.5 - abs(y / 0.87) ** 4.5)) ** (1 / 4.5)
    pale = lp.rgb(214, 255, 226)
    p.bar("TelaRisco", pale, [(0.34 + x, 2.6 + y, glow(x, y)) for x, y in ((0.42 * math.cos(a), 0.42 * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(11)))], 0.04, 3, material="Neon", caps=False)
    p.bar("TelaRisco", pale, [(0.34, 2.6 + y, glow(0, y)) for y in (-0.74, -0.38, 0.38, 0.74)], 0.04, 3, material="Neon", caps=False)
    p.ball("TelaBola", WHITE, (0.15, 0.15, 0.07), (-0.02, 2.97, glow(-0.36, 0.37) - 0.02), segments=7, rings=3, material="Neon")
    for y in (3.2, 2.7):
        p.lathe("TvBotao", GOLD, [(0.22, 0.0), (0.22, 0.12), (0.15, 0.19)], (-1.22, y, -0.92), (-90, 0, 0), segments=8)
    for y in (2.28, 2.06, 1.84):
        p.box("TvFrente", face, (0.52, 0.1, 0.12), (-1.22, y, -0.94))
    # a toalhinha com a ponta caída na frente
    cloth = lp.rgb(252, 246, 236)
    p.pillow("Toalhinha", cloth, (1.9, 0.12, 1.3), (0, 3.92, -0.2), n=2.6, segments=12, rings=3)
    p.put("Toalhinha", cloth, shape_cone, foot=[(-0.66, 3.9, -0.8), (0.0, 3.94, -0.95), (0.66, 3.9, -0.8), (0.0, 3.82, -0.72)], tip=(0.0, 3.34, -1.04))
    p.ball("TvAntena", INK, (0.32, 0.22, 0.28), (0, 4.02, -0.1), segments=8, rings=4)
    for s, x, y in ((-1, -1.05, 5.75), (1, 0.8, 6.05)):
        p.bar("AntenaFio", STEEL, [(s * 0.08, 4.1, -0.1), (x, y, 0.1)], 0.05, 4, caps=False)
        p.put("PalhaAco", lp.rgb(150, 156, 170), lp.shape_blob, (x, y, 0.1), radius=0.28, subdivisions=2, lumps=0.22, seed=3 + s)


def pizza_stack(p):
    """As caixas de pizza empilhadas, a de cima aberta com a pizza pela metade."""
    card = lp.rgb(248, 236, 214)
    for k, (yaw, dx) in enumerate(((4, 0), (-9, 0.08), (12, -0.05), (-3, 0.06))):
        y = 0.19 + 0.37 * k
        p.box("Caixa", card, (2.3, 0.35, 2.3), (dx, y, 0), (0, yaw, 0), bevel=0.06)
        p.box("CaixaFaixa", RED, (2.34, 0.13, 2.34), (dx, y, 0), (0, yaw, 0))
    q = Pedaco(p.m)
    q.where = p.where @ lp.place((0, 1.51, 0), (0, -14, 0))
    q.box("Caixa", card, (2.3, 0.1, 2.3), (0, 0.04, 0))
    for x, z, w, d in ((0, 1.1, 2.3, 0.12), (0, -1.1, 2.3, 0.12), (1.1, 0, 0.12, 2.1), (-1.1, 0, 0.12, 2.1)):
        q.box("Caixa", card, (w, 0.34, d), (x, 0.18, z))
    # a tampa em pé, com a fatia pintada
    lid = Pedaco(p.m)
    lid.where = q.where @ lp.place((0, 0.3, 1.12), (-72, 0, 0))
    lid.box("Caixa", card, (2.3, 0.12, 2.2), (0, 0, 1.1), bevel=0.05)
    lid.lathe("CaixaFaixa", RED, [(0.82, 0.0), (0.78, 0.1)], (0, 0.03, 1.12), segments=14)
    lid.put("PizzaQueijo", lp.rgb(255, 212, 92), lp.shape_prism, (0, 0.13, 1.12), outline=[(-0.4, 0.36), (0.0, 0.46), (0.4, 0.36), (0.0, -0.56)], depth=0.12, plane="XZ")

    def half(bm, r, y0, y1):
        """Cinco fatias de oito."""
        arc = [math.radians(20 + 45 * k / 2) for k in range(11)]
        low, high = ([bm.verts.new((r * math.cos(a), h, r * math.sin(a))) for a in arc] for h in (y0, y1))
        c0, c1 = bm.verts.new((0, y0, 0)), bm.verts.new((0, y1, 0))
        for i in range(10):
            bm.faces.new((low[i], low[i + 1], high[i + 1], high[i]))
            bm.faces.new((c1, high[i], high[i + 1]))
            bm.faces.new((c0, low[i + 1], low[i]))
        bm.faces.new((c0, low[0], high[0], c1))
        bm.faces.new((c0, c1, high[-1], low[-1]))
    q.put("Pizza", lp.rgb(222, 150, 70), half, r=0.98, y0=0.09, y1=0.3)
    q.put("PizzaQueijo", lp.rgb(255, 212, 92), half, r=0.84, y0=0.2, y1=0.36)
    for a, r in ((48, 0.55), (118, 0.52), (205, 0.52)):
        q.lathe("PizzaCalabresa", lp.rgb(214, 62, 48), [(0.18, 0.33), (0.15, 0.42)], (r * math.cos(math.radians(a)), 0, r * math.sin(math.radians(a))), segments=7)


def rug_long(p, wide, deep):
    """O tapete de retalho listrado, meio amassado, com a franja nas duas pontas."""
    tints = (("TapeteA", lp.rgb(240, 104, 60)), ("TapeteB", lp.rgb(255, 214, 120)), ("TapeteC", lp.rgb(196, 62, 70)))
    cuts = [0.0, 0.16, 0.24, 0.4, 0.48, 0.64, 0.72, 0.88, 1.0]

    def strip(bm, a, b):
        """Um retalho: a borda de cima arredondada na frente e atrás e uma ondinha no pano."""
        rows = []
        for t in (a, b):
            x, up = wide * (t - 0.5), 0.05 * math.sin(9 * t)
            rows.append([bm.verts.new(q) for q in ((x, 0, -deep / 2 + up), (x, 0.1, -deep / 2 + up), (x, 0.17 + up * 0.4, -deep / 2 + 0.14 + up), (x, 0.17 + up * 0.4, deep / 2 - 0.14 - up), (x, 0.1, deep / 2 - up), (x, 0, deep / 2 - up))])
        u, w = rows
        for i in range(6):
            bm.faces.new((u[i], u[(i + 1) % 6], w[(i + 1) % 6], w[i]))
        bm.faces.new(u[::-1])
        bm.faces.new(w)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        label, tint = tints[(0, 1, 2, 1)[i % 4]]
        p.put(label, tint, strip, a=a, b=b)
    for s in (-1, 1):
        for k in range(9):
            z = deep * 0.96 * ((k + 0.5) / 9 - 0.5)
            p.put("TapeteFranja", lp.rgb(255, 240, 214), shape_cone, foot=[(s * wide / 2, 0.02, z - 0.17), (s * wide / 2, 0.16, z), (s * wide / 2, 0.02, z + 0.17)], tip=(s * (wide / 2 + 0.55), 0.03, z + 0.06 * (-1) ** k))


def canto_pantufa():
    m = lp.Model("CantoPantufa", limit=CORNER_DRAWN, view=(-0.4, 0.42, -1.4))
    rug_long(Pedaco(m, (0.35, 0, -1.55), (0, -3, 0)), 8.6, 4.6)
    sofa(Pedaco(m, SEAT["Pantufa"]))
    tv(Pedaco(m, (-4.55, 0, -0.2), (0, -34, 0)))
    pizza_stack(Pedaco(m, (4.95, 0, -2.4), (0, 10, 0)))
    # a garrafa de dois litros
    p = Pedaco(m, (3.1, 0.15, -1.75))
    p.lathe("Garrafa", lp.rgb(46, 160, 92), [(0.36, 0.0), (0.42, 0.14), (0.42, 1.1), (0.34, 1.44), (0.14, 1.74), (0.13, 1.88)], segments=9)
    p.lathe("GarrafaRotulo", YELLOW, [(0.435, 0.36), (0.435, 0.86)], segments=9)
    p.lathe("GarrafaTampa", RED, [(0.18, 1.84), (0.18, 2.04)], segments=8)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o monte de sacos roubados
# ---------------------------------------------------------------------------

def sack_down(p, label, tint, size, ink=None, segments=9, lean=0.0, foot=0.8):
    """Um saco cheio pousado: a barriga escorre no chão, o pescoço apertado, a boca franzida e a nota escapando. size = (largura, altura);
    foot = quanto do fundo assenta: o que está em cima dos outros tem o fundo redondo."""
    w, h = size[0] / 2, size[1]
    rows = [(0.0, foot, 0.0), (0.12 if foot > 0.6 else 0.17, 1.0 if foot > 0.6 else 0.88, 0.0), (0.34, 0.98, 0.1), (0.56, 0.74, 0.35), (0.7, 0.34, 0.7), (0.76, 0.17, 0.85), (0.84, 0.3, 0.95), (0.93, 0.4, 1.0)]
    body = Loft([(y * h, r * w, r * w * 0.94, lean * z, 0, 2.2) for y, r, z in rows])

    def lumpy(turn, y):
        return 0.05 * w * math.sin(math.radians(turn * 3 + 40)) * math.sin(math.pi * min(1.0, y / (0.7 * h)))

    def cloth(bm):
        ring = [[bm.verts.new(body.point(360 * (i + 0.5) / segments, y * h, lumpy(360 * (i + 0.5) / segments, y * h) + (0.06 * w * (-1) ** i if y > 0.9 else 0))) for i in range(segments)] for y, *_ in rows]
        for a, b in zip(ring, ring[1:]):
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((a[i], a[j], b[j], b[i]))
        for loop, y in ((ring[0], 0.0), (ring[-1], 0.84 * h)):
            c = bm.verts.new((lean * (0 if y == 0 else 0.95), y, 0))
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((loop[j], loop[i], c) if y == 0 else (loop[i], loop[j], c))
    p.put(label, tint, cloth)
    p.put(label, lp.rgb(186, 132, 70), lp.shape_torus, (lean * 0.85, 0.755 * h, 0), radius=0.19 * w, tube=0.08 * w, segments=8, tube_segments=3)
    p.put(label, BILL, shape_bill, (lean * 1.0 + 0.04, 0.99 * h, 0), (10, 16, -14), wide=0.62 * w, tall=0.42 * w, depth=0.07)
    if ink:
        def on(x, y, g=0.0):
            turn = -math.degrees(x / (0.94 * w))  # de frente (-Z), a direita de quem olha é o -X
            return p.where @ Vector(body.point(turn, y, g + lumpy(turn, y)))
        cifrao(p.m, label, ink, on, 0.36 * h, 0.2 * h, p.where @ Vector((0, 0.36 * h, 0)))


def monte_sacos():
    m = lp.Model("MonteSacos", limit=PILE_DRAWN, view=(0.4, 0.45, -1.4))
    for label in ("Monte1", "Monte2", "Monte3"):
        m.separate(label)
    tan, moss, lilac = lp.rgb(240, 200, 140), lp.rgb(196, 226, 178), lp.rgb(228, 196, 255)
    # 1: o saco gordo do meio e o que escapou dele
    sack_down(Pedaco(m, (-0.25, 0, -0.45), (0, 8, 0)), "Monte1", tan, (2.5, 2.6), lp.rgb(196, 84, 24), 10, 0.14)
    for x, z, yaw in ((1.35, -1.35, 24), (1.55, -1.15, 60)):
        m.add("Monte1", BILL, lp.shape_box, lp.place((x, 0.12 + 0.2 * (yaw > 50), z), (0, yaw, 0)), size=(0.86, 0.22, 0.48), bevel=0.06)
    # 2: um de cada lado, encostados nele
    sack_down(Pedaco(m, (-1.85, 0, 0.35), (0, 34, 5)), "Monte2", moss, (1.8, 2.2), lp.rgb(24, 122, 70), 9, -0.16)
    sack_down(Pedaco(m, (1.45, 0, 0.3), (0, -26, -5)), "Monte2", lilac, (2.0, 2.3), None, 9, 0.14)
    # 3: o de cima, o de trás e o que já nem coube em saco
    sack_down(Pedaco(m, (0.05, 1.3, 0.62), (5, -14, -7)), "Monte3", tan, (2.0, 2.2), None, 9, 0.12, foot=0.42)
    sack_down(Pedaco(m, (-0.15, 0, 1.4), (0, -78, 0)), "Monte3", lilac, (2.1, 2.2), None, 9, 0.5)
    gold = Pedaco(m, (0.95, 0, -1.75), (0, -12, 0))
    for x, y, yaw in ((-0.5, 0.17, 4), (0.42, 0.17, -5), (-0.02, 0.5, 6)):
        gold.put("Monte3", GOLD, lp.shape_prism, (x, y, 0), (0, yaw + 90, 0), outline=[(-0.42, -0.17), (0.42, -0.17), (0.32, 0.17), (-0.32, 0.17)], depth=0.72, plane="ZY", bevel=0.04)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o que cada um tem na mão quando descansa (o Hold do Corner da ficha): a origem é onde a mão segura
# ---------------------------------------------------------------------------

def notas_mao_leve():
    """O maço aberto que ele conta, de pé em cima da mão, de frente para o -Z."""
    m = lp.Model("NotasMaoLeve", limit=HAND_TRIS, view=(0.4, 0.3, -1.4))
    for k in range(5):
        where = lp.place((0, 0, 0.1 * (k - 2)), (0, 0, 10 * (k - 2))) @ lp.place((0, 0.56, 0))
        m.add("Nota", BILL, shape_bill, where, wide=1.25, tall=0.7, depth=0.08)
        if k in (0, 4):
            m.add("NotaFaixa", BILL_PALE, shape_bill, where, wide=0.42, tall=0.42, depth=0.1)
    m.pivot()
    return m


def leque_fumaca():
    """O leque de notas: abre para o +Y, de frente para o -Z."""
    m = lp.Model("LequeFumaca", limit=HAND_TRIS, view=(0.4, 0.3, -1.4))
    for k in range(7):
        where = lp.place((0, 0, 0.055 * (k - 3)), (0, 0, 23 * (k - 3))) @ lp.place((0, 0.86, 0))
        m.add("Nota", BILL, lp.shape_box, where, size=(0.52, 1.12, 0.06))
        m.add("NotaFaixa", BILL_PALE, lp.shape_box, where @ lp.place((0, 0.12, 0)), size=(0.3, 0.44, 0.1))
    m.sphere("NotaElastico", PINK, 0.15, (0, 0.24, 0), scale=(1, 1, 1.7), segments=7, rings=4)
    m.pivot()
    return m


def pizza_pantufa():
    """A fatia mordida, com o queijo escorrendo: a casca fica na mão e o bico aponta para o -Z."""
    m = lp.Model("PizzaPantufa", limit=HAND_TRIS, view=(1.0, 0.8, -1.2))
    dough, cheese, meat = lp.rgb(222, 150, 70), lp.rgb(255, 212, 92), lp.rgb(214, 62, 48)
    m.prism("Pizza", dough, [(-0.52, -0.1), (0.52, -0.1), (0.16, -1.02), (0.05, -0.9), (-0.06, -0.92), (-0.15, -1.04)], 0.1, (0, 0, 0))
    m.prism("PizzaQueijo", cheese, [(-0.46, -0.12), (0.46, -0.12), (0.14, -0.96), (0.05, -0.86), (-0.06, -0.88), (-0.13, -0.98)], 0.1, (0, 0.08, 0))
    m.tube("Pizza", dough, [(-0.56, 0.04, -0.06), (-0.28, 0.06, 0.05), (0.28, 0.06, 0.05), (0.56, 0.04, -0.06)], 0.14, segments=6, cap_rings=1)
    for x, z, down in ((0.36, -0.46, 0.34), (-0.27, -0.68, 0.24), (0.07, -0.93, 0.3)):
        m.add("PizzaQueijo", cheese, shape_cone, foot=[(x + 0.09, 0.12, z), (x - 0.05, 0.12, z + 0.09), (x - 0.05, 0.12, z - 0.09)], tip=(x, 0.1 - down, z))
    for x, z in ((0.17, -0.34), (-0.18, -0.42), (0.02, -0.7)):
        m.lathe("PizzaCalabresa", meat, [(0.14, 0.11), (0.12, 0.19)], (x, 0, z), segments=7)
    m.pivot()
    return m


def build():
    return [canto_mao_leve(), canto_fumaca(), canto_pantufa(), monte_sacos(), notas_mao_leve(), leque_fumaca(), pizza_pantufa()]


if __name__ == "__main__":
    lp.run(build)
