"""Marcos das zonas (fase 3, Task 13), no lugar dos marcos em blocos do props.py: cada um no frame da âncora do marco de
hoje (chão em y = 0, centro em x = z = 0, frente para -Z), com as medidas de avenida/builder/landmarks.py (as Hitboxes da
base e as peças que se mexem). Desenho animado: formas redondas, cantos chanfrados e cores fortes.
  TorreRelogio: torre de tijolo do Bairro com pedestal de pedra, cantoneiras creme, porta de arco com lampiões, janelas
    de arco e olhos-de-boi, casa do relógio com um mostrador em CADA face (aro dourado, marcas das horas) e telhado de
    sino vermelho com pináculo dourado. Os ponteiros de cada face são peças que se mexem (Ponteiro e PonteiroMin na
    frente, Ponteiro2..4 / PonteiroMin2..4 nas outras), desenhados apontando para as 12
  RodaGigante: roda-gigante da Praia: plataforma com faixa, quatro cavaletes brancos em sapatas, eixo, e a Roda (a peça
    que gira): dois aros de neon rosa, raios, cubo dourado e 12 cápsulas redondas coloridas por fora do aro (bola com
    cinta e janela redonda dos dois lados: girando, a cápsula parece sempre igual)
  Moinho: cata-vento de fazenda do Deserto: torre de treliça em 4 pernas, plataforma de madeira, cabeça vermelha, leme
    com estrela, a bomba d'água embaixo e as Pas (a peça que gira): roda de 16 pás vermelhas e brancas em dois aros
  TorreNeon: torre de TV da Cidade Neon: pódio escuro com neon e portas acesas, haste que afina com faixas de neon, três
    anéis de neon, o disco do mirante com a faixa de janelas acesa, cúpula roxa e antena com a luz vermelha
  Obelisco: obelisco de mármore do Bairro Nobre num chafariz redondo: bacia de borda redonda, água (Agua, Alpha_ na
    âncora), pedestal em degrau com faixa e medalhões dourados, quatro bicas com jatos em arco (Jato) e a ponta dourada
  TotemPosto: o totem de preços do Posto: base, dois postes com luva vermelha, a placa vermelha com o painel creme onde
    o jogo escreve GASOLINA (a placa em blocos fica 0,1 na frente dele), contorno de neon amarelo, selo com a gota, o
    painel de preços com três combustíveis e os números de LED, e a Seta de neon para +X (peça só dela: com arrow_dir -1
    a âncora esconde)

Rodar: python3 avenida/art/blender/build_all.py Marcos"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix  # noqa: E402

import landmarks  # noqa: E402

TRIS = 4000
SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: bolas, aros e cápsulas redondos com poucos triângulos

# cores (as do marco em blocos, mais fortes)
BRICK = lp.rgb(198, 86, 60)
CREAM = lp.rgb(246, 234, 204)
STONE = lp.rgb(208, 200, 188)
STONE_DARK = lp.rgb(176, 168, 156)
ROOF_RED = lp.rgb(214, 58, 52)
GOLD = lp.rgb(255, 200, 61)
DIAL = lp.rgb(252, 250, 242)
HAND = lp.rgb(34, 36, 50)
GLASS = lp.rgb(58, 96, 156)
DOOR = lp.rgb(128, 78, 46)
LAMP = lp.rgb(255, 214, 150)
WHITE = lp.rgb(246, 246, 250)
CONCRETE = lp.rgb(222, 216, 204)
CONCRETE_DARK = lp.rgb(188, 182, 172)
TEAL = lp.rgb(46, 214, 200)
PINK = lp.rgb(255, 111, 181)
POD_COLORS = [lp.rgb(255, 90, 80), lp.rgb(255, 200, 61), lp.rgb(46, 214, 200), lp.rgb(255, 111, 181), lp.rgb(60, 150, 240),
              lp.rgb(255, 150, 60)]
WINDOW = lp.rgb(150, 214, 245)
STEEL = lp.rgb(168, 174, 186)
MILL_RED = lp.rgb(220, 60, 50)
WOOD = lp.rgb(176, 124, 78)
DARK = lp.rgb(54, 56, 68)
NEON_DARK = lp.rgb(40, 40, 58)
NEON_SHAFT = lp.rgb(46, 46, 66)
NEON_POD = lp.rgb(56, 56, 80)
CYAN = lp.rgb(46, 230, 214)
PURPLE = lp.rgb(163, 91, 255)
RED_LIGHT = lp.rgb(255, 60, 80)
MARBLE = lp.rgb(238, 238, 244)
MARBLE_WARM = lp.rgb(246, 243, 236)
WATER = lp.rgb(70, 185, 235)
JET = lp.rgb(176, 236, 252)
TOTEM_RED = lp.rgb(214, 58, 48)
PANEL = lp.rgb(255, 245, 220)
NAVY = lp.rgb(30, 34, 54)
LED = lp.rgb(255, 236, 140)
FUELS = [lp.rgb(232, 62, 52), lp.rgb(64, 196, 92), lp.rgb(255, 196, 40)]
METAL = dict(material="Metal")
NEON = dict(material="Neon")


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material="", M=None):
    bevel = min(bevel, 0.45 * min(size))
    place = at(pos, rot) if M is None else M @ at(pos, rot)
    m.add(label, color, lp.shape_box, place, material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, p0, p1, r, segments=6, material=""):
    m.sweep(label, color, [tuple(p0), tuple(p1)], r, segments=segments, material=material)


def face(nx, nz, d, y):
    """Frame de uma face da torre: origem no plano da face (a d do centro, na altura y), +Y para cima e -Z para fora."""
    return Matrix.Translation((nx * d, y, nz * d)) @ Matrix.Rotation(math.atan2(-nx, -nz), 4, "Y")


def arch_outline(w, h, steps=3):
    """Contorno de arco (porta, janela): retângulo w x h com o pé em y = 0 e o alto em meia-volta."""
    r = w / 2
    return lp.rounded_outline([(-r, 0.0), (r, 0.0), (r, h), (-r, h)], [0.0, 0.0, r * 0.98, r * 0.98], steps=steps)


def shape_frustum(bm, w0, w1, h, bevel=0.0):
    """Tronco de pirâmide quadrada (a haste do obelisco): base w0 x w0 em y = -h/2, topo w1 x w1 em y = h/2, quinas
    chanfradas."""
    lp.shape_box(bm, (w0, h, w0), bevel=bevel)
    for v in bm.verts:
        t = (v.co.y + h / 2) / h
        k = 1.0 + t * (w1 / w0 - 1.0)
        v.co.x *= k
        v.co.z *= k


def lathe(m, label, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), segments=16, material=""):
    m.lathe(label, color, profile, pos=pos, rot=rot, segments=segments, material=material)


# ---------------------------------------------------------------------------
# torre do relógio
# ---------------------------------------------------------------------------

def hand(m, label, F, d, length, tail, width, tip):
    """Ponteiro apontando para as 12 no frame F da face, a d na frente dela: haste, ponta de lança e rabicho."""
    hw = width / 2
    pts = [(-hw, -tail), (hw, -tail), (hw, length - tip * 1.4), (tip, length - tip * 1.1), (0.0, length),
           (-tip, length - tip * 1.1), (-hw, length - tip * 1.4)]
    m.add(label, HAND, lp.shape_prism, F @ at((0, 0, -d)), outline=pts, depth=0.08, plane="XY")
    m.add(label, HAND, lp.shape_cylinder, F @ at((0, 0, -d)), length=0.08, radius=width * 0.75, segments=8, axis="Z")


def clock_face(m, suffix, nx, nz):
    F = face(nx, nz, landmarks.CLOCK_D, landmarks.CLOCK_Y)
    m.add("Aro", GOLD, lp.shape_cylinder, F @ at((0, 0, -0.01)), "Metal", length=0.22, radius=2.6, segments=20, axis="Z")
    m.add("Mostrador", DIAL, lp.shape_cylinder, F @ at((0, 0, -0.1)), length=0.16, radius=2.22, segments=20, axis="Z")
    for k in range(12):
        big = k % 3 == 0
        a = math.radians(30 * k)
        r = 1.78 if big else 1.88
        rbox(m, "Marca", HAND, (0.24 if big else 0.12, 0.62 if big else 0.34, 0.07), (r * math.sin(a), r * math.cos(a), -0.21),
             rot=(0, 0, -30 * k), M=F)
    for label, d in landmarks.HAND_D.items():
        depth = d - landmarks.CLOCK_D
        if label == "PonteiroMin":
            hand(m, label + suffix, F, depth, 1.98, 0.42, 0.2, 0.17)
        else:
            hand(m, label + suffix, F, depth, 1.32, 0.34, 0.32, 0.26)
    m.add("Aro", GOLD, lp.shape_cylinder, F @ at((0, 0, -0.33)), "Metal", length=0.36, radius=0.17, segments=8, axis="Z")


def torre_relogio():
    m = lp.Model("TorreRelogio", limit=TRIS, view=(1.0, 0.5, -1.35), sharp=lp.SHARP_ANGLE)
    m.pivot()
    for label in landmarks.SPIN["TorreRelogio"]:
        m.spin(label, *landmarks.SPIN["TorreRelogio"][label])
    # pedestal de pedra em dois degraus
    rbox(m, "Base", STONE_DARK, (9.0, 1.0, 9.0), (0, 0.5, 0), bevel=0.15)
    rbox(m, "Pedra", STONE, (8.2, 1.0, 8.2), (0, 1.5, 0), bevel=0.15)
    # corpo de tijolo com cantoneiras, faixa e cornija creme
    rbox(m, "Tijolo", BRICK, (7.0, 22.0, 7.0), (0, 13.0, 0), bevel=0.2)
    for kx in (-1, 1):
        for kz in (-1, 1):
            rbox(m, "Creme", CREAM, (1.1, 22.0, 1.1), (kx * 3.2, 13.0, kz * 3.2), bevel=0.15)
    rbox(m, "Creme", CREAM, (7.7, 0.7, 7.7), (0, 13.5, 0), bevel=0.15)
    rbox(m, "Creme", CREAM, (8.4, 0.8, 8.4), (0, 24.4, 0), bevel=0.2)
    rbox(m, "Creme", CREAM, (7.4, 0.4, 7.4), (0, 2.2, 0), bevel=0.12)
    for suffix, (nx, nz) in landmarks.CLOCK_FACES:
        W = face(nx, nz, 3.5, 0.0)
        if suffix == "":  # a porta de arco na frente, com dois lampiões
            m.add("Creme", CREAM, lp.shape_prism, W @ at((0, 2.2, -0.08)), outline=arch_outline(3.0, 4.3), depth=0.2, plane="XY")
            m.add("Porta", DOOR, lp.shape_prism, W @ at((0, 2.4, -0.16)), outline=arch_outline(2.3, 3.8), depth=0.16, plane="XY")
            m.add("Aro", GOLD, lp.shape_cylinder, W @ at((0.62, 4.1, -0.28)), "Metal", length=0.16, radius=0.12, segments=8, axis="Z")
            for k in (-1, 1):
                rbox(m, "Lampiao", DARK, (0.5, 0.16, 0.5), (k * 2.1, 5.62, -0.24), bevel=0.05, M=W)
                rbox(m, "Luz", LAMP, (0.4, 0.62, 0.4), (k * 2.1, 5.22, -0.24), bevel=0.06, M=W, material="Neon")
                rbox(m, "Lampiao", DARK, (0.24, 0.24, 0.3), (k * 2.1, 5.3, -0.1), M=W)
        # olho-de-boi no meio e janela de arco no alto
        m.add("Creme", CREAM, lp.shape_cylinder, W @ at((0, 9.2, -0.06)), length=0.2, radius=0.95, segments=12, axis="Z")
        m.add("Janela", GLASS, lp.shape_cylinder, W @ at((0, 9.2, -0.14)), length=0.12, radius=0.66, segments=12, axis="Z")
        m.add("Creme", CREAM, lp.shape_prism, W @ at((0, 15.6, -0.06)), outline=arch_outline(2.1, 4.7), depth=0.2, plane="XY")
        m.add("Janela", GLASS, lp.shape_prism, W @ at((0, 15.9, -0.14)), outline=arch_outline(1.5, 4.2), depth=0.12, plane="XY")
        rbox(m, "Creme", CREAM, (2.5, 0.24, 0.5), (0, 15.55, -0.2), bevel=0.06, M=W)
    # casa do relógio: creme com quinas de tijolo, um mostrador em cada face
    rbox(m, "Creme", CREAM, (2 * landmarks.CLOCK_D, 6.0, 2 * landmarks.CLOCK_D), (0, landmarks.CLOCK_Y, 0), bevel=0.22)
    for kx in (-1, 1):
        for kz in (-1, 1):
            rbox(m, "Tijolo", BRICK, (0.8, 6.0, 0.8), (kx * 3.42, landmarks.CLOCK_Y, kz * 3.42), bevel=0.12)
    rbox(m, "Creme", CREAM, (8.0, 0.6, 8.0), (0, 31.1, 0), bevel=0.18)
    for suffix, (nx, nz) in landmarks.CLOCK_FACES:
        clock_face(m, suffix, nx, nz)
    # telhado de sino (quatro águas que se curvam), bola e ponta dourada
    c = math.sqrt(2)
    prof = [(4.35 * c, 31.4), (4.35 * c, 31.75), (3.5 * c, 32.45), (2.65 * c, 33.5), (1.85 * c, 34.75), (1.15 * c, 36.05),
            (0.55 * c, 37.15), (0.0, 37.75)]
    lathe(m, "Telhado", ROOF_RED, prof, rot=(0, 45, 0), segments=4)
    m.sphere("Aro", GOLD, 0.45, pos=(0, 38.1, 0), segments=10, rings=6, material="Metal")
    m.cylinder("Aro", GOLD, 1.5, 0.14, pos=(0, 39.25, 0), radius2=0.02, segments=6, material="Metal")
    return m


# ---------------------------------------------------------------------------
# roda-gigante
# ---------------------------------------------------------------------------

def roda_gigante():
    w = landmarks.WHEEL
    m = lp.Model("RodaGigante", limit=TRIS, view=(0.55, 0.35, -1.4), sharp=SHARP)
    m.pivot()
    m.spin("Roda", *landmarks.SPIN["RodaGigante"]["Roda"])
    dw, dh, dd = w["deck"]
    hub, R = w["hub"], w["r"]
    rbox(m, "Base", CONCRETE, (dw, dh, dd), (0, dh / 2, 0), bevel=0.3)
    rbox(m, "Faixa", TEAL, (dw + 0.12, 0.34, dd + 0.12), (0, dh - 0.32, 0), bevel=0.1)
    fx, fz = w["foot"]
    sx, sy, sz = w["foot_size"]
    lz = w["leg_top_z"]
    for kx in (-1, 1):
        for kz in (-1, 1):
            rbox(m, "Sapata", CONCRETE_DARK, (sx, sy, sz), (kx * fx, dh + sy / 2, kz * fz), bevel=0.15)
            tube(m, "Estrutura", WHITE, (kx * fx, dh + sy - 0.2, kz * fz), (0, hub, kz * lz), w["leg"], segments=8)
    for kz in (-1, 1):  # a travessa de cada cavalete
        y = 10.0
        t = (y - dh - sy) / (hub - dh - sy)
        xl, zl = fx * (1 - t), fz + (lz - fz) * t
        tube(m, "Estrutura", WHITE, (-xl, y, kz * zl), (xl, y, kz * zl), 0.26, segments=6)
    m.cylinder("Eixo", STEEL, 4.0, 0.5, pos=(0, hub, 0), axis="Z", segments=12, material="Metal")
    # a Roda: aros, cubo, raios, travessas e as cápsulas por fora do aro
    for kz in (-1, 1):
        m.torus("Roda", PINK, R, 0.42, pos=(0, hub, kz * 0.9), rot=(90, 0, 0), segments=28, tube_segments=5, material="Neon")
    m.cylinder("Roda", GOLD, 2.2, 1.3, pos=(0, hub, 0), axis="Z", segments=14, material="Metal")
    n = w["pods"]
    for k in range(n):
        a = 2 * math.pi * k / n
        ca, sa = math.cos(a), math.sin(a)
        for kz in (-1, 1):
            tube(m, "Roda", WHITE, (1.15 * ca, hub + 1.15 * sa, kz * 0.85), (R * ca, hub + R * sa, kz * 0.9), 0.19, segments=4)
        tube(m, "Roda", WHITE, (R * ca, hub + R * sa, -0.95), (R * ca, hub + R * sa, 0.95), 0.2, segments=4)
        pr = w["pod_r"]
        tube(m, "Roda", WHITE, (R * ca, hub + R * sa, 0), ((pr - 0.9) * ca, hub + (pr - 0.9) * sa, 0), 0.3, segments=4)
        c = (pr * ca, hub + pr * sa, 0.0)
        m.sphere("Roda", POD_COLORS[k % len(POD_COLORS)], w["pod"], pos=c, segments=8, rings=6)
        m.cylinder("Roda", WHITE, 0.36, w["pod"] + 0.27, pos=c, axis="Z", segments=10)
        m.cylinder("Roda", WINDOW, 2 * w["pod"] + 0.06, 0.8, pos=c, axis="Z", segments=8)
    return m


# ---------------------------------------------------------------------------
# moinho
# ---------------------------------------------------------------------------

def moinho():
    p = landmarks.MILL
    m = lp.Model("Moinho", limit=TRIS, view=(0.9, 0.45, -1.4), sharp=SHARP)
    m.pivot()
    m.spin("Pas", *landmarks.SPIN["Moinho"]["Pas"])
    f, pw, ph, top, th = p["foot"], p["pad"][0], p["pad"][1], p["top"], p["top_half"]

    def leg_at(y):
        return f + (th - f) * (y - ph) / (top - ph)

    for kx in (-1, 1):
        for kz in (-1, 1):
            rbox(m, "Base", CONCRETE, (pw, ph, pw), (kx * f, ph / 2, kz * f), bevel=0.1)
            tube(m, "Torre", STEEL, (kx * f, ph - 0.1, kz * f), (kx * th, top, kz * th), p["leg"], segments=6, **METAL)
    levels = [6.8, 13.2, top - 0.3]  # o lance de baixo fica aberto (as pernas e a bomba): dá para passar
    for y in levels[:-1]:  # anéis da treliça
        h = leg_at(y)
        for a, b in (((-h, -h), (h, -h)), ((h, -h), (h, h)), ((h, h), (-h, h)), ((-h, h), (-h, -h))):
            tube(m, "Torre", STEEL, (a[0], y, a[1]), (b[0], y, b[1]), 0.1, segments=4, **METAL)
    for y0, y1 in zip(levels, levels[1:]):  # os X de cada lado de cada lance
        h0, h1 = leg_at(y0), leg_at(y1)
        for sx, sz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            for k in (-1, 1):
                if sx:
                    p0, p1 = (sx * h0, y0, k * h0), (sx * h1, y1, -k * h1)
                else:
                    p0, p1 = (k * h0, y0, sz * h0), (-k * h1, y1, sz * h1)
                tube(m, "Torre", STEEL, p0, p1, 0.08, segments=4, **METAL)
    rbox(m, "Deck", WOOD, (3.0, 0.3, 3.0), (0, top + 0.15, 0), bevel=0.08)
    m.cylinder("Cabeca", DARK, 1.2, 0.45, pos=(0, top + 0.9, 0), segments=10, material="Metal")
    rx, ry, rz = p["rotor"]
    rbox(m, "Cabeca", MILL_RED, (1.25, 1.35, 2.7), (0, ry, -0.35), bevel=0.35, segments=2)
    tube(m, "Torre", STEEL, (0, ry + 0.1, 0.8), (0, ry + 0.3, 4.0), 0.12, segments=6, **METAL)
    tail = lp.rounded_outline([(2.7, 21.35), (5.4, 21.0), (5.4, 24.2), (2.7, 23.6)], [0.15, 0.5, 0.5, 0.15], steps=2)
    m.slab("Leme", WHITE, tail, 0.1, pos=(0, 0, 0), plane="ZY", bevel=0.03, segments=1)
    star = []
    for k in range(10):
        a = math.pi / 2 + math.pi * k / 5
        r = 0.9 if k % 2 == 0 else 0.38
        star.append((4.15 + r * math.cos(a), 22.65 + r * math.sin(a)))
    m.prism("Estrela", MILL_RED, star, 0.16, plane="ZY")
    tube(m, "Torre", STEEL, (0, top - 0.2, 0), (0, 1.3, 0), 0.07, segments=4, **METAL)  # a vara da bomba
    m.cylinder("Bomba", MILL_RED, 1.3, 0.42, pos=(0, 0.65, 0), segments=10)
    m.cylinder("Cabeca", DARK, 0.22, 0.5, pos=(0, 1.38, 0), segments=10, material="Metal")
    tube(m, "Cabeca", DARK, (0, 1.0, 0), (0, 1.0, -0.8), 0.1, segments=6, material="Metal")
    # as Pas: 16 pás torcidas em dois aros, o cubo e o nariz
    for k in range(16):  # cada pá sai do cubo para fora (+Y local), torcida 28 graus no próprio eixo
        a = 360.0 * k / 16
        vane = [(-0.22, 1.35), (0.22, 1.35), (0.6, 4.4), (-0.6, 4.4)]
        m.add("Pas", MILL_RED if k % 2 == 0 else WHITE, lp.shape_prism, at((rx, ry, rz), (0, 28, a)), outline=vane, depth=0.06,
              plane="XY")
    for r, tb in ((4.05, 0.1), (2.1, 0.08)):
        m.torus("Pas", DARK, r, tb, pos=(rx, ry, rz + 0.06), rot=(90, 0, 0), segments=24 if r > 3 else 14, tube_segments=4,
                material="Metal")
    for k in range(4):
        a = math.radians(45 + 90 * k)
        tube(m, "Pas", DARK, (rx + 0.5 * math.cos(a), ry + 0.5 * math.sin(a), rz + 0.06),
             (rx + 4.0 * math.cos(a), ry + 4.0 * math.sin(a), rz + 0.06), 0.06, segments=4, material="Metal")
    m.cylinder("Pas", MILL_RED, 0.5, 0.62, pos=(rx, ry, rz - 0.05), axis="Z", segments=12)
    m.cylinder("Pas", MILL_RED, 0.75, 0.08, pos=(rx, ry, rz - 0.65), axis="Z", radius2=0.45, segments=12)  # o nariz para -Z
    return m


# ---------------------------------------------------------------------------
# torre neon
# ---------------------------------------------------------------------------

def torre_neon():
    s = landmarks.SPIRE
    m = lp.Model("TorreNeon", limit=TRIS, view=(1.0, 0.35, -1.3), sharp=SHARP)
    m.pivot()
    pw, ph = s["podium"]
    rbox(m, "Base", NEON_DARK, (pw, ph, pw), (0, ph / 2, 0), bevel=0.5, segments=2)
    for y, color in ((ph - 0.42, CYAN), (0.5, PURPLE)):
        ring = lp.rounded_outline([(-pw / 2 - 0.02, -pw / 2 - 0.02), (pw / 2 + 0.02, -pw / 2 - 0.02), (pw / 2 + 0.02, pw / 2 + 0.02),
                                   (-pw / 2 - 0.02, pw / 2 + 0.02)], 0.6, steps=2)
        m.loop("Neon", color, [(u, y, v) for u, v in ring], 0.15, normal=(0, 1, 0), segments=6, material="Neon")
    for suffix, (nx, nz) in landmarks.CLOCK_FACES:  # uma porta acesa em cada lado do pódio
        W = face(nx, nz, pw / 2, 0.0)
        m.add("Porta", PINK, lp.shape_prism, W @ at((0, 0.8, -0.04)), "Neon", outline=arch_outline(3.0, 2.3, steps=2), depth=0.12,
              plane="XY")
    fr, fy = s["flare"]
    r, top = s["shaft_r"], s["shaft_top"]
    prof = [(fr, ph - 0.1), (fr, ph + 0.35), (fr - 0.55, ph + 1.5), (r + 0.35, ph + 4.0), (r, fy), (r - 0.25, 40.0),
            (r - 0.4, 64.0), (r - 0.45, top + 0.5), (0.0, top + 0.6)]
    lathe(m, "Haste", NEON_SHAFT, prof, segments=16)
    for k in range(3):  # faixas de neon na haste
        a = math.radians(120 * k + 30)
        tube(m, "Neon", CYAN, ((r + 0.04) * math.cos(a), fy, (r + 0.04) * math.sin(a)),
             ((r - 0.43) * math.cos(a), 79.0, (r - 0.43) * math.sin(a)), 0.15, segments=6, material="Neon")
    h = s["h"]
    for k, (f, c) in enumerate(((0.28, CYAN), (0.5, PURPLE), (0.72, PINK))):
        y = ph + h * f
        rr = 4.5 - 0.6 * k
        m.torus("Anel", c, rr, 0.32, pos=(0, y, 0), segments=20, tube_segments=5, material="Neon")
        rs = r - 0.6
        for j in range(4):
            a = math.radians(90 * j + 45)
            tube(m, "Haste", NEON_SHAFT, (rs * math.cos(a), y, rs * math.sin(a)), ((rr - 0.2) * math.cos(a), y, (rr - 0.2) * math.sin(a)),
                 0.12, segments=4)
    pod = ph + h * 0.86
    disc = [(2.2, pod - 3.8), (4.4, pod - 2.9), (6.6, pod - 1.7), (7.72, pod - 0.55), (7.72, pod + 0.55), (6.4, pod + 1.8),
            (4.0, pod + 2.75), (2.4, pod + 3.25), (0.0, pod + 3.35)]
    lathe(m, "Mirante", NEON_POD, disc, segments=20, material="Metal")
    m.cylinder("Janela", CYAN, 1.2, 7.8, pos=(0, pod, 0), segments=20, material="Neon")
    m.torus("Anel", PINK, 5.3, 0.18, pos=(0, pod - 2.45, 0), segments=20, tube_segments=4, material="Neon")
    lathe(m, "Cupula", PURPLE, [(2.9, pod + 3.0), (2.55, pod + 3.9), (1.6, pod + 4.65), (0.0, pod + 5.0)], segments=12,
          material="Neon")
    m.cylinder("Antena", STEEL, 17.4, 0.42, pos=(0, pod + 4.6 + 8.7, 0), radius2=0.14, segments=8, material="Metal")
    for y, half in ((pod + 9.0, 1.1), (pod + 13.0, 0.75)):
        tube(m, "Antena", STEEL, (-half, y, 0), (half, y, 0), 0.08, segments=4, material="Metal")
        tube(m, "Antena", STEEL, (0, y, -half), (0, y, half), 0.08, segments=4, material="Metal")
    m.sphere("Luz", RED_LIGHT, 0.8, pos=(0, pod + 22.8, 0), segments=10, rings=6, material="Neon")
    return m


# ---------------------------------------------------------------------------
# obelisco
# ---------------------------------------------------------------------------

def obelisco():
    m = lp.Model("Obelisco", limit=TRIS, view=(1.0, 0.55, -1.3), sharp=lp.SHARP_ANGLE)
    m.pivot()
    basin = [(0.0, 0.0), (9.6, 0.0), (10.0, 0.32), (10.0, 1.08), (9.78, 1.4), (9.3, 1.45), (9.05, 1.25), (9.05, 0.4),
             (0.0, 0.4)]
    lathe(m, "Marmore", MARBLE, basin, segments=28)
    m.cylinder("Agua", WATER, 0.82, 9.12, pos=(0, 0.79, 0), segments=28, material="Glass")
    rbox(m, "Marmore", MARBLE, (8.4, 0.62, 8.4), (0, 1.29, 0), bevel=0.12)
    rbox(m, "Pedestal", MARBLE_WARM, (7.0, 4.4, 7.0), (0, 3.8, 0), bevel=0.22)
    rbox(m, "Dourado", GOLD, (7.4, 0.5, 7.4), (0, 6.25, 0), bevel=0.12, **METAL)
    for suffix, (nx, nz) in landmarks.CLOCK_FACES:
        W = face(nx, nz, 3.5, 0.0)
        m.add("Dourado", GOLD, lp.shape_cylinder, W @ at((0, 4.35, -0.02)), "Metal", length=0.16, radius=1.0, segments=16, axis="Z")
        star = []
        for k in range(10):
            a = math.pi / 2 + math.pi * k / 5
            rr = 0.72 if k % 2 == 0 else 0.3
            star.append((rr * math.cos(a), 4.35 + rr * math.sin(a)))
        m.add("Estrela", MARBLE_WARM, lp.shape_prism, W @ at((0, 0, -0.12)), outline=star, depth=0.1, plane="XY")
        m.add("Dourado", GOLD, lp.shape_cylinder, W @ at((0, 2.45, -0.2)), "Metal", length=0.5, radius=0.24, segments=8, axis="Z")
        # o jato em arco da bica até a água
        pts = []
        for i in range(8):
            t = i / 7
            d = 3.9 + 3.0 * t
            pts.append((nx * d, 2.45 + 2.9 * t - 4.15 * t * t, nz * d))
        m.sweep("Jato", JET, pts, [0.2 - 0.06 * i / 7 for i in range(8)], segments=6, material="Glass")
        m.add("Jato", JET, lp.shape_cylinder, at((nx * 6.9, 1.23, nz * 6.9)), "Glass", length=0.08, radius=0.62, segments=10)
    shaft_h = 29.9
    m.add("Obelisco", MARBLE_WARM, shape_frustum, at((0, 6.5 + shaft_h / 2, 0)), w0=4.4, w1=3.2, h=shaft_h, bevel=0.14)
    rbox(m, "Dourado", GOLD, (4.72, 0.5, 4.72), (0, 6.75, 0), bevel=0.1, **METAL)
    k16 = 4.4 + (3.2 - 4.4) * 10.0 / shaft_h
    rbox(m, "Dourado", GOLD, (k16 + 0.16, 0.3, k16 + 0.16), (0, 16.5, 0), bevel=0.08, **METAL)
    c = math.sqrt(2)
    lathe(m, "Dourado", GOLD, [(1.68 * c, 36.3), (0.0, 39.6)], rot=(0, 45, 0), segments=4, material="Metal")
    return m


# ---------------------------------------------------------------------------
# totem do posto
# ---------------------------------------------------------------------------

SEGMENTS = {  # os 7 segmentos de LED de cada algarismo (a, b, c, d, e, f, g)
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgcde", "7": "abc",
    "8": "abcdefg", "9": "abcdfg",
}


def digit(m, ch, x, y, z, w=0.86, h=1.4, t=0.18):
    """Algarismo de LED de 7 segmentos com o meio em (x, y), na frente do painel (face em z, olhando -Z: quem olha vê o
    +X à esquerda, então a direita do algarismo fica no -X)."""
    pos = {"a": (0, h / 2 - t / 2, True), "d": (0, -h / 2 + t / 2, True), "g": (0, 0, True),
           "b": (-w / 2 + t / 2, h / 4, False), "c": (-w / 2 + t / 2, -h / 4, False),
           "f": (w / 2 - t / 2, h / 4, False), "e": (w / 2 - t / 2, -h / 4, False)}
    for s in SEGMENTS[ch]:
        u, v, flat = pos[s]
        size = (w - 2 * t + 0.02, t, 0.07) if flat else (t, h / 2 - t + 0.02, 0.07)
        rbox(m, "Digito", LED, size, (x + u, y + v, z - 0.03), material="Neon")


def totem_posto():
    t = landmarks.TOTEM
    m = lp.Model("TotemPosto", limit=TRIS, view=(0.75, 0.3, -1.4), sharp=lp.SHARP_ANGLE)
    m.pivot()
    m.separate("Seta")
    bw, bh, bd = t["base"]
    rbox(m, "Base", CONCRETE, (bw, bh, bd), (0, bh / 2, 0), bevel=0.2)
    rbox(m, "Faixa", TOTEM_RED, (bw + 0.08, 0.26, bd + 0.08), (0, bh - 0.3, 0), bevel=0.06)
    px, pr = t["post_x"], t["post_d"] / 2
    for k in (-1, 1):
        m.cylinder("Poste", WHITE, t["post_top"] - bh, pr, pos=(k * px, (bh + t["post_top"]) / 2, 0), segments=12)
        m.cylinder("Faixa", TOTEM_RED, 2.2, pr + 0.06, pos=(k * px, bh + 1.1, 0), segments=12)
    # a placa vermelha, o painel creme do texto (face em z = -0,5: a placa em blocos com o texto fica em -0,6) e o neon
    board = lp.rounded_outline([(-6.5, 21.8), (6.5, 21.8), (6.5, 28.2), (-6.5, 28.2)], 0.9, steps=3)
    m.slab("Placa", TOTEM_RED, board, 0.92, pos=(0, 0, 0.04), plane="XY", bevel=0.15, segments=2)
    panel = lp.rounded_outline([(-6.1, 23.1), (6.1, 23.1), (6.1, 27.7), (-6.1, 27.7)], 0.45, steps=2)
    m.slab("Painel", PANEL, panel, 0.2, pos=(0, 0, -0.4), plane="XY", bevel=0.04, segments=1)
    rim = lp.rounded_outline([(-6.72, 21.58), (6.72, 21.58), (6.72, 28.42), (-6.72, 28.42)], 1.1, steps=3)
    m.loop("Neon", GOLD, [(u, v, 0.04) for u, v in rim], 0.2, normal=(0, 0, 1), segments=6, material="Neon")
    # o selo redondo em cima, com a gota dos dois lados
    m.cylinder("Selo", GOLD, 0.6, 1.35, pos=(0, 29.95, 0.04), axis="Z", segments=20)
    drop = [(0.62 * math.sin(a), 29.75 - 0.62 * math.cos(a)) for a in [math.radians(d) for d in range(-120, 121, 30)]]
    drop.append((0.0, 31.0))
    for z, flip in ((-0.3, False), (0.38, True)):
        m.add("Placa", TOTEM_RED, lp.shape_prism, at((0, 0, z)), outline=list(reversed(drop)) if flip else drop, depth=0.1,
              plane="XY")
    # o painel de preços: três combustíveis com os números de LED
    cab = lp.rounded_outline([(-5.7, 15.4), (5.7, 15.4), (5.7, 21.2), (-5.7, 21.2)], 0.5, steps=2)
    m.slab("Precos", NAVY, cab, 1.6, pos=(0, 0, 0), plane="XY", bevel=0.12, segments=1)
    # quem olha a frente vê o +X à esquerda: a cor do combustível à esquerda (+X), os números à direita (-X)
    for y, price, color in zip((20.15, 18.3, 16.45), ("5799", "3999", "6199"), FUELS):  # R$ 5,799 (três casas, como no Brasil)
        pill = lp.rounded_outline([(1.6, y - 0.55), (5.0, y - 0.55), (5.0, y + 0.55), (1.6, y + 0.55)], 0.5, steps=2)
        m.slab("Combustivel", color, pill, 0.12, pos=(0, 0, -0.84), plane="XY", bevel=0.03, segments=1)
        for k, ch in enumerate(price):
            digit(m, ch, -(1.2 * k + (0.32 if k else 0.0)), y, -0.8)
        rbox(m, "Digito", LED, (0.18, 0.32, 0.07), (-0.62, y - 0.62, -0.83), material="Neon")  # a vírgula
    # a seta de neon para +X (para o posto)
    arrow = lp.rounded_outline([(-4.0, -0.42), (1.4, -0.42), (1.4, -1.25), (4.4, 0.0), (1.4, 1.25), (1.4, 0.42), (-4.0, 0.42)],
                               [0.15, 0.0, 0.12, 0.2, 0.12, 0.0, 0.15], steps=1)
    m.prism("Seta", GOLD, [(u, 12.9 + v) for u, v in arrow], 0.5, pos=(0, 0, -0.75), plane="XY", material="Neon")
    return m


def build():
    return [torre_relogio(), roda_gigante(), moinho(), torre_neon(), obelisco(), totem_posto()]


if __name__ == "__main__":
    lp.run(build)
