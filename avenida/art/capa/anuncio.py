"""
As artes do anúncio: seis fotos 16:9 feitas para o clique, da nossa cena de verdade e sem nada escrito. Cada uma tem um rosto enorme (ou uma coisa enorme) e
uma pergunta só, que ainda se lê com a foto em 300 x 170. O mapa, o ladrão, os policiais e as luzes são os das capas (novas.py); daqui são os rostos de susto,
de grito e de choro, os dedos e as cenas.

    bash .../bl.sh anuncio.py flagra         a foto pronta em anuncios/1_flagra.png (fuga, nada_tudo, amigo, cofre e preso: as outras)
    ... --estudo                             pequena e com poucas amostras, em CAPA_TMP/anuncio
    python3 anuncio.py folha [a pasta das capas de hoje] [--estudo]      a prova: todas em 300 x 170, em cor e em cinza

Antes, no ambiente: CAPA_MAPA e CAPA_TMP, como nas capas. Nada do que importa fica no pé da foto: ali o Roblox escreve quantas pessoas estão jogando.
"""
import math
import os
import sys

import bpy  # antes do bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

import bloco
import estudio as e
import grana
import malhas
import mapa
import novas
import policia
import revela
import tintas
from bloco import giro
from novas import Quadro, onde
from tintas import conta, faixa, mistura, no

HERE = os.path.dirname(os.path.abspath(__file__))
PRONTAS = os.path.join(HERE, "anuncios")
TAM = (1920, 1080)
LIMIAR = 0.04  # o quanto de grão a luz ainda pode ter antes da limpeza (o ponto que chegou lá para de gastar conta)
CIMA = Vector((0, 1, 0))
CIANO, LUAR = (120, 226, 255), (120, 150, 255)


# ---------------------------------------------------------------------------------------------------------------------
# os rostos: o mesmo desenho simples do ladrão da capa. Quem fala é o furo da máscara (redondo = susto, caído = tristeza, sorrindo embaixo = festa) e a boca
# ---------------------------------------------------------------------------------------------------------------------

BRANCO, PRETO, GOELA, LINGUA, DENTE = (250, 249, 245, 255), (16, 17, 28, 255), (88, 20, 30, 255), (226, 84, 88, 255), (253, 251, 246, 255)


