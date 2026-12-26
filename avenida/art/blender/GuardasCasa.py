"""As roupas dos cinco seguranças da casa (Config.GuardLook.Kinds.Casa*): cada nível é uma pessoa, e o GuardBody solda as peças dela no R15.

  1 CasaZe         Seu Zé, o porteiro dorminhoco     QuepeZe, BigodeZe, BarrigaZe, ChavesZe e LanternaZe
  2 CasaNeide      Dona Neide, a vovó do chinelo     CabeloNeide, VestidoNeide, MangaNeide*, SaiaNeide, PantufaNeide* e ChineloNeide
  3 CasaTonhao     Tonhão, o segurança de balada     TernoTonhao, MangaTonhao* e BarbaTonhao (com os Oculos e o Ponto do Fardas.py)
  4 CasaTrovao     El Trovão, o lutador mascarado    MascaraTrovao, CapaTrovao, CinturaoTrovao e MunhequeiraTrovao*
  5 CasaCavaleiro  o Cavaleiro Dourado               ElmoOuro, PeitoralOuro, OmbreiraOuro*, SaioteOuro, MartelaoOuro e EscudoOuro
  * a mesma peça nos dois lados

Como nas fardas (Fardas.py): cada peça é desenhada no quadro do membro em que encosta, no tamanho do R15 padrão (R15: o meio do membro na origem, a
frente para -Z e a direita do boneco para +X), e depois movida para a Pivot ficar no ponto ATTACH. O models.json grava o "attach", e o Config.GuardLook.Gear
tem os mesmos números. As de BOTH são desenhadas para o lado direito: a do esquerdo é a mesma, com meia-volta em Y ("Turn", e por isso ela é igual de
frente e de costas) ou como está ("Same", igual dos dois lados). As da cabeça trazem o rosto (o de fábrica do boneco sai quando elas entram); o rótulo
Pele tem a cor da pele do dono (Kinds.*.Skin).

Nada atravessa o corpo quando a perna ou o braço balança uns 40 graus: as saias abrem para a frente e para trás, os ombros são bolas em volta da junta, a
capa voa atrás da perna e as chaves ficam entre a perna e o braço. O boneco (boneco, GUARDAS) só existe para as fotos e as figurinhas
(art/icones_guardas.py): não vira modelo do jogo.

Rodar: python3 avenida/art/blender/build_all.py GuardasCasa"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
from Bichinhos import aim, on_ball  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from Fardas import shape_plate  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Q, ret, roda, shape_aneis, shape_casca, shape_leque, shape_pano, shape_retalho  # noqa: E402
from Natal import Enfeite  # noqa: E402

NEON, METAL = dict(material="Neon"), dict(material="Metal")
TRIS, TRIS_MAIN = 700, 1000  # cada peça, e a principal de cada um

# o R15 padrão em que as peças são desenhadas (os mesmos números do Config.GuardLook.R15)
R15 = {"Head": (1.2, 1.2, 1.2), "UpperTorso": (2.0, 1.6, 1.0), "LowerTorso": (2.0, 0.4, 1.0), "RightHand": (1.0, 0.3, 1.0),
       "RightUpperArm": (1.0, 1.24, 1.0), "RightLowerArm": (1.0, 1.12, 1.0), "LeftLowerArm": (1.0, 1.12, 1.0), "RightFoot": (1.0, 0.3, 1.0)}
HEAD_R = 0.6  # a cabeça do R15 é um cilindro de cantos redondos

# peça -> (membro, ponto da Pivot no quadro do membro)
ATTACH = {
    "QuepeZe": ("Head", (0.0, 0.6, 0.0)),
    "BigodeZe": ("Head", (0.0, 0.0, -0.6)),
    "BarrigaZe": ("UpperTorso", (0.0, 0.0, 0.0)),
    "ChavesZe": ("LowerTorso", (0.0, 0.0, 0.0)),
    "LanternaZe": ("RightHand", (0.0, 0.0, 0.0)),
    "CabeloNeide": ("Head", (0.0, 0.6, 0.0)),
    "VestidoNeide": ("UpperTorso", (0.0, 0.0, 0.0)),
    "MangaNeide": ("RightUpperArm", (0.0, 0.0, 0.0)),
    "SaiaNeide": ("LowerTorso", (0.0, 0.0, 0.0)),
    "PantufaNeide": ("RightFoot", (0.0, 0.0, 0.0)),
    "ChineloNeide": ("RightHand", (0.0, 0.0, 0.0)),
    "TernoTonhao": ("UpperTorso", (0.0, 0.0, 0.0)),
    "MangaTonhao": ("RightUpperArm", (0.0, 0.0, 0.0)),
    "BarbaTonhao": ("Head", (0.0, 0.0, -0.6)),
    "MascaraTrovao": ("Head", (0.0, 0.0, 0.0)),
    "CapaTrovao": ("UpperTorso", (0.0, 0.8, 0.0)),
    "CinturaoTrovao": ("LowerTorso", (0.0, 0.0, 0.0)),
    "MunhequeiraTrovao": ("RightLowerArm", (0.0, 0.0, 0.0)),
    "ElmoOuro": ("Head", (0.0, 0.0, 0.0)),
    "PeitoralOuro": ("UpperTorso", (0.0, 0.0, 0.0)),
    "OmbreiraOuro": ("RightUpperArm", (0.0, 0.0, 0.0)),
    "SaioteOuro": ("LowerTorso", (0.0, 0.0, 0.0)),
    "MartelaoOuro": ("RightHand", (0.0, 0.0, 0.0)),
    "EscudoOuro": ("LeftLowerArm", (0.0, 0.0, 0.0)),
}
BOTH = {"MangaNeide": "Turn", "MangaTonhao": "Turn", "PantufaNeide": "Same", "MunhequeiraTrovao": "Turn", "OmbreiraOuro": "Turn"}  # nos dois lados
MAIN = ("BigodeZe", "CabeloNeide", "TernoTonhao", "MascaraTrovao", "ElmoOuro")

INK, WHITE, CREAM = C("24202E"), C("FFFFFF"), C("FFF6E6")
GOLD, GOLD2, GOLD3 = C("FFC53D"), C("D68A1C"), C("FFE27A")

VIEW = (0.75, 0.4, -1.35)
VIEWS = {"CapaTrovao": (0.8, 0.45, 1.3)}


# ---------------------------------------------------------------------------------------------------------------------------- o pincel

class Peca(Enfeite):
    """Uma peça de roupa: a sombra lisa atravessa a emenda entre duas cores (o Enfeite do Natal)."""

    def __init__(self, name):
        super().__init__(name, view=VIEWS.get(name, VIEW))
        self.limit = TRIS_MAIN if name in MAIN else TRIS


def finish(m):
    """Move tudo (desenhado no quadro do membro) para a Pivot ficar na origem, no ponto ATTACH, e grava o attach."""
    part, point = ATTACH[m.name]
    shift = Matrix.Translation(-Vector(point))
    for g in m.groups.values():
        bmesh.ops.transform(g["bm"], matrix=shift, verts=g["bm"].verts)
    m.attach(part, point, R15[part])
    m.pivot()
    return m


def entre(linhas, y):
    """O que vale na altura y, entre as linhas (y, ...) de baixo para cima."""
    if y <= linhas[0][0]:
        return linhas[0][1:]
    for a, b in zip(linhas, linhas[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / max(b[0] - a[0], 1e-9)
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    return linhas[-1][1:]


def quina(z, hx, n, teto=5.0):
    """O quanto uma volta de meia largura hx e fundo z tem de ser quadrada (de n a `teto`) para a quina do tronco do boneco, que é um bloco, não furar a
    roupa."""
    qx, _, qz = [a / 2 for a in R15["UpperTorso"]]
    while n < teto and z * max(0.0, 1 - (qx / hx) ** n) ** (1 / n) < qz:
        n += 0.1
    return n


class Casco:
    """Um casco de voltas deitadas (o tronco, a saia, o elmo). linhas: (y, meia largura, frente, costas), de baixo para cima; n é o quanto a volta é
    quadrada (2 = oval; dois números: a frente e as costas). quadra: até esta altura, a volta fica só tão quadrada quanto precisa para a quina
    do tronco do boneco não aparecer (o ombro que a manga cobre pode ficar redondo). Sabe onde fica a casca dele, para o que vai grudado nela."""

    def __init__(self, linhas, lados=18, n=2.6, pregas=None, sobe=None, quadra=-9.0):
        self.linhas, self.lados, self.pregas, self.sobe = linhas, lados, pregas, sobe
        ns = n if isinstance(n, tuple) else (n, n)
        self.ns = [(y, *(quina(z, hx, e) if y < quadra else e for z, e in zip(zs, ns))) for y, hx, *zs in linhas]

    def corte(self, y):
        return entre(self.linhas, y)

    def n(self, y):
        """O quanto a volta da altura y é quadrada: (na frente, nas costas)."""
        return entre(self.ns, y)

    def ponto(self, y, graus, fora=0.0):
        """O ponto da casca na altura y, a tantos graus da frente (positivo para +X), `fora` studs para fora."""
        hx, zf, zb = self.corte(y)
        s, c = math.sin(math.radians(graus)), -math.cos(math.radians(graus))
        z, n = (zf, self.n(y)[0]) if c < 0 else (zb, self.n(y)[1])
        r = 1 / ((abs(s) / hx) ** n + (abs(c) / z) ** n) ** (1 / n) + fora
        return (r * s, y, r * c)

    def frente(self, x, y, fora=0.0):
        """O ponto da frente da casca em (x, y)."""
        (hx, zf, _), n = self.corte(y), self.n(y)[0]
        return (x, y, -zf * max(0.0, 1 - (abs(x) / hx) ** n) ** (1 / n) - fora)

    def costas(self, x, y, fora=0.0):
        (hx, _, zb), n = self.corte(y), self.n(y)[1]
        return (x, y, zb * max(0.0, 1 - (abs(x) / hx) ** n) ** (1 / n) + fora)

    def volta(self, linha, fora=0.0):
        y, hx, zf, zb = linha
        out = []
        for i in range(self.lados):
            a = 2 * math.pi * i / self.lados
            c, s = math.cos(a), math.sin(a)
            p = 1.0 + (self.pregas(y) * math.cos(math.pi * i) if self.pregas else 0.0)
            zz, n = (zf, self.n(y)[0]) if s < 0 else (zb, self.n(y)[1])
            x = (hx + fora) * math.copysign(abs(c) ** (2 / n), c) * p
            z = (zz + fora) * math.copysign(abs(s) ** (2 / n), s) * p
            out.append((x, y + (self.sobe(y, x, z) if self.sobe else 0.0), z))
        return out

    def desenha(self, q, label, cor, i0=0, i1=None, fora=0.0, tampa0=False, tampa1=False, material=""):
        ls = self.linhas[i0:(len(self.linhas) if i1 is None else i1 + 1)]
        q.aberta(label, cor, shape_aneis, aneis=[self.volta(ln, fora) for ln in ls], tampa0=tampa0, tampa1=tampa1, material=material)

    def faixa(self, q, label, cor, passos, material=""):
        """Uma cinta em volta do casco. passos: (y, fora), de baixo para cima."""
        q.aberta(label, cor, shape_aneis, aneis=[self.volta((y, *self.corte(y)), f) for y, f in passos], material=material)


def rosto(x, y, fora=0.0):
    """O ponto da cara do boneco (o cilindro da cabeça) em (x, y)."""
    return (x, y, -math.sqrt(max(HEAD_R ** 2 - x * x, 0.0)) - fora)


def shape_adesivo(bm, fora, borda, meio, para):
    """Um adesivo fofo numa casca: a volta de fora (enterrada), a borda e o ponto do meio."""
    a, b, c = [bm.verts.new(p) for p in fora], [bm.verts.new(p) for p in borda], bm.verts.new(meio)
    for i in range(len(a)):
        j = (i + 1) % len(a)
        bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new((b[i], b[j], c))
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(Vector(para)) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def adesivo(q, label, cor, onde, contorno, x=0.0, y=0.0, alto=0.05, dentro=0.84, giro=0.0, material=""):
    """Um desenho [(x, y), ...] colado na casca `onde(x, y, fora)`: 3 triângulos por ponto. O contorno tem de ver o meio dele de todo lado."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    pts = [(u * c - v * s, u * s + v * c) for u, v in contorno]
    para = Vector(onde(x, y, 0.2)) - Vector(onde(x, y, 0.0))
    q.aberta(label, cor, shape_adesivo, fora=[onde(x + u, y + v, -0.02) for u, v in pts], borda=[onde(x + u * dentro, y + v * dentro, alto * 0.8) for u, v in pts],
             meio=onde(x, y, alto), para=para, material=material)


