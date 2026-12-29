"""As armas de atirar nos oito minérios (Shared/LevelBook, Ores): a Lança-Rede, a Escopeta de Espuma e a Bazuca de Grana, e as coisas que elas atiram.

AS MEDIDAS (studs, no quadro da arma: a pega na origem, a frente para -Z; valem para os oito degraus de cada uma):
                    boca (de onde sai o tiro)   mão de apoio (o meio da palma)   o que voa
  LancaRede         (0, 0.86, -2.05)            (0, 0.5, -1.0), por baixo        RedeVoando -> RedePreso nas pernas de quem levou
  EscopetaEspuma    (0, 0.8, -2.2)              (0, 0.52, -1.25), na telha       BolaEspuma
  BazucaGrana       (0, 1.0, -2.25)             (0, 0.12, -1.0), no cabo da frente   MacoGrana
O punho de trás é o da Pistola (a mesma inclinação e a mesma grossura). A Bazuca fica em cima do ombro direito: o cano passa em y = 1, com o fundo em z = 1,3.

Os nomes: Arma<Id><degrau>, de ArmaLancaRede1 (Madeira) a ArmaLancaRede8 (Diamante). Cada degrau é uma ideia, não a mesma arma pintada:
  LancaRede       1 o samburá de pesca  2 o pilão  3 a manivela  4 o torpedo  5 a corneta do rei  6 a planta carnívora  7 o caranguejo  8 a coroa de gelo
  EscopetaEspuma  1 o balde  2 o tanque de pedra  3 a caldeira  4 a máquina de lavar  5 a banheira com o pato  6 o perfume  7 a taça de sorvete  8 o globo de gelo
  BazucaGrana     1 o tronco oco  2 o canhão de pedra  3 o cofre  4 a turbina  5 o banco  6 o jacaré  7 o canhão de circo  8 o diamante de máscara

Rodar: python3 avenida/art/blender/build_all.py ArmasMinerioTiro"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import ArmasMinerioKit as k  # noqa: E402
import lowpoly as lp  # noqa: E402
from ArmasMinerioKit import (C, M, Arma, anel, aro, aro_livre, bola, brilhante, coracao, coroa, corda, cristal, curve, espiral, espuma, folha, lapidada, moeda, nota,  # noqa: E402
                             octogono, olho, onde, pedra, pele, pena, rebite, torno, tubo)

FRENTE = (0, 0, -1)
BOCA = dict(LancaRede=(0, 0.86, -2.05), EscopetaEspuma=(0, 0.8, -2.2), BazucaGrana=(0, 1.0, -2.25))
APOIO = dict(LancaRede=(0, 0.5, -1.0), EscopetaEspuma=(0, 0.52, -1.25), BazucaGrana=(0, 0.12, -1.0))
VISTA = (1.5, 0.62, -0.95)
FIO, FIO2 = k.CORDA, C("C9A66C")  # o fio da rede


# ----------------------------------------------------------------------------------------------------------------------- o que é de todas


def punho(m, cor, pe=None, n=10, e=3.0, larg=0.21, topo=0.7, label="Punho"):
    """O punho da Pistola: inclinado, de canto redondo. pe: a cor da sola dele."""
    linha = [(topo, 0.27), (0.28, 0.25), (-0.08, 0.235), (-0.4, 0.265), (-0.53, 0.275), (-0.6, 0.22)]
    aneis = [anel(larg if y > -0.55 else larg * 0.8, y, n, e, oval=f / larg if y > -0.55 else f / larg / 0.8, cz=0.02 + (0.46 - y) * 0.17) for y, f in linha]
    pele(m, label, (lambda i, j: pe if i >= 3 else cor) if pe else cor, aneis, ((0, topo + 0.01, -0.02), (0, -0.61, 0.2)))


def gatilho(m, guarda=None, y=0.66, z=-0.44):
    """O gatilho laranja de brinquedo e, com `guarda`, o aro em volta dele."""
    tubo(m, "Gatilho", k.LARANJA, [(0, y, z), (0, y - 0.17, z - 0.05), (0, y - 0.3, z + 0.02)], [0.07, 0.065, 0.045], n=6, pontas=(0, 2))
    if guarda:
        tubo(m, "Punho", guarda, [(0, y, z + 0.16), (0, y - 0.34, z + 0.12), (0, y - 0.44, z - 0.12), (0, y - 0.3, z - 0.34), (0, y, z - 0.38)], 0.05, n=5, pontas=0)


def cano(m, label, cor, perfil, y, n=12, x=0.0, **kw):
    """Um torno deitado, apontando para a frente: perfil [(raio, quanto para a frente da pega), ...]."""
    torno(m, label, cor, perfil, n, onde((x, y, 0), FRENTE), **kw)


def rede_na_boca(m, y, z, r, fios=4, alto=0.8):
    """O pacote da rede, espremido na boca: meia bola escura com os fios claros cruzados em losangos por cima."""
    na = onde((0, y, z), FRENTE)
    torno(m, "Rede", FIO2, [(r, -0.1 * r), (r * 0.88, alto * r * 0.5), (r * 0.5, alto * r * 0.88), (0, alto * r)], 9, na, liso=True)
    for q in range(fios):
        for s in (-1, 1):
            fita = []  # cada fio é uma fita com a dobra para fora: atrás dele só tem a bola
            for t in (0.02, 0.36, 0.7, 1.0):
                a, f = 2 * math.pi * q / fios + s * 1.75 * t, math.pi / 2 * t * 0.93
                fila = []
                for da, k_ in ((-0.13, 0.99), (0, 1.09), (0.13, 0.99)):
                    b = a + da / max(math.cos(f), 0.35)
                    fila.append((r * k_ * math.cos(f) * math.cos(b), r * k_ * alto * math.sin(f), r * k_ * math.cos(f) * math.sin(b)))
                fita.append(fila)
            pele(m, "Rede", FIO, fita, onde=na, fecha=False, fora=fita[1][1])


# --------------------------------------------------------------------------------------------------------------------------- a Lança-Rede

RY = 0.86


def carretel(m, z=-0.12, y=1.3, r=0.25, meia=0.17, n=9):
    """A linha enrolada entre as duas tampas do carretel."""
    torno(m, "Rede", FIO, [(r * 0.86, -meia), (r * 1.05, 0), (r * 0.86, meia)], n, onde((0, y, z), (1, 0, 0)))


def rede1(m):
    """O samburá de pesca: bambu torto, o cesto trançado na boca, um carretel de linha e as bolinhas de pau que afundam a rede."""
    A, B, D = k.TOM[1]
    pts, raios, cores = [], [], []
    for z, r, c in ((0.58, 0.2, B), (0.12, 0.2, A), (0.08, 0.245, A), (0.02, 0.2, B), (-0.5, 0.195, A), (-0.54, 0.235, A), (-0.6, 0.195, B), (-1.2, 0.2, B)):
        pts.append((0.03 * math.sin(z * 3), RY - 0.03 * math.cos(z * 2.4), z))
        raios.append(r)
        cores.append(c)
    tubo(m, "Cano", lambda i, j: cores[i] if 0 <= i < 8 else D, pts, raios, n=9, pontas=(-1, 0))
    # o cesto
    cano(m, "Cano", lambda i, j: B if (i + j) % 2 else A, [(0.2, 1.08), (0.31, 1.32), (0.42, 1.6), (0.49, 1.88)], RY, 14)
    aro(m, "Punho", D, 0.48, 0.065, (0, RY, -1.9), FRENTE, 14, 4)
    cano(m, "Punho", D, [(0.44, 1.9), (0, 1.6)], RY, 12, fora=(0, 1, 0))
    rede_na_boca(m, RY, -1.86, 0.4)
    for a in (40, 145, 220, 325):
        a = math.radians(a)
        bola(m, "Cano", A, (0.55 * math.cos(a), RY + 0.55 * math.sin(a), -1.98), 0.1, 6, 3)
    # o carretel de linha, com a manivela de graveto
    torno(m, "Cano", [A, A, A, FIO, FIO, A, A, A], [(0, -0.27), (0.27, -0.27), (0.31, -0.22), (0.24, -0.16), (0.26, 0), (0.24, 0.16), (0.31, 0.22), (0.27, 0.27), (0, 0.27)], 10, onde((0, 1.29, -0.12), (1, 0, 0)))
    tubo(m, "Punho", D, [(0.24, 1.29, -0.12), (0.36, 1.3, -0.1), (0.38, 1.46, 0.04), (0.52, 1.48, 0.05)], [0.045, 0.045, 0.045, 0.06], n=5, pontas=(0, 1))
    punho(m, A, D, n=9)
    corda(m, "Rede", FIO, -0.16, 0.225, 2, 0.045, 9, c=(0, 0, 0.09), oval=1.16)
    gatilho(m)


def rede2(m):
    """O pilão: a boca é uma tigela de pedra gorda, a roda é a dos carrões da idade da pedra, tudo amarrado num pau."""
    A, B, D = k.TOM[2]
    tubo(m, "Pau", k.MAD, [(0.02, RY - 0.02, 0.66), (0, RY, 0.2), (0.03, RY - 0.05, -0.4), (0, RY, -1.25)], [0.18, 0.2, 0.18, 0.2], n=9, pontas=(2, 0))
    cano(m, "Pedra", [D, A, A, A, B, B, D], [(0.21, 0.98), (0.37, 1.06), (0.45, 1.34), (0.47, 1.62), (0.58, 1.74), (0.58, 1.92), (0.42, 1.98), (0, 1.6)], RY, 12)
    rede_na_boca(m, RY, -1.86, 0.4)
    for i, a in enumerate((90, 210, 330)):
        a = math.radians(a)
        pedra(m, "Pedra", B if i else A, (0.6 * math.cos(a), RY + 0.6 * math.sin(a), -1.5), (0.16, 0.14, 0.18), semente=i + 2, n=7, voltas=3)
    corda(m, "Rede", FIO, 0.8, 0.2, 2, 0.05, 10, c=(0, RY, 0), para=FRENTE)
    # a roda de pedra, com o furo e o pau
    for s in (-1, 1):
        torno(m, "Pedra", [A, A, B, D], [(0, 0), (0.31, 0), (0.37, 0.09), (0.13, 0.13), (0, 0.06)], 11, onde((s * 0.13, 1.34, -0.1), (s, 0, 0)), giro=7 * s)
    carretel(m, -0.1, 1.34)
    tubo(m, "Pau", k.MAD, [(-0.36, 1.34, -0.1), (0.4, 1.34, -0.1)], 0.07, n=6, pontas=1)
    punho(m, k.MAD, n=9)
    corda(m, "Rede", FIO, 0.22, 0.225, 1, 0.05, 9, c=(0, 0, 0.055), oval=1.2)
    bola(m, "Musgo", k.MUSGO, (-0.2, RY + 0.42, -1.35), 0.2, 7, 3, (1, 0.5, 1.3), (0, 0, 26))
    gatilho(m)


def rede3(m):
    """A manivela: o cano de ferro com flange, o funil rebitado de cobre e a engrenagem que puxa a linha."""
    A, B, D = k.TOM[3]
    cano(m, "Ferro", [D, A, A, D, D, D], [(0, -0.66), (0.19, -0.66), (0.23, -0.6), (0.21, 0.42), (0.3, 0.44), (0.3, 0.56), (0.21, 0.58)], RY, 11)
    cano(m, "Ferro", [A, A, B, B, D, D], [(0.21, 0.57), (0.23, 1.08), (0.5, 1.68), (0.57, 1.76), (0.55, 1.94), (0.42, 1.95), (0, 1.6)], RY, 13)
    rede_na_boca(m, RY, -1.86, 0.4)
    for i in range(5):
        a = math.radians(18 + 72 * i)
        rebite(m, "Cobre", B, (0.39 * math.cos(a), RY + 0.39 * math.sin(a), -1.4), (math.cos(a), math.sin(a), 0.5), 0.075, n=5)
    # as duas engrenagens e a linha no meio
    dentes = []
    for i in range(7):
        for da, r in ((-15, 0.28), (-9, 0.38), (9, 0.38), (15, 0.28)):
            a = math.radians(360 / 7 * i + da)
            dentes.append((r * math.cos(a), r * math.sin(a)))
    for s in (-1, 1):
        m.prism("Cobre", B, dentes, 0.1, pos=(s * 0.21, 1.35, -0.12), plane="ZY")
        rebite(m, "Ferro", A, (s * 0.25, 1.35, -0.12), (s, 0, 0), 0.13)
    carretel(m, -0.12, 1.35)
    tubo(m, "Ferro", A, [(0.26, 1.35, -0.12), (0.4, 1.35, -0.1), (0.42, 1.14, 0.12)], 0.05, n=5, pontas=(0, 1))
    bola(m, "Cobre", B, (0.52, 1.13, 0.14), 0.1, 6, 3, (1.3, 1, 1))
    punho(m, D, B, n=8)
    gatilho(m, A)


def rede4(m):
    """O torpedo: liso e aerodinâmico, com três asinhas atrás, a linha numa escotilha e a garra de quatro dedos da máquina de bichinho."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    cano(m, "Aco", [A, A, A, B, D, D, A, A, B, B, k.FUME, k.FUME],
         [(0, -0.98), (0.12, -0.92), (0.25, -0.62), (0.3, -0.1), (0.3, 0.02), (0.27, 0.1), (0.25, 0.7), (0.29, 1.16), (0.4, 1.52), (0.45, 1.62), (0.43, 1.74), (0.36, 1.76), (0, 1.45)], RY, 13)
    rede_na_boca(m, RY, -1.7, 0.36)
    for a in (90, 210, 330):
        a = math.radians(a)
        x, y = math.cos(a), math.sin(a)
        pena(m, "Aleta", k.FUME, [(x * r, RY + y * r, z) for r, z in ((0.12, 0.42), (0.26, 0.58), (0.44, 0.78), (0.54, 0.96), (0.58, 1.1))], 0.34, 0.09, lado=(-y, x, 0), larguras=(1.1, 1.0, 0.7))
    # a garra
    for a in (45, 135, 225, 315):
        a = math.radians(a)
        x, y = math.cos(a), math.sin(a)
        tubo(m, "Aleta", k.FUME, [(x * r, RY + y * r, z) for r, z in ((0.38, -1.42), (0.58, -1.62), (0.6, -1.86), (0.4, -2.06))], [0.08, 0.075, 0.07, 0.06], n=5, pontas=(0, 0))
        bola(m, "Gatilho", k.LARANJA, (x * 0.4, RY + y * 0.4, -2.06), 0.095, 6, 4)
    # a escotilha do carretel
    tubo(m, "Aco", A, [(0, 1.1, 0.26), (0, 1.32, 0.06), (0, 1.36, -0.24), (0, 1.12, -0.56)], [0.2, 0.3, 0.31, 0.18], n=9, liso=2, pontas=2, oval=1.0)
    for s in (-1, 1):
        torno(m, "Luz", [B, B, k.CORDA], [(0.26, 0), (0.26, 0.09), (0.18, 0.1), (0, 0.06)], 11, onde((s * 0.24, 1.33, -0.12), (s, 0.05, 0)))
        rebite(m, "Aleta", k.FUME, (s * 0.31, 1.335, -0.12), (s, 0, 0), 0.07)
    punho(m, k.FUME, B)
    gatilho(m, D)


