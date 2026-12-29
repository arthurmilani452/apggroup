"""As sete armas de sempre nos oito minérios da base (Shared/LevelBook, Ores): Soco, Chinelo, Taco de Madeira, Pé de Cabra, Estilingue, Taco de Alumínio
e Pistola. As três de atirar que chegaram com elas moram no ArmasMinerioTiro.py; o pincel das duas é o ArmasMinerioKit.py.

A pega, o eixo e o alcance são os da arma de hoje em todos os degraus: a origem no Handle, em pé no +Y (tacos, pé de cabra, estilingue) ou com a ponta para
-Z (chinelo, pistola). Os modelos de sempre (Chinelo, TacoMadeira...) e os Rara* ficam como estão: estes têm nomes novos, Arma<Id><degrau>, de 1 (Madeira)
a 8 (Diamante). Cada degrau é uma ideia, e o que faz a arma ser ela não sai: a fita vermelha do taco de madeira, a barra vermelha do pé de cabra, o
elástico laranja, a pega preta com as faixas amarela e vermelha do taco de alumínio e a boca laranja da pistola.
  Soco          1 os toquinhos  2 o pedregulho  3 a manopla  4 o soco-foguete  5 a luva de campeão  6 o ouriço  7 o coração de asas  8 os anéis
  Chinelo       1 o tamanco  2 a laje com cipó  3 a ferradura  4 a lancha  5 o sapato do sultão  6 a folha  7 o chinelo alado  8 o sapatinho de cristal
  TacoMadeira   1 o galho torto  2 a pedra amarrada  3 as cintas  4 a espiral  5 o taco do rei  6 a raiz  7 o parafuso doce  8 o cristal comprido
  PeDeCabra     1 a bengala de galho  2 o bico de pedra  3 o de oficina  4 o hidráulico  5 a bengala do cavalheiro  6 o louva-a-deus  7 a cobra-coral  8 a picareta de gelo
  Estilingue    1 a forquilha  2 os chifres de pedra  3 o encanamento  4 o de mola  5 a lira  6 a galhada  7 o coração de morcego  8 a coroa
  TacoAluminio  1 a tora  2 a coluna  3 o parafusão  4 o foguete  5 o abacaxi  6 o cacto  7 a rosa  8 o cetro
  Pistola       1 a de rolha  2 a da caverna  3 a maria-fumaça  4 a de raio  5 a lâmpada mágica  6 o camaleão  7 o dragãozinho  8 a de floco de neve

O SOCO É UMA LUVA: a origem é o RightGripAttachment, os nós dos dedos olham para -Z e o polegar para +Y. Ela veste a mão inteira do boneco (1 x 1 x 0,3) e
é igual dos dois lados (x e -x), para a mesma malha servir na mão direita e na esquerda. O punho acaba em z = 0,6, no antebraço.
No estilingue, Band, Pouch e Stone são os rótulos que o jogo esconde quando ele mesmo estica o elástico (WeaponFX), e nada mais fica entre as pontas.

Rodar: python3 avenida/art/blender/build_all.py ArmasMinerio"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import ArmasMinerioKit as k  # noqa: E402
import lowpoly as lp  # noqa: E402
from ArmasMinerioKit import (C, M, Arma, Vector, anel, aro, aro_livre, bola, brilhante, cano, coracao, coroa, corda, cristal, curve, espiral, estrelinha, folha, lapidada, moeda,  # noqa: E402
                             gatilho, octogono, olho, onde, pano, para_dentro, pedra, pele, pena, punho, rebite, torno, tubo, veio)

FRENTE = (0, 0, -1)
VISTA = dict(Soco=(1.25, 0.6, -1.3), Chinelo=(1.0, 1.25, -0.95), TacoMadeira=(0.9, 0.35, -1.2), PeDeCabra=(1.4, 0.45, -0.75), Estilingue=(0.55, 0.35, -1.4),
             TacoAluminio=(0.9, 0.35, -1.2), Pistola=(1.5, 0.55, -0.85))
GELO3 = C("3E78A8")  # o azul fundo das pegas do diamante


# --------------------------------------------------------------------------------------------------------------------------------- o Soco


def luva(m, cor, perfil, n=14, e=3.0, pontas=(True, True), label="Luva", cz=0.0):
    """O corpo de uma luva: perfil [(meia largura, meia altura, z), ...] do pulso para a frente."""
    aneis = [[(x, y * h / w, z) for x, z_, y in anel(w, 0, n, e, giro=180 / n)] for w, h, z in perfil]
    a, b = perfil[0][2], perfil[-1][2]
    pele(m, label, cor, aneis, ((0, 0, a - 0.02) if pontas[0] else None, (0, 0, b - (perfil[-1][0] * 0.12)) if pontas[1] else None))


def dedos(m, cor, r=0.165, meia=0.42, z=-0.42, n=8, label="Dedo"):
    """Os quatro dedos fechados: rolos deitados, um em cima do outro."""
    for y in (0.4, 0.14, -0.13, -0.38):
        tubo(m, label, cor, [(-meia, y, z), (0, y, z - 0.02), (meia, y, z)], [r * 0.94, r, r * 0.94], n=n)


def soco1(m):
    """Os toquinhos: uma barriquinha de ripas veste a mão, e quatro tocos de lenha amarrados fazem os dedos."""
    A, B, D = k.TOM[1]
    aneis = [[(x, y, z) for x, z_, y in anel(r, 0, 16, 3.2, giro=11.25)] for r, z in ((0.63, 0.62), (0.68, 0.2), (0.61, -0.22))]
    pele(m, "Ripa", lambda i, j: B if j % 4 == 1 else A, aneis, ((0, 0, 0.56), (0, 0, -0.22)))
    for z, r in ((0.44, 0.66), (-0.06, 0.655)):
        aneis = [[(x, y, z + w) for x, z_, y in anel(q, 0, 14, 3.2)] for q, w in ((r - 0.02, 0.06), (r + 0.045, 0), (r - 0.02, -0.06))]
        pele(m, "Corda", k.CORDA, aneis)
    for i, (y, r, meia, g) in enumerate(((0.42, 0.17, 0.5, 4), (0.12, 0.185, 0.54, -5), (-0.18, 0.17, 0.5, 3), (-0.44, 0.15, 0.44, -6))):
        with m.em((0.03 * (-1) ** i, y, -0.36), (0, 2 * g, g)):
            tubo(m, "Ripa", lambda a, j: B if a in (0, 3) else A if i % 2 else D, [(-meia, 0, 0), (-0.1, 0.01, -0.01), (meia, 0, 0)], [r, r * 1.05, r * 0.96], n=8, pontas=-1)
    with m.em((0, 0.66, -0.12), (84, 0, 8)):  # o polegar
        tubo(m, "Ripa", lambda a, j: B if a in (0, 2) else A, [(0, -0.34, 0), (0, 0.28, 0)], [0.17, 0.15], n=8, pontas=-1)
    tubo(m, "Corda", k.CORDA, [(0.02, -0.62, -0.32), (0.05, -0.3, -0.56), (0.0, 0.1, -0.6), (-0.04, 0.44, -0.55), (0, 0.66, -0.34)], 0.05, n=5, pontas=0)
    folha(m, "Folha", k.FOLHA, (0.1, 0.8, 0.02), (0.6, 0.6, 0.35), 0.36, 0.24)


def soco2(m):
    """O pedregulho: quatro pedras roladas fazem os dedos, outra é o polegar, e o pulso vai enrolado em corda."""
    A, B, D = k.TOM[2]
    with m.em((0, 0, 0.05), (90, 0, 0)):
        pedra(m, "Pedra", A, (0, 0, 0), (0.68, 0.44, 0.67), 7, n=12, voltas=4, e=3.4, bruto=0.035)
    for i, (y, x, c) in enumerate(((0.47, 0.5, B), (0.16, 0.6, A), (-0.17, 0.56, B), (-0.48, 0.46, D))):
        pedra(m, "Pedra", c, (0.02 * (-1) ** i, y, -0.42), (x, 0.2, 0.27), 11 + i, n=10, voltas=4, e=2.3, bruto=0.04, giro=(6 * (-1) ** i, 0, 5 * (-1) ** (i + 1)))
    pedra(m, "Pedra", D, (0, 0.74, -0.16), (0.23, 0.2, 0.38), 21, n=9, voltas=4, bruto=0.05, giro=(-8, 0, 0))
    voltas = [(0.6, 0.3)] + [(q, 0.34 + 0.1 * i + w) for i in range(3) for q, w in ((0.71, 0.05), (0.65, 0.1))]
    aneis = [[(x, y + 0.02 * x, z) for x, z_, y in anel(q, 0, 13, 3.0)] for q, z in voltas]
    pele(m, "Corda", lambda i, j: C("C9A66C") if i in (2, 3) else k.CORDA, aneis, (None, (0, 0, 0.62)))
    bola(m, "Musgo", k.MUSGO, (0.46, 0.5, 0.12), 0.24, 7, 3, (0.9, 0.5, 1.2), (0, 0, -42))


def soco3(m):
    """A manopla da caldeira: chapas de ferro uma por cima da outra, a gola de cobre rebitada e um rebite gordo em cada nó de dedo."""
    A, B, D = k.TOM[3]
    luva(m, lambda i, j: (B, B, D, A, D, A)[i] if 0 <= i < 6 else D,
         [(0.68, 0.68, 0.64), (0.72, 0.72, 0.56), (0.64, 0.64, 0.4), (0.67, 0.67, 0.24), (0.6, 0.6, 0.08), (0.65, 0.65, -0.06), (0.56, 0.56, -0.3)], 14, 3.2)
    for i in range(6):
        a = math.radians(60 * i + 30)
        rebite(m, "Cobre", B, (0.735 * math.cos(a), 0.735 * math.sin(a), 0.5), (math.cos(a), math.sin(a), 0), 0.07, n=5)
    dedos(m, A, 0.165, 0.42, -0.4, n=8)
    for y in (0.4, 0.14, -0.13, -0.38):
        for x in (-0.2, 0.2):
            rebite(m, "Cobre", B, (x, y, -0.555), (0, 0, -1), 0.09, 0.85, n=6)
    tubo(m, "Dedo", A, [(0, 0.66, 0.22), (0, 0.72, -0.1), (0, 0.64, -0.4)], [0.17, 0.19, 0.16], n=8, pontas=2)
    torno(m, "Cobre", B, [(0.15, -0.05), (0.215, -0.02), (0.215, 0.03), (0.15, 0.06)], 8, onde((0, 0.7, 0.02), (0, 0.1, -1)))


def soco4(m):
    """O soco-foguete: branco e liso, com um foguetinho de cada lado, a janelinha azul em cima da mão e os dedos com junta de borracha."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    luva(m, lambda i, j: (k.FUME, k.FUME, B, B, A)[i] if 0 <= i < 5 else k.FUME, [(0.62, 0.62, 0.66), (0.66, 0.66, 0.58), (0.61, 0.61, 0.46), (0.67, 0.67, 0.3), (0.68, 0.68, -0.02), (0.56, 0.58, -0.3)], 16, 2.9)
    tubo(m, "Junta", k.FUME, [(0, 0.5, -0.36), (0, -0.48, -0.36)], 0.22, n=8, pontas=2)
    dedos(m, B, 0.168, 0.4, -0.44, n=9)
    tubo(m, "Dedo", B, [(0, 0.68, 0.16), (0, 0.74, -0.12), (0, 0.66, -0.42)], [0.18, 0.19, 0.16], n=9, pontas=(0, 2))
    for s in (-1, 1):  # os foguetes
        cano_z(m, "Aco", [D, A, A, B, B], [(0.12, 0.62), (0.2, 0.5), (0.2, 0.3), (0.2, -0.02), (0.13, -0.2), (0, -0.3)], (s * 0.8, 0, 0), 10)
        cano_z(m, "Fogo", k.LARANJA, [(0, 0.98), (0.1, 0.72), (0.13, 0.58)], (s * 0.8, 0, 0), 8)
        for g in (0, 180):
            pena(m, "Junta", k.FUME, [(s * 0.8, v * math.cos(math.radians(g)), z) for v, z in ((0.12, 0.24), (0.24, 0.36), (0.36, 0.5), (0.44, 0.64), (0.46, 0.72))], 0.26, 0.07, larguras=(1.0, 1.0, 0.7), n=4)
        torno(m, "Janela", [D, k.AGUA, k.AGUA], [(0.19, -0.03), (0.19, 0.05), (0.12, 0.09), (0, 0.11)], 9, onde((s * 0.42, 0.55, 0.12), (s * 0.75, 0.75, 0)))


def cano_z(m, label, cor, perfil, c, n=10):
    """Um torno deitado no eixo Z: perfil [(raio, z), ...], numa ponta ou na outra primeiro."""
    if perfil[0][1] < perfil[-1][1]:
        perfil, cor = perfil[::-1], cor[::-1] if isinstance(cor, list) else cor
    torno(m, label, cor, [(r, -z) for r, z in perfil], n, onde(c, FRENTE))


def soco5(m):
    """A luva de campeão: a luva de boxe de ouro, com punho de veludo, cadarço, e a placa do cinturão de campeão dos dois lados."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    perfil = [(0.67, 0.67, 0.74), (0.71, 0.71, 0.68), (0.68, 0.68, 0.58), (0.65, 0.65, 0.34), (0.67, 0.67, 0.27), (0.68, 0.68, 0.12), (0.76, 0.74, -0.2), (0.7, 0.68, -0.54), (0.44, 0.44, -0.78)]
    luva(m, lambda i, j: (B, k.VINHO, k.VINHO, B, A, A, A, A)[i] if 0 <= i < 8 else A if i > 0 else D, perfil, 18, 2.8)

    def na_pele(x, y, fora=0.0):
        """O ponto da frente da luva em (x, y), um tiquinho para fora."""
        for (w0, h0, z0), (w1, h1, z1) in zip(perfil[6:], perfil[7:] + [(0.02, 0.02, -0.84)]):
            c0, c1 = ((abs(x / w) ** 2.8 + abs(y / h) ** 2.8) ** (1 / 2.8) for w, h in ((w0, h0), (w1, h1)))
            if c0 <= 1 <= c1:
                return (x, y, z0 + (z1 - z0) * (1 - c0) / (c1 - c0) - fora)
        return (x, y, perfil[-1][2])
    # o polegar, o vinco da palma fechada e a estrela
    tubo(m, "Luva", A, [(0, 0.56, 0.26), (0, 0.88, 0.05), (0, 0.97, -0.24), (0, 0.86, -0.52)], [0.17, 0.22, 0.23, 0.19], n=10, pontas=(0, 3))
    tubo(m, "Vinco", D, [na_pele(x, -0.12 - 0.05 * abs(x), 0.012) for x in (-0.69, -0.6, -0.42, -0.2, 0.0, 0.2, 0.42, 0.6, 0.69)], [0.02, 0.035, 0.04, 0.04, 0.04, 0.04, 0.04, 0.035, 0.02], n=5, pontas=1)
    for x in (-0.36, 0.36):  # a costura
        tubo(m, "Vinco", D, [na_pele(x, y, 0.004) for y in (-0.16, -0.32, -0.46)], [0.035, 0.03, 0.015], n=5, pontas=1)
    estrelinha(m, "Ouro", B, na_pele(0, 0.27, 0.01), (0, 0.24, -1), 0.24, 0.3, giro=90)
    for i in range(3):  # o cadarço, embaixo do pulso
        for s in (-1, 1):
            tubo(m, "Cadarco", k.CREME, [(-0.2 * s, -0.67, 0.6 - 0.09 * i), (0.2 * s, -0.67, 0.52 - 0.09 * i)], 0.035, n=4, pontas=0)
    for s in (-1, 1):
        with m.em((s * 0.69, 0.02, 0.18), para=(s, 0, 0)):  # a placa do cinturão
            torno(m, "Ouro", [B, B, B, k.VINHO, k.VINHO], [(0.34, -0.04), (0.38, 0.03), (0.35, 0.09), (0.28, 0.1), (0.25, 0.06), (0, 0.06)], 14)
            estrelinha(m, "Ouro", B, (0, 0.06, 0), (0, 1, 0), 0.24, 0.3)


def soco6(m):
    """O ouriço: a mão entra num arbusto de cristais que crescem para trás, e em cada dedo vai uma esmeralda lapidada."""
    T = A, B, D = k.TOM[6]
    luva(m, lambda i, j: (k.JOIA, k.JOIA, D, D, D)[i] if 0 <= i < 5 else D, [(0.64, 0.64, 0.62), (0.68, 0.68, 0.57), (0.67, 0.67, 0.46), (0.64, 0.64, 0.3), (0.66, 0.66, 0.0), (0.56, 0.58, -0.32)], 14, 3.0)
    dedos(m, D, 0.17, 0.42, -0.4, n=8)
    for y in (0.4, 0.13, -0.13, -0.38):
        lapidada(m, "Pedra", T, octogono(0.7, 0.24, 0.32), (0, y, -0.52), (0, 0, -1), 0.13, 0.6)
    tubo(m, "Dedo", D, [(0, 0.62, 0.2), (0, 0.7, -0.1), (0, 0.62, -0.38)], [0.17, 0.19, 0.16], n=8, pontas=(0, 2))
    lapidada(m, "Pedra", T, octogono(0.24, 0.34, 0.3), (0, 0.84, -0.12), (0, 1, 0), 0.1, 0.6)
    for s in (-1, 1):  # os espinhos
        for y, z, h, r in ((0.0, -0.06, 0.78, 0.2), (0.37, 0.0, 0.64, 0.17), (-0.37, 0.0, 0.64, 0.17), (0.19, 0.34, 0.66, 0.16), (-0.19, 0.34, 0.66, 0.16)):
            cristal(m, "Pedra", T if (z > 0.1) == (y > 0) or y == 0 else (B, B, A), (s * 0.56, y * 1.1, z), (s * 0.85, y * 0.8, 0.72), h, r, 5)
    for x, z, h in ((0.32, 0.1, 0.6), (-0.32, 0.1, 0.6), (0.0, 0.34, 0.64)):
        cristal(m, "Pedra", T, (x, 0.58, z), (x, 0.9, 0.75), h, 0.16, 5)


def soco7(m):
    """O coração de asas: a luva de rubi com um coração lapidado de cada lado, os nós de ouro e um par de asinhas saindo do punho."""
    T = A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    luva(m, lambda i, j: (J, J, D, J, A, A, A)[i] if 0 <= i < 7 else A if i > 0 else D,
         [(0.64, 0.64, 0.66), (0.67, 0.67, 0.62), (0.67, 0.67, 0.56), (0.66, 0.66, 0.5), (0.66, 0.66, 0.36), (0.66, 0.66, 0.2), (0.72, 0.7, -0.12), (0.6, 0.62, -0.42)], 15, 2.7)
    dedos(m, A, 0.18, 0.44, -0.46, n=9)
    for y in (0.4, 0.14, -0.13, -0.38):
        lapidada(m, "Rubi", (B, B, A), octogono(0.34, 0.22, 0.32), (0, y, -0.61), FRENTE, 0.1, 0.55)
    tubo(m, "Dedo", A, [(0, 0.62, 0.2), (0, 0.76, -0.06), (0, 0.72, -0.4)], [0.17, 0.2, 0.18], n=9, pontas=(0, 2))
    for s in (-1, 1):
        lapidada(m, "Rubi", T, coracao(0.4, 7), (s * 0.69, 0.02, -0.1), (s, 0, 0), 0.18, 0.5)
        for i, (y, sobe, comp, larg) in enumerate(((0.26, 0.5, 0.92, 0.3), (0.1, 0.24, 0.8, 0.28), (-0.06, 0.02, 0.62, 0.26))):
            p = [(s * (0.6 + 0.3 * t * comp), y + sobe * t ** 1.3, 0.36 + comp * t) for t in (0, 0.3, 0.66, 0.93, 1.0)]
            pena(m, "Asa", B if i % 2 == 0 else A, p, larg * 1.2, 0.14, lado=(s, 0, -0.35))


def soco8(m):
    """Os anéis: a mão de gelo cheia de brilhante: um anel gigante em cada dedo, e o punho é uma coroa de ouro com pontas de cristal."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    luva(m, lambda i, j: (J, J, J, GELO3, A, A)[i] if 0 <= i < 6 else GELO3, [(0.62, 0.62, 0.58), (0.7, 0.7, 0.54), (0.7, 0.7, 0.4), (0.62, 0.62, 0.36), (0.64, 0.64, 0.2), (0.68, 0.68, -0.04), (0.56, 0.58, -0.34)], 15, 2.9)
    dedos(m, A, 0.175, 0.42, -0.42, n=9)
    for y in (0.42, 0.14, -0.14, -0.4):
        aro(m, "Ouro", J, 0.18, 0.05, (0, y, -0.42), (1, 0, 0), 10, 4, achata=2.2)
        brilhante(m, "Brilhante", T, (0, y, -0.66), FRENTE, 0.2 if abs(y) < 0.3 else 0.17, 8, True, 0.5, 0.55)
    tubo(m, "Dedo", A, [(0, 0.62, 0.2), (0, 0.72, -0.1), (0, 0.66, -0.4)], [0.17, 0.2, 0.17], n=9, pontas=(0, 2))
    brilhante(m, "Brilhante", T, (0, 0.92, -0.1), (0, 1, -0.1), 0.2, 8, True, 0.5, 0.55)
    coroa(m, "Brilhante", T, (0, 0, 0.44), (0, 0, 1), 0.68, (0.74, 0.5), abre=28, larg=0.38, n=10, fundo=0.6)
    for s in (-1, 1):
        lapidada(m, "Brilhante", T, octogono(0.44, 0.44, 0.3), (s * 0.66, 0.02, -0.02), (s, 0, 0), 0.16, 0.55)


