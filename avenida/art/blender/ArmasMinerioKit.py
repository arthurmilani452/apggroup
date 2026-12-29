"""O pincel das armas de minério (ArmasMinerio.py, as sete de sempre; ArmasMinerioTiro.py, as três de atirar que chegaram com elas).

Cada arma do jogo sobe por oito minérios, os mesmos do prédio e do muro da base (Shared/LevelBook, Ores): 1 Madeira, 2 Pedra, 3 Ferro, 4 Aço, 5 Ouro,
6 Esmeralda, 7 Rubi e 8 Diamante. Aqui ficam as tintas de cada minério (corpo, claro e escuro são os Tone do LevelBook) e as formas que se repetem: o
torno, o tubo, a pedra, o cristal, o brilhante, a pedra de degraus, o coração, a corda, o rebite, a moeda, a folha, a pena e a espuma.

Tudo em studs, nas coordenadas do Roblox, com a pega na origem, como as armas de sempre. Uma cor pode ser (r, g, b) ou ((r, g, b), "Metal")."""
import math
import os
import random
import sys
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import Corrida  # noqa: E402
from ArmasRaras import couro  # noqa: E402
from Bichinhos import aim, axes  # noqa: E402
from Caes import pot  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Natal import Enfeite  # noqa: E402

MINERIOS = ("Madeira", "Pedra", "Ferro", "Aco", "Ouro", "Esmeralda", "Rubi", "Diamante")
TETO = {1: 1000, 2: 1000, 3: 1000, 4: 1400, 5: 1550, 6: 1650, 7: 1650, 8: 1650}  # triângulos de cada degrau
M = "Metal"


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# corpo, claro e escuro de cada minério (os Tone do LevelBook; o branco do diamante desce um tom para não estourar)
MAD, MAD2, MAD3 = C("BA7E48"), C("E2B074"), C("7A4C2A")
PED, PED2, PED3 = C("8E94A0"), C("C8CDD6"), C("626876")
FER, FER2, FER3 = C("565B69"), C("C77B45"), C("3A3E4A")
ACO, ACO2, ACO3 = C("9DB4CC"), C("EEF3F8"), C("6C86A2")
OUR, OUR2, OUR3 = C("F2B233"), C("FFD978"), C("BE8018")
ESM, ESM2, ESM3 = C("1E9A66"), C("8FE0B8"), C("126846")
RUB, RUB2, RUB3 = C("B9233F"), C("F58A9C"), C("7C142A")
DIA, DIA2, DIA3 = C("9FDDF2"), C("E9F8FD"), C("60AACC")
TOM = {1: (MAD, MAD2, MAD3), 2: (PED, PED2, PED3), 3: (FER, FER2, FER3), 4: (ACO, ACO2, ACO3), 5: (OUR, OUR2, OUR3), 6: (ESM, ESM2, ESM3), 7: (RUB, RUB2, RUB3), 8: (DIA, DIA2, DIA3)}
# o que acompanha: a corda, a folha, o musgo, o vinho do palácio, o ouro dos enfeites e a tinta da máscara
CORDA, FOLHA, MUSGO, VINHO, JOIA, CREME, TINTA = C("EBD6A6"), C("5FA84C"), C("7FAF4B"), C("8C3040"), C("E8B23E"), C("F3EBDC"), C("2A2840")
LARANJA, FUME, AGUA = C("FF8A2B"), C("3E5F8A"), C("7CC0E6")
ESPUMA, ESPUMA2 = C("E2E4F6"), C("B9BDE6")
NOTA, NOTA2, CINTA = C("63B96A"), C("3F8F50"), C("F6E3A8")


