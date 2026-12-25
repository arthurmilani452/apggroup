"""O Barão Toucinho (contrato senha.md): o porquinho-cofre de porcelana da praça, que troca a senha todo dia, e a miniatura dele que vai para o
salão da casa de quem abre muitos cofres.

Porcelana branca pintada de azul, como a louça da vovó, sentado de barriga para a frente numa almofada de veludo. Ele se acha rico: cartola,
monóculo e nariz empinado. Mas a louça já caiu no chão e foi colada com fita, e a cartola ainda está com a etiqueta da loja.

Origem no chão, no meio; a frente para -Z (+X é a esquerda de quem olha).

  BaraoToucinho   5 de largura, 6,5 de altura, até 4.500 triângulos
      Barriga     o disco da frente, com o aro dourado; as quatro janelas lisas são peças só delas, na ordem de leitura de quem olha
      Janela1-4   0,95 x 0,95, todas no mesmo plano, de frente
      OrelhaE/D, OlhoE/D (as pálpebras), Focinho, Cartola, Monoculo, Rabo: peças só delas; o ponto e o eixo do giro vão no models.json
      Placa       a chapinha dourada do pedestal, lisa (o nome é a tela que escreve)
  Porquinho       a miniatura, 1,6 de altura, até 600 triângulos; a cor da louça vem do Color_Corpo (bronze, prata, ouro)

Rodar: python3 avenida/art/blender/build_all.py Toucinho"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim, on_ball  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import METAL, Peca, Q, no_torno, ret, roda, shape_aneis, shape_casca, shape_figura  # noqa: E402

LOUCA, LUSTRO, SOMBRA = C("E9EFFA"), C("FFFFFF"), C("BFD0F3")  # a porcelana, o brilho pintado e o sombreado azulado
AZUL, AZUL2, MARINHO = C("2F5BD0"), C("86AAF5"), C("1F2A56")  # a tinta das flores, a aguada e o pedestal
OURO, OURO2 = C("FFC634"), C("E08E1E")
ROSA, ROSA2, VINHO = C("FF9DB4"), C("FFC3D0"), C("8E2F4F")
VELUDO, VELUDO2 = C("D9304A"), C("A81F3A")
TINTA, BRANCO, JANELA = C("24263A"), C("FFFFFF"), C("27346B")
FITA, TRINCO, AMARELO = C("F0CF86"), C("4A5C94"), C("FFD84A")

BARRIGA_Y = 3.0


def oval(a, b, n, e=2.0, cx=0.0, cy=0.0, giro=0.0):
    """Volta de n pontos (x, y) de uma superelipse: e = 2 é a elipse; maior, mais quadrada (de cantos redondos)."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n + giro
        c, s = math.cos(t), math.sin(t)
        out.append((cx + a * math.copysign(abs(c) ** (2 / e), c), cy + b * math.copysign(abs(s) ** (2 / e), s)))
    return out


def shape_bola(bm, h, seg=20, aneis=9, some=None):
    """Elipsoide de meios-eixos h com os polos em Z (a volta redonda de quem olha de frente). some(p): a face com todos os cantos aí não nasce
    (o que se enterra em outra peça)."""
    linhas = [[(0, 0, -h[2])] * seg]
    for j in range(1, aneis):
        a = math.pi * j / aneis
        linhas.append([(h[0] * math.sin(a) * math.cos(2 * math.pi * i / seg), h[1] * math.sin(a) * math.sin(2 * math.pi * i / seg), -h[2] * math.cos(a)) for i in range(seg)])
    linhas.append([(0, 0, h[2])] * seg)
    vs = [[bm.verts.new(linha[0])] * seg if j in (0, aneis) else [bm.verts.new(p) for p in linha] for j, linha in enumerate(linhas)]
    for a, b in zip(vs, vs[1:]):
        for i in range(seg):
            i2 = (i + 1) % seg
            face = []
            for v in (a[i], b[i], b[i2], a[i2]):
                if v not in face:
                    face.append(v)
            if some and all(some(v.co) for v in face):
                continue
            bm.faces.new(face)
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(f.calc_center_median()) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


class Pele:
    """A superfície de uma forma já no lugar dela, para pintar em cima: o ponto (e o lado de fora) onde um raio bate."""

    def __init__(self, shape, matriz, **kw):
        bm = bmesh.new()
        shape(bm, **kw)
        bmesh.ops.transform(bm, matrix=matriz, verts=bm.verts)
        bm.normal_update()
        self.tree = BVHTree.FromBMesh(bm, epsilon=0.0)
        bm.free()

    def bate(self, de, para):
        d = (Vector(para) - Vector(de)).normalized()
        p, n, _, _ = self.tree.ray_cast(Vector(de), d)
        if p is None:
            p, n, _, _ = self.tree.find_nearest(Vector(para))
        return p, (n if n.dot(d) < 0 else -n)