# ------------------------------------------------------------------------------------------------------------------------------ o Chinelo

# meia largura da sola ao longo do pé (z: bico -0,85 -> calcanhar 0,85), a do Chinelo.py
PE = [(-0.85, 0.0), (-0.82, 0.18), (-0.72, 0.33), (-0.55, 0.415), (-0.35, 0.42), (-0.12, 0.375), (0.12, 0.31), (0.38, 0.32), (0.6, 0.325), (0.76, 0.25), (0.84, 0.11)]


def solado(meias=None, fim=0.86):
    """O contorno da sola, em pontos (x, z), da ponta do dedão até o calcanhar e de volta."""
    meias = meias or PE
    return [(0.0, meias[0][0])] + [(w, z) for z, w in meias[1:]] + [(0.0, fim)] + [(-w, z) for z, w in reversed(meias[1:])]


def sola(m, cor, contorno, camadas, label="Sola", sobe=None, topo=0.0):
    """A sola em camadas: [(escala, y, cor da parede até a próxima), ...] de baixo para cima; a última cor é a de cima. sobe(z): quanto a sola levanta ali."""
    sobe = sobe or (lambda z: 0.0)
    aneis = [[(x * s, y + sobe(z), z * (1 - (1 - s) * 0.5)) for x, z in contorno] for s, y, _ in camadas]
    cores = [c for _, _, c in camadas]
    zm = 0.05
    pele(m, label, lambda i, j: cor if i < 0 else cores[i], aneis, ((0, camadas[0][1] + sobe(zm), zm), (0, camadas[-1][1] + sobe(zm) + topo, zm)))


TIRA = [(0, 0.26, -0.44), (0.12, 0.33, -0.33), (0.25, 0.32, -0.14), (0.335, 0.22, 0.0), (0.345, 0.0, 0.07)]


def tiras(m, cor, r=0.07, n=7, oval=0.7, pts=TIRA, pino=None, label="Tira", liso=2, dy=0.0):
    """As duas tiras do V e o pino entre os dedos."""
    for s in (-1, 1):
        tubo(m, label, cor, [(s * x, y + dy, z) for x, y, z in pts], r, n=n, liso=liso, pontas=0, oval=oval)
    tubo(m, label, pino or cor, [(0, 0.02 + dy, -0.45), (0, 0.27 + dy, -0.44)], [r * 0.75, r * 1.25], n=n, pontas=(0, 2))


def chinelo1(m):
    """O tamanco: uma tábua torta com dois calços embaixo, os veios da madeira e a tira de corda com um nó."""
    A, B, D = k.TOM[1]
    torta = [(x + 0.03 * math.sin(z * 4), z) for x, z in solado()]
    sola(m, D, torta, [(0.96, -0.09, A), (1.0, -0.06, A), (1.0, 0.05, B), (0.94, 0.09, B)])
    for z, w, g in ((-0.45, 0.36, 3), (0.14, 0.3, -4)):
        m.slab("Calco", D, lp.rounded_outline([(-w, -0.32), (w, -0.32), (w * 0.94, -0.06), (-w * 0.94, -0.06)], 0.07, 1), 0.2, (0, 0, z), (0, g, 0), plane="XY", bevel=0.03, segments=1)
    for x, z0, z1 in ((-0.2, 0.62, 0.1), (0.16, 0.7, 0.24), (0.02, -0.02, -0.34), (0.24, -0.3, -0.62), (-0.24, -0.36, -0.7)):  # os veios
        tubo(m, "Sola", A, [(x, 0.085, z0), (x + 0.03, 0.09, (z0 + z1) / 2), (x - 0.01, 0.085, z1)], [0.012, 0.024, 0.012], n=4, pontas=1)
    trança = lambda i, j: k.CORDA if (i + j) % 3 else C("C9A66C")  # noqa: E731
    for s in (-1, 1):
        tubo(m, "Tira", trança, [(s * x, y, z) for x, y, z in TIRA], 0.07, n=6, liso=2, pontas=0, torce=20)
        bola(m, "Tira", k.CORDA, (s * 0.37, 0.05, 0.08), 0.1, 6, 3)
    bola(m, "Tira", k.CORDA, (0, 0.28, -0.45), 0.12, 7, 4)
    tubo(m, "Tira", k.CORDA, [(0, 0.02, -0.46), (0, 0.26, -0.45)], 0.055, n=6, pontas=0)


def chinelo2(m):
    """A laje: duas lascas de pedra chata, uma em cima da outra, e a tira é um cipó com folhas."""
    A, B, D = k.TOM[2]
    quina = [(-0.02, -0.86), (0.2, -0.8), (0.36, -0.62), (0.43, -0.34), (0.34, -0.08), (0.36, 0.2), (0.33, 0.52), (0.28, 0.76), (0.08, 0.86), (-0.16, 0.83), (-0.34, 0.66), (-0.31, 0.3), (-0.36, 0.0), (-0.44, -0.3), (-0.4, -0.56), (-0.24, -0.78)]
    sola(m, D, quina, [(0.93, -0.12, D), (1.0, -0.08, D), (0.97, 0.0, D), (0.93, 0.0, B), (0.95, 0.05, B), (0.88, 0.1, B)])
    for x, z, w, h in ((0.2, 0.42, 0.12, 0.2), (-0.18, -0.6, 0.14, 0.12), (0.05, 0.05, 0.1, 0.16)):  # as lascas
        pedra(m, "Sola", A, (x, 0.09, z), (w, 0.035, h), 4 + int(10 * abs(x)), n=7, voltas=3)
    tiras(m, k.FOLHA, 0.06, 6, 1.0)
    for x, y, z, d in ((0.26, 0.36, -0.14, (0.8, 0.5, -0.3)), (-0.26, 0.36, -0.14, (-0.8, 0.5, -0.3)), (0.12, 0.38, -0.33, (0.5, 0.8, 0.6)), (-0.32, 0.26, 0.0, (-0.9, 0.3, 0.6))):
        folha(m, "Tira", k.MUSGO if x < 0 else k.FOLHA, (x, y - 0.03, z), d, 0.34, 0.22)
    pedra(m, "Sola", A, (0, 0.31, -0.45), (0.14, 0.11, 0.13), 9, n=8, voltas=4)
    bola(m, "Tira", k.MUSGO, (-0.3, 0.0, 0.5), 0.17, 7, 3, (0.7, 0.5, 1.3))


def chinelo3(m):
    """A ferradura: a sola de ferro ferrada com uma ferradura de cobre, pregada em volta, e a tira de couro com fivela."""
    A, B, D = k.TOM[3]
    sola(m, D, solado(), [(0.97, -0.17, D), (1.03, -0.13, A), (1.03, 0.0, A), (0.95, 0.04, D)])
    # a ferradura: aberta no calcanhar
    volta = [(-w * 1.08, z * 1.03) for z, w in reversed(PE[1:10])] + [(0, -0.9)] + [(w * 1.08, z * 1.03) for z, w in PE[1:10]]
    meio_ = para_dentro(volta, 0.13, fechado=False)
    faixa = [[(x, 0.0, z), (x, 0.08, z), (u, 0.1, v), (u, 0.0, v)] for (x, z), (u, v) in zip(volta, meio_)]
    pele(m, "Ferradura", B, faixa, tuple(tuple(sum((Vector(p) for p in f), Vector()) / 4) for f in (faixa[0], faixa[-1])))
    for i in (1, 4, 7, 11, 14, 17):
        x, z = ((a + b) / 2 for a, b in zip(volta[i], meio_[i]))
        rebite(m, "Prego", D, (x, 0.09, z), (0, 1, 0), 0.05, n=5)
    tiras(m, C("7A4C2A"), 0.085, 7, 0.45)
    for s in (-1, 1):  # a fivela
        with m.em((s * 0.19, 0.355, -0.23), (0, s * -28, s * -8)):
            aro(m, "Ferradura", B, 0.1, 0.03, n=8, lados=4, e=4, giro=22.5)
    rebite(m, "Ferradura", B, (0, 0.33, -0.44), (0, 1, 0), 0.12, n=8)


def chinelo4(m):
    """A lancha: o casco branco que levanta no bico, a listra laranja, o para-brisa azul no lugar da tira e duas aletas."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    sobe = lambda z: 0.22 * max(0.0, -z - 0.25) ** 1.6 * 2.2  # noqa: E731
    sola(m, k.FUME, solado(), [(0.72, -0.17, k.FUME), (0.94, -0.12, B), (1.02, 0.0, k.LARANJA), (1.02, 0.05, B), (0.96, 0.1, B), (0.86, 0.1, A), (0.82, 0.06, A)], sobe=sobe)
    for i, z in enumerate((0.62, 0.46, 0.3)):  # as ondas do pisante
        tubo(m, "Casco", D, [(-0.2, 0.065, z), (-0.07, 0.07, z - 0.05), (0.07, 0.065, z + 0.02), (0.2, 0.07, z - 0.03)], 0.026, n=4, pontas=1)
    # o para-brisa: a faixa larga que prende o pé
    aneis = []
    for z, w, h in ((-0.4, 0.3, 0.3), (-0.22, 0.4, 0.42), (-0.02, 0.4, 0.38)):
        aneis.append([(w * math.cos(a), 0.05 + h * math.sin(a) ** 0.8 * (1 if 0 < a < math.pi else 0) + sobe(z), z) for a in (math.pi * j / 9 for j in range(10))])
    dentro = [[(x * 0.86, 0.05 + (y - 0.05) * 0.86, z) for x, y, z in a] for a in reversed(aneis)]
    pele(m, "Vidro", lambda i, j: k.AGUA if i < 2 and 1 < j < 7 else B, aneis + dentro + [aneis[0]], fecha=False)
    tubo(m, "Tira", k.LARANJA, [(0, 0.06 + sobe(-0.45), -0.5), (0, 0.32 + sobe(-0.45), -0.42)], [0.05, 0.08], n=7, pontas=(0, 2))
    for s in (-1, 1):
        pena(m, "Casco", k.FUME, [(s * 0.3, 0.0, -0.1), (s * 0.42, 0.06, 0.0), (s * 0.54, 0.16, 0.12), (s * 0.6, 0.26, 0.22), (s * 0.62, 0.3, 0.28)], 0.26, 0.07, lado=(0.6 * s, -1, 0), larguras=(1.1, 1.0, 0.7))


def chinelo5(m):
    """O sapato do sultão: o bico comprido dá a volta para cima com uma bola na ponta, a beirada é um cordão de ouro e a palmilha é de veludo."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    sobe = lambda z: 0.42 * max(0.0, -z - 0.5) ** 1.5 * 1.5  # noqa: E731
    meias = [(-1.02, 0.0), (-0.98, 0.09), (-0.86, 0.2), (-0.68, 0.35), (-0.48, 0.43), (-0.26, 0.41)] + PE[5:]
    contorno = solado(meias)
    sola(m, D, contorno, [(0.95, -0.13, D), (1.0, -0.09, A), (1.0, 0.03, k.VINHO), (0.86, 0.05, k.VINHO)], sobe=sobe)
    aro_livre(m, "Tranca", B, [(x * 0.97, 0.05 + sobe(z), z * 0.985) for x, z in contorno], 0.062, 5)
    pts = [(0, 0.12, -0.9)] + [(0, 0.44 + v, -0.93 + u) for u, v in espiral(0.25, 0.1, 0.8, 7, 255)]  # o bico enrolado
    tubo(m, "Bico", A, pts, [0.16, 0.15, 0.13, 0.115, 0.1, 0.09, 0.08, 0.075, 0.07], n=8, pontas=(0, 1))
    bola(m, "Bico", B, pts[-1], 0.12, 8, 4)
    tiras(m, B, 0.085, 8, 0.6)
    moeda(m, "Moeda", (A, B), (0, 0.36, -0.36), (0, 1, -0.35), 0.2, 0.22, 13, costas=True)
    rebite(m, "Palmilha", k.VINHO, (0, 0.385, -0.37), (0, 1, -0.35), 0.075, n=7)
    for s in (-1, 1):
        for x, z in ((0.27, -0.12), (0.34, 0.02)):
            rebite(m, "Palmilha", k.VINHO, (s * x * 1.03, 0.33 if z < 0 else 0.23, z), (s * 0.6, 0.8, 0), 0.055, 0.8, n=6)
    for x, z, r in ((0, 0.3, 0.1), (0, 0.57, 0.13), (0, 0.06, 0.08)):  # as estrelinhas da palmilha
        estrelinha(m, "Moeda", B, (x, 0.048, z), (0, 1, 0), r, 0.25, giro=90)


