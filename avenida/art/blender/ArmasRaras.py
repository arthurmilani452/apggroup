"""As armas raras: oito visuais novos para as armas que o jogo já tem. Só a aparência muda, a força é a mesma. Cada uma entra na mão no lugar da arma base,
nas coordenadas dela: a origem no Handle, em pé no +Y (corpo a corpo) ou com a ponta para -Z (de longe), e a grossura do cabo onde a mão fecha
(no jogo a mão fica no Slip do Shared/WeaponKits: no chinelo é o calcanhar, z = 0,55; no pé de cabra, y = 0,3; nas outras, a origem).

  RaraPastel    Chinelo       o pastel de vento: a meia-lua cheia de bolha, a borda de garfo, a mordida com o queijo puxando, a azeitona e o guardanapo
  RaraPicole    TacoMadeira   o picolé gigante que derreteu: a franja de morango, a cara de coco com os olhos de chiclete fora do lugar e a mordida
  RaraBrasa     Chinelo       o chinelo em brasa: placas de carvão com o fogo aparecendo nas rachaduras, chamas gorduchas na ponta e tira de corrente
  RaraCabra     PeDeCabra     a cabra da peste: a barra é o pescoço dela, os chifres dão a volta, o lenço e o chapéu de cangaceiro; embaixo, o casco
  RaraGalaxia   Estilingue    o Via Láctea: a forquilha de noite, o leite derramado de estrelas, o elástico de luz e um planetinha de anel
  RaraCuco      TacoAluminio  o taco-cuco: o relógio inteiro na ponta, o cuco de mola para fora, as duas pinhas e a corda atrás
  RaraArara     Pistola       a arara-azul de joia: o bico é o cano, as asas fechadas dos lados, a cauda em leque e a coleira de diamantes
  RaraPorco     TacoAluminio  o porco-cofre: de cartola, em cima de uma pilha de moedas, com mais moeda escapando pela fenda

No estilingue, o elástico, a bolsinha e a pedra são os rótulos Band, Pouch e Stone: o jogo esconde os três quando ele estica o elástico (WeaponFX).
O que se mexe na cena de quando a arma aparece (Shared/RareActs) tem a sua junta no models.json (spin_axes): o Cuco e as asas da arara.

Rodar: python3 avenida/art/blender/build_all.py ArmasRaras"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import Chinelo  # noqa: E402
import Corrida  # noqa: E402
from Bichinhos import aim, axes  # noqa: E402
from Caes import casco, pot  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Natal import Enfeite  # noqa: E402

LIMITE = 4500
RARIDADE = dict(RaraPastel="Raro", RaraPicole="Raro", RaraBrasa="Epico", RaraCabra="Lendario", RaraGalaxia="Epico", RaraCuco="Epico", RaraArara="Lendario", RaraPorco="Lendario")
BASE = dict(RaraPastel="Chinelo", RaraPicole="TacoMadeira", RaraBrasa="Chinelo", RaraCabra="PeDeCabra", RaraGalaxia="Estilingue", RaraCuco="TacoAluminio", RaraArara="Pistola",
            RaraPorco="TacoAluminio")

NEON, METAL = dict(material="Neon"), dict(material="Metal")
TINTA, BRANCO, OURO, OURO2, OURO3 = C("2A2233"), C("FFF8EC"), C("FFC634"), C("E8961E"), C("FFE08A")

# --------------------------------------------------------------------------------------------------------------------------- o pincel


class Arma(Enfeite):
    """Uma arma: a sombra lisa atravessa a emenda de duas cores, e não há peça Pivot (ela entra na mão pelo centro da caixa, no WeaponBuilder)."""

    def __init__(self, nome, view):
        super().__init__(nome, view=view)
        self.limit = LIMITE


def couro(m, label, aneis, cor, pontas=(None, None), material="", fecha=True, fora=None, liso=False, onde=None):
    """A pele que passa pelas voltas `aneis` (todas com a mesma quantidade de pontos), virada para fora de uma vez só: serve também para a beirada que dobra para
    dentro. cor: uma só, ou cor(i, k) -> cor, (cor, material) ou None (sem pele ali); i = -1 é a ponta do começo. pontas: o ponto que fecha cada ponta. fora: para
    que lado olha a que é aberta (um pano). liso: nenhuma quina, em ângulo nenhum. onde: a matriz que põe tudo no lugar."""
    n, fim = len(aneis[0]), len(aneis) - 1
    lugar = {(i, k): Vector(p) for i, a in enumerate(aneis) for k, p in enumerate(a)}
    faces = [(i, k, [(i, k), (i, (k + 1) % n), (i + 1, (k + 1) % n), (i + 1, k)]) for i in range(fim) for k in range(n if fecha else n - 1)]
    for lado, ponta in enumerate(pontas):
        if ponta is not None:
            lugar[lado] = Vector(ponta)
            faces += [(-1, k, [0, (0, (k + 1) % n), (0, k)]) if lado == 0 else (fim, k, [(fim, k), (fim, (k + 1) % n), 1]) for k in range(n if fecha else n - 1)]
    if onde is not None:
        lugar = {c: onde @ p for c, p in lugar.items()}
    limpas, meio, soma = [], sum(lugar.values(), Vector()) / len(lugar), 0.0
    for i, k, chaves in faces:
        juntas = []
        for c in chaves:
            if all((lugar[c] - lugar[d]).length > 1e-5 for d in juntas):
                juntas.append(c)
        tinta = cor(i, k) if callable(cor) else cor
        if len(juntas) < 3 or tinta is None:
            continue
        ps = [lugar[c] for c in juntas]
        for a, b in zip(ps[1:], ps[2:]):
            normal = (a - ps[0]).cross(b - ps[0])
            soma += normal.dot(Vector(fora)) if fora is not None else (ps[0] - meio).dot(normal)
        limpas.append((tinta if isinstance(tinta[0], tuple) else (tinta, material), juntas))
    por_cor = {}
    for tinta, juntas in limpas:
        pontos, bm = por_cor.setdefault(tinta, ({}, bmesh.new()))
        for c in juntas:
            if c not in pontos:
                pontos[c] = bm.verts.new(lugar[c])
        bm.faces.new([pontos[c] for c in (juntas if soma > 0 else juntas[::-1])])
    for (tinta, mat), (_, bm) in por_cor.items():
        Corrida.cola(m, label, tinta, mat, bm)
    if liso:
        m.macio(list(lugar.values()))


def ramp(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def smooth(u):
    return u * u * (3 - 2 * u)


def tabela(t, *pares):
    """O valor em t de uma tabela (t, valor), com a passagem macia entre um e outro."""
    if t <= pares[0][0]:
        return pares[0][1]
    for (a, va), (b, vb) in zip(pares, pares[1:]):
        if t <= b:
            return va + (vb - va) * smooth((t - a) / (b - a))
    return pares[-1][1]


def na_linha(pts):
    """A linha de pontos vira uma conta: u de 0 a 1, a passos iguais -> o ponto."""
    ps = [Vector(p) for p in pts]
    soma = [0.0]
    for a, b in zip(ps, ps[1:]):
        soma.append(soma[-1] + (b - a).length)

    def em(u):
        alvo = min(max(u, 0.0), 1.0) * soma[-1]
        for i in range(len(ps) - 1):
            if alvo <= soma[i + 1] or i == len(ps) - 2:
                return ps[i].lerp(ps[i + 1], (alvo - soma[i]) / max(1e-9, soma[i + 1] - soma[i]))
    return em


def espinha(pts, larg, cima, baixo, n, e=2.0, liso=1, lado=(1, 0, 0)):
    """As voltas da pele de um bicho: a linha `pts` é a espinha dele (no plano YZ), e em cada ponto vai a meia largura e a meia altura para as costas e para a barriga.
    O ponto 0 da volta é o das costas, e daí para o +X."""
    if liso > 1:
        linha, larg = curve(pts, larg, liso)
        cima, baixo = curve(pts, cima, liso)[1], curve(pts, baixo, liso)[1]
        pts = linha
    ps, out = [Vector(p) for p in pts], []
    for i, p in enumerate(ps):
        t = (ps[min(i + 1, len(ps) - 1)] - ps[max(i - 1, 0)]).normalized()
        x = Vector(lado)
        x = (x - t * x.dot(t)).normalized()
        alto, volta = x.cross(t), []
        for k in range(n):
            s, c = math.sin(2 * math.pi * k / n), math.cos(2 * math.pi * k / n)
            volta.append(tuple(p + x * larg[i] * pot(s, e) + alto * (cima[i] if c > 0 else baixo[i]) * pot(c, e)))
        out.append(volta)
    return out


def tubo(m, label, cor, pts, raios, lados=8, liso=1, pontas=2, material="", macio=True):
    """Um tubo de pontas redondas pela linha (liso: a linha vira uma curva, com esse tanto de pedaços entre um ponto e outro)."""
    if not isinstance(raios, (list, tuple)):
        raios = [raios] * len(pts)
    if liso > 1:
        pts, raios = curve(pts, raios, liso)
    m.tube(label, cor, pts, raios, segments=lados, cap_rings=pontas, material=material)


def rosca(m, label, cor, c, para, r, grosso, seg=14, tubo_=6, oval=(1.0, 1.0), material=""):
    """Um anel em volta do rumo `para`. oval: a largura e a altura dele."""
    m.torus(label, cor, r, grosso, pos=c, rot=aim(para), scale=(oval[0], 1, oval[1]), segments=seg, tube_segments=tubo_, material=material)


def estrela(m, label, cor, c, para, r, bicos=5, dentro=0.5, alto=0.3, giro=0.0, material="", fundo=True):
    """Uma estrela estufada: a volta de bicos arredondados, o meio alto dos dois lados (fundo: também atrás)."""
    d = Vector(para).normalized()
    ax, _, dn = axes(tuple(d))
    volta = []
    for i in range(bicos):
        for da, k in ((-0.16, 0.93), (0.16, 0.93), (0.5 * 2 * math.pi / bicos, dentro)):
            a = giro + 2 * math.pi * i / bicos + (da if k != dentro else da)
            volta.append(Vector(c) + (ax * math.sin(a) - dn * math.cos(a)) * r * k)
    h = d * r * alto
    meio = Vector(c)
    frente = [tuple(meio + (p - meio) * 0.9 + h * 0.45) for p in volta]
    atras = [tuple(meio + (p - meio) * 0.9 - h * 0.45) for p in volta]
    if fundo:
        couro(m, label, [atras, [tuple(p) for p in volta], frente], cor, pontas=(tuple(meio - h), tuple(meio + h)), material=material)
    else:
        couro(m, label, [[tuple(p - h * 0.4) for p in volta], frente], cor, pontas=(None, tuple(meio + h)), material=material, fora=tuple(d))


# ------------------------------------------------------------------------------------------------------------------------ 1. o pastel

MASSA, MASSA2, TOSTADO, MIOLO, QUEIJO, QUEIJO2 = C("F4B23C"), C("FFCF6B"), C("DE8A26"), C("FFE9B4"), C("FFD23C"), C("FFE985")


def pastel():
    """O pastel de vento da feira: maior que a cara de quem segura, uma mordida no canto e o queijo que não solta. A ponta de baixo vem no guardanapo."""
    m = Arma("RaraPastel", view=(0.62, 1.2, -1.05))
    dobra = na_linha(curve([(-0.08, 0, 0.74), (-0.24, 0, 0.44), (-0.4, 0, 0.08), (-0.5, 0, -0.32), (-0.52, 0, -0.68), (-0.44, 0, -1.0)], n=4))
    arco = na_linha(curve([(0.08, 0, 0.74), (0.26, 0, 0.48), (0.54, 0, 0.2), (0.75, 0, -0.16), (0.79, 0, -0.52), (0.68, 0, -0.84), (0.46, 0, -1.08)], n=4))
    fim = dobra(1), arco(1)

    def boca(v):  # a mordida: um arco grande para dentro, com a marca de três dentes
        return fim[0].lerp(fim[1], v) + Vector((0.02, 0, 1)) * (0.2 * math.sin(math.pi * v) ** 0.8 + 0.075 * abs(math.sin(3 * math.pi * v)))

    def chao(u, v):
        p = dobra(u).lerp(arco(u), v)
        return p + (boca(v) - fim[0].lerp(fim[1], v)) * ramp(u, 0.45, 1.0) ** 2
    bolhas = {1: ((0.3, 0.52, 0.2, 0.05), (0.45, 0.3, 0.26, 0.09), (0.56, 0.7, 0.3, 0.12), (0.74, 0.38, 0.28, 0.1), (0.86, 0.74, 0.2, 0.07)),
              -1: ((0.36, 0.6, 0.24, 0.07), (0.52, 0.34, 0.3, 0.12), (0.68, 0.7, 0.28, 0.1), (0.84, 0.4, 0.24, 0.08))}

    def pele(u, v, s):
        """O ponto da massa: s = 1 em cima, -1 embaixo. Ela infla no meio, é redonda na dobra e baixa até a beirada."""
        h = 0.29 * tabela(u, (0, 0.4), (0.14, 0.42), (0.36, 0.84), (0.6, 1.0), (0.85, 0.94), (1, 0.8)) * math.sqrt(max(0.0, 1 - (1 - min(1.0, v / 0.4)) ** 2)) * (1 - 0.86 * smooth(ramp(v, 0.48, 1)))
        p = chao(u, v)
        for bu, bv, r, alto in bolhas[s]:
            h += alto * math.exp(-2.6 * (p - chao(bu, bv)).length_squared / r ** 2) * math.sqrt(max(0.0, math.sin(math.pi * min(1, v + 0.03))))
        return Vector((p.x, s * h, p.z))
    NU, NV = 18, 11
    vs = [(k / NV) ** 1.15 for k in range(NV + 1)]
    volta = [(v, 1) for v in vs] + [(v, -1) for v in reversed(vs[1:])]
    couro(m, "Massa", [[pele(i / NU, v, s) for v, s in volta] for i in range(NU + 1)], MASSA, liso=True)
    # as bolhinhas da fritura, mais tostadas
    for s, u, v, r in ((1, 0.33, 0.24, 0.05), (1, 0.42, 0.56, 0.06), (1, 0.5, 0.47, 0.045), (1, 0.6, 0.2, 0.06), (1, 0.63, 0.86, 0.05), (1, 0.68, 0.56, 0.075), (1, 0.78, 0.62, 0.045), (1, 0.83, 0.2, 0.05), (1, 0.9, 0.5, 0.055),
                       (-1, 0.34, 0.36, 0.05), (-1, 0.46, 0.66, 0.065), (-1, 0.6, 0.55, 0.05), (-1, 0.62, 0.18, 0.055), (-1, 0.76, 0.52, 0.07), (-1, 0.88, 0.7, 0.05)):
        p = pele(u, v, s)
        du, dv = pele(u + 0.02, v, s) - p, pele(u, v + 0.03, s) - p
        nn = du.cross(dv).normalized()
        nn = nn if nn.y * s > 0 else -nn
        m.dome("Tostado", TOSTADO, r, r * 0.62, pos=tuple(p - nn * 0.012), rot=aim(tuple(nn)), segments=8, rings=2)
    # a borda amassada de garfo
    dentes, fatias = 17, []
    for j in range(2 * dentes + 1):
        u = 0.12 + 0.88 * j / (2 * dentes)
        p = chao(u, 1.0)
        t = (chao(min(1, u + 0.02), 1.0) - chao(u - 0.02, 1.0)).normalized()
        o = Vector((-t.z, 0, t.x))
        o = o if o.x > 0 else -o
        alto = 0.078 if j % 2 else 0.034
        longe = 0.2 if j % 2 else 0.155
        fatias.append([tuple(p + o * a + Vector((0, y, 0))) for a, y in ((-0.05, 0.075), (0.07, alto), (longe - 0.035, alto), (longe, 0.0), (longe - 0.035, -alto), (0.07, -alto), (-0.05, -0.075))])
    couro(m, "Borda", fatias, MASSA2, fora=None, pontas=(None, None), liso=False)
    couro(m, "Miolo", [fatias[-1], [tuple(Vector(p) * 0.4 + sum((Vector(w) for w in fatias[-1]), Vector()) / 7 * 0.6 + Vector((0, 0, -0.004))) for p in fatias[-1]]], MIOLO, fecha=True, fora=(0, 0, -1),
          pontas=(None, tuple(sum((Vector(w) for w in fatias[-1]), Vector()) / 7 + Vector((0, 0, -0.004)))))
    # a mordida: a casca clara por dentro, o oco e o queijo
    labio = [pele(1, v, s) for v, s in volta]
    meio = sum(labio, Vector()) / len(labio)

    def dentro(p, f, fundo):
        x = meio.x + (p.x - meio.x) * (1 - f * 0.75)
        y = math.copysign(max(0.004, abs(p.y) - f * 0.62), p.y) if abs(p.y) > 1e-4 else 0.0
        return Vector((x, y, p.z + fundo))
    couro(m, "Miolo", [labio, [dentro(p, 0.07, -0.012) for p in labio], [dentro(p, 0.09, 0.08) for p in labio]], lambda i, k: MIOLO if i == 0 else TOSTADO, fora=(0, 0, -1))
    fatia_ = []
    for k, v in enumerate(vs):
        a, b = dentro(pele(1, v, 1), 0.075, 0.03), dentro(pele(1, v, -1), 0.075, 0.03)
        sai = 0.075 + 0.035 * math.sin(v * 11) if 0 < k < NV else 0.0
        fatia_.append([tuple(a), tuple(a.lerp(b, 0.25) + Vector((0, 0, -sai))), tuple(a.lerp(b, 0.75) + Vector((0, 0, -sai))), tuple(b)])
    couro(m, "Queijo", fatia_, QUEIJO, fecha=False, fora=(0, 0, -1), liso=True)
    # o queijo que puxa: a língua grossa por cima da casca, os pingos, e o fio que ainda está vindo
    zb = lambda v: boca(v).z
    xb = lambda v: boca(v).x
    for v, desce, r, gota in ((0.3, 0.3, 0.07, 0.085), (0.52, 0.46, 0.085, 0.1), (0.72, 0.2, 0.062, 0.075)):
        x, z = xb(v), zb(v)
        tubo(m, "Queijo", QUEIJO, [(x, 0.02, z + 0.02), (x, 0.0, z - 0.1), (x + 0.01, -0.12, z - 0.17), (x, -0.12 - desce * 0.55, z - 0.16), (x, -0.12 - desce, z - 0.13)], [r, r * 1.05, r, r * 0.62, gota], lados=8, liso=2)
    for v, pts, r in ((0.42, [(0, 0.06, 0.02), (-0.02, 0.1, -0.1), (-0.05, 0.02, -0.24), (-0.07, -0.1, -0.36)], (0.075, 0.05, 0.028, 0.052)), (0.62, [(0, 0.05, 0.02), (0.03, 0.12, -0.12), (0.08, 0.1, -0.26)], (0.06, 0.034, 0.045))):
        tubo(m, "Fio", QUEIJO2, [(xb(v) + x, y, zb(v) + z) for x, y, z in pts], list(r), lados=7, liso=3)
    # a carne moída e a azeitona (com caroço: cuidado)
    for x, y, r in ((-0.27, 0.08, 0.055), (-0.2, 0.0, 0.05), (-0.31, -0.03, 0.05), (0.36, -0.03, 0.05), (0.3, 0.05, 0.045)):
        v = (x + 0.44) / 0.9
        m.sphere("Carne", C("7A3A1C"), r, pos=(x, y, zb(v) - 0.03), segments=7, rings=5)
    m.sphere("Azeitona", C("7FA32B"), 0.135, pos=(xb(0.62) + 0.02, 0.1, zb(0.62) - 0.03), rot=(20, 0, 0), scale=(1, 0.88, 1), segments=12, rings=9)
    m.dome("Caroco", C("4A2A16"), 0.05, 0.02, pos=(xb(0.62) + 0.02, 0.13, zb(0.62) - 0.155), rot=aim((0, 0.25, -1)), segments=8, rings=1)
    # o guardanapo: abraça a ponta de baixo, aperta onde a mão fecha e abre em babado atrás
    N = 24

    def papel(z, cx, a, b, onda=0.0, bico=0.0, e=2.2):
        out = []
        for k in range(N):
            t = 2 * math.pi * k / N
            r = 1 + onda * math.cos(6 * t)
            frente_ = bico * max(0.0, abs(math.cos(t)) - 0.35) ** 1.3
            out.append((cx + a * r * pot(math.sin(t), e), b * r * pot(math.cos(t), e), z - frente_))
        return out
    voltas_ = [papel(0.44, 0.07, 0.36, 0.16, 0, 0.0), papel(0.22, 0.12, 0.66, 0.29, 0, 0.42), papel(0.19, 0.12, 0.69, 0.315, 0, 0.44), papel(0.25, 0.115, 0.665, 0.3, 0, 0.42), papel(0.36, 0.09, 0.53, 0.225, 0, 0.12),
               papel(0.46, 0.04, 0.36, 0.155, 0.02), papel(0.56, 0.0, 0.27, 0.12, 0.03), papel(0.66, 0.0, 0.3, 0.14, 0.05), papel(0.8, 0.0, 0.42, 0.21, 0.1), papel(0.86, 0.0, 0.47, 0.24, 0.12),
               papel(0.92, 0.0, 0.52, 0.265, 0.13), papel(0.9, 0.0, 0.47, 0.22, 0.13), papel(0.68, 0.0, 0.22, 0.09, 0.05)]
    couro(m, "Papel", voltas_, lambda i, k: C("E8433F") if i in (2, 8) else BRANCO if i < 10 else C("E9DDD0"), pontas=(None, (0, 0, 0.62)))
    return m


# ------------------------------------------------------------------------------------------------------------------------ 2. o picolé

CEU, CEU2, COCO, COCO2, MORANGO, MORANGO2 = C("35A7FF"), C("8FD4FF"), C("FFF3DE"), C("FFE2C0"), C("FF4F7E"), C("FFA3BC")


def picole():
    """O picolé gigante que derreteu no sol: a cobertura de morango virou franja, a cara é de coco, e os olhos de chiclete saíram do lugar. Alguém já mordeu."""
    m = Arma("RaraPicole", view=(0.55, 0.28, -1.4))
    A, B, E, YC, H = 0.63, 0.33, 2.7, 2.5, 0.68  # a meia largura, a meia grossura, o quadrado, onde o alto começa a arredondar e a altura dele
    N, W0, W1 = 48, 10, 14  # os pontos da volta; os da parede da mordida

    def largo(y):
        base = tabela(y, (0.62, 0.72), (0.7, 0.88), (0.84, 1.0)) if y < 0.84 else 1.0
        topo = max(0.0, 1 - max(0.0, (y - YC) / H) ** 2.3)
        return A * base * topo ** 0.46, B * base * topo ** 0.5
    dentes = ((2.02, 2.36, 0.66, 0.4), (2.36, 2.74, 0.4, 0.2), (2.74, 3.3, 0.2, 0.03))

    def corte(y):
        """Até onde o picolé vai para +X na altura y: três mordidinhas em quarto de volta."""
        for y0, y1, x0, x1 in dentes:
            if y0 <= y <= y1:
                return x0 - (x0 - x1) * math.sqrt(max(0.0, 1 - ((y1 - y) / (y1 - y0)) ** 2))
        return 9.0

    def pingos(k, y0, lista):
        y = y0
        for meio, meia, comp in lista:
            d = abs((k - meio + N / 2) % N - N / 2) / meia
            if d < 1:
                y = min(y, y0 - comp * (1 - d ** 2.6) ** 0.5)
        return y
    # a volta k: 0 é o meio da frente, 12 o +X, 24 o meio de trás, 36 o -X
    baixo = [pingos(k, 1.34, ((3.5, 2.6, 0.2), (8.5, 2.2, 0.34), (19, 2.6, 0.3), (25, 2.4, 0.16), (31, 2.8, 0.38), (38, 2.4, 0.18), (43.5, 2.6, 0.3))) for k in range(N)]
    alto = [pingos(k, 2.42, ((8, 2.2, 0.36), (17.5, 2.6, 0.34), (22.5, 2.2, 0.16), (28, 2.8, 0.44), (34, 2.2, 0.2), (39.5, 2.8, 0.62), (44.6, 2.0, 0.24), (1.4, 2.0, 0.17))) for k in range(N)]
    for k in range(W0, W1 + 1):
        baixo[k], alto[k] = 1.34, 2.36
    linhas = []  # (altura em cada ponto da volta, quanto sai para fora)
    for y in (0.64, 0.7, 0.84):
        linhas.append(([y] * N, 0.0))
    linhas += [([0.84 + (b - 0.84) * f for b in baixo], 0.0) for f in (0.5,)]
    linhas += [([b + 0.03 for b in baixo], 0.0), (list(baixo), 0.034), ([b + 0.045 for b in baixo], 0.055), ([b + 0.13 for b in baixo], 0.05)]
    for alvo in (2.02, 2.05, 2.12, 2.22):
        f = (alvo - 1.47) / (2.36 - 1.47)
        linhas.append(([b + 0.13 + (a - b - 0.13) * f for a, b in zip(alto, baixo)], 0.045))
    linhas += [([a + 0.03 for a in alto], 0.045), (list(alto), 0.08), ([a + 0.045 for a in alto], 0.1), ([a + (2.5 - a) * 0.5 + 0.04 for a in alto], 0.095)]
    for y in (2.52, 2.62, 2.74, 2.765, 2.82, 2.93, 3.04, 3.12, 3.165):
        linhas.append(([y] * N, 0.09 * tabela(y, (2.9, 1), (3.18, 0.5))))
    aneis = []
    for ys, sai in linhas:
        xc = corte(ys[W0 + 2])
        a, b = largo(ys[W0 + 2])
        cheio = xc >= a + sai
        s = 1.0 if cheio else max(-1.0, min(1.0, xc / (a + sai)))
        tf = math.asin(math.copysign(abs(s) ** (E / 2), s)) if not cheio else None

        def ponto(t, y):
            la, lb = largo(y)
            return Vector(((la + sai) * pot(math.sin(t), E), y, -(lb + sai) * pot(math.cos(t), E)))
        # a passos iguais em roda (a conta do comprimento é a da altura do meio)
        ini, tam = (0.0, 2 * math.pi) if cheio else (math.pi - tf, math.pi + 2 * tf)
        fino = [ini + tam * j / 400 for j in range(401)]
        dist = [0.0]
        for u, v in zip(fino, fino[1:]):
            dist.append(dist[-1] + (ponto(u, ys[W0 + 2]) - ponto(v, ys[W0 + 2])).length)

        def em(f):
            alvo, lo, hi = f * dist[-1], 0, 400
            while hi - lo > 1:
                mid = (lo + hi) // 2
                lo, hi = (mid, hi) if dist[mid] <= alvo else (lo, mid)
            return fino[lo] + (fino[hi] - fino[lo]) * (alvo - dist[lo]) / max(1e-9, dist[hi] - dist[lo])
        anel = [None] * N
        if cheio:
            for k in range(N):
                anel[k] = tuple(ponto(em(k / N), ys[k]))
        else:
            for j in range(N - (W1 - W0) + 1):
                k = (W1 + j) % N
                anel[k] = tuple(ponto(em(j / (N - (W1 - W0))), ys[k]))
            f0, f1 = Vector(anel[W0]), Vector(anel[W1])
            for k in range(W0 + 1, W1):
                p = f0.lerp(f1, (k - W0) / (W1 - W0))
                anel[k] = (p.x - 0.035 * math.sin(math.pi * (k - W0) / (W1 - W0)), p.y, p.z)
        aneis.append(anel)
    com = [i for i, (ys, _) in enumerate(linhas) if corte(ys[W0 + 2]) < 9]

    def cor(i, k):
        mordida = W0 <= k < W1 and com[0] <= i
        if i < 5:
            return CEU
        if i < 13:
            return COCO2 if mordida else COCO
        return MORANGO2 if mordida else MORANGO
    couro(m, "Gelo", aneis, cor, pontas=((0, 0.6, 0), (-0.09, 3.185, 0)))
    m.macio([p for i in (5, 6, 7, 13, 14, 15) for p in aneis[i]])
    # os pingos que ainda vão cair
    for x, z, y, r in ((-0.36, -0.06, 0.52, 0.085), (0.3, 0.05, 0.46, 0.1), (0.02, -0.2, 0.6, 0.07)):
        tubo(m, "Gelo", CEU, [(x, 0.76, z), (x, (0.76 + y) / 2, z), (x, y, z)], [r * 1.1, r * 0.72, r], lados=8, liso=2)
    # a cara: chiclete no lugar do olho, um olhando para cada lado, e o sorriso torto de quem está derretendo
    frente = -(B + 0.045)
    for x, y, r, px, py in ((-0.25, 2.06, 0.165, 0.05, 0.03), (0.2, 1.86, 0.19, -0.05, -0.05)):
        m.sphere("Chiclete", BRANCO, r, pos=(x, y, frente - 0.045), segments=14, rings=10)
        m.dome("Pupila", TINTA, r * 0.56, r * 0.3, pos=(x + px, y + py, frente - 0.045 - r * 0.86), rot=aim((px * 3, py * 3, -1)), segments=12, rings=2)
        m.dome("Chiclete", BRANCO, r * 0.17, r * 0.12, pos=(x + px - 0.03, y + py + 0.045, frente - 0.06 - r * 1.09), rot=aim((0, 0, -1)), segments=6, rings=1)
    tubo(m, "Boca", C("7A2B3A"), [(-0.27, 1.72, frente - 0.01), (-0.14, 1.6, frente - 0.03), (0.04, 1.56, frente - 0.03), (0.2, 1.6, frente - 0.025), (0.31, 1.53, frente - 0.01)], [0.03, 0.045, 0.05, 0.042, 0.028], lados=7, liso=3)
    m.sphere("Lingua", C("FF6F91"), 0.1, pos=(0.05, 1.5, frente - 0.02), scale=(1, 0.95, 0.55), segments=10, rings=7)
    # o palito, com a estrela do palito premiado na ponta de baixo
    pau = [(y, tabela(y, (-0.8, 0.02), (-0.76, 0.12), (-0.68, 0.18), (-0.58, 0.2)) if y < -0.58 else 0.2) for y in (-0.79, -0.765, -0.7, -0.6, -0.3, 0.3, 0.8)]
    couro(m, "Palito", [[(a * pot(math.sin(t), 2.6), y, (0.135 * min(1, a / 0.2 + 0.25)) * pot(math.cos(t), 2.6)) for t in (2 * math.pi * k / 16 for k in range(16))] for y, a in pau], C("F0C488"), pontas=((0, -0.8, 0), None))
    for s in (-1, 1):
        estrela(m, "Premio", C("E8433F"), (0, -0.5, s * 0.132), (0, 0, s), 0.125, fundo=False, alto=0.16)
    return m


# --------------------------------------------------------------------------------------------------------------- 3. o chinelo em brasa

CARVAO, CARVAO2, FOGO, LARANJA, CHAMA, CLARO, ACO = C("33283A"), C("4B3B4C"), C("FF4B1F"), C("FF8A1E"), C("FFC02E"), C("FFEFA0"), C("AEB6C8")


def recorta(poli, p, n):
    """O pedaço do contorno do lado de cá da linha (o ponto p e a normal n, que aponta para fora)."""
    out = []
    for a, b in zip(poli, poli[1:] + poli[:1]):
        da, db = (a[0] - p[0]) * n[0] + (a[1] - p[1]) * n[1], (b[0] - p[0]) * n[0] + (b[1] - p[1]) * n[1]
        if da <= 0:
            out.append(a)
        if (da < 0) != (db < 0) and abs(da - db) > 1e-9:
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def placas(contorno, sementes, fresta):
    """O contorno rachado em volta das sementes: cada placa é o lugar mais perto de uma delas, com a fresta entre as vizinhas e os cantos redondos."""
    out = []
    for i, s in enumerate(sementes):
        poli = contorno
        for j, o in enumerate(sementes):
            if i != j:
                d = math.hypot(o[0] - s[0], o[1] - s[1])
                n = ((o[0] - s[0]) / d, (o[1] - s[1]) / d)
                poli = recorta(poli, (s[0] + n[0] * (d - fresta) / 2, s[1] + n[1] * (d - fresta) / 2), n)
        junto = [p for k, p in enumerate(poli) if math.dist(p, poli[k - 1]) > 0.035]
        out.append(lp.rounded_outline(junto, 0.045, 1))
    return out


def chama(m, base, topo, r, cor, luz, vira=(0, 1, 0), n=10, torce=0.3, frente=None):
    """Uma chama gorducha: a barriga redonda embaixo e a ponta que se enrola para `vira`; dentro dela, do lado de quem olha, a língua clara."""
    b, d = Vector(base), Vector(topo) - Vector(base)
    v = Vector(vira) * d.length

    def meio(t):
        return b + d * t + v * torce * (t * t - 0.62 * t)
    for quem, k, sobe, tinta, mat in (("Chama", 1.0, 0.0, cor, ""), ("Lingua", 0.62, 0.62, luz, "Neon")):
        if quem == "Lingua" and frente is None:
            continue
        passa = Vector(frente) * r * sobe if frente is not None and quem == "Lingua" else Vector()
        aneis, tam = [], 1.0 if quem == "Chama" else 0.66
        for t, w in ((0.0, 0.62), (0.12, 0.88), (0.28, 1.0), (0.46, 0.9), (0.63, 0.62), (0.78, 0.36), (0.9, 0.17)):
            t *= tam
            eixo = (meio(t + 0.04) - meio(t - 0.04)).normalized()
            ax, _, dn = axes(tuple(eixo))
            c = meio(t) + passa
            aneis.append([tuple(c + (ax * math.cos(a) + dn * math.sin(a)) * r * w * k) for a in (2 * math.pi * i / n for i in range(n))])
        couro(m, quem, aneis, tinta, pontas=(None, tuple(meio(tam) + passa)), material=mat, liso=True)


def elo(m, label, cor, c, ao_longo, normal, comp, larg, r, seg=5, material="Metal"):
    """Um elo de corrente: o laço comprido no rumo `ao_longo`, deitado no plano de `normal`."""
    t = Vector(ao_longo).normalized()
    nn = Vector(normal)
    nn = (nn - t * nn.dot(t)).normalized()
    b = nn.cross(t)
    volta = [(comp, 0.42), (comp * 0.62, 1.0), (-comp * 0.62, 1.0), (-comp, 0.42), (-comp, -0.42), (-comp * 0.62, -1.0), (comp * 0.62, -1.0), (comp, -0.42)]
    m.loop(label, cor, [tuple(Vector(c) + t * a + b * larg * w) for a, w in volta], r, normal=tuple(nn), segments=seg, material=material)


def brasa():
    """O chinelo que ficou no fogão: a sola é carvão rachado, com o fogo passando por dentro, a ponta pegou e a tira é uma corrente que já está ficando vermelha."""
    m = Arma("RaraBrasa", view=(0.95, 1.15, -0.95))
    sola = Chinelo.outline(1.0)
    sementes = [(-0.17, -0.7), (0.17, -0.66), (0.33, -0.36), (-0.3, -0.4), (0.03, -0.38), (-0.17, -0.1), (0.2, -0.05), (-0.02, 0.2), (0.24, 0.34), (-0.23, 0.36), (0.02, 0.52), (-0.16, 0.74), (0.18, 0.72)]
    m.prism("Fogo", LARANJA, Chinelo.outline(0.965), 0.075, pos=(0, 0.0, 0), plane="XZ", material="Neon")
    for i, p in enumerate(placas(sola, sementes, 0.05)):
        cx, cz = sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
        r = sum(math.dist((cx, cz), a) for a in p) / len(p)

        def volta(y, dentro):
            k = 1 - dentro / r
            return [(cx + (a - cx) * k, y, cz + (b - cz) * k) for a, b in p]
        cor = CARVAO if i % 3 else CARVAO2
        couro(m, "Carvao", [volta(0.03, 0), volta(0.09, 0), volta(0.128, 0.035), volta(0.14, 0.09)], cor, pontas=(None, (cx, 0.146, cz)), fora=(0, 1, 0))
        couro(m, "Carvao", [volta(-0.03, 0), volta(-0.075, 0), volta(-0.105, 0.04)], cor, pontas=(None, (cx, -0.112, cz)), fora=(0, -1, 0))
    # as chamas da ponta: a do meio é a maior, e cada uma se enrola para um lado
    for base, topo, r, cor, vira in (((0.0, 0.08, -0.66), (0.04, 0.72, -1.2), 0.21, FOGO, (0.55, 0.1, 0)), ((-0.24, 0.05, -0.58), (-0.4, 0.5, -1.06), 0.165, LARANJA, (-0.6, 0.1, 0)), ((0.24, 0.05, -0.56), (0.42, 0.42, -1.04), 0.155, LARANJA, (0.6, 0.15, 0)),
                                     ((-0.37, 0.02, -0.36), (-0.6, 0.34, -0.62), 0.11, FOGO, (-0.5, 0.2, 0)), ((0.38, 0.02, -0.32), (0.6, 0.3, -0.56), 0.105, FOGO, (0.5, 0.2, 0))):
        chama(m, base, topo, r, cor, CHAMA if cor == FOGO else CLARO, vira=vira, frente=(0, 0.75, 0.5) if r > 0.12 else None)
    # a corrente no lugar da tira: perto do pino ela já ficou vermelha
    m.cylinder("Pino", ACO, 0.2, 0.065, pos=(0, 0.2, -0.4), segments=10, material="Metal")
    m.sphere("Pino", ACO, 0.115, pos=(0, 0.33, -0.4), segments=12, rings=8, scale=(1, 0.8, 1), material="Metal")
    m.dome("Fogo", CHAMA, 0.07, 0.03, pos=(0, 0.408, -0.4), segments=10, rings=2, material="Neon")
    for s in (-1, 1):
        em = na_linha(curve([(s * 0.07, 0.34, -0.4), (s * 0.19, 0.44, -0.24), (s * 0.3, 0.4, -0.04), (s * 0.375, 0.24, 0.1), (s * 0.385, 0.06, 0.16)], n=4))
        for i in range(5):
            u = 0.09 + 0.2 * i
            t = em(u + 0.05) - em(u - 0.05)
            elo(m, "Elo", FOGO if i == 0 else C("C96A5A") if i == 1 else ACO, tuple(em(u)), t, (0.2 * s, 1, 0.3) if i % 2 else (1, 0.1, 0.2), 0.12, 0.062, 0.036)
        m.cylinder("Pino", ACO, 0.06, 0.07, pos=(s * 0.355, 0.1, 0.16), rot=(0, 0, s * 70), segments=8, bevel=0.015, material="Metal")
    return m


# ----------------------------------------------------------------------------------------------------------------- 4. a cabra da peste


def na_pele(aneis):
    """A conta que acha o ponto e a normal em cima de uma pele: em(i, k, fora), com i entre as voltas e k em roda (os dois podem ser quebrados)."""
    n = len(aneis[0])

    def em(i, k, fora=0.0):
        i0 = int(min(max(i, 0), len(aneis) - 1.001))
        k0 = math.floor(k)
        f, g = i - i0, k - k0
        a, b, c, d = (Vector(aneis[i0 + x][(k0 + y) % n]) for x, y in ((0, 0), (0, 1), (1, 0), (1, 1)))
        p = (a * (1 - g) + b * g) * (1 - f) + (c * (1 - g) + d * g) * f
        nn = ((c + d) - (a + b)).cross((b + d) - (a + c)).normalized()
        meio = sum((Vector(q) for q in aneis[i0]), Vector()) / n
        nn = nn if nn.dot(p - meio) > 0 else -nn
        return p + nn * fora, nn
    return em


def pena(m, label, cor, a, b, larg, normal, grosso=0.03, arco=0.0, ponta=None, passos=(0.0, 0.16, 0.42, 0.7, 0.88, 0.97), cheio=(0.42, 0.78, 1.0, 0.98, 0.7, 0.34), n=6, material=""):
    """Uma pena (ou folha) gordinha de a até b: larga no meio, a ponta redonda (na cor `ponta`), arqueada para o lado da normal."""
    a, b, nn = Vector(a), Vector(b), Vector(normal).normalized()
    t = (b - a).normalized()
    lado = nn.cross(t).normalized()
    pts = [a + (b - a) * u + nn * arco * math.sin(math.pi * u) for u in passos]
    k = [larg * w for w in cheio]
    aneis = espinha(pts, k, [grosso * (0.5 + 0.5 * w) for w in cheio], [grosso * (0.5 + 0.5 * w) for w in cheio], n, lado=tuple(lado))
    ultimo = len(passos) - 2
    couro(m, label, aneis, (lambda i, _: ponta if ponta and i >= ultimo - 1 else cor), pontas=(tuple(a), tuple(b + nn * arco * 0.05)), material=material)


CHIFRE, CHIFRE2, SELA, SELA2, LENCO, CASCO = C("5B3326"), C("8A5638"), C("A8552D"), C("7A3A22"), C("E5383B"), C("3A2A30")


def cabra():
    """A cabra da peste: o pé de cabra virou bicho. A barra é o pescoço dela, a ponta de baixo é o casco (é o pé da cabra), os chifres dão a volta inteira e ela não
    está de bom humor."""
    m = Arma("RaraCabra", view=(0.95, 0.3, -1.3))
    # o pescoço: da barra ao pelo
    reta = [(0, -0.34, 0), (0, 0.1, 0), (0, 0.66, 0), (0, 0.92, 0.0), (0, 1.22, 0.01), (0, 1.56, 0.05), (0, 1.9, 0.08), (0, 2.2, 0.05), (0, 2.42, -0.02)]
    couro(m, "Pelo", espinha(reta, [0.15, 0.15, 0.15, 0.165, 0.205, 0.255, 0.3, 0.32, 0.27], [0.15, 0.15, 0.15, 0.17, 0.22, 0.28, 0.33, 0.33, 0.25], [0.15, 0.15, 0.15, 0.165, 0.2, 0.25, 0.3, 0.33, 0.3], 14), OURO)
    m.lathe("Cabo", SELA, [(0.15, -0.16), (0.182, -0.13), (0.185, -0.03), (0.166, 0.0), (0.185, 0.03), (0.185, 0.13), (0.166, 0.16), (0.185, 0.19), (0.185, 0.29), (0.166, 0.32), (0.185, 0.35), (0.185, 0.45), (0.166, 0.48), (0.185, 0.51), (0.182, 0.61), (0.15, 0.64)],
            segments=12)
    for y in (-0.19, 0.67):
        rosca(m, "Aro", OURO2, (0, y, 0), (0, 1, 0), 0.165, 0.04, seg=12, tubo_=6)
    # o casco rachado no meio, com o tufo por cima
    for s in (-1, 1):
        voltas_ = []
        for y, rx, rz, z in ((-0.36, 0.085, 0.13, 0.01), (-0.44, 0.105, 0.17, -0.02), (-0.6, 0.118, 0.215, -0.055), (-0.7, 0.118, 0.225, -0.07), (-0.735, 0.098, 0.2, -0.07)):
            voltas_.append([(s * 0.112 + rx * pot(math.sin(a), 2.5), y, z + rz * pot(-math.cos(a), 2.3)) for a in (2 * math.pi * k / 10 for k in range(10))])
        couro(m, "Casco", voltas_, CASCO, pontas=((s * 0.1, -0.33, 0.01), (s * 0.112, -0.745, -0.07)))
    for i in range(7):
        a = 2 * math.pi * i / 7
        d = Vector((math.sin(a), 0, -math.cos(a)))
        pena(m, "Tufo", OURO3, tuple(d * 0.1 + Vector((0, -0.24, 0))), tuple(d * 0.215 + Vector((0, -0.46, 0))), 0.085, tuple(d + Vector((0, 0.5, 0))), grosso=0.045, arco=0.03)
    # a cabeça
    dorso = [(0, 2.5, 0.36), (0, 2.54, 0.27), (0, 2.56, 0.1), (0, 2.52, -0.12), (0, 2.43, -0.36), (0, 2.31, -0.6), (0, 2.21, -0.8), (0, 2.14, -0.95), (0, 2.1, -1.06), (0, 2.09, -1.11)]
    cabeca = espinha(dorso, [0.08, 0.2, 0.29, 0.315, 0.275, 0.212, 0.19, 0.196, 0.165, 0.08], [0.08, 0.17, 0.26, 0.28, 0.245, 0.195, 0.16, 0.145, 0.115, 0.06], [0.08, 0.2, 0.29, 0.31, 0.28, 0.23, 0.195, 0.175, 0.135, 0.06], 16, e=2.15)
    couro(m, "Pelo", cabeca, lambda i, k: OURO3 if i >= 6 else OURO, pontas=((0, 2.49, 0.38), (0, 2.09, -1.12)))
    em = na_pele(cabeca)
    # a cara de poucos amigos
    for s in (-1, 1):
        lado = lambda k: k if s > 0 else 16 - k
        c, nn = em(3.75, lado(2.75), 0.0)
        m.dome("Fundo", CHIFRE, 0.145, 0.07, pos=tuple(c - nn * 0.01), rot=aim(tuple(nn)), segments=12, rings=2)
        m.sphere("Olho", C("FF5A1F"), 0.105, pos=tuple(c + nn * 0.045), segments=12, rings=8, material="Neon")
        eixo = Vector((0, -0.38, -1))
        eixo = (eixo - nn * eixo.dot(nn)).normalized()
        m.tube("Pupila", TINTA, [tuple(c + nn * 0.135 + eixo * a) for a in (-0.06, 0.06)], 0.026, segments=6, cap_rings=1)
        dentro_, _ = em(4.55, lado(1.0), 0.05)
        meio_, _ = em(3.95, lado(1.75), 0.095)
        fora_, _ = em(3.0, lado(2.35), 0.07)
        tubo(m, "Sobrancelha", CHIFRE, [tuple(dentro_), tuple(meio_), tuple(fora_)], [0.05, 0.068, 0.035], lados=7, liso=2)
        p, nn = em(8.1, lado(2.0), -0.004)
        m.dome("Fundo", CHIFRE, 0.042, 0.018, pos=tuple(p), rot=aim(tuple(nn)), scale=(1, 1, 0.7), segments=8, rings=1)
        # a orelha caída
        a, b = Vector((s * 0.26, 2.56, 0.08)), Vector((s * 0.72, 2.3, -0.08))
        pena(m, "Pelo", OURO, tuple(a), tuple(b), 0.13, (0, 0.55, -1), grosso=0.05, arco=0.03, passos=(0.0, 0.2, 0.5, 0.78, 0.94), cheio=(0.5, 0.9, 1.0, 0.72, 0.34), n=8)
        pena(m, "Orelha", C("F29A7A"), tuple(a.lerp(b, 0.16) + Vector((0, 0.02, -0.04))), tuple(a.lerp(b, 0.9) + Vector((0, 0.02, -0.04))), 0.075, (0, 0.55, -1), grosso=0.035, arco=0.03, passos=(0.0, 0.3, 0.7, 0.95), cheio=(0.5, 1.0, 0.85, 0.3))
        # os chifres: sobem, abrem e dão a volta para a frente
        linha, raios = curve([(s * 0.17, 2.68, 0.02), (s * 0.26, 2.98, 0.14), (s * 0.5, 3.15, 0.33), (s * 0.82, 3.1, 0.46), (s * 1.06, 2.84, 0.42), (s * 1.1, 2.52, 0.22), (s * 0.99, 2.33, -0.04), (s * 0.94, 2.35, -0.27)], [0.15, 0.158, 0.15, 0.135, 0.115, 0.09, 0.062, 0.026], 4)
        aneis = espinha(linha, [r * (1.0 if i % 2 else 0.86) for i, r in enumerate(raios)], [r * (1.0 if i % 2 else 0.86) for i, r in enumerate(raios)], [r * (1.0 if i % 2 else 0.86) for i, r in enumerate(raios)], 9, lado=(0, 0, -1))
        couro(m, "Chifre", aneis, lambda i, k: OURO3 if i >= len(aneis) - 6 else CHIFRE2 if i % 2 else CHIFRE, pontas=(None, linha[-1]))
    boca_ = [em(i, k, 0.004)[0] for i, k in ((5.9, 5.5), (6.9, 5.7), (7.9, 6.3), (8.35, 8.0), (7.9, 9.7), (6.9, 10.3), (5.9, 10.5))]
    tubo(m, "Boca", CHIFRE, [tuple(p) for p in boca_], [0.018, 0.026, 0.026, 0.026, 0.026, 0.026, 0.018], lados=6, liso=2, pontas=1)
    # o cavanhaque, e o capim que ela está mascando
    tubo(m, "Barba", C("FFF3D6"), [(0, 2.03, -0.84), (0, 1.86, -0.89), (0, 1.68, -0.84), (0, 1.54, -0.73)], [0.11, 0.115, 0.075, 0.018], lados=9, liso=2)
    p, _ = em(7.0, 10.4, 0.0)
    tubo(m, "Capim", C("6FBF4A"), [tuple(p), tuple(p + Vector((-0.16, 0.02, -0.12))), tuple(p + Vector((-0.34, 0.1, -0.16)))], [0.022, 0.02, 0.018], lados=5, liso=2, pontas=1)
    pena(m, "Capim", C("6FBF4A"), tuple(p + Vector((-0.31, 0.08, -0.16))), tuple(p + Vector((-0.52, 0.24, -0.2))), 0.055, (0, 0.6, -1), grosso=0.025)
    # o chapéu de cangaceiro: a meia-lua da frente com as estrelas
    h = lp.place((0.0, 2.8, -0.2), (-14, 0, 7))
    leva = lambda q: tuple(h @ Vector(q))
    m.sphere("Chapeu", SELA2, 0.225, pos=leva((0, 0.02, 0.1)), rot=(-14, 0, 7), scale=(1, 0.95, 0.85), segments=12, rings=7)
    meia = [(0.4 * math.cos(math.pi * i / 14), 0.02 + 0.34 * math.sin(math.pi * i / 14)) for i in range(15)]
    aba = []
    for i, (x, y) in enumerate(meia):
        k = 1.0
        aba.append([leva((x * k, y, -0.075)), leva((x * k * 1.03, y * 1.03, -0.045)), leva((x * k * 1.03, y * 1.03, -0.015)), leva((x * k, y, 0.015)), leva((x * 0.3, -0.03, 0.03)), leva((x * 0.3, -0.03, -0.09))])
    couro(m, "Chapeu", aba, SELA)
    couro(m, "Chapeu", [[leva((x, y, z)) for x, y in meia] for z in (-0.075,)] + [[leva((x * 0.02, 0.0, -0.09)) for x, y in meia]], SELA, fecha=False, fora=(0, 0, -1))
    tubo(m, "Vira", OURO3, [leva((x * 1.03, y * 1.03, -0.035)) for x, y in meia], 0.032, lados=6, pontas=1)
    estrela(m, "Estrela", BRANCO, leva((0, 0.19, -0.085)), h.to_3x3() @ Vector((0, 0, -1)), 0.115, fundo=False, alto=0.2)
    for s in (-1, 1):
        estrela(m, "Estrela", BRANCO, leva((s * 0.22, 0.12, -0.085)), h.to_3x3() @ Vector((0, 0, -1)), 0.075, fundo=False, alto=0.2, giro=0.3 * s)
    # o lenço no pescoço, com o nó atrás
    rosca(m, "Lenco", LENCO, (0, 1.5, 0.04), (0, 1, -0.18), 0.255, 0.085, seg=16, tubo_=7, oval=(1, 1.06))
    bico = []
    for y, meio_a, r in ((1.5, 1.25, 0.325), (1.36, 1.0, 0.33), (1.2, 0.68, 0.325), (1.06, 0.34, 0.31)):
        fora_ = [(r * math.sin(a), y, 0.04 - r * math.cos(a) - 0.02) for a in (meio_a * (j / 3 - 1) for j in range(7))]
        aqui = [(p[0] * 0.86, y, p[2] + 0.055) for p in reversed(fora_)]
        bico.append(fora_ + aqui)
    couro(m, "Lenco", bico, LENCO, pontas=(None, (0, 0.95, -0.27)))
    for y, a in ((1.4, -0.55), (1.4, 0.55), (1.38, 0.0), (1.22, -0.3), (1.22, 0.3), (1.08, 0.0)):
        r = 0.332
        m.dome("Bolinha", BRANCO, 0.036, 0.018, pos=(r * math.sin(a), y, 0.02 - r * math.cos(a)), rot=aim((math.sin(a), 0, -math.cos(a))), segments=7, rings=1)
    m.sphere("Lenco", LENCO, 0.085, pos=(0, 1.55, 0.4), segments=8, rings=6)
    for s in (-1, 1):
        pena(m, "Lenco", LENCO, (0, 1.55, 0.41), (s * 0.26, 1.3, 0.56), 0.1, (0, 0.4, 1), grosso=0.03, arco=0.02)
    return m


# ------------------------------------------------------------------------------------------------------------------ 5. o Via Láctea

NOITE, NOITE2, NOITE3, NEBULA, LEITE, LUA = C("2B1B66"), C("4A2AA8"), C("7B3FE4"), C("D45BE8"), C("F6ECFF"), C("FFE28A")


def galaxia():
    """O estilingue Via Láctea: o cabo é um pedaço de noite com o leite de estrelas enrolado, no meio da forquilha mora um planeta de anel, uma ponta tem a lua e a
    outra a estrela. O elástico é luz, e a pedra é um planetinha."""
    m = Arma("RaraGalaxia", view=(0.75, 0.42, -1.4))
    noite = lambda y: NEBULA if y < -0.42 else NOITE3 if y < -0.18 else NOITE2 if y < 0.12 else NOITE
    ys = [(-0.62, 0.08), (-0.6, 0.15), (-0.53, 0.2), (-0.44, 0.205), (-0.36, 0.178), (-0.28, 0.168), (-0.18, 0.172), (0.0, 0.176), (0.12, 0.174), (0.3, 0.168), (0.45, 0.172), (0.6, 0.2)]
    volta = lambda y, r, n=16: [(r * math.sin(2 * math.pi * k / n), y, r * math.cos(2 * math.pi * k / n)) for k in range(n)]
    couro(m, "Noite", [volta(y, r) for y, r in ys], lambda i, k: noite(ys[max(i, 0)][0]), pontas=((0, -0.64, 0), None))
    # o leite de estrelas: a faixa que sobe enrolada
    raio = lambda y: tabela(y, (-0.5, 0.2), (-0.36, 0.176), (0.0, 0.176), (0.45, 0.172), (0.6, 0.2))
    fita = []
    for i in range(27):
        u = i / 26
        y, a = -0.5 + 0.98 * u, 2.6 + u * 2 * math.pi * 1.6
        w = 0.075 * math.sin(math.pi * min(1, 0.08 + u * 0.96)) ** 0.5
        r = raio(y) + 0.004
        d = Vector((math.sin(a), 0, math.cos(a)))
        fita.append([tuple(d * r + Vector((0, y - w, 0))), tuple(d * (r + 0.022) + Vector((0, y - w * 0.5, 0))), tuple(d * (r + 0.022) + Vector((0, y + w * 0.5, 0))), tuple(d * r + Vector((0, y + w, 0)))])
    couro(m, "Leite", fita, LEITE, fecha=False, fora=None)
    # o planeta de anel no meio da forquilha
    c, r = Vector((0, 0.82, 0)), 0.34
    lat = [math.radians(a) for a in (-90, -66, -48, -30, -14, 4, 20, 38, 56, 72, 90)]
    faixas = [C("FF8A5C"), C("FFB56B"), C("FFB56B"), C("FF8A5C"), C("FFD79A"), C("FFD79A"), C("FF7F8E"), C("FFB56B"), C("FF8A5C"), C("FF8A5C")]
    giro = lp.place(tuple(c), (16, 0, -20))
    couro(m, "Planeta", [[(r * math.cos(a) * math.sin(2 * math.pi * k / 18), r * math.sin(a), r * math.cos(a) * math.cos(2 * math.pi * k / 18)) for k in range(18)] for a in lat[1:-1]], lambda i, k: faixas[i + 1], pontas=((0, -r, 0), (0, r, 0)), onde=giro)
    for a, b, tinta in ((0.46, 0.575, LUA), (0.6, 0.71, NEBULA)):
        perfil = [(a, 0), (a + 0.03, 0.022), (b - 0.03, 0.022), (b, 0), (b - 0.03, -0.022), (a + 0.03, -0.022)]
        couro(m, "Anel", [[(x * math.sin(t), y, x * math.cos(t)) for x, y in perfil] for t in (2 * math.pi * k / 30 for k in range(31))], tinta, onde=giro)
    # os dois braços: da noite para a nebulosa
    for s in (-1, 1):
        linha, raios = curve([(s * 0.12, 0.9, 0), (s * 0.35, 1.02, 0.01), (s * 0.5, 1.2, 0.03), (s * 0.525, 1.4, 0.045), (s * 0.5, 1.6, 0.05)], [0.14, 0.135, 0.125, 0.118, 0.12], 3)
        aneis = espinha(linha, raios, raios, raios, 12, lado=(0, 0, -1))
        couro(m, "Noite", aneis, lambda i, k: NOITE2 if i < 4 else NOITE3 if i < 8 else NEBULA, pontas=(None, (s * 0.495, 1.68, 0.05)))
        # o elástico de luz: o laço no braço e a tira até a bolsinha
        rosca(m, "Band", C("6CF5FF"), (s * 0.525, 1.35, 0.043), (s * -0.03, 1, 0), 0.128, 0.034, seg=12, tubo_=6, material="Neon")
        tubo(m, "Band", C("6CF5FF"), [(s * 0.5, 1.35, 0.17), (s * 0.34, 1.29, 0.29), (s * 0.15, 1.22, 0.375)], [0.034, 0.03, 0.036], lados=6, liso=3, material="Neon")
    # uma ponta é a estrela, a outra é a lua
    estrela(m, "Estrela", LUA, (-0.5, 1.765, 0.05), (0.1, 0.1, -1), 0.245, dentro=0.55, alto=0.36, giro=0.12)
    arco = [math.radians(a) for a in range(-128, 129, 32)]
    lua = [(0.5 + 0.03 + 0.135 * math.sin(a + 0.9), 1.775 + 0.135 * math.cos(a + 0.9), 0.05) for a in arco]
    tubo(m, "Lua", LUA, lua, [0.02, 0.055, 0.08, 0.094, 0.1, 0.094, 0.08, 0.055, 0.02], lados=9, liso=2)
    # a bolsinha e o planetinha
    m.sphere("Pouch", NEBULA, 0.17, pos=(0, 1.2, 0.37), scale=(1.3, 0.85, 0.62), segments=12, rings=8)
    m.sphere("Stone", C("35D6B4"), 0.15, pos=(0, 1.24, 0.28), segments=14, rings=10)
    anel = lp.place((0, 1.24, 0.28), (20, 0, 24))
    couro(m, "Stone", [[(x * math.sin(t), y, x * math.cos(t)) for x, y in ((0.185, 0), (0.215, 0.018), (0.25, 0), (0.215, -0.018))] for t in (2 * math.pi * k / 20 for k in range(21))], LUA, onde=anel)
    # as estrelas: umas de luz, espalhadas na noite
    for y, a, t in ((-0.52, 0.4, 0.03), (-0.3, 2.9, 0.022), (-0.33, 5.3, 0.028), (-0.05, 0.9, 0.024), (0.02, 4.1, 0.03), (0.3, 2.2, 0.026), (0.33, 5.4, 0.022), (-0.12, 3.0, 0.02), (0.44, 0.7, 0.03), (0.48, 3.7, 0.024)):
        d = Vector((math.sin(a), 0, math.cos(a)))
        m.dome("Brilho", C("FFFBE0"), t, t * 0.8, pos=tuple(d * (raio(y) + 0.002) + Vector((0, y, 0))), rot=aim(tuple(d)), segments=6, rings=1, material="Neon")
    for s, y, x in ((-1, 1.13, 0.4), (1, 1.1, 0.36), (-1, 1.48, 0.52), (1, 1.5, 0.52)):
        for z in (-1, 1):
            m.dome("Brilho", C("FFFBE0"), 0.024, 0.02, pos=(s * x, y, 0.03 + z * 0.118), rot=aim((0, 0, z)), segments=6, rings=1, material="Neon")
    estrela(m, "Estrela", LUA, (0, 0.24, -0.172), (0, 0, -1), 0.1, fundo=False, alto=0.25)
    estrela(m, "Estrela", LUA, (0, 0.24, 0.172), (0, 0, 1), 0.1, fundo=False, alto=0.25)
    return m


# ----------------------------------------------------------------------------------------------------------------------- 6. o taco-cuco

NOGUEIRA, NOGUEIRA2, MEL, TELHA, TELHA2, CREME, FOLHA, FOLHA2, LATAO = C("5C321F"), C("7D4527"), C("C98240"), C("C23B2E"), C("E0573C"), C("FFF1D4"), C("3E9B4F"), C("66BF5A"), C("FFC53D")


def cuco():
    """O taco-cuco: um relógio de cuco inteiro na ponta do taco, com o lambrequim de casa antiga, o cuco berrando na mola, as duas pinhas penduradas e a corda atrás."""
    m = Arma("RaraCuco", view=(0.95, 0.3, -1.35))
    m.spin("Cuco", (0, 2.96, -0.3), (0, 0, 1))
    m.spin("Mola", (0, 2.96, -0.3), (0, 0, 1))
    # o cabo torneado
    m.lathe("Cabo", NOGUEIRA2, [(0.0, -0.9), (0.14, -0.89), (0.215, -0.83), (0.235, -0.75), (0.21, -0.67), (0.165, -0.6), (0.168, -0.3), (0.178, 0.0), (0.172, 0.3), (0.165, 0.56), (0.21, 0.64), (0.225, 0.72), (0.19, 0.8), (0.145, 0.88), (0.15, 1.1), (0.185, 1.36), (0.26, 1.58), (0.36, 1.74), (0.4, 1.84)],
            segments=14)
    m.lathe("Couro", NOGUEIRA, [(0.165, -0.5), (0.186, -0.47), (0.19, -0.2), (0.192, 0.0), (0.19, 0.2), (0.186, 0.44), (0.165, 0.47)], segments=14)
    for y, r in ((-0.56, 0.17), (0.53, 0.17), (0.88, 0.15)):
        rosca(m, "Latao", LATAO, (0, y, 0), (0, 1, 0), r, 0.036, seg=14, tubo_=6)
    # a casa
    corpo = lp.rounded_outline([(-0.56, 1.92), (0.56, 1.92), (0.56, 2.78), (0.0, 3.36), (-0.56, 2.78)], 0.07, 3)
    m.prism("Casa", MEL, corpo, 0.66, plane="XY", bevel=0.045)
    m.box("Base", NOGUEIRA2, (1.36, 0.16, 0.86), pos=(0, 1.9, 0), bevel=0.05, segments=2)
    # o telhado: três fiadas de telha de cada lado, uma por cima da outra, e a cumeeira
    ang = 46.0
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for s in (-1, 1):
        for i in range(3):
            d = 0.2 + 0.36 * i
            x, y = d * ca, 3.5 - d * sa
            m.box("Telha", TELHA2 if i % 2 else TELHA, (0.42, 0.11, 1.0), pos=(s * (x + 0.035 * sa), y + 0.035 * ca, 0), rot=(0, 0, -s * (ang - 7)), bevel=0.045, segments=2)
        # o lambrequim: a renda de madeira branca na beirada, dos dois lados
        for z in (-0.475, 0.475):
            for i in range(5):
                d = 0.16 + 0.215 * i
                m.sphere("Renda", CREME, 0.115, pos=(s * d * ca, 3.41 - d * sa - 0.045, z), scale=(1, 1, 0.42), segments=9, rings=6)
    m.tube("Cumeeira", TELHA2, [(0, 3.53, -0.52), (0, 3.53, 0.52)], 0.1, segments=9, cap_rings=2)
    # as folhas entalhadas: no alto, dos lados do mostrador e embaixo
    for z in (-0.5,):
        for x1, y1, larg, tinta in ((-0.34, 3.5, 0.11, FOLHA2), (0.34, 3.5, 0.11, FOLHA2), (-0.17, 3.68, 0.11, FOLHA), (0.17, 3.68, 0.11, FOLHA)):
            pena(m, "Folha", tinta, (x1 * 0.12, 3.42, z - 0.05), (x1, y1, z - 0.07), larg, (0, 0.15, -1), grosso=0.035, arco=0.04)
    m.sphere("Bolota", LATAO, 0.075, pos=(0, 3.46, -0.58), segments=9, rings=7)
    for s in (-1, 1):
        pena(m, "Folha", FOLHA, (s * 0.44, 2.0, -0.36), (s * 0.6, 2.42, -0.4), 0.1, (0, 0, -1), grosso=0.035, arco=0.04)
        pena(m, "Folha", FOLHA2, (s * 0.44, 2.0, -0.38), (s * 0.78, 2.12, -0.4), 0.09, (0, 0, -1), grosso=0.035, arco=0.04)
    # o mostrador, marcando a hora da fuga
    m.cylinder("Mostrador", CREME, 0.07, 0.33, pos=(0, 2.34, -0.35), axis="Z", segments=22, bevel=0.015)
    rosca(m, "Latao", LATAO, (0, 2.34, -0.375), (0, 0, 1), 0.34, 0.042, seg=22, tubo_=6)
    for i in range(12):
        a = 2 * math.pi * i / 12
        x, y = 0.26 * math.sin(a), 2.34 + 0.26 * math.cos(a)
        if i % 3 == 0:
            m.box("Numero", NOGUEIRA, (0.05, 0.095, 0.03), pos=(x, y, -0.388), rot=(0, 0, -math.degrees(a)))
        else:
            m.dome("Numero", NOGUEIRA, 0.022, 0.012, pos=(x, y, -0.384), rot=aim((0, 0, -1)), segments=6, rings=1)
    for a, comp, r in ((math.radians(52), 0.14, 0.03), (math.radians(-28), 0.2, 0.024)):
        tubo(m, "Ponteiro", TINTA, [(0, 2.34, -0.41), (comp * math.sin(a), 2.34 + comp * math.cos(a), -0.41)], [r, r * 0.75], lados=6, pontas=1)
    m.dome("Latao", LATAO, 0.045, 0.03, pos=(0, 2.34, -0.42), rot=aim((0, 0, -1)), segments=8, rings=2)
    # a portinha aberta
    vao = [(0.2 * math.cos(math.pi * i / 10), 2.98 + 0.2 * math.sin(math.pi * i / 10)) for i in range(11)] + [(-0.2, 2.76), (0.2, 2.76)]
    m.prism("Vao", TINTA, vao, 0.05, pos=(0, 0, -0.33), plane="XY")
    m.tube("Batente", CREME, [(0.215, 2.75, -0.345)] + [(0.215 * math.cos(math.pi * i / 8), 2.98 + 0.215 * math.sin(math.pi * i / 8), -0.345) for i in range(9)] + [(-0.215, 2.75, -0.345)], 0.035, segments=6, cap_rings=1)
    for s in (-1, 1):
        folha_ = lp.rounded_outline([(0.0, 2.77), (0.19, 2.77), (0.19, 3.0), (0.1, 3.14), (0.0, 3.17)], 0.03, 2)
        m.prism("Porta", FOLHA, [(x, y - 2.96) for x, y in folha_], 0.045, pos=(s * 0.235, 2.96, -0.36), rot=(0, 62 if s > 0 else 180 - 62, 0), plane="XY", bevel=0.012)
    # o cuco: amarelo, descabelado, de bico escancarado
    passos_ = 34
    mola = [(0.085 * math.cos(2 * math.pi * 4.5 * i / passos_), 2.93 + 0.085 * math.sin(2 * math.pi * 4.5 * i / passos_), -0.3 - 0.5 * i / passos_) for i in range(passos_ + 1)]
    m.tube("Mola", C("C9D2E3"), mola, 0.024, segments=5, cap_rings=1, material="Metal")
    b = Vector((0, 2.95, -0.98))
    AMARELO, LARANJA_ = C("FFD42E"), C("FF8A1F")
    m.sphere("Cuco", AMARELO, 0.25, pos=tuple(b), scale=(0.98, 1.05, 0.95), segments=16, rings=11)
    m.dome("Cuco", CREME, 0.17, 0.05, pos=tuple(b + Vector((0, -0.09, -0.19))), rot=aim((0, -0.45, -1)), segments=10, rings=2)
    for s in (-1, 1):
        o = b + Vector((s * 0.105, 0.12, -0.175))
        m.sphere("Cuco", BRANCO, 0.092, pos=tuple(o), segments=11, rings=8)
        m.dome("Cuco", TINTA, 0.045, 0.03, pos=tuple(o + Vector((-s * 0.012, 0.0, -0.075))), rot=aim((-s * 0.15, 0, -1)), segments=8, rings=2)
        pena(m, "Cuco", C("F2A91E"), tuple(b + Vector((s * 0.2, 0.02, 0.05))), tuple(b + Vector((s * 0.5, 0.2, 0.12))), 0.11, (s * 0.1, 0.5, -1), grosso=0.04, arco=0.03)
    pena(m, "Cuco", LARANJA_, tuple(b + Vector((0, 0.035, -0.2))), tuple(b + Vector((0, 0.1, -0.47))), 0.095, (0, 1, 0.2), grosso=0.05, arco=0.03, passos=(0, 0.3, 0.7, 0.95), cheio=(1.0, 0.85, 0.5, 0.18))
    pena(m, "Cuco", LARANJA_, tuple(b + Vector((0, -0.03, -0.2))), tuple(b + Vector((0, -0.16, -0.4))), 0.08, (0, 1, -0.4), grosso=0.035, arco=-0.02, passos=(0, 0.3, 0.7, 0.95), cheio=(1.0, 0.85, 0.5, 0.2))
    m.sphere("Cuco", C("D9304F"), 0.06, pos=tuple(b + Vector((0, -0.01, -0.24))), scale=(1.1, 0.75, 1.3), segments=8, rings=6)
    for x, y in ((-0.1, 0.42), (0.0, 0.46), (0.11, 0.4)):
        pena(m, "Cuco", C("F2A91E"), tuple(b + Vector((x * 0.3, 0.22, 0.0))), tuple(b + Vector((x, y - 0.02, 0.07))), 0.045, (0, 0.2, -1), grosso=0.03)
    # as pinhas penduradas
    for s, y0 in ((-1, 1.14), (1, 0.94)):
        x, z = s * 0.4, -0.14
        contas = [(x, 1.84 - (1.84 - y0 - 0.12) * i / 14, z) for i in range(15)]
        m.tube("Latao", LATAO, contas, [0.034 if i % 2 else 0.014 for i in range(15)], segments=6, cap_rings=1)
        niveis, voltas_ = 6, []
        for j in range(niveis):
            u = (j + 0.5) / niveis
            r = 0.165 * math.sin(math.pi * (0.16 + 0.76 * u)) ** 0.8
            for dy, k_ in ((0.0, 0.74), (-0.052, 1.16)):
                volta_ = []
                for k in range(12):
                    a = 2 * math.pi * (k + (j % 2)) / 12
                    bico_ = 1.1 if k % 2 == 0 else 0.86
                    volta_.append((x + r * k_ * bico_ * math.sin(a), y0 + 0.14 - 0.36 * j / niveis + dy - (0.02 if k % 2 == 0 and k_ > 1 else 0), z + r * k_ * bico_ * math.cos(a)))
                voltas_.append(volta_)
        couro(m, "Pinha", voltas_, lambda i, k: C("8A4B28") if i % 2 else C("B86F3A"), pontas=((x, y0 + 0.17, z), (x, y0 - 0.26, z)))
    # a corda, atrás
    m.cylinder("Latao", LATAO, 0.26, 0.045, pos=(0, 2.4, 0.44), axis="Z", segments=8)
    for s in (-1, 1):
        rosca(m, "Latao", LATAO, (s * 0.13, 2.4, 0.58), (0, 0, 1), 0.105, 0.038, seg=12, tubo_=6, oval=(1.15, 1))
    return m


# ------------------------------------------------------------------------------------------------------------------ 7. a arara de joia

AZUL, AZUL2, AZUL3, BICO, AMARELO, RUBI, VELUDO, DIAMANTE = C("1D4FE0"), C("3E8BFF"), C("15309C"), C("2C2838"), C("FFD21F"), C("F0305F"), C("9B1B3F"), C("E6FBFF")


def pedra(m, label, cor, c, para, r, alto=0.55, n=8, cinto=None):
    """Uma pedra lapidada bem arredondada, com o aro de ouro em volta (cinto)."""
    d = Vector(para).normalized()
    ax, _, dn = axes(tuple(d))
    c = Vector(c)
    volta = lambda rr, h, g: [tuple(c + (ax * math.sin(2 * math.pi * (k + g) / n) + dn * math.cos(2 * math.pi * (k + g) / n)) * rr + d * h) for k in range(n)]
    couro(m, label, [volta(r, 0, 0), volta(r * 0.86, r * alto * 0.6, 0.0), volta(r * 0.5, r * alto, 0.0)], cor, pontas=(None, tuple(c + d * r * alto * 1.02)), fora=tuple(d))
    if cinto:
        rosca(m, "Ouro", cinto, tuple(c), tuple(d), r * 1.04, r * 0.2, seg=max(10, n), tubo_=5)


def arara():
    """A arara-azul de joia, voando deitada: o bico é o cano, a coleira é de diamante, as asas vêm fechadas (e abrem na cena) e o rabo é um leque. O cabo é o poleiro."""
    m = Arma("RaraArara", view=(1.4, 0.6, -0.95))
    m.spin("AsaD", (0.36, 1.06, -0.72), (0, 0, 1))
    m.spin("AsaE", (-0.36, 1.06, -0.72), (0, 0, 1))
    pts = [(0, 1.06, 0.6), (0, 1.03, 0.42), (0, 0.97, 0.12), (0, 0.9, -0.22), (0, 0.88, -0.54), (0, 0.94, -0.84), (0, 1.02, -1.08), (0, 1.05, -1.3), (0, 1.02, -1.48), (0, 0.98, -1.58)]
    corpo = espinha(pts, [0.12, 0.22, 0.34, 0.4, 0.395, 0.35, 0.355, 0.355, 0.29, 0.18], [0.1, 0.17, 0.26, 0.32, 0.33, 0.32, 0.345, 0.33, 0.25, 0.15], [0.1, 0.2, 0.34, 0.42, 0.42, 0.36, 0.34, 0.34, 0.28, 0.17], 18, liso=2)
    couro(m, "Pena", corpo, AZUL, pontas=((0, 1.07, 0.66), (0, 0.98, -1.62)))
    em = na_pele(corpo)
    # o bico: a parte de cima é o gancho, a de baixo abre no grito
    alto = espinha([(0, 1.02, -1.36), (0, 1.05, -1.55), (0, 1.03, -1.74), (0, 0.95, -1.92), (0, 0.82, -2.05), (0, 0.67, -2.1), (0, 0.56, -2.08)], [0.25, 0.255, 0.23, 0.185, 0.13, 0.075, 0.02], [0.22, 0.23, 0.215, 0.18, 0.13, 0.075, 0.02], [0.13, 0.14, 0.13, 0.11, 0.09, 0.06, 0.02], 14, e=2.2, liso=2)
    couro(m, "Bico", alto, BICO, pontas=(None, (0, 0.54, -2.07)))
    baixo = espinha([(0, 0.78, -1.36), (0, 0.7, -1.52), (0, 0.63, -1.68), (0, 0.6, -1.82), (0, 0.62, -1.9)], [0.2, 0.2, 0.17, 0.11, 0.03], [0.09, 0.09, 0.075, 0.05, 0.02], [0.13, 0.14, 0.12, 0.075, 0.02], 12, e=2.2, liso=2)
    couro(m, "Bico", baixo, BICO, pontas=(None, (0, 0.63, -1.92)))
    m.sphere("Lingua", C("E8506A"), 0.1, pos=(0, 0.82, -1.62), scale=(1.1, 0.6, 1.7), segments=10, rings=7)
    for s in (-1, 1):
        # a pele amarela em volta do olho e na beirada do bico
        lado = lambda k: k if s > 0 else 18 - k
        p, nn = em(13.6, lado(3.7), 0.0)
        m.dome("Amarelo", AMARELO, 0.155, 0.045, pos=tuple(p - nn * 0.012), rot=aim(tuple(nn)), segments=14, rings=2)
        m.sphere("Olho", TINTA, 0.088, pos=tuple(p + nn * 0.02), segments=12, rings=8)
        m.dome("Olho", BRANCO, 0.026, 0.016, pos=tuple(p + nn * 0.1 + Vector((0, 0.035, -0.02))), rot=aim(tuple(nn)), segments=7, rings=1)
        # a pálpebra de quem se acha
        t = Vector((0, 0.12, -1))
        t = (t - nn * t.dot(nn)).normalized()
        cima_ = nn.cross(t)
        cima_ = cima_ if cima_.y > 0 else -cima_
        tubo(m, "Palpebra", AZUL3, [tuple(p + nn * 0.06 + cima_ * 0.055 - t * 0.12), tuple(p + nn * 0.1 + cima_ * 0.075), tuple(p + nn * 0.06 + cima_ * 0.04 + t * 0.12)], [0.03, 0.045, 0.03], lados=7, liso=2, pontas=1)
        tubo(m, "Amarelo", AMARELO, [(s * 0.17, 0.98, -1.545), (s * 0.235, 0.84, -1.5), (s * 0.2, 0.68, -1.44), (s * 0.08, 0.59, -1.42)], [0.035, 0.055, 0.055, 0.03], lados=7, liso=2, pontas=1)
    # o topete
    for x, y, z in ((0, 1.62, -0.98), (-0.1, 1.53, -0.92), (0.1, 1.53, -0.92)):
        pena(m, "Pena", AZUL2, (x * 0.5, 1.34, -1.18), (x, y, z), 0.075, (0, 0.6, -1), grosso=0.035, arco=0.04)
    # a coleira
    centro, eixo = Vector((0, 0.93, -0.86)), Vector((0, 0.22, -1)).normalized()
    rosca(m, "Ouro", OURO, tuple(centro), tuple(eixo), 0.365, 0.055, seg=22, tubo_=6, oval=(1.0, 0.98))
    ax, _, dn = axes(tuple(eixo))
    for i in range(11):
        a = 2 * math.pi * (i + 0.5) / 11 if False else 2 * math.pi * i / 11
        d = ax * math.sin(a) + dn * math.cos(a)
        if d.y < -0.94:
            continue
        pedra(m, "Diamante", DIAMANTE, tuple(centro + d * 0.41), tuple(d), 0.075, n=6)
    pedra(m, "Rubi", RUBI, (0, 0.5, -0.99), (0, -0.25, -1), 0.13, alto=0.6, n=8, cinto=OURO)
    # as asas fechadas: três andares de pena, a beirada de ouro e uma esmeralda no ombro
    for s, nome in ((1, "AsaD"), (-1, "AsaE")):
        q = lambda x, y, z: (s * x, y, z)
        for z0, y0, z1, y1, larg, tinta, x0, x1 in ((-0.1, 0.74, 0.92, 0.98, 0.105, AZUL3, 0.4, 0.2), (-0.14, 0.86, 1.02, 1.1, 0.105, AZUL3, 0.425, 0.21), (-0.18, 0.98, 0.98, 1.22, 0.105, AZUL3, 0.43, 0.22), (-0.2, 1.1, 0.8, 1.31, 0.1, AZUL3, 0.41, 0.22),
                                                   (-0.48, 0.72, 0.36, 0.82, 0.115, AZUL2, 0.45, 0.36), (-0.52, 0.86, 0.44, 0.97, 0.12, AZUL2, 0.475, 0.375), (-0.54, 1.0, 0.4, 1.12, 0.12, AZUL2, 0.47, 0.37), (-0.52, 1.13, 0.26, 1.24, 0.1, AZUL2, 0.43, 0.35)):
            pena(m, nome, tinta, q(x0, y0, z0), q(x1, y1, z1), larg, (s, 0.12, 0.06), grosso=0.045, arco=0.03, ponta=OURO if tinta == AZUL2 else AMARELO)
        ombro = espinha([(s * 0.36, 0.98, -0.98), (s * 0.42, 0.97, -0.86), (s * 0.46, 0.95, -0.66), (s * 0.475, 0.94, -0.42), (s * 0.46, 0.95, -0.2)], [0.03, 0.05, 0.065, 0.06, 0.03], [0.09, 0.2, 0.27, 0.27, 0.17], [0.09, 0.2, 0.28, 0.28, 0.18], 12, liso=2)
        couro(m, nome, ombro, AZUL, pontas=(q(0.35, 0.98, -1.0), q(0.45, 0.95, -0.12)))
        pedra(m, nome, C("23C58A"), q(0.53, 0.98, -0.62), (s, 0.08, -0.1), 0.115, n=8)
        rosca(m, nome, OURO, q(0.53, 0.98, -0.62), (s, 0.08, -0.1), 0.12, 0.028, seg=12, tubo_=5)
    # o rabo em leque
    for i, a in enumerate((-26, -13, 0, 13, 26)):
        t = math.radians(a)
        comp = 1.0 if abs(a) < 20 else 0.84
        ini = Vector((0.05 * i - 0.1, 1.05, 0.46))
        fim = ini + Vector((math.sin(t) * comp, 0.34 * comp - abs(a) * 0.003, math.cos(t) * comp))
        pena(m, "Rabo", AZUL if i % 2 else AZUL2, tuple(ini), tuple(fim), 0.14, (0, 1, -0.33), grosso=0.035, arco=0.06, ponta=OURO, passos=(0.0, 0.2, 0.5, 0.78, 0.92, 0.985), cheio=(0.4, 0.62, 0.9, 1.0, 0.72, 0.32))
    # o poleiro: o cabo de veludo com as pontas de ouro, e as patas agarradas nele
    cabo = [(0, 0.66, -0.06), (0, 0.46, -0.01), (0, 0.1, 0.08), (0, -0.28, 0.17), (0, -0.46, 0.21)]
    couro(m, "Veludo", espinha(cabo, [0.2, 0.215, 0.225, 0.225, 0.22], [0.2, 0.22, 0.23, 0.23, 0.225], [0.2, 0.22, 0.23, 0.23, 0.225], 14, e=2.5, liso=2), VELUDO)
    pe = espinha([(0, -0.4, 0.198), (0, -0.46, 0.212), (0, -0.54, 0.23), (0, -0.6, 0.244)], [0.225, 0.255, 0.255, 0.2], [0.23, 0.26, 0.26, 0.2], [0.23, 0.26, 0.26, 0.2], 14, e=2.5)
    couro(m, "Ouro", pe, OURO, pontas=((0, -0.4, 0.2), (0, -0.62, 0.248)))
    pedra(m, "Rubi", RUBI, (0, -0.51, -0.05), (0, 0.2, -1), 0.085, n=8, cinto=OURO)
    for s in (-1, 1):
        for j, z in enumerate((-0.14, 0.0)):
            tubo(m, "Pata", C("4A4658"), [(s * 0.17, 0.62, -0.02 + z), (s * 0.26, 0.5, -0.1 + z), (s * 0.27, 0.36, -0.12 + z), (s * 0.24, 0.24, -0.1 + z)], [0.06, 0.06, 0.052, 0.02], lados=7, liso=2, pontas=1)
    rosca(m, "Ouro", OURO, (0, 0.27, -0.4), (1, 0, 0), 0.185, 0.042, seg=18, tubo_=6)
    tubo(m, "Ouro", OURO, [(0, 0.45, -0.36), (0, 0.3, -0.4), (0, 0.2, -0.34)], [0.05, 0.045, 0.035], lados=6, liso=2, pontas=1)
    return m


# ------------------------------------------------------------------------------------------------------------------- 8. o porco-cofre

ROSA, ROSA2, CARTOLA, FITA, NOTA, NOTA2 = C("FF9DB0"), C("E86A86"), C("2B2A3C"), C("D7263D"), C("1F8F57"), C("14693F")


def moeda(m, c, para, r=0.2, grosso=0.055, seg=14, cor=OURO, miolo=OURO2):
    """Uma moeda gordinha: a beirada alta e o fundo mais escuro, dos dois lados."""
    d = Vector(para).normalized()
    ax, _, dn = axes(tuple(d))
    c = Vector(c)
    volta = lambda rr, h: [tuple(c + (ax * math.sin(2 * math.pi * k / seg) + dn * math.cos(2 * math.pi * k / seg)) * rr + d * h) for k in range(seg)]
    g = grosso / 2
    couro(m, "Moeda", [volta(r * 0.72, -g * 0.7), volta(r * 0.8, -g), volta(r * 0.94, -g), volta(r, -g * 0.55), volta(r, g * 0.55), volta(r * 0.94, g), volta(r * 0.8, g), volta(r * 0.72, g * 0.7)], lambda i, k: miolo if i in (-1, 7) else cor,
          pontas=(tuple(c - d * g * 0.7), tuple(c + d * g * 0.7)))


def porco():
    """O porco-cofre do Cofrão: gordo de tanto dinheiro, de cartola e monóculo, em cima da pilha de moedas. A fenda das costas não dá conta, e o rabo é uma mola."""
    m = Arma("RaraPorco", view=(1.0, 0.42, -1.3))
    # o cabo verde de nota, com a moeda embaixo, e a pilha
    m.lathe("Cabo", NOTA, [(0.0, -0.84), (0.15, -0.84), (0.165, -0.7), (0.172, -0.4), (0.178, 0.0), (0.172, 0.35), (0.165, 0.6), (0.2, 0.68), (0.24, 0.74)], segments=14)
    for i, y in enumerate((-0.45, -0.27, -0.09, 0.09, 0.27, 0.45)):
        rosca(m, "Costura", NOTA2, (0, y, 0), (0.18, 1, 0), 0.168, 0.022, seg=14, tubo_=5)
    moeda(m, (0, -0.85, 0), (0, 1, 0), 0.24, 0.11)
    for i in range(7):
        y, a = 0.79 + 0.128 * i, i * 2.1
        m.cylinder("Moeda", OURO if i % 2 else OURO2, 0.122, 0.285, pos=(0.028 * math.sin(a), y, 0.028 * math.cos(a)), segments=16, bevel=0.024)
    # o corpo
    b, half = Vector((0, 2.42, 0.06)), Vector((0.76, 0.7, 0.86))
    m.sphere("Porco", OURO, 1.0, pos=tuple(b), scale=tuple(half), segments=24, rings=15)

    def pele(x, y, z, fora=0.0):
        """O ponto do corpo no rumo (x, y, z) a partir do centro, e a normal dele."""
        d = Vector((x, y, z))
        k = 1 / math.sqrt(sum((d[i] / half[i]) ** 2 for i in range(3)))
        p = d * k
        nn = Vector((p[i] / half[i] ** 2 for i in range(3))).normalized()
        return b + p + nn * fora, nn
    # as pernas
    for x in (-1, 1):
        for z in (-1, 1):
            m.capsule("Porco", OURO, 0.4, 0.18, pos=(x * 0.36, 1.8, 0.06 + z * 0.36), rot=(z * 8, 0, x * 8), segments=10, rings=3)
            m.cylinder("Casco", ROSA2, 0.09, 0.15, pos=(x * 0.395, 1.6, 0.06 + z * 0.395), rot=(z * 8, 0, x * 8), segments=10, bevel=0.03)
    # o focinhão
    foc = [(0.25, 0.2, -0.62), (0.29, 0.235, -0.82), (0.3, 0.245, -0.98), (0.3, 0.245, -1.06), (0.27, 0.215, -1.105), (0.2, 0.155, -1.11)]
    couro(m, "Focinho", [[(a * pot(math.sin(t), 2.2), 2.36 + h * pot(math.cos(t), 2.2), z) for t in (2 * math.pi * k / 18 for k in range(18))] for a, h, z in foc], ROSA, pontas=(None, (0, 2.36, -1.112)))
    for s in (-1, 1):
        m.dome("Narina", ROSA2, 0.068, 0.02, pos=(s * 0.105, 2.365, -1.108), rot=aim((0, 0, -1)), scale=(1, 1, 1.5), segments=10, rings=1)
        # os olhos espertos, com a pálpebra pela metade
        p, nn = pele(s * 0.33, 0.27, -0.86)
        m.sphere("Olho", BRANCO, 0.135, pos=tuple(p), segments=14, rings=10)
        m.dome("Pupila", TINTA, 0.062, 0.04, pos=tuple(p + Vector((-s * 0.03, -0.015, -0.115))), rot=aim((-s * 0.25, -0.1, -1)), segments=10, rings=2)
        m.dome("Palpebra", OURO2, 0.152, 0.15, pos=tuple(p), rot=aim((s * 0.12 if s > 0 else 0.0, 1, -0.32 if s > 0 else 0.1)), segments=12, rings=3)
        # a bochecha
        p, nn = pele(s * 0.62, -0.08, -0.62)
        m.dome("Bochecha", ROSA, 0.13, 0.03, pos=tuple(p - nn * 0.008), rot=aim(tuple(nn)), segments=12, rings=2)
        # a orelha dobrada
        p, nn = pele(s * 0.55, 0.62, -0.36, -0.03)
        ponta_ = p + Vector((s * 0.26, 0.2, -0.24))
        pena(m, "Porco", OURO, tuple(p), tuple(ponta_), 0.2, (s * 0.1, 0.5, -1), grosso=0.055, arco=0.05, passos=(0.0, 0.25, 0.55, 0.8, 0.95), cheio=(0.8, 1.0, 0.86, 0.55, 0.24), n=8)
        pena(m, "Orelha", ROSA, tuple(p + Vector((s * 0.04, 0.035, -0.06))), tuple(p.lerp(ponta_, 0.88) + Vector((0, 0.015, -0.05))), 0.125, (s * 0.1, 0.5, -1), grosso=0.04, arco=0.05, passos=(0.0, 0.3, 0.7, 0.95), cheio=(0.7, 1.0, 0.7, 0.25))
        # o segredo do cofre, nos dois lados da barriga
        p, nn = pele(s * 1, 0.0, 0.16)
        m.cylinder("Segredo", OURO2, 0.05, 0.25, pos=tuple(p + nn * 0.0), rot=aim(tuple(nn)), segments=18, bevel=0.018)
        m.cylinder("Segredo2", BRANCO, 0.05, 0.19, pos=tuple(p + nn * 0.02), rot=aim(tuple(nn)), segments=16, bevel=0.012)
        m.cylinder("Segredo", OURO2, 0.07, 0.1, pos=tuple(p + nn * 0.06), rot=aim(tuple(nn)), segments=12, bevel=0.02)
        for i in range(8):
            a = 2 * math.pi * i / 8
            m.box("Tique", CARTOLA, (0.012, 0.045, 0.022), pos=tuple(p + nn * 0.046 + Vector((0, math.cos(a), math.sin(a))) * 0.15), rot=(math.degrees(a), 0, 0))
    # o sorriso de lado, e o monóculo com a correntinha
    tubo(m, "Boca", C("8A4B1E"), [tuple(pele(x, y, -0.86, 0.004)[0]) for x, y in ((-0.12, -0.33), (0.06, -0.38), (0.26, -0.34), (0.38, -0.22))], [0.02, 0.028, 0.028, 0.02], lados=6, liso=3, pontas=1)
    p, nn = pele(-0.33, 0.27, -0.86)
    c = p + Vector((-0.02, 0, -0.085))
    rosca(m, "Monoculo", CARTOLA, tuple(c), (-0.18, 0.05, -1), 0.165, 0.03, seg=18, tubo_=6)
    q, _ = pele(-0.8, -0.1, -0.5, 0.02)
    tubo(m, "Monoculo", CARTOLA, [tuple(c + Vector((-0.14, -0.09, 0.02))), tuple(pele(-0.5, -0.02, -0.72, 0.05)[0]), tuple(pele(-0.66, -0.16, -0.56, 0.03)[0]), tuple(q)], 0.016, lados=5, liso=3, pontas=1)
    # a cartola
    h = lp.place((0.02, 3.05, -0.3), (-13, 0, -9))
    volta = lambda r, y: [tuple(h @ Vector((r * math.sin(2 * math.pi * k / 20), y, r * math.cos(2 * math.pi * k / 20)))) for k in range(20)]
    couro(m, "Cartola", [volta(0.24, -0.02), volta(0.44, 0.0), volta(0.475, 0.035), volta(0.44, 0.065), volta(0.27, 0.05), volta(0.265, 0.17), volta(0.285, 0.42), volta(0.31, 0.53), volta(0.29, 0.56)], CARTOLA, pontas=(tuple(h @ Vector((0, -0.03, 0))), tuple(h @ Vector((0, 0.555, 0)))))
    couro(m, "Fita", [volta(0.27, 0.055), volta(0.292, 0.07), volta(0.292, 0.17), volta(0.27, 0.185)], FITA)
    # a fenda das costas e o dinheiro que não cabe mais
    p, nn = pele(0, 1, 0.5)
    m.box("Fenda", C("6B3A12"), (0.56, 0.05, 0.13), pos=tuple(p), rot=(math.degrees(math.atan2(nn.z, nn.y)), 0, 0), bevel=0.02)
    moeda(m, tuple(p + nn * 0.1 + Vector((0.08, 0, 0))), (0.12, -0.35, 1), 0.22)
    moeda(m, tuple(p + nn * 0.36 + Vector((-0.13, 0, 0.05))), (-0.35, -0.1, 1), 0.2)
    moeda(m, tuple(p + nn * 0.52 + Vector((0.2, 0, 0.04))), (0.5, 0.2, 1), 0.19)
    q, n2 = pele(0.62, 0.66, 0.5, 0.03)
    moeda(m, tuple(q), tuple(n2), 0.2)
    # o rabo de mola
    passos_, c = 30, Vector((0, 2.52, 0.86))
    rabo = [tuple(c + Vector(((0.05 + 0.075 * min(1, i / 8)) * math.cos(2 * math.pi * 3.2 * i / passos_), 0.12 * i / passos_ + (0.05 + 0.075 * min(1, i / 8)) * math.sin(2 * math.pi * 3.2 * i / passos_), 0.46 * i / passos_))) for i in range(passos_ + 1)]
    m.tube("Rabo", ROSA2, rabo, [0.042 - 0.012 * i / passos_ for i in range(passos_ + 1)], segments=6, cap_rings=2)
    return m


TODAS = (pastel, picole, brasa, cabra, galaxia, cuco, arara, porco)
POR_NOME = dict(zip(RARIDADE, TODAS))


def build():
    return [f() for f in TODAS]


if __name__ == "__main__":
    lp.run(build)
