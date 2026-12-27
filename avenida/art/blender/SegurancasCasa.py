"""Os cinco seguranças que as pessoas compram para a casa delas (Config.KeeperLook.People), no corpo redondo do povo da rua.

  CasZe          Seu Zé, o porteiro dorminhoco: o quepe torto, o bigodão, a pança que abriu a camisa, o molho de chaves e a lanternona
  CasNeide       Dona Neide, a vovó do chinelo: o coque de grampos cruzados, os óculos de gatinho, a saia rodada e as pantufas de coelho
  CasTonhao      Tonhão, o segurança de balada: o ombro de armário, a mãozona, a perna fina, o cordão com cadeado e o palito de dente
  CasTrovao      El Trovão, o lutador mascarado: a máscara de raio, a capa, o cinturão, o punho enfaixado e a bota de cadarço
  CasCavaleiro   o Cavaleiro Dourado: a armadura inteira, o elmo de penacho, o martelão de bife e o escudo

São as mesmas pessoas do GuardasCasa.py (as cores, a roupa, as armas e a cara vêm de lá): o que mudou é o que estava embaixo, que era o boneco de blocos.
O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada um; o rótulo diz o membro. As
contas de cabeça, olho e pano são as dos ladrões rivais (Ladroes.py) e das lojas (SegurancasLoja.py), no mesmo jeito: aqui se desenha no tamanho FINAL
(Medida) e no fim a conta volta para o boneco padrão, que é o que o jogo recebe e estica.
O rosto: HeadPisca e HeadPiscaRisco (o olho fechado da pancada) e HeadBrava (a sobrancelha de bravo) ficam escondidos até a hora; HeadSobra é a de sempre e
HeadBoca é a que abre no grito. O que voa no nocaute (Hat, na ficha) tem cabeça por baixo.
A arma vai na mão direita, desenhada do cabo (a origem) para a ponta (+Y), e encaixada no lugar do Tool da ficha; a mão fecha em volta dela (punho).

Rodar: python3 avenida/art/blender/build_all.py SegurancasCasa      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=casa)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import GuardasCasa as Casa  # noqa: E402
import lowpoly as lp  # noqa: E402
import SegurancasLoja as Loja  # noqa: E402
from GuardasCasa import C, COURO, CREAM, GOLD, INK  # noqa: E402
from Ladroes import MOUTH, UP, curve, dome, eye, hem, lid, stripe, wink  # noqa: E402
from mathutils import Vector  # noqa: E402
from Pedestres import BELLY, FORE, HEAD_Y, HIPS, LEG, Loft, SHIN, SLEEVE, TORSO, add_open, band, face, fringe, lock, oval, patch, skull, wrap  # noqa: E402
from SegurancasElite import NaMao  # noqa: E402

CASA_TRIS = 2600  # o que é só de cada um, com a arma: é um por casa (o boneco de blocos tinha até 3.600)

# altura, largura e cabeça de cada um: as do Config.KeeperLook (o test_segurancas_casa.py confere)
SIZES = {"Ze": (0.88, 1.15, 1.06), "Neide": (0.8, 0.94, 1.06), "Tonhao": (1.22, 1.3, 0.92), "Trovao": (1.04, 1.24, 1.02), "Cavaleiro": (1.2, 1.08, 1.0)}
GRIP, TURN = (1, 1.65, 0), (-90, 0, 0)  # o Tool da ficha: onde fica o cabo no boneco em pé e o giro (deitado, apontando para a frente)


class Medida(Loja.Medida):
    """O tamanho de cada um desta turma."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Gente(Loja.Gente):
    """Uma pessoa da casa: cada rótulo é uma peça para cada cor dele. As mãos têm a sombra macia (os dedos são tubos de poucos lados)."""

    def __init__(self, name):
        super().__init__(name, CASA_TRIS)
        self.rounded = ("HandRMao", "HandLMao")


