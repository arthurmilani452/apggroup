"""Enfeites do mapa em 3D (fase 3, parte E, Task 3), no lugar dos enfeites de bloco: a caixa de correio, a trave do campinho, o
balanço de pneu da árvore, a toalha de praia, a bola de mato, o telão de neon e a poça de lava. Desenho animado como os bichinhos
e a natureza: tudo redondo, bolotas, cápsulas e tubos, sem quina viva. Cada um no frame da âncora da versão em blocos de hoje (o
pé em y = 0, a peça Pivot na origem), até 600 triângulos; os que se repetem (caixa, toalha, bola de mato) são bem mais magros.
  CaixaCorreio  caixa de correio de poste: o poste de madeira, a caixa de barril (Caixa repinta) com a frente para +Z e a
                bandeirinha do lado +X (Bandeira repinta)
  Trave         a trave do campinho: moldura branca redonda (dois postes e o travessão), as duas escoras de trás e a rede
                (Rede, transparente na âncora); a boca para +X, os postes em z = -3 e +3
  Balanco       o galho grosso, as duas cordas e o pneu em pé; a Pivot no chão, debaixo das cordas (o galho vem do -X)
  ToalhaPraia   a toalha deitada (Toalha repinta), com duas listras (Listra repinta) e o rolinho de travesseiro; 2,2 x 4,4
  BolaMato      a bola de mato do deserto: um emaranhado redondo de galhinhos (Mato repinta, de 1 de diâmetro) e a bolinha
                menor para +X
  TelaoNeon     a moldura do telão da fachada (14 x 7,875 de tela, a Screen em blocos fica na frente dela, a -Z): placa escura
                de cantos redondos, o tubo de neon em volta da tela e o fio de neon embaixo (Neon repinta); a parede é z = 0
  PocaLava      a poça de lava de 14 x 10: o fundo aceso (Lava repinta, Neon), as bolhas quentes e as pedras escuras da borda

Rodar: python3 avenida/art/blender/build_all.py Enfeites"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402

PROP_TRIS = 600  # cada modelo novo da parte E

SHARP = lp.ORGANIC_ANGLE

WOOD = lp.rgb(120, 85, 55)
MAIL = lp.rgb(200, 60, 50)
FLAG = lp.rgb(255, 200, 61)
WHITE = lp.rgb(250, 250, 250)
NET = lp.rgb(236, 240, 246)
BARK = lp.rgb(110, 76, 48)
ROPE = lp.rgb(150, 128, 92)
TYRE = lp.rgb(40, 40, 44)
TOWEL = lp.rgb(255, 111, 181)
STRIPE = lp.rgb(255, 255, 255)
SCRUB = lp.rgb(175, 135, 85)
SCRUB_DARK = lp.rgb(136, 105, 66)  # 78% do tom de referência (a âncora repinta os três: Mato, MatoEscura e MatoClara)
SCRUB_PALE = lp.rgb(210, 162, 102)  # 120%
PLATE = lp.rgb(30, 30, 44)
GLOW = lp.rgb(46, 230, 214)
LAVA = lp.rgb(255, 110, 40)
LAVA_HOT = lp.rgb(255, 214, 80)
CRUST = lp.rgb(92, 70, 66)


def place_scale(scale):
    return lp.place(scale=scale)


def model(name, view=(1.0, 0.7, -1.3)):
    return lp.Model(name, limit=PROP_TRIS, view=view, sharp=SHARP)


# ---------------------------------------------------------------------------------------------------- caixa de correio

def caixa_correio():
    m = model("CaixaCorreio", view=(1.0, 0.45, 1.3))
    # o poste de madeira (0,35 de grossura, 3,2 de altura), o pé e a ponta arredondados
    m.lathe("Poste", WOOD, [(0.0, 0.0), (0.18, 0.1), (0.17, 3.1), (0.0, 3.25)], segments=6)
    # a caixa: um barril deitado (1,1 de largura, 0,9 de altura e 1,7 de fundo), a frente (a porta) para +Z, o fundo mais fino
    m.lathe("Caixa", MAIL, [(0.0, -0.84), (0.36, -0.7), (0.46, 0.2), (0.3, 0.75), (0.0, 0.86)], pos=(0, 3.55, 0.15),
            rot=(90, 0, 0), scale=(1.2, 1.0, 1.0), segments=8)
    # a bandeirinha do lado +X: o cabo em pé e a ponta redonda
    m.capsule("Bandeira", FLAG, 0.62, 0.12, pos=(0.72, 3.92, 0.1), segments=6, rings=1)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- trave

def trave():
    m = model("Trave", view=(1.4, 0.45, -1.2))
    r, hz, top, c = 0.2, 3.0, 3.4, 0.45  # o poste (0,4 de grossura) em z = -3 e +3, o travessão em y = 3,4 e o canto redondo (raio c)

    # a moldura, um tubo só: o pé fincado no chão, o poste, o canto redondo (de 30 em 30 graus), o travessão e o outro lado
    left = [(0, top - c + c * math.sin(math.radians(t)), -hz + c - c * math.cos(math.radians(t))) for t in (0, 30, 60, 90)]
    right = [(0, y, -z) for _, y, z in reversed(left)]
    path = [(0, 0.1, -hz)] + left + right + [(0, 0.1, hz)]
    m.tube("Poste", WHITE, path, r, segments=6, cap_rings=1)
    # as escoras de trás (do canto de cima até o chão, para -X) e o tubo do fundo
    for s in (-1, 1):
        m.tube("Poste", WHITE, [(0, top - 0.15, s * hz), (-1.7, 0.1, s * hz)], 0.12, segments=6, cap_rings=1)
    m.tube("Poste", WHITE, [(-1.7, 0.1, -hz), (-1.7, 0.1, hz)], 0.12, segments=6, cap_rings=1)
    # a rede: uma folha fina de borda redonda, inclinada do travessão até o tubo do fundo
    length = math.hypot(1.7, top - 0.2)
    tilt = math.degrees(math.atan2(1.7, top - 0.2))
    outline = lp.rounded_outline([(-hz + 0.1, 0.0), (hz - 0.1, 0.0), (hz - 0.1, length), (-hz + 0.1, length)], 0.4, steps=2)
    m.slab("Rede", NET, outline, 0.08, pos=(-1.7, 0.1, 0), rot=(0, 0, -tilt), plane="ZY", bevel=0.02, segments=1)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- balanço de pneu

def balanco():
    m = model("Balanco", view=(0.2, 0.5, -1.6))
    # o galho grosso, do tronco (o -X) até um pouco depois da corda, mais fino na ponta
    m.capsule("Galho", BARK, 5.4, 0.46, radius2=0.3, pos=(-2.1, 8.2, 0), rot=(0, 0, -90), segments=6, rings=2)
    # as duas cordas, de cada lado do pneu
    for s in (-1, 1):
        m.tube("Corda", ROPE, [(0, 7.95, s * 0.32), (0, 3.4, s * 0.32)], 0.09, segments=6, cap_rings=1)
    # o pneu em pé (o furo para o Z)
    m.torus("Pneu", TYRE, 0.8, 0.4, pos=(0, 2.4, 0), rot=(90, 0, 0), segments=10, tube_segments=6)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- toalha de praia

def toalha_praia():
    m = model("ToalhaPraia", view=(0.6, 1.1, -1.0))
    outline = lp.rounded_outline([(-1.1, -2.2), (1.1, -2.2), (1.1, 2.2), (-1.1, 2.2)], 0.5, steps=2)
    m.slab("Toalha", TOWEL, outline, 0.12, pos=(0, 0.06, 0), plane="XZ", bevel=0.035, segments=1)
    # as listras atravessadas, lentes achatadas em cima do pano (a 1ª e a 3ª no pé, a 2ª no meio)
    for z in (-0.5, 0.35, 1.2):
        m.capsule("Listra", STRIPE, 1.7, 0.065, pos=(0, 0.12, z), rot=(0, 0, 90), segments=6, rings=1)
    # o rolinho de travesseiro na cabeceira
    m.capsule("Toalha", TOWEL, 0.8, 0.2, pos=(0, 0.27, -1.65), rot=(0, 0, 90), segments=6, rings=1)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- bola de mato

def bola_mato():
    m = model("BolaMato", view=(0.9, 0.7, -1.2))
    # a bola de 1 de diâmetro, o centro em y = 0,45: o miolo torto e tufos de galhinhos, em dois tons, saindo por todo lado
    m.blob("Mato", SCRUB, 0.46, pos=(0, 0.45, 0), subdivisions=2, lumps=0.06, seed=11)
    for k, (yaw, pitch, tone) in enumerate(((10, 20, 0), (80, -30, 1), (150, 35, 0), (215, -10, 1), (280, 50, 0), (335, -45, 1))):
        a, b = math.radians(yaw), math.radians(pitch)
        c = (0.4 * math.cos(b) * math.cos(a), 0.45 + 0.4 * math.sin(b), 0.4 * math.cos(b) * math.sin(a))
        m.blob(("MatoClara", "MatoEscura")[tone], (SCRUB_PALE, SCRUB_DARK)[tone], 0.27, pos=c, rot=(0, -yaw, pitch), scale=(1.2, 0.85, 0.85), subdivisions=1, lumps=0.05,
               seed=40 + k)
    # a bolinha de trás (0,6 de diâmetro, para +X): o miolo e dois tufos
    m.blob("MatoEscura", SCRUB_DARK, 0.25, pos=(0.5, 0.3, 0), subdivisions=1, lumps=0.05, seed=12)
    for k, (yaw, tone) in enumerate(((100, 0), (250, 1))):
        a = math.radians(yaw)
        m.blob(("Mato", "MatoEscura")[tone], (SCRUB, SCRUB_DARK)[tone], 0.16, pos=(0.5 + 0.22 * math.cos(a), 0.34, 0.22 * math.sin(a)), rot=(0, -yaw, 20),
               scale=(1.2, 0.85, 0.85), subdivisions=1, lumps=0.05, seed=60 + k)
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- telão de neon

SCREEN_W, SCREEN_H, BORDER, DEPTH = 14.0, 7.875, 0.6, 0.5  # a tela de referência, a moldura e a grossura (neon.py SCREEN)
LOW = 0.4  # a moldura começa acima do fio de neon de baixo


def telao_neon():
    m = model("TelaoNeon", view=(0.55, 0.3, -1.2))
    ow, oh = SCREEN_W + 2 * BORDER, SCREEN_H + 2 * BORDER
    cy = LOW + oh / 2
    # a placa escura de cantos redondos (a parede é o plano z = 0; a placa sai para -Z)
    outline = lp.rounded_outline([(-ow / 2, cy - oh / 2), (ow / 2, cy - oh / 2), (ow / 2, cy + oh / 2), (-ow / 2, cy + oh / 2)], 1.1,
                                 steps=2)
    m.slab("Moldura", PLATE, outline, DEPTH, pos=(0, 0, -DEPTH / 2), plane="XY", bevel=0.1, segments=1)
    # o tubo de neon em volta da tela (no meio da moldura) e o fio de neon embaixo
    ring = lp.rounded_outline([(-ow / 2 + BORDER / 2, cy - oh / 2 + BORDER / 2), (ow / 2 - BORDER / 2, cy - oh / 2 + BORDER / 2),
                               (ow / 2 - BORDER / 2, cy + oh / 2 - BORDER / 2), (-ow / 2 + BORDER / 2, cy + oh / 2 - BORDER / 2)],
                              0.6, steps=2)
    m.loop("Neon", GLOW, [(u, v, -DEPTH - 0.02) for u, v in ring], 0.1, depth_radius=0.1, normal=(0, 0, 1), segments=6, material="Neon")
    m.capsule("Neon", GLOW, ow - 0.4, 0.15, pos=(0, 0.2, -DEPTH / 2), rot=(0, 0, 90), segments=6, rings=1, material="Neon")
    m.pivot()
    return m


# ---------------------------------------------------------------------------------------------------- poça de lava

def poca_lava():
    from Arvores import shape_lathe_fx

    m = model("PocaLava", view=(0.5, 1.2, -1.0))
    rx, rz = 6.1, 4.2
    # o fundo aceso: um disco de contorno torto e borda redonda (0,2 de altura, o canto da borda de 60 em 60 graus), esticado para
    # 11 x 7,2 (o perfil vem em unidades do raio; a borda tem 0,1 de raio nos dois eixos depois de esticada)
    e = 0.1 / rx
    m.add("Lava", LAVA, shape_lathe_fx, lp.place(scale=(rx, 1.0, rz)), "Neon",
          profile=[(0.0, 0.2), (1.0, 0.2), (1.0 + 0.87 * e, 0.15), (1.0 + 0.87 * e, 0.05), (1.0, 0.0), (0.0, 0.0)], segments=14,
          radial=lambda a, y, r: r * (1 + 0.06 * math.sin(3 * a + 1.0) + 0.035 * math.sin(5 * a)))
    # as bolhas mais quentes, meio enterradas
    for k, (x, z, r) in enumerate(((-1.8, 0.6, 0.45), (1.9, -0.9, 0.55))):
        m.blob("LavaHot", LAVA_HOT, r, pos=(x, 0.1, z), subdivisions=1, seed=22 + k, material="Neon")
    # as pedras escuras da borda, em volta da poça
    for k in range(7):
        a = math.radians(k * 51 + 14)
        r = 0.75 + 0.15 * (k % 3)
        m.blob("Crosta", CRUST, r, pos=((rx + 0.3) * math.cos(a), 0.1, (rz + 0.25) * math.sin(a)), rot=(0, 40 * k, 0), scale=(1.15, 0.75, 1.0),
               subdivisions=1, seed=30 + k)
    m.pivot()
    return m


def build():
    return [caixa_correio(), trave(), balanco(), toalha_praia(), bola_mato(), telao_neon(), poca_lava()]


if __name__ == "__main__":
    lp.run(build)