def chinelo6(m):
    """A folha: a sola é uma folha de esmeralda com nervuras, o bico comprido e a beirada picotada; a tira é um cipó com a flor de cristal."""
    T = A, B, D = k.TOM[6]
    meias = [(-0.98, 0.0), (-0.84, 0.13), (-0.7, 0.33), (-0.62, 0.3), (-0.45, 0.54), (-0.37, 0.47), (-0.16, 0.55), (-0.08, 0.46), (0.14, 0.48), (0.22, 0.38), (0.44, 0.42), (0.52, 0.33), (0.74, 0.25)]
    cont = solado(meias, 0.86)
    n = len(cont)
    baixo, lado, cima = ([(x * s, y, z * (1 - (1 - s) * 0.4)) for x, z in cont] for s, y in ((0.9, -0.12), (1.0, -0.04), (0.93, 0.05)))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        direita = i < n // 2
        c = (B if i % 2 else A) if direita else (A if i % 2 else D)
        faces += [(D, (baixo[i], baixo[j], (0, -0.12, 0.0))), (B if direita else A, (baixo[i], baixo[j], lado[j], lado[i])), (B, (lado[i], lado[j], cima[j], cima[i]))]
        za, zb = (cima[i][2] * 0.86 + 0.06, cima[j][2] * 0.86 + 0.06)
        ma, mb = (0, 0.1, za), (0, 0.1, zb)
        faces.append((c, (cima[i], cima[j], mb, ma) if abs(za - zb) > 1e-4 else (cima[i], cima[j], ma)))
    k.facetas(m, "Folha", faces, (0, 0, 0))
    tubo(m, "Nervura", B, [(0, 0.07, 0.84), (0, 0.11, 0.4), (0, 0.115, -0.2), (0, 0.1, -0.7), (0, 0.06, -0.94)], [0.05, 0.045, 0.04, 0.03, 0.015], n=5, pontas=1)
    tiras(m, D, 0.07, 7, 0.9)
    with m.em((0, 0.36, -0.4), (-16, 0, 0), 1.18):  # a flor
        coroa(m, "Flor", (B, B, A), (0, 0, 0), (0, 1, 0), 0.05, (0.35,), abre=68, larg=0.24, n=6, fundo=0.5)
        coroa(m, "Flor", T, (0, 0.03, 0), (0, 1, 0), 0.04, (0.26,), abre=34, larg=0.18, n=6, fundo=0.5, giro=30)
        bola(m, "Miolo", k.JOIA, (0, 0.14, 0), 0.085, 7, 4)
    folha(m, "Flor", B, (0.3, 0.26, -0.06), (0.8, 0.5, 0.5), 0.46, 0.26)
    folha(m, "Flor", B, (-0.3, 0.26, -0.06), (-0.8, 0.5, 0.5), 0.46, 0.26)


def chinelo7(m):
    """O chinelo alado: a sola de rubi com friso de ouro, a tira que acaba num coração lapidado e uma asa de três penas de cada lado."""
    T = A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    sola(m, D, solado(), [(0.94, -0.16, D), (1.0, -0.12, A), (1.0, -0.03, J), (1.05, -0.01, J), (1.05, 0.04, J), (0.97, 0.06, B), (0.9, 0.04, B)])
    for z, w in ((0.58, 0.2), (0.38, 0.17)):  # os coraçõezinhos da palmilha
        lapidada(m, "Rubi", (A, B, D), coracao(0.13, 5), (0, 0.04, z), (0, 1, 0), 0.035, 0.7)
    tiras(m, A, 0.085, 8, 0.7)
    lapidada(m, "Rubi", T, coracao(0.27, 7), (0, 0.36, -0.38), (0, 1, -0.55), 0.17, 0.5, costas=True)
    for s in (-1, 1):
        rebite(m, "Ouro", J, (s * 0.4, 0.05, -0.26), (s, 0.3, 0), 0.12, n=8)
        for i, (sobe, abre, comp, larg) in enumerate(((0.54, 0.34, 0.62, 0.34), (0.34, 0.38, 0.58, 0.3), (0.12, 0.36, 0.48, 0.26))):
            p = [(s * (0.4 + abre * t), 0.04 + sobe * t ** 1.2, -0.28 - 0.08 * i + comp * t * 0.86) for t in (0, 0.3, 0.66, 0.93, 1.0)]
            pena(m, "Asa", (B, k.CREME, B)[i], p, larg, 0.12, lado=(s * 0.8, -0.6, -0.2))


def chinelo8(m):
    """O sapatinho de cristal: a sola inteira lapidada, o salto de gelo, a tira de brilhantes e uma tiara no bico."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    cont = solado()
    n = len(cont)
    voltas = [[(x * s, y, z * (1 - (1 - s) * 0.5)) for x, z in cont] for s, y in ((0.84, -0.27), (1.08, -0.12), (1.06, 0.0), (0.9, 0.08))]
    faces = []
    for q, (a, b) in enumerate(zip(voltas, voltas[1:])):
        for i in range(n):
            j = (i + 1) % n
            t = (i * 5 + q * 2) % 4
            faces += [((A, D, B, A)[t], (a[i], a[j], b[j])), ((D, A, A, B)[t], (a[i], b[j], b[i]))]
    for i in range(n):
        faces.append((D if i % 2 else A, (voltas[0][i], voltas[0][(i + 1) % n], (0, -0.27, 0.05))))
        faces.append((B if i % 3 else A, (voltas[3][i], voltas[3][(i + 1) % n], (0, 0.09, 0.05))))
    k.facetas(m, "Cristal", faces, (0, -0.08, 0))
    aro_livre(m, "Ouro", J, [(x * 0.93, 0.06, z * 0.965) for x, z in cont], 0.04, 4)
    tiras(m, J, 0.055, 6, 1.0, liso=1)
    for s in (-1, 1):  # a tira de brilhantes
        for x, y, z, r in ((0.12, 0.38, -0.33, 0.11), (0.25, 0.375, -0.15, 0.12), (0.35, 0.27, 0.0, 0.12)):
            brilhante(m, "Cristal", T, (s * x, y, z), (s * x * 2, 0.9, -0.1), r, 6, False, 0.55, costas=True)
    brilhante(m, "Cristal", T, (0, 0.42, -0.44), (0, 1, -0.45), 0.25, 8, True, 0.5, 0.55)
    for i in range(7):  # a tiara
        a = math.radians(-66 + 22 * i)
        x, z = 0.42 * math.sin(a), -0.44 - 0.4 * math.cos(a)
        cristal(m, "Cristal", T, (x, -0.03, z), (math.sin(a) * 0.62, 1.0, -math.cos(a) * 0.62), (0.36, 0.46, 0.6, 0.78, 0.6, 0.46, 0.36)[i], 0.125, 5, fundo=True)


# ---------------------------------------------------------------------------------------------------------------------- o Taco de Madeira

FITA, FITA2 = C("D4403C"), C("862A30")  # a fita vermelha da pega


def pega_do_taco(m, pomo, pau, n=11):
    """O que todo taco de madeira tem: o pomo, a fita vermelha com duas voltas escuras e o pescoço de pau."""
    torno(m, "Pomo", pomo, [(0, -0.8), (0.2, -0.79), (0.25, -0.71), (0.22, -0.61), (0.15, -0.56)], n)
    torno(m, "Fita", [FITA, FITA, FITA2, FITA, FITA2, FITA, FITA], [(0.15, -0.58), (0.172, -0.55), (0.17, -0.24), (0.17, -0.16), (0.17, 0.16), (0.17, 0.24), (0.172, 0.55), (0.15, 0.58)], n)
    torno(m, "Pau", pau, [(0.15, 0.56), (0.165, 0.8), (0.2, 1.1)], n)


def madeira1(m):
    """O galho torto: a casca, os nós, o graveto com a folha, e a fita vermelha amarrada de qualquer jeito, com a ponta solta."""
    A, B, D = k.TOM[1]
    torno(m, "Pomo", D, [(0, -0.8), (0.17, -0.78), (0.22, -0.68), (0.17, -0.56)], 9)
    torno(m, "Fita", [FITA, FITA2, FITA, FITA2, FITA], [(0.16, -0.58), (0.18, -0.3), (0.165, -0.22), (0.185, 0.1), (0.165, 0.2), (0.18, 0.5)], 9)
    tubo(m, "Fita", FITA, [(0.12, 0.5, -0.1), (0.3, 0.54, -0.16), (0.42, 0.42, -0.12)], [0.05, 0.075, 0.09], n=4, pontas=(0, 1), oval=0.35)
    pts = [(0, 0.46, 0), (0.05, 0.86, 0.01), (-0.05, 1.3, 0.03), (0.06, 1.75, 0), (0.0, 2.2, -0.04), (0.05, 2.7, 0)]
    tubo(m, "Pau", lambda i, j: B if i >= 10 else A, pts, [0.16, 0.18, 0.22, 0.29, 0.31, 0.29], n=11, liso=2, pontas=(0, -1))
    for a, r, y0, y1 in ((-60, 0.245, 1.45, 1.85), (-100, 0.27, 1.75, 2.35), (-20, 0.29, 2.15, 2.55), (-140, 0.29, 2.2, 2.6), (150, 0.25, 1.4, 2.0), (80, 0.29, 1.9, 2.5), (-75, 0.18, 0.7, 1.15)):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        x = 0.05 * math.sin(3.4 * (y0 + y1) / 2 - 4.4)
        veio(m, "Pomo", D, [(x + c * r, y0, q * r), (x + c * r * 1.03 + 0.02, (y0 + y1) / 2, q * r * 1.03), (x + c * r, y1, q * r)], 0.032)
    for x, y, z, r in ((0.17, 1.35, -0.13, 0.1), (-0.2, 1.95, -0.2, 0.12)):  # os nós
        torno(m, "Pau", [A, B, D], [(r * 1.2, -0.05), (r, 0.05), (r * 0.6, 0.04), (0, 0.01)], 8, onde((x, y, z), (x, 0, z)))
    tubo(m, "Pau", A, [(0.2, 1.62, 0), (0.42, 1.84, -0.02), (0.5, 2.06, -0.05)], [0.09, 0.07, 0.055], n=6, pontas=(0, -1))
    folha(m, "Folha", k.FOLHA, (0.5, 2.0, -0.05), (0.7, 0.6, -0.2), 0.4, 0.26)
    folha(m, "Folha", k.FOLHA, (0.44, 1.88, -0.02), (0.8, -0.1, -0.4), 0.3, 0.2)
    rebite(m, "Prego", k.PED, (0.1, 2.35, -0.3), (0.2, 0.1, -1), 0.075, n=6)


def madeira2(m):
    """A pedra amarrada: o taco dos tempos da caverna: um pedregulho comprido encaixado no pau e segurado por uma cruz de corda."""
    A, B, D = k.TOM[2]
    pega_do_taco(m, k.MAD3, k.MAD)
    pedra(m, "Pedra", A, (0.02, 1.98, 0), (0.38, 0.82, 0.35), 5, n=12, voltas=6, e=2.7, bruto=0.045)
    for x, y, z, r in ((0.3, 2.3, -0.2, 0.17), (-0.28, 1.72, -0.22, 0.16), (-0.18, 2.42, 0.26, 0.17), (0.28, 1.7, 0.2, 0.15)):  # as lascas claras
        pedra(m, "Pedra", B, (x, y, z), (r, r * 1.25, r * 0.7), int(y * 10), n=7, voltas=3, bruto=0.08, giro=(0, -50 * x / abs(x) if z < 0 else 50, 12))
    corda(m, "Corda", k.CORDA, 1.02, 0.21, 3, 0.05, 11)
    for s in (-1, 1):  # a cruz
        volta = []
        for q in range(12):
            a = 2 * math.pi * q / 12
            volta.append((0.405 * math.cos(a), 1.9 + 0.5 * s * math.cos(a), 0.38 * math.sin(a)))
        aro_livre(m, "Corda", k.CORDA, volta, 0.055, 4)
    bola(m, "Musgo", k.MUSGO, (-0.1, 2.7, -0.07), 0.22, 8, 3, (1.1, 0.5, 1.0), (0, 0, 14))


def madeira3(m):
    """As cintas: o taco de sempre com duas cintas de ferro, o boné de ferro na ponta e duas voltas de cravos de cobre."""
    A, B, D = k.TOM[3]
    pega_do_taco(m, B, k.MAD2)
    J, W = A, k.MAD2
    torno(m, "Pau", [W, D, J, J, D, W, D, J, J, D, W], [(0.19, 1.04), (0.23, 1.18), (0.3, 1.2), (0.315, 1.28), (0.31, 1.36), (0.26, 1.38), (0.3, 1.86), (0.37, 1.88), (0.385, 1.96), (0.38, 2.04), (0.32, 2.06), (0.34, 2.34)], 13)
    torno(m, "Ferro", [D, A, A, A, B], [(0.33, 2.3), (0.42, 2.33), (0.42, 2.5), (0.36, 2.66), (0.17, 2.76), (0, 2.8)], 13)
    for y, r, g in ((1.62, 0.275, 0), (2.2, 0.32, 30)):
        for i in range(6):
            a = math.radians(60 * i + g)
            rebite(m, "Cobre", B, (r * math.cos(a), y, r * math.sin(a)), (math.cos(a), 0.08, math.sin(a)), 0.11, 1.0, n=6)


def madeira4(m):
    """A espiral: uma fita larga de aço sobe rodando pelo pau, e a ponta é uma bola lisa com um cinto azul."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    pega_do_taco(m, k.FUME, k.MAD2, 12)
    torno(m, "Aco", [D, B, B, D], [(0.18, 0.92), (0.24, 0.95), (0.25, 1.03), (0.24, 1.1), (0.2, 1.12)], 12)
    linha = [(1.08, 0.2, 0), (1.28, 0.235, 0), (1.48, 0.255, 0), (1.68, 0.27, 0), (1.88, 0.28, 0), (2.08, 0.285, 0), (2.24, 0.28, 0)]
    aneis = []
    for i, (y, r, _) in enumerate(linha):
        aneis.append([(x * (1.1 if j % 6 in (0, 1, 2, 3) else 1.0), yy, z * (1.1 if j % 6 in (0, 1, 2, 3) else 1.0)) for j, (x, yy, z) in enumerate(anel(r, y, 12, giro=26 * i))])
    pele(m, "Aco", lambda i, j: A if j % 6 in (0, 1, 2) else k.MAD2, aneis)
    torno(m, "Aco", [D, B, B, B, A], [(0.28, 2.02), (0.46, 2.12), (0.56, 2.42), (0.49, 2.7), (0.3, 2.9), (0, 2.98)], 15)
    torno(m, "Azul", k.FUME, [(0.545, 2.34), (0.59, 2.42), (0.54, 2.5)], 15)
    torno(m, "Azul", [k.FUME, B, B], [(0.24, 2.93), (0.2, 3.0), (0.13, 3.02), (0, 3.02)], 11)


