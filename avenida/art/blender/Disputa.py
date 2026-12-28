"""A DISPUTA da avenida: a coroa de quem tem a base, o gato da máquina de dinheiro e o tênis de ouro da esteira. Quem usa é a tela de cada um
(CrownFX, TapFX e ShoeFX); sem os modelos, o jogo monta uma versão em peças redondas, nas mesmas medidas.

  CoroaAvenida  a coroa em cima do telhado. A origem é o meio do pé dela, a frente é -Z (a outra máscara olha para trás: girando, ela sempre olha
                para alguém). Um aro gordo com a onda do calçadão, seis pontas com bola, pedras, o forro fofo e a máscara de ladrão. Rótulos: Ouro,
                Bola, Onda, Pedra, Forro, Mascara, Olho.
  CoroaCabeca   a mesma, pequena e com menos lados, para a cabeça de quem está com ela. A origem é o meio do pé, a frente é -Z.
  GatoMaquina   o personagem do gato: um gatinho de lata, de corda, com máscara de ladrão. Os olhos são dois faróis, as presas são os pinos de uma tomada
                e o rabo é um fio de extensão. Em pé no chão, a frente é -Z. Cada parte que se mexe é um rótulo: Corpo, Cabeca, Queixo, Pisca (os olhos
                fechados: fica escondido), PataFE, PataFD, PataTE, PataTD (frente e trás, esquerda e direita), Rabo e Chave. As juntas moram no
                Config.TapLook.Cat.
  CaixaGato     a caixa de luz da parede em que ele se esconde, com o buraco redondo na porta. A origem é o meio das costas (a parede), a frente é -Z.
                Rótulos: Caixa, Fundo e Porta (gira em pé na dobradiça, do lado +X).
  PataGato      a patinha na parede de quem pôs o gato, por onde o fio entra. A origem é o meio das costas, a frente é -Z. Rótulo: Pata.
  TenisAsa      o tênis de ouro de cano alto, com asas, em cima da esteira de quem corre mais. A origem é o meio da sola, o bico é -Z. Rótulos: Tenis,
                AsaE e AsaD (batem no eixo Z, na junta: Config.ShoeLook.Wing).
  PegadaOuro    a pegada que o dono dele deixa no chão. A origem é o meio dela, no chão, o bico é -Z. Rótulo: Pegada.
  NotaFio       a notinha que corre dentro do fio: ele incha onde ela passa. A origem é o meio do fio, que anda no Z. Rótulo: Nota.

Rodar: python3 avenida/art/blender/build_all.py Disputa"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector, geometry  # noqa: E402

import LojinhasKit as k  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Bichos import bola as ovo, lamina, membro  # noqa: E402
from Caes import casco, deitada, em_pe, pele  # noqa: E402
from Malas import Peca, Q, shape_aneis, shape_figura  # noqa: E402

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


# ------------------------------------------------------------------------------------------------------------------ o gato da máquina de dinheiro

LATA, LATA2 = C("FFE9C4"), C("F2D7A6")  # o esmalte creme, de fogão antigo
LARANJA = C("FF7A1A")  # o fio de extensão, e as listras
ACO, ACO2 = C("C6CAD2"), C("858B99")
LUZ, ROSA, BOCA = C("8BF060"), C("FF7F96"), C("7A1730")
AMARELO, COBRE = C("FFD23A"), C("D0702E")

CAB, CABH = (0, 1.52, -0.66), (0.76, 0.57, 0.58)  # a cabeça: o meio e os meios-eixos


def na_cabeca(lon, lat, f=0.0):
    """O ponto da cabeça a `lon` graus para o +X e `lat` graus para cima de quem olha de frente, `f` para fora; e para onde a casca olha ali."""
    a, b = math.radians(lon), math.radians(lat)
    d = Vector((math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b)))
    n = Vector((d.x / CABH[0], d.y / CABH[1], d.z / CABH[2])).normalized()
    return Vector(CAB) + Vector((d.x * CABH[0], d.y * CABH[1], d.z * CABH[2])) + n * f, n


def virado(q, p, n, giro=0.0):
    """Um Q com a origem em p e a frente (-Z) olhando para n, com o Y o mais para cima que der."""
    z = -Vector(n).normalized()
    y = (Vector((0, 1, 0)) - z * z.y).normalized() if abs(z.y) < 0.98 else Vector((0, 0, 1))
    x = y.cross(z).normalized()
    y = z.cross(x)
    g = Q(q)
    g.at = q.at @ Matrix(((x.x, y.x, z.x, p[0]), (x.y, y.y, z.y, p[1]), (x.z, y.z, z.z, p[2]), (0, 0, 0, 1))) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    return g


def pinta(bm, arvore, olho, para, cima, desenho, fora, passo):
    """Um desenho pintado numa casca redonda: o contorno (x para a direita, y para cima, de quem olha de `olho` para `para`) vira triângulos de até `passo`,
    e cada ponto cai na casca, `fora` por cima dela."""
    para = Vector(para).normalized()
    cima = (Vector(cima) - para * Vector(cima).dot(para)).normalized()
    lado = para.cross(cima).normalized()
    pts = [Vector((x, y, 0)) for x, y in desenho]
    fila = [tuple(tuple(pts[i][:2]) for i in t) for t in geometry.tessellate_polygon([pts])]
    prontos = []
    while fila:
        t = fila.pop()
        lados = [(math.dist(t[i], t[(i + 1) % 3]), i) for i in range(3)]
        maior, i = max(lados)
        if maior <= passo:
            prontos.append(t)
            continue
        a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        fila += [(a, m, c), (m, b, c)]
    vs = {}

    def cai(p):
        key = (round(p[0], 5), round(p[1], 5))
        if key not in vs:
            onde, n, _, _ = arvore.ray_cast(Vector(olho) + lado * p[0] + cima * p[1], para)
            vs[key] = bm.verts.new(onde + (n if n.dot(para) < 0 else -n) * fora)
        return vs[key]
    for t in prontos:
        f = bm.faces.new([cai(p) for p in t])
        f.normal_update()
        if f.normal.dot(para) > 0:
            f.normal_flip()
    bm.normal_update()


def risca(bm, arvore, meio, volta, largo, fora, passos=8):
    """Uma listra de tigre atravessada na lata: vai de um lado ao outro por cima, gorda no alto e fina nas pontas. meio(g) = o ponto de onde se olha para o
    corpo a g graus do alto; volta = até onde ela desce de cada lado; largo(t) = (para trás, para a frente) em t de -1 a 1."""
    linhas = []
    for i in range(passos + 1):
        t = -1 + 2 * i / passos
        g = math.radians(volta * t)
        d = Vector((math.sin(g), math.cos(g), 0))
        a, b = largo(t)
        linha = []
        for z in (b, a):
            onde, n, _, _ = arvore.ray_cast(Vector((0, 0, z)) + Vector((0, meio, 0)) + d * 3, -d)
            linha.append(tuple(onde + (n if n.dot(d) > 0 else -n) * fora))
        linhas.append(linha)
    tira(bm, linhas, fecha=False)
    if sum(f.normal.dot(f.calc_center_median() - Vector((0, meio, f.calc_center_median().z))) for f in bm.faces) < 0:
        for f in bm.faces:
            f.normal_flip()


RAIO_ = [(0.14, 0.5), (-0.30, -0.08), (-0.04, -0.06), (-0.16, -0.5), (0.31, 0.12), (0.05, 0.10)]  # o raio, para caber em 1 de altura


def gato():
    m = Peca("GatoMaquina", 3000, view=(-0.95, 0.42, -1.2))
    m.sharp = math.radians(64)
    for r in ("Corpo", "Cabeca", "Queixo", "Pisca", "Astuto", "PataFE", "PataFD", "PataTE", "PataTD", "Rabo", "Chave"):
        m.separate(r)
    q = Q(m)

    # o corpo: uma lata gorducha, com listras de tigre pintadas e a cinta de rebites no meio
    n, y = 16, 0.80
    corpo = [em_pe(y + 0.04, 0.60, 0.17, 0.16, 0.16, 0, n=n), em_pe(y + 0.02, 0.54, 0.31, 0.29, 0.28, 0, n=n), em_pe(y, 0.40, 0.415, 0.39, 0.37, 0, n=n), em_pe(y, 0.20, 0.455, 0.43, 0.41, 0, n=n),
             em_pe(y, -0.06, 0.46, 0.435, 0.415, 2, n=n), em_pe(y + 0.02, -0.28, 0.43, 0.41, 0.40, 8, n=n), em_pe(y + 0.05, -0.45, 0.35, 0.34, 0.33, 16, n=n), em_pe(y + 0.08, -0.55, 0.21, 0.2, 0.21, 22, n=n)]
    pele(q, "Corpo", corpo, LATA, pontas=((0, y + 0.04, 0.64), (0, y + 0.1, -0.60)))
    casca = casco(m, "Corpo")
    for z, volta, w, foge in ((0.285, 88, 0.07, 0.07), (0.43, 60, 0.05, 0.03), (-0.20, 88, 0.075, 0.09)):
        q.aberta("Corpo", LARANJA, risca, arvore=casca, meio=y, volta=volta, largo=lambda t, z=z, w=w, foge=foge: (z - w * (1 - abs(t) ** 1.6) - 0.004 + foge * t * t, z + w * (1 - abs(t) ** 1.6) + 0.004 + foge * t * t),
                 fora=0.012, passos=8)
    cinta = [em_pe(y, z, 0.452 + f, 0.427 + f, 0.407 + f, 1, n=n) for z, f in ((0.15, -0.01), (0.135, 0.03), (0.035, 0.03), (0.02, -0.01))]
    pele(q, "Corpo", cinta, ACO)
    for g in (-104, -66, -27, 27, 66, 104):
        a = math.radians(g)
        virado(q, Vector((math.sin(a) * 0.482, y + math.cos(a) * 0.457, 0.085)), Vector((math.sin(a), math.cos(a), 0))).dome("Corpo", ACO2, 0.036, 0.026, rot=(-90, 0, 0), segments=6, rings=1)
    for s in (-1, 1):  # a plaquinha de choque, no lado do traseiro
        g = virado(q, (s * 0.405, y + 0.06, 0.375), (s, 0.12, 0.30))
        t = [(0.155 * r * math.cos(math.radians(90 + 120 * i + d)), 0.155 * r * math.sin(math.radians(90 + 120 * i + d))) for i in range(3) for d, r in ((-12, 0.9), (12, 0.9))]
        g.aberta("Corpo", AMARELO, shape_figura, pontos=t, alto=0.05)
        for parte in ([RAIO_[0], RAIO_[1], RAIO_[2], RAIO_[5]], [RAIO_[2], RAIO_[3], RAIO_[4], RAIO_[5]]):
            g.aberta("Corpo", NOITE, shape_figura, pontos=[(x * 0.16, yy * 0.17 - 0.008) for x, yy in parte], alto=0.056, beira=False)
    # o pescoço de mola
    mola = []
    for i in range(5):
        c = Vector((0, 0.98, -0.42)).lerp(Vector((0, 1.16, -0.60)), i / 4)
        mola.append(em_pe(c.y, c.z, *(3 * [0.25 if i % 2 else 0.18]), 48, n=10))
    pele(q, "Corpo", mola, ACO2)

    # as patas: o parafuso do quadril, a canela curta e o pé fofo, de sola de borracha e com os dedinhos marcados
    for s, lado in ((-1, "E"), (1, "D")):
        for z, quem in ((-0.31, "PataF"), (0.36, "PataT")):
            r, x = quem + lado, s * 0.315
            pele(q, r, [deitada(0.0, 0.175, 0.245, 0.15, z=z, x=x, n=9), deitada(0.06, 0.20, 0.27, 0.17, z=z, x=x, n=9)], NOITE, pontas=((x, 0.0, z), None))
            canela = [deitada(0.055, 0.19, 0.26, 0.16, z=z, x=x, n=9), deitada(0.15, 0.185, 0.25, 0.16, z=z, x=x, n=9), deitada(0.27, 0.13, 0.15, 0.135, z=z, x=x, n=9),
                      deitada(0.60, 0.11, 0.14, 0.14, z=z, x=x, n=9)]
            pele(q, r, canela, LATA, pontas=(None, (x, 0.72, z)))
            for d in (-0.058, 0.058):  # os dedinhos
                g = virado(q, (x + d, 0.115, z - 0.243 + abs(d) * 0.3), (d * 3, 0.22, -1))
                g.aberta(r, NOITE, shape_figura, pontos=[(-0.014, -0.05), (0.014, -0.05), (0.014, 0.05), (-0.014, 0.05)], alto=0.012, beira=False)
            virado(q, (x + s * 0.10, 0.54, z), (s, 0, 0)).dome(r, ACO, 0.13, 0.055, rot=(-90, 0, 0), segments=9, rings=2)

    # a cabeça
    ovo(q, "Cabeca", LATA, CAB, CABH, n=17, voltas_=7)
    lataria = casco(m, "Cabeca")
    # as listras da testa: um raio no meio e um risco de cada lado
    testa = dict(arvore=lataria, olho=(0, 3.5, -2.4), para=(0, -1.6, 1.42), cima=(0, 1, 0.7), fora=0.014, passo=0.13)
    q.aberta("Cabeca", LARANJA, pinta, desenho=[(x * 0.50, yy * 0.50) for x, yy in RAIO_], **testa)
    for s in (-1, 1):
        risco = [(s * (0.30 + 0.045 * math.cos(w) + 0.03 * math.sin(w)), 0.0 + 0.17 * math.sin(w)) for w in (TAU * i / 6 for i in range(6))]
        q.aberta("Cabeca", LARANJA, pinta, desenho=risco, **testa)
        for lat, meia in ((-7, 0.17), (-21, 0.13)):  # e os da bochecha
            p, nn = na_cabeca(s * 82, lat)
            q.aberta("Cabeca", LARANJA, pinta, arvore=lataria, olho=tuple(p + nn), para=tuple(-nn), cima=(0, 1, 0), desenho=[(s * meia, 0.045), (s * meia, -0.045), (-s * meia, -0.008), (-s * meia, 0.008)],
                     fora=0.014, passo=0.22)
    # a máscara, amarrada atrás
    colunas = [(0, -3, 16), (7, -5, 18), (15, -14, 23), (26, -21, 28), (38, -21, 30), (50, -16, 30), (62, -7, 27), (75, 2, 23), (92, 6, 19), (125, 6, 17), (180, 5, 16)]
    linhas = []
    for lon, a, b in [(-l, x, yy) for l, x, yy in colunas[:0:-1]] + colunas[:-1]:
        linhas.append([tuple(na_cabeca(lon, a + (b - a) * t, f)[0]) for t, f in ((0, -0.03), (0.07, 0.04), (0.5, 0.055), (0.93, 0.04), (1, -0.03))])
    q.aberta("Cabeca", NOITE, tira, linhas=linhas)
    p, nn = na_cabeca(180, 10, 0.05)
    ovo(q, "Cabeca", NOITE, tuple(p), (0.10, 0.075, 0.06), n=7, voltas_=2, eixo=(1, 0, 0))
    for s, cai, abre in ((-1, 0.20, 0.30), (1, 0.10, 0.36)):  # as duas pontas do nó, ao vento
        a = Vector(p) + Vector((s * 0.05, -0.01, 0.0))
        b, c = a + Vector((s * abre * 0.55, -cai * 0.2, 0.10)), a + Vector((s * abre, -cai, 0.17))
        lamina(q, "Cabeca", [(tuple(a), (0.3 * s, 1, 0), (s * 0.4, 0, 1), 0.045, 0.02), (tuple(b), (0.4 * s, 1, 0.1), (s * 0.4, 0, 1), 0.085, 0.02), (tuple(c), (0.6 * s, 1, 0.2), (s * 0.4, 0, 1), 0.10, 0.018)], NOITE, n=5,
               bico=tuple(c + Vector((s * 0.03, -0.03, 0.03))), raiz=tuple(a))
    # os olhos: dois faróis verdes de aro de aço, com a pálpebra de quem está aprontando
    for s in (-1, 1):
        p, nn = na_cabeca(s * 27, 5, 0.03)
        nn = (nn + Vector((-s * 0.18, 0.0, -0.25))).normalized()
        g = virado(q, p, nn)
        r = 0.215
        g.aberta("Cabeca", ACO, k.shape_torno, rot=(-90, 0, 0), perfil=[(r * 1.2, -0.05), (r * 1.17, 0.05), (r * 1.0, 0.08), (r * 0.94, 0.045)], seg=12, topo=False)
        g.aberta("Cabeca", LUZ, shape_figura, pontos=[(r * 0.98 * math.cos(TAU * i / 12), r * 0.98 * math.sin(TAU * i / 12)) for i in range(12)], alto=0.05, beira=False)
        px = -s * r * 0.14
        g.aberta("Cabeca", NOITE, shape_figura, pontos=[(px + r * 0.40 * math.cos(TAU * i / 12), -0.02 + r * 0.74 * math.sin(TAU * i / 12)) for i in range(12)], alto=0.058, beira=False)
        g.aberta("Cabeca", BRANCO, shape_figura, pontos=[(px + r * 0.2 + r * 0.18 * math.cos(TAU * i / 7), r * 0.10 + r * 0.18 * math.sin(TAU * i / 7)) for i in range(7)], alto=0.066, beira=False)
        # a pálpebra de lata: fecha o olho em cima de uma reta que desce para o nariz
        a0, a1 = (math.radians(v) for v in ((14, 192) if s < 0 else (-12, 166)))
        arco = [(r * 1.03 * math.cos(a0 + (a1 - a0) * i / 9), r * 1.03 * math.sin(a0 + (a1 - a0) * i / 9)) for i in range(10)]
        g.aberta("Astuto", NOITE, shape_figura, pontos=arco, alto=0.09)  # peça solta: no susto ela some e o olho arregala
        g.aberta("Pisca", NOITE, k.shape_torno, rot=(-90, 0, 0), perfil=[(r * 1.05, 0.04), (r * 0.98, 0.092), (0, 0.112)], seg=10, topo=False)
        g.aberta("Pisca", LATA2, shape_figura, pontos=[(r * 0.8 * x, -0.03 - 0.05 * (1 - x * x) + b) for x, b in ((-1, 0), (-0.5, -0.016), (0, -0.02), (0.5, -0.016), (1, 0), (0.5, 0.016), (0, 0.02), (-0.5, 0.016))],
                 alto=0.118, beira=False)
    # o focinho, o nariz, os bigodes de fio de cobre e as presas: os dois pinos da tomada
    for s in (-1, 1):
        ovo(q, "Cabeca", BRANCO, (s * 0.14, 1.335, -1.175), (0.195, 0.14, 0.145), n=9, voltas_=4, eixo=(1, 0, 0))
        for y0, y1 in ((1.36, 1.46), (1.32, 1.30)):
            membro(q, "Cabeca", [(s * 0.27, y0, -1.21), (s * 0.54, (y0 + y1) / 2 + 0.03, -1.22), (s * 0.84, y1, -1.10)], [0.015, 0.014, 0.012], COBRE, n=3, bico=(s * 0.88, y1 + 0.005, -1.08))
        a, b = Vector((s * 0.125, 1.255, -1.18)), Vector((s * 0.125, 1.055, -1.265))
        membro(q, "Cabeca", [tuple(a), tuple(a.lerp(b, 0.72))], [0.05, 0.044], OURO, n=6, bico=tuple(b))
    ovo(q, "Cabeca", ROSA, (0, 1.43, -1.31), (0.10, 0.065, 0.055), n=8, voltas_=3, eixo=(1, 0, 0))
    ovo(q, "Cabeca", BOCA, (0, 1.20, -1.03), (0.18, 0.10, 0.17), n=9, voltas_=3)
    # o queixo, que abre
    ovo(q, "Queixo", BRANCO, (0, 1.165, -1.075), (0.185, 0.09, 0.17), n=9, voltas_=3)
    # as orelhas, uma com brinco
    for s in (-1, 1):
        base = na_cabeca(s * 58, 57)[0]
        topo = base + Vector((s * 0.19, 0.46, 0.02))
        frente = Vector((s * -0.12, 0.12, -1)).normalized()
        largo = Vector((1, -0.38 * s, 0.12 * s))
        for cor, r_, f0, enc in ((LATA, 1.0, 0.0, 0.0), (LARANJA, 0.64, 0.05, 0.05)):
            f = frente * f0
            pts = [(tuple(base.lerp(topo, t) + f), tuple(largo), tuple(frente), w * r_, 0.075 if cor is LATA else 0.05) for t, w in ((-0.12 + enc * 2, 0.29), (0.35, 0.225), (0.72, 0.12))]
            lamina(q, "Cabeca", pts, cor, n=8 if cor is LATA else 6, bico=tuple(base.lerp(topo, 1.0 - enc * 1.5) + f * (1.0 if cor is LATA else 0.7)))
    p = na_cabeca(58, 57)[0] + Vector((0.255, 0.10, -0.02))
    q.torus("Cabeca", OURO, 0.075, 0.021, pos=tuple(p), rot=(90, 25, 0), segments=8, tube_segments=3)

    # a chave de corda, nas costas
    q.cylinder("Chave", OURO, 0.06, 0.10, pos=(0, 1.245, 0.085), segments=9)
    q.cylinder("Chave", OURO, 0.24, 0.05, pos=(0, 1.38, 0.085), segments=7)
    for s in (-1, 1):
        q.torus("Chave", OURO, 0.185, 0.06, pos=(s * 0.205, 1.65, 0.085), rot=(90, 0, 0), segments=11, tube_segments=4)
    ovo(q, "Chave", OURO, (0, 1.60, 0.085), (0.085, 0.13, 0.065), n=7, voltas_=2)

    # o rabo de fio de extensão, com a tomada na ponta
    pts = [(0, 0.84, 0.56), (0, 0.90, 0.76), (0, 1.12, 0.93), (0, 1.42, 0.95), (0, 1.68, 0.88), (0, 1.88, 0.95), (0, 1.96, 1.12)]
    membro(q, "Rabo", pts, [0.085] * 7, LARANJA, n=7, cima=(1, 0, 0), onde=(0, 0.7, 1.4, 2.2, 3.0, 3.8, 4.6, 5.3, 6))
    membro(q, "Rabo", [(0, 0.835, 0.54), (0, 0.85, 0.66)], [0.125, 0.115], NOITE, n=7, cima=(1, 0, 0), bico=(0, 0.86, 0.68))
    membro(q, "Rabo", [(0, 1.93, 1.06), (0, 1.97, 1.18), (0, 1.99, 1.36)], [0.10, 0.15, 0.135], NOITE, n=8, cima=(1, 0, 0), raiz=(0, 1.92, 1.04), bico=(0, 1.995, 1.38))
    for s in (-1, 1):
        membro(q, "Rabo", [(s * 0.065, 1.992, 1.36), (s * 0.065, 2.015, 1.54)], [0.03, 0.03], OURO, n=5, cima=(1, 0, 0), bico=(s * 0.065, 2.018, 1.565))
    return m


# ------------------------------------------------------------------------------------------------------------------ a caixinha de luz e a patinha

CHUMBO, CHUMBO2 = C("AEB6C2"), C("8791A1")


def shape_pano(bm, linhas):
    """Uma folha: linhas de pontos, uma ao lado da outra, vista pela frente (quem monta escolhe a ordem)."""
    vs = [[bm.verts.new(p) for p in linha] for linha in linhas]
    for a, b in zip(vs, vs[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))


def rumos(w, h, r):
    """Para onde olhar, do meio de um retângulo de cantos redondos, para ver 4 pontos em cada quina e 3 no meio de cada lado: 28 direções, em graus."""
    a, b = math.degrees(math.atan2(h / 2 - r, w / 2)), math.degrees(math.atan2(h / 2, w / 2 - r))
    quinas = [a + (b - a) * k / 3 for k in range(4)]
    volta = quinas + [180 - v for v in reversed(quinas)] + [180 + v for v in quinas] + [360 - v for v in reversed(quinas)]
    out = []
    for i, v in enumerate(volta):
        prox = volta[(i + 1) % len(volta)] + (360 if i == len(volta) - 1 else 0)
        out.append(v)
        if i % 4 == 3:
            out += [v + (prox - v) * k / 4 for k in (1, 2, 3)]
    return out


def cantos(w, h, r, graus, cy=0.0):
    """O contorno de um retângulo de cantos redondos, um ponto em cada direção vista do meio dele, (0, cy)."""
    out = []
    for g in graus:
        d = (math.cos(math.radians(g)), math.sin(math.radians(g)))
        lo, hi = 0.0, w + h
        for _ in range(40):
            t = (lo + hi) / 2
            qx, qy = abs(d[0] * t) - (w / 2 - r), abs(d[1] * t) - (h / 2 - r)
            fora = math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r
            lo, hi = (t, hi) if fora < 0 else (lo, t)
        out.append((d[0] * lo, d[1] * lo + cy))
    return out


def caixa():
    """A caixa de luz da parede em que o gatinho se esconde. A origem é o meio das costas, a frente é -Z. O fio sai do lado +X."""
    m = Peca("CaixaGato", 1200, view=(0.7, 0.3, -1.3))
    m.sharp = math.radians(50)
    dobra = (1.06, 0.0, -0.68)
    m.spin("Porta", dobra, (0, 1, 0))
    q = Q(m)
    w, h, cy, furo = 2.24, 2.34, 0.0, 0.84
    vistas = rumos(w, h, 0.34)

    def volta(pts, z):
        return [(x, y, z) for x, y in pts]
    fora, dentro = cantos(w, h, 0.34, vistas, cy), cantos(w - 0.3, h - 0.3, 0.22, vistas, cy)
    q.aberta("Caixa", CHUMBO2, shape_aneis, aneis=[volta(fora, 0.0), volta(fora, -0.62), volta(dentro, -0.62)])
    q.aberta("Fundo", NOITE, shape_aneis, aneis=[volta(dentro, -0.62), volta(dentro, -0.08)], tampa1=True, dentro=True)
    # os fios que a porta escondia
    for cor, x0, x1, y0 in ((C("E8304A"), -0.55, -0.2, 0.72), (C("2F7FF0"), 0.1, 0.42, 0.78), (C("FFC22E"), 0.62, 0.3, 0.6)):
        membro(q, "Fundo", [(x0, y0 + 0.2, -0.14), (x0 + 0.05, y0 - 0.3, -0.26), (x1, y0 - 0.85, -0.24), (x1, y0 - 1.5, -0.12)], [0.05] * 4, cor, n=5, cima=(0, 0, 1))
    # a porta, com o buraco redondo por onde ele espia
    meio = 0.17  # o buraco fica um pouco acima do meio, e embaixo dele cabem o reloginho e o aviso
    chapa, aro = cantos(w + 0.06, h + 0.06, 0.37, vistas, cy), [(furo * math.cos(math.radians(g)), meio + furo * math.sin(math.radians(g))) for g in vistas]
    menor = cantos(w - 0.08, h - 0.08, 0.30, vistas, cy)
    q.aberta("Porta", CHUMBO, shape_aneis, aneis=[volta(aro, -0.68), volta(chapa, -0.68), volta(chapa, -0.80), volta(menor, -0.88), volta(aro, -0.88), volta(aro, -0.68)])
    q.torus("Porta", LARANJA, furo + 0.015, 0.085, pos=(0, meio, -0.87), rot=(90, 0, 0), segments=24, tube_segments=5)
    for y in (-0.72, 0.72):
        q.cylinder("Porta", ACO, 0.34, 0.075, pos=(1.14, y, -0.70), segments=7)
    # o reloginho da conta de luz, o aviso de choque e a fechadura
    g = Q(q, (-0.72, -0.82, -0.88))
    g.aberta("Porta", ACO, k.shape_torno, rot=(-90, 0, 0), perfil=[(0.21, -0.02), (0.20, 0.05), (0.165, 0.06)], seg=12, topo=False)
    g.aberta("Porta", BRANCO, shape_figura, pontos=[(0.17 * math.cos(TAU * i / 12), 0.17 * math.sin(TAU * i / 12)) for i in range(12)], alto=0.035, beira=False)
    g.aberta("Porta", C("E8304A"), shape_figura, pontos=[(-0.02, -0.03), (0.03, -0.01), (0.11, 0.10)], alto=0.045, beira=False)
    g = Q(q, (0.72, -0.83, -0.88))
    t = [(0.21 * r * math.cos(math.radians(90 + 120 * i + d)), 0.21 * r * math.sin(math.radians(90 + 120 * i + d)) - 0.03) for i in range(3) for d, r in ((-10, 0.92), (10, 0.92))]
    g.aberta("Porta", AMARELO, shape_figura, pontos=t, alto=0.04)
    for parte in ([RAIO_[0], RAIO_[1], RAIO_[2], RAIO_[5]], [RAIO_[2], RAIO_[3], RAIO_[4], RAIO_[5]]):
        g.aberta("Porta", NOITE, shape_figura, pontos=[(x * 0.21, y * 0.22 - 0.035) for x, y in parte], alto=0.048, beira=False)
    # a telhinha da chuva, o cano que sobe e entra na parede, e a bucha por onde o fio de extensão sai
    q.slab("Caixa", ACO2, lp.rounded_outline([(0.0, 1.17), (-1.06, 1.05), (-1.10, 1.15), (0.0, 1.32)], 0.04, 2), 2.62, plane="ZY", bevel=0.03, segments=1)
    membro(q, "Caixa", [(-0.55, 1.15, -0.34), (-0.55, 1.75, -0.34), (-0.55, 1.98, -0.24), (-0.55, 2.06, 0.05)], [0.14] * 4, ACO, n=8, cima=(1, 0, 0))
    q.cylinder("Caixa", ACO2, 0.14, 0.19, pos=(-0.55, 1.34, -0.34), segments=9)
    q.cylinder("Caixa", NOITE, 0.22, 0.24, pos=(1.16, -0.5, -0.35), rot=(0, 0, 90), radius2=0.17, segments=9)
    return m


def pata():
    """A plaquinha de pata na parede de quem pôs o gato: é por ela que o fio entra. A origem é o meio das costas, a frente é -Z."""
    m = Peca("PataGato", 640, view=(0.6, 0.3, -1.3))
    q = Q(m)

    def almofada(n=20):
        """O contorno da almofada grande: redonda em cima, com três gominhos embaixo."""
        out = []
        for i in range(n):
            a = TAU * i / n
            r = 0.44 + (0.045 * math.cos(3 * (a + math.pi / 2)) if math.sin(a) < 0 else 0.0) - 0.03 * math.sin(a)
            out.append((1.12 * r * math.cos(a), -0.20 + 0.92 * r * math.sin(a)))
        return out

    def fofa(pts, alto, cor, solta):
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

        def escala(f, z):
            return [(cx + (x - cx) * f, cy + (y - cy) * f, z) for x, y in pts]
        q.aberta("Pata", CREME, shape_aneis, aneis=[escala(1 + solta, 0.0), escala(1 + solta, -0.07), escala(1 + solta * 0.6, -0.10)], tampa1=True)
        q.aberta("Pata", cor, shape_aneis, aneis=[escala(1.0, -0.08), escala(0.96, -0.08 - alto * 0.6), escala(0.72, -0.08 - alto)], tampa1=True)
    fofa(almofada(), 0.13, NOITE, 0.17)
    for x, y, rx, ry, giro in ((-0.50, 0.20, 0.135, 0.18, 24), (-0.19, 0.45, 0.145, 0.20, 8), (0.19, 0.45, 0.145, 0.20, -8), (0.50, 0.20, 0.135, 0.18, -24)):
        g = math.radians(giro)
        pts = [(x + rx * math.cos(w) * math.cos(g) - ry * math.sin(w) * math.sin(g), y + rx * math.cos(w) * math.sin(g) + ry * math.sin(w) * math.cos(g)) for w in (TAU * i / 9 for i in range(9))]
        fofa(pts, 0.11, NOITE, 0.42)
    q.torus("Pata", LARANJA, 0.25, 0.075, pos=(0, -0.20, -0.21), rot=(90, 0, 0), segments=11, tube_segments=4)
    return m


def nota():
    """A notinha que corre dentro do fio: o fio incha onde ela passa, e a nota enrolada aparece em cima. O fio anda no eixo Z, a frente é -Z."""
    m = Peca("NotaFio", 420, view=(1.0, 0.9, -0.9))
    q = Q(m)
    VERDE, CLARO = C("2FB457"), C("D9F5C4")
    n = 12

    def anel(z, r, cima=0.0):
        return [(r * math.cos(TAU * i / n), cima + r * math.sin(TAU * i / n), z) for i in range(n)]
    q.aberta("Nota", LARANJA, shape_aneis, aneis=[anel(z, r) for z, r in ((1.15, 0.2), (0.85, 0.30), (0.45, 0.455), (0, 0.50), (-0.45, 0.455), (-0.85, 0.30), (-1.15, 0.2))])

    def folha(cor, z0, z1, a0, a1, fora, passos):
        """Um pedaço de folha enrolado por cima do inchaço, de z0 a z1, do ângulo a0 ao a1 (90 = em cima)."""
        def raio(z):
            return 0.50 - 0.045 * (z / 0.45) ** 2 + fora
        linhas = [[(raio(z) * math.cos(math.radians(a)), raio(z) * math.sin(math.radians(a)), z) for a in (a0 + (a1 - a0) * k / passos for k in range(passos + 1))] for z in (z0, (z0 + z1) / 2, z1)]
        q.aberta("Nota", cor, shape_pano, linhas=linhas)
    folha(VERDE, -0.56, 0.56, -8, 188, 0.045, 8)
    folha(CLARO, -0.40, 0.40, 40, 140, 0.062, 4)
    q.cylinder("Nota", OURO, 0.08, 0.215, pos=(0, 0.575, 0), segments=12, bevel=0.02)
    for lado in (-1, 1):  # a beirada da folha, com espessura
        a = 90 + 98 * lado
        q.box("Nota", VERDE, (0.05, 0.07, 1.12), (0.52 * math.cos(math.radians(a)), 0.52 * math.sin(math.radians(a)), 0), rot=(0, 0, a))
    return m


# ------------------------------------------------------------------------------------------------------------------------- o tênis de ouro da esteira

def volta_pe(y, larga, frente, tras, n=24, meio=0.0, cola=0.0):
    """A volta de um pé na altura y: gorda na bola do pé, fina no meio e redonda no calcanhar. O ponto 0 é o bico (-Z), e daí para +X. `cola` empurra
    para fora. O bico da sola sobe um tico."""
    out = []
    for i in range(n):
        a = TAU * i / n
        si, co = math.sin(a), math.cos(a)
        z = meio - math.copysign((frente + meio if co > 0 else tras - meio) * abs(co) ** (2 / 2.5), co)
        w = 0.80 + 0.20 * math.exp(-((z + 0.95) / 0.75) ** 2) + 0.05 * math.exp(-((z - 1.0) / 0.5) ** 2)
        x = math.copysign(larga * w * abs(si) ** (2 / 2.5), si)
        r = math.hypot(x, z - meio) or 1
        out.append((x * (1 + cola / r), y + 0.16 * max(0.0, (-z - 1.1) / 0.9) ** 2 * max(0.0, 1 - y / 1.4), meio + (z - meio) * (1 + cola / r)))
    return out


def shape_faixa(bm, linhas):
    """Uma tira fechada, com o lado de fora para fora de verdade."""
    tira(bm, linhas)
    if sum(f.normal.dot(Vector((f.calc_center_median().x, 0, f.calc_center_median().z + 0.2))) for f in bm.faces) < 0:
        for f in bm.faces:
            f.normal_flip()


def tenis():
    """O tênis de cano alto com asas, de quem corre mais que todo mundo. A origem é o meio da sola, o bico é -Z. As asas giram na junta delas."""
    m = Peca("TenisAsa", 2400, view=(-1.25, 0.35, -0.55))
    m.sharp = math.radians(48)
    for s, r in ((-1, "AsaE"), (1, "AsaD")):
        m.spin(r, (s * 0.62, 1.62, 0.62), (0, 0, 1))
    q = Q(m)
    n = 24
    # a sola fofa, com a onda do calçadão dando a volta, e as três ondas de borracha embaixo (quem corre vê o tênis de baixo)
    sola = [(0.0, 0.70, 1.92, 1.40, 0.0), (0.08, 0.80, 2.05, 1.52, 0.0), (0.46, 0.81, 2.06, 1.54, 0.0), (0.57, 0.73, 1.92, 1.44, 0.0)]
    pele(q, "Tenis", [volta_pe(y, w, f, b, n) for y, w, f, b, _ in sola], CREME, pontas=((0, 0, -0.2), None))
    fino = 72
    base = volta_pe(0.27, 0.81, 2.06, 1.54, fino, cola=0.014)
    q.aberta("Tenis", NOITE, shape_faixa, linhas=[[(x, y + 0.075 * math.sin(TAU * i / 8) + d, z) for d in (-0.065, 0.065)] for i, (x, y, z) in enumerate(base)])
    for z0 in (-1.25, -0.45, 0.85):
        meia = 0.62 if z0 < 0 else 0.5
        xs = [meia * (-1 + 2 * i / 8) for i in range(9)]
        q.aberta("Tenis", NOITE, shape_pano, linhas=[[(x, -0.012 + 0.16 * max(0.0, (-z0 - 1.1) / 0.9) ** 2, z0 + 0.09 * math.sin(3 * math.pi * x) + d) for x in xs] for d in (-0.1, 0.1)])
    # o cano: ouro, com a biqueira clara e o calcanhar escuro
    alto = [(0.50, 0.745, 1.95, 1.46, 0.0), (0.80, 0.78, 1.93, 1.47, 0.0), (1.06, 0.74, 1.70, 1.46, 0.0), (1.24, 0.69, 1.28, 1.44, 0.05), (1.42, 0.65, 0.90, 1.40, 0.2), (1.62, 0.615, 0.66, 1.35, 0.35),
            (1.84, 0.60, 0.54, 1.31, 0.4), (2.10, 0.64, 0.52, 1.35, 0.42)]

    def cor_cano(i, k):
        k = k if k < n / 2 else k - n
        if i < 2 and -5 <= k < 5:
            return OURO_CLARO
        if i < 4 and (k >= 8 or k < -8):
            return OURO_FUNDO
        return OURO
    pele(q, "Tenis", [volta_pe(y, w, f, b, n, c) for y, w, f, b, c in alto], cor_cano)
    # a gola fofa e o escuro de dentro
    gola = [(2.04, 0.65, 0.52, 1.35), (2.16, 0.77, 0.63, 1.47), (2.33, 0.76, 0.62, 1.46), (2.41, 0.64, 0.50, 1.34)]
    pele(q, "Tenis", [volta_pe(y, w, f, b, n, 0.42) for y, w, f, b in gola], OURO_CLARO)
    q.aberta("Tenis", OURO_CLARO, shape_aneis, aneis=[volta_pe(y, w, f, b, n, 0.42) for y, w, f, b in (gola[-1], (2.31, 0.54, 0.40, 1.24))], dentro=True)
    q.aberta("Tenis", NOITE, shape_aneis, aneis=[volta_pe(y, w, f, b, 12, 0.42) for y, w, f, b in ((2.32, 0.55, 0.41, 1.25), (1.95, 0.52, 0.38, 1.20))], tampa1=True, dentro=True)
    casca = casco(m, "Tenis", cores=[OURO, OURO_CLARO, OURO_FUNDO])
    # a onda da avenida, no lado: gorda no meio e fina nas pontas
    for s in (-1, 1):
        cima, baixo = [], []
        for i in range(17):
            t = i / 16
            z, y = -1.0 + 2.08 * t, 0.92 + 0.16 * t - 0.115 * math.sin(TAU * t * 1.75)
            g = 0.095 * min(1.0, math.sqrt(4 * t + 0.12), math.sqrt(4 * (1 - t) + 0.12))
            cima.append((z, y + g))
            baixo.append((z, y - g))
        desenho = [(s * z, y - 1.1) for z, y in cima + baixo[::-1]]
        q.aberta("Tenis", NOITE, pinta, arvore=casca, olho=(s * 3, 1.1, 0), para=(-s, 0, 0), cima=(0, 1, 0), desenho=desenho, fora=0.018, passo=0.30)
    # a língua, com a máscara de ladrão bordada, e os cadarços com o laço
    lamina(q, "Tenis", [((0, 1.80, -0.44), (1, 0, 0), (0, 0.3, -1), 0.38, 0.10), ((0, 2.30, -0.58), (1, 0, 0), (0, 0.3, -1), 0.44, 0.11), ((0, 2.72, -0.74), (1, 0, 0), (0, 0.35, -1), 0.46, 0.12),
                         ((0, 2.90, -0.81), (1, 0, 0), (0, 0.4, -1), 0.36, 0.11), ((0, 2.98, -0.84), (1, 0, 0), (0, 0.4, -1), 0.20, 0.07)], OURO, n=8, bico=(0, 3.0, -0.85))
    g = virado(q, (0, 2.62, -0.82), (0, 0.36, -1), 0)
    mascara = []
    for i in range(16):
        a = TAU * i / 16
        x, y = math.cos(a), math.sin(a)
        mascara.append((0.36 * x, 0.16 * math.copysign(abs(y) ** 0.8, y) * (1 - 0.35 * math.exp(-(x / 0.3) ** 2)) + 0.05 * x * x))
    g.aberta("Tenis", NOITE, shape_figura, pontos=mascara, alto=0.05)
    for s in (-1, 1):
        g.aberta("Tenis", BRANCO, shape_figura, pontos=[(s * 0.155 + 0.075 * math.cos(TAU * i / 8), 0.02 + min(0.07 * math.sin(TAU * i / 8), 0.022 + 0.03 * math.cos(TAU * i / 8) * s)) for i in range(8)], alto=0.065, beira=False)
    for i in range(4):
        t = i / 3
        y, z, w = 1.17 + 0.68 * t, -1.44 + 0.80 * t ** 0.72, 0.42 - 0.05 * t
        membro(q, "Tenis", [(-w, y - 0.13, z + 0.24), (-w * 0.5, y + 0.03, z + 0.02), (w * 0.5, y + 0.03, z + 0.02), (w, y - 0.13, z + 0.24)], [0.07, 0.085, 0.085, 0.07], BRANCO, n=5, cima=(0, 0.6, -1))
    for s in (-1, 1):
        membro(q, "Tenis", [(s * 0.03, 2.05, -0.70), (s * 0.32, 2.22, -0.90), (s * 0.54, 2.12, -0.94), (s * 0.45, 1.92, -0.88), (s * 0.05, 2.00, -0.73)], [0.055, 0.075, 0.085, 0.075, 0.055], BRANCO, n=5, cima=(0, 0, -1))
        membro(q, "Tenis", [(s * 0.04, 2.00, -0.72), (s * 0.22, 1.80, -0.96), (s * 0.34, 1.58, -1.05)], [0.05, 0.05, 0.055], BRANCO, n=5, cima=(0, 0, -1), bico=(s * 0.36, 1.54, -1.06))
    ovo(q, "Tenis", BRANCO, (0, 2.03, -0.74), (0.10, 0.10, 0.09), n=7, voltas_=3)
    q.torus("Tenis", NOITE, 0.16, 0.05, pos=(0, 2.34, 1.48), rot=(0, 0, 90), segments=10, tube_segments=4)  # a alça de puxar
    # as asas: quatro penas em leque, as de cobrir a raiz, e o botão de ouro da junta
    for s, r in ((-1, "AsaE"), (1, "AsaD")):
        o = Vector((s * 0.64, 1.62, 0.62))
        abre = Vector((s * 0.30, 0, 0))
        for graus, comp, larga in ((58, 2.35, 0.25), (39, 2.15, 0.255), (20, 1.80, 0.25), (1, 1.35, 0.23)):
            a = math.radians(graus)
            d = (Vector((0, math.sin(a), math.cos(a))) + abre).normalized()
            lado = Vector((0, math.cos(a), -math.sin(a)))
            fora_ = Vector((s, -0.2, -0.3))
            sai = fora_ * (0.035 * (58 - graus) / 19)
            curva = lado * 0.16
            pts = [(o + sai + d * comp * t + curva * math.sin(math.pi * t) + Vector((s * 0.10 * t * t, 0, 0)), lado, fora_, larga * w, 0.055) for t, w in ((0.05, 0.5), (0.38, 0.95), (0.74, 1.0), (0.93, 0.62))]
            lamina(q, r, [(tuple(c), tuple(l), tuple(f), w, g_) for c, l, f, w, g_ in pts], BRANCO, n=6, bico=tuple(o + sai + d * comp + Vector((s * 0.10, 0, 0))))
        for graus, comp in ((50, 1.10), (24, 0.95)):
            a = math.radians(graus)
            d = (Vector((0, math.sin(a), math.cos(a))) + abre * 1.3).normalized()
            lado = Vector((0, math.cos(a), -math.sin(a)))
            pts = [(o + Vector((s * 0.10, 0, 0)) + d * comp * t, lado, (s, -0.2, -0.3), 0.27 * w, 0.075) for t, w in ((0.0, 0.6), (0.45, 1.0), (0.82, 0.8))]
            lamina(q, r, [(tuple(c), tuple(l), f, w, g_) for c, l, f, w, g_ in pts], LATA2, n=6, bico=tuple(o + Vector((s * 0.10, 0, 0)) + d * comp))
        virado(q, o + Vector((s * 0.10, 0.02, 0.02)), (s, 0, -0.1)).dome(r, OURO_CLARO, 0.24, 0.17, rot=(-90, 0, 0), segments=10, rings=2)
    return m


def pegada():
    """A pegada de ouro que o dono do tênis deixa no chão: a sola, com as ondas do calçadão. A origem é o meio dela no chão, o bico é -Z."""
    m = Peca("PegadaOuro", 200, view=(0.4, 1.3, -0.5))
    q = Q(m)
    volta = volta_pe(0.0, 0.36, 0.86, 0.66, 28)

    def corta(z0, z1):
        """O pedaço da sola entre z0 e z1, com a beirada do corte em onda."""
        def larga(z):
            return max((abs(x) for x, _, zz in volta if abs(zz - z) < 0.09), default=0.0)
        borda = [(x, z) for x, _, z in volta if z0 <= z <= z1]
        borda.sort(key=lambda p: math.atan2(p[1] - (z0 + z1) / 2, p[0]))
        return borda
    for z0, z1 in ((-0.9, 0.02), (0.22, 0.7)):
        q.aberta("Pegada", OURO, shape_figura, pontos=[(x, -z) for x, z in corta(z0, z1)][::-1], alto=0.05, rot=(90, 0, 0))
    for z0, meia in ((-0.52, 0.27), (-0.24, 0.24), (0.42, 0.17)):
        xs = [meia * (-1 + 2 * i / 6) for i in range(7)]
        q.aberta("Pegada", OURO_CLARO, shape_pano, linhas=[[(x, 0.058, z0 + 0.045 * math.sin(math.pi * x / meia) + d) for x in xs] for d in (0.04, -0.04)])
    return m


def build():
    return [coroa(), coroinha(), gato(), caixa(), pata(), nota(), tenis(), pegada()]


if __name__ == "__main__":
    lp.run(build)