class Pincel:
    """Pinta desenhos chatos [(a, b), ...] na pele: a para a DIREITA de quem olha a pele de fora, b para cima, a partir do ponto em que o raio de
    `de` para `alvo` bate. Cada canto do desenho é projetado, então ele acompanha a curva."""

    def __init__(self, m, label, pele, de, alvo, giro=0.0, tam=1.0):
        self.m, self.label, self.pele = m, label, pele
        p, n = pele.bate(de, alvo)
        self.p, self.n, self.tam = p, n.normalized(), tam
        cima = Vector((0, 1, 0)) - self.n * self.n.y
        if cima.length < 0.2:
            cima = Vector((0, 0, 1)) - self.n * self.n.z
        cima.normalize()
        lado = cima.cross(self.n).normalized()  # a direita de quem olha de fora
        g = math.radians(giro)
        self.a, self.b = lado * math.cos(g) + cima * math.sin(g), cima * math.cos(g) - lado * math.sin(g)

    def ponto(self, a, b, fora):
        q = self.p + self.a * a * self.tam + self.b * b * self.tam
        p, n = self.pele.bate(q + self.n * 0.7, q - self.n * 0.2)
        return p + n * fora

    def leque(self, cor, pontos, meio=None, fora=0.022, material="", largo=False):
        """Um desenho cheio, em leque a partir do meio. largo: com uma volta a mais no caminho, para o desenho grande não afundar na curva."""
        c = meio or (sum(p[0] for p in pontos) / len(pontos), sum(p[1] for p in pontos) / len(pontos))
        voltas = [[self.ponto(a, b, fora) for a, b in pontos]]
        if largo:
            voltas.append([self.ponto(c[0] + (a - c[0]) * 0.52, c[1] + (b - c[1]) * 0.52, fora + 0.01) for a, b in pontos])
        k.junta(self.m, self.label, cor, shape_leque3, None, material, voltas=voltas, meio=self.ponto(*c, fora + 0.014), para=self.n)

    def chapa(self, cor, pontos, fora=0.022):
        """Um desenho miúdo e cheio, numa face só."""
        k.junta(self.m, self.label, cor, shape_face, None, "", pontos=[self.ponto(a, b, fora) for a, b in pontos], para=self.n)

    def traco(self, cor, pontos, larg, fora=0.022):
        """Um risco de pincel, mais fino nas pontas. larg: a largura no meio."""
        esq, dir_ = [], []
        n = len(pontos)
        for i, (a, b) in enumerate(pontos):
            a0, b0 = pontos[max(i - 1, 0)]
            a1, b1 = pontos[min(i + 1, n - 1)]
            c = math.hypot(a1 - a0, b1 - b0) or 1
            w = larg / 2 * (0.3 + 0.7 * math.sin(math.pi * (0.12 + 0.76 * i / (n - 1))))
            na, nb = -(b1 - b0) / c * w, (a1 - a0) / c * w
            esq.append(self.ponto(a + na, b + nb, fora))
            dir_.append(self.ponto(a - na, b - nb, fora))
        k.junta(self.m, self.label, cor, k.shape_grade, None, "", linhas=[esq, dir_], para=self.n)

    # ---- os desenhos da louça
    def flor(self, r=0.34, giro=0, miolo=OURO, cor=AZUL, miuda=False, a=0.0, b=0.0):
        """Uma flor de cinco pétalas gordas, com o miolo dourado. miuda: com menos pontas."""
        petala = [(-36, 0.5), (-19, 0.97), (19, 0.97)] if miuda else [(-36, 0.46), (-25, 0.84), (-10, 1.0), (10, 1.0), (25, 0.84)]
        pet = [(a + r * f * math.cos(math.radians(giro + 90 + 72 * i + g)), b + r * f * math.sin(math.radians(giro + 90 + 72 * i + g))) for i in range(5) for g, f in petala]
        self.leque(cor, pet, (a, b), fora=0.028)
        self.chapa(miolo, [(a + x, b + y) for x, y in roda(r * 0.28, 6 if miuda else 8)], fora=0.055)

    def folha(self, a, b, giro, comp=0.34, larg=0.15, cor=AZUL2):
        g = math.radians(giro)
        pts = [(0, 0), (0.3, -0.5), (0.65, -0.42), (1, 0), (0.65, 0.42), (0.3, 0.5)]
        self.chapa(cor, [(a + comp * u * math.cos(g) - larg * v * math.sin(g), b + comp * u * math.sin(g) + larg * v * math.cos(g)) for u, v in pts], fora=0.018)

    def fita(self, a, b, comp, larg, giro, cor=None, passos=4):
        """Um pedaço de fita colada: acompanha a curva e tem a ponta rasgada."""
        g = math.radians(giro)
        linhas = []
        for v in (-1, 0, 1):
            linha = []
            for i in range(passos + 1):
                u = (i / passos - 0.5) * comp + (0.03 * (1 if v else -1) if i in (0, passos) else 0)
                linha.append(self.ponto(a + u * math.cos(g) - v * larg / 2 * math.sin(g), b + u * math.sin(g) + v * larg / 2 * math.cos(g), 0.04))
            linhas.append(linha)
        k.junta(self.m, self.label, cor or FITA, k.shape_grade, None, "", linhas=linhas, para=self.n)

    def bola(self, a, b, r=0.06, cor=AZUL, n=6):
        self.chapa(cor, [(a + x, b + y) for x, y in roda(r, n)])


