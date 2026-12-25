"""As lojinhas por dentro: a BRINQUEDOS (PULA-PULA), um quarto de brinquedo gigante. Três modelos, todos com a Pivot no piso, no meio da parede da
frente (o quadro, o pincel e a régua são os da SalaPadaria.py):

  SalaBrinquedos   os blocos de madeira com letra e forma em relevo empilhados nas paredes, e o céu com nuvens gordas por cima; o arco-íris de
                   encaixar atrás do balcão; o urso gigante sentado no trem (o móvel TremBrinquedo); os nichos redondos com brinquedo dentro; o piso
                   de quebra-cabeça com a amarelinha da porta até o balcão; o trilho redondo perto do teto; os lápis e a régua no vão da porta.
  MesaoBrinquedos  o balcão em forma de castelo, com a caixa-surpresa mascarada de um lado e o soldadinho de mãos ao alto do outro.
  VivoBrinquedos   o trem pagador (rótulo Trem), que dá a volta na sala com os sacos de dinheiro.

Rodar: python3 avenida/art/blender/build_all.py SalaBrinquedos"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from CasaDentroA import NEON, Kit, ccw, lump, oval, rect, soft  # noqa: E402
from SalaPadaria import BALCAO_D, DRAWN, FRENTE, MESAO, SALA, VIVO, H, X, Z0, Z1, canto_vivo, faixa, parede, roda, volta  # noqa: E402

rgb = lp.rgb
CEU, NUVEM = rgb(182, 228, 252), rgb(248, 252, 255)
FAIA, FAIA2 = rgb(238, 200, 148), rgb(206, 158, 104)  # a madeira clara dos blocos e a do trilho
VERMELHO, AMARELO, AZUL, VERDE = rgb(226, 74, 66), rgb(250, 198, 62), rgb(76, 142, 220), rgb(96, 182, 108)
GRAMA, GRAMA2 = rgb(112, 178, 126), rgb(156, 212, 148)
URSO, MEL, TINTA, CINZA = rgb(190, 126, 76), rgb(246, 214, 166), rgb(40, 38, 52), rgb(178, 182, 198)
CASTELO, SOL = rgb(255, 240, 214), rgb(242, 178, 70)


# ---------------------------------------------------------------------------- ajudantes

def encolhe(pts, d):
    """O contorno (anti-horário) d para dentro."""
    n, out = len(pts), []
    for i in range(n):
        a, b, c = (lp.Vector(pts[(i + j) % n]) for j in (-1, 0, 1))
        e0, e1 = (b - a).normalized(), (c - b).normalized()
        v = lp.Vector((-(e0.y + e1.y), e0.x + e1.x))
        v = v.normalized() if v.length > 1e-6 else lp.Vector((-e0.y, e0.x))
        out.append(tuple(b + v * (d / max(0.45, v.dot(lp.Vector((-e0.y, e0.x)))))))
    return out


def relevo(k, label, color, contorno, z0, z1, b=0.08, mat=""):
    """Uma forma em relevo, de z0 a z1, com a beira chanfrada e sem o fundo."""
    c = ccw(contorno)
    f, n = encolhe(c, b), len(c)
    k.faces(label, color, [[(x, y, z1) for x, y in f]] + [[(*c[i], z0), (*c[(i + 1) % n], z0), (*f[(i + 1) % n], z1), (*f[i], z1)] for i in range(n)], mat)


def estrela(r, r2=0.45, n=5):
    return [((r if i % 2 == 0 else r * r2) * math.cos(math.radians(90 + 180 * i / n)), (r if i % 2 == 0 else r * r2) * math.sin(math.radians(90 + 180 * i / n)))
            for i in range(2 * n)]


# cada letra ou forma num quadro de -1 a 1: o contorno e os furos (que levam a cor do miolo)
FORMAS = {
    "A": ([(-0.95, -1), (-0.42, -1), (-0.28, -0.52), (0.28, -0.52), (0.42, -1), (0.95, -1), (0.3, 1), (-0.3, 1)], [[(-0.17, -0.12), (0.17, -0.12), (0, 0.5)]]),
    "B": ([(-0.8, -1), (0.3, -1), (0.76, -0.78), (0.82, -0.36), (0.5, 0.04), (0.72, 0.36), (0.66, 0.78), (0.24, 1), (-0.8, 1)],
          [[(-0.3, -0.6), (0.2, -0.6), (0.3, -0.4), (0.2, -0.2), (-0.3, -0.2)], [(-0.3, 0.24), (0.12, 0.24), (0.2, 0.42), (0.12, 0.6), (-0.3, 0.6)]]),
    "C": ([(0.92, -0.62), (0.45, -0.95), (-0.12, -1), (-0.68, -0.72), (-0.95, -0.2), (-0.95, 0.24), (-0.66, 0.74), (-0.1, 1), (0.46, 0.95), (0.92, 0.62), (0.56, 0.24),
           (0.2, 0.48), (-0.12, 0.44), (-0.4, 0.16), (-0.4, -0.16), (-0.12, -0.44), (0.2, -0.48), (0.56, -0.24)], []),
    "1": ([(-0.6, -1), (0.6, -1), (0.6, -0.6), (0.24, -0.6), (0.24, 1), (-0.16, 1), (-0.6, 0.62), (-0.42, 0.28), (-0.24, 0.42), (-0.24, -0.6), (-0.6, -0.6)], []),
    "estrela": (estrela(1.12, 0.48), []),
    "coracao": ([(0, -1), (0.62, -0.42), (1.0, 0.12), (0.98, 0.58), (0.62, 0.88), (0.24, 0.82), (0, 0.5), (-0.24, 0.82), (-0.62, 0.88), (-0.98, 0.58), (-1.0, 0.12),
                 (-0.62, -0.42)], []),
    "bola": (oval(0.95, 0.95, 12), []),
    "lua": ([(0.42, -0.95), (-0.12, -1.0), (-0.68, -0.74), (-0.98, -0.2), (-0.96, 0.3), (-0.64, 0.78), (-0.1, 1.0), (0.42, 0.95), (0.02, 0.6), (-0.22, 0.12),
             (-0.18, -0.34), (0.06, -0.7)], []),
    "triangulo": (soft([(-1.05, -0.85), (1.05, -0.85), (0, 0.98)], 0.26, 2), []),
}
BLOCO = (Z1 - Z0) / 6  # o lado de um bloco: seis de ponta a ponta da parede


def bloco(k, forma, cor, nome, lado=BLOCO):
    """Um bloco de montar gigante encostado na parede, com o meio em (0, 0): a madeira, a moldura pintada e a forma em relevo."""
    h = lado / 2 - 0.05
    lump(k, "Faia", FAIA, -h, h, -h, h, 0.0, 0.55, 0.2)
    q = lambda r, z: [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)]  # noqa: E731
    f0, f1, f2 = q(h - 0.28, 0.55), q(h - 0.5, 0.7), q(h - 0.74, 0.55)
    k.faces(nome, cor, [[p[i], p[(i + 1) % 4], r[(i + 1) % 4], r[i]] for p, r in ((f0, f1), (f1, f2)) for i in range(4)])
    k.decal("Nuvem", NUVEM, rect(2 * h - 1.44, 2 * h - 1.44), z=0.575)
    pts, furos = FORMAS[forma]
    e = lado * 0.25
    relevo(k, nome, cor, [(x * e, y * e) for x, y in pts], 0.55, 0.8, 0.1)
    for furo in furos:
        k.decal("Nuvem", NUVEM, [(x * e, y * e) for x, y in furo], z=0.825)


def nuvem(k, bolas, seg=11):
    """Nuvem gorda encostada numa superfície: meias bolas (x, y, raio, altura) que saem para +z."""
    for x, y, r, h in bolas:
        roda(k.at((x, y, 0), (90, 0, 0)), "Nuvem", NUVEM, [(r, 0.0), (r * 0.8, h * 0.66), (0.0, h)], seg)


# ---------------------------------------------------------------------------- a sala

CORES = {"v": (VERMELHO, "Vermelho"), "a": (AZUL, "Azul"), "m": (AMARELO, "Amarelo"), "d": (VERDE, "Verde")}


def paredes(k):
    dir_, esq, fundo = parede(k, "dir"), parede(k, "esq"), parede(k, "fundo")
    curva = [(10.6, 0.08), (11.2, 0.22), (11.6, 0.46), (11.86, 0.78), (H - 0.04, 1.25)]  # a parede vira teto sem quina: é tudo céu
    for w, a, b, y in ((dir_, -Z1, -Z0, 0.0), (esq, Z0, Z1, 0.0), (fundo, -X, X, 0.0), (parede(k, "frente"), -X, X, 10.0)):
        faixa(w, "Ceu", CEU, a, b, [(y, 0.04)] + ([(9.4, 0.04)] if y < 9 else []) + curva)
    y1, y2 = BLOCO / 2, BLOCO * 1.5
    for w, s, linha in ((esq, 1, (("A", "v"), ("estrela", "m"), ("B", "a"), ("coracao", "v"), ("C", "d"), ("bola", "a"))),
                        (dir_, -1, (("lua", "a"), ("1", "v"), ("triangulo", "d"), ("coracao", "m"), None, ("A", "a")))):  # no vão fica a torre de argolas
        for i, um in enumerate(linha):
            if um:
                bloco(w.at((s * (Z0 + BLOCO * (i + 0.5)), y1, 0)), um[0], *CORES[um[1]])
    for i, (forma, c) in enumerate((("C", "v"), ("lua", "m"), ("B", "d"))):  # no fundo, entre os dois móveis
        bloco(fundo.at(((i - 1) * BLOCO, y1, 0)), forma, *CORES[c])
    # os de cima, meio tortos: alguém empilhou com pressa
    bloco(esq.at((Z0 + BLOCO * 0.56, y2 - 0.02, 0), (0, 0, -4)), "lua", *CORES["m"], lado=BLOCO * 0.92)
    bloco(dir_.at((-Z0 - BLOCO * 5.42, y2 - 0.02, 0), (0, 0, 4)), "estrela", *CORES["v"], lado=BLOCO * 0.92)
    # as nuvens gordas e a pipa
    for w, x, y, e in ((esq, 21.4, 9.5, 1.0), (dir_, -4.4, 9.4, 0.95), (fundo, 10.6, 9.6, 1.0), (fundo, -7.4, 9.9, 0.85)):
        nuvem(w.at((x, y, 0.04), (0, 0, 0), e), ((-1.5, -0.15, 1.1, 0.42), (0, 0.25, 1.5, 0.55), (1.6, -0.1, 1.2, 0.45)))
    p = dir_.at((-9.4, 8.7, 0.12), (0, 0, 24))
    for cor, nome, pts in ((VERMELHO, "Vermelho", [(0, 1.5), (-1.0, 0.35), (0, 0.35)]), (AMARELO, "Amarelo", [(0, 1.5), (0, 0.35), (1.0, 0.35)]),
                           (AZUL, "Azul", [(-1.0, 0.35), (0, -1.5), (0, 0.35)]), (VERDE, "Verde", [(0, 0.35), (0, -1.5), (1.0, 0.35)])):
        p.faces(nome, cor, [[(x, y, 0.22 if x == 0 else 0.0) for x, y in ccw(pts)]])
    rabo = [(0, -1.5), (0.35, -2.1), (0.1, -2.75), (0.55, -3.35)]
    p.wire("Faia", FAIA, [(x, y, 0.1) for x, y in rabo], 0.04, seg=3)
    for x, y in rabo[1:]:
        p.faces("Vermelho", VERMELHO, [[(x - 0.34, y - 0.2, 0.16), (x, y, 0.2), (x - 0.34, y + 0.2, 0.16)], [(x + 0.34, y - 0.2, 0.16), (x + 0.34, y + 0.2, 0.16), (x, y, 0.2)]])


def arco_iris(k):
    """O arco-íris de madeira de encaixar, em pé em cima dos blocos do fundo."""
    f, n = parede(k, "fundo").at((0, BLOCO, 0)), 12
    for r, cor, nome in ((4.5, VERMELHO, "Vermelho"), (3.62, AMARELO, "Amarelo"), (2.74, VERDE, "Verde"), (1.86, AZUL, "Azul")):
        fora, f1, f0, dentro = ([(q * math.cos(math.pi * i / n), q * math.sin(math.pi * i / n)) for i in range(n + 1)] for q in (r, r - 0.18, r - 0.66, r - 0.84))
        tiras = [(fora, 0.56, f1, 0.8), (f1, 0.8, f0, 0.8), (f0, 0.8, dentro, 0.56)]
        tiras += [(fora, 0.0, fora, 0.56)] if r == 4.5 else [(dentro, 0.56, dentro, 0.0)] if r == 1.86 else []  # os lados que aparecem
        f.faces(nome, cor, [[(*a[i], za), (*a[i + 1], za), (*b[i + 1], zb), (*b[i], zb)] for a, za, b, zb in tiras for i in range(n)])


def nicho(k, cor, nome, r=1.75):
    """Prateleira redonda: o aro gordo e o fundo branco."""
    q = k.at((0, 0, 0), (90, 0, 0))
    roda(q, nome, cor, [(r, 0.0), (r, 0.68), (r - 0.22, 0.86), (r - 0.4, 0.1)], 15)
    roda(q, "Nuvem", NUVEM, [(r - 0.38, 0.1), (0.0, 0.1)], 15)


def brinquedos_da_parede(k):
    esq, dir_ = parede(k, "esq"), parede(k, "dir")
    y = 6.75
    # o robô
    q = esq.at((9.6, y, 0))
    nicho(q, AZUL, "Azul")
    lump(q, "Vermelho", VERMELHO, -0.62, 0.62, -1.3, -0.12, 0.1, 0.72, 0.1)
    lump(q, "Amarelo", AMARELO, -0.54, 0.54, -0.04, 0.82, 0.1, 0.68, 0.1)
    for s in (-1, 1):
        q.decal("Tinta", TINTA, oval(0.14, 0.17, 7, s * 0.22, 0.46), z=0.7)
        lump(q, "Amarelo", AMARELO, *sorted((s * 0.66, s * 0.96)), -1.0, -0.2, 0.1, 0.5, 0.06)
    q.decal("Tinta", TINTA, rect(0.5, 0.09, 0, 0.18), z=0.7)
    q.decal("Amarelo", AMARELO, estrela(0.32), z=0.745)
    q.wire("Tinta", TINTA, [(0, 0.8, 0.4), (0, 1.16, 0.4)], 0.05, seg=3)
    q.ball("Vermelho", VERMELHO, 0.13, pos=(0, 1.22, 0.4), seg=6, rings=3)
    # a bola de gomos
    q = esq.at((14.6, y, 0))
    nicho(q, VERMELHO, "Vermelho")
    c = q.at((0, -0.14, 0.12), (90, 0, 24))
    roda(c, "Amarelo", AMARELO, [(1.14, 0.0), (1.0, 0.34), (0.62, 0.62), (0.2, 0.74)], 10, outra=("Azul", AZUL))
    roda(c, "Nuvem", NUVEM, [(0.24, 0.73), (0.0, 0.77)], 7)
    # o foguete
    q = dir_.at((-14.2, y, 0))
    nicho(q, AMARELO, "Amarelo")
    c = q.at((0, -0.05, 0.3), (0, 0, -14))
    roda(c, "Nuvem", NUVEM, [(0.36, -0.95), (0.55, -0.3), (0.46, 0.42)], 6, sz=0.9, **FRENTE)
    roda(c, "Vermelho", VERMELHO, [(0.48, 0.4), (0.26, 0.98), (0.0, 1.25)], 6, sz=0.9, **FRENTE)
    c.at((0, 0, 0.5)).decal("Azul", AZUL, oval(0.24, 0.24, 9), z=0.03)
    for s in (-1, 1):
        relevo(c, "Vermelho", VERMELHO, [(s * 0.4, -0.35), (s * 0.9, -1.1), (s * 0.34, -0.92)], 0.0, 0.24, 0.05)
    # o patinho
    q = dir_.at((-19.2, y, 0))
    nicho(q, VERDE, "Verde")
    c = q.at((0.1, -1.14, 0.3))
    roda(c, "Amarelo", AMARELO, [(0.5, 0.0), (0.92, 0.36), (0.86, 0.74), (0.0, 1.0)], 7, sz=0.55, **FRENTE)
    roda(c.at((-0.42, 1.38, 0.05)), "Amarelo", AMARELO, [(0.0, -0.56), (0.44, -0.3), (0.52, 0.06), (0.34, 0.4), (0.0, 0.52)], 7, sz=0.8, **FRENTE)
    for x in (-0.62, -0.22):
        c.decal("Tinta", TINTA, oval(0.09, 0.12, 6, x, 1.48), z=0.49)
    c.faces("Vermelho", VERMELHO, [[(-0.7, 1.2, 0.4), (-0.42, 1.08, 0.74), (-0.42, 1.32, 0.5)], [(-0.42, 1.08, 0.74), (-0.14, 1.2, 0.4), (-0.42, 1.32, 0.5)]])


def ceu(k):
    """O teto de céu: o sol no meio do trilho e três nuvens gordas em volta dele."""
    y = H - 0.04
    k.faces("Ceu", CEU, [[(-X, y, Z0), (X, y, Z0), (X, y, Z1), (-X, y, Z1)]])
    t = k.at((0, y, 0), (90, 0, 0))  # x para o lado, y local = z da sala, +z local para baixo
    for x, z, s in ((-6.4, 11.6, 1.0), (6.2, 16.6, 1.0), (-3.2, 21.0, 0.8)):
        nuvem(t.at((x, z, 0), (0, 0, 0), s), ((-1.9, -0.3, 1.3, 0.8), (-0.4, 0.45, 1.75, 1.15), (1.5, -0.1, 1.5, 0.95), (0.1, -0.85, 1.25, 0.85)))
    q = t.at((0, TRILHO[2], 0))
    roda(q.at((0, 0, 0), (90, 0, 0)), "Sol", SOL, [(1.7, 0.0), (1.6, 0.5), (0.9, 0.85), (0.0, 0.95)], 12, mat=NEON)
    for i in range(10):
        relevo(q.at((0, 0, 0), (0, 0, 36 * i)), "Amarelo", AMARELO, [(1.95, -0.42), (2.9 if i % 2 else 3.3, 0.0), (1.95, 0.42)], 0.0, 0.34, 0.1)


# ---------------------------------------------------------------------------- o trilho

TRILHO = (0.0, 9.55, 13.8)  # o meio do trilho e a altura da face de cima
RAIO, MEIO_T = 11.6, 0.95


def trilho(k):
    """O trilho redondo de madeira, pendurado no teto por oito hastes. De baixo é que se vê: as ripas são os dormentes."""
    q, n = k.at(TRILHO), 32
    a, b, e = RAIO - MEIO_T, RAIO + MEIO_T, 0.3
    roda(q, "Trilho", FAIA2, [(a, -e), (b, -e)], n)
    roda(q, "Trilho", VERMELHO, [(b, -e), (b, 0.0)], n)
    roda(q, "Trilho", VERMELHO, [(a, 0.0), (a, -e)], n)
    roda(q, "Trilho", FAIA2, [(b, 0.0), (a, 0.0)], n)
    for i in range(n):
        q.at((0, 0, 0), (0, 360 * (i + 0.5) / n, 0)).faces("Trilho", FAIA, [[(a + 0.16, -e - 0.03, -0.24), (b - 0.16, -e - 0.03, -0.24), (b - 0.16, -e - 0.03, 0.24),
                                                                            (a + 0.16, -e - 0.03, 0.24)]])
    for i in range(8):
        q.at((0, 0, 0), (0, 22.5 + 45 * i, 0)).wire("Trilho", NUVEM, [(b - 0.05, -e, 0), (b - 0.05, H - TRILHO[1], 0)], 0.1, seg=4)


# ---------------------------------------------------------------------------- o urso

def urso(k):
    """O urso gigante, sentado no trem de brinquedo do canto, acenando para quem entra."""
    q = k.at((12.9, 0, 25.9), (0, 201, 0))

    def gomo(rx, ry, n, cy=0.0):
        g = [math.radians(-90 + 180 * i / n) for i in range(n + 1)]
        return [(rx * math.cos(a) if 0 < i < n else 0.0, cy + ry * math.sin(a)) for i, a in enumerate(g)]

    roda(q, "Urso", URSO, gomo(1.95, 2.1, 6, 4.3), 8, sz=0.72, **FRENTE)
    roda(q.at((0, 4.05, 1.12), (84, 0, 0)), "Mel", MEL, [(1.3, 0.0), (1.05, 0.26), (0.0, 0.4)], 12)
    c = q.at((0, 7.55, 0.2), (4, 0, 3))
    roda(c, "Urso", URSO, gomo(1.95, 1.65, 6), 9, sz=0.86, **FRENTE)
    roda(c.at((0, -0.42, 1.36), (92, 0, 0)), "Mel", MEL, [(0.86, 0.0), (0.76, 0.34), (0.42, 0.56), (0.0, 0.6)], 10)
    roda(c.at((0, -0.12, 1.86), (84, 0, 0)), "Tinta", TINTA, [(0.32, 0.0), (0.22, 0.17), (0.0, 0.2)], 7, sx=1.15)
    b = c.at((0, -0.42, 1.98), (8, 0, 0))  # a boca costurada
    b.decal("Tinta", TINTA, [(-0.045, -0.3), (0.045, -0.3), (0.045, 0.1), (-0.045, 0.1)], z=0.0)
    b.faces("Tinta", TINTA, [[(-0.38, -0.42, -0.14), (0.0, -0.4, 0.0), (0.0, -0.29, 0.01), (-0.42, -0.3, -0.14)], [(0.0, -0.4, 0.0), (0.38, -0.42, -0.14), (0.42, -0.3, -0.14),
                                                                                                             (0.0, -0.29, 0.01)]])
    for s in (-1, 1):
        roda(c.at((s * 0.74, 0.3, 1.36), (78, s * 14, 0)), "Tinta", TINTA, [(0.23, 0.0), (0.18, 0.16), (0.0, 0.2)], 8)
        c.at((s * 0.74 - 0.07, 0.4, 1.62)).decal("Nuvem", NUVEM, oval(0.07, 0.07, 5))
        e = c.at((s * 1.42, 1.22, 0.1), (86, 0, 0))
        roda(e, "Urso", URSO, [(0.72, -0.3), (0.76, 0.06), (0.52, 0.24)], 9)
        roda(e, "Mel", MEL, [(0.54, 0.23), (0.0, 0.12)], 9)
        # as pernas, com a sola para a frente
        p = q.at((s * 1.25, 2.95, 0.15), (82, s * 24, 0))
        roda(p, "Urso", URSO, [(0.7, -0.4), (0.95, 0.15), (0.92, 0.7), (0.74, 0.9)], 9)
        roda(p, "Mel", MEL, [(0.75, 0.9), (0.0, 0.96)], 9)
    q.tube("Urso", URSO, [(-1.45, 5.4, 0.15), (-2.15, 4.35, 0.5), (-1.75, 3.65, 0.85)], [0.62, 0.6, 0.5], seg=6, caps=2)
    q.tube("Urso", URSO, [(1.45, 5.4, 0.15), (2.6, 5.7, 0.55), (3.1, 6.9, 0.8)], [0.62, 0.6, 0.56], seg=6, caps=2)
    roda(q.at((3.14, 7.0, 1.32), (90, 0, 0)), "Mel", MEL, [(0.36, 0.0), (0.0, 0.08)], 7)
    # a gravata-borboleta
    g = q.at((0, 5.92, 1.42), (-10, 0, 0))
    for s in (-1, 1):
        relevo(g, "Vermelho", VERMELHO, [(0.0, -0.18), (s * 0.95, -0.5), (s * 1.05, 0.0), (s * 0.95, 0.5), (0.0, 0.18)], -0.2, 0.22, 0.12)
    lump(g, "Amarelo", AMARELO, -0.24, 0.24, -0.26, 0.26, -0.1, 0.34, 0.08)


def argolas(k):
    """A torre de argolas gigante, no vão entre os blocos da parede da direita."""
    q, y, h = k.at((-15.6, 0, Z0 + BLOCO * 4.5)), 0.0, 0.8
    for r, cor, nome in ((1.3, AZUL, "Azul"), (1.14, VERDE, "Verde"), (0.98, AMARELO, "Amarelo"), (0.82, VERMELHO, "Vermelho")):
        roda(q, nome, cor, [(r * 0.84, y), (r, y + h * 0.3), (r, y + h * 0.7), (r * 0.82, y + h), (r * 0.5, y + h)], 8, a0=-115, a1=115)
        y += h
    roda(q, "Faia", FAIA, [(0.28, y), (0.28, y + 0.3), (0.44, y + 0.55), (0.3, y + 0.9), (0.0, y + 1.0)], 8)


# ---------------------------------------------------------------------------- o piso e a frente

NX, NZ = 7, 5
LX, LZ = 2 * X / NX, (Z1 - 0.2) / NZ
NUMEROS = {  # a amarelinha: cada número num quadro de -1 a 1, em traços (quadriláteros)
    "1": [[(-0.14, -0.8), (0.22, -0.8), (0.22, 0.8), (-0.1, 0.8)], [(-0.5, 0.42), (-0.4, 0.16), (-0.12, 0.42), (-0.1, 0.8)]],
    "2": [[(-0.6, -0.8), (0.6, -0.8), (0.6, -0.46), (-0.6, -0.46)], [(-0.6, -0.46), (-0.12, -0.46), (0.62, 0.3), (0.26, 0.36)], [(0.26, 0.36), (0.62, 0.3), (0.5, 0.72), (0.16, 0.48)],
          [(0.16, 0.48), (0.5, 0.72), (0.0, 0.84), (-0.02, 0.5)], [(-0.02, 0.5), (0.0, 0.84), (-0.6, 0.6), (-0.4, 0.3)]],
    "3": [[(-0.55, 0.46), (0.02, 0.46), (0.6, 0.8), (-0.55, 0.8)], [(0.02, 0.46), (-0.2, 0.14), (0.14, 0.2), (0.6, 0.8)], [(-0.2, 0.14), (0.24, -0.1), (0.6, 0.02), (0.14, 0.24)],
          [(0.24, -0.1), (0.24, -0.4), (0.64, -0.42), (0.6, 0.02)], [(0.24, -0.4), (-0.02, -0.5), (0.02, -0.84), (0.64, -0.42)], [(-0.02, -0.5), (-0.42, -0.34), (-0.62, -0.62), (0.02, -0.84)]],
    "4": [[(0.1, -0.8), (0.44, -0.8), (0.44, 0.8), (0.1, 0.8)], [(-0.7, -0.42), (0.7, -0.42), (0.7, -0.1), (-0.7, -0.1)], [(-0.7, -0.1), (-0.28, -0.1), (0.3, 0.8), (-0.04, 0.8)]],
    "5": [[(-0.5, 0.46), (0.56, 0.46), (0.56, 0.8), (-0.5, 0.8)], [(-0.5, 0.0), (-0.16, 0.12), (-0.16, 0.5), (-0.5, 0.5)], [(-0.5, 0.0), (0.14, -0.12), (0.2, 0.22), (-0.16, 0.24)],
          [(0.14, -0.12), (0.24, -0.34), (0.62, -0.32), (0.2, 0.22)], [(0.24, -0.34), (0.0, -0.5), (0.04, -0.84), (0.62, -0.32)], [(0.0, -0.5), (-0.44, -0.36), (-0.6, -0.66), (0.04, -0.84)]],
}


def piso(k):
    """O tapete de quebra-cabeça, com as orelhinhas de encaixe, e a amarelinha riscada de giz da porta até o balcão."""
    x0, z0 = -X, 0.2
    cor = lambda i, j: (("Grama", GRAMA), ("Grama2", GRAMA2))[(i + j) % 2]  # noqa: E731
    for i in range(NX):
        for j in range(NZ):
            a, b, c, d = x0 + i * LX, x0 + (i + 1) * LX, z0 + j * LZ, z0 + (j + 1) * LZ
            k.faces(*cor(i, j), [[(a, 0.03, c), (a, 0.03, d), (b, 0.03, d), (b, 0.03, c)]])
    orelha = [(-0.46, -0.02)] + [(0.86 * math.cos(math.radians(g)), 0.76 + 0.86 * math.sin(math.radians(g))) for g in range(234, -55, -41)] + [(0.46, -0.02)]
    escondido = lambda x, z: (abs(x) < 3.6 and abs(z - BALCAO_D) < 1.0) or (z > 24.9 and 7 < abs(x) < 15)  # noqa: E731
    for i in range(NX):
        for j in range(NZ):
            for di, dj in ((1, 0), (0, 1)):
                if i + di >= NX or j + dj >= NZ:
                    continue
                x, z = (x0 + (i + 1) * LX, z0 + (j + 0.5) * LZ) if di else (x0 + (i + 0.5) * LX, z0 + (j + 1) * LZ)
                if escondido(x, z):
                    continue
                vai = (i * 3 + j * 5 + di) % 2 == 0  # para que lado a orelha entra
                k.at((x, 0, z), (0, (90 if di else 0) + (0 if vai else 180), 0)).flat(*(cor(i, j) if vai else cor(i + di, j + dj)), orelha, y=0.055)
    # a amarelinha, para ler de quem entra (a direita dele é -x)
    q = lambda pts: [(-x, z) for x, z in pts]  # noqa: E731
    lado, t, y = 2.1, 0.13, 0.08
    for n, cx, fila in (("1", 0, 0), ("2", -0.5, 1), ("3", 0.5, 1), ("4", 0, 2), ("5", -0.5, 3), ("", 0.5, 3)):
        x, z, m = cx * lado, 1.9 + (fila + 0.5) * lado, lado / 2
        for a, b, c, d in ((x - m, x + m, z - m, z - m + t), (x - m, x - m + t, z - m, z + m), (x + m - t, x + m, z - m, z + m), (x - m, x + m, z + m - t, z + m)):
            k.flat("Nuvem", NUVEM, q([(a, c), (b, c), (b, d), (a, d)]), y=y)
        for p in NUMEROS[n] if n else [estrela(0.85, 0.46)]:
            k.flat("Nuvem" if n else "Amarelo", NUVEM if n else AMARELO, q([(x + u * 0.68, z + v * 0.68) for u, v in p]), y=y)
    # o céu da amarelinha: o meio círculo, com o sol
    z = 1.9 + 4 * lado
    arco = [(2.1 * math.cos(math.radians(g)), z + 1.75 * math.sin(math.radians(g))) for g in range(0, 181, 20)]
    dentro = [(x * 0.94, z + (w - z) * 0.93) for x, w in arco]
    for i in range(9):
        k.flat("Nuvem", NUVEM, [arco[i], arco[i + 1], dentro[i + 1], dentro[i]], y=y)
    k.flat("Amarelo", AMARELO, oval(0.55, 0.55, 10, 0, z + 0.72), y=y)


def frente(k):
    """O lado de dentro da parede da rua: os dois lápis gigantes na porta, a régua em cima e a cerquinha de lápis debaixo das vitrines."""
    f = parede(k, "frente")

    def lapis(x, y0, y1, w, cor, nome, z=0.42):
        p = [(x - w / 2, 0.02), (x - w / 4, z), (x + w / 4, z), (x + w / 2, 0.02)]
        ponta = y1 - w * 0.95
        f.faces(nome, cor, [[(xa, y0, za), (xb, y0, zb), (xb, ponta, zb), (xa, ponta, za)] for (xa, za), (xb, zb) in zip(p, p[1:])])
        c, topo = (x, y1, 0.1), y1 - w * 0.28
        meio = [(x + (xa - x) * 0.3, topo, 0.1 + (za - 0.1) * 0.3) for xa, za in p]
        f.faces("Faia", FAIA, [[(p[i][0], ponta, p[i][1]), (p[i + 1][0], ponta, p[i + 1][1]), meio[i + 1], meio[i]] for i in range(3)])
        f.faces(nome, cor, [[meio[i], meio[i + 1], c] for i in range(3)])

    f.faces("Ceu", CEU, [[(p, 0.0, 0.04), (q, 0.0, 0.04), (q, y, 0.04), (p, y, 0.04)] for p, q, y in ((-X, -5.05, 3.0), (5.05, X, 3.0))]
            + [[(p, 3.0, 0.04), (q, 3.0, 0.04), (q, 10.2, 0.04), (p, 10.2, 0.04)] for a, b in ((5.05, 6.6), (16.4, X)) for p, q in ((-b, -a), (a, b))])
    cores = [CORES[c] for c in "vmad"]
    for s in (-1, 1):
        for i in range(9):
            lapis(s * (6.95 + 1.17 * i), 0.0, 2.75 + (0.18 if i % 2 else 0.0), 1.06, *cores[(i + (0 if s > 0 else 2)) % 4])
        lapis(s * 5.55, 0.0, 9.9, 1.0, *(cores[0] if s > 0 else cores[2]), z=0.6)
        for x in (6.4, 16.6):  # a moldura branca das vitrines
            f.faces("Nuvem", NUVEM, [[(s * x - 0.22, 2.9, 0.2), (s * x + 0.22, 2.9, 0.2), (s * x + 0.22, 10.0, 0.2), (s * x - 0.22, 10.0, 0.2)]])
    # a régua
    faixa(f, "Amarelo", AMARELO, -X, X, [(9.95, 0.0), (9.95, 0.42), (10.05, 0.5), (11.05, 0.5), (11.15, 0.42), (11.15, 0.0)])
    f.faces("Tinta", TINTA, [[(x - 0.05, 10.07, 0.52), (x + 0.05, 10.07, 0.52), (x + 0.05, 10.07 + a, 0.52), (x - 0.05, 10.07 + a, 0.52)]
                             for x, a in ((-16.5 + 1.1 * i, 0.6 if i % 5 == 0 else 0.32) for i in range(31))])


def sala():
    m = lp.Model("SalaBrinquedos", limit=int(SALA * DRAWN), view=(0.35, 0.4, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m)
    paredes(k)
    arco_iris(k)
    brinquedos_da_parede(k)
    ceu(k)
    trilho(k)
    urso(k)
    argolas(k)
    piso(k)
    frente(k)
    m.pivot()
    return m


# ---------------------------------------------------------------------------- o balcão

def caixa_surpresa(k):
    """A caixa-surpresa: pulou de lá um guaxinim de máscara, e a máscara já é dele."""
    lado = 0.86
    for g, cor, nome in ((0, VERMELHO, "Vermelho"), (90, AMARELO, "Amarelo"), (180, VERMELHO, "Vermelho"), (270, AMARELO, "Amarelo")):
        q = k.at((0, 0, 0), (0, g, 0)).at((0, lado, lado - 0.08))
        lump(q, nome, cor, -lado, lado, -lado, lado, -0.06, 0.08, 0.12)
        if g != 180:
            q.decal("Nuvem", NUVEM, estrela(0.52, 0.48), z=0.105)
    k.flat("Tinta", TINTA, rect(1.5, 1.5), y=1.62)
    k.at((0, 1.68, -lado - 0.1), (84, 0, 0)).box("Azul", AZUL, (1.7, 0.12, 1.4), pos=(0, 0, 0.7))  # a tampa, caída para trás
    # a mola, em sanfona
    roda(k.at((0, 1.58, 0), (2, 0, -7)), "Mola", FAIA2, [(0.34 if i % 2 == 0 else 0.52, 0.2 * i) for i in range(7)], 7)
    c = k.at((0.16, 3.2, 0.08), (-4, 0, -7))
    r = 0.74
    c.ball("Guaxinim", CINZA, r, scale=(1.08, 0.94, 0.92), seg=9, rings=6)

    def p(g, a, folga):  # um ponto da cabeça: g graus para o lado, a graus para cima
        g, a = math.radians(g), math.radians(a)
        return (r * 1.08 * folga * math.sin(g) * math.cos(a), r * 0.94 * folga * math.sin(a), r * 0.92 * folga * math.cos(g) * math.cos(a))

    c.faces("Tinta", TINTA, [[p(g, a0, 1.07), p(g + 36, a0, 1.07), p(g + 36, a1, 1.07), p(g, a1, 1.07)] for a0, a1 in ((-8, 12), (12, 31)) for g in range(-180, 180, 36)])
    for s, x in ((-1, 0.4), (1, 0.62)):  # o nó
        c.faces("Tinta", TINTA, [[(0.0, 0.16, -0.74), (s * x, -0.12, -0.86), (s * x * 0.7, -0.34, -0.84)]])
    for s in (-1, 1):
        e = c.at(p(s * 25, 12, 1.08), (-10, s * 22, 0))
        e.decal("Nuvem", NUVEM, oval(0.17, 0.18, 8), z=0.012)
        e.decal("Tinta", TINTA, oval(0.08, 0.09, 6, -0.05, 0), z=0.032)
        # o chapéu de bobo, com o guizo na ponta
        nome, cor = CORES["v" if s < 0 else "a"][::-1]
        c.tube(nome, cor, [(s * 0.12, 0.45, -0.05), (s * 0.55, 1.08, -0.02), (s * 1.0, 0.86, 0.06)], [0.42, 0.27, 0.09], seg=6)
        c.ball("Amarelo", AMARELO, 0.17, pos=(s * 1.06, 0.76, 0.07), seg=6, rings=3)
    roda(c.at((0, -0.2, 0.52), (96, 0, 0)), "Nuvem", NUVEM, [(0.34, 0.0), (0.24, 0.26), (0.0, 0.34)], 8)
    roda(c.at((0, -0.12, 0.84), (90, 0, 0)), "Tinta", TINTA, [(0.11, 0.0), (0.0, 0.1)], 6)


def soldadinho(k):
    """O soldadinho de chumbo rendido: mãos ao alto."""
    roda(k, "Verde", VERDE, [(0.78, 0.0), (0.74, 0.16), (0.0, 0.17)], 9, sz=0.8)
    for s in (-1, 1):
        roda(k.at((s * 0.2, 0.16, 0)), "Azul", AZUL, [(0.2, 0.0), (0.17, 0.3), (0.19, 0.72)], 6)
        k.tube("Vermelho", VERMELHO, [(s * 0.38, 1.42, 0), (s * 0.72, 1.72, 0.05), (s * 0.68, 2.3, 0.08)], [0.14, 0.13, 0.11], seg=5, caps=0)
        k.ball("Pele", MEL, 0.16, pos=(s * 0.68, 2.42, 0.09), seg=6, rings=3)
        k.at((s * 0.14, 2.0, 0.35), (0, s * 14, 0)).decal("Tinta", TINTA, oval(0.055, 0.085, 6), z=0.012)
    roda(k, "Vermelho", VERMELHO, [(0.42, 0.82), (0.36, 1.1), (0.45, 1.5), (0.2, 1.66)], 8, sz=0.8)
    roda(k, "Nuvem", NUVEM, [(0.4, 1.04), (0.4, 1.18)], 8, sz=0.84)
    roda(k.at((0, 1.95, 0)), "Pele", MEL, [(0.2, -0.32), (0.36, -0.08), (0.36, 0.2)], 8)
    k.at((0, 1.8, 0.36)).decal("Tinta", TINTA, oval(0.065, 0.09, 6), z=0.012)  # a boca de susto
    roda(k, "Tinta", TINTA, [(0.4, 2.12), (0.37, 2.3), (0.44, 2.86), (0.3, 3.0), (0.0, 3.02)], 8)
    k.at((0, 2.5, 0.4)).decal("Amarelo", AMARELO, estrela(0.19), z=0.02)


def torre(k, s):
    """A torre redonda do castelo, com o telhado de funil, a bolinha na ponta e a janela."""
    roda(k, "Castelo", CASTELO, [(1.06, 0.0), (1.06, 0.22), (0.94, 0.36), (0.9, 3.3), (1.0, 3.6)], 11)
    roda(k, "Vermelho", VERMELHO, [(0.8, 3.5), (1.1, 3.56), (1.06, 3.7), (0.0, 5.08)], 11)
    k.ball("Amarelo", AMARELO, 0.2, pos=(0, 5.12, 0), seg=6, rings=3)
    k.at((0, 2.05, 0), (0, -s * 12, 0)).decal("Azul", AZUL, [(-0.26, -0.45), (0.26, -0.45), (0.26, 0.2), (0.15, 0.4), (0.0, 0.46), (-0.15, 0.4), (-0.26, 0.2)], z=0.95)


def mesao():
    m = lp.Model("MesaoBrinquedos", limit=int(MESAO * DRAWN), view=(0.35, 0.5, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # +z olha a rua: a frente do balcão
    planta = [(-4.6, -1.5), (4.6, -1.5), (4.6, 1.42), (-4.6, 1.42)]
    volta(k, "Castelo", CASTELO, planta, [(-0.12, 0.0), (-0.12, 0.3), (0.0, 0.42), (0.0, 2.8)])
    # o tampo azul, de borda redonda: o meio é do caixa registrador
    k.slab("Azul", AZUL, canto_vivo([(-5.0, -1.6), (5.0, -1.6), (5.0, 1.6), (-5.0, 1.6)], (0.4, 0.4, 0.5, 0.5), (1, 1, 2, 2)), 0.42, pos=(0, 2.99, 0), plane="XZ", r=0.14)
    for s in (-1, 1):
        torre(k.at((s * 4.4, 0, 0.94)), s)
    # as pedras em relevo da muralha
    for x, y, w in ((-2.75, 2.1, 1.0), (-2.2, 0.85, 1.1), (2.3, 2.2, 1.1), (2.8, 0.95, 0.9), (-1.95, 1.5, 0.8), (2.0, 1.45, 0.7)):
        lump(k, "Pedra", FAIA, x - w / 2, x + w / 2, y - 0.24, y + 0.24, 1.4, 1.5, 0.08)
    q = k.at((0, 0, 0), (0, 180, 0))  # e as de trás, para quem está do lado do caixa
    for x, y, w in ((-3.1, 2.0, 1.2), (-0.6, 0.95, 1.1), (1.0, 2.1, 1.0), (3.1, 1.2, 1.2)):
        lump(q, "Pedra", FAIA, x - w / 2, x + w / 2, y - 0.24, y + 0.24, 1.48, 1.58, 0.08)
    # o portão: o arco vermelho, o escuro lá dentro e dois olhos espiando
    n = 8
    arco = lambda r: [(r, 0.0)] + [(r * math.cos(math.pi * i / n), 1.35 + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-r, 0.0)]  # noqa: E731
    fora, meio, dentro = arco(1.3), arco(1.2), arco(0.94)
    k.faces("Vermelho", VERMELHO, [[(*a[i], za), (*a[i + 1], za), (*b[i + 1], zb), (*b[i], zb)] for a, za, b, zb in
                                   ((fora, 1.42, meio, 1.62), (meio, 1.62, dentro, 1.62), (dentro, 1.62, dentro, 1.44)) for i in range(len(fora) - 1)])
    k.decal("Tinta", TINTA, dentro, z=1.45)
    for s in (-1, 1):
        k.decal("Nuvem", NUVEM, oval(0.17, 0.21, 9, s * 0.25, 1.2), z=1.47)
        k.decal("Tinta", TINTA, oval(0.08, 0.1, 7, s * 0.25 + 0.05, 1.18), z=1.49)
    for x in (-0.62, 0.0, 0.62):  # a grade levantada
        k.box("Mola", FAIA2, (0.13, 0.62, 0.1), pos=(x, 1.98 if x == 0 else 1.82, 1.54))
    caixa_surpresa(k.at((-2.85, 3.2, 0.0), (0, 20, 0), 0.92))
    soldadinho(k.at((2.75, 3.2, 0.15), (0, -16, 0), 0.92))
    m.pivot()
    return m


# ---------------------------------------------------------------------------- o trem pagador

def rodas(q, x, r=0.24):
    """As duas rodas de um eixo: a de dentro da volta é a que se vê; a de fora fica escondida pelo trilho."""
    for s in (-1, 1):
        c = q.at((x, r, s * 0.5), (s * 90, 0, 0))
        if s < 0:
            roda(c, "Trem", TINTA, [(r, -0.1), (r, 0.07)], 7)
        roda(c, "Trem", TINTA if s > 0 else AMARELO, [(r, 0.07), (0.0, 0.1)], 7)


ESTACAO = 26.0  # onde o trem começa (e fica, com "menos movimento"): no fundo da sala, à vista de quem entra


def vivo():
    m = lp.Model("VivoBrinquedos", limit=int(VIVO * DRAWN), view=(0.5, 0.5, -1.0), sharp=lp.ORGANIC_ANGLE)
    m.spin("Trem", TRILHO, (0.0, 1.0, 0.0))
    k = Kit(m).at(TRILHO)

    def no_trilho(g):
        """Um vagão na volta: x para a frente dele (o lado para onde o giro anda), z para fora."""
        return k.at((0, 0, 0), (0, g, 0)).at((0, 0, RAIO), (0, 0, 0), 1.2)

    q = no_trilho(ESTACAO)  # a locomotiva
    q.box("Trem", TINTA, (2.3, 0.2, 0.86), pos=(0, 0.46, 0))
    roda(q.at((0.32, 1.0, 0), (0, 0, -90)), "Trem", VERMELHO, [(0.44, -0.72), (0.44, 0.62), (0.3, 0.82), (0.0, 0.84)], 10)
    roda(q.at((0.5, 1.0, 0), (0, 0, -90)), "Trem", AMARELO, [(0.47, -0.08), (0.47, 0.08)], 10)
    q.box("Trem", AZUL, (0.86, 1.0, 0.9), pos=(-0.72, 1.04, 0), r=0.08)
    q.box("Trem", AMARELO, (1.1, 0.14, 1.04), pos=(-0.72, 1.6, 0))
    for s in (-1, 1):
        q.at((-0.72, 1.18, s * 0.45), (0, 0 if s > 0 else 180, 0)).decal("Trem", NUVEM, soft(rect(0.5, 0.42), 0.1, 1), z=0.02)
    roda(q.at((0.78, 1.36, 0)), "Trem", TINTA, [(0.13, 0.0), (0.13, 0.28), (0.26, 0.5), (0.0, 0.46)], 8)
    roda(q.at((0.1, 1.38, 0)), "Trem", AMARELO, [(0.17, 0.0), (0.12, 0.18), (0.0, 0.22)], 7)
    for x in (0.72, -0.66):
        rodas(q, x)
    for i, g in ((1, ESTACAO - 15.6), (2, ESTACAO - 29.2)):  # os vagões, com o pagamento
        q = no_trilho(g)
        q.box("Trem", VERDE if i == 1 else AMARELO, (1.8, 0.6, 1.0), pos=(0, 0.74, 0), r=0.08)
        q.box("Trem", TINTA, (0.5, 0.1, 0.2), pos=(1.12, 0.5, 0))
        for x in (0.52, -0.52):
            rodas(q, x, 0.22)
        for x, r in ((-0.42, 0.42), (0.42, 0.44)) if i == 1 else ((-0.45, 0.4),):
            c = q.at((x, 0.98, 0))
            roda(c, "Trem", FAIA, [(r * 0.8, 0.0), (r, r * 0.6), (r * 0.72, r * 1.35), (r * 0.26, r * 1.7), (r * 0.46, r * 2.05), (0.0, r * 1.95)], 7)
            for s in (-1, 1):
                c.at((0, r * 0.75, s * r * 0.92), (0, 0 if s > 0 else 180, 0)).decal("Trem", VERDE, oval(r * 0.4, r * 0.4, 7), z=0.03)
        if i == 2:  # e o ladrãozinho de pelúcia, que já subiu no último
            c = q.at((0.4, 0.96, 0), (0, 180, 0), 0.86)
            roda(c, "Trem", FAIA, [(0.34, 0.0), (0.38, 0.24), (0.2, 0.5)], 7)
            c.ball("Trem", FAIA, 0.33, pos=(0, 0.68, 0), seg=7, rings=5)
            roda(c.at((0, 0.7, 0)), "Trem", TINTA, [(0.345, -0.07), (0.35, 0.09)], 7)
            for s in (-1, 1):
                c.ball("Trem", FAIA, 0.13, pos=(s * 0.24, 0.95, 0), seg=5, rings=3)
                c.at((s * 0.13, 0.71, 0.34)).decal("Trem", NUVEM, oval(0.065, 0.065, 6), z=0.012)
    m.pivot()
    return m


def build():
    return [sala(), mesao(), vivo()]


if __name__ == "__main__":
    lp.run(build)
