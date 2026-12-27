"""A DISPUTA da avenida: a coroa de quem tem a base, o gato da máquina de dinheiro e o tênis de ouro da esteira. Quem usa é a tela de cada um
(CrownFX, TapFX e ShoeFX); sem os modelos, o jogo monta uma versão em peças redondas, nas mesmas medidas.

  CoroaAvenida  a coroa em cima do telhado. A origem é o meio do pé dela, a frente é -Z (a outra máscara olha para trás: girando, ela sempre olha
                para alguém). Um aro gordo com a onda do calçadão, seis pontas com bola, pedras, o forro fofo e a máscara de ladrão. Rótulos: Ouro,
                Bola, Onda, Pedra, Forro, Mascara, Olho.
  CoroaCabeca   a mesma, pequena e com menos lados, para a cabeça de quem está com ela. A origem é o meio do pé, a frente é -Z.

Rodar: python3 avenida/art/blender/build_all.py Disputa"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

import LojinhasKit as k  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, shape_figura  # noqa: E402

TAU = 2 * math.pi

OURO, OURO_CLARO, OURO_FUNDO = C("FFC22E"), C("FFE07A"), C("E0901C")
CREME, NOITE, BRANCO = C("FFF6E2"), C("181E3E"), C("FFFFFF")
VELUDO, VELUDO2 = C("C8264A"), C("8E1A38")
RUBI, SAFIRA, ESMERALDA = (C("E8304A"), C("FF8E98")), (C("2F7FF0"), C("96CCFF")), (C("1FB866"), C("94F0BC"))  # o corpo e a mesa da pedra


# ------------------------------------------------------------------------------------------------------------------------------- a coroa

PONTAS = 6
VALE, PICO = 3.75, 7.35  # a altura da parede entre as pontas e na ponta
RAIO, ABRE = 4.75, 0.17  # o raio de fora em cima do aro, e quanto ele abre por stud para cima


def fora(y):
    return RAIO + ABRE * (y - 1.6)


def volta_da_beira(por_lado, pontas=PONTAS, vale=VALE, pico=PICO, raio=5.3):
    """A beirada das pontas, numa volta: (ângulo, altura). A curva desce de cada ponta e fica redonda no vale; cada pedacinho dela vira o mesmo tanto,
    então as retas são compridas e as curvas são lisas."""
    meia = math.pi / pontas  # da ponta ao vale
    fim = math.atan(2 * (pico - vale) / (meia * raio))
    lado = [math.tan(fim * (1 - i / por_lado)) / math.tan(fim) for i in range(por_lado + 1)]  # 1 na ponta, 0 no vale
    out = []
    for p in range(pontas):
        meio = p * TAU / pontas
        out += [(meio + (1 - s) * meia, vale + (pico - vale) * s * s) for s in lado[:-1]]
        out += [(meio + (1 + s) * meia, vale + (pico - vale) * s * s) for s in lado[:0:-1]]
    return out


def ponto(a, r, y):
    """O ponto a `a` radianos da frente (-Z), para o lado do +X."""
    return (r * math.sin(a), y, -r * math.cos(a))


def tira(bm, linhas, fecha=True, avesso=False):
    """A pele entre linhas de pontos seguidas (cada uma de baixo para cima, andando para o +X quando se olha de fora)."""
    vs = [[bm.verts.new(p) for p in linha] for linha in linhas]
    for i in range(len(vs) if fecha else len(vs) - 1):
        p, q = vs[i], vs[(i + 1) % len(vs)]
        for j in range(len(p) - 1):
            face = (p[j], p[j + 1], q[j + 1], q[j])
            bm.faces.new(face[::-1] if avesso else face)  # o Roblox só mostra o lado de fora de cada face
    bm.normal_update()
    return vs


def debrum(bm, pontos, r, de, ate, lados):
    """O rolinho em cima da beirada: só a parte que se vê, do ângulo `de` ao `ate` (graus; 0 = para fora, 90 = para cima)."""
    n = len(pontos)
    ps = [Vector(p) for p in pontos]
    linhas = []
    for i in range(n):
        t = (ps[(i + 1) % n] - ps[i - 1]).normalized()
        saida = Vector((ps[i].x, 0, ps[i].z)).normalized()
        cima = t.cross(saida).normalized()
        cima = -cima if cima.y < 0 else cima
        saida = (saida - t * saida.dot(t)).normalized()
        giros = [math.radians(de + (ate - de) * j / lados) for j in range(lados + 1)]
        linhas.append([tuple(ps[i] + r * (math.cos(g) * saida + math.sin(g) * cima)) for g in giros])
    tira(bm, linhas)


def onda(bm, raio, y, alta, balanco, vezes, passos):
    """A onda do calçadão, colada na faixa clara do aro."""
    n = vezes * passos
    tira(bm, [[ponto(TAU * i / n, raio, y + balanco * math.sin(TAU * i / passos) + s * alta / 2) for s in (-1, 1)] for i in range(n)])


COLUNAS = (0, 0.1, 0.21, 0.34, 0.5, 0.67, 0.82, 0.93, 1)  # onde a máscara tem uma coluna de pontos: mais no nariz e nas pontas, que são redondas


def shape_mascara(bm, raio, y, meia, alta, alto, colunas=COLUNAS, enterra=0.14):
    """A máscara de ladrão na volta da coroa: pontas redondas um pouco para cima, apertada no nariz e fofa no meio. A beirada entra `enterra` na parede:
    de nenhum lado se vê uma fresta."""
    linhas, e = [], meia / 3.45  # e = o tamanho dela perto da grande
    for s in [-c for c in colunas[:0:-1]] + list(colunas):
        a = s * meia / raio
        h = alta * math.sqrt(max(0.0, 1 - abs(s) ** 3.4)) * (1 - 0.32 * math.exp(-(s / 0.24) ** 2))
        c = y + e * (0.4 * s * s - 0.1 * math.exp(-(s / 0.26) ** 2))
        fofo = alto * (0.35 + 0.65 * math.sqrt(max(0.0, 1 - abs(s) ** 6)))
        linhas.append([ponto(a, raio + f, c + v * h) for v, f in ((-1, -enterra), (-0.9, 0.62 * fofo), (0, fofo), (0.9, 0.62 * fofo), (1, -enterra))])
    tira(bm, linhas, fecha=False)


def almofada(bm, raio, y, alto, gomos, por_gomo, niveis):
    """O forro fofo, em gomos, que se vê no vão das pontas."""
    n = gomos * por_gomo
    linhas = []
    for i in range(n):
        a = TAU * i / n
        fofo = 1 - 0.09 * abs(math.cos(gomos * a / 2)) ** 3
        linhas.append([ponto(a, raio * math.cos(j / niveis * math.pi / 2) * fofo, y + alto * math.sin(j / niveis * math.pi / 2)) for j in range(niveis)])
    vs = tira(bm, linhas)
    pico = bm.verts.new((0, y + alto, 0))
    for i in range(n):
        bm.faces.new((vs[i][-1], pico, vs[(i + 1) % n][-1]))
    bm.normal_update()


def pedra(q, cor, a, y, r, oval=1.25, seg=8):
    """Uma pedra lapidada na parede: o engaste de ouro, o corpo e a mesa clara de cima."""
    g = Q(q, ponto(a, fora(y), y), (0, -math.degrees(a), 0))
    g.aberta("Ouro", OURO_CLARO, k.shape_torno, rot=(-90, 0, 0), scale=(1, 1, oval), perfil=[(r * 1.42, -0.1), (r * 1.34, 0.2), (r * 1.0, 0.26)], seg=seg, topo=False)
    corpo = [(r * 1.04, 0.16), (r * 0.62, 0.5)]
    g.aberta("Pedra", cor[0], k.shape_torno, rot=(-90, 0, 0), scale=(1, 1, oval), perfil=corpo, seg=seg, topo=False)
    g.aberta("Pedra", cor[1], k.shape_torno, rot=(-90, 0, 0), scale=(1, 1, oval), perfil=[(r * 0.62, 0.5), (0, 0.52)], seg=seg)
    lugar = g.at @ lp.place((0, 0, 0), (-90, 0, 0), (1, 1, oval))
    q.m.duro([lugar @ Vector((rr * math.cos(TAU * i / seg), h, -rr * math.sin(TAU * i / seg))) for rr, h in corpo for i in range(seg)])


def olho(q, lado, r):
    """Um olho branco com a pálpebra caída para o nariz (a cara de quem está aprontando). lado: -1 ou 1, de que lado do nariz."""

    def corta(pontos, folga):
        return [(x, min(y, r * (0.4 + folga) + 0.34 * x * lado)) for x, y in pontos]

    n = 14
    branco = corta([(r * 1.08 * math.cos(TAU * i / n), r * 0.94 * math.sin(TAU * i / n)) for i in range(n)], 0)
    q.aberta("Olho", BRANCO, shape_figura, pontos=branco, alto=0.12)
    px, py, pr = -lado * r * 0.2, -r * 0.1, r * 0.56
    preto = corta([(px + pr * math.cos(TAU * i / 10), py + pr * 1.08 * math.sin(TAU * i / 10)) for i in range(10)], -0.07)
    meio = (sum(p[0] for p in preto) / 10, sum(p[1] for p in preto) / 10)
    q.aberta("Mascara", NOITE, shape_figura, pos=(*meio, -0.1), pontos=[(x - meio[0], y - meio[1]) for x, y in preto], alto=0.08)
    q.aberta("Olho", BRANCO, shape_figura, pos=(px + r * 0.17, py + r * 0.14, -0.17), pontos=[(r * 0.17 * math.cos(TAU * i / 6), r * 0.17 * math.sin(TAU * i / 6)) for i in range(6)], alto=0.04, beira=False)


def cara(q, a):
    """A máscara com os dois olhos, no ângulo `a` da volta."""
    raio, y = fora(3.35) + 0.06, 3.36
    g = Q(q, (0, 0, 0), (0, -math.degrees(a), 0))
    g.aberta("Mascara", NOITE, shape_mascara, raio=raio, y=y, meia=3.45, alta=1.24, alto=0.46)
    for s in (-1, 1):
        b = s * 1.42 / raio
        olho(Q(g, ponto(b, raio + 0.4, y + 0.02), (0, -math.degrees(b), 0)), s, 0.8)


def bola(q, a, r, y, tamanho, seg=12, de=-68, niveis=5):
    """A bola da ponta. O fundinho dela é chato: ninguém o vê, com a ponta da coroa na frente."""
    x, _, z = ponto(a, r, 0)
    perfil = [(tamanho * math.cos(math.radians(de + (90 - de) * i / niveis)), tamanho * math.sin(math.radians(de + (90 - de) * i / niveis))) for i in range(niveis)]
    q.aberta("Bola", OURO_CLARO, k.shape_torno, pos=(x, y, z), perfil=perfil + [(0, tamanho)], seg=seg, base=True)


def coroa():
    m = Peca("CoroaAvenida", 3000, view=(0.35, 0.12, -1.3))
    q = Q(m)
    n = 32
    # o aro: o rolo de baixo, a faixa funda e o rolo de cima
    q.aberta("Ouro", OURO, k.shape_torno, perfil=[(4.15, 0.45), (4.55, 0.02), (5.1, 0.1), (5.28, 0.5), (4.94, 0.9)], seg=n, topo=False)
    q.aberta("Onda", CREME, k.shape_torno, perfil=[(4.96, 0.8), (4.96, 2.36)], seg=n, topo=False)
    q.aberta("Ouro", OURO, k.shape_torno, perfil=[(4.94, 2.26), (5.2, 2.4), (5.26, 2.74), (4.9, 3.02)], seg=n, topo=False)
    q.aberta("Onda", NOITE, onda, raio=5.01, y=1.57, alta=0.66, balanco=0.36, vezes=9, passos=10)
    q.aberta("Forro", VELUDO2, k.shape_torno, pos=(0, 0.46, 0), rot=(180, 0, 0), perfil=[(4.3, 0), (0, -0.7)], seg=12)  # o fundo, que se vê do chão
    # as pontas, com a beirada roliça
    volta = volta_da_beira(5)
    q.aberta("Ouro", OURO, tira, linhas=[[ponto(a, fora(2.7), 2.7), ponto(a, fora(y), y)] for a, y in volta])
    q.aberta("Ouro", OURO_FUNDO, tira, linhas=[[ponto(a, fora(2.7) - 0.42, 2.7), ponto(a, fora(y) - 0.42, y)] for a, y in volta], avesso=True)
    q.aberta("Ouro", OURO_CLARO, debrum, pontos=[ponto(a, fora(y) - 0.21, y) for a, y in volta], r=0.34, de=-35, ate=215, lados=3)
    for p in range(PONTAS):
        a = TAU * p / PONTAS
        bola(q, a, fora(PICO) - 0.2, PICO + 0.62, 0.86)
        if p in (0, 3):
            pedra(q, RUBI, a, 5.5, 0.44, 1.25)
        else:
            pedra(q, SAFIRA if p % 2 else ESMERALDA, a, 4.55, 0.68, 1.25)
    q.aberta("Forro", VELUDO, almofada, raio=4.55, y=2.8, alto=2.4, gomos=6, por_gomo=3, niveis=3)
    cara(q, 0.0)
    cara(q, math.pi)
    return m


def coroinha():
    """A da cabeça: 1,7 de diâmetro. O aro com a faixa preta e branca, cinco pontas e uma mascarazinha de broche."""
    m = Peca("CoroaCabeca", 1000, view=(0.35, 0.3, -1.3))
    q = Q(m)
    n = 16
    q.aberta("Ouro", OURO, k.shape_torno, perfil=[(0.7, 0.05), (0.79, 0.0), (0.86, 0.08), (0.8, 0.17)], seg=n, topo=False)
    q.aberta("Onda", CREME, k.shape_torno, perfil=[(0.8, 0.14), (0.8, 0.36)], seg=n, topo=False)
    q.aberta("Onda", NOITE, onda, raio=0.822, y=0.25, alta=0.095, balanco=0.045, vezes=8, passos=5)
    q.aberta("Ouro", OURO, k.shape_torno, perfil=[(0.79, 0.34), (0.86, 0.4), (0.8, 0.5)], seg=n, topo=False)

    def larga(y):
        return 0.79 + 0.14 * (y - 0.4)

    volta = volta_da_beira(3, 5, 0.56, 1.1, 0.85)
    q.aberta("Ouro", OURO, tira, linhas=[[ponto(a, larga(0.42), 0.42), ponto(a, larga(y), y)] for a, y in volta])
    q.aberta("Ouro", OURO_FUNDO, tira, linhas=[[ponto(a, larga(0.2) - 0.07, 0.2), ponto(a, larga(y) - 0.07, y)] for a, y in volta], avesso=True)
    q.aberta("Ouro", OURO_CLARO, debrum, pontos=[ponto(a, larga(y) - 0.035, y) for a, y in volta], r=0.062, de=-42, ate=222, lados=2)
    for p in range(5):
        a = TAU * p / 5
        bola(q, a, larga(1.1) - 0.03, 1.2, 0.155, seg=8, de=-60, niveis=3)
        if p:
            g = Q(q, ponto(a, larga(0.66), 0.68), (0, -math.degrees(a), 0))
            g.aberta("Pedra", (RUBI, SAFIRA)[p % 2][0], k.shape_torno, rot=(-90, 0, 0), scale=(1, 1, 1.25), perfil=[(0.12, -0.04), (0.075, 0.06), (0, 0.065)], seg=7)
    q.aberta("Forro", VELUDO, k.shape_torno, perfil=[(0.7, 0.3), (0.5, 0.56), (0, 0.66)], seg=10)
    q.aberta("Forro", VELUDO2, k.shape_torno, pos=(0, 0.06, 0), rot=(180, 0, 0), perfil=[(0.75, 0), (0, -0.12)], seg=16)  # o fundo: de baixo, em volta da cabeça, se vê
    g = Q(q, (0, 0, 0))
    g.aberta("Mascara", NOITE, shape_mascara, raio=larga(0.64) + 0.01, y=0.63, meia=0.46, alta=0.165, alto=0.06, colunas=(0, 0.18, 0.42, 0.7, 0.9, 1), enterra=0.07)
    for s in (-1, 1):
        b = s * 0.19 / 0.82
        o = Q(g, ponto(b, larga(0.64) + 0.068, 0.632), (0, -math.degrees(b), 0))
        o.aberta("Olho", BRANCO, shape_figura, pontos=[(0.1 * math.cos(TAU * i / 8), min(0.085 * math.sin(TAU * i / 8), 0.036 + 0.034 * math.cos(TAU * i / 8) * s)) for i in range(8)], alto=0.012, beira=False)
    return m


def build():
    return [coroa(), coroinha()]


if __name__ == "__main__":
    lp.run(build)