def _oval(cx, cy, a, b, n=96):
    return [(cx + a * math.cos(t), cy + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def _curva(pts, n=10):
    """O contorno redondo que passa pelos pontos (fechado). Com o polígono puro as quinas aparecem na foto grande. O passo pela raiz da distância não deixa a
    curva dar volta nas pontas, onde os pontos ficam perto uns dos outros."""
    p, k, out = np.array(pts, float), len(pts), []
    for i in range(k):
        q = [p[(i + j) % k] for j in (-1, 0, 1, 2)]
        t = np.cumsum([0.0] + [max(float(np.linalg.norm(b - a)) ** 0.5, 1e-4) for a, b in zip(q, q[1:])])
        for u in np.linspace(t[1], t[2], n, endpoint=False):
            a = [(q[j] * (t[j + 1] - u) + q[j + 1] * (u - t[j])) / (t[j + 1] - t[j]) for j in range(3)]
            b = [(a[j] * (t[j + 2] - u) + a[j + 1] * (u - t[j])) / (t[j + 2] - t[j]) for j in range(2)]
            out.append(tuple((b[0] * (t[2] - u) + b[1] * (u - t[1])) / (t[2] - t[1])))
    return out


# o furo do lado direito de quem vê (o outro é o espelho), o meio da pupila e o tamanho dela
FUROS = {
    "susto": (_oval(0.268, 0.060, 0.190, 0.202), (0.262, 0.050), (0.058, 0.070)),
    "grito": (_curva([(0.080, 0.085), (0.110, 0.190), (0.200, 0.255), (0.310, 0.240), (0.410, 0.165), (0.452, 0.045), (0.420, -0.075), (0.320, -0.140),
                      (0.200, -0.135), (0.105, -0.050)]), (0.262, 0.055), (0.066, 0.080)),
    "triste": (_curva([(0.075, 0.110), (0.105, 0.215), (0.190, 0.240), (0.320, 0.165), (0.455, 0.030), (0.440, -0.075), (0.330, -0.135), (0.190, -0.130),
                       (0.095, -0.060)]), (0.250, 0.010), (0.088, 0.104)),
    "rico": (_curva([(0.070, 0.050), (0.105, 0.165), (0.190, 0.240), (0.290, 0.245), (0.395, 0.185), (0.462, 0.070), (0.440, 0.000), (0.345, 0.030),
                     (0.260, 0.040), (0.165, 0.025), (0.095, 0.000)]), (0.262, 0.120), (0.082, 0.098)),
    "espia": (_oval(0.268, 0.055, 0.185, 0.178), (0.268, 0.050), (0.092, 0.110)),
}


def _risco(f, pts, larg, cor, n=14):
    """O traço da casa (Folha.traco) com pontos de sobra: ele só enche as curvas, e numa linha reta e fina as bolinhas ficam separadas."""
    p, ls = np.array(pts, float), list(larg) if isinstance(larg, (list, tuple)) else [larg] * len(pts)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    cheio, largs = [], []
    for i in range(len(p) - 1):
        a, b, c, d = q[i:i + 4]
        for t in np.linspace(0, 1, n, endpoint=False):
            cheio.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
            largs.append(ls[i] + (ls[i + 1] - ls[i]) * t)
    f.traco([*cheio, tuple(p[-1])], [*largs, ls[-1]], cor)


def _mancha(f, pts, cor, arredonda):
    f.forma(_curva(pts), cor, arredonda)


def _boca_susto(f):
    """Os dentes cerrados de quem foi pego: uma grade de dentes de orelha a orelha, os cantos puxados para baixo."""
    _mancha(f, [(-0.300, -0.250), (-0.150, -0.228), (0.150, -0.228), (0.300, -0.250), (0.360, -0.335), (0.368, -0.430), (0.300, -0.462), (0.150, -0.440),
             (-0.150, -0.440), (-0.300, -0.462), (-0.368, -0.430), (-0.360, -0.335)], GOELA, 0.022)
    _mancha(f, [(-0.285, -0.268), (-0.140, -0.248), (0.140, -0.248), (0.285, -0.268), (0.334, -0.340), (0.338, -0.418), (0.290, -0.440), (0.150, -0.420),
             (-0.150, -0.420), (-0.290, -0.440), (-0.338, -0.418), (-0.334, -0.340)], DENTE, 0.018)
    _risco(f, [(-0.345, -0.350), (-0.170, -0.336), (0.0, -0.332), (0.170, -0.336), (0.345, -0.350)], 0.018, GOELA)
    for x, alto, baixo in ((-0.255, -0.257, -0.445), (-0.155, -0.244, -0.433), (-0.052, -0.244, -0.433), (0.052, -0.244, -0.433), (0.155, -0.244, -0.433),
                           (0.255, -0.257, -0.445)):
        _risco(f, [(x, alto), (x * 1.04, baixo)], 0.013, GOELA)


def _boca_grito(f):
    """O berro: a boca toda aberta, os dentes de cima e a língua."""
    _mancha(f, [(-0.150, -0.190), (0.150, -0.190), (0.255, -0.255), (0.310, -0.380), (0.285, -0.500), (0.180, -0.548), (0.0, -0.556), (-0.180, -0.548),
             (-0.285, -0.500), (-0.310, -0.380), (-0.255, -0.255)], GOELA, 0.022)
    _mancha(f, [(-0.140, -0.202), (0.140, -0.202), (0.232, -0.262), (0.205, -0.302), (0.0, -0.312), (-0.205, -0.302), (-0.232, -0.262)], DENTE, 0.012)
    f.forma(_oval(0.0, -0.480, 0.168, 0.058), LINGUA)


def _boca_choro(f):
    """O berreiro: a boca aberta virada para baixo e tremendo, com as lágrimas descendo dos dois olhos."""
    for k in (-1, 1):
        _risco(f, [(k * 0.300, -0.100), (k * 0.318, -0.260), (k * 0.330, -0.420), (k * 0.322, -0.590)], [0.110, 0.120, 0.150, 0.170], (120, 200, 250, 255))
        _risco(f, [(k * 0.290, -0.120), (k * 0.306, -0.270), (k * 0.316, -0.420), (k * 0.308, -0.560)], [0.034, 0.040, 0.052, 0.050], (226, 246, 255, 255))
    _mancha(f, [(-0.215, -0.485), (-0.200, -0.370), (-0.120, -0.265), (0.0, -0.235), (0.120, -0.265), (0.200, -0.370), (0.215, -0.485), (0.150, -0.505),
             (0.070, -0.478), (0.0, -0.500), (-0.070, -0.478), (-0.150, -0.505)], GOELA, 0.018)
    _mancha(f, [(-0.118, -0.290), (0.0, -0.254), (0.118, -0.290), (0.130, -0.318), (0.0, -0.298), (-0.130, -0.318)], DENTE, 0.008)
    f.forma(_oval(0.0, -0.438, 0.105, 0.036), LINGUA)


def _boca_triste(f):
    """O beicinho."""
    _risco(f, [(-0.175, -0.425), (-0.100, -0.355), (0.0, -0.330), (0.100, -0.355), (0.175, -0.425)], [0.050, 0.064, 0.070, 0.064, 0.050], (96, 40, 34, 255))
    _risco(f, [(-0.060, -0.470), (0.0, -0.458), (0.060, -0.470)], [0.026, 0.034, 0.026], (176, 112, 82, 255))


def _boca_rico(f):
    """A gargalhada: os dentes todos, um deles de ouro."""
    _mancha(f, [(-0.330, -0.186), (-0.160, -0.196), (0.0, -0.198), (0.160, -0.196), (0.330, -0.186), (0.320, -0.330), (0.235, -0.460), (0.105, -0.530),
             (0.0, -0.540), (-0.105, -0.530), (-0.235, -0.460), (-0.320, -0.330)], GOELA, 0.020)
    _mancha(f, [(-0.308, -0.210), (0.0, -0.228), (0.308, -0.210), (0.290, -0.318), (0.150, -0.345), (0.0, -0.350), (-0.150, -0.345), (-0.290, -0.318)],
            DENTE, 0.012)
    f.forma([(0.060, -0.229), (0.158, -0.222), (0.150, -0.345), (0.060, -0.350)], (255, 190, 40, 255), 0.006)
    for x in (-0.158, -0.052, 0.054, 0.160):
        _risco(f, [(x, -0.226), (x, -0.344)], 0.010, (196, 176, 168, 255))
    f.forma(_oval(0.0, -0.492, 0.145, 0.040), LINGUA)


def rosto(olha=(0.0, 0.0), boca="susto", nome="rosto_anuncio"):
    """Os rostos daqui, com a mesma resposta do bloco.rosto_ladrao: (o desenho, os furos da máscara)."""
    f = bloco.Folha()
    furo, (px, py), (a, b) = FUROS[{"choro": "triste"}.get(boca, boca)]
    for k in (-1, 1):
        f.forma([(k * 0.02, 0.32), (k * 0.52, 0.32), (k * 0.52, -0.19), (k * 0.02, -0.19)], BRANCO)
        f.forma(_oval(k * px + olha[0] * 0.095, py + olha[1] * 0.085, a, b), PRETO)
    {"susto": _boca_susto, "grito": _boca_grito, "choro": _boca_choro, "triste": _boca_triste, "rico": _boca_rico, "espia": _boca_triste}[boca](f)
    g = bloco.Folha("L", 0)
    for k in (-1, 1):
        g.forma([(k * x, y) for x, y in furo], 255, 0.020)
    return f.grava(nome), g.grava(nome + "_furos")


bloco.ROSTOS.update({k: rosto for k in ("susto", "grito", "choro", "triste", "rico", "espia")})
ARREGALA = dict(touca=(0.135, 1.0), mascara=(0.275, 0.060))  # a touca sobe e a faixa alarga: cabe o olho inteiro


# ---------------------------------------------------------------------------------------------------------------------
# as mãos de perto: a mão em bloco do boneco, com quatro dedos gordos e o polegar
# ---------------------------------------------------------------------------------------------------------------------

def _dedo(pontos, r, n=20):
    """Um rolinho macio de ponta redonda pelos pontos."""
    p = bloco._liga(pontos, n)
    a, b = p[0] - p[1], p[-1] - p[-2]
    a, b, volta = a / np.linalg.norm(a), b / np.linalg.norm(b), np.linspace(0, math.pi / 2, 8)[1:]
    cam = [(p[0] + a * r * math.sin(t), r * math.cos(t)) for t in volta[::-1]] + [(q, r) for q in p]
    cam += [(p[-1] + b * r * math.sin(t), r * math.cos(t)) for t in volta]
    return bloco.rolo([tuple(q) for q, _ in cam], [max(k, 0.004) for _, k in cam], 18)


def _arco(pc, qc, r, a0, a1, n=7):
    """Um pedaço de volta em torno de uma barra: o meio dela (palma, ponta), o raio do dedo por fora e de que grau a que grau."""
    return [(pc + r * math.cos(math.radians(a)), qc + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


# cada gesto: o caminho dos dedos [(quanto vai para o lado da palma, quanto passa do meio da mão para a ponta)], o quanto cada um abre em leque (graus) e o
# polegar [(palma, ponta, para o lado do polegar)]
GESTOS = {
    "aberta": ([(0.0, 0.06), (-0.02, 0.36), (0.03, 0.64)], (-17, -5, 7, 20), [(0.02, -0.12, 0.16), (0.07, 0.02, 0.44), (0.10, 0.20, 0.62)]),
    "barra": ([(0.0, 0.04), (0.08, 0.20)] + _arco(0.43, 0.02, 0.290, 118, -42), (0, 0, 0, 0),
              [(0.10, -0.12, 0.16), (0.22, -0.26, 0.27), (0.45, -0.30, 0.28), (0.64, -0.23, 0.27)]),
    "joia": ([(0.0, 0.06), (0.03, 0.34), (0.15, 0.55), (0.30, 0.66)], (-7, -2, 3, 9), [(0.08, -0.10, 0.17), (0.20, 0.03, 0.39), (0.36, 0.17, 0.44)]),
    "borda": ([(0.02, 0.06), (0.00, 0.30), (0.07, 0.46), (0.26, 0.54), (0.50, 0.54)], (-5, -1, 3, 7),
              [(0.10, -0.10, 0.18), (0.13, 0.04, 0.44), (0.16, 0.18, 0.56)]),
    "concha": ([(0.0, 0.06), (0.02, 0.34), (0.12, 0.54), (0.26, 0.64)], (-4, -1, 2, 5), [(0.06, -0.12, 0.18), (0.16, 0.02, 0.44), (0.30, 0.16, 0.52)]),
    "punho": ([(0.0, 0.04), (0.02, 0.22), (0.12, 0.33), (0.28, 0.33), (0.38, 0.20), (0.34, 0.04)], (0, 0, 0, 0),
              [(0.10, -0.12, 0.20), (0.30, -0.02, 0.40), (0.50, 0.12, 0.30), (0.52, 0.18, 0.08)]),
}


def mao(a, m, lado, gesto, k=1.0, r=0.100, pele=None):
    """A mão no lugar `m` (nos eixos do boneco `a`): a palma macia, quatro dedos de tamanhos diferentes e o polegar."""
    s, pele = (1 if lado == "Right" else -1), pele or bloco._pele(bloco.PELE)
    caminho, leque, polegar = GESTOS[gesto]
    v, t = bloco.coluna(0.225, 0.365, -0.215, 0.40, 0.17, 0.12, 0.15, 0.05)
    a.malha("mao", bloco.poe(v * k, m), t, pele, v)
    for i, comp in enumerate((0.93, 1.0, 0.97, 0.84)):  # cada dedo de um tamanho
        z, abre = -0.276 + 0.186 * i, math.radians(leque[i])
        pts = [(-s * p, -(0.06 + (q - 0.06) * comp) * math.cos(abre), z + (q - 0.06) * comp * math.sin(abre)) for p, q in caminho]
        v, t = _dedo(pts, r * (0.94 if i == 3 else 1))
        a.malha("dedo", bloco.poe(v * k, m), t, pele, v)
    v, t = _dedo([(-s * p, -q, -z) for p, q, z in polegar], r * 1.14)
    a.malha("polegar", bloco.poe(v * k, m), t, pele, v)


def troca_mao(a, lado, gesto, k=1.0):
    """Troca o bloco liso da mão do boneco (ainda na origem) pela mão de dedos."""
    m = a.m[lado + "Hand"]
    velha = min((o for o in a.objs if o.name.split(".")[0].endswith(" mao")),
                key=lambda o: (mapa.CI @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8) - m.translation).length)
    a.objs.remove(velha)
    bpy.data.objects.remove(velha)
    mao(a, m, lado, gesto, k)


def eixos(lado, ponta, palma):
    """Os eixos da mão (nas colunas): os dedos apontam para `ponta` e a palma olha para `palma`."""
    y = -Vector(ponta).normalized()
    x = Vector(palma) * (-1 if lado == "Right" else 1)
    x = (x - y * x.dot(y)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def agarra(pose, w, lado, ponto, gira, fica=(0, 0, 0), cot=(0, -1, 0.3)):
    """A pose com a mão virada de um jeito e num lugar: gira = os eixos dela no mapa; fica = o ponto da mão que cai em `ponto`. w: o lugar do boneco."""
    wi, c1 = w.inverted(), Vector(bloco.JUNTAS[lado + "Wrist"][3])
    pose = bloco.alcanca(pose, lado, wi @ (Vector(ponto) + gira @ (c1 - Vector(fica))), cot, palma=tuple(c1))
    baixo = bloco.esqueleto(pose)[lado + "LowerArm"].to_3x3()
    g = (baixo.inverted() @ (wi.to_3x3().normalized() @ gira)).to_euler("ZYX")
    return {**pose, lado + "Wrist": tuple(math.degrees(k) for k in g)}


def chao_da_cabeca(pose, alvo, yaw, tomba=(0, 0), escala=1.0):
    """O chão do boneco para o meio da cabeça dele cair no ponto `alvo` do mapa."""
    return Vector(alvo) - (onde(pose, (0, 0, 0), yaw, tomba, escala) @ bloco.esqueleto(pose)["Head"]).translation


# ---------------------------------------------------------------------------------------------------------------------
# o céu, a luz e as coisinhas
# ---------------------------------------------------------------------------------------------------------------------

CEUS = {
    "tarde": list(tintas.CEU),
    "noite": [(-90, (26, 24, 52)), (-8, (52, 50, 104)), (0, (86, 92, 178)), (6, (70, 82, 176)), (16, (46, 58, 146)), (34, (28, 36, 104)), (90, (14, 18, 58))],
    "cinza": [(-90, (78, 86, 104)), (-8, (112, 124, 146)), (0, (150, 164, 186)), (8, (132, 148, 174)), (20, (108, 124, 154)), (45, (84, 100, 134)),
              (90, (64, 78, 112))],
    "festa": [(-90, (54, 26, 58)), (-8, (112, 52, 104)), (0, (206, 104, 128)), (7, (160, 72, 138)), (18, (98, 48, 132)), (40, (58, 34, 104)),
              (90, (34, 24, 74))],
}


def ceu(qual, rumo=(0.985, 0.13, -0.10), clarao=1.0, cor=(255, 176, 92)):
    """O céu da próxima cena montada."""
    tintas.CEU[:] = CEUS[qual]
    tintas.SOL.update(rumo=rumo, forca=clarao, cor=cor)


def feixe(de, para, r0, r1, cor, forca=1.0, some=1.6):
    """O facho da lanterna na poeira: um cone que clareia o que está atrás e some no caminho e nas beiradas. Só a câmera vê."""
    de, para = Vector(de), Vector(para)
    d = (para - de).normalized()
    u = d.orthogonal().normalized()
    w, n, m = d.cross(u), 72, 28
    vs = [mapa.P(*(de.lerp(para, j / m) + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * (r0 + (r1 - r0) * j / m)))
          for j in range(m + 1) for k in range(n)]
    fs = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(m) for k in range(n)]
    mat, t = tintas._novo("facho")
    longe = tintas._atributo(t, "s").outputs["Fac"]
    beira = no(t, "LayerWeight", Blend=0.5).outputs["Facing"]
    f = conta(t, "MULTIPLY", conta(t, "POWER", conta(t, "SUBTRACT", 1.0, longe), some), conta(t, "POWER", conta(t, "SUBTRACT", 1.0, beira), 1.7))
    luz = no(t, "Emission", Color=e.lin(cor), Strength=conta(t, "MULTIPLY", f, forca))
    tintas._fecha(t, no(t, "AddShader", _0=luz.outputs[0], _1=no(t, "BsdfTransparent").outputs[0]).outputs[0], False)
    o = e.objeto("facho", vs, fs, mat, s=[j / m for j in range(m + 1) for _ in range(n)])
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = o.visible_transmission = False
    return o


def clareira(centro, raio, forca=2.6, resto=0.7):
    """O clarão de ouro lá de dentro do cofre: um disco de luz de verdade (ilumina o saguão), quase branco no miolo, ouro em volta e laranja na beira. Maior que
    a sala: a beira dele fica atrás das paredes, senão parece um sol se pondo lá dentro. resto: quanto dele chega nas coisas (a câmera vê inteiro)."""
    n, m = 96, 24
    vs = [mapa.P(centro[0] + raio * j / m * math.cos(2 * math.pi * k / n), centro[1] + raio * j / m * math.sin(2 * math.pi * k / n), centro[2])
          for j in range(m + 1) for k in range(n)]
    fs = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(m) for k in range(n)]
    mat, t = tintas._novo("clarao do cofre")
    s = conta(t, "POWER", tintas._atributo(t, "s").outputs["Fac"], 0.8)
    cor = mistura(t, faixa(t, s, 0.0, 0.34, 0, 1), e.lin((255, 240, 178)), e.lin((255, 206, 68)))
    cor = mistura(t, faixa(t, s, 0.34, 0.90, 0, 1), cor, e.lin((255, 150, 24)))
    ve = conta(t, "ADD", resto, conta(t, "MULTIPLY", no(t, "LightPath").outputs["Is Camera Ray"], 1 - resto))
    f = conta(t, "MULTIPLY", conta(t, "SUBTRACT", 1.12, s), conta(t, "MULTIPLY", ve, forca))
    tintas._fecha(t, no(t, "Emission", Color=cor, Strength=f).outputs[0], False)
    return e.objeto("clarao", vs, fs, mat, s=[j / m for j in range(m + 1) for _ in range(n)])


def espelha(quem, pos, alvo, energia, lado=3.0, cor=(255, 240, 206)):
    """Uma luz que só o ouro espelha: as outras não aparecem em reflexo nenhum, e sem ter o que refletir a moeda e a coroa ficam cor de mostarda."""
    o = mapa.painel(tuple(pos), tuple(alvo), energia, cor, lado, so=quem)
    o.visible_glossy, o.visible_diffuse = True, False
    return o


def foca(q, borrao, ponto):
    """O foco neste ponto. borrao: em pixels de uma foto de 360 de altura, para o fundo da final ficar tão macio quanto o do estudo."""
    q.aponta(borrao * q.tamanho[1] / 360, tuple(ponto))


def acaba(a, exposicao=0.94, brilho=0.9, corte=1.1, **jeito):
    """Da luz para a foto, com o brilho contado no tamanho do estudo (a conta dele é em pixels: na foto grande ele sairia três vezes mais miúdo)."""
    a = np.maximum(np.nan_to_num(a[..., :3].astype(np.float32)), 0) * exposicao
    h, w = a.shape[:2]
    k = max(1, round(h / 360))
    mini = a[:h - h % k, :w - w % k].reshape(h // k, k, w // k, k, 3).mean(axis=(1, 3))
    return revela.revela(a + brilho * np.maximum(revela._estica(revela.clarao(mini, corte), (w, h)), 0), None, exposicao=1.0, brilho=0, **jeito)


def fosca(o, *cores, metal=0.25):
    """Tira o espelho do metal destas cores (sem nada em volta para refletir ele sai preto)."""
    for m in o.data.materials:
        if m and any(c in m.name for c in cores):
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and not n.inputs["Metallic"].is_linked:
                    n.inputs["Metallic"].default_value = metal


def liso(o, metal=0.58, aspero=0.28):
    """O metal das peças gigantes sem mancha: o ruído do acabamento, bonito num poste, vira ferrugem numa porta de 18 studs. Devolve o objeto."""
    for casa in o.material_slots:
        if casa.material and casa.material.name.startswith("metal "):
            m = casa.material = casa.material.copy()
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    for k in ("Roughness", "Normal"):
                        for fio in list(n.inputs[k].links):
                            m.node_tree.links.remove(fio)
                    n.inputs["Roughness"].default_value, n.inputs["Metallic"].default_value = aspero, metal
    return o


def limpa_piso(o):
    """Tira a máscara e os olhos do porco de ouro do piso do Banco: no pé da foto seria outro rosto olhando para a gente."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    tira = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.split(".")[0].endswith(("1A2852", "FAF8F2", "1E1C28"))]
    some = [f for f in bm.faces if f.material_index in tira and f.calc_center_median().z < 0.4 and abs(f.calc_center_median().x) < 5
            and 14 < -f.calc_center_median().y < 17]
    bmesh.ops.delete(bm, geom=some, context="FACES")
    bm.to_mesh(o.data)
    bm.free()


def tropa(quem):
    """Os policiais desta foto. Eles ficam guardados de uma foto para a outra: aqui a conta recomeça, porque cada foto pede os seus."""
    policia._CORPOS.clear()
    policia.FUGA = quem
    return policia.corpos()


def poe_modelo(nome, m, **mais):
    """Um modelo do jogo no lugar `m` (matriz nos eixos do mapa)."""
    o = mapa.modelo(nome, **mais)
    o.matrix_world = mapa.C @ m @ mapa.CI @ o.matrix_world
    return o


def moeda(p, r, q, vira=(0, 0)):
    """Uma moeda de ouro em pé no ar, de cara para a lente. vira: quanto ela torce (para a direita, para cima)."""
    o = bpy.data.objects.new("moeda", grana.moeda(r))
    m = Matrix.Translation(Vector(p)) @ Matrix.Rotation(math.radians(q.encara(p) + vira[0]), 4, "Y") @ giro(-90 + vira[1], 0, 0)
    o.matrix_world = mapa.C @ m @ mapa.CI
    bpy.context.scene.collection.objects.link(o)
    return o


def arruma_monte():
    """O retoque dos montes vistos de perto: o morro de baixo da cor das moedas (assim um vão entre elas não aparece) e nenhuma moeda de baixo de um maço
    furando a cara de cima dele, que o sorteio do grana.monte não olha."""
    def lugar(o):
        return np.array(mapa.CI @ o.matrix_world @ mapa.C)

    prova = np.array([(r * math.cos(a), y, r * math.sin(a), 1) for r in (0.0, 0.12, 0.24, 0.34) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)
                      for y in (-0.06, 0.06)]).T
    todos = [(o, o.name.split(".")[0]) for o in bpy.data.objects]
    moedas = [(o, lugar(o) @ prova) for o, n in todos if n == "moeda"]
    larg, fundo, alto, tira = bloco.NOTA[0] / 2, bloco.NOTA[1] / 2, 0.325, set()
    for o, n in todos:
        if n == "monte":
            o.data.materials[0] = tintas.tinta("F0B838", "ouro")
        elif n == "maço":
            volta = np.linalg.inv(lugar(o))
            for m, pts in moedas:
                x, y, z, _ = volta @ pts
                if abs(x[0]) < larg and abs(z[0]) < fundo and y[0] < alto and y[(abs(x) < larg) & (abs(z) < fundo)].max() > alto:
                    tira.add(m)
    for o in tira:
        bpy.data.objects.remove(o)
    print("moedas que furavam um maço:", len(tira))


def pousa(q, h, x, y, r=0.36, lente=0.30, torce=0.0):
    """Uma moeda deitada na ladeira do morro `h` neste ponto da foto, um pouco virada para a lente e com o cifrão em pé para quem olha."""
    fundo = 2.0
    while (p := q.lugar(x, y, fundo)).y > h(p.x, p.z) + 0.06 and fundo < 12:
        fundo += 0.02
    n = Vector((h(p.x - 0.1, p.z) - h(p.x + 0.1, p.z), 0.2, h(p.x, p.z - 0.1) - h(p.x, p.z + 0.1))).normalized()
    n = (n * (1 - lente) - q.f * lente).normalized()
    for o in [o for o in bpy.data.objects if o.name.split(".")[0] == "moeda" and (mapa.CI @ o.matrix_world.translation - p).length < 0.40]:
        bpy.data.objects.remove(o)
    z = (n * q.u.dot(n) - q.u).normalized()
    m = Matrix.Translation(p + n * 0.14) @ Matrix((n.cross(z), n, z)).transposed().to_4x4() @ giro(0, torce, 0)
    grana._poe("moeda", grana.moeda(r), m)


def lagrima(p, r, cai=(0, -1, 0)):
    """Uma gota d'água no ar (Roblox)."""
    mat = tintas._TINTAS.get("lagrima")
    if mat is None:
        mat, t = tintas._novo("lagrima")
        cor = e.lin((150, 216, 255))
        b = no(t, "BsdfPrincipled", Base_Color=cor, Roughness=0.03, IOR=1.33, Coat_Weight=1.0, Coat_Roughness=0.02, Emission_Color=cor, Emission_Strength=0.35)
        tintas._fecha(t, b.outputs[0])
        tintas._TINTAS["lagrima"] = mat
    # redonda embaixo e pontuda em cima
    perfil = [(1.54 * r * math.sin(t) * math.sin(t / 2) ** 2 + 1e-4, 1.35 * r * math.cos(t)) for t in np.linspace(math.pi, 0, 30)]
    v, t = bloco.revolve(perfil, 28)
    y = -Vector(cai).normalized()
    x = y.orthogonal().normalized()
    m = Matrix.Translation(Vector(p)) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()
    return e.objeto("lagrima", [mapa.C @ (m @ Vector(k)) for k in v], [tuple(int(i) for i in f) for f in t], mat)


# ---------------------------------------------------------------------------------------------------------------------
# a tropa inteira (as entradas do policia.FUGA daqui; a primeira também é quem dá o flagra)
# ---------------------------------------------------------------------------------------------------------------------

TROPA = {
    "Coxinha": dict(policia.FUGA["Coxinha"], x=0.070, fundo=6.7, vira=20, tomba=(-24, 0),
                    bracos={"Left": dict(mao=(0.62, 0.72, -0.3, 0.80), cot=(0.8, -1, 0.1), dedos=(0.25, 1, -0.15)),
                            "Right": dict(mao=(-0.85, 0.15, -0.5, 0.85), cot=(-1, -0.5, 0.2), cabo=(-1, 0.5, -0.2))}),
    "Magrela": dict(quando=0.3, x=0.275, fundo=8.3, vira=14, tomba=(-22, 0), olha=(8, 2, -4), grita=(1.2, 2.0, 0),
                    pernas=policia._pernas(0, 60, -15, 84, 50, 14),
                    bracos={"Right": dict(mao=(-0.35, -0.75, -0.6, 0.85), cot=(-1, -0.5, 0.2), cabo=(-0.6, 0.3, -1)),
                            "Left": dict(mao=(0.8, 0.2, -0.6, 0.90), cot=(0.4, -1, 0.2), dedos=(0.8, 0.3, -0.6))}),
    "Bigode": dict(policia.FUGA["Bigode"], x=0.668, fundo=7.6, vira=-14, tomba=(-22, 0), olha=(-8, 4, -4)),
    "Lurdinha": dict(policia.FUGA["Lurdinha"], x=0.822, fundo=6.7, vira=-18, tomba=(-24, 0), olha=(-10, 2, 6)),
    "Novato": dict(quando=0.3, x=0.945, fundo=9.4, vira=-22, tomba=(-24, 0), olha=(-12, 4, 5), grita=(1.1, 2.0, 0),
                   pernas=policia._pernas(4, 62, -15, 82, 46, 16),
                   bracos={"Right": dict(mao=(-0.55, 0.75, -0.2, 0.85), cot=(-1, -0.4, 0.1), cabo=(-0.4, 1, -0.1)),
                           "Left": dict(mao=(0.6, 0.0, -0.9, 0.9), cot=(0.5, -1, 0.1), dedos=(0.5, 0.2, -0.9))}),
}


# ---------------------------------------------------------------------------------------------------------------------
# as cenas
# ---------------------------------------------------------------------------------------------------------------------

def flagra(tam=TAM):
    """1. O FLAGRA: a cara de susto abraçada no diamante gigante, que acende o rosto por baixo; atrás, na joalheria apagada, a lanterna do policial acende.
    A pergunta: e agora, o que ele faz?"""
    gente = tropa({"Bigode": dict(quando=0.2)})
    ceu("noite", clarao=0.0)
    q = Quadro((-2.0, 4.4, 3.0), (-2.5, 4.95, 13.0), 40, tam)
    mapa.abre()
    for n in ("SalaoJoalheria", "BalcaoJoalheria", "PisoJoalheria"):
        mapa.modelo(n)
    mapa._ceu(0.13)
    # o diamante no colo, com a ponta para baixo, e a cabeça dele logo em cima
    k = 0.36
    ponta = q.lugar(0.405, -0.085, 3.16)
    pose = {"Root": (-4, 0, 0), "Waist": (-6, 8, 0), "Neck": (4, -6, -5)}
    alvo = q.lugar(0.355, 0.535, 3.88)
    yaw, tomba = q.encara(alvo, -8), (0, 3)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    for lado, s in (("Right", -1), ("Left", 1)):  # a mão direita dele fica na esquerda da foto; a palma deita na ladeira de baixo da pedra
        fora = q.r * (s * 0.80) - CIMA * 0.52 + q.f * 0.05
        gira = eixos(lado, q.rumo(s * 0.20, 0.42, -0.72), -fora)
        toca = ponta + CIMA * (1.12 * k) + q.r * (s * 1.18 * k)
        pose = agarra(pose, w, lado, toca, gira, (-0.225 if lado == "Right" else 0.225, 0.02, 0), (-s * 0.22, -1, 0.15))
    a = bloco.ladrao(pose, olha=(0.0, 0.0), boca="susto", **ARREGALA)
    for lado in ("Right", "Left"):
        troca_mao(a, lado, "joia")
    a.poe(tuple(pos), yaw, tomba=tomba)
    joia = novas.diamante(Matrix.Translation(ponta) @ Matrix.Rotation(math.radians(q.encara(ponta, 12)), 4, "Y") @ giro(-8, 0, 4), k)
    joia[0].data.materials[0] = novas.gema("0F62DC", "B4F0FF", 1.05)
    # a luz: o diamante por baixo, um resto de luz na frente para a pele continuar pele, e a lanterna no contorno
    p, meio = a.ponto("Head"), ponta + CIMA * (1.8 * k)
    corpo = [o for o in a.objs if not any(r in o.name for r in (" mao", " dedo", " polegar"))]  # de perto demais a luz lavaria os dedos
    mapa.painel(tuple(meio + CIMA * 0.30 - q.f * 0.62), tuple(p - CIMA * 0.20), 9, CIANO, 0.8, so=corpo)
    mapa.painel(tuple(meio - q.f * 1.3 - q.r * 0.8), tuple(meio), 5, CIANO, 0.8, so=corpo)
    mapa.lampada(meio - q.f * 0.9 - CIMA * 0.1, 7, CIANO, 0.4)
    novas.luz_do_boneco(q, a, 230, 0, 0, fundo=500, junto=joia)
    mapa.painel(tuple(p + q.r * 3.4 + CIMA * 1.2 + q.f * 3.0), tuple(p), 1300, (255, 234, 196), 2.0, so=[*a.objs, *joia])
    mapa.painel(tuple(p - q.r * 4.0 + CIMA * 2.4 + q.f * 3.0), tuple(p), 900, LUAR, 3.0, so=a.objs)
    mapa.painel(tuple(p + CIMA * 2.6 - q.f * 2.6 - q.r * 0.8), tuple(p + CIMA * 0.5), 150, (176, 190, 255), 1.8, so=[o for o in a.objs if "touca" in o.name])
    for o in a.objs:  # a pedra espelha tudo: uma segunda boca em cima dela atrapalha
        if "cabeca" in o.name.lower() or "mascara" in o.name:
            o.visible_glossy = False
    # o policial: a silhueta de quepe, a farda azul raspada de luz e a lanterna erguida na altura do ombro
    c = policia.corre(q, gente["Bigode"], x=0.818, fundo=7.6, vira=12, tomba=(-3, 0), olha=(-4, -3, 0), grita=(1.1, 1.2, 0),
                      pernas=policia._pernas(8, 6, 0, -6, 6, 0, 5), piso=0.0,
                      bracos={"Right": dict(mao=(-0.62, 0.78, -0.75, 0.86), cot=(-1, -0.8, 0.2), cabo=(-0.42, -0.02, -1)),
                                        "Left": dict(mao=(0.45, -0.9, -0.2, 0.92), cot=(1, -0.2, 0.3), dedos=(0.1, -1, -0.1))})
    for o in [o for o in c.objs if "HandRCassetete" in o.name or "HandRPonta" in o.name]:
        c.objs.remove(o)
        bpy.data.objects.remove(o)
    pega = c.ponto("RightHand", (0.99 * 0.9, 1.66 * 1.02, 0))
    mira = (q.lugar(0.60, 0.50, 1.2) - pega).normalized()
    z = -mira
    x = CIMA.cross(z).normalized()
    m = Matrix.Translation(pega) @ Matrix((x, z.cross(x), z)).transposed().to_4x4() @ Matrix.Scale(1.18, 4)
    poe_modelo("LanternaZe", m, acesas={"Luz": ((255, 244, 206), 20.0, 5.0)})
    lente = m @ Vector((0, 0, -1.05))
    feixe(lente, lente + (q.lugar(0.40, 0.66, 4.9) - lente).normalized() * 5.6, 0.36, 2.0, (255, 232, 184), 1.3, 3.0)
    ombro = c.ponto("Head")
    mapa.painel(tuple(ombro + q.f * 2.4 + CIMA * 1.8 + q.r * 2.2), tuple(ombro), 2200, (70, 120, 255), 1.2, so=c.objs)
    mapa.painel(tuple(ombro - q.f * 3.0 + CIMA * 0.8 + q.r * 2.8), tuple(ombro), 260, (120, 150, 255), 1.6, so=c.objs)
    mapa.painel(tuple(lente + mira * 0.6 + CIMA * 0.1), tuple(ombro - CIMA * 0.2), 60, (255, 226, 170), 0.5, so=c.objs)
    # o fundo: azul escuro, com o porta-joias só insinuado
    mapa.painel((-8, 12, 12), (-6, 6, 30), 1500, (70, 90, 255), 6, menos=[*a.objs, *c.objs, *joia])
    mapa.painel((6, 9, 18), (0, 7, 30), 240, (150, 130, 255), 4, menos=[*a.objs, *c.objs, *joia])
    novas.doura(0.45)
    foca(q, 4.0, p - q.f * 0.7)
    return dict(vinheta=0.30, sat=1.16, contraste=1.22)


def fuga(tam=TAM):
    """2. A FUGA: ele vem correndo para cima da lente, berrando, o dinheiro voando do saco e a tropa inteira colada atrás, com a viatura. Será que escapa?"""
    gente = tropa(TROPA)
    olho = (-9.0, 2.5, 0.4)
    q = Quadro(olho, novas._mira(olho, 9), 56, tam)
    ceu("tarde")
    m = novas.rua(q.olho, q.mira, q.campo, tam, sem=("ArcoBairro", "LetreiroPastelaria"), com_nuvens=False)
    novas.tampa_fresta(m)
    mapa.nuvens(olho, quais=[1, 2, 3], sobe=3)
    pose = {"Root": (-20, 0, 0), "Waist": (-6, 10, -3), "Neck": (22, -8, -3), "RightHip": (84, 0, 6), "RightKnee": (-52, 0, 0), "RightAnkle": (16, 0, 0),
            "LeftHip": (-42, 0, -6), "LeftKnee": (-52, 0, 0), "LeftAnkle": (-30, 0, 0)}
    alvo = q.lugar(0.470, 0.590, 3.40)
    yaw, tomba = q.encara(alvo, 6), (0, 4)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    # a mão direita aberta na cara da lente: sai da frente!
    pose = agarra(pose, w, "Right", q.lugar(0.208, 0.262, 2.50), eixos("Right", q.rumo(-0.30, 0.95, -0.22), q.rumo(0.16, -0.22, -1)), (0, 0, 0), (0.5, -1, 0.2))
    pose = novas.maos(pose, tuple(pos), yaw, tomba, None, q.lugar(0.700, 0.330, 3.75), cot_e=(-0.8, -0.7, 0.2))
    a = bloco.ladrao(pose, olha=(0.0, 0.0), boca="grito", **ARREGALA)
    troca_mao(a, "Right", "aberta", 1.12)
    troca_mao(a, "Left", "punho", 1.10)
    a.poe(tuple(pos), yaw, tomba=tomba)
    novas.saco(a, q, 1.08, (-0.80, 0.42, 0.12), lado="Left", vira=4, corda=False)
    voa = bloco.notas([(q.lugar(0.612, 0.196, 3.05), (15, 60, 28), 0.9, 0.35, 1.0, 1), (q.lugar(0.940, 0.330, 4.4), (-20, 110, 36), 0.9, 0.35, 1.0, 3),
                       (q.lugar(0.690, 0.905, 5.0), (30, 70, -24), 0.9, 0.35, 1.0, 4), (q.lugar(0.250, 0.900, 5.2), (24, 82, 14), 0.9, 0.35, 1.0, 2),
                       (q.lugar(0.900, 0.900, 5.6), (-15, 96, -36), 0.9, 0.35, 1.0, 5)])
    novas.luz_do_boneco(q, a, 500, 3600, 1.5, junto=voa)
    for nome, chave in (("Coxinha", 210), ("Magrela", 260), ("Bigode", 320), ("Lurdinha", 200), ("Novato", 240)):
        c = policia.corre(q, gente[nome], **TROPA[nome])
        novas.luz_do_boneco(q, c, chave, 1500, 0.9)
    novas.viatura(q.chao(0.190, 10.8), -98, luz=1.6)  # o giroflex cai no vão entre os dois
    novas.viatura(q.chao(0.745, 11.6), -80, luz=1.6)
    foca(q, 6.0, a.ponto("Head") - q.f * 0.5)
    return dict(vinheta=0.20, sat=1.18)


# o que sai do lote da mansão: a casa entra de novo, mobiliada e acesa, e o resto taparia a foto
DA_MANSAO = ("Casa4", "Porta", "TravaBlindado", "TravaAco", "TravaFerro", "CaixaCorreio", "Estante", "Portao3", "Cerca3", "PalcoEsteira", "FonteNobre")


def _nada(tam):
    """A metade do NADA: o barraco cinza, a cara de choro e uma moeda só."""
    ceu("cinza", clarao=0.0)
    q = Quadro((5.0, 3.6, 128.0), (4.0, 4.3, 138.0), 40, tam)
    malhas.prepara(mapa.CHEIAS + ["Casa1"])
    m = mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-80, 80), z=(110, 260), sem=novas.limpa("Portao1", "CaixaCorreio", "PalcoEsteira", "Estante"),
                   com_lua=False, com_nuvens=False, ambiente=0.55, postes=0.0)
    novas.molha(m["chaos"], seco=0.6, molhado=0.25)
    pose = {"Root": (2, 0, 0), "Waist": (-8, 0, 0), "Neck": (-10, 0, 5), "LeftShoulder": (4, 0, -5), "LeftElbow": (10, 0, 0)}
    alvo = q.lugar(0.425, 0.535, 4.9)
    yaw, tomba = q.encara(alvo, 4), (0, 0)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    palma = q.lugar(0.415, 0.120, 4.0)
    pose = agarra(pose, w, "Right", palma, eixos("Right", q.rumo(0.8, 0.15, -0.55), CIMA), (0, 0, 0), (0.7, -1, 0.1))
    a = bloco.ladrao(pose, olha=(0.0, -0.45), boca="triste", touca=(0.105, -2.0), mascara=(0.275, 0.060))
    troca_mao(a, "Right", "concha")
    a.poe(tuple(pos), yaw, tomba=tomba)
    ali = a.ponto("RightHand", (-0.47, -0.16, 0))
    ouro = moeda(ali, 0.235, q, (14, 8))
    novas.luz_do_boneco(q, a, 330, 0, 0, fundo=300, chave_cor=(206, 220, 255), junto=[ouro])
    p = a.ponto("Head")
    mapa.painel(tuple(p - q.r * 4 + CIMA * 3 + q.f * 3.4), tuple(p), 1500, (190, 212, 255), 1.6, so=a.objs)
    mapa.painel(tuple(p + q.r * 4 + CIMA * 2 + q.f * 3.4), tuple(p), 800, (190, 212, 255), 1.6, so=a.objs)
    espelha([ouro], ali - q.f * 2 - q.r * 1.2 + CIMA * 1.6, ali, 10, 0.8)  # a única coisa que brilha deste lado
    foca(q, 5.0, p - q.f * 0.5)
    return dict(sat=0.62, contraste=1.18, vinheta=0.0, sombra=(0.94, 0.98, 1.08), luz=(0.96, 1.0, 1.05), exposicao=0.86)


def _tudo(tam):
    """A metade do TUDO: o mesmo rosto, de coroa e gargalhando, enfiado até o peito na montanha de dinheiro, com um leque de notas em cada punho; atrás, a
    mansão dele acesa na noite roxa."""
    ceu("festa", (-0.97, 0.13, 0.30), 0.5, (255, 190, 110))
    q = Quadro((-138.5, 3.4, 4.0), (-148.5, 4.5, 3.4), 40, tam)  # dentro do lote, com a mansão toda atrás
    malhas.prepara(mapa.CHEIAS + ["Casa4", "Porta", "Coroa"])
    some = novas.limpa(*DA_MANSAO)
    m = mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-330, -100), z=(-150, 150), sem=some, com_lua=False)
    novas.molha(m["chaos"], seco=0.6, molhado=0.2)
    mapa.modelo("Casa4", (-162, 0.1, 0), 90, 1, True, jeitos={"Vidro": novas.vidraca()})
    mapa.modelo("Porta", (-162.4, 3.5, 0), 90, 1, True)
    mapa.sol((-0.90, 0.24, 0.42), 1.0, (255, 206, 150), 4)
    pose = {"Root": (2, 0, 0), "Waist": (4, 0, 0), "Neck": (2, 0, -5)}
    alvo = q.lugar(0.578, 0.450, 5.55)
    yaw, tomba = q.encara(alvo, -4), (0, 0)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    # os dois punhos no alto, um de cada lado da coroa, com a palma para a lente
    altos = (("Right", 0.310, 0.660), ("Left", 0.846, 0.670))
    for lado, x, y in altos:
        s = -1 if lado == "Right" else 1
        gira = eixos(lado, q.rumo(s * 0.16, 1, 0.0), q.rumo(-s * 0.10, 0.05, -1))
        pose = agarra(pose, w, lado, q.lugar(x, y, 5.70), gira, (0, 0, 0), (-s * 1.0, -0.5, 0.2))
    a = bloco.ladrao(pose, olha=(0.0, 0.0), boca="rico", touca=(0.105, -2.0), mascara=(0.275, 0.060))
    for lado in ("Right", "Left"):
        troca_mao(a, lado, "punho", 1.08)
    a.poe(tuple(pos), yaw, tomba=tomba)
    leques = []
    for lado, palma, meio in (("Right", -0.20, 98), ("Left", 0.20, 82)):
        leques += grana.leque(a.ponto(lado + "Hand", (palma, -0.10, 0)), q.r, q.u, 5, 56, meio, k=0.62)
    coroa = poe_modelo("Coroa", a.mundo @ a.m["Head"] @ Matrix.Translation((0.02, 0.84, 0.0)) @ giro(4, 180, -5) @ Matrix.Scale(0.95, 4), cheia=True)
    # o monte onde ele está enfiado, com a ladeira virada para a lente, e a serra de dinheiro atrás
    topo = q.lugar(0.573, 0.235, 5.30)
    morro = grana.monte((topo.x, topo.y - 2.6, topo.z), 3.4, 2.6, semente=247, macos=36, livre=[(topo.x - q.f.x * 0.9, topo.z - q.f.z * 0.9, 1.0)])
    serra = q.lugar(0.573, 0.400, 7.7)
    grana.monte((serra.x, serra.y - 4.6, serra.z), 5.4, 4.6, semente=21, macos=80, soltas=8)
    arruma_monte()
    for x, y, torce in ((0.560, 0.062, 8), (0.752, 0.078, -14)):
        pousa(q, morro, x, y, torce=torce)
    dele = [*a.objs, *leques, coroa]
    novas.luz_do_boneco(q, a, 420, 1700, 0, chave_cor=(255, 246, 234), junto=[*leques, coroa])
    p = a.ponto("Head")
    mapa.painel(tuple(p + q.r * 4.4 + CIMA * 1.6 + q.f * 3.4), tuple(p), 1300, (255, 218, 156), 1.8, so=dele)
    mapa.painel(tuple(topo - q.r * 2.4 + CIMA * 4 - q.f * 3), tuple(topo), 420, (255, 244, 220), 2.4, menos=dele)
    mapa.painel(tuple(topo + CIMA * 0.5 - q.f * 1.4), tuple(p), 24, (255, 214, 120), 1.6, so=a.objs)  # o ouro devolve luz no queixo
    ouro = [o for o in bpy.data.objects if o.name.split(".")[0] in ("monte", "moeda")]
    espelha(ouro, topo + CIMA * 4.2 - q.f * 0.4, topo, 70, 3.6)
    espelha(ouro, topo - q.r * 3 + CIMA * 3 - q.f * 2.5, topo, 60, 0.8)
    alto = a.ponto("Head", (0, 1.25, 0))
    espelha([coroa], alto - q.f * 3 - q.r * 2 + CIMA * 2, alto, 40, 2.0)
    espelha([coroa], alto + q.f * 1.5 + q.r * 2.5 + CIMA, alto, 40, 1.4)
    novas.doura(0.40)
    foca(q, 5.0, p - q.f * 0.5)
    return dict(sat=1.12, contraste=1.18, vinheta=0.0, exposicao=0.96)