class Arma(Enfeite):
    """Uma arma: a sombra lisa atravessa a emenda de duas cores, e tudo o que se desenha dentro de `em` sai no lugar e no giro dele."""

    def __init__(self, nome, grau, view):
        super().__init__(nome, view=view)
        self.limit, self.T = TETO[grau], Matrix.Identity(4)

    @contextmanager
    def em(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, para=None):
        """Tudo aqui dentro nasce em `pos`, girado por `rot` (ou com o +Y virado para `para`)."""
        antes = self.T
        self.T = antes @ lp.place(pos, aim(para) if para is not None else rot, scale)
        try:
            yield self
        finally:
            self.T = antes

    def add(self, label, color, builder, matrix=None, material="", **kw):
        color, material = tinta(color, material)
        super().add(label, color, builder, self.T if matrix is None else self.T @ matrix, material, **kw)


def tinta(cor, material=""):
    return cor if isinstance(cor[0], tuple) else (cor, material)


def onde(c, para=(0, 1, 0), giro=0.0):
    """A matriz que põe a origem em `c` com o +Y virado para `para` (giro: em volta dele, graus)."""
    return lp.place(c, aim(para)) @ Matrix.Rotation(math.radians(giro), 4, "Y")


# ------------------------------------------------------------------------------------------------------------------------------- a pele


def pele(m, label, cor, aneis, pontas=(None, None), duro=False, onde=None, fora=None, **kw):
    """A pele que passa pelas voltas `aneis` (veja o couro, no ArmasRaras). duro: cada face com a sombra dela, a pedra lapidada."""
    t = m.T if onde is None else m.T @ onde
    couro(m, label, aneis, cor, pontas=pontas, onde=t, fora=None if fora is None else tuple(t.to_3x3() @ Vector(fora)), **kw)
    if duro:
        m.duro([t @ Vector(p) for a in aneis for p in a] + [t @ Vector(p) for p in pontas if p is not None])


def anel(r, y, n, e=2.0, oval=1.0, giro=0.0, cx=0.0, cz=0.0):
    """Uma volta de n pontos em pé no eixo Y; e: 2 = redonda, 4 = quadrada de canto redondo; oval: o fundo (z) em partes da largura."""
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n + math.radians(giro)
        out.append((cx + r * pot(math.cos(a), e), y, cz + r * oval * pot(math.sin(a), e)))
    return out


def torno(m, label, cor, perfil, n=12, onde=None, e=2.0, oval=1.0, giro=0.0, duro=False, liso=False, fora=None):
    """O torno: perfil [(raio, y), ...] de baixo para cima; raio 0 numa ponta fecha nela, senão ela fica aberta (é a que se enterra em outra).
    cor: uma, uma lista com a de cada pedaço do perfil, ou cor(pedaço, k)."""
    comeco, fim = perfil[0][0] < 1e-6, perfil[-1][0] < 1e-6
    meio = perfil[1 if comeco else 0:len(perfil) - 1 if fim else len(perfil)]
    pontas = ((0, perfil[0][1], 0) if comeco else None, (0, perfil[-1][1], 0) if fim else None)
    if isinstance(cor, list):
        lista, soma = cor, 1 if comeco else 0
        cor = lambda i, k: lista[i + soma]  # noqa: E731
    pele(m, label, cor, [anel(r, y, n, e, oval, giro) for r, y in meio], pontas, duro=duro, onde=onde, liso=liso, fora=fora)


