"""Os cinco atendentes das lojas pequenas (Config.ClerkLook.People): um em cada balcão, com a cara da loja dele.

  AtdPadaria      Seu Manuel: o barrigão no avental com a marca das duas mãos de farinha, a boina, o lápis na orelha e o bigodão de ponta branca
  AtdSorveteria   Sandrinha: três bolas na cabeça (dois coques e o chapéu de sorvete derretendo), o uniforme listrado, a casquinha e a colherona
  AtdBrinquedos   Tio Pipo: boné de hélice, gravata-borboleta enorme, suspensório e, na mão esquerda, o fantoche de meia que discute com ele
  AtdArcade       Cabelo: o cabelo descolorido na cara com um olho só de fora, o moletom, o fone no pescoço, o videogame e a bola de chiclete
  AtdRelojoaria   Seu Tique: a careca com dois tufos, a lupa que deixa um olho enorme, o colete com a corrente e o cuco que mora no bolso

O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada um; o rótulo diz o membro.
Como nos ladrões, se desenha no tamanho FINAL de cada um (Balcao) e no fim a conta volta para o boneco padrão. Eles são grandes (o balcão tem 3,1 de altura) e
quem compra só os vê do peito para cima: a cabeça, as mãos e o peito levam quase tudo.
Rótulos que o jogo procura: HeadOlho, HeadPupila e HeadBoca (o susto abre). Os que só aparecem num momento da mania (Props da ficha) nascem invisíveis: o olho
fechado (HeadPisca e HeadPiscaRisco), o pão voando, a bola de chiclete, o cuco... O que começa por Root fica parado no ar enquanto o corpo se mexe. A peça que
cresce (Grow) cresce em volta do meio da caixa dela: quem tem de nascer da boca ou do bolso leva um contrapeso escondido do outro lado (anchor).

Rodar: python3 avenida/art/blender/build_all.py AtendentesBalcao      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=balcao)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Ladroes import EYE, MOUTH, Medida, Softer, dome, hem, sheet  # noqa: E402
from Pedestres import HEAD_Y, TORSO, Loft, add_open, band, bun, face, fringe, lock, oval, patch, shell, skull, smile, wrap  # noqa: E402
from Policiais import fist, look, near  # noqa: E402

CLERK_TRIS = 1500

# altura, largura e cabeça de cada um: as do Config.ClerkLook (o test_atendentes_balcao.py confere)
SIZES = {"Padaria": (1.28, 1.34, 1.5), "Sorveteria": (1.24, 1.14, 1.5), "Brinquedos": (1.34, 1.2, 1.46), "Arcade": (1.26, 1.1, 1.5), "Relojoaria": (1.18, 1.16, 1.56)}

INK = lp.rgb(44, 36, 48)
FLOUR = lp.rgb(255, 250, 240)
CRUMB = lp.rgb(255, 222, 150)
UP = Vector((0, 1, 0))


class Balcao(Medida):
    """O tamanho de cada um (a Medida dos ladrões, com a tabela daqui)."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Atendente(Softer):
    """A pessoa com a sombra macia dos ladrões, no peso dos atendentes."""

    def __init__(self, name):
        super().__init__(name)
        self.limit = CLERK_TRIS


# ---------------------------------------------------------------------------
# o rosto
# ---------------------------------------------------------------------------

def eyes(m, x, y, w, h, lift, pupil, n=12, sides=(-1, 1)):
    """Os dois olhos saltados. pupil = (quanto olha para dentro, para baixo, meia largura, meia altura). Devolve a superfície de cada um. sides = só um deles."""
    out = {}
    for s in sides:
        out[s] = dome(s * x, y, w, h, lift)
        look(m, out[s], (s * x, y, w, h), (s * (x - pupil[0]), y - pupil[1], pupil[2], pupil[3]), lift, n)
    return out


def shut(m, skin, on, x, y, w, h, line, thick=0.036, extra=(), sides=(-1, 1), lift=0.08):
    """Os dois olhos fechados, por cima dos abertos: a pálpebra (HeadPisca) e o risco dela (HeadPiscaRisco). line = [(u, v)] do lado de dentro para o de fora, em
    partes do olho: um arco para cima (contente), para baixo (dormindo) ou um bico (apertado). A cor é um tiquinho diferente da pele: vira uma peça solta.
    extra = outros riscos para a mesma pálpebra: [(rótulo, cor, line)]. lift = quanto ela sobe por cima do olho (um olho grande pede mais)."""
    for s in sides:
        patch(m, "HeadPisca", near(skin), oval(s * x, y, w * 1.13, h * 1.15, 9), lift, where=on[s], rings=2, edge=0.03, middle=tuple(on[s](s * x, y, -0.3)))
        for label, color, path in ((("HeadPiscaRisco", lp.rgb(34, 28, 38), line),) + tuple(extra)):
            m.sweep(label, color, [on[s](s * (x + w * u), y + h * v, lift + 0.02) for u, v in path], thick, segments=3)


HAPPY = ((-0.82, -0.22), (-0.45, 0.24), (0.0, 0.42), (0.45, 0.24), (0.82, -0.22))
TIGHT = ((0.86, 0.56), (0.16, 0.3), (-0.56, 0.0), (0.16, -0.3), (0.86, -0.56))


# ---------------------------------------------------------------------------
# Seu Manuel
# ---------------------------------------------------------------------------

def bread(m, label, color, where, size=0.95, fine=True):
    """O pãozinho francês, deitado no eixo X, com a pestana clara por cima."""
    rows = [(0, -0.5), (0.2, -0.4), (0.3, -0.1), (0.29, 0.18), (0.17, 0.42), (0, 0.5)] if fine else [(0, -0.5), (0.24, -0.34), (0.31, 0.02), (0.22, 0.36), (0, 0.5)]
    m.add(label, color, lp.shape_lathe, where @ lp.place((0, 0, 0), (0, 0, 90), (0.88 * size, size, size)), profile=rows, segments=7 if fine else 6)
    if fine:
        m.tube(label, CRUMB, [where @ (Vector(p) * size) for p in ((-0.36, 0.15, 0.05), (0.0, 0.29, 0.0), (0.36, 0.15, -0.05))], [0.03 * size, 0.125 * size, 0.03 * size], segments=5, cap_rings=1)


def palm_print(m, label, color, where, cx, cy, s, k=1.0):
    """A marca de uma mão de farinha: a palma e os cinco dedos. s = 1 na direita dele, com o dedão para dentro."""
    patch(m, label, color, oval(cx, cy, 0.18 * k, 0.17 * k, 8, square=2.6), 0.035, where=where, rings=1, edge=0.012)
    for dx, dy, tilt, long in ((0.17, 0.24, -16, 0.12), (0.06, 0.31, -5, 0.145), (-0.055, 0.32, 5, 0.15), (-0.16, 0.27, 16, 0.13), (-0.25, 0.04, 58, 0.12)):
        patch(m, label, color, oval(cx + s * dx * k, cy + dy * k, 0.052 * k, long * k, 5, s * tilt), 0.035, where=where, rings=1, edge=0.012)