RAIO = [(0.28, 0.5), (-0.02, 0.5), (-0.26, -0.04), (0.0, -0.04), (-0.16, -0.5), (0.28, 0.1), (0.04, 0.1)]


def shape_raio(bm, frente, costas, para):
    a, b = [bm.verts.new(p) for p in frente], [bm.verts.new(p) for p in costas]
    for f in ((0, 1, 2, 6), (6, 2, 3), (6, 3, 5), (5, 3, 4)):
        bm.faces.new([a[i] for i in f])
    for i in range(7):
        j = (i + 1) % 7
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(Vector(para)) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def raio(q, label, cor, onde, x, y, alto, largo=1.0, fora=0.05, giro=0.0, material=""):
    """O raio do El Trovão colado na casca `onde`: `alto` studs de altura."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    pts = [(u * alto * largo * c - v * alto * s, u * alto * largo * s + v * alto * c) for u, v in RAIO]
    para = Vector(onde(x, y, 0.2)) - Vector(onde(x, y, 0.0))
    q.aberta(label, cor, shape_raio, frente=[onde(x + u, y + v, fora) for u, v in pts], costas=[onde(x + u, y + v, -0.03) for u, v in pts], para=para, material=material)


def shape_flor(bm, pontos, alto):
    vs = [bm.verts.new(p) for p in pontos]
    meio = bm.verts.new((0, alto, 0))
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((b, a, meio))


def flor(q, cor, miolo, p, n, r, giro=0.0, label="Flor"):
    """Uma flor de cinco pétalas redondas, colada na roupa: 21 triângulos."""
    g = Q(q, p, aim(n))
    pontos = []
    for i in range(5):
        for a, rr in ((-22, 1.0), (22, 1.0), (36, 0.56)):
            t = math.radians(72 * i + a) + giro
            pontos.append((r * rr * math.cos(t), 0.0, r * rr * math.sin(t)))
    g.aberta(label, cor, shape_flor, pontos=pontos, alto=r * 0.3)
    g.dome("Miolo", miolo, r * 0.36, r * 0.22, pos=(0, r * 0.18, 0), segments=6, rings=1)


def coracao(r, n=10):
    """O contorno (x, y) de um coração."""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        out.append((r * math.sin(t) ** 3, r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16))
    return out


def olho(q, c, h, olhar, pele=None, cai=20.0, torto=0.0, pupila=0.56, iris=None, lados=6):
    """O olho grande: a bola (centro c, meios-eixos h; só a frente), a pupila com brilho e a pálpebra da cor da pele, que começa `cai` graus acima do
    meio, com o canto de fora `torto` graus mais alto."""
    s = 1 if c[0] > 0 else -1
    q.dome("Olho", WHITE, h[0], h[2], pos=c, rot=(-90, 0, 0), scale=(1, 1, h[1] / h[0]), segments=10, rings=2)
    p, n = on_ball(c, h, (olhar[0], olhar[1], -1), -0.015)
    r = h[0] * pupila
    if iris:
        q.dome("Iris", iris, r * 1.45, 0.035, pos=p, rot=aim(n), segments=10, rings=1)
        p = tuple(Vector(p) + n * 0.014)
    q.dome("Pupila", INK, r, 0.045, pos=p, rot=aim(n), scale=(1, 1, 1.1), segments=9, rings=1)
    g, gn = on_ball(c, h, (olhar[0] - 0.42 * r / h[2], olhar[1] + 0.42 * r / h[2], -1), 0.03)
    q.dome("Olho", WHITE, 0.36 * r, 0.03, pos=g, rot=aim(gn), segments=5, rings=1)
    if pele:
        q.aberta("Pele", pele, shape_casca, c=c, h=h, lados=[-88 + 176 * i / lados for i in range(lados + 1)],
                 altos=[lambda a: cai + s * torto * math.sin(math.radians(a)), lambda a: (cai + 88) / 2, lambda a: 86], fora=0.025, dobra=0.04)


def tubo(q, label, cor, pts, raios, lados=6, n=2, material=""):
    """Um tubo macio pelos pontos, de ponta fina."""
    pts, rs = curve(pts, raios, n)
    q.tube(label, cor, pts, rs, segments=lados, cap_rings=1, material=material)


def shape_leque_y(bm, pontos, y):
    """O fundo de uma saia: a volta de pontos fechada por um ponto no meio, em y, virado para baixo."""
    vs = [bm.verts.new(p) for p in pontos]
    n = len(vs)
    meio = bm.verts.new((sum(p[0] for p in pontos) / n, y, sum(p[2] for p in pontos) / n))
    for a, b in zip(vs, vs[1:] + vs[:1]):
        bm.faces.new((a, b, meio))
    bm.normal_update()
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def shape_sola(bm, contorno, y0, y1, borda):
    """Uma sola deitada: o contorno (x, z) de y0 a y1, com a beirada de cima e a de baixo redondas."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(contorno, contorno[1:] + contorno[:1])) > 0:
        contorno = contorno[::-1]
    dentro = k._encolhe(contorno, borda)
    aneis = [[(x, y0, z) for x, z in dentro], [(x, (y0 + y1) / 2, z) for x, z in contorno], [(x, y1, z) for x, z in dentro]]
    vs = [[bm.verts.new(p) for p in a] for a in aneis]
    n = len(contorno)
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(vs[-1])
    bm.faces.new(vs[0][::-1])


# --------------------------------------------------------------------------------------------------------------- 1. Seu Zé, o porteiro dorminhoco

PELE_ZE = C("D9A074")
CAMISA, CAMISA2 = C("8CC4F2"), C("6BA6DC")
MARINHO, MARINHO2 = C("33447F"), C("222E5C")
PELO, PELO2 = C("FAFAFF"), C("CBD1E4")
COURO, VERNIZ = C("7A4A2C"), C("23202E")


def quepe_ze():
    """O quepe torto, caindo por cima da testa: a copa alta na frente, o cordão de ouro, a pala de verniz e o distintivo de casinha."""
    m = Peca("QuepeZe")
    q = Q(m, (0.07, 0.65, 0.07), (4, 0, 13))
    cinta = Casco([(-0.2, 0.64, 0.64, 0.64), (-0.16, 0.69, 0.69, 0.69), (0.1, 0.69, 0.69, 0.69)], lados=16, n=2)
    cinta.desenha(q, "Cinta", MARINHO2)
    copa = Casco([(0.08, 0.7, 0.7, 0.7), (0.24, 0.9, 0.94, 0.86), (0.36, 0.92, 0.96, 0.88), (0.46, 0.8, 0.84, 0.77), (0.5, 0.46, 0.48, 0.46)], lados=16, n=2,
                 sobe=lambda y, x, z: 0.32 * max(0.0, y - 0.08) / 0.42 * max(0.0, 0.35 - z))
    copa.desenha(q, "Copa", MARINHO, tampa1=True)
    cinta.faixa(q, "Cordao", GOLD, [(0.02, 0.0), (0.05, 0.045), (0.11, 0.045), (0.13, 0.0)])

    def pala(u, v):
        a = math.radians(-62 + 124 * u)
        r = 0.66 + 0.36 * v * math.cos(a * 0.8)
        return (r * math.sin(a), -0.12 - 0.1 * v ** 1.6 - 0.05 * abs(math.sin(a)) * v, -r * math.cos(a))
    q.add("Pala", VERNIZ, shape_plate, surface=pala, nu=6, nv=2, thickness=0.06, rim=1)
    frente = lambda x, y, fora=0.0: (x, y, -max(0.72, min(0.7 + 0.774 * (y - 0.08), 0.94)) - fora + 0.5 * x * x)  # noqa: E731  (a frente da copa, já levantada)
    adesivo(q, "Cordao", GOLD, frente, roda(0.2, 10, oval=1.12), 0, 0.33, alto=0.06)
    casa = [(-0.08, -0.09), (0.08, -0.09), (0.08, 0.01), (0.12, 0.01), (0.0, 0.11), (-0.12, 0.01), (-0.08, 0.01)]
    adesivo(q, "Casinha", MARINHO2, lambda x, y, f=0.0: frente(x, y, f + 0.05), casa, 0, 0.32, alto=0.03)
    for s in (-1, 1):
        p = cinta.ponto(0.07, s * 66, 0.03)
        q.dome("Cordao", GOLD, 0.075, 0.05, pos=p, rot=aim((p[0], 0, p[2])), segments=7, rings=1)
    return finish(m)


def bigode_ze():
    """A cara do Seu Zé: a pálpebra pesada (um olho quase fechado e o outro espiando), o narigão, o bigodão branco de pontas viradas, as sobrancelhas de
    escova, a caneta na orelha e a babinha de quem cochilou."""
    m = Peca("BigodeZe")
    q = Q(m)
    # o cabelo que sobrou, em volta da nuca, e as orelhas
    nuca = Casco([(-0.36, 0.55, 0.1, 0.56), (-0.24, 0.65, 0.12, 0.68), (0.1, 0.68, 0.16, 0.72), (0.4, 0.64, 0.2, 0.66)], lados=14, n=2)
    nuca.desenha(q, "Pelo", PELO)
    for s in (-1, 1):
        q.sphere("Pele", PELE_ZE, 1.0, pos=(s * 0.66, -0.02, -0.08), rot=(0, s * 20, 0), scale=(0.08, 0.19, 0.14), segments=7, rings=4)
        # as sobrancelhas de escova, uma mais alta que a outra
        alto = 0.05 if s > 0 else -0.05
        tubo(q, "Pelo", PELO, [(s * 0.07, 0.27 + alto, -0.66), (s * 0.26, 0.37 + alto * 1.6, -0.64), (s * 0.46, 0.26 + alto, -0.52)], [0.075, 0.105, 0.04], 6)
        # o bigode: sai de baixo do nariz, engorda, cai e vira a ponta para cima
        tubo(q, "Pelo", PELO, [(s * 0.02, -0.15, -0.7), (s * 0.24, -0.2, -0.74), (s * 0.5, -0.33, -0.6), (s * 0.72, -0.27, -0.42), (s * 0.79, -0.1, -0.4)],
             [0.12, 0.175, 0.15, 0.085, 0.02], 6)
        for x0, y0, x1, y1 in ((0.14, -0.13, 0.42, -0.24), (0.12, -0.28, 0.44, -0.38)):  # os fios
            q.tube("Fio", PELO2, [(s * x0, y0, -0.86), (s * (x0 + x1) / 2, (y0 + y1) / 2 - 0.005, -0.87), (s * x1, y1, -0.75)], [0.02, 0.028, 0.015], segments=4, cap_rings=1)
        q.dome("Bochecha", C("F08A76"), 0.12, 0.03, pos=rosto(s * 0.43, -0.09, -0.008), rot=(-90, -s * 44, 0), scale=(1, 1, 0.8), segments=8, rings=1)
        # a olheira
        q.tube("Olheira", C("BE8259"), [rosto(s * 0.1, -0.015, 0.015), rosto(s * 0.23, -0.065, 0.02), rosto(s * 0.36, -0.01, 0.01)], [0.02, 0.034, 0.02], segments=4, cap_rings=1)
    olho(q, (0.23, 0.1, -0.505), (0.165, 0.165, 0.13), (0.25, -0.35), PELE_ZE, cai=6, torto=-14)
    olho(q, (-0.23, 0.1, -0.505), (0.165, 0.165, 0.13), (-0.1, -0.75), PELE_ZE, cai=-38, torto=-8)
    q.sphere("Nariz", C("E88F72"), 0.155, pos=(0, -0.03, -0.72), scale=(1.12, 0.95, 1.0), segments=8, rings=5)
    # a boca aberta debaixo do bigode, e a baba
    adesivo(q, "Boca", C("7A2E33"), rosto, roda(0.1, 8, oval=0.8), 0.02, -0.42, alto=0.03)
    q.tube("Baba", C("BFEAFF"), [rosto(-0.1, -0.44, 0.02), rosto(-0.115, -0.53, 0.035), rosto(-0.12, -0.6, 0.05)], [0.02, 0.03, 0.05], segments=5, cap_rings=1)
    # a caneta atrás da orelha
    q.limb("Caneta", C("2F6BFF"), (0.7, 0.12, 0.3), (0.72, 0.16, -0.42), 0.04, segments=5, rings=1)
    return finish(m)


