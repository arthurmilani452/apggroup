"""As pessoas que tomam conta das lojas perto da praça (Config.StaffLook.People): gente que trabalha ali e defende a loja com o que tem na mão.

  SegPasteleiro   Seu Pastel, da Pastelaria: redondo, o chapéu de cozinheiro inchado e torto, o bigode de farinha, o avental de óleo e a escumadeira
  SegSalvaVidas   Maresia, do Quiosque: o salva-vidas galã, de peito e topete enormes e perna fina, a marca da regata no bronzeado e a boia de resgate

O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada um; o rótulo diz o membro. As
contas de cabeça, olho e pano são as dos ladrões rivais (Ladroes.py), no mesmo jeito: aqui se desenha no tamanho FINAL (Medida) e no fim a conta volta para o
boneco padrão, que é o que o jogo recebe e estica.
O rosto: HeadPisca e HeadPiscaRisco (o olho fechado da pancada) e HeadBrava (a sobrancelha de bravo) ficam escondidos até a hora; HeadSobra é a de sempre e
HeadBoca é a que abre no grito. O que voa no nocaute (Hat, na ficha) tem cabeça por baixo.
A arma vai na mão direita, desenhada do cabo (a origem) para a ponta (+Y), de barriga para +Z, e encaixada no lugar do Tool da ficha.

Rodar: python3 avenida/art/blender/build_all.py SegurancasLoja      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=lojas)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Ladroes  # noqa: E402
import lowpoly as lp  # noqa: E402
from Ladroes import MOUTH, UP, Softer, eye, hem, on_head, wink  # noqa: E402
from mathutils import Vector  # noqa: E402
from Pedestres import HEAD_Y, HIPS, Loft, add_open, face, fringe, lock, oval, patch, power, shell, smile, wrap  # noqa: E402

LOJA_TRIS = 1500  # o que é só de cada um, com a arma

# altura, largura e cabeça de cada um: as do Config.StaffLook (o test_segurancas_loja.py confere)
SIZES = {"Pasteleiro": (0.9, 1.22, 1.06), "SalvaVidas": (1.2, 0.94, 1.0)}
GRIP, TURN = (1, 1.65, 0), (-90, 0, 0)  # o Tool da ficha: onde fica o cabo no boneco em pé e o giro (deitado, apontando para a frente)

CREAM = lp.rgb(255, 240, 208)
STEEL = lp.rgb(206, 214, 226)


class Medida(Ladroes.Medida):
    """O tamanho de cada um desta turma."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]

    def tool(self):
        """Do quadro da arma (o cabo na origem, a ponta em +Y) para a mão direita dele, em pé."""
        return lp.place(tuple(self.at(*GRIP)), TURN)


class Gente(Softer):
    """Uma pessoa da loja: cada rótulo é uma peça para cada cor dele, sem juntar com o vizinho da mesma cor (a tela acende, apaga e estica cada uma sozinha)."""

    def __init__(self, name, limit=LOJA_TRIS):
        super().__init__(name)
        self.limit = limit

    def join(self, label, color, material, mesh):
        key = (lp.hexcolor(color), material, label)
        group = self.groups.get(key)
        if group is None:
            group = self.groups[key] = {"label": label, "labels": {label}, "color": color, "material": material, "bm": lp.bmesh.new()}
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)


# ---------------------------------------------------------------------------
# ajudantes
# ---------------------------------------------------------------------------

def brows(m, color, x, y, w, thick, calm, angry, lift=0.05, front=0.12, segments=4, high=0.0):
    """A sobrancelha de sempre (HeadSobra) e a de bravo (HeadBrava), no mesmo lugar: a tela mostra uma ou a outra. calm e angry = quanto a ponta de dentro sobe e
    a de fora desce (negativo = brava); front = a de bravo passa na frente do olho; high = quanto a de sempre sobe a mais do lado direito (o galã)."""
    for side in (-1, 1):
        for label, tilt, g in (("HeadSobra", calm, lift), ("HeadBrava", angry, front)):
            up = high if side > 0 and label == "HeadSobra" else 0.0
            path = [(x - w, y + tilt + up), (x, y + 0.035 + up * 1.4), (x + w, y - tilt * 0.8 + up)]
            m.sweep(label, color, [face(side * a, b, g) for a, b in path], thick, segments=segments if label == "HeadSobra" else 3)