def anchor(m, label, color, middle, other):
    """O contrapeso: um triângulo de nada do outro lado de `middle`, na mesma distância do que está em volta de `other`. A peça que cresce (Grow) cresce em volta do meio
    da caixa dela, e assim o meio fica onde se quer: a mão que joga, a boca, o bolso. Chamar por último, com o ponto mais longe da peça."""
    p = Vector(middle) * 2 - Vector(other)
    mesh = lp.bmesh.new()
    mesh.faces.new([mesh.verts.new(p + Vector(d)) for d in ((0, 0, 0), (0.012, 0, 0), (0, 0.012, 0))])
    data = lp.bpy.data.meshes.new("tmp")
    mesh.to_mesh(data)
    mesh.free()
    m.join(label, color, "", data)


# o voo do pãozinho (studs): de onde sai da mão, o alto e os dois pontos da queda; na ficha, cada um tem a sua hora
THROW, TOP, FALLS = Vector((1.5, 4.3, -1.3)), Vector((0.42, 9.3, -0.75)), ((0.36, 8.75, -0.55), (0.24, 7.7, -0.3))


def padaria():
    m, who = Atendente("AtdPadaria"), Balcao("Padaria")
    skin, black, green, red, crust = (248, 192, 152), lp.rgb(50, 38, 42), lp.rgb(38, 146, 88), lp.rgb(212, 52, 48), (228, 142, 56)
    rosy = lp.rgb(240, 132, 104)
    # o cabelo, a boina tombada com o cabinho e, na orelha do lado que ela sobe, o lápis
    fringe(m, "HeadBigode", black, (60, 66, 82, 100, 108), 34, 9, (58, 302), (0.03, 0.09, -0.02))
    hat = lp.place((0.08, HEAD_Y + 0.55, 0.04), (7, 0, -13))
    m.add("HeadBoina", green, lp.shape_lathe, hat, profile=[(0.62, -0.12), (0.96, -0.06), (1.13, 0.1), (1.07, 0.29), (0.76, 0.46), (0.3, 0.53), (0, 0.54)], segments=14)
    m.tube("HeadBoina", green, [hat @ Vector((0, 0.5, 0)), hat @ Vector((0.03, 0.7, 0))], [0.065, 0.045], segments=4, cap_rings=1)
    a, b = Vector((-0.66, HEAD_Y - 0.14, -0.02)), Vector((-1.2, HEAD_Y + 0.5, -0.4))
    m.tube("HeadLapis", lp.rgb(255, 204, 52), [a, a.lerp(b, 0.78)], [0.085, 0.085], segments=6, cap_rings=1)
    m.tube("HeadFarinha", FLOUR, [a.lerp(b, 0.76), a.lerp(b, 0.92)], [0.085, 0.034], segments=5, cap_rings=1)
    m.tube("HeadBigode", black, [a.lerp(b, 0.9), b], [0.04, 0.012], segments=3, cap_rings=1)
    # os olhos, as sobrancelhas e o narigão corado
    on = eyes(m, 0.25, 0.13, 0.205, 0.26, 0.2, (0.035, 0.0, 0.1, 0.13))
    shut(m, skin, on, 0.25, 0.13, 0.205, 0.26, HAPPY)
    for s in (-1, 1):
        lock(m, "HeadBigode", black, [face(s * 0.09, 0.5, 0.1), face(s * 0.3, 0.48, 0.13), face(s * 0.52, 0.33, 0.07)], [0.06, 0.09, 0.045], 5)
        patch(m, "HeadNariz", rosy, oval(s * 0.5, -0.17, 0.14, 0.1, 7), 0.035, rings=1, edge=-0.005)
    nose = face(0, -0.12)
    m.sphere("HeadNariz", rosy, 0.25, (0, nose.y, nose.z - 0.13), scale=(1.08, 0.92, 1.05), segments=8, rings=4)
    # o bigodão: preto no meio e enfarinhado nas pontas, que enrolam para cima
    root = face(0, -0.3).z
    for s in (-1, 1):
        m.tube("HeadBigode", black, [(s * x, HEAD_Y + y, root + z) for x, y, z in ((0.0, -0.3, -0.12), (0.26, -0.36, -0.15), (0.54, -0.37, -0.06), (0.78, -0.27, 0.12))], [0.13, 0.21, 0.2, 0.15], segments=6, cap_rings=1)
        m.tube("HeadFarinha", FLOUR, [(s * x, HEAD_Y + y, root + z) for x, y, z in ((0.73, -0.3, 0.09), (0.94, -0.2, 0.18), (1.07, -0.03, 0.22), (1.02, 0.12, 0.2))], [0.165, 0.14, 0.095, 0.04], segments=6, cap_rings=1)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.56, 0.2, 0.03, 0.13, 6), 0.04, rings=1, edge=-0.01)
    # a barriga, que é o avental: a alça no pescoço e as duas mãos de farinha
    pot = Loft([(2.46, 0.86, 0.72, 0, -0.16), (2.74, 1.18, 1.12, 0, -0.3), (3.12, 1.3, 1.28, 0, -0.32), (3.5, 1.24, 1.16, 0, -0.26), (3.86, 1.08, 0.84, 0, -0.12), (4.14, 0.92, 0.6), (4.36, 0.62, 0.44)], 2.15)
    levels = (2.5, 2.8, 3.2, 3.6, 3.96, 4.3)

    def side(v):
        y = levels[0] + (levels[-1] - levels[0]) * v
        return (-112, 112) if y < 3.4 else (-112 + 70 * min(1.0, (y - 3.4) / 0.62), 112 - 70 * min(1.0, (y - 3.4) / 0.62))
    wrap(m, "TorsoAvental", red, pot, side, levels, 0.02, cols=10, tuck=-0.42)
    m.soft = {"TorsoAvental": lambda p: Vector((p.x, (p.y - 3.05) * 1.05, p.z + 0.3)).normalized()}
    for s in (-1, 1):
        m.sweep("TorsoAvental", red, [pot.point(s * 34, 4.26, 0.02), Vector((s * 0.62, 4.5, -0.3)), Vector((s * 0.5, 4.64, 0.3))], 0.075, segments=4)
        palm_print(m, "TorsoFarinha", FLOUR, pot.face, s * 0.5, 3.42, s, 1.35)
    skirt = Loft([(1.3, 0.96, 0.98, 0, -0.06), (2.0, 0.96, 0.94, 0, -0.08), (2.62, 0.96, 0.86, 0, -0.14)], 2.2)
    wrap(m, "HipAvental", red, skirt, (-100, 100), (1.3, 2.62), 0.0, cols=5, tuck=-0.1)
    # o pãozinho: na mão, subindo (cresce saindo da mão), nos dois pontos da queda e pousado na boina
    grip = who.at(0.99, 1.6, 0)
    bread(m, "HandRPao", lp.rgb(*crust), lp.place(tuple(grip + Vector((0, 0.0, -0.5))), (90, 0, 6)), 1.25)
    bread(m, "RootPao", near(crust, 1), lp.place(tuple(TOP), (0, 0, 24)), 1.35)
    ends = [v.co for g in m.groups.values() if g["label"] == "RootPao" for v in g["bm"].verts]
    far = Vector([max((c[i] for c in ends), key=lambda c, i=i: abs(c - THROW[i])) for i in range(3)])
    anchor(m, "RootPao", near(crust, 1), THROW, far)
    for name, d, p, turn in (("RootPaoB", 2, FALLS[0], 100), ("RootPaoC", 3, FALLS[1], 168)):
        bread(m, name, near(crust, d), lp.place(p, (0, 0, turn)), 1.3, fine=False)
    bread(m, "HeadPao", lp.rgb(*crust), hat @ lp.place((-0.02, 0.54 + 0.2, -0.12), (-8, 14, 0)), 0.88)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Sandrinha