PANCA = Casco([(-0.72, 1.07, 0.84, 0.66), (-0.56, 1.12, 1.06, 0.7), (-0.28, 1.15, 1.2, 0.72), (0.06, 1.13, 1.1, 0.72), (0.4, 1.1, 0.82, 0.69), (0.74, 1.06, 0.62, 0.6),
               (0.87, 0.88, 0.5, 0.5)], lados=16, n=(2.4, 3.2), quadra=0.9, sobe=lambda y, x, z: (0.13 if y < -0.6 else 0.05 if y < -0.4 else 0.0) * max(0.0, -z) * (1 - min(1.0, abs(x))))


def barriga_ze():
    """A camisa que já não fecha: a pança empurra os botões e aparece embaixo, com o umbigo; a gravata curtinha, a mancha de café e o radinho no bolso."""
    m = Peca("BarrigaZe")
    q = Q(m)
    PANCA.desenha(q, "Camisa", CAMISA, tampa1=True)
    q.sphere("Pele", PELE_ZE, 1.0, pos=(0, -0.45, -0.3), scale=(0.86, 0.5, 0.82), segments=12, rings=5)
    q.dome("Umbigo", C("A86A43"), 0.07, 0.02, pos=(0, -0.75, -0.945), rot=(-130, 0, 0), segments=6, rings=1)
    # a carreira de botões e o vinco
    q.aberta("Vista", CAMISA2, shape_retalho, frente=[[PANCA.frente(x, y, 0.025) for x in (-0.09, 0.09)] for y in (-0.46, -0.28, 0.06, 0.4)], para=(0, 0, -1))
    for y in (-0.4, -0.12):
        p = PANCA.frente(0, y, 0.02)
        q.dome("Botao", CREAM, 0.06, 0.045, pos=p, rot=(-90, 0, 0), segments=7, rings=1)
        for s in (-1, 1):  # o pano repuxado
            q.tube("Vista", CAMISA2, [PANCA.frente(s * 0.1, y, 0.01), PANCA.frente(s * 0.3, y + 0.03, 0.015), PANCA.frente(s * 0.46, y + 0.09, 0.0)], [0.022, 0.03, 0.01], segments=3, cap_rings=1)
    # a gola e a gravata, curta e virada para o lado
    volta = [(math.cos(math.pi * i / 8), math.sin(math.pi * i / 8)) for i in range(16)]
    gola = [[(0.52 * c, 0.97, 0.45 * s) for c, s in volta], [(0.7 * c, 0.96, 0.6 * s) for c, s in volta],
            [(0.82 * c, 0.9 - (0.17 if s < 0 else 0.08) * max(0.0, abs(s) - 0.71) / 0.29, 0.68 * s) for c, s in volta]]
    q.aberta("Gola", CAMISA2, shape_aneis, aneis=gola)
    tira = [(0.6, 0.07, 0.0), (0.4, 0.12, -0.02), (0.06, 0.17, -0.1), (-0.04, 0.14, -0.13), (-0.16, 0.02, -0.17)]
    q.aberta("Gravata", MARINHO, shape_pano, frente=[[PANCA.frente(x + w * u, y, 0.06) for u in (-1, 0, 1)] for y, w, x in tira], grossura=0.07)
    q.sphere("Gravata", MARINHO, 0.13, pos=(0, 0.66, -0.67), scale=(1.05, 0.9, 0.7), segments=7, rings=4)
    # o radinho de pilha no bolso do lado do coração
    adesivo(q, "Vista", CAMISA2, PANCA.frente, ret(0.42, 0.4, 0.08, 1), -0.52, 0.24, alto=0.05, dentro=0.9)
    p = PANCA.frente(-0.52, 0.5, 0.0)
    g = Q(q, p, (-16, 26, -5))
    g.box("Radinho", C("F0463C"), (0.34, 0.36, 0.15), (0, 0.02, -0.03), bevel=0.05, segments=1)
    g.dome("Falante", CREAM, 0.1, 0.03, pos=(0.05, 0.05, -0.1), rot=(-90, 0, 0), segments=8, rings=1)
    g.limb("Antena", C("AEB7C8"), (-0.12, 0.16, 0), (-0.34, 0.62, 0.1), 0.02, segments=4, rings=1)
    g.dome("Antena", C("AEB7C8"), 0.036, 0.05, pos=(-0.335, 0.6, 0.1), segments=5, rings=1)
    # a mancha do cafezinho
    adesivo(q, "Cafe", C("A9713F"), PANCA.frente, [(r * math.cos(2 * math.pi * i / 9), r * math.sin(2 * math.pi * i / 9)) for i, r in
                                                   enumerate((0.15, 0.135, 0.16, 0.14, 0.13, 0.15, 0.17, 0.14, 0.13))], 0.46, -0.02, alto=0.03)
    adesivo(q, "Cafe", C("A9713F"), PANCA.frente, roda(0.055, 6, oval=1.3), 0.36, -0.24, alto=0.02)
    return finish(m)


def chaves_ze():
    """O cinto de couro com a fivela e o molho de chaves de porteiro: a argola de ouro e quatro chaves grandes, entre a perna e a mão."""
    m = Peca("ChavesZe")
    q = Q(m)
    cinto = Casco([(-0.04, 1.03, 0.55, 0.55), (0.0, 1.08, 0.61, 0.6), (0.18, 1.08, 0.61, 0.6), (0.22, 1.03, 0.55, 0.55)], lados=16, n=6)
    cinto.desenha(q, "Cinto", COURO)
    adesivo(q, "Fivela", GOLD, cinto.frente, ret(0.44, 0.34, 0.09, 1), 0, 0.09, alto=0.07, dentro=0.9, **METAL)
    adesivo(q, "Cinto", COURO, lambda x, y, f=0.0: cinto.frente(x, y, f + 0.05), ret(0.24, 0.16, 0.0), 0, 0.09, alto=0.03)
    # a alça de couro, a argola e as chaves, de lado para quem olha da frente
    q.tube("Cinto", COURO, [(0.92, 0.12, -0.6), (1.1, -0.04, -0.62), (1.16, -0.2, -0.5)], 0.06, segments=5, cap_rings=1)
    g = Q(q, (1.17, -0.36, -0.46), (0, -38, 0))
    g.torus("Argola", GOLD, 0.17, 0.035, rot=(90, 0, 0), segments=10, tube_segments=4, **METAL)
    for giro, cor, r, comprido, forma in ((-34, C("E8483F"), 0.15, 0.46, 8), (-10, GOLD, 0.16, 0.54, 6), (13, C("C9D2E0"), 0.15, 0.5, 8), (36, C("3FBF6E"), 0.14, 0.44, 4)):
        c = Q(g, (0.17 * math.sin(math.radians(giro)), -0.17 * math.cos(math.radians(giro)), 0.03 * giro / 20), (0, 0, giro))
        haste = C("C9D2E0") if cor != GOLD else GOLD
        c.cylinder("Chave", cor, 0.07, r, pos=(0, -r * 0.7, 0), rot=(90, 22.5 if forma == 8 else 0, 0), segments=forma, bevel=0.0)
        c.dome("Furo", COURO, 0.045, 0.02, pos=(0, -r * 0.55, -0.032), rot=(-90, 0, 0), segments=6, rings=1)
        c.box("Chave", haste, (0.075, comprido, 0.05), (0, -r * 1.4 - comprido / 2, 0))
        for i, w in enumerate((0.13, 0.1)):
            c.box("Chave", haste, (w, 0.07, 0.05), (0.03 + w / 2, -r * 1.4 - comprido + 0.05 + i * 0.13, 0))
    return finish(m)


def lanterna_ze():
    """A lanternona amarela, acesa: o cabo de borracha dentro da mão, a boca larga para a frente e o botão."""
    m = Peca("LanternaZe")
    q = Q(m, (0, -0.02, 0), (-102, 0, 0))  # o +Y da lanterna olha para a frente, um pouco para baixo
    q.lathe("Lanterna", C("FFC52E"), [(0.0, -0.66), (0.15, -0.66), (0.2, -0.6), (0.2, 0.42), (0.24, 0.52), (0.37, 0.78), (0.4, 0.86), (0.4, 0.98), (0.0, 0.98)], segments=12)
    q.aberta("Borracha", INK, k.shape_torno, perfil=[(0.19, -0.5), (0.25, -0.44), (0.25, 0.28), (0.19, 0.34)], seg=10, topo=False)
    q.aberta("Borracha", INK, k.shape_torno, perfil=[(0.39, 0.9), (0.46, 0.96), (0.45, 1.06), (0.34, 0.98)], seg=12, topo=False)
    q.dome("Luz", C("FFF6C2"), 0.36, 0.09, pos=(0, 0.985, 0), segments=12, rings=2, **NEON)
    q.box("Botao", C("F0463C"), (0.13, 0.2, 0.1), (0, 0.42, 0.24), bevel=0.035)
    q.torus("Borracha", INK, 0.13, 0.034, pos=(0, -0.76, 0), rot=(90, 0, 0), segments=8, tube_segments=3)
    return finish(m)


# ------------------------------------------------------------------------------------------------------------- 2. Dona Neide, a vovó do chinelo

PELE_NEIDE = C("FFD6B4")
GRISALHO, GRISALHO2 = C("C3C8DB"), C("EEF0F8")
VESTIDO, VESTIDO2 = C("F0527E"), C("C93562")
MENTA, RENDA, BATOM = C("16BFAE"), C("FFF7EE"), C("D81E46")
AMARELO = C("FFD23F")
COQUE = Casco([(-0.42, 0.54, 0.12, 0.56), (-0.2, 0.69, 0.2, 0.74), (0.14, 0.73, 0.3, 0.82), (0.45, 0.7, 0.58, 0.78), (0.66, 0.54, 0.54, 0.6), (0.78, 0.26, 0.26, 0.3)],
              lados=14, n=2.1)


