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
from Ladroes import MOUTH, Medida, Softer, dome, hem  # noqa: E402,F401
from Pedestres import BELLY, HEAD_Y, SLEEVE, TORSO, Loft, add_open, face, fringe, lock, oval, patch, shell, smile, wrap  # noqa: E402,F401
from Policiais import look, near  # noqa: E402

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

def eyes(m, x, y, w, h, lift, pupil, n=12):
    """Os dois olhos saltados. pupil = (quanto olha para dentro, para baixo, meia largura, meia altura). Devolve a superfície de cada um."""
    out = {}
    for s in (-1, 1):
        out[s] = dome(s * x, y, w, h, lift)
        look(m, out[s], (s * x, y, w, h), (s * (x - pupil[0]), y - pupil[1], pupil[2], pupil[3]), lift, n)
    return out


def shut(m, skin, on, x, y, w, h, line, thick=0.036):
    """Os dois olhos fechados, por cima dos abertos: a pálpebra (HeadPisca) e o risco dela (HeadPiscaRisco). line = [(u, v)] do lado de dentro para o de fora, em
    partes do olho: um arco para cima (contente), para baixo (dormindo) ou um bico (apertado). A cor é um tiquinho diferente da pele: vira uma peça solta."""
    for s in (-1, 1):
        patch(m, "HeadPisca", near(skin), oval(s * x, y, w * 1.13, h * 1.15, 9), 0.08, where=on[s], rings=2, edge=0.03, middle=tuple(on[s](s * x, y, -0.3)))
        m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [on[s](s * (x + w * u), y + h * v, 0.085) for u, v in line], thick, segments=3)


HAPPY = ((-0.82, -0.22), (-0.45, 0.24), (0.0, 0.42), (0.45, 0.24), (0.82, -0.22))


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


PEOPLE = {"AtdPadaria": padaria}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
