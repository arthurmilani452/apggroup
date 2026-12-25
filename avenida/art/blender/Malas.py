"""A mala trancada: a oficina do ZÉ GAZUA, o guaxinim chaveiro, dentro da casa da pessoa. Frente para -Z, a peça Pivot na origem.

  MalaBancada   a oficina: o tampo (y = 2,9) com o lugar das três malas (LUGARES), a Placa de lâmpadas na frente (PLACA: a contagem, lisa e fosca), a
                Gaveta que abre (GAVETA) e, atrás, o painel com os oito ganchos dos achados (GANCHOS) e o Letreiro com o nome (LETREIRO). O painel é
                o próprio Zé: em cima a cara, de orelha em pé, e nas costas o rabo.
  ZeGazua       o guaxinim mascarado de lanterna na testa e avental cheio de ferramenta, em pé nos caixotes do carrinho de rolimã (Banquinho), que o
                levantam por cima das malas (CAIXOTE). A origem é o chão,
                no meio dele; a frente dele não passa de z = -0,8 (a mala fica logo ali). As juntas (o models.json grava o ponto): Corpo, Cabeca, OlhoE,
                OlhoD, OrelhaE, OrelhaD, BracoE, BracoD, Rabo e Lanterna. E é a esquerda dele (-X), D a direita (+X). Os olhos, as orelhas e a
                Lanterna vão com a Cabeca.
  MalaComum, MalaRara, MalaEpica, MalaLendaria
                em pé, a origem no meio do fundo. Tampa abre para trás na dobradiça; a Alca vai com ela; cada Cadeado<n> pendura na argola
                dele; Brilho é a luz que vaza da fresta e enche a mala por dentro (Neon).

Rodar: python3 avenida/art/blender/build_all.py Malas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim, front_z, on_ball  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Natal import Enfeite  # noqa: E402

NEON, METAL, FABRIC, WOOD = dict(material="Neon"), dict(material="Metal"), dict(material="Fabric"), dict(material="Wood")
VIEW = (0.5, 0.35, -1.4)

TINTA, BRANCO, CREME = C("24263A"), C("FFFFFF"), C("FFF4E2")
OURO, OURO2, LATAO = C("FFC634"), C("E08E1E"), C("E8B04A")
ACO, ACO2 = C("DCE4F2"), C("8E9AB8")
VERMELHO, LARANJA, ROSA = C("E8433F"), C("FF8A2A"), C("FF9DB0")


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


class Peca(Enfeite):
    """Um modelo em que a sombra lisa atravessa a emenda entre duas cores (o Enfeite do Natal), com o limite de triângulos dele e o Pivot."""

    def __init__(self, nome, limite, view=VIEW):
        super().__init__(nome, view=view)
        self.limit = limite
        self.pivot()


class Q:
    """Desenha num modelo com tudo girado e posto por uma matriz; os métodos são os do lp.Model. `label`: todas as formas com esse rótulo."""

    def __init__(self, m, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, label=None):
        base = isinstance(m, Q)
        self.m = m.m if base else m
        self.at = (m.at if base else Matrix.Identity(4)) @ lp.place(pos, rot, scale)
        self.label = label or (m.label if base else None)

    def add(self, label, color, builder, matrix=None, material="", **kw):
        self.m.add(self.label or label, color, builder, self.at if matrix is None else self.at @ matrix, material, **kw)

    def aberta(self, label, color, shape, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, material="", **kw):
        """Uma forma que já nasce virada para o lado certo (sem a parte que se enterra em outra)."""
        k.junta(self.m, self.label or label, color, shape, self.at @ lp.place(pos, rot, scale), material, **kw)

    def dome(self, label, color, r, h=None, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, segments=10, rings=3, material="", base=False):
        """A cúpula sem o fundo, que fica enterrado (base: com ele, na que sobra para fora de uma superfície redonda)."""
        h = r if h is None else h
        arco = [(r * math.cos(math.pi / 2 * i / rings), h * math.sin(math.pi / 2 * i / rings)) for i in range(rings)] + [(0, h)]
        self.aberta(label, color, k.shape_torno, pos, rot, scale, material, perfil=arco, seg=segments, base=base)

    def limb(self, label, color, a, b, r, r2=None, segments=6, rings=2, material=""):
        """Cápsula de um ponto ao outro, afinando."""
        d = Vector(b) - Vector(a)
        yaw, pitch = math.degrees(math.atan2(d.x, d.z)), math.degrees(math.acos(max(-1, min(1, d.y / d.length))))
        self.capsule(label, color, d.length, r, pos=tuple((Vector(a) + Vector(b)) / 2), rot=(pitch, yaw, 0), radius2=r2, segments=segments, rings=rings, material=material)


for _nome in ("box", "cylinder", "sphere", "lathe", "sweep", "capsule", "tube", "prism", "torus", "slab", "loop"):
    setattr(Q, _nome, getattr(lp.Model, _nome))


def shape_aneis(bm, aneis, tampa0=False, tampa1=False, dentro=False):
    """Um casco por voltas de pontos (todas com a mesma quantidade). dentro: virado para o lado de dentro (o forro da mala)."""
    vs = [[bm.verts.new(p) for p in a] for a in aneis]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if tampa0:
        bm.faces.new(vs[0][::-1])
    if tampa1:
        bm.faces.new(vs[-1])
    bm.normal_update()
    meio = sum((Vector(p) for a in aneis for p in a), Vector()) / (n * len(aneis))
    if (sum((f.normal * f.calc_area()).dot(f.calc_center_median() - meio) for f in bm.faces) < 0) != dentro:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def voltas(pts, raios, lados):
    """As voltas de pontos de um tubo que segue a linha `pts`, com um raio por ponto (a conta do lp.shape_tube)."""
    ps = [Vector(p) for p in pts]
    tang = []
    for i in range(len(ps)):
        t = ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]
        tang.append(t.normalized())
    n = tang[0].cross(Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))).normalized()
    out = []
    for p, t, r in zip(ps, tang, raios):
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        out.append([tuple(p + r * (math.cos(2 * math.pi * i / lados) * n + math.sin(2 * math.pi * i / lados) * b)) for i in range(lados)])
    return out


def gomos(q, label, cores, pts, raios, lados=10, gordo=1.08, magro=0.92, ponta=True):
    """Um tubo de faixas fofas (o rabo, a manga listrada): cada faixa incha no meio, uma cor por vez. pts e raios: 2 pontos por faixa, mais um."""
    aneis = voltas(pts, [r * (gordo if i % 2 else magro) for i, r in enumerate(raios)], lados)
    n = (len(pts) - 1) // 2
    for f in range(n):
        partes = aneis[2 * f:2 * f + 3]
        if f == n - 1 and ponta:  # a ponta redonda
            a, b = Vector(pts[-2]), Vector(pts[-1])
            t, r = (b - a).normalized(), raios[-1]
            fim = voltas([a, b, b + t * r * 0.62, b + t * r * 0.98], [1, r * magro, r * 0.68, r * 0.12], lados)[2:]
            partes = partes + fim
        q.aberta(label, cores[f % len(cores)], shape_aneis, aneis=partes, tampa1=f == n - 1 and ponta)


def no_torno(perfil, y):
    """O raio de um torno [(r, y), ...] na altura y."""
    for (r0, y0), (r1, y1) in zip(perfil, perfil[1:]):
        if y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / max(y1 - y0, 1e-6)
    return perfil[-1][0]


def shape_leque(bm, pontos, meio):
    """Um pedaço de casca fechado por um ponto no meio (a boca), virado para -Z."""
    vs = [bm.verts.new(p) for p in pontos]
    centro = bm.verts.new(meio)
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((a, b, centro))
    bm.normal_update()
    if sum(f.normal.z * f.calc_area() for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def shape_pano(bm, frente, grossura=0.04, para=(0, 0, -1)):
    """Um pano colado no corpo (o avental): a grade de pontos da frente e a beirada, que entra `grossura` para trás."""
    a = [[bm.verts.new(p) for p in linha] for linha in frente]
    volta = Vector(para) * -grossura
    h, w = len(a), len(a[0])
    for i in range(h - 1):
        for j in range(w - 1):
            bm.faces.new((a[i][j], a[i][j + 1], a[i + 1][j + 1], a[i + 1][j]))
    beira = [(0, j) for j in range(w)] + [(i, w - 1) for i in range(1, h)] + [(h - 1, j) for j in range(w - 2, -1, -1)] + [(i, 0) for i in range(h - 2, 0, -1)]
    b = {ij: bm.verts.new(a[ij[0]][ij[1]].co + volta) for ij in beira}
    for ij, pq in zip(beira, beira[1:] + beira[:1]):
        bm.faces.new((a[ij[0]][ij[1]], b[ij], b[pq], a[pq[0]][pq[1]]))
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(Vector(para)) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


# -------------------------------------------------------------------------------------------------------------------------- o Zé Gazua

PELO, PELO2, MASCARA = C("9AA6CC"), C("7C88B4"), C("2B2D48")
AVENTAL, AVENTAL2, COURO = C("F0503C"), C("C93628"), C("B9773A")
CABECA = ((0, 4.02, 0.14), (1.0, 0.78, 0.68))  # o centro e os meios-eixos, antes de subir no caixote
CAIXOTE = 1.6  # quanto os caixotes levantam o Zé: atrás das malas ele tem de aparecer da cintura para cima
JUNTAS = {  # rótulo: (o ponto da junta, o eixo), antes de subir no caixote
    "Corpo": ((0, 1.3, 0.05), (1, 0, 0)), "Cabeca": ((0, 3.32, 0.1), (1, 0, 0)),
    "OlhoE": ((-0.41, 4.14, -0.44), (1, 0, 0)), "OlhoD": ((0.41, 4.14, -0.44), (1, 0, 0)),
    "OrelhaE": ((-0.68, 4.53, 0.12), (0, 0, 1)), "OrelhaD": ((0.68, 4.53, 0.12), (0, 0, 1)),
    "BracoE": ((-0.6, 3.1, 0.06), (1, 0, 0)), "BracoD": ((0.6, 3.1, 0.06), (1, 0, 0)),
    "Rabo": ((-0.35, 1.8, 0.4), (0, 0, 1)), "Lanterna": ((0, 4.62, -0.42), (1, 0, 0))}


def shape_casca(bm, c, h, lados, altos, fora=0.02, dobra=0.03):
    """Um pedaço da casca de um elipsoide (centro c, meios-eixos h), de frente para -Z: `lados` são os graus para cada lado, `altos` são funções
    (graus do lado) -> graus para cima, da beirada de baixo até a de cima. A beirada de baixo dobra para dentro."""
    def ponto(lon, lat, f):
        lo, la = math.radians(lon), math.radians(lat)
        return (c[0] + (h[0] + f) * math.sin(lo) * math.cos(la), c[1] + (h[1] + f) * math.sin(la), c[2] - (h[2] + f) * math.cos(lo) * math.cos(la))
    linhas = [[bm.verts.new(ponto(a, altos[0](a), fora - dobra)) for a in lados]]
    linhas += [[bm.verts.new(ponto(a, f(a), fora)) for a in lados] for f in altos]
    for a, b in zip(linhas, linhas[1:]):
        for i in range(len(lados) - 1):
            bm.faces.new((a[i + 1], a[i], b[i], b[i + 1]))


def olho(q, label, c, h, olhar, pupila=0.62, palpebra=None, cai=20, torto=0.0):
    """Olho grande de desenho: a bola (centro c, meios-eixos h, só a frente), a pupila com dois brilhos e a pálpebra pesada, que começa `cai` graus
    acima do meio, com o canto de fora `torto` graus mais alto."""
    q.dome(label, BRANCO, h[0], h[2], pos=c, rot=(-90, 0, 0), scale=(1, 1, h[1] / h[0]), segments=16, rings=3)
    p, n = on_ball(c, h, (olhar[0], olhar[1], -1), -0.025)
    r = h[0] * pupila
    q.dome(label, TINTA, r, 0.07, pos=p, rot=aim(n), scale=(1, 1, 1.12), segments=14, rings=2)
    for u, v, rr in ((-0.4, 0.42, 0.36), (0.36, -0.4, 0.2)):
        g, gn = on_ball(c, h, (olhar[0] + u * r / h[2] * 0.9, olhar[1] + v * r / h[2] * 0.9, -1), 0.03)
        q.dome(label, BRANCO, rr * r, 0.035, pos=g, rot=aim(gn), segments=7, rings=1)
    if palpebra:
        q.aberta(label, palpebra, shape_casca, c=c, h=h, lados=[-90 + 22.5 * i for i in range(9)],
                 altos=[lambda a: cai + torto * math.sin(math.radians(a)), lambda a: (cai + 90) / 2, lambda a: 88], fora=0.035, dobra=0.045)


def mao(q, label, color, s):
    """A pata fechada em volta de um cabo: a palma e os três dedos por cima, o dedão do lado de dentro. O cabo passa em pé pelo meio."""
    q.sphere(label, color, 0.19, scale=(0.95, 1.08, 1.0), segments=8, rings=5)
    for y in (0.12, 0.0, -0.12):
        q.tube(label, color, [(s * 0.15, y, -0.06), (s * 0.08, y, -0.2), (-s * 0.07, y - 0.01, -0.2)], 0.068, segments=5, cap_rings=1)
    q.tube(label, color, [(-s * 0.1, 0.02, 0.0), (-s * 0.19, 0.12, -0.1), (-s * 0.12, 0.2, -0.17)], 0.066, segments=5, cap_rings=1)


def ze_gazua():
    m = Peca("ZeGazua", 5000)
    for label, ((x, y, z), eixo) in JUNTAS.items():
        m.spin(label, (x, y + CAIXOTE, z), eixo)
    m.separate("Banquinho")
    q = Q(m)

    # o carrinho de rolimã com dois caixotes empilhados: ele é baixinho e quer ser visto por cima das malas
    pe, meio = 1.23 + CAIXOTE, 1.74
    q.box("Banquinho", C("C98A4B"), (1.7, 0.14, 1.0), (0, 0.42, 0.06), bevel=0.05, **WOOD)
    q.box("Banquinho", C("C98A4B"), (1.46, meio - 0.49, 0.94), (0, (meio + 0.49) / 2, 0.06), rot=(0, -3, 0), bevel=0.07, **WOOD)
    q.box("Banquinho", C("FFC93D"), (1.36, pe - meio, 0.86), (0, (pe + meio) / 2, 0.06), rot=(0, 4, 0), bevel=0.12)
    q.box("Banquinho", TINTA, (0.62, 0.2, 0.9), (0, pe - 0.36, 0.06), rot=(0, 4, 0))
    for x in (-0.58, 0.58):
        for z in (-0.4, 0.52):
            q.cylinder("Banquinho", ACO2, 0.17, 0.24, (x, 0.24, z), axis="Z", segments=8, **METAL)
    q = Q(m, (0, CAIXOTE, 0))

    # as pernas curtas, as patas escuras e a barriga listrada de ladrão
    for s in (-1, 1):
        q.limb("Corpo", PELO, (s * 0.32, 1.45, 0.06), (s * 0.36, 1.95, 0.08), 0.24, 0.3, segments=8, rings=1)
        q.dome("Corpo", MASCARA, 0.27, 0.27, pos=(s * 0.36, 1.23, -0.12), scale=(0.95, 1, 1.4), segments=9, rings=3, base=True)
    corpo = [(0.0, 1.5), (0.5, 1.58), (0.7, 1.84), (0.76, 2.1), (0.745, 2.32), (0.7, 2.54), (0.63, 2.76), (0.54, 2.98), (0.44, 3.2), (0.3, 3.42)]
    q.aberta("Corpo", PELO, k.shape_torno, scale=(1, 1, 0.72), perfil=corpo[:4], seg=14, topo=False)
    for i in range(6):
        q.aberta("Corpo", BRANCO if i % 2 else MASCARA, k.shape_torno, scale=(1, 1, 0.72), perfil=corpo[3 + i:5 + i], seg=14, topo=False)

    # o avental: a saia larga, o peito, as alças e o laço atrás
    def na_barriga(y, x, fora):
        """O ponto da frente da barriga em (x, y), `fora` para fora dela."""
        r = no_torno(corpo, y) + fora
        return (x, y, -0.72 * math.sqrt(max(r * r - x * x, 0.0)) - 0.01)

    def na_volta(y, graus, fora):
        r = no_torno(corpo, y) + fora
        return (r * math.sin(math.radians(graus)), y, -r * 0.72 * math.cos(math.radians(graus)) - 0.01)
    linhas = [(1.55, 40, 0.1), (1.66, 62, 0.1), (2.0, 78, 0.075), (2.35, 77, 0.06), (2.52, 56, 0.055), (2.72, 41, 0.05), (3.08, 37, 0.05)]
    q.aberta("Corpo", AVENTAL, shape_pano, frente=[[na_volta(y, a * (j / 5 - 1), f) for j in range(11)] for y, a, f in linhas], grossura=0.07)
    for s in (-1, 1):
        q.tube("Corpo", AVENTAL2, [na_volta(3.02, s * 34, 0.05), (s * 0.42, 3.24, -0.18), (s * 0.36, 3.36, 0.1), (s * 0.2, 3.1, 0.38), (s * 0.1, 2.4, 0.5)], 0.055, segments=4, cap_rings=1)
        q.tube("Corpo", AVENTAL2, [na_volta(2.36, s * 72, 0.03), na_volta(2.36, s * 125, 0.03), na_volta(2.36, s * 176, 0.05)], 0.05, segments=4, cap_rings=1)
        q.sphere("Corpo", AVENTAL2, 0.15, pos=(s * 0.16, 2.36, 0.58), rot=(0, 0, s * 20), scale=(1.2, 0.75, 0.5), segments=6, rings=4)

    # o bolsão da barriga e o bolso do peito, estufados, com a beirada mais escura
    for y, w, alto in ((2.08, 0.96, 0.42), (2.82, 0.46, 0.27)):
        def bolso(v, u, y=y, w=w, alto=alto):
            largo = (0.8, 0.97, 1.03, 1.0, 1.0)[v] * w / 2 * u
            yy = y + alto * ((0, 0.12, 0.5, 0.86, 1)[v] - 0.5)
            return na_barriga(yy, largo, 0.085 + (0.02, 0.07, 0.1, 0.1, 0.1)[v] * (1 - u * u) + 0.02)
        us = (-1, -0.6, -0.2, 0.2, 0.6, 1)
        q.aberta("Corpo", COURO, shape_pano, frente=[[bolso(v, u) for u in us] for v in range(4)], grossura=0.12)
        q.aberta("Corpo", C("8A5426"), shape_pano, frente=[[bolso(v, u) for u in us] for v in (3, 4)], grossura=0.14)
    # a chave de boca, a chave de fenda e o alicate no bolsão; a chave dourada e o lápis no peito
    q.limb("Corpo", ACO, (-0.26, 2.2, -0.68), (-0.31, 2.5, -0.66), 0.05, segments=5, rings=1, **METAL)
    q.torus("Corpo", ACO, 0.1, 0.045, pos=(-0.33, 2.62, -0.65), rot=(90, 0, 0), segments=8, tube_segments=4, **METAL)
    q.limb("Corpo", C("37C6A8"), (0.03, 2.25, -0.7), (0.04, 2.54, -0.68), 0.07, 0.09, segments=7)
    for s in (-1, 1):
        q.limb("Corpo", C("2F7BE8"), (0.3 + s * 0.03, 2.24, -0.64), (0.33 + s * 0.09, 2.52, -0.62), 0.05, segments=5, rings=1)
    q.torus("Corpo", OURO, 0.08, 0.034, pos=(-0.1, 3.08, -0.49), rot=(90, 0, 0), segments=8, tube_segments=4, **METAL)
    q.limb("Corpo", OURO, (-0.1, 2.88, -0.5), (-0.1, 3.0, -0.49), 0.032, segments=5, rings=1, **METAL)
    q.limb("Corpo", C("FF5F8F"), (0.08, 2.88, -0.5), (0.13, 3.12, -0.47), 0.045, segments=6, rings=1)
    q.limb("Corpo", CREME, (0.13, 3.12, -0.47), (0.15, 3.2, -0.465), 0.045, 0.012, segments=6, rings=1)

    # o rabo listrado, bem gordo, dando a volta por cima
    linha, raios = curve([(-0.3, 1.8, 0.33), (-0.85, 1.7, 0.36), (-1.3, 2.2, 0.34), (-1.42, 2.95, 0.33), (-1.27, 3.65, 0.34), (-1.5, 4.3, 0.38)],
                         [0.24, 0.36, 0.43, 0.43, 0.39, 0.27], 4)
    linha, raios = linha[:18] + [linha[-1]], raios[:18] + [raios[-1]]
    gomos(q, "Rabo", (MASCARA, PELO), linha, raios, lados=9)

    # os braços: a manga listrada até o cotovelo, o pelo e a pata
    for s, label in ((-1, "BracoE"), (1, "BracoD")):
        ombro, cotovelo, pulso = (s * 0.58, 3.1, 0.06), (s * 1.0, 2.86, 0.0), (s * 0.88, 3.08, -0.34)
        pts, rs = curve([ombro, (s * 0.84, 3.0, 0.04), cotovelo], [0.2, 0.215, 0.19], 4)
        gomos(q, label, (BRANCO, MASCARA), pts, rs, lados=9, gordo=1.06, magro=0.95)
        q.limb(label, PELO, cotovelo, pulso, 0.15, 0.13, segments=8, rings=1)
        mao(Q(q, (s * 0.82, 3.12, -0.49), (0, s * 12, 0), label=label), label, MASCARA, s)

    # ------------------------------------------------------------------------------------------------------------------------- a cabeça
    c, h = CABECA
    cara = [(0.0, -0.78), (0.5, -0.72), (0.84, -0.52), (1.0, -0.2), (0.99, 0.12), (0.88, 0.4), (0.66, 0.62), (0.36, 0.74), (0.0, 0.78)]
    q.aberta("Cabeca", PELO, k.shape_torno, pos=c, scale=(1, 1, 0.68), perfil=cara, seg=18)
    for s in (-1, 1):
        # as bochechas de pelo creme, em três pontas, e a máscara de nascença
        for (x0, y0, z0), (x1, y1, z1), r in (((0.5, 3.6, -0.16), (0.95, 3.3, 0.06), 0.27), ((0.62, 3.76, -0.08), (1.14, 3.63, 0.12), 0.27), ((0.76, 3.94, 0.06), (1.16, 3.96, 0.2), 0.2)):
            q.limb("Cabeca", CREME, (s * x0, y0, z0), (s * x1, y1, z1), r, 0.03, segments=8, rings=1)
        q.dome("Cabeca", MASCARA, 0.54, 0.38, pos=(s * 0.46, 4.06, -0.16), rot=(-90, s * -16, s * -14), scale=(1.02, 1, 0.76), segments=16, rings=4)
        # a sobrancelha clara do guaxinim: uma mais levantada que a outra
        d = 0.05 if s < 0 else 0.0
        q.tube("Cabeca", CREME, [(s * 0.19, 4.5 + d, -0.43), (s * 0.45, 4.56 + d, -0.37), (s * 0.8, 4.43 + d * 0.6, -0.2)], [0.055, 0.1, 0.05], segments=6, cap_rings=1)
        # o topete entre as orelhas
        q.limb("Cabeca", PELO, (s * 0.08, 4.72, 0.06), (s * 0.24 + 0.04, 4.98 - 0.04 * s, 0.0), 0.16, 0.045, segments=7, rings=1)
    q.limb("Cabeca", PELO, (0.0, 4.74, 0.12), (0.06, 5.06, 0.08), 0.18, 0.05, segments=7, rings=1)
    # a risca escura da testa até o focinho
    q.dome("Cabeca", MASCARA, 0.16, 0.16, pos=(0, 4.16, -0.42), rot=(-90, 0, 0), scale=(0.9, 1, 1.9), segments=9, rings=3)
    fc, fh = (0, 3.68, -0.34), (0.47, 0.31, 0.38)
    q.dome("Cabeca", CREME, 1.0, 1.0, pos=fc, rot=(-90, 0, 0), scale=(fh[0], fh[2], fh[1]), segments=16, rings=4)
    q.sphere("Cabeca", TINTA, 0.15, pos=(0, 3.87, -0.655), rot=(-14, 0, 0), scale=(1.25, 0.88, 0.8), segments=9, rings=6)
    p, n = on_ball((0, 3.87, -0.655), (0.19, 0.13, 0.12), (-0.35, 0.7, -1), 0.0)
    q.dome("Cabeca", BRANCO, 0.045, 0.02, pos=p, rot=aim(n), scale=(1.4, 1, 0.8), segments=6, rings=1)

    # o sorriso aberto, com a língua e o dente de ouro
    def frente(x, y, fora):
        return (x, y, front_z([(fc, fh)], x, y, fora))
    boca = [(-0.29, 3.67), (-0.21, 3.5), (-0.08, 3.42), (0.08, 3.42), (0.21, 3.5), (0.29, 3.67), (0.14, 3.63), (0.0, 3.655), (-0.14, 3.63)]
    q.aberta("Cabeca", C("7A1F33"), shape_leque, pontos=[frente(x, y, 0.014) for x, y in boca], meio=frente(0, 3.55, 0.014))
    q.aberta("Cabeca", ROSA, shape_leque, pontos=[frente(x, y, 0.024) for x, y in ((-0.13, 3.485), (-0.05, 3.435), (0.05, 3.435), (0.13, 3.485), (0.06, 3.53), (-0.06, 3.53))],
             meio=frente(0, 3.49, 0.03))
    q.box("Cabeca", OURO, (0.1, 0.1, 0.05), frente(0.14, 3.6, 0.005), rot=(0, -14, 0), bevel=0.02, **METAL)
    q.box("Cabeca", BRANCO, (0.09, 0.085, 0.05), frente(-0.13, 3.605, 0.005), rot=(0, 14, 0), bevel=0.02)

    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        olho(q, label, (s * 0.41, 4.14, -0.44), (0.3, 0.33, 0.26), (-s * 0.1, -0.06), palpebra=C("5E6592"), cai=48 if s < 0 else 36, torto=-s * 3)
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        g = Q(q, (s * 0.66, 4.47, 0.12), (6, 0, -s * 33), label=label)
        g.sphere(label, PELO, 0.34, pos=(0, 0.26, 0), scale=(0.95, 1.25, 0.5), segments=12, rings=7)
        g.dome(label, MASCARA, 0.25, 0.1, pos=(0, 0.27, -0.13), rot=(-90, 0, 0), scale=(0.88, 1, 1.18), segments=11, rings=2)
    # o brinco de argola, com a chavinha
    q.torus("OrelhaE", OURO, 0.09, 0.028, pos=(-1.02, 4.6, 0.06), rot=(90, 0, 20), segments=8, tube_segments=3, **METAL)

    # a lanterna na testa, na fita elástica
    fita = [(0.985, 0.13), (1.03, 0.16), (0.975, 0.32), (0.92, 0.33)]
    q.aberta("Lanterna", LARANJA, k.shape_torno, pos=(c[0], c[1] + 0.32, c[2]), rot=(8, 0, 0), scale=(0.93, 1, 0.66), perfil=fita, seg=18, topo=False)
    g = Q(q, (0, 4.63, -0.46), (4, 0, 0), label="Lanterna")
    g.cylinder("Lanterna", TINTA, 0.22, 0.215, (0, 0, -0.01), axis="Z", segments=12)
    g.torus("Lanterna", ACO, 0.2, 0.06, pos=(0, 0, -0.14), rot=(90, 0, 0), segments=12, tube_segments=5, **METAL)
    g.dome("Lanterna", C("FFEB8A"), 0.18, 0.1, pos=(0, 0, -0.13), rot=(-90, 0, 0), segments=11, rings=2, **NEON)
    return m


# ----------------------------------------------------------------------------------------------------------------------------- as malas


def anel(w, d, r, y, n=3):
    """Uma volta de cantos redondos, deitada na altura y: 4 cantos de n + 1 pontos, a partir do canto (-X, -Z)."""
    return [(a, y, b) for a, b in lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], r, n)]


def anel_forro(w, d, r, y):
    """A volta do forro, de canto chanfrado: miúdo o bastante para o canto redondo da beirada não deixar vão."""
    return anel(w, d, max(0.58 * (r - 0.054), 0.03), y, 1)


def shape_beira(bm, fora, dentro, cima):
    """A beirada da caixa: a fita deitada entre a volta de fora e a de dentro."""
    a, b = [bm.verts.new(p) for p in fora], [bm.verts.new(p) for p in dentro]
    for i in range(len(a)):
        j = (i + 1) % len(a)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.normal_update()
    if (sum(f.normal.y * f.calc_area() for f in bm.faces) > 0) != cima:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def shape_piso(bm, pontos, cima=True):
    f = bm.faces.new([bm.verts.new(p) for p in pontos])
    bm.normal_update()
    if (f.normal.y > 0) != cima:
        bmesh.ops.reverse_faces(bm, faces=[f])


def shape_figura(bm, pontos, alto, beira=True, costas=False):
    """Um desenho chato [(x, y), ...] numa parede que olha para -Z, `alto` para fora, com a beirada (ou só a face) e, no solto, as costas."""
    b = [bm.verts.new((x, y, -alto)) for x, y in pontos]
    a = [bm.verts.new((x * 1.02, y * 1.02, 0.0)) for x, y in pontos] if beira or costas else []
    if beira:
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if costas:
        bm.faces.new(a[::-1])
    f = bm.faces.new(b)
    bm.normal_update()
    if f.normal.z > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def ret(w, h, r=0.0, passos=2):
    """O contorno (x, y) de um retângulo de cantos redondos, no meio da origem."""
    return lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, passos)


def roda(r, n, giro=0.0, oval=1.0):
    return [(r * math.cos(2 * math.pi * i / n + giro), r * oval * math.sin(2 * math.pi * i / n + giro)) for i in range(n)]


def estrela(r, dentro=0.48, pontas=5):
    return [((r if i % 2 == 0 else r * dentro) * math.sin(math.pi * i / pontas), (r if i % 2 == 0 else r * dentro) * math.cos(math.pi * i / pontas)) for i in range(2 * pontas)]


class Mala:
    """O que as quatro malas têm igual: a caixa de baixo aberta em cima (Corpo), a Tampa oca com a dobradiça atrás, o forro, a luz da fresta e de dentro
    (Brilho), as dobradiças e a alça. Os perfis são linhas (altura, largura, fundo) de baixo para cima."""

    FRESTA = 0.05  # o vão entre a caixa e a tampa
    BORDA = 0.09  # a grossura da parede

    def __init__(self, nome, corpo, tampa, canto, cor, forro, luz, mat="", contorno=None):
        self.m = m = Peca(nome, 1800, view=(0.6, 0.4, -1.4))
        self.corpo, self.tampa, self.canto = corpo, tampa, canto
        self.y = y = corpo[-1][0]
        volta = contorno or anel
        fundo = corpo[-1][2] / 2
        self.dobra = (0.0, y + self.FRESTA / 2, fundo)
        m.separate("Corpo")
        m.spin("Tampa", self.dobra, (1, 0, 0))
        m.spin("Alca", (0, tampa[-1][0], 0), (1, 0, 0))
        m.separate("Brilho")
        q = self.q = Q(m)
        b = self.BORDA
        # a caixa de baixo: a casca, a beirada e o forro
        q.aberta("Corpo", cor, shape_aneis, material=mat, aneis=[volta(w, d, canto, yy) for yy, w, d in corpo], tampa0=True)
        _, w, d = corpo[-1]
        q.aberta("Corpo", cor, shape_beira, material=mat, fora=volta(w, d, canto, y), dentro=volta(w - 2 * b, d - 2 * b, canto - b * 0.6, y), cima=True)
        q.aberta("Corpo", forro, shape_aneis, aneis=[anel_forro(w - 2 * b - 0.05, d - 2 * b - 0.05, canto, corpo[0][0] + 0.1), anel_forro(w - 2 * b, d - 2 * b, canto, y + self.FRESTA)],
                 tampa0=True, dentro=True)
        # a tampa: a casca com o topo, a beirada e o forro
        q.aberta("Tampa", cor, shape_aneis, material=mat, aneis=[volta(w, d, canto, yy) for yy, w, d in tampa], tampa1=True)
        y2, w, d = tampa[0]
        q.aberta("Tampa", cor, shape_beira, material=mat, fora=volta(w, d, canto, y2), dentro=volta(w - 2 * b, d - 2 * b, canto - b * 0.6, y2), cima=False)
        q.aberta("Tampa", forro, shape_aneis, aneis=[anel_forro(w - 2 * b, d - 2 * b, canto, y2), anel_forro(w - 2 * b - 0.16, d - 2 * b - 0.16, canto, tampa[-1][0] - 0.1)],
                 tampa1=True, dentro=True)
        # a luz: a fita da fresta, um tiquinho para fora, e o clarão de dentro (escondido até a tampa abrir)
        _, w, d = corpo[-1]
        q.aberta("Brilho", luz, shape_aneis, aneis=[anel(w + 0.025, d + 0.025, canto, y - 0.012), anel(w + 0.025, d + 0.025, canto, y + self.FRESTA + 0.012)], **NEON)
        q.aberta("Brilho", luz, shape_piso, pontos=anel_forro(w - 2 * b - 0.02, d - 2 * b - 0.02, canto, y - 0.13), **NEON)

    def corte(self, y):
        """A largura e o fundo da mala na altura y."""
        linhas = self.corpo if y <= self.y else self.tampa
        y = max(linhas[0][0], min(linhas[-1][0], y))
        for (y0, w0, d0), (y1, w1, d1) in zip(linhas, linhas[1:]):
            if y <= y1:
                t = (y - y0) / (y1 - y0)
                return w0 + (w1 - w0) * t, d0 + (d1 - d0) * t

    def frente(self, y, fora=0.0):
        return -self.corte(y)[1] / 2 - fora

    def adesivo(self, label, cor, contorno, x, y, giro=0.0, fora=0.012, material=""):
        """Uma figurinha colada na frente, inclinada com a parede da mala."""
        a, b = self.frente(y - 0.08), self.frente(y + 0.08)
        self.q.aberta(label, cor, shape_figura, pos=(x, y, self.frente(y)), rot=(math.degrees(math.atan2(b - a, 0.16)), 0, giro), material=material, pontos=contorno, alto=fora)

    def quina(self, label, cor, y0, y1, aba0, aba1, fora=0.04, material="", barriga=0.5):
        """As quatro cantoneiras: um pedaço de couro ou de aço abraçando cada canto entre y0 e y1. A aba (quanto entra nas paredes) muda de y0 para y1;
        a beirada encosta na parede e a `barriga` (onde, de y0 a y1: a dobra da parede, para ela não furar o couro) estufa."""
        for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            linhas = []
            for t in (0, barriga, 1):
                y = y0 + (y1 - y0) * t
                f = fora if t == barriga else 0.012
                w, d = self.corte(y)
                pts, rente = ([Vector(p) for p in anel(w + 2 * e, d + 2 * e, self.canto + e, y)] for e in (f, 0.008))
                aba = aba0 + (aba1 - aba0) * (t if aba0 < aba1 else t ** 2)
                antes, depois = (rente[4 * i - 1] - rente[4 * i]).normalized(), (rente[(4 * i + 4) % 16] - rente[4 * i + 3]).normalized()
                linhas.append([tuple(p) for p in [rente[4 * i] + antes * aba] + pts[4 * i:4 * i + 4] + [rente[4 * i + 3] + depois * aba]])
            self.q.aberta(label, cor, shape_retalho, material=material, frente=linhas, para=(sx, 0, sz))

    def friso(self, label, cor, y0, y1, fora=0.04, material=""):
        """Um cordão roliço em volta da mala."""
        aneis = []
        for y, f in ((y0, 0.0), ((y0 + y1) / 2, fora), (y1, 0.0)):
            w, d = self.corte(max(self.corpo[0][0], min(self.tampa[-1][0], y)))
            aneis.append(anel(w + 2 * f, d + 2 * f, self.canto + f, y))
        self.q.aberta(label, cor, shape_aneis, material=material, aneis=aneis)

    def dobradicas(self, cor, xs=(-0.6, 0.6), mat="Metal"):
        x0, y0, z0 = self.dobra
        for x in xs:
            self.q.cylinder("Corpo", cor, 0.3, 0.05, (x, y0, z0 + 0.01), axis="X", segments=5, material=mat)

    def alca(self, punho, ponta, w, y1, r, mat=""):
        """A alça em arco: as pontas de metal e o punho gordo no meio. O meio do punho (para a mão) é (0, y1, 0)."""
        y0 = self.tampa[-1][0]
        pts = [(-w / 2, y0, 0), (-w * 0.47, y0 + (y1 - y0) * 0.66, 0), (-w * 0.32, y1, 0), (w * 0.32, y1, 0), (w * 0.47, y0 + (y1 - y0) * 0.66, 0), (w / 2, y0, 0)]
        self.q.sweep("Alca", ponta, pts, r * 0.72, segments=5, caps=False, **METAL)
        self.q.tube("Alca", punho, [(-w * 0.29, y1, 0), (0, y1 + r * 0.15, 0), (w * 0.29, y1, 0)], [r, r * 1.18, r], segments=8, cap_rings=1, material=mat)
        for s in (-1, 1):
            self.q.dome("Tampa", ponta, r * 1.7, r * 0.8, pos=(s * w / 2, y0 - 0.01, 0), segments=7, rings=1, **METAL)

    def cadeado(self, n, x, largo, cores, cara="esperto", y=None, leve=True):
        """A chapinha da tampa por cima da fresta, com a argola, e o cadeado mascarado pendurado nela."""
        y = self.y + 0.075 if y is None else y
        z = min(self.frente(self.y - 0.1), self.frente(y)) - 0.03
        self.q.aberta("Tampa", cores[2], shape_figura, pos=(x, y + 0.05, z + 0.03), pontos=ret(largo * 0.6, 0.2, 0.05, 1), alto=0.055, **METAL)
        self.q.sweep("Tampa", cores[2], [(x, y + 0.055, z - 0.01), (x, y + 0.03, z - 0.095), (x, y - 0.045, z - 0.095), (x, y - 0.06, z - 0.01)], 0.03, segments=4, caps=False, **METAL)
        ponto = (x, y - 0.01, z - 0.05)
        self.m.spin(f"Cadeado{n}", ponto, (0, 0, 1))
        cadeado(Q(self.q, ponto, label=f"Cadeado{n}"), largo, cores, cara, leve)


def shape_retalho(bm, frente, para):
    """O pano do shape_pano sem a beirada."""
    a = [[bm.verts.new(p) for p in linha] for linha in frente]
    for r, t in zip(a, a[1:]):
        for j in range(len(r) - 1):
            bm.faces.new((r[j], r[j + 1], t[j + 1], t[j]))
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(Vector(para)) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def cadeado(q, w, cores, cara, leve=False):
    """O cadeado mascarado: a origem é o alto da argola, por onde ele pendura; `w` é a largura. cores: o corpo, a máscara, a argola. leve: com menos
    faces, para a mala que leva dois ou três."""
    cor, mascara, argola = cores
    r, t = 0.27 * w, 0.09 * w
    y = -0.86 * w  # o meio do corpo
    arco = [(-r, y + 0.3 * w, 0.0)] + [(r * math.cos(math.radians(a)), -r + r * math.sin(math.radians(a)) + 0.02, 0.0) for a in ((168, 90, 12) if leve else (180, 126, 90, 54, 0))] + [(r, y + 0.3 * w, 0.0)]
    q.sweep("Cadeado", argola, arco, t, segments=4 if leve else 5, caps=False, **METAL)
    alto, fundo = 0.84 * w, 0.42 * w

    def volta_z(e, z):
        return [(a, y + b, z) for a, b in ret(w * e, alto * e, 0.26 * w * e, 2)]
    casco = [volta_z(1.0, -fundo * 0.2), volta_z(0.84, -fundo / 2)]
    q.aberta("Cadeado", cor, shape_aneis, aneis=([volta_z(0.94, fundo / 2)] if leve else [volta_z(0.84, fundo / 2), volta_z(1.0, fundo * 0.2)]) + casco, tampa0=True, tampa1=True, **METAL)
    # a máscara de ladrão
    z = -fundo / 2 - 0.02 * w
    faixa = [[(u * w, y + (0.12 + sobe * h) * w, zz) for u, zz, h in ((-0.53, 0.04 * w, 0.12), (-0.38, z, 0.2), (0.0, z, 0.15), (0.38, z, 0.2), (0.53, 0.04 * w, 0.12))] for sobe in (-1, 1)]
    q.aberta("Cadeado", mascara, shape_retalho if leve else shape_pano, frente=faixa, **({"para": (0, 0, -1)} if leve else {"grossura": 0.05 * w}))
    # os olhos: a pálpebra é da cor da máscara e tapa um pedaço
    fecha = {"esperto": 0.0, "sono": 0.6, "bravo": 0.36}[cara]
    for s in (-1, 1):
        q.dome("Cadeado", BRANCO, 0.14 * w, 0.06 * w, pos=(s * 0.2 * w, y + 0.13 * w, z), rot=(-90, 0, 0), scale=(1, 1, 1.15), segments=9, rings=1)
        q.dome("Cadeado", TINTA, 0.08 * w, 0.03 * w, pos=(s * 0.175 * w, y + 0.11 * w, z - 0.036 * w), rot=(-90, 0, 0), scale=(1, 1, 1.1), segments=7, rings=1)
        if fecha > 0:
            q.aberta("Cadeado", mascara, shape_figura, pos=(s * 0.2 * w, y + (0.24 - 0.09 * fecha) * w, z - 0.03 * w), rot=(0, 0, s * (20 if cara == "bravo" else 0)),
                     pontos=[(-0.17 * w, -0.05 * w), (0.17 * w, -0.05 * w), (0.13 * w, 0.09 * w), (-0.13 * w, 0.09 * w)], alto=0.045 * w)
    # o buraco da chave: a boca
    boca = [(-0.09, -0.2), (0.09, -0.2), (0.05, -0.03), (0.085, 0.04), (0.0, 0.1), (-0.085, 0.04), (-0.05, -0.03)] if cara != "bravo" else [
        (-0.17, -0.1), (-0.06, -0.03), (0.06, -0.03), (0.17, -0.1), (0.1, 0.04), (0.0, 0.07), (-0.1, 0.04)]
    q.aberta("Cadeado", TINTA, shape_figura, pos=(0, y - 0.2 * w, -fundo / 2), pontos=[(u * w, v * w) for u, v in boca], alto=0.008, beira=False)


def mala_comum():
    """A mala de viagem da vó: couro marrom estufado, cintos, remendo, figurinhas de viagem e a meia presa na tampa. O cadeado é um dorminhoco."""
    couro, escuro, claro = C("B5703A"), C("6E3D20"), C("E0A562")
    a = Mala("MalaComum", [(0.07, 1.8, 0.7), (0.14, 1.96, 0.78), (0.38, 2.06, 0.82), (0.62, 2.0, 0.78)], [(0.67, 2.0, 0.78), (0.84, 2.02, 0.79), (0.98, 1.88, 0.68), (1.04, 1.62, 0.46)],
             0.22, couro, C("E9C98B"), C("FFE9A8"))
    m, q = a.m, a.q
    a.quina("Corpo", escuro, 0.08, 0.36, 0.2, 0.0)
    a.quina("Tampa", escuro, 0.8, 1.0, 0.0, 0.16)
    for s in (-1, 1):
        # os cintos, que dão a volta na tampa, com a fivela
        x = s * 0.68
        q.aberta("Corpo", escuro, shape_pano, frente=[[(x + u, y, a.frente(y, 0.035)) for u in (-0.085, 0.085)] for y in (0.09, 0.14, 0.38, 0.62)], grossura=0.05)
        cinto = [(0.67, a.frente(0.67, 0.035)), (0.84, a.frente(0.84, 0.035)), (0.99, a.frente(0.98, 0.03)), (1.07, a.frente(1.04, 0.0)), (1.07, 0.23)]
        q.aberta("Tampa", escuro, shape_pano, frente=[[(x + u, y, z) for u in (-0.085, 0.085)] for y, z in cinto], grossura=0.05, para=(0, 0.6, -1))
        q.loop("Corpo", LATAO, [(x + u, 0.44 + v, a.frente(0.44, 0.06)) for u, v in ((-0.13, -0.1), (0.13, -0.1), (0.13, 0.1), (-0.13, 0.1))], 0.03, normal=(0, 0, -1), segments=4, **METAL)
    # o remendo costurado e as figurinhas de viagem: o sol da praia, a estrela e o coração
    a.adesivo("Tampa", claro, ret(0.3, 0.2, 0.04, 1), 0.36, 0.83, -10, 0.02)
    for u, v in ((-0.1, 0.09), (0.1, 0.09), (-0.1, -0.09), (0.1, -0.09)):
        a.adesivo("Tampa", CREME, ret(0.025, 0.075), 0.36 + u, 0.83 + v, -10 + 25 * (u * v > 0), 0.032)
    a.adesivo("Corpo", C("2FB9C4"), roda(0.165, 12), -0.42, 0.36, 0, 0.016)
    a.adesivo("Corpo", C("FFD23F"), roda(0.085, 9), -0.42, 0.39, 0, 0.026)
    a.adesivo("Corpo", CREME, [(-0.145, -0.06), (0.145, -0.06), (0.09, -0.125), (-0.09, -0.125)], -0.42, 0.36, 0, 0.028)
    a.adesivo("Tampa", VERMELHO, estrela(0.12), -0.36, 0.84, 12, 0.02)
    a.adesivo("Corpo", ROSA, [(0, -0.12), (0.12, 0.02), (0.1, 0.1), (0.04, 0.1), (0, 0.05), (-0.04, 0.1), (-0.1, 0.1), (-0.12, 0.02)], 0.42, 0.33, 14, 0.018)
    # a ponta da meia que ficou para fora: as listras e o bico vermelho
    linha, raios = curve([(0.95, 0.655, -0.12), (1.06, 0.62, -0.14), (1.1, 0.46, -0.16), (1.09, 0.32, -0.2), (1.07, 0.22, -0.34)], [0.085, 0.09, 0.092, 0.105, 0.1], 2)
    gomos(q, "Corpo", (CREME, C("2FB9C4"), CREME, VERMELHO), linha, raios, lados=7, gordo=1.04, magro=0.98)
    a.dobradicas(LATAO)
    a.alca(escuro, LATAO, 0.76, 1.32, 0.075)
    a.cadeado(1, 0.0, 0.5, (LATAO, TINTA, ACO), "sono", leve=False)
    return m


def mala_rara():
    """A mala blindada de executivo: aço azul de frisos, moldura de aço, rodinhas, um mostrador nervoso e dois cadeados de cara fechada."""
    azul, escuro, claro = C("2F86E8"), C("1A469A"), C("8CC4FF")

    def frisos(w, d, r, y):
        """O contorno com os cinco frisos em pé, na frente."""
        base = lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], r, 3)
        passo = (w - 2 * r - 0.1) / 5
        dentes = []
        for i in range(5):
            x0 = -w / 2 + r + 0.05 + passo * (i + 0.5)
            dentes += [(x0 - passo * 0.36, -d / 2), (x0 - passo * 0.2, -d / 2 - 0.045), (x0 + passo * 0.2, -d / 2 - 0.045), (x0 + passo * 0.36, -d / 2)]
        return [(a, y, b) for a, b in base[:4] + dentes + base[4:]]
    a = Mala("MalaRara", [(0.12, 1.82, 0.62), (0.2, 1.98, 0.72), (0.62, 1.98, 0.72)], [(0.67, 1.98, 0.72), (0.96, 1.98, 0.72), (1.07, 1.8, 0.56)], 0.2, azul, C("16264F"), C("6FD2FF"),
             mat="Metal", contorno=frisos)
    m, q = a.m, a.q
    # a moldura de aço em volta da fresta, as cantoneiras e as rodinhas
    a.friso("Corpo", ACO, 0.52, 0.615, 0.055, "Metal")
    a.friso("Tampa", ACO, 0.675, 0.77, 0.055, "Metal")
    a.quina("Corpo", escuro, 0.14, 0.4, 0.12, 0.02)
    a.quina("Tampa", escuro, 0.82, 1.05, 0.02, 0.12)
    for s in (-1, 1):
        for z in (-0.24, 0.24):
            q.cylinder("Corpo", TINTA, 0.1, 0.09, (s * 0.72, 0.09, z), axis="X", segments=7)
    # o mostrador do meio, com o ponteiro no vermelho
    z = a.frente(0.35, 0.05)
    q.aberta("Corpo", ACO, k.shape_torno, pos=(0, 0.33, z + 0.05), rot=(-90, 0, 0), perfil=[(0.205, 0.0), (0.2, 0.07), (0.145, 0.092)], seg=12, topo=False, **METAL)
    q.aberta("Corpo", BRANCO, shape_figura, pos=(0, 0.33, z - 0.045), pontos=roda(0.15, 12), alto=0.0, beira=False)
    q.aberta("Corpo", C("FF6B5A"), shape_figura, pos=(0, 0.33, z - 0.057), pontos=[(0.0, 0.0), (0.135, 0.03), (0.125, 0.07), (0.09, 0.11), (0.05, 0.13)], alto=0.0, beira=False)
    q.aberta("Corpo", TINTA, shape_figura, pos=(0, 0.33, z - 0.06), rot=(0, 0, -42), pontos=[(-0.024, -0.03), (0.024, -0.03), (0.0, 0.13)], alto=0.012)
    # o aviso de perigo colado na tampa
    a.adesivo("Tampa", C("FFD23F"), lp.rounded_outline([(-0.13, -0.1), (0.13, -0.1), (0, 0.13)], 0.03, 1), 0.0, 0.87, 8, 0.06)
    a.adesivo("Tampa", TINTA, [(-0.016, -0.03), (0.016, -0.03), (0.022, 0.065), (-0.022, 0.065)], 0.0, 0.87, 8, 0.068)
    a.adesivo("Tampa", TINTA, roda(0.02, 6), 0.007, 0.815, 8, 0.068)
    a.dobradicas(ACO)
    a.alca(TINTA, ACO, 0.86, 1.36, 0.075)
    for i, x in enumerate((0.6, -0.6)):
        a.cadeado(i + 1, x, 0.44, (ACO, escuro, claro), "bravo", y=0.74)
    return m


def corrente(q, label, cor, pts, r=0.055):
    """A corrente que segue a linha: um elo de frente, um de lado. pts: um ponto por emenda."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector(a), Vector(b)
        u = (b - a).normalized()
        a, b = a - u * r * 1.1, b + u * r * 1.1
        if i % 2:
            q.limb(label, cor, tuple(a), tuple(b), r * 1.1, segments=6, rings=1, **METAL)
            continue
        v = u.cross(Vector((0, 0, 1)) if abs(u.z) < 0.8 else Vector((0, 1, 0))).normalized()
        meio, h = (a + b) / 2, (b - a).length / 2
        pontos = [meio + u * (h * p) + v * (h * 0.66 * o) for p, o in ((1, 0.0), (0.5, -1), (-0.5, -1), (-1, 0.0), (-0.5, 1), (0.5, 1))]
        q.loop(label, cor, [tuple(p) for p in pontos], r, normal=tuple(u.cross(v)), segments=3, **METAL)