def cabelo_neide():
    """O cabelo repartido no meio, o coque com o elástico e os grampos, os óculos de gatinho de fundo de garrafa, a cara de quem não gostou e o batom."""
    m = Peca("CabeloNeide")
    q = Q(m)
    COQUE.desenha(q, "Cabelo", GRISALHO, tampa1=True)
    for s in (-1, 1):  # as duas ondas da frente, do repartido até atrás da orelha
        tubo(q, "Cabelo", GRISALHO2 if s < 0 else GRISALHO, [(s * 0.02, 0.61, -0.5), (s * 0.33, 0.55, -0.52), (s * 0.61, 0.24, -0.33), (s * 0.67, -0.13, -0.08)], [0.12, 0.2, 0.18, 0.07], 7)
    # o coque: alto, um pouco torto, com o elástico e dois grampos cruzados
    g = Q(q, (0.05, 0.98, 0.16), (4, 0, -7))
    g.sphere("Cabelo", GRISALHO, 0.41, pos=(0, 0.16, 0), scale=(1.06, 0.92, 1.02), segments=9, rings=6)
    g.torus("Elastico", MENTA, 0.25, 0.085, pos=(0, -0.17, 0), segments=8, tube_segments=3)
    for s in (-1, 1):
        g.tube("Grampo", INK, [(s * 0.6, 0.38, -0.28), (-s * 0.1, 0.12, -0.45), (-s * 0.5, -0.06, -0.2)], 0.034, segments=4, cap_rings=1)
    # a cara
    lente = [(-0.2, 0.1), (-0.18, -0.08), (-0.06, -0.17), (0.09, -0.16), (0.2, -0.05), (0.33, 0.25), (0.12, 0.19), (-0.08, 0.17)]
    for s in (-1, 1):
        g = Q(q, (s * 0.285, 0.06, -0.655), (0, -s * 14, 0))
        aro = [(s * x, y) for x, y in lente]
        g.loop("Armacao", MENTA, [(x, y, 0) for x, y in aro], 0.042, 0.055, normal=(0, 0, 1), segments=4)
        g.aberta("Lente", C("E4F6FF"), shape_leque, pontos=[(x, y, 0.005) for x, y in aro], meio=(0, 0.01, -0.035))
        g.dome("Pupila", INK, 0.092, 0.035, pos=(-s * 0.03, 0.0, -0.028), rot=(-90, 0, 0), scale=(1, 1, 1.15), segments=9, rings=1)
        g.dome("Olho", WHITE, 0.036, 0.03, pos=(-s * 0.03 - 0.036, 0.048, -0.05), rot=(-90, 0, 0), segments=5, rings=1)
        g.dome("Strass", GOLD3, 0.045, 0.04, pos=(s * 0.295, 0.215, -0.04), rot=(-90, 0, 0), segments=6, rings=1, **METAL)
        g.tube("Armacao", MENTA, [(s * 0.24, 0.13, 0.02), (s * 0.39, 0.12, 0.36)], 0.035, segments=4, cap_rings=1)
        # a sobrancelha brava, por cima do aro
        g.tube("Sobrancelha", GRISALHO2, [(-s * 0.2, 0.2, -0.05), (s * 0.02, 0.31, -0.06), (s * 0.24, 0.37, 0.02)], [0.052, 0.066, 0.03], segments=5, cap_rings=1)
        q.sphere("Perola", CREAM, 0.085, pos=(s * 0.68, -0.27, -0.12), segments=6, rings=3)
        q.dome("Bochecha", C("FF9DA2"), 0.115, 0.03, pos=rosto(s * 0.36, -0.21, -0.008), rot=(-90, -s * 37, 0), scale=(1, 1, 0.8), segments=7, rings=1)
    q.tube("Armacao", MENTA, [(-0.1, 0.12, -0.69), (0, 0.15, -0.71), (0.1, 0.12, -0.69)], 0.036, segments=4, cap_rings=1)
    q.sphere("Pele", PELE_NEIDE, 0.1, pos=(0, -0.09, -0.63), scale=(0.95, 1.05, 1.1), segments=6, rings=4)
    # o bico de batom, puxado para um lado
    q.tube("Batom", BATOM, [rosto(-0.13, -0.31, 0.01), rosto(-0.05, -0.28, 0.025), rosto(0.0, -0.295, 0.02), rosto(0.05, -0.275, 0.025), rosto(0.16, -0.25, 0.01)],
           [0.016, 0.036, 0.028, 0.036, 0.016], segments=3, cap_rings=1)
    q.tube("Batom", BATOM, [rosto(-0.08, -0.335, 0.01), rosto(0.01, -0.352, 0.022), rosto(0.1, -0.312, 0.01)], [0.016, 0.042, 0.016], segments=4, cap_rings=1)
    return finish(m)


BLUSA = Casco([(-0.9, 1.0, 0.6, 0.58), (-0.6, 1.06, 0.76, 0.64), (-0.2, 1.1, 0.96, 0.7), (0.14, 1.1, 1.0, 0.7), (0.44, 1.08, 0.82, 0.66), (0.72, 1.0, 0.62, 0.58),
               (0.88, 0.68, 0.46, 0.46)], lados=16, n=(2.5, 3.2), quadra=0.6)


def vestido_neide():
    """O corpete florido de busto de vovó, a gola de renda com o broche e o peito do avental."""
    m = Peca("VestidoNeide")
    q = Q(m)
    BLUSA.desenha(q, "Vestido", VESTIDO, tampa1=True)
    # a gola de renda deitada no vestido, de bico, e o broche
    volta = [20 * i - 90 for i in range(18)]
    gola = [[(0.5 * math.sin(math.radians(g)), 0.96, -0.42 * math.cos(math.radians(g))) for g in volta], [BLUSA.ponto(0.86, g, 0.07) for g in volta],
            [BLUSA.ponto(0.56 + 0.12 * abs(math.sin(math.radians(g))) + 0.045 * (-1) ** i, g, 0.07) for i, g in enumerate(volta)]]
    q.aberta("Renda", RENDA, shape_aneis, aneis=gola)
    q.dome("Broche", GOLD, 0.14, 0.08, pos=(0, 0.55, -0.79), rot=(-60, 0, 0), scale=(1, 1, 1.2), segments=9, rings=1, **METAL)
    q.dome("Alca", MENTA, 0.09, 0.07, pos=(0, 0.57, -0.83), rot=(-60, 0, 0), scale=(1, 1, 1.2), segments=7, rings=1)
    # o avental: o peito e as alças
    us = (-1, -0.5, 0, 0.5, 1)
    linhas = [(-0.92, 0.72), (-0.6, 0.69), (-0.2, 0.62), (0.14, 0.54), (0.36, 0.46)]
    q.aberta("Renda", RENDA, shape_pano, frente=[[BLUSA.frente(w * u, y, 0.04) for u in us] for y, w in linhas], grossura=0.06)
    for s in (-1, 1):
        q.tube("Alca", MENTA, [BLUSA.frente(s * 0.44, 0.3, 0.05), BLUSA.frente(s * 0.52, 0.6, 0.04), (s * 0.5, 0.84, -0.2)], 0.06, segments=4, cap_rings=1)
        flor(q, WHITE if s > 0 else AMARELO, AMARELO if s > 0 else WHITE, BLUSA.frente(s * 0.86, 0.22, 0.02), (s * 0.75, 0.1, -1), 0.19)
        flor(q, AMARELO if s > 0 else WHITE, WHITE if s > 0 else AMARELO, BLUSA.frente(s * 0.86, -0.42, 0.02), (s * 0.75, 0, -1), 0.17, 0.5)
        flor(q, WHITE if s > 0 else AMARELO, AMARELO if s > 0 else WHITE, BLUSA.costas(s * 0.45, 0.3 - 0.45 * (s > 0), 0.02), (s * 0.2, 0, 1), 0.21, 0.8)
    q.tube("Alca", MENTA, [BLUSA.frente(-0.44, 0.35, 0.05), BLUSA.frente(0, 0.38, 0.05), BLUSA.frente(0.44, 0.35, 0.05)], 0.055, segments=4, cap_rings=1)
    return finish(m)


def manga_neide():
    """A manga bufante (nos dois braços), com o babado de renda e uma flor do lado de fora."""
    m = Peca("MangaNeide")
    q = Q(m)
    manga = Casco([(-0.2, 0.55, 0.55, 0.55), (-0.12, 0.7, 0.7, 0.7), (0.14, 0.8, 0.8, 0.8), (0.42, 0.76, 0.76, 0.76), (0.64, 0.6, 0.6, 0.6), (0.76, 0.32, 0.32, 0.32)], lados=12, n=2.7)
    manga.desenha(q, "Vestido", VESTIDO, tampa1=True)
    babado = [[((r + o * math.cos(math.pi * i)) * math.copysign(abs(math.cos(math.pi * i / 8)) ** 0.75, math.cos(math.pi * i / 8)), y,
                (r + o * math.cos(math.pi * i)) * math.copysign(abs(math.sin(math.pi * i / 8)) ** 0.75, math.sin(math.pi * i / 8))) for i in range(16)]
              for r, y, o in ((0.5, -0.24, 0.0), (0.76, -0.33, 0.035), (0.58, -0.12, 0.0))]
    q.aberta("Renda", RENDA, shape_aneis, aneis=babado)
    flor(q, WHITE, AMARELO, manga.ponto(0.24, 90, 0.02), (1, 0.15, 0), 0.24)
    return finish(m)


SAIA = Casco([(-0.9, 1.58, 1.34, 1.3), (-0.78, 1.57, 1.31, 1.27), (-0.45, 1.43, 1.14, 1.1), (-0.1, 1.23, 0.86, 0.83), (0.24, 1.03, 0.6, 0.58)],
             lados=18, n=2.6, pregas=lambda y: 0.036 * max(0.0, min(1.0, (0.1 - y) / 0.8)))


def saia_neide():
    """A saia rodada de pregas, curta e larga para a perna andar, com a barra de renda, o avental de bolso de coração e o laço atrás."""
    m = Peca("SaiaNeide")
    q = Q(m)
    SAIA.desenha(q, "Vestido", VESTIDO, 1)
    SAIA.desenha(q, "Renda", RENDA, 0, 1, fora=0.02)
    # por baixo: a barra dobra para dentro e o forro fecha a saia (o Roblox não desenha o avesso)
    q.aberta("Forro", VESTIDO2, shape_leque_y, pontos=SAIA.volta(SAIA.linhas[0], 0.02), y=-0.55)
    # o cós e o laço nas costas
    SAIA.faixa(q, "Alca", MENTA, [(0.03, 0.02), (0.1, 0.085), (0.24, 0.05)])
    for s in (-1, 1):
        q.sphere("Alca", MENTA, 1.0, pos=(s * 0.28, 0.2, 0.74), rot=(0, s * 14, s * 22), scale=(0.28, 0.18, 0.1), segments=6, rings=4)
        q.tube("Alca", MENTA, [(s * 0.06, 0.12, 0.74), (s * 0.18, -0.22, 1.04), (s * 0.26, -0.56, 1.3)], [0.05, 0.08, 0.1], segments=4, cap_rings=1)
    q.sphere("Alca", MENTA, 0.11, pos=(0, 0.17, 0.76), segments=5, rings=3)
    # o avental e o bolso de coração
    us = (-1, -0.7, -0.35, 0, 0.35, 0.7, 1)
    linhas = [(-0.66, 0.62, -0.08), (-0.56, 0.92, -0.03), (-0.3, 0.96, 0.0), (0.06, 0.82, 0.0)]
    avental = [[SAIA.frente(w * u, y + sobe * (1 - u * u), 0.06) for u in us] for y, w, sobe in linhas]
    q.aberta("Renda", RENDA, shape_pano, frente=avental, grossura=0.09)
    adesivo(q, "Vestido", VESTIDO, lambda x, y, f=0.0: SAIA.frente(x, y, f + 0.055), coracao(0.24), 0.36, -0.28, alto=0.06, giro=4)
    for a, y, r, cor in ((63, -0.36, 0.2, WHITE), (100, -0.5, 0.22, AMARELO), (142, -0.36, 0.2, WHITE)):
        for s in (-1, 1):
            p = SAIA.ponto(y, s * a, 0.03)
            flor(q, cor, AMARELO if cor == WHITE else WHITE, p, Vector((p[0] / 1.5, 0.45, p[2])).normalized(), r, a)
    return finish(m)


def pantufa_neide():
    """A pantufa de coelhinho (nos dois pés): as orelhas de ponta caída, os olhinhos e o nariz."""
    m = Peca("PantufaNeide")
    q = Q(m)
    pe = Casco([(-0.15, 0.56, 0.84, 0.56), (-0.08, 0.62, 0.92, 0.6), (0.1, 0.61, 0.88, 0.59), (0.24, 0.52, 0.72, 0.5), (0.3, 0.28, 0.4, 0.28)], lados=12, n=2.6)
    pe.desenha(q, "Pantufa", C("B69CFF"), tampa0=True, tampa1=True)
    for s in (-1, 1):
        q.tube("Pantufa", C("B69CFF"), [(s * 0.15, 0.2, -0.64), (s * 0.25, 0.54, -0.66), (s * 0.4, 0.47, -0.82)], [0.075, 0.115, 0.07], segments=5, cap_rings=1)
        q.dome("Olhinho", INK, 0.06, 0.04, pos=(s * 0.18, 0.17, -0.8), rot=(-60, -s * 12, 0), segments=6, rings=1)
    q.dome("Focinho", C("FF6FA5"), 0.06, 0.05, pos=(0, 0.06, -0.89), rot=(-80, 0, 0), scale=(1.3, 1, 1), segments=6, rings=1)
    return finish(m)