def muro(p, anda, topo, fundo=3.4, longe=9.0, k=1.0, semente=5):
    """O muro de tijolo da base (as cores da Cerca3 do jogo), tijolo por tijolo. p: um ponto da cara de dentro; anda: para onde ele segue, com o quintal na
    direita de quem anda. k: o tamanho do tijolo. Devolve (os objetos, o rumo do quintal)."""
    rng = np.random.default_rng(semente)
    anda = Vector((anda.x, 0, anda.z)).normalized()
    dentro = anda.cross(CIMA).normalized()
    eixo = Matrix((anda, CIMA, dentro)).transposed().to_4x4()
    chao = Matrix.Translation(Vector((p.x, topo, p.z))) @ eixo
    out = []
    for nome, alto, baixo, grosso, cor, jeito, canto in (("massa", fundo / k - 0.34, fundo / k, 0.60, "8A4236", "pedra", 0.03),
                                                         ("friso", 0.16, 0.42, 0.86, "FFC83D", "metal", 0.05),
                                                         ("capa", 0.30, 0.30, 1.06, "D6D2CA", "pedra", 0.10)):
        pe = chao @ Matrix.Translation((0, -baixo * k, -0.36 * k))  # a caixa nasce do meio da base
        out.append(grana._macia(nome, 2 * longe, alto * k, grosso * k, tintas.tinta(cor, jeito), pe, canto))
    larg, alto, vao = 0.98 * k, 0.40 * k, 0.07 * k
    cores = [tintas.tinta(c, "pedra") for c in ("B05C48", "BC6650", "A45240", "C47058")]
    for i in range(int((fundo - 0.4 * k) / (alto + vao))):
        for j in range(int(2 * longe / (larg + vao)) + 1):
            x, y, z = -longe + (j + 0.5 * (i % 2)) * (larg + vao), -0.47 * k - alto - i * (alto + vao), (rng.uniform(-0.02, 0.02) - 0.05) * k
            m = chao @ Matrix.Translation((x, y, z)) @ giro(0, rng.uniform(-1.2, 1.2), rng.uniform(-0.7, 0.7))
            out.append(grana._macia("tijolo", larg, alto, 0.24 * k, cores[rng.integers(len(cores))], m, 0.07 * k))
    return out, dentro


