"""O Posto por dentro, "oficina de estrada" (builder/interiors.py: ROOM, a âncora no meio da frente do salão, x = u, y acima do piso, z = d).

  BalcaoPosto: o balcão é a frente de um caminhão bicudo inventado, sem marca. O caixa fica em cima do capô, na frente do para-brisa: grade
    cromada, faróis redondos acesos com pestana, para-lamas de verdade com a roda dentro, o para-choque com a tábua da frase (o texto é do jogo:
    interiors.BUMPER) e a cabine aberta atrás, com painel, volante e estofado. Quando o alarme toca, o atendente aparece ali, de motorista.
    A piada: o emblema do capô é um malote mascarado de asas.
  VivoPosto: o pombo cabeçudo de painel, que balança a cabeça em cima do capô (Cabeca, interiors.LIVE).
  PisoPosto: concreto em placas pequenas com a junta aberta, a vaga do caminhão pintada de amarelo, a canaleta, a marca dos pneus (ele entrou
    pela porta), a poça de óleo e as pegadas do pombo que pisou nela.
  SalaoPosto: telha ondulada até a altura da cintura, as colunas e as tesouras do galpão, o duto de ar, os pneus na parede, a coleção de calotas e o
    painel de ferramentas com o contorno de cada uma (a que falta é o pé de cabra: alguém levou).

O que não muda de lugar: o caixa (|x| até 4, em cima do capô), o lado -x do capô, onde o ladrão sobe na cena do caixa, e a frente, até z 24,4.

Rodar: python3 avenida/art/blender/build_all.py SalaoPosto"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))

import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

import interiors  # noqa: E402
import shops  # noqa: E402
from CasaDentroA import Kit, along, ccw, oval, rect, soft  # noqa: E402

LIMITS = interiors.max_triangles()
rgb = lp.rgb
METAL, NEON = "Metal", "Neon"

RED, RED_D, CREAM = rgb(222, 58, 46), rgb(150, 32, 38), rgb(255, 240, 210)
CHROME, STEEL = rgb(234, 238, 246), rgb(150, 158, 174)
RUBBER, DARK = rgb(52, 52, 64), rgb(36, 36, 48)
YELLOW, WHITE = rgb(255, 200, 56), rgb(252, 250, 244)
LAMP, GLASS, AMBER = rgb(255, 232, 178), rgb(248, 214, 150), rgb(255, 158, 48)
VINYL = rgb(206, 132, 82)
PIGEON, PIGEON_L, BEAK = rgb(148, 162, 196), rgb(214, 222, 238), rgb(255, 160, 60)
GREEN, GREEN_D = rgb(66, 158, 112), rgb(40, 116, 84)
SLABS, JOINT = (rgb(148, 144, 140), rgb(134, 130, 127)), rgb(92, 89, 90)


# ---------------------------------------------------------------- as peles

def skin(k, label, color, rows, mat="", inside=None, skip=()):
    """Uma pele de linhas de pontos (todas do mesmo tamanho): um quadro entre cada quatro vizinhos. A frente olha para longe de `inside`;
    skip = os quadros (linha, coluna) que ficam abertos."""
    loops = [[a[j], a[j + 1], b[j + 1], b[j]] for i, (a, b) in enumerate(zip(rows, rows[1:])) for j in range(len(a) - 1) if (i, j) not in skip]
    if inside is not None:
        c, turn = Vector(inside), 0.0
        for q in loops:
            p = [Vector(v) for v in q]
            turn += (p[2] - p[0]).cross(p[3] - p[1]).dot(sum(p, Vector()) / 4 - c)
        if turn < 0:
            loops = [q[::-1] for q in loops]
    k.faces(label, color, loops, mat)


def frame(k, label, color, outer, inner, to3, w0, w1, mat="", rim=None, back=True, side=True):
    """Uma chapa com um buraco (o para-brisa, a janela): outer e inner são contornos com o mesmo número de pontos, to3(u, v, w) põe no lugar, w0 é a
    face da frente e w1 a de trás. rim = a cor da grossura do buraco (a borracha do vidro)."""
    n = len(outer)
    mid = to3(sum(p[0] for p in outer) / n, sum(p[1] for p in outer) / n, (w0 + w1) / 2)

    def ring(a, b, wa, wb):
        return [[to3(*p, wa) for p in [*a, a[0]]], [to3(*p, wb) for p in [*b, b[0]]]]

    far = [2 * mid[i] - to3(*[(q0 + q1) / 2 for q0, q1 in zip(outer[0], outer[n // 2])], w0)[i] for i in range(3)]
    lean = Vector(to3(0, 0, w0)) - Vector(to3(0, 0, w1))
    front, behind = tuple(Vector(mid) - lean * 40), tuple(Vector(mid) + lean * 40)
    skin(k, label, color, ring(outer, inner, w0, w0), mat, inside=front)
    if back:
        skin(k, label, color, ring(outer, inner, w1, w1), mat, inside=behind)
    if side:
        skin(k, label, color, ring(outer, outer, w0, w1), mat, inside=mid)
    # a grossura do buraco olha para dentro dele: a pele do meio, do avesso
    rows = ring(inner, inner, w0, w1)
    loops = [[a[j], a[j + 1], b[j + 1], b[j]] for a, b in zip(rows, rows[1:]) for j in range(n)]
    turn = sum((Vector(q[2]) - Vector(q[0])).cross(Vector(q[3]) - Vector(q[1])).dot(sum((Vector(v) for v in q), Vector()) / 4 - Vector(mid)) for q in loops)
    k.faces("Borracha" if rim else label, rim or color, [q[::-1] for q in loops] if turn > 0 else loops, "" if rim else mat)
    return far


def mirror(points, s):
    return [(s * p[0], *p[1:]) for p in points]


def ribbon(points, width):
    """O contorno de um traço de pincel ao longo de uma linha 2D: grosso no meio e fino nas pontas (o filete)."""
    n, left, right = len(points), [], []
    for i, p in enumerate(points):
        a, b = Vector(points[max(0, i - 1)]), Vector(points[min(n - 1, i + 1)])
        t = (b - a).normalized()
        w = width * (0.18 + 0.82 * math.sin(math.pi * min(1.0, (i + 0.35) / (n - 0.3)))) / 2
        left.append((p[0] - t.y * w, p[1] + t.x * w))
        right.append((p[0] + t.y * w, p[1] - t.x * w))
    return left, right


# ---------------------------------------------------------------- o caminhão

FACE = 24.92  # o z da frente do capô, no meio
HOOD = 6.27  # o tampo (entre o topo do Counter e a base do caixa)
MOUTH = (6.4, 2.5, 5.1)  # a grade: meia largura, de y a y
EYE = (12.7, 3.95)  # o farol: |x|, y
WHEEL = (28.95, 2.15, 2.15)  # a roda: z, y, raio
CAB = 31.0  # onde o capô acaba e a cabine começa

HOOD_PROFILE = [(0.10, 2.1), (0.02, 2.5), (0.0, 3.8), (0.0, 5.1), (0.07, 5.6), (0.26, 6.0), (0.62, 6.22), (1.1, HOOD)]


def nose(x, y):
    """O z da frente do capô no ponto (x, y): ela é um pouco curva de lado a lado."""
    prof = HOOD_PROFILE
    dz = next((a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in zip(prof, prof[1:]) if a[1] <= y <= b[1]), prof[0][0])
    return FACE + dz + 0.3 * (x / 10) ** 2


def hood(k):
    cols = []
    for x, dy, dz in [(-10.55, -0.42, 0.3), (-10.3, -0.12, 0.08), (-9.7, 0, 0), (-6.4, 0, 0), (0, 0, 0), (6.4, 0, 0), (9.7, 0, 0), (10.3, -0.12, 0.08),
                      (10.55, -0.42, 0.3)]:
        col = [(x, y + (dy if y > 5.5 else 0), FACE + z + 0.3 * (x / 10) ** 2 + dz) for z, y in HOOD_PROFILE]
        cols.append(col + [(x, HOOD + dy, CAB + 0.1)])
    skin(k, "Lata", RED, cols, inside=(0, 3, 29), skip={(i, j) for i in (3, 4) for j in (1, 2)})
    # o lado do capô: fecha o vão entre ele e o para-lama
    edge = [(FACE + z + 0.63, y - (0.42 if y > 5.5 else 0)) for z, y in HOOD_PROFILE[2:]]
    for s in (1, -1):
        k.faces("Lata", RED, [[(s * 10.5, y, z) for z, y in [*edge, (CAB, HOOD - 0.42), (CAB, 3.8)]][::s]])
    # as juntas do capô e o filete creme de cada lado do caixa (chatos: o ladrão pisa ali)
    for s in (1, -1):
        for x, w, c in ((4.55, 0.14, RED_D), (9.75, 0.14, RED_D), (5.1, 0.34, CREAM), (5.5, 0.12, YELLOW)):
            k.flat("Risco", c, rect(w, 4.6, s * x, 28.55), HOOD + 0.02)


def grille(k):
    """A boca: moldura cromada, barras em pé e o fundo escuro lá dentro."""
    w, y0, y1 = MOUTH
    cy = (y0 + y1) / 2
    k.faces("Fundo", DARK, [[(-w - 0.1, y0 - 0.2, 25.6), (-w - 0.1, y1 + 0.2, 25.6), (w + 0.1, y1 + 0.2, 25.6), (w + 0.1, y0 - 0.2, 25.6)]])
    path = soft(rect(2 * w + 0.1, y1 - y0 + 0.1, 0, cy), 0.95, 2)
    k.m.loop("Cromo", CHROME, [(x, y, 24.95 + 0.3 * (x / 10) ** 2) for x, y in path], 0.24, depth_radius=0.46, normal=(0, 0, 1), segments=5, material=METAL)
    n = 11
    for i in range(n):
        x = -5.35 + 10.7 * i / (n - 1)
        z = 24.86 + 0.3 * (x / 10) ** 2
        half = 1.32 - (0.18 if abs(x) > 5 else 0)
        rows = [[(x + dx, cy - half, z + dz), (x + dx, cy + half, z + dz)] for dx, dz in ((-0.27, 0.34), (-0.15, 0.0), (0.15, 0.0), (0.27, 0.34))]
        skin(k, "Cromo", CHROME, rows, METAL, inside=(x, cy, z + 2))


def emblem(k):
    """O malote mascarado de asas."""
    at = k.at((0, 5.52, 24.74))
    for s in (1, -1):
        for i, (ln, rise) in enumerate(((3.3, 0.42), (2.75, 0.08), (2.1, -0.24))):
            pts = [(0.35, rise - 0.12), (0.45, rise + 0.16), (ln * 0.62, rise + 0.26), (ln, rise + 0.34), (ln * 0.8, rise + 0.02), (ln * 0.5, rise - 0.12)]
            pts = [(s * x, y) for x, y in pts]
            at.prism("Cromo", CHROME, ccw(pts), 0.2, pos=(0, 0, 0.03 * i + 0.02), mat=METAL)
    at.lathe("Malote", YELLOW, [(0.0, -0.74), (0.5, -0.62), (0.74, -0.2), (0.6, 0.28), (0.24, 0.5), (0.42, 0.78), (0.0, 0.7)], pos=(0, 0, 0.02), scale=(1, 1, 0.42), seg=8)
    face = at.at((0, 0, -0.31), (0, 180, 0))
    face.decal("Mascara", DARK, soft(rect(1.14, 0.36, 0, -0.1), 0.17, 1), 0.0)
    for s in (1, -1):
        face.decal("Olho", WHITE, oval(0.13, 0.11, 6, s * 0.26, -0.1), 0.02)


def filete(k):
    """O filete de caminhoneiro: o arabesco a pincel nos cantos da frente do capô."""
    curl = [(3.9, 5.72), (4.7, 5.46), (5.7, 5.42), (6.6, 5.6), (7.4, 5.82), (8.2, 5.74), (8.7, 5.42), (8.45, 5.1), (8.0, 5.16)]
    leaf = [(5.9, 5.78), (6.6, 5.96), (7.5, 6.02)]
    drop = [(9.1, 5.7), (9.35, 5.3), (9.3, 4.7), (9.05, 4.1), (9.0, 3.4), (9.2, 2.9)]
    for s in (1, -1):
        for line, w in ((curl, 0.2), (leaf, 0.13), (drop, 0.2)):
            left, right = ribbon(line, w)
            rows = [[(s * x, y, nose(x, y) - 0.025) for x, y in side] for side in (left, right)]
            skin(k, "Filete", YELLOW, rows, inside=(0, 4, 40))
        for x, y in ((8.05, 5.44), (9.05, 2.6)):
            pts = [(s * px, py, nose(px, py) - 0.025) for px, py in oval(0.12, 0.12, 6, x, y)]
            k.faces("Filete", YELLOW, [pts if s < 0 else pts[::-1]])


def fender(k, s):
    """O para-lama: a pele acompanha o arco por cima da roda e dobra para baixo do lado de fora."""
    path = [((25.75, 1.7), (-1, -0.2)), ((25.6, 2.6), (-1, -0.04)), ((25.6, 4.1), (-1, 0.16)), ((25.92, 5.08), (-0.84, 0.54)), ((26.6, 5.72), (-0.5, 0.86)),
            ((27.6, 6.0), (-0.12, 0.99)), ((29.0, 6.04), (0, 1)), ((CAB + 0.1, 6.0), (0, 1))]
    across = [(9.9, -0.5), (10.9, -0.08), (12.2, 0.0), (13.6, 0.0), (14.8, -0.26), (15.35, -0.72), (15.5, -1.2)]
    rows = []
    for (z, y), n in path:
        nz, ny = Vector(n).normalized()
        rows.append([(s * x, y + ny * h, z + nz * h) for x, h in across])
    skin(k, "Paralama", CREAM, rows, inside=(s * 12.5, 2.5, 29))
    # a dobra de dentro do arco e a parede do cofre do motor
    lip = [[r[-1], (s * 13.6, r[-1][1], r[-1][2])] for r in rows[1:]]
    skin(k, "Fundo", DARK, lip, inside=(s * 12.5, 8.5, 25.0) if s else None)
    # o friso cromado do arco
    k.m.sweep("Cromo", CHROME, [(r[-1][0] - s * 0.02, r[-1][1], r[-1][2]) for r in rows[1:]], 0.11, segments=4, caps=False, material=METAL)
    k.faces("Fundo", DARK, [[(s * 12.9, 0.02, 25.6), (s * 12.9, 5.7, 25.6), (s * 12.9, 5.7, CAB), (s * 12.9, 0.02, CAB)][::s]])


def wheel(k, s):
    z, y, r = WHEEL
    at = k.at((s * 14.05, y, z), (0, 0, -90 * s))
    at.lathe("Borracha", RUBBER, [(r, -0.6), (r, 0.6), (r * 0.9, 0.98), (r * 0.64, 1.04), (r * 0.62, 0.7)], seg=14)
    at.lathe("Aro", YELLOW, [(r * 0.64, 0.9), (r * 0.59, 1.12), (r * 0.46, 0.86)], seg=12)
    at.dome("Cromo", CHROME, r * 0.25, 0.44, pos=(0, 0.9, 0), seg=6, rings=2, mat=METAL)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        at.lathe("Cromo", CHROME, [(0.13, 0.0), (0.0, 0.16)], pos=(r * 0.37 * math.cos(a), 0.87, r * 0.37 * math.sin(a)), seg=4, mat=METAL)


def headlight(k, s):
    """O farol redondo na ponta do para-lama, com a pestana vermelha que deixa o caminhão com cara de malandro."""
    at = k.at((s * EYE[0], EYE[1], 25.95), (-90, 0, 0))
    at.lathe("Cromo", CHROME, [(1.5, 0.0), (1.68, 0.95), (1.52, 1.26), (1.26, 1.2)], seg=14, mat=METAL)
    at.dome("Farol", GLASS, 1.3, 0.2, pos=(0, 1.16, 0), seg=12, rings=1)
    at.dome("Lampada", LAMP, 0.6, 0.14, pos=(0, 1.3, 0), seg=10, rings=1, mat=NEON)
    lid = []
    for i in range(9):
        a = math.radians(14 + 152 * i / 8)
        c, q = math.cos(a), math.sin(a)
        drop = 0.34 * math.sin(math.radians(180 * i / 8))  # a aba avança mais no meio
        lid.append([(s * EYE[0] + 1.68 * c, EYE[1] + 1.68 * q, 25.6), (s * EYE[0] + 1.86 * c, EYE[1] + 1.86 * q, 24.95), (s * EYE[0] + 1.8 * c, EYE[1] + 1.8 * q, 24.72 - drop * 0.8),
                    (s * EYE[0] + 1.5 * c, EYE[1] + 1.5 * q - drop * 0.9, 24.74 - drop * 0.8)])
    skin(k, "Lata", RED, lid, inside=(s * EYE[0], EYE[1] - 1, 26.5))


def bumper(k):
    """O para-choque: uma peça só, de canto redondo, com a tábua creme da frase (o texto é a placa do jogo, 0,1 na frente dela)."""
    path = [(11.9, 24.52, (0, 1)), (13.3, 24.66, (-0.2, 1)), (14.55, 25.1, (-0.55, 0.85)), (15.3, 25.85, (-0.88, 0.5)), (15.55, 26.7, (-1, 0))]
    path = [(-x, z, (-nx, nz)) for x, z, (nx, nz) in path[::-1]] + path
    cut = [(0.85, 0.5), (0.26, 0.5), (0.0, 0.74), (0.0, 2.06), (0.26, 2.3), (0.85, 2.3)]
    rows = []
    for x, z, n in path:
        nx, nz = Vector(n).normalized()
        rows.append([(x + nx * d, y, z + nz * d) for d, y in cut])
    skin(k, "Cromo", CHROME, rows, METAL, inside=(0, 1.4, 28))
    for row, s in ((rows[0], -1), (rows[-1], 1)):
        k.faces("Cromo", CHROME, [row if s > 0 else row[::-1]], METAL)
    b = interiors.BUMPER
    w, h = b["size"][0] + 0.4, b["size"][1] + 0.06
    at = k.at((0, b["y"] + b["size"][1] / 2, 24.52), (0, 180, 0))
    at.decal("Tabua", CREAM, soft(rect(w, h), 0.3, 2), 0.02)
    # a faixa refletiva vermelha e branca nas curvas
    for s in (1, -1):
        for i in range(3):
            a, b2 = 0.08 + 0.32 * i, 0.08 + 0.32 * i + 0.19
            p0, p1 = path[-5][:2] if s > 0 else path[4][:2], path[-4][:2] if s > 0 else path[3][:2]

            def at_(t, y):
                return (p0[0] + (p1[0] - p0[0]) * t, y, p0[1] + (p1[1] - p0[1]) * t - 0.02)

            q = [at_(a, 0.8), at_(a + 0.12, 2.0), at_(b2 + 0.12, 2.0), at_(b2, 0.8)]
            k.faces("Lata", RED, [q if s > 0 else q[::-1]])
    # embaixo dele, a escuridão (sem isto se via o outro lado da loja por baixo do caminhão)
    k.faces("Fundo", DARK, [[(-12.9, 0.02, 25.6), (-12.9, 2.4, 25.6), (12.9, 2.4, 25.6), (12.9, 0.02, 25.6)]])


def lean(y):
    """O z do para-brisa: ele deita um pouco para trás."""
    return CAB + 0.01 + 0.045 * (y - 6.0)


def cab(k):
    """A cabine: o para-brisa sem vidro, com a borracha escura, o teto creme com as cinco luzinhas, o quebra-sol e as portas."""
    outer = soft([(-13.9, 5.6), (13.9, 5.6), (13.6, 13.9), (-13.6, 13.9)], [0.3, 0.3, 1.2, 1.2], 2)
    inner = soft([(-12.3, 6.95), (12.3, 6.95), (11.9, 13.1), (-11.9, 13.1)], [0.8, 0.8, 1.6, 1.6], 2)
    frame(k, "Lata", RED, outer, inner, lambda u, v, w: (u, v, lean(v) + w), 0.0, 0.5, rim=RUBBER, side=False)
    # o teto, em gomo, com o forro
    sec = [(30.75, 13.66), (30.45, 14.02), (30.6, 14.58), (31.3, 14.95), (32.7, 14.95), (33.35, 14.58), (33.5, 14.02), (33.45, 13.66)]
    rows = []
    for x, q in ((-14.5, 0.3), (-14.25, 0.66), (-13.3, 0.92), (-11.6, 1.0), (11.6, 1.0), (13.3, 0.92), (14.25, 0.66), (14.5, 0.3)):
        rows.append([(x, 13.66 + (y - 13.66) * q, 32.0 + (z - 32.0) * (0.75 + 0.25 * q)) for z, y in sec])
    skin(k, "Lata", RED, rows, inside=(0, 13.7, 32))
    for row, s in ((rows[0], -1), (rows[-1], 1)):
        k.faces("Lata", RED, [row[::-1] if s > 0 else row])
    k.faces("Forro", CREAM, [[(-14.4, 13.66, 30.8), (14.4, 13.66, 30.8), (14.4, 13.66, 33.4), (-14.4, 13.66, 33.4)]])
    for x in (-10.4, -5.2, 0, 5.2, 10.4):
        k.dome("Pisca", AMBER, 0.42, 0.34, pos=(x, 14.42, 30.6), rot=(-66, 0, 0), scale=(1.35, 1, 0.8), seg=8, rings=1, mat=NEON)
    # o quebra-sol: a aba na testa do teto, por cima da tela do caixa
    top = [[(x, 14.12 - 0.0012 * x * x, 30.62), (x, 13.86 - 0.0014 * x * x, 29.62), (x, 13.72 - 0.0014 * x * x, 29.66), (x, 13.86 - 0.0012 * x * x, 30.7)] for x in (-12.4, -8, 0, 8, 12.4)]
    skin(k, "Quebra", CREAM, top, inside=(0, 13.85, 30.3))
    for s in (1, -1):
        door(k, s)


def door(k, s):
    """A porta: só o pedaço da frente dela, com a janela, a maçaneta, o estribo e o tanque; do lado de fora, o retrovisor e o escapamento."""
    out = soft([(30.95, 2.2), (33.5, 2.2), (33.5, 13.7), (31.2, 13.7)], 0.35, 1)
    hole = soft([(31.6, 7.5), (33.0, 7.5), (33.0, 12.6), (31.75, 12.6)], 0.4, 1)
    frame(k, "Lata", RED, out, hole, lambda u, v, w: (s * w, v, u), 14.4, 13.4, rim=RUBBER)
    k.box("Cromo", CHROME, (0.18, 0.24, 0.9), pos=(s * 14.5, 6.4, 32.8), mat=METAL)
    k.box("Friso", CREAM, (0.08, 0.5, 2.3), pos=(s * 14.42, 5.3, 32.25))
    k.cyl("Aco", STEEL, 2.3, 0.72, pos=(s * 14.3, 1.25, 32.3), axis="Z", seg=10, mat=METAL)
    # o retrovisor: a concha cromada para quem entra, o espelho para o motorista
    k.wire("Borracha", RUBBER, [(s * 14.3, 12.3, 31.6), (s * 15.4, 12.0, 30.9), (s * 15.4, 8.9, 30.9), (s * 14.3, 8.6, 31.5)], 0.1, seg=4)
    glass = k.at((s * 15.6, 10.45, 30.75), (0, 8 * s, 0))
    glass.lathe("Cromo", CHROME, [(0.8, -0.3), (0.98, -0.06), (0.86, 0.24)], rot=(90, 0, 0), scale=(0.86, 1, 1.72), seg=12, mat=METAL)
    glass.decal("Espelho", PIGEON_L, oval(0.62, 1.34, 12), 0.26)
    # o escapamento em pé
    k.lathe("Cromo", CHROME, [(0.36, 2.0), (0.36, 14.6), (0.0, 14.5)], pos=(s * 15.05, 0, 32.75), seg=7, mat=METAL)
    k.lathe("Aco", STEEL, [(0.4, 4.2), (0.52, 4.5), (0.52, 9.1), (0.4, 9.4)], pos=(s * 15.05, 0, 32.75), seg=7, mat=METAL)


def cockpit(k):
    """Por dentro da cabine, o que se vê de trás do balcão e pelo para-brisa: o painel, o volante, os relógios, a alavanca e o estofado."""
    sec = [(CAB + 0.3, 6.95), (31.45, 6.86), (31.72, 6.5), (31.7, 5.9), (31.4, 5.3), (CAB, 5.1)]
    skin(k, "Lata", RED, [[(x, y, z) for z, y in sec] for x in (-13.4, 13.4)], inside=(0, 6, 30))
    k.wire("Cromo", CHROME, [(-13.4, 5.24, 31.42), (13.4, 5.24, 31.42)], 0.13, seg=3, mat=METAL)
    # o estofado de gomos, um caramelo e um creme, do painel até o chão
    n = 13
    w = 26.6 / n
    for i in range(n):
        x0 = -13.3 + i * w
        rows = [[(x0 + w * f, y, CAB + d) for y in (0.06, 5.2)] for f, d in ((0.0, 0.05), (0.16, 0.34), (0.5, 0.46), (0.84, 0.34), (1.0, 0.05))]
        skin(k, "Estofado", CREAM if i % 2 else VINYL, rows, inside=(x0 + w / 2, 2.5, 25))
    # o porta-luvas, com a flanela para fora
    k.at((8.2, 6.2, 31.73), (-3, 0, 0)).slab("Lata", CREAM, soft(rect(4.4, 0.92), 0.2, 1), 0.12, r=0.04)
    k.box("Cromo", CHROME, (0.9, 0.14, 0.12), pos=(8.2, 6.45, 31.86), mat=METAL)
    k.faces("Lata", RED, [[(9.3, 5.76, 31.84), (10.3, 5.76, 31.84), (10.1, 4.9, 31.8), (9.6, 4.7, 31.84), (9.35, 5.0, 31.86)]])
    at = k.at((-7.6, 7.35, 31.72), (62, 0, 0))
    at.torus("Borracha", RUBBER, 1.18, 0.14, seg=14, tseg=4)
    for a in (90, 210, 330):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.wire("Cromo", CHROME, [tuple(at.spot(0, -0.1, 0)), tuple(at.spot(1.14 * c, 0, 1.14 * q))], 0.1, seg=3, mat=METAL)
    at.lathe("Cromo", CHROME, [(0.3, -0.5), (0.36, 0.0), (0.0, 0.12)], seg=6, mat=METAL)
    for x, r in ((-9.7, 0.34), (-5.5, 0.34), (-4.6, 0.26)):
        dial = k.at((x, 6.28, 31.75), (-8, 0, 0))
        dial.decal("Relogio", WHITE, oval(r, r, 10), 0.03)
        dial.decal("Relogio2", DARK, [(-0.04, -0.04), (0.04, 0.0), (r * 0.6, r * 0.62)], 0.05)
    k.box("Fundo", DARK, (1.9, 0.62, 0.2), pos=(0, 6.2, 31.74), rot=(-8, 0, 0))
    k.at((0.2, 6.24, 31.85), (-8, 0, 0)).decal("Pisca", AMBER, rect(1.1, 0.26), 0.02, NEON)
    # a alavanca de câmbio com a bola de resina
    k.wire("Cromo", CHROME, [(-4.0, 3.2, 31.3), (-3.9, 5.2, 31.9), (-4.1, 5.9, 32.0)], 0.09, seg=4, mat=METAL)
    k.ball("Bola", YELLOW, 0.34, pos=(-4.12, 6.2, 32.0), seg=6, rings=4)


def balcao():
    m = lp.Model("BalcaoPosto", LIMITS["BalcaoPosto"] + 200, view=(0.5, 0.35, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m)
    hood(k)
    grille(k)
    emblem(k)
    filete(k)
    for s in (1, -1):
        fender(k, s)
        wheel(k, s)
        headlight(k, s)
    bumper(k)
    cab(k)
    cockpit(k)
    m.pivot()
    return m


# ---------------------------------------------------------------- o pombo cabeçudo

def vivo():
    m = lp.Model("VivoPosto", LIMITS["VivoPosto"], view=(0.4, 0.3, -1.0), sharp=lp.ORGANIC_ANGLE)
    (label, (at, axis)), = interiors.LIVE["Posto"]["parts"].items()
    m.spin(label, at, axis)
    x, y, z = at
    k = Kit(m).at((x, HOOD, z), (0, -14, 0))
    k.lathe("Base", CHROME, [(1.0, 0.0), (1.0, 0.14), (0.8, 0.26), (0.0, 0.26)], seg=12, mat=METAL)
    k.lathe("Corpo", PIGEON, [(0.0, 0.2), (0.6, 0.34), (0.82, 0.8), (0.62, 1.32), (0.3, 1.66)], seg=10)
    k.ball("Peito", PIGEON_L, 0.56, pos=(0, 0.92, -0.42), scale=(0.9, 1.05, 0.72), seg=8, rings=5)
    for s in (1, -1):
        k.ball("Corpo", PIGEON, 0.5, pos=(s * 0.72, 0.9, 0.1), scale=(0.36, 1.0, 0.8), rot=(14, 0, s * 12), seg=7, rings=4)
    k.prism("Corpo", PIGEON, [(-0.34, 0.5), (0.34, 0.5), (0.46, 1.35), (-0.46, 1.35)], 0.16, pos=(0, 0.62, 0), rot=(-24, 0, 0), plane="XZ")
    h = Kit(m).at((x, y, z), (0, -14, 0), 1.16)
    h.ball(label, PIGEON, 1.06, pos=(0, 0.82, 0), scale=(1.0, 0.94, 0.96), seg=12, rings=8)
    h.lathe(label, DARK, [(0.98, 0.0), (1.07, 0.16), (1.06, 0.42), (0.97, 0.56)], pos=(0, 0.52, 0), scale=(1.0, 1.0, 0.97), seg=12)
    for s in (1, -1):
        eye = h.at((s * 0.4, 0.84, -0.97), (0, 180 - 20 * s, 0))
        eye.decal(label, WHITE, oval(0.27, 0.23, 9), 0.05)
        eye.decal(label, DARK, oval(0.11, 0.13, 7, -s * 0.06, -0.02), 0.07)
    h.lathe(label, BEAK, [(0.24, 0.0), (0.16, 0.34), (0.0, 0.56)], pos=(0, 0.44, -0.94), rot=(-104, 0, 0), scale=(1.1, 1, 0.8), seg=7)
    # o boné de caminhoneiro: a frente creme, a rede vermelha atrás e a aba
    h.lathe(label, RED, [(1.1, 0.0), (1.1, 0.24), (0.92, 0.62), (0.5, 0.86), (0.0, 0.92)], pos=(0, 1.14, 0), scale=(1, 1, 0.98), seg=12)
    h.prism(label, RED, soft([(-0.86, -0.7), (0.86, -0.7), (0.62, -1.72), (-0.62, -1.72)], 0.4, 2), 0.12, pos=(0, 1.2, 0), rot=(6, 0, 0), plane="XZ")
    h.at((0, 1.5, -1.02), (0, 180, 0)).decal(label, WHITE, soft(rect(0.86, 0.46), 0.16, 1), 0.03)
    m.pivot()
    return m


# ---------------------------------------------------------------- o piso

HALL = 41.92  # até a parede, de cada lado
FRONT, END = 2.1, shops.PARTITION_D["Posto"] - shops.PARTITION_T / 2  # da parede da vitrine até a divisória
BASE, SLAB, PAINT, TOP = 0.072, 0.1, 0.12, 0.138  # as camadas do piso: a junta, a placa, a pintura e o ferro da canaleta


def furniture():
    """[(x0, x1, z0, z1)] do que fica no chão da loja: ninguém vê o piso embaixo."""
    out = [(-12.6, 12.6, 25.8, 30.9)]
    for it in interiors.LAYOUT["Posto"]:
        u0, u1, y0, _, d0, d1 = interiors.box(it)
        if y0 < 0.2 and it["solid"]:
            out.append((u0, u1, d0, d1))
    return out


def blob_outline(r, seed, n=16, squash=0.7):
    rng = random.Random(seed)
    a, b = rng.uniform(0, 6), rng.uniform(0, 6)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        q = r * (1 + 0.16 * math.sin(2 * t + a) + 0.13 * math.sin(3 * t + b))
        out.append((q * math.cos(t), squash * q * math.sin(t)))
    return out


def piso():
    m = lp.Model("PisoPosto", LIMITS["PisoPosto"], view=(0.2, 1.0, -0.5))
    k, rng, busy = Kit(m), random.Random(7), furniture()

    def hidden(x0, x1, z0, z1):
        return any(b[0] <= x0 and x1 <= b[1] and b[2] <= z0 and z1 <= b[3] for b in busy)

    def tile(label, color, x0, x1, z0, z1, y):
        if not hidden(x0, x1, z0, z1):
            k.flat(label, color, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y)

    tile("Junta", JOINT, -HALL, HALL, FRONT, END - 0.05, BASE)
    # a barra quadriculada em volta do salão
    edge = 2.0
    for i in range(42):
        x0 = -HALL + i * 2 * HALL / 42
        x1 = x0 + 2 * HALL / 42
        for z0, odd in ((FRONT, 0), (END - 0.05 - edge, 1)):
            tile("Escuro" if i % 2 == odd else "Placa", RUBBER if i % 2 == odd else SLABS[0], x0, x1, z0, z0 + edge, SLAB)
    n = 25
    z_in, z_out = FRONT + edge, END - 0.05 - edge
    for i in range(n):
        z0, z1 = z_in + i * (z_out - z_in) / n, z_in + (i + 1) * (z_out - z_in) / n
        for x0, odd in ((-HALL, 1), (HALL - edge, 0)):
            tile("Escuro" if i % 2 == odd else "Placa", RUBBER if i % 2 == odd else SLABS[0], x0, x0 + edge, z0, z1, SLAB)
    # as placas de concreto, com a junta aberta (é o fundo mais escuro que aparece)
    nx, nz, gap = 19, 12, 0.09
    w, d = 2 * (HALL - edge) / nx, (z_out - z_in) / nz
    for i in range(nx):
        for j in range(nz):
            x0, z0 = -HALL + edge + i * w, z_in + j * d
            tile("Placa", SLABS[1] if rng.random() < 0.36 else SLABS[0], x0 + gap, x0 + w - gap, z0 + gap, z0 + d - gap, SLAB)
    # a vaga do caminhão: as duas linhas e a zebra na frente do para-choque
    for s in (1, -1):
        tile("Faixa", YELLOW, s * 17.6 - 0.28, s * 17.6 + 0.28, 5.0, 34.4, PAINT)
    count, z0, z1 = 15, 21.5, 22.7
    step = 34.4 / count
    for i in range(count):
        x0 = -17.2 + i * step
        k.flat("Faixa", YELLOW, [(x0, z0), (x0 + step * 0.5, z0), (x0 + step * 0.95, z1), (x0 + step * 0.45, z1)], PAINT)
    # a canaleta de ferro no caminho de quem entra
    c0, c1 = 15.0, 16.3
    tile("Junta", JOINT, -16.4, 16.4, c0 + 0.16, c1 - 0.16, PAINT)
    for z in (c0, c1 - 0.18):
        tile("Ferro", STEEL, -16.6, 16.6, z, z + 0.18, TOP)
    for i in range(30):
        x = -16.4 + (i + 0.5) * 32.8 / 30
        tile("Ferro", STEEL, x - 0.27, x + 0.27, c0 + 0.18, c1 - 0.18, TOP)
    # a marca dos pneus: ele entrou pela porta, espremido
    for s in (1, -1):
        for off in (-0.42, 0.42):
            for a, b in ((3.0, 14.8), (16.5, 21.3)):
                rows = []
                for i in range(6):
                    z = a + (b - a) * i / 5
                    t = min(1.0, max(0.0, (z - 3) / 19))
                    x = 4.6 + 9.4 * t * t * (3 - 2 * t)
                    rows.append([(s * (x + off - 0.3), PAINT, z), (s * (x + off + 0.3), PAINT, z)])
                skin(k, "Junta", JOINT, rows, inside=(0, -50, 12))
    # a poça de óleo, com o brilho, e as pegadas do pombo que pisou nela
    ox, oz = 7.2, 19.2
    k.flat("Junta", JOINT, [(ox + x, oz + z) for x, z in blob_outline(1.7, 3)], PAINT)
    k.flat("Junta", JOINT, [(ox - 2.5 + x, oz + 0.6 + z) for x, z in blob_outline(0.42, 5, 8)], PAINT)
    k.flat("Ferro", STEEL, [(ox - 0.9, oz + 0.1), (ox - 0.5, oz + 0.56), (ox + 0.3, oz + 0.66), (ox - 0.4, oz + 0.36)], TOP)
    way = [(ox + 1.6, oz + 0.4), (ox + 5.6, oz + 1.0), (ox + 9.4, oz + 3.4), (ox + 12.2, oz + 8.0), (ox + 13.4, oz + 14.6)]  # contorna o para-choque e vai ver os itens
    line = [p for p, _ in along([(x, 0.0, z) for x, z in way], 1.6)]
    for i, (a, b) in enumerate(zip(line, line[1:])):
        yaw = math.atan2(b[0] - a[0], b[2] - a[2])
        side = 0.3 * (1 if i % 2 else -1)
        px, pz = a[0] + math.cos(yaw) * side, a[2] - math.sin(yaw) * side
        for turn, ln in ((0, 0.6), (38, 0.5), (-38, 0.5), (180, 0.24)):
            t = yaw + math.radians(turn)
            dx, dz = math.sin(t), math.cos(t)
            k.flat("Junta", JOINT, [(px - dz * 0.05, pz + dx * 0.05), (px + dz * 0.05, pz - dx * 0.05), (px + dx * ln, pz + dz * ln)], PAINT)
    m.pivot()
    return m


# ---------------------------------------------------------------- as paredes e o teto

FRIDGE = (35.1, 46.9)  # o trecho da parede dos lados que as geladeiras tapam
COFFEE = (7.3, 12.7)  # e o da cafeteira, só na parede de -x
SHEET = 5.55  # o alto da telha: o cartaz de óleo começa em 6


def wall_runs(s):
    """[(z0, z1)] da parede do lado `s` que fica à vista atrás dos móveis altos."""
    cuts = [FRIDGE] if s > 0 else [COFFEE, FRIDGE]
    edges = [2.35, *(z for c in cuts for z in c), END - 0.05]
    return list(zip(edges[::2], edges[1::2]))


def sheets(k, s):
    """A telha ondulada até a altura da cintura, com a cantoneira amarela em cima."""
    pitch, deep = 1.55, 0.24
    for z0, z1 in wall_runs(s):
        rows, z = [], z0
        while z < z1 - 0.05:
            for f, d in ((0.0, 0.03), (0.42, 0.03), (0.56, deep), (0.9, deep)):
                rows.append([(s * (HALL - d), y, min(z + pitch * f, z1)) for y in (0.02, SHEET)])
            z += pitch
        rows.append([(s * (HALL - 0.03), y, z1) for y in (0.02, SHEET)])
        skin(k, "Telha", GREEN, rows, METAL, inside=(s * 90, 3, 28))
        k.box("Cantoneira", YELLOW, (0.42, 0.34, z1 - z0), pos=(s * (HALL - 0.21), SHEET + 0.12, (z0 + z1) / 2))


def column(k, s, z):
    """A coluna de aço do galpão, com o pé zebrado."""
    x = s * (HALL - 0.5)
    k.box("Aco", GREEN_D, (0.3, 16.6, 1.3), pos=(x - s * 0.48, 8.3, z), r=0.08, mat=METAL)
    k.box("Aco", GREEN_D, (0.9, 16.6, 0.4), pos=(x, 8.3, z), mat=METAL)
    for i in range(4):
        y = 0.4 + 0.9 * i
        k.faces("Cantoneira" if i % 2 == 0 else "Borracha", YELLOW if i % 2 == 0 else RUBBER,
                [[(x - s * 0.65, y + a, z + b) for a, b in ((0, -0.66 * s), (0, 0.66 * s), (0.9 + 0, 0.66 * s), (0.9, -0.66 * s))][::-1]])


def truss(k, z):
    """A tesoura do telhado: a barra de cima reta, a de baixo em arco e o ziguezague no meio."""
    n = 9

    def low(x):
        return 14.7 + 1.5 * (1 - (x / 41) ** 2)

    xs = [-41 + 82 * i / n for i in range(n + 1)]
    # em volta das barras só o que se vê de baixo: a face de cima fica virada para o forro
    skin(k, "Aco", GREEN_D, [[(x, low(x) + a, z + b) for a, b in ((0.24, -0.24), (-0.24, -0.24), (-0.24, 0.24), (0.24, 0.24))] for x in xs], METAL, inside=(0, 19, z))
    skin(k, "Aco", GREEN_D, [[(x, 17.55 + a, z + b) for a, b in ((0.2, -0.25), (-0.2, -0.25), (-0.2, 0.25), (0.2, 0.25))] for x in (-41.8, 41.8)], METAL, inside=(0, 21, z))
    line = []
    for i in range(n):
        line += [(xs[i], low(xs[i])), ((xs[i] + xs[i + 1]) / 2, 17.4)]
    line.append((xs[-1], low(xs[-1])))
    for a, b in zip(line, line[1:]):
        k.wire("Aco", GREEN_D, [(*a, z), (*b, z)], 0.18, seg=3, mat=METAL)


def duct(k):
    """O duto de ar redondo, com as emendas e as bocas."""
    x, y, r = 32.6, 13.35, 0.95
    k.wire("Duto", STEEL, [(x, y, 2.1), (x, y, END - 0.05)], r, seg=12, mat=METAL)
    for i in range(7):
        z = 6.0 + i * 7.4
        k.at((x, y, z), (90, 0, 0)).lathe("Cromo", CHROME, [(r, -0.3), (r + 0.14, 0.0), (r, 0.3)], seg=12, mat=METAL)
        if i % 2:
            k.box("Cromo", CHROME, (0.16, 3.4, 0.36), pos=(x, y + 2.6, z), mat=METAL)
    for z in (9.7, 25.1, 51.9):
        q = k.at((x - 0.55, y - 0.62, z), (0, 0, -42))
        q.box("Cromo", CHROME, (1.5, 0.7, 2.3), mat=METAL)
        for i in range(3):
            q.quad("Borracha", RUBBER, 1.1, 0.34, pos=(0, -0.37, -0.7 + 0.7 * i), rot=(90, 0, 0))


def tires(k):
    """Os pneus pendurados na parede, cada um no seu gancho amarelo."""
    s = 1
    for z, y, r in ((9.0, 10.4, 1.95), (13.4, 11.2, 1.7), (22.2, 10.4, 1.95)):
        at = k.at((s * (HALL - 0.62), y, z), (0, 0, 90 * s))
        at.lathe("Borracha", RUBBER, [(r, -0.55), (r, 0.26), (r * 0.86, 0.55), (r * 0.6, 0.3)], seg=14)
        at.lathe("Cantoneira", YELLOW, [(r * 0.6, 0.28), (r * 0.4, 0.42)], seg=10)
        at.dome("Cromo", CHROME, r * 0.17, 0.2, pos=(0, 0.42, 0), seg=6, rings=1, mat=METAL)
        k.box("Aco", GREEN_D, (1.14, 0.26, 0.5), pos=(s * (HALL - 0.57), y - r - 0.1, z), mat=METAL)


def hubcaps(k):
    """A coleção de calotas: nenhuma igual à outra (nem o dono)."""
    s = -1
    for i, (z, y, r, spokes) in enumerate(((20.4, 9.4, 1.2, 5), (23.3, 10.6, 1.45, 8), (20.8, 12.4, 1.35, 6), (23.7, 13.8, 1.1, 4))):
        at = k.at((s * (HALL - 0.1), y, z), (0, 0, 90 * s))
        at.lathe("Cromo", CHROME, [(r, 0.02), (r * 0.86, 0.32), (r * 0.74, 0.18)], seg=12, mat=METAL)
        color = (RED, YELLOW, GREEN, CREAM)[i]
        for t in range(spokes):
            a = 2 * math.pi * t / spokes + i
            pts = [(r * q * math.cos(a + d), r * q * math.sin(a + d)) for q, d in ((0.26, -0.3), (0.7, -0.16), (0.7, 0.16), (0.26, 0.3))]
            at.faces("Calota", color, [[(x, 0.21, z_) for x, z_ in ccw(pts)[::-1]]])
        at.dome("Cromo", CHROME, r * 0.24, 0.24, pos=(0, 0.18, 0), seg=8, rings=1, mat=METAL)


def crate_tools(k):
    """O painel de ferramentas na divisória, em cima da prateleira de óleo: o contorno pintado de cada uma e a ferramenta por cima."""
    x0, y0 = 18.0, 11.5
    board = k.at((x0, y0, END - 0.02), (0, 180, 0))  # o frame de quem olha para a parede: +x para a direita da tela
    board.slab("Painel", CREAM, soft(rect(16.4, 5.9), 0.5, 2), 0.3, pos=(0, 0, 0.16), r=0.1)
    board.slab("Cantoneira", YELLOW, soft(rect(15.4, 4.9), 0.3, 1), 0.12, pos=(0, 0, 0.34))
    z, up = 0.41, 0.5

    def outline(pts, grow=0.17):
        """O contorno pintado: a mesma figura, um pouco maior."""
        pts, n, out = ccw(pts), len(pts), []
        for i in range(n):
            a, p, b = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
            n0, n1 = (p - a).normalized(), (b - p).normalized()
            d = Vector((n0.y + n1.y, -n0.x - n1.x))
            d = d / max(0.35, d.length_squared / 2)
            out.append((p.x + d.x * grow, p.y + d.y * grow))
        board.decal("Borracha", RUBBER, out, z)

    def tool(label, color, pts, mat="", depth=0.2, paint=True):
        if paint:
            outline(pts)
        board.prism(label, color, ccw(pts), depth, pos=(0, 0, up), mat=mat)

    def move(pts, dx, dy, turn=0.0):
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return [(dx + x * c - y * q, dy + x * q + y * c) for x, y in pts]

    # a chave de boca
    jaw = [(-0.22, -1.5), (0.22, -1.5), (0.24, 0.8), (0.62, 1.15), (0.62, 1.8), (0.26, 1.95), (0.2, 1.4), (-0.2, 1.4), (-0.26, 1.95), (-0.62, 1.8), (-0.62, 1.15), (-0.24, 0.8)]
    tool("Cromo", CHROME, move(jaw, -6.7, -0.2), METAL)
    # o martelo
    tool("Cabo", VINYL, move([(-0.2, -1.9), (0.2, -1.9), (0.17, 1.05), (-0.17, 1.05)], -4.7, 0.0))
    tool("Aco", STEEL, move([(-0.95, 1.0), (0.75, 1.0), (0.95, 0.9), (0.95, 1.75), (0.75, 1.65), (-0.3, 1.65), (-1.05, 1.95)], -4.7, 0.0), METAL)
    # a chave de fenda
    tool("Calota", RED, move([(-0.34, 0.2), (0.34, 0.2), (0.4, 1.7), (0.2, 1.95), (-0.2, 1.95), (-0.4, 1.7)], -2.9, 0))
    tool("Cromo", CHROME, move([(-0.1, -1.6), (0.1, -1.6), (0.1, 0.2), (-0.1, 0.2)], -2.9, 0), METAL)
    # o serrote
    tool("Cromo", CHROME, move([(-1.5, -0.6), (1.1, -0.3), (1.1, 0.75), (-1.5, 0.05)], -0.2, 0.9), METAL)
    tool("Cabo", VINYL, move([(1.05, -0.5), (1.95, -0.5), (1.9, 0.9), (1.05, 0.9)], -0.2, 0.9))
    # o alicate
    tool("Calota", RED, move([(-0.62, -1.4), (-0.34, -1.4), (0.02, -0.2), (0.36, -1.4), (0.64, -1.4), (0.36, 0.3), (0.3, 1.0), (-0.3, 1.0), (-0.36, 0.3)], -0.9, -1.0, 90))
    # a chave de roda em cruz
    tool("Aco", STEEL, move([(-0.17, -1.8), (0.17, -1.8), (0.17, -0.17), (1.5, -0.17), (1.5, 0.17), (0.17, 0.17), (0.17, 1.8), (-0.17, 1.8), (-0.17, 0.17), (-1.5, 0.17),
                             (-1.5, -0.17), (-0.17, -0.17)], 3.1, 0.0, 20), METAL)
    # a que falta: só o contorno do pé de cabra
    bar = [(-0.2, -1.9), (0.2, -1.9), (0.2, 1.1), (0.45, 1.5), (1.0, 1.45), (1.2, 1.0), (1.5, 1.15), (1.2, 1.85), (0.4, 1.95), (-0.12, 1.55)]
    outline(move(bar, 5.7, 0.0), 0.1)
    for dx, dy in ((-7.7, 2.45), (7.7, 2.45), (-7.7, -2.45), (7.7, -2.45)):
        board.at((dx, dy, 0.31)).lathe("Cromo", CHROME, [(0.16, 0.0), (0.0, 0.1)], rot=(90, 0, 0), seg=5, mat=METAL)


def brand(k):
    """O emblema da oficina na divisória: o malote mascarado de asas, grande, com a chave e o pé de cabra cruzados atrás."""
    at = k.at((-1.2, 11.2, END - 0.05), (0, 180, 0), 1.0)
    at.decal("Telha", GREEN, oval(3.6, 3.6, 20), 0.3, METAL)
    ring = [[at.spot(q * x, q * y, z) for x, y in [*oval(1, 1, 20), (1, 0)]] for q, z in ((3.9, 0.05), (3.78, 0.42), (3.42, 0.42))]
    skin(Kit(k.m), "Cantoneira", YELLOW, [[tuple(p) for p in r] for r in ring], inside=tuple(at.spot(0, 0, -30)))
    for s in (1, -1):
        for i, (ln, rise) in enumerate(((5.6, 0.75), (4.7, 0.12), (3.7, -0.44))):
            pts = [(0.6, rise - 0.2), (0.75, rise + 0.3), (ln * 0.62, rise + 0.5), (ln, rise + 0.7), (ln * 0.82, rise + 0.06), (ln * 0.5, rise - 0.2)]
            at.prism("Painel", CREAM, ccw([(s * x, y) for x, y in pts]), 0.26, pos=(0, 0, 0.5 + 0.05 * i))
    at.lathe("Cantoneira", YELLOW, [(0.0, -1.7), (1.15, -1.45), (1.72, -0.5), (1.4, 0.65), (0.55, 1.15), (0.95, 1.8), (0.0, 1.62)], pos=(0, 0, 0.72), scale=(1, 1, 0.4), seg=10)
    at.decal("Borracha", RUBBER, soft(rect(2.7, 0.86, 0, -0.24), 0.42, 2), 1.43)
    for s in (1, -1):
        at.decal("Olho", WHITE, oval(0.32, 0.27, 9, s * 0.62, -0.24), 1.46)
        at.decal("Borracha", RUBBER, oval(0.13, 0.14, 7, s * 0.56, -0.26), 1.48)


def stripes(k):
    """A faixa de oficina pintada em volta da sala, por cima da telha: uma larga verde e um fio amarelo."""
    for y0, y1, label, color in ((7.25, 8.05, "Telha", GREEN), (8.25, 8.45, "Cantoneira", YELLOW)):
        mat = METAL if color == GREEN else ""
        for s in (1, -1):
            for z0, z1 in ((2.4, 25.3), (30.7, FRIDGE[0]), (FRIDGE[1], END)):
                at = k.at((s * (HALL - 0.05), (y0 + y1) / 2, (z0 + z1) / 2), (0, -90 * s, 0))
                at.quad(label, color, z1 - z0, y1 - y0, mat=mat)
        for x0, x1 in ((-HALL, shops.PASSAGE[0] - 0.8), (shops.PASSAGE[1] + 0.8, HALL)):  # o vão da divisória fica no meio
            k.at(((x0 + x1) / 2, (y0 + y1) / 2, END - 0.09), (0, 180, 0)).quad(label, color, x1 - x0, y1 - y0, mat=mat)


def salao():
    m = lp.Model("SalaoPosto", LIMITS["SalaoPosto"] + 200, view=(0.1, 0.4, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m)
    for s in (1, -1):
        sheets(k, s)
        for z in (18.0, 33.8):
            column(k, s, z)
    for z in (18.0, 33.8, 45.5):
        truss(k, z)
    stripes(k)
    duct(k)
    tires(k)
    hubcaps(k)
    crate_tools(k)
    brand(k)
    m.pivot()
    return m


def build():
    return [balcao(), piso(), salao(), vivo()]


if __name__ == "__main__":
    lp.run(build)
