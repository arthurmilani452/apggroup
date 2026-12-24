"""
CasaDentroB: a casa por dentro (Shared/HomeLayout), os níveis 3 e 4 e as peças que valem para todos:
  PedestalTrofeu   o pedestal dos três troféus que mais valem (HomeLayout.Heroes), com a redoma, a plaquinha e o aro de luz
  PilhaGrana1 a 3  as pilhas de dinheiro em volta do cofre (HomeLayout.Piles), da sacola de mercado à bacia transbordando
  CasaDentro3      o SOBRADO DO CHEFE
  CasaDentro4      a MANSÃO DO PATRÃO
Os salões ficam no frame do HomeLayout: a Pivot no meio do vão da porta, no piso; a sala vai para -Z; Y para cima. O pedestal e as pilhas têm a Pivot
no chão, no meio, e a frente em +Z (a mesma da Estante).

Os nomes que a tela lê (StarterPlayerScripts, a casa por dentro):
  Gira_<nome>     roda em volta do centro da peça, no eixo Y (Girax_ e Giraz_: nos outros eixos)
  Balanca_<nome>  balança pendurada pelo topo da caixa da peça
  Pisca_<nome>    acende e apaga
  Luz_<cor>_<n>   a lâmpada de verdade: Neon com uma PointLight no centro (até 8 por nível)
  Vidro_          transparente
  Frente_<nome>   a parede da porta (z > -1,2): some quando a câmera recua para trás dela, como casinha de boneca
Uma malha só por coisa que se mexe, com o centro (ou o topo) no lugar certo: é a caixa da MeshPart que o jogo usa.

Rodar: python3 avenida/art/blender/build_all.py CasaDentroB
"""
import contextlib
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

PEDESTAL_TRIS = 700
PILHA_TRIS = 500
SALAO_TRIS = 20000  # o salão inteiro com o mundo do lado de fora: só um aparece por vez, e só para quem está dentro

c = lp.rgb
NEON, METAL, GLASS, MARBLE, FABRIC = (dict(material=k) for k in ("Neon", "Metal", "Glass", "Marble", "Fabric"))
MOVES = ("Gira", "Balanca", "Pisca", "Luz_", "Frente")

WHITE, CREAM, INK = c(250, 248, 242), c(255, 240, 210), c(36, 32, 46)
GOLD, GOLD_DARK, GOLD_LIGHT = c(255, 200, 62), c(206, 142, 34), c(255, 236, 150)
BILL, BILL_DEEP, PALE, BAND = c(74, 200, 96), c(34, 142, 70), c(206, 248, 190), c(255, 236, 170)
RED, WINE = c(226, 48, 56), c(146, 22, 48)