def shape_face(bm, pontos, para):
    f = bm.faces.new([bm.verts.new(p) for p in pontos])
    bm.normal_update()
    if f.normal.dot(Vector(para)) < 0:
        bmesh.ops.reverse_faces(bm, faces=[f])


def shape_leque3(bm, voltas, meio, para):
    aneis = [[bm.verts.new(p) for p in linha] for linha in voltas]
    for a, b in zip(aneis, aneis[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    vs, c = aneis[-1], bm.verts.new(meio)
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((a, b, c))
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(Vector(para)) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def shape_risco(bm, linhas):
    """Um risco deitado numa superfície redonda em volta do eixo Y, virado para fora."""
    k.shape_grade(bm, linhas)
    bm.normal_update()
    if sum(f.normal.dot(Vector((c.x, 0, c.z))) for f in bm.faces for c in [f.calc_center_median()]) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def shape_forro(bm, w, h, d, tam, corte=None):
    """O rosa de dentro da orelha: um pedaço da casca do elipsoide (w, h, d), virado para -Z, de `tam` do tamanho dela. corte: (y, lado), só um dos pedaços."""
    n = 14
    voltas = [[(w * r * math.cos(2 * math.pi * i / n), h * r * math.sin(2 * math.pi * i / n), -d * math.sqrt(1 - r * r) - 0.016) for i in range(n)] for r in (tam, tam * 0.5)]
    shape_leque3(bm, voltas, (0, 0, -d - 0.016), (0, 0, -1))
    if corte:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, corte[0], 0), plane_no=(0, corte[1], 0), clear_inner=True)


def shape_filete(bm, fora, dentro, alto, fundo=0.0):
    """Moldura fininha virada para -Z: sobe da parede até a crista e desce para dentro até `fundo`."""
    crista = [((a[0] * 0.55 + b[0] * 0.45), (a[1] * 0.55 + b[1] * 0.45)) for a, b in zip(fora, dentro)]
    k.shape_grade(bm, [[(x, y, 0.0) for x, y in fora], [(x, y, -alto) for x, y in crista], [(x, y, -fundo) for x, y in dentro]], fechada=True, para=(0, 0, -1))


def shape_corte(bm, molde, no, onde, lado, dados):
    """Só a parte de uma forma do lado do plano para onde `lado` aponta: os pedaços da orelha quebrada."""
    molde(bm, **dados)
    bmesh.ops.transform(bm, matrix=no, verts=bm.verts)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=onde, plane_no=lado, clear_inner=True)


def volta(contorno, z):
    return [(x, y, z) for x, y in contorno]


# ------------------------------------------------------------------------------------------------------------------------------------ o Barão

ARO_Z, FRENTE_Z = -1.2, -1.9  # onde o aro dourado encosta no corpo e o plano das janelas
ARO = (2.36, 1.42)  # os meios-eixos do aro
PLANO = (2.17, 0.62)  # a parte lisa da barriga, em volta das janelas
VAO = 0.075  # entre as janelas
LADO = 0.95
FOCINHO = [(0.58, 0.0), (0.64, 0.2), (0.64, 0.4), (0.57, 0.54), (0.46, 0.585)]
CABECA, MEIOS, NARIZ = (0, 4.66, -0.56), (1.78, 1.08, 1.5), 9  # o meio da cabeça, os meios-eixos e quanto o nariz empina (graus)


def janelas():
    """O meio de cada janela, na ordem de quem olha (da esquerda, +X, para a direita)."""
    return [((1.5 - i) * (LADO + VAO), BARRIGA_Y) for i in range(4)]


def pata(q, a, b, r0, r1, casco, sola=None, seg=14):
    """Uma pata de `a` até `b`: a manga de louça, que afina de r0 a r1, e o casco pintado de azul, com a sola de `sola` (cor) se ela aparece."""
    d = Vector(b) - Vector(a)
    g = Q(q, a, aim(d))
    n = d.length
    g.aberta("Corpo", LOUCA, k.shape_torno, perfil=[(r0 * 0.5, -r0 * 0.84), (r0 * 0.87, -r0 * 0.48), (r0, 0), ((r0 + r1) / 2 + 0.03, n * 0.55), (r1, n)], seg=seg, base=True, topo=False)
    if sola:
        g.aberta("Corpo", AZUL, k.shape_torno, perfil=[(r1 * 0.99, n - 0.02), (r1 + 0.05, n + casco * 0.35), (r1 * 0.8, n + casco)], seg=seg, topo=False)
        g.aberta("Corpo", sola, k.shape_torno, perfil=[(r1 * 0.82, n + casco - 0.01), (r1 * 0.5, n + casco + 0.04), (0, n + casco + 0.05)], seg=seg)
    else:
        g.aberta("Corpo", AZUL, k.shape_torno, perfil=[(r1 * 0.99, n - 0.02), (r1 + 0.05, n + casco * 0.35), (r1 * 0.72, n + casco * 0.88), (0, n + casco)], seg=seg)
    return g, n + casco


