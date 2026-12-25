"""O FERRO-VELHO da praça: um ônibus velho que virou loja de sucata. Tudo no frame da âncora (plaza.JUNK, no topo da praça, sem giro): +Z é a praça,
-X é a cara do ônibus; as medidas que o mapa também usa moram no builder/plaza.py.

  OnibusSucata  o ônibus de lado, com o vão da loja (plaza.SHOP_WINDOW), o balcão feito da lateral deitada (plaza.COUNTER), o painel das armas lá
                dentro, a porta dobrável (rótulos PortaA e PortaB, que giram em Y na plaza.DOOR, e o Degrau), a cara cansada virada um pouco para quem
                chega, o nome no teto (NomePt / NomeEn, uma malha por idioma), o guindaste com o ímã (rótulo Ima: gira e balança) e a pilha de carros
                amassados (rótulo Carros, dentro da plaza.PILE)
  GambaSucata   o gambá que vende: origem no chão entre os pés, frente para -Z, cada peça que se mexe num rótulo (Corpo, Cabeca, Oculos, BracoE no
                lado +X, BracoD e Rabo), com os pontos de giro na plaza.GAMBA
  GambaSucataPerto  o mesmo boneco (mesmos rótulos, juntas e tamanho) com mais lados, para a cena da loja e o painel
  LojaSucata    o ônibus por dentro, só para a cena da loja (StarterPlayerScripts/JunkScene), no quadro dele: a entrada à esquerda, a catraca (rótulo
                Catraca), o balcão feito da frente de um carro, as armas (Arma1 a Arma6), as lâmpadas (Lampadas) e a alça que balança (PegaMao)

Rodar: python3 avenida/art/blender/build_all.py FerroVelho"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import Letras3D  # noqa: E402
import LojinhasKit as k  # noqa: E402
import plaza as pz  # noqa: E402
from Bichinhos import aim, on_ball  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import METAL, NEON, Peca, Q, no_torno, shape_casca, shape_pano  # noqa: E402

LARANJA, LARANJA2 = C("F5713C"), C("C9502A")
CREME, TURQ, TURQ2 = C("FFEFD0"), C("2FA9A2"), C("1E7C80")
AMARELO, AMARELO2 = C("FFC531"), C("E0901E")
ACO, ACO2 = C("D3DBE8"), C("7C88A4")
PNEU, ESCURO = C("33374A"), C("20243A")
VERMELHO, AZUL, VERDE, ROSA = C("E8433F"), C("3E8EE6"), C("2FB457"), C("FF8FB4")
VIDRO, PAINEL, AMBAR = C("A9E0F5"), C("4F62B8"), C("FFBE5C")
MADEIRA, MADEIRA2, LIMA, BRANCO = C("E0A565"), C("B06F3A"), C("8BE45E"), C("FFFFFF")
LUZ = C("FFE8A0")

# ------------------------------------------------------------------------------------------------------------------------------- a casca do ônibus

FRENTE, FUNDO, TETO = pz.SHOP_FRONT, -7.2, 10.2
ZC, MEIA = (FRENTE + FUNDO) / 2, (FRENTE - FUNDO) / 2
# a meia volta da seção, da saia até o meio do teto: (quanto para fora do meio, altura)
SECAO = [(MEIA - .2, .9), (MEIA, 1.5), (MEIA + .05, 3.1), (MEIA + .05, 3.45), (MEIA, 7.35), (MEIA, 7.9), (MEIA - .1, 8.4), (MEIA - .5, 9.15), (MEIA - 1.35, 9.78), (MEIA - 2.5, 10.1), (0, TETO)]
VIRA = 15.0  # quanto a cara do ônibus vira para a praça


def _bico():
    """As voltas da cara: (x, z do meio, giro, largura, saia, teto), da porta até a ponta."""
    x, z, out = pz.DOOR["x"][0], ZC, []
    for passo, giro, larg, saia, teto in ((.52, VIRA / 2, .998, .9, 10.14), (.5, VIRA, .96, .95, 9.9), (.28, VIRA, .875, 1.1, 9.45), (.12, VIRA, .76, 1.4, 8.95)):
        a = math.radians(giro)
        x, z = x - passo * math.cos(a), z + passo * math.sin(a)
        out.append((x, z, giro, larg, saia, teto))
    return out


BICO = _bico()
VOLTAS = [(7.0, ZC, 0, .84, 1.3, 9.35), (6.88, ZC, 0, .945, 1.0, 9.9), (6.45, ZC, 0, 1, .9, TETO), (pz.SHOP_WINDOW["x"][1], ZC, 0, 1, .9, TETO), (pz.SHOP_WINDOW["x"][0], ZC, 0, 1, .9, TETO),
          (pz.DOOR["x"][1], ZC, 0, 1, .9, TETO), (pz.DOOR["x"][0], ZC, 0, 1, .9, TETO)] + BICO


def meia_volta(volta, lado):
    x, z, giro, larg, saia, teto = volta
    a = math.radians(giro)
    pts = []
    for w, y in SECAO:
        y = 5 + (y - 5) * (teto - 5) / (TETO - 5) if y > 5 else (y if y > 2.5 else saia + (y - .9) * (2.5 - saia) / 1.6)
        w *= larg * lado
        pts.append((x + w * math.sin(a), y, z + w * math.cos(a)))
    return pts


def shape_casco(bm, faixa, voltas, vaos=(), pontas=(True, True)):
    """Uma faixa da casca (as linhas da SECAO de faixa[0] a faixa[1]), dos dois lados e nas duas pontas. vaos: os quadrados abertos do lado da
    praça, (volta, linha)."""
    a, b = faixa
    lados = {}
    for s in (1, -1):
        lados[s] = [[bm.verts.new(p) if s == 1 or SECAO[j + a][0] > 0 else None for j, p in enumerate(meia_volta(v, s)[a:b + 1])] for v in voltas]
    for i, v in enumerate(voltas):  # o meio do teto é um ponto só
        for j in range(b - a + 1):
            if lados[-1][i][j] is None:
                lados[-1][i][j] = lados[1][i][j]
    for s in (1, -1):
        g = lados[s]
        for i in range(len(voltas) - 1):
            for j in range(b - a):
                if s == 1 and (i, j + a) in vaos:
                    continue
                f = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])
                bm.faces.new(f if s == -1 else f[::-1])
    for i, tem, s in ((0, pontas[0], 1), (len(voltas) - 1, pontas[1], -1)):
        for j in range(b - a) if tem else ():
            f = [lados[1][i][j], lados[-1][i][j], lados[-1][i][j + 1], lados[1][i][j + 1]]
            f = [p for n, p in enumerate(f) if p not in f[:n]]
            bm.faces.new(f if s == 1 else f[::-1])


def shape_sala(bm, x, y, z, faces):
    """As paredes de dentro de uma caixa, viradas para dentro. faces: quais (E esquerda, D direita, F fundo, C chão, T teto)."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    todas = {"E": ((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)), "D": ((x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (x1, y0, z0)),
             "F": ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)), "C": ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)),
             "T": ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))}
    for f in faces:
        bm.faces.new([bm.verts.new(p) for p in todas[f]])


def rebite(q, cor, pos, para=(0, 0, 1), r=.11):
    q.dome("Rebite", cor, r, r * .5, pos=pos, rot=aim(Vector(para)), segments=6, rings=1, **METAL)


def remendo(q, cor, pos, w, h, giro, mat=METAL, grosso=.07):
    """Uma chapa remendada, de cantos redondos, com um rebite em cada canto; olha para +Z."""
    g = Q(q, pos, (0, 0, giro))
    g.aberta("Remendo", cor, k.shape_placa, contorno=k.ret(-w / 2, w / 2, -h / 2, h / 2, .16, 1), fundo=grosso, borda=.03, costas=False, **mat)
    for u in (-1, 1):
        for v in (-1, 1):
            rebite(g, ACO2, (u * (w / 2 - .2), v * (h / 2 - .2), grosso - .01))


def casca(m):
    q = Q(m)
    vaos = {(3, 3), (3, 4), (5, 0), (5, 1), (5, 2), (5, 3)}
    for faixa, cor in (((0, 2), TURQ), ((2, 3), AMARELO), ((3, 5), CREME), ((5, 10), LARANJA)):
        q.aberta("Onibus", cor, shape_casco, faixa=faixa, voltas=VOLTAS, vaos=vaos)
    # o escuro de baixo, para não se ver a grama através do ônibus
    q.box("Baixo", ESCURO, (14.4, 1.1, 6.6), (-.2, .55, ZC - .1))
    # a calha do teto, dos dois lados, por cima da emenda do creme com o laranja
    for s in (1, -1):
        linha = [(p[5][0], p[5][1] + .02, p[5][2]) for p in (meia_volta(v, s) for v in VOLTAS)]
        q.tube("Calha", LARANJA2, [linha[2]] + linha[6:-1], .16, segments=5, cap_rings=1)
    # por dentro: o painel azul no fundo, as paredes quentes, o teto e o chão
    x0, x1 = pz.SHOP_WINDOW["x"]
    q.aberta("Painel", PAINEL, shape_sala, x=(x0 - .4, x1 + .2), y=(1.0, 8.3), z=(-3.1, .3), faces="F")
    q.aberta("Dentro", AMBAR, shape_sala, x=(x0 - .4, x1 + .2), y=(1.0, 8.3), z=(-3.1, .3), faces="EDTC")
    # a moldura do vão, de cantos redondos
    u0, u1, v0, v1 = x0, x1, *pz.SHOP_WINDOW["y"]
    fora = lp.rounded_outline([(u0 - .34, v0 - .3), (u1 + .34, v0 - .3), (u1 + .34, v1 + .3), (u0 - .34, v1 + .3)], .7, 3)
    dentro = lp.rounded_outline([(u0 + .06, v0 + .02), (u1 - .06, v0 + .02), (u1 - .06, v1 - .06), (u0 + .06, v1 - .06)], .55, 3)
    q.aberta("Moldura", TURQ2, k.shape_moldura, fora=fora, dentro=dentro, w0=.1, w1=.62, borda=.24, costas=False)
    # as três lâmpadas quentes penduradas por dentro, na frente do painel: a luz de verdade fica na âncora (world.build_junkshop)
    for x in (-1.55, 1.3, 4.6):
        q.aberta("Cupula", VERMELHO, k.shape_torno, pos=(x, 7.62, -1.2), perfil=[(.52, 0), (.12, .4), (.1, .66)], seg=9, topo=False)
        q.dome("Lampada", LUZ, .4, .34, (x, 7.64, -1.2), (180, 0, 0), segments=9, rings=2, **NEON)


