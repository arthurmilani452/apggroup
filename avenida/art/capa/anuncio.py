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
from novas import AZUL, LARANJA, VERMELHO, VIOLETA, Quadro, onde
from tintas import conta, faixa, no

HERE = os.path.dirname(os.path.abspath(__file__))
PRONTAS = os.path.join(HERE, "anuncios")
TAM = (1920, 1080)
CIMA = Vector((0, 1, 0))
CIANO, OURO, LUAR = (120, 226, 255), (255, 190, 92), (120, 150, 255)


# ---------------------------------------------------------------------------------------------------------------------
# os rostos: o mesmo desenho simples do ladrão da capa. Quem fala é o furo da máscara (redondo = susto, caído = tristeza, sorrindo embaixo = festa) e a boca
# ---------------------------------------------------------------------------------------------------------------------

BRANCO, PRETO, GOELA, LINGUA, DENTE = (250, 249, 245, 255), (16, 17, 28, 255), (88, 20, 30, 255), (226, 84, 88, 255), (253, 251, 246, 255)


def _oval(cx, cy, a, b, n=48):
    return [(cx + a * math.cos(t), cy + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


# o furo do lado direito de quem vê (o outro é o espelho), o meio da pupila e o tamanho dela
FUROS = {
    "susto": (_oval(0.268, 0.060, 0.190, 0.202), (0.262, 0.050), (0.058, 0.070)),
    "grito": ([(0.080, 0.085), (0.110, 0.190), (0.200, 0.255), (0.310, 0.240), (0.410, 0.165), (0.452, 0.045), (0.420, -0.075), (0.320, -0.140), (0.200, -0.135),
               (0.105, -0.050)], (0.262, 0.055), (0.066, 0.080)),
    "triste": ([(0.075, 0.110), (0.105, 0.215), (0.190, 0.240), (0.320, 0.165), (0.455, 0.030), (0.440, -0.075), (0.330, -0.135), (0.190, -0.130),
                (0.095, -0.060)], (0.250, 0.010), (0.088, 0.104)),
    "rico": ([(0.070, 0.050), (0.105, 0.165), (0.190, 0.240), (0.290, 0.245), (0.395, 0.185), (0.462, 0.070), (0.440, 0.000), (0.345, 0.030), (0.260, 0.040),
              (0.165, 0.025), (0.095, 0.000)], (0.262, 0.120), (0.082, 0.098)),
    "espia": (_oval(0.268, 0.055, 0.185, 0.178), (0.268, 0.050), (0.092, 0.110)),
}


def _boca_susto(f):
    """Os dentes cerrados de quem foi pego: uma grade de dentes de orelha a orelha, os cantos puxados para baixo."""
    f.forma([(-0.300, -0.250), (-0.150, -0.228), (0.150, -0.228), (0.300, -0.250), (0.360, -0.335), (0.368, -0.430), (0.300, -0.462), (0.150, -0.440),
             (-0.150, -0.440), (-0.300, -0.462), (-0.368, -0.430), (-0.360, -0.335)], GOELA, 0.022)
    f.forma([(-0.285, -0.268), (-0.140, -0.248), (0.140, -0.248), (0.285, -0.268), (0.334, -0.340), (0.338, -0.418), (0.290, -0.440), (0.150, -0.420),
             (-0.150, -0.420), (-0.290, -0.440), (-0.338, -0.418), (-0.334, -0.340)], DENTE, 0.018)
    f.traco([(-0.345, -0.350), (-0.170, -0.336), (0.0, -0.332), (0.170, -0.336), (0.345, -0.350)], 0.018, GOELA)
    for x in (-0.255, -0.155, -0.052, 0.052, 0.155, 0.255):
        f.traco([(x, -0.246), (x * 1.04, -0.434)], 0.013, GOELA)


def _boca_grito(f):
    """O berro: a boca toda aberta, os dentes de cima e a língua."""
    f.forma([(-0.150, -0.190), (0.150, -0.190), (0.255, -0.255), (0.310, -0.380), (0.285, -0.500), (0.180, -0.548), (0.0, -0.556), (-0.180, -0.548),
             (-0.285, -0.500), (-0.310, -0.380), (-0.255, -0.255)], GOELA, 0.022)
    f.forma([(-0.140, -0.202), (0.140, -0.202), (0.232, -0.262), (0.205, -0.302), (0.0, -0.312), (-0.205, -0.302), (-0.232, -0.262)], DENTE, 0.012)
    f.forma(_oval(0.0, -0.520, 0.185, 0.080), LINGUA)
    f.forma([(-0.330, -0.560), (0.330, -0.560), (0.330, -0.600), (-0.330, -0.600)], (0, 0, 0, 0))


def _boca_choro(f):
    """O berreiro: a boca aberta virada para baixo e tremendo, com as lágrimas descendo dos dois olhos."""
    for k in (-1, 1):
        f.traco([(k * 0.300, -0.100), (k * 0.318, -0.260), (k * 0.330, -0.420), (k * 0.322, -0.590)], [0.110, 0.120, 0.150, 0.170], (120, 200, 250, 255))
        f.traco([(k * 0.290, -0.120), (k * 0.306, -0.270), (k * 0.316, -0.420), (k * 0.308, -0.560)], [0.034, 0.040, 0.052, 0.050], (226, 246, 255, 255))
    f.forma([(-0.215, -0.485), (-0.200, -0.370), (-0.120, -0.265), (0.0, -0.235), (0.120, -0.265), (0.200, -0.370), (0.215, -0.485), (0.150, -0.505),
             (0.070, -0.478), (0.0, -0.500), (-0.070, -0.478), (-0.150, -0.505)], GOELA, 0.018)
    f.forma([(-0.118, -0.290), (0.0, -0.254), (0.118, -0.290), (0.130, -0.318), (0.0, -0.298), (-0.130, -0.318)], DENTE, 0.008)
    f.forma(_oval(0.0, -0.452, 0.105, 0.038), LINGUA)


def _boca_triste(f):
    """O beicinho."""
    f.traco([(-0.175, -0.425), (-0.100, -0.355), (0.0, -0.330), (0.100, -0.355), (0.175, -0.425)], [0.050, 0.064, 0.070, 0.064, 0.050], (96, 40, 34, 255))
    f.traco([(-0.060, -0.470), (0.0, -0.458), (0.060, -0.470)], [0.026, 0.034, 0.026], (176, 112, 82, 255))


def _boca_rico(f):
    """A gargalhada: os dentes todos, um deles de ouro."""
    f.forma([(-0.330, -0.195), (-0.160, -0.215), (0.0, -0.220), (0.160, -0.215), (0.330, -0.195), (0.320, -0.330), (0.235, -0.460), (0.105, -0.530), (0.0, -0.540),
             (-0.105, -0.530), (-0.235, -0.460), (-0.320, -0.330)], GOELA, 0.020)
    f.forma([(-0.308, -0.208), (0.0, -0.232), (0.308, -0.208), (0.290, -0.318), (0.150, -0.345), (0.0, -0.350), (-0.150, -0.345), (-0.290, -0.318)], DENTE, 0.012)
    f.forma([(0.060, -0.229), (0.158, -0.222), (0.150, -0.345), (0.060, -0.350)], (255, 190, 40, 255), 0.006)
    for x in (-0.158, -0.052, 0.054, 0.160):
        f.traco([(x, -0.226), (x, -0.344)], 0.010, (196, 176, 168, 255))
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


def dedos(a, m, lado, caminho, polegar=None, r=0.118, pele=None):
    """Os dedos da mão no lugar `m` (nos eixos do boneco `a`). caminho: [(quanto o dedo vai para o lado da palma, quanto passa do meio da mão para a ponta)];
    polegar: [(palma, ponta, para o lado do polegar)]."""
    s, pele = (1 if lado == "Right" else -1), pele or bloco._pele(bloco.PELE)
    for i, comp in enumerate((0.95, 1.0, 0.97, 0.86)):  # cada dedo de um tamanho
        v, t = _dedo([(-s * p, -(0.1 + (q - 0.1) * comp), -0.335 + 0.223 * i) for p, q in caminho], r)
        a.malha("dedo", bloco.poe(v, m), t, pele, v)
    if polegar:
        v, t = _dedo([(-s * p, -q, -z) for p, q, z in polegar], r * 1.12)
        a.malha("polegar", bloco.poe(v, m), t, pele, v)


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


def chao_da_cabeca(pose, alvo, yaw, tomba=(0, 0)):
    """O chão do boneco para o meio da cabeça dele cair no ponto `alvo` do mapa."""
    return Vector(alvo) - (onde(pose, (0, 0, 0), yaw, tomba) @ bloco.esqueleto(pose)["Head"]).translation


# ---------------------------------------------------------------------------------------------------------------------
# o céu, a luz e as coisinhas
# ---------------------------------------------------------------------------------------------------------------------

CEUS = {
    "tarde": list(tintas.CEU),
    "noite": [(-90, (26, 24, 52)), (-8, (52, 50, 104)), (0, (86, 92, 178)), (6, (70, 82, 176)), (16, (46, 58, 146)), (34, (28, 36, 104)), (90, (14, 18, 58))],
    "cinza": [(-90, (78, 86, 104)), (-8, (112, 124, 146)), (0, (150, 164, 186)), (8, (132, 148, 174)), (20, (108, 124, 154)), (45, (84, 100, 134)), (90, (64, 78, 112))],
    "ouro": [(-90, (150, 96, 70)), (-8, (240, 160, 96)), (0, (255, 206, 118)), (6, (255, 186, 100)), (16, (250, 152, 96)), (32, (226, 116, 118)), (90, (142, 76, 150))],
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


def lagrima(p, r, cai=(0, -1, 0)):
    """Uma gota d'água no ar (Roblox)."""
    mat = tintas._TINTAS.get("lagrima")
    if mat is None:
        mat, t = tintas._novo("lagrima")
        cor = e.lin((150, 216, 255))
        b = no(t, "BsdfPrincipled", Base_Color=cor, Roughness=0.03, IOR=1.33, Coat_Weight=1.0, Coat_Roughness=0.02, Emission_Color=cor, Emission_Strength=0.35)
        tintas._fecha(t, b.outputs[0])
        tintas._TINTAS["lagrima"] = mat
    perfil = [(r * math.sin(t) * (1 if t < 1.7 else (math.pi - t) / (math.pi - 1.7) * 0.98 ** (t * 4) / math.sin(t) * math.sin(1.7)), -r * math.cos(t) * (1 if t < 1.7 else 1.5))
              for t in np.linspace(0.001, math.pi - 0.001, 30)]
    v, t = bloco.revolve(perfil, 28)
    y = -Vector(cai).normalized()
    x = y.orthogonal().normalized()
    m = Matrix.Translation(Vector(p)) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()
    return e.objeto("lagrima", [mapa.C @ (m @ Vector(k)) for k in v], [tuple(int(i) for i in f) for f in t], mat)


# ---------------------------------------------------------------------------------------------------------------------
# a tropa inteira (as entradas do policia.FUGA daqui; a primeira também é quem dá o flagra)
# ---------------------------------------------------------------------------------------------------------------------

TROPA = {
    "Coxinha": dict(policia.FUGA["Coxinha"], x=0.090, fundo=9.0),
    "Magrela": dict(quando=0.3, x=0.255, fundo=11.0, vira=24, tomba=(-24, 0), olha=(10, 2, -4), grita=(1.2, 2.0, 0), pernas=policia._pernas(0, 60, -15, 84, 50, 14),
                    bracos={"Right": dict(mao=(-0.70, 0.60, -0.3, 0.85), cot=(-1, -0.5, 0.1), cabo=(-0.1, 1, -0.2)),
                            "Left": dict(mao=(0.8, 0.2, -0.6, 0.90), cot=(0.4, -1, 0.2), dedos=(0.8, 0.3, -0.6))}),
    "Bigode": dict(policia.FUGA["Bigode"], x=0.690, fundo=9.6, vira=-20, olha=(-10, 6, -4)),
    "Lurdinha": dict(policia.FUGA["Lurdinha"], x=0.845, fundo=8.0, vira=-24, olha=(-12, 2, 6)),
    "Novato": dict(quando=0.3, x=0.975, fundo=9.8, vira=-26, tomba=(-28, 0), olha=(-14, 4, 5), grita=(1.1, 2.0, 0), pernas=policia._pernas(4, 62, -15, 82, 46, 16),
                   bracos={"Right": dict(mao=(-0.55, 0.75, -0.2, 0.85), cot=(-1, -0.4, 0.1), cabo=(-0.4, 1, -0.1)),
                           "Left": dict(mao=(0.6, 0.0, -0.9, 0.9), cot=(0.5, -1, 0.1), dedos=(0.5, 0.2, -0.9))}),
}


# ---------------------------------------------------------------------------------------------------------------------
# as cenas
# ---------------------------------------------------------------------------------------------------------------------

def flagra(tam=TAM):
    """1. O FLAGRA: a cara de susto abraçada no diamante gigante, que acende o rosto por baixo; atrás, na joalheria apagada, a lanterna do policial acende.
    A pergunta: e agora, o que ele faz?"""
    policia.FUGA = {"Bigode": dict(quando=0.2)}
    gente = policia.corpos()
    ceu("noite", clarao=0.0)
    q = Quadro((-2.0, 5.0, 3.0), (-2.6, 5.05, 13.0), 40, tam)
    mapa.abre()
    for n in ("SalaoJoalheria", "BalcaoJoalheria", "PisoJoalheria"):
        mapa.modelo(n)
    mapa._ceu(0.10)
    pose = {"Root": (-8, 0, 0), "Waist": (-8, 10, 0), "Neck": (8, -8, -4)}
    alvo = q.lugar(0.385, 0.640, 3.75)
    yaw, tomba = q.encara(alvo, -10), (0, 3)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w, k = onde(pose, tuple(pos), yaw, tomba), 0.36
    ponta = q.lugar(0.425, 0.045, 2.95)
    meio = ponta + CIMA * (1.80 * k)
    for lado, s in (("Right", -1), ("Left", 1)):  # a mão direita dele fica na esquerda da foto
        gira = eixos(lado, q.rumo(-s * 0.25, 0.35, -1), q.rumo(-s, 0.1, 0.0))
        pose = agarra(pose, w, lado, meio + q.r * (s * 1.62 * k) + q.f * 0.05, gira, (0.40 * s * -1, -0.05, 0) if lado == "Right" else (0.40 * s, -0.05, 0),
                      (0.8 * s * -1, -1, 0.2))
    a = bloco.ladrao(pose, olha=(0.0, 0.0), boca="susto", **ARREGALA)
    for lado in ("Right", "Left"):
        dedos(a, a.m[lado + "Hand"], lado, [(-0.02, 0.10), (0.10, 0.42), (0.36, 0.66)], [(0.20, 0.02, 0.36), (0.46, 0.16, 0.44), (0.66, 0.34, 0.40)])
    a.poe(tuple(pos), yaw, tomba=tomba)
    joia = novas.diamante(Matrix.Translation(ponta) @ Matrix.Rotation(math.radians(q.encara(ponta, 12)), 4, "Y") @ giro(-10, 0, 5), k)
    joia[0].data.materials[0] = novas.gema("1E8CF0", "D2F8FF", 1.05)
    # a luz: o diamante por baixo, um resto de luz na frente para a pele continuar pele, e a lanterna no contorno
    p = a.ponto("Head")
    mapa.painel(tuple(meio + CIMA * 0.62 - q.f * 0.55), tuple(p - CIMA * 0.15), 26, CIANO, 0.9, so=a.objs)
    mapa.painel(tuple(meio + CIMA * 0.2 - q.f * 0.9 - q.r * 1.6), tuple(meio), 16, CIANO, 0.8, so=a.objs)
    mapa.lampada(meio - q.f * 0.2 - CIMA * 0.5, 40, CIANO, 0.5)
    novas.luz_do_boneco(q, a, 250, 0, 0, fundo=900, junto=joia)
    mapa.painel(tuple(p + q.r * 3.6 + CIMA * 1.6 + q.f * 3.2), tuple(p), 1900, (255, 232, 178), 1.0, so=[*a.objs, *joia])
    mapa.painel(tuple(p - q.r * 4.0 + CIMA * 2.4 + q.f * 3.0), tuple(p), 1100, LUAR, 1.4, so=a.objs)
    # o policial: a silhueta de quepe, a farda azul raspada de luz e a lanterna na mão
    c = policia.corre(q, gente["Bigode"], x=0.800, fundo=9.4, vira=14, tomba=(-3, 0), olha=(-4, -3, 0), grita=(1.1, 1.2, 0), pernas=policia._pernas(8, 6, 0, -6, 6, 0, 5),
                      piso=0.0, bracos={"Right": dict(mao=(-0.32, -0.10, -1, 0.80), cot=(-0.6, -1, 0.2), cabo=(-0.42, -0.02, -1)),
                                        "Left": dict(mao=(0.45, -0.9, -0.2, 0.92), cot=(1, -0.2, 0.3), dedos=(0.1, -1, -0.1))})
    for o in [o for o in c.objs if "HandRCassetete" in o.name or "HandRPonta" in o.name]:
        c.objs.remove(o)
        bpy.data.objects.remove(o)
    mao = c.ponto("RightHand", (0.99 * 0.9, 1.66 * 1.02, 0))
    mira = (q.lugar(0.60, 0.42, 1.0) - mao).normalized()
    z = -mira
    x = CIMA.cross(z).normalized()
    m = Matrix.Translation(mao) @ Matrix((x, z.cross(x), z)).transposed().to_4x4() @ Matrix.Scale(1.25, 4)
    poe_modelo("LanternaZe", m, acesas={"Luz": ((255, 244, 206), 26.0, 5.0)})
    lente = m @ Vector((0, 0, -1.05))
    feixe(lente, lente + mira * 7.4, 0.34, 2.5, (255, 226, 160), 0.85)
    mapa.painel(tuple(c.ponto("Head") + q.f * 2.4 + CIMA * 1.6 + q.r * 1.8), tuple(c.ponto("Head")), 1500, (70, 120, 255), 1.2, so=c.objs)
    mapa.painel(tuple(c.ponto("Head") + q.f * 2.0 + CIMA * 0.6 - q.r * 2.4), tuple(c.ponto("Head")), 700, (255, 210, 150), 1.0, so=c.objs)
    mapa.painel(tuple(lente + mira * 0.5 + CIMA * 0.1), tuple(c.ponto("Head") - CIMA * 0.4), 40, (255, 226, 170), 0.5, so=c.objs)
    # o fundo: o porta-joias rosa e os dourados só insinuados
    mapa.painel((-6, 12, 14), (-2, 5, 30), 1500, (90, 96, 255), 6, menos=[*a.objs, *c.objs, *joia])
    mapa.painel((6, 9, 18), (0, 7, 30), 900, (255, 150, 190), 4, menos=[*a.objs, *c.objs, *joia])
    novas.doura(0.45)
    q.aponta(9.0, tuple(p - q.f * 0.5))
    return dict(vinheta=0.30, sat=1.20, contraste=1.22)


def fuga(tam=TAM):
    """2. A FUGA: ele vem correndo para cima da lente, berrando, o dinheiro voando do saco e a tropa inteira colada atrás, com a viatura. Será que escapa?"""
    policia.FUGA = TROPA
    gente = policia.corpos()
    olho = (-9.0, 2.7, 0.4)
    q = Quadro(olho, novas._mira(olho, 9), 56, tam)
    ceu("tarde")
    m = novas.rua(q.olho, q.mira, q.campo, tam, sem=("ArcoBairro", "LetreiroPastelaria"), com_nuvens=False)
    novas.tampa_fresta(m)
    mapa.nuvens(olho, quais=[1, 2, 3], sobe=3)
    pose = {"Root": (-20, 0, 0), "Waist": (-6, 10, -3), "Neck": (22, -8, -3), "RightHip": (84, 0, 6), "RightKnee": (-52, 0, 0), "RightAnkle": (16, 0, 0),
            "LeftHip": (-42, 0, -6), "LeftKnee": (-52, 0, 0), "LeftAnkle": (-30, 0, 0)}
    alvo = q.lugar(0.470, 0.625, 3.55)
    yaw, tomba = q.encara(alvo, 6), (0, 4)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    pose = agarra(pose, w, "Right", q.lugar(0.250, 0.300, 2.55), eixos("Right", q.rumo(-0.35, 0.75, -0.55), q.rumo(0.1, -0.5, -1)), (0, 0, 0), (0.7, -1, 0.1))
    pose = novas.maos(pose, tuple(pos), yaw, tomba, None, q.lugar(0.685, 0.340, 3.55), cot_e=(-0.8, -0.7, 0.2))
    a = bloco.ladrao(pose, olha=(0.0, 0.0), boca="grito", **ARREGALA)
    dedos(a, a.m["RightHand"], "Right", [(-0.06, 0.10), (-0.05, 0.45), (0.06, 0.74)], [(0.10, -0.02, 0.38), (0.20, 0.16, 0.60), (0.24, 0.34, 0.74)])
    a.poe(tuple(pos), yaw, tomba=tomba)
    novas.saco(a, q, 1.35, (-0.62, -0.72, -0.10), lado="Left", vira=-16, corda=False)
    voa = bloco.notas([(q.lugar(0.800, 0.250, 3.3), (15, 60, 28), 0.9, 0.35, 1.0, 1), (q.lugar(0.905, 0.150, 4.2), (-20, 110, 36), 0.9, 0.35, 1.0, 3),
                       (q.lugar(0.640, 0.900, 5.0), (30, 70, -24), 0.9, 0.35, 1.0, 4), (q.lugar(0.345, 0.905, 5.6), (-24, 96, 20), 0.8, 0.30, 1.0, 2),
                       (q.lugar(0.075, 0.180, 3.8), (-38, 120, 16), 0.8, 0.35, 1.0, 8), (q.lugar(0.130, 0.875, 7.0), (10, 80, 40), 0.9, 0.35, 1.0, 6),
                       (q.lugar(0.930, 0.860, 6.6), (-15, 96, -36), 0.9, 0.35, 1.0, 5), (q.lugar(0.560, 0.120, 2.9), (-50, 80, 12), 0.8, 0.30, 0.9, 7)])
    novas.luz_do_boneco(q, a, 420, 3400, 1.5, junto=voa)
    for nome, chave in (("Coxinha", 260), ("Magrela", 300), ("Bigode", 420), ("Lurdinha", 260), ("Novato", 260)):
        c = policia.corre(q, gente[nome], **{k: v for k, v in TROPA[nome].items()})
        novas.luz_do_boneco(q, c, chave, 1500, 0.9)
    novas.viatura(q.chao(0.600, 18), -84)
    novas.viatura(q.chao(0.180, 21), -98)
    q.aponta(5.0, tuple(a.ponto("Head")))
    return dict(vinheta=0.20, sat=1.18)


def _nada(tam):
    """A metade do NADA: o barraco cinza, a cara de choro e uma moeda só."""
    ceu("cinza", clarao=0.0)
    q = Quadro((5.0, 3.6, 128.0), (4.0, 4.3, 138.0), 40, tam)
    malhas.prepara(mapa.CHEIAS + ["Casa1"])
    m = mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-80, 80), z=(110, 260), sem=novas.limpa("Portao1", "CaixaCorreio", "PalcoEsteira", "Estante"),
                   com_lua=False, com_nuvens=False, ambiente=0.55, postes=0.0)
    novas.molha(m["chaos"], seco=0.6, molhado=0.25)
    pose = {"Root": (2, 0, 0), "Waist": (-8, 0, 0), "Neck": (-10, 0, 5), "LeftShoulder": (4, 0, -5), "LeftElbow": (10, 0, 0)}
    alvo = q.lugar(0.425, 0.590, 4.6)
    yaw, tomba = q.encara(alvo, 4), (0, 0)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    palma = q.lugar(0.400, 0.215, 3.75)
    pose = agarra(pose, w, "Right", palma, eixos("Right", q.rumo(0.8, 0.15, -0.55), CIMA), (0, 0, 0), (0.7, -1, 0.1))
    a = bloco.ladrao(pose, olha=(0.0, -0.45), boca="triste", touca=(0.105, -2.0), mascara=(0.275, 0.060))
    dedos(a, a.m["RightHand"], "Right", [(0.10, 0.10), (0.10, 0.40), (0.24, 0.64)], [(0.16, 0.00, 0.38), (0.34, 0.14, 0.52), (0.46, 0.26, 0.50)])
    a.poe(tuple(pos), yaw, tomba=tomba)
    ouro = moeda(a.ponto("RightHand", (-0.62, -0.10, 0)), 0.30, q, (14, 8))
    novas.luz_do_boneco(q, a, 330, 0, 0, fundo=300, chave_cor=(206, 220, 255), junto=[ouro])
    p = a.ponto("Head")
    mapa.painel(tuple(p - q.r * 4 + CIMA * 3 + q.f * 3.4), tuple(p), 1500, (190, 212, 255), 1.6, so=a.objs)
    mapa.painel(tuple(p + q.r * 4 + CIMA * 2 + q.f * 3.4), tuple(p), 800, (190, 212, 255), 1.6, so=a.objs)
    mapa.painel(tuple(ouro.matrix_world.translation), tuple(p), 0.1, OURO, 0.3)
    q.aponta(5.0, tuple(p))
    return dict(sat=0.62, contraste=1.18, vinheta=0.0, sombra=(0.94, 0.98, 1.08), luz=(0.96, 1.0, 1.05), exposicao=0.86)


def _tudo(tam):
    """A metade do TUDO: o mesmo rosto, de coroa e rindo, na montanha de dinheiro da mansão acesa."""
    ceu("ouro", (-0.97, 0.13, 0.30), 1.1, (255, 196, 96))
    q = Quadro((-112.0, 3.4, 3.0), (-122.0, 4.5, 2.2), 40, tam)
    malhas.prepara(mapa.CHEIAS + ["Casa4", "Porta"])
    some = novas.limpa("Casa4", "Porta", "TravaBlindado", "TravaAco", "TravaFerro", "CaixaCorreio", "Estante", "Portao3", "Cerca3", "PalcoEsteira", "FonteNobre")
    m = mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-330, -100), z=(-150, 150), sem=some, com_lua=False)
    novas.molha(m["chaos"], seco=0.6, molhado=0.2)
    mapa.modelo("Casa4", (-162, 0.1, 0), 90, 1, True, jeitos={"Vidro": novas.vidraca()})
    mapa.modelo("Porta", (-162.4, 3.5, 0), 90, 1, True)
    mapa.sol((-0.90, 0.24, 0.42), 3.4, (255, 176, 92), 4)
    pose = {"Root": (2, 0, 0), "Waist": (4, 0, 0), "Neck": (2, 0, -5)}
    alvo = q.lugar(0.573, 0.590, 4.6)
    yaw, tomba = q.encara(alvo, -4), (0, 0)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    pose = novas.maos(pose, tuple(pos), yaw, tomba, q.lugar(0.300, 0.330, 4.2), q.lugar(0.830, 0.330, 4.2), cot_d=(0.8, -1, 0.1), cot_e=(-0.8, -1, 0.1))
    a = bloco.ladrao(pose, olha=(0.0, 0.0), boca="rico", touca=(0.105, -2.0), mascara=(0.275, 0.060))
    a.poe(tuple(pos), yaw, tomba=tomba)
    poe_modelo("Coroa", a.mundo @ a.m["Head"] @ Matrix.Translation((0.02, 0.86, 0.0)) @ giro(4, 180, -5) @ Matrix.Scale(1.12, 4), cheia=True)
    notas = []
    for lado, vira in (("Right", 118), ("Left", 62)):
        notas += grana.leque(a.ponto(lado + "Hand", (0, 0.10, 0)), q.r, q.u, 6, 86, vira, longe=0.62)
    pe = q.lugar(0.560, 0.0, 4.0)
    grana.monte((pe.x, pe.y - 1.35, pe.z), 3.6, 1.75, semente=6, macos=60)
    voa = [moeda(q.lugar(x, y, f), 0.26, q, v) for x, y, f, v in ((0.24, 0.80, 4.4, (30, 20)), (0.90, 0.86, 5.0, (-40, 10)), (0.36, 0.93, 6.0, (60, -20)),
                                                                 (0.83, 0.62, 5.6, (20, 30)), (0.20, 0.60, 6.4, (-30, 15)))]
    novas.luz_do_boneco(q, a, 430, 3000, 0, junto=[*notas, *voa])
    p = a.ponto("Head")
    mapa.painel(tuple(p + q.r * 4.4 + CIMA * 1.6 + q.f * 3.4), tuple(p), 2400, (255, 176, 84), 1.6, so=a.objs)
    topo = pe + CIMA * 0.4
    mapa.painel(tuple(topo - q.r * 2.4 + CIMA * 4 - q.f * 3), tuple(topo), 520, (255, 222, 160), 2.4, menos=[*a.objs])
    mapa.painel(tuple(topo + CIMA * 0.3 - q.f * 1.2), tuple(p), 60, (255, 196, 90), 1.6, so=a.objs)  # o ouro devolve luz no queixo
    novas.doura(0.40)
    q.aponta(5.0, tuple(p))
    return dict(sat=1.24, contraste=1.16, vinheta=0.0, exposicao=0.96)


