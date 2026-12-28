"""Os atendentes de duas lojas novas (Config.ClerkLook.People): o do antiquário e o da casa de câmbio.

  AtdAntiquario   Seu Ferrugem: a cartola amassada que virou casa de rato, o bigodão e as costeletas cor de ferrugem, o monóculo com a corrente na orelha
                  (o olho cresce atrás dele quando fica limpo), o roupão de veludo e o espanador de penas
  AtdCambio       Seu Troco: a viseira verde de caixa, os óculos de fundo de garrafa, o cabelo de quatro fios penteado de lado, a gravata comprida demais com a
                  moeda, o bolso trancado a cadeado, o maço de notas numa mão e o dedo molhado na outra

O corpo é o do povo da rua (PedCorpo) e aqui está só o que é de cada um; o rótulo diz o membro. O jeito é o do AtendentesBalcao.py (leia o cabeçalho dele):
desenha-se no tamanho final de cada um e no fim a conta volta para o boneco padrão. Quem compra só os vê do peito para cima.

Rodar: python3 avenida/art/blender/build_all.py AtendentesNovosC"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from AtendentesBalcao import HAPPY, Atendente, anchor, curls, eyes, held, shut  # noqa: E402
from Ladroes import MOUTH, Medida, dome, hem  # noqa: E402
from Pedestres import HEAD_Y, TORSO, Loft, add_open, face, fringe, lock, oval, patch, skull, smile, wrap  # noqa: E402
from Policiais import fist, look, near  # noqa: E402

# altura, largura e cabeça de cada um: as que a ficha (Config.ClerkLook) tem de usar
SIZES = {"Antiquario": (1.2, 1.24, 1.56), "Cambio": (1.3, 1.08, 1.5)}

# o corpo com a cintura mais larga embaixo: a barra do roupão e a do colete passam por fora do cós da calça, sem furar
VESTE = Loft([(2.04, 0.71, 0.51), (2.26, 0.68, 0.49), *TORSO.rings[2:]], 2.5)

INK = lp.rgb(40, 32, 44)
UP = Vector((0, 1, 0))


class Balcao(Medida):
    """O tamanho de cada um (a Medida dos ladrões, com a tabela daqui)."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


def ring(m, label, color, where, profile, segments=12, material=""):
    """Um torno aberto (sem tampa nas pontas), virado para fora: aro, fita, copa de chapéu."""
    def shape(bm):
        rows = [[bm.verts.new(where @ Vector((r * math.sin(a), y, r * math.cos(a)))) for a in (2 * math.pi * k / segments for k in range(segments))] for r, y in profile]
        for a, b in zip(rows, rows[1:]):
            for k in range(segments):
                j = (k + 1) % segments
                bm.faces.new((a[k], a[j], b[j], b[k]))
    middle = where @ Vector((0, sum(y for _, y in profile) / len(profile), 0))
    add_open(m, label, color, shape, material, middle=tuple(middle))


