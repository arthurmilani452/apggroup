"""
O elenco das fotos da capa: o ladrão e os policiais com o corpo em blocos do Roblox (o boneco R15 que a pessoa vê jogando: as medidas e as
juntas são as do tools/preview/boneco_r15.json), feitos de pano, lã e couro em vez de plástico: a manga dobra no cotovelo, a calça no
joelho, a touca é de tricô, a máscara é uma faixa com furos e o rosto é desenhado, como o do Roblox.

    a = bloco.ladrao(pose, saco=True)          # os objetos (Ator), com os pés no zero, olhando para o -Z
    a.poe((-4, 0.1, -1), yaw=90)               # no mapa: posição do chão, giro (graus, em volta do Y), escala

pose: {junta: (x, y, z) em graus}, as juntas do R15 (Root, Waist, Neck, RightShoulder, RightElbow, RightWrist, RightHip, RightKnee,
RightAnkle e as Left). x > 0 leva o braço ou a coxa para a frente e o cotovelo dobrado fecha para a frente; o joelho dobra com x < 0.
"""
import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import estudio as e
import malhas
import mapa
import tintas
from tintas import conta, faixa, mistura, no, soma

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "..", "..", "tools", "preview", "boneco_r15.json"), encoding="utf-8") as _f:
    _R15 = json.load(_f)
TAM, JUNTAS = _R15["parts"], _R15["joints"]
ORDEM = ["Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist", "RightHip", "RightKnee", "RightAnkle",
         "LeftHip", "LeftKnee", "LeftAnkle"]
PELE, CREME, MARINHO, CALCA = "F0C088", "F6F0E0", "252A48", "465084"


# ---------------------------------------------------------------------------------------------------------------------
# as juntas
# ---------------------------------------------------------------------------------------------------------------------

def giro(x=0.0, y=0.0, z=0.0):
    """CFrame.Angles em graus."""
    r = [math.radians(k) for k in (x, y, z)]
    return Matrix.Rotation(r[0], 4, "X") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[2], 4, "Z")


def esqueleto(pose):
    """O lugar de cada peça do corpo (o meio do HumanoidRootPart no zero)."""
    m = {"HumanoidRootPart": Matrix.Identity(4)}
    for j in ORDEM:
        pai, filho, c0, c1 = JUNTAS[j]
        a = pose.get(j, (0, 0, 0))
        sobe = Vector(a[3:6]) if len(a) > 3 else Vector((0, 0, 0))
        m[filho] = m[pai] @ Matrix.Translation(Vector(c0) + sobe) @ giro(*a[:3]) @ Matrix.Translation(-Vector(c1))
    return m


# ---------------------------------------------------------------------------------------------------------------------
# as formas
# ---------------------------------------------------------------------------------------------------------------------

def _perfil(a, b, r, n=7):
    """Retângulo 2a x 2b de cantos redondos, em volta (x, z)."""
    r = min(r, a * 0.98, b * 0.98)
    out = []
    for cx, cz, g in ((a - r, b - r, 0), (-(a - r), b - r, 90), (-(a - r), -(b - r), 180), (a - r, -(b - r), 270)):
        for k in range(n + 1):
            t = math.radians(g + 90 * k / n)
            out.append((cx + r * math.cos(t), cz + r * math.sin(t)))
    return np.array(out)


def coluna(a, b, y0, y1, canto=0.2, topo=0.12, fundo=0.12, passo=0.07, quadril=None, forma=None, n=7):
    """Um bloco de pé de y0 a y1, meia largura a, meia fundura b, dividido em anéis (para dobrar). topo e fundo: o raio da quina das pontas; quadril =
    (y, raio): a ponta de cima é um rolo em volta desse eixo X (a coxa gira sem furar); forma(y): multiplica a largura e a fundura."""
    ys = [(y0 + fundo * (1 - math.sin(t)), fundo * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 5)[::-1]][::-1]
    ys = [(y0 + fundo * (1 - math.cos(t)), fundo * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 6)]
    fim = y1 - topo if quadril is None else quadril[0]
    meio = np.linspace(y0 + fundo, fim, max(2, int((fim - y0 - fundo) / passo) + 1))[1:]
    ys += [(y, 0.0) for y in meio]
    aneis = []
    for y, rec in ys:
        aneis.append((y, a - rec, b - rec))
    if quadril is None:
        aneis += [(y1 - topo + topo * math.sin(t), a - topo * (1 - math.cos(t)), b - topo * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 6)[1:]]
    else:
        aneis += [(quadril[0] + quadril[1] * math.sin(t), a - 0.10 * (1 - math.cos(t)), max(0.03, quadril[1] * math.cos(t)))
                  for t in np.linspace(0, math.pi / 2, 10)[1:]]
    vs, m = [], 4 * (n + 1)
    for y, aa, bb in aneis:
        k = forma(y) if forma else (1, 1)
        p = _perfil(max(aa * k[0], 0.01), max(bb * k[1], 0.01), canto, n)
        vs.append(np.column_stack([p[:, 0], np.full(m, y), p[:, 1]]))
    v = np.concatenate(vs)
    t = []
    for i in range(len(aneis) - 1):
        for j in range(m):
            j2 = (j + 1) % m
            p, q, r, s = i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j
            t += [(p, r, q), (p, s, r)]
    base, cima = len(v), len(v) + 1
    v = np.vstack([v, (0, aneis[0][0], 0), (0, aneis[-1][0], 0)])
    for j in range(m):
        j2 = (j + 1) % m
        t += [(base, j, j2), (cima, (len(aneis) - 1) * m + j2, (len(aneis) - 1) * m + j)]
    return v, _para_fora(v, np.array(t))


def _para_fora(v, t):
    a, b, c = (v[t[:, k]] for k in range(3))
    return t[:, ::-1] if np.einsum("ij,ij->", a, np.cross(b, c)) < 0 else t


def revolve(perfil, n=96, ondas=None):
    """Torno em volta do Y: perfil [(raio, y)] de baixo para cima; ondas(ang, i) multiplica o raio (o tricô)."""
    m, vs = len(perfil), []
    for i, (r, y) in enumerate(perfil):
        for k in range(n):
            t = 2 * math.pi * k / n
            q = r * (ondas(t, i / (m - 1)) if ondas else 1)
            vs.append((q * math.sin(t), y, -q * math.cos(t)))
    t = []
    for i in range(m - 1):
        for k in range(n):
            k2 = (k + 1) % n
            p, q, r, s = i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k
            t += [(p, q, r), (p, r, s)]
    v = np.array(vs)
    for i, lado in ((0, 1), (m - 1, -1)):
        if perfil[i][0] > 1e-6:
            v = np.vstack([v, (0, perfil[i][1], 0)])
            t += [(len(v) - 1, i * n + (k + 1) % n, i * n + k)[::lado] for k in range(n)]
    return v, _para_fora(v, np.array(t))


