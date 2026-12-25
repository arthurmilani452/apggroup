"""As lojinhas por dentro: a PADARIA (PÃO & PROSA), uma padaria de bairro às seis da manhã. Três modelos, todos com a Pivot no piso, no meio da
parede da frente (x para o lado, z para o fundo, y para cima, como a Fachada; builder/small_shops.py põe as âncoras):

  SalaPadaria   azulejo branco e azul embaixo e reboco creme em cima; a prateleira de madeira que faz a curva dando a volta na sala, com os cestos
                de baguete, pão redondo, rosca e sonho; o arco de tijolo abraçando o forno (o móvel FornoPadaria), com a pá encostada e os sacos
                de farinha; as vigas com as panelas de cobre e o rolo de massa; o ladrilho em losango com a farinha e as pegadas do gato.
  MesaoPadaria  o balcão gordo de madeira com a vitrine curva (bolos e pão de queijo), a balança antiga e o cesto do pão ladrão. Embrulha o balcão
                que colide (8 x 2,9 x 3) e deixa livre o lugar do caixa registrador.
  VivoPadaria   o ventilador de teto (rótulo Helice).

As paredes e o teto têm só a face de dentro. Para dentro da sala vai até 0,9 da parede (a prateleira, no alto, e os sacos passam disso e têm colisão no
small_shops.ROOMS). Rodar: python3 avenida/art/blender/build_all.py SalaPadaria"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from CasaDentroA import GLASS, METAL, NEON, Kit, ccw, lump, oval, rect, soft  # noqa: E402  (o pincel das salas)

SALA, MESAO, VIVO = 5500, 1500, 900  # os limites do contrato, no jogo
DRAWN = 1.2  # como desenhado, antes de o lighten tirar as faces que ninguém vê, pode passar isto
X, Z0, Z1, H = 17.0, 0.6, 27.0, 12.0  # as faces de dentro das paredes e o teto
BALCAO_D = 15.0  # o meio do balcão

rgb = lp.rgb
BRANCO, CREME, AZUL, REJUNTE = rgb(255, 253, 245), rgb(255, 226, 172), rgb(52, 112, 184), rgb(186, 204, 222)
MADEIRA, VIGA = rgb(190, 126, 70), rgb(128, 80, 48)
TERRA, TERRA2 = rgb(200, 108, 72), rgb(226, 138, 96)
PISO, PISO2, PALHA = rgb(196, 148, 102), rgb(217, 174, 124), rgb(226, 184, 122)
CROSTA, CROSTA2, MIOLO, CHOCOLATE = rgb(218, 138, 58), rgb(188, 102, 40), rgb(255, 222, 164), rgb(104, 60, 42)
COBRE, LATAO, MASCARA, LUZ = rgb(216, 122, 72), rgb(224, 172, 72), rgb(38, 36, 48), rgb(236, 176, 96)
VERMELHO, VIDRO = rgb(214, 58, 52), rgb(196, 226, 238)


# ---------------------------------------------------------------------------- ajudantes

def parede(k, lado):
    """O frame de uma parede: x ao longo dela, y para cima, +z para dentro da sala. frente: x = x; fundo: x = -x; dir (a direita de quem entra,
    x = -17): x = -z; esq (x = 17): x = z."""
    return k.at(*{"frente": ((0, 0, Z0), (0, 0, 0)), "fundo": ((0, 0, Z1), (0, 180, 0)), "dir": ((-X, 0, 0), (0, 90, 0)), "esq": ((X, 0, 0), (0, -90, 0))}[lado])


def faixa(k, label, color, u0, u1, perfil, mat=""):
    """Uma moldura reta: o perfil [(y, z)...], de baixo para cima, corrido de u0 a u1."""
    k.faces(label, color, [[(u0, ya, za), (u1, ya, za), (u1, yb, zb), (u0, yb, zb)] for (ya, za), (yb, zb) in zip(perfil, perfil[1:])], mat)


def roda(k, label, color, perfil, seg=10, a0=0.0, a1=360.0, sx=1.0, sz=1.0, mat="", outra=None):
    """Torno sem tampas (o Kit.lathe fecha as duas pontas, e aqui ninguém vê o fundo): perfil [(raio, y)...] de baixo para cima, de a0 a a1 graus
    (90 = a frente, +z). outra: (rótulo, cor) que se alterna com a primeira, um quadro sim, outro não: a trama do cesto."""
    cs = [(math.cos(math.radians(a0 + (a1 - a0) * i / seg)) * sx, math.sin(math.radians(a0 + (a1 - a0) * i / seg)) * sz) for i in range(seg + 1)]
    lados = ([], [])
    for j, ((ra, ya), (rb, yb)) in enumerate(zip(perfil, perfil[1:])):
        for i in range(seg):
            (c0, s0), (c1, s1) = cs[i], cs[i + 1]
            q = [(ra * c1, ya, ra * s1)] + ([(ra * c0, ya, ra * s0)] if ra > 1e-6 else []) + [(rb * c0, yb, rb * s0)] + ([(rb * c1, yb, rb * s1)] if rb > 1e-6 else [])
            lados[(i + j) % 2 if outra else 0].append(q)
    k.faces(label, color, lados[0], mat)
    if outra:
        k.faces(*outra, lados[1], mat)


FRENTE = dict(a0=-22.0, a1=202.0)  # o que se vê de quem está encostado numa parede


def clip(poly, box):
    """O pedaço de um polígono (x, z) dentro do retângulo (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = box
    for eixo, lim, s in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = (a[eixo] - lim) * s, (b[eixo] - lim) * s
            if da >= 0:
                out.append(a)
            if (da > 0 > db) or (da < 0 < db):
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


# ---------------------------------------------------------------------------- a sala

LAMBRI = 4.7  # até onde vai o azulejo, com a moldura
ALTO = 7.0  # o tampo da prateleira
FUNDO_P = 1.7  # quanto ela sai da parede


def azulejo(k, u0, u1, seed=0):
    """Metade de baixo da parede: o rodapé azul, três fiadas de azulejo branco de borda chanfrada, a faixa azul com as pontas de diamante e a moldura
    de madeira."""
    faixa(k, "Azul", AZUL, u0, u1, [(0.0, 0.24), (0.32, 0.24), (0.45, 0.1)])
    b, o, p = 0.1, 0.12, 0.96
    fiadas, juntas = [], []
    for j in range(3):
        ya, yb = 0.45 + j * p, 0.45 + (j + 1) * p
        fiadas += [[(u0, a, za), (u1, a, za), (u1, c, zc), (u0, c, zc)] for (a, za), (c, zc) in
                   (((ya + 0.03, 0.02), (ya + b, o)), ((ya + b, o), (yb - b, o)), ((yb - b, o), (yb - 0.03, 0.02)))]
        juntas.append([(u0, yb - 0.03, 0.02), (u1, yb - 0.03, 0.02), (u1, yb + 0.03, 0.02), (u0, yb + 0.03, 0.02)])
        n = max(1, round((u1 - u0) / 3.1))
        for i in range(n):
            u = u0 + (u1 - u0) * (i + (0.75 if j % 2 else 0.25)) / n
            juntas.append([(u - 0.035, ya + b * 0.7, o + 0.012), (u + 0.035, ya + b * 0.7, o + 0.012), (u + 0.035, yb - b * 0.7, o + 0.012), (u - 0.035, yb - b * 0.7, o + 0.012)])
    k.faces("Azulejo", BRANCO, fiadas)
    k.faces("Rejunte", REJUNTE, juntas)
    y0, y1 = 0.45 + 3 * p, 4.22
    faixa(k, "Azul", AZUL, u0, u1, [(y0, 0.12), (y1, 0.12)])
    n = max(1, round((u1 - u0) / 1.8))
    pontas = []
    for i in range(n):
        c, m = u0 + (u1 - u0) * (i + 0.5) / n, (y0 + y1) / 2
        q = [(c - 0.52, m, 0.13), (c, m - 0.32, 0.13), (c + 0.52, m, 0.13), (c, m + 0.32, 0.13)]
        pontas += [[q[j], q[(j + 1) % 4], (c, m, 0.26)] for j in range(4)]
    k.faces("Azulejo", BRANCO, pontas)
    faixa(k, "Madeira", MADEIRA, u0, u1, [(y1, 0.12), (y1 + 0.02, 0.34), (y1 + 0.14, 0.44), (LAMBRI - 0.14, 0.44), (LAMBRI, 0.32), (LAMBRI, 0.0)])


def paredes(k):
    fundo, direita, esquerda = parede(k, "fundo"), parede(k, "dir"), parede(k, "esq")
    azulejo(direita, -Z1, -Z0)
    azulejo(esquerda, Z0, Z1)
    azulejo(fundo, -5.9, X)
    for w, a, b in ((direita, -Z1, -Z0), (esquerda, Z0, Z1), (fundo, -X, X)):
        w.faces("Reboco", CREME, [[(a, LAMBRI, 0.04), (b, LAMBRI, 0.04), (b, H, 0.04), (a, H, 0.04)]])
        faixa(w, "Viga", VIGA, a, b, [(11.05, 0.0), (11.1, 0.5), (H, 0.5)])  # a viga deitada na parede, onde as outras se apoiam
    # o reboco que caiu e deixou os tijolos aparecendo
    tijolos(esquerda, 23.4, 7.2, ((0, -0.2, 2), (1, 0.5, 2), (2, -0.2, 2), (3, 0.6, 2), (4, 1.2, 1)))
    tijolos(direita, -2.9, 8.3, ((0, 0.0, 1), (1, 0.5, 1), (2, -0.2, 1)))


def tijolos(w, u, y, fiadas):
    """Um remendo de tijolo à vista: (fiada, desvio, quantos), de baixo para cima."""
    for j, dx, n in fiadas:
        for i in range(n):
            a = u + dx + (i - n / 2) * 1.5
            lump(w, *(("Terra", TERRA) if (i + j) % 3 == 0 else ("Terra2", TERRA2)), a, a + 1.38, y + j * 0.6, y + j * 0.6 + 0.5, 0.03, 0.17, 0.08)


def arco_do_forno(k):
    """O arco de tijolo que abraça o forno: dentro dele o tijolo queimado, e em volta as aduelas."""
    f = parede(k, "fundo").at((-11.0, 0, 0))
    r0, r1, mola = 4.1, 5.05, 5.45
    dentro = [(-r0, 0), (r0, 0)] + [(r0 * math.cos(math.radians(a)), mola + r0 * math.sin(math.radians(a))) for a in range(0, 181, 18)]
    f.decal("Terra", TERRA, dentro, z=0.12)
    # as fiadas lá de dentro: um tijolo sim, outro não, mais claro
    for j in range(5):
        for i in range(-2, 3):
            u, y = i * 1.9 + (0.95 if j % 2 else 0), 5.0 + j * 0.9
            if (abs(u) + 0.8) ** 2 + max(0.0, y + 0.7 - mola) ** 2 < (r0 - 0.15) ** 2 and (i + j) % 2 == 0:
                lump(f, "Terra2", TERRA2, u - 0.8, u + 0.8, y, y + 0.68, 0.12, 0.26, 0.08)

    def aduela(pts, cor, nome):
        f.faces(nome, cor, [[(x, y, 0.62) for x, y in ccw(pts)]])
        c = (sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4)
        grande = [(c[0] + (x - c[0]) * 1.13, c[1] + (y - c[1]) * 1.1) for x, y in ccw(pts)]
        f.faces(nome, cor, [[(*grande[i], 0.45), (*grande[(i + 1) % 4], 0.45), (*ccw(pts)[(i + 1) % 4], 0.62), (*ccw(pts)[i], 0.62)] for i in range(4)])
        f.faces(nome, cor, [[(*grande[i], 0.0), (*grande[(i + 1) % 4], 0.0), (*grande[(i + 1) % 4], 0.45), (*grande[i], 0.45)] for i in range(4)
                            if math.hypot(grande[i][0], max(0, grande[i][1] - mola)) < r0 + 0.3 and math.hypot(grande[(i + 1) % 4][0], max(0, grande[(i + 1) % 4][1] - mola)) < r0 + 0.3])

    n = 11
    for i in range(n):
        a0, a1 = math.radians(180 * i / n + 1.2), math.radians(180 * (i + 1) / n - 1.2)
        rr = r1 + (0.35 if i == n // 2 else 0)
        aduela([(r0 * math.cos(a0), mola + r0 * math.sin(a0)), (rr * math.cos(a0), mola + rr * math.sin(a0)),
                (rr * math.cos(a1), mola + rr * math.sin(a1)), (r0 * math.cos(a1), mola + r0 * math.sin(a1))], *((TERRA2, "Terra2") if i % 2 else (TERRA, "Terra")))
    for s in (-1, 1):
        for j in range(3):  # as ombreiras
            y0, y1 = 0.1 + j * 1.78, 0.02 + (j + 1) * 1.78
            aduela([(s * r0, y0), (s * r1, y0), (s * r1, y1), (s * r0, y1)], *((TERRA2, "Terra2") if j % 2 else (TERRA, "Terra")))


def pa(k):
    """A pá de forno, encostada na ombreira do arco."""
    a, b = (6.8, 0.05, 26.18), (6.25, 7.0, 26.2)
    k.tube("Madeira", MADEIRA, [a, b], 0.13, seg=5)
    folha = soft([(-0.75, 0), (0.75, 0), (0.85, 1.7), (0.0, 2.35), (-0.85, 1.7)], 0.45, 2)
    k.at(b, (3, 180, 3.7)).slab("Madeira", MADEIRA, folha, 0.16, pos=(0, -0.2, 0), r=0.05)


def prateleira(k):
    """A prateleira de madeira de borda redonda: um tampo só, da direita de quem entra até o arco do forno, e outro na esquerda."""
    e, r = 0.34, 2.6

    def canto(cx, cz, raio, a0, a1, n=5):
        return [(cx + raio * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + raio * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

    d = FUNDO_P
    ponta = 1.1
    pares = [((-X, p[1]), p) for p in canto(-X + d - ponta, 3.0 + ponta, ponta, -90, 0, 3)]
    pares += [((-X, Z1), p) for p in canto(-X + d + r, Z1 - d - r, r, 180, 90, 5)]
    pares += [((p[0], Z1), p) for p in canto(4.9 - ponta, Z1 - d + ponta, ponta, -90, 0, 3)]
    outra = [((X, p[1]), p) for p in canto(X - d + ponta, 3.0 + ponta, ponta, -90, -180, 3)]
    outra += [((X, p[1]), p) for p in canto(X - d + ponta, 20.6 - ponta, ponta, 180, 90, 3)]
    for lista, lado in ((pares, 1), (outra[::-1], 1)):
        tampo, borda, baixo = [], [], []
        dentro = []
        for w, f in lista:
            v = (w[0] - f[0], w[1] - f[1])
            n = math.hypot(*v) or 1.0
            dentro.append((f[0] + v[0] / n * 0.13, f[1] + v[1] / n * 0.13))
        for (w0, f0), (w1, f1), i0, i1 in zip(lista, lista[1:], dentro, dentro[1:]):
            y1, y0 = ALTO, ALTO - e
            tampo.append([(w0[0], y1, w0[1]), (w1[0], y1, w1[1]), (i1[0], y1, i1[1]), (i0[0], y1, i0[1])])
            baixo.append([(w0[0], y0, w0[1]), (i0[0], y0, i0[1]), (i1[0], y0, i1[1]), (w1[0], y0, w1[1])])
            for (pa_, ya), (pb, yb) in (((i0, i1), y0), ((f0, f1), y0 + 0.1)), (((f0, f1), y0 + 0.1), ((f0, f1), y1 - 0.1)), (((f0, f1), y1 - 0.1), ((i0, i1), y1)):
                borda.append([(pa_[0][0], ya, pa_[0][1]), (pb[0][0], yb, pb[0][1]), (pb[1][0], yb, pb[1][1]), (pa_[1][0], ya, pa_[1][1])])
        k.faces("Madeira", MADEIRA, tampo + baixo + borda)
    # as mãos-francesas
    for lado, lugares in (("dir", (-4.4, -8.6, -12.8, -17.0, -21.2)), ("esq", (4.4, 9.2, 14.0, 18.8)), ("fundo", (10.5, 6.3, 2.1, -3.2))):
        w = parede(k, lado)
        for u in lugares:
            c = [(0.0, 0.0), (1.4, 0.0), (0.62, -0.5), (0.3, -1.45), (0.0, -1.45)]  # (z, y)
            q = w.at((u, ALTO - e, 0))
            t = 0.17
            q.faces("Viga", VIGA, [[(-t, y, z) for z, y in c[::-1]], [(t, y, z) for z, y in c]]
                    + [[(t, y0, z0), (-t, y0, z0), (-t, y1, z1), (t, y1, z1)][::-1] for (z0, y0), (z1, y1) in zip(c[1:], c[2:])])


# ---------------------------------------------------------------------------- os pães

def cesto(k, rx, rz, h, seg=8, forro=None, arco=None):
    """Cesto de vime: a trama de dois tons e a borda gorda. forro: a cor do pano que cai por cima da borda, na frente."""
    a = arco or FRENTE
    n = 3 if arco else 2
    p = [(0.76 + 0.22 * j / n, h * j / n) for j in range(n + 1)]
    roda(k, "Palha", PALHA, p, seg, sx=rx, sz=rz, outra=("Madeira", MADEIRA), **a)
    roda(k, "Palha", PALHA, [(0.96, h - 0.06), (1.12, h + 0.06), (0.93, h + 0.2)], seg, sx=rx, sz=rz, **a)
    if forro:
        q = lambda g, r, y: (rx * r * math.cos(math.radians(g)), y, rz * r * math.sin(math.radians(g)))  # noqa: E731
        pano = []
        for i in range(4):
            g0, g1 = 30 + 30 * i, 60 + 30 * i
            pano += [[q(g1, 1.15, h + 0.13), q((g0 + g1) / 2, 1.13, h - 0.36), q(g0, 1.15, h + 0.13)], [q(g1, 0.9, h + 0.25), q(g1, 1.15, h + 0.13), q(g0, 1.15, h + 0.13), q(g0, 0.9, h + 0.25)]]
        k.faces("Pano", forro, pano)


def baguete(k, a, b, r, cor=CROSTA):
    """Baguete em pé no cesto, com dois cortes de miolo: só a frente."""
    A, B = lp.Vector(a), lp.Vector(b)
    d = (B - A).normalized()
    u = d.cross(lp.Vector((0, 0, 1))).normalized()
    v = u.cross(d)
    ponto = lambda c, g, rr: c + (u * math.cos(math.radians(g)) + v * math.sin(math.radians(g))) * rr  # noqa: E731
    g = [-20 + 44 * i for i in range(6)]
    aneis = [[tuple(ponto(A.lerp(B, t), x, r * e)) for x in g] for t, e in ((0.0, 0.9), (0.55, 1.0), (0.9, 0.8))]
    ponta = tuple(B + d * r * 0.4)
    k.faces("Crosta", cor, [[p[i + 1], p[i], q[i], q[i + 1]] for p, q in zip(aneis, aneis[1:]) for i in range(5)] + [[aneis[-1][i + 1], aneis[-1][i], ponta] for i in range(5)])
    for t in (0.47, 0.72):
        c = A.lerp(B, t)
        meio = [(ponto(c - d * 0.17, 42, r * 1.03), 0.02), (ponto(c, 90, r * 1.07), 0.08), (ponto(c + d * 0.17, 138, r * 1.03), 0.02)]
        k.faces("Miolo", MIOLO, [[tuple(q - d * m), tuple(p - d * n), tuple(p + d * n), tuple(q + d * m)] for (p, n), (q, m) in zip(meio, meio[1:])])


def redondo(k, r, cor=CROSTA, giro=0, seg=6, arco=None, solto=True):
    """Pão redondo, com a cruz de farinha; solto: aparece por baixo também (os outros estão enfiados no cesto)."""
    roda(k, "Crosta", cor, [(r * 0.86, 0.0), (r, r * 0.3), (r * 0.76, r * 0.74), (0.0, r * 0.95)][0 if solto else 1:], seg, **(arco or FRENTE))
    w = r * 0.1
    for g in (giro + 40, giro + 130):
        q = k.at((0, 0, 0), (0, g, 0))
        q.faces("Miolo", MIOLO, [[(-r * 0.72, r * 0.8, -w * 0.2), (-r * 0.72, r * 0.8, w * 0.2), (0, r * 0.99, w), (0, r * 0.99, -w)],
                                 [(0, r * 0.99, -w), (0, r * 0.99, w), (r * 0.72, r * 0.8, w * 0.2), (r * 0.72, r * 0.8, -w * 0.2)]])


def rosca(k, r, seg=12):
    """Rosca trançada em pé, de cara para quem olha (o eixo é o y): um gomo de massa, um gomo de açúcar."""
    t = r * 0.46
    roda(k, "Crosta", CROSTA2, [(r + t * 0.75, 0.0), (r + t, t * 0.7)], seg)
    roda(k, "Crosta", CROSTA, [(r + t, t * 0.7), (r + t * 0.1, t * 1.45), (r - t * 0.85, t * 0.75)], seg, outra=("Miolo", MIOLO))


def sonho(k, r, seg=6):
    """Sonho recheado: a massa, o creme e a tampa com açúcar."""
    roda(k, "Crosta", CROSTA, [(r * 0.8, 0.0), (r, r * 0.42)], seg, **FRENTE)
    roda(k, "Miolo", MIOLO, [(r * 1.07, r * 0.4), (r * 1.07, r * 0.68)], seg, **FRENTE)
    roda(k, "Crosta", CROSTA, [(r, r * 0.66), (r * 0.8, r * 1.08)], seg, **FRENTE)
    roda(k, "Pano", BRANCO, [(r * 0.84, r * 1.04), (0.0, r * 1.34)], seg, **FRENTE)


def gato(k):
    """O gato que andou na farinha: dormindo de pãozinho, dentro do cesto, com as patas brancas para fora."""
    roda(k, "Crosta", CROSTA, [(1.0, -0.1), (0.94, 0.36), (0.6, 0.68), (0.0, 0.8)], 7, sx=1.12, sz=0.66, **FRENTE)
    for x, h in ((0.05, 0.72), (0.42, 0.66), (0.76, 0.5)):  # as listras das costas
        k.faces("Listra", CROSTA2, [[(x - 0.08, h - 0.3, 0.63 - x * 0.16), (x + 0.1, h - 0.31, 0.61 - x * 0.16), (x + 0.07, h + 0.09, 0.2), (x - 0.05, h + 0.1, 0.2)]])
    c = k.at((-0.66, 0.42, 0.42), (6, -8, 7))
    roda(c, "Crosta", CROSTA, [(0.3, -0.36), (0.5, -0.08), (0.44, 0.24), (0.0, 0.44)], 7, sz=0.86, **FRENTE)
    for s in (-1, 1):
        a, b, t, f = (s * 0.42, 0.2, 0.05), (s * 0.1, 0.38, 0.12), (s * 0.36, 0.68, 0.04), (s * 0.26, 0.26, 0.24)
        k_ = [[a, f, t], [f, b, t]] if s < 0 else [[f, a, t], [b, f, t]]
        c.faces("Crosta", CROSTA, k_)
        c.faces("Mascara", VIGA, [[(s * 0.27 - 0.13, 0.0, 0.405), (s * 0.27, -0.055, 0.43), (s * 0.27 + 0.13, 0.0, 0.405), (s * 0.27, -0.015, 0.435)]])  # o olho fechado
        roda(k.at((-0.66 + s * 0.3, 0.02, 0.78), (12, 0, 0)), "Pano", BRANCO, [(0.17, -0.22), (0.2, 0.0), (0.0, 0.16)], 5, **FRENTE)
    c.at((0, -0.15, 0.4)).faces("Pano", BRANCO, [[(-0.17, 0.0, 0), (0, -0.13, 0.03), (0.17, 0.0, 0), (0, 0.06, 0.05)]])
    c.at((0, -0.1, 0.46)).faces("Terra", TERRA, [[(-0.06, 0.03, 0), (0, -0.04, 0.01), (0.06, 0.03, 0)]])
    k.tube("Crosta", CROSTA, [(0.95, 0.12, 0.45), (1.16, 0.06, 0.72), (1.2, -0.45, 0.86), (1.08, -0.85, 0.96)], [0.15, 0.15, 0.14, 0.13], seg=5)
    k.tube("Pano", BRANCO, [(1.09, -0.83, 0.95), (0.98, -1.05, 1.0)], [0.14, 0.09], seg=5)


def fornada(k, tipo, seed):
    """Um cesto da prateleira, com a frente para +z, um pouco tombado para quem olha."""
    rng = random.Random(seed)
    q = k.at((0, 0, 0.84), (9, rng.uniform(-6, 6), 0), 1.18)
    if tipo == "baguete":
        cesto(q, 1.0, 0.7, 1.0, seg=7, forro=BRANCO)
        for i, (x, z, g) in enumerate(((-0.52, -0.1, 17), (0.02, -0.26, 2), (0.54, -0.12, -14), (-0.16, 0.26, 7))):
            alto = (2.5, 2.95, 2.6, 2.15)[i] + rng.uniform(-0.1, 0.15)
            s = math.sin(math.radians(g))
            baguete(q, (x, 0.95, z), (x - s * alto * 0.7, alto, z * 1.3), 0.29, cor=CROSTA2 if i % 2 else CROSTA)
    elif tipo == "redondo":
        cesto(q, 1.45, 0.76, 0.6, forro=AZUL if seed % 2 else None)
        for x, z, y, r, t in ((-0.72, 0.02, 0.55, 0.68, 13), (0.7, 0.04, 0.55, 0.7, -11), (0.0, -0.06, 1.12, 0.66, 3)):
            redondo(q.at((x, y, z), (15, 0, t)), r, cor=CROSTA2 if x > 0.1 else CROSTA, giro=rng.uniform(0, 90), solto=y > 1)
    elif tipo == "rosca":
        cesto(q, 1.45, 0.76, 0.55)
        rosca(q.at((-0.66, 1.05, -0.12), (72, 0, 9)), 0.54)
        rosca(q.at((0.62, 1.1, -0.02), (64, 0, -12)), 0.56)
    elif tipo == "gato":
        cesto(q, 1.5, 0.8, 0.62)
        gato(q.at((0, 0.72, -0.06)))
    else:
        faixa(q, "Madeira", MADEIRA, -1.5, 1.5, [(0.0, 0.72), (0.05, 0.82), (0.2, 0.82), (0.24, 0.74), (0.24, -0.7)])
        for x, z, y in ((-0.98, 0.16, 0.24), (0.0, 0.2, 0.24), (0.98, 0.16, 0.24), (-0.02, -0.02, 0.94)):
            sonho(q.at((x, y, z), (0, 0, 0)), 0.52)


def relogio(k):
    """O relógio de madeira da prateleira do meio: seis da manhã."""
    q = k.at((0, 1.42, 0.8), (84, 0, 0))
    roda(q, "Madeira", MADEIRA, [(1.34, -0.4), (1.4, 0.2), (1.24, 0.42), (1.08, 0.42)], 14)
    roda(q, "Viga", VIGA, [(1.08, 0.42), (1.02, 0.3)], 14)
    roda(q, "Pano", BRANCO, [(1.04, 0.31), (0.0, 0.31)], 14)
    f = q.at((0, 0.31, 0), (-90, 0, 0))
    for g in (0, 90, 180, 270):
        f.at((0, 0, 0), (0, 0, g)).decal("Azul", AZUL, rect(0.13, 0.22, 0, 0.84), z=0.02)
    f.decal("Mascara", VIGA, [(-0.075, 0.12), (0.0, -0.62), (0.075, 0.12)], z=0.05)
    f.decal("Mascara", VIGA, [(-0.055, -0.12), (0.055, -0.12), (0.0, 0.82)], z=0.065)
    f.decal("Terra", TERRA, oval(0.1, 0.1, 6), z=0.08)
    faixa(k, "Madeira", MADEIRA, -1.05, 1.05, [(0.0, 1.28), (0.12, 1.34), (0.3, 1.2), (0.34, 0.4)])


def paes(k):
    ordem = {"dir": ((-5.8, "redondo"), (-10.2, "baguete"), (-14.6, "sonho"), (-19.0, "baguete")),
             "esq": ((5.6, "gato"), (10.0, "baguete"), (14.4, "rosca"), (18.4, "redondo")),
             "fundo": ((12.6, "redondo"), (8.4, "rosca"), (4.3, "baguete"), (0.3, "relogio"), (-3.1, "sonho"))}
    seed = 0
    for lado, lugares in ordem.items():
        for u, tipo in lugares:
            seed += 1
            q = parede(k, lado).at((u, ALTO, 0))
            if tipo == "relogio":
                relogio(q)
            else:
                fornada(q, tipo, seed)


# ---------------------------------------------------------------------------- o teto, o piso e a frente

VIGAS = (4.6, 11.4, 18.2, 25.0)


def teto(k):
    y = H - 0.04
    k.faces("Forro", MIOLO, [[(-X, y, Z0), (X, y, Z0), (X, y, Z1), (-X, y, Z1)]])
    for z in VIGAS:
        w, y, b = 0.52, 10.75, 0.2
        p = [(-w, H), (-w, y + b), (-w + b, y), (w - b, y), (w, y + b), (w, H)]
        k.faces("Viga", VIGA, [[(-X, ya, z + za), (X, ya, z + za), (X, yb, z + zb), (-X, yb, z + zb)][::-1] for (za, ya), (zb, yb) in zip(p, p[1:])])


def panelas(k):
    """As panelas de cobre e o rolo de massa, na viga de trás do balcão. Nada desce de 8,8: a câmera de quem está no balcão passa por baixo."""
    y, z = 10.75, VIGAS[2]
    zf = z - 0.62  # a face da viga que olha a porta: o cabo da frigideira fica encostado nela
    for x, r, cabo in ((5.5, 0.9, 0.74), (-5.3, 0.98, 0.56)):  # as frigideiras: o fundo escuro virado para a porta
        c = 11.52 - cabo - r
        k.ball("Cobre", COBRE, 0.15, pos=(x, 11.5, zf - 0.02), seg=6, rings=3, mat=METAL)  # o gancho
        k.tube("Cobre", COBRE, [(x, 11.5, zf - 0.1), (x, c + r * 0.96, zf - 0.02)], [0.08, 0.15], seg=5, mat=METAL)
        q = k.at((x, c, zf - 0.02), (-90, 0, 0))
        roda(q, "Cobre", COBRE, [(0.0, 0.0), (r * 0.78, 0.0), (r * 1.05, 0.36), (r * 0.93, 0.36), (r * 0.75, 0.1)], 12, mat=METAL)
        roda(q, "Viga", VIGA, [(r * 0.75, 0.1), (0.0, 0.1)], 12)
    x = 8.4  # o caldeirão
    k.wire("Viga", VIGA, [(x, y + 0.1, z), (x, y - 0.26, z)], 0.05, seg=3)
    q = k.at((x, y - 1.75, z))
    roda(q, "Cobre", COBRE, [(0.0, 0.0), (0.7, 0.06), (0.96, 0.5), (0.9, 1.05), (1.02, 1.16)], 10, mat=METAL)
    roda(q, "Viga", VIGA, [(1.02, 1.16), (0.0, 0.98)], 10)
    k.wire("Viga", VIGA, [(x - 0.9, y - 0.6, z), (x - 0.62, y - 0.26, z), (x + 0.62, y - 0.26, z), (x + 0.9, y - 0.6, z)], 0.06, seg=3)
    x = -8.6  # o rolo de massa
    for s in (-1, 1):
        k.wire("Viga", VIGA, [(x + s * 1.6, y - 0.7, z), (x, y + 0.1, z)], 0.045, seg=3)
    roda(k.at((x, y - 0.9, z), (0, 0, 90)), "Madeira", MADEIRA, [(0, -2.05), (0.2, -1.92), (0.15, -1.3), (0.42, -1.2), (0.42, 1.2), (0.15, 1.3), (0.2, 1.92), (0, 2.05)], 8)


FORNO, VITRINE = (7.6, 14.4, 23.1, 27), (-14.9, -7.1, 24.1, 27)
A = 34.0 / 26  # meia diagonal do losango: treze de parede a parede
ROSETA = (0.0, 7.4, 3.3)


def piso(k):
    """Ladrilho hidráulico: losangos claros no piso caramelo, com o quadradinho azul nas pontas, a barra azul na beira e a roseta na entrada.
    Cada camada fica pelo menos 0,02 acima da outra: mais juntas, piscam de longe."""
    k.faces("Piso", PISO, [[(-X, 0.03, Z0 - 0.4), (X, 0.03, Z0 - 0.4), (X, 0.03, Z1), (-X, 0.03, Z1)][::-1]])
    box = (-X + 0.75, X - 0.75, Z0 + 0.55, Z1 - 0.6)
    rx, rz, rr = ROSETA

    def some(x, z, r):
        """Debaixo de um móvel, do balcão, de um pedestal ou da roseta: ninguém vê."""
        if abs(x) + r < 4.4 and abs(z - BALCAO_D) + r < 1.6:
            return True
        if any(a + r < x < b - r and c + r < z < d - r for a, b, c, d in (FORNO, VITRINE)):
            return True
        return any(math.hypot(x - px, z - pz) + r < 1.75 for px, pz in ((-10.5, 9.5), (10.5, 9.5), (0, 20.5))) or math.hypot(x - rx, z - rz) + r * 0.7 < rr

    claros, pontas = [], []
    for i in range(-14, 15):
        for j in range(-2, 24):
            x, z = i * A, rz + (j - 6) * A
            if i % 2 == 0 and j % 2 == 0:
                g = A - 0.05
                q = clip([(x - g, z), (x, z - g), (x + g, z), (x, z + g)], box)
                if q and not some(x, z, A * 0.7):
                    claros.append(q)
            elif i % 2 == 0:
                g = 0.3
                if box[0] + g < x < box[1] - g and box[2] + g < z < box[3] - g and not some(x, z, g):
                    pontas.append([(x - g, z - g), (x + g, z - g), (x + g, z + g), (x - g, z + g)])
    for q in claros:
        k.flat("Piso2", PISO2, q, y=0.06)
    for q in pontas:
        k.flat("Azul", AZUL, q, y=0.09)
    x0, x1, z0, z1 = box
    k.faces("Azul", AZUL, [[(a, 0.09, c), (b, 0.09, c), (b, 0.09, d), (a, 0.09, d)][::-1] for a, b, c, d in
                           ((x0, x0 + 0.34, z0, z1), (x1 - 0.34, x1, z0, z1), (x0, x1, z1 - 0.34, z1), (x0, -5.2, z0, z0 + 0.34), (5.2, x1, z0, z0 + 0.34))])
    # a roseta, pintada como azulejo: o pão francês no meio de dois ramos de trigo
    c = k.at((rx, 0, rz))
    c.flat("Azul", AZUL, oval(rr, rr, 24), y=0.1)
    c.flat("Azulejo", BRANCO, oval(rr - 0.38, rr - 0.38, 22), y=0.125)
    for s in (-1, 1):
        for i in range(7):
            g = math.radians(-66 + 21 * i)
            px, pz = s * 2.2 * math.cos(g), 2.2 * math.sin(g)
            for lado in ((-1, 1) if i < 6 else (0,)):
                q = c.at((px + s * 0.17 * lado * math.cos(g), 0, pz + 0.17 * lado * math.sin(g)), (0, math.degrees(math.atan2(-s * math.sin(g), math.cos(g))) + s * lado * 26, 0))
                q.flat("Azul", AZUL, [(0, -0.3), (0.15, 0.02), (0, 0.4), (-0.15, 0.02)], y=0.15)
    c.flat("Crosta", CROSTA2, oval(1.42, 0.72, 12), y=0.15)
    c.flat("Crosta", CROSTA, oval(1.28, 0.6, 12), y=0.175)
    for x in (-0.6, 0.05, 0.7):
        c.flat("Miolo", MIOLO, [(x - 0.3, -0.26), (x - 0.12, -0.32), (x + 0.2, 0.26), (x + 0.02, 0.32)], y=0.2)


def farinha(k):
    """A farinha que caiu perto do forno e as pegadas do gato: ele passou por cima e foi dormir no cesto da prateleira."""
    rng = random.Random(8)
    for x, z, rx, rz, n in ((13.0, 20.4, 2.3, 1.3, 14), (10.4, 21.6, 0.5, 0.32, 7), (15.3, 17.0, 0.42, 0.28, 7)):
        k.at((x, 0, z)).flat("Azulejo", BRANCO, [((rx + rng.uniform(-0.2, 0.2) * rx) * math.cos(g), (rz + rng.uniform(-0.16, 0.16) * rz) * math.sin(g))
                                                 for g in (2 * math.pi * i / n for i in range(n))], y=0.13)
    caminho = [(10.9, 19.6), (9.6, 18.5), (8.4, 17.2), (7.5, 15.6), (7.0, 13.8), (6.8, 12.0), (7.0, 10.2), (7.5, 8.4), (8.6, 6.8), (10.1, 5.7), (11.9, 5.2), (13.7, 5.2), (15.3, 5.4)]
    for i, ((x, z), (x1, z1)) in enumerate(zip(caminho, caminho[1:])):
        d = math.atan2(x1 - x, z1 - z)
        s = 0.34 if i % 2 else -0.34
        q = k.at((x + s * math.cos(d), 0, z - s * math.sin(d)), (0, math.degrees(d), 0))
        q.flat("Azulejo", BRANCO, oval(0.31, 0.25, 6), y=0.135)
        for tx, tz in ((-0.32, 0.36), (0.0, 0.52), (0.32, 0.36)):
            q.flat("Azulejo", BRANCO, [(tx - 0.13, tz), (tx, tz - 0.15), (tx + 0.13, tz), (tx, tz + 0.17)], y=0.135)


def saco(k, alto, aberto):
    """Saco de farinha gordo, com a espiga na frente; aberto: a boca dobrada e a farinha."""
    c = [(1.0, 0.03), (1.2, 0.5), (1.13, 1.35), (0.92, alto - 0.3)]
    if aberto:
        roda(k, "Saco", CREME, c + [(1.1, alto - 0.2), (1.02, alto + 0.04), (0.8, alto - 0.04)], 10, sz=0.92)
        roda(k, "Pano", BRANCO, [(0.86, alto - 0.12), (0.55, alto + 0.22), (0.0, alto + 0.34)], 9, sz=0.92)
    else:
        roda(k, "Saco", CREME, c + [(0.3, alto + 0.05), (0.6, alto + 0.5), (0.0, alto + 0.44)], 10, sz=0.92)
        roda(k, "Azul", AZUL, [(0.36, alto - 0.08), (0.44, alto + 0.04), (0.38, alto + 0.17)], 8, sz=0.92)
    f = k.at((0, 0, 0))
    grao = [((0.0, 1.62), 0)] + [((s * 0.2, 0.82 + i * 0.3), -s * 32) for i in range(3) for s in (-1, 1)]
    for (x, y), g in grao:  # a espiga pintada
        q = f.at((x, y, 1.13 if y < 1.4 else 1.08), (-3, 0, g))
        q.decal("Azul", AZUL, [(0, -0.21), (0.13, 0), (0, 0.21), (-0.13, 0)])


def sacos(k):
    q = k.at((15.75, 0, 0), (0, -90, 0))  # +z do saco olha para o meio da sala (-x)
    saco(q.at((21.2, 0, 0), (0, 16, 0)), 2.75, False)
    saco(q.at((18.75, 0, 0.05), (0, -10, 0), 0.94), 2.3, True)
    q.at((18.6, 2.3, 0.0), (-22, 0, 24)).tube("Madeira", MADEIRA, [(0, 0, 0), (0, 0.95, 0)], 0.1, seg=5)  # o cabo da pazinha na farinha


def frente(k):
    """O lado de dentro da parede da rua: azulejo debaixo das vitrines, o reboco em volta e a madeira dos vãos."""
    f = parede(k, "frente")

    def tabua(x, y0, y1, w, z=0.34):  # uma tábua em pé, de quinas quebradas
        p = [(x - w / 2, 0.0), (x - w / 2, z - 0.1), (x - w / 2 + 0.1, z), (x + w / 2 - 0.1, z), (x + w / 2, z - 0.1), (x + w / 2, 0.0)]
        f.faces("Madeira", MADEIRA, [[(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)] for (xa, za), (xb, zb) in zip(p, p[1:])])

    for a, b in ((-X, -5.45), (5.45, X)):
        faixa(f, "Azul", AZUL, a, b, [(0.0, 0.24), (0.32, 0.24), (0.45, 0.1)])
        for j in range(2):
            ya, yb = 0.45 + j * 1.0, 0.45 + (j + 1) * 1.0
            faixa(f, "Azulejo", BRANCO, a, b, [(ya + 0.03, 0.02), (ya + 0.1, 0.12), (yb - 0.1, 0.12), (yb - 0.03, 0.02)])
            f.faces("Rejunte", REJUNTE, [[(u - 0.035, ya + 0.07, 0.132), (u + 0.035, ya + 0.07, 0.132), (u + 0.035, yb - 0.07, 0.132), (u - 0.035, yb - 0.07, 0.132)]
                                         for u in (a + (b - a) * (i + (0.75 if j else 0.25)) / 4 for i in range(4))])
        s = 1 if a > 0 else -1
        faixa(f, "Madeira", MADEIRA, a, b, [(2.45, 0.05), (2.5, 0.5), (2.62, 0.62), (2.86, 0.62), (2.98, 0.5), (2.98, 0.0)])  # o peitoril
        f.faces("Reboco", CREME, [[(p, 2.98, 0.04), (q, 2.98, 0.04), (q, 10.2, 0.04), (p, 10.2, 0.04)] for p, q in (sorted((s * 5.45, s * 6.6)), sorted((s * 16.4, s * X)))])
        tabua(s * 6.5, 2.95, 10.0, 0.5)
        tabua(s * 16.5, 2.95, 10.0, 0.5)
        tabua(s * 5.25, 0.0, 10.0, 0.5, 0.4)  # a ombreira da porta
    faixa(f, "Madeira", MADEIRA, -X, X, [(9.92, 0.0), (9.92, 0.32), (10.02, 0.42), (10.4, 0.42), (10.5, 0.32), (10.5, 0.0)])  # a verga
    f.faces("Reboco", CREME, [[(-X, 10.4, 0.04), (X, 10.4, 0.04), (X, H, 0.04), (-X, H, 0.04)]])


def sala():
    m = lp.Model("SalaPadaria", limit=int(SALA * DRAWN), view=(0.35, 0.4, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m)
    paredes(k)
    arco_do_forno(k)
    pa(k)
    prateleira(k)
    paes(k)
    teto(k)
    panelas(k)
    piso(k)
    farinha(k)
    sacos(k)
    frente(k)
    m.pivot()
    return m


# ---------------------------------------------------------------------------- o balcão

def volta(k, label, color, contorno, perfil, abre=None, mat=""):
    """Um perfil [(recuo, y)...], de baixo para cima, corrido em volta de um contorno (x, z) fechado; abre(x, z): os lados que não se desenham."""
    c = ccw(contorno)
    n = len(c)
    fora = []
    for i in range(n):  # a normal de cada canto, para fora
        a, b, d = lp.Vector(c[i - 1]), lp.Vector(c[i]), lp.Vector(c[(i + 1) % n])
        e0, e1 = (b - a).normalized(), (d - b).normalized()
        v = lp.Vector((e0.y + e1.y, -(e0.x + e1.x)))
        v.normalize()
        fora.append(v / max(0.4, v.dot(lp.Vector((e0.y, -e0.x)))))
    loops = []
    for i in range(n):
        j = (i + 1) % n
        if abre and abre((c[i][0] + c[j][0]) / 2, (c[i][1] + c[j][1]) / 2):
            continue
        for (ra, ya), (rb, yb) in zip(perfil, perfil[1:]):
            p = lambda q, r, y: (c[q][0] - fora[q].x * r, y, c[q][1] - fora[q].y * r)  # noqa: E731
            loops.append([p(j, ra, ya), p(i, ra, ya), p(i, rb, yb), p(j, rb, yb)])
    k.faces(label, color, loops, mat)


def canto_vivo(cantos, raios, passos):
    """Contorno de cantos redondos, com mais passos nos da frente do que nos de trás."""
    out = []
    for i, p in enumerate(cantos):
        n = soft(cantos, [r if j == i else 0 for j, r in enumerate(raios)], passos[i])
        out += n[i:i + passos[i] + 1]
    return out


def balanca(k):
    """A balança antiga de dois pratos, de latão: o pãozinho pesa mais que os pesos."""
    roda(k, "Viga", VIGA, [(0.86, 0.0), (0.84, 0.14), (0.5, 0.26), (0.0, 0.27)], 11, sz=0.85)
    roda(k, "Latao", LATAO, [(0.44, 0.24), (0.12, 0.6), (0.1, 1.9), (0.2, 2.02), (0.0, 2.26)], 6, mat=METAL)
    t = math.radians(8)
    ponta = {s: (s * 1.14 * math.cos(t), 1.92 - s * 1.14 * math.sin(t), 0.0) for s in (-1, 1)}
    k.tube("Latao", LATAO, [ponta[-1], (0, 1.98, 0), ponta[1]], [0.07, 0.12, 0.07], seg=5, mat=METAL)
    for s, p in ponta.items():
        y = p[1] - 1.05
        roda(k.at((p[0], y, 0)), "Latao", LATAO, [(0.0, -0.16), (0.42, -0.1), (0.63, 0.08), (0.0, -0.05)], 9, mat=METAL)
        for g in (30, 150, 270):
            k.wire("Latao", LATAO, [(p[0] + 0.57 * math.cos(math.radians(g)), y + 0.06, 0.57 * math.sin(math.radians(g))), (p[0], p[1], 0)], 0.024, seg=3, mat=METAL)
    d = ponta[1]
    redondo(k.at((d[0], d[1] - 1.1, 0), (0, 20, 0)), 0.38, seg=8, arco=dict(a0=0, a1=360))
    e = ponta[-1]
    for x, r, h in ((-0.18, 0.21, 0.36), (0.22, 0.15, 0.26)):
        roda(k.at((e[0] + x, e[1] - 1.12, 0.05)), "Cobre", COBRE, [(r, 0.0), (r, h), (0.0, h + 0.16)], 7, mat=METAL)


def pao_ladrao(k):
    """O pão francês de máscara: comprido, com a pestana aberta em cima e as pontas do nó de um lado."""
    sx, sy, sz = 1.02, 0.46, 0.46

    def p(g, a, folga=1.0):  # um ponto da casca: g graus para o lado, a graus para cima
        g, a = math.radians(g), math.radians(a)
        return (sx * math.sin(g) * math.cos(a) * folga, sy * math.sin(a) * folga, sz * math.cos(g) * math.cos(a) * folga)

    def fita(label, cor, gs, a0, a1, folga):
        k.faces(label, cor, [[p(g, a0(i), folga), p(h, a0(i + 1), folga), p(h, a1(i + 1), folga), p(g, a1(i), folga)] for i, (g, h) in enumerate(zip(gs, gs[1:]))])

    k.ball("Crosta", CROSTA, 1.0, scale=(sx, sy, sz), seg=11, rings=6)
    n = 5
    abre = lambda i: math.sin(math.pi * i / n)  # noqa: E731  a pestana é larga no meio e fecha nas pontas
    gs = [-62 + 124 * i / n for i in range(n + 1)]
    fita("Miolo", MIOLO, gs, lambda i: 52 - 9 * abre(i), lambda i: 52 + 18 * abre(i), 1.05)
    fita("Crosta", CROSTA2, gs, lambda i: 48 - 12 * abre(i), lambda i: 52 - 9 * abre(i), 1.08)
    for a0, a1 in ((-14, 7), (7, 27)):
        fita("Mascara", MASCARA, [-100, -72, -44, -15, 15, 44, 72, 100], lambda i: a0, lambda i: a1, 1.07)  # noqa: B023
    for s in (-1, 1):
        x, y, z = p(23 * s, 7, 1.1)
        q = k.at((x, y, z), (-6, s * 16, 0))
        q.decal("Azulejo", BRANCO, oval(0.135, 0.115, 9), z=0.012)
        q.decal("Mascara", MASCARA, oval(0.06, 0.07, 7, cx=0.045), z=0.024)
    k.faces("Mascara", MASCARA, [[(1.0, 0.1, 0.02), (1.36, -0.02, 0.04), (1.32, 0.26, 0.0)], [(1.0, 0.04, 0.02), (1.24, -0.24, 0.06), (1.36, -0.04, 0.05)]])


def mesao():
    m = lp.Model("MesaoPadaria", limit=int(MESAO * DRAWN), view=(0.35, 0.5, -1.0), sharp=lp.ORGANIC_ANGLE)
    k = Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # +z olha a rua: a frente do balcão
    planta = canto_vivo([(-4.9, -1.5), (4.9, -1.5), (4.9, 1.86), (-4.9, 1.86)], (0.45, 0.45, 1.25, 1.25), (1, 1, 3, 3))
    volta(k, "Azul", AZUL, planta, [(0.22, 0.0), (0.22, 0.34)])
    volta(k, "Madeira", MADEIRA, planta, [(0.24, 0.32), (0.04, 0.44), (0.0, 1.02), (0.1, 1.2), (0.36, 1.24)])
    # os painéis da frente, com a espiga entalhada
    for x, w in ((-2.7, 2.2), (0.0, 2.6), (2.7, 2.2)):
        lump(k, "Palha", PALHA, x - w / 2, x + w / 2, 0.5, 1.06, 1.86, 1.95, 0.12)
        for i in range(-1, 2):
            for s in (-1, 1):
                k.at((x + i * 0.42, 0.78 + s * 0.11, 1.965), (0, 0, 90 + s * 40), 1.35).decal("Madeira", MADEIRA, [(0, -0.15), (0.075, 0), (0, 0.15), (-0.075, 0)])
    # as costas e os lados da parte de cima, e a cuba clara da vitrine
    volta(k, "Madeira", MADEIRA, planta, [(0.0, 1.0), (0.0, 2.85)], abre=lambda x, z: z > 0.45)
    k.faces("Miolo", MIOLO, [[(-4.6, 1.24, 1.84), (4.6, 1.24, 1.84), (4.6, 1.24, 0.3), (-4.6, 1.24, 0.3)], [(-4.6, 1.24, 0.3), (4.6, 1.24, 0.3), (4.6, 2.8, 0.3), (-4.6, 2.8, 0.3)]])
    perfil = [(1.82, 1.24), (1.9, 1.75), (1.8, 2.3), (1.5, 2.72), (1.3, 2.8)]  # (z, y) do vidro curvo
    k.faces("Vidro", VIDRO, [[(-4.45, ya, za), (4.45, ya, za), (4.45, yb, zb), (-4.45, yb, zb)] for (za, ya), (zb, yb) in zip(perfil, perfil[1:])], GLASS)
    for s in (-1, 1):  # as cabeceiras redondas
        lado = [(0.3, 1.1), (1.86, 1.1), *perfil[1:4], (1.25, 2.86), (0.3, 2.86)]
        c = (0.95, 2.0)
        dentro = [(c[0] + (z - c[0]) * 0.9, c[1] + (y - c[1]) * 0.9) for z, y in lado]
        xs = [(s * 4.84, dentro), (s * 4.74, lado), (s * 4.44, lado)]
        k.faces("Madeira", MADEIRA, [[(xs[0][0], y, z) for z, y in dentro][::s], [(xs[2][0], y, z) for z, y in lado][::-s]][::1]
                + [[(xa, pa_[i][1], pa_[i][0]), (xb, pb[i][1], pb[i][0]), (xb, pb[i + 1][1], pb[i + 1][0]), (xa, pa_[i + 1][1], pa_[i + 1][0])][::s] for (xa, pa_), (xb, pb) in zip(xs, xs[1:]) for i in range(6)])
        k.faces("Latao", LATAO, [[(s * 1.5 - 0.06, ya, za + 0.02), (s * 1.5 + 0.06, ya, za + 0.02), (s * 1.5 + 0.06, yb, zb + 0.02), (s * 1.5 - 0.06, yb, zb + 0.02)] for (za, ya), (zb, yb) in zip(perfil, perfil[1:])], METAL)
    k.slab("Madeira", MADEIRA, canto_vivo([(-5.25, -1.6), (5.25, -1.6), (5.25, 1.72), (-5.25, 1.72)], (0.5, 0.5, 1.1, 1.1), (1, 1, 4, 4)), 0.42, pos=(0, 2.99, 0), plane="XZ", r=0.15)
    # a vitrine: pão de queijo, bolo de chocolate com morango e bolo de fubá
    rng = random.Random(3)
    for i, (x, z, y) in enumerate(((-3.8, 1.2, 0), (-2.95, 1.28, 0), (-2.1, 1.2, 0), (-3.4, 0.82, 0.52), (-2.5, 0.84, 0.52))):
        r = 0.46 + rng.uniform(-0.02, 0.03)
        roda(k.at((x, 1.25 + y, z)), "Crosta", CROSTA if i % 2 else PALHA, [(r * 0.8, 0.0), (r, r * 0.45), (r * 0.72, r * 0.95), (0.0, r * 1.18)], 6, **FRENTE)
    c = k.at((0.0, 1.25, 1.05))
    roda(c, "Chocolate", CHOCOLATE, [(1.02, 0.0), (1.05, 0.62), (0.88, 0.84), (0.0, 0.88)], 9, sz=0.72, **FRENTE)
    roda(c, "Pano", BRANCO, [(1.07, 0.24), (1.08, 0.42)], 9, sz=0.72, **FRENTE)
    for i in range(5):
        g = math.radians(180 * i / 4)
        roda(c.at((0.68 * math.cos(g), 0.8, 0.42 * math.sin(g))), "Vermelho", VERMELHO, [(0.13, 0.0), (0.18, 0.13), (0.0, 0.38)], 4, **FRENTE)
    f = k.at((2.95, 1.25, 1.05))
    roda(f, "Crosta", CROSTA, [(1.05, 0.0), (1.14, 0.34), (0.98, 0.6)], 9, sz=0.7, **FRENTE)
    roda(f, "Pano", BRANCO, [(1.06, 0.5), (0.86, 0.78), (0.5, 0.8), (0.3, 0.5)], 11, sz=0.7)
    # em cima: a balança de um lado, o cesto do pão ladrão do outro
    balanca(k.at((3.35, 3.2, -0.1), (0, -14, 0), 0.98))
    q = k.at((-3.35, 3.2, 0.05), (0, 12, 0))
    cesto(q, 1.28, 0.98, 0.62, seg=12, forro=AZUL, arco=dict(a0=0, a1=360))
    q.flat("Viga", VIGA, oval(1.2, 0.92, 10), y=0.5)
    for x, z, y, g, t in ((-0.7, -0.3, 0.52, 25, 14), (0.72, -0.34, 0.5, -30, -14), (-0.02, -0.55, 0.58, 85, 0)):
        roda(q.at((x, y, z), (0, g, t)), "Crosta", CROSTA2 if g > 0 else CROSTA, [(0.98, 0.0), (0.72, 0.62), (0.0, 0.86)], 8, sx=0.62, sz=0.42)
    pao_ladrao(q.at((0.0, 1.14, 0.2), (0, 0, 5), 1.08))
    m.pivot()
    return m


# ---------------------------------------------------------------------------- o ventilador

HELICE = (0.0, 9.9, 11.4)  # debaixo da segunda viga, acima da câmera de quem está no balcão


def vivo():
    m = lp.Model("VivoPadaria", limit=int(VIVO * DRAWN), view=(0.5, -0.5, -1.0), sharp=lp.ORGANIC_ANGLE)
    m.spin("Helice", HELICE, (0.0, 1.0, 0.0))
    k = Kit(m).at(HELICE)
    roda(k, "Helice", LATAO, [(0.4, -0.42), (0.62, -0.34), (0.9, -0.14), (0.9, 0.24), (0.5, 0.46), (0.13, 0.55), (0.13, 1.15)], 12, mat=METAL)
    roda(k, "Helice", LUZ, [(0.0, -0.98), (0.36, -0.88), (0.54, -0.62), (0.4, -0.38)], 12, mat=NEON)
    folha = soft([(1.35, -0.34), (4.3, -0.62), (4.3, 0.62), (1.35, 0.34)], [0.2, 0.55, 0.55, 0.2], 3)
    for i in range(4):
        q = k.at((0, 0, 0), (0, 90 * i + 20, 0)).at((0, 0.02, 0), (13, 0, 0))
        q.slab("Helice", MADEIRA, folha, 0.14, plane="XZ", r=0.045)
        q.slab("Helice", LATAO, soft([(0.7, -0.16), (1.9, -0.24), (1.9, 0.24), (0.7, 0.16)], 0.1, 1), 0.1, pos=(0, -0.1, 0), plane="XZ", mat=METAL)
    m.pivot()
    return m


def build():
    return [sala(), mesao(), vivo()]


if __name__ == "__main__":
    lp.run(build)
