"""O prédio que cresce atrás da casa da frente, um andar para cada minério da base (Shared/LevelBook: 30 níveis, 8 minérios).

A origem de cada peça é o meio da torre, na base DAQUELE andar; +Z é a praça e Y é para cima. O servidor põe em (0, Y, -38) no quadro do terreno
(LevelRules.Floors dá o Y). O miolo tem 30 x 26 e o andar 8 de altura (a Pedra são dois: 16). Qualquer andar pode ser o último, e o de cima assenta nele.

  Predio1   Madeira     o puxadinho: tábua, zinco, garrafa na ponta da espera e o varal da quadrilha
  Predio2   Pedra       o forte: cantos de pedrona, janela de arco, ameia redonda, caixa d'água azul
  Predio3   Ferro       a oficina: viga rebitada, janela basculante, cano de cobre, a bigorna com a ferradura
  Predio4   Aco         a onda: fita de janela, brise e a sacada que serpenteia, com a porta do cofre no telhado
  Predio5   Ouro        o palácio: colunas gordas, arcos, friso de moeda, as cúpulas e a pilha de barras
  Predio6   Esmeralda   a estufa: canto chanfrado, janela lapidada, rede na sacada e o cacho de prismas
  Predio7   Rubi        o teatro: janelas que saltam da parede como pedras, toldo de pano e o coração lapidado
  Predio8   Diamante    a coroa: parede em pontas de diamante, janela lapidada e o diamante gigante de máscara

O começo do nome da peça diz quando ela aparece (o servidor apaga as que ainda não chegaram):
  sem nada           assim que o minério chega
  P2_ P3_            daquele passo em diante, e fica quando os outros andares chegam (no passo 4 só vem o enfeite, que é Topo4_)
  Topo_              a laje e a mureta: só no andar que é o último agora
  Topo2_ .. Topo4_   o enfeite do telhado: só no último, daquele passo em diante

Rodar: python3 avenida/art/blender/build_all.py Predios"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

VIEW = (0.62, 0.3, 1.3)
DESENHO = 7000  # triângulos de como é desenhado, antes de saírem as faces escondidas. O teto do que vai para o Roblox está no tests/test_predios.py
METAL = "Metal"


def C(h):
    return lp.rgb(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# corpo, claro e escuro: os Tone do LevelBook
TOM = {1: ("BA7E48", "E2B074", "7A4C2A"), 2: ("8E94A0", "C8CDD6", "626876"), 3: ("565B69", "C77B45", "3A3E4A"), 4: ("9DB4CC", "EEF3F8", "6C86A2"),
       5: ("F2B233", "FFD978", "BE8018"), 6: ("1E9A66", "8FE0B8", "126846"), 7: ("B9233F", "F58A9C", "7C142A"), 8: ("9FDDF2", "F4F9FC", "60AACC")}
TOM = {n: tuple(C(h) for h in hs) for n, hs in TOM.items()}
LUZ, VIDRO, NOITE = C("FFD690"), C("7FB4D0"), C("33405A")  # a janela acesa (cor lisa, sem brilho), a do dia e a apagada
FOLHA, VASO, OURO, CREME = C("4C9A50"), C("C4694A"), C("E8B23E"), C("F3EBDC")
PRETO, BRANCO = C("23263F"), C("F4F4F0")


# ------------------------------------------------------------------------------------------------------------------------------- as formas


def redondo(w, d, r, passos=4):
    """A planta de um andar de canto redondo: planta(folga) devolve o contorno (x, z) com tanto a mais de cada lado."""
    return lambda o=0.0: lp.rounded_outline([(-w / 2 - o, -d / 2 - o), (w / 2 + o, -d / 2 - o), (w / 2 + o, d / 2 + o), (-w / 2 - o, d / 2 + o)],
                                            max(r + o, 0.05), passos)


def chanfrado(w, d, c):
    """A planta de canto cortado."""
    def planta(o=0.0):
        a, b, k = w / 2 + o, d / 2 + o, c + o * 0.586
        return [(-a + k, -b), (a - k, -b), (a, -b + k), (a, b - k), (a - k, b), (-a + k, b), (-a, b - k), (-a, -b + k)]
    return planta


def desloca(planta, dx, dz):
    return lambda o=0.0: [(x + dx, z + dz) for x, z in planta(o)]


def shape_torno(bm, planta, perfil, oco=False):
    """O torno de uma planta qualquer: perfil [(folga, y), ...] de baixo para cima, com tampa nas pontas. oco: o perfil fecha nele mesmo (a mureta)."""
    aneis = [[bm.verts.new((x, y, z)) for x, z in planta(o)] for o, y in perfil]
    n = len(aneis[0])
    pares = list(zip(aneis, aneis[1:])) + ([(aneis[-1], aneis[0])] if oco else [])
    for a, b in pares:
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if not oco:
        bm.faces.new(list(reversed(aneis[0])))
        bm.faces.new(aneis[-1])


def shape_aro(bm, fora, dentro, fundo, frente, chanfro=0.0):
    """A moldura: o anel entre dois contornos (u, v) de tantos pontos, com volume (de `fundo` a `frente`) e a beirada de fora quebrada."""
    def anel(pts, t):
        return [bm.verts.new((u, v, t)) for u, v in pts]
    meio = []
    for (a, b), (c, d) in zip(fora, dentro):
        k = chanfro / max(math.hypot(c - a, d - b), 1e-6)
        meio.append((a + (c - a) * k, b + (d - b) * k))
    aneis = [anel(fora, fundo), anel(fora, frente - chanfro)] + ([anel(meio, frente)] if chanfro else []) + [anel(dentro, frente), anel(dentro, fundo)]
    n = len(fora)
    for a, b in zip(aneis, aneis[1:] + aneis[:1]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))


def shape_almofada(bm, contorno, fundo, frente, chanfro):
    """Uma placa encostada na parede: o contorno (u, v) sai de `fundo` a `frente` e só a beirada da frente quebra (a de trás ninguém vê)."""
    n = len(contorno)
    cu, cv = (max(p[k] for p in contorno) + min(p[k] for p in contorno) for k in (0, 1))
    mu, mv = (max(p[k] for p in contorno) - min(p[k] for p in contorno) for k in (0, 1))
    ku, kv = 1 - 2 * chanfro / mu, 1 - 2 * chanfro / mv
    menor = [(cu / 2 + (u - cu / 2) * ku, cv / 2 + (v - cv / 2) * kv) for u, v in contorno]
    aneis = [[bm.verts.new((u, v, t)) for u, v in pts] for pts, t in ((contorno, fundo), (contorno, frente - chanfro), (menor, frente))]
    for a, b in zip(aneis, aneis[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(list(reversed(aneis[0])))
    bm.faces.new(aneis[-1])


def shape_ponta(bm, contorno, alto, fundo=-0.05, meio=None):
    """Uma ponta de diamante na parede: o contorno (u, v) sobe até um bico a `alto` dela."""
    cu, cv = meio or (sum(p[0] for p in contorno) / len(contorno), sum(p[1] for p in contorno) / len(contorno))
    base, bico = [bm.verts.new((u, v, fundo)) for u, v in contorno], bm.verts.new((cu, cv, alto))
    for k in range(len(base)):
        bm.faces.new((base[k], base[(k + 1) % len(base)], bico))
    bm.faces.new(list(reversed(base)))


def shape_cristal(bm, r, h, ponta=0.3, quina=9.0, torto=0.0):
    """Um cristal de seis lados em pé, que afina embaixo e acaba em bico; as arestas dos grossos são quebradas (`quina` graus; 0 = seis arestas vivas)."""
    def anel(raio, y):
        return [(raio * math.cos(math.radians(60 * k + s * quina)), y, raio * math.sin(math.radians(60 * k + s * quina))) for k in range(6) for s in ((-1, 1) if quina else (0,))]
    shape_gomos(bm, [anel(r * 0.82, 0), anel(r, h * 0.3), anel(r * 0.95, h * (1 - ponta)), [(torto, h, 0.0)]])


def shape_facetas(bm, faces):
    """Um sólido dado pelas faces (listas de pontos); o ponto que duas faces dividem é um vértice só."""
    vs = {}
    for f in faces:
        chaves = [tuple(round(c, 4) for c in q) for q in f]
        for q in chaves:
            if q not in vs:
                vs[q] = bm.verts.new(q)
        bm.faces.new([vs[q] for q in chaves])


def ret(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def shape_gomos(bm, aneis):
    """Anéis de pontos (x, y, z), todos de tantos pontos; um anel de um ponto só é um bico. Tampa nas pontas."""
    vs = [[bm.verts.new(p) for p in a] for a in aneis]
    for a, b in zip(vs, vs[1:]):
        n = max(len(a), len(b))
        for k in range(n):
            j = (k + 1) % n
            face = [a[k], a[j]] if len(a) > 1 else [a[0]]
            face += [b[j], b[k]] if len(b) > 1 else [b[0]]
            bm.faces.new(face)
    if len(vs[0]) > 2:
        bm.faces.new(list(reversed(vs[0])))
    if len(vs[-1]) > 2:
        bm.faces.new(vs[-1])


# os contornos das janelas: forma(folga) -> os pontos (u, v), com o meio da janela na origem


def arco(w, h, passos=6):
    def forma(o=0.0):
        r = w / 2 + o
        pts = [(-r, -h / 2 - o), (r, -h / 2 - o)]
        return pts + [(r * math.cos(math.pi * k / passos), h / 2 - w / 2 + r * math.sin(math.pi * k / passos)) for k in range(passos + 1)]
    return forma


def quadro(w, h, r=0.4, passos=1):
    return lambda o=0.0: lp.rounded_outline([(-w / 2 - o, -h / 2 - o), (w / 2 + o, -h / 2 - o), (w / 2 + o, h / 2 + o), (-w / 2 - o, h / 2 + o)], max(r + o, 0.02), passos)


def roda(r, n=10):
    return lambda o=0.0: [((r + o) * math.cos(2 * math.pi * (k + 0.5) / n), (r + o) * math.sin(2 * math.pi * (k + 0.5) / n)) for k in range(n)]


def lado(qual, w, d, z=0.0, x=0.0):
    """A parede de um bloco w x d: devolve na(u, v, fora, giros) -> a matriz de quem está nela (u para a direita de quem olha, v = altura)."""
    giro = {"F": 0, "D": 90, "E": -90, "T": 180}[qual]
    longe = d / 2 if qual in "FT" else w / 2
    base = Matrix.Translation((x, 0, z)) @ lp.place((0, 0, 0), (0, giro, 0)) @ Matrix.Translation((0, 0, longe))
    return lambda u=0.0, v=0.0, t=0.0, rot=(0, 0, 0), escala=None: base @ lp.place((u, v, t), rot, escala)


class Predio:
    def __init__(self, n, vivo=75):
        """vivo: a quina mais fechada que isto (graus) fica viva; as outras ficam lisas. As pedras lapidadas querem quase todas vivas."""
        self.n = n
        self.corpo, self.claro, self.escuro = TOM[n]
        self.m = lp.Model(f"Predio{n}", limit=DESENHO, view=VIEW, sharp=math.radians(vivo))
        self.m.heavy = True

    def usa(self, *rotulos):
        """Os rótulos que o servidor apaga ou deixa sozinhos: cada um com as malhas só dele."""
        for r in rotulos:
            self.m.separate(r)

    def poe(self, rot, cor, forma, onde=None, material="", **kw):
        self.m.add(rot, cor, forma, onde, material, **kw)

    def torno(self, rot, cor, planta, perfil, onde=None, oco=False, material=""):
        self.poe(rot, cor, shape_torno, onde, material, planta=planta, perfil=perfil, oco=oco)

    def caixa(self, rot, cor, size, onde=None, bevel=0.0, material=""):
        self.poe(rot, cor, lp.shape_box, onde, material, size=size, bevel=bevel)

    def lathe(self, rot, cor, perfil, onde=None, segs=10, material=""):
        self.poe(rot, cor, lp.shape_lathe, onde, material, profile=perfil, segments=segs)

    def prisma(self, rot, cor, contorno, fundo, onde=None, plano="XY", bevel=0.0, material=""):
        self.poe(rot, cor, lp.shape_prism, onde, material, outline=contorno, depth=fundo, plane=plano, bevel=bevel)

    def tubo(self, rot, cor, pontos, raio, segs=6, material=""):
        self.poe(rot, cor, lp.shape_sweep, None, material, points=pontos, radius=raio, segments=segs)

    def placa(self, rot, cor, contorno, sai, onde, chanfro=0.18, fundo=-0.3, material=""):
        """Uma placa (ou pedra, ou tábua) encostada na parede; contorno: os pontos, ou (largura, altura)."""
        self.poe(rot, cor, shape_almofada, onde, material, contorno=ret(*contorno) if isinstance(contorno, tuple) else contorno, fundo=fundo, frente=sai, chanfro=chanfro)

    def janela(self, na, u, v, forma, moldura, vidro, rot="Janela", larga=0.42, sai=0.5, chanfro=0.14, grade=(), peitoril=0.0, h=0.0, fundo=0.0, material=""):
        """Uma janela com volume: a moldura salta `sai` da parede e o vidro fica lá no fundo (a `fundo` da parede). grade: as barras (u, v, largura, altura)."""
        rm, rv = (rot, rot) if isinstance(rot, str) else rot
        self.poe(rm, moldura, shape_aro, na(u, v), material, fora=forma(larga), dentro=forma(0.0), fundo=-0.25, frente=sai, chanfro=chanfro)
        self.prisma(rv, vidro, forma(0.03), 0.3, na(u, v, fundo - 0.05))
        for gu, gv, gw, gh in grade:
            self.caixa(rm, moldura, (gw, gh, 0.3), na(u + gu, v + gv, fundo + 0.1))
        if peitoril:
            self.placa(rm, moldura, (peitoril, 0.46), sai + 0.4, na(u, v - h / 2 - larga * 0.6), chanfro=0.16)

    def tubo_em(self, rot, cor, onde, pontos, raio, segs=4):
        self.poe(rot, cor, lp.shape_sweep, onde, points=pontos, radius=raio, segments=segs)

    def ponta(self, rot, cor, contorno, alto, onde, meio=None, material=""):
        self.poe(rot, cor, shape_ponta, onde, material, contorno=contorno, alto=alto, meio=meio)

    def cristal(self, rot, cor, x, y, z, r, h, tomba=0.0, para=0.0, **kw):
        """Um cristal que nasce em (x, y, z) e tomba `tomba` graus para o lado `para` (0 = a praça, 90 = a direita)."""
        m = Matrix.Translation((x, y, z)) @ lp.place((0, 0, 0), (0, para, 0)) @ lp.place((0, 0, 0), (tomba, 0, 0)) @ lp.place((0, 0, 0), (0, 13 * x, 0))
        self.poe(rot, cor, shape_cristal, m, r=r, h=h, quina=9.0 if r > 1.3 else 0.0, **kw)

    def rebite(self, rot, cor, onde, r=0.32):
        """Meia bolinha achatada, de cinco lados: de longe é um ponto de luz."""
        self.lathe(rot, cor, [(r, -0.05), (r * 0.72, r * 0.62), (0, r * 0.8)], onde @ lp.place((0, 0, 0), (90, 0, 0)), 5)

    def planta(self, rot, x, y, z, k=1.0, vaso=VASO, folha=FOLHA, rv=None):
        """Um vaso com a sua moita: três bolotas."""
        self.lathe(rv or rot, vaso, [(0.5 * k, 0), (0.7 * k, 1.0 * k), (0.88 * k, 1.05 * k), (0.86 * k, 1.35 * k)], lp.place((x, y, z)), 7)
        for i, (dx, dy, dz, r) in enumerate(((0, 2.2, 0, 1.0), (0.62, 1.75, 0.3, 0.78), (-0.64, 1.7, 0.05, 0.74))):
            self.m.blob(rot, folha, r * k, (x + dx * k, y + dy * k, z + dz * k), (15, 40 * i, 0), scale=(1, 0.95, 1), subdivisions=1, lumps=0.05, seed=i)

    def pronto(self):
        self.m.pivot()
        return self.m


# --------------------------------------------------------------------------------------------------------------------- 1. o puxadinho de madeira


def zinco(p, rot, cor, w, fundo, onde, ondas=9, grosso=0.22, alto=0.2):
    """A telha de zinco: a onda corre de um lado ao outro (x) e a telha desce no z."""
    n = ondas * 2
    cima = [(-w / 2 + w * k / n, alto * (1 if k % 2 else -1)) for k in range(n + 1)]
    p.prisma(rot, cor, cima + [(x, y - grosso) for x, y in reversed(cima)], fundo, onde)


def madeira():
    p = Predio(1)
    m, corpo, claro, escuro = p.m, p.corpo, p.claro, p.escuro
    CHAPA, PET, VERM = C("A9B1B8"), C("5FA46A"), C("B5483C")
    p.usa("P2_Tabua", "P2_Viga", "P2_Chapa", "P2_Remendo", "P2_Garrafa", "P2_Janela", "P3_Tabua", "P3_Viga", "P3_Chapa", "P3_Janela", "P3_Roupa", "P3_Listra", "P3_Varal", "P3_Remendo")

    def tabuas(rot, cores, na, w, y0, y1, n, torto, pula=()):
        """A parede de tábuas deitadas, cada uma por cima da de baixo; umas são mais curtas e uma ou outra é de outra obra."""
        h = (y1 - y0) / n
        for k in range(n):
            if k in pula:
                continue
            cor = cores[1] if k in torto else cores[0]
            r = cores[2] if k in torto else rot
            p.caixa(r, cor, (w + (0.35 if k % 2 else -0.1), h + 0.22, 0.34), na(0.14 * (-1) ** k, y0 + h * (k + 0.5), 0.12, (-3.4, 0, torto.get(k, 0))), bevel=0.09)

    # o de baixo: sai para a direita da casa, que é por onde ele aparece da praça
    x0, x1, z0, z1 = -6.4, 14.2, -2.0, 18.4
    w, d, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    p.caixa("P2_Tabua", corpo, (w - 0.3, 7.3, d - 0.3), lp.place((cx, 3.65, cz)))
    for q, n, torto in (("F", 6, {3: 1.6}), ("D", 6, {1: -0.9, 4: 0.7}), ("E", 5, {})):
        tabuas("P2_Tabua", (corpo, claro, "P2_Remendo"), lado(q, w - 0.3, d - 0.3, cz, cx), (w if q == "F" else d) - 0.3, 0.05, 7.3, n, torto)
    F = lado("F", w, d, cz, cx)
    for u in (-9.9, 1.6, 9.9):  # os esteios
        p.caixa("P2_Viga", escuro, (0.8, 7.5, 0.7), F(u, 3.75, 0.15, (0, 0, 1.2 if u > 5 else -0.8)), bevel=0.14)
    p.caixa("P2_Viga", escuro, (0.8, 7.5, 0.7), lado("D", w, d, cz, cx)(8.6, 3.75, 0.15), bevel=0.14)
    # a laje de tábua, com as esperas: a obra que ainda vai subir. A garrafa na ponta é para ninguém se espetar
    p.caixa("P2_Viga", escuro, (w + 1.3, 0.7, d + 1.0), lp.place((cx, 7.65, cz)), bevel=0.2)
    for x, z in ((-5.3, 14.6), (13.0, 14.6), (13.0, 1.0), (4.2, 14.6)):
        p.caixa("P2_Viga", escuro, (0.6, 3.6, 0.6), lp.place((x, 9.6, z), (0, 20, 2 if x > 0 else -2)), bevel=0.1)
        p.lathe("P2_Garrafa", PET, [(0, 0), (0.42, 0.05), (0.46, 1.0), (0.18, 1.45), (0.18, 1.7), (0, 1.7)], lp.place((x, 11.2, z), (0, 0, 2 if x > 0 else -2)), 8)
    # do lado da casa: a porta com o toldo de zinco, a janela e o tambor da água da chuva
    p.janela(F, 6.5, 3.2, quadro(2.6, 5.6, 0.3), claro, escuro, ("P2_Remendo", "P2_Viga"), sai=0.75, fundo=0.38)
    p.caixa("P2_Remendo", claro, (0.4, 0.4, 0.4), F(7.4, 3.0, 0.6), bevel=0.12)
    zinco(p, "P2_Chapa", CHAPA, 5.2, 2.7, F(6.6, 6.7, 1.3, (24, 0, 0)), ondas=4, alto=0.14)
    D = lado("D", w, d, cz, cx)
    for u in (-4.6, 3.6):
        p.janela(D, u, 4.2, quadro(3.0, 2.6, 0.2), claro, LUZ, ("P2_Remendo", "P2_Janela"), grade=((0, 0, 0.24, 2.6),), sai=0.8, fundo=0.38)
    p.lathe("P2_Chapa", CHAPA, [(1.15, 0), (1.15, 1.45), (1.32, 1.6), (1.15, 1.75), (1.18, 3.15), (1.0, 3.15), (0.95, 2.8), (0, 2.8)], lp.place((15.6, 0, 13.4)), 12)

    # o de cima: tábua clara, de outra obra, com a sacadinha do lado da casa
    x0, x1, z0, z1 = -6.0, 13.8, -1.4, 15.6
    w, d, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    p.caixa("P3_Tabua", claro, (w - 0.3, 7.6, d - 0.3), lp.place((cx, 11.9, cz)))
    F, D, E = (lado(q, w - 0.3, d - 0.3, cz, cx) for q in "FDE")
    tabuas("P3_Tabua", (claro, escuro, "P3_Viga"), F, w - 0.3, 8.1, 15.7, 6, {2: -1.1})
    tabuas("P3_Tabua", (claro, escuro, "P3_Viga"), D, d - 0.3, 8.1, 15.7, 6, {4: 0.9})
    tabuas("P3_Tabua", (claro, escuro, "P3_Viga"), E, d - 0.3, 8.1, 15.7, 5, {})
    for na, u in ((F, -9.6), (F, 9.6), (D, 8.2), (D, -8.2), (E, -8.2)):
        p.caixa("P3_Viga", escuro, (0.8, 7.8, 0.7), na(u, 12.0, 0.15), bevel=0.14)
    # o telhado de zinco, caindo para trás, com o pneu e o tijolo que seguram a telha
    p.caixa("P3_Viga", escuro, (w + 1.0, 0.8, 0.8), lp.place((cx, 16.3, z1 - 0.2)), bevel=0.15)
    zinco(p, "P3_Chapa", CHAPA, w + 2.6, d + 3.0, lp.place((cx, 16.55, cz + 0.2), (-3.6, 0, 0)), ondas=13, alto=0.19)
    m.torus("P3_Varal", PRETO, 1.25, 0.5, (-1.6, 17.3, 9.0), (-4, 0, 2), segments=14, tube_segments=6)
    # a janela de duas folhas e a porta da sacada, acesas
    p.janela(F, -4.4, 12.6, quadro(3.8, 3.0, 0.25), escuro, LUZ, ("P3_Viga", "P3_Janela"), grade=((0, 0, 0.26, 3.0), (0, 0, 3.8, 0.24)), sai=0.8, fundo=0.38)
    for s in (-1, 1):
        p.caixa("P3_Tabua", claro, (1.9, 3.5, 0.24), F(-4.4 + s * 3.4, 12.6, 0.75, (0, s * -20, 0)), bevel=0.08)
    p.janela(F, 6.6, 11.6, quadro(2.6, 5.4, 0.25), escuro, LUZ, ("P3_Viga", "P3_Janela"), grade=((0, 0.4, 2.6, 0.26),), sai=0.8, fundo=0.38)
    p.janela(D, 0.2, 12.4, quadro(3.6, 3.0, 0.25), escuro, LUZ, ("P3_Viga", "P3_Janela"), grade=((0, 0, 0.26, 3.0), (0, 0, 3.6, 0.24)), sai=0.8, fundo=0.38)
    # a sacada: as tábuas, as mãos-francesas e o parapeito de pau
    a0, a1, b0, b1 = 8.4, 16.4, 15.2, 19.6
    p.caixa("P3_Viga", escuro, (a1 - a0, 0.6, b1 - b0), lp.place(((a0 + a1) / 2, 8.5, (b0 + b1) / 2)), bevel=0.14)
    for x in (a0 + 0.35, 12.4, a1 - 0.35):
        p.caixa("P3_Viga", escuro, (0.5, 3.2 if x < 16 else 7.0, 0.5), lp.place((x, 10.1 if x < 16 else 12.0, b1 - 0.35), (0, 0, 1)), bevel=0.1)
    for y in (9.9, 11.3):
        p.caixa("P3_Tabua", claro, (a1 - a0 + 0.3, 0.62, 0.3), lp.place(((a0 + a1) / 2, y, b1 - 0.1), (0, 0, 0.8 if y > 10 else -0.8)), bevel=0.1)
        p.caixa("P3_Tabua", claro, (0.3, 0.62, b1 - b0 - 0.4), lp.place((a1 - 0.05, y, (b0 + b1) / 2)), bevel=0.1)
    for x in (9.4, 15.4):
        p.tubo("P3_Viga", escuro, [(x, 8.4, b1 - 0.8), (x, 5.9, 18.1)], 0.24, 5)
    # o varal da quadrilha: a camisa listrada, a máscara e a ceroula
    p.tubo("P3_Varal", PRETO, [(a1 - 0.4, 15.2, b1 - 0.35), (12.6, 14.5, 18.0), (9.0, 14.3, 16.6), (6.9, 15.0, 15.6)], 0.07, 4)
    def roupa(x, z, y, forma, cor, rot, giro):
        p.prisma(rot, cor, forma, 0.22, lp.place((x, y, z), (0, giro, 0)), bevel=0.06)
    camisa = [(-0.75, -1.5), (0.75, -1.5), (0.8, -0.35), (1.25, -0.85), (1.75, -0.45), (0.95, 0.55), (0.4, 0.6), (0, 0.4), (-0.4, 0.6), (-0.95, 0.55), (-1.75, -0.45), (-1.25, -0.85), (-0.8, -0.35)]
    roupa(14.2, 18.75, 14.05, camisa, BRANCO, "P3_Roupa", 18)
    for y in (-0.15, -0.65, -1.15):
        p.caixa("P3_Listra", PRETO, (1.62, 0.24, 0.32), lp.place((14.2, 14.05 + y, 18.75), (0, 18, 0)))
    roupa(11.0, 17.4, 13.9, [(-0.8, 0.55), (-0.85, -1.2), (-0.12, -1.2), (0, -0.3), (0.12, -1.2), (0.85, -1.2), (0.8, 0.55)], VERM, "P3_Remendo", 20)
    roupa(8.7, 16.5, 13.9, [(-0.4, 0.5), (0.4, 0.5), (0.4, -0.9), (0.9, -1.1), (0.8, -1.55), (-0.3, -1.5), (-0.4, -1.1)], BRANCO, "P3_Roupa", 24)
    # a antena com palha de aço na ponta
    p.tubo("P3_Varal", PRETO, [(-3.6, 16.6, 4.0), (-3.6, 21.6, 4.0)], 0.13, 5)
    for k, y in enumerate((21.3, 20.4, 19.5)):
        p.tubo("P3_Varal", PRETO, [(-5.3 + 0.35 * k, y, 4.0), (-1.9 - 0.35 * k, y, 4.0)], 0.09, 4)
    for x in (-5.3, -1.9):
        m.blob("P3_Chapa", CHAPA, 0.42, (x, 21.3, 4.0), subdivisions=1, lumps=0.15, seed=3)
    return p.pronto()


# --------------------------------------------------------------------------------------------------------------------------- 2. o forte de pedra


def pedra():
    p = Predio(2)
    corpo, claro, escuro = p.corpo, p.claro, p.escuro
    AZUL, PAU, CARMIM = C("3C78BE"), C("9A6A40"), C("BC4040")
    p.usa("P2_Sacada", "P2_Pedra", "P2_Quina", "P2_Janela", "P2_Vidro", "P2_Folha", "P2_Vaso", "Topo_Ameia", "Topo2_Bandeira", "Topo3_Caixa", "Topo3_Pe", "Topo3_Pedrona")
    W, D = 30.0, 25.9
    base = desloca(redondo(W, D, 1.6, 3), 0, -0.05)
    # os dois andares numa parede só; a frente é lisa embaixo, onde a casa encosta, e o alto abre numa beirada de pedra
    p.torno("Pedra", corpo, base, [(0, 0), (0, 15.5)])
    p.torno("Pedra", corpo, base, [(-0.2, 13.4), (0.95, 14.6), (0.95, 14.9), (-0.2, 14.9)])
    p.torno("Quina", claro, base, [(0.6, 14.85), (1.1, 15.0), (1.1, 15.75), (0.85, 16.0), (0.0, 16.0)])
    F, R, L, T = (lado(q, W, D, -0.05) for q in "FDET")
    # os contrafortes: duas pernas de pedra dos lados da casa, que tapam o vão entre ela e a torre
    for s in (-1, 1):
        aneis = []
        for y, fora, z in ((0, 0.7, 16.4), (1.4, 0.6, 16.3), (6.2, 0.15, 14.6), (7.9, 0.0, 13.2)):
            a, b = 12.2, 14.9 + fora
            aneis.append([(s * a, y, z - 0.5), (s * (a + 0.5), y, z), (s * (b - 0.6), y, z), (s * b, y, z - 0.6), (s * b, y, 8.0), (s * a, y, 8.0)])
        p.poe("Pedra", corpo, shape_gomos, None, aneis=aneis)
    # as pedronas: as quinas de cima a baixo e umas soltas na parede, claras e escuras, cada uma de um tamanho
    def pedrona(na, u, v, w, h, cor, sai=0.36):
        p.placa("Quina" if cor == claro else "Rodape", cor, (w, h), sai, na(u, v), chanfro=0.26)
    for k in range(7):
        y, longa, cor = 1.05 + k * 2.03, k % 2 == 0, claro if k % 2 == 0 else escuro
        for s in (-1, 1):
            if y > 7.5:
                pedrona(F, s * (13.3 if longa else 13.9), y, 3.2 if longa else 2.0, 1.74, cor)
            pedrona(R if s > 0 else L, -s * (11.8 if longa else 11.2), y, 2.0 if longa else 3.2, 1.74, cor)
    for na, s in ((R, 1), (L, -1)):
        for i, (u, v, w, h) in enumerate(((-5.4, 1.9, 2.9, 1.7), (2.2, 5.4, 2.6, 1.5), (7.0, 1.6, 2.6, 1.7))):
            pedrona(na, s * u, v, w, h, claro if i % 2 else escuro, 0.26)
    # as janelas de arco, fundas
    jan = arco(2.5, 3.9, 5)
    for na, us in ((F, (-10.4, 10.4)), (R, (-7.4, 0.4, 7.8)), (L, (-7.8, -0.4, 7.4))):
        for i, u in enumerate(us):
            acesa = (i + (na is R)) % 2 == 0
            p.janela(na, u, 11.7, jan, claro, LUZ if acesa else NOITE, ("Quina", "Janela" if acesa else "Vidro"), larga=0.62, sai=0.62, chanfro=0.2,
                     grade=((0, -0.2, 0.24, 3.6),), peitoril=4.0, h=3.9)

    # passo 2: as duas sacadas de canto, com vaso, e o anexo de trás
    for s in (-1, 1):
        cx, cz = s * 14.0, 13.3  # do lado da casa: nada entra na sala de trás do Sobrado
        laje = desloca(redondo(5.7, 6.4, 2.6, 2), cx, cz)
        p.torno("P2_Sacada", claro, laje, [(-1.9, 6.7), (-0.5, 7.7), (0, 7.9), (0, 8.5), (-0.2, 8.7)])
        p.torno("P2_Sacada", claro, laje, [(-0.75, 10.55), (0.0, 10.55), (0.0, 11.1), (-0.75, 11.1)], oco=True)
        for x, z in laje(-0.4):
            if (z > 13.4 or abs(x) > 15.5) and z > 11:
                p.lathe("P2_Sacada", claro, [(0.3, 8.6), (0.5, 9.2), (0.42, 9.7), (0.22, 10.65)], lp.place((x, 0, z)), 5)
        p.planta("P2_Folha", s * 14.4, 8.65, 14.4, 1.3, rv="P2_Vaso")
    atras = desloca(redondo(33.0, 15.0, 2.2, 2), 0, -19.5)
    p.torno("P2_Pedra", corpo, atras, [(0, 0), (0, 14.7), (-0.2, 15.2)])
    p.torno("P2_Quina", claro, atras, [(-0.3, 15.0), (0.35, 15.2), (0.35, 15.8), (0.1, 15.98)])
    AR, AL, AT = (lado(q, 33.0, 15.0, -19.5) for q in "DET")
    for na, us in ((AR, (-3.0,)), (AL, (3.0,)), (AT, (0.4,))):
        for i, u in enumerate(us):
            p.janela(na, u, 11.6, jan, claro, NOITE if i else LUZ, ("P2_Quina", "P2_Vidro" if i else "P2_Janela"), larga=0.55, sai=0.5, chanfro=0.18)
        p.placa("P2_Quina", claro, (3.1, 1.8), 0.26, na(-4.4, 4.6), chanfro=0.24)

    # o topo: o piso e a mureta de forte, com ameias redondas
    p.torno("Topo_Ameia", corpo, base, [(-1.0, 15.9), (-1.0, 16.25)])
    p.torno("Topo_Ameia", corpo, base, [(-0.9, 16.0), (0.75, 16.0), (0.75, 17.2), (-0.9, 17.2)], oco=True)
    ameia = [(-1.5, 0), (1.5, 0), (1.5, 1.25), (0.9, 1.9), (-0.9, 1.9), (-1.5, 1.25)]
    for na, us in ((F, (-13.6, -8.2, -2.75, 2.75, 8.2, 13.6)), (R, (-10.6, -3.6, 3.6, 11.0)), (L, (-11.0, -3.6, 3.6, 10.6))):
        for u in us:
            p.placa("Topo_Ameia", corpo, ameia, 0.85, na(u, 17.1), fundo=-0.95, chanfro=0.22)
    # passo 2: duas flâmulas nos cantos da frente: agora o forte tem dono
    for px in (-14.2, 11.6):
        p.lathe("Topo2_Bandeira", CARMIM, [(0.2, 17.0), (0.17, 24.2), (0.42, 24.6), (0, 25.1)], lp.place((px, 0, 12.0)), 5)
        aneis = []
        for i in range(5):
            x, meia = i * 1.25, 1.35 - 0.3 * i
            o = 0.35 * math.sin(i * 1.7)
            aneis.append([(px + 0.1 + x, 22.6 + 0.12 * i + dy, 12.0 + o + dz) for dy, dz in ((-meia, -0.12), (meia, -0.12), (meia, 0.12), (-meia, 0.12))])
        p.poe("Topo2_Bandeira", CARMIM, shape_gomos, None, aneis=aneis)
    # passo 3: a caixa d'água azul, no cavalete, e a pedrona que ninguém sabe como subiu
    p.lathe("Topo3_Caixa", AZUL, [(3.0, 0), (3.3, 1.8), (3.55, 1.9), (3.75, 3.7), (4.1, 3.8), (4.1, 4.3), (3.2, 5.0), (1.0, 5.4), (1.0, 5.8), (0, 5.8)], lp.place((-7.4, 19.4, 4.0)), 12)
    for a in range(4):
        x, z = 2.2 * math.cos(a * 1.571 + 0.785), 2.2 * math.sin(a * 1.571 + 0.785)
        p.caixa("Topo3_Pe", PAU, (0.8, 3.2, 0.8), lp.place((-7.4 + x, 17.8, 4.0 + z)))
    p.caixa("Topo3_Pe", PAU, (6.4, 0.5, 6.4), lp.place((-7.4, 19.2, 4.0), (0, 10, 0)))
    p.m.blob("Topo3_Pedrona", corpo, 4.4, (6.6, 18.4, 3.0), (20, 30, 14), scale=(1.2, 1.08, 0.95), subdivisions=2, lumps=0.13, seed=9, floor=16.2)
    p.caixa("Topo3_Pe", PAU, (0.9, 6.2, 0.9), lp.place((1.6, 18.2, 6.6), (18, 0, -38)))  # a escora: sem ela a pedrona rola em cima da casa
    p.m.blob("Topo3_Pedrona", corpo, 2.3, (11.2, 17.2, 6.4), (0, 0, 0), scale=(1.15, 0.9, 1.0), subdivisions=2, lumps=0.09, seed=8, floor=16.2)
    return p.pronto()


# ------------------------------------------------------------------------------------------------------------------------- 3. a oficina de ferro


def ferro():
    p = Predio(3)
    corpo, cobre, escuro = p.corpo, p.claro, p.escuro
    ACO = C("8C919E")
    p.usa("P2_Passarela", "P2_Toldo", "P2_Folha", "P3_Parede", "P3_Friso", "P3_Janela", "Topo_Mureta", "Topo3_Chamine", "Topo4_Aco", "Topo4_Ferradura")
    W, D = 29.6, 25.6
    base = chanfrado(W, D, 2.3)
    p.torno("Parede", corpo, base, [(0, 0), (0, 7.5)])
    p.torno("Viga", escuro, base, [(0.3, 0), (0.3, 0.8), (-0.1, 1.1)])
    # a viga mestra em cima: um "C" de cobre deitado, com os rebites na alma
    p.torno("Friso", cobre, base, [(-0.2, 6.55), (0.7, 6.55), (0.7, 6.95), (0.25, 7.1), (0.25, 7.5), (0.7, 7.65), (0.7, 8.0)])
    F, R, L, T = (lado(q, W, D) for q in "FDET")
    for na, us in ((F, (-10.4, -6.2, -2.1, 2.1, 6.2, 10.4)), (R, (-7.4, 0, 7.4)), (L, (-7.4, 0, 7.4))):
        for u in us:
            p.rebite("Viga", escuro, na(u, 7.3, 0.25), 0.36)
    # os pilares em "H", rebitados em cima e embaixo; nas quinas eles ficam de lado
    h = [(-0.85, 0.75), (0.85, 0.75), (0.85, 0.42), (0.25, 0.3), (0.25, -0.2), (-0.25, -0.2), (-0.25, 0.3), (-0.85, 0.42)]
    def pilar(onde):
        p.prisma("Viga", escuro, h, 5.8, onde @ lp.place((0, 3.8, 0)), plano="XZ")
        for v in (1.5, 6.0):
            p.rebite("Friso", cobre, onde @ lp.place((0, v, 0.75)), 0.34)
    quina = lambda sx, sz: lp.place((sx * (W / 2 - 1.15), 0, sz * (D / 2 - 1.15)), (0, math.degrees(math.atan2(sx, sz)), 0))
    for onde in (F(-4.75), F(4.75), quina(1, 1), quina(-1, 1), R(0), L(0)):
        pilar(onde)
    # as janelas de oficina: a grade miúda, um vidro ou outro aceso e uma folha basculada
    def oficina(na, u, w, acesos, aberta=None, beira=0.0):
        p.janela(na, u, 3.85, quadro(w, 4.2, 0.35), ACO, VIDRO, ("Moldura", "Vidro"), larga=0.4, sai=0.45, chanfro=0.12, peitoril=beira, h=4.2,
                 grade=((-w / 6, 0, 0.22, 4.2), (w / 6, 0, 0.22, 4.2), (0, 0.75, w, 0.22)))
        for k in acesos:
            p.placa("Janela", LUZ, (w / 3 - 0.24, 2.7), 0.16, na(u + k * w / 3, 3.2), chanfro=0.03, fundo=0.05)
        if aberta is not None:
            p.caixa("Moldura", ACO, (w / 3 - 0.1, 1.3, 0.16), na(u + aberta * w / 3, 5.05, 0.75, (-38, 0, 0)))
    oficina(F, -9.2, 5.6, (-1, 0), 1, 7.1)
    oficina(F, 0, 6.2, (-1, 0, 1), None, 7.7)
    oficina(F, 9.2, 5.6, (1,), -1, 7.1)
    for na, s in ((R, 1), (L, -1)):
        oficina(na, -s * 6.0, 6.0, (0, s))
        oficina(na, s * 6.0, 6.0, (-s,))
    # o cano de cobre que sobe pela quina, com o registro
    x, z = 12.55, D / 2 + 0.55
    p.tubo("Friso", cobre, [(x, 0.0, z), (x, 2.2, z), (x + 0.1, 5.4, z), (x - 0.5, 6.1, z), (x - 0.9, 6.2, z - 1.2)], 0.36, 6)
    p.m.torus("Friso", cobre, 0.62, 0.17, (x, 2.7, z + 0.75), (90, 0, 0), segments=8, tube_segments=4)
    p.tubo("Friso", cobre, [(x, 2.7, z), (x, 2.7, z + 0.8)], 0.17, 4)

    # passo 2: a passarela, os toldos de cobre e as plantas nas latas de tinta
    za, zb = D / 2 - 0.2, D / 2 + 3.0
    p.caixa("P2_Passarela", escuro, (24.4, 0.5, zb - za), lp.place((0, 0.85, (za + zb) / 2)), bevel=0.12)
    for u in (-11.8, -7.9, -4.0, 0, 4.0, 7.9, 11.8):
        p.caixa("P2_Passarela", escuro, (0.3, 2.6, 0.3), lp.place((u, 2.3, zb - 0.25)))
    for y in (2.3, 3.6):
        p.caixa("P2_Passarela", escuro, (24.4, 0.34, 0.34), lp.place((0, y, zb - 0.25)), bevel=0.1)
        for s in (-1, 1):
            p.caixa("P2_Passarela", escuro, (0.34, 0.34, zb - za - 0.3), lp.place((s * 12.03, y, (za + zb) / 2 + 0.1)))
    curva = [(0.0, 1.5), (1.05, 1.28), (2.0, 0.65), (2.6, -0.3), (2.6, -0.75), (2.3, -0.75), (2.25, -0.2), (0.0, 1.1)]
    for u in (-9.2, 0, 9.2):  # três gomos de chapa curvada, um tico mais altos no meio
        for k in (-1, 0, 1):
            p.prisma("P2_Toldo", cobre, curva, 2.3, F(u + k * 2.36, 5.6, 0.0), plano="ZY")
    for u in (-6.9, 6.9):
        p.lathe("P2_Toldo", cobre, [(0.85, 1.1), (0.95, 1.2), (0.86, 1.4), (0.86, 2.3), (0.96, 2.5), (0.9, 2.6)], lp.place((u, 0, zb - 1.45)), 8)
        for dx, y, r in ((0, 3.5, 1.15), (0.75, 3.0, 0.85), (-0.75, 2.95, 0.8)):
            p.m.blob("P2_Folha", FOLHA, r, (u + dx, y, zb - 1.45 + 0.2 * dx), (15, 40, 0), subdivisions=1, lumps=0.05, seed=2)

    # passo 3: a casa das caldeiras, atrás, mais larga que a torre, com as escotilhas e os dutos; e as chaminés, que passam do telhado
    AW, AD, AZ = 32.6, 14.4, -19.0
    atras = desloca(chanfrado(AW, AD, 2.2), 0, AZ)
    p.torno("P3_Parede", corpo, atras, [(0, 0), (0, 7.5)])
    p.torno("P3_Friso", cobre, atras, [(-0.2, 6.9), (0.5, 6.9), (0.5, 7.98)])
    p.torno("P3_Friso", cobre, atras, [(0.25, 0), (0.25, 0.8), (-0.1, 1.0)])
    AR, AL, AT = (lado(q, AW, AD, AZ) for q in "DET")
    for na, us in ((AR, (-0.6,)), (AL, (0.6,)), (AT, (-6.0, 6.0))):
        for u in us:
            p.janela(na, u, 4.0, roda(1.6, 8), cobre, LUZ, ("P3_Friso", "P3_Janela"), larga=0.6, sai=0.5, chanfro=0.2)
    for x, k, topo in ((-10.6, 1.0, 9.8), (10.6, 0.85, 7.2)):
        p.lathe("Topo3_Chamine", cobre, [(1.9 * k, 8), (1.75 * k, 9.2), (1.35 * k, 9.5), (1.2 * k, 7 + topo), (1.7 * k, 7.3 + topo), (1.7 * k, 8.4 + topo), (1.1 * k, 8.4 + topo), (1.0 * k, 7.6 + topo)],
                lp.place((x, 0, -8.8)), 9)

    # o topo: chapa e mureta baixa de viga
    p.torno("Topo_Mureta", escuro, base, [(-0.8, 7.9), (-0.8, 8.25)])
    p.torno("Topo_Mureta", escuro, base, [(-0.7, 8.0), (0.45, 8.0), (0.45, 9.0), (0.7, 9.1), (0.7, 9.5), (-0.7, 9.5)], oco=True)
    # passo 4: a bigorna gigante em cima do lingote, com a ferradura da sorte pendurada e o martelo do lado
    for y, w, d in ((8.2, 13.0, 7.2), (10.0, 10.6, 5.6)):
        p.prisma("Topo4_Ferradura", cobre, [(-w / 2, 0), (w / 2, 0), (w / 2 - 0.7, 1.8), (-w / 2 + 0.7, 1.8)], d, lp.place((0, y, 2.6)), bevel=0.22)
    perfil = [(-3.6, 0), (3.6, 0), (3.5, 1.0), (2.1, 1.7), (1.8, 2.9), (2.6, 3.8), (6.2, 4.1), (6.2, 6.2), (-3.4, 6.2), (-5.2, 5.9), (-7.6, 4.9), (-7.4, 4.5), (-4.6, 4.0), (-2.6, 3.7), (-1.8, 2.9), (-2.1, 1.7), (-3.5, 1.0)]
    p.prisma("Topo4_Aco", ACO, perfil, 4.4, lp.place((0, 11.8, 2.6)), bevel=0.32, material=METAL)
    f = [(1.75 * math.cos(math.radians(a)), 1.9 * math.sin(math.radians(a))) for a in range(-55, 236, 29)]
    p.tubo("Topo4_Ferradura", cobre, [(x, 13.7 - y, 5.35) for x, y in f], [0.36] + [0.48] * (len(f) - 2) + [0.36], 5)
    p.tubo("Topo4_Ferradura", cobre, [(8.8, 8.2, 6.6), (6.6, 15.6, 5.2)], 0.4, 6)
    p.caixa("Topo4_Aco", ACO, (4.4, 2.1, 2.1), lp.place((6.45, 16.2, 5.1), (8, 0, 16)), bevel=0.35, material=METAL)
    return p.pronto()


# ------------------------------------------------------------------------------------------------------------------------------ 4. a onda de aço


def aco():
    p = Predio(4)
    corpo, claro, escuro = p.corpo, p.claro, p.escuro
    FUME = C("4A6F96")  # o vidro escuro da fita
    p.usa("P2_Sacada", "P2_Folha", "P2_GuardaSol", "P3_Parede", "P3_Friso", "P3_Vidro", "P3_Janela", "Topo_Mureta", "Topo3_Antena", "Topo4_Porta", "Topo4_Aro", "Topo4_Volante")
    W, D = 29.0, 25.0
    base = redondo(W, D, 4.8, 4)
    # três fitas que dão a volta: a barriga de aço, o vidro corrido e a aba clara, de beirada redonda
    def fitas(planta, parede, vidro, friso, alto=8.0):
        p.torno(parede, corpo, planta, [(-0.1, 0), (0.3, 0.35), (0.45, 1.2), (0.2, 2.1), (-0.5, 2.3)])
        p.torno(vidro, FUME, planta, [(-0.4, 2.2), (-0.4, 6.4)])
        p.torno(friso, claro, planta, [(-0.5, 6.2), (0.45, 6.25), (0.85, 6.65), (0.95, 7.3), (0.7, alto), (-0.5, alto)])
    fitas(base, "Parede", "Vidro", "Friso")
    F, R, L = (lado(q, W, D) for q in "FDE")
    def acesa(rot, na, u, w):
        p.placa(rot, LUZ, (w, 3.7), -0.24, na(u, 4.25), chanfro=0.04, fundo=-0.5)
    for u in (-7.4, -4.4, 1.5, 4.4):
        acesa("Janela", F, u, 2.5)
    for na, s in ((R, 1), (L, -1)):
        acesa("Janela", na, s * 1.7, 2.9)
        acesa("Janela", na, -s * 4.8, 2.7)
    # as aletas: finas e em pé, como as de um rádio antigo
    aleta = [(-0.17, -0.45), (0.17, -0.45), (0.12, 0.42), (-0.12, 0.42)]
    for na, us in ((F, (-8.9, -5.9, -2.95, 0, 2.95, 5.9, 8.9)), (R, (-7.3, -3.2, 0, 3.4, 7.3)), (L, (-7.3, -3.4, 0, 3.2, 7.3))):
        for u in us:
            p.prisma("Friso", claro, aleta, 4.3, na(u, 4.25), plano="XZ")
    for sx, sz in ((1, 1), (-1, 1)):
        x, z = sx * (W / 2 - 4.8), sz * (D / 2 - 4.8)
        for a in (30, 60):
            g = a if sx > 0 else -a
            p.prisma("Friso", claro, aleta, 4.3, lp.place((x, 4.25, z), (0, g, 0)) @ lp.place((0, 0, 4.8)), plano="XZ")

    # passo 2: a sacada que serpenteia, como a do prédio mais famoso de São Paulo
    def onda(o=0.0):
        n = 16
        frente = [(-13.2 - o + (26.4 + 2 * o) * k / n, D / 2 + 2.7 + o + 1.9 * math.sin(2 * math.pi * 1.5 * k / n + 0.5)) for k in range(n + 1)]
        return frente[::-1] + [(-11.0, D / 2 - 1.6), (11.0, D / 2 - 1.6)]
    p.torno("P2_Sacada", claro, onda, [(-0.6, 0.1), (0.0, 0.5), (0.0, 1.05), (-0.3, 1.3)])
    linha = onda(-0.35)[:17]
    for y, grosso in ((4.0, 0.2), (2.75, 0.13)):
        p.tubo("P2_Sacada", claro, [(x, y, z) for x, z in linha], grosso, 5 if y > 3 else 4)
    for x, z in linha[::2]:
        p.caixa("P2_Sacada", claro, (0.24, 2.9, 0.24), lp.place((x, 2.6, z)))
    for x, z, k in ((-9.8, 14.0, 1.15), (8.6, 14.6, 1.3)):
        p.lathe("P2_Sacada", claro, [(0.5 * k, 1.2), (0.95 * k, 1.7), (1.0 * k, 2.3), (0.7 * k, 2.8)], lp.place((x, 0, z)), 8)
        for a in range(6):  # as espadas-de-são-jorge
            g = math.radians(a * 60 + 15)
            p.poe("P2_Folha", FOLHA, lp.shape_lathe, lp.place((x + 0.3 * k * math.cos(g), 2.5, z + 0.3 * k * math.sin(g)), (22 * math.sin(g), 0, -22 * math.cos(g)), (1, 1, 0.45)),
                  profile=[(0.2 * k, 0), (0.36 * k, 1.1 * k), (0, 2.6 * k)], segments=4)

    # o guarda-sol e a cadeira de praia: nem todo mundo aqui trabalha
    p.lathe("P2_GuardaSol", C("D9664E"), [(2.75, 5.0), (2.7, 5.15), (1.5, 6.2), (0, 6.75)], lp.place((-1.2, 0, 15.2), (5, 0, -7)), 8)
    p.tubo("P2_Sacada", claro, [(-0.6, 1.0, 14.9), (-1.2, 6.6, 15.3)], 0.13, 4)
    p.caixa("P2_GuardaSol", C("D9664E"), (1.5, 0.2, 1.7), lp.place((1.9, 1.9, 14.8), (0, 0, 14)))
    p.caixa("P2_GuardaSol", C("D9664E"), (0.2, 2.1, 1.7), lp.place((1.0, 2.6, 14.8), (0, 0, 24)))

    # passo 3: o anexo, uma cápsula comprida atrás, e a antena parabólica no telhado
    AW, AD, AZ = 32.0, 14.0, -18.4
    atras = desloca(redondo(AW, AD, 4.4, 3), 0, AZ)
    fitas(atras, "P3_Parede", "P3_Vidro", "P3_Friso", 7.98)
    AR, AL, AT = (lado(q, AW, AD, AZ) for q in "DET")
    for na, us in ((AR, (0,)), (AL, (0,)), (AT, (-7, 0, 7))):
        for u in us:
            acesa("P3_Janela", na, u, 2.6 if na is not AT else 3.4)
            for s in (-1, 1):
                p.prisma("P3_Friso", claro, aleta, 4.3, na(u + s * (1.45 if na is not AT else 1.85), 4.25), plano="XZ")
    p.lathe("Topo3_Antena", claro, [(1.5, 8), (1.3, 8.7), (0.5, 9.0), (0.42, 13.4)], lp.place((10.6, 0, -4.8)), 8)
    prato = lp.place((10.6, 14.4, -4.0), (62, 0, 0))
    p.lathe("Topo3_Antena", claro, [(0.9, -0.5), (3.2, 0.5), (4.7, 1.95), (4.9, 2.05), (4.7, 2.2), (3.0, 0.9), (0, 0.2)], prato, 14)
    p.tubo("Topo3_Antena", claro, [tuple(prato @ Vector((0, 0.2, 0))), tuple(prato @ Vector((0, 3.6, 0)))], 0.16, 4)
    p.lathe("Topo3_Antena", claro, [(0.3, 3.3), (0.55, 3.7), (0.3, 4.2)], prato, 6)

    # o topo
    p.torno("Topo_Mureta", corpo, base, [(-0.6, 7.9), (-0.6, 8.25)])
    p.torno("Topo_Mureta", corpo, base, [(-0.5, 8.0), (0.25, 8.0), (0.35, 9.2), (0.1, 9.55), (-0.5, 9.4)], oco=True)
    # passo 4: a porta do cofre-forte, redonda, de pé no telhado
    p.torno("Topo4_Porta", escuro, desloca(redondo(8.4, 3.8, 1.0, 2), -1.6, 3.4), [(1.2, 8.2), (1.2, 8.8), (0.5, 10.6), (0, 11.4)])
    cofre = lp.place((-1.6, 16.2, 3.4), (90, 0, 0))
    p.lathe("Topo4_Aro", claro, [(5.2, -2.0), (6.1, -1.7), (6.4, -1.0), (6.4, 1.0), (6.0, 1.6), (5.0, 1.7), (4.7, 1.0)], cofre, 20, material=METAL)
    p.lathe("Topo4_Porta", escuro, [(4.75, 0.8), (4.75, 1.25), (4.4, 1.5), (3.3, 1.5), (3.1, 2.0), (0, 2.25)], cofre, 20)
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        p.lathe("Topo4_Aro", claro, [(0.42, 1.35), (0.42, 1.8), (0.2, 2.0)], cofre @ lp.place((3.9 * math.cos(a), 0, 3.9 * math.sin(a))), 6, material=METAL)
    p.m.add("Topo4_Volante", OURO, lp.shape_torus, cofre @ lp.place((0, 3.0, 0)), "", radius=2.0, tube=0.32, segments=14, tube_segments=5)
    for k in range(3):
        p.poe("Topo4_Volante", OURO, lp.shape_capsule, cofre @ lp.place((0, 3.0, 0), (0, 60 * k, 0)) @ lp.place((0, 0, 0), (0, 0, 90)), length=5.0, radius=0.26, segments=5, rings=2)
    p.lathe("Topo4_Volante", OURO, [(0.55, 2.1), (0.75, 3.1), (0.45, 3.6), (0, 3.7)], cofre, 8)
    for v in (-2.4, 2.4):
        p.lathe("Topo4_Porta", escuro, [(0.75, -1.0), (0.85, 0), (0.75, 1.0)], lp.place((4.9, 16.2 + v, 4.2)), 8)
    return p.pronto()


# --------------------------------------------------------------------------------------------------------------------------- 5. o palácio de ouro


def ouro():
    p = Predio(5)
    corpo, claro, escuro = p.corpo, p.claro, p.escuro
    VINHO = C("8C3040")
    p.usa("P2_Sacada", "P2_Toldo", "P2_Folha", "P3_Parede", "P3_Friso", "P3_Janela", "Topo_Mureta", "Topo3_Cupula", "Topo4_Barra", "Topo4_Barra2", "Topo4_Saco")
    W, D = 28.4, 24.6
    base = redondo(W, D, 3.4, 3)
    p.torno("Parede", corpo, base, [(0, 0), (0, 7.5)])
    p.torno("Base", escuro, base, [(0.4, 0), (0.4, 0.75), (0.12, 1.05), (-0.2, 1.05)])
    p.torno("Friso", claro, base, [(-0.2, 6.55), (0.25, 6.7), (0.3, 7.05), (0.75, 7.3), (0.95, 7.65), (0.95, 8.0)], material=METAL)
    F, R, L, T = (lado(q, W, D) for q in "FDET")
    # as colunas barrigudas, e em cima de cada uma, no lugar do capitel, uma moeda
    coluna = [(1.0, 0.95), (0.95, 1.5), (0.62, 1.75), (0.84, 3.2), (0.62, 5.2)]
    moeda = [(1.0, -0.2), (1.0, 0.28), (0.7, 0.46)]
    canto = lambda s: lp.place((s * (W / 2 - 3.4), 0, D / 2 - 3.4), (0, s * 45, 0)) @ lp.place((0, 0, 3.4))
    for onde in (canto(-1), F(-4.7), F(4.7), canto(1), R(0), L(0)):
        p.lathe("Friso", claro, coluna, onde @ lp.place((0, 0, 0.15)), 6, material=METAL)
        p.lathe("Friso", claro, moeda, onde @ lp.place((0, 6.05, 0.65), (90, 0, 0)), 8, material=METAL)
    # os arcos altos
    def arcada(na, u, v, w, h, passos=5):
        p.janela(na, u, v, arco(w, h, passos), CREME, LUZ, ("Moldura", "Janela"), larga=0.5, sai=0.55, chanfro=0.2,
                 grade=((0, -0.3, 0.26, h - 0.7),))
    for u, w, h in ((-8.6, 3.9, 4.7), (0, 5.2, 5.3), (8.6, 3.9, 4.7)):
        arcada(F, u, 1.0 + h / 2, w, h)
    for na, s in ((R, 1), (L, -1)):
        for u in (-5.6, 5.5):
            arcada(na, s * u, 3.4, 4.2, 4.7, 4)

    # passo 2: a sacada barriguda com balaústres e as capotas de pano vinho em cima dos arcos
    def barriga(o=0.0):
        a = [(-(9.4 + o) * math.cos(math.pi * k / 10), D / 2 + 0.4 + (4.0 + o) * math.sin(math.pi * k / 10) ** 0.8) for k in range(11)]
        return a[::-1] + [(-9.4 - o, D / 2 - 0.6), (9.4 + o, D / 2 - 0.6)]
    p.torno("P2_Sacada", CREME, barriga, [(-1.6, 0.05), (0.0, 0.5), (0.1, 1.05), (-0.1, 1.25)])
    p.torno("P2_Sacada", CREME, barriga, [(-0.75, 3.3), (0.05, 3.3), (0.05, 3.8), (-0.75, 3.8)], oco=True)
    for x, z in barriga(-0.35)[1:10]:
        p.lathe("P2_Sacada", CREME, [(0.28, 1.2), (0.48, 1.95), (0.2, 3.4)], lp.place((x, 0, z)), 5)
    for u, k, v in ((-8.6, 2.7, 5.0), (0, 3.4, 5.3), (8.6, 2.7, 5.0)):
        p.poe("P2_Toldo", VINHO, lp.shape_lathe, F(u, v, 0, (0, 0, 0), (1, 1, 0.92)), profile=[(k, -0.75), (k * 1.02, 0.0), (k * 0.78, 1.1), (0, 1.95)], segments=8)
    for x in (-7.0, 7.0):
        p.planta("P2_Folha", x, 1.2, D / 2 + 1.7, 1.15, CREME, rv="P2_Sacada")

    # passo 3: a ala de trás e as duas cúpulas
    AW, AD, AZ = 31.6, 13.8, -18.2
    atras = desloca(redondo(AW, AD, 3.2, 2), 0, AZ)
    p.torno("P3_Parede", corpo, atras, [(0, 0), (0, 7.5)])
    p.torno("P3_Friso", claro, atras, [(-0.2, 6.55), (0.35, 6.9), (0.7, 7.5), (0.7, 7.98)], material=METAL)
    AR, AL, AT = (lado(q, AW, AD, AZ) for q in "DET")
    for na, us in ((AR, (0,)), (AL, (0,)), (AT, (-6, 6))):
        for u in us:
            p.janela(na, u, 3.6, arco(3.6, 4.6, 4), claro, LUZ, ("P3_Friso", "P3_Janela"), larga=0.55, sai=0.5, chanfro=0.2, material=METAL)
    for s in (-1, 1):
        p.lathe("Topo3_Cupula", claro, [(2.4, 8.2), (2.4, 13.6), (3.0, 13.9), (2.9, 15.8), (1.9, 17.4), (0.4, 18.7), (0.7, 19.4), (0, 20.4)],
                lp.place((s * 10.7, 0, -3.4)), 9, material=METAL)

    # o topo: a balaustrada baixa, com uma bola em cada canto
    p.torno("Topo_Mureta", CREME, base, [(-1.0, 7.9), (-1.0, 8.25)])
    p.torno("Topo_Mureta", CREME, base, [(-0.75, 8.0), (0.3, 8.0), (0.3, 9.1), (0.6, 9.6), (-0.75, 9.6)], oco=True)
    for x, z in ((-13.1, 11.2), (13.1, 11.2), (-4.7, 12.2), (4.7, 12.2)):
        p.lathe("Topo_Mureta", CREME, [(0.45, 9.5), (1.0, 10.4), (0.9, 11.1), (0, 11.8)], lp.place((x, 0, z)), 7)
    # passo 4: a pilha de barras no palete, como no depósito, um pouco virada para a praça, e o saco que não coube
    barra, PALETE = [(-2.05, 0), (2.05, 0), (1.55, 2.3), (-1.55, 2.3)], C("A8794A")
    pilha = lp.place((-1.0, 10.9, 4.0), (0, 20, 0))
    for x in (-5.4, 0, 5.4):
        p.caixa("Topo4_Saco", PALETE, (1.1, 2.2, 10.6), pilha @ lp.place((x, -1.6, 0)))
    for z in (-3.9, 0, 3.9):
        p.caixa("Topo4_Saco", PALETE, (13.4, 0.45, 2.7), pilha @ lp.place((0, -0.25, z)))
    for lin, qtd in enumerate((3, 2, 1)):
        for q in range(qtd):
            um = (lin + q) % 2 == 0
            onde = pilha @ lp.place(((q - (qtd - 1) / 2) * 4.3, lin * 2.4, 0.35 * (-1) ** (q + lin)), (0, (3, -2, 4)[q] if lin else 0, 0))
            p.prisma("Topo4_Barra" if um else "Topo4_Barra2", claro if um else corpo, barra, 10.0, onde, bevel=0.32, material=METAL)
            if q == qtd - 1:
                p.placa("Topo4_Barra2" if um else "Topo4_Barra", corpo if um else claro, (1.7, 1.0), 0.14, onde @ lp.place((0, 1.12, 5.0)), chanfro=0.12, material=METAL)
    p.lathe("Topo4_Saco", PALETE, [(1.6, 0), (2.5, 0.9), (2.6, 2.2), (1.9, 3.8), (0.75, 4.7), (1.25, 5.7), (0.6, 5.5)], lp.place((9.0, 8.2, 5.9), (0, 0, -6)), 8)
    p.poe("Topo4_Barra", claro, lp.shape_torus, lp.place((8.5, 12.9, 5.6), (0, 0, -6)), METAL, radius=0.85, tube=0.24, segments=8, tube_segments=3)
    p.lathe("Topo4_Barra", claro, [(1.15, -0.2), (1.15, 0.2), (0.8, 0.36)], lp.place((9.2, 10.4, 8.15), (84, 0, 0)), 9, material=METAL)

    return p.pronto()


# ------------------------------------------------------------------------------------------------------------------------ 6. a estufa de esmeralda


def cacho(p, cores, x, z, y, pecas):
    """Um cacho de cristais: cores = [(rótulo, cor), ...]; pecas = [(dx, dz, raio, altura, tomba, para, qual cor), ...]."""
    for dx, dz, r, h, tomba, para, c in pecas:
        rot, cor = cores[c]
        p.cristal(rot, cor, x + dx, y, z + dz, r, h, tomba, para, torto=r * 0.12)


def esmeralda():
    p = Predio(6, vivo=26)
    corpo, claro, escuro = p.corpo, p.claro, p.escuro
    MEDIO, REDE, PALIDO = C("3FBF8A"), C("F2D9B0"), C("DDF3E6")
    p.usa("P2_Sacada", "P2_Rede", "P2_Folha", "P3_Parede", "P3_Claro", "P3_Janela", "Topo_Coroa", "Topo3_Cacho", "Topo4_Prisma", "Topo4_Prisma2", "Topo4_Rocha")
    W, D, CH = 27.6, 24.0, 4.6
    base = chanfrado(W, D, CH)
    p.torno("Parede", corpo, base, [(0, 0), (0, 7.5)])
    p.torno("Base", escuro, base, [(0.45, 0), (0.45, 0.7), (-0.1, 1.25)])
    p.torno("Claro", claro, base, [(-0.1, 6.75), (0.3, 6.95), (0.75, 7.4), (0.75, 7.8), (0.55, 8.0)])
    F, R, L = (lado(q, W, D) for q in "FDE")

    def quina(sx, sz):
        meio = lp.place((sx * (W - CH) / 2, 0, sz * (D - CH) / 2), (0, math.degrees(math.atan2(sx, sz)), 0))
        return lambda u=0.0, v=0.0, t=0.0, rot=(0, 0, 0), escala=None: meio @ lp.place((u, v, t), rot, escala)
    QD, QE = quina(1, 1), quina(-1, 1)

    # a janela lapidada: a moldura desce em rampa e o vidro tem a mesa e as facetas de uma esmeralda
    def lapidada(na, u, v, w, h, acesa, rots=("Claro", "Janela", "Menta")):
        k = min(w, h) * 0.3

        def forma(o=0.0):
            a, b = w / 2 + o, h / 2 + o
            return [(k - a, -b), (a - k, -b), (a, k - b), (a, b - k), (a - k, b), (k - a, b), (-a, b - k), (-a, k - b)]
        p.poe(rots[0], claro, shape_aro, na(u, v), fora=forma(0.75), dentro=forma(0.0), fundo=-0.2, frente=0.6, chanfro=0.42)
        p.placa(rots[1 if acesa else 2], LUZ if acesa else MEDIO, forma(0.04), 0.42, na(u, v), chanfro=0.75, fundo=-0.1)
    for u, acesa in ((-6.2, True), (0, True), (6.2, False)):
        lapidada(F, u, 3.95, 3.7, 4.5, acesa)
    lapidada(QD, 0, 3.95, 3.2, 4.5, True)
    lapidada(QE, 0, 3.95, 3.2, 4.5, False)
    for na, s in ((R, 1), (L, -1)):
        lapidada(na, -s * 3.6, 3.95, 3.7, 4.5, False)
        lapidada(na, s * 3.6, 3.95, 3.7, 4.5, True)
    # o friso de folhas: pontas que descem da beirada
    folha = [(-1.0, 0), (1.0, 0), (0, -1.5)]
    for na, us in ((F, (-8.0, -4.65, -1.55, 1.55, 4.65, 8.0)), (R, (-6.2, -1.2, 1.2, 6.2)), (L, (-6.2, -1.2, 1.2, 6.2)), (QD, (-2.2, 2.2)), (QE, (-2.2, 2.2))):
        for u in us:
            p.ponta("Claro", claro, folha, 0.45, na(u, 6.95), meio=(0, -0.45))
    # os cristais que brotam nas quinas da frente
    par = [("Claro", claro), ("Menta", MEDIO)]
    for s in (-1, 1):
        cacho(p, par, s * 9.3, 12.2, 0, [(0, 0, 0.95, 6.9, 5, s * 30, 0), (s * 1.0, 0.1, 0.62, 4.4, 14, s * 60, 1), (-s * 0.85, 0.35, 0.5, 3.0, 12, -s * 30, 1)])
        cacho(p, par, s * 13.9, 7.3, 0, [(0, 0, 0.8, 5.8, 6, s * 60, 1), (0.1, -1.1, 0.55, 3.6, 12, s * 110, 0)])

    # passo 2: a sacada em ponta com a rede armada entre dois cristais, e a folhagem que escorre
    def lapide(o=0.0):
        z0, z1, z2 = D / 2 - 0.5, D / 2 + 1.6 + o * 0.6, D / 2 + 4.4 + o
        return [(-9.6 - o, z0), (9.6 + o, z0), (9.6 + o, z1), (6.4 + o * 0.5, z2), (-6.4 - o * 0.5, z2), (-9.6 - o, z1)]
    p.torno("P2_Sacada", PALIDO, lapide, [(-2.2, 0.05), (0, 0.6), (0, 1.0), (-0.3, 1.25)])
    p.torno("P2_Sacada", PALIDO, lapide, [(-0.55, 2.8), (0.05, 2.8), (0.05, 3.25), (-0.55, 3.25)], oco=True)
    volta = lapide(-0.25)[2:]
    for (ax, az), (bx, bz) in zip(volta, volta[1:]):
        n = 5 if abs(ax - bx) > 6 else 2
        for i in range(n):
            t = (i + 0.5) / n
            p.lathe("P2_Sacada", PALIDO, [(0.16, 1.2), (0.42, 2.0), (0.16, 2.9)], lp.place((ax + (bx - ax) * t, 0, az + (bz - az) * t), (0, 45, 0)), 4)
    zr = D / 2 + 2.0
    for s in (-1, 1):
        p.cristal("P2_Sacada", PALIDO, s * 5.0, 1.0, zr, 0.55, 5.4, 3, s * 90)
    aneis = []
    for i in range(9):  # a rede: funda no meio e franzida nas pontas
        t = i / 4 - 1
        x, y, g = 4.9 * t, 3.5 + 1.9 * t * t, 0.12 + 1.2 * max(0.0, 1 - t * t) ** 0.6
        aneis.append([(x, y + 0.8 * g, zr + g), (x, y + 0.05, zr + g * 0.45), (x, y + 0.05, zr - g * 0.45), (x, y + 0.8 * g, zr - g), (x, y - 0.18, zr - g * 0.5), (x, y - 0.18, zr + g * 0.5)])
    p.poe("P2_Rede", REDE, shape_gomos, None, aneis=aneis)
    for x, z, r in ((-8.4, 14.0, 1.1), (-7.4, 15.1, 0.85), (8.3, 14.0, 1.15), (7.2, 15.3, 0.85), (-8.9, 13.7, 0.7)):
        p.m.blob("P2_Folha", C("6FA83C"), r, (x, 1.35 + r * 0.5, z), (0, 40 * x, 0), scale=(1, 0.8, 1), subdivisions=1, lumps=0.05, seed=2)

    # passo 3: a estufa de trás, e dois cachos que furam o telhado dos lados
    AW, AD, AZ = 31.2, 13.6, -17.8
    atras = desloca(chanfrado(AW, AD, 3.6), 0, AZ)
    p.torno("P3_Parede", corpo, atras, [(0, 0), (0, 7.5)])
    p.torno("P3_Claro", claro, atras, [(-0.1, 6.75), (0.65, 7.35), (0.65, 7.8), (0.45, 7.98)])
    for q, us in (("D", (0,)), ("E", (0,)), ("T", (-6, 6))):
        for u in us:
            lapidada(lado(q, AW, AD, AZ), u, 3.9, 3.8, 4.5, True, ("P3_Claro", "P3_Janela", None))
    for s in (-1, 1):
        cacho(p, [("P3_Claro", claro)], s * 13.4, -12.8, 0, [(0, 0, 0.9, 6.6, 7, s * 50, 0), (s * 1.0, 0.5, 0.6, 4.0, 15, s * 60, 0)])
        cacho(p, [("Topo3_Cacho", MEDIO)], s * 10.4, 5.4, 8.1, [(0, 0, 1.6, 10.6, 4, s * 60, 0), (s * 1.5, -1.6, 1.1, 6.6, 14, s * 110, 0), (-s * 0.2, 1.9, 0.95, 4.8, 13, s * 10, 0)])

    # o topo: uma coroa de lascas
    p.torno("Topo_Coroa", claro, base, [(-1.0, 7.9), (-1.0, 8.25)])
    p.torno("Topo_Coroa", claro, base, [(-0.7, 8.0), (0.4, 8.0), (0.4, 8.9), (-0.15, 9.3), (-0.7, 8.9)], oco=True)
    for na, us in ((F, (-9.2, -4.6, 0, 4.6, 9.2)), (R, (-7.4, 0, 7.4)), (L, (-7.4, 0, 7.4))):
        for u in us:
            p.lathe("Topo_Coroa", claro, [(0.62, 8.8), (0.8, 9.6), (0, 11.2)], na(u, 0, -0.15, (0, 45, 0)), 4)
    # passo 4: o cacho gigante de prismas, brotando da rocha
    p.m.blob("Topo4_Rocha", escuro, 5.6, (0, 8.0, 1.6), (0, 20, 0), scale=(1.35, 0.42, 1.0), subdivisions=2, lumps=0.09, seed=11, floor=8.1)
    cacho(p, [("Topo4_Prisma", claro), ("Topo4_Prisma2", MEDIO)], 0, 1.6, 8.2,
          [(0, -0.4, 2.35, 14.5, 2, 90, 0), (3.6, 0.2, 1.75, 10.4, 11, 75, 1), (-3.7, 0.4, 1.85, 11.4, 10, -80, 1), (1.6, 3.0, 1.35, 7.4, 15, 25, 0), (-2.0, 3.0, 1.2, 6.2, 17, -35, 0),
           (6.2, 1.3, 1.1, 6.4, 24, 75, 0), (-6.4, 1.2, 1.15, 6.8, 23, -75, 0), (0.2, 4.4, 0.8, 4.0, 26, 5, 1)])
    return p.pronto()


# ----------------------------------------------------------------------------------------------------------------------------- 7. o teatro de rubi


def rubi():
    p = Predio(7, vivo=16)
    corpo, claro, escuro = p.corpo, p.claro, p.escuro
    VIVO = C("D8405E")
    p.usa("P2_Sacada", "P2_Ouro", "P2_Pano", "P3_Parede", "P3_Claro", "P3_Janela", "Topo_Renda", "Topo3_Torre", "Topo3_Ponta", "Topo4_Coracao", "Topo4_Raio", "Topo4_Ouro")
    W, D = 26.8, 23.4
    base = chanfrado(W, D, 4.0)
    p.torno("Parede", corpo, base, [(0, 0), (0, 7.5)])
    p.torno("Escuro", escuro, base, [(0.4, 0), (0.4, 0.6), (0.1, 0.95), (-0.2, 0.95)])
    p.torno("Claro", claro, base, [(-0.1, 6.9), (0.55, 7.15), (0.8, 7.5), (0.8, 7.75), (0.5, 8.0)])
    F, R, L = (lado(q, W, D) for q in "FDE")

    # a janela que salta: um corpo de três faces com bico embaixo e telhadinho, como uma pedra cravada na parede
    def cravada(na, u, larga=4.6, rots=("Claro", "Janela", "Escuro")):
        a, b, sai = larga / 2, larga / 2 - 0.95, 1.75
        onde = na(u)

        def aba(o, y):
            return [(-a - o, y, -0.2), (-b - o * 0.6, y, sai + o), (b + o * 0.6, y, sai + o), (a + o, y, -0.2)]
        p.poe(rots[0], claro, shape_gomos, onde, aneis=[[(0, 0.75, 0.1)], aba(0, 2.0), aba(0, 5.95)])
        p.poe(rots[2], escuro if rots[2] == "Escuro" else claro, shape_gomos, onde, aneis=[aba(0.3, 5.75), aba(0.3, 6.0), [(0, 7.5, 0.0)]])
        p.poe(rots[0], claro, shape_gomos, onde, aneis=[aba(0.2, 4.5), aba(0.2, 4.8)])  # a travessa, que corre as três faces
        p.placa(rots[1], LUZ, (2 * b - 0.5, 3.2), 0.12, onde @ lp.place((0, 3.95, sai)), chanfro=0.16, fundo=-0.05)
        g = math.degrees(math.atan2(sai + 0.2, a - b))
        for s in (-1, 1):
            p.prisma(rots[1], LUZ, ret(1.55, 3.2), 0.2, onde @ lp.place((s * (a + b) / 2, 3.95, (sai - 0.2) / 2), (0, s * g, 0)))
    def quina(s):
        meio = lp.place((s * (W / 2 - 2), 0, D / 2 - 2), (0, s * 45, 0))
        return lambda u=0.0, v=0.0, t=0.0: meio @ lp.place((u, v, t))
    for u in (-7.5, -2.5, 2.5, 7.5):
        cravada(F, u, 4.3)
    for na in (R, L):
        for u in (-4.4, 4.4):
            cravada(na, u)
    for s in (-1, 1):
        cravada(quina(s), 0, 4.3)
    # os losangos entre as janelas e o bico de renda da beirada
    los = [(0, -1.5), (0.7, 0), (0, 1.5), (-0.7, 0)]
    meia = [(1.05 * math.cos(math.pi * k / 5), -1.05 * math.sin(math.pi * k / 5)) for k in range(6)]
    for na, us, n in ((F, (-5.0, 0, 5.0), 9), (R, (0,), 7), (L, (0,), 7), (quina(1), (), 2), (quina(-1), (), 2)):
        for u in us:
            p.ponta("Claro", claro, los, 0.5, na(u, 4.0))
        for i in range(n):
            p.ponta("Claro", claro, meia, 0.4, na(2.1 * (i - (n - 1) / 2), 7.0), meio=(0, -0.3))

    # passo 2: o balcão de camarote, de frente ondulada, com o gradil de ouro e o pano franzido
    def camarote(o=0.0):
        n = 16
        frente = [(-10.0 - o + (20.0 + 2 * o) * k / n, D / 2 + 3.1 + o + 0.75 * abs(math.sin(math.pi * 4 * k / n))) for k in range(n + 1)]
        return frente[::-1] + [(-9.4 - o, D / 2 - 0.3), (9.4 + o, D / 2 - 0.3)]
    p.torno("P2_Sacada", escuro, camarote, [(-1.6, 0.05), (-0.1, 0.55), (0.05, 0.75), (0.05, 1.15), (-0.2, 1.35)])
    linha = camarote(-0.3)[:17]
    p.tubo("P2_Ouro", OURO, [(9.65, 3.3, D / 2)] + [(x, 3.3, z) for x, z in linha] + [(-9.65, 3.3, D / 2)], 0.24, 4)
    for i, (x, z) in enumerate(linha[::2]):
        p.lathe("P2_Ouro", OURO, [(0.16, 1.3), (0.4, 2.1), (0.16, 3.3)] if i % 2 else [(0.3, 1.3), (0.3, 3.5), (0.55, 3.9), (0, 4.6)], lp.place((x, 0, z)), 5)
    pano = [(-2.4, 0.1), (2.4, 0.1), (2.2, -0.4), (1.3, -1.05), (0, -1.3), (-1.3, -1.05), (-2.2, -0.4)]
    for u in (-7.5, -2.5, 2.5, 7.5):
        p.placa("P2_Pano", CREME, pano, 0.45, lp.place((u, 1.5, D / 2 + 3.72)), chanfro=0.16, fundo=0.0)

    # passo 3: os bastidores, atrás, e as duas torrinhas de ponta no telhado
    AW, AD, AZ = 29.8, 13.4, -17.6
    atras = desloca(chanfrado(AW, AD, 3.0), 0, AZ)
    p.torno("P3_Parede", corpo, atras, [(0, 0), (0, 7.5)])
    p.torno("P3_Claro", claro, atras, [(-0.1, 6.9), (0.6, 7.2), (0.7, 7.7), (0.4, 7.98)])
    for q, us in (("D", (0,)), ("E", (0,)), ("T", (-5.6, 5.6))):
        for u in us:
            cravada(lado(q, AW, AD, AZ), u, 4.6, ("P3_Claro", "P3_Janela", "P3_Claro"))
    for s in (-1, 1):
        p.lathe("Topo3_Torre", claro, [(2.1, 8.1), (1.9, 8.8), (1.9, 12.2), (2.5, 12.7), (2.5, 13.2)], lp.place((s * 9.9, 0, 5.2), (0, 22.5, 0)), 8)
        p.lathe("Topo3_Ponta", VIVO, [(2.4, 13.1), (2.4, 13.5), (1.7, 15.0), (0.4, 17.8), (0, 19.2)], lp.place((s * 9.9, 0, 5.2), (0, 22.5, 0)), 8)

    # o topo: a mureta de renda, de meias-luas
    p.torno("Topo_Renda", claro, base, [(-1.0, 7.9), (-1.0, 8.25)])
    p.torno("Topo_Renda", claro, base, [(-0.7, 8.0), (0.4, 8.0), (0.4, 9.0), (-0.7, 9.0)], oco=True)
    lua = [(1.8, 0), (1.3, 1.25), (0, 1.9), (-1.3, 1.25), (-1.8, 0)]
    for na, us in ((F, (-7.5, -2.5, 2.5, 7.5)), (R, (-5.0, 0, 5.0)), (L, (-5.0, 0, 5.0)), (quina(1), (0,)), (quina(-1), (0,))):
        for u in us:
            p.placa("Topo_Renda", claro, lua, 0.4, na(u, 8.9), chanfro=0.3, fundo=-0.7)

    # passo 4: o coração de rubi, lapidado dos dois lados, no engaste de ouro, com os raios atrás
    def coracao(k):
        meio = [(0, 2.6), (1.5, 4.1), (3.4, 4.5), (5.1, 3.6), (5.9, 1.8), (5.5, -0.4), (3.8, -3.0), (1.7, -5.2), (0, -6.6)]
        volta = meio + [(-x, y) for x, y in meio[-2:0:-1]]
        return [(x * k, y * k + (1 - k) * -0.3) for x, y in volta]
    alto = lp.place((0, 16.4, 3.4))
    p.poe("Topo4_Coracao", VIVO, shape_gomos, alto, aneis=[[(x, y, t) for x, y in coracao(k)] for k, t in ((0.5, -2.7), (0.8, -1.7), (1.0, -0.35), (1.0, 0.35), (0.8, 1.7), (0.5, 2.7))])
    p.placa("Topo4_Raio", claro, coracao(0.44), 2.86, alto, chanfro=0.12, fundo=2.5)
    for a, h, r in ((-78, 6.6, 0.95), (-52, 8.6, 1.15), (-27, 9.6, 1.2), (0, 9.2, 1.1), (27, 9.6, 1.2), (52, 8.6, 1.15), (78, 6.6, 0.95)):
        g = math.radians(a)
        p.poe("Topo4_Raio", claro, shape_cristal, lp.place((2.4 * math.sin(g), 15.0 + 2.4 * math.cos(g), 1.6), (0, 0, -a)), r=r * 1.12, h=h, ponta=0.4, quina=0.0)
    p.lathe("Topo4_Ouro", OURO, [(4.6, 8.2), (4.6, 8.9), (3.4, 9.3), (3.4, 9.9), (2.0, 10.3), (1.2, 11.2), (1.5, 11.9)], lp.place((0, 0, 3.4)), 12, material=METAL)
    for s in (-1, 1):
        p.tubo("Topo4_Ouro", OURO, [(s * 0.6, 10.6, 3.4), (s * 3.0, 11.4, 3.4), (s * 4.9, 13.3, 3.4), (s * 5.9, 15.2, 3.4)], [0.62, 0.56, 0.48, 0.36], 5, material=METAL)
    return p.pronto()


# --------------------------------------------------------------------------------------------------------------------------- 8. a coroa de diamante


def diamante():
    p = Predio(8, vivo=14)
    corpo, claro, escuro = p.corpo, p.claro, p.escuro
    GELO = C("D3F2FB")
    p.usa("P2_Sacada", "P2_Ouro", "P3_Parede", "P3_Claro", "P3_Janela", "Topo_Tiara", "Topo3_Torre", "Topo4_Gema", "Topo4_Azul", "Topo4_Branco", "Topo4_Mascara", "Topo4_Ouro")
    W, D, CH = 26.0, 22.6, 3.9
    base = chanfrado(W, D, CH)
    p.torno("Parede", corpo, base, [(0, 0), (0, 7.5)])
    p.torno("Escuro", escuro, base, [(0.45, 0), (0.45, 0.6), (-0.1, 1.15)])
    p.torno("Claro", claro, base, [(-0.1, 6.95), (0.4, 7.15), (0.9, 7.6), (0.9, 7.85), (0.65, 8.0)])
    F, R, L = (lado(q, W, D) for q in "FDE")

    # a janela tem o desenho do próprio diamante: a mesa em cima, a coroa que abre e o bico embaixo
    def gema(na, u, v, k, rots=("Claro", "Janela")):
        def forma(o=0.0):
            a, b = 2.35 * k + o * 1.25, 1.35 * k + o * 0.75
            return [(0, -2.75 * k - o * 1.35), (a, 1.05 * k), (b, 2.35 * k + o), (-b, 2.35 * k + o), (-a, 1.05 * k)]
        p.poe(rots[0], claro, shape_aro, na(u, v), fora=forma(0.52), dentro=forma(0.0), fundo=-0.2, frente=0.62, chanfro=0.3)
        p.ponta(rots[1], LUZ, forma(0.03), 0.5, na(u, v), meio=(0, 0.5 * k))
        for s in (-1, 1):  # as arestas da coroa e do pavilhão, por cima do vidro
            p.tubo_em(rots[0], claro, na(u, v), [(s * 2.3 * k, 1.05 * k, 0.12), (s * 0.75 * k, 1.05 * k, 0.42), (0, -2.7 * k, 0.12)], 0.11)
    for u in (-6.5, 0, 6.5):
        gema(F, u, 4.15, 1.0)
    for na in (R, L):
        for u in (-4.3, 4.3):
            gema(na, u, 4.15, 1.0)
    # a parede em pontas de diamante, como a Casa dos Bicos de Lisboa
    los = [(0, -1.2), (1.05, 0), (0, 1.2), (-1.05, 0)]
    for na, us in ((F, (-3.25, 3.25)), (R, (0,)), (L, (0,))):
        for u in us:
            for du, v, k in ((-1.1, 2.0, 1.0), (1.1, 2.0, 1.0), (0, 3.25, 1.0), (0, 0.95, 0.75), (0, 5.75, 0.8)):
                p.ponta("Claro", claro, [(a * k, b * k) for a, b in los], 0.85 * k, na(u + du, v + 0.3))
    # as quinas cortadas viram colunas de gelo
    for sx in (-1, 1):
        x, z = sx * (W - CH) / 2, (D - CH) / 2
        cacho(p, [("Claro", claro), ("Claro", claro)], x, z, 0, [(-0.2 * sx, -0.2, 1.45, 7.3, 2, sx * 45, 0), (-1.75 * sx, 1.5, 0.75, 4.6, 10, sx * 10, 1), (1.6 * sx, -1.6, 0.8, 5.0, 10, sx * 80, 1)])

    # passo 2: a sacada de cristal, em ponta como a proa de um navio, com corrimão de ouro
    def proa(o=0.0):
        z0, z1, z2 = D / 2 - 0.5, D / 2 + 2.3 + o * 0.8, D / 2 + 5.0 + o
        return [(-10.4 - o, z0), (10.4 + o, z0), (10.4 + o, z1), (5.2 + o * 0.4, z2 - 0.9), (0, z2), (-5.2 - o * 0.4, z2 - 0.9), (-10.4 - o, z1)]
    p.torno("P2_Sacada", claro, proa, [(-2.6, 0.05), (0, 0.6), (0, 1.15), (-0.2, 1.3)])
    volta = proa(-0.2)[2:]
    for (ax, az), (bx, bz) in zip(volta, volta[1:]):
        n, longe = 2, math.hypot(bx - ax, bz - az)
        g = math.degrees(math.atan2(-(bz - az), bx - ax)) + 180
        for i in range(n):  # cada painel do parapeito é uma pedra lapidada
            t = (i + 0.5) / n
            w = longe / n - 0.35
            p.placa("P2_Sacada", claro, [(-w / 2, 0), (w / 2, 0), (w / 2, 1.3), (w / 2 - 0.45, 1.75), (0.45 - w / 2, 1.75), (-w / 2, 1.3)], 0.22,
                    lp.place((ax + (bx - ax) * t, 1.2, az + (bz - az) * t), (0, g, 0)), chanfro=0.22, fundo=-0.18)
    p.torno("P2_Ouro", OURO, proa, [(-0.5, 2.95), (0.12, 2.95), (0.12, 3.3), (-0.5, 3.3)], oco=True, material=METAL)
    for x, z in volta:
        p.lathe("P2_Ouro", OURO, [(0.3, 1.2), (0.3, 3.4), (0.62, 3.9), (0, 4.8)], lp.place((x, 0, z)), 6, material=METAL)


    # passo 3: o palácio de gelo atrás
    AW, AD, AZ = 29.2, 13.2, -17.4
    atras = desloca(chanfrado(AW, AD, 3.4), 0, AZ)
    p.torno("P3_Parede", corpo, atras, [(0, 0), (0, 7.5)])
    p.torno("P3_Claro", claro, atras, [(-0.1, 6.95), (0.75, 7.5), (0.75, 7.85), (0.5, 7.98)])
    for q, us in (("D", (0,)), ("E", (0,)), ("T", (-5.6, 5.6))):
        for u in us:
            gema(lado(q, AW, AD, AZ), u, 4.1, 1.0, ("P3_Claro", "P3_Janela"))
    for s in (-1, 1):
        cacho(p, [("Topo3_Torre", GELO)], s * 11.5, 2.2, 8.1, [(0, 0, 1.75, 13.0, 3, s * 80, 0), (s * 0.3, -2.4, 1.2, 9.0, 9, s * 120, 0), (s * 0.2, 2.3, 1.05, 6.6, 10, s * 40, 0)])

    # o topo: a tiara
    p.torno("Topo_Tiara", claro, base, [(-1.0, 7.9), (-1.0, 8.25)])
    p.torno("Topo_Tiara", claro, base, [(-0.6, 8.0), (0.5, 8.0), (0.5, 8.8), (0, 9.2), (-0.6, 8.8)], oco=True)
    for na, us in ((F, (-8.4, -4.2, 0, 4.2, 8.4)), (R, (-6.6, 0, 6.6)), (L, (-6.6, 0, 6.6))):
        for i, u in enumerate(us):
            k = 1.35 if i % 2 == 0 else 1.0
            p.ponta("Topo_Tiara", claro, [(-0.95 * k, 0.6), (0, 0), (0.95 * k, 0.6), (0, 2.3 * k)], 0.5, na(u, 8.7, 0.05), meio=(0, 0.75))
            p.ponta("Topo_Tiara", claro, [(-0.95 * k, 0.6), (0, 0), (0.95 * k, 0.6), (0, 2.3 * k)], 0.5, na(u, 8.7, 0.0, (0, 180, 0)), meio=(0, 0.75))

    # passo 4: o maior prêmio do jogo: o diamante gigante de máscara, no engaste de ouro
    premio(p, GELO)
    return p.pronto()


def premio(p, GELO):
    claro, cx, y0, cz = p.claro, 0.0, 11.4, 2.4
    alto = lp.place((cx, y0, cz), (7, 0, 0), 1.14)  # ele olha um pouco para baixo, para a praça

    # a pedra é um brilhante de verdade: a ponta, as oito facetas do pavilhão, a cinta alta (é nela que vai a cara), a coroa e a mesa
    R = 8.0

    def roda_de(n, r, y, giro=0.0):
        return [Vector((r * math.sin(math.radians(360 * k / n + giro)), y, r * math.cos(math.radians(360 * k / n + giro)))) for k in range(n)]
    ponta, pav, baixo, cinta = Vector((0, 0, 0)), roda_de(8, R * 0.62, 4.6), roda_de(16, R, 7.2), roda_de(16, R, 9.9)
    coroa, mesa = roda_de(8, R * 0.82, 12.3, 22.5), roda_de(8, R * 0.56, 14.2)
    pedra, brancas, azuis = [mesa[::-1]], [mesa], []
    for j in range(8):
        i, a, b, c = (j + 1) % 8, 2 * j, 2 * j + 1, (2 * j + 2) % 16
        grandes = [(pav[j], baixo[b], pav[i]), (ponta, pav[j], pav[i])]
        altas = [(mesa[j], coroa[j - 1], coroa[j]), (coroa[j], cinta[a], cinta[b]), (coroa[j], cinta[b], cinta[c])]
        pedra += grandes + altas + [(pav[j], baixo[a - 1], baixo[a]), (pav[j], baixo[a], baixo[b]), (coroa[j], cinta[c], coroa[i]), (coroa[j], mesa[i], mesa[j]),
                                    (baixo[a], baixo[b], cinta[b], cinta[a]), (baixo[b], baixo[c], cinta[c], cinta[b])]
        brancas += [grandes[1], altas[0], altas[1] if j % 2 else altas[2]]
        azuis += [grandes[0]]
    p.poe("Topo4_Gema", C("BCE8F7"), shape_facetas, alto, faces=pedra)
    # e as facetas claras e azuis são placas finas por cima dela, com a pedra aparecendo em volta
    for rot, cor, lista in (("Topo4_Branco", claro, brancas), ("Topo4_Azul", C("7CC6E2"), azuis)):
        for f in lista:
            n = (f[1] - f[0]).cross(f[2] - f[0]).normalized()
            m = sum(f, Vector()) / len(f)
            n = n if n.dot(m - Vector((0, 8, 0))) > 0 else -n
            menor = [m + (q - m) * 0.86 for q in f]
            p.poe(rot, cor, shape_gomos, alto, aneis=[[tuple(q - n * 0.2) for q in menor], [tuple(q + n * 0.1) for q in menor]])

    # a máscara: uma faixa que abraça a cinta, com as duas abas em volta dos olhos e o nó atrás
    def faixa(a0, a1, n, alt, meio, r, grosso=0.42):
        aneis = []
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
            h, y = alt(a), meio(a)
            aneis.append([((r + d) * s, y + v * h, (r + d) * c) for d, v in ((-0.5, -0.5), (grosso * 0.7, -0.5), (grosso, -0.34), (grosso, 0.34), (grosso * 0.7, 0.5), (-0.5, 0.5))])
        p.poe("Topo4_Mascara", PRETO, shape_gomos, alto, aneis=aneis)
    def larga(a):
        k = abs(a)
        return 1.5 + 2.5 * math.exp(-((k - 24) / 17.0) ** 2) if k < 60 else 1.5
    faixa(-180, 180, 32, larga, lambda a: 8.75 - 0.35 * math.exp(-((abs(a) - 26) / 16.0) ** 2), R * 0.99)
    for s in (-1, 1):
        m = alto @ lp.place((0, 8.5, 0), (0, s * 22.5, 0)) @ lp.place((0, 0, R * 0.99 + 0.36))
        def disco(rot, cor, r, sx, sy, x, y, z, sai, n=16):
            p.placa(rot, cor, [(r * sx * math.cos(2 * math.pi * k / n), r * sy * math.sin(2 * math.pi * k / n)) for k in range(n)], sai, m @ lp.place((x, y, z), (0, 0, -s * 8)), chanfro=min(0.2, r * 0.3), fundo=-0.35)
        disco("Topo4_Branco", claro, 1.0, 1.42, 1.3, 0, 0, 0, 0.3)
        disco("Topo4_Mascara", PRETO, 1.0, 0.7, 0.86, 0.36, -0.08, 0.3, 0.14, 14)
        disco("Topo4_Branco", claro, 0.27, 1.0, 1.0, 0.1, 0.32, 0.44, 0.1, 8)
    # o nó e as duas pontas do lenço, que voam para o lado
    for a, b, c in (((1.4, 8.9, -8.2), (4.2, 10.0, -10.0), (6.8, 9.4, -10.6)), ((1.2, 8.4, -8.2), (3.6, 7.8, -10.2), (5.8, 6.2, -10.8))):
        p.poe("Topo4_Mascara", PRETO, shape_gomos, alto, aneis=[[(q[0], q[1] + h, q[2] + d) for h, d in ((-g, -0.2), (g, -0.2), (g, 0.2), (-g, 0.2))] for q, g in ((a, 0.4), (b, 0.95), (c, 0.75))])
    # o sorriso de canto, no pavilhão
    p.poe("Topo4_Mascara", PRETO, lp.shape_sweep, alto, points=[(-1.9, 5.8, 6.2), (-1.1, 5.35, 6.1), (0.0, 5.15, 6.05), (1.1, 5.3, 6.1), (2.0, 5.8, 6.1), (2.7, 6.5, 6.25)], radius=[0.14, 0.24, 0.3, 0.3, 0.25, 0.14], segments=6)
    # o engaste: a base em degraus e as garras
    p.lathe("Topo4_Ouro", OURO, [(6.2, 8.2), (6.2, 9.1), (5.0, 9.4), (4.8, 10.2), (2.6, 11.0), (2.3, 12.2), (3.1, 13.2), (2.6, 13.3)], lp.place((cx, 0, cz)), 14, material=METAL)
    for g in (58, 122, 238, 302):
        g = math.radians(g)
        s, c = math.sin(g), math.cos(g)
        p.poe("Topo4_Ouro", OURO, lp.shape_tube, alto, METAL, points=[(r * s, y, r * c) for r, y in ((2.8, 0.9), (4.6, 2.6), (6.7, 4.8), (8.25, 6.6), (8.3, 7.5))], radius=[0.5, 0.52, 0.46, 0.4, 0.34], segments=6, cap_rings=1)
    # os brilhos em volta: estrelas de quatro pontas
    for x, y, z, k in ((8.8, 13.6, 3.0, 1.5), (-9.2, 11.8, 4.0, 1.1), (-6.4, 16.2, 1.0, 0.9)):
        est = [(k * (1.0 if i % 2 == 0 else 0.3) * math.sin(math.pi * i / 4), k * (1.45 if i % 4 == 0 else 1.0 if i % 2 == 0 else 0.3) * math.cos(math.pi * i / 4)) for i in range(8)]
        for giro in (0, 180):
            p.ponta("Topo4_Branco", claro, est, 0.34 * k, alto @ lp.place((x, y, z), (0, giro, 0)))


FAZ = [madeira, pedra, ferro, aco, ouro, esmeralda, rubi, diamante]


def build():
    return [f() for f in FAZ]


if __name__ == "__main__":
    lp.run(build)
