"""Praça e Ferro-Velho em 3D (fase 3, Task 26), no lugar das versões em blocos do world.py (build_plaza e build_junkshop):
cada um no frame da âncora da versão em blocos de hoje (o pé da âncora em y = 0, a Pivot na origem), com as medidas de
avenida/builder/plaza.py. Desenho animado como a praia e a natureza: formas redondas e gordinhas, cantos chanfrados, cores
fortes e chapadas, nada de caixa em cima de caixa. A praça é a vista mais cheia do mapa: poucos triângulos em cada um.
  FerroVelho: o barraco de chapas remendadas (ferrugem, verde-água e mostarda) com o fundo e os lados de telhado inclinado,
    o balcão de tábuas com o tampo vermelho e a sucata em cima (a engrenagem, o pistão e a campainha: Sucata), as
    prateleiras de dentro com latas e um volante (Prateleira), a lâmpada pendurada (Lampada, neon), o toldo listrado de
    vermelho e creme com a franja de ondinhas nos postes, a placa escura com a moldura dourada e a engrenagem (o texto é do
    jogo), o guindaste amarelo de treliça saindo do canto de trás (o mastro, a cabine, a lança, o contrapeso e o carrinho)
    com o ímã gigante de ferradura (Ima: o cabo, o ímã vermelho e as pontas de prata, que balança e gira) em cima da pilha
    de 3 carros amassados (Carros), os pneus empilhados (Pneu), os tambores (Tambor), os caixotes (Caixote) e a chapa
    encostada (Chapa)
  Chafariz: a bacia grande de mármore com a faixa de azulejo, a borda redonda (Borda) e a água (Agua), o fundo azul, a
    coluna torneada com o anel dourado, a bacia do meio com a água, o pescoço e a taça de cima com o pedestal da estátua, a
    água caindo da taça e da bacia do meio (Jato) e os 4 esguichos com o arco de água
  EstatuaMascote: o mascote do jogo em ouro (personagem original): um ladrãozinho cabeçudo de gorro com pompom, máscara de
    bandido com os olhos arregalados, nariz de bolinha e sorriso, camisa listrada e bermuda, a mão esquerda na cintura e a
    direita erguendo o malote com o $, num pedestal redondo; a frente para -Z
  CanteiroPraca: a floreira redonda de pedra com a borda arredondada e a faixa de azulejo, a terra e as flores em volta (o
    arbusto de cima é o Arbusto de sempre, outra âncora)

Rodar: python3 avenida/art/blender/build_all.py Praca"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

import plaza as pz  # noqa: E402
from Praia import half_disc, shape_ribbon  # noqa: E402

SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: formas redondas com poucos triângulos

MARBLE = lp.rgb(244, 242, 236)
MARBLE_DARK = lp.rgb(214, 210, 202)
TILE = lp.rgb(56, 186, 206)
POOL = lp.rgb(118, 214, 232)
WATER = lp.rgb(70, 185, 235)
GOLD = lp.rgb(255, 200, 61)
GOLD_DARK = lp.rgb(214, 150, 36)
GOLD_LIGHT = lp.rgb(255, 228, 120)
STONE = lp.rgb(206, 196, 182)
SOIL = lp.rgb(110, 74, 48)
LEAF = lp.rgb(84, 176, 66)
PINK = lp.rgb(255, 111, 181)
YELLOW = lp.rgb(255, 200, 61)
WHITE = lp.rgb(255, 255, 255)
POLLEN = lp.rgb(255, 196, 40)

RUST = lp.rgb(184, 100, 62)
RUST_DARK = lp.rgb(136, 74, 50)
TEAL = lp.rgb(72, 152, 164)
MUSTARD = lp.rgb(228, 174, 58)
STEEL = lp.rgb(150, 158, 172)
WOOD = lp.rgb(170, 114, 66)
WOOD_LIGHT = lp.rgb(204, 150, 96)
WOOD_DARK = lp.rgb(122, 82, 52)
RED = lp.rgb(214, 64, 54)
CREAM = lp.rgb(250, 244, 232)
IRON = lp.rgb(64, 66, 78)
NAVY = lp.rgb(38, 40, 52)
CRANE_YELLOW = lp.rgb(255, 194, 36)
BLACK = lp.rgb(40, 40, 48)
GLASS = lp.rgb(150, 214, 245)
TIRE = lp.rgb(44, 44, 52)
MAGNET = lp.rgb(228, 52, 52)
SILVER = lp.rgb(222, 228, 238)
LAMP = lp.rgb(255, 226, 150)
CONCRETE = lp.rgb(156, 156, 166)
CARS = (lp.rgb(76, 126, 204), lp.rgb(112, 176, 92), lp.rgb(222, 92, 78))


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, pts, r, segments=6, material=""):
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, material=material)


def model(name, view):
    spec = pz.MODELS[name]
    m = lp.Model(name, limit=spec["tris"], view=view, sharp=SHARP)
    for label in spec["colors"]:  # cada rótulo repintado é uma MeshPart só dele
        m.separate(label)
    for label in spec["loose"]:  # o que não colide fica em MeshParts só dele (o teste das Hitboxes separa pelo rótulo)
        m.separate(label)
    for label, (point, axis) in pz.SPIN.get(name, {}).items():
        m.spin(label, point, axis)
    m.pivot()
    return m


def gear_outline(r_out, r_in, teeth):
    """Contorno de engrenagem (dentes quadradinhos de ponta redonda) no plano, para o prism."""
    pts = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        w = math.pi / teeth
        for da, r in ((-0.5 * w, r_in), (-0.3 * w, r_out), (0.3 * w, r_out), (0.5 * w, r_in)):
            pts.append((r * math.cos(a + da), r * math.sin(a + da)))
    return pts


def toward(p0, p1):
    """O giro em Y (graus, para o place) que leva o +X de um bloco de p0 para p1 (no chão)."""
    return math.degrees(math.atan2(-(p1[2] - p0[2]), p1[0] - p0[0]))


# ---------------------------------------------------------------------------
# Ferro-Velho
# ---------------------------------------------------------------------------

def barraco(m):
    """O barraco de chapas: o fundo e os 2 lados (o telhado inclinado do toldo em cima), as chapas remendadas de dentro e de
    fora, as nervuras dos lados e as prateleiras com a tralha."""
    back_top, front_z, front_top = 9.4, 1.75, 8.42
    rbox(m, "Parede", RUST_DARK, (13.9, back_top, 0.7), (0, back_top / 2, -3.5), bevel=0.12)
    for k in (-1, 1):
        side = lp.rounded_outline([(-3.85, 0.0), (front_z, 0.0), (front_z, front_top), (-3.85, back_top - 0.05)], [0, 0, 0.2, 0.2], steps=2)
        m.slab("Parede", RUST, side, 0.7, pos=(k * 6.4, 0, 0), plane="ZY", bevel=0.1, segments=1)
        # a chapa de remendo de fora (verde-água num lado, mostarda no outro) e as nervuras
        rbox(m, "Parede", TEAL if k < 0 else MUSTARD, (0.1, 4.6, 2.6), (k * 6.8, 3.6, -1.6 + 0.6 * k), bevel=0.04)
        for y in (2.2, 5.6):
            m.cylinder("Parede", RUST_DARK, 5.2, 0.08, pos=(k * 6.79, y, -1.0), axis="Z", segments=5)
    # as chapas de dentro do fundo (o que se vê por cima do balcão) e as de fora, levemente tortas
    for x, w, h, color, tilt in ((-4.1, 3.9, 8.6, RUST, -1.5), (0.0, 4.2, 8.9, TEAL, 1.0), (4.1, 3.9, 8.3, MUSTARD, -0.8)):
        rbox(m, "Parede", color, (w, h, 0.1), (x, h / 2 + 0.1, -3.1), rot=(0, 0, tilt), bevel=0.04)
    for x, w, h, color in ((-3.4, 5.2, 7.6, TEAL), (3.6, 4.6, 6.8, RUST)):
        rbox(m, "Parede", color, (w, h, 0.1), (x, h / 2 + 0.3, -3.9), bevel=0.04)
    # as prateleiras com as latas, o volante e a calota (Prateleira: dentro, atrás do balcão)
    for y in (4.4, 6.3):
        rbox(m, "Prateleira", WOOD_DARK, (11.0, 0.16, 0.75), (0, y, -2.66), bevel=0.04)
        for x in (-5.0, 5.0):
            rbox(m, "Prateleira", IRON, (0.12, 0.45, 0.6), (x, y - 0.3, -2.72))
    for x, color in ((-4.2, RED), (-3.5, TEAL), (-2.8, MUSTARD)):
        m.cylinder("Prateleira", color, 0.7, 0.28, pos=(x, 4.83, -2.66), segments=8)
    m.torus("Prateleira", IRON, 0.5, 0.09, pos=(1.2, 4.95, -2.8), rot=(90, 0, 0), segments=12, tube_segments=4)
    m.cylinder("Prateleira", SILVER, 0.12, 0.45, pos=(3.6, 4.93, -2.75), axis="Z", segments=10, material="Metal")
    rbox(m, "Prateleira", RED, (1.4, 0.7, 0.6), (-2.4, 6.73, -2.66), bevel=0.08)
    m.cylinder("Prateleira", STEEL, 0.55, 0.35, pos=(2.6, 6.66, -2.66), segments=8, material="Metal")


def balcao(m):
    """O balcão de compra (a peça Counter em blocos, com o PromptPoint do jogo em cima da frente): o corpo, as tábuas da frente,
    o tampo vermelho e a sucata em cima (a engrenagem, o pistão e a campainha)."""
    rbox(m, "Balcao", WOOD, (12.9, 3.1, 2.25), (0, 1.55, 1.5), bevel=0.1)
    planks = (WOOD_LIGHT, WOOD, WOOD_DARK, WOOD_LIGHT, WOOD, WOOD_DARK)
    for i, color in enumerate(planks):
        x = -6.45 + 12.9 * (i + 0.5) / len(planks)
        rbox(m, "Balcao", color, (12.9 / len(planks) - 0.08, 2.85, 0.12), (x, 1.5, 2.66), bevel=0.04)
    rbox(m, "Balcao", RED, (13.3, 0.25, 2.8), (0, 3.3, 1.5), bevel=0.1)
    # a sucata em cima (onde os blocos tinham o Scrap e o ScrapPiston), longe do meio da frente (o prompt)
    m.prism("Sucata", STEEL, gear_outline(0.78, 0.6, 8), 0.18, pos=(-3.0, 3.52, 1.3), plane="XZ", material="Metal")
    m.cylinder("Sucata", IRON, 0.22, 0.28, pos=(-3.0, 3.62, 1.3), segments=8)
    m.cylinder("Sucata", STEEL, 0.75, 0.42, pos=(2.5, 3.8, 1.5), segments=10, material="Metal")
    m.cylinder("Sucata", SILVER, 0.55, 0.13, pos=(2.5, 4.42, 1.5), segments=6, material="Metal")
    m.cylinder("Sucata", IRON, 0.16, 0.3, pos=(2.5, 4.74, 1.5), segments=8)
    m.lathe("Sucata", GOLD, [(0, 3.42), (0.32, 3.42), (0.32, 3.47), (0.26, 3.6), (0.14, 3.7), (0.05, 3.82), (0, 3.84)],
            pos=(4.9, 0, 2.1), segments=10, material="Metal")


def toldo(m):
    """O toldo listrado de vermelho e creme, do alto do fundo até os postes da frente, com a franja de ondinhas, os 2 postes
    de cano e a lâmpada pendurada embaixo."""
    za, ya, zb, yb = -3.9, 9.55, 4.32, 8.05
    run = math.hypot(zb - za, ya - yb)
    tilt = math.degrees(math.atan2(ya - yb, zb - za))
    n, w = 5, 15.0
    sw = w / n
    for k in range(n):
        x = -w / 2 + sw * (k + 0.5)
        c, c2 = (RED, CREAM) if k % 2 == 0 else (CREAM, RED)
        rbox(m, "Toldo", c, (sw + 0.01, 0.14, run), (x, (ya + yb) / 2, (za + zb) / 2), rot=(tilt, 0, 0), bevel=0.05)
        for j in (-1, 1):
            m.prism("Toldo", c2, half_disc(sw / 4 - 0.02, steps=4), 0.1, pos=(x + j * sw / 4, yb - 0.04, zb + 0.02), plane="XY")
    for k in (-1, 1):
        m.cylinder("Poste", IRON, 8.15, 0.2, pos=(k * 7.2, 8.15 / 2, 4.0), segments=8, material="Metal")
        m.cylinder("Poste", IRON, 0.12, 0.36, pos=(k * 7.2, 0.06, 4.0), segments=8, material="Metal")
    # a lâmpada pendurada (no lugar da Lamp de neon em blocos, com a PointLight)
    m.cylinder("Lampada", IRON, 0.85, 0.04, pos=(0, 8.52, -0.5), segments=4)
    m.lathe("Lampada", TEAL, [(0, 7.75), (0.62, 7.75), (0.5, 7.92), (0.22, 8.12), (0, 8.15)], pos=(0, 0, -0.5), segments=10)
    m.sphere("Lampada", LAMP, 0.24, pos=(0, 7.68, -0.5), segments=8, rings=5, material="Neon")


def placa(m):
    """A placa: a tábua escura (o texto FERRO-VELHO é do jogo, na face 0,1 atrás da face da peça Title em blocos), a moldura
    dourada, os parafusos, o suporte nas pernas e a engrenagem dourada na ponta."""
    axis, face, inward, (u0, u1), (v0, v1) = pz.MODELS["FerroVelho"]["text"][0]
    front = face + inward * 0.1  # -2.5
    cy = (v0 + v1) / 2
    rbox(m, "Placa", NAVY, (13.2, 2.8, 0.3), (0, cy, front - 0.15), bevel=0.08)
    rbox(m, "Placa", IRON, (11.2, 2.2, 0.5), (0, cy, front - 0.55), bevel=0.06)
    hw, hh = 6.75, 1.45
    frame = lp.rounded_outline([(-hw, cy - hh), (hw, cy - hh), (hw, cy + hh), (-hw, cy + hh)], 0.4, steps=2)
    m.loop("Moldura", GOLD, [(x, y, front - 0.18) for x, y in frame], 0.17, depth_radius=0.2, normal=(0, 0, 1), segments=6, material="Metal")
    for x in (-hw, hw):
        for y in (cy - hh, cy + hh):
            m.sphere("Moldura", GOLD_LIGHT, 0.17, pos=(x, y, front + 0.02), segments=6, rings=4, material="Metal")
    for x in (-5.0, 5.0):
        m.cylinder("Placa", IRON, 1.6, 0.2, pos=(x, 9.95, -3.45), segments=8, material="Metal")
    m.prism("Moldura", GOLD, gear_outline(1.0, 0.78, 8), 0.26, pos=(7.45, 12.75, front - 0.05), plane="XY", material="Metal")
    m.cylinder("Moldura", GOLD_DARK, 0.36, 0.32, pos=(7.45, 12.75, front - 0.05), axis="Z", segments=10, material="Metal")


def guindaste(m):
    """O guindaste de treliça amarela: o mastro no canto de trás (dentro da Hitbox do fundo), a cabine, a torre de cima com os
    tirantes, a lança até em cima da pilha de carros, o contrapeso e o carrinho na ponta (de onde o cabo do ímã desce)."""
    mx, mz, side = pz.CRANE["mast"]
    top, (j0, j1), peak = pz.CRANE["top"], pz.CRANE["jib"], pz.CRANE["peak"]
    tx, tz = pz.MAGNET["at"]
    h = side / 2 - 0.1
    corners = [(mx - h, mz - h), (mx + h, mz - h), (mx + h, mz + h), (mx - h, mz + h)]
    for x, z in corners:
        m.cylinder("Guindaste", CRANE_YELLOW, top, 0.1, pos=(x, top / 2, z), segments=6)
    for i in range(4):  # o X das 4 faces, de cima do barraco até o alto
        (xa, za), (xb, zb) = corners[i], corners[(i + 1) % 4]
        pts = [((xa, xb)[k % 2], 9.4 + 0.97 * k, (za, zb)[k % 2]) for k in range(7)]
        tube(m, "Guindaste", CRANE_YELLOW, pts, 0.07, segments=4)
    rbox(m, "Guindaste", CRANE_YELLOW, (side + 0.4, 0.4, side + 0.4), (mx, top + 0.1, mz), bevel=0.08)
    # a cabine na frente do alto do mastro, com a janela e a faixa preta
    rbox(m, "Guindaste", CRANE_YELLOW, (1.3, 1.4, 1.3), (mx, 14.5, mz + 1.15), bevel=0.18)
    rbox(m, "Guindaste", GLASS, (0.95, 0.6, 0.06), (mx, 14.75, mz + 1.82), bevel=0.02, material="Glass")
    rbox(m, "Guindaste", BLACK, (1.34, 0.18, 1.34), (mx, 14.05, mz + 1.15))
    # a lança de treliça (2 banzos embaixo, 1 em cima e os X dos lados) do mastro até a ponta, em cima da pilha
    d = Vector((tx - mx, 0.0, tz - mz))
    u = d.normalized()
    n = Vector((-u.z, 0.0, u.x))
    p0, p1 = Vector((mx, 0.0, mz)) - u * 0.35, Vector((tx, 0.0, tz)) + u * 0.6
    up0, up1 = Vector((0.0, j0, 0.0)), Vector((0.0, j1, 0.0))
    for s in (-1, 1):
        tube(m, "Guindaste", CRANE_YELLOW, [p0 + n * 0.42 * s + up0, p1 + n * 0.42 * s + up0], 0.1, segments=6)
    tube(m, "Guindaste", CRANE_YELLOW, [p0 + up1, p1 + up1], 0.1, segments=6)
    steps = 16
    for s in (-1, 1):
        pts = [p0.lerp(p1, k / steps) + (n * 0.42 * s + up0 if k % 2 == 0 else up1) for k in range(steps + 1)]
        tube(m, "Guindaste", CRANE_YELLOW, pts, 0.06, segments=4)
    # o contrapeso atrás (do outro lado do mastro) e a torre de cima com os tirantes
    c1 = Vector((mx, 0.0, mz)) - u * 3.4
    ry = toward(c1, Vector((mx, 0.0, mz)))
    mid = (c1 + Vector((mx, 0.0, mz))) / 2
    rbox(m, "Guindaste", CRANE_YELLOW, (3.6, 0.35, 0.8), (mid.x, j0 + 0.05, mid.z), rot=(0, ry, 0), bevel=0.06)
    rbox(m, "Guindaste", CONCRETE, (1.2, 1.3, 1.1), (c1.x + u.x * 0.5, j0 - 0.6, c1.z + u.z * 0.5), rot=(0, ry, 0), bevel=0.12)
    apex = Vector((mx, peak, mz))
    for s in (-1, 1):
        tube(m, "Guindaste", CRANE_YELLOW, [Vector((mx, top + 0.3, mz)) + n * 0.4 * s, apex], 0.09, segments=5)
    for end in (p1 + up1, c1 + up0):
        tube(m, "Guindaste", BLACK, [apex, end], 0.045, segments=4)
    # o carrinho na ponta da lança (o alto do cabo do ímã fica dentro dele quando o ímã sobe e desce)
    t0, t1 = pz.CRANE["trolley"]
    rbox(m, "Guindaste", CRANE_YELLOW, (1.1, t1 - t0, 0.9), (tx, (t0 + t1) / 2, tz), rot=(0, toward(Vector((mx, 0, mz)), Vector((tx, 0, tz))), 0),
         bevel=0.12)
    rbox(m, "Guindaste", BLACK, (1.14, 0.16, 0.94), (tx, t0 + 0.25, tz), rot=(0, toward(Vector((mx, 0, mz)), Vector((tx, 0, tz))), 0))


def ima(m):
    """O ímã gigante de ferradura (Ima: o cabo, o gancho, o ímã vermelho e as pontas de prata) pendurado do carrinho, em cima
    da pilha; gira em volta do cabo e sobe e desce (o alto do cabo é o Pivot_Ima)."""
    (px, py, pz_), _ = pz.SPIN["FerroVelho"]["Ima"]
    top, bottom = pz.MAGNET["top"], pz.MAGNET["bottom"]
    r, t = 1.2, 0.5
    cy = top - r - t  # o centro do arco (o alto do ímã em `top`)
    m.cylinder("Ima", IRON, py - (cy + r), 0.07, pos=(px, (py + cy + r) / 2, pz_), segments=6)
    m.sphere("Ima", IRON, 0.22, pos=(px, cy + r + t - 0.05, pz_), segments=6, rings=4)
    legs = bottom + 0.55
    pts = [(px - r, legs, pz_)] + [(px + r * math.cos(math.pi * (1 - k / 8)), cy + r * math.sin(math.pi * (1 - k / 8)), pz_)
                                   for k in range(9)] + [(px + r, legs, pz_)]
    tube(m, "Ima", MAGNET, pts, t, segments=8)
    for s in (-1, 1):
        m.cylinder("Ima", SILVER, 0.55, t + 0.02, pos=(px + s * r, bottom + 0.275, pz_), segments=10, bevel=0.05, material="Metal")


def carro_amassado(m, pos, yaw, color, seed):
    """Um carro amassado e achatado (Carros): a carroceria baixa de cantos redondos, a cabine esmagada, o vidro escuro e 2
    rodas do lado da frente."""
    M = at(pos, (0, yaw, 0))
    body = lp.rounded_outline([(-1.9, 0.0), (1.9, 0.0), (1.9, 0.72), (1.25, 0.92), (-1.45, 0.95), (-1.9, 0.68)],
                              [0.12, 0.12, 0.25, 0.2, 0.2, 0.25], steps=1)
    m.add("Carros", color, lp.shape_slab, M, outline=body, depth=2.5, plane="XY", bevel=0.1, segments=1)
    cab = [(-0.95, 0.9), (0.85, 0.9), (0.55, 1.22 + 0.04 * seed), (-0.7, 1.2)]
    m.add("Carros", color, lp.shape_prism, M, outline=cab, depth=2.1, plane="XY")
    m.add("Carros", lp.rgb(52, 62, 82), lp.shape_prism, M, outline=[(-0.8, 0.95), (0.7, 0.95), (0.47, 1.16), (-0.6, 1.15)],
          depth=2.16, plane="XY")
    for x in (-1.2, 1.2):
        m.add("Carros", TIRE, lp.shape_cylinder, M @ at((x, 0.36, 1.2)), length=0.32, radius=0.36, axis="Z", segments=8)


def ferro_velho():
    m = model("FerroVelho", view=(0.75, 0.55, 1.3))
    barraco(m)
    balcao(m)
    toldo(m)
    placa(m)
    guindaste(m)
    ima(m)
    # a pilha de 3 carros amassados (a Hitbox: plaza.PILE), encostada no lado direito do barraco
    cx, cz = pz.PILE["center"]
    for k, (dy, yaw, dx, dz) in enumerate(((0.0, 4.0, 0.0, 0.1), (1.12, -9.0, 0.15, -0.15), (2.24, 12.0, -0.12, 0.05))):
        carro_amassado(m, (cx + dx, dy, cz + dz), yaw, CARS[k], k)
    # Task 27: a pilha foi 1,5 stud para -x e a frente dos carros passa da parede do lado para dentro do barraco; dois
    # caixotes empilhados no canto de dentro (atrás do balcão, embaixo das prateleiras) escondem
    for y, color in ((0.875, WOOD_DARK), (2.63, WOOD)):
        rbox(m, "Caixote", color, (1.05, 1.75, 2.5), (5.55, y, -1.92), bevel=0.08)
    # os pneus empilhados na frente (onde os blocos tinham os Tire) e os tambores do lado da pilha
    for k in range(3):
        m.torus("Pneu", TIRE, 0.98, 0.3, pos=(9.8, 0.3 + 0.62 * k, 2.6), segments=10, tube_segments=4)
    for x, z, color in ((11.85, -2.7, RED), (11.75, -0.95, TEAL)):
        prof = [(0, 0), (0.72, 0), (0.78, 0.08), (0.76, 0.55), (0.82, 0.62), (0.76, 0.7), (0.76, 1.3), (0.82, 1.38), (0.76, 1.45),
                (0.78, 1.92), (0.72, 2.0), (0, 2.0)]
        m.lathe("Tambor", color, prof, pos=(x, 0, z), segments=10)
    # os caixotes e a chapa encostada (do lado esquerdo, onde os blocos tinham os Crate e a ScrapSheet)
    rbox(m, "Caixote", WOOD, (2.4, 2.4, 2.4), (-9.0, 1.2, -1.0), rot=(0, 8, 0), bevel=0.14)
    rbox(m, "Caixote", WOOD_DARK, (2.46, 0.3, 2.46), (-9.0, 1.2, -1.0), rot=(0, 8, 0))
    rbox(m, "Caixote", WOOD_LIGHT, (1.6, 2.3, 1.6), (-9.2, 3.55, -1.1), rot=(0, 22, 0), bevel=0.12)
    rbox(m, "Chapa", STEEL, (3.2, 2.0, 0.12), (-9.5, 1.08, 2.3), rot=(-12, -15, 0), bevel=0.04, material="Metal")
    return m


# ---------------------------------------------------------------------------
# chafariz
# ---------------------------------------------------------------------------

def chafariz():
    m = model("Chafariz", view=(1.0, 0.6, -1.3))
    cup = pz.FOUNTAIN["cup"]
    # nível 1: a bacia grande (o corpo até 1,18, dentro da Hitbox), a faixa de azulejo, a borda redonda, o fundo e a água
    m.lathe("Bacia", MARBLE, [(0, 0), (11.1, 0), (11.25, 0.12), (11.25, 1.02), (11.05, 1.18), (10.55, 1.18), (10.45, 1.05), (10.45, 0.7),
                              (0, 0.7)], segments=28)
    m.torus("Bacia", TILE, 11.2, 0.1, pos=(0, 0.52, 0), segments=28, tube_segments=3)
    m.torus("Borda", MARBLE_DARK, 10.82, 0.3, pos=(0, 1.22, 0), segments=28, tube_segments=4)
    m.cylinder("Bacia", POOL, 0.05, 10.44, pos=(0, 0.735, 0), segments=28)
    m.cylinder("Agua", WATER, 0.3, 10.42, pos=(0, 0.9, 0), segments=28, material="Glass")
    # a coluna torneada com o anel dourado, a bacia do meio com a água e o pescoço
    m.lathe("Coluna", MARBLE, [(0, 0.7), (1.45, 0.7), (1.45, 1.0), (1.1, 1.25), (0.85, 1.6), (0.75, 3.0), (0.85, 4.4), (1.15, 5.2),
                               (1.42, 5.6), (1.42, 5.95), (0, 5.95)], segments=14)
    m.torus("Coluna", GOLD, 0.78, 0.1, pos=(0, 3.0, 0), segments=12, tube_segments=3, material="Metal")
    m.lathe("Prato", MARBLE, [(0, 5.85), (1.3, 5.85), (2.2, 6.1), (3.6, 6.35), (4.55, 6.65), (4.72, 6.95), (4.52, 7.06), (4.3, 6.86),
                              (0, 6.74)], segments=24)
    m.torus("Prato", TILE, 4.64, 0.07, pos=(0, 6.72, 0), segments=24, tube_segments=3)
    m.cylinder("Agua", WATER, 0.16, 4.3, pos=(0, 6.86, 0), segments=24, material="Glass")
    m.lathe("Coluna", MARBLE, [(0, 6.74), (0.85, 6.74), (0.58, 7.1), (0.46, 8.0), (0.72, 8.65), (0.92, 8.9), (0, 8.9)], segments=12)
    # nível 3: a taça com a borda dourada, a água e o pedestal da estátua no meio (o alto em `cup`)
    m.lathe("Taca", MARBLE, [(0, 8.85), (0.7, 8.85), (1.45, 9.02), (1.86, 9.3), (1.9, cup - 0.08), (1.72, cup - 0.05), (1.6, 9.28), (0, 9.24)],
            segments=18)
    m.torus("Taca", GOLD, 1.8, 0.09, pos=(0, cup - 0.11, 0), segments=18, tube_segments=3, material="Metal")
    m.cylinder("Agua", WATER, 0.12, 1.62, pos=(0, 9.32, 0), segments=18, material="Glass")
    m.cylinder("Taca", MARBLE_DARK, cup - 9.1, 0.95, pos=(0, (cup + 9.1) / 2, 0), segments=16, bevel=0.06)
    # a água caindo em cortina (fitas largas lado a lado, viradas para fora): da taça para a bacia do meio e da bacia do meio
    # para a grande
    for n, path, widths in ((6, ((1.86, 9.4), (2.3, 9.15), (2.6, 8.1), (2.74, 7.0)), (1.7, 1.9, 2.3, 2.5)),
                            (12, ((4.74, 7.0), (5.2, 6.7), (5.5, 5.2), (5.72, 3.2), (5.86, 1.05)), (2.35, 2.55, 2.75, 2.9, 3.0))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5) / n
            d = Vector((math.cos(a), 0, math.sin(a)))
            pts = [tuple(d * r + Vector((0, y, 0))) for r, y in path]
            m.add("Jato", WATER, shape_ribbon, None, points=pts, widths=list(widths), thick=0.12, up=tuple(d), segments=4,
                  material="Glass")
    # os 4 esguichos (onde os blocos tinham os jatos baixos) com o arco de água até a coluna
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = Vector((math.cos(a), 0, math.sin(a)))
        base = d * 6.4
        m.cylinder("Esguicho", MARBLE_DARK, 0.5, 0.36, pos=(base.x, 0.95, base.z), segments=8, bevel=0.06)
        m.sphere("Esguicho", GOLD, 0.16, pos=(base.x, 1.12, base.z), segments=6, rings=4, material="Metal")
        pts = [d * r + Vector((0, y, 0)) for r, y in ((6.3, 1.4), (5.4, 2.55), (4.2, 2.95), (3.0, 2.4), (2.1, 1.2))]
        m.add("Jato", WATER, lp.shape_sweep, None, points=[tuple(p) for p in pts], radius=[0.09, 0.1, 0.1, 0.11, 0.12], segments=4,
              material="Glass")
    return m


# ---------------------------------------------------------------------------
# estátua do mascote
# ---------------------------------------------------------------------------

def estatua():
    m = model("EstatuaMascote", view=(0.45, 0.25, -1.4))
    G, D, L = GOLD, GOLD_DARK, GOLD_LIGHT
    met = "Metal"
    m.lathe("Base", D, [(0, 0), (1.05, 0), (1.05, 0.14), (0.9, 0.22), (0.88, 0.36), (0.98, 0.45), (0, 0.45)], segments=18, material=met)
    # os tênis, as pernas, a bermuda e o corpo redondo com a camisa listrada
    for x, z in ((-0.4, -0.2), (0.42, -0.06)):
        m.blob("Sapato", D, 0.34, pos=(x, 0.62, z), scale=(0.85, 0.62, 1.35), subdivisions=1, material=met)
    for x in (-0.36, 0.36):
        m.cylinder("Corpo", G, 0.75, 0.24, pos=(x, 1.08, -0.02), segments=8, material=met)
    m.sphere("Corpo", D, 0.6, pos=(0, 1.42, 0), scale=(1.05, 0.6, 0.86), segments=10, rings=6, material=met)
    m.sphere("Corpo", G, 0.82, pos=(0, 2.0, 0), scale=(1.0, 1.05, 0.88), segments=14, rings=9, material=met)
    for y, r in ((1.62, 0.74), (2.02, 0.82), (2.42, 0.71)):
        m.torus("Listra", D, r, 0.075, pos=(0, y, 0), scale=(1, 1, 0.88), segments=14, tube_segments=3, material=met)
    # a cabeça grande com as orelhas, a máscara de bandido, os olhos, o nariz e o sorriso
    m.sphere("Cabeca", G, 0.92, pos=(0, 3.6, 0), segments=14, rings=10, material=met)
    for x in (-0.9, 0.9):
        m.sphere("Cabeca", G, 0.2, pos=(x, 3.6, 0.02), segments=6, rings=4, material=met)
    m.torus("Mascara", D, 0.88, 0.15, pos=(0, 3.72, 0), scale=(1, 1.25, 1), segments=16, tube_segments=4, material=met)
    for x in (-0.3, 0.3):
        m.sphere("Olho", L, 0.19, pos=(x, 3.74, -1.0), scale=(1, 1.25, 0.55), segments=6, rings=4, material=met)
        m.sphere("Olho", D, 0.075, pos=(x * 0.95, 3.72, -1.1), segments=5, rings=3, material=met)
    m.sphere("Cabeca", G, 0.21, pos=(0, 3.46, -0.95), segments=6, rings=4, material=met)
    tube(m, "Mascara", D, [(-0.34, 3.22, -0.78), (-0.18, 3.12, -0.79), (0, 3.09, -0.8), (0.18, 3.12, -0.79), (0.34, 3.22, -0.78)], 0.05,
         segments=4, material=met)
    # o gorro com a dobra e o pompom
    m.lathe("Gorro", D, [(0, 3.8), (0.99, 3.8), (0.99, 4.0), (0.86, 4.36), (0.58, 4.6), (0, 4.7)], segments=14, material=met)
    m.torus("Gorro", D, 0.94, 0.14, pos=(0, 3.86, 0), segments=14, tube_segments=4, material=met)
    m.sphere("Gorro", L, 0.26, pos=(0, 4.88, 0), segments=8, rings=6, material=met)
    # os braços: a mão esquerda na cintura e a direita (+X) erguendo o malote
    tube(m, "Braco", G, [(-0.66, 2.45, 0.0), (-1.12, 2.05, 0.02), (-0.82, 1.7, -0.08)], 0.19, segments=6, material=met)
    m.sphere("Braco", G, 0.23, pos=(-0.76, 1.66, -0.1), segments=6, rings=5, material=met)
    tube(m, "Braco", G, [(0.66, 2.45, 0.0), (1.05, 3.15, -0.05), (1.02, 3.95, -0.1)], 0.19, segments=6, material=met)
    m.sphere("Braco", G, 0.25, pos=(1.0, 4.1, -0.1), segments=6, rings=5, material=met)
    # o malote: o saco, o laço, o tufo em cima e o $ na frente
    m.sphere("Malote", D, 0.68, pos=(1.0, 4.95, -0.1), scale=(1.0, 1.05, 0.9), segments=12, rings=8, material=met)
    m.torus("Malote", G, 0.2, 0.07, pos=(1.0, 5.66, -0.1), segments=10, tube_segments=3, material=met)
    m.cylinder("Malote", D, 0.3, 0.12, pos=(1.0, 5.86, -0.1), radius2=0.32, segments=8, material=met)
    m.text("Cifrao", L, "$", 0.85, 0.12, pos=(1.0, 4.95, -0.72), material=met)
    return m


# ---------------------------------------------------------------------------
# floreira redonda da praça
# ---------------------------------------------------------------------------

def flor(m, label, color, pos, r):
    """Flor de 5 pétalas de ponta (disco chato deitado) com o miolo amarelo."""
    pts = [((r if k % 2 == 0 else r * 0.45) * math.cos(math.pi * k / 5), (r if k % 2 == 0 else r * 0.45) * math.sin(math.pi * k / 5))
           for k in range(10)]
    m.prism(label, color, pts, r * 0.3, pos=pos, plane="XZ")
    m.sphere("Miolo", POLLEN, r * 0.36, pos=(pos[0], pos[1] + r * 0.12, pos[2]), scale=(1, 0.6, 1), segments=5, rings=3)


def canteiro_praca():
    m = model("CanteiroPraca", view=(1.0, 0.8, -1.3))
    R = pz.PLANTER["d"] / 2
    m.lathe("Borda", STONE, [(0, 0), (R - 0.12, 0), (R, 0.1), (R, 0.86), (R - 0.08, 1.0), (R - 0.45, 1.0), (R - 0.52, 0.92), (0, 0.92)],
            segments=18)
    m.torus("Borda", TILE, R - 0.03, 0.1, pos=(0, 0.5, 0), segments=20, tube_segments=3)
    m.lathe("Terra", SOIL, [(0, 0.9), (R - 0.5, 0.9), (R - 0.52, 1.02), (1.6, 1.12), (0, 1.15)], segments=12)
    colors = (("Flor", PINK), ("Flor2", YELLOW), ("Flor3", WHITE))
    m.torus("Folha", LEAF, 2.45, 0.42, pos=(0, 1.1, 0), scale=(1, 0.62, 1), segments=18, tube_segments=5)
    for k in range(6):
        a = 2 * math.pi * (k + 0.25) / 6
        x, z = 2.45 * math.cos(a), 2.45 * math.sin(a)
        label, color = colors[k % 3]
        flor(m, label, color, (x, 1.36 + 0.05 * (k % 2), z), 0.34)
    return m


def build():
    return [ferro_velho(), chafariz(), estatua(), canteiro_praca()]


if __name__ == "__main__":
    lp.run(build)