def amigo(tam=TAM):
    """4. A CASA DO AMIGO: só os olhos e os dedos dele por cima do muro; lá dentro o dono ronca em cima do dinheiro e o cachorro abre UM olho, para você."""
    ceu("noite", (-0.6, 0.2, -0.8), 0.25, (120, 150, 255))
    malhas.prepara(mapa.CHEIAS + ["Casa4", "Porta", "CaoCaramelo"])
    olho = (-128.0, 6.0, 6.0)
    q = Quadro(olho, (-138.0, 5.35, 6.6), 44, tam)
    some = novas.limpa("Casa4", "Porta", "TravaBlindado", "TravaAco", "TravaFerro", "CaixaCorreio", "Estante", "Portao3", "Cerca3", "PalcoEsteira", "FonteNobre")
    mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-330, -100), z=(-150, 150), sem=some, com_lua=False, com_nuvens=False, ambiente=0.42)
    mapa.modelo("Casa4", (-166, 0.1, -8), 90, 1, True, jeitos={"Vidro": novas.vidraca()})
    mapa.modelo("Porta", (-166.4, 3.5, -8), 90, 1, True)
    # o muro: reto, da esquerda de perto para o fundo da direita, com o topo na altura do nariz dele
    alvo = q.lugar(0.300, 0.640, 3.35)
    ang = 20.0
    anda = (q.f * math.cos(math.radians(ang)) + q.r * math.sin(math.radians(ang)))
    anda = Vector((anda.x, 0, anda.z)).normalized()
    fora = anda.cross(CIMA).normalized()  # do lado do quintal
    if fora.dot(q.r) < 0:
        fora = -fora
    topo = alvo.y - 0.16
    muro = alvo + fora * 0.95
    tijolo, capa, friso = tintas.tinta("B05C48", "pedra"), tintas.tinta("D6D2CA", "pedra"), tintas.tinta("FFC83D", "metal")
    base = Matrix((anda, CIMA, anda.cross(CIMA))).transposed().to_4x4()
    for alto, baixo, grosso, mat in ((topo - 0.34, -0.5, 0.80, tijolo), (topo - 0.24, topo - 0.36, 0.92, friso), (topo, topo - 0.26, 1.10, capa)):
        meio = Vector((muro.x, (alto + baixo) / 2, muro.z)) + anda * 16
        grana._macia("muro", 44, alto - baixo, grosso, mat, Matrix.Translation(meio) @ base, 0.05)
    pose = {"Root": (0, 0, 0), "Neck": (-4, 0, -5)}
    yaw = q.encara(alvo, 30)
    pos = chao_da_cabeca(pose, alvo, yaw)
    a = bloco.ladrao({**pose, "RightShoulder": (150, 0, 10), "LeftShoulder": (150, 0, -10)}, olha=(0.75, -0.25), boca="espia", **ARREGALA)
    a.poe(tuple(pos), yaw)
    # as mãos penduradas no topo do muro, uma de cada lado do rosto
    maos_ = bloco.Ator("maos")
    for lado, quanto in (("Right", -1.12), ("Left", 1.05)):
        p = Vector((muro.x, topo, muro.z)) + anda * quanto - fora * 0.42
        g = eixos(lado, fora * 1.0 - CIMA * 0.10, -CIMA)
        m = Matrix.Translation(p + CIMA * 0.36) @ g.to_4x4()
        v, t = bloco.coluna(0.36, 0.455, -0.20, 0.36, 0.19, 0.10, 0.13, 0.08)
        maos_.malha("mao", bloco.poe(v, m), t, bloco._pele(bloco.PELE), v)
        dedos(maos_, m, lado, [(0.06, 0.10), (0.02, 0.52), (0.22, 0.86), (0.62, 0.92)], None, 0.122)
    # o monte, o dono e o cachorro
    pe = q.chao(0.800, 9.6)
    alto = grana.monte(tuple(pe), 4.6, 4.2, semente=9, macos=110, soltas=16, livre=[(pe.x, pe.z, 1.2)])
    dono(q, Vector((pe.x, alto(pe.x, pe.z), pe.z)))
    cao = q.chao(0.690, 6.6)
    h = max(alto(cao.x, cao.z), 0.4)
    mapa.modelo("CaoCaramelo", (cao.x, h + 1.2, cao.z), q.encara(cao, -6), 1.15, True,
                moves=[{"label": "OlhoD", "axis": "x", "deg": 100, "pivot": (0.2315, 1.8352, -0.9023), "offset": (0, 0, 0)}])
    p = a.ponto("Head")
    novas.luz_do_boneco(q, a, 300, 0, 0, fundo=500, chave_cor=(255, 226, 190), junto=maos_.objs)
    mapa.painel(tuple(p - q.r * 3.6 + CIMA * 3.0 + q.f * 3.4), tuple(p), 2600, LUAR, 1.4, so=[*a.objs, *maos_.objs])
    mapa.painel(tuple(pe - q.f * 6 + CIMA * 9), tuple(pe + CIMA * 3), 1700, (255, 206, 130), 3.0, menos=[*a.objs, *maos_.objs])
    mapa.painel(tuple(pe + q.f * 7 + CIMA * 8 - q.r * 5), tuple(pe + CIMA * 3), 2600, LUAR, 2.0)
    novas.doura(0.40)
    q.aponta(6.0, tuple(p))
    return dict(vinheta=0.26, sat=1.20, contraste=1.20)


