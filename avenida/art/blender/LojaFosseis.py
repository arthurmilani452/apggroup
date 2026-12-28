"""A OSSO DURO (em inglês, HARD BONE), a loja de fósseis da zona 3: uma escavação que ninguém terminou, com um vira-lata que não larga o osso.

  TelhadoFosseis   o esqueleto de tiranossauro de máscara, em pé no telhado, com a cabeça passando por cima da porta (Queixo balança); na ponta do rabo,
                   o caramelo puxando o osso com os dentes
  FachadaFosseis   as costelas gigantes no lugar das colunas, o barranco com fósseis embaixo das vitrines, o toldo de dentes e a placa de pedra
  SalaFosseis      dentro do buraco: as camadas da terra, a lona da expedição nas escoras da mina, os quatro lampiões, o primeiro assalto da história virado
                   pedra na parede do fundo, os caixotes (o caramelo achou o maior osso) e o crânio que não passou pela porta
  MesaoFosseis     o balcão é um pedaço do barranco, com duas amonites de opala e o cartaz de procurado do caramelo
  VivoFosseis      o pterodátilo que virou pipa, com o saquinho do roubo (Voador gira)
  MesaEscavacao, EstanteFosseis   os dois móveis
  DenteDino, OvoRachado, CranioCristal   os três itens (o rótulo é um só, Item: giram no pedestal)

Rodar: python3 avenida/art/blender/build_all.py LojaFosseis"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
from LojasNovasKit import (BALCAO_D, GLASS, METAL, NEON, OLHO, TINTA, VIDRO, H, X, Z0, Z1, Casca, faixa, fk, globo, malha, osso, oval, parede, passo, rect,  # noqa: E402
                           roda, rua, soft, volta)

LOJA = "Fosseis"
rgb = lp.rgb
OSSO, OSSO2, DENTE = rgb(234, 210, 158), rgb(196, 156, 100), rgb(252, 242, 216)
ARENITO, AREIA, BARRO, TERRA, ESCURO = rgb(222, 164, 98), rgb(238, 196, 128), rgb(190, 100, 54), rgb(150, 74, 44), rgb(84, 46, 38)
TURQUESA, TURQUESA2 = rgb(36, 148, 144), rgb(22, 104, 108)
CARAMELO, CARAMELO2, CREME = rgb(216, 142, 66), rgb(166, 94, 42), rgb(250, 226, 180)
VERMELHO, OURO = rgb(208, 60, 46), rgb(255, 190, 56)


# ------------------------------------------------------------------------------------------------- formas daqui
def sg(v, p):
    return math.copysign(abs(v) ** p, v)


def casco(k, label, cor, aneis, mat="", tras=True, frente=True):
    """Uma pele por anéis fechados, de trás (z menor) para a frente; cada anel, anti-horário para quem olha de frente (de +z)."""
    n = len(aneis[0])
    loops = [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for a, b in zip(aneis, aneis[1:]) for i in range(n)]
    if tras:
        loops.append(list(aneis[0])[::-1])
    if frente:
        loops.append(list(aneis[-1]))
    k.faces(label, cor, loops, mat)


class Focinho:
    """Um focinho comprido: por = [(z, meia largura, embaixo, em cima)...], de trás para a frente. p(z, a) é o ponto da pele (a em graus: 0 = o lado
    direito, 90 = em cima), para pintar os buracos e plantar os dentes."""

    def __init__(self, por, quina=.78):
        self.por, self.quina = por, quina

    def em(self, z):
        por = self.por
        for a, b in zip(por, por[1:]):
            if z <= b[0]:
                t = max(0.0, (z - a[0]) / (b[0] - a[0]))
                return [a[i] + (b[i] - a[i]) * t for i in range(4)]
        return por[-1]

    def p(self, z, a, folga=0.0):
        z, w, y0, y1 = self.em(z)
        a = math.radians(a)
        return ((w + folga) * sg(math.cos(a), self.quina), (y0 + y1) / 2 + ((y1 - y0) / 2 + folga) * sg(math.sin(a), self.quina), z)

    def pele(self, k, label, cor, n=10, mat="", gira=18.0, **kw):
        casco(k, label, cor, [[self.p(z[0], gira + 360 * i / n) for i in range(n)] for z in self.por], mat, **kw)

    def buraco(self, k, label, cor, za, folga=.05):
        """Uma mancha colada na pele: o contorno em (z, a); anti-horário para quem olha de fora."""
        k.faces(label, cor, [[self.p(z, a, folga) for z, a in za]])


def espinho(k, label, cor, pos, ponta, r, seg=5, mat=""):
    """Um dente, uma garra ou uma ponta: um cone de `pos` até `ponta`, sem a tampa de trás."""
    A, B = Vector(pos), Vector(ponta)
    d = (B - A).normalized()
    s = d.cross(Vector((0, 0, 1)))
    s = (s if s.length > .1 else d.cross(Vector((1, 0, 0)))).normalized()
    t = d.cross(s)
    an = [A + (s * math.cos(2 * math.pi * i / seg) + t * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
    k.faces(label, cor, [[tuple(an[i]), tuple(an[(i + 1) % seg]), tuple(B)] for i in range(seg)], mat)


def folha(k, label, cor, loops, mat=""):
    """Folhas finas (asa, fita, aleta), vistas dos dois lados. Uma chamada por lado: na mesma, o pincel acha que é a mesma face duas vezes e joga a segunda
    fora, e no jogo o avesso é um buraco. O quadro torto é cortado na mesma diagonal dos dois lados, senão um lado passa na frente do outro."""
    tri = [t for o in loops for t in ([o[:3], [o[0], o[2], o[3]]] if len(o) == 4 else [o])]
    k.faces(label, cor, tri, mat)
    k.faces(label, cor, [o[::-1] for o in tri], mat)


def fundo_da_tampa(k, pos, label, cor, r, seg):
    """O lado de baixo da tampa de uma luminária: o vidro é transparente, e sem ele quem olha de baixo veria o teto através da tampa."""
    x, y, z = pos
    k.faces(label, cor, [[(x + r * math.cos(2 * math.pi * i / seg), y, z + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]])


def cano(k, label, cor, pontos, raios, seg=6, pontas=(False, False), mat="", achata=1.0):
    """Um tubo de raio variável por uma linha de pontos, aberto (a ponta que a peça vizinha tapa não gasta triângulo); pontas: quais fecham, num bico
    curto. achata: a grossura no outro sentido. Devolve os anéis, para quem for colar alguma coisa nele."""
    ps = [Vector(p) for p in pontos]
    rs = list(raios) if isinstance(raios, (list, tuple)) else [raios] * len(ps)
    ts = [((ps[min(i + 1, len(ps) - 1)] - ps[i]).normalized() + (ps[i] - ps[max(i - 1, 0)]).normalized()).normalized() for i in range(len(ps))]
    n = ts[0].cross(Vector((0, 0, 1)) if abs(ts[0].z) < .9 else Vector((1, 0, 0))).normalized()
    aneis = []
    for p, r, t in zip(ps, rs, ts):
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        aneis.append([tuple(p + (n * math.cos(2 * math.pi * i / seg) + b * math.sin(2 * math.pi * i / seg) * achata) * r) for i in range(seg)])
    loops = [[u[i], u[(i + 1) % seg], v[(i + 1) % seg], v[i]] for u, v in zip(aneis, aneis[1:]) for i in range(seg)]
    if pontas[0]:
        bico = tuple(ps[0] - ts[0] * rs[0] * .62)
        loops += [[aneis[0][(i + 1) % seg], aneis[0][i], bico] for i in range(seg)]
    if pontas[1]:
        bico = tuple(ps[-1] + ts[-1] * rs[-1] * .62)
        loops += [[aneis[-1][i], aneis[-1][(i + 1) % seg], bico] for i in range(seg)]
    k.faces(label, cor, loops, mat)
    return aneis


def coluna(k, label, cor, pontos, raios, seg=7, gorda=True, cintura=.58, pontas=(False, False)):
    """A espinha: uma pele só, com um nó gordo em cada vértebra e a cintura entre duas. gorda: o nó tem o meio reto (mais redondo, mais caro)."""
    ps, rs = [Vector(p) for p in pontos], raios
    linha, grossura = [], []
    for i, (p, r) in enumerate(zip(ps, rs)):
        antes = (p - ps[i - 1]) if i else (ps[1] - p)
        depois = (ps[i + 1] - p) if i + 1 < len(ps) else antes
        if gorda:
            linha += [p - antes * .24, p + depois * .24]
            grossura += [r, r]
        else:
            linha.append(p)
            grossura.append(r)
        if i + 1 < len(ps):
            linha.append(p.lerp(ps[i + 1], .5))
            grossura.append((r + rs[i + 1]) / 2 * cintura)
    cano(k, label, cor, linha, grossura, seg, pontas)


def crista(k, label, cor, p, d, r, alto, larg=.8):
    """A lâmina nas costas de uma vértebra, inclinada para trás: duas faces e as duas pontas. d: para onde a coluna anda."""
    p, d = Vector(p), Vector(d).normalized()
    lado = d.cross(Vector((0, 1, 0))).normalized()
    cima = lado.cross(d)
    b = [p + cima * r * .5 + d * larg * u + lado * r * .34 * v for u, v in ((-.5, -1), (.5, -1), (.5, 1), (-.5, 1))]
    t = [p + cima * (r * .8 + alto) + d * larg * u for u in (.15, .62)]
    q = [tuple(x) for x in b + t]
    k.faces(label, cor, [[q[0], q[1], q[5], q[4]][::-1], [q[2], q[3], q[4], q[5]][::-1], [q[1], q[2], q[5]][::-1], [q[3], q[0], q[4]][::-1]])


def olhos(c, g, a, r, humor="", n=8):
    """Os olhos de uma Casca com o branco na cor do dente e a pálpebra na da madeira: a sala tem um limite de cores."""
    kg, ka = math.degrees(1 / c.r[0]), math.degrees(1 / c.r[1])
    for s in (-1, 1):
        c.disco("Dente", DENTE, s * g, a, r, r * 1.12, 1.05, n)
        c.disco("Mascara", TINTA, s * g, a, r * .5, r * .56, 1.062, 7)
        if humor:
            den, fora = {"bravo": (.05, .62), "sono": (.12, .12)}[humor]  # a altura da pálpebra do lado do nariz e do lado de fora
            corte = lambda x: (den + fora) / 2 + (fora - den) / 2 * x * s / 1.12  # noqa: E731, B023
            arco = [(1.12 * math.cos(math.pi * i / 6), 1.14 * math.sin(math.pi * i / 6)) for i in range(7)]
            topo = [p for p in arco if p[1] > corte(p[0]) + .02]
            c.k.faces("Madeira", MADEIRA, [[c.p(s * g + x * r * kg, a + y * r * 1.12 * ka, 1.13) for x, y in [(1.12, corte(1.12)), *topo, (-1.12, corte(-1.12))]]])


def caramelo(k, s=1.0, humor="", puxa=False, mascara=True, seg=8, rabo=True):
    """O vira-lata caramelo, em pé, de frente para +z, com as patas em y = 0 (uns 3 s de altura). puxa: agachado para trás, de dentes cravados.
    Devolve o pincel da cabeça."""
    q = k.at((0, 0, 0), (0, 0, 0), s)
    g = -16 if puxa else 0
    b = q.at((0, 1.35, 0), (g, 0, 0))
    b.ball("Caramelo", CARAMELO, 1.0, pos=(0, 0, -.15), scale=(.66, .66, 1.2), seg=seg - 1, rings=4)
    b.ball("Dente", DENTE, 1.0, pos=(0, -.08, .62), scale=(.5, .56, .5), seg=6, rings=3)
    zf, zt, yt = (1.5, -.5, 1.0) if puxa else (.62, -.8, 1.2)
    for l in (-1, 1):
        cano(q, "Caramelo", CARAMELO, [(l * .38, 1.3, .5), (l * .46, .16, zf)], [.32, .25], 5, (False, True))
        cano(q, "Caramelo", CARAMELO, [(l * .36, yt, -.7), (l * .54, .16, zt)], [.46, .25], 5, (False, True))
    if rabo:
        cano(q, "Caramelo", CARAMELO, [(0, 1.2, -1.15), (0, 1.9, -1.72), (.1, 2.7, -1.5)], [.2, .19, .12], 4, (False, True))
    h = q.at((0, 2.2, .98), (-6 if puxa else 0, 0, 0))
    c = Casca(h, .76, .7, .68)
    c.bola("Caramelo", CARAMELO, seg, 5)
    h.ball("Dente", DENTE, 1.0, pos=(0, -.2, .62), scale=(.42, .33, .52), seg=6, rings=3)
    h.ball("Mascara", TINTA, 1.0, pos=(0, -.02, 1.1), scale=(.19, .14, .12), seg=5, rings=2)
    if mascara:
        c.mascara(a=14, h=20, ate=84, n=6, no=False)
    olhos(c, 27, 15, .2, humor)
    for l, y, g in ((-1, .72, 26), (1, .4, 62)):  # uma orelha em pé e a outra caída
        h.ball("Orelha", MADEIRA, 1.0, pos=(l * (.5 if l < 0 else .7), y, -.08), rot=(0, 0, -l * g), scale=(.24, .44, .12), seg=5, rings=2)
    roda(h.at((0, -.74, -.1), (14, 0, 0)), "Lenco", VERMELHO, [(.3, -.16), (.66, .04), (.36, .26)], 7)
    return h


# ------------------------------------------------------------------------------------------------- o telhado
CABECA, GIRO, GRANDE = (-2.1, 9.9, 3.7), (20, -46, 5), 1.12  # onde a cabeça se prende e para onde ela olha: a rua e quem chega da praça
JUNTA = (0, -1.0, -.3)  # o eixo da mandíbula, no frame da cabeça
CARA = Focinho([(.2, 1.95, -.85, 2.0), (1.6, 1.68, -.98, 1.86), (3.0, 1.4, -1.02, 1.62), (4.3, 1.34, -1.02, 1.62), (5.25, 1.06, -.92, 1.3), (5.65, .52, -.52, .72)])
QUEIXO = Focinho([(-.7, 1.55, -.7, .3), (1.2, 1.52, -.88, .22), (3.3, 1.22, -.88, .12), (4.6, 1.02, -.82, .1), (5.25, .5, -.5, .0)])


def caveira(m, F):
    h = F.at(CABECA, GIRO, GRANDE)
    c = Casca(h, 2.3, 2.15, 1.9, pos=(0, 1.5, -.25))
    c.bola("Osso", OSSO, 10, 5)
    CARA.pele(h, "Osso", OSSO, n=9, gira=10, tras=False)
    c.mascara(a=24, h=21, ate=104, n=8)
    c.olhos(g=27, a=25, r=.78, olha=(-.2, -.35), pupila=.48, n=11, humor="bravo", palpebra=OSSO2)
    for l in (-1, 1):
        def mancha(za, l=l):
            pts = [CARA.p(z, a if l > 0 else 180 - a, .06) for z, a in za]
            z, a = sum(p[0] for p in za) / len(za), sum(p[1] for p in za) / len(za)
            meio = CARA.p(z, a if l > 0 else 180 - a, .14)
            h.faces("Fundo", ESCURO, [[pts[i], pts[(i + 1) % len(pts)], meio][::l] for i in range(len(pts))])

        mancha([(1.72, -14), (2.1, -33), (2.75, -36), (3.2, -18), (3.1, 8), (2.62, 31), (2.02, 22)][::-1])  # o buraco da bochecha
        mancha([(4.25, 32), (4.62, 20), (5.02, 28), (4.95, 46), (4.5, 52)][::-1])  # a narina
        for z, t in ((1.35, .8), (2.3, 1.15), (3.25, .85), (4.15, 1.15), (4.95, .8)):
            x, y, zz = CARA.p(z, -52)
            espinho(h, "Dente", DENTE, (l * x * .92, y + .12, zz), (l * x * .92, y - t, zz + .1), .42)
    espinho(h, "Dente", DENTE, (.02, -.74, 5.3), (.02, -1.6, 5.5), .4)
    # a mandíbula, aberta, com o dente de ouro
    j = h.at(JUNTA, (19, 0, 0))
    QUEIXO.pele(j, "Queixo", OSSO, n=8)
    for l in (-1, 1):
        for z, t in ((1.8, .7), (2.8, .95), (3.8, .75), (4.6, .85)):
            x, y, zz = QUEIXO.p(z, 50)
            ouro = l < 0 and z == 3.8
            espinho(j, "Queixo", OURO if ouro else DENTE, (l * x * .9, y - .14, zz), (l * x * .9, y + t, zz + .1), .38, mat=METAL if ouro else "")
    return h


def costelas(F, p, d, larg, alto, r=.34):
    """Um par de costelas: nasce da vértebra p, abre e se fecha na barriga. d: para onde a coluna anda."""
    p, d = Vector(p), Vector(d).normalized()
    lado = d.cross(Vector((0, 1, 0))).normalized()
    baixo = -lado.cross(d)
    for l in (-1, 1):
        pts = [p + lado * l * larg * x + baixo * alto * y for x, y in ((.2, .0), (.86, .14), (1.0, .5), (.7, .88), (.0, 1.0))]
        cano(F, "Osso", OSSO, pts, [r, r * 1.2, r * 1.1, r, r * .8], 3)


def perna(F, pontos, giro, perto=True):
    """Da bacia ao pé: o osso da coxa, o da canela, o do pé e os dedos com garra."""
    quadril, joelho, tornozelo, pe = [Vector(p) for p in pontos]
    n = 6 if perto else 5
    cano(F, "Osso", OSSO, [quadril, quadril.lerp(joelho, .5), joelho], [1.2, .66, 1.0], n, (True, True))
    cano(F, "Osso", OSSO, [joelho, joelho.lerp(tornozelo, .4), tornozelo], [.74, .5, .5], n)
    cano(F, "Osso", OSSO, [tornozelo, Vector((pe.x, .36, pe.z))], [.62, .74], n, (True, False))  # o calcanhar entra no telhado: a boca do osso não aparece
    q = F.at((pe.x, 0, pe.z), (0, giro, 0))
    for g in (-32, 0, 32) if perto else (0,):
        t = q.at((0, 0, 0), (0, g, 0))
        cano(t, "Osso", OSSO, [(0, .7, .0), (0, .92, 1.3), (0, .55, 2.2)], [.5, .52, .44], 4)
        espinho(t, "Dente", DENTE, (0, .56, 2.15), (0, .3, 3.2), .47, 4)  # os mesmos quatro lados do dedo: a garra fecha a ponta dele


def braco(F, ombro, cotovelo, mao):
    """O bracinho de tiranossauro: dois ossinhos e duas garras."""
    cano(F, "Osso", OSSO, [ombro, cotovelo, mao], [.36, .34, .28], 5, (False, True))
    m = Vector(mao)
    d = (m - Vector(cotovelo)).normalized()
    for z in (-.22, .22):
        espinho(F, "Dente", DENTE, m + Vector((0, 0, z)), m + d * .85 + Vector((0, -.35, z * 1.6)), .24, 4)


def telhado():
    m = nk.telhado(LOJA)
    F = rua(m)
    h = F.at(CABECA, GIRO, GRANDE)
    eixo = (h.M.to_3x3() @ Vector((1, 0, 0))).normalized()
    m.spin("Queixo", tuple(h.spot(*JUNTA)), tuple(eixo))
    caveira(m, F)
    # o pescoço, as costas e a bacia; depois o rabo, até a boca do caramelo
    costas = [(-1.75, 11.65, 2.7), (-.2, 13.1, 1.0), (1.5, 13.4, .3), (3.2, 12.8, -.2), (4.8, 11.9, -.6), (6.3, 10.9, -.9)]
    coluna(F, "Osso", OSSO, costas, [1.15, 1.25, 1.32, 1.32, 1.28, 1.45], 6, gorda=False, cintura=.62, pontas=(False, True))  # a bacia fecha por dentro do rabo
    rabo = [costas[-1], (8.3, 10.0, -.9), (10.15, 8.8, -.1), (11.05, 6.95, 1.4), (10.55, 4.95, 3.2), (9.0, 3.45, 4.4), (7.3, 2.3, 4.95)]
    coluna(F, "Osso", OSSO, rabo, [1.0, 1.05, .95, .85, .73, .6, .44], 5, gorda=False, cintura=.64, pontas=(False, True))
    linha = costas + rabo[1:4]
    for i, alto in ((1, .9), (2, 1.25), (3, 1.35), (4, 1.2), (5, .9), (6, .6)):
        crista(F, "Osso", OSSO, linha[i], Vector(linha[i + 1]) - Vector(linha[i - 1]), 1.2 if i < 6 else .85, alto, 1.0)
    d = (.86, -.42, -.25)
    for p, larg, alto in (((1.6, 13.1, .3), 2.5, 5.4), ((3.2, 12.5, -.2), 2.6, 5.7), ((4.8, 11.6, -.6), 2.2, 4.7)):
        costelas(F, p, d, larg, alto)
    cano(F, "Osso", OSSO, [(-.4, 8.1, 1.3), (1.9, 7.55, .6), (4.6, 7.0, -.5)], [.52, .62, .4], 5, (True, True))  # o osso do peito
    braco(F, (2.2, 11.0, 2.5), (2.5, 9.5, 3.7), (.95, 9.0, 4.5))  # os bracinhos, de que ele tem vergonha
    braco(F, (1.0, 10.8, -1.7), (.9, 9.2, -1.6), (-.5, 8.7, -.9))
    perna(F, ((6.3, 10.5, .5), (4.3, 6.9, 3.4), (6.0, 3.5, 3.0), (5.4, .95, 5.0)), -16)
    perna(F, ((7.0, 10.3, -2.0), (7.0, 6.2, -.6), (8.0, 3.2, -2.0), (7.8, .9, -1.0)), 10, False)
    caramelo(F.at((9.75, -.02, 5.0), (0, -88, 0), 1.12), puxa=True, humor="bravo", seg=7)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a fachada
CAMADAS = ((0.0, ESCURO), (1.15, TERRA), (2.35, BARRO))  # o barranco cortado: de baixo para cima


def onda(u, fase=0.0, alto=.16):
    """A linha de uma camada de terra."""
    return alto * (math.sin(u * .62 + fase) + .55 * math.sin(u * 1.45 + fase * 2.3))


def camada(k, label, cor, u0, u1, y0, y1, n, z0=.0, sai=.12, fase=0.0, fase1=None, alto=.16, reta=(False, False)):
    """Uma camada de terra na parede: a barriga arredondada entre duas linhas tortas. reta: a beirada de baixo ou a de cima sem onda."""
    us = passo(u0, u1, n)
    baixo = [0 if reta[0] else onda(u, fase, alto) for u in us]
    cima = [0 if reta[1] else onda(u, fase + 1.7 if fase1 is None else fase1, alto) for u in us]
    tiras = [[(u, y0 + a, z0) for u, a in zip(us, baixo)], [(u, y0 + a + (y1 - y0) * .22, z0 + sai) for u, a in zip(us, baixo)],
             [(u, y1 + b - (y1 - y0) * .16, z0 + sai) for u, b in zip(us, cima)], [(u, y1 + b, z0) for u, b in zip(us, cima)]]
    k.faces(label, cor, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(tiras, tiras[1:]) for i in range(n)])


def relevo(k, label, cor, pontos, raios, z=0.0, alto=.8, mat="", cores=None):
    """Um cordão meio enterrado na parede, por uma linha de pontos (x, y): só a barriga de fora, virada para +z. cores: [(rótulo, cor)...] que se
    alternam, um gomo de cada."""
    n = len(pontos)
    rs = list(raios) if isinstance(raios, (list, tuple)) else [raios] * n
    linhas = []
    for i, ((x, y), r) in enumerate(zip(pontos, rs)):
        (xa, ya), (xb, yb) = pontos[max(0, i - 1)], pontos[min(n - 1, i + 1)]
        d = math.hypot(xb - xa, yb - ya) or 1
        nx, ny = -(yb - ya) / d, (xb - xa) / d  # à esquerda de quem anda
        linhas.append([(x + nx * r * t, y + ny * r * t, z + r * alto * h) for t, h in ((-1, 0), (-.55, .85), (.55, .85), (1, 0))])
    gomos = [[[p[j], q[j], q[j + 1], p[j + 1]] for j in range(3)] for p, q in zip(linhas, linhas[1:])]
    tons = cores or [(label, cor)]
    for i, (rotulo, tom) in enumerate(tons):
        k.faces(rotulo, tom, [o for g in gomos[i::len(tons)] for o in g], mat)


def chapa(k, label, cor, contorno, fundo, borda=0.0, z=0.0, mat=""):
    """Um contorno (x, y) em relevo, virado para +z, com a beirada chanfrada e sem as costas."""
    fk.junta(k.m, label, cor, fk.shape_placa, k.M @ lp.place((0, 0, z)), mat, contorno=nk.ccw(contorno), fundo=fundo, borda=borda, costas=False)


def amonite(k, label, cor, r, voltas=2.0, n=12, giro=0.0, grosso=.27, cor2=None, z=0.0, cores=None):
    """O caracol de pedra meio enterrado, de frente para +z: o cordão se enrola e engorda para fora. cor2: (rótulo, cor) do miolo, que se vê nos vãos."""
    pts, rs = [], []
    total = round(voltas * n)
    for i in range(total + 1):
        t = i / total
        a = math.radians(giro) - 2 * math.pi * voltas * t
        rr = r * (.07 + (1 - .07 - grosso) * t)
        pts.append((rr * math.cos(a), rr * math.sin(a)))
        rs.append(r * grosso * (.34 + .66 * t))
    if cor2:
        k.decal(*cor2, oval(r * .6, r * .6, 10), z=z + .02)
    relevo(k, label, cor, pts, rs, z, alto=1.0, cores=cores)
    k.dome(label, cor, rs[-1] * .98, rs[-1] * .85, pos=(*pts[-1], z), rot=(90, 0, 0), seg=6, rings=1)


def costelao(F, s, u, base=.1, topo=10.9, abre=.5, w=1.05, r=.46, n=6, pe=.82):
    """Uma costela gigante em pé, encostada na parede: nasce no chão, abre para o lado e volta para a marquise."""
    pts = [(s * (u + abre * math.sin(math.pi * t) ** .9), base + (topo - base) * t, w * (.62 + .5 * math.sin(math.pi * t))) for t in (0, .16, .36, .6, .82, 1)]
    cano(F, "Osso", OSSO, pts, [r * 1.25, r * .92, r * .86, r * .84, r * .9, r * 1.05], n, (False, False))
    if pe:  # o nó da ponta, no chão
        for d in (-1, 1):
            F.dome("Osso", OSSO, r * 1.18, r * 1.2, pos=(s * u + d * r * pe, r * 1.2, .55), rot=(90, 0, 0), seg=8, rings=2)


def peixe_de_pedra(k, s=1.0):
    """O peixe fóssil, de lado, nadando para +x: a caveira, a espinha com as costelas e o rabo. Uns 6,4 s de comprimento."""
    q = k.at((0, 0, 0), (0, 0, 0), s)
    relevo(q, "Osso", OSSO, [(-2.3, .05), (-.6, -.05), (1.3, 0)], [.1, .13, .17], alto=1.1)
    for i in range(6):
        x, h = -1.95 + i * .56, .34 + .5 * math.sin(math.pi * (i + 1.2) / 7.4)
        for l in (-1, 1):
            relevo(q, "Osso", OSSO, [(x, l * .05), (x - .22, l * h)][::l], [.09, .06][::l], alto=1.2)
    chapa(q, "Osso", OSSO, [(1.15, -.62), (1.9, -.66), (2.75, -.28), (2.35, -.08), (2.85, .1), (2.0, .62), (1.2, .66), (.95, .0)], .24, .1)
    q.decal("Fundo", ESCURO, oval(.17, .19, 7, 1.75, .22), z=.26)
    chapa(q, "Osso", OSSO, [(-2.2, .0), (-3.3, .86), (-2.85, .05), (-3.3, -.78)], .2, .07)


def fachada():
    m = nk.fachada(LOJA)
    F = rua(m)
    fk.parede(m, BARRO)
    w = fk.FUNDO - .1
    for s in (-1, 1):  # as camadas de terra embaixo das vitrines
        a, b = sorted((s * 5.9, s * 18.0))
        camada(F, "Fundo", ESCURO, a, b, 0, 1.05, 7, w, .3, fase=s, reta=(True, False))
        camada(F, "Terra", TERRA, a, b, 1.05, 2.0, 7, w, .24, fase=s + 1.7, fase1=s * 2.2)
    fk.vitrine(m, TURQUESA2, canto=1.5, passos=3, peitoril=OSSO2)
    fk.portal(m, ESCURO)
    fk.cornija(m, OSSO2)
    for s in (-1, 1):
        costelao(F, s, 5.8, abre=.3, w=1.1, pe=.55)  # longe do vão da porta
        costelao(F, s, 17.1, abre=.42, w=1.0)
    amonite(F.at((12.6, 1.3, w + .22)), "Areia", AREIA, 1.2, voltas=1.75, n=11, giro=200)
    peixe_de_pedra(F.at((-11.6, 1.3, w + .22), (0, 0, 3)), 1.0)
    for u, v, r in ((8.4, .62, .34), (9.6, .5, .24), (15.6, .66, .3), (-16.4, .6, .32), (-6.9, .55, .26)):
        F.dome("Peitoril", OSSO2, r, r * .7, pos=(u, v, w + .24), rot=(90, 0, 0), scale=(1.25, 1, 1), seg=7, rings=1)
    # a marquise: a boca do bicho, com uma fileira de dentes
    dentes = lambda i, meia: [(meia * .92 * x, -.62 * y) for x, y in ((-1, 0), (-.78, .72), (-.6, .72), (-.36, .05), (-.24, .05), (-.08, 1), (.1, 1), (.26, .05), (.38, .05), (.6, .72), (.78, .72), (1, 0))]  # noqa: E731
    fk.toldo(m, [TURQUESA, TURQUESA2], 11, perfil=fk.quarto(3), nomes=("Toldo", "Toldo2"))
    for s in (-1, 1):
        for i in range(5):
            u = s * (12.75 + i * 1.02)
            espinho(F, "Dente", DENTE, (u, 11.5, 2.4), (u, 10.22, 2.48), .52, 6)
    # o nome, numa laje de pedra lascada
    w1 = fk.PLACA_W
    laje = [(-11.95, -.8), (-11.2, -1.3), (-3.8, -1.18), (4.6, -1.3), (11.3, -1.26), (12.0, -.5), (11.6, .55), (11.5, 1.2), (4.4, 1.3), (-3.6, 1.18), (-11.2, 1.3), (-11.7, .5)]
    fk.placa(m, "Terra", TERRA, soft(laje, .25, 1), w1 - .45, w1, borda=.12, pos=(0, fk.PLACA_V))
    nk.nome(m, "OSSO DURO", "HARD BONE", "LuckiestGuy-Regular", 1.74, DENTE, ESCURO, largura=17.4, estica=1.22, espaco=1.06, pos=(0, -.02), fundo=.3, recuo=.1, grossura=0, tol=.024, tol_borda=.08,
            pulo=lambda i: ((.07, 3), (-.06, -4), (.05, 2), (-.05, 4), (.06, -3))[i % 5])
    P = F.at((0, fk.PLACA_V, w1))
    amonite(P.at((-10.4, 0, 0)), "Areia", AREIA, .98, voltas=1.6, n=10, giro=40)
    chapa(P.at((10.45, 0, 0), (0, 0, 40)), "Osso", OSSO, osso(2.3, .25, .37, 3), .3, .1)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a sala
CHAO, CHAO2 = rgb(222, 166, 106), rgb(190, 130, 78)
MADEIRA, MADEIRA2, TABUA = rgb(156, 98, 56), rgb(112, 68, 42), rgb(196, 134, 78)
PALHA, LONA = rgb(238, 190, 92), rgb(226, 190, 132)
# a terra das paredes de dentro é mais clara que a da rua: na luz do jogo, embaixo do telhado, ela escurece bastante
P_ARENITO, P_BARRO, P_TERRA, P_BASE = rgb(238, 184, 118), rgb(210, 120, 68), rgb(174, 90, 56), rgb(128, 68, 50)
CAMADA = ((2.2, .62), (4.7, .42), (7.6, .22))  # onde cada camada de terra acaba e quanto ela sai da parede (a de cima é o arenito, rente)
CORES = (("Base", P_BASE), ("Terra", P_TERRA), ("Barro", P_BARRO), ("Arenito", P_ARENITO))


def torta(u, i):
    """A linha torta entre duas camadas, contínua nas três paredes."""
    return .26 * math.sin(u * .47 + 2.1 * i) + .15 * math.sin(u * .93 + 4.0 * i + 1)


def barranco(k):
    """As paredes são o corte da terra: quatro camadas, cada uma mais para dentro que a de baixo."""
    for lado, a, b, s0, n in (("esq", Z0, Z1, -Z1, 9), ("fundo", -X, X, X, 12), ("dir", -Z1, -Z0, 2 * X + Z1, 9)):
        w, us = parede(k, lado), passo(a, b, n)
        linha = [[y + torta(u + s0, i) for u in us] for i, (y, _) in enumerate(CAMADA)]
        fundos = [d for _, d in CAMADA] + [.05]
        for i, (label, cor) in enumerate(CORES):
            z = fundos[i]
            if i == 0:
                w.faces(label, cor, [[(a, 0, z), (b, 0, z)] + [(u, y, z) for u, y in list(zip(us, linha[0]))[::-1]]])
            elif i == 3:
                w.faces(label, cor, [[(us[j], linha[2][j] + .1, z), (us[j + 1], linha[2][j + 1] + .1, z), (us[j + 1], H, z), (us[j], H, z)] for j in range(n)])
            else:
                w.faces(label, cor, [[(us[j], linha[i - 1][j] + .2, z), (us[j + 1], linha[i - 1][j + 1] + .2, z), (us[j + 1], linha[i][j + 1], z), (us[j], linha[i][j], z)] for j in range(n)])
            if i < 3:  # o degrau
                w.faces(label, cor, [[(us[j], linha[i][j], z), (us[j + 1], linha[i][j + 1], z), (us[j + 1], linha[i][j + 1] + .2, fundos[i + 1] - .02), (us[j], linha[i][j] + .2, fundos[i + 1] - .02)] for j in range(n)])


def pedras(w, lista, z=.6):
    for u, y, r in lista:
        w.dome("Pedra", CHAO2, r, r * .55, pos=(u, y, z), rot=(90, 0, 17 * u), scale=(1.3, 1, 1), seg=7, rings=1)


def corredor(k, s=1.0, ladrao=True):
    """Um dinossauro fóssil correndo para +x, em relevo: o ladrão vai de máscara, com o saco de dinheiro na boca; o guarda, de quepe e apito."""
    q = k.at((0, 0, 0), (0, 0, 0), s)
    linha = [(-6.3, 1.5), (-5.2, 1.75), (-4.0, 1.65), (-2.8, 1.25), (-1.6, .95), (-.3, 1.05), (.9, 1.4), (1.9, 1.95), (2.6, 2.75), (3.1, 3.5)]
    grosso = [.12, .2, .26, .32, .42, .4, .38, .36, .33, .3]
    pts, rs = [], []
    for i, (p, r) in enumerate(zip(linha, grosso)):  # nó e cintura
        pts.append(p)
        rs.append(r)
        if ladrao and i + 1 < len(linha):
            o = linha[i + 1]
            pts.append(((p[0] + o[0]) / 2, (p[1] + o[1]) / 2))
            rs.append((r + grosso[i + 1]) / 2 * .55)
    relevo(q, "Osso", OSSO, pts, rs, alto=1.2)
    for x, y, h in ((-.7, .8, 1.25), (.05, .95, 1.6), (.8, 1.15, 1.7), (1.5, 1.5, 1.45)):  # as costelas
        relevo(q, "Osso", OSSO, [(x, y), (x + .42, y - h * .35), (x + .34, y - h * .8), (x - .1, y - h)], [.13, .15, .14, .09], alto=1.2)

    def membro(ps, r):
        for (a, b), g in zip(zip(ps, ps[1:]), r):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            relevo(q, "Osso", OSSO, [a, m, b], [g * 1.25, g * .8, g * 1.25], alto=1.2)
            q.dome("Osso", OSSO, g * 1.35, g * 1.2, pos=(*b, 0), rot=(90, 0, 0), seg=6, rings=1)

    membro([(-1.5, .7), (.55, -.6), (-.1, -2.0)], [.34, .24])
    membro([(-1.7, .7), (-2.3, -.9), (-4.1, -.9)], [.34, .24])
    for (x, y), g in (((-.1, -2.0), -6), ((-4.1, -.9), -112)):  # os pés
        chapa(q.at((x, y, .0), (0, 0, g)), "Osso", OSSO, [(-.3, .22), (-.32, -.24), (.35, -.46), (.95, -.5), (.62, -.2), (1.3, -.04), (.66, .12), (.95, .4), (.3, .34)], .26, .1)
    membro([(1.75, 1.0), (2.45, .35)], [.15])
    relevo(q, "Osso", OSSO, [(2.45, .35), (3.05, .62)], [.13, .06], alto=1.2)
    # a caveira e a mandíbula
    c = q.at((3.05, 3.5, .0), (0, 0, -8))
    chapa(c, "Osso", OSSO, [(-.75, -.3), (.2, -.62), (2.7, -.55), (3.25, -.2), (3.15, .35), (2.3, .72), (1.3, .95), (.5, 1.3), (-.4, 1.1), (-.85, .5)], .46, .16)
    c.decal("Fundo", ESCURO, [(1.35, .0), (1.95, -.12), (1.75, .42)], z=.48)
    c.decal("Fundo", ESCURO, oval(.13, .1, 6, 2.75, .2), z=.48)
    for x in (.75, 1.2, 1.65, 2.1, 2.55):
        c.decal("Dente", DENTE, [(x - .19, -.5), (x + .19, -.5), (x + .02, -.98)], z=.3)
    j = c.at((-.3, -.5, 0), (0, 0, -17))
    chapa(j, "Osso", OSSO, [(-.3, .1), (.1, -.3), (2.5, -.34), (2.95, -.05), (2.6, .08), (.6, .12)], .34, .12)
    if ladrao:
        c.decal("Mascara", TINTA, [(-.86, .22), (.1, .08), (1.15, .3), (1.2, .66), (.1, .94), (-.8, .78)], z=.485)
        c.decal("Mascara", TINTA, [(-.75, .5), (-1.75, 1.05), (-1.5, .5)], z=.1)
        c.decal("Mascara", TINTA, [(-.75, .5), (-1.5, .4), (-1.7, -.12)], z=.1)
        c.decal("Dente", DENTE, oval(.28, .27, 9, .5, .5), z=.51)
        c.decal("Mascara", TINTA, oval(.13, .14, 7, .6, .48), z=.53)
    else:
        c.decal("Fundo", ESCURO, oval(.34, .36, 9, .38, .34), z=.485)
        c.decal("Dente", DENTE, oval(.2, .2, 8, .44, .34), z=.505)
        c.decal("Mascara", TINTA, oval(.09, .1, 6, .52, .34), z=.525)
        chapa(c, "Quepe", TURQUESA2, [(-.75, .98), (.95, .98), (1.3, 1.62), (.3, 2.02), (-.95, 1.7)], .42, .1, z=.12)
        c.decal("Mascara", TINTA, [(-.75, .92), (1.0, .92), (1.6, .72), (1.0, 1.16), (-.75, 1.16)], z=.55)
        c.decal("Ouro", OURO, oval(.18, .2, 6, .25, 1.5), z=.56)
    return c


def saco_fossil(k):
    """O saco que ele levava, com o cifrão, e as moedas que caíram no caminho."""
    k.dome("Saco", CHAO2, 1.5, .62, rot=(90, 0, 0), scale=(1, 1, 1), seg=11, rings=2)
    chapa(k, "Saco", CHAO2, [(-.42, 1.25), (.42, 1.25), (.75, 2.15), (.2, 1.95), (-.15, 2.2), (-.7, 2.05)], .4, .1)
    chapa(k, "Lenco", VERMELHO, [(-.55, 1.2), (.55, 1.2), (.5, 1.5), (-.5, 1.5)], .5, .08)
    relevo(k, "Ouro", OURO, [(.5, .4), (.26, .68), (-.22, .68), (-.48, .36), (-.24, .06), (.24, -.08), (.48, -.4), (.22, -.7), (-.26, -.7), (-.5, -.42)], .13, z=.58, alto=.4)
    for v in (.94, -.94):
        relevo(k, "Ouro", OURO, [(0, v - .17), (0, v + .17)], .12, z=.5, alto=.5)


def fundo_da_sala(k):
    """A parede do fundo guarda o primeiro assalto da história, virado pedra."""
    p = parede(k, "fundo")
    corredor(p.at((9.6, 7.1, .2), (0, 0, 2)), 1.0)
    saco_fossil(p.at((15.0, 7.55, .3), (0, 0, -10)))
    corredor(p.at((-6.2, 8.15, .1), (0, 0, -3)), .7, ladrao=False)
    for u, y, g in ((3.0, 6.3, 0), (2.2, 9.6, 30), (4.3, 10.2, 60), (-.6, 7.4, 10)):
        p.dome("Ouro", OURO, .34, .12, pos=(u, y, .2), rot=(90, 0, g), seg=8, rings=1)
    amonite(p.at((-13.9, 10.0, .06)), "Lona", LONA, 1.35, voltas=1.75, n=10, giro=120, cor2=("Terra", P_TERRA))
    pedras(p, ((-6.0, 1.0, .42), (5.6, .9, .4)))


def chao_da_sala(k):
    nk.chao(k, CHAO, "Chao")
    # as tábuas do caminho, da porta ao balcão
    rng = random.Random(4)
    z = .7
    for i in range(8):
        d = rng.uniform(1.25, 1.6)
        g, l = rng.uniform(-2.5, 2.5), 3.45 + rng.uniform(-.25, .25)
        q = k.at((rng.uniform(-.12, .12), 0, z + d / 2), (0, g, 0))
        cor = (("Tabua", MADEIRA), ("Chao2", CHAO2))[i % 2]
        o = rect(2 * l, d - .12)
        t = .15 + .022 * (1 - i % 2)  # as tábuas estão tortas e a ponta de uma passa por cima da outra: na mesma altura, as duas cores piscavam
        q.flat(*cor, o, y=t)
        q.faces(*cor, [[(-l, .03, -d / 2 + .06), (-l, t, -d / 2 + .06), (l, t, -d / 2 + .06), (l, .03, -d / 2 + .06)], [(-l, t, -d / 2 + .06), (-l, .03, -d / 2 + .06), (-l, .03, d / 2 - .06), (-l, t, d / 2 - .06)],
                       [(l, .03, -d / 2 + .06), (l, t, -d / 2 + .06), (l, t, d / 2 - .06), (l, .03, d / 2 - .06)]])
        for sx in (-1, 1):
            q.flat("Fundo", ESCURO, oval(.1, .1, 5, sx * (l - .4), 0), y=t + .022)
        z += d
    # as quadras da escavação, com a corda esticada nas estacas
    for x0, x1, z0, z1 in ((5.2, 14.2, 1.6, 6.4), (-14.2, -5.2, 1.6, 6.4), (6.2, 13.6, 12.6, 21.6), (-13.6, -6.2, 12.6, 21.6)):
        k.flat("Chao2", CHAO2, soft(rect(x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2), .5, 2), y=.06)
        c = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        for (xa, za), (xb, zb) in zip(c, c[1:] + c[:1]):
            d = math.hypot(xb - xa, zb - za)
            q = k.at(((xa + xb) / 2, 0, (za + zb) / 2), (0, -math.degrees(math.atan2(zb - za, xb - xa)), 0))
            q.faces("Corda", DENTE, [[(-d / 2, .2, -.05), (-d / 2, .2, .05), (d / 2, .2, .05), (d / 2, .2, -.05)]])
            roda(k.at((xa, 0, za)), "Tabua", MADEIRA, [(.19, 0), (0, .33)], 4)


def madeirame(k):
    """As escoras da mina: os troncos que seguram a lona e os pés deles, amarrados com corda."""
    for z in ESCORAS:
        cano(k, "Madeira", MADEIRA, [(-X, H - .42, z), (-5, H - .3, z + .12), (6, H - .36, z - .08), (X, H - .42, z)], [.34, .29, .31, .34], 5)
        for l in (-1, 1):
            cano(k, "Madeira", MADEIRA, [(l * 16.52, 0, z), (l * 16.56, 5.6, z + .08), (l * 16.5, H - .5, z)], [.42, .34, .36], 5)
            roda(k.at((l * 16.5, H - 1.05, z), (0, 0, 6 * l)), "Corda", DENTE, [(.45, -.24), (.45, .24)], 5)


ESCORAS = (4.4, 12.9, 22.7)  # onde ficam os troncos do teto


def teto(k):
    """A lona da expedição, listrada, com a barriga caída entre um tronco e o outro; os lampiões penduram nos troncos."""
    linha, zs = [], (Z0, *ESCORAS, Z1)
    for a, b in zip(zs, zs[1:]):
        n = 3 if b - a > 6 else 2
        linha += [(a + (b - a) * i / n, H - .06 - .07 * (b - a) * 4 * (i / n) * (1 - i / n)) for i in range(n)]
    linha.append((Z1, H - .06))
    us = passo(-X, X, 9)
    for i, (u0, u1) in enumerate(zip(us, us[1:])):
        k.faces(*(("Lona", LONA) if i % 2 == 0 else ("Lona2", TURQUESA2)), [[(u0, ya, za), (u1, ya, za), (u1, yb, zb), (u0, yb, zb)] for (za, ya), (zb, yb) in zip(linha, linha[1:])])
    for x, z in ((-8.6, ESCORAS[0]), (8.6, ESCORAS[0]), (-6.3, ESCORAS[1]), (6.3, ESCORAS[1])):
        lampiao(k, (x, H - .6, z))


def lampiao(k, pos, r=.66, fio=.28, seg=6):
    """O lampião de querosene: o gancho, a chaminé, o vidro transparente com a lâmpada acesa dentro e o fundo de lata."""
    globo(k, pos, r, fio, tampa=[(.0, .06), (r * .46, .0), (r * .98, -r * .3), (r * .8, -r * .46)], cor_tampa=TURQUESA2, rotulo="Lampiao", seg=seg, vidro=nk.VIDRO_QUENTE)
    fundo_da_tampa(k, (pos[0], pos[1] - fio - r * .45, pos[2]), "Lampiao", TURQUESA2, r * .8, seg)
    roda(k.at((pos[0], pos[1] - fio - r * 2.0, pos[2])), "Lampiao", TURQUESA2, [(0.0, -r * .28), (r * .78, -r * .2), (r * .7, r * .2)], seg)


def quadro(q, label, cor, w, h, t=.24, z=0.0, alto=.1, quina=.06):
    """As quatro tábuas de uma face de caixote, em pé, viradas para +z, de quina quebrada. O meio da face em (0, 0)."""
    a, b, c = rect(w, h), rect(w - 2 * quina, h - 2 * quina), rect(w - 2 * t, h - 2 * t)
    lados = [(a, z + alto - quina, b, z + alto), (b, z + alto, c, z + alto)]
    q.faces(label, cor, [[(*p[i], zp), (*p[(i + 1) % 4], zp), (*r[(i + 1) % 4], zr), (*r[i], zr)] for p, zp, r, zr in lados for i in range(4)])


def caixote(k, w, h, d, tampa=True, xis=True, osso_pintado=True, lados=(1, 1)):
    """Um caixote de tábua com a base em y = 0, de frente para +z e as costas em z = 0. lados: quais lados se veem (esquerdo, direito)."""
    e = .1
    frente = k.at((0, h / 2, d - e))
    frente.decal("Tabua2", TABUA, rect(w - .2, h - .2))
    quadro(frente, "Madeira", MADEIRA, w, h)
    for s, tem in zip((-1, 1), lados):
        if tem:
            q = k.at((s * (w / 2 - e), h / 2, d / 2), (0, s * 90, 0))
            q.decal("Tabua2", TABUA, rect(d - .2, h - .2))
            quadro(q, "Madeira", MADEIRA, d, h)
    if tampa:
        q = k.at((0, h - e, d / 2), (-90, 0, 0))
        q.decal("Tabua2", TABUA, rect(w - .2, d - .2))
        quadro(q, "Madeira", MADEIRA, w, d)
    if xis:  # a tábua atravessada
        g = math.atan2(h - .5, w - .5)
        q = frente.at((0, 0, .0), (0, 0, math.degrees(g)))
        c = math.hypot(w - .5, h - .5) / 2
        q.faces("Madeira", MADEIRA, [[(-c, -.13, .06), (c, -.13, .06), (c, .13, .06), (-c, .13, .06)], [(-c, .13, .06), (c, .13, .06), (c, .13, 0), (-c, .13, 0)], [(-c, -.13, 0), (c, -.13, 0), (c, -.13, .06), (-c, -.13, .06)]])
    if osso_pintado:
        frente.at((0, 0, 0), (0, 0, 24)).decal("Fundo", ESCURO, osso(min(w, h) * .62, .13, .17, 3), z=.075)


def palha(k, lista, seed=2):
    """Tufos de palha: um monte baixo e as pontas espetadas. lista: [(x, z, raio, altura)...]."""
    rng = random.Random(seed)
    for x, z, r, alto in lista:
        roda(k.at((x, 0, z)), "Palha", LONA, [(r, 0), (r * .8, alto * .5), (0, alto)], 7)
        for i in range(6):
            a = math.radians(60 * i + rng.uniform(-22, 22))
            dx, dz = math.cos(a), math.sin(a)
            p, q = (x + dx * r * .45, alto * .5, z + dz * r * .45), (x + dx * r * rng.uniform(1.15, 1.4), alto * rng.uniform(.45, 1.1), z + dz * r * rng.uniform(1.15, 1.4))
            espinho(k, "Palha", LONA, p, q, .13, 3)


def caixotes(k):
    """O que já foi desenterrado: dois caixotes fechados e um aberto, de onde o caramelo sai com o maior osso que achou."""
    w = parede(k, "dir").at((-17.8, 0, 0))
    caixote(w.at((-2.2, 0, .55), (0, 0, 0)), 2.7, 2.5, 2.0, lados=(1, 0))
    caixote(w.at((-2.15, 2.5, .6), (0, -9, 0)), 1.9, 1.55, 1.7, xis=False)
    q = w.at((1.45, 0, .55))
    caixote(q, 4.2, 1.9, 2.0, tampa=False, osso_pintado=False, lados=(1, 1))
    palha(q.at((0, 1.55, 0)), [(-1.35, 1.0, .8, .75), (-.1, .9, .9, .6), (1.25, 1.1, .85, .7)])
    # o fêmur espetado e uma vértebra
    nk.osso3d(q, "Osso", OSSO, (-1.5, 1.6, .75), (-1.95, 4.0, .55), .24, .34, seg=6, rings=4, pontas=(0, 1))
    # o caramelo, com o osso atravessado na boca
    g = q.at((.7, 1.5, .64))
    h = caramelo(g, .82, humor="sono", rabo=False)
    nk.osso3d(h, "Osso", OSSO, (-1.75, -.5, .84), (1.75, -.26, .84), .2, .3, seg=6, rings=4)


def triceratopo(k):
    """O crânio que não passou pela porta: encostado na parede, com o capacete da doutora num chifre, e alguém espiando de dentro do olho."""
    w = parede(k, "esq").at((17.8, 0, 0))
    n, cy = 13, 2.5
    ang = [math.radians(-28 + 236 * i / n) for i in range(n + 1)]
    anel = lambda rr, z: [(3.3 * rr * math.cos(a), max(.02, cy + 3.05 * rr * math.sin(a)), z) for a in ang]  # noqa: E731
    aneis = [anel(1.02, .55), anel(1.0, 1.0), anel(.86, 1.08), anel(.4, .84)]
    w.faces("Osso", OSSO, [[p[i], p[i + 1], q[i + 1], q[i]] for p, q in zip(aneis, aneis[1:]) for i in range(n)])
    for i in range(0, n + 1, 1):  # os bicos da gola
        a = ang[i]
        x, y, _ = aneis[1][i]
        if y > .5:
            espinho(w, "Dente", DENTE, (x * .96, cy + (y - cy) * .96, .86), (x * 1.13, cy + (y - cy) * 1.15, .98), .3, 4)
    for l in (-1, 1):
        w.at((l * 1.72, 3.85, 1.0), (-8, l * 14, -l * 24)).decal("Tabua2", TABUA, oval(.52, .8, 9), z=.03)
    c = Casca(w, 1.5, 1.55, 1.1, pos=(0, 2.35, 1.1))
    c.bola("Osso", OSSO, 10, 6)
    bico = Focinho([(.0, 1.2, -1.0, .75), (.75, .86, -1.25, .5), (1.35, .5, -1.4, .2), (1.72, .16, -1.52, -.5)], quina=.85)
    b = w.at((0, 1.95, 1.2))
    bico.pele(b, "Osso", OSSO, n=8, gira=22.5, tras=False)
    for l in (-1, 1):
        b.at((l * .36, -.18, 1.32), (0, l * 58, 0)).decal("Fundo", ESCURO, oval(.16, .12, 6), z=.05)
        c.disco("Fundo", ESCURO, l * 38, 13, .46, .42, 1.03, 10, meio=.1)
        cano(w, "Dente", DENTE, [(l * .72, 3.35, 1.45), (l * 1.15, 4.1, 2.0), (l * 1.3, 4.95, 2.0), (l * 1.22, 5.75, 1.8)], [.44, .35, .22, .06], 6)
        roda(w.at((l * .78, 3.42, 1.5), (30, 0, -l * 26)), "Tabua2", TABUA, [(.5, -.12), (.56, .06), (.42, .18)], 7)
    espinho(b, "Dente", DENTE, (0, .28, .85), (0, 1.15, 1.25), .3, 6)
    for x in (-.12, .14):  # os olhinhos de quem se escondeu lá dentro
        o = c.k.at(c.p(-38 + x * 60, 13, 1.16), (-6, -38, 0))
        o.decal("Dente", DENTE, oval(.13, .15, 7), z=0)
        o.decal("Mascara", TINTA, oval(.06, .07, 5, .03, -.02), z=.02)
    capacete(w.at((1.27, 5.55, 1.82), (-6, 20, -20)), .95)


def capacete(k, s=1.0, cor=None):
    """O capacete de explorador: a copa, a faixa e a aba caída. Base da copa em y = 0."""
    q = k.at((0, 0, 0), (0, 0, 0), s)
    roda(q, "Lona", cor or LONA, [(.62, -.16), (1.14, -.3), (1.12, -.2), (.72, .06), (.64, .42), (0, .78)], 9, sz=1.12)
    roda(q, "Lampiao", TURQUESA2, [(.78, .0), (.76, .2)], 9, sz=1.12)


def mao(q, r=.55):
    """A mão pintada na parede da caverna."""
    dedos = [(-46, .8), (-18, 1.0), (4, 1.06), (26, .98)]
    pts = []
    for a, c in dedos[::-1]:
        for x, y in ((r * .15, r * .5), (r * .11, r * 1.15 * c), (-r * .11, r * 1.15 * c), (-r * .15, r * .5)):
            t = math.radians(-a)
            pts.append((x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)))
    q.decal("Terra", P_TERRA, [(-r * .3, -r * .55), (r * .3, -r * .55), (r * .5, -r * .1), (r * .98, r * .2), (r * .9, r * .4), (r * .5, r * .25)] + pts + [(-r * .5, -r * .1)])


def pinturas(k):
    """A história do mundo, na parede: do ovo à coxinha; do outro lado, o ladrão do saco e o guarda de quepe."""
    w = parede(k, "dir").at((0, 0, .07))
    cor = ("Terra", P_TERRA)
    # o ovo, o dinossauro, a galinha e a coxinha, da esquerda para a direita
    y = 9.35
    w.decal(*cor, oval(.6, .8, 10, -11.65, y), z=0)
    w.decal("Arenito", P_ARENITO, [(-12.15 + x, y + v) for x, v in ((0, .1), (.25, -.14 + .28), (.45, -.14), (.7, .14), (.95, .1), (.7, .34), (.45, .06), (.25, .34))][::1], z=.02)
    dino = [(-1.5, .3), (-.75, .15), (-.55, -.25), (-.6, -1.05), (-.2, -1.05), (-.15, -.4), (.15, -.35), (.15, -1.05), (.55, -1.05), (.5, -.2), (.72, .35), (.72, .55), (1.35, .55), (1.4, .8), (1.0, 1.15), (.45, 1.1), (.2, .55), (-.4, .55), (-1.0, .4)]
    w.decal(*cor, [(-9.0 + x, y + v * 1.05) for x, v in dino])
    w.decal("Arenito", P_ARENITO, oval(.09, .09, 5, -8.3, y + .92), z=.02)
    gal = [(-1.05, .75), (-.85, .1), (-.3, -.35), (-.22, -.95), (.05, -.95), (.05, -.4), (.35, -.3), (.6, .1), (.6, .5), (.95, .55), (.62, .75), (.5, 1.05), (.2, .95), (.1, .4), (-.45, .3)]
    w.decal(*cor, [(-6.15 + x * .9, y + v) for x, v in gal])
    w.decal("Lenco", VERMELHO, oval(.16, .14, 6, -5.84, y + 1.1), z=.02)
    # a coxinha, a obra-prima da evolução, com os risquinhos de glória
    w.decal(*cor, soft([(-3.42, y - .95), (-1.72, y - .95), (-1.55, y - .2), (-2.35, y + 1.15), (-2.79, y + 1.15), (-3.59, y - .2)], .26, 2))
    for g in (-52, -18, 18, 52):
        w.at((-2.57, y - .1, 0), (0, 0, g)).decal(*cor, [(-.07, 1.55), (.07, 1.55), (.1, 1.98), (-.1, 1.98)])
    for u in (-10.75, -7.45, -5.12):
        w.decal(*cor, [(u - .24, y - .1), (u + .06, y - .1), (u + .06, y - .28), (u + .36, y + .02), (u + .06, y + .32), (u + .06, y + .14), (u - .24, y + .14)], z=0)
    # do outro lado: o ladrão com o saco e o guarda atrás
    e = parede(k, "esq").at((0, 0, .07))
    y = 9.2
    lad = e.at((10.6, y, 0))
    lad.decal(*cor, oval(.36, .36, 8, .2, 1.15))
    lad.decal("Arenito", P_ARENITO, [(-.06, 1.1), (.5, 1.14), (.5, 1.3), (-.06, 1.26)], z=.02)
    for o in ([(.0, .85), (.3, .85), (.1, -.1), (-.25, -.1)], [(-.25, .0), (.08, .0), (.75, -.5), (.62, -.72)], [(.5, -.62), (.75, -.5), (.72, -1.1), (.5, -1.1)], [(-.25, -.1), (.05, -.1), (-.4, -.68), (-.62, -.55)], [(-.62, -.55), (-.4, -.68), (-1.05, -1.0), (-1.1, -.8)],
              [(.1, .75), (.2, .55), (.95, .3), (1.0, .5)], [(.05, .8), (-.1, .6), (-.75, .95), (-.65, 1.1)]):
        lad.decal(*cor, nk.ccw(o))
    lad.decal(*cor, oval(.62, .66, 9, -1.15, .75))
    lad.decal("Ouro", OURO, oval(.24, .24, 8, -1.15, .72), z=.02)
    g = e.at((7.0, y - .02, 0))
    g.decal(*cor, [(x * 1.15, v * 1.15) for x, v in dino])
    g.decal("Lampiao", TURQUESA2, [(.55, 1.32), (1.35, 1.16), (1.45, 1.3), (1.2, 1.42), (1.15, 1.72), (.5, 1.78), (.42, 1.4)], z=.02)
    g.decal("Arenito", P_ARENITO, oval(.09, .09, 5, 1.05, 1.05), z=.02)
    for u, v, g in ((3.1, 10.35, -12), (1.75, 9.75, 9), (3.05, 8.95, 6)):  # as mãos, e a pata de quem também quis assinar
        mao(e.at((u, v, 0), (0, 0, g)), .5)
    nk.pegada(e.at((1.7, 8.55, 0), (90, 0, 0)), "Terra", P_TERRA, .5)


def rastro(k):
    """As pegadas do tiranossauro, afundadas na areia, e as do caramelo atrás delas."""
    pts = [(5.6, 8.2, 30), (8.0, 11.2, 50), (11.6, 11.9, 78), (-6.2, 24.2, -80), (-9.4, 23.4, -95), (-12.6, 23.9, -80)]
    for x, z, g in pts:
        q = k.at((x, .05, z), (0, g, 0))
        q.flat("Chao2", CHAO2, oval(.4, .46, 7, 0, -.5), y=0)
        for d in (-40, 0, 40):  # os três dedos, de ponta fina
            c, e = math.cos(math.radians(d)), math.sin(math.radians(d))
            q.flat("Chao2", CHAO2, [(x * c + z * e, z * c - x * e - .5) for x, z in ((-.12, .5), (.12, .5), (.27, 1.0), (.0, 1.95), (-.27, 1.0))], y=0)
    for i in range(7):
        x, z = -4.9 - i * 1.25, 11.6 + .5 * math.sin(i * 1.1)
        nk.pegada(k.at((x, .055, z + (.22 if i % 2 else -.22)), (0, -92, 0)), "Chao2", CHAO2, .34)


def sala():
    m = nk.dentro("Sala", LOJA)
    k = nk.Kit(m)
    chao_da_sala(k)
    barranco(k)
    nk.frente_dentro(k, P_BARRO, MADEIRA, nomes=("Barro", "Madeira"))
    fundo_da_sala(k)
    madeirame(k)
    teto(k)
    pinturas(k)
    caixotes(k)
    triceratopo(k)
    rastro(k)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o balcão
VIOLETA, OPALA = rgb(126, 92, 186), rgb(96, 196, 184)


def superelipse(a, b, n=20, p=.5):
    """Um retângulo de cantos bem redondos, em (x, z)."""
    return [(a * sg(math.cos(2 * math.pi * i / n), p), b * sg(math.sin(2 * math.pi * i / n), p)) for i in range(n)]


def cara_procurada(q):
    """O retrato do caramelo no cartaz de procurado: a cabeça, as orelhas, a máscara e o focinho, tudo chapado."""
    q.decal("Caramelo", CARAMELO, oval(.46, .42, 10), z=.02)
    q.decal("Madeira", MADEIRA, [(-.5, .2), (-.22, .34), (-.5, .78)], z=.03)
    q.decal("Madeira", MADEIRA, [(.22, .36), (.46, .24), (.78, .3), (.62, .02)], z=.03)
    q.decal("Mascara", TINTA, soft([(-.5, -.02), (.5, -.02), (.5, .26), (-.5, .26)], .1, 1), z=.04)
    for l in (-1, 1):
        q.decal("Creme", CREME, oval(.13, .12, 7, l * .2, .12), z=.055)
        q.decal("Mascara", TINTA, oval(.055, .06, 5, l * .2 - .03, .1), z=.07)
    q.decal("Creme", CREME, oval(.24, .19, 8, 0, -.2), z=.05)
    q.decal("Mascara", TINTA, oval(.09, .06, 5, 0, -.1), z=.065)


def pincel(k, a, b, r=.07, cor=None, seg=4, pelo=("Creme", CREME)):
    """Um pincel de limpar osso, do cabo (a) até as cerdas (b)."""
    A, B = Vector(a), Vector(b)
    cano(k, "Tabua", cor or MADEIRA, [a, tuple(A.lerp(B, .66))], [r, r * 1.3], seg, (True, False))
    cano(k, *pelo, [tuple(A.lerp(B, .64)), tuple(A.lerp(B, .82)), b], [r * 1.35, r * 2.1, r * 2.3], seg, (False, True))


def mesao():
    m = nk.dentro("Mesao", LOJA)
    B = nk.Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # x para a direita de quem compra, z para a rua
    # um pedaço do barranco, cortado com a pá: as três camadas de terra
    c = superelipse(4.3, 1.62, 20, .42)
    volta(B, "Fundo", ESCURO, c, [(.02, 0), (-.04, .3), (.02, .92), (.16, 1.08)])
    volta(B, "Terra", TERRA, c, [(.1, 1.0), (.02, 1.18), (.04, 1.8), (.18, 1.98)])
    volta(B, "Barro", BARRO, c, [(.14, 1.9), (.06, 2.08), (.08, 2.72), (.24, 2.94)])
    for u, y, r in ((-3.95, .5, .2), (.95, .42, .24), (-.75, .5, .17), (3.85, 2.35, .18)):
        B.dome("Tabua2", TABUA, r, r * .6, pos=(u, y, 1.6 if abs(u) < 3 else 1.42), rot=(90, 0, 0), scale=(1.3, 1, 1), seg=6, rings=1)
    # as duas amonites de opala
    for l in (-1, 1):
        amonite(B.at((l * 2.5, 1.5, 1.53)), "Opala", OPALA, 1.28, voltas=1.85, n=12, giro=262, cor2=("Violeta", VIOLETA), cores=(("Opala", OPALA), ("Turquesa", TURQUESA)))
    # o cartaz de procurado
    q = B.at((0, 1.6, 1.66), (0, 0, -4))
    q.faces("Creme", CREME, [[(-.82, -1.08, 0), (.82, -1.08, .05), (.82, 1.0, 0), (-.82, 1.0, .03)]])
    cara_procurada(q.at((0, .2, .05), (0, 0, 0), 1.18))
    for x in (-.44, 0, .44):  # a recompensa
        q.decal("Ouro", OURO, oval(.17, .17, 7, x, -.76), z=.06, mat=METAL)
    q.decal("Lenco", VERMELHO, oval(.09, .09, 6, 0, .86), z=.09)
    # o tampo: uma fatia de árvore que virou pedra, com os anéis
    t = [(x * (1 + .012 * math.sin(3 * i)), z * (1 + .02 * math.sin(2.3 * i + 1))) for i, (x, z) in enumerate(superelipse(4.72, 1.68, 24, .55))]
    volta(B, "Fundo", ESCURO, t, [(.2, 2.84), (.02, 2.94), (.0, 3.1), (.12, 3.2)])
    B.flat("Tabua2", TABUA, [(x * .975, z * .93) for x, z in t], y=3.2)
    for a, b, g in ((.42, .3, .09), (1.0, .66, .08), (1.62, 1.0, .08)):  # os anéis, do lado livre do tampo
        o, d = [[(-2.7 + (a + e) * math.cos(2 * math.pi * i / 14), .05 + (b + e * .8) * math.sin(2 * math.pi * i / 14)) for i in range(14)] for e in (g, 0)]
        B.faces("Madeira", MADEIRA, [[(d[i][0], 3.215, d[i][1]), (d[(i + 1) % 14][0], 3.215, d[(i + 1) % 14][1]), (o[(i + 1) % 14][0], 3.215, o[(i + 1) % 14][1]), (o[i][0], 3.215, o[i][1])] for i in range(14)])
    # a caneca de pincéis, o sininho e a lupa
    q = B.at((-3.75, 3.2, -.35))
    roda(q, "Turquesa", TURQUESA, [(.36, 0), (.4, .1), (.4, .72), (.33, .78)], 8)
    q.flat("Fundo", ESCURO, oval(.35, .35, 8), y=.7)
    pincel(q, (.05, .3, 0), (.42, 1.75, .1), .075)
    pincel(q, (-.05, .3, .05), (-.34, 1.55, -.12), .075, VERMELHO)
    pincel(q, (0, .3, -.1), (-.02, 1.9, .16), .06, TABUA)
    q = B.at((-2.15, 3.2, .62))
    roda(q, "Ouro", OURO, [(.4, 0), (.4, .08), (.34, .14), (.3, .32), (0, .46)], 8, mat=METAL)
    q.ball("Lenco", VERMELHO, .1, pos=(0, .5, 0), seg=5, rings=3)
    q = B.at((3.85, 3.2, .35), (0, 28, 0))  # um dentinho em cima de um paninho, com a lupa
    q.flat("Lenco", VERMELHO, soft(rect(1.15, 1.0), .2, 1), y=.03)
    espinho(q, "Creme", CREME, (-.2, .03, .05), (.28, .62, .0), .24, 6)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o pterodátilo do teto
VOADOR = (0, 10.0, 11.4)


def vivo():
    """O esqueleto de pterodátilo que virou pipa: asas de retalho, máscara, e o saquinho do roubo nas garras. Gira devagar no barbante."""
    m = nk.dentro("Vivo", LOJA)
    m.spin("Voador", VOADOR, (0, 1, 0))
    k = nk.Kit(m).at(VOADOR, (0, 180, 0))
    V = "Voador"
    for l in (-1, 1):
        ombro, punho, ponta = (l * .3, .28, .72), (l * 2.05, .72, 1.25), (l * 4.75, .3, -.95)
        tras = [(l * .3, .06, -1.15), (l * 1.55, .1, -1.0), (l * 3.0, .2, -1.05)]
        meio = [tuple(Vector(ombro).lerp(Vector(punho), t)) for t in (.0, .55, 1.0)]
        panos = [(VERMELHO, [tras[0], tras[1], meio[1], meio[0]]), (LONA, [tras[1], tras[2], meio[2], meio[1]]), (TURQUESA, [tras[2], ponta, meio[2]])]
        for cor, o in panos:  # os três retalhos de cada asa
            folha(k, V, cor, [o])
        cano(k, V, OSSO, [ombro, (l * 1.1, .42, 1.12), punho], [.2, .15, .19], 5)
        cano(k, V, OSSO, [punho, (l * 3.5, .56, .3), ponta], [.17, .12, .05], 5, (True, True))
        for o in (tras[1], tras[2]):
            cano(k, V, OSSO, [meio[1] if o is tras[1] else punho, o], [.1, .05], 4, (False, True))
        cano(k, V, OSSO, [(l * .2, .0, -1.0), (l * .3, -.35, -1.35), (l * .2, -.62, -1.0)], [.12, .1, .08], 4)  # a perna
    coluna(k, V, OSSO, [(0, .1, -1.35), (0, .14, -.75), (0, .2, -.1), (0, .26, .55), (0, .3, 1.2)], [.16, .22, .26, .28, .24], 6, gorda=False, pontas=(True, False))
    for z in (-.35, .1, .5):  # as costelas
        for l in (-1, 1):
            cano(k, V, OSSO, [(l * .12, .16, z), (l * .42, -.02, z + .04), (l * .22, -.36, z + .1)], [.09, .09, .05], 3)
    # a cabeça, com a crista e a máscara
    h = k.at((0, .34, 1.35), (3, 0, 0))
    c = Casca(h, .5, .46, .56, pos=(0, .05, .2))
    c.bola(V, OSSO, 8, 5)
    bico = Focinho([(.45, .34, -.28, .22), (1.4, .2, -.2, .1), (2.55, .04, -.1, .02)], quina=.9)
    bico.pele(h, V, OSSO, n=6, tras=False)
    Focinho([(.0, .26, -.2, .02), (1.0, .14, -.14, .0), (1.8, .03, -.05, .0)], quina=.9).pele(h.at((0, -.16, .35), (17, 0, 0)), V, OSSO, n=5, tras=False)
    folha(h.at((0, .28, -.05)), V, VERMELHO, [[(0, 0, .3), (0, .06, -.5), (0, .5, -1.5), (0, .42, -.3)]])
    c.fita(V, TINTA, [-88, -56, -26, 0, 26, 56, 88], lambda g: -4 if abs(g) > 10 else 6, 40, 1.05)
    for l in (-1, 1):
        c.disco(V, DENTE, l * 34, 18, .17, .18, 1.09, 8)
        c.disco(V, TINTA, l * 32, 12, .08, .09, 1.13, 6)
    # o saquinho do roubo
    q = k.at((0, -.68, -.95))
    roda(q, V, LONA, [(0, -.42), (.34, -.34), (.44, -.05), (.28, .26), (.12, .34), (.22, .5)], 7)
    q.at((0, -.05, .44), (-6, 0, 0)).decal(V, OURO, oval(.18, .18, 7), z=.01)
    k.wire(V, DENTE, [(0, .3, 0), (0, 1.46, 0)], .035, seg=3)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os móveis
def mesa_escavacao():
    """A mesa de cavalete com a caixa de areia: um dinossaurinho pela metade, a pá, o pincel, e o caramelo puxando o rabo dele."""
    m = nk.movel("MesaEscavacao", LOJA)
    F = rua(m)
    for l in (-1, 1):  # os cavaletes
        for d in (-1, 1):
            cano(F, "Tabua", MADEIRA, [(l * 2.75, .17, d * 1.3), (l * 2.55, 2.2, -d * .5)], [.26, .2], 4)
    cano(F, "Tabua", MADEIRA, [(-2.7, .85, .1), (2.7, .85, .1)], .17, 4)
    c = superelipse(3.92, 1.9, 14, .36)
    volta(F, "Tabua2", TABUA, c, [(.2, 2.04), (.0, 2.2), (.02, 2.88), (.16, 2.98), (.32, 2.66)])
    # a areia, com o monte do lado
    monte = lambda x, z: 2.78 + .42 * math.exp(-((x - 2.6) ** 2 + (z + .55) ** 2) / .9) + .04 * math.sin(2.1 * x + z)  # noqa: E731
    us, vs = passo(-3.66, 3.66, 6), passo(-1.62, 1.62, 2)
    F.faces("Areia", AREIA, [[(a, monte(a, d), d), (b, monte(b, d), d), (b, monte(b, e), e), (a, monte(a, e), e)][::-1] for a, b in zip(us, us[1:]) for d, e in zip(vs, vs[1:])])
    # o esqueleto, deitado de lado
    q = F.at((-.35, 2.84, .2), (-90, 0, 0))
    relevo(q, "Osso", OSSO, [(-2.95, .1), (-2.1, -.25), (-1.3, -.15), (-.6, .15), (.2, .3), (.9, .1), (1.3, -.05)], [.09, .14, .18, .22, .24, .2, .16], alto=1.5)
    for i, h in enumerate((.74, .96, .92, .7)):
        x = -.95 + i * .46
        relevo(q, "Osso", OSSO, [(x, .1), (x + .22, -h * .55), (x + .02, -h)], [.1, .11, .06], alto=1.7)
    h = F.at((1.55, 3.2, .3), (-14, 34, 6))
    k = Casca(h, .58, .54, .54)
    k.bola("Osso", OSSO, 7, 4)
    Focinho([(.2, .46, -.4, .22), (.86, .4, -.4, .12), (1.2, .2, -.3, .0)]).pele(h, "Osso", OSSO, n=6, tras=False)
    for l in (-1, 1):
        k.disco("Fundo", ESCURO, l * 40, 18, .19, .2, 1.08, 7)
    # o caramelo, com a ponta do rabo na boca
    g = F.at((-3.1, 3.02, .5), (0, 62, 0))
    b = Casca(g, .74, .68, .64, pos=(0, .44, -.35))
    b.bola("Caramelo", CARAMELO, 7, 5)
    b.k.ball("Creme", CREME, 1.0, pos=(0, -.2, .58), scale=(.38, .3, .46), seg=6, rings=3)
    b.disco("Mascara", TINTA, 0, -4, .13, .1, 1.62, 5)
    b.mascara(a=14, h=20, ate=78, n=5, no=False)
    b.olhos(g=27, a=15, r=.2, n=7, humor="bravo", palpebra=CARAMELO2, brilho=False)
    for l in (-1, 1):
        b.k.ball("Pele", CARAMELO2, 1.0, pos=(l * .56, .6, -.05), rot=(0, 0, -l * 30), scale=(.2, .4, .1), seg=4, rings=2)
        g.ball("Caramelo", CARAMELO, 1.0, pos=(l * .64, -.04, .1), scale=(.22, .17, .3), seg=5, rings=2)
    # a pá espetada no monte e o pincel
    q = F.at((2.62, 3.1, -.6), (6, -14, -12))
    cano(q, "Tabua", MADEIRA, [(0, -.1, 0), (0, 1.05, 0)], [.09, .09], 4)
    cano(q, "Lenco", VERMELHO, [(-.26, 1.12, 0), (.26, 1.12, 0)], .13, 4, (True, True))
    for v in (1, -1):
        q.faces("Lampiao", TURQUESA2, [[(-.3, .22, 0), (-.24, -.5, .06), (.24, -.5, .06), (.3, .22, 0), (0, .3, 0)][::v]])
    pincel(F, (.6, 2.98, 1.3), (2.1, 2.98, 1.0), .08, VERMELHO)
    return nk.pronto(m)


def estante_fosseis():
    """A estante dos achados: dois fêmures de pé seguram as tábuas; a amonite, o mosquito de máscara preso no âmbar, o cocô de dinossauro na almofada de
    veludo, o pote de dentes, a caveirinha e o cacto."""
    m = nk.movel("EstanteFosseis", LOJA)
    F = rua(m)
    F.faces("Tabua", MADEIRA2, [[(-3.4, .4, -1.2), (3.4, .4, -1.2), (3.4, 6.4, -1.2), (-3.4, 6.4, -1.2)]])
    for l in (-1, 1):
        cano(F, "Osso", OSSO, [(l * 3.36, .0, 0), (l * 3.28, 3.6, 0), (l * 3.36, 7.1, 0)], [.62, .34, .54], 6)
        for d in (-1, 1):
            F.ball("Osso", OSSO, .48, pos=(l * 3.33 + d * .3, 7.26, 0), seg=6, rings=3)
    for y in (.7, 2.6, 4.5, 6.4):
        faixa(F, "Tabua2", TABUA, -3.42, 3.42, [(y - .13, -1.2), (y - .13, 1.0), (y + .02, 1.12), (y + .13, 1.0), (y + .13, -1.2)])
    # embaixo: a amonite e a caixa de ossos
    amonite(F.at((-1.6, 1.63, .1)), "Areia", AREIA, .84, voltas=1.5, n=8, giro=256, cor2=("Terra", TERRA))
    F.at((1.6, 1.52, .75)).decal("Madeira", MADEIRA, rect(2.3, 1.36))
    quadro(F.at((1.6, 1.52, .75)), "Tabua2", TABUA, 2.3, 1.36, t=.2)
    F.at((1.6, 1.52, .75), (0, 0, 14)).decal("Fundo", ESCURO, osso(1.3, .12, .18, 3), z=.02)
    # no meio: o âmbar e o cocô na almofada
    q = F.at((-1.65, 2.73, .2))
    q.ball("Ambar", rgb(240, 146, 40), 1.0, pos=(0, .76, 0), scale=(.98, .8, .5), seg=7, rings=4)
    mosq = q.at((0, .8, .53))
    mosq.decal("Fundo", ESCURO, oval(.12, .36, 6, 0, -.12), z=.0)
    for l in (-1, 1):
        mosq.decal("Creme", CREME, [(l * .06, .1), (l * .64, .3), (l * .68, -.02)][::l], z=.0)
        mosq.decal("Olho", OLHO, oval(.12, .12, 6, l * .13, .3), z=.05)
        mosq.decal("Mascara", TINTA, oval(.05, .06, 4, l * .11, .28), z=.07)
    mosq.decal("Mascara", TINTA, [(-.4, .24), (.4, .24), (.46, .44), (-.46, .44)], z=.03)
    q = F.at((1.6, 2.73, .2))
    roda(q, "Lenco", VERMELHO, [(.92, .0), (1.0, .24), (0, .4)], 8, sz=.72)
    roda(q, "Tabua", MADEIRA2, [(.44, .3), (.56, .48), (.34, .7), (.38, .84), (.0, 1.32)], 5)
    # em cima: o pote de dentes, a caveirinha e o cacto
    q = F.at((-2.1, 4.63, .15))
    roda(q, "Vidro", VIDRO, [(.46, .02), (.52, .82), (.38, 1.0)], 6, mat=GLASS)
    roda(q, "Lampiao", TURQUESA2, [(.42, .96), (.4, 1.16), (0, 1.22)], 6)
    for x, z, y in ((-.16, .1, .05), (.16, .0, .1), (0, .1, .4)):
        espinho(q, "Dente", DENTE, (x, y, z), (x + .08, y + .5, z + .03), .16, 4)
    h = F.at((.02, 5.16, .15), (6, -14, 0))
    k = Casca(h, .64, .58, .55)
    k.bola("Osso", OSSO, 7, 4)
    Focinho([(.2, .5, -.44, .22), (.8, .42, -.46, .1), (1.1, .2, -.34, -.02)]).pele(h, "Osso", OSSO, n=6, tras=False)
    for l in (-1, 1):
        k.disco("Fundo", ESCURO, l * 36, 14, .2, .21, 1.08, 7)
    q = F.at((2.1, 4.63, .15))
    roda(q, "Barro", BARRO, [(.36, 0), (.54, .64), (.0, .58)], 6)
    q.ball("Cacto", rgb(82, 150, 84), 1.0, pos=(0, .96, 0), scale=(.38, .7, .38), seg=6, rings=3)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os itens
def dente_dino():
    """Comum: o dentão torto, com a raiz, o anel dourado e uma obturação de ouro."""
    m = nk.item("DenteDino", LOJA)
    F = rua(m)
    roda(F, "Item", TERRA, [(0, 0), (.98, 0), (1.04, .16), (.86, .3), (.7, .34), (0, .34)], 10)
    roda(F, "Item", TURQUESA, [(.9, .12), (1.08, .16), (1.08, .22), (.92, .26)], 10)
    linha = [(.12, .3, 0), (.2, .62, 0), (.18, .8, 0), (.08, 1.2, 0), (-.12, 1.68, 0), (-.42, 2.14, 0), (-.78, 2.52, 0)]
    cano(F, "Item", OSSO2, linha[:3], [.5, .64, .66], 9)
    cano(F, "Item", DENTE, linha[2:], [.68, .6, .46, .28, .07], 9, (False, True))
    q = F.at((.19, .78, 0), (0, 0, 3))
    roda(q, "Item", OURO, [(.56, -.13), (.76, -.05), (.76, .07), (.56, .15)], 10, mat=METAL)  # as beiradas entram no dente
    F.at((-.02, 1.24, .53), (-16, -10, 0)).dome("Item", OURO, .19, .1, rot=(90, 0, 0), seg=6, rings=1, mat=METAL)  # no meio de um dos lados chatos
    return nk.pronto(m)


def ovo_rachado():
    """Raro: o ovo pintado, na palha, com a tampa já levantada e dois olhos desconfiados lá dentro."""
    m = nk.item("OvoRachado", LOJA)
    F = rua(m)
    COR, PINTA = rgb(112, 196, 170), rgb(48, 128, 132)
    roda(F, "Item", PALHA, [(0, 0), (.95, 0), (1.22, .26), (1.0, .5), (.7, .36)], 10)
    rng = random.Random(3)
    for i in range(10):
        a = 2 * math.pi * i / 10 + rng.uniform(-.12, .12)
        espinho(F, "Item", PALHA, (.85 * math.cos(a), .3, .85 * math.sin(a)), (1.4 * math.cos(a + .25), rng.uniform(.3, .72), 1.4 * math.sin(a + .25)), .12, 3)
    n = 12
    ovo = lambda y: .86 * math.sqrt(max(0.0, 1 - ((y - 1.12) / 1.12) ** 2)) * (1.06 - .1 * (y - 1.12))  # noqa: E731
    dente = [.16 if i % 2 else -.1 for i in range(n)]
    pt = lambda y, i, f=1.0: (ovo(y) * f * math.cos(2 * math.pi * i / n), y, ovo(y) * f * math.sin(2 * math.pi * i / n))  # noqa: E731
    baixo = [[pt(y, i) for i in range(n)] for y in (.22, .5, .95)] + [[pt(1.38 + dente[i], i) for i in range(n)]]
    F.faces("Item", COR, [[a[(i + 1) % n], a[i], b[i], b[(i + 1) % n]] for a, b in zip(baixo, baixo[1:]) for i in range(n)])
    # o escuro de dentro (o forro das duas metades: sem ele a casca é oca e no jogo se veria através dela), o dono e os olhos
    b = baixo[-1]
    F.faces("Item", ESCURO, [[b[(i + 1) % n], b[i], (0, .95, 0)] for i in range(n)])
    F.ball("Item", ESCURO, 1.0, pos=(0, 1.52, .1), scale=(.6, .34, .56), seg=8, rings=3)
    for l in (-1, 1):
        q = F.at((l * .25, 1.6, .68), (-10, l * 16, 0))
        q.decal("Item", OURO, oval(.2, .22, 8), z=.0)
        q.decal("Item", TINTA, oval(.06, .16, 5, l * -.03, 0), z=.02)
    t = F.at((0, .3, -.06), (-13, 0, 7))  # a tampa
    cima = [[pt(1.38 + dente[i], i) for i in range(n)]] + [[pt(y, i) for i in range(n)] for y in (1.78, 2.06)]
    t.faces("Item", COR, [[a[(i + 1) % n], a[i], b[i], b[(i + 1) % n]] for a, b in zip(cima, cima[1:]) for i in range(n)] + [[cima[-1][(i + 1) % n], cima[-1][i], (0, 2.24, 0)] for i in range(n)])
    t.faces("Item", ESCURO, [[cima[0][i], cima[0][(i + 1) % n], (0, 1.94, 0)] for i in range(n)])
    # as pintas, cada uma deitada no meio de um gomo da casca
    for k, i, y0, y1, r in ((F, 1, .5, .95, .19), (F, 3, .5, .95, .15), (F, 5, .5, .95, .17), (F, 4, .97, 1.3, .13), (F, 0, .97, 1.3, .15), (t, 2, 1.78, 2.06, .13), (t, 4, 1.48, 1.78, .12)):
        a, b, c = (Vector(pt(y, j)) for y, j in ((y0, i + 1), (y0, i), (y1, i)))
        u = (b - a).normalized()
        f = u.cross(c - b).normalized()
        v, meio = f.cross(u), (a + Vector(pt(y1, i))) / 2 + f * .015
        k.faces("Item", PINTA, [[tuple(meio + (u * math.cos(math.radians(g)) + v * math.sin(math.radians(g)) * 1.1) * r) for g in range(0, 360, 60)]])
    return nk.pronto(m)


def cranio_cristal():
    """Épico: a caveira de um dinossaurinho em cristal lapidado, num canteiro de pontas de ametista."""
    m = nk.item("CranioCristal", LOJA)
    F = rua(m)
    A, A2, A3, C = rgb(150, 96, 214), rgb(196, 150, 246), rgb(104, 62, 168), rgb(110, 226, 222)
    roda(F, "Item", TERRA, [(0, 0), (1.0, 0), (1.1, .2), (.8, .42), (0, .46)], 9)
    for x, z, g, inc, h, r in ((-.85, .1, 0, 28, 1.05, .2), (.88, .0, 0, -26, 1.2, .22), (-.5, -.6, 0, 14, 1.35, .22), (.45, -.65, 0, -10, 1.6, .24), (.55, .62, 0, -18, .62, .15), (-.6, .62, 0, 20, .5, .13)):
        q = F.at((x, .22, z), (0, g, inc))
        roda(q, "Item", A if h > 1 else A2, [(r * .9, 0), (r, h * .72), (0, h)], 5)
    h = F.at((0, 1.5, -.12), (8, -14, 0))
    c = Casca(h, .82, .74, .74)
    c.k.ball("Item", A2, 1.0, scale=c.r, seg=8, rings=5)
    Focinho([(.25, .64, -.5, .34), (.95, .56, -.56, .2), (1.32, .28, -.46, .02)], quina=1.0).pele(h, "Item", A2, n=7, tras=False)
    for l in (-1, 1):
        c.disco("Item", A3, l * 34, 12, .24, .25, 1.07, 7)
        c.disco("Item", C, l * 32, 10, .1, .11, 1.12, 6)
        h.at((l * .17, -.02, 1.26), (-20, l * 20, 0)).decal("Item", A3, oval(.08, .06, 5), z=.03)
        for z, x, r in ((.55, .34, .16), (.85, .31, .15), (1.12, .2, .13)):  # os dentes nascem dentro do focinho
            espinho(h, "Item", DENTE, (l * x, -.22, z), (l * (x + .15), -.8, z + .03), r, 4)
        espinho(h, "Item", C, (l * .42, .5, -.1), (l * .7, 1.02, -.25), .17, 5)
    nk.faisca(F, "Item", rgb(230, 255, 252), (.95, 2.0, .45), .26)
    nk.faisca(F, "Item", rgb(230, 255, 252), (-.98, 1.7, .5), .2)
    return nk.pronto(m)


def moveis():
    return [mesa_escavacao(), estante_fosseis()]


def itens():
    return [dente_dino(), ovo_rachado(), cranio_cristal()]


def build():
    return [telhado(), fachada(), sala(), mesao(), vivo(), *moveis(), *itens()]


if __name__ == "__main__":
    lp.run(build)
