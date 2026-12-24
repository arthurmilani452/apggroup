"""Sinalização da rua (fase 3, Task 32; spec A.9 item 8): o semáforo das faixas de pedestre e a placa de rua, no frame da
versão em blocos (props.traffic_light e props.street_sign; as medidas em builder/street.py): o chão em y = 0 (o topo da
calçada), a peça Pivot na origem.
  Semaforo  o semáforo de braço: a base redonda e a coluna (com as faixas amarelas de perto do chão), a mão-francesa e o braço
            por cima da pista (o +X), a cabeça pendurada na ponta dele olhando o trânsito que chega (o -Z), com a placa preta de
            fundo de borda amarela, as palas e as 3 lâmpadas de Neon (Vermelho em cima, Amarelo, Verde embaixo). Cada lâmpada é
            uma peça que se mexe (street.SPIN: o Swaps junta cada uma num Model com o nome dela) e a Vida no mapa acende uma de
            cada vez (atributo Traffic). Só a coluna colide (a Hitbox): o pé fica dentro dela mais 0,5
  PlacaRua  a placa de rua: o pé e a haste, a braçadeira e a placa azul em duas cores (a faixa de cima, mais escura, é onde
            o jogo escreve o nome dele; embaixo, o nome da rua) com a moldura branca em volta. O texto é do jogo (o SurfaceGui
            das duas faces da placa em blocos): a face do modelo embaixo do texto fica 0,1 atrás da face em blocos e a moldura
            fica fora da placa (nada na frente do texto)

Rodar: python3 avenida/art/blender/build_all.py Sinalizacao"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402
import street  # noqa: E402

IRON = lp.rgb(52, 58, 74)  # o ferro do semáforo e da placa (props.SIGNAL_DARK, um pouco mais azulado)
HOUSING = lp.rgb(34, 36, 44)
BACKPLATE = lp.rgb(20, 20, 24)
YELLOW = lp.rgb(255, 196, 40)
LAMPS = {"Vermelho": lp.rgb(255, 56, 48), "Amarelo": lp.rgb(255, 186, 36), "Verde": lp.rgb(40, 232, 120)}
BLUE = lp.rgb(30, 80, 160)  # só no arquivo: no jogo cada zona pinta a placa e a moldura (street.LOOKS)
NAVY = lp.rgb(20, 52, 118)
WHITE = lp.rgb(250, 250, 250)


def semaforo():
    T = street.TRAFFIC
    m = lp.Model("Semaforo", limit=street.STREET_TRIS, view=(-1.2, 0.45, -0.9), sharp=lp.ORGANIC_ANGLE)
    for label, (point, axis) in street.SPIN["Semaforo"].items():
        m.spin(label, point, axis)
    bd, bh = T["base"]
    pd, top = T["pole"]
    al, at = T["arm"]
    hw, hh, hd = T["head"]
    # base redonda (a de blocos: 1,2 de diâmetro, 0,5 de altura) e a coluna até o braço, com a bola em cima
    m.lathe("Ferro", IRON, [(bd / 2, 0.0), (bd / 2, 0.16), (0.44, 0.26), (0.32, bh), (0.0, bh)], segments=12)
    m.cylinder("Ferro", IRON, top - bh, pd / 2, pos=(0, bh + (top - bh) / 2, 0), segments=10)
    m.sphere("Ferro", IRON, 0.3, pos=(0, top + 0.05, 0), segments=8, rings=6)
    for y in (1.1, 1.7):  # as faixas amarelas de perto do chão
        m.cylinder("Faixa", YELLOW, 0.28, pd / 2 + 0.03, pos=(0, y, 0), segments=10)
    # o braço por cima da pista (o +X) e a mão-francesa da coluna até ele
    ya = top - at / 2
    m.sweep("Ferro", IRON, [(0.0, ya, 0.0), (al, ya, 0.0)], at / 2, segments=8)
    m.sweep("Ferro", IRON, [(0.0, ya - 2.2, 0.0), (1.2, ya - 0.9, 0.0), (2.8, ya - 0.1, 0.0)], 0.1, segments=6)
    # a cabeça pendurada embaixo da ponta do braço: o gancho, a caixa e a placa preta de fundo com a borda amarela
    hx = T["head_x"]
    yc = top - at - hh / 2
    m.box("Ferro", IRON, (0.3, at + 0.1, 0.3), pos=(hx, top - at - 0.05, 0.0))
    m.box("Caixa", HOUSING, (hw - 0.1, hh - 0.1, hd - 0.1), pos=(hx, yc, 0.0), bevel=0.14, segments=2)
    back = hd / 2 - 0.02
    m.box("Fundo", BACKPLATE, (hw + 0.7, hh + 0.6, 0.08), pos=(hx, yc, back), bevel=0.03)
    m.loop("Borda", YELLOW, [(hx + u, yc + v, back) for u, v in lp.rounded_outline(
        [(-(hw + 0.7) / 2, -(hh + 0.6) / 2), ((hw + 0.7) / 2, -(hh + 0.6) / 2), ((hw + 0.7) / 2, (hh + 0.6) / 2),
         (-(hw + 0.7) / 2, (hh + 0.6) / 2)], 0.25, steps=2)], 0.07, depth_radius=0.06, normal=(0, 0, 1), segments=5)
    # as lâmpadas (o disco de Neon na frente da caixa, no ponto do street.SPIN) com a pala em arco por cima de cada uma
    r = T["lamp"][0] / 2
    for label, ((px, py, pz), _) in street.SPIN["Semaforo"].items():
        m.cylinder(label, LAMPS[label], T["lamp"][2] + 0.1, r, pos=(px, py, pz + 0.05), axis="Z", segments=14,
                   material="Neon")
        arc = [(px + (r + 0.12) * math.cos(math.radians(a)), py + (r + 0.12) * math.sin(math.radians(a)))
               for a in range(-25, 206, 23)]
        arc += [(px + (r + 0.04) * math.cos(math.radians(a)), py + (r + 0.04) * math.sin(math.radians(a)))
                for a in range(205, -26, -23)]
        m.slab("Pala", HOUSING, arc, 0.32, pos=(0, 0, -(hd - 0.1) / 2 + 0.02 - 0.16), plane="XY")  # entra 0,02 na caixa
    m.pivot()
    return m


def placa_rua():
    S = street.SIGN
    w, h, d = S["board"]
    bd, bh = S["base"]
    yc = S["board_y"]
    low = yc - h / 2
    m = lp.Model("PlacaRua", limit=street.STREET_TRIS, view=(0.6, 0.3, -1.0), sharp=lp.ORGANIC_ANGLE)
    # o pé, a haste até a placa e a braçadeira que segura a placa
    m.lathe("Ferro", IRON, [(bd / 2, 0.0), (bd / 2, 0.08), (0.2, bh), (0.0, bh)], segments=10)
    m.cylinder("Ferro", IRON, low - bh + 0.12, S["pole"] / 2, pos=(0, bh + (low - bh + 0.12) / 2, 0), segments=8)
    m.box("Ferro", IRON, (0.5, 0.3, 0.3), pos=(0, low - 0.1, 0), bevel=0.05)  # embaixo da placa (nada na frente do texto)
    # a placa: a faixa de cima (o nome do jogo) e a de baixo (o nome da rua), as faces 0,1 atrás das faces em blocos
    t = d - 0.2
    split = yc + h / 2 - S["top"] * h
    m.box("Placa", NAVY, (w, yc + h / 2 - split, t), pos=(0, (split + yc + h / 2) / 2, 0))
    m.box("Placa", BLUE, (w, split - low, t), pos=(0, (low + split) / 2, 0))
    # a moldura branca em volta da placa (fora da área do texto, atrás da face em blocos)
    o = 0.1
    m.loop("Moldura", WHITE, [(u, v, 0.0) for u, v in lp.rounded_outline(
        [(-w / 2 - o, low - o), (w / 2 + o, low - o), (w / 2 + o, yc + h / 2 + o), (-w / 2 - o, yc + h / 2 + o)], 0.2,
        steps=2)], 0.12, depth_radius=0.1, normal=(0, 0, 1), segments=6)
    m.pivot()
    return m


def build():
    return [semaforo(), placa_rua()]


if __name__ == "__main__":
    lp.run(build)
