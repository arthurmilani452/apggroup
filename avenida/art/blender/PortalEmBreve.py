"""O arco do portal "Em breve" em 3D (fase 3, parte E, Task 5), na frente da barreira do fim da zona 5. Desenho animado como os bichinhos e
a natureza: tudo redondo, pilares e tubos de cantos arredondados, sem quina viva, até 600 triângulos. No frame da âncora (o pé em y = 0,
a peça Pivot na origem; o arco vai de um pilar ao outro em Z, como os ArcoZona, com os pilares em z = -25 e 25):
  ArcoEmBreve  os dois pilares amarelos de topo redondo nos pés de concreto, o arco de tubo amarelo (24 de altura nos pilares, 30 no
               alto) e as lâmpadas de neon sobre ele (11, de quatro cores: LuzAmarela, LuzRosa, LuzAzul e LuzLaranja repintam). O
               letreiro NOVAS ZONAS fica de fora (uma tábua em blocos com o texto do jogo, entre os pilares)

Rodar: python3 avenida/art/blender/build_all.py PortalEmBreve"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402

PROP_TRIS = 600
YELLOW = lp.rgb(255, 200, 61)
CONCRETE = lp.rgb(175, 175, 180)
BULBS = [("LuzAmarela", lp.rgb(255, 232, 120)), ("LuzRosa", lp.rgb(255, 120, 180)), ("LuzAzul", lp.rgb(120, 232, 255)),
         ("LuzLaranja", lp.rgb(255, 160, 60))]
HALF, HEIGHT, RISE = 25.0, 24.0, 6.0  # os pilares em z = -25 e 25, a altura deles e quanto o arco sobe no meio
PILLAR_R, TUBE_R = 1.1, 0.8
SEGMENTS = 10  # os trechos do arco (11 pontos, uma lâmpada em cada)


def arco():
    m = lp.Model("ArcoEmBreve", limit=PROP_TRIS, view=(1.0, 0.5, -1.4), sharp=lp.ORGANIC_ANGLE)
    for s in (-1, 1):
        # o pilar: o pé de concreto de cantos redondos e a coluna de topo redondo, que entra no arco
        m.lathe("Pe", CONCRETE, [(0.0, 0.0), (1.9, 0.0), (2.0, 0.12), (2.0, 0.9), (1.9, 1.02), (0.0, 1.02)], pos=(0, 0, s * HALF), segments=6,
                material="Concrete")
        m.lathe("Pilar", YELLOW, [(0.0, 0.9), (0.7, 0.9), (PILLAR_R, 1.2), (PILLAR_R, HEIGHT - 0.3), (PILLAR_R - 0.35, HEIGHT + 0.5), (0.0, HEIGHT + 0.6)],
                pos=(0, 0, s * HALF), segments=8, material="Metal")
    pts = []
    for i in range(SEGMENTS + 1):
        u = -1 + 2 * i / SEGMENTS
        pts.append((0.0, HEIGHT + RISE * (1 - u * u), u * HALF))
    m.tube("Arco", YELLOW, pts, TUBE_R, segments=6, cap_rings=1, material="Metal")
    for i, (x, y, z) in enumerate(pts):
        label, color = BULBS[i % len(BULBS)]
        m.blob(label, color, 0.62, pos=(-1.0, y, z), subdivisions=0, material="Neon")
    m.pivot()
    return m


def build():
    return [arco()]


if __name__ == "__main__":
    lp.run(build)