class Cena(lp.Model):
    """O Model com um frame dentro do outro (`em`); o que tem nome de coisa que se mexe vira malha só dele."""

    def __init__(self, name, limit, view):
        super().__init__(name, limit=limit, view=view)
        self.base = Matrix.Identity(4)

    def add(self, label, color, builder, matrix=None, material="", **kw):
        if label.startswith(MOVES) and label not in self.own:
            self.separate(label)
        super().add(label, color, builder, self.base if matrix is None else self.base @ matrix, material, **kw)

    @contextlib.contextmanager
    def em(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        old = self.base
        self.base = old @ lp.place(pos, rot, scale)
        yield self
        self.base = old

    # ---- blocos de canto redondo

    def rb(self, label, color, size, pos=(0, 0, 0), r=0.1, rot=(0, 0, 0), seg=1, **mat):
        """A caixa de quinas arredondadas (44 triângulos com seg 1)."""
        self.box(label, color, size, pos=pos, rot=rot, bevel=min(r, 0.46 * min(size)), segments=seg, **mat)

    def barra(self, label, color, size, pos=(0, 0, 0), r=0.1, rot=(0, 0, 0), axis="Z", **mat):
        """O bloco comprido de seção chanfrada (28 triângulos): o maço, a viga, a prateleira."""
        w, h, d = size
        u, v, depth, plane = {"Z": (w, h, d, "XY"), "X": (d, h, w, "ZY"), "Y": (w, d, h, "XZ")}[axis]
        r = min(r, 0.45 * u, 0.45 * v)
        a, b = u / 2, v / 2
        self.prism(label, color, [(-a + r, -b), (a - r, -b), (a, -b + r), (a, b - r), (a - r, b), (-a + r, b), (-a, b - r), (-a, -b + r)], depth, pos=pos,
                   rot=rot, plane=plane, **mat)

    def mole(self, label, color, size, pos=(0, 0, 0), r=0.3, bevel=0.12, rot=(0, 0, 0), plane="XY", steps=3, seg=2, **mat):
        """O bloco gordinho: contorno redondo no plano pedido e a beirada arredondada (almofada, tampo, moldura)."""
        axes = {"XY": (0, 1, 2), "ZY": (2, 1, 0), "XZ": (0, 2, 1)}[plane]
        a, b, depth = size[axes[0]] / 2, size[axes[1]] / 2, size[axes[2]]
        r = min(r, a * 0.96, b * 0.96)
        self.slab(label, color, lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], r, steps), depth, pos=pos, rot=rot, plane=plane,
                  bevel=min(bevel, depth * 0.45, r * 0.9), segments=seg, **mat)

    # ---- dinheiro

    def maco(self, pos, turn=0.0, w=1.5, d=0.8, h=0.42, tilt=0.0):
        """O maço de notas com a cinta de papel (40 triângulos). pos: o meio do fundo."""
        with self.em((pos[0], pos[1] + h / 2, pos[2]), (tilt, turn, 0)):
            self.barra("Maco", BILL, (w, h, d), r=0.09, axis="X")
            self.box("Cinta", BAND, (w * 0.26, h + 0.05, d + 0.05))

    def lingote(self, pos, turn=0.0, w=1.3, d=0.56, h=0.4, color=GOLD):
        """A barra de ouro, mais larga embaixo (12 triângulos)."""
        a, b = d / 2, d / 2 * 0.68
        with self.em((pos[0], pos[1] + h / 2, pos[2]), (0, turn, 0)):
            self.prism("Barra", color, [(-a, -h / 2), (a, -h / 2), (b, h / 2), (-b, h / 2)], w, plane="ZY")

    def nota(self, pos, rot, w=1.3, d=0.66, color=BILL):
        """A nota solta: a chapinha verde com a moldura clara."""
        with self.em(pos, rot):
            self.box("Nota", color, (w, 0.05, d))
            self.box("Borda", PALE, (w * 0.42, 0.08, d * 0.46))

    def moeda(self, pos, rot=(0, 0, 0), r=0.34, h=0.12, seg=10):
        self.cylinder("Moeda", GOLD, h, r, pos=pos, rot=rot, segments=seg)

    def saco(self, pos, r, color, tie, turn=0.0, seg=10, squash=0.9):
        """O saco gordo amarrado, com a máscara de ladrão na barriga (a nossa, no lugar do cifrão de sempre)."""
        with self.em(pos, (0, turn, 0)):
            self.lathe("Saco", color, [(0.66 * r, 0.0), (0.98 * r, 0.2 * r), (r, 0.72 * r), (0.72 * r, 1.26 * r), (0.26 * r, 1.56 * r), (0.52 * r, 1.98 * r)],
                       scale=(1, 1, squash), segments=seg)
            self.cylinder("Laco", tie, 0.16 * r, 0.34 * r, pos=(0, 1.56 * r, 0), segments=8)
            mask = [(-0.5, 0.12), (-0.24, 0.2), (0.0, 0.1), (0.24, 0.2), (0.5, 0.12), (0.4, -0.16), (0.14, -0.14), (0.0, -0.02), (-0.14, -0.14), (-0.4, -0.16)]
            with self.em((0, 0.78 * r, squash * 0.965 * r), (-8, 0, 0)):
                self.prism("Mascara", INK, [(x * r, y * r) for x, y in mask], 0.14 * r, plane="XY")
                for x in (-0.23, 0.23):
                    self.box("Olho", WHITE, (0.17 * r, 0.1 * r, 0.05 * r), pos=(x * r, 0.03 * r, 0.08 * r))


# ---------------------------------------------------------------------------
# B: o pedestal e as pilhas
# ---------------------------------------------------------------------------

def pedestal():
    """O tampo em y = 3,2 (HomeLayout.Heroes.Top); a redoma vai até 6,5, com 1,3 de raio livre por dentro."""
    m = Cena("PedestalTrofeu", PEDESTAL_TRIS, (0.7, 0.45, 1.3))
    m.lathe("Coluna", WHITE, [(1.58, 0.0), (1.72, 0.14), (1.72, 0.36), (1.16, 0.62), (0.98, 1.3), (1.04, 2.2), (1.5, 2.7), (1.66, 2.84), (1.66, 3.14)], segments=14, **MARBLE)
    for y, r in ((0.5, 1.5), (2.62, 1.52)):
        m.cylinder("Friso", GOLD, 0.16, r, pos=(0, y, 0), segments=14)
    m.cylinder("Neon", c(255, 214, 96), 0.1, 1.72, pos=(0, 3.0, 0), segments=14, **NEON)
    m.cylinder("Almofada", c(124, 40, 170), 0.12, 1.4, pos=(0, 3.14, 0), segments=10, **FABRIC)
    m.lathe("Vidro", c(196, 236, 255), [(1.38, 3.2), (1.38, 5.0), (1.14, 5.8), (0.6, 6.3), (0.0, 6.46)], segments=14, **GLASS)
    m.dome("Friso", GOLD, 0.2, 0.32, pos=(0, 6.4, 0), segments=8, rings=2)
    with m.em((0, 1.62, 1.12), (-12, 0, 0)):  # a plaquinha: a moldura de ouro, a chapa escura, a estrela e o risco do nome
        m.rb("Friso", GOLD, (1.5, 0.92, 0.2), r=0.08)
        m.box("Placa", INK, (1.28, 0.7, 0.24))
        star = [((0.2 if k % 2 == 0 else 0.09) * math.sin(math.pi * k / 5), (0.2 if k % 2 == 0 else 0.09) * math.cos(math.pi * k / 5)) for k in range(10)][::-1]
        m.prism("Friso", GOLD, star, 0.08, pos=(0, 0.1, 0.14), plane="XY")
        m.box("Friso", GOLD, (0.86, 0.08, 0.06), pos=(0, -0.22, 0.12))
    m.pivot()
    return m


