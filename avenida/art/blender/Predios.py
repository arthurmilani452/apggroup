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
  Predio8   Diamante    a coroa: parede em pontas de diamante, janela losango e o diamante gigante de máscara

O começo do nome da peça diz quando ela aparece (o servidor apaga as que ainda não chegaram):
  sem nada           assim que o minério chega
  P2_ P3_ P4_        daquele passo em diante, e fica quando os outros andares chegam
  Topo_              a laje e a mureta: só no andar que é o último agora
  Topo2_ .. Topo4_   o enfeite do telhado: só no último, daquele passo em diante

Rodar: python3 avenida/art/blender/build_all.py Predios"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix  # noqa: E402

VIEW = (0.62, 0.3, 1.3)
ALT = 8.0  # a altura de um andar
TETO = {2: 4600, 8: 4600}  # triângulos do que vai para o Roblox; os outros: 4.000
DESENHO = 7000  # e de como é desenhado, antes de saírem as faces escondidas
METAL = "Metal"


def C(h):
    return lp.rgb(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# corpo, claro e escuro: os Tone do LevelBook
TOM = {1: ("BA7E48", "E2B074", "7A4C2A"), 2: ("8E94A0", "C8CDD6", "626876"), 3: ("565B69", "C77B45", "3A3E4A"), 4: ("9DB4CC", "EEF3F8", "6C86A2"),
       5: ("F2B233", "FFD978", "BE8018"), 6: ("1E9A66", "8FE0B8", "126846"), 7: ("B9233F", "F58A9C", "7C142A"), 8: ("9FDDF2", "FFFFFF", "60AACC")}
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

    def janela(self, na, u, v, forma, moldura, vidro, rot="Janela", larga=0.42, sai=0.5, chanfro=0.14, grade=(), peitoril=0.0, h=0.0, fundo=0.0):
        """Uma janela com volume: a moldura salta `sai` da parede e o vidro fica lá no fundo (a `fundo` da parede). grade: as barras (u, v, largura, altura)."""
        rm, rv = (rot, rot) if isinstance(rot, str) else rot
        self.poe(rm, moldura, shape_aro, na(u, v), fora=forma(larga), dentro=forma(0.0), fundo=-0.25, frente=sai, chanfro=chanfro)
        self.prisma(rv, vidro, forma(0.03), 0.3, na(u, v, fundo - 0.05))
        for gu, gv, gw, gh in grade:
            self.caixa(rm, moldura, (gw, gh, 0.3), na(u + gu, v + gv, fundo + 0.1))
        if peitoril:
            self.placa(rm, moldura, (peitoril, 0.46), sai + 0.4, na(u, v - h / 2 - larga * 0.6), chanfro=0.16)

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
    p.lathe("P2_Chapa", CHAPA, [(1.15, 0), (1.15, 1.45), (1.32, 1.6), (1.15, 1.75), (1.18, 3.15), (1.0, 3.15), (0.95, 2.8), (0, 2.8)], lp.place((15.7, 0, 13.4)), 12)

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
    AZUL, PAU = C("3C78BE"), C("9A6A40")
    p.usa("P2_Sacada", "P2_Pedra", "P2_Quina", "P2_Janela", "P2_Vidro", "P2_Folha", "P2_Vaso", "Topo_Ameia", "Topo3_Caixa", "Topo3_Pe", "Topo3_Pedrona")
    W, D = 30.0, 25.9
    base = desloca(redondo(W, D, 1.6, 3), 0, -0.05)
    # os dois andares numa parede só; a frente é lisa embaixo, onde a casa encosta, e o alto abre numa beirada de pedra
    p.torno("Pedra", corpo, base, [(0, 0), (0, 13.6), (0.0, 16.0)])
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
        for i, (u, v, w, h) in enumerate(((-5.4, 1.9, 2.9, 1.7), (2.2, 5.4, 2.6, 1.5), (7.0, 1.6, 2.6, 1.7), (-3.4, 8.3, 2.8, 1.6))):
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
        cx, cz = s * 13.65, 13.3
        laje = desloca(redondo(6.2, 6.4, 2.6, 2), cx, cz)
        p.torno("P2_Sacada", claro, laje, [(-1.9, 6.7), (-0.5, 7.7), (0, 7.9), (0, 8.5), (-0.2, 8.7)])
        p.torno("P2_Sacada", claro, laje, [(-0.75, 10.55), (0.0, 10.55), (0.0, 11.1), (-0.75, 11.1)], oco=True)
        for x, z in laje(-0.4):
            if (z > 13.4 or abs(x) > 15.5) and z > 11:
                p.lathe("P2_Sacada", claro, [(0.3, 8.6), (0.5, 9.2), (0.42, 9.7), (0.22, 10.65)], lp.place((x, 0, z)), 5)
        p.planta("P2_Folha", s * 14.4, 8.65, 14.4, 1.3, rv="P2_Vaso")
    atras = desloca(redondo(33.0, 15.0, 2.2, 2), 0, -19.5)
    p.torno("P2_Pedra", corpo, atras, [(0, 0), (0, 14.7), (-0.2, 15.2)])
    p.torno("P2_Quina", claro, atras, [(-0.3, 15.0), (0.35, 15.2), (0.35, 15.8), (0.1, 16.0)])
    AR, AL, AT = (lado(q, 33.0, 15.0, -19.5) for q in "DET")
    for na, us in ((AR, (-3.0,)), (AL, (3.0,)), (AT, (0.4,))):
        for i, u in enumerate(us):
            p.janela(na, u, 11.6, jan, claro, NOITE if i else LUZ, ("P2_Quina", "P2_Vidro" if i else "P2_Janela"), larga=0.55, sai=0.5, chanfro=0.18)
        for u, v, w, h in ((-4.6, 4.6, 3.0, 1.7), (3.6, 7.4, 3.2, 1.8)):
            p.placa("P2_Quina", claro, (w, h), 0.26, na(u, v), chanfro=0.24)

    # o topo: o piso e a mureta de forte, com ameias redondas
    p.torno("Topo_Ameia", corpo, base, [(-1.0, 15.9), (-1.0, 16.25)])
    p.torno("Topo_Ameia", corpo, base, [(-0.9, 16.0), (0.75, 16.0), (0.75, 17.2), (-0.9, 17.2)], oco=True)
    ameia = [(-1.5, 0), (1.5, 0), (1.5, 1.25), (0.9, 1.9), (-0.9, 1.9), (-1.5, 1.25)]
    for na, us in ((F, (-13.6, -8.2, -2.75, 2.75, 8.2, 13.6)), (R, (-10.6, -3.6, 3.6, 11.0)), (L, (-11.0, -3.6, 3.6, 10.6))):
        for u in us:
            p.placa("Topo_Ameia", corpo, ameia, 0.85, na(u, 17.1), fundo=-0.95, chanfro=0.22)
    # passo 3: a caixa d'água azul, no cavalete, e a pedrona que ninguém sabe como subiu
    p.lathe("Topo3_Caixa", AZUL, [(3.0, 0), (3.3, 1.8), (3.55, 1.9), (3.75, 3.7), (4.1, 3.8), (4.1, 4.3), (3.2, 5.0), (1.0, 5.4), (1.0, 5.8), (0, 5.8)], lp.place((-7.4, 19.4, 4.0)), 12)
    for a in range(4):
        x, z = 2.2 * math.cos(a * 1.571 + 0.785), 2.2 * math.sin(a * 1.571 + 0.785)
        p.caixa("Topo3_Pe", PAU, (0.8, 3.2, 0.8), lp.place((-7.4 + x, 17.8, 4.0 + z)))
    p.caixa("Topo3_Pe", PAU, (6.4, 0.5, 6.4), lp.place((-7.4, 19.2, 4.0), (0, 10, 0)))
    p.m.blob("Topo3_Pedrona", corpo, 4.4, (6.6, 18.4, 3.0), (20, 30, 14), scale=(1.2, 0.98, 0.95), subdivisions=2, lumps=0.09, seed=5, floor=16.2)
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
    p.torno("Parede", corpo, base, [(0, 0), (0, 8)])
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
    p.torno("P3_Parede", corpo, atras, [(0, 0), (0, 8)])
    p.torno("P3_Friso", cobre, atras, [(-0.2, 6.9), (0.5, 6.9), (0.5, 8.0)])
    p.torno("P3_Friso", cobre, atras, [(0.25, 0), (0.25, 0.8), (-0.1, 1.0)])
    AR, AL, AT = (lado(q, AW, AD, AZ) for q in "DET")
    for na, us in ((AR, (-0.6,)), (AL, (0.6,)), (AT, (-6.0, 6.0))):
        for u in us:
            p.janela(na, u, 4.0, roda(1.6, 8), cobre, LUZ, ("P3_Friso", "P3_Janela"), larga=0.6, sai=0.5, chanfro=0.2)
    for x, k, topo in ((-9.4, 1.0, 9.6), (9.8, 0.85, 6.8)):
        p.lathe("Topo3_Chamine", cobre, [(1.9 * k, 8), (1.75 * k, 9.2), (1.35 * k, 9.5), (1.2 * k, 7 + topo), (1.7 * k, 7.3 + topo), (1.7 * k, 8.4 + topo), (1.1 * k, 8.4 + topo), (1.0 * k, 7.6 + topo)],
                lp.place((x, 0, -18.6)), 9)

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


FAZ = [madeira, pedra, ferro]


def build():
    return [f() for f in FAZ]


if __name__ == "__main__":
    lp.run(build)