def rosto_dono(nome="rosto_dono"):
    """Dormindo: os olhos fechados num sorriso e a boca aberta do ronco."""
    f = bloco.Folha()
    for k in (-1, 1):
        f.traco([(k * 0.10, 0.030), (k * 0.17, -0.030), (k * 0.255, -0.050), (k * 0.34, -0.030), (k * 0.41, 0.030)], [0.040, 0.052, 0.056, 0.052, 0.040], (40, 26, 30, 255))
    f.forma(_oval(0.02, -0.290, 0.120, 0.100), GOELA)
    f.forma(_oval(0.02, -0.345, 0.075, 0.035), LINGUA)
    return f.grava(nome)


def dono(q, topo):
    """O dono da casa: outro jogador, de pijama e touca de dormir, esparramado em cima do dinheiro."""
    pijama = bloco._pano("pijama", "5FA8F2", ("EAF4FF", 0.36, 0.42, 0.0), trama=26.0)
    punho = bloco._pano("punho do pijama", "F4F0E6", trama=26.0)
    pele = "D89A6A"
    pose = {"RightShoulder": (150, 0, 60), "RightElbow": (30, 0, 0), "LeftShoulder": (20, 0, -50), "LeftElbow": (30, 0, 0), "Neck": (6, 0, 14),
            "RightHip": (14, 0, 14), "RightKnee": (-20, 0, 0), "LeftHip": (4, 0, -16), "LeftKnee": (-8, 0, 0)}
    a = bloco.corpo("Dono", pose, pijama, pijama, punho, punho, bloco._pele(pele), None, tintas.tinta("F4F0E6", "pano"), tintas.tinta("E8E0D0", "borracha"), punho)
    bloco._cabeca(a, bloco._pele(pele, rosto_dono()))
    bloco._gorro_natal(a, a.m["Head"], -1)
    for o in a.objs:
        if o.name.split(".")[0] == "Dono gorro":
            o.data.materials[0] = bloco._pano("touca de dormir", "3A66D8", ("F2F5FF", 0.30, 0.30, 0.0), trama=40.0)
    a.poe((0, 0, 0), 0)
    # deitado de costas, a cabeça mais alta e virada para a lente
    m = Matrix.Translation(topo + CIMA * 0.55) @ Matrix.Rotation(math.radians(q.encara(topo, 62)), 4, "Y") @ giro(62, 0, 0) @ Matrix.Translation((0, -3.0, 0))
    a.mundo = m
    a.raiz.matrix_world = mapa.C @ m @ mapa.CI
    bpy.context.view_layer.update()
    return a


