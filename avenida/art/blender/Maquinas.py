"""
Maquinas: as 15 máquinas de dinheiro da base (Config.PlotLook.Mint.Stages): 10 de nível, que o PlotBuilder troca quando o nível sobe, e 5 visuais
extras, que a pessoa escolhe.
Todas imprimem notas, e cada uma tem o corpo inteiro próprio, para se reconhecer de longe só pela silhueta:
  Maquina1  Carimbo    a prensa de madeira com o carimbo gigante
  Maquina2  Impressora a impressora de olhos arregalados, com os tanques de tinta
  Maquina3  Lavadora   a máquina de lavar dinheiro, a espuma e o varal de notas
  Maquina4  Porquinho  o cofre de porquinho com a máscara de ladrão
  Maquina5  Chiclete   a máquina de chiclete cheia de moedas
  Maquina6  Sapo       o sapo com a língua de notas
  Maquina7  Canhao     o canhão que atira dinheiro
  Maquina8  Fabrica    a fábrica com chaminés, engrenagem e esteira de maços
  Maquina9  Arvore     a árvore do dinheiro
  Maquina10 Leao       o leão de ouro com a coroa
  Maquina11 Torradeira a torradeira feliz com as notas no lugar do pão
  Maquina12 Baleia     a baleia que esguicha dinheiro
  Maquina13 Robo       o robô caixa eletrônico
  Maquina14 Genio      o gênio da lâmpada
  Maquina15 Carrossel  o carrossel de porquinhos
Todas no frame da máquina: no chão, a frente +X (para o caminho). As peças que o jogo mexe (MintFX) têm o nome em MOVES; a Gira gira no ponto e
no eixo que o models.json grava (spin_axes), os mesmos do Config, e a Nota é o molde das notas que saem voando: o ponto dela é a boca da
máquina e o eixo, para onde saem.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Maquinas"""
import contextlib
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, METAL, NEON, RED, WHITE, rbox  # noqa: E402
from Esteiras import gem, soft, star  # noqa: E402

import bases  # noqa: E402

c = lp.rgb
VIEW = (1.3, 0.6, 0.85)
MOVES = ("Sobe", "PiscaA", "PiscaB")
SIZES = (0.86, 0.9, 0.92, 0.98, 1.0, 1.06, 1.12, 1.04, 1.1, 1.16, 1.0, 1.0, 0.98, 0.95, 1.0)  # quanto maior o nível, maior a máquina
BILL, BILL_DEEP, PALE, BAND = c(74, 200, 96), c(34, 142, 70), c(206, 248, 190), c(255, 236, 170)
OURO = (c(255, 206, 50), c(255, 246, 180))  # a nota de ouro
WOOD, PLANK, DARK = c(178, 116, 64), c(228, 174, 108), c(120, 76, 46)


