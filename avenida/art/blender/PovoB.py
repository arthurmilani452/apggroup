"""A outra metade do povo da rua (Config.PedestrianLook.People), refeita: seis pessoas que passeiam na calçada e o que é só de cada uma.

  PovVo           Vó Cida: a coroa de bobes com o cabelo enrolado neles, o olho enorme atrás do óculos fundo de garrafa, o xale de crochê, o avental, a cesta da feira e a colher de pau
  PovEntregador   Jeferson: o capacete aberto com a viseira levantada, a caixa maior que ele com a tampa mal fechada e o pastel do cliente, já mordido, na mão

O corpo é o de todo mundo (PedCorpo, pintado com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada uma; o rótulo diz o
membro. É a mesma turma do PovoA.py, com os ajudantes dele: aqui se desenha no tamanho FINAL (Medida) e no fim a conta volta para o boneco padrão, que é o
que o jogo recebe e estica. O que vai na cabeça usa o crânio padrão, que cresce por igual. O rosto: HeadOlho e HeadPupila (o piscar aperta os dois), HeadPisca
e HeadPiscaRisco (o olho fechado, escondido) e HeadBoca, a que abre no susto e em quem fala sozinho na mania (só cresce para cima e para baixo).
O que vai na mão começa por Hand: some quando a pessoa aparece de braço para cima atrás de um balcão (Crowd).

Rodar: python3 avenida/art/blender/build_all.py PovoB      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=ruab)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Ladroes  # noqa: E402
import lowpoly as lp  # noqa: E402
from AtendentesBalcao import curls  # noqa: E402
from Ladroes import MOUTH, TEETH, eye, stripe, wink  # noqa: E402
from mathutils import Vector  # noqa: E402
from Pedestres import BELLY, FORE, HEAD_Y, SLEEVE, TORSO, Loft, add_open, around, band, face, loft, oval, patch, shell, skull, smile  # noqa: E402
from PovoA import RUA_TRIS, flower, hoop, leaves, painted, puff, strand, tub  # noqa: E402
from SegurancasLoja import Gente  # noqa: E402

# altura, largura e cabeça de cada um: as do Config.PedestrianLook (o test_povo_b.py confere)
SIZES = {"Vo": (0.84, 0.94, 0.98), "Entregador": (1.0, 1.0, 1.0), "Estudante": (0.86, 0.9, 1.04), "Craque": (0.97, 0.95, 1.02), "Roqueiro": (1.04, 0.92, 0.97), "Turista": (1.03, 1.08, 0.98)}


class Medida(Ladroes.Medida):
    """O tamanho de cada um desta turma."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


# ---------------------------------------------------------------------------
# Vó Cida
# ---------------------------------------------------------------------------

def roller(m, pink, hair, at, axis, half, r, n=6):
    """Um bobe deitado na cabeça: o tubo rosa, oco nas pontas, com o cabelo enrolado no meio. A parte de baixo, enfiada no cabelo, não é feita."""
    at, a = Vector(at), Vector(axis).normalized()
    up = at - Vector((0, HEAD_Y, 0))
    up = (up - a * up.dot(a)).normalized()
    side = a.cross(up)
    rows = [[at + a * x + (up * math.cos(t) + side * math.sin(t)) * k for t in (2 * math.pi * i / n for i in range(n))] for x, k in ((-half, r * 0.86), (-half * 0.5, r), (half * 0.5, r), (half, r * 0.86))]
    for j, (label, color) in enumerate((pink, hair, pink)):
        leaves(m, label, color, [[rows[j][i], rows[j + 1][i], rows[j + 1][(i + 1) % n], rows[j][(i + 1) % n]][::-1] for i in range(n) if abs((i + 0.5) / n - 0.5) > 0.2])
    for row, x, way in ((rows[0], -half * 0.45, -1), (rows[-1], half * 0.45, 1)):
        leaves(m, *pink, [[row[i], row[(i + 1) % n], at + a * x][::way] for i in range(n)])