def tubo(m, label, cor, pts, raios, n=8, liso=1, pontas=2, oval=1.0, giro=0.0, torce=0.0, e=2.0, duro=False):
    """Um tubo pela linha `pts` (liso: a linha vira curva, com tantos pedaços entre um ponto e outro). pontas: 0 aberta, 1 em bico, 2 ou mais redonda, -1 chata
    (ou um par, uma para cada ponta). torce: graus por volta de pontos, a coluna torcida. oval: a grossura no segundo eixo."""
    raios = list(raios) if isinstance(raios, (list, tuple)) else [raios] * len(pts)
    if liso > 1:
        pts, raios = curve([tuple(p) for p in pts], raios, liso)
    ps = [Vector(p) for p in pts]
    rumo = [((ps[min(i + 1, len(ps) - 1)] - ps[i]).normalized() + (ps[i] - ps[max(i - 1, 0)]).normalized()).normalized() for i in range(len(ps))]
    ref = Vector((1, 0, 0)) if abs(rumo[0].x) < 0.9 else Vector((0, 0, 1))
    lado = (ref - rumo[0] * ref.dot(rumo[0])).normalized()
    aneis = []

    def volta(p, r, a, b, i):
        out = []
        for k in range(n):
            t = 2 * math.pi * k / n + math.radians(giro + torce * i)
            out.append(tuple(p + a * r * pot(math.cos(t), e) + b * r * oval * pot(math.sin(t), e)))
        return out
    quadros = []
    for t in rumo:
        lado = (lado - t * lado.dot(t)).normalized()
        quadros.append((lado.copy(), t.cross(lado)))
    p0, p1 = pontas if isinstance(pontas, tuple) else (pontas, pontas)
    tips = [None, None]
    if p0:
        tips[0] = tuple(ps[0] - rumo[0] * (raios[0] if p0 > 0 else 0))
        for j in range(1, max(p0, 1)):
            a = math.pi / 2 * j / p0
            aneis.append(volta(ps[0] - rumo[0] * raios[0] * math.cos(a), raios[0] * math.sin(a), *quadros[0], 0))
    for i, (p, r) in enumerate(zip(ps, raios)):
        aneis.append(volta(p, r, *quadros[i], i))
    if p1:
        for j in range(max(p1, 1) - 1, 0, -1):
            a = math.pi / 2 * j / p1
            aneis.append(volta(ps[-1] + rumo[-1] * raios[-1] * math.cos(a), raios[-1] * math.sin(a), *quadros[-1], len(ps) - 1))
        tips[1] = tuple(ps[-1] + rumo[-1] * (raios[-1] if p1 > 0 else 0))
    pele(m, label, cor, aneis, tuple(tips), duro=duro)


def facetas(m, label, faces, meio, onde=None):
    """Faces soltas [(cor, pontos), ...], cada uma com a sombra dela, viradas para longe do `meio`: a pedra lapidada."""
    t = m.T if onde is None else m.T @ onde
    meio, por_cor = t @ Vector(meio), {}
    for cor, pontos in faces:
        por_cor.setdefault(tinta(cor), []).append([t @ Vector(p) for p in pontos])
    for (cor, material), grupo in por_cor.items():
        bm = bmesh.new()
        for pontos in grupo:
            f = bm.faces.new([bm.verts.new(p) for p in pontos])
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - meio) < 0:
                f.normal_flip()
            m.duro(pontos)
        Corrida.cola(m, label, cor, material, bm)


# ---------------------------------------------------------------------------------------------------------------------------- as pedras


def cristal(m, label, cores, base, para, comp, r, n=6, pe=0.74, ombro=0.62, torto=(0.0, 0.0), giro=0.0, oval=1.0, fundo=False):
    """Uma ponta de cristal que nasce em `base` e acaba em bico, em três tons: as faces claras de um lado, as escuras do outro.
    fundo: fecha embaixo (a que não nasce dentro de outra peça)."""
    corpo, claro, escuro = cores
    baixo, cima = anel(r * pe, 0, n, oval=oval, giro=giro), anel(r, comp * ombro, n, oval=oval, giro=giro)
    bico = (torto[0] * r, comp, torto[1] * r)
    ordem = {4: (claro, corpo, escuro, corpo), 5: (claro, corpo, escuro, corpo, claro), 6: (claro, corpo, escuro, corpo, claro, escuro)}[n]
    faces = []
    for k in range(n):
        j = (k + 1) % n
        faces += [(ordem[k], (baixo[k], baixo[j], cima[j], cima[k])), (ordem[(k + 1) % n], (cima[k], cima[j], bico))]
    if fundo:
        faces.append((escuro, baixo))
    facetas(m, label, faces, (0, comp * 0.4, 0), onde(base, para))