class Quadro:
    """Desenha com tudo girado e posto por uma matriz (o quepe torto, o molho de chaves)."""

    def __init__(self, m, at):
        self.m, self.at = m, at

    def p(self, x, y, z):
        return self.at @ Vector((x, y, z))

    def add(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, material="", **kw):
        self.m.add(label, color, shape, self.at @ lp.place(pos, rot, scale), material, **kw)

    def open(self, label, color, builder, middle=(0, 0, 0), material=""):
        def turned(bm):
            builder(bm)
            lp.bmesh.ops.transform(bm, matrix=self.at, verts=bm.verts)
        add_open(self.m, label, color, turned, material, middle=tuple(self.p(*middle)))


# ---------------------------------------------------------------------------
# ajudantes
# ---------------------------------------------------------------------------

def sticker(m, label, color, outline, where, high=0.05, inside=0.84, sink=0.02, material=""):
    """Um desenho fofo colado na superfície where(x, y, para fora): a beirada enterrada, a borda e o miolo chato (3 triângulos por ponto)."""
    cx, cy = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)

    def shape(bm):
        a = [bm.verts.new(where(x, y, -sink)) for x, y in outline]
        b = [bm.verts.new(where(cx + (x - cx) * inside, cy + (y - cy) * inside, high * 0.85)) for x, y in outline]
        c = bm.verts.new(where(cx, cy, high))
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
            bm.faces.new((b[i], b[j], c))
    add_open(m, label, color, shape, material, middle=tuple(Vector(where(cx, cy, 0)) * 2 - Vector(where(cx, cy, 1))))


def moved(outline, x, y, turn=0.0, k=1.0):
    """O contorno levado para (x, y), girado e aumentado."""
    c, s = math.cos(math.radians(turn)) * k, math.sin(math.radians(turn)) * k
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in outline]