def vo():
    m, who = Gente("PovVo", RUA_TRIS), Medida("Vo")
    skin, gray, pink, frame, blush = lp.rgb(198, 142, 104), lp.rgb(206, 204, 218), lp.rgb(255, 104, 164), lp.rgb(206, 44, 66), lp.rgb(224, 128, 104)
    dress, bloom, apron, shawl, trim = lp.rgb(112, 84, 190), lp.rgb(255, 222, 116), lp.rgb(255, 250, 238), lp.rgb(255, 190, 72), lp.rgb(255, 112, 96)
    straw, weave, leaf, gold = lp.rgb(232, 176, 104), lp.rgb(164, 100, 52), lp.rgb(92, 184, 74), lp.rgb(250, 178, 62)
    y, t = HEAD_Y, who.tall
    # o cabelo grisalho e a coroa de bobes: a fila do meio, da testa à nuca, e dois de cada lado, com o furo virado para a frente
    shell(m, "HeadCabelo", gray, (46, 60, 88, 114, 120), 0.07, segments=10, rows=2, top=0.03)
    P, H = ("HeadBobes", pink), ("HeadCabelo", gray)
    for turn, down, half in ((0, 40, 0.4), (0, 2, 0.44), (180, 38, 0.4)):
        roller(m, P, H, skull(turn, down, 0.19), (1, 0, 0), half, 0.22)
    for s in (-1, 1):
        for down, half in ((40, 0.36), (68, 0.34)):
            roller(m, P, H, skull(s * 88, down, 0.2), (0, 0, 1), half, 0.21)
    # o olho enorme atrás do óculos redondo, com a cordinha de conta que cai do lado do rosto e dá a volta na nuca
    for s in (-1, 1):
        w, h = 0.22, 0.25
        on = eye(m, s * 0.265, 0.06, w, h, 0.17, (s * 0.225, 0.05, 0.1, 0.12), n=9)
        if s > 0:
            wink(m, skin, s * 0.265, 0.06, w, h, on)
        rim = [face(s * 0.28 + 0.265 * math.cos(a), 0.055 + 0.29 * math.sin(a), 0.12) for a in (2 * math.pi * (i + 0.5) / 9 for i in range(9))]
        hoop(m, "HeadOculos", frame, [(p, (p - Vector((0, y, 0.3))).normalized()) for p in rim], 0.042, material="")
        m.sweep("HeadOculos", frame, [face(s * 0.52, 0.1, 0.12), Vector((s * 0.76, y + 0.1, -0.1))], 0.03, segments=3)
        beads = [(0.76, 0.1, -0.2), (0.81, -0.14, -0.27), (0.81, -0.38, -0.28), (0.72, -0.64, -0.17), (0.42, -0.8, 0.28)]
        m.sweep("HeadOculos", frame, [Vector((s * a, y + b, c)) for a, b, c in beads], [0.016, 0.06, 0.016, 0.06, 0.03], segments=3)
        strand(m, "HeadCabelo", gray, [face(s * a, b, 0.05) for a, b in ((0.1, 0.42), (0.26, 0.5), (0.43, 0.45), (0.54, 0.34))], [0.035, 0.05, 0.04], 0.8, (0, y, 0), 3)
        patch(m, "HeadNariz", blush, oval(s * 0.46, -0.3, 0.13, 0.1, 7), 0.03, rings=1, edge=-0.01)
    nose = face(0, -0.16)
    m.sphere("HeadNariz", blush, 0.165, (0, nose.y, nose.z - 0.06), scale=(1.15, 0.85, 0.9), segments=7, rings=3)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.45, 0.22, 0.06, 0.14, 6), 0.05, rings=1, edge=-0.01)
    patch(m, "HeadDente", TEETH, [(-0.17, -0.405), (0, -0.45), (0.17, -0.405), (0.14, -0.48), (0, -0.515), (-0.14, -0.48)], 0.075, rings=1, edge=0.04)
    # o vestido redondo de flor, com o avental de babado, o bolso e o laço nas costas
    skirt = Loft([(h * t, w * who.wide, d * who.wide, 0, 0, 2.2) for h, w, d in ((0.7, 0, 0), (0.72, 0.88, 0.78), (0.82, 0.93, 0.83), (1.6, 0.82, 0.72), (2.32, 0.7, 0.6), (2.34, 0, 0))])
    loft(m, "HipVestido", dress, skirt, 9)
    for turn, h in ((66, 1.14), (116, 1.6), (-68, 1.62), (-112, 1.08), (170, 1.14)):
        flower(m, "HipFlores", bloom, lambda a, b, g=0.0, turn=turn, h=h: skirt.point(turn + math.degrees(a / 0.8), h * t + b, g), 0.18, (0, h * t, 0), turn=turn, petal=((0, 0.6), (19, 1.0), (53, 1.0)))

    hem = ((0.9, 50, 0.0, 0.06), (0.92, 50, 0.1, 0.06), (1.12, 47, 0.035, 0))
    for label, color, lines in (("HipFlores", bloom, hem), ("HipAvental", apron, (hem[-1], (1.7, 42, 0.035, 0), (2.28, 38, 0.03, 0)))):
        def bib(bm, lines=lines, cols=6):
            rows = [[bm.verts.new(skirt.point((-1 + 2 * i / cols) * a, h * t - (drop if i % 2 else 0), g)) for i in range(cols + 1)] for h, a, g, drop in lines]
            for a, b in zip(rows, rows[1:]):
                for i in range(cols):
                    bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        add_open(m, label, color, bib, middle=(0, 1.5 * t, 0))
    band(m, "HipAvental", apron, skirt, (2.2 * t, 2.31 * t), 0.045, 8, (36, 324), middle=(0, 2.26 * t, 0))
    patch(m, "HipVestido", dress, [(-16, 1.76), (16, 1.76), (15, 1.48), (0, 1.36), (-15, 1.48)], 0.07, where=lambda a, b, g=0.0: skirt.point(a, b * t, g), rings=1, edge=0.045, middle=(0, 1.5 * t, 0))
    back = skirt.point(180, 2.24 * t, 0.05)
    for s in (-1, 1):
        strand(m, "HipAvental", apron, [back, back + Vector((s * 0.24, 0.12, 0.08)), back + Vector((s * 0.44, -0.02, 0.0))], [0.06, 0.15], 0.35, (0, back.y, 0), 3)
        strand(m, "HipAvental", apron, [back, back + Vector((s * 0.13, -0.32, 0.12)), back + Vector((s * 0.24, -0.62, 0.14))], [0.05, 0.1], 0.3, (0, back.y - 0.3, 0), 3)
    # o xale de crochê: os quadradinhos, a barra de leque de outra cor, a ponta nas costas, o broche no peito e a dobra em cima de cada braço
    belly = who.loft(BELLY)
    cols, gap = 12, (15, 3, 7, 22)

    def spot(i, k, h, g):
        return belly.point(gap[k] + (360 - 2 * gap[k]) * i / cols, h * t, g)

    def low(i, base, deep):
        return base - deep * max(0.0, 1 - 1.6 * abs(2 * i / cols - 1))  # a ponta: mais comprido no meio das costas
    rows = [[spot(i, 0, 3.51, 0.09) for i in range(cols + 1)], [spot(i, 1, 3.3, 0.14) for i in range(cols + 1)], [spot(i, 2, low(i, 2.9, 0.34), 0.13) for i in range(cols + 1)],
            [spot(i, 3, low(i, 2.62 if i % 2 else 2.78, 0.46), 0.2 if i % 2 else 0.15) for i in range(cols + 1)]]
    for j in range(3):
        def strip(bm, j=j):
            a, b = ([bm.verts.new(p) for p in rows[k]] for k in (j, j + 1))
            for i in range(cols):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        add_open(m, *(("TorsoXale", shawl) if j < 2 else ("TorsoBarra", trim)), strip, middle=(0, 2.9 * t, 0))
    for i in range(cols):
        a, b, c, d = rows[1][i], rows[1][i + 1], rows[2][i + 1], rows[2][i]
        out = (b - a).cross(d - a).normalized()
        out = out if out.dot(a - Vector((0, a.y, 0))) > 0 else -out
        mid = (a + b + c + d) / 4 + out * 0.03
        square = [mid + ((p + q) / 2 - (a + b + c + d) / 4) * 0.62 for p, q in ((a, b), (b, c), (c, d), (d, a))]
        leaves(m, "TorsoBarra", trim, [square if (square[1] - square[0]).cross(square[2] - square[0]).dot(out) > 0 else square[::-1]])
    puff(m, "TorsoBarra", trim, belly.point(0, 3.2 * t, 0.1), 0.15, (0, 0.1, -1), n=6)
    for s in (-1, 1):
        arm = who.loft(SLEEVE, s)

        def flap(bm, arm=arm):
            rows = [[bm.verts.new(arm.point(360 * i / 8, (h - drop * (i % 2)) * t, g)) for i in range(8)] for h, g, drop in ((3.42, 0.05, 0), (3.27, 0.1, 0), (2.88, 0.13, 0.1))]
            bm.faces.new(rows[0])
            for a, b in zip(rows, rows[1:]):
                for i in range(8):
                    bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]))
        add_open(m, "Arm%sXale" % ("L" if s < 0 else "R"), shawl, flap, middle=tuple(arm.point(0, 3.1 * t, -0.2)))
    # a colher de pau na mão esquerda: o cabo sai do lado do polegar, e a concha é funda do lado dos dedos
    grip = who.at(-0.99, 1.68, 0)
    m.tube("HandLColher", straw, [grip + Vector((0, 0, 0.24)), grip + Vector((0, 0, -0.62))], [0.05, 0.042], segments=4, cap_rings=1)
    scoop = [grip + Vector((0.16 * math.sin(a), 0, -0.79 + 0.21 * math.cos(a))) for a in (2 * math.pi * i / 8 for i in range(8))]
    for deep, way in ((0.03, -1), (0.1, 1)):
        leaves(m, "HandLColher", straw, [[scoop[i], scoop[(i + 1) % 8], grip + Vector((0, deep, -0.8))][::way] for i in range(8)])
    # a cesta de vime na mão direita, com o abacaxi, o pão e a verdura para fora
    hold = who.at(0.99, 1.68, 0)
    c = hold + Vector((0.13, 0, 0))
    ring = tub(c.x, c.z, 0.38, 0.58, 9, 2.6)
    rows = [ring(hold.y + h, k) for h, k in ((-1.0, 0.76), (-0.84, 0.87), (-0.68, 0.96), (-0.52, 1.03), (-0.5, 1.12), (-0.43, 1.04))]
    painted(m, rows, (c + Vector((0, -1.01, 0)), c + Vector((0, -0.5, 0))), lambda j, k: ("HandRCesta", straw) if j in (3, 4) or (j + k) % 2 and j < 3 else ("HandRTrama", weave), tuple(c + Vector((0, -0.8, 0))))
    m.sweep("HandRCesta", straw, [hold + Vector((a, b, 0)) for a, b in ((-0.27, -0.48), (-0.24, -0.16), (-0.12, 0.0), (0.12, 0.0), (0.42, -0.16), (0.51, -0.48))], 0.05, segments=4)
    curls(m, "HandRPao", gold, tuple(c + Vector((-0.02, -0.32, -0.29))), 0.25, segments=6, rings=3, bump=0.07)
    top = c + Vector((-0.02, -0.1, -0.29))
    for k in range(4):
        a = math.pi * k / 2 + 0.5
        out = Vector((math.cos(a), 0, math.sin(a)))
        strand(m, "HandRVerde", leaf, [top - Vector((0, 0.04, 0)), top + out * 0.1 + Vector((0, 0.16, 0)), top + out * 0.27 + Vector((0, 0.3, 0))], [0.06, 0.07], 0.5, tuple(top), 3)
    strand(m, "HandRVerde", leaf, [top, top + Vector((0.02, 0.24, 0)), top + Vector((-0.03, 0.46, 0))], [0.07, 0.07], 0.6, tuple(top - Vector((0, 0, 1))), 3)
    m.tube("HandRPao", gold, [c + Vector((0.12, -0.52, 0.06)), c + Vector((0.24, -0.16, 0.12)), c + Vector((0.3, 0.12, 0.16))], [0.1, 0.11, 0.09], segments=4, cap_rings=1)
    puff(m, "HandRVerde", leaf, c + Vector((-0.08, -0.46, 0.27)), 0.27, (-0.1, 1, 0.3), n=6)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Jeferson, o entregador