def brilhante(m, label, cores, c, para, r, n=8, fundo=True, alto=0.36, mesa=0.56, ponta=0.85, giro=0.0, oval=1.0, costas=False):
    """O brilhante: a mesa lisa em cima, a coroa em duas cores, a cintura e (fundo) a ponta para baixo. `c` é o meio da cintura."""
    corpo, claro, escuro = cores
    volta = anel(r, 0, n, oval=oval, giro=giro)
    cima = anel(r * mesa, r * alto, n, oval=oval, giro=giro + 180 / n)
    faces = [(claro, cima)]
    for k in range(n):
        j = (k + 1) % n
        faces += [(claro if k % 2 else corpo, (volta[k], volta[j], cima[k])), (corpo if k % 2 else escuro, (volta[j], cima[k], cima[j]))]
        if fundo:
            faces.append((escuro if k % 2 else corpo, (volta[k], volta[j], (0, -r * ponta, 0))))
    if costas:
        faces.append((escuro, volta))
    facetas(m, label, faces, (0, (0.1 if costas else -0.02) * r, 0), onde(c, para))


def lapidada(m, label, cores, contorno, c, para, alto, mesa=0.62, giro=0.0, fundo=0.0, degrau=0.84, costas=False):
    """Uma pedra de degraus com qualquer contorno (u, v): a beirada, o degrau e a mesa; a luz vem pintada (as faces de cima claras, as de baixo escuras).
    fundo: a ponta para trás (0 = nada atrás, é a que fica engastada); costas: atrás ela é lisa. v aponta para cima."""
    corpo, claro, escuro = cores
    ax, y, baixo = axes(para)
    g = math.radians(giro)
    eu, ev = ax * math.cos(g) - baixo * math.sin(g), ax * math.sin(g) * -1 - baixo * math.cos(g)
    c, y = Vector(c), Vector(para).normalized()

    def volta(k, h):
        return [c + eu * u * k + ev * v * k + y * h for u, v in contorno]
    aneis, n = [volta(1, 0), volta(degrau, alto * 0.62), volta(mesa, alto)], len(contorno)
    luz = (eu * -0.5 + ev * 0.86).normalized()
    faces = [(corpo, aneis[2])]
    for i, (a, b) in enumerate(zip(aneis, aneis[1:])):
        for k in range(n):
            j = (k + 1) % n
            fora = ((a[k] + a[j]) / 2 - c)
            fora = (fora - y * fora.dot(y)).normalized()
            claridade = fora.dot(luz) + (0.25 if i else -0.1)
            faces.append((claro if claridade > 0.35 else escuro if claridade < -0.35 else corpo, (a[k], a[j], b[j], b[k])))
    if fundo:
        faces += [(escuro if k % 2 else corpo, (aneis[0][k], aneis[0][(k + 1) % n], c - y * fundo)) for k in range(n)]
    if costas:
        faces.append((escuro, aneis[0]))
    facetas(m, label, faces, c - y * (fundo * 0.3 + 0.001) if not costas else c + y * alto * 0.2)


def octogono(w, h, canto=0.3):
    """O contorno da esmeralda: um retângulo de cantos cortados."""
    a, b, k = w / 2, h / 2, min(w, h) * canto
    return [(-a + k, -b), (a - k, -b), (a, -b + k), (a, b - k), (a - k, b), (-a + k, b), (-a, b - k), (-a, -b + k)]