def rolo(pontos, raio, n=16, fechado=False, achata=1.0):
    """Um cordão macio pelos pontos (raio: número ou um por ponto)."""
    p = [Vector(q) for q in pontos]
    r = raio if isinstance(raio, (list, tuple)) else [raio] * len(p)
    m, vs, lado = len(p), [], None
    for i in range(m):
        d = (p[(i + 1) % m] - p[i - 1]) if fechado else (p[min(i + 1, m - 1)] - p[max(i - 1, 0)])
        d.normalize()
        ref = lado if lado is not None else (Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0)))
        u = (ref - d * ref.dot(d)).normalized()
        w = d.cross(u)
        lado = u
        for k in range(n):
            t = 2 * math.pi * k / n
            vs.append(p[i] + u * (r[i] * math.cos(t)) + w * (r[i] * achata * math.sin(t)))
    t = []
    for i in range(m if fechado else m - 1):
        for k in range(n):
            k2, i2 = (k + 1) % n, (i + 1) % m
            t += [(i * n + k, i * n + k2, i2 * n + k2), (i * n + k, i2 * n + k2, i2 * n + k)]
    v = np.array([tuple(q) for q in vs])
    if not fechado:
        for i, pp in ((0, p[0]), (m - 1, p[-1])):
            v = np.vstack([v, tuple(pp)])
            t += [(len(v) - 1, i * n + k, i * n + (k + 1) % n)[::1 if i == 0 else -1] for k in range(n)]
    return v, _para_fora(v, np.array(t))


def dobra(v, juntas):
    """A coluna dobrada nas juntas [(y, meia volta, matriz do giro)], da ponta para o tronco: em volta da junta o giro vai entrando aos poucos, então o
    cotovelo fica redondo e a parte de dentro faz a prega. Devolve os pontos e o quanto cada um está na dobra (0 a 1)."""
    v, prega = v.copy(), np.zeros(len(v))
    repouso = v[:, 1].copy()
    for y, w, m in sorted(juntas, key=lambda q: q[0]):
        q = m.to_quaternion()
        ang = q.angle if q.angle <= math.pi else 2 * math.pi - q.angle
        t = np.clip((y + w - repouso) / (2 * w), 0, 1)
        t = t * t * (3 - 2 * t)
        pv = np.array((0, y, 0))
        for val in np.unique(np.round(t, 5)):
            if val <= 0:
                continue
            idx = np.round(t, 5) == val
            r = np.array(Matrix.Identity(3).to_quaternion().slerp(q, float(val)).to_matrix())
            v[idx] = (v[idx] - pv) @ r.T + pv
        prega = np.maximum(prega, np.exp(-((repouso - y) / (w * 1.25)) ** 2) * min(1.0, ang / 1.2))
    return v, prega


def poe(v, m):
    a = np.array(m)
    return v @ a[:3, :3].T + a[:3, 3]


# ---------------------------------------------------------------------------------------------------------------------
# os panos e a pele
# ---------------------------------------------------------------------------------------------------------------------

def _pano(nome, cor, listra=None, trama=26.0, forca=0.22, aspereza=0.86, brilho=0.25, prega=0.55, canelado=None):
    """Pano no repouso do corpo (o atributo "rep"): a trama, as pregas nas juntas e, se pedir, as listras ("s", o comprimento): (cor, passo, parte, começo)."""
    k = ("pano", nome, cor, listra, trama)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo(nome)
    rep = tintas._atributo(t, "rep").outputs["Vector"]
    base = e.lin(e.hexa(cor))
    b = no(t, "BsdfPrincipled", Roughness=aspereza, Sheen_Weight=brilho, Sheen_Roughness=0.35)
    if listra:
        cor2, passo, parte, ini = listra
        s = tintas._atributo(t, "s").outputs["Fac"]
        f = conta(t, "FRACT", conta(t, "ADD", conta(t, "DIVIDE", conta(t, "SUBTRACT", s, ini), passo), 50.0))
        beira = 0.012
        f = conta(t, "MULTIPLY", faixa(t, f, 0.0, beira), faixa(t, f, parte, parte + beira, 1.0, 0.0))
        cor_ = mistura(t, f, base, e.lin(e.hexa(cor2)))
    else:
        cor_ = base
    mancha = tintas._ruido(t, 1.3, 3, 0.6, rep)
    tom = no(t, "VectorMath", "SCALE", _0=cor_ if listra else base[:3], Scale=conta(t, "ADD", 0.90, conta(t, "MULTIPLY", mancha, 0.20))).outputs[0]
    t.links.new(tom, b.inputs["Base Color"])
    fios = [no(t, "TexWave", Scale=trama, Distortion=0.6, Detail=1.0, Vector=rep) for _ in range(2)]
    fios[1].bands_direction = "Y"
    fios[0].bands_direction = "DIAGONAL"
    alt = soma(t, (fios[0].outputs[1], 0.5), (fios[1].outputs[1], 0.5))
    n = tintas._relevo(t, alt, forca, 0.012)
    # as pregas: rugas compridas atravessadas, só perto da junta
    ruga = tintas._ruido(t, 1.0, 2, 0.5, no(t, "VectorMath", "MULTIPLY", _0=rep, _1=(1.1, 6.5, 1.1)).outputs[0], 0.7)
    dob = tintas._atributo(t, "prega").outputs["Fac"]
    n = tintas._relevo(t, conta(t, "MULTIPLY", ruga, conta(t, "ADD", 0.16, conta(t, "MULTIPLY", dob, prega))), 1.0, 0.16, n)
    t.links.new(n, b.inputs["Normal"])
    tintas._fecha(t, b.outputs[0])
    tintas._TINTAS[k] = m
    return m


def _pele(cor, rosto=None):
    """A pele: lisa e quente, com o rosto desenhado (imagem com transparência, enrolada na frente da cabeça)."""
    k = ("pele", cor, rosto)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo("pele")
    base = e.lin(e.hexa(cor))
    b = no(t, "BsdfPrincipled", Base_Color=base, Roughness=0.46, Subsurface_Weight=0.22, Subsurface_Scale=0.12)
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    if rosto:
        im = t.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(rosto, check_existing=True)
        im.extension = "CLIP"
        t.links.new(no(t, "UVMap").outputs[0], im.inputs[0])
        t.links.new(mistura(t, im.outputs[1], base, im.outputs[0]), b.inputs["Base Color"])
    t.links.new(tintas._relevo(t, tintas._ruido(t, 30.0, 2), 0.03, 0.01), b.inputs["Normal"])
    tintas._fecha(t, b.outputs[0])
    tintas._TINTAS[k] = m
    return m


def _la(cor, nome="la"):
    """Lã de tricô: os gomos vêm da malha; aqui a fibra."""
    k = ("la", cor, nome)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo(nome)
    rep = tintas._atributo(t, "rep").outputs["Vector"]
    b = no(t, "BsdfPrincipled", Roughness=0.95, Sheen_Weight=0.6, Sheen_Roughness=0.5)
    b.inputs["Sheen Tint"].default_value = (0.75, 0.78, 1.0, 1)
    fibra = tintas._ruido(t, 1.0, 4, 0.7, no(t, "VectorMath", "MULTIPLY", _0=rep, _1=(16.0, 5.0, 16.0)).outputs[0])
    t.links.new(no(t, "VectorMath", "SCALE", _0=e.lin(e.hexa(cor))[:3], Scale=soma(t, 0.7, (fibra, 0.6))).outputs[0], b.inputs["Base Color"])
    t.links.new(tintas._relevo(t, fibra, 0.45, 0.03), b.inputs["Normal"])
    tintas._fecha(t, b.outputs[0])
    tintas._TINTAS[k] = m
    return m


