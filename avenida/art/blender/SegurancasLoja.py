"""As pessoas que tomam conta das lojas perto da praça (Config.StaffLook.People): gente que trabalha ali e defende a loja com o que tem na mão.

  SegPasteleiro   Seu Pastel, da Pastelaria: redondo, o chapéu de cozinheiro inchado e torto, o bigode de farinha, o avental de óleo e a escumadeira
  SegSalvaVidas   Maresia, do Quiosque: o salva-vidas galã, de peito e topete enormes e perna fina, a marca da regata no bronzeado e a boia de resgate
  SegPosto        os dois frentistas do Posto, com o mesmo macacão (o rótulo que acaba em A é só do primeiro e o que acaba em B, só da segunda: Skip na ficha):
                  Seu Gasosa, comprido, de boné virado e bigodinho, com o rodo de limpar vidro feito lança, e Calibra, baixinha e forte, de bandana, trança e
                  luvona, com a pistola da bomba e um pedaço da mangueira
  SegPlantao      Seu Plantão, o reforço: estava vendo as câmeras lá atrás e cochilou. O fone torto, a olheira, o cobertor xadrez amarrado no pescoço, uma
                  pantufa de pato e uma bota, a caneca derramando e o controle remoto gigante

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
from Ladroes import MOUTH, UP, Softer, curve, dome, eye, hem, lid, on_head, wink  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from Pedestres import HEAD_Y, HIPS, Loft, TORSO, WHITE, add_open, around, band, brim, bun, face, fringe, limb_of, lock, oval, patch, power, shell, skull, smile, wrap  # noqa: E402

LOJA_TRIS = 1500  # o que é só de cada um, com a arma

# altura, largura e cabeça de cada um: as do Config.StaffLook (o test_segurancas_loja.py confere)
SIZES = {"Pasteleiro": (0.9, 1.22, 1.06), "SalvaVidas": (1.2, 0.94, 1.0), "Posto1": (1.2, 0.84, 0.98), "Posto2": (0.82, 1.18, 1.04), "Plantao": (1.02, 1.0, 1.04)}
GRIP, TURN = (1, 1.65, 0), (-90, 0, 0)  # o Tool da ficha: onde fica o cabo no boneco em pé e o giro (deitado, apontando para a frente)

CREAM = lp.rgb(255, 240, 208)
STEEL = lp.rgb(206, 214, 226)


class Medida(Ladroes.Medida):
    """O tamanho de cada um desta turma (sem nome = o boneco padrão: a roupa que serve em dois)."""

    def __init__(self, who=None):
        self.tall, self.wide, self.head = SIZES[who] if who else (1, 1, 1)

    def tool(self):
        """Do quadro da arma (o cabo na origem, a ponta em +Y) para a mão direita dele, em pé."""
        return lp.place(tuple(self.at(*GRIP)), TURN)

    def settle(self, m):
        """Cada peça volta para o boneco padrão pelo tamanho de quem ela é (Gente.who): no Posto, as duas pessoas moram no mesmo modelo."""
        for g in m.groups.values():
            if limb_of(g["label"]) != "Head":
                own = g["who"] or self
                for v in g["bm"].verts:
                    v.co = Vector((v.co.x / own.wide, v.co.y / own.tall, v.co.z / own.wide))
        m.pivot()
        return m


class Gente(Softer):
    """Uma pessoa da loja: cada rótulo é uma peça para cada cor dele, sem juntar com o vizinho da mesma cor (a tela acende, apaga e estica cada uma sozinha)."""

    def __init__(self, name, limit=LOJA_TRIS):
        super().__init__(name)
        self.limit, self.who = limit, None

    def join(self, label, color, material, mesh):
        key = (lp.hexcolor(color), material, label)
        group = self.groups.get(key)
        if group is None:
            group = self.groups[key] = {"label": label, "labels": {label}, "color": color, "material": material, "bm": lp.bmesh.new(), "who": self.who}
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)


# ---------------------------------------------------------------------------
# ajudantes
# ---------------------------------------------------------------------------

def brows(m, color, x, y, w, thick, calm, angry, lift=0.05, front=0.12, segments=4, high=0.0, mark=""):
    """A sobrancelha de sempre (HeadSobra) e a de bravo (HeadBrava), no mesmo lugar: a tela mostra uma ou a outra. calm e angry = quanto a ponta de dentro sobe e
    a de fora desce (negativo = brava); front = a de bravo passa na frente do olho; high = quanto a de sempre sobe a mais do lado direito (o galã); mark = o fim
    do rótulo, em quem divide o modelo."""
    for side in (-1, 1):
        for label, tilt, g in (("HeadSobra", calm, lift), ("HeadBrava", angry, front)):
            up = high if side > 0 and label == "HeadSobra" else 0.0
            path = [(x - w, y + tilt + up), (x, y + 0.035 + up * 1.4), (x + w, y - tilt * 0.8 + up)]
            m.sweep(label + mark, color, [face(side * a, b, g) for a, b in path], thick, segments=segments if label == "HeadSobra" else 3)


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
    brows(m, brow, 0.26, 0.37, 0.17, 0.068, -0.02, -0.13, 0.07, 0.15, high=0.07)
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


# ---------------------------------------------------------------------------
# o Posto: Seu Gasosa e Calibra
# ---------------------------------------------------------------------------

GREEN, CREME, ORANGE, YELLOW, GREASE = lp.rgb(46, 150, 84), lp.rgb(250, 240, 214), lp.rgb(255, 128, 40), lp.rgb(255, 202, 58), lp.rgb(58, 48, 56)


def glued(m, label):
    """O ponto (volta, graus a partir do topo, para fora) em cima da casca que já está no modelo, na face dela mesmo: com poucos triângulos, a conta redonda do
    crânio deixaria a pinta boiando ou afundada."""
    tree = BVHTree.FromBMesh(next(g["bm"] for g in m.groups.values() if g["label"] == label))
    heart = Vector((0, HEAD_Y, 0))

    def on(t, d, g=0.0):
        way = (skull(t, d) - heart).normalized()
        hit = tree.ray_cast(heart + way * 3, -way)[0]
        return hit + way * g
    return on


def splat(x, y, r, n=9, turn=0.0):
    """Uma mancha de graxa: redonda e torta, sempre a mesma."""
    return [(x + r * k * math.cos(2 * math.pi * i / n + turn), y + r * k * 0.86 * math.sin(2 * math.pi * i / n + turn)) for i, k in zip(range(n), (1.0, 0.84, 1.06, 0.9, 0.78, 1.04, 1.16, 0.86, 0.96))]


def macacao(m):
    """O que é igual nos dois, no boneco padrão: a gola, as faixas que brilham, a gota de gasolina no peito, o zíper e a graxa do macacão (inteiriço: o pano
    dele é o do próprio corpo). E os olhos, que a tela acha pelo nome."""
    m.who = Medida()
    # as duas faixas claras, coladas no pano: a do peito e a da cintura, que tapa a emenda da calça
    band(m, "TorsoFaixa", CREME, TORSO, [2.66, 2.83], 0.022, cols=12, sides=(15, 375))
    waist = Loft([(2.13, 0.67, 0.476), (2.23, 0.668, 0.478), (2.36, 0.63, 0.462)], 2.5)
    band(m, "TorsoFaixa", CREME, waist, [2.13, 2.24, 2.36], 0.0, cols=12, sides=(15, 375))
    # a gola aberta, com as duas pontas
    collar = [(Vector((0.36 * math.sin(a), 3.4, 0.31 * math.cos(a) + 0.01)), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (math.radians(-140 + 35 * k) for k in range(9))]
    hem(m, "TorsoGola", ORANGE, collar, [(0.16, -0.12), (0.2, 0.02), (0.02, 0.14)], closed=False, middle=(0, 3.4, 0.05))
    for s in (-1, 1):
        tip = [(s * 0.3, 3.4), (s * 0.05, 3.27), (s * 0.24, 3.0), (s * 0.44, 3.2)]
        patch(m, "TorsoGola", ORANGE, tip, 0.06, where=TORSO.face, rings=1, edge=0.035, middle=(0, 3.2, 0))
    m.sweep("TorsoGota", YELLOW, [TORSO.face(0, y, 0.02) for y in (3.22, 2.86, 2.2)], 0.034, segments=3, caps=False)
    drop = [(0, 0.2), (0.07, 0.07), (0.125, -0.04), (0.105, -0.13), (0, -0.17), (-0.105, -0.13), (-0.125, -0.04), (-0.07, 0.07)]
    patch(m, "TorsoGota", YELLOW, [(-0.33 + x, 3.03 + y) for x, y in drop], 0.06, where=TORSO.face, rings=1, edge=0.03, middle=(0, 2.9, 0))
    for x, y, r in ((0.31, 2.47, 0.15), (0.12, 2.36, 0.06), (-0.4, 2.4, 0.085)):
        patch(m, "TorsoGraxa", GREASE, splat(x, y, r, 9 if r > 0.1 else 6, x), 0.03, where=TORSO.face, rings=1, edge=0.018, middle=(0, y, 0))
    for s in (-1, 1):
        on = eye(m, s * 0.235, 0.1, 0.205, 0.25, 0.18, (s * 0.19, 0.07, 0.08, 0.1), n=10)
    m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [on(0.235 + 0.205 * u, 0.1 + 0.25 * v, 0.075) for u, v in ((-0.8, 0.14), (0.0, -0.3), (0.8, 0.14))], 0.034, segments=3)
    return on


def shut(m, label, skin, on):
    """A pálpebra da pancada de quem divide os olhos: o risco dela é o mesmo para os dois."""
    patch(m, label, skin, oval(0.235, 0.1, 0.232, 0.288, 8), 0.08, where=on, rings=2, edge=0.03, middle=tuple(on(0.235, 0.1, -0.3)))


def gasosa(m, on):
    who = m.who = Medida("Posto1")
    skin, warm, hair, y = lp.rgb(158, 104, 72), lp.rgb(180, 112, 82), lp.rgb(226, 220, 214), HEAD_Y
    # o boné virado para trás, com a meia-lua do regulador na testa. Embaixo, a careca com um fio só, enrolado
    shell(m, "HeadBoneA", ORANGE, (50, 60, 84, 97, 101), 0.11, segments=14, rows=3, tuck=0.0, top=0.12, soft=False)

    def cap(t, d, g=0.0):
        return skull(t, d, 0.11 + 0.12 * max(0.0, 1 - d / around((50, 60, 84, 97, 101), t)) ** 1.5 + g)
    moon = [(-27, 44), (0, 45.5), (27, 44), (22, 34), (10, 27.5), (-10, 27.5), (-22, 34)]
    patch(m, "HeadBoneA", skin, moon, 0.022, where=cap, rings=1, edge=0.014, middle=(0, HEAD_Y, 0))
    m.sweep("HeadAbaA", GREEN, [cap(t, 48 + 0.004 * t * t, 0.0) for t in (-40, -20, 0, 20, 40)], 0.06, segments=4)
    brim(m, "HeadAbaA", GREEN, 95, 0.7, 0.13, turn=180, span=62, drop=0.16, cols=6, thick=0.08)
    m.sphere("HeadAbaA", GREEN, 0.13, (0, y + 1.0, 0), scale=(1, 0.7, 1), segments=6, rings=3)
    m.sweep("HeadBigodeA", hair, [skull(40 * k, 4 + 3.4 * k, 0.03) for k in range(11)], 0.04, segments=3)
    fringe(m, "HeadBigodeA", hair, (100, 104, 112, 120, 122), 78, 8, (66, 294), (0.0, 0.08, -0.02))
    # a orelha de abano, o narigão de cavalete, o bigodinho de cavaleiro e o cavanhaque
    for s in (-1, 1):
        m.sphere("HeadNarizA", warm, 0.24, (s * 0.8, y - 0.03, 0.06), (0, s * 24, 0), (0.42, 1.0, 0.86), segments=6, rings=4)
    m.tube("HeadNarizA", warm, [face(0, 0.12, -0.02), face(0, 0.0, 0.24), face(0, -0.16, 0.42), face(0, -0.34, 0.46)], [0.085, 0.13, 0.14, 0.06], segments=6, cap_rings=1)
    for s in (-1, 1):
        lock(m, "HeadBigodeA", hair, [face(s * 0.03, -0.33, 0.08), face(s * 0.25, -0.4, 0.1), face(s * 0.5, -0.34, 0.12), face(s * 0.66, -0.12, 0.26), Vector((s * 0.66, y + 0.06, -0.62))], [0.05, 0.085, 0.065, 0.04, 0.012], 5)
    lock(m, "HeadBigodeA", hair, [face(0, -0.62, -0.02), face(0, -0.76, 0.12), Vector((0, y - 1.02, -0.72))], [0.1, 0.13, 0.02], 6)
    patch(m, "HeadBocaA", MOUTH, smile(0, -0.52, 0.18, 0.05, 0.1, 6), 0.06, rings=1, edge=0.03)
    shut(m, "HeadPiscaA", skin, on)
    for s in (-1, 1):  # a pálpebra caída, de quem já viu de tudo
        lid(m, "HeadNarizA", warm, s * 0.235, 0.1, 0.205, 0.25, dome(s * 0.235, 0.1, 0.205, 0.25, 0.18), 0.5, -0.02, 0.035, 7)
    brows(m, hair, 0.27, 0.42, 0.18, 0.045, 0.05, -0.1, 0.06, 0.14, mark="A")
    # a estopa no bolso de trás
    hip = who.at(0.36, 2.0, 0.42)
    lock(m, "HipEstopaA", CREME, [hip, hip + Vector((0.05, 0.05, 0.12)), hip + Vector((0.0, -0.38, 0.19)), hip + Vector((0.09, -0.84, 0.12))], [0.09, 0.15, 0.2, 0.08], 5)
    lock(m, "HipEstopaA", CREME, [hip, hip + Vector((-0.13, 0.02, 0.13)), hip + Vector((-0.24, -0.5, 0.15))], [0.08, 0.13, 0.05], 5)
    # o rodo de limpar vidro, comprido como uma lança: o cabo, a borracha, a esponja e a espuma nela. Em pé ele passa da cabeça
    at, top = who.tool(), 3.9
    m.tube("HandRRodoA", ORANGE, [at @ Vector(p) for p in ((0, -2.3, 0), (0, top, 0))], [0.1, 0.085], segments=6, cap_rings=1)
    m.add("HandRRodoA", ORANGE, lp.shape_box, at @ lp.place((0, top + 0.04, 0)), size=(1.5, 0.18, 0.18), bevel=0.05)
    m.add("HandRBorrachaA", GREASE, lp.shape_box, at @ lp.place((0, top + 0.26, 0.1)), size=(1.64, 0.42, 0.07))
    m.add("HandREsponjaA", YELLOW, lp.shape_box, at @ lp.place((0, top + 0.26, -0.1)), size=(1.44, 0.34, 0.28), bevel=0.08)
    for x, h, z, r in ((-0.44, 0.42, -0.14, 0.17), (-0.18, 0.5, -0.1, 0.13), (0.42, 0.44, -0.12, 0.2)):
        m.sphere("HandREspumaA", WHITE, r, tuple(at @ Vector((x, top + h, z))), segments=8, rings=5)


def luvona(m, who, side):
    """A luva de borracha: a mão gorda, o dedão e o cano largo, fechado por dentro (com a mão muito dobrada, o braço sai dele)."""
    hand = "HandR" if side > 0 else "HandL"
    wrist = who.at(0.97, 1.92, 0)
    x, y = side * (wrist.x + 0.02), wrist.y - 0.3
    m.sphere(hand + "LuvaB", YELLOW, 0.37, (x, y, 0), scale=(0.84, 0.92, 1.0), segments=7, rings=5)
    m.sphere(hand + "LuvaB", YELLOW, 0.17, (x - side * 0.1, y - 0.02, -0.33), (-24, 0, 0), (0.86, 1.25, 0.9), segments=5, rings=4)

    def cuff(bm):
        rings(bm, [[Vector((side * wrist.x + r * math.sin(2 * math.pi * k / 7), wrist.y + h, r * math.cos(2 * math.pi * k / 7))) for k in range(7)] for r, h in ((0.2, -0.12), (0.3, 0.02), (0.35, 0.19), (0.24, 0.15))], (side * wrist.x, wrist.y + 0.08, 0))
    m.add(hand + "LuvaB", YELLOW, cuff)


def bore(m, label, color, tube, radius, n=6):
    """O furo escuro na ponta (cortada reta) de um cano: `tube` = os pontos dele, do começo para a ponta."""
    way = (tube[-1] - tube[-2]).normalized()
    side = way.cross(Vector((0, 1, 0)) if abs(way.y) < 0.9 else Vector((1, 0, 0))).normalized()
    up, at = way.cross(side), tube[-1] + way * 0.006
    ring = [at + (side * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * radius for k in range(n)]
    add_open(m, label, color, lambda bm: bm.faces.new([bm.verts.new(p) for p in ring]), middle=tuple(tube[-2]))


def calibra(m, on):
    who = m.who = Medida("Posto2")
    skin, warm, hair, pink, y = lp.rgb(240, 184, 146), lp.rgb(236, 146, 112), lp.rgb(116, 52, 44), lp.rgb(255, 122, 168), HEAD_Y
    line = (40, 52, 74, 90, 96)
    # a bandana cheia, amarrada em cima com as duas pontas, e as bolinhas. Embaixo, os bobes no cabelo
    shell(m, "HeadCabeloB", hair, (44, 58, 86, 102, 108), 0.05, segments=10, rows=2, tuck=-0.02)
    shell(m, "HeadBandanaB", ORANGE, line, 0.1, segments=11, rows=3, tuck=-0.02, top=0.32)

    cloth_at = glued(m, "HeadBandanaB")
    knot = skull(0, 27, 0.26)
    m.sphere("HeadBandanaB", ORANGE, 0.16, tuple(knot), segments=6, rings=4)
    for s in (-1, 1):
        lock(m, "HeadBandanaB", ORANGE, [knot, knot + Vector((s * 0.26, 0.2, -0.05)), knot + Vector((s * 0.5, 0.52, 0.06))], [0.08, 0.19, 0.05], 5)
    for t, d in ((-38, 30), (38, 30), (-76, 48), (76, 48), (-112, 30), (112, 30), (-150, 62), (150, 62), (180, 30)):
        patch(m, "HeadBolinhaB", CREME, oval(t, d, 6.4 / max(0.35, math.sin(math.radians(d))), 6.4, 5), 0.028, where=cloth_at, rings=1, edge=0.012, middle=(0, HEAD_Y, 0))
    for t, d, long in ((0, 8, 0.56), (180, 17, 0.62), (180, 40, 0.5)):
        bun(m, "HeadBobeB", pink, long, 0.13, tuple(skull(t, d, 0.02)), segments=5, soft=0)
    # o rolo da franja e a trança grossa caindo nas costas, para o lado
    lock(m, "HeadCabeloB", hair, [face(-0.42, 0.55, 0.02), face(-0.06, 0.7, 0.12), face(0.42, 0.57, 0.02)], [0.08, 0.16, 0.07], 6)
    for x, h, z, r in ((-0.3, -0.12, 0.76, 0.28), (-0.43, -0.44, 0.95, 0.27), (-0.6, -0.77, 1.0, 0.25), (-0.8, -1.06, 0.97, 0.22)):
        m.sphere("HeadCabeloB", hair, r, (x, y + h, z), (0, 0, -24), (1.0, 0.82, 0.92), segments=6, rings=4)
    m.cylinder("HeadLacoB", YELLOW, 0.15, 0.16, (-0.93, y - 1.23, 0.95), (0, 0, -38), segments=6)
    lock(m, "HeadCabeloB", hair, [Vector((-0.93, y - 1.23, 0.95)), Vector((-1.08, y - 1.4, 0.95)), Vector((-1.3, y - 1.46, 0.98))], [0.09, 0.17, 0.03], 5)
    # o rosto: a bochecha suja, o nariz de botão, o sorriso de lado e os cílios
    nose = face(0, -0.16)
    m.sphere("HeadNarizB", warm, 0.15, (0, nose.y, nose.z - 0.07), scale=(1.15, 0.9, 1.0), segments=6, rings=4)
    patch(m, "HeadCabeloB", hair, splat(-0.48, -0.22, 0.13, 9, 0.4), 0.03, rings=1, edge=0.014)
    patch(m, "HeadBocaB", MOUTH, smile(0.08, -0.41, 0.28, 0.08, 0.15, 6), 0.08, rings=1, edge=0.03)
    patch(m, "HeadLacoB", YELLOW, [(0.12, -0.36), (0.24, -0.345), (0.23, -0.44), (0.13, -0.45)], 0.12, rings=1, edge=0.1)  # (o dente de ouro)
    shut(m, "HeadPiscaB", skin, on)
    for s in (-1, 1):
        for a in (24, 52):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            m.sweep("HeadCabeloB", hair, [face(s * (0.235 + 0.19 * c), 0.1 + 0.235 * d, 0.05), face(s * (0.235 + 0.36 * c), 0.1 + 0.4 * d, 0.07)], [0.05, 0.012], segments=3)
    brows(m, lp.rgb(84, 34, 36), 0.25, 0.425, 0.15, 0.062, 0.05, -0.13, 0.06, 0.15, mark="B")
    for s in (-1, 1):
        luvona(m, who, s)
    # a pistola da bomba: o punho, o bico de metal, a guarda do gatilho e o pedaço de mangueira arrancado (as duas pontas cortadas retas, com o furo: não pode parecer faca)
    at = who.tool()

    def pos(*rows):
        return [at @ Vector(p) for p in rows]
    m.tube("HandRBombaB", lp.rgb(226, 54, 46), pos((0, -0.42, 0.0), (0, 0.42, 0.0), (0, 0.86, 0.04)), [0.17, 0.2, 0.25], segments=7, cap_rings=1)
    m.sweep("HandRBombaB", lp.rgb(226, 54, 46), pos((0, 0.6, -0.14), (0, 0.5, -0.5), (0, -0.2, -0.5), (0, -0.38, -0.1)), 0.06, segments=4)
    m.add("HandRMangueiraB", GREASE, lp.shape_cylinder, at @ lp.place((0, 1.0, 0.04)), length=0.16, radius=0.34, segments=8)
    spout, end = pos((0, 0.95, 0.04), (0, 1.32, 0.08), (0, 1.62, -0.08), (0, 1.74, -0.42)), pos((0.63, -1.05, -0.85), (0.76, -0.84, -0.9))
    m.sweep("HandRBicoB", STEEL, spout, [0.13, 0.12, 0.12, 0.135], segments=6)
    bore(m, "HandRMangueiraB", GREASE, spout, 0.095)
    m.tube("HandRMangueiraB", GREASE, pos((0, -0.36, 0), (0.0, -0.74, 0.05), (0.06, -1.12, -0.06), (0.18, -1.36, -0.34), (0.38, -1.34, -0.68), (0.64, -1.04, -0.86)), [0.12] + [0.13] * 5, segments=5, cap_rings=1)
    m.sweep("HandRBicoB", STEEL, end, 0.18, segments=6)
    bore(m, "HandRMangueiraB", GREASE, end, 0.12)


def posto():
    m = Gente("SegPosto", 2 * LOJA_TRIS)
    on = macacao(m)
    gasosa(m, on)
    calibra(m, on)
    return Medida().settle(m)


# ---------------------------------------------------------------------------
# Seu Plantão
# ---------------------------------------------------------------------------

def plaid(m, label, base, line, grid, rows, cols, thick, middle):
    """O cobertor xadrez: grid = linhas de pontos do lado de fora, da gola para a barra; rows e cols = as faixas que são listra (na cor `line`, no rótulo que acaba
    em Listra). O avesso é liso e tem menos pontos."""
    out = [[Vector(p) for p in row] for row in grid]
    inner = [[p - Vector((p.x - middle[0], 0, p.z - middle[1])).normalized() * thick for p in row] for row in out]
    down, wide = len(out) - 1, len(out[0]) - 1

    def cells(bm, spots):
        made = {}

        def v(j, i):
            if (j, i) not in made:
                made[j, i] = bm.verts.new(out[j][i])
            return made[j, i]
        for j, i in spots:
            bm.faces.new((v(j, i), v(j, i + 1), v(j + 1, i + 1), v(j + 1, i)))

    def blocks(marks, n):
        """Os pedaços entre as listras: [[0], [2, 3], ...]."""
        groups = [[]]
        for k in range(n):
            if k in marks:
                groups.append([])
            else:
                groups[-1].append(k)
        return [g for g in groups if g]

    def back(bm):
        few_j, few_i = sorted({round(down * k / 3) for k in range(4)}), sorted({round(wide * k / 4) for k in range(5)})
        for a, b in zip(few_j, few_j[1:]):
            for c, d in zip(few_i, few_i[1:]):
                bm.faces.new([bm.verts.new(inner[j][i]) for j, i in ((a, d), (a, c), (b, c), (b, d))])
        lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

    def rim(bm, u, w):
        a, b = [[bm.verts.new(p) for p in row] for row in (u, w)]
        for k in range(len(a) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    # cada quadrado é uma ilha: um por vez, para todos olharem para fora
    half = down // 2
    for js in blocks(rows, down):
        for is_ in blocks(cols, wide):
            add_open(m, label, base, cells, middle=(middle[0], out[js[0]][0].y, middle[1]), spots=[(j, i) for j in js for i in is_])
    add_open(m, label + "Listra", line, cells, middle=(middle[0], out[half][0].y, middle[1]), spots=[(j, i) for j in range(down) for i in range(wide) if j in rows or i in cols])
    add_open(m, label, base, back, middle=(0, out[half][0].y, 20))
    # as beiradas: a dos lados olha para longe do pano e a de baixo, para o chão
    for i, beside in ((0, 1), (wide, wide - 1)):
        add_open(m, label, base, rim, middle=tuple(out[half][i] + (out[half][beside] - out[half][i]) * 3), u=[row[i] for row in out], w=[row[i] for row in inner])
    add_open(m, label, base, rim, middle=(middle[0], out[down][0].y + 9, out[down][wide // 2].z), u=out[down], w=inner[down])


def pato(m, who, yellow, orange):
    """A pantufa de pato, no pé direito: cobre o sapato inteiro, com a cabeça na ponta, o bico e o topetinho."""
    x = who.at(0.39, 0, 0).x
    m.sphere("FootRPantufa", yellow, 1, (x, 0.33, -0.04), scale=(0.44, 0.27, 0.66), segments=7, rings=4)
    m.sphere("FootRPantufa", yellow, 1, (x, 0.47, -0.54), scale=(0.39, 0.38, 0.36), segments=8, rings=5)
    lock(m, "FootRPantufa", yellow, [(x, 0.8, -0.5), (x + 0.03, 0.98, -0.4), (x + 0.17, 1.06, -0.27)], [0.11, 0.1, 0.02], 3)
    m.sphere("FootRBico", orange, 1, (x, 0.39, -0.91), (8, 0, 0), (0.25, 0.08, 0.2), segments=6, rings=3)

    def on(u, v, g=0.0):
        return Vector((x + u, 0.47 + v, -0.54 - 0.36 * math.sqrt(max(0.02, 1 - (u / 0.39) ** 2 - (v / 0.38) ** 2)) - g))
    for s in (-1, 1):
        patch(m, "FootROlho", lp.rgb(40, 32, 44), oval(s * 0.17, 0.13, 0.058, 0.09, 6), 0.035, where=on, rings=1, edge=-0.02, middle=(x, 0.47, -0.4))


def studs(m, label, color, at, spots, w, h, tall=0.07, n=4):
    """Botões saltados na barriga do controle (+Z do quadro dele), sem o fundo: spots = [(x, y)]."""
    for x, y in spots:
        def shape(bm, x=x, y=y):
            turns = [2 * math.pi * (k + 0.5) / n for k in range(n)]
            reach = 1 / math.cos(math.pi / n)
            rings_ = [[bm.verts.new(at @ Vector((x + w * k * reach * math.cos(t), y + h * k * reach * math.sin(t), z))) for t in turns] for k, z in ((1.0, 0.13), (0.8, 0.165 + tall))]
            for i in range(n):
                bm.faces.new((rings_[0][i], rings_[0][(i + 1) % n], rings_[1][(i + 1) % n], rings_[1][i]))
            bm.faces.new(rings_[1])
        add_open(m, label, color, shape, middle=tuple(at @ Vector((x, y, 0))))


def drip(m, label, color, at, radius, rim, drops):
    """O que transbordou de uma caneca redonda (de pé no quadro `at`, com a borda em `rim`): sai de dentro, incha por cima da borda e desce colado na parede, em
    línguas. drops = [(grau em volta, a partir de -Z, e até que altura desce ali)]; a primeira e a última morrem na borda."""
    rows = ([], [], [])
    for i, (turn, low) in enumerate(drops):
        fat, a = 0.0 if i in (0, len(drops) - 1) else 0.06, math.radians(turn)
        for row, r, h in zip(rows, (radius - 0.12, radius + 0.01 + fat * 0.5, radius + 0.015), (rim - 0.1 + fat, rim + fat, low)):
            row.append(at @ Vector((r * math.sin(a), h, -r * math.cos(a))))

    def shape(bm):
        made = [[bm.verts.new(p) for p in row] for row in rows]
        for a, b in zip(made, made[1:]):
            for i in range(len(drops) - 1):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    add_open(m, label, color, shape, middle=tuple(at @ Vector((0, rim - 1.0, 0))))


def plantao():
    m, who = Gente("SegPlantao"), Medida("Plantao")
    skin, warm, tired, hair = lp.rgb(244, 204, 172), lp.rgb(232, 150, 128), lp.rgb(182, 132, 134), lp.rgb(74, 50, 56)
    night, line, pink = lp.rgb(106, 62, 146), lp.rgb(255, 206, 104), lp.rgb(255, 84, 158)
    y = HEAD_Y
    # o cabelo de travesseiro: amassado de um lado e em pé do outro, com os tufos todos caindo para o mesmo lado
    shell(m, "HeadCabelo", hair, (46, 60, 84, 100, 108), 0.07, segments=10, rows=2, tuck=-0.02)
    for a, b, c, thick in ((skull(150, 22, -0.08), (0.1, 0.4, 0.06), (0.42, 0.72, 0.12), 0.27), (skull(-160, 30, -0.06), (0.06, 0.34, 0.1), (0.3, 0.56, 0.2), 0.24), (skull(112, 54, -0.06), (0.3, 0.16, 0.04), (0.6, 0.42, 0.04), 0.24),
                           (skull(26, 24, 0.0), (-0.16, 0.05, -0.28), (-0.4, -0.02, -0.42), 0.2)):
        lock(m, "HeadCabelo", hair, [a, a + Vector(b), a + Vector(c)], [thick, thick * 0.86, 0.05], 5)
    # o olho pesado: a olheira embaixo e a pálpebra caída, mais de um lado
    for s, low, cut in ((-1, -0.01, 0.12), (1, 0.03, 0.36)):
        x, h, w, tall = s * 0.24, 0.08, 0.215, 0.25
        patch(m, "HeadOlheira", tired, oval(x, h - 0.11, w * 1.12, tall * 1.06, 9), 0.035, rings=1, edge=0.0)
        on = eye(m, x, h, w, tall, 0.18, (s * 0.2, low, 0.082, 0.1), n=10)
        lid(m, "HeadOlheira", tired, x, h, w, tall, on, cut, 0.03, 0.035, 7)
        if s > 0:
            wink(m, skin, x, h, w, tall, on)
    brows(m, hair, 0.26, 0.44, 0.16, 0.055, 0.07, -0.12, 0.06, 0.15, segments=3)
    nose = face(0, -0.17)
    m.sphere("HeadNariz", warm, 0.18, (0, nose.y, nose.z - 0.09), scale=(1.1, 0.92, 1.0), segments=7, rings=4)
    m.sphere("HeadNariz", warm, 0.2, (0.74, y - 0.12, 0.06), scale=(0.5, 1.0, 0.8), segments=5, rings=4)
    patch(m, "HeadBoca", MOUTH, smile(0.08, -0.46, 0.2, 0.02, 0.13, 6), 0.055, rings=1, edge=0.022)
    # o fone que escorregou: uma concha no queixo, a outra na têmpora, e o microfone perdido na bochecha
    arc = [skull(90 if a > 0 else -90, abs(a), 0.16) for a in (-112, -78, -44, -14, 16, 46, 72)]
    m.sweep("HeadFone", pink, arc, 0.08, segments=4, caps=False)
    for a in (-112, 72):
        bun(m, "HeadFone", pink, 0.3, 0.3, tuple(skull(90 if a > 0 else -90, abs(a), 0.12)), (0, 0, 90 - a), segments=7)
    m.sweep("HeadFone", pink, [skull(-90, 112, 0.18) + Vector((0, -0.08, -0.2)), face(-0.66, -0.42, 0.26), face(-0.46, -0.44, 0.14)], 0.05, segments=3, caps=False)
    m.sphere("HeadFone", pink, 0.1, tuple(face(-0.42, -0.44, 0.13)), segments=5, rings=3)
    # o cobertor xadrez amarrado no pescoço, feito capa de herói
    cape = Loft([(1.06, 1.16, 1.18, 0, 0.12), (1.7, 1.12, 0.98, 0, 0.08), (2.4, 1.06, 0.78, 0, 0.04), (2.95, 1.04, 0.62), (3.3, 1.02, 0.54), (3.42, 0.9, 0.54), (3.53, 0.56, 0.52)], 2.4)
    heights = (3.53, 3.42, 3.28, 2.86, 2.72, 2.04, 1.9, 1.24, 1.1)
    open_at = [(1.1, 116), (2.3, 112), (2.86, 106), (3.1, 88), (3.28, 38), (3.42, 12), (3.53, 6)]
    across = (-1, -0.72, -0.6, -0.2, -0.05, 0.05, 0.2, 0.6, 0.72, 1)
    grid = []
    for h in heights:
        fall, turns = max(0.0, (3.1 - h) / 2) ** 1.5, [180 + u * (180 - curve(open_at, h)) for u in across]
        over = 0.07 * (h > 3.2)  # (por cima do ombro ele sobe um pouco, para a manga caber embaixo)
        grid.append([cape.point(t, h, 0.1 * fall * math.sin(8.5 * u + 0.6)) + Vector((0, over * abs(math.sin(math.radians(t))) - 0.16 * fall * abs(u) ** 3, 0)) for u, t in zip(across, turns)])
    plaid(m, "TorsoCobertor", night, line, grid, (3, 5, 7), (1, 4, 7), 0.08, (0, 0))
    knot = Vector((0.0, 3.34, -0.58))
    m.sphere("TorsoCobertor", night, 0.18, tuple(knot), scale=(1.1, 0.9, 0.9), segments=5, rings=4)
    for dx, dy in ((-0.34, -0.42), (0.26, -0.52)):
        lock(m, "TorsoCobertor", night, [knot, knot + Vector((dx * 0.6, dy * 0.45, -0.1)), knot + Vector((dx, dy, -0.02))], [0.08, 0.15, 0.05], 4)
    # uma pantufa de pato e uma bota: vestiu no escuro
    pato(m, who, lp.rgb(255, 212, 62), lp.rgb(255, 132, 36))
    boot, x = lp.rgb(92, 62, 54), -who.at(0.385, 0, 0).x
    m.add("ShinLBota", boot, lambda bm: rings(bm, [[Vector((x + r * math.sin(2 * math.pi * k / 7), h, r * 1.06 * math.cos(2 * math.pi * k / 7))) for k in range(7)] for r, h in ((0.25, 0.4), (0.33, 0.98), (0.37, 1.12), (0.2, 1.08))]))
    # a caneca, na mão esquerda pela asa, com o café pulando para fora e escorrendo
    mid = lp.place(tuple(who.at(-1, 1.65, 0)), (-90, 0, 0)) @ lp.place((0.5, 0.06, 0))
    coffee = lp.rgb(112, 62, 36)
    m.add("HandLCaneca", CREAM, lp.shape_lathe, mid, profile=[(0, -0.32), (0.28, -0.32), (0.34, -0.2), (0.34, 0.34), (0.28, 0.34), (0.27, 0.14)], segments=8)
    m.sweep("HandLCaneca", CREAM, [mid @ Vector(p) for p in ((-0.3, 0.2, 0), (-0.56, 0.2, 0), (-0.56, -0.18, 0), (-0.3, -0.18, 0))], 0.07, segments=4, caps=False)
    add_open(m, "HandLCafe", coffee, lambda bm: bm.faces.new([bm.verts.new(mid @ Vector((0.312 * math.cos(math.pi * k / 3), 0.2, 0.312 * math.sin(math.pi * k / 3)))) for k in range(6)]), middle=tuple(mid @ Vector((0, 0, 0))))
    drip(m, "HandLCafe", coffee, mid, 0.34, 0.34, ((-46, 0.3), (-34, 0.2), (-32, 0.0), (-21, -0.11), (-10, 0.0), (-8, 0.19), (6, 0.21), (8, 0.09), (17, 0.02), (26, 0.09), (28, 0.21), (44, 0.22), (60, 0.3)))
    # o controle remoto gigante, de barriga (os botões) para +Z
    at, dark, red = who.tool(), lp.rgb(58, 48, 78), lp.rgb(255, 62, 62)
    slab = Loft([(-0.42, 0.16, 0.11), (0.3, 0.2, 0.14), (0.66, 0.35, 0.16), (2.16, 0.42, 0.17), (2.27, 0.34, 0.1)], 4)
    m.add("HandRControle", dark, slab.shape, at, segments=8)
    m.sphere("HandRBotao", red, 0.16, tuple(at @ Vector((0, 2.26, 0))), segments=6, rings=3)
    studs(m, "HandRBotao", red, at, ((0, 1.88),), 0.16, 0.16, 0.1, 6)
    studs(m, "HandRTecla", WHITE, at, [(u, v) for u in (-0.17, 0.17) for v in (1.48, 1.2, 0.92)], 0.12, 0.095)
    return who.settle(m)


PEOPLE = [pasteleiro, salva_vidas, posto, plantao]


def build():
    return [f() for f in PEOPLE]


if __name__ == "__main__":
    lp.run(build)
