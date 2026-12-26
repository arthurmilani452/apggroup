"""Os cachorros de guarda da casa (Guardas da casa): cinco bichos, um por nível, cada um um personagem. A origem é o chão, no meio das quatro patas; o
focinho para -Z. E é a esquerda DELE (-X), D a direita (+X). Desenhados em pé, parados, olhando reto; todo rótulo gira em volta do seu pivô (JUNTAS).

  CaoCaramelo     nível 1, o vira-lata caramelo: uma orelha em pé, a outra dobrada, peito e patas brancos, lenço vermelho com um osso pendurado
  CaoSalsicha     nível 2, a salsicha: comprida, de perninha curta, orelhão caído, capa vermelha de raio e óculos de aviador
  CaoMarombeiro   nível 3, o marombeiro: peito enorme, cintura fina, regata amarela com um halter, faixa na testa e o queixo para fora
  CaoAgente       nível 4, o agente: alto e magro, orelha em ponta, óculos escuros na ponta do focinho, fone de fio, colarinho e gravata
  CaoTresCabecas  nível 5, o Três Cabeças: roxo e ouro, a do meio brava, a da esquerda dele com sono e a da direita boba, de língua para fora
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
  CabecaE, CabecaD       (só no Três Cabeças) as cabeças dos lados, com as    como a Cabeca, cada uma no seu pescoço
                         orelhas presas nelas
  BocaE, BocaD           os queixos delas                                     como a Boca
  OlhosE, OlhosD         as duas pálpebras de cada uma, numa peça só          como OlhoE e OlhoD

O olho é um pedaço raso de uma bola grande que mora dentro da cabeça, e a pálpebra é outro pedaço da mesma bola, um dedo para fora: girando em volta do
meio da bola ela some por baixo da testa e o olho fica redondo inteiro.

Rodar: python3 avenida/art/blender/build_all.py Caes"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import Corrida  # noqa: E402
from Bichinhos import aim, axes  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, ret, roda, shape_aneis, shape_figura, shape_pano, shape_retalho, voltas  # noqa: E402

VIEW = (-0.75, 0.42, -1.4)
OLHO_ABRE, BOCA_ABRE = 64, -32

TINTA, BRANCO, BOCA, LINGUA = C("2A2233"), C("FFF8EC"), C("7A1F33"), C("FF7F92")
OURO, VERMELHO = C("FFC634"), C("E5383B")

JUNTAS = {}  # modelo -> {rótulo: (ponto, eixo)}: o desenho preenche; o models.json grava igual (spin_axes)
ORELHA = {}  # modelo -> {rótulo: (eixo, graus)}: como cada orelha levanta
PONTOS = {}  # modelo -> {"boca": onde os dentes seguram o pano, "ombro": a altura do ombro, "solto": (com quem ele vai, o eixo e para que lado o vento da corrida leva)}


def pai(nome, rotulo):
    """Com quem cada rótulo vai junto quando o outro gira (o jogo, as figurinhas e o teste fazem igual)."""
    if rotulo == "Corpo":
        return None
    if rotulo == "Solto":
        return PONTOS[nome]["solto"][0]
    if rotulo == "Aro":  # a auréola e o anel das feras (Feras.py)
        return PONTOS[nome]["aro"][0]
    if rotulo[:-1] in ("Boca", "Olhos"):  # as cabeças dos lados do Três Cabeças
        return "Cabeca" + rotulo[-1]
    return "Cabeca" if rotulo.startswith(("Boca", "Olho", "Orelha")) else "Corpo"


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
        return total(pai(nome, rotulo)) @ onde @ m @ onde.inverted()
    return {rotulo: total(rotulo) for rotulo in JUNTAS[nome]}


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


MEIO = {}  # o meio de cada casco()


def casco(m, *rotulos, cores=None):
    """A superfície já desenhada desses rótulos, para assentar outra coisa em cima (olho, pano, coleira)."""
    pts, faces = [], []
    for g in m.groups.values():
        if g["label"] in rotulos and (cores is None or tuple(g["color"]) in [tuple(c) for c in cores]):
            base = len(pts)
            g["bm"].verts.index_update()
            pts += [v.co.copy() for v in g["bm"].verts]
            faces += [[base + v.index for v in f.verts] for f in g["bm"].faces]
    tree = BVHTree.FromPolygons(pts, faces)
    MEIO[id(tree)] = sum(pts, Vector()) / len(pts)
    return tree


def frente(tree, x, y, fora=0.0, longe=-9.0):
    """O ponto da superfície visto da frente em (x, y), `fora` para fora dela (na direção da normal). Fora da silhueta, o ponto dela mais perto."""
    p, n, _, _ = tree.ray_cast(Vector((x, y, longe)), Vector((0, 0, 1)))
    if p is None:
        p, n, _, _ = tree.find_nearest(Vector((x, y, MEIO[id(tree)].z)))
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


def olho(q, m, label, cabeca, tree, x, y, w, alto, palpebra, iris, ang=34, fora=0.02, olhar=(0.0, 0.0), menina=0.64, pupila=0.62, cilio=TINTA, linha=(-9, 1), seg=14, leve=False,
         branco=BRANCO, brilho=((-0.36, 0.42, 0.34), (0.34, -0.36, 0.17)), junto=None, aceso="", luz=BRANCO, fino=0, abre=None):
    """Um olho no ponto (x, y) da cara, de meia largura w e meia altura alto: a bola, a íris, a pupila e os dois brilhos (rótulo `cabeca`) e a pálpebra
    fechada (`label`), com o pivô no meio da bola. `linha`: onde a linha do sono passa (graus, no canto e no meio): em arco, um sorriso de olho fechado
    que some por baixo da testa quando ele abre. leve: menos pontos (2: ainda menos). `junto`: o x do pivô quando os dois olhos fecham numa peça só (as cabeças dos lados do nível 5).
    aceso: o material da íris ("Neon" nas feras). luz: a cor dos dois brilhos. fino: quantos lados tem a íris (as feras se veem de mais perto). abre: a
    pálpebra que não é a de costume: (graus para cima, graus para o nariz)."""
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
    # a beirada inteira do branco fica para fora da cara (senão ela corta o olho em dentes de serra)
    ax, eixo, dn = axes(d)
    falta = 0.0
    for i in range(seg):
        a = 2 * math.pi * i / seg
        e = eixo * math.cos(math.radians(ang)) + (ax * math.cos(a) - dn * math.sin(a)) * math.sin(math.radians(ang))
        p = Vector((c[0] + h[0] * e.x, c[1] + h[1] * e.y, c[2] + h[2] * e.z))
        s, _, _, _ = tree.ray_cast(p + n * 1.0, -n)
        if s is not None:
            falta = max(falta, (s - p).dot(n))
    if leve == 2:  # de um anel só, o branco é um funil: o meio das faces também precisa ficar para fora
        beira = [Vector((c[0] + h[0] * e.x, c[1] + h[1] * e.y, c[2] + h[2] * e.z)) for e in (eixo * math.cos(math.radians(ang)) + (ax * math.cos(a) - dn * math.sin(a)) * math.sin(math.radians(ang))
                 for a in (2 * math.pi * i / seg for i in range(seg)))]
        bico = Vector((c[0] + h[0] * eixo.x, c[1] + h[1] * eixo.y, c[2] + h[2] * eixo.z))
        for i in range(seg * 4):
            for f in (0.5, 0.6, 0.7, 0.8, 0.9, 0.97):
                p = bico.lerp(beira[i // 4].lerp(beira[(i // 4 + 1) % seg], i % 4 / 4), f)
                s, _, _, _ = tree.ray_cast(p + n * 1.0, -n)
                if s is not None:
                    falta = max(falta, (s - p).dot(n))
    c = tuple(Vector(c) + n * min(falta + 0.006, 0.07))
    calota(q, cabeca, branco, c, h, d, ang, 0.0, seg=seg, voltas_=1 if leve == 2 else 2, saia=0.09)
    up = Vector((0, 1, 0))
    lado = up.cross(-d).normalized()
    alvo = (d + lado * math.sin(math.radians(olhar[0])) + up * math.sin(math.radians(olhar[1]))).normalized()
    folga = min(h) * (1 - math.cos(math.radians(ang * menina / 2))) if aceso or fino else 0.0  # a íris grande é um funil raso: sobe para o branco não furar por ela
    calota(q, cabeca, iris, c, h, alvo, ang * menina, 0.012 + folga, seg=fino or (10 if leve == 2 else 12), voltas_=1, material=aceso)
    calota(q, cabeca, TINTA, c, h, alvo, ang * menina * pupila, 0.02 + folga, seg=fino - 2 if fino else 8 if leve == 2 else 10, voltas_=1)
    for u, v, rr in brilho:
        t = (alvo + lado * -math.sin(math.radians(ang * menina)) * u + up * math.sin(math.radians(ang * menina)) * v).normalized()
        calota(q, cabeca, luz, c, h, t, ang * menina * rr, 0.03 + folga, seg=10 if fino else 6, voltas_=1)
    if junto is None:
        m.junta(label, c, (1, 0, 0))
    elif label not in JUNTAS[m.name]:
        m.junta(label, (junto, c[1], c[2]), (1, 0, 0))
    calota(q, label, palpebra, c, h, d, ang + 4.5, 0.045 + folga, seg=seg, voltas_=2, saia=0.05 + folga)
    lon, lat = math.degrees(math.asin(d.x)), math.degrees(math.atan2(d.y, -d.z))
    k = ang * 0.72
    passos = (-1, -0.55, 0, 0.55, 1) if leve else (-1, -0.7, -0.35, 0, 0.35, 0.7, 1)
    g = max(w, alto) * 0.105

    def a_mostra(sobe):
        # quanto da linha do sono ainda aparece na testa com o olho aberto, se ela subir esse tanto
        soma = 0.0
        for t in passos:
            p = Vector(na_bola(c, h, lon + t * k, lat + linha[1] + (linha[0] - linha[1]) * t * t + sobe + (0 if abre else OLHO_ABRE), 0.042 + folga + g * 0.5))
            if abre:
                p = Vector(c) + Matrix.Rotation(math.radians(abre[1] if x > 0 else -abre[1]), 3, "Y") @ Matrix.Rotation(math.radians(abre[0]), 3, "X") @ (p - Vector(c))
            s, _, _, _ = tree.ray_cast(p + Vector((0, 0.4, -1)), Vector((0, -0.4, 1)))
            soma += max(0.0, 0.01 - ((s - p).dot(Vector((0, 0.37, -0.93))) if s is not None else -0.05))
        return soma
    sobe = min(range(0, 15, 2), key=lambda v: (round(a_mostra(v), 3), v))
    pts = [na_bola(c, h, lon + t * k, lat + linha[1] + (linha[0] - linha[1]) * t * t + sobe, 0.042 + folga) for t in passos]
    q.tube(label, cilio, pts, [g * (0.45 + 0.55 * (1 - t * t)) for t in passos], segments=3 if leve else 4, cap_rings=1)
    return c, h, d


def meia_palpebra(q, label, cor, bola, desce, ang=34, col=6, linhas=None):
    """O olho a meio pau (sono, desconfiança): um pedaço de pálpebra PARADO, de borda reta, `desce` graus acima do meio do olho. bola: o que olho() devolveu.
    linhas: (graus, para fora) de cada fileira, no lugar das de costume."""
    c, h, d = bola
    lon, lat = math.degrees(math.asin(d.x)), math.degrees(math.atan2(d.y, -d.z))
    k = ang + 3
    ponta = lambda j, f: min(f, 0.05) if linhas and j in (0, col) else f  # as pontas baixam para a testa
    grade = [[na_bola(c, h, lon + k * (2 * j / col - 1), lat + v, ponta(j, f)) for j in range(col + 1)] for v, f in linhas or ((desce, -0.01), (desce - 1, 0.038), ((desce + ang) / 2, 0.038), (ang + 4, 0.03))]
    q.aberta(label, cor, shape_retalho, frente=grade, para=(0, 0.3, -1))


def capuz(q, label, cor, bola):
    """A dobra de pele em cima do olho, por trás da sobrancelha: a pálpebra aberta se guarda debaixo dela, com a linha do sono e tudo. Ela começa por baixo
    da pálpebra fechada, para não sobrar fresta."""
    meia_palpebra(q, label, cor, bola, 0, col=4, linhas=((36, 0.018), (58, 0.084), (76, 0.072), (92, -0.03)))


def sobrancelha(q, tree, cor, pts, grossa, fora=0.05, label="Cabeca", seg=6, lisa=2):
    """A sobrancelha gorda, assentada na testa: pontos (x, y) da cara. lisa: 1 é a leve, sem os pontos do meio."""
    linha, rs = curve([frente(tree, x, y, fora) for x, y in pts], [grossa * f for f in (0.6, 1.0, 0.55)], lisa)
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


def pata(q, m, label, x, z, perfil, cor, meia=0, meia_cor=BRANCO, n=10, dedos=None, dx=0.0, dz=0.0, risco=4, tampa=True):
    """Uma pata: voltas deitadas [(y, a, f, b[, z])] da sola para cima (a última some dentro do corpo; z entorta o osso). As `meia` primeiras faixas são
    da cor da meia. dedos: a cor dos dois riscos dos dedos. dx, dz: quanto o alto da perna anda para o lado e para trás. tampa: fecha o alto, lá dentro."""
    topo = perfil[-1][0]
    torto = [v[4] if len(v) > 4 else 0.0 for v in perfil]
    aneis = [deitada(v[0], v[1], v[2], v[3], z=z + dz * (v[0] / topo) + t, x=x + dx * (v[0] / topo), n=n) for v, t in zip(perfil, torto)]
    y0 = perfil[0][0]
    pele(q, label, aneis, lambda i, k: meia_cor if i < meia else cor, pontas=((x, y0, z), (x + dx, topo + perfil[-1][1] * 0.35, z + dz + torto[-1]) if tampa else None))
    if dedos:
        y, a, f = perfil[1][:3]
        for s in (-1, 1):
            u = s * a * 0.36
            zz = z - f * math.sqrt(1 - 0.36 ** 2)
            q.tube(label, dedos, [(x + u, y * 0.6, zz - 0.004), (x + u, y * 1.9, zz + 0.012), (x + u * 0.9, perfil[2][0] * 1.12, z - perfil[2][2] * 0.86)], [0.014, 0.02, 0.012], segments=risco, cap_rings=1)


# --------------------------------------------------------------------------------------------------------------------------- a cabeça


def boca_fechada(q, m, label, cabeca, dobradica, y, zs, larg, fundo, cor, lingua=True, inclina=0.0, n=12, labio=1, dentro=BOCA):
    """O queixo (rótulo `label`): um barquinho de tampa chata e escura, com a língua deitada em cima. zs: de trás (dentro da cabeça) até a frente.
    labio: quantas faixas da ponta são da cor do pelo também por cima (a boca fechada não mostra o escuro). lingua: um número diz até que z ela vai."""
    m.junta(label, dobradica, (1, 0, 0))
    aneis = []
    for i, z in enumerate(zs):
        yy = y + (zs[-1] - z) * -math.tan(math.radians(inclina))
        aneis.append(em_pe(yy, z, larg[i], 0.02, fundo[i], n=n, e=5.0))
    meio = n // 2
    ponta = (0, y - fundo[-1] * 0.45, zs[-1] - larg[-1] * 0.42)
    pele(q, label, aneis, lambda i, k: dentro if meio - 2 <= k <= meio + 1 and i < len(zs) - 1 - labio else cor, pontas=(None, ponta))
    if lingua:
        z0, z1 = zs[1] - 0.02, zs[-1 - labio] - 0.03 if lingua is True else lingua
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
    cranio = [(1.26, 0.48, 0.4, 0.38), (1.46, 0.73, 0.56, 0.54), (1.64, 0.78, 0.6, 0.58), (1.84, 0.75, 0.6, 0.58), (2.04, 0.665, 0.6, 0.53), (2.21, 0.51, 0.51, 0.42), (2.33, 0.27, 0.28, 0.23)]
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
    h.sphere("Cabeca", BOCA, 1.0, pos=(0, 1.34, -1.18), scale=(0.3, 0.1, 0.14), segments=5, rings=3)
    boca_fechada(h, m, "Boca", "Cabeca", (0, 1.35, -1.1), 1.327, (-1.0, -1.18, -1.36, -1.5, -1.58), (0.36, 0.38, 0.36, 0.28, 0.16), (0.16, 0.175, 0.16, 0.13, 0.085), PELO3)
    # os olhos: redondos, castanhos, pidões; uma sobrancelha em cada altura
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        bola = olho(h, m, label, "Cabeca", cara, s * 0.315, 1.87, 0.205, 0.245, PELO, C("6B3513"), olhar=(-s * 4, 1), leve=True, seg=13)
        capuz(h, "Cabeca", PELO, bola)
    sobrancelha(h, cara, PELO2, [(-0.13, 2.17), (-0.32, 2.265), (-0.54, 2.18)], 0.075, seg=5)
    sobrancelha(h, cara, PELO2, [(0.12, 2.13), (0.33, 2.205), (0.55, 2.15)], 0.075, seg=5)
    # as orelhas: a esquerda em pé, a direita dobrada na ponta
    m.orelha("OrelhaE", (-0.42, 2.06, cz + 0.02), (0, 0, 1), -14)
    folha(h, "OrelhaE", [(-0.39, 1.96, cz), (-0.45, 2.18, cz), (-0.5, 2.42, cz - 0.02), (-0.53, 2.58, cz - 0.03), (-0.54, 2.66, cz - 0.03)], [0.24, 0.27, 0.225, 0.14, 0.06], [0.1, 0.1, 0.085, 0.065, 0.035], (1, 0.1, 0.2), PELO2, PELO3, faixa=(1, 3))
    m.orelha("OrelhaD", (0.42, 2.06, cz + 0.02), (1, 0, 0), 30)
    folha(h, "OrelhaD", [(0.4, 1.96, cz), (0.46, 2.18, cz), (0.52, 2.33, cz - 0.05), (0.57, 2.36, cz - 0.19), (0.6, 2.24, cz - 0.33), (0.61, 2.07, cz - 0.38)], [0.23, 0.26, 0.265, 0.255, 0.2, 0.09], [0.1, 0.085, 0.08, 0.075, 0.07, 0.04], (1, 0.1, 0.15), PELO2, PELO3, faixa=(0, 2))

    PONTOS[nome] = {"boca": (0, 1.34, -1.6), "ombro": 1.4, "solto": ("Corpo", "X", 25)}
    return m


# ------------------------------------------------------------------------------------------------------------------------- 2. a Salsicha

TIJOLO, TIJOLO2, MEL = C("A9482A"), C("7A2E1E"), C("FFBE78")


def capa(q, label, cor, forro, tree, zs, ys, angs, fora, sobe, raio, cor_raio):
    """A capa que cai pelos dois lados das costas, com o forro mais escuro e o raio amarelo em cima: zs são as fileiras, da nuca para trás; ys o meio
    do corpo em cada uma; `sobe` quanto ela já voa em cada uma."""
    def ponto(i, ang, f):
        a = math.radians(ang)
        d = Vector((math.sin(a), math.cos(a), 0))
        p, _, _, _ = tree.ray_cast(Vector((0, ys[i], zs[i])) + d * 3, -d)
        r = (p - Vector((0, ys[i], zs[i]))).length + f
        return (d.x * r * (1 + sobe[i] * 0.25), ys[i] + d.y * r + sobe[i], zs[i])
    cima = [[ponto(i, a, fora) for a in angs] for i in range(len(zs))]
    baixo = [[ponto(i, a, fora - 0.045) for a in angs] for i in range(len(zs))]
    q.aberta(label, cor, shape_retalho, frente=cima, para=(0, 1, 0))
    q.aberta(label, forro, shape_retalho, frente=baixo, para=(0, -1, 0))
    n, m = len(zs), len(angs)
    volta = [(0, j) for j in range(m)] + [(i, m - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
    q.aberta(label, cor, shape_aneis, aneis=[[cima[i][j] for i, j in volta], [baixo[i][j] for i, j in volta]])
    # o raio, assentado na capa: (de lado, ao comprido) de 0 a 1
    def na_capa(u, v):
        x = v * (n - 1)
        i = min(int(x), n - 2)
        t, ang = x - i, u * 48
        p, w = Vector(ponto(i, ang, fora + 0.03)), Vector(ponto(i + 1, ang, fora + 0.03))
        return tuple(p + (w - p) * t)
    for tri in raio:
        q.aberta(label, cor_raio, shape_retalho, frente=[[na_capa(*p) for p in linha] for linha in tri], para=(0, 1, 0))


def salsicha():
    """A salsicha turbo: um corpo que não acaba, quatro patinhas de nada, óculos de aviador na testa e a capa que já nasceu voando."""
    nome = "CaoSalsicha"
    m = Cao(nome, 2600, view=(-1.3, 0.5, -1.2))
    q = Q(m)
    m.junta("Corpo", (0, 0.62, 0.0))
    corpo = [em_pe(0.82, 1.3, 0.18, 0.18, 0.17), em_pe(0.81, 1.16, 0.36, 0.33, 0.33), em_pe(0.77, 0.86, 0.45, 0.4, 0.41), em_pe(0.74, 0.3, 0.44, 0.38, 0.41), em_pe(0.74, -0.35, 0.44, 0.38, 0.41),
             em_pe(0.79, -0.85, 0.47, 0.42, 0.44, 8), em_pe(0.93, -1.12, 0.42, 0.37, 0.41, 35), em_pe(1.15, -1.24, 0.34, 0.31, 0.33, 65), em_pe(1.36, -1.27, 0.28, 0.26, 0.26, 82)]
    pele(q, "Corpo", corpo, lambda i, k: MEL if (k in (0, 13) and i >= 4) or (k in (1, 12) and i >= 5) else TIJOLO, pontas=((0, 0.83, 1.36), None))
    costas = casco(m, "Corpo")
    # a gola da capa, com o botão de ouro
    pele(q, "Corpo", [em_pe(0.93, -1.04, 0.42, 0.36, 0.4, 38), em_pe(0.96, -1.09, 0.485, 0.43, 0.47, 40), em_pe(1.06, -1.14, 0.455, 0.4, 0.44, 48), em_pe(1.08, -1.14, 0.35, 0.31, 0.33, 50)], VERMELHO)
    q.dome("Corpo", OURO, 0.115, 0.07, pos=(0, 0.735, -1.4), rot=(-125, 0, 0), segments=9, rings=2, material="Metal")
    m.junta("Solto", (0, 1.3, -0.98))
    raio = ((((-0.1, 0.2), (0.62, 0.2)), ((-0.62, 0.56), (0.12, 0.5))), (((-0.62, 0.56), (0.12, 0.5)), ((-0.1, 0.6), (0.62, 0.52))), (((-0.1, 0.6), (0.62, 0.52)), ((-0.46, 0.93), (-0.4, 0.94))))
    capa(q, "Solto", VERMELHO, C("A8202E"), costas, (-1.0, -0.62, -0.15, 0.35, 0.86), (0.9, 0.78, 0.74, 0.74, 0.77), (-84, -56, -28, 0, 28, 56, 84), 0.075, (0.0, 0.01, 0.05, 0.15, 0.34), raio, OURO)

    # as patinhas de nada
    p = [(0.0, 0.19, 0.27, 0.16), (0.075, 0.225, 0.31, 0.18), (0.18, 0.2, 0.23, 0.18), (0.32, 0.17, 0.17, 0.17), (0.62, 0.18, 0.18, 0.19)]
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("PataF" + lado, (s * 0.28, 0.6, -0.95))
        pata(q, m, "PataF" + lado, s * 0.33, -0.95, p, TIJOLO, meia=3, meia_cor=MEL, dedos=TIJOLO, dx=-s * 0.05)
        m.junta("PataT" + lado, (s * 0.28, 0.6, 0.95))
        pata(q, m, "PataT" + lado, s * 0.33, 0.95, p, TIJOLO, meia=3, meia_cor=MEL, dx=-s * 0.05)
    # o rabo fino, de antena
    m.junta("Rabo", (0, 0.96, 1.18), (0, 1, 0))
    linha, rs = curve([(0, 0.9, 1.1), (0, 1.02, 1.46), (0, 1.26, 1.78), (0, 1.62, 1.95)], [0.11, 0.115, 0.095, 0.05], 2)
    q.tube("Rabo", TIJOLO, linha, rs, segments=7, cap_rings=2)

    # ---- a cabeça: focinho comprido e orelha de veludo
    m.junta("Cabeca", (0, 1.32, -1.2))
    cz = -1.32
    cranio = [(1.3, 0.38, 0.32, 0.32), (1.43, 0.5, 0.42, 0.42), (1.61, 0.56, 0.47, 0.46), (1.82, 0.56, 0.48, 0.47), (2.01, 0.48, 0.43, 0.42), (2.13, 0.29, 0.26, 0.26)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz) for y, a, f, b in cranio], TIJOLO, pontas=((0, 1.24, cz), (0, 2.18, cz)))
    cara = casco(m, "Cabeca")
    fy = 1.5
    focinho = [em_pe(fy + e, z, a, cima, 0.085, n=14, eb=4.5) for z, a, cima, e in ((-1.5, 0.38, 0.25, 0.0), (-1.75, 0.36, 0.22, 0.0), (-2.0, 0.3, 0.19, 0.01), (-2.18, 0.24, 0.16, 0.02), (-2.28, 0.15, 0.1, 0.02))]
    pele(q, "Cabeca", focinho, lambda i, k: BOCA if k in (0, 1, 12, 13) and i < 3 else TIJOLO if k in (6, 7) and i < 3 else MEL, pontas=(None, (0, fy + 0.02, -2.32)))
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, 1.66, -2.27), rot=(-14, 0, 0), scale=(0.15, 0.115, 0.105), segments=9, rings=5)
    q.dome("Cabeca", BRANCO, 0.042, 0.016, pos=(-0.05, 1.738, -2.33), rot=aim((-0.3, 0.75, -0.7)), scale=(1.5, 1, 0.8), segments=6, rings=1)
    for s in (-1, 1):
        q.tube("Cabeca", TINTA, [(s * 0.345, 1.42, -1.74), (s * 0.4, 1.435, -1.66), (s * 0.45, 1.53, -1.62)], [0.014, 0.024, 0.014], segments=4, cap_rings=1)
    q.sphere("Cabeca", BOCA, 1.0, pos=(0, 1.42, -1.68), scale=(0.24, 0.09, 0.12), segments=5, rings=4)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 1.43, -1.58), 1.4, (-1.48, -1.72, -1.96, -2.12, -2.21), (0.3, 0.3, 0.25, 0.19, 0.11), (0.14, 0.15, 0.13, 0.105, 0.07), MEL)
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        olho(q, m, label, "Cabeca", cara, s * 0.235, 1.75, 0.16, 0.19, TIJOLO, C("7A4A12"), olhar=(-s * 4, 2), leve=True, seg=13)
        # as duas pintas de mel em cima do olho: a sobrancelha de herói
        sobrancelha(q, cara, MEL, [(s * 0.12, 1.94), (s * 0.24, 1.975), (s * 0.37, 1.935)], 0.06, seg=5, fora=0.045, lisa=1)
    # os óculos de aviador: a tira de couro em volta da cabeça e as duas lentes viradas para o céu
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz) for y, a, f, b in ((1.95, 0.48, 0.42, 0.4), (1.985, 0.535, 0.5, 0.46), (2.09, 0.38, 0.38, 0.33))], TINTA)
    for s in (-1, 1):
        g = Q(q, (s * 0.172, 2.145, -1.63), (38, -s * 10, 0))
        g.cylinder("Cabeca", OURO, 0.12, 0.175, (0, 0, 0), axis="Z", segments=11, material="Metal")
        g.dome("Cabeca", C("7FE3F7"), 0.137, 0.05, pos=(0, 0, -0.058), rot=(-90, 0, 0), segments=10, rings=2)
        g.dome("Cabeca", BRANCO, 0.045, 0.014, pos=(-0.05, 0.05, -0.1), rot=(-90, 0, 0), scale=(1.4, 1, 0.8), segments=6, rings=1)
    # as orelhas de veludo, compridas
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        m.orelha(label, (s * 0.47, 1.93, cz + 0.04), (0, 0, 1), s * 45)
        folha(q, label, [(s * 0.4, 1.95, cz + 0.04), (s * 0.55, 1.9, cz + 0.05), (s * 0.65, 1.66, cz + 0.06), (s * 0.68, 1.36, cz + 0.05), (s * 0.65, 1.1, cz + 0.02)], [0.1, 0.18, 0.25, 0.29, 0.2], [0.05, 0.07, 0.075, 0.07, 0.05], (0, 0, s), TIJOLO2, MEL, faixa=(1, 4))

    PONTOS[nome] = {"boca": (0, 1.43, -2.22), "ombro": 1.2, "solto": ("Corpo", "X", -25)}
    return m


# ------------------------------------------------------------------------------------------------------------------------- 3. o Marombeiro

ACO, ACO2, AMARELO = C("8FA3C4"), C("5F7299"), C("FFC928")


def marombeiro():
    """O marombeiro que pulou o dia de perna: peito de caminhão em cima de quatro palitos, regata de academia e o dente de baixo para fora."""
    nome = "CaoMarombeiro"
    m = Cao(nome, 2800, view=(-0.9, 0.35, -1.4))
    q = Q(m)
    m.junta("Corpo", (0, 1.3, 0.0))

    def regata(i, k):
        # a regata: as costas de nadador abertas, com as duas alças
        if 3 < i < 9 and not (i in (6, 7, 8) and k in (6, 7)):
            return AMARELO
        return BRANCO if i in (3, 9) or (i > 9 and k in (0, 1, 12, 13)) else ACO
    corpo = [em_pe(1.52, 1.12, 0.2, 0.2, 0.19), em_pe(1.5, 0.98, 0.35, 0.32, 0.33), em_pe(1.5, 0.66, 0.33, 0.31, 0.3), em_pe(1.51, 0.5, 0.36, 0.33, 0.33), em_pe(1.51, 0.48, 0.44, 0.4, 0.41),
             em_pe(1.52, 0.12, 0.72, 0.6, 0.62), em_pe(1.54, -0.3, 0.98, 0.76, 0.82), em_pe(1.56, -0.68, 1.02, 0.78, 0.86, 8), em_pe(1.62, -1.0, 0.86, 0.68, 0.76, 22), em_pe(1.84, -1.16, 0.6, 0.5, 0.52, 48), em_pe(1.86, -1.15, 0.53, 0.44, 0.45, 50), em_pe(2.1, -1.2, 0.44, 0.38, 0.38, 70)]
    pele(q, "Corpo", corpo, regata, pontas=((0, 1.53, 1.18), None))
    peito = casco(m, "Corpo")
    # o halterzinho estampado no peito
    centro = frente(peito, 0, 1.24, 0.03)
    g = Q(q, centro, (-24, 0, 0), (1, 1, 0.45))
    g.cylinder("Corpo", TINTA, 0.5, 0.034, axis="X", segments=5)
    for s in (-1, 1):
        g.cylinder("Corpo", TINTA, 0.1, 0.13, (s * 0.18, 0, 0), axis="X", segments=9)
    # o viés branco na cava do braço
    for s in (-1, 1):
        q.torus("Corpo", BRANCO, 0.375, 0.055, pos=(s * 0.905, 1.42, -0.57), rot=(0, 0, 90 - s * 12), segments=10, tube_segments=3)

    # as patas: o ombro é um pão, o resto é palito
    fp = [(0.0, 0.2, 0.28, 0.16), (0.08, 0.24, 0.33, 0.19), (0.2, 0.18, 0.2, 0.17), (0.36, 0.115, 0.115, 0.12), (0.72, 0.13, 0.13, 0.14), (0.98, 0.26, 0.29, 0.29), (1.26, 0.35, 0.39, 0.38), (1.52, 0.34, 0.36, 0.36), (1.72, 0.18, 0.18, 0.18)]
    tp = [(0.0, 0.18, 0.26, 0.15), (0.08, 0.215, 0.3, 0.17), (0.2, 0.16, 0.18, 0.15), (0.36, 0.1, 0.1, 0.1), (0.8, 0.105, 0.105, 0.11), (1.16, 0.2, 0.22, 0.22), (1.44, 0.19, 0.2, 0.2)]
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("PataF" + lado, (s * 0.76, 1.42, -0.57))
        pata(q, m, "PataF" + lado, s * 0.64, -0.62, fp, ACO, meia=3, dedos=ACO2, dx=s * 0.17, dz=0.05)
        m.junta("PataT" + lado, (s * 0.24, 1.36, 0.86))
        pata(q, m, "PataT" + lado, s * 0.32, 0.78, tp, ACO, meia=3, dx=-s * 0.08, dz=0.08, n=8)
    # o cotoco de rabo
    m.junta("Rabo", (0, 1.62, 1.06), (0, 1, 0))
    q.tube("Rabo", ACO, [(0, 1.56, 1.0), (0, 1.74, 1.24), (0, 1.95, 1.34)], [0.12, 0.125, 0.085], segments=7, cap_rings=2)

    # ---- a cabeça: um tijolo de queixo largo
    m.junta("Cabeca", (0, 2.02, -1.1))
    cz = -1.2
    cranio = [(1.86, 0.5, 0.4, 0.4), (2.0, 0.7, 0.53, 0.54), (2.2, 0.77, 0.59, 0.6), (2.44, 0.74, 0.6, 0.59), (2.66, 0.65, 0.56, 0.53), (2.85, 0.45, 0.4, 0.38)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, e=2.35) for y, a, f, b in cranio], ACO, pontas=((0, 1.8, cz), (0, 2.92, cz)))
    cara = casco(m, "Cabeca")
    fy = 2.02
    focinho = [em_pe(fy, z, a, cima, 0.1, n=14, eb=4.5) for z, a, cima in ((-1.5, 0.5, 0.29), (-1.68, 0.52, 0.29), (-1.84, 0.47, 0.25), (-1.95, 0.34, 0.17))]
    pele(q, "Cabeca", focinho, lambda i, k: BOCA if k in (0, 1, 12, 13) and i < 2 else BRANCO, pontas=(None, (0, fy + 0.02, -2.0)))
    q.sphere("Cabeca", TINTA, 1.0, pos=(0, 2.22, -1.89), rot=(-12, 0, 0), scale=(0.205, 0.135, 0.115), segments=9, rings=5)
    q.dome("Cabeca", BRANCO, 0.052, 0.018, pos=(-0.066, 2.314, -1.965), rot=aim((-0.3, 0.75, -0.7)), scale=(1.5, 1, 0.8), segments=6, rings=1)
    q.sphere("Cabeca", BOCA, 1.0, pos=(0, 1.92, -1.66), scale=(0.34, 0.1, 0.14), segments=5, rings=4)
    # o sorrisinho de lado, de quem se acha
    q.tube("Cabeca", TINTA, [(-0.48, 1.93, -1.76), (-0.56, 1.99, -1.68), (-0.62, 2.12, -1.6)], [0.016, 0.03, 0.016], segments=4, cap_rings=1)
    q.tube("Cabeca", TINTA, [(0.48, 1.91, -1.76), (0.56, 1.92, -1.68), (0.62, 1.98, -1.62)], [0.016, 0.028, 0.016], segments=4, cap_rings=1)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 1.93, -1.56), 1.905, (-1.46, -1.68, -1.88, -2.0, -2.06), (0.42, 0.47, 0.45, 0.36, 0.22), (0.16, 0.18, 0.17, 0.14, 0.09), BRANCO, labio=2, lingua=-1.84)
    # o dentinho que mora do lado de fora
    q.lathe("Boca", C("FFFFFF"), [(0.062, -0.05), (0.06, 0.06), (0.036, 0.15), (0.0, 0.185)], segments=7, pos=(-0.23, 1.92, -2.0), rot=(-8, 0, 6))
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        olho(q, m, label, "Cabeca", cara, s * 0.3, 2.345, 0.185, 0.19, ACO, C("2F7DD1"), olhar=(-s * 4, 0), leve=True, seg=13)
        # a sobrancelha de quem vai levantar o carro
        sobrancelha(q, cara, ACO2, [(s * 0.09, 2.445 + s * 0.02), (s * 0.29, 2.54 + s * 0.02), (s * 0.53, 2.53)], 0.085, seg=6, lisa=1)
    # a faixa de suor, com o nó e as duas pontas atrás
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, e=2.35) for y, a, f, b in ((2.54, 0.68, 0.56, 0.54), (2.575, 0.735, 0.645, 0.6), (2.71, 0.67, 0.6, 0.555), (2.76, 0.52, 0.46, 0.44))], lambda i, k: VERMELHO if i == 1 else BRANCO)
    q.sphere("Cabeca", VERMELHO, 1.0, pos=(0, 2.65, -0.6), scale=(0.11, 0.09, 0.09), segments=7, rings=4)
    m.junta("Solto", (0, 2.65, -0.58))
    for s in (-1, 1):
        folha(q, "Solto", [(s * 0.02, 2.65, -0.58), (s * 0.1, 2.52, -0.42), (s * 0.17, 2.32, -0.3), (s * 0.19, 2.1 + s * 0.05, -0.22)], [0.05, 0.085, 0.1, 0.09], [0.03, 0.03, 0.028, 0.022], (1, 0.2 * s, 0.35 * s), VERMELHO, n=6)
    # as orelhinhas dobradas
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        m.orelha(label, (s * 0.46, 2.72, cz + 0.06), (0, 0, 1), s * 24)
        folha(q, label, [(s * 0.45, 2.66, cz + 0.04), (s * 0.52, 2.86, cz + 0.04), (s * 0.59, 3.02, cz), (s * 0.645, 3.045, cz - 0.12), (s * 0.68, 2.94, cz - 0.24)], [0.18, 0.2, 0.19, 0.16, 0.07], [0.07, 0.06, 0.055, 0.05, 0.03], (1, 0.1 * s, 0.2), ACO2, n=8)

    PONTOS[nome] = {"boca": (0, 1.96, -2.02), "ombro": 2.2, "solto": ("Cabeca", "X", -55)}
    return m


# ------------------------------------------------------------------------------------------------------------------------- 4. o Agente

NOITE, NOITE2, CAFE, GRAVATA, PRATA = C("3A3549"), C("252130"), C("D8924A"), C("E02E4E"), C("C9D3E6")


def lente(q, label, cor, aro, pos, rot, a, b, g=0.05, n=10, e=3.4):
    """Uma lente de óculos escuros: um biscoito de canto redondo, com o aro claro, a frente estufada e o brilho."""
    f = Q(q, pos, rot)
    pele(f, label, [em_pe(0, z, a * k, b * k, b * k, n=n, e=e) for z, k in ((g, 0.86), (0.0, 1.0), (-g, 0.84))], lambda i, k: aro if i == 1 else cor, pontas=((0, 0, g), None))
    pele(f, label, [em_pe(0, -g, a * 0.84, b * 0.84, b * 0.84, n=n, e=e)], cor, pontas=(None, (0, 0, -g * 1.5)))
    f.dome(label, BRANCO, 0.05, 0.012, pos=(-a * 0.4, b * 0.4, -g * 1.22), rot=(-90, 0, 0), scale=(1.5, 1, 0.7), segments=6, rings=1)


def agente():
    """O agente que nunca sorri: alto, fino, orelha de antena, gravata, ponto no ouvido e os óculos escuros na ponta do focinho para olhar por cima."""
    nome = "CaoAgente"
    m = Cao(nome, 2800, view=(-0.85, 0.3, -1.4))
    q = Q(m)
    m.junta("Corpo", (0, 1.8, 0.0))
    corpo = [em_pe(1.98, 1.14, 0.18, 0.18, 0.18), em_pe(1.96, 1.0, 0.36, 0.32, 0.36), em_pe(1.95, 0.6, 0.42, 0.36, 0.34), em_pe(1.93, 0.1, 0.47, 0.4, 0.44), em_pe(1.91, -0.4, 0.58, 0.46, 0.6), em_pe(1.96, -0.74, 0.56, 0.46, 0.6, 22), em_pe(2.2, -0.96, 0.42, 0.38, 0.44, 55),
             em_pe(2.46, -1.04, 0.31, 0.3, 0.32, 76), em_pe(2.66, -1.06, 0.29, 0.28, 0.29, 84)]
    pele(q, "Corpo", corpo, lambda i, k: BRANCO if (i in (5, 6) and k in (0, 1, 12, 13)) or (i == 4 and k in (0, 13)) else NOITE, pontas=((0, 2.0, 1.22), None))
    peito = casco(m, "Corpo")
    # o colarinho: a volta branca e os dois bicos
    pele(q, "Corpo", [em_pe(2.24, -0.93, 0.34, 0.31, 0.35, 62), em_pe(2.24, -0.95, 0.45, 0.42, 0.47, 62), em_pe(2.4, -1.0, 0.39, 0.37, 0.4, 70), em_pe(2.41, -1.0, 0.3, 0.29, 0.31, 70)], BRANCO, pontas=((0, 2.24, -0.95), None))
    for s in (-1, 1):
        q.aberta("Corpo", BRANCO, shape_pano, frente=[[(s * 0.03, 2.27, -1.45), (s * 0.3, 2.3, -1.3)], [(s * 0.1, 2.12, -1.53), (s * 0.27, 2.16, -1.41)], [(s * 0.2, 1.98, -1.49), (s * 0.23, 1.99, -1.47)]], grossura=0.05)
    # a gravata
    m.junta("Solto", (0, 2.17, -1.46))
    folha(q, "Solto", [(0, 2.22, -1.43), (0, 2.13, -1.5), (0, 2.03, -1.52)], [0.08, 0.095, 0.05], [0.06, 0.07, 0.045], (1, 0, 0), GRAVATA, n=8)
    folha(q, "Solto", [(0, 2.05, -1.5), (0, 1.86, -1.525), (0, 1.62, -1.5), (0, 1.48, -1.45), (0, 1.4, -1.42)], [0.05, 0.095, 0.145, 0.15, 0.02], [0.035, 0.035, 0.035, 0.03, 0.02], (1, 0, 0), GRAVATA, n=8, e=2.6)

    # as patas compridas, de bota cor de café
    fp = [(0.0, 0.17, 0.26, 0.15), (0.08, 0.205, 0.3, 0.18), (0.2, 0.165, 0.2, 0.15), (0.42, 0.125, 0.13, 0.13), (0.98, 0.14, 0.15, 0.15), (1.4, 0.2, 0.23, 0.25), (1.85, 0.2, 0.24, 0.26)]
    tp = [(0.0, 0.17, 0.26, 0.15, 0.1), (0.08, 0.205, 0.3, 0.18, 0.1), (0.2, 0.16, 0.19, 0.15, 0.12), (0.5, 0.12, 0.13, 0.13, 0.16), (0.95, 0.135, 0.15, 0.17, 0.05), (1.4, 0.22, 0.28, 0.3, -0.06), (1.85, 0.2, 0.26, 0.28, 0.0)]
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("PataF" + lado, (s * 0.38, 1.75, -0.5))
        pata(q, m, "PataF" + lado, s * 0.36, -0.55, fp, NOITE, meia=4, meia_cor=CAFE, dedos=NOITE2, dx=s * 0.03, dz=0.05)
        m.junta("PataT" + lado, (s * 0.32, 1.75, 0.72))
        pata(q, m, "PataT" + lado, s * 0.35, 0.68, tp, NOITE, meia=4, meia_cor=CAFE, dx=-s * 0.05, dz=0.02)
    # o rabinho cortado, em pé
    m.junta("Rabo", (0, 2.12, 1.06), (0, 1, 0))
    q.tube("Rabo", NOITE, [(0, 2.06, 1.0), (0, 2.28, 1.22), (0, 2.54, 1.36), (0, 2.76, 1.4)], [0.1, 0.105, 0.085, 0.05], segments=7, cap_rings=2)

    # ---- a cabeça: cunha comprida
    m.junta("Cabeca", (0, 2.52, -1.02))
    cz = -1.14
    cranio = [(2.42, 0.38, 0.32, 0.32), (2.55, 0.53, 0.44, 0.43), (2.73, 0.59, 0.49, 0.48), (2.94, 0.58, 0.51, 0.48), (3.12, 0.49, 0.5, 0.42), (3.25, 0.28, 0.35, 0.25)]
    pele(q, "Cabeca", [deitada(y, a, f, b, z=cz, n=14) for y, a, f, b in cranio], NOITE, pontas=((0, 2.35, cz), (0, 3.3, cz)))
    cara = casco(m, "Cabeca")
    fy = 2.54
    focinho = [em_pe(fy + e, z, a, cima, 0.09, n=14, eb=4.5) for z, a, cima, e in ((-1.38, 0.4, 0.26, 0.0), (-1.66, 0.37, 0.23, 0.0), (-1.94, 0.32, 0.2, 0.01), (-2.14, 0.26, 0.17, 0.02), (-2.24, 0.16, 0.1, 0.02))]
    pele(q, "Cabeca", focinho, lambda i, k: BOCA if k in (0, 1, 12, 13) and i < 3 else NOITE if k in (5, 6, 7, 8) else CAFE, pontas=(None, (0, fy + 0.02, -2.28)))
    q.sphere("Cabeca", NOITE2, 1.0, pos=(0, 2.71, -2.22), rot=(-14, 0, 0), scale=(0.155, 0.115, 0.105), segments=8, rings=5)
    q.dome("Cabeca", BRANCO, 0.042, 0.016, pos=(-0.05, 2.788, -2.28), rot=aim((-0.3, 0.75, -0.7)), scale=(1.5, 1, 0.8), segments=6, rings=1)
    q.sphere("Cabeca", BOCA, 1.0, pos=(0, 2.45, -1.58), scale=(0.25, 0.09, 0.12), segments=5, rings=4)
    boca_fechada(q, m, "Boca", "Cabeca", (0, 2.46, -1.46), 2.435, (-1.36, -1.62, -1.9, -2.08, -2.17), (0.31, 0.31, 0.27, 0.21, 0.12), (0.14, 0.15, 0.13, 0.11, 0.075), CAFE)
    for s, label in ((-1, "OlhoE"), (1, "OlhoD")):
        bola = olho(q, m, label, "Cabeca", cara, s * 0.245, 2.985, 0.16, 0.175, NOITE, C("B5721F"), olhar=(-s * 4, -5), leve=True, seg=12, cilio=C("6A5F8A"),
                    brilho=((-0.36, 0.3, 0.32), (0.34, -0.36, 0.17)))
        desce = 9 if s < 0 else 17
        meia_palpebra(q, "Cabeca", NOITE, bola, desce, col=5, linhas=((desce, -0.01), (desce - 1, 0.034), (40, 0.034), (52, 0.076), (70, 0.07), (92, -0.03)))
    # uma sobrancelha séria e a outra desconfiada
    testa = casco(m, "Cabeca")
    sobrancelha(q, testa, CAFE, [(-0.07, 3.08), (-0.235, 3.14), (-0.385, 3.125)], 0.066, seg=5, fora=0.035, lisa=1)
    sobrancelha(q, testa, CAFE, [(0.09, 3.14), (0.25, 3.24), (0.39, 3.175)], 0.066, seg=5, fora=0.035, lisa=1)
    # os óculos escuros, descidos no focinho
    for s in (-1, 1):
        lente(q, "Cabeca", TINTA, PRATA, (s * 0.235, 2.775, -1.86), (-10, s * 6, s * 3), 0.215, 0.135)
        q.box("Cabeca", PRATA, (0.045, 0.05, 0.62), (s * 0.475, 2.83, -1.56), rot=(6, s * 11, 0))
    q.box("Cabeca", PRATA, (0.12, 0.045, 0.05), (0, 2.83, -1.88))
    # as orelhas de antena
    for s, label in ((-1, "OrelhaE"), (1, "OrelhaD")):
        m.orelha(label, (s * 0.34, 3.1, cz + 0.08), (0, 0, 1), s * 12)
        folha(q, label, [(s * 0.33, 3.02, cz + 0.08), (s * 0.375, 3.26, cz + 0.08), (s * 0.4, 3.52, cz + 0.05), (s * 0.39, 3.74, cz + 0.01), (s * 0.38, 3.81, cz)], [0.2, 0.19, 0.135, 0.05, 0.02], [0.08, 0.075, 0.06, 0.035, 0.015], (1, 0.1 * s, 0.25 * s), NOITE, CAFE, faixa=(1, 3))
    # o ponto no ouvido, com o fio enroladinho que some no colarinho
    q.sphere("Cabeca", BRANCO, 1.0, pos=(-0.53, 2.95, -1.08), scale=(0.07, 0.09, 0.09), segments=7, rings=4)
    fio = [(-0.6 + 0.04 * math.cos(i * 2.1) + 0.03 * max(0, i - 3), 2.88 - i * 0.052, -1.06 + 0.045 * math.sin(i * 2.1) + 0.012 * i) for i in range(10)]
    q.tube("Cabeca", BRANCO, fio, 0.022, segments=3)

    PONTOS[nome] = {"boca": (0, 2.47, -2.2), "ombro": 2.35, "solto": ("Corpo", "X", 30)}
    return m


# ------------------------------------------------------------------------------------------------------------------- 5. o de Três Cabeças

ROXO, ROXO2, LILAS = C("6339AB"), C("43237A"), C("D9BBFF")


def cabeca_de(q, m, suf, cx, cy, cz, esc, jeito):
    """Uma das três cabeças, no lugar (cx, cy, cz) do meio do crânio. suf: "" (a do meio), "E" ou "D" (as dos lados: orelha presa, pálpebras juntas).
    jeito: "brava", "sono" ou "boba"."""
    cab, boca = "Cabeca" + suf, "Boca" + suf
    P = lambda x, y, z: (cx + x * esc, cy + y * esc, cz + z * esc)
    cranio = [(-0.44, 0.38, 0.32, 0.32), (-0.27, 0.6, 0.48, 0.47), (0.0, 0.68, 0.55, 0.54), (0.24, 0.63, 0.54, 0.5), (0.44, 0.46, 0.42, 0.39)]
    f = Q(q, (cx, cy, cz), (0, 0, 0), (esc, esc, esc))
    pele(f, cab, [deitada(y, a, fr, b, n=12 if suf else 14) for y, a, fr, b in cranio], ROXO, pontas=((0, -0.5, 0), (0, 0.56, 0)))
    cara = casco(m, cab)
    fy = -0.24
    focinho = [em_pe(fy, z, a, cima, 0.09, n=12, eb=4.5) for z, a, cima in ((-0.34, 0.42, 0.28), (-0.62, 0.43, 0.27), (-0.82, 0.37, 0.22), (-0.93, 0.22, 0.13))]
    pele(f, cab, focinho, lambda i, k: BOCA if k in (0, 1, 10, 11) and i < 2 else LILAS, pontas=(None, (0, fy + 0.01, -0.97)))
    f.sphere(cab, TINTA, 1.0, pos=(0, -0.03, -0.88), rot=(-12, 0, 0), scale=(0.16, 0.115, 0.1), segments=8, rings=4)
    f.dome(cab, BRANCO, 0.042, 0.018, pos=(-0.056, 0.063, -0.944), rot=aim((-0.3, 0.75, -0.7)), scale=(1.5, 1, 0.8), segments=6, rings=1)
    f.sphere(cab, BOCA, 1.0, pos=(0, -0.34, -0.5), scale=(0.28, 0.08, 0.12), segments=5, rings=3)
    m.junta(boca, P(0, -0.33, -0.42), (1, 0, 0))
    ys = -0.345
    zs, larg, fundo = (-0.32, -0.56, -0.8, -0.9), (0.33, 0.37, 0.33, 0.18), (0.14, 0.16, 0.145, 0.09)
    aneis = [em_pe(ys, z, a, 0.02, b, n=10, e=5.0) for z, a, b in zip(zs, larg, fundo)]
    pele(f, boca, aneis, lambda i, k: BOCA if 3 <= k <= 6 and i < 2 else LILAS, pontas=(None, (0, ys - 0.04, -0.97)))
    if jeito == "boba":
        # a língua que não cabe na boca: sai pelo lado e cai
        folha(f, boca, [(0.06, ys + 0.03, -0.5), (0.1, ys + 0.05, -0.74), (0.16, ys + 0.035, -0.94), (0.2, ys - 0.1, -1.03), (0.215, ys - 0.27, -1.03), (0.21, ys - 0.36, -1.01)], [0.16, 0.16, 0.15, 0.15, 0.13, 0.06], [0.03, 0.035, 0.035, 0.035, 0.035, 0.02], (1, 0, 0), LINGUA, n=6)
    else:
        f.sphere(boca, LINGUA, 1.0, pos=(0, ys + 0.02, -0.62), scale=(0.22, 0.06, 0.18), segments=7, rings=4)
    if jeito == "brava":
        # as duas presas de baixo
        for s in (-1, 1):
            f.lathe(boca, C("FFFFFF"), [(0.05, -0.02), (0.044, 0.08), (0.0, 0.17)], segments=5, pos=(s * 0.27, ys + 0.01, -0.79), rot=(-6, 0, -s * 4))
        for s in (-1, 1):
            f.tube(cab, TINTA, [(s * 0.39, -0.33, -0.6), (s * 0.455, -0.36, -0.52), (s * 0.49, -0.44, -0.45)], [0.014, 0.026, 0.014], segments=4, cap_rings=1)
    olhos = {"brava": ((0.245, 0.135, 0.165, 0.17), (0.245, 0.135, 0.165, 0.17)), "sono": ((0.25, 0.1, 0.165, 0.165), (0.25, 0.1, 0.165, 0.165)), "boba": ((0.25, 0.13, 0.17, 0.185), (0.25, 0.13, 0.17, 0.185))}[jeito]
    for s, (x, y, w, alto) in zip((-1, 1), olhos):
        label = ("Olho" + ("E" if s < 0 else "D")) if not suf else "Olhos" + suf
        olhar = {"brava": (-s * 7, -2), "sono": (0, -9), "boba": (-s * 9, 7 if s < 0 else -5)}[jeito]
        bola = olho(q, m, label, cab, cara, cx + s * x * esc, cy + y * esc, w * esc, alto * esc, ROXO, OURO if jeito == "brava" else C("FF9A3D") if jeito == "sono" else C("35C46A"), olhar=olhar,
                    menina=0.62 if jeito != "boba" else 0.55, leve=2, seg=12, junto=None if not suf else cx)
        if jeito == "sono":
            meia_palpebra(q, cab, ROXO, bola, 3, col=5)
        elif jeito == "boba":
            capuz(q, cab, ROXO, bola)
    pts = {"brava": lambda s: [(s * 0.07, 0.235), (s * 0.24, 0.33), (s * 0.47, 0.37)], "sono": lambda s: [(s * 0.1, 0.36), (s * 0.26, 0.375), (s * 0.44, 0.27)], "boba": lambda s: [(s * 0.1, 0.38 + 0.03 * s), (s * 0.27, 0.45 + 0.03 * s), (s * 0.44, 0.36 + 0.03 * s)]}[jeito]
    for s in (-1, 1):
        sobrancelha(q, cara, ROXO2, [(cx + x * esc, cy + y * esc) for x, y in pts(s)], (0.085 if jeito == "brava" else 0.06) * esc, fora=0.05, label=cab, seg=4 if suf else 5, lisa=1)
    # as orelhas: a brava com as duas em pé, a do sono com as duas caídas, a boba com uma de cada
    for s in (-1, 1):
        lado = "E" if s < 0 else "D"
        label = "Orelha" + lado if not suf else cab
        if not suf:
            m.orelha(label, P(s * 0.4, 0.36, 0.03), (0, 0, 1), s * 14)
        if jeito == "brava" or (jeito == "boba" and s > 0):
            folha(f, label, [(s * 0.38, 0.28, 0.03), (s * 0.47, 0.53, 0.03), (s * 0.53, 0.78, 0.0), (s * 0.55, 0.9, -0.02)], [0.2, 0.19, 0.1, 0.025], [0.08, 0.07, 0.05, 0.02], (1, 0.1 * s, 0.2 * s), ROXO2, LILAS, n=8, faixa=(0, 2))
        else:
            folha(f, label, [(s * 0.42, 0.34, 0.04), (s * 0.6, 0.38, 0.03), (s * 0.71, 0.2, 0.0), (s * 0.745, -0.08, -0.02), (s * 0.73, -0.24, -0.02)], [0.13, 0.18, 0.2, 0.18, 0.07], [0.06, 0.065, 0.06, 0.05, 0.03], (0, 0, 1), ROXO2, LILAS, n=6)


def coleira_de_ouro(q, label, c, rot, r, n=12, espinhos=4):
    """A coleira de ouro: uma cinta e os espinhos de ponta redonda na metade da frente."""
    f = Q(q, c, rot)
    pele(f, label, [deitada(y, r + d, r + d, r + d, n=n) for y, d in ((-0.1, 0.05), (0.08, 0.075), (0.12, -0.03))], OURO, material="Metal")
    for i in range(espinhos):
        a = math.radians(-66 + 132 * i / (espinhos - 1))
        d = Vector((math.sin(a), 0, -math.cos(a)))
        f.lathe(label, OURO, [(0.085, 0.0), (0.064, 0.11), (0.0, 0.18)], segments=5, pos=tuple(d * (r + 0.06)), rot=aim(tuple(d)), material="Metal")


def tres_cabecas():
    """O bichão do portão: três cabeças que nunca concordam (a brava, a com sono e a boba), coleira de ouro em cada pescoço e uma chaminha no rabo."""
    nome = "CaoTresCabecas"
    m = Cao(nome, 4200, view=(-0.55, 0.32, -1.4))
    q = Q(m)
    m.junta("Corpo", (0, 1.35, 0.1))
    corpo = [em_pe(1.6, 1.5, 0.3, 0.28, 0.28, n=12), em_pe(1.56, 1.28, 0.64, 0.5, 0.54, n=12), em_pe(1.5, 0.8, 0.9, 0.68, 0.76, n=12), em_pe(1.48, 0.2, 0.97, 0.72, 0.82, n=12), em_pe(1.54, -0.4, 1.12, 0.8, 0.9, n=12), em_pe(1.68, -0.85, 1.08, 0.76, 0.9, 18, n=12), em_pe(1.84, -1.14, 0.78, 0.56, 0.68, 34, n=12)]
    pele(q, "Corpo", corpo, lambda i, k: LILAS if k in (0, 1, 10, 11) else ROXO, pontas=((0, 1.62, 1.6), (0, 1.94, -1.4)))
    # os três pescoços, cada um com a sua coleira
    lados = 1.13
    pele(q, "Corpo", [deitada(y, a, a, a, z=z, n=12) for y, a, z in ((1.95, 0.64, -0.62), (2.38, 0.5, -0.78), (2.86, 0.42, -0.86))], ROXO)
    coleira_de_ouro(q, "Corpo", (0, 2.52, -0.81), (-8, 0, 0), 0.5)
    for s in (-1, 1):
        base, topo = Vector((s * 0.6, 1.72, -0.86)), Vector((s * 1.07, 2.2, -1.2))
        eixo = (topo - base).normalized()
        ax, n, dn = axes(tuple(eixo))
        pele(q, "Corpo", [[tuple(base + (topo - base) * t + (ax * math.cos(a) - dn * math.sin(a)) * r) for a in (2 * math.pi * i / 11 for i in range(11))] for t, r in ((0.0, 0.56), (0.5, 0.47), (1.0, 0.38))], ROXO)
        coleira_de_ouro(q, "Corpo", tuple(base + (topo - base) * 0.62), (-24, 0, -s * 34), 0.46)

    # as patas de urso
    fp = [(0.0, 0.3, 0.4, 0.25), (0.11, 0.36, 0.48, 0.3), (0.3, 0.33, 0.38, 0.29), (0.5, 0.28, 0.28, 0.28), (0.85, 0.33, 0.34, 0.35), (1.25, 0.36, 0.38, 0.4)]
    for s, lado in ((-1, "E"), (1, "D")):
        m.junta("PataF" + lado, (s * 0.72, 1.2, -0.62))
        pata(q, m, "PataF" + lado, s * 0.74, -0.68, fp, ROXO, meia=2, meia_cor=LILAS, dedos=ROXO2, dx=-s * 0.03, dz=0.06, n=9, risco=3)
        m.junta("PataT" + lado, (s * 0.6, 1.16, 0.9))
        pata(q, m, "PataT" + lado, s * 0.64, 0.86, fp, ROXO, meia=2, meia_cor=LILAS, dx=-s * 0.06, dz=0.04, n=9)
    # o rabo, com a chaminha acesa na ponta
    m.junta("Rabo", (0, 1.76, 1.4), (0, 1, 0))
    linha, rs = curve([(0, 1.7, 1.28), (0, 1.94, 1.74), (0, 2.38, 1.96), (0, 2.82, 1.9)], [0.18, 0.175, 0.14, 0.085], 2)
    q.tube("Rabo", ROXO, linha, rs, segments=6, cap_rings=1)
    m.junta("Solto", (0, 2.8, 1.9))
    q.lathe("Solto", C("FF7A1A"), [(0.0, -0.1), (0.16, 0.0), (0.23, 0.15), (0.18, 0.35), (0.08, 0.55), (0.0, 0.7)], segments=7, pos=(0, 2.82, 1.9), rot=(-8, 0, 0), material="Neon")
    q.lathe("Solto", C("FFE14D"), [(0.0, -0.06), (0.12, 0.05), (0.13, 0.17), (0.0, 0.45)], segments=6, pos=(0, 2.8, 1.77), rot=(-8, 0, 0), material="Neon")

    m.junta("Cabeca", (0, 2.84, -0.86))
    cabeca_de(q, m, "", 0, 3.33, -0.94, 1.2, "brava")
    m.junta("CabecaE", (-1.07, 2.18, -1.19))
    cabeca_de(q, m, "E", -lados, 2.5, -1.32, 1.02, "sono")
    m.junta("CabecaD", (1.07, 2.18, -1.19))
    cabeca_de(q, m, "D", lados, 2.5, -1.32, 1.02, "boba")
    PONTOS[nome] = {"boca": (0, 2.93, -2.06), "ombro": 2.3, "solto": ("Rabo", "X", 25), "bocas": {"Boca": (0, 2.93, -2.06), "BocaE": (-1.13, 2.16, -2.28), "BocaD": (1.13, 2.16, -2.28)}}
    return m


# ------------------------------------------------------------------------------------------------------------------------ as peças soltas

PANO, PAPELAO, PAPELAO2, PAPELAO3, FITA = C("FFFDF8"), C("DDA468"), C("B87C45"), C("F0C48E"), C("F2DDA4")


CORACAO = ((0.0, -1.0), (0.5, -0.48), (0.92, 0.06), (0.98, 0.45), (0.74, 0.8), (0.36, 0.84), (0.0, 0.5))  # a metade direita, do bico ao meio do alto


def pano_calca():
    """O troféu: o pedaço de samba-canção de corações que ficou no dente. A origem é onde ele morde."""
    m = Peca("PanoCalca", 300, view=(-0.5, 0.15, -1.4))
    q = Q(m)
    linhas = [(0.1, 0.13, 0.02), (-0.1, 0.25, 0.05), (-0.46, 0.56, 0.1), (-0.86, 0.7, 0.125), (-1.2, 0.735, 0.115)]
    rasgo = (0.12, -0.17, 0.2, -0.12, 0.14, -0.2, 0.08)
    col = 6

    def ponto(i, j):
        y, w, onda = linhas[i]
        u = 2 * j / col - 1
        return Vector((w * u + 0.05 * (i / 4) ** 2, y + (rasgo[j] if i == 4 else 0.05 * abs(u) if i else 0.0), onda * math.sin(j * 1.75 + i * 0.4)))
    grade = [[ponto(i, j) for j in range(col + 1)] for i in range(5)]
    q.aberta("Pano", PANO, shape_pano, frente=[[tuple(p) for p in l] for l in grade], grossura=0.05)
    q.aberta("Pano", PANO, shape_retalho, frente=[[(p.x, p.y, p.z + 0.05) for p in l] for l in grade], para=(0, 0, 1))

    def no_pano(j, i, lado):
        # o ponto do pano entre as linhas da grade, um tiquinho para fora
        a, b = min(max(int(j), 0), col - 1), min(max(int(i), 0), 3)
        s_, t = j - a, i - b
        p00, p01, p10, p11 = grade[b][a], grade[b][a + 1], grade[b + 1][a], grade[b + 1][a + 1]
        p = (p00 * (1 - s_) + p01 * s_) * (1 - t) + (p10 * (1 - s_) + p11 * s_) * t
        n = ((p01 - p00) * (1 - t) + (p11 - p10) * t).cross((p10 - p00) * (1 - s_) + (p11 - p01) * s_).normalized()
        n = n if n.z * lado > 0 else -n
        return tuple(p + n * 0.008 + Vector((0, 0, 0.05 if lado > 0 else 0)))
    # os corações: o meio de cada um fica numa dobra do pano, e cada metade deita de um lado dela
    for j, i, tam, lado in ((1, 3.05, 0.17, -1), (2, 2.15, 0.15, -1), (3, 3.2, 0.18, -1), (4, 2.2, 0.16, -1), (5, 3.1, 0.18, -1), (3, 1.3, 0.09, -1), (1, 2.9, 0.17, 1), (3, 2.3, 0.16, 1), (5, 2.95, 0.18, 1)):
        t = i - int(i)
        larg = 2 * (linhas[int(i)][1] * (1 - t) + linhas[int(i) + 1][1] * t) / col
        alto = linhas[int(i)][0] - linhas[int(i) + 1][0]
        volta = CORACAO + tuple((-x, y) for x, y in CORACAO[-2:0:-1])
        pele(q, "Pano", [[no_pano(j + x * tam / larg, i - y * tam / alto, lado) for x, y in volta]], VERMELHO, pontas=(None, no_pano(j, i, lado)), centros=[(0, -0.7, -lado * 5.0)])
    return m


def osso_cao():
    """O osso de brinquedo, deitado em X, a origem no meio."""
    m = Peca("OssoCao", 200, view=(-0.4, 0.7, -1.3))
    q = Q(m)
    q.aberta("Osso", BRANCO, shape_aneis, aneis=[[(x, 0.17 * math.cos(2 * math.pi * (i + 0.5) / 8), 0.16 * math.sin(2 * math.pi * (i + 0.5) / 8)) for i in range(8)] for x in (-0.55, 0.55)])
    for s in (-1, 1):
        for t in (-1, 1):
            # a bola, aberta por baixo: a boca dela fica dentro do cano
            aneis = voltas([(0, y, 0) for y in (-0.205, -0.03, 0.15)], (0.1, 0.24, 0.183), 8)
            pele(Q(q, (s * 0.56, t * 0.17, 0), aim((s * 0.8, t * 0.6, 0))), "Osso", aneis, BRANCO, pontas=(None, (0, 0.24, 0)))
    return m


def caixa_pet():
    """A caixa em que ele chega: papelão, os furos de ar em forma de pata, fita adesiva torta e um laço vermelho. TampaE e TampaD abrem para fora."""
    m = Peca("CaixaPet", 700, view=(-0.8, 0.75, -1.3))
    m.spin("TampaE", (-2.2, 4.34, 0), (0, 0, 1))
    m.spin("TampaD", (2.2, 4.34, 0), (0, 0, 1))
    q = Q(m)
    quina = lambda w, y, r=0.16: [(x, y, z) for x, z in ret(w, w, r, 1)]
    pele(q, "Caixa", [quina(4.34, 0.0), quina(4.4, 0.12), quina(4.4, 4.27)], PAPELAO, pontas=((0, 0, 0), None))  # com o fundo: ela cai do céu
    pele(q, "Caixa", [quina(4.4, 4.27), quina(4.12, 4.27, 0.1)], PAPELAO3, centros=[(0, 0, 0)] * 2)
    # por dentro: as paredes viradas para o meio e o fundo
    q.aberta("Caixa", PAPELAO2, shape_aneis, aneis=[quina(4.12, 4.27, 0.1), quina(4.12, 0.14, 0.1)], dentro=True)
    q.aberta("Caixa", PAPELAO2, shape_retalho, frente=[[(-2.05, 0.14, -2.05), (2.05, 0.14, -2.05)], [(-2.05, 0.14, 2.05), (2.05, 0.14, 2.05)]], para=(0, 1, 0))
    # os furos de ar, em forma de pata, com o corte claro do papelão na beirada de baixo
    for s in (-1, 1):
        f = Q(q, (s * 2.2, 2.3, 0.0), (0, -s * 90, 0))
        for x, y, r, n, o in ((0, -0.2, 0.52, 12, 0.82), (-0.62, 0.42, 0.21, 8, 1.2), (-0.22, 0.72, 0.22, 8, 1.2), (0.22, 0.72, 0.22, 8, 1.2), (0.62, 0.42, 0.21, 8, 1.2)):
            f.aberta("Caixa", PAPELAO3, shape_figura, pos=(x, y - 0.035, 0), pontos=roda(r * 1.03, n, oval=o), alto=0.012, beira=False)
            f.aberta("Caixa", C("5A3A22"), shape_figura, pos=(x, y, 0), pontos=roda(r, n, oval=o), alto=0.024, beira=False)
    # as abas, e a fita torta que ficou grudada numa delas
    for s, label in ((-1, "TampaE"), (1, "TampaD")):
        q.box(label, PAPELAO if s < 0 else PAPELAO3, (2.19, 0.13, 4.4), (s * 1.1, 4.335, 0), bevel=0.04)
    f = Q(q, (-0.1, 4.405, -0.25), (0, 5, 0))
    pele(f, "TampaE", [[(-0.28, 0, 2.2), (0.3, 0, 2.3)], [(-0.3, 0.012, 0.0), (0.3, 0.012, 0.0)], [(-0.29, 0.012, -1.93), (0.31, 0.012, -1.93)], [(-0.29, -0.05, -2.0), (0.31, -0.05, -2.0)], [(-0.27, -0.62, -2.01), (0.33, -0.72, -2.01)]], FITA, fecha=False, centros=[(0, -3, 0)] * 5)
    # o remendo de fita no canto de baixo
    q.aberta("Caixa", FITA, shape_retalho, frente=[[(1.35, 0.32, -2.215), (2.12, 1.28, -2.215)], [(1.0, 0.62, -2.215), (1.78, 1.58, -2.215)]], para=(0, 0, -1))
    # as duas setas de "este lado para cima"
    for x in (-1.62, -1.1):
        q.aberta("Caixa", PAPELAO2, shape_figura, pos=(x, 0.95, -2.2), pontos=[(-0.08, -0.4), (0.08, -0.4), (0.08, 0.05), (0.22, 0.05), (0.0, 0.36), (-0.22, 0.05), (-0.08, 0.05)], alto=0.02, beira=False)
    # o laço vermelho na frente: a tira, as duas alças, o nó e as pontas
    fita2 = C("C42531")
    q.aberta("Caixa", VERMELHO, shape_retalho, frente=[[(-0.24, 4.2, -2.225), (0.24, 4.2, -2.225)], [(-0.24, 0.02, -2.225), (0.24, 0.02, -2.225)]], para=(0, 0, -1))
    c = (0.0, 3.05, -2.42)
    for s in (-1, 1):
        ala = [(0.1, 0.1, 0.09, 0.0), (0.42, 0.3, 0.17, 0.08), (0.86, 0.42, 0.2, 0.16), (1.14, 0.3, 0.14, 0.18)]
        pele(q, "Caixa", [[(c[0] + s * x, c[1] + dy + h * math.cos(a), c[2] + d * math.sin(a)) for a in (2 * math.pi * i / 8 for i in range(8))] for x, h, d, dy in ala], VERMELHO, pontas=(None, (c[0] + s * 1.24, c[1] + 0.19, c[2])))
        folha(q, "Caixa", [(s * 0.06, 3.0, -2.38), (s * 0.3, 2.55, -2.36), (s * 0.46, 2.05, -2.32), (s * 0.52, 1.72, -2.3)], [0.1, 0.16, 0.2, 0.21], [0.05, 0.05, 0.04, 0.03], (1, 0.35 * s, 0), fita2, n=6)
    q.sphere("Caixa", fita2, 1.0, pos=(0, 3.06, -2.46), scale=(0.21, 0.2, 0.17), segments=8, rings=5)
    return m


def build():
    return [caramelo(), salsicha(), marombeiro(), agente(), tres_cabecas(), pano_calca(), osso_cao(), caixa_pet()]


if __name__ == "__main__":
    lp.run(build)
