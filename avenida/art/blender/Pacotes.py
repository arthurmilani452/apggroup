"""O pombo-correio e as doze embalagens dos presentes do dia. A origem de cada um é o chão, no meio; a frente para -Z. E é a esquerda DELE (-X), D a direita
(+X).

  PomboCorreio    o carteiro mais cansado da avenida: gordinho, de quepe torto e bolsa de couro. Desenhado em pé e de asas ABERTAS para os lados (as
                  contas do jogo dobram); a pálpebra, desenhada fechada

  rótulo          o que é                                        como mexe (graus; o sinal que o jogo usa)
  Corpo           tronco, pescoço e a alça da bolsa              sobe, desce, inclina
  Cabeca          cabeça, bico de cima, olhos ABERTOS e quepe    X positivo olha para cima; Y positivo olha para a esquerda dele
  Bico            o bico de baixo, desenhado fechado             abre em X NEGATIVO (até BICO_ABRE)
  OlhoE, OlhoD    as pálpebras, desenhadas FECHADAS              abrem em X POSITIVO (PALPEBRA, 64)
  AsaE, AsaD      o braço da asa, pivô no ombro                  bate em Z; dobrada: DOBRADA
  PontaE, PontaD  a mão da asa, pivô no pulso                    vai junto com a asa; dobra em Y
  Rabo            o leque de penas, pivô na raiz                 sobe em X negativo
  PeE, PeD        a perna e os dedos, pivô no quadril            X positivo leva o pé para a frente
  Solto           a bolsa com a carta, pivô onde a alça prende   balança

Rodar: python3 avenida/art/blender/build_all.py Pacotes"""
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

from Caes import BOCA, BRANCO, OURO, TINTA, VERMELHO, casco, deitada, em_pe, na_bola, olho, pele  # noqa: E402
from LojinhasKit import C  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from Malas import Peca, Q, estrela, gomos, ret, roda, shape_aneis, shape_beira, shape_figura, shape_leque, shape_pano, shape_piso, shape_retalho, voltas  # noqa: E402

BICO_ABRE, PALPEBRA = -34, 64
METAL = dict(material="Metal")
PAI = {"Corpo": None, "Bico": "Cabeca", "OlhoE": "Cabeca", "OlhoD": "Cabeca", "PontaE": "AsaE", "PontaD": "AsaD"}  # os outros vão com o Corpo
DOBRADA = {"AsaE": [("Y", 6), ("X", -23), ("Z", 68)], "AsaD": [("Y", -6), ("X", -23), ("Z", -68)], "PontaE": [("X", 16), ("Z", 7), ("Y", 84)],
           "PontaD": [("X", 16), ("Z", -7), ("Y", -84)]}  # a asa guardada, rente ao corpo
CONTINENCIA = {"AsaD": [("Y", 45), ("X", 18), ("Z", 19)], "PontaD": [("X", 26), ("Z", 49), ("Y", 101)]}  # a ponta da asa na aba do quepe

JUNTAS = {}  # modelo -> {rótulo: (ponto, eixo)}: o desenho preenche; o models.json grava igual (spin_axes)


class Bicho(Peca):
    """Um modelo com juntas: junta() marca o pivô (que vai para o models.json) antes de desenhar a peça."""

    def __init__(self, nome, limite, view):
        super().__init__(nome, limite, view=view)
        JUNTAS[nome] = {}

    def junta(self, rotulo, ponto, eixo=(1, 0, 0)):
        self.spin(rotulo, ponto, eixo)
        JUNTAS[self.name][rotulo] = (tuple(round(float(c), 4) for c in ponto), tuple(eixo))


def pose(nome, giros):
    """rótulo -> matriz: cada peça gira em volta do seu pivô e leva as filhas. giros: rótulo -> (eixo, graus), ou uma lista deles."""
    def total(rotulo):
        if rotulo is None:
            return Matrix.Identity(4)
        onde = Matrix.Translation(Vector(JUNTAS[nome][rotulo][0]))
        gira = giros.get(rotulo, ())
        m = Matrix.Identity(4)
        for eixo, graus in gira if isinstance(gira, list) else [gira] if gira else []:
            m = m @ Matrix.Rotation(math.radians(graus), 4, eixo)
        dono = PAI.get(rotulo, "Corpo" if "Corpo" in JUNTAS[nome] else None)
        return total(dono) @ onde @ m @ onde.inverted()
    return {rotulo: total(rotulo) for rotulo in JUNTAS[nome]}


# --------------------------------------------------------------------------------------------------------------------------------- o pombo

AZUL, AZUL2, CLARO, NOITE = C("7F97C6"), C("9DB3DC"), C("E3E9F6"), C("46568A")
VERDE, ROXO, LARANJA = C("2DB48C"), C("8B5BCB"), C("FF8B2B")
MARINHO, COURO, COURO2 = C("243873"), C("B56E3B"), C("80472A")


def pena(q, label, a, b, larg, gross, lado, cor, ponta=None, curva=0.0, n=6, cima=(0, 1, 0), raiz=False):
    """Uma pena gordinha de `a` até `b`: chata, mais larga perto do fim, a ponta redonda (de outra cor, se vier). curva: o quanto o meio sobe; raiz: com a
    ponta de dentro fechada."""
    a, b = Vector(a), Vector(b)
    t = (b - a).normalized()
    l0 = Vector(lado)
    l0 = (l0 - t * l0.dot(t)).normalized()
    f = t.cross(l0).normalized()
    if f.dot(Vector(cima)) < 0:
        f = -f
    aneis = []
    for u, w, g in ((0.0, 0.62, 1.0), (0.45, 1.0, 1.0), (0.82, 0.92, 0.8)):
        p = a.lerp(b, u) + f * curva * math.sin(math.pi * u)
        aneis.append([tuple(p + l0 * larg * w * math.sin(2 * math.pi * i / n) + f * gross * g * math.cos(2 * math.pi * i / n)) for i in range(n)])
    pele(q, label, aneis, lambda i, k: ponta if ponta and i == 1 else cor, pontas=(tuple(a) if raiz else None, tuple(b)))


def alca(q, label, cor, tree, centro, para, larg, n=17, folga=0.02):
    """Uma tira assentada em volta do corpo: a volta passa pelo plano que tem `centro` e as duas direções de `para`. Cada ponto sobe até o vão entre ele e o
    vizinho ficar `folga` acima da pele (o corpo é facetado: sem isso a tira some nas quinas)."""
    u, v = Vector(para[0]).normalized(), Vector(para[1])
    v = (v - u * v.dot(u)).normalized()
    w, c = u.cross(v), Vector(centro)

    def pele_em(ang, lado):
        d = u * math.cos(ang) + v * math.sin(ang)
        p, normal, _, _ = tree.ray_cast(c + w * lado + d * 3, -d)
        return p, normal
    lados = (-larg / 2, larg / 2)
    chao = [[pele_em(2 * math.pi * i / n, lado) for i in range(n)] for lado in lados]
    sobe = [folga] * n
    for _ in range(12):
        ponto = [[p + normal * sobe[i] for i, (p, normal) in enumerate(fila)] for fila in chao]
        for i in range(n):
            j = (i + 1) % n
            for t in (0.2, 0.4, 0.6, 0.8):
                for x in (0.0, 0.5, 1.0):
                    meio = ponto[0][i].lerp(ponto[0][j], t).lerp(ponto[1][i].lerp(ponto[1][j], t), x)
                    d = (meio - c).normalized()
                    p, _, _, _ = tree.ray_cast(meio + d * 2, -d)
                    falta = folga - (meio - p).dot(d)
                    if falta > 0.001:
                        sobe[i], sobe[j] = sobe[i] + falta * (1 - t) * 0.7, sobe[j] + falta * t * 0.7
    borda = [[tuple(p - normal * 0.03 + w * (0.012 if k else -0.012)) for p, normal in fila] for k, fila in enumerate(chao)]
    cima = [[tuple(p + normal * sobe[i]) for i, (p, normal) in enumerate(fila)] for fila in chao]
    miolo = [tuple(sum((Vector(p) for p in quatro), Vector()) / 4) for quatro in zip(*borda, *cima)]
    pele(q, label, [borda[0], cima[0], cima[1], borda[1], borda[0]], cor, centros=[miolo] * 5)


def encolhe(m, k):
    """O modelo inteiro (menos a Pivot) k vezes o tamanho do desenho, com as juntas."""
    for grupo in m.groups.values():
        if not grupo.get("exact"):
            bmesh.ops.transform(grupo["bm"], matrix=Matrix.Scale(k, 4), verts=grupo["bm"].verts)
    for rotulo, (ponto, eixo) in JUNTAS[m.name].items():
        ponto = tuple(round(c * k, 4) for c in ponto)
        m.spin_axes[rotulo]["point"], JUNTAS[m.name][rotulo] = list(ponto), (ponto, eixo)
    return m


def cansado(q, bola, corte, cai, lado, cor, ang=39, col=6):
    """A pálpebra a meio pau, PARADA: uma meia-lua que tampa o alto do olho, com a beirada escura. corte: a altura da beirada (graus acima do meio do olho);
    cai: quanto ela desce para o canto de fora (lado: -1 o olho E, 1 o D). O olho aberto guarda a pálpebra que pisca por trás dela."""
    c, h, d = bola
    lon, lat = math.degrees(math.asin(d.x)), math.degrees(math.atan2(d.y, -d.z))

    def fila(v, fora):
        larg = math.sqrt(ang * ang - v * v)
        out = []
        for j in range(col + 1):
            u = 2 * j / col - 1
            some = max(0.0, (ang - v) / (ang - corte))  # a beirada inclina; o alto não
            out.append(na_bola(c, h, lon + larg * u, lat + v - cai * u * lado * some, fora if 0 < j < col else fora - 0.045))
        return out
    beira = [fila(corte, -0.01), fila(corte - 5, 0.052), fila(corte - 0.5, 0.07)]
    q.aberta("Cabeca", TINTA, shape_retalho, frente=beira, para=(0, 0.3, -1))
    q.aberta("Cabeca", cor, shape_retalho, frente=[beira[2], fila((corte + ang) / 2, 0.074), fila(ang * 0.93, 0.045)], para=(0, 0.3, -1))


def pombo():
    """O pombo-correio: peito de quem come milho na praça, quepe herdado do avô e a pálpebra a meio pau de quem já entregou mil caixas hoje."""
    nome = "PomboCorreio"
    m = Bicho(nome, 3000, view=(-0.75, 0.3, -1.4))
    q = Q(m)
    n = 14
    m.junta("Corpo", (0, 0.95, 0.0))

    def penugem(anel, sobe, desce):
        # a beirada em bicos de pena: um ponto para cima, um para baixo
        return [(x, y + (sobe if i % 2 == 0 else -desce), z) for i, (x, y, z) in enumerate(anel)]
    corpo = [em_pe(1.08, 0.9, 0.24, 0.17, 0.2), em_pe(1.0, 0.68, 0.54, 0.38, 0.44), em_pe(0.92, 0.3, 0.77, 0.5, 0.61), em_pe(0.9, -0.08, 0.84, 0.54, 0.67, 6), em_pe(0.98, -0.42, 0.79, 0.5, 0.62, 24),
             penugem(em_pe(1.14, -0.58, 0.68, 0.47, 0.54, 48), 0.05, 0.05), penugem(em_pe(1.35, -0.61, 0.57, 0.45, 0.46, 72), 0.05, 0.05), em_pe(1.58, -0.6, 0.48, 0.42, 0.41, 90)]

    def plumagem(i, k):
        if i >= 5:
            return ROXO if i == 5 else VERDE
        largo = (0, 1, 3, 4, 4)[i]
        return CLARO if min(k, n - 1 - k) < largo else AZUL
    pele(q, "Corpo", corpo, plumagem, pontas=((0, 1.09, 0.98), None))
    tronco = casco(m, "Corpo")

    # a bolsa: a alça cruza o peito, do ombro direito até a esquerda da barriga
    alca(q, "Corpo", COURO2, tronco, (0.0, 1.2, -0.46), ((0.8, 0.44, 0.0), (0.0, -0.36, -1.0)), 0.14)
    onde, vira = Vector((-0.68, 0.98, -0.52)), 46
    m.junta("Solto", tuple(onde))
    b = Q(q, tuple(onde), (6, vira, 0), label="Solto")
    caixa = lambda w, d, y, z=0.0, r=0.07: [(x, y, zz + z) for x, zz in lp.rounded_outline([(-w, -d), (w, -d), (w, d), (-w, d)], r, 1)]
    pele(b, "Solto", [caixa(0.27, 0.1, -0.52), caixa(0.33, 0.16, -0.45), caixa(0.32, 0.16, -0.12), caixa(0.29, 0.13, -0.03)], COURO, pontas=((0, -0.54, 0), (0, -0.02, 0)))
    # a aba com o botão e a carta de lacre vermelho, que não cabe direito
    aba = [[(x * w, y, z) for x in (-1, -0.5, 0.5, 1)] for y, w, z in ((0.0, 0.3, 0.02), (-0.015, 0.335, -0.15), (-0.15, 0.335, -0.19), (-0.28, 0.22, -0.185))]
    b.aberta("Solto", COURO2, shape_pano, frente=aba, grossura=0.04, para=(0, 0.4, -1))
    b.box("Solto", COURO, (0.12, 0.11, 0.06), (0, -0.27, -0.2), bevel=0.028)
    carta = Q(b, (0.06, 0.17, -0.02), (-10, 0, -14))
    carta.box("Solto", BRANCO, (0.46, 0.38, 0.04), (0, 0, 0), bevel=0.014)
    carta.dome("Solto", VERMELHO, 0.07, 0.035, pos=(0, 0.05, -0.018), rot=(-90, 0, 0), segments=8, rings=1)

    # o rabo: um leque de penas de ponta escura
    m.junta("Rabo", (0, 1.1, 0.8))
    for g in (-42, -21, 0, 21, 42):
        a = math.radians(g)
        d = Vector((math.sin(a), 0.3 - abs(g) * 0.0035, math.cos(a)))
        raiz = Vector((0.12 * math.sin(a), 1.08 + (0.0 if g else 0.03), 0.62))
        pena(q, "Rabo", raiz, raiz + d * (0.98 - abs(g) * 0.003), 0.18, 0.05, (math.cos(a), 0, -math.sin(a)), AZUL, NOITE)

    # as pernas curtas e os dedos que seguram a corda
    for s, lado in ((-1, "E"), (1, "D")):
        x = s * 0.29
        m.junta("Pe" + lado, (x, 0.42, 0.02))
        p = Q(q, label="Pe" + lado)
        p.limb("", LARANJA, (x, 0.42, 0.02), (x, 0.09, 0.0), 0.08, 0.072, segments=7, rings=1)
        for ang, comp in ((0, 0.37), (34, 0.33), (-34, 0.33), (180, 0.21)):
            a = math.radians(ang)
            d = Vector((math.sin(a), 0, -math.cos(a)))
            p.limb("", LARANJA, (x + d.x * 0.03, 0.075, d.z * 0.03), (x + d.x * comp, 0.052, d.z * comp), 0.073, 0.052, segments=6, rings=1)

    # as asas abertas: o braço gordinho com as penas de trás; a mão é um leque de quatro dedos
    for s, lado in ((-1, "E"), (1, "D")):
        ombro, pulso = (s * 0.62, 1.3, -0.24), (s * 1.3, 1.36, -0.2)
        m.junta("Asa" + lado, ombro, (0, 0, 1))
        for k, (x, z, w) in enumerate(((0.76, 0.5, 0.15), (1.0, 0.54, 0.155), (1.24, 0.5, 0.15))):
            pena(q, "Asa" + lado, (s * (x - 0.02), 1.3, -0.05), (s * (x + 0.05 * k), 1.27, z), w, 0.045, (1, 0, 0), NOITE)
        linha = [(s * 0.5, 1.27, -0.14), (s * 0.7, 1.32, -0.13), (s * 1.0, 1.37, -0.11), (s * 1.26, 1.37, -0.12), (s * 1.42, 1.36, -0.15)]
        aneis = []
        for (x, y, z), larg, gross in zip(linha, (0.2, 0.31, 0.33, 0.28, 0.16), (0.11, 0.125, 0.11, 0.09, 0.06)):
            aneis.append([(x, y + gross * math.cos(2 * math.pi * i / 10), z + larg * math.sin(2 * math.pi * i / 10)) for i in range(10)])
        pele(q, "Asa" + lado, aneis, AZUL, pontas=(None, (s * 1.47, 1.355, -0.16)))
        m.junta("Ponta" + lado, pulso, (0, 1, 0))
        for g, comp, w in ((58, 0.62, 0.12), (36, 0.76, 0.125), (15, 0.84, 0.125), (-5, 0.82, 0.12)):
            a = math.radians(g)
            d = Vector((s * math.cos(a), 0.0, math.sin(a)))
            pena(q, "Ponta" + lado, Vector(pulso) - d * 0.05 + Vector((0, 0.002 * g, 0)), Vector(pulso) + d * comp + Vector((0, 0.002 * g - 0.03, 0)), w, 0.05, (-d.z, 0, d.x), AZUL2, NOITE, raiz=True)

    # ---- a cabeça, redonda e maior que o juízo, com o quepe empurrado para trás
    m.junta("Cabeca", (0, 1.58, -0.56))
    cz = -0.62
    cranio = [(1.52, 0.42, 0.4, 0.4), (1.67, 0.56, 0.53, 0.52), (1.88, 0.635, 0.6, 0.585), (2.08, 0.63, 0.595, 0.585), (2.27, 0.55, 0.52, 0.52), (2.43, 0.36, 0.34, 0.35)]
    pele(q, "Cabeca", [deitada(y, a, f, bb, z=cz, n=n) for y, a, f, bb in cranio], AZUL, pontas=((0, 1.46, cz), (0, 2.49, cz)))
    cara = casco(m, "Cabeca")
    # o bico: gordo e curvo, com o risco da boca no canto e a cera branca em cima
    by = 1.79
    bico = [em_pe(by + e, z, a, cima, 0.035, n=10, eb=4.5) for z, a, cima, e in ((-1.05, 0.25, 0.19, 0.0), (-1.22, 0.235, 0.17, 0.0), (-1.39, 0.18, 0.135, -0.012), (-1.52, 0.1, 0.085, -0.045))]
    pele(q, "Cabeca", bico, LARANJA, pontas=(None, (0, by - 0.095, -1.58)))
    for s in (-1, 1):
        q.sphere("Cabeca", BRANCO, 1.0, pos=(s * 0.08, 1.955, -1.2), rot=(16, s * 24, s * -18), scale=(0.108, 0.08, 0.13), segments=8, rings=5)
    m.junta("Bico", (0, 1.77, -1.03))
    queixo = [em_pe(1.765, z, a, 0.012, fundo, n=10, e=4.0) for z, a, fundo in ((-1.0, 0.215, 0.1), (-1.2, 0.205, 0.105), (-1.36, 0.155, 0.088), (-1.46, 0.09, 0.06))]
    pele(q, "Bico", queixo, lambda i, k: BOCA if 3 <= k <= 6 and i < 2 else LARANJA, pontas=(None, (0, 1.74, -1.5)))
    # os olhos de quem acordou às quatro da manhã
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        bola = olho(q, m, label, "Cabeca", cara, s * 0.31, 2.02, 0.225, 0.25, AZUL, LARANJA, olhar=(-s * 5, -2),
                    leve=True, linha=(5, -5), seg=13, menina=0.64, pupila=0.62, brilho=((-0.36, -0.12, 0.27), (0.36, -0.52, 0.15)))
        cansado(q, bola, 7, 7, s, AZUL2)
    # duas penas que o quepe não segura
    for g, y in ((-24, 2.2), (16, 2.27)):
        a = math.radians(g)
        pena(q, "Cabeca", (0.4 * math.sin(a), y, cz + 0.4), (0.78 * math.sin(a), y + 0.16, cz + 0.76), 0.085, 0.035, (math.cos(a), 0, -math.sin(a)), AZUL, n=4)

    quepe(Q(q, (0.02, 2.25, cz + 0.04), (8, 0, -8), label="Cabeca"))
    return encolhe(m, 0.8)


