"""O JARDIM DA MADAME, o labirinto de cerca viva do Bairro Nobre (o desenho dele, a grade e o lugar de cada peça: builder/labirinto.py).
Frame das âncoras: chão em y = 0, Pivot na origem, o comprimento no X, a frente para -Z. Medidas: o passo da grade é 10,4 (corredor de 8 e
cerca de 2,4), a cerca tem 6,2 de altura.

A folhagem é feita de tufos (tufos): cada ponto de uma malha simples vira uma bolota com a sombra só dela, e cada bolota é pintada pela luz,
clara em cima e escura embaixo: o volume aparece até na sombra do prédio ao lado.
  SebeReta      um passo de cerca (10,4). As pontas se encaixam como quebra-cabeça: um trecho emenda no outro sem costura, também de costas
  SebeLonga     dois passos (20,8), com outro desenho: a mesma cerca com metade das peças
  SebeFalsa     o trecho que a pessoa atravessa: igual à reta, com a florzinha amarela dos dois lados (a dica)
  SebeQuina     o pilar das quinas e das pontas soltas, de copa redonda
  SebeArco      a entrada: dois pilares e o arco florido (o vão tem 7,5 de largura e 8,6 de altura)
  PodaPombo, PodaGato, PodaCapivara   os bichos podados em cima das quinas, com a máscara de pano amarrada de verdade
  MadameEstatua a poodle esnobe da pracinha do meio (e o pombo que rouba a pérola dela)
  PlacaMadame   a placa pendurada no arco da frente
  CaminhoNobre, CanteiroNobre   o caminho de pedra clara da calçada até o arco e os canteiros dos lados
  QuepePerdido  a piada, em cima de um pilar: o guarda que nunca achou a saída, só com o quepe e os olhos de fora
Rodar: python3 avenida/art/blender/build_all.py Labirinto"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

PASSO, GROSSA, ALTA = 10.4, 2.4, 6.2  # o contrato com o builder/labirinto.py (o test_labirinto.py confere)

TONS = ("FolhaEscura", "Folha", "FolhaClara")
FOLHA = {"FolhaEscura": lp.rgb(50, 134, 68), "Folha": lp.rgb(80, 170, 76), "FolhaClara": lp.rgb(122, 198, 84)}
ROSA, BRANCA, AMARELA = lp.rgb(255, 118, 170), lp.rgb(255, 250, 240), lp.rgb(255, 214, 52)
MIOLO = lp.rgb(255, 226, 150)
OURO, OURO_E = lp.rgb(255, 200, 58), lp.rgb(206, 138, 30)
PANO, OLHO = lp.rgb(44, 42, 58), lp.rgb(255, 250, 240)
VIEW = (0.7, 0.35, -1.4)


REDONDO = "redondo"  # a camada com a normal de cada ponto da folhagem (Folhagem.realize)


class Folhagem(lp.Model):
    """O modelo das folhas: a sombra de cada tufo é a de uma bola, e não a dos poucos triângulos dele (as normais vão no arquivo, como as que
    o alívio do lowpoly já guarda)."""

    def realize(self):
        objects = super().realize()
        gira = lp.ROBLOX_TO_BLENDER.to_3x3()
        for obj in objects:
            mesh = obj.data
            camada = mesh.attributes.get(REDONDO)
            if camada is None:
                continue
            certas = [gira @ Vector(d.vector) for d in camada.data]
            mesh.normals_split_custom_set([tuple(certas[loop.vertex_index].normalized() if certas[loop.vertex_index].length > 0.5
                                                 else mesh.corner_normals[loop.index].vector) for loop in mesh.loops])
            mesh.attributes.remove(mesh.attributes[REDONDO])
        return objects


def junta(m, rotulo, cor, faces, normais=None):
    """Faces soltas ([pontos], já viradas para fora) viram uma forma do modelo, sem o recalc do Model.add. normais: as de cada ponto de cada
    face, para a sombra redonda."""
    bm, verts = bmesh.new(), {}
    camada = bm.verts.layers.float_vector.new(REDONDO)
    for i, pts in enumerate(faces):
        vs = []
        for j, p in enumerate(pts):
            n = normais[i][j] if normais else None
            key = tuple(round(c, 4) for c in p) + (tuple(round(c, 3) for c in n) if n else ())
            if key not in verts:
                verts[key] = bm.verts.new(p)
                if n:
                    verts[key][camada] = n
            if verts[key] not in vs:
                vs.append(verts[key])
        if len(vs) >= 3:
            bm.faces.new(vs)
    mesh = bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(rotulo, cor, "", mesh)


# ------------------------------------------------------------------------------------------------- a folhagem
def tufos(m, pontos, normais, tris, sobe=0.2, afunda=0.17, seed=0, claro=None, chao=None, torto=0.12, simples=(), pula=(), tons=None, macio=0.62):
    """A folhagem miúda em cima de uma malha simples (pontos, normais para fora, triângulos), a dos bichos e dos pompons: cada ponto vira uma
    bolota que sobe `sobe` e cada triângulo vira o vale entre três delas, `afunda` para dentro. claro(p, n): de 0 (sombra) a 2 (sol), o tom da
    bolota. macio: quanto a sombra passa lisa de uma bolota para a outra (0: cada uma com a sua, e o vale vira quina). simples: as bolotas de um
    andar só. Devolve [(pico, normal, tom)], para pendurar as folhinhas."""
    rng = random.Random(seed)
    claro = claro or (lambda p, n: 1.0 + 0.9 * n.y)
    P, N = [Vector(p) for p in pontos], [Vector(n).normalized() for n in normais]
    vales, liso = [], []
    for tri in tris:
        c, n = sum((P[i] for i in tri), Vector()) / 3, sum((N[i] for i in tri), Vector()).normalized()
        lado = Vector([rng.uniform(-1, 1) for _ in range(3)]) * torto
        v = c + (lado - n * lado.dot(n)) - n * (afunda * rng.uniform(0.7, 1.3))
        if chao is not None:
            v.y = max(v.y, chao)
        vales.append(v)
        liso.append(n)
    lados = {}
    for k, tri in enumerate(tris):
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            lados[(a, b)] = k
    roda = {}  # ponto -> [(vale, vale)] dos lados dele, na ordem de fora
    for (a, b), k in lados.items():
        o = lados.get((b, a))
        if o is not None:  # em volta de a: do triângulo do lado direito para o do esquerdo
            roda.setdefault(a, []).append((o, k))
    faces, normas, picos = {0: [], 1: [], 2: []}, {0: [], 1: [], 2: []}, []
    for a, pares in roda.items():
        if a in pula:  # um ponto de fora, só para dar o vale da emenda
            continue
        n = N[a]
        baixa = simples is True or a in simples
        alto = sobe * rng.uniform(0.8, 1.25) * (0.3 if baixa else 1.0)
        pico = P[a] + n * alto + Vector([rng.uniform(-1, 1) * torto * 0.5 for _ in range(3)])
        tom = claro(P[a], n) + rng.uniform(-0.42, 0.42)
        tom = 0 if tom < 0.6 else (1 if tom < 1.5 else 2)
        picos.append((pico, n, tom))

        def fora(p, quanto):
            d = p - P[a]
            d -= n * d.dot(n)
            return (n * (1 - quanto) + d.normalized() * quanto).normalized() if d.length > 1e-6 else n

        def beira(k):
            return (fora(vales[k], 0.62) * (1 - macio) + liso[k] * macio).normalized()

        meio = {k: P[a] + (vales[k] - P[a]) * 0.62 + n * ((alto - (vales[k] - P[a]).dot(n)) * 0.55) for par in pares for k in par}

        def poe(pts, ns):
            cruz = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if cruz.length < 1e-5:
                return
            if cruz.dot(n) < 0:
                pts, ns = pts[::-1], ns[::-1]
            faces[tom].append(pts)
            normas[tom].append(ns)

        for f, g in pares:
            if baixa:
                poe([pico, vales[f], vales[g]], [n, beira(f), beira(g)])
                continue
            poe([pico, meio[f], meio[g]], [n, fora(meio[f], 0.4), fora(meio[g], 0.4)])
            poe([meio[f], vales[f], vales[g]], [fora(meio[f], 0.4), beira(f), beira(g)])
            poe([meio[f], vales[g], meio[g]], [fora(meio[f], 0.4), beira(g), fora(meio[g], 0.4)])
    for tom, lista in faces.items():
        if lista:
            rotulo, cor = tons[tom] if tons else (TONS[tom], FOLHA[TONS[tom]])
            junta(m, rotulo, cor, lista, normas[tom])
    return picos


class Bola:
    """Uma bolota da folhagem: uma esfera de verdade (centro, raio), virada para n; tom: 0 (sombra) a 2 (sol)."""

    def __init__(self, centro, n, raio, tom, grande=True):
        self.c, self.n, self.r, self.tom, self.grande = Vector(centro), Vector(n).normalized(), raio, tom, grande

    @property
    def pico(self):
        return self.c + self.n * self.r

    def tapa(self, q):
        """Se o ponto q está debaixo desta bolota (só vale a metade da frente dela: a de trás não é desenhada)."""
        d = q - self.c
        return d.dot(self.n) > 0.1 * self.r and d.length < self.r * 0.985


def bolas(m, lista, dentro, outras=(), lados=6):
    """A folhagem como as copas das árvores do jogo: cada bolota é um pedaço de esfera, de sombra lisa, que vai do pico até onde entra numa vizinha
    ou no miolo (dentro(p): o ponto está escondido). Onde uma passa na frente da outra o contorno sai redondo sozinho. outras: as que não são
    desenhadas, mas contam (a emenda). Devolve [(pico, normal, tom)], para as folhinhas."""
    faces, normas = {0: [], 1: [], 2: []}, {0: [], 1: [], 2: []}
    todas = list(lista) + list(outras)
    for b in lista:
        perto = [o for o in todas if o is not b and (o.c - b.c).length < o.r + b.r]
        eixo = Vector((0, 1, 0)) if abs(b.n.y) < 0.9 else Vector((1, 0, 0))
        u = (eixo - b.n * eixo.dot(b.n)).normalized()
        v = b.n.cross(u)

        def em(fi, t):
            return b.n * math.cos(fi) + (u * math.cos(t) + v * math.sin(t)) * math.sin(fi)

        def beira(t):
            """Até que ângulo do pico a bolota aparece neste rumo (e mais um tiquinho, para entrar na vizinha)."""
            fi = 0.3
            while fi < 2.2:
                q = b.c + em(fi, t) * b.r
                if q.y < -0.05 or dentro(q) or any(o.tapa(q) for o in perto):
                    break
                fi += 0.06
            return fi + 0.05

        n2 = lados * 2 if b.grande else 7
        gira = (b.c.x * 1.7 + b.c.y * 2.3 + b.c.z) % 1.0
        rumo = [gira + 2 * math.pi * k / n2 for k in range(n2)]
        fim = [beira(t) for t in rumo]
        pico = (b.pico, b.n)
        ponto = lambda fi, t: (b.c + em(fi, t) * b.r, em(fi, t))
        roda = [ponto(f, t) for f, t in zip(fim, rumo)]
        tris = []
        if not b.grande:
            tris = [(pico, roda[k], roda[(k + 1) % n2]) for k in range(n2)]
        else:
            meio = [ponto(0.5 * (fim[2 * k] + 0.5 * (fim[2 * k - 1] + fim[2 * k + 1])) * 0.52 + 0.24 * fim[2 * k], rumo[2 * k]) for k in range(lados)]
            for k in range(lados):
                j = (k + 1) % lados
                a, c, d = roda[2 * k], roda[2 * k + 1], roda[(2 * k + 2) % n2]
                tris += [(pico, meio[k], meio[j]), (meio[k], a, c), (meio[k], c, meio[j]), (meio[j], c, d)]
        for tri in tris:
            pts, ns = [q[0] for q in tri], [q[1] for q in tri]
            cruz = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            if cruz.length < 1e-5:
                continue
            if cruz.dot(ns[0] + ns[1] + ns[2]) < 0:
                pts, ns = pts[::-1], ns[::-1]
            faces[b.tom].append(pts)
            normas[b.tom].append(ns)
    for tom, tudo in faces.items():
        if tudo:
            junta(m, TONS[tom], FOLHA[TONS[tom]], tudo, normas[tom])
    return [(b.pico, b.n, b.tom) for b in lista if b.grande]


def espalha(rng, sorteia, quantas, longe, ja=(), tentos=60):
    """Espalha `quantas` coisas na superfície sem amontoar: a cada vez, das `tentos` sorteadas, fica a mais longe das que já estão lá (melhor
    candidata). sorteia() -> (ponto, resto); longe(p, resto, q, resto_q): a folga entre duas."""
    postas = list(ja)
    novas = []
    for _ in range(quantas):
        melhor, folga = None, -1e9
        for _ in range(tentos):
            c = sorteia()
            f = min((longe(c, q) for q in postas), default=1e9)
            if f > folga:
                melhor, folga = c, f
        postas.append(melhor)
        novas.append(melhor)
    return novas


def raminho(m, tom, onde, normal, tam, rng, folhas=3, abre=0.5):
    """Um raminho que sai da folhagem: folhas de dois triângulos (a dobra no meio), em leque para cima."""
    n = Vector(normal).normalized()
    eixo = Vector((0, 1, 0)) if abs(n.y) < 0.8 else Vector((rng.uniform(-1, 1), 0, rng.uniform(-1, 1)))
    u = (eixo - n * eixo.dot(n)).normalized()
    v = n.cross(u)
    vira, faces = rng.uniform(-0.5, 0.5), []
    for k in range(folhas):
        a = vira + (k - (folhas - 1) / 2) * (1.05 if folhas < 4 else 2 * math.pi / folhas)
        d = (u * math.cos(a) + v * math.sin(a)).normalized()
        lado = n.cross(d)
        t = tam * (1.0 if k == folhas // 2 else 0.82) * rng.uniform(0.92, 1.1)
        pe, bico = Vector(onde) - n * 0.04, Vector(onde) + d * t + n * (t * abre)
        meio = Vector(onde) + d * t * 0.5 + n * (t * abre * 0.35)
        e, f = meio + lado * t * 0.27 + n * t * 0.12, meio - lado * t * 0.27 + n * t * 0.12
        for tri in ([pe, e, bico], [pe, bico, f]):
            if (tri[1] - tri[0]).cross(tri[2] - tri[0]).dot(n) < 0:
                tri.reverse()
            faces.append(tri)
    junta(m, TONS[tom], FOLHA[TONS[tom]], faces)


# a seção da cerca: sobe reta, com uma barriga leve, e fecha numa volta redonda
MEIA, OMBRO, TOPO = 1.08, 4.55, 5.98


def secao(s):
    """(z, y, nz, ny) no ponto s (0 a 1) da volta da cerca, do chão do lado -Z ao chão do lado +Z."""
    arco = [(-MEIA, 0.0)] + [(-MEIA, OMBRO * k / 6) for k in range(1, 7)]
    for k in range(1, 12):
        a = math.pi * k / 12
        arco.append((-MEIA * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), OMBRO + (TOPO - OMBRO) * math.sin(a) ** 0.8))
    arco += [(MEIA, OMBRO * k / 6) for k in range(6, -1, -1)]
    comp = [0.0]
    for p, q in zip(arco, arco[1:]):
        comp.append(comp[-1] + math.dist(p, q))
    alvo = max(0.0, min(1.0, s)) * comp[-1]
    for k in range(len(arco) - 1):
        if comp[k + 1] >= alvo - 1e-9:
            t = (alvo - comp[k]) / (comp[k + 1] - comp[k])
            p, q = arco[k], arco[k + 1]
            z, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            dz, dy = q[0] - p[0], q[1] - p[1]
            n = math.hypot(dz, dy)
            return z, y, -dy / n, dz / n
    return MEIA, 0.0, 1.0, 0.0


VOLTA = 12.55  # o comprimento da volta da seção (studs), para medir distância na superfície aberta
# As bolotas em cima da emenda de dois trechos: (s, raio). Só a ponta +X de cada peça as desenha; a outra ponta já deixa o lugar delas
EMENDA = ((0.07, 1.6), (0.25, 1.75), (0.43, 1.45), (0.6, 1.5), (0.78, 1.7), (0.94, 1.65))
SALTA = 0.42  # quanto o pico de uma bolota grande passa da superfície


def _tom(y, ny, sorte, grande=True):
    t = 0.62 + 0.16 * y + 0.5 * max(0.0, ny) + sorte - (0.0 if grande else 0.7)
    return 0 if t < 0.62 else (1 if t < 1.5 else 2)


def sebe(m, passos, seed, grandes=17, miudas=18, raminhos=15):
    """A cerca de `passos` passos da grade no X, aberta nas pontas: um miolo escuro e as bolotas por cima, as grandes na frente e as miúdas, mais
    escuras, no vão entre elas."""
    rng = random.Random(seed * 7 + 3)
    comp = PASSO * passos

    def posta(x, sv, raio, grande=True, sorte=0.0):
        z, y, nz, ny = secao(sv)
        n = Vector((0, ny, nz))
        raio = min(raio, 1.5) if ny > 0.55 else raio  # em cima ela é mais estreita: não vira cogumelo
        return Bola(Vector((x, y, z)) + n * ((SALTA if grande else 0.12) - raio), n, raio, _tom(y, ny, sorte, grande), grande)

    def longe(a, b):
        return math.hypot(a[0] - b[0], (a[1] - b[1]) * VOLTA) - 0.6 * (a[2] + b[2])

    meu = [(comp / 2, sv, r) for sv, r in EMENDA]
    dele = [(-comp / 2, sv, r) for sv, r in EMENDA]
    g = espalha(rng, lambda: (rng.uniform(-comp / 2 + 0.9, comp / 2 - 0.9), rng.uniform(0.05, 0.95), rng.uniform(1.5, 1.85)), grandes * passos - len(EMENDA), longe, meu + dele)
    p = espalha(rng, lambda: (rng.uniform(-comp / 2 + 0.3, comp / 2 - 0.3), rng.uniform(0.03, 0.97), rng.uniform(1.2, 1.4)), miudas * passos, longe, meu + dele + g)
    lista = [posta(*q, True, rng.uniform(-0.22, 0.22)) for q in meu + g] + [posta(*q, False, rng.uniform(-0.2, 0.2)) for q in p]
    picos = bolas(m, lista, lambda q: abs(q.x) <= comp / 2 and abs(q.z) < 0.66 and q.y < 5.0 - 0.5 * abs(q.z), [posta(*q) for q in dele])
    # o miolo, que tapa as frestas
    perfil = [(-0.72, 0.0), (-0.72, 4.5), (0.0, 5.15), (0.72, 4.5), (0.72, 0.0)]
    faces = []
    for (z0, y0), (z1, y1) in zip(perfil, perfil[1:]):
        quad = [Vector((-comp / 2, y0, z0)), Vector((comp / 2, y0, z0)), Vector((comp / 2, y1, z1)), Vector((-comp / 2, y1, z1))]
        fora = Vector((0, (y0 + y1) / 2 - 2.6, (z0 + z1) / 2))
        faces.append(quad if (quad[1] - quad[0]).cross(quad[2] - quad[0]).dot(fora) > 0 else quad[::-1])
    junta(m, "FolhaEscura", FOLHA["FolhaEscura"], faces)
    enfeita(m, picos, rng, raminhos * passos, 1.6)
    return lista


def tronco(m, caminho, raios, seed, grandes, miudas, copa=False, raio=(1.25, 1.5), claro=0.0, segmentos=6):
    """A mesma folhagem em volta de um caminho (o pilar em pé, o arco): (as bolotas, os picos). copa: fecha a ponta de cima com uma bola redonda."""
    rng = random.Random(seed * 13 + 5)
    C = [Vector(p) for p in caminho]
    soma = [0.0]
    for p, q in zip(C, C[1:]):
        soma.append(soma[-1] + (q - p).length)

    def eixo(t):
        """(ponto, direção, raio) a `t` studs do começo do caminho."""
        t = max(0.0, min(soma[-1], t))
        k = max(0, min(len(C) - 2, next((i for i in range(len(C) - 1) if soma[i + 1] >= t), len(C) - 2)))
        f = (t - soma[k]) / (soma[k + 1] - soma[k])
        return C[k].lerp(C[k + 1], f), (C[k + 1] - C[k]).normalized(), raios[k] + (raios[k + 1] - raios[k]) * f

    def sorteia(grande):
        def uma():
            c, d, r = eixo(rng.uniform(0.0, soma[-1]))
            u = Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((1, 0, 0))
            v = d.cross(u)
            a = rng.uniform(0, 2 * math.pi)
            n = u * math.cos(a) + v * math.sin(a)
            return c + n * r, n, rng.uniform(*raio) * (1.0 if grande else 0.78)
        return uma

    def longe(a, b):
        return (a[0] - b[0]).length - 0.55 * (a[2] + b[2])

    ja = []
    if copa:  # a bola do topo
        ja = [(C[-1] + Vector((0, raios[-1] * 0.85, 0)), Vector((0, 1, 0)), raio[1])]
    g = ja + espalha(rng, sorteia(True), grandes - len(ja), longe, ja)
    p = espalha(rng, sorteia(False), miudas, longe, g)

    def posta(ponto, n, r, grande):
        y = ponto.y
        t = 0.62 + (0.16 - claro) * y + 0.5 * max(0.0, n.y) + rng.uniform(-0.22, 0.22) - (0.0 if grande else 0.7)
        return Bola(ponto + n * ((0.36 if grande else 0.1) - r), n, r, 0 if t < 0.62 else (1 if t < 1.5 else 2), grande)

    def dentro(q):
        for a, b, ra, rb in zip(C, C[1:], raios, raios[1:]):
            f = max(0.0, min(1.0, (q - a).dot(b - a) / (b - a).length_squared))
            if (q - a.lerp(b, f)).length < 0.6 * (ra + (rb - ra) * f):
                return True
        return False

    lista = [posta(*q, True) for q in g] + [posta(*q, False) for q in p]
    picos = bolas(m, lista, dentro)
    m.tube("FolhaEscura", FOLHA["FolhaEscura"], C, [r * 0.7 for r in raios], segmentos, 1 if copa else 0)
    return lista, picos


def pele(lista, x, y, lado):
    """(ponto, normal) da folhagem em (x, y), do lado de quem olha (-1 = -Z): onde uma flor pousa."""
    ponto, normal = Vector((x, y, lado * 0.9)), Vector((0, 0, lado))
    for b in lista:
        sobra = b.r ** 2 - (x - b.c.x) ** 2 - (y - b.c.y) ** 2
        if sobra > 0 and (b.c.z + lado * math.sqrt(sobra) - ponto.z) * lado > 0:
            ponto = Vector((x, y, b.c.z + lado * math.sqrt(sobra)))
            normal = (ponto - b.c).normalized()
    return ponto, normal


def enfeita(m, picos, rng, quantos, chao=0.0, tam=0.74, longe=1.9, cota=0.4):
    """Os raminhos que saem do meio das bolotas, longe um do outro: `cota` deles em cima (quebram a linha do topo) e o resto nas paredes."""
    picos = list(picos)
    rng.shuffle(picos)
    usados = []
    for alto in (True, False):
        for pico, n, tom in picos:
            if len(usados) >= (quantos * cota if alto else quantos):
                break
            if (n.y > 0.45) != alto or pico.y < chao or any((pico - q).length < longe for q in usados):
                continue
            usados.append(pico)
            t = Vector([rng.uniform(-1, 1) for _ in range(3)])
            t = (t - n * t.dot(n)).normalized() * tam * 0.55  # do lado do pico, onde a bolota desce para o vale
            raminho(m, 2 if tom < 2 else 1, pico + t - n * 0.13, (n + t * 0.5 + Vector((0, 0.25, 0))).normalized(), tam, rng, 3, 0.6 if alto else 0.45)


def _normal(pontos, t):
    a, b, c = (Vector(pontos[i]) for i in t)
    return (b - a).cross(c - a)


def flor(m, cor, onde, normal, r, rotulo="Flor", dupla=False, gira=0.0, miolo=MIOLO):
    """Florzinha de cinco pétalas redondas (um leque de 10 triângulos em cuia) com o miolo saltado."""
    n = Vector(normal).normalized()
    eixo = Vector((0, 1, 0)) if abs(n.y) < 0.9 else Vector((1, 0, 0))
    u = (eixo - n * eixo.dot(n)).normalized()
    v = n.cross(u)

    def leque(raio, alto, vira, cuia, c, nome, lados=10, funda=0.62):
        centro, faces = Vector(onde) + n * alto, []
        roda = []
        for k in range(lados):
            a = vira + 2 * math.pi * k / lados
            q = raio * (1.0 if k % 2 == 0 or funda == 1 else funda)
            roda.append(Vector(onde) + (u * math.cos(a) + v * math.sin(a)) * q + n * (alto + cuia * (1 if k % 2 == 0 else 0.4)))
        for k in range(lados):
            tri = [centro, roda[k], roda[(k + 1) % lados]]
            if (tri[1] - tri[0]).cross(tri[2] - tri[0]).dot(n) < 0:
                tri.reverse()
            faces.append(tri)
        junta(m, nome, c, faces)

    leque(r, 0.1, gira, r * 0.18, cor, rotulo)
    if dupla:
        leque(r * 0.62, 0.1 + r * 0.16, gira + math.pi / 5, r * 0.2, cor, rotulo)
    leque(r * 0.26, 0.1 + r * (0.42 if dupla else 0.24), gira, -r * 0.16, miolo, "Miolo", 5, 1)


def cerca(nome, passos, seed, flores=(), amarela=()):
    m = Folhagem(nome, limit=LIMITES[nome], view=VIEW, sharp=lp.ORGANIC_ANGLE)
    lista = sebe(m, passos, seed)

    def pousa(cor, lado, x, y, r, *resto, **kw):
        onde, n = pele(lista, x, y, lado)
        flor(m, cor, onde - n * 0.04, n + Vector((0, 0, lado * 0.5)), r, *resto, gira=x, **kw)

    for lado, x, y, cor in flores:
        pousa(cor, lado, x, y, 0.36)
    for lado, x, y, r in amarela:
        pousa(AMARELA, lado, x, y, r, "FlorAmarela", miolo=lp.rgb(240, 140, 40))
    m.pivot()
    return m


def tubao(m, caminho, raios, seed, colunas=6, dois=0.4, gira=0.0, fecha=(False, True), sobe=0.24, afunda=0.2, chao=0.0, claro=None, torto=0.12,
          tons=None):
    """Um tubo de folhagem ao longo de `caminho` ([(x, y, z)], um anel de bolotas em cada ponto). fecha: se cada ponta termina numa bolota (a do
    chão fica aberta). dois: a parte das bolotas que ganha o segundo andar."""
    rng = random.Random(seed * 13 + 5)
    C = [Vector(p) for p in caminho]
    dirs = [(C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized() for i in range(len(C))]
    u = Vector((0, 0, 1)) if abs(dirs[0].z) < 0.8 else Vector((1, 0, 0))
    pontos, normais, tris, fora = [], [], [], set()
    pontas = [C[0] - dirs[0] * (raios[0] * (0.8 if fecha[0] else 1.2)), C[-1] + dirs[-1] * (raios[-1] * (0.8 if fecha[1] else 1.2))]
    aneis = []
    if not fecha[0]:
        aneis.append((pontas[0], dirs[0], raios[0], True))
    aneis += [(c, d, r, False) for c, d, r in zip(C, dirs, raios)]
    if not fecha[1]:
        aneis.append((pontas[1], dirs[-1], raios[-1], True))
    for i, (c, d, r, some) in enumerate(aneis):
        a, b = (u - d * u.dot(d)).normalized(), None
        b = d.cross(a)
        for k in range(colunas):
            t = gira + 2 * math.pi * (k + 0.5 * (i % 2)) / colunas + (0 if some else rng.uniform(-0.12, 0.12))
            n = a * math.cos(t) + b * math.sin(t)
            if some:
                fora.add(len(pontos))
            pontos.append(c + n * r + d * (0 if some else rng.uniform(-0.12, 0.12)))
            anterior, seguinte = aneis[max(i - 1, 0)][2], aneis[min(i + 1, len(aneis) - 1)][2]
            normais.append((n + d * (anterior - seguinte) * 0.45).normalized())
    for i in range(len(aneis) - 1):
        for k in range(colunas):
            j = (k + 1) % colunas
            p, q, r, t = i * colunas + k, i * colunas + j, (i + 1) * colunas + k, (i + 1) * colunas + j
            tris += [(p, q, r), (q, t, r)] if i % 2 == 0 else [(p, t, r), (p, q, t)]
    for lado, base in ((0, 0), (1, (len(aneis) - 1) * colunas)):
        if fecha[lado]:
            pontos.append(pontas[lado])
            normais.append(dirs[-1] if lado else -dirs[0])
            tris += [(base + k, base + (k + 1) % colunas, len(pontos) - 1) for k in range(colunas)]
    simples = {i for i in range(len(pontos)) if rng.random() > dois}
    claro = claro or (lambda p, n: 0.5 + 0.17 * p.y + 0.55 * max(0.0, n.y))
    return tufos(m, pontos, normais, tris, sobe, afunda, seed, claro, chao, torto, simples=simples, pula=fora, tons=tons)


def quina():
    """O pilar redondo das quinas e das pontas soltas: um palmo mais alto e mais gordo que a cerca, de copa redonda."""
    m = Folhagem("SebeQuina", limit=LIMITES["SebeQuina"], view=VIEW, sharp=lp.ORGANIC_ANGLE)
    lista, picos = tronco(m, [(0, 0.0, 0), (0, 4.4, 0), (0, 5.25, 0)], [1.36, 1.38, 1.05], 31, 17, 12, True)
    enfeita(m, picos, random.Random(8), 9, 1.4, 0.7, 1.7, 0.45)
    onde, n = pele(lista, -0.5, 3.9, -1)
    flor(m, ROSA, onde - n * 0.04, n, 0.36, gira=0.4)
    m.pivot()
    return m


def arco():
    """A entrada: dois pilares e o arco numa peça só, com as rosas subindo por um lado e descendo pelo outro."""
    m = Folhagem("SebeArco", limit=LIMITES["SebeArco"], view=(0.35, 0.12, -1.5), sharp=lp.ORGANIC_ANGLE)
    X, Y, B = 5.2, 7.0, 3.7  # o pilar, onde a curva começa e a altura dela
    caminho = [(-X, y, 0) for y in (0.0, 1.95, 3.3, 4.65, 5.9)]
    n = 11
    caminho += [(-X * math.copysign(abs(math.cos(math.pi * k / n)) ** 0.9, math.cos(math.pi * k / n)), Y + B * math.sin(math.pi * k / n), 0) for k in range(n + 1)]
    caminho += [(X, y, 0) for y in (5.9, 4.65, 3.3, 1.95, 0.0)]
    raios = [1.42, 1.4, 1.36, 1.34, 1.36] + [1.4 + 0.16 * math.sin(math.pi * k / n) for k in range(n + 1)] + [1.36, 1.34, 1.36, 1.4, 1.42]
    lista, picos = tronco(m, caminho[::2], raios[::2], 41, 46, 36, claro=0.08, segmentos=5)
    enfeita(m, picos, random.Random(4), 18, 1.4, 0.8, 2.1, 0.4)
    rng = random.Random(12)
    for lado in (-1, 1):  # as rosas em cachos, dos dois lados
        for x, y, r, cor in ((-5.8, 2.1, 0.62, ROSA), (-4.75, 3.0, 0.5, BRANCA), (-5.5, 5.2, 0.78, ROSA), (-5.0, 7.3, 0.6, BRANCA), (-4.3, 8.7, 0.9, ROSA),
                             (-2.9, 9.95, 0.62, BRANCA), (-1.5, 10.5, 0.9, ROSA), (0.1, 10.9, 0.62, BRANCA), (1.7, 10.4, 0.88, ROSA), (3.1, 9.8, 0.62, BRANCA),
                             (4.4, 8.6, 0.9, ROSA), (5.1, 7.2, 0.58, BRANCA), (5.6, 5.0, 0.78, ROSA), (4.7, 3.6, 0.5, BRANCA), (5.7, 2.2, 0.62, ROSA)):
            onde, n = pele(lista, x * -lado, y, lado)
            flor(m, cor, onde - n * 0.05, n * 0.7 + Vector((rng.uniform(-0.3, 0.3), 0.18, lado)), r, dupla=cor is ROSA, gira=x)
    m.pivot()
    return m


def massa(formas, faces, voxel=0.2):
    """A união de elipsoides (centro, raios, giro) numa casca só de uns `faces` triângulos: (pontos, normais, triângulos) para os tufos."""
    bm = bmesh.new()
    for centro, raios, *giro in formas:
        t = bmesh.new()
        bmesh.ops.create_icosphere(t, subdivisions=3, radius=1.0)
        bmesh.ops.transform(t, matrix=lp.place(centro, giro[0] if giro else (0, 0, 0), raios), verts=t.verts)
        mesh = bpy.data.meshes.new("tmp")
        t.to_mesh(mesh)
        t.free()
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.new("massa")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("massa", mesh)
    bpy.context.scene.collection.objects.link(obj)
    junta_mod = obj.modifiers.new("junta", "REMESH")
    junta_mod.mode, junta_mod.voxel_size = "VOXEL", voxel
    alisa = obj.modifiers.new("alisa", "SMOOTH")
    alisa.factor, alisa.iterations = 0.5, 3
    grosso = len(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) * 2
    poda = obj.modifiers.new("poda", "DECIMATE")
    poda.ratio = faces / grosso
    pronto = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    bm = bmesh.new()
    bm.from_mesh(pronto)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    bm.verts.index_update()
    out = [v.co.copy() for v in bm.verts], [v.normal.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return out


def mascara(m, centro, raios, alto, gordo, olhos=0.42, olha=(0.0, -0.1), no=1, aberto=0.86):
    """A máscara de pano amarrada na cabeça podada, de frente para -Z: a faixa, os olhos, a pálpebra de quem está aprontando e o nó atrás."""
    (x, y, z), (rx, ry, rz) = centro, raios
    m.sphere("Pano", PANO, 1.0, (x, y, z), scale=(rx * 1.05, alto, rz * 1.05), segments=12, rings=5)
    for lado in (-1, 1):
        e = gordo
        ox, oz = x + lado * olhos * rx, z - rz * aberto
        gira = lado * 16
        m.sphere("Olho", OLHO, 1.0, (ox, y, oz), (0, gira, 0), (e, e * 1.05, e * 0.55), segments=9, rings=5)
        m.sphere("Pano", PANO, 1.0, (ox + olha[0] * e, y + olha[1] * e, oz - e * 0.4), scale=(e * 0.5, e * 0.6, e * 0.3), segments=8, rings=4)
        m.sphere("Pano", PANO, 1.0, (ox, y + e * 0.95, oz), (0, 0, lado * -14), (e * 1.12, e * 0.48, e * 0.68), segments=8, rings=4)
    nx, nz = x + no * rx * 0.82, z + rz * 0.68  # o nó, atrás e de lado, com as duas pontas caídas
    m.sphere("Pano", PANO, 0.2 * rx + 0.05, (nx, y, nz), segments=7, rings=5)
    for desce, comp, abre in ((-0.35, 0.56, 0.7), (-0.72, 0.5, 0.3)):
        p0, p1 = Vector((nx, y, nz)), Vector((nx + no * comp * rx * abre, y + desce * rx, nz + comp * rx * 0.8))
        m.tube("Pano", PANO, [p0, (p0 + p1) / 2 + Vector((0, 0.1 * rx, 0)), p1], [0.08 * rx, 0.14 * rx, 0.11 * rx], 5, 1)


def claro_do_bicho(p, n):
    return 1.42 + 0.85 * n.y  # um tom acima da cerca: o bicho aparece de longe


def pombo():
    """O pombo gordo, de peito estufado, com o bico de ouro. Fica em cima da quina (a base em y = 0)."""
    m = Folhagem("PodaPombo", limit=LIMITES["PodaPombo"], view=(0.8, 0.25, -1.4), sharp=lp.ORGANIC_ANGLE)
    corpo = massa([((0, 1.35, 0.1), (1.5, 1.45, 1.62)), ((0, 1.75, -0.65), (1.12, 1.15, 1.0)), ((0, 2.75, -0.62), (0.72, 0.9, 0.7)),
                   ((0, 3.55, -0.72), (0.98, 0.9, 0.95)), ((0, 1.6, 1.9), (0.85, 0.36, 1.05), (24, 0, 0))], 150)
    tufos(m, *corpo, 0.16, 0.12, 3, claro_do_bicho, torto=0.05, simples=True)
    for lado in (-1, 1):  # as asas, mais claras, fechadas do lado
        asa = massa([((lado * 1.42, 1.55, 0.5), (0.42, 0.85, 1.25), (24, lado * 10, 0))], 36)
        tufos(m, *asa, 0.13, 0.1, 5 + lado, lambda p, n: 1.7 + 0.5 * n.y, torto=0.05, simples=True)
    m.add("Bico", OURO, lp.shape_cylinder, lp.place((0, 3.38, -1.86), (-97, 0, 0)), "", length=0.85, radius=0.36, radius2=0.05, segments=7)
    m.sphere("Bico", OLHO, 0.24, (0, 3.6, -1.62), scale=(1.5, 0.75, 0.8), segments=7, rings=4)
    mascara(m, (0, 3.72, -0.72), (1.16, 1.1, 1.12), 0.52, 0.4)
    m.pivot()
    return m


def gato():
    """O gato sentado, de rabo em pé (um ponto de interrogação) e o nariz de quem não viu nada."""
    m = Folhagem("PodaGato", limit=LIMITES["PodaGato"], view=(0.8, 0.25, -1.4), sharp=lp.ORGANIC_ANGLE)
    corpo = massa([((0, 1.15, 0.35), (1.6, 1.3, 1.5)), ((0, 2.1, 0.0), (1.2, 1.35, 1.1)), ((0, 3.55, -0.35), (1.3, 1.08, 1.12)),
                   ((-0.5, 0.75, -0.95), (0.4, 0.95, 0.42)), ((0.5, 0.75, -0.95), (0.4, 0.95, 0.42)),
                   ((0, 3.2, -1.18), (0.62, 0.4, 0.4))], 176)
    tufos(m, *corpo, 0.15, 0.12, 7, claro_do_bicho, torto=0.05, simples=True)
    for lado in (-1, 1):
        m.add("Folha", FOLHA["Folha"], lp.shape_cylinder, lp.place((lado * 0.8, 4.72, -0.3), (0, 0, lado * -16)), "", length=1.15, radius=0.52, radius2=0.06, segments=6)
        m.add("Orelha", ROSA, lp.shape_cylinder, lp.place((lado * 0.79, 4.62, -0.5), (0, 0, lado * -16)), "", length=0.75, radius=0.32, radius2=0.04, segments=5)
    tubao(m, [(1.0, 0.5, 1.35), (1.7, 0.95, 1.6), (1.95, 2.0, 1.65), (1.7, 3.0, 1.6), (2.0, 3.85, 1.55), (2.75, 3.95, 1.5)], [0.55, 0.56, 0.54, 0.54, 0.56, 0.52], 9, 5,
          0.0, 0, (True, True), 0.16, 0.05, None, claro_do_bicho, 0.03)
    m.sphere("Orelha", ROSA, 0.2, (0, 3.42, -1.62), scale=(1.3, 0.8, 0.8), segments=7, rings=4)
    mascara(m, (0, 3.78, -0.35), (1.42, 1.2, 1.24), 0.54, 0.44, 0.44, no=-1)
    m.pivot()
    return m


def capivara():
    """A capivara sentada, focinho quadrado e a laranja equilibrada na cabeça."""
    m = Folhagem("PodaCapivara", limit=LIMITES["PodaCapivara"], view=(0.8, 0.25, -1.4), sharp=lp.ORGANIC_ANGLE)
    corpo = massa([((0, 1.25, 0.45), (1.55, 1.35, 1.6)), ((0, 1.95, -0.15), (1.2, 1.35, 1.15)), ((0, 3.35, -0.45), (1.08, 0.98, 1.1)),
                   ((0, 3.05, -1.35), (0.86, 0.74, 0.85)), ((0, 2.95, -1.75), (0.78, 0.66, 0.6)), ((-0.62, 0.65, -0.95), (0.42, 0.85, 0.45)),
                   ((0.62, 0.65, -0.95), (0.42, 0.85, 0.45)), ((-0.85, 4.15, 0.05), (0.3, 0.32, 0.22)), ((0.85, 4.15, 0.05), (0.3, 0.32, 0.22))], 190)
    tufos(m, *corpo, 0.15, 0.12, 13, claro_do_bicho, torto=0.05, simples=True)
    for lado in (-1, 1):
        m.sphere("Pano", PANO, 0.13, (lado * 0.3, 3.3, -2.32), scale=(1, 1.3, 0.6), segments=6, rings=3)
    m.sphere("Laranja", lp.rgb(255, 150, 40), 0.52, (0.05, 4.78, -0.4), scale=(1, 0.92, 1), segments=10, rings=6)
    raminho(m, 2, (0.05, 5.22, -0.4), (0.3, 1, -0.2), 0.62, random.Random(3), 2, 0.5)
    mascara(m, (0, 3.62, -0.55), (1.2, 1.05, 1.22), 0.5, 0.38, 0.5, aberto=0.8)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- a Madame, a placa e o jardim da frente
MARMORE, MARMORE_S, MARMORE_L = lp.rgb(242, 234, 226), lp.rgb(214, 202, 204), lp.rgb(255, 250, 244)
CACHO = (("MarmoreSombra", MARMORE_S), ("Marmore", MARMORE), ("MarmoreClaro", MARMORE_L))
VELUDO, VELUDO_E = lp.rgb(240, 92, 150), lp.rgb(190, 56, 116)
PEDRA, PEDRA_R, PEDRA_S = lp.rgb(246, 236, 212), lp.rgb(240, 214, 196), lp.rgb(214, 198, 172)
TERRA = lp.rgb(120, 84, 62)


def pompom(m, centro, raios, seed, tons=CACHO, relevo=0.13, claro=None, liso=False):
    """O pompom da poodle (ou a bola de folha do canteiro): doze cachos redondos numa bola. liso: os pequenos, de um andar só."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bm.verts.ensure_lookup_table()
    pontos, normais = [v.co.copy() for v in bm.verts], [v.co.copy() for v in bm.verts]
    tris = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    onde = lp.place(centro, (0, 0, 0), raios)
    media = sum(raios) / 3
    return tufos(m, [onde @ p for p in pontos], normais, tris, relevo * media, relevo * 0.4 * media, seed, claro or (lambda p, n: 1.25 + 0.8 * n.y),
                 None, 0.05 * media, simples=liso or (), tons=tons)


