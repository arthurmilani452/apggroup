"""O pombo-correio e as doze embalagens dos presentes do dia. A origem de cada um é o chão, no meio; a frente para -Z. E é a esquerda DELE (-X), D a direita
(+X).

  PomboCorreio    o carteiro mais cansado da avenida: gordinho, de quepe torto e bolsa de couro. Desenhado em pé e de asas ABERTAS para os lados (as
                  contas do jogo dobram); a pálpebra, desenhada fechada

  rótulo          o que é                                        como mexe (graus; o sinal que o jogo usa)
  Corpo           tronco, pescoço e a alça da bolsa              sobe, desce, inclina
  Cabeca          cabeça, bico de cima, olhos ABERTOS e quepe    X positivo olha para cima; Y positivo olha para a esquerda dele
  Bico            o bico de baixo, desenhado fechado             abre em X NEGATIVO (até BICO_ABRE)
  OlhoE, OlhoD    as pálpebras, desenhadas FECHADAS              abrem em X POSITIVO (OLHO_ABRE)
  AsaE, AsaD      o braço da asa, pivô no ombro                  bate em Z; dobrada: DOBRADA
  PontaE, PontaD  a mão da asa, pivô no pulso                    vai junto com a asa; dobra em Y
  Rabo            o leque de penas, pivô na raiz                 sobe em X negativo
  PeE, PeD        a perna e os dedos, pivô no quadril            X positivo leva o pé para a frente
  Solto           a bolsa com a carta, pivô onde a alça prende   balança

Rodar: python3 avenida/art/blender/build_all.py Pacotes"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from Caes import BOCA, BRANCO, OURO, TINTA, VERMELHO, casco, deitada, em_pe, na_bola, olho, pele  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, shape_pano, shape_retalho  # noqa: E402

BICO_ABRE = -34
METAL = dict(material="Metal")
PAI = {"Corpo": None, "Bico": "Cabeca", "OlhoE": "Cabeca", "OlhoD": "Cabeca", "PontaE": "AsaE", "PontaD": "AsaD"}  # os outros vão com o Corpo
DOBRADA = {"AsaE": [("Y", 6), ("X", -23), ("Z", 68)], "AsaD": [("Y", -6), ("X", -23), ("Z", -68)], "PontaE": [("X", 16), ("Z", 7), ("Y", 84)],
           "PontaD": [("X", 16), ("Z", -7), ("Y", -84)]}  # a asa guardada, rente ao corpo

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


def pena(q, label, a, b, larg, gross, lado, cor, ponta=None, curva=0.0, n=6, cima=(0, 1, 0)):
    """Uma pena gordinha de `a` até `b`: chata, mais larga perto do fim, a ponta redonda (de outra cor, se vier). curva: o quanto o meio sobe."""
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
    pele(q, label, aneis, lambda i, k: ponta if ponta and i == 1 else cor, pontas=(None, tuple(b)))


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
    pele(q, label, [borda[0], cima[0], cima[1], borda[1]], cor, centros=[centro] * 4)


def encolhe(m, k):
    """O modelo inteiro (menos a Pivot) k vezes o tamanho do desenho, com as juntas."""
    for grupo in m.groups.values():
        if not grupo.get("exact"):
            bmesh.ops.transform(grupo["bm"], matrix=Matrix.Scale(k, 4), verts=grupo["bm"].verts)
    for rotulo, (ponto, eixo) in JUNTAS[m.name].items():
        ponto = tuple(round(c * k, 4) for c in ponto)
        m.spin_axes[rotulo]["point"], JUNTAS[m.name][rotulo] = ponto, (ponto, eixo)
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
            pena(q, "Ponta" + lado, Vector(pulso) - d * 0.05 + Vector((0, 0.002 * g, 0)), Vector(pulso) + d * comp + Vector((0, 0.002 * g - 0.03, 0)), w, 0.05, (-d.z, 0, d.x), AZUL2, NOITE)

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
        bola = olho(q, m, label, "Cabeca", cara, s * 0.31, 2.02, 0.225, 0.25, AZUL, LARANJA, olhar=(-s * 5, -2), leve=True, linha=(5, -5), seg=13, menina=0.64, pupila=0.62, brilho=((-0.36, -0.12, 0.27), (0.36, -0.52, 0.15)))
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
    pele(q, "", [volta(-0.05, 0.6, 0.59, 0.56), volta(0.08, 0.615, 0.605, 0.575), volta(0.13, 0.62, 0.61, 0.58), volta(0.3, 0.755, 0.69, 0.69, 0.12), volta(0.38, 0.735, 0.67, 0.68, 0.12), volta(0.43, 0.45, 0.4, 0.42, 0.1)],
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


def build():
    return [pombo()]


if __name__ == "__main__":
    lp.run(build)
