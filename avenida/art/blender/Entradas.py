"""As entradas das zonas (#91; o dono: "muito genérico", "tem um negócio voando"): cada uma tem uma silhueta que se reconhece de longe, sem
ler o nome, e um bicho mascarado aprontando. Frame dos arcos de sempre: chão em y = 0, peça Pivot na origem, a cara para -X (quem lê vem
correndo para +X), os dois pilares em z = ±26 (a colisão é a das Hitboxes do builder/placas.py) e nada sobre a pista abaixo de y = 12.

  ArcoBairro   (zona 1, a boca da avenida): dois postes de luz tortos com fio embolado, o par de tênis pendurado no fio, a pipa enroscada, o
               logo do jogo, a placa de boteco pintada à mão, a tampinha de garrafa com o 1 e o vira-lata caramelo com a linguiça do boteco
  ArcoPraia    (2): duas pranchas fincadas na areia, o nome em boias na corda, o 2 que é um patinho, um chinelo gigante sem par e a gaivota
               com o outro pé no bico
  ArcoDeserto  (3): dois mandacarus, tábuas tortas com o nome em ripa pregada, o 3 que é um cacto de chapéu de couro e o bode bebendo o
               galão de água roubado
  ArcoNeon     (4): duas torres de caixa de som, o 4 aceso num alto-falante, cada letra tirada de um letreiro diferente (o O falha) e o mico
               fugindo com uma lâmpada
  ArcoNobre    (5): colunas de mármore com um cifrão podado no vaso, o nome numa moldura de museu, a medalha com o 5 e a capivara de
               peruca de barão com os talheres de prata
  ArcoObra     (o fim da avenida): o tapume de portas velhas e andaimes, NOVAS ZONAS em letra de placa de obra e o tatu de cone na cabeça

O nome é uma malha por idioma (NomePt e NomeEn, Letras3D.py): a tela de cada pessoa mostra só a do idioma dela. O número da zona é uma peça
do cenário. As partes juntam por cor. As frases pintadas à mão são texto do jogo: o lugar delas está no plaquinhas.json, que o placas.py do
construtor também lê. Coordenadas aqui: (u, v, w) = (direita, cima, para fora) de quem lê.

Rodar: python3 avenida/art/blender/build_all.py Entradas"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bpy  # noqa: E402
import bmesh  # noqa: E402
import Letras3D as L  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

VIEW = (-1.4, 0.35, -0.55)
LETTERS = (("NomePt", "NomeEn", "Tenis", "Chinelao"), 50)  # o nome e o calçado não perdem a quina no alívio mais forte das entradas 1 e 2 (simplify.DISTANCE)
ARCH_TRIS = 12000  # como desenhado, com o nome nos dois idiomas (cada pessoa vê um só); o alívio (lp.lighten) ainda tira uns 2 mil

C = lp.rgb
NAVY = C(24, 30, 62)
CARD = C(236, 206, 156)  # o papelão das plaquinhas
YELLOW, ORANGE = C(255, 212, 56), C(226, 104, 24)
WHITE, RED = C(255, 250, 240), C(226, 62, 58)
BLUE, CREAM = C(44, 120, 214), C(255, 236, 196)
WOOD, WOOD_D = C(206, 148, 88), C(122, 80, 52)
WIRE = C(38, 38, 48)
GLASS = C(116, 214, 196)
GREEN = C(76, 176, 84)
STEEL = C(150, 160, 176)
TEAL, CORAL, SUN = C(28, 190, 184), C(255, 104, 88), C(255, 206, 60)
FUR, EAR, MUZZLE = C(222, 150, 76), C(140, 88, 50), C(250, 224, 178)
INK = C(28, 28, 36)
SAUSAGE = C(190, 62, 44)


# ------------------------------------------------------------------------------------------------- de frente
def P(u, v, w=0.0):
    return (-w, v, u)


def G(giro=0.0, vira=0.0, tomba=0.0):
    """O giro (graus) de uma peça: giro = anti-horário para quem lê; vira = em volta do eixo em pé; tomba = para a frente."""
    return (-giro, vira, tomba)


def bola(m, label, color, u, v, w, ru, rv, rw, giro=0.0, seg=10, rings=6, material=""):
    m.sphere(label, color, 1.0, pos=P(u, v, w), rot=G(giro), scale=(rw, rv, ru), segments=seg, rings=rings, material=material)


def caixa(m, label, color, u, v, w, su, sv, sw, giro=0.0, bevel=0.08, vira=0.0):
    m.box(label, color, (sw, sv, su), pos=P(u, v, w), rot=G(giro, vira), bevel=bevel)


def tubo(m, label, color, pts, r, seg=6, cap=1):
    m.tube(label, color, [P(*p) for p in pts], r, segments=seg, cap_rings=cap)


def fio(m, label, color, a, b, cai, r=0.13, passos=6, seg=3):
    """Um fio (ou corda) de a até b, com a barriga `cai` studs mais baixa."""
    pts = []
    for k in range(passos + 1):
        t = k / passos
        pts.append(P(*(a[i] + (b[i] - a[i]) * t - (4 * cai * t * (1 - t) if i == 1 else 0) for i in range(3))))
    m.sweep(label, color, pts, r, segments=seg)


def chapa(m, label, color, pts, w0, w1, bisel=0.0, pos=(0, 0), giro=0.0, costas=False, material=""):
    """Um contorno (u, v) com grossura, virado para quem lê. costas: fechado atrás também."""
    if L.area(pts) < 0:
        pts = pts[::-1]
    L.junta(m, label, color, L.shape_chapa, L.OLHA_X @ lp.place((pos[0], pos[1], 0), (0, 0, giro)), material, parte=[pts], w0=w0, w1=w1,
            bisel=bisel, costas=costas)


def fita(m, label, color, pts, larg, w, pos=(0, 0), giro=0.0, espelho=1):
    """Um risco de pincel (faixa chata) pela linha de pontos; larg: a largura em cada ponto."""
    larg = larg if isinstance(larg, (list, tuple)) else [larg] * len(pts)
    a, b = [], []
    for i, p in enumerate(pts):
        q, r = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, len(pts) - 1)])
        d = (r - q).normalized()
        n = Vector((-d.y, d.x)) * larg[i] / 2
        a.append(tuple(Vector(p) + n))
        b.append(tuple(Vector(p) - n))
    pts = [(x * espelho, y) for x, y in a + b[::-1]]
    chapa(m, label, color, pts, w, w, pos=pos, giro=giro)


def regua(w, h, canto=0.0, passos=3):
    """Retângulo centrado de cantos redondos."""
    if canto <= 0:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return [tuple(p) for p in lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], canto, steps=passos)]


def bilhete(w, h, r, passos=3):
    """A placa de boteco: retângulo com os quatro cantos mordidos para dentro."""
    out = []
    for cu, cv, a0 in ((w / 2, h / 2, 270), (-w / 2, h / 2, 0), (-w / 2, -h / 2, 90), (w / 2, -h / 2, 180)):
        for k in range(passos + 1):
            a = math.radians(a0 - 90 * k / passos)
            out.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    return out


def prego(m, color, u, v, w, r=0.2, atras=False):
    m.dome("Prego", color, r, 0.12, pos=P(u, v, w), rot=(0, 0, -90 if atras else 90), segments=5, rings=1)


def tabua(m, label, color, u, v, w, comp, alt, fundo, giro=0.0, dentes=((0.0, 0.35, -0.1, 0.5), (0.3, -0.15, 0.4, 0.0)), bisel=0.1, costas=True):
    """Uma tábua de verdade: as duas pontas quebradas (dentes: quanto cada ponto da ponta esquerda e da direita entra ou sai)."""
    h, n = alt / 2, len(dentes[0])
    esq = [(-comp / 2 + d, h - alt * k / (n - 1)) for k, d in enumerate(dentes[0])]
    dir_ = [(comp / 2 + d, -h + alt * k / (n - 1)) for k, d in enumerate(dentes[1])]
    chapa(m, label, color, esq + dir_, w - fundo / 2, w + fundo / 2, bisel, (u, v), giro, costas=costas)


def curva(pts, passos=4):
    """Pontos -> linha macia que passa por eles (Catmull-Rom)."""
    out = []
    ps = [pts[0], *pts, pts[-1]]
    for p0, p1, p2, p3 in zip(ps, ps[1:], ps[2:], ps[3:]):
        for k in range(passos):
            t = k / passos
            out.append(tuple(0.5 * (2 * p1[i] + (p2[i] - p0[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t * t
                                    + (3 * p1[i] - p0[i] - 3 * p2[i] + p3[i]) * t ** 3) for i in range(len(p1))))
    return out + [tuple(pts[-1])]


def inclina(m, rotulo, ponto, giro):
    """Gira de uma vez tudo o que já foi desenhado com o rótulo: a cabeça inteira do bicho olhando para baixo, para quem corre na rua."""
    at = Matrix.Translation(P(*ponto))
    move = at @ lp.place((0, 0, 0), giro) @ at.inverted()
    for chave, grupo in m.groups.items():
        if chave[2:] == (rotulo,):
            bmesh.ops.transform(grupo["bm"], matrix=move, verts=grupo["bm"].verts)


def une(m, *pares):
    """Duas cores que de longe são a mesma viram uma peça só (cada peça é um desenho a mais no celular): (de, para[, o rótulo da que se mexe])."""
    for de, para, *rotulo in pares:
        a, b = m.groups.pop((de, "", *rotulo)), m.groups[(para, "", *rotulo)]
        malha = bpy.data.meshes.new("tmp")
        a["bm"].to_mesh(malha)
        b["bm"].from_mesh(malha)
        b["labels"] |= a["labels"]
        bpy.data.meshes.remove(malha)


# ------------------------------------------------------------------------------------------------- os bichos ladrões
def mascara(m, label, u, v, w, ru, rv, rw, olhos, olha=(0.0, 0.0), sobe=0.26, alt=0.46, gordo=1.0, no=None, iris=None, leve=False):
    """A máscara do ladrão numa cabeça redonda (centro e raios): a faixa preta, os olhos por cima e a pálpebra caída de quem está aprontando.
    olhos: [(du, dw)] a posição de cada olho na faixa, em partes do raio; olha: para onde a pupila vai. no: o lado do nó (-1 ou 1), com as
    duas pontas. leve: menos lados (as entradas 1 e 2 aparecem juntas na mesma vista)."""
    faixa, olho, fino = ((11, 5), (8, 5), (6, 4)) if leve else ((14, 6), (10, 6), (8, 5))
    bola(m, label, INK, u, v + rv * sobe, w, ru * 1.03, rv * alt, rw * 1.06, 0, *faixa)
    for du, dw in olhos:
        e = 0.3 * ru * gordo
        x, y, z = u + du * ru, v + rv * sobe, w + dw * rw
        bola(m, label, iris or WHITE, x, y, z, e, e * 1.05, e * 0.55, 0, *olho)
        bola(m, label, INK, x + olha[0] * e, y + (olha[1] - 0.12) * e, z + e * 0.4, e * 0.52, e * 0.62, e * 0.3, 0, fino[0], 4)
        bola(m, label, INK, x, y + e * 0.95, z + e * 0.02, e * 1.12, e * 0.5, e * 0.66, 14 if du > 0 else -14, *fino)
    if no:
        x, y = u + no * ru * 0.98, v + rv * sobe
        for g, c in ((26, 1.0), (-14, 0.86)):
            a = math.radians(g)
            ponta = [(0.0, -0.1), (0.62 * c, -0.3), (1.1 * c, -0.34), (0.86 * c, 0.0), (1.12 * c, 0.3), (0.6 * c, 0.24), (0.0, 0.12)]
            pts = [(no * ru * (px * math.cos(a) - py * math.sin(a)), ru * (px * math.sin(a) + py * math.cos(a))) for px, py in ponta]
            chapa(m, label, INK, pts, w - 0.09 * ru, w + 0.09 * ru, 0.0, (x, y), 0, costas=True)


def linguicas(m, label, pontos, r):
    """A réstia de linguiça: um gomo gordinho entre cada dois pontos, com o barbante no meio."""
    for a, b in zip(pontos, pontos[1:]):
        k = min(0.46, r * 0.92 / math.dist(a, b))
        tubo(m, label, SAUSAGE, [[x + (y - x) * k for x, y in zip(a, b)], [y - (y - x) * k for x, y in zip(a, b)]], r, 7, 2)
        bola(m, label, CREAM, *b, r * 0.3, r * 0.3, r * 0.3, 0, 5, 3)


def caramelo(m, u0, v0, w0, s):
    """O vira-lata caramelo mascarado, deitado de barriga em cima do letreiro (o topo dele em v0) com a réstia de linguiça do boteco na boca:
    a cabeçona na ponta direita, em cima das patas que pendem para a frente. O rabo (Rabo) e a réstia (Linguica) balançam."""
    def q(u, v, w=0.0):
        return u0 - u * s, v0 + v * s, w0 + w * s

    def b(label, color, u, v, w, ru, rv, rw, giro=0.0, seg=10, rings=6):
        bola(m, label, color, *q(u, v, w), ru * s, rv * s, rw * s, -giro, seg, rings)

    b("Pelo", FUR, 0.55, 1.0, 0.0, 2.3, 1.05, 1.1, 2, 10, 5)  # o corpo
    b("Pelo", FUR, 1.85, 0.98, 0.72, 1.15, 1.08, 0.72, 14, 8, 5)  # a coxa
    tubo(m, "Pelo", FUR, [q(1.3, 0.3, 1.25), q(2.5, 0.28, 1.45)], [0.32 * s, 0.36 * s], 6, 1)  # a pata de trás, esticada
    for u, desce in ((-2.35, -1.0), (-0.95, -0.8)):  # as patas da frente, penduradas para fora
        tubo(m, "Pelo", FUR, [q(u + 0.4, 0.7, 0.5), q(u + 0.08, 0.35, 1.45), q(u, desce + 0.35, 1.65)], [0.4 * s, 0.4 * s, 0.33 * s], 6, 1)
        b("Meia", MUZZLE, u - 0.02, desce, 1.7, 0.46, 0.44, 0.48, 0, 7, 4)
    # a cabeça, grandona, olhando para quem chega
    hu, hv, hw = -1.95, 2.25, 1.3
    b("Pelo", FUR, hu, hv, hw, 1.62, 1.4, 1.2, 0, 12, 7)
    b("Meia", MUZZLE, hu, hv - 0.62, hw + 1.0, 0.95, 0.6, 0.66, 0, 10, 5)
    b("Nariz", INK, hu, hv - 0.26, hw + 1.62, 0.36, 0.26, 0.22, 0, 7, 4)
    # as orelhas caídas, dos dois lados
    for l in (-1, 1):
        b("Orelha", EAR, hu + 1.62 * l, hv + 0.1, hw - 0.05, 0.42, 1.08, 0.56, 20 * l, 7, 5)
    cu, cv, cw = q(hu, hv, hw)
    mascara(m, "Mascara", cu, cv, cw, 1.62 * s, 1.4 * s, 1.2 * s, [(-0.42, 0.86), (0.42, 0.86)], olha=(-0.2, 0.0), sobe=0.24, alt=0.6, gordo=0.92, leve=True)
    # a linguiça: um gomo atravessado na boca, o resto caindo do lado de fora do letreiro
    boca = [q(hu + 0.95, hv - 1.0, hw + 1.32), q(hu - 0.98, hv - 1.02, hw + 1.32)]
    m.spin("Linguica", P(*boca[1]), P(0, 0, 1))
    linguicas(m, "Linguica", [boca[1], q(hu - 2.15, hv - 1.9, hw + 1.0), q(hu - 2.3, hv - 3.35, hw + 0.95), q(hu - 2.05, hv - 4.8, hw + 0.95)], 0.47 * s)
    linguicas(m, "Boca", [boca[1], boca[0], q(hu + 1.35, hv - 2.4, hw + 1.25)], 0.47 * s)
    # o rabo para cima, balançando
    m.spin("Rabo", P(*q(2.75, 1.3, -0.1)), P(0, 0, 1))
    tubo(m, "Rabo", FUR, [q(2.5, 1.15, -0.1), q(3.35, 1.7, -0.1), q(3.75, 2.6, -0.05), q(3.45, 3.5, 0.0)], [0.36 * s, 0.34 * s, 0.29 * s, 0.18 * s], 6, 1)


def chinelo(m, label, sola, tira, u, v, w, s, giro=0.0):
    """Um chinelo de dedo visto de cima: a sola de duas camadas e a tira em V. s: o comprimento."""
    k = s / 6.0
    pe = [(-0.95, -2.7), (-0.3, -3.0), (0.45, -2.95), (1.0, -2.45), (1.12, -1.5), (0.95, -0.4), (1.1, 0.7), (1.4, 1.7), (1.25, 2.6), (0.6, 3.05),
          (-0.3, 3.0), (-1.05, 2.45), (-1.35, 1.5), (-1.2, 0.4), (-1.05, -0.8), (-1.15, -1.9)]
    pe = [(a * k, b * k) for a, b in pe]
    chapa(m, label, WHITE, L.encolhe(pe, -0.1 * k), w - 0.62 * k, w - 0.2 * k, pos=(u, v), giro=giro, costas=True)
    chapa(m, label, sola, pe, w - 0.22 * k, w + 0.05 * k, pos=(u, v), giro=giro)
    c, sn = math.cos(math.radians(giro)), math.sin(math.radians(giro))

    def at(a, b, h):
        return u + (a * c - b * sn) * k, v + (a * sn + b * c) * k, w + h * k

    tubo(m, label, tira, [at(-1.12, -0.5, 0.0), at(-0.86, 0.7, 0.62), at(-0.15, 1.7, 0.22), at(-0.12, 1.8, -0.1)], [0.2 * k, 0.26 * k, 0.24 * k, 0.16 * k], 5, 1)
    tubo(m, label, tira, [at(1.02, -0.5, 0.0), at(0.84, 0.7, 0.62), at(0.0, 1.7, 0.22)], [0.2 * k, 0.26 * k, 0.24 * k], 5, 1)


with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "plaquinhas.json"), encoding="utf-8") as _f:
    PLAQUINHAS = json.load(_f)


def plaquinha(m, cor=None):
    """A plaquinha escrita à mão do arco (papelão com as pontas tortas), no lugar de plaquinhas.json: o texto é o SurfaceGui da peça
    Plaquinha do builder, dos dois lados."""
    d = PLAQUINHAS[m.name]["plaquinha"]
    u, v, w, h, l, giro = d["u"], d["v"], d["w"], d["alt"] / 2, d["larg"] / 2, d["giro"]
    pts = [(-l, -h + 0.12), (l * 0.2, -h - 0.08), (l + 0.08, -h), (l - 0.05, h * 0.3), (l, h), (-l * 0.1, h + 0.07), (-l - 0.06, h - 0.1)]
    chapa(m, "Plaquinha", cor or CARD, pts, w - 0.16, w, 0.0, (u, v), giro, costas=True)
    a = math.radians(giro)
    for k in (-1, 1):
        prego(m, STEEL, u + k * (l - 0.35) * math.cos(a) - (h - 0.35) * math.sin(a), v + k * (l - 0.35) * math.sin(a) + (h - 0.35) * math.cos(a), w, 0.16)


# ------------------------------------------------------------------------------------------------- 1. Bairro
def tenis(m, label, u, v, w, giro, olha, s=1.0, cor=RED):
    """Um tênis de cano alto do ladrão, de lado para quem lê: o bico para a direita (olha = 1) ou para a esquerda (-1). (u, v) é a boca do
    cano, onde o cadarço prende; giro: quanto o bico cai (graus)."""
    k = math.radians(giro)

    def q(a, b, c=0.0):  # a: para o bico, b: para cima; a boca do cano na origem
        x, y = a * math.cos(k) + b * math.sin(k), -a * math.sin(k) + b * math.cos(k)
        return P(u + x * s * olha, v + y * s, w + c * s)

    def lamina(color, pts, w0, w1, bisel):
        cont = [((a * math.cos(k) + b * math.sin(k)) * s * olha, (-a * math.sin(k) + b * math.cos(k)) * s) for a, b in pts]
        chapa(m, label, color, cont, w + w0 * s, w + w1 * s, bisel * s, pos=(u, v), costas=True)

    # o cabedal: cano e peito do pé numa peça só, gordinha
    m.tube(label, cor, [q(0.0, -0.25), q(0.05, -1.35), q(0.75, -2.2), q(1.95, -2.55)], [0.72 * s, 0.76 * s, 0.86 * s, 0.6 * s], segments=8, cap_rings=1)
    lamina(WHITE, [(-0.92, -3.18), (2.55, -3.18), (2.85, -2.95), (2.8, -2.62), (-0.95, -2.62), (-1.02, -2.9)], -0.86, 0.86, 0)  # a sola
    m.sphere(label, WHITE, 0.8 * s, pos=q(2.05, -2.62), rot=(giro * olha, 0, 0), scale=(0.98, 0.72, 0.88), segments=8, rings=5)  # o bico
    lamina(WHITE, [(-0.1, -1.0), (0.12, -1.12), (0.72, -2.4), (0.36, -2.4)], 0.62, 0.9, 0)  # a faixa do lado
    m.cylinder(label, NAVY, 0.1 * s, 0.56 * s, pos=q(0.0, 0.46), rot=(giro * olha, 0, 0), segments=7)
    for i in range(2):  # o cadarço
        a, b = 0.68 + 0.36 * i, -0.95 - 0.58 * i
        m.box(label, WHITE, (0.9 * s, 0.16 * s, 0.2 * s), pos=q(a + 0.1, b), rot=(giro * olha + 40 * olha, 0, 0))


def pipa(m, label, u, v, w, s, giro):
    """A pipa com a máscara do ladrão, enroscada no fio, e a rabiola."""
    q = [(0, 1.7), (1.35, 0.35), (0, -1.9), (-1.35, 0.35)]
    chapa(m, label, YELLOW, [(a * s, b * s) for a, b in q], w - 0.06, w + 0.06, pos=(u, v), giro=giro, costas=True)
    faixa = [(-1.1, 0.72), (1.1, 0.72), (1.35, 0.35), (0.98, -0.28), (0.0, -0.05), (-0.98, -0.28), (-1.35, 0.35)]
    chapa(m, label, INK, [(a * s, b * s) for a, b in faixa], w + 0.09, w + 0.09, pos=(u, v), giro=giro)
    for k in (-1, 1):
        olho = [(k * 0.5 + 0.3 * math.cos(math.radians(a)), 0.3 + 0.24 * math.sin(math.radians(a))) for a in range(0, 360, 45)]
        chapa(m, label, WHITE, [(a * s, b * s) for a, b in olho], w + 0.12, w + 0.12, pos=(u, v), giro=giro)
    c, sn = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    a = (u + 1.9 * s * sn, v - 1.9 * s * c, w)
    rab = [a, (a[0] + 0.7, a[1] - 1.3, w), (a[0] - 0.1, a[1] - 2.7, w + 0.1), (a[0] + 0.8, a[1] - 4.1, w), (a[0] + 0.3, a[1] - 5.4, w)]
    m.sweep(label, WIRE, [P(*p) for p in rab], 0.06, segments=3)
    for k, cor in enumerate((RED, WHITE, BLUE, RED)):
        p, r = rab[k], rab[k + 1]
        for t in (0.35, 0.85):
            x, y = p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t
            chapa(m, label, cor, [(-0.62, 0.18), (0.62, -0.14), (0.62, 0.14), (-0.62, -0.16)][::1], w + 0.05, w + 0.12, pos=(x, y), giro=20 * (-1) ** k,
                  costas=True) if t < 0.5 else None


def tampinha(m, u, v, w, r, giro, cor, dentes=16):
    """A tampinha de garrafa: a borda de dentes e o disco de cima. Devolve a altura (w) da cara."""
    def forma(bm):
        def anel(raio, alt, ondas):
            n = dentes * 2
            return [bm.verts.new(((raio * (1 - ondas * (k % 2))) * math.cos(2 * math.pi * k / n), (raio * (1 - ondas * (k % 2))) * math.sin(2 * math.pi * k / n), alt)) for k in range(n)]
        aneis = [anel(r, 0.0, 0.09), anel(r * 0.9, 0.62, 0.05), anel(r * 0.8, 0.82, 0.0)]
        for a, b in zip(aneis, aneis[1:]):
            for k in range(len(a)):
                k2 = (k + 1) % len(a)
                bm.faces.new((a[k], a[k2], b[k2], b[k]))
        bm.faces.new(aneis[-1])

    L.junta(m, "Tampinha", cor, forma, L.OLHA_X @ lp.place((u, v, w), (0, 0, giro)))
    return w + 0.82


def poste(m, lado, bracos, cores):
    """Um poste de madeira torto (lado -1 ou 1): o pé dentro de dois pneus pintados com espada-de-são-jorge, as cruzetas e os isoladores.
    Devolve os pontos onde os fios amarram, por cruzeta."""
    x = 26 * lado
    linha = [(x, 1.1, 0.0), (x + 0.35, 12, 0.1), (x - 0.35, 24, -0.1), (x + 0.3 * lado, 35.6, 0.0)]
    m.tube("Poste", WOOD_D, [P(*p) for p in linha], [1.12, 1.0, 0.88, 0.74], segments=8, cap_rings=1)
    for k, cor in enumerate(cores):
        m.torus("Pneu", cor, 1.62, 0.64, pos=P(x, 0.6 + 1.12 * k, 0), rot=(4 * (-1) ** k, 0, 3 * k), segments=10, tube_segments=3)
    m.cylinder("Terra", WOOD_D, 0.3, 1.5, pos=P(x, 1.75, 0), segments=7)
    for k in range(4):  # espada-de-são-jorge
        a = math.radians(90 * k + 35)
        alt = 2.4 + 0.7 * ((k * 5) % 3)
        cu, cw = x + 1.42 * math.cos(a), 1.42 * math.sin(a)
        m.prism("Folha", GREEN, [(-0.3, 0), (0.3, 0), (0.24, alt * 0.6), (0.0, alt), (-0.24, alt * 0.6)], 0.14,
                pos=P(cu, 1.85, cw), rot=G(8 * math.cos(a) * -1, 90 * k, 0), plane="ZY")
    nos = []
    for v, comp, giro, isol in bracos:
        c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
        caixa(m, "Cruzeta", WOOD, x, v, 0.95, comp, 0.72, 0.6, giro, 0)
        prego(m, STEEL, x, v, 1.25, 0.26)
        pontos = []
        for t in isol:
            u1, v1 = x + t * comp / 2 * c - 0.36 * s, v + t * comp / 2 * s + 0.36 * c
            m.lathe("Isolador", GLASS, [(0.46, 0.0), (0.36, 0.6), (0.0, 0.8)], pos=P(u1, v1, 0.95), rot=G(giro), segments=4)
            pontos.append((u1, v1 + 0.62, 0.95))
        nos.append(pontos)
    return nos


def rolo(m, u, v, w, r):
    """O fio sobrando, enrolado e pendurado no poste: a marca registrada da rua."""
    for k, (rr, du, dv, giro, dw) in enumerate(((1.0, 0, 0, 0, 0.0), (1.12, -0.12, -0.3, -18, -0.12))):
        pts = []
        for i in range(7):
            a = 2 * math.pi * i / 7
            x, y = r * rr * math.cos(a), r * rr * 1.18 * math.sin(a)
            g = math.radians(giro)
            pts.append(P(u + du * r + x * math.cos(g) - y * math.sin(g), v + dv * r + x * math.sin(g) + y * math.cos(g), w + dw + 0.18 * math.sin(3 * a + k)))
        m.loop("Fio", WIRE, pts, 0.15, normal=(1, 0, 0), segments=3)


def arco_bairro():
    m = lp.Model("ArcoBairro", limit=ARCH_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.crisp = LETTERS
    m.separate("NomePt")
    m.separate("NomeEn")
    # os postes, tortos, e os fios
    esq = poste(m, -1, [(33.4, 9.6, 4, (-0.9, 0.9)), (30.4, 6.6, -5, (-0.88, 0.88))], (YELLOW, BLUE))
    dir_ = poste(m, 1, [(33.0, 9.2, -3, (-0.9, 0.9)), (30.0, 6.4, 5, (-0.88, 0.88))], (RED, WHITE))
    fio(m, "Fio", WIRE, esq[0][0], dir_[0][0], 1.5, r=0.15)
    fio(m, "Fio", WIRE, esq[0][1], dir_[0][1], 2.2, r=0.15)
    fio(m, "Fio", WIRE, (*esq[1][1][:2], 0.1), (*dir_[1][0][:2], 0.1), 1.7, r=0.17)
    rolo(m, -25.9, 26.9, 1.2, 1.75)
    fio(m, "Fio", WIRE, (-25.2, 28.8, 1.2), esq[1][0], -0.6, passos=4)
    # as tábuas pregadas de poste a poste, com as pontas quebradas: a de cima é a cama do cachorro
    tabua(m, "Tabua", WOOD, 0.4, 24.8, 0.15, 55.0, 1.1, 1.5, 0.4, ((0.0, 0.5, 0.1), (0.4, -0.3, 0.2)))
    tabua(m, "Tabua", WOOD, -0.6, 20.9, 0.95, 55.6, 1.9, 0.4, -0.7, ((0.5, 0.0, 0.7, 0.2), (0.0, 0.6, -0.2, 0.3)))
    tabua(m, "Tabua", WOOD, 0.5, 18.95, 0.7, 53.8, 1.6, 0.4, 0.5, ((0.0, 0.6, 0.1, 0.4), (0.5, 0.0, 0.6, 0.1)))
    for u in (-25.8, 25.8):
        prego(m, STEEL, u, 20.9 - 0.012 * u, 1.15, 0.32)
        prego(m, STEEL, u, 18.95 + 0.009 * u, 0.9, 0.32)

    # o logo recortado em chapa, como nas capas: a primeira linha amarela, a segunda branca, a grossura escorrendo para baixo
    def pulo(i):
        return (0.16 * (-1) ** i, 1.6 * (-1) ** i)

    linhas = {"Pt": (("ROUBE A", 6.3, (-5.4, 28.95), 24.0, 1.0), ("AVENIDA", 6.3, (0.4, 21.95), 33, 1.3)),
              "En": (("ROB THE", 6.3, (-5.4, 28.95), 24.0, 1.0), ("AVENUE", 6.3, (0.4, 21.95), 33, 1.4))}
    for lingua, (um, dois) in linhas.items():
        r = "Nome" + lingua
        a = L.escreve(um[0], "Bangers-Regular", um[1], pos=um[2], largura=um[3], estica=um[4], tol=0.03, pulo=pulo, espaco=1.04)
        b = L.escreve(dois[0], "Bangers-Regular", dois[1], pos=dois[2], largura=dois[3], estica=dois[4], tol=0.035, pulo=pulo, espaco=1.04)
        L.contorno(m, r, a + b, 0.85, NAVY, 1.1, 2.0, fura=False, costas=True, tol=0.16)
        L.corpo(m, r, a, YELLOW, 2.0, 0.95, bisel=0.24, lado=ORANGE, escorre=(0.0, -0.5))
        L.corpo(m, r, b, WHITE, 2.0, 0.95, bisel=0.2, lado=RED, escorre=(0.0, -0.45))
    # as costas do logo: as escoras de madeira e os remendos de quem conserta a placa com o que tem em casa
    for u, giro, base, comp in ((-11.5, 3, 25.0, 13.5), (-3.2, -2, 25.4, 14.2), (6.0, 2, 25.0, 13.4), (13.6, -4, 21.6, 7.4)):
        tabua(m, "Escora", WOOD_D, u, base, 0.86, comp, 1.05, 0.34, 90 + giro, bisel=0)
    tabua(m, "Escora", WOOD_D, -7.6, 28.6, 0.66, 9.6, 0.9, 0.3, 38, bisel=0)
    for u, v, larg, alt, giro, cor in ((-1.7, 28.9, 4.6, 3.0, -9, TEAL), (9.6, 23.2, 4.6, 2.5, 7, CORAL), (-8.6, 22.9, 4.2, 2.4, -6, SUN)):
        chapa(m, "Remendo", cor, bilhete(larg, alt, 0.28, 1), 0.94, 1.12, 0.0, (u, v), giro, costas=True)
    # a placa de boteco, pintada à mão, pendurada nas tábuas
    bu, bv, bw, bh = 2.2, 14.95, 24.6, 5.0
    for u in (-6.5, 11.5):
        fio(m, "Corda", CREAM, (u, 18.3, 1.0), (u + 0.1, bv + bh / 2 - 0.1, 1.0), 0, r=0.16, passos=1, seg=5)
    chapa(m, "Boteco", RED, bilhete(bw, bh, 1.0), 0.6, 1.2, 0.14, (bu, bv), -0.8, costas=True)
    chapa(m, "Boteco", CREAM, bilhete(bw - 0.8, bh - 0.8, 1.0), 1.1, 1.5, 0.0, (bu, bv), -0.8)
    for cima in (-1, 1):  # os arabescos do letrista, na ponta direita
        volta = curva([(8.0, 1.62), (9.5, 1.6), (10.75, 1.1), (10.95, 0.42), (10.3, 0.26), (10.15, 0.72)], 2)
        n = len(volta)
        fita(m, "Pincel", BLUE, [(a, b * cima) for a, b in volta], [0.1 + 0.28 * math.sin(math.pi * k / (n - 1)) for k in range(n)], 1.52, (bu, bv), -0.8)
    for lingua, texto in (("Pt", "BAIRRO"), ("En", "SUBURB")):
        L.nome(m, "Nome" + lingua, texto, "Shrikhand-Regular", 3.4, pos=(bu - 0.35, bv - 0.02, 1.51), cor=RED, largura=16.2, fundo=0.34, bisel=0,
               sombra=(BLUE, 0.36, -0.36), giro=-0.8, tol=0.05)
    # o 1 é uma tampinha de garrafa
    w = tampinha(m, bu - 11.9, bv + 0.1, 1.2, 3.1, 10, RED)
    un = L.escreve("1", "Shrikhand-Regular", 3.3, tol=0.02)
    L.corpo(m, "Um", un, WHITE, 0.0, 0.3, 0.1, lugar=L.OLHA_X @ lp.place((bu - 11.95, bv + 0.1, w), (0, 0, 8)))
    # o par de tênis no fio, a pipa enroscada e o caramelo
    nu, nv, nw = -21.3, 29.55, 1.0
    m.spin("Tenis", P(nu, nv, nw), P(0, 0, 1))
    tubo(m, "Tenis", WHITE, [(nu, nv + 0.1, nw), (nu - 1.0, nv - 1.9, nw + 0.15)], 0.1, 4)
    tubo(m, "Tenis", WHITE, [(nu, nv + 0.1, nw), (nu + 0.75, nv - 3.6, nw + 0.6)], 0.1, 4)
    tenis(m, "Tenis", nu - 1.0, nv - 2.2, nw + 0.2, 28, -1, 1.12)
    tenis(m, "Tenis", nu + 0.8, nv - 3.9, nw + 0.8, 38, 1, 1.12)
    pipa(m, "Pipa", 29.4, 30.0, 1.3, 1.65, 20)
    plaquinha(m)
    caramelo(m, 14.1, 25.35, 0.85, 1.5)
    une(m, ("1C1C24", "262630"), ("FFCE3C", "FFD438"), ("FAE0B2", "FFECC4"), ("8C5832", "7A5034"), ("CE9458", "DE964C"))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- 2. Praia
SAND = C(250, 222, 160)
ROPE = C(232, 202, 142)
GRAY = C(150, 164, 186)


def prancha(m, lado, alt, larg, giro, cor, faixa, mordida=False):
    """Uma prancha fincada na areia, no lugar do pilar: o bico para cima, a longarina, a faixa pintada e, numa delas, a mordida."""
    x = 26 * lado
    perfil = [(0.30, 0.0), (0.44, 0.1), (0.5, 0.25), (0.5, 0.45), (0.46, 0.64), (0.38, 0.79), (0.25, 0.91), (0.1, 0.98)]
    dir_ = [(a * larg, b * alt) for a, b in perfil]
    esq = [(-a * larg, b * alt) for a, b in perfil][::-1]
    if mordida:  # a mordida na borda de fora, com a marca dos dentes
        meio, r = (0.5 * larg * lado, 0.645 * alt), 0.4 * larg
        dent = []
        for k in range(4):
            for j, funda in enumerate((0.88, 1.06, 1.06)):
                g = math.radians(-78 + 156 * (k + j / 3) / 4)
                dent.append((meio[0] - lado * r * funda * math.cos(g), meio[1] + r * funda * math.sin(g)))
        dent.append((meio[0] - lado * r * 0.88 * math.cos(math.radians(78)), meio[1] + r * 0.88 * math.sin(math.radians(78))))
        lado_m = [p for p in (dir_ if lado > 0 else esq) if abs(p[1] - meio[1]) > r * 0.95]
        junto = sorted([p for p in lado_m if p[1] < meio[1]] , key=lambda p: p[1]) + dent + sorted([p for p in lado_m if p[1] > meio[1]], key=lambda p: p[1])
        if lado > 0:
            dir_ = junto
        else:
            esq = junto[::-1]
    pts = dir_ + [(0.0, alt)] + esq
    base = L.OLHA_X @ lp.place((x, -0.6, 0), (0, 0, giro))
    L.junta(m, "Prancha", cor, L.shape_chapa, base, parte=[pts], w0=-0.42, w1=0.42, bisel=0.24, costas=True)
    # a pintura: duas ondas atravessadas e a longarina
    def cruza(b):  # meia largura da prancha na altura b (0 a 1)
        for (a0, b0), (a1, b1) in zip(perfil, perfil[1:]):
            if b0 <= b <= b1:
                return (a0 + (a1 - a0) * (b - b0) / (b1 - b0)) * larg - 0.26
        return 0.1 * larg
    for w, inv in ((0.44, 1),):  # só na frente: as costas lisas levam a frase
        for b0, b1, c in ((0.3, 0.42, faixa), (0.445, 0.475, faixa)):
            cima, baixo = [], []
            for k in range(9):
                t = -1 + 2 * k / 8
                onda = 0.022 * math.sin(3.2 * t + 0.6)
                baixo.append((t * cruza(b0), (b0 + onda) * alt))
                cima.append((t * cruza(b1), (b1 + onda) * alt))
            pts2 = baixo + cima[::-1]
            L.junta(m, "Prancha", c, L.shape_chapa, base @ (Matrix.Identity(4) if inv > 0 else Matrix.Rotation(math.pi, 4, "Y")), parte=[pts2 if L.area(pts2) > 0 else pts2[::-1]],
                    w0=abs(w), w1=abs(w))
        fino = [(-0.1, 0.06 * alt), (0.1, 0.06 * alt), (0.1, 0.95 * alt), (-0.1, 0.95 * alt)]
        L.junta(m, "Prancha", NAVY, L.shape_chapa, base @ (Matrix.Identity(4) if inv > 0 else Matrix.Rotation(math.pi, 4, "Y")), parte=[fino], w0=0.43, w1=0.43)
    # a flor de hibisco
    if not mordida:
        for w, vira in ((0.45, 0.0),):
            lugar = base @ Matrix.Rotation(vira, 4, "Y")
            for k in range(5):
                a = math.radians(72 * k + 90)
                c, sn = math.cos(a), math.sin(a)
                petala = [(0.25, 0.0), (0.95, -0.62), (1.6, -0.45), (1.75, 0.0), (1.6, 0.45), (0.95, 0.62)]
                L.junta(m, "Prancha", WHITE, L.shape_chapa, lugar, parte=[[(x * c - y * sn, 0.63 * alt + x * sn + y * c) for x, y in petala]], w0=w, w1=w)
            miolo = [(0.42 * math.cos(math.radians(60 * k)), 0.63 * alt + 0.42 * math.sin(math.radians(60 * k))) for k in range(6)]
            L.junta(m, "Prancha", SUN, L.shape_chapa, lugar, parte=[miolo], w0=w + 0.03, w1=w + 0.03)
    # o monte de areia
    m.lathe("Areia", SAND, [(3.1, 0.0), (2.75, 0.55), (1.7, 1.35), (0.0, 1.8)], pos=P(x, 0, 0), scale=(0.84, 1.0, 1.0), segments=8)


def patinho(m, u, v, w, s):
    """O 2 é um patinho (o da lagoa, do bingo): a cabeça e o pescoço fazem a curva do 2, o corpo de boia faz o pé."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    linha = curva([(-1.55, 1.55), (-0.95, 2.55), (0.35, 2.72), (1.25, 1.85), (0.95, 0.75), (-0.2, -0.35), (-1.25, -1.45)], 2)
    n = len(linha)
    tubo(m, "Pato", SUN, [q(a, b) for a, b in linha], [(0.62 + 0.16 * abs(2 * k / (n - 1) - 1)) * s for k in range(n)], 7, 1)
    tubo(m, "Pato", SUN, [q(-1.35, -1.8), q(0.2, -2.0), q(1.75, -1.75), q(2.45, -1.0)], [0.92 * s, 1.0 * s, 0.86 * s, 0.4 * s], 8, 1)
    bola(m, "Pato", SUN, *q(-1.45, 1.6, 0.0), 1.05 * s, 0.98 * s, 1.0 * s, 0, 10, 6)
    # o bico e os olhos
    bola(m, "Bico", C(255, 132, 40), *q(-2.45, 1.3, 0.1), 0.72 * s, 0.3 * s, 0.62 * s, -8, 7, 4)
    bola(m, "Olho", WHITE, *q(-1.72, 1.95, 0.82), 0.36 * s, 0.4 * s, 0.24 * s, 0, 7, 4)
    bola(m, "Pupila", INK, *q(-1.82, 1.93, 1.02), 0.2 * s, 0.25 * s, 0.12 * s, 0, 7, 4)
    # as listras da boia, no pé do 2
    for a, r in ((-0.62, 1.02), (0.95, 0.99)):
        m.torus("Boia", CORAL, 0.9 * r * s, 0.17 * s, pos=P(*q(a, -1.93)), rot=(90, 0, 0), scale=(1.0, 1.6, 1.0), segments=9, tube_segments=3)