def coracao(r, meia=6):
    """O contorno de um coração gordinho, com a ponta para baixo e a dobra em cima; meia: os pontos de cada lado."""
    lado = []
    for i in range(1, meia + 1):
        t = math.pi * i / (meia + 0.35)
        lado.append((r * 1.02 * math.sin(t) ** 3, r * (0.8125 * math.cos(t) - 0.3125 * math.cos(2 * t) - 0.125 * math.cos(3 * t) - 0.0625 * math.cos(4 * t)) * 1.02))
    return [(0, r * 0.42)] + lado[:-1] + [(0, -r * 1.02)] + [(-u, v) for u, v in reversed(lado[:-1])]


def pedra(m, label, cor, c, raios, semente=1, n=9, voltas=4, e=2.8, bruto=0.05, giro=(0, 0, 0), duro=False):
    """Um pedregulho de canto redondo, um pouco torto (bruto: quanto cada ponto foge do lugar)."""
    sorte = random.Random(semente)
    aneis = []
    for i in range(voltas):
        a = -math.pi / 2 + math.pi * (i + 0.5 + (0.12 if i == 0 else -0.12 if i == voltas - 1 else 0)) / voltas
        r, y = pot(math.cos(a), e), pot(math.sin(a), e)
        volta = []
        for k in range(n):
            t = 2 * math.pi * k / n
            s = 1 + sorte.uniform(-bruto, bruto)
            volta.append((raios[0] * r * pot(math.cos(t), e) * s, raios[1] * y * (1 + sorte.uniform(-bruto, bruto) * 0.5), raios[2] * r * pot(math.sin(t), e) * s))
        aneis.append(volta)
    pele(m, label, cor, aneis, ((0, -raios[1], 0), (0, raios[1], 0)), onde=lp.place(c, giro), duro=duro)


# -------------------------------------------------------------------------------------------------------------------------- os miúdos


def bola(m, label, cor, c, r, n=8, voltas=4, escala=(1, 1, 1), giro=(0, 0, 0)):
    """Uma bola lisa e leve (n x voltas: 2 n voltas triângulos)."""
    aneis = [anel(r * math.cos(a), r * math.sin(a), n) for a in (-math.pi / 2 + math.pi * i / voltas for i in range(1, voltas))]
    pele(m, label, cor, aneis, ((0, -r, 0), (0, r, 0)), onde=lp.place(c, giro, escala), liso=n < 7)


def rebite(m, label, cor, c, para, r, alto=0.6, n=6):
    """A cabeça redonda de um rebite, sem o fundo."""
    torno(m, label, cor, [(r, -r * 0.1), (r * 0.74, r * alto * 0.7), (0, r * alto)], n, onde(c, para), liso=True)


def veio(m, label, cor, pts, r=0.03):
    """Um risco da madeira (ou da pedra): um fio que afina nas pontas, quase todo enterrado."""
    tubo(m, label, cor, pts, [r * 0.4] + [r] * (len(pts) - 2) + [r * 0.4], n=4, pontas=1)


def corda(m, label, cor, y0, r, voltas, grosso=0.05, n=10, c=(0, 0, 0), para=(0, 1, 0), torto=0.0, oval=1.0):
    """Tantas voltas de corda em pé a partir de y0, em volta de um cabo de raio r. torto: quanto a volta desce de um lado."""
    perfil = [(r * 0.9, y0)]
    for i in range(voltas):
        y = y0 + grosso * 2 * i
        perfil += [(r + grosso, y + grosso), (r + grosso * 0.1 if i < voltas - 1 else r * 0.9, y + grosso * 2)]
    aneis = [[(x, y + torto * x / max(r, 1e-6), z) for x, y, z in anel(a, y, n, oval=oval)] for a, y in perfil]
    pele(m, label, cor, aneis, onde=onde(c, para))


