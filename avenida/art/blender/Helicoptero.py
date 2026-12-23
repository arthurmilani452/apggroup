"""
Helicoptero: o helicóptero da polícia da cena de abertura (Config.Opening, quadro "helicoptero"; quem anima é a tela, StarterPlayerScripts/Opening).
Da mesma família da Viatura (Carros.py): azul-escuro em cima, branco embaixo, o brasão dourado dos lados e o giroflex vermelho e azul.
  o corpo é um tubo só, gordo na cabine e fino na cauda; o vidro é uma bolha inteira na frente
  Rotor         as quatro pás de cima, de ponta amarela: giram no eixo Y do ponto que o models.json grava (spin_axes)
  RotorCauda    a hélice da cauda, dentro do aro: gira no eixo X
  Giroflex      uma luz de cada lado do teto e as duas da barriga (as mesmas cores da Viatura, que a tela pisca)
  Lente         o vidro aceso do refletor, embaixo do nariz: dali sai o feixe (LAMP)
A frente é +Z e o chão (o pé dos esquis) fica em y = 0, com a peça Pivot embaixo do centro.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Helicoptero"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, METAL, NEON  # noqa: E402
from Esteiras import soft, star  # noqa: E402

c = lp.rgb
LIMIT = 7700  # como desenhado (uns 7 mil no jogo, sem o que fica escondido); é uma cópia só, na tela de cada jogador, por dois ou três segundos
NAVY, NAVY_DARK, WHITE, GLASS = c(28, 46, 112), c(18, 30, 78), c(248, 250, 255), c(150, 214, 245)
YELLOW, DARK, WARM = c(255, 206, 54), c(52, 54, 66), c(255, 243, 200)
RED, BLUE = c(255, 40, 40), c(40, 90, 255)
SIDES = 16
MAST = (0, 6.35, 0.2)  # o meio do rotor de cima
TAIL = (0, 5.05, -9.7)  # o meio do rotor da cauda
LAMP = (0, 0.6, 2.9)  # a boca do refletor (o Config.Opening usa este ponto)
# o corpo, da cabine à cauda: (z, altura do meio, raio)
BODY = [(1.0, 3.1, 2.26), (0.1, 3.22, 2.3), (-0.9, 3.42, 2.1), (-1.9, 3.7, 1.7), (-2.9, 4.0, 1.24), (-3.9, 4.22, 0.92), (-5.4, 4.46, 0.68),
        (-7.2, 4.66, 0.53), (-8.6, 4.8, 0.46)]
BUBBLE, BUBBLE_R = (0, 3.2, 2.05), 2.2  # a cabine: uma bola de vidro com a frente do corpo dentro


def shell(m, label, color, down=0.0, grow=0.0, first=0, last=None):
    rows = BODY[first:last]
    m.tube(label, color, [(0, y - down, z) for z, y, _ in rows], [r + grow for _, _, r in rows], segments=SIDES, cap_rings=3)


def blade(m, label, color, tip, size, at, turn, reach, axis, steps=2):
    """Uma pá de cantos redondos com a ponta colorida; `turn` é o giro dela em volta do eixo do rotor."""
    length, wide, thick = size
    for tint, a, b in ((color, 0.0, 0.8), (tip, 0.8, 1.0)):
        mid, part = reach + length * (a + b) / 2, length * (b - a) + 0.04
        if axis == "Y":
            spot, rot, box = lp.place(at, (0, turn, 0)) @ lp.Vector((mid, 0, 0)), (0, turn, 0), (part, thick, wide)
            soft(m, label, tint, box, tuple(spot), wide * 0.42, rot=rot, bevel=thick * 0.4, plane="XZ", steps=steps, segments=1)
        else:
            spot, rot, box = lp.place(at, (turn, 0, 0)) @ lp.Vector((0, mid, 0)), (turn, 0, 0), (thick, part, wide)
            soft(m, label, tint, box, tuple(spot), wide * 0.42, rot=rot, bevel=thick * 0.4, plane="ZY", steps=steps, segments=1)


def badge(m, side):
    """O brasão da polícia no lado do corpo: disco azul de beirada dourada com a estrela."""
    x, y, z = side * 2.2, 3.35, -0.05
    m.cylinder("Brasao", GOLD_DARK, 0.3, 0.86, pos=(x, y, z), axis="X", segments=16, bevel=0.05, **METAL)
    m.cylinder("Brasao", NAVY_DARK, 0.36, 0.7, pos=(x, y, z), axis="X", segments=18)
    m.prism("Brasao", GOLD, star(0.6, 0.5), 0.46, pos=(x, y, z), rot=(0, side * 90, 0), plane="XY", bevel=0.04, **METAL)


def skids(m):
    """Os dois esquis de ponta levantada e os quatro pés curvos."""
    for s in (-1, 1):
        x = s * 1.95
        m.tube("Esqui", INK, [(x, 0.2, -3.0), (x, 0.16, -2.6), (x, 0.16, 2.9), (x, 0.3, 3.5), (x, 0.72, 3.95), (x, 1.15, 4.1)], 0.16, segments=8, cap_rings=2)
        for z in (-1.35, 1.75):
            m.tube("Pe", CHROME, [(s * 0.9, 1.55, z), (s * 1.45, 1.2, z), (s * 1.82, 0.7, z), (x, 0.2, z)], 0.12, segments=6, cap_rings=1)


def tail(m):
    """A deriva, o estabilizador com as duas asinhas e a hélice dentro do aro."""
    x, y, z = TAIL
    fin = lp.rounded_outline([(-10.35, y + 0.7), (-9.0, y + 0.7), (-9.55, y + 2.85), (-10.55, y + 2.85)][::-1], [0.1, 0.1, 0.42, 0.42][::-1], steps=3)
    m.slab("Deriva", NAVY, fin, 0.34, bevel=0.1, segments=2)
    band = lp.rounded_outline([(-10.46, y + 2.0), (-9.36, y + 2.0), (-9.47, y + 2.4), (-10.51, y + 2.4)][::-1], 0.04, steps=1)
    m.slab("Deriva", YELLOW, band, 0.38, bevel=0.03, segments=1)
    m.torus("Aro", WHITE, 1.12, 0.21, pos=TAIL, rot=(0, 0, 90), segments=20, tube_segments=6)
    m.torus("Aro", NAVY_DARK, 0.96, 0.1, pos=TAIL, rot=(0, 0, 90), segments=16, tube_segments=5)
    soft(m, "Asa", NAVY, (4.6, 0.24, 1.15), (0, 4.62, -7.2), 0.5, bevel=0.1, plane="XZ", segments=1)
    for s in (-1, 1):
        soft(m, "Asa", WHITE, (0.24, 1.5, 1.3), (s * 2.3, 4.72, -7.25), 0.5, bevel=0.1, plane="ZY", segments=1)
    m.spin("RotorCauda", TAIL, (1, 0, 0))
    m.capsule("RotorCauda", CHROME, 0.34, 0.2, pos=TAIL, rot=(0, 0, 90), segments=12, rings=2, **METAL)
    for k in range(4):
        blade(m, "RotorCauda", DARK, YELLOW, (0.7, 0.32, 0.1), TAIL, 90 * k, 0.16, "X", steps=1)


def rotor(m):
    x, y, z = MAST
    m.lathe("Mastro", DARK, [(0.52, 5.35), (0.44, 5.7), (0.2, 5.9), (0.2, y)], pos=(x, 0, z), segments=16)
    m.spin("Rotor", MAST, (0, 1, 0))
    m.lathe("Rotor", GOLD_DARK, [(0.0, -0.2), (0.5, -0.2), (0.62, -0.08), (0.62, 0.1), (0.46, 0.22), (0.3, 0.42), (0.0, 0.5)], pos=MAST, segments=18, **METAL)
    for k in range(4):
        turn = 45 + 90 * k
        a = lp.place(MAST, (0, turn, 0))
        m.capsule("Rotor", CHROME, 0.9, 0.13, pos=tuple(a @ lp.Vector((0.85, 0.0, 0))), rot=(0, turn, 90), segments=6, rings=1, **METAL)
        blade(m, "Rotor", INK, YELLOW, (5.7, 0.86, 0.16), MAST, turn, 1.0, "Y")


def engine(m):
    """O motor no teto: a carenagem gorda, a entrada de ar e os dois escapes."""
    m.capsule("Motor", NAVY, 2.3, 0.98, pos=(0, 5.0, -0.75), rot=(83, 0, 0), scale=(1.15, 1, 0.86), segments=16, rings=3)
    m.torus("Motor", CHROME, 0.62, 0.12, pos=(0, 5.12, 1.18), rot=(80, 0, 0), segments=16, tube_segments=5, **METAL)
    m.cylinder("Boca", INK, 0.12, 0.6, pos=(0, 5.12, 1.18), rot=(-10, 0, 0), axis="Z", segments=18)
    for s in (-1, 1):
        m.tube("Escape", CHROME, [(s * 0.7, 5.1, -1.7), (s * 0.95, 5.2, -2.3), (s * 1.15, 5.36, -2.8)], [0.26, 0.28, 0.34], segments=12, cap_rings=1, **METAL)
        m.dome("Boca", INK, 0.26, 0.05, pos=(s * 1.24, 5.44, -3.02), rot=(-68, s * 20, 0), segments=12, rings=1)


def lights(m):
    m.separate("Giroflex")
    m.separate("Lente")
    for s, color in ((-1, RED), (1, BLUE)):
        m.lathe("Suporte", INK, [(0.44, -0.12), (0.44, 0.06), (0.36, 0.12)], pos=(s * 1.3, 4.98, 0.35), rot=(0, 0, -s * 32), segments=14)
        m.dome("Giroflex", color, 0.34, 0.42, pos=(s * 1.36, 5.06, 0.35), rot=(0, 0, -s * 32), segments=14, rings=3)
        m.dome("Giroflex", color, 0.3, 0.3, pos=(s * 0.5, 0.98, -0.5), rot=(180, 0, 0), segments=12, rings=2)
    # o refletor: a bola no garfo, com a boca acesa virada para baixo e um pouco para a frente
    x, y, z = LAMP
    m.tube("Garfo", CHROME, [(-0.86, 1.3, z - 0.1), (-0.9, 1.7, z - 0.25), (0.9, 1.7, z - 0.25), (0.86, 1.3, z - 0.1)], 0.1, segments=8, cap_rings=1)
    m.lathe("Refletor", INK, [(0.0, 1.05), (0.42, 0.98), (0.66, 0.72), (0.76, 0.32), (0.8, 0.04), (0.7, 0.0)], pos=(x, y + 0.06, z), rot=(-14, 0, 0), segments=18)
    m.torus("Refletor", GOLD, 0.74, 0.09, pos=(x, y + 0.1, z), rot=(-14, 0, 0), segments=18, tube_segments=5, **METAL)
    m.dome("Lente", WARM, 0.68, 0.2, pos=(x, y + 0.08, z), rot=(166, 0, 0), segments=18, rings=2, **NEON)


def on_bubble(side, up, r=BUBBLE_R):
    """O ponto da bolha que se vê `side` graus para o lado e `up` graus acima da frente."""
    a, e = lp.math.radians(side), lp.math.radians(up)
    x, y, z = BUBBLE
    return (x + r * lp.math.cos(e) * lp.math.sin(a), y + r * lp.math.sin(e), z + r * lp.math.cos(e) * lp.math.cos(a))


def cabin(m):
    """A bolha de vidro, o aro que fecha ela no corpo, o queixo branco e as colunas do para-brisa."""
    x, y, z = BUBBLE
    m.sphere("Vidro", GLASS, BUBBLE_R, pos=BUBBLE, segments=22, rings=12)
    m.torus("Moldura", NAVY_DARK, BUBBLE_R + 0.02, 0.15, pos=(x, y, z - 0.42), rot=(90, 0, 0), segments=24, tube_segments=5)
    # o queixo: a mesma bola um fio maior, cortada reta e com a beirada dourada
    cut, r = lp.math.radians(56), BUBBLE_R + 0.06
    cap = [(r * lp.math.sin(cut * k / 4), r * lp.math.cos(cut * k / 4)) for k in range(4, -1, -1)]
    tilt = (142, 0, 0)  # o eixo do queixo: para baixo e para a frente
    m.lathe("Queixo", WHITE, [(BUBBLE_R * lp.math.sin(cut) * 0.98, cap[0][1] - 0.02)] + cap, pos=BUBBLE, rot=tilt, segments=22)
    rim = lp.place(BUBBLE, tilt) @ lp.Vector((0, cap[0][1], 0))
    m.torus("Moldura", NAVY_DARK, cap[0][0], 0.09, pos=tuple(rim), rot=tilt, segments=22, tube_segments=4)
    for s in (-1, 1):
        m.sweep("Moldura", NAVY_DARK, [on_bubble(s * side, up, BUBBLE_R * 0.995) for side, up in ((21, -2), (22, 16), (25, 34), (32, 52), (52, 68), (84, 74))], 0.085, segments=5)
    # o brilho do vidro (dois risquinhos brancos de desenho)
    for side, low, high in ((-46, 12, 40), (-58, 20, 34)):
        m.tube("Brilho", WHITE, [on_bubble(side, low + (high - low) * k / 4, BUBBLE_R * 0.99) for k in range(5)], 0.075, segments=6, cap_rings=2)


def helicoptero():
    m = lp.Model("Helicoptero", limit=LIMIT, view=(1.1, 0.55, 1.2), sharp=lp.ORGANIC_ANGLE)
    lights(m)
    shell(m, "Corpo", NAVY)
    shell(m, "Corpo", WHITE, down=0.17, grow=0.02)  # a mesma forma um dedo mais baixa: a metade de baixo fica branca
    for s in (-1, 1):  # a faixa amarela em cima da emenda das duas cores
        m.sweep("Faixa", YELLOW, [(s * r * 0.985, y - 0.16, z) for z, y, r in BODY], [0.13] * 5 + [0.11, 0.1, 0.09, 0.08], segments=5)
    cabin(m)
    engine(m)
    rotor(m)
    tail(m)
    badge(m, -1)
    badge(m, 1)
    skids(m)
    m.pivot()
    return m


def build():
    return helicoptero()


if __name__ == "__main__":
    lp.run(build)
