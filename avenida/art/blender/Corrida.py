"""A CORRIDA DO CAMBURÃO: tudo o que aparece na avenida enquanto a corrida dura (Shared/RaceRules decide quando; fora dela nada disso fica no mapa).

  PorticoLargada     o pórtico verde e amarelo. O arco é um LADRÃO INFLÁVEL de pernas abertas em cima da rua: as pernas são os tubos, de tênis,
  PorticoChegada     e a cabeça espia por cima do painel, segurando nele com as luvas. O da chegada é quadriculado, com tênis e coroa de ouro
  PorticoMurcho      os mesmos dois antes de encher (e depois que acaba): o pano caído de um lado ao outro da rua, com ondas, e a cabeça vazia.
  PorticoMurchoChegada   Mesmo quadro do cheio: a cena troca um pelo outro
  Podio              os três degraus de boia, o 1, o 2 e o 3 em relevo. Quem sobe fica em PODIO (o meio do tampo de cada degrau)
  CapivaraJuiza      quem manda na corrida: gorducha, focinho quadrado, máscara de ladrão, boné, apito e bandeira
  PomboFotografo     a foto da chegada
  PeruaCorrida       a perua velha que leva todo mundo até o fim da avenida, de porta de correr
  FitaChegada        a fita das pernas do pórtico, em duas metades que se soltam no meio
  CronometroPlaca    o cronômetro da boca da praça, o único que fica no mapa o dia inteiro
  Garrafinha         a Turbina do Zé, que se pega correndo
  MedalhaOuro, MedalhaPrata, MedalhaBronze, TenisOuro   o que o campeão veste

Quadro de todos: a origem no chão, no centro; a frente para -Z, a direita do modelo para +X. Fora disso só o que se veste: a medalha (a Pivot na base
do pescoço, como o cordão de ouro) e o tênis (cada pé no lugar do pé do R15 parado).
Lados: E é o esquerdo do bicho (-X) e D o direito (+X). O que se mexe tem rótulo só dele e o ponto de giro no models.json (spin_axes).

O INFLÁVEL (tubo e gomos): cada gomo estufa no meio e aperta na costura, que é uma fita estreita de outra cor no fundo do vinco; os brilhos são
lascas claras um dedo acima do plástico. As cores mudam sempre em cima de uma aresta da malha (casca), então nada fica serrilhado.

Rodar: python3 avenida/art/blender/build_all.py Corrida"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
import Letras3D as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

SHARP = lp.ORGANIC_ANGLE
c = lp.rgb

INK, WHITE = c(30, 30, 42), c(255, 252, 244)
# a rua nova (a pista vai até 24, o meio-fio até 24,85 e a calçada, 0,18 acima do asfalto, de 24,9 a 34,95): o pé do pórtico fica na faixa de
# serviço, encostado no meio-fio, de VAO a VAO + PE_W; dali até as lojas sobra a faixa de andar, livre
VAO, ALTO = 24.95, 16.5
CALCADA, PE_W = 0.12, 4.7  # a sola entra 0,06 no chão da calçada: nunca flutua
RAIO = 2.3
GOLD, GOLD_D, GOLD_L = c(255, 198, 46), c(226, 146, 24), c(255, 238, 160)
GREEN, GREEN_D = c(34, 178, 88), c(16, 128, 66)
YELLOW, RED = c(255, 214, 40), c(236, 58, 62)
SKIN, SKIN_D = c(255, 190, 142), c(240, 150, 104)


# ------------------------------------------------------------------------------------------------------------------------------ ajudantes
class Sub(lp.Model):
    """Um pedaço do modelo desenhado em volta da própria origem e posto no lugar de uma vez (com `label`, todo com o rótulo da peça que se mexe)."""

    def __init__(self, m, pos=(0, 0, 0), rot=(0, 0, 0), label=None, scale=None):
        self.m, self.at, self.label = m, lp.place(pos, rot, scale), label

    def add(self, label, color, builder, matrix=None, material="", **kw):
        self.m.add(self.label or label, color, builder, self.at if matrix is None else self.at @ matrix, material, **kw)

    def cola(self, label, color, material, bm):
        bmesh.ops.transform(bm, matrix=self.at, verts=bm.verts)
        cola(self.m, self.label or label, color, material, bm)

    def join(self, label, color, material, mesh):
        mesh.transform(self.at)
        self.m.join(self.label or label, color, material, mesh)


def cola(m, label, color, material, bm):
    """Junta uma malha que já nasce com o lado de fora certo (sem recalcular as normais, como o Letras3D.junta)."""
    if isinstance(m, Sub):
        m.cola(label, color, material, bm)
        return
    mesh = bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, material, mesh)


def curva(points, n=3, radii=None):
    """A linha macia que passa por todos os pontos, com `n` pedaços entre um e outro (e os raios juntos)."""
    out, rs = [], []
    for i in range(len(points) - 1):
        a, b, p, q = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * w + (x - v) * t + (2 * v - 5 * w + 4 * x - y) * t * t + (3 * w - v - 3 * x + y) * t ** 3) for v, w, x, y in zip(a, b, p, q)))
            if radii:
                rs.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    out.append(tuple(points[-1]))
    return (out, rs + [radii[-1]]) if radii else out


def shape_fofo(bm, size, k=3.0, n=4, molda=None):
    """Um cubo estufado: k = 2 é a bola, 3 a almofada, 6 a caixa de canto macio. n: quadrados por lado de cada face. molda(x, y, z) -> (x, y, z)
    entorta os pontos (a testa que desce, o bico do tênis)."""
    verts = {}

    def at(key):
        if key not in verts:
            p = [math.tan((2 * q / n - 1) * math.pi / 4) for q in key]
            d = sum(abs(v) ** k for v in p) ** (1 / k)
            p = [v / d * s / 2 for v, s in zip(p, size)]
            verts[key] = bm.verts.new(molda(*p) if molda else p)
        return verts[key]

    for axis in range(3):
        u, v = [q for q in range(3) if q != axis]
        for side in (0, n):
            for a in range(n):
                for b in range(n):
                    ring = []
                    for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        key = [0, 0, 0]
                        key[axis], key[u], key[v] = side, a + da, b + db
                        ring.append(at(tuple(key)))
                    bm.faces.new(ring)


def fofo(m, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), k=3.0, n=4, molda=None, material=""):
    m.add(label, color, shape_fofo, lp.place(pos, rot), material, size=size, k=k, n=n, molda=molda)


def casca(m, label, aneis, cor, fecha=True, centros=None, pontas=(None, None), material=""):
    """A pele que passa por várias voltas de pontos (todas do mesmo tamanho), com a cor de cada quadradinho em cor(i, k): i é a faixa entre a volta i e
    a i+1, k o lugar na volta. cor devolve a cor, (rótulo, cor[, material]) ou None (sem pele ali). fecha=False: a volta não dá a volta (um pano).
    centros: um ponto por volta, do lado de DENTRO (sem ele, o meio da volta). pontas: o ponto que fecha cada ponta, ou None (uma volta só com a
    ponta é um disco). Um centro que é uma lista traz um ponto de dentro por ponto da volta (a pele virada para o meio: o avesso da coroa)."""
    n = len(aneis[0])
    dentro = centros or [tuple(sum(p[q] for p in a) / n for q in range(3)) for a in aneis]
    peles = {}

    def pega(c0):
        key = c0 if isinstance(c0[0], str) else (label, c0)
        return peles.setdefault((key[0], tuple(key[1]), key[2] if len(key) > 2 else material), ({}, bmesh.new()))

    def face(quem, chaves, meio):
        verts, bm = quem
        vs = []
        for key, p in chaves:
            if key not in verts:
                verts[key] = bm.verts.new(p)
            if verts[key] not in vs:
                vs.append(verts[key])
        if len(vs) < 3:
            return
        a, b, d = vs[0].co, vs[1].co, vs[2].co
        normal = (b - a).cross(d - a) if len(vs) == 3 else (d - a).cross(vs[3].co - b)
        fora = sum((v.co for v in vs), Vector()) / len(vs) - Vector(meio)
        bm.faces.new(vs if normal.dot(fora) >= 0 else vs[::-1])

    for i in range(len(aneis) - 1):
        for k in range(n if fecha else n - 1):
            c0 = cor(i, k)
            if c0 is None:
                continue
            k2 = (k + 1) % n
            a, b = (dentro[i], dentro[i + 1]) if not isinstance(dentro[i], list) else (dentro[i][k], dentro[i + 1][k])
            meio = tuple((p + q) / 2 for p, q in zip(a, b))
            face(pega(c0), [((i, k), aneis[i][k]), ((i, k2), aneis[i][k2]), ((i + 1, k2), aneis[i + 1][k2]), ((i + 1, k), aneis[i + 1][k])], meio)
    for lado, ponta in enumerate(pontas):
        if ponta is None:
            continue
        i, faixa = (0, 0) if lado == 0 else (len(aneis) - 1, len(aneis) - 2)
        vizinha = dentro[min(1, len(dentro) - 1)] if lado == 0 else dentro[max(len(dentro) - 2, 0)]
        for k in range(n if fecha else n - 1):
            c0 = cor(faixa, k)
            if c0 is not None:
                face(pega(c0), [((i, k), aneis[i][k]), ((i, (k + 1) % n), aneis[i][(k + 1) % n]), ("ponta%d" % lado, ponta)], vizinha)
    for (rotulo, color, mat), (_, bm) in peles.items():
        cola(m, rotulo, color, mat, bm)


def volta(centro, n, rx, rz, k=2.0, giro=0.0, gomos=0.0):
    """Uma volta deitada (plano XZ) de n pontos, a partir da frente (-Z) e para +X: redonda (k = 2) ou de canto macio (k maior, com mais pontos no
    canto). gomos: quanto os pontos ímpares entram (a touca de tricô, com n / 2 gomos)."""
    out = []
    for q in range(n):
        a = 2 * math.pi * q / n + giro
        x, z = math.sin(a), -math.cos(a)
        x, z = math.copysign(abs(x) ** (2 / k), x), math.copysign(abs(z) ** (2 / k), z)
        r = 1 - gomos if q % 2 else 1.0
        out.append((centro[0] + rx * r * x, centro[1], centro[2] + rz * r * z))
    return out


def model(name, limit, view=(-0.75, 0.35, -1.4)):
    return lp.Model(name, limit=limit, view=view, sharp=SHARP)


# ------------------------------------------------------------------------------------------------------------------- a capivara juíza
FUR, FUR_D, FUR_L, NOSE = c(200, 130, 74), c(126, 78, 50), c(252, 206, 146), c(84, 52, 44)
CAP, CAP_D = c(255, 206, 44), c(28, 158, 84)
BLUSH = c(255, 138, 118)


def olho(m, label, pos, r, olha=(0.0, 0.0), rot=(0, 0, 0), pupila=0.56, palpebra=None, tampa=INK, branco=WHITE, menina=INK, alto=1.12, seg=12):
    """O olho gordo da turma: a bola branca achatada (só a metade da frente), a menina grande com o brilho e, se vier, a pálpebra pesada (quanto ela
    desce, giro)."""
    s = Sub(m, pos, rot)
    s.dome(label, branco, r, r * 0.52, rot=(-90, 0, 0), scale=(1.0, 1.0, alto), segments=seg, rings=3)
    x, y = olha[0] * r, olha[1] * r
    s.dome(label, menina, r * pupila, r * 0.24, pos=(x, y, -r * 0.36), rot=(-90, 0, 0), scale=(1.0, 1.0, 1.12), segments=seg - 2, rings=2)
    s.dome(label, branco, r * 0.17, r * 0.1, pos=(x + r * 0.16, y + r * 0.2, -r * 0.555), rot=(-90, 0, 0), segments=7, rings=1)
    if palpebra:
        desce, tomba = palpebra
        s.add(label, tampa, lp.shape_dome, lp.place((0, r * alto * (1 - 2 * desce), 0.02), (0, 0, tomba)) @ Matrix.Diagonal((1.0, 1.0, 0.64, 1.0)), radius=r * 1.12,
              height=r * alto * 2 * desce + 0.05 * r, segments=seg, rings=3)


def shape_aba(bm, w, fundo, thick, cai=0.3, n=8, passos=4):
    """A aba do boné: meia-lua que sai para -Z e cai dos lados, com a beirada redonda."""
    top, low = [], []
    for i in range(passos + 1):
        t = i / passos
        row_t, row_l = [], []
        for q in range(n + 1):
            u = 2 * q / n - 1
            x = u * w / 2 * (1 - 0.10 * t * t)
            z = -t * fundo * math.sqrt(max(0.0, 1 - 0.86 * u * u))
            y = -cai * u * u - 0.10 * t * t
            row_t.append(bm.verts.new((x, y + thick / 2, z)))
            row_l.append(bm.verts.new((x, y - thick / 2, z)))
        top.append(row_t)
        low.append(row_l)
    for i in range(passos):
        for q in range(n):
            bm.faces.new((top[i][q], top[i][q + 1], top[i + 1][q + 1], top[i + 1][q]))
            bm.faces.new((low[i][q], low[i + 1][q], low[i + 1][q + 1], low[i][q + 1]))
    edge = [(0, q) for q in range(n + 1)] + [(i, n) for i in range(1, passos + 1)] + [(passos, q) for q in range(n - 1, -1, -1)] + [(i, 0) for i in range(passos - 1, 0, -1)]
    for (i, q), (j, p) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((top[i][q], low[i][q], low[j][p], top[j][p]))


def bandeira(m, label, pos, rot, haste=3.1, w=2.0, h=1.35, colunas=6, linhas=4, lado=1):
    """A bandeira quadriculada: a haste em pé na origem (a mão) e o pano ondulado para o lado `lado`."""
    s = Sub(m, pos, rot, label=label)
    s.cylinder(label, c(236, 176, 96), haste, 0.075, pos=(0, haste / 2 - 0.62, 0), segments=7)
    s.sphere(label, GOLD, 0.17, pos=(0, haste - 0.58, 0), segments=8, rings=5)
    s.sphere(label, GOLD, 0.12, pos=(0, -0.64, 0), segments=7, rings=4)
    topo = haste - 0.75
    for face in (-1, 1):
        aneis, centros = [], []
        for q in range(colunas + 1):
            t = q / colunas
            onda = 0.2 * math.sin(t * 5.2 + 0.3) * (0.25 + t)
            col = []
            for r in range(linhas + 1):
                v = r / linhas
                col.append((lado * (0.05 + w * t), topo - h * v - 0.12 * t * t + 0.05 * math.sin(3.2 * t), onda + 0.05 * math.sin(2.6 * v) + face * 0.035))
            aneis.append(col)
            centros.append((lado * (0.05 + w * t), topo - h / 2, onda - face * 1.0))
        casca(s, label, aneis, lambda i, k: INK if (i + k) % 2 else WHITE, fecha=False, centros=centros)


# As juntas da capivara, para quem anima: {rótulo: (o pai, o ponto do giro no quadro do modelo)}. A peça gira em volta do ponto e leva os filhos.
JUNTAS = {
    "Corpo": (None, (0, 0.5, 0)), "Cabeca": ("Corpo", (0, 2.92, 0.05)), "OrelhaE": ("Cabeca", (-0.98, 4.66, 0.5)), "OrelhaD": ("Cabeca", (0.98, 4.66, 0.5)),
    "BracoE": ("Corpo", (-1.14, 2.58, 0.02)), "BracoD": ("Corpo", (1.14, 2.58, 0.02)), "Bandeira": ("BracoD", (2.16, 3.30, -0.62)),
    "Apito": ("Corpo", (0, 2.0, -1.40)), "PeE": (None, (-0.62, 1.0, 0.0)), "PeD": (None, (0.62, 1.0, 0.0)),
}
# As poses do jogo: {rótulo: (rx, ry, rz)} em graus, a conta do CFrame.Angles do Roblox (X vezes Y vezes Z), somadas à pose do modelo. "Sobe": studs que o
# bicho inteiro sai do chão.
POSES = {
    "esperando": {"Cabeca": (3, 14, 5), "BracoE": (28, 0, -10), "BracoD": (-10, 0, -34), "Bandeira": (0, 0, 40), "OrelhaE": (0, 0, 10), "PeE": (14, 0, 0)},
    "tres": {"Cabeca": (-3, 0, 0), "BracoD": (-22, 0, -52), "Bandeira": (0, 0, -44), "BracoE": (-6, 0, 0)},
    "dois": {"Cabeca": (3, 0, 2), "BracoD": (-6, 0, -8), "Bandeira": (0, 0, -26), "BracoE": (-10, 0, -8)},
    "um": {"Sobe": 0.12, "Corpo": (3, 0, 0), "Cabeca": (8, 0, 4), "BracoD": (16, 0, 28), "Bandeira": (0, 0, -20), "BracoE": (-14, 0, -18), "OrelhaE": (0, 0, -12),
           "OrelhaD": (0, 0, 12)},
    "ja": {"Corpo": (-12, 0, 6), "Cabeca": (-4, 0, -4), "BracoD": (-62, 0, 16), "Bandeira": (-44, 0, 24), "BracoE": (52, 0, -22), "OrelhaE": (0, 0, 26), "OrelhaD": (0, 0, -26)},
    "comemorando": {"Sobe": 0.9, "Corpo": (3, 0, -5), "Cabeca": (10, 0, 6), "BracoD": (0, 0, 50), "Bandeira": (0, 0, -64), "BracoE": (0, 0, -132), "OrelhaE": (0, 0, -16),
                    "OrelhaD": (0, 0, 16), "PeE": (24, 0, -8), "PeD": (-20, 0, 8)},
}


def capivara():
    """A dona da corrida, com cara de quem já viu de tudo: pálpebra pesada, dentuça, a barriga escapando da regata listrada, boné torto de aba verde,
    apito vermelho no cordão e a bandeira na mão direita."""
    m = model("CapivaraJuiza", 5000, view=(-0.55, 0.18, -1.4))
    for label, (_, ponto) in JUNTAS.items():
        if label != "Corpo":
            m.spin(label, ponto, (0, 0, 1) if label in ("OrelhaE", "OrelhaD", "Bandeira", "Apito") else (1, 0, 0))
    mao = JUNTAS["Bandeira"][1]

    # o corpo de pera: a barriga de fora, a regata listrada (um dedo mais larga que o corpo, a bainha mais alta na frente) e as alças
    # (altura, raio x, raio z, quanto vai para a frente, quanto a volta sobe na frente)
    perfil = [(0.50, 0.62, 0.55, 0.02, 0.0), (0.66, 1.02, 0.93, -0.03, 0.02), (0.96, 1.36, 1.28, -0.12, 0.06), (1.27, 1.50, 1.44, -0.18, 0.14)]
    roupa = [(1.27, 1.57, 1.51, -0.18, 0.14), (1.58, 1.58, 1.49, -0.16, 0.11), (1.88, 1.52, 1.39, -0.11, 0.08), (2.18, 1.42, 1.24, -0.05, 0.05), (2.46, 1.27, 1.06, 0.0, 0.02)]
    peito = [(2.70, 1.06, 0.88, 0.02, 0.0), (2.92, 0.76, 0.64, 0.03, 0.0)]
    seg = 20
    linhas = perfil + roupa + peito
    aneis = []
    for y, rx, rz, z, sobe in linhas:
        aneis.append([(px, py + sobe * math.cos(2 * math.pi * q / seg), pz) for q, (px, py, pz) in enumerate(volta((0, y, z), seg, rx, rz, k=2.25))])

    def pele(i, k):
        if i < len(perfil) - 1:
            return FUR_L if k in (seg - 4, seg - 3, seg - 2, seg - 1, 0, 1, 2, 3) else FUR
        q = i - len(perfil)
        listra = INK if q < 0 or q % 2 == 0 else WHITE
        if i < len(perfil) + len(roupa) - 1:
            return listra
        return listra if k % 10 in (2, 7) or k % 10 in (1, 8) else FUR  # as quatro alças; no meio, o decote e a cava

    casca(m, "Corpo", aneis, pele, centros=[(0, y, z) for y, _, _, z, _ in linhas], pontas=((0, 0.47, 0.02), None))
    m.sphere("Corpo", FUR_D, 0.09, pos=(0, 1.08, -1.46), scale=(1, 1.25, 0.5), segments=6, rings=4)  # o umbigo
    for s in (-1, 1):  # o cordão do apito
        m.tube("Corpo", GOLD, curva([(s * 0.60, 2.94, -0.2), (s * 0.62, 2.70, -0.86), (s * 0.34, 2.34, -1.24), (s * 0.05, 2.06, -1.42)], 2), 0.06, segments=5, cap_rings=1)

    # o apito vermelho, com a bolinha, a boca e a argola
    a = Sub(m, (0, 1.84, -1.66), (0, 24, 0), label="Apito")
    a.cylinder("Apito", RED, 0.36, 0.25, axis="X", segments=12, bevel=0.05)
    a.box("Apito", RED, (0.3, 0.2, 0.46), pos=(0, 0.13, -0.26), bevel=0.05)
    a.cylinder("Apito", INK, 0.38, 0.11, axis="X", segments=8)
    a.torus("Apito", GOLD, 0.1, 0.035, pos=(0, 0.27, 0.1), rot=(90, 0, 90), segments=8, tube_segments=4)

    # os pés: a coxa curta e a pata de três dedos
    for s, label in ((-1, "PeE"), (1, "PeD")):
        m.tube(label, FUR, [(s * 0.64, 1.18, 0.02), (s * 0.65, 0.62, 0.04)], [0.52, 0.46], segments=10, cap_rings=1)
        fofo(m, label, FUR_D, (1.0, 0.62, 1.36), (s * 0.68, 0.31, -0.2), (0, -s * 9, 0), k=2.6, n=3, molda=lambda x, y, z: (x, max(y, -0.31), z))
        for d in (-1, 0, 1):
            m.sphere(label, FUR_D, 0.21, pos=(s * 0.68 + d * 0.31 + s * 0.12, 0.21, -0.86 + 0.07 * abs(d)), scale=(0.95, 0.95, 1.15), segments=7, rings=4)

    # os braços: o esquerdo solto do lado da barriga, o direito levantado com a bandeira; munhequeira e a mão de dedo gordo
    def braco(label, pts, raios, mao_pos, mao_rot, cor):
        linha, rs = curva(pts, 2, raios)
        m.tube(label, FUR, linha, rs, segments=9, cap_rings=1)
        p, q = Vector(linha[-1]), Vector(linha[-2])
        eixo = (p - q).normalized()
        meio = p - eixo * 0.12
        m.tube(label, cor, [tuple(meio - eixo * 0.14), tuple(meio + eixo * 0.14)], raios[-1] + 0.07, segments=10, cap_rings=1)
        h = Sub(m, mao_pos, mao_rot, label=label)
        h.sphere(label, FUR_D, 0.32, scale=(0.98, 1.0, 0.86), segments=9, rings=5)
        return h

    e = braco("BracoE", [(-1.02, 2.58, 0.02), (-1.62, 2.24, 0.0), (-1.98, 1.72, -0.12), (-2.02, 1.32, -0.3)], [0.40, 0.38, 0.33, 0.29], (-2.02, 1.06, -0.42), (18, 0, 6), YELLOW)
    for d in (-1, 0, 1):
        e.capsule("BracoE", FUR_D, 0.24, 0.12, pos=(d * 0.19, -0.32, -0.04), segments=6, rings=1)
    e.capsule("BracoE", FUR_D, 0.22, 0.12, pos=(0.27, -0.04, -0.2), rot=(40, 0, 30), segments=6, rings=1)
    d0 = braco("BracoD", [(1.02, 2.58, 0.02), (1.66, 2.40, -0.06), (2.08, 2.60, -0.32), (2.15, 3.00, -0.54)], [0.40, 0.38, 0.33, 0.29], mao, (-14, 0, -8), YELLOW)
    for k in range(3):
        d0.capsule("BracoD", FUR_D, 0.26, 0.12, pos=(0.03, 0.2 - 0.2 * k, -0.27), rot=(0, 0, 90), segments=6, rings=1)
    d0.capsule("BracoD", FUR_D, 0.22, 0.12, pos=(-0.2, 0.22, -0.2), rot=(0, 0, 60), segments=6, rings=1)
    bandeira(m, "Bandeira", mao, (-12, 0, -14))

    # a cabeça: o caixote macio da capivara, o focinho quadrado e alto com a ponta escura, a dentuça
    fofo(m, "Cabeca", FUR, (2.46, 2.04, 2.0), (0, 3.90, 0.15), k=3.0, n=4, molda=lambda x, y, z: (x * (1.0 - 0.08 * y), y, z))
    fofo(m, "Cabeca", FUR, (1.98, 1.46, 1.86), (0, 3.44, -1.00), k=4.2, n=4, molda=lambda x, y, z: (x * (1 - 0.06 * y), y, z))
    fofo(m, "Cabeca", NOSE, (1.34, 0.62, 0.56), (0, 3.90, -1.74), (10, 0, 0), k=3.2, n=3)
    for s in (-1, 1):
        m.sphere("Cabeca", INK, 0.13, pos=(s * 0.38, 3.92, -2.02), rot=(10, 0, s * 24), scale=(1.0, 1.5, 0.5), segments=7, rings=4)
        fofo(m, "Cabeca", WHITE, (0.29, 0.46, 0.16), (s * 0.15, 2.98, -1.90), (4, 0, 0), k=4.0, n=2)
        m.sphere("Cabeca", BLUSH, 0.25, pos=(s * 0.98, 3.36, -1.12), rot=(0, s * 78, 0), scale=(1.15, 0.75, 0.3), segments=8, rings=4)
    boca = curva([(-0.70, 3.36, -1.88), (-0.40, 3.21, -1.93), (0.0, 3.17, -1.94), (0.42, 3.23, -1.93), (0.78, 3.46, -1.86)], 2)
    m.tube("Cabeca", INK, boca, 0.055, segments=5, cap_rings=1)
    m.tube("Cabeca", INK, [(0, 3.62, -1.96), (0, 3.17, -1.95)], 0.05, segments=5, cap_rings=1)

    # a máscara de ladrão com o nó atrás, e os olhos de quem não se abala
    faixa = [(4.02, 2.48, 2.02), (4.08, 2.60, 2.14), (4.36, 2.60, 2.16), (4.66, 2.52, 2.12), (4.74, 2.38, 2.0)]
    casca(m, "Cabeca", [volta((0, y, 0.15), 20, w / 2, d / 2, k=2.9) for y, w, d in faixa], lambda i, k: INK, centros=[(0, 4.36, 0.15)] * 5)
    for s in (-1, 1):
        fofo(m, "Cabeca", INK, (0.36, 0.86, 0.12), (s * 0.27, 3.86, 1.36), (14, s * 10, s * 24), k=3.2, n=2, molda=lambda x, y, z: (x * (1.25 - 0.55 * y), y, z))
        olho(m, "Cabeca", (s * 0.53, 4.38, -0.90), 0.38, olha=(-s * 0.12, -0.16), rot=(0, -s * 10, 0), palpebra=(0.24, -s * 6), tampa=FUR)
    m.sphere("Cabeca", INK, 0.2, pos=(0, 4.32, 1.27), scale=(1.1, 0.9, 0.8), segments=8, rings=4)

    # as orelhas redondas, para fora do boné
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        o = Sub(m, (s * 1.12, 4.86, 0.5), (-8, 0, -s * 28), label=label)
        fofo(o, label, FUR_D, (0.54, 0.62, 0.32), k=2.2, n=3)
        o.sphere(label, BLUSH, 0.19, pos=(0, 0.02, -0.12), scale=(0.85, 1.05, 0.5), segments=8, rings=4)

    # o boné amarelo de aba verde, empurrado para trás e um pouco torto
    b = Sub(m, (0.02, 4.72, 0.24), (9, 0, 5))
    copa = [(0.0, 1.13, 1.0), (0.16, 1.17, 1.05), (0.40, 1.06, 0.95), (0.58, 0.80, 0.72), (0.69, 0.42, 0.38)]
    casca(b, "Cabeca", [volta((0, y, 0), 20, rx, rz, k=2.4) for y, rx, rz in copa], lambda i, k: CAP, centros=[(0, 0.1, 0)] * 5, pontas=(None, (0, 0.72, 0)))
    b.add("Cabeca", CAP_D, shape_aba, lp.place((0, 0.14, -0.74), (-4, 0, 0)), w=1.9, fundo=1.06, thick=0.13, cai=0.2)
    b.sphere("Cabeca", CAP_D, 0.13, pos=(0, 0.72, 0), scale=(1, 0.6, 1), segments=8, rings=4)
    r = lp.place((0, 0.37, -0.965), (27, 0, 0))
    b.add("Cabeca", WHITE, lp.shape_cylinder, r, length=0.09, radius=0.25, axis="Z", segments=14, bevel=0.02)
    for x in (-1, 1):
        b.add("Cabeca", INK, lp.shape_box, r @ lp.place((x * 0.085, x * 0.085, -0.045)), size=(0.17, 0.17, 0.03))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------------------------------ os pórticos
class Arco:
    """O caminho do tubo do pórtico, do pé de +X ao pé de -X, medido em studs de caminho."""
    X = VAO + PE_W / 2  # o meio da perna
    GORDO = 1.22  # a travessa é mais gorda que a perna (a perna não pode crescer: a calçada tem gente andando)
    Y = ALTO + RAIO * GORDO + 0.06  # o meio da travessa
    CANTO = 5.0
    PE = 2.95 + CALCADA  # onde a perna entra no cano do tênis
    ARQUEIA = 0.45

    def __init__(self, raio=RAIO):
        self.r = raio
        self.perna = self.Y - self.CANTO - self.PE
        self.curva = self.CANTO * math.pi / 2
        self.meio = 2 * (self.X - self.CANTO)
        self.total = 2 * (self.perna + self.curva) + self.meio

    def em(self, s):
        """(ponto do meio do tubo, para fora) no caminho s."""
        if s > self.total / 2:
            (x, y, z), (a, b, d) = self.em(self.total - s)
            return (-x, y, z), (-a, b, d)
        if s < self.perna:
            return (self.X, self.PE + s, 0.0), (1.0, 0.0, 0.0)
        s -= self.perna
        if s < self.curva:
            a = s / self.CANTO
            return (self.X - self.CANTO + self.CANTO * math.cos(a), self.Y - self.CANTO + self.CANTO * math.sin(a), 0.0), (math.cos(a), math.sin(a), 0.0)
        x = self.X - self.CANTO - (s - self.curva)
        w = self.X - self.CANTO
        return (x, self.Y + self.ARQUEIA * (1 - (x / w) ** 2), 0.0), (0.0, 1.0, 0.0)

    def raio(self, s):
        """O raio do tubo no caminho s: fino na perna, engorda na curva."""
        t = min(max((min(s, self.total - s) - self.perna) / self.curva, 0.0), 1.0)
        return self.r * (1 + (self.GORDO - 1) * t * t * (3 - 2 * t))

    def pele(self, s, a, r):
        """O ponto da pele: a = 0 é o lado de fora do arco, 90 a frente (-Z), 180 o lado do vão."""
        (x, y, z), (u, v, _) = self.em(s)
        co, si = math.cos(math.radians(a)), math.sin(math.radians(a))
        return (x + r * co * u, y + r * co * v, z - r * si)


COSTURA = 0.035  # meia largura da costura, em parte do gomo


def estufa(f, fundo=0.15):
    """Quanto o gomo estufa na altura f (0 e 1: as costuras)."""
    return 1 - fundo * abs(2 * f - 1) ** 3.0


def tubo(m, arco, gomos, cor, costura, seg=16, torce=0.0, passos=(0.17, 0.5, 0.83), pula=()):
    """O tubo de gomos. gomos: os caminhos das costuras. cor(g, metade, k): a cor do quadradinho k da metade (0 ou 1) do gomo g; torce: quantos quadradinhos a
    listra anda por gomo (a pele inteira gira junto: a listra sai lisa). costura: a cor da fita da emenda. pula: os gomos que ninguém vê (dentro da almofada)."""
    passo = 360 / seg
    aneis, centros, faixas = [], [], []

    def fecha():
        if len(aneis) > 1:
            linha = list(faixas)
            casca(m, "Tubo", list(aneis), lambda i, k: costura if linha[i] is None else cor(linha[i][0], linha[i][1], k), centros=list(centros))
        aneis.clear(), centros.clear(), faixas.clear()

    for g, (a, b) in enumerate(zip(gomos, gomos[1:])):
        if g in pula:
            fecha()
            continue
        if aneis:
            faixas.append(None)
        fs = [COSTURA, *passos, 1 - COSTURA]
        for q, f in enumerate(fs):
            s = a + (b - a) * f
            aneis.append([arco.pele(s, k * passo + torce * passo * (g + f), arco.raio(s) * estufa(f)) for k in range(seg)])
            centros.append(arco.em(s)[0])
            if q < len(fs) - 1:
                faixas.append((g, 0 if (f + fs[q + 1]) / 2 < 0.5 else 1))
    fecha()


def brilho(m, arco, a, b, cor, angulo=50, abre=8, alto=0.05, label="Brilho"):
    """A lasca de luz de um gomo: comprida, de ponta redonda, um dedo acima do plástico."""
    aneis, centros = [], []
    for f, w in ((0.20, 0.35), (0.27, 0.85), (0.45, 1.0), (0.62, 0.8), (0.70, 0.3)):
        s = a + (b - a) * f
        r = arco.raio(s) * estufa(f) + alto
        aneis.append([arco.pele(s, angulo + w * d * abre, r) for d in (-1, 1)])
        centros.append(arco.em(s)[0])
    casca(m, label, aneis, lambda i, k: cor, fecha=False, centros=centros)


def tenis_boia(m, x, cor, cor2, sola, friso, cadarco):
    """O tênis inflável de cano alto que é o pé do pórtico: 4,7 de largura por 6 de fundo, o bico para a frente (-Z)."""
    s = Sub(m, (x, CALCADA, -0.55))
    n = 16
    # a sola gorda com o friso, o corpo que sobe do bico para o cano, e a boca do cano
    casca(s, "Sola", [volta((0, y, 0), n, 2.35 * f, 3.0 * f, k=2.7) for y, f in ((0.0, 0.95), (0.34, 1.0), (0.56, 1.0), (0.94, 0.95))],
          lambda i, k: friso if i == 1 else sola, centros=[(0, 0.5, 0)] * 4)
    corpo = [(0.86, 2.16, 2.76, 0.0), (1.42, 2.24, 2.66, 0.1), (2.0, 2.24, 2.34, 0.36), (2.62, 2.20, 2.10, 0.55), (3.42, 2.24, 2.18, 0.55)]
    casca(s, "Tenis", [volta((0, y, z), n, rx, rz, k=2.3) for y, rx, rz, z in corpo], lambda i, k: cor, centros=[(0, y, z) for y, _, _, z in corpo])
    casca(s, "Cano", [volta((0, 3.42 + y, 0.55), n, r, r) for y, r in ((-0.30, 2.14), (-0.12, 2.40), (0.24, 2.42), (0.46, 2.0))], lambda i, k: cor2, centros=[(0, 3.42, 0.55)] * 4)
    fofo(s, "Sola", sola, (4.1, 1.75, 2.1), (0, 0.98, -1.86), k=2.5, n=3)
    for k in range(3):
        y, z = 2.86 - 0.44 * k, -1.62 - 0.36 * k
        s.tube("Cadarco", cadarco, [(-1.2, y - 0.1, z + 0.44), (0, y + 0.1, z - 0.02), (1.2, y - 0.1, z + 0.44)], 0.22, segments=5, cap_rings=0)


def ventilador(m, x, z, cor, cor2):
    """O ventiladorzinho que enche o pórtico, com a mangueira sanfonada no calcanhar. A hélice olha para trás (+Z), para quem espera a largada."""
    y, r = 1.95 + CALCADA, 1.62
    m.spin("Helice", (x, y, z + 0.5), (0, 0, 1))
    m.add("Ventilador", cor, lp.shape_lathe, lp.place((x, y, z), (90, 0, 0)), profile=[(0.55, -1.1), (1.24, -0.7), (r + 0.02, 0.5)], segments=12)
    m.torus("Ventilador", cor2, r + 0.02, 0.2, pos=(x, y, z + 0.52), rot=(90, 0, 0), segments=12, tube_segments=4)
    roda = [(x + (r - 0.03) * math.sin(2 * math.pi * k / 12), y + (r - 0.03) * math.cos(2 * math.pi * k / 12), z + 0.12) for k in range(12)]
    casca(m, "Grade", [roda], lambda i, k: INK, centros=[(x, y, z - 1)], pontas=(None, (x, y, z + 0.121)))
    for k in range(3):
        m.add("Helice", WHITE, lp.shape_sphere, lp.place((x, y, z + 0.5), (0, 0, 120 * k + 20)) @ lp.place((0, 0.74, 0), (0, 30, 0)), radius=0.5, scale=(1.0, 1.3, 0.16), segments=8, rings=3)
    m.dome("Helice", cor2, 0.36, 0.3, pos=(x, y, z + 0.52), rot=(90, 0, 0), segments=7, rings=1)
    for a in (45, 135):
        m.add("Grade", INK, lp.shape_tube, lp.place((x, y, z + 0.86), (0, 0, a)), points=[(-1.58, 0, -0.2), (0, 0, 0.06), (1.58, 0, -0.2)], radius=0.07, segments=4, cap_rings=0)
    m.box("Grade", INK, (2.5, 0.4, 1.6), pos=(x, CALCADA + 0.2, z), bevel=0.12)
    m.box("Grade", INK, (0.6, 0.8, 0.6), pos=(x, CALCADA + 0.6, z))
    fim = 2.0  # dentro do calcanhar
    pontos = [(x, y + (1.45 - y) * k / 4, z - 0.9 + (fim - z + 0.9) * k / 4) for k in range(5)]
    m.tube("Mangueira", c(60, 62, 84), pontos, [0.66 if k % 2 == 0 else 0.5 for k in range(5)], segments=6, cap_rings=0)


CABECA = 1.24  # o tamanho da cabeça: para se ver do começo da avenida


def cabeca_boia(m, y, touca, touca2, modo):
    """A cabeça do ladrão, espiando por cima do painel como quem olha por cima do muro: gorro, máscara, os olhos, o nariz caído na beirada e as luvas
    segurando. modo "largada": sobrancelha de quem vai aprontar; "chegada": olhos arregalados (a coroa vem à parte)."""
    h = Sub(m, (0, y, 0), scale=(CABECA,) * 3)
    n = 18
    casca(h, "Rosto", [volta((0, yy, 0), n, w, d, k=2.6) for yy, w, d in ((-0.7, 3.12, 2.5), (0.6, 3.3, 2.66))], lambda i, k: SKIN, centros=[(0, 0, 0)] * 2)
    casca(h, "Mascara", [volta((0, yy, 0), n, w, d, k=2.6) for yy, w, d in ((0.44, 3.28, 2.64), (0.56, 3.44, 2.80), (1.3, 3.44, 2.80), (2.1, 3.36, 2.72), (2.3, 3.0, 2.4))],
          lambda i, k: INK, centros=[(0, 1.3, 0)] * 5)
    for s in (-1, 1):
        olho(h, "Olho", (s * 1.24, 1.36, -2.62), 0.98, olha=(-s * 0.08, -0.26), rot=(6, -s * 7, 0), palpebra=(0.17, s * 9) if modo == "largada" else None, tampa=INK)
        h.sphere("Rosto", SKIN, 0.68, pos=(s * 3.35, 0.45, 0.2), scale=(0.55, 1, 0.8), segments=7, rings=3)
    h.sphere("Rosto", SKIN_D, 0.8, pos=(0, 0.12, -3.0), scale=(1.0, 1.28, 0.95), segments=9, rings=5)
    # o gorro de tricô, com a barra dobrada
    casca(h, "Gorro", [volta((0, yy, 0.05), n, w, d, k=2.4, gomos=0.075) for yy, w, d in ((2.7, 3.2, 2.62), (3.5, 3.02, 2.46), (4.2, 2.42, 1.98), (4.62, 1.4, 1.16))], lambda i, k: touca,
          centros=[(0, 2.6, 0.05)] * 4, pontas=(None, (0, 4.76, 0.05)))
    casca(h, "Gorro", [volta((0, yy, 0.05), n, w, d, k=2.4, gomos=0.05) for yy, w, d in ((1.98, 3.2, 2.6), (2.08, 3.66, 3.02), (2.82, 3.62, 2.98), (3.0, 3.2, 2.6))], lambda i, k: touca2,
          centros=[(0, 2.5, 0.05)] * 4)
    # as luvas na beirada do painel
    for s in (-1, 1):
        g = Sub(m, (s * 5.7, y - 0.2, -2.5), (0, 0, s * 4), scale=(1.2,) * 3)
        g.sphere("Luva", INK, 1.0, pos=(0, 0.2, 0.25), scale=(0.98, 0.62, 0.9), segments=9, rings=5)
        for d in (-1, 0, 1):
            g.tube("Luva", INK, [(d * 0.6, 0.34, -0.3), (d * 0.62, 0.1, -0.88), (d * 0.62, -0.62, -0.94)], [0.36, 0.38, 0.22], segments=5, cap_rings=0)
    return h


def coroa(m, pos, rot, r=1.5, bolas=True):
    """A coroa de cinco pontas, com uma bolinha em cada uma."""
    s = Sub(m, pos, rot)
    n = 5
    lados = 4 * n

    def anel(raio, alto):
        return [(raio(k) * math.sin(2 * math.pi * k / lados), alto(k), -raio(k) * math.cos(2 * math.pi * k / lados)) for k in range(lados)]

    def ponta(k):
        return abs(2 * (k % 4) / 4 - 1) ** 1.2

    fora = [anel(lambda k: r, lambda k: 0.0), anel(lambda k: r * 1.04, lambda k: 0.62), anel(lambda k: r * (1.06 + 0.1 * ponta(k)), lambda k: 0.8 + 1.0 * ponta(k))]
    casca(s, "Coroa", fora, lambda i, k: GOLD, centros=[(0, 0.5, 0)] * 3)
    # o avesso das pontas: o jogo não desenha a face vista por trás
    dentro = [[(x * 0.95, y, z * 0.95) for x, y, z in volta_] for volta_ in fora[1:]]
    casca(s, "Coroa", dentro, lambda i, k: GOLD_D, centros=[[(x * 2, y, z * 2) for x, y, z in volta_] for volta_ in dentro])
    casca(s, "Coroa", [volta((0, y, 0), 14 if bolas else 10, r * f, r * f) for y, f in ((-0.06, 1.0), (0.14, 1.16), (0.36, 1.03))], lambda i, k: GOLD_L, centros=[(0, 0.1, 0)] * 3)
    for k in range(n if bolas else 0):
        a = 2 * math.pi * k / n
        s.sphere("Coroa", (RED, GREEN, c(60, 140, 240))[k % 3], 0.4, pos=(1.16 * r * math.sin(a), 1.9, -1.16 * r * math.cos(a)), segments=6, rings=3)
    return s


NOITE, CREME = c(24, 24, 46), c(255, 246, 214)


def painel(m, y, almofada, moldura):
    """O painel da contagem: a almofada inflável no meio da travessa e a caixa lisa e escura de 14 x 4 que atravessa ela (o código escreve nas duas
    caras, Front, -Z, e Back: 3, 2, 1, JÁ!, o tempo e o recorde), com a moldura clara em volta."""
    m.separate("Painel")
    fofo(m, "Almofada", almofada, (17.8, 6.9, 6.4), (0, y, 0), k=4.6, n=5)
    m.box("Painel", NOITE, (14.0, 4.0, 2 * PAINEL_Z), pos=(0, y, 0))
    for z in (-1, 1):
        cantos = lp.rounded_outline([(-7.29, -2.29), (7.29, -2.29), (7.29, 2.29), (-7.29, 2.29)], 0.35, 2)
        m.loop("Moldura", moldura, [(x, y + v, z * (PAINEL_Z - 0.05)) for x, v in cantos], 0.27, 0.28, (0, 0, 1), segments=5)


PAINEL_Y, PAINEL_Z = Arco.Y + 0.9, 3.3  # o meio do painel e a distância de cada cara dele até o meio do pórtico
CANTOS = (3, 4, 14, 15)
DENTRO = (9,)  # o meio da travessa mora dentro da almofada


def arco_vazio(nome):
    """O modelo do pórtico: até 6.000 triângulos no jogo (7.000 desenhados, com o que fica escondido dentro dos tubos). Os olhos são uma peça só deles,
    que o alívio não toca."""
    m = model(nome, 7000, view=(-0.55, 0.12, -1.4))
    m.separate("Olho")
    m.crisp = (("Olho",), 3)
    return m


def emendas(arco):
    """Os caminhos das costuras: 3 gomos por perna, 2 por canto, 4 de cada lado da travessa e um só no meio, escondido na almofada."""
    a, b = arco.perna, arco.perna + arco.curva
    lado = (arco.meio / 2 - 8.0) / 4
    ida = [a * k / 3 for k in range(3)] + [a + arco.curva / 2 * k for k in range(2)] + [b + lado * k for k in range(5)]
    return ida + [arco.total - s for s in reversed(ida)]


BLUE = c(36, 104, 232)


def portico_largada():
    """O da largada: as pernas de listra torcida verde e amarela, os tênis azuis e a cara de quem vai aprontar."""
    m = arco_vazio("PorticoLargada")
    arco = Arco()
    gomos = emendas(arco)
    tubo(m, arco, gomos, lambda g, metade, k: GREEN if (k // 4) % 2 else YELLOW, GREEN_D, torce=2.0, pula=DENTRO)
    painel(m, PAINEL_Y, GREEN, YELLOW)
    cabeca_boia(m, PAINEL_Y + 3.4, GREEN, YELLOW, "largada")
    for s in (-1, 1):
        tenis_boia(m, s * arco.X, BLUE, YELLOW, WHITE, GREEN, YELLOW)
    ventilador(m, arco.X, 5.6, BLUE, YELLOW)
    m.pivot()
    return m


def portico_chegada():
    """O da chegada: as pernas quadriculadas, os cantos, o painel e os tênis de ouro, e a coroa em cima do gorro."""
    m = arco_vazio("PorticoChegada")
    black = c(38, 38, 54)
    arco = Arco()
    gomos = emendas(arco)
    tubo(m, arco, gomos, lambda g, metade, k: GOLD if g in CANTOS else (black if (k // 2 + metade) % 2 else WHITE), GOLD_D, pula=DENTRO)
    for g in CANTOS:
        brilho(m, arco, gomos[g], gomos[g + 1], GOLD_L)
    painel(m, PAINEL_Y, GOLD, WHITE)
    cabeca_boia(m, PAINEL_Y + 3.4, c(66, 70, 108), c(104, 110, 162), "chegada")
    coroa(m, (0.5, PAINEL_Y + 8.75, 0.1), (0, 0, -9), 2.1)
    for s in (-1, 1):
        tenis_boia(m, s * arco.X, GOLD, INK, WHITE, INK, WHITE)
    ventilador(m, arco.X, 5.6, RED, YELLOW)
    m.pivot()
    return m


# --------------------------------------------------------------------------------------------------------------------------- o pódio
SILVER, SILVER_D, SILVER_L = c(206, 218, 240), c(146, 160, 196), c(246, 250, 255)
BRONZE, BRONZE_D, BRONZE_L = c(226, 138, 70), c(170, 88, 42), c(255, 198, 142)
GOMO = 1.28  # a altura de cada boia do pódio
PODIO = {1: (0.0, 3 * GOMO, 0.0), 2: (4.68, 2 * GOMO, 0.0), 3: (-4.68, GOMO, 0.0)}  # o meio do tampo de cada degrau


def podio():
    """Três pilhas de boias: a do 1 com três (e a cara mascarada na de cima), a do 2 com duas, a do 3 com uma. O número em relevo numa rodela, na frente."""
    m = model("Podio", 2500, view=(-0.5, 0.5, -1.4))
    n = 20
    for q, (cor, escura, clara) in {1: (GOLD, GOLD_D, c(255, 224, 112)), 2: (SILVER, SILVER_D, c(232, 240, 255)), 3: (BRONZE, BRONZE_D, c(250, 178, 116))}.items():
        x, topo, _ = PODIO[q]
        boias = round(topo / GOMO)
        w, fundo = 2.34, 2.3

        def anel(y, f):
            return volta((x, y, 0), n, w * f, fundo * f, k=4.2)

        for b in range(boias):
            y0 = b * GOMO
            aneis = [anel(y0 + GOMO * f, 1 - 0.10 * abs(2 * f - 1) ** 2.4) for f in (0.04, 0.2, 0.5, 0.8, 0.96)]
            casca(m, "Boia", aneis, lambda i, k: cor, centros=[(x, y0 + GOMO / 2, 0)] * 5)
            if b < boias - 1:  # a costura entre uma boia e outra
                casca(m, "Costura", [aneis[-1], anel(y0 + GOMO * 1.04, 1 - 0.10 * 0.92 ** 2.4)], lambda i, k: escura, centros=[(x, y0 + GOMO, 0)] * 2)
        # o tampo claro, estufado, com a costura em volta
        casca(m, "Costura", [anel(topo - GOMO * 0.04, 0.918), anel(topo - 0.02, 0.86)], lambda i, k: escura, centros=[(x, topo - 1, 0)] * 2)
        casca(m, "Tampo", [anel(topo - 0.02, 0.86), anel(topo + 0.05, 0.78)], lambda i, k: clara, centros=[(x, topo - 1, 0)] * 2, pontas=(None, (x, topo + 0.07, 0)))
        # a rodela com o número
        y, r = {1: (GOMO * 1.02, 1.16), 2: (GOMO, 1.0), 3: (GOMO * 0.5, 0.62)}[q]
        m.cylinder("Rodela", WHITE, 0.34, r, pos=(x, y, -fundo - 0.06), axis="Z", segments=16, bevel=0.08)
        L.nome(m, "Numero", str(q), "LuckiestGuy-Regular", r * 1.28, pos=(-x, y, fundo + 0.2), cor=INK, fundo=0.16, bisel=0.05, frente=L.OLHA_Z, tol=0.03)
    # a cara do ladrão na boia de cima
    y0 = 2 * GOMO
    casca(m, "Mascara", [volta((0, y0 + GOMO * f, 0), n, 2.34 * g, 2.3 * g, k=4.2) for f, g in ((0.2, 0.975), (0.32, 1.025), (0.68, 1.025), (0.82, 0.975))],
          lambda i, k: INK, centros=[(0, y0 + GOMO / 2, 0)] * 4)
    for s in (-1, 1):
        olho(m, "Olho", (s * 0.66, y0 + GOMO * 0.54, -2.3), 0.52, olha=(-s * 0.05, -0.16), rot=(0, 0, 0), palpebra=(0.16, -s * 10), tampa=INK, seg=10)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------------------- o cronômetro da praça
WING, WING_D = c(228, 234, 252), c(150, 160, 204)


def tenis_gordo(m, label, pos, giro, cor, sola, cadarco):
    """O tênis de cano baixo de quem fica de pé: 1,7 de largura por 2,5 de fundo, a origem embaixo do calcanhar, a ponta para -Z."""
    s = Sub(m, pos, (0, giro, 0), label=label)
    n = 12
    casca(s, label, [volta((0, y, -0.9), n, 0.84 * f, 1.26 * f, k=2.6) for y, f in ((0.0, 0.94), (0.12, 1.0), (0.36, 0.97))], lambda i, k: sola, centros=[(0, 0.2, -0.9)] * 3,
          pontas=((0, 0.0, -0.9), None))
    corpo = [(0.34, 0.77, 1.16, -0.9), (0.64, 0.77, 1.0, -0.76), (0.96, 0.64, 0.68, -0.42), (1.1, 0.54, 0.56, -0.36)]
    casca(s, label, [volta((0, y, z), n, rx, rz, k=2.2) for y, rx, rz, z in corpo], lambda i, k: cor, centros=[(0, y, z) for y, _, _, z in corpo], pontas=(None, (0, 1.06, -0.36)))
    s.sphere(label, sola, 0.7, pos=(0, 0.46, -1.62), scale=(1.0, 0.62, 0.72), segments=9, rings=4)
    for k in range(2):
        s.tube(label, cadarco, [(-0.42, 0.86 - 0.17 * k, -0.94 - 0.22 * k), (0, 0.96 - 0.17 * k, -1.1 - 0.22 * k), (0.42, 0.86 - 0.17 * k, -0.94 - 0.22 * k)], 0.095, segments=4, cap_rings=0)
    return s


def asa(m, label, s, pos, cor, ombro, escala=1.0, giro=0.0, abre=12, ponta=0.0, material=""):
    """A asinha gorda de pombo, aberta para o lado s: três penas redondas na ponta e o ombro mais escuro por cima, dos dois lados. giro: quanto ela
    sobe; abre: quanto vem para a frente (negativo: vai para trás); ponta: quanto a ponta levanta no próprio plano da asa, antes de abrir."""
    w = Sub(m, pos, (0, s * abre, s * giro), label=label, scale=(escala,) * 3)
    if ponta:
        w = Sub(w, (0, 0, 0), (0, 0, s * ponta), label=label)
    fora = [(0, -0.40), (0.42, -0.72), (0.78, -0.82), (1.04, -0.74), (1.14, -0.54), (1.06, -0.34), (1.42, -0.38), (1.64, -0.24), (1.70, 0.0), (1.56, 0.18),
            (1.90, 0.18), (2.12, 0.36), (2.16, 0.62), (1.98, 0.86), (1.44, 0.96), (0.66, 0.80), (0, 0.46)]
    perto = [(-0.1, -0.30), (0.44, -0.44), (0.86, -0.26), (1.08, 0.10), (1.04, 0.46), (0.62, 0.60), (-0.1, 0.36)]
    for forma, grosso, tinta in ((fora, 0.42, cor), (perto, 0.64, ombro)):
        linha = [(s * x, y) for x, y in forma]
        w.slab(label, tinta, linha if s > 0 else linha[::-1], grosso, plane="XY", bevel=0.13, segments=1, material=material)
    return w


# o lugar das coisas do cronômetro: o meio e o raio da caixa, o raio do mostrador, a face lisa do visor (largura, altura, y do meio, |z|) e a raiz das asas
PLACA = {"Y": 3.95, "R": 2.80, "Dentro": 2.40, "Painel": (4.6, 2.0), "PainelY": 3.66, "Z": 1.2, "Asa": (1.42, 5.22, 1.02)}


def cronometro():
    """A CronometroPlaca, a única peça da corrida que mora no mapa: um cronômetro gordo de pé na calçada da boca da praça, com a máscara da turma, meia
    listrada, tênis, o botão vermelho em cima e as asinhas de pombo nas costas. O código escreve CORRIDA EM 4:32 no visor (Painel), dos dois lados.
    Cabe em 6 studs de largura, e as costas têm graça: todo mundo passa atrás dele o dia inteiro."""
    m = model("CronometroPlaca", 2500, view=(-0.55, 0.2, -1.4))
    cy, r, d = PLACA["Y"], PLACA["R"], PLACA["Dentro"]
    ax, ay, az = PLACA["Asa"]
    m.separate("Painel")
    m.separate("Olhos")
    m.separate("Boca")
    m.crisp = (("Olhos",), 3)
    m.spin("AsaE", (-ax, ay, az), (0, 0, 1))
    m.spin("AsaD", (ax, ay, az), (0, 0, 1))
    m.slide("Botao", (0, -1, 0), 0.3)
    m.spin("PeD", (1.06, 0.0, 0.55), (1, 0, 0))
    n = 28

    def roda(raio, z):
        return [(raio * math.sin(2 * math.pi * k / n), cy + raio * math.cos(2 * math.pi * k / n), z) for k in range(n)]

    # a caixa: o aro gordo amarelo na frente e atrás e a volta quadriculada do lado
    frente = [(d - 0.02, -0.80), (d + 0.10, -1.05), (r - 0.10, -0.98), (r + 0.02, -0.56)]
    perfil = frente + [(r, 0.0)] + [(a, -z) for a, z in frente[::-1]]
    casca(m, "Caixa", [roda(a, z) for a, z in perfil], lambda i, k: (INK if (k + i) % 2 else WHITE) if i in (3, 4) else YELLOW, centros=[(0, cy, z * 0.4) if a > d else (0, cy, z * 4) for a, z in perfil])
    for z in (-1, 1):
        casca(m, "Mostrador", [roda(d, z * 0.80)], lambda i, k: CREME, centros=[(0, cy, 0)], pontas=(None, (0, cy, z * 0.801)))
    # o visor largo, com a moldura de canto redondo
    w, h = PLACA["Painel"]
    y0, z0 = PLACA["PainelY"], PLACA["Z"]
    m.box("Painel", NOITE, (w, h, 2 * z0), pos=(0, y0, 0))
    a, b = w / 2 + 0.26, h / 2 + 0.26
    m.slab("Moldura", GREEN, lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], 0.56, 2), 2 * z0 - 0.05, pos=(0, y0, 0), plane="XY", bevel=0.12, segments=1)

    # a máscara veste a caixa: segue o aro por fora, da frente até o nó de trás
    def faixa(raio, z, b=0.92, t=2.06):
        lado = [(math.sqrt(max(raio * raio - v * v, 0.01)), v) for v in (b, (b + t) / 2, t)]
        return [(x, cy + v, z) for x, v in lado] + [(-x, cy + v, z) for x, v in lado[::-1]]

    pele = [(d - 0.10, -0.87), (d + 0.05, -1.13), (r - 0.04, -1.06), (r + 0.09, -0.56)]
    pele += [(a, -z) for a, z in pele[::-1]]
    casca(m, "Mascara", [faixa(a, z) for a, z in pele], lambda i, k: INK, centros=[(0, cy + 1.5, 0)] * len(pele), pontas=((0, cy + 1.5, -0.872), (0, cy + 1.5, 0.872)))
    for s in (-1, 1):
        olho(m, "Olhos", (s * 0.69, cy + 1.58, -0.90), 0.64, olha=(-s * 0.08, -0.20), rot=(5, -s * 3, 0), palpebra=(0.13, s * 3), tampa=INK, seg=12)
        # as pontas do nó caem por cima da moldura de trás
        fofo(m, "Mascara", INK, (0.5, 1.15, 0.2), (s * 0.36, cy + 1.14, 1.20), (14, 0, s * 27), k=3, n=2)
        asa(m, "AsaE" if s < 0 else "AsaD", s, (s * ax, ay, az), WING, WING_D, 1.12, 40, -32)
    m.sphere("Mascara", INK, 0.32, pos=(0, cy + 1.60, 1.10), segments=7, rings=4)
    # o sorriso de lado, embaixo do visor
    m.tube("Boca", INK, curva([(-0.74, cy - 1.70, -0.82), (-0.30, cy - 1.94, -0.84), (0.22, cy - 1.96, -0.84), (0.80, cy - 1.62, -0.82)], 2), 0.085, segments=5, cap_rings=0)
    # o botão vermelho de cima, que afunda quando a corrida está para sair
    m.cylinder("Caixa", YELLOW, 0.5, 0.46, pos=(0, cy + r + 0.1, 0), segments=10)
    m.lathe("Botao", RED, [(0.0, 0.0), (0.74, 0.02), (0.84, 0.2), (0.72, 0.46), (0.0, 0.56)], pos=(0, cy + r + 0.32, 0), segments=12)
    for s in (-1, 1):
        # a perna de meia listrada; o pé direito bate no chão quando a hora chega
        aneis = [volta((s * (0.94 + 0.04 * k), 1.66 - 0.24 * k, 0.10), 8, 0.44, 0.44) for k in range(4)]
        casca(m, "Meia", aneis, lambda i, k: INK if i % 2 else WHITE, centros=[(s, 1.3, 0.10)] * 4)
        tenis_gordo(m, "PeE" if s < 0 else "PeD", (s * 1.06, 0, 0.50), -s * 13, BLUE, WHITE, YELLOW)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------------------------ os pórticos murchos
def tenis_murcho(m, x, cor, cor2, sola, friso):
    """O tênis do pórtico sem ar: a sola no lugar de sempre e o cano caído de lado."""
    s = Sub(m, (x, CALCADA, -0.55))
    n = 10
    bico = (n - 2, n - 1, 0, 1)
    casca(s, "Sola", [volta((0, y, 0), n, 2.4 * f, 3.05 * f, k=2.7) for y, f in ((0.0, 0.97), (0.26, 1.0), (0.56, 0.95))], lambda i, k: friso if i == 0 else sola, centros=[(0, 0.3, 0)] * 3)
    lado = 1 if x > 0 else -1
    corpo = [(0.50, 2.24, 2.82, 0.0, 0.0), (0.96, 2.10, 2.44, 0.1, 0.06), (1.42, 1.74, 1.7, 0.6, 0.42), (1.20, 1.0, 0.92, 0.7, 0.5)]
    casca(s, "Tenis", [volta((-lado * dx, y, z), n, rx, rz, k=2.3) for y, rx, rz, z, dx in corpo], lambda i, k: ("Sola", sola) if i == 0 and k in bico else cor2 if i == 2 else cor,
          centros=[(-lado * dx, y - 0.7, z) for y, _, _, z, dx in corpo], pontas=(None, (-lado * 0.5, 0.98, 0.7)))


def pano(m, cor, gomos=9):
    """O tubo sem ar, caído de um pé ao outro: uma lagarta de pano, larga e mole, com um resto de ar em cada gomo, as costuras chupadas e as pernas
    amontoadas em cima dos tênis. cor(g, j): g é o gomo, j a coluna do pano (6), da beirada da frente à de trás."""
    meio = Arco.X - 1.4
    dobras, larg = (0.0, 0.62, 0.96, 0.92, 1.0, 0.60, 0.0), (-1.0, -0.87, -0.5, 0.0, 0.5, 0.87, 1.0)
    aneis, centros = [], []
    for g in range(gomos):
        for f in (0.0, 0.27, 0.73) if g < gomos - 1 else (0.0, 0.27, 0.73, 1.0):
            x = meio * (1 - 2 * (g + f) / gomos)
            cheio = 0.0 if f in (0.0, 1.0) else 1.0
            monte = 1 + 0.55 * math.exp(-((abs(x) - 23.0) / 3.4) ** 2)
            alto = (0.46 + cheio * (0.86 + 0.24 * math.sin(2.1 * g + 1) + 0.12 * math.sin(5 * g + 9 * f))) * monte
            cz = 0.5 + 1.3 * math.sin(0.19 * x + 0.4) * (1 - (x / meio) ** 4)
            t = min(max((abs(x) - 23.4) / 1.2, 0.0), 1.0)
            sobe = 0.01 + 0.17 * t * t * (3 - 2 * t)  # o meio-fio e a calçada
            aneis.append([(x + 0.3 * math.sin(1.3 * j + g) * cheio, sobe + alto * p * (1 + 0.08 * math.sin(1.9 * g + 1.6 * j)), cz + (2.35 + 0.9 * cheio) * v) for j, (p, v) in enumerate(zip(dobras, larg))])
            centros.append((x, -3.0, cz))
    casca(m, "Pano", aneis, lambda i, k: cor(i // 3, k), fecha=False, centros=centros)


def cabeca_murcha(m, touca, touca2):
    """A cabeça do ladrão sem ar, esparramada atrás do painel e dormindo de olho fechado: ele acorda quando o ventilador enche."""
    h = Sub(m, (0.2, 0.74, 0.8), (8, 0, 2), scale=(1.42, 0.60, 1.2))
    n = 12
    casca(h, "Rosto", [volta((0, yy, 0), n, w, d, k=2.6) for yy, w, d in ((-0.95, 3.4, 2.8), (0.5, 3.3, 2.66))], lambda i, k: SKIN, centros=[(0, 0, 0)] * 2)
    casca(h, "Mascara", [volta((0, yy, 0), n, w, d, k=2.6) for yy, w, d in ((0.36, 3.3, 2.66), (0.62, 3.48, 2.84), (2.3, 3.36, 2.72))], lambda i, k: INK, centros=[(0, 1.3, 0)] * 3)
    for s in (-1, 1):
        o = Sub(h, (s * 1.28, 1.36, -2.62), (4, -s * 7, 0))
        o.dome("Olho", SKIN, 1.0, 0.5, rot=(-90, 0, 0), scale=(1.0, 1.0, 1.06), segments=10, rings=2)
        o.tube("Olho", INK, [(-0.86, -0.06, -0.30), (-0.48, -0.46, -0.46), (0.0, -0.60, -0.50), (0.48, -0.46, -0.46), (0.86, -0.06, -0.30)], 0.1, segments=4, cap_rings=0)
    h.sphere("Rosto", SKIN_D, 0.86, pos=(0, 0.08, -3.05), scale=(1.0, 1.2, 0.95), segments=8, rings=4)
    casca(h, "Gorro", [volta((0, yy, 0.05), n, w, d, k=2.4) for yy, w, d in ((2.0, 3.3, 2.7), (2.2, 3.74, 3.08), (2.95, 3.5, 2.9))], lambda i, k: touca2, centros=[(0, 2.5, 0.05)] * 3)
    casca(h, "Gorro", [volta((0.3 * q, yy, 0.05), n, w, d, k=2.4) for q, (yy, w, d) in enumerate(((2.8, 3.2, 2.62), (3.9, 2.7, 2.2), (4.4, 1.5, 1.2)))], lambda i, k: touca,
          centros=[(0, 2.4, 0.05)] * 3, pontas=(None, (0.8, 4.1, 0.05)))


def painel_caido(m, moldura):
    """O painel apagado, deitado no chão na frente dele."""
    m.separate("Painel")
    p = Sub(m, (-0.5, 0.62, -6.9), (84, 7, 0))
    p.box("Painel", NOITE, (14.0, 4.0, 0.7))
    cantos = lp.rounded_outline([(-7.29, -2.29), (7.29, -2.29), (7.29, 2.29), (-7.29, 2.29)], 0.35, 1)
    p.loop("Moldura", moldura, [(x, v, -0.2) for x, v in cantos], 0.29, 0.34, (0, 0, 1), segments=5)


def portico_murcho():
    """O da largada sem ar, no mesmo lugar e com os mesmos pés do cheio: a cena troca um pelo outro enquanto o ventilador sopra."""
    m = model("PorticoMurcho", 1900, view=(-0.55, 0.5, -1.4))
    m.separate("Olho")
    m.crisp = (("Olho",), 3)
    pano(m, lambda g, j: GREEN if g % 2 else YELLOW)
    cabeca_murcha(m, GREEN, YELLOW)
    painel_caido(m, YELLOW)
    for s in (-1, 1):
        tenis_murcho(m, s * Arco.X, BLUE, YELLOW, WHITE, GREEN)
    ventilador(m, Arco.X, 5.6, BLUE, YELLOW)
    m.pivot()
    return m


def portico_murcho_chegada():
    """O da chegada sem ar: o pano quadriculado e a coroa caída do lado."""
    m = model("PorticoMurchoChegada", 1900, view=(-0.55, 0.5, -1.4))
    m.separate("Olho")
    m.crisp = (("Olho",), 3)
    black = c(38, 38, 54)
    pano(m, lambda g, j: black if (j // 2 + g) % 2 else WHITE, gomos=8)
    cabeca_murcha(m, c(66, 70, 108), c(104, 110, 162))
    painel_caido(m, WHITE)
    coroa(m, (6.6, 1.75, -1.6), (10, 24, -62), 1.9, bolas=False)
    for s in (-1, 1):
        tenis_murcho(m, s * Arco.X, GOLD, INK, WHITE, INK)
    ventilador(m, Arco.X, 5.6, RED, YELLOW)
    m.pivot()
    return m


# ----------------------------------------------------------------------------------------------------------- a fita, as medalhas e os prêmios
FITA_Y = 3.0  # a altura do peito


def fita():
    """A fita da chegada, de uma perna à outra do pórtico, vermelha de beirada branca. As duas metades se encontram no meio, em dente de serra, como pano
    rasgado: na hora, FitaE e FitaD giram cada uma na sua perna."""
    m = model("FitaChegada", 500, view=(-0.35, 0.3, -1.4))
    w, n = VAO + 0.3, 11
    alturas, dente = (-0.5, -0.32, 0.0, 0.32, 0.5), (0.20, -0.16, 0.22, -0.20, 0.14)
    for s, label in ((-1, "FitaE"), (1, "FitaD")):
        m.spin(label, (s * w, FITA_Y, 0), (0, 1, 0))
        aneis, centros = [], []
        for q in range(n + 1):
            t = q / n
            y, z = FITA_Y - 0.4 * t * (2 - t), 0.16 * math.sin(7 * t) * (1 - t)
            frente = [(s * w * (1 - t) + (dente[r] if q == n else 0.0), y + v, z + 0.05 * math.sin(3 * v + 5 * t) * (1 - t) - 0.035) for r, v in enumerate(alturas)]
            aneis.append(frente + [(x, yy, zz + 0.07) for x, yy, zz in frente[::-1]])
            centros.append((s * w * (1 - t), y, z))
        casca(m, label, aneis, lambda i, k: RED if k in (1, 2, 6, 7) else WHITE, centros=centros)
    m.pivot()
    return m


def medalha(nome, lugar, cor, escura, clara):
    """A medalha do pescoço: a fita verde e amarela que passa por cima dos ombros e o disco com o número. No frame do UpperTorso do R15 (2 x 1,6 x 1),
    com a origem no pé do pescoço; fica no peito até a corrida seguinte."""
    m = model(nome, 600, view=(-0.4, 0.12, -1.3))
    m.attach("UpperTorso", (0.0, 0.8, 0.0), (2.0, 1.6, 1.0))
    pontos = [(0.0, 0.06, 0.53), (0.36, 0.09, 0.40), (0.52, 0.09, 0.0), (0.48, 0.05, -0.42), (0.40, -0.18, -0.56), (0.08, -0.80, -0.60)]
    fora = [(0.0, 0.3, 1.0), (0.1, 1.0, 0.5), (0.1, 1.0, 0.0), (0.05, 0.8, -0.6), (0.0, 0.1, -1.0), (0.0, 0.0, -1.0)]
    for s in (-1, 1):
        linha, normais = curva([(s * x, y, z) for x, y, z in pontos], 2), curva([(s * x, y, z) for x, y, z in fora], 2)
        aneis, centros = [], []
        for q, (p, f) in enumerate(zip(linha, normais)):
            p, f = Vector(p), Vector(f).normalized()
            t = (Vector(linha[min(q + 1, len(linha) - 1)]) - Vector(linha[max(q - 1, 0)])).normalized() if q else Vector((s, 0, 0))  # na nuca as duas metades se encontram retas
            lado = t.cross(f).normalized() * (0.17 * s)
            aneis.append([tuple(p - lado), tuple(p - lado * 0.55 + f * 0.05), tuple(p + f * 0.06), tuple(p + lado * 0.55 + f * 0.05), tuple(p + lado)])
            centros.append(tuple(p - f * 0.4))
        casca(m, "Fita", aneis, lambda i, k: YELLOW if k < 2 else GREEN, fecha=False, centros=centros)
    y, z = -1.10, -0.64
    m.cylinder("Medalha", cor, 0.15, 0.46, pos=(0, y, z), axis="Z", segments=18, bevel=0.045, material="Metal")
    m.cylinder("Medalha", escura, 0.04, 0.35, pos=(0, y, z - 0.075), axis="Z", segments=16, material="Metal")
    L.nome(m, "Numero", str(lugar), "LuckiestGuy-Regular", 0.44, pos=(0, y, -z + 0.09), cor=clara, fundo=0.07, bisel=0.02, frente=L.OLHA_Z, tol=0.02)
    m.torus("Medalha", escura, 0.10, 0.038, pos=(0, y + 0.52, z + 0.02), rot=(90, 0, 0), segments=8, tube_segments=4, material="Metal")
    m.pivot()
    return m


def medalha_ouro():
    return medalha("MedalhaOuro", 1, GOLD, GOLD_D, GOLD_L)


def medalha_prata():
    return medalha("MedalhaPrata", 2, SILVER, SILVER_D, SILVER_L)


def medalha_bronze():
    return medalha("MedalhaBronze", 3, BRONZE, BRONZE_D, BRONZE_L)


def garrafinha():
    """A Turbina do Zé, o energético da corrida: a garrafinha gorda de tampa vermelha, mascarada como a turma, com ZÉ no rótulo e o raio embaixo."""
    m = model("Garrafinha", 540, view=(-0.4, 0.22, -1.4))
    n = 12
    perfil = [(0.0, 0.50, GREEN), (0.12, 0.65, GREEN), (0.66, 0.67, GREEN_D), (0.76, 0.60, GREEN_D), (0.86, 0.67, YELLOW), (1.48, 0.67, INK), (1.68, 0.585, INK), (1.90, 0.42, GREEN),
              (2.02, 0.32, GREEN)]
    casca(m, "Garrafa", [volta((0, y, 0), n, r, r) for y, r, _ in perfil], lambda i, k: perfil[i][2], centros=[(0, 0, 0)] + [(0, 1.0, 0)] * 7 + [(0, 2.0, 0)], pontas=((0, 0, 0), None))
    casca(m, "Tampa", [volta((0, y, 0), 9, r, r) for y, r in ((1.97, 0.43), (2.30, 0.43), (2.42, 0.28))], lambda i, k: RED, centros=[(0, 2.1, 0)] * 3, pontas=(None, (0, 2.45, 0)))
    for s in (-1, 1):
        olho(m, "Olho", (s * 0.235, 1.69, -0.50), 0.23, olha=(-s * 0.10, -0.06), rot=(-10, -s * 12, 0), pupila=0.60, seg=8)
    L.nome(m, "Nome", "ZÉ", "Bungee-Regular", 0.38, pos=(0, 1.14, 0.52), cor=RED, fundo=0.19, bisel=0.0, frente=L.OLHA_Z, tol=0.03)
    raio = [(0.03, 0.27), (-0.19, -0.03), (-0.04, -0.03), (-0.09, -0.27), (0.18, 0.06), (0.02, 0.06)]
    m.slab("Raio", YELLOW, [(x * 1.05, y) for x, y in raio], 0.16, pos=(0, 0.38, -0.62), plane="XY")
    m.pivot()
    return m


def tenis_ouro():
    """O par de ouro de quem tem o recorde do dia: cano alto que veste o pé e a canela do R15 (o pé de 1 x 0,3 x 1 em x = -0,5 e 0,5), sola branca e uma
    asinha de pombo no calcanhar. A origem fica no chão, entre os dois pés."""
    m = model("TenisOuro", 900, view=(-0.9, 0.45, -1.1))
    n = 12

    def anel(y, r, frente, tras, k):
        """A volta do tênis: de bico redondo na frente e calcanhar quadrado atrás (a canela do R15 é uma caixa), com um lado reto bem na ponta."""
        out = []
        for q in range(n):
            a = 2 * math.pi * (q + 0.5) / n
            si, co = math.sin(a), math.cos(a)
            comp, kk = (frente, k) if co > 0 else (tras, 6.0)
            out.append((math.copysign(r * abs(si) ** (2 / kk), si), y, -math.copysign(comp * abs(co) ** (2 / kk), co)))
        return out

    biqueira = (n - 2, n - 1, 0)
    for s, label in ((-1, "PeE"), (1, "PeD")):
        m.separate(label)
        t = Sub(m, (s * 0.54, 0, 0), label=label)
        casca(t, label, [anel(y, 0.60 * f, 1.34 * f, 0.64 * f, 2.9) for y, f in ((0.0, 0.95), (0.08, 1.03), (0.24, 1.0))], lambda i, k: WHITE, centros=[(0, 0.12, -0.36)] * 3, pontas=((0, 0, -0.36), None))
        corpo = [(0.22, 0.595, 1.29, 0.62, 2.8), (0.44, 0.60, 1.20, 0.61, 2.6), (0.60, 0.60, 0.92, 0.60, 3.0), (0.78, 0.60, 0.66, 0.60, 4.6), (1.0, 0.60, 0.60, 0.60, 6.0)]
        casca(t, label, [anel(*q) for q in corpo], lambda i, k: WHITE if i < 2 and k in biqueira else (label, GOLD, "Metal"), centros=[(0, y, -0.2) for y, *_ in corpo])
        casca(t, label, [anel(y, r, r, r, 6.0) for y, r in ((0.93, 0.61), (1.02, 0.645), (1.11, 0.55))], lambda i, k: GOLD_L, centros=[(0, 0.95, 0)] * 3)
        for k in range(2):
            y, z = 0.70 + 0.15 * k, -0.77 + 0.11 * k
            t.tube(label, WHITE, [(-0.34, y - 0.05, z + 0.10), (0, y + 0.02, z - 0.02), (0.34, y - 0.05, z + 0.10)], 0.075, segments=5, cap_rings=0)
        # a asinha: três penas simples, uma peça só, com o ombro azulado
        w = Sub(Sub(t, (s * 0.58, 0.66, 0.14), (0, -s * 70, 0), label=label, scale=(0.42,) * 3), (0, 0, 0), (0, 0, s * 26), label=label)
        pena = [(0, -0.36), (0.80, -0.74), (1.10, -0.46), (1.02, -0.30), (1.60, -0.28), (1.56, 0.12), (2.10, 0.30), (1.98, 0.84), (0.70, 0.78), (0, 0.42)]
        ombro = [(-0.1, -0.24), (0.52, -0.34), (0.98, 0.06), (0.86, 0.48), (-0.1, 0.34)]
        for forma, grosso, tinta in ((pena, 0.42, WING), (ombro, 0.62, WING_D)):
            linha = [(s * x, y) for x, y in forma]
            w.slab(label, tinta, linha if s > 0 else linha[::-1], grosso, plane="XY", bevel=0.12, segments=1)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------------------------------------ a perua
LARANJA, LARANJA_D, NATA = c(255, 124, 48), c(204, 78, 34), c(255, 240, 208)
VIDRO, VIDRO_L, CROMO, PNEU = c(150, 214, 245), c(222, 246, 255), c(212, 222, 240), c(46, 46, 54)
TURQUESA, COURO, FERRO = c(52, 190, 186), c(168, 100, 60), c(142, 154, 188)


class Lata:
    """A lataria da perua: um pão de forma. Cada altura é um retângulo de canto muito redondo (quadrado: 2 é o oval, 6 a caixa macia), e tudo o que mora
    em cima dela (vidro, máscara, faixa, porta) pergunta aqui onde a pele passa."""
    # altura, meia largura, meio comprimento da frente, o de trás, quadrado
    LINHAS = [(1.12, 2.90, 6.46, 6.50, 5.5), (1.42, 3.10, 6.82, 6.80, 6.0), (2.30, 3.22, 6.98, 6.92, 6.0), (3.22, 3.20, 6.90, 6.90, 5.4), (3.72, 3.14, 6.72, 6.82, 5.0),
              (5.66, 2.92, 6.12, 6.54, 4.2), (6.14, 2.80, 5.90, 6.38, 4.0), (6.58, 2.42, 5.42, 5.93, 3.6), (6.86, 1.72, 4.55, 5.05, 3.0)]

    def corte(self, y):
        for a, b in zip(self.LINHAS, self.LINHAS[1:]):
            if y <= b[0]:
                t = max((y - a[0]) / (b[0] - a[0]), 0.0)
                return [p + (q - p) * t for p, q in zip(a[1:], b[1:])]
        return self.LINHAS[-1][1:]

    def sai(self, y, x, z, fora):
        """O ponto (x, y, z) da pele, `fora` studs para fora."""
        w, f, t, k = self.corte(y)
        comp = f if z < 0 else t
        n = Vector((math.copysign(abs(x / w) ** (k - 1) / w, x), 0, math.copysign(abs(z / comp) ** (k - 1) / comp, z))).normalized()
        return (x + n.x * fora, y, z + n.z * fora)

    def roda(self, y, a, fora=0.0):
        """No ângulo a: 0 é a frente, 90 o lado direito, 180 a traseira."""
        w, f, t, k = self.corte(y)
        si, co = math.sin(math.radians(a)), math.cos(math.radians(a))
        comp = f if co > 0 else t
        return self.sai(y, math.copysign(w * abs(si) ** (2 / k), si), -math.copysign(comp * abs(co) ** (2 / k), co), fora)

    def lado(self, y, z):
        """Quanto a lateral está do meio, na altura y e no comprimento z."""
        w, f, t, k = self.corte(y)
        return w * max(1 - abs(z / (f if z < 0 else t)) ** k, 0.0) ** (1 / k)

    def ponta(self, y, x, frente=True):
        """O z da frente (ou da traseira) na altura y, a x do meio."""
        w, f, t, k = self.corte(y)
        q = max(1 - abs(x / w) ** k, 0.0) ** (1 / k)
        return -f * q if frente else t * q

    def faixa(self, y, t, abre, frente=True, fora=0.0):
        """Pela frente (ou pela traseira), de t = -1 a 1, até `abre` graus de cada lado, em passos quase iguais."""
        a = math.copysign(abre * abs(t) ** (self.corte(y)[3] / 2), t)
        return self.roda(y, a if frente else 180 - a, fora)

    def contorna(self, y, u, fora=0.0):
        """A volta inteira em passos quase iguais: u de 0 a 1 é a frente (da esquerda para a direita), de 1 a 2 o lado direito (para trás), de 2 a 3 a
        traseira e de 3 a 4 o lado esquerdo."""
        q, t = int(u) % 4, u % 1
        if q in (0, 2):
            return self.faixa(y, 2 * t - 1 if q == 0 else 1 - 2 * t, 45, q == 0, fora)
        a, b = self.roda(y, 45)[2], self.roda(y, 135)[2]
        z = a + (b - a) * (t if q == 1 else 1 - t)
        return self.sai(y, self.lado(y, z) * (1 if q == 1 else -1), z, fora)

    def remendo(self, m, label, cor, y0, y1, abre, frente=True, fora=0.05, n=10, linhas=3, meio=1.0):
        """Um pedaço de canto redondo deitado na pele (o vidro, a máscara). Devolve o contorno dele. meio: a altura no meio (a máscara afina no nariz)."""
        aneis = []
        for q in range(n + 1):
            t = 0.985 * math.sin(math.pi / 2 * (2 * q / n - 1))
            alto = (y1 - y0) / 2 * (1 - abs(t) ** 4.2) ** (1 / 4.2) * (meio + (1 - meio) * min(abs(t) / 0.42, 1.0) ** 2)
            aneis.append([self.faixa((y0 + y1) / 2 + alto * (2 * r / linhas - 1), t, abre, frente, fora) for r in range(linhas + 1)])
        casca(m, label, aneis, lambda i, k: cor, fecha=False, centros=[(a[0][0] * 0.4, (y0 + y1) / 2, a[0][2] * 0.4) for a in aneis])
        return [a[-1] for a in aneis] + [a[0] for a in aneis[::-1]]


PERUA_PORTA = (-2.6, 0.4, 3.0)  # a porta de correr: de z a z, e quanto ela desliza para trás


def perua():
    """A perua que leva a turma para a largada: um pão de forma laranja e nata, de cara mascarada, pálpebra de quem dormiu no volante, dois dentões
    embaixo do para-choque sorridente, a faixa quadriculada na testa, a porta de correr e o bagageiro cheio, com os tênis pendurados pelo cadarço."""
    m = model("PeruaCorrida", 7000, view=(0.95, 0.35, -1.2))
    lata = Lata()
    z0, z1, corre = PERUA_PORTA
    eixo, raio = 4.5, 1.28
    m.slide("PortaLado", (0, 0, 1), corre)
    m.spin("RodaF", (0, raio, -eixo), (1, 0, 0))
    m.spin("RodaT", (0, raio, eixo), (1, 0, 0))
    m.spin("TenisD", (2.28, 7.42, 4.75), (0, 0, 1))
    m.spin("TenisE", (-2.28, 7.42, -0.9), (0, 0, 1))
    m.spin("TenisT", (-1.2, 7.42, 4.9), (1, 0, 0))
    m.separate("Farol")
    m.crisp = (("Farol",), 3)

    # a lataria, com o buraco da porta
    frente, tras, teto = (5, 15, 29, 43, 57, 70), (110, 123, 137, 151, 165, 175), 6.14

    def anel(y):
        aperta = min(lata.corte(y)[1] / lata.corte(teto)[1], 1.0) if y > teto else 1.0
        meia = [lata.roda(y, a) for a in frente] + [(lata.lado(y, z * aperta), y, z * aperta) for z in (z0, (z0 + z1) / 2, z1, 1.9)] + [lata.roda(y, a) for a in tras]
        return [lata.roda(y, 0)] + meia + [lata.roda(y, 180)] + [(-x, yy, z) for x, yy, z in meia[::-1]]

    alturas = [q[0] for q in lata.LINHAS]
    aneis = [anel(y) for y in alturas]
    casca(m, "Corpo", aneis, lambda i, k: None if k in (7, 8) and 1 <= i <= 5 else LARANJA_D if i == 0 else LARANJA if i < 3 else NATA, centros=[(0, y, 0) for y in alturas],
          pontas=(None, (0, 6.98, 0.25)))
    casca(m, "Escuro", [aneis[0]], lambda i, k: INK, centros=[(0, 3, 0)], pontas=(None, (0, 1.1, 0)))
    # a calha do teto
    calha = [[lata.sai(y, x, z, fora) for x, _, z in anel(y)] for y, fora in ((6.02, 0.0), (6.12, 0.12), (6.26, 0.0))]
    casca(m, "Corpo", calha, lambda i, k: LARANJA, centros=[(0, 6.12, 0)] * 3)

    # a faixa quadriculada da corrida, da beirada de trás da porta até a da frente, dando a volta na perua
    ya, yb = lata.roda(3.5, 45)[2], lata.roda(3.5, 135)[2]
    de, ate = 1 + (z1 + 0.1 - ya) / (yb - ya), 5 + (z0 - 0.1 - ya) / (yb - ya)
    passos = [de + (ate - de) * q / 1200 for q in range(1201)]
    soma = [0.0]
    for u, v in zip(passos, passos[1:]):
        soma.append(soma[-1] + (Vector(lata.contorna(3.5, v)) - Vector(lata.contorna(3.5, u))).length)
    n = 2 * round((soma[-1] / 0.56 - 1) / 2) + 1  # ímpar: o xadrez casa com o da porta dos dois lados
    marcas, j = [], 0
    for q in range(n + 1):
        while j < 1200 and soma[j] < soma[-1] * q / n:
            j += 1
        marcas.append(passos[j])
    casca(m, "Claro", [[lata.contorna(y, u, 0.05) for u in marcas] for y in (3.27, 3.71)], lambda i, k: ("Escuro", INK) if k % 2 else ("Claro", WHITE), fecha=False,
          centros=[(0, 3.27, 0), (0, 3.71, 0)])

    # os vidros: cada um deitado na pele, no fundo do caixilho cromado, com o risco de luz e (atrás) a cortininha
    def janela(dona, a, b, y0, y1, s, sai=0.0, cortina=False):
        zc, yc = (a + b) / 2, (y0 + y1) / 2
        desce = (lata.lado(yc, b) - lata.lado(yc, a)) / (b - a)
        tomba = math.degrees(math.atan2(lata.lado(y0, zc) - lata.lado(y1, zc), y1 - y0))
        v = Sub(dona, (s * (lata.lado(yc, zc) + sai), yc, zc), (-tomba, math.degrees(math.atan2(s, -desce)), 0))
        w, h = (b - a) / 2, (y1 - y0) / 2

        def canto(mais, w0):
            return [(x, y, w0) for x, y in lp.rounded_outline([(-w - mais, -h - mais), (w + mais, -h - mais), (w + mais, h + mais), (-w - mais, h + mais)], 0.46 + mais, 2)]
        casca(v, "Cromo", [canto(0.19, -0.18), canto(0.10, 0.15), canto(-0.03, 0.04)], lambda i, k: CROMO, centros=[[(x * 0.93, y * 0.93, -0.3) for x, y, _ in canto(0.10, 0)]] * 3)
        casca(v, "Vidro", [canto(-0.03, 0.04)], lambda i, k: VIDRO, centros=[(0, 0, -1)], pontas=(None, (0, 0, 0.05)))
        u = -s * w * 0.45
        casca(v, "Vidro", [[(u - 0.38, -h * 0.55, 0.07), (u + 0.38, h * 0.62, 0.07)], [(u - 0.12, -h * 0.55, 0.07), (u + 0.12 + 0.52, h * 0.62, 0.07)]], lambda i, k: VIDRO_L, fecha=False, centros=[(0, 0, -1)] * 2)
        if cortina:
            for d in (-1, 1):
                casca(v, "Detalhe", [[(d * w * 0.95, h * 0.80, 0.08), (d * w * 0.95, -h * 0.5, 0.08)], [(d * w * 0.30, h * 0.94, 0.08), (d * w * 0.62, -h * 0.1, 0.08)]], lambda i, k: YELLOW, fecha=False,
                      centros=[(0, 0, -1)] * 2)

    alto, baixo = 5.52, 4.02
    for s in (-1, 1):
        janela(m, -5.35, -3.2, baixo, alto, s)
        janela(m, 0.98, 3.1, baixo, alto, s, cortina=True)
        janela(m, 3.62, 5.45, baixo, alto, s, cortina=True)
    janela(m, z0 + 0.3, z1 - 0.3, baixo, alto, -1)
    for lado, y0, y1, abre in ((True, 3.98, 5.62, 47), (False, 4.1, 5.5, 34)):
        borda = lata.remendo(m, "Vidro", VIDRO, y0, y1, abre, lado, 0.05, n=10 if lado else 7, linhas=2)
        m.tube("Cromo", CROMO, borda + borda[:1], 0.12, segments=4, cap_rings=0)
    for x in (-1, 1):  # os riscos de luz do para-brisa
        casca(m, "Vidro", [[lata.sai(y, x * 0.9 + d + 0.5 * v, lata.ponta(y, x * 0.9 + d + 0.5 * v), 0.09) for v, y in ((0, 4.3), (1, 5.3))] for d in (0.0, 0.3 if x < 0 else 0.16)], lambda i, k: VIDRO_L,
              fecha=False, centros=[(0, 4.8, 0)] * 2)

    # a porta de correr: uma almofada da mesma lata, com vidro, maçaneta, o número da corrida e o pedaço dela da faixa
    porta = Sub(m, label="PortaLado")
    colunas = (z0 - 0.06, z0 + 0.12, (z0 + z1) / 2, z1 - 0.12, z1 + 0.06)
    linhas = ((1.34, 0), (1.52, 1), (2.30, 1), (3.22, 1), (3.72, 1), (5.66, 1), (6.0, 1), (6.16, 0))
    aneis = [[(lata.lado(y, z) + (0.17 if cheio and 0 < q < 4 else -0.04), y, z) for q, z in enumerate(colunas)] for y, cheio in linhas]
    casca(porta, "PortaLado", aneis, lambda i, k: LARANJA if i < 3 else NATA, fecha=False, centros=[(0, y, (z0 + z1) / 2) for y, _ in linhas])
    quadros = [z0 + 0.12 + (z1 - z0 - 0.24) * q / 5 for q in range(6)]
    casca(porta, "PortaLado", [[(lata.lado(y, z) + 0.21, y, z) for z in quadros] for y in (3.27, 3.71)], lambda i, k: WHITE if k % 2 else INK, fecha=False, centros=[(0, 3.27, -1), (0, 3.71, -1)])
    janela(porta, z0 + 0.36, z1 - 0.36, baixo, alto, 1, sai=0.15)
    porta.capsule("PortaLado", CROMO, 0.42, 0.08, pos=(lata.lado(3.0, z0) + 0.27, 2.98, z0 + 0.45), rot=(90, 0, 0), segments=6, rings=1)
    for dona, s, sai in ((porta, 1, 0.17), (m, -1, 0.0)):
        disco = Sub(dona, (s * (lata.lado(2.3, -1.1) + sai + 0.05), 2.30, -1.1), (0, -s * 90, 0))
        disco.cylinder("Claro", WHITE, 0.14, 0.76, axis="Z", segments=16, bevel=0.04)
        L.nome(disco, "Escuro", "7", "LuckiestGuy-Regular", 0.98, pos=(0, 0, 0.06), cor=INK, fundo=0.08, bisel=0.0, frente=L.OLHA_Z, tol=0.03)
    m.tube("Cromo", CROMO, [(lata.lado(3.12, z) + 0.06, 3.12, z) for z in (z1 + 0.1, 2.0, z1 + corre + 0.2)], 0.06, segments=4, cap_rings=0)  # o trilho

    # por dentro: a cabine clara e o banco turquesa, que aparecem com a porta aberta
    x0, x1, za, zb, ya, yb = -2.7, 2.86, z0 - 0.35, 1.0, 1.43, 6.1
    casca(m, "Dentro", [[(x0, ya, z), (x0, yb, z), (x1, yb, z), (x1, ya, z)] for z in (za, zb)], lambda i, k: (c(255, 214, 150), c(255, 236, 200), None, c(120, 84, 74))[k],
          centros=[[(-99, 3.7, z), (0, 99, z), (99, 3.7, z), (0, -99, z)] for z in (za, zb)])
    for z, longe in ((za, -99), (zb, 99)):
        casca(m, "Dentro", [[(x0, ya, z), (x0, yb, z), (x1, yb, z), (x1, ya, z)]], lambda i, k: c(255, 214, 150), centros=[(0, 3.7, longe)], pontas=(None, (0, 3.7, z)))
    # o batente da porta
    for z in (z0, z1):
        casca(m, "Dentro", [[(lata.lado(y, z), y, z) for y in alturas[1:7]], [(x1 - 0.1 - 0.12 * k, y, z) for k, y in enumerate(alturas[1:7])]], lambda i, k: LARANJA_D, fecha=False,
              centros=[(3, 3.7, z * 9 if z < 0 else 99)] * 2)
    m.box("Dentro", c(120, 84, 74), (3.7, 0.7, 1.0), pos=(-0.45, 1.72, -0.2))
    fofo(m, "Detalhe", TURQUESA, (4.3, 0.8, 1.5), (-0.45, 2.35, -0.35), k=4.5, n=2)
    fofo(m, "Detalhe", TURQUESA, (4.3, 2.0, 0.6), (-0.45, 3.55, 0.45), (8, 0, 0), k=4.5, n=2)

    # as rodas, com a faixa branca e a calota amarela, dentro do paralama gordo
    for label, zc in (("RodaF", -eixo), ("RodaT", eixo)):
        for s in (-1, 1):
            r = Sub(m, (s * 3.04, raio, zc), (0, 0, -s * 90), label=label)
            perfil = [(1.10, -0.42, PNEU), (raio, -0.20, PNEU), (raio, 0.16, PNEU), (1.12, 0.36, PNEU), (0.95, 0.40, WHITE), (0.70, 0.44, YELLOW), (0.30, 0.60, RED)]
            casca(r, label, [volta((0, y, 0), 13, q, q) for q, y, _ in perfil], lambda i, k: perfil[i][2], centros=[(0, -0.2, 0)] * len(perfil))
            casca(r, label, [volta((0, 0.60, 0), 13, 0.30, 0.30)], lambda i, k: RED, centros=[(0, -0.2, 0)], pontas=(None, (0, 0.76, 0)))

            def arco(ang, longe, fora):
                y, z = max(raio + longe * math.sin(math.radians(ang)), 1.12), zc + longe * math.cos(math.radians(ang))
                return (s * (lata.lado(y, z) + fora), y, z)
            casca(m, "Escuro", [[arco(-8 + 196 * q / 8, 1.56, 0.03) for q in range(9)]], lambda i, k: INK, fecha=False, centros=[(0, raio, zc)], pontas=(None, arco(0, 0.0, 0.03)))
            m.tube("Corpo", LARANJA, [arco(-8 + 196 * q / 9, 1.60, 0.06) for q in range(10)], 0.21, segments=4, cap_rings=0)

    # a cara: a máscara na testa do para-choque, os faróis de olho, o nariz, o sorriso cromado e os dentões
    lata.remendo(m, "Escuro", INK, 1.94, 3.24, 58, fora=0.12, n=14, linhas=2, meio=0.62)
    for s in (-1, 1):
        x, y = s * 1.62, 2.60
        inclina = math.degrees(math.atan2(lata.ponta(y, 1.9) - lata.ponta(y, 1.3), 0.6))
        o = Sub(m, (x, y, lata.ponta(y, x) - 0.05), (0, -s * inclina, 0))
        o.torus("Cromo", CROMO, 0.66, 0.11, rot=(90, 0, 0), segments=13, tube_segments=4)
        olho(o, "Farol", (0, 0, 0.02), 0.62, olha=(-s * 0.10, -0.14), palpebra=(0.27, -s * 9), tampa=LARANJA, alto=1.0, seg=12)
    fofo(m, "Corpo", LARANJA, (1.05, 0.86, 0.9), (0, 2.34, lata.ponta(2.34, 0) - 0.08), k=2.3, n=3)
    sorriso = [lata.faixa(1.5, 2 * q / 11 - 1, 46, True, 0.26) for q in range(12)]
    m.tube("Cromo", CROMO, [(x, 1.36 + 0.46 * (2 * q / 11 - 1) ** 2, z) for q, (x, _, z) in enumerate(sorriso)], 0.25, segments=6, cap_rings=2)
    for s in (-1, 1):
        fofo(m, "Claro", WHITE, (0.5, 0.62, 0.26), (s * 0.27, 0.98, lata.ponta(1.5, 0) - 0.22), (4, 0, 0), k=4.0, n=2)

    # a traseira: lanternas, para-choque, escadinha e escapamento
    for s in (-1, 1):
        x = s * 2.2
        m.dome("Cromo", CROMO, 0.5, 0.14, pos=(x, 2.55, lata.ponta(2.55, x, False) - 0.03), rot=(90, 0, 0), segments=12, rings=1)
        m.dome("Detalhe", RED, 0.38, 0.26, pos=(x, 2.55, lata.ponta(2.55, x, False) + 0.03), rot=(90, 0, 0), segments=12, rings=2)
    m.tube("Cromo", CROMO, [(x, 1.42, z) for x, _, z in (lata.faixa(1.5, 2 * q / 9 - 1, 46, False, 0.2) for q in range(10))], 0.22, segments=5, cap_rings=1)
    trilhos = [[(x, y, lata.ponta(y, x, False) + 0.22) for y in (1.9, 3.3, 4.9, 6.1)] + [(x, 6.95, 5.75), (x, 7.36, 4.9)] for x in (0.66, 1.48)]
    for t in trilhos:
        m.tube("Cromo", CROMO, t, 0.075, segments=4, cap_rings=0)
    for q, (a, b) in enumerate(zip(*[curva(t, 2) for t in trilhos])):
        if q in (1, 2, 3, 5, 7):
            m.tube("Cromo", CROMO, [a, b], 0.065, segments=4, cap_rings=0)
    m.tube("Ferro", FERRO, [(-1.9, 0.92, 6.0), (-1.9, 0.86, 7.2)], 0.17, segments=8, cap_rings=1)

    # o bagageiro e a mudança inteira em cima
    grade = lp.rounded_outline([(-2.28, -3.7), (2.28, -3.7), (2.28, 4.9), (-2.28, 4.9)], 0.7, 2)
    m.loop("Cromo", CROMO, [(x, 7.42, z) for x, z in grade], 0.1, normal=(0, 1, 0), segments=5)
    for x, z in ((-1, -2.6), (1, -2.6), (-1, 0.7), (1, 0.7), (-1, 3.9), (1, 3.9)):
        m.tube("Cromo", CROMO, [(x * 2.28, 7.42, z), (x * 2.2, 6.55, z)], 0.075, segments=4, cap_rings=0)
    for z in (-2.7, -0.7, 1.3, 3.4):
        m.box("Couro", COURO, (4.5, 0.1, 0.6), pos=(0, 7.1, z))
    mala = Sub(m, (-0.85, 7.72, -2.2), (0, 12, 0))
    fofo(mala, "Couro", COURO, (2.7, 1.16, 1.9), k=6, n=2)
    for x in (-0.75, 0.75):
        mala.box("Detalhe", YELLOW, (0.26, 1.2, 1.95), pos=(x, 0, 0))
    m.capsule("Detalhe", GREEN, 1.5, 0.56, pos=(1.35, 7.68, -2.0), rot=(90, 0, 0), segments=9, rings=1)  # a sacola de viagem
    m.cylinder("Detalhe", TURQUESA, 4.0, 0.66, pos=(0.05, 7.8, 0.1), axis="X", segments=11, bevel=0.12)  # o colchonete enrolado
    for x in (-1.1, 1.1):
        m.cylinder("Detalhe", YELLOW, 0.24, 0.71, pos=(x, 7.8, 0.1), axis="X", segments=11)
    caixa = Sub(m, (-0.75, 7.15, 2.5), (0, -8, 0))  # o engradado da Turbina do Zé
    caixa.box("Detalhe", YELLOW, (2.3, 0.85, 1.6), pos=(0, 0.43, 0), bevel=0.12)
    for x in (-0.7, 0.0, 0.7):
        for z in (-0.38, 0.38):
            casca(caixa, "Detalhe", [volta((x, y, z), 6, r, r) for y, r in ((0.8, 0.26), (1.04, 0.26), (1.26, 0.22))], lambda i, k: RED if i else GREEN, centros=[(x, 0.9, z)] * 3,
                  pontas=(None, (x, 1.3, z)))
    cone = Sub(m, (1.35, 7.2, 2.5), (0, 20, -10))
    casca(cone, "Corpo", [volta((0, y, 0), 10, r, r) for y, r in ((0.0, 0.56), (0.42, 0.42), (0.78, 0.29), (1.25, 0.12))], lambda i, k: ("Claro", WHITE) if i == 1 else LARANJA, centros=[(0, y, 0) for y in (0.0, 0.4, 0.8, 1.2)],
          pontas=(None, (0, 1.3, 0)))
    cone.box("Corpo", LARANJA, (1.3, 0.14, 1.3), pos=(0, 0.02, 0))

    # os tênis pendurados pelo cadarço, a ponta para baixo e as solas para fora: um par de cada lado e um atrás
    def pendura(label, preso, meio, cor, giro):
        eixo_ = Matrix.Rotation(math.radians(giro), 4, "Y")
        for lado, desce, cai in ((1, 0.0, -70), (-1, -0.34, -62)):
            p = Vector(meio) + eixo_ @ Vector((0, desce, lado * 0.16))
            t = Sub(m, tuple(p), (cai, giro + (0 if lado > 0 else 180), 0), label=label, scale=(1.14,) * 3)
            q = 8
            casca(t, label, [volta((0, yy, -0.14), q, 0.36 * f, 0.70 * f, k=2.5, giro=math.pi / q) for yy, f in ((-0.62, 0.96), (-0.42, 1.0))], lambda i, k: WHITE, centros=[(0, -0.5, -0.14)] * 2,
                  pontas=((0, -0.63, -0.14), None))
            corpo = [(-0.43, 0.345, 0.66, -0.14), (-0.24, 0.34, 0.56, -0.07), (0.02, 0.27, 0.32, 0.16)]
            casca(t, label, [volta((0, yy, zz), q, rx, rz, k=2.3, giro=math.pi / q) for yy, rx, rz, zz in corpo], lambda i, k: WHITE if i == 0 and k in (q - 2, q - 1, 0) else cor,
                  centros=[(0, yy - 0.2, zz) for yy, _, _, zz in corpo], pontas=(None, (0, -0.02, 0.16)))
            m.tube(label, WHITE, [preso, tuple((Vector(preso) + p) / 2 + eixo_ @ Vector((0.24, 0.1, 0))), tuple(p + eixo_ @ Vector((0.1, 0, 0)))], 0.055, segments=4, cap_rings=0)

    for label, s, z, cor in (("TenisD", 1, 4.75, BLUE), ("TenisE", -1, -0.9, RED)):
        pendura(label, (s * 2.28, 7.42, z), (s * (lata.lado(5.0, z) + 0.46), 5.35, z), cor, 0 if s > 0 else 180)
    pendura("TenisT", (-1.2, 7.42, 4.9), (-1.2, 5.35, lata.ponta(5.0, -1.2, False) + 0.46), GREEN, -90)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------------------------- o pombo fotógrafo
PENA, PENA_L, PENA_D, CABECA_P, PEITO = c(158, 166, 200), c(208, 214, 238), c(96, 104, 150), c(118, 126, 176), c(70, 196, 170)
ASA_P, ROXO, CAQUI, CAQUI_D, BICO, PATA = c(186, 194, 224), c(156, 120, 210), c(222, 180, 104), c(172, 128, 70), c(255, 200, 60), c(255, 124, 150)
# As juntas do pombo, como as da capivara. A Camera gira nos ombros, com as asas que a seguram: com o mesmo ângulo nas três ela sobe até o olho.
JUNTAS_POMBO = {
    "Corpo": (None, (0, 0.34, 0)), "Cabeca": ("Corpo", (0, 1.42, -0.08)), "AsaE": ("Corpo", (-0.56, 1.24, -0.02)), "AsaD": ("Corpo", (0.56, 1.24, -0.02)),
    "Camera": ("Corpo", (0, 1.24, -0.02)), "Flash": ("Camera", (0.46, 1.76, -1.16)),
}
POSES_POMBO = {
    "esperando": {"Cabeca": (0, 22, 4), "Corpo": (0, 6, 0)},
    "mirando": {"Corpo": (4, 0, 0), "Cabeca": (10, 0, 7), "Camera": (34, 0, 0), "AsaE": (34, 0, 0), "AsaD": (34, 0, 0)},
    "clique": {"Sobe": 0.1, "Corpo": (9, 0, 0), "Cabeca": (12, 0, 9), "Camera": (36, 0, 0), "AsaE": (36, 0, 0), "AsaD": (36, 0, 0)},
    "comemorando": {"Sobe": 0.35, "Corpo": (6, 0, 5), "Cabeca": (14, 0, -8), "AsaE": (0, 0, -96), "AsaD": (30, 0, 8), "Camera": (30, 0, 0)},
}


def pombo():
    """O pombo da praça que virou fotógrafo de jornal: gorducho, de máscara, chapéu com o cartão da imprensa, colete de mil bolsos e a câmera
    antiga de flash redondo, que ele segura com as duas asas."""
    m = model("PomboFotografo", 2700, view=(-0.55, 0.18, -1.4))
    for label, (_, ponto) in JUNTAS_POMBO.items():
        if label == "Corpo":
            m.separate(label)
        else:
            m.spin(label, ponto, (1, 0, 0))
    m.separate("Pe")
    n = 16
    perfil = [(0.28, 0.30, 0.30, 0.04), (0.40, 0.56, 0.60, 0.02), (0.66, 0.72, 0.78, -0.02), (0.96, 0.70, 0.74, -0.06), (1.20, 0.58, 0.60, -0.08), (1.38, 0.45, 0.47, -0.08), (1.54, 0.38, 0.40, -0.08)]

    def pele(i, k):
        return ROXO if i == 5 else PEITO if i == 4 else PENA_L if k in (n - 2, n - 1, 0, 1) else PENA
    casca(m, "Corpo", [volta((0, y, z), n, rx, rz) for y, rx, rz, z in perfil], pele, centros=[(0, y, z) for y, _, _, z in perfil], pontas=((0, 0.25, 0.04), None))
    # o colete aberto na frente, com os bolsos
    colete = [(0.54, 0.74, 0.79, -0.01), (0.68, 0.77, 0.83, -0.02), (0.96, 0.75, 0.79, -0.06), (1.22, 0.62, 0.64, -0.08)]
    casca(m, "Corpo", [volta((0, y, z), n, rx, rz) for y, rx, rz, z in colete], lambda i, k: None if k in (n - 1, 0) else CAQUI_D if i == 0 else CAQUI, centros=[(0, y, z) for y, _, _, z in colete])
    for s in (-1, 1):
        fofo(m, "Corpo", CAQUI_D, (0.34, 0.30, 0.13), (s * 0.53, 0.77, -0.60), (4, -s * 42, 0), k=5, n=2)
    # o rabo em leque
    rabo = Sub(m, (0, 0.42, 0.44), (-42, 0, 0))
    for q in (-2, -1, 0, 1, 2):
        pena = [(-0.08, 0.0), (-0.16, 0.55), (-0.14, 0.86), (0.0, 0.98), (0.14, 0.86), (0.16, 0.55), (0.08, 0.0)]
        Sub(rabo, (0, -0.045 * abs(q), 0), (0, 19 * q, 0)).slab("Corpo", PENA_D if q % 2 == 0 else CABECA_P, pena[::-1], 0.1, plane="XZ")
    # a alça da câmera em volta do pescoço
    for s in (-1, 1):
        m.tube("Corpo", RED, curva([(s * 0.40, 1.24, -0.84), (s * 0.50, 1.40, -0.40), (s * 0.40, 1.56, 0.12), (0, 1.56, 0.34)], 2), 0.05, segments=4, cap_rings=0)

    # a cabeça redonda, a máscara com o nó, os olhos de quem está enquadrando e o bico
    m.sphere("Cabeca", CABECA_P, 0.53, pos=(0, 1.90, -0.12), scale=(1.0, 0.96, 0.98), segments=14, rings=8)
    casca(m, "Cabeca", [volta((0, y, -0.12), n, r, r * 0.98) for y, r in ((1.75, 0.515), (1.80, 0.55), (2.02, 0.55), (2.10, 0.51))], lambda i, k: INK, centros=[(0, 1.92, -0.12)] * 4)
    for s, palpebra in ((-1, (0.33, 8)), (1, (0.14, -12))):
        olho(m, "Cabeca", (s * 0.215, 1.95, -0.575), 0.215, olha=(-s * 0.08, -0.12), rot=(0, -s * 15, 0), palpebra=palpebra, tampa=CABECA_P, seg=10)
        m.sphere("Cabeca", INK, 0.17, pos=(s * 0.15, 1.80, 0.46), rot=(20, 0, s * 26), scale=(0.62, 1.25, 0.4), segments=6, rings=4)
    m.tube("Cabeca", BICO, [(0, 1.78, -0.58), (0, 1.74, -0.80), (0, 1.63, -0.95)], [0.13, 0.095, 0.035], segments=8, cap_rings=1)
    m.sphere("Cabeca", WHITE, 0.09, pos=(0, 1.845, -0.66), scale=(1.35, 0.7, 0.8), segments=7, rings=4)
    # o chapéu de repórter, meio de lado, com o cartão na fita
    h = Sub(m, (0.02, 2.24, -0.10), (7, 0, -9), label="Cabeca")
    aba = [(-0.02, 0.42), (-0.07, 0.80), (-0.01, 0.83), (0.06, 0.45)]
    casca(h, "Cabeca", [[(x, yy + 0.06 * (abs(x) / 0.8) ** 2, z) for x, yy, z in volta((0, y, 0), n, r, r * 1.04)] for y, r in aba],
          lambda i, k: CAQUI_D if i == 0 else CAQUI, centros=[(0, 0.0, 0), (0, 0.02, 0), (0, -0.05, 0), (0, -0.3, 0)])
    copa = [(0.03, 0.46, 0.48), (0.17, 0.455, 0.475), (0.36, 0.42, 0.44), (0.46, 0.32, 0.35)]
    casca(h, "Cabeca", [volta((0, y, 0), n, rx, rz) for y, rx, rz in copa], lambda i, k: RED if i == 0 else CAQUI, centros=[(0, 0.1, 0)] * 4, pontas=(None, (0, 0.40, 0)))
    cartao = Sub(h, (-0.29, 0.22, -0.43), (-6, 32, 10))
    cartao.box("Cabeca", WHITE, (0.34, 0.26, 0.04))
    cartao.box("Cabeca", INK, (0.24, 0.06, 0.02), pos=(0, 0.04, -0.025))

    # as asas gordas seguram a câmera com as pontas das penas
    for s, label in ((-1, "AsaE"), (1, "AsaD")):
        linha, rs = curva([(s * 0.54, 1.26, 0.06), (s * 0.88, 1.06, -0.20), (s * 0.84, 1.06, -0.62), (s * 0.56, 1.18, -0.92)], 2, [0.24, 0.29, 0.25, 0.14])
        m.tube(label, ASA_P, linha, rs, segments=8, cap_rings=1)
        for k in range(3):
            m.capsule(label, WING_D, 0.26, 0.075, pos=(s * 0.47, 1.30 - 0.13 * k, -1.03), rot=(0, 0, 90), segments=6, rings=1)
        pontas = [(-0.10, 0.18), (0.46, 0.06), (0.62, -0.08), (0.44, -0.16), (0.50, -0.32), (0.32, -0.35), (0.30, -0.50), (0.10, -0.46), (-0.18, -0.12)]
        m.slab(label, WING_D, pontas if s < 0 else pontas[::-1], 0.12, pos=(s * 0.93, 1.0, -0.12), rot=(0, 0, s * 10), plane="ZY")

    # a câmera de jornal antiga, com o flash de prato
    k0 = Sub(m, (0, 1.24, -1.02), label="Camera")
    fofo(k0, "Camera", c(92, 60, 48), (0.80, 0.60, 0.36), k=6, n=2)
    k0.box("Camera", CROMO, (0.72, 0.12, 0.30), pos=(0, 0.32, 0))
    k0.box("Camera", INK, (0.22, 0.17, 0.26), pos=(-0.14, 0.45, 0.0))
    k0.cylinder("Camera", RED, 0.10, 0.065, pos=(0.20, 0.42, 0), segments=7)
    lente = Sub(k0, (0, -0.02, 0), (-90, 0, 0))
    anel = [(0.14, 0.28, CROMO), (0.25, 0.28, INK), (0.26, 0.21, INK), (0.44, 0.21, CROMO), (0.55, 0.245, CROMO), (0.56, 0.17, VIDRO)]
    casca(lente, "Camera", [volta((0, y, 0), 12, r, r) for y, r, _ in anel], lambda i, k: anel[i][2], centros=[(0, y - 0.2, 0) for y, _, _ in anel], pontas=(None, None))
    lente.dome("Camera", VIDRO, 0.175, 0.07, pos=(0, 0.555, 0), segments=12, rings=1)
    k0.cylinder("Camera", c(142, 154, 188), 0.72, 0.06, pos=(0.46, 0.14, 0.02), segments=6)
    prato = Sub(k0, (0.46, 0.52, -0.02), (-90, 0, 0))
    casca(prato, "Camera", [volta((0, y, 0), 12, r, r) for y, r in ((-0.06, 0.10), (0.12, 0.33))], lambda i, k: c(142, 154, 188), centros=[(0, 0.1, 0)] * 2, pontas=((0, -0.08, 0), None))
    casca(prato, "Camera", [volta((0, 0.12, 0), 12, 0.33, 0.33)], lambda i, k: CROMO, centros=[(0, -1, 0)], pontas=(None, (0, 0.0, 0)))
    m.sphere("Flash", c(255, 250, 214), 0.135, pos=JUNTAS_POMBO["Flash"][1], segments=8, rings=5, material="Neon")

    # os pés cor-de-rosa
    for s in (-1, 1):
        m.tube("Pe", PATA, [(s * 0.25, 0.42, 0.04), (s * 0.26, 0.09, 0.02)], 0.065, segments=6, cap_rings=1)
        for giro, comp in ((-26, 0.34), (0, 0.38), (26, 0.34), (180, 0.22)):
            a = math.radians(giro)
            m.tube("Pe", PATA, [(s * 0.26, 0.075, 0.02), (s * 0.26 + comp * math.sin(a), 0.06, 0.02 - comp * math.cos(a))], [0.075, 0.06], segments=5, cap_rings=1)
    m.pivot()
    return m


def build():
    return [portico_largada(), portico_chegada(), portico_murcho(), portico_murcho_chegada(), podio(), cronometro(), capivara(), fita(), medalha_ouro(), medalha_prata(),
            medalha_bronze(), garrafinha(), tenis_ouro(), perua(), pombo()]


if __name__ == "__main__":
    lp.run(build)