def _faixa_mask(furos):
    """A máscara: pano preto fosco com os furos dos olhos (a imagem diz onde)."""
    m, t = tintas._novo("mascara")
    b = no(t, "BsdfPrincipled", Base_Color=e.lin((18, 19, 30)), Roughness=0.7, Sheen_Weight=0.5, Sheen_Roughness=0.4)
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(furos, check_existing=True)
    im.image.colorspace_settings.name = "Non-Color"
    im.extension = "CLIP"
    t.links.new(no(t, "UVMap").outputs[0], im.inputs[0])
    furo = no(t, "RGBToBW", _0=im.outputs[0]).outputs[0]
    rep = tintas._atributo(t, "rep").outputs["Vector"]
    n = tintas._relevo(t, tintas._ruido(t, 1.0, 3, 0.6, no(t, "VectorMath", "MULTIPLY", _0=rep, _1=(3.0, 9.0, 3.0)).outputs[0]), 0.25, 0.05)
    t.links.new(n, b.inputs["Normal"])
    corte = conta(t, "GREATER_THAN", furo, 0.5)
    tintas._fecha(t, no(t, "MixShader", _0=corte, _1=b.outputs[0], _2=no(t, "BsdfTransparent").outputs[0]).outputs[0])
    return m


# ---------------------------------------------------------------------------------------------------------------------
# o rosto: um desenho simples, como o do Roblox. A imagem cobre a frente da cabeça (de -90 a 90 graus) e a altura toda dela
# ---------------------------------------------------------------------------------------------------------------------

RAIO, ALTO = 0.60, 1.20  # a cabeça
PX = 1100  # pixels por stud
LARG_ROSTO = math.pi * RAIO


class Folha:
    """Desenho em studs na frente da cabeça: x para a direita de quem vê, y para cima (0 no meio)."""

    def __init__(self, modo="RGBA", fundo=(0, 0, 0, 0)):
        self.w, self.h = int(LARG_ROSTO * PX), int(ALTO * PX)
        self.im = Image.new(modo, (self.w, self.h), fundo)
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return (self.w / 2 + x * PX, self.h / 2 - y * PX)

    def forma(self, pts, cor, arredonda=0.0):
        """Polígono com as pontas arredondadas (engorda e emagrece)."""
        cam = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(cam).polygon([self.p(*q) for q in pts], fill=255)
        if arredonda:
            r = arredonda * PX
            cam = cam.filter(ImageFilter.GaussianBlur(r)).point(lambda k: 255 if k > 127 else 0)
        cam = cam.filter(ImageFilter.GaussianBlur(1.2))
        self.im.paste(Image.new(self.im.mode, self.im.size, cor), (0, 0), cam)

    def traco(self, pts, larg, cor):
        """Uma linha macia de ponta redonda pelos pontos (larg: número ou um por ponto)."""
        cam = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(cam)
        ls = larg if isinstance(larg, (list, tuple)) else [larg] * len(pts)
        fino, lf = malhas.alisa([(*q, 0) for q in pts], passo=2.0, quina=170, raios=list(ls))
        for (a, b) in zip(zip(fino, lf), zip(fino[1:], lf[1:])):
            for k in range(8):
                t = k / 8
                x, y = (a[0][i] + (b[0][i] - a[0][i]) * t for i in (0, 1))
                r = (a[1] + (b[1] - a[1]) * t) / 2 * PX
                cx, cy = self.p(x, y)
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        self.im.paste(Image.new(self.im.mode, self.im.size, cor), (0, 0), cam.filter(ImageFilter.GaussianBlur(1.2)))

    def grava(self, nome):
        p = os.path.join(mapa.TMP, f"{nome}_{os.getpid()}.png")
        self.im.save(p)
        return p


def _olho_furo(lado, abre=1.0):
    """O furo da máscara: reto em cima, descendo para o nariz (cara de quem aprontou), redondo embaixo."""
    pts = (0.10, 0.155), (0.40, 0.155 + 0.075 * abre), (0.435, 0.12), (0.40, -0.005), (0.29, -0.06), (0.16, -0.045), (0.095, 0.02)
    return [(lado * x, y) for x, y in pts]


def rosto_ladrao(olha=(0.35, 0.0), boca="esperto", nome="rosto_ladrao"):
    """olha: para onde vão os olhos (-1 a 1 em x e y). Devolve (o rosto, os furos da máscara)."""
    f = Folha()
    branco, preto, labio = (250, 249, 245, 255), (16, 17, 28, 255), (96, 40, 34, 255)
    for k in (-1, 1):
        f.forma([(k * 0.02, 0.30), (k * 0.52, 0.30), (k * 0.52, -0.14), (k * 0.02, -0.14)], branco)
        cx, cy = k * 0.262 + olha[0] * 0.075, 0.055 + olha[1] * 0.05
        a, b = 0.075, 0.098
        f.forma([(cx + a * math.cos(t), cy + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)], preto)
    if boca == "esperto":  # o sorriso de lado
        f.traco([(-0.20, -0.275), (-0.08, -0.335), (0.06, -0.335), (0.19, -0.27), (0.275, -0.175)], [0.046, 0.062, 0.068, 0.060, 0.046], labio)
        f.traco([(0.225, -0.150), (0.285, -0.165), (0.325, -0.215)], [0.034, 0.044, 0.034], labio)
    elif boca == "malandro":  # o riso torto, de quem já escapou: mais alto e mais aberto de um lado
        f.forma([(-0.215, -0.235), (-0.09, -0.272), (0.06, -0.268), (0.20, -0.215), (0.300, -0.135), (0.292, -0.235), (0.225, -0.335), (0.115, -0.405),
                 (-0.01, -0.405), (-0.125, -0.335)], (84, 24, 30, 255), 0.018)
        f.forma([(-0.185, -0.246), (-0.09, -0.274), (0.06, -0.270), (0.20, -0.217), (0.284, -0.155), (0.276, -0.225), (0.19, -0.288), (0.06, -0.332),
                 (-0.08, -0.332)], (253, 251, 246, 255), 0.012)
        f.traco([(0.270, -0.105), (0.325, -0.125), (0.352, -0.175)], [0.030, 0.042, 0.030], labio)
        f.traco([(-0.245, -0.262), (-0.222, -0.220), (-0.232, -0.185)], [0.028, 0.036, 0.026], labio)
    elif boca == "riso":  # rindo, com os dentes
        arco = [(-0.27, -0.215), (0.27, -0.195), (0.235, -0.32), (0.12, -0.415), (-0.02, -0.435), (-0.16, -0.395), (-0.245, -0.305)]
        f.forma(arco, (86, 26, 30, 255), 0.018)
        f.forma([(-0.245, -0.222), (0.248, -0.205), (0.225, -0.285), (-0.225, -0.297)], (252, 250, 244, 255), 0.012)
    p = f.grava(nome)
    g = Folha("L", 0)
    for k in (-1, 1):
        g.forma(_olho_furo(k), 255, 0.022)
    return p, g.grava(nome + "_furos")


def rosto_policia(olha=(0.0, 0.0), boca="serio", nome="rosto_policia"):
    f = Folha()
    preto, labio = (20, 20, 30, 255), (92, 42, 36, 255)
    for k in (-1, 1):
        cx, cy = k * 0.225 + olha[0] * 0.05, -0.02 + olha[1] * 0.04
        f.forma([(cx + 0.062 * math.cos(t), cy + 0.105 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)], preto)
        f.traco([(k * 0.105, 0.115), (k * 0.23, 0.160), (k * 0.35, 0.195)], [0.052, 0.060, 0.038], (52, 34, 30, 255))
    if boca == "serio":
        f.traco([(-0.15, -0.30), (-0.05, -0.262), (0.05, -0.262), (0.15, -0.30)], 0.044, labio)
    else:  # gritando "parado!": a boca abre para baixo, com os cantos caídos (com os cantos para cima parece que ele ri)
        f.forma([(-0.085, -0.195), (0.085, -0.195), (0.165, -0.265), (0.200, -0.385), (0.150, -0.415), (0.0, -0.385), (-0.150, -0.415), (-0.200, -0.385),
                 (-0.165, -0.265)], (84, 26, 30, 255), 0.018)
        f.forma([(-0.090, -0.205), (0.090, -0.205), (0.135, -0.250), (-0.135, -0.250)], (250, 248, 242, 255), 0.010)
        f.forma([(-0.085, -0.375), (-0.05, -0.335), (0.05, -0.335), (0.085, -0.375), (0.0, -0.372)], (196, 84, 80, 255), 0.012)
    return f.grava(nome)


