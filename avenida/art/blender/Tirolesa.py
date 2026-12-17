"""Tirolesa e escadas (fase 3, Task 28; spec A.9 item 4), com as medidas de avenida/builder/zipline.py. Desenho animado:
madeira de parquinho, formas redondas, cantos chanfrados e cores fortes.
  TorreTirolesa       a torre alta no topo do morro (frame da âncora: o pé 0,1 abaixo do topo do morro, o -Z olha o cabo):
                      4 postes de madeira em (+-leg, +-leg) com sapata, as cruzes dos lados, o deck de tábuas, o
                      guarda-corpo branco e vermelho (aberto na frente, de onde se desce, e atrás, onde a escada chega), o
                      pórtico amarelo na frente (os postes da frente sobem até ele) com a garra do cabo e a placa da seta, a
                      cobertura listrada atrás em cima dos postes de trás, a bandeira e a escada de mão atrás (a TrussPart
                      do jogo fica dentro dela)
  TorreTirolesaBaixa  a torre baixa na areia (frame: no chão, o -Z olha o morro): os 2 postes com as escoras, a trave amarela,
                      a garra onde o cabo acaba, o freio (pneu e mola no cabo) e o tapete de chegada embaixo de onde se cai
  Escada              um lance da escada de mão de madeira (frame: y = 0 embaixo, o plano da escada em z = 0, a parede no +Z):
                      os 2 trilhos, um degrau a cada LADDER["step"] e os 2 ganchos no alto, que encostam no beiral ou nas
                      lajes; o gerador empilha lances esticados em Y
O cabo é peça do gerador (o comprimento muda), e a roldana de quem desce é do servidor (Game/Zipline).

Rodar: python3 avenida/art/blender/build_all.py Tirolesa"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import zipline as zp  # noqa: E402

SHARP = lp.ORGANIC_ANGLE

WOOD = lp.rgb(204, 150, 96)
WOOD_DARK = lp.rgb(150, 100, 62)
WOOD_LIGHT = lp.rgb(226, 182, 124)
PLANK_LINE = lp.rgb(170, 118, 72)
WHITE = lp.rgb(248, 248, 250)
RED = lp.rgb(232, 56, 60)
YELLOW = lp.rgb(255, 204, 40)
STEEL = lp.rgb(150, 160, 178)
DARK = lp.rgb(52, 56, 70)
STONE = lp.rgb(170, 166, 158)
METAL = dict(material="Metal")


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, pts, r, segments=6, material=""):
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, material=material)


def model(name, view):
    m = lp.Model(name, limit=zp.MODELS[name]["tris"], view=view, sharp=SHARP)
    m.pivot()
    return m


def ladder(m, x0, z0, y0, y1, hook_to=None, label="Escada", color=WOOD_LIGHT):
    """Escada de mão no plano z = z0 (a parede no +Z), centrada em x0, de y0 a y1: os trilhos, os degraus a cada step e, com
    hook_to, os ganchos no alto até z = hook_to."""
    L = zp.LADDER
    rw, rd = L["rail"]
    for k in (-1, 1):
        rbox(m, label, color, (rw, y1 - y0, rd), (x0 + k * L["rail_x"], (y0 + y1) / 2, z0), bevel=0.08)
    y = y0 + L["step"] / 2
    while y < y1 - 0.25:
        m.cylinder(label, color, 2 * L["rail_x"], L["rung_r"], pos=(x0, y, z0), axis="X", segments=6)
        y += L["step"]
    if hook_to is not None:
        for k in (-1, 1):
            x = x0 + k * L["rail_x"]
            tube(m, label, color, [(x, y1 - 0.25, z0), (x, y1 - 0.25, hook_to), (x, y1 - 0.65, hook_to)], 0.09, segments=5)


# ---------------------------------------------------------------------------
# a torre alta
# ---------------------------------------------------------------------------

def torre_alta():
    T = zp.TOWER
    m = model("TorreTirolesa", view=(1.0, 0.55, -1.3))
    h, d, leg = T["half"], T["deck"], T["leg"]
    # os 4 postes (os da frente até o pórtico, os de trás até a cobertura) com a sapata de pedra
    for kx in (-1, 1):
        for kz in (-1, 1):
            top = T["gantry"] if kz < 0 else T["canopy"]
            m.cylinder("Poste", WOOD_DARK, top - 0.3, T["leg_d"] / 2 - 0.05, pos=(kx * leg, 0.3 + (top - 0.3) / 2, kz * leg),
                       segments=8, bevel=0.05)
            m.cylinder("Sapata", STONE, 0.5, 0.62, pos=(kx * leg, 0.2, kz * leg), segments=8, bevel=0.06)
    # as cruzes dos 4 lados, embaixo do deck, e a viga em volta no meio
    for a, b in (((-leg, -leg), (leg, -leg)), ((leg, -leg), (leg, leg)), ((leg, leg), (-leg, leg)), ((-leg, leg), (-leg, -leg))):
        for y0, y1 in ((0.8, d - 0.9), (d - 0.9, 0.8)):
            tube(m, "Viga", WOOD, [(a[0], y0, a[1]), (b[0], y1, b[1])], 0.13, segments=5)
        tube(m, "Viga", WOOD, [(a[0], d / 2, a[1]), (b[0], d / 2, b[1])], 0.15, segments=5)
    # o deck de tábuas
    rbox(m, "Deck", WOOD_LIGHT, (2 * h, T["thick"], 2 * h), (0, d - T["thick"] / 2, 0), bevel=0.12, segments=2)
    for i in range(1, 6):
        z = -h + i * 2 * h / 6
        rbox(m, "Tabua", PLANK_LINE, (2 * h - 0.5, 0.04, 0.08), (0, d + 0.01, z))
    # o guarda-corpo: corrimão vermelho e grade branca dos lados e atrás (aberto no meio, onde a escada chega)
    rt, r = T["rail_t"], T["rail"]
    side = h - rt / 2
    runs = [[(-side, -h + 0.2), (-side, side), (-T["gap"], side)], [(side, -h + 0.2), (side, side), (T["gap"], side)]]
    for run in runs:
        tube(m, "Corrimao", RED, [(x, d + r - 0.1, z) for x, z in run], 0.13, segments=6)
        tube(m, "Grade", WHITE, [(x, d + r / 2, z) for x, z in run], 0.07, segments=5)
        for (xa, za), (xb, zb) in zip(run, run[1:]):
            n = max(1, round(math.hypot(xb - xa, zb - za) / 1.1))
            for i in range(n + 1):
                t = i / n
                if (xa, za) != run[0] and i == 0:
                    continue
                m.cylinder("Grade", WHITE, r - 0.1, 0.06, pos=(xa + (xb - xa) * t, d + (r - 0.1) / 2, za + (zb - za) * t), segments=5)
    # o pórtico na frente: a viga amarela em cima dos postes da frente, a garra do cabo embaixo dela e a placa da seta
    by = T["gantry"] - T["beam"] / 2
    rbox(m, "Portico", YELLOW, (2 * leg + 1.0, T["beam"], T["beam"]), (0, by, -leg), bevel=0.15, segments=2)
    clamp = d + zp.LIFT + zp.STAND + zp.HANG  # onde o cabo começa (Start)
    rbox(m, "Garra", DARK, (0.5, by - T["beam"] / 2 - clamp + 0.2, 0.5), (0, (by - T["beam"] / 2 + clamp) / 2 + 0.1, -leg), bevel=0.08, **METAL)
    m.cylinder("Garra", STEEL, 0.3, 0.42, pos=(0, clamp + 0.1, -leg), axis="X", segments=10, **METAL)
    rbox(m, "Placa", RED, (3.2, 1.4, 0.25), (0, T["gantry"] + 0.75, -leg), bevel=0.2, segments=2)
    m.prism("Seta", WHITE, [(-1.0, 0.18), (0.35, 0.18), (0.35, 0.45), (1.1, 0.0), (0.35, -0.45), (0.35, -0.18), (-1.0, -0.18)],
            0.06, pos=(0, T["gantry"] + 0.75, -leg - 0.16), rot=(0, 0, -20), plane="XY")
    # a cobertura listrada atrás, apoiada no alto dos postes de trás, descendo para trás, com as escoras dos postes da frente
    slope, thick = 0.25, 0.22
    z0, z1 = -0.4, h + 0.5  # a beirada da frente e a de trás
    yb = T["canopy"] + thick / 2 + 0.01  # o meio da lona em cima dos postes de trás (z = leg)

    def mid(z):
        return yb + slope * (leg - z)

    tilt = math.degrees(math.atan(slope))
    stripes = 5
    width = 2 * leg + 1.6
    span = (z1 - z0) * math.hypot(1.0, slope)
    for i in range(stripes):
        x = -width / 2 + (i + 0.5) * width / stripes
        rbox(m, "Lona", RED if i % 2 == 0 else WHITE, (width / stripes, thick, span), (x, mid((z0 + z1) / 2), (z0 + z1) / 2),
             rot=(tilt, 0, 0), bevel=0.06)
    for k in (-1, 1):
        tube(m, "Viga", WOOD, [(k * leg, T["canopy"] - 1.2, -leg), (k * leg, mid(z0 + 0.3) - thick / 2 - 0.1, z0 + 0.3)], 0.12,
             segments=5)
    # a bandeira no poste da frente da direita
    mast = 3.2
    m.cylinder("Mastro", WHITE, mast, 0.09, pos=(leg, T["gantry"] + mast / 2, -leg), segments=6)
    m.prism("Bandeira", YELLOW, [(0.0, 0.0), (1.6, -0.45), (0.0, -0.9)], 0.06, pos=(leg, T["gantry"] + mast - 0.05, -leg),
            plane="XY")
    m.sphere("Mastro", RED, 0.16, pos=(leg, T["gantry"] + mast + 0.1, -leg), segments=8, rings=4)
    # a escada de mão atrás, na face de fora da TrussPart, com os ganchos na beirada do deck
    tx, ty, tz, tl = zp.tower_truss()
    plane = tz + zp.TRUSS / 2 - 0.2
    ladder(m, tx, plane, 0.05, d + zp.LADDER["up"], hook_to=h + 0.05)
    return m


# ---------------------------------------------------------------------------
# a torre baixa
# ---------------------------------------------------------------------------

def torre_baixa():
    L = zp.LOW
    c = zp.cable()
    m = model("TorreTirolesaBaixa", view=(1.0, 0.5, -1.4))
    post, top = L["post"], L["top"]
    for k in (-1, 1):
        m.cylinder("Poste", WOOD_DARK, top - 0.3, L["post_d"] / 2 - 0.04, pos=(k * post, 0.3 + (top - 0.3) / 2, 0), segments=8,
                   bevel=0.05)
        m.cylinder("Sapata", STONE, 0.5, 0.58, pos=(k * post, 0.2, 0), segments=8, bevel=0.06)
        # escora para trás (+Z), longe de onde se cai
        tube(m, "Viga", WOOD, [(k * post, top - 3.5, 0.2), (k * post, 0.15, 4.2)], 0.14, segments=5)
        m.cylinder("Sapata", STONE, 0.4, 0.4, pos=(k * post, 0.15, 4.2), segments=8)
    # a trave amarela e a garra onde o cabo acaba
    by = top - L["beam"] / 2
    rbox(m, "Trave", YELLOW, (2 * post + 1.0, L["beam"], L["beam"]), (0, by, 0), bevel=0.14, segments=2)
    clamp = c["clamp"]
    rbox(m, "Garra", DARK, (0.5, by - L["beam"] / 2 - clamp + 0.2, 0.5), (0, (by - L["beam"] / 2 + clamp) / 2 + 0.1, 0), bevel=0.08,
         **METAL)
    # o freio no cabo, na frente da trave: o pneu e a mola (o cabo sobe para o morro, o -Z)
    rise = (c["start"][1] - c["end"][1]) / math.hypot(c["start"][0] - c["end"][0], c["start"][2] - c["end"][2])
    tilt = math.degrees(math.atan(rise))
    zt = -1.3
    m.torus("Freio", DARK, 0.5, 0.22, pos=(0, clamp + rise * -zt, zt), rot=(90 + tilt, 0, 0), segments=12, tube_segments=5)
    tube(m, "Mola", STEEL, [(0, clamp + rise * 0.25, -0.25), (0, clamp + rise * 1.0, -1.0)], 0.2, segments=6, material="Metal")
    # o tapete de chegada embaixo de onde se cai (END_OUT na frente da trave)
    zl = -zp.END_OUT
    rbox(m, "Tapete", RED, (4.6, 0.25, 4.6), (0, 0.22, zl), bevel=0.1, segments=2)
    rbox(m, "Faixa", YELLOW, (4.7, 0.27, 0.6), (0, 0.22, zl), bevel=0.08)
    rbox(m, "Faixa", YELLOW, (0.6, 0.27, 4.7), (0, 0.22, zl), bevel=0.08)
    # a bandeira no poste da direita
    mast = 2.6
    m.cylinder("Mastro", WHITE, mast, 0.08, pos=(post, top + mast / 2, 0), segments=6)
    m.prism("Bandeira", YELLOW, [(0.0, 0.0), (1.3, -0.38), (0.0, -0.76)], 0.06, pos=(post, top + mast - 0.05, 0), plane="XY")
    return m


# ---------------------------------------------------------------------------
# a escada de mão (um lance)
# ---------------------------------------------------------------------------

def escada():
    L = zp.LADDER
    m = model("Escada", view=(1.0, 0.35, -1.6))
    ladder(m, 0.0, 0.0, 0.0, L["seg"], hook_to=L["hook"])
    return m


def build():
    return [torre_alta(), torre_baixa(), escada()]


if __name__ == "__main__":
    lp.run(build)