def chinelo_neide():
    """O chinelo de dedo, segurado pela ponta: a sola de duas cores, a tira em V, a marca do pé de tanto usar e o prego que segura a tira por baixo."""
    m = Peca("ChineloNeide")
    q = Q(m, (0, -0.02, 0), (-20, 0, 0))
    # a sola ao longo de -Z: a ponta (o dedão) na mão, o calcanhar para a frente
    lado = [(0.02, 0.44), (0.3, 0.34), (0.43, 0.04), (0.4, -0.38), (0.31, -0.85), (0.34, -1.4), (0.26, -1.76), (0.0, -1.92)]
    sola = lado + [(-x * 0.97, z) for x, z in lado[1:-1]][::-1]
    for cor, y0, y1, e in ((C("2B6BE4"), -0.14, -0.01, 1.0), (CREAM, -0.02, 0.1, 0.96)):
        q.aberta("Sola", cor, shape_sola, contorno=[(x * e, (z + 0.74) * e - 0.74) for x, z in sola], y0=y0, y1=y1, borda=0.05)
    # a marca do pé: o calcanhar e a planta
    for x, z, r, w in ((0, -1.45, 0.2, 1.2), (0.02, -0.4, 0.23, 0.8)):
        q.dome("Marca", C("E3C9A4"), r, 0.025, pos=(x, 0.094, z), scale=(1.05, 1, w), segments=8, rings=1)
    # a tira em V, gorda, e o botão do dedo
    for s in (-1, 1):
        tubo(q, "Tira", AMARELO, [(0.0, 0.12, -0.16), (s * 0.15, 0.29, -0.4), (s * 0.32, 0.27, -0.76), (s * 0.35, 0.08, -1.04)], [0.08, 0.105, 0.105, 0.08], 5)
    q.sphere("Tira", AMARELO, 0.11, pos=(0, 0.17, -0.14), scale=(1, 1.2, 1), segments=6, rings=4)
    # o conserto de casa: o prego atravessado por baixo da sola
    q.limb("Prego", C("AEB7C8"), (-0.17, -0.16, -0.09), (0.17, -0.16, -0.22), 0.035, segments=4, rings=1, **METAL)
    q.dome("Prego", C("AEB7C8"), 0.085, 0.04, pos=(0.19, -0.16, -0.23), rot=(0, 24, -90), segments=7, rings=1, **METAL)
    return finish(m)


# ------------------------------------------------------------------------------------------------------------ 3. Tonhão, o segurança de balada

PELE_TONHAO = C("C98A5E")
TERNO, LAPELA, GRAVATA, ROSA = C("2E2D42"), C("55557C"), C("E0283C"), C("FF8FC0")
TRONCO = Casco([(-0.88, 1.03, 0.6, 0.6), (-0.5, 1.08, 0.7, 0.66), (-0.1, 1.16, 0.88, 0.74), (0.3, 1.22, 0.98, 0.8), (0.56, 1.18, 0.86, 0.78), (0.76, 0.98, 0.64, 0.68),
                (0.88, 0.62, 0.44, 0.54)], lados=18, n=2.8, quadra=0.6)


def terno_tonhao():
    """O terno que quase não cabe: o peitão, os ombros de armário (bolas em volta da junta), as lapelas de cetim, a camisa, a gravata, o cordão de ouro
    com o cadeado e o lencinho cor-de-rosa; atrás, o meio-cinto com os dois botões e a abertura do paletó."""
    m = Peca("TernoTonhao")
    q = Q(m)
    TRONCO.desenha(q, "Terno", TERNO, tampa1=True)
    for s in (-1, 1):
        q.sphere("Terno", TERNO, 1.0, pos=(s * 0.72, 0.74, 0.14), rot=(0, 0, -s * 22), scale=(0.62, 0.26, 0.52), segments=9, rings=5)  # o trapézio
    # a camisa
    camisa = [(-0.22, 0.02), (-0.1, 0.1), (0.3, 0.3), (0.56, 0.38), (0.76, 0.4)]
    q.aberta("Camisa", WHITE, shape_retalho, frente=[[TRONCO.frente(w * u, y, 0.03) for u in (-1, 0, 1)] for y, w in camisa], para=(0, 0, -1))
    for s in (-1, 1):  # as lapelas, com o bico
        fora = [0.1, 0.32, 0.62, 0.72, 0.56]
        q.aberta("Lapela", LAPELA, shape_pano, frente=[[TRONCO.frente(s * (w + (f - w) * u), y, 0.045 + 0.03 * u) for u in (0, 1)] for (y, w), f in zip(camisa, fora)], grossura=0.09)
        q.dome("Botao", LAPELA, 0.07, 0.05, pos=TRONCO.frente(s * 0.13, -0.42, 0.0), rot=(-90, 0, 0), segments=8, rings=1)
    # a gravata
    tira = [(0.56, 0.075, 0.08), (0.3, 0.125, 0.09), (0.02, 0.16, 0.08), (-0.1, 0.13, 0.08), (-0.24, 0.015, 0.06)]
    q.aberta("Gravata", GRAVATA, shape_pano, frente=[[TRONCO.frente(w * u, y, f) for u in (-1, 0, 1)] for y, w, f in tira], grossura=0.06)
    q.sphere("Gravata", GRAVATA, 0.13, pos=(0, 0.62, -0.87), scale=(1.1, 0.9, 0.7), segments=7, rings=4)
    # o cordão de ouro, por cima de tudo, com o cadeado
    n = 14
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        x, y = -0.62 * math.cos(a), 0.78 - 0.66 * math.sin(a) ** 0.8
        pts.append(TRONCO.frente(x, y, 0.09))
    q.tube("Cordao", GOLD, pts, [0.075 if i % 2 else 0.045 for i in range(n + 1)], segments=5, cap_rings=1, **METAL)
    g = Q(q, TRONCO.frente(0, -0.02, 0.15), (6, 0, 0))
    g.box("Cordao", GOLD, (0.3, 0.25, 0.13), (0, -0.05, 0), bevel=0.05, segments=1, **METAL)
    g.tube("Cordao", GOLD, [(-0.09, 0.05, 0), (-0.08, 0.17, 0), (0, 0.22, 0), (0.08, 0.17, 0), (0.09, 0.05, 0)], 0.032, segments=4, cap_rings=1, **METAL)
    g.dome("Furo", TERNO, 0.045, 0.02, pos=(0, -0.05, -0.062), rot=(-90, 0, 0), segments=6, rings=1)
    # o lencinho
    adesivo(q, "Lenco", ROSA, TRONCO.frente, [(-0.17, -0.06), (0.17, -0.03), (0.2, 0.08), (0.1, 0.19), (0.03, 0.09), (-0.06, 0.22), (-0.16, 0.08)], -0.84, 0.3, alto=0.06)
    # as costas
    q.aberta("Lapela", LAPELA, shape_pano, frente=[[TRONCO.costas(x, -0.28 + s * h, 0.05) for x, h in ((-0.58, 0.045), (-0.52, 0.1), (-0.18, 0.1), (0.18, 0.1), (0.52, 0.1), (0.58, 0.045))]
                                                      for s in (-1, 1)], grossura=0.09, para=(0, 0, 1))
    q.aberta("Lapela", LAPELA, shape_retalho, frente=[[TRONCO.costas(x, y, 0.025) for x in (-0.035, 0.035)] for y in (-0.88, -0.5, -0.36)], para=(0, 0, 1))
    for s in (-1, 1):
        q.dome("Cordao", GOLD, 0.075, 0.05, pos=TRONCO.costas(s * 0.4, -0.28, 0.05), rot=(90, 0, 0), segments=8, rings=1, **METAL)
    return finish(m)


def manga_tonhao():
    """A manga do terno (nos dois braços): o ombro de armário, o muque e a barra."""
    m = Peca("MangaTonhao")
    q = Q(m)
    # a primeira volta dobra a barra para dentro: com o cotovelo dobrado, visto de baixo, a manga não fica vazada
    manga = Casco([(-0.52, 0.43, 0.43, 0.43), (-0.62, 0.53, 0.53, 0.53), (-0.5, 0.57, 0.57, 0.57), (-0.1, 0.63, 0.65, 0.63), (0.3, 0.72, 0.72, 0.7),
                   (0.56, 0.68, 0.66, 0.66), (0.76, 0.5, 0.48, 0.48), (0.86, 0.24, 0.24, 0.24)], lados=14, n=3.0)
    manga.desenha(q, "Terno", TERNO, tampa1=True)
    return finish(m)


def barba_tonhao():
    """A carona do Tonhão: careca com o curativo cor-de-rosa, a sobrancelha brava, o cavanhaque, o palito de dente, a nuca de dobrinhas e o brinco. Os
    olhos ficam atrás dos Oculos."""
    m = Peca("BarbaTonhao")
    q = Q(m)
    for s in (-1, 1):
        q.sphere("Pele", PELE_TONHAO, 1.0, pos=(s * 0.64, 0.02, -0.02), rot=(0, s * 24, 0), scale=(0.09, 0.19, 0.14), segments=7, rings=4)
        tubo(q, "Barba", INK, [(s * 0.05, 0.28, -0.655), (s * 0.24, 0.355, -0.64), (s * 0.47, 0.36, -0.5)], [0.06, 0.08, 0.03], 5)
    q.sphere("Pele", PELE_TONHAO, 0.13, pos=(0, -0.07, -0.65), scale=(1.35, 0.85, 1.0), segments=7, rings=4)
    # o cavanhaque: a volta da boca e a ponta do queixo
    volta = [(-0.24, -0.22), (0.0, -0.17), (0.24, -0.22), (0.3, -0.36), (0.22, -0.5), (0.0, -0.54), (-0.22, -0.5), (-0.3, -0.36)]
    q.loop("Barba", INK, [rosto(x, y, 0.0) for x, y in volta], 0.055, 0.055, normal=(0, 0, 1), segments=5)
    q.sphere("Barba", INK, 1.0, pos=(0, -0.58, -0.56), scale=(0.27, 0.19, 0.19), segments=8, rings=4)
    q.tube("Boca", C("8A4038"), [rosto(-0.15, -0.36, 0.01), rosto(0.02, -0.335, 0.03), rosto(0.16, -0.35, 0.01)], [0.02, 0.036, 0.02], segments=4, cap_rings=1)
    q.limb("Palito", C("FFE7B0"), rosto(0.1, -0.345, 0.0), (0.36, -0.42, -0.98), 0.022, 0.012, segments=4, rings=1)
    # o brinco (o ponto fica na outra orelha)
    q.torus("Brinco", GOLD, 0.075, 0.026, pos=(-0.69, -0.2, -0.05), rot=(90, 70, 0), segments=8, tube_segments=4, **METAL)
    # as dobrinhas da nuca e a careca
    for y, r in ((-0.38, 0.085), (-0.2, 0.075)):
        q.tube("Pele", PELE_TONHAO, [(math.sin(math.radians(a)) * 0.565, y + 0.03 * abs(a) / 60, math.cos(math.radians(a)) * 0.565) for a in (-62, -32, 0, 32, 62)], [0.03, r, r, r, 0.03],
               segments=5, cap_rings=1)
    careca = ((0, 0.42, 0), (0.585, 0.33, 0.585))
    q.dome("Pele", PELE_TONHAO, 0.585, 0.33, pos=careca[0], segments=14, rings=3)
    # o curativo cruzado, da cor do lencinho, com a almofadinha
    for giro in (20, 110):
        adesivo(q, "Curativo", ROSA, lambda x, y, f=0.0: tuple(on_ball(*careca, (x, y, -0.5), f + giro * 1e-4)[0]), ret(0.42, 0.15, 0.05, 1), 0.25, 0.23, alto=0.035, dentro=0.92, giro=giro)
    adesivo(q, "Almofada", WHITE, lambda x, y, f=0.0: tuple(on_ball(*careca, (x, y, -0.5), f + 0.03)[0]), ret(0.11, 0.11, 0.0), 0.25, 0.23, alto=0.02, dentro=0.9, giro=20)
    return finish(m)


# ------------------------------------------------------------------------------------------------------------- 4. El Trovão, o lutador mascarado

PELE_TROVAO = C("A9683F")
AZUL, AZUL2 = C("2563FF"), C("16309E")
RAIO1, RAIO2 = C("FFD91F"), C("FF9F1C")
MASCARA = Casco([(-0.66, 0.5, 0.54, 0.5), (-0.56, 0.63, 0.67, 0.63), (-0.25, 0.685, 0.71, 0.685), (0.15, 0.695, 0.71, 0.695), (0.42, 0.665, 0.68, 0.665), (0.6, 0.55, 0.56, 0.55),
                 (0.71, 0.3, 0.3, 0.3)], lados=18, n=2)


