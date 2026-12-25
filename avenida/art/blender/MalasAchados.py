"""O que sai das malas trancadas (Malas.py) e o que o Zé Gazua usa. Frente para -Z, a peça Pivot na origem.

  Achado<Nome>  os oito achados do painel da bancada, todos com cara de gente. A origem é o meio das COSTAS, que encostam no prato do gancho
                (z = 0); a frente dele sai para -Z (até 0,85) e cada um cabe em 1,3 x 1,3. O gancho entra nele por trás.
  Gazua<Nome>   as ferramentas do Zé. A origem é o meio do cabo, na palma da pata, com o cabo em pé (+Y é a ponta que trabalha).

Rodar: python3 avenida/art/blender/build_all.py MalasAchados"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim, on_ball  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import (ACO, ACO2, BRANCO, CREME, LARANJA, MASCARA, METAL, NEON, OURO, OURO2, ROSA, TINTA, VERMELHO, WOOD, Peca, Q, estrela, gomos, no_torno, ret,  # noqa: E402
                   roda, shape_casca, shape_figura, shape_pano, shape_piso, shape_retalho)

FACETA = math.radians(14)  # nas pedras lapidadas toda face aparece
VIEW = (0.35, 0.25, -1.4)


def olhinho(q, label, p, r, olhar=(0.0, 0.0), rot=(0, 0, 0), oval=1.15, palpebra=None, cai=28, torto=0):
    """Um olho de brinquedo grudado em p, olhando para -Z do frame: a bola, a pupila, o brilho e a pálpebra."""
    g = Q(q, p, rot, label=label)
    g.dome(label, BRANCO, r, r * 0.42, rot=(-90, 0, 0), scale=(1, 1, oval), segments=12, rings=2, base=True)
    x, y = olhar[0] * r, olhar[1] * r
    g.dome(label, TINTA, r * 0.6, r * 0.2, pos=(x, y, -r * 0.31), rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=10, rings=1)
    g.dome(label, BRANCO, r * 0.2, r * 0.07, pos=(x - r * 0.2, y + r * 0.26, -r * 0.43), rot=(-90, 0, 0), segments=6, rings=1)
    if palpebra:
        g.aberta(label, palpebra, shape_casca, c=(0, 0, 0), h=(r, r * oval, r * 0.42), lados=[-90 + 30 * i for i in range(7)],
                 altos=[lambda a: cai + torto * math.sin(math.radians(a)), lambda a: 88], fora=0.022, dobra=0.03)


def redondo(r, y, x=0.0, z=0.0, n=16):
    return [(x + r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def shape_soltas(bm, faces, meio, para_dentro=False):
    """Faces soltas (cada uma com os pontos dela), viradas para longe do `meio` (ou para ele): a pedra lapidada."""
    for f in faces:
        face = bm.faces.new([bm.verts.new(p) for p in f])
        face.normal_update()
        if (face.normal.dot(face.calc_center_median() - Vector(meio)) < 0) != para_dentro:
            face.normal_flip()


def lapida(q, label, cores, voltas, meio, topo=None, material="", semente=3):
    """A pedra em triângulos de vários tons. voltas: listas com o mesmo número de pontos (ou um só, a ponta); topo: a cor da mesa da última volta."""
    tons, sorte, antes = {}, random.Random(semente), None
    for a, b in zip(voltas, voltas[1:]):
        n = max(len(a), len(b))
        for i in range(n):
            j = (i + 1) % n
            if len(b) == 1:
                tris = [(a[i], a[j], b[0])]
            elif len(a) == 1:
                tris = [(a[0], b[i], b[j])]
            else:
                tris = [(a[i], a[j], b[i]), (a[j], b[j], b[i])]
            for tri in tris:
                antes = sorte.choice([c for c in cores if c != antes])
                tons.setdefault(antes, []).append(tri)
    if topo:
        tons.setdefault(topo, []).append(voltas[-1])
    for cor, faces in tons.items():
        q.aberta(label, cor, shape_soltas, material=material, faces=faces, meio=meio)


def shape_coroa(bm, r, h, pontas, abre=1.12):
    """A coroa: a cinta e as pontas, por fora e por dentro (as duas paredes se encontram na beirada de cima)."""
    n = pontas * 2
    cima = [bm.verts.new((r * abre * math.cos(2 * math.pi * i / n), h if i % 2 == 0 else h * 0.45, r * abre * math.sin(2 * math.pi * i / n))) for i in range(n)]
    for f, fora in ((1.0, True), (0.86, False)):
        baixo = [bm.verts.new((r * f * math.cos(2 * math.pi * i / n), 0, r * f * math.sin(2 * math.pi * i / n))) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            face = bm.faces.new((baixo[i], baixo[j], cima[j], cima[i]))
            face.normal_update()
            if (face.normal.dot(face.calc_center_median()) > 0) != fora:
                face.normal_flip()


def coroa(q, label, r, h, pontas=5, pedra=None):
    q.aberta(label, OURO, shape_coroa, r=r, h=h, pontas=pontas, **METAL)
    q.aberta(label, OURO2, k.shape_torno, perfil=[(r * 0.98, -0.02), (r * 1.1, 0.0), (r * 1.13, 0.04), (r * 1.02, 0.055)], seg=10, topo=False, **METAL)
    for i in range(pontas):
        a = 2 * math.pi * i / pontas
        q.sphere(label, pedra or VERMELHO, r * 0.17, pos=(r * 1.14 * math.cos(a), h * 1.04, r * 1.14 * math.sin(a)), segments=5, rings=3)


def brilho(q, label, p, r, giro=0):
    """A estrelinha de quatro pontas, encostada na pedra."""
    q.aberta(label, BRANCO, shape_figura, pos=p, rot=(0, giro, 0), pontos=estrela(r, 0.3, 4), alto=0.05, costas=True, **NEON)


# ------------------------------------------------------------------------------------------------------------------------- os achados


def meia_da_sorte():
    """A meia da sorte, a mesma que aparece presa na mala comum: listrada, de remendo com o trevo, e o furo do dedão é a boca dela."""
    m = Peca("AchadoMeiaDaSorte", 1200, view=VIEW)
    q = Q(m, (-0.05, 0.02, -0.25))
    turquesa, verde = C("2FB9C4"), C("35B24A")
    linha, raios = curve([(-0.24, 0.5, 0), (-0.25, 0.28, 0), (-0.25, 0.04, 0), (-0.21, -0.22, 0), (0.0, -0.39, 0), (0.2, -0.38, 0), (0.38, -0.34, 0)],
                         [0.21, 0.205, 0.205, 0.235, 0.235, 0.23, 0.225], 3)
    gomos(q, "Meia", (turquesa, CREME, turquesa, CREME, VERMELHO, CREME, turquesa, CREME, VERMELHO), linha, raios, lados=12, gordo=1.05, magro=0.97)
    # o cano dobrado, com a boca escura e a alcinha
    g = Q(q, (-0.24, 0.5, 0), (0, 0, -2))
    g.aberta("Meia", VERMELHO, k.shape_torno, perfil=[(0.2, -0.08), (0.26, -0.05), (0.265, 0.05), (0.225, 0.1), (0.17, 0.08), (0.15, -0.02)], seg=12, topo=False)
    g.aberta("Meia", TINTA, shape_piso, pontos=redondo(0.16, 0.0, n=12))
    # o remendo com o trevo de quatro folhas
    g = Q(q, (-0.25, 0.14, -0.21), (0, 0, 10))
    g.aberta("Meia", C("FFD23F"), shape_figura, pos=(0, 0, 0.09), pontos=ret(0.29, 0.29, 0.05, 1), alto=0.115)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        g.aberta("Meia", verde, shape_figura, pos=(0.062 * math.cos(a), 0.015 + 0.062 * math.sin(a), -0.02), rot=(0, 0, 45 + 90 * i), pontos=[(-0.05, 0.0), (0.0, -0.05), (0.045, -0.055), (0.065, -0.02), (0.045, 0.0), (0.065, 0.02), (0.045, 0.055), (0.0, 0.05)], alto=0.022)
    g.limb("Meia", verde, (0, 0.0, -0.03), (0.03, -0.11, -0.03), 0.014, segments=4, rings=1)
    # a cara, no pé: os olhos e o furo do dedão, desfiado
    for x, r, o in ((0.15, 0.1, (0.2, -0.1)), (0.36, 0.085, (0.1, -0.15))):
        olhinho(q, "Meia", (x, -0.215, -0.185), r, o, rot=(28, 0, 0))
    g = Q(q, (0.29, -0.43, -0.215), (-14, -8, 0))
    g.dome("Meia", TINTA, 0.095, 0.02, rot=(-90, 0, 0), scale=(1.1, 1, 0.92), segments=12, rings=1)
    g.torus("Meia", CREME, 0.1, 0.022, rot=(90, 0, 0), scale=(1.1, 1, 0.92), segments=12, tube_segments=4)
    g.tube("Meia", CREME, [(-0.09, -0.04, -0.02), (-0.13, -0.09, -0.04), (-0.11, -0.15, -0.03)], 0.016, segments=4, cap_rings=1)
    return m


def caneca_do_chefe():
    """A caneca do chefe: mascarada, de bigodão, gravata e café até a boca."""
    m = Peca("AchadoCanecaDoChefe", 1200, view=VIEW)
    q = Q(m, (-0.09, -0.01, -0.37), scale=(0.93, 0.93, 0.84))
    bigode, cafe = C("5B341C"), C("6B3A1E")
    R = 0.42
    q.aberta("Caneca", CREME, k.shape_torno, perfil=[(0.3, -0.58), (0.385, -0.55), (R, -0.44), (R, 0.4)], seg=18, base=True, topo=False)
    q.aberta("Caneca", OURO, k.shape_torno, perfil=[(R, 0.36), (0.455, 0.42), (0.45, 0.48), (0.4, 0.51), (0.35, 0.48), (0.345, 0.38)], seg=18, topo=False, **METAL)
    q.aberta("Caneca", cafe, shape_piso, pontos=redondo(0.36, 0.42, n=18))
    q.dome("Caneca", CREME, 0.17, 0.05, pos=(0.02, 0.415, -0.05), scale=(1.2, 1, 0.8), segments=10, rings=1)
    q.tube("Caneca", OURO, [(0.38, 0.27, 0), (0.6, 0.25, 0), (0.69, 0.05, 0), (0.64, -0.2, 0), (0.38, -0.3, 0)], 0.07, segments=8, cap_rings=1, **METAL)

    def casco(graus, y, fora):
        a = math.radians(graus)
        return ((R + fora) * math.sin(a), y, -(R + fora) * math.cos(a))
    angulos = [-88, -62, -36, -12, 12, 36, 62, 88]
    baixo, cima = [0.12, 0.01, -0.03, 0.04, 0.04, -0.03, 0.01, 0.12], [0.2, 0.27, 0.29, 0.24, 0.24, 0.29, 0.27, 0.2]
    q.aberta("Caneca", MASCARA, shape_pano, frente=[[casco(a, y, 0.022) for a, y in zip(angulos, baixo)], [casco(a, y, 0.022) for a, y in zip(angulos, cima)]], grossura=0.03)
    for s in (-1, 1):
        # os olhos de chefe, de pálpebra caída, e a sobrancelha grossa
        olhinho(q, "Caneca", casco(s * 25, 0.13, 0.015), 0.115, (-s * 0.12, -0.12), rot=(0, -s * 25, 0), palpebra=C("4A4E78"), cai=18, torto=s * 12)
        q.limb("Caneca", bigode, casco(s * 9, 0.27, 0.05), casco(s * 42, 0.345, 0.04), 0.036, 0.03, segments=6, rings=1)
        # o bigodão de pontas viradas
        q.tube("Caneca", bigode, [casco(s * 2, -0.1, 0.05), casco(s * 18, -0.15, 0.07), casco(s * 40, -0.13, 0.06), casco(s * 58, -0.02, 0.05)], [0.06, 0.1, 0.08, 0.025], segments=7, cap_rings=1)
    q.sphere("Caneca", C("FF9A7A"), 0.075, pos=casco(0, -0.01, 0.05), scale=(1.1, 0.9, 0.9), segments=8, rings=5)
    # a gravata
    q.aberta("Caneca", VERMELHO, shape_figura, pos=(0, -0.27, -R - 0.005), pontos=[(-0.05, 0.05), (-0.07, 0.0), (0.0, -0.045), (0.07, 0.0), (0.05, 0.05)], alto=0.055)
    q.aberta("Caneca", VERMELHO, shape_figura, pos=(0, -0.27, -R + 0.01), pontos=[(-0.035, -0.03), (-0.085, -0.2), (0.0, -0.28), (0.085, -0.2), (0.035, -0.03)], alto=0.04)
    q.aberta("Caneca", OURO, shape_figura, pos=(0, -0.43, -R - 0.03), pontos=estrela(0.05), alto=0.012, beira=False, **METAL)
    return m


def dentadura_de_ouro():
    """A dentadura de corda: gengiva rosa, dentes de ouro (e um de diamante), olhos arregalados e sapato."""
    m = Peca("AchadoDentaduraDeOuro", 1200, view=VIEW)
    q = Q(m, (0.05, 0.0, -0.11))
    gengiva, escuro = C("FF6F91"), C("8E2342")
    arco = [(0.47 * math.sin(math.radians(a)), -0.1 - 0.5 * math.cos(math.radians(a))) for a in range(-90, 91, 20)]
    contorno = [(0.47, 0.04)] + arco[::-1] + [(-0.47, 0.04)]
    for s in (-1, 1):
        g = Q(q, (0, s * 0.03 - 0.02, 0), (s * 15, 0, 0))
        g.slab("Dentadura", gengiva, contorno, 0.23, pos=(0, s * 0.26, 0), plane="XZ", bevel=0.08, segments=1)
        g.aberta("Dentadura", escuro, shape_piso, pontos=[(x * 0.84, s * 0.138, z * 0.84) for x, z in contorno], cima=s < 0)
        for i, a in enumerate((-66, -40, -13.5, 13.5, 40, 66)):
            t = math.radians(a)
            cor, mat = (C("8FF0FF"), "") if s > 0 and i == 4 else (OURO, "Metal")
            alto = (0.17, 0.2, 0.22, 0.22, 0.2, 0.17)[i] * (1 if s > 0 else 0.88)
            g.box("Dentadura", cor, (0.2, alto, 0.12), (0.45 * math.sin(t), s * (0.2 - alto / 2), -0.1 - 0.47 * math.cos(t)), rot=(0, -a, 0), bevel=0.035, material=mat)
    for s in (-1, 1):
        # os olhos em cima e os sapatos embaixo
        q.sphere("Dentadura", BRANCO, 0.15, pos=(s * 0.17, 0.46, -0.36), segments=10, rings=5)
        p, n = on_ball((s * 0.17, 0.46, -0.36), (0.15, 0.15, 0.15), (-s * 0.2, -0.05, -1), -0.01)
        q.dome("Dentadura", TINTA, 0.075, 0.03, pos=p, rot=aim(n), segments=9, rings=1)
        q.dome("Dentadura", C("3A6BE0"), 0.15, 0.15, pos=(s * 0.2, -0.6, -0.36), rot=(0, -s * 14, 0), scale=(0.9, 1, 1.35), segments=9, rings=2)
        q.aberta("Dentadura", BRANCO, k.shape_torno, pos=(s * 0.2, -0.64, -0.36), rot=(0, -s * 14, 0), scale=(0.9, 1, 1.35), perfil=[(0.16, 0.0), (0.16, 0.045)], seg=9, base=True)
    # a dobradiça, que fecha o fundo da boca, e a corda, do lado
    q.box("Dentadura", escuro, (0.8, 0.5, 0.12), (0, 0, 0.0), bevel=0.05)
    q.limb("Dentadura", ACO2, (-0.42, -0.2, -0.2), (-0.58, -0.2, -0.2), 0.035, segments=5, rings=1, **METAL)
    for s in (-1, 1):
        q.torus("Dentadura", OURO2, 0.075, 0.028, pos=(-0.62, -0.2 + s * 0.085, -0.2), rot=(0, 0, 90), segments=7, tube_segments=3, **METAL)
    return m


def pato_real():
    """O pato de borracha que é rei: máscara, coroa torta e o manto vermelho de gola fofa."""
    m = Peca("AchadoPatoReal", 1200, view=VIEW)
    q = Q(m, (0.02, 0, -0.395), scale=(0.96, 0.96, 0.9))
    amarelo, bico = C("FFD02E"), LARANJA
    q.sphere("Pato", amarelo, 1.0, pos=(-0.06, -0.3, 0), scale=(0.5, 0.31, 0.38), segments=12, rings=7)
    q.limb("Pato", amarelo, (-0.36, -0.24, 0), (-0.6, 0.06, 0.02), 0.2, 0.05, segments=8, rings=1)
    # o manto nas costas, com a barra de pele
    q.aberta("Pato", VERMELHO, shape_casca, c=(-0.08, -0.28, 0), h=(0.52, 0.335, 0.4), lados=[-180 + 24 * i for i in range(16)], altos=[lambda a: 2 + 9 * math.sin(math.radians(3 * a)), lambda a: 40, lambda a: 86], fora=0.045, dobra=0.05)
    c, h = (0.17, 0.12, -0.05), (0.29, 0.275, 0.28)
    q.torus("Pato", BRANCO, 0.21, 0.08, pos=(0.12, -0.1, -0.03), rot=(0, 0, -8), segments=11, tube_segments=5)
    q.sphere("Pato", OURO, 0.055, pos=(0.17, -0.13, -0.3), segments=7, rings=4, **METAL)
    # a cabeça, virada para quem olha
    q.sphere("Pato", amarelo, 1.0, pos=c, scale=h, segments=14, rings=8)
    g = Q(q, c, (0, -10, 0))
    g.aberta("Pato", MASCARA, shape_casca, c=(0, 0, 0), h=h, lados=[-100 + 20 * i for i in range(11)], altos=[lambda a: -4 + 9 * abs(a) / 100, lambda a: 40 - 10 * abs(a) / 100 + 6 * math.cos(math.radians(a * 3))], fora=0.012, dobra=0.03)
    for s in (-1, 1):
        p, n = on_ball((0, 0, 0), h, (s * 0.42, 0.3, -1), 0.005)
        olhinho(g, "Pato", p, 0.092, (-s * 0.1, 0.0), rot=(math.degrees(math.asin(max(-1, min(1, n.y)))), -math.degrees(math.atan2(n.x, -n.z)), 0))
    g.sphere("Pato", bico, 0.13, pos=(0, -0.05, -0.27), rot=(8, 0, 0), scale=(1.15, 0.4, 1.0), segments=10, rings=5)
    g.sphere("Pato", C("E86A12"), 0.1, pos=(0, -0.095, -0.24), rot=(-14, 0, 0), scale=(1.0, 0.36, 0.95), segments=8, rings=4)
    # a asa do lado de cá
    q.sphere("Pato", C("FFB81F"), 1.0, pos=(-0.13, -0.27, -0.365), rot=(0, -8, 14), scale=(0.25, 0.125, 0.075), segments=10, rings=5)
    coroa(Q(q, (0.2, 0.355, -0.04), (4, 0, -10)), "Pato", 0.16, 0.2, 5, C("4FD8FF"))
    return m


def peruca_do_prefeito():
    """A peruca do prefeito no cabide: o topete ruivo de comercial de xampu, os óculos, o bigode combinando e a faixa."""
    m = Peca("AchadoPerucaDoPrefeito", 1200, view=VIEW)
    q = Q(m, (0, -0.03, -0.35), scale=(0.96, 0.96, 0.88))
    ruivo, claro, madeira = C("D9601C"), C("EE7E30"), C("F3CFA0")
    q.aberta("Peruca", C("8A4B24"), k.shape_torno, perfil=[(0.3, -0.62), (0.3, -0.56), (0.16, -0.5), (0.1, -0.42)], seg=14, base=True, **WOOD)
    # a faixa de autoridade no pescoço
    q.aberta("Peruca", C("1FA24A"), k.shape_torno, perfil=[(0.13, -0.5), (0.2, -0.47), (0.2, -0.4), (0.13, -0.36)], seg=12, topo=False)
    q.aberta("Peruca", C("FFD23F"), k.shape_torno, perfil=[(0.205, -0.455), (0.21, -0.435), (0.205, -0.415)], seg=12, topo=False)
    c, h = (0, -0.07, 0.0), (0.31, 0.36, 0.31)
    q.sphere("Peruca", madeira, 1.0, pos=c, scale=h, segments=12, rings=8)
    q.sphere("Peruca", madeira, 0.075, pos=(0, -0.1, -0.32), scale=(0.9, 1.1, 1.0), segments=8, rings=5)
    for s in (-1, 1):
        # os óculos redondos e o bigode
        q.torus("Peruca", TINTA, 0.105, 0.02, pos=(s * 0.13, -0.01, -0.325), rot=(90, 0, s * 8), segments=12, tube_segments=4)
        q.dome("Peruca", BRANCO, 0.1, 0.02, pos=(s * 0.13, -0.01, -0.31), rot=(-90, 0, 0), segments=12, rings=1, base=True)
        q.dome("Peruca", TINTA, 0.045, 0.016, pos=(s * 0.115, -0.02, -0.327), rot=(-90, 0, 0), segments=8, rings=1)
        q.tube("Peruca", ruivo, [(s * 0.015, -0.2, -0.33), (s * 0.12, -0.225, -0.33), (s * 0.24, -0.16, -0.25)], [0.045, 0.06, 0.015], segments=6, cap_rings=1)
        # as costeletas
        q.limb("Peruca", ruivo, (s * 0.32, 0.12, -0.05), (s * 0.315, -0.15, -0.08), 0.1, 0.045, segments=7, rings=1)
    # a cabeleira: a touca, as mechas do topete penteadas para trás e a voltinha na testa
    q.aberta("Peruca", ruivo, shape_casca, c=(0, -0.02, 0.03), h=(0.35, 0.4, 0.35), lados=[-180 + 30 * i for i in range(13)],
             altos=[lambda a: -14 + 36 * max(0.0, math.cos(math.radians(a))), lambda a: 50, lambda a: 88], fora=0.02, dobra=0.05)
    # o topete: uma onda gorda, da testa para trás, com cinco gomos de pente e um lado mais alto
    onda = ((0.13, -0.2, 0.21, 0.05, 0), (0.27, -0.44, 0.31, 0.12, -5), (0.47, -0.4, 0.36, 0.14, -12), (0.55, -0.12, 0.36, 0.13, -12), (0.46, 0.14, 0.33, 0.12, -7), (0.12, 0.3, 0.2, 0.06, 0))
    voltas = []
    for i, (y, z, w, t, giro) in enumerate(onda):
        a, b = onda[max(i - 1, 0)], onda[min(i + 1, len(onda) - 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dy, dz)
        fora = Vector((0, dz / d, -dy / d))  # para longe da cabeça
        lado, g = Vector((1, 0, 0)), math.radians(giro)
        eixo_u, eixo_v = lado * math.cos(g) + fora * math.sin(g), fora * math.cos(g) - lado * math.sin(g)
        pts = [(u / 5, math.sqrt(max(0.0, 1 - (u / 5) ** 2)) * (1.12 if u % 2 == 0 else 0.86)) for u in range(-5, 6)] + [(0.7, -0.6), (-0.7, -0.6)]
        voltas.append([tuple(Vector((0.02 * i, y, z)) + eixo_u * (u * w) + eixo_v * (v * t)) for u, v in pts])
    for cor, colunas in ((ruivo, (0, 1)), (claro, (1, 2, 3)), (ruivo, (3, 4, 5, 6, 7)), (claro, (7, 8, 9)), (ruivo, (9, 10))):
        q.aberta("Peruca", cor, shape_retalho, frente=[[v[j] for j in colunas] for v in voltas], para=(0, 1, 0))
    q.aberta("Peruca", ruivo, shape_retalho, frente=[[v[j] for j in (10, 11, 12, 0)] for v in voltas], para=(0, -1, 0))
    return m


def chule_engarrafado():
    """O chulé engarrafado: o pote verde que não aguenta o próprio cheiro, de pregador no nariz e a fumacinha escapando da rolha."""
    m = Peca("AchadoChuleEngarrafado", 1200, view=VIEW)
    q = Q(m, (0, -0.01, -0.37), scale=(0.94, 0.94, 0.85))
    verde, fundo, fumaca, vidro = C("8BE04E"), C("5DB82F"), C("C9F76A"), C("D8FFE9")
    pote = [(0.33, -0.61), (0.4, -0.56), (0.41, -0.3)]
    q.aberta("Pote", fundo, k.shape_torno, perfil=pote, seg=16, base=True, topo=False)
    q.aberta("Pote", verde, k.shape_torno, perfil=[(0.41, -0.3), (0.42, -0.08), (0.39, 0.1), (0.27, 0.2), (0.24, 0.25)], seg=16, topo=False)
    q.aberta("Pote", vidro, k.shape_torno, perfil=[(0.24, 0.22), (0.285, 0.25), (0.285, 0.31), (0.24, 0.34), (0.2, 0.33)], seg=16, topo=False)
    q.aberta("Pote", C("C98A4B"), k.shape_torno, perfil=[(0.2, 0.3), (0.21, 0.44), (0.23, 0.52), (0.2, 0.56)], seg=12, rot=(0, 0, 5))
    q.torus("Pote", VERMELHO, 0.262, 0.028, pos=(0, 0.215, 0), segments=14, tube_segments=4)
    # o brilho do vidro
    for a0, a1, y0, y1 in ((52, 62, -0.44, 0.02), (68, 73, -0.36, -0.08)):
        linhas = [[(0.43 * math.sin(math.radians((a0 + a1) / 2 + a)), y, -0.43 * math.cos(math.radians((a0 + a1) / 2 + a))) for a in (-w, w)]
                  for y, w in ((y0, (a1 - a0) * 0.2), (y0 + 0.05, (a1 - a0) * 0.5), (y1 - 0.05, (a1 - a0) * 0.5), (y1, (a1 - a0) * 0.2))]
        q.aberta("Pote", vidro, shape_retalho, frente=linhas, para=(0.8, 0, -0.6))
    # a cara de quem não aguenta: um olho arregalado, o outro espremido, o pregador no nariz e a língua
    olhinho(q, "Pote", (0.155, -0.04, -0.385), 0.12, (-0.15, -0.1), rot=(4, -21, 0), palpebra=fundo, cai=34, torto=14)
    for dy in (-0.05, 0.05):
        q.limb("Pote", TINTA, (-0.07, -0.04, -0.425), (-0.22, -0.04 + dy, -0.37), 0.02, segments=5, rings=1)
    q.sphere("Pote", verde, 0.075, pos=(0.02, -0.15, -0.43), segments=8, rings=5)
    for s in (-1, 1):
        q.box("Pote", C("F0B068"), (0.05, 0.27, 0.075), (0.02 + s * 0.055, -0.19, -0.5), rot=(24, 0, s * 9), bevel=0.012, **WOOD)
    q.torus("Pote", ACO, 0.05, 0.016, pos=(0.02, -0.2, -0.5), rot=(24, 0, 0), segments=8, tube_segments=3, **METAL)
    boca = [(-0.16, 0.0), (-0.08, -0.04), (0.0, -0.01), (0.09, -0.045), (0.18, 0.0), (0.12, -0.12), (-0.08, -0.12)]
    q.aberta("Pote", C("2F5A18"), shape_figura, pos=(0.01, -0.33, -0.405), pontos=boca[::-1], alto=0.025, beira=False)
    q.aberta("Pote", ROSA, shape_figura, pos=(0.06, -0.41, -0.41), pontos=ret(0.13, 0.17, 0.06, 2), alto=0.045)
    # a fumacinha que escapa
    for x, y, z, r in ((-0.3, 0.38, -0.1, 0.11), (-0.42, 0.5, -0.12, 0.08), (0.3, 0.42, -0.04, 0.12), (0.41, 0.54, -0.1, 0.085)):
        q.sphere("Pote", fumaca, r, pos=(x, y, z), segments=8, rings=5)
    return m


def ovo_frito_de_cristal():
    """O ovo frito de cristal: a clara lapidada em gelo e a gema de topázio, contente da vida."""
    m = Peca("AchadoOvoFritoDeCristal", 1200, view=VIEW)
    m.sharp = FACETA
    q = Q(m)
    n = 24
    raios = [0.53 + 0.06 * math.sin(3 * t + 0.6) + 0.035 * math.sin(5 * t + 1.9) + 0.02 * math.sin(2 * t) for t in (2 * math.pi * i / n for i in range(n))]

    def volta(f, z, r=None):
        return [((raios[i] * f if r is None else r) * math.cos(2 * math.pi * i / n), (raios[i] * f if r is None else r) * math.sin(2 * math.pi * i / n) - 0.01, z) for i in range(n)]
    gelo = (C("E9FBFF"), C("BFEFFF"), C("FFFFFF"), C("D3F5FF"))
    q.aberta("Ovo", gelo[1], shape_soltas, faces=[volta(0.88, 0.0)], meio=(0, 0, -0.1))
    lapida(q, "Ovo", gelo, [volta(0.88, 0.0), volta(1.0, -0.07), volta(0.9, -0.16), volta(0.0, -0.21, 0.33)], (0, 0, -0.08))
    # a gema: a pedra de ouro com a mesa grande, onde fica a cara
    gema = [[(r * math.cos(2 * math.pi * (i + meio) / 12), r * math.sin(2 * math.pi * (i + meio) / 12), z) for i in range(12)] for r, z, meio in ((0.35, -0.17, 0), (0.34, -0.3, 0.5), (0.25, -0.39, 0))]
    lapida(q, "Ovo", (C("FFB41F"), C("FFD04A"), C("FF9A12")), gema, (0, 0, -0.2), topo=C("FFDB5C"))
    for s in (-1, 1):
        q.dome("Ovo", TINTA, 0.042, 0.02, pos=(s * 0.095, 0.04, -0.388), rot=(-90, 0, 0), scale=(1, 1, 1.35), segments=9, rings=2)
        q.dome("Ovo", BRANCO, 0.015, 0.008, pos=(s * 0.095 + 0.012, 0.06, -0.405), rot=(-90, 0, 0), segments=6, rings=1)
        q.aberta("Ovo", C("FF8A5C"), shape_figura, pos=(s * 0.165, -0.035, -0.388), pontos=roda(0.034, 8, oval=0.75), alto=0.004, beira=False)
    sorriso = [(-0.075, 0.0), (-0.04, -0.02), (0.0, -0.026), (0.04, -0.02), (0.075, 0.0), (0.05, -0.055), (0.0, -0.075), (-0.05, -0.055)]
    q.aberta("Ovo", C("8A2A1A"), shape_figura, pos=(0, -0.03, -0.388), pontos=sorriso, alto=0.005, beira=False)
    brilho(q, "Ovo", (0.4, 0.33, -0.15), 0.13)
    brilho(q, "Ovo", (-0.45, -0.3, -0.14), 0.09)
    return m


def morde(voltas, c, r):
    """A pedra das voltas com uma mordida (a bola de raio `r` em `c`): as faces da casca e as de dentro da mordida, cada uma com os pontos dela."""
    objetos = []
    for bola in (False, True):
        bm = bmesh.new()
        if bola:
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
            bmesh.ops.translate(bm, vec=c, verts=bm.verts)
        else:
            aneis = [[bm.verts.new(p) for p in v] for v in voltas]
            bm.faces.new(aneis[0])
            for x, y in zip(aneis, aneis[1:]):
                for i in range(len(x)):
                    j = (i + 1) % len(x)
                    for f in ([(x[i], x[j], y[0])] if len(y) == 1 else [(x[i], x[j], y[i]), (x[j], y[j], y[i])]):
                        bm.faces.new(f)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        malha = bpy.data.meshes.new("morde")
        bm.to_mesh(malha)
        bm.free()
        objetos.append(bpy.data.objects.new("morde", malha))
        bpy.context.scene.collection.objects.link(objetos[-1])
    corpo, bola = objetos
    corta = corpo.modifiers.new("morde", "BOOLEAN")
    corta.operation, corta.solver, corta.object = "DIFFERENCE", "EXACT", bola
    pronto = corpo.evaluated_get(bpy.context.evaluated_depsgraph_get())
    malha = pronto.to_mesh()
    casca, dentro = [], []
    for p in malha.polygons:
        lado = Vector(c) - p.center
        fundo = abs(lado.length - r) < 0.05 * r and p.normal.dot(lado) > 0.8 * lado.length
        (dentro if fundo else casca).append([tuple(malha.vertices[i].co) for i in p.vertices])
    pronto.to_mesh_clear()
    for o in objetos:
        malha = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(malha)
    return casca, dentro


def coxinha_de_diamante():
    """A coxinha de diamante: a gota lapidada, de ponta torta e máscara de ouro, com uma mordida que mostra o recheio de topázio."""
    m = Peca("AchadoCoxinhaDeDiamante", 1200, view=VIEW)
    m.sharp = FACETA
    q = Q(m, (0, 0.01, -0.415), scale=(0.95, 0.95, 0.9))
    n = 12
    perfil = [(0.22, -0.55), (0.37, -0.42), (0.42, -0.22), (0.385, -0.02), (0.255, 0.16), (0.13, 0.32), (0.065, 0.47)]
    torto = [0, 0, 0, 0, 0, -0.01, -0.03]
    voltas = [[(x + r * math.cos(2 * math.pi * (i + (j % 2) / 2) / n), y, r * math.sin(2 * math.pi * (i + (j % 2) / 2) / n)) for i in range(n)] for j, ((r, y), x) in enumerate(zip(perfil, torto))]
    mordida = (0.2, 0.26, -0.17)
    casca, dentro = morde(voltas + [[(-0.08, 0.63, 0)]], mordida, 0.2)
    sorte = random.Random(5)

    def pinta(faces, cores):
        tons, antes = {}, None
        for f in faces:
            antes = sorte.choice([c for c in cores if c != antes] or cores)
            tons.setdefault(antes, []).append(f)
        return tons
    for cor, faces in pinta(casca, (C("DFF7FF"), C("8FDCFF"), C("FFFFFF"), C("BCEBFF"), C("DAD8FF"))).items():
        q.aberta("Coxinha", cor, shape_soltas, faces=faces, meio=(0, -0.15, 0))
    # o recheio: a massa clara na beirada e o frango no meio (as faces olham para a mordida)
    massa, frango = [], []
    for f in dentro:
        x, y, z = (sum(p[i] for p in f) / len(f) for i in range(3))
        (massa if math.hypot(x, z) > no_torno(perfil, y) - 0.055 else frango).append(f)
    for faces, cores in ((massa, (C("FFF0C2"),)), (frango, (C("FF9A2E"), C("FFBE55"), C("EE7A22")))):
        for cor, grupo in pinta(faces, cores).items():
            q.aberta("Coxinha", cor, shape_soltas, faces=grupo, meio=mordida, para_dentro=True)
    # o pires de ouro e o guardanapo de pontas
    q.aberta("Coxinha", OURO, k.shape_torno, perfil=[(0.2, -0.655), (0.3, -0.645), (0.46, -0.57), (0.45, -0.555), (0.3, -0.6), (0.0, -0.6)], seg=16, base=True, **METAL)
    cima, baixo = ([(r * math.cos(math.pi * i / 8), y - desce, r * math.sin(math.pi * i / 8)) for i in range(16) for r, y in [((0.47, -0.5), (0.3, -0.575))[i % 2]]] for desce in (0.0, 0.016))
    for volta, y, lado in ((cima, -0.575, -2), (baixo, -0.591, 2)):
        q.aberta("Coxinha", BRANCO, shape_soltas, faces=[((0.0, y, 0.0), volta[i - 1], volta[i], volta[i + 1]) for i in range(0, 16, 2)], meio=(0, lado, 0))
    q.aberta("Coxinha", BRANCO, shape_soltas, faces=[(cima[i - 1], cima[i], baixo[i], baixo[i - 1]) for i in range(16)], meio=(0, -0.54, 0))

    # a máscara de ouro e os olhos de quem sabe o quanto vale
    def casco(graus, y, fora=0.03):
        r = no_torno(perfil, y) + fora
        return (r * math.sin(math.radians(graus)), y, -r * math.cos(math.radians(graus)))
    angulos = [-84, -56, -30, -9, 9, 30, 56, 84]
    baixo, cima = [-0.06, -0.2, -0.23, -0.16, -0.16, -0.23, -0.2, -0.06], [0.0, 0.05, 0.05, -0.01, -0.01, 0.05, 0.05, 0.0]
    q.aberta("Coxinha", OURO, shape_pano, frente=[[casco(a, y) for a, y in zip(angulos, baixo)], [casco(a, y) for a, y in zip(angulos, cima)]], grossura=0.05, **METAL)
    for s in (-1, 1):
        olhinho(q, "Coxinha", casco(s * 26, -0.085, 0.03), 0.105, (-s * 0.1, -0.05), rot=(12, -s * 26, 0), palpebra=OURO2, cai=26, torto=s * 10)
    sorriso = [(-0.09, 0.02), (-0.05, -0.012), (0.0, -0.022), (0.05, -0.012), (0.1, 0.035), (0.06, -0.045), (0.0, -0.06), (-0.055, -0.045)]
    q.aberta("Coxinha", TINTA, shape_figura, pos=(0, -0.3, -0.37), rot=(-8, 0, 0), pontos=sorriso, alto=0.047)
    brilho(q, "Coxinha", (-0.24, 0.2, -0.13), 0.13, 35)
    brilho(q, "Coxinha", (0.37, -0.36, -0.23), 0.09, -35)
    return m


# --------------------------------------------------------------------------------------------------------------------- as ferramentas


def gazua_ferro():
    """A gazua: o cabo gordo de borracha e a haste de aço com a pontinha torta."""
    m = Peca("GazuaFerro", 500, view=(1.2, 0.5, -1.2))
    q = Q(m)
    q.tube("Gazua", VERMELHO, [(0, -0.3, 0), (0, -0.05, 0), (0, 0.24, 0)], [0.09, 0.11, 0.075], segments=9, cap_rings=2)
    for y in (-0.16, 0.0, 0.16):
        q.torus("Gazua", TINTA, 0.1 - 0.03 * max(y, 0), 0.022, pos=(0, y, 0), segments=9, tube_segments=4)
    q.tube("Gazua", ACO, [(0, 0.24, 0), (0, 0.72, 0), (0, 0.86, -0.03), (0, 0.92, -0.12), (0, 0.88, -0.2)], [0.045, 0.036, 0.034, 0.034, 0.03], segments=6, cap_rings=1, **METAL)
    q.torus("Gazua", OURO, 0.07, 0.026, pos=(0, -0.42, 0), rot=(0, 0, 90), segments=9, tube_segments=4, **METAL)
    return m


def gazua_martelo():
    """O martelinho de chaveiro: a cabeça de latão de duas barrigas no cabo de madeira."""
    m = Peca("GazuaMartelo", 500, view=(1.2, 0.5, -1.2))
    q = Q(m)
    q.tube("Gazua", C("D98A46"), [(0, -0.4, 0), (0, -0.2, 0), (0, 0.12, 0), (0, 0.62, 0)], [0.085, 0.1, 0.068, 0.06], segments=8, cap_rings=1, **WOOD)
    q.aberta("Gazua", VERMELHO, k.shape_torno, perfil=[(0.09, -0.34), (0.112, -0.3), (0.112, -0.08), (0.085, -0.04)], seg=9, topo=False)
    g = Q(q, (0, 0.66, 0), (-90, 0, 0))
    g.lathe("Gazua", OURO, [(0.13, -0.32), (0.16, -0.29), (0.16, -0.19), (0.1, -0.13), (0.1, 0.13), (0.16, 0.19), (0.16, 0.29), (0.13, 0.32)], segments=12, **METAL)
    q.sphere("Gazua", ACO, 0.075, pos=(0, 0.77, 0), scale=(1, 0.6, 1), segments=8, rings=4, **METAL)
    return m


def gazua_estetoscopio():
    """O disco do estetoscópio, que encosta na mala (em -Z), com o toco da borracha atrás: a borracha até as orelhas é da tela, que mexe com ele."""
    m = Peca("GazuaEstetoscopio", 500, view=(1.0, 0.4, -1.2))
    q = Q(m)
    borracha = C("37C6A8")
    q.lathe("Gazua", ACO, [(0.0, 0.0), (0.12, 0.0), (0.25, 0.07), (0.27, 0.13), (0.23, 0.17)], pos=(0, 0, -0.17), rot=(-90, 0, 0), segments=14, **METAL)
    q.dome("Gazua", CREME, 0.205, 0.03, pos=(0, 0, -0.335), rot=(-90, 0, 0), segments=14, rings=1)
    q.torus("Gazua", OURO, 0.215, 0.032, pos=(0, 0, -0.335), rot=(90, 0, 0), segments=14, tube_segments=4, **METAL)
    # o cabo curto na palma e o toco da borracha
    q.tube("Gazua", ACO2, [(0, 0, -0.2), (0, 0, -0.02), (0, 0.02, 0.08)], [0.1, 0.075, 0.07], segments=8, cap_rings=1, **METAL)
    q.tube("Gazua", borracha, [(0, 0.02, 0.05), (0, 0.04, 0.2), (0, 0.12, 0.32)], 0.055, segments=7, cap_rings=1)
    return m


def build():
    return [meia_da_sorte(), caneca_do_chefe(), dentadura_de_ouro(), pato_real(), peruca_do_prefeito(), chule_engarrafado(), ovo_frito_de_cristal(), coxinha_de_diamante(),
            gazua_ferro(), gazua_martelo(), gazua_estetoscopio()]


if __name__ == "__main__":
    lp.run(build)
