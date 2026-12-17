"""Bichinhos (fase 3, Task 35; spec A.9 item 3): o pombo da praça, o caranguejo da Praia e o cachorro e o gato que andam com
os pedestres. Só a tela de cada jogador põe (StarterPlayerScripts/Critters): nada colide, entra em consulta ou dispara toque.

Estilo (Task 35b, pedido do dono: "estão muito quadradão"): bichinho de desenho animado, gordinho e REDONDO: corpo e cabeça
de esferas com gomos que bastem (sombra lisa), pernas de cápsula (pontas redondas, sem tampa chata), rabos e patas de tubo de
ponta redonda, olhos grandes de cúpula com pupila e brilho, cabeça grande e corpo pequeno nos bichos dos pedestres, cores
chapadas e fortes (as mesmas da Task 35). Cada um com até lp.CRITTER_TRIS (1.500) triângulos, gastos no que o jogador vê (o
contorno e a cara): olho, pupila, nariz e pezinho são cúpulas (a metade de trás, enterrada, não existe) e a barriga do
caranguejo é chata. A frente para −Z, o pé no chão (y = 0) e a peça Pivot na origem, no meio do bicho (a tela põe a Pivot no
ponto do chão onde ele está):
  Pombo       1,4 de altura: corpo de ovo cinza-lavanda, peito verde-água, cabeça redonda, bico amarelo e pezinhos rosa; as
              asas (AsaE à esquerda, −X, e AsaD à direita, +X), gotas com a ponta escura, são peças só delas (Model.spin: o
              models.json grava a dobradiça), que a tela gira em volta do eixo Z da dobradiça para bater as asas no voo
              (Config.Critters.Pigeons.Hinge = o ponto da AsaD)
  Caranguejo  1 de altura (os olhos no talo) e 2 de largura (as patas): casco vermelho de cúpula, sorriso, duas garras
              redondas na frente (a palma e os dois dedos) e três patas gordinhas de cada lado; anda de lado (no eixo X dele)
  Cachorro    2 de altura: caramelo de perninha curta, focinho branco com a língua de fora, olho escuro brilhante, orelhas
              caídas, coleira vermelha com a plaquinha e o rabo gordinho para cima; a meia largura (as orelhas) até 0,587, a do
              lado do dono (CritterRules.PetSpot)
  Gato        1,7 de altura (o rabo): laranja de bochecha branca e boquinha em "w", listras na testa, orelhas em ponta
              redonda com o rosa dentro, olho verde de pupila em pé e o rabo enrolado para cima

Rodar: python3 avenida/art/blender/build_all.py Bichinhos"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

VIEW = (1.0, 0.6, -1.3)  # a prévia: da frente, de lado e um pouco de cima

WHITE = lp.rgb(252, 250, 244)
INK = lp.rgb(28, 28, 36)

# a dobradiça da asa direita do pombo (a esquerda é o espelho em X); o eixo do bater de asas é o Z
PIGEON_HINGE = (0.3, 0.86, 0.05)


def axes(axis):
    """Os eixos (X, Y, Z) de uma forma deitada com o +Y para `axis` e o +Z de lado, para baixo (a pupila em pé estica no Z)."""
    y = Vector(axis).normalized()
    up = Vector((0, 1, 0)) if abs(y.y) < 0.95 else Vector((0, 0, -1))
    x = up.cross(y).normalized()
    return x, y, x.cross(y)


def aim(axis):
    """O giro (graus, ordem X, Y, Z, como o lp.place) que leva o +Y de uma forma (cúpula, cápsula) para `axis` (veja axes)."""
    return tuple(math.degrees(a) for a in Matrix(axes(axis)).transposed().to_euler("XYZ"))


def on_ball(center, half, direction, out=0.0):
    """O ponto da casca do elipsoide (centro e meios-eixos) na direção `direction` a partir do centro, `out` para fora dela, e a
    normal da casca ali."""
    d = Vector(direction).normalized()
    k = 1 / math.sqrt(sum((d[i] / half[i]) ** 2 for i in range(3)))
    p = Vector(center) + d * k
    n = Vector([(p[i] - center[i]) / half[i] ** 2 for i in range(3)]).normalized()
    return tuple(p + n * out), n


def front_z(balls, x, y, out=0.0):
    """O z da frente (o menor) dos elipsoides `balls` [(centro, meios-eixos)] no ponto (x, y), `out` para fora: onde desenhar
    uma boca ou um sorriso na cara."""
    zs = []
    for c, h in balls:
        q = 1 - ((x - c[0]) / h[0]) ** 2 - ((y - c[1]) / h[1]) ** 2
        if q > 0:
            zs.append(c[2] - h[2] * math.sqrt(q))
    return min(zs) - out


def stick(m, label, color, radius, center, half, direction, height=None, scale=(1, 1, 1), segments=12, rings=2):
    """Uma cúpula (nariz, pezinho) grudada na casca do elipsoide (centro, meios-eixos) na direção `direction`: a base afunda o
    que a casca cai na borda dela (sem fresta) e o topo fica `height` (padrão: radius) para fora."""
    sink = radius * radius / (2 * min(half)) + 0.004
    base, n = on_ball(center, half, direction, -sink)
    m.dome(label, color, radius, (radius if height is None else height) + sink, pos=base, rot=aim(n), scale=scale,
           segments=segments, rings=rings)


def eye(m, label, ball, pupil, center, half, direction, r, look, height=None, oval=1.0, pupil_r=0.6, tall=1.0, glint=WHITE,
        segments=16, rings=2):
    """Olho de desenho, de cúpulas (a parte de trás, enterrada na cabeça, não existe), na cabeça de elipsoide (centro e
    meios-eixos), na direção `direction`: a bola (cor `ball`, raio r, `height` para fora; oval a estica em pé), a pupila (cor
    `pupil`, raio pupil_r * r; tall a estica em pé; None: o olho todo escuro do cachorro) na bola, para o lado do olhar `look`,
    e o brilhinho (cor `glint`) no alto, de um lado. A bola é rasa (2 anéis bastam) e gasta os triângulos na borda (segments),
    que é o que aparece."""
    h = r if height is None else height
    sink = r * r / (2 * min(half)) + 0.006
    base, n = on_ball(center, half, direction, -sink)
    ax = axes(n)
    m.dome(label, ball, r, h + sink, pos=base, rot=aim(n), scale=(1, 1, oval), segments=segments, rings=rings)
    semi = (r, h + sink, r * oval)  # a bola no frame dela (a base no meio)

    def surface(d):
        """O ponto da bola na direção d a partir da base e a normal dela ali (no mundo)."""
        dl = [d.dot(a) for a in ax]
        k = 1 / math.sqrt(sum((dl[i] / semi[i]) ** 2 for i in range(3)))
        nl = [dl[i] * k / semi[i] ** 2 for i in range(3)]
        return Vector(base) + d * k, (ax[0] * nl[0] + ax[1] * nl[1] + ax[2] * nl[2]).normalized()

    o = (Vector(look).normalized() + n).normalized()
    p, pn = surface(o)
    lift = 0.0
    if pupil is not None:
        pr = pupil_r * r
        ps = pr * pr / (2 * min(r, h)) + 0.003
        m.dome(label, pupil, pr, ps + 0.2 * pr, pos=tuple(p - pn * ps), rot=aim(pn), scale=(1, 1, tall), segments=14, rings=1)
        lift = 0.16 * pr
    side, _, down = axes(pn)
    g, gn = surface((o - down * 0.5 + side * 0.32).normalized())
    m.sphere(label, glint, 0.19 * r, pos=tuple(g + gn * lift), segments=6, rings=3)


def pombo():
    m = lp.Model("Pombo", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    body = lp.rgb(158, 166, 200)
    head = lp.rgb(118, 126, 176)
    neck = lp.rgb(70, 196, 170)
    wing = lp.rgb(186, 194, 224)
    tail = lp.rgb(96, 104, 150)
    beak = lp.rgb(255, 200, 60)
    foot = lp.rgb(255, 124, 150)
    for s in (-1, 1):  # perninhas rosa e o pezinho redondo no chão
        m.capsule("Pe", foot, 0.2, 0.045, pos=(s * 0.12, 0.2, 0.08), segments=6, rings=1)
        m.dome("Pe", foot, 0.1, 0.075, pos=(s * 0.125, 0.0, 0.03), scale=(0.9, 1.0, 1.3), segments=10, rings=2)
    # o corpo de ovo, o peito verde-água e a cabeça redonda (grande)
    m.sphere("Corpo", body, 0.47, pos=(0, 0.66, 0.1), rot=(-8, 0, 0), scale=(0.9, 0.86, 1.2), segments=14, rings=8)
    m.sphere("Pescoco", neck, 0.29, pos=(0, 0.93, -0.25), scale=(1.0, 1.05, 0.95), segments=10, rings=6)
    hc, hh = (0, 1.15, -0.4), (0.31, 0.31, 0.31)
    m.sphere("Cabeca", head, 0.31, pos=hc, segments=14, rings=8)
    m.capsule("Bico", beak, 0.1, 0.07, radius2=0.035, pos=(0, 1.1, -0.72), rot=(-100, 0, 0), segments=8, rings=2)
    for s in (-1, 1):
        eye(m, "Olho", WHITE, INK, hc, hh, (s * 0.55, 0.3, -0.8), 0.105, (s * 0.2, 0.05, -1), height=0.085, segments=18)
    # o rabo em leque, para trás e um pouco para cima
    m.sphere("Rabo", tail, 0.3, pos=(0, 0.68, 0.7), rot=(-22, 0, 0), scale=(0.75, 0.22, 1.0), segments=10, rings=5)
    # as asas fechadas do lado do corpo, peças só delas (a tela bate as asas em volta da dobradiça, no eixo Z): gota
    # achatada (torno), redonda na frente (o ombro, perto da dobradiça) e afinando para trás, por cima do rabo, com a ponta
    # (as penas compridas) na cor escura do rabo
    front = [(0.25 * math.sin(a), -0.1 - 0.32 * math.cos(a)) for a in (0, math.pi / 8, math.pi / 4, 3 * math.pi / 8,
                                                                         math.pi / 2)] + [(0.245, 0.02), (0.21, 0.16)]
    tip = [(0.21, 0.16), (0.14, 0.32), (0.07, 0.44), (0, 0.5)]
    hx, hy, hz = PIGEON_HINGE
    for label, s in (("AsaE", -1), ("AsaD", 1)):
        m.spin(label, (s * hx, hy, hz), (0, 0, 1))
        for color, profile in ((wing, front), (tail, tip)):
            m.lathe(label, color, profile, pos=(s * 0.39, 0.68, 0.22), rot=(96, 0, s * 10), scale=(0.42, 1.0, 1.0),
                    segments=12)
    m.pivot()
    return m


def caranguejo():
    m = lp.Model("Caranguejo", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    shell = lp.rgb(240, 84, 54)
    claw = lp.rgb(255, 112, 72)
    leg = lp.rgb(214, 66, 44)
    # o casco: cúpula larga (torno), a barriga chata embaixo (ninguém vê)
    profile = [(0, 0.2), (0.36, 0.2), (0.5, 0.25), (0.56, 0.33), (0.54, 0.43), (0.46, 0.53), (0.32, 0.61), (0.16, 0.65),
               (0, 0.66)]
    m.lathe("Casco", shell, profile, pos=(0, 0, 0.05), scale=(1.25, 1.0, 0.95), segments=16)
    # o sorriso, na frente do casco
    shell_ball = ((0, 0.38, 0.05), (0.69, 0.3, 0.525))  # o elipsoide que acompanha a frente do casco
    smile = [(x, y, front_z([shell_ball], x, y, 0.004)) for x, y in ((-0.13, 0.385), (-0.05, 0.345), (0.05, 0.345),
                                                                     (0.13, 0.385))]
    m.tube("Olho", INK, smile, 0.022, segments=5, cap_rings=1)
    for s in (-1, 1):
        # olhos no talo: a bola branca inteira (aparece de todo lado), a pupila de cúpula e o brilho
        m.capsule("Talo", shell, 0.24, 0.05, pos=(s * 0.17, 0.69, -0.28), rot=(0, 0, s * -8), segments=6, rings=1)
        ec, er = (s * 0.19, 0.9, -0.31), 0.13
        m.sphere("Olho", WHITE, er, pos=ec, segments=12, rings=6)
        look = Vector((s * 0.3, 0.08, -1)).normalized()
        pr = 0.62 * er
        ps = pr * pr / (2 * er) + 0.003
        m.dome("Olho", INK, pr, ps + 0.2 * pr, pos=tuple(Vector(ec) + look * (er - ps)), rot=aim(look), segments=14,
               rings=1)
        side, _, down = axes(look)
        g = (look - down * 0.5 + side * 0.32).normalized()
        m.sphere("Olho", WHITE, 0.19 * er, pos=tuple(Vector(ec) + g * (er + 0.16 * pr)), segments=6, rings=3)
        # garra: o braço, a palma redonda e os dois dedos em V, abertos para a frente
        m.tube("Garra", claw, [(s * 0.6, 0.34, -0.22), (s * 0.82, 0.42, -0.42), (s * 0.8, 0.46, -0.6)], [0.085, 0.08, 0.075],
               segments=6, cap_rings=1)
        m.sphere("Garra", claw, 0.23, pos=(s * 0.78, 0.48, -0.74), scale=(0.9, 0.82, 1.05), segments=10, rings=7)
        # os dedos: tubos gordos que afinam até a ponta, o de cima maior, curvados um para o outro
        m.tube("Garra", claw, [(s * 0.76, 0.54, -0.8), (s * 0.73, 0.62, -0.97), (s * 0.69, 0.57, -1.09)], [0.11, 0.085, 0.045],
               segments=8, cap_rings=1)
        m.tube("Garra", claw, [(s * 0.8, 0.42, -0.82), (s * 0.79, 0.37, -0.98), (s * 0.75, 0.42, -1.06)], [0.085, 0.065, 0.035],
               segments=8, cap_rings=1)
        # três patas de cada lado, gordinhas: saem do casco, sobem até o joelho e descem até a ponta redonda no chão,
        # abertas em leque (a da frente para a frente, a de trás para trás)
        for z, dz in ((-0.08, -0.16), (0.12, 0.04), (0.32, 0.22)):
            m.tube("Pata", leg, [(s * 0.5, 0.3, z), (s * 0.8, 0.5, z + 0.4 * dz), (s * 0.98, 0.32, z + 0.8 * dz),
                                 (s * 1.03, 0.05, z + dz)], [0.085, 0.075, 0.06, 0.04], segments=6, cap_rings=1)
    m.pivot()
    return m


def cachorro():
    m = lp.Model("Cachorro", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    fur = lp.rgb(214, 146, 74)
    ear = lp.rgb(132, 84, 48)
    collar = lp.rgb(232, 50, 64)
    tongue = lp.rgb(255, 124, 150)
    tag = lp.rgb(255, 210, 60)
    # perninhas curtas e grossas, a pata redonda no chão (o bicho gordinho)
    for x in (-0.22, 0.22):
        for z in (-0.3, 0.42):
            m.capsule("Pelo", fur, 0.3, 0.15, radius2=0.13, pos=(x, 0.3, z), segments=10, rings=2)
    m.sphere("Pelo", fur, 0.46, pos=(0, 0.78, 0.1), scale=(0.88, 0.8, 1.15), segments=12, rings=7)
    hc, hh = (0, 1.45, -0.5), (0.45, 0.5, 0.48)  # a cabeça grande
    m.sphere("Pelo", fur, 0.5, pos=hc, scale=(0.9, 1.0, 0.96), segments=14, rings=9)
    mc, mh = (0, 1.3, -0.92), (0.31, 0.221, 0.27)  # o focinho branco
    m.sphere("Focinho", WHITE, 0.27, pos=mc, scale=(1.15, 0.82, 1.0), segments=14, rings=6)
    stick(m, "Nariz", INK, 0.1, mc, mh, (0, 0.62, -0.75), height=0.075, scale=(1.3, 1.0, 0.9))
    m.sphere("Lingua", tongue, 0.09, pos=(0, 1.12, -1.08), rot=(30, 0, 0), scale=(1.0, 0.45, 1.2), segments=8, rings=3)
    for s in (-1, 1):
        # o olho todo escuro (oval, em pé) com o brilho
        eye(m, "Nariz", INK, None, hc, hh, (s * 0.42, 0.32, -1), 0.085, (s * 0.2, 0.1, -1), height=0.06, oval=1.25)
        m.sphere("Orelha", ear, 0.28, pos=(s * 0.47, 1.47, -0.42), rot=(8, 0, s * 12), scale=(0.2, 1.0, 0.6), segments=6,
                 rings=7)
    # o rabo gordinho para cima, de ponta redonda
    m.tube("Pelo", fur, [(0, 0.95, 0.5), (0, 1.15, 0.72), (0, 1.4, 0.8), (0, 1.58, 0.74)], [0.13, 0.12, 0.1, 0.085],
           segments=6, cap_rings=2)
    m.torus("Coleira", collar, 0.33, 0.06, pos=(0, 1.08, -0.38), rot=(-40, 0, 0), segments=12, tube_segments=4)
    m.sphere("Plaquinha", tag, 0.07, pos=(0, 0.88, -0.66), scale=(1.0, 1.0, 0.5), rot=(-40, 0, 0), segments=6, rings=4)
    m.pivot()
    return m


def gato():
    m = lp.Model("Gato", limit=lp.CRITTER_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    fur = lp.rgb(248, 150, 58)
    stripe = lp.rgb(214, 104, 30)
    pink = lp.rgb(255, 150, 172)
    green = lp.rgb(120, 214, 84)
    for x in (-0.16, 0.16):
        for z in (-0.2, 0.42):
            m.capsule("Pelo", fur, 0.2, 0.11, radius2=0.095, pos=(x, 0.21, z), segments=10, rings=2)
    m.sphere("Pelo", fur, 0.42, pos=(0, 0.6, 0.12), scale=(0.8, 0.78, 1.18), segments=10, rings=5)
    hc, hh = (0, 1.06, -0.48), (0.486, 0.423, 0.432)  # a cabeça grande, mais larga que alta
    m.sphere("Pelo", fur, 0.45, pos=hc, scale=(1.08, 0.94, 0.96), segments=14, rings=9)
    for s in (-1, 1):
        # orelhas em ponta redonda, abertas para fora, com o rosa dentro
        m.capsule("Pelo", fur, 0.24, 0.16, radius2=0.035, pos=(s * 0.28, 1.45, -0.5), rot=(0, 0, s * -22), segments=8,
                  rings=2)
        m.capsule("Orelha", pink, 0.17, 0.11, radius2=0.03, pos=(s * 0.285, 1.44, -0.6), rot=(0, 0, s * -22),
                  scale=(1.0, 1.0, 0.45), segments=6, rings=1)
    cheeks = []
    for s in (-1, 1):
        # as bochechas brancas (antes do olho: a peça branca é o Focinho)
        c, h = (s * 0.095, 0.89, -0.85), (0.161, 0.119, 0.126)
        m.sphere("Focinho", WHITE, 0.14, pos=c, scale=(1.15, 0.85, 0.9), segments=8, rings=5)
        cheeks.append((c, h))
        eye(m, "Olho", green, INK, hc, hh, (s * 0.42, 0.14, -1), 0.13, (s * 0.15, 0.05, -1), height=0.09, pupil_r=0.5,
            tall=1.55)
    # o nariz rosa em cima das bochechas, para a frente e um pouco para cima (cúpula numa bola de 0,1 entre elas)
    stick(m, "Orelha", pink, 0.05, (0, 0.92, -0.89), (0.1, 0.1, 0.1), (0, 0.6, -0.8), height=0.04, scale=(1.3, 1.0, 0.8),
          segments=8)
    # a boquinha em "w" embaixo do nariz
    mouth = [(x, y, front_z(cheeks, x, y, 0.004)) for x, y in ((-0.075, 0.905), (-0.038, 0.872), (0.0, 0.9),
                                                               (0.038, 0.872), (0.075, 0.905))]
    m.tube("Olho", INK, mouth, 0.014, segments=4, cap_rings=1)
    # as três listras da testa, mais escuras, deitadas na cabeça (a do meio mais comprida), afinando nas pontas
    for x0, x1, top in ((-0.13, -0.2, 0.72), (0.0, 0.0, 0.9), (0.13, 0.2, 0.72)):
        dirs = [(x0, 0.52, -0.85), ((x0 + x1) / 2, (0.52 + top) / 2, -0.7), (x1, top, -0.45)]
        m.tube("Listra", stripe, [on_ball(hc, hh, d, -0.012)[0] for d in dirs], [0.03, 0.04, 0.036], segments=5,
               cap_rings=1)
    m.tube("Pelo", fur, [(0, 0.62, 0.55), (0, 0.74, 0.84), (0, 1.02, 1.0), (0, 1.34, 0.98), (0, 1.55, 0.84), (0, 1.6, 0.66)],
           0.09, segments=6, cap_rings=2)
    m.pivot()
    return m


def build():
    return [pombo(), caranguejo(), cachorro(), gato()]


if __name__ == "__main__":
    lp.run(build)
