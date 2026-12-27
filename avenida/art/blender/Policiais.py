"""Os cinco policiais da avenida (Config.PoliceLook.People): uma polícia só, atrapalhada e simpática, toda de azul vivo e ouro.

  PolNovato     Soldado Novato: o moleque de orelhão, o quepe três números maior e o macarrão de piscina no lugar do cassetete
  PolMagrela    Cabo Magrela: a girafa, de quepinho em cima do rabo de cavalo, com o binóculo na mão
  PolBigode     Tenente Vassoura: peito de pombo, perninha fina e o bigode ruivo que passa dos lados do rosto
  PolCoxinha    Sargento Coxinha: a barriga que estourou o botão, o guardanapo e a coxinha mordida
  PolLurdinha   Dona Lurdinha: baixinha e brava, de coque, óculos fundo de garrafa e o chinelo na mão

O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada um; o rótulo diz o membro.
Como nos ladrões (Ladroes.py), se desenha no tamanho FINAL de cada um (Farda) e no fim a conta volta para o boneco padrão. A arma já vem na mão direita,
apontada para a frente, com os dedos fechados nela: é assim que o Tool da ficha (At e Turn) a descreve para os clipes.
Rótulos que o jogo procura: HeadOlho, HeadPupila, HeadPisca e HeadPiscaRisco (o olho fechado), HeadBoca (abre no grito), HeadSobra e HeadBrava (as sobrancelhas
de sempre e as de bravo) e os do Hat da ficha, que voam quando ele cai: por baixo tem cabeça. Cada um deles tem uma cor só sua na cabeça (às vezes por um
tiquinho): na Person, a mesma cor no mesmo membro vira uma peça só.

Rodar: python3 avenida/art/blender/build_all.py Policiais      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=policia)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Ladroes import EYE, MOUTH, PUPIL, TEETH, UP, Medida, Softer, dome, hem, sheet, stripe, wink  # noqa: E402
from Pedestres import HEAD_Y, SLEEVE, TORSO, Loft, add_open, face, lock, oval, patch, shell, skull, smile  # noqa: E402

POLICE_TRIS = 1500

# altura, largura e cabeça de cada um: as do Config.PoliceLook (o test_policia_3d.py confere)
SIZES = {"Novato": (0.9, 0.86, 1.06), "Magrela": (1.22, 0.8, 0.24), "Bigode": (1.02, 0.9, 1.0), "Coxinha": (0.97, 1.25, 0.98), "Lurdinha": (0.8, 1.0, 1.06)}

# a farda é a mesma em todos: o azul vivo, o azul fundo, o quase preto e o ouro
BLUE = lp.rgb(36, 122, 246)
DEEP = lp.rgb(24, 70, 178)
NIGHT = lp.rgb(28, 30, 54)
GOLD = lp.rgb(255, 200, 66)


class Farda(Medida):
    """O tamanho de cada um (a Medida dos ladrões, com a tabela daqui)."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Policial(Softer):
    """A pessoa com a sombra macia dos ladrões, no peso da polícia."""

    def __init__(self, name):
        super().__init__(name)
        self.limit = POLICE_TRIS


def near(color, d=2):
    """A mesma cor por um tiquinho: outra peça para o jogo, a mesma para quem olha."""
    return lp.rgb(*(min(255, max(0, c + (d if c < 250 else -d))) for c in color))


# ---------------------------------------------------------------------------
# a farda
# ---------------------------------------------------------------------------

def star(cx, cy, r, tilt=12, inner=0.48):
    """O contorno da estrela torta, o brasão desta polícia."""
    return [(cx + k * math.sin(a), cy + k * math.cos(a)) for i in range(10) for k, a in ((r if i % 2 == 0 else r * inner, math.radians(36 * i + tilt)),)]


class Quepe:
    """O quepe, no quadro dele: a origem é o meio da boca, -Z a frente. at = onde ela fica (y a partir do meio do crânio); mouth e top = as meias medidas (x, z)
    da boca e do alto; band e crown = as alturas da faixa e do pano; peak = quanto a frente sobe a mais; lean = tombado (para trás, para a direita dele)."""

    def __init__(self, at, mouth, top, band, crown, peak=0.12, lean=(0, 0)):
        (rx, rz), (tx, tz) = mouth, top
        self.band, self.tall, self.peak = band, band + crown, peak
        self.rows = [(0.0, rx, rz), (band, rx, rz), (band + crown * 0.4, rx + (tx - rx) * 0.72, rz + (tz - rz) * 0.72), (band + crown * 0.76, tx, tz), (band + crown, tx * 0.88, tz * 0.88)]
        self.where = lp.place((at[0], HEAD_Y + at[1], at[2]), (lean[0], 0, lean[1]))

    def local(self, turn, y, grow=0.0):
        rows = self.rows
        a, b = next(((p, q) for p, q in zip(rows, rows[1:]) if y <= q[0]), (rows[-2], rows[-1]))
        t = min(1.0, max(0.0, (y - a[0]) / max(1e-6, b[0] - a[0])))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        up = self.peak * (1 + c) / 2 * max(0.0, y - self.band) / (self.tall - self.band)
        return Vector(((a[1] + (b[1] - a[1]) * t + grow) * s, y + up, -(a[2] + (b[2] - a[2]) * t + grow) * c))

    def point(self, turn, y, grow=0.0):
        return self.where @ self.local(turn, y, grow)

    def front(self, x, y, g=0.0):
        """O ponto da frente do quepe, x para o lado e y para cima da boca: para o brasão."""
        wide = abs(self.local(90, y).x)
        return self.point(math.degrees(math.asin(max(-0.98, min(0.98, x / wide)))), y, g)

    def draw(self, m, color=BLUE, segments=16, visor=(0.3, 60, 0.1), badge=0.17, cloth="HeadQuepe", low=0.42):
        """O pano, a faixa com o fundo, a aba, o cordão e a estrela. Sem `cloth`, só a faixa (com tampa, no lugar do fundo) e a aba. low = a altura da estrela no pano."""
        middle = tuple(self.where @ Vector((0, self.band, 0)))
        turns = [360 * (i + 0.5) / segments for i in range(segments)]

        def rings(bm, levels, end, grow=0.0):
            made = [[bm.verts.new(self.point(t, y, grow)) for t in turns] for y in levels]
            for a, b in zip(made, made[1:]):
                for i in range(segments):
                    j = (i + 1) % segments
                    bm.faces.new((a[i], a[j], b[j], b[i]))
            tip, row = bm.verts.new(self.where @ Vector((0, abs(end), 0))), made[-1] if end > 0 else made[0]
            for i in range(segments):
                bm.faces.new((row[i], row[(i + 1) % segments], tip))
        if cloth:
            add_open(m, cloth, color, rings, middle=middle, levels=[r[0] for r in self.rows[1:]], end=self.tall + self.peak / 2 + 0.05)
        add_open(m, "HeadAba", NIGHT, rings, middle=middle, levels=[0, self.band + 0.02], end=-0.02 if cloth else self.band + 0.08, grow=0.035)
        long, span, drop = visor

        def shade(bm):
            rows, cols = [[], [], [], []], 7
            for i in range(cols + 1):
                u = 2 * i / cols - 1
                base = self.local(span * u, 0.04, 0.0)
                tip = self.local(span * u, 0.04, 0.05) + Vector((base.x * 0.1, -drop * (0.5 + u * u), -long * max(0.0, 1 - abs(u) ** 2.4)))
                for row, p in zip(rows, (base + UP * 0.05, tip + UP * 0.025, tip - UP * 0.035, base - UP * 0.02)):
                    row.append(bm.verts.new(self.where @ p))
            for a, b in zip(rows, rows[1:] + rows[:1]):
                for i in range(cols):
                    bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
            for i in (0, cols):
                bm.faces.new([row[i] for row in rows])
        m.add("HeadAba", NIGHT, shade)
        m.sweep("HeadBrasao", GOLD, [self.point(span * u, self.band * 0.6, 0.075) for u in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)], 0.036, segments=3)
        patch(m, "HeadBrasao", GOLD, star(0, self.band + (self.tall - self.band) * low, badge), 0.13, where=self.front, rings=1, edge=0.05, middle=middle)


