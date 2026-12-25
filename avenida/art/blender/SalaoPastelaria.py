"""A Pastelaria por dentro, "barraca de feira de domingo" (builder/interiors.py: ROOM, a âncora no meio da frente do salão, x = u, y acima do piso, z = d).

  BalcaoPastelaria: o balcão é um carrinho de feira gordo: rodas de madeira, tábuas vermelhas, a toalha de plástico xadrez (os quadrados ficam onde
    ficavam no balcão velho), o toldo redondo listrado, a vitrine curva de pastéis, o tacho no fogareiro de um lado e o cesto de cana do outro.
  VivoPastelaria: a moenda de caldo de cana em cima do balcão, com o volante que gira devagar (Volante, interiors.LIVE).
  PisoPastelaria: ladrilho hidráulico amarelo e vermelho, em peças pequenas.
  SalaoPastelaria: azulejo até a meia parede com o friso de losangos, a parede em listras largas de lona, os quadros com o desenho de cada pastel, os
    caibros, o varal de lâmpadas e os engradados de garrafa pendurados.
  A piada: entre os quadros há um pastel de vento (o recheio é vento) e o funcionário do mês, um pastel de máscara com o saco de dinheiro.

O que não muda: a cena de roubar o caixa, que o dono aprovou. O ladrão sobe no lado +x e a câmera fica na frente do balcão, entre z 9 e 17: por isso o
tampo desse lado é liso, a toalha repete o xadrez, tudo o que é alto fica no lado -x e nada pendurado do teto passa na frente dela.

Rodar: python3 avenida/art/blender/build_all.py SalaoPastelaria"""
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
from CasaDentroA import Kit, ccw, oval, rect, soft  # noqa: E402
from SalaoPosto import ribbon, skin  # noqa: E402

LIMITS = interiors.max_triangles()
rgb = lp.rgb
METAL, NEON = "Metal", "Neon"

RED, RED_D, CREAM, WHITE = rgb(230, 56, 50), rgb(150, 34, 40), rgb(255, 238, 200), rgb(250, 250, 250)  # os do balcão velho
YELLOW, GREEN, GREEN_D = rgb(255, 200, 60), rgb(70, 162, 88), rgb(44, 112, 70)
WOOD, WOOD_D = rgb(206, 142, 82), rgb(128, 80, 50)
GOLDEN, TOAST = rgb(240, 172, 70), rgb(206, 126, 50)  # a massa frita e a beirada tostada
IRON, STEEL, BRASS = rgb(66, 62, 74), rgb(176, 184, 198), rgb(244, 190, 84)
CANE, CANE_L, JUICE = rgb(150, 176, 74), rgb(236, 232, 164), rgb(196, 214, 98)
GLASS, WARM, OIL = rgb(214, 238, 244), rgb(214, 146, 72), rgb(226, 156, 44)
DARK, GAS = rgb(44, 38, 44), rgb(92, 130, 176)

HALL = 41.92  # até a parede, de cada lado
FRONT, END = 2.1, shops.PARTITION_D["Pastelaria"] - shops.PARTITION_T / 2  # da parede da vitrine até a divisória
TOP = 6.27  # o tampo (entre o topo do Counter e a base do caixa)


# ---------------------------------------------------------------- as ajudas

def patch(k, label, color, loops, out, mat=""):
    """Faces soltas que olham para o lado de `out` (um vetor, ou uma função do meio da face); ponto repetido some."""
    good = []
    for loop in loops:
        p = [Vector(q) for i, q in enumerate(loop) if (Vector(q) - Vector(loop[i - 1])).length > 1e-4]
        if len(p) < 3:
            continue
        n = sum(((p[i] - p[0]).cross(p[i + 1] - p[0]) for i in range(1, len(p) - 1)), Vector())
        want = out(sum(p, Vector()) / len(p)) if callable(out) else out
        good.append([tuple(q) for q in (p if n.dot(Vector(want)) >= 0 else p[::-1])])
    k.faces(label, color, good, mat)