def quepe(q):
    """O quepe do carteiro, no quadro da cabeça: a cinta, o friso de ouro, a copa mais alta na frente, a aba curta e o distintivo, liso."""
    n = 14
    volta = lambda y, a, f, b, sobe=0.0: [(x, yy - sobe * z, z) for x, yy, z in deitada(y, a, f, b, n=n)]
    pele(q, "", [volta(-0.05, 0.6, 0.59, 0.56), volta(0.08, 0.615, 0.605, 0.575), volta(0.13, 0.62, 0.61, 0.58),
                 volta(0.3, 0.755, 0.69, 0.69, 0.12), volta(0.38, 0.735, 0.67, 0.68, 0.12), volta(0.43, 0.45, 0.4, 0.42, 0.1)],
         lambda i, k: ("", OURO, "Metal") if i == 1 else MARINHO, pontas=((0, 0.0, 0), (0, 0.43, 0.02)))
    # a aba: uma meia-lua curta, de verniz
    fora, dentro = [], []
    for i in range(9):
        a = math.radians(-70 + 140 * i / 8)
        k = 0.24 * math.cos(math.radians(-90 + 180 * i / 8)) ** 0.7 if 0 < i < 8 else 0.0
        dentro.append((0.57 * math.sin(a), -0.56 * math.cos(a)))
        fora.append(((0.605 + k) * math.sin(a), -(0.595 + k) * math.cos(a)))
    q.prism("", TINTA, fora + dentro[::-1], 0.05, pos=(0, 0.01, 0.0), rot=(-9, 0, 0), plane="XZ")
    escudo = [(-0.12, 0.09), (0, 0.13), (0.12, 0.09), (0.115, -0.03), (0, -0.14), (-0.115, -0.03)]
    q.prism("", OURO, escudo, 0.09, pos=(0, 0.26, -0.68), rot=(-19, 0, 0), plane="XY", bevel=0.025, material="Metal")


# --------------------------------------------------------------------------------------------------------------------- as doze embalagens

DADOS = {}  # embalagem -> o que o jogo precisa saber: Hook, Mouth, Box e como abre (Open, Open2 ou Fly com Rest, onde a tampa cai)
BARBANTE, CREME, VIDRO = C("EBCF8E"), C("FFE9BF"), dict(material="Glass")
DESENHO = 2150  # como desenhada; o que vale para o jogo (até 2.000) é o que sobra depois que as faces escondidas saem: tests/test_pacotes.py


class Pacote(Bicho):
    """Uma embalagem: Corpo, Tampa (o que abre), Corda (o barbante com o laço em que o pombo segura) e Dentro (a piada, escondida até abrir)."""

    def __init__(self, nome, caixa, gancho, boca, tampa, abre=None, voa=None, dentro=(0, 0.1, 0), tampa2=None, abre2=None, view=(-0.62, 0.55, -1.4)):
        super().__init__(nome, DESENHO, view)
        self.junta("Corpo", (0, 0, 0))
        self.junta("Tampa", tampa, abre[:3] if abre else (0, 1, 0))
        if tampa2:
            self.junta("Tampa2", tampa2, abre2[:3])
        self.junta("Corda", gancho, (0, 1, 0))
        self.junta("Dentro", dentro, (0, 1, 0))
        DADOS[nome] = dict(Box=caixa, Hook=gancho, Mouth=boca, Open=abre, Open2=abre2, Rest=voa)


def aberto(m):
    """As matrizes da embalagem aberta: a tampa na dobradiça ou, na que voa, caída onde ela para."""
    d, out = DADOS[m.name], {}
    for rotulo, abre in (("Tampa", d["Open"]), ("Tampa2", d["Open2"])):
        if abre:
            onde = Matrix.Translation(Vector(JUNTAS[m.name][rotulo][0]))
            out[rotulo] = onde @ Matrix.Rotation(math.radians(abre[3]), 4, Vector(abre[:3])) @ onde.inverted()
    if d["Rest"]:
        x, y, z, *giro = d["Rest"]
        out["Tampa"] = Matrix.Translation((x, y, z)) @ lp.place((0, 0, 0), tuple(giro)) @ Matrix.Translation(-Vector(JUNTAS[m.name]["Tampa"][0]))
    return out


def quina(w, d, y, r=0.1, n=3, x=0.0, z=0.0):
    """Uma volta deitada de cantos redondos (largura, fundo, altura)."""
    return [(x + a, y, z + b) for a, b in lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], max(r, 0.012), n)]


def fofa(linhas, r, baixo=0.1, cima=0.0, n=3, k=3):
    """As voltas de uma caixa fofa por linhas (altura, largura, fundo) da base ao alto: os cantos de raio r e as beiradas arredondadas de baixo e de cima."""
    (y0, w0, d0), (y1, w1, d1) = linhas[0], linhas[-1]
    out = []
    for i in range(k if baixo else 0):
        a = math.pi / 2 * i / k
        e = baixo * (1 - math.sin(a))
        out.append(quina(w0 - 2 * e, d0 - 2 * e, y0 + baixo * (1 - math.cos(a)), r - e * 0.8, n))
    out.append(quina(w0, d0, y0 + baixo, r, n))
    out += [quina(w, d, y, r, n) for y, w, d in linhas[1:-1]]
    out.append(quina(w1, d1, y1 - cima, r, n))
    for i in range(1, k + 1 if cima else 0):
        a = math.pi / 2 * i / k
        e = cima * (1 - math.cos(a))
        out.append(quina(w1 - 2 * e, d1 - 2 * e, y1 - cima * (1 - math.sin(a)), r - e * 0.8, n))
    return out


def meio_de(volta):
    return sum((Vector(p) for p in volta), Vector()) / len(volta)


def menor(volta, quanto, y=None):
    """A mesma volta, `quanto` para dentro (e na altura y)."""
    c = meio_de(volta)
    a, b = max(abs(p[0] - c.x) for p in volta), max(abs(p[2] - c.z) for p in volta)
    return [(c.x + (p[0] - c.x) * (1 - quanto / a), p[1] if y is None else y, c.z + (p[2] - c.z) * (1 - quanto / b)) for p in volta]


def boca_oca(q, label, boca, chao, beira, forro, parede=0.08, cima=True, material="", leve=False):
    """A boca de uma caixa: a beirada roliça em volta de `boca` e o forro até a altura `chao` (cima=False: a tampa, de boca para baixo). leve: beirada chata."""
    s, y = 1 if cima else -1, meio_de(boca).y
    aneis = [boca, menor(boca, parede)] if leve else [boca, menor(boca, parede * 0.2, y + s * parede * 0.38), menor(boca, parede * 0.8, y + s * parede * 0.38)]
    pele(q, label, aneis, beira, material=material, centros=[(0, y - s * 9, 0)] * len(aneis))
    q.aberta(label, forro, shape_aneis, aneis=[aneis[-1], menor(boca, parede * 1.6, chao)], tampa1=True, dentro=True)