def belt(m, who, body, y=2.25, half=0.1, cols=12, grow=0.06, buckle=0.13):
    """O cinto com a fivela, na barra da camisa (vai com o tronco: assim é a mesma peça da gola e do distintivo)."""
    stripe(m, "TorsoGola", NIGHT, body, y * who.tall, half, cols, grow)
    if buckle:
        patch(m, "TorsoDistintivo", GOLD, oval(0, y * who.tall, buckle * 1.25, buckle, 8, square=3.4), grow + 0.05, where=body.face, rings=1, edge=grow - 0.02)


def collar(m, who, body, color=NIGHT, y=3.4):
    """A gola: a tira em volta do pescoço e as duas pontas na frente."""
    ring = [(Vector((0.37 * who.wide * math.sin(a), y * who.tall, 0.33 * who.wide * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 10 for k in range(10))]
    hem(m, "TorsoGola", color, ring, [(0.12, -0.12), (0.16, 0.0), (0.02, 0.08)])
    for s in (-1, 1):
        flap = [(s * a * who.wide, (y + b) * who.tall) for a, b in ((0.02, -0.02), (0.36, 0.02), (0.42, -0.2), (0.17, -0.36))]
        patch(m, "TorsoGola", color, flap, 0.09, where=body.face, rings=1, edge=0.05)


def fist(m, who, skin, side=1, y=1.66, fingers=3):
    """Os dedos fechados em volta do cabo, que atravessa a mão da frente para trás: saem das costas da mão, passam por baixo e acabam na palma."""
    hand = "HandR" if side > 0 else "HandL"
    mid, w, t = who.at(0.99 * side, y, 0), who.wide, who.tall
    rx, ry, deep = 0.185 * w, 0.225 * t, 0.2 * w

    def shape(bm):
        rows = []
        for turn, grow in ((28, -0.05), (-22, 0.045), (-72, 0.05), (-122, 0.045), (-172, 0.04), (-206, -0.05)):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            rows.append([bm.verts.new(mid + Vector((side * (rx + g) * c, (ry + g) * s, deep * (2 * j / (2 * fingers) - 1)))) for j in range(2 * fingers + 1) for g in (grow - (0 if j % 2 else 0.055),)])
        for a, b in zip(rows, rows[1:]):
            for j in range(2 * fingers):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    add_open(m, hand + "Dedos", skin, shape, middle=tuple(mid))


# ---------------------------------------------------------------------------
# o rosto
# ---------------------------------------------------------------------------

def eyes(m, skin, x, y, w, h, lift, pupil, n=12):
    """Os dois olhos saltados e o fechado da pancada, no direito. pupil = (quanto olha para dentro, para baixo, meia largura, meia altura)."""
    out = {}
    for s in (-1, 1):
        out[s] = dome(s * x, y, w, h, lift)
        look(m, out[s], (s * x, y, w, h), (s * (x - pupil[0]), y - pupil[1], pupil[2], pupil[3]), lift, n)
    wink(m, near(skin), x, y, w, h, out[1])
    return out


def look(m, on, eye, pupil, lift, n=12, where=face):
    """O branco do olho, a pupila por cima dele (sem afundar no boleado) e o brilho."""
    x, y, w, h = pupil
    middle = tuple(on(eye[0], eye[1], -0.3))
    patch(m, "HeadOlho", EYE, oval(*eye, n), lift, where=where, rings=2, edge=0.02, middle=middle)
    patch(m, "HeadPupila", PUPIL, oval(x, y, w, h, 10), 0.034, where=on, rings=1, edge=0.02, middle=middle)
    patch(m, "HeadOlho", EYE, oval(x - w * 0.34, y + h * 0.36, w * 0.36, h * 0.34, 6), 0.05, where=on, rings=1, edge=0.036, middle=middle)


def brows(m, color, x, y, w, thick, calm, angry, lift=0.1):
    """As sobrancelhas de sempre (HeadSobra) e as de bravo (HeadBrava), cada par numa peça. calm e angry = (a ponta de dentro, a de fora, o arco), a partir de y."""
    for label, tint, (inner, outer, arch) in (("HeadSobra", near(color, 2), calm), ("HeadBrava", near(color, 4), angry)):
        for s in (-1, 1):
            lock(m, label, tint, [face(s * (x - w), y + inner, lift), face(s * x, y + (inner + outer) / 2 + arch, lift), face(s * (x + w), y + outer, lift * 0.7)], [thick * 0.85, thick, thick * 0.5], 4)


def tuft(m, label, color, path, deep, sides=8, long=0.24, flare=1.15, flick=(0, 0, 0)):
    """Um feixe de fios (o bigode de vassoura, o rabo de cavalo): um tubo com sulcos que engorda e acaba num leque de pontas. path = [(ponto, meia altura, meia
    fundura)] do começo para a ponta, deep = o lado da fundura, long = o tamanho das pontas, flare = quanto elas abrem e flick = para onde elas viram."""
    def shape(bm):
        rows, spots = [], [Vector(p) for p, *_ in path]
        for i, (p, tall, wide) in enumerate(path):
            go = (spots[min(len(path) - 1, i + 1)] - spots[max(0, i - 1)]).normalized()
            back = (Vector(deep) - go * go.dot(Vector(deep))).normalized()
            up = back.cross(go)
            rows.append([bm.verts.new(spots[i] + (up * tall * math.sin(a) + back * wide * math.cos(a)) * (1.0 if k % 2 else 0.84)) for k, a in ((k, 2 * math.pi * k / sides) for k in range(sides))])
        for a, b in zip(rows, rows[1:]):
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        bm.faces.new(rows[0])
        end, last = spots[-1], rows[-1]
        go = (end - spots[-2]).normalized()
        inner = bm.verts.new(end + go * 0.03)
        for k in range(0, sides, 2):
            one, two, three = last[k], last[(k + 1) % sides], last[(k + 2) % sides]
            tip = bm.verts.new(end + go * long + Vector(flick) + ((one.co + two.co + three.co) / 3 - end) * flare)
            for f in ((one, two, tip), (two, three, tip), (one, tip, inner), (tip, three, inner)):
                bm.faces.new(f)
    m.add(label, color, shape)


# ---------------------------------------------------------------------------
# Soldado Novato
# ---------------------------------------------------------------------------

def pool_noodle(m, label, color, points, r, segments=7):
    """O macarrão de piscina: o tubo mole com o furo na ponta."""
    def shape(bm):
        rows = []
        go = [(points[min(len(points) - 1, i + 1)] - points[max(0, i - 1)]).normalized() for i in range(len(points))]
        rings = [(p, g, r) for p, g in zip(points, go)]
        rings += [(points[-1] + go[-1] * 0.05, go[-1], r * 0.86), (points[-1] + go[-1] * 0.04, go[-1], r * 0.46), (points[-1] - go[-1] * 0.16, go[-1], r * 0.4)]
        for p, g, size in rings:
            across = Vector((1, 0, 0))
            up = across.cross(g).normalized()
            rows.append([bm.verts.new(p + (across * math.cos(a) + up * math.sin(a)) * size) for a in (2 * math.pi * k / segments for k in range(segments))])
        for a, b in zip(rows, rows[1:]):
            for k in range(segments):
                j = (k + 1) % segments
                bm.faces.new((a[k], a[j], b[j], b[k]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
    m.add(label, color, shape)


def novato():
    m, who = Policial("PolNovato"), Farda("Novato")
    skin, hair, foam, cream = (252, 204, 168), (170, 92, 44), lp.rgb(255, 104, 80), lp.rgb(255, 250, 238)
    burnt = lp.rgb(246, 158, 124)
    # os orelhões queimados de sol: a beirada gorda e o fundo cavado, virados para a frente
    for s in (-1, 1):
        ear = lp.place((s * 0.93, HEAD_Y + 0.02, 0.04), (0, s * -24, s * -10))
        rim = [(0.0, -0.03), (0.24, -0.04), (0.35, -0.12), (0.42, -0.01), (0.3, 0.12), (0.0, 0.15)]

        def dish(bm, ear=ear, rim=rim):
            rows = [[bm.verts.new(ear @ Vector((r * 0.94 * math.cos(a), r * 1.04 * math.sin(a), z))) for a in (2 * math.pi * k / 10 for k in range(10))] if r else [bm.verts.new(ear @ Vector((0, 0, z)))] for r, z in rim]
            for a, b in zip(rows, rows[1:]):
                for k in range(10):
                    j = (k + 1) % 10
                    bm.faces.new((a[0], b[k], b[j]) if len(a) == 1 else (a[k], a[j], b[0]) if len(b) == 1 else (a[k], a[j], b[j], b[k]))
        m.add("HeadOrelha", burnt, dish)
    # o cabelo amassado pelo quepe, com o topete que só aparece quando ele voa
    shell(m, "HeadCabelo", lp.rgb(*hair), (38, 48, 66, 100, 112), 0.07, segments=12, rows=2, tuck=-0.03)
    for (x, z), (dx, up) in (((-0.1, -0.05), (-0.22, 0.3)), ((0.06, 0.05), (0.06, 0.38)), ((0.2, 0.0), (0.3, 0.24))):
        lock(m, "HeadCabelo", lp.rgb(*hair), [(x, HEAD_Y + 0.74, z), (x + dx * 0.4, HEAD_Y + 0.8 + up * 0.55, z), (x + dx, HEAD_Y + 0.8 + up, z - 0.04)], [0.13, 0.1, 0.03], 4)
    # o quepe três números maior, apoiado nas orelhas
    hat = Quepe((0.03, 0.51, 0.04), (0.98, 0.92), (1.44, 1.34), 0.2, 0.54, 0.2, (10, -7))
    hat.draw(m, visor=(0.34, 58, 0.1), badge=0.25, segments=17)
    # a cara: os olhões, as sardas, o protetor solar e a janelinha no sorriso
    eyes(m, skin, 0.24, 0.03, 0.205, 0.26, 0.2, (0.03, 0.0, 0.1, 0.135))
    brows(m, hair, 0.27, 0.42, 0.14, 0.06, (0.05, -0.05, 0.05), (-0.13, 0.07, 0.0), 0.13)
    nose = face(0, -0.17)
    m.sphere("HeadProtetor", cream, 0.165, (0, nose.y, nose.z - 0.05), scale=(1.1, 0.82, 0.95), segments=8, rings=4)
    for s in (-1, 1):
        patch(m, "HeadProtetor", cream, oval(s * 0.35, -0.23, 0.13, 0.04, 6, s * 12), 0.03, rings=1, edge=0.0)
        for x, y in ((0.36, -0.33), (0.48, -0.28), (0.55, -0.17)):
            patch(m, "HeadOrelha", burnt, oval(s * x, y, 0.038, 0.036, 5), 0.022, rings=1, edge=0.0)
    patch(m, "HeadBoca", MOUTH, smile(0.02, -0.43, 0.25, 0.05, 0.17, 6), 0.03, rings=1, edge=-0.01)
    for x in (-0.055, 0.095):
        patch(m, "HeadProtetor", cream, [(x - 0.055, -0.395), (x - 0.05, -0.5), (x + 0.05, -0.5), (x + 0.055, -0.395)], 0.06, rings=1, edge=0.045)
    # a camisa do irmão mais velho: a boca larga da manga e a fralda para fora
    body = who.loft(TORSO)
    collar(m, who, body)
    for s in (-1, 1):
        arm = who.loft(SLEEVE, s)
        top, low = arm.at(2.86 * who.tall)[3], arm.at(2.6 * who.tall)[3] + s * 0.05
        bell = Loft([(2.2 * who.tall, 0.39, 0.41, low), (2.42 * who.tall, 0.36, 0.38, low), (2.9 * who.tall, 0.25, 0.27, top)], 2.2)
        rows = [(2.26 * who.tall, -0.2), (2.2 * who.tall, 0.0), (2.42 * who.tall, 0.0), (2.9 * who.tall, 0.0)]
        add_open(m, ("ArmR" if s > 0 else "ArmL") + "Manga", BLUE, lambda bm, bell=bell, rows=rows: sheet(bm, [[bell.point(360 * (i + 0.5) / 9, y, g) for i in range(10)] for y, g in rows]), middle=(low, 2.5 * who.tall, 0))
    tail = Loft([(1.6 * who.tall, 0.74, 0.58), (1.84 * who.tall, 0.7, 0.54), (2.3 * who.tall, 0.5, 0.37)], 2.4)
    rows = [(1.68 * who.tall, -0.25), (1.62 * who.tall, 0.0), (1.84 * who.tall, 0.0), (2.3 * who.tall, 0.0)]
    add_open(m, "HipFralda", BLUE, lambda bm: sheet(bm, [[tail.point(36 * i, y + (0.06 * math.cos(math.radians(72 * i)) if y < 1.7 * who.tall else 0.0), g) for i in range(11)] for y, g in rows]), middle=(0, 1.95 * who.tall, 0))
    # a placa de aprendiz, com o pintinho, pendurada no pescoço; e o apito enorme
    low, z = 2.5 * who.tall, body.face(0, 2.5 * who.tall).z - 0.1
    for s in (-1, 1):
        m.sweep("TorsoCordao", foam, [body.face(s * 0.34, 3.36 * who.tall, 0.03), body.face(s * 0.36, 3.05 * who.tall, 0.05), Vector((s * 0.24, low + 0.26, z + 0.02))], 0.035, segments=3)
    m.box("TorsoPlaca", cream, (0.74, 0.6, 0.09), (0, low, z), (4, 0, 3), bevel=0.05)

    def board(x, y, g=0.0):
        return lp.place((0, low, z), (4, 0, 3)) @ Vector((x, y, -0.045 - g))
    at = (0, low, 0)
    patch(m, "TorsoApito", GOLD, oval(0, -0.02, 0.2, 0.19, 10), 0.08, where=board, rings=1, edge=0.0, middle=at)
    patch(m, "TorsoApito", GOLD, [(-0.05, 0.14), (0.0, 0.27), (0.05, 0.14)], 0.05, where=board, rings=1, edge=0.0, middle=at)
    for s in (-1, 1):
        patch(m, "TorsoGola", NIGHT, oval(s * 0.08, 0.035, 0.028, 0.036, 5), 0.085, where=board, rings=1, edge=0.055, middle=at)
    patch(m, "TorsoCordao", foam, [(-0.06, -0.03), (0, -0.1), (0.06, -0.03), (0, 0.01)], 0.13, where=board, rings=1, edge=0.065, middle=at)
    top = body.face(0, 3.02 * who.tall, 0.16)
    m.cylinder("TorsoApito", GOLD, 0.2, 0.15, tuple(top + Vector((0.03, -0.02, 0))), axis="X", segments=9)
    m.box("TorsoApito", GOLD, (0.17, 0.11, 0.24), tuple(top + Vector((0.03, 0.08, -0.14))))
    # o macarrão de piscina, que não para em pé
    grip = who.at(0.99, 1.66, 0)
    noodle = [grip + Vector(p) for p in ((0, -0.02, 0.5), (0, 0, 0), (0, 0.08, -0.6), (0.01, 0.06, -1.12), (0.02, -0.14, -1.6), (0.03, -0.52, -1.94), (0.05, -1.0, -2.04))]
    pool_noodle(m, "HandRMacarrao", foam, noodle, 0.15)
    m.rounded = ("HandRMacarrao",)
    fist(m, who, lp.rgb(*skin))
    return who.settle(m)


# ---------------------------------------------------------------------------
# Cabo Magrela
# ---------------------------------------------------------------------------

# O pescoço de girafa: a junta do pescoço fica no ombro e o corpo do povo da rua não sabe esticar. Então a cabeça dele encolhe (SIZES) e some dentro do pescoço
# comprido, que vem no modelo dela com a cabeça de verdade em cima: desenhada no tamanho de sempre, vai para o lugar no fim (raise_head)
GIRAFFE = (0.92, Vector((0, 0.52, -0.14)))  # o tamanho da cabeça e quanto ela sobe e vai para a frente (studs)
NECK_Y = 3.4


def giraffe(p, who):
    """O ponto p (no tamanho final) antes de a cabeça subir."""
    size, up = GIRAFFE
    return Vector((0, NECK_Y, 0)) + (Vector(p) - Vector((0, NECK_Y * who.tall, 0)) - up) / size


def raise_head(m, who):
    size, up = GIRAFFE
    for g in m.groups.values():
        if g["label"].startswith("Head"):
            for v in g["bm"].verts:
                v.co = Vector((0, NECK_Y, 0)) + ((v.co - Vector((0, NECK_Y, 0))) * size + up) / who.head


def magrela():
    m, who = Policial("PolMagrela"), Farda("Magrela")
    skin, hair = (190, 126, 84), (108, 50, 122)
    dark, tan = lp.rgb(*hair), lp.rgb(*skin)
    # o pescoço comprido, o crânio (só do cabelo para baixo) e as orelhas
    low = NECK_Y * who.tall
    rings = [((0, low - 0.12, 0), 0.36), ((0, low + 0.06, 0), 0.27), ((0, low + 0.3, -0.03), 0.225), ((0, low + 0.6, -0.1), 0.205), ((0, low + 0.8, -0.14), 0.2)]

    def column(bm):
        rows = [[bm.verts.new(giraffe((x + r * math.sin(a), y, z - r * math.cos(a)), who)) for a in (2 * math.pi * k / 8 for k in range(8))] for (x, y, z), r in rings]
        for a, b in zip(rows, rows[1:]):
            for k in range(8):
                bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]))
    add_open(m, "HeadPescoco", tan, column, middle=tuple(giraffe((0, low + 0.3, -0.05), who)))

    def bare(bm):
        rows = [[bm.verts.new(skull(30 * (k + 0.5), down)) for k in range(12)] for down in (30, 58, 86, 112, 136, 158)]
        for a, b in zip(rows, rows[1:]):
            for k in range(12):
                bm.faces.new((a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]))
        chin = bm.verts.new(skull(0, 180))
        for k in range(12):
            bm.faces.new((rows[-1][k], rows[-1][(k + 1) % 12], chin))
    add_open(m, "HeadPescoco", tan, bare, middle=(0, HEAD_Y, 0))
    for s in (-1, 1):
        m.sphere("HeadPescoco", tan, 0.2, (s * 0.71, HEAD_Y - 0.08, 0.06), scale=(0.55, 1, 0.8), segments=6, rings=3)
    # o cabelo puxado para trás e o rabo de cavalo, que sai alto e voa
    shell(m, "HeadCabelo", dark, (36, 52, 78, 104, 116), 0.07, segments=12, rows=2, tuck=-0.03)
    tail = [((-0.06, 0.6, 0.36), 0.15, 0.15), ((-0.3, 1.0, 0.58), 0.24, 0.24), ((-0.74, 1.16, 0.82), 0.32, 0.3), ((-1.12, 0.84, 1.02), 0.35, 0.33), ((-1.28, 0.3, 1.14), 0.32, 0.29), ((-1.2, -0.2, 1.24), 0.25, 0.22)]
    tuft(m, "HeadCabelo", dark, [((x, HEAD_Y + y, z), a, b) for (x, y, z), a, b in tail], (0, 0, 1), long=0.34, flare=0.9, flick=(-0.2, 0.06, 0.08))
    # o quepinho minúsculo, no cocuruto
    Quepe((0.05, 0.76, -0.12), (0.36, 0.35), (0.53, 0.5), 0.12, 0.3, 0.12, (2, -11)).draw(m, visor=(0.24, 64, 0.05), badge=0.15, segments=12)
    # os olhos de girafa, com os cílios compridos, e o narigão pontudo
    at = eyes(m, skin, 0.25, 0.12, 0.2, 0.27, 0.19, (0.04, 0.03, 0.085, 0.12))

    def lashes(bm):
        for s in (-1, 1):
            for u, v, dx, dy in ((0.62, 0.8, 0.13, 0.16), (0.9, 0.48, 0.19, 0.08), (1.0, 0.1, 0.19, 0.0)):
                root = at[s](s * (0.25 + 0.19 * u), 0.12 + 0.257 * v, 0.0)
                tip = bm.verts.new(root + Vector((s * dx, dy, -0.08)))
                foot = [bm.verts.new(root + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), 0.02))) for a in (0.5, 2.6, 4.7)]
                for i in range(3):
                    bm.faces.new((foot[i], foot[(i + 1) % 3], tip))
                bm.faces.new(foot)
    m.add("HeadCabelo", dark, lashes)
    brows(m, hair, 0.27, 0.5, 0.13, 0.042, (0.0, -0.02, 0.06), (-0.14, 0.06, 0.0), 0.1)
    nose = face(0, -0.1)
    lock(m, "HeadNariz", lp.rgb(206, 128, 92), [Vector((0, nose.y + 0.05, nose.z + 0.06)), Vector((0, nose.y, nose.z - 0.18)), Vector((0, nose.y - 0.03, nose.z - 0.46)), Vector((0, nose.y, nose.z - 0.62))], [0.15, 0.13, 0.085, 0.04], 6)
    patch(m, "HeadBoca", lp.rgb(150, 36, 58), smile(0.03, -0.43, 0.17, 0.03, 0.1, 6), 0.05, rings=1, edge=0.0)
    raise_head(m, who)
    body = who.loft(TORSO)
    collar(m, who, body)
    belt(m, who, body)
    patch(m, "TorsoDistintivo", GOLD, star(-0.3, 3.0 * who.tall, 0.17), 0.1, where=body.face, rings=1, edge=0.03)
    for s in (-1, 1):  # as joelheiras
        knee = who.at(0.38 * s, 1.09, -0.12)
        m.sphere(("ShinR" if s > 0 else "ShinL") + "Joelheira", GOLD, 1, tuple(knee), scale=(0.23, 0.25, 0.2), segments=8, rings=3)
    # o cassetete comprido na direita; na esquerda, o binóculo de cabo (sem o cabo, a mão não chegava no olho)
    grip = who.at(0.99, 1.66, 0)
    m.lathe("HandRCassetete", NIGHT, [(0, -0.42), (0.12, -0.38), (0.075, -0.26), (0.075, 0.3), (0.125, 0.36), (0.085, 0.47), (0.105, 1.55), (0, 1.66)], tuple(grip), (-90, 0, 0), segments=6)
    fist(m, who, tan)
    grip = who.at(-0.99, 1.66, 0)
    m.cylinder("HandLBinoculo", NIGHT, 0.95, 0.06, tuple(grip + Vector((0, 0, -0.28))), (-90, 0, 0), segments=5)
    for x in (-0.19, 0.19):
        far = grip + Vector((x, 0, -0.84))
        m.lathe("HandLBinoculo", NIGHT, [(0, 0.3), (0.13, 0.3), (0.13, -0.08), (0.2, -0.18), (0.2, -0.38), (0, -0.36)], tuple(far), segments=7)
        patch(m, "HandLLente", lp.rgb(140, 226, 255), oval(0, 0, 0.155, 0.155, 7), 0.05, where=lambda a, b, g=0.0, far=far: far + Vector((a, -0.37 - g, b)), rings=1, edge=0.0, middle=tuple(far))
    fist(m, who, tan, -1)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Tenente Vassoura
