"""Os quatro atendentes das lojas grandes (Config.VendorLook.People), cada um com o modelo dele:

  VenQuiosque     Dona Nalva (grandona, a fruteira no chapéu de palha, o vestido de folha de bananeira, o coco e o abano)
  VenPosto        Rosinha (o balcão é um jipe e ela dirige: a trança em pé de vento, o boné rosa, a língua de fora de tão concentrada, a luva comprida)
  VenEletronicos  Wellington (o topete descolorido em onda, a gravata curta demais e três celulares: um em cada mão e o outro preso no ombro)
  VenJoalheria    Monsieur Quilate (a cabeça servida na gola de tufos, o topete de croassã, o monóculo, o bigode de arame e o diamante na bandeja de prata)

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
from Ladroes import GOLD, INK, MOUTH, TEETH, UP, WHITE, Softer, cone, dome, hem, on_head  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from Pedestres import BELLY, HEAD_Y, HIPS, TORSO, Loft, add_open, around, face, fringe, limb_of, lock, oval, patch, shape_patch, shell, skull, smile  # noqa: E402

EACH_TRIS, EACH_PARTS = 1500, 22  # o que cada pessoa tem de dela, com o que segura
STAND_TRIS, STAND_COLORS, STAND_WIDE = 400, 3, 3.4  # o estrado, por fora dessa conta

# altura, largura e cabeça de cada um e quanto o estrado sobe: as do Config.VendorLook (o test_atendentes_barraca.py confere)
SIZES = {"Quiosque": (1.36, 1.5, 1.4), "Posto": (1.5, 1.4, 1.4), "Eletronicos": (1.5, 1.32, 1.4), "Joalheria": (1.44, 1.16, 1.3)}
RISE = {"Quiosque": 1.8, "Posto": 3.4, "Eletronicos": 2.8}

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


def eyelid(m, label, color, x, y, w, h, lift, cut, slant=0.02, n=11, up=0.012):
    """A pálpebra, da linha `cut` do olho para cima (1 = o alto), caída `slant` para fora. São as mesmas faces do branco, um tiquinho por cima: quando a tela
    arregala o olho no susto, o branco cresce e cobre a pálpebra inteira. (A casca solta do Ladroes.lid ficava furada no meio do branco.)"""
    side, middle = 1 if x > 0 else -1, Vector(face(x, y, -0.3))

    def shape(bm):
        shape_patch(bm, oval(x, y, w, h, n), face, lift, rings=2, edge=0.02)
        for k, v in enumerate(list(bm.verts)):
            if k > n:  # a volta de fora encosta na pele
                v.co = face(x + (v.co.x - x) * 1.12, y + (v.co.y - HEAD_Y - y) * 1.12, -0.01)
            else:
                v.co += (v.co - middle).normalized() * up
        line = Vector((slant * side, w * math.cos(math.asin(cut)), 0))
        lp.bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, HEAD_Y + y + cut * h, 0), plane_no=line, clear_inner=True)
    add_open(m, label, color, shape, middle=tuple(middle))


def eyeball(m, label, color, box, pupil, cut, slant=0.02, lift=0.17, heavy=0.0):
    """Um olho: o branco boleado, a pupila com o brilho e a pálpebra. box = (x, y, meia largura, meia altura), e pupil igual. heavy = a pálpebra pesada, essa
    grossura por cima do olho e até a sobrancelha: o olho arregala por baixo dela. Devolve a superfície dele."""
    x, y, w, h = box
    px, py, pw, ph = pupil
    patch(m, "HeadOlho", Ladroes.EYE, oval(x, y, w, h, 11), lift, rings=2, edge=0.02)
    on = dome(x, y, w, h, lift)
    middle = tuple(on(x, y, -0.3))
    patch(m, "HeadPupila", Ladroes.PUPIL, oval(px, py, pw, ph, 9), 0.03, where=on, rings=1, edge=0.014, middle=middle)
    patch(m, "HeadOlho", Ladroes.EYE, oval(px - pw * 0.36, py + ph * 0.36, pw * 0.34, ph * 0.34, 5), 0.046, where=on, rings=1, edge=0.036, middle=middle)
    eyelid(m, label, color, x, y, w, h * (1.27 if heavy else 1), lift + heavy, cut / (1.27 if heavy else 1), slant)
    return on


def eyes(m, skin, label, color, box, pupil, cut, slant=0.02, lift=0.17):
    """Os dois olhos iguais, dados pelo da direita, e o olho fechado dele. Devolve a superfície de cada um, para os cílios."""
    out = {s: eyeball(m, label, color, (s * box[0], *box[1:]), (s * pupil[0], *pupil[1:]), cut, slant, lift) for s in (-1, 1)}
    Ladroes.wink(m, skin, *box, out[1])
    return out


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


def fingers(m, label, color, side, rows=(-0.17, 0.0, 0.17), thick=0.1, curl=1.0, segments=4):
    """Os dedos fechados por cima da mão do corpo de todos: nascem nas costas dela, dão a volta por baixo e param na palma (curl = até onde)."""
    who = m.size
    c = who.at(side * 0.99, 1.65, 0)
    a, b, d = 0.185 * who.wide, 0.27 * who.tall, 0.215 * who.wide
    for i, z in enumerate(rows):
        long = 1.0 if abs(z) < 0.1 else 0.93
        pts = [(0.62, 0.05), (0.8, -0.55), (0.1, -1.0), (0.1 - 0.95 * curl, -0.62)]
        m.tube(("HandR" if side > 0 else "HandL") + label, color, [c + Vector((side * x * a, y * b * long, z / 0.215 * d * 0.86)) for x, y in pts], [thick * 0.8, thick, thick * 1.08, thick * 0.9], segments=segments, cap_rings=1)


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
    on = eyes(m, skin, "HeadFolha", leafy, (x, y, w, h), (0.215, 0.05, 0.1, 0.125), 0.58, 0.03)
    for s in (-1, 1):
        lashes(m, "HeadCabelo", hair, s * x, y, w, h, on[s], ((16, 0.11), (42, 0.11)))
        patch(m, "HeadBochecha", blush, oval(s * 0.49, -0.24, 0.14, 0.115, 8), 0.07)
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


# ---------------------------------------------------------------------------
# Rosinha, do Posto
# ---------------------------------------------------------------------------

def visor(m, label, color, line, length, tilt, grow=0.12, turn=0, span=58, sag=0.2, cols=8, thick=0.07):
    """A aba de um boné empurrado para trás: sai da beirada dele (line, a do shell) subindo `tilt` graus, e cai nos lados."""
    def shape(bm):
        a, c, s = math.radians(turn), math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        ahead, over = Vector((math.sin(a) * c, s, -math.cos(a) * c)), Vector((-math.sin(a) * s, c, math.cos(a) * s))
        rows = [[], [], [], []]
        for i in range(cols + 1):
            u = 2 * i / cols - 1
            base = skull(turn + span * u, around(line, turn + span * u) - 2, grow - 0.04)
            tip = base + ahead * (length * max(0.0, 1 - abs(u) ** 2.6) + 0.02) - over * sag * u * u
            for row, p in zip(rows, (base, tip, tip - over * thick, base - over * thick)):
                row.append(bm.verts.new(p))
        for a_, b_ in zip(rows, rows[1:] + rows[:1]):
            for i in range(cols):
                bm.faces.new((a_[i], a_[i + 1], b_[i + 1], b_[i]))
        for i in (0, cols):
            bm.faces.new([row[i] for row in rows])
    m.add(label, color, shape)


def posto():
    m = Atendente("Posto")
    who = m.size
    skin, spot, hair = lp.rgb(255, 208, 172), lp.rgb(232, 138, 100), lp.rgb(236, 108, 36)
    pink, white, teal = lp.rgb(255, 74, 146), lp.rgb(255, 252, 244), lp.rgb(36, 186, 194)
    cream, yellow, grease = lp.rgb(255, 240, 210), lp.rgb(255, 204, 48), lp.rgb(112, 84, 84)
    m.rounded = ("HeadCabelo", "TorsoGola")
    # o boné de caminhoneira, empurrado para trás: a tela rosa, a frente branca em pé com a flor e a aba para o alto
    line = (44, 54, 80, 98, 106)
    grows = (0.2, 0.17, 0.12, 0.1, 0.1)

    def cap(turn, v, g=0.0):
        t, tall = turn % 360, 0.1 * max(0.0, math.cos(math.radians(turn))) ** 2 * math.sin(math.pi * min(1, v * 1.15))
        return skull(t, around(line, t) * v, around(grows, t) + 0.1 * (1 - v) ** 1.5 + tall + g)

    def crown(front):  # as duas cores dividem a mesma casca: a frente são os gomos do meio, da segunda fileira para baixo
        def shape(bm):
            n, rows = 14, 4
            at = {}

            def v(i, k):
                key = (i, k % n if i else 0)
                if key not in at:
                    turn = 360 * key[1] / n
                    at[key] = bm.verts.new(cap(turn, i / rows) if i <= rows else skull(turn, around(line, turn) + 3, -0.05))
                return at[key]
            for k in range(n):
                for i in range(rows + 1):
                    if front == (i >= 1 and k in (0, 1, n - 2, n - 1)):
                        bm.faces.new((v(0, 0), v(1, k), v(1, k + 1)) if i == 0 else (v(i, k), v(i + 1, k), v(i + 1, k + 1), v(i, k + 1)))
        return shape
    add_open(m, "HeadBone", pink, crown(False), middle=(0, HEAD_Y, 0))
    add_open(m, "HeadFrente", white, crown(True), middle=(0, HEAD_Y, 0))

    def badge(x, y, g=0.0):
        return cap(x * 62, 0.73 - y * 0.86, g + 0.02)
    petals = [(r * math.sin(a), 0.92 * r * math.cos(a)) for k in range(15) for a in [2 * math.pi * k / 15] for r in [0.2 if k % 3 else 0.13]]
    patch(m, "HeadBone", pink, petals, 0.04, where=badge, rings=1, edge=0.012, middle=(0, HEAD_Y, 0))
    patch(m, "HeadAba", teal, oval(0, 0, 0.07, 0.07, 7), 0.075, where=badge, rings=1, edge=0.04, middle=(0, HEAD_Y, 0))
    m.sphere("HeadAba", teal, 0.075, tuple(skull(0, 0, 0.3)), segments=5, rings=3)
    visor(m, "HeadAba", teal, line, 0.56, 24)
    # o cabelo: atrás, a franja penteada para o lado e a trança grossa, em pé de vento, com o laço
    fringe(m, "HeadCabelo", hair, (62, 78, 120, 140, 145), 56, 10, (56, 304), (-0.02, 0.0, 0.075, 0.025))
    lock(m, "HeadCabelo", hair, [skull(34, 44, 0.0), skull(8, 49, 0.06), skull(-22, 54, 0.07), skull(-50, 72, 0.03)], [0.08, 0.14, 0.14, 0.05], 5)
    lock(m, "HeadCabelo", hair, [skull(28, 43, 0.0), skull(46, 54, 0.06), skull(60, 74, 0.04)], [0.08, 0.13, 0.05], 5)
    path = [Vector(p) for p in ((0.7, 4.06, 0.3), (1.0, 3.9, 0.26), (1.27, 3.9, 0.2), (1.48, 4.06, 0.12), (1.6, 4.3, 0.06))]
    for i, p in enumerate(path):
        along = (path[min(i + 1, 4)] - path[max(i - 1, 0)]).normalized()
        turn = math.degrees(math.atan2(along.y, along.x))
        r = (0.23, 0.235, 0.22, 0.2, 0.165)[i]
        m.sphere("HeadCabelo", hair, r, tuple(p), (0, 0, turn + (38 if i % 2 else -38)), scale=(0.84, 1.28, 1.0), segments=6, rings=4)
    tie = Vector((1.64, 4.48, 0.03))
    m.tube("HeadCabelo", hair, [tie, tie + Vector((0.02, 0.2, 0)), tie + Vector((-0.1, 0.42, 0))], [0.07, 0.15, 0.02], segments=5, cap_rings=1)
    for s in (-1, 1):
        cone(m, "HeadBone", pink, [tie + Vector((s * 0.34 + 0.02, 0.17, -0.02)), tie + Vector((s * 0.36, 0.0, -0.14)), tie + Vector((s * 0.34 - 0.02, -0.15, -0.02)), tie + Vector((s * 0.34, 0.0, 0.12))][::-s], tie - Vector((s * 0.04, 0, 0.02)))
    m.sphere("HeadBone", pink, 0.11, tuple(tie), segments=5, rings=3)
    # a cara: o olhão atento, a sarda, a mancha de graxa e a língua de fora
    x, y, w, h = 0.255, 0.06, 0.22, 0.25
    eyes(m, skin, "HeadSarda", spot, (x, y, w, h), (0.225, 0.045, 0.105, 0.13), 0.64)
    for s in (-1, 1):
        for u, v in ((0.36, -0.21), (0.47, -0.17), (0.45, -0.28))[: 3 if s > 0 else 1]:
            patch(m, "HeadSarda", spot, oval(s * u, v, 0.032, 0.032, 5), 0.02, rings=1, edge=0.006)
    m.sphere("HeadSarda", spot, 0.12, (0, HEAD_Y - 0.13, -0.73), scale=(1.1, 0.85, 0.85), segments=6, rings=3)
    brows(m, lp.rgb(190, 76, 24), {1: [(0.11, 0.4), (0.24, 0.48), (0.37, 0.48), (0.5, 0.39)], -1: [(0.08, 0.34), (0.23, 0.39), (0.37, 0.39), (0.5, 0.32)]}, 0.055, 0.085, 3)
    patch(m, "HeadBoca", MOUTH, smile(0.02, -0.38, 0.25, 0.08, 0.16, 8), 0.03, rings=1, edge=-0.01)
    patch(m, "HeadDente", TEETH, [(-0.18, -0.325), (-0.08, -0.362), (0.04, -0.37), (0.16, -0.348), (0.13, -0.43), (0.03, -0.45), (-0.08, -0.44)], 0.055, rings=1, edge=0.03)
    tip = face(0.2, -0.43, 0.05)
    m.sphere("HeadBone", pink, 0.1, tuple(tip), (12, 0, 24), scale=(0.95, 1.35, 0.7), segments=6, rings=4)
    for x, y, long in ((-0.52, -0.17, 0.14), (-0.5, -0.29, 0.11)):  # dois riscos de graxa: passou os dedos
        patch(m, "HeadGraxa", grease, oval(x, y, long, 0.042, 8, tilt=-24), 0.016, rings=1, edge=0.004)
    # a jaqueta jeans com gola de pelo
    ring = []
    for k in range(12):
        a = 2 * math.pi * k / 12
        c = math.cos(a)  # 1 = na frente
        ring.append((Vector((0.72 * math.sin(a), 4.98 - 0.22 * max(0, c) + 0.08 * max(0, -c), -0.64 * c)), 0.29 if k % 2 else 0.22))

    def wool(bm):
        rows = []
        for k, (p, r) in enumerate(ring):
            out = Vector((p.x, 0, p.z)).normalized()
            rows.append([bm.verts.new(p + (out * math.cos(b) + UP * math.sin(b)) * r) for b in (2 * math.pi * j / 5 for j in range(5))])
        for a, b in zip(rows, rows[1:] + rows[:1]):
            for j in range(5):
                bm.faces.new((a[j], a[(j + 1) % 5], b[(j + 1) % 5], b[j]))
    m.add("TorsoGola", cream, wool)
    chest = who.loft(TORSO)
    patch(m, "TorsoBlusa", pink, [(0.34, 4.6), (0.0, 4.5), (-0.34, 4.6), (-0.24, 4.0), (0.0, 3.42), (0.24, 4.0)][::-1], 0.03, where=lambda x, y, g=0.0: chest.face(x, y, g), rings=1, edge=0.015, middle=(0, 4.1, 0))

    def neck(bm):
        rows = [[bm.verts.new(chest.point(360 * i / 10, y, g)) for i in range(10)] for y, g in ((4.92, 0.0), (5.08, 0.05), (5.25, 0.05))]
        for a, b in zip(rows, rows[1:]):
            for i in range(10):
                bm.faces.new((a[i], a[(i + 1) % 10], b[(i + 1) % 10], b[i]))
    add_open(m, "TorsoBlusa", pink, neck, middle=(0, 4.6, 0))
    for s in (-1, 1):
        m.tube("TorsoGola", cream, [chest.face(s * 0.38, 4.6, 0.06), chest.face(s * 0.28, 4.1, 0.07), chest.face(s * 0.07, 3.5, 0.05)], [0.2, 0.22, 0.2], segments=5, cap_rings=1)
    # a luva comprida, de boca larga
    for s in (-1, 1):
        w0 = who.at(s * 0.97, 1.92, 0)
        m.lathe("ForeRLuva" if s > 0 else "ForeLLuva", yellow, [(0.0, -0.18), (0.24, -0.14), (0.26, 0.1), (0.4, 0.66), (0.34, 0.72), (0.0, 0.64)], tuple(w0), segments=8)
        fingers(m, "Luva", yellow, s)
    # o estrado: dois pneus empilhados, com a tábua em cima
    tyre, stripe_, wood = lp.rgb(52, 50, 60), lp.rgb(255, 252, 244), lp.rgb(222, 164, 96)
    for y0 in (-3.4, -1.72):
        m.lathe("StandPneu", tyre, [(0.0, y0), (1.3, y0), (1.65, y0 + 0.34), (1.65, y0 + 1.3), (1.3, y0 + 1.64), (0.0, y0 + 1.64)], (0, 0, 0), segments=12)
        ring_ = [(Vector((1.66 * math.sin(a), y0 + 0.82, 1.66 * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (math.pi * k / 6 for k in range(12))]
        hem(m, "StandRisca", stripe_, ring_, [(-0.03, -0.24), (0.03, -0.14), (0.03, 0.14), (-0.03, 0.24)], middle=(0, y0 + 0.82, 0))
    m.lathe("StandTabua", wood, [(0.0, -0.1), (1.24, -0.1), (1.24, 0.0), (0.0, 0.0)], (0, 0, 0), segments=12)
    return m.finish()


# ---------------------------------------------------------------------------
# Wellington, dos Eletrônicos
# ---------------------------------------------------------------------------

CELULAR = {1: (180, 90, 0), -1: (180, -90, 0)}  # o giro do celular em cada mão: o pé para o pulso, as costas na palma (o CELULAR_D e o CELULAR_E do VendorClips)
APARELHO = (0, 0.36, -0.33)  # o meio dele a partir da palma


def fan(outline, lift, edge):
    """Quanto um retalho de uma volta só (patch com rings=1) sobe em (x, y): do meio, `lift`, até a beirada, `edge`. Serve para pintar por cima dele."""
    cx, cy = (sum(p[i] for p in outline) / len(outline) for i in (0, 1))

    def high(x, y):
        dx, dy, far = x - cx, y - cy, 0.0
        for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
            ex, ey = bx - ax, by - ay
            cross = dx * ey - dy * ex
            if abs(cross) > 1e-9:  # o quanto (x, y) já andou do meio até este lado
                k = ((ax - cx) * ey - (ay - cy) * ex) / cross
                t = ((ax - cx) * dy - (ay - cy) * dx) / cross
                if k > 0 and -1e-6 <= t <= 1 + 1e-6:
                    far = max(far, 1 / k)
        return lift + (edge - lift) * min(1.0, far)
    return high


def soft_path(points, n):
    """n pontos por igual numa curva macia (Catmull-Rom) que passa pelos pontos dados."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    out = []
    for k in range(n):
        u = (len(p) - 3) * k / (n - 1)
        i = min(len(p) - 4, int(u))
        t, a, b, c, d = u - i, *p[i:i + 4]
        out.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return out


