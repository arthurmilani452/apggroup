"""O que a rua vê quando uma loja tem um item dourado ou arco-íris na vitrine (StarterPlayerScripts/ShineStreet), tudo redondo e com a peça
Pivot na origem, no chão:
  ArcoIris       o arco-íris gordo de brinquedo, com uma nuvem em cada pé (a da esquerda sorri): fica no telhado, atrás do boneco gigante do item.
                 22 de largura por 11 de altura, de frente para -Z
  BaseInflavel   onde o boneco gigante fica em pé: uma boia de piscina listrada, o ventilador que enche ele (com a mangueira) e os três
                 tijolos que seguram as cordas (TIJOLOS: onde cada corda amarra). O raio da boia é 5
  CavaleteOferta o cavalete de madeira da calçada com o cartaz amarelo de mercado colado com fita crepe; o jogo escreve à mão no cartaz
                 (CARTAZ: o meio, a inclinação e o tamanho dele)

Rodar: python3 avenida/art/blender/build_all.py Brilho"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

ARCS = [lp.rgb(255, 72, 88), lp.rgb(255, 146, 46), lp.rgb(255, 216, 60), lp.rgb(76, 214, 110), lp.rgb(64, 164, 255), lp.rgb(168, 102, 255)]
CLOUD, SHADE = lp.rgb(255, 255, 255), lp.rgb(226, 230, 255)
INK, CHEEK = lp.rgb(44, 40, 66), lp.rgb(255, 150, 176)
RED, WHITE = lp.rgb(240, 60, 66), lp.rgb(255, 250, 240)
YELLOW, STEEL, HOSE = lp.rgb(255, 196, 44), lp.rgb(84, 92, 116), lp.rgb(60, 160, 236)
BRICK, HOLE = lp.rgb(214, 104, 62), lp.rgb(150, 62, 40)
WOOD, WOOD_DARK = lp.rgb(206, 142, 84), lp.rgb(168, 108, 60)
PAPER, BORDER, TAPE = lp.rgb(255, 222, 56), lp.rgb(228, 44, 44), lp.rgb(244, 230, 196)

TIJOLOS = [(7.3, 214.0), (7.3, 326.0), (7.0, 90.0)]  # (raio, ângulo): dois na frente, um atrás
CARTAZ = {"y": 2.62, "z": -0.66, "tilt": 11.0, "size": (2.9, 3.5)}


def model(name, limit, view):
    m = lp.Model(name, limit=limit, view=view, sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    return m


def arco_iris():
    m = model("ArcoIris", lp.STREET_TRIS, (0.35, 0.28, -1.4))
    for i, color in enumerate(ARCS):
        r = 9.9 - 0.93 * i
        points = [(r * math.cos(math.pi * k / 11), 0.6 + r * math.sin(math.pi * k / 11), 0) for k in range(12)]
        m.tube(f"Arco{i + 1}", color, points, 0.56, segments=6, cap_rings=0)
    for s in (-1, 1):
        x = s * 7.6
        for dx, y, dz, r, tall in ((0, 1.45, -0.1, 2.15, 0.86), (-2.3, 1.0, 0.1, 1.5, 0.86), (2.2, 1.05, 0.0, 1.6, 0.84)):
            m.blob("Nuvem", CLOUD, r, pos=(x + dx, y, dz - 0.35), scale=(1, tall, 0.86), subdivisions=2, floor=0.0)
    # a carinha da nuvem da esquerda de quem olha da rua (+X: a frente é -Z)
    where = 7.6
    for s in (-1, 1):
        m.sphere("Olho", INK, 0.25, pos=(where + s * 0.62, 1.72, -2.16), scale=(0.8, 1.15, 0.5), segments=6, rings=3)
        m.sphere("Bochecha", CHEEK, 0.24, pos=(where + s * 1.12, 1.24, -2.02), scale=(1.2, 0.75, 0.4), segments=6, rings=3)
    smile = [(where + 0.4 * math.cos(math.radians(a)), 1.5 + 0.34 * math.sin(math.radians(a)), -2.27) for a in range(200, 341, 28)]
    m.tube("Olho", INK, smile, 0.075, segments=4, cap_rings=0)
    return m


def base_inflavel():
    m = model("BaseInflavel", lp.STREET_TRIS, (0.7, 0.8, -1.4))
    n = 10
    for k in range(n):
        points = [(5.0 * math.cos(2 * math.pi * (k + j / 3) / n), 0.86, 5.0 * math.sin(2 * math.pi * (k + j / 3) / n)) for j in range(4)]
        m.tube("BoiaA" if k % 2 else "BoiaB", RED if k % 2 else WHITE, points, 0.9, segments=8, cap_rings=0)
    # o miolo, para ninguém ver o telhado dentro da boia
    m.cylinder("Lona", RED, 0.3, 4.7, pos=(0, 0.55, 0), segments=16)
    # o ventilador que enche: carcaça amarela, a grade escura, o cubo, o pé e a mangueira
    fan = (7.0, 1.5, 0.6)
    m.cylinder("Ventilador", YELLOW, 1.0, 1.35, pos=fan, rot=(0, 25, 0), axis="Z", segments=14, bevel=0.2)
    side = lp.place(fan, (0, 25, 0))
    m.add("Grade", STEEL, lp.shape_cylinder, side @ lp.place((0, 0, -0.5)), length=0.12, radius=1.02, segments=14, axis="Z")
    for a in range(0, 180, 45):
        m.add("Ventilador", YELLOW, lp.shape_box, side @ lp.place((0, 0, -0.6), (0, 0, a)), size=(2.0, 0.13, 0.08))
    m.add("Ventilador", YELLOW, lp.shape_sphere, side @ lp.place((0, 0, -0.62), scale=(1, 1, 0.5)), radius=0.3, segments=8, rings=4)
    m.box("Grade", STEEL, (1.9, 0.3, 1.2), pos=(fan[0], 0.15, fan[2]), rot=(0, 25, 0), bevel=0.1)
    m.tube("Mangueira", HOSE, [(6.85, 1.5, 1.0), (6.6, 1.75, 2.0), (6.0, 1.5, 2.6), (5.1, 1.1, 2.5)], 0.34, segments=7, cap_rings=0)
    for r, a in TIJOLOS:
        x, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        spin = 90 - a
        m.box("Tijolo", BRICK, (1.9, 0.95, 1.05), pos=(x, 0.475, z), rot=(0, spin, 0), bevel=0.09)
        at = lp.place((x, 0.475, z), (0, spin, 0))
        for dy in (-0.2, 0.2):
            for dz in (-0.24, 0.24):
                for s in (-1, 1):
                    m.add("Furo", HOLE, lp.shape_box, at @ lp.place((s * 0.94, dy, dz)), size=(0.06, 0.24, 0.3))
    return m


def cavalete():
    m = model("CavaleteOferta", lp.STREET_TRIS, (0.75, 0.35, -1.4))
    tilt, high = CARTAZ["tilt"], 4.9
    for face in (0, 180):
        side = lp.place((0, 0, 0), (0, face, 0)) @ lp.place((0, high - 0.15, -0.16), (tilt, 0, 0))
        # as duas pernas, as travessas e a tábua onde o cartaz é colado
        for s in (-1, 1):
            m.add("Madeira", WOOD, lp.shape_box, side @ lp.place((s * 1.62, -2.42, 0)), size=(0.32, 5.0, 0.3), bevel=0.08)
        for y, tall in ((-0.35, 0.36), (-4.15, 0.36)):
            m.add("Madeira", WOOD, lp.shape_box, side @ lp.place((0, y, 0)), size=(3.1, tall, 0.22), bevel=0.06)
        m.add("Tabua", WOOD_DARK, lp.shape_box, side @ lp.place((0, -2.25, 0.02)), size=(3.0, 3.6, 0.12))
        sheet = side @ lp.place((0, -2.2, -0.15), (0, 0, 1.6 if face == 0 else -1.4))
        w, h = CARTAZ["size"][0] + 0.2, CARTAZ["size"][1] + 0.2
        corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        m.add("Borda", BORDER, lp.shape_slab, sheet, outline=lp.rounded_outline(corners, 0.14, 2), depth=0.06, plane="XY")
        inner = [(x * (1 - 0.3 / w), y * (1 - 0.3 / h)) for x, y in corners]
        m.add("Cartaz", PAPER, lp.shape_slab, sheet @ lp.place((0, 0, -0.035)), outline=lp.rounded_outline(inner, 0.1, 2), depth=0.06, plane="XY")
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.add("Fita", TAPE, lp.shape_box, sheet @ lp.place((sx * (w / 2 - 0.08), sy * (h / 2 - 0.08), -0.08), (0, 0, -45 * sx * sy)), size=(0.8, 0.26, 0.03))
    # a dobradiça de barbante no alto, e o chinelo velho que não deixa ele andar
    m.cylinder("Madeira", WOOD, 3.5, 0.2, pos=(0, high, 0), axis="X", segments=8, bevel=0.06)
    foot = lp.rounded_outline([(-0.42, -0.95), (0.42, -0.95), (0.5, 0.95), (-0.5, 0.95)], 0.42, 4)
    m.slab("Chinelo", HOSE, foot, 0.22, pos=(1.55, 0.13, -1.7), rot=(0, 24, 0), plane="XZ", bevel=0.05)
    at = lp.place((1.55, 0.24, -1.7), (0, 24, 0))
    for s in (-1, 1):
        m.add("Fita", TAPE, lp.shape_tube, at, points=[(0, 0.05, 0.5), (s * 0.22, 0.26, 0.2), (s * 0.42, 0.02, -0.3)], radius=0.07, segments=5, cap_rings=0)
    return m


def build():
    return [arco_iris(), base_inflavel(), cavalete()]


if __name__ == "__main__":
    lp.run(build)
