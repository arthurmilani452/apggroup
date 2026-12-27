"""A outra metade do povo da rua (Config.PedestrianLook.People), refeita: seis pessoas que passeiam na calçada e o que é só de cada uma.

  PovVo           Vó Cida: a coroa de bobes com o cabelo enrolado neles, o olho enorme atrás do óculos fundo de garrafa, o xale de crochê, o avental, a cesta da feira e a colher de pau
  PovEntregador   Jeferson: o capacete aberto com a viseira levantada, a caixa maior que ele com a tampa mal fechada e o pastel do cliente, já mordido, na mão
  PovEstudante    Bia: os dois pompons crespos, o fone enorme, a bola de chiclete, a mochila maior que ela e a meia que caiu
  PovCraque       Juninho: o miojo descolorido, a camisa 10 do pai, a janelinha, o joelho ralado e a bola de gomos (RootBola e RootGomos)
  PovRoqueiro     Zeca: o topete de onze pontas, o olho pintado que escorreu, a jaqueta de rebite, a calça rasgada, a guitarra na mão e o ursinho cor-de-rosa na corrente
  PovTurista      Walter: o chapelão com a etiqueta do preço, a marca dos óculos no rosto torrado de sol, a camisa de flor aberta, a câmera, a boia de pato e o mapa de cabeça para baixo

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
from Ladroes import MOUTH, TEETH, eye, lid, stripe, wink  # noqa: E402
from mathutils import Vector  # noqa: E402
from Pedestres import BELLY, FORE, HEAD_Y, HIPS, LEG, SHIN, SLEEVE, TORSO, Loft, add_open, around, band, box, face, loft, oval, patch, shell, skull, smile  # noqa: E402
from PovoA import RUA_TRIS, flower, hoop, leaves, painted, paper, puff, strand, tub  # noqa: E402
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
# Bia, a estudante
# ---------------------------------------------------------------------------

def around_limb(m, label, color, body, rows, cols=8):
    """Um pano em volta do membro (meia, munhequeira, barra): rows = [(altura, quanto fica para fora)], de uma ponta à outra. Só a face de fora."""
    def shape(bm):
        rings = [[bm.verts.new(body.point(360 * i / cols, h, g)) for i in range(cols)] for h, g in rows]
        for a, b in zip(rings, rings[1:]):
            for i in range(cols):
                bm.faces.new((a[i], a[(i + 1) % cols], b[(i + 1) % cols], b[i]))
    h = (rows[0][0] + rows[-1][0]) / 2
    mid = body.at(h)
    add_open(m, label, color, shape, middle=(mid[3], h, mid[4]))


def star(m, label, color, at, right, up, r, deep):
    """Uma estrela gordinha de cinco pontas, dos dois lados."""
    at, a, b = Vector(at), Vector(right).normalized(), Vector(up).normalized()
    n = a.cross(b)
    rim = [at + (a * math.sin(t) + b * math.cos(t)) * (r if i % 2 == 0 else r * 0.52) for i, t in enumerate(math.pi * j / 5 for j in range(10))]
    for way in (1, -1):
        leaves(m, label, color, [[rim[(i + 1) % 10], rim[i], at + n * deep * way][::way] for i in range(10)])


def estudante():
    m, who = Gente("PovEstudante", RUA_TRIS), Medida("Estudante")
    skin, shade, blush, hair, gold, pink = lp.rgb(136, 86, 56), lp.rgb(112, 66, 48), lp.rgb(172, 98, 74), lp.rgb(74, 40, 44), lp.rgb(255, 206, 70), lp.rgb(255, 92, 158)
    gum, white, navy, bag, blue, line = lp.rgb(255, 128, 186), lp.rgb(250, 250, 246), lp.rgb(26, 56, 148), lp.rgb(36, 196, 178), lp.rgb(38, 84, 196), lp.rgb(255, 98, 140)
    y, t = HEAD_Y, who.tall
    # o cabelo puxado e os dois pompons crespos do tamanho do mundo, um de cada lado, cada um com o seu elástico
    shell(m, "HeadCabelo", hair, (42, 54, 82, 112, 120), 0.07, segments=12, rows=2)
    for s in (-1, 1):
        root, far = skull(s * 100, 50, 0.04), skull(s * 100, 49, 0.5)
        way = (far - root).normalized()
        side = way.cross(Vector((0, 0, 1))).normalized()
        fore = side.cross(way)

        def cloud(bm, far=far, way=way, side=side, fore=fore):  # crespo: um caroço sim, um não, como pipoca; mais largo do que comprido
            rows = []
            for j in range(7):
                down = math.pi * j / 6
                rows.append([bm.verts.new(far + (way * math.cos(down) * 0.47 + (side * math.cos(a) + fore * math.sin(a)) * math.sin(down) * 0.55) * (1.065 if (k + j) % 2 else 0.95)) for k, a in enumerate([2 * math.pi * (k + 0.5) / 8 for k in range(8)] if 0 < j < 6 else [0.0])])
            for a, b in zip(rows, rows[1:]):
                for k in range(8):
                    i = (k + 1) % 8
                    bm.faces.new((a[0], b[k], b[i]) if len(a) == 1 else (a[k], a[i], b[0]) if len(b) == 1 else (a[k], a[i], b[i], b[k]))
        m.add("HeadCabelo", hair, cloud)
        rings = [[root + way * h + (side * math.cos(a) + fore * math.sin(a)) * r for a in (2 * math.pi * i / 7 for i in range(7))] for h, r in ((-0.03, 0.27), (0.13, 0.31))]
        leaves(m, "HeadElastico", gold, [[a[i], a[(i + 1) % 7], b[(i + 1) % 7], b[i]][::-1] for a, b in zip(rings, rings[1:]) for i in range(7)])
    # o fone enorme, por fora dos pompons e por cima do repartido
    for s in (-1, 1):
        rows = [[Vector((s * x, y - 0.08 + r * math.cos(2 * math.pi * j / 8), 0.02 + r * math.sin(2 * math.pi * j / 8))) for j in range(8)] for x, r in ((0.66, 0.3), (0.9, 0.34), (1.0, 0.28), (1.02, 0.14))]
        painted(m, rows, (None, Vector((s * 1.01, y - 0.08, 0.02))), lambda a, b: ("HeadArco", white) if a == 2 else ("HeadFone", pink), (s * 0.7, y - 0.08, 0.02))
    strand(m, "HeadArco", white, [Vector((-0.86, y + 0.22, -0.02)), skull(-66, 58, 0.16), skull(-42, 27, 0.18), skull(42, 27, 0.18), skull(66, 58, 0.16), Vector((0.86, y + 0.22, -0.02))], [0.12, 0.12, 0.12, 0.12, 0.12], 0.45, None, 4)
    # os olhos de quem só está ouvindo a música, com cílio, a bochecha e a bola de chiclete (a HeadBoca: a tela estica a altura dela e a bola enche)
    for s in (-1, 1):
        w, h = 0.2, 0.235
        on = eye(m, s * 0.235, 0.08, w, h, 0.17, (s * 0.2, 0.06, 0.092, 0.115), n=10)
        if s > 0:
            wink(m, skin, s * 0.235, 0.08, w, h, on)
        lid(m, "HeadPalpebra", shade, s * 0.235, 0.08, w, h, on, 0.42, slant=0.02, n=6)
        root = on(s * 0.235 + s * w * 0.92, 0.08 + h * 0.46, 0.0)
        strand(m, "HeadCabelo", hair, [root, root + Vector((s * 0.08, 0.03, -0.02)), root + Vector((s * 0.15, 0.12, -0.02))], [0.045, 0.035], 0.7, (0, y, 0), 3)
        strand(m, "HeadCabelo", hair, [face(s * a, b, 0.045) for a, b in ((0.1, 0.42), (0.26, 0.49), (0.42, 0.44), (0.52, 0.35))], [0.035, 0.05, 0.04], 0.8, (0, y, 0), 4)
        patch(m, "HeadNariz", blush, oval(s * 0.46, -0.24, 0.13, 0.09, 7), 0.03, rings=1, edge=-0.01)
    nose = face(0, -0.12)
    m.sphere("HeadNariz", blush, 0.125, (0, nose.y, nose.z - 0.04), scale=(1.15, 0.85, 0.9), segments=6, rings=4)
    mouth = face(0, -0.43)
    m.sphere("HeadBoca", gum, 1.0, (0, mouth.y, mouth.z - 0.14), scale=(0.215, 0.15, 0.215), segments=10, rings=6)
    puff(m, "HeadArco", white, (-0.08, mouth.y + 0.055, mouth.z - 0.325), 0.045, (-0.35, 0.3, -1), (1, 1, 0.5), n=5)
    # o uniforme: a gola, a faixa e a saia de prega
    body = who.loft(TORSO)
    for s in (-1, 1):
        patch(m, "TorsoGola", blue, [(s * a, b * t) for a, b in ((0.02, 3.24), (0.1, 3.42), (0.34, 3.5), (0.44, 3.4), (0.3, 3.16), (0.14, 3.02))], 0.07, where=body.face, rings=1, edge=0.045, middle=(0, 3.2 * t, 0.4))
    band(m, "TorsoGola", blue, body, (2.56 * t, 2.72 * t), 0.03, 10)
    pleats = 10
    rows = []
    for h, w, d, fold in ((1.24, 0.86, 0.76, 0.16), (2.04, 0.68, 0.5, 0.05), (2.28, 0.62, 0.45, 0.0)):
        rows.append([Vector(((w + (fold / 2 if i % 2 else -fold / 2)) * who.wide * math.sin(2 * math.pi * i / (2 * pleats)), h * t, -(d + (fold / 2 if i % 2 else -fold / 2)) * who.wide * math.cos(2 * math.pi * i / (2 * pleats)))) for i in range(2 * pleats)])
    painted(m, rows, (None, None), lambda j, k: ("HipPrega", navy) if j == 0 and k % 2 else ("HipSaia", blue), (0, 1.8 * t, 0))
    # a mochila maior que ela: o bolso, a alça, a cartolina enrolada do trabalho, os bottons e o chaveiro de estrela
    pack = Loft([(1.22, 0.5, 0.3, 0, 0.8), (1.34, 0.76, 0.48, 0, 0.87), (2.2, 0.83, 0.55, 0, 0.94), (3.0, 0.74, 0.47, 0, 0.93), (3.32, 0.4, 0.26, 0, 0.91), (3.36, 0, 0, 0, 0.91)], 3)
    loft(m, "TorsoMochila", bag, pack, 10)
    rims = [[pack.face(x * k, 1.78 + (h - 1.78) * k, g, side=1) for x, h in ((-0.6, 1.98), (-0.46, 2.14), (0.46, 2.14), (0.6, 1.98), (0.57, 1.54), (0.44, 1.42), (-0.44, 1.42), (-0.57, 1.54))] for k, g in ((1.0, -0.03), (0.99, 0.15), (0.86, 0.22))]
    leaves(m, "TorsoBolso", gold, [[a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]][::-1] for a, b in zip(rims, rims[1:]) for i in range(8)] + [rims[2][::-1]])
    m.sweep("TorsoCartolina", white, [rims[2][0].lerp(rims[2][7], 0.12) + Vector((0.04, 0, 0.012)), rims[2][3].lerp(rims[2][4], 0.12) + Vector((-0.04, 0, 0.012))], 0.035, segments=3)
    m.sweep("TorsoBolso", gold, [(-0.18, 3.28, 0.84), (-0.15, 3.52, 0.84), (0.15, 3.52, 0.84), (0.18, 3.28, 0.84)], 0.06, segments=4)
    foot, tip = Vector((-0.34, 2.9, 1.1)), Vector((-0.66, 4.3, 1.36))
    way = (tip - foot).normalized()
    side = way.cross(Vector((0, 0, 1))).normalized()
    fore = side.cross(way)

    def tube(h, r):
        return [foot + way * h + (side * math.cos(a) + fore * math.sin(a)) * r for a in (2 * math.pi * i / 7 for i in range(7))]
    long = (tip - foot).length
    for label, color, a, b in (("TorsoCartolina", white, tube(0, 0.14), tube(long, 0.14)), ("TorsoBroche", line, tube(long * 0.6, 0.165), tube(long * 0.68, 0.165))):
        leaves(m, label, color, [[a[i], a[(i + 1) % 7], b[(i + 1) % 7], b[i]][::-1] for i in range(7)])
    roll = tube(long, 0.14)
    leaves(m, "TorsoCartolina", white, [[roll[i], roll[(i + 1) % 7], foot + way * (long - 0.2)][::-1] for i in range(7)])
    for s in (-1, 1):
        strand(m, "TorsoMochila", bag, [body.point(s * 62, 2.2 * t, 0.02), body.point(s * 42, 2.7 * t, 0.06), body.point(s * 37, 3.1 * t, 0.06), Vector((s * 0.45, 3.46 * t, -0.06)), Vector((s * 0.46, 3.38 * t, 0.5))], [0.09, 0.105, 0.105, 0.1], 0.45, (0, 2.9 * t, 0.1), 4)
    puff(m, "TorsoBroche", line, body.point(-40, 2.86 * t, 0.12), 0.1, body.point(-40, 2.86 * t, 1) - body.point(-40, 2.86 * t, 0), (1, 1, 0.5), n=5)
    puff(m, "TorsoBolso", gold, body.point(41, 2.72 * t, 0.12), 0.09, body.point(41, 2.72 * t, 1) - body.point(41, 2.72 * t, 0), (1, 1, 0.5), n=5)
    for x, h, r, label, color in ((-0.4, 2.5, 0.15, "TorsoBroche", line), (0.38, 2.56, 0.17, "TorsoCartolina", white), (0.02, 2.4, 0.11, "TorsoBolso", gold)):
        puff(m, label, color, pack.face(x, h, 0.0, side=1), r, (0, 0.1, 1), (1, 1, 0.45), n=6)
    hang = pack.point(118, 1.9, 0.04)
    m.sweep("TorsoCartolina", white, [hang + Vector((-0.04, 0.22, 0)), hang + Vector((0.05, 0.02, 0))], 0.03, segments=3)
    star(m, "TorsoBroche", line, hang + Vector((0.07, -0.18, 0)), (0.3, 0, -1), (0, 1, 0), 0.24, 0.1)
    # as meias: uma no lugar, a outra desistiu
    right, left = who.loft(SHIN, 1), who.loft(SHIN, -1)
    around_limb(m, "ShinRMeia", white, right, [(0.4 * t, 0.02), (0.8 * t, 0.035), (1.0 * t, 0.045)])
    around_limb(m, "ShinRListra", line, right, [(0.98 * t, 0.05), (1.12 * t, 0.085), (1.17 * t, 0.0)])
    around_limb(m, "ShinLMeia", white, left, [(0.38 * t, 0.06), (0.46 * t, 0.13), (0.56 * t, 0.04), (0.61 * t, 0.11)])
    around_limb(m, "ShinLListra", line, left, [(0.6 * t, 0.11), (0.7 * t, 0.12), (0.76 * t, 0.0)])
    return who.settle(m)


# ---------------------------------------------------------------------------
# Juninho, o craque
# ---------------------------------------------------------------------------

def football(m, c, r):
    """A bola de verdade: doze gomos pretos de cinco lados (RootGomos) e vinte brancos de seis (RootBola), cada um estufado até a esfera."""
    phi, c = (1 + math.sqrt(5)) / 2, Vector(c)
    top = [Vector(v).normalized() for a in (-1, 1) for b in (-phi, phi) for v in ((0, a, b), (a, b, 0), (b, 0, a))]
    near = min((a - b).length for i, a in enumerate(top) for b in top[:i]) * 1.1
    link = {i: [j for j in range(12) if j != i and (top[i] - top[j]).length < near] for i in range(12)}

    def cut(i, j):  # o ponto a um terço da aresta, na esfera
        return c + (top[i] * 2 + top[j]).normalized() * r

    def panel(label, color, rim):
        mid = sum(rim, Vector()) / len(rim)
        out, side = (mid - c).normalized(), (rim[0] - mid).normalized()
        rim = sorted(rim, key=lambda p: math.atan2((p - mid).dot(out.cross(side)), (p - mid).dot(side)))
        return [[a, b, c + out * r] for a, b in zip(rim, rim[1:] + rim[:1])]
    black = [f for i in range(12) for f in panel("", None, [cut(i, j) for j in link[i]])]
    white = [f for i in range(12) for j in link[i] for k in link[i] if i < j < k and k in link[j] for f in panel("", None, [cut(a, b) for a in (i, j, k) for b in (i, j, k) if a != b])]
    leaves(m, "RootBola", lp.rgb(250, 250, 246), white)
    leaves(m, "RootGomos", lp.rgb(32, 30, 40), black)


WIDE_SLEEVE = Loft([(2.34, 0.33, 0.36, 0.96, 0, 2.2), (2.7, 0.33, 0.36, 0.92, 0, 2.2), (3.1, 0.3, 0.32, 0.83, 0, 2.2), (3.34, 0.17, 0.19, 0.75, 0, 2.2)])  # a manga da camisa do pai


def craque():
    m, who = Gente("PovCraque", RUA_TRIS), Medida("Craque")
    skin, nosy, ink, blond = lp.rgb(106, 69, 45), lp.rgb(140, 92, 62), lp.rgb(38, 28, 32), lp.rgb(255, 226, 134)
    white, blue, gold, tongue, plaster = lp.rgb(250, 250, 246), lp.rgb(24, 96, 214), lp.rgb(255, 206, 70), lp.rgb(240, 104, 116), lp.rgb(255, 214, 160)
    y, t = HEAD_Y, who.tall
    # a lateral raspada com o risquinho e, em cima, o miojo descolorido: uma touceira de cachos que cai na testa
    shell(m, "HeadCabelo", ink, (50, 58, 86, 100, 104), 0.035, segments=12, rows=2)
    for s in (-1, 1):
        strand(m, "HeadNariz", nosy, [skull(s * a, b, 0.07) for a, b in ((76, 72), (102, 78), (106, 90), (140, 88))], [0.045, 0.045, 0.045], 0.6, (0, y, 0), 4)
    shell(m, "HeadLoiro", blond, (40, 42, 46, 54, 56), (0.16, 0.18, 0.18, 0.18, 0.18), segments=10, rows=2, top=0.14, tuck=-0.05)
    for turn, down, r, grow in ((4, 45, 0.29, 0.17), (-38, 42, 0.33, 0.17), (44, 49, 0.31, 0.18), (-80, 51, 0.29, 0.18), (84, 46, 0.32, 0.18), (-120, 47, 0.33, 0.18), (124, 53, 0.29, 0.18), (-161, 56, 0.31, 0.18), (163, 50, 0.33, 0.18),
                                 (-20, 14, 0.33, 0.2), (72, 20, 0.31, 0.22), (-112, 22, 0.32, 0.2), (166, 20, 0.33, 0.18)):
        at = skull(turn, down, grow)
        puff(m, "HeadLoiro", blond, at, r, at - Vector((0, y - 0.05, 0)), (1, 1, 0.95), n=7, turn=turn)
    # o olho na bola, a sobrancelha com o risquinho, a janelinha no sorriso e a língua para fora de quem está concentrado
    for s in (-1, 1):
        w, h = 0.2, 0.235
        on = eye(m, s * 0.235, 0.08, w, h, 0.17, (s * 0.195, 0.04, 0.088, 0.108), n=10)
        if s > 0:
            wink(m, skin, s * 0.235, 0.08, w, h, on)
            strand(m, "HeadCabelo", ink, [face(a, b, 0.05) for a, b in ((0.08, 0.41), (0.2, 0.47), (0.3, 0.47))], [0.055, 0.06], 0.75, (0, y, 0), 4)
            strand(m, "HeadCabelo", ink, [face(a, b, 0.05) for a, b in ((0.4, 0.45), (0.48, 0.4), (0.56, 0.32))], [0.055, 0.045], 0.75, (0, y, 0), 4)
        else:
            strand(m, "HeadCabelo", ink, [face(-a, b, 0.05) for a, b in ((0.08, 0.36), (0.22, 0.42), (0.38, 0.41), (0.54, 0.31))], [0.05, 0.06, 0.05], 0.75, (0, y, 0), 4)
    nose = face(0, -0.13)
    m.sphere("HeadNariz", nosy, 0.17, (0, nose.y, nose.z - 0.05), scale=(1.2, 0.84, 0.9), segments=7, rings=4)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.4, 0.29, 0.08, 0.17, 8), 0.045, rings=1, edge=-0.01)
    for a, b in ((-0.22, -0.02), (0.075, 0.23)):
        patch(m, "HeadDente", TEETH, [(b, -0.35), (a, -0.35 if a < 0 else -0.385), (a, -0.43 if a < 0 else -0.46), (b, -0.43 if a > 0 else -0.46)], 0.07, rings=1, edge=0.045)
    lick = face(0.235, -0.43, 0.02)
    puff(m, "HeadLingua", tongue, lick, 0.1, (0.55, -0.75, -1), (0.9, 1.15, 0.8), n=6)
    # a camisa do pai: listra na frente, o painel azul com o 10 atrás, e a barra quase no joelho
    rows = ((1.5, 0.86, 0.66), (1.86, 0.83, 0.6), (2.4, 0.79, 0.55), (3.0, 0.79, 0.52), (3.24, 0.74, 0.46), (3.42, 0.52, 0.36), (3.5, 0.3, 0.27))
    shirt, cols = Loft([(h * t, a * who.wide, d * who.wide, 0, 0, 2.5) for h, a, d in rows]), 16
    painted(m, [[shirt.point(360 * (k - 0.5) / cols, h * t) for k in range(cols)] for h, _, _ in rows], (None, None),
            lambda j, k: ("TorsoListra", blue) if k in (2, 14, 4, 12) or 6 <= k <= 10 else ("TorsoCamisa", white), (0, 2.6 * t, 0))
    rim = [shirt.point(360 * (k - 0.5) / cols, 1.5 * t) for k in range(cols)]
    leaves(m, "TorsoCamisa", white, [[rim[k], rim[(k + 1) % cols], Vector((rim[(k + 1) % cols].x * 0.7, 1.62 * t, rim[(k + 1) % cols].z * 0.7)), Vector((rim[k].x * 0.7, 1.62 * t, rim[k].z * 0.7))] for k in range(cols)])
    for label, color, side, high, big in (("TorsoListra", blue, -1, 2.72, 0.8), ("TorsoNumero", white, 1, 2.62, 1.25)):
        def on_shirt(x, h, side=side, high=high, big=big):
            return shirt.face(side * x * big, (high + h * big) * t, 0.03, side=side)
        one = [((-0.34, 0.12), (-0.26, 0.2), (-0.2, 0.14), (-0.28, 0.06)), ((-0.26, 0.26), (-0.12, 0.26), (-0.12, 0.0), (-0.26, 0.0)), ((-0.26, 0.0), (-0.12, 0.0), (-0.12, -0.27), (-0.26, -0.27))]
        ring = [[(0.15 + a * math.sin(q), b * math.cos(q)) for q in (2 * math.pi * i / 8 for i in range(8))] for a, b in ((0.2, 0.275), (0.075, 0.145))]
        quads = one + [(ring[0][i], ring[0][(i + 1) % 8], ring[1][(i + 1) % 8], ring[1][i]) for i in range(8)]
        leaves(m, label, color, [[on_shirt(*q) for q in quad][::-1] for quad in quads])
    for s in (-1, 1):
        arm = who.loft(WIDE_SLEEVE, s)
        around_limb(m, "Arm%sCamisa" % ("R" if s > 0 else "L"), white, arm, [(3.4 * t, -0.16), (3.34 * t, 0.0), (3.1 * t, 0.0), (2.34 * t, 0.0), (2.62 * t, -0.05)])
    around_limb(m, "ArmLFaixa", gold, who.loft(WIDE_SLEEVE, -1), [(2.96 * t, 0.0), (2.82 * t, 0.055), (2.67 * t, 0.0)])
    # o meião até o meio da canela, o joelho ralado com o curativo em cruz
    for s in (-1, 1):
        shin = who.loft(SHIN, s)
        around_limb(m, "Shin%sMeia" % ("R" if s > 0 else "L"), blue, shin, [(0.4 * t, 0.02), (0.74 * t, 0.035), (0.76 * t, 0.075), (0.88 * t, 0.08), (0.9 * t, 0.0)])
    shin = who.loft(SHIN, 1)
    for tilt in (38, -38):
        c, q = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        strip = [[shin.point(math.degrees((a * c - b * q) / 0.24), 1.03 * t + a * q + b * c, (0.045 if tilt > 0 else 0.03) if abs(a) < 0.1 else 0.02) for b in (-0.05, 0.05)] for a in (-0.17, 0, 0.17)]
        leaves(m, "ShinRCurativo", plaster, [[p[0], p[1], q_[1], q_[0]] for p, q_ in zip(strip, strip[1:])])
    football(m, (0.36 * who.wide, 0.42 * t, -1.0 * who.wide), 0.42 * t)
    return who.settle(m)


def coat(m, label, color, body, rows, cols=11):
    """Um pano aberto na frente (jaqueta, camisa desabotoada): rows = [(altura, quanto fica para fora, graus do meio da frente até a beirada)], de baixo para cima.
    A barra e as duas beiradas viram para dentro."""
    def shape(bm):
        rings = [[bm.verts.new(body.point(gap + (360 - 2 * gap) * i / cols, h, g)) for i in range(cols + 1)] for h, g, gap in rows]
        for p, q in zip(rings, rings[1:]):
            for i in range(cols):
                bm.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
        for i, s in ((0, 1), (cols, -1)):
            deep = [bm.verts.new(body.point(s * gap, h, -0.04)) for h, _, gap in rows]
            for j in range(len(rows) - 1):
                bm.faces.new((rings[j][i], rings[j + 1][i], deep[j + 1], deep[j]))
        gap = rows[0][2]
        low = [bm.verts.new(body.point(gap + (360 - 2 * gap) * i / cols, rows[0][0], -0.08)) for i in range(cols + 1)]
        for i in range(cols):
            bm.faces.new((rings[0][i], rings[0][i + 1], low[i + 1], low[i]))
    add_open(m, label, color, shape, middle=(0, (rows[0][0] + rows[-1][0]) / 2, 0))


# ---------------------------------------------------------------------------
# Zeca, o roqueiro
# ---------------------------------------------------------------------------

GRIP = 1.56  # da mão que segura o braço da guitarra ao meio do corpo dela


def guitar(m, grip, a, n, red, wood, cream):
    """A guitarra segurada pelo meio do braço: a = para onde vai o braço dela, n = o lado das cordas. O corpo de dois chifres com a beirada chanfrada, o
    escudo, os captadores, os trastes, as cordas, a mão com as tarraxas e, nas costas, o raio."""
    a, n = Vector(a).normalized(), Vector(n).normalized()
    b, far = n.cross(a), GRIP

    def at(u, v, w=0.0):
        return Vector(grip) + b * u + a * (v - far) + n * w

    def sheet(label, color, faces):
        leaves(m, label, color, [f[::-1] for f in faces])

    def slab(label, color, rim, low, high, inset=None, k=0.9, mid=(0, -0.1)):
        rings = [[at(u, v, low) for u, v in rim], [at(u, v, high) for u, v in rim]]
        if inset:
            rings.append([at(mid[0] + (u - mid[0]) * k, mid[1] + (v - mid[1]) * k, inset) for u, v in rim])
        count = len(rim)
        sheet(label, color, [[p[i], p[(i + 1) % count], q[(i + 1) % count], q[i]] for p, q in zip(rings, rings[1:]) for i in range(count)] + [rings[0][::-1], rings[-1]])
    body = [(0.12, 0.52), (0.26, 0.6), (0.5, 0.98), (0.53, 0.62), (0.4, 0.3), (0.45, 0.02), (0.66, -0.32), (0.56, -0.68), (0.22, -0.84), (-0.2, -0.84), (-0.58, -0.66), (-0.68, -0.28), (-0.46, 0.06), (-0.42, 0.36), (-0.66, 1.02), (-0.3, 0.64), (-0.12, 0.52)][::-1]
    slab("HandLGuitarra", red, body, -0.1, 0.07, 0.13)
    slab("HandLGuitarra", red, [(-0.1, 2.02), (0.1, 2.02), (0.2, 2.2), (0.3, 2.66), (0.02, 2.5), (-0.2, 2.72), (-0.18, 2.2)], 0.0, 0.11)
    slab("HandLBraco", wood, [(-0.095, 0.4), (0.095, 0.4), (0.085, 2.08), (-0.085, 2.08)], 0.0, 0.17)
    sheet("HandLClaro", cream, [[at(u, v, 0.138) for u, v in ((-0.16, 0.44), (-0.3, 0.2), (-0.2, -0.3), (0.06, -0.52), (0.34, -0.5), (0.46, -0.26), (0.33, 0.06), (0.3, 0.42))]])
    for v, w in ((0.24, 0.36), (-0.06, 0.36), (-0.34, 0.3)):
        slab("HandLBraco", wood, [(-w / 2, v - 0.05), (w / 2, v - 0.05), (w / 2, v + 0.05), (-w / 2, v + 0.05)], 0.1, 0.18)
    for u in (-0.05, 0.0, 0.05):  # as cordas e os trastes
        sheet("HandLClaro", cream, [[at(u - 0.009, -0.34, 0.195), at(u + 0.009, -0.34, 0.195), at(u + 0.009, 2.2, 0.185), at(u - 0.009, 2.2, 0.185)]])
    for v in (0.66, 0.86, 1.08, 1.32, 1.78, 1.96):
        sheet("HandLClaro", cream, [[at(-0.088, v - 0.014, 0.178), at(0.088, v - 0.014, 0.178), at(0.088, v + 0.014, 0.178), at(-0.088, v + 0.014, 0.178)]])
    for s in (-1, 1):
        for v in (2.22, 2.36, 2.5):
            peg = [at(s * 0.16, v - 0.05, 0.06), at(s * 0.34, v - 0.06, 0.06), at(s * 0.34, v + 0.05, 0.06), at(s * 0.16, v + 0.04, 0.06)][::s]
            sheet("HandLClaro", cream, [peg])
            sheet("HandLClaro", cream, [[p - n * 0.012 for p in peg][::-1]])
    sheet("HandLClaro", cream, [[at(u, v, -0.106) for u, v in tri][::-1] for tri in (((0.14, 0.4), (-0.34, -0.22), (-0.04, -0.18)), ((0.14, 0.4), (-0.04, -0.18), (0.1, -0.06)), ((-0.04, -0.18), (-0.16, -0.7), (0.34, -0.02)), ((-0.04, -0.18), (0.34, -0.02), (0.1, -0.06)))])


def teddy(m, at, out, pink, ink, r=0.155):
    """O ursinho pendurado pela cabeça: at = o meio da cabeça, out = para onde ele olha."""
    at, out, up = Vector(at), Vector((out[0], 0, out[2])).normalized(), Vector((0, 1, 0))
    side = up.cross(out)
    belly = at - up * r * 1.72
    m.sphere("HipUrso", pink, r, tuple(at), scale=(1.08, 0.96, 1.08), segments=6, rings=3)
    m.sphere("HipUrso", pink, r * 0.92, tuple(belly), scale=(1, 1.12, 1), segments=6, rings=3)
    puff(m, "HipUrso", pink, at + out * r * 0.8 - up * r * 0.22, r * 0.5, out, n=5)
    for s in (-1, 1):
        puff(m, "HipUrso", pink, at + (side * s * 0.75 + up * 0.72) * r, r * 0.52, side * s * 0.8 + up, n=5)
        puff(m, "HipUrso", pink, belly + (side * s * 0.8 + up * 0.35 + out * 0.3) * r, r * 0.4, side * s + out * 0.7 - up * 0.2, (1, 1, 1.7), n=4)
        puff(m, "HipUrso", pink, belly + (side * s * 0.55 - up * 0.75 + out * 0.45) * r, r * 0.46, out * 1.0 + side * s * 0.4 - up * 0.5, (1, 1, 1.5), n=4)
        spot = at + (side * s * 0.42 + up * 0.22 + out * 1.02) * r
        leaves(m, "HipUrsoOlho", ink, [[spot + side * 0.03, spot + up * 0.036, spot - side * 0.03, spot - up * 0.036]])
    nose = at + (out * 1.33 - up * 0.1) * r
    leaves(m, "HipUrsoOlho", ink, [[nose + side * 0.036, nose - side * 0.036, nose - up * 0.045][::-1]])


def roqueiro():
    m, who = Gente("PovRoqueiro", RUA_TRIS), Medida("Roqueiro")
    skin, nosy, ink, green, lemon = lp.rgb(234, 192, 166), lp.rgb(238, 176, 150), lp.rgb(40, 34, 44), lp.rgb(60, 226, 98), lp.rgb(236, 255, 92)
    leather, metal, red, wood, cream, pink = lp.rgb(52, 46, 62), lp.rgb(220, 226, 236), lp.rgb(230, 40, 58), lp.rgb(84, 50, 46), lp.rgb(255, 244, 220), lp.rgb(255, 146, 190)
    y, t = HEAD_Y, who.tall
    # a cabeça raspada dos lados e o topete: onze pontas altas, verdes com o bico amarelo
    shell(m, "HeadCabelo", ink, (46, 58, 84, 102, 108), 0.04, segments=14, rows=2, tuck=0.015)
    for turn, down, tall, r in ((0, 42, 0.95, 0.25), (-34, 38, 0.85, 0.24), (34, 38, 0.85, 0.24), (0, 12, 1.35, 0.3), (-66, 28, 1.05, 0.27), (66, 28, 1.05, 0.27), (180, 16, 1.3, 0.3), (-122, 34, 0.95, 0.26), (122, 34, 0.95, 0.26), (180, 46, 1.0, 0.27), (180, 74, 0.75, 0.22)):
        foot = skull(turn, down, -0.06)
        way = (foot - Vector((0, y - 0.75, 0.05))).normalized()
        side = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0))).normalized()
        fore = side.cross(way)
        rows = [[foot + way * h * tall + (side * math.cos(q) + fore * math.sin(q)) * r * k for q in (2 * math.pi * (i + 0.5) / 5 for i in range(5))] for h, k in ((0.0, 1.0), (0.3, 0.92), (0.66, 0.5))]
        painted(m, rows, (None, foot + way * tall), lambda j, k: ("HeadPonta", lemon) if j == 2 else ("HeadMoicano", green), tuple(foot))
    # o olho de lápis preto, uma sobrancelha lá em cima, o nariz, a boca de lado com o dentão
    for s in (-1, 1):
        w, h = 0.19, 0.215
        paint = [(0.0, 0.27), (0.13, 0.3), (0.33, 0.34), (0.44, 0.13), (0.47, -0.07), (0.37, -0.12), (0.35, -0.3), (0.29, -0.15), (0.24, -0.16), (0.21, -0.38), (0.15, -0.14), (0.03, -0.02)]
        patch(m, "HeadCabelo", ink, [(s * (0.02 + a), b) for a, b in paint][::s], 0.05, rings=1, edge=0.0)
        on = eye(m, s * 0.235, 0.12, w, h, 0.17, (s * 0.205, 0.13, 0.08, 0.098), n=10)
        if s > 0:
            wink(m, skin, s * 0.235, 0.12, w, h, on)
        lift = 0.1 if s > 0 else 0.0
        strand(m, "HeadCabelo", ink, [face(s * a, b + lift, 0.05) for a, b in ((0.06, 0.33), (0.2, 0.41), (0.38, 0.46), (0.54, 0.4 - lift))], [0.06, 0.07, 0.055], 0.75, (0, y, 0), 4)
    nose = face(0, -0.12)
    m.sphere("HeadNariz", nosy, 0.17, (0, nose.y, nose.z - 0.06), scale=(1.0, 0.95, 1.05), segments=7, rings=4)
    patch(m, "HeadBoca", MOUTH, [(0.3, -0.27), (0.12, -0.33), (-0.06, -0.36), (-0.24, -0.36), (-0.2, -0.48), (-0.02, -0.55), (0.18, -0.5), (0.29, -0.38)], 0.05, rings=1, edge=-0.01)
    patch(m, "HeadDente", TEETH, [(0.27, -0.29), (0.12, -0.345), (-0.06, -0.375), (-0.2, -0.375), (-0.18, -0.42), (-0.04, -0.435), (0.12, -0.41), (0.26, -0.35)], 0.075, rings=1, edge=0.045)
    # a jaqueta de couro sem manga, com a gola em pé, as pontas no ombro e os rebites na lapela; o raio na camiseta
    body = who.loft(TORSO)
    rows = ((2.02, 0.13), (2.3, 0.12), (2.7, 0.08), (3.04, 0.08), (3.26, 0.09), (3.44, 0.08), (3.52, 0.05))
    coat(m, "TorsoColete", leather, body, [(h * t, g, 30) for h, g in rows])
    for s in (-1, 1):
        # a gola: uma aba em pé atrás do pescoço e a lapela pontuda na frente
        flap = [body.point(s * 30, 3.46 * t, 0.07), body.point(s * 42, 3.2 * t, 0.15), body.point(s * 27, 2.96 * t, 0.12), body.point(s * 21, 3.06 * t, 0.1), body.point(s * 17, 3.34 * t, 0.1)]
        leaves(m, "TorsoColete", leather, [flap[::s]])
        for turn, h, r, long in ((70, 3.38, 0.1, 0.26), (92, 3.42, 0.11, 0.3), (114, 3.38, 0.1, 0.26), (36, 3.12, 0.05, 0.08), (31, 2.72, 0.055, 0.09), (31, 2.46, 0.055, 0.09), (31, 2.2, 0.055, 0.09)):
            foot, tip = body.point(s * turn, h * t, 0.08), body.point(s * turn, h * t, 0.09 + long)
            way = (tip - foot).normalized()
            if h > 3.3:
                way = (way + Vector((0, 1.1, 0))).normalized()
                tip = foot + way * long
            side = way.cross(Vector((0, 0, 1)) if abs(way.z) < 0.9 else Vector((1, 0, 0))).normalized()
            rim = [foot - way * 0.04 + (side * math.cos(q) + side.cross(way) * math.sin(q)) * r for q in (2 * math.pi * i / 5 for i in range(5))]
            leaves(m, "TorsoTacha", metal, [[rim[i], rim[(i + 1) % 5], tip][::-1] for i in range(5)], "Metal")
    bolt = [(0.13, 0.36), (-0.21, -0.04), (0.0, -0.04), (-0.11, -0.36), (0.21, 0.06), (0.0, 0.06)]
    for side, k, high, lift in ((-1, 0.8, 2.72, 0.03), (1, 1.35, 2.74, 0.12)):
        spots = [body.face(-side * x * k, (high + q * k) * t, lift, side=side) for x, q in bolt]
        leaves(m, "TorsoRaio", red, [[spots[i] for i in tri][::-1] for tri in ((0, 1, 5), (1, 2, 5), (2, 3, 4), (2, 4, 5))])
    # a munhequeira, a corrente de bravo... com o ursinho cor-de-rosa pendurado, e os rasgos da calça
    fore = who.loft(FORE, 1)
    around_limb(m, "ForeRPulseira", ink, fore, [(1.94 * t, 0.0), (1.97 * t, 0.06), (2.16 * t, 0.06), (2.19 * t, 0.0)], 6)
    hips = who.loft(HIPS)
    links = [hips.point(-34, 2.0 * t, 0.08), hips.point(-46, 1.84 * t, 0.12), hips.point(-62, 1.75 * t, 0.15), hips.point(-80, 1.76 * t, 0.15), hips.point(-98, 1.86 * t, 0.12), hips.point(-112, 2.02 * t, 0.08)]
    for i, (p, q) in enumerate(zip(links, links[1:])):
        way, mid = (q - p).normalized(), (p + q) / 2
        out = (mid - Vector((0, mid.y, 0))).normalized()
        side = way.cross(out).normalized() if i % 2 == 0 else (way.cross(out).normalized() + out).normalized()
        half = (q - p).length / 2 + 0.035
        hoop(m, "HipCorrente", metal, [(mid + way * half * math.cos(c) + side * 0.07 * math.sin(c), way * math.cos(c) + side * math.sin(c)) for c in (2 * math.pi * k / 5 for k in range(5))], 0.026, material="Metal")
    teddy(m, (links[2] + links[3]) / 2 + Vector((-0.03, -0.2, 0)), hips.point(-66, 1.75 * t, 1) - hips.point(-66, 1.75 * t, 0), pink, ink)
    for s, cuts in ((1, ((-6, 1.42, 0.15), (4, 1.3, 0.19), (-4, 1.18, 0.14))), (-1, ((8, 1.62, 0.13), (-2, 1.5, 0.17)))):
        leg = who.loft(LEG, s)
        for turn, h, half in cuts:
            leaves(m, "Leg%sRasgo" % ("R" if s > 0 else "L"), skin, [[leg.point(turn + math.degrees(u * half / 0.3), (h + v) * t, 0.016) for u, v in ((-1, 0.01), (-0.4, 0.03), (0.4, 0.035), (1, 0.0), (0.4, -0.03), (-0.4, -0.035))]])
    guitar(m, who.at(-0.99, 1.7, 0), (0, 0, -1), (-0.4, -1, 0), red, wood, cream)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Walter, o turista
# ---------------------------------------------------------------------------

def straw_hat(m, straw, ribbon, y, wide=1.38, n=18):
    """O chapelão de praia: a copa baixa, a aba larga, virada para cima na frente e atrás (o olho aparece de quem olha de cima), e a fita."""
    crown = Loft([(y, 0.77, 0.73), (y + 0.24, 0.75, 0.71), (y + 0.52, 0.62, 0.58), (y + 0.6, 0, 0)], 2.3)
    loft(m, "HeadPalha", straw, crown, 12)
    band(m, "HeadFita", ribbon, crown, (y + 0.06, y + 0.23), 0.035, 12)

    def ring(r, lift):
        turns = [2 * math.pi * k / n for k in range(n)]
        return [Vector((r * math.sin(q), y + 0.05 + lift + (0.07 + 0.13 * math.cos(2 * q)) * (r / wide) ** 2, -r * 0.97 * math.cos(q))) for q in turns]
    inner, half, rim = ring(0.72, 0.0), ring(1.1, 0.01), ring(wide, 0.0)
    under = ring(0.72, -0.05)
    faces = [[p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]] for p, q in ((inner, half), (half, rim), (rim, under)) for k in range(n)]
    leaves(m, "HeadPalha", straw, faces)


def duck_float(m, body, at, yellow, beak, dark, head=38, r=0.25):
    """A boia de pato na cintura: o pneu, a cabeça virada `head` graus para a direita dele e o rabinho do outro lado."""
    y, a, b, cz = at
    tilt = lambda x, z: 0.05 * z - 0.06 * x  # noqa: E731  um pouco torta

    def spot(q, up=0.0, out=0.0):
        q = math.radians(q)
        x, z = (a + out) * math.sin(q), cz - (b + out) * math.cos(q)
        return Vector((x, y + up + tilt(x, z), z))
    n, k = 14, 7
    rings = [[spot(360 * i / n, r * math.sin(2 * math.pi * j / k), r * math.cos(2 * math.pi * j / k)) for j in range(k)] for i in range(n)]
    leaves(m, "TorsoBoia", yellow, [[rings[i][j], rings[i][(j + 1) % k], rings[(i + 1) % n][(j + 1) % k], rings[(i + 1) % n][j]] for i in range(n) for j in range(k)])
    way = (spot(head, 0, 1) - spot(head)).normalized()
    side, up = Vector((0, 1, 0)).cross(way), Vector((0, 1, 0))
    skull_ = spot(head, r + 0.2)
    m.sphere("TorsoBoia", yellow, 0.3, tuple(skull_), scale=(1, 1.02, 1), segments=8, rings=5)
    m.sphere("TorsoBico", beak, 0.17, tuple(skull_ + way * 0.31 - up * 0.05), rot=(0, -head, 0), scale=(1.15, 0.36, 1), segments=6, rings=3)
    for s in (-1, 1):
        look = (way * 0.72 + side * s * 0.62 + up * 0.32).normalized()
        x = up.cross(look).normalized()
        v = look.cross(x)
        leaves(m, "TorsoCamera", dark, [[skull_ + look * 0.31 + x * 0.052 * math.cos(q) + v * 0.07 * math.sin(q) for q in (2 * math.pi * i / 6 for i in range(6))]])
    foot, tip = spot(head + 180, r * 0.6), spot(head + 180, r + 0.2, 0.2)
    rim = [foot + side * 0.2, foot - way * 0.2, foot - side * 0.2, foot + way * 0.2]
    leaves(m, "TorsoBoia", yellow, [[rim[i], rim[(i + 1) % 4], tip] for i in range(4)])


MAP = (0.73, 1.04)  # meia largura e altura do mapa aberto


def city_map(m, grip, up, out, paper_, green, blue, red):
    """O mapa, seguro pelo meio da beirada de baixo: up = para onde ele sobe da mão, out = o lado da capa (o de quem está na frente). O coqueiro da capa está de
    cabeça para baixo; do lado de dentro, as ruas e o X."""
    up, out = Vector(up).normalized(), Vector(out).normalized()
    right, (half, tall) = up.cross(out), MAP

    def at(p, q, w):
        return Vector(grip) + right * p + up * (q - 0.04) + out * w
    paper(m, "HandLMapa", paper_, [at(half * (i / 2 - 1), tall / 2, 0.045 if i % 2 else -0.045) for i in range(5)], up * (tall / 2))

    def draw(label, color, shapes, w):
        """w > 0 = no lado da capa. Cada desenho olha para fora, não importa para que lado foi escrito."""
        for shape in shapes:
            area = sum(a * d - b * c for (a, b), (c, d) in zip(shape, shape[1:] + shape[:1]))
            leaves(m, label, color, [[at(p, q, w) for p, q in shape][::1 if area * w > 0 else -1]])

    def line(points, wide):
        out_ = []
        for (a, b), (c, d) in zip(points, points[1:]):
            k = math.hypot(c - a, d - b)
            x, y_ = -(d - b) / k * wide, (c - a) / k * wide
            out_.append([(a - x, b - y_), (c - x, d - y_), (c + x, d + y_), (a + x, b + y_)])
        return out_
    disc = lambda p, q, r, n=8: [(p + r * math.cos(2 * math.pi * i / n), q + r * math.sin(2 * math.pi * i / n)) for i in range(n)]  # noqa: E731
    top = (0.12, 0.3)  # a copa do coqueiro
    fronds = []
    for a, far in ((-100, 0.27), (-52, 0.34), (-8, 0.3), (40, 0.33), (92, 0.29)):
        x, y_ = math.sin(math.radians(a)), -math.cos(math.radians(a))
        fronds.append([top, (top[0] + (x * 0.55 - y_ * 0.17) * far, top[1] + (y_ * 0.55 + x * 0.17) * far), (top[0] + x * far, top[1] + y_ * far + 0.07), (top[0] + (x * 0.55 + y_ * 0.17) * far, top[1] + (y_ * 0.55 - x * 0.17) * far)])
    draw("HandLVerde", green, fronds + line([(-0.02, 0.82), (0.06, 0.58), top], 0.035) + [[(-0.34, 0.84), (0.3, 0.84), (0.14, 0.74), (-0.16, 0.73)]], 0.063)
    draw("HandLAzul", blue, [[(-0.68, 0.98), (0.68, 0.98), (0.68, 0.83), (0.0, 0.855), (-0.68, 0.83)]], 0.06)
    draw("HandLVermelho", red, [disc(-0.44, 0.26, 0.13)], 0.063)
    draw("HandLAzul", blue, line([(-0.72, 0.3), (-0.2, 0.42), (0.2, 0.2), (0.72, 0.34)], 0.06), -0.06)
    draw("HandLVerde", green, [[(-0.6, 0.62), (-0.2, 0.62), (-0.2, 0.9), (-0.6, 0.9)], [(0.3, 0.55), (0.62, 0.55), (0.62, 0.76), (0.3, 0.76)]], -0.06)
    draw("HandLVermelho", red, line([(-0.5, 0.12), (-0.05, 0.55), (0.42, 0.88)], 0.022) + line([(0.34, 0.8), (0.52, 0.96)], 0.03) + line([(0.52, 0.8), (0.34, 0.96)], 0.03), -0.063)


def turista():
    m, who = Gente("PovTurista", RUA_TRIS), Medida("Turista")
    skin, burnt, pale, brown = lp.rgb(238, 134, 108), lp.rgb(228, 104, 84), lp.rgb(255, 212, 180), lp.rgb(150, 90, 54)
    straw, ribbon, shirt, yellow, beak = lp.rgb(246, 210, 128), lp.rgb(236, 74, 82), lp.rgb(20, 168, 176), lp.rgb(255, 214, 66), lp.rgb(255, 132, 40)
    dark, silver, white = lp.rgb(44, 46, 58), lp.rgb(204, 212, 222), lp.rgb(250, 248, 240)
    y, t = HEAD_Y, who.tall
    # a marca branca dos óculos no rosto torrado de sol, o olho de quem se perdeu, o nariz descascando e os dois dentões
    shell(m, "HeadCabelo", brown, (50, 62, 90, 114, 116), 0.055, segments=12, rows=2, tuck=0.0)
    for s in (-1, 1):
        w, h = 0.185, 0.215
        patch(m, "HeadMarca", pale, [(s * a, b) for a, b in ((0.0, 0.2), (0.1, 0.36), (0.32, 0.4), (0.52, 0.34), (0.6, 0.2), (0.57, 0.0), (0.44, -0.16), (0.26, -0.2), (0.1, -0.12), (0.0, 0.03))][::s], 0.03, rings=2, edge=0.02)
        leaves(m, "HeadMarca", pale, [[skull(s * a, b, 0.018) for a, b in ((44, 77), (44, 87), (64, 88), (64, 80))][::-s], [skull(s * a, b, 0.018) for a, b in ((64, 80), (64, 88), (86, 90), (86, 83))][::-s]])
        on = eye(m, s * 0.225, 0.1, w, h, 0.17, (s * 0.235, 0.12, 0.068, 0.084), n=10)
        if s > 0:
            wink(m, pale, s * 0.225, 0.1, w, h, on)
        strand(m, "HeadCabelo", brown, [face(s * a, b, 0.05) for a, b in ((0.07, 0.41), (0.24, 0.41), (0.45, 0.31))], [0.055, 0.05], 0.8, (0, y, 0), 4)
    nose = face(0, -0.13)
    m.sphere("HeadNariz", burnt, 0.185, (0, nose.y, nose.z - 0.06), scale=(1.05, 0.9, 1), segments=7, rings=5)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.42, 0.2, 0.05, 0.17, 8), 0.045, rings=1, edge=-0.01)
    for a, b in ((-0.125, -0.008), (0.008, 0.125)):
        patch(m, "HeadDente", TEETH, [(b, -0.365), (a, -0.365), (a, -0.465), (b, -0.465)], 0.07, rings=1, edge=0.045)
    # o chapelão, com a etiqueta do preço ainda pendurada
    straw_hat(m, straw, ribbon, 4.64)
    edge = Vector((-1.2, 4.71, -0.68))
    tag = [edge + Vector(p) for p in ((-0.01, 0.0, 0.008), (0.01, 0.0, -0.008), (0.01, -0.16, -0.008), (-0.01, -0.16, 0.008))]
    card = [edge + Vector((a * 0.8, b, -a * 0.6)) for a, b in ((0, -0.13), (0.1, -0.21), (0.1, -0.44), (-0.1, -0.44), (-0.1, -0.21))]
    for face_ in (tag, card):
        leaves(m, "HeadMarca", pale, [face_])
        leaves(m, "HeadMarca", pale, [[p + Vector((0.6, 0, 0.8)) * 0.008 for p in face_][::-1]])
    # a camisa florida aberta na barriga torrada
    body = who.loft(BELLY)
    coat(m, "TorsoCamisa", shirt, body, [(h * t, g, gap) for h, g, gap in ((2.1, 0.09, 52), (2.5, 0.09, 46), (2.95, 0.08, 38), (3.24, 0.08, 30), (3.42, 0.08, 24), (3.5, 0.05, 22))])
    for s in (-1, 1):
        flap = [body.point(s * 24, 3.44 * t, 0.07), body.point(s * 47, 3.25 * t, 0.15), body.point(s * 33, 3.0 * t, 0.13), body.point(s * 26, 3.1 * t, 0.11)]
        leaves(m, "TorsoCamisa", shirt, [flap[::s]])
    for turn, h, r in ((60, 2.98, 0.19), (-56, 2.94, 0.2), (-112, 2.84, 0.19), (134, 2.78, 0.21), (176, 3.08, 0.21), (-142, 2.9, 0.2)):
        def on_cloth(x, v, g, turn=turn, h=h):
            return body.point(turn + math.degrees(x / 0.8), h * t + v, g + 0.085)
        flower(m, "TorsoBoia", yellow, on_cloth, r, (0, h * t, 0), lift=0.02, turn=turn, petal=((0, 0.55), (14, 0.94), (36, 1.06), (58, 0.94)))
    # a câmera no peito e a boia de pato, pronta para a praia que ele não acha
    c = body.face(0, 3.0 * t, 0.12)
    box(m, "TorsoCamera", dark, (0.52, 0.34, 0.2), tuple(c), bevel=0.05)
    m.cylinder("TorsoCamera", dark, 0.13, 0.12, (0.03, c.y - 0.01, c.z - 0.15), axis="Z", segments=8, bevel=0.0)
    ring = [[Vector((0.03 + r * math.cos(q), c.y - 0.01 + r * math.sin(q), c.z - z)) for q in (math.pi * i / 4 for i in range(8))] for r, z in ((0.15, 0.17), (0.085, 0.215))]
    leaves(m, "TorsoAro", silver, [[ring[0][i], ring[1][i], ring[1][(i + 1) % 8], ring[0][(i + 1) % 8]] for i in range(8)])
    box(m, "TorsoAro", silver, (0.16, 0.09, 0.14), (-0.14, c.y + 0.2, c.z), bevel=0.0)
    for s in (-1, 1):
        m.sweep("TorsoCamera", dark, [Vector((s * 0.25, c.y + 0.1, c.z)), body.point(s * 22, 3.3 * t, 0.05), Vector((s * 0.34, 3.5 * t, 0.0))], 0.03, segments=3)
    duck_float(m, body, (2.32 * t, 1.03, 0.9, -0.08), yellow, beak, dark)
    # a meia branca com chinelo e o mapa
    for s in (-1, 1):
        around_limb(m, "Shin%sMeia" % ("R" if s > 0 else "L"), white, who.loft(SHIN, s), [(0.34 * t, 0.045), (0.68 * t, 0.045), (0.82 * t, 0.085), (0.85 * t, 0.0)])
    city_map(m, who.at(-0.99, 1.7, 0), (0, 0, -1), (0, -1, 0), lp.rgb(255, 246, 222), lp.rgb(52, 176, 92), lp.rgb(64, 160, 236), lp.rgb(240, 78, 70))
    return who.settle(m)


# ---------------------------------------------------------------------------

MAKERS = {"PovVo": vo, "PovEntregador": entregador, "PovEstudante": estudante, "PovCraque": craque, "PovRoqueiro": roqueiro, "PovTurista": turista}


def build(only=None):
    return [make() for name, make in MAKERS.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