def pilha1():
    """A primeira féria: a sacola de mercado estufada de notas, uns maços e o troco."""
    m = Cena("PilhaGrana1", PILHA_TRIS, (0.7, 0.7, 1.3))
    for x, y, z, turn in ((-0.95, 0, 0.55, 14), (0.45, 0, 0.75, -10), (-0.3, 0.42, 0.62, 4), (1.15, 0, -0.35, 74)):
        m.maco((x, y, z), turn)
    bag, stripe = c(255, 252, 246), c(238, 74, 64)
    with m.em((-0.1, 0, -0.5), (0, -8, 0)):
        prof = [(0.62, 0.0), (0.86, 0.16), (0.92, 0.7), (0.74, 1.18), (0.84, 1.4)]
        m.lathe("Sacola", bag, prof, scale=(1.05, 1, 0.74), segments=10)
        m.cylinder("Listra", stripe, 0.2, 0.93, pos=(0, 0.62, 0), segments=10)
        for x in (-0.62, 0.62):  # as alças
            m.sweep("Sacola", bag, [(x - 0.16, 1.3, 0), (x - 0.13, 1.72, 0), (x + 0.13, 1.72, 0), (x + 0.16, 1.3, 0)], 0.06, segments=4)
        for x, z, tilt, turn in ((-0.34, 0.1, 68, 20), (0.1, -0.12, 80, -24), (0.4, 0.14, 62, 40)):
            m.nota((x, 1.5, z), (tilt, turn, 18 * x))
    m.moeda((0.55, 0.07, 1.5), seg=9)
    m.moeda((0.95, 0.12, 1.34), (24, 0, 16), seg=9)
    m.pivot()
    return m


def pilha2():
    """O serviço rendeu: o saco amarrado, a escadinha de maços e as primeiras barras."""
    m = Cena("PilhaGrana2", PILHA_TRIS, (0.7, 0.7, 1.3))
    m.saco((-0.35, 0, -0.55), 1.16, c(232, 176, 104), RED, turn=10)
    for x, y, z, turn in ((1.05, 0, -0.5, 86), (1.02, 0.42, -0.44, 80), (1.06, 0.84, -0.5, 95), (-1.05, 0, 0.98, 12)):
        m.maco((x, y, z), turn)
    for x, y, z, turn in ((0.2, 0, 1.0, 0), (0.24, 0, 1.6, 4), (0.22, 0.4, 1.3, -6)):
        m.lingote((x, y, z), turn)
    m.moeda((1.3, 0.07, 1.2))
    m.moeda((-0.98, 0.49, 0.98), (4, 0, 6))
    m.pivot()
    return m


def pilha3():
    """Tem de guardar em algum lugar: a bacia de alumínio transbordando, o saco grande atrás e a pirâmide de barras."""
    m = Cena("PilhaGrana3", PILHA_TRIS, (0.7, 0.7, 1.3))
    m.saco((0.15, 0, -0.72), 1.5, c(112, 74, 190), GOLD, turn=16)
    with m.em((-0.74, 0, 0.8)):
        m.lathe("Bacia", c(206, 214, 226), [(0.72, 0.0), (1.02, 0.5), (1.14, 0.54), (1.12, 0.64), (0.96, 0.6)], segments=11, **METAL)
        m.dome("Maco", BILL, 0.98, 0.56, pos=(0, 0.56, 0), segments=8, rings=2)
        for a, q, tilt in ((20, 0.56, 44), (120, 0.5, 40), (255, 0.5, 42)):
            x, z = q * math.sin(math.radians(a)), q * math.cos(math.radians(a))
            m.nota((x, 1.18 - 0.42 * q, z), (tilt * math.cos(math.radians(a)), a * 0.7, -tilt * math.sin(math.radians(a))), w=0.95, d=0.5)
    for x, y, z in ((1.12, 0, 0.55), (1.12, 0, 1.12), (1.12, 0, 1.69), (1.12, 0.4, 0.84), (1.12, 0.4, 1.4), (1.12, 0.8, 1.12)):
        m.lingote((x, y, z))
    m.pivot()
    return m


def build():
    return [pedestal(), pilha1(), pilha2(), pilha3()]


if __name__ == "__main__":
    lp.run(build)
