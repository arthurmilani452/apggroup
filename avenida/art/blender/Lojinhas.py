"""As cinco lojinhas novas por fora: o telhado-marco e a fachada da Padaria (Bairro), da Sorveteria (Praia), da Brinquedos (Deserto),
do Arcade (Cidade Neon) e da Relojoaria (Bairro Nobre). Cada uma se reconhece de longe só pela silhueta do telhado: o pão com chaminé, a
casquinha de três bolas, o robô de corda acenando, o controle deitado para trás e o relógio redondo.

Telhado<Loja>  a Pivot no meio da base; fica em cima do telhado reto do prédio (y = 13), então a base é aberta por baixo.
Fachada<Loja>  a moldura da frente de um prédio de 36 x 13, a Pivot no meio da parede da frente, no chão: a porta livre de 10 x 10, as duas
               vitrines de vidro (Vidro_..._Glass: a âncora deixa transparente com Alpha_Vidro), o toldo redondo e o nome em letras 3D
               (rótulo Letra, sozinho numa peça: a âncora pode acender de noite com NightGlow = "Letra").

Peças que se mexem (rótulos próprios, com o ponto e o eixo em spin_axes no models.json):
  TelhadoBrinquedos   Aceno (o braço levantado, para o Sway) e Corda (a chave na cabeça, para o Spin);
  TelhadoRelojoaria   Ponteiro (horas) e PonteiroMin (minutos), desenhados nas 12 como os da TorreRelogio (para o Clock).

As formas e as medidas que elas dividem ficam no LojinhasKit.py. Rodar: python3 avenida/art/blender/build_all.py Lojinhas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
import LojinhasKit as k  # noqa: E402
from LojinhasKit import C, METAL, NEON, arco, em  # noqa: E402

TELHADO_TRIS, FACHADA_TRIS = 1500, 2500
VISTA = (-.55, .25, -1)  # a prévia: da rua, um pouco de lado
BRANCO, TINTA = C("FFFDF5"), C("23253A")
OURO = C("FFC23A")
# as cores de cada loja saem das do bairro (arte-3d.md, seção 4)
CORAL, CREME, AZUL = C("E8674F"), C("F2E3C6"), C("0F5B66")  # Vila Sol
CROSTA, MIOLO, MADEIRA = C("D9893B"), C("FFDDA1"), C("A8713F")
ROSA, TURQUESA, NATA = C("FF6F61"), C("2EC4B6"), C("FFF4E6")  # Porto Coral
CASQUINHA, CASQUINHA2, CHOCOLATE, CEREJA, BAUNILHA = C("F0B460"), C("CF8A3C"), C("6B3A23"), C("E0263C"), C("FFE39A")
CEU, LATA = C("6FA8D6"), C("C9D3E2")  # Serra Dourada
VERMELHO, AMARELO, AZULAO, VERDE = C("E8453C"), C("FFC928"), C("2F7DD1"), C("4DB65A")
NOITE, PINK, CIANO, ROXO = C("141A40"), C("FF3EA5"), C("23E5E0"), C("4B3BA8")  # Distrito Neon
PEDRA, LATAO, MUSGO, PEDRA2, COBRE = C("2B2F45"), C("D9AC48"), C("5F7D5A"), C("474D6B"), C("C46F3E")  # Altos da Lua


def telhado(nome, **kw):
    kw.setdefault("sharp", lp.ORGANIC_ANGLE)
    return lp.Model("Telhado" + nome, limit=TELHADO_TRIS, view=VISTA, **kw)


def fachada(nome):
    return lp.Model("Fachada" + nome, limit=FACHADA_TRIS, view=(-.45, .2, -1), sharp=lp.math.radians(46))


# ------------------------------------------------------------------------------------------------- Padaria
def pao(m, meia=6.7, fundo=3.75, alto=4.7, y0=.35, cortes=(-3.6, -.2, 3.2), n=15, voltas=9, crosta="Pao", corte="Corte"):
    """O pão francês gigante deitado em u, de fundo aberto (encosta na tábua): gordo no meio, de pontas redondas, com um gominho entre
    cada corte; os cortes são lascas claras na diagonal, coladas na casca."""
    a0, a1 = -32, 212

    def tam(t):
        r = max(1 - abs(t) ** 2.5, 0) ** .5
        gomo = 1 + .035 * math.cos((t * meia - cortes[0]) / (cortes[1] - cortes[0]) * 2 * math.pi + math.pi)
        return r * gomo

    def ponto(u, ang, folga=0.0):
        r = tam(u / meia)
        c = alto * .37
        a = math.radians(ang)
        v = (c + (alto - c) * math.sin(a)) if math.sin(a) > 0 else c * (1 + math.sin(a) / math.sin(math.radians(-a0)))
        n = 1 + folga / 3
        return (u, y0 + max(v * (.25 + .75 * r) * n, 0), fundo * r * math.cos(a) * n)

    us = [meia * math.sin(math.pi / 2 * (-1 + 2 * i / n)) * .996 for i in range(n + 1)]
    linhas = [[ponto(u, a1 + (a0 - a1) * i / voltas) for i in range(voltas + 1)] for u in us]
    k.junta(m, crosta, CROSTA, k.shape_grade, k.FRENTE, linhas=linhas, tampa0=False, tampa1=False)
    for c in cortes:
        fita = []
        for i in range(8):
            s = i / 7
            larg = .92 * math.sin(math.pi * min(max(s, .02), .98)) ** .6
            ang, u = -4 + 132 * s, c + 1.35 - 2.7 * s
            fita.append([ponto(u - larg, ang, .02), ponto(u, ang, .26), ponto(u + larg, ang, .02)])
        k.junta(m, corte, MIOLO, k.shape_grade, k.FRENTE, linhas=fita)


def telhado_padaria():
    m = telhado("Padaria")
    # a tábua de pão
    m.add("Tabua", MADEIRA, k.shape_almofada, k.FRENTE @ lp.place((0, 0, 0), (-90, 0, 0)), contorno=arco(0, 0, 7, 0, 360, 22, 4), w0=0, w1=.55, borda=.2, passos=1, costas=False)
    pao(m)
    # a chaminé de azulejo, encravada no pão, e a fumacinha
    k.torno(m, "Chamine", AZUL, [(.95, 3.6), (.95, 5.6), (1.25, 5.7), (1.25, 6.15), (.8, 6.15), (.8, 5.9), (0, 5.9)], (3.4, 0, -.6), seg=12)
    k.torno(m, "Friso", CORAL, [(1.02, 5.05), (1.02, 5.35)], (3.4, 0, -.6), seg=12)
    for r, u, v, w in ((.8, 3.5, 6.5, -.55), (.62, 4.25, 7.0, -.4), (.5, 3.75, 7.5, -.7)):
        m.add("Fumaca", BRANCO, lp.shape_blob, None, radius=r, subdivisions=2, scale=(1.1, 1, 1), where=em((u, v, w)))
    m.pivot()
    return m


def fachada_padaria():
    m = fachada("Padaria")
    k.parede(m, CREME, rodape=AZUL)
    for s in (-1, 1):  # azulejo: meias-luas claras no rodapé
        for i in range(4):
            k.placa(m, "Azulejo", CREME, arco(0, 0, 1.08, 0, 180, 6), k.FUNDO + .1, k.FUNDO + .25, pos=(s * (7.6 + 2.5 * i), .65))
        # as colunas são rolos de massa em pé
        k.torno(m, "Rolo", MADEIRA, [(.34, 0), (.42, .5), (.3, 1.4)], (s * 17.3, 0, .75), seg=8)
        k.torno(m, "Rolo2", CROSTA, [(.42, 1.3), (.66, 1.6), (.66, 8.8), (.42, 9.1)], (s * 17.3, 0, .75), seg=8)
        k.torno(m, "Rolo", MADEIRA, [(.3, 9.0), (.42, 9.9), (.34, 10.4)], (s * 17.3, 0, .75), seg=8)
    k.vitrine(m, CORAL, canto=1.7, passos=3, peitoril=MADEIRA)
    k.portal(m, AZUL, base=CORAL)
    k.cornija(m, AZUL)
    k.toldo(m, [CORAL, BRANCO], 15, franja=lambda i, meia: k.meia_lua(meia, .68, 6))
    k.letreiro(m, "PÃO & PROSA", AZUL, OURO, contorno=k.contorno_placa(1.28, 4), alt=1.42, cor=BRANCO, pos=(0, -.13))
    for s in (-1, 1):  # um ramo de trigo de cada lado do nome
        for i in range(4):
            for e in ((-1, 1) if i else (0,)):
                k.placa(m, "Trigo", OURO, [(0, -.42), (.2, 0), (0, .42), (-.2, 0)], k.TOLDO_W - .4, k.TOLDO_W - .18, borda=0,
                        pos=(s * 10.2 - (i - .3) * .42 * s + (0 if e else s * .55), k.PLACA_V + e * .33), giro=90 + s * e * 38)
        k.caixa(m, "Trigo", OURO, *sorted((s * 8.75, s * 10.4)), k.PLACA_V - .05, k.PLACA_V + .05, k.TOLDO_W - .4, k.TOLDO_W - .24)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- Sorveteria
def calota(m, nome, cor, r, y, u=0, w=0, ondas=5, seg=20, alto=42, queda=26):
    """A calda por cima de uma bola: uma calota de beirada escorrida, em `ondas` pingos."""
    linhas = []
    for t, fora in ((0, .95), (0, 1.0), (.5, 1.0), (1, 1.0)):
        linha = []
        for i in range(seg):
            g = 2 * math.pi * i / seg
            baixo = alto - queda * max(math.cos(ondas * g), -.35)
            a = math.radians(baixo + (74 - baixo) * t)
            linha.append((u + fora * r * math.cos(a) * math.cos(g), y + r * fora * math.sin(a), w - fora * r * math.cos(a) * math.sin(g)))
        linhas.append(linha)
    k.junta(m, nome, cor, k.shape_grade, k.FRENTE, linhas=linhas, fechada=True, tampa1=True)


def bola_sorvete(m, nome, cor, r, y, ondas=6, seg=18, saia=1.07, u=0, w=0, desce=.46, queda=.1):
    """Uma bola de sorvete com a saia derretida: a de baixo sai para fora em ondas."""
    def anel(raio, alt, onda=0.0):
        return [(u + raio * (1 + onda * .25 * math.cos(ondas * 2 * math.pi * i / seg)) * math.cos(2 * math.pi * i / seg),
                 y + alt - r * onda * (1 + math.cos(ondas * 2 * math.pi * i / seg)) / 2,
                 w - raio * (1 + onda * .25 * math.cos(ondas * 2 * math.pi * i / seg)) * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    linhas = [anel(r * .8, -r * (desce + .16)), anel(r * saia, -r * desce, queda), anel(r * .97, -r * .2)]
    linhas += [anel(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in (12, 38, 64)]
    k.junta(m, nome, cor, k.shape_grade, k.FRENTE, linhas=linhas, fechada=True, tampa1=True)


def shape_casquinha(bm, r0, r1, y0, y1, gomos, filas, parte, fundura=.0):
    """A casquinha xadrez: uma malha de losangos em volta do cone; parte 0 = a metade de cima de cada losango, 1 = a de baixo."""
    def p(fila, meio):
        t = fila / filas
        r = r0 + (r1 - r0) * t
        a = math.pi * meio / gomos
        return (r * math.cos(a), y0 + (y1 - y0) * t, -r * math.sin(a))

    vs = {}

    def v(fila, meio):
        chave = (fila, meio % (2 * gomos))
        if chave not in vs:
            vs[chave] = bm.verts.new(p(*chave))
        return vs[chave]

    for f in range(filas):
        for g in range(gomos):
            a = 2 * g + f % 2
            if parte == 1:
                bm.faces.new((v(f, a), v(f + 1, a + 1), v(f + 1, a - 1)))
            else:
                bm.faces.new((v(f, a), v(f, a + 2), v(f + 1, a + 1)))


def telhado_sorveteria():
    m = telhado("Sorveteria")
    # o suporte redondo, a casquinha xadrez e a beirada dela
    k.torno(m, "Suporte", ROSA, [(3.4, 0), (3.4, .5), (2.7, .9), (1.6, 1.15), (1.35, 1.75)], seg=18)
    for parte, cor, nome in ((0, CASQUINHA, "Casca"), (1, CASQUINHA2, "Casca2")):
        k.junta(m, nome, cor, shape_casquinha, k.FRENTE, r0=.75, r1=2.95, y0=.9, y1=7.6, gomos=11, filas=6, parte=parte)
    k.torno(m, "Casca", CASQUINHA, [(2.75, 6.95), (3.25, 7.2), (3.25, 7.9), (2.9, 8.05)], seg=18)
    # as três bolas: duas embaixo, uma em cima, com a calda, a cereja e o canudo de biscoito
    bola_sorvete(m, "Suporte", ROSA, 2.1, 9.25, ondas=5, seg=16, u=-1.72)
    bola_sorvete(m, "Menta", TURQUESA, 2.1, 9.25, ondas=5, seg=16, u=1.72)
    bola_sorvete(m, "Creme", BAUNILHA, 2.45, 12.3, ondas=6, seg=18)
    calota(m, "Calda", CHOCOLATE, 2.45 * 1.06, 12.3)
    k.bola(m, "Cereja", CEREJA, .68, (0, 15.3, 0), seg=10, aneis=6)
    m.add("Casca", CASQUINHA, lp.shape_cylinder, em((2.2, 13.1, -.5), (0, 0, -36)), length=4.6, radius=.4, segments=8)
    m.pivot()
    return m


def fachada_sorveteria():
    m = fachada("Sorveteria")
    k.parede(m, NATA, rodape=CASQUINHA)
    for s in (-1, 1):
        for i in range(7):  # o rodapé é casquinha: losangos mais escuros
            k.placa(m, "Casca2", CASQUINHA2, [(-.6, 0), (0, -.85), (.6, 0), (0, .85)], k.FUNDO + .1, k.FUNDO + .24, pos=(s * (6.75 + 1.55 * i), 1.2))
        # as colunas são picolés
        k.bloco(m, "Casca", CASQUINHA, s * 17.25 - .24, s * 17.25 + .24, 0, 1.9, .55, .95, .08)
        corpo = lp.rounded_outline([(-.68, 1.6), (.68, 1.6), (.68, 10.3), (-.68, 10.3)], [.25, .25, .66, .66], 3)
        k.placa(m, "Rosa", ROSA, corpo, .45, 1.25, borda=.22, pos=(s * 17.25, 0))
        for v in (5.6, 7.4):
            k.placa(m, "Nata", NATA, k.ret(-.69, .69, -.42, .42), .5, 1.29, pos=(s * 17.25, v))
    k.vitrine(m, TURQUESA, canto=2.4, passos=3, peitoril=ROSA)
    k.portal(m, ROSA, base=TURQUESA)
    k.cornija(m, ROSA)
    pingo = [.42, .7, .5, .62, .4, .7, .55]
    k.toldo(m, [TURQUESA, NATA], 15, franja=lambda i, e: [(-e, 0), (-e * .62, -.1), (-e * .52, -pingo[i % 7] * .72), (-e * .24, -pingo[i % 7]),
                                                          (e * .24, -pingo[i % 7]), (e * .52, -pingo[i % 7] * .72), (e * .62, -.1), (e, 0)])
    onde = k.letreiro(m, "GELA COCO", ROSA, NATA, contorno=k.contorno_placa(1.28, 4), alt=1.62, larg=.5, cores=[BRANCO], estica=1.12)
    for ch, u in onde:  # o O é um coco aberto
        if ch == "O":
            k.placa(m, "Coco", CHOCOLATE, arco(0, 0, 1.0, 0, 360, 14, .92), k.TOLDO_W - .36, k.TOLDO_W - .2, pos=(u, k.PLACA_V))
            k.meia_bola(m, "Agua", TURQUESA, .42, (u, k.PLACA_V, k.TOLDO_W - .2), alto=.1, seg=10)
    for s in (-1, 1):  # um leque (a concha do Porto Coral) em cada ponta
        for i in range(5):
            a = 90 + (i - 2) * 34
            k.placa(m, "Leque", TURQUESA, [(0, 0), *arco(1.32, 0, .4, -70, 70, 2)], k.TOLDO_W - .36, k.TOLDO_W - .14, pos=(s * 10.0, k.PLACA_V - .72), giro=a)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- Brinquedos
def garra(m, nome, cor, pos, giro, r=.95, mat="", grosso=.55, n=7):
    """A mão de garra do robô: um C gordo."""
    k.junta(m, nome, cor, k.shape_placa, em(pos, (0, 0, giro)) @ lp.place((0, 0, -grosso)), mat, fundo=2 * grosso, borda=.16,
            contorno=[*arco(0, 0, r, 125, 415, n), *reversed(arco(0, .12, r * .48, 125, 415, n))])


def telhado_brinquedos():
    m = telhado("Brinquedos", sharp=lp.math.radians(50))
    m.spin("Aceno", (-2.9, 6.9, 0), (0, 0, 1))  # o ombro do braço que acena (u = 2,9)
    m.spin("Corda", (0, 12.0, 0), (0, 1, 0))
    for s in (-1, 1):
        k.junta(m, "Pe", VERMELHO, k.shape_almofada, em((s * 1.6, 0, .35), (-90, 0, 0)), contorno=k.ret(-1.35, 1.35, -2.9, 2.9, 1.0, 2), w0=0, w1=1.25, borda=.45, passos=1, costas=False)
        k.torno(m, "Perna", LATA, [(.72, 1.1), (.72, 2.7)], (s * 1.6, 0, .1), seg=10)
    corpo = lp.rounded_outline([(-2.9, 2.4), (2.9, 2.4), (2.9, 7.8), (-2.9, 7.8)], .9, 2)
    k.junta(m, "Lata", AZULAO, k.shape_almofada, k.FRENTE, contorno=corpo, w0=-2.3, w1=2.3, borda=.55, passos=2)
    k.torno(m, "Perna", LATA, [(1.1, 7.6), (1.1, 8.3)], seg=12)
    cabeca = lp.rounded_outline([(-2.6, 8.1), (2.6, 8.1), (2.6, 11.7), (-2.6, 11.7)], 1.1, 2)
    k.junta(m, "Perna", LATA, k.shape_almofada, k.FRENTE, contorno=cabeca, w0=-1.9, w1=1.9, borda=.55, passos=2)
    for s in (-1, 1):
        k.torno(m, "Olho", BRANCO, [(1.12, 1.8), (1.12, 2.0), (.85, 2.17)], (s * 1.2, 10.25, 0), seg=12, deitado=True)
        k.torno(m, "Pupila", TINTA, [(.55, 2.1), (.45, 2.3)], (s * 1.02, 10.2, 0), seg=9, deitado=True)
        k.torno(m, "Orelha", VERMELHO, [(.7, 0), (.7, .35), (.4, .6)], (s * 2.45, 9.9, 0), (0, 0, -90 * s), seg=9)
    k.placa(m, "Pupila", TINTA, [*arco(0, 0, 1.05, 190, 350, 6, .72), (.9, .06), (-.9, .06)], 1.8, 2.0, pos=(0, 9.0))  # o sorriso
    k.placa(m, "Olho", BRANCO, k.ret(-.62, .62, -.26, .02), 1.95, 2.06, pos=(0, 9.0))
    # o peito: a placa amarela com o mostrador e três botões
    k.placa(m, "Painel", AMARELO, k.ret(-2.0, 2.0, -1.55, 1.55, .5, 1), 2.1, 2.5, borda=.12, pos=(0, 5.2))
    k.torno(m, "Olho", BRANCO, [(.95, 2.4), (.95, 2.6)], (-.75, 5.45, 0), seg=11, deitado=True)
    k.placa(m, "Orelha", VERMELHO, [(-.1, -.1), (.1, -.1), (.03, .78), (-.03, .78)], 2.6, 2.7, pos=(-.75, 5.45), giro=-40)
    for i, cor in enumerate((VERMELHO, VERDE, AZULAO)):
        k.meia_bola(m, ("Orelha", "Verde", "Lata")[i], cor, .34, (1.15, 6.05 - i * .85, 2.46), alto=.25, seg=8, aneis=1)
    # o braço de baixo, do lado esquerdo de quem olha
    k.torno(m, "Orelha", VERMELHO, [(.95, 0), (.95, .5), (.6, .75)], (-2.8, 6.9, 0), (0, 0, 90), seg=11)
    k.cano(m, "Perna", LATA, [(-3.3, 6.9, 0), (-4.4, 6.3, .1), (-4.9, 4.9, .5)], .5, seg=6)
    garra(m, "Orelha", VERMELHO, (-5.0, 4.0, .7), 175)
    # o braço que acena
    k.torno(m, "Aceno", VERMELHO, [(.95, 0), (.95, .5), (.6, .75)], (2.8, 6.9, 0), (0, 0, -90), seg=11)
    k.cano(m, "Aceno", LATA, [(3.3, 6.9, 0), (4.3, 7.6, .1), (4.85, 9.4, .3)], .5, seg=6)
    garra(m, "Aceno", VERMELHO, (4.98, 10.6, .35), -10)
    # a chave de corda na cabeça
    k.torno(m, "Corda", OURO, [(.4, 11.6), (.4, 12.7), (.62, 13.0), (.4, 13.4)], seg=7, mat=METAL)
    for s in (-1, 1):
        m.add("Corda", OURO, lp.shape_torus, em((s * 1.35, 13.75, 0), (90, 0, 0), (1.12, 1, 1)), METAL, radius=.92, tube=.34, segments=11, tube_segments=4)
    m.pivot()
    return m


def fachada_brinquedos():
    m = fachada("Brinquedos")
    k.parede(m, CEU, rodape=AZULAO)
    cubos = [(VERMELHO, "Vermelho"), (AMARELO, "Amarelo"), (VERDE, "Verde"), (AZULAO, "Rodape"), (VERMELHO, "Vermelho")]
    for s in (-1, 1):
        for i, (cor, nome) in enumerate(cubos if s > 0 else cubos[1:] + cubos[1:2]):  # as colunas são cubos de montar empilhados
            k.bloco(m, nome, cor, s * 17.2 - .78, s * 17.2 + .78, .05 + i * 2.05, 2.05 + i * 2.05, .5, 1.5, .16)
            k.placa(m, "Branco", BRANCO, k.estrela(.55, .26) if i % 2 else arco(0, 0, .46, 0, 360, 8), 1.45, 1.58, pos=(s * 17.2, 1.05 + i * 2.05))
        for i in range(4):  # bolinhas no rodapé
            k.meia_bola(m, *(("Amarelo", AMARELO), ("Vermelho", VERMELHO))[i % 2], .55, (s * (7.6 + 2.5 * i), 1.25, k.FUNDO + .12), alto=.22, seg=8, aneis=1)
    k.vitrine(m, AMARELO, canto=1.0, passos=2, peitoril=VERMELHO)
    k.portal(m, VERMELHO, base=AMARELO)
    k.cornija(m, AMARELO)
    k.toldo(m, [VERMELHO, BRANCO, AZULAO, AMARELO], 17, nomes=("Vermelho", "Branco", "Rodape", "Amarelo"), fundo_cor=BRANCO,
            franja=lambda i, meia: [(-meia, 0), (0, -.68), (meia, 0)])
    # o letreiro: uma prancha com um cubo por letra, cada um pulando para um lado
    w1 = k.TOLDO_W
    k.placa(m, "Rodape", AZULAO, k.contorno_placa(.7, 3), w1 - .95, w1 - .55, pos=(0, k.PLACA_V), costas=True)
    texto, cores = "PULA-PULA", [(VERMELHO, "Vermelho"), (AMARELO, "Amarelo"), (VERDE, "Verde"), (C("FF8A2A"), "Laranja")]
    m.separate("Letra")
    m.letreiro = []
    n = 0
    for i, ch in enumerate(texto):
        u = (i - 4) * 2.46
        gira, sobe = (5, -5, 4, -4)[i % 4], (.12, -.12)[i % 2]
        if ch == "-":
            m.letreiro += k.letras(m, "-", 1.5, (u, k.PLACA_V, w1 - .58), larg=.42, fundo=.25, cor=BRANCO)
            continue
        cor, nome = cores[n % 4]
        n += 1
        k.placa(m, nome, cor, k.ret(-1.05, 1.05, -1.05, 1.05, .28, 1), w1 - .6, w1 - .22, borda=.1, pos=(u, k.PLACA_V + sobe * .6), giro=gira)
        m.letreiro += k.letras(m, ch, 1.42, (u, k.PLACA_V + sobe * .6, w1 - .24), larg=.39, fundo=.24, cor=BRANCO, pulo=lambda _, g=gira: (0, g))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- Arcade
def telhado_arcade():
    m = telhado("Arcade", sharp=lp.math.radians(50))
    # a base em fatias (a torre do Distrito Neon), com um fio aceso entre as duas
    k.junta(m, "Base", NOITE, k.shape_almofada, em((0, 0, 0), (-90, 0, 0)), contorno=k.ret(-6.2, 6.2, -3.3, 3.3, 1.3, 3), w0=0, w1=.75, borda=.18, passos=1, costas=False)
    k.junta(m, "Fio", CIANO, k.shape_almofada, em((0, .7, 0), (-90, 0, 0)), NEON, contorno=k.ret(-5.5, 5.5, -2.7, 2.7, 1.1, 2), w0=0, w1=.28, borda=.02, passos=1, costas=False)
    k.junta(m, "Base", NOITE, k.shape_almofada, em((0, .95, 0), (-90, 0, 0)), contorno=k.ret(-5.0, 5.0, -2.3, 2.3, 1.0, 3), w0=0, w1=1.1, borda=.18, passos=1, costas=False)
    T = em((0, 5.35, .1), (-24, 0, 0))  # o controle, deitado para trás: (u, v, w) no plano da cara dele
    metade = [(0, 2.8), (2.6, 2.9), (4.5, 3.45), (6.6, 2.4), (7.8, -.9), (7.6, -3.6), (6.3, -4.35), (4.6, -2.8), (2.6, -1.7)]
    contorno = k.suave(metade + [(0, -1.6)] + [(-u, v) for u, v in reversed(metade[1:])], 2)
    k.junta(m, "Controle", PINK, k.shape_almofada, T, contorno=contorno, w0=-1.35, w1=1.35, borda=.75, passos=2)
    por = lambda pos, giro=(0, 0, 0): T @ lp.place(pos, giro)  # noqa: E731
    # a cara escura no meio
    cara = lp.rounded_outline([(-6.3, 2.2), (-6.3, -1.3), (6.3, -1.3), (6.3, 2.2)], 1.35, 4)
    k.junta(m, "Base", NOITE, k.shape_placa, T @ lp.place((0, 0, 1.2)), contorno=cara, fundo=.32, borda=.1, costas=False)
    # a cruz (à esquerda de quem olha)
    a, b = .46, 1.32
    cruz = [(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a)]
    k.junta(m, "Fio", CIANO, k.shape_placa, por((-4.3, .75, 1.45)), NEON, contorno=cruz, fundo=.55, borda=.12, costas=False)
    # os quatro botões (à direita)
    for du, dv, cor, nome, mat in ((0, .98, AMARELO, "Amarelo", ""), (.98, 0, PINK, "Controle", ""), (0, -.98, CIANO, "Fio", NEON), (-.98, 0, BRANCO, "Branco", "")):
        k.torno(m, nome, cor, [(.56, 0), (.56, .38), (.4, .56)], (4.3 + du, .75 + dv, 1.45), seg=11, mat=mat, deitado=True, matriz=T)
    # as duas alavancas
    for s in (-1, 1):
        k.torno(m, "Controle", PINK, [(1.08, .05), (1.0, .28)], (s * 1.75, -.25, 1.45), seg=12, deitado=True, matriz=T)
        k.torno(m, "Branco", BRANCO, [(.4, .1), (.4, .75), (.92, .95), (.92, 1.25), (.62, 1.42)], (s * 1.75, -.25, 1.6), seg=11, deitado=True, matriz=T)
    k.junta(m, "Amarelo", AMARELO, k.shape_placa, por((0, 1.35, 1.5)), contorno=k.estrela(.62, .28), fundo=.22, borda=0, costas=False)
    # os gatilhos no alto
    for s in (-1, 1):
        k.junta(m, "Fio2", ROXO, k.shape_almofada, por((s * 4.45, 3.15, -.1), (0, 0, -6 * s)), contorno=k.ret(-1.7, 1.7, -.7, .55, .5, 2), w0=-.95, w1=.75, borda=.3, passos=1)
    m.pivot()
    return m


def fachada_arcade():
    m = fachada("Arcade")
    k.parede(m, NOITE, rodape=ROXO)
    for s in (-1, 1):  # colunas em fatias com fios acesos entre elas
        for i in range(4):
            k.bloco(m, "Rodape", ROXO, s * 17.25 - .72, s * 17.25 + .72, .1 + 2.6 * i, 2.3 + 2.6 * i, .5, 1.35, .22)
        k.bloco(m, "Rosa", PINK, s * 17.25 - .5, s * 17.25 + .5, .3, 10.4, .5, 1.12, 0, NEON)
        for i in range(4):  # os botões do fliperama no rodapé
            k.torno(m, *(("Ciano", CIANO), ("Amarelo", AMARELO))[i % 2], [(.62, 0), (.62, .12), (.42, .3)], (s * (7.6 + 2.5 * i), 1.25, k.FUNDO + .12), seg=10, deitado=True)
    k.vitrine(m, CIANO, canto=.9, passos=2, larg=.34, mat=NEON)
    k.portal(m, ROXO, base=PINK)
    # o fio aceso da porta
    for s in (-1, 1):
        k.bloco(m, "Rosa", PINK, s * 5.42 - .1, s * 5.42 + .1, 1.2, 10.3, .9, 1.06, 0, NEON)
    k.cornija(m, ROXO)
    k.toldo(m, [ROXO, NOITE], 15, nomes=("Rodape", "Parede"), franja=lambda i, meia: k.ret(-meia, meia, -.3 - .3 * (i % 2), 0))
    for i in range(3):  # lâmpadas na beira do toldo
        for s in (-1, 1):
            k.bola(m, "Amarelo", AMARELO, .26, (s * (12.9 + 1.75 * i), 11.15, k.TOLDO_W - .78), seg=6, aneis=4)
    p = .45  # o letreiro de cantos em degraus, como desenho de pixel
    x, y = k.PLACA[0] / 2, k.PLACA[1] / 2
    quina = [(x - 2 * p, -y), (x - 2 * p, -y + p), (x - p, -y + p), (x - p, -y + 2 * p), (x, -y + 2 * p)]
    degraus = quina + [(u, -v) for u, v in reversed(quina)] + [(-u, -v) for u, v in quina] + [(-u, v) for u, v in reversed(quina)]
    onde = k.letreiro(m, "ARCADE", NOITE, PINK, contorno=degraus, alt=1.72, larg=.44, cor=CIANO, material=NEON, estica=1.45, mat_borda=NEON, afina=.9, ponta=3)
    assert len(onde) == 6
    pixels = {"coracao": ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")}["coracao"]
    q = .23
    for s in (-1, 1):  # um coração de pixel de cada lado
        for j, linha in enumerate(pixels):
            i = 0
            while i < len(linha):
                if linha[i] == "1":
                    f = i
                    while f < len(linha) and linha[f] == "1":
                        f += 1
                    k.bloco(m, "Rosa", PINK, s * 9.7 + (i - 3.5) * q, s * 9.7 + (f - 3.5) * q, k.PLACA_V + (2 - j) * q, k.PLACA_V + (3 - j) * q, k.TOLDO_W - .4, k.TOLDO_W - .16, 0, NEON)
                    i = f
                else:
                    i += 1
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- Relojoaria
def telhado_relojoaria():
    m = telhado("Relojoaria", sharp=lp.math.radians(46))
    cy = 7.75
    for nome in ("Ponteiro", "PonteiroMin"):
        m.spin(nome, (0, cy, -1.7), (0, 0, 1))
    # a base em degraus (as camadas dos Altos da Lua)
    for i, (l, p, a, b) in enumerate(((6.0, 2.5, 0, .8), (4.9, 2.1, .7, 1.6), (3.7, 1.75, 1.5, 2.9))):
        k.junta(m, "Pedra", PEDRA if i != 1 else PEDRA, k.shape_almofada, em((0, a, 0), (-90, 0, 0)), contorno=k.ret(-l, l, -p, p, .7, 2), w0=0, w1=b - a, borda=.2, passos=1, costas=False)
    k.caixa(m, "Latao", LATAO, -5.0, 5.0, .78, 1.0, -2.18, 2.18, 0, METAL)
    for s, raio, u, v, giro in ((-1, 1.95, 4.15, 2.75, 0), (1, 1.55, 4.35, 2.45, 14)):  # duas engrenagens encostadas no relógio
        k.placa(m, "Cobre", COBRE, k.engrenagem(raio, 9 if s < 0 else 7), -.55, .55, borda=0, pos=(s * u, v), giro=giro, costas=True)
        for lado in (0, 180):
            k.torno(m, "Latao", LATAO, [(raio * .42, .5), (raio * .34, .75)], (s * u, v, 0), (0, lado, 0), seg=9, mat=METAL, deitado=True)
    caixa = [(3.4, -1.75), (4.75, -1.2), (5.15, -.4), (5.15, .7), (4.85, 1.4), (4.4, 1.4), (4.3, 1.0)]
    k.torno(m, "Latao", LATAO, caixa, (0, cy, 0), seg=26, mat=METAL, deitado=True, base=True, topo=False)
    k.torno(m, "Mostrador", C("FFF3D6"), [(4.4, 1.0), (4.4, 1.1)], (0, cy, 0), seg=26, deitado=True)
    for i in range(12):
        a = math.radians(90 - 30 * i)
        g = i % 3 == 0
        k.placa(m, "Pedra", PEDRA, k.ret(-.2 if g else -.11, .2 if g else .11, -.5 if g else -.3, .5 if g else .3), 1.08, 1.24,
                pos=(3.55 * math.cos(a), cy + 3.55 * math.sin(a)), giro=math.degrees(a) - 90)
    hora = [(-.22, -.8), (.22, -.8), (.46, 1.6), (0, 2.5), (-.46, 1.6)]
    minuto = [(-.15, -.9), (.15, -.9), (.13, 1.6), (.36, 2.3), (0, 3.5), (-.36, 2.3), (-.13, 1.6)]
    k.placa(m, "Ponteiro", PEDRA, hora, 1.3, 1.5, pos=(0, cy), costas=True)
    k.placa(m, "PonteiroMin", PEDRA, minuto, 1.56, 1.76, pos=(0, cy), costas=True)
    k.torno(m, "Latao", LATAO, [(.42, 1.1), (.42, 1.85), (.25, 2.0)], (0, cy, 0), seg=10, mat=METAL, deitado=True)
    # a coroa de dar corda e a argola, como um relógio de bolso
    k.torno(m, "Latao", LATAO, [(.55, 12.6), (.55, 13.0), (.8, 13.05), (.8, 13.5), (.4, 13.75)], seg=10, mat=METAL)
    m.add("Latao", LATAO, lp.shape_torus, em((0, 13.05, 0), (90, 0, 0)), METAL, radius=.95 - .15, tube=.15, segments=12, tube_segments=5)
    m.pivot()
    return m


def fachada_relojoaria():
    m = fachada("Relojoaria")
    k.parede(m, PEDRA2, rodape=PEDRA)
    for s in (-1, 1):
        # colunas de latão em degraus
        k.bloco(m, "Pedra", PEDRA, s * 17.25 - .74, s * 17.25 + .74, 0, 1.5, .5, 1.45, .1)
        k.torno(m, "Latao", LATAO, [(.62, 1.4), (.62, 1.75), (.42, 1.95), (.42, 8.7), (.66, 9.1), (.66, 10.4)], (s * 17.25, 0, .8), seg=8, mat=METAL)
        for i, (u, v, r, dentes) in enumerate(((8.9, 1.2, .98, 7), (13.6, 1.25, .8, 6))):  # engrenagens no rodapé
            k.placa(m, "Latao", LATAO, k.engrenagem(r, dentes), k.FUNDO + .1, k.FUNDO + .34 - .04 * (i == 1), pos=(s * u, v), mat=METAL)
            k.placa(m, "Pedra", PEDRA, arco(0, 0, r * .36, 0, 360, 7), k.FUNDO + .28, k.FUNDO + .38, pos=(s * u, v))
    k.vitrine(m, LATAO, canto=.55, passos=1, larg=.45, mat=METAL, peitoril=PEDRA)
    k.portal(m, PEDRA, base=LATAO)
    for s in (-1, 1):
        k.bloco(m, "Latao", LATAO, s * 5.44 - .1, s * 5.44 + .1, 1.2, 10.3, .9, 1.06, 0, METAL)
    k.cornija(m, PEDRA)
    k.toldo(m, [MUSGO, C("7C9A74")], 15, nomes=("Toldo", "Toldo2"), franja=lambda i, meia: [(-meia, 0), (-meia, -.22), (0, -.68), (meia, -.22), (meia, 0)])
    p = .42
    x, y = k.PLACA[0] / 2, k.PLACA[1] / 2
    quina = [(x - 2 * p, -y), (x - 2 * p, -y + p), (x - p, -y + p), (x - p, -y + 2 * p), (x, -y + 2 * p)]
    degraus = quina + [(u, -v) for u, v in reversed(quina)] + [(-u, -v) for u, v in quina] + [(-u, v) for u, v in reversed(quina)]
    k.letreiro(m, "RELOJOARIA", PEDRA, LATAO, contorno=degraus, alt=1.36, larg=.33, vao=.6, cor=C("FFE3A0"), mat_borda=METAL, serifa=.3, afina=.85, ponta=2,
               pares=dict(EL=-.12, LO=-.32, OJ=-.26, JO=-.18, OA=-.22))  # as redondas não têm pezinho: sem isto, ficam soltas
    for s in (-1, 1):  # um reloginho de cada lado do nome
        u = s * 10.2
        k.torno(m, "Latao", LATAO, [(.92, 0), (.88, .22), (.74, .22)], (u, k.PLACA_V, k.TOLDO_W - .36), seg=13, mat=METAL, deitado=True)
        k.torno(m, "Branco", BRANCO, [(.76, .1), (.76, .24)], (u, k.PLACA_V, k.TOLDO_W - .36), seg=13, deitado=True)
        for g, c in ((60, .4), (-60, .55)):
            k.placa(m, "Pedra", PEDRA, [(-.06, -.05), (.06, -.05), (.04, c), (-.04, c)], k.TOLDO_W - .14, k.TOLDO_W - .06, pos=(u, k.PLACA_V), giro=g)
    m.pivot()
    return m


def build():
    return [telhado_padaria(), telhado_sorveteria(), telhado_brinquedos(), telhado_arcade(), telhado_relojoaria(),
            fachada_padaria(), fachada_sorveteria(), fachada_brinquedos(), fachada_arcade(), fachada_relojoaria()]


if __name__ == "__main__":
    lp.run(build)