def mascara_trovao():
    """A máscara de lutador: o raio na testa, os olhos em chama, a boca aberta com o bigodinho e o dente de ouro, a crista de raio e o cadarço atrás."""
    m = Peca("MascaraTrovao")
    q = Q(m)
    MASCARA.desenha(q, "Mascara", AZUL, tampa1=True)
    frente = MASCARA.frente
    # os olhos em chama
    for s in (-1, 1):
        chama = [(-0.2, -0.05), (-0.08, -0.16), (0.12, -0.14), (0.22, 0.02), (0.36, 0.27), (0.12, 0.17), (-0.1, 0.1)]
        adesivo(q, "Raio", RAIO1, frente, [(s * x, y) for x, y in chama], s * 0.27, 0.1, alto=0.055, dentro=0.9)
        c = (s * 0.27, 0.09, -0.585)
        olho(q, c, (0.145, 0.13, 0.13), (-s * 0.1, 0.0), pupila=0.5)
        q.tube("Mascara", AZUL, [(s * 0.09, 0.12, -0.755), (s * 0.27, 0.22, -0.755), (s * 0.46, 0.33, -0.62)], [0.04, 0.062, 0.02], segments=5, cap_rings=1)
    q.sphere("Mascara", AZUL, 0.12, pos=(0, -0.07, -0.7), scale=(1.1, 1.0, 1.0), segments=7, rings=4)
    # a boca: a pele, a beirada amarela, o sorriso e o bigodinho
    boca = [(-0.33, -0.28), (-0.17, -0.2), (0.17, -0.2), (0.33, -0.28), (0.29, -0.46), (0.13, -0.55), (-0.13, -0.55), (-0.29, -0.46)]
    adesivo(q, "Pele", PELE_TROVAO, frente, [(x, y + 0.38) for x, y in boca], 0, -0.38, alto=0.035, dentro=0.95)
    q.loop("Raio", RAIO1, [frente(x, y, 0.02) for x, y in boca], 0.045, 0.05, normal=(0, 0, 1), segments=5)
    riso = [(-0.21, 0.05), (0.0, 0.03), (0.21, 0.05), (0.17, -0.06), (0.0, -0.11), (-0.17, -0.06)]
    adesivo(q, "Boca", C("6E1F2B"), lambda x, y, f=0.0: frente(x, y, f + 0.035), riso, 0, -0.42, alto=0.02, dentro=0.96)
    q.aberta("Olho", WHITE, shape_pano, frente=[[frente(x, y, 0.07) for x in (-0.17, -0.06, 0.06, 0.17)] for y in (-0.435, -0.385)], grossura=0.03)
    q.dome("Raio", RAIO1, 0.034, 0.02, pos=frente(0.115, -0.41, 0.07), rot=(-90, 0, 0), segments=6, rings=1)
    for s in (-1, 1):
        q.tube("Bigode", INK, [frente(s * 0.02, -0.29, 0.05), frente(s * 0.13, -0.3, 0.06), frente(s * 0.25, -0.35, 0.05)], [0.03, 0.036, 0.012], segments=4, cap_rings=1)
    raio(q, "Raio", RAIO1, frente, 0.0, 0.42, 0.44, 0.9, fora=0.045)
    # a crista: um raio em pé, da testa até a nuca
    crista = [(-0.6, 0.5), (-0.66, 0.98), (-0.3, 0.8), (-0.2, 1.16), (0.16, 0.86), (0.36, 1.08), (0.6, 0.56), (0.62, 0.2), (0.3, 0.45), (0.0, 0.55)]
    q.slab("Raio", RAIO1, crista, 0.2, plane="ZY", bevel=0.05, segments=1)
    # o cadarço
    q.aberta("Fenda", AZUL2, shape_retalho, frente=[[MASCARA.costas(x, y, 0.02) for x in (-0.09, 0.09)] for y in (-0.5, -0.2, 0.1)], para=(0, 0, 1))
    q.tube("Olho", WHITE, [MASCARA.costas(x, y, 0.045) for x, y in ((-0.14, 0.1), (0.14, 0.0), (-0.14, -0.12), (0.14, -0.24), (-0.14, -0.36), (0.14, -0.47))], 0.025, segments=4, cap_rings=1)
    return finish(m)


def capa_trovao():
    """A capa voando para trás (a perna passa por baixo), com o raio grande nas costas, o forro amarelo e a gola alta; na frente, o peitão, os botões de
    raio e o cordão que segura tudo."""
    m = Peca("CapaTrovao")
    q = Q(m)
    us = (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)
    linhas = [(0.86, 0.8, 0.36), (0.55, 0.95, 0.68), (-0.1, 0.97, 0.76), (-0.95, 1.1, 1.1), (-1.55, 1.48, 1.5), (-2.15, 1.94, 2.1)]

    def costas(u, y, fora=0.0):
        for (y1, w1, z1), (y0, w0, z0) in zip(linhas, linhas[1:]):
            if y >= y0 or (y0, w0, z0) == linhas[-1]:
                t = (y1 - y) / (y1 - y0)
                w, z = w1 + (w0 - w1) * t, z1 + (z0 - z1) * t
                break
        cai = max(0.0, -y) / 2.3
        return (u * w, y - 0.14 * cai * (1 - math.cos(u * 3 * math.pi)) / 2, z + fora - 0.22 * abs(u) ** 2 * (1 - 0.6 * cai) + 0.1 * cai * math.cos(u * 3 * math.pi))
    q.aberta("Capa", AZUL2, shape_pano, frente=[[costas(u, y) for u in us] for y, _, _ in linhas], grossura=0.07, para=(0, 0, 1))
    q.aberta("Forro", RAIO2, shape_retalho, frente=[[costas(u * 0.985, y, -0.075) for u in us] for y, _, _ in linhas], para=(0, 0, -1))
    raio(q, "Raio", RAIO1, lambda x, y, f=0.0: costas(x, y, f), 0.0, -0.52, 1.75, 0.95, fora=0.07)

    # a gola alta, aberta para a frente
    def gola(u, v):
        a = math.radians(-125 + 250 * u)
        r = 0.72 + 0.34 * v + 0.1 * v * abs(math.cos(a / 2))
        return (-r * math.sin(a) * 1.05, 0.74 + 0.95 * v * (0.62 + 0.38 * math.cos(a / 1.4)), r * math.cos(a) * 0.95)
    q.add("Capa", AZUL2, shape_plate, surface=gola, nu=8, nv=2, thickness=0.06, rim=1)
    dentro = [[tuple(Vector(p) - Vector((p[0], 0, p[2])).normalized() * 0.08) for p in (gola(i / 8, v) for i in range(9))] for v in (0.06, 0.5, 0.95)]
    q.aberta("Forro", RAIO2, shape_retalho, frente=dentro, para=(0, 0, -1))
    # as alças por cima do ombro, os botões e o cordão
    for s in (-1, 1):
        q.tube("Capa", AZUL2, [(s * 0.74, 0.5, -0.56), (s * 0.78, 0.86, -0.3), (s * 0.8, 0.86, 0.3)], [0.14, 0.2, 0.2], segments=5, cap_rings=1)
        g = Q(q, (s * 0.72, 0.46, -0.68), (-86, 0, 0))
        g.dome("Raio", RAIO1, 0.2, 0.1, segments=10, rings=2)
        # o peito
        q.dome("Pele", PELE_TROVAO, 0.5, 0.17, pos=(s * 0.47, 0.27, -0.46), rot=(-90, 0, -s * 6), scale=(1.0, 1, 0.66), segments=10, rings=2)
        for y, r in ((-0.28, 0.2), (-0.56, 0.18)):  # o tanquinho
            q.dome("Pele", PELE_TROVAO, r, 0.1, pos=(s * 0.23, y, -0.47), rot=(-90, 0, 0), scale=(1.12, 1, 0.68), segments=7, rings=2)
    q.tube("Raio", RAIO1, [(-0.7, 0.44, -0.74), (-0.36, 0.3, -0.76), (0.0, 0.25, -0.76), (0.36, 0.3, -0.76), (0.7, 0.44, -0.74)], 0.05, segments=5, cap_rings=1)
    return finish(m)


def cinturao_trovao():
    """O cinturão de campeão: a chapa de ouro com o raio no esmalte, as bolinhas em volta e as duas chapas de lado com as pedras."""
    m = Peca("CinturaoTrovao")
    q = Q(m)
    cinta = Casco([(-0.17, 1.03, 0.54, 0.54), (-0.12, 1.08, 0.61, 0.61), (0.2, 1.08, 0.61, 0.61), (0.25, 1.03, 0.54, 0.54)], lados=16, n=6)
    cinta.desenha(q, "Cinta", INK)
    chapa = [(0.62 * math.cos(2 * math.pi * i / 16) * (1.0 if i % 8 else 1.08), 0.4 * math.sin(2 * math.pi * i / 16) * (1.0 if i % 4 or i % 8 == 0 else 1.12)) for i in range(16)]
    q.slab("Chapa", GOLD, chapa, 0.14, pos=(0, 0.05, -0.64), plane="XY", bevel=0.05, segments=1, **METAL)
    q.dome("Esmalte", AZUL, 0.33, 0.07, pos=(0, 0.05, -0.7), rot=(-90, 0, 0), segments=14, rings=2)
    raio(q, "Raio", RAIO1, lambda x, y, f=0.0: (x, y, -0.755 - f), 0, 0.05, 0.5, 0.95, fora=0.05)
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        q.dome("Chapa", GOLD, 0.05, 0.045, pos=(0.5 * math.cos(a), 0.05 + 0.315 * math.sin(a), -0.705), rot=(-90, 0, 0), segments=5, rings=1, **METAL)
    for s in (-1, 1):
        lado = lambda x, y, f=0.0: cinta.ponto(y, s * 52 + x * 60, f)  # noqa: E731,B023
        adesivo(q, "Chapa", GOLD, lado, ret(0.42, 0.44, 0.12, 1), 0, 0.04, alto=0.08, dentro=0.88, **METAL)
        p = Vector(cinta.ponto(0.04, s * 52, 0.06))
        q.dome("Pedra", C("F0344E"), 0.11, 0.08, pos=tuple(p), rot=aim((p.x * 0.55, 0, p.z)), segments=8, rings=2)
    return finish(m)


def munhequeira_trovao():
    """A munhequeira fofa (nos dois braços): azul de faixas amarelas, com o raio do lado de fora."""
    m = Peca("MunhequeiraTrovao")
    q = Q(m)
    b = Casco([(-0.52, 0.53, 0.53, 0.53), (-0.48, 0.6, 0.6, 0.6), (-0.34, 0.61, 0.61, 0.61), (0.08, 0.61, 0.61, 0.61), (0.22, 0.6, 0.6, 0.6), (0.26, 0.53, 0.53, 0.53)], lados=16, n=4)
    b.desenha(q, "Raio", RAIO1, 0, 2)
    b.desenha(q, "Munhequeira", AZUL, 2, 3)
    b.desenha(q, "Raio", RAIO1, 3, 5)
    raio(q, "Raio", RAIO1, lambda x, y, f=0.0: (0.61 + f, y, x), 0, -0.13, 0.36, 1.0, fora=0.05)
    raio(q, "Raio", RAIO1, lambda x, y, f=0.0: (x, y, -0.61 - f), 0, -0.13, 0.36, 1.0, fora=0.05)
    raio(q, "Raio", RAIO1, lambda x, y, f=0.0: (-x, y, 0.61 + f), 0, -0.13, 0.36, 1.0, fora=0.05)
    return finish(m)


# ------------------------------------------------------------------------------------------------------------------------ 5. o Cavaleiro Dourado

ROXO, ROXO2, ROXO3 = C("8A3FFC"), C("B47BFF"), C("4E1FA3")
ESCURO, BRASA = C("1C1430"), C("7DF9FF")
ELMO = Casco([(-0.72, 0.6, 0.62, 0.6), (-0.64, 0.7, 0.74, 0.7), (-0.2, 0.76, 0.81, 0.76), (0.2, 0.76, 0.79, 0.76), (0.5, 0.68, 0.69, 0.68), (0.72, 0.48, 0.48, 0.48),
              (0.84, 0.22, 0.22, 0.22)], lados=18, n=2)