def rings(bm, rows, cap=None):
    """Voltas de pontos ligadas uma na outra (todas do mesmo tamanho); cap = o ponto que fecha a última."""
    made = [[bm.verts.new(p) for p in row] for row in rows]
    n = len(made[0])
    for a, b in zip(made, made[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if cap is not None:
        top = bm.verts.new(cap)
        for k in range(n):
            bm.faces.new((made[-1][k], made[-1][(k + 1) % n], top))


def dots(m, label, color, at, spots, radius, faces=((0.0, 1),), n=5):
    """Pintas chatas no quadro `at`: spots = [(x, y)] e faces = [(altura em z, para que lado olha)] (o furo da escumadeira, o botão do controle)."""
    for x, y in spots:
        for z, way in faces:
            def shape(bm, x=x, y=y, z=z):
                bm.faces.new([bm.verts.new(at @ Vector((x + radius * math.cos(2 * math.pi * k / n), y + radius * math.sin(2 * math.pi * k / n), z))) for k in range(n)])
            add_open(m, label, color, shape, middle=tuple(at @ Vector((x, y, z - way))))


def along(m, label, color, x, rows, n=10, square=2.5):
    """Uma forma deitada, de trás para a frente (o tamanco, a pantufa): rows = [(z, embaixo, em cima, meia largura)]."""
    def shape(bm):
        out = []
        for z, low, top, w in rows:
            out.append([bm.verts.new((x + w * power(math.sin(2 * math.pi * (k + 0.5) / n), 2 / square), (low + top) / 2 - (top - low) / 2 * power(math.cos(2 * math.pi * (k + 0.5) / n), 2 / square), z)) for k in range(n)])
        for a, b in zip(out, out[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        bm.faces.new(out[0])
        bm.faces.new(out[-1])
    m.add(label, color, shape)


def cloth(m, label, color, rows, thick, middle):
    """Um pano solto (a saia do avental): rows = linhas de pontos do lado de fora, de cima para baixo. Tem avesso e beirada, então de nenhum lado se vê através."""
    def shape(bm):
        out = [[Vector(p) for p in row] for row in rows]
        inner = [[p - Vector((p.x - middle[0], 0, p.z - middle[1])).normalized() * thick for p in row] for row in out]
        a, b = ([[bm.verts.new(p) for p in row] for row in side] for side in (out, inner))
        last, n = len(rows) - 1, len(rows[0]) - 1
        for j in range(last):
            for i in range(n):
                bm.faces.new((a[j][i], a[j][i + 1], a[j + 1][i + 1], a[j + 1][i]))
                bm.faces.new((b[j][i + 1], b[j][i], b[j + 1][i], b[j + 1][i + 1]))
            for i, flip in ((0, False), (n, True)):
                f = (a[j][i], a[j + 1][i], b[j + 1][i], b[j][i])
                bm.faces.new(f[::-1] if flip else f)
        for i in range(n):
            bm.faces.new((a[last][i], a[last][i + 1], b[last][i + 1], b[last][i]))
            bm.faces.new((a[0][i + 1], a[0][i], b[0][i], b[0][i + 1]))
    m.add(label, color, shape)


# ---------------------------------------------------------------------------
# Seu Pastel
# ---------------------------------------------------------------------------

def toque(m, white, red):
    """O chapéu de cozinheiro: a faixa na testa e, em cima, a bola de pano inchada, cheia de gomos, caída para um lado."""
    spot, n = lp.place((0.0, HEAD_Y + 0.5, 0.05), (8, 0, -9)), 15

    def ring(y, r, lobe=0.0, slide=0.0):
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n
            q = r * (1 + (0.4 * lobe if k % 3 else -lobe))  # cinco gomos: dois pontos cheios e o vinco
            out.append(spot @ Vector((q * math.sin(a) + slide, y + 0.12 * slide * math.sin(a), -q * math.cos(a) * 0.97)))
        return out
    low = ring(-0.07, 0.72)
    low = [on_head(math.degrees(math.atan2(p.x, -p.z)), min(0.7, p.y - HEAD_Y), 0.0).lerp(p, 0.3) for p in low]
    add_open(m, "HeadFaixa", red, lambda bm: rings(bm, [low, ring(0.05, 0.785), ring(0.33, 0.73)]), middle=(0, HEAD_Y + 0.6, 0))
    puff = [ring(0.29, 0.71, 0.0), ring(0.42, 1.06, 0.13, 0.03), ring(0.84, 1.29, 0.18, 0.13), ring(1.27, 1.16, 0.18, 0.28), ring(1.6, 0.62, 0.15, 0.45)]
    add_open(m, "HeadChapeu", white, lambda bm: rings(bm, puff, spot @ Vector((0.52, 1.6, 0.0))), middle=(0.1, HEAD_Y + 1.2, 0))


def skimmer(m, who):
    """A escumadeira: o cabo comprido com o gancho na ponta e o disco furado."""
    at = who.tool()
    m.tube("HandREscumadeira", STEEL, [at @ Vector(p) for p in ((0, -0.36, 0.05), (0, -0.2, -0.02), (0, 1.06, 0.05))], [0.075, 0.07, 0.07], segments=5, cap_rings=1)
    disc = at @ lp.place((0, 1.42, 0.02), (90, 0, 0))
    m.add("HandREscumadeira", STEEL, lp.shape_lathe, disc, profile=[(0, -0.04), (0.35, -0.02), (0.48, 0.1), (0.33, 0.04), (0, 0.02)], segments=10)
    spots = [(0, 1.42), *((0.23 * math.cos(math.pi * k / 3), 1.42 + 0.23 * math.sin(math.pi * k / 3)) for k in range(6))]
    dots(m, "HandRFuro", lp.rgb(92, 98, 116), at, spots, 0.062, ((0.068, 1), (-0.02, -1)))


def clog(m, who, side, wood):
    """O tamanco de madeira: gordo, de bico para cima."""
    x = side * who.at(0.39, 0, 0).x
    along(m, ("FootR" if side > 0 else "FootL") + "Tamanco", wood, x, [(0.47, 0.06, 0.38, 0.17), (0.32, 0.0, 0.55, 0.36), (-0.2, 0.0, 0.55, 0.43), (-0.74, 0.0, 0.43, 0.35), (-1.0, 0.24, 0.56, 0.13), (-1.05, 0.46, 0.64, 0.05)], 8)


def pasteleiro():
    m, who = Gente("SegPasteleiro"), Medida("Pasteleiro")
    red, wood, hair, skin = lp.rgb(222, 54, 44), lp.rgb(226, 160, 88), lp.rgb(92, 54, 38), lp.rgb(248, 194, 160)
    flour, gold = lp.rgb(255, 253, 248), lp.rgb(240, 170, 62)
    toque(m, flour, red)
    # embaixo do chapéu: a careca, o cabelo só em volta e três fios de mola
    fringe(m, "HeadCabelo", hair, (64, 72, 94, 116, 122), 60, 8, sides=(64, 296), grow=(-0.02, 0.09, 0.09, -0.07))
    for x, z, tip in ((-0.12, 0.0, -0.2), (0.02, -0.08, 0.05), (0.14, 0.04, 0.26)):
        lock(m, "HeadCabelo", hair, [(x, HEAD_Y + 0.68, z), (x + (tip - x) * 0.2, HEAD_Y + 0.98, z), (tip, HEAD_Y + 1.12, z - 0.02)], [0.035, 0.03, 0.012], 3)
    # os olhos arregalados de quem já espera o pior
    for s, big in ((-1, 1.0), (1, 1.1)):
        w, h = 0.205 * big, 0.25 * big
        on = eye(m, s * 0.225, 0.13, w, h, 0.19, (s * 0.19, 0.11, 0.08, 0.1), n=11)
        if s > 0:
            wink(m, skin, s * 0.225, 0.13, w, h, on)
    brows(m, hair, 0.27, 0.45, 0.15, 0.062, 0.07, -0.1, 0.06, 0.16)
    # a batata vermelha, as bochechas e o bigodão de farinha (e um pouco na ponta do nariz)
    nose = face(0, -0.17)
    rosy = lp.rgb(238, 112, 92)
    m.sphere("HeadNariz", rosy, 0.225, (0, nose.y, nose.z - 0.12), scale=(1.12, 0.96, 1.0), segments=7, rings=5)
    for s in (-1, 1):
        patch(m, "HeadNariz", rosy, oval(s * 0.5, -0.19, 0.13, 0.1, 7), 0.045, rings=1, edge=-0.01)
        lock(m, "HeadBigode", flour, [face(s * 0.03, -0.33, 0.13), face(s * 0.25, -0.33, 0.17), face(s * 0.5, -0.38, 0.15), face(s * 0.68, -0.27, 0.17), face(s * 0.7, -0.1, 0.16)], [0.15, 0.17, 0.13, 0.08, 0.02], 5)
    m.sphere("HeadBigode", flour, 0.11, (0.09, nose.y + 0.08, nose.z - 0.29), scale=(1.1, 0.8, 0.5), segments=5, rings=3)
    patch(m, "HeadBoca", MOUTH, oval(0.0, -0.54, 0.21, 0.1, 10), 0.06, rings=1, edge=-0.01)
    # a pança: o avental por cima do dólmã vermelho, com o peitilho, a tira no pescoço e a saia solta
    pan = who.loft(Loft([(1.98, 0.62, 0.62, 0, -0.24), (2.14, 0.76, 0.86, 0, -0.3), (2.38, 0.83, 0.99, 0, -0.33), (2.62, 0.84, 0.97, 0, -0.3), (2.95, 0.77, 0.74, 0, -0.16), (3.22, 0.7, 0.47, 0, -0.01), (3.4, 0.5, 0.34)], 2.3))
    t = who.tall
    wrap(m, "TorsoAvental", CREAM, pan, lambda v: (-76 + 40 * v ** 1.6, 76 - 40 * v ** 1.6), [y * t for y in (2.0, 2.14, 2.5, 2.9, 3.22)], 0.035, cols=8, tuck=-0.14)
    for s in (-1, 1):
        m.sweep("TorsoAvental", CREAM, [pan.point(s * 34, 3.16 * t, 0.03), pan.point(s * 46, 3.32 * t, 0.05), Vector((s * 0.42, 3.5 * t, 0.06)), Vector((s * 0.2, 3.52 * t, 0.4))], 0.07, segments=3)
    skirt = Loft([(1.02, 0.98, 1.06, 0, -0.2), (1.4, 0.97, 1.04, 0, -0.24), (1.8, 0.88, 0.96, 0, -0.26), (1.98, 0.8, 0.86, 0, -0.24)], 2.3)
    turns = [-74, -50, -25, 0, 25, 50, 74]
    rows = [[skirt.point(a, y, g + 0.03 * math.sin(math.radians(a * 7.2)) * (y < 1.1)) for a in turns] for y, g in ((2.2, -0.14), (1.8, 0.02), (1.02, 0.02))]
    hips = who.loft(HIPS)
    rows[0][0], rows[0][-1] = hips.point(-84, 1.9, 0.0), hips.point(84, 1.9, 0.0)  # as pontas amarram no quadril, do lado
    cloth(m, "HipAvental", CREAM, rows, 0.07, (0, 0))
    # o laço atrás
    back = Vector((0, 1.95, 0.6 * who.wide))
    for s in (-1, 1):
        lock(m, "HipAvental", CREAM, [back, back + Vector((s * 0.3, 0.16, 0.1)), back + Vector((s * 0.52, -0.02, 0.06))], [0.05, 0.15, 0.07], 4)
    # o lenço no pescoço, o bolso e o pastel saindo dele
    collar = [(Vector((0.42 * math.sin(a), 3.4 * t, 0.38 * math.cos(a) - 0.02)), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 8 for k in range(8))]
    hem(m, "TorsoLenco", red, collar, [(0.0, -0.13), (0.17, -0.02), (0.02, 0.12)])
    knot = pan.face(0, 3.26 * t, 0.1)
    for s in (-1, 1):
        lock(m, "TorsoLenco", red, [knot, knot + Vector((s * 0.12, -0.14, -0.05)), knot + Vector((s * 0.2, -0.32, -0.03))], [0.08, 0.1, 0.03], 3)

    def on(x, y, g=0.0):
        return pan.face(x, y, g + 0.035)
    px, py = 0.34, 2.36 * t
    patch(m, "TorsoLenco", red, [(px - 0.33, py + 0.17), (px - 0.33, py - 0.12), (px - 0.2, py - 0.27), (px + 0.2, py - 0.27), (px + 0.33, py - 0.12), (px + 0.33, py + 0.17)], 0.17, where=on, rings=1, edge=0.13, middle=(0, py, 0))
    # o pastel de feira: retangular, a borda de garfo e a barriga estufada
    tilt = lp.place(tuple(on(px, py + 0.4, 0.05)), (-12, -16, 12))
    crimp = [(-0.27, -0.44), (-0.27, 0.02), (-0.3, 0.12), (-0.27, 0.22), (-0.3, 0.38), (-0.14, 0.355), (0, 0.39), (0.14, 0.355), (0.3, 0.38), (0.27, 0.22), (0.3, 0.12), (0.27, 0.02), (0.27, -0.44)]
    m.add("TorsoPastel", gold, lp.shape_prism, tilt, outline=crimp, depth=0.08, plane="XY")
    patch(m, "TorsoPastel", gold, oval(0, 0.05, 0.225, 0.29, 8, square=3.6), 0.13, where=lambda x, y, g=0.0: tilt @ Vector((x, y, -0.03 - g)), rings=2, edge=0.0, middle=tuple(tilt @ Vector((0, 0, 0.3))))
    # a mão engordurada que ele limpou no avental, e um respingo
    oil = lp.rgb(222, 164, 88)
    hx, hy = -0.44, 2.44 * t
    for x, y, w, h, a, n in ((0, 0, 0.14, 0.13, 0, 8), (-0.15, 0.2, 0.042, 0.11, 24, 6), (-0.05, 0.26, 0.044, 0.13, 6, 6), (0.06, 0.25, 0.044, 0.125, -8, 6), (0.16, 0.18, 0.04, 0.1, -26, 6), (0.21, -0.02, 0.1, 0.045, 30, 6), (0.44, 0.44, 0.075, 0.055, 0, 6)):
        patch(m, "TorsoMancha", oil, oval(hx + x, hy + y, w, h, n, a), 0.05, where=on, rings=1, edge=0.03, middle=(0, hy, 0))
    for s in (-1, 1):
        clog(m, who, s, wood)
    skimmer(m, who)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Maresia
# ---------------------------------------------------------------------------

def swoosh(m, label, color, rows, n=10):
    """Uma forma que anda numa curva de lado (a onda do topete): rows = [(z, y, meia largura, meia grossura, x)], da raiz para a ponta."""
    def shape(bm):
        spots = [Vector((x, y, z)) for z, y, _, _, x in rows]
        made = []
        for k, (p, (_, _, w, t, _)) in enumerate(zip(spots, rows)):
            way = spots[min(k + 1, len(spots) - 1)] - spots[max(k - 1, 0)]
            up = Vector((0, -way.z, way.y)).normalized()  # atravessado na curva, no plano de lado
            made.append([bm.verts.new(p + Vector((w * power(math.sin(2 * math.pi * (i + 0.5) / n), 0.85), 0, 0)) + up * t * power(math.cos(2 * math.pi * (i + 0.5) / n), 0.85)) for i in range(n)])
        for a, b in zip(made, made[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(made[0])
        bm.faces.new(made[-1])
    m.add(label, color, shape)


def shades(m, tilt, frame, glass):
    """O óculos de sol, no quadro `tilt` (a lente olha para -Z)."""
    for s in (-1, 1):
        m.add("HeadOculos", frame, lp.shape_prism, tilt @ lp.place((s * 0.32, 0, 0)), outline=oval(0, 0, 0.31, 0.215, 8, s * 6, square=2.8), depth=0.1, plane="XY")
        patch(m, "HeadOculosLente", glass, oval(s * 0.32, 0, 0.25, 0.155, 8, s * 6, square=2.8), 0.1, where=lambda x, y, g=0.0: tilt @ Vector((x, y, -g)), rings=1, edge=0.054, middle=tuple(tilt @ Vector((0, 0, 1))))
        m.sweep("HeadOculos", frame, [tilt @ Vector((s * 0.6, 0.02, 0.0)), Vector((s * 0.82, HEAD_Y + 0.42, -0.2)), Vector((s * 0.8, HEAD_Y + 0.22, 0.2))], 0.045, segments=3)
    m.add("HeadOculos", frame, lp.shape_box, tilt @ lp.place((0, 0.05, 0)), size=(0.12, 0.07, 0.09))


def zones(m, rows, paint, middle):
    """Uma casca só, em volta de um membro, com cada face da cor dela (a marca da regata): rows = voltas de pontos, de baixo para cima, e paint(volta, coluna)
    -> (rótulo, cor). Sem uma peça por cima da outra: nada fura e nada pisca."""
    n, groups = len(rows[0]), {}
    for j in range(len(rows) - 1):
        for k in range(n):
            groups.setdefault(paint(j, k), []).append((j, k))
    for (label, color), faces in groups.items():
        def shape(bm, faces=faces):
            made = {}

            def v(j, k):
                k %= n
                if (j, k) not in made:
                    made[j, k] = bm.verts.new(rows[j][k])
                return made[j, k]
            for j, k in faces:
                bm.faces.new((v(j, k), v(j, k + 1), v(j + 1, k + 1), v(j + 1, k)))
        add_open(m, label, color, shape, middle=middle)


def salva_vidas():
    m, who = Gente("SegSalvaVidas"), Medida("SalvaVidas")
    skin, pale = lp.rgb(196, 116, 68), lp.rgb(252, 218, 188)
    honey, brow, red, cream = lp.rgb(248, 176, 62), lp.rgb(92, 52, 30), lp.rgb(228, 48, 42), lp.rgb(255, 253, 248)
    # o topete é peruca: a onda do mar que nunca quebra. Embaixo, a careca branquinha, onde o sol não pega
    shell(m, "HeadCareca", pale, (36, 44, 62, 72, 78), 0.012, segments=10, rows=2, tuck=-0.04)
    shell(m, "HeadTopete", honey, (48, 58, 86, 100, 108), 0.12, segments=10, rows=3, tuck=-0.02, top=0.06)
    y = HEAD_Y
    swoosh(m, "HeadTopete", honey, [(0.36, y + 0.4, 0.5, 0.26, 0.0), (0.24, y + 0.96, 0.72, 0.42, 0.02), (-0.02, y + 1.42, 0.8, 0.46, 0.05), (-0.46, y + 1.72, 0.74, 0.4, 0.1), (-0.96, y + 1.68, 0.6, 0.29, 0.17),
                                    (-1.3, y + 1.38, 0.4, 0.17, 0.25), (-1.36, y + 1.08, 0.12, 0.06, 0.32)], 9)
    shades(m, lp.place((0, y + 0.76, -0.66), (34, 0, 0)), lp.rgb(46, 214, 200), lp.rgb(44, 38, 60))
    for s, big in ((-1, 1.0), (1, 1.06)):
        w, h = 0.205 * big, 0.235 * big
        on = eye(m, s * 0.225, 0.1, w, h, 0.17, (s * 0.185, 0.07, 0.082, 0.1), n=10)
        if s > 0:
            wink(m, skin, s * 0.225, 0.1, w, h, on)
    brows(m, brow, 0.26, 0.37, 0.17, 0.068, -0.02, -0.1, 0.07, 0.15, high=0.07)
    # o queixo de galã, o nariz com o creme e o sorriso
    for s in (-1, 1):  # (furado no meio)
        m.sphere("HeadQueixo", skin, 0.31, (s * 0.12, y - 0.67, -0.44), scale=(1.06, 0.8, 0.9), segments=6, rings=4)
    nose = face(0, -0.19)
    m.sphere("HeadQueixo", skin, 0.2, (0, nose.y, nose.z - 0.1), scale=(1.0, 0.95, 1.2), segments=6, rings=4)
    m.sphere("HeadCreme", cream, 0.17, (0, nose.y + 0.04, nose.z - 0.25), scale=(1.2, 0.62, 0.8), segments=6, rings=3)
    for s in (-1, 1):
        patch(m, "HeadCreme", cream, oval(s * 0.5, -0.15, 0.14, 0.055, 6, s * 10), 0.05, rings=1, edge=0.0)
    patch(m, "HeadBoca", MOUTH, smile(0.06, -0.41, 0.31, 0.06, 0.16, 6), 0.1, rings=1, edge=0.03)
    patch(m, "HeadCreme", cream, [(-0.2, -0.365), (0.06, -0.39), (0.32, -0.365), (0.26, -0.465), (0.06, -0.49), (-0.14, -0.465)], 0.13, rings=1, edge=0.11)
    # o peito de pombo: o bronzeado com o desenho da regata que ele nunca tirou
    chest = Loft([(2.5, 0.42, 0.34), (2.74, 0.47, 0.41), (3.06, 0.7, 0.62, 0, -0.08), (3.38, 0.95, 0.86, 0, -0.19), (3.68, 1.0, 0.86, 0, -0.18), (3.94, 0.86, 0.54, 0, 0), (4.1, 0.46, 0.32)], 2.6)
    half = (14, 31, 53, 76, 104, 128, 150, 167)
    turns = [-14, *half, *(360 - a for a in half[:0:-1])]

    def pecs(a, h):
        a = abs((a + 180) % 360 - 180)
        return 0.24 * max(0.0, 1 - ((a - 40) / 34) ** 2) * max(0.0, 1 - ((h - 3.54) / 0.34) ** 2) - 0.05 * (a < 20 and 3.3 < h < 3.8)
    rows = [[chest.point(a, h, pecs(a, h)) for a in turns] for h, *_ in chest.rings]

    def paint(j, k):
        a, b = turns[k], turns[k + 1] if k + 1 < len(turns) else 346
        mid = abs(((a + b) / 2 + 180) % 360 - 180)
        strap = 31 < mid < 53 or 128 < mid < 150
        white = j < 3 or j == 3 and (14 < mid < 76 or mid > 128) or strap
        return ("TorsoMarca", pale) if white else ("TorsoPeito", skin)
    zones(m, rows, paint, (0, 3.3, 0))
    # sem camisa mesmo: o umbigo e os dois risquinhos da barriga
    for y, w, h in ((2.69, 0.07, 0.055), (2.9, 0.17, 0.028), (3.1, 0.2, 0.028)):
        patch(m, "TorsoPeito", skin, oval(0, y, w, h, 6), 0.02, where=chest.face, rings=1, edge=0.012, middle=(0, y, 0))
    cord = [chest.face(0.32, 3.94, 0.03), chest.face(0.2, 3.68, 0.14), chest.face(0.03, 3.4, 0.12)]
    for s in (-1, 1):
        m.sweep("TorsoApito", red, [Vector((s * 0.36, 4.1, 0.12)), *(Vector((s * p.x, p.y, p.z)) for p in cord)], 0.036, segments=3)
    end = chest.face(0.0, 3.26, 0.16)
    m.sphere("TorsoApito", red, 0.14, tuple(end), scale=(0.7, 1, 1), segments=6, rings=4)
    m.box("TorsoApito", red, (0.12, 0.1, 0.24), (0, end.y + 0.08, end.z - 0.12), (-14, 0, 0))
    # o muque: o ombro redondo e a bola do braço
    for s in (-1, 1):
        arm = Loft([(2.88, 0, 0, s * 0.88), (2.94, 0.21, 0.21, s * 0.88), (3.16, 0.35, 0.37, s * 0.95), (3.36, 0.38, 0.42, s * 0.98), (3.52, 0.36, 0.38, s * 0.98), (3.76, 0.46, 0.46, s * 1.0), (3.98, 0.36, 0.37, s * 0.94), (4.12, 0, 0, s * 0.84)], 2.0)
        m.add("ArmRMusculo" if s > 0 else "ArmLMusculo", skin, arm.shape, segments=6)
        foot, x = "FootRPe" if s > 0 else "FootLPe", s * who.at(0.39, 0, 0).x
        along(m, foot, skin, x, [(0.36, 0.05, 0.3, 0.13), (0.18, 0.0, 0.44, 0.2), (-0.12, 0.0, 0.38, 0.24), (-0.44, 0.0, 0.26, 0.29), (-0.7, 0.03, 0.19, 0.25)], 7)
        m.sphere(foot, skin, 0.13, (x - s * 0.14, 0.13, -0.72), segments=5, rings=3)
    # a boia de resgate: um torpedo laranja, com o cabo e as duas fitas brancas
    at = who.tool()
    m.add("HandRBoia", lp.rgb(255, 116, 34), lp.shape_lathe, at, profile=[(0, 0.3), (0.25, 0.34), (0.4, 0.6), (0.43, 1.15), (0.4, 1.75), (0.28, 2.2), (0.1, 2.42), (0, 2.44)], segments=8)
    m.tube("HandRAlca", cream, [at @ Vector(p) for p in ((0, -0.3, 0), (0, 0.34, 0))], [0.11, 0.1], segments=5, cap_rings=1)
    for h, wide in ((0.78, (0.437, 0.446)), (1.64, (0.438, 0.424))):
        add_open(m, "HandRAlca", cream, lambda bm, h=h, wide=wide: rings(bm, [[at @ Vector((r * math.cos(2 * math.pi * k / 8), h + d, r * math.sin(2 * math.pi * k / 8))) for k in range(8)] for d, r in zip((-0.13, 0.13), wide)]), middle=tuple(at @ Vector((0, h, 0))))
    return who.settle(m)


PEOPLE = [pasteleiro, salva_vidas]


def build():
    return [f() for f in PEOPLE]


if __name__ == "__main__":
    lp.run(build)