# ---------------------------------------------------------------------------------------------------------------------
# o corpo
# ---------------------------------------------------------------------------------------------------------------------

class Ator:
    """Os objetos de um boneco, todos filhos de um ponto no chão."""

    def __init__(self, nome):
        self.nome, self.objs, self.m = nome, [], {}
        self.raiz = bpy.data.objects.new(nome, None)
        self.raiz.empty_display_size = 0.2
        bpy.context.scene.collection.objects.link(self.raiz)

    def malha(self, nome, v, t, material, rep=None, s=None, prega=None, uv=None, quina=50.0):
        """v: já no espaço do boneco (eixos do Roblox); rep: os pontos no repouso; uv: por ponto."""
        me = malhas.monta(nome, {"v": np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), "t": t, "q": np.zeros(len(t), int),
                                 "n": malhas._normais(np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]), t, quina)})
        me.materials.append(material)
        rep = v if rep is None else rep
        me.attributes.new("rep", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rep, np.float32).ravel())
        for at, val in (("s", rep[:, 1] if s is None else s), ("prega", np.zeros(len(v)) if prega is None else prega), ("ilha", np.full(len(v), 0.5))):
            me.attributes.new(at, "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, np.float32))
        if uv is not None:
            me.uv_layers.new().data.foreach_set("uv", np.asarray(uv, np.float32)[t.ravel()].ravel())
        o = bpy.data.objects.new(f"{self.nome} {nome}", me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = self.raiz
        self.objs.append(o)
        return o

    def junta_modelo(self, o, m):
        """Prende um modelo do jogo (mapa.modelo, feito na origem) no lugar m do boneco (matriz nos eixos do Roblox)."""
        o.parent = self.raiz
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = mapa.C @ m @ mapa.CI @ o.matrix_world
        self.objs.append(o)
        return o

    def chao(self):
        """A altura do ponto mais baixo do corpo (o pé que pisa)."""
        return min(min(v.co.z for v in o.data.vertices) for o in self.objs if o.type == "MESH" and "pe" in o.name.split(" ")[-1])

    def poe(self, pos, yaw=0.0, escala=1.0, tomba=(0.0, 0.0), chao=True, corpo=(1, 1, 1)):
        """No mapa: pos é o ponto do chão debaixo dele; yaw 0 olha para o -Z do Roblox; tomba = (x, z) em graus, o corpo inteiro."""
        sobe = -self.chao() if chao else 0.0
        tam = Matrix.Diagonal((*(k * escala for k in corpo), 1))
        m = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw), 4, "Y") @ giro(tomba[0], 0, tomba[1]) @ tam @ Matrix.Translation((0, sobe, 0))
        self.raiz.matrix_world = mapa.C @ m @ mapa.CI
        self.mundo = m
        bpy.context.view_layer.update()
        return self

    def ponto(self, parte, p=(0, 0, 0)):
        """Um ponto da peça `parte` no mapa (coordenadas do Roblox), depois do poe()."""
        return self.mundo @ self.m[parte] @ Vector(p)


def _membro(a, lado, braco, pose, m, mat_, larg, cano, folga=1.0):
    """A manga ou a perna da calça, numa coluna só dobrada na junta do meio."""
    nomes = (lado + "UpperArm", lado + "Elbow", lado + "LowerArm") if braco else (lado + "UpperLeg", lado + "Knee", lado + "LowerLeg")
    c0, c1 = (np.array(JUNTAS[nomes[1]][k]) for k in (2, 3))
    junta = float(c0[1])
    topo = TAM[nomes[0]][1] / 2
    fim = junta - c1[1] - TAM[nomes[2]][1] / 2 - cano  # o cano da manga: até onde vai o pano
    quadril = None if braco else (float(JUNTAS[lado + "Hip"][3][1]), larg[1])
    v, t = coluna(larg[0], larg[1], fim, topo, 0.21, 0.17, 0.045, 0.055, quadril)
    rep = v.copy()
    v, prega = dobra(v, [(junta, 0.30 if braco else 0.32, giro(*pose.get(nomes[1], (0, 0, 0))[:3]))])
    a.malha("manga" if braco else "calca", poe(v, m[nomes[0]]), t, mat_, rep, rep[:, 1] - fim, prega)
    # a barra: um rolinho no fim do pano
    aro = _perfil(larg[0] + 0.012, larg[1] + 0.012, 0.21, 7)
    pv, pt = rolo([(x, fim + 0.05, z) for x, z in aro], 0.05, 10, True)
    pv2, _ = dobra(pv, [(junta, 0.30 if braco else 0.32, giro(*pose.get(nomes[1], (0, 0, 0))[:3]))])
    return poe(pv2, m[nomes[0]]), pt, pv