# ---------------------------------------------------------------------------

def pastel(m, label, color, at, along, up, k, deep, sides=2, bite=None, crust=True):
    """Um pastel de feira de meia-lua: a beirada amassada de garfo e o recheio estufado. along = a borda reta, up = para onde vai a curva, k = o meio comprimento,
    deep = a barriga; sides=1 é só o desenho dele, em relevo numa parede (visto do lado de along x up); bite = o rótulo e a cor do recheio que aparece na mordida;
    crust=False: o que mal aparece, sem a beirada."""
    at, a, b = Vector(at), Vector(along).normalized(), Vector(up).normalized()
    n, count = a.cross(b), 11 if crust else 7
    edge = [(1.0, -0.06)] + [(math.cos(t) * r, 0.8 * math.sin(t) * r + 0.02) for t, r in ((math.pi * (j + 0.6) / (count + 0.2), 1.0 if j % 2 else 0.93 if bite else 0.86) for j in range(count))] + [(-1.0, -0.06), (0.0, -0.13)]
    if bite:  # a dentada: um arco para dentro da curva, com o recheio aparecendo
        scoop = [(0.58 + 0.27 * math.cos(t), 0.6 + 0.27 * math.sin(t)) for t in (math.radians(d) for d in (285, 238, 192, 148))]
        edge = [*[p for p in edge if p[0] > 0.8 and p[1] >= 0], *scoop, *[p for p in edge if p[0] < 0.35 and p[1] > 0], *edge[-2:]]
        edge = [(1.0, -0.06), *edge]
        puff(m, *bite, at + (a * 0.44 + b * 0.46) * k, 0.24 * k, a * 0.6 + b * 0.5, (0.62, 1.15, 0.8), n=6)
    c, mid = len(edge), (sum(x for x, _ in edge) / len(edge), sum(q for _, q in edge) / len(edge))
    for way in (1, -1)[:sides]:
        rim = [at + (a * x + b * q) * k for x, q in edge]
        fat = [at + (a * (mid[0] + (x - mid[0]) * 0.76) + b * (mid[1] + (q - mid[1]) * 0.72)) * k + n * (deep * 0.75 * way) for x, q in edge] if crust else rim
        top = at + (a * mid[0] + b * mid[1]) * k + n * (deep * way)
        leaves(m, label, color, ([[rim[i], rim[(i + 1) % c], fat[(i + 1) % c], fat[i]][::way] for i in range(c)] if crust else []) + [[fat[i], fat[(i + 1) % c], top][::way] for i in range(c)])