def barao(vista=(0.25, 0.1, -1.4)):
    m = Peca("BaraoToucinho", 6300, view=vista)
    cab = Q(m, CABECA, (NARIZ, 0, 0))
    H = MEIOS

    def mundo(p):
        return tuple(cab.at @ Vector(p))
    olho_c = {s: (s * 0.77, 0.4, -H[2] * math.sqrt(1 - (0.77 / H[0]) ** 2 - (0.4 / H[1]) ** 2) + 0.06) for s in (-1, 1)}
    foc = (0, -0.25, -1.24)
    m.spin("Barriga", (0, BARRIGA_Y, ARO_Z), (0, 0, 1))
    for i in range(4):
        m.separate(f"Janela{i + 1}")
    m.spin("OrelhaE", mundo((-1.12, 0.74, 0.05)), (0, 0, 1))
    m.spin("OrelhaD", mundo((1.12, 0.74, 0.05)), (0, 0, 1))
    m.spin("OlhoE", mundo(olho_c[-1]), (1, 0, 0))
    m.spin("OlhoD", mundo(olho_c[1]), (1, 0, 0))
    m.spin("Focinho", mundo(foc), (1, 0, 0))
    m.spin("Cartola", mundo((0.1, 0.92, 0.2)), (0, 0, 1))
    m.spin("Monoculo", mundo((-1.2, 0.3, -1.2)), (0, 0, 1))
    m.spin("Rabo", (0, 2.5, 1.9), (0, 0, 1))
    m.separate("Placa")
    q = Q(m)

    # ---- o pedestal redondo e a almofada de veludo, com o cordão dourado
    q.aberta("Corpo", MARINHO, k.shape_torno, perfil=[(2.5, 0.0), (2.5, 0.2), (2.36, 0.33), (1.9, 0.33)], seg=22, topo=False)
    q.aberta("Corpo", VELUDO, k.shape_torno, perfil=[(2.02, 0.3), (2.3, 0.45), (2.38, 0.68), (2.25, 0.98), (1.7, 1.14), (0, 1.12)], seg=24)
    q.aberta("Corpo", OURO, k.shape_torno, perfil=[(2.37, 0.58), (2.46, 0.66), (2.37, 0.74)], seg=24, topo=False)

    # ---- o corpo: voltas em pé, do aro da barriga até as costas
    N = 24
    perfil = [(ARO_Z, 3.0, *ARO), (-0.75, 2.93, 2.45, 1.86), (-0.1, 2.86, 2.5, 2.08), (0.6, 2.84, 2.36, 2.02), (1.2, 2.84, 2.0, 1.75), (1.68, 2.84, 1.42, 1.28), (1.95, 2.84, 0.7, 0.64)]
    corpo = dict(aneis=[volta(oval(a, b, N, cy=cy), z) for z, cy, a, b in perfil], tampa1=True)
    q.aberta("Corpo", LOUCA, shape_aneis, **corpo)
    pele = Pele(shape_aneis, lp.place((0, 0, 0)), aneis=[volta(oval(a, b, 4 * N, cy=cy), z) for z, cy, a, b in perfil], tampa1=True)

    # ---- a barriga: do aro ela sai reta e se arredonda até a parte lisa
    fora, dentro = oval(*ARO, 28, cy=BARRIGA_Y), oval(*PLANO, 28, e=7, cy=BARRIGA_Y)
    aneis = []
    for f in (0, 26, 50, 72, 90):
        t = math.radians(f)
        aneis.append([(d[0] + (o[0] - d[0]) * math.cos(t), d[1] + (o[1] - d[1]) * math.cos(t), ARO_Z + (FRENTE_Z - ARO_Z) * math.sin(t)) for o, d in zip(fora, dentro)])
    pele_b = Pele(shape_aneis, lp.place((0, 0, 0)), aneis=aneis, tampa1=True)
    q.aberta("Barriga", LOUCA, shape_aneis, aneis=aneis, tampa1=True)
    q.loop("Barriga", OURO, volta(oval(ARO[0] + 0.02, ARO[1] + 0.02, 28, cy=BARRIGA_Y), ARO_Z - 0.06), 0.12, 0.13, normal=(0, 0, 1), segments=4, **METAL)
    for i, (x, y) in enumerate(janelas()):
        q.aberta("Barriga", OURO, shape_filete, pos=(x, y, FRENTE_Z + 0.02), material="Metal", fora=ret(LADO + 0.14, LADO + 0.14, 0.18, 2), dentro=ret(LADO - 0.03, LADO - 0.03, 0.1, 2),
                 alto=0.12, fundo=0.06)
        q.aberta(f"Janela{i + 1}", JANELA, shape_figura, pos=(x, y, FRENTE_Z + 0.01), pontos=ret(LADO, LADO, 0.1, 2), alto=0.05, beira=False)

    # ---- a cabeça
    kw = dict(h=H, seg=24, aneis=9)
    cab.aberta("Corpo", LOUCA, shape_bola, **kw)
    pele_c = Pele(shape_bola, cab.at, h=H, seg=96, aneis=36)

    # os olhos: o risco azul em volta, a bola branca, a pupila que olha de cima para baixo e a pálpebra pesada de quem despreza
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        c, h = olho_c[s], (0.37, 0.41, 0.25)
        cab.dome("Corpo", AZUL, 0.405, 0.16, pos=(c[0], c[1], c[2] - 0.03), rot=(-90, 0, 0), scale=(1, 1, 1.09), segments=18, rings=1)
        cab.dome("Corpo", BRANCO, h[0], h[2], pos=c, rot=(-90, 0, 0), scale=(1, 1, h[1] / h[0]), segments=16, rings=3)
        p, n = on_ball(c, h, (-s * 0.1, -0.1, -1), -0.02)
        cab.dome("Corpo", TINTA, 0.22, 0.06, pos=p, rot=aim(n), scale=(1, 1, 1.12), segments=14, rings=2)
        for u, v, rr in ((0.34, 0.32, 0.088), (-0.32, -0.38, 0.045)):
            g, gn = on_ball(c, h, (-s * 0.1 + u * 0.9, -0.1 + v * 0.9, -1), 0.037)
            cab.dome("Corpo", BRANCO, rr, 0.02, pos=g, rot=aim(gn), segments=10 if rr > 0.06 else 7, rings=1)
        cai, torto = (34, 5) if s < 0 else (14, -4)
        for cor, altos, f in ((SOMBRA, [lambda a, cai=cai, torto=torto: cai + 7 + torto * math.sin(math.radians(a)), lambda a, cai=cai: (cai + 90) / 2, lambda a: 88], 0.035),
                              (AZUL, [lambda a, cai=cai, torto=torto: cai + torto * math.sin(math.radians(a)), lambda a, cai=cai, torto=torto: cai + 8 + torto * math.sin(math.radians(a))], 0.05)):
            cab.aberta(label, cor, shape_casca, c=c, h=h, lados=[-90 + 22.5 * i for i in range(9)], altos=altos, fora=f, dobra=0.05)
    # as sobrancelhas de pincel: a do monóculo lá no alto
    for s, pts in ((-1, [(0.4, 0.93), (0.78, 1.02), (1.16, 0.86)]), (1, [(0.38, 0.84), (0.76, 0.87), (1.14, 0.72)])):
        linha = []
        for x, y in pts:
            ponto, _ = pele_c.bate(mundo((s * x, y, -4)), mundo((s * x, y * 0.95, 0)))
            linha.append(tuple(ponto))
        q.tube("Corpo", AZUL, linha, [0.045, 0.095, 0.035], segments=6, cap_rings=1)

    # o focinho gordo, empinado: é ele que dá vontade de apertar
    f = Q(cab, foc, (-90 + 9, 0, 0), (1.17, 1, 0.94))
    f.aberta("Focinho", ROSA, k.shape_torno, perfil=FOCINHO, seg=24, topo=False)
    f.aberta("Focinho", ROSA2, k.shape_torno, perfil=[(0.47, 0.58), (0.24, 0.61), (0, 0.615)], seg=24)
    for s in (-1, 1):
        f.dome("Focinho", VINHO, 0.125, 0.03, pos=(s * 0.19, 0.612, 0.0), scale=(0.8, 1, 1.5), segments=12, rings=1)

    # o brilho da louça no focinho, na quina redonda do lado da luz
    for g0, g1, y0, y1 in ((-34, -80, 0.44, 0.525), (-92, -101, 0.45, 0.52)):
        meio = (y0 + y1) / 2
        linhas = []
        for lado in (-1, 1):
            linha = []
            for i in range(6):
                a, y = math.radians(g0 + (g1 - g0) * i / 5), meio + lado * (y1 - y0) / 2 * (0.35 + 0.65 * math.sin(math.pi * i / 5))
                r = no_torno(FOCINHO, y) + 0.012
                linha.append((r * math.cos(a), y + 0.008, -r * math.sin(a)))
            linhas.append(linha)
        f.aberta("Focinho", LUSTRO, shape_risco, linhas=linhas)

    # as bochechas coradas
    for s in (-1, 1):
        t = Pincel(m, "Corpo", pele_c, mundo((s * 1.5, -0.22, -4)), mundo((s * 1.24, -0.2, -0.6)))
        t.leque(ROSA2, roda(0.27, 14, oval=0.8), (0, 0), largo=True)

    # as orelhas; a da esquerda de quem olha quebrou, e foi colada torta com fita
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        g = Q(cab, (s * 1.12, 0.7, 0.05), (6, -s * 14, -s * 36), label=label)
        orelha(g, label, quebrada=s > 0)

    # a cartola torta, com a fita, e a fenda da moeda embaixo dela
    g = Q(cab, (0.14, 1.015, 0.24), (6, 0, -8), label="Cartola")
    g.aberta("Cartola", MARINHO, k.shape_torno, perfil=[(0.5, -0.04), (0.84, 0.0), (0.9, 0.06), (0.84, 0.1), (0.54, 0.1)], seg=20, topo=False)
    g.aberta("Cartola", VELUDO, k.shape_torno, perfil=[(0.555, 0.08), (0.565, 0.31)], seg=20, topo=False)
    g.aberta("Cartola", MARINHO, k.shape_torno, perfil=[(0.545, 0.29), (0.555, 0.5), (0.61, 0.66), (0.59, 0.725), (0.5, 0.755), (0, 0.755)], seg=20)

    # a etiqueta da loja, que ele esqueceu de tirar da fita
    t = Q(g, (0.22, 0.36, -0.585), (6, 22, -11), label="Cartola")
    t.aberta("Cartola", AMARELO, shape_figura, pontos=[(-0.15, -0.2), (0.15, -0.2), (0.15, 0.13), (0.07, 0.22), (-0.07, 0.22), (-0.15, 0.13)], alto=0.035, costas=True)
    for y, w in ((0.05, 0.2), (-0.07, 0.14)):
        t.aberta("Cartola", VELUDO, shape_figura, pos=(0, y, -0.036), pontos=[(-w / 2, -0.03), (w / 2, -0.03), (w / 2, 0.03), (-w / 2, 0.03)], alto=0.006, beira=False)
    # a fenda da moeda, embaixo da cartola: aparece quando ela voa
    t = Q(cab, (0.14, H[1] * 0.985, 0.1), (90, 0, 0))
    t.aberta("Corpo", OURO, shape_filete, material="Metal", fora=ret(0.86, 0.3, 0.14, 2), dentro=ret(0.68, 0.13, 0.06, 2), alto=0.07, fundo=0.02)
    t.aberta("Corpo", TINTA, shape_figura, pontos=ret(0.7, 0.15, 0.07, 1), alto=0.025, beira=False)

    # o monóculo, com a corrente na mão dele
    c = olho_c[-1]
    g = Q(cab, (c[0], c[1], c[2] - 0.19), (-90, 0, 0), label="Monoculo")
    g.torus("Monoculo", OURO, 0.49, 0.065, segments=18, tube_segments=5, **METAL)
    linha = curve([mundo((c[0] - 0.47, c[1] - 0.1, c[2] - 0.18)), (-1.52, 4.5, -1.72), (-1.72, 4.14, -1.62), (-1.98, 4.25, -1.3)], None, 3)
    q.tube("Monoculo", OURO, linha, [0.055 if j % 2 else 0.026 for j in range(len(linha))], segments=4, cap_rings=1, **METAL)

    # ---- os braços, com o casco pousado em cima da barriga, e as pernas de quem está sentado, de sola virada para a gente
    for s in (-1, 1):
        pata(q, (s * 2.02, 3.92, -0.3), (s * 1.9, 3.88, -1.42), 0.42, 0.35, 0.36, seg=13)
        g, y = pata(q, (s * 1.5, 1.42, -0.5), (s * 1.56, 1.36, -1.72), 0.68, 0.6, 0.36, sola=ROSA2, seg=16)

    # ---- o rabo de mola
    rabo = [(0.36 * math.sin(math.radians(a)) * min(1, j / 3), 2.5 + 0.36 * (1 - math.cos(math.radians(a))) * min(1, j / 3), 1.86 + j * 0.055) for j, a in enumerate(range(0, 541, 45))]
    q.tube("Rabo", ROSA, rabo, [0.15 - 0.005 * j for j in range(len(rabo))], segments=5, cap_rings=2)

    # ---- a chapinha do pedestal
    q.aberta("Placa", OURO, shape_filete, pos=(0, 0.42, -2.42), material="Metal", fora=ret(2.54, 0.78, 0.18, 2), dentro=ret(2.32, 0.56, 0.1, 2), alto=0.15, fundo=0.08)
    q.aberta("Placa", CREME, shape_figura, pos=(0, 0.42, -2.42), pontos=ret(2.38, 0.6, 0.1, 2), alto=0.09, beira=False)

    flores(m, pele, pele_b, pele_c, mundo)
    m.pivot()
    return m


