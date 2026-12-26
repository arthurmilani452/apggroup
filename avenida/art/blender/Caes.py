"""Os cachorros de guarda da casa (Guardas da casa): cinco bichos, um por nível, cada um um personagem. A origem é o chão, no meio das quatro patas; o
focinho para -Z. E é a esquerda DELE (-X), D a direita (+X). Desenhados em pé, parados, olhando reto; todo rótulo gira em volta do seu pivô (JUNTAS).

  CaoCaramelo     nível 1, o vira-lata caramelo: uma orelha em pé, a outra dobrada, peito e patas brancos, lenço vermelho com um osso pendurado
  PanoCalca       um pedaço de samba-canção de corações: a origem é onde os dentes seguram; pendura para -Y
  OssoCao         o osso, deitado em X, a origem no meio
  CaixaPet        a caixa de papelão em que o cachorro chega: a origem no chão, no meio; TampaE e TampaD abrem girando em Z

  rótulo                 o que é                                              como mexe (graus; o sinal que o jogo usa)
  Corpo                  tronco, pescoço, coleira e roupa                     sobe, desce, inclina
  Cabeca                 cabeça, focinho, nariz, olhos ABERTOS                X positivo olha para cima; Y positivo olha para a esquerda dele
  Boca                   queixo com a língua, desenhado fechado               abre em X NEGATIVO (até BOCA_ABRE)
  OlhoE, OlhoD           as pálpebras, desenhadas FECHADAS                    abrem em X POSITIVO (OLHO_ABRE)
  OrelhaE, OrelhaD       as orelhas, pivô na raiz                             levantam pelo eixo e pelo sinal que estão na tabela ORELHA
  Rabo                   pivô na raiz                                         abana em Y; sobe em X negativo
  PataFE .. PataTD       pivô no ombro e no quadril                           X positivo leva a pata para a frente
  Solto                  o que balança quando ele corre                       pivô onde prende

O olho é um pedaço raso de uma bola grande que mora dentro da cabeça, e a pálpebra é outro pedaço da mesma bola, um dedo para fora: girando em volta do
meio da bola ela some por baixo da testa e o olho fica redondo inteiro.

Rodar: python3 avenida/art/blender/build_all.py Caes"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import Corrida  # noqa: E402
from Bichinhos import aim, axes  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, shape_pano, voltas  # noqa: E402

VIEW = (-0.75, 0.42, -1.4)
OLHO_ABRE, BOCA_ABRE = 64, -32

TINTA, BRANCO, BOCA, LINGUA, LINGUA2 = C("2A2233"), C("FFF8EC"), C("7A1F33"), C("FF7F92"), C("E0566F")
OURO, VERMELHO, PRETO = C("FFC634"), C("E5383B"), C("1C1B26")

JUNTAS = {}  # modelo -> {rótulo: (ponto, eixo)}: o desenho preenche; o models.json grava igual (spin_axes)
ORELHA = {}  # modelo -> {rótulo: (eixo, graus)}: como cada orelha levanta
PONTOS = {}  # modelo -> {"boca": onde os dentes seguram o pano, "ombro": a altura do ombro}


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


class Cao(Peca):
    """Um bicho com juntas: junta() marca o pivô (que vai para o models.json) antes de desenhar a peça."""

    def __init__(self, nome, limite, view=VIEW):
        super().__init__(nome, limite, view=view)
        JUNTAS[nome], ORELHA[nome], PONTOS[nome] = {}, {}, {}

    def junta(self, rotulo, ponto, eixo=(1, 0, 0)):
        self.spin(rotulo, ponto, eixo)
        JUNTAS[self.name][rotulo] = (tuple(round(float(c), 4) for c in ponto), tuple(eixo))

    def orelha(self, rotulo, ponto, eixo, graus):
        self.junta(rotulo, ponto, eixo)
        ORELHA[self.name][rotulo] = ("XYZ"[[abs(a) for a in eixo].index(1)], graus)


def pot(v, e):
    return math.copysign(abs(v) ** (2 / e), v)


def deitada(y, a, f, b, z=0.0, x=0.0, n=16, e=2.0):
    """Uma volta deitada na altura y: meia largura a, f para a frente e b para trás. O ponto 0 é o da frente (-Z), e daí para +X."""
    out = []
    for i in range(n):
        s, c = math.sin(2 * math.pi * i / n), math.cos(2 * math.pi * i / n)
        out.append((x + a * pot(s, e), y, z - (f if c > 0 else b) * pot(c, e)))
    return out


def em_pe(y, z, a, cima, baixo, sobe=0.0, x=0.0, n=14, e=2.0, eb=None):
    """Uma volta atravessada no corpo, que vai para a frente subindo `sobe` graus: meia largura a, `cima` para o lado das costas e `baixo` para o da
    barriga (eb: a barriga mais quadrada). O ponto 0 é o meio da barriga, e daí para +X."""
    t = math.radians(sobe)
    out = []
    for i in range(n):
        s, c = math.sin(2 * math.pi * i / n), -math.cos(2 * math.pi * i / n)
        q = e if c > 0 else (eb or e)
        v = (cima if c > 0 else baixo) * pot(c, q)
        out.append((x + a * pot(s, q), y + math.cos(t) * v, z + math.sin(t) * v))
    return out


def pele(q, label, aneis, cor, pontas=(None, None), material="", fecha=True, centros=None):
    """A Corrida.casca no quadro do Q: a pele que passa pelas voltas, com a cor de cada quadradinho em cor(i, k) (ou uma cor só)."""
    if isinstance(q, Q):
        sub = Corrida.Sub(q.m, label=q.label)
        sub.at = q.at
    else:
        sub = q
    Corrida.casca(sub, label, aneis, cor if callable(cor) else (lambda i, k: cor), fecha=fecha, pontas=pontas, material=material, centros=centros)


def casco(m, *rotulos, cores=None):
    """A superfície já desenhada desses rótulos, para assentar outra coisa em cima (olho, pano, coleira)."""
    pts, faces = [], []
    for g in m.groups.values():
        if g["label"] in rotulos and (cores is None or tuple(g["color"]) in [tuple(c) for c in cores]):
            base = len(pts)
            g["bm"].verts.index_update()
            pts += [v.co.copy() for v in g["bm"].verts]
            faces += [[base + v.index for v in f.verts] for f in g["bm"].faces]
    return BVHTree.FromPolygons(pts, faces)


def frente(tree, x, y, fora=0.0, longe=-9.0):
    """O ponto da superfície visto da frente em (x, y), `fora` para fora dela (na direção da normal). Fora da silhueta, o ponto dela mais perto."""
    p, n, _, _ = tree.ray_cast(Vector((x, y, longe)), Vector((0, 0, 1)))
    if p is None:
        p, n, _, _ = tree.find_nearest(Vector((x, y, -0.8)))
        return tuple(p + n * fora)
    if n.z > 0:
        n = -n
    return tuple(p + n * fora)


def calota(q, label, cor, c, h, eixo, ang, fora=0.0, seg=12, voltas_=2, saia=0.0, oval=(1.0, 1.0), giro=0.0, material=""):
    """Um pedaço redondo da casca do elipsoide (centro c, meios-eixos h) em volta da direção `eixo` (no espaço da bola de raio 1), até `ang` graus.
    saia: a beirada entra esse tanto. oval: mais largo ou mais alto."""
    ax, n, dn = axes(eixo)
    up = -dn

    def ponto(t, i, f):
        a = 2 * math.pi * i / seg + giro
        u, v = oval[0] * math.cos(a), oval[1] * math.sin(a)
        k = math.hypot(u, v)
        th = math.radians(ang * t * k)
        d = n * math.cos(th) + (ax * (u / k) + up * (v / k)) * math.sin(th)
        nn = Vector((d.x / h[0], d.y / h[1], d.z / h[2])).normalized()
        return tuple(Vector((c[0] + h[0] * d.x, c[1] + h[1] * d.y, c[2] + h[2] * d.z)) + nn * f)
    aneis = [[ponto((j + 1) / voltas_, i, fora) for i in range(seg)] for j in range(voltas_)]
    if saia:
        aneis.append([ponto(1.0 + 0.02, i, fora - saia) for i in range(seg)])
    meio = Vector((c[0] + h[0] * n.x, c[1] + h[1] * n.y, c[2] + h[2] * n.z)) + Vector((n.x / h[0], n.y / h[1], n.z / h[2])).normalized() * fora
    pele(q, label, aneis, cor, pontas=(tuple(meio), None), material=material, centros=[c] * len(aneis))


def na_bola(c, h, x, y, fora=0.0):
    """O ponto da casca do elipsoide de revolução (em volta de X) no lado `x` (graus) e na altura `y` (graus)."""
    lo, la = math.radians(x), math.radians(y)
    d = Vector((math.sin(lo), math.cos(lo) * math.sin(la), -math.cos(lo) * math.cos(la)))
    n = Vector((d.x / h[0], d.y / h[1], d.z / h[2])).normalized()
    return tuple(Vector((c[0] + h[0] * d.x, c[1] + h[1] * d.y, c[2] + h[2] * d.z)) + n * fora)


def olho(q, m, label, cabeca, tree, x, y, w, alto, palpebra, iris, ang=34, fora=0.02, olhar=(0.0, 0.0), menina=0.64, pupila=0.62, cilio=TINTA, linha=(-22, -12), seg=14, leve=False,
         branco=BRANCO, brilho=((-0.36, 0.42, 0.34), (0.34, -0.36, 0.17))):
    """Um olho no ponto (x, y) da cara, de meia largura w e meia altura alto: a bola, a íris, a pupila e os dois brilhos (rótulo `cabeca`) e a pálpebra
    fechada (`label`), com o pivô no meio da bola. `linha`: onde a linha do sono passa (graus, no canto e no meio): em arco, um sorriso de olho fechado."""
    r, hx = alto / math.sin(math.radians(ang)), w / math.sin(math.radians(ang))
    h = (hx, r, r)
    rim = [frente(tree, x + w * 0.9 * math.cos(a), y + alto * 0.9 * math.sin(a)) for a in (math.pi * i / 4 for i in range(8))]
    rim = [Vector(p) for p in rim if p]
    meio = sum(rim, Vector()) / len(rim)
    fx = sum((p.z - meio.z) * (p.x - meio.x) for p in rim) / sum((p.x - meio.x) ** 2 for p in rim)
    fy = sum((p.z - meio.z) * (p.y - meio.y) for p in rim) / sum((p.y - meio.y) ** 2 for p in rim)
    n = Vector((fx, fy, -1)).normalized()
    d = Vector((h[0] * n.x, h[1] * n.y, h[2] * n.z)).normalized()
    flecha = min(h) * (1 - math.cos(math.radians(ang * 0.9)))
    topo = Vector((x, y, meio.z)) + n * (flecha + fora)
    c = tuple(topo - Vector((h[0] * d.x, h[1] * d.y, h[2] * d.z)))
    calota(q, cabeca, branco, c, h, d, ang, 0.0, seg=seg, voltas_=2, saia=0.09)
    up = Vector((0, 1, 0))
    lado = up.cross(-d).normalized()
    alvo = (d + lado * math.sin(math.radians(olhar[0])) + up * math.sin(math.radians(olhar[1]))).normalized()
    calota(q, cabeca, iris, c, h, alvo, ang * menina, 0.012, seg=12, voltas_=1)
    calota(q, cabeca, TINTA, c, h, alvo, ang * menina * pupila, 0.02, seg=10, voltas_=1)
    for u, v, rr in brilho:
        t = (alvo + lado * -math.sin(math.radians(ang * menina)) * u + up * math.sin(math.radians(ang * menina)) * v).normalized()
        calota(q, cabeca, BRANCO, c, h, t, ang * menina * rr, 0.03, seg=6, voltas_=1)
    m.junta(label, c, (1, 0, 0))
    calota(q, label, palpebra, c, h, d, ang + 4.5, 0.045, seg=seg, voltas_=2, saia=0.08)
    lon, lat = math.degrees(math.asin(d.x)), math.degrees(math.atan2(d.y, -d.z))
    k = ang * 0.72
    passos = (-1, -0.55, 0, 0.55, 1) if leve else (-1, -0.7, -0.35, 0, 0.35, 0.7, 1)
    pts = [na_bola(c, h, lon + t * k, lat + linha[1] + (linha[0] - linha[1]) * t * t, 0.042) for t in passos]
    g = max(w, alto) * 0.105
    q.tube(label, cilio, pts, [g * (0.45 + 0.55 * (1 - t * t)) for t in passos], segments=4, cap_rings=1)
    return c, h, d


def sobrancelha(q, tree, cor, pts, grossa, fora=0.05, label="Cabeca", seg=6):
    """A sobrancelha gorda, assentada na testa: pontos (x, y) da cara."""
    linha, rs = curve([frente(tree, x, y, fora) for x, y in pts], [grossa * f for f in (0.6, 1.0, 0.55)], 2)
    q.tube(label, cor, linha, rs, segments=seg, cap_rings=1)


def folha(q, label, pts, larg, gross, lado, cor, dentro=None, n=8, faixa=None, e=2.0):
    """Uma peça chata e fofa que segue uma linha (orelha, capa, ponta de faixa): em cada ponto, meia largura e meia grossura; `lado` é a direção da
    largura. `dentro`: a cor do lado que olha para a frente. A ponta fecha redonda."""
    ps = [Vector(p) for p in pts]
    aneis = []
    for i, p in enumerate(ps):
        t = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
        l0 = Vector(lado[i] if isinstance(lado, list) else lado)
        l0 = (l0 - t * l0.dot(t)).normalized()
        f = t.cross(l0)
        if i == 0:
            sinal = -1 if f.z > 0 else 1
        f = f * sinal
        volta = []
        for j in range(n):
            a = 2 * math.pi * j / n
            volta.append(tuple(p + l0 * larg[i] * pot(math.sin(a), e) + f * gross[i] * pot(math.cos(a), e)))
        aneis.append(volta)
    t = (ps[-1] - ps[-2]).normalized()
    pele(q, label, aneis, lambda i, k: dentro if dentro and k in (0, n - 1) and (faixa is None or faixa[0] <= i < faixa[1]) else cor,
         pontas=(None, tuple(ps[-1] + t * min(larg[-1], gross[-1] * 1.6))))


def osso(q, label, cor, comp, r, bola, seg=6, rings=4, eixo="X"):
    """O osso de desenho: o cano e as duas bolas em cada ponta."""
    q.cylinder(label, cor, comp - 2 * bola, r, axis=eixo, segments=seg)
    for s in (-1, 1):
        for t in (-1, 1):
            u, v = s * (comp / 2 - bola), t * bola * 0.72
            q.sphere(label, cor, bola, pos=(u, v, 0) if eixo == "X" else (v, u, 0), segments=seg, rings=rings)


def pata(q, m, label, x, z, perfil, cor, meia=0, meia_cor=BRANCO, n=10, dedos=None, dx=0.0, dz=0.0):
    """Uma pata: voltas deitadas [(y, a, f, b)] da sola para cima (a última some dentro do corpo). As `meia` primeiras faixas são da cor da meia.
    dedos: a cor dos dois riscos dos dedos. dx, dz: quanto o alto da perna anda para o lado e para a frente."""
    topo = perfil[-1][0]
    aneis = [deitada(y, a, f, b, z=z + dz * (y / topo), x=x + dx * (y / topo), n=n) for y, a, f, b in perfil]
    y0 = perfil[0][0]
    pele(q, label, aneis, lambda i, k: meia_cor if i < meia else cor, pontas=((x, y0, z), (x + dx, topo + perfil[-1][1] * 0.35, z + dz)))
    if dedos:
        y, a, f, _ = perfil[1]
        for s in (-1, 1):
            u = s * a * 0.36
            zz = z - f * math.sqrt(1 - 0.36 ** 2)
            q.tube(label, dedos, [(x + u, y * 0.6, zz - 0.004), (x + u, y * 1.9, zz + 0.012), (x + u * 0.9, perfil[2][0] * 1.12, z - perfil[2][2] * 0.86)], [0.014, 0.02, 0.012], segments=4, cap_rings=1)


# --------------------------------------------------------------------------------------------------------------------------- a cabeça


def boca_fechada(q, m, label, cabeca, dobradica, y, zs, larg, fundo, cor, lingua=True, inclina=0.0, n=12, dente=None, base=None):
    """O queixo (rótulo `label`): um barquinho de tampa chata e escura, com a língua deitada em cima. zs: de trás (dentro da cabeça) até a frente."""
    m.junta(label, dobradica, (1, 0, 0))
    aneis = []
    for i, z in enumerate(zs):
        yy = y + (zs[-1] - z) * -math.tan(math.radians(inclina))
        aneis.append(em_pe(yy, z, larg[i], 0.02, fundo[i], n=n, e=5.0))
    meio = n // 2
    a = aneis[-1]
    ponta = (0, y - fundo[-1] * 0.45, zs[-1] - larg[-1] * 0.42)
    pele(q, label, aneis, lambda i, k: BOCA if meio - 2 <= k <= meio + 1 else cor, pontas=(None, ponta))
    if lingua:
        z0, z1 = zs[1] - 0.02, zs[-1] + 0.03
        w = larg[-2] * 0.66
        q.sphere(label, LINGUA, 1.0, pos=(0, y + 0.02, (z0 + z1) / 2), scale=(w, 0.075, abs(z1 - z0) / 2), segments=8, rings=5)


# ------------------------------------------------------------------------------------------------------------------------- 1. o Caramelo

PELO, PELO2, PELO3 = C("E8983F"), C("BE6A1C"), C("FFD9A0")


def pano_no_corpo(q, label, cor, tree, linhas, fora=0.05, grossura=0.05, material=""):
    """Um pano assentado no peito, visto da frente: linhas [(y, [x, ...])] de cima para baixo."""
    grade = [[frente(tree, x, y, fora) for x in xs] for y, xs in linhas]
    q.aberta(label, cor, shape_pano, frente=grade, grossura=grossura, material=material)


def caramelo():
    """O vira-lata que é dono da rua: gordo de pão, uma orelha para cada lado, uma sobrancelha de cada altura e o rabo que não para."""
    nome = "CaoCaramelo"
    m = Cao(nome, 2600)
    q = Q(m)
    m.junta("Corpo", (0, 0.8, 0.0))
    # o corpo: do bumbum ao pescoço, com o babador branco no peito
    corpo = [em_pe(1.0, 0.92, 0.21, 0.21, 0.2), em_pe(0.99, 0.77, 0.43, 0.37, 0.38), em_pe(0.96, 0.46, 0.57, 0.45, 0.48), em_pe(0.94, 0.0, 0.6, 0.44, 0.52),
             em_pe(0.98, -0.36, 0.585, 0.48, 0.53, 10), em_pe(1.08, -0.58, 0.52, 0.44, 0.48, 34), em_pe(1.27, -0.66, 0.42, 0.36, 0.38, 62), em_pe(1.46, -0.7, 0.34, 0.3, 0.3, 80)]
    pele(q, "Corpo", corpo, lambda i, k: BRANCO if (k in (0, 13) and i >= 3) or (k in (1, 12) and i >= 4) else PELO, pontas=((0, 1.0, 0.98), None))
    peito = casco(m, "Corpo")
    # o lenço vermelho: a volta no pescoço, o bico no peito e o nó atrás
    fita = [em_pe(1.05, -0.51, 0.5, 0.43, 0.46, 34), em_pe(1.06, -0.58, 0.57, 0.5, 0.54, 36), em_pe(1.19, -0.66, 0.5, 0.43, 0.47, 48)]
    pele(q, "Corpo", fita, VERMELHO)
    pano_no_corpo(q, "Corpo", VERMELHO, peito, [(1.02, (-0.36, -0.13, 0.13, 0.36)), (0.86, (-0.29, -0.1, 0.1, 0.29)), (0.66, (-0.15, -0.05, 0.05, 0.15)), (0.52, (-0.03, -0.01, 0.01, 0.03))], fora=0.075, grossura=0.09)
    for s in (-1, 1):
        q.sphere("Corpo", VERMELHO, 1.0, pos=(s * 0.12, 1.5, -0.12), rot=(-30, s * 20, s * -28), scale=(0.08, 0.05, 0.18), segments=5, rings=3)
    # o osso pendurado, na argola de ouro
    m.junta("Solto", (0, 0.95, -1.05))
    g = Q(q, (0, 0.78, -1.055), (-14, 0, -7), label="Solto")
    osso(g, "Solto", BRANCO, 0.52, 0.062, 0.092, seg=5, rings=4)
    g.torus("Solto", OURO, 0.075, 0.026, pos=(0, 0.11, 0.0), rot=(90, 0, 0), segments=7, tube_segments=3, material="Metal")

    # as patas de meia branca
    fp = [(0.0, 0.2, 0.28, 0.17), (0.08, 0.245, 0.33, 0.2), (0.2, 0.225, 0.27, 0.2), (0.37, 0.18, 0.18, 0.18), (0.62, 0.215, 0.21, 0.23), (0.88, 0.2, 0.2, 0.22)]
    tp = [(0.0, 0.2, 0.28, 0.17), (0.08, 0.245, 0.33, 0.2), (0.2, 0.225, 0.26, 0.2), (0.35, 0.19, 0.19, 0.19), (0.6, 0.27, 0.27, 0.3), (0.88, 0.25, 0.25, 0.27)]
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("PataF" + lado, (s * 0.35, 0.84, -0.42))
        pata(q, m, "PataF" + lado, s * 0.37, -0.55, fp, PELO, meia=3, dedos=PELO3, dx=-s * 0.03, dz=0.13)
        m.junta("PataT" + lado, (s * 0.37, 0.82, 0.5))
        pata(q, m, "PataT" + lado, s * 0.4, 0.55, tp, PELO, meia=3, dx=-s * 0.04, dz=-0.05)
    # o rabo de foice, de ponta branca
    m.junta("Rabo", (0, 1.16, 0.74), (0, 1, 0))
    linha, rs = curve([(0, 1.08, 0.66), (0, 1.24, 0.98), (0, 1.54, 1.25), (0, 1.9, 1.29), (0, 2.13, 1.1)], [0.13, 0.155, 0.165, 0.15, 0.08], 2)
    fim = Vector(linha[-1]) + (Vector(linha[-1]) - Vector(linha[-2])).normalized() * 0.07
    pele(q, "Rabo", voltas(linha, rs, 7), lambda i, k: BRANCO if i >= 6 else PELO, pontas=(None, tuple(fim)))

    # ---- a cabeça: uma pera, mais larga na bochecha
    m.junta("Cabeca", (0, 1.34, -0.6))
    h, cz = q, -0.72
    cranio = [(1.26, 0.48, 0.4, 0.38), (1.46, 0.73, 0.56, 0.54), (1.64, 0.78, 0.6, 0.58), (1.84, 0.75, 0.59, 0.58), (2.04, 0.665, 0.55, 0.53), (2.21, 0.51, 0.44, 0.42), (2.33, 0.27, 0.24, 0.23)]
    pele(h, "Cabeca", [deitada(y, a, f, b, z=cz) for y, a, f, b in cranio], PELO, pontas=((0, 1.18, cz), (0, 2.37, cz)))
    cara = casco(m, "Cabeca")
    # o focinho claro: a parte de cima, com o céu da boca escuro por baixo, e o risco que desce do nariz
    fy = 1.45
    focinho = [em_pe(fy, z, a, cima, 0.105, n=14, eb=4.5) for z, a, cima in ((-1.0, 0.46, 0.27), (-1.2, 0.475, 0.28), (-1.39, 0.45, 0.255), (-1.54, 0.37, 0.205), (-1.63, 0.23, 0.13))]
    pele(h, "Cabeca", focinho, lambda i, k: BOCA if k in (0, 1, 12, 13) and i < 3 else PELO3, pontas=(None, (0, fy + 0.0, -1.68)))
    h.sphere("Cabeca", TINTA, 1.0, pos=(0, 1.635, -1.6), rot=(-14, 0, 0), scale=(0.185, 0.135, 0.125), segments=9, rings=5)
    h.dome("Cabeca", BRANCO, 0.05, 0.018, pos=(-0.06, 1.728, -1.675), rot=aim((-0.3, 0.75, -0.7)), scale=(1.5, 1, 0.8), segments=6, rings=1)
    # o canto da boca que sobe na bochecha: ele está sempre rindo um pouco
    for s in (-1, 1):
        h.tube("Cabeca", TINTA, [(s * 0.435, 1.352, -1.24), (s * 0.5, 1.37, -1.17), (s * 0.565, 1.47, -1.125)], [0.014, 0.026, 0.014], segments=4, cap_rings=1)
    # a garganta escura, que só aparece de boca aberta
    h.sphere("Cabeca", BOCA, 1.0, pos=(0, 1.34, -1.18), scale=(0.3, 0.1, 0.14), segments=5, rings=4)
    boca_fechada(h, m, "Boca", "Cabeca", (0, 1.35, -1.1), 1.327, (-1.0, -1.18, -1.36, -1.5, -1.58), (0.36, 0.38, 0.36, 0.28, 0.16), (0.16, 0.175, 0.16, 0.13, 0.085), PELO3)
    # os olhos: redondos, castanhos, pidões; uma sobrancelha em cada altura
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        olho(h, m, label, "Cabeca", cara, s * 0.315, 1.87, 0.205, 0.245, PELO, C("6B3513"), olhar=(-s * 4, 1), leve=True)
    sobrancelha(h, cara, PELO2, [(-0.13, 2.13), (-0.32, 2.215), (-0.54, 2.14)], 0.07, seg=5)
    sobrancelha(h, cara, PELO2, [(0.12, 2.1), (0.33, 2.155), (0.55, 2.1)], 0.07, seg=5)
    # as orelhas: a esquerda em pé, a direita dobrada na ponta
    m.orelha("OrelhaE", (-0.42, 2.06, cz + 0.02), (0, 0, 1), 16)
    folha(h, "OrelhaE", [(-0.39, 1.96, cz), (-0.45, 2.18, cz), (-0.5, 2.42, cz - 0.02), (-0.53, 2.58, cz - 0.03), (-0.54, 2.66, cz - 0.03)], [0.24, 0.27, 0.225, 0.14, 0.06], [0.1, 0.1, 0.085, 0.065, 0.035], (1, 0.1, 0.2), PELO2, PELO3, faixa=(1, 3))
    m.orelha("OrelhaD", (0.42, 2.06, cz + 0.02), (1, 0, 0), 30)
    folha(h, "OrelhaD", [(0.4, 1.96, cz), (0.46, 2.18, cz), (0.52, 2.33, cz - 0.05), (0.57, 2.36, cz - 0.19), (0.6, 2.24, cz - 0.33), (0.61, 2.07, cz - 0.38)], [0.23, 0.26, 0.265, 0.255, 0.2, 0.09], [0.1, 0.085, 0.08, 0.075, 0.07, 0.04], (1, 0.1, 0.15), PELO2, PELO3, faixa=(0, 2))

    PONTOS[nome] = {"boca": (0, 1.34, -1.6), "ombro": 1.4}
    return m


def build():
    return [caramelo()]


if __name__ == "__main__":
    lp.run(build)
