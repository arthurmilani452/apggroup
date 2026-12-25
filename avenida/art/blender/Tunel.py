"""O TÚNEL DA CASA: a obra do Doutor Tatu no salão e a viagem no carrinho de mina (Config.Tunnel; Shared/TunnelLook tem as mesmas peças em blocos e
Shared/TunnelPose diz como cada rótulo se mexe, medindo as juntas nas caixas dos rótulos). Chão em y = 0, a peça Pivot na origem.

  Alcapao       a origem no piso, no meio da boca; a dobradiça da Tampa, a placa em pé e o lampião atrás, em -Z; quem usa chega por +Z. 4,4 x 4,4.
                Rótulos: Moldura (as toras, a boca escura e o poste do lampião), Tampa (fechada; gira em X na DOBRADICA; a face de baixo é lisa, para a
                contagem), Escada (sobe do buraco), Lanterna (balança pela argola), Placa (a frente é lisa: o nome no amarelo, a contagem no visor)
  DoutorTatu    o tatu-bola empreiteiro, de capacete e óculos de fundo de garrafa, a frente para -Z, 2,6 de altura. Rótulos: Corpo, Cabeca, Capacete,
                Oculos, BracoE, BracoD, Pa (vai na mão direita), Rabo
  Carrinho, CarrinhoOuro   a origem no trilho; a frente para -Z; 3,6 de comprimento. Rótulos: Caixa, RodaF, RodaT (giram em X)
  TunelTrecho   12 de comprimento em Z (de -6 a 6), encaixa um no outro; 7 de largura e 6 de altura. Só o lado de dentro existe. Rótulos: Terra,
                Trilho (o alto em y = TRILHO), Lampiao
  MapaLinhas    a tábua do mapa das linhas, 4,6 x 2,6, a origem no meio dela, a face lisa para +Z (quem pinta as linhas é o jogo)

Rodar: python3 avenida/art/blender/build_all.py Tunel"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim, on_ball  # noqa: E402
from Cadeia import arco2d, bloco, fofo, plano, shape_pedra, shape_plano  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from MalasAchados import lapida  # noqa: E402
from Malas import (ACO, ACO2, BRANCO, CREME, METAL, NEON, OURO, OURO2, TINTA, VERMELHO, WOOD, Peca, Q, estrela, gomos, ret, roda, shape_aneis, shape_casca,  # noqa: E402
                   shape_figura, shape_piso, shape_retalho)

DOBRADICA = (0.0, 0.5, -2.05)  # o eixo (X) da tampa do alçapão: aberta, ela fica em pé (-90 graus) na frente da placa
PLACA_T = ((0.0, 2.06, -2.21), (3.84, 1.74))  # a face da placa (olha para +Z): o meio e o tamanho
VISOR = ((0.0, 1.72, -2.16), (3.5, 0.82))  # o visor escuro da contagem, dentro dela
TAMPA_B = ((0.0, 0.46, 0.0), (3.5, 2.44))  # a face de baixo da tampa, lisa e escura (olha para -Y com ela fechada)
ARGOLA = (-2.44, 3.3, -1.68)  # de onde o lampião pende
TRILHO, BITOLA = 0.34, 1.0  # o alto do trilho e a distância dele ao meio
RODA_Z, RODA_Y = 1.0, 0.4  # os eixos do carrinho
MAPA = (4.2, 2.2)  # o pedaço liso da tábua do mapa, em z = +0,08

FERRO, FERRO2 = C("59617A"), C("3C4358")
TABUAS = (C("B9773A"), C("A96A33"), C("C98B49"), C("B06F36"), C("C07F40"))
TERRA, TERRA2, TERRA3, TERRA4 = C("A0663A"), C("7C4829"), C("5E351F"), C("CC935C")
ESCURO = C("1A0F0B")
VIDRO = C("FFD978")


def lampiao(q, label, w=1.0):
    """O lampião de obra, pendurado pela argola na origem: o chapéu, o vidro aceso, as grades e o fundo."""
    g = Q(q, (0, 0, 0), scale=(w, w, w), label=label)
    g.torus(label, FERRO, 0.13, 0.03, pos=(0, -0.08, 0), rot=(90, 0, 0), segments=10, tube_segments=3, **METAL)
    g.aberta(label, FERRO, k.shape_torno, perfil=[(0.3, -0.4), (0.33, -0.34), (0.2, -0.24), (0.09, -0.18), (0.0, -0.15)], seg=11, base=True, **METAL)
    g.aberta(label, VIDRO, k.shape_torno, perfil=[(0.16, -0.88), (0.25, -0.72), (0.25, -0.56), (0.17, -0.38)], seg=11, topo=False, **NEON)
    g.aberta(label, FERRO, k.shape_torno, perfil=[(0.27, -1.0), (0.3, -0.94), (0.27, -0.84), (0.0, -0.84)], seg=11, base=True, **METAL)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        haste = Q(g, (0.28 * math.cos(a), -0.63, 0.28 * math.sin(a)), aim(Vector((0.02 * math.cos(a), 0.54, 0.02 * math.sin(a)))), label=label)  # as pontas somem no chapéu e no fundo
        haste.aberta(label, FERRO, k.shape_torno, perfil=[(0.03, -0.27), (0.03, 0.27)], seg=4, topo=False, **METAL)


def tora(q, label, cor, a, b, r, corte=None, n=9):
    """Uma tora de `a` a `b`, com a casca um dedo torta e o corte claro nas duas pontas."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    g = Q(q, tuple((a + b) / 2), aim(d), label=label)
    h = (b - a).length / 2
    g.aberta(label, cor, k.shape_torno, perfil=[(r * 0.86, -h), (r, -h + r * 0.3), (r * 1.06, -h * 0.3), (r * 0.98, h * 0.35), (r, h - r * 0.3), (r * 0.86, h)], seg=n, topo=False, **WOOD)
    for s in (-1, 1):
        g.aberta(label, corte or C("E8BE84"), shape_piso, pontos=[(r * 0.86 * math.cos(2 * math.pi * i / n), s * h, -r * 0.86 * math.sin(2 * math.pi * i / n)) for i in range(n)], cima=s > 0, **WOOD)


# ---------------------------------------------------------------------------------------------------------------------------- o alçapão


def tatu_pintado(q, label, camada):
    """A marca da obra, pintada: um tatu dentro da roda amarela. Em cima da tampa, de frente para quem chega por +Z; camada(i) é a altura de cada tinta."""
    def tinta(cor, pontos, i):
        q.aberta(label, cor, shape_plano, pontos=[[(x, camada(i), -y) for x, y in pontos]], para=(0, 1, 0))
    tinta(TINTA, roda(0.98, 22), 0)
    tinta(C("FFC931"), roda(0.86, 22), 1)
    casco, pele = C("8A4A28"), C("D98F62")
    tinta(casco, [(0.62, -0.28), (0.92, -0.38), (0.6, -0.06)], 2)  # o rabo
    tinta(casco, arco2d(0.12, -0.3, 0.56, 0.68, 0, 180, 12), 3)
    for x in (-0.12, 0.12, 0.36):
        t = math.sqrt(max(0.0, 1 - ((x - 0.12) / 0.56) ** 2)) * 0.68
        tinta(C("FFC931"), [(x - 0.03, -0.3), (x + 0.03, -0.3), (x + 0.05, -0.32 + t), (x - 0.01, -0.32 + t)], 4)
    tinta(pele, arco2d(-0.5, -0.14, 0.24, 0.2, 0, 360, 12)[:-1], 4)
    tinta(pele, [(-0.62, 0.0), (-0.92, -0.26), (-0.6, -0.32)], 4)
    tinta(pele, [(-0.44, 0.02), (-0.5, 0.32), (-0.3, 0.06)], 4)
    tinta(TINTA, [(-0.58 + 0.045 * math.cos(t * math.pi / 3), -0.1 + 0.05 * math.sin(t * math.pi / 3)) for t in range(6)], 5)
    for x in (-0.24, 0.42):
        tinta(pele, [(x - 0.12, -0.3), (x + 0.12, -0.3), (x + 0.1, -0.46), (x - 0.14, -0.46)], 2)