def orelha(g, label, quebrada=False):
    """Uma orelha de folha, com o rosa por dentro. quebrada: a ponta caiu e foi colada torta, com a fita dando a volta."""
    if not quebrada:
        g.sphere(label, LOUCA, 0.5, pos=(0, 0.44, 0), scale=(0.86, 1.14, 0.3), segments=14, rings=7)
        g.aberta(label, ROSA, shape_forro, pos=(0, 0.44, 0), w=0.43, h=0.57, d=0.15, tam=0.7)
        return
    corte = 0.5
    for q, lado in ((g, -1), (Q(g, (-0.05, 0.07, -0.02), (0, 0, 13), label=label), 1)):
        q.aberta(label, LOUCA, shape_corte, molde=lp.shape_sphere, no=lp.place((0, 0.44, 0)), onde=(0, corte, 0), lado=(0, lado, 0),
                 dados=dict(radius=0.5, segments=14, rings=7, scale=(0.86, 1.14, 0.3)))
        q.aberta(label, ROSA, shape_forro, pos=(0, 0.44, 0), w=0.43, h=0.57, d=0.15, tam=0.7, corte=(corte - 0.44, lado))
    # a fita crepe em volta da emenda, com a sobra da ponta
    f = Q(g, (-0.03, 0.54, -0.01), (0, 0, 6), label=label)
    f.aberta(label, FITA, k.shape_grade, linhas=[[(x, y, z) for x, z in oval(0.455, 0.18, 12)] for y in (0.11, -0.11)], fechada=True, tampa0=True, tampa1=True)
    f.aberta(label, FITA, shape_figura, pos=(0.14, 0.02, -0.18), rot=(0, 0, 24), pontos=[(-0.22, -0.1), (0.2, -0.1), (0.24, -0.03), (0.19, 0.03), (0.24, 0.1), (-0.22, 0.1)], alto=0.02, beira=False)