def madame():
    """A estátua da Madame: a poodle de mármore na almofada, de olho fechado, focinho para o alto e a patinha mole, com o colar de pérolas de
    ouro. A piada: no topete dela, um pombo mascarado fugindo com uma pérola no bico."""
    m = Folhagem("MadameEstatua", limit=LIMITES["MadameEstatua"], view=(0.55, 0.05, -1.5), sharp=lp.ORGANIC_ANGLE)
    # o pedestal redondo, com o anel de ouro
    m.lathe("Marmore", MARMORE, [(0, 0), (2.55, 0), (2.55, 0.38), (2.35, 0.55), (1.95, 0.62), (1.78, 0.95), (1.62, 1.3), (1.62, 2.55), (1.78, 2.85), (2.12, 3.0),
                                 (2.2, 3.18), (2.12, 3.38), (0, 3.38)], segments=15)
    m.torus("Ouro", OURO, 1.8, 0.13, (0, 0.82, 0), segments=15, tube_segments=5)
    m.torus("Ouro", OURO, 1.74, 0.11, (0, 2.78, 0), segments=15, tube_segments=5)
    # a almofada de veludo, com as borlas
    m.lathe("Veludo", VELUDO, [(0, 3.3), (1.5, 3.34), (1.9, 3.6), (1.92, 3.74), (1.62, 4.0), (0, 4.06)], segments=14)
    for a in (45, 135, 225, 315):
        x, z = 1.9 * math.cos(math.radians(a)), 1.9 * math.sin(math.radians(a))
        m.sphere("Ouro", OURO, 0.2, (x, 3.62, z), segments=6, rings=3)
        m.cylinder("Ouro", OURO, 0.4, 0.07, (x * 1.05, 3.32, z * 1.05), radius2=0.16, segments=5)
    # o corpo sentado
    m.sphere("Marmore", MARMORE, 1.0, (0, 4.95, 0.72), scale=(1.2, 1.12, 1.35), segments=12, rings=7)
    m.tube("Marmore", MARMORE, [(0, 4.9, 0.55), (0, 5.9, 0.05), (0, 6.7, -0.3), (0, 7.5, -0.42), (0, 8.5, -0.42)], [1.05, 0.92, 0.72, 0.46, 0.42], 10, 1)
    for lado in (-1, 1):
        m.sphere("Marmore", MARMORE, 1.0, (lado * 0.95, 4.72, 0.35), (0, lado * 10, 0), (0.55, 0.8, 0.95), segments=9, rings=5)
        m.capsule("Marmore", MARMORE, 0.75, 0.27, (lado * 1.0, 4.22, -0.62), (90, lado * 8, 0), segments=7, rings=2)
    pompom(m, (0, 6.35, -0.45), (1.12, 1.0, 0.95), 3)
    # a pata esquerda no chão, a direita no ar, mole de desprezo
    m.tube("Marmore", MARMORE, [(-0.55, 6.1, -0.95), (-0.58, 5.2, -1.15), (-0.58, 4.2, -1.2)], [0.3, 0.24, 0.24], 7, 1)
    m.sphere("Marmore", MARMORE, 0.32, (-0.58, 4.18, -1.38), scale=(1, 0.7, 1.35), segments=7, rings=4)
    pompom(m, (-0.58, 4.72, -1.17), (0.44, 0.38, 0.44), 5, liso=True)
    m.tube("Marmore", MARMORE, [(0.55, 6.1, -0.95), (0.62, 5.75, -1.75), (0.64, 5.95, -2.2), (0.64, 5.62, -2.62)], [0.3, 0.25, 0.22, 0.2], 7, 1)
    m.sphere("Marmore", MARMORE, 0.27, (0.64, 5.42, -2.74), scale=(1, 1.3, 0.8), segments=7, rings=4)
    pompom(m, (0.63, 5.82, -1.95), (0.42, 0.42, 0.42), 6, liso=True)
    # o rabo em pé
    m.tube("Marmore", MARMORE, [(0, 5.1, 1.85), (0, 5.7, 2.2), (0, 6.35, 2.3)], [0.2, 0.15, 0.14], 6, 1)
    tubao(m, [(0, 6.45, 2.32), (0, 6.95, 2.34)], [0.5, 0.5], 7, 5, 0.5, 0, (True, True), 0.15, 0.04, None, lambda p, n: 1.25 + 0.8 * n.y, 0.04, CACHO)
    # a cabeça: focinho fino para o alto, olho fechado com cílio
    m.sphere("Marmore", MARMORE, 1.0, (0, 8.75, -0.55), scale=(0.82, 0.8, 0.86), segments=12, rings=7)
    m.tube("Marmore", MARMORE, [(0, 8.68, -1.0), (0, 8.95, -1.75), (0, 9.2, -2.35)], [0.46, 0.33, 0.27], 9, 2)
    m.sphere("Pano", PANO, 0.2, (0, 9.36, -2.56), scale=(1.15, 0.85, 0.9), segments=8, rings=5)
    m.tube("Pano", PANO, [(-0.26, 8.95, -2.0), (0, 8.86, -2.12), (0.26, 8.95, -2.0)], [0.035, 0.05, 0.035], 4, 0)
    for lado in (-1, 1):
        olho = [(lado * (0.26 + 0.13 * k), 9.06 - 0.17 * math.sin(math.pi * k / 4), -1.31 + 0.075 * k) for k in range(5)]
        m.tube("Pano", PANO, olho, [0.05] * 5, 4, 0)
        for k in (2, 3, 4):
            x, y, z = olho[k]
            m.tube("Pano", PANO, [(x, y, z), (x + lado * 0.12, y - 0.13, z - 0.08)], [0.035, 0.012], 3, 0)
        tubao(m, [(lado * 0.86, 9.05, -0.38), (lado * 1.06, 8.5, -0.36), (lado * 1.14, 7.95, -0.34)], [0.3, 0.44, 0.42], 9 + lado, 5, 0.45, 0, (True, True), 0.14, 0.04, None,
              lambda p, n: 1.25 + 0.8 * n.y, 0.04, CACHO)
    pompom(m, (0, 9.95, -0.3), (0.98, 0.86, 0.95), 14)
    # o colar: pérolas e o pingente
    for k in range(12):
        a = 2 * math.pi * k / 12 + math.pi / 2
        m.sphere("Perola", lp.rgb(255, 244, 226), 0.2, (0.66 * math.cos(a), 7.36 - 0.24 * math.sin(a), -0.4 - 0.66 * math.sin(a)), segments=5, rings=3)
    m.sphere("Ouro", OURO, 0.3, (0, 6.98, -1.36), scale=(1, 1.15, 0.6), segments=8, rings=5)
    # o pombo ladrão no topete, com a pérola no bico
    x, y, z = 0.18, 10.92, -0.2
    CINZA, CINZA_C = lp.rgb(120, 130, 156), lp.rgb(168, 178, 200)
    m.sphere("Pombo", CINZA, 1.0, (x, y, z), (-14, 28, 0), (0.42, 0.4, 0.6), segments=9, rings=6)
    m.sphere("Pombo", CINZA, 0.27, (x - 0.2, y + 0.48, z - 0.4), segments=8, rings=5)
    m.sphere("PomboClaro", CINZA_C, 1.0, (x + 0.34, y + 0.06, z + 0.02), (-14, 28, 0), (0.1, 0.26, 0.44), segments=7, rings=4)
    m.sphere("PomboClaro", CINZA_C, 1.0, (x - 0.3, y + 0.06, z + 0.3), (-14, 28, 0), (0.1, 0.26, 0.44), segments=7, rings=4)
    m.sphere("PomboClaro", CINZA_C, 1.0, (x + 0.32, y + 0.12, z + 0.72), (18, 28, 0), (0.2, 0.07, 0.36), segments=6, rings=4)
    m.sphere("Pano", PANO, 1.0, (x - 0.2, y + 0.54, z - 0.4), (0, 28, 0), (0.3, 0.12, 0.3), segments=9, rings=4)
    for lado in (-1, 1):
        m.sphere("Olho", OLHO, 0.095, (x - 0.2 + lado * 0.13 - 0.12, y + 0.55, z - 0.66 + lado * 0.07), segments=6, rings=4)
        m.sphere("Pano", PANO, 0.045, (x - 0.2 + lado * 0.13 - 0.16, y + 0.55, z - 0.74 + lado * 0.07), segments=5, rings=3)
    m.add("Ouro", OURO, lp.shape_cylinder, lp.place((x - 0.37, y + 0.43, z - 0.76), (-90, 28, 0)), "", length=0.26, radius=0.09, radius2=0.03, segments=5)
    m.sphere("Perola", lp.rgb(255, 244, 226), 0.17, (x - 0.46, y + 0.42, z - 0.93), segments=6, rings=4)
    m.pivot()
    return m