def alcapao():
    m = Peca("Alcapao", 3000, view=(0.7, 0.75, 1.3))
    for label in ("Moldura", "Placa"):
        m.separate(label)
    m.spin("Tampa", DOBRADICA, (1, 0, 0))
    m.spin("Lanterna", ARGOLA, (0, 0, 1))
    m.slide("Escada", (0, 1, 0), 1.6)
    q = Q(m)

    # ---- a boca: as quatro toras cruzadas como nas cabanas, a terra revirada e o escuro
    for i, s in enumerate((-1, 1)):
        tora(q, "Moldura", TABUAS[i], (-2.2, 0.21, s * 1.93), (2.2, 0.21, s * 1.95), 0.25)
        tora(q, "Moldura", TABUAS[i + 2], (s * 1.93, 0.25, -2.2), (s * 1.95, 0.25, 2.2), 0.22)
    for x in (-1.94, 1.94):  # as quinas de ferro, com o parafuso dourado
        for z in (-1.94, 1.94):
            bloco(q, "Moldura", FERRO, (0.62, 0.13, 0.62), (x, 0.46, z), (0, 0, 0), r=0.05, material="Metal")
            q.dome("Moldura", OURO, 0.13, 0.09, pos=(x, 0.51, z), segments=7, rings=2, **METAL)

    def volta(r, y, torto=0.0, n=16, quadrado=0.0):
        pts = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            e = r * (1 + torto * math.sin(3.7 * i + 1) + quadrado * abs(math.sin(2 * a)) ** 1.5)
            pts.append((e * math.cos(a), y, e * math.sin(a)))
        return pts
    q.aberta("Moldura", TERRA, shape_aneis, aneis=[volta(1.86, 0.2, 0, quadrado=0.32), volta(1.62, 0.3, 0.03, quadrado=0.2), volta(1.42, 0.24, 0.05, quadrado=0.06)], dentro=True)
    q.aberta("Moldura", TERRA3, shape_aneis, aneis=[volta(1.42, 0.24, 0.05, quadrado=0.06), volta(1.3, 0.12, 0.05), volta(1.16, 0.07, 0.04)], dentro=True)
    q.aberta("Moldura", ESCURO, shape_piso, pontos=volta(1.56, 0.05, 0.04))  # passa por baixo da rampa: de lado, o que se vê atrás dela é escuro
    for x, z, r, cor in ((-1.42, 1.1, 0.2, C("9AA0B4")), (-1.2, 1.36, 0.13, TERRA4), (1.0, 1.42, 0.17, TERRA4), (1.45, -1.2, 0.19, C("9AA0B4")), (-1.44, -1.14, 0.16, TERRA4)):
        q.dome("Moldura", cor, r, r * 0.8, pos=(x, 0.24, z), rot=(0, 40 * x, 0), scale=(1.2, 1, 0.9), segments=7, rings=2)

    # ---- a escada, do lado direito de quem olha: dois paus tortos, três degraus amarrados
    for s in (-1, 1):
        q.tube("Escada", C("D9A45C"), [(1.24, 0.02, s * 0.5), (1.3, 0.8, s * 0.52), (1.4, 1.52, s * 0.48)], [0.1, 0.095, 0.1], segments=7, cap_rings=1, **WOOD)
    for i, (y, g) in enumerate(((0.34, 0), (0.78, 5), (1.22, -3))):
        q.cylinder("Escada", C("EBC07C"), 1.24, 0.075, (1.22 + 0.13 * y, y, 0), rot=(g, 0, 0), axis="Z", segments=7, bevel=0, **WOOD)
        for s in (-1, 1):
            q.aberta("Escada", CREME, k.shape_torno, pos=(1.24 + 0.13 * y, y + s * 0.02 * i, s * 0.5), perfil=[(0.11, -0.08), (0.135, -0.03), (0.135, 0.04), (0.11, 0.08)], seg=7, topo=False)

    # ---- a tampa: cinco tábuas gordas, as cintas de ferro, a alça de corda e a beirada listrada de obra
    y0, y1 = TAMPA_B[0][1], 0.68
    for i in range(5):
        x = (i - 2) * 0.79
        frente, tras = 1.84, -2.02 + 0.03 * (i % 2)
        bloco(q, "Tampa", TABUAS[i], (0.755, y1 - y0 - 0.01, frente - tras), (x, (y0 + y1) / 2 + 0.005, (frente + tras) / 2), r=0.075, material="Wood")
    for z in (-1.34, 1.34):
        bloco(q, "Tampa", FERRO, (3.98, 0.1, 0.34), (0, 0.7, z), r=0.04, material="Metal")
        for x in (-1.72, -0.58, 0.58, 1.72):
            q.dome("Tampa", ACO, 0.095, 0.06, pos=(x, 0.745, z), segments=7, rings=1, **METAL)
    n = 6
    for i in range(n):
        a = -1.98 + 3.96 * i / n
        w = 3.96 / n
        # as listras inclinadas da beirada: cada uma um paralelogramo gordo
        q.aberta("Tampa", (C("FFC931"), TINTA)[i % 2], shape_aneis, aneis=[[(x0 + (0.16 if y > 0.6 else 0) * (0 if (x0 in (-1.98,) or abs(x0 - 1.98) < 1e-6) else 1), y, z)
                                                                                for y, z in ((0.45, 1.84), (0.45, 2.02), (0.53, 2.12), (0.64, 2.12), (0.72, 2.02), (0.72, 1.84))] for x0 in (a, a + w)],
                 tampa0=i == 0, tampa1=i == n - 1)
    q.tube("Tampa", CREME, [(-0.46, 0.7, 1.66), (-0.4, 0.92, 1.66), (0.0, 1.0, 1.66), (0.4, 0.92, 1.66), (0.46, 0.7, 1.66)], [0.075, 0.085, 0.09, 0.085, 0.075], segments=6, cap_rings=1)
    for s in (-1, 1):
        q.sphere("Tampa", CREME, 0.13, pos=(s * 0.46, 0.76, 1.66), segments=7, rings=5)
        q.cylinder("Tampa", ACO, 0.6, 0.13, (s * 1.3, DOBRADICA[1] + 0.04, DOBRADICA[2]), axis="X", segments=8, **METAL)
    tatu_pintado(q, "Tampa", lambda i: y1 + 0.012 + 0.008 * i)
    (x, y, z), (w, h) = TAMPA_B
    q.aberta("Tampa", C("1D2140"), shape_plano, pontos=[[(x + a, y - 0.012, z + b) for a, b in ret(w, h, 0.16, 2)]], para=(0, -1, 0))

    # ---- a placa: dois paus fincados, o quadro amarelo parafusado e o visor escuro
    (x, y, z), (w, h) = PLACA_T
    for s in (-1, 1):
        q.tube("Placa", TABUAS[1], [(s * 1.6, 0.15, -2.5), (s * 1.62, 1.6, -2.52), (s * 1.6, 2.86, -2.5)], [0.15, 0.14, 0.14], segments=7, cap_rings=1, **WOOD)
        q.dome("Placa", TERRA, 0.36, 0.26, pos=(s * 1.62, 0.0, -2.56), scale=(1, 1, 0.8), segments=9, rings=2)
    g = Q(q, (x, y, z), (0, 180, 0), label="Placa")  # as figuras olham para -Z: aqui viram para +Z
    g.prism("Placa", TINTA, ret(w + 0.2, h + 0.18, 0.3, 3), 0.17, (0, 0, 0.1), plane="XY", bevel=0.03)
    g.aberta("Placa", C("FFC931"), shape_figura, pontos=ret(w, h, 0.24, 3), alto=0.0, beira=False)
    (_, vy, vz), (vw, vh) = VISOR
    g.aberta("Placa", C("1D2140"), shape_figura, pos=(0, vy - y, 0), pontos=ret(vw, vh, 0.16, 2), alto=0.012, beira=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.dome("Placa", ACO, 0.075, 0.035, pos=(sx * (w / 2 - 0.14), sy * (h / 2 - 0.13), 0.0), rot=(-90, 0, 0), segments=7, rings=1, **METAL)
    # em cima da placa, o giroflex da obra (é da Moldura: a caixa da Placa é a medida do que está escrito)
    q.aberta("Moldura", FERRO, k.shape_torno, pos=(1.36, 3.02, -2.4), perfil=[(0.26, -0.04), (0.26, 0.08), (0.2, 0.12)], seg=9, **METAL)
    q.dome("Moldura", C("FF7A1F"), 0.19, 0.34, pos=(1.36, 3.12, -2.4), segments=9, rings=3, **NEON)

    # ---- o poste do lampião
    ax, ay, az = ARGOLA
    q.tube("Moldura", FERRO, [(ax, 0.05, az - 0.62), (ax, 3.2, az - 0.62), (ax, 3.5, az - 0.46), (ax, 3.52, az - 0.16), (ax, 3.36, az)], [0.09, 0.08, 0.075, 0.07, 0.06], segments=7, cap_rings=1, **METAL)
    q.aberta("Moldura", FERRO, k.shape_torno, pos=(ax, 0, az - 0.62), perfil=[(0.32, 0.0), (0.3, 0.1), (0.12, 0.18)], seg=9, topo=False, **METAL)
    lampiao(Q(q, ARGOLA), "Lanterna")
    return m


# ------------------------------------------------------------------------------------------------------------------------ o Doutor Tatu

PELE, PELE2, CASCO, CASCO2, CASCO3 = C("E3A47F"), C("F7CDB0"), C("B5673A"), C("8A4529"), C("D28B57")
COLETE, REFLEXO, CALCA, BOTA = C("FF7424"), C("FFF36B"), C("3F63B8"), C("8A5426")
LUVA = C("FFC24A")
CAB_T = ((0.0, 1.84, -0.06), (0.56, 0.44, 0.5))  # a bola da cabeça
LENTES = ((-0.29, 1.86, -0.54), (0.29, 1.86, -0.54))
JUNTAS_T = {  # rótulo: (o ponto da junta, o eixo)
    "Corpo": ((0, 0.6, 0), (1, 0, 0)), "Cabeca": ((0, 1.5, 0.0), (1, 0, 0)), "Capacete": ((0, 2.1, 0), (1, 0, 0)), "Oculos": ((0, 1.86, -0.5), (1, 0, 0)),
    "BracoE": ((-0.64, 1.34, -0.06), (1, 0, 0)), "BracoD": ((0.64, 1.34, -0.06), (1, 0, 0)), "Pa": ((0.64, 1.34, -0.06), (1, 0, 0)), "Rabo": ((0, 0.5, 0.54), (0, 1, 0))}


def placa_no_ovo(q, label, cor, c, h, lons, lats, fora, para):
    """Um pedaço de casca por cima de um ovo de centro c e meias medidas h: lons e lats em graus (lon 0 é a frente, -Z; lat 90 é o alto)."""
    linhas = []
    for la in lats:
        b = math.radians(la)
        linhas.append([(c[0] + (h[0] + fora) * math.sin(math.radians(lo)) * math.cos(b), c[1] + (h[1] + fora) * math.sin(b), c[2] - (h[2] + fora) * math.cos(math.radians(lo)) * math.cos(b)) for lo in lons])
    q.aberta(label, cor, shape_retalho, frente=linhas, para=para)


def doutor_tatu():
    """O empreiteiro: baixinho, barrigudo, de gravata sem camisa e colete, o casco de cintas nas costas, na testa e no focinho, e o olho do tamanho da lente."""
    m = Peca("DoutorTatu", 4000)
    for label, (p, eixo) in JUNTAS_T.items():
        m.spin(label, p, eixo)
    q = Q(m)

    # ---- as botas e a calça
    for s in (-1, 1):
        q.aberta("Corpo", TINTA, shape_aneis, aneis=[[(s * 0.33 + 0.28 * math.sin(2 * math.pi * i / 10), y, -0.12 - 0.41 * math.cos(2 * math.pi * i / 10)) for i in range(10)] for y in (0.0, 0.11)], tampa0=True, tampa1=True)
        fofo(q, "Corpo", BOTA, (0.53, 0.42, 0.78), (s * 0.33, 0.26, -0.12), k=2.8, n=3, molda=lambda x, y, z: (x, y * (1.0 if z < 0.05 else 1.18), z))
        q.aberta("Corpo", C("C98A4B"), k.shape_torno, pos=(s * 0.33, 0.46, 0.04), perfil=[(0.21, -0.06), (0.26, 0.01), (0.2, 0.1)], seg=9, topo=False)
        q.aberta("Corpo", CALCA, k.shape_torno, pos=(s * 0.3, 0.5, 0.04), perfil=[(0.2, 0.0), (0.29, 0.2)], seg=9, topo=False)
    # ---- a barriga e o casco de tatu-bola: as cintas do meio entre a placa de cima e a de baixo
    q.sphere("Corpo", PELE2, 1.0, pos=(0, 0.96, -0.1), scale=(0.62, 0.58, 0.54), segments=11, rings=6)
    faixas = [(-68, -32, CASCO), (-32, -26, CASCO2), (-26, -8, CASCO3), (-8, -2, CASCO2), (-2, 16, CASCO), (16, 22, CASCO2), (22, 40, CASCO3), (40, 46, CASCO2), (46, 88, CASCO)]
    cc, ch = (0, 1.02, 0.12), (0.82, 0.75, 0.68)
    for a0, a1, cor in faixas:
        fundo = cor == CASCO2
        if fundo:  # a fresta passa por baixo das duas vizinhas: de lado não se vê através dela
            a0, a1 = a0 - 4, a1 + 4
        linhas = []
        for t in ((a0, a1) if fundo or a1 - a0 < 20 else (a0, (a0 + a1) / 2, a1)):
            e = 0.975 if fundo else (1.035 if t not in (a0, a1) else 1.0)
            la = math.radians(t)
            linhas.append([(cc[0] + ch[0] * e * math.sin(lon) * math.cos(la), cc[1] + ch[1] * e * math.sin(la), cc[2] + ch[2] * e * math.cos(lon) * math.cos(la)) for lon in (math.radians(-116 + 23.2 * i) for i in range(11))])
        q.aberta("Corpo", cor, shape_retalho, frente=linhas, para=(0, 0.1, 1))
    for s in (-1, 1):  # a beirada do casco, um rolinho que fecha a casca na frente
        beira = []
        for t in (-66, -36, -6, 24, 54, 80):
            lon, la = math.radians(s * 116), math.radians(t)
            beira.append((cc[0] + ch[0] * math.sin(lon) * math.cos(la), cc[1] + ch[1] * math.sin(la), cc[2] + ch[2] * math.cos(lon) * math.cos(la)))
        q.tube("Corpo", CASCO2, beira, [0.04, 0.075, 0.08, 0.08, 0.075, 0.04], segments=4, cap_rings=1)
    # ---- o colete laranja aberto na frente, com a faixa que brilha, e a gravata de doutor
    bc, bh = (0, 0.98, -0.1), (0.62, 0.6, 0.54)

    def na_barriga(graus, lat, fora):
        lo, la = math.radians(graus), math.radians(lat)
        return (bc[0] + (bh[0] + fora) * math.sin(lo) * math.cos(la), bc[1] + (bh[1] + fora) * math.sin(la), bc[2] - (bh[2] + fora) * math.cos(lo) * math.cos(la))
    for s in (-1, 1):
        for cor, l0, l1, f in ((COLETE, -34, -8, 0.05), (REFLEXO, -8, 6, 0.06), (COLETE, 6, 58, 0.05)):
            lats = (l0, l1) if l1 - l0 < 30 else (l0, (l0 + l1) / 2, l1)
            q.aberta("Corpo", cor, shape_retalho, frente=[[na_barriga(s * g, la, f) for g in (22 + max(0, la) * 0.12, 50, 80, 108)] for la in lats], para=(s * 0.6, 0.2, -1))
        q.tube("Corpo", C("D9541A"), [na_barriga(s * (22 + max(0, la) * 0.12), la, 0.045) for la in (-34, -8, 20, 58)], [0.03, 0.035, 0.035, 0.03], segments=4, cap_rings=1)
        q.prism("Corpo", BRANCO, [(0, 0), (s * 0.21, 0.05), (s * 0.14, -0.15)], 0.05, (0, 1.46, -0.52), (-24, 0, 0), plane="XY")
    q.prism("Corpo", VERMELHO, [(-0.08, 0.06), (0.08, 0.06), (0.05, -0.07), (-0.05, -0.07)], 0.08, (0, 1.4, -0.57), (-16, 0, 0), plane="XY")
    q.prism("Corpo", VERMELHO, [(-0.045, 0.0), (0.045, 0.0), (0.105, -0.36), (0.0, -0.46), (-0.105, -0.36)], 0.06, (0, 1.34, -0.6), (2, 0, 0), plane="XY")
    # ---- o cinto, com a fivela e a trena
    q.aberta("Corpo", C("6B4020"), k.shape_torno, pos=(0, 0.66, -0.06), scale=(1, 1, 0.9), perfil=[(0.58, -0.09), (0.64, -0.05), (0.645, 0.06), (0.6, 0.1)], seg=12, topo=False)
    q.box("Corpo", OURO, (0.24, 0.2, 0.07), (0, 0.66, -0.64), bevel=0.03, segments=1, **METAL)
    q.cylinder("Corpo", C("FFD84A"), 0.16, 0.17, (0.4, 0.62, -0.53), rot=(0, -34, 0), axis="Z", segments=10)
    q.cylinder("Corpo", TINTA, 0.18, 0.08, (0.405, 0.62, -0.54), rot=(0, -34, 0), axis="Z", segments=7)

    # ---- o rabo de anéis
    linha, raios = curve([(0, 0.5, 0.5), (0, 0.42, 0.82), (0, 0.5, 1.1), (0, 0.72, 1.26)], [0.22, 0.17, 0.115, 0.05], 2)
    gomos(q, "Rabo", (CASCO, CASCO2, CASCO3), linha, raios, lados=6)

    # ---- os braços: a manga dobrada, o braço e a luva; o direito segura a pá
    for s, label in ((-1, "BracoE"), (1, "BracoD")):
        g = Q(q, label=label)
        g.sphere(label, BRANCO, 1.0, pos=(s * 0.67, 1.33, -0.07), scale=(0.21, 0.22, 0.22), segments=8, rings=5)
        g.aberta(label, C("E4E8F4"), k.shape_torno, pos=(s * 0.745, 1.2, -0.1), rot=(14, 0, s * 20), perfil=[(0.14, -0.08), (0.185, 0.0), (0.14, 0.08)], seg=8, topo=False)
        g.limb(label, PELE, (s * 0.72, 1.24, -0.1), (s * 0.84, 0.98, -0.28), 0.12, 0.11, segments=7, rings=1)
        mx, my, mz = s * 0.86, 0.9, -0.34
        g.aberta(label, OURO2, k.shape_torno, pos=(s * 0.845, 1.0, -0.285), rot=(34, 0, s * 18), perfil=[(0.12, -0.08), (0.175, 0.0), (0.12, 0.09)], seg=8, topo=False)
        g.sphere(label, LUVA, 1.0, pos=(mx, my, mz), scale=(0.17, 0.17, 0.18), segments=8, rings=5)
        for y in (0.1, 0.0, -0.1):  # os três dedos fechados em volta do cabo e o dedão
            g.tube(label, LUVA, [(mx + s * 0.12, my + y, mz - 0.03), (mx + s * 0.05, my + y, mz - 0.18), (mx - s * 0.09, my + y - 0.01, mz - 0.16)], 0.062, segments=5, cap_rings=1)
        g.limb(label, LUVA, (mx - s * 0.12, my + 0.03, mz + 0.02), (mx - s * 0.13, my + 0.15, mz - 0.12), 0.06, segments=5, rings=1)

    # ---- a cabeça: a cara comprida de tatu, de testa, nuca e focinho encouraçados, a boca aberta com os dois dentões e as orelhas em pé
    c, h = CAB_T
    q.sphere("Cabeca", PELE, 1.0, pos=c, scale=h, segments=12, rings=7)
    for lats, cor, f in (((-34, -12), CASCO, 0.05), ((-16, -1), CASCO2, 0.03), ((-5, 17), CASCO3, 0.055), ((13, 27), CASCO2, 0.03), ((23, 50), CASCO, 0.05)):
        placa_no_ovo(q, "Cabeca", cor, c, h, [104 + 152 * i / 6 for i in range(7)], lats, f, (0, 0.1, 1))  # a nuca de cintas
    fc, fh = (0, 1.65, -0.62), (0.29, 0.235, 0.5)
    q.sphere("Cabeca", PELE, 1.0, pos=fc, scale=fh, rot=(6, 0, 0), segments=11, rings=7)
    for z0, z1, cor, f in ((-0.66, -0.76, CASCO3, 0.022), (-0.78, -0.88, CASCO, 0.022), (-0.9, -0.99, CASCO3, 0.022)):
        linhas = []  # três plaquinhas em cima do focinho, uma mordendo a outra
        for z in (z0, z1):
            e = math.sqrt(max(0.0, 1 - ((z - fc[2]) / fh[2]) ** 2))
            linhas.append([(fc[0] + (fh[0] * e + fo) * math.sin(math.radians(t)), fc[1] + (fh[1] * e + fo) * math.cos(math.radians(t)) + 0.105 * (z - fc[2]) * -1, z) for t, fo in ((-60, -0.02), (-30, f), (0, f), (30, f), (60, -0.02))])  # a beirada entra na pele
        q.aberta("Cabeca", cor, shape_retalho, frente=linhas, para=(0, 1, 0))
    q.dome("Cabeca", PELE2, 0.225, 0.4, pos=(0, 1.6, -0.76), rot=(-86, 0, 0), scale=(1.1, 1, 0.8), segments=11, rings=2)
    q.sphere("Cabeca", C("5A2A33"), 1.0, pos=(0, 1.735, -1.16), scale=(0.15, 0.115, 0.1), segments=8, rings=5)
    q.dome("Cabeca", BRANCO, 0.038, 0.015, pos=(-0.045, 1.8, -1.24), rot=aim(Vector((-0.3, 0.7, -0.7))), scale=(1.4, 1, 1), segments=6, rings=1)
    # o queixo e a boca aberta
    q.sphere("Cabeca", PELE2, 1.0, pos=(0, 1.42, -0.62), rot=(-10, 0, 0), scale=(0.21, 0.1, 0.34), segments=9, rings=4)
    q.sphere("Cabeca", C("7A1F33"), 1.0, pos=(0, 1.475, -0.7), scale=(0.18, 0.09, 0.29), segments=8, rings=4)
    for s in (-1, 1):
        q.prism("Cabeca", BRANCO, [(-0.052, 0.09), (0.052, 0.09), (0.045, -0.06), (0.025, -0.085), (-0.025, -0.085), (-0.045, -0.06)], 0.05, (s * 0.054, 1.455, -1.0), (8, 0, 0), plane="XY")
        q.dome("Cabeca", C("F28A78"), 0.1, 0.03, pos=(s * 0.37, 1.63, -0.42), rot=aim(Vector((s * 0.7, -0.1, -0.7))), segments=8, rings=1)
        # a orelha comprida, em pé para fora do capacete, com o miolo rosa virado para a frente
        g = Q(q, (s * 0.54, 1.9, 0.02), (-6, s * -14, s * -34))
        g.sphere("Cabeca", PELE, 1.0, pos=(0, 0.36, 0), scale=(0.17, 0.42, 0.08), segments=8, rings=6)
        g.dome("Cabeca", C("F5A7A0"), 0.105, 0.03, pos=(0, 0.38, -0.066), rot=(-90, 0, 0), scale=(1, 1, 2.7), segments=8, rings=1)
    # a máscara de nascença atrás dos óculos: parente de todo mundo desta avenida
    q.aberta("Cabeca", C("5A3324"), shape_casca, c=c, h=h, lados=[-100 + 25 * i for i in range(9)], altos=[lambda a: -14, lambda a: 28], fora=0.022, dobra=0.022)
    # o lápis atrás da orelha
    g = Q(q, (0.62, 1.98, -0.16), (84, -8, 0))
    g.cylinder("Cabeca", C("FFB52E"), 0.56, 0.048, segments=6)
    g.cylinder("Cabeca", C("F28AA0"), 0.1, 0.054, (0, 0.32, 0), segments=6)
    g.aberta("Cabeca", CREME, k.shape_torno, pos=(0, -0.28, 0), rot=(180, 0, 0), perfil=[(0.048, 0.0), (0.0, 0.15)], seg=6)

    # ---- os óculos de fundo de garrafa: o aro, dois degraus de vidro e o olhão lá no fundo
    for s, (x, y, z) in zip((-1, 1), LENTES):
        g = Q(q, (x, y, z), (-90, s * -7, 0), label="Oculos")
        g.torus("Oculos", C("E23B2E"), 0.265, 0.054, pos=(0, 0.1, 0), segments=14, tube_segments=4)
        g.aberta("Oculos", TINTA, shape_piso, pontos=[(0.265 * math.cos(math.pi * i / 4), 0.09, -0.265 * math.sin(math.pi * i / 4)) for i in range(8)], cima=False)  # de trás não se vê através da lente
        g.aberta("Oculos", C("D9F4FF"), k.shape_torno, perfil=[(0.25, 0.09), (0.2, 0.135)], seg=14, topo=False)
        g.aberta("Oculos", C("A6DDF5"), k.shape_torno, perfil=[(0.2, 0.135), (0.155, 0.125)], seg=14, topo=False)
        g.dome("Oculos", BRANCO, 0.165, 0.085, pos=(0, 0.12, 0), segments=13, rings=2)
        g.dome("Oculos", TINTA, 0.084, 0.03, pos=(-s * 0.03, 0.188, 0.0), scale=(1, 1, 1.12), segments=9, rings=1)
        g.dome("Oculos", BRANCO, 0.032, 0.012, pos=(-s * 0.03 - 0.026, 0.213, -0.036), segments=6, rings=1)
        g.aberta("Oculos", BRANCO, shape_plano, pontos=[[(0.21 * math.cos(t), 0.142, -0.21 * math.sin(t)) for t in (2.0, 2.3, 2.6)] + [(0.184 * math.cos(t), 0.142, -0.184 * math.sin(t)) for t in (2.6, 2.3, 2.0)]], para=(0, 1, 0))
        q.limb("Oculos", C("E23B2E"), (s * 0.54, 1.88, -0.52), (s * 0.585, 1.9, 0.02), 0.036, segments=5, rings=1)
    q.tube("Oculos", C("E23B2E"), [(-0.07, 1.88, -0.63), (0, 1.92, -0.66), (0.07, 1.88, -0.63)], 0.042, segments=5, cap_rings=1)

    # ---- o capacete amarelo, com o friso, a aba, a lanterna e o tranco de um dia de trabalho
    g = Q(q, (0, 2.14, 0.02), (-7, 0, 3), label="Capacete")
    g.aberta("Capacete", C("FFC421"), k.shape_torno, perfil=[(0.62, 0.0), (0.6, 0.18), (0.48, 0.34), (0.26, 0.445), (0.0, 0.475)], seg=15)
    g.aberta("Capacete", TINTA, shape_piso, pontos=[(0.61 * math.cos(2 * math.pi * i / 15), 0.02, -0.61 * math.sin(2 * math.pi * i / 15)) for i in range(15)], cima=False)  # o forro: de baixo não se vê o céu
    aba = [[(r * math.sin(math.radians(a)), y - 0.03 * math.cos(math.radians(a)), -r * 1.02 * math.cos(math.radians(a)) - e * max(0.0, math.cos(math.radians(a))) ** 2) for a in range(0, 360, 24)] for r, y, e in ((0.6, 0.03, 0.0), (0.71, -0.01, 0.17), (0.7, -0.05, 0.165), (0.6, -0.03, 0.0))]
    g.aberta("Capacete", C("F2A512"), shape_aneis, aneis=aba)
    for x, w in ((0.0, 0.085), (-0.27, 0.055), (0.27, 0.055)):
        crista = [(x, 0.07 + 0.43 * math.sin(math.radians(t)) * (1 if x == 0 else 0.93), -0.63 * math.cos(math.radians(t)) * (1 if x == 0 else 0.9)) for t in range(12, 170, 26)]
        g.tube("Capacete", C("FFDB6A"), crista, w, segments=4, cap_rings=1)
    g.aberta("Capacete", TINTA, k.shape_torno, pos=(0, 0.19, -0.56), rot=(-98, 0, 0), perfil=[(0.15, 0.0), (0.175, 0.12), (0.13, 0.17), (0.12, 0.13)], seg=11, topo=False)
    g.dome("Capacete", C("FFF6C4"), 0.135, 0.07, pos=(0, 0.175, -0.68), rot=(-98, 0, 0), segments=10, rings=2, **NEON)

    # ---- a pá: o cabo com a pega em D e a folha funda
    g = Q(q, (0.86, 0, -0.36), label="Pa")
    g.cylinder("Pa", C("D9A45C"), 1.4, 0.055, (0, 1.18, 0), segments=7, **WOOD)
    g.loop("Pa", C("E8452F"), [(-0.05, 1.84, 0), (-0.17, 1.98, 0), (-0.15, 2.08, 0), (0.15, 2.08, 0), (0.17, 1.98, 0), (0.05, 1.84, 0)], 0.05, 0.055, normal=(0, 0, 1), segments=5)
    g.aberta("Pa", FERRO, k.shape_torno, perfil=[(0.06, 0.42), (0.1, 0.46), (0.085, 0.66), (0.055, 0.7)], seg=7, topo=False, **METAL)
    larg = [(0.23, 0.46, 0.0), (0.27, 0.36, -0.03), (0.25, 0.18, -0.04), (0.16, 0.05, -0.02), (0.02, 0.0, 0.0)]
    for lado in (-1, 1):
        linhas = [[(w * u, y, z - 0.09 * u * u + lado * (0.02 if abs(u) < 1 and 0 < i < 4 else 0.0) + 0.05) for u in (-1, -0.5, 0, 0.5, 1)] for i, (w, y, z) in enumerate(larg)]  # as duas faces se encontram na beirada
        g.aberta("Pa", ACO, shape_retalho, frente=linhas, para=(0, 0, lado), **METAL)
    return m


# ------------------------------------------------------------------------------------------------------------------- o carrinho de mina


def carrinho(nome, cores, rico):
    """A caçamba gorda de beirada de ferro, com a cara pintada na frente. cores: caixa, faixa, ferragem, roda, miolo, banco, forro."""
    m = Peca(nome, 1500, view=(-0.8, 0.6, -1.3))
    m.separate("Caixa")
    for label, z in (("RodaF", -RODA_Z), ("RodaT", RODA_Z)):
        m.spin(label, (0, RODA_Y, z), (1, 0, 0))
    q = Q(m)
    caixa, faixa, ferragem, rodas, miolo, banco, forro = cores
    metal = "Metal" if rico else ""

    def volta(w, d, y, r=0.3):
        return [(x, y, z) for x, z in lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], r, 2)]
    # por fora: o fundo, a parede que abre para cima e a faixa pintada
    q.aberta("Caixa", caixa, shape_aneis, aneis=[volta(1.5, 2.5, 0.68, 0.2), volta(1.84, 2.86, 0.78), volta(1.98, 3.0, 1.12)], tampa0=True, material=metal)
    q.aberta("Caixa", faixa, shape_aneis, aneis=[volta(1.98, 3.0, 1.12), volta(2.05, 3.08, 1.3)], material=metal)
    q.aberta("Caixa", caixa, shape_aneis, aneis=[volta(2.05, 3.08, 1.3), volta(2.2, 3.24, 1.7)], material=metal)
    q.aberta("Caixa", forro, shape_aneis, aneis=[volta(2.0, 3.04, 1.72, 0.24), volta(1.76, 2.76, 0.92, 0.22)], dentro=True)
    q.aberta("Caixa", forro, shape_piso, pontos=volta(1.76, 2.76, 0.92, 0.22))
    q.loop("Caixa", ferragem, volta(2.16, 3.2, 1.73, 0.3), 0.1, 0.12, normal=(0, 1, 0), segments=4 if rico else 5, **METAL)
    # as costelas de ferro, os para-choques e o chassi
    for s in (-1, 1):
        for z in (-0.62, 0.62):
            q.box("Caixa", ferragem, (0.09, 0.95, 0.2), (s * 1.045, 1.24, z), rot=(0, 0, s * -10.5), **METAL)
        for z in (-1, 1):
            q.cylinder("Caixa", ferragem, 0.4, 0.09, (s * 0.56, 0.6, z * 1.55), axis="Z", segments=5, **METAL)
            q.cylinder("Caixa", ferragem, 0.1, 0.19, (s * 0.56, 0.6, z * 1.75), axis="Z", segments=8, **METAL)
    q.box("Caixa", FERRO2, (1.36, 0.2, 3.0), (0, 0.6, 0), **METAL)
    # o banco de almofada, com o encosto
    fofo(q, "Caixa", banco, (1.56, 0.4, 0.94), (0, 1.04, 0.84), k=3.4, n=2)
    fofo(q, "Caixa", banco, (1.56, 0.8, 0.34), (0, 1.48, 1.3), (-8, 0, 0), k=3.4, n=2 if rico else 3)
    # a cara: os dois olhos desconfiados, o farol de nariz e o sorriso de dentes, pintados na chapa da frente
    g = Q(q, (0, 1.22, -1.545), (-10.5, 0, 0))
    for s in (-1, 1):
        g.dome("Caixa", BRANCO, 0.22, 0.06, pos=(s * 0.52, 0.2, 0.02), rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=10, rings=1)
        g.dome("Caixa", TINTA, 0.1, 0.03, pos=(s * 0.46, 0.17, -0.034), rot=(-90, 0, 0), segments=8, rings=1)
        g.prism("Caixa", C("8E1F1A") if not rico else C("C9760E"), [(-0.27, -0.02), (0.27, -0.02), (0.22, 0.12), (-0.22, 0.12)], 0.09, (s * 0.52, 0.33, -0.03), (0, 0, s * 15), plane="XY")
    q.aberta("Caixa", ferragem, k.shape_torno, pos=(0, 1.24, -1.5), rot=(-99, 0, 0), perfil=[(0.25, 0.0), (0.255, 0.18), (0.205, 0.23), (0.2, 0.12)], seg=10, topo=False, **METAL)
    q.dome("Caixa", C("FFF3B0"), 0.2, 0.1, pos=(0, 1.265, -1.65), rot=(-99, 0, 0), segments=10, rings=2, **NEON)
    boca = [(-0.62, -0.12), (-0.3, -0.24), (0.3, -0.24), (0.62, -0.12), (0.44, -0.36), (0.0, -0.42), (-0.44, -0.36)]
    g.aberta("Caixa", TINTA, shape_figura, pos=(0, 0.02, 0.05), pontos=boca, alto=0.03, beira=False)
    for i, x in enumerate((-0.36, -0.12, 0.12, 0.36)):
        g.aberta("Caixa", BRANCO, shape_figura, pos=(x, -0.255 + 0.03 * (abs(x) > 0.2), 0.01), pontos=[(-0.1, 0.02), (0.1, 0.02), (0.05, -0.11), (-0.05, -0.11)], alto=0.0, beira=False)
    if rico:  # a coroa em cima do farol, com as pedras
        n, pontas = 10, 5
        base = [(0.36 * math.cos(math.pi * (j / pontas + 0.5)), 1.8, -1.5 + 0.2 * math.sin(math.pi * (j / pontas + 0.5))) for j in range(n)]
        alto = [(0.45 * math.cos(math.pi * (j / pontas + 0.5)), 2.32 if j % 2 else 2.04, -1.5 + 0.25 * math.sin(math.pi * (j / pontas + 0.5))) for j in range(n)]
        q.aberta("Caixa", C("FFE27A"), shape_aneis, aneis=[base, alto], **METAL)
        q.aberta("Caixa", OURO2, shape_aneis, aneis=[[(x * 0.86, y, -1.5 + (z + 1.5) * 0.86) for x, y, z in base], alto], dentro=True, **METAL)
        for j in range(1, n, 2):
            x, y, z = alto[j]
            q.sphere("Caixa", C("FF4F7B") if j % 4 == 1 else C("4FC3FF"), 0.09, pos=(x, y + 0.04, z), segments=6, rings=2)
    # ---- as rodas: o aro com o ressalto de trilho, três raios e a calota
    for label, z in (("RodaF", -RODA_Z), ("RodaT", RODA_Z)):
        g = Q(q, (0, RODA_Y, z), label=label)
        g.cylinder(label, FERRO2, 1.8, 0.075, axis="X", segments=5, **METAL)
        for s in (-1, 1):
            w = Q(g, (s * BITOLA, 0, 0), (0, 0, s * -90))
            w.aberta(label, rodas, k.shape_torno, perfil=[(0.47, -0.1), (0.4, -0.04), (0.4, 0.09), (0.31, 0.11), (0.29, 0.02)], seg=12, topo=False, **METAL)
            w.aberta(label, FERRO2, shape_piso, pontos=[(0.3 * math.cos(2 * math.pi * i / 8), 0.025, -0.3 * math.sin(2 * math.pi * i / 8)) for i in range(8)], **METAL)
            w.aberta(label, rodas, shape_piso, pontos=[(0.47 * math.cos(2 * math.pi * i / 12), -0.1, -0.47 * math.sin(2 * math.pi * i / 12)) for i in range(12)], cima=False, **METAL)
            for i in range(3):
                w.box(label, rodas, (0.62, 0.07, 0.1), (0, 0.04, 0), rot=(0, 60 * i, 0), **METAL)
            w.dome(label, miolo, 0.14, 0.09, pos=(0, 0.07, 0), segments=8, rings=1, **METAL)
    return m