class Maquina(lp.Model):
    """O Model com um frame dentro do outro (`em`): o que se desenha lá dentro sai no lugar e no giro pedidos."""

    def __init__(self, n, slot, out, gira=None):
        super().__init__(f"Maquina{n}", limit=bases.MAQUINA_TRIS, view=VIEW)
        k = SIZES[n - 1]
        self.base = lp.place((0, 0, 0), (0, 0, 0), k)
        self.far, self.keep = bases.LONGE_TRIS, {"Olho", "Escuro", "Mascara", "Nariz"}
        slot = tuple(k * v for v in slot)
        for label in (*MOVES, "PertoGira"):  # PertoGira: o miúdo que gira junto (some de longe, como o Perto)
            self.separate(label)
        if gira is not None:
            self.spin("Gira", tuple(k * v for v in gira[0]), gira[1])
        self.spin("Nota", slot, out)
        self.piles = []
        self.slot, self.out = tuple(v / k for v in slot), out

    def add(self, label, color, builder, matrix=None, material="", **kw):
        matrix = self.base if matrix is None else self.base @ matrix
        super().add(label, color, builder, matrix, material, **kw)

    @contextlib.contextmanager
    def em(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        old, here = self.base, lp.place(pos, rot, scale)
        self.base = old @ here
        yield self
        self.base = old

    # ---- o dinheiro

    def nota(self, pos, rot=(0, 0, 0), w=2.5, d=1.25, label="Notas", simples=False, tom=None):
        """Uma nota deitada, comprida em Z, com a moldura clara e a bolinha no meio."""
        with self.em(pos, rot):
            bill, pale = tom or (BILL, PALE)
            for color, t, q in ((bill, 0.1, 0.0), (pale, 0.13, 0.2), (bill, 0.16, 0.36)):
                a, b = d / 2 * (1 - q), w / 2 - d / 2 * q
                box = [(-a, -b), (a, -b), (a, b), (-a, b)]
                self.prism(label, color, box if simples else lp.rounded_outline(box, 0.12 - 0.12 * q, 1), t, plane="XZ")
            self.cylinder(label, pale, 0.19, d * 0.25, segments=8)
            if not simples:
                self.cylinder(label, BILL_DEEP, 0.22, d * 0.15, segments=6)

    def maco(self, pos, turn=0.0, w=2.3, d=1.2, h=0.6, rot=None):
        """O maço gordo de notas, com a cinta de papel."""
        with self.em((pos[0], pos[1] + h / 2, pos[2]), rot or (0, turn, 0)):
            soft(self, "Maco", BILL, (d, h, w), (0, 0, 0), 0.1, bevel=0.07, segments=1, steps=1, plane="XY")
            for y in (0.14, -0.2):
                self.box("Borda", BILL_DEEP, (d + 0.03, h * 0.14, w + 0.03), pos=(0, h * y, 0))
            self.box("Cinta", BAND, (d + 0.08, h + 0.08, w * 0.26), bevel=0.04)

    def moeda(self, pos, rot=(0, 0, 0), r=0.62, h=0.22, label="Moeda"):
        with self.em(pos, rot):
            self.cylinder(label, GOLD, h, r, segments=14, bevel=0.05, **METAL)
            self.cylinder(label, GOLD_DARK, h + 0.04, r * 0.7, segments=12, **METAL)

    def tesouro(self, pos, r, seed, gems=()):
        """O monte de ouro: a barriga e as moedas espalhadas por cima, com as pedras de `gems`."""
        rng = random.Random(seed)
        with self.em(pos):
            self.dome("Monte", GOLD_DARK, r, r * 0.62, segments=16, rings=4, **METAL)
            for k in range(int(9 * r)):
                q, a = math.sqrt(rng.random()), k * 2.39996
                y = 0.62 * r * math.sqrt(max(0, 1 - q * q))
                self.cylinder("Moeda", GOLD if k % 3 else c(255, 232, 110), 0.2, 0.52, pos=(q * r * math.cos(a), y + 0.05, q * r * math.sin(a)),
                              rot=(rng.uniform(-30, 30) + 50 * q * math.sin(a), 0, rng.uniform(-30, 30) - 50 * q * math.cos(a)), segments=10, **METAL)
            for k, color in enumerate(gems):
                a = 2.2 * k + seed
                gem(self, "Pedra", color, 0.5, (0.55 * r * math.cos(a), 0.62 * r + 0.1, 0.55 * r * math.sin(a)), sides=7, rot=(24 * math.sin(a), 0, -24 * math.cos(a)))

    def medalha(self, pos, r, turn=90, gold=GOLD):
        """A moedona com o cifrão, de pé, virada para a frente (turn = 90)."""
        with self.em(pos, (0, turn, 0)):
            self.cylinder("Moedona", gold, 0.36, r, axis="Z", segments=22, bevel=0.1, **METAL)
            self.cylinder("Moedona", GOLD_DARK, 0.42, r * 0.8, axis="Z", segments=20, **METAL)
            self.cifrao((0, 0, 0.22), (0, 0, 0), r * 1.2, c(255, 246, 170), 0.2)

    def luzes(self, pos, r, n, y=0.0, size=0.26, skip=lambda a: False):
        """As lâmpadas que piscam em volta de um círculo deitado."""
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            if not skip(a):
                self.sphere("PiscaA" if k % 2 else "PiscaB", c(255, 240, 150), size, pos=(pos[0] + r * math.cos(a), pos[1] + y, pos[2] + r * math.sin(a)), segments=6, rings=4, **NEON)

    def cifrao(self, pos, rot, size, color=GOLD, depth=0.3, label="Cifrao", **mat):
        """O cifrão gordinho, de pé no plano XY, com `size` de altura."""
        q = size * 0.21
        arc = [(q * 1.02 * math.cos(math.radians(a)), q + q * math.sin(math.radians(a))) for a in range(30, 271, 40)]
        path = arc + [(-u, -v) for u, v in arc[::-1]][1:]
        with self.em(pos, rot), self.em((0, 0, 0), scale=(1, 1, depth / (size * 0.2))):
            self.tube(label, color, [(u, v, 0) for u, v in path], size * 0.095, segments=6, cap_rings=1, **mat)
            for v in (1, -1):
                self.capsule(label, color, size * 0.12, size * 0.07, pos=(0, v * size * 0.45, 0), segments=6, rings=1, **mat)

    def pilha(self, x, z=0.0, rows=((-1.3, 0, 0), (1.3, 0, 8), (0, 1, -6)), coins=()):
        """O monte de maços onde as notas caem: (z, andar, giro) de cada maço."""
        if not self.piles:
            self.piles = [(x, z)]
        for dz, floor, turn in rows:
            self.maco((x + (0.12 if floor else 0), 0.62 * floor, z + dz), turn)
        for px, pz, r, tilt in coins:
            self.moeda((px, 0.12 if not tilt else r * 0.8, pz), (tilt, 20, 0) if tilt else (0, 0, 0), r)

    def boca(self, w, trim, h=0.5, turn=0.0, mat=METAL):
        """A fenda por onde a nota sai: a moldura gorda, o escuro lá dentro e a nota já pela metade."""
        with self.em(self.slot, (0, 0, turn)):
            soft(self, "Fenda", trim, (0.6, h + 0.5, w + 0.6), (0, 0, 0), 0.3, plane="ZY", bevel=0.16, **mat)
            soft(self, "Escuro", INK, (0.66, h, w + 0.1), (0, 0, 0), 0.16, plane="ZY", bevel=0.03, segments=1)
        ox, oy = self.out[0], self.out[1]
        n = math.hypot(ox, oy)
        self.nota((self.slot[0] + ox / n * 0.55, self.slot[1] + oy / n * 0.55, self.slot[2]), (0, 0, math.degrees(math.atan2(oy, ox))), w=w * 0.9, d=1.5, label="Nota")

    def stats(self):
        """Com o lugar do monte onde as notas caem (x e z), que o Config repete."""
        k = self.base[0][0]
        return {**super().stats(), "pile": [round(k * v, 3) + 0.0 for v in (self.piles or [(6.0, 0.0)])[0]]}

    def done(self):
        self.pivot()
        return self


def eye(m, label, pos, r, look=(0.0, 0.0), white=WHITE, pupil=INK, lid=None, tilt=0.0):
    """Olho redondo que olha para +X, com o brilho e a pálpebra."""
    x, y, z = pos
    m.sphere(label, white, r, pos=pos, segments=16, rings=10)
    yaw, pitch = -math.degrees(math.atan2(look[1], 1)), math.degrees(math.atan2(look[0], 1))
    with m.em(pos, (0, yaw, 0)), m.em((0, 0, 0), (0, 0, pitch)):
        m.dome(label, pupil, r * 0.6, r * 0.3, pos=(r * 0.8, 0, 0), rot=(0, 0, -90), segments=14, rings=3)
        m.dome(label, WHITE, r * 0.2, r * 0.12, pos=(r * 1.0, r * 0.22, -r * 0.2), rot=(0, 0, -90), segments=8, rings=2)
    if lid is not None:
        m.dome(label, lid, r * 1.12, r * 0.98, pos=(x - 0.02, y + r * 0.12, z), rot=(tilt, 0, -20), segments=14, rings=3)


def curva(points, steps=3):
    """A linha que passa por todos os pontos sem quina (Catmull-Rom), com `steps` pedaços entre dois pontos."""
    pts = [points[0], *points, points[-1]]
    out = []
    for a, b, d, e in zip(pts, pts[1:], pts[2:], pts[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b[i] + (d[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * d[i] - e[i]) * t * t + (3 * b[i] - a[i] - 3 * d[i] + e[i]) * t ** 3) for i in range(3)))
    return [*out, tuple(points[-1])]


def crate(m, x, y, z, w, h, d, turn=0.0, color=WOOD, edge=PLANK):
    with m.em((x, y, z), (0, turn, 0)):
        rbox(m, "Caixote", color, (w * 0.94, h * 0.94, d * 0.94), (0, h / 2, 0))
        for sy in (0.1, 0.9):
            soft(m, "Ripa", edge, (w, h * 0.2, d), (0, h * sy, 0), 0.1, plane="XZ", bevel=0.07, segments=1, steps=1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                rbox(m, "Ripa", edge, (0.4, h * 0.9, 0.4), (sx * (w / 2 - 0.2), h / 2, sz * (d / 2 - 0.2)))


def carimbo():
    red, rubber, steel = c(226, 58, 48), c(54, 44, 60), c(170, 182, 200)
    m = Maquina(1, (1.45, 3.35, 0), (1, -0.35, 0), gira=((-1.8, 8.3, 4.6), (0, 0, 1)))
    # o estrado, o caixote que serve de mesa e o tampo grosso
    for k in range(5):
        soft(m, "Tabua", PLANK if k % 2 == 0 else WOOD, (7.6, 0.42, 1.66), (-1.3 + 0.12 * (k % 2), 0.4, -3.5 + 1.75 * k), 0.14, plane="XZ", bevel=0.1, segments=1, steps=2)
    for x in (-3.8, 1.2):
        soft(m, "Trave", DARK, (0.8, 0.36, 8.6), (x, 0.16, 0), 0.1, plane="ZY", bevel=0.08, segments=1, steps=1)
    crate(m, -1.8, 0.6, 0, 5.2, 2.1, 6.2)
    soft(m, "Tampo", PLANK, (6.6, 0.66, 7.4), (-1.6, 2.98, 0), 0.4, plane="XZ", bevel=0.2)
    m.cifrao((0.86, 1.62, 0), (0, 90, 0), 1.9, c(255, 214, 60), 0.2)
    # os postes, a viga torta e as cordas
    for s in (-1, 1):
        m.cylinder("Poste", WOOD, 6.6, 0.62, pos=(-1.8, 6.2, s * 3.1), radius2=0.52, segments=10)
        for y in (3.7, 7.4):
            m.torus("Corda", c(240, 214, 150), 0.6, 0.17, pos=(-1.8, y, s * 3.1), segments=10, tube_segments=5)
            m.torus("Corda", c(240, 214, 150), 0.6, 0.17, pos=(-1.8, y + 0.32, s * 3.1), segments=10, tube_segments=5)
    soft(m, "Viga", DARK, (1.7, 1.35, 8.6), (-1.8, 9.1, 0), 0.4, rot=(2.5, 0, 0), plane="ZY", bevel=0.24)
    for s in (-1, 1):
        m.sphere("Prego", steel, 0.26, pos=(-0.92, 9.1 - s * 0.14, s * 3.1), segments=8, rings=5, **METAL)
    # a rosca com o carimbo gigante, que sobe e desce
    m.cylinder("Rosca", steel, 3.0, 0.42, pos=(-1.8, 8.0, 0), segments=10, **METAL)
    for k in range(4):
        m.torus("Rosca", steel, 0.42, 0.14, pos=(-1.8, 7.0 + 0.42 * k, 0), rot=(6, 0, 0), segments=10, tube_segments=4, **METAL)
    m.sphere("Sobe", red, 0.95, pos=(-1.8, 6.75, 0), scale=(1, 0.8, 1), segments=14, rings=8)
    m.cylinder("Sobe", PLANK, 0.8, 0.5, pos=(-1.8, 6.05, 0), radius2=0.66, segments=12)
    soft(m, "Sobe", red, (3.5, 0.95, 4.4), (-1.8, 5.3, 0), 0.5, plane="XZ", bevel=0.24)
    soft(m, "Sobe", rubber, (3.2, 0.4, 4.1), (-1.8, 4.72, 0), 0.4, plane="XZ", bevel=0.08, segments=1)
    soft(m, "Sobe", BILL_DEEP, (2.8, 0.2, 3.7), (-1.8, 4.5, 0), 0.3, plane="XZ", bevel=0.05, segments=1)
    # a manivela do lado
    m.cylinder("Eixo", steel, 1.4, 0.3, pos=(-1.8, 8.3, 4.1), axis="Z", segments=8, **METAL)
    m.torus("Gira", GOLD_DARK, 1.35, 0.24, pos=(-1.8, 8.3, 4.6), rot=(90, 0, 0), segments=18, tube_segments=6, **METAL)
    for a in (0, 60, 120):
        rbox(m, "Gira", GOLD_DARK, (2.6, 0.28, 0.24), (-1.8, 8.3, 4.6), rot=(0, 0, a), **METAL)
    m.capsule("Gira", red, 0.7, 0.28, pos=(-1.8, 9.65, 5.1), rot=(90, 0, 0), segments=8, rings=2)
    # a folha embaixo do carimbo, a que sai e a rampa
    m.nota((-1.8, 3.4, 0), w=3.8, d=2.1)
    m.nota((1.95, 3.18, 0), (0, 0, -19), w=3.0, d=1.6, label="Nota")
    with m.em((3.0, 1.75, 0), (0, 0, -42)):
        soft(m, "Rampa", WOOD, (4.2, 0.3, 4.0), (0, 0, 0), 0.2, plane="XZ", bevel=0.1, segments=1)
        for s in (-1, 1):
            soft(m, "Rampa", DARK, (4.3, 0.7, 0.36), (0, 0.16, s * 2.0), 0.16, bevel=0.1, segments=1)
        m.nota((0.5, 0.24, 0.2), (0, 9, 0), w=2.7)
    # o balde de tinta verde, a lata com pincel e a lanterna
    m.cylinder("Balde", steel, 1.5, 0.72, pos=(-3.6, 4.05, 2.5), radius2=0.92, segments=14, **METAL)
    m.cylinder("Tinta", BILL, 0.1, 0.84, pos=(-3.6, 4.74, 2.5), segments=14)
    m.capsule("Tinta", BILL, 0.6, 0.2, pos=(-2.78, 4.3, 2.35), segments=7, rings=2)
    m.torus("Alca", INK, 0.86, 0.07, pos=(-3.6, 4.8, 2.5), rot=(0, 30, 60), segments=14, tube_segments=4)
    crate(m, 2.6, 0, -4.9, 1.8, 1.7, 1.8, turn=14, color=c(150, 96, 56))
    m.maco((2.6, 1.7, -4.9), 30, w=1.8, d=1.0)
    m.capsule("Lanterna", c(255, 214, 90), 0.5, 0.4, pos=(-0.7, 7.5, -3.1), segments=8, rings=2, **NEON)
    m.cylinder("Lanterna2", INK, 0.24, 0.5, pos=(-0.7, 8.15, -3.1), segments=10)
    m.cylinder("Lanterna2", INK, 0.24, 0.5, pos=(-0.7, 6.88, -3.1), segments=10)
    m.tube("Gancho", INK, [(-1.3, 8.5, -3.1), (-0.8, 8.7, -3.1), (-0.7, 8.3, -3.1)], 0.09, segments=5)
    m.pilha(5.6, rows=((-1.3, 0, 6), (1.25, 0, -8), (0.1, 1, 4)))
    return m.done()


def impressora():
    cream, teal, deep = c(255, 244, 222), c(24, 190, 196), c(12, 120, 140)
    m = Maquina(2, (1.75, 3.0, 0), (1, -0.3, 0), gira=((-1.8, 2.7, 4.85), (0, 0, 1)))
    # o corpo gordo, o pé e a tampa
    soft(m, "Pe", INK, (6.4, 0.8, 8.0), (-1.6, 0.4, 0), 0.8, plane="XZ", bevel=0.2)
    soft(m, "Corpo", cream, (6.8, 4.2, 9.0), (-1.7, 2.75, 0), 1.2, plane="ZY", bevel=0.7)
    soft(m, "Faixa", teal, (6.9, 0.8, 9.12), (-1.7, 1.35, 0), 0.3, plane="ZY", bevel=0.3)
    soft(m, "Tampa", teal, (5.6, 1.5, 7.8), (-1.9, 5.15, 0), 0.7, rot=(0, 0, -4), plane="ZY", bevel=0.5)
    # a boca, com a nota de língua, e a bandeja que segura as notas
    soft(m, "Boca", teal, (0.9, 2.1, 6.8), (1.45, 3.05, 0), 0.9, plane="ZY", bevel=0.36)
    soft(m, "Goela", INK, (1.0, 1.2, 5.7), (1.5, 3.05, 0), 0.5, plane="ZY", bevel=0.06, segments=1)
    m.nota((2.55, 2.82, 0), (0, 0, -15), w=4.3, d=2.1, label="Nota")
    with m.em((3.7, 1.55, 0), (0, 0, -14)):
        soft(m, "Bandeja", deep, (4.0, 0.4, 6.0), (0, 0, 0), 0.7, plane="XZ", bevel=0.16)
        for s in (-1, 1):
            soft(m, "Bandeja", teal, (4.0, 0.9, 0.5), (0, 0.3, s * 2.9), 0.3, bevel=0.2)
        for k, (dz, turn) in enumerate(((0.2, 4), (-0.3, -7), (0.15, 9))):
            m.nota((0.1, 0.3 + 0.16 * k, dz), (0, turn, 0), w=4.0, d=2.0)
    # os olhos, que olham as notas, e as sobrancelhas
    for s in (-1, 1):
        eye(m, "Olho", (0.75, 5.9, s * 1.7), 1.25, look=(-0.28, -s * 0.14))
        m.capsule("Sobrancelha", deep, 1.5, 0.24, pos=(1.2, 7.2, s * 1.75), rot=(90 - s * 14, 0, 0), segments=8, rings=2)
    # o alimentador de trás: a prancha, o papel branco e a folha de notas ainda sem cortar
    with m.em((-4.5, 7.6, 0), (0, 0, 16)):
        soft(m, "Prancha", deep, (0.5, 6.4, 6.6), (0, 0, 0), 0.8, plane="ZY", bevel=0.18)
        soft(m, "Papel", WHITE, (0.3, 5.8, 5.6), (0.4, 0.35, 0), 0.2, plane="ZY", bevel=0.06, segments=1)
        for row in range(3):
            for s in (-1, 1):
                m.nota((0.6, 2.45 - 1.65 * row, s * 1.34), (0, 0, 90), w=2.4, d=1.4)
    # o painel com a tela e os botões
    with m.em((0.2, 4.7, 3.55), (0, 0, -24)):
        soft(m, "Painel", INK, (2.2, 0.5, 1.7), (0, 0.35, 0), 0.3, plane="XZ", bevel=0.14)
        for k, (color, label) in enumerate(((RED, "PiscaA"), (c(70, 240, 120), "PiscaB"), (c(255, 214, 40), "PiscaA"))):
            m.cylinder(label, color, 0.3, 0.27, pos=(0.62 - 0.62 * k, 0.68, 0), segments=10, bevel=0.06, **NEON)
    # os tanques de tinta de um lado, com os canos entrando no corpo
    for k, color in enumerate((c(24, 200, 255), c(255, 60, 150), c(255, 220, 40), c(60, 220, 100))):
        x = -4.2 + 1.55 * k
        m.capsule("Tanque", color, 2.0, 0.68, pos=(x, 2.7, -5.35), segments=12, rings=3)
        m.cylinder("Tampinha", INK, 0.42, 0.5, pos=(x, 4.5, -5.35), segments=12, bevel=0.08)
        m.cylinder("Tampinha", INK, 0.9, 0.74, pos=(x, 1.2, -5.35), segments=12, bevel=0.1)
        m.tube("Cano", color, [(x, 4.6, -5.35), (x, 5.35, -5.2), (x, 5.5, -4.4), (x, 4.9, -3.9)], 0.17, segments=6)
    soft(m, "Suporte", deep, (6.6, 0.8, 1.9), (-1.9, 0.4, -5.35), 0.4, plane="XZ", bevel=0.18)
    # a engrenagem do outro lado
    m.cylinder("Gira", GOLD, 0.5, 1.45, pos=(-1.8, 2.7, 4.85), axis="Z", segments=18, bevel=0.08, **METAL)
    for k in range(8):
        a = 45 * k
        rbox(m, "Gira", GOLD, (0.66, 0.6, 0.5), (-1.8 + 1.6 * math.cos(math.radians(a)), 2.7 + 1.6 * math.sin(math.radians(a)), 4.85), rot=(0, 0, a), **METAL)
    m.cylinder("Gira", GOLD_DARK, 0.62, 0.7, pos=(-1.8, 2.7, 4.85), axis="Z", segments=12, **METAL)
    m.pilha(7.3, rows=((-1.4, 0, -5), (1.3, 0, 10), (0, 1, 3)))
    return m.done()


def lavadora():
    body, blue, deep, foam = c(238, 246, 255), c(52, 148, 255), c(20, 74, 176), c(255, 255, 255)
    m = Maquina(3, (1.7, 7.35, 0), (1, 0.15, 0), gira=((1.75, 3.7, 0), (1, 0, 0)))
    for x in (-3.8, 0.6):
        for s in (-1, 1):
            m.cylinder("Pe", INK, 0.5, 0.56, pos=(x, 0.25, s * 2.9), segments=10)
    soft(m, "Corpo", body, (6.4, 8.2, 7.8), (-1.6, 4.5, 0), 1.1, plane="ZY", bevel=0.6)
    soft(m, "Faixa", blue, (6.5, 1.8, 7.9), (-1.6, 7.35, 0), 0.7, plane="ZY", bevel=0.55)
    # a porta redonda com o dinheiro girando na água
    m.cylinder("Aro", blue, 0.7, 3.05, pos=(1.65, 3.7, 0), axis="X", segments=28, bevel=0.22)
    m.torus("Cromo", CHROME, 2.62, 0.26, pos=(1.98, 3.7, 0), rot=(0, 0, 90), segments=28, tube_segments=6, **METAL)
    m.cylinder("Tambor", deep, 0.8, 2.5, pos=(1.65, 3.7, 0), axis="X", segments=26)
    m.prism("Agua", c(110, 214, 255), [(2.42 * math.cos(math.radians(a)), 2.42 * math.sin(math.radians(a))) for a in range(180, 361, 15)], 0.2,
            pos=(2.02, 3.62, 0), rot=(0, 90, 0), plane="XY")
    for k in range(5):
        a = math.radians(72 * k + 20)
        with m.em((2.18, 3.7, 0), (math.degrees(a), 0, 0)):
            m.nota((0.02 * k, 0, 1.35), (0, 24 - 12 * k, 90), w=1.7, d=1.05, label="Gira")
    for k in range(6):
        a = math.radians(60 * k + 50)
        m.sphere("Gira", foam, 0.3 + 0.12 * (k % 2), pos=(2.2, 3.7 + 1.9 * math.sin(a), 1.9 * math.cos(a)), segments=8, rings=6)
    soft(m, "Trinco", CHROME, (0.5, 1.2, 0.5), (2.05, 3.7, 2.95), 0.2, plane="ZY", bevel=0.14, **METAL)
    # o painel: a boca das notas, a gaveta do sabão, o botão e as luzes
    m.boca(2.9, GOLD, turn=8)
    soft(m, "Gaveta", WHITE, (0.4, 0.9, 1.5), (1.68, 7.35, -2.75), 0.2, plane="ZY", bevel=0.12)
    soft(m, "Puxador", CHROME, (0.3, 0.22, 0.9), (1.95, 7.2, -2.75), 0.1, plane="ZY", bevel=0.06, segments=1, **METAL)
    m.cylinder("Botao", INK, 0.5, 0.62, pos=(1.75, 7.35, 2.85), axis="X", segments=16, bevel=0.12)
    rbox(m, "Risco", c(255, 214, 40), (0.6, 0.5, 0.14), (1.8, 7.55, 2.85))
    # a espuma transbordando em cima e no chão, e as bolhas que sobem
    rng = random.Random(3)
    for x, y, z, r in ((-1.2, 8.7, 2.3, 1.15), (0.2, 8.6, 1.4, 0.9), (0.6, 8.5, 2.7, 0.8), (-2.6, 8.7, 1.4, 0.95), (1.15, 7.9, 3.3, 0.62), (0.9, 8.65, 3.4, 0.6), (-0.6, 9.4, 1.6, 0.7),
                       (1.7, 0.5, 3.4, 0.85), (2.5, 0.35, 2.4, 0.6), (1.3, 0.4, 4.5, 0.6), (0.2, 0.5, 4.5, 0.8), (1.9, 0.4, -3.2, 0.7), (0.9, 0.4, -4.3, 0.75), (2.6, 0.3, -2.4, 0.45)):
        m.sphere("Espuma", foam, r, pos=(x, y, z), scale=(1.1, 0.86, 1.1), segments=10, rings=6)
    for x, y, z, r in ((-0.8, 10.6, 1.0, 0.46), (0.8, 10.2, 2.6, 0.34), (-1.8, 11.2, 2.4, 0.3)):
        m.sphere("Sobe", c(150, 232, 255), r, pos=(x, y, z), segments=10, rings=7)
        m.sphere("Sobe", WHITE, r * 0.26, pos=(x + r * 0.7, y + r * 0.5, z - r * 0.3), segments=5, rings=4)
    # a caixa de sabão
    with m.em((-1.6, 9.9, -2.1), (0, -14, 0)):
        soft(m, "Sabao", c(255, 128, 32), (1.7, 3.0, 2.5), (0, 0, 0), 0.16, plane="ZY", bevel=0.12, segments=1)
        m.prism("Sabao2", c(255, 220, 50), star(1.15, 0.7, 10), 0.14, pos=(0.88, 0.1, 0), rot=(0, 90, 0), plane="XY")
        m.cifrao((0.98, 0.1, 0), (0, 90, 0), 1.5, BILL_DEEP, 0.12)
    # o varal com as notas penduradas
    for s in (-1, 1):
        m.cylinder("Poste", PLANK, 12.6, 0.32, pos=(-1.6, 6.3, s * 7.0), segments=9)
        m.sphere("Ponta", RED, 0.5, pos=(-1.6, 12.8, s * 7.0), segments=10, rings=7)
        soft(m, "Base", WOOD, (2.4, 0.5, 2.4), (-1.6, 0.25, s * 7.0), 0.5, plane="XZ", bevel=0.18)
    rope = [(-1.6, 12.2 - 0.9 * math.sin(math.pi * k / 10), -7.0 + 1.4 * k) for k in range(11)]
    m.tube("Corda", WHITE, rope, 0.1, segments=5)
    for s in (-1, 1):
        # do poste ao chão, a corda do varal com mais notas, longe da máquina
        z = s * 5.7
        m.nota((-1.55, 10.5, z), (s * 3, 0, 90), w=1.5, d=2.4)
    for z, q in ((-3.6, 4), (3.8, -5), (0.1, 3)):
        y = 12.2 - 0.9 * math.sin(math.pi * (z + 7) / 14)
        with m.em((-1.55, y, z), (q, 0, 0)):
            m.nota((0, -0.62, 0), (0, 0, 90), w=2.3, d=1.2)
            for k in (-0.7, 0.7):
                soft(m, "Pregador", c(255, 90, 80), (0.34, 0.62, 0.22), (0, 0.05, k), 0.08, plane="XY", bevel=0.05, segments=1, steps=1)
    for z in (-5.7, 5.7):
        soft(m, "Pregador", c(255, 200, 40), (0.34, 0.62, 0.22), (-1.55, 11.75, z), 0.08, plane="XY", bevel=0.05, segments=1, steps=1)
    m.pilha(6.0, rows=((-1.4, 0, 8), (1.3, 0, -6), (0, 1, -4)), coins=((4.9, 3.2, 0.7, 0),))
    return m.done()


def porquinho():
    pink, deep, light = c(255, 142, 176), c(240, 92, 142), c(255, 188, 208)
    m = Maquina(4, (3.35, 3.35, 0), (1, -0.45, 0))
    # o prato de ouro
    m.cylinder("Prato", GOLD, 0.6, 5.2, pos=(-1.2, 0.3, 0), segments=30, bevel=0.2, **METAL)
    m.cylinder("Prato", c(120, 60, 200), 0.3, 4.6, pos=(-1.2, 0.68, 0), segments=30, bevel=0.1)
    # as patas, o corpo, o rabo
    for x in (-3.4, 0.9):
        for s in (-1, 1):
            m.capsule("Pata", pink, 1.2, 1.05, pos=(x, 1.95, s * 2.1), segments=12, rings=3)
            m.cylinder("Casco", deep, 0.6, 1.02, pos=(x, 1.1, s * 2.1), segments=12, bevel=0.14)
    m.sphere("Corpo", pink, 4.2, pos=(-1.4, 5.7, 0), scale=(1.08, 0.94, 1.0), segments=26, rings=16)
    m.tube("Rabo", deep, [(-5.7, 6.0, 0), (-6.5, 6.4, 0.5), (-6.7, 7.2, 0), (-6.1, 7.4, -0.5), (-6.2, 6.6, -0.6), (-7.0, 6.5, -0.2)], 0.28, segments=7)
    # o focinho e a boca de onde a nota sai
    m.cylinder("Focinho", light, 1.5, 1.7, pos=(3.0, 5.3, 0), axis="X", segments=20, bevel=0.3)
    for s in (-1, 1):
        m.capsule("Narina", deep, 0.5, 0.3, pos=(3.72, 5.3, s * 0.62), segments=8, rings=2)
    m.boca(2.7, deep, h=0.44, turn=-14, mat={})
    # as pilhas de moeda no prato
    for x, z, h in ((-3.0, 4.0, 4), (-1.6, 4.35, 3), (-2.9, -4.0, 3), (-1.5, -4.3, 5)):
        for k in range(h):
            m.cylinder("Pilha", GOLD if k % 2 else c(255, 226, 90), 0.3, 0.62, pos=(x + 0.05 * math.sin(k * 2.1), 0.98 + 0.3 * k, z), segments=12, **METAL)
    # as orelhas, as bochechas e a máscara de ladrão
    for s in (-1, 1):
        with m.em((0.5, 9.0, s * 2.35), (s * 26, 0, -16)):
            m.lathe("Orelha", pink, [(0.0, -0.4), (1.15, -0.1), (1.05, 0.7), (0.5, 1.7), (0.0, 2.1)], scale=(0.5, 1, 1), segments=12)
            m.lathe("OrelhaDentro", deep, [(0.0, 0.0), (0.76, 0.1), (0.64, 0.7), (0.0, 1.6)], pos=(0.24, 0, 0), scale=(0.46, 1, 1), segments=10)
        m.sphere("Bochecha", deep, 0.7, pos=(1.75, 4.9, s * 2.75), scale=(0.5, 0.8, 1), segments=10, rings=7)
        eye(m, "Olho", (2.5, 7.1, s * 1.46), 0.9, look=(-0.1, -s * 0.1))
        m.sphere("No", INK, 0.8, pos=(-3.8, 8.3, s * 0.6), scale=(0.7, 0.7, 1), segments=8, rings=6)
    band = [(math.sqrt(1 - t * t) * 4.2, 4.2 * t) for t in (0.14, 0.24, 0.34, 0.44, 0.52)]
    band = [(band[0][0] - 0.3, band[0][1])] + [(q + 0.14, y) for q, y in band] + [(band[-1][0] - 0.3, band[-1][1])]
    m.lathe("Mascara", INK, band, pos=(-1.4, 5.7, 0), scale=(1.08, 0.94, 1.0), segments=26)
    # a fenda de cima com a moeda entrando
    soft(m, "FendaMoeda", INK, (0.7, 0.3, 3.2), (-1.4, 9.62, 0), 0.3, plane="XZ", bevel=0.08, segments=1)
    m.cylinder("Sobe", GOLD, 0.5, 1.75, pos=(-1.4, 10.8, 0), axis="X", segments=24, bevel=0.12, **METAL)
    m.cylinder("Sobe", GOLD_DARK, 0.56, 1.32, pos=(-1.4, 10.8, 0), axis="X", segments=22, **METAL)
    m.cifrao((-1.08, 10.8, 0), (0, 90, 0), 2.1, c(255, 240, 140), 0.2, label="Sobe", **METAL)
    m.pilha(6.4, rows=((-1.4, 0, 6), (1.3, 0, -8), (0, 1, 5)), coins=((5.2, 3.3, 0.8, 0), (5.0, 3.4, 0.7, 24), (4.9, -3.4, 0.8, 0)))
    m.moeda((5.2, 0.36, 3.2), r=0.76)
    return m.done()


def chiclete():
    red, deep, glass = c(240, 44, 60), c(170, 16, 44), c(170, 226, 255)
    m = Maquina(5, (2.75, 2.75, 0), (1, -0.4, 0), gira=((2.62, 5.25, 0), (1, 0, 0)))
    # o pé, a coluna e o corpo vermelho
    m.lathe("Base", red, [(0.0, 0.0), (4.3, 0.0), (4.4, 0.5), (4.1, 0.95), (3.0, 1.35), (2.75, 1.8), (2.75, 5.6), (3.3, 6.1), (3.5, 6.5), (0.0, 6.5)], pos=(-0.9, 0, 0), segments=28)
    m.torus("Friso", GOLD, 4.3, 0.22, pos=(-0.9, 0.5, 0), segments=28, tube_segments=5, **METAL)
    m.torus("Friso", GOLD, 3.45, 0.26, pos=(-0.9, 6.45, 0), segments=28, tube_segments=6, **METAL)
    # a chapa da frente com o botão de girar e a boca
    soft(m, "Chapa", CHROME, (0.9, 4.2, 3.6), (1.65, 4.05, 0), 0.7, plane="ZY", bevel=0.22, **METAL)
    m.cylinder("Disco", GOLD_DARK, 0.4, 1.02, pos=(2.2, 5.25, 0), axis="X", segments=18, bevel=0.1, **METAL)
    soft(m, "Gira", GOLD, (0.6, 0.6, 1.9), (2.62, 5.25, 0), 0.28, plane="ZY", bevel=0.18, **METAL)
    m.boca(2.6, GOLD, h=0.8, turn=-10)
    # o globo: as moedas amontoadas dentro das costelas de ouro
    cy = 10.1
    m.dome("Fundo", glass, 3.3, pos=(-0.9, cy, 0), segments=24, rings=5)
    m.dome("Monte", GOLD_DARK, 3.36, pos=(-0.9, cy + 0.5, 0), rot=(180, 0, 0), segments=20, rings=5, **METAL)
    m.dome("Monte", GOLD_DARK, 3.32, 0.5, pos=(-0.9, cy + 0.5, 0), segments=20, rings=2, **METAL)
    rng = random.Random(11)
    n = 72
    for k in range(n):
        y = 1 - 2 * (k + 0.5) / n
        if y > 0.3:
            continue
        r, a = math.sqrt(1 - y * y), k * 2.39996
        d = (r * math.cos(a), y, r * math.sin(a))
        p = (-0.9 + 3.34 * d[0], cy + 3.34 * d[1], 3.34 * d[2])
        yaw, pitch = math.degrees(math.atan2(-d[2], d[0])), math.degrees(math.asin(max(-1, min(1, d[1]))))
        with m.em(p, (0, yaw, 0)):
            with m.em((0, 0, 0), (rng.uniform(-14, 14), 0, pitch - 90 + rng.uniform(-18, 18))):
                if k % 5 == 2:
                    m.sphere("Bola", (c(60, 220, 110), c(255, 70, 160), c(60, 150, 255))[k % 3], 0.66, segments=12, rings=8)
                else:
                    m.cylinder("Moeda", GOLD if k % 2 else c(255, 226, 90), 0.34, 0.86, segments=14, bevel=0.06, **METAL)
                    m.cylinder("Moeda", GOLD_DARK, 0.42, 0.56, segments=10, **METAL)
    for a in (45, 135):
        m.torus("Costela", GOLD, 3.86, 0.17, pos=(-0.9, cy, 0), rot=(90, a, 0), segments=26, tube_segments=4, **METAL)
    m.tube("Brilho", WHITE, [(1.35, cy + 2.35, -1.75), (1.85, cy + 1.75, -2.05), (2.05, cy + 1.0, -2.3)], 0.17, segments=6)
    # a tampa com a bola em cima e o letreiro que pisca
    m.lathe("Tampa", red, [(0.0, 0.0), (2.5, 0.0), (2.6, 0.35), (2.2, 0.9), (1.2, 1.35), (0.0, 1.5)], pos=(-0.9, cy + 2.95, 0), segments=26)
    m.torus("Friso", GOLD, 2.5, 0.22, pos=(-0.9, cy + 3.1, 0), segments=26, tube_segments=5, **METAL)
    m.sphere("Bolinha", GOLD, 0.72, pos=(-0.9, cy + 4.85, 0), segments=14, rings=9, **METAL)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.sphere("PiscaA" if k % 2 == 0 else "PiscaB", c(255, 240, 140), 0.32, pos=(-0.9 + 3.42 * math.cos(a), 5.9, 3.42 * math.sin(a)), segments=8, rings=6, **NEON) if abs(a - math.pi) > 0.1 else None
    m.luzes((-0.9, 1.05, 0), 3.75, 14, skip=lambda a: math.cos(a) > 0.8)
    for s in (-1, 1):
        m.medalha((-0.9, 3.8, s * 2.72), 1.1, turn=0 if s > 0 else 180)
    # as pilhas de moeda dos lados
    for s in (-1, 1):
        for x, z, h in ((0.6, 5.0, 6), (-1.2, 5.3, 4), (2.2, 4.7, 3)):
            for k in range(h):
                m.cylinder("Pilha", GOLD if k % 2 else GOLD_DARK, 0.36, 0.78, pos=(x + 0.05 * math.sin(k * 2.1), 0.18 + 0.36 * k, s * z + 0.05 * math.cos(k * 1.7)), segments=11, **METAL)
    m.pilha(6.3, rows=((-1.4, 0, -6), (1.3, 0, 7), (0, 1, -3)))
    return m.done()


def sapo():
    skin, deep, belly, gum, mouth = c(96, 210, 84), c(40, 146, 66), c(240, 250, 176), c(255, 104, 140), c(132, 22, 52)
    m = Maquina(6, (3.3, 6.05, 0), (1, 0.2, 0))
    # a vitória-régia
    pad = [(0.6, 0.0)] + [(5.5 * math.cos(math.radians(a)), 5.7 * math.sin(math.radians(a))) for a in range(196, 526, 15)]
    m.prism("Folha", c(30, 120, 84), pad, 0.4, pos=(-1.2, 0.2, 0), plane="XZ", bevel=0.12)
    m.prism("Folha", c(52, 160, 100), [(u * 0.86, v * 0.86) for u, v in pad], 0.12, pos=(-1.2, 0.42, 0), plane="XZ")
    m.tube("FolhaOuro", GOLD, [(-1.2 + u * 0.97, 0.42, v * 0.97) for u, v in pad[1:]], 0.15, segments=5, **METAL)
    # o corpo sentado, a barriga e as coxas
    m.sphere("Corpo", skin, 3.7, pos=(-2.0, 3.3, 0), scale=(1.0, 0.92, 1.08), segments=20, rings=11)
    m.sphere("Barriga", belly, 3.2, pos=(-1.1, 3.0, 0), scale=(1.0, 0.9, 0.98), segments=16, rings=9)
    for s in (-1, 1):
        m.sphere("Coxa", skin, 1.9, pos=(-3.0, 2.1, s * 3.7), scale=(1.25, 1.0, 0.8), segments=12, rings=8)
        m.capsule("Pe", deep, 2.0, 0.55, pos=(-1.2, 0.75, s * 4.5), rot=(0, 0, 90), segments=10, rings=2)
        m.tube("Braco", skin, [(-0.4, 4.4, s * 3.1), (0.8, 2.8, s * 3.7), (1.5, 1.0, s * 3.2)], [0.85, 0.72, 0.62], segments=9)
        for k in (-1, 0, 1):
            m.sphere("Dedo", deep, 0.5, pos=(2.05 - 0.2 * abs(k), 0.72, s * 3.2 + 0.72 * k), scale=(1.4, 0.7, 0.8), segments=8, rings=6)
            m.sphere("Dedo", deep, 0.42, pos=(0.35, 0.68, s * 4.5 + 0.55 * k), scale=(1.3, 0.7, 0.8), segments=8, rings=5)
    # a boca enorme: a queixada, a goela e a cabeça por cima
    m.dome("Queixo", skin, 4.1, 1.9, pos=(-1.0, 5.4, 0), rot=(180, 0, 0), scale=(1.0, 1, 1.12), segments=24, rings=4)
    m.cylinder("Goela", mouth, 1.3, 3.8, pos=(-1.1, 5.9, 0), segments=24)
    m.dome("Cabeca", skin, 4.15, 2.6, pos=(-1.0, 6.5, 0), scale=(1.0, 1, 1.12), segments=24, rings=5)
    for y, q in ((5.42, 4.12), (6.48, 4.16)):
        lip = [(-1.0 + q * math.cos(2 * math.pi * k / 28), y, 1.12 * q * math.sin(2 * math.pi * k / 28)) for k in range(28)]
        m.loop("Labio", deep, lip, 0.26, normal=(0, 1, 0), segments=6)
    # os olhos no alto, com a pálpebra, a coroa do príncipe e as pintas
    for s in (-1, 1):
        m.sphere("Orbita", skin, 1.62, pos=(-0.5, 8.75, s * 2.3), segments=14, rings=9)
        eye(m, "Olho", (0.25, 9.1, s * 2.3), 1.36, look=(-0.2, -s * 0.12), white=c(255, 246, 170))
        m.dome("Palpebra", deep, 1.56, 1.2, pos=(0.05, 9.3, s * 2.3), rot=(s * 12, 0, 14), segments=16, rings=4)
        m.sphere("Narina", deep, 0.2, pos=(2.75, 7.35, s * 0.6), segments=6, rings=5)
        m.sphere("Bochecha", gum, 0.62, pos=(1.95, 7.1, s * 3.0), scale=(0.5, 0.75, 1), segments=10, rings=6)
        for x, y, z, q in ((-3.6, 8.1, 1.6, 0.6), (-4.4, 7.2, 2.4, 0.45), (-3.0, 7.5, 3.6, 0.5)):
            m.sphere("Pinta", deep, q, pos=(x, y, s * z), scale=(1, 0.6, 1), segments=9, rings=6)
    with m.em((-1.0, 9.0, 0)):
        m.lathe("Sobe", GOLD, [(0.0, 0.0), (1.15, 0.0), (1.25, 0.3), (1.4, 1.1), (1.15, 1.1), (1.0, 0.3), (0.0, 0.3)], segments=18, **METAL)
        m.sphere("Sobe", c(150, 40, 190), 1.05, pos=(0, 0.6, 0), scale=(1, 0.9, 1), segments=12, rings=8)
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.lathe("Sobe", GOLD, [(0.0, 0.0), (0.46, 0.0), (0.0, 1.2)], pos=(1.28 * math.cos(a), 0.95, 1.28 * math.sin(a)), segments=6, **METAL)
            m.sphere("Sobe", (c(255, 50, 90), c(70, 190, 255))[k % 2], 0.25, pos=(1.28 * math.cos(a), 2.2, 1.28 * math.sin(a)), segments=8, rings=6)
            m.sphere("Sobe", (c(70, 190, 255), c(255, 50, 90))[k % 2], 0.22, pos=(1.4 * math.cos(a + 0.5), 0.62, 1.4 * math.sin(a + 0.5)), segments=7, rings=5)
    # a corrente com a medalha, que aparece dos dois lados da língua
    chain = [(-1.0 + 3.5 * math.cos(math.radians(a)), 4.0 - 0.9 * math.cos(math.radians(a)), 3.5 * math.sin(math.radians(a))) for a in range(-80, 81, 10)]
    for k, p in enumerate(chain):
        m.torus("Corrente", GOLD, 0.34, 0.13, pos=p, rot=(90 if k % 2 else 0, 80 - 10 * k, 0), segments=9, tube_segments=4, **METAL)
    for k, (x, y, z) in enumerate(((3.6, 4.6, 3.6), (0.6, 7.6, 6.0), (2.4, 9.4, -4.8), (-3.2, 5.6, -5.6), (4.8, 7.6, -3.0))):
        m.sphere("PiscaA" if k % 2 else "PiscaB", c(230, 255, 120), 0.24, pos=(x, y, z), segments=7, rings=5, **NEON)
    # a língua, que é uma tira de notas até o chão
    path = [(1.6, 6.0), (3.4, 6.15), (4.7, 5.55), (5.5, 4.3), (5.95, 2.9), (6.6, 1.55), (7.9, 0.75)]
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        n, tilt = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        soft(m, "Lingua", gum, (n + 0.35, 0.34, 3.3), (mx, my, 0), 0.3, rot=(0, 0, tilt), plane="XZ", bevel=0.12, segments=1, steps=2)
        m.nota((mx - 0.22 * math.sin(math.radians(tilt)), my + 0.22 * math.cos(math.radians(tilt)), 0), (0, 0, tilt), w=2.8, d=min(1.45, n - 0.08), label="Notas")
    m.nota((3.1, 6.42, 0), (0, 0, 6), w=2.6, d=1.35, label="Nota")
    # a flor de lótus e as moedas
    for k in range(7):
        a = 360 * k / 7
        with m.em((-4.6, 0.6, 4.3), (0, a, 0)):
            m.lathe("Petala", c(255, 160, 210), [(0.0, 0.0), (0.42, 0.5), (0.3, 1.1), (0.0, 1.5)], pos=(0.35, 0, 0), rot=(0, 0, -42), scale=(0.5, 1, 1), segments=7)
    m.sphere("Miolo", c(255, 220, 70), 0.42, pos=(-4.6, 0.95, 4.3), segments=8, rings=6)
    m.tesouro((1.9, 0, -5.0), 1.5, 4, gems=(c(255, 60, 130), c(80, 200, 255)))
    # as taboas do brejo, atrás
    for x, z, h in ((-6.2, 3.2, 6.4), (-6.8, 2.3, 5.2), (-6.4, -3.0, 5.8)):
        m.tube("Junco", c(70, 170, 70), [(x, 0.2, z), (x - 0.1, h * 0.6, z), (x + 0.2, h, z + 0.2)], 0.13, segments=5)
        m.capsule("Taboa", c(140, 80, 44), 1.1, 0.34, pos=(x + 0.12, h * 0.94, z + 0.14), segments=8, rings=2)
    m.pilha(7.6, z=3.2, rows=((-0.6, 0, 20), (0.4, 1, 6)))
    m.pilha(7.4, z=-3.3, rows=((0.4, 0, -16), (0.2, 1, 10)))
    return m.done()


def rolo(m, pos, turn=0.0, r=0.62, length=1.9):
    """O bolo de notas enrolado, com a cinta e o miolo aparecendo na ponta."""
    with m.em(pos, (0, turn, 0)):
        m.cylinder("Rolo", BILL, length, r, axis="X", segments=11)
        m.cylinder("Rolo2", PALE, length + 0.05, r * 0.72, axis="X", segments=9)
        m.cylinder("Rolo3", BILL_DEEP, length + 0.09, r * 0.42, axis="X", segments=6)
        m.cylinder("Cinta", BAND, length * 0.3, r + 0.05, axis="X", segments=11)


def canhao():
    iron, dark, red, wine = c(70, 62, 128), c(38, 32, 78), c(232, 56, 60), c(150, 26, 48)
    m = Maquina(7, (3.05, 7.45, 0), (0.9, 0.44, 0))
    m.cylinder("Chao", c(150, 140, 170), 0.4, 5.6, pos=(-1.4, 0.2, 0), segments=30, bevel=0.14)
    m.cylinder("Chao", c(190, 182, 210), 0.14, 4.9, pos=(-1.4, 0.44, 0), segments=30)
    m.torus("ChaoOuro", GOLD, 5.45, 0.2, pos=(-1.4, 0.4, 0), segments=30, tube_segments=5, **METAL)
    m.luzes((-1.4, 0.6, 0), 5.1, 16)
    # o carro do canhão
    for s in (-1, 1):
        soft(m, "Carro", red, (7.2, 1.7, 0.9), (-2.6, 3.1, s * 2.25), 0.6, rot=(0, 0, 24), bevel=0.26)
        soft(m, "Carro", red, (3.0, 2.0, 0.9), (-1.0, 4.5, s * 2.25), 0.8, bevel=0.26)
        # a roda grande
        z = s * 3.55
        m.torus("Aro", WOOD, 2.35, 0.42, pos=(-1.2, 3.1, z), rot=(90, 0, 0), segments=24, tube_segments=7)
        m.torus("AroOuro", GOLD, 2.78, 0.2, pos=(-1.2, 3.1, z), rot=(90, 0, 0), segments=24, tube_segments=5, **METAL)
        for a in (0, 45, 90, 135):
            m.capsule("Raio", PLANK, 4.0, 0.25, pos=(-1.2, 3.1, z), rot=(0, 0, a), segments=7, rings=1)
        m.cylinder("Cubo", GOLD, 1.2, 0.8, pos=(-1.2, 3.1, z), axis="Z", segments=14, bevel=0.16, **METAL)
        m.prism("Estrela", red, star(0.62, 0.5, 5), 0.16, pos=(-1.2, 3.1, z + s * 0.64), rot=(0, 0, 18), plane="XY", bevel=0.04)
        for k in range(8):
            a = math.radians(45 * k + 22)
            m.sphere("Rebite", GOLD, 0.19, pos=(-1.2 + 2.35 * math.cos(a), 3.1 + 2.35 * math.sin(a), z + s * 0.4), segments=6, rings=5, **METAL)
        for x, y in ((-5.2, 1.95), (-3.6, 2.7), (0.1, 5.0), (-1.9, 5.0)):
            m.sphere("Rebite", GOLD, 0.24, pos=(x, y, s * 2.74), segments=7, rings=5, **METAL)
    m.cylinder("Eixo", dark, 7.0, 0.42, pos=(-1.2, 3.1, 0), axis="Z", segments=10)
    soft(m, "Travessa", wine, (1.1, 0.9, 5.4), (-5.4, 1.9, 0), 0.36, plane="ZY", bevel=0.2)
    # o cano, apontado para o alto
    with m.em((-1.4, 5.35, 0), (0, 0, 26)):
        prof = [(0.0, -4.5), (1.1, -4.35), (2.0, -3.7), (2.45, -2.6), (2.35, -1.2), (2.05, 0.4), (1.85, 2.4), (2.0, 3.0), (2.55, 3.6), (2.7, 4.3), (2.5, 4.9), (2.05, 5.0), (0.0, 5.0)]
        m.lathe("Cano", iron, prof, rot=(0, 0, -90), segments=24)
        m.cylinder("Alma", c(20, 16, 40), 0.24, 1.95, pos=(4.95, 0, 0), axis="X", segments=22)
        for x, q in ((-2.5, 2.46), (0.5, 2.06), (3.6, 2.6)):
            m.torus("Anel", GOLD, q, 0.24, pos=(x, 0, 0), rot=(0, 0, 90), segments=24, tube_segments=6, **METAL)
        m.sphere("Bola", GOLD, 0.8, pos=(-5.1, 0, 0), segments=14, rings=9, **METAL)
        for k in range(12):
            a = 2 * math.pi * k / 12
            m.sphere("Rebite", GOLD, 0.2, pos=(4.3, 2.72 * math.cos(a), 2.72 * math.sin(a)), segments=6, rings=5, **METAL)
        for s in (-1, 1):
            with m.em((-0.9, 0.5, s * 2.16), (-s * 12, 0, 0)):
                m.cylinder("Moedona", GOLD, 0.4, 1.15, axis="Z", segments=18, bevel=0.08, **METAL)
                m.cifrao((0, 0, s * 0.24), (0, 0 if s > 0 else 180, 0), 1.6, c(255, 246, 170), 0.2)
        # o leque de notas saindo da boca
        for k, (a, z, y) in enumerate(((14, 1.05, 0.5), (-10, -1.0, 0.6), (4, 0.0, 1.1), (20, 0.5, -0.7), (-18, -0.6, -0.6), (-4, 0.1, 0.2), (24, 1.1, -0.2))):
            m.nota((5.7 + 0.24 * (k % 3), y, z), (a * 1.5, -a, a), w=1.7, d=2.0)
        # o pavio aceso
        m.tube("Pavio", c(250, 236, 200), [(-3.2, 2.0, 0), (-3.3, 2.8, 0.1), (-3.9, 3.3, 0.3), (-4.4, 3.3, 0.1)], 0.16, segments=6)
        m.prism("PiscaA", c(255, 214, 60), star(0.95, 0.45, 8), 0.3, pos=(-4.8, 3.4, 0.1), rot=(0, 60, 20), plane="XY", **NEON)
        m.prism("PiscaB", c(255, 110, 40), star(0.7, 0.45, 8), 0.4, pos=(-4.8, 3.4, 0.1), rot=(0, 60, 40), plane="XY", **NEON)
    m.nota((3.35, 7.6, 0), (0, 0, 26), w=2.4, d=1.5, label="Nota")
    # a munição: os rolos de dinheiro empilhados dos dois lados
    for s in (-1, 1):
        for row in range(3):
            for k in range(3 - row):
                rolo(m, (2.7, 0.66 + 1.08 * row, s * (3.35 + 1.3 * k + 0.65 * row)))
    m.tesouro((-5.0, 0.4, 3.4), 1.3, 7, gems=(c(80, 220, 255),))
    # a bandeira
    m.cylinder("Mastro", GOLD, 8.6, 0.18, pos=(-6.0, 5.0, -2.2), segments=8, **METAL)
    m.sphere("Mastro", GOLD, 0.42, pos=(-6.0, 9.4, -2.2), segments=10, rings=7, **METAL)
    m.prism("Bandeira", c(60, 200, 100), [(0.0, -1.3), (3.4, -0.9), (2.5, 0.0), (3.4, 0.9), (0.0, 1.3)], 0.24, pos=(-6.0, 7.8, -2.4), rot=(0, 90, 0), plane="XY", bevel=0.05)
    m.cifrao((-5.84, 7.8, -3.5), (0, 90, 0), 1.6, WHITE, 0.2)
    m.pilha(6.3, rows=((-1.4, 0, 5), (1.3, 0, -7), (0, 1, 8)))
    return m.done()


def fabrica():
    brick, cream, roof, steel, dark, smoke = c(236, 104, 66), c(255, 238, 206), c(40, 120, 190), c(180, 192, 214), c(52, 58, 80), c(150, 240, 160)
    m = Maquina(8, (1.75, 2.75, 0), (1, 0.1, 0), gira=((1.5, 6.1, -2.75), (1, 0, 0)))
    soft(m, "Piso", c(120, 128, 150), (8.8, 0.5, 10.6), (-2.0, 0.25, 0), 0.8, plane="XZ", bevel=0.16)
    # o prédio, o friso e o telhado em serra
    soft(m, "Predio", brick, (6.8, 7.0, 9.2), (-2.2, 3.9, 0), 0.5, plane="ZY", bevel=0.3)
    for y in (0.95, 7.3):
        soft(m, "Friso", cream, (7.2, 0.7, 9.6), (-2.2, y, 0), 0.3, plane="ZY", bevel=0.2, segments=1)
    for k in range(3):
        z = -3.05 + 3.05 * k
        m.prism("Telhado", roof, lp.rounded_outline([(-1.5, 0.0), (1.5, 0.0), (1.5, 2.5)], 0.12, 1), 6.6, pos=(-2.2, 7.6, z), rot=(0, 90, 0), plane="XY", bevel=0.12)
        m.prism("Vidro", c(190, 240, 255), [(-0.8, 0.45), (1.05, 0.45), (1.05, 1.95)], 6.8, pos=(-2.2, 7.6, z), rot=(0, 90, 0), plane="XY")
        rbox(m, "Cumeeira", GOLD, (6.9, 0.26, 0.4), (-2.2, 10.12, z - 1.42), **METAL)
    # o letreiro do telhado, com as lâmpadas
    for s in (-1, 1):
        m.cylinder("Haste", steel, 2.4, 0.16, pos=(0.7, 8.6, s * 1.1), segments=7, **METAL)
    m.cylinder("Letreiro", c(30, 36, 70), 0.6, 1.9, pos=(0.8, 10.9, 0), axis="X", segments=26, bevel=0.14)
    m.torus("LetreiroOuro", GOLD, 1.9, 0.2, pos=(0.9, 10.9, 0), rot=(0, 0, 90), segments=26, tube_segments=5, **METAL)
    m.cifrao((1.2, 10.9, 0), (0, 90, 0), 2.3, c(110, 255, 150), 0.26, label="PiscaA", **NEON)
    for k in range(12):
        a = 2 * math.pi * k / 12
        m.sphere("PiscaA" if k % 2 else "PiscaB", c(255, 240, 150), 0.2, pos=(1.16, 10.9 + 1.58 * math.cos(a), 1.58 * math.sin(a)), segments=6, rings=5, **NEON)
    # o guindaste do outro lado, com o maço pendurado
    m.cylinder("Guindaste", c(255, 206, 40), 8.4, 0.34, pos=(0.2, 4.4, 5.9), segments=8)
    soft(m, "Guindaste", c(255, 206, 40), (6.0, 0.6, 0.6), (2.0, 8.6, 5.9), 0.2, bevel=0.12, segments=1)
    soft(m, "Contrapeso", dark, (1.2, 1.3, 1.1), (-0.8, 8.3, 5.9), 0.3, bevel=0.14, segments=1)
    m.tube("Guindaste", c(255, 206, 40), [(0.2, 9.0, 5.9), (0.2, 10.2, 5.9), (4.4, 8.9, 5.9)], 0.13, segments=5)
    m.sphere("PiscaB", c(255, 70, 70), 0.3, pos=(0.2, 10.4, 5.9), segments=8, rings=6, **NEON)
    m.cylinder("Sobe", INK, 2.4, 0.07, pos=(4.4, 7.2, 5.9), segments=5)
    soft(m, "Sobe", BILL, (1.3, 0.8, 2.3), (4.4, 5.6, 5.9), 0.12, bevel=0.07, segments=1, steps=1)
    soft(m, "Sobe", BAND, (1.4, 0.9, 0.6), (4.4, 5.6, 5.9), 0.12, bevel=0.05, segments=1, steps=1)
    soft(m, "Guindaste", dark, (1.6, 0.5, 1.6), (0.2, 0.25, 5.9), 0.3, plane="XZ", bevel=0.14, segments=1)
    # tijolinhos soltos na parede
    for x, y, z in ((1.24, 2.6, 3.9), (1.24, 3.1, 3.3), (1.24, 6.3, 3.9), (1.24, 5.0, -4.0), (1.24, 1.9, -3.9), (1.24, 4.5, 4.0)):
        soft(m, "Tijolo", c(255, 146, 96), (0.16, 0.4, 0.95), (x, y, z), 0.1, plane="ZY", bevel=0.05, segments=1, steps=1)
    # o portão de onde sai a esteira, com a faixa amarela e preta
    soft(m, "Portao", c(255, 206, 40), (0.9, 4.0, 4.4), (1.2, 2.6, 0), 0.5, plane="ZY", bevel=0.2)
    soft(m, "Escuro", INK, (1.0, 3.2, 3.5), (1.24, 2.4, 0), 0.3, plane="ZY", bevel=0.05, segments=1)
    for k in range(5):
        rbox(m, "Listra", INK, (0.95, 0.62, 0.34), (1.22, 4.28, -1.6 + 0.8 * k), rot=(34, 0, 0))
    # a esteira com os maços
    soft(m, "Lona", dark, (6.4, 0.5, 2.9), (4.3, 1.75, 0), 0.24, plane="XY", bevel=0.08, segments=1)
    for s in (-1, 1):
        soft(m, "Trilho", steel, (6.6, 0.6, 0.4), (4.3, 1.85, s * 1.6), 0.28, bevel=0.14, **METAL)
        for x in (2.6, 6.6):
            m.cylinder("Pe", steel, 1.6, 0.26, pos=(x, 0.8, s * 1.55), segments=8, **METAL)
    for k in range(7):
        m.cylinder("Roda", c(255, 206, 40), 3.6, 0.16, pos=(1.9 + 0.8 * k, 1.85, 0), axis="Z", segments=8)
    m.nota((2.4, 2.45, 0), (0, 0, 4), w=2.3, d=1.3, label="Nota")
    for x, turn in ((4.2, 6), (6.2, -8)):
        m.maco((x, 2.0, 0), turn, w=2.2, d=1.2, h=0.75)
    # a engrenagem que gira e a moeda da fachada
    for q, w, color in ((1.3, 0.5, GOLD), (0.75, 0.64, GOLD_DARK)):
        m.cylinder("Gira", color, w, q, pos=(1.5, 6.1, -2.75), axis="X", segments=16, bevel=0.06, **METAL)
    for k in range(8):
        a = math.radians(45 * k)
        rbox(m, "Gira", GOLD, (0.5, 0.56, 0.6), (1.5, 6.1 + 1.44 * math.sin(a), -2.75 + 1.44 * math.cos(a)), rot=(-45 * k, 0, 0), **METAL)
    m.cylinder("Moedona", GOLD, 0.5, 1.5, pos=(1.4, 6.1, 2.6), axis="X", segments=20, bevel=0.1, **METAL)
    m.cylinder("Moedona", GOLD_DARK, 0.56, 1.16, pos=(1.4, 6.1, 2.6), axis="X", segments=18, **METAL)
    m.cifrao((1.72, 6.1, 2.6), (0, 90, 0), 1.75, c(255, 246, 170), 0.22)
    # as janelas acesas dos lados
    for s in (-1, 1):
        for k, x in enumerate((-4.2, -2.2, -0.2)):
            soft(m, "Caixilho", cream, (1.5, 2.1, 0.3), (x, 4.6, s * 4.62), 0.24, bevel=0.08, segments=1)
            soft(m, "PiscaA" if (k + (s > 0)) % 2 else "PiscaB", c(255, 232, 110), (1.05, 1.6, 0.36), (x, 4.6, s * 4.63), 0.16, bevel=0.04, segments=1, steps=1, **NEON)
    # as chaminés listradas e a fumaça verde
    for z, top in ((-2.6, 13.0), (2.4, 11.6)):
        m.cylinder("Chamine", cream, top - 7.2, 1.05, pos=(-4.3, (top + 7.2) / 2, z), radius2=0.8, segments=14)
        for k in range(2):
            y = 9.0 + 1.9 * k
            if y < top - 0.8:
                m.cylinder("Listra2", RED, 0.8, 1.1 - 0.06 * k, pos=(-4.3, y, z), segments=14, bevel=0.06)
        m.cylinder("Boca", RED, 0.6, 1.08, pos=(-4.3, top, z), segments=14, bevel=0.14)
        m.torus("BocaOuro", GOLD, 1.08, 0.16, pos=(-4.3, top - 0.36, z), segments=14, tube_segments=5, **METAL)
        m.cylinder("Fuligem", dark, 0.64, 0.7, pos=(-4.3, top + 0.02, z), segments=12)
        for dx, dy, dz, q in ((0.1, 1.0, 0.1, 0.72), (-0.5, 1.9, 0.5, 0.95), (0.5, 2.5, -0.2, 0.62)):
            m.sphere("Sobe", smoke, q, pos=(-4.3 + dx, top + dy, z + dz), scale=(1.1, 0.9, 1.1), segments=10, rings=7)
    # os canos do lado e o tambor de tinta
    for k, color in enumerate((c(60, 210, 110), c(255, 206, 40))):
        x = -3.4 + 1.9 * k
        m.tube("Cano", color, [(x, 7.2, -4.7), (x, 6.6, -5.5), (x, 3.4, -5.6), (x, 1.4, -5.6)], 0.34, segments=8)
        m.cylinder("Tambor", color, 1.7, 0.86, pos=(x, 0.95, -5.7), segments=14, bevel=0.12)
        for y in (0.5, 1.4):
            m.torus("Tambor2", dark, 0.86, 0.09, pos=(x, y, -5.7), segments=14, tube_segments=4)
    m.pilha(8.0, z=-3.0, rows=((-0.7, 0, 8), (0.5, 1, -4)))
    m.pilha(5.0, z=3.4, rows=((-0.4, 0, -10), (0.9, 0, 80), (0.2, 1, 12)))
    return m.done()


def arvore():
    bark, bark2, leaf, leaf2, pot = c(170, 104, 60), c(124, 70, 44), c(44, 158, 76), c(84, 200, 92), c(232, 60, 74)
    m = Maquina(9, (0.95, 4.75, 0), (1, -0.1, 0))
    # o vaso com o friso de ouro
    m.lathe("Vaso", pot, [(0.0, 0.0), (2.9, 0.0), (3.5, 1.9), (3.9, 2.1), (3.95, 2.9), (3.4, 3.0), (3.2, 2.7), (0.0, 2.7)], pos=(-1.6, 0, 0), segments=26)
    m.torus("FrisoVaso", GOLD, 3.96, 0.2, pos=(-1.6, 2.5, 0), segments=26, tube_segments=5, **METAL)
    m.torus("FrisoVaso", GOLD, 3.0, 0.24, pos=(-1.6, 0.25, 0), segments=26, tube_segments=5, **METAL)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        gem(m, "Joia", (c(80, 220, 255), c(255, 214, 60), c(120, 255, 140))[k % 3], 0.34, (-1.6 + 3.74 * math.cos(a), 1.75, 3.74 * math.sin(a)), sides=6)
    m.dome("Terra", c(92, 58, 44), 3.3, 0.7, pos=(-1.6, 2.6, 0), segments=20, rings=3)
    m.medalha((1.72, 1.2, 0), 1.15)
    # o tronco com cara, as raízes e os galhos
    m.tube("Tronco", bark, [(-1.6, 2.6, 0), (-1.5, 4.4, 0), (-1.7, 6.4, 0.1), (-1.6, 8.6, 0)], [2.5, 1.95, 1.75, 1.6], segments=14)
    for a in (20, 95, 160, 235, 300):
        q = math.radians(a)
        m.tube("Raiz", bark2, [(-1.6 + 1.4 * math.cos(q), 4.0, 1.4 * math.sin(q)), (-1.6 + 2.3 * math.cos(q), 3.4, 2.3 * math.sin(q)), (-1.6 + 3.1 * math.cos(q), 2.9, 3.1 * math.sin(q))], [0.6, 0.5, 0.3], segments=7)
    for z, y, dz in ((1.0, 7.4, 4.2), (-1.0, 7.0, -4.3)):
        m.tube("Galho", bark, [(-1.6, y, z), (-1.4, y + 1.0, z + dz * 0.45), (-1.4, y + 2.4, z + dz * 0.8)], [0.8, 0.62, 0.5], segments=8)
    for s in (-1, 1):
        eye(m, "Olho", (-0.05, 6.75, s * 0.84), 0.76, look=(-0.16, -s * 0.12))
        m.capsule("Sobrancelha", bark2, 0.9, 0.22, pos=(0.35, 7.75, s * 0.9), rot=(90 - s * 16, 0, 0), segments=7, rings=2)
    m.capsule("Nariz", bark2, 0.5, 0.34, pos=(0.4, 5.8, 0), rot=(0, 0, 60), segments=8, rings=2)
    m.boca(2.5, bark2, h=0.6, turn=0, mat={})
    # a copa: as bolas de folha e as notas de folha, viradas para fora
    balls = ((-1.6, 11.6, 0, 3.3), (-1.2, 10.2, 3.6, 2.5), (-1.2, 10.1, -3.7, 2.5), (0.8, 10.7, 0.2, 2.4), (-3.9, 10.5, 0.2, 2.6), (-1.5, 13.2, 1.7, 2.0), (-1.7, 12.9, -2.0, 2.1))
    for k, (x, y, z, q) in enumerate(balls):
        m.sphere("Copa" if k % 2 == 0 else "CopaClara", leaf if k % 2 == 0 else leaf2, q, pos=(x, y, z), scale=(1, 0.9, 1), segments=13, rings=8)
    rng = random.Random(9)
    for x, y, z, q in balls:
        for k in range(7):
            for _ in range(60):
                yaw, pitch = rng.uniform(-100, 100), rng.uniform(-25, 70)
                d = (math.cos(math.radians(pitch)) * math.cos(math.radians(yaw)), math.sin(math.radians(pitch)), -math.cos(math.radians(pitch)) * math.sin(math.radians(yaw)))
                p = (x + d[0] * q * 1.02, y + d[1] * q * 0.94, z + d[2] * q * 1.02)
                if all(math.dist(p, b[:3]) > b[3] * 0.98 for b in balls if b[:3] != (x, y, z)):
                    with m.em(p, (0, yaw, 0)), m.em((0, 0, 0), (rng.uniform(-30, 30), 0, pitch - 70)):
                        m.nota((0.25, 0, 0), w=2.2, d=1.15, simples=k % 2 == 0, tom=OURO if k == 3 else None)
                    break
    # as frutas de moeda penduradas
    for x, y, z in ((0.9, 7.4, 3.6), (0.8, 7.3, -3.7), (-0.8, 7.2, 5.5), (-1.0, 7.1, -5.6)):
        m.capsule("Cabo", bark2, 1.0, 0.1, pos=(x, y + 1.3, z), segments=5, rings=1)
        m.cylinder("Sobe", GOLD, 0.4, 1.0, pos=(x, y, z), axis="X", segments=18, bevel=0.09, **METAL)
        m.cylinder("Sobe", GOLD_DARK, 0.46, 0.76, pos=(x, y, z), axis="X", segments=16, **METAL)
        m.cifrao((x + 0.24, y, z), (0, 90, 0), 1.1, c(255, 246, 170), 0.12, label="Sobe")
    for k, (x, y, z) in enumerate(((3.4, 9.2, 2.6), (3.2, 12.0, -2.6), (2.6, 6.0, -4.6), (0.4, 15.4, 1.0), (1.6, 13.6, 4.4), (2.4, 5.6, 4.8), (-0.6, 14.6, -4.0))):
        m.sphere("PiscaA" if k % 2 else "PiscaB", c(255, 250, 150), 0.26, pos=(x, y, z), segments=7, rings=5, **NEON)
    # os cogumelos, o tesouro e o passarinho no galho
    for x, z, q in ((2.7, -4.2, 0.9), (3.5, -3.5, 0.62), (2.0, -5.0, 0.55)):
        m.cylinder("Talo", c(255, 240, 214), 0.9 * q, 0.34 * q, pos=(x, 0.45 * q, z), segments=8)
        m.dome("Chapeu", c(240, 50, 70), 0.9 * q, 0.7 * q, pos=(x, 0.8 * q, z), segments=14, rings=4)
        for a in (0.2, 1.7, 3.3, 4.9):
            m.sphere("Pintinha", WHITE, 0.16 * q, pos=(x + 0.55 * q * math.cos(a), 1.3 * q, z + 0.55 * q * math.sin(a)), segments=6, rings=4)
    m.tesouro((-4.9, 0, 3.6), 1.5, 9, gems=(c(255, 70, 150),))
    # o regador e a graminha
    with m.em((1.6, 0, 5.0), (0, 40, 0)):
        m.cylinder("Regador", c(70, 160, 255), 1.7, 0.95, pos=(0, 0.85, 0), radius2=0.8, segments=14, bevel=0.1)
        m.tube("Regador", c(70, 160, 255), [(0.7, 0.7, 0), (1.6, 1.5, 0), (2.0, 2.0, 0)], [0.3, 0.2, 0.18], segments=7)
        m.cylinder("Bico", GOLD, 0.24, 0.42, pos=(2.1, 2.1, 0), rot=(0, 0, -45), segments=10, **METAL)
        m.torus("AlcaRegador", c(40, 110, 220), 0.72, 0.13, pos=(-0.5, 1.7, 0), rot=(90, 0, 0), segments=14, tube_segments=5)
    m.pilha(5.0, rows=((-1.4, 0, 9), (1.3, 0, -5), (0, 1, 6), (-0.1, 2, -8)))
    return m.done()


def leao():
    gold, pale, deep, mane, mane2, mane3, cream = c(255, 204, 50), c(255, 234, 140), c(214, 134, 20), c(255, 150, 36), c(232, 92, 28), c(160, 40, 30), c(255, 246, 222)
    m = Maquina(10, (3.05, 4.95, 0), (1, -0.15, 0), gira=((-4.1, 7.6, 0), (1, 0, 0)))
    # o altar de dois degraus: mármore, ouro, veludo e as lâmpadas; o tapete vermelho desce para a frente
    m.cylinder("Altar", cream, 0.7, 6.1, pos=(-1.4, 0.35, 0), segments=36, bevel=0.18)
    m.torus("Friso", gold, 5.75, 0.2, pos=(-1.4, 0.74, 0), segments=36, tube_segments=5, **METAL)
    m.cylinder("Altar2", c(196, 26, 66), 0.8, 5.0, pos=(-1.4, 1.1, 0), segments=32, bevel=0.14)
    m.torus("Friso", gold, 5.0, 0.24, pos=(-1.4, 1.44, 0), segments=32, tube_segments=5, **METAL)
    m.luzes((-1.4, 0.86, 0), 5.38, 14, skip=lambda a: math.cos(a) > 0.93)
    for x, y, d in ((3.4, 1.12, 1.7), (4.6, 0.8, 1.5)):
        soft(m, "Tapete", c(226, 34, 70), (d, 0.3, 2.6), (x, y, 0), 0.1, plane="XZ", bevel=0.08, segments=1, steps=1)
    # o sol de ouro que gira atrás: os raios, as notas e as pedras nas pontas
    for k in range(16):
        with m.em((-4.1, 7.6, 0), (22.5 * k, 0, 0)):
            tall = 6.9 if k % 2 == 0 else 5.6
            m.prism("Gira", gold if k % 2 == 0 else pale, [(-0.72, 3.6), (0.72, 3.6), (0.0, tall)], 0.34, rot=(0, 90, 0), plane="XY", bevel=0.05, **METAL)
            if k % 4 == 0:
                m.nota((0, 6.5, 0), (0, 0, 90), w=2.1, d=1.2, label="Gira", simples=True)
            elif k % 4 == 2:
                m.sphere("Gira", c(255, 60, 110), 0.38, pos=(0, 6.8, 0), segments=8, rings=6)
    # a juba: três voltas de mechas gordas
    for count, radius, size, tall, color, x, off in ((13, 3.3, 1.2, 3.5, mane3, -3.2, 0.5), (13, 3.0, 1.15, 2.9, mane2, -2.4, 0.0), (12, 2.75, 1.05, 2.3, mane, -1.5, 0.5)):
        for k in range(count):
            a = 360 * (k + off) / count
            with m.em((x, 7.3, 0), (a, 0, 0)):
                m.lathe("Juba", color, [(0.0, -0.8), (size, -0.1), (size * 0.92, 0.6), (size * 0.5, tall * 0.66), (0.0, tall)], pos=(0, radius, 0), rot=(0, 0, -14), scale=(0.62, 1, 1), segments=9)
    # a cabeça, o focinho e a boca aberta
    m.sphere("Cabeca", gold, 3.6, pos=(-0.9, 7.4, 0), scale=(0.94, 0.98, 1.04), segments=22, rings=13, **METAL)
    m.sphere("Queixo", gold, 1.95, pos=(0.95, 4.1, 0), scale=(1.05, 0.6, 1.05), segments=16, rings=9, **METAL)
    for z, y, q in ((0, 3.0, 1.0), (-0.75, 3.35, 0.8), (0.75, 3.35, 0.8)):
        m.lathe("Barba", mane2 if z else mane, [(0.0, -1.5 * q), (0.62 * q, -0.3), (0.6 * q, 0.4), (0.0, 0.8)], pos=(1.3, y + 0.3, z), segments=9)
    soft(m, "Goela", c(120, 14, 40), (2.2, 1.8, 3.1), (1.35, 5.05, 0), 0.6, plane="ZY", bevel=0.2)
    for s in (-1, 1):
        m.sphere("Focinho", pale, 1.55, pos=(1.85, 6.25, s * 1.02), scale=(1.0, 0.72, 1.0), segments=16, rings=10)
        m.lathe("Presa", WHITE, [(0.0, -1.0), (0.32, 0.1), (0.0, 0.1)], pos=(2.9, 5.5, s * 1.2), segments=8)
        m.lathe("Presa", WHITE, [(0.0, 0.75), (0.27, 0.0), (0.0, 0.0)], pos=(2.55, 4.45, s * 1.0), segments=8)
        for k in range(3):
            m.sphere("Bigode", deep, 0.13, pos=(3.12 - 0.14 * k, 6.3 + 0.24 * (k % 2), s * (1.25 + 0.38 * k)), segments=6, rings=5)
        # os olhos bravos, as sobrancelhas e as orelhas
        eye(m, "Olho", (1.85, 8.35, s * 1.46), 0.92, look=(-0.1, -s * 0.1), pupil=c(14, 128, 74))
        soft(m, "Sobrancelha", mane3, (0.7, 0.66, 2.1), (2.25, 9.35, s * 1.42), 0.28, rot=(s * -20, 0, 0), plane="ZY", bevel=0.2)
        m.sphere("Orelha", gold, 1.2, pos=(-0.8, 10.3, s * 2.75), scale=(0.6, 1, 1), segments=12, rings=8, **METAL)
        m.sphere("OrelhaDentro", mane, 0.78, pos=(-0.32, 10.3, s * 2.75), scale=(0.5, 1, 1), segments=10, rings=7)
        # as patas em cima do altar, com as unhas e a pulseira de ouro
        m.capsule("Pata", gold, 2.2, 1.0, pos=(1.0, 2.5, s * 3.1), rot=(0, 0, 90), segments=12, rings=3, **METAL)
        m.torus("Pulseira", c(210, 30, 70), 1.02, 0.2, pos=(0.7, 2.5, s * 3.1), rot=(0, 0, 90), segments=16, tube_segments=5)
        for k in (-1, 0, 1):
            m.sphere("Dedo", pale, 0.55, pos=(2.75, 2.2, s * 3.1 + 0.66 * k), segments=10, rings=7)
            m.lathe("Unha", WHITE, [(0.0, -0.4), (0.16, 0.0), (0.0, 0.1)], pos=(3.22, 2.05, s * 3.1 + 0.66 * k), rot=(0, 0, 40), segments=6)
        # as colunas com o diamante que flutua
        m.cylinder("Coluna", cream, 4.6, 0.7, pos=(0.0, 2.6, s * 6.7), segments=14)
        for y in (0.3, 4.9):
            m.cylinder("Capitel", gold, 0.6, 1.15, pos=(0.0, y, s * 6.7), segments=16, bevel=0.16, **METAL)
        m.torus("Capitel", gold, 0.74, 0.12, pos=(0.0, 1.0, s * 6.7), segments=14, tube_segments=4, **METAL)
        m.luzes((0.0, 4.95, s * 6.7), 1.12, 5, size=0.2)
        gem(m, "Sobe", (c(90, 224, 255), c(255, 70, 176))[s > 0], 1.25, (0.0, 7.0, s * 6.7), sides=8)
        # o tesouro na frente
        m.tesouro((4.2, 0, s * 4.4), 1.65, 3 + s, gems=(c(60, 235, 140), c(160, 100, 255), c(255, 70, 120)))
    m.prism("Nariz", c(150, 30, 60), lp.rounded_outline([(-0.85, 0.44), (0.85, 0.44), (0.0, -0.58)], 0.2, 2), 0.6, pos=(3.22, 7.05, 0), rot=(0, 90, 0), plane="XY", bevel=0.14)
    m.nota((3.6, 4.85, 0), (0, 0, -9), w=2.6, d=1.8, label="Nota")
    # a coroa: o aro, o veludo, as pontas com as pedras e a joia da testa
    y = 10.55
    m.lathe("Coroa", gold, [(0.0, 0.0), (2.15, 0.0), (2.35, 0.25), (2.3, 0.7), (2.45, 1.7), (2.15, 1.7), (1.95, 0.7), (0.0, 0.7)], pos=(-0.9, y - 0.15, 0), segments=24, **METAL)
    m.torus("Coroa", pale, 2.34, 0.17, pos=(-0.9, y + 0.1, 0), segments=24, tube_segments=5, **METAL)
    m.sphere("Veludo", c(140, 30, 190), 2.0, pos=(-0.9, y + 1.1, 0), scale=(1, 0.86, 1), segments=16, rings=9)
    for k in range(8):
        a = 2 * math.pi * k / 8
        x, z = -0.9 + 2.28 * math.cos(a), 2.28 * math.sin(a)
        m.lathe("Coroa", gold, [(0.0, 0.0), (0.72, 0.0), (0.42, 0.7), (0.0, 1.9)], pos=(x, y + 1.35, z), segments=7, **METAL)
        m.sphere("Rubi", (c(255, 40, 84), c(60, 180, 255))[k % 2], 0.32, pos=(x, y + 3.35, z), segments=9, rings=6)
        b = a + math.pi / 8
        gem(m, "Pedra", (c(60, 235, 140), c(255, 70, 176))[k % 2], 0.36, (-0.9 + 2.42 * math.cos(b), y + 0.95, 2.42 * math.sin(b)), sides=6)
    m.sphere("Orbe", gold, 0.55, pos=(-0.9, y + 3.0, 0), segments=12, rings=8, **METAL)
    m.pilha(6.75, rows=((-1.45, 0, 6), (1.35, 0, -8), (-0.7, 1, -5), (0.8, 1, 9), (0, 2, 4)))
    return m.done()


# ---------------------------------------------------------------------------
# os visuais extras: a pessoa escolhe na base, valem o mesmo que a máquina do nível dela
# ---------------------------------------------------------------------------

def torradeira():
    body, shine, dark, bread, crust = c(255, 92, 84), c(255, 150, 130), c(48, 44, 66), c(255, 226, 164), c(206, 134, 62)
    m = Maquina(11, (0.2, 8.2, 0), (0.55, 1, 0), gira=((0.9, 2.5, 4.72), (0, 0, 1)))
    for x in (-4.0, 1.4):
        for s in (-1, 1):
            m.cylinder("Pe", dark, 0.7, 0.62, pos=(x, 0.35, s * 3.2), segments=12, bevel=0.12)
    # o corpo gordo, a faixa cromada e as duas fendas
    soft(m, "Corpo", body, (7.4, 6.4, 9.0), (-1.3, 3.9, 0), 2.3, plane="XY", bevel=0.7, steps=4)
    soft(m, "Cromo", CHROME, (7.6, 0.8, 9.2), (-1.3, 1.5, 0), 0.36, plane="ZY", bevel=0.24, **METAL)
    for x in (-2.7, 0.2):
        soft(m, "Aro", CHROME, (1.9, 0.4, 7.0), (x, 7.05, 0), 0.8, plane="XZ", bevel=0.12, **METAL)
        soft(m, "Escuro", INK, (1.25, 0.46, 6.3), (x, 7.08, 0), 0.5, plane="XZ", bevel=0.05, segments=1)
    # a cara feliz
    for s in (-1, 1):
        eye(m, "Olho", (2.0, 5.0, s * 1.75), 1.0, look=(0.2, -s * 0.1))
        m.sphere("Bochecha", shine, 0.7, pos=(2.42, 3.4, s * 2.9), scale=(0.3, 0.7, 1), segments=10, rings=7)
        m.capsule("Sobrancelha", dark, 1.1, 0.2, pos=(2.4, 6.45, s * 1.8), rot=(90 + s * 14, 0, 0), segments=7, rings=2)
    m.tube("Boca", dark, curva([(2.44, 3.5, -1.1), (2.5, 2.95, -0.6), (2.52, 2.75, 0), (2.5, 2.95, 0.6), (2.44, 3.5, 1.1)]), 0.2, segments=7)
    m.sphere("Lingua", c(255, 120, 150), 0.62, pos=(2.36, 3.0, 0), scale=(0.4, 0.55, 1), segments=10, rings=6)
    # o pão com a nota tostada e o maço de notas saltando da fenda da frente
    toast = lp.rounded_outline([(-2.5, -2.0), (2.5, -2.0), (2.5, 1.5), (2.9, 2.6), (-2.9, 2.6), (-2.5, 1.5)], 0.7, 3)
    m.prism("Sobe", crust, toast, 1.0, pos=(-2.7, 8.1, 0), rot=(0, 90, 0), plane="XY", bevel=0.2)
    m.prism("Sobe", bread, [(u * 0.84, v * 0.84) for u, v in toast], 1.1, pos=(-2.7, 8.1, 0), rot=(0, 90, 0), plane="XY", bevel=0.08)
    m.cifrao((-2.1, 8.4, 0), (0, 90, 0), 2.6, crust, 0.2, label="Sobe")
    for k, (z, a) in enumerate(((-1.7, 12), (1.6, -9))):
        m.nota((0.3, 7.9 + 0.3 * k, z), (a, 0, 80), w=2.7, d=2.4)
    m.nota((0.35, 8.3, 0), (0, 0, 76), w=2.7, d=2.6, label="Nota")
    # a alavanca e o botão do lado
    soft(m, "Trilho", dark, (0.6, 4.0, 0.3), (-1.6, 4.2, 4.5), 0.24, bevel=0.08, segments=1)
    soft(m, "Alavanca", GOLD, (1.8, 0.8, 1.2), (-1.6, 5.2, 4.9), 0.34, bevel=0.2, **METAL)
    m.cylinder("Gira", dark, 0.5, 0.95, pos=(0.9, 2.5, 4.72), axis="Z", segments=18, bevel=0.12)
    rbox(m, "Gira", c(255, 226, 90), (0.24, 1.0, 0.6), (0.9, 2.8, 4.72))
    for k, label in enumerate(("PiscaA", "PiscaB", "PiscaA")):
        m.sphere(label, (c(255, 90, 80), c(255, 220, 70), c(90, 240, 130))[k], 0.3, pos=(2.45, 1.5, -1.4 + 1.4 * k), segments=8, rings=6, **NEON)
    # o prato com as torradas de dinheiro, o pote de geleia verde e a faca
    m.lathe("Prato", WHITE, [(0.0, 0.0), (1.5, 0.0), (2.4, 0.5), (2.3, 0.6), (1.4, 0.2), (0.0, 0.2)], pos=(3.2, 0, -5.4), segments=24)
    for k in range(3):
        with m.em((3.2 + 0.1 * k, 0.5 + 0.5 * k, -5.4), (0, 14 - 16 * k, 0)):
            soft(m, "Torrada", crust, (2.4, 0.46, 2.4), (0, 0, 0), 0.5, plane="XZ", bevel=0.1, segments=1)
            soft(m, "Miolo", bread, (2.0, 0.52, 2.0), (0, 0, 0), 0.4, plane="XZ", bevel=0.05, segments=1)
    m.nota((3.4, 1.84, -5.4), (0, -20, 0), w=1.9, d=1.1)
    m.cylinder("Pote", c(120, 230, 130), 1.7, 0.95, pos=(3.2, 0.85, 5.3), segments=16, bevel=0.16)
    m.cylinder("Rotulo", WHITE, 0.9, 0.98, pos=(3.2, 0.8, 5.3), segments=16)
    m.cylinder("TampaPote", RED, 0.5, 1.05, pos=(3.2, 1.9, 5.3), segments=16, bevel=0.12)
    m.cifrao((4.2, 0.8, 5.3), (0, 90, 0), 0.8, BILL_DEEP, 0.1)
    m.pilha(6.0, rows=((-1.4, 0, 6), (1.3, 0, -8), (0, 1, 4)))
    return m.done()


def baleia():
    blue, deep, belly, water, sand = c(74, 164, 255), c(36, 104, 214), c(236, 246, 255), c(90, 224, 240), c(255, 226, 158)
    m = Maquina(12, (-1.3, 9.2, 0), (0.45, 1, 0))
    # a ilhota: a areia, a água e a espuma da beira
    m.cylinder("Areia", sand, 0.5, 6.0, pos=(-1.0, 0.25, 0), segments=30, bevel=0.2)
    m.cylinder("Agua", water, 0.3, 5.3, pos=(-1.0, 0.5, 0), segments=30, bevel=0.1)
    for k in range(11):
        a = 2 * math.pi * k / 11
        m.sphere("Espuma", WHITE, 0.5 + 0.16 * (k % 3), pos=(-1.0 + 4.7 * math.cos(a), 0.7, 4.7 * math.sin(a)), scale=(1.2, 0.5, 1.2), segments=9, rings=5)
    # o corpo de gota, a barriga com as pregas e a cauda erguida
    m.sphere("Corpo", blue, 4.1, pos=(-0.6, 4.4, 0), scale=(1.06, 0.92, 1.06), segments=26, rings=15)
    m.sphere("Barriga", belly, 3.5, pos=(0.75, 3.45, 0), scale=(1.0, 0.86, 1.06), segments=24, rings=13)

    def pele(y, z):  # o ponto da barriga nessa altura e nesse lado
        return (0.75 + 3.5 * math.sqrt(max(0, 1 - ((y - 3.45) / 3.01) ** 2 - (z / 3.71) ** 2)), y, z)
    for k in range(-2, 3):
        m.tube("Prega", c(176, 208, 244), [pele(2.9 - 0.45 * j, 0.95 * k * (1 - 0.06 * j)) for j in range(5)], 0.1, segments=5)
    m.tube("Cauda", blue, [(-3.4, 4.0, 0), (-5.2, 4.6, 0), (-6.2, 6.2, 0), (-6.3, 8.0, 0)], [2.4, 1.6, 0.95, 0.6], segments=14)
    for s in (-1, 1):
        with m.em((-6.3, 8.2, s * 0.3), (s * 24, 0, 0)):
            m.lathe("Cauda2", deep, [(0.0, -0.3), (0.9, 0.5), (1.15, 1.5), (0.7, 2.6), (0.0, 3.3)], rot=(s * 48, 0, 0), scale=(0.42, 1, 1), segments=12)
        with m.em((0.6, 2.9, s * 3.8), (s * 40, 0, -20)):
            m.lathe("Nadadeira", deep, [(0.0, 0.3), (0.85, 0.0), (1.0, -1.1), (0.6, -2.3), (0.0, -2.8)], scale=(1, 1, 0.42), segments=12)
        eye(m, "Olho", (2.55, 5.75, s * 1.9), 0.92, look=(0.0, -s * 0.12))
        m.sphere("Bochecha", c(255, 140, 180), 0.66, pos=(3.15, 4.3, s * 2.55), scale=(0.5, 0.6, 1), segments=10, rings=7)
        m.capsule("Sobrancelha", deep, 0.9, 0.17, pos=(2.65, 7.0, s * 1.9), rot=(90 + s * 16, 0, 0), segments=7, rings=2)
    m.tube("Sorriso", deep, [pele(3.75 + 0.2 * abs(0.4 * k) ** 2.2, 0.4 * k) for k in range(-5, 6)], 0.17, segments=6)
    # o quepe de capitão, de lado, e o respiro que jorra água e dinheiro
    with m.em((0.9, 8.0, 2.1), (22, 0, -14)):
        m.cylinder("Quepe", WHITE, 0.9, 1.25, pos=(0, 0.3, 0), radius2=1.5, segments=18, bevel=0.14)
        m.cylinder("Quepe2", c(30, 46, 110), 0.5, 1.28, pos=(0, -0.15, 0), segments=18)
        m.dome("Aba", INK, 1.1, 0.24, pos=(0.7, -0.3, 0), segments=14, rings=2)
        m.sphere("Ancora", GOLD, 0.34, pos=(1.3, 0.1, 0), segments=8, rings=6, **METAL)
    m.torus("Respiro", deep, 0.9, 0.26, pos=(-1.6, 8.1, 0), segments=16, tube_segments=6)
    m.cylinder("Jato", c(190, 246, 255), 2.4, 0.55, pos=(-1.6, 9.2, 0), radius2=0.85, segments=12)
    for k in range(6):
        a = math.radians(60 * k + 10)
        m.tube("Jato", c(150, 236, 255), [(-1.6, 10.0, 0), (-1.6 + 1.1 * math.cos(a), 11.6, 1.1 * math.sin(a)), (-1.6 + 2.1 * math.cos(a), 11.2, 2.1 * math.sin(a)), (-1.6 + 2.6 * math.cos(a), 10.0, 2.6 * math.sin(a))], [0.5, 0.42, 0.34, 0.24], segments=7)
        m.sphere("Sobe", c(190, 246, 255), 0.3, pos=(-1.6 + 2.9 * math.cos(a + 0.5), 11.4 + 0.5 * (k % 2), 2.9 * math.sin(a + 0.5)), segments=8, rings=6)
        if k % 2 == 0:
            m.nota((-1.6 + 1.8 * math.cos(a + 0.5), 12.2, 1.8 * math.sin(a + 0.5)), (20 * math.sin(a), 40 * k, 24), w=2.1, d=1.1)
    m.nota((-1.0, 10.6, 0), (0, 0, 58), w=2.1, d=1.4, label="Nota")
    # o balde, a estrela-do-mar, a concha e a boia
    m.prism("Estrela", c(255, 120, 90), star(0.95, 0.5, 5), 0.36, pos=(3.6, 0.7, -3.4), plane="XZ", bevel=0.12)
    m.torus("Boia", RED, 1.05, 0.4, pos=(2.9, 0.9, 4.6), rot=(0, 0, 18), segments=18, tube_segments=8)
    for a in (0, 90, 180, 270):
        m.sphere("BoiaBranca", WHITE, 0.5, pos=(2.9 + 1.05 * math.cos(math.radians(a)), 0.9 + 0.33 * math.cos(math.radians(a)), 4.6 + 1.05 * math.sin(math.radians(a))), segments=9, rings=6)
    m.tesouro((-3.6, 0.4, -4.4), 1.4, 6, gems=(c(255, 90, 150),))
    m.pilha(6.2, rows=((-1.4, 0, -6), (1.3, 0, 7), (0, 1, 3)))
    return m.done()


def robo():
    white, blue, dark, orange, glow = c(236, 242, 252), c(60, 110, 230), c(38, 42, 66), c(255, 142, 40), c(90, 240, 255)
    m = Maquina(13, (2.05, 3.7, 0), (1, -0.35, 0), gira=((-1.4, 14.0, 0), (0, 1, 0)))
    # as esteiras de tanque
    for s in (-1, 1):
        soft(m, "Lagarta", dark, (7.4, 2.3, 1.9), (-1.2, 1.2, s * 3.1), 1.1, bevel=0.2, steps=4)
        for x in (-3.6, -1.2, 1.2):
            m.cylinder("Roda", orange, 2.0, 0.66, pos=(x, 1.2, s * 3.1), axis="Z", segments=14, bevel=0.08)
            m.cylinder("Roda2", white, 2.1, 0.3, pos=(x, 1.2, s * 3.1), axis="Z", segments=10)
        for k in range(9):
            rbox(m, "Garra", c(70, 76, 106), (0.3, 0.2, 2.0), (-4.2 + 0.75 * k, 2.38, s * 3.1))
    # o corpo de caixa eletrônico: o visor, o teclado e a boca das notas
    soft(m, "Corpo", white, (5.4, 6.4, 6.0), (-1.4, 5.2, 0), 1.1, plane="ZY", bevel=0.5)
    soft(m, "Faixa", blue, (5.5, 1.0, 6.1), (-1.4, 7.4, 0), 0.4, plane="ZY", bevel=0.36)
    soft(m, "Visor", dark, (0.4, 2.0, 4.4), (1.35, 6.0, 0), 0.4, plane="ZY", bevel=0.12, segments=1)
    m.cifrao((1.62, 6.0, -1.1), (0, 90, 0), 1.4, glow, 0.14, label="PiscaA", **NEON)
    for k in range(4):
        rbox(m, "PiscaB" if k % 2 else "PiscaA", c(110, 255, 150), (0.14, 0.3 + 0.32 * k, 0.32), (1.6, 5.4 + 0.16 * k, 0.4 + 0.5 * k), **NEON)
    m.boca(3.6, GOLD, h=0.6, turn=-10)
    for row in range(2):
        for k in range(4):
            soft(m, "Tecla", (orange if (row, k) == (1, 3) else c(200, 212, 234)), (0.3, 0.32, 0.5), (1.4, 2.65 - 0.45 * row, -0.99 + 0.66 * k), 0.1, plane="ZY", bevel=0.06, segments=1, steps=1)
    # o pescoço, a cabeça de tela com o sorriso e a antena que gira
    m.cylinder("Pescoco", dark, 1.2, 0.8, pos=(-1.4, 8.8, 0), segments=12)
    soft(m, "Cabeca", white, (4.2, 3.8, 5.8), (-1.4, 11.1, 0), 1.3, plane="ZY", bevel=0.6)
    soft(m, "Rosto", dark, (0.5, 2.7, 4.7), (0.6, 11.1, 0), 0.9, plane="ZY", bevel=0.14, segments=1)
    for s in (-1, 1):
        m.capsule("Olho", glow, 0.7, 0.42, pos=(0.88, 11.5, s * 1.2), segments=12, rings=3, **NEON)
        m.cylinder("Orelha", orange, 0.7, 1.0, pos=(-1.4, 11.1, s * 3.1), axis="Z", segments=16, bevel=0.14)
        m.cylinder("Orelha2", white, 0.8, 0.5, pos=(-1.4, 11.1, s * 3.12), axis="Z", segments=12, bevel=0.08)
    m.tube("Olho", glow, [(0.88, 10.5, -0.8), (0.9, 10.15, -0.4), (0.9, 10.05, 0), (0.9, 10.15, 0.4), (0.88, 10.5, 0.8)], 0.13, segments=6, **NEON)
    m.cylinder("Antena", dark, 1.0, 0.16, pos=(-1.4, 13.4, 0), segments=7)
    m.dome("Gira", RED, 0.8, 1.0, pos=(-1.4, 13.75, 0), segments=14, rings=4, **NEON)
    soft(m, "Gira", WHITE, (0.5, 0.5, 1.7), (-1.4, 14.1, 0), 0.2, plane="ZY", bevel=0.1, segments=1)
    m.cylinder("AntenaBase", GOLD, 0.3, 0.98, pos=(-1.4, 13.7, 0), segments=16, bevel=0.08, **METAL)
    # os braços de mola com a mão segurando dinheiro
    for s in (-1, 1):
        m.sphere("Ombro", orange, 0.95, pos=(-1.4, 7.0, s * 3.5), segments=12, rings=8)
        path = [(-1.4, 7.0, s * 3.6), (-1.0, 6.2, s * 5.2), (0.6, 5.8, s * 6.0), (1.9, 6.7, s * 5.9)]
        m.tube("Braco", dark, curva(path), 0.4, segments=9)
        for (ax, ay, az), (bx, by, bz) in zip(path, path[1:]):
            for t in (0.25, 0.6, 0.95):
                m.sphere("Mola", c(150, 164, 200), 0.56, pos=(ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t), scale=(0.9, 0.9, 0.9), segments=8, rings=5)
        with m.em((2.2, 7.0, s * 5.9)):
            m.sphere("Mao", orange, 0.85, segments=12, rings=8)
            for a in (-0.6, 0.6):
                m.tube("Dedo", dark, [(0.4, 0.4, a), (1.1, 1.0, a * 1.2), (1.3, 1.9, a * 0.7)], 0.28, segments=7)
            if s < 0:
                m.maco((1.0, 1.5, 0), 0, w=2.2, d=1.1, h=0.7)
            else:
                for k in range(4):
                    m.nota((1.1, 2.0, 0), (24 * k - 36, 0, 90), w=1.3, d=2.4)
    m.tesouro((-5.2, 0, 4.6), 1.3, 5)
    crate(m, -5.4, 0, -4.6, 2.0, 1.8, 2.0, turn=12, color=c(90, 100, 150), edge=c(150, 162, 210))
    m.maco((-5.4, 1.8, -4.6), 24, w=1.9, d=1.1)
    m.pilha(5.6, rows=((-1.4, 0, 6), (1.3, 0, -8), (0, 1, 4)))
    return m.done()


def genio():
    skin, deep, sash, gold = c(150, 96, 255), c(104, 54, 214), c(255, 70, 130), c(255, 204, 60)
    m = Maquina(14, (4.7, 5.7, 0), (1, 0.45, 0))
    # a almofada com as borlas
    soft(m, "Almofada", c(214, 36, 84), (9.0, 1.5, 9.6), (-1.0, 0.75, 0), 1.6, plane="XZ", bevel=0.66, steps=4)
    for x in (-5.2, 3.2):
        for s in (-1, 1):
            m.sphere("Borla", gold, 0.5, pos=(x, 0.75, s * 4.5), segments=10, rings=7, **METAL)
            m.lathe("Borla", gold, [(0.0, 0.0), (0.3, 0.0), (0.5, -0.8), (0.0, -0.8)], pos=(x + (0.45 if x > 0 else -0.45), 0.85, s * 4.9), segments=8)
    # a lâmpada: o corpo, o pé, a alça, o bico e a tampa
    m.lathe("Lampada", gold, [(0.0, 1.4), (1.9, 1.4), (1.6, 1.8), (0.9, 2.1), (1.0, 2.4), (2.4, 3.0), (2.9, 3.9), (2.4, 4.7), (1.3, 5.1), (0.0, 5.2)], pos=(-0.8, 0, 0), scale=(1.15, 1, 1), segments=26, **METAL)
    m.torus("Lampada", c(255, 236, 140), 2.86, 0.17, pos=(-0.8, 3.9, 0), scale=(1.15, 1, 1), segments=26, tube_segments=5, **METAL)
    m.tube("Bico", gold, curva([(1.6, 3.7, 0), (3.0, 3.9, 0), (3.9, 4.7, 0), (4.6, 5.6, 0)]), [1.05, 1.0, 0.92, 0.82, 0.74, 0.68, 0.64, 0.62, 0.66, 0.76], segments=12, **METAL)
    m.sphere("Escuro", INK, 0.6, pos=(4.75, 5.85, 0), scale=(0.9, 0.5, 0.9), segments=12, rings=7)
    m.tube("Alca", gold, curva([(-3.6, 4.4, 0), (-5.2, 5.2, 0), (-5.7, 3.9, 0), (-4.9, 2.7, 0), (-3.4, 3.0, 0)]), 0.34, segments=8, **METAL)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        gem(m, "Joia", (c(80, 220, 255), c(255, 70, 130), c(100, 240, 140))[k % 3], 0.4, (-0.8 + 3.2 * math.cos(a), 3.25, 2.78 * math.sin(a)), sides=6)
    m.nota((4.9, 6.5, 0), (0, 0, 62), w=2.3, d=1.6, label="Nota")
    # a fumaça que vira o gênio
    for x, y, z, r in ((-0.9, 5.7, 0, 1.0), (-1.4, 6.6, 0.5, 1.2), (-1.0, 7.5, -0.4, 1.4)):
        m.sphere("Fumaca", deep, r, pos=(x, y, z), scale=(1.1, 0.8, 1.1), segments=14, rings=8)
    m.torus("Faixa", sash, 1.5, 0.46, pos=(-1.1, 8.4, 0), segments=20, tube_segments=7)
    m.lathe("Tronco", skin, [(0.0, 8.0), (1.3, 8.2), (1.9, 9.4), (2.5, 10.8), (2.0, 11.7), (0.9, 12.1), (0.0, 12.1)], pos=(-1.1, 0, 0), scale=(0.84, 1, 1.12), segments=20)
    m.torus("Colar", gold, 1.35, 0.26, pos=(-0.9, 11.7, 0), rot=(0, 0, -12), segments=18, tube_segments=6, **METAL)
    m.medalha((0.75, 10.9, 0), 0.72)
    # os braços: um cruzado na cintura e o outro soltando notas
    m.tube("Braco", skin, curva([(-1.1, 11.0, -2.5), (-0.6, 9.8, -3.9), (1.0, 9.6, -3.6), (2.3, 10.6, -3.2)]), [1.05, 1.02, 0.98, 0.93, 0.88, 0.8, 0.74, 0.7, 0.66, 0.62], segments=11)
    m.tube("Braco", skin, curva([(-1.1, 11.0, 2.5), (-1.0, 12.0, 4.2), (0.3, 13.2, 4.7), (1.4, 14.2, 4.4)]), [1.05, 1.02, 0.98, 0.93, 0.88, 0.8, 0.74, 0.7, 0.66, 0.62], segments=11)
    for x, y, z in ((1.7, 10.1, -3.4), (0.9, 13.75, 4.55)):
        m.torus("Pulseira", gold, 0.72, 0.26, pos=(x, y, z), rot=(0, 0, 45), segments=14, tube_segments=6, **METAL)
    m.sphere("Mao", skin, 0.8, pos=(2.7, 10.95, -3.1), segments=12, rings=8)
    m.sphere("Mao", skin, 0.8, pos=(1.7, 14.6, 4.35), segments=12, rings=8)
    for k in range(3):
        m.nota((2.4, 15.2 + 0.2 * k, 4.3), (28 * k - 28, 0, 70), w=1.3, d=2.3)
    m.maco((2.9, 11.6, -3.1), 0, w=2.0, d=1.1, h=0.7)
    # a cabeça: o sorriso, o cavanhaque, o turbante com a pena e os brincos
    m.sphere("Cabeca", skin, 1.9, pos=(-0.8, 13.7, 0), scale=(1, 1.02, 1.05), segments=20, rings=12)
    for s in (-1, 1):
        eye(m, "Olho", (0.6, 14.1, s * 0.78), 0.56, look=(-0.05, -s * 0.1))
        m.capsule("Sobrancelha", INK, 0.7, 0.15, pos=(0.92, 14.95, s * 0.8), rot=(90 + s * 16, 0, 0), segments=6, rings=2)
        m.sphere("Orelha", skin, 0.5, pos=(-0.8, 13.6, s * 1.95), segments=9, rings=6)
        m.torus("Brinco", gold, 0.34, 0.1, pos=(-0.7, 12.9, s * 2.15), rot=(90, 0, 0), segments=12, tube_segments=5, **METAL)
    m.sphere("Nariz", c(180, 130, 255), 0.42, pos=(1.1, 13.5, 0), segments=10, rings=7)
    m.prism("Sorriso", WHITE, [(-0.85, 0.2), (0.85, 0.2), (0.55, -0.35), (-0.55, -0.35)], 0.2, pos=(0.98, 12.85, 0), rot=(0, 90, 0), plane="XY", bevel=0.06)
    m.lathe("Barba", INK, [(0.0, -1.1), (0.4, -0.2), (0.0, 0.2)], pos=(0.8, 12.2, 0), segments=8)
    for y, q, t in ((15.5, 1.5, 0.56), (16.1, 1.2, 0.62), (16.65, 0.75, 0.56)):
        m.torus("Turbante", WHITE if t != 0.62 else sash, q, t, pos=(-0.95, y, 0), rot=(0, 0, 6), segments=18, tube_segments=7)
    m.sphere("Turbante", sash, 0.8, pos=(-1.0, 17.1, 0), segments=12, rings=8)
    gem(m, "Joia", c(80, 230, 255), 0.62, (1.05, 15.8, 0), sides=8, rot=(0, 0, -80))
    m.lathe("Pena", c(90, 230, 150), [(0.0, 0.0), (0.42, 0.7), (0.34, 1.6), (0.0, 2.4)], pos=(0.7, 16.3, 0), rot=(0, 0, -14), scale=(0.3, 1, 1), segments=9)
    for k, (x, y, z) in enumerate(((3.4, 8.2, 2.6), (2.4, 8.8, -5.4), (-4.2, 10.0, 3.6), (-4.4, 13.0, -2.6), (3.8, 12.8, 1.4))):
        m.prism("PiscaA" if k % 2 else "PiscaB", c(255, 244, 150), star(0.5, 0.3, 4), 0.14, pos=(x, y, z), rot=(0, 90, 0), plane="XY", **NEON)
    m.tesouro((4.6, 0, -4.6), 1.6, 8, gems=(c(80, 220, 255), c(255, 80, 150)))
    m.tesouro((4.4, 0, 4.8), 1.3, 2, gems=(c(110, 240, 140),))
    m.pilha(6.9, rows=((-1.4, 0, 6), (1.3, 0, -8), (0, 1, 4)))
    return m.done()


def carrossel():
    red, cream, teal, gold = c(238, 52, 84), c(255, 244, 216), c(40, 190, 200), c(255, 204, 60)
    m = Maquina(15, (3.75, 1.35, 0), (1, -0.1, 0), gira=((-1.2, 5.0, 0), (0, 1, 0)))
    # o palco com as lâmpadas e a boca das notas
    m.cylinder("Palco", red, 1.5, 5.3, pos=(-1.2, 0.75, 0), segments=36, bevel=0.16)
    m.torus("Friso", gold, 5.3, 0.22, pos=(-1.2, 1.45, 0), segments=36, tube_segments=5, **METAL)
    m.torus("Friso", gold, 5.3, 0.22, pos=(-1.2, 0.2, 0), segments=36, tube_segments=5, **METAL)
    m.cylinder("Piso", cream, 0.2, 5.0, pos=(-1.2, 1.55, 0), segments=36)
    m.luzes((-1.2, 0.82, 0), 5.32, 22, skip=lambda a: math.cos(a) > 0.95)
    m.slot = (4.1, 0.95, 0)
    m.boca(2.6, gold, h=0.5, turn=0)
    # o miolo de espelhos que gira com tudo
    m.cylinder("Gira", teal, 7.4, 1.5, pos=(-1.2, 5.3, 0), segments=12)
    for k in range(6):
        with m.em((-1.2, 5.3, 0), (0, 60 * k, 0)):
            soft(m, "PertoGira", gold, (0.3, 4.6, 1.3), (1.45, 0, 0), 0.6, plane="ZY", bevel=0.1, segments=1, **METAL)
            soft(m, "Gira", c(214, 246, 255), (0.36, 4.0, 0.9), (1.45, 0, 0), 0.4, plane="ZY", bevel=0.05, segments=1)
    # os porquinhos de cofre nos postes
    for k in range(4):
        with m.em((-1.2, 0, 0), (0, 90 * k + 30, 0)), m.em((3.5, 4.3 + 0.8 * (k % 2), 0), (0, 90, 0)):
            m.cylinder("Gira", gold, 7.6, 0.16, pos=(0, 0.9 - 0.8 * (k % 2), 0), segments=8, **METAL)
            tone = (c(255, 142, 176), c(255, 214, 80), c(140, 220, 255), c(170, 236, 130))[k]
            m.sphere("Gira", tone, 1.15, scale=(1.25, 0.95, 0.95), segments=12, rings=8)
            m.cylinder("PertoGira", cream, 0.4, 0.48, pos=(1.45, 0.05, 0), axis="X", segments=12, bevel=0.08)
            for s in (-1, 1):
                m.lathe("PertoGira", tone, [(0.0, 0.0), (0.34, 0.1), (0.0, 0.8)], pos=(0.6, 0.85, s * 0.55), rot=(s * 20, 0, -10), segments=7)
                m.sphere("PertoGira", INK, 0.15, pos=(1.12, 0.4, s * 0.5), segments=6, rings=5)
                for x in (-0.75, 0.75):
                    m.capsule("PertoGira", tone, 0.5, 0.3, pos=(x, -1.05, s * 0.5), rot=(0, 0, 24 if x > 0 else -24), segments=8, rings=2)
            soft(m, "PertoGira", red, (1.1, 0.34, 1.7), (-0.1, 0.98, 0), 0.24, plane="XY", bevel=0.12, segments=1)
            m.cylinder("PertoGira", gold, 0.2, 0.5, pos=(0.1, 1.55, 0.36), axis="X", segments=12, **METAL)
    # a tenda listrada, a saia de ondas e a coroa de moeda no alto
    for k in range(12):
        tone = red if k % 2 else cream
        with m.em((-1.2, 0, 0), (0, -15 - 30 * k, 0)):
            m.sphere("Saia" if k % 2 else "SaiaClara", tone, 1.46, pos=(5.2, 9.0, 0), scale=(0.3, 0.72, 1.0), segments=10, rings=6)
    for k in range(12):
        tone = red if k % 2 else cream
        a = [math.radians(30 * k + 15 * j) for j in range(3)]
        ring = lambda q, y: [(-1.2 + q * math.cos(b), y, q * math.sin(b)) for b in a]
        m.add("Tenda" if k % 2 else "TendaClara", tone, wedge, None, "", rings=[ring(5.75, 9.1), ring(3.4, 10.7), ring(1.4, 12.2), ring(0.5, 13.6)])
    m.torus("Beiral", gold, 5.6, 0.26, pos=(-1.2, 9.2, 0), segments=36, tube_segments=6, **METAL)
    m.luzes((-1.2, 9.2, 0), 5.85, 18)
    m.sphere("Topo", gold, 0.75, pos=(-1.2, 13.7, 0), segments=14, rings=9, **METAL)
    m.cylinder("Topo", gold, 0.9, 0.16, pos=(-1.2, 14.6, 0), segments=7, **METAL)
    m.medalha((-1.2, 16.0, 0), 1.2)
    for s in (-1, 1):
        m.prism("Bandeirola", teal, [(0.0, -0.5), (1.7, 0.0), (0.0, 0.5)], 0.16, pos=(-1.2, 12.9, s * 1.0), rot=(0, 90 * s, 0), plane="XY")
        m.tesouro((2.6, 0, s * 5.2), 1.3, 4 + s, gems=(c(80, 220, 255),))
    m.pilha(6.2, rows=((-1.4, 0, 6), (1.3, 0, -8), (0, 1, 4)))
    return m.done()


def wedge(bm, rings):
    """Um gomo da tenda: as fileiras de pontos (de baixo para cima) ligadas, com o avesso para o teto não sumir por baixo."""
    for lift in (0.0, -0.12):
        rows = [[bm.verts.new((x, y + lift, z)) for x, y, z in ring] for ring in rings]
        for low, high in zip(rows, rows[1:]):
            for k in range(len(low) - 1):
                face = [low[k], low[k + 1], high[k + 1], high[k]]
                bm.faces.new(face if lift else face[::-1])


def build():
    return [carimbo(), impressora(), lavadora(), porquinho(), chiclete(), sapo(), canhao(), fabrica(), arvore(), leao(),
            torradeira(), baleia(), robo(), genio(), carrossel()]


if __name__ == "__main__":
    lp.run(build)