# --------------------------------------------------------------------------------------------------------------------------------------------- a cara


def cara(m):
    """A cara cansada: a frente do ônibus olha para -Z no quadro `g` (o -X dele é o lado da praça)."""
    x, z, giro, *_ = BICO[-1]
    g = Q(m, (x, 0, z), (0, 90 + giro, 0))
    # o para-brisa em duas folhas, a de longe remendada com fita
    for s in (-1, 1):
        u0, u1 = sorted((s * .1, s * 2.42))
        g.aberta("Borracha", ESCURO, k.shape_placa, pos=(0, 0, .02), rot=(0, 180, 0), contorno=k.ret(u0, u1, 5.0, 7.75, .5, 2), fundo=.18, borda=.06, costas=False)
        g.aberta("Vidro", VIDRO, k.shape_placa, pos=(0, 0, -.14), rot=(0, 180, 0), contorno=k.ret(u0 + .2, u1 - .2, 5.2, 7.55, .36, 2), fundo=.05, costas=False)
    for a, w in ((-1.55, .3), (-1.0, .16)):  # o brilho do vidro
        g.aberta("Brilho", BRANCO, k.shape_grade, linhas=[[(a - w, 5.35, -.2), (a, 5.35, -.2)], [(a + .62 - w, 7.4, -.2), (a + .62, 7.4, -.2)]], para=(0, 0, -1))
    for torto in (38, -52):
        g.box("Fita", AMARELO, (1.5, .3, .06), (1.35, 6.35, -.2), (0, 0, torto))
    # o farol de perto aceso, com a pálpebra de lata pesada; o de longe pulou da órbita e pende pelo fio
    for s, y in ((-1, 3.55), (1, 3.55)):
        c = (s * 1.72, y, -.06)
        g.aberta("Orbita", ACO, k.shape_torno, pos=c, rot=(90, 0, 0), perfil=[(.82, -.15), (.82, .15)], seg=12, topo=False, **METAL)
        g.torus("Orbita", ACO, .74, .13, (c[0], c[1], c[2] - .16), (90, 0, 0), segments=12, tube_segments=4, **METAL)
        if s > 0:
            g.dome("Soquete", ESCURO, .64, .05, (c[0], c[1], -.21), (-90, 0, 0), segments=12, rings=1)
            fio, _ = curve([(c[0], y - .1, -.22), (c[0] - .05, y - .15, -.6), (c[0] - .1, y - .8, -.62), (c[0] - .22, y - 1.2, -.42)], [.07] * 4, 2)
            g.tube("Fio", VERMELHO, fio, .075, segments=4, cap_rings=1)
            h = Q(g, (c[0] - .34, y - 1.6, -.38), (28, 0, 12), .9)
            h.cylinder("Orbita", ACO, .34, .6, (0, 0, .1), axis="Z", segments=11, radius2=.42, **METAL)
            h.dome("Olho", BRANCO, .55, .24, (0, 0, -.05), (-90, 0, 0), segments=11, rings=2)
            h.dome("Pupila", ESCURO, .22, .06, (.08, -.12, -.25), (-90, 0, 0), segments=8, rings=1)
        else:
            g.dome("Farol", C("FFF3B8"), .66, .34, (c[0], c[1], -.2), (-90, 0, 0), segments=12, rings=3, **NEON)
            g.dome("Pupila", ESCURO, .25, .07, (c[0] - .1, c[1] - .14, -.5), (-90, 0, 0), segments=9, rings=1)
            palpebra = [[(c[0] + .76 * math.cos(math.radians(t)) * math.cos(math.radians(p)), c[1] + .02 + .76 * math.sin(math.radians(p)), -.2 - .46 * math.sin(math.radians(t)) * math.cos(math.radians(p)))
                         for t in range(0, 181, 30)] for p in (6, 34, 62, 88)]
            g.aberta("Palpebra", TURQ2, k.shape_grade, linhas=palpebra, para=(0, .4, -1))
    # a grade do motor: o narigão, com as barras
    g.aberta("Borracha", ESCURO, k.shape_placa, rot=(0, 180, 0), contorno=k.ret(-.78, .78, 2.35, 4.2, .42, 2), fundo=.16, borda=.05, costas=False)
    for i in range(4):
        g.box("Orbita", ACO, (1.2, .16, .16), (0, 2.68 + .4 * i, -.17), **METAL)
    # o para-choque torto: a boca
    boca = [(-2.8, 1.8, .75), (-2.45, 1.55, .1), (-1.4, 1.3, -.28), (0, 1.45, -.36), (1.4, 1.2, -.28), (2.3, 1.5, .06), (2.6, 1.85, .5)]
    g.tube("Parachoque", ACO, boca, .28, segments=7, cap_rings=1, **METAL)
    for u, y in ((-1.05, 1.36), (1.05, 1.27)):
        g.capsule("Parachoque", ACO, .45, .23, (u, y, -.52), (0, 0, -6), segments=6, rings=1, **METAL)
    # o quebra-sol: a aba de lata por cima do vidro, caída para o lado de longe
    aba = [[(u, 8.12 - .035 * u - .16 * d, .16 - .85 * d * (1 - .5 * (u / 3.1) ** 4)) for u in (-2.7, -1.6, 0, 1.6, 2.7)] for d in (0, 1)]
    g.aberta("Aba", LARANJA2, k.shape_grade, linhas=aba, para=(0, 1, 0))
    g.aberta("Aba", LARANJA2, k.shape_grade, linhas=[[(a, b - .1, c) for a, b, c in linha] for linha in aba], para=(0, -1, 0))
    g.tube("Aba", LARANJA2, [(a, b - .05, c) for a, b, c in aba[1]], .1, segments=5, cap_rings=1)


def roda(q, pos, giro, r=1.0, murcho=.0, seg=12):
    """Uma roda em pé que olha para +Z, com a calota de aço."""
    g = Q(q, pos, (0, giro, 0), (1, 1 - murcho, 1))
    g.aberta("Pneu", PNEU, k.shape_torno, rot=(90, 0, 0), perfil=[(r * .8, -.32), (r, -.2), (r, .16), (r * .84, .34), (r * .58, .3), (r * .52, .1)], seg=seg, topo=False)
    g.dome("Calota", ACO, r * .58, .2, (0, 0, .1), (90, 0, 0), segments=seg, rings=1 if seg < 10 else 2, **METAL)
    g.dome("Calota2", AMARELO, r * .2, .1, (0, 0, .27), (90, 0, 0), segments=7, rings=1)


def lateral(m):
    """O que vai nas duas laterais: as rodas, os remendos, o espelho e as janelas do lado da grama."""
    q = Q(m)
    # a roda da frente, murcha, com o para-lama abraçado nela
    g = Q(q, (-7.88, .94, .22), (0, 8, 0))
    roda(g, (0, 0, .02), 0, 1.0, .06, 13)
    g.tube("Paralama", LARANJA, [(1.2 * math.cos(math.radians(t)), .02 + 1.2 * math.sin(math.radians(t)), .1) for t in range(2, 179, 25)], .2, segments=5, cap_rings=1)
    # os remendos do lado da praça: no bico e na coluna
    remendo(q, AMARELO2, (-7.56, 5.1, .4), 1.05, 1.3, 8, {})
    remendo(q, ACO, (-3.8, 5.4, .38), .62, 1.9, -2)
    # o espelhão, no braço dobrado
    q.tube("Braco", ACO2, [(-7.8, 7.72, .3), (-7.9, 7.84, .95), (-7.95, 7.5, 1.25)], .09, segments=5, cap_rings=1, **METAL)
    Q(q, (-7.95, 6.86, 1.3), (0, -20, 4)).capsule("Espelho", LARANJA2, .7, .42, scale=(1, 1, .5), segments=9, rings=2)
    # o lado da grama: três janelas, duas rodas e um remendo
    for x in (-4.6, -.2, 4.2):
        g = Q(q, (x, 0, FUNDO - .02), (0, 180, 0))
        g.aberta("Moldura", TURQ2, k.shape_placa, contorno=k.ret(-1.85, 1.85, 4.6, 7.3, .5, 1), fundo=.12, costas=False)
        g.aberta("Vidro", VIDRO, k.shape_placa, pos=(0, 0, .1), contorno=k.ret(-1.63, 1.63, 4.82, 7.08, .36, 1), fundo=.04, costas=False)
    for x in (-5.6, 4.6):
        roda(q, (x, 1.0, FUNDO - .02), 180, 1.0, .04, 8)
    remendo(Q(q, (0, 0, FUNDO - .02), (0, 180, 0)), AMARELO2, (.2, 2.35, .02), 1.6, 1.2, 6, {})


# -------------------------------------------------------------------------------------------------------------------------------------------- a porta


def porta(m):
    (x0, x1), (y0, y1) = pz.DOOR["x"], pz.DOOR["y"]
    q = Q(m)
    # o vão aceso atrás dela, com os degraus de subir
    q.aberta("Dentro", AMBAR, shape_sala, x=(x0 - .06, x1 + .06), y=(y0 - .04, y1), z=(-2.2, .36), faces="EDFCT")
    for i in range(2):
        q.box("Subida", TURQ2, (x1 - x0 + .1, .75, .8), ((x0 + x1) / 2, y0 + .3 + .75 * i, -.75 - .8 * i))
    fora = lp.rounded_outline([(x0 - .3, y0 - .1), (x1 + .3, y0 - .1), (x1 + .3, y1 + .34), (x0 - .3, y1 + .34)], [.1, .1, .75, .75], 2)
    dentro = lp.rounded_outline([(x0, y0 - .06), (x1, y0 - .06), (x1, y1), (x0, y1)], [.02, .02, .5, .5], 2)
    q.aberta("Moldura", TURQ2, k.shape_moldura, fora=fora, dentro=dentro, w0=.1, w1=.56, borda=.24, costas=False)
    # as duas folhas: a moldura amarela, o vidro comprido em cima, a chapa embaixo e a barra de puxar
    meio, z = (x0 + x1) / 2, pz.DOOR["hinges"]["PortaA"][2]
    for label, a, b, s in (("PortaA", x0 + .04, meio - .02, 1), ("PortaB", meio + .02, x1 - .04, -1)):
        m.spin(label, *pz.SPIN[m.name][label])
        c, w, alto = (a + b) / 2, b - a, y1 - y0 - .06
        folha = lp.rounded_outline([(-w / 2, 0), (w / 2, 0), (w / 2, alto), (-w / 2, alto)], [0, 0, .45 if s < 0 else 0, .45 if s > 0 else 0], 2)
        q.slab(label, AMARELO, folha, .16, (c, y0 + .02, z), plane="XY", bevel=.05, segments=1)
        for lado in (0, 180):
            Q(q, (c, y0, z), (0, lado, 0)).aberta(label, VIDRO, k.shape_placa, pos=(0, 0, .07), contorno=k.ret(-w / 2 + .24, w / 2 - .24, 2.35, 5.75, .3, 2), fundo=.05, costas=False)
        q.tube(label, ACO, [(c + s * (w / 2 - .14), y0 + 2.3, z + .16), (c + s * (w / 2 - .14), y0 + 4.3, z + .16)], .08, segments=5, cap_rings=1, **METAL)
        q.aberta(label, TURQ, k.shape_placa, pos=(c, y0 + 1.2, z + .07), contorno=k.ret(-w / 2 + .21, w / 2 - .21, -.66, .66, .14, 1), fundo=.05, costas=False)
    (a0, _, a2), (b0, b1, b2) = pz.DOOR["step"]
    m.separate("Degrau")
    q.box("Degrau", ACO2, (b0 - a0, .26, b2 - a2), ((a0 + b0) / 2, b1 - .13, (a2 + b2) / 2), bevel=.1, **METAL)
    for x in (a0 + .35, b0 - .35):
        q.box("Degrau", ACO2, (.24, b1 - .2, .9), (x, (b1 - .2) / 2, (a2 + b2) / 2 - .05), **METAL)