# ---------------------------------------------------------------------------

def held(who, side, rot=(-90, 0, 0), y=1.66):
    """O quadro do que está na mão: para cima no quadro = para a frente no boneco em pé (o antebraço levantado deixa a coisa em pé). É o grip {-90, 0, 0} do ClipRig.hold."""
    return lp.place(tuple(who.at(side * 0.99, y, 0)), rot)


def curls(m, label, color, pos, r, seed=1, segments=7, rings=4, bump=0.1):
    """Um coque crespo: uma bola de caroços."""
    def shape(bm):
        c, rows = Vector(pos), []
        for j in range(rings + 1):
            down = math.pi * j / rings
            if j in (0, rings):
                rows.append([bm.verts.new(c + Vector((0, r * math.cos(down), 0)))])
                continue
            rows.append([bm.verts.new(c + Vector((math.sin(down) * math.sin(a), math.cos(down), math.sin(down) * math.cos(a))) * r * (1 + (bump if (k + j + seed) % 2 else -bump * 0.6)))
                         for k, a in ((k, 2 * math.pi * (k + 0.5 * (j % 2)) / segments) for k in range(segments))])
        for a, b in zip(rows, rows[1:]):
            for k in range(segments):
                i = (k + 1) % segments
                bm.faces.new((a[0], b[k], b[i]) if len(a) == 1 else (a[k], a[i], b[0]) if len(b) == 1 else (a[k], a[i], b[i], b[k]))
    m.add(label, color, shape)


def scoop(m, label, color, where, r, edge, thick=0.1):
    """Uma bola de sorvete derretendo na cabeça: a bola (de raio r, no quadro `where`), o pé de quem saiu da colher e a beirada que escorre pelo crânio.
    edge = até onde cada coluna desce (graus a partir do topo da cabeça); duas iguais lado a lado fazem um pingo gordo."""
    cols = len(edge)

    def shape(bm):
        turns = [2 * math.pi * i / cols for i in range(cols)]
        rows = [[bm.verts.new(where @ Vector((0, r * 0.98, 0)))]]
        for w, y, lump in ((0.7, 0.68, 0), (1.0, 0.16, 0), (0.97, -0.22, 0), (1.13, -0.4, 0.07)):
            rows.append([bm.verts.new(where @ Vector((r * k * math.sin(a), r * y, -r * k * math.cos(a)))) for i, a in enumerate(turns) for k in (w + lump * (1, 0.2, -0.8)[i % 3],)])
        rows.append([bm.verts.new(skull(math.degrees(a), e, thick)) for a, e in zip(turns, edge)])
        rows.append([bm.verts.new(skull(math.degrees(a), e + 5, -0.03)) for a, e in zip(turns, edge)])
        for a, b in zip(rows, rows[1:]):
            for i in range(cols):
                j = (i + 1) % cols
                bm.faces.new((a[0], b[i], b[j]) if len(a) == 1 else (a[i], b[i], b[j], a[j]))
    add_open(m, label, color, shape, middle=(0, HEAD_Y + 0.5, 0))


def syrup(m, label, color, where, r, edge, top=0.045):
    """A calda em cima dessa bola: a tampa, com as mesmas colunas dela e a beirada escorrida. edge = a altura da beirada em cada coluna (partes de r)."""
    cols = len(edge)

    def shape(bm):
        turns = [2 * math.pi * i / cols for i in range(cols)]

        def at(a, w, y):
            return bm.verts.new(where @ Vector(((r * w + top) * math.sin(a), r * y + top * max(0.0, y), -(r * w + top) * math.cos(a))))
        pole = at(0, -top / r, 1.02)
        mid = [at(a, 0.7, 0.7) for a in turns]
        low = [at(a, 0.7 + 0.3 * (0.68 - y) / 0.52, y) for a, y in zip(turns, edge)]
        for i in range(cols):
            j = (i + 1) % cols
            bm.faces.new((pole, mid[i], mid[j]))
            bm.faces.new((mid[i], low[i], low[j], mid[j]))
    add_open(m, label, color, shape, middle=tuple(where @ Vector((0, 0, 0))))


def spike(m, label, color, foot, tip, r, sides=4, twist=0.0):
    """Uma ponta de gelo: do pé (centro e raio) até o bico."""
    foot, tip = Vector(foot), Vector(tip)
    go = (tip - foot).normalized()
    a = go.cross(Vector((0.3, 0.1, 1))).normalized()
    b = go.cross(a)

    def shape(bm):
        ring = [bm.verts.new(foot + (a * math.cos(t) + b * math.sin(t)) * r) for t in (2 * math.pi * k / sides + twist for k in range(sides))]
        end = bm.verts.new(tip)
        for k in range(sides):
            bm.faces.new((ring[k], ring[(k + 1) % sides], end))
        bm.faces.new(ring[::-1])
    m.add(label, color, shape)