def madeira5(m):
    """O taco do rei: gomos de madeira entre costelas de ouro, um cinto de moedas e a coroa de veludo na ponta."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    pega_do_taco(m, A, k.MAD2, 12)
    torno(m, "Ouro", [B, B, B], [(0.18, 0.9), (0.26, 0.95), (0.26, 1.05), (0.2, 1.1)], 12)
    aneis = [[(x * (1.08 if j % 4 in (0, 1) else 1.0), yy, z * (1.08 if j % 4 in (0, 1) else 1.0)) for j, (x, yy, z) in enumerate(anel(r, y, 16))] for y, r in ((1.06, 0.2), (1.5, 0.27), (1.95, 0.33), (2.3, 0.35))]
    pele(m, "Ouro", lambda i, j: A if j % 4 == 0 else D if j % 4 in (1, 3) else k.MAD2, aneis)
    torno(m, "Ouro", [B, B, B, B], [(0.28, 1.72), (0.4, 1.73), (0.41, 1.84), (0.395, 1.9), (0.3, 1.91)], 14)
    # a coroa
    torno(m, "Ouro", [B, A, B, B], [(0.32, 2.26), (0.43, 2.3), (0.4, 2.42), (0.43, 2.54), (0.36, 2.56)], 14)
    torno(m, "Veludo", k.VINHO, [(0.37, 2.5), (0.4, 2.68), (0.26, 2.84), (0, 2.88)], 12)
    for i in range(6):
        a = 2 * math.pi * i / 6 + math.pi / 6
        x, z = math.cos(a), math.sin(a)
        with m.em((0.4 * x, 2.5, 0.4 * z)):
            tubo(m, "Ouro", A, [(0, 0, 0), (0.05 * x, 0.2, 0.05 * z), (0.04 * x, 0.4, 0.04 * z)], [0.11, 0.08, 0.03], n=5, pontas=0, oval=0.55)
            bola(m, "Ouro", B, (0.04 * x, 0.44, 0.04 * z), 0.075, 7, 4)
        rebite(m, "Veludo", k.VINHO, (0.405 * math.cos(a + 0.5), 2.42, 0.405 * math.sin(a + 0.5)), (math.cos(a + 0.5), 0, math.sin(a + 0.5)), 0.06, n=6)
    bola(m, "Ouro", B, (0, 2.94, 0), 0.11, 8, 4)


def madeira6(m):
    """A raiz: o pau cria quatro raízes que sobem e agarram um cacho de esmeraldas."""
    T = A, B, D = k.TOM[6]
    pega_do_taco(m, k.MAD3, k.MAD)
    for i in range(4):
        a = math.radians(90 * i + 20)
        p = [(r * math.cos(a + g), y, r * math.sin(a + g)) for r, y, g in ((0.06, 0.85, 0), (0.26, 1.2, 0.1), (0.4, 1.55, 0.25), (0.42, 1.9, 0.5), (0.3, 2.2, 0.75))]
        tubo(m, "Pau", k.MAD if i % 2 else k.MAD3, p, [0.13, 0.12, 0.1, 0.08, 0.05], n=7, pontas=(0, 2))
    cristal(m, "Esmeralda", T, (0, 0.95, 0), (0.02, 1, 0), 2.2, 0.33, 6, 0.6, 0.7, giro=12)
    for i, (h, abre, r) in enumerate(((1.45, 0.3, 0.21), (1.2, 0.42, 0.2), (1.55, 0.26, 0.2), (1.15, 0.45, 0.2), (1.35, 0.34, 0.19))):
        a = math.radians(72 * i + 50)
        cristal(m, "Esmeralda", T if i % 2 else (B, B, A), (0.14 * math.cos(a), 1.15, 0.14 * math.sin(a)), (abre * math.cos(a), 1, abre * math.sin(a)), h, r, 5, 0.6, 0.7)
    folha(m, "Folha", k.FOLHA, (0.12, 0.95, -0.06), (0.8, 0.5, -0.4), 0.42, 0.26)
    folha(m, "Folha", k.FOLHA, (-0.12, 0.9, 0.04), (-0.8, 0.6, 0.2), 0.36, 0.24)


def madeira7(m):
    """O parafuso doce: rubi e creme torcidos feito pirulito, anéis de ouro e o coração lapidado na ponta."""
    T = A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    pega_do_taco(m, J, k.MAD2, 12)
    torno(m, "Ouro", J, [(0.18, 0.92), (0.26, 0.96), (0.26, 1.06), (0.2, 1.1)], 12)
    aneis = []
    for i in range(8):
        t = i / 7
        r = 0.21 + 0.16 * math.sin(min(1.0, t * 1.15) * math.pi / 2)
        aneis.append([(x * (1.09 if j % 4 in (0, 1) else 0.97), y, z * (1.09 if j % 4 in (0, 1) else 0.97)) for j, (x, y, z) in enumerate(anel(r, 1.06 + 1.3 * t, 16, giro=24 * i))])
    pele(m, "Rubi", lambda i, j: k.CREME if j % 8 == 0 else B if j % 8 == 4 else A if j % 2 == 0 else D, aneis)
    torno(m, "Ouro", J, [(0.38, 2.3), (0.45, 2.35), (0.45, 2.45), (0.3, 2.54), (0.14, 2.6)], 14)
    for p in (-1, 1):
        lapidada(m, "Rubi", T, coracao(0.5, 8), (0, 2.98, 0.0), (0, 0, p), 0.27, 0.5)
    for s in (-1, 1):  # as folhinhas de ouro que seguram o coração
        folha(m, "Ouro", J, (0.1 * s, 2.5, 0), (0.9 * s, 0.62, 0), 0.5, 0.24, curva=-0.35, grosso=0.05)


def madeira8(m):
    """O cristal comprido: uma ponta de diamante só, do pescoço até o alto, com lascas em volta, anéis de ouro e brilhantes."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    pega_do_taco(m, J, k.MAD2, 12)
    torno(m, "Ouro", J, [(0.18, 0.9), (0.28, 0.95), (0.28, 1.07), (0.2, 1.12)], 12)
    coroa(m, "Diamante", T, (0, 1.02, 0), (0, 1, 0), 0.22, (0.5, 0.36), abre=34, larg=0.22, n=8, fundo=0.7)
    tons = (B, A, D, A, B, D)
    pele(m, "Diamante", lambda i, j: (tons[j], tons[(j + 1) % 6], tons[(j + 3) % 6], tons[(j + 2) % 6])[i % 4], [anel(r, y, 6, giro=30) for r, y in ((0.2, 1.05), (0.32, 1.6), (0.41, 2.35), (0.37, 2.75))], (None, (0.03, 3.36, 0)), duro=True)
    for y, r in ((1.62, 0.33), (2.3, 0.4)):
        aneis = [anel(q, yy, 6, giro=30) for q, yy in ((r + 0.01, y - 0.06), (r + 0.07, y - 0.03), (r + 0.07, y + 0.03), (r + 0.01, y + 0.06))]
        pele(m, "Ouro", J, aneis)
    for i in range(3):
        a = math.radians(120 * i + 60)
        brilhante(m, "Diamante", (B, B, A), (0.33 * math.cos(a), 1.96, 0.33 * math.sin(a)), (math.cos(a), 0, math.sin(a)), 0.15, 8, False, 0.6)
        a += math.radians(60)
        cristal(m, "Diamante", T, (0.26 * math.cos(a), 2.4, 0.26 * math.sin(a)), (0.62 * math.cos(a), 1, 0.62 * math.sin(a)), 0.62, 0.15, 5)


# -------------------------------------------------------------------------------------------------------------------------- o Pé de Cabra

TOPO, GANCHO = 2.39, 0.38  # onde a barra começa a curvar e o raio da curva, os do PeDeCabra.py


def gancho(de=0.75, passos=7, ate=1.0, fim=True):
    """A linha da barra: sobe reta, dá a volta para a frente e desce até a garra."""
    pts = [(0, de, 0), (0, (de + TOPO) / 2, 0), (0, TOPO, 0)]
    for i in range(1, passos + 1):
        a = math.pi * ate * i / passos
        pts.append((0, TOPO + GANCHO * math.sin(a), -GANCHO + GANCHO * math.cos(a)))
    return pts + ([(0, TOPO - 0.16, -2 * GANCHO - 0.02)] if fim else [])


def pega_vermelha(m, n=9, de=-0.12, ate=0.78):
    """A pega vermelha do pé de cabra, com dois frisos escuros onde a mão fecha."""
    torno(m, "Vermelho", [FITA, FITA, FITA2, FITA, FITA2, FITA, FITA], [(0.13, de), (0.168, de + 0.05), (0.166, 0.16), (0.166, 0.22), (0.166, 0.48), (0.166, 0.54), (0.168, ate - 0.03), (0.13, ate)], n)


def unha(m, cor, larg=0.1, ponta=(0, -0.32, 0.23), n=6, label="Unha"):
    """A talhadeira de baixo, um pouco dobrada para trás."""
    tubo(m, label, cor, [(0, -0.06, 0.02), (0, -0.2, 0.1), ponta], [0.155, larg, 0.04], n=n, pontas=(0, 1))


def garra(m, cor, y=TOPO - 0.16, z=-2 * GANCHO - 0.02, r=0.1, n=6, label="Unha", comp=1.0):
    """As duas pontas abertas do gancho."""
    for s in (-1, 1):
        tubo(m, label, cor, [(0, y + 0.04, z), (s * 0.07, y - 0.12 * comp, z + 0.01), (s * 0.12, y - 0.28 * comp, z + 0.07)], [r, r * 0.8, r * 0.3], n=n, pontas=(0, 1))


def cabra1(m):
    """A bengala de galho: um galho que já nasceu com a volta, a ponta rachada em duas e a de baixo apontada feito lápis."""
    A, B, D = k.TOM[1]
    pts = [(0, -0.16, 0.0), (0, 0.3, 0.0), (-0.03, 0.95, 0), (0.05, 1.5, 0.03), (0, 2.05, 0.0), (0, 2.5, -0.06), (0.02, 2.74, -0.3), (0, 2.68, -0.58), (0, 2.4, -0.78), (0, 2.18, -0.78)]
    tubo(m, "Pau", A, pts, [0.15, 0.155, 0.15, 0.16, 0.165, 0.17, 0.17, 0.16, 0.15, 0.14], n=9, liso=2, pontas=(0, -1))
    for x, y, z in ((0.1, 1.05, -0.12), (-0.08, 1.45, -0.13), (0.14, 1.75, -0.07), (0.15, 1.4, 0.06), (-0.15, 1.2, 0.04), (0.13, 2.2, 0.08)):
        veio(m, "Escuro", D, [(x, y - 0.17, z), (x * 1.06, y, z * 1.06), (x, y + 0.17, z)], 0.028)
    torno(m, "Miolo", B, [(0, -0.36), (0.05, -0.3), (0.152, -0.12)], 9)
    for s in (-1, 1):
        tubo(m, "Miolo", B, [(s * 0.05, 2.22, -0.78), (s * 0.11, 2.04, -0.76), (s * 0.17, 1.9, -0.7)], [0.085, 0.07, 0.03], n=6, pontas=(0, 1))
    torno(m, "Vermelho", [FITA, FITA2, FITA, FITA2, FITA], [(0.16, 0.02), (0.19, 0.2), (0.17, 0.26), (0.195, 0.46), (0.17, 0.52), (0.185, 0.7)], 9)
    tubo(m, "Vermelho", FITA, [(0.12, 0.66, -0.1), (0.3, 0.74, -0.17), (0.42, 0.64, -0.13)], [0.05, 0.075, 0.09], n=4, pontas=(0, 1), oval=0.35)
    for x, y, z, r in ((0.12, 1.2, -0.1, 0.085), (-0.13, 1.8, -0.08, 0.09)):
        torno(m, "Pau", [A, B, D], [(r * 1.2, -0.05), (r, 0.05), (r * 0.6, 0.04), (0, 0.01)], 7, onde((x, y, z), (x, 0, z)))
    tubo(m, "Pau", A, [(0, 2.45, 0.02), (0.04, 2.6, 0.14), (0.02, 2.7, 0.2)], [0.09, 0.07, 0.055], n=6, pontas=(0, -1))
    folha(m, "Folha", k.FOLHA, (0.02, 2.66, 0.18), (0.3, 0.6, 0.6), 0.34, 0.24)
    folha(m, "Folha", k.FOLHA, (0.03, 2.6, 0.15), (-0.7, 0.2, 0.5), 0.26, 0.19)


def cabra2(m):
    """O bico de pedra: uma pedra lascada em forma de bico, amarrada em cruz num pau, com o contrapeso atrás."""
    A, B, D = k.TOM[2]
    tubo(m, "Pau", k.MAD, [(0.02, 0.7, 0), (-0.03, 1.4, 0.02), (0.02, 2.1, 0), (0, 2.8, 0)], [0.14, 0.145, 0.14, 0.15], n=9, pontas=(0, 2))
    pega_vermelha(m)
    pedra(m, "Pedra", D, (0, -0.2, 0.06), (0.17, 0.17, 0.15), 3, n=7, voltas=3)
    linha = [(0, 2.42, 0.36), (0, 2.58, 0.2), (0, 2.62, -0.1), (0, 2.56, -0.44), (0, 2.36, -0.74), (0, 2.06, -0.9)]
    tubo(m, "Pedra", lambda i, j: B if j in (1, 2) else A, linha, [0.14, 0.21, 0.24, 0.21, 0.15, 0.05], n=9, liso=2, pontas=(2, 1), oval=1.15)
    pedra(m, "Pedra", B, (0.17, 2.62, -0.2), (0.09, 0.16, 0.2), 8, n=7, voltas=3)
    pedra(m, "Pedra", D, (-0.18, 2.56, 0.1), (0.09, 0.13, 0.17), 9, n=7, voltas=3)
    for s in (-1, 1):
        volta = [(0.255 * math.cos(a), 2.6 + 0.27 * math.sin(a), 0.02 + s * 0.22 * math.sin(a)) for a in (2 * math.pi * q / 10 for q in range(10))]
        aro_livre(m, "Corda", k.CORDA, volta, 0.055, 4)
    corda(m, "Corda", k.CORDA, 2.1, 0.165, 2, 0.05, 9)
    folha(m, "Folha", k.MUSGO, (0, 2.84, 0.05), (0.4, 0.7, 0.5), 0.3, 0.2)


def cabra3(m):
    """O de oficina: a barra sextavada de ferro, com a tinta vermelha já gasta, anéis de cobre e a garra polida."""
    A, B, D = k.TOM[3]
    pts = gancho(0.7, 6)
    tubo(m, "Ferro", lambda i, j: FITA if i == 1 and j != 2 or i == 0 and j in (0, 3) else (A, D)[j % 2], pts, 0.19, n=6, pontas=(0, -1), duro=True)
    pega_vermelha(m, 9)
    unha(m, B, larg=0.13, label="Cobre")
    tubo(m, "Cobre", B, [(0, TOPO + 0.2, 0.08), (0, TOPO + 0.3, 0.26), (0, TOPO + 0.32, 0.44)], [0.13, 0.11, 0.04], n=6, pontas=(0, 1))  # o bico de trás
    garra(m, B, label="Cobre", r=0.14, comp=1.1)
    for y in (0.84, 2.36):
        torno(m, "Cobre", B, [(0.17, y - 0.1), (0.27, y - 0.07), (0.27, y + 0.07), (0.17, y + 0.1)], 10)
    torno(m, "Cobre", B, [(0.17, -0.1), (0.26, -0.07), (0.26, 0.06), (0.17, 0.09)], 10, onde((0, TOPO - 0.05, -2 * GANCHO), (0, 1, 0.05)))
    for s in (-1, 1):  # o parafuso da curva
        torno(m, "Ferro", [D, A], [(0.16, 0), (0.14, 0.09), (0, 0.11)], 6, onde((s * 0.15, TOPO + 0.27, -0.27), (s, 0, 0)))


def cabra4(m):
    """O hidráulico: duas barras de aço em paralelo, a cabeça larga e branca, e o pistão que empurra o gancho."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    for s in (-1, 1):
        tubo(m, "Aco", A, [(s * 0.1, 0.7, 0), (s * 0.13, 1.0, 0), (s * 0.13, 2.1, 0), (s * 0.1, 2.36, 0)], 0.09, n=8, pontas=0)
    for y in (0.86, 1.5, 2.16):
        m.slab("Azul", k.FUME, lp.rounded_outline([(-0.25, -0.11), (0.25, -0.11), (0.25, 0.11), (-0.25, 0.11)], 0.1, 2), 0.13, (0, y, 0), plane="XZ", bevel=0.02, segments=1)
    linha = gancho(2.2, 7)[1:]
    tubo(m, "Aco", lambda i, j: B if i > 0 else D, linha, [0.19, 0.21, 0.23, 0.24, 0.24, 0.23, 0.22, 0.2, 0.18, 0.15], n=10, pontas=(1, 0), oval=1.0)
    garra(m, D, r=0.13, label="Unha")
    pega_vermelha(m, 10)
    unha(m, D)
    # o pistão
    tubo(m, "Azul", k.FUME, [(0, 1.5, -0.14), (0, 1.94, -0.4)], [0.1, 0.1], n=9, pontas=1)
    tubo(m, "Aco", B, [(0, 1.9, -0.38), (0, 2.3, -0.66)], 0.055, n=7, pontas=0)
    torno(m, "Laranja", k.LARANJA, [(0.09, -0.05), (0.125, -0.03), (0.125, 0.03), (0.09, 0.05)], 9, onde((0, 1.88, -0.365), (0, 0.86, -0.51)))
    for s in (-1, 1):
        torno(m, "Azul", [k.FUME, k.FUME], [(0.13, 0), (0.12, 0.1), (0, 0.11)], 10, onde((s * 0.16, TOPO + 0.24, -0.3), (s, 0, 0)))
        rebite(m, "Laranja", k.LARANJA, (s * 0.26, TOPO + 0.24, -0.3), (s, 0, 0), 0.06, n=6)


def cabra5(m):
    """A bengala do cavalheiro: o ouro torneado acaba num caracol, com uma moeda de cada lado da volta e a bola no pé."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    torno(m, "Ouro", [B, B, D, A, A, D, B, B, D, A, A, D, B], [(0.15, 0.74), (0.23, 0.8), (0.23, 0.9), (0.15, 0.94), (0.145, 1.1), (0.15, 1.5), (0.17, 1.52), (0.225, 1.57), (0.225, 1.66), (0.15, 1.7), (0.145, 1.9), (0.15, 2.2), (0.17, 2.22), (0.21, 2.28)], 10)
    pts = gancho(2.24, 6)[:-1]
    r0 = [(0, TOPO - 0.26 + v, -2 * GANCHO + 0.17 + u) for u, v in espiral(0.27, 0.08, 1.25, 10, 128)]
    tubo(m, "Ouro", A, pts[1:-2] + r0, [0.17, 0.18, 0.19, 0.19, 0.18] + [0.16, 0.15, 0.14, 0.13, 0.12, 0.11, 0.1, 0.095, 0.09, 0.1, 0.12][:len(r0)] + [0.17] * (len(pts[1:-2]) - 5), n=8, pontas=(0, 2)) if len(pts[1:-2]) == 5 else tubo(m, "Ouro", A, pts[1:-2] + r0, [0.18] * len(pts[1:-2]) + [0.17 - 0.008 * i for i in range(len(r0))], n=8, pontas=(0, 2))
    for s in (-1, 1):
        moeda(m, "Ouro", (A, B), (s * 0.17, TOPO + 0.2, -0.2), (s, 0, 0), 0.27, 0.2, 13, costas=True)
    pega_vermelha(m, 10)
    torno(m, "Ouro", [B, B, B], [(0.14, -0.14), (0.22, -0.11), (0.22, -0.03), (0.15, 0.0)], 10)
    bola(m, "Ouro", A, (0, -0.24, 0.02), 0.18, 10, 5)
    folha(m, "Ouro", B, (0, 2.2, 0.1), (0, 0.9, 0.7), 0.5, 0.26, cima=(0, 0, 1), curva=-0.4, grosso=0.05)


