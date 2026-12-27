"""Os quatro atendentes das lojas grandes (Config.VendorLook.People), cada um com o modelo dele:

  VenQuiosque     Dona Nalva (grandona, a fruteira no chapéu de palha, o vestido de folha de bananeira, o coco e o abano)

O corpo é o do povo da rua (PedCorpo) e as contas são as dos ladrões (leia o cabeçalho do Ladroes.py): o que é de cada um é desenhado no tamanho FINAL dele
(Medida) e volta para o boneco padrão no fim. O que vai na mão é desenhado em pé, com o lugar da palma na origem (Mao): o lugar e o giro são os mesmos do
VendorClips. O estrado (rótulo Stand...) é a caixa em que ele sobe para passar do balcão: fica no chão, fora do corpo, em studs de verdade, de -RISE até 0.

Rodar: python3 avenida/art/blender/build_all.py AtendentesBarraca      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=barraca)"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Ladroes  # noqa: E402
import lowpoly as lp  # noqa: E402
from Ladroes import GOLD, INK, MOUTH, TEETH, UP, WHITE, Softer, cone, dome, hem, lid, on_head  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from Pedestres import BELLY, HEAD_Y, TORSO, Loft, add_open, around, face, fringe, limb_of, lock, oval, patch, shell, skull, smile  # noqa: E402

EACH_TRIS, EACH_PARTS = 1500, 22  # o que cada pessoa tem de dela, com o que segura
STAND_TRIS, STAND_COLORS, STAND_WIDE = 400, 3, 3.4  # o estrado, por fora dessa conta

# altura, largura e cabeça de cada um e quanto o estrado sobe: as do Config.VendorLook (o test_atendentes_barraca.py confere)
SIZES = {"Quiosque": (1.36, 1.5, 1.4)}
RISE = {"Quiosque": 1.8}

SOLO = re.compile(r"Head(Olho|Pupila|Pisca|PiscaRisco|Boca|Dente|Sobra)$")  # a tela mexe em cada um destes sozinho


class Medida(Ladroes.Medida):
    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Atendente(Softer):
    """O modelo de um atendente. alone = os rótulos que também não juntam com os outros da mesma cor (o que só aparece num momento: o Props da ficha)."""

    def __init__(self, who, alone=()):
        super().__init__("Ven" + who)
        self.limit, self.size, self.alone = EACH_TRIS + STAND_TRIS, Medida(who), set(alone)

    def join(self, label, color, material, mesh):
        stand = label.startswith("Stand")
        key = (lp.hexcolor(color), material, "Stand" if stand else limb_of(label), label if SOLO.match(label) or label in self.alone else "")
        group = self.groups.get(key)
        if group is None:
            group = {"label": label, "labels": set(), "color": color, "material": material, "bm": lp.bmesh.new()}
            self.groups[key] = group
        group["labels"].add(label)
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)

    def finish(self):
        """Volta para o boneco padrão, que é como o jogo recebe: a cabeça já está nele, e o estrado fica como está."""
        tall, wide = self.size.tall, self.size.wide
        for g in self.groups.values():
            if not g["label"].startswith(("Stand", "Head")):
                for v in g["bm"].verts:
                    v.co = Vector((v.co.x / wide, v.co.y / tall, v.co.z / wide))
        self.pivot()
        return self


def weight(m):
    """Os triângulos e as peças da pessoa e do estrado: ((triângulos, peças), (triângulos, peças))."""
    out = []
    for stand in (False, True):
        rows = [g for g in m.groups.values() if not g.get("exact") and g["label"].startswith("Stand") == stand]
        out.append((sum(len(f.verts) - 2 for g in rows for f in g["bm"].faces), len(rows)))
    return tuple(out)


def raw(m, label, color, builder, matrix=None):
    """Junta as faces viradas como foram escritas (anti-horário = a frente): serve para o pano fino que tem frente e avesso."""
    bm = lp.bmesh.new()
    builder(bm)
    if matrix is not None:
        lp.bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, "", mesh)


class Mao:
    """O que vai na mão (side 1 = a direita), desenhado em pé: a palma na origem. turn = o giro no boneco em pé, na ordem do Roblox (x, depois y, depois z)."""

    def __init__(self, m, side, turn, at=(1, 1.65, 0)):
        x, y, z = turn
        self.m, self.hand = m, "HandR" if side > 0 else "HandL"
        self.to = lp.place(tuple(m.size.at(side * at[0], at[1], at[2])), (x, 0, 0)) @ lp.place(rot=(0, y, 0)) @ lp.place(rot=(0, 0, z))

    def add(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), **kw):
        self.m.add(self.hand + label, color, shape, self.to @ lp.place(pos, rot), **kw)

    def tube(self, label, color, points, radii, segments=5):
        self.m.tube(self.hand + label, color, [self.to @ Vector(p) for p in points], radii, segments=segments, cap_rings=1)

    def open(self, label, color, builder, middle=(0, 0, 0)):
        def turned(bm):
            builder(bm)
            lp.bmesh.ops.transform(bm, matrix=self.to, verts=bm.verts)
        add_open(self.m, self.hand + label, color, turned, middle=tuple(self.to @ Vector(middle)))

    def raw(self, label, color, builder):
        raw(self.m, self.hand + label, color, builder, self.to)

    def patch(self, label, color, outline, lift, where, edge=0.0, middle=(0, 0, 0)):
        patch(self.m, self.hand + label, color, outline, lift, where=lambda x, y, g=0.0: self.to @ Vector(where(x, y, g)), rings=1, edge=edge, middle=tuple(self.to @ Vector(middle)))


# ---------------------------------------------------------------------------
# o que serve para mais de um
# ---------------------------------------------------------------------------

def brows(m, color, line, thick=0.06, grow=0.1, segments=4):
    """As sobrancelhas (HeadSobra): [(x, y)] da direita, ou {1: a direita, -1: a esquerda}."""
    for s in (1, -1):
        pts = line[s] if isinstance(line, dict) else line
        n = len(pts) - 1
        m.tube("HeadSobra", color, [face(s * x, y, grow) for x, y in pts], [thick * (0.5 + 0.5 * math.sin(math.pi * min(1.0, 0.2 + 0.8 * i / n))) for i in range(n + 1)], segments=segments, cap_rings=1)


def lashes(m, label, color, x, y, w, h, on, rows=((28, 0.13), (52, 0.14), (76, 0.1)), foot=0.035):
    """Os cílios de cima, para fora: rows = (o ângulo em volta do olho, o comprimento)."""
    side = 1 if x > 0 else -1
    for turn, long in rows:
        a = math.radians(turn)
        ux, uy = math.cos(a) * side, math.sin(a)
        root = (x + w * 1.0 * ux, y + h * 1.0 * uy)
        across = (-uy * foot, ux * foot)
        tip = face(root[0] + ux * long, root[1] + uy * long + 0.03, 0.15)
        cone(m, label, color, [face(root[0] + across[0], root[1] + across[1], 0.02), face(root[0] - ux * 0.02, root[1] - uy * 0.02, 0.09), face(root[0] - across[0], root[1] - across[1], 0.02)][::side], tip)


def leaf(m, label, color, path, widths, side, fold=0.35, both=False):
    """Uma folha comprida, com o vinco no meio: path = os pontos do meio dela, do pé à ponta; widths = a meia largura em cada um; side = para onde vai a largura
    (um vetor, ou um por ponto); fold = quanto o vinco sobe (partes da largura). both = com o avesso (um número: só o desses últimos trechos, o que vira para fora)."""
    pts = [Vector(p) for p in path]
    sides = [Vector(s) for s in side] if isinstance(side, (list, tuple)) and isinstance(side[0], (list, tuple, Vector)) else [Vector(side)] * len(pts)

    def rows():
        out = []
        for i, (p, w, s) in enumerate(zip(pts, widths, sides)):
            along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            s = (s - along * s.dot(along)).normalized()
            up = s.cross(along).normalized()
            out.append([p - s * w, p + up * fold * w, p + s * w] if w > 1e-6 else [p])
        return out

    def shape(bm, last):
        grid = [[bm.verts.new(q) for q in row] for row in rows()[-last - 1:]]
        for a, b in zip(grid, grid[1:]):
            if len(a) == 1:
                for j in range(2):
                    bm.faces.new((a[0], b[j], b[j + 1]))
            elif len(b) == 1:
                for j in range(2):
                    bm.faces.new((a[j + 1], a[j], b[0]))
            else:
                for j in range(2):
                    bm.faces.new((a[j + 1], a[j], b[j], b[j + 1]))

    def tell(flip):
        def turned(bm):
            shape(bm, both if flip and both is not True else len(pts) - 1)
            if flip:
                lp.bmesh.ops.reverse_faces(bm, faces=bm.faces)
        raw(m, label, color, turned)
    tell(False)
    if both:
        tell(True)


def pod(m, label, color, points, radii, segments=5):
    """Um tubo que pode acabar em bico (raio 0): a banana, a vagem, a ponta da trança."""
    pts = [Vector(p) for p in points]

    def shape(bm):
        rows, side = [], None
        for i, (p, r) in enumerate(zip(pts, radii)):
            along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = (side - along * side.dot(along)).normalized() if side else along.orthogonal().normalized()
            up = along.cross(side)
            rows.append([bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * r) for a in (2 * math.pi * k / segments for k in range(segments))] if r else [bm.verts.new(p)])
        for a, b in zip(rows, rows[1:]):
            for i in range(segments):
                j = (i + 1) % segments
                if len(a) == 1 and len(b) == 1:
                    break
                bm.faces.new((a[0], b[j], b[i]) if len(a) == 1 else (a[i], a[j], b[0]) if len(b) == 1 else (a[i], a[j], b[j], b[i]))
        for row, flip in ((rows[0], True), (rows[-1], False)):
            if len(row) > 1:
                bm.faces.new(row[::-1] if flip else row)
    m.add(label, color, shape)


# ---------------------------------------------------------------------------
# Dona Nalva, do Quiosque
# ---------------------------------------------------------------------------

COCO = (-90, 0, 30)  # o giro do coco na mão direita: a palma fica embaixo dele, do lado de fora (o COCO do VendorClips)
ABANO = (-135, 60, 0)  # e o do abano, na esquerda


def quiosque():
    m = Atendente("Quiosque")
    who = m.size
    skin, blush, hair = lp.rgb(150, 94, 62), lp.rgb(204, 104, 78), lp.rgb(58, 34, 30)
    straw, orange, yellow = lp.rgb(244, 202, 112), lp.rgb(255, 112, 44), lp.rgb(255, 208, 52)
    leafy, light = lp.rgb(40, 146, 66), lp.rgb(142, 204, 66)
    m.rounded = ("HeadBanana",)
    # o chapéu de palha empurrado para trás: a copa, a aba ondulada (uma auréola em volta da cabeça) e a fita
    line = (45, 54, 75, 93, 100)
    tilt = 31

    def straw_hat(bm):
        n = 15
        turns = [360 * k / n for k in range(n)]
        pole = bm.verts.new(skull(0, 0, 0.26))
        rows = [[bm.verts.new(skull(t, around(line, t) * v, g)) for t in turns] for v, g in ((0.42, 0.24), (0.76, 0.17), (1.0, 0.1))]
        lean = Matrix.Rotation(math.radians(tilt), 3, "X")
        for wide, up in ((0.66, 0.03), (0.66, -0.05), (-0.06, -0.08)):
            row = []
            for t in turns:
                p = skull(t, around(line, t), 0.1)
                a = math.radians(t)
                out = lean @ Vector((math.sin(a), 0, -math.cos(a)))
                k = wide / 0.66
                wave = 0.07 * math.cos(3 * a + 0.5) * max(0, k) ** 2
                row.append(bm.verts.new(p + out * wide + (lean @ UP) * (up + wave)))
            rows.append(row)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((pole, rows[0][i], rows[0][j]))
            for a, b in zip(rows, rows[1:]):
                bm.faces.new((a[i], b[i], b[j], a[j]))
    m.add("HeadPalha", straw, straw_hat)
    lean = Matrix.Rotation(math.radians(tilt), 3, "X")
    band = [(skull(t, around(line, t) - 7, 0.14), (skull(t, around(line, t), 1) - skull(t, around(line, t))).normalized(), lean @ UP) for t in (30 * k for k in range(12))]
    hem(m, "HeadFita", orange, band, [(0.03, -0.08), (0.02, 0.1)], middle=(0, HEAD_Y, 0))
    # a fruteira: o abacaxi em pé, as bananas e o caju
    base = skull(8, 24, 0.12)
    pine = lp.place(tuple(base + Vector((0.0, 0.12, -0.02))), (-6, 0, -5))
    rows = [(0.0, -0.3), (0.24, -0.22), (0.31, -0.02), (0.31, 0.2), (0.24, 0.4), (0.0, 0.5)]

    def scales(bm):  # a casca do abacaxi: os cantos sobem e descem, em losango
        n = 8
        rings = [[bm.verts.new((r * (1.06 if (i + j) % 2 else 0.92) * math.cos(2 * math.pi * i / n), y, r * (1.06 if (i + j) % 2 else 0.92) * math.sin(2 * math.pi * i / n))) for i in range(n)] if r else [bm.verts.new((0, y, 0))] for j, (r, y) in enumerate(rows)]
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                k = (i + 1) % n
                if len(a) == 1:
                    bm.faces.new((a[0], b[i], b[k]))
                elif len(b) == 1:
                    bm.faces.new((a[i], b[0], a[k]))
                else:
                    bm.faces.new((a[i], b[i], b[k], a[k]))
    m.add("HeadBanana", yellow, scales, pine)
    for k in range(5):  # a coroa dele
        a = 2 * math.pi * k / 5 + 0.3
        d = Vector((math.cos(a), 0, math.sin(a)))
        foot = pine @ (Vector((0, 0.42, 0)) + d * 0.09)
        s = Vector((-d.z, 0, d.x)) * 0.1
        cone(m, "HeadFolha", leafy, [foot + s, foot + d * 0.05, foot - s, foot - d * 0.05][::-1], pine @ (Vector((0, 0.86 if k % 2 else 0.74, 0)) + d * 0.3))
    for turn, k in ((34, 0), (52, 1), (70, 2)):  # a penca, do lado direito dela
        p = skull(turn, 34 + 3 * k, 0.12)
        out = Vector((p.x, 0, p.z)).normalized()
        pod(m, "HeadBanana", yellow, [p + UP * 0.34 - out * 0.1, p + UP * 0.2 + out * 0.12, p - UP * 0.04 + out * 0.23, p - UP * 0.24 + out * 0.16], [0, 0.12, 0.125, 0], 5)
    p = skull(-34, 32, 0.2)  # o caju, do outro, com a castanha para cima
    m.sphere("HeadFita", orange, 0.26, tuple(p), (0, 0, 24), scale=(0.9, 1.15, 0.9), segments=6, rings=4)
    m.tube("HeadCabelo", hair, [p + Vector((-0.2, 0.26, 0)), p + Vector((-0.1, 0.38, -0.02)), p + Vector((0.04, 0.34, -0.02))], [0.07, 0.11, 0.05], segments=4, cap_rings=0)
    for turn, down, long, side in ((-64, 38, 0.6, -1), (-12, 40, 0.42, -1), (88, 40, 0.5, 1)):  # as folhas, embaixo das frutas
        p, out = skull(turn, down, 0.13), (skull(turn, down, 1) - skull(turn, down)).normalized()
        along = (Vector((side * 0.9, 0.35, -0.1)) - out * 0.1).normalized()
        leaf(m, "HeadFolha", leafy, [p - out * 0.07, p + along * long * 0.45 + out * 0.12, p + along * long + out * 0.02], [0.08, 0.17, 0.0], out.cross(along), both=True)
    # o cabelo cacheado, curtinho, e os brincões de rodela de laranja
    fringe(m, "HeadCabelo", hair, (62, 74, 112, 126, 130), 50, 10, (54, 306), (0.02, 0.06, 0.0))
    for s in (-1, 1):
        for turn, down, r in ((66, 92, 0.16), (92, 114, 0.18)):
            m.sphere("HeadCabelo", hair, r, tuple(skull(s * turn, down, 0.06)), segments=5, rings=3)
        c = Vector((s * 0.86, HEAD_Y - 0.62, -0.14))
        m.cylinder("HeadFita", orange, 0.08, 0.26, tuple(c), (0, -s * 12, 0), axis="Z", segments=9)
        m.sweep("HeadPalha", straw, [skull(s * 86, 96, 0.02), c + UP * 0.22], 0.03, segments=3, caps=False)

        def slices(bm, c=c, s=s):  # os gomos
            for k in range(6):
                a, b = (2 * math.pi * (k + e) / 6 for e in (0.12, 0.88))
                v = [bm.verts.new(lp.place(tuple(c), (0, -s * 12, 0)) @ Vector((r * math.cos(t), r * math.sin(t), -0.052))) for r, t in ((0.05, (a + b) / 2), (0.21, a), (0.21, b))]
                bm.faces.new(v[::-1])
        raw(m, "HeadPalha", straw, slices)
    # a cara: o olhão com a pálpebra verde e os cílios, a bochecha e a gargalhada
    x, y, w, h = 0.25, 0.07, 0.21, 0.25
    for s in (-1, 1):
        on = Ladroes.eye(m, s * x, y, w, h, 0.17, (s * 0.215, 0.05, 0.1, 0.125), n=11)
        lid(m, "HeadFolha", leafy, s * x, y, w, h, on, 0.58, slant=0.05, n=7)
        lashes(m, "HeadCabelo", hair, s * x, y, w, h, on, ((16, 0.11), (42, 0.11)))
        patch(m, "HeadBochecha", blush, oval(s * 0.49, -0.24, 0.14, 0.115, 8), 0.07)
    Ladroes.wink(m, skin, x, y, w, h, on)
    m.sphere("HeadBochecha", blush, 0.13, (0, HEAD_Y - 0.13, -0.72), scale=(1.2, 0.85, 0.85), segments=6, rings=4)
    brows(m, hair, [(0.13, 0.45), (0.25, 0.525), (0.38, 0.52), (0.5, 0.42)], 0.05, segments=3)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.38, 0.29, 0.09, 0.2, 8), 0.03, rings=1, edge=-0.01)
    for s in (-1, 1):  # a janelinha entre os dentes da frente
        patch(m, "HeadDente", TEETH, [(s * 0.02, -0.372), (s * 0.13, -0.355), (s * 0.23, -0.318), (s * 0.19, -0.41), (s * 0.12, -0.45), (s * 0.02, -0.465)], 0.055, rings=1, edge=0.03)
    # o vestido de folha de bananeira: uma folha enrolada no corpo, com a beirada em pontas viradas para fora, e as claras por cima
    body = who.loft(BELLY)

    def wrap(bm):
        n = 14
        rows = [[bm.verts.new(body.point(360 * i / n, y + (tip if i % 2 else 0), g + (0.16 if tip and i % 2 else 0))) for i in range(n)] for y, g, tip in ((2.7, 0.1, 0), (3.06, 0.11, 0), (3.46, 0.11, 0), (3.84, 0.1, 0.34))]
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
    add_open(m, "TorsoFolha", leafy, wrap, middle=(0, 3.3, 0))
    for turn, high, long in ((108, 4.0, 0.48), (-108, 4.0, 0.48), (54, 4.02, 0.48), (-54, 4.02, 0.48), (0, 4.0, 0.5)):
        path = [body.point(turn, y, g) for y, g in ((2.74, 0.13), (3.08, 0.15), (3.46, 0.15), (high, 0.34))]
        leaf(m, "TorsoNervura", light, path, [0.22, 0.88 * long, long, 0.0], [body.point(turn + 8, y) - body.point(turn - 8, y) for y in (2.74, 3.08, 3.46, 3.8)], -0.14, both=1)
    # as mangas: três folhas em cada ombro
    for s in (-1, 1):
        top = who.at(s * 0.78, 3.24, 0)
        for turn, long, drop in ((-52, 0.86, 0.42), (0, 1.02, 0.4), (52, 0.86, 0.42)):
            a = math.radians(turn)
            d = Vector((s * math.cos(a), 0, math.sin(a)))
            leaf(m, "ArmRFolha" if s > 0 else "ArmLFolha", leafy, [top - d * 0.1, top + d * long * 0.5 + UP * 0.1, top + d * long - UP * drop], [0.2, 0.34, 0.0], Vector((-d.z, 0, d.x)) * s, 0.3, both=True)
    # a saia
    skirt = Loft([(1.3, 1.36, 1.24, 0, -0.06), (2.1, 1.2, 1.08, 0, -0.1), (2.86, 0.98, 0.86, 0, -0.08)], 2.2)

    def petals(bm):
        n = 14
        rows = [[bm.verts.new(skirt.point(360 * i / n, y + (0.28 if lower and i % 2 else 0), 0.05 if i % 2 else -0.03 if lower else -0.08)) for i in range(n)] for y, lower in ((1.3, True), (2.86, False))]
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
    add_open(m, "HipFolha", leafy, petals, middle=(0, 2.1, 0))
    # o coco verde, aberto em cima, com o canudo que dobra e o guarda-solzinho
    coco = Mao(m, 1, COCO)
    c = Vector((-0.66, 0.38, 0))
    coco.add("Coco", lp.rgb(120, 196, 60), lp.shape_lathe, tuple(c), profile=[(0.0, -0.72), (0.36, -0.58), (0.61, -0.14), (0.58, 0.28), (0.4, 0.54)], segments=10)
    coco.add("Polpa", lp.rgb(255, 250, 226), lp.shape_lathe, tuple(c), profile=[(0.42, 0.5), (0.35, 0.61), (0.0, 0.57)], segments=10)
    pink = lp.rgb(255, 84, 150)
    a = math.radians(-15)  # o canudo sai para o lado da boca dela
    d = Vector((math.sin(a), 0, math.cos(a)))
    coco.tube("Canudo", pink, [c + d * 0.05 + UP * 0.4, c + d * 0.16 + UP * 0.98, c + d * 0.26 + UP * 1.1, c + d * 0.62 + UP * 1.16], [0.055, 0.055, 0.06, 0.05], 4)
    out = Vector((d.z, 0, -d.x))  # o guarda-sol fica do lado, para não tapar a boca dela
    stick = c + out * 0.2 + UP * 0.52
    coco.tube("Canudo", pink, [stick, stick + out * 0.24 + UP * 0.6], [0.025, 0.025], 3)
    coco.add("Canudo", pink, lp.shape_lathe, tuple(stick + out * 0.19 + UP * 0.44), (0, 0, -22), profile=[(0.0, 0.05), (0.42, 0.0), (0.0, 0.22)], segments=8)
    # o abano: uma folha de palmeira aparada, toda sanfonada
    fan, palm = Mao(m, -1, ABANO), lp.rgb(240, 172, 82)

    def pleats(bm):
        n = 14
        rim = [Vector(((1.04 if i % 2 else 0.95) * math.sin(math.radians(a)), 0.98 + (0.98 if i % 2 else 0.9) * math.cos(math.radians(a)), 0.085 * (1 if i % 2 else -1))) for i in range(n + 1) for a in [-128 + 256 * i / n]]
        for back in (False, True):
            foot, row = bm.verts.new((0, 0.3, 0)), [bm.verts.new(p) for p in rim]
            for a, b in zip(row, row[1:]):
                bm.faces.new((foot, b, a) if back else (foot, a, b))
    fan.raw("Abano", palm, pleats)
    fan.tube("Abano", palm, [(0, -0.36, 0), (0, 0.6, 0)], [0.1, 0.075], 5)
    # o estrado: a caixa de isopor com gelo
    foam, ice = lp.rgb(250, 252, 255), lp.rgb(150, 224, 248)
    m.box("StandIsopor", foam, (3.0, 1.4, 2.4), (0, -1.1, 0), bevel=0.14)
    m.box("StandIsopor", foam, (3.3, 0.4, 2.7), (0, -0.2, 0), bevel=0.12)
    m.box("StandFita", orange, (3.06, 0.24, 2.46), (0, -1.0, 0), bevel=0.02)
    for x, y, z, k, turn in ((1.3, -0.52, -1.3, 0.34, 20), (0.86, -0.56, -1.36, 0.3, 50), (1.42, -1.55, -1.22, 0.36, 35), (1.1, -1.6, -1.48, 0.3, 10), (-1.0, -0.54, -1.34, 0.32, 65)):
        m.box("StandGelo", ice, (k, k, k), (x, y, z), (turn, turn * 1.7, 12), bevel=0.05)
    return m.finish()


def build():
    return [quiosque()]


if __name__ == "__main__":
    lp.run(build)
