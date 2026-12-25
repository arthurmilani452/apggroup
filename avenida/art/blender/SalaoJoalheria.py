"""A Joalheria por dentro, "dentro do porta-joias": o balcão, a bailarina, o piso e o que veste as paredes e o teto.

  BalcaoJoalheria: a caixinha de música gigante, aberta: laca rosa, cantos e pés de ouro, gavetas com puxador de pedra, a bandeja de veludo (o
    solitário num canto, o palquinho da bailarina no outro) e a tampa com espelho atrás do caixa. Na fechadura ficou um grampo de cabelo:
    alguém já tentou. Atrás, a chave de dar corda.
  VivoJoalheria: a pomba bailarina de máscara, na ponta do pé, em cima do palquinho. Gira devagar (rótulo Bailarina): por isso é uma âncora só dela.
  PisoJoalheria: mármore bege com pastilhas e a estrela dourada em volta do tapete e embaixo do lustre.
  SalaoJoalheria: lambri claro, capitonê de veludo com botões de ouro, nichos com o tesouro da casa (procure a coxinha) e a sanca redonda do lustre.

O frame é o da âncora do interior, como no SalaoEletronicos (de onde vêm as ajudas). O que não muda de lugar: o caixa, o tampo livre do lado +x,
onde o ladrão sobe na cena do roubo (TRAY), a frente, até z 24,4, e o vão de trás, de z 31,6 em diante, onde o atendente aparece.

Rodar: python3 avenida/art/blender/build_all.py SalaoJoalheria"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lowpoly as lp  # noqa: E402  (o bpy antes do mathutils)
from CasaDentroA import Kit, ccw, oval, rect, soft  # noqa: E402
from SalaoEletronicos import (COUNTER_TRIS, FLOOR_TRIS, NEON, ROOM_TRIS, at_y, clip, cove, disc, ease, frames, inset, mirror, model, plate,  # noqa: E402
                              rounded, skin, trail)
from mathutils import Vector  # noqa: E402

FABRIC = "Fabric"
rgb = lp.rgb
LIVE_TRIS = 900

# a loja é escura e dourada: esmeralda, ouro e vinho; o porta-joias rosa é a peça clara
ROSE, ROSE_L = rgb(250, 164, 188), rgb(255, 214, 222)  # a laca do porta-joias
WINE, WINE_L = rgb(130, 22, 56), rgb(176, 38, 80)  # o veludo de dentro e o das cortinas
GOLD, GOLD_D, PEARL, MIRROR = rgb(255, 202, 84), rgb(206, 142, 40), rgb(255, 248, 236), rgb(178, 214, 232)
EMERALD, EMERALD_L, EMERALD_D, NIGHT = rgb(28, 94, 68), rgb(44, 132, 92), rgb(18, 64, 50), rgb(18, 50, 54)
GEM, RUBY, DIAMOND, INK, CREAM = rgb(44, 196, 122), rgb(236, 58, 92), rgb(190, 240, 252), rgb(42, 32, 48), rgb(255, 232, 196)
WARM, AMBER = rgb(176, 122, 58), rgb(150, 100, 46)  # a luz da casa, dourada e mansa, só em fio fino; e o lado de dentro da coroa que cobre a lâmpada


# ---------------------------------------------------------------------------
# o balcão: a caixinha de música
# ---------------------------------------------------------------------------
FRONT = 25.0  # a frente do Counter (z)
FACE, BACK, HALF = 0.04, -6.55, 16.2  # a frente da caixa (para fora do Counter), as costas e a meia largura; o relevo da frente vai até 0,58
TRAY = 10.7  # até aqui, dos dois lados do caixa, a borda é baixa e o tampo é liso
LOW, HIGH = 6.32, 7.4  # a altura da borda no meio e nos cantos
FELT = 6.27  # o fundo de veludo da bandeja: logo abaixo do caixa
CORNER = 2.4


def edge(x):
    """A altura da borda da caixa: baixa no meio, alta nos quatro cantos."""
    return LOW + (HIGH - LOW) * ease(0, 1, (abs(x) - TRAY) / 1.9)


def box_plan():
    """O contorno da caixa visto de cima, em (x, -z), com os pontos da curva da borda na frente e atrás."""
    pts = rounded([(-HALF, -FACE, CORNER), (HALF, -FACE, CORNER), (HALF, -BACK, CORNER), (-HALF, -BACK, CORNER)], 23)
    marks = [TRAY + 1.9 * i / 3 for i in range(4)]
    marks = [-x for x in marks[::-1]] + marks
    return pts[:5] + [(x, -FACE) for x in marks] + pts[5:15] + [(-x, -BACK) for x in marks] + pts[15:]


def sideways(plan, side, front):
    """Quanto cada ponto do contorno entra: side nos lados da caixa, front na frente e atrás."""
    return [front + (side - front) * max(0.0, min(1.0, (abs(x) - HALF + CORNER) / CORNER)) for x, _ in plan]


def box_ring(plan, y, side, front):
    """Um anel da caixa: y é a altura (ou o quanto abaixo da borda, até 0); side e front, o quanto para dentro nos lados e na frente."""
    return [(x, y if y > 0 else edge(x) + y, -w) for x, w in inset(plan, sideways(plan, side, front))]


def gem(k, color, r, z0, z1, n=8, label="Pedra", mat=""):
    """Pedra lapidada vista de frente: cada faceta é uma face solta, para a quina ficar viva."""
    out, top = oval(r, r, n, a0=math.pi / n), oval(r * 0.58, r * 0.58, n, a0=math.pi / n)
    for i in range(n):
        j = (i + 1) % n
        k.faces(label, color, [[(*out[i], z0), (*out[j], z0), (*top[j], z1), (*top[i], z1)]], mat)
    k.decal(label, color, top, z1, mat)


def brilliant(k, color, r, h, n=8, label="Diamante"):
    """O brilhante inteiro, de pé: a mesa em cima, a ponta embaixo, na origem."""
    def loop(q, y, a0=0.0):
        return [(q * math.cos(2 * math.pi * i / n + a0), y, -q * math.sin(2 * math.pi * i / n + a0)) for i in range(n)]
    waist, table = loop(r, h * 0.62), loop(r * 0.6, h)
    for i in range(n):
        j = (i + 1) % n
        k.faces(label, color, [[waist[i], waist[j], table[j], table[i]]])
        k.faces(label, color, [[(0, 0, 0), waist[j], waist[i]]])
    k.faces(label, color, [table])


def counter():
    m = model("BalcaoJoalheria", COUNTER_TRIS)
    k = Kit(m)
    f = k.at((0, 0, FRONT), (0, 180, 0))  # de frente para quem entra: x para a direita dele, z para fora
    plan = box_plan()

    def wrap(label, color, rows, mat=""):
        f.faces(label, color, skin([box_ring(plan, *row) for row in rows]), mat)

    # a caixa bombeada, com a moldura de ouro embaixo e a borda de ouro em cima; por dentro, o veludo
    f.box("Veludo", WINE, (28.2, 1.6, 6.1), pos=(0, 0.8, -3.02), mat=FABRIC)
    wrap("Ouro", GOLD, [(0.95, 0.66, -0.07), (1.34, 0.6, -0.07), (1.44, 0.7, 0.0)])
    wrap("Laca", ROSE, [(y, side, 0.0) for y, side in BOMBE])
    wrap("Ouro", GOLD, [(-0.34, 0.38, -0.08), (0.0, 0.42, -0.04), (0.0, 1.0, 0.5)])
    wrap("Veludo", WINE, [(0.0, 1.0, 0.5), (FELT, 1.1, 0.6)], FABRIC)
    f.faces("Veludo", WINE, [box_ring(plan, FELT, 1.1, 0.6)], FABRIC)
    for x in (-14.3, 14.3):
        for z in (-0.5, -6.0):
            f.lathe("Ouro", GOLD, [(0.55, 0.0), (0.98, 0.5), (0.5, 1.05)], pos=(x, 0, z), seg=9)
    corners(f, plan)
    fronts(f)
    tray(f)
    lid(f)
    winding(k.at((0, 0, FRONT - BACK)))
    return m


BOMBE = ((1.44, 0.7), (2.4, 0.2), (3.7, 0.0), (5.2, 0.18), (-0.34, 0.46))  # o perfil da laca nos lados: (altura, quanto entra)


def bombe(y, top):
    """O quanto o lado da caixa entra na altura y, onde a borda fica em top."""
    rows = [(a if a > 0 else top + a, d) for a, d in BOMBE]
    for (ya, a), (yb, b) in zip(rows, rows[1:]):
        if y <= yb:
            return a + (b - a) * max(0.0, (y - ya) / (yb - ya))
    return rows[-1][1]


def corners(f, plan):
    """As cantoneiras: uma folha de ouro em ponta em cima e outra embaixo de cada canto redondo."""
    n = len(plan)
    for first in (0, n // 2 - 5, n // 2, n - 5):
        for top in (True, False):
            low, high = [], []
            for i in range(5):
                x, w = plan[first + i]
                deep = (0.5, 1.2, 1.9, 1.2, 0.5)[i]
                y = edge(x) - 0.3 if top else 1.4
                for out, yy in ((low, y - deep if top else y), (high, y if top else y + deep)):
                    px, pw = inset(plan, [v - 0.07 for v in sideways(plan, bombe(yy, edge(x)), 0.0)])[first + i]
                    out.append((px, yy, -pw))
            f.faces("Ouro", GOLD, [[low[i], low[i + 1], high[i + 1], high[i]] for i in range(4)])


def framed(f, x, y, w, h, r=0.45):
    """Uma frente de gaveta: a moldura de ouro e, por dentro, a placa clara."""
    o = soft(rect(w, h, x, y), r, 2)
    plate(f, "Ouro", GOLD, o, FACE, 0.14, r=0.06)
    plate(f, "Gaveta", ROSE_L, inset(o, 0.2), 0.12, 0.27, r=0.12)
    line = rect(w - 1.04, h - 1.04, x, y)
    trail(f, "Ouro", GOLD, line + line[:1], 0.07, 0.275)


def fronts(f):
    """A frente: duas gavetas de cada lado, com puxador de pedra, e no meio o coração da fechadura."""
    for s in (-1, 1):
        for y in (2.58, 4.72):
            framed(f, 10.2 * s, y, 7.2, 1.92)
            q = f.at((10.2 * s, y, 0.26))
            q.lathe("Ouro", GOLD, [(0.54, 0.0), (0.44, 0.1), (0.0, 0.1)], rot=(90, 0, 0), seg=9)
            gem(q, GEM, 0.4, 0.09, 0.31)
    framed(f, 0.0, 3.65, 11.6, 4.0, r=0.8)
    heart = [(1.95 * math.sin(a) ** 3, 3.72 + 0.122 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)))
             for a in (2 * math.pi * i / 22 for i in range(22))]
    plate(f, "Ouro", GOLD, heart, 0.24, 0.46, r=0.16)
    disc(f, "Fechadura", INK, 0.36, 0, 4.1, 0.465, 12)
    f.decal("Fechadura", INK, [(-0.16, 4.0), (-0.32, 3.0), (0.32, 3.0), (0.16, 4.0)], 0.465)
    # o grampo de cabelo enfiado na fechadura: alguém já tentou
    pin = [(0.1, 0.16), (3.5, 0.24), (3.82, 0.1), (3.82, -0.18), (3.5, -0.32), (3.0, -0.14), (2.5, -0.38), (2.0, -0.12), (1.5, -0.36), (1.0, -0.1), (0.1, -0.1)]
    f.at((0, 4.05, 0.5), (0, 0, -27)).wire("Fechadura", INK, [(x, y, 0) for x, y in pin], 0.08, seg=3)
    # dos dois lados do coração, um arabesco de ouro
    for s in (-1, 1):
        curl = [(2.35, 4.6), (3.0, 4.95), (3.9, 4.9), (4.6, 4.4), (4.75, 3.7), (4.3, 3.2), (3.75, 3.35), (3.7, 3.85), (4.05, 4.0)]
        trail(f, "Ouro", GOLD, [(s * x, y) for x, y in curl], 0.24, 0.265, 0.36)


def tray(f):
    """A bandeja: num canto o solitário gigante e o colar que transbordou; no outro, o palquinho de espelho da bailarina e os anéis no rolinho."""
    f.lathe("Veludo2", WINE_L, [(1.75, 0.0), (1.9, 0.3), (1.5, 0.62), (0.0, 0.55)], pos=(-13.05, FELT, -3.2), seg=11, mat=FABRIC)
    ring = f.at((-13.05, 8.2, -3.2), (0, 16, 0))
    ring.torus("Ouro", GOLD, 1.35, 0.23, rot=(90, 0, 0), seg=15, tseg=4)
    for a in (45, 135, 225, 315):
        ring.at((0, 1.4, 0), (0, a, 0)).box("Ouro", GOLD, (0.14, 1.0, 0.14), pos=(0.62, 0.45, 0), rot=(0, 0, -24))
    brilliant(ring.at((0, 1.35, 0), (0, 22.5, 0)), DIAMOND, 1.15, 1.55)
    drop = [(-14.9, 7.62, -1.1), (-14.75, 7.72, -0.45), (-14.6, 7.2, 0.12)]
    drop += [(-14.55 + 3.35 * i / 12, 6.75 - 4.3 * math.sin(math.pi * i / 12) ** 0.75, 0.3) for i in range(1, 12)]
    beads(f, drop + [(-11.15, 7.0, 0.16), (-11.35, 7.2, -0.5)], 0.42)
    stage = f.at((-STAGE[0], FELT, FRONT - STAGE[2]))
    stage.lathe("Ouro", GOLD, [(2.0, 0.0), (1.9, 0.3), (1.6, 0.36)], seg=16)
    stage.flat("Espelho", MIRROR, oval(1.62, 1.62, 16), 0.36)
    for i in range(3):  # os rolinhos, cada um com o seu anel
        z = -1.55 - 1.45 * i
        roll(f, 4.75, 7.75, z, 0.62)
        q = f.at((6.25, FELT + 0.72, z), (0, 90, 0))
        q.torus("Ouro", GOLD, 0.42, 0.11, rot=(90, 0, 0), seg=8, tseg=3)
        q.ball("Pedra", GEM, 0.29, pos=(0, 0.52, 0), seg=5, rings=2)


def beads(k, path, r):
    """Contas ao longo de um caminho (x, y, z), encostadas uma na outra; as que ficam na frente da caixa são só a metade que aparece."""
    pts = [Vector(p) for p in path]
    left, at, out = 0.0, pts[0], [pts[0]]
    for p in pts[1:]:
        while (p - at).length > 2 * r - left:
            at = at + (p - at).normalized() * (2 * r - left)
            out.append(at)
            left = 0.0
        left += (p - at).length
        at = p
    for p in out:
        if p.z > 0.1:
            k.dome("Perola", PEARL, r, r * 0.8, pos=(p.x, p.y, min(p.z, 0.58 - r * 0.8)), rot=(90, 0, 0), seg=6, rings=2)
        else:
            k.ball("Perola", PEARL, r, pos=tuple(p), seg=6, rings=4)


def roll(f, x0, x1, z, r):
    """Rolinho de veludo da bandeja dos anéis: meia cana deitada."""
    arc = [(r * math.cos(math.pi * i / 6), FELT + r * math.sin(math.pi * i / 6)) for i in range(7)]
    f.faces("Veludo2", WINE_L, [[(x0, a[1], z + a[0]), (x1, a[1], z + a[0]), (x1, b[1], z + b[0]), (x0, b[1], z + b[0])] for a, b in zip(arc, arc[1:])], FABRIC)
    for x, turn in ((x0, 1), (x1, -1)):
        f.faces("Veludo2", WINE_L, [[(x, y, z + q) for q, y in (arc if turn < 0 else arc[::-1])]], FABRIC)


def lid(f):
    """A tampa aberta atrás do caixa: laca, veludo, a moldura de ouro e o espelho; em cima, a estrela da loja."""
    q = f.at((0, 6.9, -6.42), (-7, 0, 0))
    o = ccw(rounded(mirror([(9.0, -0.45, 0.3), (9.6, 4.3, 3.0), (8.6, 6.4, 1.3), (5.4, 6.6, 1.0), (3.6, 8.0, 1.5)]), 26))

    def ring(d, z):
        return [(x, y, z) for x, y in inset(o, d)]
    q.faces("Laca", ROSE, skin([ring(0.12, -0.75), ring(0, -0.16), ring(0.16, 0.0), ring(0.45, 0.0)]) + [ring(0.12, -0.75)[::-1]])
    q.faces("Veludo", WINE, skin([ring(0.45, 0.0), ring(1.05, 0.04)]), FABRIC)
    q.faces("Ouro", GOLD, skin([ring(1.05, 0.04), ring(1.22, 0.26), ring(1.5, 0.05)]))
    q.faces("Espelho", MIRROR, [ring(1.5, 0.05)])
    for x, w in ((-7.0, 0.55), (-5.9, 0.22), (6.2, 0.55), (7.3, 0.22)):
        q.decal("Brilho", PEARL, [(x - w, 1.4), (x, 1.4), (x + 1.3, 4.6), (x + 1.3 - w, 4.6)], 0.07)
    star(q.at((0, 7.35, 0.05)), "Ouro", GOLD, 1.3, 0.0, 0.34)
    star(q.at((0, 7.2, -0.75), (0, 180, 0)), "Ouro", GOLD, 1.3, 0.0, 0.2)


def star(k, label, color, r, z0, z1, mat="", n=5, deep=0.5):
    """Estrela facetada, com o meio saltado."""
    pts = [((r if i % 2 == 0 else r * deep) * math.sin(-math.pi * i / n), (r if i % 2 == 0 else r * deep) * math.cos(math.pi * i / n)) for i in range(2 * n)]
    for i in range(2 * n):
        k.faces(label, color, [[(*pts[i], z0), (*pts[(i + 1) % (2 * n)], z0), (0, 0, z1)]], mat)


def ribbon(points, w, h):
    """As faces de um aro chanfrado visto de um lado só, ao longo de um caminho fechado (x, y)."""
    n = len(points) - 1
    cx, cy = sum(p[0] for p in points[:-1]) / n, sum(p[1] for p in points[:-1]) / n

    def row(q, z):
        return [(cx + (x - cx) * q, cy + (y - cy) * q, z) for x, y in points]
    rows = [row(1 + w / 2, 0.0), row(1.0, h), row(1 - w / 2, 0.0)]
    out = [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(n)]
    turn = sum((a[0] - cx) * (b[1] - cy) - (a[1] - cy) * (b[0] - cx) for a, b in zip(points, points[1:]))
    return out if turn > 0 else [f[::-1] for f in out]


def winding(k):
    """As costas: dois painéis e a chave de dar corda na caixinha."""
    for s in (-1, 1):
        o = soft(rect(8.6, 3.6, 8.6 * s, 3.6), 0.6, 1)
        plate(k, "Ouro", GOLD, o, 0.0, 0.04, r=0.03)
        plate(k, "Gaveta", ROSE_L, inset(o, 0.2), 0.03, 0.06, r=0.03)
    q = k.at((0, 3.7, 0), (0, 0, 24))
    q.lathe("Ouro", GOLD, [(1.5, 0.0), (1.35, 0.16), (0.5, 0.16), (0.45, 0.95), (0.0, 1.1)], rot=(90, 0, 0), seg=8)
    for s in (-1, 1):
        loop = [(1.2 * s + 0.95 * math.cos(math.pi * i / 4), 0.95 * math.sin(math.pi * i / 4)) for i in range(9)]
        for turn in (1, -1):  # as argolas da chave, vistas dos dois lados
            q.at((0, 0, 0.8), (0, 0 if turn > 0 else 180, 0)).faces("Ouro", GOLD, ribbon([(turn * x, y) for x, y in loop], 0.5, 0.2))


# ---------------------------------------------------------------------------
# a pomba bailarina
# ---------------------------------------------------------------------------
STAGE = (-10.4, 6.5, 29.0)  # o eixo do giro dela, no frame da âncora (interiors.LIVE): o meio do palquinho do balcão
STAGE_TOP = 6.63
FEATHER, FEATHER_D, TUTU, SATIN, BEAK = rgb(250, 248, 252), rgb(222, 214, 236), rgb(255, 176, 206), rgb(255, 112, 160), rgb(255, 170, 60)


def dancer():
    m = lp.Model("VivoJoalheria", limit=LIVE_TRIS + 150, view=(0.5, 0.25, -1.0), sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    g = "Bailarina"
    m.spin(g, STAGE, (0, 1, 0))
    k = Kit(m).at((STAGE[0], STAGE_TOP, STAGE[2]), (0, 180, 0), k=1.12)  # ela nasce olhando para a porta (-z do modelo)
    # a perna de apoio na ponta do pé e a outra dobrada, com a sapatilha encostada no joelho
    k.tube(g, SATIN, [(0, 0.0, 0), (0, 0.28, 0), (0, 0.55, 0.02)], [0.07, 0.15, 0.13], seg=5)
    k.tube(g, BEAK, [(0, 0.5, 0), (0, 1.0, 0.03), (0, 1.75, 0)], [0.1, 0.12, 0.16], seg=5)
    k.tube(g, BEAK, [(0.1, 1.8, 0), (0.92, 1.42, 0.22), (0.34, 1.0, 0.12)], [0.17, 0.15, 0.1], seg=6)
    k.tube(g, SATIN, [(0.42, 1.06, 0.13), (0.2, 0.9, 0.1), (0.05, 0.74, 0.08)], [0.13, 0.15, 0.07], seg=6)
    # o tutu: duas camadas de babado
    for y, r, c, wave, turn in ((1.72, 1.75, TUTU, 0.13, 0.0), (1.9, 1.42, FEATHER, 0.1, 0.5)):
        n = 14

        def rim(q, h, up=0.0):
            return [(q * math.cos(2 * math.pi * (i + turn) / n), y + h + (up if i % 2 else -up), q * math.sin(2 * math.pi * (i + turn) / n)) for i in range(n)]
        out, mid, low = rim(r, 0.0, wave), rim(0.55, 0.24), rim(0.5, -0.04)
        k.faces(g, c, [[out[(i + 1) % n], out[i], mid[i], mid[(i + 1) % n]] for i in range(n)])
        k.faces(g, c, [[out[i], out[(i + 1) % n], low[(i + 1) % n], low[i]] for i in range(n)])
    # o corpo de pomba, o peito estufado, o corpete de cetim, a cabeça com a máscara
    k.lathe(g, FEATHER, [(0.8, 2.7), (0.8, 2.95), (0.62, 3.35), (0.3, 3.6)], scale=(0.95, 1.0, 1.04), seg=11)
    k.lathe(g, SATIN, [(0.6, 1.9), (0.78, 2.3), (0.86, 2.7), (0.8, 2.78)], scale=(0.98, 1.0, 1.06), seg=11)
    head = k.at((0, 4.02, 0.12))
    head.ball(g, FEATHER, 0.72, seg=11, rings=7)
    head.lathe(g, INK, [(0.70, -0.1), (0.755, -0.06), (0.75, 0.24), (0.68, 0.3)], seg=12)
    for s in (-1, 1):
        eye = head.at((0, 0.09, 0), (-2, 27 * s, 0))
        eye.lathe(g, FEATHER, [(0.23, 0.72), (0.2, 0.775), (0.0, 0.79)], rot=(90, 0, 0), seg=9)
        eye.decal(g, INK, oval(0.115, 0.14, 8, -0.03 * s, -0.01), 0.797)
        tail = [(-0.05, 0.07), (-0.05, -0.07), (0.62, -0.2), (0.5, 0.0), (0.62, 0.2)]
        head.at((0, 0.09, -0.74), (0, 180, 24 * s)).decal(g, INK, [(-s * x, y) for x, y in tail], 0.02)
    head.lathe(g, BEAK, [(0.2, 0.0), (0.13, 0.2), (0.0, 0.42)], pos=(0, -0.13, 0.66), rot=(96, 0, 0), scale=(1.15, 1, 0.8), seg=8)
    for i in range(5):  # a tiara
        a = math.radians(-50 + 25 * i)
        q, h = head.at((0.5 * math.sin(a), 0.5, 0.5 * math.cos(a) - 0.02), (0, math.degrees(a), 0)), 0.42 if i == 2 else 0.28
        q.faces(g, GOLD, [[(-0.14, 0, 0), (0.14, 0, 0), (0, h, 0.02)], [(0.14, 0, 0), (-0.14, 0, 0), (0, h, 0.02)]])
    # as asas para o alto, em arco, com as pontas quase juntas: três penas do lado de fora
    wing = [(0.0, 0.0), (0.5, -0.12), (1.0, 0.3), (1.06, 0.72), (1.3, 0.8), (1.28, 1.4), (1.46, 1.55), (1.2, 2.1), (1.22, 2.32), (0.72, 2.72), (0.2, 2.86),
            (0.5, 2.3), (0.62, 1.6), (0.44, 1.0), (0.1, 0.6)]
    for s in (-1, 1):
        k.prism(g, FEATHER, [(s * x, y) for x, y in wing], 0.2, pos=(0.6 * s, 2.72, -0.05), rot=(-6, -12 * s, 0))
    for a in (-28, 0, 28):  # o rabo em leque por cima do tutu
        k.at((0, 2.3, -0.6), (0, 180 + a, 0)).box(g, FEATHER if a == 0 else FEATHER_D, (0.46, 0.12, 1.25), pos=(0, 0.12, 0.55), rot=(-20, 0, 0))
    return m


# ---------------------------------------------------------------------------
# o piso
# ---------------------------------------------------------------------------
HALL = (-41.9, 41.9, 2.1, 54.0)  # o salão e a exposição, por dentro (x0, x1, z0, z1)
MARBLE, VEIN = rgb(128, 102, 84), rgb(96, 72, 58)  # mármore café
BASE_Y, LINE_Y, STAR_Y, TIP_Y = 0.055, 0.075, 0.085, 0.1  # acima do desenho da fachada (0,04) e abaixo do tapete vermelho (0,107)
STARS = ((0.0, 13.0, 15.0), (0.0, 44.0, 9.4))  # as duas rosáceas (x, z, raio): em volta do tapete e embaixo do lustre
PITCH = 4.19


def star_floor(k, cx, cz, r):
    """A rosácea: a cinta esmeralda com losangos claros, entre dois aros de ouro, e as pétalas que chegam nela; o que passa da parede sai."""
    def lay(color, pts, y=STAR_Y):
        pts = clip([(cx + r * x, cz + r * z) for x, z in pts], HALL)
        if pts:
            k.flat("Rosacea", color, pts, y)

    def at(q, a):
        return q * math.sin(a), q * math.cos(a)
    n = 36
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for color, far, near in ((GOLD, 1.0, 0.965), (EMERALD, 0.965, 0.8), (GOLD, 0.8, 0.765)):
            lay(color, [at(far, a), at(far, b), at(near, b), at(near, a)])
        if i % 2 == 0:
            lay(CREAM, [at(0.94, a), at(0.8825, a + 0.045), at(0.825, a), at(0.8825, a - 0.045)], TIP_Y)
    for i in range(16):  # cada pétala com um lado claro e um escuro, como uma dobra
        a = math.pi / 8 * i
        for s, c in ((1, GOLD), (-1, GOLD_D)):
            lay(c, [at(q, a + s * w) for q, w in ((0.16, 0.0), (0.36, 0.11), (0.52, 0.145), (0.67, 0.085), (0.765, 0.0))])


def floor():
    m = model("PisoJoalheria", FLOOR_TRIS)
    k = Kit(m)
    x0, x1, z0, z1 = HALL
    k.flat("Marmore", MARBLE, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], BASE_Y)
    xs, zs = [x0 + PITCH * (i + 0.5) for i in range(20)], [z0 + PITCH * (j + 0.45) for j in range(13) if z0 + PITCH * (j + 0.45) < z1]

    def free(x, z, r=0.0):
        return all(math.hypot(x - cx, z - cz) > q + r for cx, cz, q in STARS) and not (abs(x) < 13.6 and 25.6 < z < 31.8)

    def runs(stops, ok):
        """Os trechos seguidos em que ok(meio do trecho) vale: [(de, até)]."""
        out = []
        for a, b in zip(stops, stops[1:]):
            if ok((a + b) / 2):
                if out and out[-1][1] == a:
                    out[-1][1] = b
                else:
                    out.append([a, b])
        return out
    fine = 6  # cada placa em seis pedaços: a linha para rente à rosácea
    for x in xs:
        for a, b in runs([z0 + (z1 - z0) * i / (13 * fine) for i in range(13 * fine + 1)], lambda z: free(x, z)):
            k.flat("Junta", VEIN, rect(0.14, b - a, x, (a + b) / 2), LINE_Y)
    for z in zs:
        for a, b in runs([x0 + (x1 - x0) * i / (20 * fine) for i in range(20 * fine + 1)], lambda x: free(x, z)):
            k.flat("Junta", VEIN, rect(b - a, 0.14, (a + b) / 2, z), LINE_Y)
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            if free(x, z, 0.4):
                k.flat("Rosacea", EMERALD if (i + j) % 2 else GOLD, [(x - 0.55, z), (x, z - 0.55), (x + 0.55, z), (x, z + 0.55)], STAR_Y)
    for s in STARS:
        star_floor(k, *s)
    return m


# ---------------------------------------------------------------------------
# as paredes e o teto
# ---------------------------------------------------------------------------
WALLS = (-42.0, 42.0, 2.0, 54.1)  # as paredes por dentro
SKIN = 0.1  # o que é raso começa aqui: na frente do forro que a fachada põe nas paredes (0,09) e atrás dos móveis encostados nelas
CEIL = 17.2  # o teto do porta-joias: abaixo das luminárias que a FachadaJoalheria põe no forro (17,43)
RAIL, TOP = 6.7, 15.9  # a altura do lambri e onde o capitonê acaba


def tufted(w, x0, x1, y0=RAIL + 0.2, y1=TOP, dx=5.6, dy=4.4, deep=0.3):
    """Capitonê: almofadas em losango, com um botão de ouro em cada encontro."""
    nx, ny = max(1, round((x1 - x0) / dx)), max(1, round((y1 - y0) / dy))
    hx, hy = (x1 - x0) / nx / 2, (y1 - y0) / ny / 2

    def at(i, j, z=SKIN):
        return x0 + i * hx, y0 + j * hy, z
    sides = [[], [], [], []]  # um grupo por lado da almofada: a dobra entre eles fica viva, e a almofada pega luz de cima e sombra embaixo
    for i in range(2 * nx + 1):
        for j in range(2 * ny + 1):
            if (i + j) % 2:
                ring = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                ok = [0 <= a <= 2 * nx and 0 <= b <= 2 * ny for a, b in ring]
                for q in range(4):
                    if ok[q] and ok[(q + 1) % 4]:
                        sides[q].append([at(*ring[q]), at(*ring[(q + 1) % 4]), at(i, j, deep)])
            elif 0 < i < 2 * nx and 0 < j < 2 * ny:
                w.decal("Ouro", GOLD, oval(0.27, 0.27, 6, *at(i, j)[:2]), SKIN + 0.09)
    for loops in sides:
        w.faces("Capitone", EMERALD_L, loops, FABRIC)


def wainscot(w, a, b, wide=7.4):
    """O lambri escuro com almofadas, de a até b."""
    w.quad("Lambri", EMERALD_D, b - a, RAIL - 0.9, pos=((a + b) / 2, (RAIL + 0.9) / 2, SKIN))
    n = max(1, round((b - a) / wide))
    step = (b - a) / n
    for i in range(n):
        x, y, hx, hy = a + step * (i + 0.5), (RAIL + 1.0) / 2, step / 2 - 0.45, RAIL / 2 - 1.15
        rows = [soft(rect(2 * (hx - d), 2 * (hy - d), x, y), 0.6 - d, 1) for d in (0.0, 0.3)]
        w.faces("Lambri", EMERALD_L, skin([[(*p, SKIN + 0.01) for p in rows[0]], [(*p, 0.22) for p in rows[1]]]))
        w.decal("Lambri", EMERALD, rows[1], 0.22)


def rail(w, a, b, y=RAIL, wide=0.42, deep=0.3):
    trail(w, "Ouro", GOLD, [(a, y), (b, y)], wide, 0.05, deep)


def half(w, label, color, profile, x=0.0, n=6, flat=1.0, mat=""):
    """Meia peça de torno encostada na parede: profile é [(raio, y)] de baixo para cima; flat achata para dentro da sala."""
    rows = [[(x - r * math.cos(math.pi * i / n), y, flat * r * math.sin(math.pi * i / n)) for i in range(n + 1)] for r, y in profile]
    w.faces(label, color, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(n)], mat)


def column(w, x, y0):
    """Meia coluna de ouro, com pé e capitel."""
    half(w, "Ouro", GOLD, [(0.85, y0), (0.8, y0 + 0.45), (0.48, y0 + 0.75), (0.46, TOP - 0.95), (0.92, TOP + 0.1)], x, 3)


def picture_bay(w, a, b):
    """O vão do quadro: liso, com um filete de ouro em volta."""
    w.quad("Lambri", EMERALD, b - a, TOP - RAIL, pos=((a + b) / 2, (TOP + RAIL) / 2, SKIN))
    o = soft(rect(b - a - 0.7, TOP - RAIL - 1.0, (a + b) / 2, (TOP + RAIL) / 2 + 0.1), 0.6, 1)
    trail(w, "Ouro", GOLD, o + o[:1], 0.16, SKIN + 0.015)


def arch(w, h, n=8):
    """O contorno de um nicho em arco: (x, y) da direita de baixo até a esquerda de baixo, anti-horário."""
    r = w / 2
    return [(r, 0.0)] + [(r * math.cos(math.pi * i / n), h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-r, 0.0)]


def niche(w, x, what, y=4.2):
    """Nicho em arco, forrado de cetim claro, com um fio de luz por dentro e o tesouro na mísula (raso: nada passa de 1,3 da parede)."""
    q = w.at((x, y, 0))
    o = arch(5.0, 8.2)
    q.decal("Nicho", CREAM, o, SKIN, FABRIC)
    trail(q, "Neon", WARM, inset(o, 0.3)[1:-1], 0.1, SKIN + 0.02, mat=NEON)
    rows = [[(px * s, py * t, z) for px, py in o] for s, t, z in ((1.0, 1.0, SKIN), (1.03, 1.012, 0.6), (1.2, 1.055, 0.6), (1.26, 1.07, SKIN))]
    q.faces("Ouro", GOLD, [[v[i], v[i + 1], u[i + 1], u[i]] for u, v in zip(rows, rows[1:]) for i in range(len(o) - 1)])
    half(q, "Ouro", GOLD, [(0.3, -2.2), (0.9, -1.3), (2.3, -0.32), (2.4, 0.0), (0.0, 0.0)], n=5, flat=0.5)
    star(q.at((0, 10.0, SKIN)), "Ouro", GOLD, 0.85, 0.0, 0.16)
    what(q.at((0, 0.0, 0.62), k=(1.5, 1.5, 0.42)))


def cushion(k):
    k.lathe("Veludo2", WINE_L, [(1.42, 0.05), (1.45, 0.42), (0.0, 0.62)], seg=9, mat=FABRIC)


def crown(k):
    n = 10
    cushion(k)
    q = k.at((0, 0.45, 0))
    q.lathe("Ouro", GOLD, [(1.05, 0.0), (1.12, 0.45), (1.02, 0.55)], seg=n)
    for i in range(n):
        a, h = 2 * math.pi * i / n, 1.4 if i % 2 == 0 else 0.8
        p = q.at((0, 0.45, 0), (0, math.degrees(a), 0))
        spike = [(-0.33, 0, 1.03), (0.33, 0, 1.03), (0, h, 1.24)]
        p.faces("Ouro", GOLD, [spike, spike[::-1]])
        if i % 2 == 0:
            p.ball("Concha", PEARL, 0.21, pos=(0, h + 0.1, 1.24), seg=5, rings=2)
    q.dome("Veludo2", WINE_L, 0.98, 1.0, pos=(0, 0.45, 0), seg=8, rings=2, mat=FABRIC)


def coxinha(k):
    """A joia da casa: uma coxinha de ouro na almofada."""
    cushion(k)
    k.lathe("Ouro", GOLD, [(0.45, 0.5), (1.08, 0.95), (1.14, 1.5), (0.85, 2.2), (0.32, 3.0), (0.0, 3.4)], seg=9)


def shell(k):
    """A pérola gigante na concha aberta."""
    n = 7
    for tilt, y in ((-66, 0.5), (10, 0.3)):
        q = k.at((0, y, -0.35), (tilt, 0, 0))
        rim = [(math.radians(-84 + 168 * i / (2 * n)), 1.62 if i % 2 else 1.95, 0.12 if i % 2 else 0.34) for i in range(2 * n + 1)]
        rim = [(r * math.sin(a), h, r * math.cos(a)) for a, r, h in rim]
        q.faces("Veludo2", WINE_L, [[(0, 0, 0), a, b] for a, b in zip(rim, rim[1:])] + [[(0, 0, 0), b, a] for a, b in zip(rim, rim[1:])], FABRIC)
    k.ball("Concha", PEARL, 0.78, pos=(0, 1.15, 0.35), seg=9, rings=6)


def rock(k):
    k.lathe("Ouro", GOLD, [(1.15, 0.0), (0.95, 0.35), (0.35, 0.55), (0.55, 1.15)], seg=10)
    brilliant(k.at((0, 0.55, 0)), DIAMOND, 1.35, 2.3)


def drape(w, x0, x1, y0, y1, folds, waist, to):
    """Cortina de veludo com pregas, amarrada na altura waist para o lado to (-1: para x0; 1: para x1)."""
    n = 2 * folds
    rows = []
    for y in (y1, waist + 2.6, waist + 0.25, waist - 0.25, waist - 1.8, y0):
        t = 0.55 * max(0.0, 1 - abs(y - waist) / 3.2)
        a, b = (x0, x1 - (x1 - x0) * t) if to < 0 else (x0 + (x1 - x0) * t, x1)
        rows.append([(a + (b - a) * i / n, y, 0.75 if i % 2 else 0.4) for i in range(n + 1)])
    w.faces("Veludo2", WINE_L, [[v[i], v[i + 1], u[i + 1], u[i]] for u, v in zip(rows, rows[1:]) for i in range(n)], FABRIC)
    a, b = rows[2][0][0], rows[2][-1][0]
    trail(w, "Ouro", GOLD, [(a - 0.1, waist), (b + 0.1, waist)], 0.46, 0.4, 0.9)


def swag(w, x0, x1, y, drop, rows=3, n=10):
    """Um bambolim: o pano que cai em curva entre dois pontos, com franja de ouro."""
    mesh = []
    for j in range(rows + 1):
        t, puff = j / rows, 0.6 if j % 2 else 0.35
        mesh.append([(x0 + (x1 - x0) * i / n, y - drop * t * (1 - (2 * i / n - 1) ** 2) - 0.25 * t, 0.42 + puff * math.sin(math.pi * i / n) * (0.4 + 0.6 * t))
                     for i in range(n + 1)])
    fringe = [(px, py - 0.22, pz + 0.03) for px, py, pz in mesh[-1]]
    w.faces("Veludo2", WINE_L, [[b[i], b[i + 1], a[i + 1], a[i]] for a, b in zip(mesh, mesh[1:]) for i in range(n)], FABRIC)
    w.faces("Ouro", GOLD, [[fringe[i], fringe[i + 1], mesh[-1][i + 1], mesh[-1][i]] for i in range(n)])


def round_cove(k, x, z, r):
    """A sanca redonda do lustre: a moldura de ouro com um fio de luz e, por dentro, o forro de veludo."""
    n = 24

    def loop(q, y):
        return [(x + q * math.cos(2 * math.pi * i / n), y, z + q * math.sin(2 * math.pi * i / n)) for i in range(n)]
    k.faces("Ouro", GOLD, skin([loop(r + 0.8, CEIL), loop(r + 0.6, CEIL - 0.4), loop(r + 0.1, CEIL - 0.42)]))
    k.faces("Neon", WARM, skin([loop(r + 0.1, CEIL - 0.42), loop(r, CEIL - 0.34)]), NEON)
    k.faces("Nicho", WINE, [loop(r + 0.1, CEIL - 0.03)], FABRIC)


def deco(x0, x1, z0, z1, r, n=3):
    """O contorno (x, z) de uma moldura de cantos reentrantes, como a tampa de uma caixinha antiga."""
    out = []
    for cx, cz, a0 in ((x1, z0, 180), (x1, z1, 270), (x0, z1, 0), (x0, z0, 90)):
        out += [(cx + r * math.cos(math.radians(a0 - 90 * i / n)), cz + r * math.sin(math.radians(a0 - 90 * i / n))) for i in range(n + 1)]
    return out


def sky(k):
    """O teto: o céu da caixinha de música, com as molduras de ouro e as estrelas da casa."""
    x0, x1, z0, z1 = WALLS
    k.faces("Teto", NIGHT, [at_y(rect(x1 - x0, z1 - z0, 0, (z0 + z1) / 2), CEIL)])
    for a, b, c, d in ((-39.2, -14.4, 4.8, 23.6), (-13.0, 13.0, 4.8, 23.6), (14.4, 39.2, 4.8, 23.6), (-39.2, -12.6, 32.4, 51.4), (12.6, 39.2, 32.4, 51.4)):
        o = deco(a, b, c, d, 2.2)
        k.faces("Ouro", GOLD, skin([at_y(o, CEIL - 0.04), at_y(inset(ccw(o), 0.42), CEIL - 0.04)]))
        for i, (u, v, r) in enumerate(((-0.27, -0.2, 1.35), (0.3, 0.24, 1.05), (0.05, 0.02, 0.65), (0.36, -0.3, 0.6))):
            cx, cz = (a + b) / 2 + u * (b - a), (c + d) / 2 + v * (d - c)
            tips = [(r if j % 2 == 0 else r * 0.45, math.pi * j / 5 + i) for j in range(10)]
            k.faces("Ouro", GOLD, [at_y([(cx + q * math.sin(t), cz + q * math.cos(t)) for q, t in tips], CEIL - 0.04)])


def crown_lamp(k, z):
    """A luz do caixa (a Pendant do shops.py, em (0, 15,9, z)) vira uma coroa de ouro pendurada: o barrete de veludo e as aletas escondem a lâmpada."""
    n = 20

    def at(a, b, y, i):
        return a * math.cos(2 * math.pi * i / n), y, z + b * math.sin(2 * math.pi * i / n)

    def loop(a, b, y):
        return [at(a, b, y, i) for i in range(n)]
    k.faces("Ouro", GOLD, skin([loop(5.0, 3.4, 15.45), loop(4.72, 3.15, 14.8), loop(4.72, 3.15, 14.45), loop(4.35, 2.8, 14.45)]))
    k.faces("Abajur", AMBER, skin([loop(4.35, 2.8, 14.45), loop(4.35, 2.8, 16.3)]))
    k.faces("Veludo2", WINE_L, skin([loop(4.75, 3.1, 16.75), loop(4.5, 2.95, 15.3)]), FABRIC)
    for i in range(0, n, 2):  # as pontas da coroa, com pérola nas altas, e as pedras da faixa
        tall = i % 4 == 0
        base, tip = [at(5.0, 3.4, 15.45, i + j) for j in (-1, 0, 1)], at(5.5, 3.85, 16.85 if tall else 16.25, i)
        out = [[tip, base[1], base[0]], [tip, base[2], base[1]]]
        k.faces("Ouro", GOLD, out + [f[::-1] for f in out])
        if tall:
            k.ball("Concha", PEARL, 0.27, pos=tip, seg=6, rings=2)
        a, b = 2 * math.pi * (i - 0.5) / n, 2 * math.pi * (i + 0.5) / n
        w = [(4.92 * math.cos(c), y, z + 3.34 * math.sin(c)) for c, y in ((b, 15.1), ((a + b) / 2, 14.8), (a, 15.1), ((a + b) / 2, 15.4))]
        top = (5.2 * math.cos((a + b) / 2), 15.08, z + 3.62 * math.sin((a + b) / 2))
        k.faces("Pedra", GEM if tall else RUBY, [[w[j], w[(j + 1) % 4], top] for j in range(4)])
    for i in range(5):
        zz = 0.95 * (i - 2)
        x = 4.3 * math.sqrt(1 - (zz / 2.8) ** 2)
        for s in (-1, 1):
            k.faces("Abajur", AMBER, [[(-x * s, 14.55, z + zz), (x * s, 14.55, z + zz), (x * s, 15.35, z + zz), (-x * s, 15.35, z + zz)][::-1]])
    for x in (-3.9, 3.9):
        k.wire("Ouro", GOLD, [(x, 15.4, z), (x, CEIL, z)], 0.1, seg=4)


def room():
    m = model("SalaoJoalheria", ROOM_TRIS)
    k = Kit(m)
    x0, x1, z0, z1 = WALLS
    w = frames(k, WALLS)
    for side, a, b in (("right", z0, z1), ("left", -z1, -z0), ("back", x0, x1), ("front", x0, x1)):
        cove(w[side], "Lambri", EMERALD, a, b, 16.2, CEIL, 0.95)
        for c, d in ((a, -2.0), (2.0, b)) if side == "front" else ((a, b),):  # o friso para no relógio em cima da porta
            rail(w[side], c, d, 16.16, 0.5, 0.42)
    # os lados: capitonê, o vão do quadro, capitonê atrás da coluna e os dois nichos do fundo; embaixo, o lambri (menos atrás do balcão de joias)
    for side, sg in (("right", 1), ("left", -1)):
        q = w[side]

        def run(a, b):
            return sorted((a * sg, b * sg))
        for a, b in ((2.0, 7.0), (23.1, 36.2), (42.4, 44.2), (50.4, 54.1)):
            wainscot(q, *run(a, b))
        rail(q, *run(2.0, 36.0))
        for a, b in ((2.0, 10.7), (19.3, 35.8), (51.2, 54.1)):
            tufted(q, *run(a, b))
        picture_bay(q, *run(10.7, 19.3))
        for z, low in ((10.7, RAIL), (19.3, RAIL), (35.9, RAIL), (43.25, 0.9), (50.9, 0.9)):
            column(q, z * sg, low + 0.1)
    for side, z, what in (("right", 39.4, crown), ("right", 47.1, shell), ("left", -39.4, coxinha), ("left", -47.1, rock)):
        niche(w[side], z, what)
    # a divisória: capitonê no meio, a cortina na passagem do cofre e, do lado dela, o vão do quadro (x aqui é -x da loja)
    q = w["back"]
    for a, b in ((-16.0, 10.6), (25.4, 42.0), (-42.0, -36.4)):
        wainscot(q, a, b)
    for a, b in ((-16.0, 10.6), (37.2, 42.0), (-42.0, -36.4)):
        rail(q, a, b)
        tufted(q, a, b)
    rail(q, 25.4, 28.8)
    picture_bay(q, 27.2, 37.2)
    drape(q, 10.8, 12.9, 0.2, 15.6, 2, 5.4, -1)
    drape(q, 23.1, 25.2, 0.2, 15.6, 2, 5.4, 1)
    swag(q, 12.2, 23.8, 16.0, 2.6)
    # a frente, dos dois lados da porta
    q = w["front"]
    for s in (-1, 1):
        for a, b in ((8.4, 15.9), (36.2, 42.0)):
            a, b = sorted((a * s, b * s))
            wainscot(q, a, b)
            rail(q, a, b)
            tufted(q, a, b)
    sky(k)
    round_cove(k, 0, 44, 8.5)
    crown_lamp(k, 28)
    return m


PARTS = {"BalcaoJoalheria": counter, "VivoJoalheria": dancer, "PisoJoalheria": floor, "SalaoJoalheria": room}


def build():
    return [make() for make in PARTS.values()]


if __name__ == "__main__":
    lp.run(build)
