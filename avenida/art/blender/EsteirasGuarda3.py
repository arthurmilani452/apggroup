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
from EsteirasGuarda import BACK, FRONT, IN, OUT, RAIL, SIDES, TOP_IN, TOP_OUT, Guarda, aim, band, bolt, claw, eye, seated, stroke  # noqa: E402,F401
from EsteirasNovas import Sub, capsule_between, curve, disc  # noqa: E402,F401
from clay import Clay, egg, lay, paint, rosettes, split, spot, spots  # noqa: E402

c = lp.rgb


# ------------------------------------------------------------------------------------------------------------------------------------------ 11


def gem(m, p, n, r, stone, setting, sides=8, tall=0.5, wide=1.0, **mat):
    """A pedra grande no engaste: a beirada de metal e a pedra lapidada."""
    q = seated(m, p, n)
    q.lathe("Engaste", setting, [(r * 1.34, -0.12), (r * 1.3, r * 0.24), (r * 1.02, r * 0.3)], rot=(0, 0, -90), segments=sides, scale=(1, 1, wide), **mat)
    q.lathe("Pedra", stone, [(r * 1.04, r * 0.1), (r * 0.72, r * tall), (0.0, r * tall)], rot=(0, 0, -90), segments=sides, scale=(1, 1, wide))