# ------------------------------------------------------------------------------------------------------------------------------- o balcão e o toldo


def balcao(m):
    q = Q(m)
    (cx, cy, cz), (w, h, d) = pz.COUNTER["center"], pz.COUNTER["size"]
    topo = cy + h / 2
    # o tampo: o pedaço da lateral, deitado; por cima o lado de dentro (creme), na beirada a faixa amarela
    ponta = [(cx - w / 2, .5), (cx + w / 2, .5), (cx + w / 2, cz + d / 2 + .12), (cx - w / 2, cz + d / 2 + .12)]
    q.slab("Balcao", TURQ, lp.rounded_outline(ponta, [0, 0, .7, .7], 3), .34, (0, topo - .1, 0), plane="XZ", bevel=.12, segments=1)
    tampo = [(cx - w / 2 + .3, .45), (cx + w / 2 - .3, .45), (cx + w / 2 - .3, cz + d / 2 - .16), (cx - w / 2 + .3, cz + d / 2 - .16)]
    q.prism("Tampo", CREME, lp.rounded_outline(tampo, [0, 0, .5, .5], 2), .12, (0, topo + .05, 0), plane="XZ")
    q.tube("Friso", AMARELO, [(cx - w / 2 + .75, topo - .1, cz + d / 2 + .13), (cx + w / 2 - .75, topo - .1, cz + d / 2 + .13)], .1, segments=5, cap_rings=1)
    # em cima do que ele se apoia: duas pilhas de pneus e o tambor
    for s in (-1, 1):
        for i in range(3):
            pneu = [(.82, .02), (1.15, .27), (1.15, .73), (.82, .98)]
            q.aberta("Pneu", PNEU, k.shape_torno, pos=(cx + s * (w / 2 - 1.35) + (.1 if i == 1 else -.04), .98 * i, cz + .1), perfil=pneu, seg=11, topo=False)
    tambor = [(1.0, .02), (1.0, .92), (1.1, 1.0), (1.1, 1.1), (1.0, 1.18), (1.0, 1.95), (1.1, 2.03), (1.1, 2.13), (1.0, 2.21), (1.0, 2.96)]
    q.aberta("Tambor", VERMELHO, k.shape_torno, pos=(cx, 0, cz + .1), perfil=tambor, seg=12, topo=False)
    # a balança de sucata: o relógio num pé e o prato com uma engrenagem
    g = Q(q, (-2.15, topo + .1, 1.5), (0, 8, 0), .82)
    g.box("Balanca", VERMELHO, (1.5, .3, 1.1), (0, .15, 0), bevel=.1)
    g.cylinder("Balanca", VERMELHO, .7, .2, (0, .6, 0), segments=6)
    g.cylinder("Balanca", VERMELHO, .3, .62, (0, 1.35, .02), axis="Z", segments=12)
    g.dome("Mostrador", BRANCO, .5, .06, (0, 1.35, .16), (90, 0, 0), segments=12, rings=1)
    g.prism("Ponteiro", ESCURO, [(-.06, -.12), (.06, -.12), (.0, .4)], .04, (0, 1.35, .24), (0, 0, -38), plane="XY")
    g.aberta("Prato", ACO, k.shape_torno, pos=(0, 2.0, 0), perfil=[(.12, -.08), (.82, .16), (0, .06)], seg=12, **METAL)
    dente = [(r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for i in range(6) for t, r in ((60 * i - 18, .48), (60 * i - 11, .67), (60 * i + 11, .67), (60 * i + 18, .48))]
    g.prism("Engrenagem", AMARELO2, dente, .26, (.06, 2.3, 0), (12, 20, 0), plane="XZ")
    # a campainha
    g = Q(q, (4.9, topo + .1, 1.7))
    g.cylinder("Campainha", ESCURO, .12, .5, (0, .06, 0), segments=11)
    g.dome("Prato", ACO, .42, .34, (0, .12, 0), segments=11, rings=3, **METAL)
    g.sphere("Campainha", VERMELHO, .11, (0, .5, 0), segments=6, rings=4)


def toldo(m):
    """Três capôs de carro no lugar do toldo, cada um torto para um lado, na escora de ferro."""
    q = Q(m)
    for x, w, cor, giro, cai, yaw in ((-1.72, 3.35, AZUL, 2.5, 19, 1), (1.62, 3.2, AMARELO, -3, 15, -2), (4.92, 3.3, VERDE, 2, 21, 2)):
        g = Q(q, (x, 8.42, .4), (cai, yaw, giro))
        d = 2.45
        cont = lp.rounded_outline([(-w / 2 + .1, 0), (w / 2 - .1, 0), (w / 2 - .15, d), (-w / 2 + .15, d)], [0, 0, .95, .95], 3)
        g.slab("Capo", cor, cont, .2, plane="XZ", bevel=.08, segments=1)
        for s in (-1, 1):  # os dois vincos
            g.tube("Capo", cor, [(s * w * .27, .08, .3), (s * w * .22, .09, d - .5)], .13, segments=4, cap_rings=1)
        q.limb("Escora", ACO2, (x, 7.55, .55), (x + .02, 8.32 - math.sin(math.radians(cai)) * 1.5, 1.8), .075, segments=5, rings=1, **METAL)


# ------------------------------------------------------------------------------------------------------------------- as armas do jogo, penduradas


def sola(e=1.0):
    meia = [(-.85, .1), (-.72, .34), (-.42, .43), (-.08, .36), (.2, .31), (.55, .34), (.76, .24), (.85, .08)]
    return [(w * e, -y * e) for y, w in meia] + [(-w * e, -y * e) for y, w in meia[::-1]]


def arma_chinelo(q, r):
    """Cada arma olha para +Z, em pé, com o meio na origem, perto de 3 studs."""
    g = Q(q, scale=1.75)
    g.prism(r, VERDE, sola(), .15, (0, 0, .02), plane="XY")
    g.aberta(r, LIMA, k.shape_placa, pos=(0, 0, .09), contorno=sola(.86), fundo=.05, costas=False)
    for s in (-1, 1):
        g.tube(r, AMARELO, [(0, .42, .12), (s * .08, .34, .3), (s * .24, .1, .3), (s * .34, -.08, .1)], .08, segments=4, cap_rings=1)


def arma_taco(q, r, metal=False):
    g = Q(q, (0, -1.72, 0))
    if metal:
        g.aberta(r, ACO, k.shape_torno, perfil=[(.2, .9), (.24, 1.5), (.36, 2.3), (.42, 2.9), (.4, 3.28), (.22, 3.44), (0, 3.46)], seg=10, **METAL)
        g.aberta(r, ESCURO, k.shape_torno, perfil=[(0, -.18), (.26, -.12), (.26, .02), (.21, .06), (.22, 1.05)], seg=10)
        g.aberta(r, AMARELO, k.shape_torno, perfil=[(.3, 1.6), (.34, 1.82)], seg=10)
        g.aberta(r, VERMELHO, k.shape_torno, perfil=[(.34, 1.96), (.38, 2.18)], seg=10)
        return
    g.aberta(r, MADEIRA, k.shape_torno, perfil=[(.19, .8), (.24, 1.5), (.38, 2.3), (.46, 2.9), (.43, 3.26), (.24, 3.44), (0, 3.46)], seg=10)
    g.aberta(r, VERMELHO, k.shape_torno, perfil=[(.22, .05), (.22, 1.0), (.19, 1.02)], seg=10)
    g.aberta(r, MADEIRA, k.shape_torno, perfil=[(0, -.18), (.27, -.12), (.27, .02), (.2, .08)], seg=10)


def arma_pe_de_cabra(q, r):
    pts = [(-.3, -1.35, 0), (-.3, 1.05, 0)] + [(.12 - .42 * math.cos(math.radians(t)), 1.05 + .42 * math.sin(math.radians(t)), 0) for t in (45, 90, 135)] + [(.54, .86, 0)]
    q.tube(r, VERMELHO, pts, .17, segments=6, cap_rings=1)
    q.limb(r, ACO, (-.3, -1.4, 0), (-.2, -1.68, 0), .16, .07, segments=6, rings=1, **METAL)
    for s in (-1, 1):
        q.limb(r, ACO, (.54, .84, 0), (.56 + s * .11, .55, 0), .13, .05, segments=5, rings=1, **METAL)


def arma_estilingue(q, r):
    g = Q(q, (0, -.62, 0), scale=1.45)
    g.tube(r, MADEIRA2, [(0, -.55, 0), (0, .4, 0)], [.17, .19], segments=6, cap_rings=1)
    g.cylinder(r, ESCURO, .5, .21, (0, -.2, 0), segments=6)
    for s in (-1, 1):
        g.tube(r, MADEIRA2, [(0, .32, 0), (s * .24, .62, 0), (s * .44, .98, 0), (s * .5, 1.38, 0)], [.18, .16, .14, .13], segments=6, cap_rings=1)
        g.tube(r, LARANJA, [(s * .52, 1.24, .06), (s * .42, 1.1, .2), (0, .78, .26)], [.13, .07, .07], segments=4, cap_rings=1)
    g.sphere(r, ACO2, .17, (0, .78, .28), segments=7, rings=4, **METAL)


def arma_pistola(q, r):
    g = Q(q, (.12, -.72, 0), scale=1.5)
    lado = lambda pts: [(-z, y) for z, y in pts]  # noqa: E731  (a boca aponta para +X)
    g.slab(r, AZUL, lp.rounded_outline(lado([(.44, .4), (.44, 1.08), (-1.4, 1.08), (-1.4, .4)]), .14, 1), .5, plane="XY", bevel=.08, segments=1)
    g.prism(r, VIDRO, lado([(.32, 1.06), (.26, 1.24), (-1.18, 1.24), (-1.24, 1.06)]), .34, plane="XY")
    g.slab(r, ESCURO, lp.rounded_outline(lado([(-.26, .5), (.34, .5), (.46, -.6), (-.12, -.6)]), .12, 1), .44, plane="XY", bevel=.07, segments=1)
    g.cylinder(r, LARANJA, .4, .3, (1.5, .74, 0), axis="X", segments=11)
    g.tube(r, AZUL, [(.24, .42, 0), (.34, .08, 0), (.66, .06, 0), (.8, .42, 0)], .07, segments=4, cap_rings=1)
    g.box(r, LARANJA, (.12, .3, .12), (.5, .3, 0), (0, 0, 8))


ARMAS = (arma_chinelo, arma_taco, arma_pe_de_cabra, arma_estilingue, lambda q, r: arma_taco(q, r, True), arma_pistola)  # a ordem do Config.Weapons


def armas(m):
    """As armas no painel, em volta do lugar do Gambá: grandes, para se reconhecerem de longe."""
    q, z = Q(m), -2.72
    for i, x, y, giro, e in ((0, -2.35, 5.75, 10, .98), (1, -.72, 5.7, -9, 1.02), (2, .72, 5.72, 6, .98), (4, 3.25, 7.05, -84, .98), (5, 5.3, 5.2, 14, .72), (3, 1.98, 5.6, -4, .82)):
        ARMAS[i](Q(q, (x, y, z), (0, 0, giro), e), "Arma")


# ----------------------------------------------------------------------------------------------------------------------- o guindaste, o ímã e a pilha


def shape_carro(bm, w, h, d, amassa=.16):
    """Um carrinho prensado, de frente para +Z: a casca por voltas de trás para a frente, com o teto afundado no meio."""
    def volta(z, larg, y0, y1, fundo):
        a = w / 2 * larg
        meia = [(a - .1 * w, y0), (a, y0 + .13 * h), (a, y1 - .24 * h), (a - .12 * w, y1 - .02 * h)]
        return [(x, y, z) for x, y in meia] + [(0, y1 - fundo, z)] + [(-x, y, z) for x, y in meia[::-1]]
    voltas = [volta(-d * .5, .88, .12 * h, .6 * h, 0), volta(-d * .38, 1.0, .04 * h, .7 * h, .04 * h), volta(-d * .26, .96, .04 * h, h, amassa * h * .7), volta(d * .02, .97, .04 * h, .97 * h, amassa * h * 1.5),
              volta(d * .14, 1.0, .04 * h, .7 * h, .05 * h), volta(d * .42, 1.0, .05 * h, .62 * h, .02 * h), volta(d * .5, .9, .14 * h, .48 * h, 0)]
    vs = [[bm.verts.new(p) for p in v] for v in voltas]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], b[i], b[j], a[j]))
    bm.faces.new(vs[0])
    bm.faces.new(vs[-1][::-1])