def elmo_ouro():
    """O elmo redondinho: a fresta escura com os dois olhos acesos, o focinho com a grade, os pinos do lado e o penacho roxo voando para trás."""
    m = Peca("ElmoOuro")
    q = Q(m)
    ELMO.desenha(q, "Elmo", GOLD, tampa1=True, **METAL)
    gs = (-66, -52, -36, -18, 0, 18, 36, 52, 66)

    def beira(g, lado):  # a fresta: mais alta no meio de cada olho, fechando nas pontas
        return 0.115 + lado * 0.155 * (1 - (abs(g) / 74) ** 5) - (0.05 * math.exp(-(g / 11) ** 2) if lado > 0 else 0)
    q.aberta("Fresta", ESCURO, shape_retalho, frente=[[ELMO.ponto(beira(g, ld), g, 0.02) for g in gs] for ld in (-1, 1)], para=(0, 0, -1))
    for ld in (-1, 1):
        q.tube("Beirada", GOLD2, [ELMO.ponto(beira(g, ld), g, 0.03) for g in gs], [0.035] + [0.06] * 7 + [0.035], segments=4, cap_rings=1, **METAL)
    for s in (-1, 1):
        amendoa = [(-0.13, 0.0), (-0.09, -0.065), (0.02, -0.085), (0.12, -0.03), (0.16, 0.085), (0.04, 0.075), (-0.07, 0.05)]
        adesivo(q, "Olho", BRASA, lambda x, y, f=0.0: ELMO.frente(x, y, f + 0.03), [(s * x, y) for x, y in amendoa], s * 0.27, 0.11, alto=0.05, dentro=0.8, **NEON)
        # os pinos da viseira
        q.dome("Beirada", GOLD2, 0.17, 0.12, pos=(s * 0.74, 0.02, 0.02), rot=(0, 0, -s * 90), segments=9, rings=2, **METAL)
    # o focinho e a grade de cinco frestas, por onde ele bufa
    bola = ((0, -0.38, -0.58), (0.46, 0.27, 0.42))
    q.sphere("Elmo", GOLD, 1.0, pos=bola[0], scale=bola[1], segments=10, rings=5, **METAL)
    for x, alto in ((-0.27, 0.075), (-0.14, 0.105), (0.0, 0.115), (0.14, 0.105), (0.27, 0.075)):
        q.aberta("Fresta", ESCURO, shape_retalho, frente=[[on_ball(*bola, ((x + w * u) / 0.46, h * alto / 0.27, -math.sqrt(1 - (x / 0.46) ** 2 - (h * alto / 0.27) ** 2)), 0.012)[0]
                                                          for u in (-1, 1)] for h, w in ((-1, 0.018), (-0.6, 0.038), (0, 0.042), (0.6, 0.038), (1, 0.018))], para=(0, 0, -1))
    # a crista e o penacho
    q.tube("Beirada", GOLD2, [ELMO.frente(0, y, 0.0) for y in (0.32, 0.55, 0.74)] + [(0, 0.87, 0.0), (0, 0.74, 0.5), (0, 0.45, 0.72)], [0.04, 0.075, 0.08, 0.08, 0.075, 0.03], segments=5, cap_rings=1, **METAL)
    q.lathe("Beirada", GOLD2, [(0.0, 0.0), (0.16, 0.0), (0.12, 0.1), (0.15, 0.2), (0.0, 0.2)], pos=(0, 0.82, 0.02), segments=8, **METAL)
    for x, sobe, cor, gordo in ((0.0, 0.8, ROXO, 0.32), (-0.2, 0.55, ROXO2, 0.24), (0.2, 0.55, ROXO2, 0.24)):
        tubo(q, "Pena", cor, [(x * 0.3, 0.98, 0.0), (x, 1.06 + sobe * 0.62, 0.12), (x * 1.7, 1.02 + sobe, 0.6), (x * 2.2, 0.72 + sobe * 0.6, 1.08), (x * 2.5, 0.3 + sobe * 0.35, 1.22)],
             [0.07, gordo * 0.8, gordo, gordo * 0.78, 0.03], 5)
    return finish(m)


COURACA = Casco([(-0.84, 1.06, 0.7, 0.62), (-0.74, 1.12, 0.79, 0.68), (-0.4, 1.12, 0.89, 0.69), (0.05, 1.13, 1.02, 0.74), (0.42, 1.12, 0.92, 0.72), (0.76, 1.05, 0.68, 0.64),
                 (0.9, 0.7, 0.5, 0.5)], lados=18, n=(2.7, 3.2))


def peitoral_ouro():
    """A couraça estufada, com o brasão do cofre (a porta redonda com o volante), o gorjal e a beirada. Atrás ela é aberta e vem amarrada, feito tênis."""
    m = Peca("PeitoralOuro")
    q = Q(m)
    COURACA.desenha(q, "Couraca", GOLD, 0, 5, **METAL)
    COURACA.faixa(q, "Beirada", GOLD2, [(-0.85, 0.03), (-0.72, 0.1), (-0.59, 0.0)], **METAL)
    gola = Casco([(0.64, 1.08, 0.7, 0.62), (0.75, 1.13, 0.78, 0.68), (0.87, 1.09, 0.7, 0.66), (0.98, 0.8, 0.6, 0.6), (0.94, 0.62, 0.54, 0.54)], lados=18, n=3.6)
    gola.desenha(q, "Beirada", GOLD2, **METAL)
    brasao(q, (0, 0.06, -1.0), (0, 0, 0), 0.46)
    # as costas: o vão roxo, o cadarço em X e o laço em cima
    vao = [(-0.52, 0.1), (-0.4, 0.17), (0.05, 0.19), (0.42, 0.17), (0.56, 0.1)]
    q.aberta("Brasao", ROXO, shape_retalho, frente=[[COURACA.costas(w * u, y, 0.02) for u in (-1, 1)] for y, w in vao], para=(0, 0, 1))
    for y in (-0.32, -0.04, 0.24):
        for s in (-1, 1):
            q.aberta("Volante", GOLD3, shape_retalho, frente=[[COURACA.costas(x * 0.27, y + s * x * 0.13 + d, f + 0.008 * s) for x, f in ((-1, -0.02), (-0.55, 0.05), (0.55, 0.05), (1, -0.02))]
                                                             for d in (-0.035, 0.035)], para=(0, 0, 1), **METAL)
    for s in (-1, 1):
        alca = [(-0.15, 0.0), (0.03, -0.11), (0.14, -0.06), (0.14, 0.06), (0.03, 0.11)]
        adesivo(q, "Volante", GOLD3, lambda x, y, f=0.0: COURACA.costas(x, y, f + 0.05), [(s * x, y) for x, y in alca], s * 0.15, 0.5, alto=0.05, dentro=0.9, **METAL)
        q.aberta("Volante", GOLD3, shape_retalho, frente=[[COURACA.costas(s * x, y, 0.075) for x, y in par] for par in (((0.0, 0.52), (0.04, 0.46)), ((0.17, 0.27), (0.25, 0.31)))], para=(0, 0, 1), **METAL)
    return finish(m)


def brasao(q, pos, rot, r):
    """O brasão da casa: a porta redonda do cofre, com o volante de quatro braços."""
    g = Q(q, pos, rot)
    g.aberta("Brasao", ROXO, k.shape_torno, rot=(-90, 0, 0), perfil=[(r, 0.0), (r * 0.9, 0.08), (0, 0.1)], seg=14)
    g.torus("Beirada", GOLD2, r * 1.02, r * 0.12, pos=(0, 0, -0.03), rot=(90, 0, 0), segments=14, tube_segments=3, **METAL)
    for a in (45, 135):
        c, s = math.cos(math.radians(a)) * r * 0.62, math.sin(math.radians(a)) * r * 0.62
        g.limb("Volante", GOLD3, (-c, -s, -0.13), (c, s, -0.13), r * 0.09, segments=4, rings=1, **METAL)
        for t in (-1, 1):
            g.dome("Volante", GOLD3, r * 0.17, r * 0.24, pos=(t * c, t * s, -0.11), rot=(-90, 0, 0), segments=7, rings=1, **METAL)
    g.dome("Volante", GOLD3, r * 0.26, r * 0.3, pos=(0, 0, -0.1), rot=(-90, 0, 0), segments=9, rings=2, **METAL)


def ombreira_ouro():
    """A ombreira redonda de duas chapas (nos dois braços), com a pedra roxa do lado de fora."""
    m = Peca("OmbreiraOuro")
    q = Q(m)
    cima = Casco([(-0.02, 0.76, 0.76, 0.76), (0.06, 0.84, 0.84, 0.84), (0.36, 0.84, 0.84, 0.84), (0.62, 0.66, 0.66, 0.66), (0.78, 0.34, 0.34, 0.34)], lados=14, n=2.5)
    baixo = Casco([(-0.4, 0.62, 0.62, 0.62), (-0.33, 0.7, 0.7, 0.7), (0.05, 0.74, 0.74, 0.74)], lados=14, n=2.7)
    cima.desenha(q, "Ombreira", GOLD, 1, tampa1=True, **METAL)
    cima.desenha(q, "Beirada", GOLD2, 0, 1, **METAL)
    baixo.desenha(q, "Ombreira", GOLD, 1, **METAL)
    baixo.desenha(q, "Beirada", GOLD2, 0, 1, **METAL)
    q.dome("Pedra", ROXO, 0.17, 0.13, pos=(0.8, 0.32, 0), rot=(0, 0, -80), segments=10, rings=2)
    return finish(m)


SAIOTE = Casco([(-0.7, 1.42, 1.06, 1.04), (-0.3, 1.27, 0.86, 0.84), (0.1, 1.08, 0.63, 0.61)], lados=20, n=2.4)


def saiote_ouro():
    """O saiote: o pano roxo de pregas e, por cima, as chapas redondas de ouro, abertas para a perna andar; o cinto com a fivela."""
    m = Peca("SaioteOuro")
    q = Q(m)
    SAIOTE.pregas = lambda y: 0.03 * max(0.0, min(1.0, -y / 0.7))
    SAIOTE.desenha(q, "Pano", ROXO3)
    q.aberta("Pano", ROXO3, shape_leque_y, pontos=SAIOTE.volta(SAIOTE.linhas[0]), y=-0.4)
    for i in range(9):
        a = 40 * i
        meia = 17.0
        chapa = [[SAIOTE.ponto(y, a + meia * w * u, 0.06 + 0.07 * (1 - u * u)) for u in (-1, 0, 1)] for y, w in ((-0.66, 0.42), (-0.52, 0.95), (-0.2, 1.05), (0.08, 1.1))]
        n = Vector(SAIOTE.ponto(-0.3, a, 1.0)) - Vector(SAIOTE.ponto(-0.3, a, 0.0))
        q.aberta("Chapa", GOLD, shape_pano, frente=chapa, grossura=0.09, para=tuple(n), **METAL)
    cinto = Casco([(0.0, 1.05, 0.58, 0.58), (0.05, 1.12, 0.68, 0.66), (0.22, 1.1, 0.66, 0.64), (0.27, 1.02, 0.56, 0.55)], lados=18, n=4)
    cinto.desenha(q, "Cinto", GOLD2, **METAL)
    q.dome("Pedra", ROXO, 0.19, 0.13, pos=(0, 0.0, -0.74), rot=(-80, 0, 0), segments=10, rings=2)
    return finish(m)


def martelao_ouro():
    """O martelão: um batedor de bife gigante de ouro, com o cabo roxo dentro da mão."""
    m = Peca("MartelaoOuro")
    q = Q(m, (0, -0.02, 0), (35, 0, 14))  # o cabo desce para a frente e para fora: o -Y dele aponta para o chão, adiante do pé, sem encostar na perna
    q.limb("Cabo", ROXO3, (0, 0.62, 0), (0, -1.5, 0), 0.115, segments=8, rings=1)
    q.sphere("Beirada", GOLD2, 0.19, pos=(0, 0.7, 0), segments=8, rings=5, **METAL)
    for y in (-0.42, -0.98):
        q.aberta("Beirada", GOLD2, k.shape_torno, pos=(0, y, 0), perfil=[(0.11, -0.06), (0.17, -0.03), (0.17, 0.03), (0.11, 0.06)], seg=8, topo=False, **METAL)
    # a cabeça: um barril deitado de lado, com uma cara lisa e a outra de batedor de bife
    c = Q(q, (0, -1.5, 0), (0, 0, 90))
    c.aberta("Martelo", GOLD, k.shape_torno, perfil=[(0.4, -0.72), (0.5, -0.66), (0.5, -0.42), (0.4, -0.34), (0.4, 0.34), (0.5, 0.42), (0.5, 0.66), (0.4, 0.72)], seg=14, base=True, **METAL)
    c.aberta("Beirada", GOLD2, k.shape_torno, perfil=[(0.38, -0.16), (0.46, -0.1), (0.46, 0.1), (0.38, 0.16)], seg=14, topo=False, **METAL)
    for lado in (-1, 1):
        for x, z in ((0, 0), (0.24, 0), (-0.24, 0), (0, 0.24), (0, -0.24)):
            c.dome("Beirada", GOLD2, 0.105, 0.12, pos=(x, lado * 0.715, z), rot=(0 if lado > 0 else 180, 0, 0), segments=6, rings=1, **METAL)
    return finish(m)