def aro(m, label, cor, r, grosso, c=(0, 0, 0), para=(0, 1, 0), n=12, lados=5, oval=1.0, achata=1.0, e=2.0, giro=0.0):
    """Um anel grosso (a argola, a beirada)."""
    aneis = []
    for k in range(n):
        a = 2 * math.pi * k / n + math.radians(giro)
        d = Vector((math.cos(a), 0, math.sin(a) * oval))
        p = Vector((r * pot(math.cos(a), e), 0, r * oval * pot(math.sin(a), e)))
        d.normalize()
        aneis.append([tuple(p + d * grosso * math.cos(t) + Vector((0, grosso * achata * math.sin(t), 0))) for t in (2 * math.pi * j / lados for j in range(lados))])
    pele(m, label, cor, aneis + [aneis[0]], onde=onde(c, para))


def aro_livre(m, label, cor, pts, grosso, lados=5):
    """Um tubo que fecha nele mesmo por uma volta qualquer de pontos (a beirada da rede, a alça de coração)."""
    ps, n = [Vector(p) for p in pts], len(pts)
    meio = sum(ps, Vector()) / n
    eixo = sum(((ps[i] - meio).cross(ps[(i + 1) % n] - meio) for i in range(n)), Vector()).normalized()
    aneis = []
    for i, p in enumerate(ps):
        t = (ps[(i + 1) % n] - ps[i - 1]).normalized()
        a = eixo.cross(t).normalized()
        b = t.cross(a)
        aneis.append([tuple(p + a * grosso * math.cos(2 * math.pi * j / lados) + b * grosso * math.sin(2 * math.pi * j / lados)) for j in range(lados)])
    pele(m, label, cor, aneis + [aneis[0]])


def moeda(m, label, cores, c, para, r, grosso=0.14, n=10, verso=False, costas=False):
    """Uma moeda: a beirada clara mais alta e o meio, com uma bolinha no lugar do número. verso: também atrás; costas: atrás ela é lisa."""
    corpo, claro = cores
    g = r * grosso
    face = [(r, g * 0.7), (r * 0.94, g), (r * 0.76, g), (r * 0.7, g * 0.5), (0, g * 0.5)]
    tintas = [claro, claro, claro, corpo]
    if verso:
        torno(m, label, tintas[::-1] + [claro] + tintas, [(a, -b) for a, b in face[::-1]] + face, n, onde(c, para))
    else:
        torno(m, label, [claro] * (2 if costas else 1) + tintas, ([(0, -g)] if costas else []) + [(r, -g)] + face, n, onde(c, para), fora=None if costas else (0, 1, 0))


def folha(m, label, cor, base, para, comp, larg, cima=(0, 1, 0), curva=0.25, grosso=0.03):
    """Uma folhinha dobrada no meio, dos dois lados. curva: quanto a ponta cai."""
    y, d = Vector(cima), Vector(para).normalized()
    x = d.cross(y).normalized()
    y = x.cross(d)
    b, aneis = Vector(base), []
    for t, w in ((0.22, 0.72), (0.55, 1.0), (0.82, 0.55)):
        p = b + d * comp * t - y * comp * curva * t * t
        w *= larg / 2
        aneis.append([tuple(p - x * w), tuple(p - y * w * 0.35 + y * grosso), tuple(p + x * w), tuple(p - y * w * 0.35 - y * grosso)])
    pele(m, label, cor, aneis, (tuple(b), tuple(b + d * comp - y * comp * curva)))


def pena(m, label, cor, pts, larg, grosso, lado=(1, 0, 0), n=6, larguras=(0.62, 1.0, 0.86)):
    """Uma pena gorda e achatada pela linha pts (três pontos no meio, mais as duas pontas): a da asa."""
    ps = [Vector(p) for p in pts]
    aneis = []
    for i, k in enumerate(larguras):
        t = (ps[i + 2] - ps[i]).normalized()
        a = Vector(lado)
        a = (a - t * a.dot(t)).normalized()
        b = t.cross(a)
        aneis.append([tuple(ps[i + 1] + b * larg * k / 2 * math.cos(2 * math.pi * j / n) + a * grosso / 2 * math.sin(2 * math.pi * j / n)) for j in range(n)])
    pele(m, label, cor, aneis, (tuple(ps[0]), tuple(ps[-1])), liso=True)