def carro_amassado(q, r, cor, pos, giro, w=2.35, h=1.16, d=2.9, tomba=0.0):
    """Um carrinho prensado de frente para +Z: a cara dele é a de quem levou um susto."""
    g = Q(q, pos, (0, giro, tomba))
    g.add(r, cor, shape_carro, w=w, h=h, d=d)
    e = w / 2.35
    g.aberta(r, VIDRO, k.shape_grade, linhas=[[(u * w * .37, y * h + .02 - f * h * (1 - abs(u)), z * d + .05) for u in (-1, 0, 1)] for y, z, f in ((.74, .125, .03), (.89, .045, .13))], para=(0, .4, 1))
    for s in (-1, 1):
        g.dome(r, BRANCO, .27 * e, .13 * e, (s * w * .29, .36 * h, d * .475), (90, 0, 0), segments=9, rings=2)
        g.dome(r, ESCURO, .12 * e, .04 * e, (s * w * .29 + .04 * e, .36 * h - .02, d * .475 + .12 * e), (90, 0, 0), segments=6, rings=1)
        g.cylinder(r, ESCURO, .26 * e, .33 * e, (s * (w / 2 - .02), .27 * h, d * .22), (0, 0, s * 7), axis="X", segments=8)
    g.tube(r, ESCURO, [(-w * .14, .19 * h, d * .5), (0, .25 * h, d * .515), (w * .14, .17 * h, d * .5)], .055 * e, segments=4, cap_rings=1)


def pilha(m):
    """Os três carros prensados, um em cima do outro, de cara para a praça (dentro da plaza.PILE)."""
    m.separate("Carros")
    q = Q(m)
    cx, cz = pz.PILE["center"]
    x = cx + pz.PILE["size"][0] / 2 - 1.2
    for i, (cor, dx, giro, dz) in enumerate(((AZUL, 0, 3, 0), (AMARELO, -.08, -7, .04), (VERMELHO, .02, 6, -.03))):
        carro_amassado(q, "Carros", cor, (x + dx, .02 + 1.11 * i, cz + dz), giro)


def guindaste(m):
    q = Q(m)
    b, t = Vector(pz.SHOP_CRANE["base"]), Vector(pz.SHOP_CRANE["tip"])
    q.cylinder("Torre", ACO2, .5, 1.3, tuple(b), segments=12, **METAL)
    q.box("Torre2", AMARELO, (1.9, 1.4, 1.7), (b.x - .25, b.y + .9, b.z), (0, -26, 0), bevel=.3)
    pe = Vector((b.x + .1, b.y + 1.1, b.z + .05))
    d = t - pe
    g = Q(q, tuple(pe), aim(d))
    n = d.length
    for y0, y1, w, cor in ((-.6, n * .5, 1.2, AMARELO), (n * .46, n * .8, .92, AMARELO2), (n * .76, n + .1, .66, AMARELO)):
        g.box("Lanca", cor, (w, y1 - y0, w), (0, (y0 + y1) / 2, 0), bevel=.16)
    for y in (1.05, 2.35):  # as faixas pretas
        g.box("Faixa", ESCURO, (1.27, .46, 1.27), (0, y, 0), bevel=.16)
    q.limb("Pistao", ACO, (b.x + .6, b.y + .4, b.z + .4), tuple(pe + d * .4), .2, segments=6, rings=1, **METAL)
    q.cylinder("Polia", ESCURO, .36, .62, (t.x, t.y, t.z), (0, 60, 0), axis="Z", segments=12)
    q.cylinder("Polia2", ACO, .44, .28, (t.x, t.y, t.z), (0, 60, 0), axis="Z", segments=7, **METAL)
    # o cabo frouxo, que faz a barriga por cima da lança até a roldana
    lado = Vector((0, 1, 0)) - d.normalized() * d.normalized().y
    folga = [pe + d * a + lado.normalized() * f for a, f in ((-.02, 1.15), (.26, .86), (.55, .82), (.8, 1.0), (1.0, .66))]
    q.tube("Cabo", ESCURO, [tuple(p) for p in folga], .09, segments=4, cap_rings=1)
    # o ímã com o carrinho, tudo num rótulo: gira em volta do cabo e balança
    x, z = pz.SHOP_MAGNET["at"]
    topo, baixo = pz.SHOP_MAGNET["top"], pz.SHOP_MAGNET["bottom"]
    m.spin("Ima", *pz.SPIN[m.name]["Ima"])
    q.cylinder("Ima", ESCURO, t.y - topo - .1, .1, (x, (t.y + topo) / 2, z), segments=5)
    q.aberta("Ima", VERMELHO, k.shape_torno, pos=(x, topo - 1.0, z), perfil=[(1.12, 0), (1.18, .4), (1.0, .62), (.36, .78), (.22, 1.0), (.0, 1.02)], seg=14)
    q.cylinder("Ima", ACO, .26, 1.2, (x, topo - 1.08, z), segments=14, **METAL)
    carro_amassado(q, "Ima", ROSA, (x, baixo, z), 25, 1.54, 1.1, 1.92, 7)


# --------------------------------------------------------------------------------------------------------------------------------------------- o nome

CORES_NOME = (C("FFFFFF"), C("FFD23F"), C("6FE0D2"), C("FF9A4D"))
NOMES = {"Pt": "FERRO-VELHO", "En": "JUNK SHOP"}  # o SIGN_JUNKSHOP do Strings nos dois idiomas


def letreiro(m):
    """O nome em letras de sucata, cada uma de um tamanho e de um jeito, em pé na frente do teto, com o contorno escuro colado nelas. Tudo que é do nome
    (as cores e o contorno) tem o rótulo do idioma (NomePt e NomeEn: a tela mostra só o da pessoa); o trilho de lâmpadas e os pés servem para os dois."""
    q = Q(m)
    cx, cy, z = -1.05, 10.72, .5
    pula = lambda i: ((.12, -4), (-.1, 3), (.06, 2), (-.06, -3), (.14, 4), (0, 0), (.1, -3), (-.1, 4), (.05, -2), (-.08, 3), (.12, -4))[i % 11]  # noqa: E731
    for lingua, texto in NOMES.items():
        m.separate("Nome" + lingua)
        letras, redondas = (Letras3D.escreve(texto, "LilitaOne-Regular", 2.75, (cx, cy), 14.4, 1.02, tol=tol, pulo=pula) for tol in (.048, .012))
        letras = [fina if fina["ch"] == "O" else grossa for grossa, fina in zip(letras, redondas)]  # o O com o contorno redondo de verdade
        lugar = lp.place((0, 0, z))
        Letras3D.contorno(m, "Nome" + lingua, letras, .27, ESCURO, -.22, .16, lugar, tol=.13, costas=True)
        Letras3D.corpo(m, "Nome" + lingua, letras, BRANCO, .15, .42, .1, lugar=lugar, cores=CORES_NOME)
    # os pés de cano e o trilho de lâmpadas, que acendem em corrida (LampA, LampB, LampC)
    for x in (-7.2, -3.1, 1.0, 5.1):
        q.limb("Cano", ACO2, (x, 8.3, .1), (x, 10.6, .12), .11, segments=5, rings=1, **METAL)
    q.tube("Cano", ACO2, [(-8.0, 8.95, .62), (5.9, 8.95, .62)], .12, segments=5, cap_rings=1, **METAL)
    for label in ("LampA", "LampB", "LampC"):
        m.separate(label)
    for i in range(12):
        q.dome("Lamp" + "ABC"[i % 3], LUZ, .23, .3, (-7.7 + 13.3 * i / 11, 8.95, .66), (90, 0, 0), segments=10, rings=2, **NEON)