def amigo(tam=TAM):
    """4. A CASA DO AMIGO: os olhos e os dedos dele por cima do muro, com a lua atrás; do lado de dentro o dono ronca no dinheiro e o cachorro abre UM
    olho, para você. A pergunta: ele acorda o dono?"""
    ceu("noite", (-0.6, 0.2, -0.8), 0.25, (120, 150, 255))
    malhas.prepara(mapa.CHEIAS + ["Casa4", "Porta", "CaoCaramelo"])
    olho = (-142.0, 5.2, 9.0)  # já dentro do lote: o muro de blocos da frente fica nas costas da lente
    q = Quadro(olho, (-152.0, 5.2, 9.0), 44, tam)
    some = novas.limpa(*DA_MANSAO)

    def perto_nao(x, y, z, nome):  # nem a moita que ficaria na cara da lente
        tijolo = not isinstance(nome, str) and nome[17] == "Brick"  # o muro de blocos do lote: o nosso é outro
        return tijolo or some(x, y, z, nome) or math.hypot(x - olho[0], z - olho[2]) < 12

    mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-330, -100), z=(-150, 150), sem=perto_nao, com_lua=False, com_nuvens=False, ambiente=0.42)
    mapa.modelo("Casa4", (-179.5, -2.4, -6), 90, 1, True, jeitos={"Vidro": novas.vidraca()})
    mapa.lua(q.olho, tuple(q.lugar(0.365, 0.790, 1.0) - q.olho), 40, 1.5)
    # o muro atravessa a foto na altura dos olhos da lente; o ladrão fica atrás, maior, com a cara encostada nele
    k, topo = 2.1, q.olho.y - 0.20
    perto = q.lugar(0.350, 0.5, 4.75)
    anda = q.r * math.cos(math.radians(9)) + q.f * math.sin(math.radians(9))
    tijolos, dentro = muro(perto, anda, topo, k=1.25)
    if dentro.dot(q.f) > 0:
        raise RuntimeError("o muro saiu do avesso")
    alvo = perto - dentro * (1.30 + 0.64 * k)
    alvo.y = topo + 0.40
    yaw = q.encara(alvo, 6)
    pose = {"Neck": (-3, 0, -5)}
    a = bloco.ladrao(pose, olha=(0.55, -0.75), boca="espia", **ARREGALA)
    a.poe(tuple(chao_da_cabeca(pose, alvo, yaw, (0, 0), k)), yaw, escala=k)
    # as mãos penduradas na capa do muro, uma de cada lado do rosto
    pendura = bloco.Ator("maos")
    for lado, quanto in (("Right", -1.52), ("Left", 1.50)):
        p = Vector((perto.x, topo, perto.z)) + (anda if anda.dot(q.r) > 0 else -anda) * quanto - dentro * 0.46
        m = Matrix.Translation(p + CIMA * 0.31) @ eixos(lado, dentro - CIMA * 0.06 + q.r * (-0.10 if quanto > 0 else 0.10), -CIMA).to_4x4()
        mao(pendura, m, lado, "borda", 1.34)
    # do lado de dentro: o monte, o dono e o cachorro
    pe = q.chao(0.900, 4.1)
    grana.monte((pe.x, 0.1, pe.z), 5.2, 4.25, semente=9, macos=120, soltas=14)
    dono(q, q.lugar(0.815, 0.330, 3.95))
    cao = q.lugar(0.605, 0.300, 3.75)
    mapa.modelo("CaoCaramelo", (cao.x, cao.y - 1.84 * 0.86, cao.z), q.encara(cao, 4), 0.86, True,
                moves=[{"label": "OlhoE", "axis": "x", "deg": 100, "pivot": (-0.2337, 1.8365, -0.9075), "offset": (0, 0, 0)}])
    p = a.ponto("Head")
    todos = [*a.objs, *pendura.objs]
    mapa.painel(tuple(p - q.r * 1.5 - CIMA * 0.2 - q.f * 5.5), tuple(p), 620, (255, 214, 160), 2.6, so=a.objs)
    mapa.painel(tuple(p - q.r * 1.5 + CIMA * 1.2 - q.f * 5.5), tuple(p - CIMA * 0.6), 170, (255, 214, 160), 2.6, so=pendura.objs)
    mapa.painel(tuple(p - q.r * 5.4 + CIMA * 4.0 + q.f * 4.4), tuple(p), 5200, LUAR, 2.0, so=todos)
    mapa.painel(tuple(p + q.r * 5.4 + CIMA * 4.0 + q.f * 4.4), tuple(p), 4200, LUAR, 2.0, so=todos)
    mapa.painel(tuple(q.lugar(1.05, 1.15, 2.2)), tuple(q.lugar(0.76, 0.22, 3.6)), 40, (255, 220, 164), 1.6, menos=todos)
    mapa.painel(tuple(q.lugar(0.55, 1.10, 1.5)), tuple(q.lugar(0.40, 0.25, 4.6)), 50, (255, 212, 152), 2.0, menos=todos)
    mapa.painel(tuple(q.lugar(0.62, 1.00, 4.4)), tuple(q.lugar(0.70, 0.28, 3.6)), 290, LUAR, 1.4, menos=[*todos, *tijolos])
    novas.doura(0.40)
    foca(q, 3.0, q.lugar(0.5, 0.4, 5.2))  # entre o rosto dele e o olho do cachorro: os dois nítidos
    return dict(vinheta=0.24, sat=1.18, contraste=1.18)