def ogiva(larg, alt, curva=0.5, passos=5, c=0.42):
    """O contorno da placa: retângulo de cantos cavados, com a barriga em cima e (menor) embaixo."""
    a, b = larg / 2, alt / 2
    giro = [math.radians(t) for t in (0, 45, 90)]
    pts = [(a - c * math.sin(t), b - c * math.cos(t)) for t in giro]
    pts += [((a - c) * (1 - 2 * k / passos), b + curva * math.sin(math.pi * k / passos)) for k in range(1, passos)]
    pts += [(-a + c * math.sin(t), b - c * math.cos(t)) for t in giro[::-1]]
    pts += [(-a + c * math.sin(t), -b + c * math.cos(t)) for t in giro]
    pts += [((a - c) * (2 * k / passos - 1), -b - curva * 0.5 * math.sin(math.pi * k / passos)) for k in range(1, passos)]
    return pts + [(a - c * math.sin(t), -b + c * math.cos(t)) for t in giro[::-1]]


def placa():
    """A placa da entrada, pendurada no meio do arco: moldura de ouro, miolo creme (o letreiro vem dos blocos) e a coroa da Madame em cima."""
    m = lp.Model("PlacaMadame", limit=LIMITES["PlacaMadame"], view=(0.3, 0.1, -1.5), sharp=lp.ORGANIC_ANGLE)
    m.slab("Ouro", OURO, ogiva(8.4, 2.5, 0.55), 0.5, (0, 0, 0), plane="XY", bevel=0.14, segments=1)
    for lado in (-1, 1):
        m.slab("Creme", lp.rgb(255, 246, 226), ogiva(7.75, 1.9, 0.5), 0.12, (0, 0, lado * 0.27), plane="XY", bevel=0.05, segments=1)
        for x in (-3.95, 3.95):
            flor(m, ROSA, (x, -0.95, lado * 0.32), (0, 0, lado), 0.42, "Flor", True, x)
    # a coroa em cima, com as bolinhas
    m.lathe("Ouro", OURO, [(0.62, 0), (0.7, 0.12), (0.62, 0.3), (0.56, 0.32)], (0, 1.75, 0), scale=(1, 1, 0.55), segments=12)
    for x, alto in ((-0.56, 0.62), (0, 0.85), (0.56, 0.62)):
        m.add("Ouro", OURO, lp.shape_cylinder, lp.place((x, 1.95 + alto / 2, 0), (0, 0, -x * 26)), "", length=alto, radius=0.24, radius2=0.05, segments=6)
        m.sphere("Perola", lp.rgb(255, 244, 226), 0.14, (x * 1.18, 2.0 + alto, 0), segments=6, rings=4)
    m.sphere("Rubi", VELUDO, 0.15, (0, 1.93, -0.36), scale=(1, 1, 0.6), segments=6, rings=4)
    m.sphere("Rubi", VELUDO, 0.15, (0, 1.93, 0.36), scale=(1, 1, 0.6), segments=6, rings=4)
    m.pivot()
    return m


