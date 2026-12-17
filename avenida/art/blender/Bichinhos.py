"""Bichinhos (fase 3, Task 35; spec A.9 item 3): o pombo da praça, o caranguejo da Praia e o cachorro e o gato que andam com
os pedestres. Só a tela de cada jogador põe (StarterPlayerScripts/Critters): nada colide, entra em consulta ou dispara toque.

Estilo: bichinho de desenho animado, gordinho e redondo, cabeça grande, olho grande, cores chapadas e fortes. Cada um com
até lp.CRITTER_TRIS (600) triângulos, a frente para −Z, o pé no chão (y = 0) e a peça Pivot na origem, no meio do bicho
(a tela põe a Pivot no ponto do chão onde ele está):
  Pombo       1,3 de altura: corpo cinza-lavanda, pescoço verde-água, bico amarelo e pés rosa; as asas (AsaE à esquerda, −X, e
              AsaD à direita, +X) são peças só delas (Model.spin: o models.json grava a dobradiça), que a tela gira em volta do
              eixo Z da dobradiça para bater as asas no voo (Config.Critters.Pigeons.Hinge = o ponto da AsaD)
  Caranguejo  0,9 de altura (os olhos no talo) e 2 de largura (as patas): casco vermelho achatado, duas garras na frente e
              três patas de cada lado; anda de lado (no eixo X dele)
  Cachorro    2 de altura: caramelo de perninha curta de focinho branco, orelhas caídas, coleira vermelha e o rabo para cima
  Gato        1,7 de altura (o rabo): laranja de focinho branco, orelhas em ponta, olho verde e o rabo enrolado para cima

Rodar: python3 avenida/art/blender/build_all.py Bichinhos"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

VIEW = (1.0, 0.6, -1.3)  # a prévia: da frente, de lado e um pouco de cima

WHITE = lp.rgb(252, 250, 244)
INK = lp.rgb(28, 28, 36)

# a dobradiça da asa direita do pombo (a esquerda é o espelho em X); o eixo do bater de asas é o Z
PIGEON_HINGE = (0.3, 0.86, 0.05)


def eye(m, label, white, pupil, pos, r, side, look=(0.0, 0.0, -1.0)):
    """Olho de desenho: a bola branca (ou colorida) e a pupila preta um pouco para fora, na direção `look` e para o lado."""
    m.sphere(label, white, r, pos=pos, segments=6, rings=4)
    px = pos[0] + side * 0.25 * r + look[0] * 0.55 * r
    m.sphere(label, pupil, 0.55 * r, pos=(px, pos[1] + 0.1 * r, pos[2] + look[2] * 0.62 * r), segments=5, rings=3)


def pombo():
    m = lp.Model("Pombo", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    body = lp.rgb(158, 166, 200)
    head = lp.rgb(118, 126, 176)
    neck = lp.rgb(70, 196, 170)
    wing = lp.rgb(186, 194, 224)
    tail = lp.rgb(96, 104, 150)
    beak = lp.rgb(255, 200, 60)
    foot = lp.rgb(255, 124, 150)
    for s in (-1, 1):  # perninhas rosa
        m.cylinder("Pe", foot, 0.28, 0.05, pos=(s * 0.13, 0.14, 0.06), segments=5)
    m.sphere("Corpo", body, 0.42, pos=(0, 0.6, 0.08), scale=(0.95, 0.9, 1.4), segments=10, rings=7)
    m.sphere("Pescoco", neck, 0.27, pos=(0, 0.94, -0.28), scale=(1.0, 1.1, 1.0), segments=8, rings=5)
    m.sphere("Cabeca", head, 0.27, pos=(0, 1.16, -0.42), segments=8, rings=6)
    m.cylinder("Bico", beak, 0.24, 0.075, radius2=0.025, pos=(0, 1.12, -0.74), axis="Z", segments=5)
    for s in (-1, 1):
        eye(m, "Olho", WHITE, INK, (s * 0.16, 1.24, -0.58), 0.085, s)
    # o rabo em leque, para trás e um pouco para cima
    m.prism("Rabo", tail, [(-0.13, 0.0), (0.13, 0.0), (0.24, 0.42), (-0.24, 0.42)], 0.07, pos=(0, 0.66, 0.55),
            rot=(-14, 0, 0), plane="XZ")
    # as asas fechadas do lado do corpo, peças só delas (a tela bate as asas em volta da dobradiça, no eixo Z)
    hx, hy, hz = PIGEON_HINGE
    for label, s in (("AsaE", -1), ("AsaD", 1)):
        m.spin(label, (s * hx, hy, hz), (0, 0, 1))
        m.sphere(label, wing, 0.36, pos=(s * 0.36, 0.67, 0.14), rot=(-8, 0, 0), scale=(0.26, 0.6, 1.22), segments=6, rings=4)
    m.pivot()
    return m


def caranguejo():
    m = lp.Model("Caranguejo", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    shell = lp.rgb(240, 84, 54)
    claw = lp.rgb(255, 112, 72)
    leg = lp.rgb(214, 66, 44)
    m.sphere("Casco", shell, 0.55, pos=(0, 0.38, 0.05), scale=(1.2, 0.55, 0.95), segments=10, rings=5)
    for s in (-1, 1):
        # olhos no talo
        m.cylinder("Talo", shell, 0.32, 0.05, pos=(s * 0.17, 0.76, -0.3), rot=(0, 0, s * -8), segments=5)
        eye(m, "Olho", WHITE, INK, (s * 0.18, 0.95, -0.31), 0.11, s)
        # garra: o braço, a pinça e o dedo de cima
        m.sweep("Garra", claw, [(s * 0.5, 0.36, -0.3), (s * 0.78, 0.42, -0.5), (s * 0.74, 0.44, -0.72)], 0.1, segments=5)
        m.sphere("Garra", claw, 0.26, pos=(s * 0.72, 0.46, -0.9), scale=(0.85, 0.7, 1.1), segments=6, rings=5)
        m.sphere("Garra", claw, 0.13, pos=(s * 0.63, 0.6, -1.03), rot=(18, 0, 0), scale=(0.6, 0.5, 1.3), segments=6, rings=4)
        # três patas de cada lado, dobradas, afinando até a ponta no chão
        for z in (-0.12, 0.12, 0.36):
            m.sweep("Pata", leg, [(s * 0.55, 0.3, z), (s * 0.88, 0.42, z + 0.05), (s * 1.02, 0.03, z + 0.12)],
                    [0.065, 0.055, 0.015], segments=5, caps=False)
    m.pivot()
    return m


def cachorro():
    m = lp.Model("Cachorro", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    fur = lp.rgb(214, 146, 74)
    ear = lp.rgb(132, 84, 48)
    collar = lp.rgb(232, 50, 64)
    # perninhas curtas e grossas (o bicho gordinho), metidas na barriga
    for x in (-0.24, 0.24):
        for z in (-0.42, 0.55):
            m.cylinder("Pelo", fur, 0.66, 0.17, radius2=0.15, pos=(x, 0.33, z), segments=6)
    m.sphere("Pelo", fur, 0.5, pos=(0, 0.9, 0.08), scale=(0.95, 0.85, 1.45), segments=10, rings=6)
    m.sphere("Pelo", fur, 0.5, pos=(0, 1.5, -0.68), segments=10, rings=5)
    m.sphere("Focinho", WHITE, 0.25, pos=(0, 1.33, -1.07), scale=(1.15, 0.85, 1.1), segments=8, rings=5)
    m.sphere("Nariz", INK, 0.1, pos=(0, 1.43, -1.33), segments=6, rings=4)
    for s in (-1, 1):
        m.sphere("Olho", INK, 0.085, pos=(s * 0.2, 1.63, -1.08), segments=5, rings=4)
        m.sphere("Orelha", ear, 0.3, pos=(s * 0.46, 1.5, -0.6), rot=(0, 0, s * 18), scale=(0.35, 1.0, 0.65), segments=6,
                 rings=4)
    m.sweep("Pelo", fur, [(0, 1.1, 0.78), (0, 1.4, 1.0), (0, 1.72, 0.95)], [0.11, 0.08, 0.05], segments=5)
    m.cylinder("Coleira", collar, 0.13, 0.37, pos=(0, 1.2, -0.45), rot=(-35, 0, 0), segments=10)
    m.pivot()
    return m


def gato():
    m = lp.Model("Gato", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    fur = lp.rgb(248, 150, 58)
    pink = lp.rgb(255, 150, 172)
    green = lp.rgb(120, 214, 84)
    for x in (-0.15, 0.15):
        for z in (-0.33, 0.4):
            m.cylinder("Pelo", fur, 0.44, 0.115, radius2=0.1, pos=(x, 0.22, z), segments=6)
    m.sphere("Pelo", fur, 0.45, pos=(0, 0.64, 0.05), scale=(0.8, 0.72, 1.4), segments=10, rings=6)
    m.sphere("Pelo", fur, 0.4, pos=(0, 1.08, -0.56), scale=(1.05, 0.95, 0.95), segments=10, rings=6)
    for s in (-1, 1):
        m.cylinder("Pelo", fur, 0.34, 0.15, radius2=0.01, pos=(s * 0.21, 1.5, -0.52), rot=(0, 0, s * -16), segments=4)
        m.cylinder("Orelha", pink, 0.22, 0.09, radius2=0.01, pos=(s * 0.215, 1.46, -0.58), rot=(0, 0, s * -16), segments=4)
        m.sphere("Olho", green, 0.095, pos=(s * 0.16, 1.16, -0.88), segments=6, rings=4)
        m.sphere("Olho", INK, 0.07, pos=(s * 0.165, 1.17, -0.95), scale=(0.35, 1.0, 0.5), segments=5, rings=3)
    m.sphere("Focinho", WHITE, 0.17, pos=(0, 0.95, -0.88), scale=(1.3, 0.8, 0.9), segments=8, rings=5)
    m.sphere("Nariz", pink, 0.055, pos=(0, 1.03, -1.0), segments=5, rings=3)
    m.sweep("Pelo", fur, [(0, 0.72, 0.64), (0, 0.86, 0.93), (0, 1.18, 1.08), (0, 1.48, 1.0), (0, 1.62, 0.82)], 0.08,
            segments=5)
    m.pivot()
    return m


def build():
    return [pombo(), caranguejo(), cachorro(), gato()]


if __name__ == "__main__":
    lp.run(build)