# ---------------------------------------------------------------------------------------------------------------------- o gambá que vende

PELO, PELO2, CARA, MASCARA = C("9A92AC"), C("6B627F"), C("FFF3E2"), C("33293F")
ROSINHA, VINHO, JEANS, COURO = C("F79AA6"), C("7A1F38"), C("3D5DA8"), C("7A4526")
LATAO, LENTE, OURO = C("E2A334"), C("2E9C74"), C("FFCB3A")
CABECA = ((0, 3.52, -0.08), (.84, .72, .72))  # o centro e os meios-eixos
OLHOS = ((.35, 3.76, -.62), (.235, .275, .2))


BOCA = dict(z=-.64, w=.5, d=.65, canto=70)  # a boca corre numa elipse em volta do focinho, de canto a canto (graus)


def na_boca(lon, y, e=1.0):
    a = math.radians(lon)
    return (BOCA["w"] * e * math.sin(a), y, BOCA["z"] - BOCA["d"] * e * math.cos(a))


def labio(lon, cima):
    """A altura do lábio de cima ou do de baixo: os dois sobem até se encontrar no canto (é o sorriso)."""
    t = (lon / BOCA["canto"]) ** 2
    return 3.14 + .15 * t if cima else 2.92 + .37 * t


def shape_dentes(bm, lons, fundo, e=.985):
    """Os dentinhos pontudos pendurados no lábio de cima, virados para fora."""
    for a, b in zip(lons, lons[1:]):
        m = (a + b) / 2
        bm.faces.new([bm.verts.new(p) for p in (na_boca(a, labio(a, True) + .03, e), na_boca(b, labio(b, True) + .03, e), na_boca(m, labio(m, True) - fundo, e))])


def shape_porca(bm, r, furo, alt):
    """A porca sextavada de pertinho, deitada no eixo Y: os seis cantos quebrados, a beirada chanfrada e o furo redondo."""
    cantos, redondo = [math.radians(60 * i + d) for i in range(6) for d in (-5, 5)], [math.radians(60 * i + d) for i in range(6) for d in (-15, 15)]
    aneis = [[bm.verts.new((e * math.cos(a), y, -e * math.sin(a))) for a in lados]
             for e, y, lados in ((r * .87, -alt, cantos), (r, -alt * .5, cantos), (r, alt * .5, cantos), (r * .87, alt, cantos), (furo, alt * .9, redondo),
                                 (furo, -alt * .9, redondo))]
    for a, b in zip(aneis, aneis[1:] + aneis[:1]):
        for i in range(12):
            bm.faces.new((a[i], a[(i + 1) % 12], b[(i + 1) % 12], b[i]))


def olho_esperto(q, c, h, olhar, cai, torto, n):
    """O olho grande do gambá: a bola, a pupila com dois brilhos e a pálpebra meio caída (cai: graus acima do meio; torto: o canto de fora).
    n(leve, de perto): quantos lados."""
    q.dome("Cabeca", BRANCO, h[0], h[2], c, (-90, 0, 0), (1, 1, h[1] / h[0]), segments=n(12, 18), rings=n(2, 3))
    p, fora = on_ball(c, h, (olhar[0], olhar[1], -1), -.02)
    r = h[0] * .58
    q.dome("Cabeca", MASCARA, r, .07, p, aim(fora), (1, 1, 1.12), segments=n(11, 16), rings=2)
    for u, v, rr in ((-.4, .42, .36), (.36, -.4, .2)):
        g, gn = on_ball(c, h, (olhar[0] + u * r / h[2] * .9, olhar[1] + v * r / h[2] * .9, -1), .035)
        q.dome("Cabeca", BRANCO, rr * r, .035, g, aim(gn), segments=n(6, 10), rings=1)
    q.aberta("Cabeca", PELO2, shape_casca, c=c, h=h, lados=[-90 + n(30, 20) * i for i in range(n(7, 10))],
             altos=[lambda a: cai + torto * math.sin(math.radians(a)), lambda a: 56, lambda a: 88], fora=.05, dobra=.06)