def redonda(r, y, n=28, x=0.0, z=0.0):
    return [(x + r * math.sin(2 * math.pi * (i + 0.5) / n), y, z - r * math.cos(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


def amarra(q, alturas, topo, laco=0.6, cor=BARBANTE, r=0.058, lados="xz", rotulos=("Corpo", "Tampa"), meio=(0.0, 0.0), larg=(0.5, 0.95), n=6, tras=False):
    """O barbante assentado na embalagem já desenhada: uma volta de lado a lado, outra de frente a costas, o nó e o laço em cima. alturas: onde ele encosta ao
    descer pelas paredes (de cima para baixo); topo: a altura do nó; larg: em que partes do tampo ele encosta."""
    tree, (cx, cz), f = casco(q.m, *rotulos), meio, r * 0.6
    fio = Vector((0.0013, 0, 0.0017))  # o raio nunca passa bem na emenda de duas faces
    for eixo in lados:
        u = Vector((1, 0, 0)) if eixo == "x" else Vector((0, 0, 1))
        metades = []
        for s in (-1, 1):
            desce = []
            for y in alturas:
                p, _, _, _ = tree.ray_cast(Vector((cx, y, cz)) + u * s * 5 + fio, -u * s)
                desce.append(p + u * s * f)
            longe = max(abs((p - Vector((cx, 0, cz))).dot(u)) for p in desce[:2]) - f
            deita = []
            for k in larg:
                p, _, _, _ = tree.ray_cast(Vector((cx, 9, cz)) + u * s * longe * k + fio, Vector((0, -1, 0)))
                deita.append(p + Vector((0, f, 0)))
            metades.append(deita + desce)
        pts = metades[0][::-1] + [Vector((cx, topo, cz))] + metades[1]
        q.aberta("Corda", cor, shape_aneis, aneis=voltas([tuple(p) for p in pts], [r] * len(pts), n), tampa0=True, tampa1=True)
    laco_(q, (cx, topo, cz), laco, cor, r, n, tras=tras)


def laco_(q, em, alto=0.6, cor=BARBANTE, r=0.058, lados=6, pontas=True, tras=False):
    """O nó gordinho e o laço em pé, por onde o pombo segura. tras: as pontas soltas caem para trás."""
    n, pts = Q(q, em), []
    for i in range(16):  # uma gota redonda
        a = math.pi * 2 * i / 15
        x = 0.36 * alto * math.sin(a) * math.sin(a / 2) ** 0.7
        pts.append((x, 0.05 + alto * (1 - math.cos(a)) / 2, 0))
    n.aberta("Corda", cor, shape_aneis, aneis=voltas(pts, [r] * 16, lados))
    n.sphere("Corda", cor, r * 2.7, pos=(0, 0.045, 0), scale=(1.12, 0.86, 1.0), segments=9, rings=5)
    z = 1 if tras else -1
    for s in (-1, 1) if pontas else ():  # as duas pontas soltas
        n.aberta("Corda", cor, shape_aneis, aneis=voltas([(s * 0.08, 0.08, z * 0.05), (s * 0.24, 0.12, z * 0.13), (s * 0.38, 0.0, z * 0.22)], [r, r, r * 1.2], 5), tampa1=True)


def desenho(q, label, cor, pontos, em=(0, 0, 0), giro=(0, 0, 0), fora=0.014):
    """Uma figura chata colada numa parede: pontos (x, y) vistos de frente; `em` é o ponto da parede e `giro` a vira (0: olha para -Z)."""
    q.aberta(label, cor, shape_figura, pos=em, rot=giro, pontos=pontos, alto=fora, beira=False)


def cola(q, label, cor, tree, pontos, meio=None, fora=0.02, material="", simples=False):
    """Uma figura (x, y) que veste a superfície vista da frente: cada ponto encosta nela, `fora` para a frente. Fecha num leque pelo meio."""
    def poe(x, y):
        p, normal, _, _ = tree.ray_cast(Vector((x, y, -9)), Vector((0, 0, 1)))
        return tuple(p + (normal if normal.z < 0 else -normal) * fora)
    m = meio or (sum(x for x, _ in pontos) / len(pontos), sum(y for _, y in pontos) / len(pontos))
    if simples:
        q.aberta(label, cor, shape_leque, pontos=[poe(*p) for p in pontos], meio=poe(*m), material=material)
        return
    anel = [(m[0] + (x - m[0]) * 0.55, m[1] + (y - m[1]) * 0.55) for x, y in pontos]
    q.aberta(label, cor, shape_retalho, frente=[[poe(*p) for p in pontos + pontos[:1]], [poe(*p) for p in anel + anel[:1]]], para=(0, 0, -1), material=material)
    q.aberta(label, cor, shape_leque, pontos=[poe(*p) for p in anel], meio=poe(*m), material=material)


def gota(x, y, comp, larg, giro=0.0, n=10):
    """O contorno de uma folha gorda (grão de trigo, pétala, brilho): comprida em Y, de ponta redonda."""
    g, out = math.radians(giro), []
    for i in range(n):
        a = 2 * math.pi * i / n
        u, v = larg * math.sin(a) * (1 - 0.22 * math.cos(a)), comp * math.cos(a)
        out.append((x + u * math.cos(g) - v * math.sin(g), y + u * math.sin(g) + v * math.cos(g)))
    return out


def fecha(q, label, cor, folha, desce, lados):
    """A espessura de uma aba de duas folhas: a de cima (filas de pontos) e a de baixo, `desce` ao lado. lados: quais beiradas e para onde cada uma olha:
    "0" e "1", a primeira e a última fila; "e" e "d", o primeiro e o último ponto de cada fila."""
    beiras = {"0": folha[0], "1": folha[-1], "e": [f[0] for f in folha], "d": [f[-1] for f in folha]}
    for lado, para in lados.items():
        q.aberta(label, cor, shape_retalho, frente=[beiras[lado], [tuple(Vector(p) + Vector(desce)) for p in beiras[lado]]], para=para)


def pao(q, label, em, giro, comp=0.42, r=0.21):
    """Um pão francês: a bisnaga gorda com a pestana aberta em cima."""
    b = Q(q, em, giro)
    b.sphere(label, C("DD8F35"), 1.0, scale=(comp, r, r * 0.98), segments=11, rings=7)
    linha = lambda v, f: [(comp * u, (r + f) * math.sqrt(1 - (u * 0.99) ** 2) * math.cos(v), (r + f) * math.sqrt(1 - (u * 0.99) ** 2) * math.sin(v)) for u in (-0.78, -0.5, -0.17, 0.17, 0.5, 0.78)]
    b.aberta(label, C("FFDF9E"), shape_retalho, frente=[linha(math.radians(g), f) for g, f in ((-30, 0.006), (-4, 0.03), (22, 0.006))], para=(0, 1, 0))


def pac_pao():
    """1. O saco de pão da padaria: papel pardo fofo, boca em dentinhos dobrada para a frente, a mancha de gordura e um pão que não coube."""
    m = Pacote("PacPao", (1.8, 2.2, 1.3), (0, 2.6, 0.02), (0, 1.8, 0), (0, 1.8, 0.4), abre=(1, 0, 0, 122), dentro=(0, 1.2, 0))
    q = Q(m)
    papel, escuro, claro, tinta, gordura = C("E0A35A"), C("9C632F"), C("F0C084"), C("B23A2A"), C("C1853E")
    n = 28

    def volta(y, w, d, amassa, dente=0.0):
        # uma volta de papel: cantos redondos, a prega funda dos lados e o amassado macio
        fora_ = lp.rounded_outline([(-w, -d), (w, -d), (w, d), (-w, d)], 0.3 * d / 0.5, 5)
        pts = [Vector((x, 0, z)) for x, z in fora_]
        comp = [0.0]
        for p, r in zip(pts, pts[1:] + pts[:1]):
            comp.append(comp[-1] + (r - p).length)
        out = []
        for i in range(n):
            alvo = comp[-1] * ((i / n + 0.0) % 1)
            k = max(j for j in range(len(pts)) if comp[j] <= alvo + 1e-9)
            p = pts[k].lerp(pts[(k + 1) % len(pts)], (alvo - comp[k]) / max(comp[k + 1] - comp[k], 1e-6))
            s = i / n * 2 * math.pi
            onda = 0.5 * math.sin(3 * s + 2.6 * y + 0.7) + 0.34 * math.sin(5 * s - 4.1 * y + 2.0) + 0.3 * math.sin(2 * s + 6.0 * y)
            prega = 0.09 * math.exp(-((p.z / d) / 0.3) ** 2) if abs(p.x) > w * 0.8 else 0.0
            f = 1 + (amassa * onda) / max(p.length, 0.2)
            out.append((p.x * f - math.copysign(prega, p.x), y + 0.35 * amassa * onda + (dente if i % 2 else -dente), p.z * f))
        return out
    corpo = [volta(0.0, 0.56, 0.32, 0.0), volta(0.045, 0.7, 0.45, 0.0), volta(0.17, 0.79, 0.53, 0.015), volta(0.5, 0.87, 0.6, 0.05), volta(0.86, 0.87, 0.6, 0.055), volta(1.2, 0.8, 0.53, 0.05),
             volta(1.5, 0.73, 0.44, 0.035), volta(1.82, 0.77, 0.43, 0.02, 0.05)]
    pele(q, "Corpo", corpo, papel, pontas=((0, 0, 0), None))
    dentro = [corpo[-1], menor(corpo[-1], 0.06, 1.6), menor(corpo[-1], 0.16, 1.1)]
    q.aberta("Corpo", escuro, shape_aneis, aneis=dentro, tampa1=True, dentro=True)
    # a gordura que passou do papel e o raminho de trigo carimbado
    tree = casco(m, "Corpo")
    cola(q, "Corpo", gordura, tree, [(0.4 + 0.27 * (1 + 0.13 * math.sin(3 * a + 1)) * math.cos(a), 0.5 + 0.25 * (1 + 0.13 * math.sin(2 * a)) * math.sin(a))
                                     for a in (2 * math.pi * i / 16 for i in range(16))])
    cola(q, "Corpo", gordura, tree, [(0.06 + 0.1 * x, 0.27 + 0.1 * y) for x, y in roda(1, 10)])
    haste = [(-0.5, 0.36), (-0.44, 0.6), (-0.36, 0.84), (-0.27, 1.02)]
    poe = lambda x, y, f=0.024: tuple(tree.ray_cast(Vector((x, y, -9)), Vector((0, 0, 1)))[0] + Vector((0, 0, -f)))
    q.aberta("Corpo", tinta, shape_retalho, frente=[[poe(x - 0.026, y) for x, y in haste], [poe(x + 0.026, y) for x, y in haste]], para=(0, 0, -1))
    for x, y, g in ((-0.21, 1.2, -18), (-0.4, 1.08, 38), (-0.08, 1.0, -70), (-0.49, 0.88, 36), (-0.18, 0.8, -68), (-0.57, 0.68, 34), (-0.28, 0.6, -66)):
        cola(q, "Corpo", tinta, tree, gota(x, y, 0.135, 0.07, g, 8), fora=0.03, simples=True)
    # a boca dobrada para a frente, de beirada em dentes: ela fica em pé quando abre
    larg = [-0.72 + 0.94 * i / 10 for i in range(11)]
    perfil = [(1.84, 0.4), (1.93, 0.2), (1.95, -0.12), (1.89, -0.44), (1.77, -0.58), (1.59, -0.62), (1.4, -0.64)]
    frente_ = [[(x * (0.86 if i == 0 else 0.97 if i == 1 else 1), y + 0.018 * math.sin(7 * x + 9 * z) + ((0.05 if k % 2 else -0.05) if i == len(perfil) - 1 else 0), z) for k, x in enumerate(larg)]
               for i, (y, z) in enumerate(perfil)]
    q.aberta("Tampa", claro, shape_retalho, frente=frente_, para=(0, 1, -1))
    q.aberta("Tampa", escuro, shape_retalho, frente=[[(x, y - 0.022, z + 0.026) for x, y, z in f] for f in frente_], para=(0, -1, 1))
    fecha(q, "Tampa", claro, frente_, (0, -0.022, 0.026), {"1": (0, -1, -1), "e": (-1, 0, 0), "d": (1, 0, 0)})
    # os pães: um escapando pelo canto, dois lá dentro
    pao(q, "Corpo", (0.46, 1.93, -0.04), (12, 62, 50), 0.54, 0.26)
    pao(q, "Dentro", (-0.34, 1.72, -0.06), (0, 20, 74), 0.46, 0.24)
    pao(q, "Dentro", (0.06, 1.6, 0.12), (0, -10, 100), 0.44, 0.23)
    amarra(q, (1.6, 1.24, 0.8, 0.4, 0.06), 2.04, lados="z", larg=(0.86,))
    return m


def fumaca(q, label, em, alto, gira, cor, r=0.1, n=11, larg=0.15):
    """Uma ondinha de cheiro: sobe num S gordo, fina nas duas pontas. Meio transparente (a cena cuida disso: material Glass)."""
    pts = [(gira * larg * math.sin(2 * math.pi * 1.15 * i / (n - 1)), alto * i / (n - 1), 0.0) for i in range(n)]
    raios = [r * (0.16 + 0.84 * math.sin(math.pi * (0.06 + 0.88 * i / (n - 1))) ** 0.75) for i in range(n)]
    q.aberta(label, cor, shape_aneis, pos=em, aneis=voltas(pts, raios, 7), tampa0=True, tampa1=True, **VIDRO)


def pac_sapato():
    """2. A caixa de sapato: larga e baixa, com o tênis desenhado. Dentro, o chinelo velho remendado com prego e três voltinhas de chulé."""
    m = Pacote("PacSapato", (2.45, 1.05, 1.6), (0, 1.62, 0), (0, 1.0, 0), (0, 1.0, 0), voa=(0.95, 0.62, 1.12, -72, 14, 4), dentro=(0, 0.1, 0))
    q = Q(m)
    azul, azul2, laranja, laranja2 = C("12A79E"), C("0C6A6C"), C("FF7A2F"), C("D9541A")
    voltas_ = fofa([(0.0, 2.12, 1.3), (0.5, 2.2, 1.38), (0.88, 2.2, 1.38)], 0.16, 0.09)
    pele(q, "Corpo", voltas_, azul, pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", voltas_[-1], 0.3, CREME, azul2)
    # o tênis da frente: o cano, a sola, a listra e os cadarços
    tenis = [(-0.6, 0.36), (-0.62, 0.5), (-0.58, 0.68), (-0.5, 0.73), (-0.36, 0.7), (-0.26, 0.76), (-0.14, 0.74), (0.0, 0.64), (0.18, 0.56), (0.4, 0.51), (0.56, 0.43), (0.58, 0.34)]
    f = Q(q, (0, 0, -0.692))
    desenho(f, "Corpo", CREME, tenis)
    desenho(f, "Corpo", laranja, lp.rounded_outline([(-0.66, 0.22), (0.64, 0.22), (0.66, 0.36), (-0.66, 0.36)], 0.06, 3), fora=0.022)
    desenho(f, "Corpo", laranja, [(-0.46, 0.38), (-0.32, 0.38), (-0.12, 0.6), (-0.24, 0.62)], fora=0.022)
    for x in (0.0, 0.12, 0.24):
        desenho(f, "Corpo", azul2, lp.rounded_outline([(x - 0.03, 0.42), (x + 0.02, 0.42), (x + 0.07, 0.58 - x * 0.2), (x + 0.02, 0.6 - x * 0.2)], 0.02, 1), fora=0.022)
    # a tampa funda e fofa, assentada um tico torta, com as duas faixas
    t = Q(q, (0, 0, 0), (0, 1.5, 0))
    tampa = fofa([(0.68, 2.36, 1.54), (1.02, 2.34, 1.52)], 0.2, 0.0, 0.1)
    pele(t, "Tampa", tampa, laranja, pontas=(None, (0, 1.02, 0)))
    boca_oca(t, "Tampa", tampa[0], 0.93, C("FFB36E"), laranja2, cima=False)
    for x in (-0.66, 0.66):
        faixa = [(1.028, -0.6), (1.028, 0.0), (1.028, 0.6)]
        t.aberta("Tampa", CREME, shape_retalho, frente=[[(x - 0.13, y, z) for y, z in faixa], [(x + 0.13, y, z) for y, z in faixa]], para=(0, 1, 0))
        for z in (-1, 1):
            t.aberta("Tampa", CREME, shape_piso, pontos=[(x + 0.13 * math.cos(math.pi * i / 6), 1.028, z * (0.6 + 0.05 * math.sin(math.pi * i / 6))) for i in range(7)])
    # o papel de seda, o chinelo em pé e o chulé
    seda = [[(1.0 * u, 0.56 + 0.09 * math.sin(4 * u + 3 * v) + 0.07 * math.sin(7 * u - 5 * v + 1), 0.6 * v) for u in (i / 4 - 1 for i in range(9))] for v in (-1, -0.4, 0.3, 1)]
    q.aberta("Dentro", CREME, shape_retalho, frente=seda, para=(0, 1, 0))
    c = Q(Q(q, (0.3, 1.14, 0.12), (-64, 0, -8)), (0, 0, 0), (0, 66, 0))
    perfil = [(-0.82, 0.13), (-0.66, 0.205), (-0.4, 0.215), (-0.1, 0.19), (0.2, 0.215), (0.45, 0.265), (0.66, 0.24), (0.8, 0.13)]
    sola = [(x, -w) for x, w in perfil] + [(0.86, 0.0)] + [(x, w * 0.94) for x, w in perfil[::-1]] + [(-0.88, 0.0)]
    tira, solado = C("2F62C9"), C("F7C53A")
    camadas = [(-0.07, 0.95), (-0.045, 1.0), (0.0, 1.0), (0.05, 1.0), (0.075, 0.95)]
    pele(c, "Dentro", [[(x * k, y, z * k) for x, z in sola] for y, k in camadas], lambda i, k: tira if i < 2 else solado, pontas=((0, -0.07, 0), (0, 0.078, 0)))
    for s in (-1, 1):
        linha, rs = curve([(0.5, 0.07, -0.01), (0.36, 0.2, s * 0.07), (0.1, 0.23, s * 0.18), (-0.16, 0.05, s * 0.215)], [0.055, 0.065, 0.065, 0.05], 2)
        c.aberta("Dentro", tira, shape_aneis, aneis=voltas(linha, rs, 6))
    c.dome("Dentro", C("9AA3B5"), 0.085, 0.05, pos=(0.5, 0.115, -0.01), segments=9, rings=2, **METAL)  # o prego que segura a tira
    fedor = C("A6E34B")
    fumaca(q, "Dentro", (-0.74, 0.86, -0.12), 1.0, 1, fedor, 0.115)
    fumaca(q, "Dentro", (-0.28, 1.0, 0.1), 1.25, 1, fedor, 0.13)
    fumaca(q, "Dentro", (0.92, 0.9, -0.05), 0.9, 1, fedor, 0.105)
    amarra(q, (0.92, 0.72, 0.1), 1.1, lados="x")
    return m


def carretel(q, em, giro, linha, r=0.19, alto=0.4, seg=9):
    """O carretel de linha: as duas rodelas de madeira e a linha gordinha no meio."""
    c, pau = Q(q, em, giro), C("EDBE80")
    volta = lambda raio, y: [(raio * math.cos(2 * math.pi * i / seg), y, raio * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    pele(c, "Dentro", [volta(r, 0), volta(r, 0.07), volta(r * 0.78, 0.07), volta(r * 0.9, alto / 2), volta(r * 0.78, alto - 0.07), volta(r, alto - 0.07), volta(r, alto)],
         lambda i, k: linha if i in (2, 3) else pau, pontas=((0, 0, 0), (0, alto, 0)), centros=[(0, y, 0) for y in (0.03, 0.01, 0.01, alto / 2, alto - 0.01, alto - 0.01, alto - 0.03)])
    c.aberta("Dentro", C("7A4A24"), shape_piso, pontos=[(0.06 * math.cos(math.pi * i / 4), alto + 0.006, 0.06 * math.sin(math.pi * i / 4)) for i in range(8)])


def shape_leque_cima(bm, pontos, meio):
    vs, c = [bm.verts.new(p) for p in pontos], bm.verts.new(meio)
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((a, b, c))
    bm.normal_update()
    if sum(f.normal.y * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def pac_biscoito():
    """3. A lata azul de biscoito amanteigado que toda vó guarda: na tampa, os biscoitos em relevo; dentro, a costura dela."""
    m = Pacote("PacBiscoito", (2.1, 1.0, 2.1), (0, 1.6, 0), (0, 0.95, 0), (0, 0.88, 0), voa=(1.24, 0.56, 1.06, -66, 24, 8), dentro=(0, 0.2, 0), view=(-0.55, 0.75, -1.4))
    q = Q(m)
    n, azul, azul2 = 22, C("2657D0"), C("153587")
    volta = lambda r, y: redonda(r, y, n)
    pele(q, "Corpo", [volta(0.96, 0.0), volta(1.01, 0.045), volta(1.01, 0.11), volta(0.965, 0.155), volta(0.965, 0.72)],
         lambda i, k: azul if i > 2 else ("Corpo", OURO, "Metal"), pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", volta(0.965, 0.72), 0.2, ("Corpo", OURO, "Metal"), C("D99A28"), parede=0.06, leve=True)
    for i in range(12):  # a cinta de estrelinhas e pontos em volta
        a = 2 * math.pi * i / 12
        d = Q(q, (0.955 * math.sin(a), 0.36, -0.955 * math.cos(a)), (0, -math.degrees(a), 0))
        if i % 2:
            desenho(d, "Corpo", CREME, [(0.05 * x, 0.05 * y) for x, y in roda(1, 7)], fora=0.016)
        else:
            desenho(d, "Corpo", CREME, [(-0.12, 0), (-0.04, -0.05), (0, -0.14), (0.04, -0.05), (0.12, 0), (0.04, 0.05), (0, 0.14), (-0.04, 0.05)], fora=0.016)
    # a tampa: a saia azul, o cordão de ouro e o tampo creme
    pele(q, "Tampa", [volta(1.03, 0.57), volta(1.03, 0.775), volta(1.055, 0.82), volta(1.02, 0.885), volta(0.82, 0.885)],
         lambda i, k: ("Tampa", OURO, "Metal") if 1 <= i <= 2 else azul, centros=[(0, 0.2, 0)] * 5)
    q.aberta("Tampa", CREME, shape_piso, pontos=volta(0.82, 0.885))
    boca_oca(q, "Tampa", volta(1.03, 0.57), 0.82, azul, azul2, parede=0.05, cima=False, leve=True)
    # os biscoitos em relevo: a roseta de geleia, a argola açucarada e o quadradinho
    massa, massa2, t = C("EDAA45"), C("B96F22"), Q(q, (0, 0.885, 0))
    for x, z, r, geleia in ((-0.38, 0.12, 0.33, C("E0303F")), (0.2, -0.4, 0.31, C("8A35A8"))):
        roseta = lambda raio, y: [(x + raio * (1.06 if i % 2 else 0.94) * math.cos(math.pi * i / 8), y, z + raio * (1.06 if i % 2 else 0.94) * math.sin(math.pi * i / 8)) for i in range(16)]
        aneis = [roseta(r, 0.0), roseta(r * 0.96, 0.07), roseta(r * 0.4, 0.09)]
        m.macio([(p[0], p[1] + 0.885, p[2]) for a in aneis for p in a])
        pele(t, "Tampa", aneis, massa, centros=[(x, -2, z)] * 3)
        t.dome("Tampa", geleia, r * 0.5, 0.075, pos=(x, 0.07, z), segments=10, rings=2)
    b = Q(t, (0.42, 0.0, 0.32), (0, 24, 0))
    caixa_ = fofa([(0.0, 0.5, 0.5), (0.1, 0.5, 0.5)], 0.09, 0.0, 0.05, 2, 1)
    pele(b, "Tampa", caixa_, massa, pontas=(None, (0, 0.1, 0)))
    for u, v in ((-0.1, -0.1), (0.1, -0.1), (-0.1, 0.1), (0.1, 0.1), (0, 0)):
        b.aberta("Tampa", massa2, shape_piso, pontos=[(u + 0.03 * math.cos(math.pi * i / 3), 0.106, v + 0.03 * math.sin(math.pi * i / 3)) for i in range(6)])
    # a costura: o pano, os carretéis, a almofadinha de tomate, a agulha com linha e o botão
    pano = [[(r * 0.88 * math.cos(2 * math.pi * i / 16), 0.42 + 0.04 * math.sin(3 * i + 5 * r), r * 0.88 * math.sin(2 * math.pi * i / 16)) for i in range(17)] for r in (1.0, 0.55)]
    q.aberta("Dentro", C("9A4FB0"), shape_retalho, frente=pano, para=(0, 1, 0))
    q.aberta("Dentro", C("9A4FB0"), shape_leque_cima, pontos=pano[1][:-1], meio=(0, 0.46, 0))
    carretel(q, (-0.44, 0.48, -0.24), (6, 0, 8), C("EF3B52"))
    carretel(q, (-0.14, 0.74, 0.4), (68, 0, 20), C("2BBF8F"))
    q.sphere("Dentro", C("F4553A"), 1.0, pos=(0.36, 0.6, 0.1), scale=(0.34, 0.27, 0.34), segments=11, rings=6)
    folha_ = [(0.36 + 0.2 * k * math.cos(a), 0.86 - 0.09 * k, 0.1 + 0.2 * k * math.sin(a)) for a, k in ((math.pi * i / 6, 1 if i % 2 else 0.42) for i in range(12))]
    q.aberta("Dentro", C("3FA548"), shape_leque_cima, pontos=folha_, meio=(0.36, 0.885, 0.1))
    q.limb("Dentro", C("DCE3EE"), (0.28, 0.74, 0.0), (-0.02, 1.3, -0.3), 0.022, 0.032, segments=6, rings=1, **METAL)
    linha, rs = curve([(-0.02, 1.27, -0.3), (-0.22, 1.24, -0.42), (-0.4, 1.0, -0.42), (-0.44, 0.72, -0.4)], [0.022] * 4, 2)
    q.aberta("Dentro", C("EF3B52"), shape_aneis, aneis=voltas(linha, rs, 3))
    b = Q(q, (0.2, 0.6, -0.52), (-38, 0, 6))
    pele(b, "Dentro", [redonda(r, y, 12) for r, y in ((0.2, 0.0), (0.2, 0.06), (0.14, 0.05))], C("FFC634"), pontas=(None, (0, 0.05, 0)), centros=[(0, -0.8, 0)] * 3)
    for u, v in ((-0.05, -0.05), (0.05, -0.05), (-0.05, 0.05), (0.05, 0.05)):
        b.aberta("Dentro", TINTA, shape_piso, pontos=[(u + 0.026 * math.cos(math.pi * i / 2), 0.06, v + 0.026 * math.sin(math.pi * i / 2)) for i in range(4)])
    amarra(q, (0.76, 0.6, 0.1), 1.05, lados="x", larg=(0.42, 0.97))
    return m


def pac_sorvete():
    """4. O pote de sorvete de dois litros, napolitano por fora. Por dentro, o que tem em todo congelador do Brasil: feijão."""
    m = Pacote("PacSorvete", (2.0, 1.55, 1.5), (0, 2.12, 0), (0, 1.35, 0), (0, 1.4, 0), voa=(1.1, 0.68, 1.02, -78, -10, -6), dentro=(0, 0.9, 0))
    q = Q(m)
    choco, rosa, creme = C("6E3B22"), C("FF7FA6"), C("FFE8B8")
    pt = lambda w, d, y, r=0.42: quina(w, d, y, r, 4)
    onda = lambda volta, a, f=0.0: [(x, y + a * math.sin(5 * 2 * math.pi * i / len(volta) + f), z) for i, (x, y, z) in enumerate(volta)]
    aneis = [pt(1.3, 0.82, 0.0, 0.34), pt(1.46, 0.96, 0.03, 0.38), pt(1.54, 1.03, 0.12, 0.4), onda(pt(1.62, 1.1, 0.46), 0.055), onda(pt(1.71, 1.18, 0.84), 0.055, 2.0), pt(1.8, 1.26, 1.26)]
    pele(q, "Corpo", aneis, lambda i, k: (choco, choco, choco, rosa, creme)[i], pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", aneis[-1], 0.9, creme, C("E8C998"), leve=True)
    # a casquinha de três bolas, na frente, e o brilho do pote
    f = Q(q, (0, 0.68, -0.572), (5.6, 0, 0))
    f.aberta("Corpo", C("FFFFFF"), shape_figura, pontos=[(x * 0.52, y * 0.5) for x, y in roda(1, 20)], alto=0.03)
    desenho(f, "Corpo", C("20B4C8"), [(x * 0.47, y * 0.45) for x, y in roda(1, 20)], fora=0.038)
    desenho(f, "Corpo", C("E89C42"), lp.rounded_outline([(-0.19, 0.0), (0.0, -0.42), (0.19, 0.0)], 0.03, 2), fora=0.048)
    for x, y, cor in ((-0.125, 0.07, choco), (0.125, 0.07, creme), (0.0, 0.25, rosa)):
        desenho(f, "Corpo", cor, [(x + a, y + b) for a, b in roda(0.15, 12)], fora=0.054 + 0.005 * (y > 0.2))
        desenho(f, "Corpo", C("FFFFFF"), [(x - 0.055 + a, y + 0.06 + b) for a, b in roda(0.028, 5)], fora=0.066)
    # a tampa com a aba e o rebaixo
    tampa, sombra = C("F2336A"), C("B71F4C")
    pele(q, "Tampa", [pt(1.93, 1.39, 1.14), pt(1.96, 1.42, 1.18), pt(1.96, 1.42, 1.32), pt(1.92, 1.38, 1.39), pt(1.8, 1.26, 1.43), pt(1.62, 1.08, 1.43, 0.36), pt(1.5, 0.96, 1.385, 0.33)], tampa,
         pontas=(None, (0, 1.385, 0)), centros=[(0, 1.3, 0)] * 2 + [(0, -4, 0)] * 5)
    boca_oca(q, "Tampa", pt(1.93, 1.39, 1.14), 1.3, tampa, sombra, parede=0.05, cima=False, leve=True)
    desenho(q, "Tampa", C("FF9DBB"), lp.rounded_outline([(-0.62, 1.235), (-0.2, 1.235), (-0.2, 1.3), (-0.62, 1.3)], 0.03, 3), (0, 0, -0.708), fora=0.012)
    pele(Q(q, (0.6, 1.19, -0.72)), "Tampa", fofa([(-0.035, 0.44, 0.34), (0.035, 0.44, 0.34)], 0.12, 0.025, 0.025, 3, 1), tampa, pontas=((0, -0.035, 0), (0, 0.035, 0)))
    # o feijão: o caldo, os grãos, a folha de louro e a colher de pau
    caldo, grao, luz = C("55281A"), C("93472A"), C("D98A63")
    q.aberta("Dentro", caldo, shape_piso, pontos=pt(1.68, 1.14, 1.14, 0.38))
    sorte = random.Random(3)
    for x, z in ((-0.6, -0.26), (-0.32, -0.38), (-0.02, -0.3), (0.3, -0.4), (0.6, -0.24), (0.68, 0.08), (-0.52, 0.04), (0.38, -0.04), (-0.64, 0.32), (-0.3, 0.3), (0.02, 0.24), (0.42, 0.32)):
        g = sorte.uniform(0, 180)
        q.dome("Dentro", grao, 0.145, 0.1, pos=(x, 1.13, z), rot=(0, g, 0), scale=(1.25, 1, 0.82), segments=9, rings=2)
        q.aberta("Dentro", luz, shape_piso, pontos=[(x - 0.03 + 0.036 * math.cos(math.pi * i / 2), 1.234, z - 0.02 + 0.024 * math.sin(math.pi * i / 2)) for i in range(4)])
    louro = [[(-0.62 + 0.58 * u, 1.27 + 0.05 * math.sin(3 * u), 0.12 + s * 0.12 * math.sin(math.pi * u) - 0.1 * u) for u in (0, 0.2, 0.4, 0.6, 0.8, 1)] for s in (-1, 0, 1)]
    q.aberta("Dentro", C("4F9A40"), shape_retalho, frente=louro, para=(0, 1, 0))
    pau = C("E0A05A")
    linha, rs = curve([(0.2, 1.15, 0.05), (0.42, 1.62, 0.2), (0.7, 2.16, 0.38)], [0.06, 0.06, 0.085], 2)
    q.aberta("Dentro", pau, shape_aneis, aneis=voltas(linha, rs, 7), tampa1=True)
    q.sphere("Dentro", pau, 1.0, pos=(0.14, 1.17, 0.0), rot=(0, 0, 30), scale=(0.27, 0.11, 0.22), segments=10, rings=5)
    amarra(q, (1.3, 1.17, 0.7, 0.1), 1.54, lados="x", larg=(0.6, 0.95))
    return m


def tubo(q, label, cor, pts, raios, lados=8, liso=2, tampa0=True, tampa1=True, material="", em=(0, 0, 0), giro=(0, 0, 0)):
    """Um cano macio pelos pontos (curva suave), com um raio por ponto."""
    linha, rs = curve(pts, raios if isinstance(raios, (list, tuple)) else [raios] * len(pts), liso)
    q.aberta(label, cor, shape_aneis, pos=em, rot=giro, aneis=voltas(linha, rs, lados), tampa0=tampa0, tampa1=tampa1, material=material)


def ovo(q, label, cor, em, meios, giro=(0, 0, 0), seg=12, voltas_=7, material=""):
    q.sphere(label, cor, 1.0, pos=em, rot=giro, scale=meios, segments=seg, rings=voltas_, material=material)


def no_chao(q, label, cor, pontos, y, em=(0.0, 0.0)):
    """Uma figura (x, z) deitada, olhando para cima."""
    q.aberta(label, cor, shape_piso, pontos=[(em[0] + x, y, em[1] + z) for x, z in pontos])


def pac_pizza():
    """5. A caixa de pizza com a pizza bigoduda na tampa: o nó do barbante é o nariz dela. Dentro só sobrou uma fatia, mordida, e a mesinha de plástico."""
    m = Pacote("PacPizza", (2.45, 0.5, 2.45), (0, 1.12, 0), (0, 0.5, 0), (0, 0.4, 1.12), abre=(1, 0, 0, 108), dentro=(0, 0.1, 0), view=(-0.5, 0.95, -1.3))
    q = Q(m)
    verde, verde2, tomate = C("27A05A"), C("15693B"), C("E5392E")
    corpo = fofa([(0.0, 2.3, 2.3), (0.36, 2.34, 2.34)], 0.2, 0.08)
    pele(q, "Corpo", corpo, verde, pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", corpo[-1], 0.1, CREME, CREME)
    for i, x in enumerate((-0.92, -0.62, 0.62, 0.92)):  # os furinhos do vapor
        desenho(q, "Corpo", verde2, [(x + 0.075 * a, 0.2 + 0.075 * b) for a, b in roda(1, 10)], (0, 0, -1.168), fora=0.01)
    tampa = fofa([(0.3, 2.42, 2.42), (0.5, 2.42, 2.42)], 0.22, 0.0, 0.07)
    pele(q, "Tampa", tampa, tomate, pontas=(None, (0, 0.5, 0)))
    boca_oca(q, "Tampa", tampa[0], 0.44, tomate, C("F3D9A4"), cima=False, leve=True)
    # a aba de abrir
    aba = [(0.3 * math.cos(math.pi * i / 8), -1.19 - 0.14 * math.sin(math.pi * i / 8)) for i in range(9)]
    pele(q, "Tampa", [[(x, y, z) for x, z in aba] for y in (0.33, 0.4)], tomate, pontas=((0, 0.33, -1.2), (0, 0.4, -1.2)))
    # a pizza desenhada: a borda, o molho, o queijo, as azeitonas de olho, o bigode, o calabresa e o manjericão
    disco = lambda r, n=28, x=0.0, z=0.0, g=0.0: [(x + r * math.sin(2 * math.pi * i / n + g), z + r * math.cos(2 * math.pi * i / n + g)) for i in range(n)]
    no_chao(q, "Tampa", CREME, disco(1.06), 0.512)
    no_chao(q, "Tampa", C("DE8E35"), disco(0.95), 0.52)
    no_chao(q, "Tampa", tomate, disco(0.82), 0.528)
    no_chao(q, "Tampa", C("FFCB45"), [(x * (1 + 0.04 * math.sin(5 * i)), z * (1 + 0.04 * math.sin(5 * i))) for i, (x, z) in enumerate(disco(0.77))], 0.536)
    for x, z, r in ((-0.5, 0.42, 0.15), (0.12, 0.62, 0.13), (0.56, 0.3, 0.14), (-0.64, -0.14, 0.1), (0.64, -0.16, 0.1)):
        no_chao(q, "Tampa", C("D8432F"), disco(r, 14, x, z), 0.544)
        no_chao(q, "Tampa", C("F2694B"), disco(r * 0.3, 7, x - r * 0.3, z + r * 0.35), 0.55)
    for x, z, g in ((-0.18, 0.44, 40), (0.36, 0.56, -50)):
        no_chao(q, "Tampa", C("2F9E48"), gota(x, z, 0.12, 0.06, g, 8), 0.55)
    for s in (-1, 1):
        no_chao(q, "Tampa", BRANCO, disco(0.21, 16, s * 0.25, -0.26), 0.548)
        no_chao(q, "Tampa", TINTA, disco(0.125, 12, s * 0.215, -0.29), 0.555)
        no_chao(q, "Tampa", BRANCO, disco(0.042, 6, s * 0.215 - 0.045, -0.24), 0.561)
        bigode = [(0.02, -0.18), (0.16, -0.13), (0.34, -0.17), (0.5, -0.12), (0.6, 0.0), (0.66, -0.06), (0.62, -0.22), (0.46, -0.34), (0.26, -0.36), (0.1, -0.31), (0.02, -0.27)]
        no_chao(q, "Tampa", TINTA, [(s * x * 0.86, z * 0.86 - 0.385) for x, z in bigode], 0.555)
    # dentro: a gordura no papel, a fatia mordida e a mesinha
    no_chao(q, "Dentro", C("E9BE76"), [(x * (1 + 0.03 * math.sin(4 * i)), z) for i, (x, z) in enumerate(disco(0.86, 24))], 0.112)
    f = Q(q, (-0.2, 0.62, 0.12), (-52, 10, -8))
    lado = lambda z: 0.6 * (z + 0.86) / 1.42
    borda = [(-lado(0.56), 0.56), (-lado(0.2), 0.2), (-lado(-0.16), -0.16), (-0.2, -0.3), (-0.14, -0.2), (-0.05, -0.17), (0.0, -0.27),
             (0.03, -0.13), (0.12, -0.08), (0.2, -0.13), (0.24, -0.24), (lado(-0.16), -0.16), (lado(0.2), 0.2), (lado(0.56), 0.56)]
    camadas = ((-0.05, 1.0, C("EBB05C")), (0.02, 1.0, C("EBB05C")), (0.055, 0.99, C("FFC93C")), (0.085, 0.93, C("FFC93C")))
    pele(f, "Dentro", [[(x * k, y, 0.1 + (z - 0.1) * k) for x, z in borda] for y, k, _ in camadas],
         lambda i, k: camadas[i + 1][2], pontas=((0, -0.05, 0.2), (0.0, 0.085, 0.2)), centros=[(0, y, 0.5) for y, _, _ in camadas])
    tubo(f, "Dentro", C("D98832"), [(-0.66, 0.03, 0.52), (-0.35, 0.07, 0.62), (0.0, 0.08, 0.65), (0.35, 0.07, 0.62), (0.66, 0.03, 0.52)], [0.09, 0.135, 0.14, 0.135, 0.09], 8, 1)
    for x, z, r in ((-0.24, 0.3, 0.14), (0.22, 0.26, 0.13), (0.02, 0.02, 0.11)):
        f.dome("Dentro", C("D8432F"), r, 0.04, pos=(x, 0.08, z), segments=11, rings=2)
    for x, y, z in ((-0.3, -0.14, -0.05), (0.33, -0.2, 0.05), (0.02, -0.12, -0.18)):  # o queijo escorrendo
        tubo(f, "Dentro", C("FFC93C"), [(x, 0.06, z + 0.06), (x, -0.02, z - 0.01), (x, y, z - 0.03)], [0.05, 0.045, 0.06], 6, 1)
    mesa = Q(q, (0.62, 0.11, -0.5), (0, 20, 0))
    pele(mesa, "Dentro", [redonda(0.25, 0.28, 14), redonda(0.27, 0.31, 14), redonda(0.25, 0.34, 14)], BRANCO, pontas=((0, 0.28, 0), (0, 0.34, 0)))
    for i in range(3):
        a = 2 * math.pi * i / 3
        mesa.limb("Dentro", BRANCO, (0.12 * math.sin(a), 0.29, 0.12 * math.cos(a)), (0.2 * math.sin(a), 0.03, 0.2 * math.cos(a)), 0.045, 0.03, segments=6, rings=1)
    amarra(q, (0.44, 0.3, 0.08), 0.58, lados="x", larg=(0.55, 0.96), tras=True)
    return m


def pac_marmita():
    """6. A marmita embrulhada no pano xadrez: uma trouxinha com duas orelhas. O pano se abre no chão (vem no Dentro) e mostra arroz, feijão e ovo frito."""
    m = Pacote("PacMarmita", (2.1, 1.75, 1.7), (0, 2.18, 0), (0, 0.9, 0), (0, 1.1, 0), dentro=(0, 0.05, 0))
    DADOS["PacMarmita"]["Swap"] = True  # a trouxinha some no estouro e o pano aberto aparece com a comida
    q = Q(m)
    n, vermelho, branco = 22, C("E03A35"), C("FFF1DC")

    def pano(y, a, b, prega):
        out = []
        for i in range(n):
            t = 2 * math.pi * (i + 0.5) / n
            sx, sz = math.sin(t), -math.cos(t)
            k = 1 + prega * math.cos(6 * t + 0.6)
            out.append((a * k * math.copysign(abs(sx) ** 0.8, sx), y, b * k * math.copysign(abs(sz) ** 0.8, sz)))
        return out
    aneis = [pano(0.0, 0.74, 0.54, 0), pano(0.07, 0.93, 0.7, 0), pano(0.27, 1.02, 0.79, 0.01),
             pano(0.49, 1.02, 0.79, 0.015), pano(0.7, 0.95, 0.73, 0.025), pano(0.89, 0.78, 0.6, 0.045), pano(1.04, 0.52, 0.42, 0.08),
             pano(1.15, 0.26, 0.23, 0.12), pano(1.23, 0.15, 0.14, 0.1)]
    pele(q, "Tampa", aneis, lambda i, k: vermelho if (i + k) % 2 == 0 else branco, pontas=((0, 0, 0), None))
    # o nó e as duas orelhas do pano
    ovo(q, "Tampa", vermelho, (0, 1.29, -0.02), (0.22, 0.17, 0.19), (0, 0, 8), 11, 6)
    for s in (-1, 1):
        linha = [Vector((s * 0.1, 1.3, 0.0)), Vector((s * 0.3, 1.47, 0.0)), Vector((s * 0.55, 1.62, -0.02)),
                 Vector((s * 0.8, 1.68, -0.05)), Vector((s * 0.98, 1.62, -0.1)), Vector((s * 1.07, 1.5, -0.14))]
        larg, gross = (0.09, 0.2, 0.28, 0.27, 0.17, 0.03), (0.08, 0.1, 0.1, 0.08, 0.05, 0.02)
        orelha = []
        for i, p_ in enumerate(linha):
            t = (linha[min(i + 1, 5)] - linha[max(i - 1, 0)]).normalized()
            cima_ = Vector((-t.y * s, t.x * s, 0))
            orelha.append([tuple(p_ + Vector((0, 0, 1)) * larg[i] * math.sin(math.pi * j / 4) + cima_ * (gross[i] * math.cos(math.pi * j / 4) - 0.18 * larg[i] * math.cos(math.pi * j / 2)))
                           for j in range(8)])
        pele(q, "Tampa", orelha, lambda i, k: vermelho if (i + k // 2) % 2 == 0 else branco, pontas=(None, tuple(linha[-1])))
    # a marmita de alumínio
    lata, lata2 = C("C4CEDD"), C("8E9BB0")
    pt = lambda w, d, y, r=0.5: quina(w, d, y, r, 5)
    pele(q, "Corpo", [pt(1.36, 0.9, 0.05, 0.4), pt(1.48, 1.0, 0.08, 0.44), pt(1.62, 1.12, 0.46), pt(1.75, 1.25, 0.48), pt(1.75, 1.25, 0.54), pt(1.62, 1.12, 0.54)],
         lata, material="Metal", pontas=((0, 0.05, 0), None),
         centros=[(0, 0.3, 0), (0, 0.3, 0), (0, 0.6, 0), (0, 0.6, 0), (0, 0.3, 0), (0, 0.3, 0)])
    q.aberta("Corpo", lata2, shape_aneis, aneis=[pt(1.62, 1.12, 0.54), pt(1.54, 1.04, 0.4)], dentro=True, material="Metal")
    q.aberta("Dentro", C("FFF3DA"), shape_piso, pontos=pt(1.57, 1.07, 0.44))
    # o pano aberto no chão, com as pontas levantadas
    nx, nz = 9, 7
    chao_ = [[(1.5 * (2 * i / nx - 1) * (1 - 0.05 * math.cos(math.pi * (2 * j / nz - 1))),
               0.022 + 0.05 * (0.5 + 0.5 * math.sin(4.1 * i + 2.3 * j)) * (abs(2 * i / nx - 1) > 0.75 or abs(2 * j / nz - 1) > 0.75) + 0.16 * (abs(2 * i / nx - 1) * abs(2 * j / nz - 1)) ** 5,
               1.24 * (2 * j / nz - 1) * (1 - 0.05 * math.cos(math.pi * (2 * i / nx - 1)))) for i in range(nx + 1)] for j in range(nz + 1)]
    m.macio([p_ for fila in chao_ for p_ in fila])
    for i in range(nx):
        for j in range(nz):
            q.aberta("Dentro", vermelho if (i + j) % 2 == 0 else branco, shape_retalho, frente=[[chao_[j][i], chao_[j][i + 1]], [chao_[j + 1][i], chao_[j + 1][i + 1]]], para=(0, 1, 0))
    # a comida: arroz, feijão, farofa, a couve e o ovo com a gema mole
    q.dome("Dentro", C("FFF6E4"), 1.0, pos=(-0.38, 0.43, 0.04), scale=(0.44, 0.26, 0.48), segments=13, rings=3)
    q.dome("Dentro", C("5E2C1C"), 1.0, pos=(0.4, 0.43, 0.14), scale=(0.4, 0.21, 0.4), segments=13, rings=3)
    sorte = random.Random(9)
    for x, z in ((0.24, 0.0), (0.42, 0.18), (0.6, 0.04), (0.5, 0.36), (0.28, 0.32), (0.66, 0.26)):
        q.dome("Dentro", C("98492C"), 0.08, 0.06, pos=(x, 0.6 - 0.24 * ((x - 0.42) ** 2 + (z - 0.14) ** 2), z), rot=(0, sorte.uniform(0, 180), 0), scale=(1.3, 1, 0.85), segments=7, rings=2)
    q.dome("Dentro", C("F0B93F"), 1.0, pos=(0.5, 0.43, -0.34), scale=(0.3, 0.19, 0.19), segments=11, rings=2)
    for k, (x, z, g) in enumerate(((-0.72, -0.3, 30), (-0.78, 0.0, 70), (-0.52, 0.42, 160))):
        a = math.radians(g)
        folha_ = [[(x + u * math.cos(a) - v * 0.13 * math.sin(math.pi * (u + 0.26) / 0.52) * math.sin(a),
                    0.55 + 0.05 * math.sin(9 * u + k) + 0.05 * abs(v), z - u * math.sin(a) - v * 0.13 * math.sin(math.pi * (u + 0.26) / 0.52) * math.cos(a))
                   for u in (-0.25, -0.12, 0.0, 0.12, 0.25)] for v in (-1, 0, 1)]
        q.aberta("Dentro", C("3FA548"), shape_retalho, frente=folha_, para=(0, 1, 0))
    clara = [(-0.16 + 0.36 * (1 + 0.12 * math.sin(3 * a + 0.6) + 0.06 * math.sin(5 * a)) * math.cos(a), -0.2 + 0.31 * (1 + 0.12 * math.sin(3 * a + 0.6)) * math.sin(a))
             for a in (2 * math.pi * i / 18 for i in range(18))]
    e = Q(q, (0, 0.7, 0), (-12, 0, -4))
    pele(e, "Dentro", [[(x, y, z) for x, z in clara] if k == 1 else [(-0.16 + (x + 0.16) * k, y, -0.2 + (z + 0.2) * k) for x, z in clara] for y, k in ((-0.03, 0.96), (0.0, 1), (0.03, 0.9))],
         C("FFFDF6"), pontas=((-0.16, -0.03, -0.2), (-0.16, 0.05, -0.2)))
    e.dome("Dentro", C("FFB321"), 0.16, 0.13, pos=(-0.14, 0.035, -0.2), segments=12, rings=3)
    e.dome("Dentro", C("FFF3C9"), 0.034, 0.012, pos=(-0.19, 0.15, -0.26), rot=(-28, 0, 14), scale=(1.4, 1, 0.8), segments=7, rings=1)
    laco_(q, (0, 1.42, -0.02), 0.62)
    return m


def gorda(volta, quanto, m=2, vao=0.3):
    """A volta com as retas estufadas: m pontos a mais em cada reta comprida, `quanto` para fora no meio."""
    c, out = meio_de(volta), []
    for a, b in zip(volta, volta[1:] + volta[:1]):
        a, b = Vector(a), Vector(b)
        out.append(tuple(a))
        if (b - a).length > vao:
            fora_ = (b - a).cross(Vector((0, 1, 0))).normalized()
            fora_ = fora_ if fora_.dot((a + b) / 2 - c) > 0 else -fora_
            out += [tuple(a.lerp(b, i / (m + 1)) + fora_ * quanto * math.sin(math.pi * i / (m + 1))) for i in range(1, m + 1)]
    return out


def shape_chapa(bm, pontos, para=(0, 0, -1)):
    f = bm.faces.new([bm.verts.new(p) for p in pontos])
    bm.normal_update()
    if f.normal.dot(Vector(para)) < 0:
        bmesh.ops.reverse_faces(bm, faces=[f])


def bate(tree, de, olha):
    """Onde o raio encosta na superfície; o que passa de raspão fica no ponto mais perto do caminho dele."""
    de, olha = Vector(de), Vector(olha)
    p = tree.ray_cast(de, olha)[0]
    if p is None:
        perto = min((tree.find_nearest(de + olha * k * 0.25)[0] for k in range(24, 60)), key=lambda c: (c - de - olha * (c - de).dot(olha)).length)
        p = de + olha * (perto - de).dot(olha)
    return p


def veste(q, label, cor, tree, pontos, fora=0.02, de="frente", material=""):
    """Uma figura inteira numa face só, com cada ponto encostado na superfície: vista da frente, (x, y), ou de cima, (x, z)."""
    olha = Vector((0, 0, 1)) if de == "frente" else Vector((0, -1, 0))
    pts = []
    for a, b in pontos:
        pts.append(tuple(bate(tree, (a, b, -9) if de == "frente" else (a, 9, b), olha) - olha * fora))
    q.aberta(label, cor, shape_chapa, pontos=pts, para=-olha, material=material)


def vira(pontos, x=0.0, y=0.0, giro=0.0, k=1.0):
    """O contorno girado, crescido e levado para (x, y)."""
    g = math.radians(giro)
    return [(x + k * (a * math.cos(g) - b * math.sin(g)), y + k * (a * math.sin(g) + b * math.cos(g))) for a, b in pontos]


def pac_fragil():
    """7. A encomenda que apanhou a viagem inteira: papelão torto e estufado, fita listrada, a taça já quebrada no adesivo, a pegada de uma bota e curativos.
    Dentro, o vaso também está de curativo, com uma flor que desistiu."""
    m = Pacote("PacFragil", (2.1, 1.75, 1.9), (0.06, 2.14, 0), (0.05, 1.3, 0), (-0.86, 1.44, 0), abre=(0, 0, 1, 118), tampa2=(1.0, 1.44, 0), abre2=(0, 0, 1, -128), dentro=(0, 0.15, 0))
    q = Q(m)
    papelao, papelao2, claro, tinta = C("C58B4F"), C("8F5B2E"), C("DDA96A"), C("5B3520")
    verm, creme = C("E2342F"), C("FFF1DC")

    def torto(p):
        # a caixa caída para um lado, com dois cantos amassados
        x, y, z = p
        u = y / 1.45
        x, z = x + 0.1 * u * u + 0.03 * math.sin(3 * u + 2 * z), z + 0.03 * math.sin(2.4 * u + 2 * x)
        soco = math.exp(-((x - 1.02) ** 2 + (y - 1.46) ** 2 * 1.3 + (z + 0.86) ** 2) / 0.2)
        chute = math.exp(-((x + 0.95) ** 2 + (y - 1.3) ** 2 + (z - 0.8) ** 2) / 0.16)
        return x - 0.17 * soco + 0.12 * chute, y - 0.27 * soco - 0.1 * chute, z + 0.17 * soco - 0.12 * chute
    voltas_ = [gorda(v, 0.05 * min(1.0, i / 3), 3) for i, v in enumerate(fofa([(0.0, 1.7, 1.52), (0.45, 1.82, 1.64), (0.86, 1.84, 1.66), (1.2, 1.82, 1.64), (1.41, 1.78, 1.6)], 0.17, 0.13, n=3, k=3))]
    voltas_ = [[torto(p) for p in v] for v in voltas_]
    pele(q, "Corpo", voltas_, papelao, pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", voltas_[-1], 0.25, claro, papelao2, parede=0.07, leve=True)
    # as duas abas de cima, estufadas, com a fita grudada na da esquerda
    zs = [-0.82, -0.8, -0.42, 0.0, 0.42, 0.8, 0.82]

    def aba(s, xs, sobe):
        return [[torto((s * x, 1.44 + sobe * math.sin(math.pi * min(1, (0.95 - x) * 0.62)) + (0.0 if abs(z) < 0.81 else -0.06), z)) for z in zs] for x in xs]
    for s, label in ((-1, "Tampa"), (1, "Tampa2")):
        for cor, baixo, para in ((papelao, 0.0, (0, 1, 0)), (claro, -0.055, (0, -1, 0))):
            pano_ = [[(x, y + baixo, z) for x, y, z in fila] for fila in aba(s, (0.95, 0.9, 0.6, 0.3, 0.004), 0.08)]
            q.aberta(label, cor, shape_retalho, frente=pano_, para=para)
            if not baixo:
                fecha(q, label, claro, pano_, (0, -0.055, 0), {"0": (s, 0, 0), "1": (-s, 0, 0), "e": (0, 0, -1), "d": (0, 0, 1)})
    cima, corpo = casco(m, "Tampa", "Tampa2"), casco(m, "Corpo")
    # a fita: listras tortas no tampo e um pedaço na frente e atrás, rasgado em dente

    def alto_(x, z):
        p, _, _, _ = cima.ray_cast(Vector((x, 9, max(-0.76, min(0.76, z)))), Vector((0, -1, 0)))
        return (x, p.y + 0.026, z)
    k, z0 = 12, -0.79
    for i in range(k):
        a, b = z0 + 1.58 * i / k, z0 + 1.58 * (i + 1) / k
        t0, t1 = 0.07 * (0 < i), 0.07 * (i + 1 < k)
        q.aberta("Tampa", verm if i % 2 else creme, shape_retalho, frente=[[alto_(x, a + t0 * f), alto_(x, b + t1 * f)] for x, f in ((-0.15, -1), (0.05, 0), (0.25, 1))], para=(0, 1, 0))
    cola_ = [[alto_(x, z0 + 1.58 * i / 6) for i in range(7)] for x in (-0.02, 0.25)]  # o lado da cola, que aparece quando a aba levanta
    q.aberta("Tampa", claro, shape_retalho, frente=[[(x, y - 0.012, z) for x, y, z in f] for f in cola_], para=(0, -1, 0))
    for lado in (-1, 1):
        def parede_(x, y):
            p = bate(corpo, (x, y, lado * 9), (0, 0, -lado))
            return (x, y, (p.z if p.z * lado > 0.5 else lado * 0.83) + lado * 0.018)
        ys = [1.4, 1.29, 1.17, 1.04, 0.91]
        for i in range(4):
            de = [parede_(x, ys[i] + 0.05 * f * (i > 0)) for x, f in ((-0.15, -1), (0.05, 0), (0.25, 1))]
            ate = [parede_(x, ys[i + 1] + 0.05 * f) for x, f in ((-0.15, -1), (0.05, 0), (0.25, 1))]
            q.aberta("Corpo", creme if i % 2 else verm, shape_retalho, frente=[de, ate], para=(0, 0, lado))
    # o adesivo da taça quebrada
    cola(q, "Corpo", verm, corpo, vira(ret(0.6, 0.72, 0.14, 4), -0.48, 0.66, 7), fora=0.02)
    for pts in ([(-0.2, 0.28), (-0.015, 0.28), (0.05, 0.17), (-0.05, 0.1), (0.015, 0.0), (-0.04, -0.06), (-0.12, -0.02), (-0.185, 0.09)],
                [(0.06, 0.28), (0.2, 0.28), (0.185, 0.09), (0.12, -0.02), (0.04, -0.07), (0.085, 0.005), (0.02, 0.1), (0.12, 0.17)],
                [(-0.035, -0.05), (0.03, -0.06), (0.025, -0.2), (0.14, -0.25), (0.14, -0.29), (-0.14, -0.29), (-0.14, -0.25), (-0.025, -0.2)]):
        veste(q, "Corpo", creme, corpo, vira(pts, -0.48, 0.66, 7, 0.96), 0.042)
    # as setas de "este lado para cima", viradas para baixo
    seta = [(-0.055, 0.2), (0.055, 0.2), (0.055, -0.02), (0.14, -0.02), (0.0, -0.2), (-0.14, -0.02), (-0.055, -0.02)]
    for x in (0.3, 0.63):
        veste(q, "Corpo", tinta, corpo, vira(seta, x, 0.42, -5), 0.024)
    veste(q, "Corpo", tinta, corpo, vira(ret(0.6, 0.07, 0.03, 1), 0.48, 0.71, -5), 0.024)
    # os curativos no canto amassado
    for g in (38, -48):
        cola(q, "Corpo", C("F6BE97"), corpo, vira(ret(0.5, 0.17, 0.08, 3), 0.62, 1.0, g), fora=0.024 + 0.012 * (g > 0), simples=True)
    veste(q, "Corpo", C("DB9670"), corpo, vira(ret(0.16, 0.16, 0.03, 1), 0.62, 1.0, 38), 0.056)
    # a pegada da bota na aba da direita: a sola em três pedaços e o salto
    for pts in ([(-0.13, 0.0), (0.13, 0.0), (0.15, 0.1), (-0.15, 0.1)], [(-0.155, 0.14), (0.155, 0.14), (0.15, 0.24), (-0.15, 0.24)],
                [(-0.14, 0.28), (0.14, 0.28), (0.09, 0.39), (0.0, 0.42), (-0.09, 0.39)],
                [(-0.11, -0.34), (0.11, -0.34), (0.12, -0.13), (-0.12, -0.13)]):
        veste(q, "Tampa2", C("7A5236"), cima, vira(pts, 0.64, 0.02, 24), 0.018, "cima")
    # o vaso remendado e a flor que desistiu
    agua, agua2 = C("1FA7A0"), C("F7E7C6")
    v = Q(q, (-0.02, 0.16, 0.1), (0, 0, 5))
    perfil = [(0.24, 0.0), (0.4, 0.2), (0.52, 0.52), (0.5, 0.8), (0.34, 1.06), (0.23, 1.2), (0.23, 1.3), (0.33, 1.42)]
    pele(v, "Dentro", [redonda(r, y, 15) for r, y in perfil], lambda i, k: agua2 if i == 2 else agua, pontas=((0, 0, 0), None))
    v.aberta("Dentro", C("0F5F60"), shape_aneis, aneis=[redonda(0.33, 1.42, 15), redonda(0.2, 1.3, 15)], tampa1=True, dentro=True)
    vaso = casco(m, "Dentro")
    veste(q, "Dentro", tinta, vaso, [(-0.4, 1.02), (-0.24, 0.92), (-0.27, 0.8), (-0.12, 0.72), (-0.16, 0.62), (-0.2, 0.72), (-0.34, 0.79), (-0.31, 0.9)], 0.025)
    for x, y, g in ((0.1, 1.0, 34), (0.1, 1.0, -52)):
        veste(q, "Dentro", C("F6BE97"), vaso, vira(ret(0.4, 0.13, 0.06, 2), x, y, g), 0.04 + 0.01 * (g > 0))
    tubo(q, "Dentro", C("5E9A3C"), [(-0.12, 1.4, 0.1), (-0.14, 1.92, 0.06), (-0.4, 2.12, -0.02), (-0.68, 1.98, -0.12), (-0.74, 1.76, -0.16)], [0.045, 0.045, 0.042, 0.04, 0.05], 6, 2)
    f = Q(q, (-0.75, 1.66, -0.17), (0, 0, 0))
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        ponta = (0.3 * math.cos(a), -0.3 + 0.04 * (i % 2), 0.3 * math.sin(a))
        pena(f, "Dentro", (0.05 * math.cos(a), 0.04, 0.05 * math.sin(a)), ponta, 0.13, 0.035, (-math.sin(a), 0, math.cos(a)), C("E986B4"), curva=0.07, n=6, cima=(math.cos(a), 0.3, math.sin(a)))
    ovo(f, "Dentro", C("F6C33C"), (0, -0.05, 0), (0.12, 0.11, 0.12), seg=9, voltas_=5)
    laco_(q, (0.06, 1.6, 0.0), 0.62)
    return m


def gelo(q, em, giro, lado):
    q.box("Dentro", C("9BDCF7"), (lado, lado * 0.9, lado * 0.94), pos=em, rot=giro, bevel=lado * 0.16, segments=1, **VIDRO)


def pac_isopor():
    """8. O isopor da praia: alças de corda, o sol de óculos escuros e o peixe desbotado de tanto verão. Dentro, no gelo, um peixe de mãos ao alto."""
    m = Pacote("PacIsopor", (2.6, 1.4, 1.6), (0, 1.96, 0), (0, 1.05, 0), (0, 1.24, 0), voa=(-1.0, 0.7, 1.12, -74, -14, 3), dentro=(0, 0.6, 0))
    q = Q(m)
    isopor, sombra, azul = C("B9D2E8"), C("8FB0CF"), C("1E63C8")
    voltas_ = fofa([(0.0, 1.98, 1.22), (0.5, 2.08, 1.32), (0.98, 2.16, 1.4)], 0.24, 0.12, n=3, k=2)
    pele(q, "Corpo", voltas_, isopor, pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", voltas_[-1], 0.55, isopor, sombra, parede=0.17)
    corpo = casco(m, "Corpo")
    # o sol de óculos
    amarelo, laranja, coral = C("FFC62E"), C("FF8A1F"), C("FF6A55")
    raios = [((0.36 if i % 2 else 0.27) * math.cos(math.pi * i / 12), (0.36 if i % 2 else 0.27) * math.sin(math.pi * i / 12)) for i in range(24)]
    veste(q, "Corpo", laranja, corpo, vira(raios, -0.55, 0.52), 0.018)
    veste(q, "Corpo", amarelo, corpo, vira(roda(0.245, 18), -0.55, 0.52), 0.03)
    for s in (-1, 1):
        veste(q, "Corpo", TINTA, corpo, vira([(0.02, 0.04), (0.19, 0.055), (0.18, -0.035), (0.12, -0.075), (0.05, -0.06)] if s > 0 else
                                             [(-0.02, 0.04), (-0.05, -0.06), (-0.12, -0.075), (-0.18, -0.035), (-0.19, 0.055)], -0.55, 0.56, -4), 0.044)
    veste(q, "Corpo", TINTA, corpo, vira([(-0.1, -0.09), (0.0, -0.125), (0.1, -0.09), (0.09, -0.12), (0.0, -0.16), (-0.09, -0.12)], -0.55, 0.52), 0.044)
    # o peixe do adesivo, com a onda embaixo
    peixe = [(0.27 * math.cos(a), 0.17 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))]
    veste(q, "Corpo", coral, corpo, vira(peixe, 0.5, 0.57, 6), 0.022)
    veste(q, "Corpo", coral, corpo, vira([(0.22, 0.0), (0.42, 0.17), (0.37, 0.0), (0.42, -0.17)], 0.5, 0.57, 6), 0.02)
    for a0 in (-0.05, 0.07):
        veste(q, "Corpo", BRANCO, corpo, vira([(a0 - 0.025, 0.15), (a0 + 0.02, 0.15), (a0 + 0.05, 0.0), (a0 + 0.02, -0.15), (a0 - 0.025, -0.15), (a0 + 0.005, 0.0)], 0.5, 0.57, 6), 0.034)
    veste(q, "Corpo", BRANCO, corpo, vira(roda(0.055, 10), 0.345, 0.6), 0.036)
    veste(q, "Corpo", TINTA, corpo, vira(roda(0.03, 7), 0.34, 0.6), 0.046)
    xs = [-0.86 + 1.72 * i / 16 for i in range(17)]
    onda = [[tuple(bate(corpo, (x, y + 0.035 * math.sin(11 * x), -9), (0, 0, 1)) + Vector((0, 0, -0.018))) for x in xs] for y in (0.15, 0.235)]
    q.aberta("Corpo", C("19B5C9"), shape_retalho, frente=onda, para=(0, 0, -1))
    # as alças de corda, com um nó em cada furo
    for s in (-1, 1):
        x = s * 1.05
        tubo(q, "Corpo", azul, [(x + s * 0.02, 0.73, -0.3), (x + s * 0.15, 0.57, -0.24), (x + s * 0.18, 0.46, 0.0), (x + s * 0.15, 0.57, 0.24), (x + s * 0.02, 0.73, 0.3)], 0.058, 5, 2, False, False)
        for z in (-0.3, 0.3):
            q.dome("Corpo", azul, 0.105, 0.11, pos=(x - s * 0.02, 0.74, z), rot=(0, 0, -s * 90), segments=6, rings=2)
    # a tampa grossa, com o rebaixo e o puxador
    tampa = fofa([(0.94, 2.3, 1.54), (1.24, 2.3, 1.54)], 0.28, 0.07, 0.12, n=3, k=2)
    pele(q, "Tampa", tampa + [menor(tampa[-1], 0.16), menor(tampa[-1], 0.22, 1.19)], isopor, pontas=(None, (0, 1.19, 0)), centros=[(0, 1.1, 0)] * 3 + [(0, -4, 0)] * (len(tampa) - 1))
    pele(q, "Tampa", [menor(tampa[0], 0.3, 0.94), menor(tampa[0], 0.32, 0.86)], sombra, pontas=(None, (0, 0.86, 0)), centros=[(0, 1.2, 0)] * 2)
    q.aberta("Tampa", isopor, shape_beira, fora=tampa[0], dentro=menor(tampa[0], 0.3, 0.94), cima=False)
    # o gelo e o peixe que levou o susto
    q.aberta("Dentro", C("6FC3EA"), shape_piso, pontos=quina(1.84, 1.08, 0.66, 0.16, 3))
    sorte = random.Random(5)
    for x, y, z, k in ((-0.66, 0.8, -0.2, 0.46), (-0.52, 0.78, 0.3, 0.42), (0.66, 0.8, -0.16, 0.46), (0.52, 0.78, 0.32, 0.4)):
        gelo(q, (x, y, z), (sorte.uniform(-22, 22), sorte.uniform(0, 90), sorte.uniform(-22, 22)), k)
    p_ = Q(q, (0.0, 0.62, 0.0), (0, 0, -5))
    corpo_, barriga, nadadeira = C("FF7A3C"), C("FFE2A8"), C("F2453D")
    n = 14
    fila = [(0.0, 0.26, 0.22), (0.28, 0.36, 0.29), (0.6, 0.41, 0.32), (0.92, 0.38, 0.3), (1.16, 0.28, 0.23), (1.28, 0.17, 0.15)]
    pele(p_, "Dentro", [[(a * math.sin(2 * math.pi * (i + 0.5) / n), y, -b * math.cos(2 * math.pi * (i + 0.5) / n)) for i in range(n)] for y, a, b in fila],
         lambda i, k: barriga if k in (n - 2, n - 1, 0) and i < 3 else corpo_, pontas=(None, (0, 1.31, 0)))
    for s in (-1, 1):  # os olhos saltados, as nadadeiras para o alto e a crista
        ovo(p_, "Dentro", BRANCO, (s * 0.21, 1.02, -0.24), (0.17, 0.19, 0.15), seg=11, voltas_=5)
        p_.dome("Dentro", TINTA, 0.062, 0.03, pos=(s * 0.2, 1.03, -0.383), rot=(-90, 0, 0), segments=9, rings=1)
        pena(p_, "Dentro", (s * 0.34, 0.5, -0.02), (s * 0.74, 1.12, -0.06), 0.17, 0.045, (s * 0.8, -0.6, 0.0), nadadeira, n=8, cima=(0, 0, -1))
    veste(p_, "Dentro", C("8E2233"), arvore(m, p_, "Dentro"), vira(roda(0.1, 12, oval=1.3), 0, 0.7), 0.02)
    crista = [(0.0, 1.62), (0.13, 1.52), (0.2, 1.3), (0.1, 1.16), (-0.1, 1.16), (-0.2, 1.3), (-0.13, 1.52)]
    p_.prism("Dentro", nadadeira, crista, 0.09, pos=(0, 0, 0.02), plane="XY", bevel=0.02)
    corda = [(-1.22, 0.5, 0.0), (-1.2, 1.0, 0.0), (-1.16, 1.2, 0.0), (-0.98, 1.29, 0.0), (0.0, 1.34, 0.0), (0.98, 1.29, 0.0), (1.16, 1.2, 0.0), (1.2, 1.0, 0.0), (1.22, 0.5, 0.0)]
    q.aberta("Corda", BARBANTE, shape_aneis, aneis=voltas(corda, [0.058] * 9, 6))
    laco_(q, (0, 1.36, 0))
    return m


def arvore(m, q, *rotulos):
    """A superfície desses rótulos no quadro de q (o que foi girado por ele)."""
    pts, faces, volta_ = [], [], q.at.inverted()
    for g in m.groups.values():
        if g["label"] in rotulos:
            base = len(pts)
            g["bm"].verts.index_update()
            pts += [volta_ @ v.co for v in g["bm"].verts]
            faces += [[base + v.index for v in f.verts] for f in g["bm"].faces]
    return BVHTree.FromPolygons(pts, faces)


def pac_ferramenta():
    """9. A caixa de ferramentas vermelha, de metal batido: as duas metades de cima abrem em sanfona e viram bandeja. Dentro, a chave inglesa e o
    encarregado da obra: um pato de borracha de capacete."""
    m = Pacote("PacFerramenta", (1.95, 1.7, 1.25), (0, 2.1, 0), (0, 0.85, 0), (-0.93, 0.8, 0), abre=(0, 0, 1, 158), tampa2=(0.93, 0.8, 0), abre2=(0, 0, 1, -158), dentro=(0, 0.3, 0))
    q = Q(m)
    verm, verm2, aco, preto, amarelo = C("E23A2E"), C("9E1F22"), C("B9C3D2"), C("2B2D3A"), C("FFC02E")
    corpo = fofa([(0.0, 1.78, 1.02), (0.72, 1.84, 1.1), (0.8, 1.9, 1.16)], 0.18, 0.1, n=3)
    pele(q, "Corpo", corpo, lambda i, k: verm, pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", corpo[-1], 0.2, aco, verm2, parede=0.07, material="Metal")
    # o friso amassado e as cantoneiras de aço
    f = Q(q, (0, 0.38, -0.531), (3.7, 0, 0))
    desenho(f, "Corpo", verm2, ret(1.44, 0.44, 0.12, 3), fora=0.012)
    desenho(f, "Corpo", verm, ret(1.34, 0.34, 0.09, 3), fora=0.024)
    for x in (-0.56, 0.56):
        f.dome("Corpo", aco, 0.05, 0.035, pos=(x, 0.0, -0.022), rot=(-90, 0, 0), segments=8, rings=1, **METAL)
    desenho(f, "Corpo", amarelo, engrenagem(0.15, 8), fora=0.036)
    desenho(f, "Corpo", verm, roda(0.055, 10), fora=0.046)
    # as metades de cima, ocas: a bandeja, meia alça, o fecho e o que vai preso nela (aparece quando vira)
    for s, label in ((-1, "Tampa"), (1, "Tampa2")):
        def meia(y, w, d, r=0.17, x0=0.004):
            arco = [(w - r + r * math.sin(math.pi / 6 * i), -d / 2 + r - r * math.cos(math.pi / 6 * i)) for i in range(4)]
            return [(s * x, y, z) for x, z in [(x0, -d / 2)] + arco + [(x, -z) for x, z in arco[::-1]] + [(x0, d / 2)]]
        aneis = [meia(0.8, 0.95, 1.16), meia(1.05, 0.95, 1.15), meia(1.2, 0.92, 1.0, 0.2), meia(1.31, 0.84, 0.72, 0.22), meia(1.355, 0.72, 0.4, 0.18)]
        pele(q, label, aneis, verm, pontas=(None, (s * 0.3, 1.36, 0)))
        b = menor(aneis[0], 0.06)
        q.aberta(label, aco, shape_beira, fora=aneis[0], dentro=b, cima=False, **METAL)
        q.aberta(label, verm2, shape_aneis, aneis=[b, [(x, 1.02, z) for x, _, z in menor(b, 0.03)]], tampa1=True, dentro=True)
        x = s * 0.055
        for lado in (-1, 1):
            tubo(q, label, aco, [(x, 1.25, lado * 0.35), (x, 1.52, lado * 0.37), (x, 1.6, lado * 0.25)], 0.05, 5, 1, False, False, "Metal")
        pele(q, label, [[(x + s * 0.03 + 0.085 * math.cos(2 * math.pi * i / 7), 1.6 + r * math.sin(2 * math.pi * i / 7), z) for i in range(7)]
                        for z, r in ((-0.29, 0.08), (-0.22, 0.1), (0.22, 0.1), (0.29, 0.08))], preto,
             pontas=((x, 1.6, -0.32), (x, 1.6, 0.32)))
        q.box(label, amarelo, (0.19, 0.3, 0.08), pos=(s * 0.34, 0.84, -0.585), bevel=0.035, **METAL)
        t = Q(q, (s * 0.46, 1.02, 0), (180, 0, 0))
        if s < 0:  # a chave de fenda numa bandeja, a fita isolante na outra
            t.limb(label, amarelo, (0.02, 0.11, -0.36), (0.02, 0.11, -0.02), 0.09, segments=7, rings=1)
            t.limb(label, aco, (0.02, 0.11, 0.02), (0.02, 0.11, 0.4), 0.035, segments=5, rings=1, **METAL)
        else:
            t.torus(label, C("3D7BE0"), 0.17, 0.075, pos=(0.0, 0.07, 0.0), segments=10, tube_segments=4)
        for z in (-1, 1):  # o parafuso da dobradiça
            q.dome("Corpo", aco, 0.075, 0.04, pos=(s * 0.7, 0.71, z * 0.548), rot=(z * 90, 0, 0), segments=8, rings=1, **METAL)
    # a chave inglesa em pé
    c = Q(q, (-0.46, 0.42, 0.12), (6, 14, 14))
    pele(c, "Dentro", [[(x * w, y, z * g) for x, z in roda(1, 9)] for y, w, g in ((0.0, 0.12, 0.06), (0.5, 0.1, 0.06), (0.95, 0.13, 0.07))], C("2D74D6"), pontas=((0, -0.02, 0), None))
    boca_ = [(-0.13, 0.0), (0.13, 0.0), (0.3, 0.18), (0.33, 0.4), (0.2, 0.62), (0.12, 0.56), (0.16, 0.34), (0.0, 0.24), (-0.16, 0.34), (-0.12, 0.56), (-0.2, 0.62), (-0.33, 0.4), (-0.3, 0.18)]
    c.prism("Dentro", aco, vira(boca_, 0, 0.92, -8), 0.17, plane="XY", bevel=0.035, **METAL)
    c.cylinder("Dentro", amarelo, 0.16, 0.075, pos=(0.02, 1.04, -0.02), rot=(0, 0, 82), segments=9, bevel=0.0, **METAL)  # a rosca que aperta
    pato(Q(q, (0.28, 0.52, -0.06), (0, 24, 0), (0.86, 0.86, 0.86)))
    laco_(q, (0, 1.72, 0.0), 0.5)
    return m


def engrenagem(r, dentes):
    out = []
    for i in range(dentes):
        a = 2 * math.pi * i / dentes
        for g, k in ((-0.26, 0.74), (-0.17, 1.0), (0.17, 1.0), (0.26, 0.74)):
            out.append((r * k * math.cos(a + g), r * k * math.sin(a + g)))
    return out


def pato(q):
    """O pato de borracha de capacete azul: boia, bico e cara de quem fiscaliza."""
    amarelo, bico, azul = C("FFD21F"), C("FF7F27"), C("2F6FE0")
    n = 14
    pele(q, "Dentro", [[(a * math.sin(2 * math.pi * i / n), y + 0.2 * max(0, math.cos(2 * math.pi * i / n)) ** 3 * lev,
                         0.06 + b * math.cos(2 * math.pi * i / n) * (1.0 if math.cos(2 * math.pi * i / n) > 0 else 0.86)) for i in range(n)]
                       for y, a, b, lev in ((0.0, 0.32, 0.4, 0), (0.14, 0.46, 0.58, 0.4), (0.34, 0.47, 0.6, 1.0), (0.5, 0.34, 0.42, 0.8))], amarelo, pontas=((0, -0.03, 0), (0, 0.6, 0)))
    ovo(q, "Dentro", amarelo, (0, 0.82, -0.16), (0.34, 0.33, 0.33), seg=13, voltas_=6)
    for s in (-1, 1):
        pena(q, "Dentro", (s * 0.42, 0.34, -0.1), (s * 0.52, 0.46, 0.44), 0.15, 0.06, (0, 1, 0.2), C("F2B90F"), n=6, cima=(s, 0, 0))
        q.dome("Dentro", TINTA, 0.062, 0.03, pos=(s * 0.14, 0.86, -0.455), rot=(-90, s * -16, 0), scale=(1, 1, 1.25), segments=9, rings=1)
        q.dome("Dentro", BRANCO, 0.022, 0.012, pos=(s * 0.14 - 0.018, 0.895, -0.48), rot=(-90, s * -16, 0), segments=5, rings=1)
    pele(q, "Dentro", [[(a * math.cos(2 * math.pi * i / 10), 0.74 + b * math.sin(2 * math.pi * i / 10), z) for i in range(10)]
                       for z, a, b in ((-0.42, 0.13, 0.07), (-0.56, 0.17, 0.055), (-0.66, 0.13, 0.035))], bico, pontas=(None, (0, 0.74, -0.69)))
    # o capacete da obra
    pele(q, "Dentro", [redonda(r, y, 13, z=-0.15) for r, y in ((0.44, 0.96), (0.42, 1.01), (0.34, 1.02), (0.3, 1.17), (0.18, 1.27))], azul, pontas=((0, 0.96, -0.15), (0, 1.3, -0.15)))
    pele(q, "Dentro", [[(x, y, z) for x, y in ((-0.05, yy - 0.05), (0.05, yy - 0.05), (0.05, yy + 0.035), (-0.05, yy + 0.035))]
                       for yy, z in ((1.04, -0.5), (1.2, -0.38), (1.3, -0.15), (1.2, 0.08), (1.04, 0.2))], azul, pontas=((0, 1.04, -0.5), (0, 1.04, 0.2)))


def figura_xy(w, h, z, r, n=4, cx=0.0, cy=0.0):
    """Uma volta em pé, de cantos redondos, na profundidade z."""
    return [(cx + x, cy + y, z) for x, y in ret(w, h, r, n)]


def pac_bau():
    """10. O baú do pirata: madeira velha de duas cores, cintas de latão, cadeado, uma estrela-do-mar que veio junto e a ponta de uma meia escapando.
    Dentro, em cima das moedas, a meia: listrada, furada no dedão."""
    m = Pacote("PacBau", (2.3, 1.6, 1.5), (0, 2.12, 0), (0, 0.95, 0), (0, 0.86, 0.66), abre=(1, 0, 0, 106), dentro=(0, 0.6, 0))
    q = Q(m)
    pau, pau2, sulco, latao, forro = C("9A5528"), C("864619"), C("54280F"), C("E3AE3E"), C("8E1F3C")
    LATAO = ("Corpo", latao, "Metal")
    # o corpo em três tábuas, mais estreito no pé
    alturas = [(0.0, 0.0), (0.1, 0.0), (0.27, 0.0), (0.285, -0.05), (0.3, 0.0), (0.56, 0.0), (0.575, -0.05), (0.59, 0.0), (0.86, 0.0)]
    voltas_ = [quina(2.0 + 0.2 * y / 0.86 + f - (0.14 if i == 0 else 0), 1.18 + 0.18 * y / 0.86 + f - (0.14 if i == 0 else 0), y, 0.12, 2) for i, (y, f) in enumerate(alturas)]
    pele(q, "Corpo", voltas_, lambda i, k: sulco if i in (2, 3, 5, 6) else pau2 if i == 4 else pau, pontas=((0, 0, 0), None))
    boca_oca(q, "Corpo", voltas_[-1], 0.3, LATAO, sulco, parede=0.09, material="Metal", leve=True)
    corpo = casco(m, "Corpo")
    # a tampa roliça: tábuas de duas cores, as pontas arredondadas e o forro de veludo por baixo
    n = 12

    def arco(x, k):
        return [(x, 0.87 + (0.62 * k - (1 - k) * 0.1) * math.sin(math.pi * i / n) ** 0.9, -0.71 * k * math.cos(math.pi * i / n)) for i in range(n + 1)]
    pele(q, "Tampa", [arco(-1.08, 1.0), arco(1.08, 1.0)], lambda i, k: forro if k == n else pau if (k // 2) % 2 else pau2, centros=[(0, 1.05, 0)] * 2)
    for s in (-1, 1):  # as pontas, de uma tábua só
        pele(q, "Tampa", [arco(s * x, k) for x, k in ((1.08, 1.0), (1.135, 0.96), (1.16, 0.86))], pau2, pontas=(None, (s * 1.165, 1.12, 0)), centros=[(0, 1.05, 0)] * 3)
    # as cintas de latão com rebites
    for s in (-1, 1):
        for x0, larg in ((0.72, 0.12), (1.02, 0.07)):
            linhas = []
            for i in range(8):
                a = math.pi * i / 7
                y, z = 0.885 + 0.645 * math.sin(a) ** 0.9, -0.745 * math.cos(a)
                fila = [(s * x0 - larg, y - 0.03 * math.sin(a), z * 0.96), (s * x0 - larg * 0.8, y, z), (s * x0 + larg * 0.8, y, z), (s * x0 + larg, y - 0.03 * math.sin(a), z * 0.96)]
                linhas.append(fila if x0 < 1 else fila[1:] if s > 0 else fila[:3])
            linhas.insert(0, [(x, 0.872, -0.68) for x, _, _ in linhas[0]])
            q.aberta("Tampa", latao, shape_retalho, frente=linhas, para=(0, 1, 0), material="Metal")
        cinta = [[tuple(bate(corpo, (s * 0.72 + dx, y, -9), (0, 0, 1)) + Vector((0, 0, -f))) for dx, f in ((-0.12, 0.0), (-0.095, 0.034), (0.095, 0.034), (0.12, 0.0))] for y in (0.05, 0.42, 0.86)]
        q.aberta("Corpo", latao, shape_retalho, frente=cinta, para=(0, 0, -1), material="Metal")
        for y in (0.16, 0.43, 0.71):
            q.dome("Corpo", C("FFD873"), 0.05, 0.034, pos=(s * 0.72, y, -0.628 - 0.105 * y), rot=(-90, 0, 0), segments=7, rings=1, **METAL)
        for a in (0.42, 0.95):
            q.dome("Tampa", C("FFD873"), 0.05, 0.034, pos=(s * 0.72, 0.885 + 0.645 * math.sin(a) ** 0.9, -0.745 * math.cos(a)), rot=(-90 + math.degrees(a) * 0.9, 0, 0), segments=7, rings=1, **METAL)
    # o fecho e o cadeado gordo
    f = Q(q, (0, 0.95, -0.7), (8, 0, 0))
    f.aberta("Tampa", latao, shape_aneis, aneis=[figura_xy(w, w, z, 0.08, 2) for w, z in ((0.36, 0.0), (0.36, -0.04), (0.29, -0.07))], tampa1=True, material="Metal")
    q.sweep("Tampa", C("AEB7C6"), [(-0.11, 0.62, -0.79), (-0.11, 0.8, -0.8), (0.0, 0.88, -0.8), (0.11, 0.8, -0.8), (0.11, 0.62, -0.79)], 0.042, segments=5, caps=False, **METAL)
    corpo_ = [figura_xy(w, h, z, 0.13, 2, 0, 0.51) for w, h, z in ((0.34, 0.28, -0.68), (0.42, 0.36, -0.73), (0.42, 0.36, -0.86), (0.34, 0.28, -0.91))]
    q.aberta("Tampa", C("F2B93B"), shape_aneis, aneis=corpo_, tampa0=True, tampa1=True, material="Metal")
    desenho(q, "Tampa", sulco, vira(roda(0.05, 9), 0, 0.03), (0, 0.51, -0.905))
    desenho(q, "Tampa", sulco, [(-0.02, 0.02), (0.02, 0.02), (0.042, -0.1), (-0.042, -0.1)], (0, 0.51, -0.905), fora=0.016)
    # a estrela-do-mar agarrada na madeira
    e, coral = Q(q, (-0.36, 0.4, -0.665), (-6, 0, 14)), C("FF6F4E")
    ponta_ = [(r * math.sin(math.pi * i / 5), r * math.cos(math.pi * i / 5)) for i, r in enumerate((0.27, 0.115) * 5)]
    fora_ = []
    for (x, y), (x1, y1) in zip(ponta_, ponta_[1:] + ponta_[:1]):
        fora_ += [(x, y)] if math.hypot(x, y) < 0.2 else [(x * 0.96 - y * 0.12, y * 0.96 + x * 0.12), (x * 0.96 + y * 0.12, y * 0.96 - x * 0.12)]
    e.aberta("Corpo", coral, shape_aneis, aneis=[[(x, y, 0.02) for x, y in fora_], [(x * 0.92, y * 0.92, -0.05) for x, y in fora_], [(x * 0.3, y * 0.3, -0.1) for x, y in fora_]], tampa1=True)
    for i in range(5):
        a = 2 * math.pi * i / 5
        desenho(e, "Corpo", C("FFC9A3"), vira(roda(0.022, 6), 0.13 * math.sin(a), 0.13 * math.cos(a)), (0, 0, -0.082))
    # a ponta da meia que ficou para fora
    meia_, faixa, dedo = C("18A8A2"), C("FFF0D2"), C("E8483F")
    ponta = [(0.44, 0.88, -0.6), (0.44, 0.88, -0.74), (0.45, 0.8, -0.81), (0.46, 0.66, -0.825), (0.47, 0.56, -0.81)]
    gomos(q, "Corpo", [faixa, dedo], ponta, [0.1, 0.13, 0.135, 0.14, 0.13], 7, 1.02, 1.0)
    # as moedas
    ouro, ouro2 = C("FFC42E"), C("F09A1A")
    q.dome("Dentro", ouro2, 1.0, pos=(0, 0.54, 0), scale=(1.0, 0.34, 0.56), segments=12, rings=2)
    sorte = random.Random(12)
    for x, z, y, gx, gz in ((-0.72, -0.32, 0.78, -26, 14), (-0.36, -0.44, 0.84, -36, 4), (0.08, -0.47, 0.84, -42, -6), (0.74, -0.34, 0.8, -28, -14)):
        d = Q(q, (x, y, z), (gx, sorte.uniform(0, 60), gz))
        pele(d, "Dentro", [redonda(r, yy, 10) for r, yy in ((0.215, -0.03), (0.215, 0.03), (0.15, 0.022))],
             lambda i, k: ouro if i != 1 else C("FFE07A"), pontas=(None, (0, 0.022, 0)), centros=[(0, -0.5, 0)] * 3)
    # a meia em pé: o cano, o calcanhar vermelho, o pé e o dedão furado
    linha, raios = curve([(0.44, 2.0, 0.04), (0.44, 1.7, 0.04), (0.42, 1.4, 0.02), (0.32, 1.13, 0.0), (0.04, 1.02, -0.05), (-0.24, 1.05, -0.1), (-0.46, 1.1, -0.15)],
                         [0.225, 0.205, 0.2, 0.25, 0.235, 0.24, 0.225], 2)
    aneis = voltas(linha, raios, 9)
    fim, quase = Vector(linha[-1]), Vector(linha[-2])
    t = (fim - quase).normalized()
    aneis += [[tuple(fim + t * d_ + (Vector(p_) - fim) * k_) for p_ in aneis[-1]] for d_, k_ in ((0.11, 0.82), (0.18, 0.45))]
    cores = (dedo, faixa, meia_, faixa, meia_, dedo, dedo, meia_, faixa, meia_, dedo, dedo, dedo, dedo)
    pele(q, "Dentro", aneis, lambda i, k: cores[min(i, len(cores) - 1)], pontas=(None, tuple(fim + t * 0.2)), centros=[tuple(sum((Vector(p_) for p_ in a_), Vector()) / 9) for a_ in aneis])
    pele(q, "Dentro", [aneis[0], [tuple(Vector(linha[0]) + (Vector(p_) - Vector(linha[0])) * 0.7) for p_ in aneis[0]]], dedo, centros=[(0.44, 0, 0.04)] * 2)
    q.aberta("Dentro", C("0C5F62"), shape_aneis, aneis=[[tuple(Vector(linha[0]) + (Vector(p_) - Vector(linha[0])) * 0.7 + Vector((0, d_, 0))) for p_ in aneis[0]] for d_ in (0, -0.25)],
             tampa1=True, dentro=True)
    arv = casco(m, "Dentro", cores=[dedo, meia_, faixa])
    cola(q, "Dentro", C("4A1210"), arv, [(-0.42 + 0.15 * k * math.cos(math.pi * i / 5), 1.09 + 0.115 * k * math.sin(math.pi * i / 5))
                                         for i, k in enumerate((1.0, 0.9, 1.06, 0.94, 1.0, 1.08, 0.92, 1.05, 0.9, 1.04))], fora=0.026, simples=True)
    amarra(q, (1.24, 0.94, 0.78, 0.08), 1.56, lados="x", larg=(0.45, 0.91), n=5)  # desce pela ponta da tampa e segue até o pé
    return m


def pac_cofre():
    """11. O cofre gordinho: quatro pés, moldura e botão de ouro, rebites. A porta cai para a frente e, lá dentro, tem outro cofre: igual, só que menor."""
    m = Pacote("PacCofre", (2.0, 2.0, 1.8), (0, 2.56, 0), (0, 1.05, -0.7), (0, 0.42, -0.72), abre=(1, 0, 0, -88), dentro=(0, 0.45, 0.0))
    q = Q(m)
    casca_, casca2, porta, aro, veludo = C("5A5C9E"), C("41427A"), C("8C97D2"), C("F4B63A"), C("B5284A")
    y0 = 1.06

    def cofre(c, label, w, h, d, cy, n, oco):
        # o corpo fofo (oco: com a boca aberta na frente)
        r = 0.25 * w
        lados = ((0.6, 0.5, 0.6), (0.84, 0.46, 0.88), (0.96, 0.36, 0.98), (1.0, 0.18, 1.0), (1.0, -0.2, 1.0), (0.96, -0.35, 0.98), (0.88, -0.425, 0.92))
        lados = lados if oco else (lados[1], lados[2], lados[4], lados[6])
        c.aberta(label, casca_, shape_aneis, aneis=[figura_xy(w * k, h * k + (w - h) * (1 - k) * 0.4, z * d, r * kr, n, 0, cy) for k, z, kr in lados], tampa0=True, tampa1=not oco)
        return figura_xy(w * 0.88, h * 0.88 + (w - h) * 0.12 * 0.4, -0.425 * d, r * 0.92, n, 0, cy)

    beira = cofre(q, "Corpo", 1.92, 1.82, 1.62, y0, 5, True)
    frente_ = [beira, figura_xy(1.54, 1.44, -0.715, 0.37, 5, 0, y0), figura_xy(1.42, 1.32, -0.66, 0.32, 5, 0, y0)]
    pele(q, "Corpo", frente_, aro, material="Metal", centros=[(0, y0, 3)] * 3)
    q.aberta("Corpo", veludo, shape_aneis, aneis=[frente_[-1], figura_xy(1.36, 1.26, 0.5, 0.3, 5, 0, y0)], tampa1=True, dentro=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            pele(q, "Corpo", [redonda(r, y, 9, sx * 0.6, sz * 0.4) for r, y in ((0.13, 0.0), (0.17, 0.04), (0.15, 0.24))], casca2, pontas=((sx * 0.6, 0, sz * 0.4), None))
    # a porta: a moldura escura, o miolo claro, os rebites e, por dentro, o painel e os pinos da tranca
    q.aberta("Tampa", casca2, shape_aneis, aneis=[figura_xy(w, h, z, r, 4, 0, y0)
                                                  for w, h, z, r in ((1.4, 1.3, -0.62, 0.32), (1.46, 1.36, -0.73, 0.34), (1.4, 1.3, -0.82, 0.32), (1.2, 1.1, -0.83, 0.27))], tampa0=True)
    q.aberta("Tampa", porta, shape_aneis, aneis=[figura_xy(w, h, z, r, 4, 0, y0) for w, h, z, r in ((1.2, 1.1, -0.83, 0.27), (1.1, 1.0, -0.86, 0.24))], tampa1=True)
    desenho(q, "Tampa", porta, ret(1.12, 1.02, 0.24, 3), (0, y0, -0.62), (0, 180, 0), fora=0.012)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q.dome("Tampa", aro, 0.055, 0.04, pos=(sx * 0.44, y0 + sy * 0.39, -0.86), rot=(-90, 0, 0), segments=8, rings=1, **METAL)
    # o botão giratório, com os risquinhos e a pega
    d = Q(q, (0.0, y0, -0.858), (-90, 0, 0))
    pele(d, "Tampa", [redonda(r, y, 18) for r, y in ((0.37, 0.0), (0.37, 0.05), (0.33, 0.085), (0.21, 0.085), (0.2, 0.15), (0.16, 0.18))],
         lambda i, k: BRANCO if i == 2 else ("Tampa", aro, "Metal"), pontas=(None, (0, 0.18, 0)), centros=[(0, -0.5, 0)] * 6)
    for i in range(10):
        b, w = Q(d, (0, 0.092, 0), (0, 36 * i, 0)), 0.03 if i == 0 else 0.015
        b.aberta("Tampa", C("E8372F") if i == 0 else casca2, shape_piso, pontos=[(-w, 0, 0.23), (w, 0, 0.23), (w, 0, 0.315), (-w, 0, 0.315)])
    d.box("Tampa", C("FFDF8A"), (0.075, 0.075, 0.33), pos=(0, 0.2, 0), rot=(0, 28, 0), bevel=0.025, **METAL)
    # o de dentro: a mesma coisa, pequena
    c = Q(q, (0.0, 0.46, -0.16), (0, 12, 0))
    cofre(c, "Dentro", 0.94, 0.88, 0.76, 0.5, 4, False)
    c.aberta("Dentro", aro, shape_aneis, aneis=[figura_xy(0.8, 0.74, -0.3, 0.2, 4, 0, 0.5), figura_xy(0.74, 0.68, -0.36, 0.18, 4, 0, 0.5)], tampa1=True, material="Metal")
    c.aberta("Dentro", porta, shape_aneis, aneis=[figura_xy(0.64, 0.58, -0.35, 0.15, 4, 0, 0.5), figura_xy(0.58, 0.52, -0.4, 0.13, 4, 0, 0.5)], tampa1=True)
    d = Q(c, (0.0, 0.5, -0.4), (-90, 0, 0))
    pele(d, "Dentro", [redonda(r, y, 12) for r, y in ((0.18, 0.0), (0.17, 0.04), (0.09, 0.045), (0.08, 0.11))],
         lambda i, k: BRANCO if i == 1 else ("Dentro", aro, "Metal"), pontas=(None, (0, 0.11, 0)), centros=[(0, -0.5, 0)] * 4)
    for sx in (-1, 1):
        c.dome("Dentro", casca2, 0.09, 0.12, pos=(sx * 0.29, 0.1, -0.2), rot=(180, 0, 0), segments=8, rings=2)
    amarra(q, (1.4, 1.0, 0.5, 0.24), 2.0, lados="x", larg=(0.45, 0.86))
    return m


def cetim(q, label, linha, larguras, gross, lado, cores, corte=0.0):
    """Uma fita de cetim gorda pela linha: por fora uma cor, por dentro outra e o vivo dourado nas duas beiradas. larguras: a meia largura em cada ponto;
    corte: a ponta cortada em viés."""
    ps, aneis = [Vector(p) for p in linha], []
    fora_, dentro_, vivo = cores
    for i, p in enumerate(ps):
        t = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
        l = (Vector(lado) - t * t.dot(Vector(lado))).normalized()
        f, w, c = t.cross(l).normalized(), larguras[i], corte if i == len(ps) - 1 else 0.0
        aneis.append([tuple(p + l * a * w + f * b + t * a * c) for a, b in ((-1.0, 0.0), (-0.86, gross), (0.86, gross), (1.0, 0.0), (0.86, -gross), (-0.86, -gross))])
    pele(q, label, aneis, lambda i, k: fora_ if k == 1 else dentro_ if k == 4 else vivo)
    if corte:
        q.aberta(label, vivo, shape_chapa, pontos=aneis[-1], para=ps[-1] - ps[-2])


def pac_dourado():
    """12. A última do dia, e a mais bonita: a caixa de ouro estufada, a saia de babado cor de vinho, a fita de cetim com vivo dourado e um laço enorme.
    A tampa sobe com o laço; de dentro pula uma estrela na mola."""
    m = Pacote("PacDourado", (2.3, 2.9, 2.3), (0, 2.98, 0), (0, 1.5, 0), (0, 1.52, 0), voa=(1.0, 0.86, 1.72, -62, 16, 6), dentro=(0, 0.3, 0))
    q = Q(m)
    ouro, luz = C("F9B729"), C("FFE48C")
    vinho, vinho2, vivo = C("A8163F"), C("6B0B2A"), C("FFD25E")
    # os pés de bola, o rodapé e o corpo estufado
    for sx in (-1, 1):
        for sz in (-1, 1):
            pele(q, "Corpo", [redonda(r, y, 7, sx * 0.7, sz * 0.7) for r, y in ((0.1, 0.012), (0.175, 0.12), (0.14, 0.25))], vivo, pontas=((sx * 0.7, 0.0, sz * 0.7), None), material="Metal")
    corpo = [quina(w, w, y, r, 3) for w, y, r in ((1.7, 0.2, 0.26), (1.9, 0.25, 0.3), (1.88, 0.36, 0.3), (1.68, 0.4, 0.28))]
    pele(q, "Corpo", corpo, vivo, pontas=((0, 0.2, 0), None), material="Metal")
    lados_ = [quina(w, w, y, 0.3, 4) for w, y in ((1.72, 0.39), (1.84, 0.72), (1.85, 1.14), (1.76, 1.5))]
    pele(q, "Corpo", lados_, ouro)
    boca_oca(q, "Corpo", lados_[-1], 0.5, vivo, vinho2, parede=0.09, leve=True)
    # a fita de cetim nas quatro faces, as estrelas e os pontinhos
    for g in range(4):
        f = Q(q, (0, 0, 0), (0, 90 * g, 0))
        arv = arvore(m, f, "Corpo")
        linhas = [[tuple(bate(arv, (x, y, -9), (0, 0, 1)) + Vector((0, 0, -k))) for x, k in ((-0.21, 0.0), (-0.17, 0.045), (0.17, 0.045), (0.21, 0.0))] for y in (0.42, 0.72, 1.14, 1.46)]
        for a, cor in ((0, vivo), (1, vinho), (2, vivo)):
            f.aberta("Corpo", cor, shape_retalho, frente=[l[a:a + 2] for l in linhas], para=(0, 0, -1))
        for x, y, r in () if g == 2 else ((-0.55, 1.1, 0.13), (0.54, 0.7, 0.13), (-0.5, 0.6, 0.055), (0.62, 1.14, 0.055), (0.36, 1.0, 0.045), (-0.36, 0.86, 0.045)):
            veste(f, "Corpo", luz, arv, vira(estrela(r, 0.52) if r > 0.1 else roda(r, 5), x, y, 12), 0.02)
    # a tampa: o babado de vinho, a beirada roliça e o tampo estufado
    fino, n = [], 48
    base = quina(2.02, 2.02, 1.5, 0.36, 5)
    comp = [0.0]
    for a, b in zip(base, base[1:] + base[:1]):
        comp.append(comp[-1] + (Vector(b) - Vector(a)).length)
    for i in range(n):
        alvo = comp[-1] * i / n
        k = max(j for j in range(len(base)) if comp[j] <= alvo + 1e-9)
        fino.append(Vector(base[k]).lerp(Vector(base[(k + 1) % len(base)]), (alvo - comp[k]) / max(comp[k + 1] - comp[k], 1e-6)))
    q.aberta("Tampa", vinho, shape_aneis, aneis=[[(p.x * 1.03, 1.31 - 0.085 * abs(math.sin(math.pi * i / 4)), p.z * 1.03) for i, p in enumerate(fino)], [(p.x * 1.02, 1.52, p.z * 1.02) for p in fino]])
    q.aberta("Tampa", vinho2, shape_aneis, aneis=[[(p.x * 1.02, 1.31 - 0.085 * (i % 2), p.z * 1.02) for i, p in enumerate(fino[::2])], [(p.x * 1.01, 1.51, p.z * 1.01) for p in fino[::2]]],
             dentro=True)
    topo = [quina(w, w, y, r, 4) for w, y, r in ((2.04, 1.5, 0.37), (2.13, 1.545, 0.4), (2.13, 1.645, 0.4), (2.02, 1.7, 0.37), (1.6, 1.772, 0.3))]
    pele(q, "Tampa", topo, lambda i, k: ("Tampa", vivo, "Metal") if i < 3 else ouro, pontas=(None, (0, 1.84, 0)), centros=[(0, 1.2, 0)] * 5)
    q.aberta("Tampa", vinho2, shape_piso, pontos=quina(2.02, 2.02, 1.5, 0.36, 2), cima=False)
    for g in range(4):  # a fita cruzada no tampo
        f = Q(q, (0, 0, 0), (0, 90 * g, 0))
        perfil = [(1.5, -1.05), (1.6, -1.12), (1.748, -1.0), (1.88, -0.1)]
        for a, b, cor in (((-0.21, -0.02), (-0.17, 0.02), vivo), ((-0.17, 0.02), (0.17, 0.02), vinho), ((0.17, 0.02), (0.21, -0.02), vivo)):
            f.aberta("Tampa", cor, shape_retalho, frente=[[(x, y + k, z - k) for x, k in (a, b)] for y, z in perfil], para=(0, 1, -1))
    # o laço enorme: duas alças de cetim, duas pontas cortadas em viés, o nó e o broche
    centro, cores = Vector((0, 1.93, 0)), (vinho, vinho2, vivo)
    for s in (-1, 1):
        linha, larg = curve([(s * 0.08, 0.02, 0), (s * 0.4, 0.4, 0), (s * 0.84, 0.63, 0), (s * 1.17, 0.5, 0), (s * 1.15, 0.16, 0), (s * 0.7, -0.03, 0), (s * 0.08, -0.05, 0)],
                            [0.13, 0.28, 0.37, 0.39, 0.37, 0.28, 0.13], 2)
        cetim(q, "Tampa", [tuple(Vector(p) + centro) for p in linha], larg, 0.03, (0, 0, s), cores)
        linha, larg = curve([(s * 0.06, -0.02, -0.1), (s * 0.4, 0.05, -0.44), (s * 0.72, -0.06, -0.8), (s * 0.86, -0.36, -1.12), (s * 0.94, -0.7, -1.2)], [0.1, 0.17, 0.21, 0.22, 0.24], 1)
        cetim(q, "Tampa", [tuple(Vector(p) + centro) for p in linha], larg, 0.025, (0.8, 0, s * -0.5), cores, 0.1)
    ovo(q, "Tampa", vinho, tuple(centro + Vector((0, 0.02, 0))), (0.25, 0.23, 0.26), seg=8, voltas_=4)
    b = Q(q, tuple(centro + Vector((0, 0.04, -0.25))), (-8, 0, 0))
    b.aberta("Tampa", vivo, shape_aneis, aneis=[[(x * k, y * k, z) for x, y in estrela(0.21, 0.56)] for k, z in ((1.0, 0.06), (1.0, -0.03), (0.7, -0.075))], tampa1=True, material="Metal")
    laco_(q, tuple(centro + Vector((0, 0.24, 0))), 0.72, vivo, 0.055, 5, pontas=False)  # o cordão de ouro
    # a estrela na mola
    mola = [(0.22 * math.cos(2 * math.pi * i / 8), 0.52 + 1.36 * i / 17, 0.22 * math.sin(2 * math.pi * i / 8)) for i in range(18)]
    q.aberta("Dentro", C("DDE4F0"), shape_aneis, aneis=voltas(mola, [0.045] * 18, 3), material="Metal")
    e = Q(q, (0, 2.26, 0), (-6, 0, 8), (1.1, 1.1, 1.1))
    pontas_ = []
    for i in range(5):
        a = 2 * math.pi * i / 5
        for g, r in ((-0.09, 0.56), (0.09, 0.56), (math.pi / 5, 0.33)):
            pontas_.append((r * math.sin(a + g), r * math.cos(a + g)))
    e.aberta("Dentro", ouro, shape_aneis, aneis=[[(x * k, y * k, z) for x, y in pontas_] for k, z in ((0.6, 0.17), (0.96, 0.08), (0.96, -0.08), (0.6, -0.17))], tampa0=True, tampa1=True)
    for s in (-1, 1):
        e.dome("Dentro", TINTA, 0.06, 0.03, pos=(s * 0.13, 0.05, -0.165), rot=(-90, 0, 0), scale=(1, 1, 1.35), segments=9, rings=1)
        e.dome("Dentro", BRANCO, 0.022, 0.012, pos=(s * 0.13 - 0.018, 0.085, -0.193), rot=(-90, 0, 0), segments=5, rings=1)
        desenho(e, "Dentro", C("FF7C5C"), vira(roda(0.05, 8), s * 0.23, -0.05), (0, 0, -0.165))
    desenho(e, "Dentro", C("8E2233"), [(-0.09, -0.05), (0.09, -0.05), (0.07, -0.115), (0.0, -0.145), (-0.07, -0.115)], (0, 0, -0.168))
    return m


def assenta(m):
    """A tampa que voa termina encostada no chão: a altura sai do desenho."""
    d = DADOS.get(m.name)
    if d and d["Rest"]:
        baixo = min((aberto(m)["Tampa"] @ v.co).y for g in m.groups.values() if g["label"] == "Tampa" for v in g["bm"].verts)
        x, y, z, *giro = d["Rest"]
        d["Rest"] = (x, round(y - baixo + 0.02, 3), z, *giro)
    return m


def build():
    return [assenta(m) for m in (pombo(), pac_pao(), pac_sapato(), pac_biscoito(), pac_sorvete(), pac_pizza(), pac_marmita(), pac_fragil(), pac_isopor(), pac_ferramenta(),
                                 pac_bau(), pac_cofre(), pac_dourado())]


if __name__ == "__main__":
    lp.run(build)