def rede5(m):
    """A corneta do rei: a boca de concha, três pistões de veludo, uma moeda de cada lado do carretel e o caracol na ponta."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    cano(m, "Ouro", [A, A, B, B, A, A, B, B, A], [(0.13, -0.36), (0.19, -0.2), (0.19, 0.3), (0.25, 0.33), (0.25, 0.43), (0.17, 0.47), (0.17, 1.02), (0.23, 1.05), (0.23, 1.14), (0.17, 1.18)], RY, 10)
    aneis = []
    for z, r, onda in ((1.16, 0.18, 0), (1.42, 0.26, 0.02), (1.68, 0.41, 0.04), (1.88, 0.57, 0.07), (1.97, 0.64, 0.08), (1.93, 0.53, 0.07), (1.62, 0.3, 0.0)):
        aneis.append([(x * (1 + onda * math.cos(6 * math.pi * 2 * j / 24)), z + onda * 0.25 * math.cos(6 * math.pi * 2 * j / 24), w * (1 + onda * math.cos(6 * math.pi * 2 * j / 24))) for j, (x, _, w) in enumerate(anel(r, 0, 24))])
    pele(m, "Ouro", lambda i, j: D if i > 3 else A if j % 4 == 1 or j % 4 == 2 else B, aneis, (None, (0, 1.6, 0)), onde=onde((0, RY, 0), FRENTE))
    rede_na_boca(m, RY, -1.78, 0.38)
    for z in (-0.56, -0.76, -0.96):  # os pistões
        torno(m, "Ouro", [B, k.VINHO, k.VINHO, k.VINHO], [(0.085, 0), (0.085, 0.3), (0.115, 0.34), (0.09, 0.44), (0, 0.47)], 8, onde((0, RY + 0.12, z)))
    for s in (-1, 1):
        moeda(m, "Ouro", (A, B), (s * 0.2, 1.32, 0.06), (s, 0, 0), 0.38, 0.2, 12, costas=True)
        rebite(m, "Veludo", k.VINHO, (s * 0.23, 1.32, 0.06), (s, 0, 0), 0.12, n=8)
    carretel(m, 0.06, 1.32, 0.27, 0.16, 10)
    # o caracol
    pts = [(0, RY - 0.16 + v, 0.62 + u) for u, v in espiral(0.3, 0.1, 1.25, 10, 150)]
    tubo(m, "Ouro", A, [(0, RY, 0.2), (0, RY + 0.0, 0.32)] + pts, [0.13, 0.12] + [0.1] * 4 + [0.095] * 4 + [0.09, 0.1, 0.12], n=6, pontas=(0, 1))
    punho(m, k.VINHO, B)
    torno(m, "Ouro", B, [(0.24, 0.42), (0.27, 0.45), (0.27, 0.52), (0.24, 0.55)], 10, onde((0, 0, 0.02)), e=3, oval=1.22)
    gatilho(m, A)


def rede6(m):
    """A planta carnívora: o cano é um cipó torcido, a boca abre em doze pétalas de esmeralda e o carretel gira entre duas pedras lapidadas."""
    T = A, B, D = k.TOM[6]
    for q in range(2):
        pts = [(0.12 * math.cos(q * math.pi + t * 1.05), RY + 0.12 * math.sin(q * math.pi + t * 1.05), 0.62 - 0.225 * t) for t in range(9)]
        tubo(m, "Cipo", D if q else A, pts, [0.09, 0.13, 0.15, 0.15, 0.15, 0.15, 0.15, 0.16, 0.18], n=7, pontas=(2, 0))
    cano(m, "Cipo", [D, D, A, C("0D4A32")], [(0.2, 1.05), (0.34, 1.2), (0.4, 1.42), (0.42, 1.62), (0, 1.45)], RY, 12)
    coroa(m, "Esmeralda", T, (0, RY, -1.42), FRENTE, 0.36, (0.7,), abre=44, larg=0.44, n=6, giro=30, fundo=0.5)
    coroa(m, "Esmeralda", (B, B, A), (0, RY, -1.5), FRENTE, 0.38, (0.6,), abre=18, larg=0.4, n=6, fundo=0.5)
    rede_na_boca(m, RY, -1.62, 0.34)
    for s in (-1, 1):
        lapidada(m, "Esmeralda", T, octogono(0.66, 0.78, 0.32), (s * 0.17, 1.38, -0.04), (s, 0.08, 0), 0.17, 0.52, costas=True)
    carretel(m, -0.04, 1.36, 0.27, 0.17)
    # as folhas do cipó e a ponta enrolada
    folha(m, "Esmeralda", B, (0.1, RY + 0.12, 0.42), (0.75, 0.5, 0.5), 0.52, 0.3)
    folha(m, "Esmeralda", B, (-0.1, RY + 0.12, 0.42), (-0.75, 0.5, 0.5), 0.52, 0.3)
    folha(m, "Esmeralda", A, (0.12, RY + 0.1, -0.82), (0.9, 0.55, 0.1), 0.42, 0.26)
    folha(m, "Esmeralda", A, (-0.12, RY + 0.1, -0.82), (-0.9, 0.55, 0.1), 0.42, 0.26)
    pts = [(0, RY + 0.14 + v, 0.82 + u) for u, v in espiral(0.24, 0.06, 1.2, 10, 215)]
    tubo(m, "Cipo", D, [(0, RY, 0.5)] + pts, [0.11] + [0.09] * 5 + [0.075] * 5 + [0.09], n=6, pontas=(0, 2))
    punho(m, D, A)
    corda(m, "Rede", FIO, -0.2, 0.225, 3, 0.045, 10, c=(0, 0, 0.09), oval=1.18)
    gatilho(m, D)


def pinca(m, s):
    """A pinça do caranguejo: o braço dobrado e os dois dedos gordos, o de cima mexe menos."""
    A, B, D = k.TOM[7]
    tubo(m, "Rubi", A, [(s * 0.26, RY + 0.05, -0.8), (s * 0.6, RY + 0.12, -0.92), (s * 0.68, RY + 0.02, -1.28)], [0.12, 0.12, 0.13], n=7, pontas=(0, 2))
    tubo(m, "Rubi", A, [(s * 0.68, RY + 0.0, -1.22), (s * 0.76, RY, -1.52), (s * 0.7, RY + 0.02, -1.86), (s * 0.5, RY + 0.04, -2.12)], [0.15, 0.25, 0.18, 0.05], n=8, liso=2, pontas=(2, 1), oval=0.8)
    tubo(m, "Rubi", B, [(s * 0.6, RY - 0.02, -1.5), (s * 0.44, RY, -1.72), (s * 0.4, RY + 0.02, -2.02)], [0.14, 0.12, 0.04], n=7, pontas=(0, 1), oval=0.8)


def rede7(m):
    """O caranguejo: o casco de rubi abraça o cano, as duas pinças cercam a boca, e os olhos ficam de pé em cima do carretel de coração."""
    T = A, B, D = k.TOM[7]
    cano(m, "Rubi", [D, D, k.JOIA, k.JOIA, D, k.JOIA, k.JOIA, D], [(0, -0.7), (0.2, -0.66), (0.22, 0.2), (0.27, 0.22), (0.27, 0.32), (0.22, 0.34), (0.26, 1.4), (0.46, 1.62), (0.4, 1.7), (0, 1.45)][:9], RY, 12)
    rede_na_boca(m, RY, -1.62, 0.37)
    # o casco, com a beirada clara e as bolinhas
    pele(m, "Rubi", lambda i, j: B if i == 0 else A, [anel(r, y, 14, e, oval=o) for r, y, e, o in ((0.56, -0.05, 2.4, 0.76), (0.6, 0.04, 2.4, 0.76), (0.5, 0.22, 2.4, 0.76), (0.28, 0.34, 2.2, 0.76))], ((0, -0.12, 0), (0, 0.38, 0)),
         onde=lp.place((0, RY + 0.1, -0.72), (8, 0, 0)))
    for x, z in ((0.3, -0.62), (-0.3, -0.62), (0, -0.52)):
        bola(m, "Rubi", B, (x, RY + 0.4 - abs(x) * 0.16, z), 0.075, 6, 3)
    for s in (-1, 1):
        pinca(m, s)
        tubo(m, "Rubi", A, [(s * 0.2, RY + 0.36, -0.98), (s * 0.26, RY + 0.66, -1.06)], [0.07, 0.065], n=6, pontas=0)
        with m.em((s * 0.27, RY + 0.74, -1.08)):
            olho(m, (0, 0, 0), (s * 0.25, 0.25, -1), 0.17, (-0.15 * s, 0.1))
            bola(m, "Rubi", A, (0, 0.02, 0.05), 0.165, 8, 4)
        for q in range(2):  # as perninhas
            z = -0.62 + 0.24 * q
            tubo(m, "Rubi", D, [(s * 0.42, RY + 0.06, z), (s * 0.74, RY + 0.14, z + 0.08), (s * 0.84, RY - 0.2, z + 0.14)], [0.075, 0.07, 0.03], n=5, pontas=(0, 1))
        lapidada(m, "Rubi", T, coracao(0.36), (s * 0.17, 1.38, 0.12), (s, 0, 0), 0.15, 0.5, costas=True)
    carretel(m, 0.12, 1.36, 0.25, 0.17)
    punho(m, D, k.JOIA)
    gatilho(m, k.JOIA)


def rede8(m):
    """A coroa de gelo: o cano é um prisma, a boca abre em pontas de diamante presas num anel de ouro, e o carretel gira entre dois brilhantes."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    aneis = [anel(r, y, 6, giro=30) for r, y in ((0.18, -0.6), (0.25, -0.45), (0.25, 1.1), (0.34, 1.3))]
    tons = (B, A, D, D, A, B)
    pele(m, "Diamante", lambda i, j: tons[j] if i % 2 else (A, D)[j % 2], aneis, ((0, -0.82, 0), None), duro=True, onde=onde((0, RY, 0), FRENTE))
    for z in (0.12, 0.72):
        cano(m, "Ouro", J, [(0.24, z), (0.3, z + 0.03), (0.3, z + 0.11), (0.24, z + 0.14)], RY, 10)
    cano(m, "Ouro", [J, J, J, D], [(0.3, 1.24), (0.46, 1.34), (0.5, 1.46), (0.42, 1.56), (0, 1.4)], RY, 12)
    rede_na_boca(m, RY, -1.6, 0.36)
    coroa(m, "Diamante", T, (0, RY, -1.44), FRENTE, 0.44, (0.74, 0.5), abre=24, larg=0.36, n=8, fundo=0.75)
    for i in range(5):
        a = math.radians(90 + 72 * i)
        brilhante(m, "Diamante", (B, B, A), (0.45 * math.cos(a), RY + 0.45 * math.sin(a), -1.4), (math.cos(a), math.sin(a), 0), 0.12, 6, False, 0.6)
    for s in (-1, 1):
        brilhante(m, "Diamante", T, (s * 0.2, 1.4, -0.06), (s, 0.05, 0), 0.44, 8, False, 0.5, 0.52, costas=True)
        torno(m, "Ouro", J, [(0.3, -0.06), (0.47, -0.04), (0.47, 0.05), (0.42, 0.06)], 12, onde((s * 0.18, 1.4, -0.06), (s, 0.05, 0)))
    carretel(m, -0.06, 1.38, 0.27, 0.15)
    for z, h, r in ((0.42, 0.62, 0.15), (0.66, 0.44, 0.12), (0.2, 0.34, 0.1)):  # a crista de gelo
        cristal(m, "Diamante", T, (0, RY + 0.12, z), (0, 1, 0.55), h, r, 5)
    punho(m, C("3E78A8"), J)
    torno(m, "Ouro", J, [(0.24, 0.42), (0.27, 0.45), (0.27, 0.52), (0.24, 0.55)], 10, onde((0, 0, 0.02)), e=3, oval=1.22)
    brilhante(m, "Diamante", T, (0, -0.6, 0.2), (0, -1, 0.1), 0.17, 6, False)
    gatilho(m, J)


