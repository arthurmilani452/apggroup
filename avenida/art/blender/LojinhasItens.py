"""O que se rouba nas cinco lojinhas novas: três itens por loja, do Comum ao Épico (uma criança reconhece cada um na hora).
  Padaria      PaoFrances, BoloMorango, SonhoOuro (o sonho recheado, de ouro)
  Sorveteria   Picole, MilkShake, SorveteDiamante
  Brinquedos   Piao, RoboCorda (o irmão pequeno do robô do telhado), UrsoGigante
  Arcade       FichasArcade, CartuchoRaro, PeluciaGarra (a pelúcia ainda presa na garra)
  Relojoaria   Despertador, RelogioCuco, RelogioBolso

Cada um tem uns 2,4 de altura, em pé no chão (y = 0) no meio da Pivot, de frente para -Z. Todas as peças têm o rótulo Item e o eixo de
pé da Pivot em spin_axes, como os itens do Itens.py: a mesma âncora do pedestal (Spin = "Item:6") gira o item inteiro. Por isso são
fechados: aparecem por trás e por baixo. Os Épicos levam ouro de metal e um brilho aceso.

Rodar: python3 avenida/art/blender/build_all.py LojinhasItens"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
import LojinhasKit as k  # noqa: E402
from LojinhasKit import C, METAL, NEON, arco, em  # noqa: E402

LIMITE = 400
I = "Item"  # noqa: E741  o rótulo de todas as peças: o Model que gira
VISTA = (-.5, .35, -1)
BRANCO, CREME, TINTA = C("FFFDF5"), C("FFE9BD"), C("23253A")
OURO, OURO2, BRILHO = C("FFC23A"), C("DE9420"), C("FFE07A")
CROSTA, MIOLO, MADEIRA = C("D9893B"), C("FFDDA1"), C("A8713F")
ROSA, CORAL, VERMELHO, VERDE = C("FF8FB0"), C("FF6F61"), C("E8323C"), C("4DB65A")
TURQUESA, CIANO, AZULAO, PINK, ROXO = C("2EC4B6"), C("23E5E0"), C("2F7DD1"), C("FF3EA5"), C("6B4FD8")
LATA, ACO, AMARELO, CHOCOLATE, MEL = C("C9D3E2"), C("9AA7BD"), C("FFC928"), C("6B3A23"), C("C47F42")


def item(nome, sharp=lp.ORGANIC_ANGLE):
    m = lp.Model(nome, limit=LIMITE, view=VISTA, sharp=sharp)
    m.spin(I, (0, 0, 0), (0, 1, 0))
    return m


def pronto(m):
    m.pivot()
    return m


def faisca(m, pos, tam=.3, cor=BRILHO):
    """Estrelinha acesa de quatro pontas: dois losangos finos cruzados."""
    for giro, t in ((0, tam), (90, tam * .75)):
        k.torno(m, I, cor, [(0, -t), (tam * .2, 0), (0, t)], pos, (0, 0, giro), seg=4, mat=NEON)


def almofada(m, cor, contorno, w0, w1, borda, pos=(0, 0, 0), giro=(0, 0, 0), passos=1, mat=""):
    k.junta(m, I, cor, k.shape_almofada, em(pos, giro), mat, contorno=contorno, w0=w0, w1=w1, borda=borda, passos=passos)


# ------------------------------------------------------------------------------------------------- Padaria
def pao_frances():
    m = item("PaoFrances")
    meia, raio, n, voltas = 1.52, .84, 9, 10
    T = k.FRENTE @ lp.place((0, 1.2, 0), (24, 0, 27))  # inclinado, com o corte virado para quem olha

    def ponto(u, ang, folga=1.0):
        r = max(1 - abs(u / meia) ** 2.3, 0) ** .5
        a = math.radians(ang)
        return (u, raio * r * math.sin(a) * folga * .86, raio * r * math.cos(a) * folga)

    us = [meia * math.sin(math.pi / 2 * (-1 + 2 * i / n)) * .985 for i in range(n + 1)]
    k.junta(m, I, CROSTA, k.shape_grade, T, linhas=[[ponto(u, -360 * i / voltas) for i in range(voltas)] for u in us], fechada=True, tampa0=True, tampa1=True)
    corte = []  # a pestana: o miolo claro aberto no comprimento, com a casca levantada de um lado
    for i in range(9):
        s = -1 + 2 * i / 8
        larg = 34 * max(1 - abs(s) ** 2.2, .0002) ** .6
        u = s * meia * .74
        corte.append([ponto(u, 62 + larg, 1.0), ponto(u, 62 + larg * .5, 1.1), ponto(u, 62 - larg * .55, 1.03), ponto(u, 62 - larg * .75, 1.17), ponto(u, 62 - larg * 1.25, 1.0)])
    k.junta(m, I, MIOLO, k.shape_grade, T, linhas=[linha[:3] for linha in corte])
    k.junta(m, I, C("A85A1E"), k.shape_grade, T, linhas=[linha[2:] for linha in corte])
    return pronto(m)


def fatiado(m, cor, dentro, r, y0, y1, a0=-62, a1=232, n=11, topo=False):
    """Uma camada do bolo sem a fatia: a lateral de uma cor, os dois cortes de outra e, no alto, a tampa."""
    p = arco(0, 0, r, a0, a1, n)  # (u, -w)
    k.junta(m, I, cor, k.shape_grade, k.FRENTE, linhas=[[(x, y, -z) for x, z in p] for y in (y0, y1)])
    for (x, z), lado in ((p[0], 1), (p[-1], -1)):
        q = [(0, y0, 0), (x, y0, -z), (x, y1, -z), (0, y1, 0)]
        k.junta(m, I, dentro, k.shape_leque, k.FRENTE, pontos=q, para=(lado * z, 0, lado * x))
    if topo:
        k.junta(m, I, cor, k.shape_leque, k.FRENTE, pontos=[(0, y1, 0)] + [(x, y1, -z) for x, z in p], para=(0, 1, 0))


def morango(m, pos, r=.3, giro=(0, 0, 0)):
    k.torno(m, I, VERMELHO, [(r * .75, 0), (r, r * .55), (r * .62, r * 1.45), (0, r * 1.95)], pos, giro, seg=7)


def bolo_morango():
    """O bolo sem uma fatia: por fora a cobertura rosa com a beirada branca, por dentro as camadas de pão de ló e recheio."""
    m = item("BoloMorango")
    massa = C("F0B75E")
    k.torno(m, I, C("BFE6F2"), [(.7, 0), (1.5, .14), (1.5, .24)], seg=12, base=True)
    for cor, a, b in ((massa, .22, .62), (BRANCO, .62, .78), (massa, .78, 1.2)):
        fatiado(m, ROSA, cor, 1.2, a, b, n=10)
    fatiado(m, BRANCO, BRANCO, 1.28, 1.18, 1.52, n=10, topo=True)
    for i in range(5):  # os morangos na beirada e um no meio
        a = math.radians(-34 + 238 * i / 4)
        morango(m, (.84 * math.cos(a), 1.5, -.84 * math.sin(a)), .28)
    morango(m, (0, 1.5, -.12), .43)
    return pronto(m)


def sonho_ouro():
    m = item("SonhoOuro")
    # o pratinho de ouro, as duas metades do sonho e o creme que escorre no meio
    k.torno(m, I, OURO2, [(.62, 0), (.2, .16), (.2, .34), (1.28, .5), (1.28, .62)], seg=12, base=True, mat=METAL)
    k.torno(m, I, OURO, [(.72, .58), (1.12, .8), (1.2, 1.12)], seg=14, topo=False, mat=METAL)
    seg = 14
    creme = [[((r + .07 * math.cos(3 * g)) * math.cos(g), y + .05 * math.cos(5 * g), -(r + .07 * math.cos(3 * g)) * math.sin(g))
              for g in (2 * math.pi * i / seg for i in range(seg))] for r, y in ((1.1, 1.02), (1.34, 1.14), (1.34, 1.32), (1.1, 1.46))]
    k.junta(m, I, C("FFF0B8"), k.shape_grade, k.FRENTE, linhas=creme, fechada=True)
    k.torno(m, I, OURO, [(1.22, 1.4), (1.1, 1.76), (.68, 2.1), (0, 2.22)], seg=14, mat=METAL)
    for a, r in ((20, .7), (110, .62), (200, .75), (290, .6), (340, .2)):  # torrões de açúcar
        k.torno(m, I, BRANCO, [(.12, 0), (.0, .13)], (r * math.cos(math.radians(a)), 2.19 - .42 * r * r, r * math.sin(math.radians(a))), seg=4)
    faisca(m, (1.15, 2.15, .3), .34)
    faisca(m, (-1.2, 1.75, .45), .26)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Sorveteria
def picole():
    m = item("Picole")
    almofada(m, C("E5B878"), k.ret(-.17, .17, 0, .95, .1, 1), -.1, .1, .04)
    almofada(m, ROSA, lp.rounded_outline([(-.68, .72), (.68, .72), (.68, 1.7), (-.68, 1.7)], [.2, .2, 0, 0], 2), -.3, .3, .14)
    # a cobertura de chocolate, escorrida na beirada e com uma mordida no canto
    topo = [(-.76, 1.42), (-.42, 1.26), (-.16, 1.46), (.14, 1.22), (.44, 1.44), (.76, 1.32), (.76, 1.66), (.52, 1.7), (.5, 1.92), (.26, 1.96), (.22, 2.22),
            (.05, 2.42), (-.28, 2.38), (-.58, 2.16), (-.76, 1.82)]
    almofada(m, CHOCOLATE, topo, -.38, .38, .12)
    k.placa(m, I, ROSA, [(.8, 1.68), (.56, 1.73), (.54, 1.95), (.3, 1.99), (.24, 2.26), (.5, 2.2), (.7, 1.98)], -.24, .24, costas=True)
    for i, (u, v, g, cor) in enumerate(((-.5, 1.72, 20, AMARELO), (-.18, 2.0, -50, TURQUESA), (.1, 1.62, 70, AMARELO), (-.26, 1.62, -20, BRANCO), (.08, 2.14, 10, BRANCO), (.44, 1.58, -40, TURQUESA))):
        for lado in (0, 180):
            k.junta(m, I, cor, k.shape_placa, em((0, 0, 0), (0, lado, 0)) @ lp.place((u if lado == 0 else -u, v, .36), (0, 0, g)), contorno=k.ret(-.1, .1, -.035, .035), fundo=.06, costas=False)
    return pronto(m)


def milk_shake():
    m = item("MilkShake")
    vidro = C("BFE6F2")
    k.torno(m, I, vidro, [(.58, 0), (.58, .1), (.15, .26), (.4, .47)], seg=11, base=True, topo=False)
    k.torno(m, I, ROSA, [(.42, .46), (.68, 1.42)], seg=11, topo=False)
    k.torno(m, I, vidro, [(.64, 1.36), (.78, 1.42), (.68, 1.56)], seg=11, topo=False)
    # o chantili em três voltas, a calda, a cereja e o canudo listrado
    k.torno(m, I, BRANCO, [(.7, 1.54), (.56, 1.74), (.6, 1.8), (.38, 1.98), (.4, 2.03), (.12, 2.18)], seg=10)
    k.bola(m, I, VERMELHO, .2, (-.05, 2.28, .05), seg=6, aneis=4)
    T = k.FRENTE @ lp.place((.3, 1.5, -.12), (0, 0, -20))
    for i in range(4):
        k.torno(m, I, (VERMELHO, BRANCO)[i % 2], [(.1, i * .28), (.1, i * .28 + .28)], seg=6, matriz=T, topo=i == 3)
    for lado in (0, 180):  # um morango no copo, dos dois lados
        T = em((0, 0, 0), (0, lado, 0)) @ lp.place((0, .95, .52), (-15, 0, 0))
        k.junta(m, I, VERMELHO, k.shape_placa, T, contorno=[(0, -.24), (.2, .02), (.15, .16), (-.15, .16), (-.2, .02)], fundo=.08, costas=False)
        k.junta(m, I, VERDE, k.shape_placa, T, contorno=[(-.17, .15), (0, .08), (.17, .15), (0, .27)], fundo=.1, costas=False)
    return pronto(m)


def shape_casquinha_fechada(bm, r0, r1, y0, y1, gomos, filas):
    """A casquinha com cada losango em duas metades (dobra no meio): com o metal, brilha como lapidada."""
    def p(fila, meio):
        t = fila / filas
        r = r0 + (r1 - r0) * t
        a = math.pi * (meio % (2 * gomos)) / gomos
        return (r * math.cos(a), y0 + (y1 - y0) * t, -r * math.sin(a))
    vs = {}
    v = lambda f, a: vs.setdefault((f, a % (2 * gomos)), None) or vs.__setitem__((f, a % (2 * gomos)), bm.verts.new(p(f, a))) or vs[(f, a % (2 * gomos))]  # noqa: E731
    for f in range(filas):
        for g in range(gomos):
            a = 2 * g + f % 2
            bm.faces.new((v(f, a), v(f, a + 2), v(f + 1, a + 1)))
            bm.faces.new((v(f, a), v(f + 1, a + 1), v(f + 1, a - 1)))


def sorvete_diamante():
    m = item("SorveteDiamante", sharp=math.radians(24))
    k.junta(m, I, OURO, shape_casquinha_fechada, k.FRENTE, METAL, r0=.06, r1=.6, y0=0, y1=1.12, gomos=8, filas=4)
    k.torno(m, I, OURO2, [(.56, 1.0), (.72, 1.06), (.72, 1.2), (.5, 1.24)], seg=12, mat=METAL)
    # a calda de creme embaixo e a bola que é um diamante lapidado
    k.torno(m, I, ROSA, [(.5, 1.18), (.8, 1.24), (.74, 1.4), (.4, 1.5)], seg=12)
    n = 8
    a = lambda r, y, meio=0.0: [(r * math.cos(2 * math.pi * (i + meio) / n), y, -r * math.sin(2 * math.pi * (i + meio) / n)) for i in range(n)]  # noqa: E731
    baixo, cinta, coroa = a(.36, 1.4), a(1.0, 2.02, .5), a(.66, 2.4)
    for parte, cor, mat in ((0, C("19B5EA"), ""), (1, C("7DE9FF"), NEON)):  # as facetas, uma sim, uma não
        k.junta(m, I, cor, shape_facetas, k.FRENTE, mat, a=baixo, b=cinta, parte=parte)
        k.junta(m, I, cor, shape_facetas, k.FRENTE, mat, a=cinta, b=coroa, parte=1 - parte)
    k.junta(m, I, C("D8FBFF"), k.shape_leque, k.FRENTE, NEON, pontos=coroa, para=(0, 1, 0))
    faisca(m, (1.05, 2.45, .35), .32, BRANCO)
    faisca(m, (-1.02, 1.62, .5), .24, BRANCO)
    return pronto(m)


def shape_facetas(bm, a, b, parte):
    """Metade dos triângulos de uma faixa entre dois anéis (a embaixo, b em cima, meio passo girados): parte 0, os que se apoiam no de
    baixo; 1, os que se penduram no de cima. Com duas cores, a pedra parece lapidada."""
    n = len(a)
    va, vb = [bm.verts.new(p) for p in a], [bm.verts.new(p) for p in b]
    fase = lambda p: math.atan2(-p[2], p[0]) % (2 * math.pi)  # noqa: E731
    d = 0 if fase(a[0]) < fase(b[0]) else 1  # b[i + d] fica entre a[i] e a[i + 1]
    for i in range(n):
        j = (i + 1) % n
        if parte == 0:
            bm.faces.new((va[i], va[j], vb[(i + d) % n]))
        else:
            bm.faces.new((va[j], vb[(j + d) % n], vb[(i + d) % n]))
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)


# ------------------------------------------------------------------------------------------------- Brinquedos
def piao():
    m = item("Piao", sharp=math.radians(50))
    T = k.FRENTE @ lp.place((-.1, 0, 0), (6, 0, -13))
    faixas = [(LATA, METAL, [(.02, 0), (.13, .22), (.13, .4)]), (AZULAO, "", [(.2, .36), (.72, .78)]), (AMARELO, "", [(.72, .78), (1.1, 1.12)]),
              (VERMELHO, "", [(1.1, 1.12), (1.2, 1.26), (1.1, 1.42)]), (BRANCO, "", [(1.1, 1.42), (.72, 1.6)]), (VERDE, "", [(.72, 1.6), (.3, 1.74), (.1, 1.8)]),
              (VERMELHO, "", [(.15, 1.74), (.15, 2.12), (.27, 2.2), (.27, 2.34), (.12, 2.44)])]
    for i, (cor, mat, perfil) in enumerate(faixas):
        k.torno(m, I, cor, perfil, seg=8 if i in (0, 6) else 14, mat=mat, matriz=T, topo=i in (6,), base=i == 0)
    return pronto(m)


def robo_corda():
    m = item("RoboCorda", sharp=math.radians(50))
    for s in (-1, 1):
        k.junta(m, I, VERMELHO, k.shape_torno, em((s * .34, 0, .08), (0, 0, 0), (.8, 1, 1.15)), perfil=[(.35, 0), (.23, .27)], seg=7, base=True)
        k.torno(m, I, LATA, [(.13, .2), (.13, .5)], (s * .34, 0, 0), seg=5, topo=False)
        k.meia_bola(m, I, BRANCO, .25, (s * .25, 1.66, .3), alto=.2, seg=8, aneis=1)
        k.meia_bola(m, I, TINTA, .12, (s * .22, 1.65, .445), alto=.09, seg=6, aneis=1)
    k.caixa(m, I, AZULAO, -.6, .6, .42, 1.28, -.4, .4, .12)
    k.caixa(m, I, LATA, -.54, .54, 1.34, 1.98, -.38, .38, .13)
    k.placa(m, I, AMARELO, k.ret(-.38, .38, -.26, .26), .38, .47, pos=(0, .86))
    k.junta(m, I, VERMELHO, k.shape_torno, em((0, .86, .46), (90, 36 / 2, 0)), perfil=[(.2, 0), (.12, .08)], seg=5)
    k.placa(m, I, TINTA, k.ret(-.2, .2, -.045, .045), .37, .42, pos=(0, 1.42))
    # um braço para cima, o outro para baixo
    for s, pts, mao in ((1, [(.58, 1.02, 0), (.94, 1.14, 0), (1.04, 1.46, .05)], (1.06, 1.56, .06)), (-1, [(-.58, 1.02, 0), (-.94, .9, 0), (-1.0, .62, .1)], (-1.01, .54, .12))):
        k.cano(m, I, LATA, pts, .1, seg=4)
        k.bola(m, I, VERMELHO, .17, mao, seg=5, aneis=3)
    # a chave de corda na cabeça, como a do robô do telhado
    k.torno(m, I, OURO, [(.08, 1.94), (.08, 2.16)], seg=4, mat=METAL)
    for s in (-1, 1):
        m.add(I, OURO, lp.shape_torus, em((s * .3, 2.3, 0), (90, 0, 0)), METAL, radius=.2, tube=.085, segments=6, tube_segments=3)
    return pronto(m)


def urso_gigante():
    m = item("UrsoGigante")
    bege, escuro = C("FFE0B0"), C("8A4F24")
    k.bola(m, I, MEL, .82, (0, .82, 0), (1, 1, .86), seg=8, aneis=4)  # a barriga
    k.bola(m, I, MEL, .7, (0, 1.82, .04), (1.08, .92, .92), seg=8, aneis=5)  # a cabeça
    k.meia_bola(m, I, bege, .5, (0, .8, .46), alto=.32, seg=8, aneis=1)
    k.meia_bola(m, I, bege, .33, (0, 1.68, .56), alto=.3, seg=7)
    k.meia_bola(m, I, TINTA, .12, (0, 1.77, .74), alto=.17, escala=(1.3, 1, 1), seg=6, aneis=1)
    for s in (-1, 1):
        k.meia_bola(m, I, TINTA, .11, (s * .27, 1.95, .52), alto=.2, seg=5, aneis=1)
        k.bola(m, I, MEL, .27, (s * .55, 2.36, 0), (1, 1, .55), seg=6, aneis=3)
        k.meia_bola(m, I, bege, .17, (s * .55, 2.36, .07), alto=.13, seg=5, aneis=1)
        k.bola(m, I, MEL, .3, (s * .86, 1.02, .22), (.8, 1.45, .8), (0, 0, s * 32), seg=6, aneis=3)
        k.bola(m, I, MEL, .37, (s * .56, .36, .6), (.95, .95, 1.25), seg=6, aneis=3)
        k.meia_bola(m, I, escuro, .23, (s * .57, .37, .9), alto=.19, seg=6, aneis=1)
        k.placa(m, I, VERMELHO, [(0, -.08), (s * .42, -.24), (s * .42, .24), (0, .08)], .62, .82, borda=0, pos=(0, 1.28), costas=True)
    k.torno(m, I, OURO, [(.14, .7), (.1, .9)], (0, 1.28, 0), seg=6, deitado=True)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Arcade
def ficha(m, matriz, r=.95, esp=.3, seg=14, lados=(0, 180)):
    """Uma ficha: o aro de ouro com a cara rosa e a estrela em relevo nos `lados` à vista (o outro lado é liso)."""
    e = esp / 2
    for lado in lados:
        T = matriz @ lp.place((0, 0, 0), (lado, 0, 0))
        k.torno(m, I, OURO, [(r, 0), (r * .97, e), (r * .78, e)], seg=seg, mat=METAL, matriz=T, topo=False)
        k.torno(m, I, PINK, [(r * .8, e * .98)], seg=seg, matriz=T)
        k.junta(m, I, AMARELO, k.shape_placa, T @ lp.place((0, e * .95, 0), (-90, 0, 0)), contorno=k.estrela(r * .56, r * .26), fundo=e * .55, costas=False)
    if len(lados) == 1:
        k.torno(m, I, OURO, [(r * .9, -e), (r, -e * .8), (r, 0)], seg=seg, mat=METAL, matriz=matriz, base=True, topo=False)


def fichas_arcade():
    m = item("FichasArcade", sharp=math.radians(50))
    # duas deitadas (a de baixo só mostra a beirada) e uma em pé
    k.torno(m, I, OURO, [(.92, 0), (1.0, .08), (1.0, .28), (.88, .34)], (-.15, 0, 0), seg=11, mat=METAL, base=True)
    k.torno(m, I, PINK, [(.9, .32), (.9, .4)], (-.05, 0, .04), seg=10)
    k.torno(m, I, OURO, [(.9, .38), (1.0, .44), (1.0, .64), (.9, .7)], (.1, 0, .1), seg=12, mat=METAL, base=True)
    ficha(m, em((.05, 1.56, -.05), (76, 0, 0)), r=.88, esp=.3, seg=13)
    return pronto(m)


def cartucho_raro():
    m = item("CartuchoRaro", sharp=math.radians(50))
    corpo = [(-.95, .3), (.95, .3), (.95, 2.12), (.72, 2.4), (-.72, 2.4), (-.95, 2.12)]
    almofada(m, ROXO, corpo, -.26, .26, .1)
    k.caixa(m, I, C("3A2A86"), -.74, .74, 0, .34, -.17, .17, 0)
    for i in range(4):  # os contatos dourados
        for lado in (-1, 1):
            k.junta(m, I, OURO, k.shape_placa, em((0, 0, 0), (0, 0 if lado > 0 else 180, 0)) @ lp.place(((i - 1.5) * .34, .15, .16)), METAL, contorno=k.ret(-.1, .1, -.12, .1), fundo=.04, costas=False)
    # o rótulo com moldura acesa e um foguete
    k.junta(m, I, CIANO, k.shape_moldura, em((0, 1.3, 0)), NEON, fora=k.ret(-.74, .74, -.66, .7), dentro=k.ret(-.64, .64, -.56, .6), w0=.2, w1=.36, borda=.2)
    k.placa(m, I, TINTA, k.ret(-.66, .66, -.58, .62), .22, .29, pos=(0, 1.3))
    foguete = [(-.15, -.28), (.15, -.28), (.2, .05), (.12, .3), (0, .48), (-.12, .3), (-.2, .05)]
    k.placa(m, I, BRANCO, foguete, .27, .36, pos=(.02, 1.33), giro=-32)
    k.junta(m, I, PINK, k.shape_placa, em((.02, 1.33, .27), (0, 0, -32)), contorno=[(-.36, -.38), (-.15, -.24), (.15, -.24), (.36, -.38), (.18, .02), (-.18, .02)], fundo=.06, costas=False)
    k.junta(m, I, AMARELO, k.shape_placa, em((.02, 1.33, .27), (0, 0, -32)), NEON, contorno=[(-.12, -.28), (0, -.58), (.12, -.28)], fundo=.07, costas=False)
    k.junta(m, I, CIANO, k.shape_placa, em((.02, 1.33, .34), (0, 0, -32)), contorno=arco(0, .1, .085, 0, 360, 6), fundo=.04, costas=False)
    for u, v in ((-.46, 1.66), (.44, .9), (-.42, .88)):
        k.junta(m, I, AMARELO, k.shape_placa, em((u, v, .27)), NEON, contorno=[(-.08, 0), (0, -.08), (.08, 0), (0, .08)], fundo=.05, costas=False)
    # as ranhuras do alto, dos dois lados, e os dois parafusos atrás
    for lado in (0, 180):
        for i in range(3):
            k.junta(m, I, C("3A2A86"), k.shape_placa, em((0, 0, 0), (0, lado, 0)) @ lp.place(((i - 1) * .4, 2.2, .24)), contorno=k.ret(-.13, .13, -.05, .05), fundo=.05, costas=False)
    faisca(m, (.98, 2.35, .25), .28)
    return pronto(m)


def pelucia_garra():
    m = item("PeluciaGarra")
    branco = C("FFF1F6")
    # o coelhinho redondo
    k.bola(m, I, ROSA, .72, (0, .74, 0), (1.05, 1, .95), seg=9, aneis=5)
    k.meia_bola(m, I, branco, .36, (0, .5, .46), alto=.28, seg=8, aneis=1)
    for s in (-1, 1):
        k.bola(m, I, ROSA, .2, (s * .34, 1.55, .06), (.8, 1.75, .5), (0, 0, -s * 14), seg=6, aneis=3)
        k.meia_bola(m, I, TINTA, .105, (s * .26, .92, .54), alto=.17, seg=6, aneis=1)
        k.meia_bola(m, I, C("FF5C8D"), .1, (s * .46, .72, .46), alto=.14, seg=5, aneis=1)
        k.bola(m, I, ROSA, .2, (s * .72, .62, .18), (1, .8, .8), seg=5, aneis=3)
        k.bola(m, I, ROSA, .22, (s * .32, .14, .36), (1, .62, 1.2), seg=5, aneis=3)
    k.meia_bola(m, I, C("FF5C8D"), .07, (0, .82, .62), alto=.11, escala=(1.4, 1, 1), seg=5, aneis=1)
    # a garra de metal que segura por cima: a cúpula, o cabo e três dedos
    k.torno(m, I, ACO, [(.468, 1.98), (.42, 2.12), (.13, 2.34), (.13, 2.68)], seg=8, mat=METAL, base=True)
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(.36 * c, 2.04, -.36 * s), (.98 * c, 1.72, -.98 * s), (.98 * c, 1.08, -.98 * s), (.7 * c, .74, -.7 * s)]
        k.cano(m, I, ACO, pts, [.1, .1, .1, .07], seg=3, mat=METAL)
    k.torno(m, I, CIANO, [(.47, 1.98), (.43, 2.1)], seg=8, topo=False, mat=NEON)
    return pronto(m)


# ------------------------------------------------------------------------------------------------- Relojoaria
def ponteiros(m, cor, pos, h, mi, larg=.07, w=.05, gh=60, gm=-60):
    """Dez para as duas: o ponteiro das horas (h) para a esquerda de quem olha e o dos minutos (mi) para a direita."""
    for giro, c, x in ((gh, h, 0), (gm, mi, .02)):
        k.placa(m, I, cor, [(-larg, -larg), (larg, -larg), (larg * .55, c), (-larg * .55, c)], pos[2] + x, pos[2] + w + x, pos=pos[:2], giro=giro)


def despertador():
    m = item("Despertador", sharp=math.radians(50))
    cy = 1.12
    k.torno(m, I, VERMELHO, [(.72, -.4), (.9, -.22), (.9, .3), (.76, .4)], (0, cy, 0), seg=14, deitado=True, base=True, topo=False)
    k.torno(m, I, BRANCO, [(.775, .392)], (0, cy, 0), seg=14, deitado=True)
    for i in range(12):
        a = math.radians(90 * i / 3)
        if i % 3 == 0:
            k.placa(m, I, TINTA, k.ret(-.045, .045, -.09, .09), .37, .42, pos=(.6 * math.cos(a), cy + .6 * math.sin(a)), giro=math.degrees(a) - 90)
    ponteiros(m, TINTA, (0, cy, .39), .36, .54, .055)
    k.torno(m, I, VERMELHO, [(.09, .38), (.07, .5)], (0, cy, 0), seg=6, deitado=True)
    for s in (-1, 1):  # os dois sinos, os pés e a alça
        k.junta(m, I, OURO, k.shape_torno, em((s * .56, 1.86, 0), (0, 0, -s * 33)), METAL, perfil=[(.4, 0), (.34, .22), (.06, .42)], seg=8, base=True)
        k.cano(m, I, C("B32030"), [(s * .42, .42, 0), (s * .62, .08, .05)], [.11, .08], seg=5)
    k.cano(m, I, OURO, [(-.32, 2.18, 0), (-.18, 2.38, 0), (.18, 2.38, 0), (.32, 2.18, 0)], .05, seg=4, mat=METAL)
    k.torno(m, I, TINTA, [(.05, 1.95), (.13, 2.28)], seg=5)
    return pronto(m)


def relogio_cuco():
    m = item("RelogioCuco", sharp=math.radians(46))
    claro, escuro, folha = C("C98A4B"), C("7A4A26"), C("4F9A55")
    # a casinha: a frente é um pentágono, com o telhado de duas águas que passa para fora
    k.placa(m, I, claro, [(-.72, .62), (.72, .62), (.72, 1.6), (0, 2.18), (-.72, 1.6)], -.36, .36, borda=.05, costas=True)
    for s in (-1, 1):
        k.junta(m, I, folha, k.shape_placa, em((0, 0, -.5)), contorno=[(0, 2.2), (s * 1.0, 1.4), (s * 1.0, 1.6), (0, 2.42)], fundo=1.06, costas=True)
    k.caixa(m, I, escuro, -.84, .84, .54, .68, -.4, .5, .04)
    # o mostrador
    k.torno(m, I, escuro, [(.46, .34), (.42, .46)], (0, 1.12, 0), seg=11, deitado=True)
    k.torno(m, I, CREME, [(.35, .45), (.35, .48)], (0, 1.12, 0), seg=11, deitado=True)
    ponteiros(m, TINTA, (0, 1.12, .48), .18, .28, .04)
    # a portinha aberta com o cuco
    k.placa(m, I, TINTA, [(-.17, 1.64), (.17, 1.64), (.17, 1.86), *arco(0, 1.86, .17, 30, 150, 2), (-.17, 1.86)], .35, .39)
    k.bola(m, I, AMARELO, .15, (0, 1.79, .5), (1, 1, 1.25), seg=7, aneis=4)
    k.torno(m, I, CORAL, [(.06, 0), (0, .16)], (0, 1.79, .66), seg=4, deitado=True)
    for s in (-1, 1):
        k.meia_bola(m, I, TINTA, .03, (s * .07, 1.85, .61), alto=.03, seg=4, aneis=1)
        # as folhas do alto e as pinhas penduradas
        k.placa(m, I, folha, [(0, 0), (s * .3, .1), (s * .46, -.02), (s * .3, -.16)], .52, .62, pos=(0, 2.3), giro=-s * 34, costas=True)
        k.torno(m, I, OURO, [(.022, .3), (.022, .6)], (s * .38, 0, .12), seg=3, mat=METAL, topo=False)
        k.torno(m, I, escuro, [(0, 0), (.14, .13), (.1, .32)], (s * .38, .02, .12), seg=5)
    k.torno(m, I, OURO, [(.03, .16), (.03, .6)], seg=3, mat=METAL, topo=False)  # o pêndulo
    k.torno(m, I, OURO, [(.14, -.05), (.17, 0), (.14, .05)], (0, .18, 0), seg=9, mat=METAL, deitado=True, base=True)
    return pronto(m)


def relogio_bolso():
    m = item("RelogioBolso", sharp=math.radians(50))
    cy = .98
    k.torno(m, I, OURO, [(.6, -.28), (.94, -.08), (.94, .12), (.78, .26), (.74, .16)], (0, cy, 0), seg=15, mat=METAL, deitado=True, base=True, topo=False)
    k.torno(m, I, C("FFF6DE"), [(.77, .17)], (0, cy, 0), seg=15, deitado=True)
    for i in range(4):
        a = math.radians(90 * i)
        k.placa(m, I, TINTA, k.ret(-.05, .05, -.1, .1), .16, .21, pos=(.56 * math.cos(a), cy + .56 * math.sin(a)), giro=math.degrees(a) - 90)
    ponteiros(m, C("1F4FA8"), (0, cy, .19), .36, .52, .055)
    k.torno(m, I, OURO2, [(.09, .17), (.07, .29)], (0, cy, 0), seg=5, deitado=True, mat=METAL)
    # a coroa, a argola e a corrente
    k.torno(m, I, OURO2, [(.14, 1.84), (.14, 1.98), (.24, 2.0), (.2, 2.16)], seg=6, mat=METAL)
    m.add(I, OURO, lp.shape_torus, em((0, 2.24, 0), (90, 0, 0)), METAL, radius=.22, tube=.05, segments=7, tube_segments=3)
    for u, v, ang, vira in ((.44, 2.28, -18, 1), (.78, 2.02, -58, 0)):
        m.add(I, OURO, lp.shape_torus, em((u, v, 0), (0, 0, ang)) @ lp.place((0, 0, 0), (0 if vira else 90, 0, 0), (1.45, 1, 1)), METAL, radius=.15, tube=.045,
              segments=6, tube_segments=3)
    return pronto(m)


ITENS = {"PaoFrances": pao_frances, "BoloMorango": bolo_morango, "SonhoOuro": sonho_ouro, "Picole": picole, "MilkShake": milk_shake,
         "SorveteDiamante": sorvete_diamante, "Piao": piao, "RoboCorda": robo_corda, "UrsoGigante": urso_gigante, "FichasArcade": fichas_arcade,
         "CartuchoRaro": cartucho_raro, "PeluciaGarra": pelucia_garra, "Despertador": despertador, "RelogioCuco": relogio_cuco, "RelogioBolso": relogio_bolso}


def build():
    return [f() for f in ITENS.values()]


if __name__ == "__main__":
    lp.run(build)
