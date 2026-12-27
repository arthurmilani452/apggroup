"""A PORTA DO REFORÇO: a porta da sala das câmeras, na parede do fundo da loja de eletrônicos. É por ela que o Seu Plantão entra correndo quando a câmera vê
alguém, e por ela que ele volta. Chão em y = 0, a peça Pivot na origem, encostada na parede (z = 0) e olhando para -Z (a loja).

  PortaReforco    Batente (a moldura de aço com os parafusos), Fundo (o escuro da sala, com as telinhas acesas: o corpo dele atravessa este plano e some),
                  Folha (a porta de submarino: gira em Y na dobradiça, DOBRADICA; ângulo negativo abre para a loja), Luz (o giroflex em cima, que acende na
                  hora) e Tapete. A tela é o StarterPlayerScripts/StaffDoor.

Rodar: python3 avenida/art/blender/build_all.py PortaReforco"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

from LojinhasKit import C  # noqa: E402
from Malas import Peca  # noqa: E402

VAO = (2.3, 7.1)  # a meia largura e a altura da folha
DOBRADICA = (2.3, 0.0, -0.34)  # o eixo dela
FORA = (3.1, 8.0)  # a meia largura e a altura da moldura
AMARELO, AMARELO2, AMARELO3 = C("FFB62E"), C("E08A14"), C("FFD36B")
ACO, ACO2, ACO3 = C("5B6699"), C("39426E"), C("8C98CC")
ESCURO, NOITE = C("20243F"), C("0C0F1E")
VERMELHO, VERMELHO2 = C("FF3B4E"), C("B3202F")
VIDRO, BORRACHA = C("5FF0FF"), C("2A2E48")
TELAS = (C("5FF0FF"), C("FF5FC8"), C("B28CFF"), C("7CFFB0"))


def contorno(meia, alto, raio, base=0.0, passos=3):
    """O desenho da porta em (x, y): reto embaixo e de cantos redondos em cima."""
    pts = [(-meia, base), (meia, base)]
    for k in range(passos + 1):
        a = math.radians(90 * k / passos)
        pts.append((meia - raio + raio * math.cos(a), alto - raio + raio * math.sin(a)))
    for k in range(passos + 1):
        a = math.radians(90 + 90 * k / passos)
        pts.append((-meia + raio + raio * math.cos(a), alto - raio + raio * math.sin(a)))
    return pts


def moldura(m):
    """A moldura num casco só: a volta de fora, a volta de dentro e a face da frente entre elas."""
    import bmesh  # noqa: F401  (o bpy já entrou com o lowpoly)

    def casco(bm):
        fora = contorno(FORA[0], FORA[1], 1.5)
        dentro = contorno(VAO[0] + 0.06, VAO[1] + 0.06, 1.05)
        quase = contorno(FORA[0] - 0.14, FORA[1] - 0.14, 1.38)
        perto = contorno(VAO[0] + 0.2, VAO[1] + 0.2, 1.15)
        voltas = [[bm.verts.new((x, y, z)) for x, y in v] for v, z in ((fora, 0.0), (fora, -0.46), (quase, -0.6), (perto, -0.6), (dentro, -0.48), (dentro, -0.02))]
        for a, b in zip(voltas, voltas[1:]):
            n = len(a)
            for i in range(1, n):  # o lado de baixo (0 -> 1) é a soleira: fica aberto
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
        for v0, v1, v2, v3 in ((voltas[1], voltas[2], voltas[3], voltas[4]),):
            for p in (0, 1):  # as pontas de baixo dos dois pés
                bm.faces.new([x[p] for x in (voltas[0], v0, v1, v2, v3, voltas[5])])
        bm.normal_update()
    m.add("Batente", ACO, casco)
    for x, y in ((-2.72, 1.0), (-2.72, 3.6), (-2.72, 6.0), (2.72, 1.0), (2.72, 3.6), (2.72, 6.0), (-1.3, 7.6), (1.3, 7.6)):
        m.dome("Batente", ACO3, 0.17, 0.11, pos=(x, y, -0.59), rot=(-90, 0, 0), segments=5, rings=1)
    m.box("Batente", ACO2, (4.9, 0.12, 0.62), pos=(0, 0.06, -0.31), bevel=0.04)


def fundo(m):
    """A sala lá dentro: o escuro e as telinhas das câmeras, um tiquinho na frente da parede."""
    m.slab("Fundo", NOITE, contorno(VAO[0] + 0.08, VAO[1] + 0.08, 1.05), 0.05, pos=(0, 0, -0.06), plane="XY")
    for k, (x, y, w, h) in enumerate(((-1.05, 5.5, 1.3, 0.85), (0.55, 5.62, 1.15, 0.8), (-0.95, 4.45, 1.05, 0.72), (0.5, 4.5, 1.35, 0.88))):
        m.box("Fundo", TELAS[k], (w, h, 0.03), pos=(x, y, -0.1), material="Neon")
    m.box("Fundo", ESCURO, (3.6, 0.22, 0.04), pos=(-0.1, 3.55, -0.1))


def folha(m):
    m.separate("Folha")
    zc = -0.34
    m.slab("Folha", AMARELO, contorno(VAO[0] - 0.04, VAO[1] - 0.04, 1.0, base=0.12), 0.3, pos=(0, 0, zc), plane="XY", bevel=0.07, segments=1)
    f = zc - 0.15  # a face da frente
    # a vigia: o aro de borracha, o aço e o vidro aceso
    m.torus("Folha", BORRACHA, 1.02, 0.2, pos=(0, 5.05, f - 0.02), rot=(90, 0, 0), segments=14, tube_segments=4)
    m.cylinder("Folha", VIDRO, 0.1, 0.92, pos=(0, 5.05, f - 0.03), axis="Z", segments=12, material="Neon")
    # o volante
    m.torus("Folha", VERMELHO, 0.72, 0.115, pos=(0, 2.95, f - 0.42), rot=(90, 0, 0), segments=12, tube_segments=4)
    for a in (90, 210, 330):
        r = math.radians(a)
        m.capsule("Folha", VERMELHO2, 0.7, 0.075, pos=(0.36 * math.cos(r), 2.95 + 0.36 * math.sin(r), f - 0.42), rot=(0, 0, a - 90), segments=4, rings=1)
    m.dome("Folha", AMARELO3, 0.2, 0.16, pos=(0, 2.95, f - 0.46), rot=(-90, 0, 0), segments=7, rings=1)
    m.cylinder("Folha", ACO2, 0.42, 0.13, pos=(0, 2.95, f - 0.2), axis="Z", segments=8)
    # a faixa de perigo no rodapé e a chapa de chute
    m.box("Folha", ESCURO, (4.3, 1.15, 0.06), pos=(0, 0.95, f - 0.02))
    for k in range(4):
        x = -1.62 + 1.08 * k
        m.prism("Folha", AMARELO3, [(x - 0.42, 0.45), (x - 0.02, 0.45), (x + 0.42, 1.45), (x + 0.02, 1.45)], 0.05, pos=(0, 0, f - 0.05), plane="XY")
    # as dobradiças, do lado do eixo
    for y in (1.6, 5.3):
        m.cylinder("Folha", ACO2, 0.8, 0.17, pos=(DOBRADICA[0] - 0.02, y, f - 0.05), axis="Y", segments=7)
        m.box("Folha", ACO3, (0.9, 0.42, 0.08), pos=(DOBRADICA[0] - 0.5, y, f - 0.03), bevel=0.03)


def luz(m):
    m.cylinder("Batente", ACO2, 0.24, 0.62, pos=(0, FORA[1] + 0.02, -0.34), axis="Y", segments=10)
    m.dome("Luz", VERMELHO, 0.5, 0.66, pos=(0, FORA[1] + 0.12, -0.34), segments=10, rings=3)
    m.dome("Luz", C("FF9AA5"), 0.16, 0.14, pos=(-0.2, FORA[1] + 0.52, -0.66), rot=(-55, 0, 20), segments=5, rings=1)


def tapete(m):
    m.slab("Tapete", C("7A4BD6"), lp.rounded_outline([(-1.9, -0.95), (1.9, -0.95), (1.9, 0.95), (-1.9, 0.95)], 0.35, 3), 0.14, pos=(0, 0.08, -1.75), plane="XZ", bevel=0.05, segments=1)
    m.torus("Tapete", C("FF8FC4"), 0.46, 0.2, pos=(0, 0.13, -1.75), scale=(1, 0.35, 1), segments=10, tube_segments=4)  # a rosquinha


def build():
    m = Peca("PortaReforco", limite=1300, view=(-0.55, 0.35, -1.0))
    moldura(m)
    fundo(m)
    folha(m)
    luz(m)
    tapete(m)
    m.pivot()
    return [m]


if __name__ == "__main__":
    lp.run(build)