def laje(faces, x0, x1, z0, z1, y0, y1, chanfro=0.09):
    """Uma pedra do piso: o tampo e as quatro bordas chanfradas (10 triângulos; o fundo não existe)."""
    b = [Vector((x, y0, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    t = [Vector((x, y1, z)) for x, z in ((x0 + chanfro, z0 + chanfro), (x1 - chanfro, z0 + chanfro), (x1 - chanfro, z1 - chanfro), (x0 + chanfro, z1 - chanfro))]
    faces.append(t[::-1])
    for k in range(4):
        j = (k + 1) % 4
        faces.append([b[k], t[k], t[j], b[j]])


def caminho():
    """Um passo do caminho da calçada até o arco (8 no X, 10,4 no Z): lajes de pedra clara de três tons, de tamanhos diferentes, entre dois meios-fios."""
    m = lp.Model("CaminhoNobre", limit=LIMITES["CaminhoNobre"], view=(0.5, 1.1, -1.0), sharp=lp.ORGANIC_ANGLE)
    rng = random.Random(6)
    grupos = {"Pedra": [], "PedraRosa": [], "PedraSombra": []}
    vao, fio, Y = 0.09, 0.62, 0.14
    m.add("PedraSombra", PEDRA_S, lp.shape_box, lp.place((0, 0.02, 0)), "", size=(7.9, 0.04, PASSO))
    linhas = [(2.5, (2.7, 1.9, 2.16)), (2.1, (1.7, 2.9, 2.16)), (3.1, (3.4, 3.36)), (2.7, (2.1, 1.75, 2.91))]
    z = -PASSO / 2
    for k, (fundo, larguras) in enumerate(linhas):
        x = -3.38
        for j, larg in enumerate(larguras):
            nome = "PedraRosa" if (k + j) % 4 == 1 else "Pedra"
            laje(grupos[nome], x + vao / 2, x + larg - vao / 2, z + vao / 2, z + fundo - vao / 2, 0.02, Y + rng.uniform(-0.015, 0.015))
            x += larg
        z += fundo
    for lado in (-1, 1):  # o meio-fio, em quatro pedras
        for k in range(4):
            a = -PASSO / 2 + PASSO * k / 4
            x0, x1 = sorted((lado * 3.42, lado * (3.42 + fio)))
            laje(grupos["Pedra"], x0, x1, a + 0.03, a + PASSO / 4 - 0.03, 0.0, 0.34, 0.13)
    for nome, faces in grupos.items():
        if faces:
            junta(m, nome, {"Pedra": PEDRA, "PedraRosa": PEDRA_R, "PedraSombra": PEDRA_S}[nome], faces)
    m.pivot()
    return m


def rosinha(m, cor, x, y, z, r, gira):
    flor(m, cor, (x, y, z), (0.25 * math.cos(gira * 3), 1, 0.25 * math.sin(gira * 5)), r, "Flor", True, gira)


def canteiro():
    """O canteiro da frente (4,6 no X, 9,6 no Z): borda de pedra, a cerquinha baixa desenhando um S, uma cor de flor em cada barriga e a bola
    podada no vaso de ouro."""
    m = Folhagem("CanteiroNobre", limit=LIMITES["CanteiroNobre"], view=(0.8, 0.8, -1.1), sharp=lp.ORGANIC_ANGLE)
    A, B = 2.1, 4.55
    volta = lp.rounded_outline([(-A, -B), (A, -B), (A, B), (-A, B)], 1.0, 3)
    m.loop("Pedra", PEDRA, [(x, 0.24, z) for x, z in volta], 0.24, 0.3, (0, 1, 0), 6)
    junta(m, "Terra", TERRA, [[Vector((x, 0.3, z)) for x, z in (volta if _gira2(volta) else volta[::-1])]])
    s_ = [(1.35 * math.sin(math.pi * 2 * t), 0.5, -3.5 + 7.0 * t) for t in [k / 9 for k in range(10)]]
    tubao(m, s_, [0.4] * 10, 21, 5, 0.0, 0.3, (True, True), 0.2, 0.06, 0.28, lambda p, n: 1.0 + 0.9 * n.y, 0.03)
    k = 0
    for z0, lado, cor in ((-1.75, -1, ROSA), (1.75, 1, BRANCA)):
        for dx, dz in ((0.35, -0.85), (-0.35, -0.2), (0.4, 0.45), (-0.3, 1.0), (0.95, -0.2)):
            k += 1
            x, z = lado * (0.75 + dx * 0.8), z0 + dz
            rosinha(m, cor, x, 0.62, z, 0.42, k * 1.7)
            raminho(m, 1, (x, 0.42, z), (0, 1, 0), 0.62, random.Random(k), 3, 0.15)
    # o vaso de ouro com a bola podada, na barriga de fora
    for x, z in ((1.15, -1.9), (-1.15, 1.9)):
        m.lathe("Ouro", OURO, [(0.3, 0.3), (0.34, 0.42), (0.56, 0.95), (0.62, 1.0), (0.56, 1.08)], (x, 0, z), segments=10)
        pompom(m, (x, 1.78, z), (0.84, 0.82, 0.84), 23, None, 0.13, lambda p, n: 1.05 + 0.95 * n.y)
    m.pivot()
    return m


def _gira2(pts):
    """Se o contorno (x, z), com esta ordem, tem a normal para cima."""
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    return area < 0


def quepe():
    """A piada: o guarda que nunca achou a saída. Só dá para ver o quepe torto, os olhos arregalados numa brecha da copa, as luvas agarradas na
    folhagem e a rosquinha mordida que sobrou. Fica em cima de um pilar (y = 0 é a copa dele)."""
    m = Folhagem("QuepePerdido", limit=LIMITES["QuepePerdido"], view=(0.5, 0.3, -1.4), sharp=lp.ORGANIC_ANGLE)
    AZUL, AZUL_E, LUVA = lp.rgb(58, 84, 170), lp.rgb(40, 58, 122), lp.rgb(255, 250, 240)
    m.sphere("Pano", PANO, 1.0, (0, 0.62, -0.42), scale=(0.98, 0.52, 0.62), segments=10, rings=5)  # a brecha escura
    for lado in (-1, 1):
        m.sphere("Olho", OLHO, 0.31, (lado * 0.36, 0.68, -0.86), scale=(1, 1.12, 0.7), segments=9, rings=5)
        m.sphere("Pano", PANO, 0.12, (lado * 0.36 + 0.07, 0.63, -1.06), scale=(1, 1.15, 0.6), segments=6, rings=3)
        m.sphere("Luva", LUVA, 0.3, (lado * 1.12, 0.12, -0.92), (0, lado * -20, 0), (1.05, 0.72, 0.9), segments=7, rings=4)
        for k in (-1, 0, 1):
            m.sphere("Luva", LUVA, 0.13, (lado * 1.12 + k * 0.2, -0.04, -1.14), (20, 0, 0), (0.8, 1.35, 0.8), segments=5, rings=3)
    # as folhas que ele abriu com as mãos
    folhas = random.Random(5)
    for x, y, z, n in ((-0.95, 0.5, -0.7, (-0.7, 0.5, -0.6)), (0.95, 0.5, -0.7, (0.7, 0.5, -0.6)), (-0.4, 0.12, -1.0, (-0.2, 0.3, -1)), (0.45, 0.12, -1.0, (0.2, 0.3, -1)),
                       (-1.2, 0.35, 0.1, (-1, 0.5, 0)), (1.2, 0.35, 0.2, (1, 0.5, 0.1))):
        raminho(m, 2, (x, y, z), n, 0.62, folhas, 3, 0.4)
    # o quepe, torto
    giro, centro = (-6, 0, 11), (0.06, 1.02, -0.18)
    m.lathe("Azul", AZUL, [(0.86, 0.0), (0.9, 0.3), (1.22, 0.66), (1.16, 0.84), (0.5, 1.0), (0, 1.02)], centro, giro, segments=12)
    m.torus("AzulEscuro", AZUL_E, 0.92, 0.1, (0.05, 1.18, -0.18), giro, segments=12, tube_segments=4)
    m.sphere("AzulEscuro", AZUL_E, 1.0, (0.0, 1.06, -1.0), (16, 0, 11), (0.76, 0.07, 0.5), segments=10, rings=3)
    m.sphere("Ouro", OURO, 0.23, (-0.02, 1.52, -1.2), (24, 0, 11), (1, 1.1, 0.4), segments=7, rings=4)
    # a rosquinha mordida, espetada num galho
    m.tube("Rosquinha", lp.rgb(222, 160, 96), [(1.62 + 0.34 * math.cos(math.radians(a)), 0.62 + 0.34 * math.sin(math.radians(a)), -0.35) for a in range(-20, 261, 40)],
           [0.13] + [0.17] * 6 + [0.13], 5, 0)
    m.tube("Cobertura", ROSA, [(1.62 + 0.34 * math.cos(math.radians(a)), 0.62 + 0.34 * math.sin(math.radians(a)), -0.44) for a in range(-5, 246, 50)],
           [0.09] + [0.14] * 4 + [0.09], 6, 0)
    m.pivot()
    return m


# o máximo de triângulos de cada peça como desenhada (juntas, até 9.000 no Roblox: a cota do contrato)
LIMITES = {"SebeReta": 720, "SebeLonga": 1400, "SebeFalsa": 800, "SebeQuina": 640, "SebeArco": 2250, "PodaPombo": 1650, "PodaGato": 1650,
           "PodaCapivara": 1650,
           # fora da cota: uma de cada no mapa, ou o jardim da frente
           "MadameEstatua": 3800, "PlacaMadame": 950, "CaminhoNobre": 260, "CanteiroNobre": 1400, "QuepePerdido": 1000}


AMARELAS = ((-1, 1.5, 3.35, 0.44), (-1, 2.25, 2.75, 0.32), (-1, 0.75, 2.6, 0.27), (1, -1.5, 3.35, 0.44), (1, -2.25, 2.75, 0.32), (1, -0.75, 2.6, 0.27))
PECAS = {
    "SebeReta": lambda: cerca("SebeReta", 1, 11, flores=((-1, 1.6, 3.4, BRANCA), (1, -2.4, 2.6, ROSA))),
    "SebeLonga": lambda: cerca("SebeLonga", 2, 23, flores=((-1, -6.2, 3.0, ROSA), (-1, 4.8, 3.9, BRANCA), (1, 7.0, 2.7, BRANCA))),
    "SebeFalsa": lambda: cerca("SebeFalsa", 1, 37, amarela=AMARELAS),
    "SebeQuina": quina, "SebeArco": arco, "PodaPombo": pombo, "PodaGato": gato, "PodaCapivara": capivara,
    "MadameEstatua": madame, "PlacaMadame": placa, "CaminhoNobre": caminho, "CanteiroNobre": canteiro, "QuepePerdido": quepe,
}


def build(nomes=None):
    return [faz() for nome, faz in PECAS.items() if not nomes or nome in nomes]


if __name__ == "__main__":
    lp.run(build)