def shape_dente(bm, w, h, p):
    """Um dente gordinho de quatro lados, colado na frente."""
    x, y, z = p
    base = [bm.verts.new((x + dx * w, y, z + dz)) for dx, dz in ((-1, 0.05), (0, -0.075), (1, 0.05))]
    ponta = bm.verts.new((x, y + h, z - 0.01))
    for a, b in zip(base, base[1:] + base[:1]):
        bm.faces.new((a, b, ponta))
    bm.faces.new(base[::-1])


def mala_epica():
    """A mala que morde: roxa, estufada, de chifrinho, olho de fera e dentes na fresta, amarrada com duas correntes e três cadeados bravos."""
    roxo, escuro = C("8E48F0"), C("4B1F96")
    a = Mala("MalaEpica", [(0.08, 1.8, 0.66), (0.18, 2.02, 0.78), (0.42, 2.14, 0.84), (0.66, 2.04, 0.78)], [(0.71, 2.04, 0.78), (0.87, 2.1, 0.82), (1.02, 1.96, 0.7), (1.1, 1.64, 0.44)],
             0.24, roxo, C("2A0F52"), C("E06BFF"))
    m, q = a.m, a.q
    m.separate("Corrente")
    a.quina("Corpo", escuro, 0.09, 0.4, 0.18, 0.0, barriga=0.29)
    for s in (-1, 1):
        # os chifrinhos dos cantos de cima
        q.limb("Tampa", CREME, (s * 0.93, 1.03, -0.08), (s * 1.09, 1.28, -0.12), 0.13, 0.02, segments=7, rings=1)
        # os olhos de fera
        g = Q(q, (s * 0.22, 0.95, a.frente(0.95) + 0.03), (16, s * -4, s * 14), label="Tampa")
        g.dome("Tampa", C("FFE14D"), 0.18, 0.09, rot=(-90, 0, 0), scale=(1, 1, 0.66), segments=12, rings=2)
        g.dome("Tampa", TINTA, 0.055, 0.03, pos=(-s * 0.03, 0.0, -0.075), rot=(-90, 0, 0), scale=(0.7, 1, 1.6), segments=7, rings=1)
        g.limb("Tampa", escuro, (-0.2, 0.085, -0.02), (0.2, 0.085, -0.02), 0.075, segments=6, rings=1)
    # os dentes: os de cima na tampa, os de baixo na caixa
    for i in range(7):
        x = (i - 3) * 0.235
        q.add("Tampa", CREME, shape_dente, w=0.105, h=-0.18, p=(x, 0.735, a.frente(0.735) - 0.02))
        if i < 6:
            q.add("Corpo", CREME, shape_dente, w=0.085, h=0.14, p=(x + 0.1175, 0.64, a.frente(0.64) - 0.02))
    a.dobradicas(ACO2)
    a.alca(escuro, ACO2, 0.76, 1.36, 0.08)
    # as duas correntes, de cima da tampa até o pé
    for s in (-1, 1):
        x = s * 0.5
        linha = [(1.16, 0.02), (1.12, -0.26), (0.92, a.frente(0.92, 0.08)), (0.66, a.frente(0.7, 0.09)), (0.38, a.frente(0.4, 0.08)), (0.1, a.frente(0.12, 0.05))]
        corrente(q, "Corrente", ACO, [(x, y, z) for y, z in linha])
    for i, x in enumerate((0.8, 0.0, -0.8)):
        a.cadeado(i + 1, x, 0.4, (OURO, escuro, ACO2), "bravo")
    return m