# ---------------------------------------------------------------------------

def bigode():
    m, who = Policial("PolBigode"), Farda("Bigode")
    skin, ginger = (124, 78, 54), (255, 142, 52)
    fire = lp.rgb(*ginger)
    # o quepe de gala, de frente alta; por baixo, a careca com três fios
    Quepe((0, 0.44, -0.02), (0.7, 0.66), (1.0, 0.94), 0.2, 0.5, 0.34, (5, 0)).draw(m, visor=(0.3, 62, 0.08), badge=0.22, segments=16, low=0.5)
    for x in (-0.16, 0.0, 0.16):
        lock(m, "HeadBigode", fire, [(x, HEAD_Y + 0.72, 0.02), (x * 2.2, HEAD_Y + 1.08, -0.02)], [0.05, 0.02], 3)
    # os olhos de quem olha de cima, o narigão e o bigode de vassoura
    eyes(m, skin, 0.24, 0.12, 0.195, 0.24, 0.19, (0.04, 0.03, 0.085, 0.11))
    brows(m, ginger, 0.27, 0.42, 0.16, 0.08, (0.03, -0.03, 0.05), (-0.12, 0.08, 0.0), 0.12)
    nose = face(0, -0.14)
    m.sphere("HeadNariz", lp.rgb(168, 100, 72), 0.25, (0, nose.y, nose.z - 0.13), scale=(1.0, 0.95, 1.1), segments=9, rings=5)
    root = nose.z + 0.1
    for s in (-1, 1):
        sweep = [((0.0, -0.33), root - 0.13, 0.14, 0.13), ((0.32, -0.33), root - 0.18, 0.23, 0.17), ((0.7, -0.3), root - 0.06, 0.28, 0.18), ((1.04, -0.2), root + 0.12, 0.29, 0.17), ((1.3, -0.08), root + 0.22, 0.25, 0.13)]
        tuft(m, "HeadBigode", fire, [((s * x, HEAD_Y + y, z), a, b) for (x, y), z, a, b in sweep], (0, 0, 1), flick=(0, 0.02, 0.02))
    patch(m, "HeadBoca", MOUTH, oval(0, -0.6, 0.17, 0.09, 8), 0.05, rings=1, edge=-0.01)
    # o peito de pombo
    t = who.tall
    chest = Loft([(2.14 * t, 0.5, 0.38), (2.34 * t, 0.58, 0.48, 0, -0.03), (2.64 * t, 0.76, 0.72, 0, -0.17), (2.95 * t, 0.86, 0.86, 0, -0.28), (3.2 * t, 0.8, 0.76, 0, -0.22), (3.42 * t, 0.5, 0.42, 0, -0.06)], 2.2)
    m.add("TorsoPeito", BLUE, chest.shape, segments=12)
    collar(m, who, chest, y=3.42)
    belt(m, who, chest, 2.22)
    # medalhas demais, os botões e as dragonas de franja
    red, white = lp.rgb(240, 62, 74), lp.rgb(255, 250, 238)
    for k, (x, y) in enumerate(((-0.63, 3.12), (-0.39, 3.13), (-0.15, 3.1), (-0.65, 2.8), (-0.41, 2.79), (-0.17, 2.76), (0.42, 3.12))):
        y *= t
        patch(m, "TorsoFita" if k % 2 else "TorsoFitaVermelha", white if k % 2 else red, [(x - 0.09, y + 0.07), (x + 0.09, y + 0.07), (x + 0.09, y - 0.07), (x, y - 0.11), (x - 0.09, y - 0.07)], 0.05, where=chest.face, rings=1, edge=0.035)
        patch(m, "TorsoDistintivo", GOLD, oval(x, y - 0.17, 0.105, 0.105, 8), 0.1, where=chest.face, rings=1, edge=0.03)
    for y in (3.06, 2.84, 2.62, 2.42):
        patch(m, "TorsoDistintivo", GOLD, oval(0.08, y * t, 0.045, 0.045, 6), 0.05, where=chest.face, rings=1, edge=0.01)
    for s in (-1, 1):
        cx, cy = s * 0.8 * who.wide, 3.36 * t

        def pad(bm, cx=cx, cy=cy, s=s):
            n = 11
            rows = [[bm.verts.new((cx + s * 0.04 + r * 1.05 * math.sin(a), cy + y - 0.02 * math.sin(a) * s, r * 0.95 * math.cos(a))) for a in (2 * math.pi * k / n for k in range(n))] for r, y in ((0.24, 0.1), (0.41, 0.0))]
            rows.append([bm.verts.new((v.co.x + (v.co.x - cx) * 0.06, v.co.y - (0.28 if k % 2 else 0.14), v.co.z * 1.06)) for k, v in enumerate(rows[-1])])
            top = bm.verts.new((cx, cy + 0.13, 0))
            for a, b in zip(rows, rows[1:]):
                for k in range(n):
                    bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
            for k in range(n):
                bm.faces.new((rows[0][k], rows[0][(k + 1) % n], top))
        add_open(m, "TorsoDistintivo", GOLD, pad, middle=(cx, cy - 0.2, 0))
    # o cassetete de baliza, com as duas bolas douradas
    grip = who.at(0.99, 1.66, 0)
    m.cylinder("HandRCassetete", NIGHT, 1.75, 0.085, tuple(grip + Vector((0, 0, -0.42))), (-90, 0, 0), segments=7)
    for z in (0.46, -1.32):
        m.sphere("HandRPonta", GOLD, 0.16, tuple(grip + Vector((0, 0, z))), segments=7, rings=4)
    fist(m, who, white)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Sargento Coxinha
