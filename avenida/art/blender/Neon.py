"""Cidade Neon caprichada (fase 3, Task 21; spec A.6e e A.6h): os modelos novos da Cidade Neon e o varal de luzes do mapa, no
frame da âncora da versão em blocos (a Pivot na origem, a frente para -Z), com as medidas de avenida/builder/neon.py. Desenho
animado dos jogos famosos do Roblox: formas redondas e gordinhas, cantos chanfrados, cores fortes e neon saturado.
  Holograma1, 2 e 3: o projetor redondo de metal com o anel de neon e a lente, o feixe de luz translúcido (Feixe) e o Holo
    (translúcido, de neon) que gira e flutua: o diamante lapidado, o raio e a estrela, cada um com o anel inclinado em volta
  BarracaLanche: o carrinho creme com a faixa colorida (Toldo) e o emblema do hambúrguer na frente, as rodas, o balcão de
    madeira com a chapa, os lanches e as bisnagas (Comida), os 4 postes (Poste), o toldo de gomos listrados com a franja
    (Toldo e ToldoBranco), as 3 lanternas de papel (Lanterna) e o letreiro com o tubo de neon (Neon) para o texto do jogo
  LetreiroNeon: a placa escura (as faces 0,1 atrás do texto do jogo, dos dois lados), a moldura de metal de cantos
    redondos, o tubo de neon gordo em volta (Neon), as lâmpadas dos cantos e o suporte na parede (-X)
  VaralLuz: o cabo curvo com as presilhas nas pontas e 4 lâmpadas de vidro (Vidro, translúcido) com o miolo de neon
    (Lampada1..4, a cor de cada uma) nos bocais
  CarroVoador: a carroceria gordinha (Body), a cúpula de vidro (Vidro), as asinhas, o spoiler, os jatos e os pés de flutuar
    de neon, os faróis e o neon embaixo
  Outdoor: o poste com a sapata e o colar, a estrutura atrás (vigas e mãos-francesas), a tela (Tela) com a face 0,1 atrás do
    texto do jogo, a moldura de metal, o tubo de neon em volta (Neon) e as 3 luminárias nos braços curvos (Luz)
  Holofote: a base redonda com a faixa de neon (Base) e a cabeça que gira (Cabeca): o prato, o garfo, o canhão de luz
    virado para o céu com a lente de neon e as aletas

Rodar: python3 avenida/art/blender/build_all.py Neon"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

import neon as nt  # noqa: E402
from Praia import half_disc, star_outline  # noqa: E402

SHARP = lp.ORGANIC_ANGLE

DARK = lp.rgb(40, 40, 56)
DARK2 = lp.rgb(58, 58, 78)
METAL = lp.rgb(196, 200, 214)
CREAM = lp.rgb(250, 242, 226)
WHITE = lp.rgb(250, 250, 252)
WOOD = lp.rgb(186, 128, 78)
WOOD_DARK = lp.rgb(132, 88, 56)
TIRE = lp.rgb(46, 46, 54)
RED = lp.rgb(232, 60, 60)
YELLOW = lp.rgb(255, 204, 40)
ORANGE = lp.rgb(255, 140, 50)
CYAN = lp.rgb(46, 230, 214)
PINK = lp.rgb(255, 111, 181)
VIOLET = lp.rgb(163, 91, 255)
WARM = lp.rgb(255, 236, 190)
BUN = lp.rgb(232, 164, 82)
MEAT = lp.rgb(120, 70, 46)
LETTUCE = lp.rgb(110, 200, 80)
GLASS = lp.rgb(170, 226, 255)
BOARD = lp.rgb(24, 22, 36)


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, pts, r, segments=6, material=""):
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, material=material)


def rect_loop(m, label, color, hw, hh, corner, radius, depth, center=(0, 0, 0), normal="z", segments=6, steps=2, material=""):
    """Tubo em volta de um retângulo 2·hw x 2·hh de cantos redondos, no plano XY (normal z: hw no X, hh no Y) ou deitado no
    plano XZ (normal y: hw no X, hh no Z), em `center`."""
    ring = lp.rounded_outline([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], corner, steps=steps)
    cx, cy, cz = center
    if normal == "z":
        pts, nrm = [(cx + a, cy + b, cz) for a, b in ring], (0, 0, 1)
    else:
        pts, nrm = [(cx + a, cy, cz + b) for a, b in ring], (0, 1, 0)
    m.loop(label, color, pts, radius, depth_radius=depth, normal=nrm, segments=segments, material=material)


def model(name, view=(1.0, 0.55, -1.3), extra=()):
    """O Model do lowpoly com os rótulos repintados, os soltos, os translúcidos e os que giram em MeshParts só deles."""
    spec = nt.MODELS[name]
    m = lp.Model(name, limit=spec["tris"], view=view, sharp=SHARP)
    for label in (*spec["colors"], *spec["loose"], *nt.ALPHAS.get(name, {}), *extra):
        if label not in nt.SPIN.get(name, {}) and label not in m.own:
            m.separate(label)
    for label, (point, axis) in nt.SPIN.get(name, {}).items():
        m.spin(label, point, axis)
    m.pivot()
    return m


def parabola(x0, x1, y0, sag, n):
    """Pontos do cabo de x0 a x1 em y0 caindo `sag` no meio (a mesma parábola do varal em blocos)."""
    out = []
    for k in range(n + 1):
        t = k / n
        out.append((x0 + (x1 - x0) * t, y0 - sag * 4 * t * (1 - t), 0.0))
    return out


# ---------------------------------------------------------------------------
# hologramas
# ---------------------------------------------------------------------------

def bolt_outline(s=1.0):
    """O raio (de cima para baixo, em zigue-zague), centrado na origem, no plano XY."""
    pts = [(-0.6, 3.3), (1.9, 3.3), (0.6, 0.7), (2.0, 0.7), (-1.4, -3.4), (-0.3, -0.5), (-1.8, -0.5)]
    return [(x * s, y * s) for x, y in pts]


def holograma(k):
    name = f"Holograma{k}"
    m = model(name, view=(1.0, 0.4, -1.3))
    color = lp.rgb(*nt.HOLO["colors"][k])
    r, h = nt.HOLO["base"]
    cy = nt.HOLO["center"]
    # o projetor: o tambor de metal escuro de cantos redondos, os pezinhos, o anel de neon e a lente
    m.lathe("Base", DARK, [(0, 0.0), (r - 0.15, 0.0), (r, 0.12), (r, h - 0.2), (r - 0.25, h), (0.95, h), (0.8, h + 0.12), (0, h + 0.12)],
            segments=16)
    for a in range(4):
        ang = math.radians(45 + 90 * a)
        rbox(m, "Base", DARK2, (0.7, 0.3, 0.7), (math.cos(ang) * (r - 0.25), 0.15, math.sin(ang) * (r - 0.25)), (0, -math.degrees(ang), 0),
             bevel=0.1)
    m.torus("Base", color, r - 0.35, 0.1, pos=(0, h + 0.02, 0), segments=16, tube_segments=4, material="Neon")
    m.cylinder("Base", WHITE, 0.2, 0.55, pos=(0, h + 0.2, 0), segments=10, material="Neon")
    # o feixe: cone translúcido da lente até embaixo do desenho
    m.lathe("Feixe", color, [(0, h + 0.3), (0.5, h + 0.3), (2.3, cy - 2.7), (0, cy - 2.7)], segments=12, material="Neon")
    # o desenho
    if k == 1:  # o diamante lapidado
        m.lathe("Holo", color, [(0, cy - 2.9), (2.7, cy + 0.5), (2.6, cy + 0.85), (1.6, cy + 2.0), (0, cy + 2.0)], segments=8,
                material="Neon")
    elif k == 2:  # o raio
        m.slab("Holo", color, bolt_outline(1.0), 1.0, pos=(0, cy, 0), plane="XY", bevel=0.22, segments=1, material="Neon")
    else:  # a estrela gordinha
        m.slab("Holo", color, star_outline(3.1, 1.45), 1.1, pos=(0, cy, 0), plane="XY", bevel=0.3, segments=1, material="Neon")
    # o anel inclinado em volta e as 4 faíscas nele
    m.torus("Holo", color, 3.3, 0.12, pos=(0, cy, 0), rot=(18, 0, 0), segments=24, tube_segments=4, material="Neon")
    for a in range(4):
        ang = math.radians(90 * a + 20)
        p = Matrix.Rotation(math.radians(18), 3, "X") @ Vector((3.3 * math.cos(ang), 0, 3.3 * math.sin(ang)))
        m.sphere("Holo", color, 0.28, pos=(p.x, cy + p.y, p.z), segments=6, rings=4, material="Neon")
    return m


# ---------------------------------------------------------------------------
# barraquinha de lanche
# ---------------------------------------------------------------------------

def burger(m, x, y, z, s=1.0, label="Comida", seg=8):
    """Hambúrguer de desenho (pão, alface, carne e o pão de cima) com o pé em y."""
    m.cylinder(label, BUN, 0.16 * s, 0.42 * s, pos=(x, y + 0.08 * s, z), segments=seg)
    m.cylinder(label, LETTUCE, 0.06 * s, 0.47 * s, pos=(x, y + 0.19 * s, z), segments=seg)
    m.cylinder(label, MEAT, 0.14 * s, 0.44 * s, pos=(x, y + 0.29 * s, z), segments=seg)
    m.lathe(label, BUN, [(0, y + 0.36 * s), (0.43 * s, y + 0.36 * s), (0.36 * s, y + 0.55 * s), (0, y + 0.64 * s)],
            pos=(x, 0, z), segments=seg)


def barraca():
    m = model("BarracaLanche", view=(0.85, 0.5, -1.3), extra=("ToldoBranco",))
    bw, bh, bd, bz = nt.STALL["body"]
    stripe = lp.rgb(255, 111, 181)  # a cor de referência (a âncora repinta Toldo e Neon com a cor de neon da barraca)
    # o carrinho: o corpo creme de cantos redondos, a faixa colorida embaixo do balcão e o emblema do hambúrguer na frente
    z0, z1 = bz - bd / 2 + 0.25, bz + bd / 2 - 0.2  # -1.95 a 1.7
    body = lp.rounded_outline([(z0, 0.55), (z1, 0.55), (z1, 3.0), (z0, 3.0)], 0.35, steps=2)
    m.slab("Carrinho", CREAM, body, 6.8, plane="ZY", bevel=0.2, segments=1)
    rbox(m, "Toldo", stripe, (6.9, 0.45, z1 - z0 + 0.1), (0, 2.55, (z0 + z1) / 2), bevel=0.15)
    m.cylinder("Carrinho", WHITE, 0.16, 0.85, pos=(0, 1.62, z0 - 0.04), axis="Z", segments=12)
    icon = z0 - 0.17  # o desenho do hambúrguer na placa redonda (achatado, de frente)
    m.prism("Carrinho", BUN, [(a * 1.15, 1.78 + b * 1.4) for a, b in half_disc(0.5, steps=5)][::-1], 0.12, pos=(0, 0, icon), plane="XY")
    for y0, y1, c, w in ((1.66, 1.78, LETTUCE, 0.6), (1.44, 1.64, MEAT, 0.56), (1.24, 1.42, BUN, 0.55)):
        bar = lp.rounded_outline([(-w, y0), (w, y0), (w, y1), (-w, y1)], (y1 - y0) / 2 - 0.01, steps=2)
        m.prism("Carrinho", c, bar, 0.12, pos=(0, 0, icon), plane="XY")
    # as rodas e o pé de trás
    for s in (-1, 1):
        m.cylinder("Roda", TIRE, 0.28, 1.0, pos=(s * 3.47, 1.0, 0.1), axis="X", segments=12, bevel=0.07)
        m.cylinder("Roda", YELLOW, 0.32, 0.42, pos=(s * 3.47, 1.0, 0.1), axis="X", segments=8)
        m.cylinder("Carrinho", DARK2, 0.55, 0.14, pos=(s * 2.6, 0.28, 1.35), segments=6)
    # o balcão de madeira (passa um pouco na frente) com a chapa e os lanches
    rbox(m, "Balcao", WOOD, (7.1, 0.25, bd), (0, 3.12, bz), bevel=0.08)
    rbox(m, "Comida", DARK2, (2.0, 0.12, 1.2), (1.6, 3.31, 0.6), bevel=0.04)
    burger(m, 1.5, 3.37, 0.6)
    for x, c in ((-2.8, RED), (-2.4, YELLOW)):
        m.lathe("Comida", c, [(0, 3.25), (0.16, 3.25), (0.17, 3.7), (0.08, 3.85), (0.03, 4.0), (0, 4.0)], pos=(x, 0, -1.4), segments=8)
    for k in range(3):
        m.lathe("Comida", WHITE, [(0, 3.25), (0.13, 3.25), (0.18, 3.6), (0, 3.6)], pos=(-1.0 + 0.45 * k, 0, -1.5), segments=8)
    m.add("Comida", BUN, lp.shape_sweep, None, points=[(-0.9, 3.42, 0.5), (0.2, 3.42, 0.5)], radius=0.16, segments=8)  # cachorro-quente
    tube(m, "Comida", RED, [(-0.85, 3.52, 0.5), (0.15, 3.52, 0.5)], 0.11)
    # os 4 postes do balcão até o toldo
    rw, ry, rt, rd = nt.STALL["roof"]
    low = ry - rt / 2
    for u, w in nt.STALL["posts"]:
        m.cylinder("Poste", METAL, low - 3.25 + 0.1, 0.1, pos=(u, (3.25 + low) / 2, w), segments=6)
    # o toldo de gomos listrados (arqueado de frente para trás) e a franja de meias-luas na frente
    za, zb = bz - 0.1 - rd / 2, bz - 0.1 + rd / 2  # -2.5 a 2.0
    n = 8
    arch = []
    for k in range(7):
        t = k / 6
        z = za + (zb - za) * t
        arch.append((z, low + 0.05 + 0.95 * math.sin(math.pi * (0.15 + 0.7 * t))))
    shell = arch + [(z, y - 0.2) for z, y in reversed(arch)]
    for i in range(n):
        x = -rw / 2 + rw / n * (i + 0.5)
        m.prism("Toldo" if i % 2 == 0 else "ToldoBranco", stripe if i % 2 == 0 else WHITE, shell, rw / n + 0.01, pos=(x, 0, 0), plane="ZY")
        disc = [(x + a, low + 0.2 + b) for a, b in half_disc(rw / n / 2, steps=4)]
        m.prism("ToldoBranco" if i % 2 == 0 else "Toldo", WHITE if i % 2 == 0 else stripe, disc, 0.12, pos=(0, 0, za + 0.05), plane="XY")
    # as lanternas de papel penduradas na frente do toldo
    for u, y, w in nt.STALL["lanterns"]:
        m.cylinder("Lanterna", DARK, 0.5, 0.025, pos=(u, y + 0.75, w), segments=4)
        m.sphere("Lanterna", lp.rgb(255, 96, 64), 0.42, pos=(u, y, w), scale=(1, 1.2, 1), segments=8, rings=5, material="Neon")
        for dy in (-0.5, 0.5):
            m.cylinder("Lanterna", DARK, 0.1, 0.22, pos=(u, y + dy, w), segments=6)
    # o letreiro: a placa (a face da frente 0,1 atrás do texto do jogo), as 2 pernas e o tubo de neon em volta
    sw, sh, st_, sy, sz = nt.STALL["sign"]
    face = sz - st_ / 2 + 0.1  # -1.65
    rbox(m, "Letreiro", BOARD, (sw, sh, 0.25), (0, sy, face + 0.125), bevel=0.04)
    for x in (-1.8, 1.8):
        m.cylinder("Letreiro", DARK2, 0.7, 0.09, pos=(x, sy - sh / 2 - 0.3, face + 0.15), segments=6)
    rect_loop(m, "Neon", stripe, sw / 2 + 0.16, sh / 2 + 0.16, 0.3, 0.11, 0.13, center=(0, sy, face + 0.1), material="Neon")
    return m


# ---------------------------------------------------------------------------
# letreiro de bandeira
# ---------------------------------------------------------------------------

def letreiro():
    m = model("LetreiroNeon", view=(0.25, 0.25, -1.0))
    bl, bh, bt = nt.LETREIRO["board"]
    neon = lp.rgb(46, 230, 214)  # a cor de referência (a âncora repinta com a do letreiro)
    # a placa: as duas faces 0,1 atrás das faces da placa em blocos (em z = +-0,25)
    rbox(m, "Placa", BOARD, (bl, bh, bt - 0.2), (0, 0, 0), bevel=0.03)
    # a moldura de metal escuro em volta (fora da área do texto): 4 barras gordinhas de cantos redondos
    for side in (-1, 1):
        rbox(m, "Moldura", DARK2, (bl + 0.72, 0.36, 0.44), (0, side * (bh / 2 + 0.18), 0), bevel=0.12)
        rbox(m, "Moldura", DARK2, (0.36, bh + 0.02, 0.44), (side * (bl / 2 + 0.18), 0, 0), bevel=0.12)
    # o tubo de neon gordo em volta, dos dois lados
    rect_loop(m, "Neon", neon, bl / 2 + 0.2, bh / 2 + 0.2, 0.45, 0.12, 0.3, material="Neon")
    # as lâmpadas dos cantos
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.sphere("Lampada", WARM, 0.2, pos=(sx * (bl / 2 + 0.2), sy * (bh / 2 + 0.2), 0), segments=6, rings=4, material="Neon")
    # o suporte na parede (-X): a chapa e os 2 braços
    rbox(m, "Suporte", DARK, (0.1, bh + 0.4, 0.5), (-bl / 2 - 0.42, 0, 0), bevel=0.03)
    for y in (-0.8, 0.8):
        m.cylinder("Suporte", METAL, 0.1, 0.09, pos=(-bl / 2 - 0.37, y, 0), axis="X", segments=6)
    return m


# ---------------------------------------------------------------------------
# varal de luzes
# ---------------------------------------------------------------------------

def varal():
    m = model("VaralLuz", view=(0.25, 0.35, -1.0))
    L, sag, n = nt.VARAL["length"], nt.VARAL["sag"], nt.VARAL["bulbs"]
    cable = lp.rgb(34, 34, 44)
    tube(m, "Cabo", cable, parabola(-L / 2, L / 2, 0.0, sag, 12), 0.07, segments=6)
    for x in (-L / 2, L / 2):  # as presilhas das pontas
        m.sphere("Cabo", DARK2, 0.12, pos=(x, 0, 0), segments=6, rings=4)
    colors = (lp.rgb(163, 91, 255), lp.rgb(46, 230, 214), lp.rgb(255, 111, 181), lp.rgb(255, 200, 61))
    for j in range(n):
        t = (j + 0.5) / n
        x = -L / 2 + L * t
        y = -sag * 4 * t * (1 - t)
        m.cylinder("Bocal", DARK2, 0.26, 0.12, pos=(x, y - 0.17, 0), segments=8)
        m.cylinder("Bocal", METAL, 0.06, 0.15, pos=(x, y - 0.3, 0), segments=8)
        # o miolo de neon na cor da lâmpada e o vidro em volta (a gota de cabeça para baixo)
        m.lathe(f"Lampada{j + 1}", colors[j], [(0, y - 0.86), (0.13, y - 0.8), (0.2, y - 0.62), (0.13, y - 0.42), (0, y - 0.38)],
                pos=(x, 0, 0), segments=8, material="Neon")
        m.lathe("Vidro", GLASS, [(0, y - 0.95), (0.18, y - 0.89), (0.29, y - 0.66), (0.22, y - 0.42), (0.12, y - 0.33), (0, y - 0.33)],
                pos=(x, 0, 0), segments=8, material="Glass")
    return m


# ---------------------------------------------------------------------------
# carro voador
# ---------------------------------------------------------------------------

def carro_voador():
    m = model("CarroVoador", view=(1.0, 0.55, -1.2), extra=("Vidro",))
    body = lp.rgb(255, 111, 181)  # a cor de referência (a rota repinta)
    w, h, length = nt.FLYER
    # a carroceria gordinha de perfil (a frente baixa e redonda em -Z, a traseira mais alta)
    side = lp.rounded_outline([(-4.15, 0.55), (4.0, 0.55), (4.0, 1.8), (1.6, 1.9), (-2.6, 1.6), (-4.15, 1.05)],
                              [0.45, 0.45, 0.45, 0.7, 0.9, 0.45], steps=3)
    m.slab("Body", body, side, 3.6, plane="ZY", bevel=0.35, segments=2)
    # as asinhas dos lados com o neon e os pés de flutuar
    for s in (-1, 1):
        wing = lp.rounded_outline([(-1.6, 0.85), (2.6, 0.85), (2.9, 1.2), (-1.2, 1.25)], 0.2, steps=1)
        m.slab("Asa", DARK2, wing, 0.5, pos=(s * 1.95, 0, 0), plane="ZY", bevel=0.12, segments=1)
        tube(m, "Neon", CYAN, [(s * 2.2, 0.95, -1.4), (s * 2.2, 0.95, 2.4)], 0.07, material="Neon")
        for z in (-2.6, 2.4):
            m.lathe("Pe", DARK, [(0, 0.0), (0.55, 0.0), (0.5, 0.35), (0.35, 0.6), (0, 0.6)], pos=(s * 1.3, 0, z), segments=10)
            m.cylinder("Neon", CYAN, 0.06, 0.38, pos=(s * 1.3, 0.0, z), segments=10, material="Neon")
    # a cúpula de vidro, o capô e o spoiler
    m.sphere("Vidro", GLASS, 1.0, pos=(0, 1.65, -0.4), scale=(1.35, 0.85, 1.9), segments=12, rings=6, material="Glass")
    rbox(m, "Asa", DARK2, (3.6, 0.22, 0.7), (0, 2.25, 3.55), bevel=0.08)
    for s in (-1, 1):
        rbox(m, "Asa", DARK2, (0.18, 0.55, 0.5), (s * 1.3, 1.95, 3.55), bevel=0.05)
    # os jatos de trás com o fogo de neon e os faróis
    for s in (-1, 1):
        m.cylinder("Jato", METAL, 0.6, 0.42, pos=(s * 1.0, 1.05, 3.95), axis="Z", segments=10, bevel=0.06)
        m.cylinder("Jato", ORANGE, 0.12, 0.3, pos=(s * 1.0, 1.05, 4.27), axis="Z", segments=10, material="Neon")
        m.sphere("Farol", WARM, 0.26, pos=(s * 1.1, 0.95, -4.05), scale=(1.3, 0.8, 0.6), segments=8, rings=4, material="Neon")
    rect_loop(m, "Neon", CYAN, 1.45, 3.4, 1.0, 0.08, 0.08, center=(0, 0.6, 0.0), normal="y", steps=2, material="Neon")
    return m


# ---------------------------------------------------------------------------
# outdoor
# ---------------------------------------------------------------------------

def outdoor():
    m = model("Outdoor", view=(0.6, 0.35, -1.2))
    pw, ph, pt, py = nt.OUTDOOR["panel"]
    sw, sh, sd, sz = nt.OUTDOOR["post"]
    tela = lp.rgb(163, 91, 255)  # a cor de referência (a âncora repinta Tela e Neon)
    glow = lp.rgb(46, 230, 214)
    # o poste: a sapata, o tubo e o colar embaixo da estrutura
    m.lathe("Poste", DARK2, [(0, 0.0), (0.95, 0.0), (0.9, 0.25), (0.55, 0.45), (0, 0.45)], pos=(0, 0, sz), segments=12)
    m.cylinder("Poste", DARK2, sh + 0.2, 0.46, pos=(0, (sh + 0.2) / 2, sz), segments=12)
    m.cylinder("Poste", METAL, 0.4, 0.56, pos=(0, 3.0, sz), segments=12)
    m.cylinder("Poste", METAL, 0.4, 0.56, pos=(0, sh - 0.4, sz), segments=12)
    # a estrutura atrás da tela: 2 vigas e as mãos-francesas do poste
    for y in (py - 1.8, py + 1.8):
        rbox(m, "Estrutura", DARK, (pw - 1.0, 0.35, 0.35), (0, y, 0.62), bevel=0.08)
    for s in (-1, 1):
        tube(m, "Estrutura", DARK, [(0, sh - 1.4, sz), (s * 4.5, py - 1.8, 0.62)], 0.12)
    # a tela (a face da frente em z = -0,1, 0,1 atrás do texto do jogo) e a moldura de metal em volta
    rbox(m, "Tela", tela, (pw, ph, 0.42), (0, py, 0.11), bevel=0.04)
    for s in (-1, 1):
        rbox(m, "Moldura", DARK2, (pw + 1.0, 0.5, 0.62), (0, py + s * (ph / 2 + 0.25), 0.12), bevel=0.18)
        rbox(m, "Moldura", DARK2, (0.5, ph + 0.02, 0.62), (s * (pw / 2 + 0.25), py, 0.12), bevel=0.18)
    # o tubo de neon em volta da moldura (embaixo, na altura do neon em blocos)
    rect_loop(m, "Neon", glow, pw / 2 + 0.6, ph / 2 + 0.62, 0.55, 0.14, 0.16, center=(0, py, -0.22), material="Neon")
    # as 3 luminárias: o braço curvo saindo de cima da moldura e a cabeça virada para a tela, com a lente de neon
    for u in nt.OUTDOOR["lamps"]:
        top = py + ph / 2 + 0.5
        tube(m, "Luz", DARK, [(u, top - 0.05, 0.3), (u, top + 0.6, 0.1), (u, top + 0.95, -0.5), (u, top + 0.95, -1.15)], 0.08)
        m.lathe("Luz", DARK2, [(0, 0.0), (0.42, 0.0), (0.38, 0.35), (0.2, 0.55), (0, 0.58)], pos=(u, top + 0.75, -1.35),
                rot=(150, 0, 0), segments=10)
        m.cylinder("Luz", WARM, 0.08, 0.34, pos=(u, top + 0.82, -1.38), rot=(60, 0, 0), segments=10, material="Neon")
    return m


# ---------------------------------------------------------------------------
# holofote
# ---------------------------------------------------------------------------

def holofote():
    m = model("Holofote", view=(1.0, 0.45, -1.2))
    r, h = nt.SPOT["base"]
    py = nt.SPOT["pivot"]
    length, radius = nt.SPOT["barrel"]
    up = math.radians(nt.SPOT["tilt"])
    # a base redonda com a faixa de neon
    m.lathe("Base", DARK, [(0, 0.0), (r - 0.1, 0.0), (r, 0.1), (r, h - 0.15), (r - 0.2, h), (0, h)], segments=16)
    m.torus("Base", CYAN, r - 0.02, 0.07, pos=(0, h * 0.5, 0), segments=16, tube_segments=4, material="Neon")
    # a cabeça (gira em volta do Y): o prato, o garfo, o eixo, o canhão inclinado para -Z com a lente e as aletas
    m.cylinder("Cabeca", DARK2, 0.22, r - 0.35, pos=(0, h + 0.11, 0), segments=14, bevel=0.06)
    for s in (-1, 1):
        rbox(m, "Cabeca", YELLOW, (0.28, py + 0.25 - h, 0.6), (s * (radius + 0.22), (h + py + 0.25) / 2, 0), bevel=0.1)
    m.cylinder("Cabeca", METAL, 2 * radius + 0.75, 0.16, pos=(0, py, 0), axis="X", segments=8)
    rot = (nt.SPOT["tilt"] - 90, 0, 0)  # o eixo Y do cilindro girado em X: a boca para cima e para -Z
    m.cylinder("Cabeca", METAL, length, radius, pos=(0, py, 0), rot=rot, segments=14, bevel=0.08)
    d = Vector((0, math.sin(up), -math.cos(up)))
    for k in (-1, 1):  # a lente (a boca) e a tampa de trás, iguais em volta do eixo
        p = Vector((0, py, 0)) + d * k * (length / 2 + 0.06)
        if k > 0:
            m.cylinder("Cabeca", WARM, 0.12, radius - 0.12, pos=tuple(p), rot=rot, segments=14, material="Neon")
        else:
            m.cylinder("Cabeca", DARK2, 0.12, radius - 0.12, pos=tuple(p), rot=rot, segments=14)
    for k in (-0.55, -0.2):
        p = Vector((0, py, 0)) + d * k
        m.torus("Cabeca", DARK2, radius + 0.03, 0.06, pos=tuple(p), rot=rot, segments=14, tube_segments=4)
    p = Vector((0, py, 0)) + d * (length / 2 - 0.1)
    m.torus("Cabeca", DARK2, radius + 0.02, 0.07, pos=tuple(p), rot=rot, segments=14, tube_segments=4)
    p = Vector((0, py, 0)) - d * (length / 2 - 0.1)
    m.torus("Cabeca", DARK2, radius + 0.02, 0.07, pos=tuple(p), rot=rot, segments=14, tube_segments=4)
    return m


def build():
    return [holograma(1), holograma(2), holograma(3), barraca(), letreiro(), varal(), carro_voador(), outdoor(), holofote()]


if __name__ == "__main__":
    lp.run(build)
