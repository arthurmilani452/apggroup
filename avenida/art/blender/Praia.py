"""Praia caprichada (fase 3, Task 15), no lugar dos objetos em blocos da Praia (world.biome_praia e props.py): cada um no frame
da âncora da versão em blocos de hoje (chão em y = 0, centro em x = z = 0, a Pivot na origem), com as medidas de
avenida/builder/beach.py. Desenho animado: formas redondas, cantos chanfrados e cores fortes, nada de caixa em cima de caixa.
  TorreSalvaVidas: a torre do salva-vidas: 4 pernas brancas com faixa vermelha e sapata, vigas e o posto de madeira com
    guarda-corpo, a cabine vermelha com o janelão para o mar (-Z), as escotilhas dos lados, a porta amarela atrás, o
    telhado branco redondo com beiral vermelho e bola, a escada atrás (+Z), a boia e a placa da cruz no guarda-corpo, e a
    bandeira amarela num mastro na quina de trás
  QuiosquePraia: o quiosque de praia: base, postes de madeira nas quinas, as paredes coloridas (Parede, que a âncora
    repinta), faixas brancas, o balcão (Balcao) na frente (-Z) com o coco e as garrafas, o toldo listrado com a franja
    de ondinhas, as escotilhas dos lados, a porta de arco atrás e o telhado de palha de verdade (três saias de palha com a
    franja em ondas e o topete), e as três pranchas fincadas na areia
  GuardaSol: o guarda-sol: 8 gomos (Gomo, que a âncora repinta, e Listra branca) em cúpula com a borda caída entre as
    varetas, a ponteira, as varetas com as pontinhas e o pau
  CadeiraPraia: a espreguiçadeira: armação de tubo branco, a lona (Lona, que a âncora repinta) do assento e do encosto
    com listras brancas e o travesseiro; a cabeceira (Encosto) para +Z
  CasteloAreia: o castelo de areia: o monte, quatro torres redondas com ameias, as muralhas, a torre do meio com o
    telhado em cone, a porta, a bandeirinha vermelha, duas conchas e uma estrela-do-mar
  RedeVolei: a rede de vôlei: os postes brancos com faixas vermelhas, a rede de cordas escuras com as fitas brancas e a
    bola de praia de gomos na areia
  PlantaPraia: a planta da areia: o tufo de folhas compridas (Folha, que a âncora repinta) e duas flores de 5 pétalas
    (Flor, que a âncora repinta) com o miolo

Rodar: python3 avenida/art/blender/build_all.py Praia"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Matrix, Vector  # noqa: E402

import beach  # noqa: E402

SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: palha, gomos, bolas e tubos redondos com poucos triângulos

WHITE = lp.rgb(248, 248, 250)
RED = lp.rgb(232, 56, 60)
YELLOW = lp.rgb(255, 204, 40)
BLUE = lp.rgb(40, 110, 220)
GLASS = lp.rgb(150, 214, 245)
WOOD = lp.rgb(204, 150, 96)
WOOD_DARK = lp.rgb(150, 100, 62)
WOOD_LIGHT = lp.rgb(222, 176, 118)
TEAL = lp.rgb(46, 214, 200)  # a cor da zona da Praia (o toldo, como o de blocos)
PINK = lp.rgb(255, 111, 181)
CREAM = lp.rgb(244, 236, 216)
STRAW = lp.rgb(230, 190, 112)
STRAW_LIGHT = lp.rgb(244, 210, 140)
STRAW_DARK = lp.rgb(204, 160, 86)
INSIDE = lp.rgb(96, 66, 48)  # o escuro de dentro do quiosque
SAND = lp.rgb(236, 206, 140)
SAND_DARK = lp.rgb(212, 176, 112)
SAND_SHADE = lp.rgb(168, 128, 80)
CORAL = lp.rgb(255, 150, 60)
SHELL = lp.rgb(255, 176, 196)
NET = lp.rgb(40, 44, 58)
LEAF = lp.rgb(70, 150, 60)  # a cor da âncora repinta (decor.LEAF)
STEM = lp.rgb(52, 124, 62)
FLOWER = lp.rgb(255, 140, 180)  # a cor da âncora repinta (as flores da areia de hoje)
POLLEN = lp.rgb(255, 176, 40)


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, pts, r, segments=6):
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments)


def model(name, view):
    m = lp.Model(name, limit=beach.MODELS[name]["tris"], view=view, sharp=SHARP)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------

def squircle(half, k, n, e=4.0):
    """O ponto k de n do quadrado de cantos redondos (superelipse de expoente e) de meia largura half, no plano XZ."""
    t = 2 * math.pi * k / n
    c, s = math.cos(t), math.sin(t)
    return half * math.copysign(abs(c) ** (2 / e), c), half * math.copysign(abs(s) ** (2 / e), s)


def shape_skirt(bm, half0, half1, h, waves=0, scallop=0.0, bulge=0.0, n=48, e=4.0, under=0.35):
    """Saia: tronco de quadrado de cantos redondos (meia largura half0 em y = 0, half1 em y = h), estufado `bulge` no meio;
    com waves, a borda de baixo faz `waves` ondas de `scallop` para baixo (a franja da palha). Embaixo, um cone raso para
    dentro (sobe under * h no meio); em cima, a tampa."""
    def ring(half, y, wavy):
        out = []
        for k in range(n):
            x, z = squircle(half, k, n, e)
            dy = -scallop * abs(math.sin(waves * math.pi * k / n)) ** 0.6 if wavy else 0.0
            out.append(bm.verts.new((x, y + dy, z)))
        return out

    rings = [ring(half0, 0.0, waves > 0)]
    if bulge:
        rings.append(ring((half0 + half1) / 2 + bulge, h * 0.5, False))
    rings.append(ring(half1, h, False))
    for a, c in zip(rings, rings[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    mid = bm.verts.new((0.0, h * under, 0.0))
    for k in range(n):
        bm.faces.new((rings[0][(k + 1) % n], rings[0][k], mid))
    bm.faces.new(rings[-1])


def shape_gore(bm, radius, a0, a1, apex, drop, sag, thick, nt=4, nu=3):
    """Gomo de guarda-sol (fechado, com espessura): do ápice (0, apex, 0) até a borda no raio `radius`, entre os ângulos
    a0 e a1 (radianos, no plano XZ). A cúpula desce `drop` até a borda e o pano cai `sag` entre as varetas (a borda faz
    ondinhas vista de cima e de lado)."""
    def pt(t, u, below):
        a = a0 + (a1 - a0) * u
        bend = math.sin(math.pi * u)
        r = radius * t * (1 - 0.07 * bend * t)
        y = apex - drop * t ** 1.6 - sag * bend * t ** 2.5 - (thick if below else 0.0)
        return (r * math.cos(a), y, r * math.sin(a))

    top_apex = bm.verts.new((0.0, apex, 0.0))
    bot_apex = bm.verts.new((0.0, apex - thick, 0.0))
    top = [[bm.verts.new(pt(i / nt, j / nu, False)) for j in range(nu + 1)] for i in range(1, nt + 1)]
    bot = [[bm.verts.new(pt(i / nt, j / nu, True)) for j in range(nu + 1)] for i in range(1, nt + 1)]
    for j in range(nu):
        bm.faces.new((top_apex, top[0][j], top[0][j + 1]))
        bm.faces.new((bot_apex, bot[0][j + 1], bot[0][j]))
    for i in range(nt - 1):
        for j in range(nu):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))
    for j in range(nu):  # a borda
        bm.faces.new((top[-1][j], bot[-1][j], bot[-1][j + 1], top[-1][j + 1]))
    for j in (0, nu):  # os dois lados ao longo das varetas
        side = [top_apex] + [top[i][j] for i in range(nt)] + [bot[i][j] for i in reversed(range(nt))] + [bot_apex]
        bm.faces.new(side if j == 0 else list(reversed(side)))


def shape_wedge(bm, radius, a0, a1, rings=6, cols=3):
    """Gomo de bola (fechado): a fatia da esfera de raio `radius` entre os meridianos a0 e a1 (radianos, em volta do eixo Y)."""
    top, bottom = bm.verts.new((0.0, radius, 0.0)), bm.verts.new((0.0, -radius, 0.0))
    grid = []
    for i in range(1, rings):
        phi = math.pi * i / rings
        grid.append([bm.verts.new((radius * math.sin(phi) * math.cos(a0 + (a1 - a0) * j / cols), radius * math.cos(phi),
                                   radius * math.sin(phi) * math.sin(a0 + (a1 - a0) * j / cols))) for j in range(cols + 1)])
    for j in range(cols):
        bm.faces.new((top, grid[0][j + 1], grid[0][j]))
        bm.faces.new((bottom, grid[-1][j], grid[-1][j + 1]))
        for i in range(rings - 2):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    for j in (0, cols):
        side = [top] + [row[j] for row in grid] + [bottom]
        bm.faces.new(side if j == 0 else list(reversed(side)))


def shape_ribbon(bm, points, widths, thick, up=(0, 1, 0), segments=6):
    """Folha (fita grossa e redonda): elipse de largura widths[i] e espessura thick ao longo dos pontos, com a face larga
    virada para `up`, as duas pontas fechadas."""
    pts = [Vector(p) for p in points]
    upv = Vector(up)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(upv).normalized()
        nrm = side.cross(t).normalized()
        w = max(widths[i], 0.01) / 2
        rings.append([bm.verts.new(p + w * math.cos(2 * math.pi * k / segments) * side
                                   + thick / 2 * math.sin(2 * math.pi * k / segments) * nrm) for k in range(segments)])
    for a, c in zip(rings, rings[1:]):
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def arch_outline(w, h, steps=3):
    """Contorno de arco (porta): retângulo w x h com o pé em y = 0 e o alto em meia-volta."""
    r = w / 2
    return lp.rounded_outline([(-r, 0.0), (r, 0.0), (r, h), (-r, h)], [0.0, 0.0, r * 0.98, r * 0.98], steps=steps)


def star_outline(r_out, r_in, n=5):
    return [((r_out if k % 2 == 0 else r_in) * math.cos(math.pi / 2 + math.pi * k / n),
             (r_out if k % 2 == 0 else r_in) * math.sin(math.pi / 2 + math.pi * k / n)) for k in range(2 * n)]


def half_disc(r, steps=6):
    """Meia lua para baixo (a franja do toldo): pontos (x, y) do meio círculo de baixo, de raio r."""
    return [(r * math.cos(math.pi + math.pi * k / steps), r * math.sin(math.pi + math.pi * k / steps)) for k in range(steps + 1)]


def life_ring(m, pos, rot, radius=0.36, tube_r=0.11):
    """Boia salva-vidas vermelha com 4 faixas brancas (como a do barco de pesca)."""
    m.torus("Boia", RED, radius, tube_r, pos=pos, rot=rot, segments=12, tube_segments=5)
    M = at(pos, rot)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c = M @ Vector((radius * math.cos(a), 0, radius * math.sin(a)))
        d = (M.to_3x3() @ Vector((-math.sin(a), 0, math.cos(a)))).normalized()
        tube(m, "Boia", WHITE, [c - d * 0.08, c + d * 0.08], tube_r + 0.02, segments=5)


# ---------------------------------------------------------------------------
# torre do salva-vidas
# ---------------------------------------------------------------------------

def torre():
    m = model("TorreSalvaVidas", view=(1.0, 0.45, -1.35))
    m.separate("Escada")  # a escada não colide: peça só dela
    m.separate("Janela")  # o janelão da frente (o salva-vidas olha o mar por ele) é uma peça só dele
    leg, _, top = beach.TOWER_LEG  # pernas em (+-2, +-2), o posto em cima delas (y = 6)
    deck_h, half = 0.42, 2.9
    floor = top + deck_h
    # cabine vermelha um pouco para trás: na frente sobra a varanda onde o salva-vidas fica olhando o mar
    cz, cw, ch = 0.35, 3.8, 2.9
    front = cz - cw / 2
    rbox(m, "Cabine", RED, (cw, ch, cw), (0, floor + ch / 2, cz), bevel=0.3, segments=2)
    # telhado branco redondo, beiral vermelho e a bola no alto
    roof = floor + ch
    m.add("Telhado", WHITE, shape_skirt, at((0, roof - 0.1, cz)), half0=2.75, half1=0.32, h=1.75, bulge=0.12, n=32, under=0.1)
    m.add("Beiral", RED, shape_skirt, at((0, roof - 0.22, cz)), half0=2.86, half1=2.66, h=0.3, n=32, under=0.0)
    m.sphere("Beiral", RED, 0.32, pos=(0, roof + 1.72, cz), segments=10, rings=6)
    for y in (floor + 0.12, floor + ch - 0.12):
        rbox(m, "Moldura", WHITE, (cw + 0.12, 0.22, cw + 0.12), (0, y, cz), bevel=0.08)
    # o janelão para o mar, com moldura e peitoril
    wy = floor + 1.55
    rbox(m, "Janela", GLASS, (2.5, 1.15, 0.1), (0, wy, front - 0.02), bevel=0.04)
    frame = lp.rounded_outline([(-1.35, -0.68), (1.35, -0.68), (1.35, 0.68), (-1.35, 0.68)], 0.22, steps=1)
    m.loop("Moldura", WHITE, [(x, wy + y, front - 0.06) for x, y in frame], 0.1, normal=(0, 0, 1), segments=5)
    rbox(m, "Moldura", WHITE, (2.9, 0.14, 0.4), (0, wy - 0.78, front - 0.12), bevel=0.05)
    # escotilhas dos lados e a porta amarela atrás
    for k in (-1, 1):
        m.cylinder("Escotilha", GLASS, 0.1, 0.42, pos=(k * (cw / 2 + 0.03), wy + 0.1, cz), axis="X", segments=12)
        m.torus("Moldura", WHITE, 0.44, 0.08, pos=(k * (cw / 2 + 0.05), wy + 0.1, cz), rot=(0, 0, 90), segments=10, tube_segments=4)
    rbox(m, "Porta", YELLOW, (1.15, 2.05, 0.12), (0, floor + 1.1, cz + cw / 2 + 0.03), bevel=0.06)
    m.sphere("Porta", WOOD_DARK, 0.09, pos=(0.38, floor + 1.05, cz + cw / 2 + 0.12), segments=6, rings=4)
    for kx in (-1, 1):
        for kz in (-1, 1):
            x, z = kx * leg, kz * leg
            m.cylinder("Perna", WHITE, top - 0.2, 0.24, pos=(x, 0.2 + (top - 0.2) / 2, z), segments=8, bevel=0.04)
            m.cylinder("Sapata", WOOD_DARK, 0.3, 0.34, pos=(x, 0.15, z), segments=8)
            m.cylinder("Faixa", RED, 0.35, 0.29, pos=(x, 2.2, z), segments=8)
    for k in (-1, 1):  # vigas embaixo do posto (acima da cabeça de quem passa)
        rbox(m, "Viga", WOOD_DARK, (2 * leg + 0.5, 0.34, 0.3), (0, top - 0.17, k * leg), bevel=0.08)
        rbox(m, "Viga", WOOD_DARK, (0.3, 0.34, 2 * leg + 0.5), (k * leg, top - 0.17, 0), bevel=0.08)
    rbox(m, "Deck", WOOD, (2 * half, deck_h, 2 * half), (0, top + deck_h / 2, 0), bevel=0.14, segments=2)
    # guarda-corpo branco em volta do posto, aberto atrás (onde a escada chega); o poste da quina de trás é o mastro
    rail = lp.rounded_outline([(0.85, 2.72), (2.72, 2.72), (2.72, -2.72), (-2.72, -2.72), (-2.72, 2.72), (-0.85, 2.72)],
                              [0, 0.45, 0.45, 0.45, 0.45, 0], steps=2)
    for y, r in ((floor + 1.15, 0.09), (floor + 0.6, 0.065)):
        tube(m, "Grade", WHITE, [(x, y, z) for x, z in rail], r, segments=5)
    corner = 2.72 - 0.45 * (1 - math.sqrt(0.5))  # o meio do canto redondo do guarda-corpo
    for x, z in ((-corner, -corner), (corner, -corner), (-corner, corner), (0, -2.72), (2.72, 0), (-2.72, 0), (0.85, 2.72), (-0.85, 2.72)):
        m.cylinder("Grade", WHITE, 1.2, 0.08, pos=(x, floor + 0.6, z), segments=6)
    mast_h = 13.3 - floor
    m.cylinder("Mastro", WHITE, mast_h, 0.08, pos=(corner, floor + mast_h / 2, corner), segments=6)
    m.prism("Bandeira", YELLOW, [(0.0, 0.0), (1.45, -0.42), (0.0, -0.85)], 0.06, pos=(corner, 13.25, corner), plane="ZY")
    m.sphere("Mastro", RED, 0.13, pos=(corner, 13.33, corner), segments=8, rings=4)
    # escada atrás (+Z): do chão até o posto, com o corrimão passando do piso
    foot, head = (0.0, 3.75), (floor + 0.95, 2.85)
    for k in (-1, 1):
        tube(m, "Escada", WOOD_LIGHT, [(k * 0.62, foot[0], foot[1]), (k * 0.62, head[0], head[1])], 0.1, segments=6)
    for i in range(8):
        y = 0.55 + i * 0.8
        z = foot[1] + (head[1] - foot[1]) * (y - foot[0]) / (head[0] - foot[0])
        tube(m, "Escada", WOOD_LIGHT, [(-0.62, y, z), (0.62, y, z)], 0.07, segments=5)
    # na frente: a boia e a placa da cruz no guarda-corpo
    life_ring(m, (1.55, floor + 0.75, -2.84), (90, 0, 0))
    m.cylinder("Placa", WHITE, 0.08, 0.42, pos=(-1.35, floor + 0.85, -2.82), axis="Z", segments=12)
    rbox(m, "Cruz", RED, (0.5, 0.15, 0.06), (-1.35, floor + 0.85, -2.88))
    rbox(m, "Cruz", RED, (0.15, 0.5, 0.06), (-1.35, floor + 0.85, -2.88))
    return m


# ---------------------------------------------------------------------------
# quiosque de praia
# ---------------------------------------------------------------------------

def quiosque():
    m = model("QuiosquePraia", view=(0.9, 0.5, -1.3))
    for label in ("Toldo", "Prancha"):  # não colidem: peças só delas
        m.separate(label)
    half = beach.HUT_BODY[0] / 2  # o corpo de 10 x 6 x 10 é a Hitbox
    # base e paredes de quadrado redondo (superelipse), as paredes afinando um pouco para cima e estufadas no meio
    m.add("Base", CREAM, shape_skirt, at((0, 0, 0)), half0=half, half1=half - 0.15, h=0.5, n=40, e=5.0, under=0.0)
    m.add("Parede", lp.rgb(255, 170, 200), shape_skirt, at((0, 0.45, 0)), half0=half - 0.25, half1=half - 0.5, h=5.55,
          bulge=0.08, n=40, e=5.0, under=0.0)
    post = 4.3  # os postes de madeira nas quinas redondas
    for kx in (-1, 1):
        for kz in (-1, 1):
            m.cylinder("Poste", WOOD, 5.6, 0.38, pos=(kx * post, 0.5 + 2.8, kz * post), segments=8)
    face = 4.62  # onde fica a parede (do meio dela) na altura do balcão e das escotilhas
    front = -face
    # o vão do balcão (o escuro de dentro), a moldura e o balcão de madeira com o coco e as garrafas
    rbox(m, "Vao", INSIDE, (6.0, 2.3, 0.1), (0, 3.95, front - 0.03), bevel=0.04)
    frame = lp.rounded_outline([(-3.1, -1.25), (3.1, -1.25), (3.1, 1.25), (-3.1, 1.25)], 0.3, steps=2)
    m.loop("Moldura", WOOD, [(x, 3.95 + y, front - 0.08) for x, y in frame], 0.13, normal=(0, 0, 1), segments=5)
    counter_z = front - 0.35
    rbox(m, "Balcao", WOOD_LIGHT, (6.6, 0.28, 0.9), (0, 2.6, counter_z), bevel=0.1)
    m.blob("Coco", lp.rgb(130, 86, 52), 0.28, pos=(1.9, 3.02, counter_z), subdivisions=1)
    tube(m, "Coco", PINK, [(1.95, 3.2, counter_z), (2.1, 3.6, counter_z - 0.1)], 0.04, segments=4)
    for k, c in enumerate((TEAL, YELLOW)):
        m.cylinder("Garrafa", c, 0.5, 0.13, pos=(-2.2 + 0.4 * k, 3.0, counter_z), segments=8)
        m.cylinder("Garrafa", WHITE, 0.12, 0.08, pos=(-2.2 + 0.4 * k, 3.31, counter_z), segments=6)
    # o toldo listrado inclinado para a frente, com a franja de ondinhas
    n, aw = 6, 7.8
    sw = aw / n
    z0, y0, z1, y1 = front - 0.05, 5.75, front - 2.9, 4.8
    run = math.hypot(z1 - z0, y1 - y0)
    tilt = -math.degrees(math.atan2(y0 - y1, z0 - z1))
    for k in range(n):
        x = -aw / 2 + sw * (k + 0.5)
        c, c2 = (TEAL, WHITE) if k % 2 == 0 else (WHITE, TEAL)
        rbox(m, "Toldo", c, (sw + 0.01, 0.12, run), (x, (y0 + y1) / 2, (z0 + z1) / 2), rot=(tilt, 0, 0), bevel=0.04)
        m.prism("Toldo", c2, half_disc(sw / 2 - 0.02), 0.1, pos=(x, y1 - 0.02, z1 - 0.02), plane="XY")
    # escotilhas dos lados e a porta de arco atrás
    for k in (-1, 1):
        m.cylinder("Janela", GLASS, 0.1, 0.7, pos=(k * (face + 0.03), 3.7, 0.6), axis="X", segments=14)
        m.torus("Moldura", WHITE, 0.72, 0.11, pos=(k * (face + 0.06), 3.7, 0.6), rot=(0, 0, 90), segments=12, tube_segments=4)
    m.prism("Porta", WOOD_DARK, arch_outline(2.2, 3.4), 0.12, pos=(0, 0.5, face + 0.04), plane="XY")
    m.sphere("Porta", YELLOW, 0.11, pos=(0.7, 2.0, face + 0.14), segments=6, rings=4)
    # o telhado de palha: três saias com a franja em ondas e o topete
    m.add("Palha", STRAW, shape_skirt, at((0, 5.9, 0)), half0=6.55, half1=4.5, h=1.55, waves=24, scallop=0.35, bulge=0.15, n=72)
    m.add("Palha", STRAW_LIGHT, shape_skirt, at((0, 7.1, 0)), half0=4.85, half1=2.9, h=1.4, waves=18, scallop=0.3, n=54)
    m.add("Palha", STRAW, shape_skirt, at((0, 8.2, 0)), half0=3.15, half1=0.5, h=1.3, waves=12, scallop=0.25, n=36)
    m.blob("Palha", STRAW_DARK, 0.5, pos=(0, 9.6, 0), scale=(1, 0.8, 1), subdivisions=1)
    # as pranchas fincadas na areia, do lado do balcão (+X), como as de blocos
    for k, c in enumerate((TEAL, PINK, YELLOW)):
        m.sphere("Prancha", c, 1.0, pos=(6.0 + k * 0.9, 2.6, front - 1.3 - 0.4 * k), rot=(4 - 4 * k, 8 * (k - 1), 3 * (k - 1)),
                 scale=(0.42, 2.75, 0.14), segments=8, rings=7)
    return m


# ---------------------------------------------------------------------------
# guarda-sol
# ---------------------------------------------------------------------------

def guarda_sol():
    m = model("GuardaSol", view=(1.0, 0.55, -1.2))
    R, apex, drop, sag = 4.0, 7.15, 1.1, 0.2
    n = 8
    for k in range(n):
        label, color = ("Gomo", PINK) if k % 2 == 0 else ("Listra", WHITE)
        m.add(label, color, shape_gore, None, radius=R, a0=2 * math.pi * k / n, a1=2 * math.pi * (k + 1) / n, apex=apex,
              drop=drop, sag=sag, thick=0.07)
    m.cylinder("Pau", WOOD_LIGHT, 7.15, 0.2, pos=(0, 7.0 - 7.15 / 2, 0), segments=8)
    m.cylinder("Pau", WOOD_LIGHT, 0.25, 0.3, pos=(0, 5.7, 0), segments=8, bevel=0.04)
    rim = apex - drop
    for k in range(n):
        a = 2 * math.pi * k / n
        tip = (R * 0.985 * math.cos(a), rim - 0.07, R * 0.985 * math.sin(a))
        tube(m, "Vareta", WHITE, [(0, 5.7, 0), tip], 0.045, segments=4)
        m.sphere("Ponta", WHITE, 0.1, pos=tip, segments=6, rings=3)
    m.sphere("Ponta", WHITE, 0.24, pos=(0, apex + 0.12, 0), segments=8, rings=5)
    return m


# ---------------------------------------------------------------------------
# espreguiçadeira
# ---------------------------------------------------------------------------

def cadeira():
    m = model("CadeiraPraia", view=(1.0, 0.7, -0.9))
    m.separate("Encosto")  # o encosto (a cabeceira, +Z) é uma peça só dele
    x, r = 0.78, 0.07
    foot, bend, top = (0.5, -2.15), (0.56, 0.85), (2.15, 2.25)  # (y, z) da armação: o pé, a dobra e o alto do encosto
    for k in (-1, 1):
        tube(m, "Armacao", WHITE, [(k * x, foot[0], foot[1]), (k * x, bend[0], bend[1])], r)
        tube(m, "Encosto", WHITE, [(k * x, bend[0], bend[1]), (k * x, top[0], top[1])], r)
        for z, y in ((-1.85, foot[0] + 0.01), (0.55, bend[0] - 0.01)):  # os pés
            tube(m, "Armacao", WHITE, [(k * x, y, z), (k * (x + 0.06), 0.1, z)], 0.06, segments=5)
            m.sphere("Armacao", WHITE, 0.1, pos=(k * (x + 0.06), 0.1, z), segments=6, rings=4)
    tube(m, "Armacao", WHITE, [(-x, foot[0], foot[1]), (x, foot[0], foot[1])], r)
    tube(m, "Encosto", WHITE, [(-x, top[0], top[1]), (x, top[0], top[1])], r)
    # a lona do assento e do encosto, com listras brancas
    seat_z, seat_l = (foot[1] + bend[1]) / 2, bend[1] - foot[1] - 0.1
    seat_y = (foot[0] + bend[0]) / 2 + 0.05
    seat_tilt = -math.degrees(math.atan2(bend[0] - foot[0], bend[1] - foot[1]))
    rbox(m, "Lona", PINK, (2 * x - 0.06, 0.1, seat_l), (0, seat_y, seat_z), rot=(seat_tilt, 0, 0), bevel=0.04)
    back_l = math.hypot(top[0] - bend[0], top[1] - bend[1]) - 0.12
    back_tilt = -math.degrees(math.atan2(top[0] - bend[0], top[1] - bend[1]))
    back_c = ((bend[0] + top[0]) / 2 + 0.04, (bend[1] + top[1]) / 2 - 0.03)
    rbox(m, "Lona", PINK, (2 * x - 0.06, 0.1, back_l), (0, back_c[0], back_c[1]), rot=(back_tilt, 0, 0), bevel=0.04)
    for z in (-1.6, -0.75, 0.1):
        rbox(m, "Listra", WHITE, (2 * x - 0.08, 0.03, 0.26), (0, seat_y + 0.055 + (z - seat_z) * math.tan(math.radians(-seat_tilt)), z),
             rot=(seat_tilt, 0, 0))
    a = math.radians(-back_tilt)
    normal = Vector((0, math.cos(a), -math.sin(a)))
    along = Vector((0, math.sin(a), math.cos(a)))
    c = Vector((0, back_c[0], back_c[1]))
    for t in (-0.45, 0.25):
        rbox(m, "Listra", WHITE, (2 * x - 0.08, 0.03, 0.26), tuple(c + along * t + normal * 0.055), rot=(back_tilt, 0, 0))
    rbox(m, "Travesseiro", WHITE, (1.15, 0.24, 0.55), tuple(c + along * (back_l / 2 - 0.4) + normal * 0.17), rot=(back_tilt, 0, 0),
         bevel=0.11, segments=2)
    return m


# ---------------------------------------------------------------------------
# castelo de areia
# ---------------------------------------------------------------------------

def castelo():
    m = model("CasteloAreia", view=(1.0, 0.7, -1.3))
    m.blob("Monte", SAND, 2.0, pos=(0, 0, 0), scale=(1, 0.22, 1), subdivisions=2, lumps=0.04, seed=3, floor=0.0)
    corner = 1.3
    tower = [(0.6, 0.1), (0.52, 1.45), (0.6, 1.52), (0.6, 1.62), (0.0, 1.62)]
    for kx in (-1, 1):  # quatro torres redondas de balde com o chapéu de cone
        for kz in (-1, 1):
            cx, cz = kx * corner, kz * corner
            m.lathe("Torre", SAND, tower, pos=(cx, 0, cz), segments=10)
            m.cylinder("Telhado", SAND_DARK, 0.72, 0.62, radius2=0.03, pos=(cx, 1.62 + 0.36, cz), segments=10)
    for k in (-1, 1):  # as muralhas entre as torres, com 2 ameias redondas cada
        rbox(m, "Muro", SAND, (2.0, 0.8, 0.42), (0, 0.9, k * corner), bevel=0.1)
        rbox(m, "Muro", SAND, (0.42, 0.8, 2.0), (k * corner, 0.9, 0), bevel=0.1)
        for j in (-1, 1):
            m.blob("Ameia", SAND_DARK, 0.17, pos=(j * 0.45, 1.36, k * corner), scale=(1, 0.85, 1), subdivisions=1)
            m.blob("Ameia", SAND_DARK, 0.17, pos=(k * corner, 1.36, j * 0.45), scale=(1, 0.85, 1), subdivisions=1)
    # a torre do meio com o telhado em cone, a porta e a bandeirinha
    keep = [(0.95, 0.2), (0.86, 1.95), (0.96, 2.05), (0.96, 2.2), (0.0, 2.2)]
    m.lathe("Torre", SAND, keep, segments=12)
    m.cylinder("Telhado", SAND_DARK, 0.85, 0.88, radius2=0.03, pos=(0, 2.2 + 0.425, 0), segments=12)
    m.prism("Porta", SAND_SHADE, arch_outline(0.62, 0.8), 0.14, pos=(0, 0.4, -0.92), plane="XY")
    m.cylinder("Mastro", WOOD_DARK, 0.75, 0.035, pos=(0, 2.9 + 0.375, 0), segments=5)
    m.prism("Bandeira", lp.rgb(255, 90, 80), [(0.0, 0.0), (0.55, -0.18), (0.0, -0.38)], 0.05, pos=(0.02, 3.6, 0), plane="XY")
    # enfeites na areia: duas conchas e uma estrela-do-mar
    for x, z, s in ((1.2, -1.75, 0.2), (-1.65, 0.95, 0.17)):
        m.blob("Concha", SHELL, s, pos=(x, 0.18, z), scale=(1, 0.45, 0.85), subdivisions=1)
    m.prism("Estrela", CORAL, star_outline(0.32, 0.14), 0.09, pos=(-0.95, 0.24, -1.72), rot=(-12, 18, 0), plane="XZ")
    return m


# ---------------------------------------------------------------------------
# rede de vôlei
# ---------------------------------------------------------------------------

def rede():
    m = model("RedeVolei", view=(1.0, 0.45, -0.6))
    for label in ("Rede", "Bola"):  # não colidem: peças só delas
        m.separate(label)
    zp, _, hp = beach.NET_POST  # postes em z = +-5, 4,8 de altura
    r = 0.19
    for k in (-1, 1):
        z = k * zp
        m.cylinder("Poste", WHITE, hp + 0.05, r, pos=(0, (hp - 0.05) / 2, z), segments=8)
        m.sphere("Poste", WHITE, 0.23, pos=(0, hp, z), segments=8, rings=5)
        m.cylinder("Base", SAND_DARK, 0.16, 0.3, pos=(0, 0.08, z), segments=8, bevel=0.04)
        for y in (1.1, 2.2):
            m.cylinder("Faixa", RED, 0.3, r + 0.025, pos=(0, y, z), segments=8)
    # a rede: cordas escuras em grade entre as fitas brancas de cima e de baixo
    inner = zp - r
    y_lo, y_hi = 2.95, 4.42
    rbox(m, "Rede", WHITE, (0.07, 0.3, 2 * inner + 0.02), (0, y_hi + 0.06, 0), bevel=0.02)
    rbox(m, "Rede", WHITE, (0.06, 0.14, 2 * inner + 0.02), (0, y_lo - 0.02, 0), bevel=0.02)
    for y in (3.3, 3.65, 4.0):
        tube(m, "Rede", NET, [(0, y, -inner), (0, y, inner)], 0.03, segments=4)
    nz = 16
    for j in range(nz):
        z = -inner + 0.3 + (2 * inner - 0.6) * j / (nz - 1)
        tube(m, "Rede", NET, [(0, y_lo + 0.05, z), (0, y_hi - 0.05, z)], 0.028, segments=4)
    # a bola de praia de gomos
    bx, by, bz, bd = beach.BALL
    for k, c in enumerate((YELLOW, WHITE, BLUE, WHITE, RED, WHITE)):
        m.add("Bola", c, shape_wedge, at((bx, by, bz), (12, 30, 8)), radius=bd / 2, a0=math.pi * k / 3, a1=math.pi * (k + 1) / 3)
    return m


# ---------------------------------------------------------------------------
# planta da areia
# ---------------------------------------------------------------------------

def planta():
    m = model("PlantaPraia", view=(1.0, 0.8, -1.1))
    m.blob("Folha", LEAF, 0.3, pos=(0, 0.04, 0), scale=(1, 0.6, 1), subdivisions=1, floor=0.0)
    for k in range(7):
        a = math.radians(k * 360 / 7 + 10 * (k % 2))
        d = Vector((math.cos(a), 0, math.sin(a)))
        tall = 0.18 if k % 2 else 0.0
        pts = [d * 0.06 + Vector((0, 0.12, 0)), d * 0.28 + Vector((0, 0.42 + tall, 0)), d * 0.5 + Vector((0, 0.56 + tall, 0)),
               d * 0.66 + Vector((0, 0.44 + tall * 0.6, 0))]
        m.add("Folha", LEAF, shape_ribbon, None, points=pts, widths=[0.12, 0.21, 0.16, 0.02], thick=0.06)
    # duas flores de 5 pétalas nos cabinhos
    for head, lean in (((0.2, 0.9, -0.1), (-24, 0, -18)), ((-0.17, 0.98, 0.14), (20, 0, 16))):
        tube(m, "Caule", STEM, [(0, 0.3, 0), (head[0] * 0.4, 0.65, head[2] * 0.4), head], 0.04, segments=5)
        F = at(head, lean)
        for k in range(5):
            P = F @ Matrix.Rotation(math.radians(72 * k), 4, "Y") @ at((0, 0.02, 0.15), (-14, 0, 0))
            m.add("Flor", FLOWER, lp.shape_sphere, P, radius=0.17, segments=6, rings=4, scale=(0.62, 0.3, 1.0))
        m.add("Miolo", POLLEN, lp.shape_sphere, F @ at((0, 0.06, 0)), radius=0.09, segments=6, rings=4)
    return m


def build():
    return [torre(), quiosque(), guarda_sol(), cadeira(), castelo(), rede(), planta()]


if __name__ == "__main__":
    lp.run(build)