# ---------------------------------------------------------------------------

def coxinha():
    m, who = Policial("PolCoxinha"), Farda("Coxinha")
    skin, hair, cream = (248, 196, 156), (92, 54, 40), lp.rgb(255, 248, 232)
    crust, pink = lp.rgb(226, 138, 52), lp.rgb(255, 112, 168)
    # o quepe pequeno, tombado, e o cabelo amassado
    shell(m, "HeadCabelo", lp.rgb(*hair), (34, 46, 70, 96, 108), 0.06, segments=12, rows=2, tuck=-0.03)
    Quepe((0.1, 0.66, -0.02), (0.5, 0.48), (0.7, 0.65), 0.14, 0.32, 0.14, (3, -12)).draw(m, visor=(0.24, 62, 0.07), badge=0.17, segments=14)
    # as bochechas que descem até a papada, o nariz de batata e a boca de quem não parou de comer
    eyes(m, skin, 0.24, 0.15, 0.19, 0.23, 0.17, (0.03, 0.02, 0.085, 0.11))
    brows(m, hair, 0.26, 0.45, 0.13, 0.055, (0.03, -0.03, 0.05), (-0.12, 0.06, 0.0), 0.1)
    rosy = lp.rgb(252, 184, 146)
    jowl, size = Vector((0, HEAD_Y - 0.44, -0.12)), (0.94, 0.42, 0.74)
    m.sphere("HeadBochecha", rosy, 1, tuple(jowl), scale=size, segments=12, rings=6)

    def cheek(x, y, g=0.0):
        """O ponto da bochecha em (x, y do rosto)."""
        up = y + 0.44
        return Vector((x, HEAD_Y + y, jowl.z - size[2] * math.sqrt(max(0.02, 1 - (x / size[0]) ** 2 - (up / size[1]) ** 2)) - g))
    nose = face(0, -0.1)
    m.sphere("HeadBochecha", rosy, 0.19, (0, nose.y, nose.z - 0.14), scale=(1.2, 0.9, 1.0), segments=7, rings=4)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.42, 0.24, 0.06, 0.15, 6), 0.03, where=cheek, rings=1, edge=-0.01)
    # a barriga que não coube: o botão que foi embora e o umbigo de fora
    belly = Loft([(1.78, 0.5, 0.46, 0, -0.2), (1.92, 0.92, 0.92, 0, -0.32), (2.26, 1.1, 1.18, 0, -0.44), (2.6, 1.07, 1.08, 0, -0.36), (2.92, 0.95, 0.78, 0, -0.18), (3.16, 0.8, 0.5, 0, -0.04), (3.3, 0.5, 0.36)], 2.15)
    m.add("TorsoBarriga", BLUE, belly.shape, segments=14)
    m.soft = dict.fromkeys(("TorsoBarriga", "TorsoPele"), lambda p: Vector((p.x, (p.y - 2.4 * who.tall) * 1.15, p.z + 0.25)).normalized())  # uma bola só, sem quina
    gap = [(0.0, 2.62), (0.17, 2.47), (0.27, 2.29), (0.19, 2.11), (0.0, 1.98), (-0.19, 2.11), (-0.27, 2.29), (-0.17, 2.47)]
    patch(m, "TorsoPele", lp.rgb(*skin), gap, 0.05, where=belly.face, rings=1, edge=0.02)
    m.loop("TorsoBarriga", BLUE, [belly.face(x * 1.1, 2.3 + (y - 2.3) * 1.1, 0.03) for x, y in gap], 0.055, normal=(0, 0, 1), segments=3)
    patch(m, "TorsoGola", NIGHT, oval(0, 2.27, 0.075, 0.055, 6), 0.075, where=belly.face, rings=1, edge=0.045)
    stripe(m, "TorsoGola", NIGHT, Loft([(1.6, 0.76, 0.56), (1.8, 0.8, 0.62, 0, -0.06), (2.0, 0.9, 0.7, 0, -0.1)], 2.4), 1.8, 0.1, 12, 0.06)
    for y in (2.74, 1.9):
        patch(m, "TorsoDistintivo", GOLD, oval(0, y, 0.06, 0.06, 7), 0.06, where=belly.face, rings=1, edge=0.01)
    # o guardanapo no colarinho, as migalhas e o donut de distintivo
    bib = [(-0.5, 3.18), (-0.2, 3.24), (0.2, 3.24), (0.5, 3.18), (0.46, 2.98), (0.24, 2.94), (0.03, 2.68), (-0.2, 2.92), (-0.44, 2.98)]
    patch(m, "TorsoGuardanapo", cream, bib, 0.13, where=belly.face, rings=2, edge=0.07)
    for x, y in ((-0.16, 3.04), (0.1, 2.92), (0.22, 3.08)):
        patch(m, "TorsoDistintivo", GOLD, oval(x, y, 0.045, 0.035, 5, 20), 0.18, where=belly.face, rings=1, edge=0.02)
    mid, out = belly.face(-0.56, 2.8, 0.05), (belly.face(-0.56, 2.8, 0.3) - belly.face(-0.56, 2.8)).normalized()
    side = Vector((-out.z, 0, out.x)).normalized()
    high = out.cross(side).normalized()
    for label, color, tube, grow in (("TorsoDistintivo", GOLD, 0.1, 0.0), ("TorsoCobertura", pink, 0.085, 0.055)):
        ring = [mid + out * grow + (side * math.cos(a) + high * math.sin(a)) * 0.17 for a in (2 * math.pi * k / 8 for k in range(8))]
        m.loop(label, color, ring, tube, normal=tuple(out), segments=4)
    # o cassetete curto e grosso; na esquerda, a coxinha mordida
    grip = who.at(0.99, 1.66, 0)
    m.lathe("HandRCassetete", NIGHT, [(0, -0.4), (0.14, -0.36), (0.1, -0.24), (0.09, 0.26), (0.17, 0.34), (0.18, 1.0), (0.12, 1.13), (0, 1.16)], tuple(grip), (-90, 0, 0), segments=7)
    fist(m, who, lp.rgb(*skin))
    grip = who.at(-0.99, 1.36, -0.08)
    drop = [(0, 0.3), (0.27, 0.24), (0.4, 0.04), (0.39, -0.16), (0.28, -0.42), (0.14, -0.68), (0.075, -0.86), (0, -0.96)]

    def fried(bm):
        """A gota da coxinha, de bico para baixo no braço caído (para cima quando ele a ergue), com a dentada do lado da frente."""
        rows = [[bm.verts.new(grip + Vector((0, y, 0)))] if r == 0 else [bm.verts.new(grip + Vector((r * k * math.sin(a), y, -r * k * math.cos(a)))) for a in (2 * math.pi * j / 9 for j in range(9))
                                                                         for k in (0.36 if -0.5 < y < -0.1 and math.cos(a - 0.7) > 0.74 else 1.0,)] for r, y in drop]
        for a, b in zip(rows, rows[1:]):
            for j in range(9):
                i = (j + 1) % 9
                bm.faces.new((a[0], b[j], b[i]) if len(a) == 1 else (a[j], a[i], b[0]) if len(b) == 1 else (a[j], a[i], b[i], b[j]))
    m.add("HandLCoxinha", crust, fried)
    m.blob("HandLRecheio", cream, 0.19, tuple(grip + Vector((0.15, -0.28, -0.17))), scale=(0.9, 0.95, 0.9), subdivisions=1, lumps=0.14, seed=3)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Dona Lurdinha