def carrinho_comum():
    return carrinho("Carrinho", (C("E0452F"), C("FFC634"), C("AEB7CC"), C("8E97AE"), OURO, C("3F63B8"), C("4A3230")), False)


def carrinho_ouro():
    return carrinho("CarrinhoOuro", (OURO, C("FFF4E2"), C("FFE27A"), C("FFC634"), C("E0314F"), C("C4224A"), C("6A2440")), True)


# ---------------------------------------------------------------------------------------------------------------------- o pedaço de túnel


class Trecho(Peca):
    """A Peca em que a sombra lisa atravessa também a emenda de um trecho no outro: a ponta de lá e a de cá são os mesmos pontos, 12 adiante."""

    def realize(self):
        objetos = super().realize()
        pontas = {}
        for o in objetos:
            for f in o.data.polygons:
                for i in f.vertices:
                    c = o.data.vertices[i].co
                    if abs(abs(c.y) - 6) < 1e-4 and o.name.startswith("Terra_"):  # o y do Blender é o -z daqui
                        pontas.setdefault((round(c.x, 3), round(c.z, 3)), []).append(f.normal * f.area)
        for o in objetos:
            if o.name.startswith("Terra_"):
                normais = [n.vector.copy() for n in o.data.corner_normals]
                for f in o.data.polygons:
                    for v, volta in zip(f.vertices, f.loop_indices):
                        c = o.data.vertices[v].co
                        if abs(abs(c.y) - 6) < 1e-4:
                            normais[volta] = sum(pontas[(round(c.x, 3), round(c.z, 3))], Vector()).normalized()
                o.data.normals_split_custom_set([tuple(n) for n in normais])
        return objetos