def flores(m, pele, pele_b, pele_c, mundo):
    """A pintura azul da louça: um buquê na barriga, um em cada lado, um nas costas, e florzinhas soltas."""
    def pincel(label, onde, de, alvo, giro=0.0):
        return Pincel(m, label, onde, de, alvo, giro)

    def ramo(t, s, x0, comp, sobe=0.14, folhas=2):
        """O galhinho que sai da flor para o lado `s`, com folhas dos dois lados e a bolinha na ponta."""
        pts = [(s * x0, 0.0), (s * (x0 + comp * 0.35), -0.1), (s * (x0 + comp * 0.72), -0.02), (s * (x0 + comp), sobe)]
        t.traco(AZUL, pts, 0.055, fora=0.014)
        for i in range(folhas):
            x = s * (x0 + comp * (0.2 + 0.34 * i))
            t.folha(x, -0.06, 90 - s * 28, 0.27, 0.13)
            t.folha(x + s * 0.08, -0.07, -90 + s * 32, 0.25, 0.12)
        t.bola(s * (x0 + comp + 0.03), sobe + 0.05, 0.06)
    # a barriga, embaixo e em cima das janelas
    t = pincel("Barriga", pele_b, (0, 2.05, -5), (0, 2.05, 0))
    ramo(t, -1, 0.2, 0.72)
    ramo(t, 1, 0.2, 0.72)
    t.flor(0.33)
    for s in (-1, 1):
        t = pincel("Barriga", pele_b, (s * 1.02, 3.84, -5), (s * 1.02, 3.84, 0))
        t.folha(-s * 0.08, 0.02, 90 + s * 78, 0.3, 0.13)
        t.folha(s * 0.08, 0.02, 90 - s * 84, 0.3, 0.13)
        t.flor(0.2, miuda=True)
        # os lados do corpo
        t = pincel("Corpo", pele, (s * 6, 2.5, 0.35), (0, 2.75, 0.2), giro=s * 6)
        ramo(t, -1, 0.3, 0.75)
        ramo(t, 1, 0.3, 0.75)
        t.flor(0.46)
        if s < 0:
            t = pincel("Corpo", pele, (s * 5, 5.4, 1.7), (0, 2.8, 0.2), giro=s * 20)
            t.folha(0.1, 0.1, 40, 0.3, 0.14)
            t.folha(-0.1, 0.1, 140, 0.3, 0.14)
            t.flor(0.3, miuda=True)
        t = pincel("Corpo", pele, (s * 3.2, 1.2, 5), (0, 2.6, 0.4), giro=-s * 10)
        t.folha(0.1, 0.1, 30, 0.3, 0.14)
        t.folha(-0.1, 0.1, 150, 0.3, 0.14)
        t.flor(0.3, miuda=True)
        # a sola das patas
        t = pincel("Corpo", Pele(shape_sola, lp.place((s * 1.56, 1.36, -2.13), (-90, 0, 0))), (s * 1.56, 1.38, -5), (s * 1.56, 1.38, 0))
        t.flor(0.3, cor=ROSA)
    # as costas, em cima do rabo
    t = pincel("Corpo", pele, (0, 5.2, 6), (0, 2.9, 0.2))
    ramo(t, -1, 0.3, 0.8)
    ramo(t, 1, 0.3, 0.8)
    t.flor(0.46)
    # o trincado do lado do corpo, colado com duas fitas
    t = pincel("Corpo", pele, (5, 5.2, 1.3), (0, 2.75, 0.35))
    t.traco(TRINCO, [(-0.36, 0.34), (-0.16, 0.2), (-0.2, 0.04), (0.06, -0.06), (0.0, -0.24), (0.24, -0.4)], 0.06, fora=0.016)
    t.fita(0.0, 0.0, 0.66, 0.2, 40)
    t.fita(-0.02, -0.02, 0.62, 0.19, -52)


