"""A Praça do mês (Config.PlazaMonth), os modelos de cada tema, com a peça Pivot na origem, no chão, e o jeito redondo e gordinho do Natal.py.
Carnaval:
  TrioEletrico          o palco do tema, no lugar do chafariz da praça (no frame do pé dele: a base redonda de diâmetro 22, topo liso em y = 1, por
                        cima da colisão dele; tudo dentro do raio 11). Um caminhãozinho gordo "roubado", com a cabine para +X (a avenida), virado palco:
                        as caixas de som empilhadas, o globo de moedas mascarado com a coroa de penas no alto do mastro e a banda dos bichos. O lado do
                        público é o +Z (o disco de nascer): é ali, em cima da base, que fica a capivara do surdo, quem dá o presente. O que se
                        mexe tem rótulo próprio e um ponto (spin_axes no models.json; o Config.PlazaMonth diz quanto e em que batida):
                          Globo (o globo com a máscara e as penas), Pombo (inteiro), GatoBraco, CapivaraBraco e CapivaraCabeca balançam;
                          CaixaF e CaixaT (os cones do lado do público e do outro) pulsam. LuzA e LuzB: as lâmpadas, que a tela alterna
  GiganteLadrao         o boneco gigante de Olinda de ladrão, de braços moles, com o saco de dinheiro
  GigantePolicial       o boneco gigante de Olinda de policial, de bigode e apito
  Serpentina            o rolo de serpentina no alto de um poste de jardim, com as pontas enroladas caindo
  MascaraPenas          a máscara de penas para usar (o prêmio do 3º dia): a Pivot é o centro da cabeça do R15 (Shared/Costume)
A frente dos bonecos e da máscara é o -Z.

Rodar: python3 avenida/art/blender/build_all.py PracaMes"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
import Natal as n  # noqa: E402
from CarroForte import shape_puff  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Natal import Quadro, casca, mascara, olho, pelo, roda, rolo, volta  # noqa: E402

# como desenhado; depois do alívio (hidden.py e simplify.py) o trio fica em 12.000, os bonecos em 1.500 e a máscara em 600 (test_praca_mes)
LIMITES = {"TrioEletrico": 14000, "GiganteLadrao": 1700, "GigantePolicial": 1900, "Serpentina": 500, "MascaraPenas": 600}
NEON = "Neon"

ROSA, ROSA2 = C("F23D7F"), C("C9235F")
AMARELO, OURO2 = C("FFC83D"), C("F0A020")
TURQUESA, ROXO, ROXO2 = C("2EC4D6"), C("6B3FD6"), C("48289E")
VERDE, LARANJA = C("34C26B"), C("FF8A2A")
PRETO, PRETO2, BRANCO, CREME = C("23252F"), C("3A3E4E"), C("FFFFFF"), C("FFF3DC")
PNEU, PRATA = C("2B2D3A"), C("C6D0DA")
CAPI, CAPI2 = C("B57A48"), C("7C4B2C")
PENAS = (ROSA, AMARELO, TURQUESA, ROXO, VERDE, LARANJA)


class Peca(n.Enfeite):
    """O Enfeite do Natal (a sombra lisa atravessa a emenda das cores), com os limites daqui."""

    def __init__(self, name, view):
        super().__init__(name, view)
        self.limit = LIMITES[name]


# ---------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------

def shape_casulo(bm, aneis, ponta0=None, ponta1=None, tampa0=False, tampa1=False):
    """Uma casca por anéis de pontos (cada um dá a volta), fechada em ponta ou em tampa, virada para fora seja qual for a ordem."""
    vs = [[bm.verts.new(p) for p in anel] for anel in aneis]
    m = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((a[i], a[j], b[j], b[i]))
    for ponta, anel, inverte in ((ponta0, vs[0], True), (ponta1, vs[-1], False)):
        if ponta is not None:
            p = bm.verts.new(ponta)
            for i in range(m):
                j = (i + 1) % m
                bm.faces.new((anel[j], anel[i], p) if inverte else (anel[i], anel[j], p))
    if tampa0:
        bm.faces.new(list(reversed(vs[0])))
    if tampa1:
        bm.faces.new(vs[-1])
    bm.normal_update()
    meio = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    if sum((f.calc_center_median() - meio).dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
        lp.bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def gomo(q, label, color, secoes, seg=12, quadrado=3.0, ponta0=None, ponta1=None, tampa0=False, tampa1=False, giro=0.0):
    """Um bloco macio ao longo do Z: secoes [(z, x, y, meia largura, meia altura)], cada uma uma elipse quadrada (2 é redonda, 4 quase caixa)."""
    aneis = []
    for z, cx, cy, hx, hy in secoes:
        anel = []
        for a in volta(seg, giro):
            c, s = math.cos(a), math.sin(a)
            anel.append((cx + hx * math.copysign(abs(c) ** (2 / quadrado), c), cy + hy * math.copysign(abs(s) ** (2 / quadrado), s), z))
        aneis.append(anel)
    q.forma(label, color, shape_casulo, aneis=aneis, ponta0=ponta0, ponta1=ponta1, tampa0=tampa0, tampa1=tampa1)


def fofa(q, label, color, lo, hi, r, cuts=(1, 1, 1), **kw):
    """A caixa fofa do carro-forte (sem o fundo): cantos de raio r."""
    q.m.add(label, color, shape_puff, q.t, box=(lo, hi), r=r, cuts=cuts, **kw)


def caixote(q, label, color, lo, hi, r, seg=2):
    """Uma caixa de cantos e beiradas redondos (raio r)."""
    q.m.add(label, color, lp.shape_box, q.t @ lp.place(tuple((a + b) / 2 for a, b in zip(lo, hi))), size=tuple(b - a for a, b in zip(lo, hi)), bevel=r, segments=seg)


def pena(q, label, cor, base, rumo, frente, comp, larg, curva=0.12, olho_cor=None, miolo=True):
    """Uma pena gorda: folha comprida de meio alto (a haste), saindo de `base` para `rumo`, com a cara para `frente`, e a ponta caindo para trás.
    olho_cor: a gota de outra cor perto da ponta, dos dois lados."""
    u = Vector(rumo).normalized()
    f = Vector(frente)
    f = (f - u * f.dot(u)).normalized()
    lado = u.cross(f)
    b = Vector(base)

    def folha(cor_, t0, t1, forma, grossa):
        aneis = []
        for t, w in forma:
            s = t0 + (t1 - t0) * t
            p = b + u * comp * s - f * comp * curva * s * s
            aneis.append([tuple(p + v) for v in (lado * larg * w, f * grossa * w, -lado * larg * w, -f * grossa * w)])
        p = b + u * comp * t1 - f * comp * curva * t1 * t1
        q.forma(label, cor_, shape_casulo, aneis=aneis, ponta1=tuple(p), ponta0=None if t0 == 0 else tuple(b + u * comp * t0 - f * comp * curva * t0 * t0))
    folha(cor, 0, 1, [(0.0, 0.17), (0.32, 0.36), (0.66, 0.5), (0.86, 0.42), (0.96, 0.22)] if miolo else [(0.0, 0.2), (0.6, 0.5), (0.85, 0.42), (0.96, 0.2)], 0.17 * larg)
    if olho_cor:
        folha(olho_cor, 0.6, 0.93, [(0.34, 0.24), (0.74, 0.31)], 0.34 * larg)


def cone_som(q, label, cor, r):
    """O alto-falante olhando para -Z: o aro gordo, o cone fundo e a bolota do meio."""
    seg = 12 if r > 1 else 10
    q.torno(label, cor, [(r, -0.05), (r * 0.95, 0.26), (r * 0.78, 0.2)], rot=(-90, 0, 0), seg=seg, topo=False)
    q.torno(label, PRETO, [(r * 0.8, 0.22), (r * 0.34, 0.02)], rot=(-90, 0, 0), seg=seg, topo=False)
    q.dome(label, PRATA, r * 0.4, r * 0.26, rot=(-90, 0, 0), pos=(0, 0, 0.0), segments=6, rings=2)


# ---------------------------------------------------------------------------
# o trio elétrico
# ---------------------------------------------------------------------------

RAIO, TOPO = 11.0, 1.0  # a base: o raio da colisão do chafariz e a altura dela
DECK = 5.75  # o chão do palco, em cima do caminhão
GLOBO = (0.0, 12.2, 0.0)  # o meio do globo de moedas
R_GLOBO = 2.6
VIRA = 20  # o globo olha para o público e um pouco para a avenida


def calcadao(q):
    """A base redonda: o calçadão de ondas pretas e brancas, a beirada amarela e as lâmpadas."""
    q.torno("Palco", ROXO, [(10.85, 0.0), (11.0, 0.8)], seg=36, topo=False)
    q.torno("Palco", AMARELO, [(11.02, 0.66), (11.04, 0.94), (10.55, 1.05)], seg=36, topo=False)
    q.torno("Calcada", CREME, [(10.7, TOPO)], seg=36)
    r = 10.5
    passos = 30
    for z in (-9.3, -6.9, 5.1, 7.5, 9.6):
        cima, baixo = [], []
        for i in range(passos + 1):
            x = -r + 2 * r * i / passos
            limite = math.sqrt(max(r * r - x * x, 0))
            meio = z + 0.5 * math.sin(2 * math.pi * x / 4.6)
            for lista, d in ((cima, 0.52 + 0.16 * math.cos(2 * math.pi * x / 4.6)), (baixo, -0.52 + 0.16 * math.cos(2 * math.pi * x / 4.6))):
                lista.append((x, TOPO + 0.05, max(min(meio + d, limite), -limite)))
        dentro = [i for i in range(passos + 1) if abs(cima[i][2] - baixo[i][2]) > 1e-3]
        a, b = max(dentro[0] - 1, 0), min(dentro[-1] + 1, passos)
        q.forma("Onda", PRETO2, k.shape_grade, linhas=[cima[a:b + 1], baixo[a:b + 1]], para=(0, 1, 0))
    for i in range(16):
        a = math.radians(11.25 + 22.5 * i)
        q.torno(("LuzA", "LuzB")[i % 2], (BRILHO_A, BRILHO_B)[i % 2], [(0.36, -0.22), (0.2, 0.24)], pos=roda(10.93, 0.36, a), rot=(0, math.degrees(a), -90), seg=6, material=NEON)


BRILHO_A, BRILHO_B = C("FFE27A"), C("FF7FB2")
CARRO = ((-3.8, 1.75, -4.0), (3.8, 5.6, 9.4))
CAPO = ((-3.45, 1.7, -10.3), (3.45, 5.5, -3.9))
R_CAPO, BARRIGA = 1.25, 0.04
RODA = 1.4
EIXOS = (-6.9, 5.8)


def lado_do_carro(y, fora):
    (x, y0, _), (_, y1, _) = (CARRO[1][0], CARRO[0][1], 0), (0, CARRO[1][1], 0)
    meio, meia = (y0 + y1) / 2, (y1 - y0) / 2
    return x * (1 + BARRIGA * (1 - ((y - meio) / meia) ** 2)) + fora


def frente_do_capo(s, y, fora):
    """O ponto da casca do capô na altura y: s vai de -1 (o lado de -X, atrás) a 1 (o lado de +X, atrás), passando pela frente em 0."""
    lo, hi = CAPO
    meio, meia = (lo[1] + hi[1]) / 2, (hi[1] - lo[1]) / 2
    d = max(y - (hi[1] - R_CAPO), 0)
    entra = R_CAPO - math.sqrt(max(R_CAPO ** 2 - d * d, 0))
    x, z = hi[0] * (1 + BARRIGA * (1 - ((y - meio) / meia) ** 2)) - entra + fora, -lo[2] - entra + fora
    r = R_CAPO + fora - entra * 0.5
    reto, atras, arco = x - r, 3.6 - r, math.pi / 2 * r
    total = reto + arco + atras
    t = abs(s) * total
    if t < reto:
        px, pz = t, z
    elif t < reto + arco:
        a = (t - reto) / r
        px, pz = reto + r * math.sin(a), z - r + r * math.cos(a)
    else:
        px, pz = x, z - r - (t - reto - arco)
    return (math.copysign(px, s) if s else 0.0, y, -pz)


def anel_reto(x, z0, z1, r, y, passos=2):
    return [(a, y, b) for a, b in lp.rounded_outline([(-x, z0), (x, z0), (x, z1), (-x, z1)], r, passos)]


def caminhao(m):
    """O caminhãozinho gordo, desenhado com a frente para -Z e virado para a avenida."""
    q = Quadro(m, rot=(0, -90, 0))
    fofa(q, "Lataria", ROSA, *CARRO, 0.8, cuts=(1, 1, 3), belly=BARRIGA)
    fofa(q, "Lataria", ROSA, *CAPO, R_CAPO, cuts=(2, 1, 1), belly=BARRIGA)
    # o chão do palco e o parapeito gordo em volta
    m.add("Tablado", ROXO2, lp.shape_box, q.t @ lp.place((0, 5.6, 2.8)), size=(6.6, 0.3, 12.4), bevel=0.1)
    beira = [(x, 5.72, z) for x, z in lp.rounded_outline([(-3.62, -3.7), (3.62, -3.7), (3.62, 9.2), (-3.62, 9.2)], 0.85, 2)]
    m.add("Friso", AMARELO, lp.shape_loop, q.t, points=beira, radius=0.3, normal=(0, 1, 0), segments=5)
    # as duas ondas pintadas de cada lado
    for s in (-1, 1):
        for cor, y0, larg in ((AMARELO, 4.05, 0.25), (TURQUESA, 3.45, 0.25)):
            linhas = []
            for d in (-larg, larg):
                linha = []
                for i in range(16):
                    z = -3.3 + 12.0 * i / 15
                    y = y0 + 0.42 * math.sin(z * 1.05 + 0.6) + d
                    linha.append((s * lado_do_carro(y, 0.035), y, z))
                linhas.append(linha)
            q.forma("Onda", cor, k.shape_grade, linhas=linhas, para=(s, 0, 0))
    # as rodas: pneu gordo, calota creme e a estrela
    for z in EIXOS:
        arco = [(0, 2.4 + 1.78 * math.sin(a), 1.78 * math.cos(a)) for a in (math.pi * i / 8 for i in range(9))]
        for s in (-1, 1):
            m.add("Paralama", TURQUESA, lp.shape_sweep, q.t @ lp.place((s * 3.4, 0, z), (0, 0, 0), (2.3, 1, 1)), points=arco, radius=0.34, segments=5)
            r = q.quadro((s * 3.42, 2.4, z), rot=(0, 0, -90 * s))
            r.torno("Pneu", PNEU, [(RODA - 0.04, -0.55), (RODA, 0.34), (RODA - 0.2, 0.62), (0.8, 0.62)], seg=12, topo=False)
            r.torno("Calota", CREME, [(0.92, 0.55), (0.78, 0.7), (0, 0.7)], seg=11)
            r.forma("Friso", AMARELO, k.shape_placa, pos=(0, 0.69, 0), rot=(-90, 0, 0), contorno=k.estrela(0.6, 0.27), fundo=0.12, costas=False)
    traseira(q)
    cabine(m, q)


def traseira(q):
    """O que quem vem das bases vê: a moeda gigante no lugar do estepe, as lanternas e o para-choque."""
    z = CARRO[1][2]
    e = q.quadro((0, 3.75, z - 0.02), rot=(0, 180, 0))
    e.torno("Friso", AMARELO, [(1.35, 0.0), (1.35, 0.24), (1.18, 0.36), (1.02, 0.26)], rot=(-90, 0, 0), seg=14, topo=False)
    e.torno("Friso2", OURO2, [(1.04, 0.27), (0, 0.27)], rot=(-90, 0, 0), seg=14)
    n.cifrao(e.quadro((0, 0, -0.27)), "Friso", AMARELO, 1.35, lambda x, y: 0.0, larg=0.2, plano=True)
    for s in (-1, 1):
        q.torno("Lanterna", C("E8303E"), [(0.42, -0.05), (0.38, 0.14), (0, 0.24)], pos=(2.75 * s, 3.1, z), rot=(90, 0, 0), seg=9)
    rolo(q, "Parachoque", PRATA, [(-3.3, 1.95, z - 0.45, 0.16), (-3.05, 1.95, z - 0.1, 0.3), (-2.5, 1.95, z + 0.1, 0.34), (2.5, 1.95, z + 0.1, 0.34), (3.05, 1.95, z - 0.1, 0.3), (3.3, 1.95, z - 0.45, 0.16)], 6, tampas=True)


def cabine(m, q):
    vidro = [anel_reto(3.12, -9.2, -4.1, 1.0, 5.0), anel_reto(2.78, -8.35, -4.1, 0.85, 8.1)]
    q.forma("Vidro2", C("28346A"), shape_casulo, aneis=vidro)
    for s in (-1, 1):
        for (x0, z0), (x1, z1) in (((2.95, -8.85), (2.6, -8.05)), ((3.12, -4.6), (2.78, -4.6))):
            rolo(q, "Lataria", ROSA, [(s * x0, 5.0, z0, 0.3), (s * x1, 8.0, z1, 0.26)], 6)
        # o brilho do vidro da porta
        q.forma("Brilho", C("8FE3FF"), k.shape_grade, linhas=[[(s * 3.1, 5.6, -6.9), (s * 3.1, 5.6, -6.4)], [(s * 2.86, 7.5, -6.1), (s * 2.86, 7.5, -5.6)]], para=(s, 0, 0))
        # o retrovisor
        rolo(q, "Friso", AMARELO, [(s * 3.0, 5.7, -8.9, 0.1), (s * 3.75, 6.0, -9.1, 0.1)], 5)
        q.sphere("Friso", AMARELO, 0.45, pos=(s * 3.95, 6.25, -9.1), scale=(0.75, 1.15, 0.5), segments=8, rings=4)
    for x in (-1.5, -0.9):
        q.forma("Brilho", C("8FE3FF"), k.shape_grade, linhas=[[(x, 5.7, -9.08), (x + 0.38, 5.7, -9.08)], [(x + 0.8, 7.6, -8.58), (x + 1.18, 7.6, -8.58)]], para=(0, 0, -1))
    caixote(q, "Teto", TURQUESA, (-3.2, 7.75, -9.15), (3.2, 9.0, -3.8), 0.55)
    # a cara: a máscara de ladrão no capô, os faróis de olhos e a grade de sorriso com o dente de ouro
    n_ = 26
    linhas = []
    for t, fora in ((0, -0.05), (0.08, 0.1), (0.92, 0.1), (1, -0.05)):
        linha = []
        for i in range(n_ + 1):
            s = 1 - 2 * i / n_
            meia = 0.86 * (1 - max(abs(s) - 0.5, 0) / 0.5 * 0.82) - 0.24 * math.exp(-(s / 0.06) ** 2)
            meio = 3.95 + 0.25 * max(abs(s) - 0.4, 0)
            linha.append(frente_do_capo(s, meio - meia + 2 * meia * t, fora))
        linhas.append(linha)
    q.grade("Mascara", PRETO, linhas)
    for s in (-1, 1):
        c, h = (1.42 * s, 3.98, -9.25), (1.2, 1.2, 1.2)
        q.torno("Friso", AMARELO, [(1.02, 0.0), (0.98, 0.24), (0.76, 0.26)], pos=(1.42 * s, 3.98, -10.28), rot=(-90, 0, 0), seg=14, topo=False)
        olho(q, c, h, 0, 0, 0.8, em_pe=1.0, olhar=(0.22, 0.05), saltado=0.34, seg=13)
    boca = lp.rounded_outline([(-1.75, 1.95), (1.75, 1.95), (1.5, 2.95), (-1.5, 2.95)], 0.4, 3)
    q.forma("Mascara", PRETO, k.shape_placa, pos=(0, 0, -10.25), rot=(0, 180, 0), contorno=boca, fundo=0.16, costas=False)
    for i in range(6):
        x = -1.22 + 0.488 * i
        q.forma("Dente", AMARELO if i == 4 else BRANCO, k.shape_placa, pos=(x, 2.46, -10.38), rot=(0, 180, 0),
                contorno=lp.rounded_outline([(-0.21, -0.34), (0.21, -0.34), (0.21, 0.34), (-0.21, 0.34)], 0.12, 1), fundo=0.13, afina=0.86, costas=False)
    rolo(q, "Parachoque", PRATA, [(-3.72, 1.76, -8.2, 0.16), (-3.68, 1.75, -8.5, 0.32), (-3.3, 1.72, -9.65, 0.4), (-2.1, 1.7, -10.4, 0.42), (2.1, 1.7, -10.4, 0.42), (3.3, 1.72, -9.65, 0.4), (3.68, 1.75, -8.5, 0.32), (3.72, 1.76, -8.2, 0.16)], 6, tampas=True)


def caixa_de_som(q, rot_frente, w, h, d, cor, fundo, cones):
    """Uma caixa de som gorda em pé na origem do quadro, com a frente para -Z e os cones dos dois lados. cones: (x, y, raio, cor do aro)."""
    caixote(q, "Caixa", cor, (-w / 2, 0, -d / 2), (w / 2, h, d / 2), 0.4)
    for label, giro in (("CaixaF", 0), ("CaixaT", 180)):
        f = q.quadro(rot=(0, giro, 0))
        placa = lp.rounded_outline([(-w / 2 + 0.28, 0.26), (w / 2 - 0.28, 0.26), (w / 2 - 0.28, h - 0.28), (-w / 2 + 0.28, h - 0.28)], 0.34, 1)
        f.forma("Frente", fundo, k.shape_placa, pos=(0, 0, -d / 2 + 0.04), rot=(0, 180, 0), contorno=placa, fundo=0.1, costas=False)
        for x, y, r, aro in cones:
            cone_som(f.quadro((x if giro == 0 else -x, y, -d / 2 - 0.06)), label, aro, r)


def barras(q, altos, larg=0.5, vao=0.24):
    """As barrinhas coloridas do som, em pé na origem, com a cara para -Z."""
    x0 = -(len(altos) - 1) * (larg + vao) / 2
    for i, alto in enumerate(altos):
        x, cor = x0 + i * (larg + vao), (AMARELO, ROSA, TURQUESA)[i % 3]
        c = [(x - larg / 2, 0), (x + larg / 2, 0), (x + larg / 2, alto), (x - larg / 2, alto)]
        q.forma("Barra", cor, k.shape_placa, rot=(0, 180, 0), contorno=c, fundo=0.12, costas=False)


def som(m):
    """A torre de caixas na traseira e a caixa em cima da cabine."""
    q = Quadro(m, rot=(0, 180, 0))
    # no quadro virado para o público, o +X é o lado da traseira do caminhão
    caixa_de_som(q.quadro((7.35, DECK - 0.05, 0), rot=(0, 2, 0)), 0, 3.5, 3.2, 6.0, ROXO, ROXO2, [(0, 1.6, 1.32, AMARELO)])
    caixa_de_som(q.quadro((7.3, DECK + 3.1, 0), rot=(0, -4, 0)), 0, 3.3, 3.1, 5.4, ROXO, ROXO2, [(0, 1.55, 1.25, TURQUESA)])
    caixa_de_som(q.quadro((7.4, DECK + 6.15, 0), rot=(0, 5, 2)), 0, 3.0, 1.75, 4.2, TURQUESA, C("1E93A6"), [(-0.66, 0.88, 0.55, AMARELO), (0.66, 0.88, 0.55, AMARELO)])
    c = q.quadro((-6.5, 8.95, 0), rot=(0, 3, 0))
    caixa_de_som(c, 0, 3.7, 2.6, 4.9, ROXO, ROXO2, [(-0.86, 1.3, 0.78, AMARELO), (0.86, 1.3, 0.78, TURQUESA)])
    barras(c.quadro((-1.82, 0.45, 0), rot=(0, 90, 0)), (0.8, 1.45, 1.05, 1.7, 0.9), 0.56, 0.26)
    # as costas da torre, para quem vem das bases: a máscara com os olhos e o sorriso de barras
    b = q.quadro((7.35, DECK - 0.05, 0), rot=(0, 2, 0)).quadro((1.72, 0.55, 0), rot=(0, -90, 0))
    barras(b, (1.5, 1.15, 0.95, 1.15, 1.5), 0.6, 0.3)
    b = q.quadro((7.3, DECK + 3.1, 0), rot=(0, -4, 0)).quadro((1.66, 1.6, 0), rot=(0, -90, 0))
    b.forma("Mascara", PRETO, k.shape_placa, rot=(0, 180, 0), contorno=lp.rounded_outline([(-2.05, -0.62), (2.05, -0.62), (2.05, 0.62), (-2.05, 0.62)], 0.55, 2), fundo=0.06, costas=False)
    for s in (-1, 1):
        b.torno("Olho", BRANCO, [(0.5, 0.06), (0, 0.16)], pos=(0.95 * s, 0, 0), rot=(-90, 0, 0), seg=10)
        b.torno("Mascara", PRETO, [(0.27, 0.12), (0, 0.18)], pos=(0.95 * s - 0.14, 0.06, 0), rot=(-90, 0, 0), seg=8)


def globo(m):
    """O globo de espelhos feito de moedas, mascarado, com a coroa de penas, no alto do mastro."""
    q = Quadro(m)
    q.torno("Friso", AMARELO, [(1.65, DECK - 0.1), (1.65, DECK + 0.22), (1.3, DECK + 0.42)], seg=16)
    for i, y in enumerate((DECK + 0.4, DECK + 1.3, DECK + 2.2, DECK + 3.1)):
        q.torno("Mastro", (ROSA, BRANCO)[i % 2], [(0.36, y), (0.36, y + 0.92)], seg=9, topo=False)
    g = Quadro(m, pos=GLOBO, rot=(0, 180 + VIRA, 0))
    R = R_GLOBO
    g.sphere("Globo", OURO2, R - 0.06, segments=12, rings=7)
    # as moedas, em fileiras, menos onde fica a máscara e embaixo da coroa
    for lat, quantas, desvio in ((-72, 5, 0), (-46, 10, 0.5), (-20, 14, 0), (34, 11, 0.25)):
        for i in range(quantas):
            lon = 360 * (i + desvio) / quantas
            p = casca((0, 0, 0), (R, R, R), lon, lat, -0.08)
            moeda(g.quadro(p, rot=(lat, -lon, 0)), 0.56, OURO2 if (i + int(desvio * 2)) % 3 == 2 else AMARELO)
    h = (R, R, R)
    mascara(g, "Globo", PRETO, (0, 0, 0), h, True, lambda a: -9 - 9 * max(math.cos(math.radians(a)), 0) ** 2 + 13 * math.exp(-(a / 8) ** 2),
            lambda a: 13 + 12 * max(math.cos(math.radians(a)), 0) ** 2 - 5 * math.exp(-(a / 9) ** 2), n=24, grossa=0.12)
    for s in (-1, 1):
        olho_globo(g, h, 23 * s, 3, 0.62, s)
    # a coroa: duas voltas de penas abertas como uma tulipa, a de trás mais alta
    g.torno("Globo", ROSA, [(1.62, 1.86), (1.9, 1.95), (1.86, 2.3), (1.5, 2.42)], seg=14)
    for volta_, quantas, raio, y, comp, larg, abre in ((0, 9, 1.25, 2.1, 5.4, 1.75, 17), (1, 10, 1.6, 1.95, 3.6, 1.5, 38)):
        for i in range(quantas):
            a = 2 * math.pi * (i + 0.5 * volta_) / quantas
            tras = 0.5 - 0.5 * math.cos(a)  # 0 na frente, 1 atrás
            sai = math.radians(abre)
            fora = Vector((math.sin(a), 0, -math.cos(a)))
            rumo = fora * math.sin(sai) + Vector((0, 1, 0)) * math.cos(sai)
            cor = PENAS[(i * 2 + volta_) % 6] if volta_ == 0 else PENAS[(i + 1) % 6]
            outra = {ROSA: AMARELO, AMARELO: ROSA, TURQUESA: ROXO, ROXO: TURQUESA, VERDE: AMARELO, LARANJA: ROXO}[cor]
            pena(g, "Globo", cor, tuple(fora * raio + Vector((0, y, 0))), rumo, tuple(-fora), comp * (0.86 + 0.2 * tras), larg, curva=0.1 + 0.05 * volta_, olho_cor=outra, miolo=volta_ == 0)


def moeda(q, r, cor):
    """Uma moeda gorda encostada, com a cara para -Z."""
    q.torno("Globo", cor, [(r, -0.02), (r * 0.9, 0.17)], rot=(-90, 0, 0), seg=7)


def olho_globo(g, h, lon, lat, r, s):
    olho(g, (0, 0, 0), h, lon, lat, r, em_pe=1.15, olhar=(0.12, -0.05), saltado=0.3, seg=13)


# ---------------------------------------------------------------------------
# a banda (cada bicho com a frente para -Z e o pé em y = 0 do seu quadro)
# ---------------------------------------------------------------------------

def pombo(q, g="Pombo"):
    """O pombo malandro na corneta: camisa listrada, chapéu de palha e as asas segurando o instrumento lá no alto."""
    cabeca, verde, asa = C("767EB0"), C("46C4AA"), C("BAC2E0")  # poucas cores: cada uma é uma peça a mais no jogo
    bico, pe = AMARELO, ROSA
    for s in (-1, 1):
        q.torno(g, pe, [(0.12, 0.1), (0.12, 0.75)], pos=(0.42 * s, 0, 0.05), seg=6, topo=False)
        q.dome(g, pe, 0.36, 0.26, pos=(0.44 * s, 0, -0.14), scale=(0.9, 1, 1.35), segments=9, rings=2)
    # a barriga de camisa listrada, o pescoço verde e o rabo
    perfil = [(0.45, 0.42), (0.95, 0.66), (1.2, 1.1), (1.26, 1.55), (1.16, 2.0), (0.96, 2.4), (0.74, 2.72)]
    for i, (a, b) in enumerate(zip(perfil, perfil[1:])):
        q.torno(g, asa if i == 0 else (BRANCO, ROSA)[i % 2], [a, b], scale=(1, 1, 0.94), seg=13, topo=False)
    q.torno(g, verde, [(0.86, 2.58), (0.92, 2.8), (0.68, 3.16)], seg=12, topo=False)
    q.sphere(g, cabeca, 0.75, pos=(0, 1.1, 1.35), rot=(-32, 0, 0), scale=(0.95, 0.26, 1.15), segments=9, rings=5)
    # a cabeça para trás, soprando
    c, h = (0, 3.62, -0.06), (0.9, 0.86, 0.88)
    q.sphere(g, cabeca, 1.0, pos=c, scale=h, segments=12, rings=8)
    mascara(q, g, PRETO, c, h, True, lambda a: 0 - 9 * max(math.cos(math.radians(a)), 0) ** 2 + 10 * math.exp(-(a / 9) ** 2),
            lambda a: 16 + 12 * max(math.cos(math.radians(a)), 0) ** 2 - 4 * math.exp(-(a / 10) ** 2), n=16)
    for s in (-1, 1):
        olho_solto(q, g, c, h, 27 * s, 10, 0.27, olhar=(-0.1 * s, 0.1), saltado=0.14)
        q.sphere(g, cabeca, 0.3, pos=(0.44 * s, 3.3, -0.72), segments=7, rings=4)  # as bochechas cheias de ar
    q.torno(g, bico, [(0.26, 0.0), (0.2, 0.3), (0.1, 0.5)], pos=(0, 3.42, -0.8), rot=(-84, 0, 0), seg=8)
    # o chapéu de palha de fita vermelha
    t = q.quadro((0, 4.18, 0.08), rot=(10, 0, -9))
    t.torno(g, CREME, [(0.95, -0.03), (1.24, 0.03), (1.08, 0.12), (0.72, 0.12)], seg=13, topo=False)
    t.torno(g, ROSA, [(0.735, 0.08), (0.72, 0.3)], seg=12, topo=False)
    t.torno(g, CREME, [(0.72, 0.29), (0.69, 0.6), (0.6, 0.68)], seg=12)
    # a corneta: o bocal no bico, o tubo com a volta, os três pistões e a campana
    z = q.quadro((0, 3.42, -1.25), rot=(20, 0, 0))
    z.torno(g, AMARELO, [(0.17, -0.04), (0.17, 0.12), (0.085, 0.24), (0.085, 1.35), (0.16, 1.75), (0.36, 2.1), (0.8, 2.36), (0.84, 2.42)], rot=(-90, 0, 0), seg=10, topo=False)
    z.torno(g, OURO2, [(0.84, 2.42), (0.4, 2.22), (0.0, 1.95)], rot=(-90, 0, 0), seg=10, topo=False)
    rolo(z, g, AMARELO, [(0, -0.02, -0.4, 0.075), (0, -0.42, -0.5, 0.075), (0, -0.5, -0.9, 0.075), (0, -0.42, -1.32, 0.075), (0, -0.02, -1.42, 0.075)], 5)
    for i in range(3):
        z.torno(g, AMARELO, [(0.1, -0.35), (0.12, 0.3)], pos=(0, 0, -0.66 - 0.25 * i), seg=6)
    # as asas: a da direita nos pistões, a da esquerda segurando embaixo
    for s, mao in ((-1, (-0.2, 3.02, -2.15)), (1, (0.24, 3.66, -2.1))):
        rolo(q, g, asa, [(1.0 * s, 2.35, 0.12, 0.34), (1.42 * s, 2.3, -0.5, 0.42), (1.05 * s, (2.3 + mao[1]) / 2 + 0.05, -1.35, 0.32), (*mao, 0.2)], 7, tampas=True)
        q.sphere(g, cabeca, 0.3, pos=(mao[0], mao[1], mao[2] - 0.06), scale=(1.15, 0.8, 1.0), segments=7, rings=4)


def olho_solto(q, label, c, h, lon, lat, r, seg=11, **kw):
    """O olho do Natal.py, com todas as peças no rótulo do bicho que se mexe."""
    olho(Rotulo(q, label), c, h, lon, lat, r, seg=seg, leve=True, **kw)


class Rotulo(Quadro):
    """Um quadro que desenha tudo num rótulo só (o do bicho que se mexe), seja qual for o que a função de desenho pede."""

    def __init__(self, q, label):
        super().__init__(q.m, q.t)
        self.label = label

    def quadro(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        return Rotulo(super().quadro(pos, rot, scale), self.label)

    def forma(self, label, *a, **kw):
        super().forma(self.label, *a, **kw)


def gato(q, g="Gato", braco="GatoBraco"):
    """O gato no tamborim: colete turquesa, gola de Pierrô, o tamborim lá no alto e a baqueta no braço que bate."""
    pelo_, listra, rosa = C("F8963A"), C("D6681E"), C("FF96AC")
    for s in (-1, 1):
        q.torno(g, pelo_, [(0.36, 0.1), (0.4, 0.95)], pos=(0.46 * s, 0, 0.0), seg=8, topo=False)
        q.dome(g, BRANCO, 0.42, 0.36, pos=(0.48 * s, 0, -0.16), scale=(0.95, 1, 1.35), segments=9, rings=2)
    q.torno(g, pelo_, [(0.5, 0.62), (0.98, 0.78), (1.08, 1.2), (0.98, 1.75), (0.74, 2.25), (0.5, 2.5)], scale=(1, 1, 0.9), seg=14, topo=False)
    q.sphere(g, BRANCO, 0.7, pos=(0, 1.3, -0.5), scale=(0.92, 1.0, 0.82), segments=11, rings=6)
    # o colete aberto na frente
    linhas = []
    for r_, y in ((1.02, 0.8), (1.17, 1.2), (1.07, 1.75), (0.84, 2.25), (0.6, 2.42)):
        linhas.append([(r_ * math.cos(a), y, -0.9 * r_ * math.sin(a)) for a in (math.radians(128 + 284 * i / 14) for i in range(15))])
    q.forma(g, TURQUESA, shape_faixa, linhas=linhas, meio=(0, 1.6, 0))
    pelo(q, g, BRANCO, 0.74, 0.25, pos=(0, 2.48, -0.02), scale=(1, 1, 0.95), tufos=8, lados=3, forca=0.3)
    # o rabo em pé, com a ponta branca
    rolo(q, g, pelo_, [(0.25, 0.95, 0.8, 0.2), (0.62, 0.95, 1.5, 0.21), (1.0, 1.6, 1.85, 0.21), (0.95, 2.5, 1.8, 0.2), (0.62, 3.0, 1.72, 0.17)], 7, macio=True)
    q.sphere(g, BRANCO, 0.24, pos=(0.55, 3.1, 1.7), segments=7, rings=5)
    # a cabeça larga, com as orelhas, as bochechas e as listras
    c, h = (0, 3.4, -0.05), (1.16, 0.92, 0.96)
    q.sphere(g, pelo_, 1.0, pos=c, scale=h, segments=14, rings=8)
    for s in (-1, 1):
        e = q.quadro((0.72 * s, 4.0, 0.0), rot=(0, 0, -24 * s))
        e.torno(g, pelo_, [(0.42, -0.1), (0.3, 0.36), (0.1, 0.66), (0, 0.72)], scale=(1, 1, 0.6), seg=7)
        e.torno(g, rosa, [(0.27, 0.0), (0.18, 0.32), (0, 0.55)], pos=(0, 0, -0.14), scale=(1, 1, 0.6), seg=6)
        q.sphere(g, BRANCO, 0.4, pos=(0.26 * s, 3.02, -0.82), scale=(1.05, 0.74, 0.62), segments=8, rings=5)
        olho_solto(q, g, c, h, 25 * s, 9, 0.29, olhar=(0.14, 0.06), saltado=0.14)
    q.sphere(g, rosa, 0.15, pos=(0, 3.22, -1.08), scale=(1.25, 0.8, 0.8), segments=7, rings=4)
    q.sphere(g, rosa, 0.17, pos=(0, 2.8, -0.92), scale=(1.0, 1.1, 0.7), segments=7, rings=4)
    mascara(q, g, PRETO, c, h, True, lambda a: -2 - 8 * max(math.cos(math.radians(a)), 0) ** 2 + 11 * math.exp(-(a / 8) ** 2),
            lambda a: 15 + 12 * max(math.cos(math.radians(a)), 0) ** 2 - 4 * math.exp(-(a / 9) ** 2), n=16)
    for lon, alto in ((-16, 62), (0, 66), (16, 62)):
        q.forma(g, listra, k.shape_grade, linhas=[[casca(c, h, lon + d, a, 0.03) for a in (36, alto)] for d in (-4, 4)], para=(0, 0.6, -1))
    # o braço que segura o tamborim no alto
    rolo(q, g, pelo_, [(0.72, 2.15, -0.05, 0.27), (1.3, 2.2, -0.4, 0.27), (1.5, 2.75, -0.95, 0.24)], 7, tampas=True)
    q.sphere(g, BRANCO, 0.31, pos=(1.5, 2.86, -1.02), segments=8, rings=5)
    t = q.quadro((1.42, 3.3, -1.3), rot=(24, 24, 0))
    t.torno(g, ROSA, [(0.0, -0.14), (0.72, -0.16), (0.8, -0.1), (0.8, 0.14), (0.72, 0.2)], rot=(-90, 0, 0), seg=14, topo=False)
    t.torno(g, CREME, [(0.74, 0.17), (0.0, 0.2)], rot=(-90, 0, 0), seg=14)
    # o braço da baqueta
    b = q
    rolo(b, braco, pelo_, [(-0.72, 2.15, -0.05, 0.27), (-1.2, 1.95, -0.65, 0.27), (-0.72, 2.3, -1.45, 0.24)], 7, tampas=True)
    b.sphere(braco, BRANCO, 0.31, pos=(-0.66, 2.36, -1.52), segments=8, rings=5)
    rolo(b, braco, AMARELO, [(-0.95, 2.25, -1.42, 0.07), (0.62, 2.95, -2.02, 0.055)], 5, tampas=True)
    b.sphere(braco, BRANCO, 0.13, pos=(0.62, 2.95, -2.02), segments=6, rings=4)


def shape_faixa(bm, linhas, meio):
    """Uma casca aberta virada para longe do ponto `meio` (o colete)."""
    vs = [[bm.verts.new(p) for p in linha] for linha in linhas]
    for a, b in zip(vs, vs[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.normal_update()
    if sum((f.calc_center_median() - Vector(meio)).dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
        lp.bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def leque(q, label, c, h, penas, lat, comp, larg, abre, tomba=20):
    """O leque de penas da máscara: uma por cor de `penas`, da esquerda para a direita, nascendo na testa da cabeça (c, h) em `lat` graus."""
    m = len(penas)
    for i, (cor, outra) in enumerate(penas):
        t = 2 * i / (m - 1) - 1
        lon = t * abre * 0.8
        base = casca(c, h, lon, lat - 14 * t * t, 0.02)
        g_ = math.radians(t * abre)
        rumo = Vector((math.sin(g_), math.cos(g_), -math.sin(math.radians(tomba)) * math.cos(g_)))
        pena(q, label, cor, base, tuple(rumo), (math.sin(math.radians(lon)), 0.15, -1), comp * (1 - 0.24 * t * t), larg, curva=0.1, olho_cor=outra, miolo=False)


def capivara(q, cab="CapivaraCabeca", braco="CapivaraBraco"):
    """A capivara do surdo, quem dá o presente do dia: a máscara de penas (a mesma que ela dá no 3º dia), o tamborzão na barriga e a maceta."""
    for s in (-1, 1):
        q.dome("Capivara", CAPI2, 0.5, 0.42, pos=(0.68 * s, 0, -0.2), scale=(0.95, 1, 1.4), segments=9, rings=2)
        q.torno("Capivara", CAPI, [(0.5, 0.12), (0.56, 0.9)], pos=(0.66 * s, 0, 0.02), seg=9, topo=False)
    achata = (1, 1, 0.9)
    q.torno("Capivara", CAPI, [(0.7, 0.5), (1.28, 0.72), (1.44, 1.15)], scale=achata, seg=14, topo=False)
    # a camisa da bateria, com a barra e a gola, e a faixa que segura o tambor
    q.torno("Camisa", AMARELO, [(1.34, 0.98), (1.55, 1.05), (1.56, 1.55), (1.46, 2.15), (1.2, 2.8), (0.84, 3.22)], scale=achata, seg=14, topo=False)
    q.torus("Gola", ROXO, 0.86, 0.17, pos=(0, 3.14, 0), scale=achata, segments=12, tube_segments=4)
    rolo(q, "Gola", ROXO, [(-1.0, 2.92, 0.5, 0.13), (-0.95, 3.05, -0.1, 0.13), (-0.4, 2.72, -1.1, 0.13), (0.55, 2.2, -1.42, 0.13)], 5)
    # o surdo
    t = q.quadro((0, 1.62, -1.85), rot=(14, 0, 0))
    r, n_ = 1.12, 14
    t.torno("Surdo", ROSA, [(r, -0.85), (r, 0.85)], seg=n_, topo=False)
    for i in range(n_ // 2):  # os dentes de serra pintados, cada um em duas faces do tambor
        a0, a1, a2 = (2 * math.pi * (2 * i + d) / n_ for d in (0, 1, 2))
        q_ = r + 0.025
        t.forma("Surdo", TURQUESA, shape_faixa, linhas=[[roda(q_, -0.66, a) for a in (a0, a1, a2)], [roda(q_, -0.66 + 1.32 * d, a) for a, d in ((a0, 0.02), (a1, 1), (a2, 0.02))]], meio=(0, 0, 0))
    for y in (-0.82, 0.82):
        t.torno("Friso", AMARELO, [(r, y - 0.14), (r + 0.13, y + 0.02), (r - 0.06, y + 0.15)], seg=n_, topo=False)
    t.torno("Pele", CREME, [(r, 0.86), (0.0, 0.92)], seg=n_)
    # o braço que abafa o tambor e o da maceta
    rolo(q, "Capivara", CAPI, [(1.1, 2.75, 0.0, 0.4), (1.72, 2.3, -0.55, 0.42), (1.3, 2.5, -1.5, 0.34)], 8, tampas=True)
    rolo(q, "Camisa", AMARELO, [(0.8, 2.8, 0.05, 0.5), (1.3, 2.58, -0.18, 0.56), (1.62, 2.36, -0.44, 0.53)], 8, tampas=True)
    q.sphere("Capivara", CAPI2, 0.38, pos=(1.18, 2.56, -1.66), scale=(1.1, 0.62, 1.1), segments=8, rings=5)
    rolo(q, braco, CAPI, [(-1.1, 2.75, 0.0, 0.4), (-1.85, 2.85, -0.5, 0.42), (-1.72, 3.55, -1.15, 0.34)], 8, tampas=True)
    rolo(q, braco, AMARELO, [(-0.8, 2.75, 0.05, 0.5), (-1.3, 2.78, -0.14, 0.56), (-1.72, 2.84, -0.4, 0.53)], 8, tampas=True)
    q.sphere(braco, CAPI2, 0.4, pos=(-1.7, 3.68, -1.24), segments=8, rings=5)
    rolo(q, braco, AMARELO, [(-1.62, 3.4, -0.98, 0.1), (-1.98, 4.45, -1.9, 0.09)], 6, tampas=True)
    q.sphere(braco, BRANCO, 0.44, pos=(-2.0, 4.52, -1.96), segments=9, rings=6)
    capivara_cabeca(q, cab)


PENAS_DA_MASCARA = ((ROXO, TURQUESA), (TURQUESA, ROXO), (ROSA, AMARELO), (AMARELO, ROSA), (VERDE, AMARELO), (LARANJA, ROXO), (ROXO, TURQUESA))
CAB_CAPI = ((0, 4.18, -0.05), (1.14, 0.98, 1.05))


def capivara_cabeca(q, g):
    c, h = CAB_CAPI
    q.sphere(g, CAPI, 1.0, pos=c, scale=h, segments=14, rings=8)
    # o focinho comprido e quadrado, com o nariz largo e os dentões
    gomo(q, g, CAPI, [(-0.2, 0, 3.82, 0.8, 0.62), (-1.15, 0, 3.74, 0.88, 0.66), (-1.62, 0, 3.72, 0.8, 0.6), (-1.86, 0, 3.72, 0.55, 0.42)], seg=14, quadrado=3.2, ponta1=(0, 3.72, -1.92))
    gomo(q, g, CAPI2, [(-1.35, 0, 4.12, 0.42, 0.24), (-1.82, 0, 4.0, 0.5, 0.3), (-2.0, 0, 3.95, 0.32, 0.2)], seg=10, quadrado=2.6, ponta1=(0, 3.95, -2.05))
    for s in (-1, 1):
        q.sphere(g, PRETO, 0.09, pos=(0.2 * s, 4.0, -2.0), scale=(1.3, 1, 0.6), segments=6, rings=4)
        q.m.add(g, BRANCO, lp.shape_box, q.t @ lp.place((0.15 * s, 3.2, -1.72)), size=(0.27, 0.36, 0.14), bevel=0.05)
        # as orelhinhas
        q.sphere(g, CAPI2, 0.25, pos=(1.0 * s, 4.72, 0.32), rot=(0, 0, -42 * s), scale=(1, 1.15, 0.6), segments=7, rings=4)
        olho_solto(q, g, c, h, 30 * s, 17, 0.27, olhar=(-0.2 * s, -0.05), saltado=0.14)
    rolo(q, g, CAPI2, [(-0.62, 3.42, -1.62, 0.05), (0, 3.34, -1.86, 0.05), (0.62, 3.42, -1.62, 0.05)], 4)
    mascara(q, g, PRETO, c, h, True, lambda a: 4 - 2 * max(math.cos(math.radians(a)), 0) ** 2 + 6 * math.exp(-(a / 9) ** 2),
            lambda a: 22 + 13 * max(math.cos(math.radians(a)), 0) ** 2 - 5 * math.exp(-(a / 9) ** 2), n=18)
    leque(q, g, c, h, PENAS_DA_MASCARA, 42, 2.05, 0.7, 76)
    q.sphere(g, AMARELO, 0.2, pos=casca(c, h, 0, 37, 0.06), segments=8, rings=5)


def trio():
    m = Peca("TrioEletrico", view=(0.75, 0.42, 1.4))
    for label in ("LuzA", "LuzB"):
        m.separate(label)
    m.spin("Globo", (0, DECK + 0.4, 0), (0, 0, 1))
    for label in ("CaixaF", "CaixaT"):
        m.spin(label, (0, DECK, 0), (0, 0, 1))
    m.spin("Pombo", (POMBO[0], DECK, POMBO[2]), (0, 0, 1))
    # a baqueta desenhada já encosta no tamborim e o braço gira para fora; a maceta está no alto, e girando 58 graus neste eixo bate no surdo
    m.spin("GatoBraco", tuple(quadro_do(m, GATO).t @ Vector((-0.72, 2.15, -0.05))), (0, 1, 0))
    m.spin("CapivaraBraco", tuple(quadro_do(m, CAPIVARA).t @ Vector((-1.1, 2.75, 0.0))), (0.528, -0.737, 0.423))
    m.spin("CapivaraCabeca", tuple(quadro_do(m, CAPIVARA).t @ Vector((0, 3.3, 0.1))), (1, 0, 0))
    m.pivot()
    calcadao(Quadro(m))
    caminhao(m)
    som(m)
    globo(m)
    banda(m)
    return m


# onde fica cada bicho: x, y, z e para onde olha (graus do público, +Z, para a avenida, +X)
POMBO = (-3.45, DECK + 0.02, 1.5, 36)
GATO = (2.5, DECK + 0.02, 1.75, -10)
CAPIVARA = (0.0, TOPO, 7.55, 0)


def quadro_do(m, lugar):
    x, y, z, vira = lugar
    return Quadro(m, pos=(x, y, z), rot=(0, 180 + vira, 0))


def banda(m):
    pombo(quadro_do(m, POMBO))
    gato(quadro_do(m, GATO))
    capivara(quadro_do(m, CAPIVARA))


# ---------------------------------------------------------------------------
# os dois bonecos gigantes, do jeito dos de Olinda: a cabeçona de papel machê, os braços moles e a bata até o chão, com quem
# carrega espiando pela janelinha
# ---------------------------------------------------------------------------

PELE, PELE2, ROSADO, BOCA = C("F6C08E"), C("D98F5E"), C("F08A6E"), C("8E2233")
FARDA, FARDA2 = C("2F7DE0"), C("2456A8")
CAB_OLINDA = ((0, 10.1, 0), (1.75, 1.85, 1.6))


def bata(q, faixas, seg=12):
    """A bata em sino, da barra ao pescoço: faixas [(raio, y, cor da faixa que sobe dali), ...]."""
    for (r0, y0, cor), (r1, y1, _) in zip(faixas, faixas[1:]):
        q.torno("Bata", cor, [(r0, y0), (r1, y1)], scale=(1, 1, 0.82), seg=seg, topo=False)


def janelinha(q, y, z):
    """O furo da bata com os olhos de quem carrega o boneco."""
    j = q.quadro((0, y, z), rot=(0, 180, 0))
    j.forma("Escuro", PRETO, k.shape_placa, pos=(0, 0, -0.34), contorno=lp.rounded_outline([(-0.85, -0.42), (0.85, -0.42), (0.85, 0.42), (-0.85, 0.42)], 0.38, 2), fundo=0.42, costas=False)
    for s in (-1, 1):
        j.torno("Olho", BRANCO, [(0.27, 0.0), (0, 0.06)], pos=(0.36 * s, 0.02, 0.08), rot=(90, 0, 0), seg=8)
        j.torno("Escuro", PRETO, [(0.13, 0.0), (0, 0.05)], pos=(0.36 * s + 0.08, 0.02, 0.13), rot=(90, 0, 0), seg=6)


def braco_mole(q, cor, s, pts, mao, luva):
    """O braço de pano e a mão grande, de dedão."""
    rolo(q, "Manga", cor, [(s * x, y, z, r_) for x, y, z, r_ in pts], 7)
    x, y, z = mao
    q.sphere("Mao", luva, 0.52, pos=(s * x, y, z), scale=(0.72, 1.15, 0.95), segments=8, rings=4)
    q.sphere("Mao", luva, 0.2, pos=(s * (x - 0.3), y + 0.05, z - 0.42), scale=(0.9, 1.5, 0.9), segments=5, rings=3)


def cabecona(q, cor=PELE, tomba=0):
    """A cabeça enorme, um pouco tombada para o lado. Devolve o quadro dela, o centro e os meios-eixos."""
    q.torno("Pele", cor, [(0.8, 7.7), (0.72, 8.7)], seg=9, topo=False)
    q = q.quadro((0, 8.3, 0), rot=(0, 0, tomba), scale=1.2).quadro((0, -8.3, 0))
    c, h = CAB_OLINDA
    q.sphere("Pele", cor, 1.0, pos=c, scale=h, segments=14, rings=8)
    q.sphere("Nariz", ROSADO, 0.5, pos=(0, 9.75, -1.66), scale=(1.05, 0.85, 0.9), segments=8, rings=4)
    for s in (-1, 1):
        q.sphere("Pele", cor, 0.42, pos=(1.76 * s, 9.95, 0.05), scale=(0.55, 1.1, 0.8), segments=6, rings=3)
    return q, c, h


def gigante_ladrao():
    m = Peca("GiganteLadrao", view=(0.45, 0.2, -1.4))
    m.pivot()
    q = Quadro(m)
    for s in (-1, 1):  # quem carrega está de chinelo
        q.dome("Pele", PELE2, 0.42, 0.42, pos=(0.62 * s, 0.14, -0.25), scale=(1, 1, 1.4), segments=7, rings=2)
        q.torno("Chinelo", TURQUESA, [(0.52, 0.0), (0.52, 0.16)], pos=(0.62 * s, 0, -0.25), scale=(1, 1, 1.4), seg=8)
        q.torno("Pele", PELE2, [(0.24, 0.3), (0.26, 1.2)], pos=(0.62 * s, 0, 0.05), seg=6, topo=False)
    bata(q, [(1.95, 0.85, PRETO2), (1.85, 1.85, BRANCO), (1.78, 2.85, PRETO2), (1.8, 3.85, BRANCO), (1.95, 4.9, PRETO2), (2.12, 5.9, BRANCO), (2.05, 6.9, PRETO2), (1.5, 7.75, BRANCO), (0.86, 8.2, BRANCO)])
    janelinha(q, 4.35, -1.62)
    k_, c, h = cabecona(q, tomba=-6)
    corpo, q = q, k_
    mascara(q, "Mascara", PRETO, c, h, True, lambda a: 0 - 6 * max(math.cos(math.radians(a)), 0) ** 2 + 9 * math.exp(-(a / 9) ** 2),
            lambda a: 17 + 11 * max(math.cos(math.radians(a)), 0) ** 2 - 4 * math.exp(-(a / 9) ** 2), n=16, grossa=0.08)
    for s in (-1, 1):
        olho(q, c, h, 23 * s, 9, 0.42, olhar=(0.28, 0.0), saltado=0.2, seg=10, leve=True)
    # o sorriso torto com o dente de ouro
    b = q.quadro((0.12, 8.98, -1.4), rot=(-22, 180, 5))
    b.forma("Escuro", BOCA, k.shape_placa, pos=(0, 0, -0.3), contorno=[(-0.85, 0.28), (-0.62, -0.12), (0, -0.32), (0.62, -0.12), (0.85, 0.28)], fundo=0.44, costas=False)
    b.forma("Olho", BRANCO, k.shape_grade, linhas=[[(-0.6, 0.02, 0.16), (0.6, 0.02, 0.16)], [(-0.74, 0.24, 0.16), (0.74, 0.24, 0.16)]], para=(0, 0, 1))
    b.forma("Ouro", AMARELO, k.shape_grade, linhas=[[(0.12, 0.0, 0.19), (0.4, 0.0, 0.19)], [(0.12, 0.25, 0.19), (0.4, 0.25, 0.19)]], para=(0, 0, 1))
    # o gorro preto caído para o lado
    t = q.quadro((0, 11.05, 0.02), rot=(-6, 0, 8))
    t.torno("Mascara", PRETO, [(1.62, -0.1), (1.55, 0.55), (1.1, 1.15), (0, 1.45)], seg=12)
    t.torno("Dobra", PRETO2, [(1.58, -0.22), (1.78, 0.0), (1.58, 0.28)], seg=12, topo=False)
    # um braço caído e o outro com o saco do dinheiro
    q = corpo
    braco_mole(q, BRANCO, 1, [(1.35, 7.4, 0, 0.55), (2.3, 6.9, -0.1, 0.55), (2.75, 5.6, -0.25, 0.5), (2.8, 4.3, -0.4, 0.42)], (2.82, 3.75, -0.45), PELE)
    braco_mole(q, BRANCO, -1, [(1.35, 7.4, 0, 0.55), (2.35, 6.8, -0.2, 0.55), (2.75, 5.7, -0.7, 0.5), (2.7, 5.0, -1.3, 0.42)], (2.7, 4.75, -1.6), PELE)
    perfil = [(0.5, 0.0), (1.02, 0.35), (1.1, 1.0), (0.72, 1.75), (0.3, 2.05), (0.55, 2.45)]
    d = q.quadro((-2.75, 2.35, -1.75))
    d.quadro(rot=(0, 90 / 9, 0)).torno("Saco", C("C98F50"), perfil, seg=9)
    n.cifrao(d.quadro((0, 0.82, 0.02)), "Cifrao", VERDE, 1.15, lambda x, y: -math.cos(math.pi / 9) * n.no_perfil(perfil, y + 0.82), plano=True)
    return m


def gigante_policial():
    m = Peca("GigantePolicial", view=(0.45, 0.2, -1.4))
    m.pivot()
    q = Quadro(m)
    for s in (-1, 1):
        q.dome("Escuro", PRETO, 0.5, 0.5, pos=(0.62 * s, 0, -0.25), scale=(1, 1, 1.4), segments=7, rings=2)
        q.torno("Escuro", PRETO, [(0.28, 0.3), (0.3, 1.2)], pos=(0.62 * s, 0, 0.05), seg=6, topo=False)
    bata(q, [(1.95, 0.85, FARDA2), (1.8, 2.4, FARDA2), (1.86, 4.0, FARDA2), (1.98, 4.9, PRETO), (2.06, 5.35, FARDA), (2.14, 6.1, FARDA), (2.0, 7.0, FARDA), (1.45, 7.8, FARDA), (0.86, 8.2, FARDA)])
    janelinha(q, 3.45, -1.55)
    # a fivela, a estrela de xerife de carnaval e as ombreiras
    q.forma("Ouro", AMARELO, k.shape_placa, pos=(0, 5.12, -1.5), rot=(0, 180, 0), contorno=lp.rounded_outline([(-0.42, -0.34), (0.42, -0.34), (0.42, 0.34), (-0.42, 0.34)], 0.14, 1), fundo=0.3, costas=False)
    q.quadro((0.85, 6.6, -1.42), rot=(14, 180 - 24, 0)).forma("Ouro", AMARELO, k.shape_placa, pos=(0, 0, -0.24), contorno=k.estrela(0.62, 0.3), fundo=0.4, costas=False)
    for s in (-1, 1):
        q.dome("Ouro", AMARELO, 0.62, 0.24, pos=(1.58 * s, 7.62, 0), rot=(0, 0, -26 * s), scale=(1.1, 1, 0.9), segments=7, rings=2)
    corpo, (q, c, h) = q, cabecona(q, PELE2, tomba=5)
    for s in (-1, 1):
        olho(q, c, h, 21 * s, 10, 0.44, olhar=(-0.28, 0.0), saltado=0.2, seg=9, leve=True)
        # a sobrancelha brava e o bigodão
        p, p2 = casca(c, h, 7 * s, 22, 0.1), casca(c, h, 36 * s, 34, 0.1)
        rolo(q, "Bigode", C("4A2C1C"), [(*p, 0.13), (*p2, 0.1)], 5, tampas=True)
        pts = [(0.0, 9.32, -1.72, 0.2), (0.45, 9.2, -1.78, 0.34), (1.0, 9.12, -1.55, 0.3), (1.45, 9.35, -1.2, 0.17), (1.6, 9.62, -1.02, 0.05)]
        rolo(q, "Bigode", C("4A2C1C"), [(s * x, y, z, r_) for x, y, z, r_ in pts], 5, macio=True)
    # o apito
    for lado in (1, -1):
        q.torno("Ouro", AMARELO, [(0.24, 0.0), (0.24, 0.2)], pos=(0.05, 8.72, -1.92), rot=(0, 0, 90 * lado), seg=6)
    rolo(q, "Ouro", AMARELO, [(0.05, 8.8, -1.45, 0.12), (0.05, 8.84, -1.9, 0.12)], 4, tampas=True)
    # o quepe: a faixa, a copa larga e a aba
    t = q.quadro((0, 10.95, 0.0), rot=(-7, 0, -5))
    t.torno("Escuro", PRETO, [(1.66, 0.0), (1.66, 0.42)], seg=12, topo=False)
    t.torno("Bata", FARDA, [(1.68, 0.4), (2.25, 1.05), (2.05, 1.4), (0, 1.55)], seg=12)
    t.sphere("Escuro", PRETO, 1.0, pos=(0, 0.02, -1.35), rot=(-14, 0, 0), scale=(1.35, 0.16, 0.95), segments=9, rings=3)
    t.quadro((0, 0.88, -1.98), rot=(-38, 180, 0)).forma("Ouro", AMARELO, k.shape_placa, pos=(0, 0, -0.2), contorno=k.estrela(0.44, 0.21), fundo=0.36, costas=False)
    # a mão que manda parar e a outra com a rosquinha
    q = corpo
    rolo(q, "Manga", FARDA, [(1.35, 7.35, 0, 0.55), (2.35, 7.0, -0.3, 0.56), (2.85, 7.6, -1.0, 0.5), (2.8, 8.7, -1.35, 0.42)], 7)
    q.torno("Mao", BRANCO, [(0.5, 0.0), (0.52, 0.22)], pos=(2.8, 8.6, -1.36), seg=8)
    q.sphere("Mao", BRANCO, 0.62, pos=(2.8, 9.35, -1.42), scale=(1.0, 1.0, 0.42), segments=7, rings=4)
    for d, alto, giro in ((-0.42, 0.62, 14), (-0.14, 0.78, 4), (0.15, 0.76, -5), (0.43, 0.58, -16)):
        rolo(q, "Mao", BRANCO, [(2.8 + d, 9.6, -1.42, 0.17), (2.8 + d * 1.25 - 0.005 * giro, 9.7 + alto, -1.44, 0.14)], 4, tampas=True)
    rolo(q, "Mao", BRANCO, [(2.4, 9.15, -1.46, 0.18), (1.95, 9.45, -1.55, 0.14)], 5, tampas=True)
    braco_mole(q, FARDA, -1, [(1.35, 7.4, 0, 0.55), (2.35, 6.9, -0.1, 0.55), (2.75, 5.8, -0.55, 0.5), (2.6, 5.05, -1.25, 0.42)], (2.55, 4.85, -1.6), BRANCO)
    q.m.add("Rosca", C("D98F4E"), lp.shape_torus, q.t @ lp.place((-2.45, 4.95, -2.2), (72, 0, 14)), radius=0.52, tube=0.27, segments=9, tube_segments=4)
    q.m.add("Rosca", ROSA, lp.shape_torus, q.t @ lp.place((-2.45, 4.98, -2.34), (72, 0, 14), (1, 0.8, 1)), radius=0.52, tube=0.26, segments=9, tube_segments=4)
    return m


# ---------------------------------------------------------------------------
# a serpentina do poste e a máscara de usar
# ---------------------------------------------------------------------------

def fita_enrolada(q, cor, eixo, raio, larg, voltas, comeco=0.0, passos=9, dupla=True, cresce=0.0):
    """Uma fita de papel em mola em volta do eixo [(x, y, z), (x, y, z)], de cima para baixo, com as duas faces se for `dupla`."""
    a, b = Vector(eixo[0]), Vector(eixo[1])
    total = int(voltas * passos)
    cima, baixo = [], []
    for i in range(total + 1):
        t = i / total
        g = comeco + 2 * math.pi * voltas * t
        r_ = raio * (1 + cresce * t)
        p = a.lerp(b, t) + Vector((r_ * math.cos(g), 0, r_ * math.sin(g)))
        cima.append(tuple(p + Vector((0, larg / 2, 0))))
        baixo.append(tuple(p - Vector((0, larg / 2, 0))))
    q.forma("Fita", cor, k.shape_grade, linhas=[cima, baixo])
    if dupla:
        q.forma("Fita", cor, k.shape_grade, linhas=[baixo, cima])


def serpentina():
    """No frame do PosteJardim (h = 7): a fita que sobe enrolada na coluna e as três pontas de mola penduradas embaixo da lanterna."""
    m = Peca("Serpentina", view=(0.5, 0.2, -1.4))
    m.pivot()
    q = Quadro(m)
    fita_enrolada(q, ROSA, ((0, 6.9, 0), (0, 2.2, 0)), 0.42, 0.42, 4.2, passos=9, cresce=0.15)
    for cor, ang, comp, voltas, raio in ((AMARELO, 20, 3.4, 3.0, 0.34), (TURQUESA, 140, 2.6, 2.4, 0.38), (ROXO, 262, 3.0, 2.7, 0.32)):
        g = math.radians(ang)
        x, z = 0.95 * math.cos(g), 0.95 * math.sin(g)
        fita_enrolada(q, cor, ((x, 7.6, z), (x * 1.25, 7.6 - comp, z * 1.25)), raio, 0.3, voltas, comeco=g, passos=8, cresce=0.35)
    # o nó de pompom que prende tudo
    q.torno("No", LARANJA, [(0.0, 7.1), (0.25, 7.12), (0.62, 7.3), (0.64, 7.55), (0.3, 7.74)], seg=9)
    return m


def mascara_penas():
    """A máscara de usar, no centro da cabeça do R15 (1,2 de lado): a faixa preta com os olhos de ladrão, o brilhante e o leque de sete penas."""
    m = Peca("MascaraPenas", view=(0.55, 0.25, -1.4))
    m.attach("Head", (0, 0, 0), (1.2, 1.2, 1.2))
    m.pivot()
    q = Quadro(m)
    c, h = (0, 0.08, 0.0), (0.68, 0.72, 0.68)
    baixo, cima, largura, grossa = lambda a: -6 - 12 * math.exp(-((abs(a) - 30) / 24) ** 2) + 4 * math.exp(-(a / 9) ** 2), lambda a: 22 + 8 * math.exp(-((abs(a) - 34) / 26) ** 2), 112, 0.06
    mascara(q, "Mascara", PRETO, c, h, False, baixo, cima, n=14, grossa=grossa, largura=largura)
    for a in (-largura, largura):  # a ponta da faixa fechada: por trás, ninguém vê o vão entre ela e a cabeça
        borda = [casca(c, h, a, baixo(a) + (cima(a) - baixo(a)) * t, fora) for t, fora in ((0, -0.03), (0.1, grossa), (0.9, grossa), (1, -0.03))]
        q.forma("Mascara", PRETO, k.shape_grade, linhas=[[borda[0], borda[1]], [borda[3], borda[2]]], para=(0, 0, 1))
    for s in (-1, 1):
        olho(q, c, h, 26 * s, 5, 0.2, em_pe=1.0, olhar=(-0.12 * s, 0.0), saltado=0.08, seg=10, leve=True)
    leque(q, "Pena", c, h, PENAS_DA_MASCARA, 32, 1.45, 0.5, 74, tomba=16)
    q.sphere("Joia", AMARELO, 0.12, pos=casca(c, h, 0, 24, 0.07), segments=7, rings=4)
    return m


def build():
    return [trio(), gigante_ladrao(), gigante_policial(), serpentina(), mascara_penas()]


def solo(desenho, *a):
    """Só para as prévias: um bicho sozinho."""
    m = Peca("TrioEletrico", view=(0.4, 0.3, -1.4))
    m.pivot()
    desenho(Quadro(m), *a)
    return m


if __name__ == "__main__":
    lp.run(build)