def corpo(nome, pose, camisa, calca, barra_manga, barra_calca, pele, cinto, sapato, sola, gola=None):
    """O corpo inteiro sem a cabeça. camisa e calca: materiais; o resto: materiais das peças pequenas."""
    a = Ator(nome)
    m = a.m = esqueleto(pose)
    cintura = giro(*pose.get("Waist", (0, 0, 0))[:3])
    # o tronco: a camisa por cima da calça, dobrando na cintura (no espaço do quadril)
    y = JUNTAS["Waist"][2][1]
    lt = m["LowerTorso"]
    v, t = coluna(0.985, 0.515, y - 0.14, y + TAM["UpperTorso"][1], 0.20, 0.16, 0.05, 0.06)
    rep = v.copy()
    v, prega = dobra(v, [(y, 0.34, cintura.inverted())])
    v = poe(v, cintura)
    a.malha("camisa", poe(v, lt), t, camisa, rep, rep[:, 1] - y + 0.14, prega)
    aro = _perfil(0.992, 0.522, 0.20, 7)
    pv, pt = rolo([(x, y - 0.10, z) for x, z in aro], 0.045, 10, True)
    pv2, _ = dobra(pv, [(y, 0.34, cintura.inverted())])
    a.malha("barra", poe(poe(pv2, cintura), lt), pt, barra_manga, pv)
    v, t = coluna(0.965, 0.49, -TAM["LowerTorso"][1] / 2 - 0.05, y - 0.02, 0.18, 0.06, 0.12, 0.06)
    a.malha("quadril", poe(v, lt), t, calca, v)
    if cinto:
        v, t = coluna(1.0, 0.525, y - 0.30, y - 0.14, 0.20, 0.03, 0.03, 0.05)
        a.malha("cinto", poe(v, lt), t, cinto, v)
    if gola:
        v, t = rolo([(0.50 * math.sin(k), 0, 0.44 * math.cos(k)) for k in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.085, 14, True)
        a.malha("gola", poe(v + (0, TAM["UpperTorso"][1] / 2 + 0.005, 0), m["UpperTorso"]), t, gola, v)
    for lado in ("Right", "Left"):
        pv, pt, r = _membro(a, lado, True, pose, m, camisa, (0.495, 0.495), -0.10)
        a.malha("punho", pv, pt, barra_manga, r)
        pv, pt, r = _membro(a, lado, False, pose, m, calca, (0.488, 0.488), -0.07)
        a.malha("bainha", pv, pt, barra_calca, r)
        # a mão: um bloco macio que sai da manga
        v, t = coluna(0.445, 0.455, -0.20, 0.36, 0.19, 0.10, 0.13, 0.08)
        a.malha("mao", poe(v, m[lado + "Hand"]), t, pele, v)
        # o tênis: o corpo, a sola e a biqueira
        pe = m[lado + "Foot"]
        frente = -0.13
        v, t = coluna(0.485, 0.60, -0.10, 0.26, 0.24, 0.16, 0.04, 0.05)
        v = v + (0, 0, frente)
        a.malha("tenis", poe(v, pe), t, sapato, v)
        v, t = coluna(0.520, 0.64, -0.175, -0.02, 0.26, 0.05, 0.05, 0.04)
        a.malha("pe", poe(v + (0, 0, frente), pe), t, sola, v)
        v, t = coluna(0.40, 0.17, -0.04, 0.13, 0.16, 0.08, 0.03, 0.04)
        a.malha("biqueira", poe(v + (0, 0, frente - 0.47), pe), t, sola, v)
    return a


def _uv_rosto(v):
    """A frente da cabeça na imagem: o ângulo em volta (de -90 a 90 graus) e a altura."""
    ang = np.arctan2(v[:, 0], -v[:, 2])
    return np.column_stack([0.5 + ang / math.pi, 0.5 + v[:, 1] / ALTO])


def _cabeca(a, material):
    r, h, q = RAIO, ALTO / 2, 0.21
    volta = np.linspace(0, math.pi / 2, 10)
    per = [(0.02, -h)] + [(r - q + q * math.sin(t), -h + q - q * math.cos(t)) for t in volta]
    per += [(r, y) for y in np.linspace(-h + q, h - q, 14)[1:-1]] + [(r - q + q * math.cos(t), h - q + q * math.sin(t)) for t in volta] + [(0.02, h)]
    v, t = revolve(per, 128)
    # a costura do UV fica atrás: os triângulos que cruzam -180/180 caem fora da imagem
    return a.malha("cabeca", poe(v, a.m["Head"]), t, material, v, uv=_uv_rosto(v))


def _liga(pontos, n):
    """n pontos na linha macia que passa por todos (Catmull-Rom)."""
    p = np.array(pontos, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for q in np.linspace(0, len(p) - 3 - 1e-9, n):
        i, t = int(q), q - int(q)
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def _pelucia():
    """A pele branca do gorro: fio curto e fofo."""
    k = ("pelucia",)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo("pelucia")
    p = no(t, "TexCoord").outputs["Object"]
    b = no(t, "BsdfPrincipled", Base_Color=(0.88, 0.87, 0.90, 1), Roughness=1.0, Sheen_Weight=0.8, Sheen_Roughness=0.6)
    tufo = soma(t, (tintas._ruido(t, 9.0, 4, 0.7, p, 0.8), 1.0), (tintas._ruido(t, 38.0, 3, 0.7, p, 1.2), 0.6))
    t.links.new(tintas._relevo(t, tufo, 0.9, 0.07), b.inputs["Normal"])
    tintas._fecha(t, b.outputs[0])
    tintas._TINTAS[k] = m
    return m


def _gorro_natal(a, cab, cai=1):
    """O gorro de Natal: a barra de pelúcia, o cone de feltro dobrando para o lado e o pompom. cai: 1 = para a direita dele, -1 = para a esquerda."""
    rng = np.random.default_rng(8)
    fases = rng.uniform(0, 6.28, 6)
    torta = cab @ Matrix.Translation((0, 0.30, 0)) @ giro(-8, 0, -5 * cai) @ Matrix.Translation((0, -0.30, 0))
    rb = RAIO + 0.055
    per = [(rb - 0.02 + 0.105 * math.cos(q), 0.39 + 0.145 * math.sin(q)) for q in np.linspace(-math.pi / 2, math.pi * 1.5, 26)]
    v, t = revolve(per, 220, lambda ang, i: 1 + 0.010 * sum(math.sin((7 + 5 * j) * ang + f + 9 * i) for j, f in enumerate(fases)) / 2)
    a.malha("barra do gorro", poe(v, torta), t, _pelucia(), v)
    meio = _liga([(x * cai, y, z) for x, y, z in ((0, 0.36, 0), (0, 0.60, 0.02), (0.03, 0.84, 0.05), (0.13, 1.04, 0.09), (0.32, 1.15, 0.13), (0.54, 1.10, 0.17),
                                                  (0.72, 0.93, 0.19), (0.80, 0.72, 0.19))], 70)
    grosso = np.interp(np.linspace(0, 1, 70), [0, .14, .28, .43, .57, .71, .86, 1], [rb - 0.02, rb - 0.035, 0.52, 0.40, 0.30, 0.225, 0.155, 0.10])
    dobra_ = 1 + 0.030 * np.sin(np.linspace(0, 1, 70) * 34) * np.linspace(0.2, 1, 70)
    v, t = rolo(meio, list(grosso * dobra_), 72)
    a.malha("gorro", poe(v, torta), t, _pano("feltro", "C9242E", trama=44.0, forca=0.20, aspereza=0.95, brilho=0.55), v)
    v, t = revolve([(0.21 * math.sin(q) + 1e-4, -0.21 * math.cos(q)) for q in np.linspace(0, math.pi, 26)], 60)
    v = v * (1 + 0.05 * np.sin(v[:, :1] * 31 + 1) * np.sin(v[:, 1:2] * 29) * np.cos(v[:, 2:] * 33)) + (0.82 * cai, 0.55, 0.19)
    a.malha("pompom", poe(v, torta), t, _pelucia(), v)


ROSTOS = {}  # os rostos que outra foto trouxer (o anuncio.py): {boca: quem desenha, com as mesmas entradas e a mesma resposta do rosto_ladrao}


def ladrao(pose, olha=(0.35, 0.0), boca="esperto", saco=None, nome="Ladrao", pontas=True, gorro="touca", touca=(0.0, -7.0), mascara=(0.235, 0.085)):
    """O ladrão do jogo: camisa listrada, máscara, touca de lã (gorro="natal": o gorro vermelho). saco: a matriz (no espaço do tronco) e a escala do saco;
    None: sem. touca: quanto ela sobe e quanto tomba; mascara: a meia altura da faixa e a altura do meio dela (o olho arregalado pede uma mais larga)."""
    lista = (MARINHO, 0.52, 0.48, -0.11)
    tricot = dict(trama=17.0, forca=0.35, brilho=0.35)
    camisa = _pano("camisa listrada", CREME, lista, **tricot)
    punho = _pano("punho", MARINHO, **tricot)
    calca = _pano("jeans", CALCA, trama=34.0, forca=0.22, brilho=0.12, prega=0.7)
    bainha = _pano("bainha", "5A669E", trama=34.0)
    rosto, furos = ROSTOS.get(boca, rosto_ladrao)(olha, boca, f"rosto_{nome}_{boca}".replace(" ", ""))
    pele = _pele(PELE)
    a = corpo(nome, pose, camisa, calca, punho, bainha, pele, None, tintas.tinta("C8362E", "pano"), tintas.tinta("F4EFE4", "borracha"), punho)
    _cabeca(a, _pele(PELE, rosto))
    cab = a.m["Head"]
    # a máscara: a faixa um tico para fora da cabeça, com os furos dos olhos
    r, w = RAIO + 0.034, mascara[0]
    per = [(r - 0.03, -w), (r, -w + 0.02), (r + 0.004, -w * 0.5), (r + 0.006, 0), (r + 0.004, w * 0.5), (r, w - 0.02), (r - 0.03, w)]
    n = 160
    v, t = revolve(per, n)
    t = t[(t < len(per) * n).all(axis=1)]  # sem as tampas
    v = v[:len(per) * n] + (0, mascara[1], 0)
    a.malha("mascara", poe(v, cab), t, _faixa_mask(furos), v, uv=_uv_rosto(v))
    # o nó atrás e as duas pontas ao vento
    if pontas:
        panop = _pano("ponta da mascara", "12131E", trama=30.0)
        vv, tt = coluna(0.13, 0.09, -0.12, 0.12, 0.07, 0.05, 0.05, 0.05)
        a.malha("no", poe(vv + (0, 0.085, r + 0.05), cab), tt, panop, vv)
        for k, (dx, dy, dz) in enumerate(((0.75, 0.20, 0.55), (0.55, -0.22, 0.75))):
            pts = [(dx * q + 0.05 * math.sin(6 * q + k), 0.085 + dy * q + 0.10 * math.sin(5.5 * q + 1.7 * k), r + 0.06 + dz * q) for q in np.linspace(0, 1, 18)]
            vv, tt = rolo(pts, [0.05 + 0.10 * min(1, 2.5 * q) for q in np.linspace(0, 1, 18)], 14, False, 0.16)
            a.malha("ponta", poe(vv, cab), tt, panop, vv)
    if gorro == "natal":
        _gorro_natal(a, cab)
        return a
    # a touca: a barra dobrada, canelada, e o gorro por cima caindo para trás
    la, lb = _la(MARINHO, "touca"), _la("323964", "barra da touca")
    gomo = 44

    def canela(ang, i):
        return 1 + 0.020 * abs(math.sin(ang * gomo / 2)) ** 0.7

    rb = RAIO + 0.075
    per = [(rb - 0.05, 0.255), (rb + 0.015, 0.27), (rb + 0.05, 0.31), (rb + 0.062, 0.40), (rb + 0.052, 0.50), (rb + 0.015, 0.55), (rb - 0.05, 0.565)]
    per = [tuple(p[:2]) for p in malhas.alisa([(x, y, 0) for x, y in per], passo=6, quina=170)]
    v, t = revolve(per, gomo * 10, canela)
    torta = Matrix.Translation((0, 0.30 + touca[0], 0)) @ giro(touca[1], 0, -3) @ Matrix.Translation((0, -0.30, 0))
    a.malha("barra da touca", poe(v, cab @ torta), t, lb, v, quina=70)

    def canela2(ang, i):
        return 1 + 0.014 * abs(math.sin(ang * gomo / 2)) ** 0.7 * (1 - i)

    h = 0.60
    per = [((rb - 0.005) * math.cos(q) ** 0.62, 0.46 + h * math.sin(q)) for q in np.linspace(0.02, math.pi / 2 - 0.02, 22)]
    per = [(rb - 0.02, 0.44), *per, (0.012, 0.46 + h)]
    v, t = revolve(per, gomo * 10, canela2)
    y = np.clip((v[:, 1] - 0.46) / h, 0, 1)
    v[:, 2] += 0.16 * y ** 2  # cai um pouco para trás
    v[:, 0] += 0.05 * y ** 2
    a.malha("touca", poe(v, cab @ torta), t, la, v, quina=70)
    if saco:
        saco_cheio(a, a.m["UpperTorso"] @ saco[0], saco[1])
    return a


def saco_na_mao(a, lado="Right", k=1.5, cai=(35, 0, 30), sobe=0.0):
    """O saco pendurado no ombro: o gargalo na mão e o fundo caindo para trás. cai: o giro dele (graus) no espaço do boneco."""
    mao = a.m[lado + "Hand"] @ Vector((0, 0.10 + sobe, 0))
    saco_cheio(a, Matrix.Translation(mao) @ giro(*cai) @ Matrix.Translation((0, -0.42 * k, 0)), k)


FUNDURA = 0.82  # o saco da capa é mais cheio que o do jogo (0,64), que vai achatado nas costas


def _saco_malha(semente=5, n=264):
    """O pano do Malote (as mesmas medidas) com o franzido de verdade: as pregas nascem no gargalo e somem na barriga, que fica com os calombos do dinheiro.
    Devolve (pontos, triângulos, o quanto cada ponto está no fundo da prega)."""
    rng = np.random.default_rng(semente)
    perfil = [(0.02, -0.85), (0.42, -0.83), (0.62, -0.70), (0.70, -0.45), (0.68, -0.15), (0.56, 0.12), (0.36, 0.33), (0.20, 0.44), (0.19, 0.50), (0.27, 0.60),
              (0.35, 0.72), (0.31, 0.74), (0.20, 0.62), (0.05, 0.56)]
    perfil = [tuple(p[:2]) for p in malhas.alisa([(x, y, 0) for x, y in perfil], passo=2.0, quina=80)]
    v, t = revolve(perfil, n)
    y = v[:, 1]
    ang = np.arctan2(v[:, 0], -v[:, 2])
    sobe = np.clip((y + 0.62) / 1.02, 0, 1)
    sobe = np.where(y > 0.47, 1.0, sobe ** 1.7)
    ang2 = ang + 0.10 * np.sin(2.3 * y + 1.0) * (1 - sobe)  # a prega não desce reta
    g = np.zeros(len(v))
    for k, peso in ((7, 0.42), (11, 0.34), (17, 0.24)):
        g += peso * (1 - 2 * np.abs(np.sin((k * ang2 + rng.uniform(0, 6.28)) / 2)) ** 0.75)  # crista redonda, fundo vivo
    calombo = np.zeros(len(v))
    for _ in range(9):
        d = rng.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        calombo += np.exp(-(((v / 0.72 - d) ** 2).sum(axis=1)) / 0.16)
    r = 1 - 0.17 * sobe * g * np.where(y > 0.47, 1.15, 1.0) + 0.045 * (calombo - calombo.mean()) * (1 - sobe)
    v[:, 0] *= r
    v[:, 2] *= r * FUNDURA
    v[:, 1] += 0.02 * g * np.where(y > 0.55, 1.6, 0.0)  # a boca franzida ondula
    return v, t, np.clip(g * 0.8 + 0.2, 0, 1) * sobe


def saco_cheio(a, m, k=1.5, corda=True, pano=("BE9159", "8C5B39"), cifrao="23B455"):
    """O saco de dinheiro no lugar m (no espaço do boneco): o pano franzido daqui, a corda, as notas e o cifrão do modelo do jogo. corda=False: a mão
    fecha o gargalo inteiro (as voltas da corda e as notas furariam a mão). pano: a cor da estopa e a do remendo."""
    v, t, prega = _saco_malha()
    a.malha("saco", poe(v * k, m), t, saco_mat(*pano), v, prega=prega, quina=80)
    o = mapa.modelo("Malote", escala=(k, k, k * FUNDURA / (0.9 / 1.4)), cheia=True, sem=("Bag",) if corda else ("Bag", "Rope", "Bill", "BillBand"),
                    cores={"Sign": cifrao, "Bill": "6CD064"})
    a.saco = a.junta_modelo(o, m)
    return o


def saco_mat(pano="BE9159", retalho="8C5B39"):
    """Estopa: a trama grossa, o fundo da prega mais escuro, a barriga encardida e um remendo costurado à mão."""
    k = ("saco", pano, retalho)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo("saco")
    rep = tintas._atributo(t, "rep").outputs["Vector"]
    b = no(t, "BsdfPrincipled", Roughness=0.92, Sheen_Weight=0.25, Sheen_Roughness=0.4)
    eixo = no(t, "SeparateXYZ", _0=rep)
    # o remendo: um quadrado torto na barriga, do lado da frente (-Z)
    c, s = math.cos(math.radians(13)), math.sin(math.radians(13))
    px, py = conta(t, "SUBTRACT", eixo.outputs[0], 0.36), conta(t, "ADD", eixo.outputs[1], 0.56)
    u = conta(t, "DIVIDE", soma(t, (px, c), (py, s)), 0.150)
    w = conta(t, "DIVIDE", soma(t, (py, c), (px, -s)), 0.125)
    au, aw = conta(t, "ABSOLUTE", u), conta(t, "ABSOLUTE", w)
    longe = conta(t, "MAXIMUM", au, aw)
    frente = conta(t, "LESS_THAN", eixo.outputs[2], 0.0)
    remendo = conta(t, "MULTIPLY", faixa(t, longe, 0.97, 1.0, 1.0, 0.0), frente)
    anda = conta(t, "MULTIPLY", conta(t, "FRACT", conta(t, "MULTIPLY", conta(t, "ADD", conta(t, "MINIMUM", au, aw), 3.0), 3.2)), 1.0)
    ponto = conta(t, "MULTIPLY", conta(t, "MULTIPLY", faixa(t, longe, 0.80, 0.83), faixa(t, longe, 0.92, 0.95, 1.0, 0.0)), conta(t, "LESS_THAN", anda, 0.55))
    ponto = conta(t, "MULTIPLY", ponto, frente)
    mancha = tintas._ruido(t, 2.2, 4, 0.6, rep)
    prega = tintas._atributo(t, "prega").outputs["Fac"]
    cor = mistura(t, remendo, e.lin(e.hexa(pano)), e.lin(e.hexa(retalho)))
    cor = mistura(t, ponto, cor, e.lin(e.hexa("EBDDBE")))
    tom = soma(t, 0.80, (mancha, 0.36), (prega, -0.34))
    t.links.new(no(t, "VectorMath", "SCALE", _0=cor, Scale=tom).outputs[0], b.inputs["Base Color"])
    fios = [no(t, "TexWave", Scale=s_, Distortion=1.2, Detail=2.0, Vector=rep) for s_ in (17.0, 17.0)]
    fios[1].bands_direction = "Y"
    trama = soma(t, (fios[0].outputs[1], 0.5), (fios[1].outputs[1], 0.5))
    ruga = tintas._ruido(t, 1.0, 3, 0.6, no(t, "VectorMath", "MULTIPLY", _0=rep, _1=(3.4, 2.0, 3.4)).outputs[0], 0.8)
    n = tintas._relevo(t, soma(t, (ruga, 0.9), (remendo, 0.22), (ponto, 0.12)), 0.6, 0.09)
    t.links.new(tintas._relevo(t, trama, 0.35, 0.012, n), b.inputs["Normal"])
    tintas._fecha(t, b.outputs[0])
    tintas._TINTAS[k] = m
    return m


def policia(pose, pele=PELE, olha=(0, 0), boca="serio", nome="Policia"):
    """O policial do mapa: camisa azul, calça escura, quepe e distintivo dourados. O rosto é simples (sobrancelha e boca)."""
    tec = dict(trama=30.0, forca=0.16, brilho=0.15)
    camisa, punho = _pano("farda", "2F66CC", **tec), _pano("punho da farda", "244FA6", **tec)
    calca, bainha = _pano("calca da farda", "1F2B58", **tec), _pano("bainha da farda", "1A2348", **tec)
    couro = tintas.tinta("16182A", "ferro")
    ouro = tintas.tinta("FFC83D", "metal")
    a = corpo(nome, pose, camisa, calca, punho, bainha, _pele(pele), couro, tintas.tinta("1A1B2A", "ferro"), tintas.tinta("0F1018", "borracha"), punho)
    _cabeca(a, _pele(pele, rosto_policia(olha, boca, f"rosto_{nome}_{boca}".replace(" ", ""))))
    ut, lt = a.m["UpperTorso"], a.m["LowerTorso"]
    y = JUNTAS["Waist"][2][1]
    v, t = coluna(0.20, 0.05, -0.12, 0.12, 0.05, 0.03, 0.03, 0.06)
    a.malha("fivela", poe(v + (0, y - 0.22, -0.55), lt), t, ouro, v)
    # o distintivo: um escudo com relevo
    pts = [(0, 0.23), (0.11, 0.17), (0.20, 0.19), (0.20, 0.02), (0.14, -0.13), (0, -0.23), (-0.14, -0.13), (-0.20, 0.02), (-0.20, 0.19), (-0.11, 0.17)]
    for k, prof, mm in ((1.0, 0.045, ouro), (0.62, 0.07, tintas.tinta("E09A20", "metal"))):
        v, t = _chapinha([(x * k, yy * k) for x, yy in pts], prof)
        a.malha("distintivo", poe(v + (-0.50, 0.34, -0.515), ut), t, mm, v)
    v, t = _chapinha([(-0.20, 0.035), (0.20, 0.035), (0.20, -0.035), (-0.20, -0.035)], 0.03)
    a.malha("plaqueta", poe(v + (0.48, 0.40, -0.515), ut), t, ouro, v)
    # o quepe (Config.GuardLook.Gear) um pouco mais alto e com a aba encostada na faixa: a sombra dela não tapa os olhos
    o = mapa.modelo("Quepe", cheia=True, moves=[{"label": "Aba", "axis": "x", "deg": 6, "pivot": (0, -0.40, -0.3), "offset": (0, 0.085, 0)}])
    a.junta_modelo(o, a.m["Head"] @ Matrix.Translation((0, 0.73, 0.02)) @ giro(-4, 0, 2))
    return a


def _chapinha(pts, prof):
    """Um contorno (x, y) com grossura para o -Z e a beirada chanfrada."""
    c = np.array(pts, float)
    m = len(c)
    meio = c.mean(axis=0)
    aneis = [(c, 0.0), (c, -prof * 0.6), (meio + (c - meio) * 0.88, -prof)]
    v = np.concatenate([np.column_stack([a[:, 0], a[:, 1], np.full(m, z)]) for a, z in aneis] + [[(meio[0], meio[1], -prof)]])
    t = []
    for i in range(2):
        for j in range(m):
            j2 = (j + 1) % m
            t += [(i * m + j, i * m + j2, (i + 1) * m + j2), (i * m + j, (i + 1) * m + j2, (i + 1) * m + j)]
    t += [(3 * m, 2 * m + j, 2 * m + (j + 1) % m) for j in range(m)]
    return v, _para_fora(v, np.array(t))


# ---------------------------------------------------------------------------------------------------------------------
# as notas
# ---------------------------------------------------------------------------------------------------------------------

NOTA = (1.30, 0.62)


def _desenha_nota():
    """Dinheiro do jogo: verde, com o cifrão no meio e nada de dinheiro de verdade."""
    p = os.path.join(mapa.TMP, "nota.png")
    w, h = 1040, 496
    fundo, claro, escuro = (104, 186, 92), (186, 230, 160), (22, 96, 48)
    im = Image.new("RGB", (w, h), fundo)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), fill=escuro)
    d.rectangle((16, 16, w - 17, h - 17), fill=claro)
    d.rounded_rectangle((34, 34, w - 35, h - 35), 40, fill=fundo, outline=escuro, width=8)
    for k in range(9):  # as ondas do papel
        pts = [(x, 60 + k * 47 + 13 * math.sin(x / 62 + k * 0.9)) for x in range(52, w - 50, 8)]
        d.line(pts, fill=(124, 200, 110), width=7)
    d.ellipse((w / 2 - 176, h / 2 - 176, w / 2 + 176, h / 2 + 176), fill=claro, outline=escuro, width=10)
    f = ImageFont.truetype(os.path.join(mapa.ART, "blender", "fontes", "LilitaOne-Regular.ttf"), 320)
    d.text((w / 2, h / 2 + 4), "$", font=f, fill=escuro, anchor="mm")
    f = ImageFont.truetype(os.path.join(mapa.ART, "blender", "fontes", "LilitaOne-Regular.ttf"), 118)
    for x, y in ((112, 104), (w - 112, 104), (112, h - 104), (w - 112, h - 104)):
        d.ellipse((x - 58, y - 58, x + 58, y + 58), fill=claro, outline=escuro, width=6)
        d.text((x, y + 2), "$", font=f, fill=escuro, anchor="mm")
    im.save(p)
    return p


