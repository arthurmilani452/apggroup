"""
Os ícones das telas novas (pacote 28, estilo "Calçadão"): um pacote só, desenhado do zero em vetor pela oficina do tracos.py. Todo mundo na
avenida é mascarado: a casa, o saco, a coxinha do álbum, as notas que dançam. Cada desenho tem uma forma que se reconhece com 40 pixels e o
detalhe que só aparece de perto. Saída: avenida/art/icons/mi_<nome>.png, 256 x 256, fundo transparente. As duas texturas (mi_ondas, que
repete, e mi_brilho) são brancas: a tela escolhe quanto aparece.

  python3 avenida/art/icones_menu.py                    # todos (precisa do node e do Chromium do ambiente)
  python3 avenida/art/icones_menu.py menu base          # só esses
  python3 avenida/art/icones_menu.py --em=/pasta menu   # noutra pasta, para olhar antes
  python3 tools/roblox_assets.py upload avenida/art/icons --creator group:869887016 --kind image --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import tracos as tr  # noqa: E402
from tracos import (ACO, AGUA, AZUL, CAPIVARA, CARAMELO, CHUMBO, CREME, ESTOPA, LARANJA, MADEIRA, NOITE, OURO, PELE, PELE_ESCURA,  # noqa: E402
                    POMBO, ROSA, ROXO, TELHA, TINTA, VERDE, VERMELHO, Cor, Forma, Icone, caixa, estrela, macia, mistura, onda,
                    oval, quinas, tubo)

OUT = os.path.join(HERE, "icons")
BRANCO = "#FFFFFF"


# ------------------------------------------------------------------------------------------------------------------ o que se repete

def olho(ic, x, y, r, olha=(0.0, 0.0), corta=0.0, cai=0.0, linha=4.0, pupila=0.6):
    """Um olho: o branco (a pálpebra corta um pedaço de cima, `corta` de 0 a 1, e cai para um lado), a pupila para onde olha (-1 a 1) e a luz."""
    pontos = [(x + 0.94 * r * math.cos(a), y + 1.06 * r * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))]
    if corta:
        def fica(p):
            return p[1] - (y - 1.06 * r + corta * 2.12 * r + cai * (p[0] - x))
        novo = []
        for a, b in zip(pontos, pontos[1:] + pontos[:1]):
            fa, fb = fica(a), fica(b)
            if fa >= 0:
                novo.append(a)
            if (fa >= 0) != (fb >= 0):
                t = fa / (fa - fb)
                novo.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        pontos = novo
    branco = quinas(pontos, 1.5)
    if linha:
        ic.risca(branco, TINTA, 2 * linha)
    ic.pinta(branco, BRANCO)
    with ic.dentro(branco):
        ic.lua(branco, "#C9D2F2", 0.05 * r, 0.2 * r)
        px, py = x + olha[0] * r * 0.36, y + olha[1] * r * 0.4
        ic.pinta(oval(px, py, r * pupila, r * pupila * 1.08), TINTA)
        ic.pinta(oval(px - r * 0.2, py - r * 0.24, r * 0.2), BRANCO)


def faixa_mascara(x0, x1, y, h, nariz=9.0):
    """A máscara que dá a volta: reta nas pontas (somem atrás da peça), com a sobrancelha em cima e o nariz embaixo. h: a altura."""
    m, w = (x0 + x1) / 2, (x1 - x0) / 2
    c, b = y - h / 2, y + h / 2
    return macia([(x0, c + 3, 0), (m - 0.52 * w, c - 3), (m, c + 5), (m + 0.52 * w, c - 3), (x1, c + 3, 0),
                  (x1, b - 3, 0), (m + 0.6 * w, b + 3), (m + 0.24 * w, b - 1), (m, b - nariz), (m - 0.24 * w, b - 1), (m - 0.6 * w, b + 3), (x0, b - 3, 0)])


def coracao(x, y, r):
    return macia([(x, y - 0.42 * r, 0), (x + 0.5 * r, y - 0.92 * r), (x + 1.02 * r, y - 0.4 * r), (x + 0.72 * r, y + 0.3 * r), (x, y + r, 0),
                  (x - 0.72 * r, y + 0.3 * r), (x - 1.02 * r, y - 0.4 * r), (x - 0.5 * r, y - 0.92 * r)])


# ------------------------------------------------------------------------------------------------------------------ os do menu

def menu(par=CREME):
    """O menu: as três ondas do calçadão, e a do meio é a máscara. Em cima o dourado do "ROUBE A", embaixo o creme do "AVENIDA"."""
    ic = Icone(giro=-4, tam=244)

    def linha(y, x0, x1, w):
        return tubo([(x0 + (x1 - x0) * k / 12, y - 13 * math.sin(2 * math.pi * k / 12)) for k in range(13)], w)
    ic.peca(linha(62, 48, 208, 47), OURO, sombra=11, luz=5)
    ic.peca(linha(194, 48, 208, 47), par, sombra=11, luz=5)
    for f in (macia([(206, 128, 0), (226, 104), (250, 96, 0), (244, 118), (226, 138, 0)]), macia([(208, 128, 0), (232, 134), (250, 156, 0), (228, 158), (206, 142, 0)])):
        ic.peca(f, NOITE, sombra=5, luz=3, linha=5)
    ic.peca(linha(128, 42, 204, 54), NOITE, sombra=11, luz=5)
    olho(ic, 88, 118, 22, (0.75, 0.1), 0.2, 0.14)
    olho(ic, 149, 133, 22, (0.75, 0.1), 0.2, 0.14)
    ic.brilho([(43, 55), (58, 48), (76, 44)], 9, (93, 46))
    return ic


def base():
    """A base: a casa de máscara. As janelas são os olhos e a porta é a boca."""
    ic = Icone(giro=-5, tam=244)
    parede = quinas([(48, 116), (128, 44), (208, 116), (204, 232), (52, 232)], 10)
    telhado = quinas([(128, 14, 16), (250, 112, 13), (228, 146, 13), (128, 66, 12), (28, 146, 13), (6, 112, 13)])
    ic.peca(quinas([(168, 26), (206, 26), (206, 100), (168, 80)], 5), VERMELHO, sombra=9)
    ic.peca(caixa(161, 16, 52, 23, 7), VERMELHO, sombra=7)
    ic.peca(parede, CREME, sombra=12)
    ic.projeta(telhado, parede, CREME.sombra, 2, 16)
    with ic.dentro(parede):
        ic.peca(faixa_mascara(38, 218, 151, 50), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 91, 151, 20, (0.55, 0.1), 0.2, 0.2)
    olho(ic, 165, 151, 20, (0.55, 0.1), 0.2, -0.2)
    with ic.dentro(parede):
        ic.peca(quinas([(104, 194, 20), (152, 194, 20), (152, 246, 0), (104, 246, 0)]), MADEIRA, sombra=6, luz=4, fora=False, linha=6)
        ic.pinta(oval(142, 216, 4.5), OURO.base)
    ic.peca(telhado, TELHA, sombra=12, luz=5.5)
    with ic.dentro(telhado):  # as telhas: uma onda que desce o telhado
        ic.risca(macia([(151 + 5.1 * k + 4.2 * math.sin(math.pi * k / 2.5), 50 + 4.1 * k - 5.2 * math.sin(math.pi * k / 2.5)) for k in range(16)], False), TELHA.sombra, 5.5)
    ic.brilho([(46, 106), (74, 82), (100, 60)], 10, (114, 47))
    return ic


def pe_de_cabra(ic, pontos, w):
    """O pé de cabra: vermelho, com a unha de aço rachada na ponta do gancho."""
    ic.peca(tubo(pontos, w, pontas=(True, False)), VERMELHO, sombra=0.32 * w, luz=0.18 * w)
    (x0, y0), (x1, y1) = pontos[-2], pontos[-1]
    d = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d

    def p(a, b):
        return (x1 + ux * a * w - uy * b * w, y1 + uy * a * w + ux * b * w)
    ic.peca(quinas([(*p(-0.4, -0.52), 3), (*p(0.35, -0.68), 8), (*p(1.35, -0.42), 4), (*p(1.2, -0.12), 3), (*p(0.35, 0), 2), (*p(1.2, 0.12), 3), (*p(1.35, 0.42), 4), (*p(0.35, 0.68), 8), (*p(-0.4, 0.52), 3)]),
            ACO, sombra=0.22 * w, luz=0)


def golpes():
    """Os golpes: o saco de estopa mascarado, cheio, com o pé de cabra nas costas."""
    ic = Icone(giro=3, tam=246)
    pe_de_cabra(ic, [(130, 206), (166, 128), (184, 66), (198, 30), (222, 22), (234, 42)], 28)
    for f in (quinas([(46, 36), (84, 18), (108, 78), (66, 92)], 7), quinas([(90, 8), (134, 18), (126, 84), (82, 80)], 7)):
        ic.peca(f, VERDE, sombra=8, luz=4)
    ic.risca(macia([(108, 34), (112, 44), (108, 54)], False), VERDE.fundo, 7)
    corpo = macia([(62, 82), (94, 78), (126, 84), (164, 124), (190, 184), (170, 230), (98, 241), (28, 230), (8, 184), (28, 124)])
    ic.peca(corpo, ESTOPA, sombra=15, luz=6)
    for a, b in (((34, 214), (46, 222)), ((60, 223), (76, 228))):  # os pontos da costura
        ic.risca(quinas_aberta([a, b]), ESTOPA.fundo, 5)
    ic.peca(macia([(48, 60), (66, 68), (92, 61), (118, 70), (140, 62), (134, 84), (94, 95), (56, 84)]), ESTOPA, sombra=7, luz=4)
    ic.peca(tubo([(56, 89), (94, 98), (134, 89)], 14), VERMELHO, sombra=4, luz=3, linha=5)
    with ic.dentro(corpo):
        ic.peca(faixa_mascara(0, 198, 163, 54), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 61, 163, 23, (0.65, -0.05), 0.22, 0.22)
    olho(ic, 135, 163, 23, (0.65, -0.05), 0.22, -0.22)
    ic.brilho([(31, 136), (42, 117), (58, 103)], 9)
    return ic


def _l(a, b):
    """Um trecho reto, para as voltas escritas à mão."""
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (1 / 3, 2 / 3, 1)]


def quinas_aberta(p):
    """Uma linha quebrada, para o risca."""
    return Forma([(False, [p[0]] + sum((_l(a, b) for a, b in zip(p, p[1:])), []))])


def coroa(ic, x, y, w, h, fora=False):
    f = quinas([(x - 0.4 * w, y + h / 2, 6), (x - w / 2, y - 0.28 * h, 6), (x - 0.24 * w, y + 0.02 * h, 4), (x, y - h / 2, 7), (x + 0.24 * w, y + 0.02 * h, 4),
                (x + w / 2, y - 0.28 * h, 6), (x + 0.4 * w, y + h / 2, 6)])
    ic.peca(f, OURO, sombra=0.16 * h, luz=0.08 * h, fora=fora)
    ic.pinta(oval(x, y + 0.18 * h, 0.1 * w, 0.13 * h), VERMELHO.base)


def loja():
    """A loja: a barraca de toldo listrado, o balcão com a onda do calçadão e a coroa à venda."""
    ic = Icone(giro=-4, tam=246)
    fundo = caixa(38, 60, 180, 160, 6)
    ic.peca(fundo, NOITE, sombra=0, luz=0, clareia=0)
    toldo = []
    for k in range(5):
        a, b, c, d = 46 + 32.8 * k, 46 + 32.8 * (k + 1), 6 + 48.8 * k, 6 + 48.8 * (k + 1)
        m, r, y = (c + d) / 2, 24.4, 72
        q = 0.5522847 * r
        toldo.append(Forma([(True, [(a, 14), *_l((a, 14), (b, 14)), *_l((b, 14), (d, y)), (d, y + q), (m + q, y + r), (m, y + r), (m - q, y + r), (c, y + q), (c, y), *_l((c, y), (a, 14))])]))
    for f in toldo:
        ic.projeta(f, fundo, NOITE.fundo, 2, 13)
    coroa(ic, 128, 135, 84, 58)
    for x in (34, 202):
        ic.peca(caixa(x, 80, 20, 140, 5), CREME, sombra=7, luz=3)
    balcao = caixa(26, 180, 204, 60, 12)
    ic.peca(balcao, AGUA, sombra=10, luz=4)
    with ic.dentro(balcao):
        ic.pinta(tubo([(10 + 20 * k, 217 - 8 * math.sin(math.pi * k / 3)) for k in range(13)], 14), BRANCO, 0.92)
    ic.peca(caixa(14, 160, 228, 27, 10), CREME, sombra=8, luz=0)
    for k, f in enumerate(toldo):
        ic.peca(f, CREME if k % 2 else VERMELHO, sombra=9, luz=0, linha=5)
    ic.peca(caixa(38, 6, 180, 24, 10), VERMELHO, sombra=8, luz=4)
    ic.brilho([(22, 74), (32, 54), (45, 37)], 9)
    return ic


def presentes():
    """Os presentes: a caixa com o laço, e alguém espiando por baixo da tampa."""
    ic = Icone(giro=4, tam=246)
    ic.peca(caixa(48, 84, 160, 80, 8), NOITE, sombra=0, luz=0, clareia=0)
    olho(ic, 88, 125, 20, (0.5, 0.35), linha=0)
    olho(ic, 164, 122, 20, (0.5, 0.35), linha=0)
    corpo = quinas([(42, 142, 6), (214, 142, 6), (206, 243, 16), (50, 243, 16)])
    ic.peca(corpo, ROSA, sombra=14, luz=5)
    with ic.dentro(corpo):
        ic.peca(quinas([(110, 136), (146, 136), (145, 250), (111, 250)], 0), OURO, sombra=6, luz=4, fora=False, linha=5)

    def g(f):
        return f.gira(-8, 30, 100)
    tampa = g(quinas([(24, 74, 10), (232, 74, 10), (228, 115, 10), (28, 115, 10)]))
    ic.peca(tampa, ROSA, sombra=11, luz=5)
    with ic.dentro(tampa):
        ic.peca(g(quinas([(110, 60), (146, 60), (146, 124), (110, 124)], 0)), OURO, sombra=6, luz=4, fora=False, linha=5)
    for s in (-1, 1):
        def m(x, y):
            return (128 + s * x, y)
        ic.peca(g(macia([(*m(0, 68), 0), m(26, 24), m(66, 8), m(86, 34), m(60, 64), (*m(0, 76), 0)])), OURO, sombra=8, luz=5)
        ic.pinta(g(macia([(*m(20, 58), 0), m(36, 36), m(60, 25), m(67, 39), m(48, 53)])), OURO.fundo)
    ic.peca(g(caixa(109, 48, 38, 37, 13)), OURO, sombra=8, luz=5)
    ic.brilho([(57, 180), (58, 200), (62, 217)], 9, (57, 164))
    return ic


def missoes():
    """As missões: a prancheta com a lista do dia, quase toda feita."""
    ic = Icone(giro=-6, tam=246)
    ic.peca(caixa(40, 28, 164, 210, 20), LARANJA, sombra=12, luz=5)
    papel = caixa(57, 50, 130, 170, 8)
    ic.peca(papel, CREME, sombra=8, luz=0, fora=False, linha=5)
    for y, w in ((98, 62), (136, 54), (174, 40)):
        ic.pinta(caixa(71, y - 13, 26, 26, 7), "#AEBBE2")
        ic.pinta(caixa(109, y - 7, w, 14, 7), "#AEBBE2")
        if y < 170:
            ic.risca(quinas_aberta([(76, y), (83, y + 7), (95, y - 11)]), VERDE.sombra, 8)
    ic.peca(caixa(82, 14, 80, 45, 15), ACO, sombra=9, luz=0)
    ic.pinta(oval(122, 31, 7.5), TINTA)
    ic.peca(quinas([(98, 178, 9), (122, 154, 9), (149, 180, 5), (204, 98, 9), (234, 118, 9), (154, 232, 12)]), VERDE, sombra=12, luz=6)
    ic.brilho([(186, 136), (196, 121), (206, 108)], 9)
    return ic


def coxinha(ic, x, y, r, fora=False, olha=(0.4, 0.1)):
    """A coxinha de máscara: a ponta torta, a casquinha de farelo e o olhão."""
    f = macia([(x + 0.1 * r, y - 1.3 * r), (x + 0.3 * r, y - 0.86 * r), (x + 0.84 * r, y - 0.08 * r), (x + 0.96 * r, y + 0.56 * r), (x + 0.5 * r, y + 0.98 * r),
               (x - 0.5 * r, y + 0.98 * r), (x - 0.96 * r, y + 0.56 * r), (x - 0.84 * r, y - 0.08 * r), (x - 0.22 * r, y - 0.86 * r)])
    ic.peca(f, LARANJA, sombra=0.2 * r, luz=0.1 * r, fora=fora, linha=5)
    with ic.dentro(f):
        for a, b in ((-0.12, -0.72), (0.2, -0.56), (0.0, 0.84), (-0.5, 0.74), (0.5, 0.78), (-0.24, 0.66), (0.26, 0.64)):
            ic.pinta(oval(x + a * r, y + b * r, 0.07 * r, 0.05 * r, 30 * a), LARANJA.fundo)
        ic.peca(faixa_mascara(x - 1.15 * r, x + 1.15 * r, y + 0.12 * r, 0.66 * r, 0.12 * r), NOITE, sombra=0.1 * r, luz=0.05 * r, fora=False, linha=4)
    olho(ic, x - 0.37 * r, y + 0.1 * r, 0.31 * r, olha, 0.14, 0.18, linha=3)
    olho(ic, x + 0.37 * r, y + 0.1 * r, 0.31 * r, olha, 0.14, -0.18, linha=3)
    return f


def album():
    """O álbum: a capa roxa com a figurinha dourada da coxinha descolando no canto, e duas figurinhas para fora."""
    ic = Icone(giro=-8, tam=246)
    ic.peca(caixa(98, 4, 46, 70, 8).gira(-5, 120, 40), OURO, sombra=6, luz=4)
    ic.peca(caixa(146, 8, 46, 70, 8).gira(8, 170, 40), AGUA, sombra=6, luz=4)
    ic.peca(caixa(58, 50, 180, 208, 16), ROXO, sombra=0, luz=0, clareia=0)
    ic.peca(caixa(56, 40, 166, 204, 8), CREME, sombra=0, luz=0)
    capa = caixa(36, 26, 168, 202, 16)
    ic.peca(capa, ROXO, sombra=12, luz=5)
    with ic.dentro(capa):
        ic.pinta(caixa(30, 20, 32, 230, 0), ROXO.sombra)
        ic.risca(quinas_aberta([(62, 18), (62, 240)]), TINTA, 6)
    ic.peca(quinas([(78, 46, 9), (188, 46, 9), (188, 176, 3), (156, 208, 3), (78, 208, 9)]), OURO, sombra=7, luz=4, fora=False)
    miolo = quinas([(90, 58, 5), (176, 58, 5), (176, 170, 3), (150, 196, 3), (90, 196, 5)])
    ic.pinta(miolo, AGUA.base)
    with ic.dentro(miolo):
        for k in range(8):
            a = math.pi * 2 * k / 8 + 0.2
            ic.pinta(quinas([(133, 132), (133 + 120 * math.cos(a), 132 + 120 * math.sin(a)), (133 + 120 * math.cos(a + 0.38), 132 + 120 * math.sin(a + 0.38))]), AGUA.claro, 0.75)
    coxinha(ic, 133, 136, 40)
    ic.peca(quinas([(188, 176, 3), (156, 208, 3), (152, 172, 8)]), CREME, sombra=6, luz=0, fora=False, linha=5)
    ic.brilho([(75, 38), (92, 36), (110, 36)], 7, (122, 36))
    return ic


def quadrilha():
    """A quadrilha: a capivara na frente (com a mexerica na cabeça), o pombo e o gato cobrindo as costas."""
    ic = Icone(giro=0, tam=248)
    gato = macia([(150, 66), (146, 16, 0), (176, 34), (198, 34), (230, 12, 0), (238, 66), (240, 104), (196, 138), (150, 110)])
    ic.peca(gato, LARANJA, sombra=10, luz=4)
    for a, b in (((178, 38), (182, 55)), ((194, 36), (194, 53)), ((210, 38), (206, 55))):
        ic.risca(quinas_aberta([a, b]), LARANJA.fundo, 7)
    with ic.dentro(gato):
        ic.peca(faixa_mascara(140, 248, 80, 37, 5), NOITE, sombra=6, luz=3, fora=False, linha=5)
    olho(ic, 175, 80, 15, (-0.3, 0.2), 0.2, 0.2)
    olho(ic, 215, 80, 15, (-0.3, 0.2), 0.2, -0.2)
    pombo = macia([(56, 2), (98, 18), (110, 62), (106, 136), (12, 140), (4, 62), (16, 18)])
    ic.peca(pombo, POMBO, sombra=10, luz=4)
    with ic.dentro(pombo):
        ic.pinta(onda(-10, 130, 122, 16, 5, 1.5, 0), AGUA.base)
        ic.peca(faixa_mascara(-8, 122, 58, 38, 5), NOITE, sombra=6, luz=3, fora=False, linha=5)
    olho(ic, 34, 58, 15, (0.5, 0.2), 0.2, 0.2)
    olho(ic, 80, 58, 15, (0.5, 0.2), 0.2, -0.2)
    ic.peca(macia([(38, 82, 0), (56, 74), (76, 82, 0), (57, 110, 0)]), OURO, sombra=5, luz=3, linha=5, fora=False)
    for s in (-1, 1):
        ic.peca(oval(128 + s * 53, 124, 17, 18), CAPIVARA, sombra=6, luz=3)
    cap = macia([(128, 106), (176, 114), (194, 158), (198, 207), (172, 239), (128, 244), (84, 239), (58, 207), (62, 158), (80, 114)])
    ic.peca(cap, CAPIVARA, sombra=13, luz=5)
    with ic.dentro(cap):
        ic.peca(faixa_mascara(50, 206, 158, 47, 7), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 97, 158, 20, (0.25, 0.15), 0.24, 0.22)
    olho(ic, 159, 158, 20, (0.25, 0.15), 0.24, -0.22)
    for s in (-1, 1):
        ic.pinta(oval(128 + s * 18, 206, 7, 5.5), TINTA)
    ic.risca(macia([(112, 225), (128, 230), (144, 225)], False), TINTA, 6)
    ic.peca(oval(130, 94, 23, 21), LARANJA, sombra=8, luz=4)
    ic.peca(macia([(131, 76, 0), (147, 60), (160, 65, 0), (150, 79)]), VERDE, sombra=4, luz=3, linha=5)
    ic.brilho([(119, 90), (122, 84), (127, 81)], 6)
    return ic


def ladrao(ic, x, y, r, gorro, pele, cabelo, olha=(0.3, 0.1), vira=1, pisca=0, fora=True, linha=tr.LINHA):
    """O rosto do ladrão da capa: gorro, cachinhos, máscara, olhão e sorriso. r: o raio da cabeça."""
    def p(a, b):
        return (x + vira * a * r, y + b * r)
    for s in (-1, 1):
        ic.peca(oval(*p(s * 0.94, 0.12), 0.2 * r, 0.24 * r), pele, sombra=0.08 * r, luz=2, fora=fora, linha=linha)
    rosto = macia([p(-0.92, -0.2), p(-0.9, 0.35), p(-0.55, 0.86), p(0, 1.0), p(0.55, 0.86), p(0.9, 0.35), p(0.92, -0.2), p(0.6, -0.7), p(-0.6, -0.7)])
    ic.peca(rosto, pele, sombra=0.15 * r, luz=0.06 * r, fora=fora, linha=linha)
    with ic.dentro(rosto):
        ic.peca(faixa_mascara(x - 1.1 * r, x + 1.1 * r, y + 0.04 * r, 0.62 * r, 0.12 * r), NOITE, sombra=0.1 * r, luz=0.05 * r, fora=False, linha=linha)
    boca = macia([p(-0.36, 0.54), p(0, 0.62), p(0.4, 0.5), p(0.24, 0.8), p(-0.1, 0.84)])
    ic.risca(boca, TINTA, 0.12 * r)
    ic.pinta(boca, "#8E1B36")
    with ic.dentro(boca):
        ic.pinta(boca.move(0, -0.2 * r), BRANCO)
    for s in (-1, 1):
        if pisca == s:
            ic.risca(macia([p(0.36 * s - 0.24, 0.12), p(0.36 * s, -0.1), p(0.36 * s + 0.24, 0.12)], False), BRANCO, 0.13 * r)
        else:
            olho(ic, *p(0.36 * s, 0.02), 0.28 * r, olha, linha=min(4, 0.07 * r))
    for k in range(4):  # os cachinhos na testa
        ic.peca(oval(*p(-0.66 + 0.44 * k, -0.34 - 0.05 * (k in (1, 2))), 0.25 * r, 0.21 * r), cabelo, sombra=0.08 * r, luz=0, fora=False, linha=0.6 * linha)
    touca = macia([(*p(-1.0, -0.46), 0), p(-0.86, -1.02), p(-0.3, -1.36), p(0.3, -1.36), p(0.86, -1.02), (*p(1.0, -0.46), 0)])
    ic.peca(touca, gorro, sombra=0.1 * r, luz=0.07 * r, fora=fora, linha=linha)
    ic.peca(tubo([p(-0.98, -0.46), p(-0.5, -0.6), p(0, -0.64), p(0.5, -0.6), p(0.98, -0.46)], 0.36 * r), gorro, sombra=0.1 * r, luz=0.06 * r, fora=fora, linha=linha)
    return rosto


CACHO, CARVAO = Cor("#A9683A", "#7C4524", "#54290F", "#3A1B08"), Cor("#5A4A62", "#3B2E44", "#261C2E", "#1A1220")


def amigos():
    """Os amigos: dois ladrõezinhos de rosto colado, um pisca, e o coração."""
    ic = Icone(giro=0, tam=248)
    ladrao(ic, 186, 160, 60, ROSA, PELE_ESCURA, CARVAO, (-0.5, 0.1), -1, pisca=-1)
    ladrao(ic, 78, 166, 64, AZUL, PELE, CACHO, (0.5, 0.1), 1)
    ic.peca(coracao(134, 44, 33), VERMELHO, sombra=8, luz=5)
    ic.brilho([(114, 42), (116, 34), (122, 28)], 7)
    return ic


def cartao():
    """O cartão do ladrão: a foto de máscara, o nome e o selo dourado."""
    ic = Icone(giro=-9, tam=248)
    carta = caixa(16, 40, 224, 158, 20)
    ic.peca(carta, AZUL, sombra=9, luz=5, grossura=16)
    with ic.dentro(carta):
        ic.pinta(caixa(10, 30, 240, 44, 0), AZUL.sombra)
        ic.pinta(tubo([(0 + 20 * k, 59 - 7 * math.sin(math.pi * k / 2)) for k in range(14)], 11), BRANCO, 0.92)
    foto = caixa(32, 86, 92, 98, 11)
    ic.peca(foto, CREME, sombra=0, luz=0, fora=False, linha=5)
    with ic.dentro(foto):
        ic.pinta(caixa(30, 84, 100, 104, 0), "#FFDF8A")
        ladrao(ic, 78, 148, 34, VERMELHO, PELE, CACHO, (0.35, 0.1), 1, fora=False, linha=4)
        ic.brilho([(56, 120), (61, 113), (69, 109)], 5)
    for y, w in ((104, 88), (130, 62)):
        ic.pinta(caixa(140, y - 9, w, 17, 8), "#D8EBFF")
    ic.peca(estrela(207, 166, 27), OURO, sombra=7, luz=4, fora=False, linha=5)
    return ic


def garagem():
    """A garagem: a bicicleta da padaria, gordinha, com o pão na cesta."""
    ic = Icone(giro=-4, tam=248)
    for x in (58, 194):
        ic.peca(oval(x, 182, 47), CHUMBO, sombra=7, luz=4)
        ic.pinta(oval(x, 182, 31), TINTA)
        ic.pinta(oval(x, 182, 26), "#DCE7FF")
        for a in (20, 80, 140):
            c, s = 26 * math.cos(math.radians(a)), 26 * math.sin(math.radians(a))
            ic.risca(quinas_aberta([(x - c, 182 - s), (x + c, 182 + s)]), "#93A3CF", 4)
    for x0, y0, x1, y1 in ((206, 96, 196, 46), (228, 96, 236, 54)):  # os pães
        ic.peca(tubo([(x0, y0), (x1, y1)], 23, reto=True), CARAMELO, sombra=6, luz=4)
        for t in (0.55, 0.85):
            cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            ic.risca(quinas_aberta([(cx - 5, cy + 3), (cx + 5, cy - 3)]), CARAMELO.fundo, 4)
    cesta = quinas([(184, 84, 7), (252, 84, 7), (242, 130, 9), (194, 130, 9)])
    ic.peca(cesta, CREME, sombra=8, luz=0)
    with ic.dentro(cesta):
        for f in ([(180, 107), (256, 107)], [(207, 80), (210, 134)], [(229, 80), (226, 134)]):
            ic.risca(quinas_aberta(f), CREME.fundo, 5)
    ic.peca(tubo([(116, 184), (90, 98)], 17, reto=True), VERMELHO, sombra=6, luz=4)
    ic.peca(tubo([(168, 88), (194, 182)], 18, reto=True), VERMELHO, sombra=6, luz=4)
    ic.peca(tubo([(173, 108), (146, 156), (112, 183), (58, 182)], 20), VERMELHO, sombra=7, luz=5)
    ic.peca(oval(118, 185, 17), OURO, sombra=5, luz=3)
    ic.peca(tubo([(169, 100), (160, 54), (130, 50)], [17, 16, 17]), ACO, sombra=6, luz=0)
    ic.peca(macia([(50, 84), (82, 77), (122, 86), (110, 102), (82, 106), (54, 100)]), NOITE, sombra=6, luz=4)
    ic.brilho([(66, 88), (80, 85), (94, 86)], 6)
    return ic


def dancas():
    """As danças: as duas notas dançando agarradas, de máscara, com a haste balançando."""
    ic = Icone(giro=0, tam=248)
    ic.peca(tubo([(98, 186), (104, 130), (92, 70)], 23), ROSA, sombra=6, luz=4)
    ic.peca(tubo([(212, 166), (222, 108), (210, 46)], 23), AGUA, sombra=6, luz=4)
    barra = tubo([(97, 72), (124, 69), (156, 53), (184, 43), (209, 44)], 46)
    ic.peca(barra, ROSA, sombra=11, luz=5)
    with ic.dentro(barra):  # a barra troca de cor na onda
        f = macia([(150, 10, 0), (162, 34), (150, 58), (164, 100, 0), (240, 100, 0), (240, 0, 0)])
        ic.pinta(f, ic.degrade(barra, mistura(AGUA.base, AGUA.claro, 0.5), AGUA.base, (0.0, 0.5)))
        with ic.dentro(f):
            ic.lua(barra, AGUA.sombra, -5, -11)
            ic.lua(barra, AGUA.claro, 4, 5)
    for x, y, g, c in ((62, 196, -14, ROSA), (174, 178, 8, AGUA)):
        cab = oval(x, y, 47, 40, g)
        ic.peca(cab, c, sombra=11, luz=5)
        with ic.dentro(cab):
            ic.peca(faixa_mascara(x - 60, x + 60, y - 3, 40, 5).gira(g, x, y), NOITE, sombra=6, luz=3, fora=False, linha=5)
        a = math.radians(g)
        d = 0.5 if x < 100 else -0.5
        olho(ic, x - 19 * math.cos(a), y - 3 - 19 * math.sin(a), 16, (d, 0.0), 0.16, 0.1 + math.tan(a))
        olho(ic, x + 19 * math.cos(a), y - 3 + 19 * math.sin(a), 16, (d, 0.0), 0.16, -0.1 + math.tan(a))
    ic.brilho([(92, 62), (110, 60), (128, 53)], 9, (142, 47))
    return ic


def ajustes():
    """Os ajustes: a engrenagem gorda com o miolo de calçadão."""
    ic = Icone(giro=8, tam=248)
    p = []
    for k in range(8):
        a = math.pi * k / 4
        for da, r, q in ((-0.29, 82, 6), (-0.2, 116, 10), (0.2, 116, 10), (0.29, 82, 6)):
            p.append((128 + r * math.cos(a + da), 128 + r * math.sin(a + da), q))
    ic.peca(quinas(p), ACO, sombra=9, luz=0, grossura=17)
    ic.peca(oval(128, 128, 57), AZUL, sombra=0, luz=0, fora=False)
    miolo = oval(128, 128, 41)
    ic.risca(miolo, TINTA, 12)
    ic.pinta(miolo, BRANCO)
    with ic.dentro(miolo):
        for y in (112, 148):
            ic.pinta(tubo([(76 + 13 * k, y - 11 * math.sin(math.pi * k / 4)) for k in range(9)], 18), NOITE.base)
    ic.brilho([(60, 86), (74, 66), (92, 53)], 10)
    return ic


def mochila():
    """A mochila: gorda, com o que foi roubado saindo pela boca."""
    ic = Icone(giro=6, tam=248)
    pe_de_cabra(ic, [(150, 100), (164, 40), (178, 14), (200, 14), (206, 30)], 22)
    ic.peca(quinas([(56, 40, 6), (98, 26, 6), (112, 90, 6), (70, 100, 6)]), VERDE, sombra=7, luz=4)
    gema = quinas([(104, 22, 5), (142, 22, 5), (158, 44, 5), (123, 92, 5), (88, 44, 5)])
    ic.peca(gema, AGUA, sombra=0, luz=0)
    with ic.dentro(gema):
        ic.pinta(quinas([(80, 44), (166, 44), (123, 96)]), AGUA.sombra)
        ic.pinta(quinas([(108, 44), (138, 44), (123, 92)]), AGUA.base)
        ic.pinta(quinas([(104, 20), (123, 20), (108, 44), (84, 44)]), BRANCO, 0.8)
    for x in (22, 198):
        ic.peca(caixa(x, 138, 36, 84, 14), LARANJA, sombra=9, luz=4)
    corpo = quinas([(50, 58, 46), (206, 58, 46), (214, 240, 26), (42, 240, 26)])
    ic.peca(corpo, LARANJA, sombra=14, luz=6)
    with ic.dentro(corpo):
        ic.pinta(tubo([(20 + 18 * k, 116 - 8 * math.sin(math.pi * k / 3)) for k in range(13)], 18), CREME.base)
    bolso = quinas([(68, 156, 12), (188, 156, 12), (192, 226, 20), (64, 226, 20)])
    ic.peca(bolso, AZUL, sombra=9, luz=0, fora=False)
    ic.peca(quinas([(62, 146, 10), (194, 146, 10), (188, 180, 16), (128, 196, 16), (68, 180, 16)]), AZUL, sombra=8, luz=5, fora=False)
    ic.peca(caixa(115, 178, 26, 28, 7), OURO, sombra=6, luz=3, fora=False, linha=5)
    ic.brilho([(66, 98), (72, 84), (84, 74)], 9)
    return ic


# ------------------------------------------------------------------------------------------------------------------ as coisas do jogo

VINHO = Cor("#F7909E", "#C23656", "#8B1E40", "#5A122C")
AZUL_ESCURO = Cor("#86A2FF", "#3E5BD0", "#2A3F9C", "#1B2A6C")


def cifrao(ic, x, y, h, cor):
    """O cifrão, feito de um S gordinho e um risco. h: a metade da altura."""
    w = 0.36 * h
    ic.pinta(tubo([(x, y - 1.18 * h), (x, y + 1.18 * h)], 0.62 * w, reto=True), cor)
    ic.pinta(tubo([(x + 0.52 * h, y - 0.5 * h), (x + 0.02 * h, y - 0.8 * h), (x - 0.5 * h, y - 0.44 * h), (x, y), (x + 0.5 * h, y + 0.44 * h), (x - 0.02 * h, y + 0.8 * h), (x - 0.52 * h, y + 0.5 * h)], w), cor)


def buraco(ic, x, y, r, cor=TINTA):
    """O buraco da fechadura."""
    ic.pinta(oval(x, y, r), cor)
    ic.pinta(quinas([(x - 0.42 * r, y), (x + 0.42 * r, y), (x + 0.8 * r, y + 2.2 * r), (x - 0.8 * r, y + 2.2 * r)], 0.2 * r), cor)


def decodificador(cor, tela, luzes):
    """O decodificador: o aparelhinho mascarado com a fechadura na tela. Quanto mais raro, mais antenas e mais luzes acesas (não é só a cor)."""
    ic = Icone(giro=7, tam=248)
    for x0, x1 in ((166, 184), (90, 72), (128, 128))[:luzes]:
        ic.peca(tubo([(x0, 80), (x1, 30)], 13, reto=True), ACO, sombra=4, luz=0)
        if x0 == 128:
            ic.peca(estrela(x1, 26, 25), OURO, sombra=6, luz=4)
        else:
            ic.peca(oval(x1, 26, 15), VERMELHO, sombra=5, luz=4)
    for x in (28, 204):  # as orelhas
        ic.peca(caixa(x, 114, 24, 78, 10), CHUMBO, sombra=7, luz=3)
    corpo = caixa(46, 60, 164, 186, 32)
    ic.peca(corpo, cor, sombra=13, luz=6)
    with ic.dentro(corpo):
        ic.peca(faixa_mascara(34, 222, 106, 52), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 93, 106, 21, (0.5, 0.15), 0.18, 0.18)
    olho(ic, 163, 106, 21, (0.5, 0.15), 0.18, -0.18)
    vidro = caixa(74, 146, 108, 62, 13)
    ic.peca(vidro, tela, sombra=0, luz=5, fora=False)
    buraco(ic, 128, 166, 12)
    for k in range(3):
        c = oval(100 + 28 * k, 226, 8)
        ic.pinta(c, OURO.claro if k < luzes else cor.fundo)
    ic.brilho([(62, 96), (64, 84), (72, 74)], 8)
    return ic


def decod_comum():
    """O decodificador comum: cinza, uma antena, uma luz."""
    return decodificador(Cor("#D3DDF4", "#93A5CE", "#6476A6", "#434F7E"), VERDE, 1)


def decod_raro():
    """O decodificador raro: azul, duas antenas, duas luzes."""
    return decodificador(AZUL, AGUA, 2)


def decod_epico():
    """O decodificador épico: roxo, com a antena da estrela, as três luzes acesas."""
    return decodificador(ROXO, ROSA, 3)


def pecas():
    """As peças: o parafuso mascarado e a porca dourada."""
    ic = Icone(giro=-12, tam=248)
    haste = quinas([(66, 90), (138, 90), (138, 222, 6), (122, 242, 8), (82, 242, 8), (66, 222, 6)])
    ic.peca(haste, ACO, sombra=0, luz=0)
    with ic.dentro(haste):
        ic.pinta(caixa(118, 80, 40, 180, 0), ACO.sombra)
        for y in (128, 156, 184, 212):
            ic.risca(quinas_aberta([(58, y + 9), (146, y - 9)]), TINTA, 7)
    cabeca = quinas([(44, 26, 14), (160, 26, 14), (180, 50, 12), (176, 104, 14), (28, 104, 14), (24, 50, 12)])
    ic.peca(cabeca, ACO, sombra=12, luz=0)
    with ic.dentro(cabeca):
        ic.peca(faixa_mascara(12, 192, 68, 44, 7), NOITE, sombra=7, luz=4, fora=False)
    olho(ic, 71, 68, 18, (0.5, 0.2), 0.2, 0.2)
    olho(ic, 133, 68, 18, (0.5, 0.2), 0.2, -0.2)
    porca = quinas([(186 + 58 * math.cos(math.radians(a)), 178 + 58 * math.sin(math.radians(a)), 9) for a in range(12, 372, 60)])
    ic.peca(porca, OURO, sombra=11, luz=6)
    ic.peca(oval(186, 178, 24), Cor(OURO.sombra, OURO.fundo, "#7E3C04", "#5C2A02"), sombra=0, luz=0, fora=False, linha=5)
    ic.pinta(oval(187, 182, 17), TINTA)
    ic.brilho([(150, 160), (156, 146), (166, 137)], 8)
    return ic


def dinheiro():
    """O dinheiro: a nota que faz a onda do calçadão, com o retrato do ladrão, e a moeda."""
    ic = Icone(giro=-5, tam=248)
    ic.peca(onda(26, 226, 92, 98, 14, 1.0, 0.5, 12).gira(-13, 128, 100), VERDE, sombra=10, luz=5)
    nota = onda(12, 232, 134, 110, 14, 1.0, 0.5, 13)
    ic.peca(nota, VERDE, sombra=12, luz=6)
    ic.risca(onda(33, 211, 134, 70, 12, 0.88, 0.56, 10), VERDE.sombra, 6)
    foto = oval(122, 136, 39, 41)
    ic.peca(foto, CREME, sombra=0, luz=0, fora=False, linha=5)
    with ic.dentro(foto):
        ic.peca(faixa_mascara(76, 168, 132, 36, 6), NOITE, sombra=6, luz=3, fora=False, linha=5)
    olho(ic, 106, 132, 14, (0.5, 0.1), 0.16, 0.16)
    olho(ic, 138, 132, 14, (0.5, 0.1), 0.16, -0.16)
    ic.risca(macia([(112, 158), (123, 163), (134, 157)], False), TINTA, 5)
    moeda = oval(198, 192, 45)
    ic.peca(moeda, OURO, sombra=9, luz=6, grossura=13)
    ic.risca(oval(198, 192, 32), OURO.sombra, 5)
    cifrao(ic, 198, 192, 17, OURO.fundo)
    ic.brilho([(26, 116), (29, 98), (40, 85)], 8)
    return ic


def raio_forma(x, y, r):
    """O raio, no meio de (x, y); r: a metade da altura."""
    return quinas([(x + a * r, y + b * r, q * r) for a, b, q in ((0.22, -1.0, 0.1), (-0.72, 0.12, 0.12), (-0.12, 0.12, 0.04), (-0.38, 1.0, 0.06), (0.74, -0.22, 0.12), (0.14, -0.22, 0.04), (0.62, -1.0, 0.1))])


def velocidade():
    """A velocidade: o tênis que já saiu correndo, com o raio do lado."""
    ic = Icone(giro=-9, tam=250)
    for x0, x1, y in ((-2, 40, 96), (-22, 34, 134), (-8, 30, 172)):
        ic.peca(tubo([(x0, y), (x1, y)], 17, reto=True), AGUA, sombra=5, luz=3)
    corpo = macia([(58, 60), (84, 78), (112, 70), (126, 46), (150, 56), (176, 100), (220, 118), (248, 144), (252, 182, 0), (44, 188, 0), (46, 120), (50, 72)])
    ic.peca(corpo, AZUL, sombra=9, luz=6)
    bico = macia([(208, 100), (252, 126), (270, 190, 0), (200, 190, 0), (202, 150)])
    with ic.dentro(corpo):
        ic.peca(bico, CREME, sombra=0, luz=0, fora=False)
    sola = quinas([(38, 176, 14), (252, 172, 14), (258, 198, 18), (240, 214, 14), (54, 218, 16), (38, 204, 14)])
    ic.peca(sola, CREME, sombra=11, luz=0)
    for x0, y0, x1, y1 in ((132, 88, 158, 74), (148, 108, 174, 94)):
        ic.risca(quinas_aberta([(x0, y0), (x1, y1)]), TINTA, 17)
        ic.risca(quinas_aberta([(x0, y0), (x1, y1)]), BRANCO, 8)
    ic.peca(raio_forma(97, 126, 44).gira(14, 97, 126), OURO, sombra=6, luz=4, fora=False, linha=5)
    ic.brilho([(60, 112), (60, 94), (66, 80)], 8)
    return ic


def corrida():
    """A corrida: a bandeirada em onda, xadrez da cor do calçadão."""
    ic = Icone(giro=5, tam=248)
    ic.peca(tubo([(54, 26), (70, 244)], 19, reto=True), VERMELHO, sombra=6, luz=4)
    ic.peca(oval(53, 20, 17), OURO, sombra=6, luz=4)

    def p(u, v):
        return (62 + 178 * u + 12 * v - 6 * u * v, 34 + 122 * v + 17 * math.sin(2 * math.pi * (0.92 * u + 0.02)) + 10 * u)
    n = 20
    borda = [p(k / n, 0) for k in range(n + 1)] + [p(1, k / 6) for k in range(1, 7)] + [p(1 - k / n, 1) for k in range(1, n + 1)] + [p(0, 1 - k / 6) for k in range(1, 6)]
    volta = [borda[0]]
    for x, y in zip(borda, borda[1:] + borda[:1]):
        volta += _l(x, y)
    pano = Forma([(True, volta)])
    ic.peca(pano, CREME, sombra=0, luz=0, clareia=0)
    with ic.dentro(pano):
        for i in range(4):
            for j in range(3):
                if (i + j) % 2 == 0:
                    q = [p((i + t / 6) / 4, j / 3) for t in range(7)] + [p((i + 1 - t / 6) / 4, (j + 1) / 3) for t in range(7)]
                    v = [q[0]]
                    for x, y in zip(q, q[1:] + q[:1]):
                        v += _l(x, y)
                    ic.pinta(Forma([(True, v)]), NOITE.base)
        for u0, u1 in ((0.36, 0.68),):  # a dobra na sombra
            q = [p(u0 + (u1 - u0) * t / 8, 0) for t in range(9)] + [p(u1 - (u1 - u0) * t / 8 + 0.02, 1) for t in range(9)]
            v = [q[0]]
            for x, y in zip(q, q[1:] + q[:1]):
                v += _l(x, y)
            ic.pinta(Forma([(True, v)]), "#0A0D1E", 0.2)
        ic.lua(pano, "#0A0D1E", -4, -9, 0.28)
        ic.lua(pano, BRANCO, 3, 5, 0.85)
    ic.brilho([(84, 60), (98, 62), (110, 60)], 8)
    return ic


def ranking():
    """O ranking: a taça mascarada."""
    ic = Icone(giro=-5, tam=248)
    for s in (-1, 1):
        ic.peca(tubo([(128 + s * 66, 50), (128 + s * 106, 52), (128 + s * 104, 96), (128 + s * 58, 128)], 19), OURO, sombra=6, luz=4)
    ic.peca(quinas([(112, 150), (144, 150), (150, 204), (106, 204)], 4), OURO, sombra=8, luz=4)
    taca = quinas([(56, 34, 6), (200, 34, 6), (192, 118, 40), (156, 166, 24), (100, 166, 24), (64, 118, 40)])
    ic.peca(taca, OURO, sombra=14, luz=6)
    with ic.dentro(taca):
        ic.peca(faixa_mascara(44, 212, 92, 48, 8), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 97, 92, 20, (0.5, 0.0), 0.18, 0.18)
    olho(ic, 159, 92, 20, (0.5, 0.0), 0.18, -0.18)
    ic.peca(caixa(44, 20, 168, 28, 13), OURO, sombra=8, luz=5)
    ic.peca(caixa(86, 192, 84, 20, 8), OURO, sombra=6, luz=4)
    ic.peca(caixa(62, 206, 132, 38, 11), VINHO, sombra=9, luz=4)
    ic.pinta(estrela(128, 224, 13), OURO.claro)
    ic.brilho([(60, 34), (78, 31), (98, 31)], 7, (112, 31))
    return ic


def disputa():
    """A disputa: a coroa da avenida, mascarada e com a onda do calçadão no aro, em cima do pódio."""
    ic = Icone(giro=4, tam=248)
    for x, y in ((2, 204), (174, 226)):  # o segundo e o terceiro degraus
        ic.peca(caixa(x, y, 80, 260 - y, 9), AGUA, sombra=9, luz=5)
    ic.peca(caixa(68, 172, 120, 88, 9), AZUL, sombra=11, luz=5)
    um = quinas([(106, 216, 3), (125, 200, 3), (140, 200, 4), (140, 237, 1), (151, 237, 4), (151, 250, 4), (106, 250, 4), (106, 237, 4), (119, 237, 1), (119, 221, 1), (112, 226, 3)])
    ic.risca(um, TINTA, 11)
    ic.pinta(um, CREME.base)
    ic.peca(macia([(50, 112), (58, 66), (90, 42), (128, 50), (166, 42), (198, 66), (206, 112)]), VERMELHO, sombra=0, luz=4, clareia=0.1)  # o veludo
    corpo = quinas([(46, 166, 14), (22, 46, 8), (84, 80, 9), (128, 24, 8), (172, 80, 9), (234, 46, 8), (210, 166, 14)])
    for x, y in ((22, 40), (128, 18), (234, 40)):
        ic.peca(oval(x, y, 16), OURO, sombra=5, luz=4)
    ic.peca(corpo, OURO, sombra=0, luz=7)
    with ic.dentro(corpo):
        ic.pinta(caixa(20, 134, 216, 34, 0), OURO.sombra)
        ic.peca(faixa_mascara(8, 248, 106, 42), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 98, 106, 19, (0.5, 0.1), 0.2, 0.2)
    olho(ic, 158, 106, 19, (0.5, 0.1), 0.2, -0.2)
    aro = caixa(34, 148, 188, 38, 9)
    ic.peca(aro, OURO, sombra=8, luz=5)
    with ic.dentro(aro):
        for w, cor in ((20, OURO.sombra), (11, BRANCO)):
            ic.pinta(tubo([(18 + 10 * k, 166 - 6.5 * math.sin(math.pi * k / 3.5)) for k in range(23)], w), cor)
    ic.brilho([(112, 72), (118, 57), (127, 44)], 8)
    return ic


def mala():
    """A mala: de couro, com as cintas, os cantos dourados e a máscara."""
    ic = Icone(giro=-6, tam=248)
    ic.peca(tubo([(92, 82), (94, 44), (108, 32), (148, 32), (162, 44), (164, 82)], 19), VINHO, sombra=6, luz=4)
    corpo = caixa(16, 66, 224, 158, 26)
    ic.peca(corpo, VINHO, sombra=14, luz=6)
    with ic.dentro(corpo):
        for x in (52, 178):
            ic.peca(caixa(x, 50, 26, 190, 0), ESTOPA, sombra=0, luz=4, fora=False, linha=5)
        for x, y in ((16, 66), (240, 66), (16, 224), (240, 224)):
            ic.peca(oval(x, y, 34), OURO, sombra=6, luz=4, fora=False, linha=5)
        ic.peca(faixa_mascara(4, 252, 146, 56), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 95, 146, 23, (0.6, 0.1), 0.2, 0.2)
    olho(ic, 161, 146, 23, (0.6, 0.1), 0.2, -0.2)
    ic.peca(caixa(108, 60, 40, 32, 9), OURO, sombra=7, luz=4)
    ic.pinta(oval(128, 76, 5.5), TINTA)
    ic.brilho([(84, 95), (88, 85), (98, 80)], 8)
    return ic


def minijogos():
    """Os minijogos: o fliperama de brinquedo; a bola da alavanca é que usa a máscara."""
    ic = Icone(giro=-4, tam=248)
    ic.peca(quinas([(40, 170, 14), (216, 170, 14), (238, 242, 20), (18, 242, 20)]), ROXO, sombra=11, luz=5)
    ic.peca(caixa(26, 148, 204, 34, 15), ROXO, sombra=9, luz=5)
    ic.peca(oval(116, 152, 36, 13), CHUMBO, sombra=5, luz=3)
    ic.peca(tubo([(116, 152), (138, 92)], 21, reto=True), ACO, sombra=7, luz=0)
    bola = oval(146, 66, 56)
    ic.peca(bola, VERMELHO, sombra=13, luz=6)
    with ic.dentro(bola):
        ic.peca(faixa_mascara(80, 212, 66, 46, 7).gira(6, 146, 66), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 123, 63, 18, (0.5, 0.2), 0.16, 0.26)
    olho(ic, 169, 69, 18, (0.5, 0.2), 0.16, 0.0)
    for x, c in ((76, OURO), (128, AGUA), (180, VERDE)):
        ic.peca(oval(x, 212, 17, 14), c, sombra=5, luz=4, fora=False, linha=5)
    ic.brilho([(108, 38), (118, 26), (132, 19)], 8)
    return ic


def letra_z(ic, x, y, r, cor):
    """O Z do sono."""
    f = quinas([(x + a * r, y + b * r, 0.14 * r) for a, b in ((-1, -1), (1, -1), (1, -0.42), (-0.12, 0.44), (1, 0.44), (1, 1), (-1, 1), (-1, 0.42), (0.12, -0.44), (-1, -0.44))])
    ic.peca(f, cor, sombra=0.2 * r, luz=0)


def guardas():
    """Os guardas: o Seu Zé, o porteiro da casa, de quepe torto e bigodão, dormindo em serviço."""
    ic = Icone(giro=0, tam=248)
    for s in (-1, 1):
        ic.peca(oval(112 + s * 78, 140, 18, 21), PELE, sombra=6, luz=3)
    ic.peca(macia([(112, 62), (172, 82), (192, 138), (178, 200), (112, 238), (46, 200), (32, 138), (52, 82)]), PELE, sombra=13, luz=6)
    for s in (-1, 1):
        ic.risca(macia([(112 + s * 40 - 21, 129), (112 + s * 40, 143), (112 + s * 40 + 21, 129)], False), TINTA, 9)
    ic.risca(oval(112, 219, 12, 9), TINTA, 10)  # o ronco
    ic.pinta(oval(112, 219, 12, 9), "#8E1B36")
    for s in (-1, 1):
        ic.peca(macia([(112 + s * a, b, *c) for a, b, *c in ((0, 166, 0), (30, 160), (60, 168), (82, 166), (94, 148), (110, 152), (106, 186), (74, 211), (30, 211), (0, 194, 0))]), CREME, sombra=9, luz=0)
    ic.peca(oval(112, 158, 26, 21), Cor("#FFC6A4", "#F2946C", "#CF6446", "#8E3626"), sombra=7, luz=4, fora=False)

    def q(f):  # o quepe escorregou para o lado
        return f.gira(9, 112, 70)
    ic.peca(q(macia([(38, 84, 0), (20, 44), (64, 14), (112, 6), (162, 14), (206, 44), (186, 84, 0)])), AZUL_ESCURO, sombra=10, luz=6)
    ic.peca(q(tubo([(40, 82), (112, 70), (184, 82)], 26)), NOITE, sombra=6, luz=4)
    ic.risca(q(macia([(38, 82), (112, 70), (186, 82)], False)), OURO.base, 8)
    ic.peca(q(macia([(40, 98, 0), (112, 84), (184, 98, 0), (164, 119), (112, 109), (60, 119)])), NOITE, sombra=7, luz=4)
    escudo = q(quinas([(90, 24, 6), (134, 24, 6), (132, 52, 14), (112, 74, 7), (92, 52, 14)]))
    ic.peca(escudo, OURO, sombra=6, luz=4, fora=False, linha=5)
    x, y = q(oval(112, 40, 1)).pontos(1)[0]
    buraco(ic, x - 1, y, 6, OURO.fundo)
    letra_z(ic, 219, 76, 15, CREME)
    letra_z(ic, 238, 26, 21, CREME)
    ic.brilho([(38, 52), (48, 36), (64, 25)], 9)
    return ic


def ferro_velho():
    """O ferro-velho: o ímã mascarado que puxa a porca."""
    ic = Icone(giro=7, tam=248)
    ima = tubo([(50, 220), (50, 126), (72, 72), (128, 48), (184, 72), (206, 126), (206, 220)], 72, pontas=(False, False))
    ic.peca(ima, VERMELHO, sombra=13, luz=7)
    with ic.dentro(ima):
        ic.peca(tubo([(-4, 92), (64, 60), (128, 49), (192, 60), (260, 92)], [38, 43, 34, 43, 38]), NOITE, sombra=7, luz=4, fora=False)
        for x in (4, 160):
            ic.peca(caixa(x, 178, 92, 60, 0), ACO, sombra=9, luz=0, fora=False)
    olho(ic, 93, 55, 18, (0.45, 0.45), 0.14, -0.2)
    olho(ic, 163, 55, 18, (-0.45, 0.45), 0.14, 0.2)
    porca = quinas([(128 + 35 * math.cos(math.radians(a)), 194 + 35 * math.sin(math.radians(a)), 6) for a in range(20, 380, 60)])
    ic.peca(porca, OURO, sombra=8, luz=5)
    ic.pinta(oval(128, 194, 13), TINTA)
    for x, y0, y1 in ((112, 130, 145), (128, 122, 141), (144, 130, 145)):  # o puxão
        ic.risca(quinas_aberta([(x, y0), (x + (x - 128) * 0.1, y1)]), TINTA, 17)
        ic.risca(quinas_aberta([(x, y0), (x + (x - 128) * 0.1, y1)]), OURO.claro, 6)
    ic.brilho([(25, 164), (25, 144), (28, 128)], 9)
    return ic


def cofre():
    """O cofre: a porta mascarada, com a roda de abrir."""
    ic = Icone(giro=-5, tam=248)
    for x in (44, 172):
        ic.peca(caixa(x, 212, 40, 28, 8), CHUMBO, sombra=8, luz=3)
    ic.peca(caixa(22, 22, 212, 204, 28), CHUMBO, sombra=14, luz=6)
    porta = caixa(44, 44, 168, 160, 16)
    ic.peca(porta, Cor("#C4D2F4", "#8296C8", "#5F72A6", "#434F7E"), sombra=11, luz=5, fora=False)
    with ic.dentro(porta):
        ic.peca(faixa_mascara(32, 224, 86, 48), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 91, 86, 20, (0.5, 0.2), 0.2, 0.2)
    olho(ic, 165, 86, 20, (0.5, 0.2), 0.2, -0.2)
    aro = oval(128, 157, 30)
    bracos = [quinas_aberta([(128 - 40 * c, 157 - 40 * s), (128 + 40 * c, 157 + 40 * s)]) for c, s in ((math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (45, 135))]
    for f, w in ((aro, 21), *((b, 23) for b in bracos)):
        ic.risca(f, TINTA, w)
    for b in bracos:
        ic.risca(b, OURO.sombra, 12)
    ic.risca(aro, OURO.sombra, 11)
    ic.risca(oval(128, 156, 30), OURO.base, 8)
    ic.peca(oval(128, 157, 13), OURO, sombra=4, luz=3, fora=False, linha=4)
    for y in (78, 170):  # as dobradiças
        ic.peca(caixa(30, y - 13, 20, 26, 6), OURO, sombra=5, luz=3, fora=False, linha=5)
    ic.brilho([(54, 34), (76, 33), (100, 33)], 8, (114, 33))
    return ic


def renascer():
    """O renascer: o pombinho mascarado que sai do ovo com a casca de chapéu."""
    ic = Icone(giro=-5, tam=250)
    for s in (-1, 1):
        asa = macia([(128 + s * a, b) for a, b in ((50, 142), (74, 108), (104, 78), (121, 78), (122, 97), (131, 104), (128, 122), (119, 128), (120, 144), (106, 153), (72, 176))])
        ic.peca(asa, POMBO, sombra=9, luz=4)
    cab = macia([(128, 44), (176, 62), (194, 112), (186, 180), (70, 180), (62, 112), (80, 62)])
    ic.peca(cab, POMBO, sombra=12, luz=5)
    with ic.dentro(cab):
        ic.peca(faixa_mascara(48, 208, 106, 48, 7), NOITE, sombra=8, luz=4, fora=False)
    olho(ic, 99, 106, 21, (0.3, -0.2), 0.0)
    olho(ic, 157, 106, 21, (0.3, -0.2), 0.0)
    ic.peca(macia([(104, 134, 0), (128, 124), (152, 134, 0), (128, 164, 0)]), OURO, sombra=6, luz=4, linha=5, fora=False)
    casca = [(46, 158), (68, 176), (92, 154), (116, 178), (140, 156), (164, 178), (188, 154), (210, 160)]
    ovo = macia([(*q, 0) for q in casca] + [(206, 200), (178, 236), (128, 248), (78, 236), (50, 200)])
    ic.peca(ovo, CREME, sombra=14, luz=6)
    for x, y, r in ((92, 206, 9), (164, 212, 12), (132, 226, 6)):
        ic.pinta(oval(x, y, r, r * 0.85), CREME.sombra)
    topo = macia([(70, 66, 0), (88, 24), (128, 6), (168, 24), (186, 66, 0), (166, 54, 0), (148, 72, 0), (128, 54, 0), (108, 72, 0), (90, 54, 0)]).gira(9, 128, 50)
    ic.peca(topo, CREME, sombra=8, luz=5)
    ic.brilho([(64, 214), (62, 200), (62, 186)], 8)
    return ic


def relogio():
    """O relógio: o despertador que não deixa ninguém dormir."""
    ic = Icone(giro=7, tam=248)
    for s in (-1, 1):
        ic.peca(tubo([(128 + s * 52, 208), (128 + s * 72, 236)], 19, reto=True), CHUMBO, sombra=5, luz=3)
        sino = quinas([(-44, 14, 6), (-40, -14, 26), (0, -34, 30), (40, -14, 26), (44, 14, 6)]).move(128 + s * 56, 56).gira(s * 32, 128 + s * 56, 56)
        ic.peca(sino, OURO, sombra=8, luz=5)
    ic.peca(tubo([(128, 56), (128, 26)], 14, reto=True), CHUMBO, sombra=4, luz=2)
    ic.peca(oval(128, 142, 88), VERMELHO, sombra=13, luz=7)
    mostrador = oval(128, 142, 64)
    ic.peca(mostrador, CREME, sombra=0, luz=0, fora=False)
    with ic.dentro(mostrador):
        ic.lua(mostrador, CREME.sombra, 4, 8)
    for a in range(0, 360, 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        ic.risca(quinas_aberta([(128 + 49 * c, 142 + 49 * s), (128 + 53 * c, 142 + 53 * s)]), CHUMBO.base, 9)
    ic.risca(quinas_aberta([(128, 142), (128, 104)]), TINTA, 13)
    ic.risca(quinas_aberta([(128, 142), (158, 156)]), TINTA, 13)
    ic.pinta(oval(128, 142, 10), VERMELHO.base)
    ic.brilho([(50, 136), (56, 112), (70, 92)], 9)
    return ic


def cadeado():
    """O cadeado fechado, gordinho."""
    ic = Icone(giro=-7, tam=246)
    ic.peca(tubo([(74, 140), (74, 84), (92, 44), (128, 30), (164, 44), (182, 84), (182, 140)], 31), ACO, sombra=10, luz=0)
    corpo = caixa(32, 108, 192, 132, 32)
    ic.peca(corpo, OURO, sombra=15, luz=7)
    ic.peca(oval(128, 168, 36), OURO, sombra=0, luz=0, fora=False, linha=5)
    ic.pinta(oval(128, 168, 36), OURO.sombra)
    buraco(ic, 128, 158, 16)
    ic.brilho([(47, 160), (49, 142), (62, 128)], 10, (82, 123))
    return ic


# ------------------------------------------------------------------------------------------------------------------ os sinais

def certo():
    ic = Icone(giro=0, tam=244)
    ic.peca(quinas([(16, 134, 14), (56, 92, 14), (100, 134, 6), (196, 28, 14), (240, 66, 14), (106, 214, 18)]), VERDE, sombra=14, luz=8, grossura=17)
    ic.brilho([(170, 76), (184, 60), (197, 46)], 11)
    return ic


def xis():
    ic = Icone(giro=5, tam=238)
    a, b, c = 40, 100, 14  # metade da grossura (na diagonal), o braço e a quina
    p = [(0, -a), (b - a, -b), (b, -b + a), (a, 0), (b, b - a), (b - a, b), (0, a), (-b + a, b), (-b, b - a), (-a, 0), (-b, -b + a), (-b + a, -b)]
    ic.peca(quinas([(128 + x, 120 + y, 5 if i % 3 == 0 else c) for i, (x, y) in enumerate(p)]), VERMELHO, sombra=13, luz=8, grossura=17)
    ic.brilho([(44, 58), (54, 47), (66, 37)], 11)
    return ic


def mais():
    ic = Icone(giro=-7, tam=240)
    a, b = 34, 100
    p = [(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a)]
    ic.peca(quinas([(128 + x, 120 + y, 5 if i % 3 == 2 else 15) for i, (x, y) in enumerate(p)]), VERDE, sombra=13, luz=8, grossura=17)
    ic.brilho([(106, 66), (107, 48), (114, 34)], 11)
    return ic


def seta():
    """A seta para a direita (a tela gira para os outros lados)."""
    ic = Icone(giro=0, tam=244)
    ic.peca(quinas([(16, 88, 16), (118, 88, 5), (118, 38, 16), (240, 124, 18), (118, 210, 16), (118, 160, 5), (16, 160, 16)]), OURO, sombra=14, luz=8, grossura=17)
    ic.brilho([(33, 112), (50, 104), (76, 103)], 11, (96, 103))
    return ic


def sino():
    """O sino, no meio da badalada."""
    ic = Icone(giro=13, tam=248)
    for s in (-1, 1):
        f = macia([(128 + s * 106, 60), (128 + s * 124, 92), (128 + s * 122, 128)], False)
        ic.contorna(tubo([(128 + s * 106, 60), (128 + s * 124, 92), (128 + s * 122, 128)], 12))
        ic.risca(f, CREME.base, 12)
    ic.peca(oval(128, 218, 26, 24), LARANJA, sombra=8, luz=4)
    ic.peca(oval(128, 30, 18), OURO, sombra=6, luz=4)
    ic.peca(macia([(128, 34), (172, 50), (192, 100), (200, 156), (220, 196, 0), (36, 196, 0), (56, 156), (64, 100), (84, 50)]), OURO, sombra=14, luz=7)
    ic.peca(caixa(26, 176, 204, 34, 16), OURO, sombra=9, luz=6)
    ic.brilho([(76, 134), (80, 100), (94, 70)], 10, (72, 153))
    return ic


def ajuda():
    """A ajuda: o balão com a pergunta."""
    ic = Icone(giro=-5, tam=246)
    balao = macia([(128, 14), (204, 28), (240, 84), (240, 122), (204, 176), (140, 191), (112, 195, 0), (84, 228), (58, 240), (56, 226), (62, 183, 0), (28, 154), (16, 104), (28, 52), (70, 22)])
    ic.peca(balao, AZUL, sombra=14, luz=7)
    q = [(92, 82), (102, 56), (130, 46), (158, 60), (160, 88), (136, 106), (128, 128)]
    ic.risca(macia(q, False), TINTA, 42)
    ic.pinta(oval(128, 163, 22), TINTA)
    ic.risca(macia(q, False), CREME.base, 27)
    ic.pinta(oval(128, 163, 15), CREME.base)
    ic.brilho([(34, 106), (37, 78), (54, 54)], 10)
    return ic


def estrela_do_pacote():
    ic = Icone(giro=-8, tam=246)
    ic.peca(estrela(128, 124, 120, 0.54, 5, 0.2), OURO, sombra=14, luz=8, grossura=18)
    ic.brilho([(84, 104), (106, 94), (117, 66)], 11)
    return ic


def raio():
    ic = Icone(giro=4, tam=248)
    ic.peca(raio_forma(128, 122, 118), OURO, sombra=12, luz=8, grossura=18)
    ic.brilho([(82, 116), (108, 82), (136, 44)], 11)
    return ic


# ------------------------------------------------------------------------------------------------------------------ as duas texturas

def ondas(lado=256):
    """As ondas do calçadão da Praia (a mesma conta do checker/calcadas.py), brancas e recortadas: repetem para os lados e para baixo sem
    emenda. Uma onda no comprimento, duas na altura."""
    n = 8
    y, x = (np.mgrid[0:lado * n, 0:lado * n].astype(np.float32) + 0.5) / (lado * n)
    s = np.sin(2 * np.pi * x)
    arco = np.sign(s) * np.sqrt(np.clip(1 - (1 - np.abs(s)) ** 2, 0, 1))
    faixa = ((y + 0.105 * (0.55 * arco + 0.45 * s)) * 2) % 1.0
    return (np.abs(faixa - 0.5) < 0.25).astype(np.float32).reshape(lado, n, lado, n).mean((1, 3))


def brilho_inclinado(lado=256):
    """A luz que atravessa a faixa do cabeçalho: um risco largo e um fino, deitados para a direita, mais fortes em cima. Encosta em cima e
    embaixo (quem corta é a faixa) e tem folga dos lados."""
    n = 8
    y, x = (np.mgrid[0:lado * n, 0:lado * n].astype(np.float32) + 0.5) / (lado * n)
    u = x + 0.36 * (y - 0.5)  # deitado uns 20 graus
    risco = ((np.abs(u - 0.42) < 0.13) | (np.abs(u - 0.66) < 0.035)).astype(np.float32)
    return (risco * (1.0 - 0.55 * y)).reshape(lado, n, lado, n).mean((1, 3))


TEXTURAS = {"ondas": ondas, "brilho": brilho_inclinado}


ICONES = {
    "menu": menu, "base": base, "golpes": golpes, "loja": loja, "presentes": presentes, "missoes": missoes, "album": album, "quadrilha": quadrilha, "amigos": amigos, "cartao": cartao,
    "garagem": garagem, "dancas": dancas, "ajustes": ajustes, "mochila": mochila, "disputa": disputa,
    "decod_comum": decod_comum, "decod_raro": decod_raro, "decod_epico": decod_epico, "pecas": pecas, "dinheiro": dinheiro, "velocidade": velocidade, "corrida": corrida, "ranking": ranking,
    "mala": mala, "minijogos": minijogos, "guardas": guardas, "ferro_velho": ferro_velho, "cofre": cofre, "renascer": renascer, "relogio": relogio, "cadeado": cadeado,
    "certo": certo, "x": xis, "mais": mais, "seta": seta, "sino": sino, "ajuda": ajuda, "estrela": estrela_do_pacote, "raio": raio,
}


def main(argv):
    pasta = OUT
    if argv and argv[0].startswith("--em="):
        pasta, argv = argv[0][5:], argv[1:]
    nomes = [n for n in ICONES if not argv or n in argv]
    if nomes:
        tr.fotografa({"mi_" + n: ICONES[n]().svg() for n in nomes}, pasta)
    for n in [n for n in TEXTURAS if not argv or n in argv]:  # brancas: a tela escolhe quanto aparece
        alfa = np.clip(TEXTURAS[n]() * 255 + 0.5, 0, 255).astype(np.uint8)
        im = np.full((*alfa.shape, 4), 255, np.uint8)
        im[..., 3] = alfa
        Image.fromarray(im, "RGBA").save(os.path.join(pasta, "mi_" + n + ".png"), optimize=True)
        nomes.append(n)
    print(f"{len(nomes)} em {pasta}")


if __name__ == "__main__":
    main(sys.argv[1:])