def turned(k, label, color, profile, pos=(0, 0, 0), seg=12, mat=""):
    """O torno sem as tampas das pontas (o lathe fecha as duas): aros e o que encosta em outra peça. O perfil [(raio, y)] sobe por fora e desce por dentro."""
    rings = [[(pos[0] + r * math.cos(2 * math.pi * i / seg), pos[1] + y, pos[2] - r * math.sin(2 * math.pi * i / seg)) for i in range(seg)] for r, y in profile]
    loops = []
    for (ra, _), (rb, _), a, b in zip(profile, profile[1:], rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            loops.append([a[i], b[j], b[i]] if ra < 1e-6 else [a[i], a[j], b[i]] if rb < 1e-6 else [a[i], a[j], b[j], b[i]])
    k.faces(label, color, loops, mat)


def belt(k, label, color, path, profile, mat="", closed=False):
    """Um perfil [(para fora, y)] levado em volta de um caminho [(x, z)] no chão, com a quina em meia-esquadria."""
    n, rows = len(path), []
    for i, p in enumerate(path):
        a = path[i - 1] if i or closed else p
        b = path[(i + 1) % n] if i < n - 1 or closed else p
        n0 = Vector((p[1] - a[1], a[0] - p[0])).normalized() if a != p else None
        n1 = Vector((b[1] - p[1], p[0] - b[0])).normalized() if b != p else None
        d = (n0 or n1) + (n1 or n0)
        d = d / max(0.3, d.length_squared / 2)
        rows.append([(p[0] + d.x * o, y, p[1] + d.y * o) for o, y in profile])
    if closed:
        rows.append(rows[0])
    mid = (sum(p[0] for p in path) / n, sum(y for _, y in profile) / len(profile), sum(p[1] for p in path) / n)
    skin(k, label, color, rows, mat, inside=mid)


def pastel(k, r, crimp=("Tostado", TOAST), body=("Pastel", GOLDEN), n=6, fat=0.34, deep=True):
    """Um pastel de pé, de cara para +Z do lugar: a boca reta embaixo, o arco em cima, a barriga estufada e a beirada apertada a garfo."""
    def ring(q, z, lift=0.0):
        return [(r * q * math.cos(math.pi * i / n), lift + r * q * math.sin(math.pi * i / n), z) for i in range(n + 1)]

    a, b, c = ring(1.0, 0.03), ring(0.8, 0.05 * r + 0.03), ring(0.46, fat * r, 0.06 * r)
    patch(k, *crimp, [[a[i], a[i + 1], b[i + 1], b[i]] for i in range(n)], (0, 0, 1))
    patch(k, *body, [[b[i], b[i + 1], c[i + 1], c[i]] for i in range(n)], (0, 0, 1))
    patch(k, *body, [c], (0, 0, 1))
    if deep:  # a dobra de baixo, que se vê quando ele está no alto
        patch(k, *body, [[b[0], c[0], c[n], b[n]]], (0, -1, 0.4))


# ---------------------------------------------------------------- o carrinho

FACE = 25.0  # o z da frente do carrinho
SIDE = 13.94  # |x| do lado dele
BACK = 31.15
CELL = 1.4  # o quadrado da toalha: 19 de 1,4, os mesmos lugares do balcão velho
CHECK = (5.84, 4.5, 3.2)  # as duas fileiras do xadrez, de cima para baixo
HEM = 2.58


def tampo(k):
    """O tampo liso, creme, o mesmo de antes: é onde o ladrão pisa."""
    k.box("Tampo", CREAM, (28.8, 0.46, 6.8), pos=(0, TOP - 0.23, 28), r=0.16)


def toalha(k):
    """A toalha de plástico xadrez, em volta da frente e dos lados, com as dobras e a barra amarela."""
    def panel(a, b, n, odd):
        """De a até b no chão (x, z), em n meios quadrados; odd = o primeiro meio quadrado é a sobra lisa."""
        way = Vector((b[0] - a[0], b[1] - a[1])) / n
        out = Vector((-way.y, way.x)).normalized()
        cols = []
        for j in range(n + 1):
            fold = math.sin(math.pi * j / 4) ** 2
            col = []
            for y, deep in ((CHECK[0], 0.0), (CHECK[1], 0.05), (CHECK[2], 0.11), (HEM - 0.16 * fold, 0.19), (HEM - 0.16 * fold - 0.13, 0.2)):
                d = 0.02 + deep * fold
                col.append((a[0] + way.x * j + out.x * d, y, a[1] + way.y * j + out.y * d))
            cols.append(col)
        face = (out.x, 0.0, out.y)
        red, white = [], []
        for j in range(n):
            c = (j - 1) // 2 if odd else j // 2
            for i in range(2):
                q = [cols[j][i], cols[j + 1][i], cols[j + 1][i + 1], cols[j][i + 1]]
                plain = odd and j in (0, n - 1)
                (white if not plain and (c + i) % 2 == 1 else red).append(q)
            red.append([cols[j][2], cols[j + 1][2], cols[j + 1][3], cols[j][3]])
        patch(k, "Pano", RED, red, face)
        patch(k, "Xadrez", WHITE, white, face)
        patch(k, "Barra", YELLOW, [[cols[j][3], cols[j + 1][3], cols[j + 1][4], cols[j][4]] for j in range(n)], face)

    s = SIDE + 0.02
    panel((14.0, FACE), (-14.0, FACE), 40, True)
    panel((-s, FACE), (-s, BACK), 8, False)
    panel((s, BACK), (s, FACE), 8, False)


def corpo(k):
    """As tábuas vermelhas, a longarina de madeira e o vão escuro embaixo."""
    path = [(SIDE, FACE + 0.08), (-SIDE, FACE + 0.08), (-SIDE, BACK), (SIDE, BACK)]
    for y0, y1 in ((0.98, 2.02), (2.06, 3.4)):
        belt(k, "Tabua", RED_D, path, [(-0.1, y0), (0.0, y0 + 0.07), (0.0, y1 - 0.07), (-0.1, y1)], closed=True)
    belt(k, "Madeira", WOOD, path, [(-0.1, 0.46), (0.06, 0.46), (0.12, 0.54), (0.12, 0.9), (0.04, 0.98), (-0.1, 0.98)], closed=True)
    belt(k, "Escuro", DARK, [(SIDE - 0.7, FACE + 0.7), (-SIDE + 0.7, FACE + 0.7), (-SIDE + 0.7, BACK - 0.7), (SIDE - 0.7, BACK - 0.7)], [(0, 0.02), (0, 0.6)], closed=True)
    # o pastel dourado da frente, no mesmo lugar de sempre, agora de massa
    q = k.at((0, 2.22, FACE - 0.02), (0, 180, 180))
    pastel(q, 1.6, n=9, fat=0.16)
    # atrás, onde fica quem atende: a prateleira com as caixas e a cortina
    k.faces("Escuro", DARK, [[(13.4, 3.5, BACK + 0.02), (-13.4, 3.5, BACK + 0.02), (-13.4, 5.8, BACK + 0.02), (13.4, 5.8, BACK + 0.02)][::-1]])
    for x in (-13.7, -4.6, 4.6, 13.7):
        k.box("Madeira", WOOD, (0.6, 2.4, 0.3), pos=(x, 4.65, BACK + 0.08))
    for x, w, h, label, color in ((-10.4, 2.8, 1.5, "Madeira", WOOD), (-1.6, 2.6, 1.7, "Barra", YELLOW), (1.9, 2.2, 1.2, "Pano", RED), (9.6, 2.8, 1.6, "Barra", YELLOW)):
        k.box(label, color, (w, h, 0.5), pos=(x, 3.52 + h / 2, BACK + 0.02), r=0.08)


WHEEL = (9.55, 2.3, 2.3)  # a roda: |x|, y, raio


def roda(k, s):
    """A roda de madeira de cara para quem entra: o aro de ferro, o de madeira, oito raios e o cubo."""
    x, y, r = WHEEL
    at = k.at((s * x, y, 24.9), (-90, 0, 0))
    turned(at, "Ferro", IRON, [(r, 0.0), (r, 0.3), (r - 0.16, 0.36)], seg=16)
    turned(at, "Madeira", WOOD, [(r - 0.16, 0.36), (r - 0.36, 0.44), (r - 0.56, 0.36), (r - 0.58, 0.0)], seg=16)
    for i in range(8):
        a = math.pi * i / 4 + 0.2
        c, q = math.cos(a), math.sin(a)
        rows = []
        for t, w in ((0.36, 0.19), (r - 0.5, 0.12)):
            rows.append([(s * x + c * t - q * d, y + q * t + c * d, z) for d, z in ((-w, 24.86), (-w * 0.7, 24.58), (w * 0.7, 24.58), (w, 24.86))])
        skin(k, "Madeira", WOOD, rows, inside=(s * x + c * 1.2, y + q * 1.2, 24.95))
    turned(at, "Pano", RED, [(0.6, 0.0), (0.6, 0.36), (0.42, 0.46), (0.0, 0.46)], seg=10)
    at.dome("Latao", BRASS, 0.24, 0.1, pos=(0, 0.42, 0), seg=6, rings=1, mat=METAL)


# ---- o toldo

LIP, RISE = 14.5, 3.24  # o y da borda de baixo e o quanto ele sobe até o topo
CLOTH = ((0.0, 0.0), (0.02, 0.3), (0.1, 0.58), (0.27, 0.8), (0.52, 0.93), (1.0, 1.0))  # o corte: o quanto vai para dentro e o quanto sobe (0 a 1)
ROOF = (15.35, 24.47, 32.3, 2.7)  # |x| e z da borda da frente, z de trás e o raio do canto
CROWN = (10.6, 29.0)  # |x| e z de onde a parte de cima fica plana


def gomos():
    """[(borda (x, z), topo (x, z))] de cada costura do toldo, do fundo do lado +x, pela frente, até o fundo do lado -x."""
    x, z0, z1, r = ROOF
    ix, iz = CROWN
    half = [((x, z1 + (z0 + r - z1) * i / 3), (ix, z1 + (iz - z1) * i / 3)) for i in range(4)]
    half += [((x - r + r * math.cos(a), z0 + r - r * math.sin(a)), (ix, iz)) for a in (math.radians(30 * i) for i in (1, 2, 3))]
    n = 17
    front = [((x - r - 2 * (x - r) * i / n, z0), (ix - 2 * ix * i / n, iz)) for i in range(1, n)]
    return half + front + [((-p[0], p[1]), (-q[0], q[1])) for p, q in half[::-1]]


def toldo(k):
    """O toldo redondo listrado, com a barra amarela e o babado em meia-lua. O lado de cima quase ninguém vê: só vai até onde aparece da porta."""
    seams = gomos()
    mid = Vector((0, LIP + 0.4, 29.6))

    def at(seam, i, inner=0.0):
        (px, pz), (rx, rz) = seam
        o, h = CLOTH[i]
        p = Vector((px + (rx - px) * o, LIP + RISE * h, pz + (rz - pz) * o))
        return p + (mid - p).normalized() * inner

    for j, (a, b) in enumerate(zip(seams, seams[1:])):
        label, color = ("Xadrez", WHITE) if j % 2 else ("Pano", RED)
        patch(k, label, color, [[at(a, i), at(b, i), at(b, i + 1), at(a, i + 1)] for i in range(4)], lambda c: c - mid)
        lines = (0, 2, 5)
        patch(k, label, color, [[at(a, i, 0.07), at(b, i, 0.07), at(b, i2, 0.07), at(a, i2, 0.07)] for i, i2 in zip(lines, lines[1:])], lambda c: mid - c)
        # o babado: a mesma listra, com a ponta redonda
        p, q = Vector((a[0][0], LIP, a[0][1])), Vector((b[0][0], LIP, b[0][1]))
        tongue = [p, q, *(p + (q - p) * f + Vector((0, -d, 0)) for f, d in ((0.88, 0.5), (0.5, 0.82), (0.12, 0.5)))]
        out = Vector((q.z - p.z, 0, p.x - q.x))
        out = out if out.dot(p - mid) > 0 else -out
        patch(k, label, color, [tongue], out)
        patch(k, label, color, [[v - out.normalized() * 0.06 for v in tongue]], -out)
        up, off = Vector((0, 0.16, 0)), out.normalized() * 0.03
        patch(k, "Barra", YELLOW, [[p + off, q + off, q + off + up, p + off + up]], out)
    # o forro da parte plana
    x, z0, z1, _ = ROOF
    front = [(s, t) for s, t in seams if abs(s[1] - z0) < 1e-6]
    for j, (a, b) in enumerate(zip(front, front[1:])):
        label, color = ("Pano", RED) if j % 2 == 0 else ("Xadrez", WHITE)
        y = LIP + RISE - 0.06
        patch(k, label, color, [[(a[1][0], y, CROWN[1]), (b[1][0], y, CROWN[1]), (b[1][0], y, z1), (a[1][0], y, z1)]], (0, -1, 0))
    # os paus que seguram, com o anel de latão
    for s in (1, -1):
        for z in (26.3, 31.0):
            k.wire("Madeira", WOOD, [(s * 14.68, 0.5, z), (s * 14.68, 16.1, z)], 0.19, seg=6)
        turned(k, "Latao", BRASS, [(0.19, 0.0), (0.3, 0.12), (0.3, 0.3), (0.19, 0.42)], pos=(s * 14.68, 6.1, 26.3), seg=6, mat=METAL)


# ---- a vitrine

CASE = (-10.6, -4.95, 25.35, 30.0)  # x0, x1, z0, z1


def vitrine(k):
    """A vitrine curva: a base vermelha, o vidro que dobra para trás, o arco de latão dos lados, a luz quente fraca e dois andares de pastel."""
    x0, x1, z0, z1 = CASE
    cx, w = (x0 + x1) / 2, x1 - x0
    k.box("Pano", RED, (w + 0.24, 0.62, z1 - z0 + 0.2), pos=(cx, TOP + 0.31, (z0 + z1) / 2), r=0.12)
    side = [(z0 + 0.06, 6.88), (z0 + 0.06, 7.75), (z0 + 0.28, 8.55), (z0 + 0.85, 9.12), (z0 + 1.7, 9.36), (z1 - 0.1, 9.36)]
    skin(k, "Vidro", GLASS, [[(x, y, z) for z, y in side[:-1]] for x in (x0 + 0.06, x1 - 0.06)], inside=(cx, 7.4, z1))
    for s, x in ((1, x1 - 0.05), (-1, x0 + 0.05)):
        patch(k, "Vidro", GLASS, [[(x, y, z) for z, y in [*side, (z1 - 0.1, 6.88)]]], (s, 0, 0))
        k.wire("Latao", BRASS, [(x, y, z) for z, y in side], 0.1, seg=4, mat=METAL)
        k.box("Latao", BRASS, (0.2, 2.5, 0.2), pos=(x, 8.1, z1 - 0.08), mat=METAL)
    k.box("Pano", RED, (w + 0.2, 0.24, z1 - z0 - 1.9), pos=(cx, 9.46, (z0 + 1.9 + z1) / 2), r=0.1)
    k.box("Luz", WARM, (w - 0.5, 0.1, 0.24), pos=(cx, 9.28, z0 + 2.2), mat=NEON)
    k.faces("Tampo", CREAM, [[(x0 + 0.1, 6.9, z1 - 0.2), (x0 + 0.1, 9.3, z1 - 0.2), (x1 - 0.1, 9.3, z1 - 0.2), (x1 - 0.1, 6.9, z1 - 0.2)]])
    k.box("Latao", BRASS, (w - 0.2, 0.08, 2.5), pos=(cx, 8.02, z1 - 1.5), mat=METAL)
    # embaixo, a fileira dos gordos encostados um no outro; em cima, os menores
    for i in range(4):
        q = k.at((x0 + 0.86 + 1.31 * i, 6.94, z0 + 1.45 + 0.1 * (i % 2)), (-24, 180 + (6 if i % 2 else -5), 0))
        pastel(q, 0.74, n=5)
    for i in range(3):
        q = k.at((x0 + 1.12 + 1.7 * i, 8.1, z1 - 2.1), (-20, 180 + (5 if i % 2 else -6), 0))
        pastel(q, 0.62, n=5)
    # as etiquetas de preço, no trilho da base, e as bisnagas em cima
    for i in range(4):
        k.at((x0 + 0.86 + 1.31 * i, TOP + 0.32, z0 - 0.12), (0, 180, 0)).decal("Barra", YELLOW, soft(rect(0.62, 0.32), 0.08, 1), 0.02)
    for x, label, color in ((cx - 0.5, "Pano", RED), (cx + 0.35, "Barra", YELLOW)):
        k.lathe(label, color, [(0.3, 0.0), (0.3, 0.72), (0.2, 0.88), (0.09, 0.92), (0.04, 1.34), (0.0, 1.34)], pos=(x, 9.57, z0 + 3.0), seg=7)


def fogareiro(k):
    """O tacho fritando em cima do fogareiro de ferro, do lado +x, com o botijão embaixo. Tudo abaixo do tampo: a cena do caixa não o vê na frente."""
    x, z, r = 15.4, 28.4, 1.06
    turned(k, "Botijao", GAS, [(0.66, 0.04), (0.78, 0.4), (0.78, 1.7), (0.6, 2.06), (0.0, 2.16)], pos=(x, 0, z), seg=10)
    turned(k, "Botijao", GAS, [(0.4, 2.1), (0.46, 2.52), (0.36, 2.52)], pos=(x, 0, z), seg=8)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        c, q = math.cos(a), math.sin(a)
        k.wire("Ferro", IRON, [(x + 1.0 * c, 0.02, z + 1.02 * q), (x + 0.92 * c, 4.1, z + 0.94 * q)], 0.11, seg=4)
    turned(k, "Ferro", IRON, [(0.9, 3.58), (1.04, 3.64), (1.04, 3.8)], pos=(x, 0, z), seg=12)
    turned(k, "Latao", BRASS, [(0.46, 3.62), (0.86, 3.98), (r, 4.66), (r, 4.78), (r - 0.1, 4.78), (r - 0.13, 4.5)], pos=(x, 0, z), seg=12, mat=METAL)
    k.flat("Oleo", OIL, [(x + (r - 0.11) * math.cos(2 * math.pi * i / 12), z + (r - 0.11) * math.sin(2 * math.pi * i / 12)) for i in range(12)], 4.52)
    for dx, dz, turn in ((-0.24, -0.4, 20), (0.2, 0.36, 200)):
        pastel(k.at((x + dx, 4.5, z + dz), (-90, turn, 0)), 0.52, n=5, deep=False)
    for s in (1, -1):
        k.wire("Latao", BRASS, [(x + 0.24 * a, 4.6 + 0.24 * b, z + s * (r + 0.05 + 0.2 * c)) for a, b, c in ((-1, 0, 0), (-0.8, 0.9, 1), (0.8, 0.9, 1), (1, 0, 0))], 0.06, seg=3, mat=METAL)
    # a escumadeira
    k.wire("Ferro", IRON, [(x - 0.1, 4.6, z + 0.1), (x + 0.5, 5.9, z + 0.75)], 0.05, seg=3)


def cesto(k):
    """O cesto de cana do lado da moenda."""
    x, z = -15.4, 28.3
    turned(k, "Madeira", WOOD, [(0.74, 0.02), (0.98, 1.2), (1.04, 2.5), (0.9, 2.5), (0.87, 2.1)], pos=(x, 0, z), seg=10)
    turned(k, "Barra", YELLOW, [(0.97, 0.98), (1.05, 1.14), (1.0, 1.42)], pos=(x, 0, z), seg=10)
    k.flat("Escuro", DARK, [(x + 0.88 * math.cos(math.pi * i / 4), z + 0.88 * math.sin(math.pi * i / 4)) for i in range(8)], 2.2)
    rng = random.Random(4)
    for i in range(6):
        a = math.pi * i / 3 + 0.3
        base = (x + 0.42 * math.cos(a), 1.9, z + 0.42 * math.sin(a))
        top = (x + 0.8 * math.cos(a), 5.3 + 1.3 * rng.random(), z + 1.05 * math.sin(a))
        k.wire("Cana", CANE, [base, top], 0.17, seg=5)
        q = Vector(top) - Vector(base)
        turn = (math.degrees(math.atan2(q.z, q.y)), 0, -math.degrees(math.atan2(q.x, q.y)))
        turned(k.at(top, turn), "Miolo", CANE_L, [(0.17, 0.0), (0.0, 0.03)], seg=5)


def balcao():
    m = lp.Model("BalcaoPastelaria", LIMITS["BalcaoPastelaria"] + 200, view=(0.5, 0.35, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m)
    tampo(k)
    toalha(k)
    corpo(k)
    for s in (1, -1):
        roda(k, s)
    toldo(k)
    vitrine(k)
    fogareiro(k)
    cesto(k)
    m.pivot()
    return m


# ---------------------------------------------------------------- a moenda

def vivo():
    m = lp.Model("VivoPastelaria", LIMITS["VivoPastelaria"] + 100, view=(0.4, 0.3, -1.0), sharp=lp.ORGANIC_ANGLE)
    (label, (at, axis)), = interiors.LIVE["Pastelaria"]["parts"].items()
    m.spin(label, at, axis)
    x, y, z = at
    k = Kit(m)
    # a base e as duas bochechas de ferro fundido, com os rolos no meio
    k.box("Corpo", GREEN, (3.0, 0.34, 3.3), pos=(x, TOP + 0.17, z + 2.05), r=0.1)
    cheek = soft([(x - 1.28, TOP + 0.3), (x + 1.28, TOP + 0.3), (x + 0.86, y + 1.32), (x - 0.86, y + 1.32)], [0.1, 0.1, 0.7, 0.7], 3)
    for z0, deep in ((z + 0.72, 0.34), (z + 3.2, 0.34)):
        k.slab("Corpo", GREEN, cheek, deep, pos=(0, 0, z0), r=0.08)
    for dx, dy, r in ((-0.52, -0.62, 0.5), (0.52, -0.62, 0.5), (0.0, 0.32, 0.54)):
        k.cyl("Aco", STEEL, 2.2, r, pos=(x + dx, y + dy, z + 1.96), axis="Z", seg=9, mat=METAL)
        k.at((x + dx, y + dy, z + 0.54), (-90, 0, 0)).lathe("Aco", STEEL, [(0.2, 0.0), (0.12, 0.09), (0.0, 0.1)], seg=6, mat=METAL)
    # a calha e o caldo que cai na jarra
    jug = (x + 1.98, z + 0.75)
    patch(k, "Aco", STEEL, [[(x + 0.9, y - 1.0, z + 0.55), (x + 0.9, y - 1.0, z + 1.2), (jug[0] + 0.1, y - 1.22, z + 1.0), (jug[0] + 0.1, y - 1.22, z + 0.5)]], (0, 1, 0), METAL)
    patch(k, "Caldo", JUICE, [[(jug[0] + 0.1, y - 1.2, z + 0.62), (jug[0] + 0.1, y - 1.2, z + 0.88), (jug[0] + 0.12, TOP + 0.6, z + 0.84), (jug[0] + 0.12, TOP + 0.6, z + 0.66)]], (1, 0, 0))
    k.lathe("Caldo", JUICE, [(0.34, 0.03), (0.38, 0.62), (0.0, 0.62)], pos=(jug[0], TOP, jug[1]), seg=8)
    k.lathe("Vidro", GLASS, [(0.38, 0.0), (0.42, 0.7), (0.36, 0.95), (0.44, 1.12)], pos=(jug[0], TOP, jug[1]), seg=8)
    # as canas entrando pelo lado de fora
    for dy, dz, far in ((0.0, 1.5, 3.7), (0.34, 2.3, 3.3)):
        a, b = (x - 0.4, y - 0.06 + dy * 0.4, z + dz), (x - far, y + 1.1 + dy, z + dz + 0.2)
        k.wire("Cana", CANE, [a, b], 0.2, seg=5)
        lean = (0, 0, 90 - math.degrees(math.atan2(b[1] - a[1], a[0] - b[0])))
        turned(k.at(b, lean), "Miolo", CANE_L, [(0.2, 0.0), (0.0, 0.03)], seg=5)
        for t in (0.45, 0.75):
            p = [a[i] + (b[i] - a[i]) * t for i in range(3)]
            turned(k.at(p, lean), "Miolo", CANE_L, [(0.2, -0.05), (0.235, 0.0), (0.2, 0.05)], seg=5)
    # o volante: o aro, os raios e a manivela
    w = Kit(m).at((x, y, z), (-90, 0, 0))
    turned(w, label, YELLOW, [(1.42, -0.16), (1.5, -0.08), (1.5, 0.12), (1.42, 0.2), (1.2, 0.16), (1.2, -0.12)], seg=16)
    for i in range(5):
        a = 2 * math.pi * i / 5
        c, q = math.cos(a), math.sin(a)
        rows = [[(x + c * t - q * d, y + q * t + c * d, z + e) for d, e in ((-u, 0.06), (-u * 0.7, -0.12), (u * 0.7, -0.12), (u, 0.06))] for t, u in ((0.2, 0.2), (1.24, 0.13))]
        skin(Kit(m), label, YELLOW, rows, inside=(x + c * 0.7, y + q * 0.7, z + 0.2))
    turned(w, label, RED, [(0.42, -0.2), (0.42, 0.2), (0.28, 0.32), (0.0, 0.32)], seg=9)
    turned(w, label, RED, [(0.13, 0.14), (0.15, 0.62), (0.0, 0.68)], pos=(0.0, 0, 0.98), seg=6)
    m.pivot()
    return m


# ---------------------------------------------------------------- o piso

OCHRE, BRICK, SAND, WINE = rgb(204, 150, 72), rgb(158, 62, 48), rgb(230, 212, 170), rgb(92, 42, 42)
BASE, TILE, MARK, DOT = 0.07, 0.092, 0.113, 0.135  # as camadas: o fundo, o ladrilho, o losango e a florzinha


def furniture():
    """[(x0, x1, z0, z1)] do que fica no chão da loja: ninguém vê o piso embaixo."""
    out = [(-13.9, 13.9, 25.4, 30.9)]
    for it in interiors.LAYOUT["Pastelaria"]:
        u0, u1, y0, _, d0, d1 = interiors.box(it)
        if y0 < 0.2 and it["solid"]:
            out.append((u0, u1, d0, d1))
    return out


def piso():
    m = lp.Model("PisoPastelaria", LIMITS["PisoPastelaria"], view=(0.2, 1.0, -0.5))
    k, busy = Kit(m), furniture()

    def hidden(x0, x1, z0, z1):
        return any(b[0] <= x0 and x1 <= b[1] and b[2] <= z0 and z1 <= b[3] for b in busy)

    def tile(label, color, x0, x1, z0, z1, y):
        if not hidden(x0, x1, z0, z1):
            k.flat(label, color, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y)

    def gem(label, color, x, z, rx, rz, y):
        if not hidden(x - rx, x + rx, z - rz, z + rz):
            k.flat(label, color, [(x - rx, z), (x, z - rz), (x + rx, z), (x, z + rz)], y)

    end = END - 0.05
    tile("Barra", WINE, -HALL, HALL, FRONT, end, BASE)
    # a barra vinho em volta, com um fio amarelo
    edge, line = 1.9, 0.3
    x0, x1, z0, z1 = -HALL + edge, HALL - edge, FRONT + edge, end - edge
    tile("Ladrilho", OCHRE, x0, x1, z0, z1, TILE - 0.011)
    for a, b, c, d in ((-HALL + 0.9, HALL - 0.9, FRONT + 0.9, FRONT + 0.9 + line), (-HALL + 0.9, HALL - 0.9, end - 0.9 - line, end - 0.9),
                       (-HALL + 0.9, -HALL + 0.9 + line, FRONT + 0.9 + line, end - 0.9 - line), (HALL - 0.9 - line, HALL - 0.9, FRONT + 0.9 + line, end - 0.9 - line)):
        tile("Ladrilho", OCHRE, a, b, c, d, TILE)
    # o xadrez de ladrilhos, cada um com o losango da cor do vizinho, e a florzinha creme na quina
    nx, nz = 20, 12
    w, h = (x1 - x0) / nx, (z1 - z0) / nz
    for i in range(nx):
        for j in range(nz):
            x, z = x0 + i * w, z0 + j * h
            red = (i + j) % 2 == 0
            if red:
                tile("Tijolo", BRICK, x, x + w, z, z + h, TILE)
            gem(*(("Ladrilho", OCHRE) if red else ("Tijolo", BRICK)), x + w / 2, z + h / 2, w * 0.31, h * 0.31, MARK)
            if i and j:
                gem("Florzinha", SAND, x, z, w * 0.13, h * 0.13, DOT)
    m.pivot()
    return m


# ---------------------------------------------------------------- as paredes e o teto

GLAZE, GROUT, LEAF_T = rgb(236, 224, 196), rgb(178, 160, 132), rgb(92, 152, 120)
CANVAS = rgb(242, 214, 158)  # a listra clara da lona
SKY = rgb(150, 196, 210)
FRIDGE = (43.9, END)  # a geladeira de refrigerante, no lado +x
RAIL = 6.62  # o alto da barra de madeira por cima do friso


def wall(k, s):
    """A parede do lado s no lugar dela: o x local corre da esquerda para a direita de quem olha (s vezes z), +Z sai para a sala."""
    return k.at((s * HALL, 0, 0), (0, -90 * s, 0))


def back(k):
    """A divisória, vista do salão: o x local é o -x da loja."""
    return k.at((0, 0, END - 0.02), (0, 180, 0))


def run_of(s, z0, z1):
    return tuple(sorted((s * z0, s * z1)))


def azulejo(q, a, b, rail=True, belt_=False, seed=0):
    """Do trecho a..b: o azulejo creme com o rejunte, a faixa vermelha, o friso de losangos e a barra de madeira."""
    rng = random.Random(seed)
    y0, y1 = 0.86, 4.62
    q.quad("Azulejo", GLAZE, b - a, y1 - y0, pos=((a + b) / 2, (y0 + y1) / 2, 0.05))
    n = max(1, round((b - a) / 1.4))
    w, h = (b - a) / n, (y1 - y0) / 3
    for i in range(1, n):
        q.quad("Rejunte", GROUT, 0.07, y1 - y0, pos=(a + w * i, (y0 + y1) / 2, 0.07))
    for i in (1, 2):
        q.quad("Rejunte", GROUT, b - a, 0.07, pos=((a + b) / 2, y0 + h * i, 0.085))
    for i in range(n):
        for j in range(3):
            if rng.random() < 0.13:
                x, y = a + w * (i + 0.5), y0 + h * (j + 0.5)
                q.decal("Verde", LEAF_T, [(x - 0.4, y), (x, y - 0.4), (x + 0.4, y), (x, y + 0.4)], 0.09)
    if belt_:
        q.box("Pano", RED, (b - a, 0.7, 0.2), pos=((a + b) / 2, 4.95, 0.1))
    q.quad("Verde", LEAF_T, b - a, RAIL - 0.1 - 5.28, pos=((a + b) / 2, (RAIL - 0.1 + 5.28) / 2, 0.05))
    n = max(1, round((b - a) / 1.5))
    w = (b - a) / n
    for i in range(n):
        x, y = a + w * (i + 0.5), 5.9
        q.decal("Azulejo", GLAZE, [(x - 0.62, y), (x, y - 0.5), (x + 0.62, y), (x, y + 0.5)], 0.075)
    if rail:
        skin(q, "Madeira", WOOD, [[(x, RAIL + y, z) for y, z in ((-0.14, 0.02), (-0.14, 0.24), (0.08, 0.32), (0.16, 0.24), (0.16, 0.02))] for x in (a, b)], inside=((a + b) / 2, RAIL, -1))


def lona(q, a, b, y0=6.78, y1=17.2):
    """As listras largas da parede: uma sim, uma não (a outra é a cor da parede)."""
    n = max(1, round((b - a) / 2.6))
    w = (b - a) / n
    for i in range(0, n, 2):
        q.quad("Lona", CANVAS, w, y1 - y0, pos=(a + w * (i + 0.5), (y0 + y1) / 2, 0.04))


def esteio(q, x, y0=0.0, y1=17.25):
    """A coluna de madeira que segura os caibros, com a mão-francesa."""
    skin(q, "Madeira", WOOD, [[(x + a, y, z) for a, z in ((-0.45, 0.02), (-0.45, 0.42), (-0.34, 0.52), (0.34, 0.52), (0.45, 0.42), (0.45, 0.02))] for y in (y0, y1)], inside=(x, 9, 0))
    skin(q, "Madeira", WOOD, [[(x + a, y, z) for a in (-0.2, 0.2)] for y, z in ((14.7, 0.4), (17.2, 2.7))], inside=(x, 18, 0))
    for d in (-0.2, 0.2):
        patch(q, "Madeira", WOOD, [[(x + d, 14.7, 0.4), (x + d, 17.2, 2.7), (x + d, 17.2, 2.2), (x + d, 15.2, 0.4)]], (d, 0, 0))


def teto(k):
    """Os caibros, fora das luminárias do forro e do toldo."""
    for z in (5.2, 15.6, 21.4, 34.4, 40.8, 48.4):
        skin(k, "Madeira", WOOD, [[(x, 17.2 + a, z + b) for a, b in ((0.74, -0.42), (0.1, -0.42), (0.0, -0.3), (0.0, 0.3), (0.1, 0.42), (0.74, 0.42))] for x in (-HALL, HALL)], inside=(0, 18.2, z))


def lampada(k, x, y, z):
    turned(k, "Fio", DARK, [(0.13, -0.34), (0.1, 0.0)], pos=(x, y, z), seg=3)
    turned(k, "Lampada", WARM, [(0.0, -0.98), (0.24, -0.88), (0.32, -0.62), (0.12, -0.3)], pos=(x, y, z), seg=5, mat=NEON)


def varal(k, a, b, drop, n):
    """O fio que cede entre dois ganchos, com n lâmpadas."""
    pts = []
    steps = 2 * n
    for i in range(steps + 1):
        t = i / steps
        pts.append(tuple(a[j] + (b[j] - a[j]) * t - (drop * (1 - (2 * t - 1) ** 2) if j == 1 else 0) for j in range(3)))
    k.wire("Fio", DARK, pts[::2] if n > 3 else [pts[0], *pts[1::2], pts[-1]], 0.055, seg=3)
    for i in range(1, steps, 2):
        k_ = pts[i]
        lampada(k, k_[0], k_[1] + 0.04, k_[2])


def engradado(k, x, y, z, color, label, turn=0.0):
    """O engradado de garrafa pendurado por quatro cordas."""
    q = k.at((x, y, z), (0, turn, 0))
    w, d, h = 1.7, 1.15, 1.5
    corners = [(w, -d), (-w, -d), (-w, d), (w, d)]
    for y0, y1 in ((0.0, 0.42), (0.92, h)):
        belt(q, label, color, corners, [(-0.1, y0), (0.04, y0), (0.04, y1), (-0.1, y1)], closed=True)
    belt(q, "Escuro", DARK, corners, [(-0.12, 0.3), (-0.12, 1.0)], closed=True)
    for sx, sz in ((1, -1), (-1, -1), (-1, 1), (1, 1)):
        cx, cz = sx * (w + 0.06), sz * (d + 0.06)
        patch(q, label, color, [[(cx, 0.4, cz), (cx, 0.4, cz - sz * 0.4), (cx, 0.95, cz - sz * 0.4), (cx, 0.95, cz)]], (sx, 0, 0))
        patch(q, label, color, [[(cx, 0.4, cz), (cx - sx * 0.4, 0.4, cz), (cx - sx * 0.4, 0.95, cz), (cx, 0.95, cz)]], (0, 0, sz))
        q.wire("Fio", DARK, [(sx * (w - 0.1), h, sz * (d - 0.1)), (0, 17.9 - y, 0)], 0.05, seg=3)
    patch(q, label, color, [[(cx, 0.0, cz) for cx, cz in corners]], (0, -1, 0))
    for bx, bz in ((-0.95, -0.5), (0.4, -0.5), (-0.4, 0.5), (0.95, 0.5)):
        turned(q, "Garrafa", GREEN_D, [(0.38, 1.2), (0.36, 1.55), (0.13, 2.05), (0.13, 2.42), (0.0, 2.44)], pos=(bx, 0, bz), seg=5)


# ---- os quadros

def moldura(q, x, y, w, h, back_, frame=("Pano", RED)):
    """A moldura e o fundo; devolve o lugar de desenhar dentro dela."""
    label, color = back_
    q.quad(label, color, w - 0.4, h - 0.4, pos=(x, y, 0.16))
    corners = [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    rows = []
    for px, py in [*corners, corners[0]]:
        sx, sy = (1 if px > x else -1), (1 if py > y else -1)
        rows.append([(px, py, 0.03), (px, py, 0.3), (px - sx * 0.09, py - sy * 0.09, 0.36), (px - sx * 0.3, py - sy * 0.3, 0.36), (px - sx * 0.34, py - sy * 0.34, 0.16)])
    patch(q, *frame, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(4)],
          lambda c: (0, 0, 1) if c.z > 0.3 else (((c.x - x) * (1 if abs(c.x - x) > w / 2 - 0.1 or abs(c.y - y) > h / 2 - 0.1 else -1)),
                                                 ((c.y - y) * (1 if abs(c.x - x) > w / 2 - 0.1 or abs(c.y - y) > h / 2 - 0.1 else -1)), 0.4))
    return q.at((x, y, 0.17))


def curl(p, line, w, label, color, z=0.05):
    left, right = ribbon(line, w)
    patch(p, label, color, [[(*left[i], z), (*left[i + 1], z), (*right[i + 1], z), (*right[i], z)] for i in range(len(left) - 1)], (0, 0, 1))


def sabor(p, kind):
    """O pastel do quadro e, no canto, o recheio dele."""
    at = p.at((-0.35, -0.75, 0.0), (0, 0, 14))
    pastel(at, 1.7, n=7, fat=0.2)
    q = p.at((1.35, -0.75, 0.22))
    if kind == "queijo":
        q.decal("Amarelo", YELLOW, [(-0.85, -0.5), (0.75, -0.5), (0.75, 0.2), (-0.85, 0.55)], 0.0)
        for x, y, r in ((-0.3, -0.1, 0.17), (0.35, -0.2, 0.13)):
            q.decal("Tostado", TOAST, oval(r, r, 6, x, y), 0.02)
    elif kind == "carne":
        q.decal("Carne", WOOD_D, oval(0.86, 0.56, 9), 0.0)
        q.decal("Azulejo", GLAZE, oval(0.2, 0.16, 6, -0.36, 0.1), 0.02)
    elif kind == "pizza":
        q.decal("Pano", RED, oval(0.66, 0.66, 9), 0.0)
        q.decal("Amarelo", YELLOW, oval(0.42, 0.42, 7), 0.02)
        for a in (0.4, 2.4, 4.4):
            q.decal("Verde", LEAF_T, oval(0.2, 0.09, 5, 0.5 * math.cos(a), 0.5 * math.sin(a)), 0.04)
    elif kind == "banana":
        curl(q, [(-0.9, 0.35), (-0.55, -0.2), (0.0, -0.42), (0.55, -0.25), (0.95, 0.35)], 0.52, "Amarelo", YELLOW, 0.0)
    elif kind == "caldo":
        q.decal("Azulejo", GLAZE, [(-0.46, -0.6), (0.46, -0.6), (0.62, 0.9), (-0.62, 0.9)], 0.0)
        q.decal("Caldo", JUICE, [(-0.38, -0.52), (0.38, -0.52), (0.5, 0.5), (-0.5, 0.5)], 0.02)
        q.decal("Verde", LEAF_T, [(0.1, -0.1), (0.3, -0.1), (0.62, 1.4), (0.42, 1.4)], 0.04)
    elif kind == "vento":  # o famoso pastel de vento: mordido, e dentro não tem nada
        for dy, ln, w in ((0.34, 1.0, 0.17), (-0.04, 0.72, 0.15), (-0.4, 0.9, 0.15)):
            curl(q, [(-0.8, dy), (-0.2, dy + 0.05), (ln * 0.7, dy), (ln, dy + 0.2), (ln * 0.75, dy + 0.36), (ln * 0.55, dy + 0.2)], w, "Azulejo", GLAZE, 0.02)


def funcionario(p):
    """O funcionário do mês: o pastel de máscara, com o saco de dinheiro e a estrela."""
    p.decal("Amarelo", YELLOW, oval(1.75, 1.75, 14, 0, 0.0), 0.0)
    pastel(p.at((0, -1.0, 0.02)), 1.6, n=8, fat=0.2)
    p.decal("Escuro", DARK, soft(rect(2.0, 0.52, 0, -0.42), 0.24, 1), 0.42)
    for s in (1, -1):
        p.decal("Branco", WHITE, oval(0.24, 0.2, 7, s * 0.46, -0.42), 0.44)
        p.decal("Escuro", DARK, oval(0.1, 0.11, 5, s * 0.46 + 0.07, -0.42), 0.46)
    curl(p, [(-0.4, -0.78), (0.0, -0.9), (0.4, -0.74)], 0.12, "Escuro", DARK, 0.42)
    p.decal("Carne", WOOD_D, oval(0.5, 0.56, 8, 1.5, -0.95), 0.3)
    p.decal("Amarelo", YELLOW, oval(0.2, 0.22, 6, 1.5, -0.98), 0.33)
    star = [((0.5 if i % 2 == 0 else 0.21) * math.sin(math.pi * i / 5) - 1.55, (0.5 if i % 2 == 0 else 0.21) * math.cos(math.pi * i / 5) + 1.05) for i in range(10)]
    p.faces("Pano", RED, [[(x, y, 0.06) for x, y in ccw(star)]])


def quadros(k):
    yellow, sky, sage = ("Amarelo", YELLOW), ("Ceu", SKY), ("Verde", LEAF_T)
    left = ((9.2, "queijo", sky), (27.6, "carne", yellow), (38.6, "pizza", sage))
    right = ((9.2, "banana", sage), (27.6, "caldo", yellow), (35.6, "vento", sky))
    for s, row in ((1, left), (-1, right)):
        q = wall(k, s)
        for z, kind, color in row:
            sabor(moldura(q, s * z, 10.0, 5.6, 4.4, color), kind)
    funcionario(moldura(wall(k, -1), -45.4, 10.2, 5.0, 5.0, sky, ("Madeira", WOOD)))


def salao():
    m = lp.Model("SalaoPastelaria", LIMITS["SalaoPastelaria"] + 200, view=(0.1, 0.4, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m)
    for s in (1, -1):
        q = wall(k, s)
        last = FRIDGE[0] if s > 0 else END - 0.1
        azulejo(q, *run_of(s, 2.35, last), seed=3 + s)
        lona(q, *run_of(s, 2.35, END - 0.1))
        for z in (3.0, 14.2, 23.2, 32.2, 42.4):
            esteio(q, s * z)
    q = back(k)
    p0, p1 = shops.PASSAGE
    azulejo(q, 1.0 - p0, HALL - 0.1, belt_=True, seed=8)
    azulejo(q, -35.4, -p1 - 1.0, belt_=True, seed=9)
    lona(q, 1.0 - p0, HALL - 0.1)
    lona(q, -HALL + 0.1, -p1 - 1.0)
    teto(k)
    quadros(k)
    # o varal: dois fios compridos, um de cada lado do toldo, e um atravessado, por cima de tudo o que a cena do caixa enquadra
    for s in (1, -1):
        for z0, z1 in ((5.2, 21.4), (21.4, 34.4), (34.4, 48.4)):
            varal(k, (s * 18.4, 17.2, z0), (s * 18.4, 17.2, z1), 1.7, 3)
    for x0, x1 in ((-18.4, 0.0), (0.0, 18.4)):
        varal(k, (x0, 17.2, 21.4), (x1, 17.2, 21.4), 1.2, 4)
    for x, z, label, color, turn in ((29.0, 37.4, "Pano", RED, 12), (24.4, 47.6, "Amarelo", YELLOW, -16), (-30.0, 37.6, "Amarelo", YELLOW, -10), (-25.6, 47.4, "Pano", RED, 14)):
        engradado(k, x, 12.9, z, color, label, turn)
    m.pivot()
    return m


def build():
    return [balcao(), piso(), salao(), vivo()]


if __name__ == "__main__":
    lp.run(build)