def spread(values, n):
    """Os mesmos valores, em n passos por igual."""
    out = []
    for k in range(n):
        u = (len(values) - 1) * k / (n - 1)
        i = min(len(values) - 2, int(u))
        out.append(values[i] + (values[i + 1] - values[i]) * (u - i))
    return out


def phone(m, to, labels, case, glow, k=1.0, mood=0, lens=-1):
    """Um celular em pé no lugar `to` (o meio dele na origem), com a tela para a frente (-z): a capa gordinha, com a câmera e a luz atrás, e a tela acesa com a
    carinha de quem está do outro lado da linha (mood 1 = contente, -1 = bravo, 0 = espantado). labels = o rótulo da capa e o da tela."""
    w, h, t = 0.36 * k, 0.62 * k, 0.085 * k

    def outline(grow):  # o retângulo de canto cortado, na ordem da volta
        a, b, c = w + grow, h + grow, 0.13 * k
        return [(a - c, -b), (a, c - b), (a, b - c), (a - c, b), (c - a, b), (-a, b - c), (-a, c - b), (c - a, -b)]

    def body(bm):
        rows = [[bm.verts.new((x, y, z)) for x, y in outline(g)] for g, z in ((-0.045 * k, -t), (0.0, 0.0), (-0.045 * k, t))]
        for a, b in zip(rows, rows[1:]):
            for i in range(8):
                j = (i + 1) % 8
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
    m.add(labels[0], case, body, to)

    def flat(label, color, points, z, back=False):
        def shape(bm):
            f = bm.faces.new([bm.verts.new((x, y, z)) for x, y in points])
            f.normal_update()
            if (f.normal.z > 0) != back:
                f.normal_flip()
        raw(m, label, color, shape, to)
    flat(labels[1], glow, outline(-0.085 * k), -t - 0.012 * k)
    on = -t - 0.028 * k
    for s in (-1, 1):
        flat(labels[0], case, oval(s * 0.115 * k, 0.12 * k, 0.045 * k, 0.085 * k, 6), on)
        if mood < 0:
            flat(labels[0], case, [(s * 0.05 * k, 0.21 * k), (s * 0.2 * k, 0.3 * k), (s * 0.2 * k, 0.24 * k), (s * 0.05 * k, 0.15 * k)], on)
    grin = smile(0, -0.16 * k, 0.17 * k, 0.05 * k, 0.12 * k, 4)
    flat(labels[0], case, grin if mood > 0 else [(x, -0.36 * k - y) for x, y in grin] if mood < 0 else oval(0, -0.2 * k, 0.1 * k, 0.13 * k, 7), on)
    m.add(labels[0], case, lp.shape_box, to @ lp.place((lens * 0.14 * k, h - 0.24 * k, t)), size=(0.3 * k, 0.24 * k, 0.07 * k))
    for x, r in ((0.2, 0.075), (0.06, 0.045)):
        flat(labels[1], glow, oval(lens * x * k, h - 0.24 * k, r * k, r * k, 7), t + 0.05 * k, True)