def mala_lendaria():
    """O baú do rei: todo de ouro, de pés de bola, com o olho mágico de porta na tampa (alguém olha de lá de dentro), a coroa em cima dele e três cadeados."""
    rubi, veludo = C("E8264F"), C("96164A")
    a = Mala("MalaLendaria", [(0.13, 1.84, 0.66), (0.22, 2.02, 0.77), (0.4, 2.1, 0.81), (0.6, 2.04, 0.77)], [(0.65, 2.04, 0.77), (0.86, 2.06, 0.78), (1.03, 1.92, 0.64), (1.13, 1.6, 0.38)],
             0.22, OURO, veludo, C("FFF0A0"), mat="Metal")
    m, q = a.m, a.q
    # os cordões de ouro velho em volta da fresta e as faixas com cravos
    a.friso("Corpo", OURO2, 0.5, 0.595, 0.045, "Metal")
    a.friso("Tampa", OURO2, 0.655, 0.75, 0.045, "Metal")
    for s in (-1, 1):
        for z in (-0.22, 0.22):
            q.sphere("Corpo", OURO2, 0.15, pos=(s * 0.82, 0.12, z), scale=(1.1, 0.8, 1.2), segments=7, rings=3, **METAL)
        x = s * 0.4
        faixa = [(0.14, 0.02), (0.22, 0.03), (0.4, 0.03), (0.52, 0.03)]
        q.aberta("Corpo", OURO2, shape_retalho, frente=[[(x + u, y, a.frente(y, f)) for u in (-0.07, 0.07)] for y, f in faixa], para=(0, 0, -1), **METAL)
        cinto = [(0.72, a.frente(0.72, 0.03)), (0.86, a.frente(0.86, 0.03)), (1.04, a.frente(1.03, 0.02)), (1.15, a.frente(1.13, 0.0)), (1.15, 0.19)]
        q.aberta("Tampa", OURO2, shape_retalho, frente=[[(x + u, y, z) for u in (-0.07, 0.07)] for y, z in cinto], para=(0, 0.6, -1), **METAL)
        # as joias: o rubi lapidado de cada lado
        q.aberta("Tampa", rubi, k.shape_torno, pos=(s * 0.72, 0.92, a.frente(0.92) - 0.0), rot=(-78, 0, 0), perfil=[(0.12, 0.0), (0.115, 0.035), (0.065, 0.08)], seg=8)
    # o olho mágico: o aro de porta, o olho de quem espia e a pálpebra de ouro
    g = Q(q, (0, 0.95, a.frente(0.95) - 0.015), (12, 0, 0), label="Tampa")
    g.torus("Tampa", OURO2, 0.25, 0.065, rot=(90, 0, 0), segments=12, tube_segments=4, **METAL)
    olho(g, "Tampa", (0, 0, 0.02), (0.225, 0.225, 0.15), (0.1, -0.05), pupila=0.5, palpebra=OURO, cai=32)
    # a coroa em cima dele, com as três pérolas
    pontas = [(-0.17, 0.0), (0.17, 0.0), (0.225, 0.18), (0.1, 0.1), (0.0, 0.22), (-0.1, 0.1), (-0.225, 0.18)]
    q.prism("Tampa", OURO, pontas, 0.08, pos=(0, 1.16, -0.31), rot=(-10, 0, 0), plane="XY", **METAL)
    for u, v in ((-0.225, 0.2), (0.0, 0.245), (0.225, 0.2)):
        q.dome("Tampa", C("7FE6FF"), 0.05, 0.05, pos=(u, 1.14 + v, -0.31 - 0.17 * v), rot=(-20, 0, 0), segments=6, rings=2)
    a.dobradicas(OURO2)
    a.alca(veludo, OURO2, 0.9, 1.44, 0.085)
    for i, x in enumerate((0.72, 0.0, -0.72)):
        a.cadeado(i + 1, x, 0.42, (OURO, TINTA, ACO), "esperto", y=0.67)
    return m