def cabra6(m):
    """O louva-a-deus: a haste verde de bambu, a foice de esmeralda que vai afinando e a serra de cristais nas costas dela."""
    T = A, B, D = k.TOM[6]
    torno(m, "Haste", [D, B, D, D, B, D, D], [(0.15, 0.74), (0.16, 1.2), (0.21, 1.26), (0.155, 1.32), (0.155, 1.8), (0.21, 1.86), (0.16, 1.92), (0, 1.94)], 9)
    linha = [(0, 1.9, 0), (0, 2.3, 0.02), (0, 2.68, -0.14), (0, 2.82, -0.46), (0, 2.66, -0.8), (0, 2.3, -1.0), (0, 1.94, -1.02)]
    raios = [0.15, 0.17, 0.2, 0.2, 0.17, 0.12, 0.03]
    tubo(m, "Haste", lambda i, j: (A, B, A, D, D, D)[j], linha, raios, n=6, liso=2, pontas=(1, 1), oval=0.72, duro=True)
    q = curve(linha, n=3)
    for i, h in zip((2, 4, 6, 8, 10, 12), (0.3, 0.4, 0.48, 0.46, 0.38, 0.28)):
        p, t = Vector(q[i]), (Vector(q[i + 1]) - Vector(q[i - 1])).normalized()
        fora = Vector((0, -t.z, t.y))
        fora = fora if fora.dot(p - Vector((0, 2.2, -0.45))) > 0 else -fora
        cristal(m, "Serra", T if i % 4 else (B, B, A), tuple(p + fora * 0.1), tuple(fora - t * 0.35), h, 0.13, 5, 0.8, 0.45)
    for s in (-1, 1):
        lapidada(m, "Serra", T, octogono(0.3, 0.42, 0.3), (s * 0.13, 2.5, -0.06), (s, 0, 0), 0.1, 0.55)
        folha(m, "Folha", B, (s * 0.08, 1.86, 0.04), (s * 0.7, 0.75, 0.35), 0.5, 0.26)
        folha(m, "Folha", A, (s * 0.08, 1.26, 0.04), (s * 0.7, 0.7, 0.3), 0.36, 0.22)
    pega_vermelha(m, 9)
    cristal(m, "Serra", T, (0, 0.0, 0.02), (0, -1, 0.35), 0.42, 0.17, 6, 0.9, 0.35)


def cabra7(m):
    """A cobra-coral: ela sobe enrolada na barra de ouro e dá o bote para a frente: a boca é a garra."""
    A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    tubo(m, "Ouro", J, [(0, 0.7, 0), (0, 2.5, 0)], 0.1, n=8, pontas=(0, 2))
    n, pts = 22, []
    for i in range(n):
        t = i / (n - 1)
        a, r = -math.pi / 2 + t * 3.0 * 2 * math.pi, 0.24 - 0.02 * t
        pts.append((r * math.cos(a), 0.92 + 1.52 * t, r * math.sin(a)))
    pts += [(0, 2.66, -0.3), (0, 2.94, -0.36), (0, 3.04, -0.56), (0, 2.88, -0.76)]
    raios = [0.05, 0.09] + [0.135] * (n - 2) + [0.15, 0.155, 0.16, 0.17]
    tubo(m, "Cobra", lambda i, j: k.CREME if i % 5 == 2 else D if i % 5 in (1, 3) else A, pts, raios, n=7, pontas=(1, 0))
    with m.em((0, 2.72, -0.86), (-52, 0, 0), 1.35):  # a cabeça, olhando para a frente e para baixo
        pele(m, "Cobra", A, [[(x * w, 0.03 + y * h, z) for x, y in ((1, 0), (0.75, 0.75), (0, 1), (-0.75, 0.75), (-1, 0), (-0.7, -0.35), (0.7, -0.35))] for z, w, h in ((0.2, 0.13, 0.12), (0.06, 0.21, 0.17), (-0.12, 0.22, 0.16), (-0.3, 0.15, 0.1))], ((0, 0.03, 0.26), (0, 0.05, -0.37)))
        pele(m, "Cobra", B, [[(x * w, -0.05 + y * h, z) for x, y in ((1, 0), (0, 0.2), (-1, 0), (-0.6, -1), (0.6, -1))] for z, w, h in ((0.12, 0.16, 0.08), (-0.08, 0.17, 0.09), (-0.24, 0.11, 0.06))], ((0, -0.05, 0.16), (0, -0.08, -0.3)), onde=lp.place((0, -0.05, 0.02), (-20, 0, 0)))
        for s in (-1, 1):
            olho(m, (s * 0.15, 0.15, -0.08), (s * 0.8, 0.6, -0.35), 0.095)
            tubo(m, "Dente", k.CREME, [(s * 0.1, -0.0, -0.26), (s * 0.1, -0.16, -0.3)], [0.045, 0.012], n=5, pontas=(0, 1))
    pega_vermelha(m, 10)
    torno(m, "Ouro", J, [(0.14, 0.68), (0.25, 0.74), (0.25, 0.82), (0.12, 0.88)], 10)
    unha(m, J, label="Ouro")


def cabra8(m):
    """A picareta de gelo: a lâmina é um cristal comprido em curva, com brilhantes na emenda, lascas atrás e a barra de ouro facetada."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    tubo(m, "Diamante", lambda i, j: (B, A, D, D, A, B)[j], [(0, 0.76, 0), (0, 1.5, 0), (0, 2.36, 0)], [0.15, 0.165, 0.17], n=6, pontas=0, duro=True, torce=30)
    for y in (0.82, 1.5, 2.26):
        torno(m, "Ouro", J, [(0.15, y - 0.08), (0.235, y - 0.05), (0.235, y + 0.05), (0.15, y + 0.08)], 10)
    # a lâmina: seis lados, chata, afinando em curva
    linha = [(0, 2.62, 0.16), (0, 2.7, -0.1), (0, 2.72, -0.4), (0, 2.6, -0.7), (0, 2.38, -0.92), (0, 2.02, -1.08)]
    aneis = []
    for i, (p, w, h) in enumerate(zip(linha, (0.2, 0.23, 0.2, 0.16, 0.11, 0.04), (0.2, 0.28, 0.27, 0.23, 0.17, 0.05))):
        t = (Vector(linha[min(i + 1, 5)]) - Vector(linha[max(i - 1, 0)])).normalized()
        cima = Vector((0, -t.z, t.y))
        cima = cima if cima.y > 0 else -cima
        aneis.append([tuple(Vector(p) + Vector((x * w, 0, 0)) + cima * y * h) for x, y in ((0, 1), (1, 0.35), (0.8, -0.5), (0, -1), (-0.8, -0.5), (-1, 0.35))])
    pele(m, "Diamante", lambda i, j: ((B, A, D, D, A, B), (A, B, D, A, D, A))[i % 2][j], aneis, ((0, 2.6, 0.2), (0, 1.96, -1.1)), duro=True)
    for s in (-1, 1):
        brilhante(m, "Diamante", T, (s * 0.21, 2.66, -0.14), (s, 0, 0), 0.23, 8, False, 0.5, 0.55)
        aro(m, "Ouro", J, 0.24, 0.045, (s * 0.2, 2.66, -0.14), (s, 0, 0), 10, 4)
    for y, z, d, h, r in ((2.66, 0.1, (0, 0.35, 1), 0.62, 0.17), (2.78, 0.04, (0.35, 1, 0.75), 0.46, 0.13), (2.78, 0.04, (-0.35, 1, 0.75), 0.46, 0.13), (2.9, -0.24, (0, 1, 0.1), 0.42, 0.13), (2.88, -0.5, (0, 1, -0.3), 0.3, 0.11)):
        cristal(m, "Diamante", T, (0, y, z), d, h, r, 5)
    pega_vermelha(m, 10)
    torno(m, "Ouro", J, [(0.14, -0.12), (0.22, -0.09), (0.22, -0.02), (0.15, 0.02)], 10)
    cristal(m, "Diamante", T, (0, -0.06, 0.0), (0, -1, 0.25), 0.36, 0.18, 6, 0.9, 0.3)


# -------------------------------------------------------------------------------------------------------------------------- o Estilingue

ELASTICO = C("FF8C28")  # o laranja do Kits.Estilingue.Band: é a cor do elástico que o jogo estica


def elastico(m, bolsa, pedrinha=None):
    """O elástico amarrado nas pontas da forquilha e puxado até a bolsinha. pedrinha(): desenha a munição (rótulo Stone); None: a pedra de sempre."""
    for s in (-1, 1):
        torno(m, "Band", ELASTICO, [(0.13, -0.09), (0.165, -0.06), (0.165, 0.06), (0.13, 0.09)], 9, onde((s * 0.49, 1.32, 0), (s * 0.12, 1, 0)))
        tubo(m, "Band", ELASTICO, [(s * 0.48, 1.32, 0.12), (s * 0.3, 1.25, 0.25), (s * 0.13, 1.2, 0.35)], 0.045, n=6, pontas=(1, 0))
    bola(m, "Pouch", bolsa, (0, 1.2, 0.37), 0.17, 9, 4, (1.35, 0.85, 0.7))
    if pedrinha:
        pedrinha()
    else:
        pedra(m, "Stone", k.PED, (0, 1.24, 0.29), (0.13, 0.13, 0.13), 3, n=7, voltas=3)


def joia_solta(m, cores):
    """A munição de luxo: uma pedra lapidada de oito lados."""
    brilhante(m, "Stone", cores, (0, 1.25, 0.28), (0, 0.6, -1), 0.14, 6, True, 0.5, 0.55, 0.8)


def estilingue1(m):
    """A forquilha: um galho de verdade, um braço mais alto que o outro, o toco cortado, corda na pega e uma folha que ficou."""
    A, B, D = k.TOM[1]
    corte = lambda ultimo: (lambda i, j: B if i >= ultimo else A)  # noqa: E731
    tubo(m, "Pau", corte(99), [(0.02, -0.56, 0), (0, -0.2, 0), (0.02, 0.2, 0), (0, 0.5, 0)], [0.15, 0.155, 0.16, 0.19], n=9, pontas=(2, 0))
    tubo(m, "Pau", corte(8), [(0, 0.4, 0), (0.17, 0.66, 0.0), (0.4, 0.94, 0), (0.48, 1.24, 0), (0.5, 1.6, 0.02)], [0.17, 0.15, 0.13, 0.13, 0.125], n=8, liso=2, pontas=(0, -1))
    tubo(m, "Pau", corte(8), [(0, 0.4, 0), (-0.2, 0.62, 0), (-0.42, 0.9, 0.02), (-0.5, 1.2, 0), (-0.47, 1.46, 0)], [0.17, 0.14, 0.13, 0.12, 0.115], n=9, liso=2, pontas=(0, -1))
    for pts in ([(0.13, 0.5, -0.12), (0.28, 0.7, -0.12), (0.37, 0.84, -0.11)], [(-0.12, 0.52, -0.12), (-0.24, 0.64, -0.12), (-0.33, 0.76, -0.11)], [(0.46, 1.0, -0.12), (0.5, 1.1, -0.12), (0.5, 1.2, -0.11)],
                [(0.02, 0.2, -0.17), (0.0, 0.34, -0.18), (0.03, 0.48, -0.16)], [(0.13, 0.52, 0.12), (0.28, 0.7, 0.12), (0.4, 0.88, 0.11)], [(-0.3, 0.74, 0.12), (-0.42, 0.9, 0.12), (-0.47, 1.06, 0.12)]):
        veio(m, "Escuro", D, pts, 0.026)
    corda(m, "Corda", k.CORDA, -0.28, 0.165, 4, 0.06, 9)
    tubo(m, "Pau", A, [(-0.4, 0.86, 0), (-0.62, 0.96, -0.02), (-0.72, 1.06, -0.03)], [0.08, 0.06, 0.05], n=6, pontas=(0, -1))
    folha(m, "Folha", k.FOLHA, (-0.7, 1.04, -0.03), (-0.6, 0.7, -0.25), 0.36, 0.24)
    elastico(m, C("C85C1E"))


def estilingue2(m):
    """Os chifres de pedra: duas pontas de pedra lascada saem de um pedregulho, e o cabo é um toco amarrado."""
    A, B, D = k.TOM[2]
    tubo(m, "Pau", k.MAD, [(0, -0.54, 0), (0.02, -0.1, 0), (0, 0.4, 0)], [0.17, 0.155, 0.17], n=9, pontas=(2, 0))
    pedra(m, "Pedra", D, (0, 0.62, 0), (0.33, 0.25, 0.22), 4, n=10, voltas=4, bruto=0.05)
    for s in (-1, 1):
        tubo(m, "Pedra", lambda i, j: B if j in (0, 1) else A, [(s * 0.14, 0.6, 0), (s * 0.36, 0.76, 0), (s * 0.5, 1.02, 0), (s * 0.52, 1.32, 0), (s * 0.45, 1.68, 0)], [0.17, 0.19, 0.17, 0.13, 0.05], n=8, liso=2, pontas=(0, 1), oval=1.05)
    pedra(m, "Pedra", B, (0.05, 0.7, -0.2), (0.14, 0.1, 0.07), 6, n=7, voltas=3)
    corda(m, "Corda", k.CORDA, 0.26, 0.17, 2, 0.055, 9)
    corda(m, "Corda", k.CORDA, -0.3, 0.16, 2, 0.05, 9)
    bola(m, "Musgo", k.MUSGO, (-0.2, 0.84, 0.05), 0.15, 7, 3, (1.1, 0.5, 1), (0, 0, 24))
    elastico(m, k.MAD3)


def estilingue3(m):
    """O encanamento: canos de ferro com joelho e luva de cobre, e a torneira de registro na frente."""
    A, B, D = k.TOM[3]
    torno(m, "Ferro", [A, A], [(0.155, -0.5), (0.155, 0.4), (0.15, 0.6)], 9)
    torno(m, "Cobre", B, [(0, -0.64), (0.17, -0.62), (0.215, -0.56), (0.215, -0.44), (0.16, -0.4)], 9)
    torno(m, "Cobre", B, [(0.15, 0.36), (0.22, 0.4), (0.22, 0.52), (0.15, 0.56)], 9)
    tubo(m, "Ferro", A, [(-0.4, 0.74, 0), (0.4, 0.74, 0)], 0.14, n=9, pontas=0)
    bola(m, "Ferro", D, (0, 0.72, 0), 0.23, 9, 4)
    for s in (-1, 1):
        tubo(m, "Cobre", B, [(s * 0.32, 0.74, 0), (s * 0.45, 0.78, 0), (s * 0.5, 0.92, 0)], 0.19, n=9, pontas=-1)
        torno(m, "Ferro", [A, A, B, B, D], [(0.13, 0.9), (0.13, 1.42), (0.2, 1.46), (0.2, 1.58), (0.13, 1.6), (0, 1.54)], 8, onde((s * 0.5, 0, 0)))
        torno(m, "Cobre", B, [(0.13, -0.05), (0.225, -0.02), (0.225, 0.03), (0.13, 0.05)], 9, onde((s * 0.5, 0.92, 0)))
    for z in (-1, 1):  # o registro
        if z < 0:
            tubo(m, "Ferro", D, [(0, 0.74, -0.15), (0, 0.76, -0.38)], 0.055, n=6, pontas=0)
            aro(m, "Vermelho", FITA, 0.17, 0.05, (0, 0.76, -0.38), (0, 0.05, -1), 10, 4)
            for g in (0, 90):
                m.box("Vermelho", FITA, (0.32, 0.05, 0.05), (0, 0.76, -0.38), (0, 0, g + 45))
            rebite(m, "Vermelho", FITA, (0, 0.76, -0.38), (0, 0, -1), 0.07, 0.9)
    elastico(m, D, lambda: bola(m, "Stone", B, (0, 1.24, 0.28), 0.13, 8, 4))


def estilingue4(m):
    """O de mola: os braços são amortecedores de bicicleta, com a mola azul no meio, e a mira é um relógio redondo."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    torno(m, "Azul", [B, B, k.FUME, k.FUME, B, B], [(0, -0.66), (0.19, -0.62), (0.2, -0.48), (0.165, -0.44), (0.165, 0.38), (0.2, 0.42), (0.18, 0.56)], 11)
    tubo(m, "Aco", A, [(-0.5, 1.02, 0), (-0.42, 0.78, 0), (-0.2, 0.62, 0), (0, 0.58, 0), (0.2, 0.62, 0), (0.42, 0.78, 0), (0.5, 1.02, 0)], [0.13, 0.15, 0.17, 0.18, 0.17, 0.15, 0.13], n=10, pontas=2)
    for s in (-1, 1):
        perfil = [(0.13, 0.84)]
        for i in range(4):
            y = 0.86 + 0.09 * i
            perfil += [(0.19, y + 0.02), (0.13, y + 0.07)]
        torno(m, "Azul", k.FUME, perfil, 9, onde((s * 0.49, 0, 0)))
        torno(m, "Aco", [B, B, B, D, k.LARANJA], [(0.12, 1.2), (0.145, 1.24), (0.145, 1.52), (0.12, 1.58), (0.14, 1.62), (0, 1.76)], 9, onde((s * 0.49, 0, 0)))
    for z in (-1, 1):  # a mira
        torno(m, "Aco", [D, D, B, B], [(0, -0.01), (0.2, 0), (0.2, 0.06), (0.15, 0.09), (0, 0.09)], 12, onde((0, 0.66, z * 0.13), (0, 0, z)))
        for g in (0, 90):
            m.box("Azul", k.FUME, (0.24, 0.03, 0.02), (0, 0.66, z * 0.225), (0, 0, g))
        rebite(m, "Laranja", k.LARANJA, (0, 0.66, z * 0.225), (0, 0, z), 0.045, n=6)
    elastico(m, k.FUME, lambda: bola(m, "Stone", B, (0, 1.24, 0.28), 0.135, 9, 4))