def onca():
    """A onça de ouro: ela abraça a esteira por trás, com a cabeça em cima do arco, os braços de ouro com faixas e pedras nos corrimãos e as garras no
    chão. O pelo é de onça de verdade (pinta cheia na cara e nos braços, roseta aberta nas costas) e a esmeralda fica nas joias. Do lado da praça, a coleira,
    as espáduas, a risca da coluna, as coxas e o rabo enrolado."""
    gold, light, amber = c(255, 184, 30), c(255, 226, 140), c(212, 124, 14)
    stone, dark, emerald, ivory, glow = c(14, 66, 58), c(10, 28, 28), c(18, 196, 116), c(255, 248, 228), c(96, 255, 160)
    e = Guarda(11, movers={"Orelha": ((-5.3, 12.6, 0), (0, 0, 1)), "Rabo": ((-9.0, 1.0, 0), (0, 1, 0))}, hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3480)
    m = e.m
    e.deck(stone, c(24, 28, 34), gold, stone, rail_mat=METAL, hub_mat={})
    e.arch(stone, segments=2, steps=4)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.5, high=TOP_OUT - 0.4, r=1.3, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(dark)
    e.screen(dark, gold, **METAL)
    e.motor(stone, gold, vent_mat=METAL)
    for s in SIDES:
        soft(m, "Saia", stone, (8.4, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)
        rbox(m, "Friso", gold, (6.4, 0.24, 0.12), (-1.2, 0.5, s * 4.3), bevel=0.04, **METAL)

    # a cabeça, desenhada no tamanho dela e posta um pouco maior
    top = Sub(m)
    top.at = lp.place((-5.2, 7.62, 0), scale=1.21) @ lp.place((5.3, -7.4, 0))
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
    h.bone((-6.3, 9.8, 0), (-6.7, 7.4, 0), 1.7, 1.7, k=0.7, flat=(1, 1, 1.3))
    h.slice((-5.3, 7.9, 0), (-0.17, -1, 0), k=0.1)
    paint(top, h, 860, ("Cabeca", gold, "Metal"), [("Cabeca", light, "", egg((-2.55, 8.0, 0), (1.75, 1.12, 1.78)))], cell=0.17)
    eye(top, h, (1.0, 9.82, 1.45), (-1, -0.02, 0.02), 0.66, glow, dark, gold, wide=1.25, tilt=16, look=0.5, slit=0.24, out=0.07, lid_mat=METAL)
    n = Clay(0.12)
    n.ball((-1.62, 9.12, 0), (0.36, 0.3, 0.64))
    n.ball((-1.6, 8.9, 0), (0.3, 0.32, 0.36))
    lay(top, "Boca", dark, *n.skin(70, 0.08))
    stroke(top, h, "Boca", dark, [(-1.4, 8.75, 0), (-1.45, 8.3, 0)], 0.08, n=2)
    for s in SIDES:
        stroke(top, h, "Boca", dark, [(-1.5, 8.22, 0), (-1.55, 8.02, 0.5 * s), (-2.0, 8.0, 1.1 * s), (-2.9, 8.35, 1.8 * s)], 0.09, n=2)
        claw(top, ivory, (-1.8, 8.08, 0.66 * s), 0.72, 0.2, way=(0.1, -1, 0), hook=0.0, label="Dente", segments=7)
    spots(top, h, "Pinta", dark, [
        ((-3.5, 11.35, 0.95), 0.25, dict(angle=70)), ((-3.6, 11.1, 1.8), 0.23, dict(angle=30)), ((-4.15, 9.75, 2.95), 0.28, dict(angle=80)), ((-3.6, 9.0, 2.75), 0.21), ((-4.6, 8.6, 3.2), 0.27)], wide=1.35, wave=0.14, sides=6, dome=1.2)
    rosettes(top, h, "Pinta", dark, amber, [((-4.5, 12.1, 0.75), 0.46, dict(angle=80)), ((-5.3, 10.7, 3.0), 0.56, dict(angle=70)), ((-6.5, 11.4, 1.5), 0.58, dict(angle=20)), ((-7.0, 9.8, 2.2), 0.56, dict(angle=140)), ((-7.6, 10.3, 0.0), 0.6, dict(angle=50))])
    spots(top, h, "Boca", dark, [((-1.9, 8.75, 1.02), 0.09), ((-2.2, 8.5, 1.35), 0.09)], out=0.03, sides=5, dome=1)
    # a joia da testa
    at = h.hit((0, 11.05, 0), (-1, 0, 0))
    gem(top, at, (1, 0.75, 0), 0.46, emerald, light, sides=6, wide=0.8, **METAL)

    # as orelhas: por fora, a mancha clara que toda onça tem
    o, dish = Clay(0.1), egg((-4.72, 12.1, 2.06), (0.6, 0.66, 0.66), rot=(16, 0, 0))
    o.ball((-5.35, 12.0, 2.0), (0.62, 0.98, 0.98), rot=(16, 0, 0))
    o.ball((-4.72, 12.1, 2.06), (0.6, 0.66, 0.66), rot=(16, 0, 0), cut=True)
    pts, tris = o.skin(132, 0.1, mirror=False)
    pts, inner, outer = split(o, pts, tris, lambda q: dish(q) - 0.05)
    mark = spot(o, (-6.0, 12.1, 2.06), 0.5, out=0.05, wide=1.0)
    for side in (False, True):
        lay(top, "Orelha", dark, pts, inner, mirror=side)
        lay(top, "Orelha", gold, pts, outer, "Metal", mirror=side)
        lay(top, "Orelha", dark, *mark, mirror=side)

    # os braços: os corrimãos
    a = Clay(0.4)
    a.line([(-5.2, 6.5, 3.75), (-3.4, 5.4, 3.65), (-1.6, 3.95, 3.6), (0.4, 2.6, 3.62), (1.9, 1.75, 3.7)], [1.05, 1.0, 0.76, 0.84, 0.66])
    a.ball((-4.6, 6.4, 3.85), (1.8, 1.6, 1.2), rot=(0, 0, -32))
    a.ball((-0.5, 3.25, 3.66), (1.4, 0.92, 0.94), rot=(0, 0, -32))
    a.bone((-1.5, 3.6, 3.8), (-2.5, 2.7, 4.35), 0.6, 0.12, k=0.4)
    a.ball((2.55, 1.05, 3.8), (1.45, 1.04, 1.24))
    toes = [(3.5 + (0.18 if k in (1, 2) else 0), 3.82 + z) for k, z in enumerate((-0.98, -0.33, 0.33, 0.98))]
    for x, z in toes:
        a.ball((x, 0.62, z), (0.8, 0.64, 0.42), k=0.09)
    a.slice((0, 0.03, 0), (0, -1, 0))
    pts, tris = a.skin(440, 0.14, mirror=False)
    for side in (False, True):
        lay(m, "Braco", gold, pts, tris, "Metal", mirror=side)
    rosettes(m, a, "Pinta", dark, amber, [((-4.5, 7.8, 4.2), 0.62, dict(angle=20)), ((-3.6, 6.9, 3.4), 0.52, dict(angle=120)), ((-4.0, 6.3, 5.1), 0.62, dict(angle=200))])
    spots(m, a, "Pinta", dark, [((-0.8, 4.3, 3.2), 0.3, dict(angle=20)), ((-0.5, 4.0, 4.2), 0.33, dict(angle=70)), ((0.3, 3.6, 3.6), 0.31), ((0.0, 3.0, 4.7), 0.3, dict(angle=40)), ((2.25, 2.1, 3.7), 0.31, dict(angle=30))],
          wide=1.35, wave=0.14, sides=6, dome=1.2)
    for s in SIDES:
        for x, z in toes:
            claw(m, ivory, (x + 0.62, 0.72, s * z), 1.02, 0.23, way=(1, -0.3, 0.04 * s), hook=0.5)
        for p, way, r in (((-2.3, 4.55, s * 3.62), (1, -0.74, 0), 0.96), ((1.35, 2.08, s * 3.67), (1, -0.57, 0), 0.82)):
            band(m, "Faixa", stone, p, way, r, 0.8, thick=0.1, segments=12, kind="flat")
            for t in (-0.38, 0.38):
                d = lp.Vector(way).normalized() * t
                band(m, "Friso", gold, (p[0] + d.x, p[1] + d.y, p[2]), way, r, 0.34, thick=0.22, segments=12, **METAL)
            up = lp.Vector((-way[1], way[0], 0)).normalized() * (r + 0.1)
            gem(m, (p[0] + up.x, p[1] + up.y, p[2]), up, 0.38, emerald, gold, **METAL)

    # o corpo sentado atrás do arco: as espáduas, a risca da coluna, a cintura, as coxas e os pés de trás
    b = Clay(0.55)
    b.ball((-6.9, 5.0, 0), (2.0, 3.9, 2.75))
    b.ball((-6.8, 7.5, 0), (1.95, 2.2, 2.85))
    b.ball((-7.0, 2.2, 0), (2.35, 2.4, 3.1))
    b.ball((-7.9, 6.3, 1.45), (1.15, 1.75, 1.2), rot=(14, 0, 0), k=0.28, pair=True)
    b.ball((-7.2, 1.9, 2.55), (2.05, 2.1, 1.55), k=0.22, pair=True)
    b.bone((-8.2, 0.5, 2.7), (-6.3, 0.5, 3.8), 0.52, 0.62, k=0.16, pair=True)
    b.line([(-8.95, 8.3, 0), (-9.35, 6.2, 0), (-9.3, 4.4, 0), (-9.75, 2.4, 0)], [0.3, 0.42, 0.36, 0.3], k=0.35, cut=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    paint(m, b, 560, ("Corpo", gold, "Metal"), cell=0.2)
    marks = [((-11, y, z), r, dict(way=(1, 0, 0), angle=a)) for y, z, r, a in ((6.7, 1.4, 0.68, 40), (5.2, 1.85, 0.68, 150), (3.75, 1.1, 0.64, 260), (3.2, 2.65, 0.7, 20), (1.9, 1.6, 0.66, 110), (1.35, 3.1, 0.56, 200))]
    rosettes(m, b, "Pinta", dark, amber, marks, gems=(1, 3), gem=emerald)
    spots(m, b, "Pinta", dark, [((-11, y, z), r, dict(way=(1, 0, 0), angle=a)) for y, z, r, a in ((7.5, 0.5, 0.28, 20), (6.0, 0.6, 0.3, 80), (4.6, 0.55, 0.28, 120), (4.3, 2.5, 0.26, 10), (2.5, 0.55, 0.26, 60))], wide=1.35, wave=0.14, sides=6, dome=1.2)
    # a coleira, com as pedras do lado da praça
    ring = Sub(m, (-6.55, 8.2, 0), (0, 0, -14))
    ring.torus("Coleira", gold, 2.62, 0.34, segments=20, tube_segments=5, scale=(0.76, 1.0, 1.0), **METAL)
    for deg in (180, 138, 222, 100, 260):
        q = math.radians(deg)
        out = lp.Vector((math.cos(q) / 0.76, 0.12, math.sin(q))).normalized()
        gem(ring, (2.62 * 0.76 * math.cos(q) + 0.3 * out.x, 0.04, 2.62 * math.sin(q) + 0.3 * out.z), out, 0.4 if deg != 180 else 0.56, emerald, gold, **METAL)
    # o rabo
    pts, rad = curve([(-8.2, 1.3, -0.1), (-9.7, 0.85, 0.6), (-10.8, 1.6, 1.6), (-10.9, 3.1, 2.0), (-10.2, 4.4, 1.7), (-10.2, 5.7, 1.4)], [0.62, 0.6, 0.56, 0.52, 0.5, 0.5], n=3)
    m.tube("Rabo", gold, pts[:-3], rad[:-3], segments=9, cap_rings=0, **METAL)
    m.tube("Rabo", dark, pts[-5:], [r + d for r, d in zip(rad[-5:], (0.14, 0.22, 0.24, 0.16, 0.02))], segments=9, cap_rings=2)
    for k in (5, 8):
        d = lp.Vector(pts[k + 1]) - lp.Vector(pts[k - 1])
        band(m, "Rabo", dark, pts[k], d, rad[k], 0.55, thick=0.1, segments=9, kind="step")
    return e.done()


ALL = {11: onca}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