# ------------------------------------------------------------------------------------------------------------------ a Escopeta de Espuma

EY = 0.8


def bocada(m, y, z, r, xs=(0,)):
    """A espuma que já escapou do cano: uma bola grande e duas pequenas em cada um."""
    for i, x in enumerate(xs):
        espuma(m, [(x, y, z, r), (x + r * 0.5, y + r * 0.62, z + r * 0.2, r * 0.56), (x - r * 0.62, y - r * 0.5, z + r * 0.25, r * 0.48, 1)][: 3 if i == 0 else 2])


def espuma1(m):
    """O balde: dois bambus amarrados, a tábua torta de coronha e o balde de lavar roupa transbordando em cima."""
    A, B, D = k.TOM[1]
    m.slab("Tabua", A, lp.rounded_outline([(0.5, 0.42), (0.46, 0.98), (-0.62, 1.02), (-0.66, 0.44)], 0.14, 1), 0.42, plane="ZY", bevel=0.07, segments=1)
    m.slab("Escuro", D, lp.rounded_outline([(0.36, 0.9), (1.12, 0.74), (1.06, 0.2), (0.34, 0.5)], 0.12, 1), 0.24, plane="ZY", bevel=0.06, segments=1)
    for y, z in ((0.66, 0.62), (0.52, 0.92)):
        rebite(m, "Bambu", B, (0.12, y, z), (1, 0, 0), 0.065, n=5)
    for s in (-1, 1):
        cano(m, "Bambu", [B, A, B, D], [(0.16, 0.55), (0.16, 1.3), (0.2, 1.36), (0.16, 1.98 + 0.06 * s), (0, 1.9)], EY + 0.02 * s, 8, x=0.165 * s)
    corda(m, "Corda", k.CORDA, 1.66, 0.34, 1, 0.055, 10, c=(0, EY, 0), para=FRENTE, oval=0.6)
    pedra(m, "Escuro", D, (0, 0.62, -1.25), (0.3, 0.19, 0.3), n=7, voltas=3, bruto=0.02)
    # o balde de ripas
    with m.em((0, 0, -0.14), (0, 0, 4)):
        pele(m, "Balde", lambda i, j: B if j % 3 == 0 else A, [anel(r, y, 12) for r, y in ((0.3, 0.98), (0.44, 1.62))], (None, (0, 1.58, 0)))
        for y, r in ((1.14, 0.335), (1.5, 0.415)):
            torno(m, "Corda", k.CORDA, [(r - 0.02, y - 0.05), (r + 0.04, y), (r + 0.01, y + 0.05)], 11)
        espuma(m, [(0, 1.66, 0, 0.36), (0.22, 1.82, -0.1, 0.22), (-0.2, 1.84, 0.1, 0.24), (0.34, 1.52, 0.2, 0.17, 1)])
    punho(m, A, D, n=8)
    gatilho(m)
    bocada(m, EY, -2.05, 0.2, (0.17, -0.17))


def espuma2(m):
    """O tanque: três toras de pedra furada fazem o cano, e a pia de pedra em cima guarda a espuma. A coronha é um toco de lenha."""
    A, B, D = k.TOM[2]
    pedra(m, "Pedra", A, (0, 0.74, -0.12), (0.34, 0.33, 0.62), semente=5, n=10, voltas=4)
    for i, (z, r, c, g) in enumerate(((0.62, 0.3, B, 4), (1.12, 0.33, A, -5), (1.62, 0.38, D, 3))):
        torno(m, "Pedra", c, [(r * 0.55, 0), (r, 0.09), (r * 1.02, 0.42), (r * 0.55, 0.5)], 10, onde((0, EY, 0), FRENTE) @ lp.place((0, z, 0), (g, 0, -g)), giro=20 * i)
    # a pia
    torno(m, "Pedra", [D, A, B, B, D], [(0.2, 0.98), (0.34, 1.1), (0.46, 1.42), (0.48, 1.52), (0.37, 1.53), (0, 1.4)], 11, onde((0, 0, -0.14)), e=2.6)
    espuma(m, [(0.02, 1.54, -0.1, 0.34), (0.2, 1.72, -0.26, 0.21), (-0.17, 1.74, 0.02, 0.25), (0.42, 1.46, -0.02, 0.15, 1), (-0.36, 1.5, -0.36, 0.14, 1)])
    tubo(m, "Lenha", k.MAD, [(0, 0.72, 0.36), (0.02, 0.62, 0.7), (0, 0.5, 1.02)], [0.18, 0.2, 0.24], n=8, pontas=(0, -1))
    corda(m, "Corda", k.CORDA, 0.0, 0.2, 2, 0.05, 8, c=(0, 0.7, 0.42), para=(0, -0.3, 1))
    pedra(m, "Lenha", k.MAD, (0, 0.5, -1.25), (0.26, 0.15, 0.34), n=8, voltas=3, bruto=0.03)
    bola(m, "Musgo", k.MUSGO, (0.24, 0.95, -0.5), 0.2, 6, 3, (0.9, 0.5, 1.5), (0, 0, -40))
    punho(m, k.MAD, n=9)
    gatilho(m)
    bocada(m, EY, -2.1, 0.26)