def gaivota(m, u, v, w, s):
    """A gaivota mascarada com o outro pé do chinelo no bico; a cabeça (Cabeca, com o chinelo) balança enquanto ela decide se devolve."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    for a in (-0.35, 0.35):  # os pés de pato, em cima da corda
        tubo(m, "Pata", C(255, 132, 40), [q(a, 0.0, 0.0), q(a, 0.9, 0.0)], 0.1 * s, 5)
        bola(m, "Pata", C(255, 132, 40), *q(a - 0.12, 0.0, 0.05), 0.34 * s, 0.09 * s, 0.26 * s, 0, 6, 3)
    bola(m, "Gaivota", WHITE, *q(0.35, 1.75, 0.0), 1.65 * s, 0.98 * s, 0.95 * s, -10, 10, 6)
    bola(m, "Asa", GRAY, *q(0.95, 1.95, 0.72), 1.5 * s, 0.62 * s, 0.34 * s, -14, 8, 4)
    bola(m, "Asa", GRAY, *q(0.95, 1.95, -0.72), 1.5 * s, 0.62 * s, 0.34 * s, -14, 8, 4)
    bola(m, "Rabinho", INK, *q(2.25, 1.55, 0.0), 0.75 * s, 0.2 * s, 0.42 * s, -14, 7, 3)
    m.spin("Cabeca", P(*q(-0.75, 2.4, 0.0)), P(0, 0, 1))
    tubo(m, "Cabeca", WHITE, [q(-0.7, 2.2, 0.0), q(-0.95, 3.0, 0.05)], [0.62 * s, 0.6 * s], 8, 0)
    c = q(-1.15, 3.6, 0.1)
    bola(m, "Cabeca", WHITE, *c, 0.92 * s, 0.86 * s, 0.86 * s, 0, 10, 6)
    mascara(m, "Cabeca", *c, 0.92 * s, 0.86 * s, 0.86 * s, [(-0.5, 0.82)], olha=(-0.25, 0.0), sobe=0.18, alt=0.46, gordo=1.4, no=1, leve=True)
    tubo(m, "Cabeca", SUN, [q(-1.85, 3.42, 0.14), q(-2.6, 3.26, 0.2), q(-2.95, 2.92, 0.22)], [0.3 * s, 0.24 * s, 0.14 * s], 6, 1)
    # o outro pé, preso pela tira
    chinelo(m, "Cabeca", C(64, 196, 232), YELLOW, *q(-2.95, 1.2, 0.32), 3.3 * s, -12)


def abre_h(q):
    """O H gordo da Sniglet, estufado, fechava e parecia um M: os dois vãos ficam mais largos e mais fundos."""
    cu = (q["u"][0] + q["u"][1]) / 2
    q["partes"] = [[[(cu + (x - cu) * 2.3, y * 0.68) if abs(x - cu) < 0.5 and abs(y) < 2.3 else (cu + (x - cu) * 1.07, y) for x, y in laco]
                    for laco in parte] for parte in q["partes"]]


def arco_praia():
    m = lp.Model("ArcoPraia", limit=ARCH_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.crisp = LETTERS
    m.separate("NomePt")
    m.separate("NomeEn")
    prancha(m, -1, 27.5, 6.6, 5, CORAL, WHITE, mordida=True)
    prancha(m, 1, 26.0, 6.4, -6, TEAL, SUN)
    # a corda de prancha a prancha, com nó
    a, b, cai = (-27.4, 24.4, 0.7), (27.6, 23.6, 0.7), 2.1
    fio(m, "Corda", ROPE, a, b, cai, r=0.3, passos=8, seg=4)
    for p, c in ((a, 5), (b, -6)):
        m.torus("Corda", ROPE, 2.35, 0.36, pos=P(p[0] - c * 0.02, p[1] + 0.1, 0), rot=(-c, 0, 6), scale=(0.36, 1.0, 1.0), segments=7, tube_segments=3)

    def corda(u):
        t = (u - a[0]) / (b[0] - a[0])
        return a[1] + (b[1] - a[1]) * t - 4 * cai * t * (1 - t)

    # o nome em letras de boia, cada uma de uma cor, com o brilho e a metade de trás branca
    cores = [C(238, 62, 56), C(255, 190, 24), C(28, 104, 226), C(255, 112, 20), C(20, 158, 84)]
    for lingua, texto in (("Pt", "PRAIA"), ("En", "BEACH")):
        r = "Nome" + lingua
        letras = L.escreve(texto, "Sniglet-ExtraBold", 7.0, pos=(5.2, 0.0), largura=31.5, espaco=1.14, tol=0.05)
        for i, q in enumerate(letras):
            if q["ch"] == "H":
                abre_h(q)
            L.move(letras, i, giro=(4, -5, 3, -3, 5)[i % 5])
            cu = (q["u"][0] + q["u"][1]) / 2
            L.move(letras, i, dv=corda(cu) - 4.75)
            topo = max(y for parte in q["partes"] for x, y in parte[0])
            for du in (-0.9, 0.9):
                fio(m, r, ROPE, (cu + du * 1.1, corda(cu + du * 1.1), 0.7), (cu + du, topo - 0.5, 0.9), 0, r=0.1, passos=1, seg=3)
            brilho = min((p for parte in q["partes"] for p in parte[0]), key=lambda p: p[0] * 0.8 - p[1])
            bu, bv = brilho[0] + 1.0, brilho[1] - 1.1
            chapa(m, r, WHITE, [(0.21 * math.cos(math.radians(60 * k + 30)), 0.62 * math.sin(math.radians(60 * k + 30))) for k in range(6)], 1.69, 1.69,
                  pos=(bu, bv), giro=-35)
        L.contorno(m, r, letras, 0.5, WHITE, 0.62, 0.92, costas=True, tol=0.18)
        L.corpo(m, r, letras, CORAL, 0.92, 0.74, bisel=0.74, almofada=3, cores=cores)
        for q, cor in zip(letras, cores):  # nas costas da chapa branca, a letra pintada: quem volta vê cor, não uma nuvem cinza
            for parte in q["partes"]:
                L.junta(m, r, cor, L.shape_chapa, L.OLHA_X @ Matrix.Rotation(math.pi, 4, "Y"), parte=[[(-x, y) for x, y in laco[::-1]] for laco in parte],
                        w0=-0.58, w1=-0.58)
    # o 2, o chinelo sem par, a plaquinha e a gaivota
    patinho(m, -14.9, corda(-14.9) - 4.55, 0.8, 1.16)
    for u in (-16.2, -14.3):
        fio(m, "Corda", ROPE, (u, corda(u), 0.7), (u, corda(u) - 1.6, 0.8), 0, r=0.1, passos=1, seg=4)
    cu = -21.6
    m.spin("Chinelao", P(cu, corda(cu), 0.7), P(0, 0, 1))
    fio(m, "Chinelao", ROPE, (cu, corda(cu), 0.7), (cu, corda(cu) - 2.2, 0.95), 0, r=0.12, passos=1, seg=4)
    chinelo(m, "Chinelao", C(64, 196, 232), YELLOW, cu + 0.1, corda(cu) - 5.6, 1.0, 7.2, -7)
    gaivota(m, 25.4, 23.85, 0.72, 1.75)
    plaquinha(m)
    une(m, ("96A0B0", "96A4BA"), ("ECCE9C", "E8CA8E"), ("1C1C24", "181E3E"), ("FFCE3C", "FFD438", "Cabeca"))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- 4. Cidade Neon
ROXO, NOITE, VINHO = C(74, 48, 134), C(34, 34, 82), C(122, 34, 104)
N_ROSA, N_CIANO, N_LIMA, N_SOL = C(255, 64, 176), C(40, 214, 250), C(140, 240, 60), C(255, 214, 40)
MICO, MICO_E = C(246, 138, 34), C(206, 92, 22)
NEON = "Neon"


def funde(cor, k):
    """A cor da luz mais funda: o Neon do Roblox estoura para branco em peça grande clara."""
    return tuple(x * k for x in cor[:3]) + tuple(cor[3:])


def falante(m, u, v, w, r, cor, seg=12):
    """Um alto-falante: o aro de luz, o cone fundo e a bolinha do meio."""
    m.lathe("Falante", cor, [(r, 0.0), (r, 0.3), (r * 0.84, 0.3), (r * 0.8, 0.0)], pos=P(u, v, w), rot=(0, 0, 90), segments=seg, material=NEON)
    m.lathe("Cone", INK, [(r * 0.86, 0.12), (r * 0.36, -0.02), (0.0, -0.02)], pos=P(u, v, w), rot=(0, 0, 90), segments=seg)
    m.dome("Cone", STEEL, r * 0.34, r * 0.2, pos=P(u, v, w), rot=(0, 0, 90), segments=7, rings=1)


def mico(m, u, v, w, s):
    """O mico-leão-dourado mascarado, sentado, abraçado numa lâmpada acesa maior que ele: por isso uma letra pisca. O rabão comprido segura
    a tomada que ele puxou (Rabo) e balança."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    def b(label, color, a, bb, c, ru, rv, rw, giro=0.0, seg=10, rings=6, mat=""):
        bola(m, label, color, *q(a, bb, c), ru * s, rv * s, rw * s, giro, seg, rings, mat)

    b("Mico", MICO, 0.0, 1.45, 0.0, 1.35, 1.65, 1.2, 0, 12, 7)
    for l in (-1, 1):  # as pernas dobradas e os pés
        b("Mico", MICO, 1.2 * l, 0.8, 0.6, 0.62, 0.85, 1.0, 0, 9, 5)
        b("Mao", MICO_E, 1.3 * l, 0.26, 1.6, 0.42, 0.28, 0.62, 0, 8, 4)
    # a juba em volta do rosto, em pontas
    hu, hv, hw = 0.0, 4.2, 0.45
    juba = [((2.28 if i % 2 else 1.86) * s * math.cos(math.radians(15 * i + 7)), (2.1 if i % 2 else 1.72) * s * math.sin(math.radians(15 * i + 7))) for i in range(24)]
    chapa(m, "Mico", MICO, juba, w + (hw - 0.75) * s, w + (hw + 0.35) * s, 0.24 * s, (u + hu * s, v + hv * s), 0, costas=True)
    b("Mico", MICO, hu, hv + 0.15, hw - 0.2, 1.62, 1.5, 1.3, 0, 12, 7)
    b("Rosto", C(250, 206, 158), hu, hv - 0.2, hw + 0.45, 1.22, 1.08, 1.0, 0, 13, 8)
    b("Rosto", C(250, 206, 158), hu, hv - 0.66, hw + 1.2, 0.62, 0.46, 0.5, 0, 9, 5)
    b("Mao", MICO_E, hu, hv - 0.42, hw + 1.66, 0.22, 0.14, 0.12, 0, 6, 4)
    tubo(m, "Mao", MICO_E, [q(hu - 0.36, hv - 0.8, hw + 1.6), q(hu, hv - 0.94, hw + 1.7), q(hu + 0.4, hv - 0.74, hw + 1.58)], 0.06 * s, 4)
    mascara(m, "Mascara", *q(hu, hv - 0.2, hw + 0.45), 1.22 * s, 1.08 * s, 1.0 * s, [(-0.44, 0.86), (0.44, 0.86)], olha=(-0.3, 0.0), sobe=0.24, alt=0.52, gordo=1.12)
    # a lâmpada acesa no colo
    b("Lampada", funde(N_SOL, 0.42), -0.05, 1.95, 2.05, 1.3, 1.3, 1.25, 0, 14, 9, "Neon")  # mansa: com a cor cheia a luz apaga a cara dele
    b("Brilho", WHITE, -0.55, 2.5, 3.0, 0.2, 0.34, 0.16, -30, 7, 4)
    m.lathe("Rosca", STEEL, [(0.0, 0.0), (0.42 * s, 0.05 * s), (0.62 * s, 0.35 * s), (0.56 * s, 0.6 * s), (0.66 * s, 0.85 * s), (0.72 * s, 1.15 * s)],
            pos=P(*q(-0.42, -0.1, 2.05)), rot=G(-14), segments=9)
    for l in (-1, 1):  # os braços em volta
        tubo(m, "Mico", MICO, [q(1.15 * l, 2.55, 0.6), q(1.68 * l - 0.05, 1.95, 1.9), q(0.98 * l - 0.05, 1.6, 3.0)], [0.42 * s, 0.38 * s, 0.32 * s], 7, 1)
        b("Mao", MICO_E, 0.84 * l - 0.05, 1.58, 3.1, 0.4, 0.36, 0.34, 0, 8, 5)
    # o rabão com a tomada pendurada
    m.spin("Rabo", P(*q(-1.1, 0.6, 1.2)), P(0, 0, 1))
    pts = curva([(-0.8, 0.7, 0.3), (-2.0, 0.5, 1.4), (-2.75, -0.9, 1.75), (-2.15, -2.6, 1.75), (-2.75, -4.2, 1.75), (-3.55, -3.9, 1.75)], 2)
    tubo(m, "Rabo", MICO, [q(*p) for p in pts], [(0.42 - 0.15 * k / (len(pts) - 1)) * s for k in range(len(pts))], 7, 1)
    c = q(-2.85, -5.55, 1.75)
    tubo(m, "Rabo", INK, [q(-2.85, -4.1, 1.75), (c[0], c[1], c[2])], 0.13 * s, 5)
    caixa(m, "Rabo", WHITE, *c, 1.15 * s, 0.85 * s, 0.8 * s, -8, 0.14 * s)
    for l in (-1, 1):
        caixa(m, "Rabo", STEEL, c[0] + (0.28 * l - 0.1) * s, c[1] - 0.72 * s, c[2], 0.2 * s, 0.75 * s, 0.16 * s, -8, 0.0)


