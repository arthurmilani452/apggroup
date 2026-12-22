"""Detalhes do Deserto e o disco de nascer da praça em 3D (fase 3, parte E, Task 4). Desenho animado como os bichinhos e a natureza:
tudo redondo, bolotas, cápsulas e tubos, sem quina viva. Cada um no frame da âncora (o pé em y = 0, a peça Pivot na origem), até
600 triângulos.
  Ossada       a ossada de um bicho do deserto deitada na areia: a caveira de bolota com as órbitas escuras, a espinha, três arcos de
               costela e um osso comprido solto; 6 x 3 (a caveira para -X)
  PlacaVelha   a placa de estrada velha: o poste torto, a tábua de seta (a ponta para +X) com a faixa desbotada e uma tábua quebrada
               pendurada, as pedras no pé; 3 x 4,3 de altura
  PosteTorto   o poste de luz do deserto, inclinado: o mastro que pende para +X, o travessão, os isoladores e o fio solto que
               pende de uma ponta; 4 x 7
  DiscoNascer  o disco do ponto de nascer da praça (10 de diâmetro, o lugar da placa quadrada de hoje): o disco de mármore de borda
               redonda, o aro dourado e a estrela do jogo em relevo (a ponta de cima para -Z, para o chafariz), uma estrela menor em
               cima

Rodar: python3 avenida/art/blender/build_all.py DesertoPraca"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402

PROP_TRIS = 600  # cada modelo novo da parte E
SHARP = lp.ORGANIC_ANGLE

BONE = lp.rgb(240, 232, 208)
BONE_DARK = lp.rgb(214, 202, 172)
SOCKET = lp.rgb(52, 40, 34)
WOOD = lp.rgb(132, 98, 68)
WOOD_DARK = lp.rgb(96, 72, 52)
BOARD = lp.rgb(176, 132, 88)
FADED = lp.rgb(178, 98, 80)
NAIL = lp.rgb(74, 70, 72)
STONE = lp.rgb(190, 150, 112)
WIRE = lp.rgb(50, 48, 54)
INSULATOR = lp.rgb(120, 170, 176)
MARBLE = lp.rgb(224, 206, 172)
GOLD = lp.rgb(255, 188, 46)
GOLD_LIGHT = lp.rgb(255, 226, 120)


def model(name, view=(1.0, 0.7, -1.3)):
    return lp.Model(name, limit=PROP_TRIS, view=view, sharp=SHARP)


def star_points(r_out, r_in, n=5, turn=0.0):
    """Os pontos (x, z) de uma estrela de n pontas, a de cima para -Z (o chão visto de cima; `turn` em radianos)."""
    out = []
    for k in range(2 * n):
        r = r_out if k % 2 == 0 else r_in
        a = -math.pi / 2 + math.pi * k / n + turn
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


# ---------------------------------------------------------------------------------------------------- ossada

def ossada():
    m = model("Ossada", view=(0.9, 1.1, -1.2))
    # a espinha (deitada em X) e a caveira de bolota na ponta -X, com o focinho e as duas órbitas
    m.capsule("Osso", BONE, 3.2, 0.17, pos=(0.7, 0.62, 0), rot=(0, 0, 90), segments=6, rings=1)
    m.blob("Osso", BONE, 0.62, pos=(-1.75, 0.58, 0), scale=(1.25, 0.9, 1.0), subdivisions=1, lumps=0.04, seed=3)
    m.capsule("OssoEscuro", BONE_DARK, 0.7, 0.22, pos=(-2.55, 0.42, 0), rot=(0, 0, 90), segments=6, rings=1)
    for z in (-0.3, 0.3):
        m.blob("Orbita", SOCKET, 0.15, pos=(-2.28, 0.74, z), subdivisions=0)
    # três costelas: arcos que saem da espinha e voltam ao chão dos dois lados
    for k, x in enumerate((-0.2, 0.7, 1.6)):
        h = 1.1 - 0.15 * k
        w = 0.95 - 0.1 * k
        pts = [(x, 0.05 + h * math.sin(t), w * math.cos(t)) for t in (math.pi * j / 6 for j in range(7))]
        m.tube("OssoEscuro", BONE_DARK, pts, 0.11, segments=6, cap_rings=1)
    # um osso comprido solto na areia, com as duas pontas gordinhas
    m.capsule("Osso", BONE, 1.7, 0.1, pos=(1.0, 0.12, 1.55), rot=(0, 0, 90), segments=6, rings=1)
    for sx in (-0.88, 0.88):
        m.blob("Osso", BONE, 0.17, pos=(1.0 + sx, 0.17, 1.55), subdivisions=0)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- placa velha

def placa_velha():
    m = model("PlacaVelha", view=(0.9, 0.5, -1.4))
    # o poste de madeira, de ponta redonda, e as pedras amontoadas no pé
    m.lathe("PosteVelho", WOOD_DARK, [(0.0, 0.0), (0.17, 0.0), (0.27, 0.1), (0.21, 3.15), (0.13, 3.35), (0.0, 3.45)], segments=6)
    for k, (x, z, r) in enumerate(((0.38, 0.1, 0.34), (-0.3, 0.3, 0.28), (0.1, -0.38, 0.3))):
        m.blob("Pedra", STONE, r, pos=(x, 0.7 * r, z), scale=(1.1, 0.7, 1.0), subdivisions=1, seed=7 + k)
    # a tábua de seta (a ponta para +X) um pouco torta, com a faixa desbotada e o prego
    outline = lp.rounded_outline([(-1.35, -0.45), (0.85, -0.45), (1.55, 0.0), (0.85, 0.45), (-1.35, 0.45)], 0.12, steps=2)
    m.slab("Tabua", BOARD, outline, 0.16, pos=(0.1, 2.85, -0.26), rot=(0, 0, -7), plane="XY", bevel=0.04, segments=1)
    m.capsule("Faixa", FADED, 1.9, 0.08, pos=(-0.1, 2.72, -0.37), rot=(0, 0, 83), segments=6, rings=1)
    m.blob("Prego", NAIL, 0.07, pos=(-0.95, 2.95, -0.38), subdivisions=0)
    # a tábua quebrada, pendurada de ponta-cabeça numa ponta só
    low = lp.rounded_outline([(-0.8, -0.3), (0.7, -0.3), (0.7, 0.3), (-0.8, 0.3)], 0.1, steps=2)
    m.slab("Tabua", BOARD, low, 0.14, pos=(0.62, 1.95, -0.26), rot=(0, 0, 38), plane="XY", bevel=0.03, segments=1)
    m.blob("Prego", NAIL, 0.07, pos=(-0.04, 2.15, -0.35), subdivisions=0)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- poste torto

def poste_torto():
    m = model("PosteTorto", view=(0.9, 0.5, -1.4))
    lean = 0.42  # quanto o topo desvia para +X
    top = (lean * 2.0, 6.75, 0.0)
    mast = [(0.0, 0.34, 0.0), (lean * 0.45, 3.0, 0.0), (lean * 1.3, 5.0, 0.0), top]
    m.tube("Mastro", WOOD_DARK, mast, [0.34, 0.28, 0.25, 0.22], segments=6, cap_rings=2)
    # o travessão (torto) com um isolador em cada ponta e os fios; um fio caiu e pende de uma ponta
    cross_y = 6.2
    cx = lean * 1.75
    tilt = 9.0
    m.capsule("Travessao", WOOD, 3.2, 0.16, pos=(cx, cross_y, 0), rot=(0, 0, 90 - tilt), segments=6, rings=1)
    ends = []
    for s in (-1, 1):
        ex = cx + s * 1.5 * math.cos(math.radians(tilt))
        ey = cross_y + s * 1.5 * math.sin(math.radians(tilt))
        ends.append((ex, ey))
        m.blob("Isolador", INSULATOR, 0.2, pos=(ex, ey + 0.28, 0), scale=(0.8, 1.2, 0.8), subdivisions=0)
    (lx, ly), (rx, ry_) = ends
    sag = [(rx, ry_ + 0.28, 0), (rx + 0.5, ry_ - 0.35, 0), (rx + 1.1, ry_ - 0.5, 0)]  # o fio da ponta +X: pende para o lado
    m.tube("Fio", WIRE, sag, 0.05, segments=6, cap_rings=1)
    drop = [(lx, ly + 0.28, 0), (lx - 0.2, ly - 1.4, 0), (lx - 0.1, ly - 2.6, 0.5), (lx + 0.3, 0.9, 1.0)]  # o fio solto da ponta -X
    m.tube("Fio", WIRE, drop, 0.05, segments=6, cap_rings=1)
    for k, (x, z, r) in enumerate(((0.55, 0.15, 0.3), (-0.3, -0.4, 0.26))):
        m.blob("Pedra", STONE, r, pos=(x, 0.7 * r, z), scale=(1.1, 0.7, 1.0), subdivisions=1, seed=20 + k)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- disco de nascer

SEG = 16  # os lados do disco e do aro
DISC_R, DISC_H = 5.0, 0.24  # o disco: 10 de diâmetro (o lado da placa quadrada de hoje) e a espessura dela (0,3 menos o afundado)


def disco_nascer():
    m = model("DiscoNascer", view=(0.25, 1.6, -0.35))
    r, h = DISC_R, DISC_H
    # o disco de mármore: borda redonda em dois cortes de 45 graus em cima e embaixo
    m.lathe("Disco", MARBLE, [(0.0, 0.0), (r - 0.1, 0.0), (r, 0.06), (r, h - 0.08), (r - 0.1, h), (0.0, h)], segments=SEG)
    # a estrela do jogo em relevo baixo: a grande dourada e a pequena clara em cima, as duas gordinhas de pontas redondas, a ponta de cima
    # para -Z (para o chafariz). Revisão final da parte E: o disco não colide e quem nasce fica no piso da praça, então o relevo é baixo
    # (0,08 acima do mármore) para os pés não afundarem nele
    big = lp.rounded_outline(star_points(3.2, 1.95), 0.25, steps=1)
    m.slab("Estrela", GOLD, big, 0.08, pos=(0, h + 0.01, 0), plane="XZ", bevel=0.03, segments=1)
    small = lp.rounded_outline(star_points(1.8, 1.1), 0.15, steps=1)
    m.slab("EstrelaClara", GOLD_LIGHT, small, 0.06, pos=(0, h + 0.05, 0), plane="XZ", bevel=0.025, segments=1)
    m.pivot()
    return m


def build():
    return [ossada(), placa_velha(), poste_torto(), disco_nascer()]


if __name__ == "__main__":
    lp.run(build)