def feather(m, label, color, where, long, wide, bend, droop=0.0):
    """Uma pena de ponta redonda: do pé (na origem do quadro) para cima, abrindo para -z; as duas faces."""
    rows = [(.05, 0, 0), (wide, long * .5, bend * .28), (wide * .82, long * .82, bend * .72)]
    side = [(w, y, -z) for w, y, z in rows]
    tip = (0, long - droop, -bend * 1.1)
    for back in (0, 1):
        bm = lp.bmesh.new()
        pts = [[bm.verts.new(where @ Vector((s_ * w, y, z + .025 * back))) for s_ in (-1, 1)] for w, y, z in side]
        end = bm.verts.new(where @ Vector((tip[0], tip[1], tip[2] + .025 * back)))
        for a, b in zip(pts, pts[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((pts[-1][0], pts[-1][1], end))
        bm.normal_update()
        bm.faces.ensure_lookup_table()
        if (bm.faces[0].normal.dot(where.to_3x3() @ Vector((0, 0, -1))) < 0) != bool(back):
            lp.bmesh.ops.reverse_faces(bm, faces=bm.faces)
        data = lp.bpy.data.meshes.new("tmp")
        bm.to_mesh(data)
        bm.free()
        m.join(label, color, "", data)


def flat(m, label, color, points, way):
    """Uma face solta, virada para `way`."""
    bm = lp.bmesh.new()
    f = bm.faces.new([bm.verts.new(p) for p in points])
    bm.normal_update()
    if f.normal.dot(way) < 0:
        f.normal_flip()
    data = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(data)
    bm.free()
    m.join(label, color, "", data)


# ---------------------------------------------------------------------------
# Seu Ferrugem
# ---------------------------------------------------------------------------

def hat_rat(m, where):
    """O rato que mora na cartola: a cabecinha de máscara saindo pela tampa aberta, de olho no freguês."""
    grey, white = lp.rgb(150, 144, 160), lp.rgb(255, 254, 246)
    pink = lp.rgb(236, 128, 104)

    def on(turn, high, grow=1.0):
        t, h = math.radians(turn), math.radians(high)
        return where @ Vector((.4 * grow * math.sin(t) * math.cos(h), .36 * grow * math.sin(h), -.38 * grow * math.cos(t) * math.cos(h)))
    m.add("HeadRato", grey, lp.shape_sphere, where @ lp.place((0, 0, 0), (0, 0, 0), (.4, .36, .38)), radius=1.0, segments=8, rings=4)
    ring(m, "HeadRato", grey, where @ lp.place((0, -.07, -.2), (-96, 0, 0)), [(.27, 0), (.17, .24), (.02, .42)], 6)
    m.add("HeadNariz", pink, lp.shape_lathe, where @ lp.place((0, -.1, -.62)), profile=[(0, -.09), (.09, 0), (0, .09)], segments=5)
    for s in (-1, 1):
        ear = where @ lp.place((s * .34, .34, .02), (6, s * -14, s * -24))
        for z, way in ((-.03, -1), (.03, 1)):
            flat(m, "HeadRato", grey, [ear @ Vector((x, y, z)) for x, y in oval(0, 0, .26, .26, 8)], ear.to_3x3() @ Vector((0, 0, way)))
        patch(m, "HeadNariz", pink, oval(0, 0, .165, .165, 7), .012, where=lambda x, y, g=0.0, ear=ear: ear @ Vector((x, y, -.04 - g)), rings=1, edge=.008, middle=tuple(ear @ Vector((0, 0, .2))))

    def band(bm):
        cols = [(-64, 2, 28), (-44, -2, 34), (-14, 0, 30), (0, 7, 27), (14, 0, 30), (44, -2, 34), (64, 2, 28)]
        lows, tops = [bm.verts.new(on(t, a, 1.045)) for t, a, _ in cols], [bm.verts.new(on(t, b, 1.045)) for t, _, b in cols]
        for i in range(len(cols) - 1):
            bm.faces.new((lows[i], lows[i + 1], tops[i + 1], tops[i]))
    add_open(m, "HeadRatoMascara", INK, band, middle=tuple(where @ Vector((0, 0, 0))))
    for s in (-1, 1):
        for label, color, t, h, r, g in (("HeadRatoOlho", white, s * 27, 16, .115, 1.08), ("HeadRatoMascara", INK, s * 27 + 7, 15, .055, 1.11)):
            c = on(t, h, g)
            out = (c - where @ Vector((0, 0, 0))).normalized()
            side = out.cross(where.to_3x3() @ UP).normalized()
            up = side.cross(out)

            def disc(bm, c=c, side=side, up=up, r=r):
                bm.faces.new([bm.verts.new(c + side * r * math.cos(k * math.pi / 3.5) + up * r * 1.15 * math.sin(k * math.pi / 3.5)) for k in range(7)])
            add_open(m, label, color, disc, middle=tuple(where @ Vector((0, 0, 0))))


def antiquario():
    m, who = Atendente("AtdAntiquario"), Balcao("Antiquario")
    skin, rust, rosy = (250, 200, 164), lp.rgb(204, 98, 44), lp.rgb(236, 128, 104)
    bottle, mustard, gold, wine = lp.rgb(44, 70, 66), lp.rgb(226, 168, 62), lp.rgb(255, 200, 74), lp.rgb(146, 38, 58)
    # o cabelo de trás e as costeletas de algodão, uma nuvem de cada lado
    fringe(m, "HeadBigode", rust, (60, 66, 84, 108, 116), 40, 8, (64, 296), (0.0, 0.1, -0.02))
    for s in (-1, 1):
        curls(m, "HeadBigode", rust, (s * 0.72, HEAD_Y - 0.34, -0.2), 0.36, segments=6, rings=4, bump=0.1)
    # o olho direito normal, o esquerdo atrás do monóculo; e o olho ENORME, que só aparece quando ele acaba de limpar o vidro
    small, left = (0.25, 0.08, 0.19, 0.235), (-0.27, 0.08, 0.205, 0.25)
    on = {1: dome(*small, 0.16), -1: dome(*left, 0.14)}
    look(m, on[1], small, (0.22, 0.05, 0.095, 0.125), 0.16, 11)
    look(m, on[-1], left, (-0.235, 0.05, 0.1, 0.13), 0.14, 11)
    shut(m, skin, on, 0.26, 0.08, 0.2, 0.245, HAPPY)
    lens = face(-0.27, 0.08, 0.3)

    def glass(x, y, g=0.0):
        return Vector((x, HEAD_Y + y, lens.z - g))
    big = (-0.27, 0.08, 0.315, 0.325)
    over = dome(*big, 0.12, where=glass)
    patch(m, "HeadOlhao", near((255, 255, 255), 3), oval(*big, 12), 0.12, where=glass, rings=2, edge=0.0, middle=tuple(glass(-0.27, 0.08, -0.4)))
    patch(m, "HeadPupilao", near((44, 34, 50), 6), oval(-0.24, 0.04, 0.18, 0.2, 10), 0.03, where=over, rings=1, edge=0.02, middle=tuple(glass(-0.27, 0.08, -0.4)))
    around = [(lens, Vector((math.sin(a), math.cos(a), 0)), Vector((0, 0, -1))) for a in (2 * math.pi * k / 12 for k in range(12))]
    hem(m, "HeadAro", gold, around, [(0.34, -0.2), (0.4, 0.02), (0.31, 0.1)])
    # a corrente, do aro até a orelha
    ear = Vector((-0.86, HEAD_Y - 0.02, 0.02))
    a = lens + Vector((-0.38, -0.02, 0.02))
    m.sweep("HeadAro", gold, [a.lerp(ear, t) + Vector((-0.2 * math.sin(math.pi * t), -0.34 * math.sin(math.pi * t), 0)) for t in (0, 0.2, 0.45, 0.72, 1)], 0.034, segments=3)
    # as sobrancelhas de vassoura, uma delas lá no alto
    lock(m, "HeadBigode", rust, [face(0.07, 0.34, 0.12), face(0.3, 0.46, 0.17), face(0.56, 0.3, 0.12)], [0.07, 0.12, 0.03], 4)
    lock(m, "HeadBigode", rust, [face(-0.05, 0.4, 0.12), face(-0.3, 0.54, 0.17), face(-0.6, 0.42, 0.12)], [0.07, 0.12, 0.03], 4)
    # o narigão de batata e o bigodão que cai e enrola para cima
    nose = face(0, -0.1)
    m.sphere("HeadNariz", rosy, 0.23, (0, nose.y - 0.02, nose.z - 0.15), scale=(1.12, 0.92, 1.05), segments=8, rings=4)
    root = face(0, -0.3).z
    for s in (-1, 1):
        m.tube("HeadBigode", rust, [(s * x, HEAD_Y + y, root + z) for x, y, z in ((0.0, -0.29, -0.12), (0.25, -0.37, -0.2), (0.54, -0.54, -0.12), (0.84, -0.54, 0.0), (1.03, -0.36, 0.04), (0.98, -0.16, 0.03))],
               [0.12, 0.2, 0.19, 0.145, 0.1, 0.04], segments=6, cap_rings=1)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.55, 0.2, 0.02, 0.14, 6), 0.05, rings=1, edge=-0.01)
    # a cartola: amassada no meio, torta, com a fita e o remendo de mostarda, e a tampa aberta feito lata
    hat = lp.place((0.02, HEAD_Y + 0.52, 0.06), (5, 0, -8))
    ring(m, "HeadCartola", bottle, hat, [(0.7, -0.17), (1.17, -0.07), (0.72, 0.03)], 14)
    tall = Loft([(0.0, 0.74, 0.72), (0.22, 0.7, 0.68, 0.0, 0.0), (0.5, 0.6, 0.6, 0.06, 0.02), (0.78, 0.7, 0.68, 0.16, 0.03), (0.98, 0.76, 0.74, 0.2, 0.04)], 2.0)

    def crown(rows, grow=0.0, n=10):
        def shape(bm):
            grid = [[bm.verts.new(hat @ tall.point(360 * k / n, y, grow)) for k in range(n)] for y in rows]
            for p, q in zip(grid, grid[1:]):
                for k in range(n):
                    j = (k + 1) % n
                    bm.faces.new((p[k], p[j], q[j], q[k]))
        return shape
    middle = tuple(hat @ Vector((0.08, 0.5, 0)))
    add_open(m, "HeadCartola", bottle, crown((0.0, 0.22, 0.5, 0.78, 0.98)), middle=middle)
    add_open(m, "HeadRemendo", mustard, crown((0.03, 0.24), 0.03), middle=middle)
    patch(m, "HeadRemendo", mustard, [(-0.44, 0.42), (-0.1, 0.36), (-0.04, 0.7), (-0.4, 0.74)], 0.05, where=lambda x, y, g=0.0: hat @ tall.face(x, y, g), rings=1, edge=0.03, middle=middle)
    top = hat @ lp.place((0.2, 0.98, 0.04))
    flat(m, "HeadRatoMascara", INK, [top @ Vector((x, -0.06, z)) for x, z in oval(0, 0, 0.68, 0.66, 8)], top.to_3x3() @ UP)
    lidded = top @ lp.place((0, 0.0, 0.72), (62, 0, 0)) @ lp.place((0, 0, -0.74))  # a tampa, aberta para trás como a de uma lata
    for y, way in ((0.0, 1), (-0.05, -1)):
        flat(m, "HeadCartola", bottle, [lidded @ Vector((x, y, z)) for x, z in oval(0, 0, 0.77, 0.75, 10)], lidded.to_3x3() @ Vector((0, way, 0)))
    hat_rat(m, top @ lp.place((0.02, 0.24, -0.12), (4, -10, 8), (1.06, 1.06, 1.06)))
    # o roupão de veludo com a gola de xale mostarda
    t, body = who.tall, who.loft(VESTE)
    wrap(m, "TorsoRoupao", wine, body, lambda v: (4 + 40 * v ** 1.8, 356 - 40 * v ** 1.8), [y * t for y in (2.08, 2.5, 2.98, 3.24, 3.44)], 0.08, cols=9)
    for s in (-1, 1):
        pts = [body.point(s * (4 + 40 * v ** 1.8), (2.08 + 1.36 * v) * t, 0.1) for v in (0.04, 0.35, 0.68, 0.95)] + [Vector((s * 0.36 * who.wide, 3.62 * t, 0.12)), Vector((0, 3.66 * t, 0.36 * who.wide))]
        m.tube("TorsoGola", mustard, pts, [0.06, 0.13, 0.19, 0.2, 0.17, 0.15], segments=4, cap_rings=1)
    # a gravata-borboleta caída
    knot = body.face(0, 3.3 * t, 0.14)
    for s in (-1, 1):
        m.add("TorsoGola", mustard, lp.shape_lathe, lp.place(tuple(knot), (0, 0, s * -78)), profile=[(0.05, 0.0), (0.18, 0.3), (0, 0.36)], segments=4)
    # o espanador, de cabo torneado
    tool = held(who, 1)
    wood, teal = lp.rgb(120, 70, 46), lp.rgb(34, 142, 148)
    m.add("HandRCabo", wood, lp.shape_lathe, tool, profile=[(0, -0.62), (0.14, -0.5), (0.075, -0.3), (0.1, 0.56)], segments=6)
    ring(m, "HandRVirola", gold, tool, [(0.11, 0.48), (0.21, 0.6), (0.17, 0.76)], 7)
    for k in range(7):  # as penas: as de fora caem, as de dentro ficam em pé
        feather(m, "HandREspanador", teal, tool @ lp.place((0, 0.7, 0), (0, 360 / 7 * k, 0)) @ lp.place((0, 0, -0.07), (-14, 0, 0)), 1.1, 0.33, 0.8, 0.2)
    for k in range(5):
        feather(m, "HandRPena", mustard, tool @ lp.place((0, 0.74, 0), (0, 72 * k + 20, 0)) @ lp.place((0, 0, -0.03), (-3, 0, 0)), 1.34, 0.27, 0.34)
    fist(m, who, lp.rgb(*skin), 1, 1.66, 2)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Seu Troco