def eletronicos():
    m = Atendente("Eletronicos", alone=("HeadToque",))
    who = m.size
    skin, warm, dark, blond = lp.rgb(222, 160, 112), lp.rgb(182, 108, 74), lp.rgb(56, 36, 44), lp.rgb(255, 236, 150)
    white, teal, pink = lp.rgb(250, 248, 255), lp.rgb(20, 206, 204), lp.rgb(255, 64, 148)
    orange, lime, glow, ring_ = lp.rgb(255, 122, 40), lp.rgb(132, 216, 48), lp.rgb(226, 252, 255), lp.rgb(255, 232, 70)
    m.rounded = ("HeadTopete", "HandRDedo", "HandLDedo")
    # o cabelo: a raiz escura, raspada dos lados, e o topete descolorido, uma onda quebrando para a frente
    shell(m, "HeadCabelo", dark, (45, 60, 84, 112, 122), (0.03, 0.03, 0.03, 0.05, 0.05), segments=12, rows=3)

    def at(x, y, z):
        return Vector((x, HEAD_Y + y, z))
    for points, radii, n, k in (
            (((-0.28, 0.5, 0.34), (-0.36, 0.92, 0.12), (-0.2, 1.28, -0.2), (0.16, 1.4, -0.52), (0.52, 1.22, -0.76), (0.74, 1.12, -0.74), (0.86, 1.3, -0.62)), (0.26, 0.4, 0.43, 0.37, 0.27, 0.16, 0.02), 7, 8),
            (((-0.46, 0.5, 0.12), (-0.54, 0.76, -0.14), (-0.36, 0.94, -0.5), (0.0, 0.96, -0.82), (0.32, 0.82, -0.94), (0.5, 0.9, -0.92)), (0.2, 0.27, 0.29, 0.25, 0.15, 0.02), 7, 6),
            (((0.3, 0.5, 0.32), (0.3, 0.9, 0.08), (0.42, 1.04, -0.3), (0.72, 0.94, -0.56), (0.9, 1.08, -0.56)), (0.28, 0.38, 0.36, 0.19, 0.02), 6, 5)):
        lock(m, "HeadTopete", blond, soft_path([at(*p) for p in points], k), spread(radii, k), n)
    lock(m, "HeadTopete", blond, [skull(-10, 34, 0.02), skull(-20, 47, 0.11), skull(-32, 60, 0.1), skull(-24, 68, 0.06)], [0.1, 0.1, 0.075, 0.02], 5)
    # o fone de cabeça com o microfone
    m.sweep("HeadFone", teal, [skull(s * 90, v, 0.13) + Vector((0, 0, 0.1)) for s, v in ((-1, 84), (-1, 56), (-1, 28), (1, 0), (1, 28), (1, 56), (1, 84))], 0.085, segments=4, caps=False)
    for s in (-1, 1):
        c = at(s * 0.77, -0.06, 0.08)
        hem(m, "HeadCabelo", dark, [(c, Vector((0, math.sin(a), math.cos(a))), Vector((s, 0, 0))) for a in (math.pi * k / 4 for k in range(8))], [(0.27, -0.12), (0.28, 0.06)], middle=c)
        m.lathe("HeadFone", teal, [(0.3, 0.04), (0.31, 0.13), (0.2, 0.21), (0.0, 0.23)], tuple(c), (0, 0, -s * 90), segments=9)
    m.sweep("HeadFone", teal, [at(0.86, -0.2, -0.1), at(0.8, -0.5, -0.5), at(0.5, -0.6, -0.8), at(0.33, -0.56, -0.86)], 0.035, segments=3)
    m.sphere("HeadCabelo", dark, 0.1, tuple(at(0.3, -0.54, -0.86)), segments=6, rings=4)
    # a cara: o olhão ligado, a sobrancelha com o risquinho e o sorrisão de quem vai fechar a venda
    eyes(m, skin, "HeadPalpebra", warm, (0.255, 0.06, 0.22, 0.26), (0.225, 0.045, 0.1, 0.125), 0.6)
    brows(m, dark, {-1: [(0.1, 0.44), (0.23, 0.5), (0.37, 0.49), (0.52, 0.4)], 1: [(0.09, 0.47), (0.2, 0.55), (0.31, 0.57)]}, 0.055, 0.085, 3)
    m.tube("HeadSobra", dark, [face(x_, y_, 0.085) for x_, y_ in ((0.39, 0.55), (0.46, 0.51), (0.54, 0.42))], [0.05, 0.045, 0.02], segments=3, cap_rings=1)
    patch(m, "HeadBoca", MOUTH, smile(0.02, -0.36, 0.33, 0.1, 0.2, 8), 0.03, rings=1, edge=-0.01)
    patch(m, "HeadDente", TEETH, [(-0.25, -0.292), (-0.13, -0.336), (0.02, -0.35), (0.17, -0.336), (0.29, -0.292), (0.24, -0.4), (0.13, -0.45), (0.02, -0.465), (-0.09, -0.45), (-0.2, -0.4)], 0.055, rings=1, edge=0.03)
    patch(m, "HeadCabelo", dark, [(-0.09, -0.63), (0.02, -0.6), (0.13, -0.63), (0.09, -0.72), (0.02, -0.76), (-0.05, -0.72)], 0.04, rings=1, edge=-0.01)
    # o celular preso entre o ombro e a orelha, e os riscos de quando ele toca
    phone(m, lp.place((-1.0, HEAD_Y - 0.6, -0.16), (0, -140, 0)) @ lp.place(rot=(0, 0, 10)), ("HeadCelular", "HeadTela"), pink, glow, 0.74, 0)
    for turn, long in ((112, 0.36), (150, 0.46), (188, 0.36)):
        a = math.radians(turn)
        d = Vector((math.cos(a), math.sin(a), 0))
        c = at(-1.08, -0.42, -0.24) + d * 0.29
        s_ = Vector((-d.y, d.x, 0)) * 0.09
        cone(m, "HeadToque", ring_, [c + s_, c + Vector((0, 0, 0.06)), c - s_, c - Vector((0, 0, 0.06))], c + d * long)
    # a camisa social: o colarinho; e a gravata berrante, curta demais
    chest = who.loft(TORSO)

    def front(x, y, g=0.0):
        return chest.face(x, y, g)
    for s in (-1, 1):
        patch(m, "TorsoCamisa", white, [(s * 0.04, 4.96), (s * 0.42, 5.06), (s * 0.5, 4.74), (s * 0.26, 4.52)], 0.12, where=front, rings=1, edge=0.014, middle=(0, 4.1, 0))
    patch(m, "TorsoGravata", pink, [(0.17, 4.86), (-0.17, 4.86), (-0.11, 4.56), (0.11, 4.56)], 0.17, where=front, rings=1, edge=0.03, middle=(0, 4.1, 0))
    tie = [(0.1, 4.58), (-0.1, 4.58), (-0.36, 3.86), (0.0, 3.52), (0.36, 3.86)]
    patch(m, "TorsoGravata", pink, tie, 0.1, where=front, rings=1, edge=0.014, middle=(0, 4.1, 0))
    high = fan(tie, 0.1, 0.014)
    for x_, y_ in ((0.0, 4.36), (-0.12, 4.12), (0.12, 4.06), (0.0, 3.8), (0.23, 3.87), (-0.23, 3.87)):  # as bolinhas dela
        patch(m, "TorsoCamisa", white, oval(x_, y_, 0.056, 0.056, 6), 0.03, where=lambda x, y, g=0.0: front(x, y, high(x, y) + g), rings=1, edge=0.012, middle=(0, 4.1, 0))
    # os celulares das mãos: o indicador esticado nas costas, os outros dedos por cima da beirada
    for s, case, mood in ((1, orange, 1), (-1, lime, -1)):
        hand = Mao(m, s, CELULAR[s])
        phone(m, hand.to @ lp.place(APARELHO), (hand.hand + "Capa", hand.hand + "Tela"), case, glow, 1.0, mood, s)
        k = s  # de que lado fica o dedão (no quadro do celular em pé)
        m.tube(hand.hand + "Dedo", skin, [hand.to @ Vector(p) for p in ((-0.14 * k, 0.2, -0.06), (-0.15 * k, 0.62, -0.12), (-0.15 * k, 1.0, -0.12))], [0.12, 0.125, 0.115], segments=5, cap_rings=2)
        for y_ in (0.26, 0.02, -0.21):
            m.tube(hand.hand + "Dedo", skin, [hand.to @ Vector(p) for p in ((0.2 * k, y_ - 0.04, -0.06), (0.42 * k, y_, -0.27), (0.24 * k, y_ + 0.03, -0.45))], [0.11, 0.12, 0.105], segments=5, cap_rings=1)
    # o estrado: a televisão de tubo que ninguém quis comprar, com a tela para o lado de dentro da loja
    wood, tube_, knob = lp.rgb(158, 96, 58), lp.rgb(126, 206, 190), lp.rgb(255, 232, 190)
    up = RISE["Eletronicos"]
    m.box("StandCaixa", wood, (3.3, up - 0.3, 2.3), (0, -(up - 0.3) / 2, 0.45), bevel=0.2)
    m.box("StandCaixa", wood, (2.3, up - 0.9, 0.9), (0, -(up - 0.9) / 2 - 0.1, -1.0), bevel=0.2)
    for s in (-1, 1):
        for z in (-0.35, 1.2):
            m.lathe("StandBotao", knob, [(0.12, -up), (0.17, -up + 0.4)], (s * 1.2, 0, z), segments=6)
    back = lp.place((-0.38, -(up - 0.3) / 2, 1.6), (0, 180, 0))

    def bulge(grow, z, rows):  # a tela boleada e a moldura dela
        def shape(bm):
            pts = [(math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)) * (1.0 + grow), math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a)) * (0.88 + grow)) for a in (math.pi * k / 7 for k in range(14))]
            rings = [[bm.verts.new((x * k, y * k, -z_)) for x, y in pts] for k, z_ in rows]
            for a, b in zip(rings, rings[1:]):
                for i in range(14):
                    j = (i + 1) % 14
                    bm.faces.new((a[i], a[j], b[j], b[i]))
            if rows[-1][0] > 0.1:
                bm.faces.new(rings[-1])
        return shape
    m.add("StandBotao", knob, bulge(0.12, 0, ((1.0, -0.04), (1.0, 0.06), (0.88, 0.07), (0.86, -0.02))), back)
    m.add("StandTela", tube_, bulge(0.0, 0, ((0.99, 0.0), (0.7, 0.13), (0.3, 0.17))), back)
    for y_ in (0.55, 0.05):
        m.lathe("StandBotao", knob, [(0.2, 0.0), (0.17, 0.12), (0.0, 0.14)], tuple(back @ Vector((-1.6, y_, 0.0))), (90, 0, 0), segments=8)
    return m.finish()


