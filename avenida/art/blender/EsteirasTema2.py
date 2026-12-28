"""
EsteirasTema2: as esteiras com tema dos níveis 6, 7, 9, 10 e 13 (ver o EsteirasTema.py): a viatura roubada, o navio pirata, o cofre-forte, o mecha e a lava.

Rodar: python3 avenida/art/blender/build_all.py EsteirasTema2"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import lowpoly as lp  # noqa: E402
from EsteirasTema import METAL, NEON, RAIL, SIDES, Sub, Tema, aim, band, curve, disc, flame, slope, soft  # noqa: E402
from EsteirasNovas import shape_nail  # noqa: E402
from clay import lay  # noqa: E402

c = lp.rgb


# ------------------------------------------------------------------------------------------------------------------------- as formas destas cinco


def sheet(m, label, color, rows, out, material="", close=False):
    """Uma pele aberta: a grade de pontos, com a frente virada para `out` (uma direção, ou uma conta que dá a direção em cada ponto). `close`: a última
    coluna emenda na primeira."""
    grid = np.array(rows, float)
    h, w = grid.shape[:2]
    points, faces = grid.reshape(-1, 3), []
    for i in range(h - 1):
        for k in range(w if close else w - 1):
            a, b = i * w + k, i * w + (k + 1) % w
            faces += [(a, b, b + w), (a, b + w, a + w)]
    faces = np.array(faces)
    q = points[faces]
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    big = np.linalg.norm(n, axis=1) > 1e-7
    faces, n, mid = faces[big], n[big], q[big].mean(1)
    way = np.array([out(p) for p in mid]) if callable(out) else np.broadcast_to(np.array(out, float), n.shape)
    if (n * way).sum() < 0:
        faces = faces[:, ::-1]
    lay(m, label, color, points, faces, material)


def shape_hull(bm, rings):
    """Uma tábua do casco: duas voltas (a de baixo e a de cima) com a mesma quantidade de pontos, fechada."""
    a, b = ([bm.verts.new(p) for p in ring] for ring in rings)
    n = len(a)
    for k in range(n):
        bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(a[::-1])
    bm.faces.new(b)


def painted(m, label, color, line, onto, side=1, out=0.05, middle=None, material=""):
    """Um pedaço de tinta em cima do pano ou da chapa: o contorno `line` (u, v), visto de quem olha, posto na superfície `onto`(u, v) -> ponto. `side`: 1 é a
    face do +X, -1 a do -X (o desenho espelha para ler igual)."""
    pts = np.array(line, float)
    mid = np.array(middle, float) if middle is not None else pts.mean(0)
    n = len(pts)
    rings = [[mid], mid + (pts - mid) * 0.5, pts]
    flat = [q for ring in rings for q in ring]
    points = [np.array(onto(-u * side, v), float) + (out * side, 0, 0) for u, v in flat]
    faces = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    for k in range(n):
        a, b = 1 + k, 1 + (k + 1) % n
        faces += [(a, a + n, b + n), (a, b + n, b)]
    points, faces = np.array(points), np.array(faces)
    q = points[faces]
    if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 0].sum() * side < 0:
        faces = faces[:, ::-1]
    lay(m, label, color, points, faces, material)


def round_line(w, h, r, at=(0, 0), steps=3, turn=0.0):
    """O contorno de um retângulo redondo de largura w e altura h."""
    a, b = w / 2, h / 2
    t = math.radians(turn)
    return [(at[0] + u * math.cos(t) - v * math.sin(t), at[1] + u * math.sin(t) + v * math.cos(t)) for u, v in lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], min(r, a * 0.98, b * 0.98), steps)]


# ------------------------------------------------------------------------------------------------------------------------------------------- 6


def beacon(m, label, bright, deep, p, r, high, sides=12):
    """A cúpula do giroflex: gomos escuros e dois feixes acesos, um de cada lado; quando ela gira, a luz passa. (cor acesa, cor funda)"""
    line = [(r, 0.0), (r, high * 0.42), (r * 0.9, high * 0.7), (r * 0.6, high * 0.92), (0.0, high)]
    s = Sub(m, p, label=label)
    for k in range(sides):
        lit = k % (sides // 2) < 2
        a, b = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        rows = [[(q * math.cos(t), y, -q * math.sin(t)) for t in (a, b)] for q, y in line]
        t = (a + b) / 2
        sheet(s, label, bright if lit else deep, rows, (math.cos(t), 0.4, -math.sin(t)), "Neon" if lit else "")


def sack(m, cloth, tie, p, r, turn=0.0, tilt=0.0):
    """O saco do saque: a barriga redonda, a boca amarrada e a orelha do pano."""
    s = Sub(m, p, (tilt, turn, 0))
    s.lathe("Saco", cloth, [(0.0, 0.0), (r * 0.7, 0.02), (r, r * 0.5), (r * 0.92, r * 1.0), (r * 0.5, r * 1.5), (r * 0.26, r * 1.66), (r * 0.5, r * 2.0), (r * 0.3, r * 2.1), (0.0, r * 1.95)], segments=9)
    s.add("Saco", tie, shape_tubes, lp.place((0, r * 1.66, 0)), "", line=[(r * 0.24, -0.12), (r * 0.38, 0.0), (r * 0.24, 0.12)], segments=8)


def crowbar(m, color, a, b, hook, r=0.16, label="PeDeCabra"):
    """O pé de cabra de `a` até `b`, com o gancho dobrado para `hook`."""
    a, b, hook = np.array(a, float), np.array(b, float), np.array(hook, float)
    d = (b - a) / np.linalg.norm(b - a)
    line = [a, b, b + d * 0.42 + hook * 0.22, b + d * 0.5 + hook * 0.62, b + d * 0.2 + hook * 0.95]
    m.tube(label, color, [tuple(q) for q in line], [r, r, r, r * 0.9, r * 0.45], segments=6, cap_rings=1)


def viatura():
    """A viatura que o ladrão levou: de frente, o porta-malas aberto virou o arco, com o giroflex gigante girando em cima e a estrela de ouro no meio; os
    corrimãos são cassetetes com a algema arrebentada na ponta. Da praça: a frente da viatura inteira, com o quebra-mato, os faróis, as rodas, o pé de
    cabra enfiado no para-brisa e os sacos do saque amarrados no teto."""
    white, ink, blue, red = c(240, 244, 252), c(34, 38, 56), c(26, 84, 214), c(222, 28, 40)
    chrome, gold, glass, cloth = c(206, 214, 228), c(255, 190, 44), c(74, 128, 176), c(214, 168, 108)
    hot, cold, cone = c(232, 40, 40), c(40, 96, 236), c(255, 112, 26)
    left, right = (-5.3, 11.5, 3.9), (-5.3, 11.5, -3.9)
    e = Tema(6, movers={"GiroE": (left, (0, 1, 0)), "GiroD": (right, (0, 1, 0))}, keep=("Carro", "Estrela", "Barra", "Quebramato"), far=4000)
    m = e.m
    e.deck(ink, c(28, 30, 42), chrome, ink, rail_mat=METAL, hub_mat={})
    e.motor(ink, chrome, vent_mat=METAL)
    e.hollow(ink)
    e.screen(ink, chrome, **METAL)

    # o arco: a traseira do carro, com o ombro dos para-lamas e a cabine em cima
    e.arch(white, [(4.25, 0, 0.36), (4.35, 5.7, 0.4), (5.25, 6.5, 0.6), (5.25, 7.9, 0.7), (4.35, 8.35, 0.4), (3.55, 10.7, 0.8), (0, 10.9)], depth=1.5, bevel=0.26, segments=2, steps=3)
    for s in SIDES:  # os pilares pretos, com a faixa azul
        m.prism("Porta", ink, lp.rounded_outline([(s * 2.8, 0.5), (s * 4.12, 0.5), (s * 4.2, 5.5), (s * 2.8, 5.5)][::s], 0.3, 2), 0.3, pos=(-4.62, 0, 0), plane="ZY", bevel=0.08)
        # a lanterna traseira e a de ré
        soft(m, "Lanterna", red, (0.4, 1.0, 1.5), (-4.56, 7.2, s * 4.2), 0.34, plane="ZY", bevel=0.12, segments=1, steps=2)
        soft(m, "Lanterna", white, (0.44, 0.42, 0.9), (-4.52, 7.2, s * 4.2), 0.2, plane="ZY", bevel=0.08, segments=1, steps=2)
    # o vidro de trás da cabine, com o reflexo, e a faixa azul da polícia
    m.prism("Vidro", glass, lp.rounded_outline([(-3.55, 8.55), (3.55, 8.55), (2.95, 10.35), (-2.95, 10.35)], 0.3, 2), 0.26, pos=(-4.62, 0, 0), plane="ZY", bevel=0.06)
    for z, w in ((1.5, 0.5), (0.7, 0.22)):
        m.prism("Brilho", white, [(z, 8.75), (z + w, 8.75), (z + w - 0.7, 10.15), (z - 0.7, 10.15)], 0.3, pos=(-4.6, 0, 0), plane="ZY")
    for k in range(12):
        m.box("Faixa", blue, (0.24, 0.36, 0.55), (-4.58, 8.03 - 0.36 * (k % 2), -3.02 + 0.55 * k))

    # a barra do giroflex: a base de cromo, a chapa preta, as duas cúpulas que giram e a estrela
    soft(m, "Barra", ink, (2.3, 0.7, 11.2), (-5.3, 11.15, 0), 0.34, plane="XY", bevel=0.2, segments=1, steps=2)
    for s in SIDES:
        m.box("Barra", ink, (1.3, 0.5, 0.7), (-5.3, 10.75, s * 2.4))
        m.lathe("Barra", chrome, [(1.72, 0.0), (1.72, 0.3), (1.5, 0.44), (1.3, 0.44)], pos=(-5.3, 11.42, s * 3.9), segments=14, **METAL)
        soft(m, "Ponta", chrome, (2.0, 0.9, 0.5), (-5.3, 11.15, s * 5.7), 0.4, plane="XY", bevel=0.14, segments=1, steps=2, **METAL)
    beacon(m, "GiroE", hot, c(150, 14, 26), (left[0], 11.8, left[2]), 1.42, 2.7)
    beacon(m, "GiroD", cold, c(14, 40, 140), (right[0], 11.8, right[2]), 1.42, 2.7)
    # a estrela de ouro, em pé no meio: grossa, com as bolas nas pontas e o escudo azul no centro, igual dos dois lados
    y = 13.7
    m.prism("Estrela", gold, [(u, y + v) for u, v in _star(2.35, 0.52)], 0.9, pos=(-5.3, 0, 0), plane="ZY", bevel=0.18, **METAL)
    for k in range(5):
        t = math.radians(90 + 72 * k)
        m.sphere("Estrela", gold, 0.4, pos=(-5.3, y + 2.42 * math.sin(t), 2.42 * math.cos(t)), segments=8, rings=5, **METAL)
    for d in SIDES:
        q = Sub(m, (-5.3 + 0.45 * d, y, 0), (0, 0, -90 * d))
        q.lathe("Escudo", gold, [(1.16, -0.05), (1.16, 0.14), (0.98, 0.2), (0.94, 0.1)], segments=14, **METAL)
        q.lathe("Escudo", blue, [(0.98, 0.0), (0.96, 0.12), (0.0, 0.12)], segments=14)
        m.prism("Escudo", white, [(u, y + v) for u, v in _star(0.74, 0.5)], 0.2, pos=(-5.3 + 0.6 * d, 0, 0), plane="ZY")
    m.box("Estrela", gold, (0.9, 0.9, 1.2), (-5.3, 11.75, 0), bevel=0.12, **METAL)

    # os corrimãos: os cassetetes pretos, com o punho e as argolas de cromo, e a algema arrebentada na ponta
    line = [(3.5, 2.55), (2.0, 3.0), (0.2, 3.55), (-2.0, 4.35), (-4.9, 5.55)]
    high, way = slope(line)
    for s in SIDES:
        m.tube("Braco", ink, curve([(x, y, s * RAIL) for x, y in line], n=2), 0.5, segments=10, cap_rings=2)
        for x in (3.1, 0.6, -2.9):
            band(m, "Argola", chrome, (x, high(x), s * RAIL), way(x), 0.5, 0.42, thick=0.16, segments=10, kind="step", **METAL)
        for x in (2.5, 2.0, 1.5, 1.05):
            band(m, "Punho", blue, (x, high(x), s * RAIL), way(x), 0.5, 0.36, thick=0.12, segments=10)
        # a perna que segura, na porta
        m.tube("Braco", ink, [(3.4, 0.6, s * RAIL), (3.4, 2.5, s * RAIL)], 0.42, segments=8, cap_rings=1)
        # a algema: o aro gordo de frente para quem corre, aberto, com a trava, e os elos da corrente arrebentada
        q = seat(m, (4.35, 1.42, s * 4.05), (1, 0.42, 0.12 * s))
        q.tube("Algema", chrome, [(0, 1.04 * math.sin(math.radians(a)), 1.04 * math.cos(math.radians(a))) for a in range(75, 376, 30)], 0.26, segments=6, cap_rings=1, **METAL)
        q.box("Algema", chrome, (0.66, 0.86, 0.72), (0, 0.98, -0.18 * s), (12 * s, 0, 0), bevel=0.12, **METAL)
        q.lathe("Algema", ink, [(0.15, 0.0), (0.15, 0.05), (0.0, 0.05)], pos=(0.32, 1.0, -0.18 * s), rot=(0, 0, -90), segments=8)
        for k, (x, y) in enumerate(((3.86, 2.66), (4.16, 2.62))):
            m.torus("Algema", chrome, 0.27, 0.1, pos=(x, y, s * (RAIL + 0.2 * k)), rot=(90 if k else 0, 0, 30), scale=(1.3, 1, 1), segments=8, tube_segments=4, **METAL)
        # a porta da viatura no lugar da saia: branca, com a faixa azul
        soft(m, "Saia", white, (7.6, 1.1, 1.1), (-0.9, 0.62, s * 3.55), 0.4, plane="XY", bevel=0.2, segments=1, steps=2)
        for k in range(12):
            m.box("Faixa", blue, (0.58, 0.28, 0.16), (-4.0 + 0.58 * k, 0.86 - 0.28 * (k % 2), s * 4.06))
        # os cones da rua
        for x, k, lean in ((1.5, 1.0, 0), (-0.7, 0.82, 0)):
            t = Sub(m, (x, 0, s * 4.72), (0, 20 * s, lean), scale=k)
            t.box("Cone", ink, (1.24, 0.16, 1.24), (0, 0.08, 0), bevel=0.05)
            t.lathe("Cone", cone, [(0.52, 0.16), (0.12, 2.0), (0.0, 2.06)], segments=8)
            t.add("Cone", white, shape_tubes, None, "", line=[(0.46, 0.62), (0.34, 1.12)], segments=8)
            t.add("Cone", white, shape_tubes, None, "", line=[(0.3, 1.32), (0.22, 1.62)], segments=8)

    # ---------------------------------------------------------------------------------------- da praça: a frente da viatura
    m.prism("Carro", white, lp.rounded_outline([(-5.2, 1.0), (-5.2, 6.6), (-7.8, 6.5), (-9.6, 5.75), (-10.1, 5.1), (-10.15, 1.5), (-9.8, 1.0)], [0.05, 0.05, 0.5, 0.6, 0.5, 0.3, 0.1], 2), 8.5, plane="XY", bevel=0.3)
    m.prism("Carro", ink, lp.rounded_outline([(-5.4, 6.2), (-5.4, 10.8), (-6.4, 10.8), (-7.0, 10.4), (-8.15, 6.2)], [0.05, 0.05, 0.4, 0.4, 0.1], 2), 7.6, plane="XY", bevel=0.3)
    m.prism("Carro", white, lp.rounded_outline([(-5.4, 10.55), (-5.4, 11.0), (-6.3, 11.0), (-7.15, 10.62), (-7.0, 10.3)], 0.08, 1), 7.3, plane="XY", bevel=0.12)
    # o para-brisa, com o reflexo, e o limpador
    n = np.array((-4.2, 1.15, 0)) / math.hypot(4.2, 1.15)
    q = seat(m, (-7.6, 8.25, 0), n)
    q.prism("Vidro", glass, lp.rounded_outline([(-3.35, -1.75), (3.35, -1.75), (2.95, 1.75), (-2.95, 1.75)], 0.3, 2), 0.24, plane="ZY", bevel=0.05)
    for z, w in ((-1.9, 0.6), (-1.0, 0.24)):
        q.prism("Brilho", white, [(z, -1.5), (z + w, -1.5), (z + w + 0.8, 1.5), (z + 0.8, 1.5)], 0.28, plane="ZY")
    for b, d, w in ((80, 1.5, 0.08), (30, 1.9, 0.1), (128, 1.0, 0.07), (182, 1.3, 0.09), (232, 1.5, 0.08), (285, 1.2, 0.09), (335, 0.95, 0.07)):  # o vidro trincado em volta do pé de cabra
        t = math.radians(b)
        u, v = math.cos(t), math.sin(t)
        bent = math.radians(b + 24)
        elbow = (1.35 + u * d * 0.5, -0.1 + v * d * 0.5)
        q.prism("Trinca", white, [(1.35 - v * w, -0.1 + u * w), (1.35 + v * w, -0.1 - u * w), (elbow[0] + v * w * 0.6, elbow[1] - u * w * 0.6), (elbow[0] + math.cos(bent) * d * 0.5, elbow[1] + math.sin(bent) * d * 0.5), (elbow[0] - v * w * 0.6, elbow[1] + u * w * 0.6)], 0.3, plane="ZY")
    crowbar(m, red, (-7.3, 7.9, -1.3), (-9.5, 9.7, -3.3), (0.25, -0.55, -0.8), r=0.22)
    # os para-lamas e as rodas
    for s in SIDES:
        soft(m, "Carro", ink, (4.5, 2.6, 1.0), (-7.9, 3.3, s * 4.35), 1.1, plane="XY", bevel=0.25, segments=1, steps=2)
        w = Sub(m, (-7.9, 1.7, s * 4.7), (90 * s, 0, 0))
        w.lathe("Roda", ink, [(1.05, -0.6), (1.6, -0.5), (1.68, 0.0), (1.6, 0.5), (1.1, 0.62), (0.95, 0.4), (0.0, 0.4)], segments=13)
        w.lathe("Roda", chrome, [(0.95, 0.42), (0.9, 0.58), (0.5, 0.5), (0.36, 0.66), (0.0, 0.7)], segments=10, **METAL)
        # os faróis, com o aro de cromo, e o pisca
        q = Sub(m, (-10.12, 4.15, s * 3.25), (0, 0, 0))
        soft(q, "Farol", chrome, (0.5, 1.4, 1.9), (0, 0, 0), 0.45, plane="ZY", bevel=0.12, segments=1, steps=2, **METAL)
        soft(q, "Farol", c(226, 206, 150), (0.56, 1.0, 1.45), (-0.06, 0, 0), 0.34, plane="ZY", bevel=0.1, segments=1, steps=2, **NEON)
        m.box("Faixa", blue, (3.6, 0.4, 0.2), (-7.4, 5.35, s * 4.24), bevel=0.05)
        m.box("Espelho", ink, (0.5, 0.7, 1.0), (-7.2, 7.0, s * 4.4), bevel=0.14)
    # a grade, o para-choque e o quebra-mato
    m.box("Grade", ink, (0.4, 1.3, 4.3), (-10.08, 4.15, 0), bevel=0.1)
    for k in range(3):
        m.box("Grade", chrome, (0.5, 0.16, 4.1), (-10.12, 3.72 + 0.43 * k, 0), **METAL)
    soft(m, "Parachoque", ink, (1.0, 1.3, 8.8), (-10.0, 2.0, 0), 0.4, plane="XY", bevel=0.25, segments=1, steps=2)
    soft(m, "Placa", white, (0.3, 0.8, 2.0), (-10.52, 2.0, 0), 0.14, plane="ZY", bevel=0.06, segments=1, steps=1)
    for s in SIDES:
        m.tube("Quebramato", chrome, [(-10.4, 1.5, s * 1.7), (-10.85, 2.2, s * 1.7), (-10.85, 4.6, s * 1.7), (-10.5, 5.1, s * 1.45)], 0.2, segments=6, cap_rings=1, **METAL)
    for y in (3.0, 4.6):
        m.tube("Quebramato", chrome, [(-10.75, y, -2.4), (-10.85, y, -1.7), (-10.85, y, 1.7), (-10.75, y, 2.4)], 0.18, segments=6, cap_rings=1, **METAL)
    # a estrela no capô
    q = seat(m, (-8.85, 6.12, 0), (-0.36, 1, 0), (1, 0, 0))
    q.prism("Estrela", gold, _star(1.0, 0.5), 0.16, plane="ZY", bevel=0.04, **METAL)
    # o saque amarrado no teto
    for z, r, turn in ((-1.9, 1.0, 20), (0.2, 1.2, 60), (2.2, 0.9, 110)):
        sack(m, cloth, red, (-6.75, 10.95, z), r, turn, 0)
    return e.done()


def _star(r, inner):
    """A estrela de cinco pontas, com uma ponta para cima."""
    return [((r if k % 2 == 0 else r * inner) * math.sin(math.pi * k / 5), (r if k % 2 == 0 else r * inner) * math.cos(math.pi * k / 5)) for k in range(10)][::-1]


# ------------------------------------------------------------------------------------------------------------------------------------------- 7


def cannon(m, iron, gold, p, way, k=1.0, short=False, label="Canhao"):
    """O canhão de ferro: a culatra redonda, os anéis de ouro e a boca larga com o furo. `p`: o fim da culatra; `way`: para onde ele atira. `short`: só
    o cano (o resto está dentro do casco)."""
    s = Sub(m)
    s.at = aim(p, way) @ lp.place(rot=(0, 0, -90), scale=k)
    back = [(0.52, 1.6)] if short else [(0.0, -0.32), (0.17, -0.24), (0.17, -0.08), (0.52, 0.04), (0.64, 0.4), (0.6, 1.1)]
    s.lathe(label, iron, back + [(0.45, 2.6), (0.62, 2.88), (0.62, 3.12), (0.36, 3.2), (0.32, 2.8), (0.0, 2.8)], segments=8)
    for y, r in ((2.4, 0.46),) if short else ((0.42, 0.62), (1.3, 0.56), (2.4, 0.46)):
        s.add(label, gold, shape_ring, None, "Metal", r=r, y=y, w=0.24, out=0.07, segments=8)


def shape_ring(bm, r, y, w, out, segments):
    """Um anel de quina quebrada em volta do eixo Y."""
    line = [(r - 0.04, y - w / 2), (r + out, y - w * 0.25), (r + out, y + w * 0.25), (r - 0.04, y + w / 2)]
    rings = [[bm.verts.new((q * math.cos(2 * math.pi * k / segments), h, -q * math.sin(2 * math.pi * k / segments))) for k in range(segments)] for q, h in line]
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))


def rope(m, color, p, way, r, turns=3, thick=0.14, w=0.29, segments=7):
    """As voltas de uma corda grossa em volta de um tubo."""
    line = []
    for k in range(turns):
        y = (k - turns / 2) * w
        line += [(r - 0.04, y), (r + thick, y + w / 2)]
    line.append((r - 0.04, turns / 2 * w))
    s = Sub(m)
    s.at = aim(p, way) @ lp.place(rot=(0, 0, -90))
    s.add("Corda", color, shape_tubes, None, "", line=line, segments=segments)


def shape_tubes(bm, line, segments):
    """O perfil [(raio, y), ...] girado no eixo Y, aberto nas pontas."""
    rings = [[bm.verts.new((q * math.cos(2 * math.pi * k / segments), h, -q * math.sin(2 * math.pi * k / segments))) for k in range(segments)] for q, h in line]
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))


def lantern(m, gold, glow, p, k=1.0):
    """A lanterna de popa: o pé torneado, o vidro aceso de seis lados, as varetas e o telhadinho com a bola."""
    s = Sub(m, p, scale=k)
    s.lathe("Lanterna", gold, [(0.24, 0.0), (0.15, 0.3), (0.5, 0.6), (0.64, 0.64), (0.62, 0.78), (0.0, 0.78)], segments=6, **METAL)
    s.lathe("Luz", glow, [(0.42, 0.74), (0.58, 1.2), (0.52, 1.76)], segments=6, **NEON)
    for i in range(6):
        a = 2 * math.pi * i / 6
        s.sweep("Lanterna", gold, [(q * math.cos(a), y, -q * math.sin(a)) for q, y in ((0.46, 0.74), (0.64, 1.2), (0.57, 1.76))], 0.07, segments=3, caps=False, **METAL)
    s.lathe("Lanterna", gold, [(0.0, 1.74), (0.74, 1.74), (0.7, 1.88), (0.4, 2.1), (0.13, 2.3), (0.22, 2.46), (0.0, 2.68)], segments=6, **METAL)


def thief_skull(put, bone, ink, red, bars=True):
    """A nossa caveira: o gorro vermelho, a máscara preta e, atrás do queixo, os dois pés de cabra cruzados. `put`(cor, contorno, altura, meio) pinta."""
    if bars:
        for q in SIDES:
            t = math.radians(20)
            u, v, o = np.array((math.cos(t) * q, math.sin(t))), np.array((-math.sin(t) * q, math.cos(t))), np.array((0, -0.95))
            put(bone, [o + u * i + v * j for i, j in ((-2.35, -0.19), (2.5, -0.19), (2.95, -0.36), (2.72, 0.0), (2.95, 0.36), (2.5, 0.19), (-2.35, 0.19))], 0.05, o)
            put(bone, [o + u * i + v * j for i, j in ((-2.3, -0.19), (-2.3, 0.19), (-2.6, 0.24), (-2.66, 0.62), (-2.98, 0.66), (-3.08, 0.16), (-2.8, -0.17))], 0.05, o + u * -2.68 + v * 0.1)
    head = [(-0.74, -1.72), (0.74, -1.72), (0.86, -1.02), (1.44, -0.6), (1.52, 0.35), (1.2, 1.0), (-1.2, 1.0), (-1.52, 0.35), (-1.44, -0.6), (-0.86, -1.02)]
    put(bone, lp.rounded_outline(head, 0.3, 2), 0.1, None)
    for u in (-0.38, 0.0, 0.38):
        put(ink, [(u - 0.06, -1.74), (u + 0.06, -1.74), (u + 0.06, -1.2), (u - 0.06, -1.2)], 0.13, None)
    put(ink, [(0.26, -0.96), (0, -0.46), (-0.26, -0.96)], 0.13, None)
    put(ink, lp.rounded_outline([(-1.56, -0.44), (-0.5, -0.52), (0, -0.26), (0.5, -0.52), (1.56, -0.44), (1.62, 0.42), (-1.62, 0.42)], 0.16, 1), 0.14, None)
    for q in SIDES:
        put(bone, [(q * 0.3, -0.2), (q * 0.75, -0.36), (q * 1.16, -0.24), (q * 1.2, 0.2), (q * 0.7, 0.14)], 0.17, None)
    put(red, lp.rounded_outline([(-1.4, 0.7), (1.4, 0.7), (1.34, 1.5), (0.72, 2.12), (-0.72, 2.12), (-1.34, 1.5)], 0.45, 2), 0.13, None)
    put(ink, [(-1.5, 0.92), (1.5, 0.92), (1.5, 1.08), (-1.5, 1.08)], 0.15, None)  # a dobra do gorro, com as riscas do ponto
    put(red, round_line(3.2, 0.6, 0.2, (0, 0.68), 1), 0.18, None)
    for u in (-0.95, -0.32, 0.32, 0.95):
        put(ink, [(u - 0.06, 0.44), (u + 0.06, 0.44), (u + 0.06, 0.92), (u - 0.06, 0.92)], 0.2, None)


def pirata():
    """A popa de um navio pirata: o castelo de tábuas com as lanternas nos cantos, a vela preta rasgada com a caveira de ladrão (gorro e máscara) e os
    dois pés de cabra cruzados, o timão girando em cima da tela e os canhões dos lados. Da praça: a popa inteira, com o brasão, as janelas acesas, a sacada,
    o leme e dois canhões."""
    wood, dark, light = c(158, 88, 44), c(92, 48, 32), c(214, 148, 78)
    gold, iron, bone, red = c(255, 190, 44), c(46, 43, 60), c(250, 242, 224), c(214, 34, 40)
    glow, sea = c(222, 132, 34), c(30, 120, 204)
    wheel, mast = (-3.85, 9.72, 0), (-5.75, 17.75, 0)
    e = Tema(7, movers={"Timao": (wheel, (1, 0, 0)), "Bandeira": (mast, (0, 1, 0))}, keep=("Casco", "Vela", "Mastro", "Caveira"))
    m = e.m
    e.deck(dark, iron, light, gold)
    e.motor(dark, gold, vent_mat=METAL)
    e.hollow(iron)
    e.screen(iron, gold, **METAL)

    # o arco: os dois pilares que abrem para fora e o painel de tábuas do castelo
    e.arch(dark, [(4.05, 0, 0.34), (4.1, 5.4, 0.4), (5.05, 8.2, 0.4), (5.45, 10.0, 0.3), (3.6, 10.55, 0.5), (0, 10.9)], depth=1.1, x=-5.5, bevel=0.2, segments=1, steps=2)

    def wide(y):
        """A metade da largura do castelo na altura y."""
        return float(np.interp(y, (0, 5.4, 8.2, 10.0), (4.05, 4.1, 5.05, 5.45)))
    for k in range(4):  # as tábuas da frente, em cima da tela
        y0, y1 = 7.42 + 0.78 * k, 7.42 + 0.78 * (k + 1) - 0.05
        a, b = wide(y0) - 0.22, wide(y1) - 0.22
        m.prism("Arco", wood if k % 2 else light, [(-a, y0), (a, y0), (b, y1), (-b, y1)], 0.34, pos=(-4.86, 0, 0), plane="ZY", bevel=0.08)
    for s in SIDES:  # os pilares, com as cintas de ouro
        m.tube("Arco", wood, [(-4.75, 0.5, s * 3.42), (-4.75, 5.4, s * 3.46), (-4.72, 7.6, s * 4.02), (-4.7, 9.9, s * 4.84)], [0.62, 0.56, 0.5, 0.5], segments=8, cap_rings=1)
        for y, z, r in ((3.0, 3.44, 0.59), (5.2, 3.46, 0.56), (7.5, 4.0, 0.5)):
            band(m, "Cinta", gold, (-4.75, y, s * z), (0, 1, s * (0.0 if y < 5 else 0.22)), r, 0.34, thick=0.12, segments=8, **METAL)

    # o corrimão do castelo, de ouro, com os caracóis nas pontas, e as lanternas
    top = [(-4.9, 10.95, 0), (-4.9, 10.5, 3.4), (-4.9, 10.15, 4.9), (-4.9, 10.3, 5.8), (-4.9, 10.95, 6.05), (-4.9, 11.35, 5.55), (-4.9, 11.0, 5.05), (-4.9, 10.72, 5.35)]
    for s in SIDES:
        line, rs = curve([(x, y, s * z) for x, y, z in top], [0.25, 0.27, 0.28, 0.27, 0.24, 0.2, 0.17, 0.15], n=2)
        m.tube("Coroa", gold, line[1:], rs[1:], segments=5, cap_rings=1, **METAL)
        lantern(m, gold, glow, (-6.2, 10.1, s * 4.75), 1.12)

    # o timão: a roda de madeira com o aro de ouro, os oito raios e os punhos
    w = Sub(m, wheel, (0, 0, -90), label="Timao")
    w.torus("Roda", light, 1.55, 0.22, scale=(1, 1.1, 1), segments=16, tube_segments=4)
    w.torus("Roda", gold, 1.2, 0.1, segments=14, tube_segments=3, **METAL)
    w.lathe("Roda", gold, [(0.0, 0.44), (0.24, 0.4), (0.5, 0.2), (0.56, -0.05), (0.0, -0.1)], segments=8, **METAL)
    for k in range(8):
        w.lathe("Raio", light, [(0.12, 0.45), (0.18, 0.85), (0.11, 1.5), (0.12, 1.8), (0.2, 2.1), (0.14, 2.36), (0.0, 2.44)], rot=(90, 45 * k, 0), segments=5)

    # o mastro, a verga e a vela preta, estufada para o lado de quem corre
    m.tube("Mastro", light, [(-5.75, 9.6, 0), (-5.75, 17.9, 0)], [0.36, 0.2], segments=7, cap_rings=1)
    m.lathe("Mastro", gold, [(0.24, 0.0), (0.36, 0.14), (0.24, 0.32), (0.0, 0.4)], pos=(-5.75, 18.0, 0), segments=7, **METAL)
    m.tube("Mastro", light, [(-5.35, 17.0, -5.9), (-5.35, 17.1, 0), (-5.35, 17.0, 5.9)], [0.14, 0.27, 0.14], segments=6, cap_rings=1)
    for s in SIDES:
        m.sphere("Mastro", gold, 0.28, pos=(-5.35, 17.0, s * 6.0), segments=7, rings=4, **METAL)
    y0, y1, cols = 11.75, 16.95, 14
    torn = [0.1, 0.8, 0.2, 1.1, 0.3, 0.0, 0.5, 0.15, 0.6, 0.05, 1.25, 0.3, 0.9, 0.1, 0.4]
    grid = []
    for i in range(6):
        t = i / 5
        row = []
        for k in range(cols + 1):
            u = 2 * k / cols - 1
            fold = 0.1 * math.cos(2 * math.pi * k / 4.0) * (0.3 + t)
            row.append((-5.12 + 1.3 * math.sin(math.pi * min(t * 0.72 + 0.08, 1)) * (1 - 0.86 * u * u) + fold, y1 + (y0 - y1) * t + torn[k] * t ** 4, (5.05 + 0.3 * t) * u))
        grid.append(row)
    m.add("Vela", iron, shape_cloth, None, "Fabric", front=grid, thick=0.12)
    for s in SIDES:  # as cordas dos cantos
        m.sweep("Corda", light, [(-4.9, 12.0, s * 5.25), (-4.9, 10.3, s * 5.0)], 0.08, segments=4, caps=False)
    for k in range(6):
        m.add("Corda", bone, shape_tubes, lp.place((-5.33, 17.05, -4.5 + 1.8 * k), (90, 0, 0)), "", line=[(0.2, -0.2), (0.38, 0.0), (0.2, 0.2)], segments=6)

    def onto(u, v):
        """O ponto do pano, onde a malha dele passa de verdade."""
        z, y = u * 1.14, 14.5 + v * 1.14
        for a, b in zip(grid, grid[1:]):
            for k in range(cols):
                for tri in ((a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k])):
                    (x0, ya, za), (x1, yb, zb), (x2, yc, zc) = tri
                    d = (yb - ya) * (zc - za) - (zb - za) * (yc - ya)
                    i, j = ((y - ya) * (zc - za) - (z - za) * (yc - ya)) / d, ((yb - ya) * (z - za) - (zb - za) * (y - ya)) / d
                    if i >= -1e-6 and j >= -1e-6 and i + j <= 1 + 1e-6:
                        return x0 + (x1 - x0) * i + (x2 - x0) * j + 0.19, y, z
        return -4.0, y, z
    thief_skull(lambda color, line, out, middle: painted(m, "Caveira", color, line, onto, 1, out, middle), bone, iron, red)

    # a flâmula vermelha na ponta do mastro
    pen = [[(-5.75 + 0.3 * math.sin(2.2 * z) * z / 3, 17.75 + h * (0.46 - 0.14 * z) - 0.08 * z, 0.1 + z) for z in (0, 0.75, 1.5, 2.3, 3.1)] for h in (1, -1)]
    m.add("Bandeira", red, shape_cloth, None, "Fabric", front=pen, thick=0.08)

    # os corrimãos de navio: a madeira gorda com a corda enrolada, os balaústres e o poste da ponta com a bola de ouro
    line = [(4.2, 2.35), (3.0, 2.72), (1.4, 3.2), (-0.6, 3.85), (-2.8, 4.7), (-4.8, 5.75)]
    high, way = slope(line)
    for s in SIDES:
        m.tube("Braco", light, curve([(x, y, s * RAIL) for x, y in line], n=1), 0.48, segments=8, cap_rings=1)
        for x in (3.0, 0.4, -2.2):
            rope(m, bone, (x, high(x), s * RAIL), way(x), 0.48)
        for x in (1.75, -0.95, -3.4):  # os balaústres
            t = high(x) - 0.3
            m.lathe("Balaustre", wood, [(0.24, 0.9), (0.14, 1.35), (0.3, 1.3 + (t - 1.3) * 0.42), (0.14, t - 0.35), (0.24, t)], pos=(x, 0, s * RAIL), segments=5)
        m.lathe("Braco", wood, [(0.76, 0.0), (0.76, 0.5), (0.54, 0.75), (0.5, 1.7), (0.74, 2.3), (0.74, 2.6), (0.45, 2.72), (0.0, 2.72)], pos=(4.2, 0, s * RAIL), segments=8)
        m.sphere("Bola", gold, 0.44, pos=(4.2, 2.98, s * RAIL), segments=8, rings=4, **METAL)
        rope(m, bone, (4.2, 1.26, s * RAIL), (0.001, 1, 0), 0.52, thick=0.16)
        # o costado: duas tábuas e o friso de ouro
        for k, (h, z) in enumerate(((0.32, 3.52), (0.82, 3.66))):
            m.prism("Saia", wood if k else dark, [(-4.7, h - 0.3), (3.9, h - 0.3), (3.9, h + 0.27), (-4.7, h + 0.27)], 0.9, pos=(0, 0, s * z), plane="XY", bevel=0.1)
        m.box("Friso", gold, (8.3, 0.12, 0.16), (-0.4, 1.14, s * 4.02), **METAL)
        # os canhões, em cima das carretas de madeira
        z, a = s * 4.56, math.radians(7)
        m.box("Carreta", dark, (2.0, 0.5, 0.84), (0.55, 0.66, z), (0, -7 * s, 0), bevel=0.08)
        for x in (-0.05, 1.15):
            m.cylinder("Carreta", light, 1.06, 0.38, pos=(x, 0.38, z), axis="Z", segments=8)
        cannon(m, iron, gold, (-0.6, 1.28, z - s * 0.1), (math.cos(a), 0.09, s * math.sin(a)), 1.0)

    # ------------------------------------------------------------------------------------------ da praça: a popa
    def hull(h, t, out=0.0):
        """O ponto da popa na altura h; t vai de -1 a 1, de um canto ao outro."""
        half = float(np.interp(h, (0, 1.2, 3.5, 6.0, 8.6, 10.2), (2.9, 3.6, 4.2, 4.45, 5.0, 5.3))) + out
        deep = float(np.interp(h, (0, 3.0, 6.0, 10.2), (1.5, 2.1, 2.7, 3.3))) + out
        a = t * math.pi / 2
        u, v = math.sin(a), math.cos(a)
        return (-5.7 - deep * abs(v) ** 0.42, h, half * math.copysign(abs(u) ** 0.62, u))
    ts = [-1, -0.84, -0.62, -0.36, 0, 0.36, 0.62, 0.84, 1]
    for k, (h0, h1) in enumerate(((0.2, 1.15), (1.15, 2.1), (2.1, 3.05), (3.05, 4.0), (4.0, 4.95), (4.95, 5.9), (5.9, 8.75), (8.75, 9.5), (9.5, 10.2))):
        m.add("Casco", dark if k == 6 else (wood, light)[k % 2] if k > 6 else (dark, wood)[k % 2], shape_hull, None, "", rings=[[hull(h0, t, 0.14) for t in ts], [hull(h1, t, 0.03) for t in ts]])
    for h, r in ((8.72, 0.18), (10.25, 0.26)):  # os frisos de ouro
        m.tube("Coroa", gold, [hull(h, t, 0.1) for t in ts], r, segments=4, cap_rings=1, **METAL)
    # as cinco janelas acesas
    for t in (-0.62, -0.3, 0.0, 0.3, 0.62):
        p, q = np.array(hull(6.3, t)), np.array(hull(8.5, t))
        side = np.array(hull(7.4, t + 0.02)) - np.array(hull(7.4, t - 0.02))
        up = (q - p) / np.linalg.norm(q - p)
        n = np.cross(up, side)
        w, a = seat(m, (p + q) / 2, n * (-1 if n[0] > 0 else 1), up), 0.54 if abs(t) < 0.5 else 0.46

        def arc(a, b):
            return lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], [0.05, 0.05, a * 0.94, a * 0.94], 2)
        w.prism("Janela", gold, arc(a + 0.18, 1.07), 0.3, plane="ZY", **METAL)
        w.prism("Luz", glow, arc(a, 0.9), 0.38, plane="ZY", **NEON)
        w.box("Janela", dark, (0.46, 1.7, 0.1), (0, 0, 0))
        w.box("Janela", dark, (0.46, 0.1, 2 * a), (0, 0.12, 0))
    # a sacada embaixo das janelas
    porch = [np.array(hull(5.95, t)) + (-0.6, 0, 0) for t in (-0.7, -0.5, -0.33, -0.16, 0.0, 0.16, 0.33, 0.5, 0.7)]
    m.tube("Sacada", gold, [tuple(p + (0, 0.66, 0)) for p in porch], 0.15, segments=4, cap_rings=1, **METAL)
    for p in porch:
        m.lathe("Sacada", light, [(0.12, 0.0), (0.16, 0.24), (0.09, 0.6)], pos=tuple(p), segments=5)
    m.add("Sacada", light, shape_hull, None, "", rings=[[tuple(np.array(hull(5.5, t)) + (-0.15, 0, 0)) for t in ts[1:-1]], [tuple(np.array(hull(5.98, t)) + (-0.8, 0, 0)) for t in ts[1:-1]]])
    # o leme com as dobradiças, e os dois canhões de popa com a tampa vermelha
    m.prism("Leme", dark, lp.rounded_outline([(-7.4, 0.3), (-7.6, 5.4), (-8.5, 5.4), (-8.7, 3.4), (-9.35, 1.6), (-9.3, 0.3)], 0.2, 1), 0.5, plane="XY", bevel=0.1)
    for y in (1.3, 4.3):
        m.box("Leme", gold, (1.4, 0.26, 0.68), (-8.05, y, 0), **METAL)
    for s in SIDES:
        z = s * 2.35
        m.prism("Portinhola", gold, round_line(1.7, 1.6, 0.2, steps=1), 0.4, pos=(-7.86, 3.4, z), plane="ZY", **METAL)
        m.box("Portinhola", iron, (0.44, 1.14, 1.24), (-7.9, 3.4, z))
        m.box("Portinhola", red, (1.1, 0.18, 1.6), (-8.55, 4.46, z), (0, 0, -24), bevel=0.05)
        cannon(m, iron, gold, (-6.5, 3.3, z), (-1, 0.02, 0), 0.8, short=True)
    # o brasão no meio do alto: a caveira no escudo preto de beirada de ouro
    q = seat(m, (-9.3, 9.85, 0), (-1, 0.05, 0))
    q.lathe("Brasao", gold, [(0.0, -0.4), (1.78, -0.4), (1.94, -0.1), (1.86, 0.1), (0.0, 0.1)], rot=(0, 0, -90), segments=14, **METAL)
    disc(q, "Brasao", iron, 1.62, (0.13, 0, 0), "X", segments=14)
    thief_skull(lambda color, line, out, middle: painted(m, "Pintura", color, line, lambda u, v: (-9.43 + 0.05 * v * 0.7, 9.72 + 0.7 * v, 0.7 * u), -1, out, middle), bone, iron, red, bars=False)

    # o mar em volta da popa, com a espuma
    line, waves = [], 7
    for k in range(waves * 3 + 1):
        a = math.radians(-84 + 168 * k / (waves * 3))
        r = (0.985, 1.035, 1.035)[k % 3]
        line.append((-5.2 - 5.05 * math.cos(a) * r, 5.1 * math.sin(a) * r))
    line = [(-4.7, -4.3)] + line + [(-4.7, 4.3)]
    m.prism("Mar", sea, line[::-1], 0.42, pos=(0, 0.21, 0), plane="XZ")
    m.tube("Espuma", bone, [(x, 0.4 + 0.16 * (k % 3 != 1), z) for k, (x, z) in enumerate(line)], [0.16 if k % 3 == 1 else 0.3 for k in range(len(line))], segments=5, cap_rings=1)
    for h, t in ((0.5, -0.8), (0.5, -0.4), (0.5, 0.4), (0.5, 0.8)):
        x, _, z = hull(h, t, 0.3)
        m.sphere("Espuma", bone, 0.56, pos=(x, 0.45, z), scale=(1, 0.7, 1.4), segments=6, rings=4)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 9


def ingot(m, color, x, y, z, size=(1.5, 0.52, 0.72), turn=0.0, label="Barra", mat="Metal"):
    """A barra de ouro: larga embaixo, estreita em cima, com a quina quebrada."""
    w, h, d = size
    q = Sub(m, (x, y, z), (0, turn, 0))
    q.add(label, color, shape_ingot, None, mat, w=w / 2, h=h, d=d / 2)


def shape_ingot(bm, w, h, d):
    """O bloco de lado inclinado, com um chanfro na beirada de cima."""
    rows = [[(-w, 0, -d), (w, 0, -d), (w, 0, d), (-w, 0, d)]] + [[(-a, y, -b), (a, y, -b), (a, y, b), (-a, y, b)] for a, b, y in ((w - 0.13, d - 0.13, h - 0.08), (w - 0.21, d - 0.21, h))]
    rings = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[-1])


def cash(m, paper, strap, p, turn=0.0, n=1, size=(1.5, 0.34, 0.84)):
    """O maço de notas verdes com a cinta branca. `n`: quantos, um em cima do outro."""
    for k in range(n):
        q = Sub(m, (p[0], p[1] + size[1] * k, p[2]), (0, turn + 9 * (k % 2), 0))
        q.box("Nota", paper, size, (0, size[1] / 2, 0))
        q.box("Nota", strap, (0.42, size[1] + 0.05, size[2] + 0.05), (0, size[1] / 2, 0))


def stud(m, color, r, pos, axis):
    """O rebite: a cabeça baixinha de cinco lados, sem o fundo."""
    m.add("Rebite", color, shape_nail, lp.place(pos, {"X": (0, 0, -90), "-X": (0, 0, 90)}[axis]), "Metal", r=r, out=0.15)


def coins(m, gold, p, r=0.44, n=3, mat="Metal"):
    """A pilha de moedas."""
    line = []
    for k in range(n):
        line += [(r, 0.21 * k), (r * 0.88, 0.21 * k + 0.17)]
    m.lathe("Moeda", gold, line + [(0.0, 0.21 * n - 0.04)], pos=p, segments=8, material=mat)


def hoop(m, label, color, line, segments, **mat):
    """Um aro: o perfil [(raio, altura), ...] girado no eixo Y, sem tampa (as beiradas ficam enterradas)."""
    m.add(label, color, shape_tubes, None, mat.get("material", ""), line=line, segments=segments)


def cofre():
    """A porta redonda de um cofre-forte gigante no lugar do arco: o aro de aço com os pinos em volta, o anel de ouro, o segredo e o volante de cinco braços
    girando. Os corrimãos descem por cima de uma escada de barras de ouro e de maços de notas, e na ponta de cada um tem outro segredo. Da praça: a boca do
    cofre aberta, com o ouro, as notas e o diamante nas prateleiras, e o que não coube no chão, em sacos e pilhas."""
    steel, dark, light = c(148, 154, 170), c(50, 54, 72), c(218, 224, 236)
    gold, coin, amber, cash_, paper, red, ice = c(255, 184, 36), c(255, 214, 76), c(232, 158, 34), c(66, 170, 88), c(238, 246, 232), c(206, 34, 46), c(96, 214, 255)
    y, big = 10.35, 6.1  # o meio e o raio da porta
    hub, dial = (-4.3, y, 0), (-4.75, y, 0)
    e = Tema(9, movers={"Volante": (hub, (1, 0, 0)), "Segredo": (dial, (1, 0, 0))}, keep=("Porta", "Pino", "Boca", "Casa", "Joia"))
    m = e.m
    e.deck(dark, c(36, 38, 50), light, gold, rail_mat=METAL)
    e.motor(dark, gold, vent_mat=METAL)
    e.hollow(dark)
    e.screen(dark, gold, **METAL)

    # a casa da porta: o bloco de aço com as chapas rebitadas
    e.arch(steel, [(4.55, 0, 0.5), (4.55, 6.7, 1.0), (3.4, 8.15, 0.5)], depth=1.5, bevel=0.2, segments=1, steps=3)
    for s in SIDES:
        soft(m, "Chapa", dark, (0.3, 5.4, 1.4), (-4.55, 3.4, s * 3.55), 0.3, plane="ZY", bevel=0.1, segments=1, steps=2)
        for h in (5.6,):
            stud(m, light, 0.24, (-4.42, h, s * 3.98), "X")

    # a porta: o aro grosso, o anel de ouro, o prato fundo com o friso escuro, e os pinos de aço em volta
    d = Sub(m, (-5.95, y, 0), (0, 0, -90))
    d.lathe("Porta", steel, [(big, -0.6), (big, 0.3), (big - 0.3, 0.66), (big - 1.1, 0.66), (big - 1.25, 0.3), (0.0, 0.3)], segments=24)
    hoop(d, "Porta", gold, [(big - 0.36, 0.6), (big - 0.5, 0.92), (big - 0.92, 0.92), (big - 1.06, 0.6)], 24, **METAL)
    hoop(d, "Porta", dark, [(big - 1.5, 0.28), (big - 1.6, 0.46), (big - 2.5, 0.46), (big - 2.6, 0.28)], 24)
    for k in range(12):  # os pinos: só os que aparecem por cima do bloco
        a = math.radians(30 * k + 15)
        u, v = math.cos(a), math.sin(a)
        if y + v * big > 8:
            q = Sub(m)
            q.at = aim((-6.0, y + v * (big - 0.3), u * (big - 0.3)), (0, v, u), (1, 0, 0)) @ lp.place(rot=(0, 0, -90))
            q.lathe("Pino", light, [(0.46, 0.0), (0.46, 1.0), (0.3, 1.2), (0.0, 1.2)], segments=7, **METAL)
            hoop(q, "Argola", gold, [(0.42, 0.16), (0.64, 0.46), (0.42, 0.76)], 8, **METAL)
    for k in range(12):  # os parafusos no friso escuro
        a = math.radians(30 * k)
        if y + (big - 2.05) * math.cos(a) > 7.6:
            stud(m, light, 0.27, (-5.5, y + (big - 2.05) * math.cos(a), (big - 2.05) * math.sin(a)), "X")

    # o segredo: o disco preto com os tracinhos, e o volante de cinco braços na frente
    t = Sub(m, dial, (0, 0, -90), label="Segredo")
    t.lathe("Segredo", dark, [(2.3, -0.9), (2.3, -0.16), (2.16, 0.0), (0.0, 0.0)], segments=20)
    hoop(t, "Segredo", light, [(1.6, -0.02), (1.48, 0.09), (1.36, -0.02)], 20)
    for k in range(8):
        long = 0.44 if k % 2 == 0 else 0.28
        a = math.radians(45 * k)
        t.box("Segredo", light, (long, 0.05, 0.14), ((2.1 - long / 2) * math.cos(a), 0.02, (2.1 - long / 2) * math.sin(a)), (0, -45 * k, 0))
    w = Sub(m, hub, (0, 0, -90), label="Volante")
    w.lathe("Volante", gold, [(0.84, -0.44), (0.84, 0.0), (0.66, 0.26), (0.38, 0.34), (0.34, 0.54), (0.0, 0.62)], segments=12, **METAL)
    for k in range(5):  # cinco: com três, duas bolas em cima viram olhos
        q = Sub(w, rot=(0, 72 * k, 0))
        q.lathe("Volante", gold, [(0.24, 0.6), (0.17, 2.1)], rot=(0, 0, 90), segments=5, **METAL)
        q.sphere("Volante", red, 0.4, pos=(-2.3, 0, 0), segments=7, rings=4)

    # os corrimãos: o tubo de aço com as argolas, por cima da escada de barras de ouro e de maços
    line = [(4.3, 2.0), (3.0, 2.55), (1.2, 3.15), (-0.8, 3.85), (-2.8, 4.7), (-4.8, 5.7)]
    high, way = slope(line)
    for s in SIDES:
        m.tube("Braco", light, curve([(x, h, s * RAIL) for x, h in line], n=2), 0.42, segments=8, cap_rings=1, **METAL)
        for x in (3.0, 0.2, -2.6):
            band(m, "Argola", gold, (x, high(x), s * RAIL), way(x), 0.42, 0.54, thick=0.16, segments=8, kind="step", **METAL)
        for k, (x, tall) in enumerate(((3.1, 2), (1.4, 3), (-0.3, 4), (-2.0, 5), (-3.7, 6))):
            for i in range(tall):
                h = 0.56 * i
                if (i + k) % 3 == 2:
                    cash(m, cash_, paper, (x, h, s * (RAIL + 0.3)), 0, size=(1.5, 0.56, 1.5))
                elif i % 2 == 0:
                    ingot(m, gold, x, h, s * (RAIL - 0.12), (1.62, 0.56, 0.8))
                    ingot(m, gold, x, h, s * (RAIL + 0.72), (1.62, 0.56, 0.8))
                else:
                    ingot(m, gold, x - 0.42, h, s * (RAIL + 0.3), (0.8, 0.56, 1.6))
                    ingot(m, gold, x + 0.42, h, s * (RAIL + 0.3), (0.8, 0.56, 1.6))
        # a ponta: o botão do segredo, com o risco vermelho, e as moedas no pé
        q = seat(m, (4.35, 1.95, s * RAIL), (1, 0.5, 0))
        q.lathe("Ponta", dark, [(0.0, -0.4), (0.86, -0.4), (0.94, -0.16), (0.86, 0.12), (0.0, 0.16)], rot=(0, 0, -90), segments=14)
        q.lathe("Ponta", light, [(0.54, 0.1), (0.48, 0.6), (0.36, 0.68), (0.0, 0.68)], rot=(0, 0, -90), segments=9, **METAL)
        q.box("Ponta", red, (0.1, 0.44, 0.14), (0.66, 0.18, 0))
        for k in range(6):
            q.box("Ponta", light, (0.06, 0.24, 0.11), (0.14, 0.72 * math.cos(math.radians(60 * k)), 0.72 * math.sin(math.radians(60 * k))), (60 * k, 0, 0))
        m.tube("Braco", steel, [(4.1, 0.3, s * RAIL), (4.1, 1.9, s * RAIL)], 0.36, segments=7, cap_rings=1, **METAL)
        for x, z, n in ((4.75, 4.3, 4), (3.95, 4.72, 2)):
            coins(m, gold, (x, 0.0, s * z), n=n)

    # ---------------------------------------------------------------------------------------- da praça: o cofre aberto
    m.prism("Casa", steel, lp.rounded_outline([(-4.9, 0.0), (4.9, 0.0), (4.9, 4.4), (4.0, 5.7), (-4.0, 5.7), (-4.9, 4.4)], [0.4, 0.4, 1.0, 0.4, 0.4, 1.0], 2), 2.0, pos=(-7.0, 0, 0), plane="ZY", bevel=0.3)
    o = Sub(m, (-6.4, y, 0), (0, 0, 90))
    hoop(o, "Boca", steel, [(big, -0.2), (big, 1.7), (big - 0.35, 2.1), (big - 1.15, 2.1), (big - 1.4, 1.75), (big - 1.4, 0.0)], 24)
    hoop(o, "Boca", gold, [(big - 0.42, 2.04), (big - 0.54, 2.34), (big - 0.94, 2.34), (big - 1.06, 2.04)], 24, **METAL)
    o.lathe("Boca", c(150, 26, 44), [(big - 1.3, 0.3), (0.0, 0.34)], segments=18)  # o veludo
    for k in range(12):
        a = math.radians(30 * k + 15)
        stud(m, light, 0.22, (-8.72, y + (big - 0.74) * math.cos(a), (big - 0.74) * math.sin(a)), "-X")
    soft(m, "Chapa", dark, (0.3, 3.0, 7.4), (-8.02, 2.6, 0), 0.4, plane="ZY", bevel=0.1, segments=1, steps=2)
    for z in (-3.3, 3.3):
        stud(m, light, 0.26, (-8.16, 3.7, z), "-X")
    # as prateleiras: embaixo as barras de ouro, em cima os maços e o diamante
    for h, half in ((7.95, 3.75), (10.75, 4.3)):
        m.box("Prateleira", light, (1.5, 0.24, 2 * half), (-7.3, h, 0), **METAL)
    for h0, rows in ((6.0, ((-2.0, -0.4, 1.2, 2.6), (-2.6, -1.1, 0.5, 2.0), (-1.7, -0.1, 1.5))), (8.07, ((-2.8, -1.2, 0.4, 2.0), (-2.4, -0.8, 1.6), (-1.6, 0.1)))):
        for i, zs in enumerate(rows):
            for k, z in enumerate(zs):
                ingot(m, coin if (i + k) % 2 else amber, -7.5, h0 + 0.58 * i, z, (1.2, 0.58, 1.44), label="Vulto" if i == 1 else "Barra", mat="")
    cash(m, cash_, paper, (-7.5, 8.07, 3.1), 90, n=3, size=(1.1, 0.42, 1.1))
    for z, n in ((-3.1, 3), (-1.75, 2), (2.0, 4), (3.2, 2)):
        cash(m, cash_, paper, (-7.5, 10.87, z), 90, n=n, size=(1.1, 0.42, 1.1))
    m.lathe("Joia", ice, [(0.0, 0.0), (1.02, 1.1), (0.94, 1.32), (0.56, 1.72), (0.0, 1.72)], pos=(-7.6, 10.95, 0.1), segments=8)
    # o que não coube: a pirâmide de barras no chão, os dois sacos cheios e as pilhas de moedas
    m.box("Vulto", amber, (1.2, 1.0, 3.6), (-9.0, 0.5, 0))  # o miolo da pirâmide: de longe fica ele
    for i, zs in enumerate(((-1.65, 0.0, 1.65), (-0.82, 0.82), (0.0,))):  # três, dois, um
        for k, z in enumerate(zs):
            ingot(m, coin if (i + k) % 2 else amber, -9.0, 0.62 * i, z, (1.5, 0.62, 1.56), mat="")
    for s in SIDES:
        sack(m, c(206, 160, 100), red, (-8.9, 0, s * 3.55), 1.12, 30 * s)
        m.lathe("Moeda", coin, [(0.5, 0.0), (0.42, 0.26), (0.0, 0.42)], pos=(-8.9, 2.3, s * 3.55), segments=7)
        for x, z, n in ((-10.05, 1.75, 4), (-10.2, 2.65, 2)):
            coins(m, coin, (x, 0, s * z), n=n, mat="")
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 10


def shape_armor(bm, length, w0, h0, w1, h1, cut, edge):
    """Um bloco de armadura comprido no eixo X: o corte é um retângulo de cantos quebrados, de (w0, h0) no começo a (w1, h1) no fim, com a quina das duas
    pontas também quebrada. w é a largura (Z), h a altura (Y)."""
    rings = []
    for x, k, w, h in ((0.0, edge, w0, h0), (edge, 0.0, w0, h0), (length - edge, 0.0, w1, h1), (length, edge, w1, h1)):
        a, b, q = w / 2 - k, h / 2 - k, min(cut, w * 0.3, h * 0.3)
        rings.append([bm.verts.new((x, v, u)) for u, v in ((-a + q, -b), (a - q, -b), (a, -b + q), (a, b - q), (a - q, b), (-a + q, b), (-a, b - q), (-a, -b + q))])
    for a, b in zip(rings, rings[1:]):
        for k in range(8):
            bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def armor(m, label, color, a, b, start, end=None, cut=0.22, edge=0.12, up=(0, 1, 0), **mat):
    """O bloco de armadura de `a` até `b`. `start` e `end`: (largura, altura) nas duas pontas."""
    a, b = np.array(a, float), np.array(b, float)
    end = end or start
    q = seat(m, a, b - a, up)
    q.add(label, color, shape_armor, None, mat.get("material", ""), length=float(np.linalg.norm(b - a)), w0=start[0], h0=start[1], w1=end[0], h1=end[1], cut=cut, edge=edge)


def turbine(m, label, hub, blade, tip, r, blades=9, twist=26):
    """As pás de uma turbina, olhando para +Y: o miolo em bico e as pás tortas."""
    m.lathe(label, hub, [(r * 0.3, -0.6), (r * 0.3, 0.12), (r * 0.2, 0.36), (0.0, 0.5)], segments=9)
    for k in range(blades):
        q = Sub(m, rot=(0, 360 / blades * k, 0))
        q.box(label, tip if k % 3 == 0 else blade, (r * 0.7, 0.1, r * 0.42), (r * 0.62, 0.02, 0), (twist, 0, 0))


def mecha():
    """A armadura de um robô gigante, sem cabeça: o reator redondo girando no peito, em cima da tela, os dois braços de aço que descem e viram os
    corrimãos, com o punho fechado no chão, as ombreiras largas e, no alto, a cabine aberta com o banco do piloto e o santantônio. Atrás, as asas de
    lâminas e a turbina das costas."""
    white, frame, orange, chrome = c(236, 240, 250), c(58, 64, 84), c(255, 116, 24), c(196, 206, 222)
    glow, deep = c(40, 164, 196), c(30, 34, 48)
    core, fan = (-4.35, 9.95, 0), (-8.95, 8.0, 0)
    e = Tema(10, movers={"Reator": (core, (1, 0, 0)), "Turbina": (fan, (1, 0, 0))}, keep=("Ombro", "Asa", "Peito", "Lamina", "Santantonio", "Gola", "Anel", "Cotovelo", "Punho"), far=3700)
    m = e.m
    e.deck(frame, deep, white, orange, hub_mat={})
    e.motor(frame, orange)
    e.hollow(deep)
    e.screen(deep, orange)

    # o tronco: o quadro escuro largo no peito, com as chapas brancas por cima
    e.arch(frame, [(4.1, 0, 0.34), (4.1, 5.2, 0.4), (4.6, 6.6, 0.4), (5.3, 8.4, 0.4), (5.0, 11.2, 0.6), (3.0, 12.2, 0.5)], depth=1.5, bevel=0.2, segments=1, steps=2)
    for s in SIDES:
        chest = [(1.2, 11.75), (2.15, 8.55), (3.3, 7.6), (4.95, 8.35), (4.75, 11.05), (3.1, 11.95)]
        m.prism("Peito", white, lp.rounded_outline([(s * z, y) for z, y in chest][::-s], 0.16, 1), 0.8, pos=(-4.55, 0, 0), plane="ZY", bevel=0.16)
        # a perna, na frente do pilar: a coxa, a joelheira e o pé
        armor(m, "Perna", white, (-4.75, 6.2, s * 3.45), (-4.7, 3.7, s * 3.5), (1.15, 1.25), (1.35, 1.5), up=(1, 0, 0))
        armor(m, "Perna", white, (-4.7, 3.1, s * 3.5), (-4.55, 0.5, s * 3.6), (1.45, 1.5), (1.65, 1.8), up=(1, 0, 0))
        armor(m, "Perna", orange, (-4.7, 4.2, s * 3.5), (-4.65, 2.7, s * 3.52), (1.1, 2.1), (0.8, 1.9), up=(1, 0, 0))
        armor(m, "Pe", frame, (-5.6, 0.36, s * 3.72), (-2.6, 0.3, s * 3.72), (1.9, 0.7), (1.6, 0.5), cut=0.16)
    # a pintura do peito, diferente de cada lado (igual dos dois, com o reator no meio, viraria uma cara)
    for k in range(3):
        m.prism("Friso", orange, [(-4.55 + 0.55 * k, 8.75), (-4.25 + 0.55 * k, 8.75), (-3.05 + 0.55 * k, 11.35), (-3.35 + 0.55 * k, 11.35)], 0.9, pos=(-4.53, 0, 0), plane="ZY")
    m.box("Friso", frame, (0.9, 0.9, 1.3), (-4.53, 9.25, 3.75), bevel=0.06)
    m.box("Friso", orange, (0.96, 0.2, 0.9), (-4.53, 9.25, 3.75))
    # o reator: o anel de aço, a luz no fundo e as pás na frente
    r = Sub(m, (-4.7, core[1], 0), (0, 0, -90))
    hoop(r, "Anel", frame, [(2.02, -0.2), (2.02, 0.5), (1.86, 0.66), (1.66, 0.66), (1.56, 0.4), (1.56, 0.05)], 20)
    hoop(r, "Anel", orange, [(2.0, 0.52), (1.94, 0.78), (1.74, 0.78), (1.68, 0.52)], 20)
    r.lathe("Anel", glow, [(1.58, 0.1), (0.0, 0.12)], segments=16, **NEON)
    turbine(Sub(m, core, (0, 0, -90), label="Reator"), "Reator", orange, white, orange, 1.5)

    # as ombreiras: a casca branca em duas placas, a beirada laranja e a junta escura
    for s in SIDES:
        m.lathe("Junta", frame, [(0.0, -0.9), (1.25, -0.9), (1.35, -0.5), (1.35, 0.5), (1.0, 0.8), (0.0, 0.8)], pos=(-5.4, 9.6, s * 5.55), rot=(90 * s, 0, 0), segments=12)
        shell = [(4.95, 12.35), (6.4, 12.7), (7.55, 11.6), (7.75, 9.5), (6.95, 8.75), (6.2, 9.0), (6.05, 10.9), (5.0, 11.35)]
        m.prism("Ombro", white, lp.rounded_outline([(s * z, y) for z, y in shell][::-s], 0.2, 1), 3.5, pos=(-5.4, 0, 0), plane="ZY", bevel=0.3)
        m.prism("Ombro", orange, lp.rounded_outline([(s * z, y) for z, y in ((6.1, 9.3), (7.3, 8.95), (7.45, 8.3), (6.85, 7.75), (6.15, 8.1))][::-s], 0.14, 1), 3.0, pos=(-5.4, 0, 0), plane="ZY", bevel=0.2)
        for x in (-6.3, -5.4, -4.5):  # as frestas em cima
            m.box("Fresta", deep, (0.36, 0.2, 1.1), (x, 12.6, s * 5.75), (-13 * s, 0, 0))
        # o braço: o de cima, o cotovelo e o antebraço que é o corrimão
        armor(m, "Braco", frame, (-5.2, 9.0, s * 5.75), (-4.15, 6.3, s * 4.5), (1.3, 1.3), (1.15, 1.2))
        armor(m, "Braco", white, (-4.98, 8.5, s * 5.5), (-4.45, 7.05, s * 4.85), (1.6, 1.65), (1.45, 1.5))
        m.lathe("Cotovelo", orange, [(0.0, -0.72), (0.7, -0.72), (0.95, -0.5), (0.95, 0.5), (0.7, 0.72), (0.0, 0.72)], pos=(-4.0, 5.75, s * 4.0), rot=(90 * s, 0, 0), segments=10)
        a, b = np.array((-4.0, 5.75, s * 3.8)), np.array((3.3, 2.05, s * 3.5))
        at = lambda t, a=a, b=b: a + (b - a) * t  # noqa: E731
        armor(m, "Braco", frame, at(0.0), at(1.0), (0.95, 0.95), (0.9, 0.9))
        armor(m, "Braco", white, at(0.13), at(0.5), (1.5, 1.7), (1.36, 1.5), cut=0.34, edge=0.16)
        armor(m, "Braco", white, at(0.56), at(0.88), (1.3, 1.42), (1.52, 1.62), cut=0.34, edge=0.16)
        armor(m, "Faixa", orange, at(0.6), at(0.68), (1.42, 1.54), (1.46, 1.58), cut=0.34, edge=0.04)
        top = np.array((0.0, 0.86, 0.0))
        armor(m, "Faixa", orange, at(0.2) + top, at(0.44) + top * 0.92, (0.5, 0.3), (0.34, 0.3), cut=0.08, edge=0.1)
        side = np.array((0.0, -0.1, s * 0.92))
        m.tube("Pistao", chrome, [tuple(at(0.06) + side), tuple(at(0.98) + side * 0.86)], 0.15, segments=6, cap_rings=1, **METAL)
        # o punho fechado no chão: a palma, os quatro dedos dobrados e o dedão
        p = Sub(m, (4.2, 1.28, s * 3.62), (0, 0, -20))
        p.box("Punho", frame, (1.5, 1.7, 1.75), (-0.15, 0.0, 0), bevel=0.22)
        p.box("Punho", white, (1.2, 0.5, 1.9), (-0.25, 0.86, 0), bevel=0.16)
        for k in range(4):
            z = -0.68 + 0.455 * k
            p.box("Dedo", white, (0.66, 0.62, 0.41), (0.66, 0.36, z), bevel=0.05)
            p.box("Dedo", frame, (0.6, 0.9, 0.36), (0.6, -0.36, z), bevel=0.05)
        p.box("Dedo", orange, (0.9, 0.5, 0.42), (0.5, -0.2, -s * 1.02), (0, 0, -14), bevel=0.1)
        # o costado baixo, com a faixa
        armor(m, "Saia", white, (-3.6, 0.6, s * 3.65), (3.0, 0.6, s * 3.65), (0.95, 0.95), cut=0.2)
        for k in range(6):
            m.prism("Saia", orange if k % 2 else deep, [(-2.6 + 0.8 * k, 0.34), (-1.8 + 0.8 * k, 0.34), (-1.5 + 0.8 * k, 0.86), (-2.3 + 0.8 * k, 0.86)], 0.06, pos=(0, 0, s * 4.15), plane="XY")

    # a cabine aberta: a gola, o banco, o manche e o santantônio
    for s in SIDES:
        m.prism("Gola", white, lp.rounded_outline([(s * z, y) for z, y in ((1.35, 11.9), (3.0, 11.9), (3.25, 13.1), (2.55, 14.1), (1.9, 13.0))][::-s], 0.14, 1), 2.6, pos=(-5.5, 0, 0), plane="ZY", bevel=0.2)
        m.tube("Santantonio", orange, [(-4.6, 12.6, s * 2.3), (-5.2, 14.5, s * 1.95), (-5.8, 15.3, s * 1.25), (-5.85, 15.4, 0)], 0.22, segments=6, cap_rings=1)
        m.tube("Santantonio", orange, [(-5.2, 14.5, s * 1.95), (-6.9, 13.4, s * 2.1)], 0.18, segments=6, cap_rings=1)
    # o banco: um encosto largo e baixo, com uma listra só no meio (apoio de cabeça e cinto em V, vistos de longe, viram uma cabeça brava)
    q = Sub(m, (-6.0, 12.0, 0), (0, 0, 11))
    q.prism("Banco", frame, lp.rounded_outline([(-1.35, 0.0), (1.35, 0.0), (1.35, 1.95), (-1.35, 1.95)], [0.1, 0.1, 0.6, 0.6], 2), 0.6, plane="ZY", bevel=0.14)
    q.prism("Banco", orange, lp.rounded_outline([(-0.5, 0.0), (0.5, 0.0), (0.5, 1.8), (-0.5, 1.8)], [0.05, 0.05, 0.3, 0.3], 2), 0.74, plane="ZY", bevel=0.08)
    m.box("Painel", frame, (0.7, 0.5, 2.7), (-4.75, 12.35, 0), (0, 0, -24), bevel=0.12)
    m.tube("Manche", deep, [(-4.7, 12.4, 0.75), (-4.5, 13.15, 0.75)], 0.12, segments=5, cap_rings=1)  # um manche só, do lado direito
    m.sphere("Manche", orange, 0.24, pos=(-4.47, 13.3, 0.75), segments=7, rings=4)

    # ------------------------------------------------------------------------------------------ da praça: a mochila, a turbina e as asas
    m.prism("Costas", white, lp.rounded_outline([(-2.9, 4.6), (2.9, 4.6), (3.7, 6.4), (3.7, 10.6), (2.6, 11.9), (-2.6, 11.9), (-3.7, 10.6), (-3.7, 6.4)], 0.3, 2), 2.0, pos=(-7.2, 0, 0), plane="ZY", bevel=0.35)
    m.prism("Costas", frame, lp.rounded_outline([(-3.4, 0.0), (3.4, 0.0), (3.0, 5.2), (-3.0, 5.2)], 0.4, 2), 1.3, pos=(-6.6, 0, 0), plane="ZY", bevel=0.25)
    b = Sub(m, (-8.1, fan[1], 0), (0, 0, 90))
    hoop(b, "Aro", frame, [(2.5, -0.1), (2.5, 0.9), (2.3, 1.15), (2.02, 1.15), (1.9, 0.9), (1.9, 0.15)], 22)
    hoop(b, "Aro", orange, [(2.44, 1.0), (2.34, 1.32), (2.1, 1.32), (2.0, 1.0)], 22)
    b.lathe("Luz", glow, [(1.92, 0.2), (0.0, 0.22)], segments=16, **NEON)
    turbine(Sub(m, fan, (0, 0, 90), label="Turbina"), "Turbina", orange, white, orange, 1.82, blades=12)
    for k in range(7):  # a faixa de perigo, na diagonal
        z = -1.75 + 0.5 * k
        m.prism("Fresta", orange if k % 2 == 0 else deep, [(z, 1.2), (z + 0.5, 1.2), (z + 1.0, 4.0), (z + 0.5, 4.0)] if k < 6 else [(z, 1.2), (z + 0.5, 1.2), (z + 0.5, 4.0)], 0.12, pos=(-7.28, 0, -0.25), plane="ZY")
    for s in SIDES:
        # os dois propulsores em pé, com as cintas e o bocal para baixo
        m.lathe("Propulsor", white, [(0.0, 7.0), (0.55, 6.8), (0.95, 6.1), (1.0, 5.4), (1.0, 2.6), (0.7, 2.1)], pos=(-7.75, 0, s * 3.35), segments=10)
        m.lathe("Propulsor", frame, [(0.6, 2.3), (0.62, 1.9), (1.02, 0.9), (0.84, 0.9), (0.5, 1.7), (0.0, 1.7)], pos=(-7.75, 0, s * 3.35), segments=10)
        m.cylinder("Vulto", white, 4.6, 0.86, pos=(-7.75, 4.0, s * 3.35), segments=6)  # o miolo: de longe fica ele
        for y in (5.2, 3.1):
            hoop(Sub(m, (-7.75, y, s * 3.35)), "Propulsor", orange, [(0.98, -0.2), (1.14, -0.12), (1.14, 0.12), (0.98, 0.2)], 10)
        # as asas de caça: a placa branca de canto reto, a beirada laranja, o flap escuro e o míssil na ponta
        armor(m, "Asa", frame, (-7.2, 10.9, s * 2.3), (-7.2, 13.3, s * 4.4), (0.9, 1.5), (0.7, 1.1), cut=0.16)
        wing = [(2.7, 11.6), (3.1, 13.7), (6.5, 17.0), (7.4, 17.0), (7.4, 14.7), (6.0, 12.9)]
        m.prism("Asa", white, [(s * z, y) for z, y in wing][::-s], 0.5, pos=(-7.2, 0, 0), plane="ZY", bevel=0.1)
        m.prism("Lamina", orange, [(s * z, y) for z, y in ((3.0, 13.5), (6.42, 16.85), (7.5, 17.12), (6.4, 17.3), (2.85, 13.9))][::-s], 0.7, pos=(-7.2, 0, 0), plane="ZY")
        m.prism("Lamina", deep, [(s * z, y) for z, y in ((5.0, 12.62), (6.05, 12.8), (7.46, 14.6), (7.46, 15.3), (6.3, 14.1))][::-s], 0.62, pos=(-7.2, 0, 0), plane="ZY")
        for t in (0.3, 0.62):  # as emendas da placa
            u, v = np.array((3.1, 13.7)) + np.array((3.4, 3.3)) * t, np.array((2.9, 11.8)) + np.array((3.2, 1.3)) * (t + 0.18)
            m.prism("Lamina", frame, [(s * z, y) for z, y in ((u[0], u[1]), (u[0] + 0.14, u[1]), (v[0] + 0.14, v[1]), (v[0], v[1]))][::s], 0.56, pos=(-7.2, 0, 0), plane="ZY")
        q = Sub(m, (-6.6, 15.9, s * 7.2), (0, 0, -90))
        q.lathe("Missil", white, [(0.0, -1.3), (0.36, -1.3), (0.46, -1.0), (0.46, 0.7)], segments=9)
        q.lathe("Missil", orange, [(0.46, 0.7), (0.34, 1.3), (0.0, 1.75)], segments=9)
        for k in range(4):
            q.box("Missil", orange, (0.5, 0.6, 0.08), (0.56 * math.cos(math.radians(90 * k + 45)), -0.95, 0.56 * math.sin(math.radians(90 * k + 45))), (0, -90 * k - 45, 0))
    # a grade na frente da turbina
    for t in (38, 128):
        armor(m, "Aro", frame, (-9.5, fan[1] - 2.2 * math.sin(math.radians(t)), -2.2 * math.cos(math.radians(t))), (-9.5, fan[1] + 2.2 * math.sin(math.radians(t)), 2.2 * math.cos(math.radians(t))), (0.26, 0.26), cut=0.06, edge=0.05, up=(1, 0, 0))
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 13


def basalt(m, label, color, x, z, r, high, low=0.0, turn=0.0, tilt=0.0, sides=6, tip=0.16):
    """Uma coluna de basalto: seis lados, a quina de cima quebrada e o tampo um tico caído."""
    m.lathe(label, color, [(r, low), (r, high - tip), (r - tip, high), (0.0, high)], pos=(x, 0, z), rot=(0, turn, tilt), segments=sides)


class Crag:
    """Uma montanha de pedra lascada: em cada altura um raio, com costelas (os ângulos pares) e valas (os ímpares), tudo um pouco torto. A lava corre nas valas."""

    def __init__(self, at, profile, n, seed, wide=(0.8, 1.0), rib=0.09, rough=0.05, limit=None):
        rnd = lp.random.Random(seed)
        self.at, self.wide, self.n, self.limit = at, wide, n, limit
        self.ys = [y for y, _ in profile]
        self.r = np.array([[r * (1 + (rib if k % 2 == 0 else -rib) + rnd.uniform(-rough, rough)) for k in range(n)] for _, r in profile])

    def point(self, y, a, out=0.0):
        """O ponto da encosta na altura y e no ângulo a (graus; 0 olha para quem corre)."""
        i = min(max(int(np.searchsorted(self.ys, y, side="right")) - 1, 0), len(self.ys) - 2)
        v = (y - self.ys[i]) / (self.ys[i + 1] - self.ys[i])
        f = (a % 360) / (360 / self.n)
        k, u = int(f) % self.n, f - int(f)
        j = (k + 1) % self.n
        r = (self.r[i, k] * (1 - u) + self.r[i, j] * u) * (1 - v) + (self.r[i + 1, k] * (1 - u) + self.r[i + 1, j] * u) * v + out
        t = math.radians(a)
        q = (self.at[0] + self.wide[0] * r * math.cos(t), y, self.at[2] + self.wide[1] * r * math.sin(t))
        return self.limit(*q) if self.limit else q

    def away(self, q):
        """Para fora da montanha."""
        return np.array((q[0] - self.at[0], 0.6, q[2] - self.at[2]))

    def skin(self, m, label, color):
        sheet(m, label, color, [[self.point(y, 360 / self.n * k) for k in range(self.n)] for y in self.ys], self.away, close=True)

    def mouth(self, m, label, color, lip=0.3, deep=0.7):
        """A beirada da cratera: a volta de cima, que dobra para dentro."""
        y = self.ys[-1]
        rows = [[self.point(y, 360 / self.n * k, out) for k in range(self.n)] for out in (0.0, -lip, -lip - 0.06)]
        rows[2] = [(x, y - deep, z) for x, _, z in rows[2]]
        sheet(m, label, color, rows, lambda q: np.array((self.at[0] - q[0], 1.0, self.at[2] - q[2])), close=True)

    def river(self, m, colors, path, wide, core=None, n=2):
        """A lava que desce pela vala: a crosta quente nas beiradas e o meio aceso, gordo. `path`: (altura, ângulo) de cima para baixo; `wide`: a largura
        em cada um. `core`: até que parte do caminho vai o miolo amarelo."""
        dark, hot, gold = colors
        pts = curve([(y, a, 0) for y, a in path], n=n)
        ts = np.linspace(0, 1, len(pts))
        ws = np.interp(ts, np.linspace(0, 1, len(wide)), wide)
        for color, mat, grow, lift, high, end in ((dark, "", 1.0, 0.07, 0.03, 1.0), (hot, "", 0.66, 0.12, 0.14, 1.0)) + (((gold, "Neon", 0.2, 0.27, 0.05, core),) if core else ()):
            rows = []
            for t, (y, a, _), w in zip(ts, pts, ws):
                if t > end + 1e-6:
                    break
                q = self.point(y, a)
                half = math.degrees(w * grow / 2 / max(0.4, math.hypot(q[0] - self.at[0], q[2] - self.at[2])))
                rows.append([self.point(y, a + half * u, lift + high * (1 - u * u)) for u in (-1, 0, 1)])
            tip = self.point(pts[len(rows) - 1][0] - 0.3 * grow, pts[len(rows) - 1][1], lift * 0.5)
            sheet(m, "Rio" if color == hot else "Brasa", color, rows + [[tip, tip, tip]], self.away, mat)


    def crack(self, m, color, path, wide=0.16):
        """Uma fresta acesa na pedra: o risco em ziguezague que afina nas pontas. `path`: (altura, ângulo)."""
        rows = []
        for k, (y, a) in enumerate(path):
            half = math.degrees((wide if 0 < k < len(path) - 1 else 0.03) / 2 / max(0.4, math.dist(self.point(y, a)[::2], self.at[::2])))
            rows.append([self.point(y + 0.06 * u, a + half * u, 0.09) for u in (-1, 1)])
        sheet(m, "Fresta", color, rows, self.away)


def ribbon(m, colors, line, half, z, side, core=0.0):
    """A lava que corre por cima do corrimão: a fita dobrada em degraus. `line`: (x, y) do caminho."""
    dark, hot, gold = colors
    for color, mat, wide, lift, high in ((dark, "", half, 0.05, 0.04), (hot, "", half * 0.68, 0.1, 0.13)) + (((gold, "Neon", half * 0.2, 0.25, 0.04),) if core else ()):
        rows = []
        for k, (x, y) in enumerate(line):
            a, b = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
            d = np.array((b[0] - a[0], b[1] - a[1]))
            n = np.array((-d[1], d[0])) / np.linalg.norm(d)
            n = n if n[1] > -0.2 else -n
            rows.append([(x + n[0] * (lift + h), y + n[1] * (lift + h), side * (z + wide * u)) for u, h in ((-1, -0.06), (0, high), (1, -0.06))])
        sheet(m, "Rio" if color == hot else "Brasa", color, rows, (0.4, 1, 0), mat)


def lava():
    """A montanha de fogo: o vulcão inteiro atrás do arco, em erupção, com os dois picos menores no lugar dos ombros. A lava desce pelas valas, cai pelos
    dois lados da tela e corre em degraus por cima das colunas de basalto dos corrimãos até as duas bacias. As pedras giram em volta da cratera. Da
    praça: a encosta com cinco rios de lava e o lago de fogo no pé."""
    rock, stone, crust = c(66, 54, 68), c(116, 94, 104), c(40, 32, 44)
    hot, gold, ember, ruby = c(255, 104, 14), c(226, 128, 16), c(168, 26, 16), c(226, 28, 50)
    fire = (ember, hot, gold)
    ring, blast = (-6.5, 13.4, 0), (-6.5, 15.0, 0)
    e = Tema(13, movers={"Pedras": (ring, (0, 1, 0)), "Chama": (blast, (0, 1, 0))}, keep=("Monte", "Rio"), sharp=math.radians(26), far=3310)
    m = e.m
    e.deck(crust, ember, rock, stone, hub_mat={})
    e.motor(crust, hot)
    e.hollow(crust)
    e.screen(crust, stone)

    # o vulcão: na frente, até a altura da verga, ele recua para trás do arco
    def limit(x, y, z):
        return min(x, -5.5 if y < 8.8 else 9.0), y, max(-5.3, min(5.3, z)) if y < 6.1 else z
    big = Crag((-6.5, 0, 0), [(0, 5.6), (1.7, 5.35), (2.3, 4.95), (4.2, 4.95), (4.8, 4.6), (6.6, 5.0), (7.5, 4.9), (8.7, 4.05), (10.2, 3.2), (11.8, 2.45), (13.4, 1.85), (14.8, 1.55)], 20, 11, rib=0.045, rough=0.07, limit=limit)
    big.skin(m, "Monte", rock)
    big.mouth(m, "Monte", stone)
    m.lathe("Rio", gold, [(1.25, 14.45), (0.0, 14.6)], pos=(-6.5, 0, 0), scale=(0.8, 1, 1), segments=9, **NEON)
    for s in SIDES:
        big.river(m, fire, [(14.8, s * 18), (12.6, s * 20), (10.8, s * 36), (9.3, s * 59), (8.9, s * 61)], [0.8, 0.9, 1.0, 1.1, 1.1], core=0.6)
        big.river(m, fire, [(14.8, s * 148), (12.4, s * 156), (10.2, s * 144), (8.0, s * 152), (6.4, s * 140), (4.4, s * 147), (2.4, s * 136), (0.2, s * 142)], [0.7, 0.8, 1.0, 0.9, 1.1, 1.0, 1.2, 1.7], core=1.0)
        big.crack(m, hot, [(8.6, s * 116), (7.8, s * 121), (7.2, s * 113), (6.2, s * 118), (5.4, s * 112)])
        big.crack(m, hot, [(5.0, s * 126), (4.2, s * 119), (3.2, s * 124), (2.2, s * 116), (1.0, s * 121)], 0.2)
        big.crack(m, hot, [(6.9, s * 166), (6.1, s * 172), (5.2, s * 165), (4.0, s * 171), (3.0, s * 163)], 0.2)
        big.crack(m, hot, [(11.4, s * 74), (10.4, s * 80), (9.6, s * 72), (8.6, s * 79)])
    # na frente, uma rachadura só, torta, que se abre em duas (nunca um par: em cima da tela, duas iguais viram olhos)
    big.crack(m, hot, [(12.6, 9), (11.8, -4), (11.0, 7), (10.2, -9), (9.6, -2), (8.95, -17)], 0.26)
    big.crack(m, hot, [(10.75, 3), (10.3, 14), (9.85, 11), (9.5, 20)], 0.18)
    big.river(m, fire, [(14.8, 184), (13.2, 178), (11.4, 185), (9.6, 177), (8.6, 181)], [0.6, 0.7, 0.8, 0.7, 0.4], core=0.7)
    # as lascas de basalto que saem da encosta, com a pedra mais clara
    for y, a, r, h, lean in ((8.4, 126, 0.52, 1.6, 34), (7.7, 119, 0.44, 1.1, 42), (2.6, 178, 0.62, 1.9, 34), (2.2, 190, 0.52, 1.3, 44), (2.3, 169, 0.46, 1.1, 46), (7.2, 187, 0.54, 1.5, 36), (6.9, 177, 0.42, 1.0, 46), (8.4, 234, 0.52, 1.6, 34),
                             (7.7, 241, 0.44, 1.1, 42), (0.9, 121, 0.6, 1.7, 32), (0.9, 239, 0.6, 1.7, 32), (11.4, 204, 0.4, 1.1, 34), (11.0, 98, 0.4, 1.1, 34), (10.8, -98, 0.42, 1.2, 34)):
        t, n = math.radians(a), math.radians(90 - lean)
        q = Sub(m)
        q.at = aim(big.point(y, a, -0.5), (math.cos(t) * math.cos(n), math.sin(n), math.sin(t) * math.cos(n))) @ lp.place(rot=(0, 0, -90))
        q.lathe("Lasca", stone, [(r, 0.0), (r, h - 0.14), (r - 0.14, h), (0.0, h)], segments=6)

    # os dois picos dos ombros, com a cratera acesa
    for s in SIDES:
        peak = Crag((-5.75, 0, s * 4.95), [(6.03, 0.95), (6.5, 1.75), (7.0, 2.3), (7.7, 2.0), (8.9, 1.5), (10.5, 1.06), (12.3, 0.76)], 11, 8, wide=(1.0, s), rib=0.05, rough=0.07)
        peak.skin(m, "Monte", rock)
        peak.mouth(m, "Monte", stone, lip=0.16, deep=0.4)
        m.lathe("Monte", rock, [(1.0, 6.05), (0.0, 6.02)], pos=(-5.75, 0, s * 4.95), segments=8)
        m.lathe("Rio", gold, [(0.66, 12.0), (0.0, 12.12)], pos=(-5.75, 0, s * 4.95), segments=7, **NEON)
        peak.river(m, fire, [(12.3, 30), (10.4, 24), (8.8, 38), (7.6, 28), (6.8, 34)], [0.5, 0.6, 0.7, 0.8, 0.5], core=0.6)
        peak.river(m, fire, [(12.3, 170), (10.2, 176), (8.4, 164), (7.2, 172)], [0.5, 0.6, 0.7, 0.4], core=0.6)

    # o arco: os pilares e a verga de colunas de basalto, com as pontas de pedra penduradas em cima da tela
    e.arch(rock, [(4.2, 0, 0.3), (4.3, 6.0, 0.5), (4.7, 7.6, 0.5), (3.4, 8.7, 0.6), (0, 8.9)], depth=1.0, x=-5.5, bevel=0.2, segments=1, steps=1)
    for s in SIDES:
        for k, (x, z, r, h) in enumerate(((-4.72, 3.05, 0.5, 8.5), (-4.66, 3.95, 0.56, 7.6), (-4.9, 4.8, 0.54, 5.9), (-5.8, 4.95, 0.52, 5.95))):
            basalt(m, "Arco", rock if k % 2 == 0 else stone, x, s * z, r, h, turn=12 * k)
    for k, (z, r, low, h, lean, sides) in enumerate(((-2.15, 0.72, 7.22, 8.75, 6, 6), (-1.0, 0.86, 7.26, 9.35, -5, 7), (0.42, 0.64, 7.3, 8.55, 9, 5), (1.3, 0.8, 7.24, 9.0, -8, 6), (2.4, 0.6, 7.2, 9.6, 3, 6))):  # blocos chatos e desiguais
        m.lathe("Arco", stone if k in (1, 4) else rock, [(0.0, 0.0), (r * 0.86, 0.0), (r, 0.22), (r * 0.94, h - low - 0.2), (r * 0.74, h - low), (0.0, h - low)], pos=(-4.8, low, z), rot=(lean, 31 * k, 0), scale=(0.8, 1, 1), segments=sides)

    # os corrimãos: a escada de colunas de basalto com o rio de lava descendo por cima, em degraus
    steps = [(-3.7, 5.0), (-2.7, 4.5), (-1.7, 4.0), (-0.7, 3.5), (0.3, 3.05), (1.3, 2.6), (2.3, 2.15), (3.3, 1.7)]
    for s in SIDES:
        for k, (x, h) in enumerate(steps):
            basalt(m, "Braco", stone if k % 2 else rock, x, s * 3.24, 0.6, h, turn=30 * (k % 2))
            basalt(m, "Saia", rock if k % 2 else stone, x + 0.45, s * 4.1, 0.56, h - 0.55 - 0.35 * (k % 3), turn=30 * ((k + 1) % 2))
        line = [(-5.3, 9.2), (-4.7, 9.0), (-4.2, 8.55), (-4.12, 7.0), (-4.1, 5.5)]
        for k, (x, h) in enumerate(steps):
            line += [(x - (0.3 if k else 0.1), h + 0.03), (x + 0.5, h - 0.03)]
        line += [(4.05, 0.95), (4.4, 0.8)]
        ribbon(m, fire, line, 0.5, 3.24, s, core=1)
        # a bacia na ponta, com a lava dentro e as pedras em volta
        m.lathe("Braco", crust, [(1.02, 0.0), (1.1, 0.5), (0.96, 0.95), (0.74, 0.9), (0.7, 0.6)], pos=(4.4, 0, s * 3.5), segments=8)
        m.lathe("Rio", hot, [(0.8, 0.72), (0.0, 0.76)], pos=(4.4, 0, s * 3.5), segments=8)
        for x, z, r in ((4.15, 3.25, 0.2), (4.7, 3.7, 0.26), (4.3, 3.8, 0.14)):  # as bolhas
            m.dome("Bolha", hot, r, r * 0.9, pos=(x, 0.74, s * z), segments=7, rings=2)
        for k, (x, z, r, h) in enumerate(((5.05, 4.3, 0.36, 1.35), (4.4, 4.62, 0.42, 1.95), (3.55, 4.85, 0.38, 1.5))):
            basalt(m, "Saia", stone if k % 2 else rock, x, s * z, r, h, turn=20 * k)
        m.prism("Vulto", rock, [(-4.2, 0.0), (3.7, 0.0), (3.7, 0.7), (-3.4, 4.0), (-4.2, 4.0)], 0.7, pos=(0, 0, s * 4.1), plane="XY")  # o miolo da pedra de fora: de longe fica ele
        # o costado: as pedras baixas com a fresta acesa
        m.box("Fresta", hot, (7.4, 0.3, 0.3), (-0.4, 0.6, s * 4.5))
        for k in range(7):
            basalt(m, "Saia", crust if k % 2 else stone, -4.1 + 1.12 * k, s * 4.84, 0.54, 0.6 + 0.3 * ((k * 5) % 3), turn=17 * k)

    # os cristais de fogo: nas bacias, no vão entre a montanha e os ombros e no pé das costas
    for s in SIDES:
        for x, y, z, r, h, lean, turn in ((4.75, 0.3, 4.1, 0.4, 2.5, 14, 60), (4.2, 0.3, 4.75, 0.3, 1.7, 26, 100), (5.2, 0.3, 3.6, 0.26, 1.3, 30, 20), (-4.9, 7.6, 3.55, 0.5, 3.2, 10, 60), (-4.6, 7.4, 4.35, 0.36, 2.1, 24, 95),
                                          (-5.2, 7.8, 2.7, 0.36, 2.3, 8, 10), (-10.3, 0.1, 2.6, 0.5, 2.5, 22, 160), (-9.7, 0.1, 3.5, 0.36, 1.6, 34, 130), (-10.6, 0.1, 1.7, 0.32, 1.4, 36, 178)):
            t, n = math.radians(turn), math.radians(90 - lean)
            q = Sub(m)
            q.at = aim((x, y, s * z), (math.cos(t) * math.cos(n), math.sin(n), s * math.sin(t) * math.cos(n))) @ lp.place(rot=(0, 30, -90))
            q.lathe("Cristal", ruby, [(r * 0.7, 0.0), (r, h * 0.66), (0.0, h)], segments=6)

    # o lago de fogo no pé da montanha, com a crosta partida em volta
    line = []
    for k in range(15):
        a = math.radians(100 + 160 * k / 14)
        r = 1 + 0.05 * (k % 2)
        line.append((-6.5 + 4.45 * 0.82 * math.cos(a) * r - 0.35, 5.0 * math.sin(a) * r))
    m.prism("Lago", hot, line, 0.24, pos=(0, 0.12, 0), plane="XZ")
    for k in range(0, 14):
        (x0, z0), (x1, z1) = line[k], line[k + 1]
        basalt(m, "Lago", stone if k % 3 == 0 else crust, (x0 + x1) / 2 * 1.0, (z0 + z1) / 2, 0.5 if k % 2 else 0.42, 0.45 + 0.22 * ((k * 3) % 4), turn=23 * k)

    # as pedras que giram em volta da cratera
    g = Sub(m, ring, label="Pedras")
    for k in range(5):
        a = math.radians(72 * k + 20)
        q = (0.8, 0.6, 0.72, 0.56, 0.68)[k]
        g.lathe("Pedra", stone if k % 2 else rock, [(0.0, -q), (q * 0.85, -q * 0.55), (q * 1.1, q * 0.15), (q * 0.7, q * 0.75), (0.0, q * 0.85)], pos=(3.3 * math.cos(a), 0.4 * math.sin(2.2 * k), 3.5 * math.sin(a)), rot=(40 * k, 25 * k, 30), scale=(1.2, 0.9, 1), segments=5)
    # a erupção: as labaredas no meio e os jatos de lava que abrem, caem e pingam
    x = blast[0]
    flame(m, "Chama", gold, [(x, 14.2, 0), (x + 0.12, 16.0, 0.2), (x, 17.9, -0.06)], 0.85, thick=0.6, **NEON)
    for z, high in ((0.62, 16.5), (-0.6, 16.9)):
        flame(m, "Chama", hot, [(x, 14.2, z * 0.7), (x + 0.1, 15.4, z * 1.5), (x, high, z * 1.25)], 0.5, thick=0.5)
    for x1, z1, high in ((0.75, 0.1, 16.1), (-0.8, 0.15, 16.0)):
        flame(m, "Chama", hot, [(x + x1 * 0.5, 14.2, z1), (x + x1 * 1.2, 15.2, z1), (x + x1, high, z1)], 0.45, thick=0.4, up=(0, 0, 1))
    for k, (a, far, y, q) in enumerate(((12, 2.1, 16.6, 0.34), (70, 1.5, 17.5, 0.26), (128, 2.3, 16.2, 0.3), (190, 1.7, 17.1, 0.34), (248, 2.2, 16.5, 0.28), (310, 1.6, 17.4, 0.3))):  # as bombas de lava, com o rastro
        u, w = math.cos(math.radians(a)), math.sin(math.radians(a))
        flame(m, "Chama", gold if k % 2 else hot, [(x + u * far, y, w * far), (x + u * (far - 0.5), y - 0.45, w * (far - 0.5)), (x + u * (far - 0.85), y - 1.15, w * (far - 0.85))], q, thick=q, up=(-w, 0, u),
              shape=((0.0, 0.45), (0.16, 1.0), (0.5, 0.6), (1.0, 0.0)), n=2, **(NEON if k % 2 else {}))
    return e.done()


def seat(m, p, n, up=(0, 1, 0)):
    """Um pedaço desenhado no quadro do `aim`."""
    s = Sub(m)
    s.at = aim(tuple(float(v) for v in p), tuple(float(v) for v in n), tuple(float(v) for v in up))
    return s


def shape_cloth(bm, front, thick):
    """Um pano (a vela, a flâmula): a grade de pontos de trás e a mesma grade `thick` para +X, com a beirada fechada."""
    a = [[bm.verts.new(p) for p in row] for row in front]
    b = [[bm.verts.new((x + thick, y, z)) for x, y, z in row] for row in front]
    h, w = len(front), len(front[0])
    for i in range(h - 1):
        for k in range(w - 1):
            bm.faces.new((a[i][k], a[i][k + 1], a[i + 1][k + 1], a[i + 1][k]))
            bm.faces.new((b[i][k], b[i + 1][k], b[i + 1][k + 1], b[i][k + 1]))
    edge = [(0, k) for k in range(w)] + [(i, w - 1) for i in range(1, h)] + [(h - 1, k) for k in range(w - 2, -1, -1)] + [(i, 0) for i in range(h - 2, 0, -1)]
    for (i, k), (j, q) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((a[i][k], b[i][k], b[j][q], a[j][q]))


LIGHT = {6: ((90, 140, 255), (255, 214, 90)), 7: ((255, 176, 60), (255, 206, 90)), 9: ((255, 190, 60), (110, 220, 130)), 10: ((60, 200, 235), (255, 150, 60)), 13: ((232, 72, 10), (244, 150, 30))}  # a luz da beirada e a seta da lona de cada nível
ALL = {6: viatura, 7: pirata, 9: cofre, 10: mecha, 13: lava}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