def rosto_dono(nome="rosto_dono"):
    """Dormindo: os olhos fechados num sorriso e a boca aberta do ronco."""
    f = bloco.Folha()
    for k in (-1, 1):
        _risco(f, [(k * 0.10, 0.030), (k * 0.17, -0.030), (k * 0.255, -0.050), (k * 0.34, -0.030), (k * 0.41, 0.030)],
                [0.040, 0.052, 0.056, 0.052, 0.040], (40, 26, 30, 255))
    f.forma(_oval(0.02, -0.290, 0.120, 0.100), GOELA)
    f.forma(_oval(0.02, -0.345, 0.075, 0.035), LINGUA)
    return f.grava(nome)


def dono(q, alvo):
    """O dono da casa: outro jogador, de pijama e touca de dormir, esparramado em cima do dinheiro."""
    pijama = bloco._pano("pijama", "5FA8F2", ("EAF4FF", 0.36, 0.42, 0.0), trama=26.0)
    punho = bloco._pano("punho do pijama", "F4F0E6", trama=26.0)
    pele = "A86C48"  # mais escura que o pelo do cachorro, que fica encostado nela na foto
    pose = {"RightShoulder": (30, 0, 34), "RightElbow": (40, 0, 0), "LeftShoulder": (24, 0, -30), "LeftElbow": (50, 0, 0), "Neck": (-4, 0, -10),
            "RightHip": (40, 0, 14), "RightKnee": (-20, 0, 0), "LeftHip": (30, 0, -16), "LeftKnee": (-8, 0, 0)}
    a = bloco.corpo("Dono", pose, pijama, pijama, punho, punho, bloco._pele(pele), None, tintas.tinta("F4F0E6", "pano"),
                    tintas.tinta("E8E0D0", "borracha"), punho)
    bloco._cabeca(a, bloco._pele(pele, rosto_dono()))
    bloco._gorro_natal(a, a.m["Head"], -1)
    for o in a.objs:
        if o.name.split(".")[0] == "Dono gorro":
            o.data.materials[0] = bloco._pano("touca de dormir", "3A66D8", ("F2F5FF", 0.30, 0.30, 0.0), trama=40.0)
    # recostado no monte: a cabeça no ponto `alvo`, caída para um lado, e o corpo descendo para a direita da foto
    yaw, tomba = q.encara(alvo, -8), (22, -30)
    return a.poe(tuple(chao_da_cabeca(pose, alvo, yaw, tomba)), yaw, tomba=tomba)