def espuma(m, bolhas, mais=0):
    """Um monte de espuma: bolhas (x, y, z, raio) coladas; as que vêm com um quinto número são as da sombra. As grandes são mais redondas."""
    for b in bolhas:
        r = b[3]
        bola(m, "Espuma", ESPUMA2 if len(b) > 4 else ESPUMA, b[:3], r, n=(9 if r >= 0.27 else 8 if r >= 0.18 else 7) + mais, voltas=4 if r >= 0.16 else 3)


def nota(m, c, rot, larg=0.62, alto=0.3, grosso=0.05, dobra=0.0):
    """Uma nota de brinquedo: o papel verde, com a bolinha clara no meio. dobra: quanto as pontas levantam."""
    with m.em(c, rot):
        fila = [[(x, dobra * (2 * x / larg) ** 2 + s * grosso / 2, z) for z, s in ((-alto / 2, -1), (-alto / 2, 1), (alto / 2, 1), (alto / 2, -1))] for x in (-larg / 2, -larg / 6, larg / 6, larg / 2)]
        pele(m, "Nota", NOTA, fila, (tuple(sum((Vector(p) for p in fila[0]), Vector()) / 4), tuple(sum((Vector(p) for p in fila[-1]), Vector()) / 4)))
        for s in (1, -1):
            pele(m, "Nota", CINTA, [anel(alto * 0.3, s * (grosso / 2 + 0.012), 8, oval=0.9)], (None, (0, s * (grosso / 2 + 0.018), 0)), fora=(0, s, 0))


def coroa(m, label, cores, c, para, r, alturas, abre=20.0, larg=None, n=8, fundo=0.7, oval=1.0, giro=0.0, lados=4):
    """Uma volta de pontas de cristal, abertas para fora `abre` graus. alturas: as das pontas, que se repetem. fundo: a grossura de cada uma."""
    t = onde(c, para, giro)
    larg = larg or 2.2 * r * math.pi / n / 2
    for i in range(n):
        a = 2 * math.pi * i / n
        p = Vector((r * math.cos(a), 0, r * oval * math.sin(a)))
        g = math.radians(abre)
        d = Vector((math.cos(a) * math.sin(g), math.cos(g), math.sin(a) * math.sin(g)))
        fora = Vector((math.cos(a), 0, math.sin(a)))
        fora = (fora - d * fora.dot(d)).normalized()
        q = Matrix((fora.cross(d) * -1, d, fora)).transposed().to_4x4()
        with m.em():
            m.T = m.T @ t @ Matrix.Translation(p) @ q
            cristal(m, label, cores, (0, 0, 0), (0, 1, 0), alturas[i % len(alturas)], larg / 2, n=lados, pe=0.78, ombro=0.55, oval=fundo, giro=45 if lados == 4 else 0)


def olho(m, c, para, r, olha=(0, 0), label="Olho", branco=CREME):
    """Um olho de brinquedo: a bola clara e a pupila escura. olha: para onde a pupila foge (partes do raio)."""
    t = onde(c, para)
    torno(m, label, branco, [(r, -r * 0.2), (r * 0.8, r * 0.42), (0, r * 0.62)], 8, t, liso=True)
    torno(m, label, TINTA, [(r * 0.5, r * 0.3), (r * 0.4, r * 0.66), (0, r * 0.74)], 7, t @ Matrix.Translation((olha[0] * r, 0, olha[1] * r)))