def ribbon(m, label, color, where, rows, high=0.02):
    """Uma tira chata colada na superfície: rows = [(y, de x, até x)]."""
    def shape(bm):
        made = [[bm.verts.new(where(x, y, high)) for x in (a, b)] for y, a, b in rows]
        for u, w in zip(made, made[1:]):
            bm.faces.new((u[0], u[1], w[1], w[0]))
    y, a, b = rows[len(rows) // 2]
    add_open(m, label, color, shape, middle=tuple(Vector(where((a + b) / 2, y, 0)) * 2 - Vector(where((a + b) / 2, y, 1))))


def punho(m, label, color, who, side, hold=0.17, k=1.0, segments=6):
    """A mão fechada no cabo: as costas da mão, três dedos que dão a volta por baixo do cabo e o dedão que passa por cima. O cabo (de raio `hold`) corre de trás
    para a frente, no lugar do Tool da ficha."""
    c, up = who.at(side * GRIP[0], GRIP[1], 0), who.at(0, 1.92, 0).y - who.at(0, GRIP[1], 0).y
    thick = 0.112 * k
    r = hold + thick * 0.72

    def on(angle, z, far=1.0):
        a = math.radians(angle)
        return c + Vector((side * r * far * math.cos(a), r * far * math.sin(a), z))
    m.sphere(label, color, 1.0, tuple(c + Vector((side * (r * 0.62), up * 0.42, 0.02))), (0, 0, side * 16), (0.17 * k, 0.24 * k, 0.33 * k), segments=6, rings=4)
    for i, long in ((-1, -200), (0, -212), (1, -196)):
        z = i * thick * 1.86
        m.tube(label, color, [on(28, z), on(-48, z, 1.06), on(-122, z, 1.04), on(long, z)], [thick * 0.96, thick * 1.04, thick, thick * 0.86], segments=segments, cap_rings=1)
    m.tube(label, color, [on(52, -0.2 * k, 1.05), on(98, -0.36 * k, 1.1), on(158, -0.38 * k, 1.12)], [thick * 1.1, thick * 1.08, thick * 0.86], segments=segments, cap_rings=1)


def solta(m, label, color, who, side, k=1.0, segments=6, curl=1.0):
    """A mão vazia, meio aberta: a palma, três dedos curvados para dentro e o dedão na frente."""
    wrist = who.at(side * 0.97, 1.92, 0)
    x, y = wrist.x + side * 0.02, wrist.y - 0.2 * k
    m.sphere(label, color, 1.0, (x, y, 0), (0, 0, 0), (0.19 * k, 0.25 * k, 0.29 * k), segments=6, rings=4)
    for z, long in ((-0.2, 0.2), (0.0, 0.25), (0.2, 0.18)):
        m.tube(label, color, [(x + side * 0.03 * k, y - 0.13 * k, z * 0.95 * k), (x, y - (0.17 + long * 0.55) * k, z * 1.06 * k), (x - side * 0.15 * curl * k, y - (0.19 + long * 0.86) * k, z * k)], [0.12 * k, 0.12 * k, 0.1 * k],
               segments=segments, cap_rings=1)
    m.tube(label, color, [(x - side * 0.02, y + 0.09 * k, -0.2 * k), (x - side * 0.08 * k, y - 0.08 * k, -0.38 * k), (x - side * 0.13 * k, y - 0.25 * k, -0.4 * k)], [0.11 * k, 0.108 * k, 0.085 * k], segments=segments, cap_rings=1)


# ---------------------------------------------------------------------------
# Seu Zé
# ---------------------------------------------------------------------------

SKIN_ZE, LILAC = Casa.PELE_ZE, C("2B2F55")


def quepe(m):
    """O quepe torto do porteiro: a cinta escura, a copa alta na frente, o cordão e o distintivo de casinha, e a pala levantada (o olho aparece)."""
    q, dark = Quadro(m, lp.place((0.07, HEAD_Y + 0.75, 0.05), (8, 0, 12))), C("23264A")
    crown = [(0.04, 0.78, 0.75), (0.17, 1.02, 0.98), (0.33, 1.12, 1.07), (0.48, 0.99, 0.94), (0.55, 0.56, 0.54)]

    def on(turn, y, g=0.0):
        row = next((a, b, (y - a[0]) / (b[0] - a[0])) for a, b in zip(crown, crown[1:]) if y <= b[0])
        rx, rz = (row[0][i] + (row[1][i] - row[0][i]) * row[2] for i in (1, 2))
        x, z = (rx + g) * math.sin(math.radians(turn)), -(rz + g) * math.cos(math.radians(turn))
        return Vector((x, y + 0.62 * max(0.0, y - 0.04) * max(0.0, 0.3 - z), z))

    def ring(bm, pts):
        return [bm.verts.new(p) for p in pts]
    turns = [360 * i / 14 for i in range(14)]

    def top(bm):
        Loja.rings(bm, [[on(t, y) for t in turns] for y, _, _ in crown], on(0, 0.55) * 0.0 + Vector((0, 0.66, 0.02)))
    q.open("HeadQuepe", Casa.MARINHO, top, (0, 0.2, 0))

    def round_(bm):
        Loja.rings(bm, [[Vector((rx * math.sin(math.radians(t)), y, -rz * math.cos(math.radians(t)))) for t in turns] for y, rx, rz in ((-0.27, 0.64, 0.6), (-0.21, 0.755, 0.715), (0.06, 0.775, 0.745))])
    q.open("HeadPala", dark, round_)

    def peak(bm):
        rows = [[], [], [], []]
        for i in range(7):
            u = i / 3 - 1
            a = math.radians(66 * u)
            base = Vector((0.73 * math.sin(a), -0.15, -0.69 * math.cos(a)))
            tip = base + Vector((0, -0.03 - 0.09 * u * u, -0.44 * (1 - abs(u) ** 2.4) - 0.02))
            for row, p in zip(rows, (base, tip, tip - Vector((0, 0.06, 0)), base - Vector((0, 0.06, 0)))):
                row.append(bm.verts.new(p))
        for a, b in zip(rows, rows[1:] + rows[:1]):
            for i in range(6):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        for i in (0, 6):
            bm.faces.new([row[i] for row in rows])
    q.add("HeadPala", dark, peak)
    cord = [[on(t, 0.05, 0.0) + Vector((0, dy, 0)) + Vector((math.sin(math.radians(t)), 0, -math.cos(math.radians(t)))) * out for t in turns] for dy, out in ((-0.06, 0.0), (0.0, 0.065), (0.07, 0.03))]
    q.open("HeadCordao", GOLD, lambda bm: Loja.rings(bm, cord))

    def front(x, y, g=0.0):
        return q.at @ on(math.degrees(math.asin(max(-1, min(1, x / 1.05)))), y, g)
    sticker(m, "HeadCordao", GOLD, oval(0, 0.235, 0.27, 0.185, 10), front, 0.07)
    house = [(-0.13, -0.105), (0.13, -0.105), (0.13, 0.01), (0.175, 0.01), (0.0, 0.12), (-0.175, 0.01), (-0.13, 0.01)]
    sticker(m, "HeadPala", dark, moved(house, 0, 0.235), lambda x, y, g=0.0: front(x, y, g + 0.05), 0.045, 0.94)
    ribbon(m, "HeadCordao", GOLD, front, [(0.15, -0.045, 0.045), (0.23, -0.045, 0.045)], 0.105)


def cara_ze(m):
    """A cara do Seu Zé: um olho quase fechado e o outro espiando, o narigão, o bigodão branco de pontas viradas e a caneta na orelha. Embaixo do quepe, a careca."""
    warm, white, y = C("E3886B"), Casa.PELO, HEAD_Y
    for s, cut, low in ((-1, 0.08, 0.02), (1, 0.42, 0.05)):
        x, h, w, tall = s * 0.23, 0.1, 0.2, 0.24
        on = eye(m, x, h, w, tall, 0.17, (s * 0.19, h - 0.08 + low, 0.082, 0.095), n=11)
        lid(m, "HeadNariz", warm, x, h, w, tall, on, cut, 0.03, 0.055, 7, 1.15)
    wink(m, SKIN_ZE, x, h, w, tall, on)
    # as sobrancelhas de escova, uma mais alta que a outra
    for s, up in ((-1, -0.03), (1, 0.05)):
        lock(m, "HeadSobra", white, [face(s * 0.06, 0.38 + up, 0.05), face(s * 0.27, 0.48 + up, 0.08), face(s * 0.52, 0.36 + up, 0.06)], [0.085, 0.12, 0.045], 5)
        lock(m, "HeadBrava", white, [face(s * 0.05, 0.27, 0.14), face(s * 0.26, 0.42, 0.11), face(s * 0.52, 0.5, 0.06)], [0.095, 0.12, 0.045], 5)
    # o narigão, as bochechas e as orelhas
    nose = face(0, -0.18)
    m.sphere("HeadNariz", warm, 0.2, (0, nose.y, nose.z - 0.12), scale=(1.14, 0.96, 1.0), segments=7, rings=5)
    for s in (-1, 1):
        patch(m, "HeadNariz", warm, oval(s * 0.52, -0.16, 0.13, 0.1, 7), 0.04, rings=1, edge=-0.01)
        m.sphere("HeadNariz", warm, 0.21, (s * 0.76, y - 0.04, 0.05), (0, s * 20, 0), (0.42, 1.0, 0.8), segments=5, rings=4)
        # o bigode: sai de baixo do nariz, engorda, cai e vira a ponta para cima
        lock(m, "HeadBigode", white, [face(s * 0.0, -0.26, 0.1), face(s * 0.27, -0.32, 0.16), face(s * 0.56, -0.46, 0.15), Vector((s * 0.86, y - 0.38, -0.5)), Vector((s * 1.0, y - 0.1, -0.46))], [0.13, 0.2, 0.17, 0.1, 0.02], 6)
        lock(m, "HeadBigode", white, [face(s * 0.1, -0.38, 0.1), face(s * 0.34, -0.52, 0.12), face(s * 0.54, -0.72, 0.1)], [0.1, 0.13, 0.03], 5)
        # o cabelo que sobrou, estufado em cima da orelha
        lock(m, "HeadBigode", white, [skull(s * 74, 74, 0.03), skull(s * 98, 78, 0.12), skull(s * 122, 90, 0.05)], [0.1, 0.17, 0.08], 5)
    fringe(m, "HeadBigode", white, (100, 100, 100, 112, 120), 66, 7, (96, 264), (-0.02, 0.1, -0.04))
    for x, tip in ((-0.08, -0.26), (0.06, 0.2)):
        lock(m, "HeadBigode", white, [(x, y + 0.785, 0.05), (x + (tip - x) * 0.3, y + 1.0, 0.04), (tip, y + 1.08, 0.0)], [0.035, 0.03, 0.012], 3)
    patch(m, "HeadBoca", MOUTH, oval(0.0, -0.55, 0.13, 0.09, 8), 0.05, rings=1, edge=-0.01)
    m.tube("HeadCaneta", C("2F6BFF"), [Vector((0.9, y + 0.13, 0.5)), Vector((0.93, y + 0.3, -0.62))], [0.055, 0.05], segments=5, cap_rings=1)


def camisa_ze(m, who, body):
    """A camisa que já não fecha: a pança aparece embaixo, com o umbigo; o botão que vai voar, a gravata curtinha, o café e o radinho no bolso."""
    shade, coffee, mid = Casa.CAMISA2, C("A9713F"), (0, 2.3, 0)
    # a pança: só a parte que sai da camisa
    heart, half = Vector((0, 2.0, -0.26)), Vector((0.74, 0.37, 0.73))

    def gut(turn, up, g=0.0):
        a, b = math.radians(turn), math.radians(up)
        return heart + Vector(((half.x + g) * math.sin(a) * math.cos(b), (half.y + g) * math.sin(b), -(half.z + g) * math.cos(a) * math.cos(b)))

    def shape(bm):
        rows = [[bm.verts.new(gut(-84 + 21 * i, up)) for i in range(9)] for up in (-84, -52, -22, 8, 42)]
        for a, b in zip(rows, rows[1:]):
            for i in range(8):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    add_open(m, "TorsoPele", SKIN_ZE, shape, middle=tuple(heart))
    navel = [gut(6.5 * math.cos(a), -17 + 11 * math.sin(a), 0.012) for a in (2 * math.pi * k / 7 for k in range(7))]
    add_open(m, "TorsoCafe", coffee, lambda bm: bm.faces.new([bm.verts.new(p) for p in navel]), middle=tuple(heart))
    # a barra da camisa, subindo no meio, a carreira de botões e o pano repuxado
    m.tube("TorsoVista", shade, [body.point(t, y, 0.0) for t, y in ((-64, 1.96), (-44, 2.05), (-22, 2.17), (0, 2.21), (22, 2.17), (44, 2.05), (64, 1.96))], [0.02, 0.055, 0.06, 0.06, 0.06, 0.055, 0.02], segments=4, cap_rings=1)
    ribbon(m, "TorsoVista", shade, body.face, [(2.2, -0.09, 0.09), (2.36, -0.09, 0.09), (2.6, -0.08, 0.08), (2.84, -0.07, 0.07)], 0.022)
    for s in (-1, 1):
        m.sweep("TorsoVista", shade, [body.face(s * 0.1, 2.31, 0.01), body.face(s * 0.28, 2.34, 0.02), body.face(s * 0.44, 2.42, -0.01)], [0.03, 0.035, 0.012], segments=3, caps=False)
        # a gola de duas pontas
        sticker(m, "TorsoVista", shade, [(s * 0.04, 2.94), (s * 0.32, 2.97), (s * 0.46, 2.76), (s * 0.24, 2.68)], body.face, 0.07, 0.86)
    m.dome("TorsoBotao", CREAM, 0.065, 0.045, pos=tuple(body.face(0, 2.31, 0.02)), rot=(-86, 0, 0), segments=7, rings=1)
    # a gravata, curta e virada para o lado
    navy = Casa.MARINHO
    tie = [(2.88, 0.07, 0.0), (2.74, 0.12, -0.02), (2.52, 0.165, -0.08), (2.44, 0.12, -0.11), (2.36, 0.012, -0.15)]

    def pano(bm):
        Casa.shape_pano(bm, frente=[[body.face(x + w * u, y, 0.065) for u in (-1, 0, 1)] for y, w, x in tie], grossura=0.07)
    add_open(m, "TorsoGravata", navy, pano, middle=mid)
    m.sphere("TorsoGravata", navy, 0.13, tuple(body.face(0, 2.86, 0.06)), scale=(1.05, 0.85, 0.7), segments=6, rings=4)
    # o radinho de pilha no bolso do lado do coração
    sticker(m, "TorsoVista", shade, [(-0.56, 2.72), (-0.57, 2.5), (-0.4, 2.43), (-0.23, 2.5), (-0.22, 2.72)], body.face, 0.06, 0.9)
    r = Quadro(m, lp.place(tuple(body.face(-0.39, 2.75, 0.03)), (-20, 22, -6)))
    r.add("TorsoRadinho", C("F0463C"), lp.shape_box, size=(0.29, 0.31, 0.14), bevel=0.045)
    r.add("TorsoBotao", CREAM, lp.shape_dome, (0.03, 0.03, -0.065), (-90, 0, 0), radius=0.085, height=0.03, segments=7, rings=1)
    r.m.tube("TorsoBotao", CREAM, [r.p(-0.1, 0.12, 0.02), r.p(-0.26, 0.5, 0.06)], [0.022, 0.03], segments=4, cap_rings=1)
    # a mancha do cafezinho
    sticker(m, "TorsoCafe", coffee, Loja.splat(0.42, 2.44, 0.14, 9, 0.5), body.face, 0.016, 0.9, 0.012)
    sticker(m, "TorsoCafe", coffee, oval(0.33, 2.22, 0.045, 0.075, 6), body.face, 0.016, 0.85, 0.012)


def chaves_ze(m, who):
    """O cinto caído embaixo da pança, com a fivela, e o molho de chaves de porteiro."""
    belt = Loft([(1.62, 0.74, 0.56), (1.68, 0.815, 0.62), (1.84, 0.82, 0.63), (1.9, 0.72, 0.56)], 2.6)

    def low(p):  # caído na frente
        return Vector((p.x, p.y + 0.1 * (p.z + 0.1), p.z))

    def loop(bm):
        Loja.rings(bm, [[low(belt.point(360 * (i + 0.5) / 12, y)) for i in range(12)] for y in (1.62, 1.68, 1.84, 1.9)])
    add_open(m, "HipCinto", COURO, loop, middle=(0, 1.76, 0))

    def on(x, y, g=0.0):
        return low(belt.face(x, y, g))
    sticker(m, "HipFivela", GOLD, [(-0.2, -0.1), (-0.15, -0.15), (0.15, -0.15), (0.2, -0.1), (0.2, 0.1), (0.15, 0.15), (-0.15, 0.15), (-0.2, 0.1)], lambda x, y, g=0.0: on(x, y + 1.76, g), 0.07, 0.9)
    sticker(m, "HipCinto", COURO, [(-0.1, -0.07), (0.1, -0.07), (0.1, 0.07), (-0.1, 0.07)], lambda x, y, g=0.0: on(x, y + 1.76, g + 0.06), 0.03, 0.9)
    # a alça, a argola e as chaves abertas em leque
    top = Vector((0.78, 1.8, -0.36))
    m.tube("HipCinto", COURO, [top, top + Vector((0.09, -0.03, -0.05)), top + Vector((0.11, -0.15, -0.05))], [0.055, 0.06, 0.05], segments=4, cap_rings=1)
    g = Quadro(m, lp.place(tuple(top + Vector((0.13, -0.29, -0.05))), (0, -34, 8)))
    m.loop("HipFivela", GOLD, [g.p(0.15 * math.cos(a), 0.15 * math.sin(a), 0) for a in (2 * math.pi * k / 7 for k in range(7))], 0.038, normal=tuple(g.at.to_3x3() @ Vector((0, 0, 1))), segments=3)
    steel = C("C9D2E0")
    for turn, label, color, r, long in ((-32, "HipChave", steel, 0.13, 0.32), (0, "HipFivela", GOLD, 0.145, 0.38), (31, "HipChave", steel, 0.13, 0.32)):
        k = Quadro(m, g.at @ lp.place((0.15 * math.sin(math.radians(turn)), -0.15 * math.cos(math.radians(turn)), 0.02 * turn / 30), (0, 0, turn)))
        k.add(label, color, lp.shape_cylinder, (0, -r * 0.7, 0), (90, 0, 0), length=0.07, radius=r, segments=6)
        k.add(label, color, lp.shape_box, (0, -r * 1.4 - long / 2, 0), size=(0.075, long, 0.055))
        k.add(label, color, lp.shape_box, (0.075, -r * 1.4 - long + 0.08, 0), size=(0.1, 0.13, 0.055))


def lanterna(m, who):
    """A lanternona amarela, acesa: o cabo de borracha dentro da mão e a boca larga para a frente."""
    q = NaMao(m, who)
    q.add("Lanterna", C("FFC52E"), lp.shape_lathe, profile=[(0.0, -0.66), (0.15, -0.66), (0.2, -0.58), (0.2, 0.46), (0.42, 0.84), (0.44, 1.02), (0.38, 1.05), (0.24, 0.86)], segments=10)
    q.add("Borracha", INK, lp.shape_lathe, profile=[(0.4, 0.8), (0.49, 0.85), (0.49, 0.95), (0.42, 1.0)], segments=10)
    q.add("Luz", C("FFF6C2"), lp.shape_lathe, profile=[(0.33, 0.95), (0.23, 1.03), (0.0, 1.08)], segments=9, material="Neon")


def ze():
    m, who = Gente("CasZe"), Medida("Ze")
    body = who.loft(BELLY)
    quepe(m)
    cara_ze(m)
    camisa_ze(m, who, body)
    chaves_ze(m, who)
    for s in (-1, 1):  # a barra da manga curta
        stripe(m, "ArmRBarra" if s > 0 else "ArmLBarra", Casa.CAMISA2, who.loft(SLEEVE, s), 2.27, 0.07, cols=8, grow=0.05)
    lanterna(m, who)
    punho(m, "HandRMao", SKIN_ZE, who, 1, 0.2, 1.1)
    solta(m, "HandLMao", SKIN_ZE, who, -1, 1.1)
    # o sapato gasto: o bico abriu e o dedão espia
    toe = who.at(0.39, 0.2, -0.56)
    m.sphere("FootRDedo", SKIN_ZE, 0.13, (toe.x - 0.08, toe.y, toe.z), scale=(1, 0.85, 1), segments=6, rings=4)
    m.sphere("FootRDedo", SKIN_ZE, 0.09, (toe.x + 0.12, toe.y - 0.02, toe.z + 0.02), scale=(1, 0.85, 1), segments=5, rings=3)
    return who.settle(m)


PEOPLE = [ze]


def build():
    return [f() for f in PEOPLE]


if __name__ == "__main__":
    lp.run(build)
