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
from GuardasCasa import C, COURO, CREAM, GOLD, INK, WHITE  # noqa: E402
from Ladroes import EYE, MOUTH, PUPIL, UP, dome, hem, lid, on_head, stripe, wink  # noqa: E402
from mathutils import Vector  # noqa: E402
from Pedestres import BELLY, FORE, HEAD_Y, LEG, Loft, SHIN, SLEEVE, TORSO, add_open, band, clear, face, fringe, lock, oval, patch, shell, skull, wrap  # noqa: E402
from SegurancasElite import NaMao, brows  # noqa: E402

CASA_TRIS = 2600  # o que é só de cada um, com a arma: é um por casa (o boneco de blocos tinha até 3.600)

# altura, largura e cabeça de cada um: as do Config.KeeperLook (o test_segurancas_casa.py confere)
SIZES = {"Ze": (0.88, 1.15, 1.06), "Neide": (0.8, 0.94, 1.06), "Tonhao": (1.22, 1.1, 0.92), "Trovao": (1.04, 1.24, 1.02), "Cavaleiro": (1.2, 1.16, 1.0)}
GRIP, TURN = (1, 1.65, 0), (-90, 0, 0)  # o Tool da ficha: onde fica o cabo no boneco em pé e o giro (deitado, apontando para a frente)