def cofre(tam=TAM):
    """5. O COFRE GIGANTE: a porta redonda do Banco se abre, sai luz de ouro, e ele fica pequenininho na frente com o saco vazio. O que tem lá dentro?"""
    ceu("noite", clarao=0.0)
    q = Quadro((-1.5, 2.3, 1.5), (0.6, 8.3, 30.0), 47, tam)
    mapa.abre()
    malhas.prepara(["CofraoParede", "CofraoPorta", "CofraoSaguao", "CofraoSala", "CofraoMontanha"])
    mapa.abre()
    for n in ("CofraoParede", "CofraoSaguao"):
        mapa.modelo(n, cheia=True)
    gira = [{"label": k, "axis": "y", "deg": -96, "pivot": (0, 0, 0), "offset": (0, 0, 0)} for k in ("Disco", "Volante", *(f"Pino{i}" for i in range(1, 13)))]
    mapa.modelo("CofraoPorta", (8.6, 0, 30), cheia=True, moves=gira)
    mapa.modelo("CofraoSala", (0, 0, 32), cheia=True)
    mapa.modelo("CofraoMontanha", (0, 0, -6), 0, (2.2, 2.0, 1.0), cheia=True)
    mapa._ceu(0.10)
    pos = Vector((-0.3, 0.05, 27.0))
    pose = {"Root": (4, 0, 0), "Neck": (18, 0, 0), "RightHip": (-3, 0, 8), "LeftHip": (4, 0, -8), "RightShoulder": (-6, 0, 16), "RightElbow": (14, 0, 0),
            "LeftShoulder": (6, 0, -12), "LeftElbow": (20, 0, 0)}
    a = bloco.ladrao(pose, boca="esperto")
    a.poe(tuple(pos), 180)
    saco_vazio(a, "Right", 1.5)
    # o ouro: a luz nasce lá dentro, sai pela porta e desce pelo tapete até a câmera
    mapa.painel((0, 14, 40), (0, 5, 58), 26000, OURO, 8)
    mapa.painel((0, 9, 52), (0, 6.5, 20), 42000, (255, 184, 80), 9, 9)
    mapa.painel((0, 8, 33), (0, 1.0, 12), 9000, (255, 196, 100), 8, 8)
    feixe((0, 8, 34), (-0.8, 5.0, 4), 7.4, 10.5, (255, 186, 84), 0.55, 1.2)
    mapa.painel((10, 16, 8), (6, 8, 28), 3000, (120, 140, 255), 6)
    mapa.painel((-14, 14, 10), (-8, 8, 30), 2200, (120, 120, 255), 6)
    novas.doura(0.45)
    q.aponta(1.0, tuple(a.ponto("Head")))
    return dict(vinheta=0.30, sat=1.18, contraste=1.20, brilho=1.3)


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
    q = Quadro((0.35, 4.75, -10.6), (0.18, 4.70, -4.0), 44, tam)
    malhas.prepara(["CapivaraJuiza", "Cela", "ChaveDelegacia"])
    mapa.abre()
    mapa.modelo("Cela", cheia=True)
    mapa._ceu(0.12)
    pose = {"Root": (-6, 0, 0), "Waist": (-4, 0, 0), "Neck": (6, 0, 7), "RightHip": (20, 0, 4), "LeftHip": (-8, 0, -4)}
    alvo = Vector((0.0, 5.00, -5.90))
    yaw, tomba = q.encara(alvo, 0), (0, 0)
    pos = chao_da_cabeca(pose, alvo, yaw, tomba)
    w = onde(pose, tuple(pos), yaw, tomba)
    para_nos = Vector((0, 0, -1))
    for lado, s in (("Right", 1), ("Left", -1)):
        gira = eixos(lado, para_nos + Vector((0, 0.05 * s, 0)), Vector((-s, 0, 0)))
        pose = agarra(pose, w, lado, (s * 0.728, 4.28 if s > 0 else 4.42, -6.45), gira, (-s * 0.06, -0.41, 0), (0.6 * s, -1, 0.3))
    a = bloco.ladrao(pose, olha=(0.0, 0.05), boca="choro", touca=(0.105, -2.0), mascara=(0.275, 0.060))
    for lado in ("Right", "Left"):
        dedos(a, a.m[lado + "Hand"], lado, [(-0.24, 0.10), (-0.26, 0.42), (0.00, 0.70), (0.30, 0.60), (0.36, 0.40)], [(0.26, 0.0, 0.40), (0.42, 0.30, 0.44), (0.24, 0.62, 0.52)])
    a.poe(tuple(pos), yaw, tomba=tomba)
    for x, y, f, r in ((0.330, 0.42, 4.1, 0.075), (0.655, 0.34, 4.0, 0.085), (0.345, 0.16, 3.7, 0.060), (0.690, 0.56, 4.2, 0.055)):
        lagrima(q.lugar(x, y, f), r)
    # a capivara no canto, com a chave brilhando entre os dois
    k = 0.52
    onde_ = q.lugar(0.870, 0.0, 3.55)
    cp = Matrix.Translation((onde_.x, onde_.y - 0.62, onde_.z)) @ Matrix.Rotation(math.radians(q.encara(onde_, -24)), 4, "Y") @ Matrix.Scale(k, 4)
    capi = poe_modelo("CapivaraJuiza", cp, cheia=True, sem=("Bandeira", "Apito"))
    punho = cp @ Vector((2.16, 3.18, -0.92))
    y = Vector((0.10, 1, 0)).normalized()
    z = (q.f + q.r * 0.25).normalized()
    x = y.cross(z).normalized()
    chave = poe_modelo("ChaveDelegacia", Matrix.Translation(punho + CIMA * 0.02) @ Matrix((x, y, x.cross(y))).transposed().to_4x4() @ Matrix.Scale(0.66, 4), cheia=True)
    # a luz: a lâmpada quente do corredor na frente e o luar azul da cela no contorno
    p = a.ponto("Head")
    novas.luz_do_boneco(q, a, 330, 0, 0, fundo=300, chave_cor=(255, 220, 180))
    for r in (-3.4, 3.4):
        mapa.painel(tuple(p + q.r * r + CIMA * 2.4 + q.f * 3.0), tuple(p), 1500, LUAR, 1.4, so=a.objs)
    mapa.painel((-2.6, 7.6, -10.8), (0.0, 4.6, -5.0), 420, (255, 212, 150), 2.0, menos=a.objs)
    mapa.painel((0, 8.2, 3.5), (0, 3.0, -2.0), 1500, (96, 120, 255), 4.0, menos=a.objs)
    c = cp @ Vector((0, 4.0, 0))
    mapa.painel(tuple(c - q.r * 2.2 + CIMA * 1.6 - q.f * 2.0), tuple(c), 120, (255, 222, 180), 1.0, so=[capi, chave])
    mapa.painel(tuple(c + q.r * 1.8 + CIMA * 1.4 + q.f * 1.4), tuple(c), 260, (255, 170, 90), 0.8, so=[capi, chave])
    mapa.painel(tuple(punho - q.f * 1.4 + CIMA * 0.6 - q.r * 0.6), tuple(punho), 26, (255, 240, 200), 0.6, so=[chave])
    novas.doura(0.35)
    q.aponta(7.0, tuple(p - q.f * 0.55))
    return dict(vinheta=0.26, sat=1.20, contraste=1.20)