# ---------------------------------------------------------------------------
# Monsieur Quilate, da Joalheria
# ---------------------------------------------------------------------------

BANDEJA = (0, 0, -90)  # o giro da bandeja na mão esquerda: a palma embaixo do meio dela (a BANDEJA do VendorClips)
TAMPA = (180, 0, 0)  # e o da mesma bandeja quando vai para cima da cabeça: emborcada, pega pela beirada (a TAMPA)
RAIO, FORA = 1.35, 0.25  # o tamanho dela, e quanto o meio passa da palma para o lado dos dedos


def pleats(m, label, color, at, inner, outer, n, wave, tilt=(0, 0, 0)):
    """A gola de tufos: um disco de pano dobrado em n gomos, gordos na beirada. inner e outer = (raio, altura); wave = a meia grossura do gomo em cada um."""
    def shape(bm):
        rows = [[bm.verts.new((r * math.sin(math.pi * k / n), y + up * (0.025 if k % 2 else w), -r * math.cos(math.pi * k / n))) for k in range(2 * n)]
                for r, y, w, up in ((*inner, wave[0], -1), (*outer, wave[1], -1), (*outer, wave[1], 1), (*inner, wave[0], 1))]
        for a, b in zip(rows, rows[1:]):
            for k in range(2 * n):
                j = (k + 1) % (2 * n)
                bm.faces.new((a[k], b[k], b[j], a[j]))
    raw(m, label, color, shape, lp.place(at, tilt))


