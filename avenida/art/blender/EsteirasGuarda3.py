"""
EsteirasGuarda3: as esteiras tradicionais com guardião dos níveis 11 a 15 (ver o EsteirasGuarda.py): a onça de ouro, o cervo de cristal, o Boitatá, a
harpia celestial e o dragão da avenida.

Rodar: python3 avenida/art/blender/build_all.py EsteirasGuarda3"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import METAL, NEON, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasGuarda import BACK, FRONT, IN, OUT, RAIL, SIDES, TOP_IN, TOP_OUT, Guarda, aim, bolt, claw, cuff, eye, seated, stroke  # noqa: E402,F401
from EsteirasNovas import Sub, capsule_between, curve, disc  # noqa: E402,F401
from clay import Clay, egg, lay, paint, split, spots  # noqa: E402

c = lp.rgb


# ------------------------------------------------------------------------------------------------------------------------------------------ 11


def jewels(m, clay, setting, stone, rows, k=1.0, pair=True, **kw):
    """As manchas de pedra: a base escura, de contorno torto, e a esmeralda clara por cima."""
    rows = [(p, r * k, *more) for p, r, *more in rows]
    spots(m, clay, "Mancha", setting, rows, out=0.05, sides=9, wave=0.2, wide=1.2, pair=pair, **kw)
    spots(m, clay, "Pedra", stone, [(p, r * 0.6, *more) for p, r, *more in rows], out=0.12, sides=7, wave=0.12, wide=1.2, sink=0.0, pair=pair, **kw)


def onca():
    """A onça de ouro: ela abraça a esteira por trás, com a cabeça em cima do arco, os braços de ouro com faixas e pedras nos corrimãos e as garras no
    chão. As manchas são esmeraldas deitadas na pele. Do lado da praça, as costas pintadas e o rabo enrolado."""
    gold, light, deep = c(255, 184, 30), c(255, 224, 132), c(196, 118, 14)
    stone, dark, setting, emerald, ivory, glow = c(14, 70, 60), c(10, 24, 28), c(10, 70, 52), c(20, 190, 112), c(255, 248, 228), c(96, 255, 160)
    e = Guarda(11, movers={"Orelha": ((-5.3, 12.4, 0), (0, 0, 1)), "Rabo": ((-9.0, 1.0, 0), (0, 1, 0))}, hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE)
    m = e.m
    e.deck(stone, c(24, 28, 34), gold, gold, rail_mat=METAL)
    e.arch(stone, segments=2, steps=4)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.5, high=TOP_OUT - 0.4, r=1.3, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(dark)
    e.screen(dark, gold, **METAL)
    e.motor(stone, gold)
    for s in SIDES:
        soft(m, "Saia", stone, (8.4, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=2, steps=3)
        soft(m, "Friso", gold, (6.6, 0.24, 0.12), (-1.2, 0.5, s * 4.3), 0.1, plane="XY", bevel=0.05, steps=2, segments=1, **METAL)

    # a cabeça, desenhada no tamanho dela e posta um pouco maior
    top = Sub(m)
    top.at = lp.place((-5.2, 7.45, 0), scale=1.17) @ lp.place((5.3, -7.4, 0))
    h = Clay(0.5)
    h.ball((-5.3, 9.95, 0), (2.35, 2.15, 2.9))
    h.ball((-4.5, 9.0, 1.75), (1.65, 1.4, 1.45), pair=True)
    h.bone((-5.1, 9.2, 2.3), (-5.5, 8.2, 3.35), 0.95, 0.2, k=0.5, pair=True)
    h.ball((-3.2, 8.75, 0), (1.5, 1.05, 1.5))
    h.ball((-2.45, 8.55, 0.64), (0.95, 0.8, 0.86), k=0.3, pair=True)
    h.ball((-3.0, 7.85, 0), (1.05, 0.62, 0.95), k=0.25)
    h.bone((-4.3, 10.35, 0), (-2.1, 9.3, 0), 0.95, 0.55, k=0.5)
    h.bone((-3.1, 10.2, 0.62), (-3.95, 11.0, 2.1), 0.44, 0.34, k=0.35, pair=True)
    h.ball((-2.75, 9.72, 1.38), (0.7, 0.62, 0.8), k=0.3, cut=True, pair=True)
    h.slice((-6.6, 0, 0), (-1, 0, 0), k=0.3)
    paint(top, h, 860, ("Cabeca", gold, "Metal"), [("Cabeca", light, "", egg((-2.55, 8.0, 0), (1.75, 1.12, 1.78)))], cell=0.16)
    eye(top, h, (1.0, 9.82, 1.45), (-1, -0.02, 0.02), 0.66, glow, dark, gold, wide=1.25, tilt=16, look=0.5, slit=0.24, lid_mat=METAL)
    n = Clay(0.12)
    n.ball((-1.62, 9.12, 0), (0.36, 0.3, 0.64))
    n.ball((-1.6, 8.9, 0), (0.3, 0.32, 0.36))
    lay(top, "Boca", dark, *n.skin(90, 0.08))
    stroke(top, h, "Boca", dark, [(-1.4, 8.75, 0), (-1.45, 8.3, 0)], 0.08, n=2)
    for s in SIDES:
        stroke(top, h, "Boca", dark, [(-1.5, 8.22, 0), (-1.55, 8.02, 0.5 * s), (-2.0, 8.0, 1.1 * s), (-2.9, 8.35, 1.8 * s)], 0.09)
        claw(top, ivory, (-1.8, 8.04, 0.66 * s), 0.85, 0.2, way=(0.1, -1, 0), hook=0.0, label="Dente", segments=7)
    jewels(top, h, setting, emerald, [
        ((-4.0, 12.0, 0.62), 0.36, dict(angle=65)), ((-5.1, 12.3, 0.0), 0.36), ((-3.75, 11.45, 1.55), 0.32, dict(angle=20)), ((-5.0, 12.1, 1.5), 0.36, dict(angle=-30)),
        ((-4.1, 9.75, 2.95), 0.36, dict(angle=80)), ((-3.3, 9.0, 2.75), 0.28), ((-5.1, 10.6, 3.0), 0.38, dict(angle=70)), ((-4.6, 8.6, 3.2), 0.32), ((-6.0, 11.3, 2.2), 0.36)])
    spots(top, h, "Pedra", dark, [((-1.9, 8.75, 1.02), 0.07), ((-2.05, 8.45, 1.25), 0.07), ((-2.3, 8.75, 1.4), 0.07)], out=0.05, sides=5, rings=1)
    # a pedra da testa, no engaste de ouro
    spots(top, h, "Friso", light, [((-3.55, 11.25, 0), 0.42, dict(wide=0.78))], out=0.07, sides=4, rings=2, material="Metal", angle=0, wave=0)
    spots(top, h, "Pedra", emerald, [((-3.55, 11.25, 0), 0.3, dict(wide=0.78))], out=0.2, sides=4, rings=1, angle=0, wave=0)

    # as orelhas
    o, dish = Clay(0.1), egg((-4.72, 12.1, 2.06), (0.6, 0.66, 0.66), rot=(16, 0, 0))
    o.ball((-5.35, 12.0, 2.0), (0.62, 0.98, 0.98), rot=(16, 0, 0))
    o.ball((-4.72, 12.1, 2.06), (0.6, 0.66, 0.66), rot=(16, 0, 0), cut=True)
    pts, tris = o.skin(170, 0.1, mirror=False)
    pts, inner, outer = split(o, pts, tris, lambda q: dish(q) - 0.05)
    for side in (False, True):
        lay(top, "Orelha", dark, pts, inner, mirror=side)
        lay(top, "Orelha", gold, pts, outer, "Metal", mirror=side)

    # os braços: os corrimãos
    a = Clay(0.4)
    a.line([(-5.2, 6.4, 3.75), (-3.4, 5.35, 3.65), (-1.6, 3.95, 3.6), (0.5, 2.6, 3.62), (2.2, 1.7, 3.7)], [1.05, 1.0, 0.78, 0.8, 0.66])
    a.ball((-4.7, 6.25, 3.8), (1.6, 1.4, 1.15), rot=(0, 0, -32))
    a.ball((-0.4, 3.2, 3.66), (1.35, 0.84, 0.9), rot=(0, 0, -32))
    a.bone((-1.5, 3.6, 3.8), (-2.5, 2.7, 4.35), 0.6, 0.12, k=0.4)
    a.ball((2.9, 1.0, 3.75), (1.4, 0.98, 1.16))
    for k, z in enumerate((-0.86, -0.29, 0.29, 0.86)):
        a.ball((3.85 + (0.14 if k in (1, 2) else 0), 0.6, 3.8 + z), (0.74, 0.6, 0.39), k=0.14)
    a.slice((0, 0.03, 0), (0, -1, 0))
    pts, tris = a.skin(470, 0.15, mirror=False)
    for side in (False, True):
        lay(m, "Braco", gold, pts, tris, "Metal", mirror=side)
    jewels(m, a, setting, emerald, [
        ((-4.9, 7.6, 4.1), 0.42), ((-3.8, 6.8, 3.6), 0.4, dict(angle=40)), ((-4.4, 6.3, 5.0), 0.42), ((-3.0, 5.6, 4.6), 0.36, dict(angle=60)),
        ((-0.9, 4.3, 3.4), 0.34, dict(angle=20)), ((0.3, 3.6, 4.0), 0.34, dict(angle=70)), ((-0.2, 3.0, 4.6), 0.34), ((2.5, 2.1, 3.5), 0.34, dict(angle=30)), ((3.0, 1.6, 4.5), 0.3)])
    for s in SIDES:
        for k, z in enumerate((-0.86, -0.29, 0.29, 0.86)):
            claw(m, ivory, (4.4 + (0.14 if k in (1, 2) else 0), 0.66, s * (3.8 + z)), 0.85, 0.19, way=(1, -0.2, 0.05 * s), hook=0.5, segments=7)
        for p, way, r in (((-2.35, 4.55, s * 3.62), (1, -0.72, 0), 0.98), ((1.55, 2.02, s * 3.67), (1, -0.55, 0), 0.8)):
            cuff(m, "Faixa", stone, p, way, r, 0.66, segments=14, thick=0.1)
            for t in (-0.36, 0.36):
                d = lp.Vector(way).normalized() * t
                cuff(m, "Friso", gold, (p[0] + d.x, p[1] + d.y, p[2]), way, r, 0.16, segments=14, thick=0.17, **METAL)
            q = seated(m, (p[0] + 0.5 * r + 0.1, p[1] + 0.86 * r + 0.06, p[2]), (0.55, 1, 0))
            q.lathe("Pedra", emerald, [(0.36, 0.0), (0.3, 0.16), (0.0, 0.24)], rot=(0, 0, -90), segments=8)
            q.lathe("Friso", gold, [(0.48, -0.1), (0.46, 0.08), (0.34, 0.1)], rot=(0, 0, -90), segments=8, **METAL)

    # o corpo sentado atrás do arco, com a coleira
    b = Clay(0.7)
    b.ball((-7.1, 4.3, 0), (2.3, 4.3, 3.4))
    b.ball((-6.7, 7.3, 0), (1.8, 1.9, 2.9))
    b.ball((-7.2, 1.9, 2.6), (2.1, 1.95, 1.5), pair=True)
    b.ball((-6.3, 0.6, 3.75), (1.4, 0.62, 0.8), k=0.3, pair=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0))
    paint(m, b, 520, ("Corpo", gold, "Metal"), cell=0.22)
    rows = [((-11, y, z), r, dict(way=(1, 0, 0), angle=a)) for y, z, r, a in (
        (6.7, 0.95, 0.52, 20), (6.2, 2.35, 0.5, 60), (5.3, 0.0, 0.5, 90), (5.0, 1.5, 0.56, 10), (4.2, 2.75, 0.5, 70), (3.7, 0.85, 0.56, 40), (3.0, 2.1, 0.54, 0), (2.2, 0.95, 0.46, 80), (1.7, 2.9, 0.5, 30), (1.0, 1.9, 0.4, 0))]
    jewels(m, b, setting, emerald, rows)
    # o rabo
    pts, rad = curve([(-8.6, 0.9, 0), (-9.9, 0.8, 0.7), (-10.8, 1.7, 1.7), (-10.8, 3.2, 2.0), (-10.1, 4.5, 1.6), (-10.2, 5.8, 1.3)], [0.56, 0.56, 0.54, 0.5, 0.5, 0.56], n=3)
    m.tube("Rabo", gold, pts[:-3], rad[:-3], segments=10, cap_rings=2, **METAL)
    m.tube("Rabo", dark, pts[-4:], [r + 0.03 for r in rad[-4:]], segments=10, cap_rings=3)
    for k in (6, 9):
        d = lp.Vector(pts[k + 1]) - lp.Vector(pts[k - 1])
        cuff(m, "Rabo", dark, pts[k], d, rad[k], 0.4, segments=10, thick=0.05)
    return e.done()


ALL = {11: onca}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
