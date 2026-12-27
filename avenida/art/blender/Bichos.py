"""Os bichos da rua e do mar, com juntas: pombo, caranguejo, cão, gato, gaivota, golfinho e peixe. A origem é o chão, no meio dos pés (nos do mar, o
meio do corpo); a cara para -Z. E é a esquerda DELE (-X), D a direita (+X). Desenhados parados, olhando reto; cada rótulo de JUNTAS gira em volta do seu
ponto (o jogo tem os mesmos pontos em Config.CritterLook, e quem faz as contas do movimento é o Shared/CritterMoves).

  BicPombo   peito estufado furta-cor, cabeça pequena de olho vidrado, duas barras na asa, pé coral de quatro dedos. Cabeca é o pescoço inteiro: vai e
             vem a cada passo e desce sozinha para bicar. AsaE e AsaD são desenhadas FECHADAS: abertas, giram 120 graus em volta de (1, 1, 1)
  BicCaranguejo  siri valentão: casco largo e redondo, olhos no talo de pálpebra brava, bigode e uma garra bem maior que a outra. Pata1E (a da
             frente) a Pata3D; GarraE e GarraD giram no ombro e DedoE e DedoD (o dedo de cima, claro) abrem em cima delas; Olhos são só as pupilas,
             duas bolinhas que andam para o lado por dentro do branco
  BicCao     o vira-lata malhado: orelhão caído, topete em pé, tapa-olho torto, olho pidão e a boca aberta de língua para fora. CoxaFE, CanelaFE (a pata
             da frente, dobrada no joelho) a CoxaTD, CanelaTD; as coxas não são filhas do Corpo: a conta parte do pé. Corpo gira no quadril (é nele que
             o cão senta)
  BicGato    o gato de fraque: preto de peito, luva e ponta de rabo brancos, gravata-borboleta e olho verde a meio pau de quem não deve nada a ninguém. As
             patas (PataFE a PataTD) são uma peça só e correm por dentro do corpo; Rabo e Ponta fazem o S; cada orelha gira sozinha
  BicGaivota a rabugenta: sobrancelha caída, bico de gancho, costas cinza e a mão da asa escura, de pontas de pena. Desenhada voando, de asa aberta e
             reta: AsaE e AsaD giram no ombro, PontaE e PontaD no pulso (na beirada da frente). Chinelo é o que ela roubou na praia, pendurado no bico: a
             tela só deixa numa de cada bando
  BicGolfinho o do cordão de ouro: barriga clara, boca aberta na risada, covinha e medalha. O corpo são quatro pedaços que dobram um no outro (Cabeca,
             Corpo, Rabo e Ponta; em cada dobra uma meia bola fecha o vão, e no pescoço o cordão cobre), a Cauda deitada e as nadadeiras
  BicPeixe   o assustado: alto e fino, de olho arregalado, sobrancelha de aflito e a boca em "ó". O Corpo e a Cauda dobram um no outro para os lados, o Rabo
             em garfo atrás, a Crista de espinhos que levanta e as nadadeiras do peito. As escamas e as nadadeiras são pintadas pela tela em cada peixe
             (Paint, no Config.CritterLook); as faixas, os olhos e a boca ficam

Rodar: python3 avenida/art/blender/build_all.py Bichos"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import Corrida  # noqa: E402
from Caes import BRANCO, TINTA, axes, calota, casco, deitada, em_pe, frente, pele  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q  # noqa: E402

VIEW = (-0.9, 0.42, -1.25)

MACIO = 115  # graus: carne e pena têm a sombra lisa até aqui (o tubo de cinco lados dobra 72 em cada quina e saía facetado); só a lâmina fina fica com beirada
JUNTAS = {}  # modelo -> {rótulo: (ponto, com quem ele vai junto ou None)}: o desenho preenche; o models.json grava os pontos (spin_axes)


class Bicho(Peca):
    """Um bicho com juntas: junta() marca o ponto (que vai para o models.json) antes de desenhar a peça. O pai vem antes do filho."""

    def __init__(self, nome, limite, view=VIEW):
        super().__init__(nome, limite, view=view)
        self.sharp = math.radians(MACIO)
        JUNTAS[nome] = {}

    def junta(self, rotulo, ponto, pai=None, eixo=(1, 0, 0)):
        if pai is not None and pai not in JUNTAS[self.name]:
            raise ValueError(f"{self.name}: {rotulo} veio antes de {pai}")
        self.spin(rotulo, ponto, eixo)
        JUNTAS[self.name][rotulo] = (tuple(round(float(c), 4) for c in ponto), pai)


def pose(nome, giros):
    """rótulo -> matriz no quadro do modelo: cada peça mexe em volta do seu ponto e leva as filhas. giros: rótulo -> matriz da junta."""
    out = {}
    for rotulo, (ponto, dono) in JUNTAS[nome].items():
        onde = Matrix.Translation(Vector(ponto))
        out[rotulo] = (out[dono] if dono else giros.get("", Matrix.Identity(4))) @ onde @ giros.get(rotulo, Matrix.Identity(4)) @ onde.inverted()
    return out


# ------------------------------------------------------------------------------------------------------------------------------- 1. o pombo

CINZA, ASA, NOITE = C("9FB2DC"), C("C6D3EE"), C("44528A")
VERDE, ROXO, CORAL, BRASA = C("2DB48C"), C("8B5BCB"), C("F2686B"), C("FF9A2E")


def na_curva(pontos, u):
    """O lugar u da curva macia que passa pelos pontos (1.5 = no meio do caminho entre o segundo e o terceiro). Um ponto pode ser também um raio."""
    fim = len(pontos) - 1
    u = min(max(u, 0.0), float(fim))
    i = min(int(u), fim - 1)
    t = u - i
    a, b, c, d = (pontos[min(max(j, 0), fim)] for j in (i - 1, i, i + 1, i + 2))
    return tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d))


def tubo(q, label, aneis, cor, raiz=None, bico=None):
    """A pele de uma peça fina e curva (asa, pena, nadadeira, rabo), como a pele() do Caes: voltas de pontos, a cor de cada quadradinho em cor(i, k) (ou uma
    cor) e os pontos que fecham as pontas. Lá o lado de fora sai do meio de cada volta, e numa volta em meia-lua o meio fica fora da peça (o avesso saía
    virado para dentro); aqui ele sai do sentido das voltas, conferido no volume."""
    n, faces = len(aneis[0]), []
    pinta = cor if callable(cor) else (lambda i, k: cor)

    def p(i, k):
        return (i, k % n), Vector(aneis[i][k % n])
    for i in range(len(aneis) - 1):
        faces += [(pinta(i, k), [p(i, k), p(i, k + 1), p(i + 1, k + 1), p(i + 1, k)]) for k in range(n)]
    ultima = len(aneis) - 1
    if raiz is not None:
        faces += [(pinta(0, k), [p(0, k + 1), p(0, k), ("raiz", Vector(raiz))]) for k in range(n)]
    if bico is not None:
        faces += [(pinta(max(ultima - 1, 0), k), [p(ultima, k), p(ultima, k + 1), ("bico", Vector(bico))]) for k in range(n)]
    meio = sum((Vector(v) for a in aneis for v in a), Vector()) / (n * len(aneis))
    volume = sum((v[0][1] - meio).dot((v[j][1] - meio).cross(v[j + 1][1] - meio)) for _, v in faces for j in range(1, len(v) - 1))
    peles = {}
    for c, v in faces:
        verts, bm = peles.setdefault(tuple(c), ({}, bmesh.new()))
        for key, co in v:
            if key not in verts:
                verts[key] = bm.verts.new(co)
        vs = [verts[key] for key, _ in v]
        bm.faces.new(vs if volume > 0 else vs[::-1])
    sub = Corrida.Sub(q.m, label=q.label)
    sub.at = q.at
    for c, (_, bm) in peles.items():
        Corrida.cola(sub, label, c, "", bm)


def lamina(q, label, linhas, cor, n=6, bico=None, raiz=None):
    """Uma peça chata que segue uma linha (asa, pena, nadadeira): linhas [(meio, para onde é a largura, para onde é a face, meia largura, meia
    grossura[, cava])]; cor(i, k) ou uma cor. cava: quanto as duas beiradas caem para o avesso (a asa abraça o corpo). bico e raiz: os pontos que
    fecham as pontas."""
    aneis = []
    for meio, larg, face, w, t, *cava in linhas:
        meio, larg = Vector(meio), Vector(larg).normalized()
        face = Vector(face)
        face = (face - larg * face.dot(larg)).normalized()
        volta = []
        for i in range(n):
            c, s = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
            volta.append(tuple(meio + larg * w * c + face * (t * s - (cava[0] if cava else 0.0) * c * c)))
        aneis.append(volta)
    tubo(q, label, aneis, cor, raiz, bico)


def membro(q, label, pontos, raios, cor, n=6, raiz=None, bico=None, cima=(0, 1, 0), onde=None):
    """Um tubo que passa pelos pontos (perna, garra, rabo): em cada um o raio, ou (para os lados, para cima e para baixo). raiz e bico: os pontos que fecham
    as pontas (sem eles, a ponta fica aberta: só quando está enterrada). onde: as voltas ficam nesses lugares da curva macia (na_curva), e não nos pontos."""
    aneis = []
    if onde:
        linha = [tuple(p) + (r if isinstance(r, tuple) else (r, r)) for p, r in zip(pontos, raios)]
        linha = [na_curva(linha, u) for u in onde]
        pontos, raios = [v[:3] for v in linha], [v[3:] for v in linha]
    for i, r in enumerate(raios):
        a, b = Vector(pontos[max(i - 1, 0)]), Vector(pontos[min(i + 1, len(pontos) - 1)])
        t = (b - a).normalized()
        lado = t.cross(Vector(cima)).normalized()
        alto = lado.cross(t)
        rx, ry = r if isinstance(r, tuple) else (r, r)
        aneis.append([tuple(Vector(pontos[i]) + lado * rx * math.cos(w) + alto * ry * math.sin(w)) for w in (2 * math.pi * (k + 0.5) / n for k in range(n))])
    tubo(q, label, aneis, cor, raiz, bico)


def macia(voltas, onde, onda=None):
    """As voltas nos lugares `onde` da curva macia que passa por todas: põe volta onde o contorno dobra, sem desenhar cada uma. onda(u, k): quanto o ponto k
    da volta u anda nessa curva (a divisa de duas cores ondula sem sair da pele)."""
    return [[na_curva([v[k] for v in voltas], u + (onda(u, k) if onda else 0.0)) for k in range(len(voltas[0]))] for u in onde]


def bola(q, label, cor, c, h, n=8, voltas_=3, eixo=(0, 1, 0)):
    """Uma bola (ou ovo de meios-eixos h) com os polos no `eixo`."""
    h = Vector(h if isinstance(h, tuple) else (h, h, h))
    e = Vector(eixo).normalized()
    a = e.orthogonal().normalized()
    b = e.cross(a)

    def p(d):
        return (c[0] + h.x * d.x, c[1] + h.y * d.y, c[2] + h.z * d.z)
    aneis = []
    for i in range(voltas_):
        f = math.pi * (i + 1) / (voltas_ + 1)
        aneis.append([p(e * math.cos(f) + (a * math.cos(w) + b * math.sin(w)) * math.sin(f)) for w in (2 * math.pi * k / n for k in range(n))])
    tubo(q, label, aneis, cor, p(e), p(-e))


def pombo():
    m = Bicho("BicPombo", 1100)
    q = Q(m)
    n = 14
    # o corpo, do rabo ao colarinho: as costas e a barriga claras, o peito roxo e o colarinho verde, redondo em cima (aparece quando o pescoço estica). A
    # divisa das cores é uma onda: o roxo desce no peito e quase some nas costas, o verde desce na frente e na nuca
    corpo = [em_pe(0.56, 0.60, 0.13, 0.07, 0.09, 8, n=n), em_pe(0.58, 0.41, 0.25, 0.16, 0.2, 8, n=n), em_pe(0.59, 0.15, 0.355, 0.26, 0.29, 10, n=n),
             em_pe(0.62, -0.09, 0.41, 0.31, 0.35, 18, n=n), em_pe(0.70, -0.27, 0.405, 0.3, 0.37, 38, n=n), em_pe(0.86, -0.355, 0.33, 0.25, 0.32, 62, n=n),
             em_pe(1.0, -0.375, 0.235, 0.2, 0.2, 84, n=n), em_pe(1.075, -0.38, 0.15, 0.13, 0.13, 90, n=n)]

    def onda(u, k):
        w = 2 * math.pi * k / n
        roxo, verde = 0.05 - 0.45 * math.cos(w), -0.28 * math.cos(2 * w)
        return {3.5: roxo / 2, 4.0: roxo, 4.5: (roxo + verde) / 2, 5.0: verde, 5.5: verde / 2}.get(u, 0.0)
    corpo = macia(corpo, (0, 1, 2, 3, 3.5, 4.0, 4.5, 5.0, 5.5, 6, 7), onda)
    m.junta("Corpo", (0, 0.34, 0))
    pele(q, "Corpo", corpo, lambda i, k: VERDE if i >= 7 else ROXO if i >= 5 else CINZA, pontas=((0, 0.56, 0.64), (0, 1.1, -0.38)))
    # o rabo: três penas largas
    for g in (-17, 17, 0):
        a = math.radians(g)
        d, l = Vector((math.sin(a), -0.05, math.cos(a))), (math.cos(a), 0, -math.sin(a))
        r = Vector((0.2 * math.sin(a), 0.575 + (0.02 if g == 0 else 0), 0.5))
        lamina(q, "Corpo", [(r, l, (0, 1, 0), 0.07, 0.03), (r + d * 0.28, l, (0, 1, 0), 0.105, 0.03), (r + d * 0.43, l, (0, 1, 0), 0.095, 0.025)], CINZA, n=4, bico=tuple(r + d * 0.49))

    # os pés: a canela fina e quatro dedos no chão
    for s, lado in ((-1, "E"), (1, "D")):
        x, z = s * 0.145, 0.0
        m.junta("Pe" + lado, (x, 0.32, z))
        pele(q, "Pe" + lado, [deitada(0.38, 0.06, 0.06, 0.06, z=z + 0.02, x=x, n=6), deitada(0.05, 0.034, 0.034, 0.034, z=z, x=x, n=6)], CORAL)
        for g, comp in ((s * 4, 0.24), (s * 38, 0.2), (s * -32, 0.2), (180, 0.14)):
            a = math.radians(g)
            d, l = Vector((math.sin(a), 0, -math.cos(a))), (math.cos(a), 0, math.sin(a))
            c = Vector((x, 0.035, z))
            lamina(q, "Pe" + lado, [(c - d * 0.03, l, (0, 1, 0), 0.044, 0.035), (c + d * comp * 0.86, l, (0, 1, 0), 0.038, 0.031)], CORAL, n=4, bico=tuple(c + d * comp - Vector((0, 0.01, 0))))

    # as asas fechadas, abraçadas no corpo: ombro redondo, duas barras escuras e a ponta comprida por cima do rabo. Cada volta sai do meio do corpo
    # naquele z, da beirada de cima (graus) até a de baixo, assenta na pele e engorda t no meio
    tronco = casco(m, "Corpo")
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("Asa" + lado, (s * 0.31, 0.66, -0.14), "Corpo", (1, s, s))
        linhas = [(-0.29, 0.70, 15, -7, 0.04, 0.0), (-0.21, 0.67, 35, -24, 0.062, 0.05), (-0.05, 0.62, 48, -37, 0.07, 0.1), (0.14, 0.6, 53, -41, 0.066, 0.12), (0.215, 0.595, 54, -40, 0.062, 0.12),
                  (0.31, 0.59, 55, -38, 0.056, 0.12), (0.385, 0.59, 55, -36, 0.052, 0.12), (0.46, 0.59, 55, -33, 0.046, 0.12)]
        aneis = []
        for pz, py, cima, baixo, t, torta in linhas:
            def ponto(f, fora):
                g = math.radians(cima + (baixo - cima) * f)
                d, meio = Vector((s * math.cos(g), math.sin(g), 0)), Vector((0, py, pz - torta * (0.5 - f)))
                pele_em, _, _, _ = tronco.ray_cast(meio + d * 2, -d)
                return tuple(pele_em + d * fora)
            aneis.append([ponto(0, -0.012), ponto(0.31, t), ponto(0.69, t), ponto(1, -0.012), ponto(0.69, -0.03), ponto(0.31, -0.03)])
        aneis.append([(s * x, y, z) for x, y, z in ((0.095, 0.685, 0.62), (0.16, 0.685, 0.65), (0.21, 0.605, 0.7), (0.19, 0.545, 0.73), (0.14, 0.59, 0.7), (0.09, 0.64, 0.65))])
        tubo(q, "Asa" + lado, aneis, lambda i, k: NOITE if i in (3, 5) or i >= 7 else ASA, (s * 0.385, 0.715, -0.325), (s * 0.11, 0.62, 0.87))

    # a cabeça e o pescoço, que desce até dentro do peito
    m.junta("Cabeca", (0, 0.88, -0.33), "Corpo")  # (com os mesmos lados do corpo: a beira do colarinho sai limpa)
    cabeca = [deitada(0.80, 0.145, 0.145, 0.145, z=-0.34, n=n), deitada(1.13, 0.172, 0.182, 0.169, z=-0.396, n=n), deitada(1.235, 0.211, 0.224, 0.205, z=-0.415, n=n),
              deitada(1.335, 0.229, 0.242, 0.222, z=-0.424, n=n), deitada(1.43, 0.207, 0.218, 0.203, z=-0.422, n=n), deitada(1.505, 0.15, 0.157, 0.148, z=-0.417, n=n),
              deitada(1.55, 0.077, 0.08, 0.076, z=-0.413, n=n)]
    pele(q, "Cabeca", cabeca, NOITE, pontas=(None, (0, 1.565, -0.412)))
    bico = [em_pe(1.268, -0.6, 0.085, 0.066, 0.055, -6, n=6), em_pe(1.255, -0.705, 0.064, 0.054, 0.038, -10, n=6), em_pe(1.232, -0.785, 0.036, 0.034, 0.022, -24, n=6)]
    pele(q, "Cabeca", bico, BRASA, pontas=(None, (0, 1.2, -0.822)))
    for s in (-1, 1):
        c, h = (s * 0.108, 1.335, -0.497), (0.12, 0.12, 0.12)
        d = (s * 0.7, 0.06, -0.71)
        calota(q, "Cabeca", BRASA, c, h, d, 70, seg=12, voltas_=2)
        calota(q, "Cabeca", NOITE, c, h, d, 24, 0.012, seg=10, voltas_=1)
        calota(q, "Cabeca", NOITE, c, h, (s * 0.3, 0.92, -0.26), 55, 0.016, seg=10, voltas_=2)  # a pálpebra de quem não se impressiona
    return m


# -------------------------------------------------------------------------------------------------------------------------- 2. o caranguejo

CASCO, GARRA, PATA, CREME = C("EE4B2E"), C("FF6B3D"), C("C93A26"), C("FFE9C6")


def caranguejo():
    m = Bicho("BicCaranguejo", 1390)
    q = Q(m)
    n = 16

    def volta_(y, a, f, b):
        """Uma volta do casco: mais larga na frente que atrás, e caída para trás."""
        return [(x * (1 - 0.34 * z), yy - 0.13 * (z + 0.05), z + 0.05) for x, yy, z in deitada(y, a, f, b, n=n, e=2.2)]
    m.junta("Corpo", (0, 0.42, 0.05))
    casca = [volta_(0.3, 0.60, 0.405, 0.355), volta_(0.43, 0.73, 0.50, 0.43), volta_(0.525, 0.745, 0.51, 0.44), volta_(0.625, 0.64, 0.435, 0.38), volta_(0.71, 0.4, 0.27, 0.24)]
    # a barriga clara sobe na frente e atrás, e o vermelho desce dos lados: a divisa é uma curva só
    casca = macia(casca, range(5), lambda u, k: {1: 0.3, 2: 0.12}.get(u, 0.0) * math.cos(4 * math.pi * k / n))
    pele(q, "Corpo", casca, lambda i, k: CREME if i < 1 else CASCO, pontas=((0, 0.215, 0.05), (0, 0.755, 0.05)))
    costas = casco(m, "Corpo")
    # as pintas das costas
    for x, z, r in ((0, 0.17, 0.085), (-0.24, 0.05, 0.06), (0.24, 0.05, 0.06)):
        roda_ = [costas.ray_cast(Vector((x + r * c, 3, z + r * s)), Vector((0, -1, 0)))[0] + Vector((0, 0.01, 0)) for c, s in
                 ((math.cos(2 * math.pi * k / 7), math.sin(2 * math.pi * k / 7)) for k in range(7))]
        pele(q, "Corpo", [[tuple(p_) for p_ in roda_]], CREME, pontas=(None, tuple(sum(roda_, Vector()) / 7 + Vector((0, 0.008, 0)))), centros=[(x, 0, z)])

    # os olhos no talo: a bola clara e a pálpebra são do corpo; as pupilas (uma peça só) são botões grossos, que andam para o lado dentro do branco
    m.junta("Olhos", (0, 1.04, -0.36), "Corpo")
    r = 0.185
    for s in (-1, 1):
        c = (s * 0.225, 1.04, -0.36)
        membro(q, "Corpo", [(s * 0.2, 0.6, -0.27), (s * 0.215, 0.95, -0.34)], [0.09, 0.065], CASCO, n=6, cima=(0, 0, 1))
        bola(q, "Corpo", CREME, c, r, n=12, voltas_=3, eixo=(0, 0, 1))
        calota(q, "Corpo", CASCO, c, (r, r, r), (s * -0.34, 0.9, -0.3), 68, 0.024, seg=10, voltas_=2)

        def roda_(raio, z, x=0.0, y=0.0, k=11):
            return [(c[0] - s * 0.012 + x + raio * math.cos(w), c[1] - 0.02 + y + raio * math.sin(w), c[2] + z) for w in (2 * math.pi * j / k for j in range(k))]
        tubo(q, "Olhos", [roda_(0.105, -0.05), roda_(0.1, -0.165)], TINTA, bico=(c[0] - s * 0.012, c[1] - 0.02, c[2] - 0.196))
        tubo(q, "Olhos", [roda_(0.034, -0.16, 0.042, 0.034, 6), roda_(0.03, -0.196, 0.042, 0.034, 6)], BRANCO, bico=(c[0] - s * 0.012 + 0.042, c[1] + 0.014, c[2] - 0.204))

    # o bigode, embaixo dos olhos
    for s in (-1, 1):
        fio = []
        for x, y in ((0.0, 0.55), (0.11, 0.515), (0.24, 0.5), (0.34, 0.565)):
            p_, _, _, _ = costas.ray_cast(Vector((s * x, y, -3)), Vector((0, 0, 1)))
            fio.append(tuple(p_ + Vector((0, 0, -0.03))))
        membro(q, "Corpo", fio, [(0.035, 0.045), (0.05, 0.072), (0.045, 0.06), (0.024, 0.028)], CREME, n=5, bico=(s * 0.4, 0.645, fio[-1][2] + 0.03))

    # as patas: de baixo do casco ao joelho e daí ao chão, em leque. A raiz (x, y) começa lá dentro do corpo, na linha da pata: presa no chão, a pata desliza até 0,2
    # para fora e gira no ombro, e a raiz curta aparecia atrás, onde o casco é estreito. Fina no ombro e grossa na coxa, como a de um siri
    for i, (z, dz, raiz, ombro) in enumerate(((-0.1, -0.13, (0.27, 0.49), (0.55, 0.385)), (0.12, 0.05, (0.24, 0.47), (0.53, 0.38)), (0.31, 0.24, (0.17, 0.44), (0.46, 0.34)))):
        for s, lado in ((-1, "E"), (1, "D")):
            label = f"Pata{i + 1}{lado}"
            m.junta(label, (s * 0.56, 0.42, z), None, (0, 0, 1))
            dentro = [(s * x, y, z - (1 - x / 0.56) * dz) for x, y in (raiz, ombro)]
            membro(q, label, dentro + [(s * 0.91, 0.6, z + 0.52 * dz), (s * 1.02, 0.49, z + 0.7 * dz), (s * 1.107, 0.1, z + 0.96 * dz), (s * 1.118, 0.026, z + 0.99 * dz)],
                   [0.05, 0.062, 0.112, 0.1, 0.072, 0.047], PATA, n=5, bico=(s * 1.12, 0, z + dz))  # (as duas últimas voltas são a ponta redonda: afina, mas não espeta)

    # as garras: o braço, a palma gorda com o dedo de baixo, e o dedo de cima, que abre
    for s, lado, g in ((-1, "E", 0.92), (1, "D", 1.3)):
        ombro = Vector((s * 0.56, 0.47, -0.26))

        def p(x, y, z):
            return tuple(ombro + Vector((s * x, y, z)) * g)
        m.junta("Garra" + lado, tuple(ombro), "Corpo")
        membro(q, "Garra" + lado, [p(-0.24, 0.1, 0.13), p(0.09, 0.015, -0.03), p(0.22, 0.045, -0.125), p(0.275, 0.13, -0.27)], [0.045 * g, 0.074 * g, 0.102 * g, 0.088 * g], GARRA, n=7)
        # (a palma é quase uma bola, e a volta em que ela começa fica dentro do punho)
        palma = ((0.275, 0.13, -0.235, 0.075, 0.08), (0.28, 0.145, -0.285, 0.15, 0.165), (0.275, 0.165, -0.37, 0.2, 0.225), (0.26, 0.17, -0.475, 0.21, 0.24), (0.225, 0.145, -0.6, 0.175, 0.195),
                 (0.165, 0.115, -0.74, 0.125, 0.135), (0.09, 0.135, -0.865, 0.078, 0.08))
        membro(q, "Garra" + lado, [p(*v[:3]) for v in palma], [(v[3] * g, v[4] * g) for v in palma], GARRA, n=9, bico=p(0.055, 0.165, -0.92))
        m.junta("Dedo" + lado, p(0.24, 0.33, -0.5), "Garra" + lado)
        dedo = ((0.25, 0.25, -0.42, 0.11, 0.09), (0.245, 0.385, -0.5, 0.13, 0.105), (0.205, 0.43, -0.63, 0.12, 0.095), (0.14, 0.385, -0.775, 0.092, 0.08), (0.08, 0.29, -0.885, 0.062, 0.058))
        membro(q, "Dedo" + lado, [p(*v[:3]) for v in dedo], [(v[3] * g, v[4] * g) for v in dedo], CREME, n=8, bico=p(0.06, 0.24, -0.93))
    return m


# --------------------------------------------------------------------------------------------------------------------------------- 3. o cão

PELO, CHOCOLATE, LINGUA_ = C("FFF1DA"), C("55352B"), C("FF7F92")


def olhao(q, label, c, h, lado, branco, preto, abre=72, menina=46, seg=12, olhar=(0.24, 0.02), moldura=None):
    """O olho grande de bicho: a bola branca, a pupila redonda e os dois brilhos do mesmo lado (o de cima, à esquerda dele). moldura: a cor do contorno."""
    s = lado
    d, p = (s * 0.34, 0.06, -0.94), (s * olhar[0], olhar[1], -0.95)
    if moldura:
        calota(q, label, moldura, c, tuple(v * 1.17 if i < 2 else v for i, v in enumerate(h)), d, abre + 6, 0, seg=seg, voltas_=1, saia=0.03)
    calota(q, label, branco, c, h, d, abre, 0.016, seg=seg, voltas_=2)
    calota(q, label, preto, c, h, p, menina, 0.034, seg=seg, voltas_=1, saia=0.03)
    calota(q, label, branco, c, h, (p[0] - 0.25, p[1] + 0.36, -0.95), menina * 0.35, 0.041, seg=7, voltas_=1)
    calota(q, label, branco, c, h, (p[0] + 0.26, p[1] - 0.34, -0.95), menina * 0.17, 0.040, seg=5, voltas_=1)


def patinha(q, label, x, z, canela, cor, a=0.115, f=0.185, b=0.1, n=8, topo=True):
    """A canela e o pé redondo: canela = voltas [(y, meia largura, meio z)] de baixo para cima; o pé vai de z - f a z + b. topo: fecha a canela em cima (o
    cão não precisa: ela acaba dentro da bola do joelho)."""
    aneis = [deitada(0.022, a * 0.86, f * 0.9, b * 0.86, z=z, x=x, n=n), deitada(0.075, a, f, b, z=z, x=x, n=n), deitada(0.155, a * 0.78, f * 0.62, b * 0.86, z=z, x=x, n=n)]
    aneis += [deitada(y, r, r * 1.08, r * 1.08, z=zz, x=x, n=n) for y, r, zz in canela]
    pele(q, label, aneis, cor, pontas=((x, 0, z - f * 0.2), (x, canela[-1][0] + canela[-1][1] * 0.6, canela[-1][2]) if topo else None))


def cao():
    m = Bicho("BicCao", 1500)
    q = Q(m)
    n = 12
    m.junta("Corpo", (0, 0.93, 0.36))
    tronco = [em_pe(0.98, 0.60, 0.16, 0.13, 0.15, -6, n=n), em_pe(0.96, 0.48, 0.27, 0.22, 0.24, -4, n=n), em_pe(0.94, 0.20, 0.285, 0.23, 0.22, 0, n=n),
              em_pe(0.94, -0.08, 0.315, 0.25, 0.28, 4, n=n), em_pe(0.97, -0.34, 0.33, 0.27, 0.33, 14, n=n), em_pe(1.07, -0.52, 0.27, 0.25, 0.28, 34, n=n),
              em_pe(1.24, -0.62, 0.2, 0.2, 0.2, 60, n=n)]
    pele(q, "Corpo", tronco, PELO, pontas=((0, 0.99, 0.66), (0, 1.33, -0.64)))

    # a cabeça: a bola, com a mancha do lado direito (de beirada torta) e o fundo da boca
    m.junta("Cabeca", (0, 1.22, -0.58), "Corpo")
    cranio = [deitada(1.17, 0.19, 0.19, 0.19, z=-0.64, n=n), deitada(1.27, 0.31, 0.30, 0.28, z=-0.68, n=n), deitada(1.40, 0.375, 0.36, 0.335, z=-0.69, n=n),
              deitada(1.62, 0.385, 0.36, 0.345, z=-0.69, n=n), deitada(1.80, 0.295, 0.275, 0.27, z=-0.68, n=n), deitada(1.895, 0.14, 0.13, 0.13, z=-0.67, n=n)]
    for i, x in ((2, 0.05), (3, 0.02), (4, -0.06)):
        cranio[i][0] = (x, cranio[i][0][1], cranio[i][0][2] + x * x)
    mancha = {(2, 0), (2, 1), (2, 2), (3, 0), (3, 1), (3, 2), (4, 0), (4, 1), (4, 2), (1, 2)}
    pele(q, "Cabeca", cranio, lambda i, k: CHOCOLATE if (i, k) in mancha or (i == 1 and k in (0, 11)) else PELO, pontas=(None, (0, 1.92, -0.67)))
    cara = casco(m, "Cabeca")
    # o focinho de boca aberta: o lábio de cima, o queixo caído e a língua do lado esquerdo dele
    escuro = lambda i, k: CHOCOLATE if k in (0, 9) else PELO
    pele(q, "Cabeca", [em_pe(1.365, -0.90, 0.26, 0.19, 0.05, -4, n=10), em_pe(1.35, -1.09, 0.235, 0.165, 0.055, -4, n=10), em_pe(1.35, -1.245, 0.17, 0.12, 0.05, -4, n=10)], escuro, pontas=(None, (0, 1.365, -1.315)))
    alto = lambda i, k: CHOCOLATE if k in (3, 4) else PELO
    pele(q, "Cabeca", [em_pe(1.27, -0.88, 0.175, 0.03, 0.09, -12, n=8), em_pe(1.225, -1.04, 0.15, 0.03, 0.075, -12, n=8), em_pe(1.195, -1.15, 0.105, 0.025, 0.052, -12, n=8)], alto, pontas=(None, (0, 1.185, -1.19)))
    calota(q, "Cabeca", CHOCOLATE, (0, 1.475, -1.265), (0.11, 0.08, 0.085), (0, 0.8, -0.6), 132, seg=8, voltas_=3)  # (o que falta da bola fica dentro do focinho)
    m.junta("Lingua", (-0.05, 1.245, -1.10), "Cabeca")
    lamina(q, "Lingua", [((-0.035, 1.255, -1.03), (1, 0, 0.1), (0, 1, -0.2), 0.065, 0.022), ((-0.06, 1.235, -1.175), (1, 0, 0.2), (0, 0.8, -0.8), 0.071, 0.025),
                         ((-0.08, 1.14, -1.213), (1, 0, 0.3), (-0.2, 0.1, -1), 0.079, 0.025), ((-0.091, 1.05, -1.202), (1, 0, 0.3), (-0.2, 0.1, -1), 0.06, 0.022)],
           LINGUA_, n=4, bico=(-0.095, 1.015, -1.195), raiz=(-0.03, 1.255, -0.99))

    # os olhos pidões e as sobrancelhas que sobem no meio
    for s in (-1, 1):
        olhao(q, "Cabeca", (s * 0.172, 1.60, -0.935), (0.12, 0.148, 0.125), s, PELO, CHOCOLATE, moldura=CHOCOLATE if s < 0 else None)
        linha = [Vector(frente(cara, s * x, y, 0.02)) for x, y in ((0.08, 1.80), (0.165, 1.815), (0.24, 1.785))]
        membro(q, "Cabeca", linha, [(0.024, 0.028), (0.034, 0.038), (0.024, 0.026)], CHOCOLATE if s < 0 else PELO, n=4, raiz=frente(cara, s * 0.05, 1.775, 0.015), bico=frente(cara, s * 0.285, 1.745, 0.01), cima=(0, 0, 1))
    # o topete
    for x, y, z in ((-0.1, 1.99, -0.78), (0.02, 2.045, -0.72), (0.12, 1.98, -0.66)):
        membro(q, "Cabeca", [(x * 0.4, 1.86, z + 0.03), (x * 0.85, y - 0.045, z - 0.01)], [0.06, 0.048], PELO, n=4, bico=(x, y, z - 0.04), cima=(0, 0, 1))

    # as orelhas compridas, dobradas para baixo (as duas numa junta só)
    m.junta("Orelhas", (0, 1.76, -0.62), "Cabeca")
    for s in (-1, 1):
        aba = ((0.25, 1.80, -0.63, (0.3, 0, 1), (0.4, 1, 0), 0.1, 0.045), (0.375, 1.765, -0.64, (0.45, 0, 1), (0.8, 0.7, -0.3), 0.152, 0.05), (0.44, 1.63, -0.66, (0.5, 0.05, 1), (1, 0.2, -0.4), 0.178, 0.05),
               (0.47, 1.45, -0.68, (0.5, 0.1, 1), (1, 0.05, -0.4), 0.178, 0.05), (0.475, 1.295, -0.705, (0.5, 0.15, 1), (1, 0, -0.4), 0.142, 0.045), (0.467, 1.2, -0.728, (0.5, 0.15, 1), (1, 0, -0.4), 0.085, 0.036))
        lamina(q, "Orelhas", [((s * x, y, z), (s * l[0], l[1], l[2]), (s * f[0], f[1], f[2]), w, t) for x, y, z, l, f, w, t in aba], CHOCOLATE, n=4, bico=(s * 0.462, 1.158, -0.74), raiz=(s * 0.19, 1.79, -0.62))

    # o rabo em gancho
    m.junta("Rabo", (0, 1.08, 0.56), "Corpo")
    membro(q, "Rabo", [(0, 1.02, 0.50), (0, 1.17, 0.70), (0, 1.38, 0.82), (0, 1.60, 0.80), (0, 1.745, 0.665)], [0.085, 0.085, 0.078, 0.068, 0.053], CHOCOLATE, n=6, bico=(0, 1.77, 0.605), cima=(1, 0, 0), onde=(0, 0.9, 1.7, 2.45, 3.2, 4))

    # as patas: a coxa gira no quadril e a canela no joelho (o pé é que manda: a coxa não é filha do corpo); uma coxa e um ombro são de outra cor
    for s, lado in ((-1, "E"), (1, "D")):
        x = s * 0.2
        m.junta("CoxaF" + lado, (x, 0.95, -0.36))
        # (o ombro é uma bola em volta da junta: a perna vai e vem, e o contorno da mancha no corpo continua o mesmo arco)
        membro(q, "CoxaF" + lado, [(x * 1.15, 1.09, -0.36), (x * 1.15, 1.012, -0.36), (x * 1.13, 0.916, -0.36), (x, 0.505, -0.40), (x, 0.437, -0.40)], [(0.095, 0.098), (0.153, 0.155), (0.157, 0.161), (0.092, 0.098), (0.069, 0.073)],
               CHOCOLATE if s > 0 else PELO, n=8, raiz=(x * 1.15, 1.115, -0.36), cima=(0, 0, 1), bico=(x, 0.405, -0.40))  # (o joelho é uma bola em volta da junta: dobrado, continua redondo)
        m.junta("CanelaF" + lado, (x, 0.50, -0.40), "CoxaF" + lado)
        patinha(q, "CanelaF" + lado, x, -0.375, [(0.30, 0.068, -0.385), (0.50, 0.06, -0.40)], PELO, n=7, topo=False)
        m.junta("CoxaT" + lado, (x, 0.93, 0.36))
        membro(q, "CoxaT" + lado, [(x * 1.08, 1.094, 0.36), (x * 1.1, 0.982, 0.36), (x * 1.1, 0.862, 0.355), (x * 1.05, 0.545, 0.255), (x * 1.05, 0.475, 0.24)], [(0.095, 0.133), (0.138, 0.196), (0.142, 0.192), (0.092, 0.103), (0.069, 0.075)],
               CHOCOLATE if s < 0 else PELO, n=8, raiz=(x * 1.06, 1.13, 0.36), cima=(0, 0, 1), bico=(x * 1.05, 0.442, 0.232))
        m.junta("CanelaT" + lado, (x * 1.05, 0.54, 0.255), "CoxaT" + lado)
        patinha(q, "CanelaT" + lado, x * 1.05, 0.425, [(0.33, 0.062, 0.42), (0.53, 0.062, 0.26)], PELO, n=7, topo=False)
    return m


# --------------------------------------------------------------------------------------------------------------------------------- 4. o gato

FRAQUE, LUVA, VERDE_OLHO, GRAVATA = C("353349"), C("FFF6E8"), C("9BE24A"), C("F0384B")


def na_casca(c, h, eixo, u, v, fora=0.0):
    """O ponto da casca do elipsoide a u graus para +X e v graus para cima da direção `eixo` (que olha para a frente)."""
    ax, meio, desce = axes(eixo)
    r = math.hypot(u, v)
    d = meio * math.cos(math.radians(r)) + (-ax * u - desce * v) * (math.sin(math.radians(r)) / max(r, 1e-6))
    n = Vector((d.x / h[0], d.y / h[1], d.z / h[2])).normalized()
    return tuple(Vector((c[0] + h[0] * d.x, c[1] + h[1] * d.y, c[2] + h[2] * d.z)) + n * fora)


def recorte(q, label, cor, c, h, eixo, forma, fora=0.0, voltas_=1, saia=0.0):
    """Um pedaço da casca do elipsoide (centro c, meios-eixos h) com o contorno `forma`: pontos (graus para o lado, graus para cima) em volta da direção
    `eixo`. É a calota() do Caes com o recorte que se quiser: o olho puxado, a pupila em pé. saia: a beirada entra esse tanto, e foge para o meio (reta,
    a sombra dela entrava no olho, que parecia amassado)."""
    def ponto(u, v, f):
        return na_casca(c, h, eixo, u, v, f)
    meio = (sum(p[0] for p in forma) / len(forma), sum(p[1] for p in forma) / len(forma))
    aneis = [[ponto(meio[0] + (u - meio[0]) * t, meio[1] + (v - meio[1]) * t, fora) for u, v in forma] for t in ((j + 1) / voltas_ for j in range(voltas_))]
    if saia:
        aneis.append([ponto(meio[0] + (u - meio[0]) * 0.72, meio[1] + (v - meio[1]) * 0.72, fora - saia) for u, v in forma])
    tubo(q, label, aneis, cor, raiz=ponto(meio[0], meio[1], fora))


# as voltas do corpo do gato, do rabo ao pescoço: (altura, z, meia largura, para cima, para baixo, graus que sobe)
TRONCO_GATO = ((0.80, 0.50, 0.12, 0.10, 0.11, -4), (0.79, 0.38, 0.205, 0.165, 0.19, -2), (0.775, 0.12, 0.195, 0.155, 0.165, 0), (0.785, -0.14, 0.205, 0.165, 0.185, 4),
               (0.82, -0.36, 0.205, 0.17, 0.22, 18), (0.91, -0.50, 0.17, 0.15, 0.19, 46), (1.03, -0.56, 0.14, 0.14, 0.14, 70))


def gato():
    m = Bicho("BicGato", 1450)
    q = Q(m)
    n = 12
    # o corpo de fraque, com o peito e a barriga brancos, e a coxa gorda de cada lado
    m.junta("Corpo", (0, 0.74, 0.32))
    tronco = [em_pe(*v, n=n) for v in TRONCO_GATO]
    # (o branco alarga no peito sem degrau: os pontos da beirada deslizam na volta, um para o outro)
    for i, k, para, t in ((3, 1, 2, 0.22), (3, 2, 1, 0.45), (4, 2, 1, 0.14)):
        for a, b in ((k, para), (n - k, n - para)):
            tronco[i][a] = tuple(Vector(tronco[i][a]).lerp(Vector(em_pe(*TRONCO_GATO[i], n=n)[b]), t))
    pele(q, "Corpo", tronco, lambda i, k: LUVA if (i >= 2 and k in (0, n - 1)) or (i >= 3 and k in (1, n - 2)) else FRAQUE, pontas=((0, 0.80, 0.55), (0, 1.1, -0.58)))
    for s in (-1, 1):
        coxa = [[(s * x, 0.635 + 0.235 * r * math.sin(w), 0.31 + 0.22 * r * math.cos(w)) for w in (2 * math.pi * k / 12 for k in range(12))] for x, r in ((0.06, 0.88), (0.15, 1.0), (0.222, 0.76))]
        pele(q, "Corpo", coxa, FRAQUE, pontas=((s * 0.0, 0.635, 0.31), (s * 0.256, 0.635, 0.31)))
    # a gravata-borboleta, presa no queixo (sentado, o peito vira e ela tem de ficar debaixo da cara)
    m.junta("Cabeca", (0, 1.03, -0.55), "Corpo")
    for s in (-1, 1):
        lamina(q, "Cabeca", [((s * 0.02, 0.93, -0.755), (0, 1, 0.3), (0, 0.3, -1), 0.03, 0.025), ((s * 0.15, 0.93, -0.735), (0, 1, 0.3), (0, 0.3, -1), 0.085, 0.032)], GRAVATA, n=6, bico=(s * 0.185, 0.93, -0.72), raiz=(0, 0.93, -0.755))
    bola(q, "Cabeca", GRAVATA, (0, 0.93, -0.765), (0.045, 0.05, 0.04), n=5, voltas_=2, eixo=(1, 0, 0))

    # a cabeça larga, com a máscara branca que sobe em ponta entre os olhos
    n = 14
    cranio = [deitada(0.995, 0.17, 0.15, 0.16, z=-0.57, n=n), deitada(1.07, 0.295, 0.265, 0.25, z=-0.58, n=n), deitada(1.165, 0.365, 0.305, 0.295, z=-0.58, n=n),
              deitada(1.31, 0.375, 0.305, 0.30, z=-0.58, n=n), deitada(1.43, 0.315, 0.255, 0.26, z=-0.58, n=n), deitada(1.515, 0.18, 0.155, 0.165, z=-0.57, n=n)]
    for i, x in ((2, 0.10), (3, 0.045), (4, 0.012)):
        for k, lado in ((1, 1), (n - 1, -1)):
            cranio[i][k] = (lado * x, cranio[i][k][1], cranio[i][0][2] + 0.4 * x * x)
    for lado in (1, -1):  # a máscara desce em curva na bochecha
        a, b, c, d = (Vector(cranio[i][lado * k % n]) for i, k in ((2, 3), (1, 3), (2, 2), (1, 2)))
        cranio[2][lado * 3 % n], cranio[2][lado * 2 % n] = tuple(a * 0.35 + b * 0.33 + c * 0.17 + d * 0.15), tuple(c * 0.86 + d * 0.14)
    branco = {(0, k) for k in (0, 1, 2, n - 3, n - 2, n - 1)} | {(1, k) for k in (0, 1, 2, n - 3, n - 2, n - 1)} | {(2, 0), (2, n - 1), (3, 0), (3, n - 1)}
    pele(q, "Cabeca", cranio, lambda i, k: LUVA if (i, k) in branco else FRAQUE, pontas=((0, 0.97, -0.57), (0, 1.54, -0.57)))
    # o focinho: duas bochechas, o queixo, o nariz e o sorrisinho de um lado só
    for s in (-1, 1):
        bola(q, "Cabeca", LUVA, (s * 0.068, 1.105, -0.865), (0.10, 0.073, 0.085), n=7, voltas_=3, eixo=(1, 0, 0))
        for y0, x1, y1 in ((1.13, 0.50, 1.20), (1.095, 0.50, 1.07)):
            membro(q, "Cabeca", [(s * 0.12, y0, -0.905), (s * 0.32, (y0 + y1) / 2 + 0.015, -0.89)], [0.009, 0.009], LUVA, n=3, bico=(s * x1, y1, -0.83))
    calota(q, "Cabeca", LUVA, (0, 1.035, -0.83), (0.07, 0.045, 0.06), (0, -0.5, -0.85), 128, seg=7, voltas_=2)
    calota(q, "Cabeca", FRAQUE, (0, 1.158, -0.928), (0.05, 0.03, 0.032), (0, 0.4, -0.9), 128, seg=6, voltas_=2)
    membro(q, "Cabeca", [(0.10, 1.032, -0.90), (0.175, 1.055, -0.86), (0.225, 1.10, -0.825)], [0.01, 0.013, 0.011], FRAQUE, n=4, raiz=(0.05, 1.03, -0.895), bico=(0.24, 1.15, -0.80))
    # os olhos verdes, puxados e a meio pau: a pálpebra reta de quem não deve nada a ninguém
    for s in (-1, 1):
        c, h, d = (s * 0.165, 1.262, -0.765), (0.135, 0.12, 0.10), (s * 0.36, 0.02, -0.93)
        olho = [(-60, 2), (-52, -18), (-33, -37), (-8, -48), (18, -47), (42, -33), (58, -10), (66, 12), (66, 28), (34, 26), (0, 21), (-32, 14)]
        recorte(q, "Cabeca", VERDE_OLHO, c, h, d, [(s * u, v) for u, v in olho], 0.0, saia=0.05)
        recorte(q, "Cabeca", FRAQUE, c, h, d, [(s * u - 6 * s, v) for u, v in ((-13, 16), (-15, -12), (-8, -36), (4, -36), (12, -12), (11, 18))], 0.013, saia=0.03)
        recorte(q, "Cabeca", LUVA, c, h, d, [(s * -6 - 15 + 8 * math.cos(w), -3 + 9 * math.sin(w)) for w in (2 * math.pi * k / 6 for k in range(6))], 0.018)
        borda = [Vector(na_casca(c, h, d, s * u, v, 0.018)) for u, v in ((-60, 8), (-14, 24), (34, 33), (66, 34))]
        membro(q, "Cabeca", borda, [0.018, 0.027, 0.028, 0.02], FRAQUE, n=4, raiz=na_casca(c, h, d, s * -76, -2, 0.0), bico=na_casca(c, h, d, s * 88, 48, 0.02), cima=(0, 0, 1))

    # as orelhas em pé, cada uma na sua junta
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("Orelha" + lado, (s * 0.21, 1.45, -0.56), "Cabeca")
        lamina(q, "Orelha" + lado, [((s * 0.20, 1.40, -0.56), (1, s * -0.45, 0.2 * s), (0, 0.1, -1), 0.15, 0.065), ((s * 0.25, 1.56, -0.565), (1, s * -0.35, 0.2 * s), (0, 0.1, -1), 0.115, 0.05),
                                    ((s * 0.285, 1.68, -0.56), (1, s * -0.25, 0.2 * s), (0, 0.1, -1), 0.066, 0.034)], FRAQUE, n=6, bico=(s * 0.302, 1.742, -0.555), raiz=(s * 0.18, 1.34, -0.56))

    # o rabo em S: a base preta sobe para trás e a ponta branca volta
    m.junta("Rabo", (0, 0.86, 0.47), "Corpo")
    membro(q, "Rabo", [(0, 0.84, 0.43), (0, 0.90, 0.62), (0, 1.05, 0.755), (0, 1.24, 0.78), (0, 1.40, 0.71)], [0.062, 0.063, 0.062, 0.06, 0.058], FRAQUE, n=6, cima=(1, 0, 0), onde=(0, 0.85, 1.55, 2.2, 3, 4))
    m.junta("Ponta", (0, 1.39, 0.715), "Rabo")
    membro(q, "Ponta", [(0, 1.375, 0.722), (0, 1.52, 0.645), (0, 1.67, 0.65), (0, 1.8, 0.755)], [0.064, 0.069, 0.066, 0.048], LUVA, n=6, bico=(0, 1.828, 0.8), cima=(1, 0, 0), onde=(0, 0.75, 1.45, 2.2, 3))

    # as patas de luva: cada uma é uma peça só, que some dentro do corpo
    for s, lado in ((-1, "E"), (1, "D")):
        x = s * 0.115
        m.junta("PataF" + lado, (x, 0.74, -0.33))
        patinha(q, "PataF" + lado, x, -0.345, [(0.33, 0.051, -0.335), (0.60, 0.066, -0.328), (0.77, 0.044, -0.33)], LUVA, a=0.085, f=0.135, b=0.078, n=7)
        x = s * 0.135
        m.junta("PataT" + lado, (x, 0.60, 0.31))
        patinha(q, "PataT" + lado, x, 0.37, [(0.20, 0.048, 0.43), (0.36, 0.066, 0.355), (0.48, 0.05, 0.325)], LUVA, a=0.085, f=0.145, b=0.075, n=7)
    return m


# ------------------------------------------------------------------------------------------------------------------------------ 5. a gaivota

NEVE, PRATA, BREU, GEMA = C("FFFBF2"), C("A7B6CB"), C("30333F"), C("FFAE2B")
SOLA, TIRA = C("2FC46B"), C("FFE14A")


def gaivota():
    m = Bicho("BicGaivota", 1000)
    q = Q(m)
    n = 14
    # o corpo de barriga estufada, com as costas cinza entre as asas
    m.junta("Corpo", (0, 0, 0))
    corpo = [em_pe(0.04, 1.02, 0.13, 0.07, 0.08, 0, n=n), em_pe(0.0, 0.66, 0.29, 0.19, 0.23, 0, n=n), em_pe(-0.03, 0.15, 0.42, 0.28, 0.37, 0, n=n),
             em_pe(-0.01, -0.36, 0.42, 0.29, 0.41, 8, n=n), em_pe(0.09, -0.76, 0.32, 0.26, 0.34, 22, n=n), em_pe(0.22, -1.0, 0.23, 0.2, 0.22, 34, n=n)]
    pele(q, "Corpo", macia(corpo, (0, 1, 2, 2.6, 3.3, 4.1, 5)), lambda i, k: PRATA if i in (1, 2) and 5 <= k <= 8 else NEVE, pontas=((0, 0.05, 1.14), (0, 0.32, -1.1)))
    # os pés de pato, encolhidos debaixo do rabo
    for s in (-1, 1):
        lamina(q, "Corpo", [((s * 0.12, -0.21, 0.66), (1, 0, 0), (0, 1, 0.2), 0.035, 0.03), ((s * 0.17, -0.18, 1.2), (1, 0, 0), (0, 1, 0.2), 0.125, 0.02)],
               GEMA, n=4, raiz=(s * 0.12, -0.2, 0.6), bico=(s * 0.175, -0.17, 1.24))

    # a cabeça: a bola achatada em cima, o bico de gancho e o olho amarelo debaixo da sobrancelha
    m.junta("Cabeca", (0, 0.26, -0.98), "Corpo")
    n = 12
    cranio = [deitada(0.12, 0.17, 0.18, 0.17, z=-1.2, n=n), deitada(0.23, 0.30, 0.31, 0.29, z=-1.22, n=n), deitada(0.40, 0.345, 0.345, 0.33, z=-1.23, n=n), deitada(0.57, 0.31, 0.30, 0.31, z=-1.22, n=n),
              deitada(0.67, 0.18, 0.17, 0.19, z=-1.2, n=n)]
    pele(q, "Cabeca", cranio, NEVE, pontas=((0, 0.08, -1.19), (0, 0.70, -1.19)))
    n = 8
    pele(q, "Cabeca", [em_pe(0.36, -1.46, 0.155, 0.10, 0.075, 0, n=n), em_pe(0.355, -1.72, 0.115, 0.085, 0.055, 0, n=n), em_pe(0.325, -1.95, 0.085, 0.085, 0.07, -14, n=n)], GEMA, pontas=(None, (0, 0.17, -2.05)))
    pele(q, "Cabeca", [em_pe(0.265, -1.44, 0.12, 0.03, 0.07, 0, n=6), em_pe(0.235, -1.70, 0.08, 0.025, 0.045, 0, n=6)], GEMA, pontas=(None, (0, 0.215, -1.86)))
    for s in (-1, 1):
        c, h, d = (s * 0.165, 0.44, -1.40), (0.15, 0.14, 0.14), (s * 0.72, 0.04, -0.7)
        calota(q, "Cabeca", GEMA, c, h, d, 66, 0.0, seg=10, voltas_=2, saia=0.03)
        calota(q, "Cabeca", BREU, c, h, (s * 0.64, -0.02, -0.77), 30, 0.014, seg=8, voltas_=1, saia=0.03)
        calota(q, "Cabeca", NEVE, c, h, (s * 0.64 - 0.18, 0.14, -0.77), 9, 0.02, seg=5, voltas_=1)
        # a sobrancelha brava, caída para o bico
        membro(q, "Cabeca", [(s * 0.09, 0.465, -1.605), (s * 0.205, 0.55, -1.545), (s * 0.325, 0.59, -1.375)], [(0.04, 0.036), (0.052, 0.046), (0.04, 0.036)], BREU, n=5, raiz=(s * 0.03, 0.42, -1.60), bico=(s * 0.37, 0.59, -1.27))

    # as asas abertas: o braço cinza e a mão escura, de pontas de pena
    for s, lado in ((-1, "E"), (1, "D")):
        def asa(x, y, z, w, t):
            return ((s * x, y, z), (0, 0, 1), (0, 1, 0), w, t)
        m.junta("Asa" + lado, (s * 0.3, 0.14, -0.1), "Corpo")
        lamina(q, "Asa" + lado, [asa(0.2, 0.13, 0.14, 0.34, 0.1), asa(0.66, 0.148, -0.06, 0.475, 0.077), asa(1.15, 0.15, -0.165, 0.435, 0.066), asa(1.45, 0.14, -0.215, 0.385, 0.06), asa(1.565, 0.14, -0.225, 0.3, 0.05)], PRATA, n=4,
               raiz=(s * 0.1, 0.12, 0.05), bico=(s * 1.62, 0.14, -0.22))
        # o pulso fica na beirada da frente: a mão dobra para trás sem abrir a asa ali. Ela nasce estreita, dentro da ponta do braço
        m.junta("Ponta" + lado, (s * 1.5, 0.14, -0.5), "Asa" + lado)
        lamina(q, "Ponta" + lado, [asa(1.44, 0.14, -0.25, 0.15, 0.028), asa(1.6, 0.14, -0.215, 0.345, 0.046), asa(2.1, 0.14, -0.14, 0.305, 0.042), asa(2.75, 0.14, 0.09, 0.17, 0.03)], BREU, n=6, raiz=(s * 1.4, 0.14, -0.25), bico=(s * 3.3, 0.14, 0.46))
        for x0, z0, x1, z1 in ((1.75, 0.10, 2.02, 0.50), (2.15, 0.12, 2.52, 0.56), (2.5, 0.16, 2.95, 0.58)):
            lamina(q, "Ponta" + lado, [((s * x0, 0.135, z0), (s * (z1 - z0), 0, -(x1 - x0)), (0, 1, 0), 0.13, 0.022)], BREU, n=4, raiz=(s * (2 * x0 - x1), 0.135, 2 * z0 - z1), bico=(s * x1, 0.135, z1))

    # o rabo em leque
    m.junta("Cauda", (0, 0.04, 0.95), "Corpo")
    lamina(q, "Cauda", [((0, 0.05, z), (1, 0, 0), (0, 1, 0), w, t) for z, w, t in ((0.86, 0.12, 0.05), (1.25, 0.235, 0.04), (1.5, 0.325, 0.032), (1.62, 0.32, 0.028), (1.695, 0.22, 0.022))], NEVE, n=4,
           raiz=(0, 0.05, 0.8), bico=(0, 0.05, 1.725))

    # o chinelo roubado na praia, pendurado no bico pela tira
    m.junta("Chinelo", (0, 0.27, -1.9), "Cabeca")
    sola = [(-0.105, 0.38), (0.02, 0.44), (0.125, 0.37), (0.175, 0.2), (0.165, 0.0), (0.13, -0.2), (0.145, -0.42), (0.08, -0.55), (-0.06, -0.55), (-0.13, -0.42), (-0.12, -0.2), (-0.16, 0.0), (-0.17, 0.2)]
    tubo(q, "Chinelo", [[(x, y, z - 1.9 - 0.06 * y) for z, y in sola] for x in (-0.175, -0.085)], SOLA, raiz=(-0.175, -0.05, -1.9), bico=(-0.085, -0.05, -1.9))
    for z in (-0.135, 0.14):
        membro(q, "Chinelo", [(-0.015, 0.25, -1.905), (-0.02, 0.10, z * 0.6 - 1.905)], [0.034, 0.04], TIRA, n=4, raiz=(-0.1, 0.30, -1.91), bico=(-0.1, -0.09, z - 1.895))
    return m


# ----------------------------------------------------------------------------------------------------------------------------- 6. o golfinho

MARE, NATA, LINGUA_MAR, OURO = C("4A8BD8"), C("F8FBFD"), C("F9788E"), C("FFC22E")


def esfera_da_junta(z, r, para, n, graus=(47,)):
    """As voltas da meia bola que fecha um pedaço do corpo na junta em z (raio r), para o lado `para` (+1 ou -1 em Z): fica dentro do pedaço vizinho, e
    quando o corpo dobra é ela que aparece no vão. graus: onde passam as voltas (a primeira, quanto mais perto da junta, menor o degrau no vão)."""
    voltas_ = []
    for g in sorted(graus, reverse=True):
        a, b = r * math.cos(math.radians(g)), r * math.sin(math.radians(g))
        voltas_.append(em_pe(0, z + para * b, a, a, a, 0, n=n))
    return voltas_, (0, 0, z + para * r * 0.98)


def golfinho():
    m = Bicho("BicGolfinho", 1400)
    q = Q(m)
    n = 14

    def malha(i, k):
        return NATA if k < 3 or k >= n - 3 else MARE

    # o corpo em quatro pedaços que dobram: a cabeça, o meio (o dono dos outros), o rabo e a ponta dele
    m.junta("Corpo", (0, 0, 0))
    pele(q, "Corpo", [em_pe(0, 1.12, 0.80, 0.80, 0.80, 0, n=n), em_pe(0.0, 0.55, 0.96, 0.95, 0.97, 0, n=n), em_pe(0.0, -0.2, 1.05, 1.03, 1.10, 0, n=n), em_pe(0.0, -1.0, 1.06, 1.04, 1.10, 0, n=n),
                     em_pe(0, -1.75, 0.98, 0.98, 0.98, 0, n=n)], malha, pontas=((0, 0, 1.12), (0, 0, -1.75)))
    vela = ((0.86, 0.12, 0.76, 0.17), (1.3, 0.33, 0.56, 0.138), (1.72, 0.6, 0.39, 0.11), (2.08, 0.89, 0.25, 0.085), (2.3, 1.1, 0.14, 0.06))
    lamina(q, "Corpo", [((0, y, z), (0, 0, 1), (1, 0, 0), w, t) for y, z, w, t in vela], MARE, n=6, raiz=(0, 0.5, 0.1), bico=(0, 2.38, 1.19))
    # o cordão de ouro, liso e grosso, bem na dobra do pescoço, com a medalha
    elos = 18
    pele(q, "Corpo", [em_pe(0, -1.71 + z, r, r, r, 0, n=elos) for z, r in ((0.17, 0.955), (0.095, 1.1), (-0.095, 1.1), (-0.17, 0.955))], OURO)
    bola(q, "Corpo", OURO, (0, -1.29, -1.73), (0.27, 0.27, 0.11), n=12, voltas_=1, eixo=(0, 0, 1))

    m.junta("Cabeca", (0, 0, -1.75), "Corpo")
    dentro, fundo = esfera_da_junta(-1.75, 0.98, 1, n)
    perfil = [(0, -1.75, 0.98, 0.98, 0.98), (0.02, -2.5, 0.92, 0.94, 0.88), (0.07, -3.08, 0.755, 0.79, 0.69), (0.13, -3.44, 0.545, 0.585, 0.50), (0.19, -3.66, 0.3, 0.33, 0.29)]
    pele(q, "Cabeca", dentro + [em_pe(y, z, rx, cima, baixo, 0, n=n) for y, z, rx, cima, baixo in perfil], malha, pontas=(fundo, (0, 0.22, -3.76)))

    def na_cara(z, graus, fora=0.0):
        """O ponto da pele da cabeça em z, a `graus` do lado para cima."""
        for (y0, z0, a0, c0, b0), (y1, z1, a1, c1, b1) in zip(perfil, perfil[1:]):
            if z1 <= z <= z0:
                t = (z - z0) / (z1 - z0)
                y, rx, cima, baixo = (u + (v - u) * t for u, v in ((y0, y1), (a0, a1), (c0, c1), (b0, b1)))
                a = math.radians(graus)
                return ((rx + fora) * math.cos(a), y + ((cima if a > 0 else baixo) + fora) * math.sin(a), z)
        raise ValueError(z)
    # o bico, a fila de dentes e o queixo caído na risada
    pele(q, "Cabeca", [em_pe(-0.09, -3.35, 0.42, 0.26, 0.13, 0, n=10), em_pe(-0.13, -4.05, 0.325, 0.195, 0.10, 0, n=10), em_pe(-0.10, -4.46, 0.25, 0.165, 0.09, 0, n=10), em_pe(-0.085, -4.63, 0.14, 0.1, 0.06, 0, n=10)],
         MARE, pontas=(None, (0, -0.075, -4.68)))
    lamina(q, "Cabeca", [((0, -0.21, -3.4), (1, 0, 0), (0, 1, 0), 0.40, 0.07), ((0, -0.225, -4.05), (1, 0, 0), (0, 1, 0), 0.30, 0.055), ((0, -0.165, -4.46), (1, 0, 0), (0, 1, 0), 0.19, 0.045)], NATA, n=6,
           raiz=(0, -0.2, -3.2), bico=(0, -0.12, -4.58))
    pele(q, "Cabeca", [em_pe(-0.44, -3.15, 0.44, 0.12, 0.16, 0, n=10), em_pe(-0.63, -3.8, 0.31, 0.08, 0.12, 0, n=10), em_pe(-0.745, -4.2, 0.22, 0.06, 0.09, 0, n=10), em_pe(-0.785, -4.36, 0.125, 0.045, 0.06, 0, n=10)],
         NATA, pontas=(None, (0, -0.795, -4.41)))
    pele(q, "Cabeca", [em_pe(-0.31, -3.2, 0.37, 0.14, 0.16, 0, n=8), em_pe(-0.47, -3.7, 0.26, 0.09, 0.14, 0, n=8), em_pe(-0.62, -4.05, 0.17, 0.05, 0.08, 0, n=8)], LINGUA_MAR, pontas=(None, (0, -0.67, -4.2)))
    for s in (-1, 1):
        c, h, d = (s * 0.50, 0.30, -2.95), (0.36, 0.36, 0.36), (s * 0.80, 0.16, -0.58)
        calota(q, "Cabeca", NATA, c, h, d, 68, 0.0, seg=12, voltas_=2, saia=0.03)
        calota(q, "Cabeca", TINTA, c, h, (s * 0.77, 0.13, -0.63), 45, 0.046, seg=11, voltas_=1, saia=0.06)
        calota(q, "Cabeca", NATA, c, h, (s * 0.77, 0.42, -0.80), 15, 0.056, seg=6, voltas_=1)
        # a covinha: o canto da boca sobe na bochecha
        canto = [(s * x, y, z) for x, y, z in (na_cara(z, g, 0.012) for z, g in ((-3.16, -31), (-2.98, -24), (-2.78, -13), (-2.68, 1)))]
        membro(q, "Cabeca", canto[:3], [0.034, 0.036, 0.032], TINTA, n=5, raiz=(canto[0][0] * 0.94, canto[0][1], canto[0][2] - 0.06), bico=canto[3])

        # as nadadeiras do peito
        lado = "E" if s < 0 else "D"
        m.junta("Nadadeira" + lado, (s * 0.84, -0.46, -1.15), "Corpo")
        petala = ((0.86, -0.52, -1.18, 0.1, 0.37, 0.11), (1.14, -0.72, -1.03, 0.18, 0.345, 0.095), (1.4, -0.895, -0.8, 0.28, 0.275, 0.08), (1.61, -1.035, -0.54, 0.38, 0.195, 0.062), (1.75, -1.125, -0.32, 0.45, 0.12, 0.05))
        lamina(q, "Nadadeira" + lado, [((s * x, y, z), (l * s, 0, 1), (s * 0.5, 0.8, 0), w, t) for x, y, z, l, w, t in petala], MARE, n=4, raiz=(s * 0.6, -0.36, -1.2), bico=(s * 1.805, -1.165, -0.22))

    m.junta("Rabo", (0, 0, 1.12), "Corpo")
    dentro, fundo = esfera_da_junta(1.12, 0.80, -1, n, (22, 55))
    pele(q, "Rabo", dentro + [em_pe(0, 1.12, 0.80, 0.80, 0.80, 0, n=n), em_pe(0, 1.9, 0.62, 0.66, 0.64, 0, n=n), em_pe(0, 2.6, 0.43, 0.48, 0.48, 0, n=n)], malha, pontas=(fundo, (0, 0, 2.6)))
    m.junta("Ponta", (0, 0, 2.6), "Rabo")
    dentro, fundo = esfera_da_junta(2.6, 0.46, -1, n)
    pele(q, "Ponta", dentro + [em_pe(0, 2.6, 0.43, 0.48, 0.48, 0, n=n), em_pe(0, 3.25, 0.26, 0.33, 0.33, 0, n=n), em_pe(0, 3.8, 0.15, 0.15, 0.15, 0, n=n)], malha, pontas=(fundo, (0, 0, 3.92)))
    # a cauda deitada, em meia-lua
    m.junta("Cauda", (0, 0, 3.7), "Ponta")
    for s in (-1, 1):
        petala = ((0.1, 3.92, 0.0, 0.38, 0.15), (0.45, 4.05, 0.08, 0.36, 0.1), (0.82, 4.25, 0.22, 0.3, 0.075), (1.17, 4.5, 0.4, 0.21, 0.058), (1.42, 4.73, 0.55, 0.12, 0.045))
        lamina(q, "Cauda", [((s * x, 0, z), (s * l, 0, 1), (0, 1, 0), w, t) for x, z, l, w, t in petala], MARE, n=4, raiz=(s * -0.06, 0, 3.86), bico=(s * 1.51, 0, 4.84))
    return m


# -------------------------------------------------------------------------------------------------------------------------------- 7. o peixe

# as duas primeiras são as que a tela troca em cada peixe do cardume (Paint, no Config.CritterLook)
ESCAMA, BARBATANA, BEICO = C("FF8E1E"), C("E2591C"), C("FF6B86")


def peixe():
    m = Bicho("BicPeixe", 850)
    q = Q(m)
    n = 16
    # o corpo alto e fino em dois pedaços que dobram para os lados, cada um com a sua faixa branca, que faz barriga para a frente no meio do lado

    def onda(u, k):
        return {1: 0.1, 2: 0.3, 3: 0.32}.get(u, 0.0) * math.cos(4 * math.pi * k / n)
    m.junta("Corpo", (0, 0, 0.05))
    frente_ = [em_pe(-0.06, -1.27, 0.21, 0.24, 0.20, 0, n=n), em_pe(0.0, -1.0, 0.38, 0.48, 0.42, 0, n=n), em_pe(0.02, -0.62, 0.48, 0.70, 0.60, 0, n=n), em_pe(0.03, -0.32, 0.50, 0.775, 0.665, 0, n=n),
               em_pe(0.03, 0.05, 0.48, 0.76, 0.65, 0, n=n)]
    pele(q, "Corpo", macia(frente_, range(5), onda), lambda i, k: NATA if i == 2 else ESCAMA, pontas=((0, -0.08, -1.36), (0, 0.03, 0.05)))
    m.junta("Cauda", (0, 0, 0.05), "Corpo")
    tras = [em_pe(0.03, 0.05 - 0.36, 0.33, 0.53, 0.45, 0, n=n), em_pe(0.03, 0.05, 0.48, 0.76, 0.65, 0, n=n), em_pe(0.03, 0.40, 0.39, 0.62, 0.54, 0, n=n), em_pe(0.02, 0.66, 0.285, 0.45, 0.40, 0, n=n),
            em_pe(0.0, 0.98, 0.13, 0.22, 0.22, 0, n=n)]
    # (a primeira volta fica dentro do pedaço da frente, e a segunda é a da dobra: essas não ondulam)
    pele(q, "Cauda", macia(tras, range(5), lambda u, k: onda(u, k) if u in (2, 3) else 0.0), lambda i, k: NATA if i == 2 else ESCAMA, pontas=((0, 0.03, -0.42), (0, 0, 1.14)))

    # a cara de susto: olho arregalado de pupila miúda, sobrancelha lá em cima e a boca em "ó"
    for s in (-1, 1):
        c, h, d = (s * 0.27, 0.27, -0.97), (0.30, 0.32, 0.30), (s * 0.72, 0.10, -0.69)
        calota(q, "Corpo", NATA, c, h, d, 135, 0.0, seg=12, voltas_=3)  # (a bola sem o fundo, que fica dentro da cabeça)
        calota(q, "Corpo", TINTA, c, h, (s * 0.60, 0.10, -0.79), 26, 0.024, seg=10, voltas_=1, saia=0.03)
        calota(q, "Corpo", NATA, c, h, (s * 0.60, 0.26, -0.80), 9, 0.034, seg=6, voltas_=1)
        membro(q, "Corpo", [(s * 0.19, 0.655, -1.13), (s * 0.40, 0.625, -1.03)], [0.045, 0.05], TINTA, n=4, raiz=(s * 0.07, 0.72, -1.10), bico=(s * 0.56, 0.50, -0.94))
    beico = [[(r * math.cos(w), -0.10 + r * math.sin(w), z) for w in (2 * math.pi * k / 10 for k in range(10))] for r, z in ((0.16, -1.26), (0.21, -1.38), (0.16, -1.47), (0.09, -1.42))]
    tubo(q, "Corpo", beico, BEICO)
    calota(q, "Corpo", TINTA, (0, -0.10, -1.38), (0.12, 0.12, 0.05), (0, 0, -1), 88, 0.0, seg=10, voltas_=1)

    # as nadadeiras: a crista de espinhos (levanta no susto), as do peito, a de baixo e o rabo em garfo
    m.junta("Crista", (0, 0.66, -0.42), "Corpo")
    for z, y, alto in ((-0.40, 0.66, 0.44), (-0.16, 0.68, 0.40), (0.08, 0.62, 0.32)):
        lamina(q, "Crista", [((0, y + 0.02, z), (0, -0.2, 1), (1, 0, 0), 0.19, 0.045), ((0, y + alto * 0.74, z + 0.23), (0, -0.2, 1), (1, 0, 0), 0.115, 0.034)], BARBATANA, n=4, raiz=(0, y - 0.16, z - 0.02), bico=(0, y + alto * 0.98, z + 0.33))
    lamina(q, "Cauda", [((0, -0.46, 0.34), (0, 0.25, 1), (1, 0, 0), 0.20, 0.045), ((0, -0.75, 0.59), (0, 0.25, 1), (1, 0, 0), 0.125, 0.034)], BARBATANA, n=4, raiz=(0, -0.3, 0.26), bico=(0, -0.88, 0.74))
    m.junta("Rabo", (0, 0, 0.98), "Cauda")
    for s in (-1, 1):
        petala = ((0.10, 1.12, 1, 0.1, 0.165, 0.07), (0.25, 1.265, 0.93, -0.36, 0.235, 0.06), (0.43, 1.405, 0.76, -0.65, 0.262, 0.052), (0.62, 1.525, 0.6, -0.8, 0.22, 0.044), (0.755, 1.605, 0.53, -0.85, 0.125, 0.036))
        lamina(q, "Rabo", [((0, s * y, z), (0, ly, s * lz), (1, 0, 0), w, t) for y, z, ly, lz, w, t in petala], BARBATANA, n=4, raiz=(0, s * 0.02, 0.90), bico=(0, s * 0.81, 1.638))
        lado = "E" if s < 0 else "D"
        m.junta("Nadadeira" + lado, (s * 0.44, -0.16, -0.46), "Corpo")
        petala = ((0.5, -0.19, -0.4, 0.105, 0.042), (0.6, -0.225, -0.275, 0.165, 0.04), (0.72, -0.275, -0.125, 0.196, 0.036), (0.845, -0.335, 0.035, 0.175, 0.032), (0.93, -0.375, 0.14, 0.1, 0.026))
        lamina(q, "Nadadeira" + lado, [((s * x, y, z), (0, 0.8, 0.45), (1, 0, -0.5 * s), w, t) for x, y, z, w, t in petala], BARBATANA, n=4, raiz=(s * 0.40, -0.16, -0.50), bico=(s * 0.965, -0.392, 0.185))
    return m


def build():
    return [pombo(), caranguejo(), cao(), gato(), gaivota(), golfinho(), peixe()]


if __name__ == "__main__":
    lp.run(build)