def croissant(m, label, baked, light):
    """O topete de croassã: sete gomos assados, do meio para as pontas, cada um saindo de baixo do vizinho, e a massa clara na dobra. Uma casca só, dividida pela cor."""
    n, half = 6, [(13, 1.0), (17, 0.8), (26, 0.94), (33, 0.97), (37, 0.76), (46, 0.9), (53, 0.9), (57, 0.68), (73, 0.6), (87, 0.0)]
    marks = [(-t, k) for t, k in half[::-1]] + [(0, 1.05)] + half
    folds = {(13, 17), (33, 37), (53, 57)}

    def part(fold):
        def shape(bm):
            rows = []
            for t, k in marks:
                a = math.radians(t)
                c = Vector((1.0 * math.sin(a), HEAD_Y + 0.12 + 0.9 * math.cos(a), -0.3 - 0.14 * math.sin(a) ** 2))
                u, w = Vector((math.sin(a), math.cos(a), 0)), Vector((0, 0, -1))
                r = 0.39 * k * (0.4 + 0.6 * math.cos(a * 0.95))
                rows.append([c + (u * math.cos(q) * 0.92 + w * math.sin(q)) * r for q in (2 * math.pi * i / n for i in range(n))])
            for (p, _), (q, _), a, b in zip(marks, marks[1:], rows, rows[1:]):
                if ((min(abs(p), abs(q)), max(abs(p), abs(q))) in folds) != fold:
                    continue
                a, b = [bm.verts.new(v) for v in a], [bm.verts.new(v) for v in b]
                for i in range(n):
                    j = (i + 1) % n
                    bm.faces.new((a[i], b[i], b[j], a[j]))
            lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        return shape
    raw(m, label, baked, part(False))
    raw(m, label, light, part(True))