def sorveteria():
    m, who = Atendente("AtdSorveteria"), Balcao("Sorveteria")
    skin, brown, mint, pink = (206, 138, 96), lp.rgb(76, 42, 38), lp.rgb(128, 226, 188), lp.rgb(255, 132, 172)
    white, ice, blush = lp.rgb(255, 250, 244), lp.rgb(150, 220, 255), lp.rgb(222, 104, 88)
    # o cabelo: a raiz em volta da cabeça e dois coques crespos na altura da orelha
    fringe(m, "HeadCabelo", brown, (58, 64, 84, 104, 112), 36, 9, (52, 308), (0.02, 0.09, -0.02))
    for s in (-1, 1):
        curls(m, "HeadCabelo", brown, (s * 0.97, HEAD_Y + 0.22, 0.14), 0.42, segments=6)
    # o chapéu: uma bola de menta derretendo na cabeça, com calda de chocolate e a cereja
    hat = lp.place((0.03, HEAD_Y + 1.02, 0.05), (6, 0, -7))
    scoop(m, "HeadChapeu", mint, hat, 0.72, (48, 63, 66, 50, 82, 80, 50, 60, 62, 50, 64, 60, 50, 88, 86, 50))
    syrup(m, "HeadCabelo", brown, hat, 0.72, (0.5, 0.2, 0.2, 0.52, 0.5, 0.26, 0.28, 0.54, 0.5, 0.22, 0.24, 0.52, 0.34, 0.32, 0.54, 0.52))
    m.sphere("HeadCereja", lp.rgb(222, 38, 56), 0.21, tuple(hat @ Vector((0, 0.88, 0))), segments=6, rings=4)
    m.sweep("HeadCabelo", brown, [hat @ Vector((0, 1.03, 0)), hat @ Vector((-0.03, 1.2, 0.0)), hat @ Vector((-0.13, 1.34, 0.0))], 0.032, segments=3)
    # a cara: olhos com cílios, as bochechas e o sorrisão; as outras caras (contente, apertada, dente batendo) são dos momentos dela
    on = eyes(m, 0.26, 0.07, 0.205, 0.265, 0.2, (0.03, 0.0, 0.105, 0.14))
    shut(m, skin, on, 0.26, 0.07, 0.205, 0.265, HAPPY, 0.034, (("HeadAperto", lp.rgb(35, 29, 39), TIGHT),))
    for s in (-1, 1):
        rim = [on[s](s * (0.26 + 0.205 * u), 0.07 + 0.265 * v, 0.02) for u, v in ((-0.55, 0.82), (0.2, 1.0), (0.88, 0.52))]
        m.sweep("HeadCabelo", brown, rim + [rim[-1] + Vector((s * 0.13, 0.07, 0.0))], 0.034, segments=3)
        lock(m, "HeadCabelo", brown, [face(s * 0.12, 0.5, 0.07), face(s * 0.28, 0.51, 0.08), face(s * 0.44, 0.42, 0.05)], [0.03, 0.05, 0.025], 3)
        patch(m, "HeadRosto", blush, oval(s * 0.5, -0.2, 0.13, 0.09, 7), 0.03, rings=1, edge=-0.005)
    nose = face(0, -0.13)
    m.sphere("HeadRosto", blush, 0.1, (0, nose.y, nose.z - 0.03), scale=(1.15, 0.85, 0.9), segments=6, rings=4)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.37, 0.22, 0.045, 0.17, 6), 0.05, rings=1, edge=0.014)
    for y in (-0.36, -0.475):
        patch(m, "HeadDentes", lp.rgb(255, 253, 248), [(-0.24, y - 0.045), (-0.2, y + 0.05), (0.2, y + 0.05), (0.24, y - 0.045)], 0.085, rings=1, edge=0.05)
    tongue = [face(-0.03, -0.45, -0.04), face(-0.1, -0.46, 0.16), face(-0.27, -0.42, 0.3), face(-0.45, -0.31, 0.34)]
    m.tube("HeadLingua", lp.rgb(240, 76, 96), tongue, [0.1, 0.13, 0.135, 0.12], segments=5, cap_rings=2)
    # o gelo que toma a cabeça: os pinguelinhos na testa e as pontas para todo lado
    for turn, long in ((-66, 0.2), (-40, 0.3), (-17, 0.2), (8, 0.36), (32, 0.22), (58, 0.3), (82, 0.2)):
        a = skull(turn, 49, 0.2)
        spike(m, "HeadGelo", ice, a, a + Vector((0, -long - 0.12, 0)), 0.11, 4)
    for turn, down, long in ((-62, 20, 0.62), (-20, 74, 0.44), (48, 28, 0.66), (12, 62, 0.4), (150, 40, 0.6), (-140, 34, 0.56), (70, 78, 0.5), (-84, 72, 0.5)):
        d = Vector((math.sin(math.radians(down)) * math.sin(math.radians(turn)), math.cos(math.radians(down)), -math.sin(math.radians(down)) * math.cos(math.radians(turn))))
        c = hat @ Vector((0, 0.05, 0))
        spike(m, "HeadGelo", ice, c + d * 0.6, c + d * (0.72 + long), 0.17, 4)
    # o uniforme: listra em pé, gola branca redonda e o laço
    body = who.loft(TORSO)
    levels = [y * who.tall for y in (2.28, 2.6, 2.98, 3.22, 3.4)]
    for turn in (-168, -120, -72, -24, 24, 72, 120, 168):
        band(m, "TorsoListra", mint, body, levels, 0.022, cols=1, sides=(turn - 12, turn + 12), middle=(0, 2.9 * who.tall, 0))
    ring = [(Vector((0.36 * who.wide * math.sin(a), 3.4 * who.tall, 0.33 * who.wide * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 8 for k in range(8))]
    hem(m, "TorsoGola", white, ring, [(0.12, -0.12), (0.18, 0.0), (0.02, 0.09)])
    for s in (-1, 1):
        patch(m, "TorsoGola", white, oval(s * 0.33 * who.wide, 3.26 * who.tall, 0.3 * who.wide, 0.17 * who.tall, 8, s * -14), 0.1, where=body.face, rings=1, edge=0.05)
        a = body.face(0, 3.14 * who.tall, 0.17)
        m.add("TorsoListra", mint, lp.shape_sphere, lp.place(tuple(a + Vector((s * 0.24, 0.03, 0.0))), (0, 0, s * 18), (1.3, 1.0, 0.62)), radius=0.2, segments=5, rings=3)
    m.sphere("TorsoListra", mint, 0.1, tuple(body.face(0, 3.14 * who.tall, 0.22)), segments=5, rings=3)
    # a saia de babado
    skirt = Loft([(1.42 * who.tall, 0.98, 0.86), (1.9 * who.tall, 0.8, 0.62), (2.24 * who.tall, 0.66, 0.5)], 2.2)
    rows = [(1.5 * who.tall, -0.14), (1.42 * who.tall, 0.0), (2.2 * who.tall, 0.02)]
    add_open(m, "HipSaia", white, lambda bm: sheet(bm, [[skirt.point(30 * i, y, g + (0.07 if i % 2 and y < 1.6 * who.tall else 0.0)) for i in range(13)] for y, g in rows]), middle=(0, 1.8 * who.tall, 0))
    # a colherona e a casquinha dela
    tool = held(who, 1)
    steel, wafer = lp.rgb(204, 214, 228), lp.rgb(232, 170, 96)
    m.tube("HandRCabo", near(pink, 2), [tool @ Vector((0, y, 0)) for y in (-0.42, -0.1, 0.42)], [0.13, 0.115, 0.14], segments=5, cap_rings=1)
    m.tube("HandRColher", steel, [tool @ Vector((0, y, 0)) for y in (0.44, 0.9)], [0.085, 0.07], segments=5, cap_rings=1)
    m.add("HandRColher", steel, lp.shape_lathe, tool @ lp.place((0, 1.32, 0), (-62, 0, 0)), profile=[(0, -0.5), (0.34, -0.38), (0.5, -0.02), (0.46, 0.04), (0.3, -0.22), (0, -0.33)], segments=8)
    cone = held(who, -1)
    m.add("HandLCasca", wafer, lp.shape_lathe, cone, profile=[(0, -0.68), (0.3, 0.2), (0.4, 0.3), (0.36, 0.42)], segments=8)
    m.add("HandLSorvete", near(pink, 1), lp.shape_lathe, cone, profile=[(0.47, 0.42), (0.42, 0.56), (0.43, 0.76), (0.28, 1.03), (0, 1.14)], segments=8)
    m.tube("HandLSorvete", near(pink, 1), [cone @ Vector((0.05, 0.46, -0.36)), cone @ Vector((0.06, 0.24, -0.35)), cone @ Vector((0.05, 0.08, -0.3))], [0.09, 0.07, 0.085], segments=4, cap_rings=1)
    fist(m, who, lp.rgb(*skin), 1, 1.66, 2)
    fist(m, who, lp.rgb(*skin), -1, 1.66, 2)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Tio Pipo
# ---------------------------------------------------------------------------

STEP = 0.9  # o bloco de brinquedo em que ele sobe para ver por cima do balcão (studs): o Spot.Up da ficha


def gores(m, names, where, r, tall, rows=(0.0, 0.5, 0.86, 1.0), lobes=6):
    """O boné de gomos: names = [(rótulo, cor)], um gomo de cada, repetidos em volta. Cada gomo é estufado no meio."""
    def shape(bm, k):
        for g in range(k, lobes, len(names)):
            turns = [360 * (g + i / 2 - 0.5) / lobes for i in range(3)]
            grid = []
            for v in rows:
                w, y = math.cos(v * math.pi / 2) ** 0.75, math.sin(v * math.pi / 2)
                grid.append([bm.verts.new(where @ Vector((r * w * f * math.sin(math.radians(t)), tall * y, -r * w * f * math.cos(math.radians(t))))) for t, f in zip(turns, (0.97, 1.03, 0.97))])
            for a, b in zip(grid, grid[1:]):
                for i in range(2):
                    bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    for k, (label, color) in enumerate(names):
        add_open(m, label, color, shape, middle=tuple(where @ Vector((0, 0, 0))), k=k)


def sock(who):
    """O quadro do fantoche: no pulso da mão esquerda, em pé (o antebraço para cima) e de cara para -Z. É o grip { 180, 0, 0 } do ClipRig.hold: ele olha para onde se quiser."""
    return lp.place(tuple(who.at(-0.97, 1.92, 0)), (180, 0, 0))


def brinquedos():
    m, who = Atendente("AtdBrinquedos"), Balcao("Brinquedos")
    skin, brown, red, gold, blue = (252, 204, 170), lp.rgb(122, 74, 48), lp.rgb(224, 50, 52), lp.rgb(255, 202, 56), lp.rgb(44, 118, 226)
    lime, rosy, white = (140, 212, 62), lp.rgb(248, 168, 138), lp.rgb(255, 250, 240)
    # o cabelo só dos lados, em tufos, e o boné de gomos com a hélice parada
    fringe(m, "HeadCabelo", brown, (56, 62, 84, 102, 110), 34, 8, (56, 304), (0.03, 0.12, 0.0))
    for s in (-1, 1):
        for x, y, z, r, rings in ((0.86, 0.16, 0.06, 0.3, 4), (0.8, -0.16, 0.16, 0.22, 3)):
            curls(m, "HeadCabelo", brown, (s * x, HEAD_Y + y, z), r, segments=6, rings=rings)
        lock(m, "HeadCabelo", brown, [face(s * 0.09, 0.45, 0.12), face(s * 0.27, 0.49, 0.15), face(s * 0.47, 0.38, 0.09)], [0.055, 0.085, 0.045], 4)
    cap = lp.place((0, HEAD_Y + 0.52, 0.06), (9, 0, 4))
    gores(m, (("HeadBone", red), ("HeadBoneB", gold), ("HeadBoneC", blue)), cap, 0.79, 0.56)
    rim = [(cap @ Vector((0.78 * math.sin(a), 0.0, -0.78 * math.cos(a))), Vector((math.sin(a), 0, -math.cos(a))), UP) for a in (-2 * math.pi * k / 12 for k in range(12))]
    hem(m, "HeadBone", red, rim, [(-0.02, -0.1), (0.09, -0.02), (-0.03, 0.09)])
    m.tube("HeadBone", red, [cap @ Vector((0, 0.5, 0)), cap @ Vector((0, 0.86, 0))], [0.06, 0.05], segments=5, cap_rings=1)
    for s in (-1, 1):  # as pás, tortas uma para cada lado
        m.add("HeadBoneB", gold, lp.shape_sphere, cap @ lp.place((s * 0.44, 0.86, 0), (s * 24, 18, 0), (0.46, 0.05, 0.18)), radius=1.0, segments=6, rings=3)
    m.sphere("HeadBone", red, 0.11, tuple(cap @ Vector((0, 0.9, 0))), segments=6, rings=3)
    # a cara: o narigão comprido, que o fantoche vai morder
    on = eyes(m, 0.25, 0.13, 0.205, 0.265, 0.2, (0.03, 0.0, 0.1, 0.135))
    shut(m, skin, on, 0.25, 0.13, 0.205, 0.265, ((-0.82, 0.1), (-0.4, -0.2), (0.0, -0.3), (0.4, -0.2), (0.82, 0.1)), 0.036)
    nose = face(0, -0.12)
    m.tube("HeadNariz", rosy, [nose + Vector(p) for p in ((0, 0.02, 0.1), (0, 0.0, -0.18), (0, -0.05, -0.42))], [0.15, 0.17, 0.225], segments=8, cap_rings=2)
    for s in (-1, 1):
        patch(m, "HeadNariz", rosy, oval(s * 0.49, -0.2, 0.14, 0.1, 7), 0.035, rings=1, edge=-0.005)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.47, 0.2, 0.05, 0.12, 6), 0.045, rings=1, edge=0.01)
    patch(m, "HeadFala", near(MOUTH), oval(0, -0.52, 0.2, 0.17, 9), 0.075, rings=1, edge=0.03)
    # a gravata-borboleta enorme, de bolinhas, e o suspensório
    body = who.loft(TORSO)
    bow = lp.place((0, 3.2 * who.tall, body.face(0, 3.2 * who.tall).z - 0.3), (-8, 0, -4))

    def size(x):
        return 0.13 + (0.46 - 0.13) * min(1.0, (abs(x) - 0.06) / 0.9)
    for s in (-1, 1):
        m.add("TorsoGravata", red, lp.shape_tube, bow @ lp.place((0, 0, 0), (0, 0, 0), (1, 1, 0.5)), points=[(s * x, 0, 0) for x in (0.06, 0.42, 0.9)], radius=[size(x) for x in (0.06, 0.42, 0.9)], segments=8, cap_rings=1)

        def wing(x, y, g=0.0):
            return bow @ Vector((x, y, -0.5 * math.sqrt(max(0.0, size(x) ** 2 - y * y)) - g))
        for x, y, r in ((0.42, 0.06, 0.085), (0.74, 0.17, 0.1), (0.72, -0.17, 0.1)):
            patch(m, "TorsoBolinha", white, oval(s * x, y, r, r, 6), 0.035, where=wing, rings=1, edge=0.012, middle=tuple(bow @ Vector((s * x, 0, 0.3))))
        for turn in (24, 156):
            band(m, "TorsoGravata", red, body, [y * who.tall for y in (2.24, 2.6, 2.98, 3.22, 3.42)], 0.045, cols=1, sides=(s * turn - 7, s * turn + 7), middle=(0, 2.9 * who.tall, 0))
    m.sphere("TorsoGravata", red, 0.17, tuple(bow @ Vector((0, 0, -0.04))), scale=(0.9, 1.1, 0.8), segments=6, rings=4)
    # o dedo de dar bronca
    tip = who.at(0.99, 1.5, 0)
    m.tube("HandRDedo", near(skin, 2), [tip + Vector(p) for p in ((0, 0.1, -0.12), (-0.02, -0.2, -0.17), (-0.03, -0.5, -0.13))], [0.12, 0.12, 0.1], segments=6, cap_rings=1)
    # o fantoche de meia, que é a cara dele: a cabeça vai na mão e o cano no antebraço. A boca aberta (o céu dela e o queixo caído) só aparece quando ele fala
    doll = sock(who)
    down = doll @ lp.place((0, 0.1, 0.3), (-40, 0, 0)) @ lp.place((0, -0.1, -0.3))  # o queixo caído: gira na dobradiça, atrás
    m.dome("HandLFantoche", lp.rgb(*lime), 0.5, 0.78, tuple(doll @ Vector((0, 0.1, -0.2))), (180, 0, 0), (0.98, 1, 1.42), segments=10, rings=3)
    m.add("HandLFantoche", lp.rgb(*lime), lp.shape_dome, doll @ lp.place((0, 0.1, -0.18), (180, 0, 0), (0.98, 1, 1.42)), radius=0.46, height=0.26, segments=9, rings=2)
    m.add("HandLPupila", INK, lp.shape_lathe, doll @ lp.place((0, 0.1, -0.2), (0, 0, 0), (0.98, 1, 1.42)), profile=[(0.44, -0.035), (0.52, 0.0), (0.44, 0.035)], segments=8)
    m.add("HandLQueixo", near(lime, 2), lp.shape_dome, down @ lp.place((0, 0.1, -0.18), (180, 0, 0), (0.98, 1, 1.42)), radius=0.48, height=0.28, segments=9, rings=2)

    def gape(bm):
        rows = []
        for where, y, w in ((doll, 0.12, 0.47), (down, 0.08, 0.45)):
            rows.append([bm.verts.new(where @ Vector((w * math.sin(a), y, -0.19 - w * 1.4 * math.cos(a)))) for a in (2 * math.pi * k / 9 for k in range(9))])
        for k in range(9):
            i = (k + 1) % 9
            bm.faces.new((rows[0][k], rows[0][i], rows[1][i], rows[1][k]))
        bm.faces.new(rows[1])
    add_open(m, "HandLFala", lp.rgb(206, 40, 70), gape, middle=tuple(doll @ Vector((0, 0.0, -0.1))))
    m.tube("ForeLFantoche", lp.rgb(*lime), [doll @ Vector(p) for p in ((0, 0.0, 0.0), (0, -0.3, 0.0), (0, -0.66, 0.0), (0, -0.82, 0.0))], [0.36, 0.32, 0.33, 0.42], segments=8, cap_rings=1)
    for s in (-1, 1):
        m.sphere("HandLOlho", EYE, 0.27, tuple(doll @ Vector((s * 0.235, 0.9, -0.36))), segments=7, rings=4)
        m.sphere("HandLPupila", INK, 0.13, tuple(doll @ Vector((s * 0.19, 0.9 + s * 0.03, -0.58))), scale=(1, 1, 0.6), segments=6, rings=3)
        curls(m, "HandLCabelo", brown, tuple(doll @ Vector((s * 0.44, 0.7, 0.06))), 0.22, segments=5, rings=3)
    curls(m, "HandLCabelo", brown, tuple(doll @ Vector((0, 1.04, -0.02))), 0.24, segments=5, rings=3)
    # o bloco de madeira em que ele sobe
    m.box("RootBloco", lp.rgb(255, 170, 70), (2.5, STEP, 2.3), (0, -STEP / 2, -0.25), bevel=0.12)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Cabelo