# --------------------------------------------------------------------------------------------------------------------------- a bancada

MADEIRA, MADEIRA2, MADEIRA3 = C("D98A46"), C("A65E2C"), C("F0B068")
LUGARES = ((-2.7, 2.9, 0.9), (0.0, 2.9, 0.9), (2.7, 2.9, 0.9))  # onde cada mala fica
GANCHOS = [(x, y, 3.0) for y in (9.0, 7.4) for x in (-3, -1, 1, 3)]  # o meio das costas de cada achado: acima da cabeça do Zé, que não tapa nenhum
PLACA = ((0.0, 1.52, -0.14), (4.1, 1.16))  # o meio da face lisa da placa de lâmpadas (olha para -Z; a contagem) e o tamanho dela
LETREIRO = ((0.0, 10.4, 2.84), (4.7, 0.84))  # o mesmo do letreiro de cima (o nome da oficina)
GAVETA = 0.85  # quanto a gaveta abre


def chave(q, label, cor, alto, r, material="Metal"):
    """Uma chave pendurada pela argola: a origem é o alto da argola."""
    q.torus(label, cor, r, r * 0.36, pos=(0, -r, 0), rot=(90, 0, 0), segments=8, tube_segments=4, material=material)
    q.box(label, cor, (r * 0.52, alto - 2 * r, r * 0.5), (0, -r - alto / 2, 0), material=material)
    q.box(label, cor, (r * 0.95, r * 0.45, r * 0.42), (r * 0.6, -alto + r * 0.32, 0), material=material)
    q.box(label, cor, (r * 0.75, r * 0.4, r * 0.42), (r * 0.5, -alto + r * 1.15, 0), material=material)