def estilingue5(m):
    """A lira: os braços de ouro sobem em S e acabam em caracóis para fora; no meio, uma moeda, e a pega é de veludo trançado."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    torno(m, "Veludo", [B, B, D, k.VINHO, C("6E2230"), k.VINHO, C("6E2230"), k.VINHO, D, B, B], [(0, -0.7), (0.15, -0.66), (0.21, -0.54), (0.16, -0.44), (0.165, -0.4), (0.17, -0.16), (0.17, -0.08), (0.17, 0.16), (0.17, 0.24), (0.165, 0.38), (0.23, 0.42), (0.2, 0.54)], 11)
    for s in (-1, 1):
        pts = [(s * 0.06, 0.52, 0), (s * 0.34, 0.6, 0), (s * 0.56, 0.84, 0), (s * 0.5, 1.12, 0), (s * 0.47, 1.36, 0)]
        rolo = [(s * (0.7 + u), 1.6 + v, 0) for u, v in [(-a, b) for a, b in espiral(0.23, 0.07, 1.1, 9, 10)]]
        tubo(m, "Ouro", A, pts + rolo, [0.16, 0.17, 0.16, 0.13, 0.12, 0.11, 0.105, 0.1, 0.095, 0.09, 0.085, 0.08, 0.08, 0.09, 0.1][:len(pts) + len(rolo)], n=8, pontas=(0, 2))
        folha(m, "Ouro", B, (s * 0.5, 0.74, 0), (s * 0.9, 0.35, 0), 0.4, 0.24, cima=(0, 1, 0), curva=-0.4, grosso=0.05)
    for z in (-1, 1):
        moeda(m, "Ouro", (A, B), (0, 0.66, z * 0.12), (0, 0, z), 0.25, 0.22, 13, costas=True)
        estrelinha(m, "Ouro", B, (0, 0.66, z * 0.145), (0, 0, z), 0.14, 0.25, giro=90)
    elastico(m, k.VINHO, lambda: bola(m, "Stone", B, (0, 1.24, 0.28), 0.14, 9, 4))


def estilingue6(m):
    """A galhada: chifres de cervo com as pontas de esmeralda, uma pedra lapidada na testa e folhas na pega."""
    T = A, B, D = k.TOM[6]
    torno(m, "Galho", [D, D, D, k.JOIA, k.JOIA, D], [(0, -0.62), (0.16, -0.56), (0.16, 0.3), (0.165, 0.34), (0.22, 0.38), (0.22, 0.46), (0.17, 0.5)], 10)
    corda(m, "Corda", k.CORDA, -0.26, 0.16, 5, 0.045, 10)
    for s in (-1, 1):
        tubo(m, "Galho", lambda i, j: A if j in (0, 1, 2) else D, [(0, 0.46, 0), (s * 0.24, 0.62, 0), (s * 0.45, 0.88, 0), (s * 0.5, 1.2, 0), (s * 0.52, 1.5, 0)], [0.18, 0.165, 0.14, 0.13, 0.12], n=8, liso=2, pontas=(0, 0))
        cristal(m, "Esmeralda", T, (s * 0.52, 1.44, 0), (s * 0.1, 1, 0), 0.56, 0.17, 6, 0.8, 0.45)
        for x, y, d, h, r in ((0.36, 0.74, (1, 0.35, 0), 0.5, 0.13), (0.5, 1.04, (1, 0.7, 0), 0.46, 0.12), (0.2, 0.56, (0.7, -0.35, 0), 0.34, 0.1)):
            cristal(m, "Esmeralda", T if x > 0.4 else (B, B, A), (s * x, y, 0), (s * d[0], d[1], d[2]), h, r, 5)
        folha(m, "Folha", B, (s * 0.12, -0.42, 0), (s * 0.8, 0.5, -0.1), 0.34, 0.22)
    for z in (-1, 1):
        lapidada(m, "Esmeralda", T, octogono(0.34, 0.44, 0.32), (0, 0.62, z * 0.13), (0, 0, z), 0.12, 0.55, costas=True)
    elastico(m, k.JOIA, lambda: joia_solta(m, (A, B, A)))


def estilingue7(m):
    """O coração de morcego: os braços fazem um coração com chifrinhos de ouro, e de cada lado abre uma asa de pano rosa."""
    T = A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    torno(m, "Rubi", [J, J, D, D, J, J], [(0, -0.68), (0.18, -0.62), (0.2, -0.5), (0.165, -0.46), (0.165, 0.28), (0.215, 0.32), (0.18, 0.44)], 11)
    corda(m, "Rubi", A, -0.26, 0.15, 5, 0.045, 10)
    for s in (-1, 1):
        tubo(m, "Rubi", A, [(0, 0.38, 0), (s * 0.26, 0.58, 0), (s * 0.52, 0.86, 0), (s * 0.6, 1.14, 0), (s * 0.5, 1.4, 0)], [0.17, 0.17, 0.165, 0.15, 0.135], n=10, liso=2, pontas=(0, 0))
        tubo(m, "Ouro", J, [(s * 0.51, 1.38, 0), (s * 0.44, 1.56, 0), (s * 0.46, 1.78, 0)], [0.15, 0.12, 0.03], n=8, pontas=(0, 1))
        # a asa: três ossos e o pano com a beirada em bicos
        raiz = Vector((s * 0.58, 0.96, 0.02))
        dedos_ = [Vector((s * 1.0, 1.6, 0.1)), Vector((s * 1.12, 1.14, 0.12)), Vector((s * 0.94, 0.7, 0.08))]
        bicos = [dedos_[0], (dedos_[0] + dedos_[1]) / 2 * 0.86 + raiz * 0.14, dedos_[1], (dedos_[1] + dedos_[2]) / 2 * 0.86 + raiz * 0.14, dedos_[2], Vector((s * 0.5, 0.74, 0.02))]
        pano(m, (B, D), raiz, bicos)
        for p in dedos_:
            tubo(m, "Rubi", A, [tuple(raiz), tuple((raiz + p) / 2 + Vector((0, 0.05, 0))), tuple(p)], [0.075, 0.055, 0.035], n=5, pontas=(0, 2))
    for z in (-1, 1):
        lapidada(m, "Rubi", T, coracao(0.24, 7), (0, 0.62, z * 0.12), (0, 0, z), 0.13, 0.5, costas=True)
    elastico(m, k.JOIA, lambda: joia_solta(m, (A, B, A)))


def estilingue8(m):
    """A coroa: a forquilha virou uma tiara de gelo: cinco pontas de cada lado, um brilhante grande no meio e o cabo de ouro torcido."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    torno(m, "Azul", [J, J, J, GELO3, GELO3, J, J], [(0, -0.58), (0.16, -0.56), (0.22, -0.48), (0.165, -0.4), (0.165, 0.0), (0.165, 0.32), (0.23, 0.37), (0.2, 0.5)], 11)
    cristal(m, "Diamante", T, (0, -0.52, 0), (0, -1, 0), 0.22, 0.15, 6, 0.9, 0.3)
    for s in (-1, 1):
        tubo(m, "Ouro", J, [(0, 0.5, 0), (s * 0.26, 0.6, 0), (s * 0.44, 0.84, 0), (s * 0.5, 1.12, 0)], [0.17, 0.16, 0.145, 0.13], n=9, liso=2, pontas=(0, 0))
        cristal(m, "Diamante", T, (s * 0.5, 1.02, 0), (s * 0.02, 1, 0), 1.06, 0.21, 6, 0.75, 0.6, giro=30)
        for x, y, d, h, r in ((0.5, 0.98, (0.7, 1, 0), 0.76, 0.16), (0.44, 0.82, (1, 0.45, 0), 0.64, 0.155), (0.32, 0.64, (1, -0.05, 0), 0.5, 0.13), (0.18, 0.54, (0.7, -0.6, 0), 0.34, 0.11)):
            cristal(m, "Diamante", T, (s * x, y, 0), (s * d[0], d[1], d[2]), h, r, 5)
        for z in (-1, 1):
            brilhante(m, "Diamante", (B, B, A), (s * 0.35, 0.72, z * 0.14), (0, 0, z), 0.09, 6, False, 0.6)
    for z in (-1, 1):
        brilhante(m, "Diamante", T, (0, 0.62, z * 0.12), (0, 0, z), 0.25, 8, False, 0.5, 0.55)
        aro(m, "Ouro", J, 0.26, 0.045, (0, 0.62, z * 0.13), (0, 0, z), 11, 4)
    elastico(m, GELO3, lambda: joia_solta(m, (A, B, A)))


# --------------------------------------------------------------------------------------------------------------------- o Taco de Alumínio

PRETO, PRETO2, AMAR, VERM = C("2C2E38"), C("454857"), C("FFCE36"), C("EB4B44")  # a pega preta e as duas faixas de brinquedo


def pega_preta(m, pomo, pescoco, n=11, faixas=True):
    """O que todo taco de alumínio tem: o pomo, a pega de borracha preta e, no pescoço, a faixa amarela e a vermelha."""
    torno(m, "Pomo", pomo, [(0, -0.9), (0.22, -0.89), (0.27, -0.81), (0.24, -0.71), (0.15, -0.66)], n)
    torno(m, "Pega", [PRETO, PRETO, PRETO2, PRETO, PRETO2, PRETO, PRETO2, PRETO2], [(0.15, -0.68), (0.178, -0.64), (0.18, -0.3), (0.18, -0.24), (0.18, 0.18), (0.18, 0.24), (0.18, 0.62), (0.215, 0.66), (0.17, 0.74)], n)
    torno(m, "Pescoco", pescoco, [(0.165, 0.7), (0.18, 0.92), (0.24, 1.36)], n)
    if faixas:
        for y, r, c in ((0.9, 0.18, AMAR), (1.12, 0.21, VERM)):
            torno(m, "Faixa", c, [(r - 0.01, y - 0.07), (r + 0.04, y - 0.05), (r + 0.05, y + 0.05), (r + 0.02, y + 0.07)], n)


def aluminio1(m):
    """A tora: um tronco de fogueira de verdade na ponta do cabo, com a casca grossa, os anéis da idade e um brotinho."""
    A, B, D = k.TOM[1]
    pega_preta(m, D, A, 10)
    n = 14
    aneis = [[(x * (1 + 0.045 * (-1) ** j), yy, z * (1 + 0.045 * (-1) ** j)) for j, (x, yy, z) in enumerate(anel(r, y, n))] for y, r in ((1.3, 0.33), (1.42, 0.38), (2.0, 0.36), (2.6, 0.39), (3.18, 0.37))]
    pele(m, "Casca", lambda i, j: D if i < 0 else A, aneis, ((0, 1.24, 0), None))
    for i, a in enumerate((-100, -65, -30, 20, 75, 130, 170)):
        y, q = 1.6 + 0.37 * (i * 3 % 4), math.radians(a)
        c, w = 0.385 * math.cos(q), 0.385 * math.sin(q)
        veio(m, "Pomo", D, [(c, y, w), (c * 1.02, y + 0.26, w * 1.02), (c * 1.01, y + 0.5, w * 1.01)], 0.035)
    torno(m, "Miolo", [B, B, A, B, A], [(0.385, 3.17), (0.34, 3.25), (0.25, 3.25), (0.19, 3.25), (0.1, 3.25), (0, 3.25)], n)
    tubo(m, "Casca", A, [(0.3, 2.2, -0.1), (0.52, 2.38, -0.16), (0.58, 2.52, -0.18)], [0.12, 0.1, 0.09], n=7, pontas=(0, -1))
    folha(m, "Folha", k.FOLHA, (0.56, 2.48, -0.18), (0.6, 0.8, -0.2), 0.42, 0.28)
    folha(m, "Folha", k.FOLHA, (0.54, 2.44, -0.16), (0.9, -0.05, -0.5), 0.32, 0.22)
    for i, (y, a) in enumerate(((2.75, 200), (2.62, 235), (2.9, 225))):  # os cogumelos
        a = math.radians(a)
        torno(m, "Cogumelo", [k.CREME, B, B], [(0, 0), (0.17, 0), (0.13, 0.08), (0, 0.12)], 7, onde((0.34 * math.cos(a), y, 0.34 * math.sin(a)), (math.cos(a), 1.2, math.sin(a))) @ lp.place(scale=(1 + 0.3 * (i == 0),) * 3))


def aluminio2(m):
    """A coluna: um pedaço de templo: a base, o fuste canelado e lascado, o capitel de pedra clara e uma bola em cima."""
    A, B, D = k.TOM[2]
    pega_preta(m, D, A, 10)
    torno(m, "Pedra", [D, B, B, A], [(0.2, 1.28), (0.38, 1.34), (0.41, 1.44), (0.37, 1.52), (0.3, 1.56)], 13)
    aneis = [[(x * (1 - 0.1 * (j % 2)), y, z * (1 - 0.1 * (j % 2))) for j, (x, _, z) in enumerate(anel(r, 0, 16))] for r, y in ((0.35, 1.52), (0.37, 2.1), (0.34, 2.72))]
    pele(m, "Pedra", A, aneis)
    torno(m, "Pedra", [D, B], [(0.32, 2.66), (0.39, 2.74), (0.33, 2.82)], 13)
    torno(m, "Pedra", A, [(0.32, 2.8), (0.36, 2.86), (0.47, 2.98)], 13)
    m.box("Pedra", B, (0.96, 0.18, 0.96), (0, 3.06, 0), (0, 12, 0), bevel=0.06)
    bola(m, "Pedra", D, (0, 3.24, 0), 0.24, 9, 4)
    for x, y, z, r in ((0.28, 1.95, -0.22, 0.13), (-0.3, 2.45, -0.16, 0.11), (-0.1, 1.75, 0.34, 0.12)):  # as lascas
        pedra(m, "Pedra", D, (x, y, z), (r, r * 1.3, r * 0.6), int(y * 9), n=6, voltas=3, bruto=0.1, giro=(0, -50 if x > 0 else 40, 0))
    pts = [(0.37 * math.cos(t * 1.1 - 2.2), 1.5 + 0.26 * t, 0.37 * math.sin(t * 1.1 - 2.2)) for t in range(5)]
    tubo(m, "Musgo", k.FOLHA, pts, 0.035, n=4, pontas=(0, 1))
    for i in (1, 2, 3, 4):
        x, y, z = pts[i]
        folha(m, "Musgo", k.MUSGO if i % 2 else k.FOLHA, (x, y, z), (x * 1.4 + 0.2 * (-1) ** i, 0.5, z * 1.4), 0.26, 0.2)


def aluminio3(m):
    """O parafusão: a rosca de ferro inteira, a porca de cobre no pé dela e a cabeça sextavada com a fenda em cruz."""
    A, B, D = k.TOM[3]
    pega_preta(m, B, D, 11)
    perfil = [(0.26, 1.3)]
    for i in range(6):
        y = 1.5 + 0.19 * i
        perfil += [(0.39, y + 0.06), (0.3, y + 0.15)]
    torno(m, "Ferro", [D] + [(A if i % 2 else D) for i in range(len(perfil) - 2)], perfil, 12)
    seis = lambda r, y: anel(r, y, 6)  # noqa: E731
    pele(m, "Cobre", (lambda i, j: B), [seis(0.34, 1.3), seis(0.48, 1.36), seis(0.48, 1.58), seis(0.34, 1.64)], ((0, 1.29, 0), (0, 1.65, 0)), duro=True)
    torno(m, "Cobre", B, [(0.28, 2.6), (0.52, 2.63), (0.52, 2.71), (0.3, 2.74)], 14)
    pele(m, "Ferro", lambda i, j: (A, D)[j % 2] if i == 0 else A, [seis(0.54, 2.7), seis(0.54, 3.06), seis(0.45, 3.2)], (None, (0, 3.2, 0)), duro=True, onde=lp.place(rot=(0, 18, 0)))
    for g in (0, 90):
        m.box("Pega", PRETO, (0.56, 0.05, 0.12), (0, 3.2, 0), (0, g + 18, 0))
    for i in range(3):
        a = math.radians(120 * i + 48)
        rebite(m, "Cobre", B, (0.47 * math.cos(a), 2.88, 0.47 * math.sin(a)), (math.cos(a), 0, math.sin(a)), 0.09, 0.8, n=7)