def entregador():
    m, who = Gente("PovEntregador", RUA_TRIS), Medida("Entregador")
    skin, warm, hair, orange, glass = lp.rgb(144, 92, 60), lp.rgb(160, 100, 68), lp.rgb(40, 34, 40), lp.rgb(255, 122, 28), lp.rgb(96, 168, 214)
    lid_, shine, gold, cream, glow = lp.rgb(38, 44, 66), lp.rgb(226, 246, 92), lp.rgb(246, 180, 74), lp.rgb(255, 244, 214), lp.rgb(120, 226, 255)
    y = HEAD_Y
    # o capacete aberto, com a beirada de borracha, a listra, a viseira levantada e a tira solta no queixo
    line = (42, 56, 108, 122, 126)
    shell(m, "HeadCapacete", orange, line, 0.17, segments=14, rows=3, top=0.03, tuck=-0.02, soft=False)
    turns = [360 * i / 14 for i in range(-4, 5)]  # nas mesmas quinas do capacete
    rim = [[skull(t, around(line, t) + d, g) for t in turns] for d, g in ((-4, 0.205), (4.5, 0.165), (6, -0.02))]
    leaves(m, "HeadPreto", hair, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rim, rim[1:]) for i in range(8)])
    stripes = [[skull(t, d, g) + Vector((x, 0, 0)) for x in (-0.13, 0.13)] for t, d, g in ((0, 43, 0.2), (0, 28, 0.215), (0, 13, 0.225), (180, 12, 0.225), (180, 42, 0.215), (180, 84, 0.2), (180, 125, 0.195))]
    leaves(m, "HeadBranco", TEETH, [[q[0], q[1], p[1], p[0]] for p, q in zip(stripes, stripes[1:])])
    cols, up = 6, math.radians(58)
    plate = {}
    for i in range(cols + 1):  # a viseira fechada, mais estreita perto da orelha, girada para cima em volta dela
        a = math.radians(-84 + 168 * i / cols)
        for j, h in enumerate((-0.15 * math.cos(a) ** 0.6, 0.36 * math.cos(a) ** 0.6)):
            for k, r in enumerate((1.12, 1.08)):
                plate[i, j, k] = Vector(((r - 0.14) * math.sin(a), y + 0.06 + h * math.cos(up) + r * math.cos(a) * math.sin(up), h * math.sin(up) - r * math.cos(a) * math.cos(up)))
    leaves(m, "HeadViseira", glass, [f for i in range(cols) for f in ([plate[i, 0, 0], plate[i, 1, 0], plate[i + 1, 1, 0], plate[i + 1, 0, 0]], [plate[i + 1, 0, 1], plate[i + 1, 1, 1], plate[i, 1, 1], plate[i, 0, 1]],
                                                                   *([plate[i, j, 1 - j], plate[i, j, j], plate[i + 1, j, j], plate[i + 1, j, 1 - j]] for j in (0, 1)))])
    for s in (-1, 1):
        puff(m, "HeadPreto", hair, (s * 0.9, y + 0.1, -0.06), 0.13, (s, 0, 0), (1, 1, 0.6), n=6)
        m.sweep("HeadPreto", hair, [skull(s * 84, 110, 0.08), skull(s * 66, 128, 0.05), skull(s * 34, 146, 0.05)] + ([Vector((0.05, y - 0.8, -0.42)), Vector((-0.02, y - 0.96, -0.5))] if s < 0 else [Vector((-0.02, y - 0.8, -0.42))]), 0.035, segments=3)
    # a cara de quem não fez nada: a sobrancelha aflita, o olho para o lado, a bochecha cheia e o farelo em volta da boca
    for s in (-1, 1):
        w, h = 0.195, 0.22
        on = eye(m, s * 0.225, 0.11, w, h, 0.17, (s * 0.215 + 0.055, 0.11, 0.08, 0.1), n=10)
        if s > 0:
            wink(m, skin, s * 0.225, 0.11, w, h, on)
        strand(m, "HeadPreto", hair, [face(s * a, b, 0.05) for a, b in ((0.07, 0.5), (0.22, 0.49), (0.37, 0.42), (0.48, 0.33))], [0.05, 0.065, 0.05], 0.7, (0, y, 0), 4)
    nose = face(0, -0.09)
    m.sphere("HeadNariz", warm, 0.18, (0, nose.y, nose.z - 0.07), scale=(1.15, 0.85, 0.9), segments=7, rings=4)
    puff(m, "HeadNariz", warm, face(0.4, -0.34, -0.1), 0.33, (0.62, -0.14, -0.8), (1.0, 0.86, 0.74), n=8)
    patch(m, "HeadBoca", MOUTH, smile(-0.05, -0.43, 0.19, 0.035, 0.11, 6), 0.05, rings=1, edge=-0.01)
    patch(m, "HeadBranco", TEETH, [(-0.19, -0.405), (-0.05, -0.43), (0.09, -0.405), (0.07, -0.45), (-0.05, -0.475), (-0.17, -0.45)], 0.075, rings=1, edge=0.04)
    patch(m, "HeadPreto", hair, oval(-0.05, -0.68, 0.12, 0.08, 7), 0.05, rings=1)
    for a, b, r in ((-0.3, -0.4, 0.05), (-0.21, -0.57, 0.06), (0.09, -0.6, 0.055), (0.16, -0.31, 0.045)):
        puff(m, "HeadFarelo", gold, face(a, b, 0.01), r, face(a, b, 1) - face(a, b, 0), (1, 1, 0.9), n=4, turn=a * 9)
    # a jaqueta: a gola em pé, o zíper, a faixa que brilha no farol e as tiras da caixa
    band(m, "TorsoTampa", lid_, TORSO, (3.34, 3.54), 0.07, 10)
    zipper = [TORSO.face(x, h, 0.03) for h in (2.2, 2.75, 3.36) for x in (-0.035, 0.035)]
    leaves(m, "TorsoDisco", cream, [[zipper[i], zipper[i + 2], zipper[i + 3], zipper[i + 1]] for i in (0, 2)])
    band(m, "TorsoFaixa", shine, TORSO, (2.44, 2.64), 0.035, 12)
    band(m, "TorsoTampa", lid_, TORSO, (2.02, 2.24), 0.05, 12)
    for s in (-1, 1):
        strand(m, "TorsoTampa", lid_, [TORSO.point(s * 58, 2.3, 0.02), TORSO.point(s * 40, 2.7, 0.05), TORSO.point(s * 36, 3.1, 0.06), Vector((s * 0.5, 3.46, -0.06)), Vector((s * 0.52, 3.4, 0.5))], [0.09, 0.1, 0.1, 0.1], 0.4, (0, 2.9, 0.1), 4)
    # a caixa maior que ele, com o pastel desenhado atrás e dos lados, a faixa e o fecho aberto
    z, top = 1.16, 3.66
    ring = tub(0, z, 1.04, 0.7, 12, 5.0)
    rows = [ring(h, k) for h, k in ((1.98, 0.86), (2.08, 1.0), (top, 1.0), (top + 0.06, 0.94))]
    painted(m, rows, (Vector((0, 1.98, z)), Vector((0, top - 0.06, z))), lambda j, k: ("TorsoTampa", lid_) if j >= 3 else ("TorsoCaixa", orange), (0, 2.9, z))
    belt = tub(0, z, 1.068, 0.728, 12, 5.0)
    leaves(m, "TorsoFaixa", shine, [[a[i], b[i], b[(i + 1) % 12], a[(i + 1) % 12]] for a, b in ((belt(2.2), belt(2.36)),) for i in range(12)])
    for at, along, k in (((0, 2.98, z + 0.7), (1, 0, 0), 0.6), ((1.04, 2.88, z), (0, 0, -1), 0.44), ((-1.04, 2.98, z), (0, 0, 1), 0.44)):
        at, along = Vector(at), Vector(along)
        out = along.cross(Vector((0, 1, 0)))
        disc = [at + (along * math.cos(t) + Vector((0, math.sin(t), 0))) * k for t in (2 * math.pi * i / 10 for i in range(10))]
        leaves(m, "TorsoDisco", cream, [[disc[i], disc[(i + 1) % 10], at + out * 0.06] for i in range(10)])
        pastel(m, "TorsoPastel", gold, at + out * 0.04 - Vector((0, 0.26 * k, 0)), along, (0, 1, 0), k * 0.82, 0.09, sides=1)
    # a tampa mal fechada, com os pastéis do cliente aparecendo, e a alça
    hinge, tilt = Vector((-1.04, top + 0.03, z)), math.radians(17)

    def swing(v):
        d = Vector(v) - hinge
        return hinge + Vector((d.x * math.cos(tilt) - d.y * math.sin(tilt), d.x * math.sin(tilt) + d.y * math.cos(tilt), d.z))
    cap = tub(0, z, 1.1, 0.76, 12, 5.0)
    rows = [[swing(p) for p in cap(top + h, k)] for h, k in ((0.02, 0.94), (0.02, 1.0), (0.28, 1.0), (0.38, 0.88))]
    painted(m, rows, (swing((0, top + 0.06, z)), swing((0, top + 0.4, z))), lambda j, k: ("TorsoTampa", lid_), tuple(swing((0, top + 0.2, z))))
    m.sweep("TorsoTampa", lid_, [swing((a, top + b, z)) for a, b in ((-0.42, 0.34), (-0.34, 0.62), (0.34, 0.62), (0.42, 0.34))], 0.07, segments=4)
    for a, b, turn, lean in ((0.72, -0.3, 0.5, 0.3), (0.7, 0.32, -0.35, 0.45), (0.22, 0.5, 0.1, 0.2)):
        pastel(m, "TorsoPastel", gold, (a, top + 0.02, z + b), (1, 0.1, turn), (lean, 1, 0.12), 0.4, 0.12, crust=False)
    m.box("TorsoTampa", lid_, (0.08, 0.34, 0.26), (1.07, top - 0.16, z), bevel=0)
    # o pastel mordido na mão direita, no papel, e o celular no braço esquerdo
    grip = Vector((0.99, 1.7, 0))
    base = grip + Vector((0, -0.18, 0))
    pastel(m, "HandRPastel", gold, base, (0, 0, -1), (0, -1, 0), 0.58, 0.15, bite=("HandRPapel", cream))
    for way in (1, -1):  # o papel: um bolso dos dois lados
        fold = [base + Vector((way * q, -b * 0.58, c * 0.58)) for q, b, c in ((0.1, -0.2, 0.2), (0.1, -0.2, -0.2), (0.17, 0.3, -0.42), (0.21, 0.2, 0), (0.17, 0.34, 0.42))]
        leaves(m, "HandRPapel", cream, [fold[::-way]])
    fore = who.loft(FORE, -1)
    stripe(m, "ForeLCelular", lid_, fore, 2.2, 0.12, 8, 0.03)
    c = fore.point(-76, 2.2, 0.05)
    m.box("ForeLCelular", lid_, (0.1, 0.52, 0.32), tuple(c), (0, 14, -4), bevel=0.03)
    m.box("ForeLTela", glow, (0.03, 0.42, 0.24), tuple(c + Vector((-0.05, 0, -0.012))), (0, 14, -4), bevel=0, material="Neon")
    # a joelheira
    for s in (-1, 1):
        puff(m, "Shin%sJoelheira" % ("L" if s < 0 else "R"), orange, (s * 0.38, 1.1, -0.15), 0.27, (0, 0.06, -1), (0.9, 1.0, 0.75), n=7)
    return who.settle(m)


# ---------------------------------------------------------------------------

MAKERS = {"PovVo": vo, "PovEntregador": entregador}


def build(only=None):
    return [make() for name, make in MAKERS.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