def _papel():
    k = ("nota",)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo("nota")
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(_desenha_nota(), check_existing=True)
    # impressa dos dois lados: por trás a imagem vira, senão o cifrão sai ao contrário
    uv = no(t, "SeparateXYZ", _0=no(t, "UVMap").outputs[0])
    costas = no(t, "NewGeometry").outputs["Backfacing"]
    u = soma(t, uv.outputs[0], (costas, conta(t, "MULTIPLY_ADD", uv.outputs[0], -2.0, 1.0)))
    t.links.new(no(t, "CombineXYZ", X=u, Y=uv.outputs[1]).outputs[0], im.inputs[0])
    b = no(t, "BsdfPrincipled", Base_Color=im.outputs[0], Roughness=0.7)
    luz = no(t, "BsdfTranslucent", Color=im.outputs[0])  # o papel contra o sol acende
    tintas._fecha(t, no(t, "MixShader", _0=0.22, _1=b.outputs[0], _2=luz.outputs[0]).outputs[0])
    tintas._TINTAS[k] = m
    return m


def nota(pos, rot, curva=0.5, onda=0.25, escala=1.0, semente=0):
    """Uma nota no ar (coordenadas do Roblox): enrola no comprido (curva, em radianos de ponta a ponta) e ondula."""
    rng = np.random.default_rng(semente)
    w, h = NOTA[0] * escala, NOTA[1] * escala
    nx, ny = 26, 8
    fase, incl = rng.uniform(0, 6.28), rng.uniform(-0.25, 0.25)
    vs, uv = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, q = i / nx - 0.5, j / ny - 0.5
            s = u + incl * q  # o eixo da curva um pouco torto: papel de verdade
            ang = curva * s
            x = w * (math.sin(ang) / curva if abs(curva) > 1e-3 else s) - w * incl * q
            z = w * ((1 - math.cos(ang)) / curva if abs(curva) > 1e-3 else 0)
            z += onda * h * (0.4 * math.sin(2.2 * math.pi * s + fase) + 0.25 * math.sin(3.0 * q + fase))
            vs.append((x, h * q, z))
            uv.append((i / nx, j / ny))
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    m = Matrix.Translation(Vector(pos)) @ (giro(*rot) if not isinstance(rot, Matrix) else rot)
    return e.objeto("nota", [mapa.C @ (m @ Vector(p)) for p in vs], fs, _papel(), uv=uv)


