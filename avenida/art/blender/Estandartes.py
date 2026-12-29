"""Os três estandartes de colocação dos Tesouros: ficam ao lado da vitrine das bases com os melhores tesouros da praça, para se ver de longe quem está ganhando.

A origem é o chão, no meio do pé; a frente é +Z (a praça), e o número lê dos dois lados. Cabem em x de -1,5 a 1,5 e z de -1 a 1. Sem letra nem palavra.

  EstandarteTesouro1   o de ouro (8,5 de altura): a medalha na coroa de louros, o laço vermelho e, em cima, a coroinha torta de ladrão, de máscara
  EstandarteTesouro2   o de prata (7): a roseta de fita azul pregueada, com as duas pontas compridas penduradas
  EstandarteTesouro3   o de bronze (6): a medalha de esportista, baixinha e gorda, com a fita verde larga subindo dela

Tudo tem o rótulo Estandarte. No quadro da vitrine (Tesouros.py) eles ficam em LUGAR, à esquerda dela.

Rodar: python3 avenida/art/blender/build_all.py Estandartes"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import LojinhasKit as kit  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Peca, Q  # noqa: E402
from Tesouros import BRANCO, CARMIM, CARMIM2, NOITE, OURO, PRETO, casca, shape_faces, torno, volta  # noqa: E402

VIEW = (0.4, 0.15, 1.4)
LUGAR = (-9.4, 0.0, -1.0)  # o meio do pé, no quadro da vitrine
LIMITE = 2500
R = "Estandarte"
METAL = "Metal"

PRATA, PRATA2 = C("C9D2E2"), C("EEF2F9")
COBRE, COBRE2 = C("C47A45"), C("FFCB98")
OURO_CLARO = C("FFDC6B")
AZUL, AZUL2, VERDE, VERDE2 = C("2F62C4"), C("234A9A"), C("2F9A63"), C("1F6E48")


def elipse(cx, cy, rx, ry, a0, a1, n):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# os traços de cada número, pela linha do meio, com 1,86 de altura (o traço gordo completa os 2,4)
NUMEROS = {
    1: [[(-0.4, 0.52), (0.02, 0.88)], [(0.08, 0.93), (0.08, -0.93)], [(-0.46, -0.93), (0.62, -0.93)]],
    2: [elipse(0.0, 0.4, 0.58, 0.53, 165, -30, 8) + [(-0.02, -0.4), (-0.5, -0.88)], [(-0.56, -0.93), (0.62, -0.93)]],
    3: [elipse(-0.02, 0.46, 0.5, 0.47, 150, -75, 7) + [(-0.16, 0.0)], [(-0.16, 0.0)] + elipse(-0.02, -0.43, 0.6, 0.5, 75, -155, 8)],
}


def numero(q, n, cor, z, k=1.0, r=0.27):
    """O número de bexiga, gordo, na frente e atrás da medalha (cada lado lê certo)."""
    for giro in (0, 180):
        f = Q(q, (0, 0, 0), (0, giro, 0), (k, k, 0.72))
        for traco in NUMEROS[n]:
            f.tube(R, cor, [(x, y, z / 0.72) for x, y in traco], r, segments=8, cap_rings=2)


def medalha(q, metal, esmalte, r, n=28):
    """A medalha das duas faces: a borda gorda de metal e o esmalte no meio."""
    for giro in (0, 180):
        f = Q(q, (0, 0, 0), (0, giro, 0))
        f.aberta(R, metal, kit.shape_torno, (0, 0, 0), (90, 0, 0), material=METAL, perfil=[(r, 0.0), (r - 0.03, 0.16), (r - 0.12, 0.25), (r - 0.21, 0.17)], seg=n, topo=False)
        f.aberta(R, esmalte, kit.shape_torno, (0, 0, 0), (90, 0, 0), perfil=[(r - 0.21, 0.17), (r * 0.5, 0.2)], seg=n)


def louro(q, cor, r, angulos, tam=0.52, abre=24):
    """Os ramos de louro: folhas gordinhas subindo dos dois lados. angulos: graus a partir de baixo (0) até em cima (180)."""
    for s in (-1, 1):
        for i, a in enumerate(angulos):
            t = math.radians(a)
            x, y = s * r * math.sin(t), -r * math.cos(t)
            f = Q(q, (x, y, 0), (0, 0, s * (a - 90 + (-abre if i % 2 else abre * 0.3))))
            f.sphere(R, cor, 0.5 * tam, (0, 0.06, 0), scale=(0.46, 1.0, 0.54), segments=5, rings=4, material=METAL)


def fita(q, cor, pontos, larg, bico=0.0, grossa=0.09):
    """Uma ponta de fita que cai pela linha de pontos (x, y, z), cortada em V no fim; tem os dois lados."""
    esq, dir_ = [], []
    for i, (x, y, z) in enumerate(pontos):
        fim = i == len(pontos) - 1
        esq.append((x - larg / 2, y, z))
        dir_.append((x + larg / 2, y, z))
        if fim:
            ponta = (x, y + bico, z)
    faces = []
    for lado in (grossa / 2, -grossa / 2):
        poe = lambda p: (p[0], p[1], p[2] + lado)  # noqa: B023, E731
        for i in range(len(pontos) - 1):
            a, b, c, d = poe(esq[i]), poe(dir_[i]), poe(dir_[i + 1]), poe(esq[i + 1])
            if i == len(pontos) - 2 and bico:
                p, m = poe(ponta), poe(tuple((u + v) / 2 for u, v in zip(esq[i], dir_[i])))
                novas = [[a, d, p, m], [m, p, c, b]]
            else:
                novas = [[a, d, c, b]]
            faces += novas if lado > 0 else [f[::-1] for f in novas]
    borda = [esq[0], *esq[1:]] + ([ponta] if bico else []) + dir_[::-1]
    for a, b in zip(borda, borda[1:] + borda[:1]):
        faces.append([(a[0], a[1], a[2] - grossa / 2), (b[0], b[1], b[2] - grossa / 2), (b[0], b[1], b[2] + grossa / 2), (a[0], a[1], a[2] + grossa / 2)])
    q.aberta(R, cor, shape_faces, faces=faces)


def pe(q, metal, pedra, r=0.96, n=18):
    """O pé redondo de dois degraus, com o anel de metal."""
    torno(q, R, 0, 0, [(r, 0.0), (r, 0.2), (r - 0.07, 0.28)], n, pedra, topo=pedra)
    torno(q, R, 0, 0, [(r - 0.18, 0.27), (r - 0.16, 0.34), (r - 0.24, 0.42)], n, metal, topo=metal, material=METAL)
    torno(q, R, 0, 0, [(r - 0.3, 0.41), (r - 0.3, 0.56), (r - 0.38, 0.62)], n, pedra, topo=pedra)


def coroinha(q, y, torta=13):
    """A coroa de ladrão, torta para o lado: cinco pontas de bola, o veludo por dentro e a máscara com os dois olhos, na frente e atrás."""
    f = Q(q, (0.06, y, 0), (0, 0, -torta))
    n = 20
    ponta = lambda k: (0.0, 0.16, 0.42, 0.16)[k % 4]  # noqa: E731
    aneis = [volta(0.6, 0.0, n), volta(0.66, 0.1, n), volta(0.63, 0.44, n), [(x, 0.5 + ponta(k), z) for k, (x, _, z) in enumerate(volta(0.72, 0, n))]]
    casca(f, R, aneis, [(OURO, METAL), PRETO, (OURO, METAL)])
    casca(f, R, [aneis[3], volta(0.5, 0.44, n)], (OURO, METAL))
    f.aberta(R, OURO, shape_faces, material=METAL, faces=[aneis[0][::-1]])  # o fundo, que se vê de baixo
    f.dome(R, CARMIM2, 0.53, 0.42, (0, 0.42, 0), segments=9, rings=3)
    for k in range(5):
        a = 2 * math.pi * (4 * k + 2) / n
        f.sphere(R, OURO, 0.125, (0.72 * math.sin(a), 1.0, 0.72 * math.cos(a)), segments=7, rings=4, material=METAL)
    for lado in (0, 180):
        for s in (-1, 1):
            g = Q(f, (0, 0, 0), (0, lado + s * 23, 0))
            g.aberta(R, BRANCO, kit.shape_torno, (0, 0.28, 0.63), (90, 0, 0), perfil=[(0.155, 0.0), (0.12, 0.06), (0, 0.08)], seg=8)
            g.aberta(R, PRETO, kit.shape_torno, (0.02, 0.265, 0.7), (90, 0, 0), perfil=[(0.07, 0.0), (0, 0.025)], seg=6)


def estandarte1():
    m = Peca("EstandarteTesouro1", LIMITE, view=VIEW)
    q = Q(m)
    pe(q, OURO, NOITE)
    y = 5.86
    torno(q, R, 0, 0, [(0.5, 0.6), (0.3, 0.84), (0.25, 1.1), (0.25, 3.5), (0.38, 3.64), (0.38, 3.8), (0.25, 3.94), (0.25, y - 1.2)], 10, (OURO, METAL))
    f = Q(q, (0, y, 0))
    medalha(f, OURO, CARMIM, 1.24, 26)
    numero(f, 1, OURO_CLARO, 0.26)
    louro(f, OURO, 1.32, (28, 53, 78, 103, 128, 153), 0.6)
    # o laço no pé da medalha: as duas alças gordas, o nó e as pontas
    for s in (-1, 1):
        q.sphere(R, CARMIM2, 0.4, (s * 0.48, y - 1.5, 0), rot=(0, 0, s * 20), scale=(1.15, 0.66, 0.72), segments=9, rings=6)
        fita(q, CARMIM2, [(s * 0.2, y - 1.6, 0.0), (s * 0.5, y - 2.15, 0.04), (s * 0.74, y - 2.9, -0.02)], 0.5, 0.22)
    q.sphere(R, CARMIM, 0.27, (0, y - 1.5, 0), scale=(1, 1.05, 1.25), segments=9, rings=6)
    coroinha(q, y + 1.36)
    return m


def estandarte2():
    m = Peca("EstandarteTesouro2", LIMITE, view=VIEW)
    q = Q(m)
    pe(q, PRATA, AZUL2)
    y = 5.22
    torno(q, R, 0, 0, [(0.48, 0.6), (0.24, 0.8), (0.24, 1.3), (0.36, 1.42), (0.36, 1.56), (0.24, 1.68), (0.24, y - 1.1)], 12, (PRATA, METAL))
    f = Q(q, (0, y, 0))
    # a roseta: a fita pregueada em volta, uma prega clara e uma escura
    n = 44
    prega = lambda k: 0.1 if k % 2 else -0.02  # noqa: E731
    roda = lambda r, z, k: (r * math.sin(2 * math.pi * k / n), r * math.cos(2 * math.pi * k / n), z)  # noqa: E731
    aneis = [[roda(1.0, 0.16, k) for k in range(n)], [roda(1.49 if k % 2 else 1.4, 0.05 + prega(k), k) for k in range(n)],
             [roda(1.49 if k % 2 else 1.4, -0.05 - prega(k), k) for k in range(n)], [roda(1.0, -0.16, k) for k in range(n)]]
    casca(f, R, aneis, lambda i, k: AZUL if k // 2 % 2 else PRATA2)
    medalha(f, PRATA, AZUL2, 1.16, 26)
    numero(f, 2, PRATA2, 0.26, 0.94)
    louro(f, PRATA, 1.2, (24, 46, 68, 90), 0.5)
    for s in (-1, 1):
        fita(q, AZUL, [(s * 0.34, y - 1.05, 0.0), (s * 0.5, y - 2.1, 0.05), (s * 0.72, y - 3.25, -0.03)], 0.62, 0.3)
    q.sphere(R, PRATA, 0.2, (0, y + 1.58, 0), segments=9, rings=6, material=METAL)
    return m


def estandarte3():
    m = Peca("EstandarteTesouro3", LIMITE, view=VIEW)
    q = Q(m)
    pe(q, COBRE, VERDE2)
    y = 2.98
    torno(q, R, 0, 0, [(0.52, 0.6), (0.34, 0.84), (0.34, y - 1.2)], 12, (COBRE, METAL))
    f = Q(q, (0, y, 0))
    medalha(f, COBRE, VERDE2, 1.27, 26)
    numero(f, 3, COBRE2, 0.26)
    louro(f, COBRE, 1.33, (24, 48, 72, 96), 0.56)
    # a fita larga que sobe da argola, com a listra clara e a barra de cima
    q.torus(R, COBRE, 0.24, 0.09, (0, y + 1.36, 0), rot=(90, 0, 0), segments=12, tube_segments=6, material=METAL)
    for (x0, x1), cor in (((-1.0, -0.36), VERDE), ((-0.36, 0.36), COBRE2), ((0.36, 1.0), VERDE)):
        b0, b1 = x0 * 0.5, x1 * 0.5
        baixo, alto, g = y + 1.5, 5.62, 0.09
        a, b, c, d = (b0, baixo), (b1, baixo), (x1, alto), (x0, alto)
        faces = [[(*p, g) for p in (a, b, c, d)], [(*p, -g) for p in (d, c, b, a)], [(*a, -g), (*b, -g), (*b, g), (*a, g)]]
        faces += [[(*a, g), (*d, g), (*d, -g), (*a, -g)]] if x0 < -0.9 else [[(*b, -g), (*c, -g), (*c, g), (*b, g)]] if x1 > 0.9 else []
        q.aberta(R, cor, shape_faces, faces=faces)
    q.capsule(R, COBRE, 2.06, 0.19, (0, 5.7, 0), rot=(0, 0, 90), segments=10, rings=3, material=METAL)
    q.sphere(R, COBRE, 0.16, (0, 5.92, 0), segments=8, rings=5, material=METAL)
    return m


def build():
    return [estandarte1(), estandarte2(), estandarte3()]


if __name__ == "__main__":
    lp.run(build)