def espuma3(m):
    """A caldeira: o tacho de ferro com cintas de cobre, a chaminé soltando espuma, o relógio de pressão e o chuveiro na ponta."""
    A, B, D = k.TOM[3]
    cano(m, "Ferro", [D, A, B, B, A, B, B, A, D], [(0, -0.6), (0.26, -0.54), (0.38, -0.3), (0.43, -0.28), (0.43, -0.14), (0.38, -0.12), (0.43, 0.36), (0.43, 0.5), (0.32, 0.62), (0, 0.66)], 0.86, 11)
    for s in (-1, 1):  # o relógio, dos dois lados
        torno(m, "Ferro", [D, k.CREME], [(0.19, 0), (0.17, 0.1), (0, 0.11)], 11, onde((s * 0.36, 0.78, -0.12), (s, 0, 0)))
        m.box("Gatilho", k.LARANJA, (0.02, 0.05, 0.17), (s * 0.475, 0.81, -0.14), (28, 0, 0))
        cano(m, "Cobre", B, [(0.12, 0.6), (0.12, 1.75)], EY, 7, x=0.15 * s)
    cano(m, "Ferro", [D, A, A, D], [(0.14, 1.6), (0.34, 1.74), (0.38, 1.94), (0.33, 2.02), (0, 2.0)], EY, 11)
    cano(m, "Ferro", D, [(0.08, 0.98), (0.35, 1.04), (0.35, 1.12), (0.3, 1.2), (0.35, 1.28), (0.35, 1.36), (0.08, 1.42)], EY - 0.06, 9)
    torno(m, "Cobre", [B, B, B, D], [(0.12, 1.15), (0.12, 1.5), (0.21, 1.54), (0.21, 1.64), (0, 1.6)], 9, onde((0, 0, -0.32), (0, 1, -0.06)))
    espuma(m, [(0, 1.74, -0.4, 0.21), (0.13, 1.95, -0.3, 0.16), (-0.08, 1.92, -0.52, 0.12, 1)])
    tubo(m, "Ferro", A, [(0, 0.8, 0.5), (0, 0.78, 0.86), (0, 0.58, 1.02), (0, 0.32, 0.98), (0, 0.28, 0.8)], 0.08, n=6, pontas=(0, 1))
    punho(m, D, B, n=8)
    gatilho(m)
    espuma(m, [(0.14, EY + 0.12, -2.06, 0.17), (-0.13, EY + 0.02, -2.08, 0.2), (0.1, EY - 0.17, -2.05, 0.13, 1)])


def espuma4(m):
    """A máquina de lavar: a porta redonda dos dois lados com a roupa rodando na espuma, a mangueira sanfonada e o bico de três anéis."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    m.slab("Caixa", B, lp.rounded_outline([(0.52, 0.5), (0.52, 1.5), (-0.62, 1.5), (-0.62, 0.5)], 0.22, 2), 0.72, plane="ZY", bevel=0.11, segments=2)
    m.box("Azul", k.FUME, (0.6, 0.14, 0.9), (0, 1.53, -0.05), bevel=0.05)
    for s in (-1, 1):  # a porta
        torno(m, "Aro", [D, D, D, k.AGUA, k.AGUA], [(0.42, 0), (0.42, 0.1), (0.35, 0.13), (0.3, 0.1), (0.2, 0.15), (0, 0.17)], 13, onde((s * 0.35, 0.99, -0.05), (s, 0, 0)))
        espuma(m, [(s * 0.46, 0.85, -0.06, 0.15)])
        with m.em((s * 0.5, 1.05, -0.03), (32, 0, 0)):  # a meia que ficou sem par
            tubo(m, "Gatilho", lambda i, j: B if i == 0 else k.LARANJA, [(0, 0.17, 0), (0, 0.1, 0), (0, 0.0, 0), (0, -0.05, -0.12)], [0.075, 0.075, 0.075, 0.07], n=6, pontas=(-1, 2))
    torno(m, "Aro", [D, D], [(0.12, 0), (0.12, 0.09), (0, 0.1)], 9, onde((0.0, 1.6, 0.22)))
    espuma(m, [(0.04, 1.66, -0.24, 0.2), (-0.18, 1.62, -0.36, 0.14, 1)])
    # o cano
    cano(m, "Aco", [A, D, D, A, D, D, A, B, B, k.FUME], [(0.27, 0.6), (0.27, 0.98), (0.33, 1.03), (0.33, 1.11), (0.24, 1.16), (0.3, 1.22), (0.3, 1.3), (0.21, 1.36), (0.23, 1.68), (0.36, 1.96), (0, 1.8)], EY, 12)
    pedra(m, "Azul", k.FUME, (0, 0.56, -1.2), (0.25, 0.17, 0.36), n=9, voltas=3, bruto=0)
    # a mangueira
    pts = [(0, 1.2, 0.46), (0, 1.3, 0.76), (0, 1.12, 1.0), (0, 0.8, 0.98), (0, 0.62, 0.74), (0, 0.66, 0.48)]
    linha = curve(pts, n=2)
    tubo(m, "Azul", lambda i, j: D if i % 2 else k.FUME, linha, [0.115 if i % 2 else 0.09 for i in range(len(linha))], n=7, pontas=0)
    punho(m, k.FUME, B)
    gatilho(m)
    bocada(m, EY, -2.06, 0.24)


def pato(m, c, s=1.0, giro=0):
    """O pato de borracha."""
    Y = C("FFD84A")
    with m.em(c, (0, giro, 0), s):
        bola(m, "Pato", Y, (0, 0.1, 0.02), 0.22, 9, 4, (0.95, 0.72, 1.25))
        bola(m, "Pato", Y, (0, 0.36, -0.14), 0.17, 9, 4)
        tubo(m, "Pato", Y, [(0, 0.14, 0.2), (0, 0.26, 0.36)], [0.1, 0.03], n=6, pontas=(0, 1))
        tubo(m, "Gatilho", k.LARANJA, [(0, 0.34, -0.28), (0, 0.33, -0.4)], [0.075, 0.05], n=6, pontas=(0, 2), oval=1.0)
        for x in (-1, 1):
            rebite(m, "Olho", k.TINTA, (0.1 * x, 0.42, -0.255), (0.6 * x, 0.4, -1), 0.035, n=5)


def espuma5(m):
    """A banheira do palácio: de pés de garra, transbordando, com o pato de borracha de capitão e o chuveiro dourado em cima dele."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    cano(m, "Ouro", [A, A, B, B, A, A, B, B, A, A, B, B, D],
         [(0, -0.72), (0.16, -0.64), (0.2, -0.4), (0.27, -0.36), (0.27, -0.25), (0.2, -0.22), (0.2, 0.62), (0.28, 0.67), (0.28, 0.78), (0.19, 0.84), (0.2, 1.56), (0.3, 1.84), (0.42, 1.98), (0, 1.8)], EY, 12)
    # a banheira
    aneis = [[(x, y, z - 0.12 + (0.05 if y > 1.3 else 0)) for x, y, z in anel(r, y, 14, 2.3, oval=o)] for r, y, o in ((0.24, 1.08, 1.7), (0.38, 1.2, 1.55), (0.43, 1.5, 1.52), (0.52, 1.56, 1.46), (0.52, 1.64, 1.46), (0.42, 1.63, 1.5))]
    pele(m, "Ouro", lambda i, j: B if i in (2, 3, 4) else A, aneis, ((0, 1.04, -0.12), None))
    for s in (-1, 1):
        for z in (-0.44, 0.22):
            tubo(m, "Ouro", B, [(s * 0.3, 1.2, z), (s * 0.4, 1.04, z), (s * 0.3, 0.92, z)], [0.1, 0.075, 0.09], n=5, pontas=(0, 1))
    bola(m, "Espuma", k.ESPUMA, (0, 1.55, -0.14), 0.42, 9, 4, (1.05, 0.55, 1.6))
    espuma(m, [(0.08, 1.66, -0.6, 0.23), (0.22, 1.7, 0.3, 0.25), (-0.2, 1.72, 0.2, 0.19), (0.3, 1.66, -0.3, 0.17), (-0.26, 1.68, -0.3, 0.17), (0.46, 1.52, 0.02, 0.13, 1)])
    pato(m, (0.0, 1.76, -0.14), 1.05, -22)
    # o chuveiro
    tubo(m, "Ouro", A, [(0, 1.1, 0.62), (0, 1.96, 0.74), (0, 2.38, 0.58), (0, 2.44, 0.26)], [0.06, 0.055, 0.055, 0.055], n=6, liso=2, pontas=0)
    torno(m, "Ouro", [B, B, D], [(0.06, 0), (0.18, 0.12), (0.18, 0.17), (0, 0.17)], 9, onde((0, 2.46, 0.24), (0, -1, -0.25)))
    pedra(m, "Veludo", k.VINHO, (0, 0.58, -1.25), (0.24, 0.17, 0.34), n=9, voltas=3, bruto=0)
    punho(m, k.VINHO, B)
    gatilho(m, A)
    bocada(m, EY, -2.02, 0.26)