def gem(foot, belt, top, wide, table, tone):
    """O brilhante em duas cores (tone 0 = as faces claras, 1 = as azuis): a ponta embaixo, a cintura de oito lados e a mesa em cima."""
    def shape(bm):
        low = Vector((0, foot, 0))
        ring = [Vector((wide * math.cos(a), belt, wide * math.sin(a))) for a in (2 * math.pi * k / 8 for k in range(8))]
        flat = [Vector((table * math.cos(a), top, table * math.sin(a))) for a in (2 * math.pi * (k + 0.5) / 8 for k in range(8))]
        faces = [(0, flat)]
        for k in range(8):
            j = (k + 1) % 8
            faces += [(k % 2, (low, ring[j], ring[k])), (1, (ring[k], ring[j], flat[k])), (0, (ring[j], flat[j], flat[k]))]
        for own, points in faces:
            if own == tone:
                f = bm.faces.new([bm.verts.new(p) for p in points])
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - Vector((0, belt - 0.1, 0))) < 0:
                    f.normal_flip()
    return shape


def star(bm):
    """O brilho: seis pontas, as de cima e de baixo mais compridas."""
    core = {(x, y, z): bm.verts.new((0.13 * x, 0.13 * y, 0.13 * z)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)}
    for axis, long in ((0, 0.7), (1, 1.05), (2, 0.7)):
        for s in (-1, 1):
            u, v = [i for i in range(3) if i != axis]
            tip, loop = [0, 0, 0], []
            tip[axis] = s * long
            tip = bm.verts.new(tip)
            for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
                key = [0, 0, 0]
                key[axis], key[u], key[v] = s, a, b
                loop.append(core[tuple(key)])
            for a, b in zip(loop, loop[1:] + loop[:1]):
                bm.faces.new((a, b, tip))
    lp.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def joalheria():
    m = Atendente("Joalheria", alone=("HeadTopete", "HeadBochecha", "HandLBandeja", "HandLTampa", "HandLBrilho"))
    who = m.size
    skin, shade, hair, baked, dough = lp.rgb(255, 222, 196), lp.rgb(240, 184, 158), lp.rgb(98, 48, 44), lp.rgb(226, 138, 54), lp.rgb(255, 208, 122)
    white, lilac, silver = lp.rgb(255, 253, 248), lp.rgb(152, 112, 236), lp.rgb(208, 218, 234)
    ice, blue, spark, flannel = lp.rgb(222, 248, 255), lp.rgb(112, 206, 255), lp.rgb(255, 244, 170), lp.rgb(255, 124, 32)
    m.rounded = ("HandRDedo", "HeadNariz")

    def at(x, y, z):
        return Vector((x, HEAD_Y + y, z))
    # o cabelo lambido e, em cima dele, o topete de croassã (some debaixo da bandeja e pula de volta quando ele levanta)
    shell(m, "HeadCabelo", hair, (40, 60, 92, 118, 128), (0.05, 0.05, 0.05, 0.07, 0.07), segments=12, rows=3)
    croissant(m, "HeadTopete", baked, dough)
    # a cara de quem está vendo o seu preço: um olho espremido, o outro enorme no monóculo, a sobrancelha lá em cima e o nariz em pé
    big, small = (0.28, 0.07, 0.24, 0.27), (-0.25, 0.04, 0.18, 0.2)
    on = eyeball(m, "HeadNariz", shade, big, (0.245, 0.05, 0.115, 0.135), 0.5)
    eyeball(m, "HeadNariz", shade, small, (-0.245, -0.005, 0.085, 0.095), 0.24, heavy=0.045)
    Ladroes.wink(m, skin, *big, on)
    for out, line in ((0.06, [(0.1, 0.44), (0.29, 0.56), (0.54, 0.45)]), (0.1, [(-0.08, 0.27), (-0.25, 0.31), (-0.44, 0.27)])):
        m.tube("HeadCabelo", hair, [face(x, y, out) for x, y in line], [0.035, 0.055, 0.03], segments=4, cap_rings=1)
    m.tube("HeadNariz", shade, [at(0, -0.1, -0.6), at(0, -0.17, -0.88), at(0, -0.12, -1.1), at(0, -0.03, -1.19)], [0.09, 0.105, 0.1, 0.085], segments=6, cap_rings=1)
    for s in (-1, 1):  # o bigode de arame, com um caracol em cada ponta
        wire = ((0, -0.27, 0.72, 0.05), (0.26, -0.32, 0.73, 0.062), (0.58, -0.26, 0.7, 0.056), (0.84, -0.09, 0.68, 0.048), (0.94, 0.08, 0.66, 0.042),
                (0.89, 0.22, 0.66, 0.038), (0.76, 0.24, 0.66, 0.035), (0.68, 0.14, 0.66, 0.032), (0.73, 0.03, 0.66, 0.028), (0.83, 0.06, 0.66, 0.012))
        m.tube("HeadCabelo", hair, [at(s * x, y, -z) for x, y, z, _ in wire], [r for *_, r in wire], segments=3, cap_rings=1)
    patch(m, "HeadBoca", MOUTH, oval(0, -0.5, 0.1, 0.055, 8), 0.03, rings=1, edge=-0.01)
    middle, side, up = face(0.29, 0.08, 0.2), Vector((0.97, 0, 0.243)), Vector((0, 1, 0))  # o monóculo: redondo de verdade, virado um tiquinho para fora
    m.loop("HeadOuro", GOLD, [middle + side * 0.31 * math.cos(a) + up * 0.33 * math.sin(a) for a in (2 * math.pi * k / 12 for k in range(12))], 0.042, normal=tuple(side.cross(up)), segments=3)
    # a bochecha de quem engoliu: o diamante por baixo da pele, e a ponta dele saindo da boca
    ahead = Vector((-0.8, -0.1, -0.6)).normalized()
    m.add("HeadBochecha", skin, lp.shape_lathe, Matrix.Translation(at(-0.4, -0.33, -0.3)) @ Vector((0, 1, 0)).rotation_difference(ahead).to_matrix().to_4x4(),
          profile=[(0.0, -0.1), (0.4, 0.0), (0.54, 0.24), (0.32, 0.5), (0, 0.5)], segments=8)
    cone(m, "HeadBochecha", blue, [face(0.12 * math.cos(a), -0.5 + 0.12 * math.sin(a), 0.0) for a in (2 * math.pi * k / 6 for k in range(6))], at(0.02, -0.52, -0.98))
    # a gola: a cabeça dele vai servida num prato
    pleats(m, "TorsoGola", white, (0, 4.96, 0.02), (0.4, 0.0), (1.36, -0.02), 12, (0.08, 0.21), (-7, 0, 0))
    # a casaca: a frente aberta com o colete branco, o galão, os botões e as abas, curtas na frente e em duas pontas atrás
    chest, hips = who.loft(TORSO), who.loft(HIPS)

    def front(x, y, g=0.0):
        return min(chest.face(x, y, g), hips.face(x, y, g), key=lambda p: p.z) if y < 3.4 else chest.face(x, y, g)

    def vest(bm):
        rows = [[bm.verts.new(front(x * w, y, 0.02 if x else 0.07)) for x in (1, 0, -1)] for y, w in ((4.62, 0.38), (4.2, 0.34), (3.76, 0.3), (3.34, 0.31), (3.02, 0.36))]
        for a, b in zip(rows, rows[1:]):
            for i in range(2):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
        for i, x in ((0, 0.18), (1, -0.18)):  # as duas pontas do colete
            bm.faces.new((rows[-1][i], bm.verts.new(front(x, 2.72, 0.05)), rows[-1][i + 1]))
    raw(m, "TorsoGola", white, vest)
    skirt = Loft([(1.2, 0.8, 0.95, 0, 0.3), (2.0, 0.86, 0.86, 0, 0.14), (2.7, 0.86, 0.7, 0, 0.02), (3.02, 0.78, 0.57), (3.34, 0.73, 0.535), (3.4, 0.725, 0.53)], 2.5)
    for s in (-1, 1):
        m.sweep("TorsoOuro", GOLD, [front(s * 0.38, 4.6, 0.03), front(s * 0.3, 3.62, 0.03), skirt.point(s * 32, 3.3, 0.02), skirt.point(s * 34, 2.7, 0.02)], 0.045, segments=3)
        for y in (4.05, 3.45):
            m.lathe("TorsoOuro", GOLD, [(0.08, 0.0), (0.0, 0.08)], tuple(front(s * 0.13, y, 0.045)), (-90, 0, 0), segments=6)
        grid = [[skirt.point(s * t, 3.36 + (y - 3.36) * k) for t, y in zip((34, 62, 92, 124, 150, 172), (2.72, 2.5, 2.2, 1.6, 1.16, 1.7))] for k in (0.0, 0.5, 1.0)]

        def tail(bm, flip, grid=grid, s=s):
            rows = [[bm.verts.new(p) for p in row] for row in grid]
            for a, b in zip(rows, rows[1:]):
                for i in range(len(a) - 1):
                    f = (a[i], b[i], b[i + 1], a[i + 1])
                    bm.faces.new(f[::-1] if flip != (s < 0) else f)
        for flip in (False, True):
            raw(m, "TorsoCasaca", lilac, lambda bm, flip=flip, tail=tail: tail(bm, flip))
    # a bandeja, com o copinho em que o diamante assenta; e a mesma, emborcada, para a cabeça
    tray, lid = Mao(m, -1, BANDEJA), Mao(m, -1, TAMPA)
    tray.to = tray.to @ lp.place((FORA, 0, 0))
    tray.add("Bandeja", silver, lp.shape_lathe, profile=[(0, 0.2), (0.78, 0.2), (RAIO, 0.38), (0.76, 0.29), (0, 0.29)], segments=14)
    tray.add("Bandeja", silver, lp.shape_lathe, profile=[(0.4, 0.28), (0.26, 0.54), (0, 0.4)], segments=8)
    lid.add("Tampa", silver, lp.shape_lathe, (RAIO, 0.26, 0), profile=[(0, -0.02), (0.76, -0.02), (RAIO, -0.12), (0.8, 0.08), (0, 0.07)], segments=14)
    # o diamante do tamanho da cabeça, em duas cores, e o brilho dele
    for tone, color in enumerate((ice, blue)):
        tray.raw("Diamante", color, gem(0.4, 1.26, 1.7, 0.92, 0.54, tone))
    tray.add("Brilho", spark, star, (0.1, 1.8, -0.8))
    # a flanela laranja: a joia de um milhão, o pano de um real
    cloth = Mao(m, 1, (0, 0, 0))

    def rag(bm, flip):
        rows = [[bm.verts.new((-0.18 + fold * (1 if j % 2 else -1), y - (0.13 if j % 2 else 0.0) * (i == 3), w * (j / 2.5 - 1))) for j in range(6)]
                for i, (y, w, fold) in enumerate(((0.12, 0.16, 0.02), (-0.3, 0.42, 0.05), (-0.68, 0.62, 0.07), (-1.0, 0.72, 0.09)))]
        for a, b in zip(rows, rows[1:]):
            for j in range(5):
                f = (a[j], a[j + 1], b[j + 1], b[j])
                bm.faces.new(f[::-1] if flip else f)
    for flip in (False, True):
        cloth.raw("Flanela", flannel, lambda bm, flip=flip: rag(bm, flip))
    m.tube("HandRDedo", white, [cloth.to @ Vector(p) for p in ((0.06, -0.16, 0.2), (0.2, -0.36, 0.34), (0.34, -0.42, 0.44))], [0.09, 0.09, 0.075], segments=5, cap_rings=1)  # o mindinho em pé
    return m.finish()


def build():
    return [quiosque(), posto(), eletronicos(), joalheria()]


if __name__ == "__main__":
    lp.run(build)
