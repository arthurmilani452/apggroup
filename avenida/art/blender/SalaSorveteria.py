"""A Sorveteria (GELA COCO) por dentro: a sala é uma taça de sorvete. O quadro está no SalasPincel.py.

  SalaSorveteria    paredes em ondas de creme com a calda rosa escorrendo do teto, granulado, o lambri de casquinha, o piso xadrez de cantos
                    redondos, as lâmpadas de casquinha, a taça gigante na parede do fundo, os banquinhos de picolé mordido e o freezer com o
                    pinguim cochilando dentro (só a cabeça de fora)
  MesaoSorveteria   o balcão: uma barca de sorvete com as cubas coloridas e o vidro curvo; o meio do tampo é livre (o caixa registrador)
  VivoSorveteria    a casquinha mista que gira embaixo do bico da máquina (a Espiral); a máquina parada é da sala

Rodar: python3 avenida/art/blender/build_all.py SalaSorveteria"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
from SalasPincel import (  # noqa: E402
    ALIVE_TRIS, C, COUNTER_TRIS, GLASS, METAL, MITRE, NEON, ROOM_TRIS, SPAN, TURN, X, Z0, Z1, around, boat, ccw, drape, frame, grains, grid, helix,
    inset, level, loft, lump, model, oval, puff, rail, rect, soft, spread, turned, wall)

# cada cor da sala é uma peça a mais para o celular desenhar: são 20, contando a Pivot
CREAM, CREAM_D, MILK = C("FFD6B4"), C("F6B292"), C("FFF0D2")  # a sombra da sala é azulada: um creme mais claro vira cinza no canto
SYRUP, BLUSH = C("FF7FA6"), C("FFB4BC")
WAFFLE, WAFFLE_L, WAFFLE_D = C("EDAE5A"), C("FFD08A"), C("C97F37")
TEAL, TEAL_D, MINT = C("2FC9BB"), C("1E9C93"), C("A5EBDD")
CHOC, SUN, RED, WHITE, STEEL = C("7B4227"), C("FFD65C"), C("FF4F57"), C("FFFDF6"), C("D5DEEA")
NAVY, INK, CLEAR = C("46589A"), C("25284A"), C("CFF3FF")
WARM = C("E0A562")  # a bola acesa da lâmpada


# ------------------------------------------------------------------------------------------------- a sala
def flutes(k):
    """As paredes em ondas: gomos de creme, como o vidro de uma taça, com o fundo do gomo mais escuro."""
    for side, n in (("fundo", 11), ("esquerda", 9), ("direita", 9)):
        a, b = SPAN[side]
        p = (b - a) / n
        line = [(a + p * (i + 0.5 - 0.5 * math.cos(math.pi * s / 6)), 0.05 + 0.62 * math.sin(math.pi * s / 6)) for i in range(n) for s in range(6)]
        line.append((b, 0.05))
        if side == "fundo":  # atrás da máquina de casquinha a parede é lisa: a casquinha gira a um palmo dela
            line = [(x, min(z, 0.12) if abs(x + MACHINE[0] + 0.1) < 1.75 else z) for x, z in line]
        grid(wall(k, side), "Onda", CREAM, [[(x, y, z) for x, z in line] for y in (3.2, 10.9)], colors=(CREAM_D, CREAM, CREAM, CREAM, CREAM, CREAM_D))


HIDDEN = {"fundo": (7.2, 14.8), "esquerda": (14.6, 19.6), "direita": (99, 99)}  # atrás dos freezers não se vê a parede


def wafer(k, step=1.8):
    """O lambri de casquinha: a chapa, as nervuras em xis, a beirada redonda e o rodapé de chocolate."""
    low, high = (0.4, 0.2), (3.1, 0.46)
    for side in ("fundo", "esquerda", "direita"):
        a, b = SPAN[side]
        q = wall(k, side)
        rail(q, "Casquinha", WAFFLE_D, a, b, [low, high], MITRE[side])
        loops = []
        reach = 1.9  # quanto a nervura anda de lado enquanto sobe
        at = lambda x, t: (x, low[0] + (high[0] - low[0]) * t, low[1] + (high[1] - low[1]) * t)
        n = int((b - a + reach) / step) + 1
        for way in (1, -1):
            for i in range(-1, n + 1):
                x0 = a + i * step if way > 0 else a + i * step + reach
                x1 = x0 + way * reach
                t0, t1 = 0.0, 1.0
                for lim, s in ((a + 0.13, 1), (b - 0.13, -1)):  # apara nas pontas da parede
                    d0, d1 = (x0 - lim) * s, (x1 - lim) * s
                    if d0 < 0 and d1 < 0:
                        t0 = t1 = 0
                    elif d0 < 0:
                        t0 = max(t0, d0 / (d0 - d1))
                    elif d1 < 0:
                        t1 = min(t1, d0 / (d0 - d1))
                if t1 - t0 < 0.08 or HIDDEN[side][0] < min(x0, x1) and max(x0, x1) < HIDDEN[side][1]:
                    continue
                p, c = at(x0 + (x1 - x0) * t0, t0), at(x0 + (x1 - x0) * t1, t1)
                size = math.hypot(c[0] - p[0], c[1] - p[1])
                nx, ny = -(c[1] - p[1]) / size * 0.15, (c[0] - p[0]) / size * 0.15
                left = [(o[0] + nx, o[1] + ny, o[2] - 0.02) for o in (p, c)]
                right = [(o[0] - nx, o[1] - ny, o[2] - 0.02) for o in (p, c)]
                crest = [(o[0], o[1], o[2] + 0.15) for o in (p, c)]
                loops += [[right[0], right[1], crest[1], crest[0]], [crest[0], crest[1], left[1], left[0]]]
        q.faces("Casquinha", WAFFLE, loops)
    around(k, "Casquinha", WAFFLE_L, [(2.9, 0.4), (2.98, 0.72), (3.25, 0.86), (3.5, 0.72), (3.56, 0.3)])
    around(k, "Rodape", CHOC, [(0.0, 0.62), (0.32, 0.6), (0.52, 0.44), (0.56, 0.1)])


DRIPS = {  # (meio, meia largura, y da ponta), da esquerda para a direita de quem olha a parede
    "fundo": [(-13.9, 0.78, 6.9), (-10.0, 0.6, 8.5), (-6.4, 0.72, 7.5), (6.3, 0.62, 8.4), (9.9, 0.84, 6.7), (14.0, 0.62, 8.3)],
    "esquerda": [(3.6, 0.64, 8.3), (8.2, 0.86, 6.9), (13.4, 0.64, 8.5), (18.6, 0.84, 7.1), (23.6, 0.66, 8.2)],
    "direita": [(-23.6, 0.66, 8.3), (-18.8, 0.86, 6.9), (-13.6, 0.64, 8.5), (-8.4, 0.84, 7.0), (-3.5, 0.66, 8.2)],
}
CREST, FRONT = 10.0, 0.92


def syrup(k):
    """A calda rosa: uma camada grossa que desce do teto em gotas gordas, com a curva para o teto e o granulado por cima."""
    for side, drips in DRIPS.items():
        a, b = SPAN[side]
        q = wall(k, side)
        drape(q, "Calda", SYRUP, drips, a, b, CREST, 11.45, 0.28, FRONT)
        spots = [(cx + s * w * 0.15, tip + 0.95 + w) for (cx, w, tip), s in zip(drips, (1, -1) * 4) if tip < 8]
        spots += spread(int((b - a) * 0.13), (a + 1.6, b - 1.6, 10.55, 11.0), 2.2, 7 + len(side))
        grains(q, "Granulado", (TEAL, SUN, WHITE), [(x, y, FRONT) for x, y in spots], size=(0.84, 0.27), height=0.2, seed=len(side))
    around(k, "Calda", SYRUP, [(11.3, FRONT), (11.62, FRONT + 0.16), (11.84, FRONT + 0.5), (11.93, FRONT + 1.1)])


def lobed(r, waves, height, n, twist=0.0):
    """A volta de raio r em ondas: n pontos (x, y)."""
    return [(r * (1 + height * math.cos(waves * TURN * i / n)) * math.cos(TURN * i / n + twist),
             r * (1 + height * math.cos(waves * TURN * i / n)) * math.sin(TURN * i / n + twist)) for i in range(n)]


def ceiling(k):
    """O teto: a calda, a flor de morango e, no meio, a roseta de chantilly em caracol com a cereja na ponta."""
    k.faces("Calda", SYRUP, [[(-X, 11.93, Z0), (X, 11.93, Z0), (X, 11.93, Z1), (-X, 11.93, Z1)]])
    cx, cz = 0.0, 12.6
    down = k.at((cx, 11.93, cz), (90, 0, 0))  # x = x, y = z da sala, +z para baixo
    n = 36
    petal, core = lobed(10.4, 12, 0.072, n), lobed(4.0, 0, 0, 12)
    small = inset(petal, 0.6)
    loops = [[(*petal[i], 0.0), (*petal[(i + 1) % n], 0.0), (*small[(i + 1) % n], 0.36), (*small[i], 0.36)] for i in range(n)]
    loops += [[(*small[(3 * i + j) % n], 0.36) for j in range(4)] + [(*core[(i + 1) % 12], 0.5), (*core[i], 0.5)] for i in range(12)]
    down.faces("Flor", BLUSH, loops)
    waves, n = 8, 32
    rows = [[(x, y, z + amp * math.cos(waves * TURN * i / n)) for i, (x, y) in enumerate(lobed(r, waves, 0.1, n, twist))]
            for r, z, amp, twist in ((6.5, 0.3, 0.0, 0.0), (6.3, 0.7, 0.1, 0.05), (5.5, 1.05, 0.22, 0.14), (4.2, 1.3, 0.28, 0.3), (2.5, 1.45, 0.26, 0.58),
                                     (1.1, 1.5, 0.16, 0.95))]
    grid(down, "Chantilly", CREAM, rows + [[(0.0, 0.0, 1.55)] * n], closed=True, colors=(CREAM, CREAM, CREAM_D, CREAM_D))
    k.ball("Cereja", RED, 1.0, pos=(cx, 10.0, cz), scale=(1, 0.94, 1), seg=10, rings=6)
    k.blob("Brilho", WHITE, 0.25, pos=(cx + 0.42, 10.4, cz - 0.74), scale=(1, 1, 0.5), rot=(40, 0, 0), sub=1)


UNDER = [(-3.9, 3.9, 13.7, 16.4), (-14.9, -7.1, 24.0, 27), (14.7, 17, 14.2, 19.9), (3.7, 6.7, 24.6, 27), (-11.6, -9.4, 8.4, 10.6), (9.4, 11.6, 8.4, 10.6),
         (-1.1, 1.1, 19.4, 21.6), (-2.7, 2.7, 5.0, 9.4)]  # (x0, x1, z0, z1): o ladrilho que fica todo embaixo de alguma coisa não precisa existir


def floor(k):
    """O xadrez creme e rosa de cantos redondos, com o rejunte à vista, e na entrada o tapete de biscoito."""
    k.flat("Rejunte", CREAM_D, [(-X, Z0), (X, Z0), (X, Z1), (-X, Z1)], y=0.02)
    nx, nz = 11, 9
    w, d = 2 * X / nx, (Z1 - Z0) / nz
    for i in range(nx):
        for j in range(nz):
            x, z = -X + w * (i + 0.5), Z0 + d * (j + 0.5)
            if any(a < x - w / 2 and x + w / 2 < b and c < z - d / 2 and z + d / 2 < e for a, b, c, e in UNDER):
                continue
            k.flat("Ladrilho", SYRUP if (i + j) % 2 else CREAM, soft(rect(w - 0.12, d - 0.12, x, z), 0.38, 1), y=0.07)
    # o biscoito: a beira em ondas, a bolacha e os furinhos
    n, R = 40, 3.4
    edge = lambda r, a: (r * (1 + 0.035 * math.cos(10 * a)) * math.cos(a), 7.2 + r * (1 + 0.035 * math.cos(10 * a)) * math.sin(a))
    k.flat("Biscoito", WAFFLE_D, [edge(R, TURN * i / n) for i in range(n)], y=0.1)
    k.flat("Biscoito", WAFFLE_L, oval(R * 0.86, R * 0.86, 20, 0, 7.2), y=0.13)
    k.flat("Biscoito", WAFFLE, oval(R * 0.6, R * 0.6, 16, 0, 7.2), y=0.15)
    for i in range(10):
        a = TURN * i / 10
        k.flat("Biscoito", WAFFLE_D, oval(0.18, 0.18, 5, R * 0.73 * math.cos(a), 7.2 + R * 0.73 * math.sin(a)), y=0.15)


def cone_lamp(k, x, z, drop=1.5):
    """A lâmpada: uma casquinha de ponta-cabeça no fio, com a bola de sorvete acesa."""
    q = k.at((x, 11.9, z))
    q.wire("Fio", CHOC, [(0, 0, 0), (0, -drop + 0.1, 0)], 0.07, seg=4)
    y = -drop - 2.3
    seg, rows = 8, [(1.12, y), (0.78, y + 0.8), (0.42, y + 1.6), (0, y + 2.35)]
    for a, b, t in zip(rows, rows[1:], range(3)):  # os losangos da casquinha em dois tons
        turned(q, "Lampada", WAFFLE, [a, b], seg=seg, rot=(0, 22.5 * t, 0), colors=(WAFFLE, WAFFLE_D))
    turned(q, "Lampada", WAFFLE_L, [(1.0, y - 0.14), (1.28, y - 0.02), (1.1, y + 0.3)], seg=10)
    turned(q, "Luz", WARM, [(0, y - 0.95), (0.7, y - 0.72), (1.02, y - 0.1)], seg=10, mat=NEON)


def sundae(k):
    """A taça gigante no meio da parede do fundo: a calda do teto cai nela. Da porta, a cereja do teto fica acima dela."""
    q = wall(k, "fundo")
    z = 0.5
    half = dict(pos=(0, 0, z), a0=math.pi, a1=TURN)  # a metade que olha para a sala
    turned(q, "Taca", MINT, [(0.5, 3.4), (0.45, 4.2), (1.9, 5.0), (2.7, 6.0), (2.95, 7.1)], scale=(1, 1, 0.3), seg=12, **half)
    turned(q, "Taca", TEAL, [(2.95, 7.0), (3.16, 7.18), (2.95, 7.44)], scale=(1, 1, 0.36), seg=12, **half)
    for x, y, r, c in ((-1.45, 7.9, 1.55, WAFFLE_D), (1.45, 7.9, 1.55, WAFFLE_L)):
        q.dome("Bola", c, r, 0.95, pos=(x, y, z - 0.1), rot=(90, 0, 0), seg=12, rings=2)
    q.dome("Bola", BLUSH, 1.75, 1.12, pos=(0, 9.0, z - 0.1), rot=(90, 0, 0), seg=12, rings=3)
    # a calda que cai do teto e se abre em cima da bola
    cap = [(-2.5, 12.0), (-1.7, 11.5), (-1.15, 10.75), (-1.75, 10.0), (-1.9, 9.1), (-1.45, 8.75), (-1.0, 8.95), (-0.72, 8.2), (-0.25, 8.05), (0.1, 8.6),
           (0.55, 8.75), (0.9, 8.3), (1.45, 8.35), (1.88, 9.1), (1.7, 10.0), (1.15, 10.75), (1.7, 11.5), (2.5, 12.0)]
    puff(q, "Calda", SYRUP, cap, 0.6, 1.66, 0.46, steps=2, skip=lambda p, r: p[1] + r[1] > 23.9)
    for s, c in ((-1, WAFFLE), (1, WAFFLE_L)):  # os canudinhos de biscoito
        q.at((s * 2.35, 9.2, z), (0, 0, -s * 24)).cyl("Canudo", c, 3.2, 0.32, seg=7)


def popsicle(k, x, coat, core, side):
    """O banquinho: o encosto é um picolé mordido, o assento uma almofada redonda e o pé uma casquinha."""
    q = wall(k, "direita").at((x, 0, 0.98), (0, 26, 0))  # tudo a menos de 2,6 da parede
    w, top = 1.25, 6.45

    def shape(bite):  # o contorno com a mordida no canto de cima: três dentadas em volta de (w, top)
        pts = [(-w + 0.3, 2.45), (w - 0.3, 2.45), (w, 2.75)]
        for g, deep in ((270, 0.0), (260, 0.2), (246, 0.2), (238, 0.0), (228, 0.2), (214, 0.2), (206, 0.0), (196, 0.2), (184, 0.2), (174, 0.0)):
            r = bite + deep
            pts.append((min(w, w + r * math.cos(math.radians(g))), min(top - 0.02, top - 0.12 + r * math.sin(math.radians(g)))))
        return [(side * u, v) for u, v in pts + [(-0.55, top), (-0.95, top - 0.2), (-w, top - 0.62), (-w, 2.75)]]
    puff(q, "Picole", core, shape(0.95), -0.4, -0.08, 0.12)
    puff(q, "Picole", coat, shape(1.28), -0.3, 0.14, 0.22)
    for u in (-0.52, 0.52):  # os dois gomos do picolé
        lump(q, "Picole", coat, u - 0.27, u + 0.27, 2.85, 4.75, 0.12, 0.3, 0.16)
    q.box("Palito", WAFFLE_L, (0.6, 2.7, 0.22), pos=(0, 1.35, -0.12))
    turned(q, "Banco", WAFFLE_D, [(0.66, 0.0), (0.22, 0.4), (0.78, 1.95)], pos=(0, 0, 0.7), seg=8)
    turned(q, "Banco", BLUSH, [(0.7, 1.84), (1.0, 1.98), (1.0, 2.3), (0.78, 2.5), (0, 2.56)], pos=(0, 0, 0.7), seg=10)


def penguin(k):
    """O freezer da parede da esquerda, com a tampa de correr aberta e o pinguim cochilando lá dentro."""
    q = wall(k, "esquerda").at((17.1, 0, 0))
    q.box("Freezer", CHOC, (5.4, 0.5, 1.9), pos=(0, 0.25, 1.2))
    body = lambda g, y: level([(u, v + 1.35) for u, v in soft(rect(6.0 + g, 2.4 + g), 0.45, 2)], y)
    loft(q, "Freezer", WHITE, [body(-0.3, 0.36), body(0, 0.6), body(0, 3.2)])
    for u, c in ((-1.9, SYRUP), (0.0, SUN), (1.9, TEAL)):  # os picolés pintados na frente
        q.at((u, 0, 2.55)).decal("Picole", c, soft([(-0.42, 1.35), (0.42, 1.35), (0.42, 2.75), (-0.42, 2.75)], 0.4, 2), z=0.02)
        q.at((u, 0, 2.55)).decal("Palito", WAFFLE_L, rect(0.2, 0.5, 0, 1.1), z=0.02)
    # a beira de cima e o gelo lá dentro
    flat = q.at((0, 3.2, 1.35), (-90, 0, 0))
    frame(flat, "Beira", TEAL, soft(rect(6.1, 2.5), 0.5, 1), soft(rect(5.1, 1.6), 0.3, 1), 0.0, 0.32, back=0.0)
    flat.decal("Gelo", MINT, rect(5.0, 1.5), z=0.03)
    for x, z, r, s in ((0.1, 0.45, 0.44, 1), (2.15, 0.2, 0.46, 3)):
        q.blob("Neve", WHITE, r, pos=(x, 3.36, 1.35 + z), scale=(1.25, 0.7, 1), sub=1, lumps=0.1, seed=s)
    # a tampa de correr, do lado do pinguim: vidro com moldura e os picolés embaixo
    lid = q.at((-1.55, 3.5, 1.35), (-90, 0, 0))
    frame(lid, "Tampa", WHITE, rect(2.7, 2.1), rect(2.1, 1.5), 0.0, 0.16)
    lid.decal("Vidro", CLEAR, rect(2.2, 1.6), z=0.04, mat=GLASS)
    for i, c in enumerate((SYRUP, SUN, TEAL)):
        lump(q.at((-2.2 + 0.65 * i, 3.24, 1.35), (-90, 0, 12 - 10 * i)), "Picole", c, -0.26, 0.26, -0.6, 0.6, 0.0, 0.18, 0.1)
    # o pinguim, com a máscara, o gorro de dormir e a bolha de sono
    p = q.at((1.1, 4.2, 1.5), (4, -34, -11), 1.16)
    p.ball("Pinguim", NAVY, 1.0, scale=(1, 1, 0.94), seg=10, rings=7)
    p.dome("Carinha", WHITE, 0.74, 0.34, pos=(0, -0.2, 0.7), rot=(90, 0, 0), seg=12, rings=2)
    grid(p, "Mascara", INK, [[(1.06 * math.sin(a) * c, y, 1.06 * math.cos(a) * c) for a in (math.radians(-75 + 25 * i) for i in range(7))]
                             for y, c in ((0.02, 1.0), (0.24, 1.0), (0.46, 0.93))])
    for s in (-1, 1):  # os olhos fechados e as asinhas na beirada
        p.wire("Olho", WHITE, [(s * 0.7, 0.2, 0.84), (s * 0.54, 0.1, 0.96), (s * 0.34, 0.14, 1.05), (s * 0.2, 0.3, 1.06)], 0.055, seg=3)
        q.ball("Pinguim", NAVY, 0.42, pos=(1.1 + s * 1.15, 3.62, 2.4), scale=(0.8, 0.42, 1.2), rot=(24, s * 14, 0), seg=7, rings=4)
    p.cyl("Bico", SUN, 0.5, 0.24, pos=(0, -0.12, 1.16), axis="Z", r2=0.06, seg=6)
    p.tube("Touca", BLUSH, [(0, 0.66, -0.05), (0.04, 1.15, -0.1), (0.42, 1.5, -0.08), (1.1, 1.3, 0.1)], [0.86, 0.58, 0.36, 0.14], seg=8)
    p.torus("Touca", SYRUP, 0.84, 0.19, pos=(0, 0.6, -0.04), seg=9, tseg=3)
    p.blob("Touca", WHITE, 0.3, pos=(1.24, 1.12, 0.14), sub=1)
    p.ball("Vidro", CLEAR, 0.34, pos=(-0.42, -0.18, 1.38), seg=7, rings=4, mat=GLASS)


MACHINE = (5.2, 1.6)  # a máquina de casquinha: o x dela e quanto o bico sai da parede do fundo


def machine(k):
    """A máquina de casquinha, à esquerda do pedestal do fundo; a casquinha que gira embaixo do bico é o VivoSorveteria."""
    q = wall(k, "fundo").at((-MACHINE[0], 0, 0))
    q.box("Maquina", TEAL, (3.3, 2.2, 2.5), pos=(0, 1.1, 1.3), r=0.3)
    q.box("Maquina", TEAL_D, (2.7, 5.4, 0.3), pos=(0, 4.7, 0.2))
    q.box("Maquina", TEAL, (3.4, 2.1, 2.45), pos=(0, 8.05, 1.25), r=0.5)
    q.dome("Maquina", SYRUP, 1.2, 0.66, pos=(0, 9.05, 1.2), seg=10, rings=2)
    puff(q, "Painel", CREAM, soft(rect(2.6, 1.25, 0, 8.1), 0.35, 1), 2.44, 2.58, 0.1)
    for i, c in enumerate((SYRUP, SUN, CHOC)):
        q.dome("Botao", c, 0.27, 0.12, pos=(-0.8 + 0.8 * i, 8.1, 2.57), rot=(90, 0, 0), seg=7, rings=1)
    turned(q, "Bico", STEEL, [(0.3, 6.45), (0.56, 6.75), (0.56, 7.1)], pos=(0, 0, MACHINE[1]), seg=8, mat=METAL)
    q.tube("Alavanca", STEEL, [(1.1, 7.2, 2.2), (1.1, 6.7, 2.45), (1.1, 6.1, 2.4)], 0.08, seg=4, mat=METAL)
    q.blob("Alavanca", RED, 0.24, pos=(1.1, 6.0, 2.34), sub=1)
    turned(q, "Copo", TEAL_D, [(0.66, 2.15), (0.48, 2.45), (0.66, 3.1)], pos=(0, 0, MACHINE[1]), seg=9)


def front(k):
    """O lado de dentro da parede da porta: o creme, o lambri embaixo das vitrines, as molduras e a calda em cima."""
    q = wall(k, "frente")
    def flat(label, color, *boxes):
        q.faces(label, color, [[(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)] for a, b, y0, y1, z in boxes])
    flat("Onda", CREAM, (-X, X, 9.9, 12, 0.05), (-6.6, -5.0, 0, 10, 0.05), (5.0, 6.6, 0, 10, 0.05), (-X, -16.4, 3, 10, 0.05), (16.4, X, 3, 10, 0.05))
    flat("Casquinha", WAFFLE, (-X, -5.6, 0.5, 3.1, 0.1), (5.6, X, 0.5, 3.1, 0.1))
    for s in (-1, 1):
        a, b = sorted((s * 5.6, s * X))
        rail(q, "Casquinha", WAFFLE_L, a, b, [(2.62, 0.1), (2.7, 0.62), (2.95, 0.76), (3.1, 0.6), (3.12, 0.0)])
        rail(q, "Rodape", CHOC, a, b, [(0.0, 0.42), (0.36, 0.4), (0.54, 0.1)])
        frame(q, "Batente", SYRUP, soft(rect(11.1, 8.2, s * 11.5, 6.55), 0.7, 2), soft(rect(9.9, 6.9, s * 11.5, 6.5), 0.5, 2), 0.05, 0.5, back=0.0)
    drape(q, "Calda", SYRUP, [(-11.4, 0.55, 9.3), (-5.75, 0.38, 7.4), (5.75, 0.38, 7.1), (11.6, 0.55, 9.4)], -X, X, 10.6, 12.0, 0.1, 0.62, 0.26)


def room():
    m, k = model("SalaSorveteria", ROOM_TRIS)
    flutes(k)
    wafer(k)
    syrup(k)
    ceiling(k)
    floor(k)
    for x in (-12.2, 12.2):  # perto das paredes: no meio da sala nada pode ficar na frente da câmera de quem anda
        cone_lamp(k, x, 14.6)
    sundae(k)
    for x, coat, core, side in ((-14.4, SYRUP, CREAM, 1), (-17.7, TEAL, CREAM, -1), (-21.0, CHOC, BLUSH, 1)):
        popsicle(k, x, coat, core, side)
    penguin(k)
    machine(k)
    front(k)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o balcão
def scoop(k, label, color, r, pos, seed, seg=9):
    """Uma bola de sorvete: a saia torta embaixo e a bola redonda em cima."""
    rng = random.Random(seed)
    skirt = [1 + rng.uniform(-0.08, 0.08) for _ in range(seg)]
    turned(k, label, color, [(r * 1.2, 0.0), (r * 1.18, r * 0.24), (r * 0.98, r * 0.4), (r * 0.88, r * 0.82), (r * 0.52, r * 1.16), (0, r * 1.3)], pos=pos,
           rot=(0, rng.uniform(0, 40), 0), seg=seg, wave=lambda i, j: skirt[i] if j < 2 else 1)


BOAT_Z = 14.87  # o meio da barca: ela vai de z = 13 a 16,75


def ribbed(length, depth, d, y, n=36):
    """A barca na altura y, em gomos: o primeiro ponto de cada três fica d mais para dentro."""
    pts = ccw(boat(length, depth, n, z=BOAT_Z))
    out = inset(pts, -d)
    return [(x, y, z) for x, z in [out[i] if i % 3 else pts[i] for i in range(n)][::-1]]


def belly(x, y, z):
    """Leva a calda para a frente curva da barca (z para fora dela)."""
    side = max(0.0, 1 - (abs(x) / 5.4) ** 2.6) ** (1 / 2.6)
    return x, y, (1.53 + 0.07 * y) * side + z


def counter():
    m, k = model("MesaoSorveteria", COUNTER_TRIS)
    loft(k, "Pe", TEAL, [level(boat(4.5, 1.54, 24, z=BOAT_Z), 0.0), level(boat(4.3, 1.44, 24, z=BOAT_Z), 0.4)])
    loft(k, "Barca", MILK, [ribbed(*row) for row in ((4.2, 1.33, 0.05, 0.34), (4.7, 1.41, 0.26, 1.2), (5.02, 1.51, 0.26, 2.2), (5.24, 1.67, 0.05, 2.9))],
         colors=(MILK, MILK, C("FFCB8E")))
    loft(k, "Beira", SYRUP, [level(boat(a, b, 28, z=BOAT_Z), y) for a, b, y in ((5.2, 1.67, 2.78), (5.48, 1.87, 2.96), (5.42, 1.83, 3.16), (5.2, 1.65, 3.22))])
    k.flat("Tampo", MILK, boat(5.24, 1.69, 28, z=BOAT_Z), y=3.21)
    # a calda de chocolate que escorre da beira
    drips = [(-3.55, 0.34, 1.35), (-1.85, 0.42, 0.85), (0.0, 0.34, 1.55), (1.8, 0.42, 0.95), (3.5, 0.34, 1.5)]
    drape(k.at((0, 0, BOAT_Z), (0, 180, 0)), "Chocolate", CHOC, drips, -4.9, 4.9, 2.62, 2.95, -0.1, 0.185, 0.17, bend=belly)
    # as cubas: três de cada lado do caixa
    flavors = (SYRUP, C("FFD98A"), TEAL, C("9A5A38"), C("B98AF0"), C("FFB066"))
    for i, (x, z) in enumerate(((2.35, 14.4), (3.95, 14.55), (3.15, 15.7), (-2.35, 14.4), (-3.95, 14.55), (-3.15, 15.7))):
        turned(k, "Cuba", WAFFLE, [(0.78, 3.2), (0.96, 3.52)], pos=(x, 0, z), seg=9)
        scoop(k, "Sorvete", flavors[i], 0.72, (x, 3.4, z), i)
    k.blob("Cereja", RED, 0.24, pos=(2.35, 4.5, 14.4), sub=1)
    for dx, tilt in ((-0.1, 16), (0.22, -14)):  # os biscoitinhos espetados
        k.at((-3.95 + dx, 4.45, 14.7), (0, 0, tilt)).box("Biscoito", WAFFLE_L, (0.2, 0.95, 0.12), r=0)
    for i, (dx, dy, dz) in enumerate(((-0.32, 0.68, -0.42), (0.2, 0.74, -0.4))):
        lump(k.at((-2.35 + dx, 3.42 + dy, 14.4 + dz), (-35, 180, 40 * i)), "Granulado", SUN if i % 2 else WHITE, -0.13, 0.13, -0.05, 0.05, 0.0, 0.07, 0.03)
    # o vidro curvo na frente das cubas, com as duas costelas
    arc = [(13.35, 3.2), (13.22, 3.9), (13.34, 4.5), (13.75, 4.9), (14.35, 5.02)]
    for s in (-1, 1):
        a, b = sorted((s * 1.74, s * 4.75))
        rows = [[(b, y, z), (a, y, z)] for z, y in arc]
        grid(k, "Vidro", C("D8F6FF"), rows, GLASS)
        grid(k, "Vidro", C("D8F6FF"), [r[::-1] for r in rows], GLASS)
        for x in (a, b):
            k.wire("Costela", TEAL, [(x, y, z) for z, y in arc], 0.09, seg=4)
        k.tube("Costela", TEAL, [(a - 0.05, 5.02, 14.37), (b + 0.05, 5.02, 14.37)], 0.11, seg=4)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o que se mexe
def swirl():
    """A casquinha mista: a espiral de creme e a de morango, uma no vão da outra, na casquinha em dois tons."""
    m, k = model("VivoSorveteria", ALIVE_TRIS)
    x, z = MACHINE[0], Z1 - MACHINE[1]
    m.spin("Espiral", (x, 4.0, z), (0, 1, 0))
    q = k.at((x, 0, z))
    for color, start in ((MILK, 0.0), (SYRUP, math.pi)):
        path = helix((0, 0), lambda t: 0.56 * (1 - t) ** 0.8 + 0.04, 4.15, 6.2, 3, 9, start)
        q.tube("Espiral", color, path, [0.42 * (1 - 0.62 * i / (len(path) - 1)) for i in range(len(path))], seg=6)
    turned(q, "Espiral", WAFFLE, [(0.12, 2.3), (0.86, 3.8), (1.0, 3.86), (1.0, 4.16), (0.72, 4.2)], seg=12, colors=(WAFFLE, WAFFLE_D))
    m.pivot()
    return m


def build():
    return [room(), counter(), swirl()]


if __name__ == "__main__":
    lp.run(build)