def espuma6(m):
    """O vidro de perfume: a esmeralda lapidada em pé, com a tampa de ouro, a pera de borracha com franja e o borrifador em flor."""
    T = A, B, D = k.TOM[6]
    J = k.JOIA
    tons = (B, A, D, D, A, B)
    pele(m, "Esmeralda", lambda i, j: (tons[j], tons[(j + 1) % 6])[i % 2], [anel(r, y, 6, giro=30) for r, y in ((0.2, -0.5), (0.27, -0.36), (0.27, 1.3), (0.2, 1.5))], ((0, -0.7, 0), (0, 1.5, 0)), duro=True, onde=onde((0, EY, 0), FRENTE))
    for z in (0.58, 1.5):
        cano(m, "Ouro", J, [(0.24, z), (0.31, z + 0.03), (0.31, z + 0.12), (0.18, z + 0.16)], EY, 11)
    # o vidro: oito lados, com a frente larga
    oito = lambda r, y: [(u, y, v) for u, v in octogono(r * 1.7, r * 2.2, 0.36)]  # noqa: E731
    luz = (D, D, A, B, B, B, A, D)
    pele(m, "Esmeralda", lambda i, j: (A if luz[j] == B else B if luz[j] == A else A) if i in (0, 2) else luz[j], [oito(r, y) for r, y in ((0.26, 1.02), (0.42, 1.22), (0.44, 1.6), (0.3, 1.84), (0.15, 1.88))], (None, (0, 1.9, 0)), duro=True, onde=lp.place((0, 0, -0.12)))
    for s in (-1, 1):
        lapidada(m, "Esmeralda", (B, B, A), octogono(0.42, 0.34), (s * 0.37, 1.42, -0.12), (s, 0, 0), 0.07, 0.6)
    torno(m, "Ouro", J, [(0.17, 1.86), (0.2, 1.9), (0.2, 1.98), (0.12, 2.02), (0.12, 2.06)], 9, onde((0, 0, -0.12)))
    bola(m, "Ouro", J, (0, 2.16, -0.12), 0.15, 9, 4)
    # a pera, com a franja
    tubo(m, "Ouro", J, [(0, 1.94, 0.02), (0, 1.94, 0.3)], 0.055, n=6, pontas=0)
    tubo(m, "Pera", k.CORDA, [(0, 1.94, 0.3), (0, 1.9, 0.5), (0, 1.8, 0.76)], [0.09, 0.21, 0.13], n=9, liso=2, pontas=(0, 2))
    tubo(m, "Pera", C("C9A66C"), [(0, 1.76, 0.82), (0, 1.6, 0.92), (0, 1.32, 0.96)], [0.05, 0.08, 0.13], n=7, pontas=(0, -1))
    coroa(m, "Esmeralda", T, (0, EY, -1.62), FRENTE, 0.26, (0.52,), abre=36, larg=0.36, n=6, fundo=0.5)
    folha(m, "Esmeralda", B, (0, 0.98, 0.42), (0.6, 0.75, 0.75), 0.44, 0.28)
    folha(m, "Esmeralda", B, (0, 0.98, 0.42), (-0.6, 0.75, 0.75), 0.44, 0.28)
    pedra(m, "Punho", D, (0, 0.56, -1.2), (0.24, 0.16, 0.34), n=9, voltas=3, bruto=0)
    punho(m, D, J)
    gatilho(m, J)
    bocada(m, EY, -2.0, 0.27)


def espuma7(m):
    """A taça de sorvete: a espuma sobe em caracol numa taça de rubi, com cereja; o cano é uma bengala torcida e a coronha, um coração."""
    A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    linha = [(0, EY, -0.45 - 0.18 * i) for i in range(8)]
    tubo(m, "Rubi", lambda i, j: B if j % 4 < 2 else A, linha, 0.24, n=12, pontas=0, torce=24)
    cano(m, "Ouro", J, [(0.2, 1.7), (0.3, 1.74), (0.3, 1.82), (0.22, 1.86)], EY, 11)
    lapidada(m, "Rubi", (A, B, D), [(u, v) for u, v in coracao(0.56, 7)], (0, EY + 0.03, -1.8), FRENTE, 0.16, 0.6, fundo=0.18)
    m.slab("Rubi", A, lp.rounded_outline([(0.42, 0.5), (0.42, 1.06), (-0.5, 1.06), (-0.56, 0.5)], 0.2, 3), 0.44, plane="ZY", bevel=0.1, segments=2)
    # a taça
    lobos = lambda r, y, f: [(x * (1 + f * (-1) ** j), y, z * (1 + f * (-1) ** j)) for j, (x, _, z) in enumerate(anel(r, 0, 16))]  # noqa: E731
    torno(m, "Ouro", J, [(0.26, 1.03), (0.26, 1.09), (0.09, 1.15), (0.09, 1.22), (0.16, 1.28)], 10, onde((0, 0, -0.1)))
    pele(m, "Rubi", lambda i, j: B if i == 1 else (A if j % 2 else D), [lobos(r, y, f) for r, y, f in ((0.14, 1.26, 0), (0.36, 1.46, 0.03), (0.46, 1.68, 0.04), (0.38, 1.67, 0.0))], (None, (0, 1.6, 0)), onde=lp.place((0, 0, -0.1)))
    # o caracol de espuma
    for y, r, g in ((1.72, 0.3, 0.13), (1.9, 0.21, 0.12), (2.06, 0.12, 0.1)):
        aro(m, "Espuma", k.ESPUMA, r, g, (0, y, -0.1), (0.08, 1, 0.05), 10, 5, giro=y * 40)
    tubo(m, "Espuma", k.ESPUMA, [(0, 1.7, -0.1), (0, 2.1, -0.1), (0.03, 2.24, -0.12)], [0.3, 0.13, 0.05], n=7, pontas=(0, 1))
    bola(m, "Cereja", A, (0.05, 2.3, -0.16), 0.14, 8, 4)
    tubo(m, "Cereja", k.FOLHA, [(0.05, 2.4, -0.16), (0.1, 2.56, -0.08), (0.2, 2.62, -0.02)], 0.026, n=4, pontas=(0, 1))
    tubo(m, "Biscoito", k.CORDA, [(-0.12, 1.75, 0.06), (-0.3, 2.3, 0.22)], 0.07, n=6, pontas=(0, -1))
    # a coronha de coração
    pts = [(0, 0.76 + v, 0.84 + u) for u, v in [(v2 * -1, u2) for u2, v2 in coracao(0.42, 7)]]
    aro_livre(m, "Rubi", A, pts, 0.1, 6)
    pedra(m, "Rubi", D, (0, 0.54, -1.2), (0.24, 0.16, 0.34), n=9, voltas=3, bruto=0)
    punho(m, D, J)
    gatilho(m, J)
    bocada(m, EY, -2.02, 0.24)


