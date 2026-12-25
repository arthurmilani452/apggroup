"""As duas peças de rua do cartão do ladrão e da quadrilha (contratos cartao.md e quadrilha.md). Frente para -Z (+X é a esquerda de quem olha).

  PlacaCartao         a plaquinha ao lado da porta de cada loja: duas tábuas de caixote, uma mais comida que a outra, num prego torto. O meio das
                      COSTAS é o zero. 2,6 x 1,9 x 0,3, até 250 triângulos.
      Cartao          a face lisa e escura onde a tela põe o cartão (ou o contorno vazio): 2,06 x 1,416, de frente, em z = -0,3
      Tabua, Tabua2, Prego
  BandeiraQuadrilha   a bandeira do portão da base: o cabo de vassoura, com uma coxinha dourada na ponta. O pé do mastro é o zero e o pano vai para a
                      direita de quem olha (-X), com o mastro no eixo Y. Até 300 triângulos.
      Pano            4,6 x 3,1, liso dos dois lados, claro: o jogo pinta na cor do bando e põe o emblema no meio
      Bainha, Mastro, Coxinha, Corda

Rodar: python3 avenida/art/blender/build_all.py Desenhos"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import LojinhasKit as k  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import METAL, Peca, Q, ret, roda, shape_aneis, voltas  # noqa: E402

TABUA, TABUA2, FUNDO = C("B27642"), C("9A6236"), C("6E4326")  # as tábuas e o lugar do cartão, escuro para o contorno claro aparecer
FERRO, FERRO2 = C("8C93A6"), C("C3CADA")
PANO, BAINHA, CABO, CORDA = C("F4F1EA"), C("FFE9C4"), C("B9773F"), C("8A5A34")
OURO = C("FFC634")

FACE = (2.06, 1.416)  # o cartão: a mesma proporção do desenho, 512 x 352
BOARD = (2.6, 1.9, 0.3)
CLOTH = (4.6, 3.1)  # a largura e a altura do pano
POLE, TOP = 10.4, 10.0  # o alto do mastro e o do pano


def placa_cartao():
    m = Peca("PlacaCartao", 270, view=(0.45, 0.25, -1.4))
    q = Q(m)
    # as duas tábuas (de quem olha, a esquerda é +X): as pontas tortas e comidas de quem já foi caixote de feira
    cima = [(1.24, 0.16), (1.3, 0.42), (1.2, 0.78), (1.02, 0.95), (-0.86, 0.95), (-1.06, 0.84), (-1.02, 0.66), (-1.24, 0.6), (-1.28, 0.2), (-1.16, 0.02), (1.14, 0.02)]
    baixo = [(1.1, -0.02), (1.22, -0.16), (1.16, -0.44), (1.26, -0.6), (1.2, -0.86), (1.02, -0.95), (-1.1, -0.95), (-1.3, -0.8), (-1.3, -0.28), (-1.18, -0.04)]
    for nome, cor, contorno, z in (("Tabua", TABUA, cima, 0.28), ("Tabua2", TABUA2, baixo, 0.25)):
        q.aberta(nome, cor, k.shape_placa, rot=(0, 180, 0), contorno=[(-x, y) for x, y in contorno], fundo=z, borda=0.07, material="Wood")
    # o lugar do cartão: liso, de frente, um dedinho para fora das tábuas
    q.aberta("Cartao", FUNDO, k.shape_placa, pos=(0, 0, -0.22), rot=(0, 180, 0), contorno=ret(FACE[0], FACE[1], 0.17, 2), fundo=0.08, costas=False)
    # o prego: entra na tábua de cima e entorta para o alto
    pts = [(0.05, 0.8, -0.24), (0.05, 0.83, -0.37), (0.0, 0.98, -0.42), (-0.06, 1.12, -0.38)]
    q.aberta("Prego", FERRO, shape_aneis, aneis=voltas(pts, [0.055] * 4, 5), material="Metal")
    q.aberta("Prego", FERRO, k.shape_torno, pos=(-0.055, 1.1, -0.385), rot=(16, 0, 24), perfil=[(0.15, 0.0), (0.155, 0.045), (0.08, 0.085), (0, 0.09)], seg=8, base=True, material="Metal")
    m.pivot()
    return m


def bandeira():
    m = Peca("BandeiraQuadrilha", 300, view=(0.45, 0.2, -1.4))
    w, h = CLOTH
    y0, y1 = TOP - h, TOP
    m.spin("Pano", (0, TOP - h / 2, 0), (0, 1, 0))  # o pano balança em volta do mastro
    q = Q(m)
    # o mastro é um cabo de vassoura, com a ponta de uma coxinha de ouro
    q.aberta("Mastro", CABO, k.shape_torno, perfil=[(0.19, 0.0), (0.17, POLE - 0.1), (0, POLE - 0.06)], seg=7, material="Wood")
    q.aberta("Coxinha", OURO, k.shape_torno, pos=(0, POLE - 0.22, 0), perfil=[(0.2, 0.0), (0.43, 0.16), (0.44, 0.42), (0.21, 0.78), (0, 1.16)], seg=8, base=True, material="Metal")
    # o pano: liso dos dois lados, com o rabo de andorinha na ponta (de quem olha, a ponta é a da direita, -X)
    a, b, meio = -0.1, -0.1 - w - 0.132, (y0 + y1) / 2  # o arredondado come 0,132 da ponta
    contorno = lp.rounded_outline([(a, y0), (a, y1), (b, y1), (b + 0.62, meio), (b, y0)], [0.1, 0.1, 0.24, 0, 0.24], 2)
    q.aberta("Pano", PANO, k.shape_almofada, contorno=contorno, w0=-0.09, w1=0.09, borda=0.08, passos=1)
    # a bainha que abraça o mastro, com a corda em cima e embaixo
    q.aberta("Bainha", BAINHA, k.shape_torno, pos=(0, y0 + 0.08, 0), perfil=[(0.2, 0.0), (0.29, 0.06), (0.29, h - 0.22), (0.2, h - 0.16)], seg=7, topo=False)
    for y in (y0 - 0.02, y1 - 0.12):
        q.aberta("Corda", CORDA, k.shape_torno, pos=(0, y, 0), perfil=[(0.19, 0.0), (0.32, 0.08), (0.19, 0.16)], seg=6, topo=False)
    m.pivot()
    return m


def build():
    return [placa_cartao(), bandeira()]


if __name__ == "__main__":
    lp.run(build)