def shape_sola(bm):
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=0.9, matrix=lp.place((0, 0, 0), (90, 0, 0)))


# ---------------------------------------------------------------------------------------------------------------------------- a miniatura

def porquinho():
    """O Barão de estante: o mesmo porco numa peça de metal, com a cartola escura. O Color_Corpo faz o de bronze, o de prata e o de ouro."""
    m = Peca("Porquinho", 760, view=(0.35, 0.25, -1.4))
    q = Q(m)
    q.aberta("Base", MARINHO, k.shape_torno, perfil=[(0.6, 0.0), (0.58, 0.13), (0.5, 0.18), (0, 0.18)], seg=13)
    corpo, meios = (0, 0.7, 0.04), (0.59, 0.55, 0.53)
    q.aberta("Corpo", OURO, shape_bola, pos=corpo, material="Metal", h=meios, seg=15, aneis=5)
    pele = Pele(shape_bola, lp.place(corpo), h=meios, seg=64, aneis=24)
    c = Q(q, (0, 1.17, -0.08), (8, 0, 0))
    c.aberta("Corpo", OURO, shape_bola, material="Metal", h=(0.48, 0.33, 0.41), seg=13, aneis=5)
    # as janelinhas da barriga: uma tarja escura que acompanha a curva, com três riscos
    t = Pincel(m, "Base", pele, (0, 0.73, -3), (0, 0.73, 0))
    k.junta(m, "Base", MARINHO, k.shape_grade, None, "", linhas=[[t.ponto(-0.37 + 0.123 * i, y, 0.02) for i in range(7)] for y in (-0.105, 0.105)], para=(0, 0, -1))
    for x in (-0.185, 0.0, 0.185):
        k.junta(m, "Corpo", OURO, shape_face, None, "Metal", pontos=[t.ponto(x + a, b, 0.034) for a, b in ((-0.018, -0.105), (0.018, -0.105), (0.018, 0.105), (-0.018, 0.105))], para=(0, 0, -1))
    for s in (-1, 1):
        # as patas
        q.aberta("Corpo", OURO, k.shape_torno, pos=(s * 0.29, 0.35, -0.2), rot=(-90, s * 6, 0), material="Metal", perfil=[(0.17, 0), (0.17, 0.2), (0.12, 0.3), (0, 0.31)], seg=8)
        q.aberta("Corpo", OURO, k.shape_torno, pos=(s * 0.38, 0.94, -0.16), rot=(-74, 0, 0), material="Metal", perfil=[(0.1, 0), (0.095, 0.17), (0, 0.23)], seg=6)
        # a orelha, o olho com o brilho e a narina
        c.aberta("Corpo", OURO, k.shape_torno, pos=(s * 0.3, 0.2, 0.0), rot=(6, 0, -s * 32), scale=(1, 1, 0.42), material="Metal", perfil=[(0.1, 0), (0.15, 0.15), (0.08, 0.28), (0, 0.31)], seg=6)
        c.dome("Base", MARINHO, 0.088, 0.05, pos=(s * 0.21, 0.13, -0.33), rot=(-90, 0, 0), scale=(1, 1, 1.15), segments=10, rings=1)
        c.aberta("Brilho", BRANCO, shape_figura, pos=(s * 0.21 + 0.028, 0.165, -0.375), pontos=roda(0.03, 4), alto=0.006, beira=False)
    f = Q(c, (0, -0.06, -0.33), (-82, 0, 0), (1.15, 1, 0.95))
    f.aberta("Corpo", OURO, k.shape_torno, material="Metal", perfil=[(0.17, 0), (0.18, 0.11), (0.15, 0.18), (0, 0.185)], seg=11)
    for s in (-1, 1):
        f.aberta("Base", MARINHO, shape_figura, pos=(s * 0.055, 0.186, 0), rot=(90, 0, 0), pontos=[(x * 0.8, y * 1.4) for x, y in roda(0.034, 6)], alto=0.006, beira=False)
    # a cartola e o monóculo
    g = Q(c, (0.03, 0.29, 0.05), (4, 0, -12))
    g.aberta("Base", MARINHO, k.shape_torno, perfil=[(0.13, -0.03), (0.26, 0.0), (0.145, 0.045), (0.175, 0.27), (0, 0.28)], seg=11)
    g.aberta("Fita", VELUDO, k.shape_torno, perfil=[(0.164, 0.05), (0.176, 0.12)], seg=11, topo=False)
    c.aberta("Brilho", BRANCO, shape_filete, pos=(-0.21, 0.13, -0.375), fora=roda(0.138, 10), dentro=roda(0.1, 10), alto=0.03)
    m.pivot()
    return m


CREME = C("FFF4E2")


def build():
    return [barao(), porquinho()]


if __name__ == "__main__":
    lp.run(build)
