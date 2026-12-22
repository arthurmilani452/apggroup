"""Detalhes das paredes de fora das lojas (fase 3, parte E, Task 1): as laterais e o fundo das lojas eram paredes grandes e
lisas. São 5 peças pequenas que o gerador (builder/shops.py, a pasta WallDetails de cada loja) espalha, uma âncora por detalhe,
rente à parede. Nada aqui colide (enfeite de parede).

O quadro de cada modelo: a parede é o plano z = 0 (a parte que entra na parede, até z = 0,1, esconde o encontro com ela) e o
detalhe sai para o -Z (o "Front" do Studio, a frente dele); o pé em y = 0 e a peça Pivot na origem, no meio do pé. A âncora
põe o modelo no chão da parede (ou na altura em que ele fica pendurado) e gira para a frente dele olhar para fora.
  JanelaLateral    janela de moldura redonda com peitoril, vidro e travessas (Frame repinta na cor da loja)
  Calha            cano de calha do telhado até o chão: a boca no alto, as braçadeiras e o cotovelo que joga a água para fora
  ArCondicionado   caixa de ar-condicionado de parede, nas duas mão-francesas, com a grade e a luzinha verde
  CaixaLuz         caixa do medidor de luz com a portinha, o visor redondo e o conduíte subindo
  Cartaz           cartaz colado (o Poster repinta por loja) com o selo redondo, as linhas de texto e 4 fitas nos cantos

Rodar: python3 avenida/art/blender/build_all.py DetalhesParede"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402

WALL_DETAIL_TRIS = 600  # cada modelo novo da parte E

CREAM = lp.rgb(244, 236, 214)  # a moldura da janela (repintada por loja: Color_Frame)
GLASS = lp.rgb(150, 205, 235)
DEEP = lp.rgb(70, 110, 150)  # o fundo atrás do vidro
PIPE = lp.rgb(150, 156, 168)
BAND = lp.rgb(96, 102, 116)
AC_BODY = lp.rgb(236, 240, 242)
AC_GRILLE = lp.rgb(118, 126, 138)
AC_BRACE = lp.rgb(70, 76, 88)
LED = lp.rgb(70, 230, 120)
BOX_GREY = lp.rgb(128, 140, 136)
BOX_DOOR = lp.rgb(150, 162, 158)
CONDUIT = lp.rgb(88, 94, 104)
PAPER = lp.rgb(240, 90, 70)  # o papel do cartaz (repintado por loja: Color_Poster)
STAMP = lp.rgb(255, 204, 64)
INK = lp.rgb(48, 44, 58)
TAPE = lp.rgb(226, 200, 150)

VIEW = (0.55, 0.35, -1.0)  # a câmera da prévia: de frente e um pouco de lado


def _rect(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def janela_lateral():
    m = lp.Model("JanelaLateral", limit=WALL_DETAIL_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    cy = 4.3  # o meio da abertura
    fw, fh = 5.0, 6.6  # o laço da moldura (o eixo do tubo)
    # o vidro, uma folha só dentro da moldura (com o fundo azul-escuro por trás: dá a sensação de profundidade)
    m.box("Vidro", GLASS, (fw - 0.3, fh - 0.3, 0.3), pos=(0, cy, -0.12), bevel=0.1)
    # a moldura: um tubo redondo em volta da abertura
    m.loop("Frame", CREAM, [(u, cy + v, -0.3) for u, v in lp.rounded_outline(_rect(fw, fh), 0.7, steps=1)], 0.42,
           depth_radius=0.38, normal=(0, 0, 1), segments=6)
    # as travessas em cruz: dois fios redondos na frente do vidro
    m.tube("Frame", CREAM, [(0, cy - fh / 2 + 0.3, -0.42), (0, cy + fh / 2 - 0.3, -0.42)], 0.17, segments=6, cap_rings=1)
    m.tube("Frame", CREAM, [(-fw / 2 + 0.3, cy + 0.6, -0.42), (fw / 2 - 0.3, cy + 0.6, -0.42)], 0.17, segments=6, cap_rings=1)
    # o peitoril por baixo, que sai mais que a moldura
    m.box("Frame", CREAM, (fw + 1.7, 0.7, 1.5), pos=(0, 0.35, -0.65), bevel=0.22)
    m.pivot()
    return m


# o perfil (raio, y) de um anel de borda redonda, 0,44 de altura e 0,52 de raio, em volta de um cano de 0,4 (as braçadeiras da Calha):
# cada dobra vira no máximo 61 graus
BAND_RING = [(0.0, -0.22), (0.42, -0.2), (0.52, 0.0), (0.42, 0.2), (0.0, 0.22)]


def calha():
    m = lp.Model("Calha", limit=WALL_DETAIL_TRIS, view=(0.9, 0.3, -1.0), sharp=lp.ORGANIC_ANGLE)
    top = 17.0  # a boca, no beiral (a parede tem 18)
    z = -0.35  # o eixo do cano (raio 0,4: de z = -0,75 a 0,05, encostado na parede)
    # o cano de cima a baixo e o cotovelo que joga a água para fora, um tubo só de pontas redondas
    m.tube("Cano", PIPE, [(0, top - 0.6, z), (0, 1.8, z), (0, 0.55, z - 0.5), (0, 0.4, z - 1.5)], 0.4, segments=6, cap_rings=1)
    # a boca: uma caixinha redonda em cima, onde a calha do telhado despeja
    m.box("Boca", PIPE, (1.6, 1.1, 1.3), pos=(0, top, -0.55), bevel=0.3)
    # as braçadeiras: um anel de borda redonda em volta do cano
    for y in (6.0, 12.0):
        m.lathe("Braco", BAND, BAND_RING, pos=(0, y, z), segments=6)
    m.pivot()
    return m


def ar_condicionado():
    m = lp.Model("ArCondicionado", limit=WALL_DETAIL_TRIS, view=(0.7, 0.45, -1.0), sharp=lp.ORGANIC_ANGLE)
    w, h, d = 5.4, 3.3, 2.1
    y0 = 0.8  # o fundo da caixa, sobre as mão-francesas
    cz = -0.15 - d / 2
    # as duas mão-francesas: uma peça só da parede até debaixo da caixa
    for x in (-1.9, 1.9):
        m.capsule("Braco", AC_BRACE, d - 0.5, 0.25, pos=(x, 0.45, cz + 0.05), rot=(90, 0, 0), segments=6, rings=1)
    # a caixa de cantos redondos
    m.box("Corpo", AC_BODY, (w, h, d), pos=(0, y0 + h / 2, cz), bevel=0.4)
    # a grade da frente (um painel escuro) e a luzinha verde
    m.box("Grade", AC_GRILLE, (w - 1.2, 1.3, 0.2), pos=(0, y0 + 1.1, cz - d / 2 - 0.02), bevel=0.07)
    m.blob("Luz", LED, 0.17, pos=(w / 2 - 0.75, y0 + h - 0.55, cz - d / 2 + 0.05), subdivisions=1, material="Neon")
    m.pivot()
    return m


# o visor redondo do medidor (raio 0,62, 0,28 de grossura): um disco de borda redonda, cada dobra de no máximo 48 graus
DIAL = [(0.0, -0.14), (0.52, -0.14), (0.62, -0.05), (0.62, 0.05), (0.52, 0.14), (0.0, 0.14)]


def caixa_luz():
    m = lp.Model("CaixaLuz", limit=WALL_DETAIL_TRIS, view=(0.7, 0.4, -1.0), sharp=lp.ORGANIC_ANGLE)
    w, h, d = 2.6, 3.6, 1.1
    cz = 0.1 - d / 2
    m.box("Caixa", BOX_GREY, (w, h, d), pos=(0, h / 2, cz), bevel=0.3)
    # a portinha com o visor redondo do medidor
    m.box("Porta", BOX_DOOR, (w - 0.6, h - 0.7, 0.2), pos=(0, h / 2, cz - d / 2 - 0.04), bevel=0.1)
    m.lathe("Vidro", GLASS, DIAL, pos=(0, h / 2 + 0.2, cz - d / 2 - 0.2), rot=(90, 0, 0), segments=6)
    # o conduíte que sobe e entra na parede lá em cima
    m.tube("Cano", CONDUIT, [(0, h - 0.2, cz), (0, 6.6, cz + 0.1), (0, 7.4, -0.06)], 0.2, segments=6, cap_rings=1)
    m.pivot()
    return m


def cartaz():
    m = lp.Model("Cartaz", limit=WALL_DETAIL_TRIS, view=(0.35, 0.3, -1.0), sharp=lp.ORGANIC_ANGLE)
    w, h = 4.4, 5.8
    cy = h / 2
    m.box("Poster", PAPER, (w, h, 0.22), pos=(0, cy, 0.0), bevel=0.1)
    # o selo redondo em cima e 2 linhas de texto (as linhas são bastões de ponta redonda)
    m.cylinder("Selo", STAMP, 0.24, 1.1, pos=(0, cy + 1.2, -0.16), axis="Z", segments=8, bevel=0.07)
    for k, bar in enumerate((3.0, 2.0)):
        m.capsule("Texto", INK, bar - 0.24, 0.12, pos=(-1.5 + bar / 2, cy - 0.6 - k * 0.9, -0.14), rot=(0, 0, 90), segments=6, rings=1)
    # as fitas dos 2 cantos de cima
    for sx in (-1, 1):
        m.box("Fita", TAPE, (1.1, 0.42, 0.14), pos=(sx * (w / 2 - 0.35), h - 0.35, -0.14), rot=(0, 0, 40 * sx), bevel=0.05)
    m.pivot()
    return m


def build():
    return [janela_lateral(), calha(), ar_condicionado(), caixa_luz(), cartaz()]


if __name__ == "__main__":
    lp.run(build)
