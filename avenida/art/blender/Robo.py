"""O DELEGADO ROBÔ: o chefão de sábado, 24 studs de sucata de viatura montados no quintal da delegacia (Shared/RoboRules decide quando ele vem; fora
da briga nada disto fica no mapa).

  DelegadoRobo   a cabeça é uma viatura batida, com farol de olho, limpador de para-brisa de sobrancelha e bigode de vassoura de piaçava; o ombro é
                 pneu dentro do paralama; o peito tem o relógio de ponto (faltam cinco para as seis), o distintivo e uma multa que ele deu em si
                 mesmo; na cintura, um pneuzinho; as pernas são mola e cone de trânsito; os pés, dois fusquinhas de brinquedo que não aguentam mais.
                 Um braço é lança-rosquinha, o outro segura um poste arrancado da avenida. Nas costas, a porta da geladeira velha esconde a bateria.
  Rosquinha      a munição dele: cobertura rosa e granulado, deitada com o meio na origem
  BuracoPe       o buraco que a pisada abre, comprido como o fusquinha que fica preso nele, com as placas de asfalto levantadas em volta
  Rachadura      a teia no asfalto, onde ele cai do céu
  PecaSirene, PecaDistintivo, PecaBigode, PecaBateria, PecaPezinho    uma por sábado, com uns 2 studs, o meio na origem e a cara delas para -Z
  MiniDelegado   o que as cinco peças montam: 2,6 studs, um pé de fusquinha e o outro de chinelo, de guarda no salão da casa

Quadro do robô: a origem no chão, entre os pés; a frente para -Z; o topo da sirene em y = 24. Lados: E é o esquerdo dele (-X) e D o direito (+X).
Cada peça que se mexe tem rótulo só dela e o ponto da junta no models.json (spin_axes). JUNTAS diz quem carrega quem e POSES tem os graus de cada
cena: a conta é a do CFrame.Angles do Roblox (X vezes Y vezes Z), em volta do ponto, no quadro do pai. O mini tem as dele: JUNTAS_MINI e POSES_MINI.
O buraco e a rachadura têm a origem no alto da pista e só o que fica acima dela: a pista do mapa é inteira, sem furo.

Rodar: python3 avenida/art/blender/build_all.py Robo"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import LojinhasKit as k  # noqa: E402
import Malas  # noqa: E402
from Bichinhos import aim  # noqa: E402
from Corrida import Sub, casca, cola, curva, fofo, volta  # noqa: E402
from LojinhasKit import C  # noqa: E402

NEON, METAL = dict(material="Neon"), dict(material="Metal")

AZUL, AZUL2, BRANCO, CREME = C("2B62D6"), C("1C3A92"), C("F1F4FB"), C("FFF6DC")
TINTA, PNEU = C("23253A"), C("3A3D52")
ACO, LATA = C("D3DBEA"), C("8F9AB6")  # o cromado e a lata crua que aparece onde a tinta descascou
OURO, VERMELHO, LARANJA, VIDRO = C("FFC634"), C("E8433F"), C("FF7A22"), C("A9E1FB")
PIACAVA, PIACAVA2, MADEIRA = C("4A2C26"), C("7A4A34"), C("E0A458")
ROSA, MASSA, CHOCO = C("FF7DB4"), C("F0B468"), C("6E4030")
FERRO, LUZ, CIMENTO = C("30384E"), C("FFD696"), C("A8AAB6")  # as cores do PosteRua: é um poste da avenida mesmo
ASFALTO, QUEBRADO, TERRA, FUNDO = C("70727C"), C("A2A4B4"), C("7A5446"), C("1B1926")

# Quem carrega quem e onde gira: {rótulo: (o pai, o ponto no quadro do modelo)}. A peça gira em volta do ponto e leva os filhos.
JUNTAS = {
    "Quadril": (None, (0, 8.3, 0.2)), "Tronco": ("Quadril", (0, 10.0, 0.3)), "Cabeca": ("Tronco", (0, 16.2, 0.1)),
    "Bigode": ("Cabeca", (0, 18.6, -6.2)), "Sirene": ("Cabeca", (0, 22.7, 0.2)),
    "Portinha": ("Tronco", (-2.05, 12.8, 4.3)), "Bateria": ("Tronco", (0, 12.8, 2.9)),
    "OmbroE": ("Tronco", (-7.1, 14.3, 0.2)), "AntebracoE": ("OmbroE", (-8.5, 10.5, 0.6)), "Rosquinheira": ("AntebracoE", (-8.9, 7.3, -0.9)),
    "OmbroD": ("Tronco", (7.1, 14.3, 0.2)), "AntebracoD": ("OmbroD", (8.5, 10.5, 0.6)), "Cassetete": ("AntebracoD", (8.8, 7.6, -1.4)),
    "CoxaE": ("Quadril", (-2.7, 7.9, 0.2)), "CanelaE": ("CoxaE", (-3.1, 5.6, 0.0)), "PeE": ("CanelaE", (-3.4, 3.1, 0.3)),
    "CoxaD": ("Quadril", (2.7, 7.9, 0.2)), "CanelaD": ("CoxaD", (3.1, 5.6, 0.0)), "PeD": ("CanelaD", (3.4, 3.1, 0.3)),
    "PortaSolta": ("Quadril", (-3.6, 9.2, 0.3)),
}
EIXOS = {"Bigode": (0, 0, 1), "PortaSolta": (0, 0, 1), "Sirene": (0, 1, 0), "Portinha": (0, 1, 0), "Cabeca": (0, 1, 0)}
# As poses das fotos: {rótulo: (rx, ry, rz)} em graus, a conta do CFrame.Angles do Roblox, somadas à pose do modelo. "Sobe": studs que ele inteiro sai do
# chão; "Raiz": o robô inteiro, em volta da origem (rx, ry, rz, dx, dy, dz). O que gira com X positivo: braço e perna vão para a frente, tronco e
# cabeça vão para trás; Z positivo tomba para a esquerda dele e abre o braço direito; a Portinha abre com Y negativo.
POSES = {
    "parado": {"Sobe": -0.12, "Quadril": (0, 3, 1), "Tronco": (-1, 4, -2), "Cabeca": (1, 5, -2), "Bigode": (0, 0, 2), "OmbroE": (8, 0, -12),
        "AntebracoE": (12, 0, 0), "OmbroD": (4, 0, 8), "AntebracoD": (6, 0, 0), "CoxaE": (14.7, 0, -4), "CanelaE": (-0.5, 0, 0), "PeE": (-14.5, 6, 2.9),
        "CoxaD": (-6.9, 0, 0.9), "CanelaD": (-0.5, 0, 0), "PeD": (6.9, -15.1, -2)},
    "pisada": {"Sobe": 0.1, "Quadril": (8, 0, -14), "Tronco": (6, 6, 18), "Cabeca": (-18, 8, -10), "Bigode": (0, 0, -6), "OmbroE": (-5.6, -4.5, -78),
        "AntebracoE": (18.5, 11.7, -44.7), "OmbroD": (-14.3, -9.3, 71), "AntebracoD": (29.2, -2.1, 12.8), "Cassetete": (-33, -10.8, -86.8),
        "CoxaE": (99.4, 0, -16.2), "CanelaE": (-44.1, 0, 0), "PeE": (-41.2, -6.5, 9), "CoxaD": (15.4, 0, 14.9), "CanelaD": (-43.9, 0, 0),
        "PeD": (21, -4.1, 0.2), "PortaSolta": (0, 0, -26)},
    "preso": {"Sobe": -1.15, "Quadril": (-6, 10, 6), "Tronco": (-18, 12, 5), "Cabeca": (0, 12, 12), "Bigode": (0, 0, 8), "Portinha": (0, -118, 0),
        "OmbroE": (63.7, -27.1, 0.5), "AntebracoE": (-15, -15.3, 27.4), "OmbroD": (17.7, 18.9, 36.5), "AntebracoD": (-2.7, 6.6, -9.5),
        "Cassetete": (-53.1, -63, -91.5), "CoxaE": (29.7, 0, -6.1), "CanelaE": (-0.5, 0, 0), "PeE": (-18, -8.9, 4.8), "CoxaD": (0.6, 0, 6.5),
        "CanelaD": (-32.2, 0, 0), "PeD": (31.8, -26.6, -12.8), "PortaSolta": (10, 0, -10)},
    "bravo": {"Sobe": -0.55, "Quadril": (-8, 0, 0), "Tronco": (-12, -4, 2), "Cabeca": (3, 6, 8), "Bigode": (0, 0, 17), "OmbroE": (2.7, -17.8, -76.9),
        "AntebracoE": (20.8, 22.2, -74.6), "OmbroD": (-11.8, -5.9, 78.3), "AntebracoD": (35.7, -18.8, 63), "Cassetete": (-44.4, -26.7, -121.1),
        "CoxaE": (35.7, 0, -11.6), "CanelaE": (-20.5, 0, 0), "PeE": (-9.2, 8.4, 10.4), "CoxaD": (24.5, 0, 12.3), "CanelaD": (-31.1, 0, 0),
        "PeD": (12.1, -10.2, -12)},
    "caindo": {"Sobe": 14.0, "Quadril": (10, 0, 4), "Tronco": (6, 0, 4), "Cabeca": (-18, 6, -5), "Bigode": (0, 0, -3), "OmbroE": (-9.5, 0.5, -103.8),
        "AntebracoE": (-2.1, 27.3, -49.5), "OmbroD": (-6.2, 5.7, 90.1), "AntebracoD": (-6.5, -12, 14.3), "Cassetete": (-33.9, -13.8, -94.4),
        "CoxaE": (43.5, 0, -30.3), "CanelaE": (-0.5, 0, 0), "PeE": (-26.4, -7.1, 11.1), "CoxaD": (12.3, 0, 21.4), "CanelaD": (-2.7, 0, 0),
        "PeD": (-5.8, -8, -13.6), "PortaSolta": (0, 0, -44)},
    "aterrissa": {"Sobe": -1.7, "Quadril": (-14, 0, 0), "Tronco": (-18, 0, 0), "Cabeca": (20, 0, 0), "Bigode": (0, 0, 0), "OmbroE": (31.7, -33.2, -40.5),
        "AntebracoE": (-0.7, -7.5, 16.1), "OmbroD": (31.7, 33.2, 40.5), "AntebracoD": (-10.1, 9.6, -13), "Cassetete": (-44.7, -67.7, -79.3),
        "CoxaE": (74.6, 0, -27.4), "CanelaE": (-50.7, 0, 0), "PeE": (-11.7, -4.2, 13.1), "CoxaD": (74.6, 0, 27.4), "CanelaD": (-50.7, 0, 0),
        "PeD": (-11.7, 4.2, -13.1), "PortaSolta": (0, 0, -20)},
    "continencia": {"Sobe": -0.08, "Quadril": (1, 0, 2), "Tronco": (4, -4, 2), "Cabeca": (2, 2, -13), "Bigode": (0, 0, 15), "OmbroE": (-4, 0, -6),
        "AntebracoE": (0, 0, 0), "OmbroD": (9.3, 36.8, 88.3), "AntebracoD": (65.5, 4.4, 29.1), "Cassetete": (-50, -30, -128.1), "CoxaE": (12.3, 0, 0.3),
        "CanelaE": (-23.3, 0, 0), "PeE": (10.3, 8.1, -2.3), "CoxaD": (1.5, 0, -4.5), "CanelaD": (-2.7, 0, 0), "PeD": (0.6, -8.2, 2.5)},
    "caido": {"Raiz": (86, 0, 0, 0, 4.79, 4), "Quadril": (4, 0, 3), "Tronco": (-3, 0, 3), "Cabeca": (6, 14, 8), "Bigode": (0, 0, 12),
        "OmbroE": (-20, 15.3, -61.4), "AntebracoE": (2.8, 2.4, -6.1), "OmbroD": (-21, -17.9, 67.7), "AntebracoD": (-12, -29.4, 31.6),
        "Cassetete": (-32.7, -9.5, -83.7), "CoxaE": (58, 0, -20), "CanelaE": (-74, 0, 0), "PeE": (24, 0, 10), "CoxaD": (30, 0, 22), "CanelaD": (-34, 0, 0),
        "PeD": (-14, 0, -10)},
}
POSTE = ((8.85, 6.75, -2.15), (-17, -38, -6))  # o meio da mão fechada e a inclinação do poste parado
ESCAPE = {"E": (-4.08, 18.24, 4.76), "D": (4.6, 18.12, 4.73)}  # a boca de cada cano, no Tronco
BOCA = (-9.17, 5.7, -1.95)  # o meio da rosquinha na ponta do canhão (a Rosquinheira), de onde sai cada tiro
NA_TESTA = (-96, 12, 156)  # na continência do Shared/RoboPose, o giro do Cassetete (o Post) que encosta a lâmpada na testa sem atravessar a cabeça
ESCUDO = [(0, -1.1), (0.66, -0.62), (0.9, 0.05), (0.84, 0.76), (0.42, 0.66), (0, 0.95), (-0.42, 0.66), (-0.84, 0.76), (-0.9, 0.05), (-0.66, -0.62)]
QUINA = math.radians(76)  # o tubo de cinco lados ainda sai redondo
LIMITE = 15000


# ------------------------------------------------------------------------------------------------------------------------------------------ ajudantes
def amassos(*lista):
    """A lataria batida: cada amasso é (onde, alcance, fundo, para onde a lata foi)."""
    lista = [(Vector(c), r, f, Vector(d).normalized()) for c, r, f, d in lista]

    def molda(x, y, z):
        p = Vector((x, y, z))
        for c, r, f, d in lista:
            t = (p - c).length / r
            if t < 1:
                p = p + d * f * (1 - t * t) ** 2
        return tuple(p)
    return molda


class Pele:
    """A lataria já desenhada de um rótulo, para colar coisas em cima (a janela, o remendo, a lasca da tinta) sem nada flutuar nem afundar: acha o
    ponto da pele por um raio."""

    def __init__(self, m, label):
        pontos, faces = [], []
        for g in m.groups.values():
            if label in g["labels"]:
                base = len(pontos)
                g["bm"].verts.index_update()
                pontos += [v.co.copy() for v in g["bm"].verts]
                faces += [[base + v.index for v in f.verts] for f in g["bm"].faces]
        self.arvore = BVHTree.FromPolygons(pontos, faces)

    def toca(self, de, para):
        para = Vector(para).normalized()
        p, n, _, _ = self.arvore.ray_cast(Vector(de), para)
        if p is None:
            raise ValueError(f"o raio de {tuple(de)} para {tuple(para)} não acha a lataria")
        return p, ((n if n.dot(para) < 0 else -n) - para * 0.5).normalized()

    def mira(self, de, para, giro=0.0):
        """Uma função (u para a direita de quem olha, v para cima) -> (ponto, normal), olhando de `de` na direção `para`."""
        para = Vector(para).normalized()
        lado = para.cross(Vector((0, 1, 0)))
        lado = lado.normalized() if lado.length > 0.1 else Vector((-1, 0, 0))
        alto, a = lado.cross(para), math.radians(giro)
        return lambda u, v: self.toca(Vector(de) + lado * (u * math.cos(a) - v * math.sin(a)) + alto * (u * math.sin(a) + v * math.cos(a)), para)


def tira(m, label, onde):
    """Tira o que nunca aparece: as faces deste rótulo (o que já foi desenhado dele) com o meio em `onde`."""
    for g in m.groups.values():
        if label in g["labels"]:
            fora = [f for f in g["bm"].faces if onde(f.calc_center_median())]
            bmesh.ops.delete(g["bm"], geom=fora, context="FACES")


def cantos(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def manta(m, label, cor, grade, fora=0.08, beira=0.12, material=""):
    """Um pedaço colado na lataria: a grade de (ponto, normal) `fora` para cima dela e a beirada entrando `beira` (None: sem beirada)."""
    h, w = len(grade), len(grade[0])
    bm = bmesh.new()
    a = [[bm.verts.new(p + n * fora) for p, n in linha] for linha in grade]
    for i in range(h - 1):
        for j in range(w - 1):
            bm.faces.new((a[i][j], a[i][j + 1], a[i + 1][j + 1], a[i + 1][j]))
    if beira is not None:
        borda = [(0, j) for j in range(w)] + [(i, w - 1) for i in range(1, h)] + [(h - 1, j) for j in range(w - 2, -1, -1)] + [(i, 0) for i in range(h - 2, 0, -1)]
        b = {(i, j): bm.verts.new(grade[i][j][0] - grade[i][j][1] * beira) for i, j in borda}
        for ij, pq in zip(borda, borda[1:] + borda[:1]):
            bm.faces.new((a[ij[0]][ij[1]], b[ij], b[pq], a[pq[0]][pq[1]]))
    bm.normal_update()
    if sum(f.normal.dot(grade[h // 2][w // 2][1]) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    cola(m, label, cor, material, bm)


def janela(m, label, cor, mira, w, h, nu=4, nv=2, canto=0.2, afina=0.0, fora=0.08, material="", onde=(0, 0), borracha=None, larga=0.17):
    """Um retângulo de canto redondo colado na pele: w e h são as metades; afina: quanto o alto é mais estreito. borracha: a cor da moldura, `larga`."""
    def linha(i, mais):
        v = 2 * i / nv - 1
        out = []
        for j in range(nu + 1):
            u = 2 * j / nu - 1
            s = 1 - canto * (abs(u) * abs(v)) ** 3
            out.append((onde[0] + u * (w + mais) * s * (1 - afina * v), onde[1] + v * (h + mais) * s))
        return out
    grade = [[mira(*p) for p in linha(i, 0.0)] for i in range(nv + 1)]
    if borracha is None:
        return manta(m, label, cor, grade, fora, material=material)
    beirada = [(0, j) for j in range(nu + 1)] + [(i, nu) for i in range(1, nv + 1)] + [(nv, j) for j in range(nu - 1, -1, -1)] + [(i, 0) for i in range(nv - 1, 0, -1)]
    largo = [linha(i, larga) for i in range(nv + 1)]
    fim = [mira(*largo[i][j]) for i, j in beirada]
    perto = [grade[i][j] for i, j in beirada]
    aneis = [[tuple(p - q * 0.08) for p, q in fim], [tuple(p + q * (fora + 0.06)) for p, q in fim], [tuple(p + q * (fora + 0.06)) for p, q in perto], [tuple(p + q * (fora - 0.02)) for p, q in perto]]
    meio, normal = mira(*onde)
    dentro = meio - normal * 3
    centros = [tuple(dentro)] * 3 + [[tuple(p + (p - meio) * 2) for p, _ in perto]]
    centros[2] = tuple(dentro)
    casca(m, label, aneis[:3], lambda i, q: borracha, centros=centros[:3])
    casca(m, label, aneis[2:], lambda i, q: borracha, centros=[centros[3]] * 2)
    manta(m, label, cor, grade, fora, None, material=material)


def chapa(m, label, cor, mira, contorno, fora=0.08, material="", miolo=0.5):
    """Um desenho qualquer [(u, v), ...] colado na pele: a beirada, uma volta no meio (miolo; None: sem ela) e o centro."""
    n = len(contorno)
    cu, cv = sum(p[0] for p in contorno) / n, sum(p[1] for p in contorno) / n
    aneis = [[mira(cu + (u - cu) * s, cv + (v - cv) * s) for u, v in contorno] for s in ((1.0, miolo) if miolo else (1.0,))]
    p, normal = mira(cu, cv)
    bm = bmesh.new()
    voltas = [[bm.verts.new(q - w * 0.1) for q, w in aneis[0]]] + [[bm.verts.new(q + w * fora) for q, w in a] for a in aneis]
    for a, b in zip(voltas, voltas[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    meio = bm.verts.new(p + normal * fora)
    for i in range(n):
        bm.faces.new((voltas[-1][i], voltas[-1][(i + 1) % n], meio))
    bm.normal_update()
    if sum(f.normal.dot(normal) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    cola(m, label, cor, material, bm)


def lasca(m, label, cor, mira, r, sorte, estica=1.6):
    """A tinta descascada: uma mancha de contorno torto, de lata crua."""
    rnd = random.Random(sorte)
    n = 7
    chapa(m, label, cor, mira, [(r * estica * rnd.uniform(0.55, 1.0) * math.cos(2 * math.pi * i / n), r * rnd.uniform(0.5, 1.0) * math.sin(2 * math.pi * i / n)) for i in range(n)], fora=0.05, miolo=None)


def parafuso(m, label, cor, p, n, r, material="Metal"):
    """O parafusão sextavado, a cabeça para `n`."""
    s = Sub(m, tuple(p), aim(n))
    casca(s, label, [volta((0, y, 0), 6, q, q) for q, y in ((r, -0.12), (r, r * 0.4), (r * 0.8, r * 0.55))], lambda i, q: cor, centros=[(0, 0, 0)] * 3, pontas=(None, (0, r * 0.62, 0)), material=material)


def cupula(m, label, cor, r, h, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, rings=2, material="", fundo=False):
    """A meia bola, o topo em +Y. Sem o fundo, que quase sempre fica enterrado (fundo: com ele)."""
    s = Sub(m, pos, rot, scale=scale)
    arco = [math.pi / 2 * i / rings for i in range(rings)]
    casca(s, label, [volta((0, h * math.sin(a), 0), seg, r * math.cos(a), r * math.cos(a)) for a in arco], lambda i, q: cor, centros=[(0, -h, 0)] * rings, pontas=(None, (0, h, 0)), material=material)
    if fundo:
        casca(s, label, [volta((0, 0, 0), seg, r, r)], lambda i, q: cor, centros=[(0, h, 0)], pontas=(None, (0, 0, 0)), material=material)


def aro(m, label, cor, r, larga, fundo, pos=(0, 0, 0), rot=(0, 0, 0), seg=14, material=""):
    """O aro de um farol ou de um relógio, a frente para +Y: por fora r, `larga` de borda, `fundo` para trás (a de dentro encosta no vidro)."""
    casca(Sub(m, pos, rot), label, [volta((0, y, 0), seg, q, q) for q, y in ((r, -fundo), (r * 0.97, 0.0), (r - larga * 0.4, 0.05), (r - larga, -fundo * 0.35))], lambda i, q: cor,
          centros=[(0, -9, 0)] * 4, material=material)


def roda(m, label, pos, lado, r, larga, borracha=TINTA, seg=8):
    """Um pneu com a calota para o lado `lado` (-1 ou 1) do eixo X. O tamanho: raio r, metade da largura `larga`. O lado de dentro fica aberto, na lata."""
    s = Sub(m, pos, (0, 0, -lado * 90))
    pneu = [(r * 0.96, -larga * 1.6), (r, larga * 0.4), (r * 0.86, larga), (r * 0.6, larga * 0.94)]
    casca(s, label, [volta((0, y, 0), seg, q, q) for q, y in pneu], lambda i, _: borracha, centros=[(0, 0, 0)] * len(pneu))
    casca(s, label, [volta((0, larga * 0.94, 0), seg, r * 0.6, r * 0.6)], lambda i, _: ACO, centros=[(0, 0, 0)], pontas=(None, (0, larga * 1.12, 0)), material="Metal")


def estrela(r, dentro=0.5, pontas=5):
    return [((r if i % 2 == 0 else r * dentro) * math.sin(math.pi * i / pontas), (r if i % 2 == 0 else r * dentro) * math.cos(math.pi * i / pontas)) for i in range(2 * pontas)]


def rosca(m, label, r, tubo, pos=(0, 0, 0), rot=(0, 0, 0), cobertura=ROSA, massa=MASSA, seg=18, granulado=0, cores=(BRANCO, OURO), sorte=3, simples=False):
    """A rosquinha deitada, a cobertura estufada para +Y, escorrendo em gotas de tamanho diferente. simples: a pequena, de 5 lados."""
    s = Sub(m, pos, rot)
    gota = (0.15, 1.0, 0.55, 0.0, 0.8, 0.25, 0.95, 0.4)
    graus = ((-125, 0), (-55, 0), (22, -1), (90, 0), (158, 1)) if simples else ((-110, 0), (-50, 0), (8, -1), (52, 0), (90, 0), (128, 0), (170, 1))
    aneis = []
    for a, pinga in graus:
        linha = []
        for q in range(seg):
            g = math.radians(a + pinga * (34 if not simples else 18) * gota[(q * 3 + (pinga > 0)) % len(gota)])
            t = tubo * (1.07 if 40 < a < 140 else 1.0)
            v = 2 * math.pi * q / seg
            linha.append(((r + t * math.cos(g)) * math.sin(v), t * math.sin(g), -(r + t * math.cos(g)) * math.cos(v)))
        aneis.append(linha)
    n = len(aneis)
    centros = [[(r * math.sin(2 * math.pi * q / seg), 0.0, -r * math.cos(2 * math.pi * q / seg)) for q in range(seg)]] * (n + 1)
    casca(s, label, aneis + aneis[:1], lambda i, q: cobertura if 2 <= i < (4 if simples else 6) else massa, centros=centros)
    rnd = random.Random(sorte)
    for g in range(granulado):
        q, a = 2 * math.pi * (g + rnd.uniform(-0.2, 0.2)) / granulado, math.radians((58, 94, 128)[g % 3] + rnd.uniform(-7, 7))
        d = Vector((math.cos(a) * math.sin(q), math.sin(a), -math.cos(a) * math.cos(q)))
        p = Vector((r * math.sin(q), 0, -r * math.cos(q))) + d * (tubo * 1.07)
        t = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized() * tubo * 0.2
        s.sweep(label, cores[g % len(cores)], [tuple(p - t), tuple(p + t)], tubo * 0.1, segments=4)


def no_eixo(m, a, b, label=None):
    """Um pincel com a origem em `a` e o +Y apontando para `b`."""
    return Sub(m, tuple(a), aim(Vector(b) - Vector(a)), label=label)


# ------------------------------------------------------------------------------------------------------------------------------------------- a cabeça
def cabeca(m):
    """A viatura batida: o capô é a testa, os faróis são os olhos (um veio de outro carro e é maior), o limpador de para-brisa é a sobrancelha, a grade
    é a boca, com um dente de ouro, e o para-choque é o queixo."""
    e, n = "Cabeca", 26
    # (altura, metade da largura, frente, traseira, quão quadrada)
    linhas = ((16.55, 3.3, -3.8, 2.7, 3.0), (16.9, 4.35, -5.1, 3.55, 3.6), (17.8, 4.8, -5.8, 4.0, 3.9), (18.8, 4.8, -5.7, 4.05, 3.9), (19.6, 4.62, -5.2, 3.9, 3.7), (20.15, 4.3, -4.3, 3.6, 3.5),
              (20.55, 4.14, -3.3, 3.35, 3.5), (21.5, 3.92, -2.75, 3.1, 3.5), (22.3, 3.45, -2.1, 2.6, 3.1), (22.68, 2.5, -1.3, 1.8, 2.7))
    molda = amassos(((3.9, 19.8, -4.4), 2.7, 0.85, (-0.5, -1, 0.5)), ((-3.0, 22.7, 0.7), 2.0, 0.75, (0.4, -1, -0.2)), ((4.9, 18.2, 1.0), 2.0, 0.6, (-1, 0, 0.1)),
                    ((-4.9, 18.9, 2.6), 1.9, 0.6, (1, -0.2, -0.3)), ((2.4, 17.6, 4.1), 1.8, 0.5, (-0.2, 0.2, -1)))
    aneis = [[molda(*p) for p in volta((0, y, (z0 + z1) / 2), n, rx, (z1 - z0) / 2, q)] for y, rx, z0, z1, q in linhas]

    def tinta(i, q):
        a, b = aneis[i][q], aneis[i][(q + 1) % n]
        if i == 0:
            return AZUL2
        return BRANCO if i >= 5 or (1 < i < 4 and abs(a[0] + b[0]) > 8.0 and -2.6 < (a[2] + b[2]) / 2 < 1.8) else AZUL
    casca(m, e, aneis, tinta, centros=[(0, y, 0) for y, *_ in linhas], pontas=((0, 16.5, -0.5), molda(0, 22.8, 0.25)))
    pele = Pele(m, e)
    frente, tras = pele.mira((0, 0, -14), (0, 0, 1)), pele.mira((0, 0, 14), (0, 0, -1))

    # os vidros, com o risco de luz
    janela(m, e, VIDRO, frente, 3.05, 0.76, nu=6, nv=2, afina=0.07, onde=(0, 21.32), borracha=TINTA)
    manta(m, e, CREME, [[frente(1.5 + u + v * 0.5, 21.32 + v) for u in (-0.2, 0.2)] for v in (-0.6, 0.0, 0.6)], 0.13, None)
    janela(m, e, VIDRO, tras, 2.6, 0.64, nu=4, nv=2, afina=0.08, onde=(0, 21.35), borracha=TINTA)
    for s in (-1, 1):
        lado = pele.mira((s * 14, 0, 0), (-s, 0, 0))
        for u in (-0.95, 1.45):  # u para a direita de quem olha
            janela(m, e, VIDRO, lado, 0.95, 0.6, nu=2, nv=1, onde=(-s * u, 21.25), borracha=TINTA)
        # a maçaneta e o distintivo da porta
        p, q = lado(s * 1.1, 19.05)
        m.capsule(e, ACO, 0.62, 0.14, pos=tuple(p + q * 0.1), rot=(90, 0, 0), segments=5, rings=1, **METAL)
        chapa(m, e, TINTA, lambda u, v: lado(u - s * 0.35, v + 18.05), Malas.roda(0.76, 10), fora=0.06, miolo=None)
        chapa(m, e, OURO, lambda u, v: lado(u - s * 0.35, v + 18.05), estrela(0.58), fora=0.12, miolo=None)

    # os olhos: o casulo da lata, o aro cromado, a bola, a pupila e a pálpebra de lata, caída para o meio
    for s, r, y, desce in ((-1, 1.8, 19.75, 0.2), (1, 1.52, 19.6, 0.3)):
        x = s * 2.3
        casca(Sub(m, (x, y, -5.35), (90, 0, 0)), e, [volta((0, h, 0), 12, w, w) for h, w in ((0.0, r * 1.12), (1.2, r * 0.97), (2.1, r * 0.55))], lambda i, q: AZUL)
        aro(m, e, ACO, r * 1.16, r * 0.2, 0.3, pos=(x, y, -5.6), rot=(-90, 0, 0), seg=15, material="Metal")
        olho(Sub(m, (x, y, -5.45)), e, r * 0.99, (-s * 0.14, -0.1), desce, s * 13, seg=15)
    # as sobrancelhas: os limpadores, encostados no vidro
    for s in (-1, 1):
        pts = [frente(-s * u, v) for u, v in ((0.55, 20.98), (1.9, 21.55), (3.25, 21.8 + 0.18 * s))]
        m.tube(e, TINTA, [tuple(p + q * d) for (p, q), d in zip(pts, (0.75, 0.55, 0.3))], [0.2, 0.32, 0.17], segments=6, cap_rings=1)
    # o nariz: a buzina
    cupula(m, e, VERMELHO, 0.78, 1.0, pos=(0, 19.1, -5.95), rot=(-90, 0, 0), scale=(1.12, 1, 0.95), seg=11, rings=3)

    # a boca: a grade escura com três dentes, e o para-choque torto de queixo
    janela(m, e, TINTA, frente, 2.7, 0.55, nu=6, nv=1, fora=0.06, onde=(0, 17.5))
    for u, w, alto, cor in ((-0.98, 0.86, 0.86, BRANCO), (0.0, 0.9, 0.98, OURO), (0.98, 0.86, 0.8, BRANCO)):
        p, q = frente(u, 17.42)
        fofo(m, e, cor, (w, alto, 0.5), tuple(p + q * 0.12), k=4, n=2)
    queixo = [frente(u, 16.98 + 0.035 * u * u - 0.05 * u) for u in (-4.1, -3.0, -1.5, 0, 1.5, 3.0, 4.1)]
    m.tube(e, ACO, [tuple(p + q * 0.3) for p, q in queixo], [0.36] + [0.47] * 5 + [0.36], segments=6, cap_rings=1, **METAL)

    # as orelhas: um retrovisor inteiro e o outro pendurado pelo fio
    for s, cai in ((-1, 0), (1, 1)):
        ponta = (s * 5.35, 20.95 - cai * 1.1, -2.7)
        m.tube(e, TINTA, [(s * 4.0, 20.5, -2.5), (s * 4.7, 20.75, -2.6), ponta], 0.14, segments=4, cap_rings=1)
        r = Sub(m, ponta, (0, s * 14, s * (8 + cai * 38)))
        fofo(r, e, AZUL, (0.95, 1.5, 0.7), (s * 0.2, 0, 0), k=3.2, n=2)
        cupula(r, e, VIDRO, 0.36, 0.1, pos=(s * 0.2, 0, 0.3), rot=(90, 0, 0), scale=(0.9, 1, 1.45), seg=8, rings=1)

    # as rodas; atrás, as lanternas, a placa torta e o outro para-choque
    for s in (-1, 1):
        p, q = tras(-s * 3.3, 18.75)
        cupula(m, e, VERMELHO, 0.66, 0.34, pos=tuple(p), rot=aim(q), seg=10, rings=2)
        for z in (-3.3, 2.2):
            roda(m, e, (s * 4.55, 16.95, z), s, 1.32, 0.5, seg=10)
    janela(m, e, CREME, pele.mira((0, 17.95, 14), (0, 0, -1), 7), 1.25, 0.42, nu=2, nv=1, canto=0.1, fora=0.12)
    m.tube(e, ACO, [tuple(p + q * 0.24) for p, q in (tras(u, 17.05 + 0.02 * u * u) for u in (-3.9, -2.4, -0.8, 0.8, 2.4, 3.9))], 0.4, segments=5, cap_rings=1, **METAL)

    # a tinta gasta e o esparadrapo em cruz no galo da testa
    for u, v, r, sorte in ((-3.7, 18.3, 0.6, 1), (3.75, 18.2, 0.5, 2)):
        lasca(m, e, LATA, lambda a, b, u=u, v=v: frente(u + a, v + b), r, sorte)
    for s, u, v, r, sorte in ((1, 2.6, 18.1, 0.75, 5), (-1, 2.5, 18.4, 0.65, 6), (1, -3.0, 19.2, 0.5, 7)):
        lado = pele.mira((s * 14, 0, 0), (-s, 0, 0))
        lasca(m, e, LATA, lambda a, b, u=u, v=v: lado(u + a, v + b), r, sorte)
    galo = pele.mira((3.6 + 4.5, 19.3 + 6.0, -4.3 - 4.0), (-4.5, -6.0, 4.0), 24)
    for g in (0, 90):
        janela(m, e, CREME, (lambda u, v: galo(u, v)) if g == 0 else (lambda u, v: galo(v, u)), 0.85, 0.24, nu=3, nv=1, canto=0.12, fora=0.07 + g / 3000)
    for x in (-1.6, 1.6):  # os calços da sirene
        m.cylinder(e, TINTA, 0.7, 0.42, pos=(x, 22.55, 0.2), segments=6)


def pezinhos(m):
    """Os pés de chinelo que a cabeça guarda dentro do pescoço: só aparecem na queda, quando ela se solta e vai embora a pé."""
    e = "Cabeca"
    sola = [(-0.32, 0.75), (0.32, 0.75), (0.4, 0.1), (0.52, -0.75), (0.3, -1.2), (-0.3, -1.2), (-0.52, -0.75), (-0.4, 0.1)]
    for s in (-1, 1):
        f = Sub(m, (s * 0.88, 15.05, 0.0), (0, -s * 7, 0))
        f.slab(e, CREME, sola, 0.18, pos=(0, 0.09, 0), plane="XZ")
        cupula(f, e, ACO, 0.44, 0.5, pos=(0, 0.17, -0.2), scale=(0.92, 1, 1.9), seg=7, rings=2, material="Metal")
        for x in (-1, 1):  # as tiras do chinelo
            f.tube(e, VERMELHO, [(x * 0.46, 0.2, 0.05), (0, 0.66, -0.5), (0, 0.3, -1.02)], 0.1, segments=4, cap_rings=0)
        f.tube(e, ACO, [(0, 0.4, 0.2), (0, 1.75, 0.2)], 0.2, segments=6, cap_rings=0, **METAL)


def olho(q, label, r, olha, desce, tomba, seg=14, tampa=AZUL):
    """O farol de olho, a frente para -Z: a bola, a pupila com dois brilhos e a pálpebra de lata (desce: quanto do olho ela tapa; tomba: graus)."""
    de_frente = (-90, 0, 0)
    cupula(q, label, CREME, r, r * 0.5, rot=de_frente, seg=seg, rings=3 if seg > 12 else 2)
    x, y = olha[0] * r, olha[1] * r
    cupula(q, label, TINTA, r * 0.5, r * 0.2, pos=(x, y, -r * 0.4), rot=de_frente, scale=(1, 1, 1.12), seg=seg - 2, rings=2)
    for u, v, w in ((0.17, 0.2, 0.17), (-0.14, -0.2, 0.09)):
        cupula(q, label, CREME, r * w, r * 0.06, pos=(x - u * r, y + v * r, -r * 0.56), rot=de_frente, seg=6, rings=1)
    if desce:
        q.add(label, tampa, lp.shape_dome, lp.place((0, r * (1 - 2 * desce), 0.0), (0, 0, tomba)) @ Matrix.Diagonal((1.0, 1.0, 0.66, 1.0)), radius=r * 1.1, height=r * 2 * desce + 0.1 * r, segments=seg, rings=2)


def bigode(m, tufos=8, leve=False):
    """A vassoura de piaçava da rua: o pau em dois pedaços pregado no meio e os tufos, que caem, abrem e enrolam na ponta."""
    e = "Bigode"
    pau = curva([(0.0, 18.72, -6.8), (1.7, 18.45, -7.0), (3.3, 17.98, -6.8), (4.7, 17.62, -6.2)], 2)
    for s in (-1, 1):
        m.tube(e, MADEIRA, [(s * x, y, z) for x, y, z in pau[::3 if leve else 2]], [0.46, 0.44, 0.3] if leve else [0.44, 0.46, 0.4, 0.3], segments=5 if leve else 6, cap_rings=1)
        for i in range(tufos):
            t = i / (tufos - 1)
            f = t * (len(pau) - 1.001)
            a, b = Vector(pau[int(f)]), Vector(pau[int(f) + 1])
            p = a + (b - a) * (f - int(f))
            g0, g1 = 10 + 60 * t, 16 + 126 * t ** 1.5  # graus, de para baixo (0) até para fora (90) e para cima
            comp = 1.35 + 0.75 * t
            d0, d1 = (Vector((math.sin(math.radians(g)), -math.cos(math.radians(g)), 0)) for g in (g0, g1))
            meio = p + d0 * comp * 0.62 + Vector((0, 0, -0.16))
            pts = [p + d0 * 0.1, p + d0 * comp * 0.34 + Vector((0, 0, -0.12)), meio, meio + d1 * comp * 0.72 + Vector((0, 0, 0.05 + 0.2 * t))]
            raios = [0.42, 0.56, 0.54, 0.16]
            if leve:
                gordo = 8 / tufos * 0.95
                pts, raios = [pts[0], pts[2], pts[3]], [0.44 * gordo, 0.6 * gordo, 0.18]
            aneis = Malas.voltas([(s * q.x, q.y, q.z) for q in pts], raios, 5)
            fim = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.16
            casca(m, e, aneis, lambda i_, q, i=i: PIACAVA if i % 2 == 0 else PIACAVA2, pontas=(None, (s * fim.x, fim.y, fim.z)))
    if leve:
        m.box(e, ACO, (0.72, 1.15, 0.7), pos=(0, 18.6, -7.0), **METAL)
    else:
        fofo(m, e, ACO, (0.7, 1.15, 0.62), (0, 18.6, -7.1), k=5, n=2, material="Metal")


def sirene(m, seg=13, leve=False, cara=False):
    """O giroflex: gira em volta do meio, com a luz vermelha de um lado e a azul do outro. leve: sem o cromado de baixo; cara: a sirene de bolso, que
    acorda berrando."""
    e = "Sirene"
    if leve and not cara:
        casca(m, e, [volta((0, y, 0.2), 8, 2.8 * f, 1.1 * f, 5) for y, f in ((22.73, 0.94), (23.0, 1.0), (23.23, 0.94))], lambda i, q: TINTA, centros=[(0, 23, 0.2)] * 3, pontas=(None, (0, 23.24, 0.2)))
    else:
        m.box(e, TINTA, (5.6, 0.5, 2.6 if cara else 2.2), pos=(0, 22.98, 0.2), bevel=0.2)
    for s, cor in ((-1, C("FF2828")), (1, C("285AFF"))):
        perfil = [(1.02, 23.15), (0.96, 23.55), (0.62, 23.88)] if leve else [(1.02, 23.15), (1.0, 23.4), (0.84, 23.74), (0.5, 23.94)]
        casca(m, e, [volta((s * 1.62, y, 0.2), seg, r, r) for r, y in perfil], lambda i, q: cor, centros=[(s * 1.62, 23.1, 0.2)] * len(perfil), pontas=(None, (s * 1.62, 24.0, 0.2)), material="Neon")
        if not leve or cara:
            casca(m, e, [volta((s * 1.62, y, 0.2), seg, r, r) for r, y in ((1.2, 23.1), (1.18, 23.3), (0.98, 23.36))], lambda i, q: ACO, centros=[(s * 1.62, 22.5, 0.2)] * 3, material="Metal")
        if cara:
            o = Sub(m, (s * 1.62, 23.55, -0.7), (12, 0, 0))
            cupula(o, e, CREME, 0.46, 0.24, rot=(-90, 0, 0), scale=(1.3, 1, 0.98), seg=11, rings=1, fundo=True)
            cupula(o, e, TINTA, 0.2, 0.07, pos=(-s * 0.1, -0.02, -0.2), rot=(-90, 0, 0), scale=(1.35, 1, 1), seg=8, rings=1)
    if leve and not cara:
        m.box(e, ACO, (0.8, 0.8, 1.4), pos=(0, 23.4, 0.2), bevel=0.0, **METAL)
    else:
        fofo(m, e, ACO, (0.95, 0.85, 1.6), (0, 23.4, 0.2), k=3.5, n=2, material="Metal")
    if cara:
        cupula(m, e, TINTA, 0.34, 0.12, pos=(0, 23.42, -0.55), rot=(-90, 0, 0), scale=(0.9, 1, 1.0), seg=9, rings=1)


# ------------------------------------------------------------------------------------------------------------------------------------------- o tronco
def tronco(m):
    """O peitão: a lataria azul com o capô branco na frente, o relógio de ponto, o distintivo, a multa, o remendo, os paralamas dos ombros, os dois
    canos de escape atrás e o pombo dormindo."""
    e, n = "Tronco", 28
    linhas = ((9.75, 3.0, 2.4), (10.2, 3.9, 3.05), (11.0, 4.6, 3.6), (12.8, 5.6, 4.1), (14.6, 6.0, 4.05), (15.4, 5.4, 3.5), (15.95, 4.2, 2.8), (16.2, 2.8, 2.0))
    molda = amassos(((-4.9, 11.9, -2.2), 2.4, 0.85, (1, 0.1, 0.8)), ((5.3, 13.6, 1.8), 2.2, 0.7, (-1, 0, -0.4)), ((3.2, 15.2, -3.0), 1.9, 0.5, (-0.2, -1, 0.6)),
                    ((-3.4, 10.8, 3.2), 1.8, 0.5, (0.4, 0.2, -1)))
    aneis = [[molda(*p) for p in volta((0, y, 0.2), n, rx, rz, 2.7)] for y, rx, rz in linhas]
    vao = 1.85  # metade da largura do buraco da bateria, atrás
    for i in (2, 3, 4):
        for q, x in ((13, vao), (14, 0.0), (15, -vao)):
            aneis[i][q] = (x, aneis[i][q][1], aneis[i][q][2])

    def tinta(i, q):
        if i == 0 or (i in (2, 3) and q in (13, 14)):  # o que fica dentro do pneu, e o buraco da bateria
            return None
        return BRANCO if i <= 4 and (q <= 3 or q >= n - 4) else AZUL
    casca(m, e, aneis, tinta, centros=[(0, y, 0) for y, *_ in linhas], pontas=(None, (0, 16.25, 0.2)))
    pele = Pele(m, e)
    frente = pele.mira((0, 0, -14), (0, 0, 1))
    # o pescoço sanfonado
    casca(m, e, [volta((0, y, 0.1), 12, r, r) for r, y in ((2.3, 16.0), (2.0, 16.35), (2.35, 16.7))], lambda i, q: TINTA, centros=[(0, y, 0.1) for y in (16.0, 16.35, 16.7)])

    # o relógio de ponto: faltam cinco para as seis, e o cartão está de língua de fora
    r = Sub(m, (-0.6, 13.05, frente(0.6, 13.1)[0].z - 0.1), (-2, 0, 3))
    arco = [(1.92 * math.cos(math.pi * i / 8), 0.42 + 1.92 * math.sin(math.pi * i / 8)) for i in range(9)]
    r.slab(e, OURO, [(-1.72, -2.0), (1.72, -2.0)] + arco, 1.3, plane="XY", bevel=0.2, segments=1)
    cupula(r, e, CREME, 1.4, 0.05, pos=(0, 0.42, -0.72), rot=(-90, 0, 0), seg=16, rings=1)
    aro(r, e, TINTA, 1.56, 0.24, 0.3, pos=(0, 0.42, -0.84), rot=(-90, 0, 0), seg=16)
    for a in range(0, 360, 90):
        g = math.radians(a)
        r.box(e, TINTA, (0.16, 0.32, 0.1), pos=(-1.02 * math.sin(g), 0.42 + 1.02 * math.cos(g), -0.79), rot=(0, 0, a))
    for a, comp, w in ((177, 0.62, 0.26), (330, 0.95, 0.19)):  # quem olha vê o ponteiro correr para a direita, que é o -X
        g = math.radians(a)
        r.box(e, TINTA, (w, comp, 0.08), pos=(-comp / 2 * math.sin(g), 0.42 + comp / 2 * math.cos(g), -0.86), rot=(0, 0, a))
    cupula(r, e, VERMELHO, 0.2, 0.14, pos=(0, 0.42, -0.88), rot=(-90, 0, 0), seg=8, rings=1)
    r.box(e, TINTA, (1.9, 0.24, 0.16), pos=(0, -1.22, -0.64))
    cartao = Sub(r, (0.1, -1.25, -0.72), (9, 0, 6))
    cartao.box(e, CREME, (1.3, 1.5, 0.1), pos=(0, -0.72, 0))
    for v, w in ((-0.55, 0.9), (-0.85, 0.6), (-1.15, 0.8)):
        cartao.box(e, VERMELHO if w < 0.7 else AZUL, (w, 0.13, 0.05), pos=(0, v, -0.06))

    # o distintivo no lado do coração
    p, q = frente(4.2, 14.35)
    d = Sub(m, tuple(p + q * 0.02), (math.degrees(math.asin(q.y)), math.degrees(math.atan2(-q.x, -q.z)), -6))
    d.slab(e, OURO, ESCUDO, 0.4, plane="XY", bevel=0.1, segments=1, **METAL)
    d.slab(e, AZUL2, estrela(0.5), 0.2, pos=(0, 0.02, -0.17), plane="XY")

    # a multa que ele levou (por parar em fila dupla), só colada por cima
    grade = [[frente(-2.75 + 0.84 * u + 0.14 * v, 12.5 + 1.12 * v - 0.12 * u) for u in (-1, 0, 1)] for v in (-1, -0.2, 1)]
    grade[0] = [(p + q * d, q) for (p, q), d in zip(grade[0], (0.55, 0.2, 0.05))]
    manta(m, e, CREME, grade, 0.1, 0.05)
    p, q = frente(-2.72, 12.85)
    sinal = Sub(m, tuple(p + q * 0.1), (math.degrees(math.asin(q.y)), math.degrees(math.atan2(-q.x, -q.z)), 7))
    aro(sinal, e, VERMELHO, 0.56, 0.17, 0.1, rot=(-90, 0, 0), seg=10)
    sinal.box(e, VERMELHO, (0.8, 0.16, 0.12), rot=(0, 0, 45))
    sinal.box(e, TINTA, (1.0, 0.12, 0.06), pos=(0.12, -0.9, 0.02))

    # o remendo de outra lata, com quatro parafusos, e a tinta gasta
    lado = pele.mira((-10, 11.95, -8.9), (0.74, 0, 0.67), 8)
    janela(m, e, LARANJA, lado, 1.2, 0.95, nu=3, nv=2, canto=0.1, fora=0.13)
    for u in (-0.85, 0.85):
        for v in (-0.62, 0.62):
            parafuso(m, e, ACO, *(lambda pq: (pq[0] + pq[1] * 0.12, pq[1]))(lado(u, v)), 0.2)
    for de, para, r, sorte in (((10, 12.2, -8.6), (-0.76, 0, 0.65), 0.75, 11), ((3.3, 15.05, -14), (0, 0, 1), 0.5, 12), ((9, 11.4, 9), (-0.7, 0, -0.7), 0.8, 13), ((-3.4, 15.0, 14), (0, 0, -1), 0.6, 14)):
        lasca(m, e, LATA, pele.mira(de, para), r, sorte)


def costas(m):
    """O buraco da bateria, a moldura, a porta de geladeira e a bateria assustada."""
    e = "Tronco"
    # a moldura chata e a caixa escura por dentro
    fora, dentro = Malas.ret(4.8, 4.6, 0.7, 1), Malas.ret(3.75, 3.62, 0.4, 1)
    k.junta(m, e, AZUL2, k.shape_moldura, lp.place((0, 12.8, 0)), "", fora=fora, dentro=dentro, w0=3.0, w1=4.3, borda=0.14, costas=False)
    k.junta(m, e, TINTA, Malas.shape_aneis, None, "", aneis=[[(u, 12.8 + v, z) for u, v in dentro] for z in (4.1, 1.5)], tampa1=True, dentro=True)

    e = "Portinha"
    g = Sub(m, (0.05, 12.8, JUNTAS[e][1][2] + 0.34), label=e)
    g.slab(e, C("8FE3CF"), lp.rounded_outline(cantos(4.4, 4.2), 0.62, 2), 0.7, plane="XY", bevel=0.2, segments=1)
    g.slab(e, BRANCO, lp.rounded_outline(cantos(3.5, 3.3), 0.3, 1), 0.3, pos=(0, 0, -0.34), plane="XY")
    g.tube(e, ACO, [(1.62, 1.1, 0.25), (1.62, 0.95, 0.66), (1.62, -0.35, 0.66), (1.62, -0.5, 0.25)], 0.19, segments=5, cap_rings=0, **METAL)
    for y in (-1.35, 1.35):
        g.cylinder(e, ACO, 0.8, 0.28, pos=(-2.1, y, -0.1), segments=7, **METAL)
    # o ímã de pinguim e o de banana
    p = Sub(g, (-0.35, 0.38, 0.3))
    p.sphere(e, TINTA, 0.8, pos=(0, 0, 0.05), scale=(0.74, 1.05, 0.4), segments=10, rings=6)
    cupula(p, e, BRANCO, 0.44, 0.14, pos=(0, -0.16, 0.26), rot=(90, 0, 0), scale=(0.92, 1, 1.2), seg=10, rings=1)
    p.lathe(e, OURO, [(0.0, 0.0), (0.17, 0.02), (0.0, 0.32)], pos=(0, 0.3, 0.3), rot=(90, 0, 0), segments=5)
    for s in (-1, 1):
        cupula(p, e, BRANCO, 0.11, 0.05, pos=(s * 0.19, 0.46, 0.29), rot=(90, 0, 0), seg=6, rings=1)
        p.box(e, OURO, (0.42, 0.18, 0.3), pos=(s * 0.25, -0.8, 0.12))
    g.tube(e, OURO, [(-1.4, -1.32, 0.34), (-0.95, -1.56, 0.42), (-0.45, -1.42, 0.44), (-0.12, -1.02, 0.36)], [0.09, 0.22, 0.22, 0.08], segments=5, cap_rings=1)
    bateria(m)


def bateria(m):
    """A bateria de carro que move o robô, com cara de susto: ela olha para trás (+Z), de dentro da porta da geladeira."""
    e = "Bateria"
    b = Sub(m, (0, 12.72, 2.75))
    fofo(b, e, C("8CFF3C"), (2.9, 2.3, 1.7), k=6, n=3, material="Neon")
    fofo(b, e, TINTA, (3.05, 0.55, 1.85), (0, 1.12, 0), k=6, n=2)
    for s, cor in ((-1, VERMELHO), (1, AZUL)):  # os dois polos, com a garra do cabo
        b.cylinder(e, cor, 0.5, 0.36, pos=(s * 0.85, 1.5, 0.12), segments=8)
        b.tube(e, cor, [(s * 0.85, 1.6, 0.0), (s * 1.05, 1.75, -0.6), (s * 1.5, 1.3, -1.0)], 0.14, segments=4, cap_rings=0)
    cara = Sub(b, (0, -0.1, 0.84), (0, 180, 0))
    for s in (-1, 1):
        cupula(cara, e, CREME, 0.48, 0.2, pos=(s * 0.6, 0.22, 0), rot=(-90, 0, 0), scale=(1, 1, 1.15), seg=11, rings=2)
        cupula(cara, e, TINTA, 0.18, 0.08, pos=(s * 0.55, 0.2, -0.16), rot=(-90, 0, 0), seg=7, rings=1)
        cara.box(e, TINTA, (0.62, 0.15, 0.1), pos=(s * 0.6, 0.83, -0.03), rot=(0, 0, -s * 17))
    cupula(cara, e, TINTA, 0.25, 0.07, pos=(0, -0.52, 0), rot=(-90, 0, 0), scale=(1.2, 1, 0.95), seg=9, rings=1)


def pombo(m, pos, giro):
    """O pombo mascarado que achou o ombro quentinho e não acorda por nada: touca de dormir, a máscara e o olho fechado por cima dela."""
    e = "Tronco"
    pena, asa = C("A9B1D2"), LATA
    p = Sub(m, pos, (0, giro, 0))
    fofo(p, e, pena, (2.1, 1.8, 2.6), (0, 0.72, 0.1), k=2.2, n=3)
    for s in (-1, 1):
        fofo(p, e, asa, (0.55, 1.05, 2.0), (s * 0.95, 0.85, 0.35), (8, 0, s * 8), k=2.3, n=2)
    fofo(p, e, asa, (0.95, 0.32, 1.4), (0, 0.95, 1.6), (16, 0, 0), k=3, n=2)
    c = Sub(p, (0, 1.42, -0.85), (24, 0, 8))  # a cabeça enfiada no peito, tombada
    casca(c, e, [volta((0, y, 0.16), 9, r, r) for r, y in ((0.62, -0.58), (0.8, -0.32), (0.6, -0.02))], lambda i, q: C("46C4AA"), centros=[(0, -0.3, 0.16)] * 3)
    c.sphere(e, pena, 0.68, pos=(0, 0.12, 0), segments=10, rings=6)
    cupula(c, e, TINTA, 0.62, 0.34, pos=(0, 0.14, -0.44), rot=(-90, 0, 0), scale=(1.08, 1, 0.52), seg=11, rings=2)
    c.lathe(e, OURO, [(0.0, 0.0), (0.2, 0.02), (0.0, 0.56)], pos=(0, -0.14, -0.6), rot=(-108, 0, 0), segments=6)
    for s in (-1, 1):  # o olho fechado: um arco claro
        c.tube(e, CREME, [(s * 0.14, 0.18, -0.77), (s * 0.27, 0.09, -0.75), (s * 0.42, 0.18, -0.67)], 0.055, segments=4, cap_rings=0)
    casca(Sub(c, (0, 0.42, 0.06), (8, 0, 0)), e, [volta((0, y, 0), 9, r, r) for r, y in ((0.6, -0.17), (0.73, 0.0), (0.56, 0.17))], lambda i, q: BRANCO, centros=[(0, 0, 0)] * 3)
    c.tube(e, VERMELHO, [(0, 0.42, 0.06), (0.05, 0.85, 0.14), (0.42, 1.12, 0.3), (0.86, 0.86, 0.42)], [0.55, 0.43, 0.26, 0.1], segments=8, cap_rings=1)
    c.sphere(e, BRANCO, 0.25, pos=(0.96, 0.72, 0.44), segments=7, rings=4)


def paralama(m, s, cor):
    """O paralama do ombro, gordo como o de um fusca: um arco estufado por cima do pneu, com as duas pontas redondas, fechado por baixo (de lá de baixo
    todo mundo vê o avesso)."""
    x, y, z = s * 7.1, 14.3, 0.2
    gordo = [(0.1 + 1.62 * math.cos(math.pi * i / 5), 2.0 + 1.08 * math.sin(math.pi * i / 5)) for i in range(6)] + [(0.1, 2.3)]  # (para fora, longe do eixo)
    molda = amassos(((x + s * 1.3, y + 2.1, z - 1.9), 1.5, 0.35, (-s, -0.8, 0.6))) if s > 0 else amassos()

    def ponto(a, u, r):
        return molda(x + s * u, y + r * math.sin(math.radians(a)), z - r * math.cos(math.radians(a)))
    voltas = ((-7, 0.5), (6, 0.84), (28, 1.0), (59, 1.0), (90, 1.0), (121, 1.0), (152, 1.0), (174, 0.84), (187, 0.5))  # (graus, da frente para trás; quanto da grossura)
    casca(m, "Tronco", [[ponto(a, 0.1 + (u - 0.1) * f, 2.42 + (r - 2.42) * f) for u, r in gordo] for a, f in voltas], lambda i, q: cor,
          centros=[ponto(a, 0.1, 2.6) for a, _ in voltas], pontas=(ponto(-13, 0.1, 2.4), ponto(193, 0.1, 2.4)))


def escape(m, s):
    """O cano de escape de caminhão que sai das costas (a fumaça nasce na boca dele: ESCAPE). O da direita levou uma batida e ficou torto."""
    x, z = s * 3.95, 4.45
    m.tube("Tronco", ACO, [(s * 2.9, 11.6, 3.6), (s * 3.75, 12.1, 4.4), (x, 13.2, z), (x, 16.9, z)], 0.44, segments=8, cap_rings=0, **METAL)
    casca(m, "Tronco", [volta((x, h, z), 9, r, r) for h, r in ((13.7, 0.45), (13.85, 0.68), (15.6, 0.68), (15.75, 0.45))], lambda i, q: LATA, centros=[(x, 14.7, z)] * 4)
    boca = Sub(m, (x, 16.8, z), (12, 0, -26 if s > 0 else 5))
    casca(boca, "Tronco", [volta((0, h, 0), 9, r, r) for r, h in ((0.45, -0.15), (0.47, 0.75), (0.7, 1.42), (0.62, 1.5))], lambda i, q: ACO, centros=[(0, 0.6, 0)] * 4, material="Metal")
    casca(boca, "Tronco", [volta((0, h, 0), 9, r, r) for r, h in ((0.62, 1.5), (0.5, 1.2))], lambda i, q: TINTA, centros=[volta((0, 1.4, 0), 9, 9, 9)] * 2)
    cupula(boca, "Tronco", TINTA, 0.5, 0.02, pos=(0, 1.2, 0), seg=9, rings=1)


# ------------------------------------------------------------------------------------------------------------------------------------------ os braços
def pneu_do_ombro(m, label, pos, lado):
    """O pneu gordo do ombro: redondo de qualquer lado (ele tomba junto com o braço), de faixa branca e calota funda."""
    s = Sub(m, pos, (0, 0, -lado * 90))
    pneu = [(1.8, -0.8), (2.14, -0.28), (2.14, 0.28), (1.92, 0.7), (1.7, 0.88), (1.36, 0.98)]
    casca(s, label, [volta((0, y, 0), 14, q, q) for q, y in pneu], lambda i, _: BRANCO if i == 3 else PNEU, centros=[(0, 0, 0)] * 6, pontas=((0, -0.9, 0), None))
    casca(s, label, [volta((0, y, 0), 14, q, q) for q, y in (pneu[-1], (1.12, 0.7), (0.52, 0.94))], lambda i, _: ACO, centros=[(0, 0, 0)] * 3, pontas=(None, (0, 1.06, 0)), material="Metal")


def braco(m, s, cor, faixa):
    """O ombro de pneu, o braço curto e o antebraço gordo. Devolve o pincel do antebraço (a origem no cotovelo, o +Y para o punho) e o comprimento."""
    lado = "E" if s < 0 else "D"
    ombro, ante = "Ombro" + lado, "Antebraco" + lado
    p, cot = JUNTAS[ombro][1], Vector(JUNTAS[ante][1])
    pulso = Vector(JUNTAS["Rosquinheira" if s < 0 else "Cassetete"][1])
    pneu_do_ombro(m, ombro, p, s)
    parafuso(m, ombro, OURO, (p[0] + s * 0.98, p[1], p[2]), (s, 0, 0), 0.6)
    m.tube(ombro, cor, [(s * 7.55, 13.4, 0.25), (s * 8.1, 11.9, 0.45), tuple(cot)], [0.95, 1.04, 0.95], segments=10, cap_rings=1)
    a = no_eixo(m, cot, pulso)
    comp = (pulso - cot).length
    a.sphere(ante, ACO, 1.18, segments=10, rings=5, **METAL)
    perfil = [(1.0, 0.75), (1.44, 0.95), (1.64, 1.5), (1.76, 2.2), (1.66, 2.9), (1.44, comp)]
    cores = (cor, cor, faixa, cor, cor)
    casca(a, ante, [volta((0, y, 0), 14, r, r) for r, y in perfil], lambda i, q: cores[i], centros=[(0, 2, 0)] * len(perfil), pontas=((0, 0.7, 0), (0, comp + 0.1, 0)))
    parafuso(m, ante, OURO, cot + Vector((s * 1.12, 0, 0)), (s, 0, 0), 0.6)
    return a, comp


def lancador(m, a, comp):
    """A mão esquerda: o cano com uma rosquinha gigante na boca, a de chocolate já na agulha, e as de reserva no espeto do antebraço."""
    e = "Rosquinheira"
    q = Sub(a, (0, comp, 0))
    perfil = [(1.0, -0.12), (1.4, 0.0), (1.42, 0.5), (1.8, 0.95), (1.8, 1.25)]
    casca(q, e, [volta((0, y, 0), 13, r, r) for r, y in perfil], lambda i, _: ACO, centros=[(0, 0.5, 0)] * 5, pontas=((0, -0.14, 0), None), material="Metal")
    rosca(q, e, 1.62, 0.8, pos=(0, 1.6, 0), seg=19, granulado=12)
    cupula(q, e, TINTA, 1.1, 0.02, pos=(0, 1.35, 0), seg=10, rings=1)
    rosca(q, e, 0.5, 0.3, pos=(0, 1.75, 0), cobertura=CHOCO, seg=9, simples=True)
    # o espeto de reserva, do lado de fora do antebraço
    fora = a.at.inverted().to_3x3() @ Vector((-1, 0, 0.35))
    fora.y = 0
    fora.normalize()
    b, g = "AntebracoE", fora * 2.1
    a.tube(b, ACO, [tuple(fora * 1.3 + Vector((0, 0.95, 0))), (g.x, 0.95, g.z), (g.x, 3.5, g.z)], 0.18, segments=5, cap_rings=1, **METAL)
    for i, cor in enumerate((ROSA, CHOCO, ROSA)):
        rosca(a, b, 0.54, 0.37, pos=(g.x, 1.4 + 0.7 * i, g.z), cobertura=cor, seg=9, simples=True)


def poste(m):
    """O cassetete: um PosteRua arrancado da avenida, com o pedaço da calçada no pé, na mão de luva de borracha."""
    e = "Cassetete"
    p = Vector(JUNTAS[e][1])
    a = no_eixo(m, p, p + (p - Vector(JUNTAS["AntebracoD"][1])))
    luva = C("FFC81E")
    perfil = [(1.2, -0.66), (1.56, -0.62), (1.58, -0.4), (1.22, -0.05), (0.95, 0.4)]
    casca(a, e, [volta((0, y, 0), 13, r, r) for r, y in perfil], lambda i, q: luva, centros=[(0, 0, 0)] * 5, pontas=((0, -0.5, 0), None))
    h = Sub(m, *POSTE)  # o poste em pé: o +Y sobe por ele
    Malas.mao(Sub(h, scale=(6.6, 5.8, 6.6)), e, luva, 1)
    h.tube(e, FERRO, [(0, -2.6, 0), (0, 3.0, 0), (0, 8.1, 0)], [0.54, 0.42, 0.34], segments=8, cap_rings=0)
    for y, r in ((1.55, 0.64), (7.0, 0.56)):
        casca(h, e, [volta((0, y + v, 0), 9, r * f, r * f) for v, f in ((-0.2, 0.7), (-0.08, 1.05), (0.08, 1.05), (0.2, 0.7))], lambda i, q: OURO, centros=[(0, y, 0)] * 4)
    # o pé, com a calçada que veio junto e dois vergalhões
    molda = amassos(((1.0, 0.6, -0.9), 1.3, 0.6, (-1, -0.4, 1)), ((-1.1, -0.7, 0.6), 1.2, 0.5, (1, 0.5, -0.6)), ((0.2, -1.0, -1.0), 1.0, 0.4, (0, 1, 0.8)))
    fofo(h, e, CIMENTO, (2.8, 2.0, 2.6), (0, -3.0, 0), (6, 20, 8), k=3.6, n=3, molda=molda)
    for x, z, giro in ((0.5, 0.4, 0.4), (-0.55, -0.2, -0.5)):
        h.tube(e, C("B4623A"), [(x, -3.5, z), (x * 1.3, -4.35, z), (x * 1.3 + giro, -4.8, z)], 0.13, segments=4, cap_rings=1)
    # o braço curvo e a lâmpada
    arco, raios = curva([(0, 7.9, 0), (0.12, 9.0, 0), (0.9, 9.8, 0), (2.2, 10.0, 0)], 2, [0.34, 0.3, 0.28, 0.28])
    h.tube(e, FERRO, arco, raios, segments=6, cap_rings=0)
    t = Sub(h, (2.95, 9.95, 0), (0, 0, -8))
    fofo(t, e, FERRO, (2.7, 0.85, 1.6), (0, 0.1, 0), k=3.2, n=3)
    fofo(t, e, LUZ, (2.0, 0.7, 1.15), (0.1, -0.24, 0), k=3.0, n=2, material="Neon")


# ------------------------------------------------------------------------------------------------------------------------------ da cintura para baixo
def quadril(m):
    """A cintura: o pneuzinho, o cinto da polícia com a fivela e as algemas."""
    e = "Quadril"
    casca(m, e, [volta((0, y, 0.2), 20, rx, rz, 2.5) for y, rx, rz in ((7.02, 1.9, 1.4), (7.4, 2.8, 2.1), (8.3, 3.3, 2.5))], lambda i, q: AZUL, centros=[(0, 8.3, 0.2)] * 3, pontas=((0, 6.9, 0.2), None))
    casca(m, e, [volta((0, y, 0.2), 20, 3.3 + f, 2.5 + f, 2.5) for y, f in ((8.2, -0.05), (8.3, 0.12), (9.2, 0.16))], lambda i, q: TINTA, centros=[(0, 8.8, 0.2)] * 3)
    casca(m, e, [volta((0, 9.95 + y, 0.2), 22, 3.5 + r, 2.94 + r) for r, y in ((-0.1, -0.92), (0.66, -0.62), (0.92, 0.0), (0.66, 0.62), (-0.1, 0.92))], lambda i, q: PNEU, centros=[(0, 9.95, 0.2)] * 5)
    for q in range(11):  # os sulcos do pneu
        a = 2 * math.pi * (q + 0.5) / 11
        m.box(e, TINTA, (0.3, 1.0, 0.24), pos=(4.37 * math.sin(a), 9.95, 0.2 - 4.37 * 0.84 * math.cos(a)), rot=(0, -math.degrees(math.atan2(math.sin(a) * 0.84, math.cos(a))), 0))
    f = Sub(m, (0, 8.72, -2.62), (4, 0, 0))
    fofo(f, e, OURO, (2.0, 1.5, 0.55), k=4.5, n=2, material="Metal")
    f.slab(e, AZUL2, estrela(0.56), 0.2, pos=(0, 0, -0.24), plane="XY")
    for x, y, g in ((1.95, 7.75, 14), (2.55, 7.1, -20)):
        m.torus(e, ACO, 0.5, 0.13, pos=(x, y, -2.32 + 0.12 * (g > 0)), rot=(90, g, 0), segments=10, tube_segments=3, **METAL)
    m.tube(e, ACO, [(1.75, 8.6, -2.5), (1.85, 8.2, -2.42)], 0.13, segments=4, cap_rings=0, **METAL)


def porta(m):
    """A porta da viatura pendurada no cinto por um parafuso só: com 60% da vida ela cai."""
    e = "PortaSolta"
    s = Sub(m, (-4.35, 7.3, 0.25), (-7, 0, -9))
    contorno = lp.rounded_outline([(-2.35, -2.2), (2.35, -2.2), (2.45, 0.5), (1.55, 2.25), (-1.25, 2.25), (-2.45, 0.5)], 0.45, 1)
    s.slab(e, BRANCO, contorno, 0.6, plane="ZY", bevel=0.14, segments=1)
    s.slab(e, TINTA, lp.rounded_outline([(-2.1, 0.5), (2.1, 0.5), (1.33, 1.95), (-1.06, 1.95)], 0.25, 1), 0.68, plane="ZY")
    s.slab(e, VIDRO, lp.rounded_outline([(-1.85, 0.66), (1.85, 0.66), (1.2, 1.78), (-0.94, 1.78)], 0.2, 1), 0.76, plane="ZY")
    s.slab(e, AZUL, [(-2.38, -0.66), (2.38, -0.66), (2.42, -0.16), (-2.42, -0.16)], 0.67, plane="ZY")
    s.cylinder(e, AZUL, 0.76, 0.76, pos=(0, -1.27, 0), axis="X", segments=12)
    s.slab(e, OURO, estrela(0.58), 0.86, pos=(0, -1.27, 0), plane="ZY")
    for x in (-1, 1):
        s.capsule(e, ACO, 0.55, 0.14, pos=(x * 0.4, 0.14, 1.5), rot=(90, 0, 0), segments=5, rings=1, **METAL)
    m.tube(e, ACO, [(-3.45, 9.1, 0.3), (-4.0, 9.6, 0.3), (-4.3, 9.3, 0.3)], 0.22, segments=5, cap_rings=1, **METAL)


def perna(m, s):
    """A mola de amortecedor na coxa e o cone de trânsito na canela."""
    lado = "E" if s < 0 else "D"
    coxa, canela = "Coxa" + lado, "Canela" + lado
    a, b, c = (Vector(JUNTAS[r + lado][1]) for r in ("Coxa", "Canela", "Pe"))
    t = no_eixo(m, a, b)
    comp = (b - a).length
    cupula(t, coxa, AZUL, 1.15, 1.0, pos=(0, -0.35, 0), seg=10, rings=2)
    t.cylinder(coxa, TINTA, comp, 0.66, pos=(0, comp / 2, 0), segments=8)
    n = 17
    t.tube(coxa, ACO, [(1.12 * math.cos(math.pi * i / 4), 0.5 + (comp - 1.0) * i / n, 1.12 * math.sin(math.pi * i / 4)) for i in range(n + 1)], 0.27, segments=5, cap_rings=1, **METAL)
    q = no_eixo(m, b, c)
    comp = (c - b).length
    q.sphere(canela, AZUL, 0.98, segments=10, rings=5)
    parafuso(m, canela, OURO, b + Vector((0, 0, -0.9)), (0, 0.1, -1), 0.5)
    perfil = [(0.74, 0.55), (0.94, 1.0), (1.2, 1.62), (1.52, comp - 0.12)]
    casca(q, canela, [volta((0, y, 0), 13, r, r) for r, y in perfil], lambda i, _: BRANCO if i == 1 else LARANJA, centros=[(0, 1.4, 0)] * 4)
    m.box(canela, LARANJA, (3.3, 0.44, 3.3), pos=(c.x, c.y + 0.02, c.z), rot=(0, -s * 5, 0), bevel=0.2)


def fusca(m, s):
    """O pé: um fusquinha de brinquedo. O esquerdo é uma joaninha de olho apertado, levando pisão; o direito é de corda e só espera a hora de fugir."""
    e = "PeE" if s < 0 else "PeD"
    p = JUNTAS[e][1]
    cor, luz = (C("F2403C"), C("FF8A74")) if s < 0 else (C("FFCB2E"), CREME)
    f = Sub(m, (p[0], 0, p[2] - 0.75), (0, -s * 5, 0))
    for x in (-1, 1):  # os paralamas gordos (a metade de dentro fica no meio do carro)
        for z in (-2.05, 2.1):
            f.sphere(e, cor, 1.0, pos=(x * 1.42, 1.12, z), rot=(0, 0, -x * 14), scale=(0.8, 0.86, 1.32), segments=8, rings=5)
            roda(f, e, (x * 1.78, 0.8, z), x, 0.8, 0.46)
    volta_ = f.at.inverted()
    tira(m, e, lambda q: abs((volta_ @ q).x) < 1.0)
    # a casca inteira, de baixo para cima; a faixa do vidro é a mesma malha, com as colunas da cor do carro
    n = 18
    linhas = ((0.5, 1.3, -3.0, 2.9), (0.95, 1.6, -3.5, 3.4), (1.5, 1.6, -3.35, 3.2), (1.98, 1.4, -2.6, 2.75), (2.2, 1.36, -1.55, 2.3), (2.78, 1.16, -1.0, 1.6), (3.1, 0.7, -0.35, 1.0))
    aneis = [volta((0, y, (z0 + z1) / 2), n, rx, (z1 - z0) / 2, 2.2) for y, rx, z0, z1 in linhas]
    casca(f, e, aneis, lambda i, q: VIDRO if i == 4 and q not in (2, 6, 11, 15) else cor, centros=[(0, 1.4, 0)] * len(linhas), pontas=((0, 0.5, 0), (0, 3.18, 0.35)))
    # a cara: os faróis nos paralamas e o para-choque de boca
    for x in (-1, 1):
        o = Sub(f, (x * 1.12, 1.76, -3.2), (-8, -x * 8, 0))
        cupula(o, e, cor, 0.74, 1.0, pos=(0, 0, 0.05), rot=(90, 0, 0), seg=10, rings=2)
        aro(o, e, ACO, 0.8, 0.17, 0.2, pos=(0, 0, -0.1), rot=(-90, 0, 0), seg=10, material="Metal")
        if s < 0:  # > <
            cupula(o, e, luz, 0.66, 0.28, rot=(-90, 0, 0), seg=11, rings=2)
            for y in (-1, 1):
                o.tube(e, TINTA, [(x * 0.32, y * 0.32, -0.22), (-x * 0.26, 0.0, -0.34)], 0.1, segments=4, cap_rings=1)
        else:  # olhando para cima, de olho no resto do robô
            olho(o, e, 0.67, (0.0, 0.28), 0, 0, seg=11)
    if s < 0:
        boca = [(x * 1.35, 0.86 + 0.13 * (1 if i % 2 else -1), -3.62 + 0.22 * x * x) for i, x in enumerate((-1, -0.6, -0.2, 0.2, 0.6, 1))]
    else:
        boca = [(x * 1.3, 0.95 - 0.28 * x * x, -3.66 + 0.25 * x * x) for x in (-1, -0.5, 0, 0.5, 1)]
    f.tube(e, ACO, boca, 0.19, segments=5, cap_rings=1, **METAL)
    f.tube(e, ACO, [(-1.3, 0.9, 3.2), (0, 0.9, 3.55), (1.3, 0.9, 3.2)], 0.19, segments=5, cap_rings=1, **METAL)
    if s < 0:
        # as pintas e as anteninhas da joaninha
        cima = Pele(m, e).mira(tuple(f.at @ Vector((0, 9, 0))), (0, -1, 0), 5)
        for u, v, r in ((0.1, 2.98, 0.4), (0.62, -2.45, 0.4), (-0.62, -2.7, 0.36), (1.45, -2.0, 0.38)):
            chapa(m, e, TINTA, lambda a, b, u=u, v=v: cima(u + a, v + b), Malas.roda(r, 8), fora=0.06, miolo=None)
        for x in (-1, 1):
            f.tube(e, TINTA, [(x * 0.35, 1.8, -2.75), (x * 0.5, 2.6, -3.0), (x * 0.95, 2.85, -3.2)], 0.08, segments=4, cap_rings=0)
            f.sphere(e, TINTA, 0.2, pos=(x * 0.98, 2.88, -3.22), segments=6, rings=3)
    else:
        # a corda
        c = Sub(f, (0, 1.75, 3.15), (0, 0, 24))
        c.cylinder(e, ACO, 0.9, 0.17, pos=(0, 0, 0.35), axis="Z", segments=6, **METAL)
        for x in (-1, 1):
            c.torus(e, ACO, 0.52, 0.19, pos=(x * 0.58, 0, 0.85), rot=(90, 0, 0), segments=9, tube_segments=3, **METAL)


# ------------------------------------------------------------------------------------------------------------------------------------- o robô inteiro
def delegado():
    m = Malas.Peca("DelegadoRobo", LIMITE, view=(-0.55, 0.12, -1.4))
    m.sharp = QUINA
    for label, (_, ponto) in JUNTAS.items():
        m.spin(label, ponto, EIXOS.get(label, (1, 0, 0)))
    tronco(m)
    costas(m)
    for s, cor in ((-1, AZUL), (1, BRANCO)):
        paralama(m, s, cor)
        escape(m, s)
    pombo(m, (-7.2, 17.05, 0.1), 28)
    cabeca(m)
    pezinhos(m)
    bigode(m)
    sirene(m)
    lancador(m, *braco(m, -1, AZUL, BRANCO))
    braco(m, 1, BRANCO, AZUL)
    poste(m)
    quadril(m)
    porta(m)
    for s in (-1, 1):
        perna(m, s)
        fusca(m, s)
    return m


# --------------------------------------------------------------------------------------------------------------------------------- o que fica no chão
def placa(m, label, pos, giro, tomba, contorno, alto):
    """Um pedaço de asfalto arrancado: por cima a cor da rua, na grossura a pedra clara. O -Z dele aponta para fora do buraco e fica no alto (tomba)."""
    s = Sub(Sub(m, pos, (0, giro, 0)), rot=(tomba, 0, 0))
    n = len(contorno)
    cx, cz = sum(p[0] for p in contorno) / n, sum(p[1] for p in contorno) / n
    aneis = [[(cx + (x - cx) * f, y, cz + (z - cz) * f) for x, z in contorno] for f, y in ((0.86, 0.0), (1.0, alto * 0.72), (0.9, alto))]
    casca(s, label, aneis, lambda i, q: QUEBRADO if i == 0 else ASFALTO, centros=[(cx, alto / 2, cz)] * 3, pontas=((cx, 0.0, cz), (cx, alto, cz)))
    return s


def placas(m, label, n, rx, rz, tamanho, tomba, sorte, vira=0.0, fundo=0.0):
    """A coroa de placas em volta do buraco, cada uma de um tamanho. Devolve os pincéis delas."""
    rnd = random.Random(sorte)
    out = []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-0.12, 0.12)) / n + vira
        w, comp = tamanho * rnd.uniform(0.85, 1.2), tamanho * rnd.uniform(0.7, 1.15)
        contorno = [(-w * 0.42, 0.3), (w * 0.4, 0.22), (w * 0.62, -comp * 0.62), (w * rnd.uniform(-0.2, 0.25), -comp), (-w * 0.6, -comp * 0.7)]
        out.append(placa(m, label, (rx * math.sin(a), fundo, -rz * math.cos(a)), -math.degrees(a) + rnd.uniform(-9, 9), tomba * rnd.uniform(0.7, 1.25), contorno, 0.5))
    return out


def poco(m, label, n, rx, rz, sorte, topo=0.12, fundo=0.03, dentro=0.76, saia=False):
    """O escuro do buraco: a beirada de terra desce para o fundo, que fica um tico acima da pista (a pista do mapa é inteira: nada pode ficar embaixo
    dela). saia: com o asfalto quebrado subindo por fora, para quando não há placas em volta tapando."""
    rnd = random.Random(sorte)
    r = [rnd.uniform(0.92, 1.08) for _ in range(n)]
    fora = [(x * f, topo, z * f) for (x, _, z), f in zip(volta((0, 0, 0), n, rx, rz), r)]
    casca(m, label, ([[(x * 1.16, 0.0, z * 1.16) for x, _, z in fora]] if saia else []) + [fora, [(x * dentro, fundo, z * dentro) for x, _, z in fora]], lambda i, q: QUEBRADO if saia and i == 0 else TERRA, centros=[(0, -9, 0)] * (3 if saia else 2))
    casca(m, label, [[(x * dentro, fundo, z * dentro) for x, _, z in fora]], lambda i, q: FUNDO, centros=[(0, -9, 0)], pontas=(None, (0, fundo, 0)))


def buraco():
    """O buraco da pisada, comprido como o fusquinha que afundou nele: a Pivot no meio, no alto da pista, o -Z para onde o robô olha."""
    m = Malas.Peca("BuracoPe", 500, view=(-0.6, 0.75, -1.2))
    poco(m, "Buraco", 14, 3.5, 4.7, 5)
    ps = placas(m, "Lasca", 10, 3.35, 4.45, 2.3, 27, 8)
    placas(m, "Lasca", 4, 4.9, 6.1, 1.1, 12, 21, 0.5)
    ps[3].box("Tinta", OURO, (0.62, 0.1, 1.5), pos=(0.05, 0.5, -0.95), rot=(0, 8, 0))  # um pedaço da faixa amarela veio junto
    return m


def risco(m, label, cor, pts, larguras, y=0.09):
    """Um risco no chão, em zigue-zague, com uma largura em cada ponto (0: fecha em ponta)."""
    bm = bmesh.new()
    lados = []
    for i, (p, w) in enumerate(zip(pts, larguras)):
        a, b = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, len(pts) - 1)])
        t = (b - a).normalized()
        n = Vector((-t.y, t.x)) * w / 2
        lados.append([bm.verts.new((p[0] + n.x, y, p[1] + n.y)), bm.verts.new((p[0] - n.x, y, p[1] - n.y))] if w else [bm.verts.new((p[0], y, p[1]))])
    for a, b in zip(lados, lados[1:]):
        f = bm.faces.new((a + b[::-1]) if len(a) == 2 else (a + b))
        f.normal_update()
        if f.normal.y < 0:
            f.normal_flip()
    cola(m, label, cor, "", bm)


def rachadura():
    """A rachadura redonda de quando ele cai do céu: a teia no asfalto, com o afundado no meio e umas placas levantadas. A Pivot no alto da pista."""
    m = Malas.Peca("Rachadura", 300, view=(-0.5, 1.2, -1.0))
    poco(m, "Buraco", 11, 3.3, 3.3, 4, topo=0.16, saia=True)
    rnd = random.Random(12)
    n, raios = 9, []
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-0.2, 0.2)) / n
        longe = rnd.uniform(9.6, 12.4)
        pts = [(2.9 * math.sin(a), -2.9 * math.cos(a))]
        for k, r in enumerate((5.4, 7.9, longe)):
            b = a + (0.13 if (k + i) % 2 else -0.13) * (1.15 - 0.2 * k)
            pts.append((r * math.sin(b), -r * math.cos(b)))
        raios.append(pts)
        risco(m, "Racha", FUNDO, pts, (0.95, 0.62, 0.42, 0))
        c = Vector(pts[2])
        d = (Vector(pts[3]) - c).normalized()
        d = Matrix.Rotation(0.75 if i % 2 else -0.75, 2) @ d
        risco(m, "Racha", FUNDO, [tuple(c - d * 0.1), tuple(c + d * rnd.uniform(1.6, 2.6))], (0.34, 0))
    for k, fora in ((1, (2, 6)), (2, (0, 4, 7))):  # os anéis da teia, com falhas
        for i in range(n):
            if i in fora:
                continue
            a, b = Vector(raios[i][k]), Vector(raios[(i + 1) % n][k])
            meio = (a + b) / 2
            meio = meio * ((a.length + b.length) / 2 / meio.length) * rnd.uniform(0.93, 1.07)
            risco(m, "Racha", FUNDO, [tuple(a), tuple(meio), tuple(b)], (0.14, 0.4 - 0.08 * k, 0.12))
    placas(m, "Lasca", 4, 3.5, 3.5, 2.1, 20, 6, 0.6)
    return m


# ---------------------------------------------------------------------------------------------------------- a rosquinha e as peças que a pessoa junta
def rosquinha():
    """A rosquinha gigante que cai e sai rolando: deitada, com o meio na origem; em pé, ela roda em volta do Y dela."""
    m = Malas.Peca("Rosquinha", 400, view=(-0.4, 0.9, -1.2))
    rosca(m, "Rosquinha", 1.54, 0.86, seg=18, granulado=11, cores=(BRANCO, OURO, C("5AC8FF")), sorte=5)
    return m


def peca(nome, view):
    """Uma das cinco peças do MINI DELEGADO, com uns 2 studs, o meio na origem e a cara para -Z."""
    return Malas.Peca(nome, 350, view=view)


def peca_sirene():
    m = peca("PecaSirene", (-0.5, 0.45, -1.4))
    q = 0.42
    sirene(Sub(m, (0, -23.35 * q * 1.4, -0.2 * q), scale=(q, q * 1.4, q)), seg=9, leve=True, cara=True)
    return m


def bigodinho(q, e, mini=False):
    """O bigodão de bolso (2,7 de largo): dois chifres de piaçava com as mechas ao comprido e a ponta enrolada, uns fios soltos embaixo e o cabo da
    vassoura por cima. mini: só os chifres, que o nariz junta no meio."""
    for s in (-1, 1):
        pts = [(s * x, y, z) for x, y, z in ((0.03, 0.05, -0.04), (0.34, 0.02, -0.13), (0.72, -0.13, -0.12), (1.05, -0.1, -0.05), (1.29, 0.13, 0.01), (1.22, 0.44, 0.04))]
        aneis = [[tuple(Vector(c) + (Vector(p) - Vector(c)) * (0.76 if i % 2 else 1.06)) for i, p in enumerate(a)] for a, c in zip(Malas.voltas(pts, [0.2, 0.33, 0.33, 0.25, 0.15, 0.06], 8), pts)]
        casca(q, e, aneis, lambda i, k: PIACAVA if (k + 1) // 2 % 2 else PIACAVA2, pontas=(None if mini else (0, 0.05, 0), (s * 1.18, 0.56, 0.05)))
        if mini:
            continue
        for i in range(3):
            x, y = 0.2 + 0.27 * i, (-0.12, -0.2, -0.25)[i]
            casca(q, e, [volta((s * x, y, -0.12), 4, 0.14, 0.12)], lambda i_, k, i=i: PIACAVA if i % 2 else PIACAVA2, centros=[(s * x, 0, -0.1)], pontas=(None, (s * (x + 0.05 + 0.07 * i), y - 0.32, -0.16)))
        q.tube(e, MADEIRA, [(0, 0.29, -0.1), (s * 0.5, 0.27, -0.12), (s * 0.86, 0.14, -0.08)], [0.12, 0.12, 0.09], segments=5, cap_rings=1)
    if not mini:
        q.box(e, ACO, (0.24, 0.5, 0.34), pos=(0, 0.16, -0.2), bevel=0.05, **METAL)


def peca_bigode():
    m = peca("PecaBigode", (-0.35, 0.2, -1.4))
    bigodinho(Sub(m, (0, 0.05, 0.05)), "Bigode")
    return m


def pilha(q, e, mini=False):
    """A bateria de bolso (2 de largo), a cara para -Z, de mãos ao alto: os braços são os cabos e as mãos, as garras de chupeta. mini: a das costas do
    mini, sem os braços e sem o que fica dentro dele."""
    casca(q, e, [volta((0, y, 0), 12, 0.98 * f, 0.58 * f, 4.5) for y, f in ((-0.86, 0.88), (-0.72, 1.0), (0.46, 1.055))], lambda i, k: None if mini and k in (5, 6) else C("8CFF3C"), centros=[(0, -0.2, 0)] * 3,
          pontas=(None if mini else (0, -0.88, 0), None), material="Neon")
    casca(q, e, [volta((0, y, 0), 12, 1.04 * f, 0.64 * f, 4.5) for y, f in ((0.44, 1.0), (0.76, 0.97))], lambda i, k: TINTA, centros=[(0, 0.6, 0)] * 2, pontas=(None, (0, 0.82, 0)))
    for s, cor in ((-1, VERMELHO), (1, AZUL)):
        casca(q, e, [volta((s * 0.5, y, 0), 6, r, r) for y, r in ((0.7, 0.25), (1.02, 0.22))], lambda i, k: cor, centros=[(s * 0.5, 0.6, 0)] * 2, pontas=(None, (s * 0.5, 1.05, 0)))
        if not mini:
            q.tube(e, cor, [(s * 0.9, 0.0, -0.05), (s * 1.32, 0.1, -0.12), (s * 1.36, 0.62, -0.16)], 0.085, segments=4, cap_rings=0)
            for g in (-1, 1):
                q.tube(e, ACO, [(s * 1.36 + g * 0.04, 0.54, -0.16), (s * 1.36 + g * 0.17, 1.02, -0.16)], [0.11, 0.05], segments=3, cap_rings=0, **METAL)
        cupula(q, e, CREME, 0.33, 0.14, pos=(s * 0.4, 0.0, -0.57), rot=(-90, 0, 0), scale=(1, 1, 1.15), seg=9, rings=1 if mini else 2)
        cupula(q, e, TINTA, 0.13, 0.05, pos=(s * 0.36, 0.0, -0.68 if mini else -0.69), rot=(-90, 0, 0), seg=6, rings=1)
        q.tube(e, TINTA, [(s * 0.22, 0.47, -0.69), (s * 0.62, 0.36, -0.67)], 0.06, segments=3, cap_rings=0)
    cupula(q, e, TINTA, 0.17, 0.05, pos=(0, -0.45, -0.57), rot=(-90, 0, 0), scale=(1.2, 1, 0.95), seg=8, rings=1)


def peca_bateria():
    m = peca("PecaBateria", (-0.5, 0.35, -1.4))
    pilha(m, "Bateria")
    return m


def cara_distintivo(q, e):
    """O distintivo com a cara do dono: a estrela na testa, o olho desconfiado e o bigode."""
    q.slab(e, OURO, ESCUDO, 0.42, plane="XY", bevel=0.1, segments=1, **METAL)
    q.slab(e, AZUL, [(x * 0.8, y * 0.8) for x, y in ESCUDO], 0.12, pos=(0, 0, -0.2), plane="XY")
    q.slab(e, CREME, estrela(0.32), 0.16, pos=(0, 0.42, -0.26), plane="XY")
    for s in (-1, 1):
        cupula(q, e, CREME, 0.21, 0.13, pos=(s * 0.27, 0.0, -0.24), rot=(-90, 0, 0), scale=(1, 1, 1.1), seg=11, rings=1)
        cupula(q, e, TINTA, 0.1, 0.05, pos=(s * 0.23, -0.02, -0.325), rot=(-90, 0, 0), seg=8, rings=1)
        q.box(e, TINTA, (0.36, 0.1, 0.1), pos=(s * 0.27, 0.19, -0.32), rot=(0, 0, s * 14))
        q.tube(e, PIACAVA, [(0, -0.26, -0.33), (s * 0.24, -0.33, -0.36), (s * 0.5, -0.24, -0.31), (s * 0.62, -0.04, -0.27)], [0.11, 0.145, 0.1, 0.03], segments=5, cap_rings=1)


def peca_distintivo():
    m = peca("PecaDistintivo", (-0.45, 0.2, -1.4))
    cara_distintivo(Sub(m, scale=(1.0,) * 3), "Distintivo")
    return m


def fusquinha(q, e, mini=False):
    """O pé de bolso, a joaninha de olho apertado. mini: sem as antenas, o fundo e o teto, que o chão e o cone escondem."""
    cor, n = C("F2403C"), 10
    linhas = ((0.5, 1.3, -3.0, 2.9), (1.2, 1.68, -3.5, 3.4), (2.05, 1.42, -2.0, 2.6), (2.82, 1.06, -0.9, 1.5))
    aneis = [volta((0, y, (z0 + z1) / 2), n, rx, (z1 - z0) / 2, 2.3) for y, rx, z0, z1 in linhas]
    casca(q, e, aneis, lambda i, k: VIDRO if i == len(linhas) - 2 and k not in (1, 3, 6, 8) else cor, centros=[(0, 1.4, 0)] * len(linhas), pontas=(None if mini else (0, 0.45, 0), None))
    if not mini:
        casca(q, e, aneis[-1:], lambda i, k: cor, centros=[(0, 1.4, 0)], pontas=(None, (0, 3.1, 0.35)))
    for x in (-1, 1):
        for z in (-2.05, 2.1):
            s = Sub(q, (x * 1.55, 0.88, z), (0, 0, -x * 90))
            casca(s, e, [volta((0, y, 0), 6, r, r) for r, y in ((0.88, -0.3), (0.8, 0.42))], lambda i, k: TINTA, centros=[(0, 0, 0)] * 2, pontas=(None, None) if mini else ((0, -0.4, 0), (0, 0.44, 0)))
            cupula(s, e, ACO, 0.8 if mini else 0.52, 0.1, pos=(0, 0.42, 0), seg=6, rings=1, material="Metal")
        o = Sub(q, (x * 1.0, 1.72, -3.12), (-12, -x * 10, 0))
        for h, giro in ((1.3, 90), (0.12, -90))[:1 if mini else 2]:  # o copo de trás e o aro
            cupula(o, e, ACO, 0.9, h, pos=(0, 0, 0.1), rot=(giro, 0, 0), seg=7, rings=1, material="Metal")
        cupula(o, e, C("FF8A74"), 0.88 if mini else 0.72, 0.36, pos=(0, 0, 0.09 if mini else 0.07), rot=(-90, 0, 0), seg=7, rings=1)
        for y in (-1, 1):  # > <
            o.tube(e, TINTA, [(x * 0.36, y * 0.38, -0.18), (-x * 0.28, 0.0, -0.33)], 0.13, segments=3, cap_rings=0)
        if not mini:
            q.tube(e, TINTA, [(x * 0.35, 1.85, -2.6), (x * 0.72, 3.0, -3.1)], [0.1, 0.22], segments=3, cap_rings=0)
    q.tube(e, ACO, [(-1.3, 1.02, -3.4), (-0.45, 0.7, -3.66), (0.45, 1.02, -3.66), (1.3, 0.7, -3.4)], 0.2, segments=3, cap_rings=0, **METAL)


def peca_pezinho():
    m = peca("PecaPezinho", (-0.8, 0.45, -1.3))
    q = 0.29
    fusquinha(Sub(m, (0, -1.6 * q, 0.05), scale=(q,) * 3), "Pezinho")
    return m


# ------------------------------------------------------------------------------------------------------------------------------------ o mini delegado
# As juntas do mini, em studs, com os mesmos nomes do grande. O Tronco é o corpo inteiro, com as pernas e o pé de chinelo: ele não gira. As cinco peças que a
# pessoa junta têm rótulo próprio (Sirene, Distintivo, Bigode, Bateria e Pezinho): dá para esconder a que ainda falta.
JUNTAS_MINI = {
    "Tronco": (None, (0, 0.55, 0)), "Cabeca": ("Tronco", (0, 1.2, 0)), "Bigode": ("Cabeca", (0, 1.58, -0.78)), "Sirene": ("Cabeca", (0, 2.34, 0.04)),
    "Distintivo": ("Tronco", (0, 0.88, -0.42)), "Bateria": ("Tronco", (0, 0.88, 0.38)), "Pezinho": ("Tronco", (-0.3, 0.3, 0)),
    "OmbroE": ("Tronco", (-0.44, 1.08, 0)), "AntebracoE": ("OmbroE", (-0.66, 0.74, 0)),
    "OmbroD": ("Tronco", (0.44, 1.08, 0)), "AntebracoD": ("OmbroD", (0.68, 0.74, 0)),
}
POSES_MINI = {
    "guarda": {"Cabeca": (0, 6, 3), "Bigode": (0, 0, 3), "OmbroE": (10, 0, -6), "OmbroD": (6, 0, 4), "AntebracoD": (-14, 0, 0)},
    "continencia": {"Cabeca": (3, 0, -9), "Bigode": (0, 0, 6), "OmbroE": (4, 0, -4), "OmbroD": (4.8, 11.2, 63.1), "AntebracoD": (59.7, -14, 69.3)},
}


def cabeca_mini(m):
    """A cabeça do pai, em ponto pequeno e gorducho: o mesmo carro batido, com o olho grande demais para a cara."""
    e, n = "Cabeca", 14
    linhas = ((11.6, 5.0, -4.6, 3.8, 2.8), (12.6, 7.0, -6.7, 5.2, 3.3), (15.2, 7.7, -7.6, 5.8, 3.5), (18.6, 7.1, -6.0, 5.4, 3.3), (20.0, 6.5, -4.2, 4.9, 3.2), (22.8, 5.7, -3.2, 4.2, 3.0), (23.9, 4.4, -2.1, 3.2, 2.6))
    molda = amassos(((-6.8, 15.5, 4.6), 3.4, 0.9, (1, 0, -0.7)))
    aneis = [[molda(*p) for p in volta((0, y, (z0 + z1) / 2), n, rx, (z1 - z0) / 2, q)] for y, rx, z0, z1, q in linhas]

    def tinta(i, q):
        a, b = aneis[i][q], aneis[i][(q + 1) % n]
        return BRANCO if i >= 4 or (i == 2 and abs(a[0] + b[0]) > 11 and abs(a[2] + b[2]) < 7) else AZUL2 if i == 0 else AZUL
    casca(m, e, aneis, tinta, centros=[(0, y, 0) for y, *_ in linhas], pontas=((0, 11.4, -0.4), molda(0, 24.1, 0.4)))
    pele = Pele(m, e)
    frente, tras = pele.mira((0, 0, -20), (0, 0, 1)), pele.mira((0, 0, 20), (0, 0, -1))
    janela(m, e, VIDRO, frente, 4.7, 1.0, nu=4, nv=1, afina=0.07, onde=(0, 21.7), fora=0.22)
    janela(m, e, VIDRO, tras, 4.0, 0.95, nu=2, nv=1, afina=0.08, onde=(0, 21.5), fora=0.14)
    for s in (-1, 1):
        lado = pele.mira((s * 20, 0, 0), (-s, 0, 0))
        janela(m, e, VIDRO, lambda u, v: lado(-s * (2.2 - u if u < 3.5 else -1.3 - (u - 3.5) * 0.45), v), 3.5, 0.95, nu=2, nv=1, onde=(3.5, 21.4), fora=0.2)
        p, q = tras(-s * 5.0, 17.6)
        cupula(m, e, VERMELHO, 1.0, 0.5, pos=tuple(p), rot=aim(q), seg=7, rings=1)
    # os olhos: o casulo, o aro, a bola, a pupila com o brilho e a pálpebra de lata, séria
    for s, r, desce in ((-1, 2.75, 0.17), (1, 2.4, 0.21)):
        x, y = s * 3.25, 18.35
        o = Sub(m, (x, y, -6.9), (-90, 0, 0))
        casca(o, e, [volta((0, h, 0), 12, w, w) for h, w in ((-2.6, r * 0.8), (0.0, r * 1.12))], lambda i, q: AZUL)
        casca(o, e, [volta((0, h, 0), 12, w, w) for h, w in ((-0.1, r * 1.14), (0.16, r * 0.92))], lambda i, q: ACO, centros=[(0, -9, 0)] * 2, material="Metal")
        cupula(o, e, CREME, r * 0.98, r * 0.46, seg=12, rings=2)
        o = Sub(m, (x - s * 0.16 * r, y, -6.9))
        cupula(o, e, TINTA, r * 0.54, r * 0.17, pos=(0, 0, -r * 0.4), rot=(-90, 0, 0), scale=(1, 1, 1.12), seg=10, rings=1)
        cupula(o, e, CREME, r * 0.17, r * 0.05, pos=(-0.18 * r, 0.2 * r, -r * 0.53), rot=(-90, 0, 0), seg=6, rings=1)
        m.add(e, AZUL2, lp.shape_dome, lp.place((x, y + r * (1 - 2 * desce), -6.9), (0, 0, s * 13)) @ Matrix.Diagonal((1.0, 1.0, 0.64, 1.0)), radius=r * 1.2, height=r * 2 * desce + 0.18 * r, segments=10, rings=2)
        # as rodas (a da frente é a bochecha) e a orelha de retrovisor
        q = Sub(m, (s * 7.2, 13.0, 0), (0, 0, -s * 90))
        casca(q, e, [volta((0, h, -4.3), 8, t, t) for t, h in ((2.1, -1.9), (2.1, 0.5), (1.3, 0.95))], lambda i, k: TINTA, centros=[(0, 0, -4.3)] * 3)
        cupula(q, e, ACO, 1.3, 0.25, pos=(0, 0.95, -4.3), seg=8, rings=1, material="Metal")
        casca(q, e, [volta((0, h, 3.4), 8, t, t) for t, h in ((2.0, -1.9), (1.9, 0.5))], lambda i, k: TINTA, centros=[(0, 0, 3.4)] * 2)
        cupula(q, e, ACO, 1.9, 0.3, pos=(0, 0.5, 3.4), seg=8, rings=1, material="Metal")
        cai = 1.5 if s < 0 else 0.0
        m.tube(e, TINTA, [(s * 6.2, 20.6, -3.4), (s * 8.4, 21.0 - cai, -3.6)], 0.24, segments=3, cap_rings=0)
        m.sphere(e, AZUL, 1.0, pos=(s * 8.9, 21.0 - cai * 1.2, -3.7), rot=(0, s * 14, s * (10 + cai * 24)), scale=(0.9, 1.35, 0.66), segments=7, rings=3)
    cupula(m, e, VERMELHO, 1.3, 1.5, pos=(0, 16.7, -8.0), rot=(-90, 0, 0), scale=(1.1, 1, 0.95), seg=10, rings=2)
    # a boca, com o dente de ouro, e o queixo de para-choque
    janela(m, e, TINTA, frente, 2.9, 0.62, nu=2, nv=1, fora=0.1, onde=(0, 13.9))
    p, q = frente(0.5, 14.0)
    m.box(e, OURO, (0.95, 0.95, 0.4), pos=tuple(p + q * 0.12))
    m.tube(e, ACO, [tuple(p + q * 0.35) for p, q in (frente(u, 12.6 + 0.02 * u * u) for u in (-5.6, -2.2, 2.2, 5.6))], [0.5, 0.68, 0.68, 0.5], segments=5, cap_rings=0, **METAL)


def corpo_mini(m):
    """A barriguinha de lata, as pernas de cone, o chinelo de um lado (do outro, o fusquinha que a pessoa achou) e as peças no lugar delas."""
    e, n = "Tronco", 12
    linhas = ((4.9, 2.6, 2.3), (5.8, 4.2, 3.7), (6.9, 4.7, 4.1), (9.6, 4.6, 4.0), (12.3, 3.2, 2.8))
    casca(m, e, [volta((0, y, 0), n, rx, rz, 2.3) for y, rx, rz in linhas], lambda i, q: TINTA if i == 1 else BRANCO if i == 2 and q in (10, 11, 0, 1) else AZUL2 if i == 0 else AZUL,
          centros=[(0, 8.5, 0)] * 5, pontas=((0, 4.7, 0), None))
    m.box(e, OURO, (1.7, 1.2, 0.5), pos=(0, 6.35, -4.0), rot=(-22, 0, 0), **METAL)
    for s, pe in ((-1, 2.7), (1, 2.3)):
        x = s * 2.75
        casca(m, e, [volta((x, y, 0), 9, r, r) for y, r in ((5.5, 1.1), (3.9, 1.5), (pe, 1.95))], lambda i, q: LARANJA if i else BRANCO, centros=[(x, 4.5, 0)] * 3)
    f = Sub(m, (2.85, 0, 0), (0, -9, 0))  # o chinelo
    casca(f, e, [volta((0, y, 0.2), 6, 0.62, 0.62) for y in (0.9, 3.4)], lambda i, k: ACO, material="Metal")
    f.slab(e, CREME, [(x * 2.3, z * 2.5) for x, z in ((-0.32, 0.75), (0.32, 0.75), (0.42, 0.1), (0.54, -0.75), (0.3, -1.2), (-0.3, -1.2), (-0.54, -0.75), (-0.42, 0.1))], 0.5, pos=(0, 0.25, 0), plane="XZ")
    cupula(f, e, ACO, 1.05, 1.25, pos=(0, 0.48, -0.5), scale=(0.95, 1, 1.9), seg=8, rings=2, material="Metal")
    for x in (-1, 1):
        f.tube(e, VERMELHO, [(x * 1.12, 0.5, 0.2), (0, 1.75, -1.3), (0, 0.6, -2.6)], 0.25, segments=3, cap_rings=0)
    fusquinha(Sub(m, (-3.0, 0, -0.7), (0, 7, 0), scale=(0.95,) * 3), "Pezinho", mini=True)
    d = Sub(m, (0, 9.15, -4.2), (4, 0, 0), scale=(1.75,) * 3)
    for cor, desenho, z, material in ((OURO, ESCUDO, 0.0, "Metal"), (AZUL, estrela(0.58), -0.2, "")):
        casca(d, "Distintivo", [[(x * f, y * f, z + h) for x, y in desenho] for f, h in ((1.0, 0.2), (1.0, -0.08), (0.86, -0.18))[0 if z == 0 else 1:]], lambda i, k: cor, centros=[(0, 0, 0.4)] * (3 if z == 0 else 2),
              pontas=(None, (0, 0, z - 0.2)), material=material)
    pilha(Sub(m, (0, 8.7, 4.6), (0, 180, 0), scale=(2.35,) * 3), "Bateria", mini=True)


def bracos_mini(m):
    """O braço da continência, de luva de borracha, e o da rosquinha."""
    for s, cor, faixa in ((-1, AZUL, BRANCO), (1, BRANCO, AZUL)):
        lado = "E" if s < 0 else "D"
        o, a = (Vector(JUNTAS_MINI[r + lado][1]) * 10 for r in ("Ombro", "Antebraco"))
        m.sphere("Ombro" + lado, cor, 1.5, pos=tuple(o), segments=8, rings=4)
        tira(m, "Ombro" + lado, lambda p: abs(p.x) < 3.9)
        q = no_eixo(m, o, a)
        casca(q, "Ombro" + lado, [volta((0, y, 0), 7, r, r) for r, y in ((0.85, 0.5), (0.95, (a - o).length))], lambda i, k: cor)
        e = "Antebraco" + lado
        q = no_eixo(m, a, a + (Vector((0.6, -3.1, -1.5)) if s > 0 else Vector((-0.9, -1.7, -2.6))))
        cupula(q, e, ACO, 1.08, 1.08, pos=(0, 0.35, 0), rot=(180, 0, 0), seg=7, rings=2, material="Metal")
        casca(q, e, [volta((0, y, 0), 9, r, r) for r, y in ((0.9, 0.4), (1.4, 1.0), (1.45, 1.9), (1.15, 2.9))], lambda i, k: faixa if i == 1 else cor, centros=[(0, 1.6, 0)] * 4)
        if s > 0:  # a mão aberta: os dedos juntos no +Y, a palma para dentro, o dedão para a frente
            luva = C("FFC81E")
            h = Sub(q, (0, 3.0, 0), (0, 90, 0))
            casca(h, e, [volta((0, y, 0), 9, r, r) for r, y in ((1.5, -0.5), (0.9, 0.3))], lambda i, k: luva, centros=[(0, 0, 0)] * 2, pontas=((0, -0.4, 0), None))
            casca(h, e, [volta((0, y, 0), 8, x, z, 2.6) for y, x, z in ((0.1, 0.9, 0.55), (1.0, 1.2, 0.6), (1.8, 1.12, 0.5))], lambda i, k: luva, centros=[(0, 1, 0)] * 3, pontas=(None, (0, 2.0, 0)))
            for x, y0, x1, alto in ((-0.8, 1.5, -0.92, 3.0), (-0.27, 1.6, -0.3, 3.45), (0.27, 1.6, 0.3, 3.55), (0.8, 1.5, 0.92, 3.2), (0.85, 0.5, 1.9, 1.8)):
                g = no_eixo(h, (x, y0, 0), (x1, alto, 0))
                comp = math.hypot(x1 - x, alto - y0)
                casca(g, e, [volta((0, y, 0), 5, 0.36, 0.42) for y in (0, comp * 0.78)], lambda i, k: luva, pontas=(None, (0, comp, 0)))
        else:
            rosca(q, e, 1.42, 0.8, pos=(0, 3.5, 0), seg=10, simples=True, granulado=3)


def mini():
    """O MINI DELEGADO, que as cinco peças montam: 2,6 studs, de guarda no salão da casa, com o braço direito pronto para a continência."""
    m = Malas.Peca("MiniDelegado", 2500, view=(-0.5, 0.2, -1.4))
    m.sharp = QUINA
    for label, (_, ponto) in JUNTAS_MINI.items():
        m.spin(label, ponto, EIXOS.get(label, (1, 0, 0)))
    corpo_mini(m)
    bracos_mini(m)
    cabeca_mini(m)
    bigodinho(Sub(m, (0, 15.4, -7.7), scale=(6.6,) * 3), "Bigode", mini=True)
    q = 1.5
    sirene(Sub(m, (0, 26 - 24 * q, 0.4 - 0.2 * q), scale=(q,) * 3), seg=8, leve=True)
    for g in m.groups.values():  # foi desenhado em décimos de stud
        if g["label"] != "Pivot":
            for v in g["bm"].verts:
                v.co *= 0.1
    return m


def build():
    return [delegado(), rosquinha(), buraco(), rachadura(), peca_sirene(), peca_distintivo(), peca_bigode(), peca_bateria(), peca_pezinho(), mini()]


if __name__ == "__main__":
    lp.run(build)