def desenterra(m, terra):
    """Tira do que está enfiado na terra (a pedra, a ponta da viga, o rabo da minhoca) o pedaço que ela esconde. De dentro do túnel ninguém vê, e a parede
    só existe por dentro: o triângulo rende mais no que aparece. `terra` são as cores da parede e do chão."""
    terra = {lp.hexcolor(c) for c in terra}
    pontos, faces = [], []
    for chave, g in m.groups.items():
        for f in g["bm"].faces if chave[0] in terra else ():
            for z in (-12, 0, 12):  # os vizinhos também: de longe se vê por cima da emenda
                faces.append(range(len(pontos), len(pontos) + len(f.verts)))
                pontos += [v.co + Vector((0, 0, z)) for v in f.verts]
    parede = BVHTree.FromPolygons(pontos, [tuple(f) for f in faces])
    olhos = [Vector((x, y, z)) for x in (-2.3, -0.9, 0.9, 2.3) for y in (0.3, 1.4, 2.9, 4.6) for z in (-9, -6, -4.4, -3, -1.5, 0, 1.5, 3, 4.4, 6, 9)]

    def aparece(p):
        return any(parede.ray_cast(o, (p - o).normalized(), (p - o).length - 0.02)[0] is None for o in olhos)
    for chave, g in m.groups.items():
        if chave[0] not in terra and g["label"] in ("Terra", "Trilho"):
            fundo = [f for f in g["bm"].faces if not any(aparece(p) for p in [f.calc_center_median()] + [v.co for v in f.verts])]
            bmesh.ops.delete(g["bm"], geom=fundo, context="FACES")
    for chave in [c for c, g in m.groups.items() if not g["bm"].faces]:
        del m.groups[chave]  # a cor que só existia enterrada