def espiral(r0, r1, voltas, passos, giro=0.0):
    """Os pontos (u, v) de um caracol, de fora para dentro."""
    out = []
    for i in range(passos + 1):
        t = i / passos
        a, r = math.radians(giro) + 2 * math.pi * voltas * t, r0 + (r1 - r0) * t ** 0.8
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def pano(m, cores, raiz, bicos, grosso=0.022, label="Asa"):
    """O pano de uma asa de morcego: um leque da `raiz` até os `bicos`, com as duas faces (cores: a do pano e a da beirada)."""
    raiz, bicos = Vector(raiz), [Vector(p) for p in bicos]
    for i, (a, b) in enumerate(zip(bicos, bicos[1:])):
        g = (a - raiz).cross(b - raiz).normalized() * grosso
        meio = tuple((raiz + a + b) / 3)
        facetas(m, label, [(cores[0], [tuple(p + g) for p in (raiz, a, b)]), (cores[0], [tuple(p - g) for p in (raiz, a, b)]), (cores[1], [tuple(p) for p in (a + g, b + g, b - g, a - g)])], meio)


def estrelinha(m, label, cor, c, para, r, alto=0.3, dentro=0.46, giro=0.0, bicos=5):
    """Uma estrela estufada, sem fundo, encostada numa superfície."""
    volta = []
    for i in range(bicos * 2):
        a, q = math.pi * i / bicos + math.radians(giro), r * (dentro if i % 2 else 1.0)
        volta.append((q * math.cos(a), 0.0, q * math.sin(a)))
    facetas(m, label, [(cor, (volta[i], volta[(i + 1) % len(volta)], (0, r * alto, 0))) for i in range(len(volta))], (0, -r, 0), onde(c, para))


def para_dentro(pts, d, fechado=True):
    """Um contorno (x, z) encolhido `d` pela normal de cada ponto."""
    ps, out = [Vector(p) for p in pts], []
    n = len(ps)
    meio = sum(ps, Vector((0, 0))) / n
    for i, p in enumerate(ps):
        t = (ps[(i + 1) % n if fechado else min(i + 1, n - 1)] - ps[i - 1 if fechado else max(i - 1, 0)]).normalized()
        q = Vector((-t.y, t.x))
        out.append(tuple(p + (q if q.dot(meio - p) > 0 else -q) * d))
    return out


# ------------------------------------------------------------------------------------------------------------- o que é das armas de atirar


def punho(m, cor, pe=None, n=10, e=3.0, larg=0.21, topo=0.7, label="Punho"):
    """O punho da Pistola: inclinado, de canto redondo. pe: a cor da sola dele."""
    linha = [(topo, 0.27), (0.28, 0.25), (-0.08, 0.235), (-0.4, 0.265), (-0.53, 0.275), (-0.6, 0.22)]
    aneis = [anel(larg if y > -0.55 else larg * 0.8, y, n, e, oval=f / larg if y > -0.55 else f / larg / 0.8, cz=0.02 + (0.46 - y) * 0.17) for y, f in linha]
    pele(m, label, (lambda i, j: pe if i >= 3 else cor) if pe else cor, aneis, ((0, topo + 0.01, -0.02), (0, -0.61, 0.2)))


def gatilho(m, guarda=None, y=0.66, z=-0.44, frente=0.0):
    """O gatilho laranja de brinquedo e, com `guarda`, o aro em volta dele. frente: quanto a ponta da frente do aro sobe, para achar um cano fino."""
    tubo(m, "Gatilho", LARANJA, [(0, y, z), (0, y - 0.17, z - 0.05), (0, y - 0.3, z + 0.02)], [0.07, 0.065, 0.045], n=6, pontas=(0, 2))
    if guarda:
        tubo(m, "Punho", guarda, [(0, y, z + 0.16), (0, y - 0.34, z + 0.12), (0, y - 0.44, z - 0.12), (0, y - 0.3, z - 0.34), (0, y + frente, z - 0.38)], 0.05, n=5, pontas=0)


def cano(m, label, cor, perfil, y, n=12, x=0.0, **kw):
    """Um torno deitado, apontando para a frente: perfil [(raio, quanto para a frente da pega), ...]."""
    torno(m, label, cor, perfil, n, onde((x, y, 0), (0, 0, -1)), **kw)