# as letras roubadas: cada uma veio de uma placa diferente (forma da chapa, cor dela, letra, cor da luz, tamanho, giro)
ROUBADAS = [("q", ROXO, "LuckiestGuy-Regular", N_ROSA, 1.0, -4), ("r", NOITE, "Bungee-Regular", N_CIANO, 1.0, 3), ("b", VINHO, "TitanOne-Regular", N_SOL, 1.0, -3),
            ("e", NOITE, "Shrikhand-Regular", N_LIMA, 1.02, 4), ("q", ROXO, "Bangers-Regular", N_SOL, 1.08, -2), ("r", VINHO, "Limelight-Regular", N_CIANO, 1.06, 5),
            ("b", NOITE, "TitanOne-Regular", N_ROSA, 1.0, -3), ("q", VINHO, "Bungee-Regular", N_CIANO, 0.96, 4), ("r", ROXO, "LuckiestGuy-Regular", N_SOL, 1.0, 0),
            ("e", VINHO, "Bangers-Regular", N_LIMA, 1.04, -4)]


def roubada(m, rotulo, ch, estilo, u, v, tam, pisca=None):
    """Uma letra roubada de outra placa: a chapa escura, o aro da cor dela e a letra gorda. A que pisca (o O) é acesa."""
    forma, chao, fonte, luz, k, giro = estilo
    h = tam / 2
    if forma == "q":
        pts = regua(tam * 0.94, tam, 0.9, 2)
    elif forma == "b":
        pts = bilhete(tam * 0.98, tam * 0.98, 0.8, 2)
    elif forma == "r":
        pts = [(h * 1.06 * math.cos(math.radians(22.5 * i)), h * 1.06 * math.sin(math.radians(22.5 * i))) for i in range(16)]
    else:
        pts = [(h * (1.13 if i % 2 else 0.98) * math.cos(math.radians(15 * i)), h * (1.13 if i % 2 else 0.98) * math.sin(math.radians(15 * i))) for i in range(24)]
    fora = [(x * (1 + 0.42 / h), y * (1 + 0.42 / h)) for x, y in pts]
    dentro = [(x * (1 + 0.06 / h), y * (1 + 0.06 / h)) for x, y in pts]
    L.junta(m, pisca or rotulo, luz, L.shape_chapa, L.OLHA_X @ lp.place((u, v, 0), (0, 0, giro)), NEON if pisca else "", parte=[fora, dentro[::-1]], w0=0.7, w1=1.36, bisel=0,
            costas=True)
    chapa(m, rotulo, chao, pts, 0.7, 1.1, 0.0, (u, v), giro, costas=True)
    letras = L.escreve(ch, fonte, tam * 0.68 * k, largura=tam * 0.8, tol=0.012)
    lugar = L.OLHA_X @ lp.place((u, v, 0), (0, 0, giro))
    funda = funde(luz, 0.55)  # (0,8 já estoura para branco na prévia)
    L.corpo(m, pisca or rotulo, letras, funda, 1.1, 0.8, bisel=0.2, lado=WHITE, escorre=(0.16, -0.22), lugar=lugar, material=NEON)


