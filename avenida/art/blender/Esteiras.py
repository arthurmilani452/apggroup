"""
Esteiras: as 15 esteiras de velocidade, uma nova a cada 5 ou 6 níveis (Config.Treadmill.Stages; o PlotBuilder troca a da base quando o nível
chega lá). Cada uma tem o corpo inteiro próprio, para se reconhecer de longe só pela silhueta:
  Esteira1  Velha      um monte de tralha: caixotes, pneus e a TV de antena
  Esteira2  Academia   o halter gigante deitado na frente e o braço forte em cima
  Esteira3  Turbo      um carro de fórmula: bico, asas e rodas abertas
  Esteira4  Tubarao    o tubarão de boca aberta; a lona sai da boca e a cabeça morde
  Esteira5  Neon       a caixa de som gigante com alça e o equalizador dos lados
  Esteira6  Viatura    a caminhonete da polícia: corre-se na caçamba, olhando a cabine
  Esteira7  Pirata     o navio com a vela da caveira e os canhões
  Esteira8  Robo       o robô que segura a lona com as duas mãos
  Esteira9  Cofre      o cofre do banco com a porta redonda, escadas de barra de ouro e a moeda
  Esteira10 Ovni       o disco voador levando a vaquinha
  Esteira11 Ouro       o trono do rei, com a coroa em cima
  Esteira12 Diamante   o anel de diamante em pé, com as pedras coloridas dos lados
  Esteira13 Vulcao     o vulcão bravo, com olhos, e os degraus de pedra com lava
  Esteira14 Foguete    o foguete de pé na base de lançamento
  Esteira15 Dragao     o dragão de asas abertas em cima do tesouro
Todas no frame da âncora Treadmill. Em todas ficam no mesmo lugar só a lona (a lona em blocos, Belt, colide por baixo), a beirada dela
(as luzes do nível, que a tela de cada jogador põe) e a tela (a placa ScreenBoard, na frente de uma chapa lisa em x = FACE).
As peças que o jogo mexe têm o nome em MOVES (TreadmillFX); a Gira gira em volta do ponto que o models.json grava (spin_axes), o
mesmo do Config.FX.Treadmill.Move.Axis.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Esteiras"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, MAT, METAL, NEON, RED, WHITE, layout, rbox  # noqa: E402

import bases  # noqa: E402

GLASS = dict(material="Glass")
LONA = lp.rgb(40, 42, 52)
BOLT = [(0.12, 0.7), (0.52, 0.7), (0.18, 0.12), (0.5, 0.12), (-0.3, -0.8), (-0.04, -0.14), (-0.38, -0.14)]
VIEW = (1.25, 0.8, 1.0)
MOVES = ("Sobe", "PiscaA", "PiscaB", "Fogo")  # sobe e desce, pisca alternado, só aparece correndo (a Gira é o spin)
FACE = -4.7  # a frente da chapa da tela: a placa ScreenBoard fica logo antes dela
c = lp.rgb


def shape_soft(bm, w, h, depth, r, bevel, plane, steps, segments):
    """O bloco fofo: camadas do mesmo contorno de cantos redondos, cada uma mais para dentro perto das duas faces."""
    def outline(inset):
        a, b, q = w - inset, h - inset, max(r - inset, 0.02)
        return lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], q, steps)

    arc = [math.pi / 2 * k / segments for k in range(segments + 1)]
    layers = [(bevel * (1 - math.sin(t)), -depth / 2 + bevel * (1 - math.cos(t))) for t in arc]
    layers += [(inset, -at) for inset, at in layers[::-1]]
    to3 = {"XY": lambda u, v, t: (u, v, t), "ZY": lambda u, v, t: (t, v, u), "XZ": lambda u, v, t: (u, t, v)}[plane]
    rings = [[bm.verts.new(to3(u, v, t)) for u, v in outline(inset)] for inset, t in layers]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def soft(m, label, color, size, pos, r, rot=(0, 0, 0), bevel=0.12, plane="XY", steps=3, segments=2, material=""):
    """Bloco de cantos redondos: o contorno no plano pedido com raio `r` e a beirada arredondada."""
    axes = {"XY": (0, 1, 2), "ZY": (2, 1, 0), "XZ": (0, 2, 1)}[plane]
    w, h, depth = size[axes[0]] / 2, size[axes[1]] / 2, size[axes[2]]
    r = min(r, w * 0.96, h * 0.96)
    m.add(label, color, shape_soft, lp.place(pos, rot), material, w=w, h=h, depth=depth, r=r, bevel=min(bevel, depth * 0.45, r * 0.95),
          plane=plane, steps=steps, segments=segments)


def star(r, inner=0.5, points=5):
    return [((r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / points), (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / points))
            for i in range(2 * points)][::-1]


def crystal(m, label, color, r, length, pos, rot=(0, 0, 0), sides=6, **mat):
    """Uma pedra comprida de ponta: estreita no pé, larga no alto e a ponta curta."""
    m.lathe(label, color, [(0.0, 0.0), (r * 0.72, 0.0), (r, length * 0.68), (0.0, length)], pos=pos, rot=rot, segments=sides, **mat)


def gem(m, label, color, r, pos, sides=8, rot=(0, 0, 0), **mat):
    """O brilhante: a mesa em cima, a cintura e a ponta para baixo. `pos` é o meio da cintura."""
    m.lathe(label, color, [(0.0, -1.12 * r), (r, 0.0), (0.92 * r, 0.12 * r), (0.56 * r, 0.44 * r), (0.0, 0.44 * r)], pos=pos, rot=rot, segments=sides, **mat)


class Esteira:
    """O que não muda de uma para a outra: o tapete, a lona com o rolo de trás e a chapa da tela."""

    def __init__(self, n, frame, lona, rolo, mat=MAT, spin=None, metal=False):
        T = layout()["look"]["Treadmill"]
        belt = T["Belt"]
        self.x0, self.x1, self.half, self.top = belt["X0"], belt["X1"], belt["Half"], belt["Top"]
        self.y = T["SignPoint"][1]  # o meio da tela
        m = self.m = lp.Model(f"Esteira{n}", limit=bases.ESTEIRA_TRIS, view=VIEW)
        m.far, m.keep = bases.LONGE_TRIS, {"Olho", "OlhoCaveira", "OlhoET", "Dente", "Lona", "Corpo", "Cabeca"}
        for label in MOVES:
            m.separate(label)
        if spin is not None:
            m.spin("Gira", (spin, 0, 0), (0, 1, 0))
        look = METAL if metal else {}
        x0, x1, half, top = self.x0 - 0.5, self.x1, self.half, self.top
        w, d = (x1 - x0 + 1.4) / 2, half + 1.9
        m.prism("Tapete", mat, lp.rounded_outline([(-w, -d), (w, -d), (w, d), (-w, d)], 1.2, 4), 0.07, pos=((x1 + x0) / 2 + 0.2, -0.035, 0), plane="XZ")
        rbox(m, "Corpo", frame, (x1 - x0, 0.72, 2 * half + 0.2), ((x0 + x1) / 2, 0.36, 0), **look)
        rbox(m, "Lona", lona, (x1 - x0 - 0.1, 0.12, 2 * half - 0.1), ((x0 + x1) / 2, top - 0.05, 0))
        m.cylinder("Rolo", rolo, 2 * half + 0.1, 0.44, pos=(x1, 0.42, 0), axis="Z", segments=12, **look)

    def tela(self, back, trim, w=5.1, h=2.6, r=0.5, **mat):
        """A chapa escura atrás da placa da tela e a moldura gorda em volta."""
        soft(self.m, "Moldura", trim, (0.5, h + 0.5, w + 0.5), (FACE - 0.36, self.y, 0), r + 0.2, plane="ZY", bevel=0.18, **mat)
        soft(self.m, "Tela", back, (0.4, h, w), (FACE - 0.2, self.y, 0), r, plane="ZY", bevel=0.06, segments=1)

    def done(self):
        self.m.pivot()
        return self.m


def velha():
    wood, plank, dark, tape, tv, card = c(178, 116, 64), c(228, 174, 108), c(120, 76, 46), c(236, 236, 240), c(122, 158, 120), c(214, 164, 108)
    e = Esteira(1, dark, c(74, 70, 70), c(150, 92, 58), mat=c(120, 100, 86))
    m = e.m

    def crate(x, y, z, w, h, d, turn=0.0, color=wood, edge=plank):
        rbox(m, "Caixote", color, (w * 0.94, h * 0.94, d * 0.94), (x, y + h / 2, z), rot=(0, turn, 0))
        a = math.radians(turn)
        for sy in (0.12, 0.88):
            soft(m, "Ripa", edge, (w, h * 0.2, d), (x, y + h * sy, z), 0.08, rot=(0, turn, 0), plane="XZ", bevel=0.06, segments=1, steps=1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                ux, uz = sx * (w / 2 - 0.12), sz * (d / 2 - 0.12)
                rbox(m, "Ripa", edge, (0.28, h * 0.9, 0.28), (x + ux * math.cos(a) + uz * math.sin(a), y + h / 2, z - ux * math.sin(a) + uz * math.cos(a)), rot=(0, turn, 0))

    crate(-6.2, 0, 0, 2.6, 2.5, 6.0)
    crate(-6.15, 2.5, -0.5, 2.3, 1.9, 4.3, turn=5, color=c(150, 96, 56))
    m.torus("Pneu", INK, 0.72, 0.36, pos=(-6.1, 2.86, 2.35), segments=14, tube_segments=6)
    m.torus("Pneu", c(58, 60, 72), 0.7, 0.34, pos=(-6.0, 3.5, 2.42), rot=(0, 0, 5), segments=14, tube_segments=6)
    # a TV de tubo
    soft(m, "TV", tv, (2.3, 3.0, 6.0), (-5.95, e.y + 0.02, 0), 0.7, plane="ZY", bevel=0.35)
    soft(m, "Tubo", c(92, 124, 96), (0.9, 2.0, 3.6), (-7.35, e.y, 0), 0.6, plane="ZY", bevel=0.3)
    soft(m, "Tela", c(44, 52, 48), (0.16, 2.3, 4.7), (FACE - 0.08, e.y, 0), 0.5, plane="ZY", bevel=0.05, segments=1)
    for y, color in ((0.7, RED), (0.05, GOLD)):
        m.cylinder("Botao", color, 0.3, 0.24, pos=(FACE - 0.08, e.y + y, 2.68), axis="X", segments=10)
    for a in (35, -35):
        rbox(m, "Fita", tape, (0.1, 1.9, 0.42), (-7.84, e.y, 0.3), rot=(a, 0, 0))
    m.dome("Antena", INK, 0.6, 0.5, pos=(-5.9, 7.25, 0), segments=10)
    for s, top in ((-1, 10.6), (1, 9.7)):
        m.tube("Haste", c(210, 214, 224), [(-5.9, 7.6, s * 0.2), (-5.9, 8.4, s * 0.8), (-5.8, top, s * 2.4)], 0.1, segments=6, **METAL)
        m.sphere("PiscaA" if s < 0 else "PiscaB", c(255, 70, 60), 0.42, pos=(-5.8, top + 0.1, s * 2.45), segments=10, rings=8, **NEON)
    # os lados: caixotes de um, pneus e caixa de papelão do outro
    crate(-3.3, 0, -3.5, 1.9, 2.3, 1.9, turn=-4)
    crate(-1.2, 0, -3.5, 1.7, 1.6, 1.7, turn=7, color=c(150, 96, 56))
    for k, (x, y, r) in enumerate(((-3.3, 0.38, 1.0), (-3.25, 1.06, 0.96), (-3.35, 1.74, 0.98))):
        m.torus("Pneu", (INK, c(58, 60, 72), INK)[k], r - 0.32, 0.36, pos=(x, y, 3.6), segments=16, tube_segments=6)
    soft(m, "Papelao", card, (2.0, 1.5, 1.7), (-0.9, 0.75, 3.55), 0.08, rot=(0, -8, 0), bevel=0.06, segments=1, steps=1)
    rbox(m, "Fita", tape, (2.03, 0.05, 0.4), (-0.9, 1.51, 3.55), rot=(0, -8, 0))
    for s in (-1, 1):
        soft(m, "Tabua", plank, (5.6, 0.85, 0.5), (2.7, 0.55, s * 2.85), 0.12, rot=(0, 0, -2.5 * s), bevel=0.1, segments=1, steps=2)
        soft(m, "Tabua", wood, (4.4, 0.5, 0.42), (3.0, 1.2, s * 2.86), 0.1, rot=(0, 0, 4 * s), bevel=0.08, segments=1, steps=2)
        for x in (1.3, 4.6):
            m.sphere("Prego", INK, 0.14, pos=(x, 1.2, s * 3.1), segments=6, rings=4)
    m.cylinder("Balde", c(120, 170, 210), 1.1, 0.5, pos=(3.4, 0.55, 3.9), radius2=0.66, segments=12, **METAL)
    m.torus("Aro", c(200, 214, 226), 0.64, 0.08, pos=(3.4, 1.1, 3.9), segments=12, tube_segments=4, **METAL)
    return e.done()


def academia():
    red, ink, steel, skin = c(244, 44, 52), c(46, 50, 66), c(220, 228, 238), c(255, 200, 74)
    e = Esteira(2, c(64, 70, 90), c(42, 48, 72), red)
    m = e.m
    # o halter gigante deitado na frente
    x, y = -6.0, 3.0
    m.cylinder("Barra", CHROME, 12.0, 0.36, pos=(x, y, 0), axis="Z", segments=12, **METAL)
    for s in (-1, 1):
        for z, r, w, color in ((3.45, 3.0, 0.85, red), (4.25, 2.5, 0.65, ink), (4.85, 1.95, 0.5, c(40, 130, 255)), (5.3, 1.35, 0.42, GOLD)):
            m.cylinder("Anilha", color, w, r, pos=(x, y, s * z), axis="Z", segments=22, bevel=0.2)
        m.torus("Friso", WHITE, 2.35, 0.13, pos=(x, y, s * 3.0), rot=(90, 0, 0), segments=22, tube_segments=4)
        m.cylinder("Trava", CHROME, 0.5, 0.62, pos=(x, y, s * 5.72), axis="Z", segments=10, bevel=0.1, **METAL)
    # o motor vermelho e a tela em cima da barra
    soft(m, "Motor", red, (2.4, 4.0, 4.6), (-5.95, 2.4, 0), 0.8, plane="ZY", bevel=0.4)
    m.prism("Raio", GOLD, [(q * 1.7, v * 1.7) for q, v in BOLT], 0.2, pos=(-7.2, 2.5, 0), rot=(0, -90, 0), plane="XY")
    e.tela(ink, steel, **METAL)
    soft(m, "Costas", red, (0.5, 2.5, 4.9), (-5.45, e.y, 0), 0.6, plane="ZY", bevel=0.2)
    m.prism("Estrela", GOLD, star(1.0), 0.16, pos=(-5.75, e.y, 0), rot=(0, 90, 0), plane="XY")
    # o braço forte, que sobe e desce
    ax = -5.3
    m.capsule("Sobe", skin, 3.9, 0.82, pos=(ax, 8.35, -0.35), rot=(90, 0, 0), segments=12, rings=3)
    m.sphere("Sobe", skin, 1.18, pos=(ax, 9.0, -0.2), scale=(0.95, 0.95, 1.05), segments=14, rings=9)
    m.capsule("Sobe", skin, 3.0, 0.7, pos=(ax, 9.7, 1.45), rot=(-9, 0, 0), segments=12, rings=3)
    m.cylinder("Sobe", red, 0.6, 0.8, pos=(ax, 10.45, 1.32), rot=(-9, 0, 0), segments=14, bevel=0.14)
    soft(m, "Sobe", skin, (1.7, 1.45, 1.75), (ax, 11.45, 1.12), 0.6, plane="ZY", bevel=0.5)
    for k in range(4):
        m.capsule("Sobe", c(255, 214, 110), 0.85, 0.24, pos=(ax + 0.72, 11.95 - 0.36 * k, 1.05), rot=(90, 0, 0), segments=7, rings=2)
    m.cylinder("Sobe", red, 0.9, 0.95, pos=(ax, 8.35, -2.0), axis="Z", segments=14, bevel=0.16)
    # os lados: o banco vermelho com as anilhas de pé, da maior para a menor, e o kettlebell na ponta
    for s in (-1, 1):
        soft(m, "Trilho", ink, (8.6, 0.9, 1.1), (0.3, 0.5, s * 3.1), 0.36, bevel=0.2)
        soft(m, "Couro", red, (8.2, 0.34, 1.2), (0.3, 1.02, s * 3.1), 0.16, plane="XY", bevel=0.14, segments=1)
        for px, r, color in ((-2.9, 1.25, c(40, 130, 255)), (-1.95, 1.05, GOLD), (-1.1, 0.88, c(70, 210, 110)), (-0.35, 0.72, WHITE)):
            m.cylinder("Anilha", color, 0.42, r, pos=(px, 1.12 + r * 0.92, s * 3.1), axis="X", segments=16, bevel=0.12)
            m.cylinder("Furo", steel, 0.5, r * 0.3, pos=(px, 1.12 + r * 0.92, s * 3.1), axis="X", segments=8, **METAL)
        m.sphere("Kettlebell", ink, 0.82, pos=(3.4, 1.85, s * 3.1), scale=(1, 0.92, 1), segments=12, rings=8)
        m.torus("Alca", red, 0.5, 0.17, pos=(3.4, 2.72, s * 3.1), rot=(90, 0, 0), segments=12, tube_segments=6)
    return e.done()


def turbo():
    blue, orange, navy, yellow = c(24, 106, 255), c(255, 96, 32), c(22, 30, 78), c(255, 214, 50)
    e = Esteira(3, navy, c(36, 44, 74), orange)
    m = e.m
    # o bico comprido, com a listra e o número
    m.lathe("Bico", blue, [(0.0, 0.0), (1.35, 0.0), (1.42, 1.2), (1.05, 3.4), (0.62, 5.6), (0.36, 6.5), (0.0, 6.75)], pos=(-4.8, 1.45, 0), rot=(0, 0, 90), scale=(0.95, 1, 1.5), segments=16)
    m.lathe("Listra", WHITE, [(0.0, 0.0), (1.4, 0.0), (1.47, 1.2), (1.1, 3.4), (0.67, 5.6), (0.4, 6.45), (0.0, 6.5)], pos=(-4.8, 1.47, 0), rot=(0, 0, 90), scale=(0.95, 1, 0.42), segments=12)
    soft(m, "AsaFrente", orange, (1.7, 0.28, 7.6), (-10.9, 0.62, 0), 0.4, plane="XZ", bevel=0.1)
    soft(m, "AsaFrente", yellow, (0.8, 0.22, 7.2), (-10.3, 1.0, 0), 0.2, rot=(0, 0, 12), plane="XZ", bevel=0.08)
    for s in (-1, 1):
        soft(m, "Placa", blue, (2.2, 1.3, 0.26), (-10.8, 0.95, s * 3.8), 0.35, bevel=0.1)
        # as rodas abertas, com o eixo
        for x, r, w in ((-8.3, 1.45, 1.2), (3.5, 1.55, 1.4)):
            z = s * (3.55 if x < 0 else 3.75)
            m.cylinder("Pneu", INK, w, r, pos=(x, r - 0.06, z), axis="Z", segments=20, bevel=0.28)
            m.cylinder("Aro", yellow, w + 0.08, r * 0.6, pos=(x, r - 0.06, z), axis="Z", segments=14)
            m.cylinder("Calota", navy, w + 0.16, r * 0.4, pos=(x, r - 0.06, z), axis="Z", segments=10)
            m.sphere("Porca", CHROME, 0.26, pos=(x, r - 0.06, z + s * (w / 2 + 0.08)), segments=8, rings=5, **METAL)
        m.tube("Braco", CHROME, [(-8.3, 1.4, s * 3.0), (-7.4, 1.5, s * 1.3)], 0.13, segments=6, **METAL)
        m.tube("Braco", CHROME, [(-8.3, 1.4, s * 3.0), (-9.0, 1.4, s * 1.1)], 0.13, segments=6, **METAL)
        # a lateral com a entrada de ar e o escapamento
        soft(m, "Lateral", blue, (6.0, 1.9, 1.5), (-1.9, 0.98, s * 3.2), 0.7, bevel=0.42)
        soft(m, "Entrada", INK, (0.2, 1.1, 1.0), (-4.86, 1.05, s * 3.2), 0.3, plane="ZY", bevel=0.05, segments=1)
        soft(m, "Faixa", WHITE, (4.4, 0.42, 0.12), (-1.8, 1.0, s * 3.94), 0.2, bevel=0.03, segments=1)
        m.capsule("Cano", CHROME, 3.4, 0.34, pos=(3.4, 2.75 - 0.35, s * 2.75), rot=(0, 0, 92), segments=10, rings=1, **METAL)
        m.cylinder("Boca", INK, 0.2, 0.3, pos=(5.14, 2.42, s * 2.75), axis="X", segments=10)
        m.lathe("Fogo", c(255, 140, 30), [(0.0, 0.0), (0.42, 0.05), (0.5, 0.6), (0.28, 1.5), (0.0, 2.3)], pos=(5.2, 2.42, s * 2.75), rot=(0, 0, -90), segments=9, **NEON)
        soft(m, "Suporte", navy, (1.2, 2.2, 0.4), (3.4, 1.4, s * 2.72), 0.2, bevel=0.1, segments=1)
    # a cabine com a tela, o capacete do piloto e a tomada de ar
    soft(m, "Cabine", blue, (2.4, 5.0, 5.7), (-5.95, 4.4, 0), 1.2, plane="ZY", bevel=0.7)
    e.tela(navy, WHITE, w=4.9, h=2.4)
    soft(m, "Numero", WHITE, (0.16, 2.2, 2.2), (-7.18, 5.1, 0), 1.05, plane="ZY", bevel=0.04, segments=1, steps=6)
    m.text("Um", orange, "1", 2.0, 0.16, pos=(-7.3, 5.1, 0), rot=(0, -90, 0))
    m.sphere("Capacete", WHITE, 1.4, pos=(-6.7, 7.75, 0), scale=(1.05, 1, 0.98), segments=18, rings=11)
    m.lathe("Viseira", INK, [(1.36, -0.42), (1.47, -0.36), (1.5, 0.1), (1.42, 0.5), (1.3, 0.54)], pos=(-6.86, 7.85, 0), segments=18)
    m.torus("FrisoCapacete", orange, 1.42, 0.13, pos=(-6.7, 7.75, 0), rot=(90, 0, 0), scale=(1.05, 1, 1), segments=20, tube_segments=5)
    m.cylinder("GolaCapacete", orange, 0.5, 1.12, pos=(-6.65, 6.72, 0), segments=16, bevel=0.14)
    # o aerofólio de trás, bem alto
    for s in (-1, 1):
        soft(m, "Pilar", navy, (1.1, 2.6, 0.34), (-5.3, 8.0, s * 2.1), 0.2, rot=(0, 0, -8), bevel=0.1, segments=1)
        soft(m, "Aleta", blue, (3.0, 2.3, 0.36), (-5.0, 9.4, s * 4.0), 0.6, bevel=0.14)
        m.prism("Estrela", yellow, star(0.75), 0.1, pos=(-5.0, 9.4, s * 4.22), plane="XY")
    soft(m, "Aerofolio", orange, (2.2, 0.5, 7.8), (-5.0, 9.2, 0), 0.24, rot=(0, 0, -12), bevel=0.14)
    soft(m, "Aerofolio", yellow, (0.8, 0.32, 7.7), (-5.9, 9.85, 0), 0.14, rot=(0, 0, -24), bevel=0.1)
    return e.done()


def tubarao():
    skin, deep, belly, gum, mouth = c(52, 146, 232), c(26, 96, 184), c(236, 246, 255), c(255, 92, 122), c(96, 16, 44)
    e = Esteira(4, deep, c(226, 74, 108), c(255, 120, 146), mat=c(60, 176, 226))
    m = e.m
    # o corpo inteiro, do pescoço ao rabo, e a goela
    prof = [(0.0, 0.0), (3.85, 0.0), (4.1, 1.2), (3.7, 3.2), (2.5, 5.6), (1.2, 7.6), (0.55, 8.8), (0.0, 9.0)]
    m.lathe("Corpo", skin, prof, pos=(-4.95, 4.2, 0), rot=(0, 0, 90), scale=(1.0, 1, 1.05), segments=20)
    m.lathe("Barriga", belly, [(r * 0.985, t) for r, t in prof], pos=(-4.93, 3.75, 0), rot=(0, 0, 90), scale=(0.97, 1, 0.95), segments=18)
    m.cylinder("Goela", mouth, 0.2, 3.5, pos=(-4.86, 4.15, 0), axis="X", segments=22)
    soft(m, "Tela", c(48, 8, 26), (0.2, 2.5, 5.0), (FACE - 0.1, e.y, 0), 0.6, plane="ZY", bevel=0.05, segments=1)
    # a cabeça de cima, que morde: o focinho, a gengiva, os dentes e os olhos sobem e descem juntos
    m.dome("Sobe", skin, 4.2, 3.0, pos=(-6.6, 7.35, 0), scale=(1.14, 1, 1.0), segments=20, rings=5)
    m.cylinder("Sobe", gum, 0.3, 4.05, pos=(-6.6, 7.3, 0), segments=20)
    for k in range(9):
        a = math.radians(-72 + 18 * k)
        px, pz = -6.6 + 4.3 * math.cos(a), 3.75 * math.sin(a)
        size = 0.62 if abs(k - 4) < 3 else 0.9
        m.lathe("Sobe", WHITE, [(0.0, -size), (0.42, 0.12), (0.0, 0.12)], pos=(px, 7.15, pz), segments=7)
    for s in (-1, 1):
        m.sphere("Sobe", WHITE, 0.98, pos=(-3.95, 8.95, s * 2.0), segments=14, rings=9)
        m.sphere("Sobe", INK, 0.55, pos=(-3.18, 8.95, s * 1.86), scale=(0.7, 1.1, 1), segments=10, rings=7)
        m.sphere("Sobe", WHITE, 0.17, pos=(-2.84, 9.24, s * 1.66), segments=6, rings=5)
        m.dome("Sobe", deep, 1.12, 0.86, pos=(-3.98, 9.05, s * 2.02), rot=(s * 24, 0, -24), segments=14, rings=3)
        m.sphere("Sobe", INK, 0.17, pos=(-2.15, 8.35, s * 0.62), segments=6, rings=4)
        # as guelras, as nadadeiras de lado
        for k in range(3):
            soft(m, "Guelra", deep, (0.3, 2.0 - 0.3 * k, 0.4), (-6.3 - 0.75 * k, 4.6, s * (4.18 - 0.12 * k)), 0.14, bevel=0.08, segments=1, steps=2)
        soft(m, "Nadadeira", deep, (2.2, 0.55, 3.6), (-7.9, 2.0, s * 4.7), 0.9, rot=(s * 24, s * 24, 0), plane="XZ", bevel=0.24)
        # a mandíbula de baixo: a beirada branca que desce em volta da lona, com os dentes para cima
        soft(m, "Queixo", skin, (10.2, 1.5, 1.5), (0.5, 0.72, s * 3.2), 0.7, bevel=0.42)
        soft(m, "Gengiva", gum, (9.6, 0.4, 1.0), (0.4, 1.46, s * 3.0), 0.2, bevel=0.16, segments=1)
        for k in range(8):
            h = 1.35 - 0.09 * k
            m.lathe("Dente", WHITE, [(0.0, 0.0), (0.46, 0.0), (0.34, h * 0.45), (0.0, h)], pos=(-3.7 + 1.16 * k, 1.5, s * 3.0), segments=7)
    # a barbatana, o rabo
    m.prism("Barbatana", deep, lp.rounded_outline([(-10.2, 7.0), (-6.2, 9.4), (-9.6, 13.0)], 0.4, 3), 0.6, plane="XY", bevel=0.16)
    m.prism("Rabo", deep, lp.rounded_outline([(-13.0, 3.6), (-12.8, 4.9), (-14.9, 8.4), (-15.1, 5.2), (-14.9, 1.6)], 0.3, 3), 0.6, plane="XY", bevel=0.16)
    return e.done()


def neon():
    purple, pink, cyan, dark, sun, lime = c(112, 44, 232), c(255, 44, 172), c(36, 236, 255), c(36, 22, 74), c(255, 226, 60), c(140, 255, 70)
    e = Esteira(5, dark, c(44, 26, 92), pink, mat=c(50, 34, 100), spin=-5.95)
    m = e.m
    # a caixa de som gigante
    soft(m, "Caixa", purple, (2.5, 6.9, 11.2), (-5.98, 3.75, 0), 1.0, plane="ZY", bevel=0.5)
    soft(m, "Frente", dark, (0.2, 6.0, 10.3), (FACE - 0.06, 3.75, 0), 0.7, plane="ZY", bevel=0.06, segments=1)
    soft(m, "Costas", dark, (0.2, 6.0, 10.3), (-7.24, 3.75, 0), 0.7, plane="ZY", bevel=0.06, segments=1)
    m.loop("Neon", pink, [(FACE, 3.75 + v, u) for u, v in lp.rounded_outline([(-4.95, -2.8), (4.95, -2.8), (4.95, 2.8), (-4.95, 2.8)], 0.7, 4)], 0.13, segments=5, **NEON)

    def speaker(x, y, z, r, color, label):
        d = 1 if x > -6 else -1
        for q, w, tone, mat in ((r, 0.36, INK, {}), (r * 0.86, 0.46, color, NEON), (r * 0.7, 0.56, c(58, 44, 92), {}), (r * 0.3, 0.8, c(214, 204, 240), {})):
            m.cylinder(label if mat else "Som", tone, w, q, pos=(x + d * 0.04, y, z), axis="X", segments=20, **mat)

    for s in (-1, 1):
        speaker(FACE, 2.6, s * 3.85, 1.35, cyan if s > 0 else pink, "PiscaA" if s > 0 else "PiscaB")
        speaker(FACE, 5.5, s * 3.85, 0.95, sun, "PiscaB" if s > 0 else "PiscaA")
        speaker(-7.3, 3.7, s * 3.0, 2.2, pink if s > 0 else cyan, "PiscaA" if s > 0 else "PiscaB")
    soft(m, "Fita", c(230, 222, 250), (0.2, 1.3, 2.4), (-7.34, 5.7, 0), 0.24, plane="ZY", bevel=0.05, segments=1)
    for s in (-1, 1):
        m.cylinder("Carretel", dark, 0.3, 0.36, pos=(-7.4, 5.7, s * 0.6), axis="X", segments=10)
    # a alça, a antena e os botões
    m.tube("Alca", pink, [(-5.95, 7.0, -4.2), (-5.95, 8.0, -4.0), (-5.95, 8.75, -3.2), (-5.95, 8.95, 0), (-5.95, 8.75, 3.2), (-5.95, 8.0, 4.0), (-5.95, 7.0, 4.2)], 0.36, segments=8)
    for k, color in enumerate((lime, sun, pink, cyan)):
        soft(m, "Tecla", color, (0.8, 0.5, 0.8), (-5.95, 7.35, -1.5 + k), 0.2, bevel=0.14, segments=1, steps=2, **NEON)
    m.prism("Gira", sun, star(1.7), 0.55, pos=(-5.95, 11.2, 0), rot=(0, 90, 0), plane="XY", bevel=0.14, **NEON)
    m.capsule("Gira", CHROME, 1.0, 0.2, pos=(-5.95, 9.5, 0), segments=8, rings=1, **METAL)
    # o equalizador dos lados: colunas que descem em degraus e piscam
    for s in (-1, 1):
        soft(m, "Trilho", purple, (9.6, 0.9, 1.5), (0.5, 0.45, s * 3.3), 0.4, bevel=0.24)
        for k, (hh, color) in enumerate(((3.9, pink), (3.0, cyan), (3.4, sun), (2.3, lime), (2.7, pink), (1.6, cyan), (1.9, sun), (0.9, lime))):
            soft(m, "PiscaA" if k % 2 == 0 else "PiscaB", color, (0.8, hh, 0.9), (-3.65 + 1.12 * k, 0.8 + hh / 2, s * 3.3), 0.24, bevel=0.16, segments=1, steps=2, **NEON)
    return e.done()


def viatura():
    navy, blue, white, glass = c(26, 56, 176), c(56, 130, 255), c(248, 250, 255), c(40, 60, 96)
    e = Esteira(6, c(44, 50, 70), c(46, 54, 84), GOLD)
    m = e.m
    # a frente da caminhonete: o capô, a grade, os faróis, o para-choque com a barra
    soft(m, "Capo", white, (4.8, 2.4, 7.0), (-9.3, 2.35, 0), 0.8, plane="ZY", bevel=0.55)
    soft(m, "FaixaCapo", navy, (3.6, 0.14, 2.4), (-9.3, 3.56, 0), 0.3, plane="XZ", bevel=0.05, segments=1)
    m.prism("Estrela", GOLD, star(1.0), 0.16, pos=(-9.3, 3.66, 0), rot=(90, 90, 0), plane="XY", **METAL)
    soft(m, "Grade", INK, (0.24, 1.1, 3.6), (-11.72, 2.4, 0), 0.4, plane="ZY", bevel=0.06, segments=1)
    for k in range(5):
        rbox(m, "Risco", CHROME, (0.12, 0.96, 0.16), (-11.86, 2.4, -1.2 + 0.6 * k), **METAL)
    soft(m, "ParaChoque", navy, (0.9, 0.9, 7.6), (-11.7, 0.95, 0), 0.4, plane="ZY", bevel=0.3)
    m.loop("Quebra", INK, [(-12.25, 2.0 + v, u) for u, v in lp.rounded_outline([(-1.7, -1.0), (1.7, -1.0), (1.7, 1.2), (-1.7, 1.2)], 0.5, 3)], 0.16, segments=6)
    # a cabine, com vidro em volta e a tela no vidro de trás
    soft(m, "Baixo", white, (2.6, 2.6, 7.1), (-6.0, 2.3, 0), 0.7, plane="ZY", bevel=0.4)
    soft(m, "Vidros", glass, (2.7, 3.4, 6.5), (-6.15, 5.2, 0), 1.0, plane="ZY", bevel=0.55)
    soft(m, "Teto", white, (3.0, 0.7, 6.6), (-6.05, 7.05, 0), 0.32, plane="ZY", bevel=0.3)
    for s in (-1, 1):
        for x in (-7.25, -5.0):
            m.tube("Coluna", white, [(x - (0.35 if x < -6 else 0), 3.4, s * 3.15), (x, 6.95, s * 3.0)], 0.24, segments=6)
        m.sphere("Farol", c(255, 246, 190), 0.66, pos=(-11.5, 2.5, s * 2.65), scale=(0.6, 1, 1), segments=12, rings=8, **NEON)
        m.torus("AroFarol", CHROME, 0.68, 0.13, pos=(-11.6, 2.5, s * 2.65), rot=(0, 0, 90), segments=14, tube_segments=4, **METAL)
        soft(m, "Porta", navy, (2.2, 1.7, 0.2), (-6.0, 2.35, s * 3.5), 0.4, bevel=0.06, segments=1)
        m.prism("Estrela", GOLD, star(0.62), 0.14, pos=(-6.0, 2.35, s * 3.63), plane="XY", **METAL)
        soft(m, "Espelho", navy, (0.5, 0.9, 0.7), (-7.5, 4.3, s * 3.9), 0.24, bevel=0.16, segments=1)
        # as rodas grandes e a caçamba
        for x in (-9.3, 2.6):
            z = s * 3.55
            m.cylinder("Paralama", navy, 1.0, 1.66, pos=(x, 1.35, z - s * 0.12), axis="Z", segments=18, bevel=0.16)
            m.cylinder("Pneu", INK, 1.2, 1.4, pos=(x, 1.3, z), axis="Z", segments=18, bevel=0.24)
            m.cylinder("Calota", CHROME, 1.3, 0.72, pos=(x, 1.3, z), axis="Z", segments=12, **METAL)
            m.cylinder("Miolo", blue, 1.38, 0.32, pos=(x, 1.3, z), axis="Z", segments=8)
        soft(m, "Cacamba", white, (9.8, 1.9, 1.0), (0.4, 1.45, s * 3.0), 0.5, bevel=0.34)
        soft(m, "FaixaLado", blue, (4.6, 0.5, 0.12), (-1.6, 1.5, s * 3.5), 0.2, bevel=0.03, segments=1)
        m.capsule("Barra", CHROME, 8.6, 0.16, pos=(0.2, 2.75, s * 3.0), rot=(0, 0, 90), segments=7, rings=1, **METAL)
        soft(m, "Lanterna", RED, (0.24, 1.0, 0.6), (5.28, 1.5, s * 3.0), 0.22, plane="ZY", bevel=0.08, segments=1, **NEON)
        for x in (-3.6, 0.2, 4.0):
            m.cylinder("Pe", CHROME, 0.5, 0.13, pos=(x, 2.55, s * 3.0), segments=6, **METAL)
    e.tela(c(18, 26, 56), GOLD, w=4.9, h=2.3)
    # o giroflex enorme
    soft(m, "Base", INK, (1.8, 0.44, 6.0), (-6.0, 7.55, 0), 0.2, bevel=0.14, plane="ZY")
    for s, color, label in ((-1, c(255, 36, 48), "PiscaA"), (1, c(36, 110, 255), "PiscaB")):
        soft(m, label, color, (1.7, 1.7, 2.5), (-6.0, 8.55, s * 1.7), 0.72, plane="ZY", bevel=0.55, **NEON)
        m.tube("BrilhoGiro", WHITE, [(-5.22, 9.0, s * 1.0), (-5.22, 9.0, s * 1.9)], 0.1, segments=5)
    m.dome("Meio", CHROME, 0.7, 1.3, pos=(-6.0, 7.7, 0), segments=12, **METAL)
    return e.done()


def cofre():
    steel, dark, light, bill, green, pale = c(120, 142, 176), c(58, 70, 98), c(176, 194, 220), c(84, 206, 104), c(70, 240, 120), c(255, 226, 104)
    e = Esteira(9, dark, c(34, 62, 60), GOLD, spin=-7.1)
    m = e.m
    # o cofre: a caixa, as quinas de ouro, os pés e os rebites
    soft(m, "Cofre", steel, (4.6, 8.0, 8.6), (-7.05, 4.35, 0), 0.9, plane="ZY", bevel=0.5, **METAL)
    soft(m, "Cinta", GOLD, (4.72, 0.7, 8.72), (-7.05, 7.55, 0), 0.3, plane="ZY", bevel=0.2, segments=1, **METAL)
    soft(m, "Cinta", GOLD, (4.72, 0.7, 8.72), (-7.05, 1.1, 0), 0.3, plane="ZY", bevel=0.2, segments=1, **METAL)
    for s in (-1, 1):
        for x in (-8.5, -5.6):
            m.cylinder("Pe", dark, 0.5, 0.62, pos=(x, 0.25, s * 3.2), segments=10)
        soft(m, "Lado", light, (3.0, 4.2, 0.2), (-7.05, 4.3, s * 4.34), 0.5, bevel=0.06, segments=1, **METAL)
        m.text("Cifrao", GOLD, "$", 3.2, 0.26, pos=(-7.05, 4.3, s * 4.5), rot=(0, 0 if s > 0 else 180, 0), **METAL)
    # a porta redonda, do lado do caminho, com o volante e os pinos
    px = -9.4
    m.cylinder("Porta", light, 0.7, 3.1, pos=(px, 4.35, 0), axis="X", segments=28, bevel=0.2, **METAL)
    m.torus("AroPorta", GOLD, 2.95, 0.24, pos=(px - 0.2, 4.35, 0), rot=(0, 0, 90), segments=28, tube_segments=5, **METAL)
    m.cylinder("Miolo", dark, 0.5, 2.0, pos=(px - 0.35, 4.35, 0), axis="X", segments=22, bevel=0.12, **METAL)
    for k in range(8):
        a = math.pi / 4 * k
        m.sphere("Rebite", GOLD, 0.24, pos=(px - 0.42, 4.35 + 2.42 * math.sin(a), 2.42 * math.cos(a)), segments=7, rings=5, **METAL)
    m.torus("Volante", GOLD, 1.25, 0.2, pos=(px - 0.95, 4.35, 0), rot=(0, 0, 90), segments=18, tube_segments=6, **METAL)
    for a in (0, 60, 120):
        rbox(m, "Raio", GOLD, (0.22, 2.4, 0.26), (px - 0.9, 4.35, 0), rot=(a, 0, 0), **METAL)
    m.sphere("Botao", RED, 0.42, pos=(px - 1.0, 4.35, 0), segments=10, rings=7)
    e.tela(c(22, 34, 44), GOLD, w=5.0, h=2.5, **METAL)
    for i, color in enumerate((RED, GOLD, green)):
        m.sphere("Luz", color, 0.3, pos=(FACE - 0.02, 3.75, -0.9 + 0.9 * i), scale=(0.6, 1, 1), segments=8, rings=6, **NEON)
    # as escadas de barras de ouro, dos dois lados
    def ingot(x, y, z, length, color, w=0.62):
        m.prism("Barra", color, [(-w, -0.36), (w, -0.36), (w * 0.74, 0.36), (-w * 0.74, 0.36)][::1], length, pos=(x, y + 0.36, z), rot=(0, 90, 0), plane="XY", bevel=0.09, **METAL)

    for s in (-1, 1):
        for row in range(4):
            count = 4 - row
            for k in range(count):
                ingot(-3.45 + 2.3 * k, 0.05 + 0.76 * row, s * 3.05, 2.2, GOLD if (k + row) % 2 == 0 else pale)
        for k in range(3):
            ingot(-3.2 + 2.3 * k, 0.05, s * 4.3, 2.2, pale if k % 2 == 0 else GOLD)
        for x, y, g in ((-3.2, 0.82, 6), (-1.7, 0.82, -8), (-3.0, 1.32, -4)):
            soft(m, "Maco", bill, (1.4, 0.5, 1.0), (x, y + 0.25, s * 4.3), 0.1, rot=(0, g, 0), bevel=0.06, segments=1, steps=1)
            rbox(m, "Papel", c(255, 246, 214), (0.4, 0.53, 1.03), (x, y + 0.25, s * 4.3), rot=(0, g, 0))
    # a moeda gigante, que gira
    y = 11.0
    m.cylinder("Suporte", dark, 0.6, 0.9, pos=(-7.1, 8.5, 0), segments=14, bevel=0.14)
    m.cylinder("Gira", GOLD, 0.8, 2.2, pos=(-7.1, y, 0), axis="X", segments=26, bevel=0.18, **METAL)
    m.cylinder("Gira", GOLD_DARK, 0.84, 1.7, pos=(-7.1, y, 0), axis="X", segments=24, **METAL)
    for turn in (90, -90):
        m.text("Gira", c(255, 240, 140), "$", 2.8, 0.26, pos=(-7.1 + (0.48 if turn > 0 else -0.48), y, 0), rot=(0, turn, 0), **METAL)
    return e.done()


def ouro():
    gold, deep, velvet, wine, cream = c(255, 204, 40), c(224, 146, 20), c(222, 26, 66), c(150, 12, 44), c(255, 244, 214)
    e = Esteira(11, deep, c(170, 18, 54), gold, mat=c(150, 14, 46), spin=-5.8)
    m = e.m
    # o encosto do trono: alto, com a curva em cima
    back = [(-3.6, 0.0), (3.6, 0.0), (3.6, 8.2), (3.0, 9.0), (2.0, 9.3), (1.1, 10.0), (0.0, 10.7), (-1.1, 10.0), (-2.0, 9.3), (-3.0, 9.0), (-3.6, 8.2)]
    m.prism("Encosto", gold, back, 1.5, pos=(-5.75, 0, 0), rot=(0, 90, 0), plane="XY", bevel=0.24, **METAL)
    pad = [(-2.7, 7.35), (2.7, 7.35), (2.7, 8.0), (1.8, 8.6), (0.9, 9.2), (0.0, 9.75), (-0.9, 9.2), (-1.8, 8.6), (-2.7, 8.0)]
    m.prism("Almofada", velvet, pad, 0.4, pos=(-4.95, 0, 0), rot=(0, 90, 0), plane="XY", bevel=0.14)
    soft(m, "Almofada", velvet, (0.4, 3.2, 5.4), (-4.95, 2.6, 0), 0.5, plane="ZY", bevel=0.16)
    for y, z in ((8.0, -1.2), (8.0, 1.2), (8.75, 0.0), (3.3, -1.6), (3.3, 0.0), (3.3, 1.6), (2.2, -0.8), (2.2, 0.8)):
        m.sphere("Botao", gold, 0.2, pos=(-4.72, y, z), scale=(0.6, 1, 1), segments=7, rings=5, **METAL)
    e.tela(wine, cream, w=4.9, h=2.4)
    # as costas: o veludo e o sol de ouro
    soft(m, "Costas", velvet, (0.3, 7.4, 5.8), (-6.55, 4.5, 0), 0.7, plane="ZY", bevel=0.1, segments=1)
    m.prism("Sol", gold, star(2.4, inner=0.62, points=12), 0.3, pos=(-6.75, 5.2, 0), rot=(0, 90, 0), plane="XY", bevel=0.06, **METAL)
    m.sphere("Rubi", c(255, 40, 80), 1.0, pos=(-6.9, 5.2, 0), scale=(0.45, 1, 1), segments=12, rings=8)
    for s in (-1, 1):
        # as colunas do encosto, com a chama em cima
        m.cylinder("Pilar", cream, 8.0, 0.6, pos=(-5.75, 4.2, s * 4.05), segments=12)
        for y, r in ((0.35, 0.95), (0.95, 0.76), (8.1, 0.78), (8.55, 1.0)):
            m.cylinder("Capitel", gold, 0.5, r, pos=(-5.75, y, s * 4.05), segments=14, bevel=0.14, **METAL)
        m.dome("Taca", gold, 0.95, 0.7, pos=(-5.75, 9.45, s * 4.05), rot=(180, 0, 0), segments=14, **METAL)
        m.lathe("Chama", c(255, 130, 30), [(0.0, 0.0), (0.62, 0.15), (0.7, 0.6), (0.34, 1.5), (0.0, 2.3)], pos=(-5.75, 9.4, s * 4.05), segments=9, **NEON)
        m.lathe("ChamaClara", c(255, 232, 90), [(0.0, 0.0), (0.4, 0.3), (0.44, 0.6), (0.0, 1.5)], pos=(-5.5, 9.5, s * 4.05), segments=8, **NEON)
        # os braços do trono: a almofada em cima, o rolo na ponta, e a pata
        soft(m, "Braco", gold, (6.6, 0.8, 1.4), (-1.6, 2.9, s * 3.25), 0.36, plane="XY", bevel=0.24, **METAL)
        soft(m, "Couro", velvet, (5.4, 0.5, 1.2), (-2.0, 3.4, s * 3.25), 0.24, plane="XY", bevel=0.2)
        m.cylinder("Voluta", gold, 1.5, 0.95, pos=(1.9, 2.75, s * 3.25), axis="Z", segments=18, bevel=0.16, **METAL)
        m.cylinder("Olho", velvet, 1.6, 0.5, pos=(1.9, 2.75, s * 3.25), axis="Z", segments=12)
        soft(m, "Lado", cream, (6.0, 1.9, 0.9), (-1.7, 1.6, s * 3.25), 0.3, bevel=0.14, segments=1)
        for k in range(3):
            gem(m, "Joia", (c(255, 40, 80), c(40, 190, 255), c(60, 220, 120))[k], 0.55, (-3.6 + 1.9 * k, 1.6, s * 3.74), sides=8, rot=(90 * s, 0, 0))
        soft(m, "Perna", gold, (1.2, 2.2, 1.2), (1.9, 1.1, s * 3.25), 0.4, bevel=0.26, **METAL)
        soft(m, "Degrau", gold, (3.4, 0.9, 1.3), (4.0, 0.45, s * 3.1), 0.36, bevel=0.22, **METAL)
        m.sphere("Bola", gold, 0.75, pos=(4.9, 1.5, s * 3.1), segments=12, rings=8, **METAL)
    # a coroa, que gira
    x, y = -5.8, 11.7
    m.cylinder("Gira", gold, 0.95, 1.6, pos=(x, y, 0), segments=20, bevel=0.12, **METAL)
    m.cylinder("Gira", velvet, 1.05, 1.36, pos=(x, y + 0.1, 0), segments=16)
    for k in range(6):
        a = math.pi / 3 * k
        qx, qz = x + 1.45 * math.cos(a), 1.45 * math.sin(a)
        m.cylinder("Gira", gold, 1.3, 0.42, pos=(qx, y + 1.0, qz), radius2=0.08, segments=8, **METAL)
        m.sphere("Gira", WHITE, 0.3, pos=(qx, y + 1.75, qz), segments=8, rings=6)
        m.sphere("Gira", (c(255, 40, 80), c(40, 190, 255))[k % 2], 0.26, pos=(x + 1.6 * math.cos(a), y, 1.6 * math.sin(a)), segments=8, rings=6)
    return e.done()


def diamante():
    silver, shade, ice, light, box, inner = c(232, 238, 250), c(168, 184, 214), c(120, 226, 255), c(206, 248, 255), c(76, 40, 150), c(38, 20, 84)
    e = Esteira(12, box, c(58, 34, 124), silver, mat=c(98, 60, 180), spin=-5.7)
    m = e.m
    # o anel em pé: o aro grosso de prata em volta da tela, o veludo dentro
    y, r = 4.75, 4.35
    m.torus("Anel", silver, r, 0.62, pos=(-5.7, y, 0), rot=(0, 0, 90), segments=34, tube_segments=9, **METAL)
    m.torus("Friso", ice, r + 0.02, 0.26, pos=(-5.12, y, 0), rot=(0, 0, 90), segments=30, tube_segments=5, **NEON)
    m.torus("Friso", ice, r + 0.02, 0.26, pos=(-6.28, y, 0), rot=(0, 0, 90), segments=30, tube_segments=5, **NEON)
    m.cylinder("Veludo", inner, 0.7, r - 0.3, pos=(-5.6, y, 0), axis="X", segments=26)
    e.tela(c(24, 14, 58), silver, w=4.9, h=2.4, **METAL)
    m.prism("Estrela", ice, star(1.9, inner=0.3, points=4), 0.24, pos=(-6.05, y, 0), rot=(0, 90, 0), plane="XY", **NEON)
    m.prism("Estrela", ice, star(0.9, inner=0.3, points=4), 0.2, pos=(-4.95 - 0.2, 3.0, 0), rot=(0, 90, 0), plane="XY", **NEON)
    soft(m, "Estojo", box, (3.4, 1.3, 6.6), (-5.9, 0.62, 0), 0.5, plane="ZY", bevel=0.36)
    # o diamante gigante, nas garras
    dy = 11.6
    for s in (-1, 1):
        for q in (-1, 1):
            m.tube("Garra", silver, [(-5.7 + q * 0.5, y + r + 0.3, s * 0.6), (-5.7 + q * 1.1, 10.2, s * 1.3), (-5.7 + q * 1.35, 11.3, s * 1.55)], 0.2, segments=6, **METAL)
    m.lathe("Gira", ice, [(0.0, -2.5), (2.4, 0.0)], pos=(-5.7, dy, 0), segments=10)
    m.lathe("Gira", light, [(2.4, 0.0), (2.3, 0.24), (1.5, 1.05), (0.0, 1.05)], pos=(-5.7, dy, 0), segments=10)
    m.lathe("Gira", WHITE, [(1.3, 1.02), (1.1, 1.12), (0.0, 1.12)], pos=(-5.7, dy, 0), segments=10, **NEON)
    # as pedras dos lados, cada uma de uma cor, da maior para a menor
    for s in (-1, 1):
        soft(m, "Trilho", silver, (9.8, 0.9, 1.5), (0.5, 0.45, s * 3.3), 0.4, bevel=0.26, **METAL)
        for k, (color, q) in enumerate(((c(255, 46, 92), 1.2), (c(50, 214, 110), 1.05), (c(255, 176, 40), 0.92), (c(60, 120, 255), 0.8), (c(200, 80, 255), 0.7))):
            x = (-3.3, -1.15, 0.75, 2.4, 3.85)[k]
            m.cylinder("Engaste", shade, 0.6, q * 0.62, pos=(x, 1.1, s * 3.3), radius2=q * 0.8, segments=10, **METAL)
            gem(m, "Pedra", color, q, (x, 1.2 + q * 0.95, s * 3.3), sides=8)
            m.sphere("Luz", WHITE, 0.13, pos=(x + q * 0.45, 1.2 + q * 1.32, s * (3.3 + q * 0.3)), segments=6, rings=4, **NEON)
        for a, length, q in ((38, 4.6, 0.75), (62, 3.6, 0.62)):
            crystal(m, "Cristal", ice if a < 50 else light, q, length, (-6.2, 1.2, s * 3.0), rot=(s * a, 0, 0))
    return e.done()


def vulcao():
    rock, dark, ash, lava, magma, hot, ember = c(112, 62, 62), c(70, 38, 46), c(146, 88, 80), c(255, 92, 20), c(255, 112, 26), c(255, 206, 50), c(196, 30, 20)
    e = Esteira(13, dark, c(94, 26, 24), lava, mat=ember)
    m = e.m
    # a montanha, com a cratera acesa e a lava descendo dos quatro lados
    cx, scale = -9.0, (0.86, 1, 1.0)
    side = [(5.3, 0.0), (4.6, 1.6), (3.75, 4.0), (2.9, 6.6), (2.15, 9.0), (1.95, 10.2)]
    m.lathe("Vulcao", rock, side + [(1.4, 10.3), (1.25, 9.4), (0.0, 9.4)], pos=(cx, 0, 0), scale=scale, segments=14)
    m.lathe("Cratera", hot, [(1.4, 9.7), (0.7, 10.2), (0.0, 10.3)], pos=(cx, 0, 0), scale=scale, segments=12, **NEON)
    m.torus("Borda", dark, 1.75, 0.42, pos=(cx, 10.25, 0), scale=(0.9, 1, 1), segments=12, tube_segments=5)

    def flow(turn, end, width, sway=0.0):
        """Um rio de lava que desce a montanha torto, alarga na ponta e pinga."""
        pts = []
        for n, (q, y) in enumerate([z for z in side[::-1] if z[1] >= end]):
            a = math.radians(turn + sway * (-1) ** n)
            pts.append((cx + scale[0] * (q + 0.05) * math.cos(a), y, (q + 0.05) * math.sin(a)))
        pts.insert(0, (cx + 1.2 * math.cos(math.radians(turn)), 10.6, 1.35 * math.sin(math.radians(turn))))
        m.tube("Lava", magma, pts, width, segments=7)
        x, y, z = pts[-1]
        a = math.radians(turn)
        m.sphere("Lava", magma, width * 1.2, pos=(x, y, z), scale=(0.95, 1.15, 0.95), segments=9, rings=7)
        # o miolo aceso do rio, por cima dele
        out = width * 0.62
        m.tube("LavaClara", hot, [(px + out * math.cos(a), py, pz + out * math.sin(a)) for px, py, pz in pts], width * 0.5, segments=6, **NEON)
        m.sphere("LavaClara", hot, width * 0.66, pos=(x + width * 0.78 * math.cos(a), y - width * 0.1, z + width * 0.78 * math.sin(a)), scale=(0.8, 1.2, 0.8), segments=7, rings=5, **NEON)

    for turn, end, width, sway in ((60, 4.0, 0.62, 5), (-62, 1.6, 0.5, -6), (118, 1.6, 0.56, 8), (172, 4.0, 1.0, 6), (-128, 6.6, 0.8, 0), (-150, 1.6, 0.42, -7)):
        flow(turn, end, width, sway)
    # a saia de pedras com a poça de lava em volta, e as pedras claras na encosta
    m.lathe("Poca", ember, [(6.0, -0.02), (5.9, 0.1), (0.0, 0.1)], pos=(cx, 0, 0), scale=(0.84, 1, 0.96), segments=20)
    for k, (turn, q, up) in enumerate(((95, 1.25, 0), (132, 0.95, 0), (160, 1.35, 0), (196, 1.0, 0), (222, 1.3, 0), (258, 1.1, 0), (146, 0.8, 3.2), (208, 0.95, 2.6), (184, 0.6, 6.6), (110, 0.7, 5.4), (242, 0.75, 4.6))):
        a = math.radians(turn)
        d = 5.0 - 0.36 * up
        m.blob("Pedra", (ash, dark, rock)[k % 3] if up == 0 else (ash, dark)[k % 2], q, pos=(cx + scale[0] * d * math.cos(a), up + q * 0.35, d * math.sin(a)), scale=(1, 0.95, 1), subdivisions=1, lumps=0.14, seed=k * 5 + 2,
               floor=-0.02 if up == 0 else None)
    # a cara brava: a testa, os olhos acesos e a boca de pedra em volta da tela
    soft(m, "Boca", dark, (2.6, 4.0, 6.6), (-6.05, 5.4, 0), 1.1, plane="ZY", bevel=0.7, steps=2)
    e.tela(c(44, 14, 18), lava, w=4.9, h=2.4, **NEON)
    for s in (-1, 1):
        m.prism("Olho", hot, [(0.0, -0.45), (1.5, -0.1), (1.7, 0.75), (0.15, 0.1)] if s < 0 else [(0.0, -0.45), (0.15, 0.1)][::-1] + [(-1.7, 0.75), (-1.5, -0.1)][::1], 0.5,
                pos=(-5.6, 8.35, s * 0.55), rot=(0, 90, 0), plane="XY", bevel=0.08, **NEON)
        soft(m, "Sobrancelha", dark, (1.5, 0.75, 2.6), (-5.75, 9.15, s * 1.45), 0.3, rot=(-s * 24, 0, 0), plane="ZY", bevel=0.26, steps=2)
        m.blob("Pedra", ash, 1.2, pos=(-5.6, 3.0, s * 3.2), scale=(0.9, 1.1, 0.9), subdivisions=1, lumps=0.12, seed=5 + s)
        for k, (dx, dy) in enumerate(((-1.7, 0.0), (1.7, 0.0))):
            m.lathe("Presa", c(255, 236, 200), [(0.0, 0.0), (0.36, 0.0), (0.0, 1.0)], pos=(-4.75, 3.75, s * (1.0 + 1.0 * k)), segments=6)
        # os degraus de pedra com o rio de lava, e a queda na ponta
        for k, (hh, w) in enumerate(((3.2, 2.0), (2.4, 2.1), (1.7, 2.1), (1.05, 2.1))):
            x = -3.3 + 2.3 * k
            soft(m, "Degrau", (rock, dark, rock, dark)[k], (2.45, hh, 1.9), (x, hh / 2, s * 3.5), 0.42, bevel=0.3, segments=1, steps=2)
            soft(m, "Lava", magma, (2.5, 0.3, 0.9), (x, hh + 0.02, s * 3.5), 0.14, bevel=0.1, segments=1, steps=1)
            soft(m, "Lava", magma, (0.36, 0.95, 0.9), (x + 1.2, hh - 0.35, s * 3.5), 0.16, bevel=0.1, segments=1, steps=1)
            m.blob("Pedra", (ash, rock)[k % 2], 0.62, pos=(x - 0.3, 0.3, s * 4.55), subdivisions=1, lumps=0.14, seed=k * 3 + s, floor=-0.02)
        m.sphere("Poca", lava, 1.0, pos=(5.2, 0.04, s * 3.6), scale=(1, 0.16, 1), segments=12, rings=4, **NEON)
    for x, y, z, r in ((0.2, 11.9, 0.3, 0.6), (-0.6, 12.9, -0.7, 0.42), (0.5, 13.5, 0.8, 0.3), (-0.2, 12.2, 1.2, 0.34)):
        m.sphere("Sobe", lava, r, pos=(cx + x, y, z), segments=8, rings=6, **NEON)
    return e.done()


def foguete():
    white, red, navy, orange, sky, steel = c(248, 250, 255), c(244, 40, 56), c(30, 42, 110), c(255, 130, 30), c(80, 210, 255), c(150, 164, 192)
    e = Esteira(14, navy, c(30, 38, 92), red, mat=c(52, 62, 104), spin=-7.9)
    m = e.m
    x = -7.9
    # o foguete de pé: o motor, o corpo gordo, a faixa e o bico
    m.lathe("Motor", steel, [(0.0, 0.5), (1.9, 0.5), (1.45, 1.6), (1.2, 2.2), (0.0, 2.2)], pos=(x, 0, 0), segments=16, **METAL)
    m.lathe("Corpo", white, [(0.0, 2.0), (2.1, 2.0), (2.75, 3.4), (2.95, 5.6), (2.8, 8.2), (2.35, 10.4), (0.0, 10.4)], pos=(x, 0, 0), segments=20)
    m.lathe("Bico", red, [(2.42, 10.1), (2.4, 10.4), (1.85, 12.2), (1.1, 13.8), (0.35, 15.0), (0.0, 15.2)], pos=(x, 0, 0), segments=20)
    m.sphere("Ponta", GOLD, 0.42, pos=(x, 15.35, 0), segments=10, rings=8, **METAL)
    m.lathe("Faixa", red, [(2.86, 3.6), (2.98, 3.7), (3.03, 4.3), (2.95, 4.4)], pos=(x, 0, 0), segments=20)
    m.lathe("Faixa", navy, [(2.5, 9.55), (2.62, 9.6), (2.52, 10.05), (2.35, 10.1)], pos=(x, 0, 0), segments=20)
    m.lathe("Fogo", orange, [(0.0, -0.2), (1.35, 0.0), (1.2, 0.55), (0.0, 0.55)], pos=(x, 0, 0), segments=12, **NEON)
    # a janela do lado do caminho, e a janelinha em cima da tela
    for wx, wy, r in ((-2.72, 6.6, 1.25), (2.3, 8.5, 0.82)):
        m.torus("AroJanela", GOLD, r, 0.24, pos=(x + wx, wy, 0), rot=(0, 0, 90), segments=18, tube_segments=5, **METAL)
        m.sphere("Janela", sky, r * 0.98, pos=(x + wx, wy, 0), scale=(0.36, 1, 1), segments=14, rings=8, **NEON)
    # as aletas e os dois foguetes de lado, que soltam fogo
    fin = lp.rounded_outline([(2.0, 5.4), (4.5, 2.6), (4.7, 0.2), (2.0, 1.8)], 0.3, 2)
    m.prism("Aleta", red, [(-u, v) for u, v in fin][::-1], 0.6, pos=(x, 0, 0), plane="XY", bevel=0.14)
    for s in (-1, 1):
        z = s * 4.2
        m.cylinder("Reserva", white, 5.6, 1.05, pos=(x, 4.6, z), segments=14)
        m.lathe("PontaReserva", red, [(1.08, 0.0), (0.95, 0.7), (0.5, 1.7), (0.0, 2.2)], pos=(x, 7.35, z), segments=14)
        for y in (2.6, 6.4):
            m.cylinder("Cinta", navy, 0.5, 1.12, pos=(x, y, z), segments=14)
        m.cylinder("Bocal", steel, 0.9, 0.9, pos=(x, 1.4, z), radius2=0.6, segments=12, **METAL)
        m.lathe("Fogo", orange, [(0.0, 0.0), (0.66, 0.0), (0.76, 0.5), (0.6, 0.95), (0.0, 0.95)], pos=(x, 0.05, z), segments=10, **NEON)
        soft(m, "Ligacao", steel, (0.8, 0.6, 1.4), (x, 5.6, s * 3.0), 0.2, bevel=0.12, segments=1, **METAL)
        # a base de lançamento: o trilho com a faixa de perigo, em degraus, e o planeta na ponta
        for k, (hh, color) in enumerate(((2.6, white), (1.9, GOLD), (1.3, white))):
            soft(m, "Degrau", color, (2.9, hh, 1.6), (-3.0 + 2.85 * k, hh / 2, s * 3.35), 0.4, bevel=0.3, segments=2)
            soft(m, "PiscaA" if k % 2 == 0 else "PiscaB", sky if k % 2 == 0 else red, (1.9, 0.3, 0.14), (-3.0 + 2.85 * k, hh * 0.55, s * 4.15), 0.13, bevel=0.03, segments=1, steps=2, **NEON)
        for k in range(2):
            rbox(m, "Perigo", INK, (0.42, 1.94, 1.64), (-0.75 + 1.1 * k, 0.96, s * 3.35), rot=(0, 0, 0))
        m.cylinder("Haste", steel, 1.3, 0.16, pos=(4.9, 0.7, s * 3.35), segments=7, **METAL)
        m.sphere("Planeta", c(170, 90, 255) if s > 0 else c(255, 150, 60), 0.95, pos=(4.9, 2.1, s * 3.35), segments=14, rings=9)
        m.torus("AnelPlaneta", GOLD if s > 0 else sky, 1.35, 0.13, pos=(4.9, 2.1, s * 3.35), rot=(18 * s, 0, 16), scale=(1, 0.5, 1), segments=20, tube_segments=5, **NEON)
    # o painel da tela, preso no foguete
    soft(m, "Painel", navy, (1.4, 5.6, 5.8), (-5.5, 4.2, 0), 0.8, plane="ZY", bevel=0.36)
    e.tela(c(14, 20, 56), GOLD, w=4.9, h=2.4)
    for i, color in enumerate((RED, GOLD, c(70, 240, 120), sky)):
        m.sphere("Luz", color, 0.26, pos=(FACE - 0.05, 3.7, -1.2 + 0.8 * i), scale=(0.7, 1, 1), segments=8, rings=6, **NEON)
    # as estrelas que dão a volta no bico
    for k in range(4):
        a = math.pi / 2 * k + 0.4
        m.prism("Gira", c(255, 230, 80), star(0.72), 0.3, pos=(x + 3.7 * math.cos(a), 12.6 + 0.5 * (-1) ** k, 3.7 * math.sin(a)), rot=(0, 90 - math.degrees(a), 0), plane="XY", bevel=0.07, **NEON)
    return e.done()


def pirata():
    wood, plank, dark, sail, red, sea, foam = c(166, 98, 48), c(206, 138, 74), c(92, 50, 32), c(255, 246, 226), c(224, 40, 48), c(40, 150, 226), c(226, 246, 255)
    e = Esteira(7, dark, c(120, 78, 46), GOLD, mat=sea)
    m = e.m
    # o casco: a proa pontuda na frente e os costados em volta da lona
    bow = [(-4.6, -4.1), (-4.6, 4.1), (-7.4, 3.8), (-9.8, 2.6), (-11.6, 0.9), (-12.0, 0.0), (-11.6, -0.9), (-9.8, -2.6), (-7.4, -3.8)]
    m.prism("Casco", wood, bow, 3.3, pos=(0, 1.65, 0), plane="XZ", bevel=0.2)
    m.prism("Conves", plank, [(-4.7 + (x + 4.7) * 1.04, z * 1.06) for x, z in bow], 0.5, pos=(0, 3.4, 0), plane="XZ", bevel=0.14)
    m.prism("Faixa", red, [(min(-4.9, -4.6 + (x + 4.6) * 1.015), z * 1.02) for x, z in bow], 0.5, pos=(0, 2.2, 0), plane="XZ")
    for s in (-1, 1):
        soft(m, "Costado", wood, (10.4, 2.5, 1.2), (0.6, 1.25, s * 3.3), 0.3, bevel=0.2, segments=1)
        soft(m, "Faixa", red, (10.2, 0.5, 0.14), (0.5, 1.9, s * 3.92), 0.12, bevel=0.03, segments=1, steps=1)
        soft(m, "Borda", plank, (10.6, 0.5, 1.5), (0.6, 2.65, s * 3.3), 0.2, bevel=0.14, segments=1)
        for x in (-2.7, 0.4, 3.5):  # as janelinhas dos canhões
            soft(m, "Portinha", dark, (1.5, 1.2, 0.16), (x, 1.12, s * 3.95), 0.2, bevel=0.04, segments=1, steps=1)
            m.cylinder("Canhao", INK, 1.2, 0.44, pos=(x, 1.12, s * 4.4), axis="Z", segments=12, bevel=0.08)
            m.torus("Aro", GOLD, 0.44, 0.1, pos=(x, 1.12, s * 4.98), rot=(90, 0, 0), segments=12, tube_segments=4, **METAL)
        m.sphere("Bola", GOLD, 0.55, pos=(5.6, 3.1, s * 3.3), segments=10, rings=7, **METAL)
        for k, (x, r) in enumerate(((-10.6, 1.0), (-7.6, 0.8), (-3.6, 0.7), (1.2, 0.62), (5.0, 0.7))):
            z = s * (2.5 if k == 0 else 4.1)
            m.sphere("Espuma", foam, r, pos=(x, 0.1, z), scale=(1.4, 0.42, 0.8), segments=10, rings=5)
    # o gurupés, com a figura de proa
    m.tube("Gurupes", dark, [(-10.6, 3.5, 0), (-14.6, 5.5, 0)], 0.3, segments=8)
    m.sphere("Bola", GOLD, 0.42, pos=(-14.7, 5.55, 0), segments=10, rings=7, **METAL)
    m.torus("Ancora", INK, 0.62, 0.17, pos=(-9.9, 1.6, 2.86), rot=(90, -36, 0), segments=12, tube_segments=5)
    # a cabine do capitão, com a tela, e os lampiões
    soft(m, "Cabine", plank, (2.4, 4.0, 6.4), (-5.95, 5.5, 0), 0.4, plane="ZY", bevel=0.24, segments=1)
    soft(m, "Telhado", dark, (3.0, 0.5, 7.0), (-5.95, 7.6, 0), 0.22, plane="ZY", bevel=0.18, segments=1)
    e.tela(c(40, 24, 20), GOLD, w=4.9, h=2.4, **METAL)
    for s in (-1, 1):
        m.cylinder("Janela", c(255, 214, 110), 0.2, 0.7, pos=(-7.2, 5.5, s * 1.7), axis="X", segments=12, **NEON)
        m.torus("AroJanela", GOLD, 0.74, 0.13, pos=(-7.26, 5.5, s * 1.7), rot=(0, 0, 90), segments=14, tube_segments=4, **METAL)
        m.capsule("Lampiao", c(255, 200, 70), 0.95, 0.36, pos=(-4.6, 7.0, s * 3.25), segments=9, rings=2, **NEON)
        m.cylinder("Tampa", INK, 0.2, 0.42, pos=(-4.6, 7.55, s * 3.25), segments=9)
    # o mastro, a vela cheia de vento com a caveira dos dois lados, e a bandeira
    mx = -6.2
    m.cylinder("Mastro", dark, 9.0, 0.38, pos=(mx, 12.0, 0), radius2=0.26, segments=9)
    for y, w in ((13.9, 9.4), (8.5, 8.6)):
        m.capsule("Verga", dark, w, 0.24, pos=(mx + 0.3, y, 0), rot=(90, 0, 0), segments=7, rings=1)
    for k in range(5):  # a vela em cinco tiras, as de fora mais para trás: fica cheia
        z = -3.5 + 1.75 * k
        bulge = 1.0 - 0.19 * (k - 2) ** 2
        soft(m, "Vela", red if k % 2 else sail, (0.4, 5.0, 1.84), (mx + 0.35 + bulge, 11.2, z), 0.12, rot=(0, -9 * (k - 2), 0), plane="ZY", bevel=0.1, segments=1, steps=1)
    for d in (1, -1):
        x = mx + 1.35 + 0.24 * d
        m.sphere("Caveira", WHITE, 1.15, pos=(x, 11.7, 0), scale=(0.24, 0.95, 1.08), segments=14, rings=8)
        soft(m, "Queixo", WHITE, (0.4, 0.8, 1.2), (x, 10.7, 0), 0.2, plane="ZY", bevel=0.12, segments=1, steps=2)
        for s in (-1, 1):
            m.sphere("OlhoCaveira", INK, 0.34, pos=(x + 0.24 * d, 11.7, s * 0.46), scale=(0.4, 1.1, 1), segments=8, rings=6)
            m.capsule("Osso", WHITE, 3.2, 0.2, pos=(x - 0.05 * d, 9.75, 0), rot=(s * 62, 0, 0), segments=7, rings=2)
    m.prism("Sobe", INK, [(0.0, -0.75), (-2.9, -0.45), (-2.3, 0.1), (-2.9, 0.75), (0.0, 0.75)][::-1], 0.16, pos=(mx - 0.2, 15.7, 0), plane="XY")
    m.sphere("Bola", GOLD, 0.36, pos=(mx, 16.6, 0), segments=9, rings=7, **METAL)
    return e.done()


def robo():
    teal, deep, white, orange, ink, eye = c(24, 196, 176), c(12, 128, 124), c(240, 248, 250), c(255, 140, 36), c(40, 50, 68), c(255, 236, 80)
    e = Esteira(8, ink, c(40, 60, 78), orange, mat=c(74, 88, 108))
    m = e.m
    # as pernas curtas, a cintura e o peito com a tela
    for s in (-1, 1):
        soft(m, "Pe", ink, (3.6, 1.0, 2.5), (-7.5, 0.5, s * 1.9), 0.4, bevel=0.3)
        m.cylinder("Perna", white, 1.7, 0.85, pos=(-7.0, 1.6, s * 1.8), segments=12)
        m.torus("Junta", orange, 0.9, 0.2, pos=(-7.0, 1.55, s * 1.8), segments=14, tube_segments=5)
    soft(m, "Cintura", ink, (2.6, 1.2, 4.6), (-6.6, 2.6, 0), 0.5, plane="ZY", bevel=0.4)
    soft(m, "Peito", teal, (3.6, 5.0, 7.0), (-6.6, 5.4, 0), 1.3, plane="ZY", bevel=0.9)
    e.tela(c(16, 32, 44), white, w=4.9, h=2.4)
    for k, label in enumerate(("PiscaA", "PiscaB", "PiscaA", "PiscaB")):
        m.sphere(label, (orange, eye, c(90, 255, 120), c(80, 210, 255))[k], 0.28, pos=(FACE - 0.12, 3.75, -1.2 + 0.8 * k), scale=(0.6, 1, 1), segments=8, rings=6, **NEON)
    # a mochila a jato, do lado do caminho
    soft(m, "Mochila", white, (1.5, 3.8, 4.4), (-8.9, 5.6, 0), 0.8, plane="ZY", bevel=0.5)
    soft(m, "Emblema", orange, (0.24, 1.7, 1.7), (-9.72, 6.1, 0), 0.8, plane="ZY", bevel=0.08, segments=1, steps=5)
    m.prism("Raio", WHITE, BOLT, 0.16, pos=(-9.88, 6.1, 0), rot=(0, -90, 0), plane="XY")
    for s in (-1, 1):
        m.capsule("Tanque", orange, 3.6, 0.78, pos=(-9.5, 5.2, s * 2.3), segments=12, rings=3)
        m.cylinder("Bocal", ink, 0.7, 0.72, pos=(-9.5, 3.3, s * 2.3), radius2=0.46, segments=12)
        m.lathe("Fogo", c(255, 150, 30), [(0.0, -2.2), (0.34, -1.4), (0.6, -0.4), (0.5, 0.0), (0.0, 0.0)], pos=(-9.5, 3.0, s * 2.3), segments=10, **NEON)
        # os ombros, os braços e as mãos que seguram a lona
        m.sphere("Ombro", white, 1.45, pos=(-6.5, 6.6, s * 4.4), segments=16, rings=10)
        m.torus("AroOmbro", orange, 1.42, 0.22, pos=(-6.5, 6.6, s * 4.4), rot=(90, 0, 0), segments=18, tube_segments=5)
        m.tube("Braco", ink, [(-6.4, 6.2, s * 4.5), (-4.4, 4.4, s * 4.3), (-3.0, 3.1, s * 3.9)], 0.58, segments=10)
        for q in (0.35, 0.65):
            m.torus("Anel", deep, 0.62, 0.2, pos=(-6.4 + 3.4 * q, 6.2 - 3.1 * q, s * (4.5 - 0.6 * q)), rot=(0, 0, 48), segments=12, tube_segments=5)
        m.sphere("Cotovelo", orange, 0.92, pos=(-2.9, 2.9, s * 3.8), segments=12, rings=8)
        soft(m, "Antebraco", teal, (4.6, 1.9, 1.7), (-0.5, 1.75, s * 3.4), 0.7, rot=(0, 0, -11), bevel=0.45)
        soft(m, "FaixaBraco", white, (0.6, 2.05, 1.86), (0.9, 1.5, s * 3.4), 0.7, rot=(0, 0, -11), bevel=0.4)
        soft(m, "Mao", white, (1.7, 1.7, 1.6), (2.5, 1.1, s * 3.3), 0.6, bevel=0.45)
        for k in range(3):
            m.capsule("Dedo", ink, 1.9, 0.36, pos=(3.55, 1.42 - 0.6 * k + 0.1, s * 3.2), rot=(0, 0, 90), segments=9, rings=2)
        m.capsule("Dedo", ink, 1.1, 0.36, pos=(2.4, 1.9, s * 3.0), rot=(s * 60, 0, 40), segments=9, rings=2)
    # a cabeça, que balança: os olhos acesos, a boca de grade, as orelhas e a antena
    m.cylinder("Pescoco", ink, 1.0, 1.0, pos=(-6.5, 8.1, 0), segments=12)
    soft(m, "Sobe", white, (3.2, 3.2, 4.8), (-6.4, 10.1, 0), 1.1, plane="ZY", bevel=0.8)
    soft(m, "Sobe", ink, (0.3, 2.0, 4.0), (-4.84, 10.3, 0), 0.8, plane="ZY", bevel=0.1, segments=1)
    for s in (-1, 1):
        m.sphere("Sobe", eye, 0.62, pos=(-4.7, 10.55, s * 1.05), scale=(0.4, 1, 1), segments=12, rings=8, **NEON)
        m.sphere("Sobe", ink, 0.24, pos=(-4.44, 10.5, s * 0.95), scale=(0.4, 1.2, 1), segments=8, rings=6)
        m.cylinder("Sobe", orange, 0.6, 0.85, pos=(-6.4, 10.2, s * 2.6), axis="Z", segments=14, bevel=0.14)
        rbox(m, "Sobe", ink, (0.8, 0.34, 1.4), (-4.72, 11.55, s * 1.05), rot=(-s * 12, 0, 0), bevel=0.08)
    for k in range(5):
        rbox(m, "Sobe", white, (0.14, 0.4, 0.26), (-4.66, 9.62, -0.72 + 0.36 * k))
    m.capsule("Sobe", ink, 1.3, 0.14, pos=(-6.4, 12.2, 0), segments=7, rings=1)
    m.sphere("Sobe", c(255, 60, 70), 0.46, pos=(-6.4, 13.0, 0), segments=12, rings=8, **NEON)
    return e.done()


def ovni():
    silver, shade, violet, dark, slime, glow, skin = c(206, 216, 236), c(132, 146, 184), c(92, 48, 168), c(40, 24, 84), c(120, 255, 70), c(196, 255, 120), c(112, 226, 84)
    e = Esteira(10, dark, c(34, 44, 70), slime, mat=c(64, 40, 120), spin=-6.8)
    m = e.m
    x, y = -6.8, 10.2
    # o disco voador
    m.lathe("Disco", silver, [(0.0, -1.3), (2.6, -1.2), (4.6, -0.45), (5.7, 0.05), (5.75, 0.3), (4.8, 0.75), (3.0, 1.35), (0.0, 1.35)], pos=(x, y, 0), segments=24, **METAL)
    m.lathe("Barriga", violet, [(0.0, -1.75), (1.6, -1.7), (2.7, -1.1), (0.0, -1.1)], pos=(x, y, 0), segments=20)
    m.lathe("Luz", glow, [(0.0, -1.9), (1.2, -1.86), (1.3, -1.6), (0.0, -1.6)], pos=(x, y, 0), segments=16, **NEON)
    m.torus("Aro", violet, 3.05, 0.3, pos=(x, y + 1.35, 0), segments=22, tube_segments=5)
    for k in range(12):  # as luzes da beirada, que giram
        a = math.pi / 6 * k
        m.sphere("Gira", (slime, c(255, 70, 190), c(80, 220, 255))[k % 3], 0.42, pos=(x + 5.2 * math.cos(a), y + 0.52, 5.2 * math.sin(a)), scale=(1, 0.7, 1), segments=7, rings=4, **NEON)
    # o ET na cabine (o vidro é só a moldura e o brilho: não esconde ele)
    m.sphere("Cabeca", skin, 1.5, pos=(x, y + 3.05, 0), scale=(0.95, 0.95, 1.15), segments=14, rings=9)
    m.capsule("Corpo", skin, 1.6, 0.7, pos=(x, y + 1.6, 0), segments=10, rings=2)
    for d in (1, -1):
        for s in (-1, 1):
            m.sphere("OlhoET", INK, 0.62, pos=(x + d * 1.16, y + 3.1, s * 0.72), rot=(s * d * 0 + s * 24, 0, 0), scale=(0.5, 1.15, 0.8), segments=8, rings=6)
            m.sphere("BrilhoET", WHITE, 0.16, pos=(x + d * 1.46, y + 3.42, s * 0.62), segments=6, rings=5)
        m.tube("Sorriso", INK, [(x + d * 1.3, y + 2.3, -0.4), (x + d * 1.36, y + 2.16, 0), (x + d * 1.3, y + 2.3, 0.4)], 0.08, segments=5)
    for s in (-1, 1):
        m.tube("AntenaET", skin, [(x, y + 4.2, s * 0.5), (x, y + 5.2, s * 1.0)], 0.12, segments=6)
        m.sphere("PontaET", slime, 0.32, pos=(x, y + 5.35, s * 1.06), segments=8, rings=6, **NEON)
    for a in (45, 135):
        pts = [(x + 2.7 * math.cos(t) * math.cos(math.radians(a)), y + 1.4 + 3.6 * math.sin(t), 2.7 * math.cos(t) * math.sin(math.radians(a))) for t in (math.pi * k / 8 for k in range(9))]
        m.tube("Vidro", c(170, 236, 255), pts, 0.13, segments=4, **NEON)
    # os pés do disco e o painel
    for s in (-1, 1):
        for q in (-1, 1):
            m.tube("Pata", shade, [(x + q * 2.6, y - 0.9, s * 2.9), (x + q * 3.3 - (0.5 if q > 0 else 0), 5.0, s * 4.4), (x + q * 2.9 - (0.7 if q > 0 else 0), 0.7, s * 4.6)], 0.3, segments=6, **METAL)
            m.dome("Sapata", violet, 0.95, 0.6, pos=(x + q * 2.9 - (0.7 if q > 0 else 0), 0, s * 4.6), segments=14)
    soft(m, "Painel", violet, (1.2, 6.4, 6.0), (-5.4, 3.7, 0), 1.6, plane="ZY", bevel=0.4)
    e.tela(c(16, 22, 44), slime, w=4.9, h=2.4, **NEON)
    for k in range(3):
        m.torus("Sinal", slime, 0.45 + 0.42 * k, 0.09, pos=(FACE - 0.06, 3.2, 0), rot=(0, 0, 90), segments=14, tube_segments=3, **NEON)
    # a vaquinha sendo levada, do lado do caminho, dentro do facho
    cx, cy = x - 1.9, 5.0
    for k, (yy, r) in enumerate(((7.6, 1.7), (6.0, 2.1), (2.4, 2.7), (0.6, 3.0))):
        m.torus("Facho", glow, r * 0.86, 0.1, pos=(cx, yy, 0), scale=(0.8, 1, 1), segments=18, tube_segments=3, **NEON)
    soft(m, "Sobe", WHITE, (1.6, 1.5, 2.6), (cx, cy, 0), 0.6, plane="XY", rot=(12, 0, 0), bevel=0.5, segments=1)
    m.sphere("Sobe", WHITE, 0.78, pos=(cx, cy + 0.9, 1.65), scale=(0.95, 1, 1), segments=10, rings=7)
    m.sphere("Sobe", c(255, 170, 190), 0.5, pos=(cx, cy + 0.7, 2.25), scale=(1.15, 0.8, 0.7), segments=10, rings=7)
    for s in (-1, 1):
        m.sphere("Sobe", INK, 0.15, pos=(cx + s * 0.36, cy + 1.2, 2.28), segments=6, rings=5)
        m.cylinder("Sobe", c(255, 236, 190), 0.5, 0.17, pos=(cx + s * 0.4, cy + 1.75, 1.6), rot=(0, 0, -s * 20), radius2=0.04, segments=6)
        m.sphere("Sobe", INK, 0.34, pos=(cx + s * 0.86, cy + 1.2, 1.4), scale=(1, 0.5, 0.7), segments=7, rings=5)
        m.sphere("Sobe", INK, 0.5, pos=(cx + s * 0.62, cy + 0.25 * s, -0.4 * s), scale=(0.5, 0.9, 1.1), segments=8, rings=6)
        for q in (-1, 1):
            m.capsule("Sobe", WHITE, 1.0, 0.25, pos=(cx + s * 0.55, cy - 1.05, q * 0.85), rot=(q * 22, 0, 0), segments=7, rings=2)
    # os casulos dos lados: ovos de ET acesos, do maior para o menor
    for s in (-1, 1):
        soft(m, "Trilho", violet, (9.8, 1.0, 1.7), (0.5, 0.5, s * 3.35), 0.5, bevel=0.36)
        for k, q in enumerate((1.2, 1.0, 0.84, 0.7)):
            px = (-3.0, -0.7, 1.5, 3.5)[k]
            m.torus("Ninho", shade, q * 0.86, 0.22, pos=(px, 1.05, s * 3.35), segments=10, tube_segments=4, **METAL)
            m.sphere("PiscaA" if k % 2 == 0 else "PiscaB", c(96, 214, 60), q, pos=(px, 1.1 + q * 0.85, s * 3.35), scale=(0.86, 1.25, 0.86), segments=9, rings=7)
    return e.done()


def dragao():
    green, deep, belly, gold, wing, eye, pale = c(24, 178, 92), c(12, 112, 70), c(255, 220, 120), c(255, 196, 40), c(255, 122, 40), c(255, 240, 70), c(255, 228, 120)
    e = Esteira(15, c(110, 70, 20), c(20, 92, 62), gold, mat=c(224, 158, 30))
    m = e.m
    # o corpo sentado atrás da tela, com a barriga clara
    m.sphere("Corpo", green, 4.3, pos=(-8.4, 4.4, 0), scale=(0.86, 1.02, 0.98), segments=22, rings=14)
    for k in range(4):
        soft(m, "Barriga", belly, (0.8, 0.9, 5.6 - 0.5 * abs(k - 1)), (-5.15, 1.15 + 0.98 * k, 0), 0.4, plane="ZY", bevel=0.34)
    soft(m, "Peito", deep, (1.4, 3.4, 6.4), (-5.6, e.y, 0), 1.2, plane="ZY", bevel=0.5)
    e.tela(c(14, 40, 30), gold, w=4.9, h=2.4, **METAL)
    # o pescoço e a cabeça, que balança
    m.tube("Pescoco", green, [(-8.4, 7.6, 0), (-8.6, 9.6, 0), (-7.8, 11.4, 0), (-6.2, 12.2, 0)], 1.45, segments=14)
    soft(m, "Sobe", green, (3.4, 2.7, 3.4), (-5.4, 12.6, 0), 1.0, plane="ZY", bevel=0.9)
    soft(m, "Sobe", green, (3.2, 1.35, 2.7), (-2.9, 12.5, 0), 0.6, plane="ZY", bevel=0.55)
    soft(m, "Sobe", deep, (2.9, 0.7, 2.3), (-3.1, 11.05, 0), 0.32, rot=(0, 0, -10), plane="ZY", bevel=0.3)
    soft(m, "Sobe", c(196, 30, 50), (2.4, 0.3, 1.7), (-3.2, 11.45, 0), 0.14, rot=(0, 0, -10), plane="ZY", bevel=0.1, segments=1)
    for s in (-1, 1):
        m.sphere("Sobe", eye, 0.72, pos=(-4.3, 13.55, s * 1.25), scale=(1, 1, 0.8), segments=12, rings=8, **NEON)
        m.sphere("Sobe", INK, 0.4, pos=(-3.72, 13.6, s * 1.3), scale=(0.5, 1.3, 0.5), segments=8, rings=6)
        soft(m, "Sobe", deep, (1.9, 0.6, 1.3), (-4.3, 14.15, s * 1.3), 0.26, rot=(s * 22, 0, -18), bevel=0.24)
        m.sphere("Sobe", INK, 0.2, pos=(-1.34, 12.95, s * 0.62), segments=7, rings=5)
        for k in range(4):
            m.lathe("Sobe", WHITE, [(0.0, -0.7 + 0.08 * k), (0.25, 0.0), (0.0, 0.05)], pos=(-1.65 - 0.62 * k, 11.95, s * 1.12), segments=6)
        # os chifres e as orelhas
        m.tube("Sobe", gold, [(-6.0, 13.6, s * 1.2), (-7.4, 14.6, s * 1.9), (-8.6, 15.9, s * 1.7)], 0.42, segments=8, **METAL)
        m.lathe("Sobe", gold, [(0.0, -0.2), (0.4, 0.0), (0.0, 1.2)], pos=(-8.6, 15.8, s * 1.7), rot=(0, 0, 30), segments=8, **METAL)
        m.prism("Sobe", wing, [(0.0, -0.7), (-2.0, -0.9), (-1.5, 0.0), (-2.4, 0.8), (0.0, 0.7)][::-1], 0.24, pos=(-6.0, 12.5, s * 1.9), rot=(0, s * 24, 0), plane="XY")
    m.lathe("Fogo", c(255, 130, 24), [(0.0, 0.0), (0.7, 0.2), (1.1, 1.3), (0.8, 2.7), (0.0, 4.2)], pos=(-1.5, 11.65, 0), rot=(0, 0, -96), segments=11, **NEON)
    m.lathe("Fogo", c(255, 236, 96), [(0.0, 0.0), (0.4, 0.2), (0.62, 1.1), (0.0, 2.7)], pos=(-1.4, 11.95, 0), rot=(0, 0, -96), segments=9, **NEON)
    # a crista dourada nas costas
    for px, py, a, q in ((-7.0, 13.7, 30, 0.9), (-8.9, 12.4, 58, 1.1), (-9.9, 10.4, 80, 1.2), (-10.6, 8.2, 66, 1.35), (-11.8, 6.0, 74, 1.3), (-12.0, 3.8, 90, 1.1)):
        m.lathe("Crista", gold, [(0.0, 0.0), (0.62 * q, 0.0), (0.0, 1.7 * q)], pos=(px, py, 0), rot=(0, 0, a), scale=(1, 1, 0.45), segments=8, **METAL)
    # as asas abertas: a pele laranja com a beirada em arcos e os ossos
    skin = [(2.6, 6.8), (5.4, 13.6), (6.4, 11.9), (8.9, 12.0), (7.9, 10.0), (8.9, 8.2), (7.0, 7.7), (6.6, 5.4), (5.0, 6.0), (3.6, 4.6)]
    for s in (-1, 1):
        shape = [(-s * z, y) for z, y in skin]
        m.prism("Asa", wing, shape if s > 0 else shape[::-1], 0.3, pos=(-6.75, 0, 0), rot=(0, 90, 0), plane="XY", bevel=0.05)
        for tip in ((8.9, 12.0), (8.9, 8.2), (6.6, 5.4)):
            m.tube("Osso", deep, [(-6.75, 13.2 if tip[1] > 11 else 12.6, s * 5.3), (-6.75, (tip[1] + 12.6) / 2 + 0.4, s * (tip[0] + 5.3) / 2), (-6.75, tip[1], s * tip[0])], 0.24, segments=6)
        m.tube("Osso", deep, [(-7.6, 6.8, s * 2.6), (-6.9, 10.2, s * 4.6), (-6.75, 13.6, s * 5.35)], 0.5, segments=8)
        m.lathe("Garra", gold, [(0.0, -0.2), (0.4, 0.0), (0.0, 1.5)], pos=(-6.75, 13.8, s * 5.4), rot=(s * 14, 0, 0), segments=7, **METAL)
        # as patas da frente, em volta da lona, com as garras
        m.sphere("Ombro", green, 1.7, pos=(-5.7, 3.3, s * 3.9), scale=(1.1, 1.2, 0.85), segments=14, rings=9)
        m.tube("Pata", green, [(-5.4, 3.3, s * 3.9), (-2.4, 2.4, s * 3.75), (0.6, 1.35, s * 3.55), (2.6, 1.05, s * 3.45)], 0.98, segments=12)
        soft(m, "Mao", green, (2.2, 1.4, 1.9), (3.0, 0.75, s * 3.4), 0.6, bevel=0.5)
        for k in range(3):
            m.lathe("Garra", gold, [(0.0, -0.3), (0.36, 0.0), (0.3, 0.7), (0.0, 1.7)], pos=(3.9, 0.55, s * (2.8 + 0.6 * k)), rot=(0, 0, -98), segments=8, **METAL)
        for k, px in enumerate((-3.2, -1.5, 0.2)):
            m.lathe("Crista", gold, [(0.0, 0.0), (0.4, 0.0), (0.0, 1.1 - 0.15 * k)], pos=(px, 3.4 - 0.62 * k - 0.05, s * 3.75), rot=(0, 0, -14), scale=(1, 1, 0.5), segments=7, **METAL)
        # o tesouro: montes de moeda e pedras
        for k, (px, pz, q) in enumerate(((-7.6, 4.8, 1.5), (-3.3, 4.9, 1.05), (0.4, 4.7, 0.85), (-10.6, 3.4, 1.4))):
            m.sphere("Tesouro", gold if k % 2 == 0 else pale, q, pos=(px, 0.0, s * pz), scale=(1.25, 0.72, 0.95), segments=12, rings=7, **METAL)
            gem(m, "Pedra", (c(255, 46, 92), c(60, 150, 255), c(200, 80, 255), c(255, 60, 90))[k], 0.5, (px + 0.3, q * 0.72 + 0.12, s * pz), sides=7, rot=(s * 20, 0, 14))
        m.cylinder("Moeda", gold, 0.2, 0.62, pos=(-1.4, 0.55, s * 4.75), rot=(66, 20, 0), segments=14, **METAL)
    # o rabo enrolado, com a ponta de lança
    m.tube("Rabo", green, [(-10.8, 2.2, 0.6), (-12.8, 1.1, 1.6), (-14.0, 0.9, 0.2), (-13.6, 1.0, -2.2), (-12.0, 1.4, -3.6)], 0.8, segments=10)
    m.prism("Ponta", gold, [(-1.0, -0.9), (0.2, -0.6), (1.9, 0.0), (0.2, 0.6), (-1.0, 0.9), (-0.5, 0.0)], 0.4, pos=(-11.0, 1.7, -4.2), rot=(90, 32, 0), plane="XY", bevel=0.08, **METAL)
    return e.done()


def build():
    return [velha(), academia(), turbo(), tubarao(), neon(), viatura(), pirata(), robo(), cofre(), ovni(), ouro(), diamante(), vulcao(), foguete(), dragao()]


if __name__ == "__main__":
    lp.run(build)