def cofre(tam=TAM):
    """5. O COFRE GIGANTE: a porta redonda do Banco se abre, sai luz de ouro, e ele fica pequenininho na frente com o saco vazio. O que tem lá dentro?"""
    ceu("noite", clarao=0.0)
    q = Quadro((-1.0, 2.2, 1.5), (0.7, 8.0, 30.0), 47, tam)
    malhas.prepara(["CofraoParede", "CofraoPorta", "CofraoSaguao", "CofraoSala"])
    mapa.abre()
    liso(mapa.modelo("CofraoParede", cheia=True))
    limpa_piso(liso(mapa.modelo("CofraoSaguao", cheia=True)))
    gira = [{"label": r, "axis": "y", "deg": -96, "pivot": (0, 0, 0), "offset": (0, 0, 0)} for r in ("Disco", "Volante", *(f"Pino{i}" for i in range(1, 13)))]
    liso(mapa.modelo("CofraoPorta", (8.6, 0, 30), cheia=True, moves=gira))
    # a sala de verdade, sem o teto e as luminárias (o vão inteiro é luz), e o dinheiro transbordando na porta
    sala = mapa.modelo("CofraoSala", cheia=True, sem=("Fio", "Rosa", "Olho", "Pato", "Bico", "Teto", "Viga", "Quina", "Ouro", "Luz"))
    fosca(sala, "8696B6", "ACBAD4", "3E4862", "5C6678", metal=0.10)
    clareira((0, 10.6, 60), 21)
    antes = set(bpy.data.objects)
    for x, z, raio, alto, semente, macos in ((6.0, 38.0, 6.6, 6.0, 6, 34), (-5.8, 38.4, 6.4, 5.0, 3, 30), (0.0, 36.4, 5.0, 1.7, 8, 14)):
        grana.monte((x, 0.05, z), raio, alto, semente=semente, macos=macos, soltas=3)
    dentro = [o for o in bpy.data.objects if o not in antes]
    for x, z, raio, alto, semente, macos in ((-5.0, 28.2, 2.2, 0.9, 5, 6), (4.7, 28.6, 1.9, 0.8, 7, 5)):
        grana.monte((x, 0.05, z), raio, alto, semente=semente, macos=macos, soltas=3)
    mapa._ceu(0.08)
    pos = Vector((-0.2, 0.05, 22.4))
    pose = {"Root": (4, 0, 0), "Neck": (18, 0, 0), "RightHip": (-3, 0, 8), "LeftHip": (4, 0, -8), "RightShoulder": (10, 0, 34), "RightElbow": (14, 0, 0),
            "LeftShoulder": (6, 0, -14), "LeftElbow": (20, 0, 0)}
    a = bloco.ladrao(pose, boca="esperto")
    a.poe(tuple(pos), 180)
    saco_vazio(a, "Right", 1.7)
    # o ouro: a luz nasce lá dentro, bate no monte, sai pela porta e desce pelo tapete até a lente
    mapa.painel((0.4, 9.4, 37.5), (0, 2.5, 20), 15000, (255, 190, 92), 1.2, menos=dentro)  # a sombra comprida dele no tapete
    mapa.painel((0, 9, 33.5), (0, 6.0, 18), 1500, (255, 176, 72), 9, 9, menos=dentro)
    # o monte de dentro: luz quase branca, porque a cor já é a do ouro (com luz laranja ele fica cor de pêssego)
    mapa.painel((0, 14.8, 33.0), (0, 3.0, 40), 6000, (255, 240, 206), 6, 3, so=dentro)
    mapa.painel((0, 9.0, 57), (0, 8.0, 40), 8000, (255, 214, 130), 8, menos=a.objs)
    espelha(dentro, (0, 14.5, 34.5), (0, 3.0, 38.0), 150, 7)
    mapa.painel((0, 13.5, 30.5), (0, 0.5, 26), 1500, (255, 206, 120), 6, 3, menos=a.objs)
    feixe((0, 8, 33.5), (-0.6, 5.0, 4), 7.4, 11.5, (255, 176, 74), 0.16, 1.2)
    mapa.painel((10, 16, 8), (6, 8, 28), 1500, (110, 120, 255), 6)
    mapa.painel((-14, 14, 10), (-8, 8, 30), 1500, (110, 110, 255), 6)
    mapa.painel(tuple(pos + Vector((-3, 5, -8))), tuple(pos + CIMA * 3), 60, (120, 140, 255), 2.0, so=a.objs)
    novas.doura(0.45)
    foca(q, 1.0, a.ponto("Head"))
    return dict(vinheta=0.30, sat=1.18, contraste=1.26, brilho=0.45)


