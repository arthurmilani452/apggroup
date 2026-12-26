"""As casinhas dos guardas da casa: a vazia e uma para cada cachorro. A origem é o chão, no meio da casinha; a porta olha para -Z e o cachorro deita na
frente dela (perto de 3,6 da origem). Cabem em 5,6 de largura por 6 de fundo, até 6,2 de altura.

  CasinhaCao0   a vazia: madeira simples e simpática, teia de aranha no canto da porta e o potinho sem nada
  CasinhaCao1   a do Caramelo: caixa de papelão com telhado de caixa de pizza, fita adesiva, cobertor xadrez saindo e um pneu de potinho
  CasinhaCao2   a da Salsicha: um cachorro-quente gigante, com a porta na ponta do pão
  CasinhaCao3   a do Marombeiro: azul de academia, barra no telhado, halteres dos lados, anilha de janela e o saco de pancada
  CasinhaCao4   a do Agente: guarita preta de faixa amarela, antena, câmera e a luzinha vermelha (Neon)
  CasinhaCao5   a do Três Cabeças: castelinho roxo com três portinhas, detalhes de ouro e duas tochas (Neon)

  rótulo   o que é
  Casa     a casinha inteira
  Placa    a tábua chata e lisa em cima da porta, de 2,6 x 0,8, virada para -Z: é nela que o jogo escreve o nome do cachorro (PLACA: o meio da face)
  Perto    o que só se vê de pertinho (o jogo pode esconder de longe)

Rodar: python3 avenida/art/blender/build_all.py Casinhas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

import LojinhasKit as kit  # noqa: E402
from Caes import AMARELO, BRANCO, OURO, PAPELAO, PAPELAO2, PAPELAO3, VERMELHO, folha, osso, pele  # noqa: E402
from Cadeia import plano  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, ret, shape_figura, shape_retalho, voltas  # noqa: E402

VIEW = (-0.75, 0.42, -1.4)
ESCURO, ESCURO2 = C("33202B"), C("4A2E38")  # o escuro de dentro e o chão dele
PLACA, GIRO = {}, {}  # casinha -> o meio da face lisa da Placa, e quantos graus ela está torta (em Z)


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


def arco(w, h, n=8, x=0.0):
    """O contorno da porta em arco, do pé da esquerda ao pé da direita."""
    r = w / 2
    return [(x - r, 0.0)] + [(x - r * math.cos(math.pi * i / n), h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(x + r, 0.0)]


def _raio(linha, x, a):
    """Onde o raio que sai de (x, 0) no ângulo `a` corta a linha de pontos."""
    d = (math.cos(a), math.sin(a))
    fim = None
    for (x0, y0), (x1, y1) in zip(linha, linha[1:]):
        ex, ey = x1 - x0, y1 - y0
        det = d[0] * -ey + ex * d[1]
        if abs(det) < 1e-9:
            continue
        t = ((x0 - x) * -ey + ex * y0) / det
        u = (d[0] * y0 - d[1] * (x0 - x)) / det
        if t > 1e-6 and -1e-6 <= u <= 1 + 1e-6 and (fim is None or t < fim):
            fim = t
    return (x + d[0] * fim, d[1] * fim)


def parede(q, label, cor, porta, fora, z, x=0.0):
    """A parede da frente com o buraco da porta: porta e fora são contornos do pé esquerdo ao pé direito, os dois em volta de (x, 0)."""
    angs = sorted({round(math.atan2(y, px - x), 5) for px, y in porta[1:-1] + fora[1:-1]}, reverse=True)
    a = [porta[0]] + [_raio(porta, x, t) for t in angs] + [porta[-1]]
    b = [fora[0]] + [_raio(fora, x, t) for t in angs] + [fora[-1]]
    q.aberta(label, cor, shape_retalho, frente=[[(u, v, z) for u, v in a], [(u, v, z) for u, v in b]], para=(0, 0, -1))


def vao(q, label, cor, porta, z0, z1):
    """A grossura da parede no buraco da porta."""
    meio = sum(p[0] for p in porta) / len(porta)
    pele(q, label, [[(u, v, z) for u, v in porta] for z in (z0, z1)], cor, fecha=False, centros=[[(u + (u - meio) * 3, v * 4 - 1, z) for u, v in porta] for z in (z0, z1)])


def dentro(q, x0, x1, h, z0, z1, cor=ESCURO, chao=ESCURO2, y=0.03):
    """O miolo escuro da casinha, visto pela porta."""
    c = lambda a, b, d: (a, b, d)
    plano(q, "Casa", cor, [[c(x0, y, z1), c(x1, y, z1), c(x1, h, z1), c(x0, h, z1)]], (0, 0, -1))
    plano(q, "Casa", cor, [[c(x0, y, z0), c(x0, y, z1), c(x0, h, z1), c(x0, h, z0)]], (1, 0, 0))
    plano(q, "Casa", cor, [[c(x1, y, z0), c(x1, y, z1), c(x1, h, z1), c(x1, h, z0)]], (-1, 0, 0))
    plano(q, "Casa", cor, [[c(x0, h, z0), c(x1, h, z0), c(x1, h, z1), c(x0, h, z1)]], (0, -1, 0))
    plano(q, "Casa", chao, [[c(x0, y, z0), c(x1, y, z0), c(x1, y, z1), c(x0, y, z1)]], (0, 1, 0))


def moldura(q, cor, porta, z, r=0.13, lados=5, material="", label="Casa"):
    """O batente redondo em volta da porta."""
    q.sweep(label, cor, [(u, v, z) for u, v in porta], r, segments=lados, caps=False, material=material)


def placa(q, nome, cor, y, z, giro=0.0, borda=None, x=0.0):
    """A tábua lisa do nome: `z` é o da face. Ela é sempre uma peça só dela, que não junta com outra da mesma cor."""
    q.m.separate("Placa")
    q.aberta("Placa", cor, kit.shape_placa, (x, y, z + 0.16), (0, 180, giro), contorno=ret(2.6, 0.8, 0.13, 1), fundo=0.16, borda=0.04)
    if borda:
        q.aberta("Casa", borda, kit.shape_placa, (x, y, z + 0.24), (0, 180, giro), contorno=ret(2.86, 1.06, 0.2, 2), fundo=0.13, borda=0.05)
    PLACA[nome], GIRO[nome] = (x, y, round(z, 3)), giro


def tabua(q, cor, a, b, larg, grossa, bevel=0.05, label="Casa", giro=0.0):
    """Uma tábua de ponta a ponta no plano XY (o telhado): do ponto `a` ao `b` (x, y), com `larg` em Z = (z0, z1)."""
    d = Vector((b[0] - a[0], b[1] - a[1], 0))
    q.box(label, cor, (d.length, grossa, larg[1] - larg[0]), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (larg[0] + larg[1]) / 2), rot=(0, giro, math.degrees(math.atan2(d.y, d.x))), bevel=bevel)


# ------------------------------------------------------------------------------------------------------------------------------ 0. a vazia

TABUA, TABUA2, TABUA3, TELHA = C("E3B27A"), C("BD8850"), C("F2CE9C"), C("D8604C")


def casinha0():
    """A que espera um dono: tábua honesta, telhado meio torto, a teia no canto e o potinho virado para a rua."""
    nome = "CasinhaCao0"
    m = Peca(nome, 900, view=VIEW)
    q = Q(m)
    w, h, topo, z0, z1 = 2.1, 2.55, 5.0, -1.7, 2.1
    porta = arco(2.2, 2.5)
    oitao = [(-w, 0), (-w, h + 0.1), (0, topo + 0.18), (w, h + 0.1), (w, 0)]  # sobe até encostar no telhado
    parede(q, "Casa", TABUA, porta, oitao, z0)
    plano(q, "Casa", TABUA, [[(x, y, z1) for x, y in oitao]], (0, 0, 1))
    vao(q, "Casa", TABUA2, porta, z0, z0 + 0.4)
    dentro(q, -1.5, 1.5, 2.6, z0 + 0.4, z1 - 0.3)
    moldura(q, TABUA3, porta, z0 - 0.02, 0.14)
    # as ripas dos lados, uma por cima da outra, e as frestas que continuam na frente
    n = 4
    for s in (-1, 1):
        perfil = []
        for i in range(n):
            alto, baixo = h * (1 - i / n), h * (1 - (i + 1) / n)
            perfil += [(w, alto), (w + 0.09, baixo)]
        perfil.append((w, 0.0))
        q.aberta("Casa", TABUA, shape_retalho, frente=[[(s * x, y, z) for z in (z0, z1)] for x, y in perfil], para=(s, 0, 0))
        for i in range(1, n):
            y = h * i / n
            q.aberta("Casa", TABUA2, shape_retalho, frente=[[(s * 1.2, y - 0.025, z0 - 0.012), (s * w, y - 0.025, z0 - 0.012)], [(s * 1.2, y + 0.025, z0 - 0.012), (s * w, y + 0.025, z0 - 0.012)]], para=(0, 0, -1))
    for s in (-1, 1):  # as cantoneiras tapam a ponta das ripas
        q.box("Casa", TABUA3, (0.24, h - 0.02, 0.24), (s * (w + 0.02), h / 2, z0 + 0.06), bevel=0.05)
        q.box("Casa", TABUA3, (0.24, h - 0.02, 0.24), (s * (w + 0.02), h / 2, z1 - 0.06), bevel=0.0)
    # o telhado de tábuas, com uma torta
    for s in (-1, 1):
        a, b = Vector((s * 0.02, topo + 0.2)), Vector((s * (w + 0.55), h - 0.42))
        for i in range(3):
            p, r = a + (b - a) * (i / 3 - (0.02 if i else 0)), a + (b - a) * ((i + 1) / 3 + 0.02)
            sobe = 0.07 * (2 - i)
            torta = 4.0 if (s > 0 and i == 1) else 0.0
            tabua(q, TELHA if i != 1 else C("C9503F"), (p.x, p.y + sobe), (r.x, r.y + sobe), (z0 - 0.42, z1 + 0.3), 0.16, giro=torta)
    q.box("Casa", TABUA2, (0.36, 0.26, z1 - z0 + 0.86), (0, topo + 0.38, (z0 + z1) / 2 - 0.05), rot=(0, 0, 0), bevel=0.08)
    # a teia no canto da porta
    c = Vector((-0.92, 2.12, z0 + 0.05))
    fios = [Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for a in (-88, -58, -28, 2)]
    teia = []
    for d in fios:
        lado = Vector((-d.y, d.x, 0)) * 0.012
        teia.append([tuple(c - lado), tuple(c + lado), tuple(c + d * 0.86 + lado), tuple(c + d * 0.86 - lado)])
    for r in (0.34, 0.6, 0.82):
        for d, e in zip(fios, fios[1:]):
            meio = (d + e).normalized() * r * 0.86
            for a, b in ((c + d * r, c + meio), (c + meio, c + e * r)):
                lado = (b - a).cross(Vector((0, 0, 1))).normalized() * 0.011
                teia.append([tuple(a - lado), tuple(a + lado), tuple(b + lado), tuple(b - lado)])
    plano(q, "Perto", C("F4F1FF"), teia, (0, 0, -1))
    # o potinho vazio
    q.lathe("Casa", C("57A9D9"), [(0.52, 0.0), (0.56, 0.05), (0.44, 0.34), (0.36, 0.34), (0.33, 0.12), (0.0, 0.1)], pos=(1.72, 0, -2.5), segments=11)
    # o matinho que nasceu na quina
    for x, z, g in ((-2.2, -1.9, 20), (-2.34, -1.55, -30), (2.3, 1.2, 10)):
        q.aberta("Perto", C("6DBB5A"), kit.shape_torno, (x, 0.035, z), (g * 0.4, g * 3, -g * 0.7), perfil=[(0.09, 0.0), (0.0, 0.5)], seg=4)
    placa(q, nome, TABUA3, 3.42, z0 - 0.2, giro=-2.0)
    for x in (-1.1, 1.1):
        q.dome("Perto", TABUA2, 0.05, 0.03, pos=(x, 3.42 - x * 0.035, z0 - 0.2), rot=(-90, 0, 0), segments=6, rings=1)
    return m


# --------------------------------------------------------------------------------------------------------------------------- 1. a do Caramelo

CREME2, PIZZA, QUEIJO, FITA2 = C("FFF2DA"), C("E2483A"), C("FFC94D"), C("BFC7D6")


def casinha1():
    """A do Caramelo: ninguém sabe de quem era a pizza, mas a caixa virou telhado."""
    nome = "CasinhaCao1"
    m = Peca(nome, 1100, view=VIEW)
    q = Q(m)
    w, h, z0, z1, r = 2.0, 2.75, -1.7, 2.05, 0.16
    porta = [(-1.02, 0.0), (-1.08, 1.45), (-0.98, 1.98), (-0.6, 2.32), (0.05, 2.42), (0.66, 2.28), (1.02, 1.9), (1.06, 1.3), (1.0, 0.0)]  # cortada na tesoura
    parede(q, "Casa", PAPELAO, porta, [(-w + r, 0), (-w + r, h), (w - r, h), (w - r, 0)], z0)
    volta = [(-w + r, z0), (-w, z0 + r), (-w, z1 - r), (-w + r, z1), (w - r, z1), (w, z1 - r), (w, z0 + r), (w - r, z0)]
    pele(q, "Casa", [[(x, y, z) for x, z in volta] for y in (0.0, h + 0.38)], PAPELAO, fecha=False, centros=[(0, 0, 0.2), (0, h, 0.2)])
    vao(q, "Casa", PAPELAO3, porta, z0, z0 + 0.14)
    dentro(q, -1.75, 1.75, 2.6, z0 + 0.14, z1 - 0.15, C("7A4A2C"), C("93603C"))
    # o telhado: a caixa de pizza aberta ao meio
    topo, beira = Vector((0, 4.72, 0)), Vector((2.62, 2.92, 0))
    comp = (beira - topo).length
    for s in (-1, 1):
        f = Q(q, (s * (topo.x + beira.x) / 2, (topo.y + beira.y) / 2, 0.12), (0, 0, -s * math.degrees(math.atan2(topo.y - beira.y, beira.x))))
        f.box("Casa", CREME2, (comp, 0.36, 4.5), (0, 0, 0), bevel=0.06)
        # a pizza desenhada na tampa, já sem uma fatia
        volta = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(70 if s < 0 else 230, (70 if s < 0 else 230) + 313, 26)]
        plano(f, "Casa", PIZZA, [[(a[0] * 1.36, 0.186, a[1] * 1.36), (b[0] * 1.36, 0.186, b[1] * 1.36), (b[0] * 1.14, 0.19, b[1] * 1.14), (a[0] * 1.14, 0.19, a[1] * 1.14)] for a, b in zip(volta, volta[1:])], (0, 1, 0))
        plano(f, "Casa", QUEIJO, [[(0, 0.192, 0), (a[0] * 1.14, 0.19, a[1] * 1.14), (b[0] * 1.14, 0.19, b[1] * 1.14)] for a, b in zip(volta, volta[1:])], (0, 1, 0))
        for k, d in ((1.6, 0.66), (4.4, 0.78), (7.0, 0.6), (9.6, 0.8)):
            a = volta[int(k)]
            f.aberta("Casa", PIZZA, kit.shape_torno, (d * a[0], 0.2, d * a[1]), perfil=[(0.2, 0.0)], seg=7)
    for z, para in ((z0 - 0.015, -1), (z1 + 0.015, 1)):
        plano(q, "Casa", PAPELAO2, [[(-1.9, 2.66, z), (1.9, 2.66, z), (2.05, 3.2, z), (0, 4.65, z), (-2.05, 3.2, z)]], (0, 0, para))
    # o queijo que ainda escorre da beirada
    for z, d in ((-1.7, 0.42), (-0.9, 0.7), (0.5, 0.36)):
        q.limb("Casa", QUEIJO, (-2.6, 3.0, z), (-2.72, 2.98 - d, z), 0.13, 0.1, segments=6, rings=2)
    # as abas da caixa, abertas para os lados
    for s in (-1, 1):
        q.box("Casa", PAPELAO3, (0.09, 1.25, 3.3), (s * 2.25, 2.25, 0.2), rot=(0, 0, s * 22), bevel=0.03)
    # as fitas adesivas
    fita = lambda pts, para: q.aberta("Casa", FITA2, shape_retalho, frente=pts, para=para)
    fita([[(-1.86, 2.3, z0 - 0.02), (-1.3, 2.72, z0 - 0.02)], [(-1.98, 2.02, z0 - 0.02), (-1.36, 2.46, z0 - 0.02)]], (0, 0, -1))
    fita([[(1.2, 0.72, z0 - 0.02), (1.84, 0.5, z0 - 0.02)], [(1.12, 0.46, z0 - 0.02), (1.76, 0.22, z0 - 0.02)]], (0, 0, -1))
    fita([[(w + 0.02, 1.7, -0.9), (w + 0.02, 1.45, 0.4)], [(w + 0.02, 1.4, -0.95), (w + 0.02, 1.15, 0.35)]], (1, 0, 0))
    for z, torto in ((-1.35, 0.12), (1.25, -0.1)):  # na cumeeira, dobrada para os dois lados
        fita([[(x, y, z + torto * x), (x, y, z + 0.62 + torto * x)] for x, y in ((-0.72, 4.45), (-0.05, 4.95), (0.05, 4.95), (0.72, 4.45))], (0, 1, 0))
    # o cobertor xadrez que ele arrasta para fora
    cores = (C("E5483F"), C("F7E9D0"), C("8E2434"))
    linhas = [(-1.25, 0.09, 0.8), (-1.72, 0.1, 0.84), (-2.08, 0.13, 0.95), (-2.42, 0.07, 1.06), (-2.72, 0.1, 1.12), (-2.95, 0.06, 1.1)]
    col = 6
    grade = [[(l * (2 * j / col - 1) + 0.06 * math.sin(i * 1.7), y + 0.035 * math.sin(j * 2.1 + i * 1.3), z + 0.05 * math.sin(j * 1.9)) for j in range(col + 1)] for i, (z, y, l) in enumerate(linhas)]
    pele(q, "Casa", grade, lambda i, k: cores[1] if (i + k) % 2 else cores[0] if i % 2 == 0 else cores[2], fecha=False, centros=[(0, -4, -2)] * len(grade))
    borda = [(0, j) for j in range(col + 1)][:1] + [(i, 0) for i in range(1, 6)] + [(5, j) for j in range(1, col + 1)] + [(i, col) for i in range(4, -1, -1)]
    pele(q, "Casa", [[grade[i][j] for i, j in borda], [(grade[i][j][0] * 1.03, 0.0, grade[i][j][2] - 0.02) for i, j in borda]], cores[2], fecha=False, centros=[(0, 0.05, -2.0)] * 2)
    # o pneu que virou potinho, cheio de ração
    q.torus("Casa", C("3A3844"), 0.5, 0.23, pos=(1.98, 0.22, -2.42), segments=12, tube_segments=6)
    q.dome("Casa", C("A5673A"), 0.42, 0.16, pos=(1.98, 0.2, -2.42), segments=9, rings=2)
    for x, y, z in ((1.85, 0.36, -2.55), (2.1, 0.36, -2.38), (1.95, 0.38, -2.24)):
        q.sphere("Perto", C("C98048"), 0.085, pos=(x, y, z), segments=5, rings=3)
    # o coração de giz de cera
    q.aberta("Perto", PIZZA, shape_figura, (-1.52, 1.1, z0 - 0.002), (0, 0, 12), pontos=[(0, -0.26), (0.26, 0.04), (0.24, 0.2), (0.1, 0.24), (0, 0.13), (-0.1, 0.24), (-0.24, 0.2), (-0.26, 0.04)], alto=0.012, beira=False)
    placa(q, nome, CREME2, 3.36, z0 - 0.42, giro=2.5)
    return m


# ---------------------------------------------------------------------------------------------------------------------------- 2. a da Salsicha

PAO, PAO2, MIOLO, SALSICHA, SALSICHA2, MOSTARDA, ALFACE, BATATA = C("E9A24C"), C("C97C2E"), C("FFE3AE"), C("D9503A"), C("A8332A"), C("FFCB1F"), C("7CC94F"), C("FFDE73")


def casinha2():
    """A da Salsicha: ela mora dentro do próprio apelido."""
    nome = "CasinhaCao2"
    m = Peca(nome, 1200, view=VIEW)
    q = Q(m)
    # o pão numa casca só: dois lombos gordos, o corte claro em cima e a ponta da frente fatiada
    lado = [(-2.15, 0.0), (-2.6, 0.42), (-2.76, 1.2), (-2.62, 2.0), (-2.2, 2.58), (-1.62, 2.82), (-1.08, 2.76), (-0.7, 2.54)]
    corte = lado + [(0.0, 2.46)] + [(-x, y) for x, y in reversed(lado)]
    fatia = lambda k, z, meio=0.0: [(x * k, meio + (y - meio) * k if y > meio else y, z) for x, y in corte]
    z0 = -2.62
    aneis = [fatia(0.92, z0), fatia(1.0, z0 + 0.3), fatia(1.0, 1.7), fatia(0.93, 2.3, 0.6), fatia(0.76, 2.7, 0.7), fatia(0.46, 2.88, 0.8)]
    pele(q, "Casa", aneis, lambda i, k: MIOLO if 5 <= k <= 10 and 0 < i < 3 else PAO2 if k in (0, 1, 14, 15) and i < 3 else PAO, pontas=(None, (0, 0.0, 2.92)), fecha=False, centros=[(0, 1.0, z) for z in (z0, z0 + 0.3, 1.7, 2.0, 2.2, 2.3)])
    porta = arco(2.0, 2.0)
    parede(q, "Casa", MIOLO, porta, [(x, y) for x, y, _ in aneis[0]], z0)
    vao(q, "Casa", PAO2, porta, z0, z0 + 0.6)
    moldura(q, PAO2, porta, z0 - 0.02, 0.13)
    dentro(q, -1.2, 1.2, 2.1, z0 + 0.6, 1.4, C("6B3520"), C("8F4F2C"))
    # a salsicha, que sobra dos dois lados, com as marcas da grelha
    linha, rs = curve([(0, 3.53, -2.54), (0, 3.3, -1.5), (0, 3.22, 0.0), (0, 3.3, 1.5), (0, 3.52, 2.7)], [0.7, 0.86, 0.88, 0.86, 0.7], 2)
    linha, rs = [Vector((0, 3.57, -2.74))] + [Vector(p) for p in linha] + [Vector((0, 3.57, 2.88))], [0.44] + list(rs) + [0.44]
    pele(q, "Casa", voltas(linha, rs, 11), lambda i, k: SALSICHA2 if i in (3, 6) else SALSICHA, pontas=((0, 3.59, -2.82), (0, 3.59, 2.97)))
    # a mostarda ondulada
    fio = []
    for i in range(19):
        t = i / 18
        z = -2.3 + 4.7 * t
        x = 0.44 * math.sin(i * math.pi / 2.0 + 0.6) * (0.7 if i in (0, 18) else 1)
        alto = 3.22 + 0.3 * (abs(z) / 2.7) ** 2 + (0.87 - 0.17 * (abs(z) / 2.7) ** 2) * math.sqrt(max(0.05, 1 - (x / 0.88) ** 2))
        fio.append((x, alto + 0.03, z))
    q.tube("Casa", MOSTARDA, fio, 0.135, segments=5, cap_rings=1)
    # a alface que escapa pelos lados e a batata palha, que não pode faltar
    for s in (-1, 1):
        z = [-2.3 + 4.5 * i / 12 for i in range(13)]
        miolo_ = [(s * 0.66, 2.62, v) for v in z]
        beira = [(s * (1.42 + 0.1 * (i % 2)), 3.12 if i % 2 else 2.84, v) for i, v in enumerate(z)]
        for desce, para in ((0.0, (-s * 0.3, 1, 0)), (0.04, (s * 0.3, -1, 0))):
            q.aberta("Casa", ALFACE, shape_retalho, frente=[[(x, y - desce, v) for x, y, v in linha_] for linha_ in (miolo_, beira)], para=para)
    for x, y, z, a, b in ((1.18, 3.12, -1.9, 30, 14), (1.02, 3.2, -1.2, -50, -12), (1.24, 3.14, -0.3, 74, 10), (1.05, 3.2, 0.7, 12, 16), (1.2, 3.14, 1.5, -35, -8),
                          (-1.1, 3.18, -1.6, 55, -14), (-1.22, 3.14, -0.7, -20, 10), (-1.02, 3.2, 0.3, 80, 14), (-1.2, 3.14, 1.2, 25, -12)):
        q.cylinder("Casa", BATATA, 0.56, 0.065, (x, y, z), rot=(b, a, 0), axis="X", segments=3)
    # o palito com a azeitona e a bandeirinha
    q.cylinder("Casa", C("E8C48C"), 1.7, 0.05, (0, 4.85, 1.1), rot=(0, 0, -6), segments=5)
    q.sphere("Casa", C("8DB33A"), 1.0, pos=(0.03, 4.55, 1.1), scale=(0.3, 0.26, 0.26), segments=8, rings=4)
    q.sphere("Casa", VERMELHO, 0.1, pos=(-0.24, 4.58, 1.1), segments=5, rings=3)
    folha(q, "Casa", [(0.1, 5.45, 1.1), (0.42, 5.5, 1.16), (0.76, 5.44, 1.04), (1.06, 5.5, 1.1)], [0.24, 0.23, 0.2, 0.05], [0.035, 0.035, 0.035, 0.02], (0, 1, 0), VERMELHO, n=6)
    # o guardanapo xadrez de capacho
    pele(q, "Casa", [[(-0.98 + 0.392 * j, 0.03, z) for j in range(6)] for z in (-2.98, -2.62, -2.26, -1.9)], lambda i, k: BRANCO if (i + k) % 2 else VERMELHO, fecha=False, centros=[(0, -5, -2)] * 4)
    placa(q, nome, C("FFF6E0"), 2.7, z0 - 0.36)
    return m


# -------------------------------------------------------------------------------------------------------------------------- 3. a do Marombeiro

AZUL, AZUL2, FERRO, FERRO2 = C("2F86E0"), C("1F5FAE"), C("3B4054"), C("5B6280")


def anilhas(q, x, y, z, s):
    """As anilhas de um lado da barra: a grande, a vermelha e a amarela, e a presilha."""
    for cor, r, a, b, n in ((FERRO, 0.98, 0.0, 0.34, 13), (VERMELHO, 0.74, 0.34, 0.6, 11), (AMARELO, 0.5, 0.6, 0.8, 9)):
        q.aberta("Casa", cor, kit.shape_torno, (x + s * a, y, z), (0, 0, -s * 90), perfil=[(r, 0.0), (r, b - a - 0.07), (r - 0.07, b - a)], seg=n, base=a == 0.0)


def halter(q, x, z, alto=1.72):
    """Um halter em pé, de pilar da porta."""
    q.lathe("Casa", FERRO, [(0.42, 0.0), (0.44, 0.47), (0.13, 0.55), (0.13, alto - 0.55), (0.44, alto - 0.47), (0.44, alto - 0.08), (0.36, alto)], pos=(x, 0, z), segments=8)


def casinha3():
    """A do Marombeiro: metade casa, metade academia. O telhado é o supino."""
    nome = "CasinhaCao3"
    m = Peca(nome, 1300, view=VIEW)
    q = Q(m)
    w, h, z0, z1, r = 1.95, 3.0, -1.6, 2.1, 0.3
    porta = arco(2.0, 2.4)
    parede(q, "Casa", AZUL, porta, [(-w + r, 0), (-w + r, h), (w - r, h), (w - r, 0)], z0)
    volta = [(-w + r, z0), (-w + r * 0.3, z0 + r * 0.3), (-w, z0 + r), (-w, z1 - r), (-w + r, z1), (w - r, z1), (w, z1 - r), (w, z0 + r), (w - r * 0.3, z0 + r * 0.3), (w - r, z0)]
    pele(q, "Casa", [[(x, y, z) for x, z in volta] for y in (0.0, 0.5, h)], lambda i, k: AZUL2 if i == 0 else AZUL, fecha=False, centros=[(0, y, 0.2) for y in (0, 0.5, h)])
    vao(q, "Casa", AZUL2, porta, z0, z0 + 0.4)
    dentro(q, -1.4, 1.4, 2.6, z0 + 0.4, z1 - 0.3, C("1E2A4A"), C("33436E"))
    moldura(q, AMARELO, porta, z0 - 0.02, 0.13, lados=4)
    # a laje de beirada redonda e a listra amarela
    laje = lambda d, y: [(x * d, y, z) for x, z in ((-w - 0.02, z0 + 0.15), (-w + 0.2, z0 - 0.1), (w - 0.2, z0 - 0.1), (w + 0.02, z0 + 0.15), (w + 0.02, z1 - 0.1), (w - 0.2, z1 + 0.12), (-w + 0.2, z1 + 0.12), (-w - 0.02, z1 - 0.1))]
    pele(q, "Casa", [laje(1.0, h - 0.05), laje(1.09, h + 0.03), laje(1.09, h + 0.27), laje(1.03, h + 0.36)], lambda i, k: AMARELO if i == 1 else AZUL2, pontas=(None, (0, h + 0.42, 0.2)))
    # a barra do supino, deitada nos dois apoios
    y, z = 4.5, 0.1
    for s in (-1, 1):
        q.box("Casa", FERRO2, (0.26, 1.15, 0.5), (s * 1.15, h + 0.85, z), bevel=0.06)
        q.box("Casa", FERRO2, (0.26, 0.5, 0.16), (s * 1.15, y + 0.12, z + 0.3), bevel=0.0)
        anilhas(q, s * 1.62, y, z, s)
    q.cylinder("Casa", C("D5DDEB"), 5.3, 0.1, (0, y, z), axis="X", segments=8, material="Metal")
    # os halteres dos lados da porta
    for s in (-1, 1):
        halter(q, s * 1.5, z0 - 0.42)
    # a anilha que virou janela, nos dois lados
    for s in (-1, 1):
        f = Q(q, (s * w, 1.75, 0.45), (0, 0, -s * 90))
        f.aberta("Casa", FERRO, kit.shape_torno, perfil=[(0.8, 0.0), (0.74, 0.16), (0.38, 0.18), (0.33, 0.03)], seg=12, topo=False)
        f.aberta("Casa", C("8FE6FF"), kit.shape_torno, (0, 0.04, 0), perfil=[(0.33, 0.0)], seg=9)
    # o saco de pancada, pendurado no braço de ferro
    x, z = 2.38, z0 - 0.5
    q.tube("Casa", FERRO2, [(1.7, h - 0.5, z0 + 0.1), (1.95, h - 0.12, z0 - 0.25), (x, h - 0.02, z)], 0.085, segments=5, cap_rings=1)
    q.cylinder("Casa", C("D5DDEB"), 0.34, 0.045, (x, h - 0.2, z), segments=4)
    q.lathe("Casa", VERMELHO, [(0.0, 0.0), (0.3, 0.04), (0.37, 0.16), (0.37, 1.5), (0.26, 1.66), (0.0, 1.7)], pos=(x, 0.98, z), segments=9)
    q.aberta("Casa", BRANCO, kit.shape_torno, (x, 1.66, z), perfil=[(0.382, 0.0), (0.382, 0.32)], seg=9, topo=False)
    # a toalha suada, esquecida na barra
    dobra = [(-0.8, -0.13), (-0.05, -0.14), (0.12, 0.0), (-0.05, 0.14), (-0.55, 0.13)]
    q.aberta("Casa", BRANCO, shape_retalho, frente=[[(0.1 + 0.02 * i, 4.5 + a, 0.1 + b), (0.78 - 0.02 * i, 4.5 + a, 0.1 + b)] for i, (a, b) in enumerate(dobra)], para=(0, 1, 0))
    placa(q, nome, C("F2F6FF"), 3.08, z0 - 0.42)
    return m


# ------------------------------------------------------------------------------------------------------------------------------ 4. a do Agente

GUARITA, GUARITA2, GUARITA3, FAIXA = C("363A4C"), C("23263A"), C("4E5470"), C("FFC81E")


def casinha4():
    """A do Agente: guarita de quem viu tudo e não vai contar."""
    nome = "CasinhaCao4"
    m = Peca(nome, 1300, view=VIEW)
    q = Q(m)
    w, h, z0, z1, r = 1.75, 4.05, -1.55, 1.75, 0.3
    porta = [(-0.98, 0.0), (-0.98, 2.2), (-0.86, 2.44), (-0.62, 2.55), (0.62, 2.55), (0.86, 2.44), (0.98, 2.2), (0.98, 0.0)]
    parede(q, "Casa", GUARITA, porta, [(-w + r, 0), (-w + r, h), (w - r, h), (w - r, 0)], z0)
    volta = [(-w + r, z0), (-w, z0 + r), (-w, z1 - r), (-w + r, z1), (w - r, z1), (w, z1 - r), (w, z0 + r), (w - r, z0)]
    pele(q, "Casa", [[(x, y, z) for x, z in volta] for y in (0.0, h)], GUARITA, fecha=False, centros=[(0, y, 0.1) for y in (0, h)])
    vao(q, "Casa", GUARITA2, porta, z0, z0 + 0.35)
    dentro(q, -1.35, 1.35, 2.75, z0 + 0.35, z1 - 0.3, C("171927"), C("2C3048"))
    moldura(q, GUARITA3, porta, z0 - 0.02, 0.11, lados=4)
    # o rodapé amarelo dá a volta na guarita, de batente a batente, e as listras pretas ficam nas faces retas
    k, dz = 0.055, 0.03
    pe = [(-1.1, z0 - k), (-w + r - dz, z0 - k), (-w - k, z0 + r - dz), (-w - k, z1 - r + dz), (-w + r - dz, z1 + k), (w - r + dz, z1 + k), (w + k, z1 - r + dz), (w + k, z0 + r - dz), (w - r + dz, z0 - k), (1.1, z0 - k)]
    entra = [(x * 0.965, z * 0.965) for x, z in pe]
    pele(q, "Casa", [[(x, y, z) for x, z in volta_] for y, volta_ in ((0.0, pe), (0.52, pe), (0.58, entra))], FAIXA, fecha=False, centros=[(0, 0, 0.1), (0, 0.5, 0.1), (0, 0.3, 0.1)])
    lado, frente_, fundo_ = w + k + 0.012, z0 - k - 0.012, z1 + k + 0.012
    for s in (-1, 1):
        plano(q, "Casa", GUARITA2, [[(s * lado, 0.0, z), (s * lado, 0.0, z + 0.3), (s * lado, 0.52, z + 0.56), (s * lado, 0.52, z + 0.26)] for z in (-1.16, -0.55, 0.06, 0.67)], (s, 0, 0))
        plano(q, "Casa", GUARITA2, [[(s * 1.14, 0.0, frente_), (s * 1.36, 0.0, frente_), (s * 1.43, 0.52, frente_), (s * 1.21, 0.52, frente_)]], (0, 0, -1))
    plano(q, "Casa", GUARITA2, [[(x, 0.0, fundo_), (x + 0.3, 0.0, fundo_), (x + 0.56, 0.52, fundo_), (x + 0.26, 0.52, fundo_)] for x in (-1.36, -0.76, -0.16, 0.44, 0.9)], (0, 0, 1))
    # o vidro fumê dos lados, de moldura amarela
    for s in (-1, 1):
        f = Q(q, (s * w, 2.5, 0.1), (0, -s * 90, 0))
        f.aberta("Casa", FAIXA, shape_figura, pontos=ret(2.3, 1.3, 0.3, 2), alto=0.06)
        f.aberta("Casa", C("5FA8D8"), shape_figura, pontos=ret(2.0, 1.0, 0.2, 2), alto=0.075, beira=False)
        f.aberta("Perto", C("CDEBFF"), shape_figura, (-0.45, 0.05, 0), (0, 0, -28), pontos=[(-0.09, -0.42), (0.09, -0.42), (0.09, 0.42), (-0.09, 0.42)], alto=0.085, beira=False)
    # o telhado chato que sobra em volta, com a faixa
    t = lambda d, y: [((abs(x) + d) * (1 if x > 0 else -1), y, z + (d if z > 0 else -d)) for x, z in ((-w + 0.35, z0), (w - 0.35, z0), (w, z0 + 0.35), (w, z1 - 0.35), (w - 0.35, z1), (-w + 0.35, z1), (-w, z1 - 0.35), (-w, z0 + 0.35))]
    pele(q, "Casa", [t(0.02, h - 0.06), t(0.42, h + 0.06), t(0.45, h + 0.3), t(0.3, h + 0.46)], lambda i, k: FAIXA if i == 1 else GUARITA2, pontas=(None, (0, h + 0.52, 0.1)))
    topo = h + 0.48
    # a luzinha vermelha
    q.cylinder("Casa", GUARITA3, 0.14, 0.34, (-0.95, topo + 0.05, -0.9), segments=10)
    q.dome("Casa", C("FF2B3A"), 0.26, 0.36, pos=(-0.95, topo + 0.11, -0.9), segments=9, rings=3, material="Neon")
    # a parabólica, com um osso no lugar do receptor
    q.cylinder("Casa", GUARITA3, 0.6, 0.09, (0.75, topo + 0.25, 0.55), segments=6)
    f = Q(q, (0.75, topo + 0.72, 0.5), (-52, 24, 0))
    f.lathe("Casa", C("E9EEF8"), [(0.12, -0.12), (0.62, 0.06), (0.92, 0.34), (0.86, 0.35), (0.55, 0.12), (0.0, 0.02)], segments=15)
    f.cylinder("Casa", GUARITA3, 0.62, 0.035, (0, 0.33, 0), segments=4)
    osso(Q(f, (0, 0.68, 0), (0, 0, 0)), "Casa", BRANCO, 0.46, 0.06, 0.09, seg=5, rings=3)
    # a câmera que nunca pisca, na quina
    q.tube("Casa", GUARITA3, [(-1.5, h - 0.75, z0 + 0.1), (-1.85, h - 0.72, z0 - 0.12), (-1.92, h - 0.5, z0 - 0.16)], 0.06, segments=5, cap_rings=1)
    f = Q(q, (-1.94, h - 0.32, z0 - 0.2), (14, -20, 0))
    f.box("Casa", C("E9EEF8"), (0.4, 0.38, 0.78), (0, 0, 0), bevel=0.08)
    f.box("Casa", GUARITA3, (0.48, 0.07, 0.9), (0, 0.22, -0.06), bevel=0.02)
    f.cylinder("Casa", GUARITA2, 0.16, 0.16, (0, -0.01, -0.44), axis="Z", segments=10)
    f.dome("Casa", C("5FC8FF"), 0.115, 0.05, pos=(0, -0.01, -0.52), rot=(-90, 0, 0), segments=8, rings=1)
    f.sphere("Casa", C("FF2B3A"), 0.05, pos=(0.13, 0.12, -0.4), segments=5, rings=3, material="Neon")
    # o teclado da porta, que só abre com a pata certa
    f = Q(q, (-1.4, 1.5, z0 - 0.02), (0, 0, 0))
    f.box("Casa", GUARITA3, (0.44, 0.62, 0.1), (0, 0, 0), bevel=0.04)
    f.aberta("Perto", C("63F0C8"), shape_figura, (0, -0.09, -0.052), pontos=ret(0.2, 0.17, 0.06, 1), alto=0.012, beira=False, material="Neon")
    for x, y in ((-0.12, 0.06), (0.0, 0.12), (0.12, 0.06)):
        f.aberta("Perto", C("63F0C8"), shape_figura, (x, y, -0.052), pontos=ret(0.09, 0.11, 0.03, 1), alto=0.012, beira=False, material="Neon")
    # a cancela levantada do lado
    q.box("Casa", GUARITA3, (0.42, 1.2, 0.42), (2.42, 0.6, z0 - 0.25), bevel=0.07)
    base, dire = Vector((2.42, 1.15, z0 - 0.5)), Vector((0.05, 1.0, 0.0)).normalized()
    for i in range(5):
        p = base + dire * (0.28 + 0.56 * i)
        q.box("Casa", FAIXA if i % 2 == 0 else GUARITA2, (0.2, 0.56, 0.12), tuple(p), rot=(0, 0, -2.9), bevel=0.0)
    # as telas acesas lá dentro
    for x, y, cor in ((-0.42, 1.55, C("63F0C8")), (0.42, 1.55, C("5FC8FF"))):
        q.aberta("Perto", cor, shape_figura, (x, y, z1 - 0.32), pontos=ret(0.72, 0.5, 0.08, 1), alto=0.03, beira=False, material="Neon")
    placa(q, nome, C("F4F6FF"), 3.2, z0 - 0.2)
    return m


# ------------------------------------------------------------------------------------------------------------------------ 5. a do Três Cabeças

PEDRA, PEDRA2, PEDRA3, TELHA5, TAPETE = C("8659D1"), C("5E3AA3"), C("9A72DE"), C("4B2C8C"), C("E8447A")
OSSINHO = [(-0.2, -0.07), (-0.3, -0.2), (-0.44, -0.17), (-0.46, -0.05), (-0.42, 0.0), (-0.46, 0.05), (-0.44, 0.17), (-0.3, 0.2), (-0.2, 0.07),
           (0.2, 0.07), (0.3, 0.2), (0.44, 0.17), (0.46, 0.05), (0.42, 0.0), (0.46, -0.05), (0.44, -0.17), (0.3, -0.2), (0.2, -0.07)]


def tocha(q, x, y, z):
    """A tocha de ouro com o fogo aceso."""
    q.lathe("Casa", OURO, [(0.0, -0.04), (0.09, 0.06), (0.1, 0.45), (0.22, 0.62), (0.22, 0.72), (0.0, 0.68)], pos=(x, y, z), segments=6, material="Metal")
    q.lathe("Casa", C("FF7A1A"), [(0.1, 0.0), (0.19, 0.13), (0.16, 0.32), (0.06, 0.52), (0.0, 0.66)], pos=(x, y + 0.66, z), segments=7, material="Neon")
    q.lathe("Casa", C("FFE14D"), [(0.06, 0.0), (0.1, 0.12), (0.0, 0.36)], pos=(x, y + 0.67, z - 0.12), segments=5, material="Neon")


def casinha5():
    """A do Três Cabeças: um castelinho com uma porta para cada opinião."""
    nome = "CasinhaCao5"
    m = Peca(nome, 1600, view=VIEW)
    q = Q(m)
    z0, z1, lado, meio = -1.35, 2.15, 2.48, 1.06
    # as três portas: a do meio avança
    for x, w, h, meia, alto, z in ((0.0, 1.52, 2.3, meio, 4.1, z0 - 0.35), (-1.76, 0.98, 1.62, 0.72, 2.7, z0), (1.76, 0.98, 1.62, 0.72, 2.7, z0)):
        porta = arco(w, h, n=8 if x == 0 else 6, x=x)
        parede(q, "Casa", PEDRA, porta, [(x - meia, 0), (x - meia, alto), (x + meia, alto), (x + meia, 0)], z, x=x)
        vao(q, "Casa", PEDRA2, porta, z, z + 0.4)
        dentro(q, x - w / 2 - 0.02, x + w / 2 + 0.02, h + 0.05, z + 0.4, z + (2.2 if x == 0 else 1.28), C("2A1740"), C("43256A"))
        moldura(q, OURO, porta, z - 0.02, 0.1, lados=4, material="Metal")
    # a torre do meio e as alas
    for x, alto, za, zb in ((meio, 4.1, z0 - 0.35, 0.9), (lado, 2.7, z0, z1)):
        pele(q, "Casa", [[(-x, y, za), (-x, y, zb), (x, y, zb), (x, y, za)] for y in (0.0, alto)], PEDRA, fecha=False, centros=[(0, y, 0) for y in (0, alto)])
    plano(q, "Casa", PEDRA2, [[(-lado, 2.7, z0), (lado, 2.7, z0), (lado, 2.7, z1), (-lado, 2.7, z1)]], (0, 1, 0))
    # as pedras que aparecem na parede
    pedra = lambda pts: [Vector(p) for p in pts]
    for x, y, a in ((-0.86, 0.5, 0.3), (0.88, 1.0, 0.28), (-2.3, 2.2, 0.26), (1.32, 2.28, 0.4), (2.3, 0.6, 0.22), (-1.3, 2.05, 0.3)):
        z = z0 - 0.363 if abs(x) < meio else z0 - 0.013
        plano(q, "Casa", PEDRA3, [[(x - a / 2, y, z), (x + a / 2, y, z), (x + a / 2, y + 0.2, z), (x - a / 2, y + 0.2, z)]], (0, 0, -1))
    for s in (-1, 1):
        plano(q, "Casa", PEDRA3, [[(s * (lado + 0.013), y, z), (s * (lado + 0.013), y, z + 0.46), (s * (lado + 0.013), y + 0.24, z + 0.46), (s * (lado + 0.013), y + 0.24, z)] for y, z in ((0.5, -0.9), (1.5, -0.55), (2.1, -1.1), (0.9, -0.2))], (s, 0, 0))
    # a faixa e os dentes do castelo
    q.box("Casa", PEDRA2, (2.42, 0.3, 2.62), (0, 4.15, -0.4), bevel=0.07)
    for x, z in ((-0.92, z0 - 0.28), (0.0, z0 - 0.28), (0.92, z0 - 0.28), (-0.92, 0.62), (0.92, 0.62)):
        q.box("Casa", PEDRA, (0.56, 0.55, 0.48), (x, 4.54, z), bevel=0.08 if z < 0 else 0.0)
    for s in (-1, 1):
        q.box("Casa", PEDRA2, (1.4, 0.24, 0.42), (s * 1.84, 2.78, z0 + 0.08), bevel=0.06)
    # as duas torres redondas de telhado pontudo, com a janelinha acesa
    for s in (-1, 1):
        q.aberta("Casa", PEDRA, kit.shape_torno, (s * 1.86, 0, 0.75), perfil=[(0.78, 0.0), (0.7, 3.36), (0.84, 3.6), (0.84, 3.92)], seg=10, topo=False)
        q.aberta("Casa", TELHA5, kit.shape_torno, (s * 1.86, 3.86, 0.75), perfil=[(0.94, 0.0), (0.9, 0.14), (0.4, 1.05), (0.0, 1.95)], seg=10, base=True)
        q.sphere("Casa", OURO, 0.13, pos=(s * 1.86, 5.84, 0.75), segments=6, rings=3, material="Metal")
        q.aberta("Casa", C("FFD95A"), shape_figura, (s * 1.86, 2.96, 0.05), pontos=arco(0.36, 0.62, n=4), alto=0.03, beira=False, material="Neon")
    # o osso de ouro no alto da torre
    osso(Q(q, (0, 5.0, z0 - 0.2), (0, 0, 0)), "Casa", OURO, 1.1, 0.11, 0.17, seg=7, rings=4)
    q.cylinder("Casa", OURO, 0.5, 0.06, (0, 4.68, z0 - 0.2), segments=5, material="Metal")
    # o estandarte com o osso, na parede de trás
    plano(q, "Casa", TAPETE, [[(-0.62, 2.5, z1 + 0.02), (0.62, 2.5, z1 + 0.02), (0.62, 0.95, z1 + 0.05), (0.0, 0.6, z1 + 0.05), (-0.62, 0.95, z1 + 0.05)]], (0, 0, 1))
    q.cylinder("Casa", OURO, 1.6, 0.06, (0, 2.5, z1 + 0.05), axis="X", segments=5, material="Metal")
    q.aberta("Casa", OURO, shape_figura, (0, 1.6, z1 + 0.05), (0, 180, 0), pontos=OSSINHO, alto=0.03, beira=False)
    # as tochas, entre as portas
    for s in (-1, 1):
        tocha(q, s * 1.18, 1.3, z0 - 0.3)
    # o tapete
    pele(q, "Casa", [[(-0.7, 0.03, z), (-0.58, 0.05, z), (0.58, 0.05, z), (0.7, 0.03, z)] for z in (z0 + 0.1, -2.85)], lambda i, k: TAPETE if k == 1 else OURO, fecha=False, centros=[(0, -4, -2)] * 2)
    placa(q, nome, C("FFF3D6"), 3.2, z0 - 0.62, borda=OURO)
    return m


def build():
    return [casinha0(), casinha1(), casinha2(), casinha3(), casinha4(), casinha5()]


if __name__ == "__main__":
    lp.run(build)
