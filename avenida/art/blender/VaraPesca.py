"""Vara de pesca do ladrão (a cena do roubo do item Épico das lojinhas): cabo de cortiça, molinete vermelho grandão e a vara azul que já nasce
envergada, como quando tem peixe na linha. Em pé no eixo Y, a mão na origem (o meio do cabo); a curva e o molinete vão para a frente (-Z), que
no jogo cai para baixo quando ela aponta para a frente. A ponta da vara, de onde sai a linha, é TIP: o mesmo número do Tip da Acts.Fishing
(src/ReplicatedStorage/Shared/RobItemsSmall.luau)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

CORK = lp.rgb(222, 170, 108)
DARK = lp.rgb(43, 47, 69)
BLUE = lp.rgb(38, 140, 240)
RED = lp.rgb(240, 58, 60)
CREAM = lp.rgb(255, 243, 214)
STEEL = lp.rgb(201, 211, 226)

LONG = 3.6  # do fim do cabo até a ponta, medido na curva
FOOT = 0.72  # onde a vara sai do cabo
TURN = math.radians(52)  # quanto ela enverga até a ponta
TIP = (0.0, 4.0, -1.14)


def blank(n=8):
    """A linha da vara: quase reta no pé e cada vez mais curva perto da ponta."""
    pts, y, z, steps = [(0.0, FOOT, 0.0)], FOOT, 0.0, 60
    for k in range(steps):
        a = TURN * ((k + 0.5) / steps) ** 1.7
        y, z = y + LONG / steps * math.cos(a), z - LONG / steps * math.sin(a)
        if (k + 1) * (n - 1) % steps < n - 1:
            pts.append((0.0, y, z))
    return pts


def build():
    m = lp.Model("VaraPesca", limit=lp.GEAR_TRIS, view=(1.5, 0.35, -0.5))
    # o cabo: o botão do fundo, a cortiça gordinha e o anel escuro que segura o molinete
    m.lathe("Botao", DARK, [(0.12, -0.98), (0.18, -0.9), (0.14, -0.76)], segments=6)
    m.lathe("Cabo", CORK, [(0.12, -0.78), (0.16, -0.42), (0.14, 0.1), (0.12, 0.42)], segments=7)
    m.lathe("Anel", DARK, [(0.13, 0.4), (0.11, 0.82)], segments=6)
    # a vara, com a ponta vermelha, e os passadores da linha por baixo
    line = blank()
    n = len(line)
    m.sweep("Vara", BLUE, line[:-2], [0.1 - 0.05 * k / (n - 1) for k in range(n - 2)], segments=5)
    m.sweep("Ponta", RED, line[-3:], [0.066, 0.058, 0.05], segments=5)
    for k in (2, 4, 5):
        x, y, z = line[k]
        m.torus("Passador", CREAM, 0.11, 0.034, pos=(x, y, z - 0.14), segments=5, tube_segments=3)
    # o molinete: o pé, o corpo redondo, o carretel com a linha e a manivela
    m.sweep("Pe", DARK, [(0, 0.58, -0.08), (0, 0.5, -0.42)], 0.07, segments=4)
    m.cylinder("Carretel", RED, 0.3, 0.36, pos=(0, 0.42, -0.62), axis="X", segments=10)
    m.cylinder("Linha", CREAM, 0.36, 0.25, pos=(0, 0.42, -0.62), axis="X", segments=8)
    m.sweep("Manivela", STEEL, [(0.16, 0.42, -0.62), (0.3, 0.42, -0.62), (0.3, 0.2, -0.82)], 0.05, segments=4, material="Metal")
    m.sphere("Pino", DARK, 0.11, pos=(0.36, 0.18, -0.84), segments=5, rings=3)
    tip = line[-1]
    assert all(abs(a - b) < 0.02 for a, b in zip(tip, TIP)), tip
    return m


if __name__ == "__main__":
    lp.run(build)