def saco_vazio(a, lado="Right", k=1.4):
    """O saco murcho pendurado na mão: o mesmo pano, sem barriga, com a ponta de baixo caída."""
    v, t, prega = bloco._saco_malha()
    y = np.clip((0.45 - v[:, 1]) / 1.30, 0, 1)
    v = v * np.column_stack([0.62 - 0.16 * np.sin(3.0 * y), np.full(len(v), 1.18), 0.34 + 0.05 * np.sin(5 * y)])
    v[:, 0] += 0.10 * np.sin(4.4 * y) * y
    v[:, 2] += 0.07 * np.sin(6.0 * y + 1) * y
    m = a.m[lado + "Hand"] @ Matrix.Translation((0, -0.10, 0)) @ a.m[lado + "Hand"].to_3x3().to_4x4().inverted() @ Matrix.Translation((0, -0.62 * k, 0))
    a.malha("saco", bloco.poe(v * k, m), t, bloco.saco_mat(), v, prega=np.clip(prega + 0.35, 0, 1), quina=80)


def preso(tam=TAM):
    """6. PRESO: agarrado na grade, chorando rios; do lado de fora, a capivara com a chave da cela na mão. Ela vai soltar?"""
    ceu("noite", clarao=0.0)
    q = Quadro((-0.44, 4.86, -9.45), (-0.58, 4.90, -4.0), 46.5, tam)
    malhas.prepara(["CapivaraJuiza", "Cela", "ChaveDelegacia"])
    mapa.abre()
    cela = mapa.modelo("Cela", cheia=True, sem=("Beliche",))  # sem o beliche amarelo: a chave precisa do escuro atrás
    fosca(cela, "3A4268", "5A648E", metal=0.05)
    mapa._ceu(0.12)
    pose = {"Root": (-6, 0, 0), "Waist": (-4, 0, 0), "Neck": (6, 0, 6), "RightHip": (20, 0, 4), "LeftHip": (-8, 0, -4)}
    alvo = Vector((0.0, 4.98, -5.88))
    yaw, tomba = q.encara(alvo, 4), (0, 0)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    for lado, s, y in (("Right", 1, 4.16), ("Left", -1, 4.18)):  # os dedos passam pela frente da barra; o braço vem de trás dela
        gira = eixos(lado, (0, 0.10, -1), (-s, 0, 0))
        pose = agarra(pose, w, lado, (s * 0.728, y, -6.45), gira, (-s * 0.43, -0.02, 0), (0.7 * s, -1, 0.3))
    a = bloco.ladrao(pose, olha=(0.0, 0.05), boca="choro", touca=(0.105, -2.0), mascara=(0.275, 0.060))
    for lado in ("Right", "Left"):
        troca_mao(a, lado, "barra")
    a.poe(tuple(pos), yaw, tomba=tomba)
    for x, y, f, r in ((0.268, 0.415, 2.9, 0.055), (0.312, 0.275, 2.8, 0.062), (0.418, 0.190, 2.8, 0.048)):
        lagrima(q.lugar(x, y, f), r)
    # a capivara no canto, com a chave brilhando entre os dois
    k = 0.40
    canto = q.lugar(0.868, 0.485, 2.45)
    cp = Matrix.Translation(canto - CIMA * (4.0 * k)) @ Matrix.Rotation(math.radians(q.encara(canto, -16)), 4, "Y") @ Matrix.Scale(k, 4)
    capi = poe_modelo("CapivaraJuiza", cp, cheia=True, sem=("Bandeira", "Apito"))
    punho = cp @ Vector((2.16, 3.30, -0.75))
    y = Vector((0, -1, 0)) + q.r * 0.16  # a argola no punho e os dentes para cima
    y.normalize()
    z = (q.f - y * q.f.dot(y)).normalized()
    chave = poe_modelo("ChaveDelegacia", Matrix.Translation(punho) @ Matrix((y.cross(z), y, z)).transposed().to_4x4() @ Matrix.Scale(0.70, 4), cheia=True)
    # a luz: a lâmpada quente do corredor na frente e o luar azul da cela no contorno
    p = a.ponto("Head")
    novas.luz_do_boneco(q, a, 330, 0, 0, fundo=300, chave_cor=(255, 220, 180))
    for r in (-3.4, 3.4):
        mapa.painel(tuple(p + q.r * r + CIMA * 2.4 + q.f * 3.0), tuple(p), 1500, LUAR, 1.4, so=a.objs)
    mapa.painel((-2.2, 7.4, -10.8), (0.0, 4.6, -6.4), 260, (255, 212, 150), 2.0, menos=a.objs)
    mapa.painel((0, 8.2, 3.5), (0, 3.0, -2.0), 1700, (96, 120, 255), 4.0, menos=a.objs)
    for x in (-3.6, 3.6):  # um fio de luz de cada lado das barras
        mapa.painel((x, 6.4, -7.6), (0, 4.8, -6.45), 620, (170, 190, 255), 1.0, so=[cela])
    c = cp @ Vector((0, 4.0, 0))
    mapa.painel(tuple(c - q.r * 1.8 + CIMA * 1.4 - q.f * 1.8), tuple(c), 70, (255, 222, 180), 1.0, so=[capi, chave])
    mapa.painel(tuple(c + q.r * 1.8 + CIMA * 1.4 + q.f * 1.4), tuple(c), 240, (255, 170, 90), 0.8, so=[capi, chave])
    mapa.painel(tuple(punho - q.f * 1.4 + CIMA * 0.6 - q.r * 0.6), tuple(punho + CIMA * 0.4), 40, (255, 240, 200), 0.6, so=[chave])
    novas.doura(0.35)
    foca(q, 4.0, p - q.f * 0.75)
    return dict(vinheta=0.26, sat=1.20, contraste=1.20)


