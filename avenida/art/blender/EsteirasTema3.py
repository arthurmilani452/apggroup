"""
EsteirasTema3: as esteiras com tema dos níveis 4, 5, 8, 11, 12 e 14 (ver o EsteirasTema.py): o fliperama, o DJ de neon, a tóxica, o samurai, o gelo eterno e
a galáxia. Nenhum bicho, nenhum rosto: o que fala é a silhueta.

Rodar: python3 avenida/art/blender/build_all.py EsteirasTema3"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from EsteirasTema import BACK, FRONT, IN, METAL, NEON, OUT, RAIL, SIDES, TOP_IN, Sub, Tema, aim, band, c, capsule_between, curve, disc, flame, rbox, seated, shape_band, soft  # noqa: E402

MID = (BACK + FRONT) / 2  # o meio do arco na corrida
GLASS = dict(material="Glass")


# --------------------------------------------------------------------------------------------------------------------------- as formas daqui


def shape_loft(bm, rings, caps=(True, True), faces=None):
    """A pele que passa por uma fila de contornos iguais (o telhado curvo, a lâmina, o casco): cada contorno é uma lista de pontos. `caps`: as duas pontas
    fecham; `faces`: só estes lados do contorno (para pintar uma faixa de outra cor)."""
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in (range(n) if faces is None else faces):
            j = (k + 1) % n
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if faces is None:
        if caps[0]:
            bm.faces.new(rows[0][::-1])
        if caps[1]:
            bm.faces.new(rows[-1])


def loft(m, label, color, rings, caps=(True, True), faces=None, **mat):
    m.add(label, color, shape_loft, None, mat.get("material", ""), rings=rings, caps=caps, faces=faces)


def shape_petals(bm, r, n=5, high=0.12, deep=0.0):
    """A flor de cerejeira olhando para +Y: cinco pétalas largas, cada uma com o cortezinho na ponta, e o miolo alto. `deep`: a parede da beirada."""
    top = bm.verts.new((0, high, 0))
    rim = []
    for k in range(n):
        for a, q in ((-0.5, 0.56), (-0.33, 0.95), (-0.12, 1.0), (0.0, 0.86), (0.12, 1.0), (0.33, 0.95)):
            t = 2 * math.pi * (k + a) / n
            rim.append(bm.verts.new((r * q * math.sin(t), high * 0.3, r * q * math.cos(t))))
    for a, b in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((top, a, b))
    if deep:
        low = [bm.verts.new((v.co.x, v.co.y - deep, v.co.z)) for v in rim]
        for (a, b), (p, q) in zip(zip(rim, rim[1:] + rim[:1]), zip(low, low[1:] + low[:1])):
            bm.faces.new((a, p, q, b))


def blossom(m, color, p, way, r=0.4, heart=None, label="Flor", spin=0, deep=0.0, high=0.12, **mat):
    """Uma flor de cerejeira assentada em `p`, olhando para `way`."""
    s = seated(m, p, way, up=(0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
    s.add(label, color, shape_petals, lp.place(rot=(spin, 0, 0)) @ lp.place(rot=(0, 0, -90)), r=r, deep=deep, high=high)
    if heart is not None:
        s.lathe(label, heart, [(r * 0.2, high * 0.6), (r * 0.13, high + 0.06), (0.0, high + 0.07)], rot=(0, 0, -90), segments=5, **mat)


def hoop(m, label, color, p, r, w, thick=0.12, segments=12, **mat):
    """A argola de quina em volta de um poste em pé: `p` é o meio dela."""
    k = w / 2
    m.add(label, color, shape_band, lp.place(p), mat.get("material", ""), profile=[(r - 0.05, -k), (r + thick, -k * 0.7), (r + thick, k * 0.7), (r - 0.05, k)], segments=segments)


def shape_strip(bm, points, r, sides=3):
    """A meia-cana deitada: metade de um tubo ao longo de `points` (x, y), virada para cima."""
    rows = [[bm.verts.new((x, y + r * math.sin(math.pi * k / sides), -r * math.cos(math.pi * k / sides))) for k in range(sides + 1)] for x, y in points]
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))


# ------------------------------------------------------------------------------------------------------------------------------------------ 11


def shape_kite(bm, a, b):
    """O losango pintado, olhando para +Y."""
    bm.faces.new([bm.verts.new(p) for p in ((-a, 0, 0), (0, 0, b), (a, 0, 0), (0, 0, -b))])


def katana(m, start, turn, length, side, steel, edge, gold, wrap, pale, x, guard=2.7, w=0.98, label="Lamina"):
    """Uma espada de verdade, de lado: `start` é o ponto (z, y) onde ela cruza a outra, `turn` os graus para fora, `length` da guarda até a ponta. A lâmina
    curva tem o dorso, o aço e o fio claro; a guarda redonda, o punho trançado e a ponteira de ouro. Fica no plano de `x`."""
    a = math.radians(turn)
    up, out = lp.Vector((0, math.cos(a), side * math.sin(a))), lp.Vector((0, math.sin(a), -side * math.cos(a)))  # out: para o lado do fio (para cima e para dentro)
    origin = lp.Vector((x, start[1], side * start[0])) - up * guard

    def spot(s):  # a linha do dorso, com a curva da lâmina para fora
        t = s / length
        return origin + up * s - out * (1.15 * t * t)
    front = lp.Vector((1, 0, 0))
    rings = []
    for s in (0.0, 0.3, 0.6, 0.86, 0.93, 0.972, 1.0):
        p = spot(s * length)
        d = (spot(s * length + 0.05) - spot(s * length - 0.05)).normalized()
        n = d.cross(front)
        n = n if n.dot(out) > 0 else -n
        wide = w * (1 - 0.16 * s) * (1.0 if s <= 0.86 else max(0.02, 1 - ((s - 0.86) / 0.14) ** 1.6))
        th = 0.17 * (1 - 0.25 * s)
        rings.append([tuple(p + n * q + front * f) for q, f in ((0, th * 0.75), (wide * 0.34, th), (wide * 0.7, th * 0.62), (wide, 0), (wide * 0.7, -th * 0.62), (wide * 0.34, -th), (0, -th * 0.75))])
    loft(m, label, steel, rings, faces=(0, 1, 4, 5, 6), **METAL)
    loft(m, label, edge, rings, faces=(2, 3))
    s = Sub(m)
    s.at = aim(tuple(origin), tuple(up), up=(1, 0, 0))  # o X desta peça sobe pela lâmina, o Y olha para quem corre
    mid = w * 0.5
    z = 1 if (s.at @ lp.Vector((0, 0, 1)) - s.at @ lp.Vector((0, 0, 0))).dot(out) > 0 else -1
    soft(s, label, gold, (0.62, 0.46, w * 1.08), (0.26, 0, z * mid), 0.1, plane="XZ", bevel=0.08, steps=1, segments=1, **METAL)
    s.lathe("Guarda", gold, [(1.0, -0.14), (1.1, 0.0), (1.0, 0.14)], pos=(-0.12, 0, z * mid), rot=(0, 0, -90), segments=14, **METAL)
    grip = 3.5
    ring = [(-0.26 * math.cos(t), math.sin(t) * 0.45) for t in [2 * math.pi * k / 8 for k in range(8)]]
    loft(s, "Punho", wrap, [[(-0.22 - grip * q, y * f, z * (mid + v * f - 0.32 * q * q)) for y, v in ring] for q, f in ((0.0, 1.0), (0.35, 0.92), (0.7, 0.94), (1.0, 1.04))])
    loft(s, "Punho", gold, [[(-0.22 - grip * q, y * f, z * (mid + v * f - 0.32 * q * q)) for y, v in ring] for q, f in ((0.97, 1.16), (1.03, 1.2), (1.12, 0.8))], **METAL)
    for k in range(6):  # os losangos do trançado
        q = (k + 0.6) / 6.2
        s.add("Trancado", pale, shape_kite, lp.place((-0.22 - grip * q, 0.262, z * (mid - 0.32 * q * q))), a=0.21, b=0.19)


def samurai():
    """O portal vermelho de telhado curvo, com as duas espadas cruzadas na frente, as lanternas de papel nas pontas, a corda trançada e a cerejeira.
    Os corrimãos são o guarda-corpo de uma ponte de laca, com a cebola de ouro na ponta. Atrás, as duas bainhas cruzadas em cima do brasão."""
    black, red, gold, tile = c(38, 30, 42), c(222, 42, 38), c(255, 190, 56), c(52, 62, 104)
    steel, white, rope, pink = c(196, 208, 228), c(252, 248, 240), c(236, 202, 136), c(255, 158, 194)
    paper, lamp = c(255, 232, 186), c(255, 168, 64)
    hang = 12.15
    e = Tema(11, far=3300, movers={"LanternaE": ((MID, hang, 6.75), (1, 0, 0)), "LanternaD": ((MID, hang, -6.75), (1, 0, 0))}, keep=("Telhado", "Viga", "Lamina", "Coluna"))
    m = e.m
    e.deck(black, black, gold, gold, rail_mat=METAL)
    e.hollow(black)
    e.screen(black, gold, **METAL)
    e.motor(red, gold, vent_mat=METAL)
    e.skirt(black, gold, METAL)

    # as duas colunas de laca, com o pé preto na pedra e as argolas de ouro
    for s in SIDES:
        z = s * 3.42
        m.lathe("Coluna", red, [(0.8, 0.2), (0.76, 5.5), (0.7, 11.7)], pos=(MID, 0, z), segments=14)
        m.lathe("Coluna", black, [(1.02, 0.0), (1.02, 0.4), (0.9, 0.52), (0.9, 1.8), (0.8, 1.9)], pos=(MID, 0, z), segments=14)
        for y in (1.96, 6.9):
            hoop(m, "Argola", gold, (MID, y, z), 0.78, 0.34, thick=0.12, segments=11, **METAL)
    # a trave de baixo, que atravessa as colunas, e as cunhas
    soft(m, "Viga", red, (1.0, 1.0, 11.0), (MID, 7.8, 0), 0.16, plane="ZY", bevel=0.14, steps=1, segments=1)
    for s in SIDES:
        soft(m, "Ponteira", gold, (1.14, 1.14, 0.42), (MID, 7.8, s * 5.42), 0.16, plane="ZY", bevel=0.12, steps=1, segments=1, **METAL)

    # a corda trançada no vão, com as tiras de papel
    line = lambda t: (MID, 9.75 - 0.75 * (1 - t * t), 2.75 * t)  # noqa: E731
    for q in (0, math.pi):
        pts, rad = [], []
        for k in range(21):
            t = -1 + k / 10
            r = 0.36 * (1 - 0.45 * abs(t))
            x, y, z = line(t)
            a = q + 15 * t
            pts.append((x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), z))
            rad.append(r * 0.72)
        m.sweep("Corda", rope, pts, rad, segments=5, caps=False)
    for t in (-0.62, 0.62):
        x, y, z = line(t)
        zig = [(0.2, 0.0), (0.2, -0.26), (0.4, -0.26), (0.4, -0.54), (0.6, -0.54), (0.6, -0.84), (0.26, -0.84), (0.26, -0.66), (0.06, -0.66), (0.06, -0.38), (-0.14, -0.38), (-0.14, 0.0)]
        w = 1 if t > 0 else -1
        m.prism("Papel", white, [(u * w - 0.1 * w, v) for u, v in zig][::w], 0.08, pos=(x + 0.12, y - 0.1, z), plane="ZY")

    # a viga de cima, curva, com as ponteiras de ouro
    HALF = 7.9
    lift = lambda z: 2.0 * abs(z / HALF) ** 2.3  # noqa: E731
    zs = [HALF * k / 6 for k in range(-6, 7)]

    def beam(y0, y1, x, half, color, label="Viga", **mat):
        loft(m, label, color, [[(MID + x, lift(z) + y1, z), (MID - x, lift(z) + y1, z), (MID - x, lift(z) + y0, z), (MID + x, lift(z) + y0, z)] for z in [half * k / 6 for k in range(-6, 7)]], **mat)
    beam(10.85, 11.55, 0.62, 7.0, black)
    beam(11.5, 12.35, 0.82, 7.35, red)
    for s in SIDES:
        q = [(MID + x, lift(z) + y, s * z) for z in (7.2, 7.62) for x, y in ((0.95, 12.42), (-0.95, 12.42), (-0.95, 11.42), (0.95, 11.42))]
        loft(m, "Ponteira", gold, [q[:4], q[4:]], **METAL)

    # o telhado: as duas águas curvas, as canaletas de telha com a ponta de ouro, a cumeeira e as pontas viradas
    eave, ridge, xf = 12.3, 14.0, 2.05
    slope_ = [(1.0, 0.0), (0.62, 0.36), (0.3, 0.92), (0.0, 1.72)]  # de fora para o meio: (parte da largura, altura)
    top = [(xf * u, eave + 0.24 + v) for u, v in slope_]
    outline = top + [(-x, y) for x, y in top[-2::-1]] + [(-xf, eave), (xf, eave)]
    loft(m, "Telhado", tile, [[(MID + x, y + lift(z), z) for x, y in outline] for z in zs])
    step = 1.16
    for k in range(-6, 7):
        z = step * k
        for s in SIDES:
            m.add("Telha", tile, shape_strip, lp.place((MID, lift(z), z)), points=[(s * (x + (0.1 if u == 0 else 0)), y - 0.03) for u, (x, y) in enumerate(top)], r=0.26)
            disc(m, "Telha", gold, 0.33, (MID + s * (xf + 0.13), top[0][1] + 0.06 + lift(z), z), "X" if s > 0 else "-X", segments=8, **METAL)
    ry = eave + 0.24 + 1.72
    loft(m, "Telhado", tile, [[(MID + x, ry + y + lift(z), z) for x, y in ((0.36, -0.1), (0.3, 0.42), (-0.3, 0.42), (-0.36, -0.1))] for z in zs])
    loft(m, "Cumeeira", gold, [[(MID + x, ry + y + lift(z), z) for x, y in ((0.4, 0.4), (0.24, 0.62), (-0.24, 0.62), (-0.4, 0.4))] for z in zs], **METAL)
    for s in SIDES:
        z = s * HALF
        gable = [(x * 1.06, y + 0.16 + lift(z)) for x, y in top] + [(-x * 1.06, y + 0.16 + lift(z)) for x, y in top[-2::-1]]
        gable += [(-x * 0.98, y - 0.36 + lift(z)) for x, y in top] + [(x * 0.98, y - 0.36 + lift(z)) for x, y in top[-2::-1]]
        m.prism("Cumeeira", gold, gable, 0.34, pos=(MID, 0, z), plane="XY", **METAL)
        flame(m, "Cumeeira", gold, [(MID, ry + lift(z) - 0.2, z - s * 0.9), (MID, ry + lift(z) + 0.62, z - s * 0.1), (MID, ry + lift(z) + 0.98, z + s * 0.72)], 0.5, 0.5, up=(1, 0, 0), shape=((0.0, 0.9), (0.3, 1.0), (0.7, 0.55), (1.0, 0.0)), n=2, **METAL)
    # os caibros debaixo do beiral
    for k in range(-6, 7):
        z = step * (k + 0.5) if k < 6 else None
        if z is not None:
            m.box("Caibro", red, (1.2, 0.2, 0.3), (MID + 1.42, eave - 0.1 + lift(z), z))

    # as lanternas de papel nas pontas do telhado: o vidro fosco, a lâmpada acesa dentro, os aros e o pingente
    for s, label in ((1, "LanternaE"), (-1, "LanternaD")):
        q = Sub(m, (MID, 0, s * 6.75), label=label)
        q.cylinder("L", black, 3.0, 0.07, pos=(0, 10.9, 0), segments=4)
        q.lathe("L", black, [(0.66, 10.58), (0.78, 10.76), (0.66, 11.02), (0.12, 11.3)], segments=8)
        q.lathe("L", paper, [(0.6, 7.98), (1.04, 8.5), (1.18, 9.35), (1.04, 10.2), (0.62, 10.7)], segments=10, **GLASS)
        for y, r in ((8.5, 1.04), (9.35, 1.18), (10.2, 1.04)):
            q.add("L", red, shape_band, lp.place((0, y, 0)), profile=[(r - 0.03, -0.09), (r + 0.07, 0.0), (r - 0.03, 0.09)], segments=10)
        q.lathe("L", black, [(0.0, 7.36), (0.62, 7.56), (0.78, 7.8), (0.6, 8.06)], segments=8)
        q.sphere("L", lamp, 0.66, pos=(0, 9.3, 0), scale=(1, 1.25, 1), segments=8, rings=4, **NEON)
        q.lathe("L", red, [(0.0, 6.3), (0.26, 6.3), (0.1, 7.46)], segments=5)

    # as espadas cruzadas na frente do telhado, presas pelo brasão da flor
    at = (0.0, 12.6)
    for s, x in ((1, -2.72), (-1, -3.14)):
        katana(m, at, 38, 9.9, s, steel, white, gold, tile, white, x)
    crest = seated(m, (-2.62, at[1], 0), (1, 0, 0))
    crest.lathe("Brasao", gold, [(1.2, -0.6), (1.42, -0.2), (1.42, 0.1), (1.24, 0.24), (1.12, 0.08)], rot=(0, 0, -90), segments=18, **METAL)
    blossom(m, white, (-2.5, at[1], 0), (1, 0, 0), 1.02, gold, "Brasao", deep=0.1, high=0.24, **METAL)
    disc(m, "Brasao", red, 1.2, (-2.53, at[1], 0), "X", segments=18)
    m.box("Vulto", black, (0.9, 1.0, 1.0), (-3.4, at[1] - 0.1, 0))

    # os corrimãos: o guarda-corpo da ponte
    path = [(4.55, 2.32), (3.4, 2.62), (1.6, 3.2), (-0.6, 3.95), (-2.8, 4.75), (-5.0, 5.6)]
    high, way = e.rails(red, line=path, r=0.42, segments=9)
    for s in SIDES:
        z = s * RAIL
        m.tube("Travessa", red, curve([(x, y - 1.35 - 0.08 * k, z) for k, (x, y) in enumerate(path)], n=1), 0.2, segments=6, cap_rings=1)
        for x in (1.9, -0.55, -3.0):
            m.cylinder("Poste", black, high(x) - 0.6, 0.27, pos=(x, 0.6 + (high(x) - 0.6) / 2, z), segments=8)
            band(m, "Argola", gold, (x, high(x), z), way(x), 0.42, 0.5, thick=0.15, segments=9, kind="round", **METAL)
        # o poste da ponta, com a cebola de ouro
        x = 4.56
        m.lathe("Braco", black, [(0.62, 0.0), (0.62, 0.5), (0.46, 0.62), (0.46, 2.72), (0.4, 2.8)], pos=(x, 0, z), segments=12)
        for y in (0.74, 2.3):
            hoop(m, "Argola", gold, (x, y, z), 0.46, 0.26, thick=0.1, segments=10, **METAL)
        m.lathe("Cebola", gold, [(0.54, 2.72), (0.54, 2.9), (0.3, 3.02), (0.5, 3.34), (0.48, 3.62), (0.24, 3.94), (0.0, 4.3)], pos=(x, 0, z), segments=12, **METAL)

    # as costas, para a praça: a caixa de laca com a moldura de ouro, as bainhas cruzadas e o brasão
    out = e.back(black, red, high=6.6)
    for s in SIDES:
        a = math.radians(40)
        p = lambda t, x: (x, 3.75 + t * math.cos(a), s * (t * math.sin(a) + 0.02 * t * t))  # noqa: E731
        x = out - 0.24 - (0.26 if s > 0 else 0.0)
        pts = [p(t, x) for t in (-4.0, -2.0, 0.0, 2.0, 4.0)]
        m.tube("Costas", tile, pts, [0.3, 0.34, 0.36, 0.38, 0.38], segments=8, cap_rings=1)
        for t in (-3.8, 1.9, 3.9):
            q = lp.Vector(p(t + 0.1, x)) - lp.Vector(p(t - 0.1, x))
            band(m, "Argola", gold, p(t, x), tuple(q), 0.36, 0.5, thick=0.13, segments=8, kind="round", **METAL)
    back = seated(m, (out - 0.88, 3.75, 0), (-1, 0, 0))
    back.lathe("Costas", gold, [(1.4, -0.8), (1.62, -0.1), (1.62, 0.12), (1.44, 0.26), (1.3, 0.1)], rot=(0, 0, -90), segments=18, **METAL)
    disc(m, "Costas", tile, 1.4, (out - 0.99, 3.75, 0), "-X", segments=18)
    blossom(m, white, (out - 1.02, 3.75, 0), (-1, 0, 0), 1.18, gold, "Costas", deep=0.1, high=0.24, **METAL)

    # as flores de cerejeira que caíram
    rnd = lp.random.Random(11)
    for s in SIDES:
        for x, y, z, r in ((3.0, 0.93, 3.6, 0.3), (2.1, 0.93, 3.05, 0.24), (0.7, 0.93, 3.75, 0.32), (-1.9, 0.93, 3.62, 0.3), (-3.6, 0.93, 3.9, 0.34), (-3.9, 0.93, 3.1, 0.26)):
            blossom(m, pink, (x, y, s * z), (rnd.uniform(-0.2, 0.2), 1, rnd.uniform(-0.2, 0.2)), r, white, spin=rnd.uniform(0, 72))
    return e.done()


ALL = {11: samurai}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
