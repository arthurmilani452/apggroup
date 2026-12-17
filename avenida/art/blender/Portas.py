"""Porta das lojas (fase 3, Task 19, spec A.7): PortaLojaFolha, uma folha da porta dupla de vidro da frente de cada loja.
O vão da frente tem 16 de largura e 12 de altura (Task 16c): cada folha cobre quase 8 por quase 12.

Desenhada no frame da âncora da folha (shops.py, _front_door): a Pivot na dobradiça, no chão do vão; x da dobradiça para
o meio do vão, y para cima e z a espessura. As duas faces são iguais: a mesma folha serve nas duas metades do vão (a
Leaf2 é a Leaf1 girada 180 graus). As medidas saem do gerador (shops.LEAF_X, LEAF_Y, LEAF_T): o modelo fica dentro do
Panel, a colisão da folha, e só o puxador sai dele, na altura da mão. O ShopDoors gira a folha inteira na dobradiça.
  Moldura: os montantes e as travessas, de cantos redondos, e a faixa na altura dos olhos, na cor da loja (a âncora
    repinta pelo Color_Moldura, o acabamento de cada loja)
  Vidro: o vidro (Vidro_..._Glass, que a âncora deixa transparente)
  Puxador: o puxador de inox nas duas faces, no montante do meio, com os pés
Rodar: python3 avenida/art/blender/build_all.py Portas"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import shops  # noqa: E402

TRIS = lp.STREET_TRIS  # como os objetos de rua e as placas
TRIM = lp.rgb(200, 60, 50)  # a moldura sem repintar (a da Pastelaria); no jogo, a cor da loja
GLASS = lp.rgb(176, 226, 248)
STEEL = lp.rgb(214, 218, 228)
STILE = 0.7  # largura dos montantes
RAILS = (1.2, 0.8)  # altura da travessa de baixo e da de cima
BEVEL = 0.1
STRIPE = (5.5, 5.85)  # a faixa na altura dos olhos (y), dos dois lados do vidro
HANDLE = (3.8, 7.8, 0.45)  # o puxador: de y a y, a distância do meio da folha (z)


def folha():
    (x0, x1), (y0, y1), t = shops.LEAF_X, shops.LEAF_Y, shops.LEAF_T
    m = lp.Model(shops.DOOR_MODEL, limit=TRIS, view=(0.9, 0.45, -1.5))
    m.pivot()
    h = y1 - y0
    # os montantes (o da dobradiça e o do meio) e as travessas, de cantos redondos
    for a, b in ((x0, x0 + STILE), (x1 - STILE, x1)):
        m.box("Moldura", TRIM, (b - a, h, t), pos=((a + b) / 2, (y0 + y1) / 2, 0), bevel=BEVEL, segments=2)
    for c, d in ((y0, y0 + RAILS[0]), (y1 - RAILS[1], y1)):
        m.box("Moldura", TRIM, (x1 - x0 - 2 * STILE + 0.2, d - c, t - 0.06), pos=((x0 + x1) / 2, (c + d) / 2, 0),
              bevel=BEVEL, segments=2)
    # o vidro, entrando um pouco na moldura (sem fresta)
    g0, g1 = x0 + STILE - 0.1, x1 - STILE + 0.1
    m.box("Vidro", GLASS, (g1 - g0, h - RAILS[0] - RAILS[1] + 0.2, 0.1), pos=((g0 + g1) / 2, (y0 + RAILS[0] + y1 - RAILS[1]) / 2, 0),
          material="Glass")
    # a faixa na cor da loja, colada nas duas faces do vidro
    for z in (-0.07, 0.07):
        m.box("Moldura", TRIM, (g1 - g0, STRIPE[1] - STRIPE[0], 0.04), pos=((g0 + g1) / 2, sum(STRIPE) / 2, z), bevel=0.015)
    # o puxador nas duas faces, no montante do meio: a barra em pé e os dois pés
    hx = x1 - STILE / 2
    for k in (-1, 1):
        zb = k * HANDLE[2]
        m.cylinder("Puxador", STEEL, HANDLE[1] - HANDLE[0], 0.09, pos=(hx, (HANDLE[0] + HANDLE[1]) / 2, zb), segments=8,
                   bevel=0.03, material="Metal")
        for y in (HANDLE[0] + 0.5, HANDLE[1] - 0.5):
            m.cylinder("Puxador", STEEL, HANDLE[2] - t / 2 + 0.02, 0.055, pos=(hx, y, k * (HANDLE[2] + t / 2) / 2), axis="Z",
                       segments=6, material="Metal")
    return m


def build():
    return [folha()]


if __name__ == "__main__":
    lp.run(build)