def escudo_ouro():
    """O escudo no braço esquerdo, virado para a frente e para fora, com o brasão do cofre."""
    m = Peca("EscudoOuro")
    q = Q(m, (-0.62, -0.1, -0.62), (0, 42, 0))
    contorno = [(-0.72, 0.84), (-0.36, 0.96), (0.0, 1.02), (0.36, 0.96), (0.72, 0.84), (0.86, 0.3), (0.78, -0.3), (0.5, -0.82), (0.0, -1.16), (-0.5, -0.82), (-0.78, -0.3), (-0.86, 0.3)]
    curva = lambda x, y, f=0.0: (x, y, 0.22 * x * x - f)  # noqa: E731
    for label, cor, e, fundo, alto, mat in (("Beirada", GOLD2, 1.0, -0.12, 0.05, "Metal"), ("Escudo", GOLD, 0.88, 0.0, 0.11, "Metal")):
        q.aberta(label, cor, shape_escudo, fora=[curva(x * e, y * e, fundo) for x, y in contorno], borda=[curva(x * e * 0.97, y * e * 0.97, alto) for x, y in contorno],
                 meio=curva(0, 0, alto + 0.05), costas=curva(0, 0, -0.12) if e == 1.0 else None, material=mat)
    brasao(q, (0, 0.1, -0.17), (0, 0, 0), 0.4)
    # a braçadeira
    q.box("Cinta", ROXO3, (0.5, 0.3, 0.3), (0, 0.05, 0.22), bevel=0.08)
    return finish(m)


def shape_escudo(bm, fora, borda, meio, costas=None):
    """Uma chapa abaulada de frente para -Z: a volta de trás, a da frente e o meio (e as costas, na que aparece por trás)."""
    a, b, c = [bm.verts.new(p) for p in fora], [bm.verts.new(p) for p in borda], bm.verts.new(meio)
    d = bm.verts.new(costas) if costas else None
    for i in range(len(a)):
        j = (i + 1) % len(a)
        bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new((b[i], b[j], c))
        if d:
            bm.faces.new((a[j], a[i], d))
    bm.normal_update()
    if sum(f.normal.z * f.calc_area() for f in bm.faces if c in f.verts) > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


BUILDERS = {
    "QuepeZe": quepe_ze, "BigodeZe": bigode_ze, "BarrigaZe": barriga_ze, "ChavesZe": chaves_ze, "LanternaZe": lanterna_ze,
    "CabeloNeide": cabelo_neide, "VestidoNeide": vestido_neide, "MangaNeide": manga_neide, "SaiaNeide": saia_neide, "PantufaNeide": pantufa_neide,
    "ChineloNeide": chinelo_neide,
    "TernoTonhao": terno_tonhao, "MangaTonhao": manga_tonhao, "BarbaTonhao": barba_tonhao,
    "MascaraTrovao": mascara_trovao, "CapaTrovao": capa_trovao, "CinturaoTrovao": cinturao_trovao, "MunhequeiraTrovao": munhequeira_trovao,
    "ElmoOuro": elmo_ouro, "PeitoralOuro": peitoral_ouro, "OmbreiraOuro": ombreira_ouro, "SaioteOuro": saiote_ouro, "MartelaoOuro": martelao_ouro,
    "EscudoOuro": escudo_ouro,
}


def build():
    return [make() for make in BUILDERS.values()]


# ---------------------------------------------------------------------------------------------------- o boneco das fotos (não é modelo do jogo)

# cada um: a escala (altura, largura, fundo, cabeça), a pele e as cores do corpo (as mesmas do Config.GuardLook.Kinds) e as peças
GUARDAS = {
    "CasaZe": dict(Scale=(0.86, 1.08, 1.12, 1.06), Skin=PELE_ZE, Shirt=CAMISA, Pants=MARINHO, Shoes=C("3A2A22"), ShortSleeves=True,
                   Gear=("QuepeZe", "BigodeZe", "BarrigaZe", "ChavesZe", "LanternaZe")),
    "CasaNeide": dict(Scale=(0.76, 0.84, 0.92, 1.04), Skin=PELE_NEIDE, Shirt=VESTIDO, Pants=VESTIDO2, Hips=VESTIDO, Shoes=C("B69CFF"), BareArms=True, Shorts=True,
                      Gear=("CabeloNeide", "VestidoNeide", "MangaNeide", "SaiaNeide", "PantufaNeide", "ChineloNeide")),
    "CasaTonhao": dict(Scale=(1.28, 1.34, 1.26, 0.94), Skin=PELE_TONHAO, Shirt=TERNO, Pants=TERNO, Shoes=C("17161F"), Gear=("TernoTonhao", "MangaTonhao", "BarbaTonhao", "Oculos", "Ponto")),
    "CasaTrovao": dict(Scale=(1.04, 1.26, 1.18, 1.02), Skin=PELE_TROVAO, Shirt=PELE_TROVAO, Pants=AZUL, Shoes=RAIO1, Boots=RAIO1,
                       Gear=("MascaraTrovao", "CapaTrovao", "CinturaoTrovao", "MunhequeiraTrovao")),
    "CasaCavaleiro": dict(Scale=(1.2, 1.1, 1.12, 1.06), Skin=C("EAB892"), Shirt=ROXO3, Pants=ROXO3, Shoes=GOLD2, Boots=GOLD, Gloves=GOLD2,
                          Gear=("ElmoOuro", "PeitoralOuro", "OmbreiraOuro", "SaioteOuro", "MartelaoOuro", "EscudoOuro")),
    "Comum": dict(Scale=(1, 1, 1, 1), Skin=C("EAB892"), Shirt=C("4C8DFF"), Pants=C("3C4A6B"), Shoes=C("26262C"), Gear=()),
}
DOBRA = {"UpperArm": 0.84, "UpperLeg": 0.87}
ORDEM = ("LowerTorso", "UpperTorso", "Head", "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand",
         "RightUpperLeg", "RightLowerLeg", "RightFoot", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot")


def esqueleto(escala, pose):
    """O R15 de pé no chão (y = 0) nessa escala: {membro: (matriz do meio dele, tamanho)}. pose: {junta: (x, y, z) em graus}."""
    with open(os.path.join(HERE, "..", "..", "tools", "preview", "boneco_r15.json"), encoding="utf-8") as f:
        rig = json.load(f)  # os tamanhos e as juntas do R15, lidos num servidor do Roblox
    h, w, d, c = escala

    def e(part):
        return Vector((c, c, c)) if part == "Head" else Vector((w, h, d))
    por_filho = {j[1]: (nome, j) for nome, j in rig["joints"].items()}
    root = rig["hip"] * h + rig["parts"]["HumanoidRootPart"][1] / 2 * h
    out = {"HumanoidRootPart": Matrix.Translation((0, root, 0)) @ lp.place((0, 0, 0), pose.get("Corpo", (0, 0, 0)))}
    for part in ORDEM:
        nome, (pai, _, c0, c1) = por_filho[part]
        ep, ef = e(pai), e(part)
        p0 = Matrix.Translation(Vector(a * b for a, b in zip(c0, ep)))
        p1 = Matrix.Translation(-Vector(a * b for a, b in zip(c1, ef)))
        out[part] = out[pai] @ p0 @ lp.place((0, 0, 0), pose.get(nome, (0, 0, 0))) @ p1
    return {part: (out[part], Vector(a * b for a, b in zip(rig["parts"][part], e(part)))) for part in ORDEM}


def solda(dst, peca, membros):
    """Junta em dst a peça no lugar dela, com a conta do GuardBody (weldGear): a Pivot no ponto do membro, tudo escalado pelo membro de verdade."""
    part, point, ref = peca.attach_to["part"], peca.attach_to["point"], peca.attach_to["size"]
    both = BOTH.get(peca.name)
    for lado in (part, part.replace("Right", "Left")) if both else (part,):
        if lado not in membros:
            continue
        at, size = membros[lado]
        kk = Vector(a / b for a, b in zip(size, ref))
        volta = lp.place((0, 0, 0), (0, 180, 0)) if lado != part and both == "Turn" else Matrix.Identity(4)
        matriz = at @ volta @ Matrix.Diagonal((*kk, 1.0)) @ Matrix.Translation(point)
        for g in peca.groups.values():
            if g.get("exact"):
                continue
            bm = g["bm"].copy()
            bmesh.ops.transform(bm, matrix=matriz, verts=bm.verts)
            mesh = lp.bpy.data.meshes.new("tmp")
            bm.to_mesh(mesh)
            bm.free()
            dst.join(g["label"], g["color"], g["material"], mesh)


def boneco(nome, pose=None, where=None, m=None, so=None, cabeca=1.0):
    """O boneco `nome` de GUARDAS, vestido, no Model m (ou num novo), na matriz `where`. Para as figurinhas: `so` são os membros que aparecem (e as peças
    deles) e `cabeca` aumenta a cabeça."""
    g = GUARDAS[nome]
    m = m or Enfeite("Boneco" + nome, view=VIEW)
    membros = esqueleto((*g["Scale"][:3], g["Scale"][3] * cabeca), pose or {})
    membros = {p: v for p, v in membros.items() if so is None or p in so}
    if where is not None:
        membros = {p: (where @ at, size) for p, (at, size) in membros.items()}
    skin, shirt, pants = g["Skin"], g["Shirt"], g["Pants"]
    cor = {"Head": skin, "UpperTorso": shirt, "LowerTorso": g.get("Hips", pants)}
    for s in ("Right", "Left"):
        cor[s + "UpperArm"] = skin if g.get("BareArms") else shirt
        cor[s + "LowerArm"] = skin if g.get("ShortSleeves") or g.get("BareArms") else shirt
        cor[s + "Hand"] = g.get("Gloves", skin)
        cor[s + "UpperLeg"], cor[s + "LowerLeg"], cor[s + "Foot"] = pants, skin if g.get("Shorts") else g.get("Boots", pants), g["Shoes"]
    for part, (at, size) in membros.items():
        if part == "Head":
            r, h = size.x / 2, size.y / 2
            perfil = [(0.0, -h), (r * 0.74, -h), (r * 0.93, -h * 0.92), (r, -h * 0.7), (r, h * 0.7), (r * 0.93, h * 0.92), (r * 0.74, h), (0.0, h)]
            m.add("Corpo", cor[part], lp.shape_lathe, at, profile=perfil, segments=24)
        else:
            fim = DOBRA.get(part.replace("Right", "").replace("Left", ""))  # o braço e a coxa param na junta: dali para baixo é o antebraço e a canela
            alto = size.y if fim is None else size.y * fim
            m.add("Corpo", cor[part], lp.shape_box, at @ lp.place((0, (size.y - alto) / 2, 0)), size=(size.x * (0.98 if fim else 1), alto, size.z * (0.98 if fim else 1)), bevel=0.09, segments=2)
    import Fardas
    for p in g["Gear"]:
        solda(m, BUILDERS[p]() if p in BUILDERS else getattr(Fardas, Fardas.BUILDERS[p])(), membros)
    if not g["Gear"]:  # o rosto de fábrica do Roblox: os dois olhos e o sorriso
        at, size = membros["Head"]
        for s in (-1, 1):
            m.add("Olho", INK, lp.shape_sphere, at @ lp.place((s * 0.21, 0.12, -0.545), scale=(0.75, 1.15, 0.5)), radius=0.1, segments=10, rings=6)
        riso = [(0.2 * math.sin(math.radians(a)), -0.2 - 0.06 * math.cos(math.radians(a)), 0.0) for a in (-70, -35, 0, 35, 70)]
        m.add("Olho", INK, lp.shape_tube, at, points=[rosto(x, y, -0.015) for x, y, _ in riso], radius=0.03, segments=6, cap_rings=2)
    return m


if __name__ == "__main__":
    lp.run(build)