def notas(lista):
    return [nota(*x) if isinstance(x, tuple) else nota(**x) for x in lista]


# ---------------------------------------------------------------------------------------------------------------------
# poses de partida
# ---------------------------------------------------------------------------------------------------------------------

def pisa(pose):
    """A altura da sola mais baixa nessa pose, sem fazer o boneco (o Ator.chao mede de verdade)."""
    m = esqueleto(pose)
    return min((m[lado + "Foot"] @ Vector((x, -0.175, z))).y for lado in ("Right", "Left") for x in (-0.44, 0.44) for z in (-0.69, 0.43))


def alcanca(pose, lado, alvo, cotovelo=(0, -1, 0.3), palma=(0, 0.06, 0), voltas=420):
    """O ombro e o cotovelo que levam a palma da mão até o alvo (no espaço do boneco); cotovelo: para que lado ele cai. Vai tentando até chegar."""
    alvo, quer = Vector(alvo), Vector(cotovelo).normalized()
    rng = np.random.default_rng(3)
    ombro, dobra_ = lado + "Shoulder", lado + "Elbow"
    s = 1 if lado == "Right" else -1

    def erro(q):
        p = {**pose, ombro: tuple(q[:3]), dobra_: (q[3], 0, 0)}
        m = esqueleto(p)
        mao, cot, topo = m[lado + "Hand"] @ Vector(palma), m[lado + "LowerArm"].translation, m[lado + "UpperArm"].translation
        meio = (mao + topo) / 2
        lado_ = (cot - meio)
        cai = 1 - lado_.normalized().dot(quer) if lado_.length > 1e-3 else 0
        return (mao - alvo).length + 0.05 * cai + 0.0004 * abs(q[1])

    melhor = None
    for q0 in ((40, 0, 12 * s, 60), (90, 0, 40 * s, 100), (130, 0, 20 * s, 80), (10, 0, 30 * s, 100)):
        q, passo = np.array(q0, float), np.array((40.0, 30.0, 30.0, 40.0))
        v = erro(q)
        for k in range(voltas):
            n = q + rng.normal(0, 1, 4) * passo
            n[3] = min(max(n[3], 2), 142)
            e_ = erro(n)
            if e_ < v:
                q, v = n, e_
            elif k % 24 == 23:
                passo *= 0.80
        if melhor is None or v < melhor[1]:
            melhor = (q, v)
    q = melhor[0]
    return {**pose, ombro: tuple(q[:3]), dobra_: (float(q[3]), 0, 0)}