def aluminio4(m):
    """O foguete: o bico vermelho, a escotilha azul, a listra e três aletas; o cabo é o fogo que ele deixou para trás."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    pega_preta(m, D, A, 12)
    torno(m, "Aco", [D, D, B, B, B, k.FUME, B, B, A, VERM, VERM, VERM, VERM],
          [(0.2, 1.24), (0.3, 1.22), (0.33, 1.34), (0.38, 1.62), (0.41, 2.0), (0.41, 2.3), (0.405, 2.4), (0.39, 2.6), (0.365, 2.76), (0.38, 2.8), (0.32, 3.02), (0.23, 3.2), (0.11, 3.36), (0, 3.42)], 15)
    for i in range(3):
        a = math.radians(120 * i - 60)
        c, q = math.cos(a), math.sin(a)
        pena(m, "Azul", k.FUME, [(c * r, y, q * r) for r, y in ((0.34, 1.94), (0.47, 1.72), (0.57, 1.46), (0.59, 1.24), (0.57, 1.12))], 0.38, 0.1, lado=(-q, 0, c), larguras=(1.15, 1.0, 0.72))
    for p in (-1, 1):
        torno(m, "Aco", [D, D, k.AGUA, k.AGUA], [(0.2, -0.06), (0.2, 0.05), (0.15, 0.08), (0.1, 0.09), (0, 0.11)], 12, onde((0, 2.12, p * 0.39), (0, 0, p)))
    bola(m, "Faixa", AMAR, (0, 3.44, 0), 0.09, 8, 4)


def aluminio5(m):
    """O abacaxi de ouro: os gomos lapidados em losango, as folhas em três andares e a base que parece um troféu."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    pega_preta(m, A, A, 12)
    torno(m, "Ouro", [B, B, B], [(0.2, 1.26), (0.36, 1.32), (0.36, 1.42), (0.26, 1.46)], 13)
    n, voltas = 12, []
    for i in range(8):
        t = i / 7
        voltas.append(anel(0.27 + 0.29 * math.sin(math.pi * (0.1 + 0.8 * t)) ** 0.8, 1.42 + 1.32 * t, n, giro=15 * (i % 2)))
    for i in range(6):  # cada gomo é um losango com o bico para fora
        faces = []
        a, b, c = voltas[i], voltas[i + 1], voltas[i + 2]
        for j in range(n):
            k1, k2 = ((j - 1) % n, j) if i % 2 == 0 else (j, (j + 1) % n)
            pe, topo, e, d = Vector(a[j]), Vector(c[j]), Vector(b[k1]), Vector(b[k2])
            meio = (pe + topo + e + d) / 4
            bico = tuple(meio + Vector((meio.x, 0, meio.z)).normalized() * 0.045)
            faces += [(B, (topo, e, bico)), (A, (topo, d, bico)), (A, (pe, e, bico)), (D, (pe, d, bico))]
        k.facetas(m, "Gomo", faces, (0, b[0][1], 0))
    for a, b, d in ((voltas[0], voltas[1], 0), (voltas[7], voltas[6], 1)):  # os meios gomos das duas pontas
        k.facetas(m, "Gomo", [(D if d == 0 else B, (a[j], a[(j + 1) % n], b[(j + (0 if d == 0 else 1)) % n])) for j in range(n)], (0, 2.0, 0))
    torno(m, "Ouro", A, [(0.38, 2.7), (0.28, 2.84), (0, 2.92)], n)
    for r, y, h, abre, q, g in ((0.17, 2.72, 0.56, 54, 6, 0), (0.12, 2.76, 0.72, 30, 6, 30), (0.05, 2.8, 0.92, 9, 4, 10)):  # as folhas
        for i in range(q):
            a = math.radians(360 / q * i + g)
            f = math.radians(abre)
            folha(m, "Folha", B if abre != 28 else A, (r * math.cos(a), y, r * math.sin(a)), (math.sin(f) * math.cos(a), math.cos(f), math.sin(f) * math.sin(a)), h, 0.28, cima=(-math.cos(a), 0.4, -math.sin(a)), curva=-0.3 * (abre > 10), grosso=0.045)


def aluminio6(m):
    """O cacto: gomos de esmeralda, dois braços, espinhos de cristal claro e a flor aberta na ponta."""
    A, B, D = k.TOM[6]
    pega_preta(m, D, D, 11)
    n = 16

    def gomos(y0, y1, r, q=6):
        aneis = []
        for i in range(q):
            t = i / (q - 1)
            f = r * (0.62 + 0.38 * math.sin(math.pi * min(1, t * 1.35 + 0.18) / 1.0) if t < 0.5 else math.cos((t - 0.5) * math.pi * 0.82) ** 0.5)
            aneis.append([(x * (1.1 if j % 2 == 0 else 0.86), y0 + (y1 - y0) * t, z * (1.1 if j % 2 == 0 else 0.86)) for j, (x, _, z) in enumerate(anel(f, 0, n))])
        return aneis
    corpo = gomos(1.3, 3.2, 0.41, 7)
    pele(m, "Cacto", lambda i, j: B if j % 4 == 0 else A if j % 2 == 0 else D, corpo, ((0, 1.26, 0), (0, 3.26, 0)), duro=True)
    for s, y, h in ((1, 1.86, 0.74), (-1, 2.16, 0.62)):
        tubo(m, "Cacto", lambda i, j: (B, A, D, A, B, A, D, A)[j], [(s * 0.3, y, 0), (s * 0.58, y + 0.02, 0), (s * 0.72, y + 0.2, 0), (s * 0.73, y + h, 0)], [0.13, 0.15, 0.16, 0.15], n=8, pontas=(0, 2))
        for q in (0.3, 0.55):
            cristal(m, "Espinho", (B, B, A), (s * 0.85, y + q, 0), (s, 0.4, 0), 0.2, 0.05, 4, 1.0, 0.2)
        cristal(m, "Espinho", (B, B, A), (s * 0.73, y + h * 0.8, -0.13), (0, 0.4, -1), 0.2, 0.05, 4, 1.0, 0.2)
    for i in range(9):  # os espinhos
        a, y = math.radians(45 * (i * 3 % 8)), 1.62 + 0.15 * i
        r = 0.41 if y < 2.7 else 0.36
        cristal(m, "Espinho", (B, B, A), (r * math.cos(a), y, r * math.sin(a)), (math.cos(a), 0.5, math.sin(a)), 0.22, 0.055, 4, 1.0, 0.2)
    coroa(m, "Flor", (k.RUB2, C("FBC3CC"), k.RUB2), (0, 3.18, 0), (0, 1, 0), 0.1, (0.42,), abre=56, larg=0.27, n=7, fundo=0.45)
    bola(m, "Faixa", AMAR, (0, 3.28, 0), 0.12, 8, 4)


def petala(m, cor, a, y0, y1, r0, r1, larg, abre, label="Petala"):
    """Uma pétala gorda da rosa, curvada em volta do miolo, com a beirada de cima redonda e virada para fora."""
    aneis = []
    for t, w, r in ((0.0, 0.5, r0), (0.36, 0.95, r0 + (r1 - r0) * 0.75), (0.7, 1.0, r1), (0.92, 0.8, r1 + abre * 0.6)):
        y, fila, tras = y0 + (y1 - y0) * t, [], []
        for u in (-1, -0.5, 0, 0.5, 1):
            b, cai = a + u * larg * w, 0.2 * u * u * t * t
            for q, onde_ in ((r - 0.02 * abs(u), fila), (r - 0.07 - 0.0 * abs(u), tras)):
                onde_.append((q * math.cos(b), y - cai, q * math.sin(b)))
        aneis.append(fila + tras[::-1])
    r = r1 + abre - 0.02
    pele(m, label, cor, aneis, ((r0 * 0.9 * math.cos(a), y0 - 0.04, r0 * 0.9 * math.sin(a)), (r * math.cos(a), y1, r * math.sin(a))), liso=True)


def aluminio7(m):
    """A rosa: três voltas de pétalas de rubi em volta de um botão, as folhas de ouro por baixo e os espinhos no cabo."""
    A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    pega_preta(m, J, D, 11)
    for i, (y, a) in enumerate(((0.8, 20), (1.02, 160), (1.26, 280))):
        a = math.radians(a)
        cristal(m, "Ouro", (J, J, J), (0.17 * math.cos(a), y, 0.17 * math.sin(a)), (math.cos(a), 0.45, math.sin(a)), 0.26, 0.07, 5, 1.0, 0.15)
    torno(m, "Petala", [D, D, A, A, B, B], [(0.2, 1.3), (0.34, 1.6), (0.37, 2.2), (0.32, 2.9), (0.22, 3.2), (0.14, 3.16), (0, 3.0)], 11)
    for q, (cor, y0, y1, r0, r1, larg, abre, g) in enumerate(((A, 1.5, 3.4, 0.3, 0.43, 0.95, 0.0, 0), (D, 1.42, 3.16, 0.32, 0.53, 0.95, 0.14, 60), (A, 1.36, 2.8, 0.3, 0.6, 0.98, 0.26, 0))):
        for i in range(3):
            petala(m, cor, math.radians(120 * i + g), y0, y1, r0, r1, larg, abre)
    pts = [(r * math.cos(t), y, r * math.sin(t)) for t, r, y in ((0, 0.24, 3.2), (1.6, 0.2, 3.25), (3.2, 0.15, 3.29), (4.8, 0.09, 3.32), (6.2, 0.04, 3.34))]
    tubo(m, "Petala", B, pts, [0.06, 0.06, 0.055, 0.05, 0.03], n=5, pontas=1)
    for i in range(5):  # as folhas de ouro
        a = math.radians(72 * i + 20)
        folha(m, "Ouro", J, (0.16 * math.cos(a), 1.36, 0.16 * math.sin(a)), (math.cos(a), 0.55, math.sin(a)), 0.56, 0.3, curva=0.35, grosso=0.05)


def aluminio8(m):
    """O cetro do floco de neve: seis pontas de diamante em volta de um brilhante gigante, dos dois lados, num cabo de gelo com ouro."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    pega_preta(m, J, J, 11)
    tubo(m, "Diamante", lambda i, j: (B, A, D, D, A, B)[j], [(0, 1.24, 0), (0, 1.75, 0), (0, 2.2, 0)], [0.24, 0.29, 0.22], n=6, pontas=(0, -1), duro=True, torce=30)
    torno(m, "Ouro", J, [(0.18, 2.12), (0.28, 2.16), (0.28, 2.24), (0.1, 2.3)], 11)
    torno(m, "Ouro", J, [(0.2, 1.22), (0.33, 1.26), (0.33, 1.36), (0.24, 1.4)], 12)
    c = Vector((0, 2.92, 0))
    for i in range(6):
        a = math.radians(60 * i + 90)
        d = Vector((math.cos(a), math.sin(a), 0))
        n_ = Vector((-d.y, d.x, 0))
        comp = 1.16 if i != 3 else 0.82
        cristal(m, "Diamante", T, tuple(c + d * 0.18), tuple(d), comp - 0.18, 0.21, 6, 0.8, 0.66)
        if i != 3:
            for s in (-1, 1):
                cristal(m, "Diamante", T if s > 0 else (B, B, A), tuple(c + d * 0.46), tuple(d * 0.72 + n_ * s), 0.38, 0.13, 5, 0.8, 0.55)
    for q in range(4):  # as lascas que saem do anel de baixo
        a = math.radians(90 * q + 45)
        cristal(m, "Diamante", T, (0.2 * math.cos(a), 1.32, 0.2 * math.sin(a)), (0.7 * math.cos(a), 1, 0.7 * math.sin(a)), 0.56, 0.13, 5)
    for p in (-1, 1):
        brilhante(m, "Diamante", T, tuple(c + Vector((0, 0, p * 0.14))), (0, 0, p), 0.46, 8, False, 0.55, 0.56, giro=22.5)
        aro(m, "Ouro", J, 0.47, 0.065, tuple(c + Vector((0, 0, p * 0.1))), (0, 0, p), 14, 4)


# ---------------------------------------------------------------------------------------------------------------------------- a Pistola

PY, PONTA = 0.74, -1.74  # a altura do cano e a boca, as da Pistola.py


def boca_laranja(m, r=0.27, z=PONTA, comp=0.24, n=12, fundo=C("6E3A18"), y=PY, cor=k.LARANJA):
    """A boca larga laranja, que diz que é de brinquedo."""
    cano(m, "Laranja", [cor, cor, cor, fundo], [(r * 0.8, -z - comp), (r, -z - comp + 0.05), (r, -z - 0.05), (r * 0.72, -z), (0, -z - 0.12)], y, n)


def pistola1(m):
    """A de rolha: um bloco de pau serrado, o cano de bambu, a rolha pendurada no barbante e o elástico que dispara."""
    A, B, D = k.TOM[1]
    m.slab("Pau", A, lp.rounded_outline([(0.42, 0.5), (0.36, 1.04), (-0.86, 1.0), (-0.9, 0.5)], 0.13, 2), 0.46, plane="ZY", bevel=0.08, segments=1)
    cano(m, "Bambu", [B, D, D, B], [(0.2, 0.8), (0.2, 1.12), (0.24, 1.16), (0.24, 1.22), (0.2, 1.26)][:5], PY, 10)
    cano(m, "Bambu", B, [(0.2, 1.24), (0.21, 1.6)], PY, 10)
    boca_laranja(m, 0.25, comp=0.2, n=11, fundo=D)
    for x, z in ((0.235, 0.18), (0.235, -0.62), (-0.235, 0.18), (-0.235, -0.62)):
        rebite(m, "Escuro", D, (x, 0.88, z), (x, 0, 0), 0.055, n=5)
    for y0, z0, z1 in ((0.66, 0.3, -0.2), (0.76, -0.1, -0.7), (0.94, 0.1, -0.35)):
        for s in (-1, 1):
            veio(m, "Escuro", D, [(s * 0.225, y0, z0), (s * 0.235, y0 + 0.02, (z0 + z1) / 2), (s * 0.225, y0 - 0.01, z1)], 0.022)
    # a rolha no barbante
    tubo(m, "Corda", k.CORDA, [(0.18, 0.62, -1.5), (0.26, 0.36, -1.56), (0.24, 0.16, -1.46), (0.22, 0.02, -1.4)], 0.032, n=4, pontas=0)
    torno(m, "Rolha", C("D9A066"), [(0, -0.26), (0.11, -0.25), (0.14, 0.0), (0.12, 0.03), (0, 0.04)], 8, onde((0.22, 0.0, -1.4), (0.1, 1, 0.1)))
    for s in (-1, 1):  # o elástico e o gatilho de prego
        tubo(m, "Elastico", FITA, [(s * 0.26, 0.74, -0.8), (s * 0.27, 0.9, -0.3), (s * 0.1, 1.12, 0.2)], 0.04, n=5, pontas=(1, 0))
    tubo(m, "Pau", D, [(0, 0.95, 0.24), (0, 1.16, 0.2), (0, 1.24, 0.28)], [0.09, 0.08, 0.07], n=6, pontas=(0, 2))
    punho(m, A, D, n=8, topo=0.6)
    gatilho(m, y=0.52)


def pistola2(m):
    """A da caverna: um seixo comprido furado, amarrado num osso que faz de cano, com uma concha de mira e dente de bicho."""
    A, B, D = k.TOM[2]
    with m.em((0, 0.8, -0.22), (4, 0, 0)):
        pedra(m, "Pedra", A, (0, 0, 0), (0.3, 0.3, 0.66), 6, n=11, voltas=5, e=2.7, bruto=0.04)
    pedra(m, "Pedra", B, (0.2, 0.92, -0.05), (0.13, 0.12, 0.26), 3, n=7, voltas=3)
    pedra(m, "Pedra", D, (-0.2, 0.9, -0.3), (0.12, 0.13, 0.24), 4, n=7, voltas=3)
    cano(m, "Osso", k.CREME, [(0.17, 0.7), (0.15, 1.1), (0.17, 1.42)], PY, 9)  # o osso
    for a in (0, 180):
        a = math.radians(a)
        bola(m, "Osso", k.CREME, (0.12 * math.cos(a), PY + 0.02, -1.45), 0.17, 8, 4)
    boca_laranja(m, 0.24, comp=0.26, n=10, fundo=D)
    corda(m, "Corda", k.CORDA, 0.74, 0.21, 3, 0.05, 10, c=(0, PY, 0), para=FRENTE)
    for i in range(5):  # a concha de mira
        a = math.radians(-50 + 25 * i)
        pena(m, "Osso", k.CREME if i % 2 else C("F2B8A0"), [(0.3 * t * math.sin(a), 1.06 + 0.34 * t * math.cos(a), -0.42) for t in (0, 0.3, 0.62, 0.92, 1.0)], 0.15, 0.09, lado=(0, 0, 1), n=4)
    bola(m, "Musgo", k.MUSGO, (0.08, 1.06, 0.18), 0.17, 7, 3, (1.1, 0.5, 1.2), (12, 0, -10))
    punho(m, k.MAD, n=8, topo=0.66)
    corda(m, "Corda", k.CORDA, 0.36, 0.22, 2, 0.05, 9, c=(0, 0, 0.03), oval=1.2)
    gatilho(m, y=0.58)


def pistola3(m):
    """A maria-fumaça: a caldeira, a chaminé de cobre, a cabine do maquinista e as rodas; o farol da frente é a boca laranja."""
    A, B, D = k.TOM[3]
    cano(m, "Ferro", [A, B, B, A, B, B, D, D], [(0.26, 0.02), (0.26, 0.5), (0.3, 0.52), (0.3, 0.6), (0.26, 0.62), (0.26, 1.08), (0.3, 1.1), (0.3, 1.46), (0.2, 1.5)], PY + 0.06, 11)
    boca_laranja(m, 0.25, comp=0.28, n=11, fundo=D, y=PY + 0.02)
    # a cabine
    m.slab("Ferro", D, lp.rounded_outline([(0.36, 0.44), (0.36, 1.12), (-0.06, 1.12), (-0.06, 0.44)], 0.07, 1), 0.56, plane="ZY", bevel=0.04, segments=1)
    m.slab("Cobre", B, lp.rounded_outline([(0.44, 1.1), (0.37, 1.21), (-0.08, 1.21), (-0.14, 1.1)], 0.05, 1), 0.66, plane="ZY", bevel=0.04, segments=1)
    for s in (-1, 1):
        m.box("Janela", C("FFD690"), (0.03, 0.22, 0.24), (s * 0.28, 0.92, 0.15))
        for z, r in ((-0.38, 0.2), (-0.88, 0.2)):  # as rodas
            torno(m, "Cobre", [D, B, D, B], [(0, -0.05), (r, -0.05), (r, 0.05), (r * 0.68, 0.06), (0, 0.1)], 11, onde((s * 0.27, 0.54, z), (s, 0, 0)))
        m.box("Ferro", A, (0.05, 0.08, 0.6), (s * 0.37, 0.5, -0.63))
    torno(m, "Cobre", [D, D, B, B, D], [(0.12, 1.0), (0.1, 1.16), (0.11, 1.28), (0.2, 1.41), (0.18, 1.46), (0, 1.4)], 11, onde((0, 0, -1.2)))
    bola(m, "Cobre", B, (0, 1.06, -0.72), 0.14, 8, 3)
    punho(m, D, B, n=8, topo=0.62)
    gatilho(m, A, y=0.5)


def pistola4(m):
    """A de raio: a gota de aço dos filmes antigos, com a redoma azul, três discos no cano e a bolota laranja na ponta."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    cano(m, "Aco", [k.FUME, D, A, A, A, B, B, D], [(0, -0.6), (0.14, -0.56), (0.2, -0.46), (0.34, -0.16), (0.37, 0.12), (0.33, 0.44), (0.3, 0.5), (0.24, 0.6), (0.1, 0.72)], PY + 0.06, 14)
    cano(m, "Aco", B, [(0.1, 0.66), (0.09, 1.6)], PY + 0.02, 9)
    for z, r in ((0.82, 0.36), (1.02, 0.31), (1.22, 0.26)):  # os discos
        cano(m, "Azul", k.FUME, [(0.08, z - 0.05), (r, z - 0.03), (r, z + 0.03), (0.08, z + 0.05)], PY + 0.02, 12)
    cano(m, "Laranja", [k.LARANJA, k.LARANJA, k.LARANJA, k.LARANJA, k.FUME], [(0.09, 1.36), (0.2, 1.44), (0.23, 1.56), (0.19, 1.68), (0.2, 1.76), (0, 1.66)], PY + 0.02, 12)
    torno(m, "Redoma", [B, k.AGUA, k.AGUA, k.AGUA], [(0.24, 1.0), (0.24, 1.1), (0.21, 1.26), (0.12, 1.37), (0, 1.41)], 12, onde((0, 0, -0.02)), oval=1.35)
    for i, a in enumerate((90, 0, 180)):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        pena(m, "Azul", k.FUME, [(c * r, PY + 0.06 + q * r, z) for r, z in ((0.14, 0.0), (0.38, 0.18), (0.58, 0.44), (0.68, 0.66), (0.7, 0.8))], 0.42, 0.1, lado=(-q, c, 0), larguras=(1.1, 1.0, 0.7))
    for s in (-1, 1):
        torno(m, "Aco", [B, k.LARANJA], [(0.13, 0), (0.11, 0.05), (0, 0.06)], 9, onde((s * 0.34, PY + 0.06, -0.1), (s, 0, -0.1)))
    punho(m, k.FUME, B, n=10, topo=0.6)
    gatilho(m, D, y=0.52)