# ---------------------------------------------------------------------------------------------------------------------
# a divisa do NADA x TUDO
# ---------------------------------------------------------------------------------------------------------------------

RAIO = [(1016, -20), (930, 210), (1000, 262), (905, 486), (1004, 560), (918, 790), (980, 836), (890, 1100)]  # a linha do raio, de cima para baixo (em 1920 x 1080)


def _mascara(pts, tam, k, macio):
    im = Image.new("L", (tam[0] * 2, tam[1] * 2), 0)
    ImageDraw.Draw(im).polygon([(x * k * 2, y * k * 2) for x, y in pts], fill=255)
    return np.asarray(im.resize(tam, Image.BOX).filter(ImageFilter.GaussianBlur(macio)), np.float32)[..., None] / 255


def nada_tudo(tam=TAM, amostras=96):
    """3. NADA x TUDO: o mesmo rosto dos dois lados do raio, com uma moeda e com a montanha. A pergunta: como ele saiu de um para o outro?"""
    k = tam[0] / TAM[0]
    meia = (int(round(1100 * k)), tam[1])
    lados = []
    for cena in (_nada, _tudo):
        jeito = cena(meia)
        a = revela.render(meia, amostras)[..., :3]
        lados.append(np.asarray(revela.revela(a, None, **jeito), np.float32) / 255)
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


def fotografa(qual, amostras=96, estudo=False):
    nome, cena = CENAS[qual]
    tam, pasta = ((640, 360), ESTUDOS) if estudo else (TAM, PRONTAS)
    amostras = 20 if estudo else amostras
    os.makedirs(pasta, exist_ok=True)
    if cena is None:
        im = nada_tudo(tam, amostras)
    else:
        jeito = cena(tam)
        a = revela.render(tam, amostras)[..., :3]
        if not estudo:
            revela.guarda(a, "anuncio_" + qual)
        im = revela.revela(a, None, **jeito)
    im.save(os.path.join(pasta, nome + ".png"), optimize=True)
    print(qual, "pronta", flush=True)


def folha(hoje=None, estudo=False, sai=None):
    """As artes em 300 x 170, do tamanho em que aparecem no celular, em cor e em cinza; embaixo, as capas de hoje para comparar."""
    pasta = ESTUDOS if estudo else PRONTAS
    linhas = [[os.path.join(pasta, n + ".png") for n, _ in CENAS.values()]]
    if hoje:
        linhas.append([os.path.join(hoje, f) for f in sorted(os.listdir(hoje)) if f.endswith("_pt.png")])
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