# ---------------------------------------------------------------------------

def arcade():
    m, who = Atendente("AtdArcade"), Balcao("Arcade")
    skin, root, hood = (240, 178, 136), lp.rgb(92, 54, 44), (255, 120, 46)
    blond, gum, white = lp.rgb(255, 230, 150), (255, 124, 190), lp.rgb(255, 250, 244)
    # o cabelo: a raiz escura e as mechas descoloridas que saem do redemoinho, no alto; a franja tapa o olho esquerdo e a ponta de cada uma vira para fora
    shell(m, "HeadRaiz", root, (44, 88, 106, 116, 122), (0.05, 0.08, 0.09, 0.09, 0.08), segments=10, rows=3)

    def strand(points, radii, segments=5):
        lock(m, "HeadCabelo", blond, [Vector((x, HEAD_Y + y, z)) for x, y, z in points], radii, segments)
    strand(((0.12, 0.88, -0.1), (-0.06, 0.8, -0.56), (-0.27, 0.4, -0.84), (-0.36, -0.06, -0.84), (-0.22, -0.4, -0.86)), (0.15, 0.25, 0.27, 0.2, 0.03), 6)
    strand(((0.06, 0.9, 0.0), (-0.42, 0.78, -0.36), (-0.68, 0.36, -0.5), (-0.74, -0.14, -0.42), (-0.92, -0.42, -0.42)), (0.15, 0.25, 0.26, 0.19, 0.03))
    strand(((0.18, 0.88, -0.12), (0.18, 0.78, -0.56), (0.08, 0.5, -0.8), (-0.02, 0.24, -0.88)), (0.12, 0.2, 0.16, 0.03))
    strand(((0.24, 0.88, -0.06), (0.52, 0.72, -0.4), (0.74, 0.34, -0.42), (0.8, 0.0, -0.26), (0.98, -0.2, -0.26)), (0.13, 0.22, 0.2, 0.15, 0.03))
    strand(((0.24, 0.9, 0.06), (0.68, 0.66, 0.04), (0.84, 0.16, 0.12), (0.8, -0.3, 0.2), (1.02, -0.54, 0.2)), (0.14, 0.26, 0.26, 0.19, 0.03))
    strand(((0.0, 0.9, 0.08), (-0.6, 0.66, 0.14), (-0.86, 0.12, 0.12), (-0.8, -0.34, 0.2), (-1.0, -0.6, 0.2)), (0.14, 0.27, 0.27, 0.19, 0.03))
    for x in (-0.36, 0.36):
        strand(((0.12, 0.88, 0.16), (x * 0.9, 0.7, 0.54), (x, 0.12, 0.72), (x, -0.36, 0.6), (x * 1.5, -0.68, 0.74)), (0.14, 0.34, 0.37, 0.26, 0.03))
    for top in (((0.12, 0.84, 0.0), (0.2, 1.1, 0.02), (0.42, 1.3, 0.04)), ((0.06, 0.84, 0.06), (-0.04, 1.06, 0.1), (-0.2, 1.18, 0.12))):  # o topete que não abaixa
        strand(top, (0.15, 0.12, 0.02), 4)
    # a cara: um olho só, enorme, a pálpebra de tédio, a boca torta de quem masca
    eye = (0.27, 0.04, 0.245, 0.31)
    on = eyes(m, *eye, 0.22, (0.05, 0.05, 0.125, 0.165), sides=(1,))
    shut(m, skin, on, *eye, ((-0.82, -0.1), (-0.4, -0.3), (0.0, -0.36), (0.4, -0.3), (0.82, -0.1)), 0.036, sides=(1,), lift=0.11)
    lid = [(eye[0] + eye[2] * 1.13 * math.cos(a), eye[1] + eye[3] * 1.13 * math.sin(a)) for a in (math.radians(8 + 164 * k / 8) for k in range(9))]
    patch(m, "HeadTedio", near(skin, 4), lid, 0.07, where=on[1], rings=2, edge=0.05, middle=tuple(on[1](eye[0], eye[1], -0.3)))
    lock(m, "HeadRaiz", root, [face(0.05, 0.47, 0.1), face(0.26, 0.53, 0.13), face(0.47, 0.46, 0.09)], [0.05, 0.08, 0.04], 4)
    nose = face(0, -0.15)
    m.sphere("HeadNariz", lp.rgb(238, 134, 108), 0.13, (0, nose.y, nose.z - 0.03), scale=(1.1, 0.85, 0.9), segments=6, rings=3)
    patch(m, "HeadNariz", lp.rgb(238, 134, 108), oval(0.48, -0.32, 0.13, 0.08, 7), 0.03, rings=1, edge=-0.005)
    patch(m, "HeadBoca", MOUTH, smile(0.03, -0.45, 0.13, 0.03, 0.07, 5), 0.045, rings=1, edge=0.014)
    # a bola de chiclete, que cresce a partir da boca, e o que sobra dela na cara
    mouth = face(0.03, -0.44)
    ball = mouth + Vector((0, -0.14, -0.52))
    m.sphere("HeadChiclete", lp.rgb(*gum), 0.58, tuple(ball), segments=10, rings=7)
    anchor(m, "HeadChiclete", lp.rgb(*gum), mouth, ball + Vector((0, -0.58, -0.58)))
    splat = [(0.0, 0.02), (0.13, -0.2), (0.3, -0.3), (0.52, -0.16), (0.52, -0.36), (0.68, -0.46), (0.47, -0.54), (0.44, -0.74), (0.24, -0.62), (0.1, -0.84),
             (-0.06, -0.64), (-0.24, -0.78), (-0.33, -0.56), (-0.56, -0.56), (-0.42, -0.36), (-0.5, -0.12), (-0.28, -0.2), (-0.14, -0.02)]
    patch(m, "HeadGrude", near(gum, 1), list(reversed(splat)), 0.13, rings=2, edge=0.05)
    m.sphere("HeadGrude", near(gum, 1), 0.17, (0, nose.y - 0.01, nose.z - 0.05), scale=(1.1, 0.95, 0.95), segments=6, rings=4)
    # o capuz caído nas costas, os dois cordões e o fone no pescoço
    t = who.tall
    path = ((0.5, 3.2, -0.5), (0.76, 3.27, -0.08), (0.62, 3.36, 0.42), (0.0, 3.4, 0.66))
    path = [Vector((x, y * t, z)) for x, y, z in path + tuple((-x, y, z) for x, y, z in reversed(path[:-1]))]
    m.tube("TorsoCapuz", near(hood), path, [0.12, 0.2, 0.26, 0.32, 0.26, 0.2, 0.12], segments=5, cap_rings=1)
    body = who.loft(TORSO)
    for s in (-1, 1):
        m.sweep("TorsoCordao", white, [body.face(s * 0.22, 3.26 * t, 0.1), body.face(s * 0.25, 3.0 * t, 0.05), body.face(s * 0.25, 2.8 * t, 0.06)], 0.05, segments=3)
        bun(m, "TorsoCordao", white, 0.3, 0.37, (s * 0.82, 3.24 * t, -0.42), (0, s * 28, 0), segments=7)
        bun(m, "TorsoFone", lp.rgb(40, 206, 214), 0.2, 0.25, (s * 0.96, 3.24 * t, -0.5), (0, s * 28, 0), segments=6)
    arch = ((0.86, 3.3, -0.3), (0.98, 3.42, 0.14), (0.66, 3.54, 0.66), (0.0, 3.58, 0.9))
    m.sweep("TorsoCordao", white, [Vector((x, y * t, z)) for x, y, z in arch + tuple((-x, y, z) for x, y, z in reversed(arch[:-1]))], 0.08, segments=3)
    # o videogame, deitado entre as duas mãos (a esquerda pega na outra ponta): a tela, para ele, e a estrela das costas
    pad = held(who, 1)
    m.add("HandRJogo", lp.rgb(122, 84, 236), lp.shape_slab, pad @ lp.place((PAD, 0, 0.02)), outline=oval(0, 0, 0.88, 0.46, 12, square=3.0), depth=0.26, plane="XZ", bevel=0.08, segments=1)
    m.add("HandRTela", lp.rgb(168, 255, 226), lp.shape_prism, pad @ lp.place((PAD, 0.13, 0.02)), outline=[(-0.42, -0.31), (0.42, -0.31), (0.42, 0.31), (-0.42, 0.31)], depth=0.06, plane="XZ")
    star = [((0.3 if k % 2 == 0 else 0.14) * math.sin(math.pi * k / 5), (0.3 if k % 2 == 0 else 0.14) * math.cos(math.pi * k / 5)) for k in range(10)]
    m.add("HandRBotao", lp.rgb(255, 214, 66), lp.shape_prism, pad @ lp.place((PAD, -0.13, 0.02), (0, 180, 0)), outline=star, depth=0.08, plane="XZ")  # a estrela das costas, o que o freguês vê
    fist(m, who, lp.rgb(*skin), 1, 1.66, 2)
    fist(m, who, lp.rgb(*skin), -1, 1.66, 2)
    # o chiclete que passou da cara para a mão
    palm = who.at(-0.99, 1.5, 0)
    m.tube("HandLGrude", near(gum, 1), [palm + Vector(p) for p in ((0.0, 0.16, -0.24), (0.0, -0.1, -0.2), (-0.02, -0.34, -0.06), (-0.04, -0.66, 0.02))], [0.14, 0.2, 0.13, 0.08], segments=5, cap_rings=1)
    return who.settle(m)