def arco_neon():
    m = lp.Model("ArcoNeon", limit=ARCH_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    for r in ("NomePt", "NomeEn", "PiscaPt", "PiscaEn"):
        m.separate(r)
    # o paredão de som: as caixas empilhadas meio tortas
    for lado, pilha in ((-1, [(5.8, 6.4, ROXO, 0.0, "1", N_CIANO), (5.2, 5.2, NOITE, 0.25, "2", N_ROSA), (5.6, 6.2, VINHO, -0.2, "1", N_SOL)]),
                        (1, [(5.8, 6.4, VINHO, 0.0, "1", N_ROSA), (5.4, 6.0, NOITE, -0.25, "", N_CIANO), (5.0, 5.2, ROXO, 0.2, "2", N_LIMA)])):
        v = 0.0
        for larg, alt, cor, du, tipo, luz in pilha:
            u = 26 * lado + du
            caixa(m, "Caixa", cor, u, v + alt / 2, 0.0, larg, alt - 0.08, 4.4, 0, 0.28, 3 * du * 8)
            if tipo == "1":
                falante(m, u, v + alt / 2 - 0.05, 2.2, alt * 0.385, luz)
            elif tipo == "2":
                for k in (-1, 1):
                    falante(m, u + k * larg * 0.24, v + alt * 0.36, 2.2, alt * 0.2, luz, 8)
                caixa(m, "Cone", INK, u, v + alt * 0.77, 2.2, larg * 0.78, alt * 0.22, 0.16, 0, 0.0)
            v += alt
    # o 4: a boca do alto-falante de cima da torre da esquerda
    caixa(m, "Caixa", NOITE, -25.9, 17.8 + 3.45, 0.0, 6.9, 6.9, 4.0, -3, 0.3)
    m.lathe("Falante", N_ROSA, [(3.15, 0.0), (3.15, 0.34), (2.72, 0.34), (2.66, 0.0)], pos=P(-25.9, 21.25, 2.0), rot=(0, 0, 90), segments=18, material=NEON)
    m.lathe("Cone", INK, [(2.76, 0.14), (0.0, 0.02)], pos=P(-25.9, 21.25, 2.0), rot=(0, 0, 90), segments=18)
    quatro = L.escreve("4", "LuckiestGuy-Regular", 3.6, tol=0.012)
    L.corpo(m, "Quatro", quatro, WHITE, 2.1, 0.7, bisel=0.18, lado=N_CIANO, escorre=(0.16, -0.24), lugar=L.OLHA_X @ lp.place((-25.95, 21.2, 0), (0, 0, -5)))
    # os canos de torre a torre e a tábua de trás, onde vai a frase de quem volta
    for v0, v1 in ((23.4, 23.0), (14.6, 14.9)):
        tubo(m, "Cano", STEEL, [(-23.6, v0, 0.1), (23.6, v1, 0.1)], 0.24, 6)
    tabua(m, "Costas", ROXO, 0, 16.3, -0.5, 27.5, 5.0, 0.4, 1.2, ((0.0, 0.3, 0.1), (0.2, -0.2, 0.1)))
    # o nome: letra por letra, roubado das outras placas; o O pisca
    linhas = {"Pt": (("CIDADE", 5.7, 6.35, 22.9, 0), ("NEON", 6.5, 7.35, 16.1, 6)), "En": (("NEON", 6.0, 6.9, 22.8, 6), ("CITY", 6.4, 7.3, 16.2, 0))}
    for lingua, dupla in linhas.items():
        for palavra, tam, passo, v, base in dupla:
            for i, ch in enumerate(palavra):
                u = (i - (len(palavra) - 1) / 2) * passo - 0.4
                sobe = 0.22 * (-1) ** i
                roubada(m, "Nome" + lingua, ch, ROUBADAS[(base + i) % 10], u, v + sobe, tam, "Pisca" + lingua if ch == "O" else None)
    # fita prateada e a gambiarra de lâmpadas
    for u, v, comp, giro in ((-13.2, 19.6, 3.4, 38), (3.3, 19.4, 3.0, -32), (12.6, 19.7, 3.2, 28)):
        chapa(m, "Fita", C(196, 204, 220), regua(comp, 0.75), 1.16, 1.3, 0.0, (u, v), giro)
    varais = (((-22.6, 25.6), (0.4, 27.4)), ((0.4, 27.4), (22.9, 25.0)))
    luzes = (N_SOL, N_ROSA, N_CIANO, N_LIMA)
    for lado, ((x0, y0), (x1, y1)) in enumerate(varais):
        fio(m, "Fio", WIRE, (x0, y0, 0.4), (x1, y1, 0.4), 1.2, r=0.13)
        for k in (1, 3, 5, 7):
            t = k / 8
            bola(m, "Pisca", luzes[(k // 2 + 2 * lado) % 4], x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 4.8 * t * (1 - t) - 0.42, 0.4, 0.36, 0.5, 0.36, 0, 7, 5, NEON)
    tubo(m, "Cano", STEEL, [(0.4, 23.2, 0.1), (0.4, 27.4, 0.4)], 0.16, 5)
    mico(m, 20.6, 23.4, 0.0, 1.5)
    plaquinha(m)
    une(m, ("1C1C24", "262630"), ("ECCE9C", "FACE9E"))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- 3. Deserto
CACTO, CACTO_L, CACTO_E = C(70, 158, 84), C(122, 200, 104), C(46, 122, 72)
TORA, TORA_E, TINTA, TINTA_E = C(126, 76, 46), C(96, 56, 36), C(255, 214, 112), C(244, 176, 74)
COURO, OURO = C(150, 88, 48), C(255, 200, 58)
FLOR = C(255, 112, 168)
BODE, MANCHA, CHIFRE = C(246, 238, 226), C(160, 104, 64), C(196, 176, 148)
AGUA, AGUA_E = C(150, 220, 255), C(96, 182, 240)

# as letras de tábua pregada: cada tábua é um traço reto (partes da altura: x com a largura da letra, y de 0 a 1); as de "cima" passam por cima
PREGADAS = {
    "D": (0.74, [(0, 0, 0, 1)], [(-0.12, 0.93, 0.6, 1.0), (0.52, 1.02, 0.98, 0.58), (0.97, 0.66, 0.98, 0.32), (1.0, 0.42, 0.54, -0.02), (0.62, 0.05, -0.12, 0.0)]),
    "E": (0.6, [(0, 0, 0, 1)], [(-0.14, 0.95, 1.06, 1.0), (-0.12, 0.5, 0.86, 0.48), (-0.14, 0.04, 1.08, 0.0)]),
    "S": (0.68, [(0.02, 0.46, 0.0, 1.02), (0.98, -0.02, 1.0, 0.56)], [(-0.12, 0.97, 1.08, 1.0), (-0.1, 0.52, 1.1, 0.49), (-0.08, 0.0, 1.1, 0.04)]),
    "R": (0.7, [(0, 0, 0, 1), (0.96, 1.0, 1.0, 0.46)], [(-0.12, 0.98, 1.08, 0.96), (-0.1, 0.48, 1.08, 0.52), (0.42, 0.5, 1.06, -0.04)]),
    "T": (0.78, [(0.5, 0, 0.5, 1)], [(-0.06, 0.94, 1.06, 1.0)]),
    "O": (0.76, [(0.0, 0, 0.02, 1), (1.0, 0.0, 0.98, 1)], [(-0.12, 0.99, 1.12, 0.95), (-0.12, 0.02, 1.12, 0.05)]),
}


def pregada(m, rotulo, texto, alt, u0, v0, w, larg=1.42, vao=0.27):
    """O nome em tábuas pregadas: as de pé atrás, as deitadas por cima, um prego em cada cruzamento. Devolve a largura."""
    total = sum(PREGADAS[c][0] for c in texto) * alt + vao * alt * (len(texto) - 1)
    u = u0 - total / 2
    for i, ch in enumerate(texto):
        k, tras, cima = PREGADAS[ch]
        sobe, gira = 0.16 * (-1) ** i, math.radians(2.2 * (-1) ** i)
        for camada, tabuas in ((0, tras), (1, cima)):
            for j, (x0, y0, x1, y1) in enumerate(tabuas):
                pts = []
                for x, y in ((x0, y0), (x1, y1)):
                    x, y = (x - 0.5) * k * alt, (y - 0.5) * alt
                    pts.append((x * math.cos(gira) - y * math.sin(gira) + u + k * alt / 2, x * math.sin(gira) + y * math.cos(gira) + v0 + sobe))
                (ax, ay), (bx, by) = pts
                c, g = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
                fundo = 0.62
                ww = w + camada * 0.5 + 0.06 * (j % 2)
                caixa(m, rotulo, TINTA if (i + j + camada) % 2 == 0 else TINTA_E, (ax + bx) / 2, (ay + by) / 2, ww + fundo / 2, c + (0.0 if camada else 0.5), larg, fundo, g, 0.11)
                if camada:
                    for t in (0.42, c - 0.42) if c > 2.4 else (c / 2,):
                        m.dome(rotulo, TORA_E, 0.2, 0.13, pos=P(ax + (bx - ax) * t / c, ay + (by - ay) * t / c, ww + fundo), rot=(0, 0, 90), segments=6, rings=1)
        u += (k + vao) * alt
    return total


def mandacaru(m, lado, alt, bracos):
    """Um cacto gigante no lugar do pilar: o tronco com gomos, os braços e a flor no topo."""
    x = 26 * lado
    tubo(m, "Cacto", CACTO, [(x, -0.2, 0), (x + 0.2 * lado, alt * 0.5, 0), (x, alt, 0)], [2.05, 1.95, 1.7], 10, 3)
    for k in range(5):  # as quinas claras
        a = math.radians(18 + 36 * k)
        c, sn = math.cos(a), math.sin(a)
        tubo(m, "Quina", CACTO_L, [(x + 1.98 * c, 0.4, 1.98 * sn), (x + 0.2 * lado + 1.9 * c, alt * 0.5, 1.9 * sn), (x + 1.66 * c, alt - 0.2, 1.66 * sn)], [0.17, 0.17, 0.13], 4, 0)
    for v0, sai, sobe, l in bracos:
        pts = curva([(x + 1.2 * l, v0, 0), (x + (1.9 + sai * 0.6) * l, v0 + 0.1, 0), (x + (1.9 + sai) * l, v0 + 1.6, 0), (x + (1.9 + sai) * l, v0 + sobe, 0)], 2)
        tubo(m, "Cacto", CACTO, pts, 1.02, 8, 2)
        for a in (55, 125):
            c, sn = 0.98 * math.cos(math.radians(a)), 0.98 * math.sin(math.radians(a))
            tubo(m, "Quina", CACTO_L, [(pts[-1][0] + c, v0 + 1.9, sn), (pts[-1][0] + c * 0.9, v0 + sobe + 0.3, sn * 0.9)], 0.13, 4, 0)
    # a flor
    y = alt + 1.45
    for k in range(6):
        a = math.radians(60 * k)
        bola(m, "Flor", FLOR, x + 0.75 * math.cos(a), y + 0.25, 0.75 * math.sin(a), 0.62, 0.34, 0.62, 0, 6, 3)
    bola(m, "Miolo", OURO, x, y + 0.42, 0, 0.42, 0.34, 0.42, 0, 7, 4)


def tres_cacto(m, u, v, w, alt):
    """O 3 é um cacto torto, de chapéu de cangaceiro."""
    k = alt / 2
    pts = curva([(-0.62, 0.72), (-0.05, 1.0), (0.55, 0.62), (0.3, 0.12), (-0.1, 0.04), (0.42, -0.08), (0.68, -0.52), (0.1, -0.98), (-0.66, -0.72)], 2)
    tubo(m, "Tres", CACTO, [(u + a * k, v + b * k, w) for a, b in pts], 0.98, 9, 3)
    for i in range(1, len(pts) - 1, 2):  # os espinhos
        a, b = pts[i]
        for g in (60, 120):
            c, sn = math.cos(math.radians(g)), math.sin(math.radians(g))
            m.cylinder("Espinho", CREAM, 0.42, 0.09, pos=P(u + a * k + 0.95 * c, v + b * k + 0.1, w + 0.95 * sn), rot=(0, 0, 90), radius2=0.0, segments=4)
    chapeu_cangaceiro(m, u - 0.1 * k, v + 1.0 * k + 0.55, w + 0.1, 3.0, 9)


def chapeu_cangaceiro(m, u, v, w, r, giro):
    """O chapéu de couro de aba virada para cima, com as estrelas e as moedas."""
    k = r
    aba = [(-1.0, -0.12), (-0.55, -0.28), (0.0, -0.33), (0.55, -0.28), (1.0, -0.12), (0.9, 0.28), (0.62, 0.62), (0.22, 0.8), (-0.22, 0.8), (-0.62, 0.62), (-0.9, 0.28)]
    aba = [(a * k, b * k) for a, b in aba]
    chapa(m, "Chapeu", COURO, aba, w + 0.75, w + 1.15, 0.12, (u, v), giro, costas=True)
    chapa(m, "Chapeu", COURO, [(a * 0.94, b * 0.94) for a, b in aba], w - 1.2, w - 0.85, 0.12, (u, v), giro, costas=True)
    bola(m, "Chapeu", TORA_E, u, v + 0.05 * k, w, 0.62 * k, 0.46 * k, 0.36 * k, giro, 10, 6)
    a = math.radians(giro)
    for x, y, cor, e in ((0.0, 0.36, OURO, 0.3), (-0.5, 0.18, WHITE, 0.17), (0.5, 0.18, WHITE, 0.17)):
        pts = [(e * k * (1.0 if i % 2 == 0 else 0.45) * math.cos(math.radians(90 + 36 * i)), e * k * (1.0 if i % 2 == 0 else 0.45) * math.sin(math.radians(90 + 36 * i))) for i in range(10)]
        chapa(m, "Estrela", cor, pts, w + 1.14, w + 1.3, 0.0, (u + (x * math.cos(a) - y * math.sin(a)) * k, v + (x * math.sin(a) + y * math.cos(a)) * k), giro)


def bode(m, u, v, w, s):
    """O bode mascarado, sentado em cima da placa, virando no gargalo o galão de água que roubou. A cabeça com o galão (Galao) balança."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    def b(label, color, a, bb, c, ru, rv, rw, giro=0.0, seg=10, rings=6):
        bola(m, label, color, *q(a, bb, c), ru * s, rv * s, rw * s, giro, seg, rings)

    b("Bode", BODE, 0.35, 2.0, 0.0, 1.35, 1.95, 1.15, -16, 12, 7)
    b("Mancha", MANCHA, 0.95, 2.2, 0.42, 0.9, 1.05, 0.86, -16, 9, 6)
    b("Bode", BODE, 0.95, 0.85, 0.5, 1.15, 0.92, 0.85, 0, 10, 6)
    tubo(m, "Bode", BODE, [q(0.6, 0.62, 0.8), q(-1.5, 0.42, 1.15)], [0.46 * s, 0.34 * s], 7, 1)
    tubo(m, "Bode", BODE, [q(0.7, 0.4, 0.95), q(-0.25, -0.2, 1.75), q(-0.3, -1.45, 1.8)], [0.44 * s, 0.4 * s, 0.31 * s], 7, 1)
    tubo(m, "Casco", INK, [q(-1.5, 0.42, 1.15), q(-2.0, 0.42, 1.2)], [0.38 * s, 0.4 * s], 7, 1)
    tubo(m, "Casco", INK, [q(-0.3, -1.45, 1.8), q(-0.32, -1.95, 1.82)], [0.36 * s, 0.4 * s], 7, 1)
    tubo(m, "Bode", BODE, [q(1.55, 1.2, 0.0), q(2.2, 1.6, 0.0), q(2.35, 2.35, 0.0)], [0.36 * s, 0.34 * s, 0.1 * s], 6, 1)
    for l in (-1, 1):  # as patas da frente segurando o galão
        tubo(m, "Bode", BODE, [q(-0.4, 2.9, 0.75 * l), q(-2.1, 3.7, 1.45 * l), q(-3.75, 6.0, 1.6 * l)], [0.52 * s, 0.46 * s, 0.38 * s], 7, 1)
        tubo(m, "Casco", INK, [q(-3.75, 6.0, 1.6 * l), q(-4.02, 6.5, 1.55 * l)], [0.44 * s, 0.48 * s], 7, 1)
    # a cabeça para cima, bebendo (1,25 vez maior que o corpo pede: é ela que se lê de longe)
    u, v, s = u - 0.1 * (s - 1.25 * s), v + 4.0 * (s - 1.25 * s), 1.25 * s
    m.spin("Galao", P(*q(0.05, 3.5, 0.0)), P(0, 0, 1))
    g = "Galao"
    tubo(m, g, BODE, [q(0.15, 3.2, 0.0), q(-0.2, 4.7, 0.0)], [0.86 * s, 0.74 * s], 9, 1)
    b(g, BODE, -0.75, 5.2, 0.0, 1.3, 0.92, 0.88, -28, 12, 7)
    b(g, C(236, 200, 170), -1.75, 5.72, 0.0, 0.62, 0.56, 0.62, -28, 9, 5)
    tubo(m, g, MANCHA, [q(-1.55, 5.1, 0.0), q(-1.5, 4.2, 0.12), q(-1.75, 3.6, 0.15)], [0.42 * s, 0.3 * s, 0.05 * s], 6, 1)  # a barbicha
    for l in (-1, 1):
        tubo(m, g, CHIFRE, [q(-0.35, 5.85, 0.36 * l), q(0.25, 6.75, 0.55 * l), q(1.1, 6.95, 0.72 * l), q(1.65, 6.4, 0.8 * l)], [0.32 * s, 0.27 * s, 0.2 * s, 0.06 * s], 6, 1)
        b(g, MANCHA, 0.25, 5.15, 0.95 * l, 0.72, 0.3, 0.24, 24, 7, 4)
    # a máscara de lado, com o nó voando atrás
    b(g, INK, -0.72, 5.3, 0.0, 0.5, 1.0, 0.96, -28, 12, 7)
    for l in (-1, 1):
        b(g, WHITE, -0.84, 5.5, 0.86 * l, 0.36, 0.36, 0.2, 0, 9, 5)
        b(g, INK, -0.94, 5.56, 1.01 * l, 0.18, 0.21, 0.1, 0, 7, 4)
    for gr, c in ((20, 1.0), (-16, 0.8)):
        a = math.radians(gr)
        pts = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in ((0, -0.14), (0.8 * c, -0.32), (1.5 * c, -0.36), (1.2 * c, 0.02), (1.5 * c, 0.34), (0.8 * c, 0.26), (0, 0.16))]
        cu, cv, cw = q(0.1, 5.6, 0.0)
        chapa(m, g, INK, [(x * s, y * s) for x, y in pts], cw - 0.12 * s, cw + 0.12 * s, 0.0, (cu, cv), 0, costas=True)
    # o galão de vinte litros, de cabeça para baixo
    pu, pv, pw = q(-2.25, 6.0, 0.0)
    m.lathe(g, AGUA, [(0.0, 0.0), (0.4 * s, 0.0), (0.42 * s, 0.55 * s), (1.3 * s, 1.15 * s), (1.42 * s, 1.5 * s), (1.42 * s, 3.9 * s), (1.2 * s, 4.25 * s), (0.0, 4.25 * s)],
            pos=P(pu, pv, pw), rot=G(38), segments=14)
    for h in (1.75, 2.7, 3.65):
        a = math.radians(38)
        m.torus(g, AGUA_E, 1.44 * s, 0.13 * s, pos=P(pu - math.sin(a) * h * s, pv + math.cos(a) * h * s, pw), rot=G(38), segments=14, tube_segments=4)
    m.lathe(g, WHITE, [(0.46 * s, 0.0), (0.46 * s, 0.34 * s), (0.42 * s, 0.4 * s)], pos=P(pu, pv, pw), rot=G(38), segments=8)


def arco_deserto():
    m = lp.Model("ArcoDeserto", limit=ARCH_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.separate("NomePt")
    m.separate("NomeEn")
    mandacaru(m, -1, 23.0, [(8.5, 2.6, 6.5, -1), (15.0, 2.0, 4.5, -1)])
    mandacaru(m, 1, 24.5, [(11.0, 2.7, 7.0, 1), (6.5, 1.9, 4.0, 1)])
    # as três tábuas tortas, pregadas nos cactos
    d1, d2, d3 = ((0.0, 0.7, 0.2, 0.9), (0.6, 0.0, 0.8, 0.1)), ((0.6, 0.0, 0.9, 0.3), (0.0, 0.8, 0.1, 0.7)), ((0.2, 0.9, 0.0, 0.5), (0.5, 0.1, 0.9, 0.0))
    for v, giro, cor, w, alt, dentes in ((21.0, 1.2, TORA, 0.0, 3.0, d1), (17.8, -0.9, TORA_E, 0.12, 3.1, d2), (14.6, 0.7, TORA, -0.05, 3.0, d3)):
        tabua(m, "Tabua", cor, 0.0, v, 1.75 + w, 53.5, alt, 0.5, giro, dentes)
        for l in (-1, 1):
            for du in (-0.7, 0.7):
                prego(m, STEEL, 25.4 * l + du, v + 25.4 * l * math.tan(math.radians(giro)), 2.0 + w, 0.3)
    for u in (-9.5, 9.0):  # as travessas de trás
        tabua(m, "Tabua", TORA_E, u, 17.8, 1.32, 9.6, 1.3, 0.34, 90 + 2 * (1 if u > 0 else -1))
    pregada(m, "NomePt", "DESERTO", 5.8, 4.7, 17.8, 2.1)
    pregada(m, "NomeEn", "DESERT", 6.1, 4.0, 17.8, 2.1)
    tres_cacto(m, -20.6, 17.6, 3.0, 7.4)
    bode(m, 14.2, 22.75, 1.7, 1.35)
    plaquinha(m)
    une(m, ("FFFAF0", "F6EEE2"), ("965830", "A06840"), ("F6EEE2", "FFFAF0", "Galao"))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- 5. Bairro Nobre
MARMORE, MARMORE_E = C(250, 244, 236), C(222, 212, 206)
OURO_E, OURO_L = C(206, 138, 30), C(255, 228, 120)
VELUDO = C(134, 24, 62)
PODA, PODA_L = C(58, 142, 78), C(96, 180, 92)
CAPI, CAPI_E = C(186, 126, 76), C(120, 76, 50)
PRATA, PRATA_E = C(226, 232, 242), C(160, 170, 190)


def cifrao(m, u, v, alt):
    """O arbusto podado em forma de cifrão, no vaso de ouro."""
    k = alt / 2
    m.lathe("Ouro", OURO, [(0.95, 0.0), (0.7, 0.35), (1.35, 0.9), (1.75, 1.9), (1.95, 2.1), (1.9, 2.35), (0.0, 2.3)], pos=P(u, v, 0), segments=12)
    c = v + 2.2 + k
    pts = curva([(0.62, 0.52), (0.1, 0.82), (-0.52, 0.62), (-0.42, 0.18), (0.42, -0.16), (0.56, -0.6), (0.0, -0.82), (-0.66, -0.5)], 2)
    tubo(m, "Poda", PODA, [(u + a * k, c + b * k, 0) for a, b in pts], 0.95, 7, 1)
    tubo(m, "Poda", PODA, [(u, c - 1.12 * k, 0), (u, c + 1.12 * k, 0)], 0.62, 6, 1)
    for a, b in pts[1::4]:
        bola(m, "Poda2", PODA_L, u + a * k + 0.3, c + b * k + 0.25, 0.62, 0.66, 0.6, 0.5, 0, 6, 4)


def coluna(m, lado):
    x = 26 * lado
    caixa(m, "Marmore", MARMORE_E, x, 0.75, 0, 4.5, 1.5, 4.5, 0, 0.16)
    caixa(m, "Marmore", MARMORE_E, x, 1.85, 0, 3.9, 0.8, 3.9, 0, 0.16)
    m.lathe("Marmore", MARMORE, [(1.72, 2.2), (1.48, 18.6)], pos=P(x, 0, 0), segments=13)
    m.lathe("Ouro", OURO, [(1.7, 2.1), (2.05, 2.35), (2.05, 2.75), (1.7, 3.0)], pos=P(x, 0, 0), segments=13)
    m.lathe("Ouro", OURO, [(1.5, 17.7), (1.78, 17.9), (1.78, 18.2), (1.55, 18.4), (2.3, 19.6), (2.5, 19.7), (2.5, 20.0)], pos=P(x, 0, 0), segments=13)
    caixa(m, "Marmore", MARMORE_E, x, 20.4, 0, 5.0, 0.8, 5.0, 0, 0.14)
    cifrao(m, x, 20.8, 7.4)


def coroa(m, u, v, w, r, giro=0.0):
    pts = [(-1.0, 0.0), (1.0, 0.0), (1.12, 0.95), (0.56, 0.5), (0.0, 1.25), (-0.56, 0.5), (-1.12, 0.95)]
    chapa(m, "Ouro", OURO, [(a * r, b * r) for a, b in pts], w - 0.35, w + 0.35, 0.1, (u, v), giro, costas=True)
    a = math.radians(giro)
    for x, y, c in ((-1.12, 1.02, RED), (0.0, 1.36, C(64, 196, 232)), (1.12, 1.02, RED)):
        bola(m, "Joia", c, u + (x * math.cos(a) - y * math.sin(a)) * r, v + (x * math.sin(a) + y * math.cos(a)) * r, w, 0.24 * r, 0.24 * r, 0.24 * r, 0, 7, 5)


def capivara(m, u, v, w, s):
    """A capivara mascarada de peruca branca de barão e babado de renda, sentada na moldura com os talheres de prata da casa num braço só (o do lado de fora: o rosto
    fica livre para quem vem pela rua). A cabeça (Cabeca, com a peruca) vira de um lado para o outro. Nada de
    cartola nem de gravata-borboleta: num bicho marrom isso lembra o urso de outro jogo."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    def b(label, color, a, bb, c, ru, rv, rw, giro=0.0, seg=10, rings=6):
        bola(m, label, color, *q(a, bb, c), ru * s, rv * s, rw * s, giro, seg, rings)

    b("Capivara", CAPI, 0.0, 1.55, 0.0, 1.95, 1.75, 1.45, 0, 12, 7)
    for l in (-1, 1):
        b("Capivara", CAPI, 1.45 * l, 0.62, 0.7, 0.78, 0.72, 1.0, 0, 9, 5)
        b("Pata", CAPI_E, 1.5 * l, 0.32, 1.72, 0.52, 0.34, 0.5, 0, 8, 4)
    # os talheres: garfo, colher e faca, maiores que ela
    for a0, giro, tipo in ((2.0, -3, "garfo"), (2.45, -19, "faca"), (2.8, -35, "colher")):
        g = math.radians(giro)

        def t(x, y, c=1.75):
            return q(a0 + x * math.cos(g) - (y - 1.6) * math.sin(g), 1.6 + x * math.sin(g) + (y - 1.6) * math.cos(g), c)
        tubo(m, "Prata", PRATA_E, [t(0, -0.9), t(0, 0.9), t(0, 3.1)], [0.3 * s, 0.2 * s, 0.15 * s], 6, 1)
        if tipo == "colher":
            c = t(0, 4.0)
            bola(m, "Prata", PRATA, *c, 0.68 * s, 0.98 * s, 0.24 * s, giro, 10, 6)
        elif tipo == "garfo":
            pts = [(-0.62, 3.0), (-0.3, 2.62), (0.3, 2.62), (0.62, 3.0), (0.62, 4.9), (0.36, 4.9), (0.34, 3.6), (0.14, 3.6), (0.13, 4.95), (-0.13, 4.95), (-0.14, 3.6), (-0.34, 3.6), (-0.36, 4.9), (-0.62, 4.9)]
            cu, cv, cw = t(0, 0)
            chapa(m, "Prata", PRATA, [(x * s, y * s) for x, y in pts], cw - 0.14 * s, cw + 0.14 * s, 0.0, (cu, cv), giro, costas=True)
        else:
            pts = [(-0.3, 2.6), (0.34, 2.6), (0.42, 4.4), (0.1, 5.2), (-0.3, 5.3)]
            cu, cv, cw = t(0, 0)
            chapa(m, "Prata", PRATA, [(x * s, y * s) for x, y in pts], cw - 0.12 * s, cw + 0.12 * s, 0.05, (cu, cv), giro, costas=True)
    for ombro, mao in ((-1, (-0.7, 0.95, 2.0)), (1, (2.1, 1.35, 2.2))):  # um braço na barriga, o outro abraçando os talheres
        tubo(m, "Capivara", CAPI, [q(1.55 * ombro, 2.4, 0.6), q(2.1 * ombro, 1.8, 1.5), q(*mao)], [0.5 * s, 0.46 * s, 0.4 * s], 7, 1)
        b("Pata", CAPI_E, *mao, 0.5, 0.44, 0.44, 0, 8, 5)
    # a cabeça comprida, de focinho quadrado e cara de quem não fez nada
    m.spin("Cabeca", P(*q(0.0, 3.2, 0.3)), P(0, 1, 0))
    g = "Cabeca"
    b(g, CAPI, 0.0, 4.35, 0.2, 1.72, 1.6, 1.5, 0, 11, 6)  # a peruca tapa quase tudo
    m.box(g, CAPI, (2.5 * s, 2.45 * s, 2.3 * s), pos=P(*q(0.0, 3.42, 1.5)), rot=(0, 0, 0), bevel=0.6 * s, segments=2)
    m.box(g, CAPI_E, (0.44 * s, 0.72 * s, 1.85 * s), pos=P(*q(0.0, 4.16, 2.6)), rot=(0, 0, 0), bevel=0.2 * s)
    for l in (-1, 1):
        b(g, INK, 0.52 * l, 4.18, 2.83, 0.2, 0.16, 0.08, 30 * l, 6, 4)
        b(g, CAPI, 2.05 * l, 6.55, -0.05, 0.5, 0.62, 0.3, -38 * l, 8, 5)  # as orelhas furam a peruca
        b(g, CAPI_E, 2.07 * l, 6.55, 0.19, 0.29, 0.4, 0.14, -38 * l, 7, 4)
    tubo(m, g, INK, [q(-0.62, 2.86, 2.72), q(0.1, 2.8, 2.77), q(0.78, 3.06, 2.68)], 0.09 * s, 4)
    mascara(m, g, *q(0.0, 4.35, 0.2), 1.72 * s, 1.6 * s, 1.5 * s, [(-0.58, 0.8), (0.58, 0.8)], olha=(-0.1, -0.1), sobe=0.38, alt=0.46, gordo=1.0)
    # a peruca de rei: repartida no meio, os cachos descendo até o peito e, atrás, o rabicho com laço preto (quem volta vê)
    for l in (-1, 1):
        for a0, b0, c0, ru, rv, rw in ((0.82, 6.3, 0.0, 1.0, 0.95, 1.25), (1.72, 5.4, 0.1, 0.72, 0.76, 0.95), (2.12, 4.4, 0.25, 0.74, 0.7, 0.86),
                                       (2.28, 3.4, 0.4, 0.78, 0.7, 0.86), (2.24, 2.42, 0.6, 0.74, 0.68, 0.8)):
            b(g, WHITE, a0 * l, b0, c0, ru, rv, rw, 0, 8, 5)
    b(g, WHITE, 0.0, 4.3, -0.95, 1.9, 2.0, 0.95, 0, 9, 5)
    b(g, WHITE, 0.0, 2.0, -1.95, 0.5, 1.2, 0.42, 0, 6, 4)
    for l in (-1, 1):
        chapa(m, g, INK, [(0.0, -0.14 * s), (0.95 * s * l, -0.55 * s), (0.95 * s * l, 0.55 * s), (0.0, 0.14 * s)][::l], w - 2.3 * s, w - 2.05 * s, 0.0, q(0.0, 3.35)[:2], 0, costas=True)
    inclina(m, g, q(0.0, 3.2, 0.3), G(0, -14, 14))
    # o babado de renda, em dois leques
    for larg, topo, pe, w0 in ((1.05, 2.45, 0.95, 1.6), (0.8, 2.5, 1.45, 1.85)):
        pts = [(-0.3, topo), (0.3, topo)]
        for k in range(9):  # a barra em ondas
            t = 1.0 - k / 4.0
            pts.append((larg * t, pe + (0.0 if k % 2 else 0.26) + 0.22 * t * t))
        chapa(m, "Babado", WHITE, [(x * s, y * s) for x, y in pts[::-1]], w + w0 * s, w + (w0 + 0.2) * s, 0.0, q(0.1, 0.0)[:2], -4, costas=True)


def arco_nobre():
    m = lp.Model("ArcoNobre", limit=ARCH_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.separate("NomePt")
    m.separate("NomeEn")
    coluna(m, -1)
    coluna(m, 1)
    # o quadro de museu, meio torto na parede: a moldura em três degraus, o veludo e, atrás, a tela crua com o chassi de madeira
    gu, gv, gg, larg, alt = 0.0, 18.3, -2.0, 38.0, 11.2

    def anel(cor, label, fora, dentro, w0, w1, bisel=0.0):
        a, b = regua(larg + fora, alt + fora, 0.5, 1), regua(larg + dentro, alt + dentro, 0.3, 1)
        L.junta(m, label, cor, L.shape_chapa, L.OLHA_X @ lp.place((gu, gv, 0), (0, 0, gg)), "", parte=[a, b[::-1]], w0=w0, w1=w1, bisel=bisel, costas=True)

    anel(OURO_E, "Ouro", 0.0, -2.0, 0.2, 1.15, 0.12)
    anel(OURO, "Ouro", -0.7, -2.4, 0.9, 1.75, 0.22)
    anel(OURO_L, "Ouro", -2.3, -2.9, 0.8, 1.25, 0.0)
    chapa(m, "Veludo", VELUDO, regua(larg - 2.4, alt - 2.4), 0.7, 0.95, 0.0, (gu, gv), gg)
    chapa(m, "Tela", C(238, 222, 190), regua(larg - 0.8, alt - 0.8), 0.24, 0.5, 0.0, (gu, gv), gg, costas=True)
    a = math.radians(gg)
    for x, y in ((-1, -1), (-1, 1), (1, -1), (1, 1)):  # os cantos de folha dourada
        cx, cy = x * (larg / 2 - 0.9), y * (alt / 2 - 0.9)
        cu, cv = gu + cx * math.cos(a) - cy * math.sin(a), gv + cx * math.sin(a) + cy * math.cos(a)
        bola(m, "Ouro", OURO, cu, cv, 1.55, 1.15, 1.15, 0.8, 0, 8, 3)
        for g, l in ((0, 2.1), (90, 1.9), (45, 1.4)):
            t = math.radians(g)
            du, dv = -x * math.cos(t) * l, -y * math.sin(t) * l
            bola(m, "Ouro", OURO_L if g == 45 else OURO, cu + du, cv + dv, 1.6, l * 0.62, 0.52, 0.42, (g if x * y > 0 else -g), 6, 3)
    # o nome em ouro
    for lingua, texto, tam, espaco in (("Pt", "BAIRRO NOBRE", 5.0, 1.03), ("En", "UPTOWN", 5.9, 1.09)):
        letras = L.escreve(texto, "AbrilFatface-Regular", tam, largura=33.2, tol=0.011, espaco=espaco)
        lugar = L.OLHA_X @ lp.place((gu, gv - 0.1, 0), (0, 0, gg))
        L.corpo(m, "Nome" + lingua, letras, OURO, 0.95, 0.95, bisel=0.2, lado=OURO_E, escorre=(0.12, -0.24), lugar=lugar)
    # as correntes de ouro até as colunas
    for l in (-1, 1):
        for v0, v1 in ((18.9, 22.4), (17.4, 14.6)):
            p0, p1 = (24.4 * l, v0, 0.6), (18.6 * l, v1 + 18.6 * l * math.sin(a), 0.6)
            for k in range(6):
                t = (k + 0.5) / 6
                x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t - 2.0 * t * (1 - t)
                g = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
                bola(m, "Corrente", OURO if k % 2 else OURO_E, x, y, 0.6, 0.62, 0.36, 0.3, g, 5, 3)
    # o 5 no medalhão coroado
    mu, mv = -1.2, 25.0
    m.lathe("Ouro", OURO, [(2.75, 0.9), (2.75, 1.5), (2.3, 1.75), (2.05, 1.55)], pos=P(mu, mv, 0), rot=(0, 0, 90), segments=18)
    m.lathe("Ouro", OURO_E, [(0.0, 0.7), (2.7, 0.9)][::-1], pos=P(mu, mv, 0), rot=(0, 0, 90), segments=18)
    m.lathe("Veludo", VELUDO, [(2.2, 1.4), (0.0, 1.45)], pos=P(mu, mv, 0), rot=(0, 0, 90), segments=18)
    cinco = L.escreve("5", "AbrilFatface-Regular", 3.1, tol=0.012)
    L.corpo(m, "Cinco", cinco, OURO_L, 1.45, 0.55, bisel=0.14, lado=OURO_E, escorre=(0.08, -0.16), lugar=L.OLHA_X @ lp.place((mu, mv, 0), (0, 0, -3)))
    coroa(m, mu, mv + 2.55, 1.2, 1.7, -4)
    capivara(m, 11.4, 23.3, 0.7, 1.36)
    plaquinha(m)
    une(m, ("96A0B0", "A0AABE"))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- NOVAS ZONAS: o tapume
CONE_L, ZEBRA, CIMENTO = C(255, 122, 36), C(255, 204, 40), C(178, 182, 194)
TATU, TATU_E, TATU_R = C(176, 136, 112), C(134, 98, 84), C(236, 196, 172)


def andaime(m, lado):
    """O andaime torto no lugar do pilar, com a lâmpada de obra em cima."""
    a, b = 23.3 * lado, 27.0 * lado
    for u in (a, b):
        tubo(m, "Andaime", ZEBRA, [(u, 0.3, 0), (u + 0.3 * lado, 23.0 + (1.5 if u == b else 0), 0)], 0.34, 7, 0)
        caixa(m, "Pe", CIMENTO, u, 0.3, 0, 1.7, 0.6, 1.7, 0, 0.1)
    for v in (1.6, 8.2, 14.8, 21.4):
        tubo(m, "Andaime", ZEBRA, [(a - 0.5 * lado, v, 0.2), (b + 0.6 * lado, v + 0.2, 0.2)], 0.22, 5, 0)
    for v in (1.6, 8.2, 14.8):
        tubo(m, "Andaime", STEEL, [(a, v + 0.2, -0.2), (b + 0.2 * lado, v + 6.4, -0.2)], 0.16, 5, 0)
    bola(m, "Aviso", RED, b + 0.3 * lado, 25.1, 0, 0.7, 0.8, 0.7, 0, 9, 6, NEON)


def tatu(m, u, v, w, s):
    """O tatu mascarado espiando por cima do tapume, com o cone da obra de chapéu: é ele que está levando a rua embora. A cabeça (Tatu)
    balança."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    def b(label, color, a, bb, c, ru, rv, rw, giro=0.0, seg=10, rings=6):
        bola(m, label, color, *q(a, bb, c), ru * s, rv * s, rw * s, giro, seg, rings)

    # o casco em cintas, atrás do tapume, e as patas na beirada
    for k, (r, cor) in enumerate(((3.35, TATU), (3.0, TATU_E), (2.6, TATU), (2.15, TATU_E))):
        b("Casco", cor, 0.0, 1.25 - 0.16 * k, -1.9 + 0.42 * k, r, r * 1.02, 0.62, 0, 16, 6)
    for l in (-1, 1):
        b("Pata", TATU_R, 1.75 * l, 0.15, 0.55, 0.62, 0.5, 0.62, 0, 8, 5)
        for k in (-1, 0, 1):
            tubo(m, "Unha", CREAM, [q(1.75 * l + 0.34 * k, 0.05, 1.0), q(1.75 * l + 0.36 * k, -0.6, 1.12)], [0.17 * s, 0.05 * s], 5, 1)
    m.spin("Tatu", P(*q(0.0, 0.6, 0.0)), P(1, 0, 0))
    g = "Tatu"
    b(g, TATU_R, 0.0, 1.75, 0.1, 1.45, 1.35, 1.3, 0, 13, 8)
    tubo(m, g, TATU_R, [q(0.0, 1.3, 0.8), q(0.0, 0.8, 2.0), q(0.0, 0.5, 3.0)], [0.86 * s, 0.55 * s, 0.34 * s], 9, 2)
    b(g, TATU_E, 0.0, 0.5, 3.34, 0.36, 0.3, 0.24, 0, 8, 5)
    tubo(m, g, INK, [q(-0.5, 0.42, 2.2), q(0.0, 0.16, 2.6), q(0.5, 0.42, 2.2)], 0.08 * s, 4)
    # a testa de casco e as orelhas compridas
    b(g, TATU, 0.0, 2.55, -0.05, 1.42, 0.95, 1.3, 0, 12, 6)
    for l in (-1, 1):
        b(g, TATU_E, 1.35 * l, 3.0, -0.35, 0.4, 1.0, 0.3, -26 * l, 8, 5)
        b(g, TATU_R, 1.38 * l, 3.0, -0.13, 0.22, 0.7, 0.16, -26 * l, 7, 4)
    mascara(m, g, *q(0.0, 1.75, 0.1), 1.45 * s, 1.35 * s, 1.3 * s, [(-0.5, 0.86), (0.5, 0.86)], olha=(-0.1, -0.1), sobe=0.34, alt=0.46, gordo=1.1, no=-1)
    # o cone de chapéu
    cu, cv, cw = q(0.1, 3.05, -0.1)
    m.box(g, CONE_L, (2.5 * s, 0.24 * s, 2.5 * s), pos=P(cu, cv, cw), rot=G(-9), bevel=0.1 * s)
    r = lambda y: (1.0 - 0.27 * y) * s  # noqa: E731
    for y0, y1, cor in ((0.1, 0.95, CONE_L), (0.95, 1.6, WHITE), (1.6, 2.3, CONE_L), (2.3, 2.75, WHITE), (2.75, 3.15, CONE_L)):
        m.lathe(g, cor, [(r(y0), y0 * s), (r(y1), y1 * s)] + ([(0.0, y1 * s)] if y1 > 3 else []), pos=P(cu, cv, cw), rot=G(-9), segments=12)
    inclina(m, g, q(0.0, 0.6, 0.0), G(0, -12, 12))


# as folhas do tapume: (largura, topo, cor, tipo)
FOLHAS = [(5.2, 20.6, C(196, 146, 92), "tabua"), (4.8, 22.4, C(64, 150, 176), "porta"), (5.4, 19.8, C(222, 176, 112), "tabua"), (4.6, 21.6, C(150, 160, 178), "telha"),
          (5.2, 23.0, C(206, 92, 78), "tabua"), (4.8, 20.4, C(222, 176, 112), "tabua"), (5.0, 21.8, C(98, 168, 112), "porta"), (4.8, 20.2, C(196, 146, 92), "tabua")]


def arco_obra():
    m = lp.Model("ArcoObra", limit=ARCH_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.separate("NomePt")
    m.separate("NomeEn")
    andaime(m, -1)
    andaime(m, 1)
    for v in (9.0, 19.0):  # as travessas de andaime a andaime
        tubo(m, "Andaime", STEEL, [(-23.6, v, -0.35), (23.6, v + 0.3, -0.35)], 0.24, 6)
    u = -sum(f[0] for f in FOLHAS) / 2
    for i, (larg, topo, cor, tipo) in enumerate(FOLHAS):
        c, giro = u + larg / 2, 1.3 * (-1) ** i
        pe = 6.9 + 0.35 * ((i * 5) % 3)
        meio, alt = (pe + topo) / 2, topo - pe
        if tipo == "tabua":
            t = larg / 2
            pts = [(-t, -alt / 2), (t, -alt / 2 + 0.2), (t, alt / 2 - 0.5), (t * 0.3, alt / 2 + 0.3), (-t * 0.35, alt / 2 - 0.25), (-t, alt / 2)]
            chapa(m, "Folha", cor, [(x * 0.97, y) for x, y in pts], -0.1, 0.32, 0.06, (c, meio), giro, costas=True)
            chapa(m, "Fresta", WOOD_D, [(-0.09, -alt / 2 + 0.4), (0.09, -alt / 2 + 0.4), (0.09, alt / 2 - 0.6), (-0.09, alt / 2 - 0.6)], 0.33, 0.35, 0.0, (c, meio), giro)
        elif tipo == "telha":
            for k in range(6):
                tubo(m, "Folha", cor, [(c + (k - 2.5) * larg / 6, pe, 0.05), (c + (k - 2.5) * larg / 6 - 0.3, topo, 0.05)], larg / 11, 6)
        else:  # uma porta velha
            caixa(m, "Folha", cor, c, meio, 0.12, larg * 0.95, alt, 0.44, giro, 0.08)
            for dv in (-0.24, 0.24):
                caixa(m, "Almofada", tuple(x * 0.8 for x in cor) if isinstance(cor, tuple) else cor, c, meio + dv * alt, 0.36, larg * 0.62, alt * 0.36, 0.12, giro, 0.05)
            bola(m, "Macaneta", OURO, c + larg * 0.36, meio - 0.4, 0.62, 0.3, 0.3, 0.3, 0, 8, 5)
        u += larg
    # o nome em letra de pedreiro: gorda, cada uma de um tamanho, laranja e amarela de obra
    for lingua, linhas in (("Pt", (("NOVAS", 6.3, 18.3, 26.5), ("ZONAS", 6.0, 13.0, 25.0))), ("En", (("NEW", 5.8, 18.7, 21.0), ("ZONES", 6.0, 13.0, 25.5)))):
        for j, (texto, tam, v, largura) in enumerate(linhas):
            letras = L.escreve(texto, "TitanOne-Regular", tam, largura=largura, tol=0.011, pulo=lambda i: (0.2 * (-1) ** i, 2.5 * (-1) ** i))
            lugar = L.OLHA_X @ lp.place((-1.6 + 1.6 * j, v, 0.08 * j), (0, 0, 2.0 - 3.2 * j))  # (a de baixo um tico na frente: onde se tocam não pisca)
            L.contorno(m, "Nome" + lingua, letras, 0.42, NAVY, 0.45, 0.8, lugar=lugar, tol=0.07)
            L.corpo(m, "Nome" + lingua, letras, None, 0.78, 0.95, bisel=0.24, lado=WHITE, escorre=(0.16, -0.24), lugar=lugar,
                    pinta=lambda i, c, j=j, lingua=lingua: ("Nome" + lingua, (CONE_L, ZEBRA)[(i + j) % 2], ""))
    tabua(m, "TabuaTexto", CREAM, -3.6, 8.35, 0.85, 27.5, 3.1, 0.4, 1.0, ((0.0, 0.4, 0.1), (0.3, 0.0, 0.2)))
    for l in (-1, 1):
        prego(m, STEEL, -3.6 + 12.6 * l, 8.35 + 0.22 * l, 1.3, 0.24)
    # a lata de tinta virada em cima do tapume
    m.lathe("Lata", STEEL, [(0.0, 0.0), (1.0, 0.0), (1.0, 2.1), (0.92, 2.1), (0.9, 1.5), (0.0, 1.5)], pos=P(-14.2, 23.4, 0.3), rot=G(68), segments=12)
    tubo(m, "Tinta", CONE_L, curva([(-15.9, 23.6, 0.5), (-16.4, 22.6, 0.6), (-16.3, 20.6, 0.62), (-16.5, 18.6, 0.6)], 2), [0.62, 0.55, 0.5, 0.45, 0.42, 0.4, 0.62], 7, 2)
    tatu(m, 12.4, 21.7, 0.4, 1.4)
    plaquinha(m)
    # o café do pedreiro, pendurado no prego
    m.lathe("Caneca", WHITE, [(0.0, 0.0), (0.62, 0.0), (0.72, 1.3), (0.62, 1.3), (0.55, 0.9)], pos=P(21.7, 9.2, 1.2), rot=G(-12), segments=10)
    m.torus("Caneca", WHITE, 0.4, 0.12, pos=P(22.5, 9.75, 1.2), rot=(90, 0, 90), segments=8, tube_segments=4)
    une(m, ("96A0B2", "96A0B0"), ("FFC83A", "FFCC28"), ("7A5034", "866254"))
    m.pivot()
    return m


MODELS = [arco_bairro, arco_praia, arco_deserto, arco_neon, arco_nobre, arco_obra]


def build():
    return [f() for f in MODELS]


if __name__ == "__main__":
    lp.run(build)