PARADO = {"RightShoulder": (4, 0, 7), "LeftShoulder": (4, 0, -7), "RightElbow": (12, 0, 0), "LeftElbow": (12, 0, 0)}


def corrida(fase, inclina=10.0, forca=1.0):
    """Uma passada da corrida do Roblox (a mesma conta do tools/preview/abertura.py), com o tronco torcendo contra as pernas."""
    s, c = math.sin(fase), math.cos(fase)
    k = forca
    return {"Root": (-inclina, 6 * s * k, 0), "Waist": (-6, 14 * s * k, 0), "Neck": (12, -14 * s * k, 0),
            "RightHip": (18 + 52 * s * k, 0, 0), "RightKnee": (-(24 + 66 * max(0, -s) + 20 * max(0, c)), 0, 0), "RightAnkle": (-14 * max(0, -s), 0, 0),
            "LeftHip": (18 - 52 * s * k, 0, 0), "LeftKnee": (-(24 + 66 * max(0, s) + 20 * max(0, -c)), 0, 0), "LeftAnkle": (-14 * max(0, s), 0, 0),
            "RightShoulder": (-58 * s * k, 0, 10), "RightElbow": (84, 0, 0), "LeftShoulder": (58 * s * k, 0, -10), "LeftElbow": (84, 0, 0)}
