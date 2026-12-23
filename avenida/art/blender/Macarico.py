"""Maçarico do ladrão (a cena do roubo da Joalheria): garrafinha vermelha redonda, válvula de latão e bico curvo de aço.
Em pé no eixo Y, a mão na origem (o meio da garrafa), o bico curva para a frente (-Z). A ponta do bico, de onde sai a chama, é TIP: o mesmo
número do Tip da Acts.Joalheria (src/ReplicatedStorage/Shared/RobActsBig.luau)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

RED = lp.rgb(232, 50, 60)
DEEP = lp.rgb(168, 26, 42)
CREAM = lp.rgb(255, 243, 214)
FLAME = lp.rgb(255, 154, 46)
BRASS = lp.rgb(217, 172, 72)
KNOB = lp.rgb(43, 47, 69)
STEEL = lp.rgb(201, 211, 226)
SOOT = lp.rgb(58, 62, 78)

BEND = 1.3  # onde o bico começa a curvar
CURVE = 0.62  # raio da curva
TURN = math.radians(55)  # quanto ele curva
TIP = (0.0, 2.0, -0.53)


def nozzle():
    pts = [(0, 0.86, 0), (0, BEND, 0)]
    for k in range(1, 5):
        a = TURN * k / 4
        pts.append((0, BEND + CURVE * math.sin(a), -CURVE * (1 - math.cos(a))))
    return pts


def build():
    m = lp.Model("Macarico", limit=lp.GEAR_TRIS, view=(1.5, 0.45, -0.8))
    # a garrafinha: fundo e ombro redondos, com a faixa clara e a chama desenhada nos dois lados
    m.lathe("Base", DEEP, [(0.24, -1.06), (0.36, -0.98), (0.4, -0.84), (0.4, -0.7)], segments=10)
    m.lathe("Garrafa", RED, [(0.4, -0.7), (0.4, 0.3), (0.35, 0.47), (0.22, 0.58), (0.14, 0.6)], segments=10)
    m.lathe("Faixa", CREAM, [(0.42, -0.58), (0.42, 0.14)], segments=10)
    drop = [(0, 0.3), (0.15, 0.02), (0.13, -0.14), (0, -0.22), (-0.13, -0.14), (-0.15, 0.02)]
    for side in (-1, 1):
        m.prism("Chama", FLAME, drop, 0.05, pos=(side * 0.42, -0.24, 0), plane="ZY")
    # a válvula: o corpo de latão e o botão de abrir, atrás
    m.cylinder("Valvula", BRASS, 0.3, 0.19, pos=(0, 0.74, 0), segments=8, material="Metal")
    m.cylinder("Botao", KNOB, 0.18, 0.19, pos=(0, 0.74, 0.27), axis="Z", segments=8)
    # o bico curvo e a boca escura dele
    line = nozzle()
    m.sweep("Bico", STEEL, line, 0.1, segments=5, material="Metal")
    end = line[-1]
    way = (0, math.cos(TURN), -math.sin(TURN))
    mouth = [(end[0], end[1] + way[1] * d, end[2] + way[2] * d) for d in (-0.02, 0.1, 0.34)]
    m.sweep("Boca", SOOT, mouth, [0.11, 0.17, 0.15], segments=7)
    tip = (0, end[1] + way[1] * 0.34, end[2] + way[2] * 0.34)
    assert all(abs(a - b) < 0.02 for a, b in zip(tip, TIP)), tip
    return m


if __name__ == "__main__":
    lp.run(build)