def gamba(perto=False):
    """O sucateiro: um gambá brasileiro de cara branca e máscara de nascença, avental amarelo, luva grossa, corrente com porca de ouro no pescoço, os
    óculos de solda na testa e o rabo pelado segurando a chave de boca. A frente é -Z; as juntas moram na plaza.GAMBA.
    perto: o mesmo boneco com mais lados (GambaSucataPerto), para a cena da loja e o canto do painel, onde a câmera chega no nariz dele."""
    J = pz.GAMBA
    m = Peca("GambaSucataPerto" if perto else "GambaSucata", 7600 if perto else 3300, view=(-.5, .3, -1.4))

    def n(leve, de_perto):
        return de_perto if perto else leve

    def macia(linhas, passos=2):
        """As linhas de um pano: de perto, com outras no meio, para a barriga não ter dobra."""
        return curve(linhas, n=passos) if perto else linhas

    def porca(label, r, tubo, pos, rot):
        if perto:
            q.aberta(label, OURO, shape_porca, pos, rot, r=r + tubo, furo=r - tubo, alt=tubo, **METAL)
        else:
            q.torus(label, OURO, r, tubo, pos, rot, segments=6, tube_segments=4, **METAL)

    for label, ponto in (("Corpo", (0, 0, 0)), ("Cabeca", J["Neck"]), ("Oculos", J["Temple"]), ("BracoE", J["BracoE"]), ("BracoD", J["BracoD"])):
        m.spin(label, ponto, (1, 0, 0))
    m.spin("Rabo", J["Rabo"], (0, 1, 0))
    q = Q(m)

    # ---- as botinas e a calça arregaçada
    for s in (-1, 1):
        q.dome("Corpo", COURO, .3, .46, (s * .4, 0, -.16), scale=(1, 1, 1.42), segments=n(9, 14), rings=n(3, 4), base=True)
        q.aberta("Corpo", JEANS, k.shape_torno, (s * .37, 0, .04), perfil=[(.28, .4), (.38, 1.2)], seg=n(8, 14), topo=False)
        q.aberta("Corpo", VIDRO, k.shape_torno, (s * .38, .42, .04), perfil=n([(.31, -.07), (.33, .1), (.24, .11)], [(.3, -.07), (.34, -.01), (.33, .09), (.24, .115)]),
                 seg=n(8, 13), topo=False, base=True)
    # ---- o corpo de pera, um pouco corcunda
    corpo = [(0.0, .84), (.6, .9), (.82, 1.2), (.85, 1.55), (.78, 1.98), (.65, 2.36), (.48, 2.68), (.33, 2.98)]
    q.aberta("Corpo", PELO, k.shape_torno, scale=(1, 1, .8), perfil=corpo, seg=n(13, 18), topo=False)

    def na_volta(y, graus, fora):
        r = no_torno(corpo, y) + fora
        return (r * math.sin(math.radians(graus)), y, -r * .8 * math.cos(math.radians(graus)))

    # ---- o avental: a saia, o peito, as alças e o bolso com o pano vermelho e a chave de fenda
    linhas = [(.98, 58, .12), (1.3, 74, .09), (1.72, 73, .07), (2.0, 50, .065), (2.52, 42, .06)]
    q.aberta("Corpo", AMARELO, shape_pano, frente=[[na_volta(y, a * (j / n(3, 5) - 1), f) for j in range(n(7, 11))] for y, a, f in macia(linhas)], grossura=.07)
    for s in (-1, 1):
        q.tube("Corpo", AMARELO2, macia([na_volta(2.46, s * 38, .07), (s * .47, 2.74, -.18), (s * .38, 2.8, .14), (s * .12, 2.3, .5)]), .06, segments=n(4, 5), cap_rings=1)
        q.tube("Corpo", AMARELO2, [na_volta(1.72, s * 70, .05), na_volta(1.76, s * 118, .06)], .055, segments=n(4, 6), cap_rings=1)
    us = n((-1, -.5, 0, .5, 1), [i / 3 - 1 for i in range(7)])
    q.aberta("Corpo", AMARELO2, shape_pano, frente=[[na_volta(y, 34 * u * w, .12 + g * (1 - u * u)) for u in us] for y, w, g in macia(((1.16, .8, .02), (1.28, 1, .08), (1.66, 1, .1)))], grossura=.12)
    q.aberta("Corpo", VERMELHO, shape_pano, frente=[[na_volta(y, a + 9 * u, f) for u in (-1, 0, 1)] for y, a, f in macia(((1.24, 23, .24), (1.5, 20, .26), (1.74, 17, .2)))], grossura=.05)
    q.limb("Corpo", TURQ, na_volta(1.62, -14, .15), na_volta(2.02, -15, .15), .075, .085, segments=n(6, 9), rings=n(1, 2))

    # ---- a corrente com a porca de ouro
    q.tube("Corpo", OURO, [na_volta(2.62 - .28 * math.cos(math.radians(a)), a, .085 if abs(a) < 120 else -.12) for a in range(-140, 141, n(35, 20))], .05, segments=n(3, 5), cap_rings=1, **METAL)
    porca("Corpo", .16, .07, na_volta(2.18, 0, .13), (80, 0, 0))

    # ---- o rabo pelado, que segura a chave de boca
    linha, raios = curve([(-.12, 1.05, .5), (-.66, .74, .84), (-1.24, .98, .84), (-1.52, 1.66, .66), (-1.46, 2.3, .5), (-1.62, 2.72, .3), (-1.86, 2.86, .42), (-1.8, 3.02, .6)],
                         [.23, .2, .17, .145, .125, .11, .095, .06], 2)
    if not perto:
        linha, raios = ([v for i, v in enumerate(lista) if i not in (7, 9)] for lista in (linha, raios))  # os trechos quase retos vão sem o ponto do meio
    q.tube("Rabo", ROSINHA, linha[2:], raios[2:], segments=n(6, 9), cap_rings=n(1, 2))
    q.tube("Rabo", PELO2, linha[:4], [r * 1.16 for r in raios[:3]] + [raios[3] * .96], segments=n(7, 10), cap_rings=1)
    g = Q(q, (-1.74, 3.02, .42), (4, 24, 9), label="Rabo")
    g.aberta("Rabo", ACO, k.shape_torno, scale=(1, 1, .6), perfil=[(.1, -.52), (.115, 0), (.1, .5)], seg=n(6, 10), topo=False, **METAL)
    boca = [(.3 * math.cos(math.radians(a)), .72 + .3 * math.sin(math.radians(a))) for a in range(128, 413, n(36, 19))] + [(.12, .84), (.07, .66), (-.07, .66), (-.12, .84)]
    g.prism("Rabo", ACO, boca, .14, plane="XY", **METAL)
    g.torus("Rabo", ACO, .15, .08, (0, -.6, 0), (90, 0, 0), segments=n(6, 11), tube_segments=n(3, 5), **METAL)

    # ---- os braços soltos do lado: o pelo, o punho virado e a luva grossa
    for s, label in ((1, "BracoE"), (-1, "BracoD")):
        g = Q(q, label=label)
        pulso = (s * 1.03, 1.42, -.12)
        braco, grosso = [(s * .62, 2.6, .02), (s * .72, 2.42, .02), (s * .98, 1.86, .08), pulso], [.17, .24, .18, .15]
        if perto:
            braco, grosso = curve(braco, grosso, 2)
        g.tube(label, PELO, braco, grosso, segments=n(8, 11), cap_rings=1)
        r = Q(g, pulso, (24, 0, s * 6), (1.15, 1.15, 1.15))
        r.aberta(label, CREME, k.shape_torno, perfil=n([(.17, -.12), (.27, -.03), (.27, .12), (.12, .12)], [(.17, -.12), (.25, -.075), (.275, -.01), (.272, .07), (.235, .12), (.12, .12)]),
                 seg=n(7, 13), topo=False)
        r.sphere(label, TURQ, 1.0, (0, -.25, -.01), scale=(.19, .24, .22), segments=n(8, 12), rings=n(4, 6))
        for i, z in enumerate((-.13, .01, .14)):
            r.limb(label, TURQ, (s * .04, -.36, z), (s * -.04, -.59 + .03 * abs(i - 1), z * .9 - .03), .09, .078, segments=n(5, 7), rings=n(1, 2))
        r.limb(label, TURQ, (s * -.12, -.2, -.12), (s * -.17, -.42, -.2), .085, .075, segments=n(5, 7), rings=n(1, 2))

    # ------------------------------------------------------------------------------------------------------------------------- a cabeça
    q.aberta("Cabeca", PELO, k.shape_torno, perfil=[(.4, 2.66), (.4, 3.14)], seg=n(9, 14), topo=False)
    c, h = CABECA
    q.sphere("Cabeca", PELO, 1.0, c, scale=h, segments=n(13, 18), rings=n(8, 10))
    q.dome("Cabeca", CARA, .72, .8, (0, 3.42, -.18), (-90, 0, 0), (1, 1, .84), segments=n(13, 20), rings=n(3, 4))  # a cara branca
    # o focinho comprido, a ponta rosa e a boca de orelha a orelha com os dentinhos (um é de ouro)
    q.limb("Cabeca", CARA, (0, 3.4, -.72), (0, 3.33, -1.42), .4, .17, segments=n(11, 18), rings=n(2, 3))
    q.sphere("Cabeca", ROSINHA, 1.0, (0, 3.42, -1.62), scale=(.18, .145, .14), segments=n(9, 14), rings=n(4, 8))
    q.dome("Cabeca", BRANCO, .05, .02, (-.05, 3.52, -1.71), aim(Vector((-.3, .7, -.6))), segments=n(6, 10), rings=1)
    lons = [BOCA["canto"] * (i / n(4, 8) - 1) for i in range(n(9, 17))]
    q.aberta("Cabeca", VINHO, k.shape_grade, linhas=[[na_boca(a, labio(a, cima) + (.05 if cima else -.02), .95) for a in lons] for cima in (True, False)], para=(0, 0, -1))
    q.aberta("Cabeca", CARA, k.shape_grade, linhas=[[na_boca(a, y(a), e) for a in lons] for y, e in ((lambda a: labio(a, False), .94), (lambda a: labio(a, False), 1.0), (lambda a: labio(a, False) - .09, 1.03),
                                                                                                     (lambda a: 2.74 + .16 * (a / 70) ** 2, .8), (lambda a: 2.7, .3))], para=(0, -.3, -1))  # o queixo
    q.dome("Cabeca", ROSINHA, .25, .09, (0, 2.89, -.96), (-14, 0, 0), (1, 1, .9), segments=n(8, 14), rings=n(1, 2))  # a língua
    q.aberta("Cabeca", BRANCO, shape_dentes, lons=[-60 + 15 * i for i in range(9)], fundo=.1)
    q.aberta("Cabeca", OURO, shape_dentes, lons=(8, 37), fundo=.17, e=1.01, material="Metal")

    for s in (-1, 1):
        # a máscara de nascença, dos olhos até a orelha, o olho malandro e a sobrancelha clara, uma mais levantada que a outra
        q.dome("Cabeca", MASCARA, .4, .42, (s * .42, 3.76, -.34), (-90, s * -20, s * -34), (1.12, 1, .84), segments=n(11, 16), rings=n(3, 4))
        (x, y, z), hh = OLHOS
        olho_esperto(q, (s * x, y, z), hh, (s * -.12, -.05), 30 if s < 0 else 20, s * -7, n)
        e = .03 if s > 0 else 0
        pelos, grosso = [(s * .16, 4.05 + e, -.7), (s * .42, 4.14 + e, -.63), (s * .7, 4.0 + e, -.45)], [.05, .085, .045]
        if perto:
            pelos, grosso = curve(pelos, grosso, 2)
        q.tube("Cabeca", CARA, pelos, grosso, segments=n(4, 7), cap_rings=1)
        # os pelos da bochecha
        for a, b, r in (((.5, 3.22, -.24), (.86, 2.96, -.1), .22), ((.62, 3.44, -.14), (1.02, 3.26, .04), .22)):
            q.limb("Cabeca", CARA, (s * a[0], *a[1:]), (s * b[0], *b[1:]), r, .06, segments=n(5, 9), rings=1)
        # a orelha redonda, escura, de miolo rosa
        g = Q(q, (s * .64, 3.98, .06), (-6, s * -14, s * -42))
        r = Q(g, (0, .34, 0), (-90, 0, 0), (1, 1, 1.16))
        r.aberta("Cabeca", MASCARA, k.shape_torno, perfil=n([(0, -.1), (.36, 0), (.33, .08), (.24, .05)], [(0, -.11), (.3, -.06), (.36, .02), (.325, .075), (.24, .05)]),
                 seg=n(10, 18), topo=False)
        r.aberta("Cabeca", ROSINHA, k.shape_torno, perfil=[(.26, .06), (0, .02)], seg=n(10, 18))
    porca("Cabeca", .12, .05, (1.27, 4.02, -.02), (90, 0, 20))  # a porca de brinco
    # o topete e a tira de trás dos óculos
    for a, b, r in (((-.12, 4.1, .1), (-.26, 4.6, .16), .15), ((.02, 4.12, .06), (.1, 4.72, .06), .17), ((.16, 4.08, .16), (.42, 4.5, .24), .14)):
        q.limb("Cabeca", PELO2, a, b, r, .035, segments=n(5, 9), rings=1)
    ty, tz = J["Temple"][1:]
    q.tube("Cabeca", MASCARA, [(.88 * math.sin(math.radians(a)), ty, tz + .8 * math.cos(math.radians(a))) for a in range(-90, 91, n(36, 20))], .06, segments=n(4, 5), cap_rings=1)

    # ---- os óculos de solda: desenhados no rosto e levantados para a testa
    g = Q(q, J["Temple"], (J["Down"], 0, 0), label="Oculos")
    for s in (-1, 1):
        r = Q(g, (s * .35, 0, -.6), (-90, 0, 0))
        r.aberta("Oculos", LATAO, k.shape_torno, perfil=n([(.29, 0.0), (.31, .22), (.375, .25), (.375, .34), (.28, .38)], [(.29, 0.0), (.308, .212), (.36, .235), (.377, .295), (.345, .362), (.28, .38)]),
                 seg=n(12, 20), topo=False, material="Metal")
        r.dome("Oculos", LENTE, .29, .06, (0, .372, 0), segments=n(12, 20), rings=n(1, 2))
        r.aberta("Oculos", BRANCO, shape_pano, frente=[[(e * math.cos(t), y, -e * math.sin(t)) for t in n((1.7, 2.2, 2.7), (1.7, 1.95, 2.2, 2.45, 2.7))] for e, y in n(((.12, .432), (.21, .407)), ((.12, .437), (.21, .43)))], grossura=.03, para=(0, 1, 0))  # o brilho do vidro
        g.tube("Oculos", MASCARA, [(s * .62, 0, -.72), (s * .83, 0, -.4), (s * .89, 0, 0)], .07, segments=n(4, 7), cap_rings=1)
        g.dome("Oculos", LATAO, .12, .07, (s * .9, 0, 0), (0, 0, s * -90), segments=n(8, 14), rings=n(1, 2), **METAL)
    g.limb("Oculos", LATAO, (-.1, .04, -.86), (.1, .04, -.86), .07, segments=n(5, 9), rings=n(1, 2), **METAL)
    return m


# -------------------------------------------------------------------------------------------------------------------------- o ônibus por dentro

SALA, BORRACHA, BORRACHA2, CEU = C("FFF6E2"), C("3B4064"), C("555B86"), C("BFEBFF")
MATO, NUVEM, MANGA = C("7FD36B"), C("FFFFFF"), C("FF9A4D")
LOJA_X, LOJA_Z, LOJA_Y = 8.0, (-5.0, 7.5), 8.5  # a metade do comprimento, o fundo e a beirada da casca (passa da boca, Z = 4: a câmera recuada não vê a ponta), a altura
CURVA = 1.6  # o canto redondo entre a parede do fundo e o teto
AR_LOJA = [((-3.5, 4.4, 8.5), (0.2, 6.2, 13.4))]  # por onde a câmera da cena passa: dali não se vê o verso de nada
ARMAS_LOJA = ((-.75, 5.8, 9, .98), (.4, 5.9, -8, .96), (1.45, 6.05, 6, .9), (4.5, 6.6, -7, .76), (5.45, 5.95, 6, .94), (6.62, 5.45, 10, .68))  # x, y, giro, tamanho


def secao_loja(passos=5):
    """A parede do fundo e o teto, do chão até a boca: (z, y)."""
    zc, yc = LOJA_Z[0] + CURVA, LOJA_Y - CURVA
    return [(zc - CURVA * math.cos(math.radians(90 * i / passos)), yc + CURVA * math.sin(math.radians(90 * i / passos))) for i in range(passos + 1)]