# ---------------------------------------------------------------------------

def slipper(m, label, strap, color, tint, where, k=1.0, up=1):
    """O chinelo de dedo, deitado, com a ponta para -Z, a partir da matriz `where`. up = o lado da tira (-1 = embaixo, que é a frente quando ela o ergue)."""
    shape = [(0.21, 0.62), (0.24, 0.24), (0.2, -0.06), (0.27, -0.46), (0.17, -0.74), (-0.17, -0.74), (-0.27, -0.46), (-0.2, -0.06), (-0.24, 0.24), (-0.21, 0.62)]

    def sole(bm):
        rows = [[bm.verts.new(where @ Vector((x * g * k, y * k, z * g * k))) for x, z in shape] for g, y in ((0.9, -0.08), (1.0, -0.02), (1.0, 0.04), (0.92, 0.08))]
        for a, b in zip(rows, rows[1:]):
            for i in range(len(shape)):
                j = (i + 1) % len(shape)
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
    m.add(label, color, sole)
    m.tube(strap, tint, [where @ (Vector((x, y * up, z)) * k) for x, y, z in ((0.22, 0.05, -0.02), (0.13, 0.2, -0.2), (0.0, 0.13, -0.5), (-0.13, 0.2, -0.2), (-0.22, 0.05, -0.02))], [0.055 * k, 0.07 * k, 0.06 * k, 0.07 * k, 0.055 * k], segments=4 if up < 0 else 3, cap_rings=1)