def mala_bancada():
    """A oficina: o tampo de madeira com os três tapetinhos das malas, em cima de um cofre e de um gaveteiro de oficina; a placa na frente; atrás, o painel
    com os oito pratos dos achados, a fileira de chaves e, em cima, o letreiro com a cara do dono."""
    m = Peca("MalaBancada", 5000, view=(0.55, 0.4, -1.4))
    m.slide("Gaveta", (0, 0, -1), GAVETA)
    for label in ("Placa", "Letreiro", "Painel", "Tampo", "Moldura"):
        m.separate(label)
    q = Q(m)

    # o tampo gordo e os três tapetinhos
    contorno = lp.rounded_outline([(-4.0, -0.02), (4.0, -0.02), (4.0, 1.62), (-4.0, 1.62)], 0.22, 3)
    q.slab("Tampo", MADEIRA, contorno, 0.34, pos=(0, 2.7, 0), plane="XZ", bevel=0.1, segments=2, **WOOD)
    for z in (0.2, 1.52):
        q.box("Tampo", MADEIRA2, (7.5, 0.02, 0.035), (0, 2.868, z), **WOOD)
    for x, _, z in LUGARES:
        fora = [(a, b) for a, b in ret(2.34, 1.06, 0.2, 2)]
        q.aberta("Tapete", C("1F8A84"), shape_figura, pos=(x, 2.868, z), rot=(90, 0, 0), pontos=fora, alto=0.032)
        q.loop("Tapete", CREME, [(x + a * 0.9, 2.9, z + b * 0.84) for a, b in fora], 0.022, 0.008, normal=(0, 1, 0), segments=3)

    # a frente: as tábuas escuras e a placa com as lâmpadas em volta
    for i in range(3):
        q.aberta("Tampo", MADEIRA2, shape_figura, pos=(0, 0.55 + 0.78 * i, 0.3), pontos=ret(4.9, 0.72), alto=0.16, **WOOD)
    q.aberta("Tampo", C("5E3318"), shape_figura, pos=(0, 1.4, 0.3), pontos=ret(4.9, 2.5), alto=0.04, beira=False, costas=True)
    (px, py, pz), (pw, ph) = PLACA
    q.aberta("Placa", C("232B52"), shape_figura, pos=(px, py, pz + 0.16), pontos=ret(pw + 0.12, ph + 0.12, 0.16, 3), alto=0.16)
    q.loop("Moldura", OURO, [(px + a, py + b, pz + 0.06) for a, b in ret(pw + 0.2, ph + 0.2, 0.2, 3)], 0.1, 0.13, normal=(0, 0, -1), segments=6, **METAL)
    luzes = [(-pw / 2 + pw * i / 5, s * (ph / 2 + 0.1)) for i in range(6) for s in (-1, 1)]
    for u, v in luzes:
        q.dome("Lampada", C("FFE9A0"), 0.065, 0.06, pos=(px + u, py + v, pz - 0.055), rot=(-90, 0, 0), segments=7, rings=2, **NEON)
    for s in (-1, 1):
        q.limb("Moldura", ACO2, (s * 1.5, 2.55, 0.06), (s * 1.5, 2.2, 0.0), 0.05, segments=6, rings=1, **METAL)

    # o cofre (do lado +X): a porta, o segredo e a alavanca
    g = Q(q, (3.12, 1.34, 0.78))
    verde, verde2 = C("1FA79A"), C("14746E")
    g.slab("Cofre", verde, ret(1.6, 2.36, 0.26, 3), 1.4, plane="XY", bevel=0.12, segments=2)
    g.aberta("Cofre", verde2, shape_figura, pos=(0, 0, -0.7), pontos=ret(1.24, 1.98, 0.18, 2), alto=0.03)
    g.aberta("Cofre", verde, shape_figura, pos=(0, 0, -0.73), pontos=ret(1.12, 1.86, 0.15, 2), alto=0.07)
    g.cylinder("Cofre", ACO, 0.1, 0.32, (0, 0.38, -0.84), axis="Z", segments=16, bevel=0.03, **METAL)
    g.cylinder("Cofre", TINTA, 0.12, 0.2, (0, 0.38, -0.9), axis="Z", segments=12, bevel=0.03)
    g.box("Cofre", CREME, (0.045, 0.13, 0.03), (0, 0.48, -0.965))
    for i in range(3):
        a = math.radians(90 + 120 * i)
        g.limb("Cofre", OURO, (0, -0.36, -0.86), (0.27 * math.cos(a), -0.36 + 0.27 * math.sin(a), -0.86), 0.05, 0.065, segments=6, rings=1, **METAL)
    g.sphere("Cofre", OURO, 0.1, pos=(0, -0.36, -0.87), segments=8, rings=5, **METAL)
    for y in (-0.6, 0.6):
        g.cylinder("Cofre", ACO2, 0.36, 0.07, (0.66, y, -0.74), segments=7, **METAL)

    # o gaveteiro vermelho de oficina (do lado -X), com a gaveta de cima meio aberta
    g = Q(q, (-3.12, 1.34, 0.78))
    vermelho, vermelho2 = C("E5413B"), C("A92A2C")
    g.slab("Gaveteiro", vermelho, ret(1.6, 2.36, 0.2, 3), 1.4, plane="XY", bevel=0.1, segments=2)
    for y in (-0.7, -0.02):
        g.aberta("Gaveteiro", vermelho2, shape_figura, pos=(0, y, -0.7), pontos=ret(1.36, 0.6, 0.08, 1), alto=0.02)
        g.aberta("Gaveteiro", vermelho, shape_figura, pos=(0, y, -0.72), pontos=ret(1.28, 0.52, 0.08, 1), alto=0.06)
        g.tube("Gaveteiro", ACO, [(-0.34, y + 0.06, -0.76), (-0.32, y + 0.06, -0.86), (0.32, y + 0.06, -0.86), (0.34, y + 0.06, -0.76)], 0.045, segments=6, cap_rings=1, **METAL)
    g.aberta("Gaveteiro", TINTA, shape_figura, pos=(0, 0.72, -0.7), pontos=ret(1.36, 0.62, 0.08, 1), alto=0.015)
    y0, z0 = 0.72, -0.24
    g.aberta("Gaveta", vermelho2, shape_aneis, aneis=[[(a, y0 + y, z0 + b) for a, b in ret(1.2, 1.0)] for y in (-0.25, 0.12)], tampa0=True)
    g.aberta("Gaveta", vermelho2, shape_aneis, aneis=[[(a, y0 + y, z0 + b) for a, b in ret(1.12, 0.92)] for y in (-0.21, 0.12)], tampa0=True, dentro=True)
    g.aberta("Gaveta", vermelho, shape_figura, pos=(0, y0, z0 - 0.5), pontos=ret(1.3, 0.56, 0.08, 1), alto=0.09)
    g.tube("Gaveta", ACO, [(-0.34, y0 + 0.02, z0 - 0.57), (-0.32, y0 + 0.02, z0 - 0.68), (0.32, y0 + 0.02, z0 - 0.68), (0.34, y0 + 0.02, z0 - 0.57)], 0.045, segments=6, cap_rings=1, **METAL)
    # a bagunça da gaveta: a banana, a chave inglesa e a chave de reserva pendurada para fora
    g.tube("Gaveta", C("FFD93B"), [(-0.45, y0 + 0.0, z0 - 0.3), (-0.2, y0 + 0.13, z0 - 0.34), (0.08, y0 + 0.14, z0 - 0.3), (0.28, y0 + 0.02, z0 - 0.26)], [0.04, 0.1, 0.1, 0.035], segments=6, cap_rings=1)
    g.limb("Gaveta", ACO2, (0.4, y0 - 0.1, z0 - 0.1), (0.42, y0 + 0.3, z0 - 0.36), 0.06, 0.09, segments=6, rings=1, **METAL)
    chave(Q(g, (0.44, y0 + 0.32, z0 - 0.62), (0, 0, 8)), "Gaveta", OURO, 0.46, 0.1)

    # o painel: a chapa, as ripas de trás, a moldura e os pés
    q.box("Painel", C("2C5F78"), (7.5, 7.3, 0.1), (0, 6.3, 3.12), bevel=0.02)
    for s in (-1, 1):
        q.box("Moldura", MADEIRA, (0.34, 10.2, 0.3), (s * 3.83, 5.1, 3.06), bevel=0.09, segments=2, **WOOD)
    q.box("Moldura", MADEIRA, (7.4, 0.3, 0.3), (0, 2.68, 3.06), bevel=0.09, segments=2, **WOOD)
    # nas costas, o rabo dele, gordo e listrado: o painel é o próprio Zé. Cada anel é a esquerda, o meio (que desce, e a listra fica roliça) e a direita
    rabo = [(-0.35, 9.8, 0.56), (-0.02, 9.0, 0.76), (0.3, 8.1, 0.94), (0.42, 7.1, 1.06), (0.25, 6.1, 1.1), (-0.2, 5.15, 1.04), (-0.8, 4.35, 0.88), (-1.75, 3.75, 0.0)]
    aneis = []
    for i, (x, y, meia) in enumerate(rabo):
        (x0, y0, _), (x1, y1, _) = rabo[max(i - 1, 0)], rabo[min(i + 1, len(rabo) - 1)]
        desce = Vector((x1 - x0, y1 - y0)).normalized() if i else Vector((0, -1))
        lado = Vector((-desce.y, desce.x))
        aneis.append((Vector((x, y)) + lado * meia, Vector((x, y)) + desce * 0.22 * meia * min(i, 1), Vector((x, y)) - lado * meia, lado))
    for i, (a, b) in enumerate(zip(aneis, aneis[1:])):
        if i < len(rabo) - 2:
            volta = [a[0], (a[0] + b[0]) / 2 + a[3] * 0.1, b[0], b[1], b[2], (a[2] + b[2]) / 2 - a[3] * 0.1, a[2], a[1]]
        else:  # a ponta redonda
            meia = rabo[i][2]
            volta = [a[0], (a[0] + b[1]) / 2 + a[3] * 0.36 * meia, b[1] + a[3] * 0.26 * meia, b[1] - a[3] * 0.26 * meia, (a[2] + b[1]) / 2 - a[3] * 0.36 * meia, a[2], a[1]]
        meio = (a[1] + b[1]) / 2
        q.aberta("Painel", (MASCARA, PELO)[i % 2], shape_figura, pos=(-meio.x, meio.y, 3.165), rot=(0, 180, 0), pontos=[tuple(p - meio) for p in volta], alto=0.07)
    # os oito pratos com o gancho dourado
    for x, y, z in GANCHOS:
        q.aberta("Prato", OURO2, shape_figura, pos=(x, y, 3.07), pontos=roda(0.77, 18), alto=0.055, **METAL)
        q.aberta("Prato", C("1B3A52"), shape_figura, pos=(x, y, 3.0), pontos=roda(0.68, 18), alto=0.0, beira=False)
        q.tube("Gancho", OURO, [(x, y + 0.02, 3.02), (x, y - 0.03, 2.86), (x, y + 0.02, 2.76), (x, y + 0.13, 2.74)], 0.045, segments=5, cap_rings=1, **METAL)
        q.dome("Gancho", OURO, 0.13, 0.05, pos=(x, y + 0.02, 3.0), rot=(-90, 0, 0), segments=8, rings=1, **METAL)
    # a fileira de chaves grandes, com o meio livre para a cara dele
    q.box("Moldura", MADEIRA3, (6.9, 0.2, 0.08), (0, 6.26, 3.05), bevel=0.03, **WOOD)
    for x, cor, alto, r, giro in ((-3.05, OURO, 1.3, 0.26, 5), (-1.95, C("FF7A59"), 1.05, 0.21, -5), (1.95, C("4FC3E8"), 1.2, 0.21, 5), (3.05, ACO, 1.1, 0.25, -5)):
        q.limb("Gancho", OURO2, (x, 6.26, 3.03), (x, 6.29, 2.88), 0.04, segments=5, rings=1, **METAL)
        chave(Q(q, (x, 6.34, 2.93), (0, 0, giro)), "Chave", cor, alto, r)

    # o letreiro: a testa do Zé, de orelha em pé, com o nome da oficina no meio
    (px, py, pz), (pw, ph) = LETREIRO
    q.slab("Testa", PELO, ret(8.1, 1.2, 0.42, 3), 0.3, pos=(0, py, 3.05), plane="XY", bevel=0.09, segments=1)
    q.aberta("Letreiro", C("FFF1D6"), shape_figura, pos=(px, py, pz + 0.12), pontos=ret(pw + 0.1, ph + 0.06, 0.2, 3), alto=0.12)
    for s in (-1, 1):
        g = Q(q, (s * 3.2, py + 0.02, 2.9))
        g.aberta("Testa", MASCARA, shape_figura, pontos=[(x * s, y) for x, y in ((-0.66, -0.1), (-0.5, -0.38), (-0.1, -0.5), (0.36, -0.42), (0.64, -0.12), (0.6, 0.24), (0.3, 0.44), (-0.16, 0.42), (-0.52, 0.24))], alto=0.05)
        g.dome("Testa", BRANCO, 0.33, 0.14, pos=(-s * 0.06, 0.0, -0.05), rot=(-90, 0, 0), segments=14, rings=2)
        g.dome("Testa", TINTA, 0.2, 0.06, pos=(-s * 0.13, -0.07, -0.155), rot=(-90, 0, 0), segments=11, rings=1)
        g.dome("Testa", BRANCO, 0.07, 0.03, pos=(-s * 0.13 - 0.06, 0.03, -0.2), rot=(-90, 0, 0), segments=7, rings=1)
        orelha = [(-0.52, -0.1), (0.52, -0.1), (0.56, 0.22), (0.42, 0.56), (0.12, 0.74), (-0.2, 0.68), (-0.46, 0.38)]
        g = Q(q, (s * 3.2, py + 0.56, 3.05), (0, 0, -s * 14))
        g.slab("Testa", PELO, [(x * s, y) for x, y in orelha], 0.26, plane="XY", bevel=0.08, segments=1)
        g.aberta("Testa", MASCARA, shape_figura, pos=(0, 0.04, -0.12), pontos=[(x * s * 0.62, y * 0.68) for x, y in orelha], alto=0.03)
    return m


def build():
    return [mala_bancada(), ze_gazua(), mala_comum(), mala_rara(), mala_epica(), mala_lendaria()]


if __name__ == "__main__":
    lp.run(build)