PAD = -0.72  # o meio do videogame, a partir da mão direita (studs); a mão esquerda fica a duas vezes isso


# ---------------------------------------------------------------------------
# Seu Tique
# ---------------------------------------------------------------------------

STOOL = 0.5  # o banquinho dele (o Spot.Up da ficha): de cima dele a lupa passa por cima da lente de mesa que há no balcão


def relojoaria():
    m, who = Atendente("AtdRelojoaria"), Balcao("Relojoaria")
    skin, cloud, black, gold = (252, 206, 178), lp.rgb(255, 252, 246), lp.rgb(58, 46, 56), lp.rgb(255, 196, 62)
    wine, rosy, cream = (168, 46, 72), lp.rgb(244, 142, 124), lp.rgb(255, 250, 238)
    # as duas nuvens de cabelo, com as orelhonas na frente, e as sobrancelhas de taturana
    for s in (-1, 1):
        for x, y, z, r, rings in ((0.96, 0.12, 0.16, 0.36, 4), (0.9, -0.26, 0.22, 0.27, 3), (1.12, 0.38, 0.12, 0.25, 3)):
            curls(m, "HeadCabelo", cloud, (s * x, HEAD_Y + y, z), r, segments=6, rings=rings)
        m.sphere("HeadOrelha", near(skin, 4), 0.22, (s * 0.76, HEAD_Y - 0.06, -0.12), (0, s * -28, 0), (0.5, 1.15, 0.85), segments=6, rings=3)
    lock(m, "HeadCabelo", cloud, [face(0.1, 0.36, 0.03), face(0.28, 0.45, 0.09), face(0.5, 0.33, 0.03)], [0.05, 0.09, 0.03], 5)
    lock(m, "HeadCabelo", cloud, [face(-0.06, 0.5, 0.03), face(-0.3, 0.58, 0.1), face(-0.56, 0.42, 0.03)], [0.05, 0.1, 0.03], 5)
    patch(m, "HeadBrilho", cream, oval(0.0, 0.0, 0.17, 0.09, 8, -20), 0.03, where=lambda x, y, g=0.0: skull(24 + 110 * x, 36 - 90 * y, g), rings=1, edge=0.006, middle=(0, HEAD_Y, 0))
    # o olho direito, miúdo, e a lupa no esquerdo: o olho ENORME é o vidro dela
    lens = face(-0.29, 0.07, 0.4)

    def glass(x, y, g=0.0):
        return Vector((x, HEAD_Y + y, lens.z - g))
    small, big = (0.26, 0.07, 0.16, 0.2), (-0.29, 0.07, 0.31, 0.32)
    on = {1: dome(*small, 0.15), -1: dome(*big, 0.14, where=glass)}
    look(m, on[1], small, (0.24, 0.05, 0.085, 0.11), 0.15, 10)
    look(m, on[-1], big, (-0.26, 0.05, 0.17, 0.19), 0.14, 14, where=glass)
    around_lens = [(lens, Vector((math.sin(a), math.cos(a), 0)), Vector((0, 0, -1))) for a in (2 * math.pi * k / 12 for k in range(12))]
    hem(m, "HeadLupa", black, around_lens, [(0.24, -0.5), (0.27, -0.28), (0.335, -0.06)])
    hem(m, "HeadAro", gold, around_lens, [(0.33, -0.1), (0.4, -0.02), (0.29, 0.05)])
    for s, eye, where in ((1, small, face), (-1, big, glass)):
        x, y, w, h = eye
        lift = 0.08
        patch(m, "HeadPisca", near(skin), oval(x, y, w * (1.14 if s > 0 else 0.99), h * (1.16 if s > 0 else 0.99), 9), lift, where=on[s], rings=2, edge=0.03, middle=tuple(on[s](x, y, -0.3)))
        m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [on[s](x + s * w * u, y + h * v, lift + 0.02) for u, v in ((-0.8, 0.06), (-0.4, -0.2), (0.0, -0.3), (0.4, -0.2), (0.8, 0.06))], 0.036, segments=3)
    # o narigão fino e caído, as bochechas, a boca murcha e o dente que sobrou
    nose = face(0, -0.06)
    m.tube("HeadNariz", rosy, [nose + Vector(p) for p in ((0, 0.12, 0.1), (0, 0.02, -0.12), (0, -0.14, -0.27), (0, -0.27, -0.29))], [0.08, 0.1, 0.13, 0.11], segments=7, cap_rings=1)
    for s in (-1, 1):
        patch(m, "HeadNariz", rosy, oval(s * 0.48, -0.27, 0.13, 0.09, 7), 0.03, rings=1, edge=-0.005)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.47, 0.19, 0.05, 0.1, 6), 0.045, rings=1, edge=0.014)
    patch(m, "HeadBrilho", cream, [(0.02, -0.53), (0.11, -0.53), (0.12, -0.42), (0.02, -0.43)], 0.075, rings=1, edge=0.05)
    # o colete aberto no peito, os botões, a corrente do relógio e o bolso do cuco
    t, body = who.tall, who.loft(TORSO)
    wrap(m, "TorsoColete", lp.rgb(*wine), body, lambda v: (3 + 34 * v ** 2.2, 357 - 34 * v ** 2.2), [y * t for y in (2.12, 2.4, 2.7, 3.0, 3.24, 3.42)], 0.07, cols=10)
    for y in (2.36, 2.6, 2.84):
        m.add("TorsoCorrente", gold, lp.shape_dome, lp.place(tuple(body.face(0.03, y * t, 0.06)), (-90, 0, 0)), radius=0.09, height=0.07, segments=6, rings=1)
    links = [body.face(x * who.wide, y * t, 0.1) for x, y in ((0.02, 2.84), (-0.12, 2.68), (-0.28, 2.63), (-0.42, 2.7), (-0.5, 2.88))]
    m.sweep("TorsoCorrente", gold, links, 0.055, segments=4)
    pocket = body.face(-0.44 * who.wide, 3.02 * t, 0.1)
    patch(m, "TorsoCorrente", gold, [(-0.6 * who.wide, 2.97 * t), (-0.26 * who.wide, 2.95 * t), (-0.26 * who.wide, 3.01 * t), (-0.6 * who.wide, 3.03 * t)], 0.12, where=body.face, rings=1, edge=0.06)
    # o cuco: a mola, o passarinho e o bico, tudo nascendo da boca do bolso
    way = Vector((-0.86, 1.2, -0.76))
    bird = pocket + way
    side, up = way.cross(UP).normalized(), way.normalized()
    other = side.cross(up)
    coil = [pocket + up * (1.36 * k / 12) + (side * math.cos(1.75 * k) + other * math.sin(1.75 * k)) * 0.15 for k in range(13)]
    parts = (("TorsoMola", lp.rgb(196, 206, 220), lambda: m.sweep("TorsoMola", lp.rgb(196, 206, 220), coil, 0.045, segments=3), up * 1.36 + Vector((-0.16, 0.12, -0.16))),
             ("TorsoCuco", lp.rgb(255, 214, 58), lambda: (m.sphere("TorsoCuco", lp.rgb(255, 214, 58), 0.47, tuple(bird), segments=8, rings=5),
                                                         [m.sphere("TorsoCuco", lp.rgb(255, 214, 58), 0.28, tuple(bird + Vector((s * 0.47, 0.02, 0.06))), (0, 0, s * 38), (0.5, 0.95, 0.8), segments=5, rings=3) for s in (-1, 1)]), way + Vector((-0.66, 0.47, -0.47))),
             ("TorsoCucoBico", lp.rgb(238, 74, 52), lambda: (m.add("TorsoCucoBico", lp.rgb(238, 74, 52), lp.shape_lathe, lp.place(tuple(bird + Vector((0, -0.04, -0.4))), (-90, 0, 0)), profile=[(0.2, 0.0), (0.15, 0.2), (0, 0.4)], segments=6),
                                                             [m.sphere("TorsoCucoBico", lp.rgb(238, 74, 52), 0.13, tuple(bird + Vector((0, 0.5 - 0.04 * abs(k), 0.17 * k - 0.02))), (0, 0, 0), (0.7, 1.5, 1), segments=5, rings=2) for k in (-1, 0, 1)]), way + Vector((-0.2, 0.69, -0.8))),
             ("TorsoCucoOlho", INK, lambda: [m.sphere("TorsoCucoOlho", INK, 0.11, tuple(bird + Vector((s * 0.2, 0.17, -0.38))), segments=5, rings=3) for s in (-1, 1)], way + Vector((-0.31, 0.28, -0.49))))
    for label, color, draw, far in parts:
        draw()
        anchor(m, label, color, pocket, pocket + far)
    # o relógio de bolso, enorme
    tool = held(who, 1)
    dial = tool @ lp.place((0, 0.5, 0))
    m.add("HandRRelogio", gold, lp.shape_lathe, dial @ lp.place((0, 0, 0), (-90, 0, 0)), profile=[(0, -0.17), (0.42, -0.15), (0.54, -0.02), (0.54, 0.05), (0.44, 0.13)], segments=12)
    m.add("HandRRelogio", gold, lp.shape_lathe, dial, profile=[(0.1, 0.5), (0.13, 0.66), (0.0, 0.7)], segments=6)
    m.add("HandRRelogio", gold, lp.shape_torus, dial @ lp.place((0, 0.84, 0), (90, 0, 0)), radius=0.15, tube=0.04, segments=6, tube_segments=3)
    patch(m, "HandRMostrador", cream, oval(0, 0, 0.45, 0.45, 12), 0.03, where=lambda x, y, g=0.0: dial @ Vector((x, y, -0.13 - g)), rings=1, edge=0.012, middle=tuple(dial @ Vector((0, 0, 0.2))))
    for turn, inner, outer, w in ((-52, -0.04, 0.25, 0.04), (38, -0.04, 0.35, 0.03)):
        m.add("HandRPonteiro", INK, lp.shape_box, dial @ lp.place((0, 0, -0.17), (0, 0, turn)) @ lp.place((0, (inner + outer) / 2, 0)), size=(2 * w, outer - inner, 0.03))
    fist(m, who, lp.rgb(*skin), 1, 1.66, 2)
    m.box("RootBanco", lp.rgb(178, 106, 58), (2.3, STOOL, 2.0), (0, -STOOL / 2, -0.2), bevel=0.1)
    return who.settle(m)


PEOPLE = {"AtdPadaria": padaria, "AtdSorveteria": sorveteria, "AtdBrinquedos": brinquedos, "AtdArcade": arcade, "AtdRelojoaria": relojoaria}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
