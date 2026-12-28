"""A PÉ DE VENTO (em inglês, WINDFOOT), a loja de tênis da zona 4: tênis tão rápidos que fogem sozinhos, e um caracol que finalmente ganha corrida.

  TelhadoTenis     o tênis gigante de couro decolando na ponta do pé, com as asinhas (AsaA e AsaB balançam) e o caracol piloto, de máscara, no cano
  FachadaTenis     a parede é o lado de um tênis: a sola de borracha embaixo, o couro com o cadarço cruzado nos ilhoses, o toldo e o nome ao vento
  SalaTenis        a pista de corrida entra pela porta, sobe a parede do fundo e anda no teto, com as pegadas do tênis que fugiu (ele ainda está lá em
                   cima); a torre de caixas (o ratinho de meia na cabeça mora numa), a rampa de skate e o pódio pintado; o fio que atravessa a loja, com o pombo que tomou conta dele
  MesaoTenis       o balcão é uma caixa de sapato gigante, amarrada com cadarço
  VivoTenis        o par de tênis pendurado no fio pelo cadarço (Par gira)
  ParedeTenis      a parede dos modelos que ninguém devia comprar: a pantufa, o chinelo, o de dentes...
  ProvadorTenis    o banco do provador, com a melhor cliente da loja: a centopeia
  CadarcoNeon, TenisFoguete, TenisDiamante   os três itens (o rótulo é um só, Item: giram no pedestal)

Pedido do dono (27/12): a Cidade Neon brilhava demais. Aqui a cor é do couro e da borracha; de Neon só a lâmpada dentro do vidro e um fio fino e apagado.

Rodar: python3 avenida/art/blender/build_all.py LojaTenis"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
from LojasNovasKit import BALCAO_D, METAL, NEON, TINTA, H, X, Z0, Z1, Casca, faixa, fk, globo, oval, parede, passo, rect, roda, rua, soft, volta  # noqa: E402
from LojaFosseis import cano, chapa, espinho, folha, fundo_da_tampa, relevo, sg  # noqa: E402

LOJA = "Tenis"
rgb = lp.rgb
# A loja fica na calçada da sombra e a Cidade Neon é sempre fim de tarde: a tinta da rua e a das paredes de dentro é clara no papel para chegar com a
# cor inteira no jogo (é tinta, não é luz). O balcão, os móveis e os itens ficam embaixo da lâmpada e usam as mesmas cores, um tom mais fechado (as "F").
INDIGO, INDIGO2, NOITE = rgb(72, 64, 132), rgb(48, 42, 96), rgb(34, 28, 66)
CORAL, CORALF, CORAL2 = rgb(255, 122, 92), rgb(226, 90, 68), rgb(172, 56, 54)
CREME, CREMEF, DENTE = rgb(255, 240, 208), rgb(240, 218, 180), rgb(252, 242, 216)
MENTA, MENTAF = rgb(140, 232, 202), rgb(98, 190, 164)
MENTA2, MENTA2F = rgb(92, 196, 174), rgb(46, 124, 118)
AMARELO, AMARELOF = rgb(255, 203, 88), rgb(246, 184, 66)
VIOLETA, VIOLETAF = rgb(112, 86, 200), rgb(128, 102, 196)
LILAS, LILASF = rgb(210, 198, 246), rgb(188, 174, 226)
LESMA, PISTA = rgb(255, 222, 152), rgb(236, 114, 88)
MURO, PLACA = rgb(108, 205, 182), rgb(74, 60, 150)  # a parede de fora e o fundo do nome
PISO, PAREDE, COURO_PAREDE, FORRO = rgb(232, 180, 120), rgb(180, 166, 240), rgb(140, 120, 214), rgb(150, 138, 214)
FIO = rgb(48, 134, 116)  # o fio de Neon, apagado de propósito


# ------------------------------------------------------------------------------------------------- o tênis
# cada volta: (altura, calcanhar, bico, meia largura); a sola tem uns 10 de comprimento e o bico olha para +x
SOLA = ((.0, -3.5, 6.1, 1.7), (.3, -3.8, 6.55, 2.0), (1.2, -3.78, 6.6, 2.0), (1.42, -3.58, 6.32, 1.82))
COURO = ((1.36, -3.52, 6.2, 1.78), (2.3, -3.46, 5.98, 1.76), (3.1, -3.4, 5.15, 1.66), (3.8, -3.36, 3.7, 1.54), (4.9, -3.3, 2.1, 1.46), (6.6, -3.3, 1.2, 1.4), (8.4, -3.5, 1.05, 1.46))
GOLA = ((8.95, -3.48, 1.0, 1.44), (9.15, -3.2, .75, 1.22), (8.3, -3.0, .5, 1.05))
BAIXO = ((1.36, -3.52, 6.2, 1.78), (2.3, -3.46, 5.98, 1.76), (3.1, -3.4, 5.1, 1.66), (3.75, -3.36, 3.4, 1.5), (4.6, -3.36, 1.5, 1.4))  # o de cano baixo
GOLA_BAIXA = ((5.0, -3.3, 1.2, 1.36), (5.08, -3.05, .95, 1.14), (4.5, -2.9, .7, 1.0))
# o de poucos triângulos, para o tênis pequeno (o par no fio, o da mão do vendedor)
SOLA_LEVE = ((.0, -3.75, 6.5, 1.95), (1.4, -3.6, 6.3, 1.85))
COURO_LEVE = ((1.36, -3.52, 6.2, 1.78), (2.9, -3.4, 5.4, 1.68), (4.3, -3.34, 2.8, 1.5), (7.2, -3.4, 1.15, 1.44))
GOLA_LEVE = ((7.3, -3.1, .8, 1.14), (6.6, -2.95, .6, 1.0))
BAIXO_LEVE = ((1.36, -3.52, 6.2, 1.8), (2.5, -3.46, 5.75, 1.74), (3.7, -3.36, 3.3, 1.52), (4.7, -3.36, 1.4, 1.38))  # e o de corrida, de cano baixo
GOLA_BAIXA_LEVE = ((4.95, -3.05, 1.0, 1.12), (4.3, -2.9, .75, 1.0))


def ponto(volta_, t, fora=0.0):
    """O ponto da volta no ângulo t (radianos; 0 = o bico, 90 graus = quem olha da rua), `fora` studs para fora do couro."""
    y, x0, x1, w = volta_
    c, s = math.cos(t), math.sin(t)
    x = (x0 + x1) / 2 + ((x1 - x0) / 2 + fora) * sg(c, .85)
    fino = .8 + .2 * max(0.0, min(1.0, (x - x0) / 5.5))  # o calcanhar é mais estreito
    return (x, y, (w * fino + fora) * sg(s, .8))


def altura(couro, y):
    """A volta do couro numa altura qualquer."""
    for a, b in zip(couro, couro[1:]):
        if y <= b[0]:
            t = max(0.0, (y - a[0]) / (b[0] - a[0]))
            return tuple(p + (q - p) * t for p, q in zip(a, b))
    return couro[-1]


def tenis(k, cor, rotulo=None, n=12, baixo=False, lacos=4, tampa=True, leve=False, nomes=None):
    """Um tênis inteiro. cor: couro, sola, bico, lingua, salto, dentro e laco (o que faltar sai na cor do couro). rotulo: um nome só para tudo (item,
    peça que gira); nomes: um para cada parte. leve: o de poucos triângulos. Devolve as voltas do couro, para pregar coisa em cima."""
    if leve:
        sola, couro, gola = (SOLA_LEVE, BAIXO_LEVE, GOLA_BAIXA_LEVE) if baixo else (SOLA_LEVE, COURO_LEVE, GOLA_LEVE)
    else:
        sola, couro, gola = (SOLA, BAIXO, GOLA_BAIXA) if baixo else (SOLA, COURO, GOLA)
    nome = lambda p: rotulo or (nomes or {}).get(p) or p.capitalize()  # noqa: E731
    tom = lambda p: cor.get(p, cor["couro"])  # noqa: E731
    ts = [2 * math.pi * i / n for i in range(n)]

    def tira(a, b, de):
        pa, pb, por = [ponto(a, t) for t in ts], [ponto(b, t) for t in ts], {}
        for i in range(n):
            j, g = (i + 1) % n, (i + .5) * 360 / n
            por.setdefault(de(min(g, 360 - g)), []).append([pa[j], pa[i], pb[i], pb[j]])
        for p, loops in por.items():
            k.faces(nome(p), tom(p), loops)

    for a, b in zip(sola, sola[1:]):
        tira(a, b, lambda g: "sola")
    if tampa:
        k.faces(nome("sola"), tom("sola"), [[ponto(sola[0], t) for t in ts]])
    for i, (a, b) in enumerate(zip(couro, couro[1:])):
        def de(g, i=i):
            if g < 48:
                return "bico" if i < (1 if leve else 2) else "lingua"
            return "salto" if g > 132 and (leve or i < 3 or i == len(couro) - 2) else "couro"
        tira(a, b, de)
    tira(couro[-1], gola[0], lambda g: "salto" if g > 132 else "couro")
    if not leve:
        tira(gola[0], gola[1], lambda g: "couro")
    tira(gola[-2], gola[-1], lambda g: "dentro")
    k.faces(nome("dentro"), tom("dentro"), [[ponto(gola[-1], t) for t in ts][::-1]])
    # os cadarços atravessados: uma cumeeira por cima da língua
    y0, y1 = (3.1, 4.3) if baixo else (3.2, 6.2) if leve else (3.3, 7.6)
    for i in range(lacos):
        y = y0 + (y1 - y0) * i / max(1, lacos - 1)
        m, c, b = altura(couro, y), altura(couro, y + .24), altura(couro, y - .2)
        gs = [math.radians(360 / n * i) for i in range(-int(62 * n / 360), int(62 * n / 360) + 1)]  # nas mesmas quinas do couro: o cadarço não flutua
        k.faces(nome("laco"), tom("laco"), [q for g, h in zip(gs, gs[1:]) for q in ([ponto(b, h, .01), ponto(b, g, .01), ponto(m, g, .2), ponto(m, h, .2)], [ponto(m, h, .2), ponto(m, g, .2), ponto(c, g, .01), ponto(c, h, .01)])])
    return couro


def fita(k, label, cor, pontos, larg):
    """Uma fita solta ao vento: a linha de pontos com a largura no z, vista dos dois lados."""
    a = [(x, y, z - larg / 2) for x, y, z in pontos]
    b = [(x, y, z + larg / 2) for x, y, z in pontos]
    folha(k, label, cor, [[b[i], b[i + 1], a[i + 1], a[i]] for i in range(len(pontos) - 1)])


def laco_gordo(k, label, cor, r=.15, seg=4):
    """O laço de frente para +z, de cadarço redondo e grosso: as alças e as pontas são cano, então ele se lê de qualquer lado."""
    for l in (-1, 1):
        cano(k, label, cor, [(l * x, y, z) for x, y, z in ((.05, .0, .02), (.75, .62, .1), (1.45, .78, .06), (1.72, .3, .0), (1.2, -.1, .04), (.05, .0, .1))], [r * .8, r, r * 1.1, r * 1.1, r, r * .8], seg, (False, False))
        cano(k, label, cor, [(l * .05, .0, .05), (l * .5, -.7, .12), (l * .72, -1.4, .02)], [r * .9, r, r * .8], seg, (False, True))
    k.ball(label, cor, .3, pos=(0, 0, .08), seg=6, rings=3)


PENAS = ((-6.0, 4.6), (-5.5, 2.75), (-4.3, 1.25), (-2.7, .15))  # as pontas das penas compridas, de cima para baixo


def asa(k, label, frente=CREME, tras=MENTA, costas=True, rasa=False, lado=1):
    """A asa de frente para +z, com a raiz na origem, aberta para trás (-x; lado=-1: para +x) e para cima: a camada comprida atrás e a curta na frente.
    rasa: a da frente é só tinta. Nunca com escala negativa: ela vira a peça do avesso."""
    def camada(p, z, fundo, cor, borda, costas):
        o = [(.7, -.35), (1.0, .55), (.4, 1.5), (-1.6 * p, 2.9 * p), (-3.9 * p, 4.3 * p)]
        pts = [(x * p, y * p) for x, y in PENAS]
        for i, (x, y) in enumerate(pts):
            g = math.atan2(y - .2, x - .4)
            ux, uy = math.cos(g) * p, math.sin(g) * p  # a ponta da pena é redonda
            o += [(x - ux * .3 + uy * .46, y - uy * .3 - ux * .46), (x + ux * .28, y + uy * .28), (x - ux * .3 - uy * .5, y - uy * .3 + ux * .5)]
            if i + 1 < len(pts):
                o.append(((x + pts[i + 1][0]) / 2 * .8, (y + pts[i + 1][1]) / 2 * .8 + .05))
        o.append((-.6, -.45))
        o = [(x * lado, y) for x, y in o]
        if fundo:
            chapa(k, label, cor, o, fundo, borda, z=z)
        else:
            k.decal(label, cor, nk.ccw(o), z=z)
        if costas:
            k.at((0, 0, z), (0, 180, 0)).decal(label, cor, nk.ccw([(-x, y) for x, y in o]), z=0)

    camada(1.0, -.18, .34, tras, .0, costas)
    camada(.62, .2 if rasa else .14, 0 if rasa else .36, frente, .14, False)


def caracol(k, piloto=True, n=7, lados=(-1, 1)):
    """O caracol de máscara, dono da loja, da cintura para cima, de frente para +z: a casca nas costas, o pescoço, os olhos de antena, o cachecol."""
    # a casca, em pé atrás dele, com o caracol pintado dos dois lados
    c = k.at((0, 1.15, -1.25), (0, 0, 0))
    c.ball("Casca", VIOLETA, 1.0, scale=(1.0, 1.55, 1.6), seg=8, rings=5)
    for l in lados:
        q = c.at((0, 0, 0), (0, l * 90, 0))
        linha = []
        for i in range(11):
            a, r = math.radians(-40 + 58 * i), 1.28 - .112 * i
            linha.append((r * math.cos(a), r * math.sin(a), 1.02 * math.sqrt(max(0.0, 1 - (r / 1.6) ** 2)) + .05, .13 + .07 * r))
        q.faces("Espiral", LILAS, [[(xa * (1 - wa), ya * (1 - wa), za + .05), (xa * (1 + wa), ya * (1 + wa), za - .02), (xb * (1 + wb), yb * (1 + wb), zb - .02), (xb * (1 - wb), yb * (1 - wb), zb + .05)]
                                   for (xa, ya, za, wa), (xb, yb, zb, wb) in zip(linha, linha[1:])])
    # o pescoço e a cabeça
    cano(k, "Lesma", LESMA, [(0, -1.2, -.7), (0, .3, -.1), (0, 1.35, .22)], [.8, .66, .52], n)
    h = k.at((0, 1.75, .35))
    h.ball("Lesma", LESMA, 1.0, scale=(.78, .62, .74), seg=n + 1, rings=5)
    h.at((0, -.16, .7), (-6, 0, 0)).decal("Mascara", CORAL2, [(-.34, .1), (-.2, -.1), (0, -.17), (.2, -.1), (.34, .1), (0, -.02)], z=.03)
    for l in (-1, 1):
        cano(h, "Lesma", LESMA, [(l * .3, .4, .08), (l * .44, 1.1, .12)], [.17, .15], 4)
        o = h.at((l * .46, 1.42, .14), (0, l * 6, 0))
        o.ball("Mascara", TINTA, .46, seg=6, rings=3)
        o.decal("Dente", DENTE, oval(.34, .36, 9), z=.42)
        o.decal("Mascara", TINTA, oval(.16, .18, 7, -l * .06, -.02), z=.45)
    h.faces("Mascara", TINTA, [[(-.3, 1.3, .42), (.3, 1.3, .42), (.3, 1.6, .42), (-.3, 1.6, .42)]])
    # o cachecol, com as pontas no vento
    if piloto:
        roda(k.at((0, 1.12, .16), (12, 0, 0)), "Cachecol", AMARELO, [(.52, -.2), (.76, .0), (.56, .22)], n)
        for y, d in ((1.2, .0), (.95, .28)):
            fita(k.at((.45, y, -.1), (0, 64 + 40 * d, 0)), "Cachecol", AMARELO, [(0, 0, 0), (.7, .3, 0), (1.5, .12, 0), (2.3, .5 + d, 0)], .4)
    return h


# ------------------------------------------------------------------------------------------------- o telhado
COR_GIGANTE = dict(couro=CORAL, sola=CREME, bico=CREME, lingua=AMARELO, salto=MENTA2, dentro=INDIGO2, laco=CREME)


def telhado():
    m = nk.telhado(LOJA)
    F = rua(m)
    k = F.at((1.9, 1.24, 2.4), (0, 0, -13), 1.09)  # na ponta do pé, com o calcanhar no ar
    k = k.at((-1.2, 0, 0), (0, -27, 0))  # o bico meio virado para a rua: dá para ver a biqueira e o lado ao mesmo tempo
    asas = (("AsaA", (-1.7, 5.2, 1.42), (-12, 22, 2), 1.2), ("AsaB", (-1.4, 5.7, -1.42), (12, -14, -9), 1.08))
    for label, p, g, _ in asas:
        q = k.at(p, g)
        eixo = (q.M.to_3x3() @ Vector((0, 0, 1))).normalized()
        m.spin(label, tuple(q.spot(0, 0, 0)), tuple(eixo))
    couro = tenis(k, COR_GIGANTE, n=14, lacos=4)
    for label, p, g, e in asas:
        asa(k.at(p, g, (e, e, 1.1)), label, rasa=label == "AsaB")  # a de trás só mostra a ponta: a camada da frente dela é tinta
    # a listra da sola, os ilhoses e o pesponto, do lado da rua
    gs = [2 * math.pi * i / 14 for i in range(-3, 8)]  # as mesmas quinas da sola: a listra não afunda nela
    lista = [altura(SOLA, y) for y in (.52, .86)]
    k.faces("Listra", CORAL, [[ponto(lista[0], b, .03), ponto(lista[0], a, .03), ponto(lista[1], a, .03), ponto(lista[1], b, .03)] for a, b in zip(gs, gs[1:])])
    for i in range(5):
        y = 3.3 + 4.3 * i / 4
        x, y, z = ponto(altura(couro, y), math.radians(64), .05)
        k.at((x, y, z), (0, 28, 0)).decal("Ilhos", INDIGO2, oval(.2, .2, 6), z=.02)
    # a língua, que sai por cima, e o laço soprado pelo vento
    chapa(k.at((.62, 8.0, 0), (30, 90, 0)), "Lingua", AMARELO, soft(rect(1.9, 2.9, 0, .75), .6, 2), .62, .22)
    k.at((.55, 8.1, .0), (0, 90, 0)).decal("Lingua", AMARELO, rect(1.7, 1.0, 0, .3))
    laco_gordo(k.at((1.3, 7.45, .78), (0, 24, -8), 1.2), "Laco", CREME, .19)
    # o piloto
    caracol(k.at((-1.25, 8.95, 0), (0, 40, 8), .98), lados=(-1,))
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a fachada
def cadarco_cruzado(k, a, b, y0, y1, n, z=.0, r=.11):
    """O cadarço em xis entre duas fileiras de ilhoses, num painel de couro virado para +z."""
    us = passo(a, b, n)
    for y in (y0, y1):
        for u in us:
            k.decal("Ilhos", PLACA, oval(.2, .2, 6, u, y), z=z + .01)
    for i in range(n):
        for (ya, yb), zz in zip(((y0, y1), (y1, y0)), (.05, .09)):
            p, q = Vector((us[i], ya)), Vector((us[i + 1], yb))
            d = (q - p).normalized()
            o = Vector((-d.y, d.x)) * r
            k.decal("Laco", CREME, nk.ccw([tuple(p - o - d * .05), tuple(q - o + d * .05), tuple(q + o + d * .05), tuple(p + o - d * .05)]), z=z + zz)


def fachada():
    m = nk.fachada(LOJA)
    F = rua(m)
    fk.parede(m, MURO)
    w = fk.FUNDO - .1
    for s in (-1, 1):
        a, b = sorted((s * 5.0, s * 18.0))
        # a sola de borracha, com a listra
        faixa(F, "Sola", CREME, a, b, [(0, w + .3), (.14, w + .44), (.86, w + .44), (1.0, w + .3), (1.0, w)])
        for u, v in ((a, -1), (b, 1)):
            if abs(u) > 17:
                F.faces("Sola", CREME, [[(u, 0, w), (u, 0, w + .3), (u, .14, w + .44), (u, .86, w + .44), (u, 1.0, w + .3), (u, 1.0, w)][::v]])
        F.faces("Listra", CORAL, [[(a, .38, w + .46), (b, .38, w + .46), (b, .64, w + .46), (a, .64, w + .46)]])
        # o couro, com o cadarço cruzado
        c, d = sorted((s * 6.1, s * 16.9))
        chapa(F.at(((c + d) / 2, 1.72, w)), "Couro", CORAL, soft(rect(d - c, 1.36), .4, 2), .16, .07)
        cadarco_cruzado(F, c + .55, d - .55, 1.36, 2.1, 7, w + .17)
    fk.vitrine(m, AMARELO, canto=1.4, passos=3)
    fk.portal(m, CORAL)
    fk.cornija(m, CREME)
    fk.toldo(m, [CORAL, CREME], 9, perfil=fk.quarto(3), nomes=("Toldo", "Toldo2"), franja=lambda i, meia: fk.meia_lua(meia * .97, .56, 6))
    # a placa inclinada para a frente, com os riscos do vento e a asinha
    w1 = fk.PLACA_W
    fk.placa(m, "Placa", PLACA, soft([(-12.0, -1.3), (11.0, -1.3), (12.0, 1.3), (-11.0, 1.3)], .55, 2), w1 - .45, w1, borda=.12, pos=(0, fk.PLACA_V))
    P = F.at((0, fk.PLACA_V, w1))
    for y, a, b in ((.52, -11.0, -9.1), (.0, -10.9, -9.45), (-.5, -11.25, -9.3)):
        P.decal("Menta", MENTA, [(a, y - .03), (b, y - .13), (b + .14, y), (b, y + .13), (a, y + .03)], z=.05)
    nk.nome(m, "PÉ DE VENTO", "WINDFOOT", "TitanOne-Regular", 1.6, DENTE, CORAL2, largura=17.2, estica=1.1, espaco=1.04, inclina=.16, pos=(.1, -.1), fundo=.3, recuo=.1, grossura=0, tol=.022, tol_borda=.07)
    asa(P.at((10.75, -.72, .08), (0, 0, 0), (.265, .265, .4)), "Asinha", costas=False, rasa=True, lado=-1)
    P.faces("Fio", FIO, [[(-8.4, -1.08, .06), (8.3, -1.08, .06), (8.6, -1.02, .06), (-8.4, -1.04, .06)]], NEON)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a sala
CURVA = 1.5  # o raio com que a pista sobe a parede e vira no teto
LARGO = 3.5  # metade da pista


def solado(k, label, cor, s=1.0, y=None, z=0.0):
    """A pegada de tênis: a frente e o salto. y: deitada no chão, com o bico para +z; sem y: pintada em pé, com o bico para cima."""
    for o in ([(-.34, -.1), (.34, -.1), (.46, .5), (.36, 1.05), (0, 1.25), (-.36, 1.05), (-.46, .5)], [(-.3, -.9), (.3, -.9), (.34, -.32), (-.34, -.32)]):
        o = [(px * s, py * s) for px, py in o]
        if y is None:
            k.decal(label, cor, o, z=z)
        else:
            k.flat(label, cor, o, y=y)


def pista(k):
    """A pista entra pela porta, passa por baixo do balcão, sobe a parede do fundo e volta pelo teto até a rua."""
    e = .05
    linha = [(Z0 - .3, e), (Z1 - CURVA, e)]
    linha += [(Z1 - CURVA + (CURVA - e) * math.sin(a), CURVA - (CURVA - e) * math.cos(a)) for a in (math.pi / 8 * i for i in range(1, 5))]
    linha += [(Z1 - CURVA + (CURVA - e) * math.cos(a), H - CURVA + (CURVA - e) * math.sin(a)) for a in (math.pi / 8 * i for i in range(0, 5))]
    linha.append((Z0, H - e))

    def tira(label, cor, x0, x1, fora):
        # `fora` = quanto a tinta sai da pista, para dentro da sala
        pts = []
        for i, (z, y) in enumerate(linha):
            za, ya = linha[max(0, i - 1)]
            zb, yb = linha[min(len(linha) - 1, i + 1)]
            d = math.hypot(zb - za, yb - ya)
            pts.append((z - (yb - ya) / d * fora, y + (zb - za) / d * fora))
        k.faces(label, cor, [[(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)][::-1] for (za, ya), (zb, yb) in zip(pts, pts[1:])])

    tira("Pista", PISTA, -LARGO, LARGO, 0)
    for x in (-LARGO + .12, -LARGO / 3, LARGO / 3, LARGO - .12):
        tira("Risco", CREME, x - .1, x + .1, .025)
    # a largada, com os números das raias, e a chegada quadriculada na frente do balcão
    for x, algarismo in ((2.33, ((0, 0, .26, 1.2),)), (0, ((0, .48, .8, .24), (.28, .24, .24, .5), (0, 0, .8, .24), (-.28, -.24, .24, .5), (0, -.48, .8, .24))),
                         (-2.33, ((0, .48, .8, .24), (0, 0, .8, .24), (0, -.48, .8, .24), (.28, 0, .24, 1.2)))):
        q = k.at((x, 0, 2.6), (0, 180, 0))
        for i, (u, v, a, b) in enumerate(algarismo):
            q.flat("Risco", CREME, rect(a, b, u, v), y=.075 + .004 * i)
    k.flat("Risco", CREME, rect(2 * LARGO - .44, .26, 0, 3.9), y=.078)
    lado = (2 * LARGO - .44) / 10
    for i in range(10):
        for j in range(2):
            k.flat("Risco" if (i + j) % 2 else "Fundo", CREME if (i + j) % 2 else NOITE, rect(lado, lado, -LARGO + .22 + lado * (i + .5), 11.4 + lado * j), y=.1)  # por cima dos riscos das raias (.075), com folga


def fujao(k):
    """O tênis que fugiu: as pegadas no chão, na parede e no teto, e ele lá em cima, de asas abertas, ainda correndo."""
    p = parede(k, "fundo").at((0, 0, .08))
    for i, (u, v) in enumerate(((2.75, 3.2), (1.95, 4.4), (2.7, 5.6))):
        solado(p.at((u, v, .0), (0, 0, -6 if i % 2 else 6)), "Fundo", NOITE, .62)
    t = p.at((2.33, 8.0, .02), (0, 0, 3)).at((0, 0, 0), (90, 0, 90), .37).at((0, 0, 0), (0, 0, 0), (1, .6, 1))  # a sola na parede e o bico para cima
    for l in (-1, 1):
        asa(t.at((-1.3, 3.2, l * 1.3), (l * 72, 0, -16)).at((0, 0, 0), (0, 180 if l > 0 else 0, 0), .86), "Asinha", costas=False, lado=-l)
    tenis(t, dict(couro=AMARELO, sola=CREME, bico=CREME, lingua=CORAL, salto=CORAL, dentro=NOITE, laco=CREME), n=10, baixo=True, lacos=3, tampa=False)
    for i, (x, z) in enumerate(((-.7, 22.6), (.6, 20.7), (-.6, 18.7), (.7, 16.8), (-.5, 14.6), (.6, 12.5))):
        q = k.at((x, H - .1, z), (180, 0, 0))
        solado(q, "Fundo", NOITE, .62, y=0)
    # no chão: ele deu a volta na loja inteira antes de achar a parede
    for passos in (((4.3, 4.6), (6.2, 5.3), (8.1, 5.2), (10.0, 5.6), (12.0, 6.1), (13.6, 7.6), (14.0, 9.6), (13.7, 11.6), (12.6, 13.3), (10.8, 14.2)), ((-4.4, 11.9), (-6.3, 12.9), (-8.3, 13.3), (-10.3, 13.7), (-12.2, 13.0), (-13.7, 11.6), (-14.0, 9.6))):
        for i, (x, z) in enumerate(passos):
            xb, zb = passos[i + 1] if i + 1 < len(passos) else (2 * x - passos[i - 1][0], 2 * z - passos[i - 1][1])
            g = math.degrees(math.atan2(xb - x, zb - z))
            solado(k.at((x, 0, z), (0, g, 0)).at((.42 if i % 2 else -.42, 0, 0)), "Vento", LILAS, .58, y=.055)
    for x in (-10.5, 10.5):  # a roda de largada de cada pedestal
        n = 18
        o, d = [[(x + r * math.cos(2 * math.pi * i / n), 9.5 + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for r in (2.75, 2.45)]
        k.faces("Risco", CREME, [[(d[i][0], .07, d[i][1]), (d[(i + 1) % n][0], .07, d[(i + 1) % n][1]), (o[(i + 1) % n][0], .07, o[(i + 1) % n][1]), (o[i][0], .07, o[i][1])] for i in range(n)])


def bandeirinhas(k, lado, a, b, vaos, por, y=11.6, cai=.7):
    """O varal de bandeirinhas de corrida, em `vaos` barrigas com `por` bandeiras cada."""
    w = parede(k, lado)
    cores = (("Tampa", AMARELO), ("Listra", CORAL), ("Meia", MENTA), ("Risco", CREME))
    for j in range(vaos):
        u0, u1 = a + (b - a) * j / vaos, a + (b - a) * (j + 1) / vaos
        pts = [(u0 + (u1 - u0) * i / por, y - cai * 4 * (i / por) * (1 - i / por)) for i in range(por + 1)]
        w.faces("Risco", CREME, [[(xa, ya - .05, .1), (xb, yb - .05, .1), (xb, yb + .05, .1), (xa, ya + .05, .1)] for (xa, ya), (xb, yb) in zip(pts, pts[1:])])
        for i, ((xa, ya), (xb, yb)) in enumerate(zip(pts, pts[1:])):
            q = w.at(((xa + xb) / 2, (ya + yb) / 2, .12), (0, 0, math.degrees(math.atan2(yb - ya, xb - xa))))
            q.decal(*cores[(i + j * por) % 4], [(-.46, .02), (-.4, -.55), (0, -1.05), (.4, -.55), (.46, .02)], z=0)


def cronometro(k):
    """O tempo voa: o cronômetro de asas, na parede da direita."""
    q = parede(k, "dir").at((-7.6, 7.0, .05), (0, 0, -7))
    for l in (-1, 1):
        asa(q.at((l * 1.15, -.5, .0), (0, 0, 0), (.52, .52, .5)), "Asinha", costas=False, rasa=True, lado=-l)
    chapa(q, "Tampa", AMARELO, oval(1.75, 1.75, 16), .55, .16)
    q.decal("Risco", CREME, oval(1.34, 1.34, 16), z=.57)
    for g in range(0, 360, 45):
        q.at((0, 0, 0), (0, 0, g)).decal("Fundo", NOITE, rect(.1 if g % 90 else .16, .22 if g % 90 else .34, 0, 1.1), z=.59)
    q.at((0, 0, 0), (0, 0, -52)).decal("Listra", CORAL, [(-.1, -.4), (.1, -.4), (.05, 1.05), (-.05, 1.05)], z=.61)
    q.decal("Fundo", NOITE, oval(.16, .16, 8), z=.63)
    for g, w, h in ((0, .62, .5), (-42, .4, .34)):  # os botões
        t = q.at((0, 0, 0), (0, 0, g))
        chapa(t.at((0, 1.72 + h / 2, .1)), "Listra", CORAL, soft(rect(w, h), .1, 1), .34, .06)


def paredes(k):
    nk.quatro(k, PAREDE, 0, H, "Parede")
    for lado, a, b in (("dir", -Z1, -Z0), ("esq", Z0, Z1), ("fundo", -X, -LARGO - .05), ("fundo", LARGO + .05, X)):
        w = parede(k, lado)
        # o rodapé é a sola, com a listra, e em cima dela o couro com o pesponto
        w.faces("Couro", COURO_PAREDE, [[(a, .8, .1), (b, .8, .1), (b, 3.0, .1), (a, 3.0, .1)]])
        faixa(w, "Couro", COURO_PAREDE, a, b, [(3.0, .1), (3.06, .2), (3.24, .2), (3.3, .04)])
        faixa(w, "Sola", CREME, a, b, [(0, .34), (.66, .34), (.8, .2), (.8, .05)])
        w.faces("Listra", CORAL, [[(a, .26, .36), (b, .26, .36), (b, .46, .36), (a, .46, .36)]])
        n = round((b - a) / 1.3)
        for i in range(n):
            u = a + (b - a) * (i + .5) / n
            w.decal("Listra", CORAL, rect(.62, .09, u, 2.72), z=.12)
    # as rajadas de vento, em relevo baixo
    for lado, u, v, s, vira in (("esq", 5.6, 7.0, 1.0, 1), ("esq", 10.0, 4.9, .7, 1), ("dir", -13.6, 8.6, .8, -1), ("dir", -3.4, 4.7, .6, -1), ("fundo", 11.2, 9.0, .6, 1), ("fundo", -8.4, 9.2, .62, -1)):
        rajada(parede(k, lado).at((u, v, .05), (0, 0, 0), (s * vira, s, 1)), vira)


def rajada(q, vira=1):
    """Uma rajada: a linha comprida que se enrola na ponta, e a irmã menor embaixo."""
    for x0, y0, comp, r in ((-4.2, 0.0, 5.2, 1.0), (-2.6, -.75, 4.4, .62)):
        linha = [(x0, y0, .05), (x0 + comp * .5, y0 + .12, .16), (x0 + comp, y0, .2)]
        sinal = 1 if r > .9 else -1
        for i in range(1, 9):
            a = math.radians(-90 + 40 * i)
            rr = r * (1 - .085 * i)
            linha.append((x0 + comp + rr * math.cos(a), y0 + sinal * (r + rr * math.sin(a)), .2 - .013 * i))
        lados = []
        for i, (x, y, w) in enumerate(linha):
            xa, ya, _ = linha[max(0, i - 1)]
            xb, yb, _ = linha[min(len(linha) - 1, i + 1)]
            d = math.hypot(xb - xa, yb - ya)
            nx, ny = -(yb - ya) / d * w, (xb - xa) / d * w
            lados.append(((x - nx, y - ny, 0), (x + nx, y + ny, 0)))
        q.faces("Vento", LILAS, [[a0, b0, b1, a1][::vira] for (a0, a1), (b0, b1) in zip(lados, lados[1:])])


def caixa(k, w, h, d, corpo, tampa, etiqueta=True, aberta=False):
    """Uma caixa de sapato encostada na parede (z = 0), de frente para +z, com a base em y = 0. aberta: sem a tampa, para alguém morar dentro."""
    i, x, s = .07, w / 2, h * .36
    k.faces("Caixa", corpo, [[(-x + i, 0, d - i), (x - i, 0, d - i), (x - i, h - .1, d - i), (-x + i, h - .1, d - i)], [(x - i, 0, d - i), (x - i, 0, 0), (x - i, h - .1, 0), (x - i, h - .1, d - i)],
                             [(-x + i, 0, 0), (-x + i, 0, d - i), (-x + i, h - .1, d - i), (-x + i, h - .1, 0)]])
    if aberta:
        k.faces("Fundo", NOITE, [[(-x + i, h - .12, d - i), (x - i, h - .12, d - i), (x - i, h - .12, 0), (-x + i, h - .12, 0)]])
    else:
        b, c = .1, h - .1
        aneis = [[(-x, y, 0), (-x, y, d), (x, y, d), (x, y, 0)] for y in (h - s, c)] + [[(-x + b, h, 0), (-x + b, h, d - b), (x - b, h, d - b), (x - b, h, 0)]]
        k.faces("Tampa", tampa, [[p[j], p[j + 1], q[j + 1], q[j]] for p, q in zip(aneis, aneis[1:]) for j in range(3)] + [[aneis[2][1], aneis[2][2], aneis[2][3], aneis[2][0]]])
    if etiqueta:  # o adesivo com o desenho do tênis
        q = k.at((w * .2, (h - s) * .5 + (0 if not aberta else .12), d - i))
        q.decal("Etiqueta", CREME, rect(w * .4, (h - s) * .62), z=.015)
        t = (h - s) * .3
        q.decal("Fundo", NOITE, [(-1.0 * t, -.5 * t), (1.3 * t, -.5 * t), (1.2 * t, .05 * t), (.1 * t, .35 * t), (-.1 * t, .8 * t), (-1.0 * t, .8 * t)], z=.03)


def ratinho(k):
    """O ladrãozinho que mora na caixa: a cabeça de fora, com a meia na cabeça."""
    c = Casca(k, .72, .66, .66)
    c.bola("Rato", LILAS, 8, 5)
    for l in (-1, 1):
        k.ball("Rato", LILAS, .42, pos=(l * .62, .56, -.1), scale=(1, 1, .3), seg=7, rings=2)
        k.decal("Focinho", CORAL, oval(.24, .24, 6, l * .62, .56), z=.05)
        c.disco("Dente", DENTE, l * 27, 10, .21, .23, 1.06, 8)
        c.disco("Fundo", TINTA, l * 24, 8, .1, .12, 1.09, 6)
    c.mascara(TINTA, a=10, h=20, ate=88, n=6, label="Fundo", folga=1.03, no=False)
    k.ball("Focinho", CORAL, .13, pos=(0, -.12, .72), seg=5, rings=2)
    for l in (-1, 1):  # as patinhas na beirada
        k.ball("Rato", LILAS, .17, pos=(l * .5, -.62, .74), seg=5, rings=2)
    # a meia, com a ponta caída
    cano(k, "Meia", MENTA, [(0, .3, -.12), (0, .78, -.16), (.3, 1.2, -.1), (.86, 1.1, .05)], [.72, .5, .32, .2], 7, (False, True))
    cano(k, "Meia2", CREME, [(0, .2, -.11), (0, .42, -.13)], [.76, .7], 7)


def torre(k):
    """A torre de caixas, torta como toda pilha de loja de sapato."""
    w = parede(k, "dir").at((-17.6, 0, .4))
    pilhas = ((-2.35, 0, ((2.5, 1.3, 2.05, 3, CORAL, CREME), (2.3, 1.2, 1.95, -5, MENTA, MENTA), (2.4, 1.15, 2.0, 4, AMARELO, AMARELO), (2.2, 1.1, 1.9, -3, VIOLETA, CREME))),
              (.1, 0, ((2.3, 1.2, 2.1, -3, VIOLETA, VIOLETA), (2.4, 1.3, 2.0, 5, CREME, CORAL), (2.2, 1.15, 1.95, -4, CORAL, CORAL), (2.35, 1.1, 1.95, 3, MENTA, CREME), (2.1, 1.1, 1.85, -8, AMARELO, AMARELO))),
              (2.5, 0, ((2.45, 1.3, 2.1, 2, AMARELO, CORAL), (2.3, 1.25, 2.0, -6, MENTA, MENTA))))
    for u, y, pilha in pilhas:
        for larg, h, d, g, a, b in pilha:
            caixa(w.at((u, y, 0), (0, g, 0)), larg, h, d, a, b)
            y += h
        if u > 2:
            q = w.at((u, y, 0), (0, 4, 0))
            caixa(q, 2.4, 1.2, 2.0, CORAL, CREME, aberta=True)
            ratinho(q.at((0, 1.62, 1.1), (0, 8, 0)))


def rampa(k):
    """A rampinha de skate encostada na parede, com o skate parado na boca dela."""
    w = parede(k, "esq").at((17.6, 0, 0))
    a, b, n = -3.7, 3.7, 5
    linha = [(2.5 - 1.95 * math.sin(math.pi / 2 * i / n), .02 + 2.75 * (1 - math.cos(math.pi / 2 * i / n))) for i in range(n + 1)]
    w.faces("Rampa", MENTA2, [[(a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb)] for (za, ya), (zb, yb) in zip(linha, linha[1:])])
    for u, v in ((a, 1), (b, -1)):
        w.faces("Couro", COURO_PAREDE, [([(u, 0, .05)] + [(u, y, z) for z, y in linha] + [(u, linha[-1][1], .05)])[::v]])
    w.faces("Rampa", MENTA2, [[(a, linha[-1][1], linha[-1][0]), (b, linha[-1][1], linha[-1][0]), (b, linha[-1][1], .05), (a, linha[-1][1], .05)]])
    cano(w, "Cano", LILAS, [(a - .1, linha[-1][1], linha[-1][0]), (b + .1, linha[-1][1], linha[-1][0])], .12, 5, (True, True), METAL)
    for i, u in enumerate((-2.3, .0, 2.3)):  # as listras pintadas
        w.faces("Listra", CORAL if i != 1 else CORAL, [[(u - .16, ya + .01, za + .03), (u + .16, ya + .01, za + .03), (u + .16, yb + .01, zb + .03), (u - .16, yb + .01, zb + .03)] for (za, ya), (zb, yb) in zip(linha, linha[1:])])
    # o skate, subindo
    z, y = linha[2]
    q = w.at((.75, y + .42, z + .24), (30, 0, 0)).at((0, 0, 0), (0, 32, 0), 1.4)  # deitado na curva, com as rodas na rampa
    q.slab("Skate", AMARELO, soft(rect(2.5, .84), .4, 2), .12, rot=(90, 0, 0), pos=(0, .12, 0))
    for x in (-.75, .75):
        for l in (-1, 1):
            roda(q.at((x, -.1, l * .3), (90 * l, 0, 0)), "Risco", CREME, [(.19, -.1), (.19, .1), (0, .1)], 6)


def podio(k):
    """O pódio pintado na parede: o caracol de máscara em primeiro, de tênis novo; a lebre em segundo."""
    w = parede(k, "esq").at((17.6, 5.1, .06))
    for x, y, larg, cor, label in ((0, 1.35, 2.1, AMARELO, "Tampa"), (-2.0, .8, 1.9, MENTA, "Meia"), (2.0, .5, 1.9, CORAL, "Listra")):
        w.decal(label, cor, soft([(x - larg / 2, 0), (x + larg / 2, 0), (x + larg / 2, y), (x - larg / 2, y)], .12, 1), z=0)
    # o caracol: a casca com a espiral, o corpo e os olhos
    c = w.at((.0, 1.4, .02))
    c.decal("Lesma", LESMA, [(-1.25, .0), (.7, .0), (.95, .5), (1.0, 1.5), (.55, 1.5), (.45, .7), (-.2, .5)], z=0)
    c.decal("Casca", VIOLETA, oval(.88, .84, 11, -.35, .92), z=.02)
    linha = [(-.35 + (.62 - .055 * i) * math.cos(math.radians(-50 + 62 * i)), .92 + (.62 - .055 * i) * math.sin(math.radians(-50 + 62 * i))) for i in range(9)]
    relevo(c, "Espiral", LILAS, linha, .085, z=.03, alto=.3)
    for x in (.6, 1.0):
        c.decal("Lesma", LESMA, [(x - .06, 1.4), (x + .06, 1.4), (x + .1, 1.95), (x - .02, 1.95)], z=0)
        c.decal("Fundo", TINTA, oval(.27, .24, 8, x + .05, 2.05), z=.02 + x * .01)
        c.decal("Dente", DENTE, oval(.16, .17, 7, x + .07, 2.05), z=.045)
        c.decal("Fundo", TINTA, oval(.07, .08, 5, x + .1, 2.04), z=.06)
    c.decal("Dente", DENTE, [(-1.1, -.06), (.95, -.06), (1.05, .12), (-1.1, .12)], z=.03)
    # a lebre, de braço cruzado e orelha caída
    g = w.at((-2.0, .85, .02))
    g.decal("Lebre", CREME, oval(.5, .62, 9, 0, .5), z=0)
    g.decal("Lebre", CREME, oval(.42, .4, 9, .04, 1.3), z=.01)
    for o in ([(-.3, 1.55), (-.08, 1.65), (-.2, 2.6), (-.46, 2.5)], [(.12, 1.66), (.34, 1.56), (.72, 2.1), (1.1, 1.8), (1.2, 1.98), (.72, 2.42)]):
        g.decal("Lebre", CREME, nk.ccw(o), z=0)
    g.decal("Fundo", TINTA, soft([(-.36, 1.28), (.44, 1.28), (.44, 1.5), (-.36, 1.5)], .08, 1), z=.025)
    for x in (-.12, .22):
        g.decal("Dente", DENTE, oval(.1, .07, 6, x, 1.37), z=.04)
    g.decal("Focinho", CORAL, oval(.09, .06, 5, .06, 1.16), z=.03)
    # os riscos de festa
    for i, (x, y, r) in enumerate(((-1.35, 4.1, 20), (1.75, 4.0, -24), (2.7, 3.1, 40), (-3.0, 3.9, -30), (3.1, 2.1, -10), (.2, 4.4, 60))):
        lab, cor = (("Tampa", AMARELO), ("Listra", CORAL), ("Meia", MENTA))[i % 3]
        w.at((x, y, 0), (0, 0, r)).decal(lab, cor, rect(.5, .16), z=.0)


def lampada(k, x, z):
    """A luminária: o globo de vidro pendurado num cadarço, com o laço em cima."""
    globo(k, (x, H - .05, z), .62, 1.0, tampa=[(.0, .1), (.34, .02), (.5, -.24), (.42, -.34)], cor_tampa=CORAL, rotulo="Listra", seg=7, vidro=nk.VIDRO_QUENTE, cor_fio=CREME)
    fundo_da_tampa(k, (x, H - 1.36, z), "Listra", CORAL, .43, 7)
    for l in (-1, 1):
        folha(k, "Risco", CREME, [[(x, H - .5, z), (x + l * .42, H - .3, z), (x + l * .5, H - .52, z), (x + l * .36, H - .66, z)]])


PAR = (0, 9.8, 11.0)  # o meio do par de tênis que gira pendurado no fio (vivo)


def fio_do_pombo(k):
    """O fio que atravessa a loja, com o par de tênis pendurado (vivo), e o pombo de máscara que mora ali. Só com as cores que a sala já tem."""
    fio = [(-X + .02, 11.3), (-8.0, 11.02), (0, 10.92), (8.0, 11.02), (X - .02, 11.3)]
    cano(k, "Fundo", TINTA, [(x, y, PAR[2]) for x, y in fio], .055, 3)
    # a volta do cadarço em torno do fio: fica parada, e o par gira logo embaixo dela sem raspar
    roda(k.at((0, 10.92, PAR[2]), (0, 0, 90)), "Risco", CREME, [(.06, -.19), (.1, -.12), (.1, .12), (.06, .19)], 6)
    # o pombo, de costas para o problema
    b = k.at((3.3, 10.97, PAR[2]), (0, 205, 0), .85)
    b.ball("Pombo", LILAS, 1.0, pos=(0, .34, -.1), rot=(-24, 0, 0), scale=(.36, .34, .56), seg=7, rings=4)
    h = b.at((0, .78, .3))
    h.ball("Pombo", LILAS, .27, seg=7, rings=4)
    espinho(h, "Bico", AMARELO, (0, -.02, .22), (0, -.08, .5), .09, 4)
    folha(b, "Pombo", LILAS, [[(-.14, .28, -.5), (.14, .28, -.5), (.24, .3, -1.05), (-.24, .3, -1.05)]])
    c = Casca(h, .27, .27, .27)
    c.fita("Fundo", TINTA, [-96, -48, 0, 48, 96], -6, 34, 1.06)
    for l in (-1, 1):
        c.disco("Fundo", CREME, l * 44, 14, .1, .1, 1.14, 6)
        c.disco("Fundo", TINTA, l * 40, 14, .045, .05, 1.2, 5)


def sala():
    m = nk.dentro("Sala", LOJA)
    k = nk.Kit(m)
    nk.chao(k, PISO, "Piso")
    nk.forro(k, FORRO, "Forro")
    paredes(k)
    nk.frente_dentro(k, PAREDE, MENTA2, nomes=("Parede", "Rampa"))
    pista(k)
    fujao(k)
    bandeirinhas(k, "dir", -Z1, -Z0, 3, 7)
    bandeirinhas(k, "esq", Z0, Z1, 3, 7)
    bandeirinhas(k, "fundo", -X, -LARGO - .1, 2, 5)
    bandeirinhas(k, "fundo", LARGO + .1, X, 2, 5)
    cronometro(k)
    torre(k)
    rampa(k)
    podio(k)
    for x, z in ((-8.6, 4.6), (8.6, 4.6), (-7.0, 13.0), (7.0, 13.0)):
        lampada(k, x, z)
    fio_do_pombo(k)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o balcão
def mesao():
    m = nk.dentro("Mesao", LOJA)
    B = nk.Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # x para a direita de quem compra, z para a rua
    corpo, tampa = soft(rect(8.3, 3.1), .42, 2), soft(rect(8.75, 3.4), .46, 2)
    volta(B, "Couro", CORALF, corpo, [(.04, 0), (0, .1), (0, 2.4)])
    volta(B, "Tampa", CREMEF, tampa, [(.12, 2.18), (.0, 2.26), (.0, 3.02), (.05, 3.14), (.17, 3.2)])
    B.flat("Tampa", CREMEF, [(x * (1 - .34 / 8.75), z * (1 - .34 / 3.4)) for x, z in tampa], y=3.2)
    # a etiqueta: o tênis de asinha, o número e o código
    q = B.at((-1.55, 1.18, 1.56), (0, 0, 2))
    chapa(q, "Etiqueta", DENTE, soft(rect(4.1, 1.75), .2, 1), .06, 0)
    t = q.at((-.75, -.5, .08), (0, 0, 4), .165)
    t.decal("Noite", NOITE, [(-3.7, 1.2), (6.5, 1.2), (6.3, 2.6), (5.0, 3.3), (2.2, 4.8), (1.2, 7.2), (-3.4, 7.2), (-3.5, 3.0)], z=0)
    t.decal("Menta", MENTAF, [(-3.9, .1), (6.3, .1), (6.8, 1.0), (6.6, 1.4), (-3.9, 1.4)], z=.03)
    t.decal("Couro", CORALF, [(4.4, 1.4), (6.45, 1.4), (6.2, 2.7), (5.0, 3.28), (4.2, 3.0)], z=.03)
    t.decal("Couro", CORALF, [(-1.4, 3.6), (-1.0, 5.0), (-4.4, 8.6), (-4.3, 7.2), (-5.6, 7.0), (-4.4, 5.8), (-5.2, 5.0), (-3.2, 4.2)], z=.05)
    for i, (a, l) in enumerate(((0, .12), (.2, .07), (.36, .16), (.6, .07), (.76, .12))):
        q.decal("Noite", NOITE, rect(l, .5, 1.0 + a, -.38), z=.075)
    for u, v, a, b in ((1.12, .56, .2, .08), (1.06, .38, .08, .44), (1.24, .3, .34, .08), (1.32, .3, .08, .6)):  # 4
        q.decal("Noite", NOITE, rect(a, b, u, v), z=.075)
    for u, v, a, b in ((1.68, .56, .32, .08), (1.8, .43, .08, .26), (1.68, .3, .32, .08), (1.56, .17, .08, .26), (1.68, .04, .32, .08)):  # 2
        q.decal("Noite", NOITE, rect(a, b, u, v), z=.075)
    # o cadarço que amarra a caixa, com o laço na frente
    faixa(B, "Laco", MENTAF, 2.3, 2.72, [(.0, 1.59), (2.2, 1.59), (2.24, 1.73), (3.05, 1.73), (3.23, 1.6), (3.25, 0), (3.23, -1.6), (3.05, -1.73), (2.24, -1.73), (2.2, -1.59), (.0, -1.59)])
    laco_gordo(B.at((2.51, 2.5, 1.68), (0, 0, -4), .92), "Laco", MENTAF, .18)
    # em cima: o par de meias enrolado e o medidor de pé
    for x, z, g, cor, cor2 in ((-3.45, .35, 20, VIOLETAF, DENTE), (-3.1, -.65, -35, AMARELOF, CORALF)):
        q = B.at((x, 3.2, z), (0, g, 0))
        q.ball("Meia", cor, 1.0, pos=(0, .36, 0), scale=(.62, .4, .44), seg=8, rings=5)
        roda(q.at((.1, .36, 0), (0, 0, -90)), "Meia", cor2, [(.4, .1), (.43, .2), (.36, .34)], 8)
    q = B.at((3.7, 3.2, .1), (0, 12, 0))
    q.slab("Medidor", VIOLETAF, soft(rect(.95, 2.5), .4, 2), .12, pos=(0, .07, 0), rot=(-90, 0, 0), r=.03)
    for i in range(5):
        q.flat("Tampa", CREMEF, rect(.42 if i % 2 else .62, .07, 0, -.7 + .36 * i), y=.145)
    q.box("Couro", CORALF, (1.05, .28, .22), pos=(0, .22, -.95), r=.06)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o par no fio
def vivo():
    """O par de tênis jogado no fio, girando devagar (o fio e o pombo, que ficam parados, são da Sala: fio_do_pombo)."""
    m = nk.dentro("Vivo", LOJA)
    m.spin("Par", PAR, (0, 1, 0))
    k = nk.Kit(m)
    p = k.at(PAR)
    for l in (-1, 1):  # um para cada lado, de bico para baixo, como todo par jogado no fio
        q = p.at((0, 0, l * .36), (0, 0 if l > 0 else 180, 0))
        cano(p, "Par", CREME, [(0, .94, 0), (l * .15, .41, l * .36)], .05, 3)
        t = q.at((-.586, -.32, 0), (0, 0, -35), .16)  # o cano fica embaixo do fio: o par dá a volta sem encostar nele
        tenis(t, dict(couro=MENTA, sola=CREME, bico=CREME, lingua=COURO_PAREDE, salto=MENTA, dentro=COURO_PAREDE, laco=CREME), "Par", n=8, lacos=2, leve=True)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os móveis
def prateleira(F, y, w, z=1.0):
    faixa(F, "Tabua", CREMEF, -w, w, [(y - .16, -1.0), (y - .16, z - .06), (y - .02, z + .06), (y + .06, z), (y + .06, -1.0)])


def silhueta(q, cor, o, fundo=.85, sola=CREMEF, a=-1.2, b=1.35, alto=.24, label="Modelo"):
    """Um calçado de perfil, gordinho, com a sola embaixo. o: o contorno do cabedal."""
    chapa(q, label, cor, o, fundo, .14)
    if sola:
        chapa(q, "Tabua", sola, soft(rect(b - a, alto, (a + b) / 2, alto / 2), alto * .45, 1), fundo + .1)


def parede_tenis():
    """A parede de modelos: seis calçados que ninguém devia comprar."""
    m = nk.movel("ParedeTenis", LOJA)
    F = rua(m)
    F.decal("Painel", COURO_PAREDE, soft(rect(7.7, 7.96, 0, 4.0), .7, 2), z=-.96)
    for l in (-1, 1):
        chapa(F.at((l * 3.72, 4.0, -1.2)), "Moldura", CORAL, soft(rect(.5, 7.7), .2, 1), 1.5)
    ys = (.75, 3.2, 5.65)
    for y in ys:
        prateleira(F, y, 3.6, .72)
    # embaixo: a bota de caubói e o chinelo com meia
    q = F.at((-1.75, ys[0] + .06, -.35))
    silhueta(q, AMARELOF, [(-1.1, .2), (1.45, .2), (1.5, .55), (1.05, .8), (.35, .95), (.3, 1.75), (.42, 2.0), (-.35, 1.72), (-1.1, 2.0), (-1.0, 1.0)], sola=CORAL2, a=-1.1, b=1.45, alto=.22)
    q.at((-.35, 1.2, .87)).decal("Moldura", CORAL, fk.estrela(.34, .15), z=0)
    q = F.at((1.75, ys[0] + .06, -.35))
    silhueta(q, CREMEF, [(-1.0, .3), (1.2, .3), (1.3, .6), (1.0, .82), (.1, 1.0), (-.1, 2.0), (-.95, 2.0), (-1.05, .9)], fundo=.72, sola=MENTA2, a=-1.25, b=1.5, alto=.3)
    chapa(q.at((.55, .3, .0), (0, 0, -8)), "Menta", MENTA2, [(-.34, 0), (.4, 0), (.3, .62), (-.16, .74)], .92)
    for y in (1.62, 1.8):
        q.decal("Moldura", CORAL, rect(.86, .1, -.52, y), z=.74)
    # no meio: a pantufa de coelho e o tênis de dentes
    q = F.at((-1.75, ys[1] + .06, -.35))
    silhueta(q, LILASF, soft([(-1.15, .08), (1.4, .08), (1.55, .6), (1.2, 1.12), (.3, 1.15), (-.6, 1.0), (-1.2, .85)], .3, 1), fundo=.95, sola=None)
    for x, g in ((.5, 26), (.95, -4)):
        chapa(q.at((x, 1.0, .3), (0, 0, g)), "Modelo2", LILASF, [(-.18, 0), (.18, 0), (.26, .62), (0, 1.02), (-.26, .62)], .34)
        q.at((x, 1.0, .65), (0, 0, g)).decal("Moldura", CORAL, [(-.07, .2), (.07, .2), (.12, .62), (0, .82), (-.12, .62)], z=0)
    q.decal("Noite", TINTA, soft([(.42, .66), (1.42, .66), (1.4, .94), (.46, .94)], .08, 1), z=.965)
    for x in (.7, 1.12):
        q.decal("Tabua", CREMEF, oval(.11, .11, 6, x, .8), z=.985)
    q.ball("Moldura", CORAL, .12, pos=(1.5, .5, .72), seg=5, rings=2)
    q = F.at((1.75, ys[1] + .06, -.35))
    silhueta(q, MENTAF, [(-1.15, .2), (.2, .55), (1.5, .62), (1.55, .9), (1.1, 1.1), (.3, 1.3), (.0, 1.7), (-1.05, 1.75), (-1.2, .9)], sola=INDIGO, a=-1.25, b=1.55, alto=.26)
    for i in range(4):  # a boca aberta entre o couro e a sola
        q.decal("Tabua", CREMEF, [(.28 + i * .32, .62 + .02 * i), (.42 + i * .32, .3), (.56 + i * .32, .64 + .02 * i)], z=.88)
    q.decal("Tabua", CREMEF, oval(.17, .18, 8, .72, 1.0), z=.88)
    q.decal("Noite", TINTA, oval(.08, .09, 6, .78, .98), z=.9)
    # em cima: o salto alto de mola e o pé de pato social
    q = F.at((-1.75, ys[2] + .06, -.35))
    silhueta(q, CORAL, [(.35, .12), (1.45, .1), (1.5, .4), (1.0, .62), (.3, .85), (-.7, 1.72), (-1.1, 1.75), (-1.12, 1.35), (-.5, .95)], sola=None, fundo=.8)
    for i in range(3):
        roda(q.at((-.92, .06 + i * .42, .42), (0, 0, 8 if i % 2 else -8)), "Cano", LILASF, [(.18, 0), (.33, .14), (.18, .28)], 4, mat=METAL)
    q = F.at((1.7, ys[2] + .06, -.35))
    silhueta(q, INDIGO2, soft([(-1.0, .2), (1.5, .2), (1.6, .5), (.8, .8), (.1, 1.15), (-.95, 1.2)], .16, 1), a=-1.15, b=1.65, alto=.24)
    for l in (-1, 1):  # a gravatinha
        q.at((.3, .78, .9)).decal("Tampa", AMARELOF, [(0, .04), (0, -.04), (l * .3, -.18), (l * .3, .18)][::-l], z=0)
    return nk.pronto(m)


def provador_tenis():
    """O provador: a cliente do ano experimentando o par novo. E o outro par. E o outro."""
    m = nk.movel("ProvadorTenis", LOJA)
    F = rua(m)
    # o espelho em forma de sola
    sola = [(-.95, .35), (.95, .35), (1.05, 1.5), (.86, 2.7), (1.3, 4.4), (1.12, 5.9), (.45, 6.75), (-.45, 6.75), (-1.12, 5.9), (-1.3, 4.4), (-.86, 2.7), (-1.05, 1.5)]
    e = F.at((-2.05, .18, -1.85))
    chapa(e, "Moldura", CORALF, sola, .34, .12)
    e.decal("Espelho", rgb(150, 178, 212), [(x * .76, 3.55 + (y - 3.55) * .87) for x, y in sola], z=.36)
    for a, b in ((4.9, .5), (4.25, .26)):
        e.decal("Brilho", LILASF, [(-.7, a - .5), (.62, a + .5), (.62, a + .5 + b), (-.7, a - .5 + b)], z=.375)
    # o banco redondo de couro
    q = F.at((.6, 0, -.35))
    roda(q, "Banco", MENTA2F, [(1.75, .02), (2.5, .62), (2.4, 1.24), (0, 1.38)], 12, sz=.62)
    # a centopeia: a bola que sobe, os gomos e os sapatos
    corpo = [(-.75, 1.82, .1, .64), (.3, 1.92, .22, .68), (1.35, 1.95, .1, .68), (2.12, 2.75, -.1, .66), (1.98, 3.85, -.05, .66)]
    for i, (x, y, z, r) in enumerate(corpo):
        q.ball("Gomo" if i % 2 else "Gomo2", AMARELOF if i % 2 else rgb(232, 146, 62), r, pos=(x, y, z), seg=6, rings=4)
    cores = (("Moldura", CORALF), ("Meia", VIOLETAF), ("Banco", MENTA2F), ("Sola", CREMEF))
    for i, (x, y, z, r) in enumerate(corpo[:3]):  # os pés que já têm sapato, em cima do banco
        sapatinho(q.at((x, 1.28, z + .74), (0, -70 + 8 * i, 0), .46), *cores[(0, 1, 3)[i]])
    for l in (-1, 1):  # e o par que ela está escolhendo, um em cada mão
        x, y, z, _ = corpo[4]
        sapatinho(q.at((x + l * .95 - .1, y + .14 * l, z + .35), (0, -90, l * 20), .46), *cores[1 if l > 0 else 0])
    h = q.at((1.4, 5.15, .2), (0, -20, 0))
    c = Casca(h, .84, .76, .74)
    c.bola("Gomo", AMARELOF, 8, 4)
    c.mascara(TINTA, a=12, h=20, ate=86, n=6, no=False)
    for l in (-1, 1):
        c.disco("Sola", CREMEF, l * 27, 12, .22, .25, 1.06, 8)
        c.disco("Mascara", TINTA, l * 25, 6, .1, .12, 1.09, 6)
        cano(h, "Gomo2", rgb(232, 146, 62), [(l * .3, .6, .0), (l * .5, 1.1, .1)], [.07, .06], 3)
        h.ball("Moldura", CORALF, .16, pos=(l * .52, 1.2, .12), seg=5, rings=2)
    h.at((0, -.3, .72), (-14, 0, 0)).decal("Moldura", CORALF, [(-.26, .08), (-.14, -.12), (.14, -.12), (.26, .08)], z=.03)
    # o que ela já provou
    for x, z, g, cor in ((-2.5, 1.05, 24, cores[1]), (2.95, 1.25, 150, cores[0])):
        sapatinho(F.at((x, .02, z), (0, g, 0), .62), *cor)
    return nk.pronto(m)


def sapatinho(k, label, cor, sola=("Sola", CREMEF)):
    """O tênis mais barato que ainda parece um tênis: a sola e o cabedal de seis lados, com o bico para +x."""
    base = [(-1.0, -.42), (.7, -.52), (1.35, 0), (.7, .52), (-1.0, .42)]
    a, b = [(x * 1.06, 0, z * 1.1) for x, z in base], [(x * 1.06, .3, z * 1.1) for x, z in base]
    c, d = b, [(-.95, 1.15, -.34), (-.1, 1.1, -.36), (.25, .85, 0), (-.1, 1.1, .36), (-.95, 1.15, .34)]
    n = 5
    if sola[1] != cor:
        k.faces(*sola, [[p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]][::-1] for p, q in ((a, b),) for i in range(n)])
        k.faces(label, cor, [[c[i], c[(i + 1) % n], d[(i + 1) % n], d[i]][::-1] for i in range(n)] + [d[::-1]])
    else:
        k.faces(label, cor, [[a[i], a[(i + 1) % n], d[(i + 1) % n], d[i]][::-1] for i in range(n)] + [d[::-1]])


# ------------------------------------------------------------------------------------------------- os itens
def cadarco_neon():
    """Comum: o cadarço que se acha uma cobra, enrolado e de máscara, com um fio aceso bem fininho nas costas."""
    m = nk.item("CadarcoNeon", LOJA)
    F = rua(m)
    n, voltas, pts = 10, 14, []
    for i in range(voltas + 1):
        a = math.radians(-50 - 360 * i / n)
        r = 1.18 - .023 * i
        pts.append((r * math.cos(a), .26 + .5 * max(0, i - 3) / n, r * math.sin(a)))
    x, y, z = pts[-1]
    pts += [(x * .45, y + .42, z * .55 + .25), (-.12, y + .86, .1), (.02, y + 1.22, .3)]
    aneis = [[Vector(p) for p in anel] for anel in cano(F, "Item", MENTAF, pts, [.2] + [.27] * voltas + [.27, .25, .22], 5, (False, False))]
    # a ponteira de plástico na ponta do rabo
    (xa, ya, za), (xb, yb, zb) = pts[0], pts[1]
    d = Vector((xa - xb, ya - yb, za - zb)).normalized()
    cano(F, "Item", CREMEF, [Vector(pts[0]) - d * .04, Vector(pts[0]) + d * .42], [.22, .16], 5, (False, True))
    # o fio aceso, colado na face do corpo que olha para fora e para cima
    c = Vector(pts[1])
    rumo = Vector((c.x, 0, c.z)).normalized() * .6 + Vector((0, .8, 0))
    i = max(range(5), key=lambda i: (aneis[1][i] + aneis[1][(i + 1) % 5] - c * 2).normalized().dot(rumo))
    beira = []
    for c, u in zip(pts[1:voltas], aneis[1:voltas]):
        a, b = u[i], u[(i + 1) % 5]
        fora = (a + b - Vector(c) * 2).normalized() * .014
        beira.append([tuple(a.lerp(b, t) + fora) for t in (.3, .68)])
    F.faces("Item", FIO, [[a, b, d, c] for (a, b), (c, d) in zip(beira, beira[1:])], NEON)
    # a cabeça é a outra ponteira, de máscara
    x, y, z = pts[-1]
    h = F.at((x, y + .1, z + .14), (8, -4, 0))
    c = Casca(h, .42, .34, .48)
    c.bola("Item", CREMEF, 7, 4)
    gs = ((-90, .97), (-45, 1.07), (0, 1.07), (45, 1.07), (90, .97))  # a máscara: as duas pontas entram na cabeça, para não abrirem atrás
    h.faces("Item", TINTA, [[c.p(g, -2, f), c.p(w, -2, e), c.p(w, 44, e), c.p(g, 44, f)] for (g, f), (w, e) in zip(gs, gs[1:])])
    for l in (-1, 1):
        c.disco("Item", DENTE, l * 34, 21, .15, .15, 1.12, 8)
        c.disco("Item", TINTA, l * 30, 21, .07, .08, 1.17, 7)
    folha(h, "Item", CORALF, [[(-.06, -.1, .42), (.06, -.1, .42), (.05, -.16, .78), (-.05, -.16, .78)], [(-.02, -.16, .72), (.06, -.16, .72), (.2, -.1, 1.0), (.1, -.1, 1.0)], [(-.06, -.16, .72), (.02, -.16, .72), (-.1, -.1, 1.0), (-.2, -.1, 1.0)]])
    return nk.pronto(m)


def tenis_foguete(fino=1):
    """Raro: o tênis de cano alto com um foguete no calcanhar, decolando em cima da própria fumaça. fino: quantas vezes mais lados (só a figurinha usa)."""
    m = nk.item("TenisFoguete", LOJA)
    F = rua(m)
    k = F.at((.22, .62, 0), (0, 0, 20), .215)
    tenis(k, dict(couro=VIOLETAF, sola=CREMEF, bico=CREMEF, lingua=INDIGO2, salto=INDIGO2, dentro=NOITE, laco=CREMEF), "Item", n=9 * fino, lacos=2, leve=True)
    # o raio do lado, para todo mundo ver que ele corre
    for l in (-1, 1):
        k.at((-.8, 3.75, l * 1.55), (-6, 0 if l > 0 else 180, 0)).decal("Item", AMARELOF, [(-.7, -2.0), (1.05, .4), (.15, .4), (1.0, 2.0), (-.1, 2.0), (-1.05, -.2), (-.15, -.2)], z=0)
    # o foguete: o bico enterrado no calcanhar, a cinta, as aletas e o fogo
    q = k.at((-2.55, 2.85, 0), (0, 0, 90))
    roda(q, "Item", CORALF, [(.0, .0), (1.3, .45), (1.5, 1.3), (.9, 3.0)], 7 * fino, mat=METAL)
    roda(q, "Item", CREMEF, [(1.53, 1.0), (1.55, 1.6)], 7 * fino)
    for g in (30, 150, 270):
        a = math.radians(g)
        c, d = math.cos(a), math.sin(a)
        folha(q, "Item", CORAL2, [[(c * 1.3, 1.3, d * 1.3), (c * 2.8, 2.5, d * 2.8), (c * 2.7, 3.4, d * 2.7), (c * 1.0, 2.8, d * 1.0)]])
    roda(q, "Item", AMARELOF, [(.75, 2.9), (1.0, 3.6), (0, 4.9)], 5 * fino)
    # a fumaça da largada
    for x, z, r, seg in ((-.98, .1, .52, 7), (-.38, .34, .38, 6), (-.42, -.34, .34, 6)):
        F.dome("Item", DENTE, r, r * 1.1, pos=(x, 0, z), scale=(1.12, 1, 1), seg=seg * fino, rings=2 * fino)
    return nk.pronto(m)


def tenis_diamante():
    """Épico: o tênis lapidado, um diamante só, com as asas de cristal, numa almofada de veludo."""
    m = nk.item("TenisDiamante", LOJA)
    F = rua(m)
    A, B, C = rgb(142, 206, 240), rgb(196, 236, 252), rgb(94, 150, 222)
    roda(F, "Item", CORAL2, [(0, 0), (.92, 0), (1.16, .2), (.98, .42), (0, .46)], 12)
    k = F.at((-.08, .56, 0), (0, 0, 6), .218).at((-1.3, 0, 0))
    n = 8
    voltas = [(.0, -3.3, 6.0, 1.6), (.9, -3.9, 6.8, 2.1), (1.7, -3.5, 6.1, 1.8), (3.2, -3.4, 4.9, 1.6), (4.9, -3.2, 1.9, 1.4), (8.6, -3.7, 1.3, 1.6), (8.9, -3.0, .6, 1.1)]
    aneis = [[ponto(v, 2 * math.pi * (i + (.5 if j % 2 else 0)) / n) for i in range(n)] for j, v in enumerate(voltas)]
    tons = (("Item", A), ("Item", B), ("Item", C))
    por = [[], [], []]
    for j, (a, b) in enumerate(zip(aneis, aneis[1:])):  # as facetas, um triângulo para cima e um para baixo
        for i in range(n):
            i2 = (i + 1) % n
            if j % 2 == 0:
                t1, t2 = [a[i2], a[i], b[i]], [a[i2], b[i], b[i2]]
            else:
                t1, t2 = [a[i2], a[i], b[i2]], [a[i], b[i], b[i2]]
            por[(i * 2 + j) % 3].append(t1)
            por[(i * 2 + j + 1) % 3].append(t2)
    for (label, cor), loops in zip(tons, por):
        k.faces(label, cor, loops)
    k.faces("Item", A, [aneis[0]])
    k.faces("Item", INDIGO, [aneis[-1][::-1]])
    for l in (-1, 1):  # as asas de cristal: três lascas de cada lado
        for i, (g, c) in enumerate(((58, 4.6), (34, 3.9), (10, 3.0))):
            a = math.radians(180 - g)
            p = Vector((-1.4, 4.6 - i * .55, l * 1.45))
            u = Vector((math.cos(a), math.sin(a), l * .34)).normalized()
            v = Vector((-u.y, u.x, 0)).normalized() * .62
            q = [tuple(p + v * .6), tuple(p + u * c * .42 + v), tuple(p + u * c), tuple(p + u * c * .42 - v), tuple(p - v * .6)]
            meio = tuple(p + u * c * .4 + Vector((0, 0, l * .42)))
            for j in range(5):  # uma cor por faceta: a quina entre duas fica viva, como no resto da pedra
                k.faces("Item", (A, B, C)[(i + j) % 3], [[q[j], q[(j + 1) % 5], meio][::-l]])
            k.faces("Item", C, [q[::l]])
    for pos, tam in (((.92, 1.75, .5), .26), ((-.75, 2.35, .55), .2)):  # a faísca, sem luz própria: aqui já brilha bastante
        for giro, t in ((0, tam), (90, tam * .75)):
            F.lathe("Item", rgb(226, 244, 252), [(0, -t), (tam * .2, 0), (0, t)], pos=pos, rot=(0, 0, giro), seg=4)
    return nk.pronto(m)


def moveis():
    return [parede_tenis(), provador_tenis()]


def itens():
    return [cadarco_neon(), tenis_foguete(), tenis_diamante()]


def build():
    return [telhado(), fachada(), sala(), mesao(), vivo(), *moveis(), *itens()]


if __name__ == "__main__":
    lp.run(build)