def lurdinha():
    m, who = Policial("PolLurdinha"), Farda("Lurdinha")
    skin, silver = (240, 188, 152), (208, 200, 228)
    red, cream, plum, steel = lp.rgb(255, 78, 96), lp.rgb(255, 246, 230), lp.rgb(140, 58, 128), lp.rgb(206, 218, 236)
    t = who.tall
    # o coque que furou o quepe, com a caneta espetada; por baixo, o cabelo ralo
    shell(m, "HeadCabelo", lp.rgb(*silver), (34, 50, 80, 108, 118), 0.08, segments=12, rows=2, tuck=-0.03)
    hat = Quepe((0, 0.5, 0.02), (0.68, 0.65), (0.7, 0.67), 0.17, 0.2, 0, (6, 0))
    hat.draw(m, visor=(0.26, 60, 0.05), badge=0.17, segments=14, cloth=None, low=-0.1)
    m.sphere("HeadCoque", near(silver, 5), 1, (0, HEAD_Y + 1.1, 0.12), scale=(0.56, 0.5, 0.54), segments=10, rings=6)
    a, b = Vector((0.92, HEAD_Y + 1.5, -0.14)), Vector((-0.94, HEAD_Y + 0.9, -0.02))
    m.tube("HeadCaneta", red, [a, a.lerp(b, 0.16), a.lerp(b, 0.17), a.lerp(b, 0.9), b], [0.09, 0.09, 0.065, 0.065, 0.012], segments=4, cap_rings=1)
    # os óculos fundo de garrafa: o aro, os vidros e o olho enorme atrás deles
    def lens(x, y, g=0.0):  # no meio, o vidro fica na frente do rosto; a beirada dele encosta na pele, sem vão atrás
        return Vector((x, HEAD_Y + y, face(0, 0.02).z - g)) if g > 0 else face(x, y, g)
    for s in (-1, 1):
        ring = [face(0, 0.02, 0.17) + Vector((s * 0.335 + 0.31 * math.cos(q), 0.31 * math.sin(q), 0.07 * abs(math.cos(q)))) for q in (2 * math.pi * k / 10 for k in range(10))]
        m.loop("HeadAba", NIGHT, ring, 0.055, normal=(0, 0, 1), segments=3)
        patch(m, "HeadLente", lp.rgb(150, 226, 255), oval(s * 0.335, 0.02, 0.3, 0.3, 10), 0.16, where=lens, rings=1, edge=-0.02, middle=(0, HEAD_Y, 0))

    def glass(x, y, g=0.0):  # a beirada do olho (g = 0,02) entra no vidro, que é um cone do meio até a pele
        if g > 0.021:
            return Vector((x, HEAD_Y + y, face(0, 0.02).z - 0.1 - g))
        mx, my = math.copysign(0.335, x), 0.02
        far = max(1e-6, math.hypot(x - mx, y - my) / 0.3)
        return lens(mx, my, 0.15).lerp(lens(mx + (x - mx) / far, my + (y - my) / far, -0.02), far)
    for s in (-1, 1):
        ball = (s * 0.335, 0.02, 0.24, 0.24)

        def on(x, y, g=0.0, ball=ball):
            u, v = (x - ball[0]) / ball[2], (y - ball[1]) / ball[3]
            return glass(x, y, 0.03 + 0.11 * math.sqrt(max(0.0, 1 - u * u - v * v)) + g)
        look(m, on, ball, (s * 0.29, 0.0, 0.12, 0.13), 0.14, where=glass)
    patch(m, "HeadPisca", near(skin), oval(0.33, 0.02, 0.262, 0.262, 9), 0.21, where=glass, rings=2, edge=0.04, middle=(0, HEAD_Y, 0))
    m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [glass(0.33 + 0.26 * u, 0.02 + 0.26 * v, 0.2) for u, v in ((-0.8, 0.14), (0.0, -0.3), (0.8, 0.14))], 0.036, segments=3)
    m.sweep("HeadAba", NIGHT, [face(-0.06, 0.06, 0.18), face(0.06, 0.06, 0.18)], 0.05, segments=4)
    brows(m, (150, 140, 176), 0.32, 0.36, 0.17, 0.06, (-0.06, 0.03, 0.03), (-0.15, 0.12, 0.0), 0.26)
    # a boca de poucos amigos
    frown = [(-0.2, -0.56), (-0.12, -0.46), (0.0, -0.42), (0.12, -0.46), (0.2, -0.56), (0.1, -0.52), (0.0, -0.5), (-0.1, -0.52)]
    patch(m, "HeadBoca", MOUTH, frown, 0.03, rings=1, edge=-0.01)
    # o xale da farda, com a franja e a estrela, e a saia de sino
    shawl = Loft([(2.26 * t, 1.0, 0.86, 0, -0.08), (2.66 * t, 1.02, 0.84, 0, -0.06), (3.06 * t, 0.96, 0.68, 0, -0.03), (3.32 * t, 0.7, 0.48), (3.5 * t, 0.36, 0.34)], 2.2)

    def open_to(y):
        """Até onde o xale abre na altura y (graus a partir da frente)."""
        return 3 + 26 * max(0.0, (3.12 * t - y) / (0.86 * t))
    levels = [2.26 * t, 2.66 * t, 3.06 * t, 3.32 * t, 3.48 * t]
    add_open(m, "TorsoXale", BLUE, lambda bm: sheet(bm, [[shawl.point(open_to(y) + (360 - 2 * open_to(y)) * i / 13, y) for i in range(14)] for y in levels]), middle=(0, 2.8 * t, 0))
    trim = []
    for k in range(21):  # a franja, com o avesso escondido: dobra por baixo do pano
        turn = open_to(levels[0]) + (360 - 2 * open_to(levels[0])) * k / 20
        trim.append((shawl.point(turn, levels[0], -0.2), shawl.point(turn, levels[0], 0.02) - UP * (0.2 if k % 2 else 0.05), shawl.point(turn, levels[0] + 0.05, 0.015)))
    add_open(m, "TorsoFranja", GOLD, lambda bm: sheet(bm, [[p[j] for p in trim] for j in range(3)]), middle=(0, 2.6 * t, 0))
    patch(m, "TorsoFranja", GOLD, star(0, 3.08 * t, 0.21), 0.14, where=shawl.face, rings=1, edge=0.03)
    skirt = Loft([(0.6, 1.0, 1.04), (0.95, 1.0, 1.06), (1.42, 0.9, 0.95), (1.78, 0.6, 0.52)], 2.15)  # o joelho cabe embaixo dela na corrida
    add_open(m, "HipSaia", DEEP, lambda bm: sheet(bm, [[skirt.point(30 * i, y, g) for i in range(13)] for y, g in ((0.68, -0.3), (0.6, 0.0), (0.95, 0.0), (1.42, 0.0), (1.78, 0.0))]), middle=(0, 1.2, 0))
    # a bolsa no braço esquerdo, com a algema pendurada: pende para trás do braço caído, que é para baixo quando ele dobra
    x, y = -0.95 * who.wide, 2.2 * t
    m.box("ForeLBolsa", plum, (0.3, 0.72, 0.56), (x, y - 0.04, 0.74), (4, 0, 0), bevel=0.1, segments=1)
    m.sweep("ForeLBolsa", plum, [(x, y + 0.24, 0.5), (x, y + 0.2, 0.1), (x, y + 0.08, -0.24), (x, y - 0.12, -0.24), (x, y - 0.24, 0.1), (x, y - 0.28, 0.5)], 0.055, segments=3)
    for z, tilt in ((0.98, 20), (1.24, -30)):
        m.torus("ForeLAlgema", steel, 0.15, 0.04, (x - 0.2, y + 0.06 * (1 if tilt > 0 else -1), z), (tilt, 0, 90), segments=7, tube_segments=3)
    # um chinelo no pé esquerdo; o outro, na mão
    slipper(m, "FootLChinelo", "FootLChinelo", red, red, lp.place(tuple(who.at(-0.39, 0.09, -0.1))), 0.86)
    grip = who.at(0.99, 1.66, 0)
    slipper(m, "HandRChinelo", "HandRTira", red, cream, lp.place(tuple(grip + Vector((0, 0, -0.66)))), 1.3, -1)
    fist(m, who, lp.rgb(*skin))
    return who.settle(m)


PEOPLE = {"PolNovato": novato, "PolMagrela": magrela, "PolBigode": bigode, "PolCoxinha": coxinha, "PolLurdinha": lurdinha}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
