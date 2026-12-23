"""
Travas: a porta da casa e as travas (os pistões) que atravessam a frente dela (PlotBuilder.buildDoor e buildPistons; quem anima é a tela,
StarterPlayerScripts/DoorFX):
  Porta          a porta almofadada de cantos redondos, com o puxador de ouro (as peças Cor_ o PlotBuilder pinta com a cor da casa)
  TravaFerro     o pistão de ferro: tambor rebitado, volante vermelho e haste cromada
  TravaAco       o hidráulico azul: dois canos finos, manômetro e faixa de perigo
  TravaBlindado  o blindado preto e dourado, com anéis de energia e a haste de ouro
  TravaVazia     a vaga sem trava: só o encaixe e a luz vermelha
A Porta tem o frame no meio dela, a frente +Z. As travas, no meio do vão da porta (x), na altura da haste, a frente +Z: o tambor à esquerda, a
haste passa na frente da porta e entra no encaixe da direita. Peças que a tela mexe, pelo começo do nome: Haste (recolhe para -X), Valvula
(gira no ponto e no eixo dela, spin_axes) e Luz (verde = trancada).

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Travas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, METAL, NEON, RED, WHITE  # noqa: E402
from Esteiras import gem, soft, star  # noqa: E402

c = lp.rgb
VIEW = (0.35, 0.35, 1.3)
LIMIT, PORTA_LIMIT, VAZIA_LIMIT = 2500, 1900, 400  # como desenhado; o que vai para o jogo é um terço mais leve (hidden e simplify)
# as medidas do Config.PlotLook (Piston e Door): a boca do tambor, o comprimento dele e a haste
MOUTH, BARREL, R = -2.02, 4.7, 0.5
TIP = 1.88  # a ponta da haste trancada, já dentro do encaixe
LUZ = c(60, 255, 110)
IRON, IRON_DARK, STEEL, STEEL_DARK = c(136, 140, 152), c(78, 82, 96), c(66, 132, 214), c(34, 74, 140)
ARMOR, ARMOR_DARK, HAZARD = c(48, 50, 62), c(28, 29, 38), c(255, 206, 54)


def band(m, label, color, x, width, r, slope=0.07, segments=18, inner=R * 0.88, **mat):
    """Uma cinta em volta do tambor, de beirada inclinada até a parede dele (sem as tampas, que ninguém vê)."""
    h = width / 2
    m.lathe(label, color, [(inner, -h), (r, slope - h), (r, h - slope), (inner, h)], pos=(x, 0, 0), rot=(0, 0, -90), segments=segments, **mat)


def rod(m, color, tip, ring, r=0.23, mat=METAL):
    """A haste, da boca do tambor (e um pedaço lá dentro) até a ponta redonda, com o anel."""
    x0 = MOUTH - 0.25  # recolhida (Config.PlotLook.Piston.Pull), cabe inteira no tambor
    m.cylinder("Haste", color, TIP - x0, r, pos=((x0 + TIP) / 2, 0, 0), axis="X", segments=12, **mat)
    m.lathe("Haste", tip, [(0.0, 0.62), (0.22, 0.56), (0.36, 0.34), (0.38, -0.34), (0.3, -0.42), (0.0, -0.42)][::-1], pos=(TIP - 0.12, 0, 0), rot=(0, 0, -90), segments=14, **mat)
    m.torus("Haste", ring, 0.38, 0.07, pos=(TIP - 0.4, 0, 0), rot=(0, 0, 90), segments=14, tube_segments=5)


def catch(m, body, trim, bolt, light=LUZ, mat=METAL):
    """O encaixe da direita: a caixa gorda com a boca redonda, os parafusos e a luz."""
    x = 2.56
    soft(m, "Encaixe", body, (0.86, 1.06, 0.86), (x, 0, -0.08), 0.26, plane="XY", bevel=0.13, segments=1, **mat)
    m.torus("Encaixe", trim, 0.4, 0.11, pos=(x - 0.44, 0, 0), rot=(0, 0, 90), segments=14, tube_segments=5, **mat)
    soft(m, "Chapa", trim, (1.5, 1.14, 0.16), (x + 0.28, 0, -0.5), 0.3, plane="XY", bevel=0.06, segments=1, steps=2)
    for y in (-0.36, 0.36):
        m.dome("Parafuso", bolt, 0.1, 0.07, pos=(x + 0.8, y, -0.42), rot=(90, 0, 0), segments=7, rings=1)
    m.cylinder("Aro", INK, 0.12, 0.29, pos=(x + 0.02, 0, 0.36), axis="Z", segments=12)
    m.dome("Luz", light, 0.22, 0.17, pos=(x + 0.02, 0, 0.42), rot=(90, 0, 0), segments=12, rings=2, **NEON)


def base(m, plate, bolt):
    """Os dois pés que prendem o tambor na parede."""
    for x in (MOUTH - 0.95, MOUTH - BARREL + 0.95):
        soft(m, "Pe", plate, (0.62, 1.12, 0.62), (x, 0, -0.32), 0.24, plane="XY", bevel=0.08, segments=1, steps=2)
        for y in (-0.47, 0.47):
            m.dome("Parafuso", bolt, 0.08, 0.06, pos=(x, y, 0.0), rot=(90, 0, 0), segments=6, rings=1)


def lock(name):
    m = lp.Model(name, limit=LIMIT, view=VIEW)
    for label in ("Haste", "Valvula", "Luz"):
        m.separate(label)
    return m


def ferro():
    m = lock("TravaFerro")
    mid = MOUTH - BARREL / 2
    base(m, IRON_DARK, c(196, 200, 212))
    m.cylinder("Tambor", IRON, BARREL - 0.5, R * 0.94, pos=(mid, 0, 0), axis="X", segments=18, **METAL)
    m.dome("Tampa", IRON_DARK, R * 1.02, 0.42, pos=(MOUTH - BARREL + 0.34, 0, 0), rot=(0, 0, 90), segments=16, rings=3, **METAL)
    for k, x in enumerate((MOUTH - 0.24, MOUTH - 1.55, MOUTH - 3.1, MOUTH - BARREL + 0.42)):
        band(m, "Cinta", IRON_DARK, x, 0.4 if k else 0.56, R * 1.1, **METAL)
        for j in range(5):
            a = math.radians(-60 + 60 * j)
            m.dome("Rebite", c(206, 210, 222), 0.075, 0.06, pos=(x, R * 1.09 * math.sin(a), R * 1.09 * math.cos(a)), rot=(90 - math.degrees(a), 0, 0), segments=6, rings=1)
    m.torus("Boca", INK, 0.32, 0.12, pos=(MOUTH, 0, 0), rot=(0, 0, 90), segments=14, tube_segments=4)
    # o volante vermelho, no meio do tambor, de frente
    v = (MOUTH - 2.32, 0, R + 0.2)
    m.spin("Valvula", v, (0, 0, 1))
    m.cylinder("Eixo", IRON_DARK, 0.34, 0.13, pos=(v[0], 0, R + 0.02), axis="Z", segments=10)
    m.torus("Valvula", RED, 0.42, 0.095, pos=v, rot=(90, 0, 0), segments=18, tube_segments=6)
    for k in range(3):
        m.cylinder("Valvula", RED, 0.8, 0.065, pos=v, rot=(0, 0, 60 * k), segments=6)
    m.dome("Valvula", c(255, 214, 90), 0.15, 0.11, pos=(v[0], 0, v[2] + 0.03), rot=(90, 0, 0), segments=10, rings=2)
    rod(m, CHROME, IRON, RED)
    catch(m, IRON, IRON_DARK, c(206, 210, 222))
    m.pivot()
    return m


def aco():
    m = lock("TravaAco")
    mid = MOUTH - BARREL / 2
    base(m, STEEL_DARK, WHITE)
    m.cylinder("Tambor", STEEL, BARREL - 1.2, R * 0.9, pos=(mid - 0.05, 0, 0), axis="X", segments=18, **METAL)
    for x in (MOUTH - 0.42, MOUTH - BARREL + 0.42):  # os blocos das pontas, de cantos redondos
        soft(m, "Bloco", STEEL_DARK, (0.8, 1.14, 1.06), (x, 0, 0), 0.3, plane="ZY", bevel=0.12, segments=1)
    for y in (-0.42, 0.42):  # os tirantes cromados por fora
        m.cylinder("Tirante", CHROME, BARREL - 1.0, 0.1, pos=(mid, y, 0.36), axis="X", segments=8, **METAL)
        for x in (MOUTH - 0.02, MOUTH - BARREL + 0.02):
            m.cylinder("Porca", CHROME, 0.14, 0.17, pos=(x, y, 0.36), axis="X", segments=6, **METAL)
    # a faixa de perigo: gomos amarelos e pretos em volta
    for k in range(6):
        m.cylinder("Faixa" if k % 2 else "FaixaEscura", HAZARD if k % 2 else INK, 0.17, R * 0.955, pos=(MOUTH - 1.05 - 0.17 * k, 0, 0), axis="X", segments=18)
    m.torus("Boca", INK, 0.32, 0.12, pos=(MOUTH, 0, 0), rot=(0, 0, 90), segments=14, tube_segments=4)
    # o manômetro de frente, com o ponteiro que gira
    v = (MOUTH - 2.95, 0.0, R + 0.16)
    m.spin("Valvula", v, (0, 0, 1))
    m.cylinder("Relogio", CHROME, 0.3, 0.44, pos=(v[0], 0, R + 0.0), axis="Z", segments=18, bevel=0.06, **METAL)
    m.cylinder("Mostrador", WHITE, 0.32, 0.34, pos=(v[0], 0, R + 0.01), axis="Z", segments=16)
    for k in range(5):
        a = math.radians(210 - 60 * k)
        m.box("Marca", RED if k > 2 else INK, (0.1, 0.045, 0.02), pos=(v[0] + 0.26 * math.cos(a), 0.26 * math.sin(a), R + 0.18), rot=(0, 0, math.degrees(a)))
    m.prism("Valvula", RED, [(-0.08, -0.05), (0.27, 0.0), (-0.08, 0.05)], 0.05, pos=(v[0], 0, R + 0.21), plane="XY")
    m.dome("Valvula", INK, 0.08, 0.06, pos=(v[0], 0, R + 0.21), rot=(90, 0, 0), segments=7, rings=1)
    # a mangueira por cima
    m.tube("Mangueira", INK, [(MOUTH - 0.5, 0.46, 0.2), (MOUTH - 0.75, 0.56, 0.26), (MOUTH - 1.6, 0.52, 0.32), (MOUTH - 2.4, 0.55, 0.3), (MOUTH - 2.95, 0.42, 0.34)], 0.09, segments=6, cap_rings=1)
    rod(m, CHROME, STEEL, HAZARD)
    catch(m, STEEL, STEEL_DARK, WHITE)
    m.pivot()
    return m


def blindado():
    m = lock("TravaBlindado")
    mid = MOUTH - BARREL / 2
    glow = c(80, 232, 255)
    base(m, GOLD_DARK, GOLD)
    m.cylinder("Tambor", ARMOR, BARREL - 0.7, R * 0.98, pos=(mid, 0, 0), axis="X", segments=8, bevel=0.08, **METAL)  # sextavado, de chapa
    m.lathe("Tampa", GOLD, [(0.0, 0.0), (0.24, 0.02), (0.44, 0.17), (0.56, 0.42), (0.56, 0.66), (0.0, 0.66)][::1], pos=(MOUTH - BARREL + 0.02, 0, 0), rot=(0, 0, -90), segments=18, **METAL)
    band(m, "Colar", GOLD, MOUTH - 0.32, 0.66, R * 1.12, slope=0.13, **METAL)
    m.torus("Boca", ARMOR_DARK, 0.34, 0.13, pos=(MOUTH - 0.01, 0, 0), rot=(0, 0, 90), segments=14, tube_segments=4)
    for x in (MOUTH - 0.95, MOUTH - 1.3, MOUTH - 3.55):  # os anéis de energia
        m.cylinder("Energia", glow, 0.13, R * 1.02, pos=(x, 0, 0), axis="X", segments=16, **NEON)
        m.cylinder("Colar", ARMOR_DARK, 0.09, R * 1.08, pos=(x - 0.12, 0, 0), axis="X", segments=16)
    # a chapa de ouro da frente com a estrela que gira
    v = (MOUTH - 2.4, 0, R + 0.18)
    m.spin("Valvula", v, (0, 0, 1))
    soft(m, "Placa", GOLD_DARK, (1.5, 0.98, 0.3), (v[0], 0, R - 0.08), 0.3, plane="XY", bevel=0.08, segments=1, **METAL)
    m.cylinder("Placa", ARMOR, 0.2, 0.44, pos=(v[0], 0, R + 0.03), axis="Z", segments=16, bevel=0.04)
    m.prism("Valvula", GOLD, star(0.38, 0.52), 0.16, pos=v, plane="XY", bevel=0.03, **METAL)
    m.dome("Valvula", glow, 0.13, 0.1, pos=(v[0], 0, v[2] + 0.06), rot=(90, 0, 0), segments=9, rings=2, **NEON)
    for x in (-0.6, 0.6):
        for y in (-0.33, 0.33):
            m.dome("Rebite", GOLD, 0.08, 0.06, pos=(v[0] + x, y, R + 0.06), rot=(90, 0, 0), segments=6, rings=1, **METAL)
    rod(m, GOLD, ARMOR, glow, r=0.26)
    catch(m, ARMOR, GOLD, GOLD_DARK)
    m.pivot()
    return m


def vazia():
    m = lp.Model("TravaVazia", limit=VAZIA_LIMIT, view=VIEW)
    m.separate("Luz")
    x = 2.56
    soft(m, "Chapa", c(120, 124, 138), (1.5, 1.0, 0.16), (x + 0.28, 0, -0.5), 0.3, plane="XY", bevel=0.06, segments=1, steps=2)
    m.torus("Encaixe", c(78, 82, 96), 0.28, 0.08, pos=(x, 0, -0.38), rot=(90, 0, 0), segments=12, tube_segments=5)
    m.dome("Luz", c(255, 70, 60), 0.17, 0.12, pos=(x, 0, -0.42), rot=(90, 0, 0), segments=12, rings=2, **NEON)
    m.pivot()
    return m


def porta():
    """4 x 6 x 0,4 studs, a dobradiça à esquerda (de quem olha da rua)."""
    m = lp.Model("Porta", limit=PORTA_LIMIT, view=(0.5, 0.3, 1.3))
    white = c(200, 200, 204)  # o PlotBuilder pinta as Cor_ e as CorEscura_
    deep = c(150, 150, 156)
    soft(m, "Cor", white, (3.96, 5.96, 0.36), (0, 0, 0), 0.22, plane="XY", bevel=0.07, segments=1)
    for s in (1, -1):  # as almofadas dos dois lados (as de dentro, mais simples)
        for x in (-0.93, 0.93):
            for y, h in ((1.45, 2.3), (-1.55, 2.0)):
                soft(m, "CorEscura", deep, (1.5, h, 0.1), (x, y, s * 0.19), 0.24, plane="XY", bevel=0.045, segments=1, steps=2 if s > 0 else 1)
                if s > 0:
                    soft(m, "Cor", white, (1.12, h - 0.4, 0.18), (x, y, 0.2), 0.2, plane="XY", bevel=0.08, segments=1, steps=2)
        # o espelho e a maçaneta redonda
        soft(m, "Ouro", GOLD_DARK, (0.42, 1.1, 0.1), (1.6, -0.12, s * 0.23), 0.2, plane="XY", bevel=0.04, segments=1, steps=2, **METAL)
        m.sphere("Ouro", GOLD, 0.25, pos=(1.6, 0.02, s * 0.44), segments=12 if s > 0 else 8, rings=7 if s > 0 else 5, **METAL)
    m.cylinder("Furo", INK, 0.05, 0.06, pos=(1.6, -0.42, 0.28), axis="Z", segments=8)
    # o olho mágico e as dobradiças
    m.torus("Ouro", GOLD, 0.15, 0.05, pos=(0, 2.62, 0.2), rot=(90, 0, 0), segments=12, tube_segments=5, **METAL)
    m.dome("Vidro", c(140, 220, 255), 0.12, 0.07, pos=(0, 2.62, 0.18), rot=(90, 0, 0), segments=10, rings=2)
    for y in (2.1, 0, -2.1):
        m.capsule("Ouro", GOLD_DARK, 0.7, 0.1, pos=(-1.94, y, 0.18), segments=8, rings=1, **METAL)
    m.pivot()
    return m


def build():
    return [porta(), ferro(), aco(), blindado(), vazia()]


if __name__ == "__main__":
    lp.run(build)
