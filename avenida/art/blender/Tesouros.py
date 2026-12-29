"""A vitrine dos tesouros roubados, uma para cada nível da casa: fica do lado de fora do muro, à esquerda do portão, e é a primeira coisa que os outros veem
da base. Uma arquibancada baixinha e redonda, sem telhado nem parede, com uma almofada para cada item.

A origem é o chão, no meio da peça; a frente é +Z (a praça). Cabe em x de -7,5 a 7,5 e z de -4,5 a 4,5, até 4,2 de altura.

  VitrineTesouro1   a do barraco do malandro: a porta velha deitada em caixotes de feira, a lona listrada e as almofadas remendadas (3 lugares)
  VitrineTesouro2   a da casinha da vó: o aparador de três barrigas com paninho de crochê, o pufe, o vasinho e o filtro de barro (4 lugares)
  VitrineTesouro3   a do sobrado: três degraus de mármore claro em forma de flor, com friso de azulejo e latão (5 lugares)
  VitrineTesouro4   a da mansão do patrão: o palco de mármore escuro com franja de ouro, cordão de veludo e a carinha do ladrão (6 lugares)

  rótulo    o que é
  Vitrine   a peça inteira
  Placa     a tábua lisa da frente, onde o jogo escreve (PLACA: o meio da face e quantos graus ela deita para trás; 0 = em pé). Cabe 3,2 x 0,8

LUGARES é onde o item fica em pé: o meio do tampo de cada almofada, em ordem (o 1 é o do item mais valioso). O jogo lê o mesmo em
avenida/art/tesouros.json, que sai daqui: python3 avenida/art/blender/Tesouros.py --json (tests/test_tesouros_modelos.py confere).

Rodar: python3 avenida/art/blender/build_all.py Tesouros"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

import LojinhasKit as kit  # noqa: E402
from Cadeia import plano  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q, ret, shape_figura, shape_pano  # noqa: E402

VIEW = (0.45, 0.5, 1.4)
METAL = dict(material="Metal")
JSON = os.path.join(HERE, "..", "tesouros.json")

ATRAS, FRENTE = -1.8, 1.9  # o z das duas fileiras
LUGARES = {
    "VitrineTesouro1": [(0.0, 2.7, ATRAS), (-4.4, 2.36, ATRAS), (4.4, 2.36, ATRAS)],
    "VitrineTesouro2": [(0.0, 2.72, ATRAS), (-4.4, 2.36, ATRAS), (4.4, 2.36, ATRAS), (0.0, 1.24, FRENTE)],
    "VitrineTesouro3": [(0.0, 2.74, ATRAS), (-4.4, 2.38, ATRAS), (4.4, 2.38, ATRAS), (-2.4, 1.32, FRENTE), (2.4, 1.32, FRENTE)],
    "VitrineTesouro4": [(0.0, 2.8, ATRAS), (-4.4, 2.42, ATRAS), (4.4, 2.42, ATRAS), (-4.4, 1.38, FRENTE), (0.0, 1.38, FRENTE), (4.4, 1.38, FRENTE)],
}
PLACA = {  # o meio da face lisa e quantos graus ela deita para trás
    "VitrineTesouro1": ((0.0, 0.76, 3.74), 38.0),
    "VitrineTesouro2": ((0.0, 0.68, 3.78), 42.0),
    "VitrineTesouro3": ((0.0, 0.84, 3.84), 42.0),
    "VitrineTesouro4": ((0.0, 0.9, 3.96), 42.0),
}
TABUA = (3.4, 0.96)  # a placa: um tico maior que o texto


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


def shape_faces(bm, faces):
    """Faces dadas por pontos; as que dividem um ponto dividem o vértice (a sombra corre lisa de uma para a outra)."""
    cache = {}
    for pontos in faces:
        vs = []
        for p in pontos:
            chave = tuple(round(c, 4) for c in p)
            v = cache.get(chave)
            if v is None:
                v = cache[chave] = bm.verts.new(p)
            if v not in vs:
                vs.append(v)
        if len(vs) >= 3 and bm.faces.get(vs) is None:
            bm.faces.new(vs)


def casca(q, label, aneis, cor, topo=None, material=""):
    """A pele que sobe pelas voltas de pontos (todas do mesmo tamanho, na ordem da volta()). cor: uma cor, uma lista (uma por faixa) ou
    cor(i, k), do quadradinho k da faixa i; cada uma é a cor, (cor, material) ou None (sem pele). topo: a cor do tampo, que fecha a última volta."""
    n = len(aneis[0])
    grupos = {}

    def poe(c, pontos):
        if c is None:
            return
        chave = (tuple(c[0]), c[1]) if isinstance(c[0], (tuple, list)) else (tuple(c), material)
        grupos.setdefault(chave, []).append(pontos)

    for i, (a, b) in enumerate(zip(aneis, aneis[1:])):
        for k in range(n):
            j = (k + 1) % n
            poe(cor(i, k) if callable(cor) else cor[i] if isinstance(cor, list) else cor, [a[k], a[j], b[j], b[k]])
    if topo is not None:
        poe(topo, list(aneis[-1]))
    for (c, mat), faces in grupos.items():
        q.aberta(label, c, shape_faces, material=mat, faces=faces)


def volta(r, y, n, x=0.0, z=0.0, rz=None):
    """Uma volta de n pontos: o 0 é o da frente (+Z) e daí para +X. r: o raio, ou r(k)."""
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rr = r(k) if callable(r) else r
        out.append((x + rr * math.sin(a), y, z + rr * (1 if rz is None else rz) * math.cos(a)))
    return out


def torno(q, label, x, z, perfil, n, cor, topo=None, material=""):
    """Um torno em pé: perfil [(raio ou raio(k), y), ...] do chão para cima, com uma cor por faixa (lista), uma só ou cor(i, k)."""
    casca(q, label, [volta(r, y, n, x, z) for r, y in perfil], cor, topo, material)


def _reparte(linha, n, peso):
    """n + 1 pontos da linha, em passos iguais de peso(i) acumulado."""
    soma = [0.0]
    for i in range(1, len(linha)):
        soma.append(soma[-1] + peso(i))
    out, k = [], 1
    for i in range(n + 1):
        alvo = soma[-1] * i / n
        while k < len(soma) - 1 and soma[k] < alvo:
            k += 1
        t = (alvo - soma[k - 1]) / max(soma[k] - soma[k - 1], 1e-9)
        out.append(linha[k - 1].lerp(linha[k], min(max(t, 0.0), 1.0)))
    return out


def trevo(discos, n, macio=0.35, caixa=None, lixa=8):
    """O contorno macio da união de discos (x, z, raio), simétrico em X: n pontos (x, z) na ordem da volta(), mais juntos onde a curva é mais fechada.
    lixa: quanto as quinas entre um disco e outro são gastas; caixa: (meio X, z de trás, z da frente) onde ele tem de caber justo."""
    def dentro(x, z):
        return sum(math.exp((r - math.hypot(x - a, z - b)) / macio) for a, b, r in discos) >= 1.0
    raios = []
    for i in range(361):
        s, c = math.sin(math.pi * i / 360), math.cos(math.pi * i / 360)
        t = 14.0
        while t > 0 and not dentro(t * s, t * c):
            t -= 0.1
        lo, hi = t, t + 0.1
        for _ in range(10):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if dentro(m * s, m * c) else (lo, m)
        raios.append(Vector((lo * s, lo * c)))
    meia = _reparte(raios, 300, lambda i: (raios[i] - raios[i - 1]).length)
    for _ in range(3):
        roda_ = meia + [Vector((-p.x, p.y)) for p in meia[-2:0:-1]]
        meia = [sum((roda_[(i + j) % 600] for j in range(-lixa, lixa + 1)), Vector((0, 0))) / (2 * lixa + 1) for i in range(301)]
    if caixa:
        kx, tras, frente = caixa[0] / max(p.x for p in meia), min(p.y for p in meia), max(p.y for p in meia)
        meia = [Vector((p.x * kx, caixa[1] + (p.y - tras) * (caixa[2] - caixa[1]) / (frente - tras))) for p in meia]

    def peso(i):
        a, b, c = meia[max(i - 4, 0)], meia[i], meia[min(i + 4, 300)]
        vira = (b - a).angle(c - b, 0.0) if (b - a).length > 1e-6 and (c - b).length > 1e-6 else 0.0
        return (meia[i] - meia[i - 1]).length + 0.11 * vira
    pts = _reparte(meia, n // 2, peso)
    pts[0].x = pts[-1].x = 0.0
    return [tuple(p) for p in pts] + [(-p.x, p.y) for p in pts[-2:0:-1]]


def oval(rx, rz, n, e=2.0, z=0.0):
    """Uma elipse (e = 2) ou um retângulo redondo (e maior), na ordem da volta()."""
    pot = lambda v: math.copysign(abs(v) ** (2 / e), v)  # noqa: E731
    return [(rx * pot(math.sin(2 * math.pi * k / n)), z + rz * pot(math.cos(2 * math.pi * k / n))) for k in range(n)]


def encolhe(pts, d):
    """O mesmo contorno, `d` para dentro."""
    n, out = len(pts), []
    for i, (x, z) in enumerate(pts):
        (x0, z0), (x1, z1) = pts[i - 1], pts[(i + 1) % n]
        tx, tz = x1 - x0, z1 - z0
        c = math.hypot(tx, tz) or 1.0
        out.append((x + tz / c * d, z - tx / c * d))
    return out


def degrau(q, label, pts, perfil, cor, topo):
    """Um degrau do contorno `pts`: perfil [(quanto entra, y), ...] do chão para cima."""
    casca(q, label, [[(x, y, z) for x, z in encolhe(pts, d)] for d, y in perfil], cor, topo)


PUFE = ((0.88, 0.0), (1.0, 0.36), (0.975, 0.66), (0.88, 0.9), (0.72, 1.0))


def almofada(q, lugar, h, cor, topo, r=1.3, n=20, vivo=None, gomo=0, fundo=0.045):
    """A almofada redonda com o tampo em `lugar`, `h` de altura. cor: uma cor ou cor(i, k), da faixa i do PUFE; vivo: a cor do cordão da beirada (ou (cor,
    material)); gomo: de quantos em quantos pontos uma costura aperta a barriga. Devolve ponto(graus, t, fora) -> (ponto, normal): em cima da pele, com 0
    na frente e +90 em +X, t de 0 (o pé) a 4 (a beira do tampo)."""
    x, y1, z = lugar
    y0 = y1 - h
    v = PUFE[1][1]
    faixas = [PUFE[0], (1.0, v - 0.045 / h), (1.055, v), (1.0, v + 0.045 / h), *PUFE[2:]] if vivo else PUFE
    aneis = [volta(lambda k, f=f: r * f * (1 - (fundo if gomo and k % gomo == 0 and f > 0.85 else 0.0)), y0 + h * u, n, x, z) for f, u in faixas]

    def pinta(i, k):
        if vivo and i in (1, 2):
            return vivo
        i = i - 2 if vivo and i > 2 else i
        return cor(i, k) if callable(cor) else cor
    casca(q, "Vitrine", aneis, pinta, topo)

    def ponto(graus, t, fora=0.0):
        i = min(int(t), len(PUFE) - 2)
        (fa, va), (fb, vb) = PUFE[i], PUFE[i + 1]
        f, u = fa + (fb - fa) * (t - i), va + (vb - va) * (t - i)
        a = math.radians(graus)
        dr, dy = r * (fb - fa), h * (vb - va)
        c = math.hypot(dr, dy)
        nor = Vector((math.sin(a) * dy / c, -dr / c, math.cos(a) * dy / c))
        return Vector((x + r * f * math.sin(a), y0 + h * u, z + r * f * math.cos(a))) + nor * fora, nor
    return ponto


def remendo(q, ponto, graus, larg, t0, t1, cor, linha, torto=4.0):
    """Um retalho costurado na almofada: `larg` graus de largura, de t0 a t1 do perfil, com os pontos de linha grossa atravessando a beirada."""
    grade = [[tuple(ponto(graus + larg * u + torto * (t - t0), t, 0.045)[0]) for u in (-0.5, 0.0, 0.5)] for t in (t0, (t0 + t1) / 2, t1)]
    meio = ponto(graus, (t0 + t1) / 2)[1]
    q.aberta("Vitrine", cor, shape_pano, frente=grade, grossura=0.06, para=tuple(meio))
    pontos = []
    for g, t, dg, dt in [(graus + larg * u + torto * (t - t0), t, 0, 0.17) for t in (t0, t1) for u in (-0.25, 0.25)] + \
                        [(graus + larg * u + torto * (t0 + t1) / 2 - torto * t0, (t0 + t1) / 2, 4.6, 0) for u in (-0.5, 0.5)]:
        a, nor = ponto(g - dg, t - dt, 0.064)
        b, _ = ponto(g + dg, t + dt, 0.064)
        lado = (b - a).cross(nor).normalized() * 0.034
        pontos.append([tuple(a - lado), tuple(a + lado), tuple(b + lado), tuple(b - lado)])
    plano(q, "Vitrine", linha, pontos, tuple(meio))


def tabua_da_placa(q, nome, cor, r=0.16):
    """A tábua lisa do texto, uma peça só dela. Devolve o pincel no quadro da face (x para o lado, y subindo por ela, z para fora)."""
    meio, deita = PLACA[nome]
    q.m.separate("Placa")
    f = Q(q, meio, (-deita, 0, 0))
    f.aberta("Placa", cor, kit.shape_placa, (0, 0, -0.14), contorno=ret(*TABUA, r, 2), fundo=0.14, borda=0.04)
    return f


def moldura_da_placa(f, cor, fora=0.13, r=0.26, material="", fundo=0.2):
    f.aberta("Vitrine", cor, kit.shape_placa, (0, 0, -0.14 - fundo + 0.06), material=material, contorno=ret(TABUA[0] + 2 * fora, TABUA[1] + 2 * fora, r, 3), fundo=fundo, borda=0.05)


# --------------------------------------------------------------------------------------------------------------- 1. a do barraco do malandro

MADEIRA, MADEIRA2, MADEIRA3, MIOLO = C("DDA868"), C("C08A50"), C("EFC68C"), C("4A3026")
PORTA, PORTA2, PORTA3 = C("4DB2A6"), C("358C84"), C("7ACDBF")
LONA, LONA2, PAPELAO = C("E04A3C"), C("FFEFD2"), C("DCAA6E")
LARANJA, FOLHA, LATAO = C("FF9A2E"), C("67B352"), C("E3AE45")
ROXO, MOSTARDA, AZULAO = C("7D58CC"), C("F0B033"), C("3F7FD8")


def caixote(q, x, y, z, w, h, d, giro=0.0, seed=1, ripas=3, cores=(MADEIRA, MADEIRA2, MADEIRA3), fundo=True):
    """O caixote de feira: as ripas tortinhas, cada uma de um caixote diferente, e o escuro lá dentro."""
    rng = random.Random(seed)
    f = Q(q, (x, y, z), (0, giro, 0))
    f.box("Vitrine", MIOLO, (w - 0.24, h - 0.05, d - 0.24), (0, h / 2, 0))
    alto = (h - 0.09 * (ripas - 1)) / ripas
    for lado, comp, fora in ((0, w, d / 2), (90, d, w / 2), (-90, d, w / 2), (180, w, d / 2)):
        if lado == 180 and not fundo:
            continue
        s = Q(f, (0, 0, 0), (0, lado, 0))
        for i in range(ripas):
            yc = alto / 2 + i * (alto + 0.09)
            s.aberta("Vitrine", cores[rng.randrange(3)], kit.shape_placa, (rng.uniform(-0.03, 0.03), yc, fora - 0.12), (0, 0, rng.uniform(-1.6, 1.6)),
                     contorno=ret(comp - (0.0 if lado in (0, 180) else 0.2), alto, 0.09, 1), fundo=0.13, borda=0.035)
            if lado != 180:
                pregos = [[(u + a * 0.045, yc + b * 0.045, fora + 0.022) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))] for u in (-comp / 2 + 0.24, comp / 2 - 0.24)]
                plano(s, "Vitrine", MIOLO, pregos, (0, 0, 1))
    return f


def vitrine1():
    """A do malandro: ninguém sabe de que casa saiu essa porta."""
    nome = "VitrineTesouro1"
    m = Peca(nome, 6000, view=VIEW)
    q = Q(m)
    # o tablado: sobra de tábua de todo tamanho, cortada em roda
    rng = random.Random(8)
    larg = 1.27
    for i in range(11):
        x = (i - 5) * (larg + 0.055)
        meia = 4.3 * math.sqrt(max(0.0, 1 - (abs(x) / 8.15) ** 2.3)) + rng.uniform(-0.12, 0.08)
        cor = {2: PORTA3, 7: MOSTARDA}.get(i, (MADEIRA2, MADEIRA, MADEIRA3)[(i * 2) % 3])
        q.aberta("Vitrine", cor, kit.shape_placa, (x, 0.0, rng.uniform(-0.05, 0.05)), (-90, rng.uniform(-1.0, 1.0), 0), contorno=ret(larg, 2 * meia, 0.42, 3), fundo=0.3 + 0.03 * (i % 2), borda=0.06)
        for s in (-1, 1):
            plano(q, "Vitrine", MIOLO, [[(x + u + a * 0.055, 0.342, s * (meia - 0.42) + b * 0.055) for a, b in ((-1, 0), (0, 1), (1, 0), (0, -1))] for u in (-0.34, 0.34)], (0, 1, 0))
    piso = 0.33
    # os caixotes, e a porta deitada em cima deles
    tampo = 1.76
    alto = tampo - 0.3 - piso
    caixote(q, -4.35, piso, -1.75, 3.1, alto, 2.5, 5, seed=3)
    caixote(q, 4.35, piso, -1.75, 3.1, alto, 2.5, -6, seed=5)
    caixote(q, 0, piso, -1.8, 3.7, alto, 2.3, 0, seed=9, fundo=False)
    d = Q(q, (0, tampo - 0.3, -1.8), (0, 0, 0))
    d.aberta("Vitrine", PORTA, kit.shape_placa, (0, 0, 0), (-90, 0, 0), contorno=ret(13.0, 3.1, 0.3, 3), fundo=0.3, borda=0.07)
    for x in (-5.35, -2.2, 2.2, 5.35):  # as almofadas da porta: a moldura funda e o miolo claro
        larg_ = 1.5 if abs(x) > 3 else 1.6
        for z in (-0.72, 0.72):
            d.aberta("Vitrine", PORTA2, shape_figura, (x, 0.3, z), (90, 0, 0), pontos=ret(larg_, 1.16, 0.2, 2), alto=0.014, beira=False)
            d.aberta("Vitrine", PORTA3, shape_figura, (x, 0.3, z), (90, 0, 0), pontos=ret(larg_ - 0.32, 0.84, 0.12, 2), alto=0.05)
    # a maçaneta, que ainda gira, e as dobradiças do outro lado
    d.lathe("Vitrine", LATAO, [(0.3, 0.29), (0.3, 0.35), (0.11, 0.38), (0.11, 0.5), (0.27, 0.6), (0.29, 0.74), (0.19, 0.86), (0.0, 0.9)], (6.12, 0, 0.0), segments=10, **METAL)
    for z in (-0.95, 0.95):
        d.box("Vitrine", MIOLO, (0.16, 0.24, 0.62), (-6.55, 0.17, z), bevel=0.04)
    # o caixotinho do lugar de honra, embaixo da lona
    q.box("Vitrine", MADEIRA, (2.9, 0.32, 2.7), (0, tampo + 0.14, -1.8), bevel=0.08)
    # a lona listrada: cobre o caixotinho, cai pela frente e corre pelo tablado como tapete de gala
    alto, chao = tampo + 0.34, piso + 0.05
    caminho = [(alto, -3.12, 1.5), (alto, -1.8, 1.5), (alto, -0.52, 1.52), (alto - 0.12, -0.36, 1.55), (tampo + 0.02, -0.26, 1.62), (tampo - 0.12, -0.14, 1.66), (1.2, -0.06, 1.72),
               (0.66, 0.02, 1.82), (chao + 0.06, 0.3, 1.94), (chao, 0.85, 2.02), (chao + 0.03, 1.75, 2.04), (chao, 2.75, 2.08), (chao, 3.3, 2.1)]
    listras, col = 7, 14
    grade = []
    for i, (y, z, w) in enumerate(caminho):
        linha = []
        for j in range(col + 1):
            onda = math.cos(math.pi * j)  # a dobra de cada listra
            pendura = 0.06 if 4 <= i <= 7 else 0.0
            anda = 0.03 if i >= 8 else 0.0
            bico = 0.2 * (1 if j % 2 else 0) if i == len(caminho) - 1 else 0.0
            linha.append((w * (2 * j / col - 1), y + anda * (1 + math.sin(j * 1.3 + i)), z + pendura * onda + bico))
        ultimo = i >= 8
        ponta = lambda s, y=y, z=z, w=w, i=i: (s * (w + 0.05), piso if ultimo else (tampo if i <= 3 else y), z if ultimo or i <= 3 else z - 0.16)  # noqa: E731
        grade.append([ponta(-1)] + linha + [ponta(1)])
    for cor, resto in ((LONA, 0), (LONA2, 1)):
        faces = [[grade[i][k], grade[i + 1][k], grade[i + 1][k + 1], grade[i][k + 1]] for i in range(len(grade) - 1) for k in range(col + 2)
                 if min(max((k - 1) // 2, 0), listras - 1) % 2 == resto]
        q.aberta("Vitrine", cor, shape_faces, faces=faces)
    beira = grade[-1]
    q.aberta("Vitrine", LONA, shape_faces, faces=[[a, (a[0], piso - 0.02, a[2] + 0.02), (b[0], piso - 0.02, b[2] + 0.02), b] for a, b in zip(beira, beira[1:])])
    # as almofadas remendadas
    lugar = LUGARES[nome]
    p = almofada(q, lugar[0], 0.62, ROXO, ROXO, r=1.34, vivo=MOSTARDA, gomo=5)
    remendo(q, p, -20, 40, 1.45, 3.5, LONA, LONA2)
    remendo(q, p, 50, 34, 1.4, 3.2, MOSTARDA, LONA2, -5)
    p = almofada(q, lugar[1], 0.62, MOSTARDA, MOSTARDA, r=1.34, vivo=LONA, gomo=5)
    remendo(q, p, 26, 42, 1.45, 3.5, AZULAO, LONA2)
    remendo(q, p, -52, 34, 1.4, 3.2, FOLHA, LONA2, -4)
    p = almofada(q, lugar[2], 0.62, AZULAO, AZULAO, r=1.34, vivo=LONA2, gomo=5)
    remendo(q, p, -26, 42, 1.45, 3.5, LONA, LONA2)
    remendo(q, p, 48, 34, 1.4, 3.2, MOSTARDA, LONA2, 5)
    # o caixote de laranja, que veio junto
    f = caixote(q, 4.95, piso, 1.75, 2.3, 0.74, 1.7, -14, seed=12, ripas=2)
    for i, (u, w, r) in enumerate(((-0.68, -0.3, 0.42), (0.06, -0.36, 0.43), (0.72, -0.26, 0.4), (-0.36, 0.36, 0.42), (0.42, 0.34, 0.43), (0.02, 0.0, 0.42))):
        f.sphere("Vitrine", LARANJA, r, (u, 0.78 if i < 5 else 1.24, w), segments=9, rings=5)
        f.aberta("Vitrine", FOLHA, kit.shape_torno, (u + 0.06, (0.78 if i < 5 else 1.24) + r - 0.02, w), (12, 40 * i, 16), perfil=[(0.1, 0.0), (0.0, 0.08)], seg=5)
    # a placa de papelão, com o fundo de outro papelão e a fita que segura os dois, encostada em dois tocos
    f = tabua_da_placa(q, nome, PAPELAO, r=0.12)
    f.aberta("Vitrine", MADEIRA2, kit.shape_placa, (0.03, -0.02, -0.25), (0, 0, 2.2), contorno=ret(TABUA[0] + 0.14, TABUA[1] + 0.12, 0.1, 1), fundo=0.13, borda=0.02)
    for s in (-1, 1):
        f.box("Vitrine", LONA2, (0.42, 0.1, 0.32), (s * 1.24, 0.475, -0.13), rot=(0, 0, s * 3))
        q.box("Vitrine", MADEIRA2, (0.42, 0.62, 0.42), (s * 0.95, piso + 0.28, 3.12), rot=(0, 14 * s, 0), bevel=0.06)
    return m


# ------------------------------------------------------------------------------------------------------------------- 2. a da casinha da vó

MEL, MEL2, MEL3 = C("CF8A4B"), C("A8652F"), C("E6AE6C")
CREME, CROCHE, CROCHE2, GEMA = C("F6DFB2"), C("FFF3DC"), C("E98A8E"), C("F0B347")
LOUCA, BARRO, BARRO2 = C("4F8FD6"), C("CF7448"), C("A9532F")
TAPETE = (C("C9544B"), CREME, C("4E9C8D"), CREME, CROCHE2)


def na_casca(q, label, cor, x, z, r, a0, a1, y0, y1, fora, col=4, grossura=0.07, redondo=0.0):
    """Uma almofada de madeira na barriga redonda do móvel: de a0 a a1 graus (0 na frente), de y0 a y1. redondo: quanto a de cima e a de baixo fogem nas quinas."""
    linhas = []
    for t, foge in ((0.0, 1.0), (0.16, 0.25), (0.84, 0.25), (1.0, 1.0)) if redondo else ((0.0, 0.0), (1.0, 0.0)):
        encurta = redondo * foge
        linhas.append([(x + (r + fora) * math.sin(math.radians(a)), y0 + (y1 - y0) * t, z + (r + fora) * math.cos(math.radians(a)))
                       for a in (a0 + encurta + (a1 - a0 - 2 * encurta) * j / col for j in range(col + 1))])
    a = math.radians((a0 + a1) / 2)
    q.aberta(label, cor, shape_pano, frente=linhas, grossura=grossura, para=(math.sin(a), 0, math.cos(a)))


def puxador(q, cor, x, z, r, graus, y, tam=0.13):
    a = math.radians(graus)
    f = Q(q, (x + r * math.sin(a), y, z + r * math.cos(a)), (0, graus, 0))
    f.lathe("Vitrine", cor, [(tam * 0.5, 0.0), (tam * 0.5, tam * 0.7), (tam, tam * 1.1), (tam * 0.95, tam * 1.8), (0.0, tam * 2.2)], rot=(90, 0, 0), segments=8)


def paninho(q, x, z, r, y, cai=0.36, bicos=9):
    """O paninho de crochê: assenta no tampo redondo de raio r e pendura em bicos, com o ponto vazado e a carreira cor-de-rosa."""
    n = bicos * 4
    bico = lambda k: (0.0, 0.75, 1.0, 0.75)[k % 4]  # noqa: E731
    fora = volta(r + 0.1, 0, n, x, z)
    aneis = [[(px, y - 0.1 - cai * (0.3 + 0.7 * bico(k)) - 0.1, pz) for k, (px, _, pz) in enumerate(fora)],
             [(px, y - 0.1 - cai * (0.3 + 0.7 * bico(k)), pz) for k, (px, _, pz) in enumerate(fora)],
             volta(r + 0.05, y - 0.03, n, x, z), volta(r - 0.12, y + 0.035, n, x, z), volta(1.1, y + 0.035, n, x, z)]
    casca(q, "Vitrine", aneis, [CROCHE2, CROCHE, CROCHE, CROCHE])
    furos = []
    for b in range(bicos):  # os furinhos do ponto: três em cada bico
        for k, alto, tam in ((1.35, 0.38, 0.055), (2, 0.62, 0.075), (2.65, 0.38, 0.055)):
            a = 2 * math.pi * (4 * b + k) / n
            c, e = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
            p = Vector((x, y - 0.08 - cai * alto, z)) + c * (r + 0.1)
            furos.append(([tuple(p + e * u + Vector((0, v, 0))) for u, v in ((-tam, 0), (0, -tam), (tam, 0), (0, tam))], tuple(c)))
    for pts, para in furos:
        plano(q, "Vitrine", MEL2, [pts], para)


def barriga(q, x, z, r, y0, y1, n=22):
    """Um gomo do aparador: o corpo de torno, a cintura e o tampo de beirada gorda, em cima de três pés de bola."""
    torno(q, "Vitrine", x, z, [(r - 0.16, y0), (r + 0.02, y0 + 0.12), (r - 0.07, y0 + 0.24), (r - 0.07, y1 - 0.2)], n, [MEL2, MEL2, MEL])
    torno(q, "Vitrine", x, z, [(r - 0.08, y1 - 0.24), (r + 0.1, y1 - 0.18), (r + 0.1, y1 - 0.04), (r, y1)], n, MEL3, topo=MEL3)
    for g in (-38, 38, 180):
        a = math.radians(g)
        q.aberta("Vitrine", MEL2, kit.shape_torno, (x + (r - 0.42) * math.sin(a), 0.1, z + (r - 0.42) * math.cos(a)), perfil=[(0.14, 0.0), (0.25, 0.13), (0.16, 0.27), (0.22, 0.4)], seg=6, topo=False)


def vitrine2():
    """A da vó: o que é roubado também merece um paninho embaixo."""
    nome = "VitrineTesouro2"
    m = Peca(nome, 6000, view=VIEW)
    q = Q(m)
    lugar = LUGARES[nome]
    # o tapete trançado: uma carreira gorda de cada cor
    beira, passo = oval(7.3, 4.35, 36, 2.15), 0.72
    aneis, cores = [], []
    for i, cor in enumerate(TAPETE[:4]):
        aneis += [[(x, y, z) for x, z in encolhe(beira, i * passo + e)] for e, y in (((0.0, 0.0), (0.12, 0.15)) if i == 0 else ((0.0, 0.08),)) + ((0.4, 0.18),)]
        cores += [cor] * (3 if i == 0 else 2)
    aneis.append([(x, 0.08, z) for x, z in encolhe(beira, 4 * passo)])
    casca(q, "Vitrine", aneis, cores, topo=TAPETE[4])
    # o aparador de três barrigas
    for (x, y, z), r in zip(lugar[:3], (1.86, 1.62, 1.62)):
        z -= 0.05
        tampo, alto = y - 0.46, 0.46
        barriga(q, x, z, r, 0.45, tampo)
        paninho(q, x, z, r + 0.1, tampo, cai=0.4 if x == 0 else 0.32, bicos=11 if x == 0 else 9)
        xadrez = (lambda i, k: CROCHE2 if (k // 2 + i) % 2 else CROCHE) if x == 0 else (lambda i, k: LOUCA if (k // 2 + i) % 2 else CROCHE)
        almofada(q, (x, y, lugar[0][2]), alto, xadrez, CROCHE2 if x == 0 else LOUCA, r=1.3, n=20, vivo=CROCHE2 if x == 0 else LOUCA)
        rf = r - 0.07
        if x == 0:  # as duas portinhas com o coração vazado
            for s in (-1, 1):
                a0, a1 = sorted((s * 3, s * 46))
                na_casca(q, "Vitrine", CREME, x, z, rf, a0, a1, 0.82, tampo - 0.66, 0.07, col=5, redondo=4)
                puxador(q, LOUCA, x, z, rf + 0.06, s * 9.5, 1.12, 0.11)
        else:
            na_casca(q, "Vitrine", CREME, x, z, rf, -44, 44, 0.8, tampo - 0.6, 0.07, col=6, redondo=3)
            for g in (-20, 20):
                puxador(q, LOUCA, x, z, rf + 0.06, g, (tampo + 0.2) / 2, 0.12)
    for s in (-1, 1):  # o que emenda uma barriga na outra
        q.box("Vitrine", MEL, (1.6, 1.12, 1.9), (s * 2.3, 1.1, -2.1), bevel=0.05)
        q.box("Vitrine", MEL3, (1.5, 0.16, 2.1), (s * 2.3, 1.72, -2.1), bevel=0.06)
        na_casca(q, "Vitrine", CREME, s * 2.3, -7.0, 5.85, -3.2, 3.2, 0.84, 1.5, 0.03, col=1)
    # o pufe de crochê
    x, y, z = lugar[3]
    gomos = lambda r: (lambda k: r * (1.0 if k % 2 else 0.945))  # noqa: E731
    h = y - 0.1
    torno(q, "Vitrine", x, z, [(gomos(1.12), 0.1), (gomos(1.38), 0.1 + h * 0.3), (gomos(1.42), 0.1 + h * 0.56), (gomos(1.28), 0.1 + h * 0.84), (0.98, y)], 24,
          [GEMA, CROCHE, GEMA, GEMA], topo=GEMA)
    # o vasinho
    x, z = -5.2, 1.75
    q.lathe("Vitrine", CROCHE, [(0.3, 0.1), (0.42, 0.18), (0.5, 0.5), (0.44, 0.52), (0.0, 0.5)], (x, 0, z), segments=12)
    torno(q, "Vitrine", x, z, [(0.5, 0.48), (0.55, 0.62), (0.55, 0.74), (0.52, 0.84), (0.62, 0.9), (0.62, 1.0), (0.5, 1.0), (0.46, 0.9)], 12, [LOUCA, LOUCA, CROCHE, CROCHE, LOUCA, LOUCA, MEL2], topo=MEL2)
    for g, inc, tam, cor in ((10, 54, 0.64, FOLHA), (85, 58, 0.6, FOLHA), (160, 50, 0.64, FOLHA), (235, 60, 0.62, FOLHA), (305, 54, 0.64, FOLHA), (40, 14, 0.66, FOLHA)):
        f = Q(q, (x, 0.92, z), (0, g, 0))
        f = Q(f, (0, 0, 0), (inc, 0, 0))
        f.sphere("Vitrine", cor, tam * 0.5, (0, tam * 0.95, 0), scale=(0.66, 1.0, 0.24), segments=6, rings=5)
        f.cylinder("Vitrine", FOLHA, tam * 0.6, 0.045, (0, tam * 0.28, 0), segments=3)
    # o filtro de barro, com a torneirinha e o copo de alumínio de boca para baixo
    x, z = 5.2, 1.7
    torno(q, "Vitrine", x, z, [(0.54, 0.1), (0.66, 0.24), (0.63, 0.92), (0.7, 0.97), (0.7, 1.05), (0.61, 1.09), (0.63, 1.62), (0.7, 1.67), (0.7, 1.75), (0.3, 1.95)], 14,
          [BARRO2, BARRO, BARRO2, BARRO, BARRO2, BARRO, BARRO2, BARRO, BARRO2], topo=BARRO2)
    q.lathe("Vitrine", C("D5DDEB"), [(0.28, 1.95), (0.29, 1.98), (0.21, 2.38), (0.17, 2.42), (0.0, 2.42)], (x, 0, z), segments=10, **METAL)
    q.cylinder("Vitrine", CROCHE, 0.26, 0.07, (x, 0.42, z + 0.74), axis="Z", segments=7)
    q.lathe("Vitrine", LOUCA, [(0.06, -0.16), (0.075, 0.04), (0.13, 0.08), (0.13, 0.14), (0.0, 0.16)], (x, 0.42, z + 0.84), segments=7)
    # a placa: tábua de pão, com a beirada de croché
    f = tabua_da_placa(q, nome, C("F1C88C"), r=0.15)
    moldura_da_placa(f, MEL2, 0.12, 0.28)
    return m


# ---------------------------------------------------------------------------------------------------------------------- 3. a do sobrado

MARMORE, MARMORE2 = C("E8E1D3"), C("CEC3B2")
AZULEJO, AZULEJO2, VELUDO, VELUDO2 = C("2E62BE"), C("F1EADB"), C("27509F"), C("3A6BC4")
BRONZE = C("DDA640")


def friso(q, pts, d, y0, y1, cor, n, para=1):
    """Os losangos do azulejo, um a cada `para` pedaços do contorno, na faixa de y0 a y1 (um tico para fora dela)."""
    faixa = encolhe(pts, d - 0.014)
    faces = []
    for k in range(0, len(faixa), para):
        a, b = Vector((faixa[k][0], 0, faixa[k][1])), Vector((faixa[(k + para) % len(faixa)][0], 0, faixa[(k + para) % len(faixa)][1]))
        meio, lado = (a + b) / 2, (b - a) * 0.36
        ym, h = (y0 + y1) / 2, (y1 - y0) * 0.4
        faces.append([tuple(meio + Vector((0, ym - h, 0))), tuple(meio + lado + Vector((0, ym, 0))), tuple(meio + Vector((0, ym + h, 0))), tuple(meio - lado + Vector((0, ym, 0)))])
    q.aberta("Vitrine", cor, shape_faces, faces=faces)


def coluna3(q, x, z, y0, y1, r=1.2):
    """O pedestal de mármore canelado, com o anel de latão em cima e embaixo."""
    canela = lambda k: r * (1.0 if k % 2 else 0.885)  # noqa: E731
    torno(q, "Vitrine", x, z, [(r + 0.13, y0), (r + 0.16, y0 + 0.07), (r - 0.02, y0 + 0.16)], 24, BRONZE, material="Metal")
    torno(q, "Vitrine", x, z, [(canela, y0 + 0.13), (canela, y1 - 0.13)], 32, MARMORE)
    torno(q, "Vitrine", x, z, [(r - 0.08, y1 - 0.18), (r + 0.15, y1 - 0.09), (r + 0.12, y1)], 24, BRONZE, topo=BRONZE, material="Metal")


def vitrine3():
    """A do sobrado: mármore de escadaria, azulejo de avó rica e latão lustrado toda sexta-feira."""
    nome = "VitrineTesouro3"
    m = Peca(nome, 6000, view=VIEW)
    q = Q(m)
    lugar = LUGARES[nome]
    liso = lambda d, y0, y1: [(d, y0), (d, y1 - 0.17), (0.0, y1 - 0.13), (0.0, y1 - 0.05), (0.06, y1)]  # noqa: E731
    # três degraus em forma de flor
    um = trevo([(x, z, 2.7) for x, _, z in lugar] + [(0, 1.2, 2.6)] + [(s * 5.4, 1.9, 1.3) for s in (-1, 1)], 60, 0.4, (7.4, -4.4, 4.38))
    dois = trevo([(x, z, 2.05 if z < 0 else 1.85) for x, _, z in lugar] + [(0, 1.0, 2.0)], 60, 0.3)
    tres = trevo([(x, z, 1.66 if x else 1.86) for x, _, z in lugar[:3]] + [(s * 2.2, ATRAS - 0.2, 1.2) for s in (-1, 1)], 48, 0.25)
    faixa = lambda y1: [(0.34, y1), (0.46, y1)]  # noqa: E731  o risco azul embutido no tampo, que acompanha a beirada
    degrau(q, "Vitrine", um, liso(0.08, 0.0, 0.46) + faixa(0.46), [AZULEJO, (BRONZE, "Metal"), MARMORE, MARMORE, MARMORE, AZULEJO], MARMORE)
    friso(q, um, 0.08, 0.02, 0.29, AZULEJO2, 60)
    degrau(q, "Vitrine", dois, liso(0.08, 0.46, 0.9), [AZULEJO, (BRONZE, "Metal"), MARMORE, MARMORE], MARMORE2)
    friso(q, dois, 0.08, 0.47, 0.73, AZULEJO2, 60)
    degrau(q, "Vitrine", tres, liso(0.06, 0.9, 1.3), [MARMORE2, (BRONZE, "Metal"), MARMORE, MARMORE], MARMORE)
    # os pedestais e as almofadas de veludo azul
    for x, y, z in lugar:
        h = 0.36
        y0 = 1.3 if z < 0 else 0.9
        if y - h - y0 > 0.3:
            coluna3(q, x, z, y0, y - h)
        else:
            torno(q, "Vitrine", x, z, [(1.38, y0), (1.4, y0 + 0.05), (1.26, y - h + 0.04)], 24, BRONZE, topo=BRONZE, material="Metal")
        almofada(q, (x, y, z), h, lambda i, k: VELUDO2 if i >= 3 else VELUDO, VELUDO2, r=1.26, n=24, vivo=(BRONZE, "Metal"), gomo=4, fundo=0.03)
    # os potes de louça azul e branca, com a cinta do mesmo azulejo e a tampa de latão
    for s in (-1, 1):
        x, z = s * 5.5, 1.95
        torno(q, "Vitrine", x, z, [(0.62, 0.44), (0.62, 0.62), (0.48, 0.72)], 14, MARMORE, topo=MARMORE)
        torno(q, "Vitrine", x, z, [(0.36, 0.7), (0.3, 0.82), (0.52, 1.0), (0.62, 1.22), (0.62, 1.46), (0.5, 1.68), (0.3, 1.8), (0.3, 1.88), (0.42, 1.92), (0.34, 2.06), (0.12, 2.16)], 14,
              [AZULEJO, AZULEJO2, AZULEJO2, AZULEJO, AZULEJO2, AZULEJO2, AZULEJO, AZULEJO, AZULEJO2, AZULEJO2], topo=AZULEJO2)
        q.dome("Vitrine", BRONZE, 0.13, 0.2, (x, 2.13, z), segments=8, rings=2, **METAL)
        cinta = []
        for k in range(0, 14, 2):
            a = 2 * math.pi * (k + 1) / 14
            c, e = Vector((math.sin(a), 0, math.cos(a))) * 0.632, Vector((math.cos(a), 0, -math.sin(a)))
            cinta.append([tuple(Vector((x, 1.34 + v, z)) + c + e * u) for u, v in ((0, -0.1), (0.13, 0), (0, 0.1), (-0.13, 0))])
        q.aberta("Vitrine", AZULEJO2, shape_faces, faces=cinta)
    # a placa: latão com a face de mármore
    f = tabua_da_placa(q, nome, C("F1EADB"), r=0.15)
    moldura_da_placa(f, BRONZE, 0.12, 0.26, "Metal")
    for s in (-1, 1):
        q.box("Vitrine", BRONZE, (0.2, 0.6, 0.2), (s * 1.2, 0.7, 3.42), rot=(-20, 0, 0), bevel=0.04, **METAL)
    return m


# ------------------------------------------------------------------------------------------------------------- 4. a da mansão do patrão

NOITE, NOITE2 = C("352E48"), C("574B78")
OURO, OURO2 = C("FFC634"), C("E39A22")
CARMIM, CARMIM2, CARMIM3 = C("B5203F"), C("D23A56"), C("861430")
GEMAS = (C("35C6A4"), C("4FA8FF"))
PRETO, BRANCO = C("23243A"), C("FFFFFF")


def mascara(q, r, fundo=0.05):
    """A carinha do portão numa moeda: a moeda de ouro, a máscara, os dois olhos e o sorriso torto. A face olha para +Z e o meio dela é a origem."""
    q.aberta("Vitrine", OURO2, kit.shape_torno, (0, 0, -0.1), (90, 0, 0), material="Metal", perfil=[(r * 1.16, 0.0), (r * 1.18, 0.07), (r * 1.06, 0.13), (r * 0.98, 0.09)], seg=16, base=True, topo=False)
    q.aberta("Vitrine", OURO, kit.shape_torno, (0, 0, -0.1), (90, 0, 0), material="Metal", perfil=[(r * 1.0, 0.06), (r * 0.8, 0.12), (0, 0.16)], seg=16)
    z = 0.055
    meia = [(0.0, 0.27), (0.5, 0.37), (0.96, 0.2), (0.96, -0.15), (0.42, -0.2), (0.0, 0.01)]
    q.aberta("Vitrine", PRETO, shape_figura, (0, 0.08 * r, z - 0.05), (0, 180, 0), pontos=[(r * u, r * v) for u, v in meia] + [(-r * u, r * v) for u, v in meia[-2:0:-1]], alto=0.075)
    for s in (-1, 1):
        q.aberta("Vitrine", BRANCO, kit.shape_torno, (s * 0.44 * r, 0.17 * r, z + 0.02), (90, 0, 0), perfil=[(0.2 * r, 0.0), (0.15 * r, 0.035), (0, 0.05)], seg=9)
        q.aberta("Vitrine", PRETO, kit.shape_torno, (s * 0.44 * r + 0.05 * r, 0.15 * r, z + 0.066), (90, 0, 0), perfil=[(0.09 * r, 0.0), (0, 0.02)], seg=7)
    boca = [(-0.3, -0.5), (0.0, -0.6), (0.32, -0.5), (0.52, -0.3)]
    q.tube("Vitrine", PRETO, [(r * u, r * v, z + 0.01) for u, v in boca], r * 0.055, segments=4, cap_rings=1)


def ladraozinho(q, x, y, z, r, giro):
    """A bola de ouro do poste, de máscara de ladrão, olhando para quem chega."""
    f = Q(q, (x, y, z), (0, giro, 0))
    lat = lambda a, k=1.0: (r * k * math.cos(math.radians(a)), r * k * math.sin(math.radians(a)))  # noqa: E731
    ouro = (OURO, "Metal")
    torno(f, "Vitrine", 0, 0, [lat(-70), lat(-20, 1.03), lat(8, 1.08), lat(33, 1.03), lat(66)], 12, [ouro, PRETO, PRETO, ouro])
    f.aberta("Vitrine", OURO, kit.shape_torno, (0, 0, 0), (0, 90, 0), perfil=[lat(66), (0, r)], seg=12, **METAL)
    for s in (-1, 1):
        g = Q(f, (r * 1.05 * math.sin(math.radians(s * 25)), r * 0.12, r * 1.05 * math.cos(math.radians(s * 25))), (0, s * 25, 0))
        g.aberta("Vitrine", BRANCO, kit.shape_torno, (0, 0, 0), (90, 0, 0), perfil=[(0.27 * r, 0.02 * r), (0.2 * r, 0.12 * r), (0, 0.15 * r)], seg=8)
        g.aberta("Vitrine", PRETO, kit.shape_torno, (0.02 * r, -0.02 * r, 0.14 * r), (90, 0, 0), perfil=[(0.12 * r, 0.0), (0, 0.05 * r)], seg=6)


def vitrine4():
    """A do patrão: cordão de veludo, ouro na beirada e a carinha dele olhando para quem chega."""
    nome = "VitrineTesouro4"
    m = Peca(nome, 6000, view=VIEW)
    q = Q(m)
    lugar = LUGARES[nome]
    # o palco: a boca redonda na frente, o meio e o fundo em arco
    um = trevo([(x, z, 3.4) for x, _, z in lugar] + [(0, 2.2, 3.6)], 52, 0.9, (7.42, -4.42, 4.42))
    dois = trevo([(x, z, 1.95) for x, _, z in lugar] + [(s * 2.2, z, 1.75) for s in (-1, 1) for z in (ATRAS, FRENTE)] + [(0, 0, 2)], 48, 0.4)
    tres = trevo([(x, z, 1.7 if x else 1.95) for x, _, z in lugar[:3]] + [(s * 2.2, ATRAS - 0.1, 1.35) for s in (-1, 1)], 36, 0.25)
    beira = lambda y0, y1: [(0.1, y0), (0.1, y1 - 0.19), (-0.03, y1 - 0.12), (0.0, y1 - 0.03), (0.08, y1)]  # noqa: E731
    cor = [CARMIM3, (OURO, "Metal"), (OURO, "Metal"), NOITE2]
    degrau(q, "Vitrine", um, beira(0.0, 0.52) + [(0.36, 0.52), (0.45, 0.52)], cor + [NOITE, (OURO2, "Metal")], NOITE)
    degrau(q, "Vitrine", dois, beira(0.52, 0.98), cor, NOITE2)
    degrau(q, "Vitrine", tres, beira(0.98, 1.42), cor, NOITE)
    # a franja de ouro, em meia-lua, no espelho dos dois degraus da frente
    for pts, y in ((um, 0.33), (dois, 0.79)):
        linha = encolhe(pts, 0.075)
        faces = []
        for k in range(0, len(linha), 2):
            a, b, c = (Vector((linha[j % len(linha)][0], y, linha[j % len(linha)][1])) for j in (k, k + 1, k + 2))
            baixo = lambda p, h: p - Vector((0, h, 0))  # noqa: E731
            faces += [[a, baixo(a.lerp(b, 0.5), 0.17), baixo(b, 0.23), b], [b, baixo(b, 0.23), baixo(b.lerp(c, 0.5), 0.17), c]]
        q.aberta("Vitrine", OURO, shape_faces, material="Metal", faces=[[tuple(p) for p in f] for f in faces])
    # os pedestais e as almofadas de veludo
    for x, y, z in lugar:
        h = 0.42
        y0, y1 = (1.42 if z < 0 else 0.98), y - 0.42
        if y1 - y0 > 0.3:
            gomo = lambda f: (lambda k: f * (1.0 if k % 2 else 0.94))  # noqa: E731
            torno(q, "Vitrine", x, z, [(1.36, y0), (1.38, y0 + 0.06), (1.24, y0 + 0.13)], 20, OURO, material="Metal")
            for i, g in enumerate((-60, -30, 0, 30, 60) if x == 0 else (-40, 0, 40)):  # as pedras cravadas na barriga do pedestal
                a = math.radians(g)
                q.aberta("Vitrine", GEMAS[i % 2], kit.shape_torno, (x + 1.27 * math.sin(a), y0 + (y1 - y0) * 0.45, z + 1.27 * math.cos(a)), (90, g, 0),
                         perfil=[(0.17, 0.0), (0.12, 0.1), (0.0, 0.13)], seg=6)
            torno(q, "Vitrine", x, z, [(gomo(1.24), y0 + 0.11), (gomo(1.3), y0 + (y1 - y0) * 0.45), (gomo(1.16), y1 - 0.12)], 20, NOITE2)
            torno(q, "Vitrine", x, z, [(1.12, y1 - 0.16), (1.4, y1 - 0.04), (1.3, y1 + 0.05)], 20, OURO, topo=OURO2, material="Metal")
        else:
            torno(q, "Vitrine", x, z, [(1.46, y0), (1.32, y1 + 0.05)], 22, OURO, topo=OURO2, material="Metal")
        almofada(q, (x, y, z), h, lambda i, k: CARMIM2 if i >= 3 else CARMIM, CARMIM2, r=1.3, n=20, vivo=(OURO, "Metal"), gomo=0)
    # o cordão de veludo nos postes de carinha mascarada
    for s in (-1, 1):
        postes = [(s * 2.8, 3.98, 6), (s * 6.95, 1.0, 50)]
        for x, z, giro in postes:
            q.aberta("Vitrine", OURO, kit.shape_torno, (x, 0, z), material="Metal", perfil=[(0.36, 0.5), (0.33, 0.62), (0.1, 0.72), (0.085, 1.58), (0.18, 1.72), (0.08, 1.86)], seg=8, topo=False)
            ladraozinho(q, x, 2.1, z, 0.36, s * giro)
        (x0, z0, _), (x1, z1, _) = postes
        pts = []
        for i in range(9):  # o cordão acompanha a boca do palco e pesa no meio
            t = i / 8
            meio = (s * 6.6, 3.75)
            pts.append(((1 - t) ** 2 * x0 + 2 * t * (1 - t) * meio[0] + t * t * x1, 1.66 - 0.62 * (4 * t * (1 - t)) ** 0.8, (1 - t) ** 2 * z0 + 2 * t * (1 - t) * meio[1] + t * t * z1))
        q.sweep("Vitrine", CARMIM, pts, 0.12, segments=5, caps=False)
    # a placa de ouro, com a carinha em cima
    f = tabua_da_placa(q, nome, C("FFF0CE"), r=0.15)
    moldura_da_placa(f, OURO, 0.13, 0.28, "Metal")
    mascara(Q(q, (0, 1.56, 3.56), (-16, 0, 0)), 0.45)
    return m


def build():
    return [vitrine1(), vitrine2(), vitrine3(), vitrine4()]


def grava():
    """O avenida/art/tesouros.json que o jogo e o teste leem."""
    dados = {nome: [list(p) for p in lugares] for nome, lugares in LUGARES.items()}
    dados["Placa"] = {nome: {"Meio": list(meio), "Inclina": deita} for nome, (meio, deita) in PLACA.items()}
    with open(JSON, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v)}" for k, v in dados.items()) + "\n}\n")


if __name__ == "__main__":
    if "--json" in sys.argv:
        grava()
    else:
        lp.run(build)
