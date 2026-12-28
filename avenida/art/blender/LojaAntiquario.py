"""A TREM VELHO (em inglês, OLD STUFF), o antiquário da zona 5: a loja inteira é um móvel velho gigante, e quem manda nela é a família de ratos mascarados.

  TelhadoAntiquario   o gramofone dourado em cima da toalhinha de crochê, como na casa da vó; um rato agarrado no pino do disco gira junto (Disco)
  FachadaAntiquario   o armário: colunas torneadas, gavetas de puxador dourado (uma aberta, com um rato e as joias), as vitrines em moldura de quadro
                      e a cortina de veludo; o vidro trincado foi consertado com fita
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
from LojasNovasKit import (BALCAO_D, GLASS, METAL, NEON, OLHO, TINTA, VIDRO, H, X, Z0, Z1, Casca, faixa, fk, globo, malha, oval, parede, passo, rect,  # noqa: E402
                           roda, rua, soft, volta)

LOJA = "Antiquario"
rgb = lp.rgb
NOG, NOG2, NOG3 = rgb(196, 124, 72), rgb(150, 90, 56), rgb(100, 58, 44)  # a madeira: mel, nogueira e a sombra dela (o jogo escurece as cores: aqui são mais claras)
VINHO, VINHO2 = rgb(176, 46, 66), rgb(116, 32, 54)
OURO, OURO2 = rgb(238, 178, 66), rgb(180, 118, 44)
CREME, CREME2 = rgb(238, 218, 180), rgb(206, 178, 134)
LETRA = rgb(255, 240, 192)  # a do letreiro, que fica quase sempre na sombra
MUSGO, MUSGO2 = rgb(98, 118, 78), rgb(70, 88, 62)
RATO, ROSA = rgb(150, 144, 160), rgb(236, 146, 140)
AZUL = rgb(64, 98, 156)


# ------------------------------------------------------------------------------------------------- o rato da casa
def olho(c, g, a, r, lab, olha=(0.0, 0.0), n=8, pupila=.5, brilho=True):
    """Um olho redondo com a pupila e o brilho, tudo com o rótulo que o `lab` der: serve também para o que gira sozinho."""
    kg, ka = math.degrees(1 / c.r[0]), math.degrees(1 / c.r[1])
    c.disco(lab("Olho"), OLHO, g, a, r, r * 1.12, 1.05, n)
    dx, dy = olha[0] * r * .7, olha[1] * r * .7
    c.disco(lab("Mascara"), TINTA, g + dx * kg, a + dy * ka, r * pupila, r * pupila * 1.12, 1.07, max(6, n - 2))
    if brilho:
        c.disco(lab("Olho"), OLHO, g + (dx - r * .15) * kg, a + (dy + r * .22) * ka, r * .16, r * .16, 1.09, 4)


def losango(k, label, cor, r, pos, mat="", alto=None):
    """A bolinha mais barata (8 triângulos): pérola, moeda de longe, ponta de rabo."""
    k.lathe(label, cor, [(0, -(alto or r)), (r, 0), (0, alto or r)], pos=pos, seg=4, mat=mat)


def orelha(k, s, lab, r=.42):
    q = k.at((s * .54, .5, -.02), (-8, s * 16, -s * 24))
    q.decal(lab("Rato"), RATO, oval(r, r, 8), z=.03)
    q.decal(lab("Rosa"), ROSA, oval(r * .64, r * .64, 7), z=.06)
    q.faces(lab("Rato"), RATO, [[(x, y, -.03) for x, y in oval(r, r, 8)][::-1]])


def rato_cabeca(k, so=None, olha=(0.0, 0.0), boca=False, seg=8, rings=4):
    """A cabeça do rato, com o meio na origem e de frente para +z (raio de uns 0,6): orelhão, focinho, máscara e dentão."""
    lab = lambda nome: so or nome  # noqa: E731
    c = Casca(k, .66, .58, .62)
    c.bola(lab("Rato"), RATO, seg, rings)
    roda(k.at((0, -.12, .32), (98, 0, 0)), lab("Rato"), RATO, [(.42, 0), (.27, .4), (0, .66)], 6)
    losango(k, lab("Rosa"), ROSA, .13, (0, -.19, .98))
    for s in (-1, 1):
        orelha(k, s, lab)
    c.mascara(a=16, h=21, ate=84, n=4, no=not so, label=lab("Mascara"))
    for s in (-1, 1):
        olho(c, s * 25, 17, .2, lab, olha, 7)
    if boca:
        c.disco(lab("Mascara"), TINTA, 0, -36, .17, .13, 1.06, 6)
    else:
        k.faces(lab("Olho"), OLHO, [[(-.12, -.6, .7), (.12, -.6, .7), (.12, -.34, .78), (-.12, -.34, .78)]])


def rabo(k, pts, so=None, r=.1, seg=3):
    k.tube(so or "Rosa", ROSA, pts, [r * (1 - .6 * i / (len(pts) - 1)) for i in range(len(pts))], seg=seg, caps=0)


# ------------------------------------------------------------------------------------------------- o telhado
CAIXA_U, CAIXA_W, CAIXA_V = -3.2, .8, 1.5  # o meio da caixa do gramofone e a altura do tampo em que ela pousa
DISCO = (CAIXA_U + .3, CAIXA_V + 3.62, CAIXA_W + .5)


def corneta(k):
    """A boca do gramofone, no eixo +z do pincel: oito pétalas gordas, douradas na beirada e por fora, e vinho lá dentro."""
    # cada anel: (quantos pontos, [(raio, fundo) do vinco, do ombro e do meio da pétala])
    an = [(16, [(.62, 0.0)] * 3), (16, [(.9, 2.5), (.95, 2.5), (.95, 2.5)]), (16, [(1.5, 4.9), (1.64, 4.9), (1.64, 4.9)]), (16, [(2.55, 6.7), (2.95, 6.95), (2.95, 6.95)]),
          (32, [(3.85, 8.0), (4.6, 8.45), (4.75, 8.5)]), (32, [(4.6, 8.35), (5.6, 8.8), (5.85, 8.85)])]

    def p(j, i, dentro=0.0):
        n, tipos = an[j]
        i %= n
        casa = i % (n // 8)
        r, z = tipos[0 if casa == 0 else 2 if casa == n // 16 else 1]
        t = 2 * math.pi * i / n
        return ((r - dentro) * math.cos(t), (r - dentro) * math.sin(t), z + dentro * .9)

    def pele(label, cor, js, fora, d=0.0):
        voltas = []
        for j in js:
            na, nb = an[j][0], an[j + 1][0]
            for i in range(na):
                q = [p(j, i, d), p(j + 1, i * (nb // na), d)] + ([p(j + 1, 2 * i + 1, d)] if nb > na else []) + [p(j + 1, (i + 1) * (nb // na), d), p(j, i + 1, d)]
                voltas.append(q[::-1] if fora else q)
        k.faces(label, cor, voltas)

    d = .14
    pele("Ouro", OURO, (0, 1, 2, 3, 4), True)
    k.faces("Ouro", OURO, [[p(5, i), p(5, i + 1), p(5, i + 1, d), p(5, i, d)] for i in range(32)])
    pele("Ouro", OURO, (4,), False, d)
    pele("Vinho", VINHO, (2, 3), False, d)
    k.faces("Tinta", TINTA, [[p(2, i, d) for i in range(1, 16, 2)]])  # a garganta escura: pelos pontos de fora do anel, para não sobrar fresta


def renda(k, u0, u1, v, w, bico=1.1, desce=1.0, cor=CREME):
    """A beirada de crochê pendurada num tampo (em v), de u0 a u1: um bico redondo do lado do outro, cada um com o furinho."""
    n = max(2, round((u1 - u0) / bico))
    b = (u1 - u0) / n
    for i in range(n):
        c, m = u0 + (i + .5) * b, b / 2
        alto = desce * (1.0 if i % 2 else .78)
        k.faces("Creme", cor, [[(c - m, v, w), (c - m, v - alto * .5, w + .1), (c - m * .6, v - alto * .86, w + .14), (c, v - alto, w + .15), (c + m * .6, v - alto * .86, w + .14),
                                (c + m, v - alto * .5, w + .1), (c + m, v, w)]])
        z = w + .15
        k.faces("Vinho", VINHO, [[(c - .16, v - alto * .56, z), (c, v - alto * .78, z + .02), (c + .16, v - alto * .56, z), (c, v - alto * .34, z)]])


def chapa(k, label, cor, cont, z0, z1, borda=0.0, borda_cor=None):
    """Um entalhe encostado na parede: a frente (em z1), a beirada chanfrada e os lados; as costas ninguém vê."""
    cont = nk.ccw(cont)
    n = len(cont)
    frente = encolhe(cont, borda) if borda else cont
    zb = z1 - borda * .7
    k.faces(label, cor, [[(*p, z1) for p in frente]])
    if borda:
        k.faces(*(borda_cor or (label, cor)), [[(*cont[i], zb), (*cont[(i + 1) % n], zb), (*frente[(i + 1) % n], z1), (*frente[i], z1)] for i in range(n)])
    k.faces(*(borda_cor or (label, cor)), [[(*cont[i], z0), (*cont[(i + 1) % n], z0), (*cont[(i + 1) % n], zb), (*cont[i], zb)] for i in range(n)])


def telhado():
    m = nk.telhado(LOJA)
    m.spin("Disco", (-DISCO[0], DISCO[1], -DISCO[2]), (0, 1, 0))
    F = rua(m)
    B = F.at((CAIXA_U, 0, CAIXA_W))
    # o tampo do armário, com a toalhinha pendurada nele
    tampo = soft(rect(12.6, 9.2), 1.2, 2)
    volta(B, "Nogueira2", NOG2, tampo, [(.5, 0), (.5, .8), (0, 1.1), (0, CAIXA_V)])
    B.flat("Creme", CREME, tampo, y=CAIXA_V)
    renda(B, -5.6, 5.6, CAIXA_V + .02, 4.6, 1.12, 1.25)
    renda(B.at(rot=(0, 90, 0)), -3.9, 3.9, CAIXA_V + .02, 6.3, 1.12, 1.25)
    # a caixa: pés de bola, corpo de cantos redondos e as molduras
    for u, w in ((-3.7, 2.7), (3.7, 2.7), (3.7, -2.5)):
        roda(B.at((u, CAIXA_V, w)), "Ouro2", OURO2, [(.45, 0), (.7, .3), (.4, .62)], 7)
    canto = soft(rect(9.2, 6.8), 1.3, 2)
    y = CAIXA_V + .5
    volta(B, "Nogueira2", NOG2, canto, [(-.3, y), (-.42, y + .22), (0, y + .5)])
    B.faces("Nogueira2", NOG2, [[(x, y + .02, z) for x, z in nk.ccw(soft(rect(9.7, 7.3), 1.5, 1))]])  # por baixo: da rua dá para ver entre os pés
    volta(B, "Nogueira", NOG, canto, [(0, y + .5), (.12, y + 1.4), (0, y + 2.2)])
    volta(B, "Nogueira2", NOG2, canto, [(0, y + 2.2), (-.45, y + 2.5), (-.36, y + 2.85)])
    B.flat("Nogueira2", NOG2, soft(rect(9.9, 7.5), 1.45, 2), y=y + 2.85)
    # a marca da casa: a máscara dourada, na frente e do lado de quem chega da praça
    mascara = [(-1.5, .3), (-1.25, -.34), (-.62, -.5), (0, -.16), (.62, -.5), (1.25, -.34), (1.5, .3), (.8, .5), (0, .34), (-.8, .5)]
    for q in (B.at((0, y + 1.32, 3.32)), B.at((4.52, y + 1.32, 0), (0, 90, 0))):
        chapa(q, "Ouro", OURO, mascara, -.05, .1)
        for s in (-1, 1):
            q.decal("Nogueira3", NOG3, oval(.26, .18, 8, s * .68, .02), z=.12)
    # a manivela
    a, c = CAIXA_U + 4.4, CAIXA_W - 1.7
    F.tube("Ouro2", OURO2, [(a, y + 1.1, c), (a + 1.6, y + 1.1, c), (a + 1.75, y + 1.6, c + .2), (a + 1.75, y + 3.2, c + .9)], .2, seg=5, caps=0)
    F.tube("Vinho", VINHO, [(a + 1.7, y + 3.1, c + .9), (a + 2.9, y + 3.1, c + .9)], [.3, .42], seg=6)
    # o disco e o rato que não larga o pino
    D = F.at(DISCO)
    roda(D, "Disco", TINTA, [(3.1, -.28), (3.2, -.1), (3.1, .02), (1.3, .05)], 16)
    roda(D, "Disco", VINHO, [(1.3, .05), (0, .07)], 9)
    D.tube("Disco", OURO, [(0, 0, 0), (0, .95, 0)], .17, seg=5)
    rato_no_disco(D)
    # o braço, o cotovelo e a boca
    b, d = CAIXA_U - 3.2, CAIXA_W - 2.3
    F.tube("Ouro", OURO, [(b, y + 2.8, d), (b - .25, y + 4.6, d - .4), (b + .4, y + 6.0, d - .7), (b + 1.9, y + 6.6, d - .2), (b + 3.3, y + 6.75, d + 1.0)], [.62, .5, .54, .6, .66], seg=8, caps=0)
    corneta(F.at((b + 3.1, y + 6.73, d + .8), (-7, 45, 0), .98))
    return nk.pronto(m)


def rato_no_disco(D):
    """O rato foi roubar o disco e o disco ligou: agarrado no pino, voando de lado."""
    so = "Disco"
    q = D.at((0, .62, 0), (0, 25, 0))
    q.ball(so, RATO, 1.0, pos=(1.65, .28, 0), rot=(0, 0, 10), scale=(.92, .58, .6), seg=7, rings=4)
    for s in (-1, 1):
        q.tube(so, RATO, [(1.15, .2, s * .36), (.12, .12, s * .1)], [.18, .15], seg=4)
        q.tube(so, RATO, [(2.2, .3, s * .3), (2.95, .5 + s * .14, s * .52)], [.21, .15], seg=4, caps=0)
        q.ball(so, ROSA, 1.0, pos=(3.12, .56 + s * .15, s * .56), scale=(.16, .22, .16), seg=5, rings=2)
    rabo(q, [(2.45, .5, 0), (3.2, .86, .1), (3.8, .7, -.15), (4.3, 1.0, .1)], so, .14)
    rato_cabeca(q.at((.72, .84, .05), (-14, 62, -14)), so, olha=(.1, .5), boca=True)


# ------------------------------------------------------------------------------------------------- a fachada
def coluna(k, alto, r, seg=5):
    """Uma perna de mesa torneada, encostada na parede: a pata de leão, o vaso, o fuste e o capitel, com os anéis dourados."""
    a = dict(a0=-12.0, a1=192.0)
    roda(k, "Nogueira2", NOG2, [(r * 1.1, 1.05), (r * .7, 1.4), (r * 1.04, 2.7), (r * .6, 4.35)], seg, **a)
    roda(k, "Nogueira2", NOG2, [(r * .62, 4.6), (r * .86, 6.7), (r * .62, alto - 1.3)], seg, **a)
    roda(k, "Ouro", OURO, [(r * .6, 4.25), (r * 1.02, 4.48), (r * .6, 4.7)], seg, **a)
    roda(k, "Ouro", OURO, [(r * .62, alto - 1.35), (r * 1.1, alto - .85), (r * 1.15, alto)], seg, **a)
    roda(k.at((0, 0, r * .3)), "Ouro", OURO, [(r * .75, .0), (r * 1.3, .5), (r * .9, 1.08)], seg, **a)


def leque(k, label, cor, r, abre=210, n=5, alto=.2, gomo=.82, costas=False):
    """Uma concha entalhada (o enfeite dos cantos): os gomos em volta de um ponto, estufados no meio. costas: fechada atrás, para o que gira."""
    pts = []
    for i in range(2 * n + 1):
        t = math.radians(90 - abre / 2 + abre * i / (2 * n))
        q = r * (1.0 if i % 2 else gomo)
        pts.append((q * math.cos(t), q * math.sin(t), .0))
    k.faces(label, cor, [[(0, 0, alto), a, b] for a, b in zip(pts, pts[1:])])
    k.faces(label, cor, [[(0, 0, alto), pts[-1], pts[0]]])
    if costas:
        k.faces(label, cor, [(pts[:1] + pts[1::2] + pts[-1:])[::-1]])


def moldura_de_quadro(F, s):
    """A vitrine é um quadro: as conchas entalhadas nos quatro cantos da moldura dourada."""
    for u, v, g in ((6.3, 2.8, 135), (16.7, 2.8, -135), (6.3, 9.75, 45), (16.7, 9.75, -45)):
        q = F.at((s * u, v, fk.FUNDO + .3), (0, 0, g * s))
        leque(q, "Ouro", OURO, .95, 230, 5, .28)
        if v > 5:
            q.dome("Ouro2", OURO2, .26, .2, pos=(0, 0, .16), rot=(90, 0, 0), seg=6, rings=1)


def puxador(k, larg=.62):
    """A alça dourada de gaveta, pendurada em duas bolinhas."""
    k.tube("Ouro", OURO, [(-larg, .1, .06), (-larg * .72, -.3, .2), (larg * .72, -.3, .2), (larg, .1, .06)], [.13, .1, .1, .13], seg=4, caps=0)


def gaveta(m, F, s, aberta=False):
    """O gavetão do pé do armário, com os dois puxadores e a fechadura."""
    w = fk.FUNDO + (.86 if aberta else .16)
    a, b = sorted((s * 6.5, s * 16.6))
    F.at((0, 0, fk.FUNDO + .02)).decal("Nogueira3", NOG3, fk.ret(a - .2, b + .2, .42, 2.24))
    if aberta:
        for u, g in ((a + .12, -90), (b - .12, 90)):
            F.at((u, 1.3, fk.FUNDO + .4), (0, g, 0)).quad("Nogueira2", NOG2, .9, 1.5)
        F.faces("Nogueira3", NOG3, [[(a + .1, 1.85, w), (b - .1, 1.85, w), (b - .1, 1.85, fk.FUNDO), (a + .1, 1.85, fk.FUNDO)]])
    fk.placa(m, "Nogueira", NOG, fk.ret(a, b, .55, 2.12, .22, 1), w - .1, w + .16, borda=.12)
    F.at((0, 0, w + .18)).decal("Nogueira2", NOG2, fk.ret(a + .45, b - .45, .86, 1.82, .2, 1))
    for u in (a + 2.3, b - 2.3):
        puxador(F.at((u, 1.42, w + .18)))
    q = F.at(((a + b) / 2, 1.34, w + .18))
    q.decal("Ouro", OURO, [(x * .34, y * .44) for x, y in ((-.7, -1), (.7, -1), (1, -.2), (.7, .5), (0, 1), (-.7, .5), (-1, -.2))], z=.02)
    q.decal("Tinta", TINTA, [(-.09, -.24), (.09, -.24), (.05, 0), (.1, .1), (0, .2), (-.1, .1), (-.05, 0)], z=.04)


def cortina(F, s):
    """O veludo da cortina, de um lado do letreiro: as pregas, a barra em ondas e a franja dourada."""
    a, b, n = 11.5, 17.75, 11
    perfil = fk.quarto(2, v1=12.72, w1=2.62)[::-1]  # da parede para a frente
    us = passo(a, b, n - 1)
    alto = lambda i: 10.66 - .24 * math.sin(math.pi * (i % 5) / 5)  # noqa: E731
    linhas = []
    for j, (w, v) in enumerate(perfil):
        linhas.append([(s * us[i], v, w + (0.0 if j == 0 else .15 * (1 if i % 2 else -1))) for i in range(n)])
    w = perfil[-1][0] + .04
    linhas.append([(s * us[i], alto(i), w + .15 * (1 if i % 2 else -1)) for i in range(n)])
    F.faces("Vinho", VINHO, [[de[i], de[i + 1], para[i + 1], para[i]][::s] for para, de in zip(linhas, linhas[1:]) for i in range(n - 1)])
    fr = [[(s * us[i], alto(i) + dv, w + .06 + .15 * (1 if i % 2 else -1)) for i in range(n)] for dv in (-.3, .07)]
    F.faces("Ouro", OURO, [[fr[0][i], fr[0][i + 1], fr[1][i + 1], fr[1][i]][::s] for i in range(n - 1)])
    lado = [(s * b, v, w) for w, v in perfil] + [(s * b, 10.5, perfil[-1][0]), (s * b, 10.5, .5)]
    F.faces("Vinho2", VINHO2, [lado[::s]])


def rato_na_gaveta(F):
    """O rato que estava limpando a gaveta das joias: o colar no pescoço, o castiçal do lado e a renda que transborda."""
    w = fk.FUNDO + .5
    k = F.at((10.4, 1.95, w))
    k.ball("Rato", RATO, 1.0, pos=(0, .1, -.05), scale=(.62, .72, .46), seg=7, rings=4)
    rato_cabeca(k.at((0, 1.1, .0), (4, 40, 0), 1.06), olha=(-.5, -.1))
    for i in range(5):  # o colar de pérolas
        t = math.pi * (1.1 + .8 * i / 4)
        losango(k, "Creme", CREME, .14, (.54 * math.cos(t), .42 + .36 * math.sin(t), .46))
    for s in (-1, 1):
        k.tube("Rato", RATO, [(s * .5, .25, .1), (s * .84, .12, .56)], [.2, .21], seg=5)
    F.at((13.2, 2.12, fk.FUNDO + 1.06)).slab("Creme", CREME, [(-1.0, .05), (-1.0, -.4), (-.66, -.76), (-.33, -.5), (0, -.9), (.33, -.5), (.66, -.76), (1.0, -.4), (1.0, .05)], .06)
    c = F.at((8.0, 1.9, w), (0, 0, 8))
    roda(c, "Ouro", OURO, [(.12, 0), (.13, .65), (.4, .85), (.4, .98), (0, .98)], 6)
    roda(c, "Creme", CREME, [(.17, .95), (.15, 1.7), (0, 1.75)], 5)


def fita(F, u, v, g, comp, w):
    """Um pedaço de fita crepe, de pontas picotadas."""
    x, y = comp / 2, .2
    F.at((u, v, w), (0, 0, g)).decal("Creme2", CREME2, [(-x, -y), (x, -y), (x - .1, -.06), (x, .07), (x - .08, y), (-x, y), (-x + .1, .05), (-x, -.08)])


def fachada():
    m = nk.fachada(LOJA)
    F = rua(m)
    fk.parede(m, NOG)
    for s in (-1, 1):
        a, b = sorted((s * 5.02, s * 18))
        fk.bloco(m, "Nogueira3", NOG3, a, b, 0, .34, fk.FUNDO - .1, fk.FUNDO + .3, .1)
        for u in (5.5, 17.36):
            coluna(F.at((s * u, 0, fk.FUNDO - .05)), 10.3, .47 if u < 6 else .5)
        moldura_de_quadro(F, s)
        gaveta(m, F, s, aberta=s > 0)
        cortina(F, s)
    fk.vitrine(m, OURO, canto=.9, larg=.55, passos=1, peitoril=NOG2)  # as conchas tapam os cantos
    fk.caixa(m, "Nogueira2", NOG2, -5.95, 5.95, 10.02, 10.7, -fk.FUNDO, .9)
    fk.cornija(m, NOG2)
    rato_na_gaveta(F)
    # o vidro trincado, com a fita
    t = F.at((-14.9, 4.6, .09))
    t.faces("Tinta", TINTA, [[(0, 0, 0), (1.45, 1.5, 0), (1.5, 1.42, 0)][::-1], [(0, 0, 0), (-1.5, .8, 0), (-1.46, .92, 0)][::-1], [(0, 0, 0), (.9, -1.45, 0), (1.0, -1.42, 0)], [(0, 0, 0), (-.9, -1.4, 0), (-.8, -1.44, 0)]])
    fita(F, -14.9, 4.65, 38, 2.5, .11)
    fita(F, -14.95, 4.6, -44, 2.3, .13)
    # por baixo da cortina e atrás do letreiro
    F.faces("Vinho2", VINHO2, [[(-17.7, 10.5, .5), (17.7, 10.5, .5), (17.7, 10.5, 2.6), (-17.7, 10.5, 2.6)], [(-11.6, 10.4, 2.62), (11.6, 10.4, 2.62), (11.6, 12.9, 2.62), (-11.6, 12.9, 2.62)]])
    letreiro(m, F)
    return nk.pronto(m)


def contorno_antigo(meia, alta, c, n=2):
    """Uma placa de cantos mordidos para dentro, como etiqueta de museu."""
    pts = []
    for su, sv, a0 in ((1, -1, 180), (1, 1, 270), (-1, 1, 0), (-1, -1, 90)):  # o canto e por onde o arco (côncavo) começa
        for i in range(n + 1):
            t = math.radians(a0 - 90 * i / n)
            pts.append((su * meia + c * math.cos(t), sv * alta + c * math.sin(t)))
    return pts


def letreiro(m, F):
    w1 = fk.PLACA_W - .1
    fora, dentro = contorno_antigo(12.0, 1.3, .62), contorno_antigo(11.66, .97, .62)
    fk.placa(m, "Vinho2", VINHO2, fora, w1 - .3, w1, pos=(0, fk.PLACA_V), costas=True)
    fk.junta(m, "Ouro", OURO, fk.shape_moldura, fk.em((0, fk.PLACA_V, 0)), "", fora=fora, dentro=dentro, w0=w1 - .05, w1=w1 + .26, borda=.28)
    for s in (-1, 1):  # as flores entalhadas das pontas
        q = F.at((s * 10.5, fk.PLACA_V, w1))
        leque(q, "Ouro", OURO, .72, 360, 6, .24, .7)
        q.dome("Vinho", VINHO, .2, .16, pos=(0, 0, .2), rot=(90, 0, 0), seg=6, rings=1)
    nk.nome(m, "TREM VELHO", "OLD STUFF", "Shrikhand-Regular", 1.72, LETRA, OURO2, largura=18.4, w=w1, fundo=.3, recuo=.07, grossura=0, tol=.05, tol_borda=.13)


# ------------------------------------------------------------------------------------------------- a sala
PAPEL, PAPEL2 = rgb(128, 46, 62), rgb(152, 66, 78)
L_LAMBRI = 4.7  # até onde vai a madeira da parede


def paredes(k):
    """O lambri de almofadas, a régua, o papel de parede listrado e a sanca dourada, nas três paredes."""
    for lado, a, b in (("dir", -Z1, -Z0), ("esq", Z0, Z1), ("fundo", -X, X)):
        w = parede(k, lado)
        w.faces("Nogueira", NOG, [[(a, 0, .1), (b, 0, .1), (b, 4.2, .1), (a, 4.2, .1)]])
        faixa(w, "Nogueira3", NOG3, a, b, [(0, .3), (.55, .3), (.75, .1)])
        faixa(w, "Nogueira2", NOG2, a, b, [(4.05, .1), (4.2, .36), (4.5, .42), (4.68, .3), (4.74, .06)])
        n = round((b - a) / 4.1)
        d = (b - a) / n
        for i in range(n):
            w.decal("Nogueira2", NOG2, soft(rect(d - 1.0, 2.5, a + (i + .5) * d, 2.38), .26, 1), z=.13)
        w.faces("Papel", PAPEL, [[(a, 4.7, .04), (b, 4.7, .04), (b, H, .04), (a, H, .04)]])
        n = round((b - a) / 2.5)
        d = (b - a) / n
        w.faces("Papel2", PAPEL2, [[(u - .45, 4.72, .07), (u + .45, 4.72, .07), (u + .45, 11.3, .07), (u - .45, 11.3, .07)] for u in (a + (i + .5) * d for i in range(n))])
        faixa(w, "Ouro2", OURO2, a, b, [(11.15, .06), (11.25, .3), (11.6, .5), (11.98, .62)])


def quadro(w, u, y, larg, alt, oval_=False, giro=0.0, fundo=None, concha=True):
    """Uma moldura dourada gorda na parede. Devolve o pincel da tela (a frente dela em z = 0)."""
    q = w.at((u, y, 0), (0, 0, giro))
    b = .42
    fora = oval(larg / 2, alt / 2, 14) if oval_ else soft(rect(larg, alt), .3, 1)
    den = oval(larg / 2 - b, alt / 2 - b, 14) if oval_ else soft(rect(larg - 2 * b, alt - 2 * b), .16, 1)
    meio = [((p[0] + r[0]) / 2, (p[1] + r[1]) / 2) for p, r in zip(fora, den)]
    n = len(fora)
    for (pa, za), (pb, zb), cor, rot in (((fora, .1), (meio, .46), OURO, "Ouro"), ((meio, .46), (den, .24), OURO2, "Ouro2")):
        q.faces(rot, cor, [[(*pa[i], za), (*pa[(i + 1) % n], za), (*pb[(i + 1) % n], zb), (*pb[i], zb)] for i in range(n)])
    if fundo:
        q.decal(*fundo, den, z=.22)
    if concha:
        lugar = ((0, alt / 2 - .12, 0), (0, -alt / 2 + .12, 180)) if oval_ else [(sx * (larg / 2 - .2), sy * (alt / 2 - .2), {(1, 1): -45, (-1, 1): 45, (-1, -1): 135, (1, -1): -135}[(sx, sy)]) for sx in (-1, 1) for sy in (-1, 1)]
        for x, yy, g in lugar:
            leque(q.at((x, yy, .3), (0, 0, g)), "Ouro", OURO, .52, 220, 4, .2)
    return q.at((0, 0, .24))


def retrato(q, s=1.0, quem="avo"):
    """Um rato pintado na tela: o avô de cartola e bigodão, a avó de touca ou o bebê de chupeta."""
    p = q.at((0, 0, 0), (0, 0, 0), (s, s, 1))
    roupa = {"avo": ("Azul", AZUL), "avoa": ("Vinho", VINHO), "bebe": ("Creme", CREME)}[quem]
    p.decal(*roupa, [(-.95, -1.3), (.95, -1.3), (.72, -.62), (.3, -.4), (-.3, -.4), (-.72, -.62)], z=.02)
    if quem == "avoa":
        p.decal("Creme", CREME, oval(.86, .82, 11, 0, .34), z=.03)
    for l in (-1, 1):
        p.decal("Rato", RATO, oval(.34, .34, 8, l * .56, .52), z=.05)
        p.decal("Rosa", ROSA, oval(.2, .2, 6, l * .56, .52), z=.07)
    p.decal("Rato", RATO, oval(.56, .52, 11, 0, 0), z=.09)
    p.decal("Rato", RATO, oval(.3, .26, 8, 0, -.36), z=.1)
    p.decal("Mascara", TINTA, [(-.6, .2), (-.5, -.04), (-.16, -.06), (0, .02), (.16, -.06), (.5, -.04), (.6, .2), (.3, .3), (0, .22), (-.3, .3)], z=.115)
    for l in (-1, 1):
        p.decal("Olho", OLHO, oval(.13, .14, 7, l * .24, .12), z=.135)
        p.decal("Mascara", TINTA, oval(.07, .08, 5, l * .24 + .03, .1), z=.15)
    p.decal("Rosa", ROSA, oval(.09, .07, 6, 0, -.26), z=.135)
    if quem == "avo":
        p.decal("Mascara", TINTA, [(-.62, .52), (.62, .52), (.6, .62), (.4, .62), (.36, 1.2), (-.36, 1.2), (-.4, .62), (-.6, .62)], z=.13)
        p.decal("Vinho", VINHO, rect(.78, .13, 0, .72), z=.15)
        for l in (-1, 1):
            p.decal("Creme", CREME, [(0, -.36), (l * .3, -.34), (l * .62, -.18), (l * .5, -.46), (l * .22, -.52), (0, -.44)], z=.14)
        for i in range(6):  # o monóculo
            t0, t1 = math.pi * i / 3, math.pi * (i + 1) / 3
            p.faces("Ouro", OURO, [[(.24 + r * math.cos(t), .12 + r * math.sin(t), .16) for r, t in ((.17, t0), (.23, t0), (.23, t1), (.17, t1))]])
    elif quem == "avoa":
        p.decal("Creme", CREME, [(-.5, .3), (-.3, .44), (0, .48), (.3, .44), (.5, .3), (.4, .62), (0, .74), (-.4, .62)], z=.13)
        for i in range(5):
            t = math.pi * (1.15 + .7 * i / 4)
            p.decal("Creme", CREME, oval(.075, .075, 5, .44 * math.cos(t), -.5 + .28 * math.sin(t)), z=.05)
    else:
        p.decal("Azul", AZUL, oval(.17, .17, 7, 0, -.46), z=.15)
        p.decal("Ouro", OURO, oval(.08, .08, 5, 0, -.46), z=.17)


def quadro_cortado(w, u, y):
    """A moldura vazia: alguém levou a tela com um estilete e deixou os fiapos."""
    larg, alt = 4.3, 3.3
    q = quadro(w, u, y, larg, alt, giro=-5)
    a, b = larg / 2 - .44, alt / 2 - .44
    rng = random.Random(4)
    for (xa, ya), (xb, yb), d in (((-a, -b), (a, -b), (0, 1)), ((a, -b), (a, b), (-1, 0)), ((a, b), (-a, b), (0, -1)), ((-a, b), (-a, -b), (1, 0))):
        pts = [(xa + (xb - xa) * i / 5, ya + (yb - ya) * i / 5) for i in range(6)]
        fun = [(x + d[0] * h, yy + d[1] * h) for (x, yy), h in zip(pts, [.05] + [rng.uniform(.08, .5) for _ in range(4)] + [.05])]
        q.faces("Creme2", CREME2, [[(*pts[i], 0), (*pts[i + 1], 0), (*fun[i + 1], .02), (*fun[i], .02)] for i in range(5)])


def general_pombo(w, u, y):
    """O retrato do dono do pedaço: o General Pombo, de chapéu de dois bicos e medalha, em cima do sofá."""
    q = quadro(w, u, y, 4.4, 5.0, fundo=("Musgo", MUSGO))
    q.decal("Azul", AZUL, [(-1.65, -2.05), (1.65, -2.05), (1.5, -1.0), (.7, -.35), (-.7, -.35), (-1.5, -1.0)], z=.03)
    q.decal("Creme", CREME, [(-.42, -2.05), (.42, -2.05), (.55, -.5), (-.55, -.5)], z=.05)
    for l in (-1, 1):  # as dragonas
        q.decal("Ouro", OURO, oval(.5, .24, 8, l * 1.2, -.85), z=.06)
        q.decal("Ouro", OURO, oval(.09, .09, 5, l * .72, -1.2), z=.06)
        q.decal("Ouro", OURO, oval(.09, .09, 5, l * .66, -1.65), z=.06)
    q.decal("Rato", RATO, oval(.74, .86, 11, 0, .2), z=.07)
    q.decal("Rato", RATO, [(-.6, -.6), (.6, -.6), (.72, .1), (-.72, .1)], z=.065)
    q.decal("Mascara", TINTA, [(-.78, .5), (-.68, .12), (-.2, .1), (0, .2), (.2, .1), (.68, .12), (.78, .5), (.35, .62), (0, .5), (-.35, .62)], z=.095)
    for l in (-1, 1):
        q.decal("Olho", OLHO, oval(.21, .22, 8, l * .33, .34), z=.115)
        q.decal("Mascara", TINTA, oval(.1, .11, 6, l * .33 - .06, .3), z=.135)
        q.decal("Rato", RATO, rect(.5, .15, l * .33, .5), z=.15)  # a pálpebra de quem se acha
    q.faces("Ouro", OURO, [[(-.2, .02, .1), (0, -.36, .34), (.2, .02, .1), (0, .14, .3)], [(-.2, .02, .1), (.2, .02, .1), (0, -.36, .34)][::-1]])
    q.decal("Nogueira3", NOG3, [(-1.5, .8), (-.8, .74), (0, .92), (.8, .74), (1.5, .8), (1.1, 1.35), (.5, 1.78), (0, 1.9), (-.5, 1.78), (-1.1, 1.35)], z=.12)
    q.decal("Vinho", VINHO, oval(.26, .26, 8, 0, 1.3), z=.14)
    q.decal("Creme", CREME, oval(.12, .12, 6, 0, 1.3), z=.16)


def toca(w, u):
    """A porta da casa dos ratos no rodapé: o batente, a moeda na entrada e o par de olhos lá dentro."""
    q = w.at((u, 0, .12))
    arco = soft([(-.78, 0), (.78, 0), (.78, 1.75), (-.78, 1.75)], [0, 0, .76, .76], 3)
    fora = soft([(-1.02, 0), (1.02, 0), (1.02, 2.02), (-1.02, 2.02)], [0, 0, 1.0, 1.0], 3)
    n = len(arco)
    q.faces("Ouro2", OURO2, [[(*fora[i], .06), (*fora[(i + 1) % n], .06), (*arco[(i + 1) % n], .26), (*arco[i], .26)] for i in range(1, n)])
    q.decal("Tinta", TINTA, arco, z=.22)
    for l in (-1, 1):
        q.decal("Olho", OLHO, oval(.2, .24, 8, l * .27, .92), z=.24)
        q.decal("Mascara", TINTA, oval(.1, .12, 6, l * .27 + .05, .88), z=.262)
    for x, y, r in ((.62, .06, .3), (.8, .16, .26)):
        q.cyl("Ouro", OURO, .1, r, pos=(x, y, .52), seg=6)


def mola(k, r, h, voltas, seg=6, label="Ouro2", cor=OURO2):
    n = int(voltas * seg)
    k.tube(label, cor, [(r * math.cos(2 * math.pi * i / seg), h * i / n, r * math.sin(2 * math.pi * i / seg)) for i in range(n + 1)], .07, seg=3, caps=0)


def sofa(k):
    """O sofá da visita: o encosto de corcova com a madeira entalhada, a almofada rasgada com a mola de fora e, no canto, o ladrão que achou que o lençol
    ia resolver."""
    p = parede(k, "dir").at((-17.8, 0, 0))
    chao_ = [(-3.55, .15), (3.55, .15), (3.55, 2.35), (-3.55, 2.35)]
    volta(p, "Nogueira2", NOG2, soft(chao_, [0, 0, .5, .5], 2), [(.1, .5), (0, .7), (0, 1.12)], abre=lambda x, z: z < .3)
    for x in (-3.1, 3.1):
        roda(p.at((x, 0, 1.95)), "Ouro", OURO, [(.16, 0), (.34, .3), (.2, .6)], 6)
    corc = soft([(-3.3, 1.2), (3.3, 1.2), (3.42, 3.5), (1.95, 3.85), (0, 4.7), (-1.95, 3.85), (-3.42, 3.5)], [0, 0, .5, .8, 1.7, .8, .5], 3)
    chapa(p, "Nogueira2", NOG2, corc, .1, .78, .16)
    chapa(p, "Musgo", MUSGO, encolhe(corc, .26), .78, 1.0, .17)
    leque(p.at((0, 4.42, .8)), "Ouro", OURO, .5, 200, 5, .24)
    for x, y in ((-2.1, 2.7), (-.7, 3.2), (.7, 3.2), (2.1, 2.7), (0, 2.35), (-1.4, 2.2), (1.4, 2.2)):
        p.dome("Ouro2", OURO2, .13, .08, pos=(x, y, .98), rot=(90, 0, 0), seg=5, rings=1)
    for a, b in ((-3.1, -.06), (.06, 3.1)):  # as almofadas do assento
        perfil = [(1.12, 2.3), (1.24, 2.44), (1.6, 2.46), (1.8, 2.28), (1.86, 1.6), (1.8, .9)]
        faixa(p, "Musgo", MUSGO, a, b, perfil)
        for x, s in ((a, 1), (b, -1)):
            p.faces("Musgo", MUSGO, [[(x, y, z) for y, z in perfil][::-s]])
    for x in (-3.4, 3.4):  # os braços de rolo
        roda(p.at((x, 2.3, 0), (90, 0, 0)), "Musgo", MUSGO, [(.56, .3), (.56, 2.4), (.44, 2.5), (0, 2.5)], 10)
        faixa(p.at((x, 0, 0)), "Musgo", MUSGO, -.36, .36, [(1.1, 2.4), (2.2, 2.4)])
        p.faces("Musgo", MUSGO, [[(x - s * .36, 1.1, 2.4), (x - s * .36, 1.1, .6), (x - s * .36, 2.2, .6), (x - s * .36, 2.2, 2.4)][::-s] for s in ((1,) if x > 0 else (-1,))])
        leque(p.at((x, 2.3, 2.46)), "Ouro", OURO, .4, 360, 6, .14, .74)
    # o rasgo e a mola
    q = p.at((1.75, 1.8, 1.4))
    q.flat("Creme", CREME, [(-.8, -.1), (-.3, -.42), (.15, -.3), (.62, -.45), (.85, .05), (.4, .2), (.2, .48), (-.25, .28), (-.7, .4)], y=.04)
    mola(q.at((0, .0, 0), (0, 0, -14)), .32, 1.45, 2.5, 5)
    q.at((.36, 1.5, 0), (0, 0, -14)).dome("Musgo", MUSGO, .42, .2, seg=7, rings=1)
    lencol(p.at((-1.7, 0, 1.12)))


def lencol(k):
    """Embaixo do lençol, de tênis: a cabeça, os joelhos e a barra ondulada; os olhos aparecem pelos furos."""
    n = 9
    an = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    perfil = [(1.34, 1.15, 1.78), (.98, .88, 2.6), (.72, .7, 3.35), (.78, .76, 3.85), (.6, .6, 4.45)]
    rows = [[(rx * c, y, rz * s) for c, s in an] for rx, rz, y in perfil]
    k.faces("Creme", CREME, [[a[(i + 1) % n], a[i], b[i], b[(i + 1) % n]] for a, b in zip(rows, rows[1:]) for i in range(n)])
    k.faces("Creme", CREME, [[rows[-1][(i + 1) % n], rows[-1][i], (0, 4.72, 0)] for i in range(n)])
    # o pano que cai do assento, com os joelhos, e os tênis
    for l in (-1, 1):
        k.ball("Creme", CREME, 1.0, pos=(l * .5, 1.98, .92), scale=(.48, .4, .62), seg=6, rings=3)
        t = k.at((l * .5, 0, 1.42), (0, l * 12, 0))
        t.ball("Vinho", VINHO, 1.0, pos=(0, .38, 0), scale=(.3, .34, .56), seg=6, rings=3)
        t.box("Creme", CREME, (.58, .15, 1.05), pos=(0, .16, 0))
    k.decal("Creme", CREME, [(-1.15, 1.95), (-1.2, .95), (-.8, .8), (-.4, 1.0), (0, .8), (.4, 1.0), (.8, .8), (1.2, .95), (1.15, 1.95)], z=1.36)
    c = Casca(k, .8, .72, .78, pos=(0, 3.85, 0))
    for l in (-1, 1):
        c.disco("Tinta", TINTA, l * 26, 6, .23, .27, 1.05, 8)
        c.disco("Olho", OLHO, l * 26, 5, .16, .18, 1.08, 7)
        c.disco("Tinta", TINTA, l * 26 + 5, 3, .08, .09, 1.11, 5)


def bau(p):
    """O baú de tampa redonda, com as cintas e o cadeado."""
    corpo = [(.35, 2.4), (1.7, 2.4)]
    tampa = [(1.7, 2.46), (2.1, 2.42), (2.45, 2.1), (2.68, 1.5), (2.74, .7), (2.74, 0)]
    a, b = -3.35, 3.35
    faixa(p, "Nogueira", NOG, a, b, corpo)
    faixa(p, "Nogueira", NOG, a, b, tampa)
    for x, s in ((a, -1), (b, 1)):
        o = [(x, y, z) for y, z in [(.35, 0)] + corpo + tampa]
        p.faces("Nogueira", NOG, [o[::-s]])
    fora = [(y + (.05 if z < 2 else 0), z + .06) for y, z in corpo + tampa[1:]]
    for x in (-2.3, 2.3):
        faixa(p, "Nogueira3", NOG3, x - .24, x + .24, fora)
    for y, h in ((.32, .3), (1.56, .28)):
        faixa(p, "Ouro2", OURO2, a - .04, b + .04, [(y, 2.44), (y + .04, 2.54), (y + h - .04, 2.54), (y + h, 2.44)])
    for x in (-3.0, 3.0):
        losango(p, "Ouro2", OURO2, .34, (x, .2, 2.05), alto=.24)
    p.box("Ouro", OURO, (.8, .9, .24), pos=(0, 1.72, 2.62), r=.1)
    p.decal("Tinta", TINTA, [(-.09, 1.5), (.09, 1.5), (.05, 1.74), (.11, 1.84), (0, 1.96), (-.11, 1.84), (-.05, 1.74)], z=2.76)


def malas(k):
    """A pilha de quem viajou o mundo: o baú, a mala de cinto com o adesivo, a caixa de chapéu que está de olho e a tevê de palha de aço na antena."""
    p = parede(k, "esq").at((17.8, 0, 0))
    bau(p)
    m = p.at((-.95, 3.4, 1.25), (0, 4, 0))
    m.box("Musgo", MUSGO, (4.5, 1.25, 2.1), r=.3)
    for x in (-1.4, 1.4):
        faixa(m, "Creme2", CREME2, x - .17, x + .17, [(-.62, .9), (-.5, 1.09), (.5, 1.09), (.65, .9), (.65, -.9)])
        m.box("Ouro", OURO, (.5, .32, .12), pos=(x, .1, 1.1))
    m.tube("Creme2", CREME2, [(-.5, .1, 1.02), (-.42, .1, 1.34), (.42, .1, 1.34), (.5, .1, 1.02)], .1, seg=3, caps=0)
    q = m.at((.1, -.3, 1.07), (0, 0, 14))
    q.decal("Azul", AZUL, oval(.36, .28, 8, -.62, -.1), z=0)
    q.decal("Ouro", OURO, [(x - .62, y - .1) for x, y in fk.estrela(.24, .11)], z=.02)
    # a caixa de chapéu, de tampa levantada
    c = p.at((2.35, 2.74, 1.3))
    roda(c, "Creme", CREME, [(1.02, 0), (1.02, 1.15)], 10)
    roda(c, "Vinho", VINHO, [(1.05, .3), (1.05, .62)], 10)
    roda(c, "Tinta", TINTA, [(.96, 1.1), (.96, 1.5)], 9)
    for l in (-1, 1):
        c.decal("Olho", OLHO, oval(.17, .15, 7, l * .24 - .1, 1.28), z=.97)
        c.decal("Tinta", TINTA, oval(.08, .09, 5, l * .24 - .06, 1.27), z=.99)
    t = c.at((0, 1.48, 0), (-9, 0, 6))
    roda(t, "Vinho", VINHO, [(1.0, .02), (1.12, 0), (1.1, .36), (.94, .46), (0, .48)], 10)
    for g in (-24, 28):  # o laço
        losango(t.at((0, .52, .1), (0, 0, g + 90)), "Creme", CREME, .2, (.04, .34 if g > 0 else -.34, 0), alto=.36)
    tv(p.at((-1.15, 4.03, 1.2), (0, -5, 0)))


def tv(k):
    """A tevê de tubo: a tela azul com o bandido do programa, os botões e a antena de palha de aço."""
    k.box("Nogueira2", NOG2, (3.0, 2.15, 1.9), pos=(0, 1.1, 0), r=.32)
    tela = soft(rect(1.95, 1.55, -.35, 1.12), .46, 2)
    fora = soft(rect(2.25, 1.85, -.35, 1.12), .54, 2)
    n = len(tela)
    k.faces("Creme2", CREME2, [[(*fora[i], .955), (*fora[(i + 1) % n], .955), (*tela[(i + 1) % n], 1.08), (*tela[i], 1.08)] for i in range(n)])
    k.decal("Azul", AZUL, tela, z=1.02)
    k.decal("Rato", RATO, oval(.5, .46, 9, -.35, .98), z=1.045)
    k.decal("Tinta", TINTA, [(-.9, 1.2), (-.8, .92), (-.45, .9), (-.35, .98), (-.25, .9), (.1, .92), (.2, 1.2), (-.35, 1.14)], z=1.065)
    for l in (-1, 1):
        k.decal("Olho", OLHO, oval(.1, .09, 6, -.35 + l * .22, 1.06), z=1.085)
    for y in (1.6, 1.1):
        k.dome("Ouro", OURO, .22, .16, pos=(1.12, y, .94), rot=(90, 0, 0), seg=7, rings=1)
    for l in (-1, 1):
        k.wire("Ouro2", OURO2, [(l * .1, 2.15, 0), (l * 1.15, 4.1, .1)], .05, seg=3)
        k.ball("Rato", RATO, .32, pos=(l * 1.17, 4.15, .1), rot=(20, 30, 0), scale=(1.1, .85, 1), seg=5, rings=3)


def bicicleta(k):
    """A bicicleta de roda gigante, pendurada na parede de quem entra."""
    w = parede(k, "esq").at((6.6, 8.3, .55))

    def aro(x, y, r, seg, raios):
        q = w.at((x, y, 0))
        q.torus("Nogueira3", NOG3, r, .15, rot=(90, 0, 0), seg=seg, tseg=3)
        for i in range(raios):
            t = math.pi * (i + .5) / raios
            c, s, e = math.cos(t), math.sin(t), .05
            q.decal("Ouro2", OURO2, [(-r * c - s * e, -r * s + c * e), (-r * c + s * e, -r * s - c * e), (r * c + s * e, r * s - c * e), (r * c - s * e, r * s + c * e)], z=.02 * i)
        losango(q, "Ouro", OURO, .24, (0, 0, .04))
    aro(-.9, .1, 2.0, 15, 4)
    aro(2.35, -1.35, .62, 7, 2)
    w.tube("Vinho", VINHO, [(-.9, .1, .22), (-.8, 2.35, .22), (.5, 2.0, .22), (1.6, .3, .22), (2.35, -1.35, .22)], .13, seg=4)
    w.tube("Ouro2", OURO2, [(-1.35, 2.75, .5), (-.8, 2.5, .22), (-1.1, 2.75, -.1)], .1, seg=3)
    w.ball("Nogueira", NOG, 1.0, pos=(.1, 2.42, .22), rot=(0, 0, -12), scale=(.55, .16, .26), seg=6, rings=3)


def cadeira(k, cor=("Vinho", VINHO)):
    """Uma cadeira de encosto oval, pendurada de pernas para o ar: y para longe do teto, o encosto do lado de -z."""
    a = soft(rect(1.95, 1.85), .5, 2)
    volta(k, "Nogueira2", NOG2, a, [(.1, 1.78), (0, 1.86), (0, 2.02)])
    k.faces("Nogueira2", NOG2, [[(x, 1.78, z) for x, z in encolhe(a, .1)]])
    volta(k, *cor, a, [(.1, 2.0), (.12, 2.14), (.34, 2.26)])
    k.flat(*cor, encolhe(a, .34), y=2.26)
    for x in (-.75, .75):
        for z in (-.7, .7):
            k.tube("Nogueira2", NOG2, [(x * 1.12, .05, z * 1.12), (x, 1.85, z)], [.09, .14], seg=4, caps=0)
    k.torus("Nogueira2", NOG2, .72, .12, pos=(0, 3.2, -.9), rot=(80, 0, 0), scale=(1, 1, 1.15), seg=8, tseg=3)
    q = k.at((0, 3.2, -.9), (-10, 0, 0))
    o = oval(.64, .76, 8)
    q.decal(*cor, o, z=0)
    q.faces(*cor, [[(x, y, -.02) for x, y in o][::-1]])


def teto(k):
    nk.forro(k, NOG, "Nogueira")
    for z in (6.2, 19.4):
        k.faces("Nogueira2", NOG2, [[(X, ya, z + za), (X, yb, z + zb), (-X, yb, z + zb), (-X, ya, z + za)] for (ya, za), (yb, zb) in
                                    (((H, -.55), (H - .42, -.5)), ((H - .42, -.5), (H - .6, -.3)), ((H - .6, -.3), (H - .6, .3)), ((H - .6, .3), (H - .42, .5)), ((H - .42, .5), (H, .55)))])
    lustre(k.at((0, H - .05, 12.8)))
    cadeira(k.at((13.4, H - .06, 23.0), (180, -40, 0)), ("Musgo", MUSGO))


def gato(w, u, y):
    """O troféu da família: a cabeça de um gato de pelúcia na placa de madeira, com olho de botão e a costura na testa."""
    q = w.at((u, y, 0))
    placa_ = soft([(-1.75, .9), (1.75, .9), (1.75, -.5), (0, -2.35), (-1.75, -.5)][::-1], [.5, .5, .5, .3, .5], 2)
    chapa(q, "Nogueira2", NOG2, placa_, .05, .32, .12)
    c = Casca(q, 1.22, 1.05, .95, pos=(0, 0, .85), rot=(6, 0, 0))
    c.bola("Ouro2", OURO2, 9, 5)
    for s_ in (-1, 1):
        q.at((s_ * .8, .72, .8), (0, 0, s_ * -26)).lathe("Ouro2", OURO2, [(.46, 0), (0, .85)], seg=5)
        c.disco("Olho", OLHO, s_ * 26, 10, .3, .3, 1.03, 8)
        for g in (45, -45):
            p = c.p(s_ * 26, 10, 1.06)
            q.at((0, 0, .85), (6, 0, 0)).at((p[0], p[1], p[2])).at(rot=(-8, s_ * 26, g)).decal("Tinta", TINTA, rect(.36, .08), z=.02 + .01 * (g > 0))
        for a in (-8, -20):
            c.fita("Tinta", TINTA, [s_ * 34, s_ * 62], a - 1.5 + 3 * (a > -10), a + 1.5 + 3 * (a > -10), 1.03)
    c.disco("Rosa", ROSA, 0, -8, .17, .12, 1.05, 5)
    c.disco("Tinta", TINTA, 0, -26, .26, .06, 1.03, 6)
    for g in (-10, 0, 10):  # a costura
        c.fita("Tinta", TINTA, [g - 1.5, g + 1.5], 40, 58, 1.03)


def lustre(k):
    """O lustre torto: cinco braços com a lâmpada no vidro, e o rato pendurado que entortou tudo. y = 0 no teto."""
    roda(k, "Ouro", OURO, [(.3, -.46), (1.3, -.26)], 8)
    roda(k, "Nogueira2", NOG2, [(1.16, -.26), (2.35, 0)], 12)
    q = k.at((0, -.35, 0), (0, 0, -7))
    roda(q, "Ouro", OURO, [(0, -2.45), (.5, -1.85), (.18, -1.5), (.36, -1.0), (.13, -.5), (.13, 0)], 6)
    for i in range(5):
        b = q.at((0, 0, 0), (0, 18 + 72 * i, 0))
        b.tube("Ouro", OURO, [(.3, -1.7, 0), (1.3, -2.0, 0), (2.1, -1.6, 0), (2.3, -.95, 0)], .1, seg=3, caps=0)
        c = b.at((2.3, -.95, 0))
        roda(c, "Ouro", OURO, [(0, -.08), (.42, .08), (.28, .16)], 5)
        roda(c, "Globo", nk.VIDRO_QUENTE, [(.26, .1), (.54, .5), (.5, 1.1)], 7, mat=GLASS)
        roda(c, "Lampada", nk.LAMPADA, [(.1, .1), (.2, .44), (0, .82)], 4, mat=NEON)
    rato_pendurado(q.at((2.0, -1.5, .62), (0, 72, 8), .74))


def rato_pendurado(k):
    """Pendurado pelas duas patas, de perna balançando; o pincel: y = 0 onde ele segura."""
    for l in (-1, 1):
        k.tube("Rato", RATO, [(l * .2, .02, 0), (l * .34, -.5, .04)], [.12, .14], seg=4)
        k.tube("Rato", RATO, [(l * .2, -1.05, .08), (l * .3, -1.34, .3)], [.13, .1], seg=4)
    k.ball("Rato", RATO, 1.0, pos=(0, -.78, 0), scale=(.4, .46, .36), seg=7, rings=4)
    rato_cabeca(k.at((0, -.32, .2), (12, 0, 0), .66), olha=(.2, -.8), boca=True)
    rabo(k, [(0, -1.0, -.3), (.3, -1.2, -.7), (.1, -1.0, -1.1)], r=.07)


def tapete(k):
    """O tapete persa gasto, da porta ao balcão: a barra dourada, o medalhão com a máscara, a franja e um remendo."""
    L, a, b = 3.75, 2.0, 12.75
    c = (a + b) / 2
    k.flat("Vinho", VINHO, [(-L, a), (L, a), (L, b), (-L, b)], y=.1)

    def aro(cor, rot, d0, d1, y):
        fo, de = (L - d0, a + d0, b - d0), (L - d1, a + d1, b - d1)
        P = lambda q: [(-q[0], q[1]), (q[0], q[1]), (q[0], q[2]), (-q[0], q[2])]  # noqa: E731
        pf, pd = P(fo), P(de)
        k.faces(rot, cor, [[(pf[i][0], y, pf[i][1]), (pd[i][0], y, pd[i][1]), (pd[(i + 1) % 4][0], y, pd[(i + 1) % 4][1]), (pf[(i + 1) % 4][0], y, pf[(i + 1) % 4][1])] for i in range(4)])

    aro(OURO2, "Ouro2", .3, .55, .125)
    aro(AZUL, "Azul", .75, 1.3, .125)
    for s in (-1, 1):  # os losangos da barra
        for i in range(5):
            z = a + 1.9 + (b - a - 3.8) * i / 4
            k.flat("Creme2", CREME2, [(s * (L - 1.03) - .2, z), (s * (L - 1.03), z - .34), (s * (L - 1.03) + .2, z), (s * (L - 1.03), z + .34)], y=.15)
    for i in range(3):
        for z in (a + 1.03, b - 1.03):
            x = -1.6 + 1.6 * i
            k.flat("Creme2", CREME2, [(x - .34, z), (x, z - .2), (x + .34, z), (x, z + .2)], y=.15)
    med = [((1.9 if i % 2 else 1.6) * math.cos(math.pi * i / 8), c + (3.1 if i % 2 else 2.7) * math.sin(math.pi * i / 8)) for i in range(16)]
    k.flat("Azul", AZUL, med, y=.125)
    k.flat("Creme2", CREME2, [(x * .82, c + (z - c) * .82) for x, z in med], y=.15)
    k.flat("Tinta", TINTA, [(-1.3, c - .34), (-1.05, c + .36), (-.5, c + .5), (0, c + .14), (.5, c + .5), (1.05, c + .36), (1.3, c - .34), (.66, c - .58), (0, c - .38), (-.66, c - .58)], y=.175)
    for s in (-1, 1):
        k.flat("Creme2", CREME2, oval(.27, .2, 7, s * .6, c - .02), y=.2)
    n = 15
    for z, d in ((a, -.42), (b, .42)):  # a franja
        k.faces("Creme2", CREME2, [[(-L + 2 * L * (i + .1) / n, .09, z), (-L + 2 * L * (i + .9) / n, .09, z), (-L + 2 * L * (i + .5) / n, .06, z + d)][::(-1 if d < 0 else 1)][::-1] for i in range(n)])
    q = [(2.1, 9.9), (3.3, 9.6), (3.55, 10.9), (2.3, 11.2)]  # o remendo
    k.flat("Musgo", MUSGO, q, y=.2)
    for (xa, za), (xb, zb) in zip(q, q[1:] + q[:1]):
        for t in (.25, .75):
            x, z = xa + (xb - xa) * t, za + (zb - za) * t
            dx, dz = (zb - za) * .16, -(xb - xa) * .16
            nx, nz = (xb - xa) * .05, (zb - za) * .05
            k.flat("Creme", CREME, [(x - dx - nx, z - dz - nz), (x + dx - nx, z + dz - nz), (x + dx + nx, z + dz + nz), (x - dx + nx, z - dz + nz)], y=.225)


def tacos(k):
    """O piso de tacos: quadros de três ripas, um deitado e um em pé."""
    nk.chao(k, NOG2, "Nogueira2")
    ripas, nx, nz = 3, 9, 7
    a, b = 2 * X / nx, (Z1 - Z0) / nz
    for i in range(nx):
        for j in range(nz):
            x, z = -X + (i + .5) * a, Z0 + (j + .5) * b
            if not nk.livre(x, z, 1.7, ((-17.2, -14.4, 14, 21.6), (14.4, 17.2, 14, 21.6), (7, 15, 23, 27.2), (-15, -7, 23.5, 27.2), (-3.75, 3.75, 2, 12.7))):
                continue
            for t in range(ripas):
                d = (t - 1) / ripas
                if (i + j) % 2:
                    k.flat("Nogueira", NOG, rect(a - .1, b / ripas - .1, x, z + d * b), y=.055)
                elif t == 1:
                    k.flat("Nogueira", NOG, rect(a / ripas - .1, b - .1, x, z), y=.055)


def caixinha(k):
    """A caixinha de música gigante, aberta na parede do fundo: o corpo com a máscara dourada e a chave de dar corda, e a tampa com o palco da noite
    estrelada, onde a capivara dança (ela é o Vivo)."""
    f = parede(k, "fundo")
    for s in (-1, 1):
        f.prism("Ouro2", OURO2, [(0, 4.75), (.85, 5.72), (0, 5.72)], .5, pos=(s * 2.3, 0, .06), rot=(0, -90, 0))
    corpo = soft([(-3.35, 0), (3.35, 0), (3.35, 2.8), (-3.35, 2.8)], [0, 0, .7, .7], 2)
    tras = lambda x, z: z < .1  # noqa: E731
    volta(f, "Ouro", OURO, corpo, [(.12, 5.64), (-.06, 5.8), (0, 5.94)], abre=tras)
    volta(f, "Vinho2", VINHO2, corpo, [(0, 5.94), (0, 6.6)], abre=tras)
    volta(f, "Ouro", OURO, corpo, [(0, 6.6), (-.08, 6.72), (.06, 6.84), (.3, 6.84)], abre=tras)
    f.flat("Vinho", VINHO, [(x * .93, z * .93) for x, z in corpo], y=6.8)
    f.faces("Vinho2", VINHO2, [[(x, 5.65, z) for x, z in corpo[::-1]]])
    leque(f.at((0, 6.24, 2.8)), "Ouro", OURO, .3, 360, 6, .12, .7)
    for s in (-1, 1):
        leque(f.at((s * 1.7, 6.24, 2.8)), "Ouro", OURO, .24, 360, 5, .1, .7)
    # a chave de dar corda
    q = f.at((3.35, 6.42, 1.5))
    q.tube("Ouro", OURO, [(0, 0, 0), (.8, 0, 0)], .13, seg=5, caps=0)
    for s in (-1, 1):
        q.torus("Ouro", OURO, .27, .11, pos=(1.0, s * .36, 0), rot=(90, 0, 0), seg=8, tseg=3)
    # a tampa
    arco = [(-3.2, 6.8), (3.2, 6.8), (3.2, 8.9)] + [(3.2 * math.cos(math.radians(a)), 8.9 + 2.2 * math.sin(math.radians(a))) for a in (30, 60, 90, 120, 150)] + [(-3.2, 8.9)]
    fora = [(x * 1.13, 6.8 + (y - 6.8) * 1.08 if y > 7 else y) for x, y in arco]
    n = len(arco)
    f.faces("Ouro", OURO, [[(*fora[i], .1), (*fora[(i + 1) % n], .1), (*arco[(i + 1) % n], .42), (*arco[i], .42)] for i in range(1, n)])
    f.decal("Azul", AZUL, arco, z=.16)
    f.decal("Creme", CREME, [(1.0 + .62 * math.cos(math.radians(a)), 9.9 + .62 * math.sin(math.radians(a))) for a in (-60, -15, 30, 75, 120)] + [(1.02, 9.95), (1.12, 9.62)], z=.2)
    for x, y, r in ((-1.4, 10.0, .3), (-.2, 10.55, .22), (2.2, 8.9, .24), (-2.2, 8.7, .2), (1.9, 7.7, .2), (-1.6, 7.5, .24)):
        f.at((x, y, .2)).decal("Ouro", OURO, fk.estrela(r, r * .42, 5), z=0)
    for s in (-1, 1):  # as cortinas do palco
        us = passo(1.75, 3.15, 4)
        topo = [10.35, 10.0, 9.6, 9.2, 8.8]
        ba = [(s * (u * .55 + 1.45 if i < 4 else 3.15), 6.85) for i, u in enumerate(us)]
        meio = [(s * (2.35 + .8 * i / 4), 8.0) for i in range(5)]
        linhas = [[(s * u, t, .3 + .12 * (i % 2)) for i, (u, t) in enumerate(zip(us, topo))], [(x, y, .34 + .12 * (i % 2)) for i, (x, y) in enumerate(meio)], [(x, y, .34 + .12 * (i % 2)) for i, (x, y) in enumerate(ba)]]
        f.faces("Vinho", VINHO, [[B[i], B[i + 1], A[i + 1], A[i]][::s] for A, B in zip(linhas, linhas[1:]) for i in range(4)])


def sala():
    m = nk.dentro("Sala", LOJA)
    k = nk.Kit(m)
    tacos(k)
    paredes(k)
    nk.frente_dentro(k, PAPEL, NOG2, NOG, nomes=("Papel", "Nogueira2"), rodape=("Nogueira3", NOG3))
    teto(k)
    tapete(k)
    sofa(k)
    malas(k)
    caixinha(k)
    d, e = parede(k, "dir"), parede(k, "esq")
    general_pombo(d, -17.8, 8.05)
    gato(parede(k, "fundo"), 11.3, 8.9)
    quadro_cortado(d, -9.6, 8.1)
    q = quadro(d, -4.3, 8.0, 3.0, 3.8, True, fundo=("Creme2", CREME2))
    retrato(q, 1.1, "avo")
    bicicleta(k)
    for u, y, quem, t in ((16.0, 9.6, "avoa", (2.4, 3.0)), (20.4, 8.3, "bebe", (2.1, 2.5))):
        q = quadro(e, u, y, *t, True, fundo=("Creme2", CREME2) if quem == "avoa" else ("Azul", AZUL), giro=0 if quem == "avoa" else 6)
        retrato(q, t[0] / 2.85, quem)
    toca(e, 4.2)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o balcão
def encolhe(cont, d):
    return nk.L3.encolhe(nk.ccw(cont), d)


def mesao():
    """O balcão é um rádio antigo deitado: o tecido do alto-falante, os botões de ouro e, atrás do vidro do mostrador, o rato locutor no ar."""
    m = nk.dentro("Mesao", LOJA)
    B = nk.Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # x para a direita de quem compra, z para a rua
    zf = 1.66
    cont = nk.canto_vivo([(-4.72, -1.46), (4.72, -1.46), (4.72, zf), (-4.72, zf)], [.4, .4, 1.1, 1.1], [1, 1, 3, 3])
    volta(B, "Nogueira3", NOG3, cont, [(-.1, 0), (-.1, .3), (.05, .44)])
    volta(B, "Nogueira", NOG, cont, [(.05, .44), (0, .7), (0, 2.45)])
    volta(B, "Nogueira2", NOG2, cont, [(0, 2.45), (-.12, 2.62), (-.18, 2.95), (-.04, 3.2)])
    B.flat("Nogueira2", NOG2, encolhe(cont, -.04), y=3.2)
    volta(B, "Ouro", OURO, cont, [(-.01, .62), (-.07, .7), (-.01, .78)], abre=lambda x, z: z < 0)
    q = B.at((0, 0, zf))
    alto_falante(q.at((-2.35, 1.6, 0)))
    mostrador(q.at((2.2, 1.68, 0)))
    for x in (.62, 3.86):
        roda(q.at((x, .98, 0), (90, 0, 0)), "Ouro", OURO, [(.34, .02), (.34, .26), (.24, .34), (0, .34)], 9)
        q.at((x, .98, .36), (0, 0, -30 if x < 1 else 50)).box("Nogueira3", NOG3, (.08, .5, .06))
    # a toalhinha de crochê, com a ponta caída na frente
    B.flat("Creme", CREME, [(-2.0, zf + .16), (-1.9, -1.2), (1.9, -1.2), (2.0, zf + .16)], y=3.225)
    P = B.at((0, 3.22, zf + .13))
    m_ = 7  # os bicos redondos, mais compridos no meio
    larg = 4.0 / m_
    for i in range(m_):
        c = -2.0 + larg * (i + .5)
        a, b = (-.2 - .82 * (1 - abs(x) / 2.0) for x in (c - larg / 2, c + larg / 2))
        volta_ = [(c + larg / 2 * math.cos(t), (a + b) / 2 + (b - a) / 2 * math.cos(t) - larg * .62 * math.sin(t)) for t in (math.pi * j / 6 for j in range(7))]
        P.decal("Creme", CREME, [(c + larg / 2, 0)] + [(c - larg / 2, 0)] + volta_[::-1], z=.08)
    P.faces("Creme", CREME, [[(-2.0, .005, 0), (-2.0, 0, .08), (2.0, 0, .08), (2.0, .005, 0)]])
    for x, y, r in ((0, -.98, .13), (-.572, -.76, .11), (.572, -.76, .11), (-1.143, -.52, .1), (1.143, -.52, .1), (-1.714, -.28, .08), (1.714, -.28, .08), (0, -.4, .2), (-.6, -.26, .12), (.6, -.26, .12)):
        P.decal("Vinho", VINHO, [(x - r, y), (x, y - r * 1.3), (x + r, y), (x, y + r * 1.3)], z=.1)
    abajur(B.at((-3.85, 3.2, .1)))
    telefone(B.at((-2.45, 3.2, .55), (0, 24, 0)))
    return nk.pronto(m)


def alto_falante(k):
    """A boca do rádio: o tecido, as ripas em leque e o aro dourado."""
    n = 20
    f, d = oval(1.75, .88, n), oval(1.5, .68, n)
    k.faces("Ouro", OURO, [[(*f[i], .0), (*f[(i + 1) % n], .0), (*d[(i + 1) % n], .14), (*d[i], .14)] for i in range(n)])
    k.faces("Ouro", OURO, [[(*d[i], .14), (*d[(i + 1) % n], .14), (*d[(i + 1) % n], .04), (*d[i], .04)] for i in range(n)])
    k.decal("Creme2", CREME2, d, z=.05)
    for x in (-.9, -.45, 0, .45, .9):
        h = .68 * math.sqrt(1 - (x / 1.5) ** 2)
        k.slab("Nogueira2", NOG2, rect(.2, 2 * h, x, 0), .12, pos=(0, 0, .1), r=.04)


def mostrador(k):
    """O mostrador de vidro com a lâmpada e, lá dentro, o locutor de microfone."""
    a, b, fu = 1.42, .78, .55
    n = 12
    f, d = soft(rect(2 * a + .4, 2 * b + .4), .55, 2), soft(rect(2 * a, 2 * b), .42, 2)
    k.faces("Ouro", OURO, [[(*f[i], .0), (*f[(i + 1) % n], .0), (*d[(i + 1) % n], .16), (*d[i], .16)] for i in range(n)])
    k.faces("Vinho2", VINHO2, [[(*d[i], .14), (*d[(i + 1) % n], .14), (*d[(i + 1) % n], .02), (*d[i], .02)] for i in range(n)])
    k.decal("Creme", CREME, d, z=.02)
    k.faces("Globo", VIDRO, [[(*d[i], .13), (*d[(i + 1) % n], .13), (0, 0, .25)] for i in range(n)], GLASS)  # estufado, como o dos rádios de antigamente
    # a escala das estações, atrás do vidro
    for i in range(7):
        k.decal("Tinta", TINTA, rect(.05, .2 if i % 3 else .28, -.96 + .32 * i, -.5), z=.065)
    k.decal("Vinho", VINHO, rect(.08, .36, .36, -.5), z=.085)
    # o locutor pintado de luz: ele não cabe em relevo atrás do vidro
    retrato_locutor(k.at((-.1, .12, .04), k=1.15))
    for x in (-1.12, 1.12):
        k.at((x, .12, .05)).decal("Lampada", nk.LAMPADA, oval(.14, .2, 7), z=.02, mat=NEON)


def retrato_locutor(k):
    for l in (-1, 1):
        k.decal("Rato", RATO, oval(.24, .24, 8, l * .38, .3), z=.0)
        k.decal("Rosa", ROSA, oval(.14, .14, 6, l * .38, .3), z=.012)
    k.decal("Rato", RATO, oval(.42, .38, 10, 0, 0), z=.02)
    k.decal("Tinta", TINTA, [(-.44, .14), (-.36, -.04), (-.1, -.05), (0, .02), (.1, -.05), (.36, -.04), (.44, .14), (0, .16)], z=.03)
    for l in (-1, 1):
        k.decal("Olho", OLHO, oval(.1, .11, 7, l * .18, .07), z=.04)
        k.decal("Tinta", TINTA, oval(.05, .06, 5, l * .18 + .02, .06), z=.05)


def abajur(k):
    """O abajur de cúpula de vidro, com a lâmpada dentro e a correntinha."""
    roda(k, "Ouro", OURO, [(.62, 0), (.6, .12), (.2, .24), (.14, .7), (.26, .9), (.1, 1.1), (.08, 1.7)], 8)
    roda(k, "Globo", nk.VIDRO_QUENTE, [(1.0, 1.3), (.92, 1.72), (.66, 2.08), (.3, 2.3)], 14, mat=GLASS)
    roda(k, "Ouro", OURO, [(1.02, 1.24), (1.06, 1.31), (.99, 1.38)], 14)
    roda(k, "Ouro", OURO, [(.32, 2.26), (.2, 2.42), (0, 2.56)], 8)
    roda(k, "Lampada", nk.LAMPADA, [(0, 1.42), (.24, 1.66), (.1, 2.05)], 6, mat=NEON)
    k.wire("Ouro", OURO, [(.34, 1.5, .3), (.36, .95, .32)], .03, seg=3)


def telefone(k):
    """O telefone de disco, fora do gancho."""
    roda(k, "Vinho", VINHO, [(.72, 0), (.7, .16), (.4, .62), (.3, .74), (0, .76)], 12, sz=.86)
    q = k.at((0, .4, .5), (-38, 0, 0))
    q.cyl("Creme", CREME, .06, .34, axis="Z", seg=9)
    q.decal("Ouro", OURO, oval(.15, .15, 7), z=.05)
    k.tube("Tinta", TINTA, [(-.75, .98, .06), (-.4, 1.14, 0), (.4, 1.14, 0), (.75, .98, .06)], [.17, .11, .11, .17], seg=5)
    for l in (-1, 1):
        k.cyl("Tinta", TINTA, .24, .24, pos=(l * .72, .86, .06), seg=7)


# ------------------------------------------------------------------------------------------------- a bailarina
PELO, PELO2 = rgb(170, 104, 62), rgb(120, 70, 46)


def vivo():
    """A capivara bailarina na ponta do pé, de tutu, em cima da mola: gira em volta de si mesma no palco da caixinha de música."""
    m = nk.dentro("Vivo", LOJA)
    m.spin("Bailarina", (0, 8, 25.4), (0, 1, 0))
    k = nk.Kit(m).at((0, 8, 25.4), (0, 180, 0))
    so = "Bailarina"
    lab = lambda nome: so  # noqa: E731
    roda(k, so, OURO, [(.64, -1.2), (.56, -1.06), (0, -1.02)], 9)
    mola(k.at((0, -1.06, 0)), .26, .5, 1.8, 5, so, OURO)
    # a perna da ponta e a outra dobrada
    k.tube(so, ROSA, [(0, -.64, 0), (0, -.3, 0)], [.09, .18], seg=5, caps=1)
    k.tube(so, PELO, [(0, -.34, 0), (0, .25, 0)], [.15, .23], seg=5, caps=0)
    k.tube(so, PELO, [(.2, .2, .1), (.74, -.02, .3), (.28, -.22, .2)], [.23, .19, .13], seg=5, caps=0)
    k.ball(so, ROSA, 1.0, pos=(.16, -.26, .2), rot=(0, 0, 20), scale=(.24, .14, .15), seg=6, rings=3)
    # o corpo de maiô e o tutu
    k.ball(so, ROSA, 1.0, pos=(0, .74, 0), scale=(.58, .62, .52), seg=9, rings=5)
    n = 14
    f = lambda i, r, y: (r * math.cos(2 * math.pi * i / n), y, r * math.sin(2 * math.pi * i / n))  # noqa: E731
    for r, y, d, cor in ((1.36, .44, .17, ROSA), (1.14, .26, .13, CREME)):
        ond = lambda i, d=d: d if i % 2 else -d * .4  # noqa: E731
        a = [[f(i + 1, .4, y + .16), f(i, .4, y + .16), f(i, r, y + ond(i)), f(i + 1, r, y + ond(i + 1))] for i in range(n)]
        k.faces(so, cor, a)  # das duas faces: de baixo se vê o avesso da saia do outro lado
        k.faces(so, cor, [q[::-1] for q in a])
    # os braços em arco por cima da cabeça
    for l in (-1, 1):
        k.tube(so, PELO, [(l * .45, 1.08, 0), (l * .9, 1.42, .04), (l * 1.06, 1.95, .06), (l * .8, 2.46, .08), (l * .16, 2.72, .1)], [.18, .17, .15, .14, .13], seg=5)
    # a cabeça comprida de capivara
    h = k.at((0, 1.66, .06), (-8, 0, 7))
    c = Casca(h, .58, .55, .6)
    c.bola(so, PELO, 9, 5)
    h.ball(so, PELO, 1.0, pos=(0, -.13, .56), rot=(0, 0, 26), scale=(.45, .42, .44), seg=7, rings=4)
    h.ball(so, PELO2, 1.0, pos=(0, .04, .95), scale=(.27, .16, .1), seg=6, rings=3)
    c.mascara(a=24, h=20, ate=82, n=6, no=False, label=so)
    for l in (-1, 1):
        olho(c, l * 34, 25, .16, lab, (0, .3), 7)
        h.ball(so, PELO2, 1.0, pos=(l * .42, .52, -.14), rot=(0, 0, l * -24), scale=(.15, .2, .09), seg=5, rings=3)
    roda(h.at((0, .5, .1)), so, OURO, [(.26, 0), (.32, .24)], 6)  # a tiara
    losango(h, so, OURO, .1, (0, .78, .1), alto=.17)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os móveis
def dente(k, x, w, h, z0, z1, cor=CREME, y=0.0, label="Creme", giro=0.0):
    """Uma tecla que é um dente: gorda, redonda em cima."""
    o = [(-w / 2, 0), (w / 2, 0), (w / 2, h * .58), (w * .41, h * .84), (w * .2, h), (-w * .2, h), (-w * .41, h * .84), (-w / 2, h * .58)]
    q = k.at((x, y, 0), (0, giro, 0))
    q.faces(label, cor, [[(*o[i], z1), (*o[i], z0), (*o[i + 1], z0), (*o[i + 1], z1)] for i in range(1, 7)])
    q.decal(label, cor, o, z=z1)


def piano():
    """O piano banguela: as teclas são dentes (um de ouro e um que caiu), os dois castiçais são os olhos e o rabo do rato sai pelo buraco."""
    m = nk.movel("PianoVelho", LOJA)
    F = rua(m)
    corpo = nk.canto_vivo([(-3.8, -1.8), (3.8, -1.8), (3.8, .3), (-3.8, .3)], [0, 0, .5, .5], [0, 0, 2, 2])
    tras = lambda x, z: z < -1.75  # noqa: E731
    volta(F, "Nogueira3", NOG3, corpo, [(0, 0), (0, 5.85), (-.2, 6.05), (-.1, 6.3)], abre=tras)
    F.flat("Nogueira3", NOG3, encolhe(corpo, -.1), y=6.3)
    F.at((0, 0, .3)).decal("Nogueira2", NOG2, soft(rect(5.4, 1.25, 0, 1.48), .3, 1), z=.03)
    # a mesa das teclas, com os braços de voluta
    mesa = nk.canto_vivo([(-3.8, .2), (3.8, .2), (3.8, 1.95), (-3.8, 1.95)], [0, 0, .5, .5], [0, 0, 2, 2])
    volta(F, "Nogueira2", NOG2, mesa, [(.25, 2.25), (0, 2.5), (.06, 2.9)], abre=lambda x, z: z < .3)
    F.faces("Vinho2", VINHO2, [[(-3.7, 2.89, 1.88), (3.7, 2.89, 1.88), (3.7, 2.89, .3), (-3.7, 2.89, .3)], [(-3.3, 2.9, .33), (3.3, 2.9, .33), (3.3, 3.9, .33), (-3.3, 3.9, .33)]])
    for s in (-1, 1):
        roda(F.at((s * 3.3, 0, 1.45)), "Nogueira2", NOG2, [(.3, 0), (.38, .8), (.18, 1.6), (.34, 2.35)], 5)
        F.prism("Nogueira3", NOG3, [(.2, 2.8), (1.95, 2.8), (2.0, 3.25), (1.6, 3.55), (.9, 3.65), (.5, 4.4), (.2, 4.4)], .5, pos=(s * 3.6, 0, 0), rot=(0, -90, 0))
    # os dentes
    rng = random.Random(5)
    n, w = 8, .8
    for i in range(n):
        x = (i - (n - 1) / 2) * w
        if i == 5:
            continue
        ouro = i == 2
        dente(F, x, w - .07, .62 + rng.uniform(-.06, .08), .3, 1.76 + rng.uniform(-.1, .1), OURO if ouro else CREME, 2.88, "Ouro" if ouro else "Creme", rng.uniform(-4, 4))
    for i in (0, 1, 3, 6):
        q = F.at(((i - (n - 1) / 2 + .5) * w, 3.42, 0))  # o bemol, de costas redondas
        o = [(-.19, 0), (.19, 0), (.19, .24), (.1, .36), (-.1, .36), (-.19, .24)]
        q.faces("Tinta", TINTA, [[(*o[j], 1.28), (*o[j], .3), (*o[j + 1], .3), (*o[j + 1], 1.28)] for j in range(1, 5)])
        q.decal("Tinta", TINTA, o, z=1.28)
    # o buraco do dente: os olhos no fundo e o rabo que ficou para fora
    q = F.at(((5 - 3.5) * w, 0, 0))
    for l in (-1, 1):
        q.decal("Olho", OLHO, oval(.13, .15, 7, l * .16, 3.3), z=.4)
        q.decal("Tinta", TINTA, oval(.06, .08, 5, l * .16 - .02, 3.27), z=.42)
    rabo(q, [(.05, 3.0, .6), (.02, 3.05, 1.8), (.12, 2.7, 2.03), (-.1, 1.95, 1.99)], r=.1)
    # a tampa levantada (o lábio de cima) e a partitura
    F.tube("Nogueira2", NOG2, [(-3.35, 4.1, .3), (0, 4.0, .42), (3.35, 4.1, .3)], [.22, .28, .22], seg=4, caps=0)
    p = F.at((0, 5.05, .36), (-8, 0, -4))
    p.decal("Creme", CREME, rect(1.6, 1.4), z=.06)
    for x, y in ((-.42, -.2), (.1, .02), (.5, -.12)):
        p.decal("Tinta", TINTA, [(x - .15, y - .1), (x + .11, y - .1), (x + .11, y + .5), (x + .05, y + .5), (x + .05, y + .06), (x - .15, y + .06)], z=.08)
    for s in (-1, 1):  # os castiçais
        q = F.at((s * 2.35, 4.75, .3))
        q.tube("Ouro", OURO, [(0, .1, 0), (0, -.14, .5), (0, .16, .62)], [.2, .1, .15], seg=3, caps=0)
        roda(q.at((0, .14, .62)), "Globo", nk.VIDRO_QUENTE, [(.18, 0), (.46, .4), (.42, .72), (.24, 1.05)], 6, mat=GLASS)
        roda(q.at((0, .14, .62)), "Lampada", nk.LAMPADA, [(.08, .02), (.2, .38), (0, .76)], 4, mat=NEON)
    return nk.pronto(m)


def pinguim(k, s=1.0):
    """O pinguim de louça que mora em cima da geladeira de toda vó; este usa máscara."""
    q = k.at(k=s)
    roda(q, "Azul", AZUL, [(.3, 0), (.5, .4), (.44, .88), (.3, 1.1), (.37, 1.36), (.22, 1.62), (0, 1.7)], 7)
    q.decal("Creme", CREME, oval(.32, .44, 8, 0, .56), z=.52)
    h = Casca(q, .37, .35, .36, pos=(0, 1.36, .02))
    h.fita("Tinta", TINTA, [-66, -24, 0, 24, 66], lambda g: 0 if g else 10, lambda g: 32 if g else 26, 1.05)
    for l in (-1, 1):
        h.disco("Olho", OLHO, l * 27, 15, .1, .11, 1.09, 6)
        q.decal("Ouro", OURO, oval(.18, .1, 5, l * .22, .08), z=.42)
    q.faces("Ouro", OURO, [[(-.12, 1.3, .34), (0, 1.2, .34), (0, 1.27, .66)], [(0, 1.2, .34), (.12, 1.3, .34), (0, 1.27, .66)], [(.12, 1.3, .34), (0, 1.38, .34), (0, 1.27, .66)], [(0, 1.38, .34), (-.12, 1.3, .34), (0, 1.27, .66)]])


def xicara(k, r=.36, cor=("Creme", CREME), h=.42):
    roda(k, *cor, [(r * .5, 0), (r * .94, h * .45), (r, h)], 7)
    k.faces(*cor, [[(r * .85, h * .82, 0), (r * .85, h * .6, 0), (r + .2, h * .5, 0), (r + .26, h * .72, 0)], [(r + .2, h * .5, 0), (r * .85, h * .2, 0), (r * .8, h * .02, 0), (r + .26, h * .3, 0)]])


def cristaleira():
    """A cristaleira verde desbotada: a louça empilhada torta, a sopeira onde o rato dorme (o vidro desse lado já se foi: só sobraram os cacos no canto da
    porta), a outra porta trincada com fita, e o pinguim no alto."""
    m = nk.movel("CristaleiraVelha", LOJA)
    F = rua(m)
    c0 = nk.canto_vivo([(-3.55, -1.45), (3.55, -1.45), (3.55, 1.3), (-3.55, 1.3)], [0, 0, .5, .5], [0, 0, 2, 2])
    tras = lambda x, z: z < -1.4  # noqa: E731
    volta(F, "Musgo2", MUSGO2, c0, [(-.12, 0), (-.12, .5), (0, .66)], abre=tras)
    volta(F, "Musgo", MUSGO, c0, [(0, .66), (0, 2.75)], abre=tras)
    volta(F, "Musgo2", MUSGO2, c0, [(0, 2.7), (-.16, 2.85), (-.1, 3.1)], abre=tras)
    F.flat("Musgo2", MUSGO2, encolhe(c0, -.1), y=3.1)
    for s in (-1, 1):  # as portas de baixo
        F.at((s * 1.65, 1.7, 1.3)).decal("Musgo2", MUSGO2, rect(2.75, 1.4), z=.03)
        roda(F.at((s * .55, 1.75, 1.33), (90, 0, 0)), "Ouro", OURO, [(.17, 0), (0, .16)], 5)
    # o corpo de vidro: o fundo, os lados, a moldura de dois arcos e a prateleira
    zf = .85
    F.faces("Nogueira3", NOG3, [[(-3.2, 3.08, -1.2), (3.2, 3.08, -1.2), (3.2, 7.3, -1.2), (-3.2, 7.3, -1.2)]])
    for s in (-1, 1):
        F.faces("Musgo", MUSGO, [[(s * 3.35, 3.08, zf + .1), (s * 3.35, 3.08, -1.45), (s * 3.35, 7.2, -1.45), (s * 3.35, 7.2, zf + .1)][::s]])
        F.faces("Nogueira3", NOG3, [[(s * 3.2, 3.08, zf), (s * 3.2, 3.08, -1.2), (s * 3.2, 7.2, -1.2), (s * 3.2, 7.2, zf)][::-s]])
        vao = [(-1.32, -1.75), (1.32, -1.75), (1.32, .8)] + [(1.32 * math.cos(math.radians(a)), .8 + .95 * math.sin(math.radians(a))) for a in (45, 90, 135)] + [(-1.32, .8)]
        q = F.at((s * 1.64, 5.05, zf))
        fora = [(-1.72, -1.97), (1.72, -1.97), (1.72, .8), (1.72, 2.1), (0, 2.1), (-1.72, 2.1), (-1.72, .8)]
        n = len(vao)
        q.faces("Musgo", MUSGO, [[(*fora[i], .1), (*fora[(i + 1) % n], .1), (*vao[(i + 1) % n], .14), (*vao[i], .14)] for i in range(n)])
        dentro = [(x * .9, (y + .1) * .92 - .1) for x, y in vao]
        q.faces("Ouro", OURO, [[(*vao[i], .15), (*vao[(i + 1) % n], .15), (*dentro[(i + 1) % n], .0), (*dentro[i], .0)] for i in range(n)])
        if s > 0:
            q.decal("Vidro", VIDRO, dentro, z=.04, mat=GLASS)
        else:  # os cacos que sobraram
            q.faces("Vidro", VIDRO, [[(x, y, .05) for x, y in t] for t in (((-1.2, -1.66), (-.5, -1.66), (-1.2, -.5)), ((1.2, -1.66), (1.2, -.7), (.72, -1.66)), ((1.2, .7), (.95, 1.25), (.7, .6)), ((-1.2, .75), (-1.0, .2), (-.8, 1.4)))], GLASS)
    F.faces("Nogueira", NOG, [[(-3.2, 5.1, .7), (3.2, 5.1, .7), (3.2, 5.1, -1.2), (-3.2, 5.1, -1.2)], [(-3.2, 4.94, .7), (3.2, 4.94, .7), (3.2, 5.1, .7), (-3.2, 5.1, .7)]])
    # a cornija, as duas volutas e o pinguim no meio
    volta(F, "Musgo2", MUSGO2, [(-3.35, -1.45), (3.35, -1.45), (3.35, zf + .1), (-3.35, zf + .1)], [(0, 7.05), (-.2, 7.2), (-.2, 7.4)], abre=tras)
    F.faces("Musgo2", MUSGO2, [[(-3.55, 7.4, 1.1), (3.55, 7.4, 1.1), (3.55, 7.4, -1.45), (-3.55, 7.4, -1.45)]])
    for s in (-1, 1):
        o = [(3.45, 7.38), (3.45, 7.6), (2.5, 7.76), (1.6, 8.22), (1.0, 8.34), (.68, 8.06), (.9, 7.38)]
        F.faces("Musgo", MUSGO, [[(s * x, y, .95) for x, y in o][::s]] + [[(s * o[i][0], o[i][1], .95), (s * o[i + 1][0], o[i + 1][1], .95), (s * o[i + 1][0], o[i + 1][1], .5), (s * o[i][0], o[i][1], .5)][::-s] for i in range(1, 5)])
    pinguim(F.at((0, 7.4, .4)), .66)
    # a louça: as xícaras empilhadas, o bule e o prato em pé
    for i, (dx, g) in enumerate(((0, -3), (.12, 8))):
        xicara(F.at((1.45 + dx, 3.1 + i * .74, -.1), (0, -20 * i, g)), .68 - .04 * i, ("Creme", CREME) if i % 2 else ("Azul", AZUL), .74)
    q = F.at((-1.05, 5.1, -.1))
    roda(q, "Creme", CREME, [(.36, 0), (.66, .4), (.42, .92), (.0, 1.2)], 7)
    q.tube("Creme", CREME, [(.45, .3, .05), (.84, .5, .05), (.96, .92, .05)], [.15, .11, .08], seg=3, caps=0)
    for gomo in ([(-.42, .9), (-.5, .74), (-.86, .68), (-1.0, .86)], [(-.86, .68), (-.84, .4), (-1.0, .24), (-1.0, .86)], [(-.84, .4), (-.56, .3), (-.6, .14), (-1.0, .24)]):  # a alça
        q.decal("Creme", CREME, gomo, z=.06)
    Casca(q, .64, .5, .64, pos=(0, .42, 0)).disco("Azul", AZUL, 0, 6, .22, .22, 1.04, 6)
    # embaixo: a sopeira com o rato dormindo e o açucareiro
    q = F.at((-1.62, 3.1, -.1))
    roda(q, "Creme", CREME, [(.5, 0), (1.0, .42), (1.1, .9)], 9)
    q.flat("Vinho2", VINHO2, oval(1.05, 1.05, 8), y=.86)
    rato_dormindo(q.at((-.05, 1.22, .15), (-14, 8, 16), .88))
    # a porta trincada
    q = F.at((1.9, 6.0, zf + .08))
    q.faces("Tinta", TINTA, [[(0, 0, 0), (.62, .7, 0), (.7, .62, 0)][::-1], [(0, 0, 0), (-.7, .3, 0), (-.68, .4, 0)][::-1], [(0, 0, 0), (.3, -.8, 0), (.38, -.76, 0)]])
    for g in (40, -42):
        x = .62
        q.at((0, 0, .02 if g > 0 else .04), (0, 0, g)).decal("Creme2", CREME2, [(-x, -.13), (x, -.13), (x - .07, 0), (x, .13), (-x, .13), (-x + .07, 0)], z=0)
    return nk.pronto(m)


def rato_dormindo(k):
    """A cabeça do rato de olho fechado, a mais barata: só a frente aparece dentro do móvel."""
    c = Casca(k, .66, .56, .6)
    c.bola("Rato", RATO, 7, 4)
    roda(k.at((0, -.12, .32), (98, 0, 0)), "Rato", RATO, [(.4, 0), (0, .62)], 5)
    losango(k, "Rosa", ROSA, .13, (0, -.18, .94))
    c.fita("Tinta", TINTA, [-70, -28, 0, 28, 70], lambda g: 0 if g else 10, lambda g: 32 if g else 26, 1.04)
    for s in (-1, 1):
        q = k.at((s * .54, .48, 0), (-8, s * 16, -s * 24))
        q.decal("Rato", RATO, oval(.42, .42, 7), z=0)
        q.decal("Rosa", ROSA, oval(.27, .27, 6), z=.03)
        c.fita("Creme", CREME, [s * 27 - 12, s * 27, s * 27 + 12], lambda g, s=s: 15 - 4 * (abs(g - s * 27) < 1), lambda g, s=s: 19 - 4 * (abs(g - s * 27) < 1), 1.07)


# ------------------------------------------------------------------------------------------------- os itens
def vaso():
    """Comum: o vaso que já caiu umas dez vezes, colado com fita crepe e curativo, com a boca lascada e a flor murcha."""
    m = nk.item("VasoRachado", LOJA)
    F = rua(m)
    q = F.at((0, 0, 0), (0, 0, -3))
    n = 11
    roda(q, "Item", CREME, [(0, 0), (.62, .0), (1.0, .55), (1.12, 1.08), (.94, 1.56), (.48, 1.94)], n)
    boca = [(.46, 1.9), (.52, 2.16), (.76, 2.36), (.36, 2.1)]
    roda(q, "Item", CREME, boca, 9, a0=-62, a1=236)  # a lasca da boca
    for a, lado in ((-62, -1), (236, 1)):  # e a louça quebrada nas duas pontas dela
        q.faces("Item", CREME2, [[(r * math.cos(math.radians(a)), y, r * math.sin(math.radians(a))) for r, y in boca][::lado]])
    q.flat("Item", TINTA, oval(.42, .42, 8), y=2.02)
    roda(q, "Item", AZUL, [(.725, .12), (.875, .33)], n)
    roda(q, "Item", AZUL, [(.775, 1.72), (.56, 1.9)], n)
    c = Casca(q, 1.12, 1.02, 1.12, pos=(0, 1.02, 0))
    for g in (0, 180):  # a flor azul pintada, na frente e atrás
        for i in range(5):
            t = 2 * math.pi * i / 5 + .3
            c.disco("Item", AZUL, g + 17 * math.cos(t), -6 + 18 * math.sin(t), .21, .21, 1.03, 6)
        c.disco("Item", OURO, g, -6, .16, .16, 1.05, 6)

    def risco(pts, larg=2.4):
        for (ga, aa), (gb, ab) in zip(pts, pts[1:]):
            c.k.faces("Item", TINTA, [[c.p(ga - larg, aa, 1.035), c.p(gb - larg, ab, 1.035), c.p(gb + larg, ab, 1.035), c.p(ga + larg, aa, 1.035)][::1 if ab < aa else -1]])
    risco([(56, 46), (42, 22), (58, 2), (44, -24)])
    risco([(-38, 44), (-54, 20), (-40, -4)])
    risco([(150, 42), (134, 12), (150, -18)])
    # o que segura tudo: a fita em cruz de um lado, o curativo do outro
    c.fita("Item", CREME2, [26, 48, 70], lambda g: 8 + (g - 48) * .5, lambda g: 23 + (g - 48) * .5, 1.06)
    c.fita("Item", CREME2, [30, 48, 66], lambda g: 6 - (g - 48) * .9, lambda g: 22 - (g - 48) * .9, 1.08)
    c.fita("Item", ROSA, [-68, -47, -26], lambda g: 12 + (g + 47) * .5, lambda g: 30 + (g + 47) * .5, 1.06)
    c.disco("Item", CREME, -47, 21, .12, .12, 1.085, 5)
    c.fita("Item", CREME2, [124, 142, 160], 1, 16, 1.06)
    # a flor murcha
    q.tube("Item", MUSGO, [(0, 2.0, 0), (-.12, 2.56, .1), (-.55, 2.74, .24), (-.9, 2.44, .36)], .07, seg=3, caps=0)
    roda(q.at((-.96, 2.34, .38), (24, 0, 28)), "Item", VINHO, [(0, -.36), (.36, -.28), (.14, 0), (0, .06)], 6)
    return nk.pronto(m)


def quadro_capivara():
    """Raro: a Condessa Capivara, de peruca de cachinhos e gola de babado, na moldura dourada; atrás, o papelão com a cordinha."""
    m = nk.item("QuadroCapivara", LOJA)
    F = rua(m)
    q = F.at((0, 1.42, 0), (-5, 0, 0))
    a, b = 1.09, 1.19
    fora, den = soft(rect(2 * a, 2 * b), .24, 1), soft(rect(2 * a - .62, 2 * b - .62), .12, 1)
    meio = [((p[0] + r[0]) / 2, (p[1] + r[1]) / 2) for p, r in zip(fora, den)]
    n = len(fora)
    for (pa, za), (pb, zb), cor in (((fora, -.12), (fora, .06), OURO2), ((fora, .06), (meio, .22), OURO), ((meio, .22), (den, .1), OURO2)):
        q.faces("Item", cor, [[(*pa[i], za), (*pa[(i + 1) % n], za), (*pb[(i + 1) % n], zb), (*pb[i], zb)] for i in range(n)])
    q.decal("Item", MUSGO2, den, z=.08)
    for sx in (-1, 1):
        for sy in (-1, 1):
            leque(q.at((sx * (a - .1), sy * (b - .1), .14), (0, 0, {(1, 1): -45, (-1, 1): 45, (-1, -1): 135, (1, -1): -135}[(sx, sy)])), "Item", OURO, .33, 220, 4, .14, costas=True)
    p = q.at((0, -.05, .09), k=.87)
    p.decal("Item", VINHO, [(-.76, -.9), (.76, -.9), (.6, -.5), (.3, -.36), (-.3, -.36), (-.6, -.5)], z=.01)
    for x, y, r in ((-.5, .24, .24), (.5, .24, .24), (-.52, -.12, .21), (.52, -.12, .21), (-.32, .56, .26), (.32, .56, .26), (0, .68, .28)):  # os cachos da peruca
        p.dome("Item", OLHO, r, .1, pos=(x, y, .02), rot=(90, 0, 0), seg=6, rings=1)
    p.decal("Item", CREME, [((.46 if i % 2 else .36) * math.cos(math.pi * i / 7), -.46 + (.2 if i % 2 else .14) * math.sin(math.pi * i / 7)) for i in range(14)], z=.06)
    p.decal("Item", PELO, [(-.36, .34), (-.38, -.08), (-.28, -.4), (.28, -.4), (.38, -.08), (.36, .34), (.2, .46), (-.2, .46)], z=.12)
    p.decal("Item", PELO2, oval(.24, .15, 8, 0, -.24), z=.14)
    p.decal("Item", TINTA, [(-.4, .3), (-.38, .1), (-.1, .08), (0, .14), (.1, .08), (.38, .1), (.4, .3), (0, .3)], z=.14)
    for l in (-1, 1):
        p.decal("Item", OLHO, oval(.1, .08, 7, l * .2, .19), z=.16)
        p.decal("Item", TINTA, oval(.05, .06, 5, l * .2 + .02, .18), z=.18)
        p.decal("Item", TINTA, oval(.04, .03, 5, l * .09, -.22), z=.16)
    p.dome("Item", OURO, .1, .08, pos=(0, -.5, .06), rot=(90, 0, 0), seg=6, rings=1)
    # atrás
    t = q.at((0, 0, -.12), (0, 180, 0))
    t.decal("Item", NOG2, fora, z=0)
    t.decal("Item", CREME2, soft(rect(2 * a - .5, 2 * b - .5), .1, 1), z=.02)
    for g in (42, -42):
        t.at((0, -.1, 0), (0, 0, g)).decal("Item", NOG, rect(2.3, .16), z=.04 if g > 0 else .06)
    t.wire("Item", TINTA, [(-.7, .62, .06), (0, .9, .1), (.7, .62, .06)], .03, seg=3)
    F.box("Item", NOG2, (1.3, .34, .62), pos=(0, .17, 0), r=.05)
    return nk.pronto(m)


def coroa():
    """Épico: a coroa do rei que sentou em cima dela: torta, de veludo, com o arminho, as pedras e um arco remendado com fita."""
    m = nk.item("CoroaRei", LOJA)
    F = rua(m)
    q = F.at((.05, .22, 0), (0, 0, -9))
    n = 9
    roda(q, "Item", OLHO, [(1.0, 0), (1.17, .17), (1.0, .38)], n)  # o arminho, com os pingos pretos
    for i in range(5):
        t = 2 * math.pi * (i + .25) / 5
        q.at((1.15 * math.cos(t), .17, 1.15 * math.sin(t)), (0, 90 - math.degrees(t), 0)).decal("Item", TINTA, [(-.07, .1), (0, -.1), (.07, .1)], z=.03)
    roda(q, "Item", OURO, [(1.0, .34), (1.12, .62), (.98, .9)], n, mat=METAL)
    roda(q, "Item", VINHO, [(.96, .8), (1.02, 1.3), (.7, 1.7), (0, 1.78)], 8)
    q.faces("Item", VINHO2, [[(x, .02, z) for x, z in oval(1.02, 1.02, 8)]])
    for i in range(6):  # as pedras
        t = 2 * math.pi * i / 6 + math.pi / 2
        roda(q.at((1.07 * math.cos(t), .62, 1.07 * math.sin(t)), (0, 90 - math.degrees(t), 0)).at(rot=(90, 0, 0)), "Item", (AZUL, VINHO, MUSGO)[i % 3], [(.23, 0), (0, .19)], 5)
    for i in range(4):  # os arcos e as pontas
        t = 2 * math.pi * i / 4 + math.pi / 4
        p = q.at((0, 0, 0), (0, -math.degrees(t), 0))
        p.tube("Item", OURO, [(1.02, .84, 0), (1.22, 1.4, 0), (.86, 1.88, 0), (.0, 2.0, 0)], [.15, .14, .13, .12], seg=3, caps=0, mat=METAL)
        t += math.pi / 4
        q.at((1.04 * math.cos(t), 1.12, 1.04 * math.sin(t)), (0, 90 - math.degrees(t), 0)).lathe("Item", OURO, [(0, -.3), (.24, .06), (0, .46)], seg=4, mat=METAL)
    roda(q.at((0, 1.98, 0), (0, 0, 14)), "Item", OURO, [(.12, -.06), (.29, .12), (.24, .32), (0, .64)], 7, mat=METAL)  # no lugar do orbe, uma coxinha de ouro
    # o arco da frente, remendado
    roda(q.at(rot=(0, -45, 0)).at((1.2, 1.36, 0), (0, 0, 6)), "Item", CREME2, [(.21, -.18), (.21, .18)], 5)
    nk.faisca(F, "Item", rgb(255, 244, 190), (1.12, 2.1, .35), .26)
    return nk.pronto(m)


def moveis():
    return [piano(), cristaleira()]


def itens():
    return [vaso(), quadro_capivara(), coroa()]


def build():
    return [telhado(), fachada(), sala(), mesao(), vivo(), *moveis(), *itens()]


if __name__ == "__main__":
    lp.run(build)
