"""Itens das vitrines das lojas (fase 3, Task 18b; spec A.10): os 26 itens da lista fechada pelo dono, um modelo "Item" +
nome por item (interiors.ITEMS), no frame da âncora LootItem (shops._loot_items): a Pivot no meio do tampo do pedestal (o
ponto do LootSpot), o item flutuando interiors.ITEM_FLOAT acima dele, de pé no eixo Y que passa pela Pivot, a frente para
−Z (a âncora vira o item para a porta da loja). Todas as peças têm o rótulo Item: o Swaps junta tudo no Model Item, que a
Vida no mapa gira devagar (o atributo Spin). Cada item cabe na caixa de vidro do pedestal da raridade dele
(interiors.PEDESTAL e PEDESTAL_LENDARIO, case) mesmo girando, e fica perto da caixa dele em interiors.ITEMS (a versão em
blocos).

Estilo: brinquedo de desenho animado, gordinho e redondo, cores fortes e chapadas, para ler de longe em cima do pedestal.
Quanto mais raro, mais caprichado:
  Comum     simples e fofo: a coxinha no guardanapo, o pastel de queijo com o queijo escorrendo, o coco verde com canudo e
            guarda-chuvinha, o chinelo, o galão de gasolina, o pneu, o fone de ouvido, o celular e o anel de prata;
  Raro      um detalhe a mais: o pastel gigante na barquinha de papel com a borda de garfo e o vapor, a prancha com a faixa e
            a estrela, o pneu cromado com os raios e o anel azul aceso, o controle de videogame, o colar de pérolas no
            busto de veludo e o relógio de ouro;
  Épico     mais rico ainda: o garrafão de caldo de cana com a cana e o rótulo, a boia de flamingo, o motor turbo com as
            chamas, o notebook gamer com o teclado colorido aceso, a coroa com as pedras e o cetro com a esfera roxa acesa;
  Lendário  ouro de metal com o brilho dourado aceso, a coroinha flutuando em cima e as estrelinhas de brilho: o tacho de
            ouro cheio de moedas, o coco dourado, o galão dourado, o robô de ouro e o diamante gigante aceso.
Poucos triângulos: a malha guardada do mapa (R-A16c, até 300.000) está quase no teto, então os itens ficam bem abaixo do
limite de 1.200 cada.

Rodar: python3 avenida/art/blender/build_all.py Itens"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

import interiors  # noqa: E402

F = interiors.ITEM_FLOAT  # o fundo do item, acima do tampo do pedestal
LABEL = "Item"  # o rótulo de todas as peças: o Model que gira
VIEW = (0.9, 0.55, -1.5)  # a prévia: da frente, um pouco de lado e de cima

WHITE = lp.rgb(250, 250, 250)
CREAM = lp.rgb(255, 230, 176)
INK = lp.rgb(30, 30, 40)
DARK = lp.rgb(44, 44, 52)
GREY = lp.rgb(150, 156, 170)
SILVER = lp.rgb(214, 220, 232)
CHROME = lp.rgb(226, 230, 240)
RED = lp.rgb(226, 52, 46)
ORANGE = lp.rgb(255, 142, 48)
YELLOW = lp.rgb(255, 214, 60)
GREEN = lp.rgb(96, 182, 72)
LIME = lp.rgb(170, 230, 60)
CYAN = lp.rgb(60, 220, 255)
BLUE = lp.rgb(60, 150, 255)
NAVY = lp.rgb(30, 50, 110)
PINK = lp.rgb(255, 104, 176)
PURPLE = lp.rgb(178, 84, 255)
VELVET = lp.rgb(110, 40, 150)
GOLD = lp.rgb(255, 196, 58)  # o ouro de metal
GOLD_GLOW = lp.rgb(255, 208, 80)  # o brilho dourado aceso (Neon)
GEM_RED = lp.rgb(255, 60, 80)
METAL = "Metal"
NEON = "Neon"


def spec(item):
    return interiors.ITEMS[item]


class Draw:
    """Um item: o Model do lowpoly com todas as peças no rótulo Item (spin: o eixo Y da Pivot) e o frame T (uma matriz) que
    vale para tudo o que se desenha depois (o chinelo inclinado, a tampa do notebook)."""

    def __init__(self, item, sharp=lp.ORGANIC_ANGLE):
        self.item = item
        self.m = lp.Model("Item" + item, limit=lp.ITEM_TRIS, view=VIEW, sharp=sharp)
        point, axis = interiors.ITEM_SPIN[LABEL]
        self.m.spin(LABEL, point, axis)
        self.T = Matrix.Identity(4)

    def add(self, color, builder, matrix, material="", **kw):
        self.m.add(LABEL, color, builder, self.T @ matrix, material, **kw)

    def box(self, color, size, pos=(0, 0, 0), rot=(0, 0, 0), r=0.0, material=""):
        r = min(r, 0.45 * min(size))
        self.add(color, lp.shape_box, lp.place(pos, rot), material, size=size, bevel=r, segments=1)

    def cyl(self, color, length, radius, pos=(0, 0, 0), rot=(0, 0, 0), axis="Y", radius2=None, seg=10, material=""):
        self.add(color, lp.shape_cylinder, lp.place(pos, rot), material, length=length, radius=radius, radius2=radius2,
                 segments=seg, axis=axis)

    def sphere(self, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), seg=8, rings=5, material=""):
        self.add(color, lp.shape_sphere, lp.place(pos, rot), material, radius=radius, segments=seg, rings=rings, scale=scale)

    def lathe(self, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=10, material=""):
        self.add(color, lp.shape_lathe, lp.place(pos, rot, scale), material, profile=profile, segments=seg)

    def prism(self, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XY", material=""):
        self.add(color, lp.shape_prism, lp.place(pos, rot), material, outline=outline, depth=depth, plane=plane)

    def slab(self, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XY", bevel=0.0, seg=1, material=""):
        self.add(color, lp.shape_slab, lp.place(pos, rot), material, outline=outline, depth=depth, plane=plane, bevel=bevel,
                 segments=seg)

    def torus(self, color, radius, tube, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, tseg=5, material=""):
        self.add(color, lp.shape_torus, lp.place(pos, rot, scale), material, radius=radius, tube=tube, segments=seg,
                 tube_segments=tseg)

    def blob(self, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), sub=1, material=""):
        self.m.add(LABEL, color, lp.shape_blob, None, material, radius=radius, subdivisions=sub, scale=scale,
                   where=self.T @ lp.place(pos, rot))

    def sweep(self, color, points, radius, seg=6, material=""):
        pts = [tuple(self.T @ Vector(p)) for p in points]
        self.m.add(LABEL, color, lp.shape_sweep, None, material, points=pts, radius=radius, segments=seg, caps=True)

    def loop(self, color, points, radius, normal=(0, 0, 1), seg=4, material=""):
        """Tubo fechado em volta de um laço plano (a moldura acesa da tela)."""
        pts = [tuple(self.T @ Vector(p)) for p in points]
        n = tuple(self.T.to_3x3() @ Vector(normal))
        self.m.add(LABEL, color, lp.shape_loop, None, material, points=pts, radius=radius, normal=n, segments=seg)

    def cone(self, color, r, y0, y1, pos=(0, 0, 0), rot=(0, 0, 0), seg=6, material=""):
        """Cone de pé (a base em y0, a ponta em y1, no frame pos/rot)."""
        self.lathe(color, [(0.0, y0), (r, y0), (0.0, y1)], pos=pos, rot=rot, seg=seg, material=material)

    def gem(self, color, r, h, pos, rot=(0, 0, 0), seg=4, material=NEON):
        """Pedrinha lapidada: dois cones colados pela base (um octaedro com seg = 4)."""
        self.lathe(color, [(0.0, -h / 2), (r, 0.0), (0.0, h / 2)], pos=pos, rot=rot, seg=seg, material=material)

    def sparkle(self, pos, size=0.42, color=GOLD_GLOW):
        """Estrelinha de brilho de 4 pontas: dois losangos finos cruzados, acesos."""
        self.gem(color, size * 0.2, 2 * size, pos)
        self.gem(color, size * 0.2, 1.5 * size, pos, rot=(0, 0, 90))

    def crown(self, y, r=0.5, h=0.62, tilt=-10.0):
        """A coroinha do Lendário flutuando em cima do item: a faixa de ouro, as 5 pontas, as bolinhas acesas e a pedra
        vermelha na frente (inclinada um pouco para a frente)."""
        frame = self.T
        self.T = frame @ Matrix.Translation((0.0, y, 0.0)) @ Matrix.Rotation(math.radians(tilt), 4, "X")
        band = 0.42 * h
        self.cyl(GOLD, band, r, pos=(0, band / 2, 0), seg=10, material=METAL)
        for i in range(5):
            a = 2 * math.pi * i / 5
            px, pz = 0.8 * r * math.sin(a), -0.8 * r * math.cos(a)
            self.cone(GOLD, 0.2 * r, band - 0.05, h, pos=(px, 0, pz), seg=4, material=METAL)
            self.gem(GOLD_GLOW, 0.09, 0.18, (px, h + 0.04, pz))
        self.gem(GEM_RED, 0.12, 0.24, (0, band / 2, -r - 0.02), rot=(90, 0, 0))
        self.T = frame

    def done(self):
        self.m.pivot()
        return self.m


def arc(r, k, n, a0=0.0, a1=math.pi):
    """Pontos (x, y) de um arco de elipse (raio r em x, k·r em y), de a0 a a1."""
    return [(r * math.cos(a0 + (a1 - a0) * i / n), k * r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def star(r_out, r_in, n=5, rot=0.0):
    return [((r_out if i % 2 == 0 else r_in) * math.sin(rot + math.pi * i / n),
             (r_out if i % 2 == 0 else r_in) * math.cos(rot + math.pi * i / n)) for i in range(2 * n)]


# ---------------------------------------------------------------------------
# Pastelaria
# ---------------------------------------------------------------------------

def coxinha():
    """A coxinha dourada em gota, no guardanapo branco, com o brilho de desenho animado."""
    d = Draw("Coxinha")
    body = lp.rgb(*spec("Coxinha")["color"])
    d.cyl(WHITE, 0.1, 1.15, pos=(0, F + 0.05, 0), seg=10)
    d.lathe(body, [(0.0, F + 0.06), (0.8, F + 0.12), (1.15, F + 0.6), (1.1, F + 1.25), (0.75, F + 1.95), (0.32, F + 2.6),
                   (0.0, F + 2.85)], seg=10)
    d.sphere(CREAM, 0.22, pos=(-0.43, F + 1.35, -0.92), rot=(0, 25, 0), scale=(0.9, 1.7, 0.45), seg=6, rings=4)
    return d.done()


def _pastel(d, color, rim, r, k, depth, at, tilt, bevel, rim_r=(0.12, 0.12), n=8, bubbles=()):
    """Um pastel de meia-lua, fofinho, com a borda de garfo (rim) em volta do arco e as bolhas de fritura (bubbles: (x, y,
    raio) na face da frente): de pé na boca reta, deitado tilt graus para trás, com o meio da boca em `at`. Deixa o frame
    do pastel em d.T (o queijo se desenha nele); quem chama volta o d.T."""
    d.T = Matrix.Translation(at) @ Matrix.Rotation(math.radians(tilt), 4, "X")
    d.slab(color, arc(r, k, n), depth, plane="XY", bevel=bevel, seg=2)
    pts = [(x, y, 0.0) for x, y in arc(r - 0.04, k, 2 * n)][1:-1]
    d.sweep(rim, pts, [rim_r[i % 2] for i in range(len(pts))], seg=4)
    for x, y, b in bubbles:
        d.blob(rim, b, pos=(x, y, -depth / 2 + 0.03), scale=(1.0, 0.8, 0.45))


def pastel_queijo():
    """O pastel de queijo deitado para trás (a face e a borda de garfo para a frente), com o queijo derretido saindo por
    cima e escorrendo na frente."""
    d = Draw("PastelQueijo")
    body = lp.rgb(*spec("PastelQueijo")["color"])
    _pastel(d, body, lp.rgb(255, 222, 140), 1.5, 1.05, 0.78, (0.0, F + 0.2, -0.38), 28.0, 0.24)
    cheese = YELLOW
    d.sphere(cheese, 0.4, pos=(-0.5, 1.4, -0.08), scale=(1.35, 0.7, 1.25), seg=8, rings=4)
    d.sweep(cheese, [(-0.62, 1.38, -0.42), (-0.7, 1.0, -0.47), (-0.66, 0.72, -0.46)], [0.13, 0.1, 0.13], seg=5)
    d.T = Matrix.Identity(4)
    return d.done()


def pastel_gigante():
    """O pastel gigante, mais escuro de fritura, na barquinha de papel listrada, com a borda de garfo e o vapor."""
    d = Draw("PastelGigante")
    body = lp.rgb(*spec("PastelGigante")["color"])
    d.prism(RED, [(-1.35, 0.0), (1.35, 0.0), (1.62, 0.5), (-1.62, 0.5)], 1.3, pos=(0, F, 0))
    for x in (-0.7, 0.7):
        stripe = [(x - 0.22, 0.0), (x + 0.22, 0.0), (x * 1.18 + 0.24, 0.5), (x * 1.18 - 0.24, 0.5)]
        d.prism(WHITE, stripe, 1.34, pos=(0, F, 0))
    _pastel(d, body, lp.rgb(250, 200, 110), 1.55, 1.08, 1.05, (0.0, F + 0.3, -0.2), 14.0, 0.3, rim_r=(0.12, 0.2), n=9,
            bubbles=((0.55, 0.55, 0.16), (-0.35, 0.85, 0.13), (0.15, 1.2, 0.11)))
    d.T = Matrix.Identity(4)
    for x, y, r in ((-0.3, F + 2.48, 0.3), (0.12, F + 2.6, 0.34), (-0.05, F + 2.95, 0.24)):
        d.sphere(WHITE, r, pos=(x, y, 0.1), scale=(1.0, 0.9, 0.8), seg=7, rings=4)  # a nuvenzinha de vapor
    return d.done()


def caldo_cana():
    """O garrafão de caldo de cana: o suco verde embaixo do vidro clarinho, a tampa vermelha, a alça, o rótulo amarelo com
    a rodela de limão e a cana encostada com as folhas."""
    d = Draw("CaldoCana")
    juice = lp.rgb(*spec("CaldoCana")["color"])
    glass = lp.rgb(206, 242, 214)
    d.lathe(juice, [(0.0, F), (1.0, F), (1.2, F + 0.25), (1.25, F + 1.2), (1.2, F + 2.1), (0.0, F + 2.1)], seg=10)
    d.lathe(glass, [(0.0, F + 2.08), (1.2, F + 2.08), (0.85, F + 2.8), (0.45, F + 3.2), (0.42, F + 3.45), (0.0, F + 3.45)],
            seg=10)
    d.cyl(RED, 0.36, 0.5, pos=(0, F + 3.58, 0), seg=10)
    d.sweep(glass, [(0.9, F + 2.6, 0.0), (1.42, F + 2.45, 0.0), (1.48, F + 1.7, 0.0), (1.18, F + 1.4, 0.0)], 0.13, seg=5)
    d.cyl(YELLOW, 0.75, 1.28, pos=(0, F + 1.05, 0), seg=10)
    d.cyl(LIME, 0.1, 0.36, pos=(0, F + 1.05, -1.3), axis="Z", seg=8)
    d.cyl(WHITE, 0.12, 0.2, pos=(0, F + 1.05, -1.3), axis="Z", seg=6)
    cane, node = lp.rgb(190, 205, 90), lp.rgb(120, 150, 60)
    a, b = Vector((-1.15, F + 0.1, -0.55)), Vector((-0.55, F + 3.95, -0.95))
    d.sweep(cane, [tuple(a), tuple(b)], 0.16, seg=6)
    for t in (0.3, 0.62):
        p = a.lerp(b, t)
        tilt = math.degrees(math.atan2((b - a).x, (b - a).y))
        d.cyl(node, 0.1, 0.2, pos=tuple(p), rot=(math.degrees(math.atan2(-(b - a).z, (b - a).y)), 0, -tilt), seg=6)
    leaf = lp.rgb(84, 176, 66)
    for side in (-1, 1):
        d.prism(leaf, [(0.0, 0.0), (0.16, 0.25), (0.0, 0.85), (-0.1, 0.2)], 0.06, pos=tuple(b),
                rot=(0, 90 * side, 35 * side), plane="XY")
    return d.done()


def tacho_ouro():
    """O tacho de ouro cheio de moedas acesas, com as duas alças, a coroinha flutuando e as estrelinhas."""
    d = Draw("TachoOuro")
    d.lathe(GOLD, [(0.0, F), (1.0, F), (1.45, F + 0.6), (1.62, F + 1.1), (1.5, F + 1.18), (0.0, F + 1.18)], seg=10,
            material=METAL)
    d.blob(lp.rgb(255, 222, 110), 1.42, pos=(0, F + 1.15, 0), scale=(1.0, 0.42, 1.0), sub=2, material=METAL)
    for x, y, z, rx, rz in ((-0.4, 1.68, -0.5, 60, 15), (0.45, 1.62, -0.35, 70, -20), (0.05, 1.78, 0.15, 25, 5),
                            (-0.55, 1.55, 0.6, 40, 30)):
        d.cyl(GOLD_GLOW, 0.09, 0.3, pos=(x, F + y, z), rot=(rx, 0, rz), seg=8, material=NEON)
    for s in (-1, 1):
        d.sweep(GOLD, [(1.48 * s, F + 0.95, -0.35), (1.86 * s, F + 1.02, -0.22), (1.86 * s, F + 1.02, 0.22),
                       (1.48 * s, F + 0.95, 0.35)], 0.1, seg=4, material=METAL)
    d.crown(F + 2.35, r=0.55)
    for p in ((-1.35, F + 2.4, -0.4), (1.25, F + 2.95, 0.2), (0.5, F + 3.55, -0.75)):
        d.sparkle(p)
    return d.done()


# ---------------------------------------------------------------------------
# Quiosque
# ---------------------------------------------------------------------------

def coco():
    """O coco verde aberto em cima, com o canudo rosa dobrado e o guarda-chuvinha amarelo."""
    d = Draw("Coco")
    shell = lp.rgb(*spec("Coco")["color"])
    d.sphere(shell, 1.2, pos=(0, F + 1.15, 0), scale=(1.0, 0.95, 1.0), seg=10, rings=7)
    d.cyl(WHITE, 0.14, 0.62, pos=(0, F + 2.2, 0), seg=10)
    d.sweep(PINK, [(0.15, F + 1.9, 0.05), (0.25, F + 2.95, 0.05), (0.62, F + 3.25, 0.05)], 0.09, seg=5)
    d.sweep(WHITE, [(-0.3, F + 2.0, 0.1), (-0.48, F + 2.9, 0.2)], 0.04, seg=4)
    d.cone(YELLOW, 0.6, 0.0, 0.32, pos=(-0.48, F + 2.88, 0.2), rot=(10, 0, 12), seg=8)
    return d.done()


def chinelo():
    """O chinelo de dedo em pé, inclinado para trás: a sola azul, a palmilha branca e as tiras amarelas na frente."""
    d = Draw("Chinelo")
    sole = lp.rgb(*spec("Chinelo")["color"])
    strap = lp.rgb(*spec("Chinelo")["front"])
    right = [(0.45, 0.0), (0.6, 0.15), (0.62, 0.6), (0.5, 1.3), (0.6, 2.0), (0.72, 2.6), (0.6, 3.0), (0.3, 3.2)]
    outline = right + [(-x, y) for x, y in reversed(right)]
    d.T = Matrix.Translation((0.0, F, -0.42)) @ Matrix.Rotation(math.radians(12), 4, "X")
    d.slab(sole, outline, 0.3, pos=(0, 0, 0.15), bevel=0.08, seg=1)
    d.prism(WHITE, [(x * 0.9, 0.12 + y * 0.93) for x, y in outline], 0.1, pos=(0, 0, -0.04))
    for s in (-1, 1):
        d.sweep(strap, [(0.0, 2.55, -0.1), (0.3 * s, 2.15, -0.42), (0.5 * s, 1.75, -0.38), (0.6 * s, 1.45, -0.1)], 0.11,
                seg=5)
    d.T = Matrix.Identity(4)
    return d.done()


def prancha():
    """A prancha de surfe em pé: a faixa branca no meio e a estrela rosa (as duas saem dos dois lados) e a quilha."""
    d = Draw("Prancha")
    board = lp.rgb(*spec("Prancha")["color"])
    right = [(0.25, 0.0), (0.6, 0.15), (0.82, 0.8), (0.9, 1.8), (0.82, 2.8), (0.55, 3.7), (0.2, 4.25)]
    outline = right + [(0.0, 4.42)] + [(-x, y) for x, y in reversed(right)]
    d.slab(board, outline, 0.34, pos=(0, F, 0), bevel=0.12, seg=2)
    d.prism(WHITE, lp.rounded_outline([(-0.13, 0.35), (0.13, 0.35), (0.13, 3.9), (-0.13, 3.9)], 0.12, steps=2), 0.4,
            pos=(0, F, 0))
    d.prism(PINK, star(0.42, 0.19), 0.42, pos=(0, F + 2.55, 0))
    d.prism(lp.rgb(20, 140, 140), [(0.17, 0.2), (0.6, 0.28), (0.17, 0.95)], 0.08, pos=(0, F, 0), plane="ZY")
    return d.done()


def boia_flamingo():
    """A boia de flamingo: a rosca rosa, o pescoço em S com a cabeça olhando para a frente, o bico, os olhos, as asas e o
    rabinho."""
    d = Draw("BoiaFlamingo")
    pink = lp.rgb(*spec("BoiaFlamingo")["color"])
    light = lp.rgb(255, 176, 210)
    d.torus(pink, 1.0, 0.48, pos=(0, F + 0.48, 0), seg=12, tseg=6)
    d.sweep(pink, [(0, F + 0.6, -0.92), (0, F + 1.4, -1.08), (0, F + 2.2, -0.82), (0, F + 2.8, -0.55), (0, F + 3.08, -0.72)],
            [0.3, 0.26, 0.22, 0.2, 0.2], seg=6)
    d.sphere(pink, 0.38, pos=(0, F + 3.12, -0.82), seg=8, rings=5)
    d.cyl(lp.rgb(255, 238, 210), 0.42, 0.16, pos=(0, F + 3.02, -1.22), rot=(18, 0, 0), axis="Z", radius2=0.1, seg=6)
    d.cyl(INK, 0.22, 0.1, pos=(0, F + 2.95, -1.5), rot=(18, 0, 0), axis="Z", radius2=0.03, seg=6)
    for s in (-1, 1):
        d.sphere(INK, 0.075, pos=(0.27 * s, F + 3.24, -1.0), seg=6, rings=3)
        d.sphere(light, 0.45, pos=(1.32 * s, F + 0.82, 0.1), rot=(0, 0, -20 * s), scale=(0.35, 0.65, 1.2), seg=6, rings=4)
    d.cone(light, 0.28, 0.0, 0.6, pos=(0, F + 0.7, 1.25), rot=(-55, 0, 0), seg=6)
    return d.done()


def coco_dourado():
    """O coco de ouro aberto em cima (o miolo dourado aceso), com o canudo rosa dobrado e o guarda-chuvinha dourado aceso
    (um coco de beber, como o verde), a coroinha flutuando e as estrelinhas."""
    d = Draw("CocoDourado")
    d.sphere(GOLD, 1.3, pos=(0, F + 1.3, 0), scale=(1.0, 1.0, 1.0), seg=10, rings=7, material=METAL)
    d.cyl(GOLD_GLOW, 0.14, 0.72, pos=(0, F + 2.46, 0), seg=10, material=NEON)
    d.sweep(PINK, [(0.25, F + 2.2, 0.1), (0.35, F + 2.95, 0.1), (0.8, F + 3.2, 0.1)], 0.1, seg=5)
    d.sweep(WHITE, [(-0.3, F + 2.3, 0.1), (-0.72, F + 2.95, 0.15)], 0.04, seg=4)
    d.cone(GOLD_GLOW, 0.55, 0.0, 0.3, pos=(-0.74, F + 2.93, 0.15), rot=(10, 0, 25), seg=8, material=NEON)
    d.crown(F + 3.45, r=0.5)
    for p in ((-1.45, F + 1.7, -0.5), (1.35, F + 1.3, -0.65), (1.0, F + 3.7, 0.3)):
        d.sparkle(p)
    return d.done()


# ---------------------------------------------------------------------------
# Posto
# ---------------------------------------------------------------------------

def _galao(d, body, emblem, size, material=""):
    """O galão de gasolina: o corpo arredondado, o X em relevo na frente (emblem) e atrás, a alça de 3 furos em cima e o
    bico com a tampa no canto."""
    w, h, t = size
    yc = F + h / 2
    d.box(body, (w, h, t), pos=(0, yc, 0), r=0.24, material=material)
    ang = math.degrees(math.atan2(w * 0.8, h * 0.8))
    for side, color, mat in ((-1, emblem, NEON if material == METAL else ""), (1, body, material)):
        for s in (-1, 1):
            d.box(color, (0.22, math.hypot(w, h) * 0.72, 0.08), pos=(0, yc, side * (t / 2 + 0.02)), rot=(0, 0, s * ang),
                  material=mat)
    top = F + h
    handle = [(-w * 0.38, top - 0.05, 0.0), (-w * 0.3, top + 0.42, 0.0), (w * 0.05, top + 0.42, 0.0), (w * 0.12, top - 0.05, 0.0)]
    d.sweep(body, handle, 0.12, seg=5, material=material)
    d.cyl(DARK, 0.5, 0.18, pos=(w * 0.32, top + 0.12, 0.0), rot=(0, 0, -25), seg=8)
    d.cyl(INK, 0.14, 0.23, pos=(w * 0.32 + 0.12, top + 0.38, 0.0), rot=(0, 0, -25), seg=8)


def galao():
    """O galão vermelho de gasolina com o X amarelo na frente."""
    d = Draw("Galao")
    _galao(d, lp.rgb(*spec("Galao")["color"]), lp.rgb(*spec("Galao")["front"]), (2.0, 2.4, 1.1))
    return d.done()


def _tire(d, R, tube, y, thick=1.15, seg=14, tseg=6):
    d.torus(DARK, R, tube, pos=(0, y, 0), rot=(90, 0, 0), scale=(1.0, thick, 1.0), seg=seg, tseg=tseg)


def pneu():
    """O pneu em pé com a calota cinza e o miolo claro."""
    d = Draw("Pneu")
    y = F + 1.57
    _tire(d, 1.05, 0.52, y)
    d.cyl(GREY, 0.75, 0.62, pos=(0, y, 0), axis="Z", seg=10)
    d.cyl(lp.rgb(222, 226, 234), 0.85, 0.28, pos=(0, y, 0), axis="Z", seg=8)
    return d.done()


def pneu_cromado():
    """O pneu cromado: o aro de metal com 5 raios na frente, o anel azul aceso em volta do aro e o miolo."""
    d = Draw("PneuCromado")
    y = F + 1.62
    _tire(d, 1.08, 0.52, y, thick=1.2, seg=12)
    d.cyl(CHROME, 0.72, 0.72, pos=(0, y, 0), axis="Z", seg=12, material=METAL)
    for i in range(5):
        a = 72 * i
        r = 0.4
        d.box(CHROME, (0.2, 0.62, 0.14), pos=(r * math.sin(math.radians(a)), y + r * math.cos(math.radians(a)), -0.4),
              rot=(0, 0, -a), material=METAL)
    d.torus(BLUE, 0.76, 0.06, pos=(0, y, -0.38), rot=(90, 0, 0), seg=12, tseg=3, material=NEON)
    d.cyl(DARK, 0.9, 0.18, pos=(0, y, 0), axis="Z", seg=8)
    return d.done()


def motor_turbo():
    """O motor turbo: o bloco de metal, o cabeçote vermelho, o filtro de ar azul, o caracol do turbo cromado com o cano até
    o filtro, a polia na frente e os dois escapes do lado com as chamas acesas."""
    d = Draw("MotorTurbo")
    block = lp.rgb(*spec("MotorTurbo")["color"])
    d.box(DARK, (1.7, 0.3, 1.2), pos=(0, F + 0.15, 0))
    d.box(block, (2.0, 1.3, 1.5), pos=(0, F + 0.95, 0), r=0.15, material=METAL)
    d.box(RED, (1.9, 0.5, 1.25), pos=(0, F + 1.85, 0), r=0.12)
    d.cyl(BLUE, 0.36, 0.6, pos=(0, F + 2.3, 0), seg=12)
    d.cyl(CHROME, 0.08, 0.64, pos=(0, F + 2.5, 0), seg=12, material=METAL)
    d.torus(CHROME, 0.36, 0.22, pos=(1.2, F + 1.0, -0.15), rot=(0, 0, 90), seg=10, tseg=5, material=METAL)
    d.sweep(CHROME, [(1.25, F + 1.3, -0.15), (1.2, F + 2.0, -0.1), (0.62, F + 2.3, 0.0)], 0.11, seg=5, material=METAL)
    d.cyl(INK, 0.2, 0.36, pos=(0, F + 0.95, -0.82), axis="Z", seg=8)
    d.cyl(CHROME, 0.26, 0.14, pos=(0, F + 0.95, -0.82), axis="Z", seg=6, material=METAL)
    for z in (-0.35, 0.35):
        d.cyl(CHROME, 0.55, 0.12, pos=(-1.05, F + 1.55, z), rot=(0, 0, 35), seg=6, material=METAL)
        d.lathe(ORANGE, [(0.0, 0.0), (0.24, 0.18), (0.14, 0.5), (0.0, 0.8)], pos=(-1.22, F + 1.8, z), rot=(0, 0, 35), seg=6,
                material=NEON)
        d.lathe(YELLOW, [(0.0, 0.0), (0.12, 0.12), (0.0, 0.45)], pos=(-1.24, F + 1.84, z), rot=(0, 0, 35), seg=5,
                material=NEON)
    return d.done()


def galao_dourado():
    """O galão de ouro com o X aceso na frente, a coroinha e as estrelinhas."""
    d = Draw("GalaoDourado")
    _galao(d, GOLD, lp.rgb(*spec("GalaoDourado")["front"]), (2.3, 2.7, 1.3), material=METAL)
    d.crown(F + 3.3, r=0.5)
    for p in ((-1.35, F + 2.9, -0.5), (1.3, F + 1.2, -0.7), (1.1, F + 3.75, 0.2)):
        d.sparkle(p)
    return d.done()


# ---------------------------------------------------------------------------
# Eletrônicos
# ---------------------------------------------------------------------------

def fone():
    """O fone de ouvido rosa: o arco, as conchas com as almofadas escuras e a luz azul do lado de fora."""
    d = Draw("Fone")
    pink = lp.rgb(*spec("Fone")["color"])
    yc = F + 1.35
    d.sweep(pink, [(1.15 * math.cos(a), yc + 1.15 * math.sin(a), 0.0) for a in (0.15, 0.7, 1.25, 1.89, 2.44, 2.99)], 0.15,
            seg=6)
    for s in (-1, 1):
        d.cyl(pink, 0.45, 0.62, pos=(1.2 * s, F + 0.85, 0), axis="X", seg=10)
        d.cyl(DARK, 0.2, 0.55, pos=(0.92 * s, F + 0.85, 0), axis="X", seg=10)
        d.cyl(CYAN, 0.06, 0.24, pos=(1.43 * s, F + 0.85, 0), axis="X", seg=6, material=NEON)
    return d.done()


def celular():
    """O celular em pé: o corpo escuro arredondado, a tela acesa e os ícones coloridos."""
    d = Draw("Celular")
    body = lp.rgb(*spec("Celular")["color"])
    screen = lp.rgb(*spec("Celular")["front"])
    w, h = 1.7, 3.2
    outline = lp.rounded_outline([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], 0.32, steps=2)
    d.slab(body, outline, 0.3, pos=(0, F, 0), bevel=0.08, seg=1)
    sw, sh = 1.44, 2.86
    d.prism(screen, lp.rounded_outline([(-sw / 2, 0), (sw / 2, 0), (sw / 2, sh), (-sw / 2, sh)], 0.2, steps=1), 0.05,
            pos=(0, F + 0.17, -0.16), material=NEON)
    d.box(INK, (0.42, 0.1, 0.05), pos=(0, F + 2.9, -0.19))
    for k, color in enumerate((PINK, YELLOW, lp.rgb(80, 220, 110), PINK, YELLOW, lp.rgb(80, 220, 110))):
        col, row = k % 2, k // 2
        d.box(color, (0.4, 0.4, 0.05), pos=(-0.3 + 0.6 * col, F + 2.35 - 0.62 * row, -0.2), r=0.0, material=NEON)
    return d.done()


def videogame():
    """O controle de videogame de frente: o corpo roxo-escuro com as pegas, a cruz, os 4 botões coloridos, as 2
    alavancas e a luz roxa no meio."""
    d = Draw("Videogame")
    body = lp.rgb(*spec("Videogame")["color"])
    outline = [(1.0, 1.65), (-1.0, 1.65), (-1.35, 1.45), (-1.48, 1.0), (-1.45, 0.45), (-1.25, 0.02), (-0.92, 0.05),
               (-0.7, 0.45), (-0.4, 0.62), (0.4, 0.62), (0.7, 0.45), (0.92, 0.05), (1.25, 0.02), (1.45, 0.45),
               (1.48, 1.0), (1.35, 1.45)]
    outline = list(reversed(outline))
    y0 = F + 0.05
    d.slab(body, outline, 0.75, pos=(0, y0, 0), bevel=0.16, seg=1)
    cross = [(0.1, 0.3), (0.1, 0.1), (0.3, 0.1), (0.3, -0.1), (0.1, -0.1), (0.1, -0.3), (-0.1, -0.3), (-0.1, -0.1),
             (-0.3, -0.1), (-0.3, 0.1), (-0.1, 0.1), (-0.1, 0.3)]
    d.prism(INK, [(x, y) for x, y in reversed(cross)], 0.12, pos=(-0.78, y0 + 1.05, -0.4))
    for (bx, by), color in (((0.78, 1.3), YELLOW), ((1.03, 1.05), RED), ((0.78, 0.8), lp.rgb(*spec("Videogame")["front"])),
                            ((0.53, 1.05), BLUE)):
        d.cyl(color, 0.14, 0.13, pos=(bx, y0 + by, -0.4), axis="Z", seg=6)
    for x in (-0.38, 0.38):
        d.cyl(INK, 0.24, 0.17, pos=(x, y0 + 0.92, -0.45), axis="Z", seg=8)
    d.box(PURPLE, (0.5, 0.12, 0.05), pos=(0, y0 + 1.38, -0.39), material=NEON)
    return d.done()


def notebook_gamer():
    """O notebook gamer aberto: a base escura com o teclado de 3 linhas acesas (ciano, roxa e verde), o touchpad e a
    barra de luz rosa na frente; a tampa inclinada com a tela azul acesa, a estrela do jogo, a moldura roxa acesa e o
    logo verde atrás."""
    d = Draw("NotebookGamer")
    body = lp.rgb(*spec("NotebookGamer")["color"])
    bar = lp.rgb(*spec("NotebookGamer")["front"])
    w, depth = 2.6, 1.6
    zf, zh = -1.05, 0.55  # a frente da base e a dobradiça
    d.box(body, (w, 0.18, depth), pos=(0, F + 0.09, (zf + zh) / 2), r=0.06)
    for k, color in enumerate((CYAN, PURPLE, lp.rgb(80, 220, 110))):
        d.box(color, (2.1, 0.04, 0.2), pos=(0, F + 0.19, 0.3 - 0.26 * k), material=NEON)
    d.box(lp.rgb(70, 72, 90), (0.8, 0.03, 0.38), pos=(0, F + 0.19, -0.7))
    d.box(bar, (2.2, 0.06, 0.05), pos=(0, F + 0.1, zf - 0.01), material=NEON)
    tilt = 15.0
    d.T = Matrix.Translation((0.0, F + 0.18, zh)) @ Matrix.Rotation(math.radians(tilt), 4, "X")
    d.box(body, (w, 1.7, 0.12), pos=(0, 0.85, 0.06), r=0.05)
    d.box(lp.rgb(90, 110, 255), (2.3, 1.42, 0.03), pos=(0, 0.88, -0.015), material=NEON)
    d.prism(YELLOW, star(0.3, 0.13), 0.03, pos=(0.0, 0.9, -0.035), material=NEON)
    d.loop(PURPLE, [(-1.2, 0.12, -0.02), (1.2, 0.12, -0.02), (1.2, 1.63, -0.02), (-1.2, 1.63, -0.02)], 0.035, seg=3,
           material=NEON)
    d.prism(lp.rgb(80, 220, 110), [(0.0, 0.25), (0.22, -0.15), (-0.22, -0.15)], 0.03, pos=(0, 0.95, 0.135), material=NEON)
    d.T = Matrix.Identity(4)
    return d.done()


def robo_ouro():
    """O robô de ouro: as pernas e os pés, o corpo com o painel aceso, um braço acenando, a cabeça com os olhos e a boca
    acesos, a coroinha na cabeça e as estrelinhas."""
    d = Draw("RoboOuro")
    eyes = lp.rgb(*spec("RoboOuro")["front"])
    for s in (-1, 1):
        d.cyl(GOLD, 0.75, 0.2, pos=(0.35 * s, F + 0.5, 0), seg=6, material=METAL)
        d.sphere(GOLD, 0.3, pos=(0.38 * s, F + 0.14, -0.08), scale=(1.0, 0.55, 1.35), seg=6, rings=3, material=METAL)
    d.box(GOLD, (1.5, 1.3, 1.05), pos=(0, F + 1.5, 0), r=0.25, material=METAL)
    d.box(eyes, (0.62, 0.42, 0.06), pos=(0, F + 1.55, -0.53), material=NEON)
    d.sweep(GOLD, [(-0.72, F + 1.85, 0.0), (-1.02, F + 1.45, 0.0), (-1.1, F + 1.0, -0.1)], 0.15, seg=5, material=METAL)
    d.sweep(GOLD, [(0.72, F + 1.85, 0.0), (1.08, F + 2.2, -0.05), (1.18, F + 2.72, -0.1)], 0.15, seg=5, material=METAL)
    d.sphere(GOLD, 0.22, pos=(-1.12, F + 0.88, -0.12), seg=6, rings=3, material=METAL)
    d.sphere(GOLD, 0.22, pos=(1.2, F + 2.86, -0.12), seg=6, rings=3, material=METAL)
    d.cyl(DARK, 0.25, 0.22, pos=(0, F + 2.25, 0), seg=8)
    d.box(GOLD, (1.3, 1.0, 1.0), pos=(0, F + 2.85, 0), r=0.28, material=METAL)
    for s in (-1, 1):
        d.cyl(eyes, 0.1, 0.17, pos=(0.3 * s, F + 2.92, -0.5), axis="Z", seg=8, material=NEON)
    d.box(eyes, (0.5, 0.08, 0.05), pos=(0, F + 2.6, -0.51), material=NEON)
    d.crown(F + 3.33, r=0.45, h=0.55, tilt=-6.0)
    for p in ((-1.4, F + 2.6, -0.55), (1.45, F + 1.4, -0.5), (-0.95, F + 3.75, 0.3)):
        d.sparkle(p)
    return d.done()


# ---------------------------------------------------------------------------
# Joalheria
# ---------------------------------------------------------------------------

def anel_prata():
    """O anel de prata em pé com a pedra azul acesa em cima e uma estrelinha."""
    d = Draw("AnelPrata")
    silver = lp.rgb(*spec("AnelPrata")["color"])
    yc = F + 1.25
    d.torus(silver, 0.95, 0.22, pos=(0, yc, 0), rot=(90, 0, 0), seg=14, tseg=5, material=METAL)
    d.cyl(silver, 0.25, 0.3, pos=(0, yc + 1.12, 0), seg=8, material=METAL)
    d.lathe(lp.rgb(120, 220, 255), [(0.0, yc + 1.15), (0.55, yc + 1.55), (0.4, yc + 1.78), (0.0, yc + 1.78)], seg=8,
            material=NEON)
    d.sparkle((0.75, yc + 1.7, -0.2), size=0.3, color=WHITE)
    return d.done()


def colar_perolas():
    """O colar de pérolas no busto de veludo roxo, com o pingente rosa aceso na frente."""
    d = Draw("ColarPerolas")
    velvet = lp.rgb(*spec("ColarPerolas")["color"])
    d.cyl(velvet, 0.2, 0.75, pos=(0, F + 0.1, 0), seg=10)
    d.cyl(velvet, 1.1, 0.18, pos=(0, F + 0.75, 0), seg=8)
    profile = [(0.0, F + 1.2), (0.55, F + 1.25), (1.15, F + 1.9), (1.05, F + 2.5), (0.42, F + 2.85), (0.36, F + 3.45),
               (0.0, F + 3.5)]
    zk = 0.6
    d.lathe(velvet, profile, scale=(1.0, 1.0, zk), seg=10)

    def radius_at(y):
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            if y0 <= y <= y1:
                return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
        return profile[-1][0]

    pearl = lp.rgb(250, 244, 236)
    n = 11
    for i in range(n):
        a = math.radians(-72 + 144 * i / (n - 1))
        y = F + 2.2 + 0.55 * (abs(a) / math.radians(72)) ** 2
        r = radius_at(y) + 0.13
        d.blob(pearl, 0.16, pos=(r * math.sin(a), y, -zk * r * math.cos(a) - 0.06))
    d.gem(lp.rgb(*spec("ColarPerolas")["front"]), 0.18, 0.44, (0, F + 1.88, -0.86), seg=6)
    return d.done()


def relogio_ouro():
    """O relógio de ouro: a pulseira azul-marinho em laço numa almofadinha de veludo, a caixa de ouro na frente com o
    mostrador branco, os 4 marcadores, os ponteiros e a coroa do lado."""
    d = Draw("RelogioOuro")
    gold = lp.rgb(*spec("RelogioOuro")["color"])
    dial = lp.rgb(*spec("RelogioOuro")["front"])
    yc = F + 1.25
    d.torus(NAVY, 0.95, 0.25, pos=(0, yc, 0.15), rot=(0, 0, 90), scale=(1.0, 2.0, 1.0), seg=12, tseg=4)
    d.blob(VELVET, 0.7, pos=(0, yc - 0.05, 0.15), scale=(0.75, 0.95, 1.05))
    d.cyl(gold, 0.34, 0.72, pos=(0, yc, -0.95), axis="Z", seg=12, material=METAL)
    d.cyl(dial, 0.06, 0.6, pos=(0, yc, -1.13), axis="Z", seg=12)
    for k in range(4):
        a = math.radians(90 * k)
        d.box(gold, (0.08, 0.18, 0.04), pos=(0.47 * math.sin(a), yc + 0.47 * math.cos(a), -1.17), rot=(0, 0, -90 * k),
              material=METAL)
    d.box(INK, (0.07, 0.34, 0.03), pos=(0.12, yc + 0.08, -1.18), rot=(0, 0, -55))
    d.box(INK, (0.06, 0.48, 0.03), pos=(-0.1, yc + 0.2, -1.19), rot=(0, 0, 25))
    d.cyl(gold, 0.22, 0.1, pos=(0.8, yc, -0.95), axis="X", seg=6, material=METAL)
    return d.done()


def coroa():
    """A coroa: a faixa de ouro com a borda, o veludo roxo por dentro, as 6 pontas com as bolinhas acesas, as pedras
    vermelhas e azuis acesas na faixa e a cruzinha em cima."""
    d = Draw("Coroa")
    gold = lp.rgb(*spec("Coroa")["color"])
    d.cyl(gold, 0.16, 1.32, pos=(0, F + 0.08, 0), seg=12, material=METAL)
    d.cyl(gold, 0.8, 1.22, pos=(0, F + 0.5, 0), seg=12, material=METAL)
    d.sphere(VELVET, 1.1, pos=(0, F + 0.88, 0), scale=(1.0, 0.65, 1.0), seg=10, rings=5)
    for i in range(6):
        a = 2 * math.pi * i / 6
        px, pz = 1.17 * math.sin(a), -1.17 * math.cos(a)
        d.prism(gold, [(-0.34, 0.0), (0.34, 0.0), (0.0, 0.8)], 0.12, pos=(px, F + 0.82, pz), rot=(0, -math.degrees(a), 0),
                material=METAL)
        d.gem(GOLD_GLOW, 0.11, 0.24, (px, F + 1.68, pz), seg=4)
        color = GEM_RED if i % 2 == 0 else BLUE
        d.gem(color, 0.17, 0.34, (1.26 * math.sin(a), F + 0.5, -1.26 * math.cos(a)), rot=(90, -math.degrees(a), 0), seg=4)
    d.box(gold, (0.1, 0.45, 0.1), pos=(0, F + 1.7, 0), material=METAL)
    d.box(gold, (0.3, 0.1, 0.1), pos=(0, F + 1.78, 0), material=METAL)
    return d.done()


def cetro():
    """O cetro: a vara de ouro com o pé redondo, as 2 faixas de veludo da pega, o copo de ouro com as folhas, a esfera roxa
    acesa com o anel de ouro em volta e a estrela em cima."""
    d = Draw("Cetro")
    gold = lp.rgb(*spec("Cetro")["color"])
    d.lathe(gold, [(0.0, F), (0.25, F + 0.12), (0.2, F + 0.38), (0.0, F + 0.44)], seg=8, material=METAL)
    d.cyl(gold, 2.7, 0.13, pos=(0, F + 1.7, 0), seg=8, material=METAL)
    for y in (F + 1.1, F + 1.7):
        d.cyl(VELVET, 0.22, 0.2, pos=(0, y, 0), seg=8)
    d.lathe(gold, [(0.0, F + 2.85), (0.22, F + 2.9), (0.55, F + 3.2), (0.6, F + 3.32), (0.0, F + 3.32)], seg=10,
            material=METAL)
    for s in (-1, 1):
        d.prism(gold, [(0.0, 0.0), (0.38 * s, 0.12), (0.5 * s, 0.5), (0.2 * s, 0.3)][::s], 0.08, pos=(0.32 * s, F + 3.0, 0),
                material=METAL)
    d.sphere(PURPLE, 0.48, pos=(0, F + 3.72, 0), seg=10, rings=7, material=NEON)
    d.torus(gold, 0.52, 0.05, pos=(0, F + 3.72, 0), rot=(90, 0, 0), seg=12, tseg=3, material=METAL)
    d.slab(GOLD_GLOW, star(0.24, 0.11), 0.1, pos=(0, F + 4.42, 0), material=NEON)
    return d.done()


def diamante_gigante():
    """O diamante gigante aceso, lapidado (8 faces com a quina viva), com o aro de ouro na cintura, a coroinha flutuando
    e as estrelinhas em volta."""
    d = Draw("DiamanteGigante", sharp=lp.SHARP_ANGLE)
    ice = lp.rgb(*spec("DiamanteGigante")["color"])
    facet = lp.rgb(120, 214, 255)
    d.lathe(ice, [(0.0, F + 0.05), (1.7, F + 1.7), (0.0, F + 1.7)], seg=8, material=NEON)
    d.lathe(facet, [(0.0, F + 1.7), (1.72, F + 1.7), (1.72, F + 1.82), (1.05, F + 2.42), (0.0, F + 2.42)], seg=8)
    d.cyl(WHITE, 0.04, 0.7, pos=(0, F + 2.43, 0), seg=8, material=NEON)
    d.torus(GOLD, 1.74, 0.09, pos=(0, F + 1.76, 0), seg=12, tseg=3, material=METAL)
    d.crown(F + 2.7, r=0.55)
    for p in ((-1.55, F + 2.6, -0.6), (1.5, F + 0.9, -0.7), (1.3, F + 3.25, 0.3), (-1.2, F + 0.6, 0.9)):
        d.sparkle(p)
    return d.done()


BUILDERS = {
    "Coxinha": coxinha, "PastelQueijo": pastel_queijo, "PastelGigante": pastel_gigante, "CaldoCana": caldo_cana,
    "TachoOuro": tacho_ouro,
    "Coco": coco, "Chinelo": chinelo, "Prancha": prancha, "BoiaFlamingo": boia_flamingo, "CocoDourado": coco_dourado,
    "Galao": galao, "Pneu": pneu, "PneuCromado": pneu_cromado, "MotorTurbo": motor_turbo, "GalaoDourado": galao_dourado,
    "Fone": fone, "Celular": celular, "Videogame": videogame, "NotebookGamer": notebook_gamer, "RoboOuro": robo_ouro,
    "AnelPrata": anel_prata, "ColarPerolas": colar_perolas, "RelogioOuro": relogio_ouro, "Coroa": coroa, "Cetro": cetro,
    "DiamanteGigante": diamante_gigante,
}


def build():
    """Os 26 itens, na ordem de interiors.ITEMS (loja e raridade)."""
    return [BUILDERS[item]() for item in interiors.ITEMS]


if __name__ == "__main__":
    lp.run(build)
