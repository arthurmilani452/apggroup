"""
EsteirasNovas2: as esteiras refeitas do nível 6 para cima (as regras, a cópia do lugar e as formas são do EsteirasNovas.py).

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py EsteirasNovas2"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, INK, METAL, NEON, WHITE, rbox  # noqa: E402
from Esteiras import crystal, gem, soft, star  # noqa: E402
from EsteirasNovas import Nova, Sub, WOOD, _taper, capsule_between, curve, disc, shape_tile, wheel  # noqa: E402

c = lp.rgb


# ------------------------------------------------------------------------------------------------------------------------------------------- 6


def donut(m, label, icing, r, pos, rot=(0, 0, 0), seed=1):
    """A rosquinha com a cobertura e o granulado."""
    s = Sub(m, pos, rot, label=label)
    s.torus(label, c(232, 164, 92), r, r * 0.46, segments=10, tube_segments=4)
    s.torus(label, icing, r, r * 0.42, pos=(0, r * 0.13, 0), segments=11, tube_segments=4)
    rnd = lp.random.Random(seed)
    for k in range(4):
        a = 2 * math.pi * (k + rnd.random() * 0.5) / 4
        rbox(s, label, (WHITE, c(90, 220, 255), c(255, 224, 70))[k % 3], (0.24 * r, 0.1, 0.1), (r * math.cos(a), r * 0.55, r * math.sin(a)), rot=(0, rnd.uniform(0, 180), 0))


def cone_street(m, pos, turn=0.0, lean=0.0):
    """O cone da rua, com as listras."""
    s = Sub(m, pos, (0, turn, lean))
    orange = c(255, 118, 38)
    rbox(s, "Cone", orange, (1.5, 0.2, 1.5), (0, 0.1, 0), bevel=0.07)
    s.lathe("Cone", orange, [(0.56, 0.18), (0.15, 1.62), (0.0, 1.7)], segments=10)
    s.lathe("ListraCone", WHITE, [(0.455, 0.6), (0.36, 0.98)], segments=10)
    s.lathe("ListraCone", WHITE, [(0.29, 1.22), (0.225, 1.46)], segments=10)


def viatura():
    """O delegado: a viatura com cara de bravo, de quepe e bigodão, os olhos no para-brisa, a boca na grade. As luzes giram no teto, as rodas correm e
    a caixa de rosquinha está do lado."""
    blue, navy, night, cream = c(40, 104, 232), c(26, 44, 108), c(20, 28, 62), c(255, 246, 206)
    red, yellow, brown, pink, silver = c(240, 52, 56), c(255, 206, 52), c(92, 52, 34), c(255, 128, 176), c(210, 218, 232)
    y, wy = 5.8, 1.38
    e = Nova(6, night, c(38, 46, 82), yellow, mat=c(64, 74, 104), keep=("Cabine", "Capo", "Bigode"), movers={
        "Roda": ((-8.5, wy, 0), (0, 0, 1)), "RodaT": ((3.1, wy, 0), (0, 0, 1)), "GiraE": ((-6.7, 8.0, -2.15), (0, 1, 0)), "GiraD": ((-6.7, 8.0, 2.15), (0, 1, 0)),
        "Olhar": ((-8.7, 5.3, 0), (0, 0, 1)), "Bigode": ((-10.9, 3.1, 0), (1, 0, 0)), "Antena": ((-5.5, 6.7, -2.5), (1, 0, 0)), "Volante": ((-4.45, 3.35, 0), (1, 0, 0)),
        "Insignia": ((-9.2, 3.62, 0), (0, 1, 0))})
    m = e.m

    # a lataria: a parte de baixo azul, o capô e a cabine brancos
    soft(m, "Lataria", blue, (6.0, 1.7, 5.9), (-7.9, 1.75, 0), 0.6, plane="ZY", bevel=0.45)
    soft(m, "Capo", WHITE, (3.5, 1.5, 5.5), (-9.15, 2.85, 0), 0.62, plane="ZY", bevel=0.6)
    soft(m, "Capo", blue, (3.0, 0.2, 1.7), (-9.1, 3.55, 0), 0.4, plane="XZ", bevel=0.08, segments=1, steps=2)
    m.prism("Insignia", yellow, star(0.86), 0.2, pos=(-9.2, 3.72, 0), rot=(0, 90, 0), plane="XZ", bevel=0.05)
    soft(m, "Cabine", WHITE, (3.1, 4.0, 6.0), (-6.6, 5.0, 0), 1.2, plane="ZY", bevel=0.6)
    for s in (-1, 1):
        # o para-lama gordo e as rodas da frente
        soft(m, "Paralama", blue, (3.5, 1.5, 1.2), (-8.5, 2.55, s * 3.2), 0.72, bevel=0.34, segments=1)
        wheel(m, "Roda", -8.5, wy, s * 3.45, 1.38, 1.0, rim=WHITE, spokes=4)
        # o retrovisor, a porta com a estrela, a maçaneta, a janela
        capsule_between(m, "Haste", night, (-7.7, 4.4, s * 2.8), (-7.85, 4.55, s * 3.5), 0.14, segments=5, rings=1)
        soft(m, "Espelho", blue, (0.6, 0.9, 1.1), (-7.95, 4.75, s * 3.75), 0.36, plane="ZY", bevel=0.2, segments=1, steps=1)
        soft(m, "Vidro", c(34, 52, 96), (1.9, 1.6, 0.14), (-6.5, 5.55, s * 3.0), 0.45, bevel=0.04, segments=1, steps=2)
        rbox(m, "Reflexo", c(120, 170, 240), (0.2, 1.3, 0.1), (-6.95, 5.55, s * 3.06), rot=(0, 0, -24))
        soft(m, "Porta", blue, (2.3, 1.5, 0.16), (-6.5, 3.75, s * 3.02), 0.4, bevel=0.05, segments=1, steps=1)
        m.prism("Escudo", yellow, star(0.62), 0.12, pos=(-6.5, 3.72, s * 3.12), plane="XY")
        capsule_between(m, "Macaneta", CHROME, (-5.75, 4.3, s * 3.12), (-5.35, 4.3, s * 3.12), 0.09, segments=5, rings=1, **METAL)

    # a cara: os olhos no para-brisa, as sobrancelhas pesadas, o bigodão, a boca de grade com os dentes de aço e o lábio de para-choque
    soft(m, "Vidro", c(34, 52, 96), (0.5, 2.6, 5.0), (-7.98, 5.3, 0), 0.9, plane="ZY", bevel=0.16, segments=1)
    for s in (-1, 1):
        m.sphere("Olho", WHITE, 1.16, pos=(-8.2, 5.25, s * 1.22), scale=(0.52, 1, 1), segments=12, rings=7)
        m.sphere("Olhar", INK, 0.62, pos=(-8.66, 5.12, s * 1.0), scale=(0.42, 1.06, 1), segments=10, rings=5)
        m.sphere("Olhar", WHITE, 0.2, pos=(-8.9, 5.36, s * 1.0 - 0.22), scale=(0.5, 1, 1), segments=6, rings=4)
        m.dome("Palpebra", blue, 1.27, 1.24, pos=(-8.19, 5.3, s * 1.22), rot=(s * -16, 0, -22), scale=(0.64, 1, 1), segments=13, rings=4)
        _taper(m, "Sobrancelha", brown, (-8.85, 6.12, s * 0.42), (-8.6, 6.72, s * 2.25), 0.34, 0.2, 8, 2, {})
        _taper(m, "Bigode", brown, (-11.0, 3.0, s * 0.42), (-10.75, 2.55, s * 1.7), 0.5, 0.42, 8, 1, {})
        _taper(m, "Bigode", brown, (-10.75, 2.55, s * 1.7), (-10.55, 2.95, s * 2.55), 0.42, 0.1, 8, 1, {})
        # os faróis: as bochechas acesas
        m.cylinder("AroFarol", CHROME, 0.5, 0.68, pos=(-10.75, 2.0, s * 2.45), axis="X", segments=13, bevel=0.1, **METAL)
        m.dome("Farol", cream, 0.54, 0.26, pos=(-10.98, 2.0, s * 2.45), rot=(0, 0, 90), segments=12, rings=2, **NEON)
        m.sphere("PiscaA" if s < 0 else "PiscaB", c(255, 158, 40), 0.24, pos=(-10.62, 1.12, s * 2.95), segments=6, rings=4, **NEON)
    m.sphere("Bigode", brown, 0.5, pos=(-11.02, 3.05, 0), scale=(0.9, 0.9, 1.1), segments=8, rings=4)
    soft(m, "Boca", night, (0.5, 1.15, 3.6), (-10.8, 1.72, 0), 0.5, plane="ZY", bevel=0.12, segments=1)
    for k in range(6):
        rbox(m, "Dente", silver, (0.22, 0.78 - 0.1 * (k in (0, 5)), 0.36), (-11.06, 1.78, -1.35 + 0.54 * k), material="Metal")
    m.tube("Parachoque", CHROME, [(-10.1, 0.85, -3.2), (-10.85, 0.8, -2.5), (-11.1, 0.76, -1.2), (-11.17, 0.75, 0), (-11.1, 0.76, 1.2), (-10.85, 0.8, 2.5), (-10.1, 0.85, 3.2)], 0.35, segments=8, cap_rings=2, **METAL)
    rbox(m, "Placa", WHITE, (0.14, 0.52, 1.5), (-11.48, 0.8, 0), bevel=0.04)
    for k in range(3):
        rbox(m, "Numero", navy, (0.06, 0.28, 0.16), (-11.56, 0.8, -0.36 + 0.36 * k))

    # o quepe no meio do teto e as duas luzes que giram, uma de cada lado
    q = Sub(m, (-7.0, 7.0, 0), (0, 0, 7))
    q.lathe("Quepe", navy, [(1.3, 0.0), (1.34, 0.42), (1.86, 0.98), (1.78, 1.2), (1.1, 1.4), (0.0, 1.46)], segments=17)
    q.lathe("FitaQuepe", yellow, [(1.37, 0.12), (1.38, 0.36)], segments=17)
    q.dome("AbaQuepe", INK, 1.5, 0.3, pos=(-0.55, 0.0, 0), rot=(0, 0, 10), scale=(1.05, 1, 0.92), segments=16, rings=2)
    q.prism("Escudo", yellow, star(0.52), 0.14, pos=(-1.72, 0.86, 0), rot=(0, 0, -34), plane="ZY")
    for s, color, label in ((-1, red, "GiraE"), (1, blue, "GiraD")):
        m.cylinder("BaseLuz", INK, 0.36, 0.86, pos=(-6.7, 7.1, s * 2.15), segments=12)
        g = Sub(m, (-6.7, 7.28, s * 2.15), label=label)
        g.cylinder(label, color, 0.86, 0.66, pos=(0, 0.43, 0), segments=12, **NEON)
        g.dome(label, color, 0.66, 0.42, pos=(0, 0.86, 0), segments=12, rings=2, **NEON)
        g.prism(label, WHITE, lp.rounded_outline([(-0.46, 0.1), (0.46, 0.1), (0.46, 0.8), (-0.46, 0.8)], 0.16, 1), 0.1, pos=(-0.64, 0, 0), plane="ZY", **NEON)
        g.prism(label, night, lp.rounded_outline([(-0.5, 0.06), (0.5, 0.06), (0.5, 0.84), (-0.5, 0.84)], 0.16, 1), 0.14, pos=(0.62, 0, 0), plane="ZY")
        m.sphere("PiscaA" if s < 0 else "PiscaB", color, 0.2, pos=(-6.7, 7.26, s * 3.05), segments=6, rings=3, **NEON)
    a = Sub(m, (-5.5, 6.7, -2.5), label="Antena")
    a.tube("Antena", silver, [(0, 0, 0), (0.12, 1.5, -0.05), (0.5, 3.4, -0.1)], 0.07, segments=5, cap_rings=1, **METAL)
    a.sphere("Antena", red, 0.32, pos=(0.52, 3.6, -0.1), segments=9, rings=6)

    # o painel de quem corre: a tela, o volante e o rádio
    soft(m, "Painel", navy, (0.5, 5.7, 5.6), (-5.05, 4.1, 0), 0.7, plane="ZY", bevel=0.16, segments=1)
    e.tela(night, yellow, w=4.9, h=2.4)
    w = Sub(m, (-4.45, 3.35, 0), (0, 0, 0), label="Volante")
    w.torus("Volante", INK, 0.92, 0.16, rot=(0, 0, 90), segments=14, tube_segments=4)
    for k in range(3):
        a2 = math.pi * 2 * k / 3 + math.pi / 2
        capsule_between(w, "Volante", silver, (0, 0, 0), (0, 0.86 * math.sin(a2), 0.86 * math.cos(a2)), 0.11, segments=5, rings=1)
    w.cylinder("Volante", blue, 0.24, 0.32, pos=(0.06, 0, 0), axis="X", segments=9)
    for s in (-1, 1):
        for k in range(3):
            m.cylinder("PiscaA" if k % 2 else "PiscaB", (red, yellow, c(96, 226, 120))[k], 0.22, 0.24, pos=(-4.78, 3.95 - 0.62 * k, s * 2.05), axis="X", segments=8, **NEON)
        for k in range(4):
            rbox(m, "Grelha", silver, (0.1, 0.1, 0.8), (-4.78, 2.1 + 0.26 * k, s * 1.75))

    # os lados: a caçamba branca com o xadrez da polícia, o corrimão de aço, a roda de trás, as lanternas e o escapamento
    for s in (-1, 1):
        soft(m, "Cacamba", WHITE, (9.5, 1.5, 1.05), (0.25, 1.2, s * 3.1), 0.5, bevel=0.32, steps=2)
        for i in range(18):
            rbox(m, "Xadrez", blue, (0.5, 0.5, 0.08), (-3.85 + 0.5 * (i // 2 * 1.0) * 1.0, 1.23 + 0.5 * (i % 2), s * 3.64)) if (i // 2 + i % 2) % 2 else None
        rbox(m, "Risca", yellow, (8.6, 0.12, 0.08), (0.3, 0.8, s * 3.64))
        m.tube("Corrimao", CHROME, [(-4.7, 3.5, s * 2.95), (-2.6, 3.35, s * 3.05), (0.2, 3.1, s * 3.05), (1.3, 2.8, s * 3.05), (1.6, 1.8, s * 3.05)], 0.17, segments=7, cap_rings=1, **METAL)
        for x in (-2.4, -0.2):
            capsule_between(m, "Pilar", CHROME, (x, 1.8, s * 3.05), (x, 3.25, s * 3.05), 0.13, segments=5, rings=1, **METAL)
        soft(m, "Paralama", blue, (3.3, 1.0, 1.25), (3.1, 2.55, s * 3.95), 0.6, bevel=0.32, segments=1)
        wheel(m, "RodaT", 3.1, wy, s * 4.05, 1.38, 1.0, rim=WHITE, spokes=4)
        soft(m, "Lanterna", CHROME, (0.3, 0.9, 0.9), (4.98, 1.4, s * 3.1), 0.3, plane="ZY", bevel=0.08, segments=1, steps=1, **METAL)
        soft(m, "PiscaB" if s < 0 else "PiscaA", red, (0.2, 0.6, 0.6), (5.14, 1.4, s * 3.1), 0.2, plane="ZY", bevel=0.05, segments=1, steps=1, **NEON)
    m.cylinder("Escape", c(150, 160, 184), 1.7, 0.26, pos=(5.0, 0.36, 3.55), axis="X", segments=9, **METAL)
    disc(m, "BocaEscape", INK, 0.2, (5.87, 0.36, 3.55), "X", 8)

    # do lado: a caixa de rosquinha aberta, o café e os cones
    b = Sub(m, (-2.2, 0, 5.5), (0, -14, 0))
    soft(b, "CaixaRosca", pink, (3.0, 0.62, 2.1), (0, 0.33, 0), 0.2, plane="XZ", bevel=0.05, segments=1, steps=1)
    rbox(b, "Papel", cream, (2.7, 0.08, 1.8), (0, 0.64, 0))
    soft(b, "CaixaRosca", pink, (3.0, 1.9, 0.14), (0, 1.42, 1.2), 0.2, rot=(18, 0, 0), bevel=0.04, segments=1, steps=2)
    b.prism("Papel", WHITE, star(0.55), 0.06, pos=(0, 1.42, 1.1), rot=(18, 0, 0), plane="XY")
    donut(b, "Rosca", pink, 0.5, (-0.72, 0.86, -0.1), (0, 0, 8), 1)
    donut(b, "Rosca", c(120, 72, 48), 0.5, (0.74, 0.86, -0.2), (6, 0, -8), 2)
    donut(b, "Rosca", c(96, 214, 236), 0.5, (0.02, 1.16, 0.1), (24, 0, 0), 3)
    m.lathe("Cafe", WHITE, [(0.42, 0.0), (0.58, 1.25), (0.0, 1.25)], pos=(0.75, 0.02, 5.75), segments=13)
    m.lathe("TampaCafe", brown, [(0.64, 1.22), (0.64, 1.4), (0.5, 1.52), (0.0, 1.52)], pos=(0.75, 0.02, 5.75), segments=13)
    m.lathe("LuvaCafe", c(196, 140, 86), [(0.5, 0.36), (0.57, 0.92)], pos=(0.75, 0.02, 5.75), segments=13)
    cone_street(m, (-1.0, 0, -5.4), 20)
    cone_street(m, (-3.6, 0.66, -5.75), 60, 78)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 9


def money(m, label, color, k, at, rot=(0, 0, 0), thick=0.12):
    """O cifrão em relevo: dois ganchos e a barra."""
    s = Sub(m, at, rot, label=label)
    pts = [(0.46, 0.5), (0.2, 0.72), (-0.2, 0.7), (-0.46, 0.44), (-0.36, 0.14), (0.0, 0.0), (0.36, -0.14), (0.46, -0.44), (0.2, -0.7), (-0.2, -0.72), (-0.46, -0.5)]
    s.tube(label, color, [(0, v * k, u * k) for u, v in pts], thick * k * 1.15, segments=3, cap_rings=1)
    rbox(s, label, color, (0.2 * k, 2.0 * k, 0.2 * k), (0, 0, 0))


def bar(m, color, light, pos, turn=0.0):
    """A barra de ouro: o tijolo mais estreito em cima, com a chapinha clara."""
    s = Sub(m, pos, (0, turn, 0))
    s.prism("Ouro", color, [(-0.92, 0.0), (0.92, 0.0), (0.74, 0.56), (-0.74, 0.56)], 0.94, plane="XY", bevel=0.05)
    s.add("OuroClaro", light, shape_tile, lp.place((0, 0.575, 0), (0, 0, 90)), w=0.44, h=1.12)


def bills(m, pos, turn=0.0, lean=0.0, n=1):
    """O maço de notas com a cinta."""
    s = Sub(m, pos, (lean, turn, 0))
    for k in range(n):
        rbox(s, "Nota", (c(74, 196, 108), c(48, 158, 84))[k % 2], (1.5, 0.36, 0.82), (0.04 * (-1) ** k, 0.19 + 0.38 * k, 0), rot=(0, 5 * (-1) ** k, 0), bevel=0.05)
        rbox(s, "Cinta", c(250, 246, 226), (0.42, 0.4, 0.86), (0.04 * (-1) ** k, 0.19 + 0.38 * k, 0), rot=(0, 5 * (-1) ** k, 0))


def sack(m, pos, r, turn=0.0, tilt=0.0):
    """O saco de dinheiro amarrado, com o cifrão."""
    s = Sub(m, pos, (tilt, turn, 0))
    cloth = c(236, 208, 156)
    s.lathe("Saco", cloth, [(0.0, 0.0), (r * 0.8, 0.06), (r * 1.04, r * 0.5), (r * 0.92, r * 1.1), (r * 0.44, r * 1.6), (r * 0.3, r * 1.78), (r * 0.56, r * 2.16), (r * 0.36, r * 2.2), (0.0, r * 2.0)], segments=11, material="Fabric")
    s.torus("Corda", c(176, 112, 58), r * 0.33, r * 0.1, pos=(0, r * 1.74, 0), segments=9, tube_segments=3)
    money(s, "Cifrao", c(52, 148, 84), r * 0.42, (-r * 1.0, r * 0.82, 0), (0, 0, 8), 0.16)


def cofre():
    """O cofre guloso: os mostradores são os olhos, a roda da porta é o nariz, e ele mastiga dinheiro com dentes de ouro. A moeda gira em cima, o porquinho
    treme do lado, e quem corre vai entre as pilhas de barras de ouro."""
    steel, dark, night, light = c(112, 136, 184), c(66, 82, 126), c(34, 42, 72), c(158, 180, 222)
    gold, pale, deep, green = c(255, 194, 44), c(255, 226, 122), c(216, 140, 26), c(74, 196, 108)
    red, pink, silver = c(240, 60, 62), c(255, 146, 178), c(214, 222, 236)
    y, bx, fx = 5.8, -7.35, -9.62
    e = Nova(9, night, c(34, 84, 66), gold, mat=c(46, 96, 78), keep=("Caixa", "Porta", "Lingua"), movers={
        "Gira": ((bx, 10.6, 0), (0, 1, 0)), "Volante": ((-9.9, 4.55, 0), (1, 0, 0)), "MostraE": ((-9.8, 6.35, -2.05), (1, 0, 0)), "MostraD": ((-9.8, 6.35, 2.05), (1, 0, 0)),
        "Lingua": ((-9.7, 2.2, 0.5), (0, 0, 1)), "Porco": ((-0.4, 0, 5.5), (0, 1, 0)), "Moeda": ((-0.4, 2.6, 5.5), (0, 1, 0)), "Luva": ((-7.65, 5.25, 5.45), (1, 0, 0))})
    m = e.m

    # a caixa de aço: o corpo, a tampa e o rodapé, os cantos de ouro com rebite, os pés
    soft(m, "Caixa", steel, (4.5, 7.4, 8.2), (bx, 4.5, 0), 0.9, plane="ZY", bevel=0.5)
    soft(m, "Porta", light, (0.4, 6.3, 7.1), (fx - 0.02, 4.5, 0), 0.7, plane="ZY", bevel=0.12, segments=1)
    m.loop("Friso", gold, [(fx - 0.2, 4.5 + v, u) for u, v in lp.rounded_outline([(-3.4, -3.0), (3.4, -3.0), (3.4, 3.0), (-3.4, 3.0)], 0.7, 3)], 0.17, segments=4, **METAL)
    for sz in (-1, 1):
        for sy in (-1, 1):
            soft(m, "Canto", gold, (1.3, 1.5, 1.5), (-9.2, 4.5 + sy * 3.1, sz * 3.48), 0.5, plane="ZY", bevel=0.3, segments=1, steps=2, **METAL)
            m.sphere("Rebite", deep, 0.17, pos=(-9.86, 4.5 + sy * 3.1, sz * 3.48), scale=(0.6, 1, 1), segments=6, rings=3)
            m.cylinder("Pe", night, 0.8, 0.72, pos=(bx + sy * 1.4, 0.42, sz * 3.0), radius2=0.9, segments=12)
        for h in (2.9, 6.1):  # as dobradiças
            m.cylinder("Dobradica", silver, 1.3, 0.34, pos=(-9.35, h, sz * 4.12), segments=10, **METAL)
        for k in range(3):  # as travas do lado
            m.cylinder("Trava", gold, 0.5, 0.3, pos=(-7.9, 2.4 + 1.9 * k, sz * 4.22), axis="Z", segments=9, **METAL)
        soft(m, "Chapa", dark, (2.4, 5.4, 0.2), (-6.9, 4.4, sz * 4.1), 0.5, bevel=0.06, segments=1, steps=2)
    for sz in (-1, 1):
        money(m, "CifraoLado", gold, 1.15, (-6.75, 4.4, sz * 4.22), (0, sz * 90, 0))

    # os olhos: os mostradores do segredo, com os risquinhos que giram em volta da pupila
    for s, label in ((-1, "MostraE"), (1, "MostraD")):
        p = (-9.82, 6.35, s * 2.05)
        m.cylinder("AroOlho", gold, 0.4, 1.34, pos=p, axis="X", segments=17, bevel=0.12, **METAL)
        d = Sub(m, p, label=label)
        d.cylinder(label, WHITE, 0.3, 1.1, pos=(-0.12, 0, 0), axis="X", segments=17)
        for k in range(8):
            a = 2 * math.pi * k / 8
            rbox(d, label, red if k == 0 else INK, (0.06, 0.28 if k % 2 == 0 else 0.18, 0.11), (-0.29, 0.93 * math.cos(a), 0.93 * math.sin(a)), rot=(math.degrees(a), 0, 0))
        m.sphere("Pupila", INK, 0.62, pos=(-10.1, 6.28, s * 1.93), scale=(0.44, 1.06, 1), segments=10, rings=6)
        m.sphere("Brilho", WHITE, 0.2, pos=(-10.34, 6.58, s * 1.93 - 0.2), scale=(0.5, 1, 1), segments=6, rings=4)
        soft(m, "Sobrancelha", night, (0.5, 0.56, 2.5), (-10.04, 7.42, s * 1.9), 0.24, rot=(s * -17, 0, 0), plane="ZY", bevel=0.12, segments=1, steps=2)
    # o nariz: a roda que abre a porta
    m.cylinder("Eixo", dark, 0.5, 0.5, pos=(-9.95, 4.55, 0), axis="X", segments=11)
    w = Sub(m, (-10.2, 4.55, 0), label="Volante")
    w.torus("Volante", gold, 0.98, 0.17, rot=(0, 0, 90), segments=14, tube_segments=4, **METAL)
    for k in range(5):
        a = 2 * math.pi * k / 5
        capsule_between(w, "Volante", gold, (0, 0, 0), (0, 1.32 * math.cos(a), 1.32 * math.sin(a)), 0.13, segments=4, rings=1, **METAL)
        w.sphere("Volante", red, 0.23, pos=(0, 1.36 * math.cos(a), 1.36 * math.sin(a)), segments=6, rings=3)
    w.dome("Volante", red, 0.36, 0.26, rot=(0, 0, 90), segments=10, rings=3)
    # a boca cheia de dinheiro: os dentes de ouro (e um de diamante), a língua de notas
    soft(m, "Boca", c(122, 24, 44), (0.4, 1.5, 5.4), (-9.82, 2.35, 0), 0.7, plane="ZY", bevel=0.1, segments=1)
    m.loop("Labio", dark, [(-9.98, 2.35 + v, u) for u, v in lp.rounded_outline([(-2.7, -0.75), (2.7, -0.75), (2.7, 0.75), (-2.7, 0.75)], 0.7, 3)], 0.16, segments=4)
    for k in range(6):
        rbox(m, "Dente", gold if k != 4 else c(170, 240, 255), (0.34, 0.62, 0.66), (-10.02, 2.76, -1.95 + 0.78 * k), bevel=0.1, material="Metal" if k != 4 else "Neon")
    for k in range(2):
        rbox(m, "Dente", gold, (0.34, 0.5, 0.62), (-10.02, 1.9, -1.9 + 0.78 * k), bevel=0.1, material="Metal")
    t = Sub(m, (-9.85, 2.1, 0.7), (0, 0, 0), label="Lingua")
    for k in range(4):
        rbox(t, "Lingua", (green, c(48, 158, 84))[k % 2], (0.12, 1.75 - 0.18 * k, 1.5), (-0.16 - 0.15 * k, -0.62 + 0.09 * k, 0.05 * (k - 1)), rot=(0, 0, -5 - 5 * k), bevel=0.03)
    money(t, "Lingua", c(226, 250, 226), 0.36, (-0.78, -0.6, 0.05), (0, 0, -20), 0.2)

    # os braços de cano: um dá tchau de luva branca, o outro abraça o saco
    m.tube("Braco", dark, curve([(-8.75, 4.5, 4.1), (-8.5, 4.4, 5.0), (-7.75, 5.15, 5.45)], n=2), 0.26, segments=7, cap_rings=1)
    h = Sub(m, (-7.6, 5.6, 5.5), (0, 0, 0), label="Luva")
    h.cylinder("Luva", WHITE, 0.4, 0.5, pos=(0, -0.2, 0), segments=10)
    h.sphere("Luva", WHITE, 0.74, pos=(0, 0.52, 0), scale=(0.62, 1, 1), segments=10, rings=5)
    for k in range(3):
        a = -0.5 + 0.5 * k
        capsule_between(h, "Luva", WHITE, (0, 0.85, 0.42 * (k - 1)), (0, 1.7 - 0.12 * abs(k - 1), 0.42 * (k - 1) + 0.6 * a), 0.25, segments=6, rings=2)
    capsule_between(h, "Luva", WHITE, (0, 0.4, -0.45), (-0.1, 0.85, -1.05), 0.23, segments=6, rings=2)
    m.tube("Braco", dark, curve([(-8.75, 4.5, -4.1), (-8.75, 4.4, -5.1), (-8.45, 3.2, -5.9)], n=2), 0.26, segments=7, cap_rings=1)
    m.sphere("Mao", WHITE, 0.62, pos=(-8.35, 3.0, -5.95), scale=(1, 0.8, 1), segments=9, rings=5)
    sack(m, (-7.9, 0, -5.9), 1.42, 12)

    # a moeda gigante, no pedestal
    m.lathe("Pedestal", gold, [(1.5, 8.1), (1.3, 8.45), (0.6, 8.6), (0.5, 9.0), (0.0, 9.05)], pos=(bx, 0, 0), segments=14, **METAL)
    g = Sub(m, (bx, 10.65, 0), label="Gira")
    g.cylinder("Gira", gold, 0.5, 1.72, axis="X", segments=20, bevel=0.12)
    for s in (-1, 1):
        g.torus("Gira", pale, 1.4, 0.12, pos=(s * 0.25, 0, 0), rot=(0, 0, 90), segments=16, tube_segments=3)
        money(g, "Gira", pale, 0.98, (s * 0.27, 0, 0), (0, 180 if s > 0 else 0, 0), 0.17)

    # o painel de quem corre: a tela, o teclado do segredo e as luzes
    soft(m, "Costas", dark, (0.4, 6.4, 7.2), (-5.0, 4.5, 0), 0.7, plane="ZY", bevel=0.12, segments=1)
    e.tela(night, gold, w=4.9, h=2.4)
    for r in range(2):
        for k in range(5):
            rbox(m, "Tecla", (silver, light)[r % 2], (0.2, 0.5, 0.62), (-4.74, 3.5 - 0.64 * r, -1.6 + 0.8 * k), bevel=0.07 if r == 0 else 0)
    for k in range(6):
        m.sphere("PiscaA" if k % 2 else "PiscaB", (c(96, 246, 130), gold, red)[k % 3], 0.22, pos=(-4.76, 2.15, -2.0 + 0.8 * k), scale=(0.6, 1, 1), segments=7, rings=3, **NEON)

    # os lados: as pilhas de barras de ouro em degrau, com os maços em cima
    for s in (-1, 1):
        rbox(m, "Trilho", night, (9.7, 0.5, 1.5), (0.35, 0.25, s * 3.25), bevel=0.1)
        for row, count in ((0, 5), (1, 4), (2, 2)):
            for k in range(count):
                bar(m, gold if (k + row) % 3 else c(255, 176, 34), pale, (-3.55 + 1.92 * k + 0.12 * row, 0.5 + 0.57 * row, s * 3.25), 4 * (-1) ** (k + row))
        bills(m, (-3.4, 2.24, s * 3.25), 8 * s, 0, 2)
        bills(m, (1.0 + 0.6 * s, 1.64, s * 3.25), -10 * s, 0, 1)
        m.sphere("PiscaA" if s < 0 else "PiscaB", c(120, 240, 255), 0.34, pos=(4.1, 1.42, s * 3.25), segments=8, rings=4, **NEON)

    # o porquinho com a moeda pulando na fenda, e o saco com as moedas pelo chão
    p = Sub(m, (-0.4, 0, 5.5), (0, 20, 0), label="Porco")
    p.sphere("Porco", pink, 1.25, pos=(0, 1.4, 0), scale=(1.18, 0.95, 1), segments=13, rings=7)
    p.cylinder("Porco", c(255, 112, 152), 0.5, 0.46, pos=(-1.5, 1.4, 0), axis="X", segments=11)
    for s in (-1, 1):
        p.sphere("Porco", INK, 0.14, pos=(-1.26, 1.88, s * 0.5), segments=6, rings=4)
        p.sphere("Porco", c(170, 56, 92), 0.1, pos=(-1.75, 1.42, s * 0.16), segments=5, rings=2)
        p.lathe("Porco", c(255, 112, 152), [(0.34, 0.0), (0.0, 0.62)], pos=(-0.72, 2.3, s * 0.62), rot=(s * 26, 0, 14), segments=5)
        for x in (-0.7, 0.7):
            p.cylinder("Porco", c(255, 112, 152), 0.6, 0.3, pos=(x, 0.3, s * 0.6), segments=7)
    p.tube("Porco", c(255, 112, 152), [(1.4, 1.5, 0), (1.72, 1.7, 0.14), (1.6, 1.95, -0.1), (1.85, 2.1, 0)], 0.1, segments=3, cap_rings=1)
    rbox(p, "Porco", c(150, 50, 84), (0.95, 0.06, 0.2), (0, 2.58, 0))
    m.cylinder("Moeda", gold, 0.16, 0.52, pos=(-0.4, 3.0, 5.5), axis="Z", segments=13)
    sack(m, (0.6, 0, -5.4), 1.1, -30, 0)
    for k, (x, z) in enumerate(((-1.4, -5.3), (-2.2, -4.7), (2.3, -4.9), (1.9, 5.1), (-2.9, 5.2), (-3.4, -5.6))):
        m.cylinder("Troco", (gold, c(255, 214, 92))[k % 2], 0.14, 0.46, pos=(x, 0.09, z), segments=11)
        if k % 2:
            m.cylinder("Troco", gold, 0.14, 0.46, pos=(x + 0.16, 0.23, z - 0.1), segments=11)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 13


def rock(m, label, color, r, pos, seed, scale=(1, 1, 1), subdivisions=2, lumps=0.13):
    """Uma pedra, torta de um jeito diferente a cada `seed`."""
    s = Sub(m, pos, (17 * seed, 47 * seed, 29 * seed), scale=scale)
    s.blob(label, color, r, subdivisions=subdivisions, lumps=lumps, seed=seed)


def vulcao():
    """O vulcão rabugento: a montanha é um monstro de pedra, com os olhos acesos, a boca cheia de lava e os braços de rocha que batem no chão. A lava desce
    pelos lados, corre nas canaletas junto da lona, e a gotinha de lava pula do lado do marshmallow no espeto."""
    stone, dark, light, coal = c(112, 74, 92), c(76, 48, 70), c(150, 104, 116), c(48, 30, 46)
    lava, sun, red, cream = c(255, 112, 30), c(255, 218, 74), c(216, 40, 32), c(255, 240, 212)
    y, vx = 5.8, -7.75
    e = Nova(13, coal, c(126, 32, 38), lava, mat=c(84, 40, 50), keep=("Monte",), movers={
        "Queixo": ((-8.7, 2.3, 0), (0, 0, 1)), "Testa": ((-9.5, 6.6, 0), (0, 1, 0)), "BracoE": ((-7.2, 3.9, -4.0), (0, 0, 1)), "BracoD": ((-7.2, 3.9, 4.0), (0, 0, 1)),
        "BolhaA": ((vx, 8.0, 0), (0, 1, 0)), "BolhaB": ((vx, 8.0, 0), (0, 1, 0)), "OndaA": ((0, 1.1, 0), (1, 0, 0)), "OndaB": ((0, 1.1, 0), (1, 0, 0)),
        "Filho": ((0.6, 0.55, 5.5), (0, 1, 0)), "Placa": ((0, 0.1, 0), (0, 1, 0))})
    m = e.m
    side = [(4.75, 0.0), (4.4, 0.9), (4.0, 1.25), (3.6, 2.7), (3.25, 3.0), (2.85, 4.7), (2.5, 5.0), (2.2, 6.6), (1.95, 6.85), (1.8, 7.9)]
    fat = (0.8, 1.0, 1.04)

    def skin(h, deg, out=0.0):
        """O ponto da encosta na altura h, a `deg` graus da frente (-X)."""
        for (r0, h0), (r1, h1) in zip(side, side[1:]):
            if h0 <= h <= h1:
                r = r0 + (r1 - r0) * (h - h0) / (h1 - h0)
                break
        else:
            r = side[-1][0]
        a = math.radians(180 + deg)
        return (vx + (r + out) * fat[0] * math.cos(a), h, (r + out) * fat[2] * math.sin(a))

    # a poça de lava com as placas de crosta que boiam
    pool = [(-3.0 + (8.1 + 0.5 * math.sin(5 * a + 1)) * math.cos(a), (6.5 + 0.45 * math.sin(4 * a)) * math.sin(a)) for a in [2 * math.pi * k / 24 for k in range(24)]]
    m.prism("Crosta", coal, [(-3.0 + (u + 3.0) * 1.05, v * 1.07) for u, v in pool], 0.1, pos=(0, 0.05, 0), plane="XZ")
    m.prism("Poca", lava, pool, 0.16, pos=(0, 0.08, 0), plane="XZ")
    rnd = lp.random.Random(13)
    for k, (x, z, r) in enumerate(((-0.8, -5.6, 1.0), (2.4, -4.9, 0.8), (-3.4, -5.4, 0.7), (-3.2, 5.5, 0.9), (3.0, 4.9, 0.75), (-1.2, 5.0, 0.55), (0.9, -5.3, 0.5))):
        line = [(x + r * rnd.uniform(0.75, 1.1) * math.cos(a), z + r * rnd.uniform(0.75, 1.1) * math.sin(a)) for a in [2 * math.pi * q / 7 for q in range(7)]]
        m.prism("Placa", (dark, coal)[k % 2], line, 0.2, pos=(0, 0.16, 0), plane="XZ")

    # a montanha, com os degraus de pedra e as rochas grudadas
    m.lathe("Monte", stone, side + [(1.45, 8.15), (1.2, 7.8), (0.0, 7.6)], pos=(vx, 0, 0), scale=fat, segments=14, material="Slate")
    for k, (h, deg, r) in enumerate(((1.0, 78, 1.0), (0.9, -80, 1.05), (3.0, 96, 0.8), (3.2, -98, 0.85), (5.0, 84, 0.62), (5.1, -86, 0.6), (0.7, 128, 0.9), (0.7, -126, 0.9), (6.8, 118, 0.5), (6.8, -120, 0.5))):
        rock(m, "Rocha", (light, dark)[k % 2], r, skin(h, deg), k + 2, (1, 0.85, 1))
    for k in range(7):  # a beirada da cratera
        a = 2 * math.pi * k / 7
        rock(m, "Rocha", (dark, stone)[k % 2], 0.56, (vx + 1.62 * fat[0] * math.cos(a), 8.0, 1.62 * fat[2] * math.sin(a)), k + 20)
    m.sphere("Lava", sun, 1.35, pos=(vx, 7.75, 0), scale=(0.85, 0.5, 1.05), segments=12, rings=6, **NEON)
    for k, (x, z, r) in enumerate(((-0.35, 0.45, 0.5), (0.4, -0.35, 0.42), (-0.1, -0.75, 0.3), (0.2, 0.7, 0.32))):
        m.sphere("BolhaA" if k % 2 else "BolhaB", (lava, sun)[k % 2], r, pos=(vx + x, 8.25, z), segments=7, rings=4, **NEON)
    # as labaredas de lava que pulam da cratera
    for k in range(6):
        a = 2 * math.pi * (k + 0.3) / 6
        n, o = (1.5, 2.5, 1.9)[k % 3], (1.0, 0.55, 1.25)[k % 3]
        u, w = math.cos(a), math.sin(a)
        line, wide = curve([(vx + 0.5 * u, 7.9, 0.6 * w), (vx + (0.5 + 0.4 * o) * u, 7.9 + 0.75 * n, (0.6 + 0.4 * o) * w), (vx + (0.5 + o) * u, 7.9 + n, (0.6 + o) * w)], [0.46, 0.34, 0.12], 2)
        m.tube("BolhaA" if k % 2 else "BolhaB", (lava, c(255, 150, 40))[k % 2], line, wide, segments=5, cap_rings=1, **NEON)
        m.sphere("BolhaB" if k % 2 else "BolhaA", sun, 0.25, pos=(vx + (0.75 + o) * u, 8.35 + n, (0.85 + o) * w), segments=6, rings=3, **NEON)
    # a lava grossa descendo dos dois lados da cara e na testa, com a gota no pé e os brilhos
    for path, w in (([(7.95, 60), (6.6, 56), (4.8, 66), (3.1, 58), (1.4, 65), (0.25, 60)], 0.5), ([(7.95, -62), (6.6, -68), (4.8, -56), (3.1, -67), (1.4, -57), (0.25, -63)], 0.5),
                    ([(7.95, 112), (6.0, 104), (3.8, 115), (1.6, 107), (0.25, 112)], 0.4), ([(7.95, -112), (6.0, -119), (3.8, -107), (1.6, -115), (0.25, -109)], 0.4),
                    ([(7.95, 4), (7.35, -4), (6.95, 3)], 0.36)):
        pts = [skin(h, d, 0.0) for h, d in path]
        line, wide = curve(pts, [w * (0.8, 0.62, 1.0, 0.7, 1.05, 1.3)[k] for k in range(len(pts) - 1)] + [w * 1.35], 2)
        m.tube("Lava", lava, line, wide, segments=6, cap_rings=2, **NEON)
        for k in range(1, len(line) - 1, 3):
            u = [(line[k][0] - vx) / fat[0], line[k][2] / fat[2]]
            n = math.hypot(*u) or 1.0
            lift = wide[k] * 0.8
            m.tube("LavaClara", sun, [(p3[0] + lift * u[0] / n, p3[1] + 0.04, p3[2] + lift * u[1] / n) for p3 in line[k:k + 2]], 0.15, segments=5, cap_rings=1, **NEON)

    # a cara: os olhos acesos, as sobrancelhas de rocha, o nariz e a boca de forno
    for s in (-1, 1):
        p = skin(5.45, -s * 30, 0.1)
        m.sphere("AroOlho", coal, 1.16, pos=(p[0] + 0.2, p[1], p[2]), scale=(0.6, 1, 1), segments=12, rings=6)
        m.sphere("Olho", c(255, 236, 130), 0.98, pos=(p[0] - 0.12, p[1], p[2]), scale=(0.6, 1, 1), segments=13, rings=6, **NEON)
        m.sphere("Pupila", coal, 0.5, pos=(p[0] - 0.6, p[1] - 0.05, p[2] - s * 0.16), scale=(0.4, 1.15, 0.9), segments=9, rings=5)
        m.sphere("Brilho", WHITE, 0.17, pos=(p[0] - 0.8, p[1] + 0.26, p[2] - s * 0.16 - 0.16), scale=(0.5, 1, 1), segments=6, rings=4)
        soft(m, "Testa", dark, (1.0, 0.72, 2.3), (p[0] - 0.3, 6.5, p[2] + s * 0.05), 0.3, rot=(s * -24, s * -12, 0), plane="ZY", bevel=0.22, segments=1, steps=1, material="Slate")
    rock(m, "Nariz", light, 0.62, skin(4.35, 0, 0.12), 5, (1, 0.8, 1.2), 2, 0.06)
    soft(m, "Boca", c(92, 16, 26), (1.3, 2.3, 4.5), (-10.1, 2.55, 0), 1.0, plane="ZY", bevel=0.15, segments=1)
    soft(m, "LavaBoca", lava, (0.3, 0.9, 3.7), (-10.7, 1.95, 0), 0.4, plane="ZY", bevel=0.08, segments=1, steps=2, **NEON)
    m.loop("Labio", dark, [(-10.72 - 0.16 * (1 - abs(u) / 2.4), 2.55 + v, u) for u, v in lp.rounded_outline([(-2.25, -1.15), (2.25, -1.15), (2.25, 1.15), (-2.25, 1.15)], 0.95, 3)], 0.36, segments=6, material="Slate")
    for k in range(5):
        m.lathe("Dente", cream, [(0.0, -0.78 if k % 2 else -0.98), (0.31, 0.1), (0.0, 0.16)], pos=(-10.86, 3.52, -1.44 + 0.72 * k), segments=6)
    j = Sub(m, (-10.7, 1.55, 0), label="Queixo")
    soft(j, "Queixo", stone, (1.0, 0.8, 4.3), (-0.06, -0.5, 0), 0.38, plane="ZY", bevel=0.24, segments=1, steps=2, material="Slate")
    for k in range(4):
        j.lathe("Queixo", cream, [(0.3, -0.2), (0.0, 0.76)], pos=(-0.2, 0.0, -1.35 + 0.9 * k), segments=6)
    for z, n in ((-0.9, 1.0), (1.05, 0.75)):  # a baba de lava
        j.tube("Queixo", lava, [(-0.42, -0.02, z), (-0.6, -0.5, z), (-0.58, -0.6 - n * 0.6, z)], 0.2, segments=6, cap_rings=1, **NEON)

    # os braços de rocha, que batem no chão
    for s, label in ((-1, "BracoE"), (1, "BracoD")):
        rock(m, "Rocha", dark, 1.15, (-7.0, 4.1, s * 3.5), 31, (1, 1, 0.9))
        b = Sub(m, (0, 0, 0), label=label)
        for k, (x, h, z, r) in enumerate(((-7.3, 3.6, 4.5, 0.82), (-7.7, 2.7, 5.1, 0.74), (-8.4, 1.5, 5.4, 1.06))):
            rock(b, label, (stone, light, stone)[k], r, (x, h, s * z), 40 + k + (3 if s > 0 else 0), (1, 0.92, 1), 2, 0.1)
        for k in range(3):
            rock(b, label, dark, 0.4, (-9.12 + 0.12 * abs(k - 1), 1.25, s * 5.4 + 0.64 * (k - 1)), 50 + k, subdivisions=1)
        b.tube(label, sun, [(-7.95, 2.35, s * 5.72), (-8.3, 2.2, s * 6.05), (-8.45, 1.6, s * 6.3)], 0.12, segments=4, cap_rings=1, **NEON)

    # o painel de quem corre: a parede de rocha com as veias acesas
    soft(m, "Parede", dark, (0.7, 6.3, 6.6), (-5.2, 4.0, 0), 1.4, plane="ZY", bevel=0.24, segments=1, material="Slate")
    e.tela(c(58, 16, 26), lava, w=4.9, h=2.4)
    for s in (-1, 1):
        m.tube("PiscaA" if s < 0 else "PiscaB", lava, [(-4.8, 1.3, s * 2.7), (-4.76, 2.4, s * 2.1), (-4.76, 3.0, s * 2.6), (-4.76, 3.9, s * 2.3)], 0.13, segments=4, cap_rings=1, **NEON)
        m.tube("PiscaB" if s < 0 else "PiscaA", sun, [(-4.76, 2.4, s * 2.1), (-4.74, 2.6, s * 1.3), (-4.74, 3.3, s * 0.7)], 0.11, segments=4, cap_rings=1, **NEON)
        for k in range(3):
            m.lathe("Dente", cream, [(0.0, -0.62 + 0.1 * k), (0.24, 0.06), (0.0, 0.12)], pos=(-4.6, 4.28, s * (0.7 + 0.6 * k)), segments=6)
        rock(m, "Rocha", light, 0.7, (-5.2, 7.3, s * 2.4), 60 + s)

    # os lados: a canaleta de pedra com a lava correndo, as rochas e os cristais
    for s in (-1, 1):
        soft(m, "Canaleta", stone, (9.6, 1.0, 1.7), (0.35, 0.5, s * 3.3), 0.4, bevel=0.3, segments=1, steps=2, material="Slate")
        rbox(m, "Lava", lava, (9.0, 0.16, 0.74), (0.35, 1.0, s * 3.3), **NEON)
        for k in range(6):
            m.sphere("OndaA" if k % 2 else "OndaB", sun, 0.36, pos=(-3.3 + 1.42 * k, 1.06, s * (3.3 + 0.1 * (-1) ** k)), scale=(1.5, 0.4, 0.62), segments=6, rings=3, **NEON)
        for k in range(4):
            rock(m, "Rocha", (dark, light)[k % 2], 0.66 - 0.06 * (k % 3), (-3.5 + 2.2 * k, 0.62, s * 4.2), 70 + k + (5 if s > 0 else 0), (1, 0.9, 0.8))
        for k, (x, n, lean, color) in enumerate(((4.6, 2.3, 10, c(255, 150, 60)), (4.0, 1.6, -16, c(226, 70, 200)), (5.0, 1.3, 30, c(226, 70, 200)))):
            crystal(m, "Cristal", color, 0.34 + 0.05 * (k == 0), n, (x, 0.5, s * (4.05 + 0.2 * k)), (s * 14, 0, -lean), **NEON)

    # a gotinha de lava em cima da pedra, e o marshmallow no espeto
    rock(m, "Rocha", dark, 0.95, (0.6, 0.25, 5.5), 90, (1.1, 0.5, 1.1))
    f = Sub(m, (0.6, 0.62, 5.5), (0, 25, 0), label="Filho")
    f.lathe("Filho", lava, [(0.0, 0.0), (0.62, 0.05), (0.86, 0.5), (0.7, 1.05), (0.32, 1.5), (0.0, 1.95)], segments=10, **NEON)
    for s in (-1, 1):
        f.sphere("Filho", WHITE, 0.25, pos=(-0.66, 0.82, s * 0.29), scale=(0.6, 1, 1), segments=7, rings=4)
        f.sphere("Filho", coal, 0.13, pos=(-0.8, 0.82, s * 0.27), scale=(0.6, 1, 1), segments=5, rings=3)
    f.sphere("Filho", c(122, 20, 28), 0.2, pos=(-0.78, 0.44, 0), scale=(0.5, 0.7, 1.2), segments=6, rings=3)
    capsule_between(m, "Espeto", c(150, 96, 56), (0.2, 0.0, -4.7), (-1.9, 2.1, -5.9), 0.09, segments=5, rings=1, **WOOD)
    m.cylinder("Doce", WHITE, 0.8, 0.46, pos=(-1.78, 1.98, -5.83), rot=(0, 0, 45), segments=12, bevel=0.14)
    m.cylinder("Doce", c(212, 150, 96), 0.3, 0.475, pos=(-1.95, 2.15, -5.92), rot=(0, 0, 45), segments=12)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 15


def dragao():
    """O dragão deitado em cima do tesouro: quem corre vai nas costas dele. A cabeça olha para a praça de boca aberta e solta fogo, as asas batem, o rabo
    abana, e o filhote espia de dentro do ovo no meio do ouro."""
    green, dark, light, belly = c(38, 186, 106), c(14, 120, 82), c(120, 226, 120), c(255, 226, 142)
    wing, gold, deep, horn, red = c(255, 116, 50), c(255, 196, 46), c(222, 146, 30), c(255, 240, 206), c(226, 48, 60)
    lava, sun = c(255, 120, 30), c(255, 222, 80)
    y = 5.8
    jaw = (-7.5, 9.0, 0)
    e = Nova(15, dark, c(24, 96, 84), gold, mat=c(232, 170, 50), keep=("Cabeca", "Peito", "AsaPele"), movers={
        "Queixo": (jaw, (0, 0, 1)), "AsaE": ((-6.4, 5.4, -2.7), (1, 0, 0)), "AsaD": ((-6.4, 5.4, 2.7), (1, 0, 0)), "Cauda": ((2.4, 0.9, -4.9), (0, 1, 0)),
        "Ovo": ((-0.9, 0.7, 5.6), (1, 0, 0)), "Gema": ((1.5, 1.7, 5.3), (0, 1, 0))})
    m = e.m

    # o peito, com as placas da barriga e as escamas
    px, pr = -7.7, 3.2
    fat = (0.86, 1.02, 1.06)
    m.sphere("Peito", green, pr, pos=(px, 3.25, 0), scale=fat, segments=20, rings=12)

    def chest(h, z, out=0.0):
        q = max(0.0, 1 - ((h - 3.25) / (pr * fat[1])) ** 2 - (z / (pr * fat[2])) ** 2)
        return px - pr * fat[0] * math.sqrt(q) - out

    fold = c(236, 188, 96)
    bx, br, bf = px - 0.5, 3.05, (0.875, 0.98, 0.93)  # a barriga: outro ovo, um pouco para a frente e mais fino, com as dobras
    m.sphere("Barriga", belly, br, pos=(bx, 3.12, 0), scale=bf, segments=16, rings=10)

    def tummy(h, z):
        q = max(0.0, 1 - ((h - 3.12) / (br * bf[1])) ** 2 - (z / (br * bf[2])) ** 2)
        return bx - br * bf[0] * math.sqrt(q) - 0.02

    for h in (1.25, 2.1, 2.95, 3.8, 4.65, 5.35):
        w = max(z / 20 for z in range(1, 60) if tummy(h, z / 20) < chest(h, z / 20) and z / 20 < br * bf[2] * math.sqrt(max(0.0, 1 - ((h - 3.12) / (br * bf[1])) ** 2)))
        line = [(w * (2 * u - 1), h - 0.14 * (1 - (2 * u - 1) ** 2)) for u in (0, 0.14, 0.32, 0.5, 0.68, 0.86, 1)]
        m.tube("Dobra", fold, [(tummy(q, z), q, z) for z, q in line], [0.03, 0.08, 0.09, 0.09, 0.09, 0.08, 0.03], segments=4, cap_rings=1)
    for s in (-1, 1):
        for h, z, r in ((4.95, 2.3, 0.42), (3.9, 2.95, 0.46), (2.9, 3.0, 0.4)):
            m.dome("Escama", c(26, 158, 90), r, 0.2, pos=(chest(h, z, -0.04), h, s * z), rot=(s * 52, 0, 40), segments=8, rings=2)

    # o pescoço e a cabeça virada para a praça
    neck, wide = curve([(-7.75, 5.1, 0), (-7.75, 6.7, 0), (-7.2, 8.2, 0), (-6.8, 9.5, 0)], [1.85, 1.42, 1.22, 1.15], 2)
    m.tube("Pescoco", green, neck, wide, segments=14, cap_rings=1)
    front = [(p[0] - 0.42 * q, p[1] - 0.1, 0) for p, q in zip(neck, wide)]
    m.tube("Barriga", belly, front[:-1], [q * 0.74 for q in wide[:-1]], segments=12, cap_rings=1)
    for k in range(1, 5):
        x, h, q = (front[k][0] + front[k + 1][0]) / 2, (front[k][1] + front[k + 1][1]) / 2, (wide[k] + wide[k + 1]) * 0.375
        m.tube("Dobra", fold, [(x - q * math.cos(a), h - 0.1 * math.cos(a), q * math.sin(a)) for a in (-1.25, -0.7, 0, 0.7, 1.25)], 0.085, segments=4, cap_rings=1)
    for k, (x, h, n, turn) in enumerate(((-6.05, 6.7, 1.0, -72), (-5.65, 7.9, 1.1, -64), (-5.35, 9.1, 1.1, -58), (-5.6, 10.2, 0.9, -34))):  # os espinhos
        m.lathe("Espinho", gold, [(0.46, 0.0), (0.0, n)], pos=(x, h, 0), rot=(0, 0, turn), scale=(1, 1, 0.55), segments=7)
    h = Sub(m, (-7.05, 9.9, 0))
    h.sphere("Cabeca", green, 1.5, scale=(1.12, 0.96, 1.05), segments=15, rings=9)
    soft(h, "Cabeca", green, (2.9, 1.2, 2.1), (-1.75, -0.18, 0), 0.55, rot=(0, 0, 5), bevel=0.5)
    soft(h, "Focinho", light, (0.9, 0.9, 1.7), (-2.85, 0.12, 0), 0.4, rot=(0, 0, 5), bevel=0.4, segments=1, steps=2)
    for s in (-1, 1):
        h.sphere("Narina", dark, 0.22, pos=(-3.2, 0.38, s * 0.46), scale=(0.7, 0.8, 1), segments=7, rings=4)
        h.sphere("Olho", c(255, 236, 96), 0.68, pos=(-0.98, 0.98, s * 0.86), scale=(0.85, 1, 0.9), segments=12, rings=8)
        h.sphere("Pupila", INK, 0.36, pos=(-1.44, 1.02, s * 0.88), scale=(0.5, 1.25, 0.6), segments=8, rings=5)
        h.sphere("Brilho", WHITE, 0.13, pos=(-1.6, 1.3, s * 0.88 - 0.12), segments=5, rings=3)
        _taper(h, "Sobrancelha", dark, (-1.66, 1.4, s * 0.42), (-0.75, 1.95, s * 1.35), 0.26, 0.2, 7, 2, {})
        h.tube("Chifre", horn, [(0.2, 1.1, s * 0.75), (0.75, 1.9, s * 1.05), (1.55, 2.4, s * 1.3)], 0.3, segments=7, cap_rings=1)
        h.lathe("Chifre", horn, [(0.31, 0.0), (0.0, 1.0)], pos=(1.5, 2.36, s * 1.28), rot=(s * 22, 0, -66), segments=7)
        h.slab("Orelha", wing, lp.rounded_outline([(0.0, -0.5), (1.9, -0.9), (1.5, 0.0), (2.1, 0.7), (0.9, 0.7), (0.0, 0.6)], 0.12, 2), 0.18, pos=(0.35, 0.1, s * 1.4), rot=(0, s * -38, 0), plane="XY", bevel=0.05, segments=1)
        for k in range(4):
            h.lathe("Dente", WHITE, [(0.0, -0.56 if k == 0 else -0.4), (0.17, 0.05), (0.0, 0.08)], pos=(-2.95 + 0.52 * k, -0.68, s * 0.8), segments=5)
    q = Sub(m, jaw, (0, 0, 14), label="Queixo")
    soft(q, "Queixo", green, (3.0, 0.56, 1.8), (-1.35, -0.28, 0), 0.26, bevel=0.24, segments=1, steps=2)
    soft(q, "Queixo", red, (2.3, 0.2, 1.1), (-1.35, 0.08, 0), 0.1, bevel=0.08, segments=1, steps=1)
    for s in (-1, 1):
        for k in range(3):
            q.lathe("Queixo", WHITE, [(0.15, 0.0), (0.0, 0.42)], pos=(-2.55 + 0.6 * k, 0.0, s * 0.72), segments=5)
    # o fogo, que só sai com alguém correndo
    f = Sub(m, (-9.55, 9.15, 0), (0, 0, 114), scale=(0.94, 0.94, 0.94))
    f.lathe("Fogo", lava, [(0.0, -0.1), (0.42, 0.2), (0.78, 1.1), (0.5, 1.75), (0.0, 2.4)], segments=10, **NEON)
    f.lathe("Fogo", sun, [(0.0, 0.0), (0.3, 0.3), (0.5, 1.0), (0.0, 1.8)], pos=(0, 0, 0), scale=(1.0, 1.0, 1.7), segments=8, **NEON)

    # as asas, que batem
    for s, label in ((-1, "AsaE"), (1, "AsaD")):
        a = Sub(m, (-6.4, 5.4, s * 2.7), (0, s * -10, 0), label=label)
        rim = [(0.0, 0.3), (1.9, 3.7), (4.2, 5.5), (4.55, 3.7), (3.7, 2.9), (4.1, 1.5), (3.0, 1.35), (2.9, -0.1), (1.5, 0.45), (0.0, -0.7)]
        a.prism("Asa", wing, [(s * u, v) for u, v in (rim if s < 0 else rim[::-1])], 0.16, plane="ZY")
        bones = (((0, 0, 0), (0, 3.7, s * 1.9), 0.42, 0.28), ((0, 3.7, s * 1.9), (0, 5.6, s * 4.25), 0.27, 0.12), ((0, 3.7, s * 1.9), (0, 3.7, s * 4.5), 0.2, 0.1),
                 ((0, 3.7, s * 1.9), (0, 1.5, s * 4.05), 0.2, 0.1), ((0, 3.7, s * 1.9), (0, 0.0, s * 2.85), 0.2, 0.1))
        for p0, p1, r0, r1 in bones:
            _taper(a, "Osso", dark, p0, p1, r0, r1, 7, 1, {})
        a.lathe("Garra", gold, [(0.24, 0.0), (0.0, 0.9)], pos=(0, 3.85, s * 1.85), rot=(s * -24, 0, 0), segments=6)

    # as patas da frente e as de trás, com as unhas de ouro
    for s in (-1, 1):
        _taper(m, "Pata", green, (-7.6, 3.2, s * 3.1), (-8.9, 0.95, s * 3.9), 1.05, 0.62, 10, 2, {})
        m.sphere("Pata", green, 0.86, pos=(-9.2, 0.62, s * 3.95), scale=(1.15, 0.72, 1), segments=11, rings=7)
        soft(m, "Coxa", green, (3.4, 2.5, 1.5), (2.7, 1.4, s * 4.0), 1.2, bevel=0.55, steps=3)
        m.sphere("Pata", green, 0.85, pos=(3.0, 0.5, s * 4.95), scale=(1.3, 0.6, 0.85), segments=10, rings=6)
        for k in range(3):
            m.lathe("Unha", gold, [(0.23, 0.0), (0.0, 0.66)], pos=(-9.95, 0.45, s * 3.95 + 0.48 * (k - 1)), rot=(0, 0, 105), segments=6)
            m.lathe("Unha", gold, [(0.2, 0.0), (0.0, 0.56)], pos=(1.98, 0.36, s * 4.95 + 0.4 * (k - 1)), rot=(0, 0, 100), segments=6)
            m.dome("Escama", dark, 0.36, 0.16, pos=(1.9 + 0.8 * k, 1.95 - 0.35 * abs(k - 1), s * 4.72), rot=(s * 84, 0, 0), segments=6, rings=2)

        # os lados: o lombo com as placas de ouro e os espinhos
        soft(m, "Lombo", green, (9.8, 1.6, 1.5), (0.3, 0.85, s * 3.2), 0.76, bevel=0.5, steps=2)
        soft(m, "Barriga", belly, (8.4, 0.5, 0.4), (-0.4, 0.45, s * 3.92), 0.2, bevel=0.12, segments=1, steps=1)
        for k in range(6):
            m.lathe("Espinho", gold, [(0.36, 0.0), (0.0, 0.78 - 0.05 * k)], pos=(-3.6 + 1.5 * k, 1.56, s * 3.2), rot=(0, 0, -16), scale=(1, 1, 0.6), segments=6)
        for k in range(4):
            m.dome("Escama", (dark, light)[k % 2], 0.4, 0.18, pos=(-3.4 + 1.4 * k, 1.1, s * 3.92), rot=(s * 82, 0, 0), segments=6, rings=2)

    # o rabo, dobrado para o lado, com a ponta de flecha
    t = Sub(m, (0, 0, 0), label="Cauda")
    tail = [(3.0, 1.0, -4.6), (1.3, 0.8, -5.7), (-0.9, 0.62, -6.2), (-2.9, 0.6, -6.2), (-4.4, 0.95, -5.7)]
    line, wide = curve(tail, [0.98, 0.8, 0.62, 0.46, 0.24], 2)
    t.tube("Cauda", green, line, wide, segments=9, cap_rings=1)
    t.slab("Cauda", wing, lp.rounded_outline([(0.3, -0.25), (-0.5, -1.0), (-2.0, 0.0), (-0.5, 1.0), (0.3, 0.25)], 0.16, 2), 0.36, pos=(-4.3, 0.95, -5.75), rot=(-52, -28, -12), plane="XZ", bevel=0.1, segments=1)
    for k, (x, h2, z) in enumerate(((1.6, 1.55, -5.55), (-0.2, 1.3, -6.05), (-1.9, 1.1, -6.2))):
        t.lathe("Cauda", gold, [(0.3, 0.0), (0.0, 0.62)], pos=(x, h2 - 0.08, z), scale=(1, 1, 0.6), segments=6)

    # o painel de quem corre: a sela de couro verde com a moldura de ouro e as pedras preciosas
    soft(m, "Sela", dark, (0.6, 5.9, 6.4), (-5.05, 4.2, 0), 1.3, plane="ZY", bevel=0.2, segments=1)
    m.loop("Debrum", gold, [(-4.74, 4.2 + v, u) for u, v in lp.rounded_outline([(-2.95, -2.7), (2.95, -2.7), (2.95, 2.7), (-2.95, 2.7)], 1.1, 3)], 0.13, segments=4)
    e.tela(c(10, 46, 40), gold, w=4.9, h=2.4)
    for k, color in enumerate((c(90, 240, 255), c(255, 90, 150), c(255, 226, 90), c(170, 120, 255), c(120, 255, 130))):
        m.sphere("PiscaA" if k % 2 else "PiscaB", color, 0.26, pos=(-4.7, 3.75, -1.8 + 0.9 * k), scale=(0.6, 1, 1), segments=8, rings=4, **NEON)
    for k in range(3):
        soft(m, "Barriga", belly, (0.24, 0.56, 3.5 - 0.3 * k), (-4.7, 3.05 - 0.66 * k, 0), 0.24, plane="ZY", bevel=0.08, segments=1, steps=1)

    # o tesouro: o monte de ouro, as moedas, a coroa, a taça, a pedra que gira e o filhote no ovo
    m.lathe("Ouro", gold, [(2.3, 0.0), (1.9, 0.45), (1.1, 0.95), (0.0, 1.15)], pos=(0.2, 0, 5.55), scale=(1.25, 1, 0.72), segments=13)
    rnd = lp.random.Random(15)
    for k in range(12):
        a = 2 * math.pi * k / 12
        d = rnd.uniform(0.72, 1.12)
        m.cylinder("Moeda", (gold, deep, c(255, 220, 110))[k % 3], 0.13, 0.4, pos=(0.2 + 2.6 * d * math.cos(a), 0.42 - 0.34 * (d - 0.72) / 0.4, 5.55 + 1.5 * d * math.sin(a)), rot=(rnd.uniform(-30, 30), 0, rnd.uniform(-30, 30)), segments=9)
    o = Sub(m, (-0.9, 0.7, 5.6), (0, 14, 6), label="Ovo")
    o.lathe("Ovo", horn, [(0.0, -0.5), (0.7, -0.2), (0.98, 0.4), (0.92, 0.95), (0.78, 1.15), (0.7, 0.9), (0.0, 0.8)], segments=12)
    o.sphere("Ovo", light, 0.74, pos=(0, 1.1, 0), segments=11, rings=7)
    for s in (-1, 1):
        o.sphere("Ovo", WHITE, 0.24, pos=(-0.6, 1.3, s * 0.28), segments=8, rings=5)
        o.sphere("Ovo", INK, 0.13, pos=(-0.8, 1.3, s * 0.26), segments=6, rings=4)
    o.sphere("Ovo", light, 0.36, pos=(-0.7, 0.95, 0), scale=(1, 0.7, 1.1), segments=8, rings=5)
    o.lathe("Ovo", horn, [(0.8, 0.0), (0.66, 0.42), (0.0, 0.82)], pos=(0.1, 1.48, 0), rot=(0, 0, -16), segments=10)
    for a in (0.4, 2.2, 4.4):
        o.sphere("Ovo", wing, 0.2, pos=(0.92 * math.cos(a), 0.35, 0.92 * math.sin(a)), segments=6, rings=3)
    gem(m, "Gema", c(255, 70, 130), 0.62, (1.5, 1.95, 5.3), sides=8, **NEON)
    for x, z, color in ((2.4, 5.7, c(80, 226, 255)), (0.6, 6.7, c(170, 120, 255)), (-2.3, 6.3, c(120, 255, 130))):
        gem(m, "Pedra", color, 0.34, (x, 0.5, z), sides=6, rot=(24, 0, 30), **NEON)
    k = Sub(m, (0.75, 1.02, 6.2), (16, 0, -14))
    k.lathe("Coroa", gold, [(0.56, 0.0), (0.62, 0.34), (0.5, 0.34), (0.46, 0.04)], segments=10)
    for q2 in range(5):
        a = 2 * math.pi * q2 / 5
        k.lathe("Coroa", gold, [(0.17, 0.0), (0.0, 0.52)], pos=(0.56 * math.cos(a), 0.3, 0.56 * math.sin(a)), segments=5)
        k.sphere("Rubi", red, 0.1, pos=(0.57 * math.cos(a), 0.84, 0.57 * math.sin(a)), segments=5, rings=3)
    return e.done()


ALL = {6: viatura, 9: cofre, 13: vulcao, 15: dragao}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
