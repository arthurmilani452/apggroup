"""Os móveis das cinco lojinhas novas, dois por loja. Ficam de costas para a parede do fundo, de frente para a porta (-Z): por trás e
por baixo são abertos. O vidro tem o rótulo Vidro (a âncora o deixa translúcido, como nas fachadas).
  Padaria      VitrinePaes 8 x 4 x 3, FornoPadaria 7 x 8 x 4
  Sorveteria   FreezerSorvete 8 x 4 x 3, MesaSorvete 4 x 3 x 4 (com o guarda-sol, 7 de altura)
  Brinquedos   EstanteBrinquedos 8 x 8 x 2,5, TremBrinquedo 8 x 3 x 3
  Arcade       Fliperama 3,5 x 7 x 3,5, MaquinaGarra 5 x 8 x 5
  Relojoaria   RelogioPendulo 3 x 9 x 2,5 (o rótulo Pendulo balança: Sway = "Pendulo:8"), BalcaoRelojoeiro 8 x 4 x 3

Rodar: python3 avenida/art/blender/build_all.py LojinhasMoveis"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
import LojinhasKit as k  # noqa: E402
from LojinhasKit import C, GLASS, METAL, NEON, VIDRO, arco, em  # noqa: E402

LIMITE = 700
VISTA = (-.6, .5, -1)
BRANCO, CREME, TINTA = C("FFFDF5"), C("F2E3C6"), C("23253A")
OURO, LATAO, AMARELO = C("FFC23A"), C("D9AC48"), C("FFC928")
CORAL, AZUL, MADEIRA, CROSTA, MIOLO = C("E8674F"), C("0F5B66"), C("A8713F"), C("D9893B"), C("FFDDA1")
ROSA, TURQUESA, BAUNILHA, CHOCOLATE, CASQUINHA = C("FF6F61"), C("2EC4B6"), C("FFE39A"), C("6B3A23"), C("F0B460")
VERMELHO, AZULAO, VERDE, LARANJA, LATA, ACO = C("E8453C"), C("2F7DD1"), C("4DB65A"), C("FF8A2A"), C("C9D3E2"), C("9AA7BD")
NOITE, ROXO, PINK, CIANO = C("141A40"), C("4B3BA8"), C("FF3EA5"), C("23E5E0")
PEDRA, MUSGO, NOGUEIRA, NOGUEIRA2 = C("2B2F45"), C("5F7D5A"), C("7A4A2C"), C("5A3420")


def movel(nome, sharp=math.radians(55)):
    return lp.Model(nome, limit=LIMITE, view=VISTA, sharp=sharp)


def pronto(m):
    m.pivot()
    return m


def chapa(m, nome, cor, contorno, y0, y1, r=0.0, mat="", base=False):
    """Um tampo deitado: contorno (u, w) visto de cima, de y0 a y1, com a borda de cima chanfrada."""
    k.junta(m, nome, cor, k.shape_placa, em((0, y0, 0), (-90, 0, 0)), mat, contorno=k.ccw([(u, -w) for u, w in contorno]), fundo=y1 - y0, borda=r, costas=base)


def balcao(m, nome, cor, l, y0, y1, w0, w1, canto=.4):
    """O corpo de um balcão visto de cima como um retângulo de cantos da frente redondos, aberto atrás, em cima e embaixo."""
    p = [(-l, w0), *[(-l + canto + canto * math.cos(a), w1 - canto + canto * math.sin(a)) for a in (math.pi, math.pi * .75, math.pi / 2)],
         *[(l - canto + canto * math.cos(a), w1 - canto + canto * math.sin(a)) for a in (math.pi / 2, math.pi / 4, 0)], (l, w0)]
    k.junta(m, nome, cor, k.shape_grade, k.FRENTE, linhas=[[(u, y, w) for u, w in p] for y in (y0, y1)])


# ------------------------------------------------------------------------------------------------- Padaria
def filao(m, pos, l, r, cor=CROSTA, cortes=2):
    """Um pão comprido deitado ao longo de u, com os cortes claros por cima."""
    perfil = [(0, -l), (r * .7, -l * .85), (r, -l * .35), (r, l * .35), (r * .7, l * .85), (0, l)]
    k.junta(m, "Pao", cor, k.shape_torno, em(pos, (0, 0, -90)), perfil=perfil, seg=8)
    for i in range(cortes):  # cada corte é uma tira inclinada que acompanha a casca, um nada acima dela
        u = (i - (cortes - 1) / 2) * l * .5
        a = [(u + du * r + .3 * r * math.cos(math.radians(t)), 1.05 * r * math.sin(math.radians(t)), 1.05 * r * math.cos(math.radians(t))) for du, t in ((-.16, 22), (-.16, 67), (-.16, 112))]
        b = [(x + .3 * r, y, z) for x, y, z in a]
        k.junta(m, "Miolo", MIOLO, k.shape_grade, em(pos), linhas=[a, b], para=(0, 1, .6))


def vitrine_paes():
    m = movel("VitrinePaes")
    balcao(m, "Corpo", CORAL, 3.85, .3, 1.75, -1.5, 1.3, .5)
    balcao(m, "Rodape", AZUL, 3.7, 0, .32, -1.5, 1.15, .45)
    for i in range(5):  # meias-luas claras na frente, como o azulejo da fachada
        k.placa(m, "Azulejo", CREME, arco(0, 0, .55, 0, 180, 5), 1.28, 1.4, pos=((i - 2) * 1.3, .62))
    chapa(m, "Tampo", BRANCO, k.ret(-4, 4, -1.5, 1.45, .5, 2), 1.7, 1.95, .06)
    # o vidro curvo, as laterais, a prateleira e o tampo de cima
    perfil = [(1.3, 1.95), (1.3, 2.9), (1.12, 3.4), (.7, 3.72)]
    k.junta(m, "Vidro", VIDRO, k.shape_grade, k.FRENTE, GLASS, linhas=[[(u, y, w) for w, y in perfil] for u in (-3.65, 3.65)], para=(0, .5, 1))
    for s in (-1, 1):
        k.junta(m, "Lado", CORAL, k.shape_placa, em((s * 3.75, 0, 0), (0, 90, 0)) @ lp.place((0, 0, -.12)), contorno=[(-w, y) for w, y in [*perfil, (-1.5, 3.72), (-1.5, 1.95)]], fundo=.24, costas=True)
    k.caixa(m, "Tampo", BRANCO, -4, 4, 3.68, 4.0, -1.5, .85, .1)
    k.caixa(m, "Prateleira", CREME, -3.65, 3.65, 2.78, 2.9, -1.5, .55)
    # os pães: filões em cima, pãezinhos e sonhos embaixo
    for i in range(3):
        filao(m, ((i - 1) * 2.35, 3.18, -.1), 1.0, .3, cor=(CROSTA, C("C67A2E"), CROSTA)[i])
    for i in range(4):
        u = -2.7 + 1.8 * i
        if i % 2:
            k.torno(m, "Rosca", ROSA if i == 1 else CHOCOLATE, [(.24, .3), (.44, .36), (.58, .2)], (u, 1.95, .5), seg=9, topo=False)
            k.torno(m, "Pao", CROSTA, [(.5, 0), (.6, .2)], (u, 1.95, .5), seg=9, topo=False)
        else:
            k.torno(m, "Pao", CROSTA, [(.5, 0), (.62, .2), (.42, .48), (0, .58)], (u, 1.95, .5), seg=8)
    return pronto(m)


def forno_padaria():
    m = movel("FornoPadaria")
    tijolo, tijolo2, argila = C("C9583F"), C("E0785A"), C("F0C9A0")
    # a bancada, com o nicho da lenha
    k.bloco(m, "Base", AZUL, -3.5, 3.5, 0, .4, -2, 1.75, .08)
    for u0, u1, v0, v1 in ((-3.35, -1.5, .4, 2.6), (1.5, 3.35, .4, 2.6), (-1.5, 1.5, 1.95, 2.6)):
        k.bloco(m, "Base2", CREME, u0, u1, v0, v1, -2, 1.55, 0)
    k.placa(m, "Escuro", C("2E1C18"), k.ret(-1.5, 1.5, .4, 1.95), .2, .3)
    for u, v in ((-.95, .72), (0, .72), (.95, .72), (-.48, 1.25), (.48, 1.25)):
        k.torno(m, "Lenha", MADEIRA, [(.34, .3), (.34, 1.3)], (u, v, 0), seg=7, deitado=True, topo=False)
        k.torno(m, "Lenha2", MIOLO, [(.34, 1.3)], (u, v, 0), seg=7, deitado=True)
    chapa(m, "Bancada", MADEIRA, k.ret(-3.5, 3.5, -2, 2, .35, 2), 2.55, 2.95, .08)
    # o arco de tijolos (meia-lua, a forma da Vila Sol): a abóbada, os tijolos em volta da boca e a brasa lá dentro
    cv = 2.95
    fora, boca = arco(0, 0, 3.15, 0, 180, 12, 3.0), arco(0, .1, 1.5, 0, 180, 12, 1.6)
    k.junta(m, "Abobada", argila, k.shape_grade, em((0, cv, 0)), linhas=[[(u, v, w) for u, v in fora] for w in (1.05, -2)], para=(0, 1, 0))
    k.junta(m, "Abobada", argila, k.shape_grade, em((0, cv, 0)), linhas=[[(u, v, 1.05) for u, v in fora], [(u, v, 1.05) for u, v in arco(0, .1, 1.5, 0, 180, 12, 1.6)]], para=(0, 0, 1))
    for i in range(7):  # os tijolos do arco
        a0, a1 = 180 * i / 7 + 1.6, 180 * (i + 1) / 7 - 1.6
        p = [*arco(0, 0, 2.25, a0, a1, 2), *reversed(arco(0, 0, 1.45, a0, a1, 1))]
        k.placa(m, "Tijolo", tijolo if i % 2 else tijolo2, p, .95, 1.5, borda=.1, pos=(0, cv + .02))
    k.junta(m, "Escuro", C("2E1C18"), k.shape_grade, em((0, cv, 0)), linhas=[[(u, v, w) for u, v in boca] for w in (-.6, 1.05)], para=(0, -1, 0))
    k.placa(m, "Brasa", C("FF9A2E"), [(-1.45, 0), (1.45, 0), *arco(0, .1, 1.45, 0, 180, 8, 1.5)], -.7, -.55, pos=(0, cv), mat=NEON)
    for u, h, l in ((-.75, .8, .36), (0, 1.15, .45), (.75, .7, .34)):  # as chamas
        k.placa(m, "Chama", C("FFE07A"), [(-l, 0), (l, 0), (l * .8, h * .5), (0, h), (-l * .8, h * .5)], -.35, -.2, pos=(u, cv), mat=NEON)
    filao(m, (0, cv + .34, .7), .9, .38, cortes=3)
    # a chaminé
    k.torno(m, "Chamine", tijolo, [(.85, 5.6), (.75, 7.3)], (0, 0, -.7), seg=10, topo=False)
    k.torno(m, "Chapeu", AZUL, [(.8, 7.2), (1.05, 7.35), (1.05, 7.7), (.7, 8.0)], (0, 0, -.7), seg=10)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Sorveteria
def bolinha(m, nome, cor, pos, r=.5, seg=8):
    """Uma bola de sorvete saindo da cuba."""
    k.torno(m, nome, cor, [(r, 0), (r * .92, r * .42), (r * .56, r * .8), (0, r * .94)], pos, seg=seg)


def freezer_sorvete():
    m = movel("FreezerSorvete")
    balcao(m, "Corpo", TURQUESA, 3.85, .35, 2.5, -1.5, 1.35, .6)
    balcao(m, "Rodape", ROSA, 3.75, 0, .37, -1.5, 1.25, .55)
    for i in range(6):  # a frente em leque: losangos de casquinha
        k.placa(m, "Casca", CASQUINHA, [(-.5, 0), (0, -.72), (.5, 0), (0, .72)], 1.33, 1.48, borda=.1, pos=((i - 2.5) * 1.15, 1.4))
    chapa(m, "Tampo", BRANCO, k.ret(-4, 4, -1.5, 1.5, .6, 2), 2.45, 2.7, .06)
    # as bolas de sorvete saindo das cubas: quatro na frente, três atrás
    cores = [("Morango", ROSA), ("Creme", BAUNILHA), ("Menta", C("7FE0C8")), ("Chocolate", CHOCOLATE), ("Uva", C("9B7BE0")), ("Creme", BAUNILHA), ("Morango", ROSA)]
    for i, (nome, cor) in enumerate(cores):
        bolinha(m, nome, cor, ((i - 1.5) * 1.85, 2.68, .45) if i < 4 else ((i - 5) * 1.85, 2.68, -.69), .8)
    # o vidro inclinado, a barra de cima e o casquinho de enfeite
    k.junta(m, "Vidro", VIDRO, k.shape_grade, k.FRENTE, GLASS, linhas=[[(u, 2.7, 1.3), (u, 3.45, 1.1), (u, 3.85, .5)] for u in (-3.8, 3.8)], para=(0, .5, 1))
    for s in (-1, 1):
        k.cano(m, "Barra", BRANCO, [(s * 3.8, 2.6, 1.3), (s * 3.8, 3.45, 1.1), (s * 3.8, 3.85, .5), (s * 3.8, 3.88, -1.4)], .1, seg=5)
    k.cano(m, "Barra", BRANCO, [(-3.8, 3.87, .5), (3.8, 3.87, .5)], .12, seg=6)
    return pronto(m)


def mesa_sorvete():
    m = movel("MesaSorvete", sharp=math.radians(40))
    # o pé e o tampo redondo
    k.torno(m, "Pe", BRANCO, [(1.0, 0), (.9, .18), (.22, .34), (.2, 2.75)], seg=12, topo=False)
    k.torno(m, "Tampo", TURQUESA, [(1.4, 2.66), (1.58, 2.84), (1.48, 3.0)], seg=14, base=True)
    # o guarda-sol em gomos de duas cores, com a franja, e a bolinha
    k.torno(m, "Pe", BRANCO, [(.11, 2.95), (.11, 6.7)], seg=6, topo=False)
    gomos, passos = 8, 2
    for cor, nome, parte in ((ROSA, "Gomo", 0), (BRANCO, "Gomo2", 1)):
        for g in range(parte, gomos, 2):
            linhas = []
            for r, y in ((1.98, 5.42), (2.0, 5.72), (1.35, 6.35), (.12, 6.75)):
                linhas.append([(r * math.cos(a), y - (.0 if y > 5.5 else -.14 * abs(2 * i / passos - 1)), -r * math.sin(a))
                               for i, a in enumerate(2 * math.pi * (g + i / passos) / gomos for i in range(passos + 1))])
            k.junta(m, nome, cor, k.shape_grade, k.FRENTE, linhas=linhas)
            k.junta(m, nome, cor, k.shape_grade, k.FRENTE, linhas=[[(x * .99, y - .02, z * .99) for x, y, z in linhas[j]] for j in (3, 0)])  # o forro
    k.bola(m, "Bolinha", AMARELO, .2, (0, 6.8, 0), seg=6, aneis=4)
    # a taça de sorvete e dois casquinhos no suporte, em cima da mesa
    k.torno(m, "Taca", C("BFE6F2"), [(.3, 3.0), (.08, 3.16), (.42, 3.6)], (.72, 0, .5), seg=8)
    bolinha(m, "Morango", ROSA, (.58, 3.56, .5), .29, 7)
    bolinha(m, "Creme", BAUNILHA, (.92, 3.56, .5), .26, 7)
    k.torno(m, "Prato", BRANCO, [(.52, 3.07)], (-.75, 0, .35), seg=9)
    k.torno(m, "Casca", CASQUINHA, [(.36, 3.07), (.3, 3.3)], (-.75, 0, .35), seg=8, topo=False)
    bolinha(m, "Chocolate", CHOCOLATE, (-.75, 3.28, .35), .32, 8)
    # dois banquinhos redondos
    for s in (-1, 1):
        k.torno(m, "Banco", CASQUINHA, [(.42, 0), (.26, 1.3)], (s * 1.5, 0, -1.05), seg=8, topo=False)
        k.torno(m, "Assento", ROSA, [(.4, 1.26), (.52, 1.42), (.4, 1.6)], (s * 1.5, 0, -1.05), seg=9)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Brinquedos
def ursinho(m, u, y, w, r=.5):
    """Um ursinho sentado: barriga, cabeça, orelhas, focinho e olhos."""
    mel = C("C47F42")
    k.bola(m, "Urso", mel, r, (u, y + r * .92, w), (1, 1, .9), seg=7, aneis=4)
    k.bola(m, "Urso", mel, r * .88, (u, y + r * 2.4, w), seg=8, aneis=4)
    k.meia_bola(m, "Creme", C("FFE0B0"), r * .4, (u, y + r * 2.2, w + r * .62), alto=r * .4, seg=6, aneis=1)
    for s in (-1, 1):
        k.placa(m, "Urso", mel, arco(0, 0, r * .38, 18, 378, 5), w - r * .15, w + r * .2, pos=(u + s * r * .64, y + r * 3.12))
        k.meia_bola(m, "Tinta", TINTA, r * .13, (u + s * r * .32, y + r * 2.6, w + r * .64), alto=r * .2, seg=5, aneis=1)


def estante_brinquedos():
    m = movel("EstanteBrinquedos")
    # a estante em arco (o hangar da Serra Dourada): a moldura, o fundo e as duas prateleiras
    fora = [(-4, 0), (4, 0), (4, 5.9), *arco(0, 5.9, 4, 26, 154, 5, 2.1), (-4, 5.9)]
    dentro = [(-3.55, .55), (3.55, .55), (3.55, 5.8), *arco(0, 5.8, 3.55, 26, 154, 5, 1.72), (-3.55, 5.8)]
    k.junta(m, "Moldura", VERMELHO, k.shape_moldura, k.FRENTE, fora=fora, dentro=dentro, w0=-1.25, w1=1.15, borda=.2, costas=False)
    k.junta(m, "Fundo", C("BFE0F7"), k.shape_leque, k.FRENTE, pontos=[(u, v, -1.2) for u, v in dentro], para=(0, 0, 1))
    for v in (2.55, 4.95):
        k.placa(m, "Prateleira", AMARELO, k.ret(-3.6, 3.6, v - .14, v + .14), -1.2, 1.1)
    k.placa(m, "Prateleira", AMARELO, k.estrela(.55, .25), 1.14, 1.25, pos=(0, 7.42))
    # embaixo: cubos de montar, bola e baldinho
    for u, v, cor, nome in ((-2.85, .55, AZULAO, "Azul"), (-1.75, .55, VERDE, "Verde"), (-2.3, 1.5, LARANJA, "Laranja")):
        k.bloco(m, nome, cor, u - .48, u + .48, v, v + .95, -.6, .5, .1)
        k.torno(m, "Branco", BRANCO, [(.29, .53)], (u, v + .47, 0), seg=4 if nome == "Verde" else 7, deitado=True)
    k.bola(m, "Moldura", VERMELHO, .8, (.35, 1.33, 0), (1, 1, 1), (0, 22, 24), seg=8, aneis=4)
    k.torno(m, "Branco", BRANCO, [(.815, -.15), (.815, .15)], (.35, 1.33, 0), (0, 22, 24), seg=8, topo=False)
    k.torno(m, "Azul", AZULAO, [(.48, .55), (.7, 1.7)], (2.4, 0, 0), seg=8)
    k.cano(m, "Laranja", LARANJA, [(1.75, 1.65, 0), (2.05, 2.2, 0), (2.75, 2.2, 0), (3.05, 1.65, 0)], .08, seg=3)
    # no meio: ursinho, foguete e a pirâmide de argolas
    ursinho(m, -2.3, 2.69, 0, .55)
    k.torno(m, "Branco", BRANCO, [(.32, 2.69), (.46, 3.4), (.3, 4.15), (0, 4.78)], seg=7)
    k.meia_bola(m, "Azul", AZULAO, .2, (0, 3.6, .37), alto=.12, seg=8, aneis=1)
    for s in (-1, 1):
        k.placa(m, "Moldura", VERMELHO, [(s * .3, 0), (s * .78, 0), (s * .32, .75)], -.1, .1, pos=(0, 2.7))
    for i, (cor, nome) in enumerate(((AZULAO, "Azul"), (VERDE, "Verde"), (VERMELHO, "Moldura"))):
        r = .8 - .18 * i
        k.torno(m, nome, cor, [(r * .8, 0), (r, .27), (r * .55, .54)], (2.3, 2.69 + .53 * i, 0), seg=7, topo=False)
    k.torno(m, "Prateleira", AMARELO, [(.33, 4.24), (.26, 4.48), (0, 4.62)], (2.3, 0, 0), seg=7)
    # em cima: o carrinho, o pião e o tambor
    k.placa(m, "Laranja", LARANJA, [(-.95, 0), (.95, 0), (.88, .5), (.45, .55), (.25, 1.0), (-.4, 1.0), (-.6, .52), (-.95, .45)], -.4, .4, pos=(-1.9, 5.27))
    for u in (-2.45, -1.35):
        k.meia_bola(m, "Tinta", TINTA, .27, (u, 5.35, .39), alto=.12, seg=8, aneis=1)
    k.torno(m, "Verde", VERDE, [(0, 5.09), (.78, 5.65), (.1, 6.05), (.08, 6.4)], (.1, 0, 0), seg=7)
    k.torno(m, "Azul", AZULAO, [(.55, 5.09), (.55, 5.72)], (2.0, 0, 0), seg=8, topo=False)
    k.torno(m, "Branco", BRANCO, [(.55, 5.72)], (2.0, 0, 0), seg=8)
    return pronto(m)


def roda(m, u, v, r, seg=9):
    """Roda vermelha com o miolo amarelo, só do lado que se vê (o outro fica para a parede)."""
    k.torno(m, "Caldeira", VERMELHO, [(r, .66), (r, .95)], (u, v, 0), seg=seg, deitado=True)
    k.meia_bola(m, "Cubo", AMARELO, r * .62, (u, v, .94), alto=.14, seg=seg, aneis=1)


def trem_brinquedo():
    """A locomotiva puxa dois vagões para a esquerda de quem olha."""
    m = movel("TremBrinquedo")
    # o trilho
    k.caixa(m, "Trilho", LATA, -4, 4, .16, .28, .62, .78)
    for i in range(5):
        k.bloco(m, "Dormente", MADEIRA, -3.8 + 1.78 * i, -3.32 + 1.78 * i, 0, .18, -1.2, 1.3, 0)
    # a locomotiva: caldeira, cabine, chaminé, sino, farol e limpa-trilhos
    k.bloco(m, "Tinta", TINTA, -3.75, -.95, .62, .98, -.7, .7, 0)
    k.junta(m, "Caldeira", VERMELHO, k.shape_torno, em((-2.75, 1.6, 0), (0, 0, 90)), perfil=[(.72, -.7), (.72, .8), (.5, 1.0)], seg=10)
    k.junta(m, "Cubo", AMARELO, k.shape_torno, em((-2.62, 1.6, 0), (0, 0, 90)), perfil=[(.76, -.1), (.76, .1)], seg=10, topo=False)
    k.bloco(m, "Cabine", AZULAO, -2.1, -1.0, .95, 2.45, -.82, .82, .1)
    k.placa(m, "Janela", C("BFE6F2"), k.ret(-1.85, -1.25, 1.65, 2.2), .8, .87)
    k.bloco(m, "Cubo", AMARELO, -2.35, -.75, 2.42, 2.7, -1.0, 1.05, .1)
    k.torno(m, "Tinta", TINTA, [(.2, 2.1), (.2, 2.5), (.42, 2.98)], (-3.2, 0, 0), seg=7)
    k.torno(m, "Cubo", AMARELO, [(.25, 2.22), (.16, 2.5)], (-2.62, 0, 0), seg=7)
    k.junta(m, "Farol", C("FFF3B0"), k.shape_torno, em((-3.7, 1.6, 0), (0, 0, 90)), NEON, perfil=[(.28, 0), (.2, .18)], seg=8)
    k.junta(m, "Cubo", AMARELO, k.shape_leque, k.FRENTE, pontos=[(-3.7, .9, .7), (-4.0, .3, .5), (-4.0, .3, -.5), (-3.7, .9, -.7)], para=(-1, .3, 0))
    k.junta(m, "Cubo", AMARELO, k.shape_leque, k.FRENTE, pontos=[(-3.7, .9, .7), (-4.0, .3, .5), (-3.6, .3, .7)], para=(0, 0, 1))
    roda(m, -3.2, .68, .4)
    roda(m, -1.75, .8, .52)
    # os dois vagões: um com blocos, o outro com o ursinho
    k.bloco(m, "Tinta", TINTA, -1.0, 3.9, .74, .9, -.2, .2, 0)
    for u, cor, nome in ((.55, VERDE, "Vagao"), (2.9, LARANJA, "Vagao2")):
        k.bloco(m, nome, cor, u - .98, u + .98, .8, 1.6, -.82, .82, .1)
        k.bloco(m, "Cubo", AMARELO, u - 1.04, u + 1.04, 1.55, 1.72, -.88, .9, 0)
        for du in (-.52, .52):
            roda(m, u + du, .62, .35, 8)
    k.bloco(m, "Cabine", AZULAO, -.1, .65, 1.7, 2.4, -.3, .4, .1)
    k.bloco(m, "Caldeira", VERMELHO, .72, 1.3, 1.7, 2.25, -.35, .25, 0)
    k.torno(m, "Vagao", VERDE, [(.42, 2.4), (0, 2.98)], (.27, 0, .05), seg=4)
    ursinho(m, 2.9, 1.66, .05, .39)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Arcade
def fliperama():
    m = movel("Fliperama")
    # as duas laterais, com o perfil clássico, e o miolo mais estreito
    perfil = [(-1.75, 0), (1.3, 0), (1.3, 2.35), (1.72, 2.85), (1.6, 3.25), (.55, 3.6), (.2, 5.35), (.95, 5.75), (.95, 6.75), (.65, 7.0), (-1.75, 7.0)]
    for s in (-1, 1):
        k.junta(m, "Lado", ROXO, k.shape_placa, em((s * 1.58, 0, 0), (0, 90 * s, 0)) @ lp.place((0, 0, -.15)), contorno=k.ccw([(-s * w, y) for w, y in perfil]), fundo=.3, borda=.06, costas=True)
        k.cano(m, "Fio", PINK, [(s * 1.58, y, w) for w, y in ((1.3, .1), (1.3, 2.35), (1.72, 2.85), (1.6, 3.25), (.55, 3.6), (.2, 5.35), (.95, 5.75), (.95, 6.75))], .07, seg=3, mat=NEON)
    dentro = [(1.2, 0), (1.2, 2.4), (1.6, 2.85)]
    k.junta(m, "Frente", NOITE, k.shape_grade, k.FRENTE, linhas=[[(u, y, w) for w, y in dentro] for u in (-1.5, 1.5)], para=(0, 0, 1))
    k.junta(m, "Painel", PINK, k.shape_grade, k.FRENTE, linhas=[[(u, y, w) for w, y in [(1.6, 2.85), (1.5, 3.15), (.42, 3.5)]] for u in (-1.5, 1.5)], para=(0, 1, 1))
    k.junta(m, "Frente", NOITE, k.shape_grade, k.FRENTE, linhas=[[(u, y, w) for w, y in [(.42, 3.5), (.08, 5.4), (.85, 5.72)]] for u in (-1.5, 1.5)], para=(0, 0, 1))
    k.junta(m, "Frente", NOITE, k.shape_grade, k.FRENTE, linhas=[[(u, y, w) for w, y in [(.8, 6.76), (.6, 6.93), (-1.75, 6.93)]] for u in (-1.5, 1.5)], para=(0, 1, 0))
    # a tela: moldura, fundo e um joguinho de nave
    T = k.FRENTE @ lp.place((0, 4.45, .26), (-10.5, 0, 0))
    k.junta(m, "Moldura", TINTA, k.shape_moldura, T, fora=k.ret(-1.48, 1.48, -.95, .95), dentro=k.ret(-1.18, 1.18, -.72, .72), w0=0, w1=.18, borda=.12, costas=False)
    k.junta(m, "Tela", C("1F6BFF"), k.shape_leque, T, NEON, pontos=[(u, v, .04) for u, v in k.ret(-1.2, 1.2, -.74, .74)], para=(0, 0, 1))
    q = .13
    nave = ("0010100", "0111110", "1101011", "1111111", "0100010")
    for j, linha in enumerate(nave):  # o bichinho de pixels, por filas
        i = 0
        while i < len(linha):
            if linha[i] == "1":
                f = i
                while f < len(linha) and linha[f] == "1":
                    f += 1
                k.junta(m, "Pixel", AMARELO, k.shape_leque, T, NEON, pontos=[((x - 3.5) * q, .52 - (j + y) * q, .07) for x, y in ((i, 1), (f, 1), (f, 0), (i, 0))], para=(0, 0, 1))
                i = f
            i += 1
    k.junta(m, "Pixel2", BRANCO, k.shape_leque, T, NEON, pontos=[(-.24, -.6, .07), (.24, -.6, .07), (0, -.3, .07)], para=(0, 0, 1))
    # o painel: manche e botões
    P = k.FRENTE @ lp.place((0, 3.3, 1.0), (18, 0, 0))
    k.torno(m, "Manche", LATA, [(.07, 0), (.07, .5)], (-.75, 0, 0), seg=5, matriz=P, topo=False)
    m.add("Bola", C("FF4B4B"), lp.shape_sphere, P @ lp.place((-.75, .62, 0)), radius=.2, segments=7, rings=4)
    for u, w, cor, nome in ((.15, .1, CIANO, "Botao"), (.6, -.05, AMARELO, "Botao2"), (1.05, .1, BRANCO, "Botao3")):
        k.torno(m, nome, cor, [(.18, 0), (.15, .13)], (u, 0, w), seg=8, matriz=P)
    # o letreiro aceso no alto
    k.placa(m, "Letreiro", CIANO, k.ret(-1.48, 1.48, 5.8, 6.78), .5, .92, mat=NEON)
    k.letras(m, "ARCADE", .52, (0, 6.29, .92), larg=.14, vao=.05, fundo=.04, cor=NOITE, estica=.79, ponta=3, plano=True)
    # a portinha das fichas
    k.placa(m, "Lado", ROXO, k.ret(-.85, .85, .5, 1.8, .15, 1), 1.18, 1.3, borda=.05)
    for u in (-.38, .38):
        k.placa(m, "Ficha", AMARELO, k.ret(u - .16, u + .16, 1.05, 1.5), 1.28, 1.36, mat=NEON)
    return pronto(m)


def maquina_garra():
    m = movel("MaquinaGarra")
    # o gabinete: base, colunas e o alto
    k.bloco(m, "Base", ROXO, -2.45, 2.45, .28, 3.0, -2.5, 2.3, .2)
    k.bloco(m, "Rodape", NOITE, -2.3, 2.3, 0, .3, -2.4, 2.15, 0)
    k.bloco(m, "Fio", CIANO, -2.5, 2.5, 2.9, 3.05, -2.5, 2.36, 0, NEON)
    for s in (-1, 1):
        k.bloco(m, "Coluna", PINK, s * 2.25 - .2, s * 2.25 + .2, 3.0, 6.75, 1.85, 2.26, .06)
        k.bloco(m, "Coluna", PINK, s * 2.25 - .2, s * 2.25 + .2, 3.0, 6.75, -2.5, -2.14, 0)
    k.bloco(m, "Base", ROXO, -2.5, 2.5, 6.7, 7.6, -2.5, 2.4, .2)
    k.bloco(m, "Fio", CIANO, -2.46, 2.46, 6.62, 6.74, -2.45, 2.44, 0, NEON)
    k.placa(m, "Coluna", PINK, k.ret(-1.75, 1.75, 6.65, 8.0, .42, 1), 1.9, 2.42, borda=.08)
    k.placa(m, "Estrela", AMARELO, k.estrela(.55, .25), 2.4, 2.5, pos=(0, 7.32), mat=NEON)
    k.junta(m, "Vidro", VIDRO, k.shape_leque, k.FRENTE, GLASS, pontos=[(u, v, 2.06) for u, v in k.ret(-2.1, 2.1, 3.05, 6.65)], para=(0, 0, 1))
    for s in (-1, 1):
        k.junta(m, "Vidro", VIDRO, k.shape_leque, k.FRENTE, GLASS, pontos=[(s * 2.27, y, w) for y, w in ((3.05, -2.2), (3.05, 1.9), (6.65, 1.9), (6.65, -2.2))], para=(s, 0, 0))
    k.junta(m, "Fundo", C("3A2A86"), k.shape_leque, k.FRENTE, pontos=[(u, v, -2.4) for u, v in k.ret(-2.1, 2.1, 3.0, 6.7)], para=(0, 0, 1))
    # a garra: o trilho, o cabo, a cúpula e três dedos
    k.caixa(m, "Trilho", ACO, -2.1, 2.1, 6.35, 6.55, -.15, .15, 0, METAL)
    k.torno(m, "Garra", ACO, [(.09, 5.6), (.09, 6.4)], (.35, 0, 0), seg=5, mat=METAL, topo=False)
    k.torno(m, "Garra", ACO, [(.42, 5.3), (.42, 5.48), (.1, 5.75)], (.35, 0, 0), seg=7, mat=METAL, base=True)
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.cano(m, "Garra", ACO, [(.35 + .3 * c, 5.35, -.3 * s), (.35 + .78 * c, 5.0, -.78 * s), (.35 + .4 * c, 4.55, -.4 * s)], .08, seg=3, mat=METAL)
    # os prêmios: bichinhos redondos de orelhas
    bichos = (("Bicho1", C("FF8FB0")), ("Bicho2", C("FFD84D")), ("Bicho3", C("7FE0C8")))
    for i, (u, w, r) in enumerate(((-1.33, .55, .7), (0, 1.1, .64), (1.33, .5, .72))):
        nome, cor = bichos[i]
        k.bola(m, nome, cor, r, (u, 3.0 + r * .85, w), seg=8, aneis=4)
        alto = (.62, .34, .3)[i] * r * 1.4  # coelho, gato e urso
        for s in (-1, 1):
            orelha = [(-.2 * r, 0), (.2 * r, 0), (.22 * r, alto * .7), (0, alto), (-.22 * r, alto * .7)]
            k.placa(m, nome, cor, orelha, w - .12, w + .08, pos=(u + s * r * .5, 3.0 + r * 1.55), giro=-s * 16)
            k.meia_bola(m, "Olho", TINTA, r * .14, (u + s * r * .33, 3.0 + r * 1.02, w + r * .8), alto=.12, seg=5, aneis=1)
    # a saída dos prêmios e o painel com o manche e o botão
    k.placa(m, "Estrela2", AMARELO, k.ret(-1.75, .1, .7, 2.05, .25, 1), 2.25, 2.4)
    k.junta(m, "Rodape", NOITE, k.shape_leque, k.FRENTE, pontos=[(u, v, 2.42) for u, v in k.ret(-1.48, -.17, .95, 1.8, .15, 1)], para=(0, 0, 1))
    k.caixa(m, "Estrela2", AMARELO, .55, 2.05, 2.0, 2.3, 2.1, 2.5)
    k.torno(m, "Manche", LATA, [(.07, 2.25), (.07, 2.6)], (1.0, 0, 2.28), seg=4, topo=False)
    k.bola(m, "Bola", C("FF4B4B"), .2, (1.0, 2.66, 2.28), seg=7, aneis=4)
    k.torno(m, "Fio", CIANO, [(.18, 2.28), (.14, 2.42)], (1.6, 0, 2.3), seg=8, mat=NEON)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Relojoaria
def relogio_pendulo():
    m = movel("RelogioPendulo")
    # a base em degraus, o corpo com a porta de vidro e a cabeça com o mostrador
    k.bloco(m, "Pedra", NOGUEIRA2, -1.5, 1.5, 0, .5, -1.25, 1.25, .1)
    k.bloco(m, "Madeira", NOGUEIRA, -1.3, 1.3, .5, 1.75, -1.25, 1.02, .1)
    k.bloco(m, "Pedra", NOGUEIRA2, -1.4, 1.4, 1.7, 1.95, -1.25, 1.12, .06)
    fora, dentro = k.ret(-1.05, 1.05, 1.95, 5.6), k.ret(-.68, .68, 2.3, 5.35)
    k.junta(m, "Madeira", NOGUEIRA, k.shape_moldura, k.FRENTE, fora=fora, dentro=dentro, w0=-1.25, w1=.82, borda=.12, costas=False)
    k.junta(m, "Fundo", C("3B2216"), k.shape_leque, k.FRENTE, pontos=[(u, v, -.55) for u, v in dentro], para=(0, 0, 1))
    k.junta(m, "Latao", LATAO, k.shape_moldura, k.FRENTE, METAL, fora=k.ret(-.74, .74, 2.24, 5.41), dentro=dentro, w0=.72, w1=.88, costas=False)
    k.junta(m, "Vidro", VIDRO, k.shape_leque, k.FRENTE, GLASS, pontos=[(u, v, .74) for u, v in dentro], para=(0, 0, 1))
    k.bloco(m, "Pedra", NOGUEIRA2, -1.4, 1.4, 5.5, 5.8, -1.25, 1.12, .06)
    cabeca = [(-1.3, 5.75), (1.3, 5.75), (1.3, 7.9), *arco(0, 7.9, 1.3, 20, 160, 6, .72), (-1.3, 7.9)]
    k.placa(m, "Madeira", NOGUEIRA, cabeca, -1.25, 1.0, borda=.1)
    k.junta(m, "Latao", LATAO, k.shape_moldura, k.FRENTE, METAL, fora=[(-1.42, 7.75), (1.42, 7.75), (1.42, 7.95), *arco(0, 7.95, 1.42, 20, 160, 6, .82), (-1.42, 7.95)],
            dentro=[(-1.25, 7.78), (1.25, 7.78), (1.25, 7.9), *arco(0, 7.9, 1.25, 20, 160, 6, .68), (-1.25, 7.9)], w0=-1.25, w1=1.14, costas=False)
    for u in (-1.2, 0, 1.2):  # os três pináculos
        k.torno(m, "Latao", LATAO, [(.13, 0), (.2, .16), (0, .42)], (u, 8.58 if u == 0 else 8.1, .5), seg=7, mat=METAL)
    cy = 6.95
    k.torno(m, "Latao", LATAO, [(1.02, .95), (.98, 1.14), (.84, 1.14), (.82, 1.06)], (0, cy, 0), seg=16, mat=METAL, deitado=True, topo=False)
    k.torno(m, "Mostrador", C("FFF3D6"), [(.86, 1.08)], (0, cy, 0), seg=16, deitado=True)
    for i in range(12):
        a = math.radians(30 * i)
        g = i % 3 == 0
        T = em((.69 * math.cos(a), cy + .69 * math.sin(a), 1.1), (0, 0, math.degrees(a) - 90))
        k.junta(m, "Pedra", NOGUEIRA2, k.shape_leque, T, pontos=[(u, v, 0) for u, v in k.ret(*((-.05, .05, -.1, .1) if g else (-.03, .03, -.05, .05)))], para=(0, 0, 1))
    for giro, c, larg, w in ((60, .42, .08, 1.12), (-60, .62, .06, 1.15)):
        k.placa(m, "Tinta", TINTA, [(-larg, -.1), (larg, -.1), (larg * .5, c), (-larg * .5, c)], w, w + .04, pos=(0, cy), giro=giro)
    k.torno(m, "Latao", LATAO, [(.09, 1.1), (.06, 1.24)], (0, cy, 0), seg=6, mat=METAL, deitado=True)
    # o pêndulo (peça própria, balança pelo alto) e os dois pesos
    m.spin("Pendulo", (0, 5.3, -.15), (0, 0, 1))
    k.caixa(m, "Pendulo", LATAO, -.045, .045, 3.1, 5.3, -.19, -.11, 0, METAL)
    k.torno(m, "Pendulo", LATAO, [(.34, -.1), (.42, 0), (.34, .1)], (0, 2.98, -.15), seg=13, mat=METAL, deitado=True)
    k.torno(m, "Pendulo", C("F6D27A"), [(.2, -.03)], (0, 2.98, 0), seg=10, mat=METAL, deitado=True)
    for s in (-1, 1):
        k.torno(m, "Cobre", C("C46F3E"), [(.13, 4.05), (.13, 4.75)], (s * .45, 0, .1), seg=7, mat=METAL, base=True)
        k.torno(m, "Latao", LATAO, [(.02, 4.7), (.02, 5.35)], (s * .45, 0, .1), seg=3, mat=METAL, topo=False)
    return pronto(m)


def balcao_relojoeiro():
    m = movel("BalcaoRelojoeiro")
    balcao(m, "Corpo", PEDRA, 3.8, .3, 2.75, -1.5, 1.3, .35)
    balcao(m, "Rodape", NOGUEIRA2, 3.7, 0, .32, -1.5, 1.2, .35)
    for u in (-2.45, 0, 2.45):  # três almofadas verdes com moldura de latão; no meio, a engrenagem grande
        k.junta(m, "Latao", LATAO, k.shape_moldura, em((u, 1.52, 0)), METAL, fora=k.ret(-1.05, 1.05, -.92, .92), dentro=k.ret(-.92, .92, -.79, .79), w0=1.28, w1=1.42, costas=False)
        k.junta(m, "Painel", MUSGO, k.shape_leque, em((u, 1.52, 1.34)), pontos=[(a, b, 0) for a, b in k.ret(-.95, .95, -.82, .82)], para=(0, 0, 1))
        if u:
            k.placa(m, "Latao", LATAO, [(-.4, 0), (0, -.55), (.4, 0), (0, .55)], 1.32, 1.46, borda=.09, pos=(u, 1.52), mat=METAL)
    k.placa(m, "Latao", LATAO, k.engrenagem(.68, 8), 1.32, 1.48, pos=(0, 1.52), mat=METAL)
    k.torno(m, "Painel", MUSGO, [(.24, 1.5)], (0, 1.52, 0), seg=8, deitado=True)
    chapa(m, "Tampo", NOGUEIRA, k.ret(-4, 4, -1.5, 1.5, .35, 2), 2.7, 3.0, .08)
    k.junta(m, "Painel", MUSGO, k.shape_leque, k.FRENTE, pontos=[(u, 3.02, w) for u, w in k.ret(-1.6, 1.7, -.8, 1.1, .25, 1)], para=(0, 1, 0))
    # em cima: o despertador, o relógio de bolso aberto e uma engrenagem no feltro, e a luminária
    k.torno(m, "Vermelho", C("C93A3A"), [(.42, -.15), (.47, .4), (.38, .5)], (-3.0, 3.5, 0), seg=10, deitado=True, base=True, topo=False)
    k.torno(m, "Mostrador", C("FFF3D6"), [(.385, .495)], (-3.0, 3.5, 0), seg=10, deitado=True)
    k.junta(m, "Tinta", TINTA, k.shape_leque, em((-3.0, 3.5, .51)), pontos=[(-.17, .2, 0), (0, -.06, 0), (.25, .15, 0), (0, .03, 0)], para=(0, 0, 1))
    for s in (-1, 1):
        k.torno(m, "Latao", LATAO, [(.22, 0), (.14, .16), (0, .2)], (-3.0 + s * .28, 3.82, .2), (0, 0, -s * 32), seg=6, mat=METAL)
        k.cano(m, "Vermelho", C("C93A3A"), [(-3.0 + s * .22, 3.2, .3), (-3.0 + s * .32, 3.0, .3)], .07, seg=4)
    k.torno(m, "Latao", LATAO, [(.56, 3.02), (.5, 3.2), (.4, 3.14)], (-.6, 0, .25), seg=11, mat=METAL, topo=False)
    k.torno(m, "Mostrador", C("FFF3D6"), [(.42, 3.15)], (-.6, 0, .25), seg=11)
    k.junta(m, "Tinta", TINTA, k.shape_leque, k.FRENTE @ lp.place((-.6, 3.17, .25), (-90, 0, 0)), pontos=[(-.17, .2, 0), (0, -.06, 0), (.25, .15, 0), (0, .03, 0)], para=(0, 0, 1))
    k.junta(m, "Cobre", C("C46F3E"), k.shape_placa, em((.8, 3.02, .2), (-90, 0, 0)), METAL, contorno=k.engrenagem(.5, 6), fundo=.14, costas=False)
    # a luminária de latão, com a cúpula verde e a luz acesa
    k.torno(m, "Latao", LATAO, [(.5, 3.0), (.1, 3.2)], (3.0, 0, -.5), seg=9, mat=METAL)
    k.cano(m, "Latao", LATAO, [(3.0, 3.15, -.5), (3.0, 3.72, -.65), (2.7, 3.9, -.35), (2.35, 3.84, .1)], .07, seg=4, mat=METAL)
    k.torno(m, "Painel", MUSGO, [(.55, 3.45), (.36, 3.8), (.12, 3.98)], (2.3, 0, .2), seg=11)
    k.junta(m, "Luz", C("FFF0B0"), k.shape_leque, k.FRENTE, NEON, pontos=[(2.3 + u, 3.47, .2 + w) for u, w in arco(0, 0, .5, 0, 360, 9)], para=(0, -1, 0))
    return pronto(m)


MOVEIS = {"VitrinePaes": vitrine_paes, "FornoPadaria": forno_padaria, "FreezerSorvete": freezer_sorvete, "MesaSorvete": mesa_sorvete,
          "EstanteBrinquedos": estante_brinquedos, "TremBrinquedo": trem_brinquedo, "Fliperama": fliperama, "MaquinaGarra": maquina_garra,
          "RelogioPendulo": relogio_pendulo, "BalcaoRelojoeiro": balcao_relojoeiro}


def build():
    return [f() for f in MOVEIS.values()]


if __name__ == "__main__":
    lp.run(build)
