"""A MOEDA FORTE (em inglês, BIG COIN), a casa de câmbio da zona 6: moeda forte é a que malha. A moeda da casa usa máscara de ladrão, tem braço de
halterofilista e perna fina; tudo o mais é feito de dinheiro: a parede é forrada de notas, a coluna é uma pilha de moedas e o balcão é uma carteira.

  TelhadoCambio   a pilha torta de moedas; as três de cima (Topo: duas deitadas e a Moeda Forte fazendo muque) balançam
  FachadaCambio   a loja é uma nota gigante, com as rosetas dos cantos; as colunas da porta são pilhas de moedas fora do prumo, a franja do toldo é de
                  notas, e um porquinho mascarado espia a vitrine de costas para a rua
  SalaCambio      os sacos (um deles tem gente dentro), o estrado de barras com o halter, os três relógios de fuso (um acordado, um com sono e um
                  dormindo), o quadro de câmbio só com figuras, o antes e depois da moeda, o cofre pintado na parede e o varal de notas
  MesaoCambio     a carteira de couro que serve de balcão, com o guichê de vidro e a luminária de banqueiro
  VivoCambio      a moeda que gira na ponta do dedo: de um lado a cara, do outro a coroa (uma senhora de coque)
  CofreMoedas     o cofre que comeu demais; MaquinaMoedas: a máquina de bolinhas, com moedas e uma delas presa lá dentro
  Cofrinho, BarraOuro, MoedaGigante: os três itens

Nenhuma nota ou moeda é de verdade: são todas da casa, sem número e sem nome."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
from LojaAntiquario import chapa, encolhe, leque  # noqa: E402  o entalhe de parede, o contorno para dentro e a concha
from LojasNovasKit import (BALCAO_D, GLASS, METAL, NEON, OLHO, TINTA, VIDRO, H, X, Z0, Z1, Casca, faixa, fk, oval, parede, rect, roda, rua, soft, volta)  # noqa: E402

LOJA = "Cambio"
rgb = lp.rgb
NOTA, NOTA2 = rgb(178, 210, 146), rgb(142, 178, 116)  # o papel da nota: claro e médio
VERDE, VERDE2 = rgb(62, 142, 90), rgb(34, 96, 66)  # puxado para o amarelo: na sombra do jogo o verde-esmeralda vira azul-petróleo
OURO, OURO2 = rgb(255, 198, 64), rgb(228, 150, 48)
CREME, CREME2 = rgb(236, 222, 182), rgb(202, 180, 136)
LETRA = rgb(255, 242, 196)  # a do letreiro, que fica quase sempre na sombra
COURO, COURO2, COURO3 = rgb(176, 104, 62), rgb(130, 74, 46), rgb(84, 48, 34)
VERM = rgb(196, 50, 52)
PORCO, PORCO2 = rgb(238, 150, 150), rgb(206, 104, 112)


# ------------------------------------------------------------------------------------------------- a moeda da casa
def arco(r, a0, a1, n):
    """Um pedaço de roda (graus, ao contrário do relógio), fechado por uma reta: a moeda que está meio enterrada."""
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def moeda(k, so, r, h, seg=14, topo=True, fundo=False, miolo=True, riscos=False):
    """Uma moeda deitada, com a base em y = 0 e a beirada de cima chanfrada. Na pequena a serrilha alterna os dois ouros; na grande (riscos) a borda é lisa e
    redonda, com um risco fino em cada lado do polígono, só na metade que olha para a rua. fundo: a face de baixo, para quando ela sobra para fora da pilha."""
    a, b = so or "Ouro", so or "Ouro2"
    c = min(.3, h * .3)
    if riscos:
        roda(k, a, OURO, [(r, 0), (r, h - c), (r - c, h)], seg)
        for i in range(seg // 2):
            g = 360 * (i + .5) / seg
            d = r * math.cos(math.pi / seg)
            k.at((d * math.cos(math.radians(g)), 0, d * math.sin(math.radians(g))), (0, 90 - g, 0)).decal(b, OURO2, rect(.085 * r, h - c - .3, 0, (h - c) / 2 + .02), z=.03)
    else:
        roda(k, a, OURO, [(r, 0), (r, h - c)], seg, outra=(b, OURO2))
        roda(k, a, OURO, [(r, h - c), (r - c, h)], seg)
    if fundo:
        k.faces(b, OURO2, [[(x, 0, z) for x, z in oval(r, r, seg)]])
    if topo:
        k.flat(a, OURO, oval(r - c, r - c, seg), y=h)
    if miolo:
        k.flat(b, OURO2, oval(r * .7, r * .7, max(6, seg - 2)), y=h + .025)


def moedinha(k, so, r, h, seg=8, meia=False):
    """Uma moeda pequena deitada, das que andam aos montes: a borda mais escura e a cara de cima. meia: só a metade da borda que olha para +z (a moeda
    tombada para a frente não mostra a outra)."""
    n = (seg + 1) // 2 if meia else seg
    roda(k, so or "Ouro2", OURO2, [(r, 0), (r * .95, h)], n, a1=360 * n / seg)
    k.flat(so or "Ouro", OURO, oval(r * .95, r * .95, seg), y=h)


def de_pe(k, so, r, t, seg=16, costas=True):
    """Uma moeda em pé que olha para +z, com o meio na origem: a serrilha, as duas beiradas, o miolo mais escuro e as costas lisas (se pedir)."""
    a, b = so or "Ouro", so or "Ouro2"
    q, c = k.at((0, 0, -t / 2), (90, 0, 0)), min(.09 * r, t * .3)
    roda(q, a, OURO, [(r - c, 0), (r, c)], seg)
    roda(q, a, OURO, [(r, c), (r, t - c)], seg, outra=(b, OURO2))
    roda(q, a, OURO, [(r, t - c), (r - c, t)], seg)
    k.decal(a, OURO, oval(r - c, r - c, seg), z=t / 2)
    k.decal(b, OURO2, oval(r * .8, r * .8, seg - 2), z=t / 2 + .012 + .008 * r)
    if costas:
        k.at(rot=(0, 180, 0)).decal(a, OURO, oval(r - c, r - c, seg), z=t / 2)
    return t / 2 + .012 + .008 * r


MASCARA = [(-.76, .36), (-.72, .02), (-.46, -.13), (-.15, -.03), (0, .09), (.15, -.03), (.46, -.13), (.72, .02), (.76, .36), (.42, .46), (0, .32), (-.42, .46)]


def rosto(k, r, z, so=None, n=8, d=None, olha=(.03, -.02), rosca=True):
    """A cara da moeda, pintada na altura z: a máscara, o olhar de quem faz força e o sorriso apertado, com um dente a menos."""
    lab = lambda nome: so or nome  # noqa: E731
    d = d or .012 + .012 * r  # a distância entre duas camadas
    k.decal(lab("Tinta"), TINTA, [(x * r, y * r) for x, y in MASCARA], z=z + d)
    for s in (-1, 1):
        k.decal(lab("Olho"), OLHO, oval(.17 * r, .17 * r, n, s * .37 * r, .13 * r), z=z + 2 * d)
        k.decal(lab("Tinta"), TINTA, oval(.085 * r, .1 * r, max(6, n - 2), (s * .37 - s * .04 + olha[0]) * r, (.13 + olha[1]) * r), z=z + 3 * d)
        if rosca:
            k.decal(lab("Tinta"), TINTA, [(s * .13 * r, .16 * r), (s * .6 * r, .3 * r), (s * .58 * r, .4 * r), (s * .13 * r, .35 * r)], z=z + 4 * d)
    k.decal(lab("Tinta"), TINTA, [(-.36 * r, -.3 * r), (-.08 * r, -.37 * r), (.2 * r, -.35 * r), (.44 * r, -.21 * r), (.38 * r, -.42 * r), (.14 * r, -.57 * r), (-.18 * r, -.55 * r)], z=z + d)
    for q in ([(-.3, -.35), (-.08, -.4), (.05, -.4), (.03, -.52), (-.16, -.51)], [(.13, -.39), (.2, -.38), (.37, -.29), (.34, -.4), (.15, -.51)]):
        k.decal(lab("Creme"), CREME, [(x * r, y * r) for x, y in q], z=z + 2 * d)


def muque(k, so, r, s, seg=6, bola=True, perto=0.0):
    """O braço do lado s fazendo muque. bola: o muque separado (sem ela o braço é mais simples). perto: o cotovelo mais junto do corpo (para caber no
    pedestal)."""
    a = so or "Ouro"
    e = 1.56 - perto
    m = (.86 + e) / 2 + .02
    osso = [(s * .84 * r, .1 * r, 0), (s * m * r, .1 * r, .05 * r), (s * e * r, .0, .1 * r), (s * (e + .06) * r, .42 * r, .14 * r), (s * (e - .1) * r, .82 * r, .2 * r)]
    grosso = [.17 * r, .27 * r, .16 * r, .2 * r, .12 * r]
    if bola:
        k.ball(a, OURO, 1.0, pos=(s * m * r, .28 * r, .05 * r), scale=(.25 * r, .22 * r, .23 * r), seg=6, rings=3)
    else:
        osso, grosso = [osso[0], (s * (m - .03) * r, .17 * r, .05 * r), (s * (e - .04) * r, .03 * r, .1 * r), (s * (e + .07) * r, .22 * r, .12 * r), osso[4]], [.17 * r, .29 * r, .17 * r, .17 * r, .13 * r]
    k.wire(a, OURO, osso, grosso, seg=seg)
    k.ball(a, OURO, 1.0, pos=(s * (e - .12) * r, .92 * r, .21 * r), scale=(.22 * r, .22 * r, .2 * r), seg=seg, rings=3)
    roda(k.at((s * (e - .07) * r, .66 * r, .18 * r), (6, 0, s * 14)), so or "Vermelho", VERM, [(.18 * r, -.06 * r), (.18 * r, .07 * r)], seg)


def pernas(k, so, r, y, desce, seg=7):
    """As perninhas finas (essa moeda nunca malhou perna) e os tênis vermelhos, de y para baixo."""
    for s in (-1, 1):
        k.wire(so or "Ouro2", OURO2, [(s * .26 * r, y + .12 * r, 0), (s * .34 * r, y - desce + .12 * r, 0)], .07 * r, seg=4 if seg > 5 else 3)
        t = k.at((s * .36 * r, y - desce, .1 * r), (0, s * 16, 0))
        roda(t, so or "Vermelho", VERM, [(.2 * r, 0), (.21 * r, .1 * r), (0, .25 * r)], seg, sz=1.55)


def forte(k, so, r, t, seg=18, desce=.34):
    """A Moeda Forte inteira, em pé: o chão dela é y = 0."""
    y = (desce + .96) * r
    q = k.at((0, y, 0))
    z = de_pe(q, so, r, t, seg)
    rosto(q, r, z, so, 11)
    for s in (-1, 1):
        muque(q, so, r, s)
    pernas(q, so, r, -.94 * r, desce)
    return q


# ------------------------------------------------------------------------------------------------- o telhado
TORTA = [(0.0, 0.0, .5, -.7), (.7, .25, -1, 1.1), (1.3, -.05, 1, -.9), (.6, .3, -.8, -2.7), (-.45, .05, .9, -1)]  # quanto cada moeda saiu do prumo
ESP, SOBE = 1.62, 1.44  # a grossura da moeda e quanto a pilha sobe com ela: a de cima afunda um pouco na de baixo, senão a torta deixa ver o céu


def telhado():
    m = nk.telhado(LOJA)
    F = rua(m).at((-.4, 0, .6))
    y = .05  # a de baixo também está torta, e nada pode entrar no telhado
    for i, (u, w, gx, gz) in enumerate(TORTA):
        moeda(F.at((u, y, w), (gx, 0, gz)), None, 4.75 - .1 * (i % 3), ESP, 16, fundo=i > 0, miolo=False, riscos=True)
        y += SOBE
    # as três de cima balançam juntas
    u0, w0 = -1.0, .35
    m.spin("Topo", (-(u0 - .4), y, -(w0 + .6)), (0, 0, 1))
    T = F.at((u0, y - .05, w0))
    moeda(T.at((0, 0, 0), (0, 0, .4)), "Topo", 4.35, ESP, 16, fundo=True, miolo=False, riscos=True)
    moeda(T.at((.35, SOBE, 0), (.6, 0, -1.4)), "Topo", 3.6, 1.04, 14, fundo=True, riscos=True)
    forte(T.at((.3, SOBE + .92, .1), (0, 24, 0)), "Topo", 2.62, .95, 18, desce=.3)
    # as que já caíram: duas no canto e uma encostada na pilha
    c = F.at((8.1, 0, 2.3))
    moeda(c, None, 2.3, .8, 12, miolo=False, riscos=True)
    moeda(c.at((.5, .8, -.3), (2, 0, 3)), None, 2.15, .8, 12, riscos=True)
    c = F.at((6.6, 2.12, 4.5), (-22, 26, 0))  # na beirada, mas sem descer na frente da parede
    z = de_pe(c, None, 2.05, .62, 14, costas=False)
    for q in ([(-.92, -.62), (.92, -.62), (.92, -.36), (-.92, -.36)], [(-.92, -.24), (.92, -.24), (1.1, .56), (.5, .1), (0, .82), (-.5, .1), (-1.1, .56)]):  # do lado da coroa
        c.decal("Ouro", OURO, q, z=z + .03)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o porco
def porco_cabeca(k, so=None, olho=True, dorme=False, seg=8, rings=5, mascara=True):
    """A cabeça do porquinho mascarado, de frente para +z, com um raio de mais ou menos 0,7."""
    lab = lambda nome: so or nome  # noqa: E731
    c = Casca(k, .72, .64, .64).bola(lab("Porco"), PORCO, seg, rings)
    roda(k.at((0, -.12, .5), (90, 0, 0)), lab("Porco2"), PORCO2, [(.31, 0), (.31, .22), (0, .23)], 7, sz=.82)
    for s in (-1, 1):
        k.decal(lab("Tinta"), TINTA, oval(.05, .08, 5, s * .11, -.12), z=.75)
        k.faces(lab("Porco"), PORCO, [q[::d] for q in ([(s * .22, .56, .1), (s * .62, .34, .06), (s * .66, .92, .26)],) for d in (1, -1)])
    if mascara:
        c.mascara(TINTA, 14, 17, 74, lab("Tinta"), 1.04, no=False, n=6)
    if olho and not dorme:
        c.olhos(24, 15, .15, (.1, -.1), .55, folga=1.08, n=7, label=lab("Olho"), brilho=False)
    if dorme:
        for s in (-1, 1):
            c.fita(lab("Creme"), CREME, [s * 25 - 13, s * 25, s * 25 + 13], lambda g, s=s: 13 - 4 * (abs(g - s * 25) < 1), lambda g, s=s: 17 - 4 * (abs(g - s * 25) < 1), 1.09)
    return c


def nota(k, label, cor, w=1.5, h=.8, z=0.0, selo=("Verde", VERDE), curva=0.0, dupla=False):
    """Uma nota da casa: o papel, o oval do meio e a máscara dentro dele. curva: quanto as pontas voltam para trás."""
    xs = (-w / 2, 0, w / 2) if curva else (-w / 2, w / 2)
    f = lambda x: z - curva * (2 * x / w) ** 2  # noqa: E731
    k.faces(label, cor, [[(a, -h / 2, f(a)), (b, -h / 2, f(b)), (b, h / 2, f(b)), (a, h / 2, f(a))] for a, b in zip(xs, xs[1:])])
    if dupla:
        k.faces(label, cor, [[(a, -h / 2, f(a) - .02), (b, -h / 2, f(b) - .02), (b, h / 2, f(b) - .02), (a, h / 2, f(a) - .02)][::-1] for a, b in zip(xs, xs[1:])])
    if selo:
        r = min(w, h) * .35
        k.decal(*selo, oval(r, r, 7), z=z + .025)


# ------------------------------------------------------------------------------------------------- a fachada
def coluna_de_moedas(k, alto, r, seed, n=12, seg=7):
    """A coluna da porta: uma pilha de moedas em que nenhuma está no prumo, uma clara e uma escura. Da altura do olho para baixo cada uma afina para cima, e
    dali em diante, para baixo: assim o degrau entre duas nunca mostra o vão."""
    rng = random.Random(seed)
    h = alto / n
    for i in range(n):
        q = k.at((rng.uniform(-.1, .1), i * h, rng.uniform(-.04, .06)), (0, 0, rng.uniform(-1.6, 1.6)))
        ra, rb = (r, r * .91) if (i + .5) * h < 5.2 else (r * .91, r)
        roda(q, *(("Ouro", OURO) if i % 2 == 0 else ("Ouro2", OURO2)), [(ra, -.03), (rb, h + .03)], seg, a0=-14.0, a1=194.0)


def roseta(k, r, n=7):
    """O florão dos cantos da nota: as pontas que nas notas de verdade ficam em volta do número; aqui, em volta de uma moeda."""
    k.decal("Verde", VERDE, [((r if i % 2 else r * .8) * math.cos(math.pi * i / n), (r if i % 2 else r * .8) * math.sin(math.pi * i / n)) for i in range(2 * n)], z=0)
    roda(k.at((0, 0, .02), (90, 0, 0)), "Ouro", OURO, [(r * .56, 0), (r * .5, .1), (0, .12)], 7)


def porco_espiando(F):
    """O porquinho em cima de duas moedas, com as mãos no vidro: da rua só se vê o rabinho, o nó da máscara e a moeda entalada nas costas."""
    k = F.at((11.0, 0, 1.18))
    moeda(k.at((.05, .34, 0)), None, .82, .3, 10, topo=False, miolo=False)
    moeda(k.at((-.05, .64, .02), (0, 0, 2)), None, .78, .3, 10, miolo=False)
    k = k.at((0, .94, -.1))
    for s in (-1, 1):
        k.wire("Porco", PORCO, [(s * .34, .75, 0), (s * .36, 0, .05)], [.27, .22], seg=5)
        k.tube("Porco", PORCO, [(s * .52, 1.5, -.1), (s * .82, 2.15, -.3), (s * .8, 2.6, -.42)], [.22, .19, .17], seg=5)
    c = Casca(k, .82, .9, .74, pos=(0, 1.22, 0)).bola("Porco", PORCO, 9, 6)
    k.tube("Porco2", PORCO2, [(0, .84, .66), (.1, .92, .84), (.2, .78, .86), (.1, .68, .82), (.0, .78, .9)], .06, seg=3)
    c.disco("Tinta", TINTA, 0, 42, .36, .07, 1.02, 6)
    q = k.at((0, 2.02, .44), (-48, 0, 0))
    de_pe(q, None, .34, .1, 9, costas=False)
    h = k.at((0, 2.42, -.06), (0, 180, 0))
    d = Casca(h, .72, .64, .6).bola("Porco", PORCO, 8, 5)
    d.fita("Tinta", TINTA, [100, 140, 180, 220, 260], 4, 24, 1.04)
    for s in (-1, 1):
        k.faces("Porco", PORCO, [q[::e] for q in ([(s * .2, 2.9, .0), (s * .6, 2.74, .0), (s * .66, 3.3, -.12)],) for e in (1, -1)])
        k.faces("Tinta", TINTA, [q[::e] for q in ([(0, 2.6, .62), (s * .36, 2.34, .74), (s * .22, 2.2, .72)],) for e in (1, -1)])


def franja_de_notas(F):
    """As notas penduradas na beirada do toldo, dos dois lados do letreiro."""
    for s in (-1, 1):
        for i in range(4):
            k = F.at((s * (12.75 + 1.27 * i), 10.62, 2.72), (-6, 0, (-3, 2, -1, 4)[i]))
            nota(k, "Nota", NOTA, 1.12, .66, 0, ("Verde", VERDE))


def fachada():
    m = nk.fachada(LOJA)
    F = rua(m)
    fk.parede(m, NOTA2)
    w = fk.FUNDO + .02
    for s in (-1, 1):
        a, b = sorted((s * 5.02, s * 18))
        fk.bloco(m, "Verde2", VERDE2, a, b, 0, .34, fk.FUNDO - .1, fk.FUNDO + .3, .1)
        coluna_de_moedas(F.at((s * 5.8, .3, fk.FUNDO - .05)), 9.95, .66, 3 + s)
        # a pilastra de fora, de mármore com as pontas douradas
        p = F.at((s * 17.4, 0, fk.FUNDO - .05))
        v = dict(a0=-10.0, a1=190.0)
        roda(p, "Verde", VERDE, [(.46, 1.2), (.4, 9.4)], 4, **v)
        roda(p, "Ouro", OURO, [(.56, .3), (.58, .9), (.42, 1.3)], 4, **v)
        roda(p, "Ouro", OURO, [(.4, 9.3), (.58, 9.8), (.58, 10.3)], 4, **v)
        # a nota pintada embaixo da vitrine: a moldura dupla, os florões e a máscara no meio
        q = F.at((s * 11.5, 1.32, w))
        q.decal("Nota", NOTA, soft(rect(9.9, 1.62), .3, 1), z=0)
        for x in (-4.1, 4.1):
            roseta(q.at((x, 0, .03)), .56)
        if s < 0:
            q.decal("Verde", VERDE, oval(1.0, .68, 12), z=.03)
            q.decal("Ouro", OURO, [(x * .84, y * .84 - .1) for x, y in MASCARA], z=.06)
            for l in (-1, 1):
                q.decal("Verde", VERDE, oval(.15, .13, 6, l * .32, .0), z=.085)
        for x in (-1, 1):
            q.decal("Verde", VERDE, rect(1.7, .16, x * 2.3, .3), z=.03)
            q.decal("Verde", VERDE, rect(1.2, .16, x * 2.05, -.1), z=.03)
    fk.vitrine(m, OURO, canto=1.5, larg=.55, passos=2, peitoril=VERDE)
    fk.caixa(m, "Verde", VERDE, -5.95, 5.95, 10.02, 10.7, -fk.FUNDO, .9)
    fk.toldo(m, (VERDE, CREME), 13, fk.quarto(2), nomes=("Verde", "Creme"), fundo_cor=VERDE2)
    fk.cornija(m, OURO, nome="Ouro")
    franja_de_notas(F)
    porco_espiando(F)
    letreiro(m, F)
    return nk.pronto(m)


def letreiro(m, F):
    """A placa é uma nota verde-escura de moldura dourada; em cada ponta, a cara da Moeda Forte."""
    w1 = fk.PLACA_W - .1
    fora, dentro = fk.contorno_placa(.7, 2), fk._encolhe(fk.contorno_placa(.7, 2), .3)
    fk.placa(m, "Verde2", VERDE2, fora, w1 - .3, w1, pos=(0, fk.PLACA_V), costas=True)
    fk.junta(m, "Ouro", OURO, fk.shape_moldura, fk.em((0, fk.PLACA_V, 0)), "", fora=fora, dentro=dentro, w0=w1 - .05, w1=w1 + .24, borda=.25)
    for s in (-1, 1):
        k = F.at((s * 10.55, fk.PLACA_V, w1 + .02))
        roda(k.at(rot=(90, 0, 0)), "Ouro", OURO, [(1.08, 0), (1.08, .16)], 12, outra=("Ouro2", OURO2))
        roda(k.at(rot=(90, 0, 0)), "Ouro", OURO, [(1.08, .16), (.98, .26)], 12)
        k.decal("Ouro", OURO, oval(.98, .98, 12), z=.26)
        rosto(k, .98, .26, n=7, d=.02, olha=(-s * .05, -.02))
    nk.nome(m, "MOEDA FORTE", "BIG COIN", "TitanOne-Regular", 1.66, LETRA, OURO2, largura=18.0, w=w1, fundo=.3, recuo=.09, grossura=0, tol=.05, tol_borda=.12)


# ------------------------------------------------------------------------------------------------- a sala
PAPEL, PAPEL2, PAPEL3 = rgb(100, 136, 92), NOTA2, NOTA  # as notas da parede: o escuro da máscara, o papel e o desenho
PISO, PISO2 = CREME2, rgb(142, 166, 118)  # o mármore creme (o mesmo tom do saco: uma cor a menos para o celular desenhar) e o verde
# o que já tem coisa pendurada, por parede: (u0, u1, y0, y1); ali a nota da parede fica sem o desenho do meio
PENDURADO = {"esq": ((2.4, 11.0, 4.7, 10.8), (13.0, 22.4, 5.2, 10.2)), "dir": ((-23, -13, 6.0, 9.2), (-9.6, -5.2, 4.4, 8.4), (-11.8, -2.6, 9.0, 11.0)), "fundo": ((-15, -7, 4, 9), (7, 15, 4, 9), (-2.6, 2.6, 5, 11.2), (-7, -3, 6, 10), (3, 7, 6, 10))}


def nota_da_parede(w, u0, u1, y0, y1, inteira, desenho, giro=0.0):
    """Uma das notas gigantes do papel de parede, colada um pouco torta: a moldura fina, a moeda de dois cantos e, onde não há nada pendurado na frente, o
    oval do meio com a cara mascarada. O pedaço de nota que sobra na quina é liso."""
    w = w.at(((u0 + u1) / 2, (y0 + y1) / 2, 0), (0, 0, giro if inteira else 0))
    comp, alto = u1 - u0, y1 - y0
    w.decal("Papel2", PAPEL2, rect(comp, alto), z=.065)
    if not inteira:
        return
    f, d = rect(comp - .56, alto - .52), rect(comp - .82, alto - .78)
    w.faces("Papel3", PAPEL3, [[(*f[i], .09), (*f[(i + 1) % 4], .09), (*d[(i + 1) % 4], .09), (*d[i], .09)] for i in range(4)])
    for s in (-1, 1):
        w.decal("Papel3", PAPEL3, oval(.3, .3, 9, s * (comp - 1.75) / 2, -s * (alto - 1.7) / 2), z=.09)
    if desenho:
        w.decal("Papel3", PAPEL3, oval(1.2, 1.12, 14), z=.09)
        w.decal("Papel", PAPEL, [(a * 1.22, b * 1.22) for a, b in ((-.76, .3), (-.66, -.08), (-.3, -.16), (0, .02), (.3, -.16), (.66, -.08), (.76, .3), (0, .24))], z=.112)
        for s in (-1, 1):
            w.decal("Papel3", PAPEL3, oval(.17, .15, 5, s * .46, .08), z=.134)


def paredes(k):
    """O lambri verde com o friso dourado e, daí para cima, a parede forrada de notas gigantes, uma fiada desencontrada da outra."""
    rng = random.Random(12)
    for lado, a, b in (("dir", -Z1, -Z0), ("esq", Z0, Z1), ("fundo", -X, X)):
        w = parede(k, lado)
        w.faces("Verde", VERDE, [[(a, 0, .1), (b, 0, .1), (b, 4.0, .1), (a, 4.0, .1)]])
        faixa(w, "Verde2", VERDE2, a, b, [(0, .3), (.55, .3), (.75, .1)])
        faixa(w, "Ouro", OURO, a, b, [(3.86, .1), (4.02, .34), (4.26, .38), (4.42, .06)])
        n = round((b - a) / 4.5)
        de, ate = a + (.62 if lado == "esq" else 0), b - (.62 if lado == "dir" else 0)  # o peitoril da vitrine entra na sala: o primeiro painel começa depois dele
        d = (ate - de) / n
        for i in range(n):
            w.decal("Verde2", VERDE2, soft(rect(d - .9, 2.3, de + (i + .5) * d, 2.32), .3, 1), z=.13)
        w.faces("Piso2", PISO2, [[(a, 4.36, .04), (b, 4.36, .04), (b, H, .04), (a, H, .04)]])  # o vão entre as notas, quase da cor delas: escuro, virava muro de pedra
        comp = (b - a) / round((b - a) / 6.7)
        for j in range(2):
            y0, y1 = 4.52 + 3.3 * j, 7.66 + 3.3 * j
            u = a - (comp / 2 if j else 0)
            while u < b - .1:
                p, q = max(a, u + .09), min(b, u + comp - .09)
                c = (p + q) / 2
                livre = not any(e - 1.0 < c < f + 1.0 and g - .9 < (y0 + y1) / 2 < h + .9 for e, f, g, h in PENDURADO[lado])
                nota_da_parede(w, p, q, y0, y1, q - p > comp - .3, livre, rng.uniform(1.0, 2.4) * rng.choice((-1, 1)))
                u += comp
        faixa(w, "Ouro2", OURO2, a, b, [(11.05, .06), (11.15, .3), (11.6, .5), (11.98, .62)])


def moeda_do_piso(k, x, z, r):
    """O tapete da entrada: a moeda da casa em mosaico no chão, de cabeça para quem entra."""
    k.flat("Verde2", VERDE2, oval(r, r, 24, x, z), y=.085)
    k.flat("Ouro2", OURO2, oval(r * .93, r * .93, 24, x, z), y=.105)
    k.flat("Ouro", OURO, oval(r * .8, r * .8, 20, x, z), y=.125)
    p = k.at((x, .13, z), (-90, 180, 0))  # a cara deitada, com o queixo para a porta
    rosto(p, r * .82, 0, d=.022, n=9)


def piso(k):
    nk.chao(k, PISO)
    nk.xadrez(k, "Piso2", PISO2, 3.35, (-X, X, Z0, Z1), y=.055, folga=0.0, blocos=((-17, -14.2, 14.2, 21.4), (14.2, 17, 14.2, 21.4)))
    moeda_do_piso(k, 0, 6.4, 3.1)


def forro(k):
    """O forro de caixotões verdes entre as vigas douradas."""
    nk.forro(k, VERDE, "Verde")
    for z in (6.9, 13.8, 20.7):
        faixa(k.at((0, H, z), (0, 0, 0)), "Ouro2", OURO2, -X, X, [(-.02, -.55), (-.42, -.42), (-.42, .42), (-.02, .55)])
    for x in (-8.5, 8.5):
        faixa(k.at((x, H, 0), (0, -90, 0)), "Ouro2", OURO2, Z0, Z1, [(-.02, -.5), (-.34, -.36), (-.34, .36), (-.02, .5)])


def lustre(k):
    """Uma moeda deitada, pendurada em três correntes, com cinco lâmpadas dentro de vidro transparente."""
    q = k.at((0, 0, 9.6))
    roda(q, "Ouro2", OURO2, [(0, 10.72), (.7, 10.72)], 8)
    y, r = 10.62, 2.35
    roda(q, "Ouro", OURO, [(r - .14, y), (r, y + .12), (r, y + .32), (r - .14, y + .44)], 16, outra=("Ouro2", OURO2))
    q.faces("Ouro", OURO, [[(x, y, z) for x, z in oval(r - .14, r - .14, 16)]])
    q.faces("Verde2", VERDE2, [[(x * .62, y - .03, z * .62) for x, z in oval(r, r, 12)]])
    for i in range(3):
        t = 2 * math.pi * i / 3 + .4
        q.wire("Ouro2", OURO2, [(1.7 * math.cos(t), y + .4, 1.7 * math.sin(t)), (.25 * math.cos(t), H - .06, .25 * math.sin(t))], .06, seg=3)
    for i in range(5):
        t = 2 * math.pi * i / 5 + math.pi / 2
        c = q.at((1.82 * math.cos(t), y, 1.82 * math.sin(t)))
        roda(c, "Ouro2", OURO2, [(.3, -.26), (.2, .02)], 6)
        roda(c, "Globo", nk.VIDRO_QUENTE, [(0, -1.36), (.4, -1.18), (.54, -.78), (.28, -.24)], 7, mat=GLASS)
        roda(c, "Lampada", nk.LAMPADA, [(0, -1.02), (.19, -.76), (.08, -.24)], 5, mat=NEON)


def saco(k, r, h, cor=("Saco", CREME2), giro=0, selo=True, seg=10, orelha=True):
    """Um saco de dinheiro gordo: a barriga que assenta no chão, o pescoço amarrado de vermelho e o babado em cima."""
    q = k.at(rot=(0, giro, 0))
    roda(q, *cor, [(r * .82, 0), (r, h * .2), (r * .92, h * .5), (r * .34, h * .78)], seg)
    roda(q, "Vermelho", VERM, [(r * .36, h * .755), (r * .36, h * .83)], seg)
    if orelha:
        roda(q, *cor, [(r * .32, h * .82), (r * .62, h), (0, h * .9)], seg)
    if selo:
        t = q.at((0, h * .4, r * .93), (-7, 0, 0))
        t.decal("Verde", VERDE, oval(r * .4, r * .4, 9), z=.05)
        t.decal("Ouro", OURO, oval(r * .28, r * .28, 8), z=.075)


def sacos(k):
    """A pilha de sacos da parede da direita de quem entra; o do canto tem olhos e tênis, e um porquinho dorme em cima do deitado."""
    p = parede(k, "dir").at((-17.8, 0, 0))
    saco(p.at((-2.45, 0, 1.28)), 1.16, 2.9, giro=-8)
    # o deitado, com o porquinho em cima
    q = p.at((.05, .95, 1.24), (0, 0, 90))
    roda(q, "Saco", CREME2, [(0, -1.5), (.7, -1.36), (1.0, -.7), (.92, .35), (.32, 1.02)], 8)
    roda(q, "Vermelho", VERM, [(.35, .96), (.35, 1.14)], 8)
    roda(q, "Saco", CREME2, [(.3, 1.12), (.6, 1.5), (0, 1.36)], 8)
    d = p.at((-.2, 1.86, 1.24))
    d.ball("Porco", PORCO, 1.0, pos=(.62, .34, -.1), scale=(.98, .66, .72), seg=8, rings=5)
    for x in (.3, 1.0):
        d.ball("Porco", PORCO, 1.0, pos=(x, .02, .52), scale=(.2, .2, .28), seg=5, rings=3)
    d.tube("Porco2", PORCO2, [(1.55, .5, -.1), (1.76, .6, .0), (1.8, .42, .06), (1.7, .4, -.04)], .06, seg=3)
    porco_cabeca(d.at((-.52, .34, .3), (12, 24, 14), .92), dorme=True)
    # o que tem gente dentro
    g = p.at((2.5, .32, 1.26), (0, 10, 0))
    saco(g, 1.12, 3.0, giro=0, selo=False)
    for s in (-1, 1):
        g.decal("Tinta", TINTA, oval(.27, .29, 8, s * .3, 1.72), z=.93)
        g.decal("Olho", OLHO, oval(.18, .2, 8, s * .3, 1.73), z=.955)
        g.decal("Tinta", TINTA, oval(.08, .1, 6, s * .3 - .06, 1.7), z=.98)
        roda(g.at((s * .42, -.32, .56), (0, s * 14, 0)), "Vermelho", VERM, [(.28, .1), (.28, .2), (.14, .42), (0, .44)], 6, sz=1.5)
        roda(g.at((s * .42, -.32, .56), (0, s * 14, 0)), "Creme", CREME, [(.29, 0), (.29, .12)], 6, sz=1.5)


def lingote(k, comp=2.2, larg=1.05, alto=.55, cor=("Ouro", OURO), so="tfdp"):
    """Uma barra em forma de telhado cortado, deitada no eixo z, com a ponta para +z. so: o que se desenha dela (topo, frente, direita e esquerda, p = os dois)."""
    a, b, c, d = larg / 2, larg / 2 - .17, comp / 2, comp / 2 - .16
    if "t" in so:
        k.faces(*cor, [[(-b, alto, d), (b, alto, d), (b, alto, -d), (-b, alto, -d)]])
    if "f" in so:
        k.faces(*cor, [[(-a, 0, c), (a, 0, c), (b, alto, d), (-b, alto, d)]])
    for s, letra in ((1, "d"), (-1, "e")):
        if letra in so or "p" in so:
            k.faces(*cor, [[(s * a, 0, c), (s * a, 0, -c), (s * b, alto, -d), (s * b, alto, d)][::s]])


def halter(k, comp, r, so=None):
    """O halter da Moeda Forte: duas moedas de cada lado de um cano."""
    k.tube("Tinta", TINTA, [(-comp / 2, 0, 0), (comp / 2, 0, 0)], .11, seg=5)
    for s in (-1, 1):
        for x, q in ((comp / 2 - .34, r), (comp / 2 - .72, r * .74)):
            roda(k.at((s * (x - .13), 0, 0), (0, 0, -90 * s)), "Ouro", OURO, [(0, 0), (q - .06, 0), (q, .08), (q, .2), (q - .06, .28), (0, .28)], 12, outra=("Ouro2", OURO2))


def estrado(k):
    """As barras de ouro no estrado de madeira, empilhadas em escada, uma fora do lugar, e o halter esquecido em cima."""
    p = parede(k, "esq").at((17.8, 0, 0))
    for z in (.5, 1.3, 2.1):
        p.box("Couro", COURO, (7.0, .2, .56), pos=(0, .42, z))
    for x in (-3.1, 0, 3.1):
        p.box("Couro", COURO, (.5, .34, 2.3), pos=(x, .17, 1.3))
    rng = random.Random(6)
    for j, n in enumerate((6, 5, 4)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 1.12 + (.5 if j == 2 else 0)
            lingote(p.at((x, .53 + .58 * j, 1.3), (0, rng.uniform(-3, 3), 0)), 2.3 - .1 * j, 1.08, .57, so="tfp")
        # o ouro do meio da pilha, por trás dos vãos
        p.quad("Ouro2", OURO2, 1.12 * n - .5, .5, (.5 if j == 2 else 0, .8 + .58 * j, 1.9))
    lingote(p.at((-2.5, 1.7, 1.36), (0, 34, 0)), 2.0, 1.0, .52, so="tfp")
    halter(p.at((.85, 2.86, 1.3), (0, 8, 4)), 3.3, .62)


def relogio(k, r=1.35, h=3, mi=0, humor="acordado", cor=VERM):
    """Um relógio de fuso com cara: acordado, com sono ou dormindo de touca."""
    a = k.at(rot=(90, 0, 0))
    roda(a, "Ouro", OURO, [(r, .05), (r, .34), (r * .88, .44), (r * .82, .3)], 14)
    k.decal("Creme", CREME, oval(r * .84, r * .84, 14), z=.29)
    for i in range(4):
        t = math.pi * i / 2
        k.at((r * .7 * math.cos(t), r * .7 * math.sin(t), 0), (0, 0, math.degrees(t))).decal("Tinta", TINTA, rect(.2, .1), z=.31)
    for s in (-1, 1):
        if humor == "dormindo":
            k.decal("Tinta", TINTA, [(s * .16, .2), (s * .34, .1), (s * .56, .22), (s * .56, .3), (s * .34, .2), (s * .16, .29)], z=.32)
        else:
            k.decal("Tinta", TINTA, oval(.24, .26, 8, s * .36, .24), z=.32)
            k.decal("Olho", OLHO, oval(.19, .21, 8, s * .36, .24), z=.34)
            k.decal("Tinta", TINTA, oval(.09, .11, 6, s * .36, .2), z=.36)
            if humor == "sono":
                k.decal("Ouro2", OURO2, [(s * .36 - .27, .22), (s * .36 + .27, .22), (s * .36 + .22, .46), (s * .36, .54), (s * .36 - .22, .46)], z=.38)
    for g, comp, larg in ((90 - 30 * h, r * .46, .13), (90 - 6 * mi, r * .66, .09)):  # os ponteiros saem do nariz
        k.at((0, -.12, 0), (0, 0, g)).decal("Tinta", TINTA, [(-.12, -larg / 2), (comp * .8, -larg / 2), (comp, 0), (comp * .8, larg / 2), (-.12, larg / 2)], z=.4)
    k.dome("Vermelho", VERM, .17, .15, pos=(0, -.12, .4), rot=(90, 0, 0), seg=6, rings=1)
    if humor == "dormindo":  # a touca, com o pompom caído
        t = k.at((0, 0, .34), k=(1, 1, .5))  # achatada, para não entrar na parede
        t.tube("Vermelho", VERM, [(-.1, r * .84, 0), (.42, r * 1.2, .06), (1.12, r * 1.12, .12), (1.5, r * .62, .16)], [.62, .42, .22, .08], seg=6)
        k.ball("Creme", CREME, .2, pos=(1.54, r * .54, .4), seg=6, rings=3)


def coxinha(k, s=1.0, z=0.0):
    k.decal("Couro", COURO, [(x * s, y * s) for x, y in ((-.42, -.36), (-.24, -.52), (.24, -.52), (.42, -.36), (.4, -.08), (.16, .3), (.03, .62), (-.05, .6), (-.17, .28), (-.4, -.08))], z=z)
    k.decal("Ouro", OURO, [(x * s, y * s) for x, y in ((-.27, -.28), (-.14, -.36), (-.18, -.02), (-.08, .24), (-.22, .0))], z=z + .02)


def banana(k, s=1.0, z=0.0):
    k.decal("Ouro", OURO, [(x * s, y * s) for x, y in ((-.5, .3), (-.42, .34), (-.2, .02), (.14, -.1), (.42, -.02), (.5, -.16), (.2, -.36), (-.16, -.3), (-.42, -.04))], z=z)
    k.decal("Creme", CREME, [(x * s, y * s) for x, y in ((-.52, .28), (-.42, .32), (-.44, .46), (-.52, .44))], z=z + .015)


def chinelo(k, s=1.0, z=0.0):
    k.decal("Vermelho", VERM, [(x * s, y * s) for x, y in ((-.2, -.56), (.16, -.56), (.24, -.2), (.28, .3), (.12, .58), (-.12, .6), (-.28, .34), (-.24, -.1))], z=z)
    for q in ([(-.27, .02), (-.2, -.04), (.03, .34), (-.03, .4)], [(.26, .0), (.2, -.08), (-.03, .32), (.03, .4)]):
        k.decal("Creme", CREME, [(x * s, y * s) for x, y in q], z=z + .02)


def picole(k, s=1.0, z=0.0):
    k.decal("Creme2", CREME2, rect(.14 * s, .5 * s, 0, -.44 * s), z=z)
    k.decal("Porco2", PORCO2, [(x * s, y * s) for x, y in ((-.27, -.28), (.27, -.28), (.27, .36), (.16, .56), (-.16, .56), (-.27, .36))], z=z + .015)
    k.decal("Creme", CREME, [(x * s, y * s) for x, y in ((-.27, .12), (-.1, .02), (.08, .14), (.27, .04), (.27, .36), (.16, .56), (-.16, .56), (-.27, .36))], z=z + .03)


def mosca(k, s=1.0, z=0.0):
    """Vista de cima, gorda, de asa aberta e olho vermelho: precisa se ler de longe no quadro escuro."""
    s *= 1.42
    for l in (-1, 1):
        k.at((l * .24 * s, -.03 * s, 0), (0, 0, -26 * l)).decal("Creme", CREME, oval(.25 * s, .12 * s, 7), z=z)
    k.decal("Papel3", PAPEL3, oval(.13 * s, .25 * s, 8, 0, -.08 * s), z=z + .02)
    for y in (-.05, -.17):
        k.decal("Verde", VERDE, rect(.2 * s, .055 * s, 0, y * s), z=z + .035)
    for l in (-1, 1):
        k.decal("Vermelho", VERM, oval(.095 * s, .11 * s, 6, l * .09 * s, .2 * s), z=z + .04)


def quadro_de_cambio(k):
    """O quadro do câmbio do dia, só de figura: a coxinha vale três bananas, o chinelo vale dois picolés, e a nota da casa vale uma mosca."""
    q = parede(k, "esq").at((6.8, 7.75, 0))
    chapa(q, "Verde2", VERDE2, soft(rect(8.4, 6.0), .4, 2), .05, .42, .3, borda_cor=("Ouro", OURO))
    linhas = ((coxinha, (banana, banana, banana)), (chinelo, (picole, picole)), (None, (mosca,)))
    for j, (um, outros) in enumerate(linhas):
        y = 1.78 - 1.78 * j
        for x in (-2.9, .7, 2.0, 3.3):
            q.decal("Tinta", TINTA, soft(rect(1.62 if x < 0 else 1.18, 1.5, x, y), .14, 1), z=.45)
        for dy in (-.17, .17):
            q.decal("Ouro", OURO, rect(.72, .15, -1.05, y + dy), z=.45)
        c = q.at((-2.9, y, .47))
        if um:
            um(c, 1.05)
        else:
            nota(c, "Nota", NOTA, 1.3, .72, 0, ("Verde", VERDE))
        for i, f in enumerate(outros):
            f(q.at((.7 + 1.3 * i, y, .47)), .86)


def antes_e_depois(k):
    """Os dois retratos da academia: a moeda magrinha e a mesma moeda depois."""
    p = parede(k, "esq")
    for u, y, forte_ in ((15.2, 7.7, False), (20.2, 7.7, True)):
        q = p.at((u, y, 0), (0, 0, -2 if forte_ else 3))
        chapa(q, "Ouro2", OURO2, soft(rect(4.1, 4.9), .3, 1), .05, .3, .2, borda_cor=("Ouro", OURO))
        q.decal("Creme", CREME, rect(3.3, 4.1), z=.32)
        if forte_:
            z = .34
            c = q.at((0, .1, 0))
            for s in (-1, 1):  # os braços pintados
                c.decal("Ouro", OURO, [(s * x, yy) for x, yy in ((.7, .28), (1.0, .46), (1.2, .3), (1.24, .95), (1.5, 1.0), (1.58, .2), (1.4, -.2), (.7, -.18))], z=z)
                c.decal("Ouro", OURO, oval(.24, .24, 7, s * 1.36, 1.12), z=z + .01)
                c.decal("Ouro2", OURO2, rect(.16, .8, s * .3, -1.2), z=z)
                c.decal("Vermelho", VERM, oval(.3, .15, 6, s * .4, -1.6), z=z + .02)
            c.decal("Ouro", OURO, oval(1.02, 1.02, 14), z=z + .03)
            rosto(c, .98, z + .03, d=.02, n=7)
        else:
            c = q.at((0, .2, 0))
            c.decal("Ouro", OURO, oval(.6, .62, 11), z=.34)
            rosto(c, .58, .34, d=.02, n=6, rosca=False)
            for s in (-1, 1):
                c.decal("Ouro2", OURO2, [(s * .56, .1), (s * 1.0, -.44), (s * .96, -.52), (s * .54, -.02)], z=.33)
                c.decal("Ouro2", OURO2, rect(.09, 1.0, s * .2, -1.05), z=.33)
                c.decal("Vermelho", VERM, oval(.2, .1, 6, s * .26, -1.56), z=.36)


def cofre_pintado(k):
    """O cofre da casa é pintado na parede: a tinta ainda escorre, e o balde ficou ali com o pincel."""
    p = parede(k, "dir").at((-7.2, 6.55, 0))
    aco, aco2 = ("Aco", rgb(178, 196, 186)), ("Piso2", PISO2)
    r = 2.05
    p.decal(*aco2, [(r * math.cos(2 * math.pi * i / 20) * (1 + .02 * math.sin(5 * i)), r * math.sin(2 * math.pi * i / 20)) for i in range(20)], z=.15)
    p.decal(*aco, oval(.84 * r, .82 * r, 18, .04, .02), z=.175)
    p.decal(*aco2, oval(.64 * r, .63 * r, 14, .02, 0), z=.2)
    p.decal(*aco, oval(.58 * r, .57 * r, 14, -.01, .02), z=.225)
    for g in range(8):
        t = 2 * math.pi * g / 8
        p.decal(*aco, oval(.13, .12, 5, .92 * r * math.cos(t), .92 * r * math.sin(t)), z=.2)
    for g in (12, 72, 132):  # o volante torto
        p.at((0, 0, 0), (0, 0, g)).decal("Tinta", TINTA, soft(rect(1.6, .17), .07, 1), z=.25)
    p.decal(*aco2, oval(.27, .26, 7), z=.275)
    for x, y, d in ((-1.1, -1.7, .62), (-.3, -1.98, .36), (.5, -1.95, .55), (1.2, -1.6, .8)):  # o que escorreu
        p.decal(*aco2, [(x - .12, y + .2), (x - .09, y - d + .12), (x - .05, y - d), (x + .05, y - d), (x + .09, y - d + .12), (x + .12, y + .2)], z=.14)
    b = parede(k, "dir").at((-10.2, 0, .5))
    roda(b, *aco, [(.33, 0), (.4, .78)], 8)
    b.flat(*aco2, oval(.38, .38, 8), y=.7)
    b.tube("Couro", COURO, [(.1, .6, .0), (.34, 1.5, -.16)], .07, seg=4)
    b.wire("Tinta", TINTA, [(-.4, .74, 0), (-.3, 1.02, .22), (.3, 1.02, .22), (.4, .74, 0)], .03, seg=3)


def varal(k):
    """As notas lavadas secando no varal, na parede de quem entra: seis, com os pregadores, e uma que já se soltou de um lado."""
    p = parede(k, "dir").at((-7.2, 0, 0))
    a, b = -4.6, 4.6
    y = lambda x: 10.75 - .5 * (1 - (x / 4.6) ** 2)  # noqa: E731
    for x in (a, b):
        p.tube("Ouro2", OURO2, [(x, 10.8, .12), (x, 10.8, .62)], .1, seg=5)
    p.wire("Tinta", TINTA, [(x, y(x), .56) for x in (-4.6, -2.3, 0, 2.3, 4.6)], .035, seg=3)
    for i in range(5):
        x = -3.5 + 1.75 * i
        solta = i == 3
        q = p.at((x, y(x) - .02, .5), (0, 0, -34 if solta else (4, -3, 2, 0, -4)[i]))
        r = q.at((.55 if solta else 0, -.52, 0), (5, 0, 0))
        nota(r, "Nota", NOTA, 1.5, .94, 0, ("Verde", VERDE), curva=.1)
        for l in ((-1,) if solta else (-1, 1)):
            q.box("Vermelho" if (i + l) % 3 else "Creme", VERM if (i + l) % 3 else CREME, (.13, .34, .16), pos=(l * .52 + (.55 if solta else 0), -.04, .03))


def altar(k):
    """O sol dourado atrás da moeda que gira, e a luva de mordomo que a equilibra na ponta do dedo."""
    w = parede(k, "fundo").at((0, 8.8, 0))
    n = 20
    w.decal("Verde2", VERDE2, oval(2.1, 2.1, n), z=.13)
    for i in range(10):
        t0, t1 = 2 * math.pi * i / 10, 2 * math.pi * (i + .5) / 10
        w.decal("Verde", VERDE, [(0, 0), (2.06 * math.cos(t0), 2.06 * math.sin(t0)), (2.06 * math.cos(t1), 2.06 * math.sin(t1))], z=.155)
    roda(w.at(rot=(90, 0, 0)), "Ouro", OURO, [(2.36, .08), (2.36, .3), (2.22, .42), (2.06, .3), (2.04, .1)], n)
    q = parede(k, "fundo")
    roda(q.at((0, 6.1, 0), (90, 0, 0)), "Verde", VERDE, [(.46, 0), (.42, .86)], 8)
    roda(q.at((0, 6.1, .8), (90, 0, 0)), "Ouro", OURO, [(.36, 0), (.48, .05), (.48, .3), (.34, .36)], 8)
    luva = ("Creme", CREME)
    q.ball(*luva, 1.0, pos=(0, 6.2, 1.5), scale=(.45, .42, .46), seg=8, rings=5)
    q.tube(*luva, [(0, 6.36, 1.74), (0, 6.78, 1.8), (0, 7.2, 1.8)], [.2, .17, .13], seg=6)
    for i in range(3):
        q.ball(*luva, .17, pos=(-.02, 6.3 - .2 * i, 1.94 - .05 * i), scale=(1.5, 1, 1), seg=5, rings=3)
    q.tube(*luva, [(.32, 6.24, 1.5), (.28, 6.48, 1.84)], [.16, .13], seg=5)


def grafico(k):
    """O gráfico da moeda: sobe, sobe e despenca para fora do quadro, pela parede, até o rodapé."""
    q = parede(k, "fundo").at((5.15, 8.1, 0))
    chapa(q, "Creme", CREME, soft(rect(4.3, 3.5), .25, 1), .05, .26, .16, borda_cor=("Ouro2", OURO2))
    for y in (-.75, 0, .75):
        q.decal("Creme2", CREME2, rect(3.6, .06, 0, y), z=.28)
    pts = [(-1.7, -1.1, .3), (-1.05, -.2, .3), (-.65, -.65, .3), (.35, 1.15, .3), (.8, .55, .3), (1.2, .85, .3), (1.42, -1.5, .3), (1.3, -2.4, .17), (1.5, -3.55, .17), (1.5, -4.0, .42), (1.5, -4.3, .42), (1.55, -6.3, .17)]
    for (xa, ya, za), (xb, yb, zb) in zip(pts, pts[1:]):
        d = math.hypot(xb - xa, yb - ya)
        nx, ny = -(yb - ya) / d * .09, (xb - xa) / d * .09
        ex, ey = (xb - xa) / d * .05, (yb - ya) / d * .05
        q.faces("Vermelho", VERM, [[(xa - ex - nx, ya - ey - ny, za), (xb + ex - nx, yb + ey - ny, zb), (xb + ex + nx, yb + ey + ny, zb), (xa - ex + nx, ya - ey + ny, za)]])
    q.decal("Vermelho", VERM, [(1.2, -6.2), (1.56, -6.85), (1.92, -6.2)], z=.17)


def funcionario(k):
    """O funcionário do mês: o porquinho, de gravata e de máscara."""
    q = parede(k, "fundo").at((-4.95, 7.75, 0), (0, 0, 2))
    chapa(q, "Verde", VERDE, soft(rect(3.3, 3.9), .3, 1), .05, .28, .2, borda_cor=("Ouro", OURO))
    c = q.at((0, .1, .3))
    c.decal("Creme", CREME, [(-1.05, -1.7), (1.05, -1.7), (.75, -1.0), (.3, -.75), (-.3, -.75), (-.75, -1.0)], z=0)
    c.decal("Vermelho", VERM, [(0, -.8), (.16, -.95), (.2, -1.6), (0, -1.7), (-.2, -1.6), (-.16, -.95)], z=.03)
    for s in (-1, 1):
        c.decal("Porco", PORCO, [(s * .3, .62), (s * .85, .5), (s * .86, 1.12)], z=.03)
    c.decal("Porco", PORCO, oval(.92, .84, 12, 0, .02), z=.05)
    c.decal("Tinta", TINTA, [(x * .98, y * .92 + .12) for x, y in MASCARA], z=.075)
    for s in (-1, 1):
        c.decal("Olho", OLHO, oval(.18, .18, 8, s * .34, .24), z=.1)
        c.decal("Tinta", TINTA, oval(.09, .1, 6, s * .34 - .03, .22), z=.12)
        c.decal("Tinta", TINTA, oval(.05, .09, 5, s * .12, -.22), z=.12)
    c.decal("Porco2", PORCO2, oval(.34, .25, 9, 0, -.22), z=.1)
    q.decal("Ouro", OURO, [(((.42 if i % 2 == 0 else .19) * math.sin(math.pi * i / 5)) + 1.3, (.42 if i % 2 == 0 else .19) * math.cos(math.pi * i / 5) + 1.55) for i in range(10)], z=.5)


def sala():
    m = nk.dentro("Sala", LOJA)
    k = nk.Kit(m)
    piso(k)
    forro(k)
    paredes(k)
    nk.frente_dentro(k, PAPEL, OURO2, VERDE, nomes=("Papel", "Ouro2"), rodape=("Verde2", VERDE2))
    lustre(k)
    altar(k)
    quadro_de_cambio(k)
    grafico(k)
    funcionario(k)
    antes_e_depois(k)
    cofre_pintado(k)
    varal(k)
    p = parede(k, "dir")
    for u, h, mi, humor in ((-14.6, 3, 0, "acordado"), (-18.0, 10, 40, "sono"), (-21.4, 4, 10, "dormindo")):
        relogio(p.at((u, 7.6, 0)), 1.35, h, mi, humor)
    sacos(k)
    estrado(k)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o balcão
def costura(k, pts, larg=.3, vao=.24, z=0.0, deitada=False):
    """Os pontos da costura do couro ao longo de uma linha (x, y)."""
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        n = max(1, round(d / (larg + vao)))
        for i in range(n):
            t0, t1 = (i + .5) / n - larg / 2 / d, (i + .5) / n + larg / 2 / d
            nx, ny = -(b[1] - a[1]) / d * .045, (b[0] - a[0]) / d * .045
            p, q = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            quad = [(p[0] - nx, p[1] - ny), (q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny), (p[0] + nx, p[1] + ny)]
            if deitada:
                k.flat("Creme2", CREME2, quad, y=z)
            else:
                k.decal("Creme2", CREME2, quad, z=z)


def mesao():
    """A carteira gigante: o couro gordo, a aba com o botão dourado, a costura e os cartões que sobram do bolso; em cima, o guichê e a luminária."""
    m = nk.dentro("Mesao", LOJA, view=(-.3, .5, -1))
    k = nk.Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # x para a direita de quem compra, z para a rua
    corpo = soft(rect(9.5, 3.22), .75, 3)
    volta(k, "Couro3", COURO3, corpo, [(.3, 0), (.06, .12), (.06, .42)])
    volta(k, "Couro", COURO, corpo, [(.05, .4), (-.06, .75), (-.08, 1.6), (0, 2.75)])
    tampo = [(.0, 2.7), (-.13, 2.82), (-.13, 3.06), (.02, 3.2)]
    volta(k, "Couro2", COURO2, corpo, tampo)
    k.flat("Couro2", COURO2, encolhe(corpo, .02), y=3.2)
    costura(k, [(-4.0, 1.32), (4.0, 1.32)], .34, .3, 3.222, deitada=True)
    costura(k, [(4.0, -1.32), (-4.0, -1.32)], .34, .3, 3.222, deitada=True)
    # a aba que cai na frente, com o botão
    zf = 1.61
    aba = soft([(-1.75, 3.0), (-1.75, 1.35), (1.75, 1.35), (1.75, 3.0)], [0, .75, .75, 0], 3)
    chapa(k.at((0, 0, zf)), "Couro2", COURO2, aba, .02, .24, .1)
    costura(k.at((0, 0, zf)), [(-1.52, 2.8), (-1.52, 1.95), (-1.2, 1.6), (1.2, 1.6), (1.52, 1.95), (1.52, 2.8)], .26, .2, .255)
    b = k.at((0, 1.98, zf + .24))
    roda(b.at(rot=(90, 0, 0)), "Ouro", OURO, [(.42, 0), (.42, .08), (.34, .14)], 12, outra=("Ouro2", OURO2))
    b.decal("Ouro", OURO, oval(.34, .34, 12), z=.14)
    b.decal("Tinta", TINTA, [(x * .34, y * .34) for x, y in MASCARA], z=.16)
    for s in (-1, 1):
        b.decal("Creme", CREME, oval(.06, .06, 6, s * .125, .045), z=.18)  # do creme do cartão: tão pequenos, não pedem o branco só para eles
    # o bolso dos cartões, do lado direito, e a costura do esquerdo
    q = k.at((3.05, 0, zf + .06))
    for i, (cor, y, g) in enumerate(((("Vermelho", VERM), 2.42, 3), (("Creme", CREME), 2.16, -2), (("Nota", NOTA), 1.92, 2))):
        q.at((0, y, .05 + .035 * i), (0, 0, g)).decal(*cor, soft(rect(1.9, .9), .16, 1), z=0)
    q.at((-.45, 2.2, .1), (0, 0, -2)).decal("Porco2", PORCO2, oval(.17, .19, 7), z=0)  # a foto do porquinho no cartão
    chapa(q, "Couro2", COURO2, soft([(-1.25, .75), (1.25, .75), (1.25, 1.95), (-1.25, 1.95)], [.3, .3, 0, 0], 2), .02, .2, .06)
    costura(q, [(-1.08, 1.8), (-1.08, .94), (1.08, .94), (1.08, 1.8)], .26, .2, .21)
    costura(k.at((0, 0, zf + .09)), [(-4.0, .98), (-2.15, .98)], .3, .26, 0)
    costura(k.at((0, 0, zf + .06)), [(-4.0, 2.42), (-2.15, 2.42)], .3, .26, 0)
    guiche(k.at((-3.15, 3.2, .1)))
    banqueiro(k.at((3.9, 3.2, -.35)))
    # as notas saindo da carteira e a pilha de moedas do troco
    for i, (g, d) in enumerate(((-14, 0), (2, .14), (15, .28))):
        n = k.at((2.5 + .28 * i, 3.62, -1.0 + d), (-8, 0, g))
        nota(n, "Nota", NOTA, 1.0, 1.5, 0, ("Verde", VERDE), dupla=True)
    for i in range(3):
        moeda(k.at((2.35 + (.05, -.05, .03)[i], 3.2 + .17 * i, .75), (0, 0, (1, -2, 2)[i])), None, .42, .17, 10, miolo=i == 2)
    return nk.pronto(m)


def guiche(k):
    """O guichê: o arco dourado, o vidro com a boca de passar dinheiro e o ralo de falar."""
    a, alto = 1.29, 2.25
    arco = [(-a, 0), (-a, alto)] + [(-a * math.cos(math.radians(g)), alto + .95 * math.sin(math.radians(g))) for g in (30, 60, 90, 120, 150)] + [(a, alto), (a, 0)]
    k.tube("Ouro", OURO, [(x, y, 0) for x, y in arco], [.17, .13] + [.13] * 5 + [.13, .17], seg=5, caps=0)
    for x in (-a, a):
        roda(k.at((x, 0, 0)), "Ouro2", OURO2, [(.34, 0), (.34, .12), (.2, .26)], 7)
    boca = [(.62 * math.cos(math.radians(g)), .06 + .52 * math.sin(math.radians(g))) for g in (180, 140, 90, 40, 0)]
    vidro = [(-a, .06)] + boca + [(a, .06)] + [(a, alto)] + [(x, y) for x, y in arco[2:7]][::-1] + [(-a, alto)]
    k.faces("Vidro", VIDRO, [[(x, y, .03) for x, y in vidro], [(x, y, -.03) for x, y in vidro][::-1]], GLASS)
    k.wire("Ouro", OURO, [(x, y, 0) for x, y in boca], .06, seg=4)
    f = k.at((0, 1.72, 0), (90, 0, 0))
    roda(f, "Ouro", OURO, [(.4, -.05), (.4, .07), (.3, .1)], 14)
    for g in range(5):
        t = 2 * math.pi * g / 5
        k.decal("Tinta", TINTA, oval(.045, .045, 5, .17 * math.cos(t), 1.72 + .17 * math.sin(t)), z=.05)
    k.box("Ouro2", OURO2, (1.5, .07, .8), pos=(0, .035, .36), r=.03)


def banqueiro(k):
    """A luminária verde de banqueiro: a cúpula é de vidro e a lâmpada aparece dentro."""
    roda(k, "Ouro", OURO, [(.52, 0), (.5, .1), (.16, .2), (.1, .5)], 10)
    k.tube("Ouro", OURO, [(0, .45, 0), (0, 1.32, 0), (0, 1.66, .16)], [.08, .07, .07], seg=5, caps=0)
    a, r = .86, .48
    verde = rgb(178, 240, 198)  # claro: escuro, o vidro sumia na frente da parede verde
    p = [(r * math.cos(math.radians(g)), r * math.sin(math.radians(g))) for g in (-12, 25, 62, 99, 136, 192)]
    q = k.at((0, 1.42, .2))
    q.faces("Globo", verde, [[(-a, y0, z0), (a, y0, z0), (a, y1, z1), (-a, y1, z1)] for (z0, y0), (z1, y1) in zip(p, p[1:])], GLASS)
    for s in (-1, 1):
        q.faces("Globo", verde, [[(s * a, y, z) for z, y in p][::-s]], GLASS)
    for z0, y0, z1, y1 in ((*p[0], p[0][0] * .985, p[0][1] - .07), (p[2][0], p[2][1] - .02, p[2][0] - .05, p[2][1] + .035)):
        q.faces("Ouro", OURO, [[(-a - .02, y1, z1 + .02), (a + .02, y1, z1 + .02), (a + .02, y0, z0 + .02), (-a - .02, y0, z0 + .02)][:: 1 if y1 < y0 else -1]])
    for s in (-1, 1):  # o arco dourado de cada ponta: sem ele a cúpula some, que o vidro é quase todo transparente
        x0, x1 = sorted((s * (a - .07), s * (a + .03)))
        arco = [(z * 1.04, y * 1.04) for z, y in p]
        q.faces("Ouro", OURO, [[(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)] for (z0, y0), (z1, y1) in zip(arco, arco[1:])])
    q.tube("Lampada", nk.LAMPADA, [(-.5, .04, .02), (.5, .04, .02)], .13, seg=6, mat=NEON)
    for s in (-1, 1):
        roda(q.at((s * a, .02, 0), (0, 0, -90 * s)), "Ouro", OURO, [(.15, -.02), (.12, .08), (0, .12)], 6)
    k.wire("Ouro2", OURO2, [(.42, 1.36, .5), (.42, .98, .5)], .025, seg=3)


# ------------------------------------------------------------------------------------------------- a moeda que gira
def coroa(k, r, z, so, d):
    """O outro lado da moeda: a coroa, que é uma senhora de coque, óculos e batom, também de máscara."""
    cinza = rgb(206, 206, 214)
    k.decal(so, cinza, oval(.72 * r, .62 * r, 12, 0, .12 * r), z=z + d)
    k.decal(so, cinza, oval(.27 * r, .24 * r, 9, 0, .76 * r), z=z + 1.5 * d)
    k.decal(so, OURO, oval(.52 * r, .54 * r, 12, 0, -.06 * r), z=z + 2 * d)
    k.decal(so, cinza, [(x * r, y * r) for x, y in ((-.54, .1), (-.36, .34), (0, .3), (.36, .34), (.54, .1), (.42, .54), (0, .64), (-.42, .54))], z=z + 3 * d)
    k.decal(so, TINTA, [(x * r * .74, y * r * .74 - .06 * r) for x, y in MASCARA], z=z + 3.5 * d)
    for s in (-1, 1):
        k.decal(so, OLHO, oval(.13 * r, .13 * r, 8, s * .26 * r, .03 * r), z=z + 4.5 * d)
        k.decal(so, TINTA, oval(.06 * r, .07 * r, 6, s * .24 * r, .02 * r), z=z + 5.5 * d)
        k.decal(so, VERM, oval(.07 * r, .1 * r, 6, s * .56 * r, -.2 * r), z=z + 3 * d)  # os brincos
    k.decal(so, VERM, [(x * r, y * r) for x, y in ((-.17, -.32), (-.06, -.27), (0, -.29), (.06, -.27), (.17, -.32), (.07, -.41), (-.07, -.41))], z=z + 3 * d)


def vivo():
    m = nk.dentro("Vivo", LOJA, view=(-.3, .1, -1))
    m.spin("Moeda", (0, 8.8, 25.2), (0, 1, 0))
    k = nk.Kit(m).at((0, 8.8, 25.2), (0, 180, 0))
    so, r, t = "Moeda", 1.58, .4  # dando a volta, a beirada passa rente ao sol pintado atrás (26,84) sem entrar nele
    q = k.at((0, 0, -t / 2), (90, 0, 0))
    n = 24
    roda(q, so, OURO, [(r * .82, .06), (r * .86, 0), (r * .95, 0), (r, .08)], n)
    roda(q, so, OURO, [(r, .08), (r, t - .08)], n, outra=(so, OURO2))
    roda(q, so, OURO, [(r, t - .08), (r * .95, t), (r * .86, t), (r * .82, t - .06)], n)
    z = t / 2 - .06
    for v, f in ((k, lambda c: rosto(c, r * .9, z, so, 14, .018)), (k.at(rot=(0, 180, 0)), lambda c: coroa(c, r * .9, z, so, .018))):
        v.decal(so, OURO2, oval(r * .82, r * .82, n), z=z)
        f(v)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os móveis
def gordo(a, b, cy, n=20, e=4.4):
    """O contorno de um quadrado que comeu demais: os lados estufam e os cantos são moles."""
    pot = lambda v: math.copysign(abs(v) ** (2 / e), v)  # noqa: E731
    return [(a * pot(math.cos(2 * math.pi * (i + .5) / n)), cy + b * pot(math.sin(2 * math.pi * (i + .5) / n))) for i in range(n)]


def cofre():
    """O cofre que comeu demais: a boca aberta e o dinheiro voltando até o chão; os olhos de ressaca e, no nariz, o segredo."""
    m = nk.movel("CofreMoedas", LOJA)
    F = rua(m)
    aco, aco2 = rgb(98, 134, 146), rgb(66, 94, 106)
    z = 1.05
    chapa(F, "Aco", aco, gordo(3.38, 3.36, 3.92), -1.95, z, .34)
    for s in (-1, 1):
        roda(F.at((s * 2.2, 0, .1)), "Ouro2", OURO2, [(.74, 0), (.76, .3), (.5, .8)], 5, a0=-15, a1=195)
    # a boca: o beiço de ouro, o escuro, a língua e os dentes de cima
    boca = nk.ccw(soft(rect(4.7, 2.4, 0, 2.15), .85, 2))
    den = encolhe(boca, .27)
    n = len(boca)
    F.faces("Ouro", OURO, [[(*boca[i], z + .02), (*boca[(i + 1) % n], z + .02), (*den[(i + 1) % n], z + .26), (*den[i], z + .26)] for i in range(n)])
    F.decal("Tinta", TINTA, encolhe(boca, .1), z=z + .06)  # o escuro entra por baixo do beiço: de lado não sobra fresta azul
    F.decal("Vermelho", VERM, [(1.5 * math.cos(math.pi * i / 6), 1.26 + .95 * math.sin(math.pi * i / 6)) for i in range(7)], z=z + .09)
    for i in range(4):
        x = -1.38 + .92 * i
        F.decal("Creme", CREME, [(x - .37, 3.12), (x - .3, 2.72 + .05 * (i % 2)), (x - .1, 2.62), (x + .1, 2.62), (x + .3, 2.7), (x + .37, 3.12)], z=z + .12)
    # os olhos, de pálpebra caída
    for s in (-1, 1):
        o = F.at((s * 1.4, 5.3, z), (0, 0, -s * 4))
        o.dome("Olho", OLHO, .92, .34, rot=(90, 0, 0), seg=11, rings=2)
        o.decal("Tinta", TINTA, oval(.4, .44, 9, -s * .14, -.32), z=.36)
        o.decal("Olho", OLHO, oval(.13, .13, 5, -s * .14 - .13, -.16), z=.385)
        roda(o.at(rot=(90, 0, 0)), "Aco2", aco2, [(1.02, 0), (.95, .32), (0, .52)], 7, a0=180, a1=360)
    # o segredo do cofre é o nariz
    v = F.at((0, 4.22, z), (90, 0, 0))
    roda(v, "Ouro", OURO, [(.66, 0), (.6, .24)], 12, outra=("Ouro2", OURO2))
    v.flat("Ouro2", OURO2, oval(.6, .6, 12), y=.24)
    roda(v, "Ouro", OURO, [(.34, .22), (.3, .5), (0, .62)], 8)
    F.wire("Ouro", OURO, [(-1.3, 7.0, -.4), (-1.12, 7.6, -.4), (-.6, 7.8, -.4), (.6, 7.8, -.4), (1.12, 7.6, -.4), (1.3, 7.0, -.4)], .17, seg=5)
    # as moedas que saíram, em cascata até o chão
    for x, y, w, gx, gz in ((-1.15, 1.3, z + .22, 26, -8), (.15, 1.38, z + .2, 30, 6), (1.3, 1.3, z + .2, 24, 10), (-.6, .82, z + .42, 36, 4), (.8, .78, z + .44, 32, -10),
                            (-1.75, .1, z + .36, 6, 8), (1.9, .08, z + .34, 4, -9), (0, .28, z + .4, 22, 0)):
        moedinha(F.at((x, y, w), (gx, 0, gz)), None, .54, .17, 10, meia=True)
    return nk.pronto(m)


def maquina():
    """A máquina de bolinhas que vende moeda: o pé vermelho, o globo de vidro cheio e a moedinha que ficou presa, pedindo para sair."""
    m = nk.movel("MaquinaMoedas", LOJA)
    F = rua(m)
    ch = dict(seg=11, a0=-42, a1=222, sz=.8)  # o lado da parede fica aberto: ninguém passa ali
    roda(F, "Vermelho", VERM, [(2.0, 0), (2.06, .32), (1.44, 1.15), (1.36, 2.85), (1.9, 3.5)], **ch)
    roda(F, "Ouro", OURO, [(1.9, 3.46), (2.08, 3.72), (1.7, 4.0)], **ch)
    roda(F, "Vidro", VIDRO, [(1.7, 3.95), (2.34, 4.66), (2.46, 5.6), (2.08, 6.66), (1.36, 7.36)], mat=GLASS, **ch)
    roda(F, "Ouro", OURO, [(1.5, 7.3), (1.5, 7.62)], **ch)
    roda(F, "Vermelho", VERM, [(1.46, 7.6), (1.1, 8.04), (0, 8.26)], **ch)
    roda(F, "Ouro", OURO, [(.2, 8.18), (.28, 8.34), (0, 8.5)], 5)
    # o monte de moedas lá dentro, que enche o fundo do globo
    roda(F, "Ouro2", OURO2, [(1.62, 3.98), (2.24, 4.64), (0, 5.16)], 9, a0=-20, a1=200, sz=.8)
    rng = random.Random(9)
    for i in range(7):
        t = math.pi * (.05 + .9 * i / 6)
        e = 1.62 + .16 * (i % 2)
        moedinha(F.at((e * math.cos(t), 4.62 + .34 * (i % 2), e * .76 * math.sin(t)), (rng.uniform(30, 60), 90 - math.degrees(t), rng.uniform(-14, 14))), None, .48, .16, 9, meia=True)
    c = F.at((.05, 5.84, 1.02), (-4, 0, 9))
    r = .9
    roda(c.at((0, 0, -.12), (90, 0, 0)), "Ouro2", OURO2, [(r, 0), (r, .24)], 12)
    c.decal("Ouro", OURO, oval(r, r, 12), z=.12)
    c.decal("Ouro2", OURO2, oval(.8 * r, .8 * r, 11), z=.145)
    rosto(c, .86, .145, n=7, d=.02, olha=(0, .02), rosca=False)
    for s in (-1, 1):  # as mãos espalmadas no vidro
        c.decal("Ouro", OURO, oval(.2, .24, 6, s * 1.02, .34), z=.5)
    # a placa da manivela, a fresta, a saída e a moeda que caiu
    p = F.at((0, 2.12, 1.1))
    chapa(p, "Ouro", OURO, soft(rect(1.8, 1.6), .4, 1), -.2, .1)
    p.decal("Tinta", TINTA, oval(.46, .46, 10, 0, -.06), z=.125)
    chapa(p.at((0, -.06, .1), (0, 0, 28)), "Creme", CREME, rect(.8, .22), 0, .24)
    p.decal("Tinta", TINTA, rect(.6, .1, 0, .58), z=.125)
    p = F.at((0, .74, 1.52), (-26, 0, 0))
    p.decal("Tinta", TINTA, soft([(-.62, -.34), (.62, -.34), (.5, .4), (-.5, .4)], .16, 1), z=.05)
    moedinha(F.at((.04, .5, 1.62), (30, 10, 0)), None, .4, .13, 8, meia=True)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os itens
def cofrinho():
    """Comum: o porquinho mascarado, redondo como um ovo, com a moeda entalada na fresta e o curativo de quem já levou martelada."""
    m = nk.item("Cofrinho", LOJA)
    F = rua(m).at((0, -.1, -.06))
    so, meio = "Item", (0, 1.32, 0)
    corpo = Casca(F, 1.0, .92, 1.14, pos=meio)
    lat = [math.radians(-64 + 154 * i / 6) for i in range(7)]  # sem a tampa de baixo, que fica entre as pernas
    roda(F.at(meio), so, PORCO, [(max(0, math.cos(t)) if i < 6 else 0, .92 * math.sin(t)) for i, t in enumerate(lat)], 12, sz=1.14)
    for x, z in ((-.46, .5), (.46, .5), (-.44, -.54), (.44, -.54)):
        q = F.at((x, .1, z), (0, 0 if z > 0 else 180, 0))
        roda(q, so, PORCO, [(.3, 0), (.24, .8)], 5, a0=126, a1=486)
        q.faces(so, PORCO2, [[(-.12, 0, .25), (.12, 0, .25), (0, .24, .24)]])  # o casco
    # o focinho, as orelhas (uma caída) e o rabinho
    f = F.at((0, 1.2, 1.0), (90, 0, 0))
    roda(f, so, PORCO2, [(.37, 0), (.35, .26)], 9, sz=.82)
    f.flat(so, PORCO2, oval(.35, .35 * .82, 9), y=.26)
    for s in (-1, 1):
        F.decal(so, TINTA, oval(.06, .1, 5, s * .13, 1.2), z=1.285)
        o = F.at((s * .52, 2.0, .42), (8, s * 14, -s * (16 if s < 0 else 34)))
        for d, z in ((1, 0), (-1, -.03)):
            o.faces(so, PORCO, [[(-.24, -.16, z), (.24, -.16, z), (.2, .22, .03 + z), (0, .46, .1 + z), (-.2, .22, .03 + z)][::d]])
        o.faces(so, PORCO2, [[(-.14, -.06, .02), (.14, -.06, .02), (0, .32, .1)]])
    F.wire(so, PORCO2, [(-.06, 1.22, -1.04), (.13, 1.36, -1.2), (.05, 1.57, -1.24), (-.16, 1.55, -1.26), (-.17, 1.37, -1.28), (-.03, 1.4, -1.3)], [.085, .08, .075, .07, .055, .02], seg=3)  # o caracol
    corpo.mascara(TINTA, 25, 15, 84, so, 1.03, n=8, no=False)
    for pts in ([(-.06, .1), (.02, -.09), (.5, .16), (.46, .42)], [(-.06, .05), (.0, -.13), (.33, -.44), (.52, -.24)]):  # as duas pontas do nó
        n = F.at((.93, 1.7, .1), (0, 24, 0))
        n.decal(so, TINTA, pts, z=.02)
        n.at((0, 0, -.02), (0, 180, 0)).decal(so, TINTA, [(-x, y) for x, y in pts], z=0)
    for s in (-1, 1):  # (o Casca.olhos põe a pupila noutra peça, e aqui tudo tem de girar junto)
        corpo.disco(so, OLHO, s * 23, 26, .2, .22, 1.055, 8)
        corpo.disco(so, TINTA, s * 23 + .8, 24.9, .11, .123, 1.067, 7)
    # a fresta, que acompanha a curva das costas, e a moeda entalada (só a parte de fora)
    alto = lambda z: 1.32 + .94 * math.sqrt(1 - .012 - (z / 1.14) ** 2)  # noqa: E731
    zs = (-.74, -.43, -.12, .19, .5)
    F.faces(so, TINTA, [[(-.11, alto(b), b), (.11, alto(b), b), (.11, alto(a), a), (-.11, alto(a), a)] for a, b in zip(zs, zs[1:])])
    c = F.at((0, 2.36, -.12), (0, 90, 0))
    roda(c.at((0, 0, -.07), (90, 0, 0)), so, OURO2, [(.46, 0), (.46, .14)], 7, a0=150, a1=390)
    for g in (0, 180):
        c.at(rot=(0, g, 0)).decal(so, OURO, arco(.46, -30, 210, 7), z=.07)
    # o curativo em cruz, na barriga, embaixo do nó
    for a, folga in ((11, 1.045), (-11, 1.06)):
        corpo.fita(so, CREME, [57, 87], lambda g, a=a: a * (g - 72) / 15 - 13, lambda g, a=a: a * (g - 72) / 15 - 3, folga)
    return nk.pronto(m)


def barra():
    """Raro: duas barras; alguém mordeu a de cima para ver se era de verdade. Ela não gostou, e o dente ficou lá."""
    m = nk.item("BarraOuro", LOJA)
    F = rua(m)
    so = "Item"

    def contorno(comp, alto, mordida=False):
        a, b = comp / 2, comp / 2 - .2
        if not mordida:
            return soft([(-a, 0), (a, 0), (b, alto), (-b, alto)], .15, 1)
        pts = soft([(-b, alto), (-a, 0), (a - .02, 0), (a - .1, alto * .3)], [.15, .15, .12, 0], 1)
        for cx, cy, r, g0, g1 in ((a - .02, alto * .56, .21, -80, -178), (a - .34, alto * .8, .22, -60, -170), (a - .72, alto * 1.02, .22, -50, -170)):  # três dentadas
            pts += [q for q in ((cx + r * math.cos(math.radians(g0 + (g1 - g0) * i / 3)), cy + r * math.sin(math.radians(g0 + (g1 - g0) * i / 3))) for i in range(4)) if q[1] < alto - .02]
        return pts + [(a - .72 - .24, alto)]
    q = F.at((0, 0, 0), (0, 24, 0))
    q.slab(so, OURO, contorno(2.9, 1.04), 1.32, r=.12, mat=METAL)
    for g in (0, 180):
        v = q.at((0, .52, 0), (0, g, 0))
        v.decal(so, OURO2, soft(rect(1.9, .56), .2, 1), z=.675)
        v.decal(so, OURO, [(a * .5, b * .5 - .02) for a, b in ((-.76, .3), (-.66, -.08), (-.3, -.2), (0, .0), (.3, -.2), (.66, -.08), (.76, .3), (0, .24))], z=.695)  # o carimbo
    p = F.at((-.08, 1.02, .02), (0, -28, 13))
    p.slab(so, OURO, contorno(2.7, 1.08, True), 1.24, r=.1, mat=METAL)
    for g, lado in ((0, 1), (180, -1)):  # a cara da casa nos dois lados, olhando para a mordida
        v = p.at((-.36, .53, 0), (0, g, 0))
        v.decal(so, OURO2, soft(rect(1.6, .84), .3, 1), z=.635)
        v.decal(so, TINTA, [(x * .92, y * .92 + .02) for x, y in MASCARA], z=.655)
        for s in (-1, 1):
            v.decal(so, OLHO, oval(.17, .18, 8, s * .34, .15), z=.675)
            v.decal(so, TINTA, oval(.075, .08, 6, s * .34 + lado * .07, .17), z=.695)
        v.decal(so, TINTA, oval(.1, .085, 6, lado * .06, -.22), z=.655)
    # o dente que ficou
    t = p.at((.98, .66, .1), (0, 24, -30))
    chapa(t, so, OLHO, [(-.17, .12), (-.11, -.2), (-.03, -.02), (.03, -.02), (.11, -.2), (.17, .12), (.1, .24), (-.1, .24)], -.09, .09)
    t.faces(so, OLHO, [[(-.17, .12, -.09), (-.11, -.2, -.09), (-.03, -.02, -.09), (.03, -.02, -.09), (.11, -.2, -.09), (.17, .12, -.09), (.1, .24, -.09), (-.1, .24, -.09)][::-1]])
    return nk.pronto(m)


def gigante():
    """Épico: a Moeda Forte em pessoa; de um lado o muque, do outro a tatuagem de coração nas costas."""
    m = nk.item("MoedaGigante", LOJA)
    F = rua(m)
    so, r, t = "Item", .98, .46
    q = F.at((0, 1.38, 0))
    b = q.at((0, 0, -t / 2), (90, 0, 0))
    roda(b, so, OURO, [(r, 0), (r, t - .09)], 14, outra=(so, OURO2))
    roda(b, so, OURO, [(r, t - .09), (r - .09, t)], 14)
    q.decal(so, OURO, oval(r - .09, r - .09, 14), z=t / 2)
    z = t / 2 + .02
    q.decal(so, OURO2, oval(r * .8, r * .8, 13), z=z)
    rosto(q, r, z, so, 7, .016)
    v = q.at(rot=(0, 180, 0))
    v.decal(so, OURO, oval(r, r, 14), z=t / 2)
    v.decal(so, VERM, [(x * .5, y * .5 + .05) for x, y in ((0, -.62), (.6, .02), (.62, .4), (.34, .58), (0, .34), (-.34, .58), (-.62, .4), (-.6, .02))], z=z + .02)
    for s in (-1, 1):
        muque(q, so, r, s, 5, False, .22)
    pernas(q, so, r, -.94 * r, .4, 5)
    nk.faisca(F, so, rgb(255, 244, 190), (.98, 2.42, .45), .26)
    return nk.pronto(m)


def moveis():
    return [cofre(), maquina()]


def itens():
    return [cofrinho(), barra(), gigante()]


def build():
    return [telhado(), fachada(), sala(), mesao(), vivo(), *moveis(), *itens()]


if __name__ == "__main__":
    lp.run(build)
