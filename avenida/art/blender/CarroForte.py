"""O carro-forte (Config.Armored; quem anima é a tela, StarterPlayerScripts/ArmoredTruck): um caminhãozinho gordo com cara de buldogue, que
mostra os dentes de baixo e é dirigido por um vira-lata caramelo de quepe. Frente para -Z, o chão em y = 0 e a peça Pivot embaixo do meio dele.
  - Lata0 a Lata3: a mesma lataria, inteira e em três amassados; a tela mostra uma de cada vez.
  - Roxo (do 1º amassado), Curativo e Dente (do 2º: o dente cai), Galo (do 3º): o que aparece ou some conforme ele apanha.
  - RodaF e RodaT giram no eixo delas; PortaE e PortaD (o cofre de trás) voam quando estoura e mostram o dinheiro.
  - CaoCabeca, Santo, Buzina, Luz, Bandeira, PlacaE e PlacaD: peças soltas para a tela mexer. Os textos das placas são da tela (duas línguas).

Rodar: python3 avenida/art/blender/build_all.py CarroForte"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from Bichinhos import aim, eye, on_ball, stick  # noqa: E402

GREEN, DEEP, MINT = lp.rgb(28, 160, 130), lp.rgb(14, 104, 92), lp.rgb(112, 214, 176)
CREAM, WHITE = lp.rgb(255, 236, 200), lp.rgb(252, 250, 244)
NAVY, INK, TIRE = lp.rgb(40, 46, 78), lp.rgb(26, 28, 40), lp.rgb(48, 48, 58)
GOLD, STEEL, TAPE = lp.rgb(255, 196, 48), lp.rgb(198, 208, 218), lp.rgb(170, 176, 186)
PINK, BLUE, RED = lp.rgb(255, 92, 128), lp.rgb(70, 150, 255), lp.rgb(232, 50, 58)
FUR, EAR, TONGUE = lp.rgb(222, 150, 76), lp.rgb(140, 88, 50), lp.rgb(255, 124, 150)
BILL, SKIN, BRUISE, PLASTER = lp.rgb(74, 200, 96), lp.rgb(238, 190, 150), lp.rgb(150, 92, 190), lp.rgb(255, 214, 172)
AMBER = lp.rgb(255, 150, 30)

LIMIT = 12500  # as quatro latarias juntas, antes da limpeza; de cada vez aparece uma (test_carro_forte cobra o que se vê)
FRONT, REAR, R = -4.45, 3.7, 1.35  # os eixos e o raio das rodas (a tela usa os do models.json)
VAULT = ((-3.0, 1.45, -1.5), (3.0, 7.5, 6.1))
TUB = ((-2.8, 1.45, -4.7), (2.8, 4.0, -1.2))
ROOF = ((-2.9, 6.3, -5.0), (2.9, 7.2, -1.2))
HOOD = ((-2.6, 1.45, -6.55), (2.6, 3.75, -4.0))
TRIM = 6.05  # onde o verde vira creme no cofre
BELLY = 0.055  # a barriga dos lados

# os amassados: (onde, raio, quanto, para onde), somados a cada estágio
DENTS = [
    [],
    [((1.6, 3.75, -4.9), 1.3, 0.5, (0, -1, 0.2)), ((3.1, 2.5, 0.4), 1.3, 0.42, (-1, 0, 0)), ((-3.1, 2.4, 1.4), 1.2, 0.4, (1, 0, 0)),
     ((-2.9, 6.9, -0.9), 1.4, 0.5, (0.7, -0.7, 0.3))],
    [((-1.2, 7.2, -3.6), 1.7, 0.42, (0, -1, 0)), ((3.0, 7.0, -0.8), 1.9, 0.8, (-0.7, -0.6, 0.3)), ((-3.1, 5.6, 5.4), 1.7, 0.55, (1, 0, -0.3)),
     ((-1.5, 3.7, -5.0), 1.2, 0.42, (0, -1, 0.2)), ((2.9, 7.1, 5.3), 1.7, 0.6, (-0.6, -0.8, -0.2))],
    [((0.4, 7.6, 2.4), 2.9, 1.0, (0, -1, 0)), ((1.4, 7.2, -3.0), 1.9, 0.5, (0, -1, 0)), ((-2.9, 7.2, 3.6), 2.0, 0.7, (0.7, -0.7, 0)),
     ((3.1, 5.7, 1.0), 1.8, 0.6, (-1, 0, 0)), ((0.0, 3.8, -5.6), 1.6, 0.5, (0, -1, 0.3)), ((3.0, 2.6, 5.8), 1.6, 0.6, (-0.6, 0, -0.8))],
]


def steps(low, high, r, cuts, extra=(), fine=True):
    """As linhas da grade num eixo: os cantos redondos (dois passos de cada lado, ou um), `cuts` divisões no meio e as linhas pedidas."""
    t = r * (1 - math.tan(math.pi / 8))
    inner = [low + r + (high - low - 2 * r) * k / cuts for k in range(cuts + 1)]
    line = [low] + ([low + t] if fine else []) + inner + ([high - t] if fine else []) + [high]
    for e in extra:
        near = min(range(3, len(line) - 3), key=lambda i: abs(line[i] - e))
        line[near] = e
    return line


def push(p, dents):
    """O ponto da lataria depois das pancadas."""
    q = p.copy()
    for c, reach, depth, way in dents:
        w = max(0.0, 1 - (p - lp.Vector(c)).length_squared / reach ** 2) ** 1.5
        q += lp.Vector(way).normalized() * depth * w
    return q


def shape_trim(bm, dents=(), **kw):
    """O friso, que entorta junto com a lata."""
    lp.shape_loop(bm, **kw)
    for v in bm.verts:
        v.co = push(v.co, dents)


def shape_puff(bm, box, r, cuts=(3, 4, 5), belly=0.0, keep=None, split=(), dents=(), fine=True):
    """Uma caixa fofa: cantos de raio r, os lados com `belly` de barriga, só a faixa de altura `keep`, e os amassados."""
    lo, hi = box
    lines = [steps(lo[a], hi[a], r, cuts[a], split if a == 1 else (), fine) for a in range(3)]
    n = [len(line) for line in lines]
    mid, half = (lo[1] + hi[1]) / 2, (hi[1] - lo[1]) / 2
    made = {}

    def vert(i):
        if i not in made:
            p = lp.Vector([lines[a][i[a]] for a in range(3)])
            core = lp.Vector([min(max(p[a], lo[a] + r), hi[a] - r) for a in range(3)])
            d = p - core
            if d.length > 1e-6:
                p = core + d.normalized() * r
            swell = belly * (1 - ((p.y - mid) / half) ** 2)
            p.x *= 1 + swell
            made[i] = bm.verts.new(push(p, dents))
        return made[i]

    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for side in (0, n[a] - 1):
            for j in range(n[b] - 1):
                for k in range(n[c] - 1):
                    quad = []
                    for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        i = [0, 0, 0]
                        i[a], i[b], i[c] = side, j + u, k + v
                        quad.append(tuple(i))
                    high = sum(lines[1][i[1]] for i in quad) / 4
                    if keep and not keep[0] <= high <= keep[1] or a == 1 and side == 0:
                        continue  # fora da faixa, ou o fundo, que ninguém vê
                    corners = [vert(i) for i in quad]
                    bm.faces.new(corners if side else corners[::-1])
    bm.normal_update()


def tin(m, stage):
    """A lataria de um estágio: o cofre verde de teto creme, a cabine sem vidro, o teto dela e o focinho."""
    label = f"Lata{stage}"
    m.separate(label)
    dents = [d for step in DENTS[:stage + 1] for d in step]

    def puff(color, box, r, cuts, **kw):
        near = [d for d in dents if all(box[0][a] - d[1] < d[0][a] < box[1][a] + d[1] for a in range(3))]
        m.add(label, color, shape_puff, box=box, r=r, cuts=cuts, dents=near, **kw)

    puff(GREEN, VAULT, 0.95, (2, 3, 4), belly=BELLY, split=(TRIM,), keep=(0, TRIM))
    puff(CREAM, VAULT, 0.95, (2, 3, 4), belly=BELLY, split=(TRIM,), keep=(TRIM, 9))
    puff(GREEN, TUB, 0.55, (2, 1, 2), fine=False)
    puff(CREAM, ROOF, 0.42, (3, 1, 2), fine=False)
    puff(GREEN, HOOD, 0.8, (3, 1, 1))
    m.add(label, GOLD, shape_trim, points=around(TRIM, 0.02), radius=0.12, normal=(0, 1, 0), segments=4, dents=dents)


def around(y, out=0.0, box=VAULT, r=0.95, n=4):
    """Os pontos em volta do cofre na altura y (o friso dourado que esconde a emenda das cores)."""
    lo, hi = box
    mid, half = (lo[1] + hi[1]) / 2, (hi[1] - lo[1]) / 2
    grow = 1 + BELLY * (1 - ((y - mid) / half) ** 2)
    line = lp.rounded_outline([(lo[0] * grow - out, lo[2] - out), (hi[0] * grow + out, lo[2] - out), (hi[0] * grow + out, hi[2] + out), (lo[0] * grow - out, hi[2] + out)], r, n)
    return [(x, y, z) for x, z in line]


def body(m):
    m.box("Chassi", INK, (3.8, 1.0, 11.6), pos=(0, 1.2, 0))
    # o encosto escuro atrás do motorista e as colunas da frente
    m.box("Encosto", NAVY, (5.0, 2.7, 0.3), pos=(0, 5.05, -1.55), bevel=0.12)
    for s in (-1, 1):
        m.tube("Coluna", GREEN, [(s * 2.42, 3.7, -4.35), (s * 2.5, 6.5, -4.62)], 0.21, segments=8, cap_rings=1)
    # os para-lamas: meia-lua gorda em cima de cada roda
    for z in (FRONT, REAR):
        arc = [(0, R + 1.72 * math.sin(a), 1.72 * math.cos(a)) for a in (math.pi * (k / 6 * 1.04 - 0.02) for k in range(7))]
        for s in (-1, 1):
            m.add("Paralama", DEEP, lp.shape_sweep, lp.place((s * 2.62, 0, z), (0, 0, 0), (2.5, 1, 1)), points=arc, radius=0.31, segments=6)
    # a faixa pintada à mão, como a das carrocerias: losangos e bolinhas (cada forma atravessa o cofre e aparece dos dois lados)
    y, wide = 3.42, 2 * 3.0 * (1 + BELLY)
    m.slab("Faixa", CREAM, lp.rounded_outline([(-0.95, y - 0.34), (5.75, y - 0.34), (5.75, y + 0.34), (-0.95, y + 0.34)], 0.24, 1), wide + 0.03)
    for k in range(7):
        z = -0.42 + 0.94 * k
        m.slab("Losango", (PINK, BLUE)[k % 2], [(z - 0.3, y), (z, y - 0.25), (z + 0.3, y), (z, y + 0.25)], wide + 0.09)
        if k < 6:
            m.slab("Pingo", GOLD, [(z + 0.38, y), (z + 0.47, y - 0.09), (z + 0.56, y), (z + 0.47, y + 0.09)], wide + 0.09)
    # os rebites dourados do cofre
    for s in (-1, 1):
        for z, high in ((-0.75, 5.55), (5.35, 5.55), (-0.75, 4.3), (5.45, 4.3)):
            m.dome("Friso", GOLD, 0.15, 0.1, pos=(s * 3.1, high, z), rot=(0, 0, -s * 90), segments=6, rings=1)
    # remendos de fita prateada: a gambiarra que ele já traz de casa
    for pos, rot in (((-3.17, 2.35, 0.1), (32, 0, 0)), ((-3.19, 2.35, 0.1), (-32, 0, 0)), ((3.17, 2.3, 1.35), (32, 0, 0)), ((3.19, 2.3, 1.35), (-32, 0, 0))):
        m.box("Fita", TAPE, (0.05, 0.34, 1.5), pos=pos, rot=rot)
    m.box("Fita", TAPE, (1.7, 0.05, 0.42), pos=(1.75, 7.22, -4.1), rot=(0, 24, 0))
    m.box("Fita", TAPE, (1.5, 0.05, 0.42), pos=(1.75, 7.24, -4.1), rot=(0, -38, 0))
    # o para-choque de trás, onde vai a frase
    m.add("Parachoque", STEEL, shape_puff, box=((-2.95, 0.72, 5.9), (2.95, 1.78, 6.8)), r=0.3, cuts=(1, 1, 1), fine=False)
    for s in (-1, 1):
        m.lathe("Lanterna", RED, [(0.3, 0), (0.3, 0.1), (0.18, 0.18), (0, 0.2)], pos=(s * 2.55, 2.35, 6.0), rot=(90, 0, 0), segments=10)


def face(m):
    """A cara de buldogue: olhos de farol debaixo da pálpebra brava, bochecha, nariz, a boca e o queixo com os dois dentes."""
    for label in ("Roxo", "Curativo", "Dente", "Galo", "Queixo", "Pupila"):
        m.separate(label)
    for s in (-1, 1):
        at = (s * 1.42, 3.72, -5.95)
        m.sphere("Olho", WHITE, 0.95, pos=at, scale=(1, 1.04, 0.86), segments=14, rings=7)
        m.torus("Aro", GOLD, 0.96, 0.11, pos=(at[0], at[1], at[2] + 0.16), rot=(90, 0, 0), segments=14, tube_segments=3)
        # a pupila olha para a frente e para dentro
        for color, r, way, out in ((INK, 0.48, (-s * 0.14, -0.14, -1), -0.06), (WHITE, 0.16, (s * 0.02, 0.02, -1), 0.07)):
            base, n = on_ball(at, (0.95, 0.99, 0.82), way, out)
            m.dome("Pupila", color, r, 0.12, pos=base, rot=aim(n), segments=12 if r > 0.2 else 6, rings=1)
        # a pálpebra: a tampa de cima do olho, um dedo maior, caída para o meio
        m.lathe("Palpebra", DEEP, [(0.0, 0.3), (0.99, 0.34), (0.86, 0.66), (0.52, 0.97), (0, 1.09)], pos=(at[0], at[1] + 0.04, at[2] + 0.02), rot=(-20, 0, s * 20), segments=12)
        # a bochecha com os três furinhos de bigode
        cheek = (s * 1.02, 2.72, -6.35)
        m.sphere("Bochecha", MINT, 1.0, pos=cheek, scale=(1.08, 0.66, 0.5), segments=12, rings=5)
        for dx, dy in ((0.05, 0.12), (0.4, 0.2), (0.32, -0.14)):
            stick(m, "Bigode", DEEP, 0.075, cheek, (1.08, 0.66, 0.5), (s * dx, dy * 0.6, -1), height=0.05, segments=5, rings=1)
        # as orelhas, caídas dos dois lados do teto da cabine
        m.capsule("Palpebra", DEEP, 0.75, 0.3, radius2=0.52, pos=(s * 3.2, 6.5, -3.9), rot=(10, 0, s * 158), scale=(0.55, 1, 1.15), segments=8, rings=2)
        # o retrovisor
        m.tube("Chassi", INK, [(s * 2.6, 4.3, -4.5), (s * 3.3, 4.6, -4.75)], 0.08, segments=5, cap_rings=1)
        m.capsule("Aro", GOLD, 0.4, 0.25, pos=(s * 3.4, 4.75, -4.8), scale=(1, 1, 0.5), segments=8, rings=1)
        # o dente de baixo (o da direita dele cai no segundo amassado)
        m.capsule("Dente" if s > 0 else "Olho", WHITE, 0.4, 0.27, radius2=0.2, pos=(s * 1.32, 1.98, -6.9), rot=(-6, 0, -s * 5), segments=8, rings=2)
    m.sphere("Nariz", INK, 0.46, pos=(0, 3.12, -6.72), scale=(1.25, 0.82, 0.7), segments=10, rings=6)
    m.sphere("Olho", WHITE, 0.1, pos=(0.17, 3.31, -6.99), scale=(1.4, 0.8, 0.6), segments=6, rings=4)
    mouth = lp.rounded_outline([(-1.95, 1.45), (1.95, 1.45), (1.95, 2.5), (-1.95, 2.5)], 0.4, 3)
    m.slab("Nariz", INK, mouth, 0.36, pos=(0, 0, -6.5), plane="XY")
    m.tube("Queixo", STEEL, [(-2.95, 1.2, -5.7), (-2.62, 1.2, -6.5), (-1.4, 1.22, -6.92), (1.4, 1.22, -6.92), (2.62, 1.2, -6.5), (2.95, 1.2, -5.7)], [0.42, 0.47, 0.5, 0.5, 0.47, 0.42], segments=9, cap_rings=1)
    # o que aparece conforme ele apanha: o olho roxo, o curativo cruzado e o galo na testa
    m.sphere("Roxo", BRUISE, 1.2, pos=(1.42, 3.66, -5.72), scale=(1.02, 0.98, 0.6), segments=16, rings=7)
    lid, n = on_ball((-1.42, 3.76, -5.93), (0.99, 0.99, 0.95), (-0.12, 0.5, -0.75), 0.02)
    for turn, h in ((35, 0.0), (-42, 0.05)):
        strip = lp.place(lid, aim(n)) @ lp.place((0, h, 0), (0, turn, 0))
        m.add("Curativo", PLASTER, lp.shape_slab, strip, outline=lp.rounded_outline([(-0.62, -0.2), (0.62, -0.2), (0.62, 0.2), (-0.62, 0.2)], 0.19, 2), depth=0.09, plane="XZ")
    m.dome("Galo", RED, 0.62, 0.85, pos=(1.3, 6.95, -4.2), rot=(-16, 0, -10), segments=12, rings=3)


def wheels(m):
    for label, z in (("RodaF", FRONT), ("RodaT", REAR)):
        m.spin(label, (0, R, z), (1, 0, 0))
        for s in (-1, 1):
            tire = [(R - 0.13, -0.62), (R, -0.36), (R, 0.36), (R - 0.13, 0.62)]
            m.lathe(label, TIRE, tire, pos=(s * 2.58, R, z), rot=(0, 0, 90), segments=15)
            m.lathe(label, CREAM, [(0.92, 0.55), (0.78, 0.68), (0, 0.68)], pos=(s * 2.58, R, z), rot=(0, 0, -s * 90), segments=14)
            for k in range(5):  # cinco furos em volta do miolo dourado: é por eles que se vê girar
                a = 2 * math.pi * k / 5
                m.dome(label, NAVY, 0.2, 0.04, pos=(s * 3.255, R + 0.54 * math.sin(a), z + 0.54 * math.cos(a)), rot=(0, 0, -s * 90), segments=7, rings=1)
            m.dome(label, GOLD, 0.27, 0.2, pos=(s * 3.24, R, z), rot=(0, 0, -s * 90), segments=8, rings=2)


def doors(m):
    """A porta dupla do cofre, com o volante dourado na folha da direita, e o dinheiro que aparece quando ela voa."""
    m.box("Encosto", NAVY, (4.9, 4.3, 0.1), pos=(0, 3.95, 6.1))
    for x, y, turn in ((-1.32, 2.3, 4), (0.05, 2.28, -5), (1.34, 2.3, 3), (-0.75, 3.12, -6), (0.78, 3.1, 7), (-1.3, 3.92, 9), (0.05, 3.94, -4), (1.3, 3.9, -8), (-0.55, 4.74, 8), (0.8, 4.72, -7)):
        m.slab("Maco", BILL, lp.rounded_outline([(-0.75, -0.39), (0.75, -0.39), (0.75, 0.39), (-0.75, 0.39)], 0.13, 1), 0.26, pos=(x, y, 6.26), rot=(0, 0, turn), plane="XY")
        m.box("Cinta", CREAM, (0.34, 0.8, 0.28), pos=(x, y, 6.265), rot=(0, 0, turn))
    for name, s in (("PortaE", -1), ("PortaD", 1)):
        m.spin(name, (s * 2.36, 3.95, 6.3), (0, 1, 0))
        leaf = lp.rounded_outline([(s * 0.03, 1.85), (s * 2.36, 1.85), (s * 2.36, 5.9), (s * 0.03, 5.9)], [0.06, 0.5, 0.5, 0.06], 3)
        m.slab(name, STEEL, leaf, 0.42, pos=(0, 0, 6.32), plane="XY", bevel=0.1, segments=1)
        for y in (2.6, 5.2):  # as dobradiças
            m.capsule(name, GOLD, 0.4, 0.15, pos=(s * 2.36, y, 6.5), segments=6, rings=1)
    hub = (1.18, 3.7, 6.62)
    m.torus("PortaD", GOLD, 0.72, 0.13, pos=hub, rot=(90, 0, 0), segments=14, tube_segments=4)
    for k in range(3):
        m.box("PortaD", GOLD, (1.4, 0.15, 0.12), pos=hub, rot=(0, 0, 60 * k))
    m.dome("PortaD", RED, 0.25, 0.22, pos=(hub[0], hub[1], hub[2]), rot=(90, 0, 0), segments=10, rings=2)
    m.tube("PortaE", GOLD, [(-0.42, 3.1, 6.55), (-0.42, 3.1, 6.78), (-0.42, 4.3, 6.78), (-0.42, 4.3, 6.55)], 0.085, segments=6, cap_rings=1)


def signs(m):
    """As placas de madeira pintada dos lados (o texto é da tela) e o adesivo da porta."""
    for label, s in (("PlacaE", -1), ("PlacaD", 1)):
        m.separate(label)
        x = s * 3.24
        board = lp.rounded_outline([(-0.55, 4.0), (5.05, 4.0), (5.05, 5.78), (-0.55, 5.78)], 0.32, 3)
        m.slab(label, NAVY, board, 0.12, pos=(x, 0, 0))
        inner = lp.rounded_outline([(-0.4, 4.15), (4.9, 4.15), (4.9, 5.63), (-0.4, 5.63)], 0.22, 3)
        m.slab(label, CREAM, inner, 0.18, pos=(x, 0, 0))
        for z in (-0.18, 4.68):
            m.dome(label, GOLD, 0.13, 0.08, pos=(x + s * 0.08, 5.42, z), rot=(0, 0, -s * 90), segments=7, rings=1)


def driver(m):
    """O motorista: o vira-lata caramelo de quepe, com as patas no volante. A cabeça é solta: balança, se assusta e abaixa."""
    for label in ("CaoCabeca", "Bandeira"):
        m.separate(label)
    x, z = -1.05, -2.95
    m.sphere("Cao", FUR, 0.72, pos=(x, 3.95, z + 0.1), scale=(1, 1.1, 0.8), segments=9, rings=5)
    m.torus("Volante", INK, 0.62, 0.09, pos=(x, 4.3, -3.95), rot=(58, 0, 0), segments=12, tube_segments=3)
    for s in (-1, 1):
        m.tube("Cao", FUR, [(x + s * 0.5, 4.2, z - 0.1), (x + s * 0.72, 4.12, z - 0.6), (x + s * 0.52, 4.52, -3.95)], [0.2, 0.2, 0.24], segments=6, cap_rings=2)
    hc, hh = (x, 5.2, z - 0.3), (0.84, 0.8, 0.76)
    m.sphere("CaoCabeca", FUR, 1.0, pos=hc, scale=hh, segments=14, rings=8)
    mc, mh = (x, 4.98, z - 1.0), (0.5, 0.35, 0.42)
    m.sphere("CaoCabeca", WHITE, 1.0, pos=mc, scale=mh, segments=10, rings=6)
    stick(m, "CaoCabeca", INK, 0.19, mc, mh, (0, 0.62, -0.75), height=0.13, scale=(1.3, 1, 0.9), segments=8)
    m.sphere("CaoCabeca", TONGUE, 0.17, pos=(x + 0.08, 4.64, z - 1.24), rot=(38, 0, 0), scale=(1.0, 0.45, 1.5), segments=7, rings=4)
    for s in (-1, 1):
        eye(m, "CaoCabeca", WHITE, INK, hc, hh, (s * 0.42, 0.28, -1), 0.24, (s * 0.05, 0.0, -1), height=0.1, oval=1.2, pupil_r=0.62, segments=10, rings=1)
        m.sphere("CaoCabeca", EAR, 0.54, pos=(x + s * 0.9, 5.1, z - 0.16), rot=(6, 0, s * 14), scale=(0.24, 1.0, 0.6), segments=7, rings=6)
    # o quepe
    m.lathe("CaoCabeca", NAVY, [(0.66, 0.0), (0.68, 0.14), (0.9, 0.4), (0.62, 0.54), (0, 0.58)], pos=(x, 5.68, z - 0.24), rot=(8, 0, -6), segments=12)
    m.sphere("CaoCabeca", INK, 0.62, pos=(x + 0.02, 5.72, z - 0.76), rot=(-14, 0, -6), scale=(0.95, 0.1, 0.62), segments=10, rings=4)
    m.sphere("CaoCabeca", GOLD, 0.17, pos=(x + 0.02, 5.97, z - 1.0), scale=(1, 1.1, 0.5), segments=7, rings=4)
    # a bandeira branca, para quando estoura
    m.tube("Bandeira", EAR, [(-2.3, 4.0, -3.9), (-2.75, 6.1, -4.3)], 0.07, segments=5, cap_rings=1)
    cloth = [(-0.02, 0), (0.45, 0.08), (0.9, -0.05), (1.3, 0.05), (1.28, 0.85), (0.88, 0.75), (0.43, 0.88), (-0.02, 0.8)]
    m.prism("Bandeira", WHITE, cloth, 0.06, pos=(-2.72, 5.3, -4.22), rot=(0, 168, 12), plane="XY")


def saint(m):
    """O santinho do painel, de santo nenhum em especial, que balança com o motor."""
    m.separate("Santo")
    x, y, z = 1.25, 3.95, -4.15
    m.cylinder("Santo", GOLD, 0.16, 0.5, pos=(x, y + 0.08, z), segments=10)
    m.lathe("Santo", BLUE, [(0.42, 0.0), (0.34, 0.36), (0.22, 0.82), (0.12, 0.92)], pos=(x, y + 0.16, z), segments=9)
    m.sphere("Santo", SKIN, 0.28, pos=(x, y + 1.27, z), segments=8, rings=6)
    m.torus("Santo", GOLD, 0.38, 0.06, pos=(x, y + 1.36, z + 0.16), rot=(90, 0, 0), segments=12, tube_segments=4)


def roof(m):
    """A corneta de fom-fom, com a pera de borracha, e a luz âmbar no alto."""
    m.separate("Buzina")
    m.separate("Luz")
    horn = lp.place((-1.75, 7.52, -4.15), (90, 0, 0))
    m.add("Buzina", GOLD, lp.shape_lathe, horn, profile=[(0.1, 0.95), (0.18, 0.1), (0.36, -0.4), (0.66, -0.66), (0.4, -0.52), (0, -0.2)], segments=12)
    m.sphere("Buzina", RED, 0.34, pos=(-1.75, 7.52, -2.95), scale=(0.9, 0.9, 1.2), segments=9, rings=6)
    for z in (-4.0, -3.35):
        m.cylinder("Chassi", INK, 0.35, 0.08, pos=(-1.75, 7.28, z), segments=6)
    m.lathe("Chassi", INK, [(0.62, 0), (0.62, 0.16), (0.5, 0.24)], pos=(0.55, 7.14, -2.5), segments=12)
    m.dome("Luz", AMBER, 0.48, 0.62, pos=(0.55, 7.34, -2.5), segments=12, rings=3, material="Neon")


def build(stages=(0, 1, 2, 3)):
    m = lp.Model("CarroForte", limit=LIMIT, view=(-1.15, 0.5, -1.35), sharp=lp.ORGANIC_ANGLE)
    for stage in stages:
        tin(m, stage)
    body(m)
    face(m)
    wheels(m)
    doors(m)
    signs(m)
    driver(m)
    saint(m)
    roof(m)
    m.pivot()
    return m


if __name__ == "__main__":
    lp.run(build)