def trecho():
    """Um pedaço de 12: a terra em camadas, redonda e torta (as duas pontas são iguais, então um emenda no outro), a escora com o lampião, os trilhos e as
    coisas que todo tatu acha cavando: pedra, cristal, osso e uma minhoca que também usa máscara."""
    m = Trecho("TunelTrecho", 2500, view=(0.0, 0.1, 1.4))
    for label in ("Terra", "Trilho"):
        m.separate(label)
    m.spin("Lampiao", (-1.9, 4.2, 0.0), (0, 0, 1))
    q = Q(m)
    n, voltas_ = 22, 9
    pe = (-0.1, 0.75, 1.6)  # a parede desce reta até o chão, e daí para cima é um arco

    def ponto(i, j):
        """i: de 0 (o pé da parede direita) a n (o da esquerda), por cima; j: ao longo do túnel. As ondas fecham em 12: a ponta de um é a do outro."""
        lado, k_ = (1, i) if i <= n / 2 else (-1, n - i)
        f = 2 * math.pi * j / (voltas_ - 1)
        onda = 0.13 * math.sin(1.9 * i + f) + 0.06 * math.sin(3.3 * i - 2 * f + 1) if 0 < i < n else 0.0
        if k_ < 3:
            return (lado * (3.42 + 0.05 * k_ + onda), pe[k_] + 0.4 * onda, -6 + 12 * j / (voltas_ - 1))
        a = math.pi * (i - 3 + 0.62 * math.sin(f + 1.1 * i) * min(1.0, (k_ - 3) / 2)) / (n - 6)  # as camadas da terra ondulam: nenhuma risca reta
        return ((3.56 + onda) * math.cos(a), 2.35 + (3.62 + onda) * math.sin(a), -6 + 12 * j / (voltas_ - 1))
    m.macio([ponto(i, j) for i in range(n + 1) for j in range(voltas_)])
    for i0, i1, cor in ((0, 2, TERRA2), (2, 4, TERRA), (4, 5, TERRA4), (5, 9, TERRA), (9, 13, TERRA2), (13, 17, TERRA), (17, 18, TERRA4), (18, 20, TERRA), (20, 22, TERRA2)):
        x, y, _ = ponto((i0 + i1) // 2, 0)
        q.aberta("Terra", cor, shape_retalho, frente=[[ponto(i, j) for j in range(voltas_)] for i in range(i0, i1 + 1)], para=(-x, 2.35 - y if y > 2.35 else 0.0, 0))
    # o chão batido, com o monte de cascalho entre os trilhos
    xs = (-3.75, -2.4, -1.4, -0.6, 0.6, 1.4, 2.4, 3.75)
    ys = (0.0, 0.0, 0.02, 0.08, 0.08, 0.02, 0.0, 0.0)
    q.aberta("Terra", TERRA3, shape_retalho, frente=[[(x, y, z) for x, y in zip(xs, ys)] for z in (-6, 6)], para=(0, 1, 0))
    for x, y, z, r, cor in ((-3.0, 0.1, -4.1, 0.75, C("8E94AC")), (-2.7, 0.0, -3.2, 0.4, C("A5AAC0")), (3.05, 0.1, 1.9, 0.7, C("8E94AC")), (2.75, 0.0, 2.8, 0.36, C("A5AAC0")), (3.3, 3.1, -3.4, 0.55, C("8E94AC")),
                            (-3.0, 4.1, 2.8, 0.5, C("A5AAC0")), (0.9, 5.85, 3.6, 0.55, C("8E94AC")), (-0.9, 5.9, -4.0, 0.42, C("A5AAC0"))):
        q.sphere("Terra", cor, r, pos=(x, y, z), rot=(20 * x, 35 * z, 12), scale=(1, 0.8, 1.15), segments=9, rings=6)
    # os cristais acesos, de dois jeitos: cada faceta num tom
    azul, rosa = (C("55E3FF"), C("A8F4FF"), C("27B9EC")), (C("FF7BD5"), C("FFB8EC"), C("E253B4"))
    for i, (x, y, z, eixo, tons, t) in enumerate(((-3.4, 1.7, 4.5, (1, 0.35, -0.2), azul, 1.15), (-3.45, 2.15, 4.95, (1, 0.9, 0.3), azul, 0.8), (-3.35, 1.3, 5.0, (1, -0.2, 0.5), azul, 0.7),
                                                  (3.4, 1.6, -4.9, (-1, 0.5, 0.2), rosa, 1.1), (3.4, 1.15, -4.4, (-1, 0.05, 0.5), rosa, 0.75))):
        g = Q(q, (x, y, z), aim(Vector(eixo)))
        hexa = lambda r, y: [(r * math.cos(math.pi * j / 3), y, r * math.sin(math.pi * j / 3)) for j in range(6)]  # noqa: E731
        lapida(g, "Terra", tons, [hexa(0.17 * t, 0.0), hexa(0.23 * t, 0.6 * t), [(0, 1.0 * t, 0)]], (0, 0.4 * t, 0), material="Neon", semente=i + 2)
    # o osso que alguém enterrou e a minhoca mascarada, que olha para quem vem vindo (+Z)
    g = Q(q, (-3.2, 2.6, -2.2), (62, 0, -8))
    g.limb("Terra", CREME, (0, -0.42, 0), (0, 0.42, 0), 0.1, segments=6, rings=1)
    for s in (-1, 1):
        for d in (-0.11, 0.11):
            g.sphere("Terra", CREME, 0.15, pos=(0, s * 0.5, d), segments=6, rings=4)
    linha, rs = curve([(3.6, 2.5, 3.6), (2.95, 2.5, 3.7), (2.62, 2.85, 3.85), (2.58, 3.25, 3.9)], [0.22, 0.22, 0.21, 0.2], 2)
    q.tube("Terra", C("F58E8E"), linha, rs, segments=10, cap_rings=3)
    cabeca = Q(q, (2.58, 3.22, 3.9), (0, 160, 0))
    cabeca.aberta("Terra", TINTA, k.shape_torno, perfil=[(0.2, -0.09), (0.222, -0.06), (0.222, 0.08), (0.2, 0.11)], seg=12, topo=False)
    for s in (-1, 1):
        cabeca.dome("Terra", BRANCO, 0.097, 0.085, pos=(s * 0.095, 0.02, -0.165), rot=(-90, s * -25, 0), segments=13, rings=2)
        cabeca.dome("Terra", TINTA, 0.048, 0.026, pos=(s * 0.099, 0.012, -0.24), rot=(-90, s * -7, 0), segments=10, rings=1)
        cabeca.dome("Terra", BRANCO, 0.016, 0.01, pos=(s * 0.099 + 0.016, 0.034, -0.2585), rot=(-90, s * -7, 0), segments=5, rings=1)
    sorriso = [(0.204 * math.sin(math.radians(a)), -0.165 - 0.05 * math.cos(math.radians(a * 2.2)), -0.204 * math.cos(math.radians(a))) for a in (-38, -20, 0, 20, 38)]
    cabeca.tube("Terra", TINTA, sorriso, [0.008, 0.016, 0.018, 0.016, 0.008], segments=4, cap_rings=1)
    # as raízes que furaram o teto
    for x, z, comp in ((-0.7, 2.2, 1.0), (0.6, -1.9, 0.8)):
        linha, rs = curve([(x, 6.2, z), (x + 0.12, 6.0 - comp * 0.5, z + 0.06), (x - 0.05, 6.0 - comp, z), (x + 0.12, 5.8 - comp, z + 0.05)], [0.13, 0.085, 0.05, 0.015], 2)
        q.tube("Terra", C("C79A6A"), linha, rs, segments=5, cap_rings=1)

    # ---- a escora de madeira, com o lampião pendurado (é da Terra: fica parada)
    for s in (-1, 1):
        q.tube("Terra", TABUAS[1], [(s * 2.98, -0.05, 0.04 * s), (s * 2.9, 2.2, 0.0), (s * 2.86, 4.5, -0.03 * s)], [0.27, 0.25, 0.25], segments=8, cap_rings=1, **WOOD)
        q.aberta("Terra", FERRO, k.shape_torno, pos=(s * 2.88, 3.9, 0), rot=(0, 0, s * 1), perfil=[(0.25, -0.1), (0.3, -0.07), (0.3, 0.07), (0.25, 0.1)], seg=8, topo=False, **METAL)
        q.limb("Terra", TABUAS[3], (s * 2.75, 3.4, 0), (s * 1.95, 4.35, 0), 0.14, segments=6, rings=1, **WOOD)
    tora(q, "Terra", TABUAS[2], (-3.3, 4.56, 0.03), (3.3, 4.5, -0.03), 0.27, n=8)
    lampiao(Q(q, (-1.9, 4.24, 0)), "Lampiao", 1.25)

    # ---- os trilhos e os dormentes
    for i in range(6):
        z = -5 + 2 * i
        bloco(q, "Trilho", TABUAS[i % 5], (3.1 + 0.12 * ((i * 7) % 3), 0.2, 0.52), (0.04 * ((i * 5) % 3 - 1), 0.07, z), (0, (i * 37) % 7 - 3, 0), r=0.06, material="Wood")
    perfil = ((-0.14, 0.14), (-0.05, 0.2), (-0.1, 0.26), (-0.1, TRILHO), (0.1, TRILHO), (0.1, 0.26), (0.05, 0.2), (0.14, 0.14))
    for s in (-1, 1):
        q.aberta("Trilho", C("B9C3D8"), shape_retalho, frente=[[(s * BITOLA + u, v, z) for u, v in perfil] for z in (-6, 6)], para=(0, 1, 0), **METAL)
    desenterra(m, (TERRA, TERRA2, TERRA3, TERRA4))
    return m


# ------------------------------------------------------------------------------------------------------------------------- a tábua do mapa


def mapa_linhas():
    """A tábua do mapa das linhas: quatro ripas aparafusadas, com a face lisa para o jogo pintar, e o capacete do dono pendurado na quina."""
    m = Peca("MapaLinhas", 800, view=(0.3, 0.15, 1.4))
    m.separate("Tabua")
    q = Q(m, label="Tabua")
    for x in (-1.6, 1.6):
        bloco(q, "Tabua", TABUAS[1], (0.4, 2.5, 0.14), (x, 0, -0.14), r=0.04, material="Wood")
    for i, w in enumerate((4.44, 4.6, 4.5, 4.4)):
        y = 0.975 - i * 0.65
        bloco(q, "Tabua", TABUAS[(i * 2) % 5], (w, 0.635, 0.16), (0.03 * (i % 2), y, 0.0), r=0.05, material="Wood")
        for x in (-2.02, 2.02):
            q.dome("Tabua", ACO, 0.075, 0.045, pos=(x, y + 0.02, 0.078), rot=(90, 0, 0), segments=7, rings=1, **METAL)
    # o papel da planta, colado por cima, com a beirada comida: é onde as linhas são pintadas
    w, h = MAPA
    rng = random.Random(9)
    borda = [(x + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.02, 0.02)) for x, y in lp.rounded_outline([(-w / 2 + 0.24, -h / 2), (w / 2 - 0.24, -h / 2), (w / 2 - 0.24, h / 2), (-w / 2 + 0.24, h / 2)], 0.08, 1)]
    q.aberta("Tabua", C("FFE9BE"), shape_plano, pontos=[[(x, y, 0.094) for x, y in borda]], para=(0, 0, 1))
    return m


def build():
    return [alcapao(), doutor_tatu(), carrinho_comum(), carrinho_ouro(), trecho(), mapa_linhas()]


if __name__ == "__main__":
    lp.run(build)