# ---------------------------------------------------------------------------------------------------------------------
# a divisa do NADA x TUDO
# ---------------------------------------------------------------------------------------------------------------------

# a linha do raio, de cima para baixo (em 1920 x 1080)
RAIO = [(1016, -20), (930, 210), (1000, 262), (905, 486), (1004, 560), (918, 790), (980, 836), (890, 1100)]


def _mascara(pts, tam, k, macio):
    im = Image.new("L", (tam[0] * 2, tam[1] * 2), 0)
    ImageDraw.Draw(im).polygon([(x * k * 2, y * k * 2) for x, y in pts], fill=255)
    return np.asarray(im.resize(tam, Image.BOX).filter(ImageFilter.GaussianBlur(macio)), np.float32)[..., None] / 255


def nada_tudo(tam=TAM, amostras=30):
    """3. NADA x TUDO: o mesmo rosto dos dois lados do raio, com uma moeda e com a montanha. A pergunta: como ele saiu de um para o outro?"""
    k = tam[0] / TAM[0]
    meia = (int(round(1100 * k)), tam[1])
    lados = []
    for cena in (_nada, _tudo):
        jeito = cena(meia)
        a = revela.render(meia, amostras, limiar=LIMIAR)[..., :3]
        if tam == TAM:
            revela.guarda(a, "anuncio" + cena.__name__)
        lados.append(np.asarray(acaba(a, **jeito), np.float32) / 255)
    im = np.zeros((tam[1], tam[0], 3), np.float32)
    im[:, :meia[0]] = lados[0]
    direita = np.zeros_like(im)
    direita[:, tam[0] - meia[0]:] = lados[1]
    m = _mascara([*RAIO, (2000, 1100), (2000, -20)], tam, k, 0.6)
    im = im * (1 - m) + direita * m
    # o raio: um miolo branco e a beirada de luz, mais gordo no meio de cada perna
    gordo = [11, 15, 9, 17, 9, 15, 8, 10]
    fio = _mascara([(x - g, y) for (x, y), g in zip(RAIO, gordo)] + [(x + g, y) for (x, y), g in list(zip(RAIO, gordo))[::-1]], tam, k, 0.6)
    halo = np.asarray(Image.fromarray((fio[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26 * k)), np.float32)[..., None] / 255
    perto = np.asarray(Image.fromarray((fio[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8 * k)), np.float32)[..., None] / 255
    luz = halo * np.array((0.55, 0.42, 0.20), np.float32) * 1.6 + perto * np.array((1.0, 0.86, 0.46), np.float32) * 0.9
    im = 1 - (1 - np.clip(im, 0, 1)) * (1 - np.clip(luz, 0, 1))
    im = im * (1 - fio) + np.array((1.0, 0.985, 0.90), np.float32) * fio
    return Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8))


# ---------------------------------------------------------------------------------------------------------------------
# fotografar e a prova
# ---------------------------------------------------------------------------------------------------------------------

CENAS = {"flagra": ("1_flagra", flagra), "fuga": ("2_fuga", fuga), "nada_tudo": ("3_nada_tudo", None), "amigo": ("4_casa_do_amigo", amigo),
         "cofre": ("5_cofre_gigante", cofre), "preso": ("6_preso", preso)}
ESTUDOS = os.path.join(mapa.TMP, "anuncio")


def fotografa(qual, amostras=30, estudo=False):
    nome, cena = CENAS[qual]
    tam, pasta = ((640, 360), ESTUDOS) if estudo else (TAM, PRONTAS)
    amostras = 20 if estudo else amostras
    os.makedirs(pasta, exist_ok=True)
    if cena is None:
        im = nada_tudo(tam, amostras)
    else:
        jeito = cena(tam)
        a = revela.render(tam, amostras, limiar=LIMIAR)[..., :3]
        if not estudo:
            revela.guarda(a, "anuncio_" + qual)
        im = acaba(a, **jeito)
    im.save(os.path.join(pasta, nome + ".png"), optimize=True)
    print(qual, "pronta", flush=True)


def folha(hoje=None, estudo=False, sai=None):
    """As artes em 300 x 170, do tamanho em que aparecem no celular, em cor e em cinza; embaixo, as capas de hoje para comparar."""
    pasta = ESTUDOS if estudo else PRONTAS
    linhas = [[os.path.join(pasta, n + ".png") for n, _ in CENAS.values()]]
    if hoje:
        linhas.append([os.path.join(hoje, f) for f in sorted(os.listdir(hoje)) if "capa" in f and f != "3_capa_fuga.png"])
    w, h, vao = 300, 170, 14
    tela = Image.new("RGB", (6 * (w + vao) + vao, 2 * len(linhas) * (h + vao) + vao), (24, 25, 32))
    for i, linha in enumerate(linhas):
        for j, p in enumerate(p for p in linha if os.path.exists(p)):
            im = Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS)
            for cinza in (0, 1):
                tela.paste(im.convert("L").convert("RGB") if cinza else im, (vao + j * (w + vao), vao + (2 * i + cinza) * (h + vao)))
    tela.save(sai or os.path.join(pasta, "folha_300x170.png"))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "folha":
        folha(next((a_ for a_ in args[1:] if os.path.isdir(a_)), None), "--estudo" in args)
    else:
        for q_ in [a_ for a_ in args if a_ in CENAS] or CENAS:
            fotografa(q_, estudo="--estudo" in args)