def pistola5(m):
    """A lâmpada mágica: a barriga de ouro, o bico comprido que acaba na boca laranja, a tampa com a bolinha e a alça em caracol."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    torno(m, "Ouro", [B, B, D, A, A, A, B, B], [(0.16, 0.38), (0.26, 0.42), (0.24, 0.5), (0.3, 0.56), (0.44, 0.74), (0.42, 0.92), (0.27, 1.08), (0.3, 1.12), (0.26, 1.17)], 15, onde((0, 0, -0.16)), oval=1.4)
    torno(m, "Ouro", [B, A, A], [(0.27, 1.14), (0.25, 1.2), (0.12, 1.34), (0.05, 1.38)], 13, onde((0, 0, -0.16)), oval=1.4)
    bola(m, "Veludo", k.VINHO, (0, 1.46, -0.16), 0.12, 9, 4)
    linha = [(0, 0.76, -0.55), (0, 0.7, -0.86), (0, 0.66, -1.12), (0, 0.72, -1.36), (0, 0.76, -1.56)]
    tubo(m, "Ouro", A, linha, [0.3, 0.2, 0.15, 0.15, 0.18], n=11, liso=2, pontas=0, oval=1.0)
    torno(m, "Ouro", B, [(0.15, -0.04), (0.2, 0), (0.15, 0.04)], 10, onde((0, 0.67, -1.02), (0, -0.1, -1)))
    boca_laranja(m, 0.25, comp=0.2, n=12, fundo=D, y=0.77)
    rolo = [(0, 1.0 + v, 0.76 + u) for u, v in espiral(0.31, 0.09, 1.2, 10, 215)]  # a alça
    tubo(m, "Ouro", A, [(0, 0.76, 0.34), (0, 0.72, 0.48)] + rolo, [0.12, 0.11] + [0.1] * 5 + [0.09] * 4 + [0.1, 0.12], n=8, pontas=(0, 2))
    for s in (-1, 1):
        lapidada(m, "Veludo", (k.VINHO, C("B8586C"), C("6E2230")), octogono(0.26, 0.2), (s * 0.43, 0.8, -0.16), (s, 0.1, 0), 0.08, 0.6)
        folha(m, "Ouro", B, (s * 0.36, 0.72, -0.4), (s * 0.35, 0.35, -1), 0.46, 0.2, curva=-0.3, grosso=0.05)
    punho(m, k.VINHO, B, topo=0.5)
    gatilho(m, A, y=0.46, frente=0.12)


def pistola6(m):
    """O camaleão: o topete de esmeralda, os olhos de torre, o rabo enrolado e a língua laranja esticada: a bolota dela é a boca."""
    T = A, B, D = k.TOM[6]
    tubo(m, "Camaleao", lambda i, j: B if j in (6, 7, 8) else A, [(0, 0.76, 0.5), (0, 0.82, 0.24), (0, 0.86, -0.16), (0, 0.86, -0.52), (0, 0.84, -0.78)], [0.13, 0.26, 0.34, 0.31, 0.3], n=12, liso=2, pontas=(1, 0), oval=1.05, giro=15)
    rolo = [(0, 0.96 + v, 0.72 + u) for u, v in espiral(0.27, 0.07, 1.35, 11, 235)]
    tubo(m, "Camaleao", lambda i, j: A if i % 3 else D, [(0, 0.74, 0.36)] + rolo, [0.15, 0.13, 0.12, 0.11, 0.105, 0.1, 0.095, 0.09, 0.085, 0.08, 0.075, 0.08, 0.09], n=8, pontas=(0, 2))
    # a cabeça: a boca comprida e o topete
    tubo(m, "Camaleao", lambda i, j: B if j in (6, 7, 8) else A, [(0, 0.84, -0.7), (0, 0.84, -0.96), (0, 0.8, -1.2), (0, 0.76, -1.36)], [0.31, 0.32, 0.23, 0.14], n=12, pontas=(0, 2), oval=1.0, giro=15)
    for s in (-1, 1):
        torno(m, "Camaleao", [D, B], [(0.17, 0), (0.14, 0.12), (0.09, 0.17)], 9, onde((s * 0.22, 0.98, -0.98), (s * 1, 0.35, -0.35)))
        olho(m, (s * 0.35, 1.03, -1.03), (s * 1, 0.3, -0.45), 0.11, (0, 0))
        tubo(m, "Camaleao", D, [(s * 0.25, 0.7, -1.08), (s * 0.14, 0.7, -1.3), (0, 0.7, -1.38)], 0.03, n=4, pontas=1)
        for z, h in ((-0.1, 0.17), (-0.44, 0.2)):  # as pintas
            bola(m, "Camaleao", B, (s * 0.31, 0.92, z), 0.1, 7, 3, (0.5, 1, 1.2))
    for i, (z, y, h, r) in enumerate(((-0.86, 1.08, 0.5, 0.17), (-0.6, 1.12, 0.36, 0.13), (-0.34, 1.13, 0.3, 0.12), (-0.08, 1.12, 0.26, 0.11), (0.18, 1.04, 0.22, 0.1))):
        cristal(m, "Esmeralda", T if i % 2 else (B, B, A), (0, y, z), (0, 1, 0.65), h, r, 5)
    tubo(m, "Laranja", k.LARANJA, [(0, 0.75, -1.3), (0, 0.72, -1.5), (0, PY, PONTA + 0.16)], [0.09, 0.08, 0.1], n=8, pontas=0)
    bola(m, "Laranja", k.LARANJA, (0, PY, PONTA + 0.14), 0.19, 10, 5)
    punho(m, D, B, topo=0.66)
    corda(m, "Corda", k.CORDA, -0.2, 0.225, 3, 0.045, 10, c=(0, 0, 0.09), oval=1.18)
    gatilho(m, D, y=0.58)


def pistola7(m):
    """O dragãozinho: chifres de ouro, asas abertas, espinhos nas costas, e o fogo que ele cospe é a boca laranja."""
    T = A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    tubo(m, "Dragao", lambda i, j: k.CREME if j in (6, 7, 8) else A, [(0, 0.78, 0.46), (0, 0.8, 0.12), (0, 0.8, -0.3), (0, 0.86, -0.86)], [0.17, 0.27, 0.31, 0.27], n=12, liso=2, pontas=(1, 0), giro=15)
    tubo(m, "Dragao", A, [(0, 0.78, 0.4), (0, 0.84, 0.68), (0, 1.02, 0.8), (0, 1.26, 0.82)], [0.16, 0.12, 0.09, 0.07], n=8, liso=2, pontas=0)
    lapidada(m, "Dragao", T, coracao(0.17, 6), (0, 1.32, 0.86), (0, 0.2, 1), 0.06, 0.6, costas=True)  # a ponta do rabo
    # a cabeça
    bola(m, "Dragao", A, (0, 0.92, -0.86), 0.33, 11, 5, (1.0, 0.92, 1.0))
    tubo(m, "Dragao", A, [(0, 0.86, -0.98), (0, 0.82, -1.24), (0, 0.8, -1.42)], [0.27, 0.23, 0.19], n=11, pontas=(0, 2), oval=0.8)
    for s in (-1, 1):
        rebite(m, "Dragao", D, (s * 0.09, 0.95, -1.5), (0.3 * s, 0.7, -0.6), 0.05, n=6)
        olho(m, (s * 0.24, 1.02, -1.06), (s * 0.75, 0.35, -0.75), 0.135, (0, 0))
        tubo(m, "Ouro", J, [(s * 0.17, 1.14, -0.8), (s * 0.24, 1.38, -0.66), (s * 0.2, 1.56, -0.44)], [0.09, 0.075, 0.02], n=7, liso=2, pontas=(0, 1))
        # a asa
        raiz = Vector((s * 0.24, 1.0, -0.2))
        ossos = [Vector((s * 0.62, 1.66, 0.16)), Vector((s * 0.86, 1.32, 0.42)), Vector((s * 0.74, 0.92, 0.5))]
        bicos = [ossos[0], (ossos[0] + ossos[1]) / 2 * 0.86 + raiz * 0.14, ossos[1], (ossos[1] + ossos[2]) / 2 * 0.86 + raiz * 0.14, ossos[2], Vector((s * 0.26, 0.9, 0.14))]
        pano(m, (B, D), raiz, bicos)
        for p in ossos:
            tubo(m, "Dragao", A, [tuple(raiz), tuple((raiz + p) / 2 + Vector((0, 0.04, 0))), tuple(p)], [0.065, 0.05, 0.03], n=5, pontas=(0, 2))
    for z, y, h in ((-0.52, 1.06, 0.26), (-0.26, 1.08, 0.28), (0.0, 1.06, 0.26), (0.24, 1.0, 0.22)):
        cristal(m, "Ouro", (J, J, J), (0, y, z), (0, 1, 0.6), h, 0.1, 5, 0.9, 0.4, oval=0.6)
    # o fogo: a boca laranja com três línguas em volta
    boca_laranja(m, 0.2, comp=0.3, n=10, fundo=C("FFD24A"), y=0.77)
    for i in range(5):
        a = math.radians(72 * i + 90)
        cristal(m, "Laranja", (k.LARANJA, k.LARANJA, k.LARANJA), (0.13 * math.cos(a), 0.77 + 0.13 * math.sin(a), -1.56), (0.45 * math.cos(a), 0.45 * math.sin(a), -1), 0.32, 0.085, 5, 0.9, 0.35, fundo=True)
    punho(m, D, J, topo=0.62)
    gatilho(m, J, y=0.52, frente=0.1)


def pistola8(m):
    """A nave de gelo: o casco é um cristal comprido, com o brilhante de cabine, duas asas de lâmina para trás e os motores de ouro."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    # o casco: oito lados, achatado, fino na frente
    oito = lambda w, h, z, y: [(x, y + v, z) for x, v in ((-w * 0.45, -h), (w * 0.45, -h), (w, -h * 0.25), (w, h * 0.25), (w * 0.45, h), (-w * 0.45, h), (-w, h * 0.25), (-w, -h * 0.25))]  # noqa: E731
    tons = (D, D, A, B, B, B, A, D)
    aneis = [oito(w, h, z, y) for w, h, z, y in ((0.18, 0.16, 0.56, 0.84), (0.33, 0.3, 0.22, 0.84), (0.36, 0.32, -0.3, 0.82), (0.24, 0.24, -0.98, 0.78), (0.17, 0.17, -1.46, 0.75))]
    pele(m, "Diamante", lambda i, j: tons[(j + 2 * (i % 2)) % 8], aneis, ((0, 0.84, 0.6), None), duro=True)
    boca_laranja(m, 0.24, comp=0.24, n=12, fundo=D)
    cano(m, "Ouro", J, [(0.18, 1.36), (0.25, 1.39), (0.25, 1.46), (0.18, 1.5)], PY + 0.01, 12)
    brilhante(m, "Diamante", T, (0, 1.1, -0.3), (0, 1, -0.12), 0.27, 8, False, 0.62, 0.55, oval=1.45)
    aro(m, "Ouro", J, 0.28, 0.04, (0, 1.1, -0.3), (0, 1, -0.12), 12, 4, oval=1.42)
    for s in (-1, 1):
        # a asa: uma lâmina de cristal chata, varrida para trás
        w0, w1, w2 = (s * 0.3, 0.82, -0.62), (s * 0.3, 0.8, 0.26), (s * 1.12, 0.7, 0.6)
        w3 = (s * 1.08, 0.7, 0.26)
        alto, baixo = (s * 0.42, 0.92, -0.06), (s * 0.42, 0.7, -0.06)
        k.facetas(m, "Diamante", [(B, (w0, w3, alto)), (A, (w3, w2, alto)), (B, (w2, w1, alto)), (D, (w0, w3, baixo)), (D, (w3, w2, baixo)), (A, (w2, w1, baixo))], (s * 0.42, 0.81, -0.06))
        cristal(m, "Diamante", T, (s * 1.09, 0.7, 0.5), (0, 0.12, -1), 0.78, 0.13, 5, 0.9, 0.5, fundo=True)
        tubo(m, "Ouro", J, [(s * 0.31, 0.82, -0.66), (s * 0.66, 0.77, -0.22), (s * 1.1, 0.71, 0.28)], [0.04, 0.045, 0.03], n=5, pontas=1)
        cano_z(m, "Ouro", [J, J, J, D], [(0.09, 0.0), (0.15, 0.1), (0.15, 0.42), (0.12, 0.5), (0, 0.44)], (s * 0.22, 0.98, 0.14), 9)
        cristal(m, "Diamante", T, (s * 0.2, 1.06, 0.3), (s * 0.5, 1, 0.75), 0.68, 0.15, 5)
    cristal(m, "Diamante", T, (0, 1.02, 0.34), (0, 1, 0.85), 0.72, 0.15, 5)
    punho(m, GELO3, J, topo=0.6)
    torno(m, "Ouro", J, [(0.24, 0.4), (0.27, 0.43), (0.27, 0.5), (0.24, 0.53)], 10, onde((0, 0, 0.02)), e=3, oval=1.22)
    gatilho(m, J, y=0.52)


# ---------------------------------------------------------------------------------------------------------------------------------- a lista

ARMAS = dict(Soco=(soco1, soco2, soco3, soco4, soco5, soco6, soco7, soco8), Chinelo=(chinelo1, chinelo2, chinelo3, chinelo4, chinelo5, chinelo6, chinelo7, chinelo8),
             TacoMadeira=(madeira1, madeira2, madeira3, madeira4, madeira5, madeira6, madeira7, madeira8), PeDeCabra=(cabra1, cabra2, cabra3, cabra4, cabra5, cabra6, cabra7, cabra8),
             Estilingue=(estilingue1, estilingue2, estilingue3, estilingue4, estilingue5, estilingue6, estilingue7, estilingue8),
             TacoAluminio=(aluminio1, aluminio2, aluminio3, aluminio4, aluminio5, aluminio6, aluminio7, aluminio8), Pistola=(pistola1, pistola2, pistola3, pistola4, pistola5, pistola6, pistola7, pistola8))


def faz(arma, grau):
    m = Arma(f"Arma{arma}{grau}", grau, VISTA[arma])
    if arma == "Estilingue":  # o jogo esconde os três
        for rotulo in ("Band", "Pouch", "Stone"):
            m.separate(rotulo)
    ARMAS[arma][grau - 1](m)
    return m


def build():
    return [faz(arma, i + 1) for arma, graus in ARMAS.items() for i in range(len(graus))]


if __name__ == "__main__":
    lp.run(build)