class Medida(Loja.Medida):
    """O tamanho de cada um desta turma."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Gente(Loja.Gente):
    """Uma pessoa da casa: cada rótulo é uma peça para cada cor dele. As mãos têm a sombra macia (os dedos são tubos de poucos lados)."""

    def __init__(self, name):
        super().__init__(name, CASA_TRIS)
        self.rounded = ("HandRMao", "HandLMao", "HeadPena")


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


def puffy(m, label, color, where, rows, high=0.05, flat=False, edge=-0.012):
    """Uma tira fofa colada na superfície, de beirada enterrada (`edge`): rows = [(y, meia largura)] ao longo dela, com a quina no meio (a gravata) ou chata em cima
    (o curativo)."""
    def shape(bm):
        across = ((-1, -0.02), (-0.72, high), (0.72, high), (1, -0.02)) if flat else ((-1, edge), (0, high), (1, edge))
        made = [[bm.verts.new(where(x * w, y, g)) for x, g in across] for y, w in rows]
        for a, b in zip(made, made[1:]):
            for i in range(len(across) - 1):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    y = rows[len(rows) // 2][0]
    add_open(m, label, color, shape, middle=tuple(Vector(where(0, y, 0)) * 2 - Vector(where(0, y, 1))))


def olho(m, x, y, w, h, lift, pupil, white=EYE, dark=PUPIL):
    """O olho saltado dos ladrões (Ladroes.eye), com a pupila um fio mais para fora: aqui o branco é mais boleado e aparecia por cima da beirada dela."""
    patch(m, "HeadOlho", white, oval(x, y, w, h, 11), lift, rings=2, edge=0.02)
    on = dome(x, y, w, h, lift)
    pupila(m, white, dark, on, pupil, tuple(on(x, y, -0.3)))
    return on


def pupila(m, white, dark, on, pupil, middle):
    """A pupila (x, y, meia largura, meia altura) em cima do branco `on` e o brilho dela."""
    x, y, w, h = pupil
    patch(m, "HeadPupila", dark, oval(x, y, w, h, 9), 0.034, where=on, rings=1, edge=0.019, middle=middle)
    patch(m, "HeadOlho", white, oval(x - w * 0.36, y + h * 0.36, w * 0.34, h * 0.34, 5), 0.049, where=on, rings=1, edge=0.039, middle=middle)


def pisca(m, skin, x, y, w, h, on):
    """O olho fechado da pancada (Ladroes.wink), por cima da pupila mais alta."""
    wink(m, skin, x, y, w, h, lambda a, b, g=0.0: on(a, b, g + 0.014))


def punho(m, label, color, who, side, hold=0.17, k=1.0, segments=6):
    """A mão fechada no cabo: as costas da mão, três dedos que dão a volta por baixo do cabo e o dedão que passa por cima. O cabo (de raio `hold`, ou de meia
    largura e meia altura, se for chato como o chinelo) corre de trás para a frente, no lugar do Tool da ficha."""
    c, up = who.at(side * GRIP[0], GRIP[1], 0), who.at(0, 1.92, 0).y - who.at(0, GRIP[1], 0).y
    thick = 0.112 * k
    rx, ry = (v + thick * 0.72 for v in (hold if isinstance(hold, tuple) else (hold, hold)))

    def on(angle, z, far=1.0):
        a = math.radians(angle)
        return c + Vector((side * rx * far * math.cos(a), ry * far * math.sin(a), z))
    m.sphere(label, color, 1.0, tuple(c + Vector((side * (rx * 0.62), up * 0.42, 0.02))), (0, 0, side * 16), (0.17 * k, 0.24 * k, 0.33 * k), segments=6, rings=4)
    for i, long in ((-1, -200), (0, -212), (1, -196)):
        z = i * thick * 1.86
        m.tube(label, color, [on(28, z), on(-48, z, 1.06), on(-122, z, 1.04), on(long, z)], [thick * 0.96, thick * 1.04, thick, thick * 0.86], segments=segments, cap_rings=1)
    m.tube(label, color, [on(52, -0.2 * k, 1.05), on(98, -0.36 * k, 1.1), on(158, -0.38 * k, 1.12)], [thick * 1.1, thick * 1.08, thick * 0.86], segments=segments, cap_rings=1)


def torno(bm, profile, segments, at=None):
    """O torno sem tampa embaixo (e, sem raio 0 no fim, sem tampa em cima): para o que encosta em outra coisa. perfil = [(raio, y)]; at = onde fica."""
    ring = [(math.sin(2 * math.pi * k / segments), math.cos(2 * math.pi * k / segments)) for k in range(segments)]
    rows = [[bm.verts.new((r * a, y, r * b)) for a, b in ring] if r else bm.verts.new((0, y, 0)) for r, y in profile]
    for a, b in zip(rows, rows[1:]):
        for k in range(segments):
            j = (k + 1) % segments
            bm.faces.new((a[k], a[j], b[j], b[k]) if isinstance(b, list) else (a[k], a[j], b))
    if at is not None:
        lp.bmesh.ops.transform(bm, matrix=at, verts=bm.verts)


def solta(m, label, color, who, side, k=1.0, segments=6, curl=1.0, palm=(6, 4)):
    """A mão vazia, meio aberta: a palma, três dedos curvados para dentro e o dedão na frente."""
    wrist = who.at(side * 0.97, 1.92, 0)
    x, y = wrist.x + side * 0.02, wrist.y - 0.2 * k
    m.sphere(label, color, 1.0, (x, y, 0), (0, 0, 0), (0.19 * k, 0.25 * k, 0.29 * k), segments=palm[0], rings=palm[1])
    for z, long in ((-0.2, 0.2), (0.0, 0.25), (0.2, 0.18)):
        m.tube(label, color, [(x + side * 0.03 * k, y - 0.13 * k, z * 0.95 * k), (x, y - (0.17 + long * 0.55) * k, z * 1.06 * k), (x - side * 0.15 * curl * k, y - (0.19 + long * 0.86) * k, z * k)], [0.12 * k, 0.12 * k, 0.1 * k],
               segments=segments, cap_rings=1)
    m.tube(label, color, [(x - side * 0.02, y + 0.09 * k, -0.2 * k), (x - side * 0.08 * k, y - 0.08 * k, -0.38 * k), (x - side * 0.13 * k, y - 0.25 * k, -0.4 * k)], [0.11 * k, 0.108 * k, 0.085 * k], segments=segments, cap_rings=1)


# ---------------------------------------------------------------------------
# Seu Zé
# ---------------------------------------------------------------------------

SKIN_ZE = Casa.PELE_ZE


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
        on = olho(m, x, h, w, tall, 0.17, (s * 0.19, h - 0.08 + low, 0.082, 0.095))
        lid(m, "HeadNariz", warm, x, h, w, tall, on, cut, 0.03, 0.055, 7, 1.15)
    pisca(m, SKIN_ZE, x, h, w, tall, on)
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


# ---------------------------------------------------------------------------
# Dona Neide
# ---------------------------------------------------------------------------

SKIN_NEIDE, SILVER, PEARL, PINK, MINT, LACE = Casa.PELE_NEIDE, Casa.GRISALHO, Casa.GRISALHO2, Casa.VESTIDO, Casa.MENTA, Casa.RENDA


def bulge(outline, lift, edge=0.0):
    """A superfície de um olho de contorno qualquer (a lente de gatinho): o meio sobe `lift` e a beirada encosta na cara, como a do patch."""
    cx, cy = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)

    def on(x, y, g=0.0):
        dx, dy, r = x - cx, y - cy, 0.0
        for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):  # a parte do caminho, do meio até a beirada, em que o ponto está
            ex, ey = bx - ax, by - ay
            cross = (ax - cx) * ey - (ay - cy) * ex
            r = max(r, (dx * ey - dy * ex) / cross) if abs(cross) > 1e-9 else r
        return face(x, y, edge + (lift - edge) * math.sqrt(max(0.0, 1 - r * r)) + g)
    return on


def daisy(m, white, core, where, r, turn=0.0):
    """Uma margarida de cinco pétalas colada na roupa: where(x, y, para fora). white e core = (rótulo, cor) das pétalas e do miolo."""
    pts = [(r * k * math.cos(math.radians(72 * i + a + turn)), r * k * math.sin(math.radians(72 * i + a + turn))) for i in range(5) for a, k in ((-20, 1.0), (20, 1.0), (36, 0.55))]
    patch(m, *white, pts, 0.07, where=where, rings=1, edge=0.022, middle=tuple(Vector(where(0, 0, 0)) * 2 - Vector(where(0, 0, 1))))
    patch(m, *core, oval(0, 0, r * 0.38, r * 0.38, 5), 0.12, where=where, rings=1, edge=0.045, middle=tuple(Vector(where(0, 0, 0)) * 2 - Vector(where(0, 0, 1))))


def cara_neide(m):
    """O cabelo de prata repartido no meio, o coque com os grampos cruzados, os óculos de gatinho (o olho enche a lente), a sobrancelha de quem não gostou, o batom."""
    y = HEAD_Y
    shell(m, "HeadCabelo", SILVER, (40, 60, 92, 112, 120), (0.07, 0.09, 0.1, 0.1, 0.1), segments=13, rows=3, top=0.05)
    for s in (-1, 1):  # as duas ondas da frente, do repartido até embaixo da orelha, e o brinco
        lock(m, "HeadCabelo", SILVER, [skull(s * 5, 33, 0.02), skull(s * 36, 47, 0.06), skull(s * 66, 70, 0.07), skull(s * 90, 106, 0.05)], [0.13, 0.23, 0.2, 0.06], 6)
        m.sphere("HeadOculos", MINT, 0.1, (s * 0.77, y - 0.33, 0.0), segments=5, rings=3)
    # o coque alto, um pouco torto: o elástico fica na cabeça, com dois fios espetados, quando o coque voa
    top = Quadro(m, lp.place((0.05, y + 0.82, 0.1), (6, 0, -7)))
    top.add("HeadCoque", SILVER, lp.shape_sphere, (0, 0.44, 0), (0, 0, 0), (1.06, 0.9, 1.02), radius=0.46, segments=8, rings=5)
    top.open("HeadOculos", MINT, lambda bm: Loja.rings(bm, [[Vector((r * math.cos(2 * math.pi * k / 8), h, r * math.sin(2 * math.pi * k / 8))) for k in range(8)] for r, h in ((0.31, -0.06), (0.37, 0.03), (0.26, 0.12))], Vector((0, 0.1, 0))), (0, -0.4, 0))
    for s in (-1, 1):
        m.tube("HeadGrampo", INK, [top.p(s * 0.66, 0.86, -0.38), top.p(-s * 0.58, 0.2, -0.46)], [0.034, 0.034], segments=4, cap_rings=1)
        lock(m, "HeadCabelo", SILVER, [top.p(s * 0.06, 0.05, 0), top.p(s * 0.1, 0.26, 0), top.p(s * 0.2, 0.36, 0)], [0.04, 0.035, 0.012], 3)
    # os óculos de gatinho
    cat = [(0.055, 0.17), (0.055, -0.04), (0.15, -0.17), (0.33, -0.17), (0.46, -0.05), (0.6, 0.33), (0.42, 0.31), (0.2, 0.28)]
    for s in (-1, 1):
        rim = [(s * a, b) for a, b in cat]
        on = bulge(rim if s < 0 else rim[::-1], 0.13)
        patch(m, "HeadOlho", EYE, rim, 0.13, rings=2, edge=0.0)
        pupila(m, EYE, PUPIL, on, (s * 0.215, 0.05, 0.09, 0.108), tuple(on(s * 0.27, 0.06, -0.3)))
        m.loop("HeadOculos", MINT, [face(a, b, 0.05 + 0.05 * (abs(a) > 0.5)) for a, b in rim], 0.044, normal=(0, 0, 1), segments=4)
        m.sweep("HeadOculos", MINT, [face(s * 0.56, 0.27, 0.07), skull(s * 66, 72, 0.12)], 0.036, segments=3, caps=False)
        if s > 0:
            patch(m, "HeadPisca", SKIN_NEIDE, cat, 0.22, rings=2, edge=0.03)
            shut = bulge(cat[::-1], 0.22)
            m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [shut(u, v, 0.012) for u, v in ((0.1, 0.1), (0.26, -0.03), (0.44, 0.12))], 0.034, segments=3)
        # as sobrancelhas: desconfiada (uma mais alta) e furiosa
        up = 0.07 if s > 0 else -0.02
        lock(m, "HeadSobra", PEARL, [face(s * 0.08, 0.34 + up, 0.1), face(s * 0.27, 0.45 + up, 0.11), face(s * 0.5, 0.47 + up * 0.6, 0.08)], [0.05, 0.075, 0.03], 5)
        lock(m, "HeadBrava", PEARL, [face(s * 0.05, 0.24, 0.17), face(s * 0.25, 0.4, 0.15), face(s * 0.5, 0.56, 0.1)], [0.065, 0.085, 0.03], 5)
        patch(m, "HeadNariz", Casa.C("FFA79C"), oval(s * 0.5, -0.27, 0.12, 0.09, 7), 0.035, rings=1, edge=-0.01)
    m.tube("HeadOculos", MINT, [face(-0.08, 0.14, 0.08), face(0.08, 0.14, 0.08)], [0.042, 0.042], segments=4, cap_rings=1)
    nose = face(0, -0.1)
    m.sphere("HeadNariz", Casa.C("FFA79C"), 0.12, (0, nose.y, nose.z - 0.05), scale=(1.0, 1.0, 1.0), segments=6, rings=4)
    # o bico de batom, puxado para um lado
    patch(m, "HeadBoca", Casa.BATOM, [(-0.16, -0.42), (-0.06, -0.35), (0.0, -0.38), (0.06, -0.34), (0.2, -0.36), (0.12, -0.47), (0.01, -0.51), (-0.09, -0.48)], 0.075, rings=1, edge=-0.01)


def vestido_neide(m, who, body):
    """O vestido florido: a gola de renda com o broche, o avental de alça, a manga bufante, a saia rodada curta com o bolso de coração e o laço nas costas."""
    n = 12
    turns = [360 * i / n for i in range(n)]
    ruff = [[Vector((0.4 * math.sin(math.radians(t)), 2.76, -0.37 * math.cos(math.radians(t)))) for t in turns], [body.point(t, 2.62, 0.09) for t in turns],
            [body.point(t, 2.42 + 0.09 * (i % 2), 0.09) for i, t in enumerate(turns)], [body.point(t, 2.44 + 0.09 * (i % 2), -0.02) for i, t in enumerate(turns)]]
    add_open(m, "TorsoRenda", LACE, lambda bm: Loja.rings(bm, ruff), middle=(0, 2.4, 0))
    spot = body.face(0, 2.5, 0.08)
    m.dome("TorsoAlca", MINT, 0.115, 0.1, tuple(spot), (-78, 0, 0), (1, 1, 1.2), segments=7, rings=2)
    # o peito do avental e as alças
    wrap(m, "TorsoRenda", LACE, body, lambda v: (-38 + 8 * v, 38 - 8 * v), [1.7, 1.86, 2.06, 2.3], 0.045, cols=4, tuck=-0.03)
    for s in (-1, 1):
        m.sweep("TorsoAlca", MINT, [body.face(s * 0.36, 2.27, 0.05), body.point(s * 48, 2.5, 0.07), Vector((s * 0.46, 2.72, -0.02))], 0.055, segments=4, caps=False)
    m.sweep("TorsoAlca", MINT, [body.face(x, 2.3, 0.045) for x in (-0.38, 0, 0.38)], 0.05, segments=4)
    # a manga bufante, com o babado e uma margarida do lado de fora
    for s in (-1, 1):
        side = "ArmR" if s > 0 else "ArmL"
        puff = Loft([(1.99, 0.2, 0.21, s * 0.875), (2.04, 0.35, 0.36, s * 0.89), (2.27, 0.45, 0.46, s * 0.92), (2.5, 0.41, 0.43, s * 0.86), (2.67, 0.24, 0.27, s * 0.74), (2.72, 0, 0, s * 0.68)], 2.1)
        m.add(side + "Manga", PINK, puff.shape, segments=8)
        frill = [[puff.point(45 * k, 2.09, 0.0) for k in range(8)], [puff.point(45 * k, 2.02, 0.1 + 0.05 * (k % 2)) + Vector((0, -0.1, 0)) for k in range(8)], [puff.point(45 * k, 2.0, -0.02) for k in range(8)]]
        add_open(m, side + "Renda", LACE, lambda bm, f=frill: Loja.rings(bm, f), middle=(s * 0.89, 2.02, 0))
        daisy(m, (side + "Renda", LACE), (side + "Manga", PINK), lambda x, y, g=0.0, p=puff, s=s: p.point(s * 52 + math.degrees(x / 0.45), 2.32 + y, g), 0.17, 0)
    # a saia: as pregas, a barra de renda e o forro (o joelho sobe ali dentro)
    skirt = Loft([(0.98, 1.12, 1.02, 0, 0.0), (1.08, 1.1, 1.0, 0, 0.0), (1.4, 0.94, 0.84, 0, -0.03), (1.74, 0.75, 0.65, 0, -0.06)], 2.2)
    cols = 14

    def ring(y, g=0.0, fold=0.0):
        return [skirt.point(360 * k / cols, y, g + fold * (1 if k % 2 else -1)) for k in range(cols)]
    add_open(m, "HipSaia", PINK, lambda bm: Loja.rings(bm, [ring(0.98, 0, 0.035), ring(1.4, 0, 0.02), ring(1.74)]), middle=(0, 1.3, 0))
    add_open(m, "HipRenda", LACE, lambda bm: Loja.rings(bm, [ring(1.05, 0.0, 0.035), ring(0.99, 0.045, 0.035), [p + Vector((0, -0.1, 0)) for p in ring(0.98, 0.03, 0.05)]]), middle=(0, 1.0, 0))
    bottom = [p + Vector((0, -0.1, 0)) for p in ring(0.98, 0.03, 0.05)]

    def lining(bm):
        vs, c = [bm.verts.new(p) for p in bottom], bm.verts.new((0, 1.3, 0))
        for a, b in zip(vs, vs[1:] + vs[:1]):
            bm.faces.new((a, b, c))
    add_open(m, "HipSaia", PINK, lining, middle=(0, 2.4, 0))
    wrap(m, "HipRenda", LACE, skirt, lambda v: (-50 + 6 * v, 50 - 6 * v), [1.12, 1.36, 1.74], 0.075, cols=6, tuck=-0.02)
    sticker(m, "HipSaia", PINK, Casa.coracao(0.2, 10), lambda x, y, g=0.0: skirt.face(x, 1.42 + y, g + 0.07), 0.06)
    for t, h in ((66, 1.24), (-68, 1.28), (138, 1.24)):
        daisy(m, ("HipRenda", LACE), ("HipAlca", MINT), lambda x, y, g=0.0, t=t, h=h: skirt.point(t + math.degrees(x / 1.0), h + y, g + 0.01), 0.17, t)
    # o cós e o laço nas costas
    sash = [(skirt.point(360 * k / 12, 1.74), Vector((math.sin(2 * math.pi * k / 12), 0, -math.cos(2 * math.pi * k / 12))), UP) for k in range(12)]
    hem(m, "HipAlca", MINT, sash, [(-0.02, -0.1), (0.09, 0.0), (-0.04, 0.12)], middle=(0, 1.74, 0))
    back = Vector((0, 1.76, 0.64))
    for s in (-1, 1):
        lock(m, "HipAlca", MINT, [back, back + Vector((s * 0.26, 0.17, 0.12)), back + Vector((s * 0.5, 0.02, 0.06))], [0.06, 0.17, 0.09], 5)
        lock(m, "HipAlca", MINT, [back + Vector((0, 0, 0.02)), back + Vector((s * 0.22, -0.5, 0.32))], [0.07, 0.11], 4)


def pantufa_neide(m, who, s):
    """A pantufa de coelhinho: o pé fofo, uma orelha em pé e a outra caída, os olhinhos e o focinho."""
    foot, lilac, x = "FootR" if s > 0 else "FootL", Casa.C("B69CFF"), s * who.at(0.39, 0, 0).x
    Loja.along(m, foot + "Pantufa", lilac, x, [(0.42, 0.1, 0.32, 0.16), (0.28, 0.0, 0.43, 0.3), (-0.34, 0.0, 0.49, 0.39), (-0.6, 0.02, 0.45, 0.35), (-0.75, 0.13, 0.32, 0.18)], 8)
    lock(m, foot + "Pantufa", lilac, [(x - 0.17, 0.44, -0.38), (x - 0.24, 0.72, -0.32), (x - 0.31, 0.94, -0.22)], [0.08, 0.12, 0.05], 5)
    lock(m, foot + "Pantufa", lilac, [(x + 0.17, 0.44, -0.38), (x + 0.27, 0.74, -0.36), (x + 0.48, 0.66, -0.46)], [0.08, 0.12, 0.06], 5)
    for u, v, z, tilt, w, h in ((-0.14, 0.37, -0.665, 40, 0.062, 0.085), (0.14, 0.37, -0.665, 40, 0.062, 0.085), (0, 0.26, -0.735, 8, 0.075, 0.05)):  # colados no bico, que é inclinado
        c, k = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        patch(m, foot + "Olhinho", INK, oval(0, 0, w, h, 6), 0.035, where=lambda a, b, g=0.0, u=u, v=v, z=z, c=c, k=k: Vector((x + u + a, v + b * c + g * k, z + b * k - g * c)), rings=1, edge=-0.005,
              middle=(x + u, v - k, z + c))


def chinelo(m, who):
    """O chinelo de dedo, segurado pela ponta: a sola de duas cores, a tira em V e o prego que segura a tira por baixo."""
    q, sole, steel = NaMao(m, who), C("2B6BE4"), C("EDF0F7")
    half = [(0.0, -0.44), (0.19, -0.34), (0.245, 0.1), (0.36, 0.56), (0.28, 1.06), (0.31, 1.36), (0.18, 1.57), (0.0, 1.61)]
    line = half + [(-0.96 * x, y) for x, y in half[1:-1]][::-1]

    def turn(k, z):
        return [Vector((x * (1 - k / 0.3), (y - 0.58) * (1 - k / 1.0) + 0.58, z)) for x, y in line]

    def layer(rows, cap):
        def shape(bm):
            made = [[bm.verts.new(p) for p in row] for row in rows]
            for a, b in zip(made, made[1:]):
                for i in range(len(line)):
                    j = (i + 1) % len(line)
                    bm.faces.new((a[i], a[j], b[j], b[i]))
            bm.faces.new(made[cap])
        return shape
    q.open("Sola", sole, layer([turn(0.035, -0.12), turn(0.0, -0.05), turn(0.0, 0.03)], 0), (0, 0.6, 0.03))
    q.open("Palmilha", steel, layer([turn(0.0, 0.03), turn(0.02, 0.1)], -1), (0, 0.6, 0.03))
    for s in (-1, 1):
        q.tube("Tira", Casa.AMARELO, [(0.0, 0.16, 0.1), (s * 0.19, 0.52, 0.29), (s * 0.33, 0.96, 0.07)], [0.08, 0.11, 0.08], 6)
    # o conserto de casa: o prego atravessado por baixo da sola
    q.tube("Palmilha", steel, [(-0.17, 0.3, -0.14), (0.17, 0.42, -0.14)], [0.03, 0.035], 4)
    q.add("Palmilha", steel, lp.shape_dome, (0.18, 0.425, -0.14), (0, 0, -70), radius=0.085, height=0.05, segments=6, rings=1)


def neide():
    m, who = Gente("CasNeide"), Medida("Neide")
    body = who.loft(BELLY)
    cara_neide(m)
    vestido_neide(m, who, body)
    for s in (-1, 1):
        pantufa_neide(m, who, s)
    chinelo(m, who)
    punho(m, "HandRMao", SKIN_NEIDE, who, 1, (0.245, 0.11), 0.92, segments=5)
    solta(m, "HandLMao", SKIN_NEIDE, who, -1, 0.9, segments=5)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Tonhão
# ---------------------------------------------------------------------------

SKIN_TONHAO, SHADE_TONHAO, SUIT, SATIN, ROSE = Casa.PELE_TONHAO, C("B5784F"), Casa.TERNO, Casa.LAPELA, Casa.ROSA


def cara_tonhao(m):
    """A cabecinha careca: os óculos escuros escorregaram e ele olha por cima deles; a sobrancelha grossa, o cavanhaque, o palito, o curativo e o ponto na orelha."""
    y = HEAD_Y
    for s in (-1, 1):
        on = olho(m, s * 0.225, 0.17, 0.19, 0.22, 0.15, (s * 0.18, 0.16, 0.08, 0.1))
        lid(m, "HeadNariz", SHADE_TONHAO, s * 0.225, 0.17, 0.19, 0.22, on, 0.5, slant=0.03, n=7)
    pisca(m, SKIN_TONHAO, 0.225, 0.17, 0.19, 0.22, on)
    brows(m, INK, [(0.47, 0.46), (0.26, 0.5), (0.06, 0.39)], [(0.47, 0.57), (0.26, 0.44), (0.045, 0.27)], 0.1, 0.12, segments=5)
    m.sphere("HeadNariz", SHADE_TONHAO, 0.135, (0, y - 0.1, -0.72), scale=(1.35, 0.9, 1.0), segments=6, rings=4)
    for down, z, w in ((0.14, 0.5, 0.5), (0.42, 0.4, 0.43)):  # as dobrinhas da nuca
        m.sphere("HeadNariz", SHADE_TONHAO, 1.0, (0, y - down, z), scale=(w, 0.17, 0.25), segments=8, rings=4)
    # os óculos, na ponta do nariz
    lens = [(-0.19, 0.07), (-0.13, 0.115), (0.13, 0.115), (0.19, 0.07), (0.15, -0.09), (0.06, -0.125), (-0.06, -0.125), (-0.15, -0.09)]
    for s in (-1, 1):
        q = Quadro(m, lp.place((s * 0.255, y - 0.115, -0.805), (6, -s * 11, 0)))
        q.add("HeadOculos", INK, lp.shape_prism, outline=lens, depth=0.06, plane="XY")
        q.open("HeadBrilho", WHITE, lambda bm: bm.faces.new([bm.verts.new((u, v, -0.036)) for u, v in ((-0.11, 0.0), (-0.05, 0.075), (0.01, 0.075), (-0.07, -0.03))]))
        m.tube("HeadOculos", INK, [q.p(s * 0.17, 0.05, 0), (s * 0.7, y - 0.04, -0.34), (s * 0.77, y + 0.02, 0.02)], [0.034, 0.034, 0.03], segments=4, cap_rings=1)
    m.tube("HeadOculos", INK, [(-0.1, y - 0.06, -0.835), (0, y - 0.03, -0.87), (0.1, y - 0.06, -0.835)], [0.03, 0.034, 0.03], segments=4, cap_rings=1)
    # o cavanhaque e o ponto na orelha, com o fio até a gola
    m.loop("HeadBarba", INK, [face(u, v, 0.02) for u, v in ((-0.27, -0.33), (0.0, -0.285), (0.27, -0.33), (0.33, -0.48), (0.22, -0.62), (-0.22, -0.62), (-0.33, -0.48))], 0.062, normal=(0, 0, 1), segments=4)
    m.sphere("HeadBarba", INK, 1.0, (0, y - 0.68, -0.46), scale=(0.27, 0.17, 0.2), segments=7, rings=4)
    m.sphere("HeadBarba", INK, 0.085, (0.8, y - 0.02, -0.03), segments=5, rings=3)
    m.tube("HeadBarba", INK, [(0.79, y - 0.08, 0.0), (0.78, y - 0.36, 0.14), (0.6, y - 0.72, 0.26)], [0.026, 0.026, 0.026], segments=3, cap_rings=1)
    m.tube("HeadBoca", C("8A4038"), [face(-0.17, -0.475, 0.0), face(0.02, -0.455, 0.03), face(0.19, -0.42, 0.0)], [0.03, 0.052, 0.03], segments=5, cap_rings=1)
    m.tube("HeadPalito", C("FFE7B0"), [face(0.11, -0.44, 0.0), (0.36, y - 0.55, -1.02)], [0.03, 0.02], segments=4, cap_rings=1)

    # o brinco e o curativo cruzado, da cor do lencinho
    m.loop("HeadBrinco", GOLD, [(-0.79, y - 0.17 + 0.085 * math.sin(a), -0.03 + 0.085 * math.cos(a)) for a in (2 * math.pi * k / 6 for k in range(6))], 0.032, normal=(1, 0, 0), segments=3)

    def scalp(turn):
        c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return lambda u, v, g=0.0: skull(17 + math.degrees((u * c - v * k) / 0.46), 37 - math.degrees((u * k + v * c) / 0.78), g + 0.012)
    for turn in (28, 118):
        puffy(m, "HeadCurativo", ROSE, scalp(turn), [(-0.29, 0.05), (-0.23, 0.11), (-0.08, 0.115), (0.08, 0.115), (0.23, 0.11), (0.29, 0.05)], 0.05 + 0.0001 * turn, True)
    sticker(m, "HeadPalito", C("FFE7B0"), [(0.095, 0.095), (-0.095, 0.095), (-0.095, -0.095), (0.095, -0.095)], scalp(28), 0.1, 0.8)


def terno_tonhao(m, who):
    """O terno que não cabe: o peito de armário, a camisa em V com a gravata, a lapela de cetim, o cordão de ouro com o cadeado, o lencinho e, atrás, o meio-cinto."""
    body = Loft([(2.3, 0.84, 0.63), (2.6, 0.79, 0.62, 0, -0.02), (3.0, 0.94, 0.72, 0, -0.06), (3.4, 1.2, 0.86, 0, -0.1), (3.74, 1.36, 0.89, 0, -0.1), (4.02, 1.22, 0.74, 0, -0.05), (4.2, 0.74, 0.52), (4.28, 0.34, 0.32)], 2.6)
    m.add("TorsoTerno", SUIT, body.shape, segments=14)
    for s in (-1, 1):  # o trapézio
        m.sphere("TorsoTerno", SUIT, 1.0, (s * 0.62, 4.14, 0.12), (0, 0, -s * 24), (0.6, 0.3, 0.42), segments=6, rings=4)
    neck = [(4.2, 0.34), (4.02, 0.38), (3.74, 0.31), (3.4, 0.18), (3.0, 0.03)]  # o V da camisa, nas mesmas alturas das voltas do peito

    def shirt(bm):
        rows = [[bm.verts.new(body.face(w * k, y, 0.055)) for k in (-1, -0.5, 0, 0.5, 1)] for y, w in neck]
        for a, b in zip(rows, rows[1:]):
            for i in range(4):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    add_open(m, "TorsoCamisa", WHITE, shirt, middle=(0, 3.6, 0))
    lapel = [(4.2, 0.33, 0.42), (4.02, 0.37, 0.74), (3.86, 0.35, 0.86), (3.76, 0.32, 0.66), (3.7, 0.3, 0.76), (3.4, 0.17, 0.6), (3.0, 0.02, 0.22), (2.9, -0.01, 0.06)]
    for s in (-1, 1):
        def satin(bm):
            rows = [[bm.verts.new(body.face(s * x, y, g)) for x, g in ((a, 0.065), (b, 0.115), (b + 0.03, -0.01))] for y, a, b in lapel]
            for a, b in zip(rows, rows[1:]):
                for i in (0, 1):
                    bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
        add_open(m, "TorsoLapela", SATIN, satin, middle=(s * 0.4, 3.6, 0))
    # a gravata
    m.sphere("TorsoGravata", Casa.GRAVATA, 0.135, tuple(body.face(0, 4.0, 0.06)), scale=(1.2, 1.0, 0.75), segments=6, rings=4)
    puffy(m, "TorsoGravata", Casa.GRAVATA, body.face, [(3.96, 0.08), (3.74, 0.125), (3.45, 0.17), (3.18, 0.02)], 0.14)
    # o cordão com o cadeado
    n = 11
    line = [body.face(-0.54 * math.cos(math.pi * i / n), 4.05 - 0.83 * math.sin(math.pi * i / n) ** 0.8, 0.13) for i in range(n + 1)]
    line = [(-0.47, 4.36, -0.14)] + line + [(0.47, 4.36, -0.14)]
    m.tube("TorsoCordao", GOLD, line, [0.055 if i % 2 else 0.088 for i in range(n + 3)], segments=4, cap_rings=1)
    lock_at = Quadro(m, lp.place(tuple(body.face(0, 3.1, 0.2)), (4, 0, 0)))
    lock_at.add("TorsoCordao", GOLD, lp.shape_box, (0, -0.05, 0), size=(0.36, 0.3, 0.15), bevel=0.06, segments=1)
    lock_at.add("TorsoCordao", GOLD, lp.shape_tube, points=[(-0.1, 0.06, 0), (0, 0.22, 0), (0.1, 0.06, 0)], radius=0.036, segments=4, cap_rings=1)
    lock_at.open("TorsoTerno", SUIT, lambda bm: bm.faces.new([bm.verts.new((0.055 * math.cos(math.pi * k / 3), -0.05 + 0.055 * math.sin(math.pi * k / 3), -0.079)) for k in range(6)]))
    sticker(m, "TorsoLenco", ROSE, [(-0.17, -0.09), (0.17, -0.05), (0.2, 0.1), (0.1, 0.22), (0.03, 0.1), (-0.06, 0.25), (-0.17, 0.1)], lambda u, v, g=0.0: body.face(-0.84 + u, 3.62 + v, g), 0.09, 0.8)
    # as costas: o meio-cinto com os dois botões; e o botão da frente, que aguenta tudo
    patch(m, "TorsoLapela", SATIN, [(-0.62, 2.86), (-0.62, 3.02), (0.0, 3.05), (0.62, 3.02), (0.62, 2.86), (0.0, 2.84)], 0.05, where=lambda u, v, g=0.0: body.face(u, v, g, 1), rings=1, edge=0.03, middle=(0, 2.94, 0))
    for u, v, side in ((-0.5, 2.94, 1), (0.5, 2.94, 1), (0.0, 2.82, -1)):
        patch(m, "TorsoCordao", GOLD, oval(u, v, 0.075, 0.075, 6), 0.1, where=lambda a, b, g=0.0, side=side: body.face(a, b, g, side), rings=1, edge=0.0, middle=(0, v, 0))


def braco_tonhao(m, who, s):
    """O braço que não fecha: o ombro de armário e o muque dentro da manga, o antebraço de marinheiro, o punho da camisa (que é o do corpo) e a mãozona."""
    arm, fore = ("ArmR", "ForeR") if s > 0 else ("ArmL", "ForeL")
    sleeve = Loft([(2.9, 0, 0, s * 1.19), (2.95, 0.31, 0.33, s * 1.2), (3.16, 0.52, 0.54, s * 1.31), (3.36, 0.62, 0.64, s * 1.38), (3.54, 0.65, 0.66, s * 1.44), (3.78, 0.76, 0.76, s * 1.49), (4.04, 0.65, 0.65, s * 1.47),
                   (4.24, 0.42, 0.44, s * 1.37), (4.36, 0, 0, s * 1.26)], 2.1)
    m.add(arm + "Manga", SUIT, sleeve.shape, segments=10)
    beef = Loft([(2.42, 0, 0, s * 1.1), (2.45, 0.26, 0.27, s * 1.1), (2.64, 0.34, 0.36, s * 1.13), (2.9, 0.42, 0.45, s * 1.17), (3.08, 0.39, 0.42, s * 1.15), (3.24, 0.27, 0.28, s * 1.05), (3.3, 0, 0, s * 1.03)], 2.1)
    m.add(fore + "Manga", SUIT, beef.shape, segments=8)
    solta(m, "HandRMao" if s > 0 else "HandLMao", SKIN_TONHAO, who, s, 1.42, segments=6)


def perna_tonhao(m, who, s):
    """A perna de quem pula o treino de perna: a calça ficou curta, a meia branca aparece, e o sapato de bico, engraxado."""
    x = s * who.at(0.39, 0, 0).x
    leg = Loft([(0.8, 0, 0, x), (0.82, 0.29, 0.3, x), (0.91, 0.325, 0.335, x), (1.47, 0.285, 0.295, x), (1.6, 0, 0, x)], 2.2)
    m.add(("ShinR" if s > 0 else "ShinL") + "Calca", SUIT, leg.shape, segments=8)
    Loja.along(m, ("FootR" if s > 0 else "FootL") + "Sapato", Casa.C("17161F"), x, [(0.5, 0.08, 0.36, 0.2), (0.38, 0.0, 0.5, 0.31), (-0.14, 0.0, 0.52, 0.36), (-0.62, 0.01, 0.33, 0.35), (-0.94, 0.09, 0.22, 0.14)], 8)


def tonhao():
    m, who = Gente("CasTonhao"), Medida("Tonhao")
    cara_tonhao(m)
    terno_tonhao(m, who)
    for s in (-1, 1):
        braco_tonhao(m, who, s)
        perna_tonhao(m, who, s)
    return who.settle(m)


# ---------------------------------------------------------------------------
# El Trovão
# ---------------------------------------------------------------------------

BARE, AZUL, AZUL2, RAIO1, RAIO2 = Casa.PELE_TROVAO, Casa.AZUL, Casa.AZUL2, Casa.RAIO1, Casa.RAIO2
PEDRA, FAIXA = C("F0344E"), C("F6F3EC")


def raio(m, label, color, where, x, y, tall, wide=1.0, high=0.05, turn=0.0):
    """O raio dele (o desenho do GuardasCasa) colado na superfície, com beirada."""
    pts = moved([(u * tall * wide, v * tall) for u, v in Casa.RAIO], x, y, turn)
    add_open(m, label, color, Casa.shape_raio, middle=tuple(Vector(where(x, y, 0)) * 2 - Vector(where(x, y, 1))), frente=[where(u, v, high) for u, v in pts], costas=[where(u, v, -0.03) for u, v in pts],
             para=Vector(where(x, y, 1)) - Vector(where(x, y, 0)))


def forrado(m, label, color, lining, inner, rows, thick, middle):
    """Um pano solto de duas cores (a capa, a gola): rows = linhas de pontos do lado de fora, de cima para baixo; o forro fica `thick` para o lado de `middle` (x, z)."""
    a = [[Vector(p) for p in row] for row in rows]
    b = [[p - Vector((p.x - middle[0], 0, p.z - middle[1])).normalized() * thick for p in row] for row in a]
    last, n = len(rows) - 1, len(rows[0]) - 1
    c = a[last // 2][n // 2]
    flip = (a[last // 2][n // 2 + 1] - c).cross(a[last // 2 + 1][n // 2] - c).dot(c - Vector((middle[0], c.y, middle[1]))) > 0

    def sheet(name, tone, faces):
        bm = lp.bmesh.new()
        made = {}
        for face_ in faces:
            for p in face_:
                if tuple(p) not in made:
                    made[tuple(p)] = bm.verts.new(p)
            vs = [made[tuple(p)] for p in face_]
            bm.faces.new(vs[::-1] if flip else vs)
        mesh = lp.bpy.data.meshes.new("pano")
        bm.to_mesh(mesh)
        bm.free()
        m.join(name, tone, "", mesh)
    grid = [(j, i) for j in range(last) for i in range(n)]
    rim = [(a[j + 1][0], a[j][0], b[j][0], b[j + 1][0]) for j in range(last)] + [(a[j][n], a[j + 1][n], b[j + 1][n], b[j][n]) for j in range(last)]
    rim += [(a[last][i + 1], a[last][i], b[last][i], b[last][i + 1]) for i in range(n)] + [(a[0][i], a[0][i + 1], b[0][i + 1], b[0][i]) for i in range(n)]
    sheet(label, color, [(a[j + 1][i], a[j + 1][i + 1], a[j][i + 1], a[j][i]) for j, i in grid] + rim)
    sheet(lining, inner, [(b[j + 1][i + 1], b[j + 1][i], b[j][i], b[j][i + 1]) for j, i in grid])


def crista(m, label, color, valleys, tips, half=0.15):
    """A crista em pé no meio da cabeça: cada ponta é uma folha gorda (fina na beirada, cheia no meio). valleys e tips = [(z, y)] a partir do meio do crânio; o
    primeiro e o último vale ficam na cabeça."""
    def at(p, x=0.0):
        return Vector((x, HEAD_Y + p[1], p[0]))

    def foot(p, x):
        n = math.hypot(p[0] / 0.68, p[1] / 0.8)
        return at((p[0] / n * 0.95, p[1] / n * 0.95), x)

    def shape(bm):
        ridge = [bm.verts.new(at(p)) for p in valleys]
        for s in (-1, 1):
            base = [bm.verts.new(foot(p, s * half * 0.8)) for p in valleys]
            for k, tip in enumerate(tips):
                a, b = valleys[k], valleys[k + 1]
                low = foot(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 0)
                fat = bm.verts.new((s * half, low.y + (HEAD_Y + tip[1] - low.y) * 0.36, low.z + (tip[0] - low.z) * 0.36))
                if len(tops) <= k:
                    tops.append(bm.verts.new(at(tip)))
                top = tops[k]
                for f in ((ridge[k], top, fat), (top, ridge[k + 1], fat), (ridge[k], fat, base[k]), (fat, ridge[k + 1], base[k + 1]), (fat, base[k + 1], base[k])):
                    bm.faces.new(f if s > 0 else f[::-1])
    tops = []
    add_open(m, label, color, shape, middle=(0, HEAD_Y + 0.9, 0))


def cara_trovao(m):
    """A máscara: o azul dela é a cabeça do corpo (a cor Skin da ficha). Aqui, o fogo em volta dos olhos, o raio da testa, a crista, a boca aberta com o bigodinho e o
    dente de ouro, e o cadarço da nuca."""
    x0, y0, w, h = 0.235, 0.09, 0.2, 0.24
    for s in (-1, 1):
        fire = [(-0.225, -0.08), (-0.13, -0.27), (0.06, -0.31), (0.22, -0.2), (0.27, 0.02), (0.2, 0.24), (0.0, 0.27), (-0.17, 0.16)]
        patch(m, "HeadRaio", RAIO1, [(s * (x0 + u), y0 + v) for u, v in fire], 0.07, rings=2, edge=0.004)
        # a ponta da labareda, que sobe pela têmpora
        way = [(26, 84), (41, 76), (56, 65), (69, 53), (80, 41)]

        def temple(u, v, g=0.0):
            k = min(int(v), len(way) - 2)
            return skull(s * (way[k][0] + (way[k + 1][0] - way[k][0]) * (v - k)), way[k][1] + (way[k + 1][1] - way[k][1]) * (v - k) - u, g)
        puffy(m, "HeadRaio", RAIO1, temple, [(0, 14), (1, 15), (2, 11), (3, 6), (4, 0.5)], 0.06, edge=0.004)
        on = olho(m, s * x0, y0, w, h, 0.17, (s * 0.185, y0 - 0.045, 0.085, 0.105))
        # a testa franzida da máscara: a pálpebra vai com a sobrancelha
        lid(m, "HeadSobra", AZUL2, s * x0, y0, w, h, on, 0.42, slant=-0.05, n=7)
        lid(m, "HeadBrava", AZUL2, s * x0, y0, w, h, on, 0.24, slant=-0.12, n=7)
    pisca(m, RAIO1, x0, y0, w, h, on)
    brows(m, AZUL2, [(0.52, 0.42), (0.28, 0.37), (0.05, 0.22)], [(0.55, 0.56), (0.28, 0.37), (0.03, 0.09)], 0.088, 0.13, segments=5)
    raio(m, "HeadRaio", RAIO1, face, 0.0, 0.44, 0.5, 0.95, 0.06)
    crista(m, "HeadRaio", RAIO1, [(-0.42, 0.66), (-0.33, 1.02), (0.14, 1.08), (0.48, 0.86), (0.56, 0.5)], [(-0.68, 1.2), (-0.14, 1.52), (0.46, 1.4), (0.84, 1.0)])
    # a boca
    lips = [(-0.36, -0.36), (-0.19, -0.275), (0.19, -0.275), (0.36, -0.36), (0.33, -0.54), (0.16, -0.65), (-0.16, -0.65), (-0.33, -0.54)]
    patch(m, "HeadPele", BARE, lips, 0.045, rings=1, edge=0.02)
    m.loop("HeadRaio", RAIO1, [face(u, v, 0.03) for u, v in lips], 0.058, normal=(0, 0, 1), segments=4)
    patch(m, "HeadBoca", C("6E1F2B"), [(-0.24, -0.45), (0.0, -0.47), (0.24, -0.45), (0.19, -0.56), (0.0, -0.6), (-0.19, -0.56)], 0.06, rings=1, edge=0.04)
    patch(m, "HeadDente", WHITE, [(-0.2, -0.455), (0.0, -0.475), (0.2, -0.455), (0.18, -0.515), (0.0, -0.535), (-0.18, -0.515)], 0.085, rings=1, edge=0.05)
    patch(m, "HeadRaio", RAIO1, [(0.06, -0.468), (0.125, -0.463), (0.12, -0.524), (0.06, -0.53)], 0.1, rings=1, edge=0.085)
    for s in (-1, 1):
        m.tube("HeadBigode", INK, [face(s * 0.0, -0.375, 0.06), face(s * 0.15, -0.4, 0.085), face(s * 0.31, -0.395, 0.115), face(s * 0.43, -0.3, 0.09)], [0.028, 0.042, 0.034, 0.008], segments=4, cap_rings=1)
    # o cadarço, na nuca
    m.sweep("HeadDente", WHITE, [skull(180 + t, down, 0.02) for t, down in ((-15, 64), (15, 73), (-15, 83), (15, 93), (-15, 104))], 0.036, segments=3)


def capa_trovao(m, who):
    """A capa voando para trás, com o raio grande nas costas e o forro laranja; a gola alta em volta da cabeça; os botões e o cordão que segura tudo."""
    us = (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)
    lines = [(3.5, 0.84, 0.44), (3.14, 0.98, 0.66), (2.5, 1.04, 0.84), (1.84, 1.2, 1.16), (1.28, 1.48, 1.58), (0.86, 1.74, 2.04)]

    def back(u, y, g=0.0):
        for (y1, w1, z1), (y0, w0, z0) in zip(lines, lines[1:]):
            if y >= y0 or y0 == lines[-1][0]:
                t = (y1 - y) / (y1 - y0)
                w, z = w1 + (w0 - w1) * t, z1 + (z0 - z1) * t
                break
        fall = min(1.0, max(0.0, 3.0 - y) / 2.1)
        return Vector((u * w, y + 0.16 * fall * u ** 4 - 0.1 * fall * (1 - math.cos(u * 3 * math.pi)) / 2, z + g - 0.24 * u * u * (1 - 0.6 * fall) + 0.085 * fall * math.cos(u * 3 * math.pi)))
    forrado(m, "TorsoCapa", AZUL2, "TorsoForro", RAIO2, [[back(u, y) for u in us] for y, _, _ in lines], 0.07, (0, -2.0))
    raio(m, "TorsoRaio", RAIO1, lambda x, y, g=0.0: back(-x / 1.06, y, g), 0.0, 2.36, 1.75, 0.95, 0.08)

    # a gola alta, aberta na frente
    def collar(a, v):
        c = math.cos(math.radians(a) / 2)
        r = 0.55 + 0.47 * v ** 0.8 + 0.1 * v * c
        return Vector((-r * math.sin(math.radians(a)) * 1.06, 3.3 + 1.12 * v * (0.58 + 0.42 * math.cos(math.radians(a) / 1.4)), r * math.cos(math.radians(a)) * 0.95))
    forrado(m, "TorsoCapa", AZUL2, "TorsoForro", RAIO2, [[collar(-128 + 32 * i, v) for i in range(9)] for v in (1.0, 0.5, 0.0)], 0.07, (0, 0))
    body = who.loft(TORSO)
    for s in (-1, 1):
        m.tube("TorsoCapa", AZUL2, [(s * 0.7, 3.24, -0.5), (s * 0.74, 3.58, -0.24), (s * 0.74, 3.56, 0.36)], [0.13, 0.17, 0.15], segments=4, cap_rings=1)
        m.dome("TorsoRaio", RAIO1, 0.19, 0.12, pos=(s * 0.69, 3.2, -0.57), rot=(-82, 0, 0), segments=8, rings=1)
        # o peito e o começo do tanquinho (o resto o cinturão tapa)
        patch(m, "TorsoPeito", BARE, oval(s * 0.39, 2.99, 0.4, 0.27, 9, square=2.4), 0.14, where=body.face, rings=2, edge=-0.02, middle=(s * 0.39, 2.99, 0))
        patch(m, "TorsoPeito", BARE, oval(s * 0.19, 2.65, 0.17, 0.1, 7, square=2.6), 0.07, where=body.face, rings=2, edge=-0.02, middle=(s * 0.2, 2.65, 0))
    m.tube("TorsoRaio", RAIO1, [(-0.66, 3.18, -0.66), (-0.34, 3.05, -0.75), (0.0, 3.0, -0.76), (0.34, 3.05, -0.75), (0.66, 3.18, -0.66)], [0.05] * 5, segments=4, cap_rings=1)


def cinturao_trovao(m):
    """O cinturão de campeão: a cinta, a chapa de ouro com o raio no esmalte e as duas chapas de lado com as pedras."""
    strap = Loft([(2.06, 0.8, 0.6), (2.1, 0.87, 0.67), (2.38, 0.87, 0.67), (2.42, 0.79, 0.59)], 2.6)
    band(m, "HipCinta", AZUL2, strap, [2.06, 2.1, 2.38, 2.42], grow=0, cols=14)
    # a chapa acompanha a barriga (uma casca redonda na frente dela), com a beirada enterrada
    def belly(x, y, g=0.0):
        t = math.asin(max(-1, min(1, x / 0.92)))
        return Vector(((0.92 + g) * math.sin(t), y, -(0.69 + g) * math.cos(t)))
    plate = [(0.63 * math.cos(2 * math.pi * k / 12) * (1.06 if k % 6 == 0 else 1), 2.23 + 0.37 * math.sin(2 * math.pi * k / 12) * (1.12 if k % 6 == 3 else 1)) for k in range(12)]
    sticker(m, "HipChapa", GOLD, plate, belly, 0.13, 0.88, sink=0.16)
    sticker(m, "HipCinta", AZUL2, oval(0, 2.23, 0.29, 0.27, 9), belly, 0.165, 0.86, sink=-0.1)
    raio(m, "HipChapa", GOLD, lambda x, y, g=0.0: belly(x, y, 0.16 + g), 0.0, 2.23, 0.42, 0.95, 0.045)
    for s in (-1, 1):
        def side(u, v, g=0.0):
            return strap.point(s * (47 + 62 * u), 2.24 + v, g)
        sticker(m, "HipChapa", GOLD, [(0.27, 0.13), (0.16, 0.2), (-0.16, 0.2), (-0.27, 0.13), (-0.27, -0.13), (-0.16, -0.2), (0.16, -0.2), (0.27, -0.13)], side, 0.09, 0.86)
        sticker(m, "HipPedra", PEDRA, oval(0, 0, 0.115, 0.115, 7), side, 0.17, 0.6, sink=-0.05)


def soco(m, who, s):
    """O punho fechado (a palma é a mão do corpo), com a faixa enrolada até o meio dos dedos."""
    hand, k = "HandR" if s > 0 else "HandL", 1.12
    c = who.at(s * 1.0, 1.66, 0)
    x, y = c.x, c.y
    for z, r in ((-0.21, 0.118), (0.0, 0.126), (0.2, 0.114)):
        z *= k
        m.tube(hand + "Mao", BARE, [(x + s * 0.09 * k, y - 0.08 * k, z), (x + s * 0.0, y - 0.27 * k, z * 1.03), (x - s * 0.2 * k, y - 0.19 * k, z), (x - s * 0.2 * k, y - 0.0, z * 0.95)], [r * k, r * 1.04 * k, r * k, r * 0.8 * k],
               segments=6, cap_rings=1)
    m.tube(hand + "Mao", BARE, [(x + s * 0.02, y - 0.02 * k, -0.27 * k), (x - s * 0.13 * k, y - 0.1 * k, -0.38 * k), (x - s * 0.27 * k, y - 0.13 * k, -0.22 * k)], [0.1 * k, 0.108 * k, 0.09 * k], segments=6, cap_rings=1)
    wrap_ = Loft([(y - 0.19, 0.19, 0.26, x, 0), (y - 0.14, 0.302, 0.392, x, 0), (y - 0.01, 0.28, 0.366, x, 0), (y + 0.02, 0.302, 0.384, x, 0), (y + 0.14, 0.262, 0.326, x, 0), (y + 0.3, 0.2, 0.22, x, 0)], 2.2)

    def bands(bm):
        n = 8
        grid = [[bm.verts.new(wrap_.point(360 * i / n, v, 0) + Vector((0, 0.06 * math.sin(math.radians(360 * i / n + 40)), 0))) for i in range(n)] for v, *_ in wrap_.rings]
        for a, b in zip(grid, grid[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    add_open(m, hand + "Faixa", FAIXA, bands, middle=(x, y, 0))


def braco_trovao(m, who, s):
    """O muque, a munhequeira (o azul é o antebraço do corpo) com as beiradas e o raio, e o punho enfaixado."""
    arm, fore = ("ArmR", "ForeR") if s > 0 else ("ArmL", "ForeL")
    beef = Loft([(2.48, 0, 0, s * 1.15), (2.54, 0.2, 0.2, s * 1.15), (2.72, 0.32, 0.34, s * 1.14), (2.9, 0.35, 0.39, s * 1.12), (3.05, 0.33, 0.35, s * 1.09), (3.24, 0.43, 0.43, s * 1.06), (3.44, 0.33, 0.34, s * 0.98), (3.56, 0, 0, s * 0.88)], 2.0)
    m.add(arm + "Musculo", BARE, beef.shape, segments=7)
    body = who.loft(FORE, s)
    for y in (2.04, 2.56):
        stripe(m, fore + "Raio", RAIO1, body, y, 0.085, cols=8, grow=0.075)
    raio(m, fore + "Raio", RAIO1, lambda u, v, g=0.0: body.point(s * 90 - math.degrees(u / 0.26), v, g), 0.0, 2.3, 0.36, 0.95, 0.055)


def perna_trovao(m, who, s):
    """A malha azul (a coxa do corpo) com a listra e o raio, a joelheira e o cadarço da bota (a bota e a sola são do corpo)."""
    leg, shin = ("LegR", "ShinR") if s > 0 else ("LegL", "ShinL")
    thigh, boot = who.loft(LEG, s), who.loft(SHIN, s)
    stripe(m, leg + "Raio", RAIO1, thigh, 1.46, 0.075, cols=8, grow=0.06)
    raio(m, leg + "Raio", RAIO1, lambda u, v, g=0.0: thigh.point(s * 62 - math.degrees(u / 0.38), v, g), 0.0, 1.76, 0.4, 1.0, 0.055)
    x = who.at(s * 0.38, 0, 0).x
    pad = Loft([(0.96, 0.305, 0.32, x, 0), (1.01, 0.36, 0.385, x, -0.02), (1.17, 0.36, 0.45, x, -0.07), (1.33, 0.375, 0.41, x, -0.02), (1.38, 0.345, 0.375, x, 0)], 2.2)
    band(m, shin + "Joelheira", FAIXA, pad, [0.96, 1.01, 1.17, 1.33, 1.38], grow=0, cols=8)

    def lid_(bm):  # a tampa de cima: com o joelho dobrado se vê a joelheira por dentro
        top = bm.verts.new((x, 1.41, 0.02))
        ring = [bm.verts.new(pad.point(360 * i / 8, 1.38, 0)) for i in range(8)]
        for i in range(8):
            bm.faces.new((ring[i], ring[(i + 1) % 8], top))
    add_open(m, shin + "Joelheira", FAIXA, lid_, middle=(x, 0, 0))
    turns = [(-18, 0.9), (18, 0.81), (-18, 0.72), (18, 0.63), (-18, 0.54)]
    m.sweep(shin + "Joelheira", FAIXA, [boot.point(t, v, 0.02) for t, v in turns], 0.036, segments=3)


def trovao():
    m, who = Gente("CasTrovao"), Medida("Trovao")
    cara_trovao(m)
    capa_trovao(m, who)
    cinturao_trovao(m)
    for s in (-1, 1):
        braco_trovao(m, who, s)
        soco(m, who, s)
        perna_trovao(m, who, s)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Cavaleiro Dourado
# ---------------------------------------------------------------------------

ROXO, ROXO2, ROXO3, ESCURO = Casa.ROXO, Casa.ROXO2, Casa.ROXO3, Casa.ESCURO
OURO, OURO2 = C("F7B730"), C("D0801E")  # o ouro de antes era de metal, que escurece: sem ele, a mesma cor pede um tom mais fundo
CIANO, RUIVO, PALIDO = C("A9F6FF"), C("C65A28"), Casa.GUARDAS["CasaCavaleiro"]["Skin"]
VOLTAS = (-76, -57, -38, -19, 0, 19, 38, 57, 76, 108, 144, 180, 216, 252)  # as colunas do elmo: oito vãos na frente, na fresta, e seis atrás


def fresta(turn, up):
    """A beirada de cima (up = 1) e a de baixo (-1) da fresta do elmo, em altura do rosto: alta no meio de cada olho, fechando nas pontas e no nariz."""
    a = abs((turn + 180) % 360 - 180)
    return 0.125 + up * 0.28 * max(0.0, 1 - (min(a, 76) / 76) ** 5) - (0.085 if up > 0 else -0.05) * math.exp(-(a / 11) ** 2)


def elmo(m):
    """O elmo de penacho, com a fresta aberta de verdade: atrás dela é escuro, e os olhos dele ficam na frente do escuro. Sai inteiro quando ele cai."""
    n = len(VOLTAS)

    def helmet(bm):
        far = [0.13 + 0.05 * min(1.0, max(0.0, abs((t + 180) % 360 - 180) - 57) / 40) for t in VOLTAS]
        lines = [lambda t: 0.69, lambda t: 0.52, lambda t: fresta(t, 1) if abs(t) <= 76 else 0.25, lambda t: fresta(t, -1) if abs(t) <= 76 else -0.06, lambda t: -0.42, lambda t: -0.76]
        # (a folga a mais de cada fileira: em cima e atrás o elmo passa por fora do cabelo; embaixo ele abre a boca)
        more = [(0.04, 0.055), (0.01, 0.02), (0, 0), (0, 0.07), (0, 0.065), (0.05, 0.05)]
        grid = [[bm.verts.new(on_head(t, line(t), g + more[j][abs(t - 180) < 100])) for t, g in zip(VOLTAS, far)] for j, line in enumerate(lines)]
        pole = bm.verts.new((0, HEAD_Y + 0.98, 0))
        for k in range(n):
            bm.faces.new((pole, grid[0][k], grid[0][(k + 1) % n]))
        for j, (a, b) in enumerate(zip(grid, grid[1:])):
            for k in range(n):
                if j != 2 or k >= 8:
                    bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    add_open(m, "HeadElmo", OURO, helmet, middle=(0, HEAD_Y, 0))

    def dark(bm):
        a, c, b = ([bm.verts.new(on_head(t, y(t), 0.055)) for t in VOLTAS[:9]] for y in (lambda t: fresta(t, 1) + 0.04, lambda t: 0.125, lambda t: fresta(t, -1) - 0.04))
        for up, low in ((a, c), (c, b)):
            for k in range(8):
                bm.faces.new((up[k], low[k], low[k + 1], up[k + 1]))
    add_open(m, "HeadFresta", ESCURO, dark, middle=(0, HEAD_Y, 0))
    for up in (1, -1):
        path = []
        for t in VOLTAS[:9]:
            p = on_head(t, fresta(t, up), 0.105)
            path.append((p, (on_head(t, fresta(t, up), 0.3) - p).normalized(), UP * up))
        hem(m, "HeadBeirada", OURO2, path, [(-0.09, 0.0), (0.09, 0.0), (0.0, 0.12)], closed=False, middle=(0, HEAD_Y + fresta(20, up) - 0.2 * up, 0))

    # o focinho com a grade, por onde ele bufa
    at, size = Vector((0, HEAD_Y - 0.34, -0.55)), Vector((0.46, 0.33, 0.52))
    Quadro(m, lp.place(tuple(at), (-90, 0, 0), (size.x, size.z, size.y))).open("HeadElmo", OURO, lambda bm: torno(bm, [(1.0, 0.0), (0.866, 0.5), (0.5, 0.866), (0.0, 1.0)], 9), (0, 0, 0))

    def snout(x, y, g=0.0):
        u, v = x / size.x, y / size.y
        w = math.sqrt(max(0.02, 1 - u * u - v * v))
        return at + Vector((x, y, -size.z * w)) + Vector((u, v, -w)).normalized() * g
    for x, tall in ((-0.24, 0.1), (-0.12, 0.15), (0.0, 0.165), (0.12, 0.15), (0.24, 0.1)):
        def slot(bm):
            rows = [[bm.verts.new(snout(x + w * s, tall * h - 0.03, 0.014)) for s in (-1, 1)] for h, w in ((1, 0.012), (0.45, 0.034), (-0.45, 0.034), (-1, 0.012))]
            for a, b in zip(rows, rows[1:]):
                bm.faces.new((a[0], a[1], b[1], b[0]))
        add_open(m, "HeadFresta", ESCURO, slot, middle=tuple(at))

    # a crista, os pinos da viseira, o bocal e o penacho
    puffy(m, "HeadBeirada", OURO2, lambda x, y, g=0.0: skull(180 if y < 0 else 0, abs(y), 0.15 + 0.07 * min(1.0, max(0.0, -y) / 50) + g) + Vector((x, 0, 0)),
          [(48, 0.04), (30, 0.1), (0.1, 0.12), (-36, 0.12), (-70, 0.1), (-104, 0.04)], 0.1, edge=-0.06)
    for s in (-1, 1):
        q = Quadro(m, lp.place((s * 0.79, HEAD_Y - 0.02, 0.03), (0, 0, -s * 90)))
        q.open("HeadBeirada", OURO2, lambda bm: torno(bm, [(0.23, 0.0), (0.0, 0.17)], 7), (0, -0.3, 0))
    Quadro(m, lp.place((0, HEAD_Y + 0.95, 0.04))).open("HeadBeirada", OURO2, lambda bm: torno(bm, [(0.2, -0.06), (0.12, 0.08), (0.18, 0.22)], 7), (0, 0.08, 0))
    for x, k, color, fat in ((0.0, 1.06, ROXO, 0.33), (-0.25, 0.8, ROXO2, 0.26), (0.25, 0.8, ROXO2, 0.26)):
        arc = [(0.3, 0.0, 0.0), (1.0, 0.69, 0.1), (1.6, 0.94, 0.54), (2.1, 0.76, 0.95), (2.4, 0.17, 1.08)]  # (para o lado, para cima, para trás)
        m.tube("HeadPena", color, [(x * side, HEAD_Y + 1.09 + up * k, 0.04 + back_ * k) for side, up, back_ in arc], [0.09, fat * 0.8, fat, fat * 0.78, 0.03], segments=6, cap_rings=1)


def cara_cavaleiro(m):
    """Quem está lá dentro: olho arregalado (na fresta ele brilha azulado, como sempre), sobrancelha ruiva, dentuço, e o cabelo amassado pelo elmo."""
    x0, y0, w, h = 0.245, 0.13, 0.205, 0.235
    for s in (-1, 1):
        on = olho(m, s * x0, y0, w, h, 0.2, (s * 0.2, y0 - 0.035, 0.09, 0.115), CIANO, ESCURO)
    pisca(m, PALIDO, x0, y0, w, h, on)
    brows(m, RUIVO, {1: [(0.45, 0.3), (0.28, 0.42), (0.08, 0.41)], -1: [(0.45, 0.3), (0.27, 0.36), (0.08, 0.33)]}, [(0.44, 0.41), (0.25, 0.29), (0.06, 0.12)], 0.072, 0.13, segments=4)
    patch(m, "HeadBoca", MOUTH, [(-0.2, -0.4), (0.0, -0.385), (0.2, -0.4), (0.16, -0.5), (0.0, -0.55), (-0.16, -0.5)], 0.05, rings=1, edge=0.01)
    for s in (-1, 1):
        patch(m, "HeadDente", WHITE, [(s * 0.004, -0.39), (s * 0.1, -0.395), (s * 0.09, -0.49), (s * 0.012, -0.5)], 0.085, rings=1, edge=0.05)

    # o cabelo achatado pelo elmo: colado na cabeça, com as pontas grudadas na testa e na nuca, cada uma para um lado
    tips = ((0, 47), (22, 63), (44, 50), (66, 68), (92, 92), (122, 116), (150, 106), (180, 122), (210, 106), (238, 117), (268, 93), (294, 62), (316, 70), (338, 54))

    def hair(bm):
        rows = [[bm.verts.new(skull(t + skew, low * v, g)) for t, low in tips] for v, g, skew in ((0.45, 0.025, 0), (0.86, 0.025, 5), (1.0, -0.03, 9))]
        pole = bm.verts.new(skull(0, 0, 0.05))
        n = len(tips)
        over = [bm.faces.new((pole, rows[0][k], rows[0][(k + 1) % n])) for k in range(n)]
        for a, b in zip(rows, rows[1:]):
            made = [bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n])) for k in range(n)]
            over += made if b is rows[1] else []
        clear(over)
    add_open(m, "HeadCabelo", RUIVO, hair, middle=(0, HEAD_Y, 0))


def volante(q, label, color, r, spot, knobs=6, middle=True):
    """O volante do cofre: um X de quatro braços com a bolota em cada ponta e uma no meio, na chapa de frente para -z."""
    x, y, z = spot
    cross = []
    for k in range(4):
        a = math.radians(45 + 90 * k)
        for da, far in ((-45, 0.26), (-13, 0.84), (13, 0.84)):
            cross.append((x + r * far * math.cos(a + math.radians(da)), y + r * far * math.sin(a + math.radians(da))))
    sticker(q.m, label, color, cross, lambda u, v, g=0.0: q.p(u, v, z - g), 0.055, 0.72)
    for k in range(5 if middle else 4):
        a, far, fat = math.radians(45 + 90 * k), 0.0 if k == 4 else r * 0.86, r * (0.4 if k == 4 else 0.3)
        knob = Quadro(q.m, q.at @ lp.place((x + far * math.cos(a), y + far * math.sin(a), z), (-90, 0, 0)))
        knob.open(label, color, lambda bm: torno(bm, [(fat, 0.0), (0.0, fat * 0.45 + 0.05)], knobs), (0, -0.2, 0))


COURACA = Loft([(2.7, 0.8, 0.66, 0, -0.03), (3.06, 0.9, 0.84, 0, -0.09), (3.48, 0.96, 0.86, 0, -0.08), (3.82, 0.9, 0.68, 0, -0.02), (4.04, 0.62, 0.52)], 2.4)


def couraca(m):
    """O peitoral estufado com o brasão do cofre, o gorjal, o cinto e as ombreiras redondas (vão com o tronco: o braço gira dentro delas). Atrás, ele é aberto e vem
    amarrado, feito tênis."""
    band(m, "TorsoCouraca", OURO, COURACA, [r[0] for r in COURACA.rings], grow=0, cols=12)
    neck = Loft([(3.86, 0.84, 0.66), (3.99, 0.93, 0.74), (4.12, 0.8, 0.65), (4.18, 0.58, 0.5)], 2.3)
    band(m, "TorsoBeirada", OURO2, neck, [r[0] for r in neck.rings], grow=0, cols=10)
    belt = Loft([(2.52, 0.78, 0.6), (2.66, 0.93, 0.77, 0, -0.03), (2.82, 0.84, 0.68, 0, -0.04)], 2.5)
    band(m, "TorsoBeirada", OURO2, belt, [r[0] for r in belt.rings], grow=0, cols=10)
    front = Quadro(m, lp.place((0, 3.32, -0.955), (2, 0, 0)))
    front.open("TorsoBrasao", ROXO, lambda bm: torno(bm, [(0.42, 0.0), (0.0, 0.07)], 12, lp.place((0, 0, 0.03), (-90, 0, 0))), (0, 0, 0.5))

    def ring(bm):
        rows = [[bm.verts.new((r * math.cos(2 * math.pi * k / 12), r * math.sin(2 * math.pi * k / 12), z)) for k in range(12)] for r, z in ((0.39, -0.01), (0.46, -0.1), (0.55, 0.1))]
        for a, b in zip(rows, rows[1:]):
            for k in range(12):
                bm.faces.new((a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]))
    front.open("TorsoBeirada", OURO2, ring, (0, 0, 0.6))
    volante(front, "TorsoCouraca", OURO, 0.36, (0, 0, -0.02))
    def stone(at):
        Quadro(m, at).open("TorsoBrasao", ROXO, lambda bm: torno(bm, [(0.17, -0.03), (0.0, 0.13)], 7), (0, -0.3, 0))
    stone(lp.place((0, 2.66, -0.77), (-90, 0, 0)))
    for s in (-1, 1):
        q = Quadro(m, lp.place((s * 1.04, 3.7, 0), (0, 0, -s * 14)))
        q.open("TorsoCouraca", OURO, lambda bm: torno(bm, [(0.61, -0.08), (0.57, 0.2), (0.36, 0.44), (0.0, 0.54)], 9), (0, 0, 0))
        q.open("TorsoBeirada", OURO2, lambda bm: torno(bm, [(0.42, -0.26), (0.69, -0.17), (0.6, -0.02)], 9), (0, 0, 0))
        stone(q.at @ lp.place((s * 0.56, 0.19, 0), (0, 0, -s * 72)))

    # as costas: o vão roxo, o cadarço e o laço
    def back_(x, y, g=0.0):
        return COURACA.face(x, y, g, 1)
    ribbon(m, "TorsoBrasao", ROXO, back_, [(3.74, -0.1, 0.1), (3.48, -0.18, 0.18), (3.06, -0.18, 0.18), (2.84, -0.1, 0.1)], 0.03)
    m.sweep("TorsoBeirada", OURO2, [back_(x, y, 0.055) for x, y in ((-0.25, 2.98), (0.25, 3.14), (-0.25, 3.3), (0.25, 3.46), (-0.25, 3.6))], 0.036, segments=3)
    for s in (-1, 1):
        puffy(m, "TorsoBeirada", OURO2, lambda x, y, g=0.0: back_(s * y, 3.6 + 0.36 * y + x, g + 0.03), [(0.0, 0.03), (0.2, 0.11), (0.38, 0.02)], 0.1)


def saiote(m):
    """O pano roxo de pregas e, por cima, as chapas redondas de ouro."""
    n = 12
    lines = [(2.6, 0.74, 0.56, 0), (2.28, 0.92, 0.75, 0.02), (1.94, 1.03, 0.87, 0.05), (1.96, 0.86, 0.7, 0)]

    def pano(bm):
        rows = [[bm.verts.new(Loft([(y, w, d), (y + 1, w, d)], 2.2).point(360 * (i + 0.5) / n, y, wave * (1 if i % 2 else -1))) for i in range(n)] for y, w, d, wave in lines]
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    add_open(m, "HipPano", ROXO3, pano, middle=(0, 2.25, 0))
    skirt = Loft([(1.9, 1.06, 0.91), (2.3, 0.94, 0.77), (2.66, 0.8, 0.62)], 2.2)
    for a in (0, 50, -50, 104, -104, 156, -156):
        puffy(m, "HipChapa", OURO, lambda x, y, g=0.0: skirt.point(a + x, y, g + 0.006), [(2.64, 19), (2.36, 23), (2.12, 21), (2.0, 11)], 0.08, flat=True)


def braco_cavaleiro(m, who, s):
    """A cotoveleira e o cano da manopla; no esquerdo, o escudo preso no antebraço, com o brasão."""
    fore = "ForeR" if s > 0 else "ForeL"
    e, f = who.at(s * 0.935, 2.52, 0), who.at(s * 0.965, 2.05, 0)
    # (de fundo chato, para a beirada cortar o braço numa linha limpa; o alto fechado some dentro da manga, e o cotovelo dobra sem abrir)
    Quadro(m, lp.place((e.x, e.y, 0.01))).open(fore + "Cano", OURO, lambda bm: torno(bm, [(0.2, -0.21), (0.4, -0.17), (0.46, 0.05), (0.0, 0.28)], 8), (0, 0, 0))
    Quadro(m, lp.place((f.x, 0, 0))).open(fore + "Cano", OURO, lambda bm: torno(bm, [(0.21, 2.27), (0.29, 2.34), (0.38, 2.64), (0.22, 2.65)], 7), (0, 2.5, 0))
    if s > 0:
        return
    # com o antebraço atravessado na frente do corpo, o alto dele é a frente do braço caído e a cara dele é o lado de fora; um pouco torto na correia, para olhar mais
    # para a frente e menos para o céu
    q = Quadro(m, lp.Matrix(((0, 0, 1, -1.6), (-1, 0, 0, 2.62), (0, -1, 0, -0.04), (0, 0, 0, 1))) @ lp.place((0, 0, 0), (-18, -15, 0)))
    outline = [(-0.66, 0.68), (-0.33, 0.8), (0.0, 0.87), (0.33, 0.8), (0.66, 0.68), (0.75, 0.13), (0.57, -0.46), (0.0, -1.03), (-0.57, -0.46), (-0.75, 0.13)]

    def bent(x, y, f_=0.0):
        return (x, y, 0.24 * x * x - f_)
    for label, color, k, deep, high in (("Beira", OURO2, 1.0, -0.12, 0.05), ("Cano", OURO, 0.86, 0.0, 0.12)):
        edge = [bent(x * k * 0.97, y * k * 0.97, high) for x, y in outline]
        q.open(fore + label, color, lambda bm: Casa.shape_escudo(bm, [bent(x * k, y * k, deep) for x, y in outline], edge, bent(0, 0, high + 0.05), bent(0, 0, -0.12) if k == 1.0 else None), (0, 0, 0))

    def plate_(x, y, g=0.0):
        """O ponto (x, y) da chapa de ouro (um leque de triângulos do meio até a beirada), g para fora."""
        for a, b in zip(edge, edge[1:] + edge[:1]):
            d = a[0] * b[1] - a[1] * b[0]
            u, v = (x * b[1] - y * b[0]) / d, (a[0] * y - a[1] * x) / d
            if u >= -1e-6 and v >= -1e-6:
                break
        return q.p(x, y, -0.17 * (1 - u - v) + a[2] * u + b[2] * v - g)
    patch(m, fore + "Brasao", ROXO, oval(0, 0.08, 0.4, 0.4, 10), 0.05, where=plate_, rings=1, edge=0.02, middle=tuple(q.p(0, 0, 1)))
    volante(q, fore + "Cano", OURO, 0.33, (0, 0.08, -0.2), knobs=5, middle=False)


def martelao(m, who):
    """O martelão: um batedor de bife gigante de ouro. A cara de pinos é a de baixo, a que bate."""
    q = NaMao(m, who, GRIP, TURN)
    q.tube("Cabo", ROXO3, [(0, -0.5, 0), (0, 1.3, 0)], [0.13, 0.13], segments=6)
    q.add("Mao", OURO2, lp.shape_lathe, profile=[(0.0, -0.78), (0.2, -0.65), (0.2, -0.48), (0.0, -0.36)], segments=6)
    head = lp.place((0, 1.5, 0), (-90, 0, 0)) @ lp.place((0, 0, 0), (0, 90, 0))  # o barril deitado: a cara de pinos para -z (e a cinta com as quinas em cima das dele)
    q.add("Martelo", OURO, lp.shape_lathe, (0, 1.5, 0), (-90, 0, 0), profile=[(0.0, -0.66), (0.44, -0.63), (0.5, -0.36), (0.39, -0.22), (0.39, 0.22), (0.5, 0.36), (0.45, 0.65), (0.0, 0.68)], segments=9)
    q.open("Mao", OURO2, lambda bm: torno(bm, [(0.37, -0.13), (0.46, 0.0), (0.37, 0.13)], 9, head), (0, 1.5, 0))
    for x, y in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)):
        q.open("Mao", OURO2, lambda bm: torno(bm, [(0.14, -0.02), (0.0, 0.13)], 5, lp.place((x, 1.5 + y, -0.655), (-90, 0, 0))), (x, 1.5 + y, 0))
    punho(m, "HandRMao", OURO2, who, 1, hold=0.145, k=1.16, segments=5)


def perna_cavaleiro(m, who, s):
    """A joelheira, a quina da canela e o sapato de ferro pontudo (o coxote e a canela são do corpo, em ouro)."""
    shin, name = ("ShinR", "FootR") if s > 0 else ("ShinL", "FootL")
    k = who.at(s * 0.385, 1.1, 0)
    Quadro(m, lp.place((k.x, k.y, -0.05), (0, 0, 0), (0.43, 1, 0.47))).open(shin + "Joelheira", OURO2, lambda bm: torno(bm, [(0.5, -0.22), (0.96, -0.17), (1.0, 0.05), (0.7, 0.22), (0.0, 0.28)], 8), (0, 0, 0))
    greave = who.loft(SHIN, s)
    puffy(m, shin + "Joelheira", OURO2, lambda x, y, g=0.0: greave.point(x, y, g), [(1.14, 13), (0.8, 13), (0.5, 5)], 0.09)
    x = who.at(s * 0.39, 0, 0).x
    Loja.along(m, name + "Sapato", OURO2, x, [(0.34, 0.0, 0.42, 0.2), (0.14, 0.0, 0.6, 0.32), (-0.3, 0.0, 0.44, 0.36), (-0.66, 0.02, 0.29, 0.25), (-1.02, 0.18, 0.25, 0.03)], 7, 2.3)


def cavaleiro():
    m, who = Gente("CasCavaleiro"), Medida("Cavaleiro")
    cara_cavaleiro(m)
    elmo(m)
    couraca(m)
    saiote(m)
    martelao(m, who)
    for s in (-1, 1):
        braco_cavaleiro(m, who, s)
        perna_cavaleiro(m, who, s)
    return who.settle(m)


PEOPLE = [ze, neide, tonhao, trovao, cavaleiro]


def build():
    return [f() for f in PEOPLE]


if __name__ == "__main__":
    lp.run(build)
