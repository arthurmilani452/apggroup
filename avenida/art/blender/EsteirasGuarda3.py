"""
EsteirasGuarda3: as esteiras tradicionais com guardião dos níveis 11 a 15 (ver o EsteirasGuarda.py): a onça de ouro, o cervo de cristal, o Boitatá, a
harpia celestial e o dragão da avenida.

Rodar: python3 avenida/art/blender/build_all.py EsteirasGuarda3"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import lowpoly as lp  # noqa: E402
from Bases import METAL, NEON, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasGuarda import BACK, FRONT, IN, OUT, SIDES, TOP_IN, TOP_OUT, Guarda, aim, band, claw, eye, feather, head, limbs, seated, shade, shape_band, stroke  # noqa: E402
from EsteirasNovas import Sub, curve, disc  # noqa: E402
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
    e.arch(stone, segments=2, steps=3)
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
    lay(top, "Cabeca", dark, *n.skin(70, 0.08))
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
    pts, tris = a.skin(406, 0.14, mirror=False)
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
    shade(m, b, 104, (gold, "Metal"))
    # o rabo
    pts, rad = curve([(-8.2, 1.3, -0.1), (-9.6, 0.85, 0.6), (-10.6, 1.6, 1.6), (-10.7, 3.1, 1.95), (-10.1, 4.4, 1.7), (-10.1, 5.7, 1.4)], [0.62, 0.6, 0.56, 0.52, 0.5, 0.5], n=3)
    m.tube("Rabo", gold, pts[:-3], rad[:-3], segments=9, cap_rings=0, **METAL)
    m.tube("Rabo", dark, pts[-5:], [r + d for r, d in zip(rad[-5:], (0.14, 0.22, 0.24, 0.16, 0.02))], segments=9, cap_rings=2)
    for k in (5, 8):
        d = lp.Vector(pts[k + 1]) - lp.Vector(pts[k - 1])
        band(m, "Rabo", dark, pts[k], d, rad[k], 0.55, thick=0.1, segments=9, kind="step")
    return e.done()



# ------------------------------------------------------------------------------------------------------------------------------------------ 12


def crystal(m, label, color, p, way, tall, r, sides=6, **mat):
    """Um cristal de pé: o prisma que engorda um tico e a ponta lapidada. Nasce em `p` e cresce para `way`."""
    s = Sub(m)
    s.at = aim(p, way) @ lp.place(rot=(0, 0, -90))
    s.lathe(label, color, [(r * 0.72, 0.0), (r, tall * 0.3), (r * 0.86, tall * 0.7), (0.0, tall)], segments=sides, **mat)


def facets(m, clay, triangles, label, tones, cell=0.2, mirror=True, both=False):
    """A pele lapidada: poucos triângulos grandes, cada um do tom que a conta dele escolher. `tones`: [(cor, material, conta(normal, meio) ou None), ...];
    a primeira que aceita manda. `both`: a pele do +Z e o reflexo dela."""
    points, faces = clay.skin(triangles, cell, mirror)
    a, b, d = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    n, mid = np.cross(b - a, d - a), (a + b + d) / 3
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    left = np.ones(len(faces), bool)
    for color, material, test in tones:
        pick = left & (test(n, mid) if test else True)
        for side in (False, True) if both else (False,):
            lay(m, label, color, points, faces[pick], material, mirror=side)
        left &= ~pick


def cervo():
    """O cervo de cristal: lapidado em facetas de gelo, com a galhada alta de pontas acesas, a gola de pingentes de neve, os cascos nos corrimãos e os
    cristais que nascem do chão dos dois lados."""
    ice, light, deep, night = c(134, 204, 255), c(222, 244, 255), c(58, 124, 232), c(20, 40, 92)
    lilac, snow, glow = c(176, 156, 255), c(255, 255, 255), c(130, 245, 255)
    e = Guarda(12, movers={"Orelha": ((-5.9, 12.0, 0), (0, 0, 1)), "Rabo": ((-8.9, 2.4, 0), (0, 0, 1))}, keep=("Galho",), hides=("Palpebra", "Ponta"), sharp=math.radians(13))
    m = e.m
    e.deck(deep, night, light, deep, hub_mat={})
    e.arch(deep, segments=1, steps=2, r=1.5)
    e.arch(light, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.66, high=TOP_OUT - 0.5, r=1.1, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=2, label="Friso")
    e.hollow(night)
    e.screen(night, light)
    e.motor(deep, light)
    for s in SIDES:
        soft(m, "Saia", deep, (8.4, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.4, plane="XZ", bevel=0.2, segments=1, steps=1)
        rbox(m, "Friso", light, (6.4, 0.22, 0.12), (-1.2, 0.5, s * 4.3), bevel=0.04)
        # a neve nos ombros do arco
        cap = Clay(0.16)
        for x, y, z, r in ((-5.35, 8.3, 1.9, (1.0, 0.42, 0.7)), (-5.35, 8.36, 2.85, (1.08, 0.6, 0.78)), (-5.35, 7.9, 3.7, (1.04, 0.72, 0.62)), (-5.35, 7.2, 4.05, (0.92, 0.6, 0.34))):
            cap.ball((x, y, z), r)
        for y, z, low in ((7.95, 2.25, 0.5), (7.8, 2.95, 0.85), (7.4, 3.62, 0.6)):  # a neve que escorre
            cap.bone((-4.5, y, z), (-4.5, y - low, z), 0.22, 0.12, k=0.12)
        pts, tris = cap.skin(150, 0.12, mirror=False)
        lay(m, "Neve", snow, pts, tris, mirror=s < 0)
        # os cristais do chão: de cada lado do arco e atrás
        for x, z, lean, tall, r, color in ((-5.3, 4.5, 0.1, 4.6, 0.6, lilac), (-4.35, 4.6, 0.12, 2.9, 0.5, ice), (-6.5, 4.4, 0.1, 3.3, 0.56, light), (-3.45, 4.62, 0.12, 1.7, 0.4, lilac),
                                          (-8.2, 3.9, 0.22, 2.5, 0.52, lilac), (-9.1, 3.2, 0.26, 1.6, 0.42, ice)):
            crystal(m, "Cristal", color, (x, 0.0, s * z), (-0.05 if x > -7 else -0.2, 1, s * lean), tall, r)

    # a cabeça comprida, com o focinho fino
    top = head(m, y=7.75, k=1.18)
    h = Clay(0.4)
    h.ball((-5.4, 10.4, 0), (1.8, 1.75, 1.85))
    h.ball((-4.7, 9.6, 1.0), (1.3, 1.2, 0.95), pair=True)
    h.bone((-4.9, 10.1, 0), (-2.2, 8.95, 0), 1.35, 0.78, k=0.4)
    h.ball((-2.0, 8.9, 0), (0.78, 0.7, 0.84), k=0.2)
    h.ball((-3.0, 8.3, 0), (1.3, 0.55, 0.72), k=0.2)
    h.bone((-3.3, 10.75, 0.7), (-4.6, 11.4, 1.6), 0.36, 0.4, k=0.3, pair=True)
    h.ball((-3.35, 10.1, 1.25), (0.6, 0.6, 0.6), k=0.25, cut=True, pair=True)
    h.bone((-5.9, 10.0, 0), (-6.8, 6.9, 0), 1.45, 1.9, k=0.6, flat=(1, 1, 1.12))
    h.slice((-5.3, 7.3, 0), (0, -1, 0), k=0.05)
    facets(top, h, 560, "Cabeca", [(light, "", lambda n, q: (q[:, 1] < 8.75 + 0.18 * (q[:, 0] + 2)) & (q[:, 0] > -4.6)), (light, "", lambda n, q: (n[:, 1] > 0.72) & (q[:, 0] > -4.9)), (deep, "", lambda n, q: n[:, 1] < -0.42), (ice, "", None)], cell=0.2)
    eye(top, h, (1.0, 10.25, 1.2), (-1, 0, 0), 0.66, glow, night, ice, wide=1.0, tilt=14, look=0.45, slit=0.5, out=0.1)
    n = Clay(0.1)
    n.ball((-1.35, 9.1, 0), (0.42, 0.38, 0.6))
    lay(top, "Boca", night, *n.skin(44, 0.1))
    for s in SIDES:
        stroke(top, h, "Boca", night, [(-1.5, 8.62, 0.02 * s), (-1.9, 8.42, 0.5 * s), (-2.7, 8.6, 0.9 * s)], 0.07, n=2)
        # as orelhas, folhas de gelo
        feather(top, "Orelha", ice, [(-5.7, 11.1, 1.4 * s), (-5.8, 11.75, 2.5 * s), (-5.9, 11.9, 3.9 * s)], 0.68, 0.3, up=(1, 0.35, 0))
        feather(top, "Orelha", lilac, [(-5.42, 11.2, 1.7 * s), (-5.5, 11.72, 2.5 * s), (-5.62, 11.85, 3.45 * s)], 0.42, 0.2, up=(1, 0.35, 0))
        # a galhada: o tronco e os galhos, cada um com a ponta acesa
        trunk = [(-5.5, 11.7, 0.75), (-5.9, 12.25, 1.7), (-6.1, 12.8, 2.8), (-5.9, 13.5, 3.7), (-5.3, 14.3, 4.05)]
        pts, rad = curve([(x, y, z * s) for x, y, z in trunk], [0.44, 0.42, 0.37, 0.3, 0.2], n=2)
        top.tube("Galho", lilac, pts, rad, segments=6, cap_rings=0)
        branches = [((-5.7, 12.0, 1.15), (-4.8, 12.4, 1.0), (-4.5, 13.3, 0.8)), ((-6.0, 12.5, 2.1), (-6.1, 13.3, 1.8), (-5.8, 14.4, 1.7)), ((-6.05, 13.0, 3.0), (-6.3, 13.8, 2.8), (-6.0, 14.9, 2.85)), ((-5.95, 13.2, 3.5), (-6.3, 13.3, 4.3), (-6.4, 13.8, 5.0))]
        tips = [(trunk[-2], trunk[-1])]
        for q in branches:
            q = [(x, y, z * s) for x, y, z in q]
            top.tube("Galho", lilac, q, [0.32, 0.25, 0.16], segments=5, cap_rings=0)
            tips.append((q[1], q[2]))
        for k, (a, b) in enumerate(tips):
            b = b if k else (b[0], b[1], b[2] * s)
            a = a if k else (a[0], a[1], a[2] * s)
            d = lp.Vector(b) - lp.Vector(a)
            tip = Sub(top)  # a ponta acesa continua o galho, cada vez mais fina
            tip.at = tip.at @ aim(tuple(lp.Vector(b) - d.normalized() * 0.12), d) @ lp.place(rot=(0, 0, -90))
            tip.lathe("Ponta", glow, [(0.21, 0.0), (0.17, 0.62), (0.0, 1.35)], segments=5, **NEON)

    # as pernas da frente: os corrimãos, com o joelho, o tornozelo de neve e o casco partido
    a = Clay(0.3)
    a.line([(-5.2, 6.4, 3.75), (-3.4, 5.4, 3.62), (-1.7, 4.0, 3.58)], [1.2, 1.12, 0.74])
    a.ball((-4.7, 6.2, 3.8), (1.7, 1.6, 1.2), rot=(0, 0, -32))
    a.ball((-1.5, 3.86, 3.58), (0.86, 0.8, 0.78))
    a.line([(-1.5, 3.85, 3.58), (0.6, 2.5, 3.62), (2.2, 1.5, 3.7)], [0.7, 0.54, 0.6])
    for z in (3.24, 4.24):  # o casco partido: alto atrás, fino na ponta
        a.bone((2.8, 1.0, z * 0.94 + 0.22), (4.45, 0.42, z), 0.74, 0.46, k=0.05)
    a.slice((0, 0.03, 0), (0, -1, 0))
    facets(m, a, 270, "Braco", [(lilac, "", lambda n, q: q[:, 0] > 2.75), (deep, "", lambda n, q: n[:, 1] < -0.45), (ice, "", None)], cell=0.17, mirror=False, both=True)
    for s in SIDES:
        for k in range(7):  # a franja de neve em cima do casco
            q = 2 * math.pi * k / 7
            u, w = math.cos(q), math.sin(q)
            p = lp.Vector((2.15 - 0.34 * u, 1.55 + 0.5 * u, s * (3.7 + 0.6 * w)))
            feather(m, "Franja", snow, [tuple(p), tuple(p + lp.Vector((0.85 + 0.1 * u, -0.45 + 0.4 * u, s * 0.42 * w)))], 0.34, 0.16, up=(0.5 * u, u, s * w))
        for x, y, tall in ((-3.2, 4.45, 1.2), (-2.4, 3.75, 0.85), (-0.5, 2.75, 0.7)):
            crystal(m, "Gelo", light, (x, y, s * 3.6), (0, -1, 0), tall, 0.2, sides=5)

    # a gola de neve, na emenda do pescoço
    for row, (count, y0, y1, r0, r1, color) in enumerate(((13, 8.7, 6.0, 2.4, 3.2, light), (12, 9.4, 7.0, 2.35, 3.15, snow))):
        for k in range(count):
            q = 2 * math.pi * (k + 0.5 * row) / count
            u, w = math.cos(q), math.sin(q)
            if u > 0.35:  # na frente quem aparece é a tela
                continue
            feather(m, "Gola", color, [(-6.7 + r0 * 0.88 * u, y0, r0 * w), (-6.7 + r1 * 0.95 * u, (y0 + y1) / 2 + 0.2, r1 * w), (-6.7 + r1 * 1.02 * u, y1, r1 * 1.06 * w)], 0.82, 0.34, up=(u, 0.35, w), shape=((0.0, 0.5), (0.34, 1.0), (0.62, 0.72), (1.0, 0.0)))
    # o corpo sentado, as pintas de neve e a crista de cristais
    b = Clay(0.4)
    b.ball((-6.9, 4.9, 0), (1.9, 3.8, 2.4))
    b.ball((-6.8, 7.2, 0), (1.85, 2.0, 2.6))
    b.ball((-7.0, 2.2, 0), (2.3, 2.3, 2.8))
    b.ball((-7.15, 1.85, 2.4), (1.95, 2.0, 1.45), k=0.2, pair=True)
    b.bone((-8.0, 0.48, 2.6), (-6.2, 0.48, 3.7), 0.5, 0.6, k=0.14, pair=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.05)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    facets(m, b, 300, "Corpo", [(light, "", lambda n, q: n[:, 1] > 0.62), (deep, "", lambda n, q: n[:, 1] < -0.18), (ice, "", None)], cell=0.24)
    for y, z, r in ((5.35, 0.75, 0.62), (4.75, 1.85, 0.7), (3.7, 1.15, 0.6), (3.2, 2.5, 0.74), (1.75, 2.0, 0.6), (2.1, 3.45, 0.56)):  # as pintas: brilhos de gelo
        for s in SIDES:
            at = b.hit((-12, y, z * s), (1, 0, 0))
            q = seated(m, at, b.normal(at[None])[0])
            q.add("Pinta", snow, shape_star, lp.place(scale=(1, 1.3, 0.92)), r=r, inner=0.4, high=0.16, points=4)
    leaf = ((0.0, 0.5), (0.36, 1.0), (0.7, 0.78), (1.0, 0.0))
    feather(m, "Rabo", ice, [(-8.6, 2.2, 0), (-9.6, 3.0, 0), (-9.7, 5.3, 0)], 1.12, 0.4, up=(-1, 0.25, 0), shape=leaf)
    feather(m, "Rabo", snow, [(-8.8, 2.1, 0), (-9.95, 2.9, 0), (-10.0, 4.9, 0)], 0.82, 0.42, up=(-1, 0.25, 0), shape=leaf)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 13


def along(points, step, n=8):
    """Anda pela curva de `points` em passos iguais: [(ponto, direção, quanto já andou de 0 a 1), ...]."""
    pts = [lp.Vector(q) for q in curve(points, n=n)]
    marks = [0.0]
    for a, b in zip(pts, pts[1:]):
        marks.append(marks[-1] + (b - a).length)
    count, out, k = max(2, round(marks[-1] / step)), [], 0
    for i in range(count + 1):
        want = marks[-1] * i / count
        while k < len(pts) - 2 and marks[k + 1] < want:
            k += 1
        t = (want - marks[k]) / max(marks[k + 1] - marks[k], 1e-6)
        out.append((pts[k].lerp(pts[k + 1], t), (pts[k + 1] - pts[k]).normalized(), i / count))
    return out


def serpent(m, points, radii, step, plates, lava, segments=10, label="Braco", flare=0.2):
    """O corpo da cobra de fogo: o miolo aceso e, por cima, as placas de pedra em anel, uma entrando na outra, com a fresta de lava entre elas.
    `points`: da cabeça para a cauda. `plates`: as cores das placas, em ordem."""
    path = along(points, step)
    def thick(t):
        f = t * (len(radii) - 1)
        k = min(int(f), len(radii) - 2)
        return radii[k] + (radii[k + 1] - radii[k]) * (f - k)
    m.tube("Lava", lava, [tuple(p) for p, _, _ in path], [thick(t) * 0.98 for _, _, t in path], segments=8, cap_rings=1, **NEON)
    for k, ((p, _, t), (q, _, u)) in enumerate(zip(path, path[1:])):
        way = q - p
        s = Sub(m)
        s.at = aim(tuple((p + q) / 2), tuple(way)) @ lp.place(rot=(0, 0, -90))
        half = way.length / 2
        s.add(label, plates[k % len(plates)], shape_band, None, "", profile=[(thick(t) * 1.02, -half * 1.05), (thick(u) * (1.0 + flare), half * 0.84)], segments=segments)


def flame(m, label, p, q, bend, w, color, core=None, up=(1, 0, 0), sides=SIDES, **mat):
    """Uma língua de fogo: gorda embaixo, fina e torta em cima, com o miolo mais claro nos `sides`. `bend`: para onde a barriga da curva vai."""
    a, b = lp.Vector(p), lp.Vector(q)
    mid = (a + b) / 2 + lp.Vector(bend)
    fire = ((0.0, 0.62), (0.24, 1.0), (0.52, 0.74), (0.8, 0.32), (1.0, 0.0))
    feather(m, label, color, [tuple(a), tuple(mid), tuple(b)], w, w * 0.42, up=up, shape=fire)
    if core is not None:
        d, out = b - a, lp.Vector(up).normalized() * w * 0.24
        for t in sides:
            feather(m, label, core, [tuple(a + out * t), tuple(a + d * 0.34 + lp.Vector(bend) * 0.8 + out * t), tuple(a + d * 0.66 + lp.Vector(bend) * 0.6 + out * t * 0.5)], w * 0.54, w * 0.26, up=up, shape=(fire[0], fire[1], (0.6, 0.62), fire[4]), **mat)


def boitata():
    """O Boitatá, a cobra de fogo da lenda: o corpo de placas de pedra com lava nas frestas faz os dois corrimãos e mergulha nas poças da frente; atrás,
    os anéis enrolados; em cima do arco, os olhos enormes acesos e a crista de labaredas."""
    stone, ash, crimson, night = c(58, 44, 60), c(92, 70, 86), c(206, 44, 34), c(28, 20, 30)
    lava, fire, core, ivory = c(238, 80, 12), c(255, 134, 24), c(255, 222, 84), c(255, 244, 220)
    e = Guarda(13, movers={"Chama": ((-6.6, 10.8, 0), (0, 0, 1)), "Lingua": ((-2.4, 8.9, 0), (0, 0, 1))}, keep=("Chama",), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3300)
    m = e.m
    e.deck(stone, night, ash, stone, hub_mat={})
    e.arch(stone, steps=3)
    e.hollow(night)
    e.screen(night, crimson)
    e.motor(stone, lava, vent_mat=NEON)
    # as rachaduras acesas do arco
    for x in (FRONT + 0.02, BACK - 0.02):
        for s in SIDES:
            for line in ([(0.5, 3.1), (1.3, 3.55), (2.0, 3.2), (2.9, 3.7), (3.5, 3.35)], [(2.0, 3.2), (2.5, 2.9)], [(7.75, 1.2), (7.5, 1.9), (7.85, 2.5), (7.4, 3.2), (6.7, 3.4)]):
                m.sweep("Lava", lava, [(x, y, s * z) for y, z in line], 0.085, segments=3, **NEON)
    for s in SIDES:
        soft(m, "Saia", stone, (8.0, 0.9, 1.5), (-1.3, 0.45, s * 3.45), 0.4, plane="XZ", bevel=0.18, segments=1, steps=2)
        m.sweep("Lava", lava, [(x, 0.45 + 0.13 * (-1) ** k, s * 4.21) for k, x in enumerate((-4.6, -3.7, -3.1, -2.2, -1.3, -0.6, 0.4, 1.2, 1.9))], 0.08, segments=3, **NEON)
        # a poça de lava onde o corpo mergulha, com a beirada de pedra
        x, z = 4.05, s * 4.02
        disc(m, "Lava", lava, 1.24, (x, 0.17, z), "Y", segments=14, **NEON)
        m.lathe("Pedra", stone, [(1.46, 0.0), (1.4, 0.24), (1.24, 0.3), (1.14, 0.12)], pos=(x, 0, z), segments=14)
        for deg, r in ((20, 0.34), (75, 0.28), (150, 0.32), (215, 0.3), (300, 0.33)):  # as pedras da beirada
            q = math.radians(deg)
            m.blob("Pedra", ash, r, pos=(x + 1.16 * math.cos(q), 0.2, z + 1.12 * math.sin(q)), scale=(1.15, 0.8, 1.0), rot=(0, deg, 0), subdivisions=1)

    # os corrimãos: saem dos anéis de trás, passam pelo arco e descem até a poça
    for s in SIDES:
        serpent(m, [(-7.9, 4.3, 2.2 * s), (-6.8, 5.9, 3.2 * s), (-5.3, 6.6, 3.72 * s), (-3.2, 5.4, 3.62 * s), (-1.2, 3.95, 3.6 * s), (0.9, 2.6, 3.68 * s), (2.7, 1.45, 3.9 * s), (3.75, 0.6, 4.0 * s), (4.05, 0.05, 4.02 * s)],
                [0.95, 1.08, 1.1, 1.06, 1.0, 0.96, 0.92, 0.84, 0.76], 0.96, (stone, stone, crimson), lava)

    # o pescoço que desce da nuca, os dois anéis enrolados e a cauda com a labareda na ponta
    ring = []
    for k in range(14):
        q = 45 * k - 125
        r = 1.75 + 0.5 * min(max((k - 5) / 5, 0), 1)
        ring.append((-8.1 + r * math.cos(math.radians(q)), 3.45 - 2.3 * min(k / 8, 1), 1.14 * r * math.sin(math.radians(q))))
    serpent(m, [(-6.95, 9.3, 0), (-7.8, 8.45, 0), (-8.75, 7.35, 0.1), (-9.5, 6.0, 0.1), (-9.7, 4.6, -0.6)] + ring + [(-9.2, 0.85, 3.4), (-10.3, 1.5, 3.1), (-10.6, 2.7, 2.7)],
            [1.62, 1.5, 1.36, 1.24, 1.16] + [1.12] * 12 + [1.0, 0.82, 0.6, 0.42, 0.24], 1.04, (stone, stone, crimson), lava, segments=10)
    flame(m, "Chama2", (-10.6, 2.4, 2.75), (-10.1, 5.0, 2.5), (-0.4, 0, 0.1), 0.6, fire, core, up=(1, 0, 0), **NEON)
    for x, y, tall in ((-8.6, 8.4, 2.5), (-9.7, 7.2, 2.3), (-10.2, 5.8, 1.9)):  # as labaredas da nuca
        flame(m, "Chama2", (x + 0.2, y - 0.3, 0.1), (x - 0.7, y + tall, 0.1), (-0.5, 0, 0), 0.7, fire, core, up=(0, 0, 1), **NEON)

    # a cabeça larga de víbora
    top = head(m, y=7.7, k=1.2)
    h = Clay(0.42)
    h.ball((-5.5, 10.0, 0), (2.2, 1.7, 2.45))
    h.ball((-5.1, 9.2, 1.75), (1.8, 1.25, 1.25), pair=True)
    h.bone((-4.5, 9.7, 0), (-1.9, 9.15, 0), 1.5, 1.08, k=0.5, flat=(1, 0.78, 1.15))
    h.ball((-1.75, 9.5, 0.62), (0.62, 0.42, 0.5), k=0.22, pair=True)
    h.ball((-1.25, 9.55, 0.72), (0.26, 0.17, 0.2), k=0.06, cut=True, pair=True)
    h.bone((-4.8, 8.25, 0), (-2.2, 8.15, 0), 1.25, 0.9, k=0.2, flat=(1, 0.5, 1.2))
    h.bone((-2.7, 10.75, 0.8), (-4.9, 11.75, 2.5), 0.42, 0.5, k=0.25, pair=True)
    h.ball((-3.05, 10.15, 1.55), (0.7, 0.8, 0.9), k=0.25, cut=True, pair=True)
    h.bone((-6.2, 9.7, 0), (-6.9, 8.7, 0), 1.6, 1.35, k=0.5)
    grin = [(-3.5, 8.8, -1.8), (-2.8, 8.68, -1.5), (-1.7, 8.62, -0.95), (-1.1, 8.62, 0), (-1.7, 8.62, 0.95), (-2.8, 8.68, 1.5), (-3.5, 8.8, 1.8)]
    h.line(grin, [0.1, 0.2, 0.22, 0.22, 0.22, 0.2, 0.1], k=0.06, cut=True)
    h.slice((-5.3, 7.4, 0), (0, -1, 0), k=0.1)
    glow = Clay(0.1)
    glow.line(grin[1:-1], [0.2, 0.29, 0.29, 0.29, 0.2])
    # a tampa escura da cabeça: a linha passa por cima dos olhos e desce para a nuca
    cap = lambda q: 10.62 - 0.42 * np.clip(-q[..., 0] - 4.2, 0, 3) + 0.1 * np.sin(5 * q[..., 2]) - q[..., 1] + 0.5 * np.clip(q[..., 0] + 2.6, 0, 2)
    paint(top, h, 700, ("Cabeca", crimson, ""), [("Cabeca", lava, "Neon", glow.field), ("Cabeca", stone, "", cap), ("Cabeca", fire, "", egg((-3.0, 7.9, 0), (2.4, 0.78, 2.1)))], cell=0.17)
    eye(top, h, (1.0, 10.1, 1.6), (-1, 0, 0), 0.92, core, night, crimson, wide=1.05, tilt=15, look=0.5, slit=0.24, out=0.1)
    for s in SIDES:
        claw(top, ivory, (-1.75, 8.72, 0.78 * s), 1.05, 0.25, way=(0.12, -1, 0.04 * s), hook=-0.1, label="Dente", segments=7)
        claw(top, ivory, (-2.6, 8.72, 1.4 * s), 0.62, 0.18, way=(0.05, -1, 0.05 * s), hook=0.0, label="Dente", segments=6)
    rows = [((-3.0, 12, 0.0), 0.4), ((-3.9, 12.5, 0.75), 0.42), ((-4.2, 12.5, 0.0), 0.46), ((-5.2, 13, 0.55), 0.46), ((-5.4, 13, 1.5), 0.44), ((-6.4, 12.6, 0.0), 0.48), ((-6.4, 12.4, 1.1), 0.46)]
    spots(top, h, "Placa", ash, [(p, r, dict(way=(0, -1, 0))) for p, r in rows], sides=6, dome=1.5, out=0.09, wide=1.1)
    # a língua partida
    top.tube("Lingua", c(255, 70, 90), curve([(-2.2, 8.5, 0), (-1.25, 8.52, 0), (-0.78, 8.08, 0)], n=2), [0.18, 0.2, 0.2, 0.18, 0.15], segments=5, cap_rings=1)
    for s in SIDES:  # pendurada: de frente, quem corre vê as duas pontas
        top.tube("Lingua", c(255, 70, 90), curve([(-0.8, 8.14, 0.02 * s), (-0.64, 7.8, 0.16 * s), (-0.44, 7.5, 0.42 * s)], n=2), [0.15, 0.13, 0.11, 0.08, 0.02], segments=4, cap_rings=1)
    # a crista de labaredas, em leque
    for k, (deg, tall, w) in enumerate(((0, 5.0, 0.95), (24, 4.5, 0.85), (-24, 4.5, 0.85), (48, 3.7, 0.78), (-48, 3.7, 0.78), (72, 2.9, 0.66), (-72, 2.9, 0.66))):
        q = math.radians(deg)
        u, v = math.sin(q), math.cos(q)
        a = (-6.4, 10.5 + 0.9 * v, 1.7 * u)
        b = (-6.9 - 0.4 * v, 10.5 + (0.9 + tall) * v + 0.9 * abs(u), (1.7 + tall * 0.92) * u)
        flame(top, "Chama", a, b, (0, 0.1, (0.55 if k % 2 else -0.45) * (1 if u >= 0 else -1) * v), w, fire, core, up=(1, 0, 0), **NEON)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 14


def harpia():
    """A harpia celestial: mármore, ouro e céu. As asas gigantes abrem para cima, a auréola de raios fica atrás da cabeça, as pernas de ouro fazem os
    corrimãos com as garras na ponta e a esteira inteira pousa numa nuvem."""
    white, pearl, sky, blue, navy = c(255, 255, 255), c(206, 220, 246), c(120, 190, 255), c(66, 122, 230), c(30, 44, 96)
    gold, light, glow = c(255, 192, 44), c(255, 232, 150), c(110, 236, 255)
    root, quill = (-7.0, 7.6, 2.4), ((0.0, 0.5), (0.5, 0.96), (0.82, 0.9), (1.0, 0.0))
    e = Guarda(14, movers={"AsaE": (root, (1, 0, 0)), "AsaD": ((root[0], root[1], -root[2]), (1, 0, 0)), "Crista": ((-6.6, 12.8, 0), (0, 0, 1))}, keep=("Bico",), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3300)
    m = e.m
    e.deck(blue, navy, gold, white, rail_mat=METAL, hub_mat={})
    e.arch(white, steps=3)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.6, high=TOP_OUT - 0.46, r=1.24, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(navy)
    e.screen(navy, gold, **METAL)
    e.motor(blue, gold, vent_mat=METAL)
    for s in SIDES:
        soft(m, "Saia", white, (8.4, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)
        for y in (0.9, 6.0):  # as argolas de ouro das colunas
            soft(m, "Argola", gold, (1.66, 0.36, 1.66), ((BACK + FRONT) / 2, y, s * 3.4), 0.36, plane="XZ", bevel=0.08, segments=1, steps=2, **METAL)
        # a nuvem
        for x, y, z, r in ((-3.2, 0.42, 4.55, 0.9), (-1.7, 0.3, 4.75, 0.65), (-4.9, 0.6, 4.35, 1.1), (-6.7, 0.55, 4.0, 1.3), (-8.6, 0.5, 3.0, 1.35), (-10.0, 0.4, 1.2, 1.15)):
            m.dome("Nuvem", white if r > 1.2 or r < 0.7 else pearl, r * 1.05, r * 1.2, pos=(x, -0.04, s * z), scale=(1.12, 1, 1), segments=9, rings=4)
    # de longe, o miolo da nuvem: uma chapa branca de gomos, dentro das bolas de trás
    rim = [(-5.6, 3.2), (-4.4, 4.5), (-4.9, 4.95), (-5.8, 4.6), (-6.7, 4.9), (-7.9, 3.9), (-9.2, 3.5), (-9.6, 2.35), (-10.7, 1.4)]
    m.prism("Vulto", white, rim + [(-9.9, 0.0)] + [(x, -z) for x, z in rim[::-1]], 0.8, pos=(0, 0.4, 0), plane="XZ")

    # a cabeça
    top = head(m, y=7.75, k=1.18)
    h = Clay(0.42)
    h.ball((-5.4, 10.1, 0), (2.05, 1.95, 2.15))
    h.ball((-4.6, 9.4, 1.15), (1.3, 1.25, 1.05), pair=True)
    h.bone((-3.2, 10.56, 0.6), (-4.8, 11.5, 2.1), 0.42, 0.42, k=0.25, pair=True)
    h.ball((-3.35, 10.15, 1.3), (0.6, 0.66, 0.74), k=0.25, cut=True, pair=True)
    h.bone((-5.8, 9.8, 0), (-6.6, 7.0, 0), 1.85, 1.9, k=0.6, flat=(1, 1, 1.2))
    h.slice((-5.3, 7.3, 0), (0, -1, 0), k=0.1)
    mask = lambda q: 10.9 - q[..., 1] + 0.75 * np.clip(q[..., 0] + 5.6, 0, 3) - 0.2 * np.abs(q[..., 2])
    # a faixa azul que sai do olho e vai fechando para a nuca, de cada lado
    stripe = lambda q: np.maximum(np.abs(q[..., 1] - 10.05 + 0.16 * (q[..., 0] + 3.6)) - np.clip(0.62 + 0.16 * (q[..., 0] + 5.2), 0.05, 0.86), np.maximum(1.15 - np.abs(q[..., 2]), -6.9 - q[..., 0]))
    paint(top, h, 450, ("Cabeca", white, ""), [("Cabeca", blue, "", stripe), ("Cabeca", sky, "", mask)], cell=0.17)
    eye(top, h, (1.0, 10.2, 1.32), (-1, 0, 0), 0.66, glow, navy, white, wide=1.1, tilt=16, look=0.5, slit=0.58, out=0.08)
    # o bico de gancho
    k = Clay(0.2)
    k.line([(-3.9, 9.85, 0), (-2.75, 10.0, 0), (-1.75, 9.45, 0), (-1.55, 8.35, 0)], [1.0, 0.9, 0.6, 0.1], flat=(1, 1, 0.76))
    k.bone((-3.7, 9.05, 0), (-2.35, 8.75, 0), 0.62, 0.36, k=0.05, flat=(1, 0.7, 0.9))
    paint(top, k, 130, ("Bico", gold, "Metal"), cell=0.13)
    # a crista dupla
    for s in SIDES:
        for i, (dz, tall, out) in enumerate(((0.85, 2.5, 1.0), (1.2, 2.0, 1.75), (1.5, 1.2, 2.3))):
            feather(top, "Crista", white, [(-5.6 - 0.1 * i, 11.3, dz * s), (-6.1, 11.5 + tall * 0.55, (dz + out * 0.4) * s), (-6.8, 11.4 + tall, (dz + out) * s)], 0.42, 0.26, up=(1, 0.2, 0.1 * s), tip=blue, cut=0.6, shape=((0.0, 0.6), (0.42, 1.0), (0.72, 0.84), (1.0, 0.0)))
    # a auréola de raios, atrás da cabeça
    halo = Sub(m, (-7.5, 12.6, 0), (0, 0, 90))
    halo.torus("Aureola", gold, 3.05, 0.27, segments=24, tube_segments=5, **METAL)
    for i in range(12):
        q = 2 * math.pi * i / 12
        u, w = math.cos(q), math.sin(q)
        far = 4.6 if i % 2 == 0 else 4.0
        feather(halo, "Aureola", gold, [(3.15 * u, 0, 3.15 * w), (far * u, 0, far * w)], 0.4 if i % 2 == 0 else 0.28, 0.16, up=(0, 1, 0), shape=((0.0, 0.7), (0.35, 1.0), (1.0, 0.0)), **METAL)

    # as asas: três camadas de penas em leque, do braço para fora
    for s, label in ((1, "AsaE"), (-1, "AsaD")):
        def at(x, y, z):
            return (x, y, z * s)
        arm = [(-6.9, 7.2, 2.1), (-7.1, 9.3, 3.3), (-7.2, 11.3, 4.1), (-7.25, 13.0, 4.35)]
        pts, rad = curve([at(*q) for q in arm], [0.82, 0.74, 0.62, 0.42], n=1)
        m.tube(label, white, pts, rad, segments=8, cap_rings=1)
        primaries = [((-7.2, 12.9, 4.3), (-7.5, 17.6, 4.9)), ((-7.2, 12.8, 4.4), (-7.6, 16.8, 6.4)), ((-7.2, 12.2, 4.5), (-7.7, 15.4, 7.4)), ((-7.2, 11.4, 4.3), (-7.7, 13.7, 7.8)), ((-7.15, 10.5, 4.0), (-7.7, 12.0, 7.7)),
                     ((-7.1, 9.5, 3.6), (-7.6, 10.5, 7.2)), ((-7.0, 8.6, 3.1), (-7.5, 9.1, 6.4)), ((-7.0, 7.8, 2.6), (-7.4, 7.8, 5.4))]
        cover = [((-7.2, 12.8, 4.3), (-7.35, 15.5, 5.1)), ((-7.2, 12.2, 4.4), (-7.45, 14.1, 6.3)), ((-7.15, 11.0, 4.15), (-7.45, 12.4, 6.4)), ((-7.1, 9.7, 3.7), (-7.4, 10.6, 6.0)), ((-7.0, 8.4, 3.0), (-7.3, 8.7, 5.1))]
        for a, b in primaries:
            mid = [(u + v) / 2 for u, v in zip(a, b)]
            feather(m, label, white, [at(*a), at(mid[0] - 0.15, mid[1] + 0.2, mid[2] + 0.1), at(*b)], 0.88, 0.22, up=(1, 0, 0), tip=gold, cut=0.7, shape=quill)
        for side in SIDES:  # as de cima, dos dois lados da asa
            for a, b in cover:
                feather(m, label, sky, [at(a[0] + 0.3 * side, a[1], a[2]), at(b[0] + 0.24 * side, b[1], b[2])], 1.04, 0.2, up=(1, 0, 0), shape=((0.0, 0.6), (0.62, 1.0), (0.88, 0.66), (1.0, 0.0)))
        for y, z, r in ((9.4, 3.35, 0.72), (12.3, 4.3, 0.52)):
            m.torus(label, gold, r + 0.02, 0.13, pos=at(-7.1, y, z), rot=(28 * s if y < 11 else 8 * s, 0, 0), segments=8, tube_segments=3)

    # as pernas: a coxa de pena, a canela de ouro e as garras
    a = Clay(0.35)
    a.line([(-5.2, 6.4, 3.75), (-3.5, 5.4, 3.65), (-2.0, 4.3, 3.6)], [1.25, 1.3, 0.92])
    a.ball((-4.6, 6.1, 3.8), (1.75, 1.65, 1.25), rot=(0, 0, -32))
    a.line([(-2.2, 4.35, 3.6), (0.4, 2.6, 3.62), (2.1, 1.5, 3.7)], [0.68, 0.62, 0.68], k=0.12)
    a.ball((2.5, 1.02, 3.75), (1.12, 0.9, 1.0))
    toes = ((4.5, 0.52, 2.98), (4.9, 0.52, 3.85), (4.4, 0.52, 4.7))
    for x, y, z in toes:
        a.bone((2.6, 0.95, 3.75), (x - 0.4, y, z), 0.62, 0.46, k=0.12)
    a.bone((2.2, 0.75, 3.85), (0.9, 0.46, 4.45), 0.5, 0.38, k=0.12)
    a.slice((0, 0.03, 0), (0, -1, 0))
    # a calça de penas: branca, com uma volta azul e a barra recortada em cima da canela de ouro
    scallop = lambda q: 0.32 * np.sin(5 * np.arctan2(q[..., 1] - 4.2, q[..., 2] - 3.6))
    limbs(m, a, 262, gold, "Metal", regions=[(white, "", lambda q: q[..., 0] - 0.62 * q[..., 1] + 6.35 + scallop(q)), (sky, "", lambda q: q[..., 0] - 0.62 * q[..., 1] + 5.25 + scallop(q)),
                                             (white, "", lambda q: q[..., 0] - 0.62 * q[..., 1] + 4.3 + scallop(q))])
    for s in SIDES:
        for x, y, z in toes:
            claw(m, navy, (x - 0.24, y + 0.16, s * z), 1.15, 0.3, way=(1, -0.1, (z - 3.75) * 0.22 * s), hook=0.75)
        for i, (x, y) in enumerate(((-1.0, 3.52), (-0.1, 2.93), (0.8, 2.33))):
            band(m, "Argola", light, (x, y, s * 3.62), (1, -0.67, 0), 0.62, 0.5, thick=0.15, segments=9)

    # o corpo: o peito claro, o manto de penas azuis em fileiras e o leque do rabo
    b = Clay(0.5)
    b.ball((-6.9, 5.0, 0), (1.95, 3.8, 2.6))
    b.ball((-6.8, 7.3, 0), (1.9, 2.1, 2.75))
    b.ball((-7.0, 1.9, 0), (2.1, 1.95, 2.5))
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    paint(m, b, 280, ("Corpo", white, ""), cell=0.21)
    shade(m, b, 80, (white, ""), [(sky, "", lambda q: np.maximum(q[..., 1] - 7.9, q[..., 0] + 6.5))])
    for i, (y, zs, color) in enumerate(((3.0, (-1.8, -0.6, 0.6, 1.8), sky), (4.1, (-2.2, -1.1, 0.0, 1.1, 2.2), blue), (5.2, (-1.9, -0.65, 0.65, 1.9), sky), (6.3, (-2.2, -1.1, 0.0, 1.1, 2.2), blue), (7.4, (-1.7, -0.6, 0.6, 1.7), sky))):
        for z in zs:
            p = b.hit((-12, y, z), (1, 0, 0))
            if p is None:
                continue
            n = b.normal(p[None])[0]
            q = b.onto(np.array([(p[0], y - 1.5, z * 1.03)]), 4)[0]
            feather(m, "Manto", color, [tuple(p + n * 0.02 + (0, 0.35, 0)), tuple((p + q) / 2 + n * 0.3), tuple(q + n * 0.34)], 0.74, 0.16, up=tuple(n), shape=((0.0, 0.7), (0.5, 1.0), (0.84, 0.76), (1.0, 0.0)))
    for i, z in enumerate((-2.0, -1.05, 0.0, 1.05, 2.0)):
        far = 1.0 - 0.06 * abs(z)
        feather(m, "Rabo", blue if i % 2 else white, [(-8.3, 2.6, z * 0.4), (-9.6, 1.9, z * 0.9), (-8.7 - 2.6 * far, 1.35, z * 1.45)], 0.72, 0.2, up=(0.4, 1, 0), tip=gold, cut=0.76)
    feather(m, "Vulto", blue, [(-8.2, 2.45, 0), (-11.0, 1.2, 0)], 2.6, 0.12, up=(0.4, 1, 0), shape=((0.0, 0.3), (0.9, 1.0), (1.0, 0.0)))  # o leque, de longe
    # as penas da nuca, em cima do colar
    for y, zs, color in ((9.7, (-1.5, -0.5, 0.5, 1.5), sky), (11.0, (-1.0, 0.0, 1.0), white)):
        for z in zs:
            p = h.hit((-12, y * 0.848 + 0.83, z * 0.85), (1, 0, 0))
            p = np.array(top.at @ lp.Vector(p))
            n = lp.Vector((-1, 0.15, 0.3 * z)).normalized()
            feather(m, "Manto", color, [tuple(p + np.array((0.1, 0.4, 0))), tuple(p + np.array((-0.42, -0.5, 0.05 * z))), tuple(p + np.array((-0.7, -1.7, 0.12 * z)))], 0.72, 0.18, up=tuple(n), shape=((0.0, 0.7), (0.5, 1.0), (0.84, 0.76), (1.0, 0.0)))
    # o colar de ouro com a pedra do céu, na emenda do pescoço
    ring = Sub(m, (-6.6, 8.0, 0), (0, 0, -7))
    ring.torus("Colar", gold, 2.5, 0.36, segments=20, tube_segments=5, scale=(0.94, 1.0, 1.0), **METAL)
    for deg in (180, 140, 220):
        q = math.radians(deg)
        gem(ring, (2.78 * 0.94 * math.cos(q), 0.03, 2.78 * math.sin(q)), (math.cos(q), 0.1, math.sin(q)), 0.5 if deg == 180 else 0.36, glow, gold, **METAL)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 15


def shape_membrane(bm, root, a, b, bulge, thick, span=(0.12, 1.0), rows=3, cols=5, bite=0.2):
    """O couro da asa entre dois dedos: nasce em `root`, vai até as pontas `a` e `b`, com a barriga para fora e a beirada mordida em curva. `span`: de
    onde até onde (0 a 1) este pedaço vai: cada tom do couro é um."""
    o, a, b = lp.Vector(root), lp.Vector(a), lp.Vector(b)
    out = (a - o).cross(b - o).normalized()
    if out.x < 0:
        out = -out
    faces = []
    for side in SIDES:
        grid = []
        for i in range(rows):
            t = span[0] + (span[1] - span[0]) * i / (rows - 1)
            row = []
            for k in range(cols):
                u = k / (cols - 1)
                far = 1 - bite * math.sin(math.pi * u) * t
                p = o + (a - o) * (1 - u) * t * far + (b - o) * u * t * far
                row.append(bm.verts.new(p + out * (bulge * math.sin(math.pi * u) * t + side * thick / 2)))
            grid.append(row)
        faces.append(grid)
        for i in range(rows - 1):
            for k in range(cols - 1):
                corners = (grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k])
                bm.faces.new(corners if side < 0 else corners[::-1])
    for k in range(cols - 1):  # a beirada fecha as duas faces num corpo só (a limpeza tira a que fica escondida entre um tom e outro)
        bm.faces.new((faces[0][-1][k], faces[0][-1][k + 1], faces[1][-1][k + 1], faces[1][-1][k]))


def dragao():
    """O dragão da avenida, a última: o céu da noite com estrelas no couro, chifres e coroa de ouro, as asas abertas para cima, os braceletes de pedra e
    o rabo de espinhos virado para a praça. Na saia, a faixa amarela da avenida."""
    purple, deep, night, pink = c(112, 58, 214), c(58, 30, 130), c(22, 14, 52), c(236, 78, 214)
    gold, ivory, star, glow = c(255, 188, 38), c(255, 246, 224), c(190, 244, 255), c(255, 226, 92)
    root = (-7.0, 7.4, 2.3)
    e = Guarda(15, movers={"AsaE": (root, (1, 0, 0)), "AsaD": ((root[0], root[1], -root[2]), (1, 0, 0)), "Rabo": ((-9.0, 1.2, 0), (0, 1, 0))}, keep=("Chifre",), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3300)
    m = e.m
    e.deck(night, night, gold, deep, rail_mat=METAL, hub_mat={})
    e.arch(deep, steps=3)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.6, high=TOP_OUT - 0.46, r=1.24, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(night)
    e.screen(night, gold, **METAL)
    e.motor(deep, gold, vent_mat=METAL)
    for s in SIDES:
        soft(m, "Saia", deep, (8.4, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)
        for x in (-4.0, -2.6, -1.2, 0.2, 1.6):  # a faixa da avenida
            rbox(m, "Faixa", gold, (0.9, 0.24, 0.12), (x, 0.5, s * 4.3), bevel=0.04, **METAL)

    # a cabeça
    top = head(m, y=7.7, k=1.2)
    h = Clay(0.42)
    h.ball((-5.5, 10.1, 0), (2.1, 1.85, 2.2))
    h.ball((-5.0, 9.2, 1.5), (1.55, 1.2, 1.1), pair=True)
    h.bone((-4.6, 9.8, 0), (-1.9, 9.1, 0), 1.45, 1.02, k=0.5, flat=(1, 0.88, 1.08))
    h.ball((-1.75, 9.55, 0.64), (0.66, 0.5, 0.5), k=0.22, pair=True)
    h.ball((-1.2, 9.62, 0.76), (0.28, 0.2, 0.22), k=0.06, cut=True, pair=True)
    h.bone((-4.8, 8.2, 0), (-2.1, 8.05, 0), 1.2, 0.85, k=0.2, flat=(1, 0.56, 1.15))
    h.bone((-2.8, 10.6, 0.75), (-4.8, 11.5, 2.2), 0.46, 0.46, k=0.25, pair=True)
    h.ball((-3.1, 10.05, 1.42), (0.66, 0.74, 0.84), k=0.25, cut=True, pair=True)
    h.bone((-6.0, 9.7, 0), (-6.8, 7.2, 0), 1.75, 1.8, k=0.6, flat=(1, 1, 1.15))
    grin = [(-3.5, 8.82, -1.7), (-2.8, 8.66, -1.45), (-1.7, 8.58, -0.95), (-1.1, 8.6, 0), (-1.7, 8.58, 0.95), (-2.8, 8.66, 1.45), (-3.5, 8.82, 1.7)]
    h.line(grin, [0.1, 0.17, 0.19, 0.19, 0.19, 0.17, 0.1], k=0.06, cut=True)
    h.slice((-5.3, 7.4, 0), (0, -1, 0), k=0.1)
    mouth = Clay(0.1)
    mouth.line(grin, [0.16, 0.24, 0.26, 0.26, 0.26, 0.24, 0.16])
    paint(top, h, 640, ("Cabeca", purple, ""), [("Cabeca", night, "", mouth.field), ("Cabeca", pink, "", egg((-2.9, 7.8, 0), (2.3, 0.8, 2.0)))], cell=0.17)
    eye(top, h, (1.0, 10.02, 1.5), (-1, 0, 0), 0.8, glow, night, purple, wide=1.12, tilt=17, look=0.5, slit=0.22, out=0.09)
    for s in SIDES:
        claw(top, ivory, (-1.7, 8.72, 0.76 * s), 0.92, 0.23, way=(0.12, -1, 0.04 * s), hook=-0.1, label="Dente", segments=7)
        claw(top, ivory, (-2.45, 8.72, 1.3 * s), 0.55, 0.17, way=(0.05, -1, 0.05 * s), hook=0.0, label="Dente", segments=6)
        # os chifres de ouro, com os anéis
        horn = [(-5.8, 11.2, 1.25), (-6.7, 12.3, 2.2), (-7.0, 13.7, 2.95), (-6.6, 15.0, 3.2), (-5.7, 15.8, 3.1)]
        pts, rad = curve([(x, y, z * s) for x, y, z in horn], [0.74, 0.66, 0.52, 0.34, 0.05], n=2)
        top.tube("Chifre", gold, pts, rad, segments=7, cap_rings=0, **METAL)
        for i in (1, 2, 3, 5):
            d = [v - u for u, v in zip(pts[i - 1], pts[i + 1])]
            band(top, "Anel", ivory, pts[i], d, rad[i], 0.3, thick=0.1, segments=8)
        # as barbatanas da bochecha
        for i, (dy, reach, w) in enumerate(((0.9, 2.3, 0.6), (0.1, 2.5, 0.62), (-0.7, 2.0, 0.52))):
            a0 = (-5.7, 9.7 + dy * 0.6, 1.9 * s)
            feather(top, "Barbatana", pink, [a0, (-6.2, 9.8 + dy * 1.1, (1.9 + reach * 0.55) * s), (-6.9, 10.1 + dy * 1.7, (1.9 + reach) * s)], w, 0.2, up=(1, 0, 0.2 * s), tip=gold, cut=0.78, **METAL)
    # a coroa
    crown = Sub(top, (-5.15, 11.72, 0), (0, 0, -9))
    crown.lathe("Coroa", gold, [(1.12, 0.0), (1.22, 0.1), (1.16, 0.34), (1.22, 0.62)], segments=16, **METAL)
    crown.lathe("Coroa", night, [(1.1, 0.5), (0.0, 0.62)], segments=12)
    for i in range(8):
        q = 2 * math.pi * i / 8
        u, w = math.cos(q), math.sin(q)
        tall = 1.6 if i % 2 == 0 else 1.2
        feather(crown, "Coroa", gold, [(1.14 * u, 0.4, 1.14 * w), (1.36 * u, tall, 1.36 * w)], 0.56, 0.36, up=(u, 0, w), shape=((0.0, 1.0), (0.45, 0.78), (0.86, 0.34), (1.0, 0.0)), **METAL)
        if i % 2 == 0:
            crown.sphere("Coroa", pink, 0.27, pos=(1.33 * u, tall - 0.16, 1.33 * w), segments=7, rings=4)

    # os braços: os corrimãos, com os braceletes de ouro e pedra
    a = Clay(0.4)
    a.line([(-5.2, 6.5, 3.75), (-3.4, 5.4, 3.65), (-1.6, 3.95, 3.6), (0.4, 2.6, 3.62), (1.9, 1.75, 3.7)], [1.1, 1.05, 0.8, 0.86, 0.68])
    a.ball((-4.6, 6.4, 3.85), (1.8, 1.65, 1.2), rot=(0, 0, -32))
    a.ball((-0.5, 3.25, 3.66), (1.4, 0.95, 0.96), rot=(0, 0, -32))
    a.ball((2.55, 1.05, 3.8), (1.45, 1.04, 1.24))
    toes = [(3.5 + (0.18 if k in (1, 2) else 0), 3.82 + z) for k, z in enumerate((-0.98, -0.33, 0.33, 0.98))]
    for x, z in toes:
        a.ball((x, 0.62, z), (0.8, 0.64, 0.42), k=0.09)
    a.slice((0, 0.03, 0), (0, -1, 0))
    limbs(m, a, 268, purple, regions=[(deep, "", lambda q: 2.2 - q[..., 0] + 0.2 * np.sin(4 * q[..., 2])), (deep, "", lambda q: q[..., 1] + 0.7 * q[..., 0] - 1.55 - 0.3 * np.sin(1.9 * q[..., 0]))])
    for s in SIDES:
        for x, z in toes:
            claw(m, gold, (x + 0.62, 0.72, s * z), 1.05, 0.25, way=(1, -0.3, 0.04 * s), hook=0.5, **METAL)
        for p, way, r in (((-2.3, 4.6, s * 3.62), (1, -0.74, 0), 1.02), ((1.35, 2.1, s * 3.67), (1, -0.57, 0), 0.86)):
            band(m, "Faixa", night, p, way, r, 0.8, thick=0.1, segments=11, kind="flat")
            for t in (-0.38, 0.38):
                d = lp.Vector(way).normalized() * t
                band(m, "Friso", gold, (p[0] + d.x, p[1] + d.y, p[2]), way, r, 0.34, thick=0.22, segments=11, **METAL)
            up = lp.Vector((-way[1], way[0], 0)).normalized() * (r + 0.1)
            gem(m, (p[0] + up.x, p[1] + up.y, p[2]), up, 0.4, pink, gold, **METAL)
        for x, z, r in ((-3.7, 4.05, 0.38), (-3.1, 3.3, 0.28), (-1.3, 3.9, 0.3), (0.1, 3.3, 0.26)):  # as estrelas de cima
            p = a.hit((x, 12, z), (0, -1, 0))
            q = seated(m, p * (1, 1, s), a.normal(p[None])[0] * (1, 1, s))
            q.add("Estrela", star, shape_star, None, "Neon", r=r, inner=0.4, high=0.1)
        for x, y, w in ((-3.6, 6.75, 0.5), (-0.6, 4.2, 0.4)):  # os espinhos do braço
            feather(m, "Espinho", gold, [(x, y - 0.25, s * 3.7), (x - 0.7, y + 0.95, s * 3.85)], w, 0.2, up=(0, 0, 1), shape=((0.0, 1.0), (0.5, 0.62), (1.0, 0.0)), **METAL)

    # as asas de couro com os dedos de ouro
    for s, label in ((1, "AsaE"), (-1, "AsaD")):
        def at(x, y, z):
            return (x, y, z * s)
        shoulder, wrist = (-6.9, 7.0, 2.0), (-7.2, 12.6, 4.2)
        tips = [(-7.6, 17.3, 4.9), (-7.9, 15.6, 7.3), (-7.9, 12.3, 7.8), (-7.7, 9.0, 6.9)]
        pts, rad = curve([at(*shoulder), at(-7.2, 9.6, 3.5), at(*wrist)], [0.72, 0.56, 0.4], n=2)
        m.tube(label, purple, pts, rad, segments=7, cap_rings=1)
        for q in tips:
            mid = [(u + v) / 2 + d for u, v, d in zip(wrist, q, (0.12, 0.12, 0.0))]
            m.tube(label, gold, [at(*wrist), at(*mid), at(*q)], [0.28, 0.2, 0.04], segments=5, cap_rings=0, **METAL)
        low = (-7.2, 7.0, 4.4)
        for u, v in list(zip(tips, tips[1:])) + [(tips[-1], low)]:
            for color, span, rows in ((deep, (0.12, 0.52), 2), (pink, (0.52, 1.0), 3)):
                m.add(label, color, shape_membrane, None, "", root=at(*wrist), a=at(*u), b=at(*v), bulge=-0.35, thick=0.1, span=span, rows=rows)
        claw(m, gold, at(-7.1, 12.7, 4.2), 1.3, 0.3, way=(0.25, 1, -0.45 * s), hook=-0.3, label=label, segments=5, **METAL)

    # o corpo sentado, a barriga de estrelas e a fileira de espinhos
    b = Clay(0.5)
    b.ball((-6.9, 5.0, 0), (2.0, 3.8, 2.65))
    b.ball((-6.8, 7.4, 0), (1.9, 2.1, 2.75))
    b.ball((-7.0, 2.2, 0), (2.35, 2.4, 3.0))
    b.ball((-7.2, 1.9, 2.5), (2.05, 2.1, 1.55), k=0.2, pair=True)
    b.bone((-8.2, 0.5, 2.7), (-6.3, 0.5, 3.8), 0.52, 0.62, k=0.16, pair=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    nebula = lambda q: q[..., 1] - 3.5 - 0.55 * np.sin(1.7 * q[..., 2] + 0.6) - 0.25 * np.sin(4.1 * q[..., 2])
    paint(m, b, 350, ("Corpo", purple, ""), [("Corpo", deep, "", nebula)], cell=0.2)
    for y, z, r in ((6.9, 1.5, 0.16), (6.2, -1.9, 0.13), (5.5, 0.9, 0.12), (5.0, -1.1, 0.17), (4.5, 2.0, 0.14), (3.4, -2.2, 0.16), (3.1, 1.0, 0.12), (2.6, 2.7, 0.17), (2.0, -1.4, 0.12), (1.5, 1.9, 0.13), (1.2, -3.1, 0.15), (7.7, -0.9, 0.12)):
        p = b.hit((-12, y, z), (1, 0, 0))
        q = seated(m, p, b.normal(p[None])[0])
        q.add("Estrela", star, shape_star, None, "Neon", r=r * 2.1, inner=0.36, high=0.12)
    shade(m, b, 84, (purple, ""), [(deep, "", nebula)], inset=0.34)
    tail = [(-8.4, 1.5, -0.2), (-9.8, 1.0, 0.8), (-10.6, 1.4, 2.0), (-10.3, 2.4, 3.0), (-9.8, 3.8, 3.3), (-10.1, 5.0, 3.2)]
    pts, rad = curve(tail, [0.95, 0.88, 0.74, 0.58, 0.42, 0.26], n=3)
    m.tube("Rabo", purple, pts, rad, segments=7, cap_rings=1)
    for i in (2, 5, 8, 11):
        p = lp.Vector(pts[i])
        feather(m, "Rabo", gold, [tuple(p + lp.Vector((0, rad[i] * 0.6, 0))), tuple(p + lp.Vector((-0.5, rad[i] + 0.75, 0)))], 0.34, 0.16, up=(0, 0, 1) if i < 5 else (1, 0, 0), shape=((0.0, 1.0), (0.5, 0.62), (1.0, 0.0)), **METAL)
    end = lp.Vector(pts[-1])
    feather(m, "Rabo", gold, [tuple(end - lp.Vector((0, 0.3, 0))), tuple(end + lp.Vector((-0.1, 1.0, 0))), tuple(end + lp.Vector((0.0, 2.3, -0.1)))], 0.95, 0.34, up=(1, 0, 0), shape=((0.0, 0.3), (0.3, 1.0), (0.6, 0.62), (1.0, 0.0)), **METAL)
    # a fileira de espinhos: da testa até o rabo, um nascendo no pé do outro
    for y, tall in ((7.2, 1.75), (6.0, 1.7), (4.8, 1.55), (3.7, 1.35), (2.7, 1.1)):
        p = b.hit((-12, y, 0), (1, 0, 0))
        feather(m, "Espinho", gold, [(p[0] + 0.3, y - 0.75, 0), (p[0] - 0.9, y + tall * 0.75, 0)], 0.66, 0.42, up=(0, 0, 1), shape=((0.0, 0.6), (0.3, 1.0), (1.0, 0.0)), **METAL)
    for y, tall in ((9.35, 1.7), (10.7, 1.8), (12.0, 1.6)):
        p = np.array(top.at @ lp.Vector(h.hit((-12, 7.4 + (y - 7.7) / 1.2, 0), (1, 0, 0))))
        feather(m, "Espinho", gold, [(p[0] + 0.3, y - 0.75, 0), (p[0] - 0.95, y + tall * 0.75, 0)], 0.68, 0.42, up=(0, 0, 1), shape=((0.0, 0.6), (0.3, 1.0), (1.0, 0.0)), **METAL)
    for s in SIDES:  # as unhas dos pés de trás
        for x, z in ((-6.0, 4.1), (-6.55, 4.35), (-7.1, 4.3)):
            claw(m, gold, (x - 0.05, 0.42, s * (z - 0.1)), 0.75, 0.2, way=(0.25, -0.2, s), hook=0.4, **METAL)
    ring = Sub(m, (-6.6, 8.1, 0), (0, 0, -8))
    ring.torus("Colar", gold, 2.5, 0.34, segments=20, tube_segments=5, scale=(0.94, 1.0, 1.0), **METAL)
    for deg in (150, 210, 116, 244):
        q = math.radians(deg)
        gem(ring, (2.76 * 0.94 * math.cos(q), 0.03, 2.76 * math.sin(q)), (math.cos(q), 0.1, math.sin(q)), 0.42, pink, gold, **METAL)
    return e.done()


def shape_star(bm, r, inner, high, points=5):
    """A estrela assentada: o meio alto e as pontas na pele (o X é para fora)."""
    top = bm.verts.new((high, 0, 0))
    rim = [bm.verts.new((0.02, (r if k % 2 == 0 else r * inner) * math.cos(math.pi * k / points), (r if k % 2 == 0 else r * inner) * math.sin(math.pi * k / points))) for k in range(2 * points)]
    for k in range(2 * points):
        bm.faces.new((top, rim[k], rim[(k + 1) % (2 * points)]))


ALL = {11: onca, 12: cervo, 13: boitata, 14: harpia, 15: dragao}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
