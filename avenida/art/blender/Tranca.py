"""
Trancas: os pistões que fecham a porta da frente das lojas grandes do Deserto em diante (builder/doorlock.py; quem anima é a tela,
StarterPlayerScripts/LockFX; quem manda é o servidor, Game/Hacker). Uma gambiarra por loja:
  TrancaPosto        dois amortecedores gigantes de mola vermelha saindo de pneus, com os pneus pintados de branco dos lados
  TrancaEletronicos  três pilhas gigantes, uma remendada com fita, e as réguas de tomada com fio para todo lado
  TrancaJoalheria    quatro pistões de ouro com uma pedra enorme na ponta, entre colunas de mármore
O frame é o da loja: a origem no meio da soleira, no chão; -Z é a rua, a face da parede em z = 0. Cada pistão é o rótulo P<k> (desce inteiro) e
a luz dele, L<k> (vermelha trancada, amarela com alguém mexendo, verde no chão: a tela troca a cor). O resto não se mexe.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Tranca"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))

import lowpoly as lp  # noqa: E402
import doorlock  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, METAL, NEON, WHITE  # noqa: E402
from Esteiras import soft, star  # noqa: E402

c = lp.rgb
VIEW = (0.42, 0.22, -1.5)
LIMIT = 6400  # como desenhado; o que vai para o jogo é mais leve (hidden e simplify). São três no mapa inteiro
RED_LIGHT = c(255, 62, 56)
Z = -doorlock.OUT  # o meio dos pistões e da moldura, para a rua
HEAD = doorlock.HEAD  # (de baixo, de cima) da viga
SPRING, YELLOW, TIRE, PAINT = c(232, 52, 48), c(255, 200, 44), c(44, 44, 52), c(246, 242, 232)


def model(shop):
    m = lp.Model(f"Tranca{shop}", limit=LIMIT, view=VIEW)
    xs = doorlock.LOCKS[shop]["x"]
    for k in range(1, len(xs) + 1):
        m.separate(f"P{k}")
        m.separate(f"L{k}")
    return m, list(enumerate(xs, 1))


def tire(m, x, y, z, r, h, color, hole=0.52, segments=12):
    """Um pneu deitado, gordo e de ombro redondo; `y` é o fundo dele."""
    a = 0.24 * h
    m.lathe("PneuBranco" if color == PAINT else "Pneu", color,
            [(0.86 * r, 0.0), (r, a), (r, h - a), (0.86 * r, h), (hole * r, 0.88 * h)], pos=(x, y, z), segments=segments)


def spring(m, label, color, x, z, r, y0, y1, turns, wire, steps=9):
    n = turns * steps
    points = [(x + r * math.sin(2 * math.pi * k / steps), y0 + (y1 - y0) * k / n, z + r * math.cos(2 * math.pi * k / steps)) for k in range(n + 1)]
    m.tube(label, color, points, wire, segments=5, cap_rings=1)


def posto():
    m, pistons = model("Posto")
    for k, x in pistons:
        # o pneu enterrado de onde o amortecedor sai, com o buraco escuro
        m.lathe("PneuBranco", PAINT, [(1.28, 0.02), (1.95, 0.02), (1.9, 0.26), (1.62, 0.4), (1.3, 0.3)], pos=(x, 0, Z), segments=16)
        m.cylinder("Buraco", INK, 0.06, 1.34, pos=(x, 0.05, Z), segments=12)
        p = f"P{k}"
        m.cylinder(p, CHROME, 6.6, 0.42, pos=(x, 3.3, Z), segments=12, **METAL)
        m.lathe(p, YELLOW, [(0.0, 0.0), (0.74, 0.0), (0.74, 3.0), (0.62, 3.2), (0.0, 3.2)], pos=(x, 0, Z), segments=16)
        spring(m, p, SPRING, x, Z, 0.98, 0.62, 6.3, 5, 0.19)
        # o prato de cima, a borracha e a coroa da luz
        m.lathe(p, YELLOW, [(0.0, 0.0), (1.0, 0.0), (1.24, 0.18), (1.24, 0.5), (0.9, 0.72), (0.0, 0.72)], pos=(x, 6.3, Z), segments=20)
        m.lathe(p, INK, [(0.0, 0.0), (0.86, 0.0), (0.86, 0.26), (0.72, 0.38), (0.0, 0.38)], pos=(x, 6.98, Z), segments=18)
        m.dome(f"L{k}", RED_LIGHT, 0.66, 0.56, pos=(x, 7.34, Z), segments=16, rings=3, **NEON)
    # os lados: quatro pneus empilhados (branco, preto, branco, preto) e o cano amarelo até a viga
    for s in (-1, 1):
        x = s * 9.45
        for j in range(4):
            tire(m, x + 0.06 * (-1) ** j, 1.5 * j, Z - 0.12, 1.2, 1.5, PAINT if j % 2 == 0 else TIRE)
        m.cylinder("Cano", YELLOW, 6.4, 0.5, pos=(x, 9.0, Z), segments=12)
        m.torus("Aro", INK, 0.52, 0.12, pos=(x, 9.0, Z), segments=10, tube_segments=3)
        m.sphere("Cano", YELLOW, 0.72, pos=(x, 12.5, Z), segments=12, rings=7)
    # a viga: um cano grosso amarelo com as faixas pretas de gambiarra
    y = (HEAD[0] + HEAD[1]) / 2
    m.cylinder("Cano", YELLOW, 18.9, 0.46, pos=(0, y, Z), axis="X", segments=12)
    for x in (-7.4, -6.2, -5.0, 5.0, 6.2, 7.4):
        m.cylinder("Faixa", INK, 0.62, 0.485, pos=(x, y, Z), axis="X", segments=12)
    m.pivot()
    return m


def bolt():
    return [(0.1, 1.0), (-0.56, -0.12), (-0.08, -0.06), (-0.2, -1.0), (0.56, 0.2), (0.06, 0.14), (0.42, 1.0)]


def eletronicos():
    m, pistons = model("Eletronicos")
    body, cream = c(255, 122, 46), c(255, 240, 206)
    silver = c(212, 218, 230)
    for k, x in pistons:
        m.lathe("Soquete", c(58, 60, 78), [(1.42, 0.02), (1.95, 0.02), (1.88, 0.26), (1.5, 0.34)], pos=(x, 0, Z), segments=16)
        m.torus("Anel", c(46, 230, 214), 1.62, 0.09, pos=(x, 0.31, Z), segments=16, tube_segments=3, **NEON)
        m.cylinder("Buraco", INK, 0.06, 1.48, pos=(x, 0.05, Z), segments=12)
        p = f"P{k}"
        m.lathe(p, body, [(0.0, 0.0), (1.3, 0.0), (1.3, 6.1), (1.18, 6.3), (0.0, 6.3)], pos=(x, 0, Z), segments=22)
        m.cylinder(p, cream, 2.5, 1.325, pos=(x, 3.3, Z), segments=22)
        m.lathe(p, silver, [(0.0, 0.0), (1.2, 0.0), (1.2, 0.2), (0.95, 0.42), (0.0, 0.42)], pos=(x, 6.28, Z), segments=20, **METAL)
        # o raio na faixa e o sinal de mais, virados para a rua
        m.prism(p, INK, [(0.9 * a, 0.98 * b) for a, b in bolt()], 0.2, pos=(x, 3.3, Z - 1.27), rot=(0, 0, -6), plane="XY")
        for size in ((0.72, 0.2, 0.2), (0.2, 0.72, 0.2)):
            m.box(p, cream, size, pos=(x, 5.35, Z - 1.26))
        # a lâmpada é o polo da pilha: alta o bastante para a luz verde ficar à vista com a pilha no chão
        m.lathe(f"L{k}", RED_LIGHT, [(0.0, 0.0), (0.64, 0.0), (0.64, 0.56), (0.52, 0.86), (0.28, 1.0), (0.0, 1.03)], pos=(x, 6.69, Z), segments=16, **NEON)
        if k == 2:  # a do meio está remendada com fita isolante
            for y, turn in ((1.35, 5), (1.62, -7)):
                m.cylinder(p, c(36, 36, 44), 0.34, 1.35, pos=(x, y, Z), rot=(0, 0, turn), segments=22)
            soft(m, p, c(36, 36, 44), (0.5, 0.9, 0.12), (x + 0.5, 1.2, Z - 1.28), 0.08, rot=(0, 0, 14), plane="XY", bevel=0.04, segments=1, steps=2)
    frame, plate = c(70, 62, 112), c(246, 246, 250)
    y = (HEAD[0] + HEAD[1]) / 2
    colors = [c(255, 92, 120), c(60, 200, 255), c(255, 206, 54), c(110, 224, 110)]
    for s in (-1, 1):
        x = s * 9.05
        soft(m, "Moldura", frame, (1.5, 12.2, 1.3), (x, 6.1, Z), 0.42, plane="XY", bevel=0.2, segments=1)
        # a régua de tomada, com um plugue de cada cor
        soft(m, "Regua", plate, (0.98, 6.0, 0.34), (x, 6.6, Z - 0.72), 0.4, plane="XY", bevel=0.12, segments=1, steps=2)
        for j in range(4):
            yy, col = 8.85 - 1.5 * j, colors[(j + (0 if s < 0 else 2)) % 4]
            m.cylinder("Tomada", c(196, 200, 212), 0.08, 0.4, pos=(x, yy, Z - 0.92), axis="Z", segments=8)
            if (j, s) == (3, 1):  # uma tomada sobrando
                for d in (-0.13, 0.13):
                    m.cylinder("Furo", INK, 0.06, 0.06, pos=(x + d, yy, Z - 0.97), axis="Z", segments=8)
                continue
            m.sphere(f"Plugue{j}", col, 0.34, pos=(x, yy, Z - 1.08), scale=(1, 1, 0.9), segments=8, rings=4)
            out = s * (0.62 + 0.13 * j)
            m.tube(f"Fio{j}", col, [(x, yy, Z - 1.36), (x - out * 0.5, yy + 0.1, Z - 1.56), (x - out, yy + 0.7, Z - 1.2), (x - out * 0.9, 11.4, Z - 0.86 + 0.06 * j), (x - out * 0.7, 12.5, Z - 0.7 + 0.1 * j)],
                   0.1, segments=5, cap_rings=1)
    soft(m, "Moldura", frame, (19.6, HEAD[1] - HEAD[0], 1.4), (0, y, Z), 0.42, plane="XY", bevel=0.2, segments=1)
    # os fios que atravessam a viga, cada um com a sua barriga
    for j, (col, drop, z) in enumerate(((colors[0], 0.95, -0.78), (colors[1], 0.6, -0.92), (colors[2], 0.3, -0.76))):
        pts = [(x, 12.62 - drop * (1 - (x / 8.3) ** 2) - 0.1 * j, Z + z) for x in (-8.3, -5.6, -2.8, 0, 2.8, 5.6, 8.3)]
        m.tube(f"Fio{j}", col, pts, 0.1, segments=5, cap_rings=1)
    # o benjamim no meio, lotado
    soft(m, "Regua", plate, (1.5, 1.0, 0.7), (0, 12.6, Z - 0.9), 0.24, plane="XY", bevel=0.14, segments=1, steps=2)
    for d, col in ((-0.95, colors[3]), (0.95, colors[0])):
        m.sphere("PlugueB" if d < 0 else "Plugue0", col, 0.33, pos=(d, 12.6, Z - 0.9), segments=8, rings=4)
    m.pivot()
    return m


def joalheria():
    m, pistons = model("Joalheria")
    marble, vein = c(250, 248, 244), c(226, 222, 232)
    for k, x in pistons:
        m.lathe("Soquete", marble, [(1.0, 0.02), (1.55, 0.02), (1.48, 0.26), (1.1, 0.34)], pos=(x, 0, Z), segments=14)
        m.torus("Ouro", GOLD, 1.16, 0.09, pos=(x, 0.32, Z), segments=14, tube_segments=3, **METAL)
        m.cylinder("Buraco", INK, 0.06, 1.08, pos=(x, 0.05, Z), segments=10)
        p = f"P{k}"
        # o corpo torneado: o anel de baixo, a barriga, o anel do meio e a taça que segura a pedra
        m.lathe(p, GOLD, [(0.0, 0.0), (0.74, 0.0), (0.74, 0.9), (0.94, 1.02), (0.94, 1.3), (0.74, 1.42), (0.7, 3.0), (0.74, 4.5), (0.94, 4.62), (0.94, 4.9),
                          (0.7, 5.02), (0.62, 5.7), (0.98, 6.45), (1.02, 6.75), (0.8, 6.86), (0.0, 6.7)], pos=(x, 0, Z), segments=12, **METAL)
        for y in (1.16, 4.76):
            m.torus(p, GOLD_DARK, 0.95, 0.07, pos=(x, y, Z), segments=12, tube_segments=3, **METAL)
        for j in range(4):
            a = math.pi / 4 + math.pi / 2 * j
            m.capsule(p, GOLD, 0.95, 0.1, pos=(x + 0.86 * math.cos(a), 7.05, Z + 0.86 * math.sin(a)), rot=(14 * math.sin(a), 0, -14 * math.cos(a)), segments=5, rings=1, **METAL)
        r = 0.86
        m.lathe(f"L{k}", RED_LIGHT, [(0.0, -1.1 * r), (r, 0.0), (0.94 * r, 0.14 * r), (0.55 * r, 0.52 * r), (0.0, 0.52 * r)], pos=(x, 7.62, Z), segments=8, **NEON)
    y = (HEAD[0] + HEAD[1]) / 2
    for s in (-1, 1):
        x = s * 8.78
        soft(m, "Marmore", marble, (0.94, 12.1, 1.3), (x, 6.05, Z), 0.24, plane="XY", bevel=0.16, segments=1, steps=2)
        for yy, h in ((0.42, 0.84), (11.5, 0.5)):
            soft(m, "Ouro", GOLD, (1.02, h, 1.46), (x, yy, Z), 0.18, plane="XY", bevel=0.12, segments=1, steps=2, **METAL)
        for yy in (3.2, 6.1, 9.0):  # as pedrinhas da coluna
            m.lathe("Pedrinha", c(126, 226, 255), [(0.0, 0.0), (0.27, 0.0), (0.16, 0.16), (0.0, 0.16)], pos=(x, yy, Z - 0.64), rot=(-90, 0, 0), segments=6, **NEON)
            m.cylinder("Ouro", GOLD, 0.12, 0.37, pos=(x, yy, Z - 0.65), axis="Z", segments=10, **METAL)
    soft(m, "Marmore", marble, (18.5, HEAD[1] - HEAD[0], 1.4), (0, y, Z), 0.3, plane="XY", bevel=0.16, segments=1, steps=2)
    soft(m, "Ouro", GOLD, (18.6, 0.24, 1.52), (0, HEAD[0] + 0.2, Z), 0.1, plane="XY", bevel=0.08, segments=1, steps=2, **METAL)
    # a estrela da casa, entre dois ramos de bolinhas
    m.cylinder("Fundo", c(40, 90, 50), 0.3, 0.72, pos=(0, y, Z - 0.68), axis="Z", segments=16)
    m.prism("Ouro", GOLD, star(0.56, 0.5), 0.24, pos=(0, y, Z - 0.84), plane="XY", bevel=0.05, **METAL)
    for s in (-1, 1):
        for j in range(3):
            m.dome("Ouro", GOLD, 0.2 - 0.03 * j, 0.16 - 0.02 * j, pos=(s * (1.1 + 0.5 * j), y, Z - 0.68), rot=(-90, 0, 0), segments=7, rings=2, **METAL)
    m.pivot()
    return m


def build():
    return [posto(), eletronicos(), joalheria()]


if __name__ == "__main__":
    lp.run(build)