def espuma8(m):
    """O globo de gelo: o diamante gigante preso em garras de ouro, com a coroa em cima; a espuma sai por entre as pontas, na boca e no alto."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    tons = (B, A, D, D, A, B)
    pele(m, "Diamante", lambda i, j: (tons[j], tons[(j + 1) % 6])[i % 2], [anel(r, y, 6, giro=30) for r, y in ((0.22, -0.56), (0.29, -0.4), (0.27, 1.3), (0.36, 1.62))], ((0, -0.84, 0), None), duro=True, onde=onde((0, EY, 0), FRENTE))
    for z in (0.56, 1.42):
        cano(m, "Ouro", J, [(0.24, z), (0.34, z + 0.03), (0.34, z + 0.12), (0.24, z + 0.16)], EY, 11)
    cano(m, "Diamante", D, [(0.36, 1.62), (0, 1.5)], EY, 6, giro=30, fora=(0, 1, 0))
    coroa(m, "Diamante", T, (0, EY, -1.52), FRENTE, 0.34, (0.56, 0.38), abre=22, larg=0.32, n=8, fundo=0.75)
    # o diamante gigante
    brilhante(m, "Diamante", T, (0, 1.72, -0.12), (0, 1, 0), 0.58, 8, True, 0.4, 0.6, 1.05, giro=22.5)
    for a in (45, 135, 225, 315):
        a = math.radians(a)
        x, z = math.cos(a), math.sin(a)
        tubo(m, "Ouro", J, [(x * r, y, -0.12 + z * r) for r, y in ((0.14, 1.08), (0.4, 1.36), (0.6, 1.68), (0.52, 1.84))], [0.07, 0.06, 0.06, 0.07], n=5, pontas=(0, 2))
    torno(m, "Ouro", J, [(0.3, 1.0), (0.3, 1.07), (0.16, 1.14)], 10, onde((0, 0, -0.12)))
    espuma(m, [(0.24, 1.98, -0.24, 0.2), (-0.24, 1.98, -0.02, 0.21), (0.2, 1.98, 0.14, 0.18), (-0.12, 1.98, -0.4, 0.15, 1)])
    torno(m, "Ouro", J, [(0.23, 1.98), (0.26, 2.16), (0.26, 2.26), (0.2, 2.27)], 11, onde((0, 0, -0.12)))
    coroa(m, "Diamante", T, (0, 2.2, -0.12), (0, 1, 0), 0.23, (0.42, 0.28), abre=12, larg=0.24, n=6, fundo=0.7)
    for s in (-1, 1):
        brilhante(m, "Diamante", T, (s * 0.24, 0.82, 0.12), (s, 0.1, 0), 0.2, 8, False, 0.5)
        cristal(m, "Diamante", T, (s * 0.08, 0.98, 0.5), (0.35 * s, 0.7, 0.8), 0.5, 0.12, 5)
    pedra(m, "Punho", C("3E78A8"), (0, 0.54, -1.2), (0.24, 0.16, 0.34), n=9, voltas=3, bruto=0)
    punho(m, C("3E78A8"), J)
    gatilho(m, J)
    bocada(m, EY, -1.98, 0.27)


# -------------------------------------------------------------------------------------------------------------------- a Bazuca de Grana

BY = 1.0


def rolo_de_grana(m, z, r, y=BY, n=10, costas=False):
    """O rolo de dinheiro que espia na boca: o papel verde, a cinta clara e as voltas do rolo na ponta."""
    i = 0 if costas else 1
    cano(m, "Nota", [k.NOTA, k.NOTA, k.CINTA, k.NOTA, k.NOTA, k.CINTA, k.NOTA, k.CINTA][i:],
         [(0, z - 0.3), (r * 0.97, z - 0.3), (r, z - 0.1), (r, z + 0.02), (r, z + 0.12), (r * 0.9, z + 0.17), (r * 0.66, z + 0.17), (r * 0.42, z + 0.19), (0, z + 0.19)][i:], y, n)


def maco(m, c, rot=(0, 0, 0), w=0.5, h=0.26, d=0.36):
    """Um maço em pé na caixa: o bloco de notas e a cinta."""
    m.box("Nota", k.NOTA, (w, h, d), c, rot)
    m.box("Nota", k.CINTA, (w * 0.3, h + 0.04, d + 0.04), c, rot)


def cabo_da_frente(m, cor, pe=None, n=8, r=0.16):
    """O cabo em pé da mão de apoio."""
    pele(m, "Punho", (lambda i, j: pe if i >= 3 else cor) if pe else cor, [anel(q, y, n, 2.4, cz=z) for q, y, z in ((r * 1.1, 0.7, -1.02), (r * 0.92, 0.3, -1.01), (r * 1.05, -0.02, -1.0), (r * 1.15, -0.14, -1.0), (r * 1.0, -0.24, -0.99))], ((0, 0.71, -1.02), (0, -0.27, -0.99)))


def grana1(m):
    """O tronco oco: a casca grossa, o toco de galho com a folha, a caixa de feira cheia de notas e corda para não abrir."""
    A, B, D = k.TOM[1]
    n = 14
    aneis = []
    for i, (z, r) in enumerate(((-1.25, 0.39), (-0.75, 0.43), (-0.1, 0.4), (0.7, 0.42), (1.35, 0.41), (2.0, 0.47))):
        aneis.append([(x * (1 + 0.05 * (-1) ** j), y, zz * (1 + 0.05 * (-1) ** j)) for j, (x, y, zz) in enumerate(anel(r, z, n))])
    pele(m, "Casca", lambda i, j: D if j % 7 == 2 and i != 2 or j % 7 == 5 and i in (1, 2, 3) or j == 0 and i > 2 else A, aneis, onde=onde((0, BY, 0), FRENTE))
    for z, f, s in ((2.0, 0.47, 1), (-1.25, 0.39, -1)):
        cano(m, "Miolo", [B, B, D], [(f, z), (f * 0.94, z + 0.05 * s), (f * 0.74, z + 0.05 * s), (0, z - 0.15 * s)], BY, n, fora=(0, s, 0))
    rolo_de_grana(m, 2.06, 0.31)
    tubo(m, "Casca", A, [(0.3, 1.2, -0.95), (0.55, 1.36, -1.02), (0.68, 1.42, -1.06)], [0.15, 0.12, 0.11], n=6, pontas=(0, -1))
    folha(m, "Folha", k.FOLHA, (0.62, 1.44, -1.04), (0.5, 0.75, -0.5), 0.4, 0.26)
    with m.em((0, 1.5, 0.12), (0, 6, 0)):  # a caixa de feira
        for z in (-0.3, 0.3):
            m.box("Miolo", B, (0.68, 0.34, 0.07), (0, 0.06, z))
        for x in (-0.3, 0.3):
            m.box("Miolo", B, (0.07, 0.3, 0.6), (x, 0.03, 0))
        maco(m, (0.02, 0.17, -0.12), (0, 0, 5), 0.5, 0.34, 0.2)
        maco(m, (-0.02, 0.13, 0.12), (8, 0, -4), 0.5, 0.34, 0.2)
    corda(m, "Corda", k.CORDA, 0.72, 0.42, 2, 0.05, 11, c=(0, BY, 0), para=FRENTE)
    punho(m, A, D, n=9)
    cabo_da_frente(m, A)
    gatilho(m)


def grana2(m):
    """O canhão de pedra: quatro anéis de pedrona que não casam direito, numa canga de madeira, e a pilha de pedrinhas de mira."""
    A, B, D = k.TOM[2]
    for i, (z, r, h, c, g) in enumerate(((-1.25, 0.4, 0.74, D, 3), (-0.53, 0.45, 0.8, A, -3), (0.26, 0.42, 0.78, B, 4), (1.02, 0.5, 0.98, A, -2))):
        torno(m, "Pedra", c, [(r * 0.55, 0), (r, 0.08), (r, h - 0.08), (r * (0.7 if i == 3 else 0.55), h), (0, h - 0.2)][: 5 if i == 3 else 4], 12, onde((0, BY, 0), FRENTE) @ lp.place((0, z, 0), (g, 11 * i, -g)))
    cano(m, "Pedra", D, [(0.3, -1.24), (0, -1.2)], BY, 11, fora=(0, -1, 0))
    rolo_de_grana(m, 2.05, 0.33)
    for s in (-1, 1):
        tubo(m, "Lenha", k.MAD, [(0.3 * s, 0.62, 0.85), (0.32 * s, 0.6, -0.3), (0.3 * s, 0.62, -1.5)], [0.1, 0.12, 0.1], n=6, pontas=1)
    corda(m, "Corda", k.CORDA, 0.2, 0.45, 1, 0.06, 11, c=(0, BY - 0.02, 0), para=FRENTE)
    # as pedras empilhadas e a cuia com os maços
    pedra(m, "Pedra", B, (0, 1.55, -1.45), (0.21, 0.1, 0.23), 3, n=7, voltas=3)
    pedra(m, "Pedra", D, (0.02, 1.7, -1.46), (0.13, 0.08, 0.14), 4, n=6, voltas=3)
    torno(m, "Pedra", [D, B, D], [(0.26, 1.34), (0.41, 1.62), (0.33, 1.66), (0, 1.5)], 10, onde((0, 0, 0.12)), e=2.8)
    maco(m, (0.0, 1.7, 0.03), (6, 0, 8), 0.44, 0.36, 0.18)
    maco(m, (0.0, 1.68, 0.24), (-8, 0, -5), 0.44, 0.36, 0.18)
    bola(m, "Musgo", k.MUSGO, (-0.3, 1.33, 0.75), 0.22, 7, 3, (0.9, 0.5, 1.4), (0, 0, 42))
    punho(m, k.MAD, n=9)
    cabo_da_frente(m, k.MAD)
    gatilho(m)


def grana3(m):
    """O cofre: cano de ferro com flange e rebite, o volante de cobre da porta forte de cada lado e o escapamento atrás."""
    A, B, D = k.TOM[3]
    cano(m, "Ferro", [D, A, A, D, A, A, D, A, B, B, D],
         [(0.31, -1.3), (0.48, -1.28), (0.48, -1.12), (0.39, -1.1), (0.39, -0.4), (0.48, -0.34), (0.48, -0.24), (0.4, -0.18), (0.41, 1.3), (0.57, 1.6), (0.4, 1.98), (0, 1.7)], BY, 12)
    cano(m, "Ferro", D, [(0.31, -1.3), (0, -1.1)], BY, 12, fora=(0, -1, 0))
    rolo_de_grana(m, 2.08, 0.34)
    for i in (0, 1, 2):  # (os de baixo ninguém vê)
        a = math.radians(30 + 60 * i)
        rebite(m, "Cobre", B, (0.48 * math.cos(a), BY + 0.48 * math.sin(a), 1.2), (math.cos(a), math.sin(a), 0), 0.075, n=5)
    for s in (-1, 1):  # o volante da porta forte
        aro(m, "Cobre", B, 0.31, 0.065, (s * 0.47, BY, -0.75), (s, 0, 0), 11, 3)
        rebite(m, "Cobre", B, (s * 0.4, BY, -0.75), (s, 0, 0), 0.13, 1.0)
        for g in (45, 135):
            m.box("Cobre", B, (0.06, 0.6, 0.07), (s * 0.46, BY, -0.75), (g, 0, 0))
    m.box("Ferro", D, (0.56, 0.3, 0.62), (0, 1.46, 0.1), bevel=0.06)
    maco(m, (0, 1.68, -0.02), (0, 0, 4), 0.44, 0.34, 0.18)
    maco(m, (0, 1.66, 0.2), (-6, 0, -3), 0.44, 0.34, 0.18)
    tubo(m, "Cobre", B, [(0, 1.3, 0.75), (0, 1.62, 0.82), (0, 1.76, 1.02)], [0.1, 0.1, 0.15], n=6, pontas=(0, -1))
    punho(m, D, B, n=8)
    cabo_da_frente(m, D, B, n=7)
    gatilho(m)


def grana4(m):
    """A turbina: a boca de motor de avião com as pás em volta do rolo, o rabo com leme e as notas saindo da máquina uma a uma."""
    A, B, D = (k.ACO, M), k.ACO2, k.ACO3
    cano(m, "Aco", [k.FUME, D, A, A, B, B, A, A, B, B, k.FUME],
         [(0.16, -1.2), (0.28, -1.32), (0.36, -1.05), (0.42, -0.5), (0.43, 0.06), (0.43, 0.2), (0.42, 0.95), (0.56, 1.28), (0.62, 1.62), (0.6, 1.9), (0.52, 1.95), (0.46, 1.4)], BY, 16)
    cano(m, "Azul", k.FUME, [(0.47, 1.42), (0, 1.46)], BY, 12, fora=(0, 1, 0))
    cano(m, "Azul", k.FUME, [(0.17, -1.2), (0, -1.16)], BY, 10, fora=(0, -1, 0))
    for q in range(9):  # as pás
        with m.em((0, BY, -1.72), (0, 0, 40 * q)):
            m.box("Luz", B, (0.17, 0.3, 0.035), (0, 0.33, 0), (0, 40, 0))
    rolo_de_grana(m, 1.9, 0.24, n=11)
    pena(m, "Azul", k.FUME, [(0, 1.3, 0.42), (0, 1.5, 0.72), (0, 1.76, 1.0), (0, 1.96, 1.2), (0, 2.06, 1.36)], 0.5, 0.12, larguras=(1.15, 1.0, 0.72))
    for s in (-1, 1):
        pena(m, "Azul", k.FUME, [(s * 0.3, BY, 0.6), (s * 0.5, BY + 0.04, 0.82), (s * 0.7, BY + 0.08, 1.02), (s * 0.84, BY + 0.11, 1.18), (s * 0.9, BY + 0.12, 1.28)], 0.36, 0.1, lado=(0, 1, 0), larguras=(1.1, 1.0, 0.7))
        m.box("Luz", k.LARANJA, (0.03, 0.12, 0.5), (s * 0.425, BY + 0.1, 0.28), (0, 0, 0))
    # a máquina de notas
    m.slab("Luz", B, lp.rounded_outline([(0.42, 1.36), (0.34, 1.66), (-0.28, 1.72), (-0.42, 1.36)], 0.1, 3), 0.56, plane="ZY", bevel=0.08, segments=2)
    m.box("Azul", k.FUME, (0.44, 0.06, 0.12), (0, 1.71, -0.1), (5, 0, 0))
    for r0, y, z in ((-18, 1.86, -0.12), (12, 1.82, -0.06)):
        nota(m, (0, y, z), (72 + r0, 0, 0), 0.4, 0.36, 0.04)
    punho(m, k.FUME, B)
    cabo_da_frente(m, k.FUME, B)
    gatilho(m, D)


def grana5(m):
    """O banco: o cano é uma coluna canelada, de capitel com caracóis; em cima mora o templo das notas, e de cada lado vai uma moeda gigante."""
    A, B, D = (k.OUR, M), (k.OUR2, M), k.OUR3
    cano(m, "Ouro", [D, B, B, B, B], [(0, -1.3), (0.4, -1.32), (0.5, -1.26), (0.5, -1.14), (0.43, -1.08), (0.4, -1.02)], BY, 14)
    aneis = [[(x * (1 - 0.06 * (j % 2)), y, z * (1 - 0.06 * (j % 2))) for j, (x, _, z) in enumerate(anel(r, 0, 20))] for r, y in ((0.4, -1.04), (0.38, 1.3))]
    pele(m, "Ouro", lambda i, j: A if j % 4 < 2 else D, aneis, onde=onde((0, BY, 0), FRENTE))
    cano(m, "Ouro", [B, B, B, B, D], [(0.38, 1.28), (0.46, 1.34), (0.46, 1.44), (0.42, 1.48), (0.53, 1.96), (0.36, 1.98)][:4] + [(0.54, 1.94), (0.4, 1.98)], BY, 14)
    cano(m, "Ouro", D, [(0.4, 1.98), (0.32, 1.7)], BY, 14, fora=(0, 1, 0))
    rolo_de_grana(m, 2.04, 0.33)
    for s in (-1, 1):  # os caracóis do capitel
        pts = [(s * 0.52, BY + 0.24 + v, -1.66 + u) for u, v in espiral(0.27, 0.05, 1.4, 10, 200)]
        tubo(m, "Ouro", B, pts, [0.075] * 8 + [0.08, 0.09, 0.1], n=5, pontas=2)
        moeda(m, "Ouro", (A, B), (s * 0.44, BY, -0.35), (s, 0, 0), 0.36, 0.16, 13, costas=True)
    # o templo
    m.box("Ouro", B, (0.74, 0.08, 0.86), (0, 1.44, 0.16))
    for x in (-0.28, 0.28):
        for z in (-0.18, 0.5):
            torno(m, "Creme", k.CREME, [(0.07, 1.46), (0.06, 1.8)], 7, onde((x, 0, z)))
    maco(m, (0, 1.62, 0.03), (0, 0, 0), 0.4, 0.3, 0.2)
    maco(m, (0, 1.62, 0.3), (0, 0, 0), 0.4, 0.3, 0.2)
    m.box("Ouro", B, (0.78, 0.07, 0.9), (0, 1.83, 0.16))
    m.prism("Veludo", k.VINHO, [(-0.46, 1.86), (0.46, 1.86), (0.06, 2.16), (-0.06, 2.16)], 0.86, (0, 0, 0.16), plane="XY", bevel=0.03)
    for z, p in ((-0.27, -1), (0.59, 1)):
        torno(m, "Ouro", B, [(0.1, 0), (0.08, 0.035), (0, 0.035)], 9, onde((0, 1.98, z), (0, 0, p)), fora=(0, 1, 0))
    punho(m, k.VINHO, B)
    cabo_da_frente(m, k.VINHO, B)
    gatilho(m, A)


def grana6(m):
    """O jacaré: a boca aberta segura o rolo entre os dentes, os olhos saltam em cima, e das costas até o rabo sobem duas filas de esmeraldas."""
    A, B, D = k.TOM[6]
    cano(m, "Jacare", lambda i, j: B if j in (3, 4, 5, 6) and i < 4 else A if i < 5 else D, [(0.1, -1.5), (0.3, -1.05), (0.42, -0.4), (0.44, 0.4), (0.44, 1.0), (0.46, 1.2), (0, 1.12)], BY, 12, giro=0)
    tubo(m, "Jacare", A, [(0, BY, 1.36), (0, BY + 0.06, 1.62), (0, BY + 0.28, 1.86), (0, BY + 0.5, 1.92)], [0.17, 0.13, 0.09, 0.05], n=8, pontas=(0, 1))
    # as mandíbulas: a de cima comprida, com as narinas; a de baixo caída
    def queixo(y0, sobe, comp, alto, cor, dentro):
        linhas = []
        for t, w, h in ((0.0, 0.46, 1.0), (0.3, 0.44, 0.92), (0.62, 0.36, 0.72), (0.86, 0.36, 0.78), (1.0, 0.24, 0.5)):
            z, y = -1.08 - comp * t, y0 + sobe * t
            linhas.append([(x * w, y + v * h * alto, z) for x, v in ((-1, 0), (-0.92, 0.6), (-0.5, 1), (0.5, 1), (0.92, 0.6), (1, 0))])
        pele(m, "Jacare", lambda i, j: dentro if j == 5 else cor, linhas, (None, (0, y0 + sobe + alto * 0.2, -1.08 - comp * 1.04)))
    queixo(BY + 0.16, 0.24, 1.2, 0.3, A, C("F58A9C"))
    queixo(BY - 0.2, -0.16, 1.05, -0.24, B, C("F58A9C"))
    for s in (-1, 1):
        for i, t in enumerate((0.3, 0.55, 0.8)):
            z = -1.08 - 1.2 * t
            w = (0.42, 0.37, 0.34)[i] * s
            torno(m, "Dente", k.CREME, [(0.03, -0.03), (0.075, 0.01), (0, 0.2)], 6, onde((w * 0.96, BY + 0.17 + 0.24 * t, z), (0, -1, 0)))
            if i < 2:
                torno(m, "Dente", k.CREME, [(0.03, -0.03), (0.07, 0.01), (0, 0.17)], 6, onde((w * 0.94, BY - 0.2 - 0.15 * t, z - 0.12), (0, 1, 0)))
        rebite(m, "Jacare", D, (s * 0.15, BY + 0.62, -2.12), (0.2 * s, 1, -0.4), 0.07, n=6)
        # os olhos
        bola(m, "Jacare", A, (s * 0.25, BY + 0.5, -1.12), 0.2, 8, 4)
        olho(m, (s * 0.28, BY + 0.54, -1.2), (s * 0.7, 0.35, -0.8), 0.15, (0, 0))
    rolo_de_grana(m, 1.72, 0.27, costas=True)
    for i in range(6):  # a crista
        z, h = -0.78 + 0.38 * i, (0.34, 0.42, 0.46, 0.42, 0.34, 0.26)[i]
        y = (0.42, 0.43, 0.43, 0.41, 0.34, 0.22)[i]
        for s in (-1, 1):
            cristal(m, "Esmeralda", (A, B, D), (s * 0.15, BY + y * 0.86, z), (s * 0.35, 1, 0.3), h, 0.12, 5)
    nota(m, (0.0, BY + 0.66, -0.2), (62, 12, 0), 0.5, 0.3, 0.045, 0.05)
    nota(m, (0.0, BY + 0.62, 0.2), (70, -14, 0), 0.5, 0.3, 0.045, 0.05)
    punho(m, D, B)
    cabo_da_frente(m, D, B)
    gatilho(m, D)


def grana7(m):
    """O canhão de circo: listrado, de roda dourada, com a bola na culatra, um coração de cada lado e o saquinho de pipoca cheio de notas."""
    T = A, B, D = k.TOM[7]
    J = (k.JOIA, M)
    cano(m, "Rubi", lambda i, j: k.CREME if j % 4 == 0 else A, [(0.36, -1.0), (0.45, -0.7), (0.43, 0.2), (0.4, 1.2), (0.46, 1.7)], BY, 16)
    cano(m, "Ouro", J, [(0, -1.42), (0.1, -1.4), (0.14, -1.3), (0.1, -1.2), (0.06, -1.14), (0.3, -1.08), (0.38, -1.0), (0.38, -0.94)], BY, 10)
    for z, r in ((-0.3, 0.45), (0.62, 0.42)):
        cano(m, "Ouro", J, [(r - 0.02, z), (r + 0.05, z + 0.03), (r + 0.05, z + 0.11), (r - 0.02, z + 0.14)], BY, 14)
    cano(m, "Ouro", [J, J, J, D], [(0.44, 1.64), (0.58, 1.74), (0.6, 1.9), (0.5, 1.98), (0, 1.7)], BY, 16)
    rolo_de_grana(m, 2.04, 0.34)
    for s in (-1, 1):
        with m.em((s * 0.6, BY - 0.14, 0.42), para=(s, 0, 0)):  # a roda
            aro(m, "Ouro", J, 0.42, 0.075, n=13, lados=4)
            torno(m, "Rubi", A, [(0.13, -0.14), (0.13, 0.07), (0.07, 0.12), (0, 0.12)], 8)
            for g in (0, 60, 120):
                m.box("Rubi", A, (0.07, 0.06, 0.82), rot=(0, g, 0))
        lapidada(m, "Rubi", T, coracao(0.3), (s * 0.4, BY + 0.02, -0.36), (s, 0, 0), 0.14, 0.5)
    # o saquinho de pipoca
    with m.em((0, 1.36, -0.0), (0, 0, -5)):
        pele(m, "Rubi", lambda i, j: k.CREME if j % 2 else A, [[(u, y, v) for u, v in lp.rounded_outline([(-a, -a), (a, -a), (a, a), (-a, a)], 0.09, 1)] for a, y in ((0.22, 0), (0.32, 0.44))], (None, (0, 0.4, 0)))
        maco(m, (0.02, 0.5, -0.12), (6, 0, 6), 0.4, 0.4, 0.17)
        maco(m, (-0.03, 0.46, 0.12), (-10, 0, -8), 0.4, 0.38, 0.17)
    nota(m, (0.2, 1.98, 0.06), (70, 40, 14), 0.42, 0.26, 0.04)
    punho(m, D, J)
    cabo_da_frente(m, D, J)
    gatilho(m, J)


def grana8(m):
    """O diamante de máscara: o ladrão mais rico da avenida mora em cima do cano, com duas asas de notas; a boca é uma coroa de ouro e gelo."""
    T = A, B, D = k.TOM[8]
    J = (k.JOIA, M)
    tons = (B, B, A, D, D, D, A, B)
    pele(m, "Diamante", lambda i, j: (tons[j], tons[(j + 1) % 8])[i % 2], [anel(r, y, 8, giro=22.5) for r, y in ((0.3, -1.1), (0.42, -0.86), (0.4, 0.3), (0.42, 1.44))], ((0, -1.3, 0), None), duro=True, onde=onde((0, BY, 0), FRENTE))
    for z in (-0.5, 0.86):
        cano(m, "Ouro", J, [(0.4, z), (0.48, z + 0.03), (0.48, z + 0.13), (0.4, z + 0.16)], BY, 12)
    cano(m, "Ouro", [J, J, J, D], [(0.4, 1.36), (0.54, 1.44), (0.56, 1.58), (0.46, 1.66), (0, 1.4)], BY, 14)
    coroa(m, "Diamante", T, (0, BY, -1.58), FRENTE, 0.49, (0.7, 0.48), abre=20, larg=0.42, n=8, fundo=0.7)
    rolo_de_grana(m, 1.92, 0.33)
    # o ladrão: o diamante gigante, de pé, com a máscara e os olhos (olha para a frente e um pouco para a direita)
    with m.em((0, 1.98, 0.1), (0, -28, 0)):
        brilhante(m, "Diamante", T, (0, 0, 0), (0, 1, 0), 0.56, 8, True, 0.44, 0.62, 1.2, giro=22.5)
        torno(m, "Mascara", k.TINTA, [(0.36, -0.27), (0.585, -0.03), (0.59, 0.02), (0.47, 0.15)], 8, giro=22.5, duro=True)
        for s in (-1, 1):
            pena(m, "Mascara", k.TINTA, [(0.0, -0.04, 0.54), (0.08 * s, -0.1, 0.72), (0.16 * s, -0.24, 0.84), (0.2 * s, -0.4, 0.86), (0.22 * s, -0.46, 0.86)], 0.17, 0.06, n=4)
        for s in (-1, 1):
            olho(m, (s * 0.16, -0.03, -0.53), (s * 0.16, 0.05, -1), 0.145, (0.12, 0), branco=B)
    torno(m, "Ouro", J, [(0.3, 1.36), (0.3, 1.44), (0.16, 1.54)], 9, onde((0, 0, 0.1)))
    for s in (-1, 1):  # as asas de notas
        for i, (g, y, z) in enumerate(((12, 1.5, 0.24), (34, 1.6, 0.36), (56, 1.66, 0.52))):
            with m.em((s * 0.34, y, z), (0, 0, s * g)):
                nota(m, (s * 0.34, 0, 0), (78, 0, 0), 0.62, 0.32, 0.045)
    for x, z, h in ((0.0, 0.92, 0.5), (0.16, 0.72, 0.36), (-0.16, 0.72, 0.36)):
        cristal(m, "Diamante", T, (x, BY + 0.3, z), (x * 2, 1, 0.8), h, 0.12, 5)
    punho(m, C("3E78A8"), J)
    cabo_da_frente(m, C("3E78A8"), J)
    gatilho(m, J)


# ---------------------------------------------------------------------------------------------------------------------- as peças que voam


def rede_voando():
    """A rede aberta no ar: a malha quadrada de fio, a corda da beirada e os pesos laranja. Voa com a frente para -Z e a barriga ficando para trás."""
    m = Arma("RedeVoando", 1, (0.7, 0.45, -1.2))
    r0 = 1.62

    def ponto(x, y):
        r = min(1.0, math.hypot(x, y) / r0)
        return (x, y, 0.5 - 0.95 * r * r)
    for q in range(-2, 3):
        c = 0.56 * q
        meio = math.sqrt(r0 * r0 - c * c)
        fila = [meio * t for t in (-1, -0.55, -0.18, 0.18, 0.55, 1)]
        tubo(m, "Rede", FIO, [ponto(c, v) for v in fila], 0.045, n=4, pontas=0)
        tubo(m, "Rede", FIO, [ponto(v, c) for v in fila], 0.045, n=4, pontas=0)
    aro_livre(m, "Rede", FIO2, [ponto(r0 * math.cos(2 * math.pi * q / 16), r0 * math.sin(2 * math.pi * q / 16)) for q in range(16)], 0.075, 5)
    for q in range(8):
        a = 2 * math.pi * (q + 0.5) / 8
        bola(m, "Peso", k.LARANJA, ponto(r0 * math.cos(a), r0 * math.sin(a)), 0.16, 7, 4)
    return m


def rede_preso():
    """A rede enrolada nas pernas: a corda grossa em cima e embaixo, a malha em losango no meio e o nó na frente com os pesos pendurados. A origem é o meio
    das canelas; o buraco cabe as duas pernas do boneco (2,1 x 1,1)."""
    m = Arma("RedePreso", 1, (0.6, 0.5, -1.3))
    n = 14

    def ponto(q, t, folga=0.0):
        """q: a volta (0 a n); t: de 0 (a corda de baixo) a 1 (a de cima), que são tortas."""
        a = 2 * math.pi * q / n
        c, s = (math.copysign(abs(v) ** 0.72, v) for v in (math.cos(a), math.sin(a)))
        y0, y1 = -0.66 + 0.1 * math.sin(a + 1), 0.62 - 0.1 * math.sin(a + 2)
        barriga = 1 - 0.09 * math.sin(math.pi * t)
        return ((1.26 + folga) * c * barriga, y0 + (y1 - y0) * t, (0.8 + folga) * s * barriga)
    for t, r in ((0, 0.11), (1, 0.11)):
        aro_livre(m, "Rede", FIO, [ponto(q, t) for q in range(n)], r, 5)
    for q in range(n):
        for s in (-1, 1):
            tubo(m, "Rede", FIO2, [ponto(q, 0), ponto(q + s, 0.5, 0.03 * s), ponto(q + 2 * s, 1)], 0.055, n=3, pontas=0)
    aro_livre(m, "Rede", FIO, [ponto(q, 0.5 + 0.12 * math.sin(2 * math.pi * q / n), 0.06) for q in range(n)], 0.09, 5)
    # o nó
    bola(m, "Rede", FIO, (0.1, 0.0, -0.92), 0.22, 8, 4, (1.2, 1, 0.8))
    for s, t in ((-1, 0.3), (1, 0.12)):
        tubo(m, "Rede", FIO, [(0.1, 0.0, -0.94), (0.1 + 0.3 * s, -0.16, -1.08), (0.1 + 0.42 * s, -0.46 - t * 0.4, -1.04)], 0.065, n=5, pontas=0)
        bola(m, "Peso", k.LARANJA, (0.1 + 0.42 * s, -0.54 - t * 0.4, -1.04), 0.16, 8, 4)
    return m


def bola_espuma():
    """O punhado de espuma que voa: bolhas grandes coladas, a sombra lilás embaixo e uma bolha de sabão azulada."""
    m = Arma("BolaEspuma", 1, (0.8, 0.5, -1.2))
    espuma(m, [(0, 0, 0, 0.5), (0.36, 0.2, -0.16, 0.31), (-0.34, 0.24, -0.08, 0.34), (0.05, 0.42, 0.14, 0.33), (0.08, -0.06, 0.42, 0.33), (-0.1, 0.02, -0.42, 0.28)], 1)
    espuma(m, [(0.28, -0.32, 0.06, 0.28, 1), (-0.28, -0.32, -0.02, 0.3, 1)])
    bola(m, "Bolha", C("9ED6F2"), (0.46, 0.5, -0.12), 0.14, 7, 4)
    bola(m, "Bolha", C("9ED6F2"), (-0.52, 0.02, 0.2), 0.11, 7, 3)
    return m


def maco_grana():
    """O maço de dinheiro que voa: o bloco gordo de notas, a cinta clara, as notas de cima soltando a ponta e o pavio aceso."""
    m = Arma("MacoGrana", 1, (0.9, 0.7, -1.2))
    bloco = lambda f: lp.rounded_outline([(-0.62 - f, -0.34 - f), (0.62 + f, -0.34 - f), (0.62 + f, 0.34 + f), (-0.62 - f, 0.34 + f)], 0.08, 2)  # noqa: E731
    m.slab("Nota", k.NOTA, bloco(0), 0.34, plane="XZ", bevel=0.05, segments=1)
    for y in (-0.09, 0.03):  # as folhas de lado
        m.slab("Nota2", k.NOTA2, bloco(0.015), 0.04, (0, y, 0), plane="XZ")
    m.slab("Cinta", k.CINTA, lp.rounded_outline([(-0.18, -0.38), (0.18, -0.38), (0.18, 0.38), (-0.18, 0.38)], 0.03, 1), 0.42, plane="XZ", bevel=0.04, segments=1)
    for i, (sobe, gira) in enumerate(((0.16, 0), (0.34, 9))):  # as duas de cima, soltas
        with m.em((0.16, 0.18 + 0.03 * i, 0), (0, gira, 0)):
            fila = [[(x, sobe * (x / 0.6) ** 2 + y, z) for y, z in ((-0.02, -0.32), (0.02, -0.32), (0.02, 0.32), (-0.02, 0.32))] for x in (0.0, 0.24, 0.46, 0.62)]
            pele(m, "Nota", k.NOTA, fila, ((0, 0, 0), (0.625, sobe * 1.08, 0)))
    for x, y, g in ((-0.42, 0.172, 0), (0.6, 0.47, 38)):  # a bolinha clara de cada nota
        torno(m, "Cinta", k.CINTA, [(0.13, 0), (0, 0.02)], 9, lp.place((x, y, -0.02), (0, 0, g)), fora=(0, 1, 0))
    tubo(m, "Pavio", k.TINTA, [(-0.02, 0.18, 0), (-0.04, 0.38, 0.04), (0.02, 0.5, 0.06)], 0.035, n=5, pontas=0)
    bola(m, "Pavio", k.LARANJA, (0.04, 0.57, 0.07), 0.13, 8, 4, (1, 1.2, 1))
    return m


# ---------------------------------------------------------------------------------------------------------------------------------- a lista

ARMAS = dict(LancaRede=(rede1, rede2, rede3, rede4, rede5, rede6, rede7, rede8), EscopetaEspuma=(espuma1, espuma2, espuma3, espuma4, espuma5, espuma6, espuma7, espuma8),
             BazucaGrana=(grana1, grana2, grana3, grana4, grana5, grana6, grana7, grana8))
PECAS = dict(RedeVoando=rede_voando, RedePreso=rede_preso, BolaEspuma=bola_espuma, MacoGrana=maco_grana)


def faz(arma, grau):
    m = Arma(f"Arma{arma}{grau}", grau, VISTA)
    ARMAS[arma][grau - 1](m)
    return m


def build():
    return [faz(arma, i + 1) for arma, graus in ARMAS.items() for i in range(len(graus))] + [f() for f in PECAS.values()]


if __name__ == "__main__":
    lp.run(build)
