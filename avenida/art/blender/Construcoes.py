"""Construções que ainda eram blocos (fase 3, Task 19c), no lugar das versões em blocos do mapa (props.py, skyline.py e
world.py): cada uma no frame da âncora da versão em blocos de hoje (o pé da âncora em y = 0, centro em x = z = 0, a Pivot na
origem), com as medidas de avenida/builder/structures.py. Desenho animado como a praia e a natureza: formas redondas, cantos
chanfrados, cores fortes, nada de caixa em cima de caixa.
  Farol: as pedras redondas no mar, a base, a torre listrada de vermelho e branco que afina, as janelinhas, a porta, a
    varanda com grade, a lanterna de vidro (Vidro) com a luz de neon (Luz) que gira e a cúpula vermelha
  CaixaDagua: 4 pernas de madeira com sapatas, as vigas em X (acima da cabeça), o tablado, o tanque de barril azul com os
    aros, o telhado em cone com o beiral e a bolinha, e a escada (Escada) do lado +X
  CasaVila1: a casinha de adobe (Parede, que a âncora repinta) de cantos bem redondos, o rodapé, a laje com a mureta, as
    vigas de madeira saindo da parede, a porta de arco, a janela com as venezianas, o toldo listrado (Toldo), os vasos com
    cacto (Vaso) e a réstia de pimentas
  CasaVila2: a mesma casinha com a cúpula branca no teto, as janelas redondas e a lanterninha na porta
  MuroDeserto: o muro de arenito em camadas (três tons) com o arco redondo no meio, os pilares de lajes empilhadas, as
    faixas da rocha e um cactinho no alto
  Carrossel: o tablado de mármore, as 6 colunas douradas com as faixas (no lugar das colunas do gazebo), a lona listrada
    de rosa e branco com a franja, as lâmpadas e a bandeirinha; o Giro (o piso que roda, o mastro com os espelhos e 6
    cavalinhos nos cabos dourados) roda em volta do eixo Y
  PalmeiraImperial: o tronco liso claro com os anéis, o palmito verde e 6 folhas compridas caindo (a primeira para -Z) com
    3 brotos em cima
  Balaustrada: um trecho entre os centros de 2 pilares (BALUSTER["piece"]): o rodapé, os balaústres torneados, o corrimão,
    os pilares com o capitel e as bolas douradas
  TopiariaBola, TopiariaTorre: o vaso de mármore torneado, o cabo e a bola de folhas (ou as 3 bolas empilhadas)
  PortaoMansao: os 2 pilares de mármore com a bola dourada e o portão de grades douradas com as pontas de lança, os
    trilhos (Trilho) e os arabescos e o brasão em cima (Arabesco)
  FonteNobre: a bacia redonda de mármore com a borda, a água (Agua, vidro), a coluna torneada, a taça dourada (Taca), a
    bola e a cortina de água caindo da taça (Jato, vidro)
  CoberturaPosto: a cobertura branca de cantos redondos com a faixa vermelha e a linha amarela, as 4 colunas com a faixa,
    as luzes embaixo (Luz), as 2 ilhas de concreto e as 4 bombas vermelhas com as telas e as mangueiras (Mangueira)
  CercaBranca: um lado da cerca branca: as ripas de ponta redonda, os 2 trilhos e os pilares com a bola
  Parquinho: o escorregador (Escorregador: a torre amarela com o guarda-corpo, a escada e a rampa azul curva) e os 2
    balanços (Balanco: a barra, as correntes e os assentos) nos postes vermelhos (Poste)
  Passarela: as tábuas de dois tons nas vigas de baixo e o corrimão branco (Corrimao) com os postes

Rodar: python3 avenida/art/blender/build_all.py Construcoes"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

import structures as st  # noqa: E402
from Praia import arch_outline, half_disc, shape_gore, shape_ribbon, shape_skirt  # noqa: E402

SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: formas redondas com poucos triângulos

WHITE = lp.rgb(248, 248, 250)
RED = lp.rgb(228, 58, 56)
YELLOW = lp.rgb(255, 204, 40)
GOLD = lp.rgb(255, 200, 61)
BLUE = lp.rgb(46, 120, 220)
SKY = lp.rgb(60, 190, 230)
PINK = lp.rgb(255, 111, 181)
GREEN = lp.rgb(90, 150, 80)
CREAM = lp.rgb(240, 230, 200)
MARBLE = lp.rgb(242, 240, 234)
MARBLE_DARK = lp.rgb(222, 218, 210)
WOOD = lp.rgb(150, 104, 66)
WOOD_DARK = lp.rgb(112, 76, 50)
WOOD_LIGHT = lp.rgb(196, 146, 96)
GLASS = lp.rgb(150, 214, 245)
WATER = lp.rgb(70, 185, 235)
LEAF = lp.rgb(40, 110, 55)
LEAF_LIGHT = lp.rgb(64, 140, 70)
LEAF_DARK = lp.rgb(30, 88, 46)
INSIDE = lp.rgb(60, 40, 32)


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, pts, r, segments=6, material=""):
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, material=material)


def model(name, view=(1.0, 0.6, -1.3)):
    spec = st.MODELS[name]
    m = lp.Model(name, limit=spec["tris"], view=view, sharp=SHARP)
    for label in spec["colors"]:  # cada rótulo repintado é uma MeshPart só dele
        m.separate(label)
    for label in spec["loose"]:  # o que não colide fica em MeshParts só dele (o teste das Hitboxes separa pelo rótulo)
        m.separate(label)
    for label, (point, axis) in st.SPIN.get(name, {}).items():
        m.spin(label, point, axis)
    m.pivot()
    return m


def ring_points(r, y, n, a0=0.0):
    return [(r * math.cos(a0 + 2 * math.pi * k / n), y, r * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def arc(p0, p1, sag, n=6):
    """Pontos de p0 a p1 caindo `sag` no meio (corrente, cabo)."""
    out = []
    for k in range(n + 1):
        t = k / n
        p = [a + (b - a) * t for a, b in zip(p0, p1)]
        p[1] -= sag * 4 * t * (1 - t)
        out.append(tuple(p))
    return out


# ---------------------------------------------------------------------------
# farol
# ---------------------------------------------------------------------------

def farol():
    m = model("Farol", view=(1.0, 0.35, -1.25))
    L = st.LIGHTHOUSE
    rx, rh, rz = L["rock"]
    rock = (lp.rgb(128, 122, 118), lp.rgb(100, 96, 94), lp.rgb(158, 152, 146))
    # as pedras: um platô redondo no meio (a torre fica nele) e pedras menores em volta, dentro da pegada da pedra em blocos
    m.blob("Pedra", rock[0], 1.0, pos=(0, 2.2, 0), scale=(8.6, 3.0, 7.6), subdivisions=2, lumps=0.06, seed=3, floor=0.0)
    for k, (x, z, r, h, tone) in enumerate(((-8.8, 4.0, 3.6, 3.4, 1), (8.6, -3.4, 3.8, 3.8, 1), (-7.2, -5.6, 3.4, 2.6, 2),
                                             (7.4, 5.4, 3.2, 2.8, 2), (0.6, -7.8, 2.8, 2.2, 1), (-1.4, 8.0, 2.6, 2.0, 2),
                                             (-10.6, -1.2, 2.2, 2.0, 0), (10.8, 1.6, 2.0, 2.2, 0))):
        m.blob(("Pedra", "PedraEscura", "PedraClara")[tone], rock[tone], 1.0, pos=(x, 0.0, z), scale=(r, h, r * 0.9),
               subdivisions=2, lumps=0.1, seed=10 + k, floor=0.0)
    # a base de pedra lisa e a porta
    m.lathe("Base", lp.rgb(214, 206, 192), [(0, 4.4), (5.0, 4.4), (5.3, 4.75), (5.3, 5.2), (4.9, 5.45), (0, 5.45)], segments=16)
    base, level, levels = 5.4, L["level"], L["levels"]
    top = base + level * levels - 0.4  # 33
    r0, r1 = L["d0"] / 2, (L["d0"] - L["dd"] * levels) / 2 + 0.1
    for i in range(levels):
        y0, y1 = base - 0.4 + i * level, base - 0.4 + (i + 1) * level
        ra, rb = r0 + (r1 - r0) * i / levels, r0 + (r1 - r0) * (i + 1) / levels
        m.lathe("Torre", WHITE if i % 2 == 0 else RED, [(0, y0 + 0.01), (ra, y0 + 0.01), (rb, y1), (0, y1)], segments=16)
    for y, r in ((base + 0.2, r0 + 0.08), (top - 0.15, r1 + 0.1)):
        m.torus("Friso", lp.rgb(60, 62, 72), r, 0.16, pos=(0, y, 0), segments=16, tube_segments=4)
    # a porta de arco na frente (-Z) e as janelinhas
    door = arch_outline(2.0, 3.0, steps=3)
    m.prism("Porta", WOOD_DARK, door, 0.3, pos=(0, base, -r0 + 0.05), plane="XY")
    m.loop("Friso", lp.rgb(60, 62, 72), [(x, base + y, -r0 - 0.12) for x, y in arch_outline(2.5, 3.3, steps=3)], 0.12,
           normal=(0, 0, 1), segments=4)
    for k, (y, a) in enumerate(((13.5, 200), (20.5, -20), (27.0, 160))):
        r = r0 + (r1 - r0) * (y - base) / (top - base) - 0.05
        rad = math.radians(a)
        pos = (r * math.cos(rad), y, r * math.sin(rad))
        m.add("Janela", lp.rgb(40, 70, 110), lp.shape_prism, at(pos, (0, -a - 90, 0)), outline=arch_outline(0.9, 1.4, steps=2),
              depth=0.3, plane="XY")
    # a varanda com a grade e a lanterna
    m.lathe("Varanda", RED, [(0, top - 0.2), (r1 + 0.3, top - 0.2), (4.4, top + 0.15), (4.4, top + 0.45), (0, top + 0.45)],
            segments=16)
    rail = top + 1.45
    m.torus("Grade", WHITE, 4.15, 0.11, pos=(0, rail, 0), segments=16, tube_segments=4)
    m.torus("Grade", WHITE, 4.15, 0.07, pos=(0, top + 0.95, 0), segments=16, tube_segments=4)
    for x, y, z in ring_points(4.15, top + 0.95, 12):
        m.cylinder("Grade", WHITE, 1.0, 0.07, pos=(x, y, z), segments=5)
    lamp0, lamp1 = top + 0.45, top + 4.0
    m.cylinder("Vidro", GLASS, lamp1 - lamp0, 2.35, pos=(0, (lamp0 + lamp1) / 2, 0), segments=16, material="Glass")
    for x, _, z in ring_points(2.38, 0, 8, math.pi / 8):
        m.cylinder("Moldura", lp.rgb(60, 62, 72), lamp1 - lamp0, 0.09, pos=(x, (lamp0 + lamp1) / 2, z), segments=5)
    m.torus("Moldura", lp.rgb(60, 62, 72), 2.38, 0.12, pos=(0, lamp1, 0), segments=16, tube_segments=4)
    # a luz que gira: a lâmpada e as duas lentes de neon (para +X e -X), simétricas no eixo
    (px, py, pz), _ = st.SPIN["Farol"]["Luz"]
    m.sphere("Luz", lp.rgb(255, 236, 140), 0.75, pos=(px, py, pz), segments=10, rings=6, material="Neon")
    for k in (-1, 1):
        m.lathe("Luz", lp.rgb(255, 236, 140), [(0, 0.0), (0.55, 0.0), (1.1, 1.3), (0, 1.36)], pos=(k * 0.35, py, pz),
                rot=(0, 0, -90 * k), segments=10, material="Neon")
    m.cylinder("Luz", lp.rgb(60, 62, 72), 1.2, 0.3, pos=(px, py - 1.0, pz), segments=8)
    # a cúpula vermelha com a bolinha e o para-raios
    m.lathe("Cupula", RED, [(0, lamp1 - 0.05), (3.0, lamp1 - 0.05), (3.15, lamp1 + 0.2), (2.6, lamp1 + 1.0), (1.4, lamp1 + 1.75),
                            (0.4, lamp1 + 2.0), (0, lamp1 + 2.05)], segments=16)
    m.sphere("Bola", YELLOW, 0.4, pos=(0, lamp1 + 2.35, 0), segments=8, rings=5)
    m.cylinder("Bola", lp.rgb(60, 62, 72), 1.2, 0.06, pos=(0, lamp1 + 3.0, 0), segments=5)
    return m


# ---------------------------------------------------------------------------
# caixa-d'água
# ---------------------------------------------------------------------------

def caixa_dagua():
    m = model("CaixaDagua", view=(1.0, 0.45, -1.3))
    leg_x, _, leg_h = st.TANK["leg"]
    deck = leg_h
    for kx in (-1, 1):
        for kz in (-1, 1):
            m.cylinder("Perna", WOOD, deck + 0.2, 0.3, pos=(kx * leg_x, (deck + 0.2) / 2, kz * leg_x), segments=8, bevel=0.05)
            m.cylinder("Sapata", lp.rgb(196, 186, 170), 0.5, 0.5, pos=(kx * leg_x, 0.25, kz * leg_x), segments=8, bevel=0.08)
    # as vigas em X de cada lado e a cinta de cima, acima da cabeça de quem passa
    for y0, y1 in ((6.3, 11.6),):
        for side in range(4):
            a = side * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            p = [(leg_x * (c - s), 0, leg_x * (s + c)), (leg_x * (c + s), 0, leg_x * (s - c))]
            for (ax, _, az), (bx, _, bz) in ((p[0], p[1]), (p[1], p[0])):
                tube(m, "Viga", WOOD_DARK, [(ax, y0, az), (bx, y1, bz)], 0.13, segments=5)
            tube(m, "Viga", WOOD_DARK, [(p[0][0], y0, p[0][2]), (p[1][0], y0, p[1][2])], 0.15, segments=5)
    # o tablado e o tanque de barril com os aros
    m.cylinder("Tablado", WOOD_LIGHT, 0.32, 5.05, pos=(0, deck - 0.1, 0), segments=16, bevel=0.08)
    tank0, tank_h, tank_d = st.TANK["tank"]
    r = tank_d / 2
    m.lathe("Tanque", lp.rgb(96, 160, 196), [(0, tank0), (r - 0.25, tank0), (r, tank0 + 0.5), (r + 0.18, tank0 + tank_h / 2),
                                             (r, tank0 + tank_h - 0.3), (r - 0.2, tank0 + tank_h), (0, tank0 + tank_h)], segments=18)
    for y in (tank0 + 0.6, tank0 + tank_h / 2, tank0 + tank_h - 0.6):
        m.torus("Aro", lp.rgb(58, 70, 86), r + 0.12 + (0.06 if abs(y - tank0 - tank_h / 2) < 0.1 else 0), 0.14, pos=(0, y, 0),
                segments=18, tube_segments=4)
    # o cano que desce do tanque pela perna da frente e a torneira
    tube(m, "Cano", lp.rgb(58, 70, 86), [(-1.6, tank0 + 0.1, -1.6), (-2.6, tank0 - 0.6, -2.6), (-2.75, 7.0, -2.75)], 0.16)
    # o telhado em cone com o beiral e a bolinha
    roof_h, roof_d = st.TANK["roof"]
    top_h, _ = st.TANK["top"]
    y_roof = tank0 + tank_h - 0.05
    peak = y_roof + roof_h + top_h
    m.lathe("Telhado", lp.rgb(204, 104, 68), [(0, y_roof), (roof_d / 2, y_roof), (roof_d / 2 - 0.15, y_roof + 0.4), (2.2, peak - 0.3),
                                              (0.6, peak), (0, peak)], segments=18)
    m.sphere("Bola", YELLOW, 0.35, pos=(0, y_roof + roof_h + top_h + 0.2, 0), segments=8, rings=5)
    # a escada do lado +X, do chão até o tablado
    lx, lw, lh, ld = st.TANK["ladder"]
    for k in (-1, 1):
        m.cylinder("Escada", lp.rgb(90, 70, 60), lh, 0.11, pos=(lx, lh / 2, k * (ld / 2 - 0.1)), segments=6)
    for i in range(16):
        m.cylinder("Escada", lp.rgb(120, 96, 80), ld - 0.2, 0.07, pos=(lx, 0.6 + i * 0.95, 0), axis="Z", segments=5)
    return m


# ---------------------------------------------------------------------------
# casinhas de adobe
# ---------------------------------------------------------------------------

ADOBE = lp.rgb(190, 100, 70)  # a cor de referência da parede (a âncora repinta com a sorteada)
ROOF = lp.rgb(170, 92, 66)
TRIM = lp.rgb(238, 210, 170)


def toldo(m, front):
    """O toldo listrado verde e creme em cima da porta, inclinado para a frente, com a franja de ondinhas."""
    n, aw = 3, 4.6
    sw = aw / n
    z0, y0, z1, y1 = front - 0.05, 6.8, front - 2.45, 5.45
    run = math.hypot(z1 - z0, y1 - y0)
    tilt = -math.degrees(math.atan2(y0 - y1, z0 - z1))
    for k in range(n):
        x = -aw / 2 + sw * (k + 0.5)
        c, c2 = (GREEN, CREAM) if k % 2 == 0 else (CREAM, GREEN)
        rbox(m, "Toldo", c, (sw + 0.01, 0.12, run), (x, (y0 + y1) / 2, (z0 + z1) / 2), rot=(tilt, 0, 0), bevel=0.04)
        m.prism("Toldo", c2, half_disc(sw / 2 - 0.02, steps=4), 0.1, pos=(x, y1 - 0.02, z1 - 0.02), plane="XY")


def vaso(m, pos, h):
    """Vaso de barro com um cactinho redondo."""
    x, y, z = pos
    m.lathe("Vaso", lp.rgb(196, 98, 58), [(0, y), (0.36, y), (0.5, y + h * 0.55), (0.46, y + h), (0, y + h)], segments=8)
    m.blob("Vaso", lp.rgb(80, 150, 70), 0.34, pos=(x, y + h + 0.34, z), scale=(1, 1.3, 1), subdivisions=1)
    m.sphere("Vaso", PINK, 0.12, pos=(x, y + h + 0.86, z), segments=6, rings=4)


def casinha(name, dome):
    m = model(name, view=(1.0, 0.55, -1.35))
    W, H, D = st.VILLA
    front = -D / 2
    # a parede de adobe de cantos bem redondos e um pouco estufada (o skirt é quadrado: estica no fundo para W x D)
    m.add("Parede", ADOBE, shape_skirt, at((0, 0.05, 0), scale=(1, 1, D / W)), half0=W / 2 - 0.05, half1=W / 2 - 0.25, h=H - 0.05,
          bulge=0.1, n=40, e=5.0, under=0.0)
    m.add("Rodape", lp.rgb(150, 82, 58), shape_skirt, at((0, 0, 0), scale=(1, 1, (D + 0.3) / (W + 0.2))), half0=W / 2 + 0.1,
          half1=W / 2 + 0.05, h=0.55, n=40, e=5.0, under=0.0)
    # a laje com a mureta redonda
    rbox(m, "Laje", ROOF, (W + 0.9, 0.55, D + 0.9), (0, H + 0.2, 0), bevel=0.22, segments=2)
    rim = lp.rounded_outline([(-W / 2 - 0.2, -D / 2 - 0.2), (W / 2 + 0.2, -D / 2 - 0.2), (W / 2 + 0.2, D / 2 + 0.2),
                              (-W / 2 - 0.2, D / 2 + 0.2)], 1.2, steps=3)
    m.loop("Laje", ROOF, [(x, H + 0.55, z) for x, z in rim], 0.22, normal=(0, 1, 0), segments=5)
    # as vigas de madeira saindo da parede (acima da cabeça)
    for x in (-4.6, -1.6, 1.6, 4.6):
        m.cylinder("Viga", WOOD_DARK, 1.0, 0.2, pos=(x, H - 0.05, front - 0.25), axis="Z", segments=6)
    for z in (-3.2, 0.0, 3.2):
        for k in (-1, 1):
            m.cylinder("Viga", WOOD_DARK, 1.0, 0.2, pos=(k * (W / 2 + 0.25), H - 0.05, z), axis="X", segments=6)
    # a porta de arco com o batente claro e o degrau
    m.prism("Porta", lp.rgb(110, 70, 45), arch_outline(2.8, 4.8, steps=4), 0.3, pos=(0, 0.1, front - 0.02), plane="XY")
    m.loop("Batente", TRIM, [(x, 0.1 + y, front - 0.12) for x, y in arch_outline(3.3, 5.2, steps=4)], 0.14, normal=(0, 0, 1),
           segments=4)
    m.sphere("Batente", GOLD, 0.12, pos=(0.85, 2.5, front - 0.22), segments=6, rings=4)
    rbox(m, "Degrau", lp.rgb(214, 190, 160), (3.6, 0.3, 1.0), (0, 0.15, front - 0.5), bevel=0.1)
    if dome:
        # as janelas redondas com o vidro escuro e o aro claro, a lanterninha na porta e a cúpula branca no teto
        for x in (-3.9, 3.9):
            m.cylinder("Janela", lp.rgb(70, 50, 40), 0.2, 0.85, pos=(x, 3.9, front - 0.04), axis="Z", segments=12)
            m.torus("Batente", TRIM, 0.9, 0.14, pos=(x, 3.9, front - 0.1), rot=(90, 0, 0), segments=12, tube_segments=4)
        m.cylinder("Lanterna", lp.rgb(60, 50, 44), 0.4, 0.22, pos=(1.9, 5.0, front - 0.12), segments=6)
        m.sphere("Lanterna", YELLOW, 0.2, pos=(1.9, 4.65, front - 0.12), segments=6, rings=4, material="Neon")
        m.lathe("Cupula", lp.rgb(246, 240, 228), [(0, H + 0.4), (4.0, H + 0.4), (4.0, H + 0.8), (3.6, H + 1.9), (2.6, H + 2.9),
                                                  (1.2, H + 3.4), (0, H + 3.5)], segments=16)
        m.sphere("Cupula", lp.rgb(60, 150, 200), 0.3, pos=(0, H + 3.75, 0), segments=8, rings=5)
    else:
        # a janela de arco com as venezianas azuis abertas e a réstia de pimentas do lado da porta
        x, y = W / 3.2, 3.0
        m.prism("Janela", lp.rgb(70, 50, 40), arch_outline(1.8, 2.0, steps=3), 0.24, pos=(x, y, front - 0.02), plane="XY")
        m.loop("Batente", TRIM, [(x + u, y + v, front - 0.1) for u, v in arch_outline(2.2, 2.25, steps=3)], 0.12, normal=(0, 0, 1),
               segments=4)
        for k in (-1, 1):
            rbox(m, "Veneziana", lp.rgb(46, 120, 200), (0.95, 2.0, 0.12), (x + k * 1.6, y + 1.0, front - 0.2), bevel=0.05)
        tube(m, "Pimenta", lp.rgb(120, 90, 60), [(-2.0, 5.2, front - 0.17), (-2.05, 3.0, front - 0.17)], 0.04, segments=4)
        for i in range(6):
            m.blob("Pimenta", lp.rgb(220, 40, 36), 0.18, pos=(-2.0 + 0.12 * (i % 2 * 2 - 1), 4.9 - i * 0.36, front - 0.17),
                   scale=(0.8, 1.6, 0.75), subdivisions=1)
        # o cano d'água (a canaleta da laje)
        m.cylinder("Viga", lp.rgb(200, 190, 170), 0.9, 0.3, pos=(-W / 2 + 0.6, H + 0.05, front - 0.6), axis="Z", segments=6)
    toldo(m, front)
    vaso(m, (-2.7, 0.0, front - 0.7), 0.9)
    vaso(m, (2.6, 0.0, front - 0.75), 0.7)
    return m


# ---------------------------------------------------------------------------
# muro do deserto
# ---------------------------------------------------------------------------

SAND = (lp.rgb(200, 110, 75), lp.rgb(178, 94, 62), lp.rgb(226, 140, 90))  # Pedra, PedraEscura, PedraClara


def muro():
    m = model("MuroDeserto", view=(0.7, 0.4, -1.4))
    px, pw, ph, pd, pyaw = st.ARCH["pillar"]
    labels = ("Pedra", "PedraEscura", "PedraClara")
    # os pilares: lajes de cantos redondos empilhadas (a de baixo mais larga), cada uma de um tom, giradas como os blocos
    for k in (-1, 1):
        layers = ((pw + 0.2, 3.2, pd + 0.1, 0), (pw - 0.2, 3.4, pd - 0.3, 2), (pw - 0.5, 3.6, pd - 0.6, 0), (pw - 0.3, 4.2, pd - 0.4, 1))
        y = 0.0
        for i, (w, h, d, tone) in enumerate(layers):
            off = 0.08 * ((i % 2) * 2 - 1)
            rbox(m, labels[tone], SAND[tone], (w, h, d), (k * px + off, y + h / 2, 0), rot=(0, k * pyaw, 0), bevel=0.75, segments=2)
            y += h - 0.15
    # o arco: o vão redondo no meio e o alto reto em lajes (o lintel e o topo em blocos)
    lw, lh, ld, ly = st.ARCH["lintel"]
    half = lw / 2 - 0.4
    y_low, y_top = 8.0, ly + lh / 2
    inner = 6.0
    out = [(-half, y_low), (-half, y_top - 1.6), (-half + 1.6, y_top), (half - 1.6, y_top), (half, y_top - 1.6), (half, y_low)]
    hole = [(inner * math.cos(math.pi * t / 10), y_low + inner * math.sin(math.pi * t / 10)) for t in range(11)]
    m.prism("Pedra", SAND[0], out + hole, ld - 0.6, plane="XY", pos=(0, 0, 0), bevel=0.45)
    # as faixas da rocha (camadas) na frente e atrás, mais claras para cima
    for y, tone, inset in ((y_top - 2.6, 1, 0.6), (y_top - 1.0, 2, 1.0)):
        for z in (-1, 1):
            rbox(m, labels[tone], SAND[tone], (lw - 2 * inset - 1.0, 0.55, 0.3), (0, y, z * (ld / 2 - 0.25)), bevel=0.12)
    # o topo: a laje clara girada como o bloco de cima, com pedras redondas e o cactinho
    tw, th, td, ty = st.ARCH["top"]
    rbox(m, "PedraClara", SAND[2], (tw, th + 0.2, td), (-2.0, ty - 0.1, 0.4), rot=(0, 5, 0), bevel=0.6, segments=2)
    for x, z, r in ((-7.5, -0.4, 1.1), (5.6, 0.6, 0.9), (8.6, -0.2, 1.2)):
        m.blob("PedraEscura", SAND[1], r, pos=(x, y_top - 0.1, z), scale=(1.2, 0.8, 1.0), subdivisions=1, lumps=0.1, seed=int(x * 10))
    m.cylinder("Cacto", lp.rgb(80, 150, 70), 1.4, 0.3, pos=(-1.0, ty + 1.3, 0.4), segments=8)
    m.sphere("Cacto", lp.rgb(80, 150, 70), 0.3, pos=(-1.0, ty + 2.0, 0.4), segments=8, rings=4)
    tube(m, "Cacto", lp.rgb(80, 150, 70), [(-1.0, ty + 1.0, 0.4), (-0.4, ty + 1.0, 0.4), (-0.4, ty + 1.6, 0.4)], 0.17, segments=6)
    m.sphere("Flor", PINK, 0.16, pos=(-1.0, ty + 2.25, 0.4), segments=6, rings=4)
    # pedrinhas no pé dos pilares (baixas: não passam de 0,8)
    for x, z in ((-12.6, -2.6), (-5.4, 3.2), (5.6, -3.2), (12.4, 2.8)):
        m.blob("PedraEscura", SAND[1], 0.55, pos=(x, 0.0, z), scale=(1.3, 1.0, 1.1), subdivisions=1, lumps=0.1, seed=int(x), floor=0.0)
    return m


# ---------------------------------------------------------------------------
# carrossel
# ---------------------------------------------------------------------------

def cavalinho(m, pos, heading, body, mane):
    """Cavalinho de carrossel olhando para `heading` (graus em Y: 0 = +X), no cabo dourado: o corpo, o pescoço e a cabeça
    redondos, as pernas (as da frente dobradas, galopando), a crina, o rabo e a sela vermelha."""
    M = at(pos, (0, heading, 0))

    def put(label, color, builder, local, **kw):
        m.add(label, color, builder, M @ local, **kw)

    put("Giro", body, lp.shape_sphere, at((0, 0, 0)), radius=0.55, segments=8, rings=5, scale=(1.55, 0.95, 0.85))
    put("Giro", body, lp.shape_sphere, at((0.75, 0.55, 0), (0, 0, -40)), radius=0.3, segments=6, rings=4, scale=(1.3, 1.0, 0.85))
    put("Giro", body, lp.shape_sphere, at((1.15, 0.92, 0), (0, 0, -20)), radius=0.32, segments=6, rings=4, scale=(1.5, 0.85, 0.85))
    for k in (-1, 1):
        for p in (((0.55, -0.2), (0.85, -0.45), (0.7, -0.75)), ((-0.55, -0.25), (-0.8, -0.65), (-1.05, -0.85))):
            m.add("Giro", body, lp.shape_sweep, None, points=[tuple(M @ Vector((u, v, k * 0.22))) for u, v in p], radius=0.1, segments=3)
    put("Giro", mane, lp.shape_sphere, at((0.72, 0.9, 0), (0, 0, -40)), radius=0.17, segments=5, rings=3, scale=(2.2, 1.0, 0.7))
    put("Giro", mane, lp.shape_cylinder, at((-0.95, 0.0, 0), (0, 0, 30)), length=0.9, radius=0.16, radius2=0.04, segments=5)
    put("Giro", RED, lp.shape_sphere, at((-0.05, 0.42, 0)), radius=0.36, segments=6, rings=3, scale=(1.1, 0.4, 1.25))


def carrossel():
    m = model("Carrossel", view=(1.0, 0.5, -1.3))
    r_col, d_col, h_col = st.ROUND["cols"]
    floor_d, floor_h = st.ROUND["floor"]
    # o tablado de mármore com o friso dourado (não gira)
    m.lathe("Base", MARBLE, [(0, 0), (floor_d / 2, 0), (floor_d / 2, floor_h - 0.15), (floor_d / 2 - 0.2, floor_h), (0, floor_h)],
            segments=24)
    m.torus("Friso", GOLD, floor_d / 2 - 0.05, 0.1, pos=(0, floor_h - 0.25, 0), segments=24, tube_segments=4, material="Metal")
    # as 6 colunas douradas (no lugar das colunas do gazebo: as Hitboxes), com as faixas brancas
    top = 0.3 + h_col
    for x, _, z in ring_points(r_col, 0, 6):
        m.cylinder("Coluna", GOLD, top - floor_h + 0.2, d_col / 2 - 0.03, pos=(x, (floor_h + top) / 2, z), segments=6, material="Metal")
        for y in (2.2, 4.6):
            m.cylinder("Faixa", WHITE, 0.4, d_col / 2 + 0.02, pos=(x, y, z), segments=6)
    # a lona listrada (12 gomos rosa e branco), o aro dourado, a franja e as lâmpadas
    rim_y, apex = 7.25, 10.9
    n = 12
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        m.add("Lona", PINK if k % 2 == 0 else WHITE, shape_gore, None, radius=5.75, a0=a0, a1=a1, apex=apex, drop=apex - rim_y,
              sag=0.25, thick=0.14, nt=3, nu=2)
    m.torus("Aro", GOLD, 5.6, 0.16, pos=(0, rim_y - 0.05, 0), segments=18, tube_segments=3, material="Metal")
    nf = 18
    for k in range(nf):
        a = 2 * math.pi * (k + 0.5) / nf
        M = at((5.62 * math.cos(a), rim_y - 0.12, 5.62 * math.sin(a)), (0, 90 - math.degrees(a), 0))
        m.add("Franja", PINK if k % 2 else WHITE, lp.shape_prism, M, outline=half_disc(0.95, steps=3), depth=0.1, plane="XY")
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        m.add("Lampada", lp.rgb(255, 230, 120), lp.shape_sphere, at((5.82 * math.cos(a), rim_y + 0.1, 5.82 * math.sin(a))),
              material="Neon", radius=0.16, segments=5, rings=3)
    # o mastro do alto com a bola e a bandeirinha
    m.cylinder("Bola", GOLD, 0.9, 0.08, pos=(0, apex + 0.4, 0), segments=5, material="Metal")
    m.sphere("Bola", GOLD, 0.35, pos=(0, apex + 0.15, 0), segments=8, rings=5, material="Metal")
    m.prism("Bandeira", PINK, [(0.0, 0.0), (0.0, -0.6), (1.0, -0.3)], 0.06, pos=(0.04, apex + 0.85, 0), plane="XY")
    # o Giro: o piso que roda, o mastro do meio com os espelhos e 6 cavalinhos nos cabos dourados
    m.cylinder("Giro", lp.rgb(196, 60, 70), 0.24, 3.75, pos=(0, floor_h + 0.12, 0), segments=16)
    m.cylinder("Giro", GOLD, h_col - 0.2, 0.42, pos=(0, floor_h + (h_col - 0.2) / 2, 0), segments=8, material="Metal")
    m.cylinder("Giro", lp.rgb(180, 220, 240), 1.6, 0.8, pos=(0, 5.2, 0), segments=8, material="Glass")
    m.cylinder("Giro", PINK, 0.3, 0.95, pos=(0, 6.05, 0), segments=10)
    m.cylinder("Giro", PINK, 0.3, 0.95, pos=(0, 4.35, 0), segments=10)
    colors = ((WHITE, GOLD), (lp.rgb(255, 214, 120), lp.rgb(150, 90, 50)), (lp.rgb(170, 200, 255), WHITE))
    for k in range(6):
        a = math.radians(30 + 60 * k)
        x, z = 2.65 * math.cos(a), 2.65 * math.sin(a)
        y = 2.5 if k % 2 == 0 else 3.2
        m.cylinder("Giro", GOLD, h_col - 0.9, 0.07, pos=(x, floor_h + (h_col - 0.9) / 2 + 0.2, z), segments=4, material="Metal")
        body, mane = colors[k % 3]
        cavalinho(m, (x, y, z), -math.degrees(a) - 90, body, mane)
    return m


# ---------------------------------------------------------------------------
# Bairro Nobre: palmeira-imperial, balaustrada, topiarias, portão e chafariz
# ---------------------------------------------------------------------------

FROND = (lp.rgb(50, 140, 70), lp.rgb(70, 160, 80), lp.rgb(40, 125, 65))


def palmeira():
    m = model("PalmeiraImperial", view=(1.0, 0.35, -1.3))
    h1, h2 = 6.5, 5.5
    top = h1 + h2
    m.lathe("Tronco", lp.rgb(206, 200, 190), [(0, -0.05), (0.92, -0.05), (0.8, 0.6), (0.72, 3.0), (0.7, 6.5), (0.62, top),
                                              (0, top + 0.05)], segments=10)
    for y in (2.2, 5.0, 8.0, 10.6):
        m.torus("Anel", lp.rgb(176, 170, 160), 0.72 - 0.01 * y, 0.07, pos=(0, y, 0), segments=10, tube_segments=3)
    m.lathe("Palmito", lp.rgb(96, 156, 72), [(0, top), (0.68, top), (0.72, top + 1.2), (0.55, top + 2.2), (0, top + 2.5)], segments=10)
    # as 6 folhas compridas caindo para fora (a primeira para -Z, como a primeira folha em blocos) e 3 brotos em cima
    for k in range(6):
        a = math.radians(-90 - 60 * k)
        d = Vector((math.cos(a), 0, math.sin(a)))
        base = Vector((0, top + 2.05, 0))
        pts = [base + d * 0.3, base + d * 1.6 + Vector((0, 0.65, 0)), base + d * 3.2 + Vector((0, 0.45, 0)),
               base + d * 4.5 + Vector((0, -0.45, 0)), base + d * 5.35 + Vector((0, -1.5, 0))]
        m.add("Folha", FROND[k % 3], shape_ribbon, None, points=[tuple(p) for p in pts], widths=[0.4, 1.5, 1.6, 1.1, 0.15],
              thick=0.16, segments=5)
    for k in range(3):
        a = math.radians(30 + 120 * k)
        d = Vector((math.cos(a), 0, math.sin(a)))
        base = Vector((0, top + 2.3, 0))
        pts = [base, base + d * 0.5 + Vector((0, 1.3, 0)), base + d * 1.3 + Vector((0, 2.2, 0))]
        m.add("Folha", FROND[1], shape_ribbon, None, points=[tuple(p) for p in pts], widths=[0.35, 0.7, 0.1], thick=0.12, segments=4)
    return m


def balaustrada():
    m = model("Balaustrada", view=(0.6, 0.5, -1.4))
    half = st.BALUSTER["piece"] / 2
    rbox(m, "Rodape", MARBLE_DARK, (2 * half, 0.4, 0.7), (0, 0.2, 0), bevel=0.1)
    rbox(m, "Corrimao", MARBLE, (2 * half, 0.3, 0.62), (0, 1.55, 0), bevel=0.1)
    n = 11
    for i in range(n):
        x = -half + 0.85 + (2 * half - 1.7) * i / (n - 1)
        m.lathe("Balaustre", MARBLE, [(0, 0.38), (0.17, 0.38), (0.2, 0.55), (0.12, 0.75), (0.21, 1.0), (0.1, 1.3), (0.16, 1.41), (0, 1.42)],
                pos=(x, 0, 0), segments=6)
    for k in (-1, 1):
        x = k * half
        rbox(m, "Pilar", MARBLE, (0.95, 1.85, 0.95), (x, 0.875, 0), bevel=0.1)
        rbox(m, "Capitel", MARBLE_DARK, (1.12, 0.2, 1.12), (x, 1.85, 0), bevel=0.06)
        m.cylinder("Capitel", GOLD, 0.12, 0.2, pos=(x, 2.0, 0), segments=8, material="Metal")
        m.sphere("Bola", GOLD, 0.35, pos=(x, 2.2, 0), segments=8, rings=5, material="Metal")
    return m


def vaso_marmore(m):
    """O vaso de mármore torneado das topiarias (até y = 1,2)."""
    m.lathe("Vaso", MARBLE, [(0, 0), (0.55, 0), (0.6, 0.12), (0.42, 0.3), (0.62, 0.95), (0.8, 1.08), (0.78, 1.22), (0, 1.22)],
            segments=12)
    m.torus("Friso", GOLD, 0.56, 0.05, pos=(0, 0.75, 0), segments=12, tube_segments=3, material="Metal")


def folhas(m, radius, pos, seed, puffs=3, segments=12):
    """Bola de folhas aparada (lisa e redonda) com umas bolotas claras por cima e a sombra escura por baixo."""
    x, y, z = pos
    m.sphere("Folha", LEAF, radius, pos=pos, segments=segments, rings=segments * 2 // 3)
    for k in range(puffs):
        a = math.radians(40 + 360 / puffs * k + 13 * seed)
        pos = (x + radius * 0.52 * math.cos(a), y + radius * 0.62, z + radius * 0.52 * math.sin(a))
        m.blob("FolhaClara", LEAF_LIGHT, radius * 0.4, pos=pos, subdivisions=1, lumps=0.05, seed=seed + k)
    m.sphere("FolhaEscura", LEAF_DARK, radius * 0.8, pos=(x, y - radius * 0.3, z), scale=(1.0, 0.62, 1.0), segments=segments - 2,
             rings=segments // 2 - 1)


def topiaria_bola():
    m = model("TopiariaBola", view=(1.0, 0.5, -1.3))
    vaso_marmore(m)
    m.cylinder("Cabo", WOOD, 1.6, 0.15, pos=(0, 2.0, 0), segments=6)
    folhas(m, 1.25, (0, 3.72, 0), 1)
    return m


def topiaria_torre():
    m = model("TopiariaTorre", view=(1.0, 0.5, -1.3))
    vaso_marmore(m)
    for k, (r, y) in enumerate(((1.08, 2.2), (0.84, 3.8), (0.6, 5.0))):
        folhas(m, r, (0, y, 0), 3 + k, puffs=1, segments=10)
    m.sphere("Bola", GOLD, 0.16, pos=(0, 5.68, 0), segments=6, rings=4, material="Metal")
    return m


def portao():
    m = model("PortaoMansao", view=(0.6, 0.35, -1.4))
    # os pilares de mármore com a base, o capitel e a bola dourada
    for k in (-1, 1):
        x = k * 5.2
        rbox(m, "Pilar", MARBLE_DARK, (1.7, 0.6, 1.7), (x, 0.3, 0), bevel=0.12)
        rbox(m, "Pilar", MARBLE, (1.45, 5.0, 1.45), (x, 3.1, 0), bevel=0.14)
        rbox(m, "Friso", MARBLE_DARK, (1.5, 0.12, 1.5), (x, 4.0, 0), bevel=0.04)
        rbox(m, "Capitel", MARBLE_DARK, (1.75, 0.38, 1.75), (x, 5.75, 0), bevel=0.1)
        m.cylinder("Capitel", GOLD, 0.16, 0.42, pos=(x, 6.0, 0), segments=10, material="Metal")
        m.sphere("Bola", GOLD, 0.68, pos=(x, 6.62, 0), segments=10, rings=6, material="Metal")
    # as 7 grades (no lugar das grades em blocos: as Hitboxes) com as pontas de lança
    for i in range(7):
        x = -3.3 + 1.1 * i
        m.cylinder("Grade", GOLD, 4.55, 0.1, pos=(x, 0.1 + 4.55 / 2, 0), segments=6, material="Metal")
        m.lathe("Arabesco", GOLD, [(0, 0), (0.13, 0.05), (0.2, 0.2), (0, 0.6)], pos=(x, 4.65, 0), segments=6, material="Metal")
    # os trilhos de cima e de baixo e os arabescos (os C em cima de cada vão) com o brasão no meio
    for y, r in ((0.7, 0.12), (4.4, 0.13)):
        tube(m, "Trilho", GOLD, [(-4.45, y, 0), (4.45, y, 0)], r, segments=6, material="Metal")
    for i in range(6):
        x = -2.75 + 1.1 * i
        pts = [(x - 0.5, 4.45, 0), (x - 0.42, 4.95, 0), (x, 5.15, 0), (x + 0.42, 4.95, 0), (x + 0.5, 4.45, 0)]
        tube(m, "Arabesco", GOLD, pts, 0.06, segments=4, material="Metal")
    m.cylinder("Arabesco", GOLD, 0.2, 0.72, pos=(0, 5.35, 0), axis="Z", segments=12, material="Metal")
    m.prism("Brasao", lp.rgb(30, 80, 160), [(0.0, 0.42), (0.36, 0.25), (0.3, -0.2), (0.0, -0.45), (-0.3, -0.2), (-0.36, 0.25)], 0.26,
            pos=(0, 5.35, 0), plane="XY")
    return m


def chafariz():
    m = model("FonteNobre", view=(1.0, 0.55, -1.3))
    # a bacia redonda com a borda arredondada e a água (vidro)
    m.lathe("Bacia", MARBLE, [(0, 0), (5.85, 0), (6.0, 0.15), (6.0, 1.15), (5.88, 1.38), (5.55, 1.42), (5.4, 1.25), (5.4, 0.7), (0, 0.7)],
            segments=28)
    m.torus("Friso", MARBLE_DARK, 5.98, 0.08, pos=(0, 0.45, 0), segments=28, tube_segments=3)
    m.cylinder("Agua", WATER, 0.45, 5.42, pos=(0, 0.95, 0), segments=28, material="Glass")
    # a coluna torneada e a taça dourada com a bola
    m.lathe("Coluna", MARBLE, [(0, 0.7), (1.05, 0.7), (1.05, 1.05), (0.7, 1.35), (0.55, 2.6), (0.68, 3.6), (0.5, 4.6), (0.85, 5.0),
                               (0.85, 5.3), (0, 5.3)], segments=12)
    m.lathe("Taca", GOLD, [(0, 5.25), (0.9, 5.25), (2.2, 5.45), (2.5, 5.85), (2.35, 5.9), (2.05, 5.6), (0, 5.55)], segments=20,
            material="Metal")
    m.sphere("Taca", GOLD, 0.7, pos=(0, 6.5, 0), segments=12, rings=7, material="Metal")
    m.sphere("Taca", GOLD, 0.2, pos=(0, 7.32, 0), segments=6, rings=4, material="Metal")
    # os 8 jatos de água caindo em arco da taça até a bacia e o jatinho de cima
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        d = Vector((math.cos(a), 0, math.sin(a)))
        pts = [d * r + Vector((0, y, 0)) for r, y in ((2.3, 5.75), (2.75, 5.85), (3.15, 5.2), (3.45, 3.6), (3.65, 1.15))]
        m.add("Jato", WATER, lp.shape_sweep, None, points=[tuple(p) for p in pts], radius=[0.1, 0.13, 0.15, 0.17, 0.2], segments=5,
              material="Glass")
    m.lathe("Jato", WATER, [(0, 7.0), (0.18, 7.1), (0.08, 8.1), (0, 8.2)], segments=6, material="Glass")
    return m


# ---------------------------------------------------------------------------
# cobertura do posto
# ---------------------------------------------------------------------------

def bomba(m, x, z):
    """Bomba de gasolina vermelha (de 1,5 x 3,2 x 1,1 em cima da ilha), as telas verdes para +-X e a mangueira."""
    rbox(m, "Bomba", lp.rgb(214, 52, 48), (1.4, 2.9, 1.0), (x, 0.8 + 1.5, z), bevel=0.3)
    rbox(m, "Topo", lp.rgb(255, 245, 220), (1.6, 0.34, 1.15), (x, 0.8 + 3.1, z), bevel=0.12)
    for k in (-1, 1):
        rbox(m, "Tela", lp.rgb(46, 230, 160), (0.08, 0.7, 0.7), (x + k * 0.71, 0.8 + 2.35, z), material="Neon")
        rbox(m, "Topo", lp.rgb(255, 245, 220), (0.08, 0.9, 0.85), (x + k * 0.69, 0.8 + 2.35, z))
        m.cylinder("Mangueira", lp.rgb(40, 40, 46), 0.5, 0.16, pos=(x + k * 0.6, 0.8 + 1.5, z + 0.35), axis="X", segments=6)
    tube(m, "Mangueira", lp.rgb(40, 40, 46), arc((x + 0.72, 0.8 + 2.9, z - 0.3), (x + 0.72, 0.8 + 1.6, z + 0.35), -0.3, n=5), 0.08,
         segments=5)


def cobertura():
    m = model("CoberturaPosto", view=(1.0, 0.55, -1.3))
    w, d, h = st.CANOPY
    # as 4 colunas brancas com a faixa vermelha (no lugar das colunas em blocos)
    for kx in (-1, 1):
        for kz in (-1, 1):
            x, z = kx * (w / 2 - 3), kz * (d / 2 - 2.5)
            rbox(m, "Coluna", lp.rgb(236, 236, 242), (0.85, h, 0.85), (x, h / 2, z), bevel=0.18)
            rbox(m, "Faixa", RED, (0.9, 0.5, 0.9), (x, 1.2, z), bevel=0.12)
            rbox(m, "Sapata", lp.rgb(200, 200, 205), (1.0, 0.3, 1.0), (x, 0.15, z), bevel=0.08)
    # a cobertura de cantos redondos, a faixa vermelha e a linha amarela em volta
    top = h + 1.2
    out = lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 1.4, steps=3)
    m.prism("Cobertura", lp.rgb(250, 250, 252), out, 1.1, pos=(0, h + 0.65, 0), plane="XZ", bevel=0.12)
    band = lp.rounded_outline([(-w / 2 - 0.1, -d / 2 - 0.1), (w / 2 + 0.1, -d / 2 - 0.1), (w / 2 + 0.1, d / 2 + 0.1),
                               (-w / 2 - 0.1, d / 2 + 0.1)], 1.45, steps=3)
    m.prism("Faixa", RED, band, 0.58, pos=(0, h + 0.62, 0), plane="XZ", bevel=0.08)
    m.prism("Linha", YELLOW, band, 0.14, pos=(0, h + 0.2, 0), plane="XZ")
    m.prism("Cobertura", lp.rgb(250, 250, 252), lp.rounded_outline([(-w / 2 + 0.6, -d / 2 + 0.6), (w / 2 - 0.6, -d / 2 + 0.6),
                                                                    (w / 2 - 0.6, d / 2 - 0.6), (-w / 2 + 0.6, d / 2 - 0.6)], 1.0, steps=2),
            0.2, pos=(0, top - 0.05, 0), plane="XZ")
    # as luzes embaixo: a faixa de neon no meio e 4 luzes redondas
    rbox(m, "Luz", lp.rgb(255, 250, 230), (w - 4, 0.12, 1.2), (0, h + 0.04, 0), bevel=0.05, material="Neon")
    for x in (-8.5, -3.0, 3.0, 8.5):
        for z in (-4.0, 4.0):
            m.cylinder("Luz", lp.rgb(255, 250, 230), 0.1, 0.45, pos=(x, h + 0.06, z), segments=8, material="Neon")
    # as 2 ilhas de concreto com a guia amarela e as 4 bombas
    for k in (-1, 1):
        x = k * (w / 2 - 7.5)
        rbox(m, "Ilha", lp.rgb(214, 214, 220), (2.2, 0.8, 7.0), (x, 0.4, 0), bevel=0.2, segments=2)
        for kz in (-1, 1):
            rbox(m, "Linha", YELLOW, (2.24, 0.3, 0.5), (x, 0.55, kz * 3.3), bevel=0.08)
        for kz in (-1, 1):
            bomba(m, x, kz * 1.9)
    return m


# ---------------------------------------------------------------------------
# Bairro: cerca branca e parquinho; Praia: passarela
# ---------------------------------------------------------------------------

def cerca():
    m = model("CercaBranca", view=(0.5, 0.45, -1.4))
    L = st.FENCE["length"]
    half = L / 2
    gate, end = -half, half - 0.15
    for y in (0.62, 1.42):
        rbox(m, "Trilho", lp.rgb(232, 228, 220), (L - 0.3, 0.2, 0.12), (0, y, 0.06), bevel=0.05)
    picket = [(-0.2, 0.0), (0.2, 0.0), (0.2, 1.3), (0.12, 1.5), (0.0, 1.58), (-0.12, 1.5), (-0.2, 1.3)]
    n = 11
    for i in range(n):
        x = gate + 0.5 + (end - gate - 1.0) * i / (n - 1)
        m.prism("Ripa", lp.rgb(250, 248, 240), picket, 0.12, pos=(x, 0.12, -0.06), plane="XY")
    for x, s, hgt in ((gate, 0.42, 1.95), (end, 0.38, 1.82)):
        rbox(m, "Pilar", lp.rgb(244, 242, 236), (s, hgt - 0.15, s), (x, (hgt - 0.15) / 2, 0), bevel=0.06)
        m.sphere("Bola", WHITE, s * 0.48, pos=(x, hgt - 0.05, 0), segments=8, rings=4)
    return m


def parquinho():
    m = model("Parquinho", view=(0.8, 0.5, -1.3))
    # o escorregador: a torre amarela em x = -3 (as pernas azuis, o guarda-corpo e a escada) e a rampa azul curva para +X
    tx, deck = -3.0, 4.0
    for kx in (-1, 1):
        for kz in (-1, 1):
            m.cylinder("Escorregador", BLUE, 5.3, 0.16, pos=(tx + kx * 1.3, 2.65, kz * 1.3), segments=6, material="Metal")
            m.sphere("Escorregador", YELLOW, 0.22, pos=(tx + kx * 1.3, 5.35, kz * 1.3), segments=6, rings=4)
    rbox(m, "Escorregador", YELLOW, (3.0, 0.4, 3.0), (tx, deck, 0), bevel=0.12)
    for kz in (-1, 1):
        tube(m, "Escorregador", RED, [(tx - 1.3, deck + 1.0, kz * 1.3), (tx + 1.3, deck + 1.0, kz * 1.3)], 0.09, segments=5)
    tube(m, "Escorregador", RED, [(tx - 1.3, deck + 1.0, -1.3), (tx - 1.3, deck + 1.0, 1.3)], 0.09, segments=5)
    rbox(m, "Escorregador", RED, (0.12, 0.5, 2.6), (tx - 1.3, deck + 0.55, 0), bevel=0.04)
    for i in range(5):  # a escada atrás (-X)
        m.cylinder("Escorregador", lp.rgb(240, 240, 240), 1.6, 0.08, pos=(tx - 1.55, 0.6 + i * 0.75, 0), axis="Z", segments=5)
    for kz in (-1, 1):
        tube(m, "Escorregador", BLUE, [(tx - 1.6, 0.0, kz * 0.8), (tx - 1.6, deck, kz * 0.8)], 0.08, segments=5)
    pts = [Vector((tx + 1.45, deck + 0.15, 0)), Vector((tx + 2.6, deck - 0.6, 0)), Vector((tx + 4.2, deck - 2.3, 0)),
           Vector((tx + 5.8, deck - 3.6, 0)), Vector((tx + 7.2, 0.45, 0)), Vector((tx + 7.5, 0.4, 0))]
    m.add("Escorregador", SKY, shape_ribbon, None, points=[tuple(p) for p in pts], widths=[2.0] * 6, thick=0.28, segments=8)
    for kz in (-1, 1):
        tube(m, "Escorregador", SKY, [tuple(p + Vector((0, 0.35, kz * 1.02))) for p in pts], 0.12, segments=5)
    # os balanços: os postes vermelhos (no lugar dos postes em blocos: as Hitboxes), a barra, as correntes e os assentos
    for dx in (6.0, 9.5):
        for kz in (-1, 1):
            m.cylinder("Poste", lp.rgb(255, 90, 80), 5.2, 0.16, pos=(dx, 2.6, kz * 2.6), segments=8, material="Metal")
            m.cylinder("Poste", lp.rgb(210, 210, 215), 0.3, 0.22, pos=(dx, 0.15, kz * 2.6), segments=8)
        tube(m, "Balanco", lp.rgb(255, 90, 80), [(dx, 5.35, -2.8), (dx, 5.35, 2.8)], 0.17, segments=8, material="Metal")
        for kz in (-1, 1):
            m.sphere("Balanco", YELLOW, 0.24, pos=(dx, 5.35, kz * 2.8), segments=6, rings=4)
        for kx in (-1, 1):
            tube(m, "Balanco", lp.rgb(80, 80, 86), [(dx + kx * 0.55, 5.2, 0), (dx + kx * 0.6, 1.45, 0)], 0.05, segments=4)
        rbox(m, "Balanco", YELLOW, (1.4, 0.2, 0.7), (dx, 1.3, 0), bevel=0.08)
    return m


def passarela():
    m = model("Passarela", view=(1.0, 0.6, -0.6))
    w, thick, length = st.BOARDWALK
    half = length / 2
    for x in (-1.6, 1.6):
        rbox(m, "Viga", WOOD_DARK, (0.45, 0.56, length - 0.4), (x, 0.28, 0), bevel=0.08)
    n = int(length / 1.0)
    plank = length / n
    for i in range(n):
        z = -half + plank * (i + 0.5)
        rbox(m, "Tabua", lp.rgb(186, 136, 88) if i % 2 == 0 else lp.rgb(166, 118, 74), (w, 0.28, plank - 0.08),
             (0, thick - 0.14, z))
    rail = length - 6
    for k in (-1, 1):
        x = k * 2.45
        for t in (0.06, 0.5, 0.94):
            z = -half + length * t
            rbox(m, "Corrimao", WHITE, (0.36, 1.6, 0.36), (x, 1.1, z), bevel=0.06)
            m.sphere("Corrimao", lp.rgb(236, 236, 230), 0.22, pos=(x, 1.95, z), segments=6, rings=4)
        for y, r in ((1.8, 0.14), (1.15, 0.08)):
            tube(m, "Corrimao", WHITE, [(x, y, -rail / 2), (x, y, rail / 2)], r, segments=6)
    return m


def build():
    return [farol(), caixa_dagua(), casinha("CasaVila1", dome=False), casinha("CasaVila2", dome=True), muro(), carrossel(),
            palmeira(), balaustrada(), topiaria_bola(), topiaria_torre(), portao(), chafariz(), cobertura(), cerca(), parquinho(),
            passarela()]


if __name__ == "__main__":
    lp.run(build)