# ---------------------------------------------------------------------------

def bill(m, label, color, where, wide=0.5, tall=0.27, wave=0.06, cols=3):
    """Uma nota: um papel ondulado das duas faces, deitado no plano XY do quadro."""
    def shape(bm):
        xs = [-wide + 2 * wide * i / cols for i in range(cols + 1)]
        for d in (0.0, 0.025):
            rows = [[bm.verts.new(where @ Vector((x, y, wave * math.sin(3.0 * x / wide) + d))) for x in xs] for y in (-tall, tall)]
            for i in range(cols):
                q = (rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i])
                bm.faces.new(q[::-1] if d == 0 else q)
    tmp = lp.bmesh.new()
    shape(tmp)
    tmp.normal_update()
    data = lp.bpy.data.meshes.new("tmp")
    tmp.to_mesh(data)
    tmp.free()
    m.join(label, color, "", data)


def cambio():
    m, who = Atendente("AtdCambio"), Balcao("Cambio")
    skin, black, green, gold = (244, 196, 160), lp.rgb(58, 46, 56), lp.rgb(38, 158, 104), lp.rgb(255, 196, 62)
    rosy, red, paper = lp.rgb(238, 134, 110), lp.rgb(206, 52, 58), lp.rgb(150, 214, 158)
    # a coroa de cabelo de orelha a orelha e os quatro fios que atravessam a careca
    fringe(m, "HeadCabelo", black, (60, 64, 80, 106, 116), 58, 8, (70, 290), (0.0, 0.08, -0.02))
    for k, dz in enumerate((-0.34, -0.12, 0.1, 0.32)):  # cada fio dá a volta por cima da careca, de um lado ao outro
        path = []
        for a in (-68, -44, -18, 10, 38, 62):
            p = Vector((0.72 * math.sin(math.radians(a)), 0.8 * math.cos(math.radians(a)), dz + 0.03 * math.sin(a + k)))
            r = max(0.2, 1 - (dz / 0.68) ** 2) ** 0.4
            path.append(Vector((p.x * r * 1.03, HEAD_Y + p.y * r * 1.035, p.z)))
        m.sweep("HeadCabelo", black, path, 0.045, segments=3)
    for s in (-1, 1):  # as orelhas de abano
        m.sphere("HeadOrelha", near(skin, 4), 0.27, (s * 0.84, HEAD_Y - 0.04, 0.0), (0, s * -34, s * -8), (0.42, 1.2, 0.9), segments=7, rings=4)
    # a viseira de caixa: a tira e a aba verde
    ring(m, "HeadViseira", green, lp.place((0, HEAD_Y + 0.42, 0.0), (-6, 0, 0), (1.0, 1.0, 0.95)), [(0.72, -0.1), (0.78, 0.0), (0.72, 0.1)], 12)

    def peak(bm):
        cols, rows = 8, []
        for r, y, z in ((0.74, 0.44, 0.0), (1.02, 0.4, -0.16), (1.12, 0.33, -0.3)):
            rows.append([bm.verts.new((r * math.sin(t), HEAD_Y + y - 0.1 * math.sin(t) ** 2, z * math.cos(t) - r * 0.9 * math.cos(t))) for t in (math.radians(-74 + 148 * i / cols) for i in range(cols + 1))])
        low = [[bm.verts.new(v.co + Vector((0, -0.055, 0))) for v in row] for row in rows]
        for a, b in zip(rows, rows[1:]):
            for i in range(cols):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        for a, b in zip(low, low[1:]):
            for i in range(cols):
                bm.faces.new((b[i], b[i + 1], a[i + 1], a[i]))
        for i in range(cols):
            bm.faces.new((rows[2][i], rows[2][i + 1], low[2][i + 1], low[2][i]))
    m.add("HeadViseira", green, peak)
    # os óculos de fundo de garrafa: os olhos enormes e quase juntos
    on = eyes(m, 0.31, 0.02, 0.25, 0.27, 0.2, (0.05, 0.02, 0.1, 0.125), 12)
    shut(m, skin, on, 0.31, 0.02, 0.25, 0.27, HAPPY)
    for s in (-1, 1):
        lens = face(s * 0.31, 0.02, 0.17)
        turn = Vector((s * 0.16, 0, -1)).normalized()
        side = turn.cross(UP).normalized()
        path = [(lens, (side * math.sin(a) + UP * math.cos(a)), turn) for a in (2 * math.pi * k / 12 for k in range(12))]
        hem(m, "HeadOculos", INK, path, [(0.265, -0.12), (0.325, 0.0), (0.262, 0.08)])
        m.tube("HeadOculos", INK, [lens + side * (-s if side.x > 0 else s) * 0.0 + Vector((s * 0.33, 0.03, 0.06)), Vector((s * 0.76, HEAD_Y + 0.07, 0.0))], [0.045, 0.045], segments=4)
    m.sweep("HeadOculos", INK, [face(-0.05, 0.08, 0.2), face(0, 0.12, 0.24), face(0.05, 0.08, 0.2)], 0.05, segments=4)
    # as sobrancelhas preocupadas, o nariz comprido e pontudo, o bigodinho e a boca torta
    for s in (-1, 1):
        lock(m, "HeadCabelo", black, [face(s * 0.14, 0.4, 0.2), face(s * 0.32, 0.4, 0.22), face(s * 0.5, 0.31, 0.16)], [0.05, 0.065, 0.03], 4)
    nose = face(0, -0.1)
    m.tube("HeadNariz", rosy, [nose + Vector(p) for p in ((0, 0.12, 0.1), (0, 0.0, -0.14), (0, -0.1, -0.4), (0, -0.13, -0.56))], [0.09, 0.13, 0.13, 0.06], segments=7, cap_rings=1)
    for s in (-1, 1):
        m.tube("HeadCabelo", black, [face(s * 0.02, -0.33, 0.05), face(s * 0.2, -0.37, 0.08), face(s * 0.36, -0.31, 0.04)], [0.06, 0.075, 0.02], segments=4, cap_rings=1)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.52, 0.2, 0.05, 0.13, 7), 0.045, rings=1, edge=-0.01)
    patch(m, "HeadDente", gold, [(-0.13, -0.49), (-0.03, -0.505), (-0.03, -0.59), (-0.12, -0.585)], 0.07, rings=1, edge=0.05)
    # o colete verde, a gravata comprida com a moeda e o bolso trancado
    t, body = who.tall, who.loft(VESTE)
    wrap(m, "TorsoColete", lp.rgb(28, 96, 74), body, lambda v: (3 + 34 * v ** 2.2, 357 - 34 * v ** 2.2), [y * t for y in (2.1, 2.5, 2.98, 3.24, 3.42)], 0.1, cols=9)
    knot = body.face(0, 3.34 * t, 0.1)
    m.sphere("TorsoGravata", red, 0.14, tuple(knot), scale=(1.15, 0.9, 0.8), segments=6, rings=3)
    ends = [(0.1, 3.3), (0.17, 2.9), (0.25, 2.45), (0.25, 2.3), (0.0, 2.12)]
    patch(m, "TorsoGravata", red, [(w, y * t) for w, y in ends] + [(-w, y * t) for w, y in ends[-2::-1]], 0.15, where=body.face, rings=1, edge=0.09)
    coin = body.face(0, 2.5 * t, 0.15)
    m.add("TorsoMoeda", gold, lp.shape_lathe, lp.place(tuple(coin), (-90, 0, 0)), profile=[(0.2, 0), (0.19, 0.06), (0, 0.06)], segments=9)
    pocket = body.face(-0.42 * who.wide, 2.96 * t, 0.1)
    patch(m, "TorsoMoeda", gold, [(pocket.x - 0.2, pocket.y - 0.02), (pocket.x + 0.2, pocket.y - 0.04), (pocket.x + 0.2, pocket.y + 0.05), (pocket.x - 0.2, pocket.y + 0.07)], 0.13, where=body.face, rings=1, edge=0.07)
    lockpos = body.face(pocket.x, pocket.y - 0.2, 0.2)
    m.add("TorsoMoeda", gold, lp.shape_lathe, lp.place(tuple(lockpos), (-90, 0, 0)), profile=[(0.16, -0.05), (0.16, 0.05), (0, 0.09)], segments=7)
    m.add("TorsoGancho", lp.rgb(190, 200, 214), lp.shape_torus, lp.place(tuple(lockpos + Vector((0, 0.13, 0))), (90, 0, 0)), radius=0.085, tube=0.03, segments=8, tube_segments=3)
    # as ligas da manga
    for s, limb in ((-1, "ArmLLiga"), (1, "ArmRLiga")):
        mid = who.at(s * 0.905, 2.72, 0)
        ring(m, limb, red, lp.place(tuple(mid), (0, 0, s * 6)), [(0.31 * who.wide, -0.07), (0.35 * who.wide, 0.0), (0.31 * who.wide, 0.07)], 8)
    # o maço de notas na mão esquerda, com a cinta; e a nota que ele levanta
    tool = held(who, -1)
    pile = tool @ lp.place((0.06, 0.3, 0), (0, 0, 10))
    m.add("HandLMaco", paper, lp.shape_box, pile, size=(0.62, 1.1, 0.42), bevel=0.05)
    m.add("HandLCinta", gold, lp.shape_box, pile @ lp.place((0, -0.02, 0)), size=(0.66, 0.24, 0.46), bevel=0.04)
    for k, (dx, dz, turn) in enumerate(((0.02, -0.25, 8), (-0.05, 0.25, -7), (0.06, -0.3, -13))):
        bill(m, "HandLMaco", paper, pile @ lp.place((dx, 0.12 + 0.05 * k, dz), (0, 0, 90 + turn)), 0.6, 0.29, 0.05)
    bill(m, "HandLNota", near((150, 214, 158), 6), pile @ lp.place((0.12, 0.98, -0.2), (18, 0, 64)), 0.56, 0.29, 0.12, 4)
    fist(m, who, lp.rgb(*skin), -1, 1.66, 2)
    # o dedo de contar, em pé
    tip = who.at(0.99, 1.52, -0.14)
    m.tube("HandRDedo", lp.rgb(*skin), [tuple(tip + Vector((0, 0.06, 0.05))), tuple(tip + Vector((0, -0.28, -0.03)))], [0.1, 0.085], segments=6, cap_rings=1)
    return who.settle(m)


PEOPLE = {"AtdAntiquario": antiquario, "AtdCambio": cambio}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
