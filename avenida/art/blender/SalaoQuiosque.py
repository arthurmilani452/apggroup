"""O Quiosque por dentro, "pé na areia", num fim de tarde: o balcão, o que se mexe, o piso e o que veste as paredes e o teto.

  BalcaoQuiosque: bambu grosso amarrado com corda, saia de palha e, de tampo, um pranchão. O tubarão mascarado do letreiro saiu da areia e abocanhou
    a rabeta dele.
  VivoQuiosque: o ventilador de folhas de bananeira, com um coco mascarado no meio.
  PisoQuiosque: o deck de tábuas entre a porta e o balcão, com a areia tomando os lados; as pegadas são de quem ficou com um chinelo só.
  SalaoQuiosque: a mureta de tábuas pintadas, os mourões de bambu e, por cima, o mar e o pôr do sol; o teto e o beiral são de palha. O outro pé do
    chinelo está com o siri, na parede da prateleira.

O frame é o das âncoras da loja (builder/interiors.py), como no SalaoEletronicos: a origem no chão, no meio da frente da loja, e z cresce para o fundo. Quem entra olha
para +z: o -x do modelo fica à direita dele. O ladrão sobe do lado +x do balcão (RobActsBig): ali o tampo é livre até x 7,9.

Rodar: python3 avenida/art/blender/build_all.py SalaoQuiosque"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lowpoly as lp  # noqa: E402  (o bpy antes do mathutils)
from CasaDentroA import Kit, oval, rect, soft  # noqa: E402
from SalaoEletronicos import COUNTER_TRIS, FLOOR_TRIS, NEON, ROOM_TRIS, clip, frames, inset, model, plate, skin, trail  # noqa: E402
from mathutils import Vector  # noqa: E402

rgb = lp.rgb
LIVE_TRIS = 900  # a cota do que se mexe, que nunca some de longe

# poucas cores, repetidas de propósito: cada uma vira uma MeshPart (até 18 por modelo). Tons de fim de tarde: na sombra eles escurecem e saturam,
# por isso aqui são claros e puxados para o rosado, nunca para o mostarda
WOOD, WOOD_L, WOOD_D = rgb(162, 106, 74), rgb(194, 138, 96), rgb(74, 48, 46)
BAMBOO, BAMBOO_L, NODE = rgb(238, 184, 132), rgb(255, 222, 176), WOOD
STRAW, STRAW_L, STRAW_D = rgb(244, 186, 142), BAMBOO_L, rgb(222, 156, 112)
ROPE, ROPE_D = rgb(255, 243, 210), rgb(196, 152, 108)
SAND, SAND_L, SAND_D = rgb(248, 218, 168), rgb(252, 226, 182), rgb(226, 186, 136)
CORAL, YELLOW, WHITE, INK = rgb(255, 148, 124), rgb(255, 212, 104), rgb(255, 249, 238), rgb(42, 36, 48)
SEA, SEA_L, SEA_D = rgb(48, 146, 162), rgb(98, 194, 190), rgb(28, 108, 134)
DUSK = rgb(255, 224, 160), rgb(255, 190, 130), CORAL, rgb(186, 116, 150)  # o céu do fim de tarde, do horizonte para cima
SUN, HILL = rgb(150, 86, 40), rgb(126, 90, 138)  # o sol é Neon: em cor escura, para brilhar sem estourar
SHARK, MOUTH = rgb(96, 146, 192), rgb(178, 48, 64)
LEAF, LEAF_L, LEAF_D, COCO, HUSK = rgb(112, 182, 92), rgb(168, 214, 120), rgb(76, 142, 78), rgb(152, 206, 106), rgb(130, 86, 56)


def half(k, label, color, profile, x=0.0, z=0.0, n=4, a0=0.0, a1=180.0, mat=""):
    """Uma peça de torno vista só de frente: profile é [(raio, y)] de baixo para cima; de a0 a a1 graus (90 é para fora, +Z)."""
    arc = [math.radians(a1 + (a0 - a1) * i / n) for i in range(n + 1)]
    rows = [[(x + r * math.cos(a), y, z + r * math.sin(a)) for a in arc] for r, y in profile]
    k.faces(label, color, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(n)], mat)


def cane(k, x, z, y0, y1, r, knots, tone=0, n=4, a0=0.0, a1=180.0):
    """Um bambu em pé: o gomo claro ou escuro e os nós."""
    half(k, ("Bambu", "BambuClaro")[tone], (BAMBOO, BAMBOO_L)[tone], [(r, y0), (r, y1)], x, z, n, a0, a1)
    for y in knots:
        half(k, "No", NODE, [(r + 0.06, y - 0.08), (r + 0.06, y + 0.08)], x, z, n, a0, a1)


def rope(k, points, w=0.3, z0=0.0, z1=0.18, step=0.62):
    """Corda esticada, em relevo, com as voltas dela riscadas."""
    trail(k, "Corda", ROPE, points, w, z0, z1)
    (x0, y0), (x1, y1) = points[0], points[-1]
    size = math.hypot(x1 - x0, y1 - y0)
    u, v = Vector(((x1 - x0) / size, (y1 - y0) / size)), Vector((-(y1 - y0) / size, (x1 - x0) / size))
    t, half_w = step / 2, 0.27 * w
    while t < size - step / 2:
        c = Vector((x0, y0)) + u * t
        a, b = c - v * half_w - u * 0.12, c + v * half_w + u * 0.12
        k.decal("Trama", ROPE_D, [tuple(a - u * 0.05), tuple(a + u * 0.05), tuple(b + u * 0.05), tuple(b - u * 0.05)], z1 + 0.012)
        t += step


def coil(k, x, z, y, r, turns=3, w=0.26, n=4):
    """As voltas da corda que amarram um bambu, uma em cima da outra, meio de lado."""
    arc = [math.radians(180 - 180 * i / n) for i in range(n + 1)]
    for t in range(turns):
        low = y + w * (t - turns / 2)

        def row(q, up):
            return [(x + (r + q) * math.cos(a), low + up - 0.08 * math.cos(a), z + (r + q) * math.sin(a)) for a in arc]
        a, b = row(0.15, 0.03), row(0.06, w)
        k.faces("Corda", ROPE, [[a[i], a[i + 1], b[i + 1], b[i]] for i in range(n)])


def fringe(k, label, color, top, drop, step, z0=0.0, z1=0.12, jag=0.22, seed=1):
    """Barrado de palha: tiras em ponta penduradas de uma linha (pontos x, y), cada uma de um comprimento."""
    rng = random.Random(seed)
    pts = [Vector(p) for p in top]
    size = [(b - a).length for a, b in zip(pts, pts[1:])]
    total = sum(size)
    n = max(1, round(total / step))

    def spot(d):
        for a, b, s in zip(pts, pts[1:], size):
            if d <= s + 1e-6:
                return a.lerp(b, d / s)
            d -= s
        return pts[-1]
    loops = []
    for i in range(n):
        a, b = spot(total * i / n), spot(total * (i + 1) / n)
        low = drop * (1 + rng.uniform(-jag, jag))
        m = (a + b) / 2 + Vector((rng.uniform(-0.14, 0.14) * step, -low))
        q = (b - a) * 0.17
        z = z1 if i % 2 else z1 - 0.05
        loops.append([(a.x, a.y, z0), (m.x - q.x, m.y - q.y, z), (m.x + q.x, m.y + q.y, z), (b.x, b.y, z0)])
    k.faces(label, color, loops)


# ---------------------------------------------------------------------------
# o balcão: o pranchão em cima do bambu e o tubarão que abocanhou a ponta dele
# ---------------------------------------------------------------------------
FRONT = 18.75  # a frente do Counter (z)
TOP = 4.7  # o tampo: 0,03 acima do Counter
MID, WIDE = -2.2, 2.72  # o meio e a meia largura do pranchão (Z para fora do balcão)
CANES, PITCH, THICK = (-9.95, 7.5), 1.1633, 0.57  # de onde até onde vai o bambu, na frente (dali para a direita é a boca do tubarão), o passo e o raio
BACK = -0.24  # o meio dos bambus da frente: a corda e a saia de palha ainda cabem na frente deles, dentro dos 0,6


def board_outline():
    """O pranchão visto de cima (X, Z): o bico à esquerda de quem entra e a rabeta, à direita, dentro da boca do tubarão."""
    nose = [(-12.95, 0.0), (-12.72, 0.72), (-12.1, 1.42), (-11.2, 2.02), (-10.2, 2.42), (-8.6, WIDE)]
    tail = [(9.4, WIDE), (10.6, 2.5), (11.5, 1.7)]
    up = nose[1:] + tail
    return [nose[0]] + [(x, -z) for x, z in up] + [(x, z) for x, z in reversed(up)]


def rocker(x):
    """O quanto a prancha sobe na ponta do bico."""
    return 0.12 * max(0.0, -10.3 - x) ** 2


def surfboard(f):
    o = [(x, z + MID) for x, z in board_outline()]

    def loop(d, y):
        return [(x, y + rocker(x), z) for x, z in (inset(o, d) if d else o)]
    top, lip, line = loop(0.42, TOP), loop(0.1, TOP - 0.12), loop(0.62, TOP)
    wide, low, under = loop(0.0, TOP - 0.32), loop(0.16, TOP - 0.52), loop(0.6, TOP - 0.62)
    # de baixo para cima: anel anti-horário visto de cima, no plano (X, Z), fica horário; por isso o skin vai do de cima para o de baixo
    f.faces("Prancha", CORAL, skin([top, lip, wide, low, under]))
    f.faces("Friso", SEA_L, skin([line, top]))
    f.flat("Friso", SEA_L, [(-12.2, MID - 0.13), (9.0, MID - 0.13), (9.0, MID + 0.13), (-12.2, MID + 0.13)], TOP + 0.012)
    for x, w in ((-8.35, 0.5), (-7.55, 0.22)):  # duas faixas atravessadas, perto do bico
        f.flat("Prancha", CORAL, [(x, MID - 2.1), (x + w, MID - 2.1), (x + w + 1.1, MID + 2.1), (x + 1.1, MID + 2.1)], TOP + 0.022)
    half_n = len(o) // 2
    for ring, turn in ((line, 1), (under, -1)):  # o tampo e o fundo em tiras de uma beirada à outra: a ponta sobe sem entortar o resto
        a, b = ring[:half_n + 1], [ring[0]] + ring[:half_n - 1:-1]
        strips = [[a[0], a[1], b[1]]] + [[a[i], a[i + 1], b[i + 1], b[i]] for i in range(1, half_n)]
        f.faces("Prancha", WHITE if turn > 0 else CORAL, [q[::-turn] for q in strips])


def counter():
    m = model("BalcaoQuiosque", COUNTER_TRIS)
    k = Kit(m)
    f = k.at((0, 0, FRONT), (0, 180, 0))  # de frente para quem entra: X para a direita dele, Z para fora
    rng = random.Random(8)
    # o fundo escuro, atrás de tudo: o Counter que colide é invisível e ninguém pode ver através do bambu
    f.quad("Fundo", WOOD_D, 20.4, TOP - 0.4, pos=(0, (TOP - 0.4) / 2, -4.1))
    f.quad("Fundo", WOOD_D, 20.4, TOP - 0.4, pos=(0, (TOP - 0.4) / 2, -4.12), rot=(0, 180, 0))
    # o bambu: a frente, as costas e o lado esquerdo de quem entra (o direito é o tubarão)
    a, b = CANES
    n = round((b - a) / PITCH)
    for i in range(n + 1):
        x = a + (b - a) * i / n
        tone, up = (i * 7 // 3) % 2, rng.uniform(-0.25, 0.25)
        cane(f, x, BACK, 0.0, TOP - 0.4, THICK, (0.36 + 0.5 * abs(up), 1.75 + 0.8 * up), tone, n=5, a1=250 if i == 0 else 180)
    back = f.at((0, 0, -4.12), (0, 180, 0))  # de frente para quem está atrás do balcão: é onde ficam os pedestais
    for i in range(n + 3):
        cane(back, -a - (b - a) * i / n, 0.0, 0.0, TOP - 0.4, THICK, (0.9 + 0.35 * (i * 5 % 3), 2.9 + 0.3 * (i * 7 % 4)), (i * 5 // 2) % 2, n=3)
    rope(back, [(-b - 2.6, 2.3), (-a + 0.4, 2.3)], 0.27, 0.42, 0.66, 0.9)
    for x, h, seed in ((8.62, 1.75, 1), (9.72, 1.0, 2)):  # os dois que o tubarão quebrou
        broken(f, x, BACK, h, THICK, seed)
    side = f.at((a, 0, 0), (0, -90, 0))  # x daqui é Z do balcão
    for i in range(3):
        cane(side, -1.15 - 1.16 * i, 0.0, 0.0, TOP - 0.4, THICK, (0.7 + 0.3 * (i % 2), 2.2 - 0.3 * (i % 2)), i % 2, n=5)
    # as duas cordas esticadas e as voltas que amarram, de quatro em quatro bambus
    for y in (0.98, 2.5):
        rope(f, [(a - 0.4, y), (b + 0.45, y)], 0.27, 0.2, 0.42)
        rope(side, [(-4.4, y), (-0.1, y)], 0.27, 0.42, 0.66)
        for i in (1, 5, 9, 13):
            coil(f, a + (b - a) * i / n, BACK, y, THICK)
    # a saia de palha, em duas camadas
    for label, color, y, drop, z0, z1, seed in (("PalhaEscura", STRAW_D, TOP - 0.42, 1.4, 0.34, 0.47, 3), ("Palha", STRAW_L, TOP - 0.4, 0.95, 0.42, 0.58, 5)):
        fringe(f, label, color, [(a - 0.6, y), (b + 0.5, y)], drop, 0.6, z0, z1, seed=seed)
        fringe(side, label, color, [(-4.7, y), (0.35, y)], drop, 0.6, z0 + 0.22, z1 + 0.24, seed=seed + 1)
    surfboard(f)
    shark(f)
    coconut(f.at((-10.0, TOP - 0.02, -1.7), (0, 14, 0)))
    return m


def broken(k, x, z, h, r, seed, n=5):
    """Um bambu quebrado: a ponta lascada."""
    rng = random.Random(seed)
    arc = [math.pi * (1 - 2 * i / (2 * n)) for i in range(2 * n)]
    low = [(x + r * math.cos(a), 0.0, z + r * math.sin(a)) for a in arc]
    top = [(p[0], h + rng.uniform(-0.3, 0.35) + 0.35 * (i % 2), p[2]) for i, p in enumerate(low)]
    k.faces("Bambu", BAMBOO, [[low[i], low[(i + 1) % (2 * n)], top[(i + 1) % (2 * n)], top[i]] for i in range(2 * n)])
    k.faces("No", NODE, [[(x, h - 0.35, z), top[i], top[(i + 1) % (2 * n)]] for i in range(2 * n)])


# --------------------------------------------------------------------------- o tubarão
#  (X, Y, para onde o corpo vai, meia altura, meia largura): da areia até a ponta do focinho
SPINE = [(11.15, 0.0, 90, 1.62, 1.85), (11.17, 1.5, 90, 1.72, 2.12), (11.15, 3.0, 92, 1.76, 2.3), (11.0, 4.45, 99, 1.78, 2.38), (10.65, 5.75, 118, 1.8, 2.4),
         (10.02, 6.6, 146, 1.7, 2.32), (9.15, 7.02, 172, 1.46, 2.12), (8.25, 6.98, 188, 1.12, 1.74), (7.5, 6.76, 198, 0.74, 1.2), (6.95, 6.5, 205, 0.3, 0.5)]
JAW = [(11.0, 2.3, 170, 1.05, 1.8), (10.45, 2.42, 166, 1.16, 2.0), (9.75, 2.62, 160, 1.02, 1.9), (8.9, 2.98, 155, 0.72, 1.5), (8.25, 3.3, 152, 0.3, 0.75)]
AROUND = 14


def body_ring(x, y, turn, a, b, n=AROUND):
    """Um anel do corpo: o ponto 0 é o das costas do bicho e a volta vai pelo lado de quem entra (+Z)."""
    d = math.radians(turn)
    nx, ny = math.sin(d), -math.cos(d)  # para as costas dele: à direita de quem sobe
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        q = 1.0 + 0.06 * abs(math.sin(2 * t))  # um pouco mais cheio que uma elipse
        out.append((x + nx * a * c * q, y + ny * a * c * q, MID + b * s * q))
    return out


def shark(f):
    rings = [[Vector(p) for p in body_ring(*r)] for r in SPINE]
    n = AROUND

    def on(u, j, out=0.0):
        """O ponto da pele no anel u (com fração) e na volta j, um pouco para fora."""
        i, w = min(int(u), len(rings) - 2), u - min(int(u), len(rings) - 2)
        g, v = math.floor(j), j - math.floor(j)
        a, b = (rings[q][g % n].lerp(rings[q][(g + 1) % n], v) for q in (i, i + 1))
        p = a.lerp(b, w)
        c = Vector(SPINE[i][:2]).lerp(Vector(SPINE[i + 1][:2]), w)
        return tuple(p + (p - Vector((c.x, c.y, MID))).normalized() * out)

    def quads(i, js):
        a, b = rings[i], rings[i + 1]
        return [[b[j % n], b[(j + 1) % n], a[(j + 1) % n], a[j % n]] for j in js]
    back, belly = range(-5, 5), range(5, 9)
    for i in range(len(rings) - 1):
        f.faces(*(("Mascara", INK) if i == 5 else ("Tubarao", SHARK)), quads(i, back))
        # por baixo: a barriga branca, o céu da boca vermelho e, na ponta, o focinho
        f.faces(*(("Barriga", WHITE) if i < 3 else ("Boca", MOUTH) if i < 7 else ("Tubarao", SHARK)), quads(i, belly))
    f.faces("Tubarao", SHARK, [rings[-1][::-1]])
    # a queixada, por baixo da prancha: por cima dela, a língua
    jaw = [body_ring(*r, n=10) for r in JAW]
    low = [[b[j], b[(j + 1) % 10], a[(j + 1) % 10], a[j]] for a, b in zip(jaw, jaw[1:]) for j in range(10)]
    up = {0, 1, 8, 9}
    f.faces("Barriga", WHITE, [q for i, q in enumerate(low) if i % 10 not in up] + [jaw[-1][::-1]])
    f.faces("Boca", MOUTH, [q for i, q in enumerate(low) if i % 10 in up])
    # os dentes: na beirada da boca, em cima, e na queixada
    for s in (1, -1):
        for u in (4.55, 5.1, 5.6, 6.1, 6.6):
            tooth(f, on(u, 5 * s), 0.34, -0.86)
        tooth(f, on(7.0, 5.7 * s), 0.3, -0.72)
        for x, y, z in ((9.55, 3.6, 1.62), (8.95, 3.66, 1.36), (8.42, 3.62, 0.82)):
            tooth(f, (x, y, MID + s * z), 0.28, 0.5)
        # os olhos, de vilão, e as guelras
        eye = f.at((9.55, 7.42, MID + s * 2.02), (-20, 0 if s > 0 else 180, 0))
        eye.ball("Olho", WHITE, 0.7, scale=(1, 0.94, 0.42), seg=12, rings=5)
        eye.decal("Mascara", INK, oval(0.29, 0.33, 12, -0.18 * s, -0.08), 0.32)
        eye.decal("Olho", WHITE, oval(0.09, 0.1, 6, -0.1 * s, 0.06), 0.335)
        eye.at((0.04 * s, 0.5, 0.2), (0, 0, 20 * s)).box("Mascara", INK, (1.5, 0.36, 0.44), r=0.14)
        for j in (1.75, 2.35, 2.95):
            for a, b in ((2.35, 2.95), (2.95, 3.5)):
                lines = [on(u, (j + q + 0.35 * abs(u - 2.95)) * s, 0.025) for u, q in ((a, -0.09), (a, 0.09), (b, 0.09), (b, -0.09))]
                f.faces("Mascara", INK, [lines[::-s]])
    # as barbatanas: a das costas, a do lado de quem entra
    fin = [(11.2, 8.0), (11.55, 6.6), (12.3, 5.2), (12.62, 5.6), (12.55, 7.4), (12.92, 9.7), (12.2, 9.35)]
    f.slab("Tubarao", SHARK, fin, 0.62, pos=(0, 0, MID), r=0.16)
    flipper = [(10.75, 2.55), (11.75, 2.65), (12.55, 1.65), (12.8, 0.35), (12.0, 0.7), (11.1, 1.5)]
    f.at((0, 0, 0.16)).slab("Tubarao", SHARK, flipper, 0.42, r=0.13)
    # a areia que ele levantou e as tábuas que arrebentou
    n = 14
    mound = [[(11.05 + 1.9 * q * math.cos(2 * math.pi * i / n) * (1 + 0.06 * (i % 3)), y, MID + 2.7 * q * math.sin(2 * math.pi * i / n) * (1 - 0.05 * (i % 2)))
              for i in range(n)] for q, y in ((0.94, 0.0), (0.86, 0.42), (0.6, 0.75))]
    f.faces("Areia", SAND_L, [q[::-1] for q in skin(mound)] + [mound[-1][::-1]])
    for x, z, a, b, size in ((12.35, -0.3, -20, 14, 1.5), (12.3, -3.7, -16, 160, 1.6)):
        f.at((x, 0.86, z), (0, b, a)).box("Tabua", WOOD_L, (0.62, size, 0.2), r=0.06)


def tooth(k, at, r, h):
    """Um dente: pirâmide de três lados que aponta para cima (h > 0) ou para baixo."""
    x, y, z = at
    base = [(x + r * math.cos(a), y, z + r * 0.8 * math.sin(a)) for a in (math.radians(90 + 120 * i) for i in range(3))]
    tip = (x, y + h, z)
    k.faces("Dente", WHITE, [([base[(i + 1) % 3], base[i], tip] if h > 0 else [base[i], base[(i + 1) % 3], tip]) for i in range(3)])


def coconut(k):
    """O coco gelado, com canudo e guarda-solzinho."""
    k.lathe("Coco", COCO, [(0.0, 0.0), (0.62, 0.02), (1.08, 0.55), (1.12, 1.05), (0.9, 1.6), (0.66, 1.82)], seg=12)
    k.lathe("Polpa", WHITE, [(0.66, 1.82), (0.56, 1.88), (0.5, 1.7), (0.0, 1.62)], seg=12)
    k.tube("Canudo", CORAL, [(0.18, 1.5, 0.1), (0.46, 2.75, 0.14), (1.02, 3.02, 0.16)], 0.085, seg=5)
    k.wire("Canudo", WOOD, [(-0.2, 1.5, 0.0), (-0.74, 3.05, 0.1)], 0.04, seg=3)
    p = k.at((-0.76, 3.1, 0.1), (0, 0, 20))
    n = 8
    rim = [(1.06 * math.cos(2 * math.pi * i / n), -0.42, 1.06 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        a, b = rim[i], rim[(i + 1) % n]
        p.faces("Prancha", (CORAL, YELLOW)[i % 2], [[b, a, (0, 0.14, 0)], [a, b, (0, 0.06, 0)]])


# ---------------------------------------------------------------------------
# o ventilador de folhas de bananeira
# ---------------------------------------------------------------------------
HUB = (0.0, 15.4, 13.0)  # o ponto em que ele gira (builder/interiors.py, LIVE)
BLADES = 5


def fan():
    m = lp.Model("VivoQuiosque", limit=LIVE_TRIS + 150, view=(0.4, -0.7, -1.0), sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    g = "Leque"
    m.spin(g, HUB, (0, 1, 0))
    k = Kit(m).at(HUB)
    k.cyl("Haste", BAMBOO, 1.9, 0.2, pos=(0, 1.35, 0), seg=7)
    k.lathe("Haste", NODE, [(0.62, 1.62), (0.5, 1.3), (0.2, 1.2)], seg=9)
    # o coco do meio, de máscara: os olhos dele olham para baixo
    k.ball(g, HUSK, 0.92, scale=(1, 0.86, 1), seg=10, rings=6)
    k.lathe(g, INK, [(0.62, -0.6), (0.76, -0.5), (0.95, -0.14), (0.95, 0.0)], seg=10)
    for s in (-1, 1):
        eye = k.at((0.33 * s, -0.36, -0.84), (-26, 180 - 20 * s, 0))
        eye.ball(g, WHITE, 0.24, scale=(1, 1, 0.5), seg=8, rings=3)
        eye.decal(g, INK, oval(0.11, 0.13, 6), 0.135)
    for i in range(BLADES):
        banana(k.at((0, 0.1, 0), (0, 360 / BLADES * i, 0)), g, i)
    return m


def banana(k, g, i):
    """Uma folha (ao longo de +X): as duas metades caem da nervura e têm os rasgos do vento; vista por baixo e por cima."""
    def rib(t):
        return 0.7 + 3.8 * t, 0.34 * math.sin(math.pi * min(1.0, t * 1.2)) - 0.62 * t * t
    marks = [0.0, 0.16, 0.36, 0.56, 0.76, 0.9, 1.0]
    wide = [0.12, 0.6, 0.94, 1.04, 0.9, 0.55, 0.0]
    for s, over, under in ((1, LEAF_D, LEAF), (-1, LEAF, LEAF_L)):
        loops = []
        for j in range(len(marks) - 1):
            (xa, ya), (xb, yb) = rib(marks[j]), rib(marks[j + 1])
            wa, wb = wide[j], wide[j + 1]
            cut = 0.16 if (j + i) % 2 and 0 < j < 5 else 0.0  # o rasgo: a tira seguinte começa mais para dentro
            loops.append([(xa, ya, 0), (xb, yb, 0), (xb - 0.05, yb - 0.3 * wb, s * wb), (xa + cut, ya - 0.3 * wa * (1 - cut), s * wa * (1 - cut))])
        k.faces(g, over, [q[::-s] for q in loops])
        k.faces(g, under, [q[::s] for q in loops])
    pts = [rib(t) for t in (0.0, 0.35, 0.7, 0.97)]
    k.tube(g, LEAF_L, [(x, y - 0.05, 0) for x, y in pts], [0.13, 0.11, 0.08, 0.03], seg=4)


# ---------------------------------------------------------------------------
# o piso
# ---------------------------------------------------------------------------
HALL = (-42.4, 42.4, 1.6, 36.6)  # a areia, de parede a parede
PASS = (-23.0, -13.0)  # a passagem do cofre na divisória, em -x
BASE_Y, WET_Y, DECK_Y, FEET_Y, MAT_Y = 0.05, 0.065, 0.1, 0.12, 0.112  # as linhas do piso da fachada vão até 0,032
ROW = 1.94


def floor():
    m = model("PisoQuiosque", FLOOR_TRIS)
    k = Kit(m)
    up = k.at((0, WET_Y, 0), (-90, 0, 0))  # um desenho deitado: x é o x da loja e y é -z
    rng = random.Random(21)
    x0, x1, z0, z1 = HALL
    k.flat("Areia", SAND, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], BASE_Y)
    # o deck: uma sombra e, em cima, as tábuas de pontas desencontradas
    rows = int((z1 - z0) / ROW)
    ends = []
    for r in range(rows):
        z = z0 + ROW * (r + 0.5)
        ends.append((z, -21.5 + rng.uniform(-2.2, 2.2), 21.5 + rng.uniform(-2.2, 2.2)))
    for z, a, b in ends:
        k.flat("Vao", WOOD_D, rect(b - a + 0.5, ROW + 0.02, (a + b) / 2 + 0.1, z + 0.06), WET_Y)
        cuts = [a] + sorted(rng.uniform(a + 9, b - 9) for _ in range(rng.choice((1, 1, 2)))) + [b]
        for c, d in zip(cuts, cuts[1:]):
            if d - c < 3:
                continue
            tone = rng.randrange(3)
            k.flat(("Deck", "DeckClaro", "Deck")[tone], (WOOD, WOOD_L, WOOD)[tone], soft(rect(d - c - 0.14, ROW - 0.2, (c + d) / 2, z), 0.42, 2), DECK_Y)
    # a areia que o vento botou em cima do deck e as ondinhas dela
    for s in (1, -1):
        for cx, cz, rx, rz, seed in ((22.0 * s, 4.6, 5.2, 3.4, 1), (20.6 * s, 34.4, 6.2, 2.6, 2)):
            k.flat("Areia", SAND, clip(puddle(cx, cz, rx, rz, seed + (s > 0) * 5), HALL), DECK_Y + 0.012)
        for i in range(5):  # as ondas compridas que o vento deixou na areia, de duas em duas
            x, z = (30.0 + 5.0 * rng.random()) * s, 5.4 + 6.4 * i
            ripple(up, x, -z, rng.uniform(3.6, 4.8))
            ripple(up, x + rng.uniform(1.2, 2.4) * s, -z - 0.85, rng.uniform(2.0, 2.8))
    towel(k.at((0.0, 0, 13.3), (0, 5, 0)))
    # as pegadas: um pé de chinelo, outro descalço, da areia até o balcão
    for i in range(9):
        t = i / 8
        x, z = -29.0 + 15.6 * t, 25.8 - 6.4 * t + 1.6 * math.sin(3.0 * t)
        step(k, x, z, 68 - 34 * t, 1 if i % 2 else -1)
    return m


def ripple(k, x, y, half_w, n=8):
    """Uma onda da areia: um risco sinuoso que afina nas duas pontas."""
    mid = [(x + half_w * (2 * i / n - 1), y + 0.2 * math.sin(2 * math.pi * i / n), 0.12 * math.sin(math.pi * i / n) ** 0.6) for i in range(n + 1)]
    k.decal("Onda", SAND_D, [(a, b - w) for a, b, w in mid[:-1]] + [mid[-1][:2]] + [(a, b + w) for a, b, w in mid[-2:0:-1]])


def towel(k):
    """A toalha de praia, com a máscara do ladrão estampada: quem entra lê de pé (para cima é o fundo da loja)."""
    wide, deep = 11.6, 5.4
    y, up = MAT_Y, MAT_Y + 0.011
    k.flat("Toalha", CORAL, soft(rect(wide, deep), 0.3, 2), y)
    for s in (1, -1):
        for x, w in ((4.75, 0.7), (3.75, 0.36)):
            k.flat("Areia", SAND, rect(w, deep, x * s, 0), up)
        for i in range(9):
            z = deep * 0.94 * ((i + 0.5) / 9 - 0.5)
            k.flat("Toalha", CORAL, [(s * wide / 2, z - 0.17), (s * (wide / 2 + 0.62), z), (s * wide / 2, z + 0.17)], y)
    # x cresce para a esquerda de quem entra: o desenho é igual dos dois lados
    mask = [(0.0, 0.62), (0.9, 1.35), (2.0, 1.4), (2.75, 0.75), (3.05, -0.1), (2.6, -1.0), (1.6, -1.3), (0.75, -0.95), (0.0, -0.25)]
    k.flat("Vao", WOOD_D, mask + [(-x, z) for x, z in mask[-2:0:-1]], up)
    for s in (1, -1):
        eye = [(1.5 + 0.86 * math.cos(a), 0.06 + 0.56 * math.sin(a)) for a in (2 * math.pi * i / 12 for i in range(12))]
        k.flat("Areia", SAND, [(s * x, z + 0.24 * (x - 1.5)) for x, z in eye], up + 0.008)
        k.flat("Vao", WOOD_D, [(s * 1.42 - 0.12 + x, 0.0 + z) for x, z in oval(0.27, 0.36, 8)], up + 0.016)


def step(k, x, z, turn, side):
    """Uma pegada: side -1 é a do pé descalço (com os dedos), 1 a do chinelo."""
    a = math.radians(turn)
    along, across = Vector((math.sin(a), math.cos(a))), Vector((math.cos(a), -math.sin(a)))
    c = Vector((x, z)) + across * 0.75 * side

    def at(u, v):
        return tuple(c + along * u + across * v * side)
    sole = [(-1.05, -0.12), (-0.98, 0.32), (-0.2, 0.3), (0.55, 0.46), (1.0, 0.24), (1.02, -0.2), (0.5, -0.46), (-0.3, -0.22)]
    if side > 0:
        k.flat("Onda", SAND_D, [at(1.12 * u, 1.12 * v) for u, v in sole], FEET_Y)
        return
    k.flat("Onda", SAND_D, [at(0.9 * u, 0.85 * v) for u, v in sole], FEET_Y)
    for i, r in enumerate((0.2, 0.14, 0.13, 0.11)):
        toe = [(1.16 - 0.035 * i * i + r * math.cos(math.radians(72 * j)), 0.3 - 0.27 * i + r * math.sin(math.radians(72 * j))) for j in range(5)]
        k.flat("Onda", SAND_D, [at(*q) for q in toe], FEET_Y)


def puddle(cx, cz, rx, rz, seed, n=16):
    """Uma mancha de areia de beirada ondulada."""
    rng = random.Random(seed)
    a, b = rng.uniform(0, 6), rng.uniform(0, 6)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        q = 1 + 0.13 * math.sin(2 * t + a) + 0.09 * math.sin(3 * t + b)
        out.append((cx + rx * q * math.cos(t), cz + rz * q * math.sin(t)))
    return out


# ---------------------------------------------------------------------------
# as paredes e o teto
# ---------------------------------------------------------------------------
WALLS = (-42.5, 42.5, 1.5, 36.67)
SKIN = 0.1  # o que é raso começa aqui: na frente do forro que a fachada põe nas paredes (0,09) e atrás dos móveis encostados nelas
CEIL, FALL, LOW = 17.2, 23.0, 15.4  # o teto: reto abaixo das luminárias da fachada (17,43) e, dali para o fundo, caindo até a divisória
RAIL, SEALINE = 4.65, 8.6  # o corrimão da mureta e a linha do horizonte


def roof(z):
    return CEIL if z <= FALL else CEIL + (LOW - CEIL) * (z - FALL) / (WALLS[3] - FALL)


def wall_planks(w, a, b, rows, colors, back, seed=1, label="Mureta"):
    """Tábuas deitadas, com os vãos escuros: rows são as alturas das linhas entre elas."""
    rng = random.Random(seed)
    w.decal("Vao", back, rect(b - a, rows[-1] - rows[0], (a + b) / 2, (rows[0] + rows[-1]) / 2), SKIN)
    for y0, y1 in zip(rows, rows[1:]):
        cuts = [a, b] if b - a < 10 else [a, a + (b - a) * rng.uniform(0.3, 0.7), b]
        for c, d in zip(cuts, cuts[1:]):
            tone = rng.randrange(len(colors))
            w.decal(label + "AB"[tone], colors[tone], rect(d - c - 0.12, y1 - y0 - 0.14, (c + d) / 2, (y0 + y1) / 2), SKIN + 0.02)


def pole(w, a, b, y, r=0.28, z=0.1, knots=5.5, n=3):
    """Um bambu deitado (de a até b), encostado na parede."""
    def row(q, x):
        return [(x, y + q * math.cos(math.pi * i / n), z + q * math.sin(math.pi * i / n)) for i in range(n + 1)]

    def tube(label, color, q, c, d):
        u, v = row(q, c), row(q, d)
        w.faces(label, color, [[u[i + 1], v[i + 1], v[i], u[i]] for i in range(n)])
    tube("Bambu", BAMBOO, r, a, b)
    x = a + knots * 0.6
    while x < b - 0.4:
        tube("No", NODE, r + 0.05, x - 0.09, x + 0.09)
        x += knots


def post(w, x, y1, r=0.52, tie=True, n=3):
    """Um poste de bambu encostado na parede, amarrado no corrimão."""
    cane(w, x, 0.1, 0.1, y1, r, (2.3, 7.4, 12.0), int(abs(x)) % 2, n)
    if tie:
        coil(w, x, 0.1, RAIL, r, 2, 0.3, n)


def view(w, a, b, phase, step=4.2):
    """O mar e o céu do fim de tarde, em faixas de beirada ondulada que dividem a mesma linha (nenhuma por cima da outra)."""
    n = max(2, round((b - a) / step))
    xs = [a + (b - a) * i / n for i in range(n + 1)]

    def line(y, amp, wave, turn):
        return [(x, y + amp * math.sin(x / wave + turn + phase)) for x in xs]
    shore = line(5.7, 0.24, 2.6, 0.0)
    edges = [line(RAIL, 0, 1, 0), shore, [(x, y + 0.3) for x, y in shore], line(7.1, 0.16, 3.1, 1.0), line(SEALINE, 0, 1, 0),
             line(10.2, 0.26, 6.5, 0.4), line(12.0, 0.34, 7.5, 2.0), line(14.0, 0.4, 8.5, 3.1), line(CEIL, 0, 1, 0)]
    tones = [("MarClaro", SEA_L), ("Espuma", WHITE), ("Mar", SEA), ("MarFundo", SEA_D)] + [("Ceu" + str(i), c) for i, c in enumerate(DUSK)]
    for (label, color), u, v in zip(tones, edges, edges[1:]):
        w.faces(label, color, [[(*u[i], SKIN), (*u[i + 1], SKIN), (*v[i + 1], SKIN), (*v[i], SKIN)] for i in range(n)])


def sunset(w, x, r):
    """O sol entrando no mar, a claridade em volta e o rastro dele na água."""
    n = 16
    for label, color, q, z, mat in (("Ceu0", DUSK[0], r + 1.4, 0.02, ""), ("Sol", SUN, r, 0.04, NEON)):
        w.decal(label, color, [(x + q * math.cos(math.pi * i / n), SEALINE + q * math.sin(math.pi * i / n)) for i in range(n + 1)], SKIN + z, mat)
    for d, half_w, y in ((0.0, 0.92, 8.2), (0.05, 0.7, 7.55), (-0.06, 0.8, 6.85), (0.04, 0.5, 6.25)):
        w.decal("Sol", SUN, soft(rect(2 * r * half_w, 0.2, x + r * d, y), 0.1, 1), SKIN + 0.04, NEON)


def cloud(w, x, y, s):
    """Uma nuvem comprida, de barriga reta, acesa pelo sol."""
    pts = [(3.5, 0.0)]
    for cx, r, a, b in ((2.5, 0.55, 0, 115), (0.7, 1.05, 25, 150), (-1.35, 0.72, 45, 150), (-2.75, 0.42, 60, 180)):
        pts += [(cx + 1.25 * r * math.cos(math.radians(a + (b - a) * i / 4)), 0.1 + r * math.sin(math.radians(a + (b - a) * i / 4))) for i in range(5)]
    pts.append((-3.4, 0.0))
    w.decal("Ceu0", DUSK[0], [(x + s * px, y + s * py) for px, py in pts], SKIN + 0.05)


def island(w, x, r, lean=1):
    """Uma ilha no horizonte com um coqueiro torto."""
    z = SKIN + 0.06
    w.decal("Morro", HILL, [(x + r * math.cos(math.pi * i / 8), SEALINE - 0.04 + 0.3 * r * math.sin(math.pi * i / 8)) for i in range(9)], z)
    top = (x + 1.15 * lean, SEALINE + 0.3 * r + 3.5)
    trail(w, "Morro", HILL, [(x, SEALINE + 0.26 * r), (x + 0.25 * lean, SEALINE + 0.3 * r + 1.8), top], 0.26, z)
    for a in (-18, 22, 74, 118, 160, 204):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        w.decal("Morro", HILL, [top, (top[0] + 1.0 * c - 0.3 * s, top[1] + 1.0 * s + 0.3 * abs(c) + 0.12), (top[0] + 2.0 * c, top[1] + 1.6 * s - 0.62)], z)


def eave(w, points, seed, dark=True):
    """O beiral de palha em volta da sala, em duas camadas."""
    if dark:
        fringe(w, "PalhaEscura", STRAW_D, points, 2.5, 2.0, 0.5, 0.8, 0.16, seed)
    fringe(w, "PalhaClara", STRAW_L, points, 1.7, 1.55, 0.9, 1.25, 0.18, seed + 1)


def thatch(k):
    """O teto de palha: as fiadas de feixes (a sombra de cada fiada e os vãos em ponta entre um feixe e outro) e, por baixo, os caibros e as ripas."""
    x0, x1, z0, z1 = WALLS
    k.faces("Palha", STRAW, [[(x0, roof(a), a), (x1, roof(a), a), (x1, roof(b), b), (x0, roof(b), b)] for a, b in ((z0, FALL), (FALL, z1))])
    rng = random.Random(4)
    n, z, r = 32, z0 + 1.2, 0
    while z < z1 - 1.5:
        loops = [[(x0, roof(z) - 0.03, z), (x1, roof(z) - 0.03, z), (x1, roof(z + 0.3) - 0.03, z + 0.3), (x0, roof(z + 0.3) - 0.03, z + 0.3)]]
        for i in range(n):
            x, w = x0 + (x1 - x0) * (i + 0.25 + 0.5 * (r % 2) + rng.uniform(-0.12, 0.12)) / n, rng.uniform(0.34, 0.6)
            tip = min(z1 - 0.1, z + rng.uniform(1.7, 2.9))
            loops.append([(x - w, roof(z) - 0.03, z + 0.2), (x + w, roof(z) - 0.03, z + 0.2), (x + rng.uniform(-0.3, 0.3), roof(tip) - 0.03, tip)])
        k.faces("Teto", STRAW_D, loops)
        z, r = z + 3.3, r + 1

    def beam(a, b, r, drop, label, color, n=3):
        """Meio bambu deitado no teto, do ponto a ao b (x, z), que mostra só a barriga."""
        (xa, za), (xb, zb) = a, b
        long = math.hypot(xb - xa, zb - za)
        ox, oz = -(zb - za) / long, (xb - xa) / long  # para o lado
        rows = [[(x + ox * r * math.cos(t), roof(z) - drop - r * math.sin(t), z + oz * r * math.cos(t)) for t in (math.pi * j / n for j in range(n + 1))]
                for x, z in (a, b)]
        k.faces(label, color, [[rows[0][j], rows[0][j + 1], rows[1][j + 1], rows[1][j]] for j in range(n)])
    for z in (9.4, 16.8, 30.2):
        beam((x0, z), (x1, z), 0.3, 0.42, "BambuClaro", BAMBOO_L)
    for i, x in enumerate((-34.0, -20.6, -7.2, 7.2, 20.6, 34.0)):
        for a, b in ((z0, FALL), (FALL, z1)):
            beam((x, a), (x, b), 0.52, 0.12, "Bambu", BAMBOO)
        for z in (4.4 + 1.3 * (i % 3), 13.0 - i % 2, 21.0 - i % 2, 26.6 + i % 3):
            beam((x, z - 0.12), (x, z + 0.12), 0.59, 0.12, "No", NODE)


def basket(k, z):
    """A luz do caixa (a Pendant do shops.py, em (0, 15,9, z)) dentro de um cesto trançado: a boca é funda e as aletas escondem a lâmpada."""
    n = 20

    def loop(a, b, y):
        return [(a * math.cos(2 * math.pi * i / n), y, z + b * math.sin(2 * math.pi * i / n)) for i in range(n)]
    rows = [loop(3.3, 2.1, 16.95), loop(4.0, 2.55, 16.3), loop(4.55, 2.95, 15.45), loop(4.8, 3.15, 14.6)]
    for j, (u, v) in enumerate(zip(rows, rows[1:])):
        sides = skin([u, v])
        k.faces("Palha", STRAW, sides[j % 2::2])
        k.faces("PalhaClara", STRAW_L, sides[(j + 1) % 2::2])
    k.faces("Corda", ROPE, skin([loop(4.8, 3.15, 14.6), loop(4.96, 3.3, 14.42), loop(4.8, 3.15, 14.24), loop(4.5, 2.88, 14.3)]))
    k.faces("Teto", STRAW_D, skin([loop(4.5, 2.88, 14.3), loop(4.0, 2.5, 16.4)]))
    for i in range(5):
        zz = 0.95 * (i - 2)
        x = 4.4 * math.sqrt(1 - (zz / 2.85) ** 2)
        for s in (-1, 1):
            k.faces("Teto", STRAW_D, [[(-x * s, 14.45, z + zz), (x * s, 14.45, z + zz), (x * s, 15.3, z + zz), (-x * s, 15.3, z + zz)][::-1]])
    for x in (-3.4, 3.4):
        k.wire("Corda", ROPE, [(x, 16.8, z), (x, CEIL, z)], 0.09, seg=4)


def oar(w, x, y, turn):
    """Um remo pendurado na parede."""
    q = w.at((x, y, 0.05), (0, 0, turn))
    trail(q, "Remo", WOOD_L, [(0, -3.4), (0, 4.4)], 0.36, 0.1, 0.34)
    blade = [(0.3, -3.0), (0.78, -3.7), (0.82, -5.3), (0.45, -5.95), (-0.45, -5.95), (-0.82, -5.3), (-0.78, -3.7), (-0.3, -3.0)]
    plate(q, "Pa", CORAL, blade[::-1], 0.1, 0.32, r=0.1)
    q.decal("Espuma", WHITE, rect(1.4, 0.4, 0, -4.35), 0.335)
    q.box("Remo", WOOD_L, (0.95, 0.34, 0.3), pos=(0, 4.5, 0.24), r=0.1)


def crab(w, x, y):
    """O siri mascarado em cima do corrimão, com o pé de chinelo que falta."""
    k = w.at((x, y, 0.62), (0, 0, 0), 0.88)
    k.ball("Siri", CORAL, 1.0, pos=(0, 0.62, 0), scale=(1.08, 0.62, 0.56), seg=9, rings=4)
    k.lathe("Vao", WOOD_D, [(1.03, -0.12), (1.02, 0.14)], pos=(0, 0.72, 0), scale=(1.06, 1.3, 0.56), seg=9)
    for s in (-1, 1):
        k.ball("Olho", WHITE, 0.25, pos=(0.36 * s, 1.02, 0.5), scale=(1, 1.1, 0.6), seg=7, rings=3)
        k.decal("Vao", WOOD_D, oval(0.11, 0.13, 6, 0.36 * s + 0.06, 1.05), 0.66)
        for i in range(3):  # as perninhas
            a = k.at((0.72 * s, 0.4, 0.1), (0, 0, -s * (12 + 26 * i)))
            a.faces("Siri", CORAL, [[(0, -0.1, 0.1), (0.85 * s, -0.28, 0.12), (0, 0.12, 0.1)][::s]])
    k.tube("Siri", CORAL, [(0.8, 0.8, 0.05), (1.4, 1.1, 0.1), (1.3, 1.75, 0.1)], [0.16, 0.17, 0.2], seg=4)
    k.tube("Siri", CORAL, [(-0.8, 0.75, 0.05), (-1.35, 0.75, 0.15), (-1.5, 1.2, 0.2)], [0.16, 0.17, 0.2], seg=4)
    for cx, cy, a in ((1.25, 1.95, 8), (-1.55, 1.45, 14)):
        c = k.at((cx, cy, 0.12), (0, 0, a))
        c.slab("Siri", CORAL, [(-0.12, -0.2), (0.2, -0.2), (0.42, 0.2), (0.3, 0.72), (0.1, 0.36), (-0.22, 0.7), (-0.36, 0.2)], 0.34, r=0.08)
    # o chinelo, no alto da pinça da direita
    c = k.at((1.32, 3.3, 0.12), (0, 0, -16))
    sole = [(0.0, -1.15), (0.4, -0.95), (0.46, -0.3), (0.42, 0.3), (0.58, 0.85), (0.3, 1.3), (-0.12, 1.36), (-0.44, 0.95), (-0.42, 0.2), (-0.38, -0.7)]
    c.slab("Chinelo", DUSK[1], sole, 0.26, r=0.06)
    for s in (-1, 1):
        trail(c, "Mar", SEA, [(0.05, 0.72), (0.33 * s, 0.22), (0.4 * s, -0.34)], 0.16, 0.13, 0.26)


def room():
    m = model("SalaoQuiosque", ROOM_TRIS)
    k = Kit(m)
    w = frames(k, WALLS)
    x0, x1, z0, z1 = WALLS
    low = [0.95, 2.0, 3.1, 4.2, RAIL]
    thatch(k)
    # o fundo (x aqui é -x da loja: cresce para a direita de quem entra), dos dois lados da passagem do cofre
    q = w["back"]
    for i, (a, b) in enumerate(((-x1, PASS[0]), (PASS[1], -x0))):
        view(q, a, b, 0.7 * i)
        wall_planks(q, a, b, low, (WOOD, WOOD_L), WOOD_D, 3 + i)
    for a, b in ((-x1, PASS[0]), (PASS[1], -8.2), (-1.8, -x0)):  # o corrimão para na geladeira
        pole(q, a, b, RAIL)
    sunset(q, 0.0, 6.2)
    island(q, 30.0, 4.4)
    for x, y, s in ((-32.5, 12.4, 1.25), (13.6, 12.4, 1.2)):
        cloud(q, x, y, s)
    for x in (-41.75, PASS[0] - 0.75, PASS[1] + 0.75, 14.3, 41.75):
        post(q, x, LOW)
    eave(q, [(-x1, LOW + 0.1), (-x0, LOW + 0.1)], 11)
    # os lados: right é o das pranchas (à esquerda de quem entra), left é o da prateleira de chinelos
    top = [(z0, CEIL), (FALL, CEIL), (z1, LOW)]
    q = w["right"]
    view(q, z0, z1, 1.9)
    wall_planks(q, z0, z1, low, (WOOD, WOOD_L), WOOD_D, 7)
    for a, b in ((z0, 7.2), (18.8, z1)):
        pole(q, a, b, RAIL)
    for x in (2.25, 19.55, 26.0):
        post(q, x, roof(x))
    cloud(q, 13.0, 12.4, 1.3)
    oar(q, 30.9, 10.6, 40)
    oar(q, 30.9, 10.6, -40)
    eave(q, top, 13)
    q = w["left"]
    view(q, -z1, -z0, 0.3)
    wall_planks(q, -z1, -z0, low, (WOOD, WOOD_L), WOOD_D, 9)
    for a, b in ((-z1, -26.1), (-17.9, -z0)):
        pole(q, a, b, RAIL)
    for x in (2.25, 13.95, 27.0):
        post(q, -x, roof(x))
    island(q, -31.6, 4.0, -1)
    cloud(q, -21.0, 12.2, 1.25)
    crab(q, -16.25, RAIL + 0.26)
    eave(q, [(-x, y) for x, y in reversed(top)], 15)
    # a frente: tábuas de cima a baixo, menos na porta e nas vitrines
    q = w["front"]
    for s in (-1, 1):
        for a, b, rows in ((27.2, x1, (0.95, 2.6, 4.3, 6.0, 7.7, 9.4, 11.1, 12.8, 14.5, CEIL)), (8.6, 11.8, (0.95, 3.0, 5.0, 7.0, 9.0, 11.0, 12.4)),
                           (2.3, 27.2, (12.6, 14.6, CEIL)), (11.8, 27.2, (0.95, 2.6, 4.4))):
            a, b = sorted((a * s, b * s))
            wall_planks(q, a, b, rows, (WOOD, WOOD_L), WOOD_D, int(abs(a)), "Tabua")
        for x in (9.9, 27.9):
            post(q, x * s, CEIL, tie=False)
        mat(q, 35.2 * s, 9.6, 10.6, 7.0)
        a, b = sorted((2.4 * s, x1 * s))
        eave(q, [(a, CEIL), (b, CEIL)], 17 + s, dark=False)
    basket(k, 21)
    return m


def mat(w, x, y, wide, tall):
    """Uma esteira de palha pendurada numa vara de bambu: as varetas deitadas, os fios que as prendem e as duas barras de coral."""
    a, b, c, d = x - wide / 2, x + wide / 2, y - tall / 2, y + tall / 2
    w.decal("Palha", STRAW, rect(wide, tall, x, y), SKIN + 0.05)
    n = 9
    for i in range(1, n):
        w.decal("Teto", STRAW_D, rect(wide, 0.13, x, c + tall * i / n), SKIN + 0.065)
    for q in (-0.3, 0.3):
        w.decal("BambuClaro", BAMBOO_L, rect(0.2, tall, x + wide * q, y), SKIN + 0.08)
    for edge in (c, d):
        trail(w, "Coral", CORAL, [(a, edge), (b, edge)], 0.4, SKIN + 0.05, SKIN + 0.15)
    pole(w, a - 0.6, b + 0.6, d + 0.4, 0.26, 0.12, 4.4)


PARTS = {"BalcaoQuiosque": counter, "VivoQuiosque": fan, "PisoQuiosque": floor, "SalaoQuiosque": room}


def build():
    return [make() for make in PARTS.values()]


if __name__ == "__main__":
    lp.run(build)