def shape_costela(bm, x, linha, larg, alto):
    """Uma costela do teto: a fita que acompanha a seção (z, y), saindo `alto` para dentro da sala."""
    pts = [Vector((x, y, z)) for z, y in linha]
    frente, tras = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n = Vector((0, -d.z, d.y))  # para dentro: da parede para +Z, do teto para baixo
        frente.append([bm.verts.new(p + n * alto + Vector((s * larg * .32, 0, 0))) for s in (-1, 1)])
        tras.append([bm.verts.new(p + Vector((s * larg * .5, 0, 0))) for s in (-1, 1)])
    for i in range(len(pts) - 1):
        a, b, c, d = frente[i], frente[i + 1], tras[i], tras[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((c[0], a[0], b[0], d[0]))
        bm.faces.new((a[1], c[1], d[1], b[1]))
    bm.normal_update()


def janela_loja(q, w, h):
    """Uma janela de ônibus, de frente para +Z: a borracha, o vidro com a rua clara lá fora e a barra do vidro de correr."""
    q.aberta("Janela", ESCURO, k.shape_moldura, fora=k.ret(-w / 2 - .22, w / 2 + .22, -h / 2 - .22, h / 2 + .22, .62, 3), dentro=k.ret(-w / 2, w / 2, -h / 2, h / 2, .42, 3), w0=0, w1=.2, borda=.3, costas=False)
    q.aberta("Vidro", CEU, k.shape_leque, (0, 0, .03), pontos=[(u, v, 0) for u, v in k.ret(-w / 2 - .02, w / 2 + .02, -h / 2 - .02, h / 2 + .02, .42, 3)], para=(0, 0, 1), **NEON)
    morro = [(-w / 2, -h / 2 + .1), (-w / 2, -h * .2), (-w * .3, -h * .1), (-w * .1, -h * .2), (w * .12, -h * .27), (w * .34, -h * .14), (w / 2, -h * .2), (w / 2, -h / 2 + .1)]
    q.aberta("Mato", MATO, k.shape_leque, (0, 0, .05), pontos=[(u, v, 0) for u, v in morro], para=(0, 0, 1), **NEON)
    for u, v, r in ((-.2, .1, .3), (.12, .16, .4), (.42, .09, .27)):
        q.dome("Nuvem", NUVEM, r, .04, (u + w * .08, v + h * .1, .03), (90, 0, 0), (1, 1, .7), segments=9, rings=1, **NEON)
    q.box("Janela", ACO, (w, .12, .12), (0, h * .24, .12), bevel=.04, **METAL)


def poltrona(q):
    """Um assento de ônibus de frente para +Z: a almofada gordinha, o encosto com a capa do alto e a alça amarela."""
    q.slab("Banco", TURQ, lp.rounded_outline([(-.86, -.72), (.86, -.72), (.86, .72), (-.86, .72)], .34, 3), .5, (0, 1.55, 0), plane="XZ", bevel=.17, segments=2)
    q.slab("Banco", TURQ, lp.rounded_outline([(-.84, -1.1), (.84, -1.1), (.84, 1.1), (-.84, 1.1)], .42, 3), .46, (0, 2.8, -.72), (-8, 0, 0), plane="XY", bevel=.17, segments=2)
    q.slab("Capa", LARANJA, lp.rounded_outline([(-.7, -.34), (.7, -.34), (.7, .42), (-.7, .42)], .26, 2), .2, (0, 3.42, -.62), (-8, 0, 0), plane="XY", bevel=.08, segments=1)
    q.tube("Ferro", AMARELO, [(-.52, 3.86, -.9), (-.44, 4.2, -.96), (0, 4.28, -.98), (.44, 4.2, -.96), (.52, 3.86, -.9)], .085, segments=6, cap_rings=1)
    q.aberta("Pe", ACO2, k.shape_torno, (0, 0, 0), perfil=[(.5, 0), (.2, .16), (.17, 1.4)], seg=9, topo=False, **METAL)


def catraca(m):
    """A catraca de ônibus: a caixa vermelha com o pé e, girando em volta dela, os três braços (o rótulo Catraca)."""
    q = Q(m, (-4.4, 0, 1.5))
    q.aberta("CatracaPe", ACO2, k.shape_torno, perfil=[(.72, 0), (.7, .12), (.4, .22), (.3, .5), (.3, 1.1)], seg=14, topo=False, **METAL)
    q.aberta("CatracaPe", VERMELHO, k.shape_torno, perfil=[(.3, 1.02), (.52, 1.12), (.56, 1.3), (.56, 2.86), (.5, 3.04), (.34, 3.1)], seg=16, topo=False)
    q.aberta("CatracaPe", AMARELO, k.shape_torno, perfil=[(.57, 2.02), (.6, 2.08), (.6, 2.3), (.57, 2.36)], seg=16, topo=False)
    q.dome("CatracaPe", ACO, .42, .3, (0, 3.06, 0), segments=14, rings=3, **METAL)
    m.spin("Catraca", (-4.4, 0, 1.5), (0, 1, 0))
    for a in (0, 120, 240):
        g = Q(m, (-4.4, 0, 1.5), (0, a - 32, 0), label="Catraca")
        g.tube("Catraca", ACO, [(.4, 2.62, 0), (1.5, 2.62, 0), (1.78, 2.5, 0), (1.88, 2.2, 0), (1.88, 1.8, 0), (1.78, 1.5, 0), (1.5, 1.38, 0), (.4, 1.38, 0)], .115, segments=7, cap_rings=1, **METAL)


def balcao_loja(m):
    """O balcão: a frente de um carro velho, de farol arregalado e sorriso na grade, com o tampo por cima."""
    q = Q(m, (3.0, 0, -.6))
    q.slab("Carro", VERMELHO, lp.rounded_outline([(-3.42, .62), (3.42, .62), (3.42, 2.98), (-3.42, 2.98)], [.4, .4, .95, .95], 4), 1.5, (0, 0, -.1), plane="XY", bevel=.3, segments=2)
    for s in (-1, 1):  # as rodas, o farol com a pálpebra e a seta
        q.cylinder("Roda", PNEU, .72, .82, (s * 2.72, .8, -.12), axis="X", segments=16)
        g = Q(q, (s * 2.28, 2.0, .6))
        g.aberta("Farol", ACO, k.shape_torno, (0, 0, 0), (90, 0, 0), perfil=[(.74, -.1), (.76, .1), (.68, .2), (.56, .2)], seg=18, topo=False, **METAL)
        g.dome("Luz", LUZ, .58, .2, (0, 0, .14), (90, 0, 0), segments=18, rings=2, **NEON)
        g.dome("Olho", ESCURO, .2, .06, (s * -.12, -.06, .3), (90, 0, 0), segments=11, rings=1)
        g.aberta("Palpebra", LARANJA2, k.shape_grade, linhas=[[(r * math.cos(math.radians(t)), r * math.sin(math.radians(t)), z) for t in range(18 - s * 7, 163 - s * 7, 18)]
                                                             for r, z in ((.8, .06), (.76, .3), (.42, .42))], para=(0, .3, 1))
        q.dome("Seta", MANGA, .2, .1, (s * 3.1, 1.28, .62), (90, 0, 0), segments=10, rings=1, **NEON)
    boca = [(-1.36, 2.2), (-1.44, 1.98), (-1.1, 1.62), (-.55, 1.4), (0, 1.34), (.55, 1.4), (1.1, 1.62), (1.44, 1.98), (1.36, 2.2), (.6, 2.02), (0, 1.97), (-.6, 2.02)]
    q.aberta("Grade", ESCURO, k.shape_placa, (0, 0, .62), contorno=boca, fundo=.08, costas=False)
    for t in (.3, .68):
        q.tube("Grade", ACO, [(x, 1.98 - .64 * t - (.34 - .34 * abs(x / 1.3) ** 2) * (1 - .25 * t) + .28, .74) for x in (-1.25, -.85, -.4, 0, .4, .85, 1.25)], .055, segments=5, cap_rings=1, **METAL)
    for x in (-.9, -.45, 0, .45, .9):
        a = abs(x) / 1.44
        q.limb("Grade", ACO, (x, 1.36 + .5 * a * a, .72), (x, 1.98 + .14 * a * a, .72), .06, segments=5, rings=1, **METAL)
    q.tube("Parachoque", ACO, [(-3.62, .86, .35), (-3.5, .86, .74), (-3.1, .86, .92), (0, .86, 1.0), (3.1, .86, .92), (3.5, .86, .74), (3.62, .86, .35)], .25, segments=9, cap_rings=2, **METAL)
    for s in (-1, 1):
        q.limb("Parachoque", ACO, (s * 1.3, .62, 1.1), (s * 1.3, 1.2, 1.06), .2, segments=9, rings=2, **METAL)
    # o tampo de madeira, com a beirada amarela, e a campainha
    q.slab("Tampo", MADEIRA, lp.rounded_outline([(-3.75, -1.02), (3.75, -1.02), (3.75, 1.02), (-3.75, 1.02)], .7, 4), .3, (0, 3.05, 0), plane="XZ", bevel=.09, segments=2)
    q.tube("Friso", AMARELO, [(-3.7, 3.04, -.1), (-3.68, 3.04, .5), (-3.4, 3.04, .93), (-3.0, 3.04, 1.04), (3.0, 3.04, 1.04), (3.4, 3.04, .93), (3.68, 3.04, .5), (3.7, 3.04, -.1)], .1, segments=6, cap_rings=1)
    g = Q(q, (2.7, 3.2, .3))
    g.cylinder("Campainha", ESCURO, .12, .46, (0, .06, 0), segments=14)
    g.dome("Prato", ACO, .38, .32, (0, .12, 0), segments=14, rings=3, **METAL)
    g.sphere("Campainha", VERMELHO, .1, (0, .48, 0), segments=8, rings=5)


def painel_loja(m):
    """O painel no fundo, com as seis armas (Arma1 a Arma6, na ordem do Config.Weapons), cada uma no seu gancho."""
    q = Q(m, (0, 0, LOJA_Z[0]))
    fora, dentro = k.ret(-1.75, 7.8, 3.55, 7.85, .75, 4), k.ret(-1.55, 7.6, 3.75, 7.65, .58, 4)
    q.aberta("Painel", PAINEL, k.shape_leque, (0, 0, .16), pontos=[(u, v, 0) for u, v in dentro], para=(0, 0, 1))
    q.aberta("Moldura", AMARELO, k.shape_moldura, fora=fora, dentro=dentro, w0=0, w1=.34, borda=.35, costas=False)
    for i, (x, y, giro, e) in enumerate(ARMAS_LOJA):
        label = "Arma%d" % (i + 1)
        m.separate(label)
        ARMAS[i](Q(m, (x, y, LOJA_Z[0] + .62), (0, 0, giro), e, label=label), label)
        q.cylinder("Gancho", LATAO, .5, .1, (x, y + .2, .36), axis="Z", segments=7, **METAL)


def loja():
    """O ônibus por dentro, maior que por fora (de propósito). Só existe durante a cena (StarterPlayerScripts/JunkScene): a câmera fica em (-1,5, 5,2,
    11). Origem no chão, no meio; a entrada é na parede da esquerda e a boca, em Z = 4, é aberta."""
    m = Peca("LojaSucata", 12000, view=(-.12, .14, 1.2))
    for label in ("Lampadas", "Alca"):  # as lâmpadas acendem na cena (o farol do carro, da mesma cor, não)
        m.separate(label)
    q = Q(m)
    (z0, z1), sec = LOJA_Z, secao_loja()
    X = LOJA_X
    # ---- a casca, virada para dentro: o rodapé, a chapa turquesa, a parede creme que vira teto, o chão de borracha e as duas pontas
    for r, cor, linha in (("Rodape", TURQ2, [(z0, 0), (z0, .4)]), ("Saia", TURQ, [(z0, .4), (z0, 3.2)]), ("Parede", CREME, [(z0, 3.2), sec[0]]), ("Teto", SALA, sec + [(z1, LOJA_Y)])):
        q.aberta(r, cor, k.shape_grade, linhas=[[(-X, y, z), (X, y, z)] for z, y in linha], para=(0, -.2, 1))
    q.aberta("Chao", BORRACHA, k.shape_leque, pontos=[(-X, 0, z0), (X, 0, z0), (X, 0, z1), (-X, 0, z1)], para=(0, 1, 0))
    for i in range(17):  # os frisos da borracha
        z = z0 + .55 + .72 * i
        q.aberta("Friso2", BORRACHA2, k.shape_grade, linhas=[[(-X, 0, z - .13), (X, 0, z - .13)], [(-X, .05, z - .07), (X, .05, z - .07)], [(-X, .05, z + .07), (X, .05, z + .07)], [(-X, 0, z + .13), (X, 0, z + .13)]], para=(0, 1, 0))
    q.aberta("Faixa", AMARELO, k.shape_leque, (0, .062, 0), pontos=[(-1.1, 0, .98), (X, 0, .98), (X, 0, 1.3), (-1.1, 0, 1.3)], para=(0, 1, 0))
    q.tube("Friso", AMARELO, [(-X, 3.22, z0 + .02), (X, 3.22, z0 + .02)], .11, segments=6, cap_rings=1)
    for s in (-1, 1):
        borda = [(z, y) for z, y in sec if y > 3.3] + [(z1, LOJA_Y)]
        porta = s < 0
        # a parede da ponta: da esquerda tem o vão da porta (Z de 0 a 3)
        for r, cor, y0, y1 in (("Rodape", TURQ2, 0, .4), ("Saia", TURQ, .4, 3.2)):
            for a, b in ((z0, .05), (2.95, z1)) if porta else ((z0, z1),):
                q.aberta(r, cor, k.shape_leque, pontos=[(s * X, y0, a), (s * X, y0, b), (s * X, y1, b), (s * X, y1, a)], para=(-s, 0, 0))
        if porta:
            q.aberta("Parede", CREME, k.shape_leque, pontos=[(s * X, 3.2, z0), (s * X, 3.2, .05), (s * X, LOJA_Y, .05)] + [(s * X, y, z) for z, y in reversed(sec)], para=(-s, 0, 0))
            q.aberta("Parede", CREME, k.shape_leque, pontos=[(s * X, 6.9, .05), (s * X, 6.9, 2.95), (s * X, LOJA_Y, 2.95), (s * X, LOJA_Y, .05)], para=(-s, 0, 0))
            q.aberta("Parede", CREME, k.shape_leque, pontos=[(s * X, 3.2, 2.95), (s * X, 3.2, z1), (s * X, LOJA_Y, z1), (s * X, LOJA_Y, 2.95)], para=(-s, 0, 0))
        else:
            q.aberta("Parede", CREME, k.shape_leque, pontos=[(s * X, 3.2, z0), (s * X, 3.2, z1), (s * X, LOJA_Y, z1)] + [(s * X, y, z) for z, y in reversed(sec)], para=(-s, 0, 0))
        q.tube("Friso", AMARELO, [(s * (X - .02), 3.22, z0), (s * (X - .02), 3.22, .0 if porta else z1)], .11, segments=6, cap_rings=1)
    # ---- a entrada: a rua clara lá fora, a moldura redonda e o degrau
    q.aberta("Rua", C("FFF3C9"), k.shape_leque, (-X - .25, 0, 0), pontos=[(0, -.1, -.8), (0, -.1, 3.05), (0, 7.2, 3.05), (0, 7.2, -.8)], para=(1, 0, 0), **NEON)
    q.tube("Porta", AMARELO, [(-X, 0, .05), (-X, 6.3, .05), (-X, 6.75, .22), (-X, 6.95, .65), (-X, 6.95, 2.35), (-X, 6.75, 2.78), (-X, 6.3, 2.95), (-X, 0, 2.95)], .2, segments=7, cap_rings=1)
    q.slab("Degrau", ACO, lp.rounded_outline([(-X - .2, .1), (-X + 1.0, .1), (-X + 1.0, 2.9), (-X - .2, 2.9)], [.05, .4, .4, .05], 3), .5, (0, .25, 0), plane="XZ", bevel=.1, segments=2, **METAL)
    # ---- as costelas do teto
    for x in (-5.05, -2.35, .35, 3.05, 5.75):  # em cima do painel das armas elas começam no alto dele
        q.aberta("Costela", CREME, shape_costela, x=x, linha=([(z0, 3.3)] + sec if x < -2 else sec[3:]) + [(-.5, LOJA_Y), (z1, LOJA_Y)], larg=.44, alto=.13)
    # ---- as janelas, os bancos debaixo delas e as calotas na parede da direita
    for x in (-6.35, -3.75):
        janela_loja(Q(m, (x, 5.25, z0)), 1.95, 2.5)
        poltrona(Q(m, (x + .1, 0, z0 + 1.35)))
    janela_loja(Q(m, (X, 5.3, -1.2), (0, -90, 0)), 2.7, 2.5)
    # ---- os pneus com o cone em cima
    for i in range(2):
        q.aberta("Pneu", PNEU, k.shape_torno, (7.0 + .06 * i, .92 * i, 1.35), perfil=[(.5, .06), (.72, .0), (.92, .24), (.92, .68), (.72, .92), (.5, .86)], seg=16, topo=False)
    q.aberta("Cone", LARANJA, k.shape_torno, (7.05, 1.84, 1.35), perfil=[(.74, 0), (.74, .1), (.46, .14), (.12, 1.5), (0, 1.54)], seg=14)
    q.aberta("Cone", BRANCO, k.shape_torno, (7.05, 1.84, 1.35), perfil=[(.385, .52), (.3, .9)], seg=14, topo=False)
    # ---- os canos do teto, as alças paradas e a que balança (PegaMao: gira em volta do alto dela)
    q.tube("Cano", ACO, [(-X, 7.75, 1.1), (X, 7.75, 1.1)], .1, segments=8, cap_rings=1, **METAL)
    for x in (-5.35, 0, 5.35):
        q.cylinder("Cano", ACO, .75, .07, (x, 8.12, 1.1), segments=7, **METAL)
    for x, label in ((-6.3, "Alca"), (-4.4, "PegaMao"), (-2.5, "Alca")):
        if label == "PegaMao":
            m.spin(label, (x, 7.86, 1.1), (0, 0, 1))
        g = Q(m, (x, 7.75, 1.1), label=label)
        g.slab(label, ESCURO, lp.rounded_outline([(-.13, -.72), (.13, -.72), (.13, .13), (-.13, .13)], .06, 1), .26, plane="XY", bevel=.04, segments=1)
        g.torus(label, AMARELO, .33, .075, (0, -1.02, 0), (90, 0, 0), segments=16, tube_segments=6)
    # ---- o banco do cobrador, atrás do gambá, e o caixote em que ele sobe
    g = Q(m, (2.6, 0, z0 + 1.05))
    g.slab("Banco", LARANJA, lp.rounded_outline([(-1.0, -1.25), (1.0, -1.25), (1.0, 1.25), (-1.0, 1.25)], .5, 3), .42, (0, 4.0, -.3), plane="XY", bevel=.16, segments=2)
    g.slab("Banco", LARANJA, lp.rounded_outline([(-.95, -.7), (.95, -.7), (.95, .7), (-.95, .7)], .36, 3), .42, (0, 2.5, .3), plane="XZ", bevel=.15, segments=1)
    g.aberta("Pe", ACO2, k.shape_torno, (0, 0, .2), perfil=[(.6, 0), (.22, .18), (.2, 2.3)], seg=10, topo=False, **METAL)
    q.box("Caixote", MADEIRA2, (2.3, 1.2, 1.5), (2.6, .6, -2.6), bevel=.08)
    # ---- o varal de lâmpadas
    apoio = [(-X, 8.25), (-2.7, 8.35), (2.7, 8.35), (X, 8.25)]  # alto: as lâmpadas não passam na frente das armas
    for (xa, ya), (xb, yb) in zip(apoio, apoio[1:]):
        def fio(t, xa=xa, xb=xb, ya=ya, yb=yb):
            return (xa + (xb - xa) * t, ya + (yb - ya) * t - 1.6 * t * (1 - t), -1.3)
        q.tube("Varal", ESCURO, [fio(i / 8) for i in range(9)], .035, segments=3, cap_rings=1)
        for i in range(5):
            x, y, z = fio((i + .5) / 5)
            q.cylinder("Varal", ESCURO, .2, .1, (x, y - .1, z), segments=6)
            q.sphere("Lampadas", LUZ, .2, (x, y - .34, z), scale=(1, 1.2, 1), segments=9, rings=6, **NEON)
    catraca(m)
    balcao_loja(m)
    painel_loja(m)
    return m


# ------------------------------------------------------------------------------------------------------------------------------------------- os modelos


def onibus():
    m = Peca("OnibusSucata", pz.MODELS["OnibusSucata"]["drawn"], view=(-.55, .32, 1.4))
    casca(m)
    cara(m)
    lateral(m)
    porta(m)
    balcao(m)
    toldo(m)
    armas(m)
    letreiro(m)
    guindaste(m)
    pilha(m)
    return m


def build():
    return [onibus(), gamba(), gamba(perto=True), loja()]


if __name__ == "__main__":
    lp.run(build)
