"""O que só aparece no clima maluco (Config.Clima; quem mostra é a tela, StarterPlayerScripts/ClimaFX), tudo redondo e com a peça Pivot na origem:
  VelaGarrafa    a vela do apagão: enfiada no gargalo de uma garrafa verde, em cima de um pires, com a cera escorrendo. A Chama é uma peça
                 à parte (Chama e Miolo): a tela mexe nela e põe a luz. Uns 4,6 de altura, chão em 0
  SacoRasgado    o saco de dinheiro que o helicóptero leva na chuva de dinheiro: gordo, amarrado, com um remendo e um rasgo embaixo de onde
                 saem as notas. O nó de cima (onde a corda prende) fica em 0 e o saco pende para baixo: ALTO é o quanto

Rodar: python3 avenida/art/blender/build_all.py Clima"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

GLASS, GLASS_DARK = lp.rgb(46, 150, 84), lp.rgb(28, 108, 62)
WAX, WAX_DARK = lp.rgb(255, 246, 222), lp.rgb(240, 222, 178)
PLATE, RIM = lp.rgb(250, 250, 255), lp.rgb(72, 132, 232)
FLAME, CORE, WICK = lp.rgb(255, 146, 26), lp.rgb(255, 236, 130), lp.rgb(48, 40, 44)
LABEL, LABEL_RED = lp.rgb(255, 240, 206), lp.rgb(226, 54, 48)
SACK, SACK_DARK, ROPE = lp.rgb(226, 190, 128), lp.rgb(188, 146, 84), lp.rgb(140, 92, 50)
INK, HOLE, PATCH, STITCH = lp.rgb(44, 120, 62), lp.rgb(74, 48, 30), lp.rgb(92, 142, 226), lp.rgb(255, 250, 240)
BILL, BILL_PALE = lp.rgb(74, 200, 96), lp.rgb(206, 255, 206)

CHAMA = 3.62  # a altura do pé da chama: a tela cresce e encolhe a partir dali
ALTO = 7.4


def model(name, limit, view):
    m = lp.Model(name, limit=limit, view=view, sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    return m


GARRAFA = [(0.62, 0.14), (0.74, 0.3), (0.76, 1.1), (0.7, 1.4), (0.36, 1.86), (0.3, 2.3), (0.36, 2.34), (0.36, 2.52)]


def casca(y):
    """o raio da garrafa na altura y: a cera escorre encostada nela"""
    for (r0, y0), (r1, y1) in zip(GARRAFA, GARRAFA[1:]):
        if y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return GARRAFA[-1][0]


def vela():
    m = model("VelaGarrafa", lp.STREET_TRIS, (0.8, 0.45, -1.4))
    # o pires, com a beirada azul
    m.lathe("Pires", PLATE, [(0.0, 0.0), (0.75, 0.02), (1.25, 0.2), (1.2, 0.3), (0.7, 0.14), (0.0, 0.12)], segments=14)
    m.torus("Beirada", RIM, 1.24, 0.07, pos=(0, 0.25, 0), segments=14, tube_segments=4)
    # a garrafa barriguda e o rótulo
    m.lathe("Garrafa", GLASS, [(0.0, 0.12), *GARRAFA, (0.0, 2.54)], segments=12)
    m.lathe("Fundo", GLASS_DARK, [(0.64, 0.1), (0.78, 0.2), (0.79, 0.36), (0.6, 0.38)], segments=12)
    m.lathe("Rotulo", LABEL, [(0.6, 0.5), (0.79, 0.52), (0.79, 1.06), (0.6, 1.08)], segments=12)
    m.lathe("Faixa", LABEL_RED, [(0.7, 0.68), (0.81, 0.69), (0.81, 0.89), (0.7, 0.9)], segments=12)
    # a vela, um pouco torta, e a cera que escorre
    m.capsule("Vela", WAX, 1.36, 0.27, pos=(0.02, 2.98, 0), rot=(0, 0, -3), segments=8, rings=2)
    m.lathe("Cera", WAX_DARK, [(0.0, 2.84), (0.3, 2.78), (0.45, 2.62), (0.46, 2.44), (0.37, 2.3), (0.3, 2.28)], segments=10)
    for a, low in ((15, 1.5), (80, 1.98), (140, 1.3), (200, 1.72), (262, 1.42), (322, 1.9)):
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        steps = 4 if low < 1.6 else 3
        points = []
        for k in range(steps + 1):
            y = 2.5 + (low - 2.5) * k / steps
            r = casca(y) + 0.02
            points.append((x * r, y, z * r))
        m.tube("Cera", WAX_DARK, points, 0.115, segments=5, cap_rings=1)
    m.cylinder("Pavio", WICK, 0.24, 0.045, pos=(0.05, 3.68, 0), segments=5)
    # a chama: uma gota gorda, com o miolo claro (as duas acesas)
    drop = [(0.0, 0.0), (0.16, 0.05), (0.3, 0.24), (0.31, 0.42), (0.22, 0.66), (0.1, 0.9), (0.0, 1.08)]
    m.lathe("Chama", FLAME, [(r, y + CHAMA) for r, y in drop], pos=(0.05, 0, 0), segments=10, material="Neon")
    m.lathe("Miolo", CORE, [(r * 0.6, y * 0.62 + CHAMA + 0.05) for r, y in drop], pos=(0.05, 0, -0.13), segments=8, material="Neon")
    return m


def saco():
    m = model("SacoRasgado", lp.STREET_TRIS, (0.75, 0.1, -1.4))
    # o corpo pende do nó (0, 0, 0)
    body = [(0.0, -ALTO), (1.5, -7.25), (2.7, -6.5), (3.15, -5.2), (2.95, -3.8), (2.1, -2.5), (1.05, -1.6), (0.62, -1.15), (0.0, -1.1)]
    m.lathe("Saco", SACK, body, segments=14)
    m.lathe("Boca", SACK, [(0.55, -1.2), (0.95, -0.62), (1.3, -0.16), (1.12, -0.1), (0.7, -0.5), (0.0, -0.7)], segments=10)
    m.torus("Corda", ROPE, 0.66, 0.2, pos=(0, -1.18, 0), segments=10, tube_segments=5)
    m.tube("Corda", ROPE, [(0.62, -1.18, -0.3), (1.2, -1.5, -0.8), (1.5, -2.2, -1.2)], 0.13, segments=5)
    # o cifrão, dos dois lados
    for face in (0, 180):
        at = lp.place((0, 0, 0), (0, face, 0))
        m.add("Cifrao", INK, lp.shape_text, at @ lp.place((0, -4.6, -3.02), (-4, 0, 0)), text="$", size=3.4, depth=0.34)
    # o remendo azul costurado
    m.add("Remendo", PATCH, lp.shape_slab, lp.place((2.62, -4.0, -1.25), (0, -64, 8)), outline=lp.rounded_outline([(-0.62, -0.62), (0.62, -0.62), (0.62, 0.62), (-0.62, 0.62)], 0.16, 2), depth=0.2, plane="XY")
    for k in (-1, 0, 1):
        for s in (-1, 1):
            m.add("Ponto", STITCH, lp.shape_box, lp.place((2.62, -4.0, -1.25), (0, -64, 8)) @ lp.place((k * 0.4, s * 0.6, -0.12)), size=(0.09, 0.34, 0.06))
    # o rasgo embaixo e as notas saindo
    m.blob("Rasgo", HOLE, 1.15, pos=(0.5, -7.02, -0.7), scale=(1.15, 0.52, 0.8), subdivisions=1)
    for x, y, z, spin, tilt in ((0.1, -7.62, -1.0, 20, 24), (0.95, -7.7, -0.6, -35, -18), (0.55, -7.95, -0.2, 75, 8), (-0.35, -7.5, -0.4, -70, 30)):
        at = lp.place((x, y, z), (tilt, spin, 14))
        m.add("Nota", BILL, lp.shape_box, at, size=(1.5, 0.12, 0.8), bevel=0.04)
        m.add("Claro", BILL_PALE, lp.shape_box, at, size=(1.16, 0.18, 0.5), bevel=0.03)
    # as dobras do pano
    for a in (40, 140, 220, 320):
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.tube("Dobra", SACK_DARK, [(x * 0.7, -1.4, z * 0.7), (x * 1.5, -2.0, z * 1.5), (x * 2.2, -2.75, z * 2.2)], 0.1, segments=5)
    return m


def build():
    return [vela(), saco()]


if __name__ == "__main__":
    lp.run(build)
