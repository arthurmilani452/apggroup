"""A estante de troféus da base (Config.Trophies; as contas no Shared/TrophyRules): cinco prateleiras de gambiarra, uma por zona, que viram chiques.

Um modelo só, no chão (Pivot no meio, a frente para +Z, a rua). O PlotBuilder tira os rótulos que não valem na hora:
  Pobre1..5    a prateleira enquanto falta troféu: caixote de feira em cima de tijolo baiano, prancha velha com remendo, telha de zinco enferrujada,
               porta velha deitada com fio pendurado, isopor "de mármore" riscado de canetinha. O fundo é papelão com fita;
  Rico1..5     a mesma prateleira completa: toalha xadrez de boteco, prancha nova, para-choque de caminhão, neon da cidade, mármore com ouro.
               O fundo é uma pintura do lugar;
  Enfeite1..5  o que a zona completa põe em volta: a pipa, o guarda-sol, o cacto de óculos, o orelhão e a coroa na quina da placa;
  Poste        os pés de bambu, cano de PVC e cabo de vassoura; com tudo completo saem e entram os de Ouro, com o Caramelo de ouro em cima;
  Base, Luz    a placa de madeira (o nome e a conta são da tela), a gambiarra de lâmpadas e a tomada cheia de plugue.
Quem começa com Perto é miúdo: some de longe (BaseNear). O tampo de cada prateleira, o degrau de trás e a largura são os de MEDIDAS, iguais aos do
Config.Trophies (tests/test_estante.py). As miniaturas são da tela (StarterPlayerScripts/TrophyShelf).

Rodar: python3 avenida/art/blender/build_all.py Estante"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402



def H(h):
    return lp.rgb(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))


NEON, METAL = dict(material="Neon"), dict(material="Metal")
W = 3.12  # meia largura útil da prateleira
TOPS = (0.62, 2.22, 3.82, 5.42, 7.02)  # o tampo de cada uma
STEP = (0.36, -0.95, -0.05)  # o degrau de trás: altura, de z a z
MEDIDAS = {"Tops": TOPS, "Step": STEP[0]}
INK, WOOD, WOOD2, BOX, TAPE = H("2B2233"), H("E0A766"), H("B97B42"), H("C99A63"), H("C9D0DA")
GOLD, GOLD2, WHITE = H("FFC53D"), H("E09A22"), H("FFFAF0")
RED, YELLOW, BLUE, GREEN, PINK, CYAN, PURPLE = H("F0503C"), H("FFD23E"), H("2F8DF0"), H("35C46A"), H("FF4FA0"), H("2BE5E0"), H("6A48D7")


def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def fundo(m, k, color, label=None):
    """O pano de fundo da prateleira: uma chapa atrás dos troféus."""
    y = TOPS[k - 1]
    m.box(label or f"Pobre{k}", color, (6.36, 1.34, 0.08), (0, y + 0.7, -0.97), bevel=0.02)


def papelao(m, k, rng):
    fundo(m, k, BOX)
    y = TOPS[k - 1]
    for x, a in ((-2.9, 38), (2.95, -40), (rng.uniform(-1, 1), rng.uniform(-8, 8))):  # a fita que segura
        m.box(f"PertoPobre{k}", TAPE, (0.7, 0.17, 0.03), (x, y + 1.18 + rng.uniform(-0.05, 0.05), -0.92), rot=(0, 0, a))


def degrau(m, k, label, color, material=""):
    y = TOPS[k - 1]
    m.box(label, color, (5.5, STEP[0], STEP[2] - STEP[1]), (0, y + STEP[0] / 2, (STEP[1] + STEP[2]) / 2), bevel=0.04, material=material)


def bairro(m, rng):
    y = TOPS[0]
    papelao(m, 1, rng)
    # o caixote de feira: ripas com vão, em cima de dois tijolos baianos (os furos à mostra)
    for z, c in ((-0.66, WOOD), (0.0, WOOD2), (0.66, WOOD)):
        m.box("Pobre1", c, (6.5, 0.13, 0.58), (rng.uniform(-0.06, 0.06), y - 0.065, z), rot=(0, rng.uniform(-0.6, 0.6), 0), bevel=0.03)
    for i, c in enumerate((WOOD, WOOD2)):
        m.box("Pobre1", c, (6.4, 0.17, 0.07), (0, y - 0.18 - 0.2 * i, 0.96), rot=(0, 0, rng.uniform(-0.8, 0.8)), bevel=0.02)
    brick, hole = H("E2703A"), H("8E3B1C")
    for x in (-2.7, 2.7):
        m.box("Pobre1", brick, (0.95, 0.5, 1.5), (x, 0.25, 0), bevel=0.04)
        for dx in (-0.27, 0, 0.27):
            for dy in (0.15, 0.36):
                m.box("PertoPobre1", hole, (0.17, 0.13, 0.03), (x + dx, dy, 0.755))
    degrau(m, 1, "Pobre1", WOOD)
    # completa: a toalha xadrez de boteco caindo na frente, em bicos
    m.box("Rico1", H("8B4A2B"), (6.6, 0.14, 2.0), (0, y - 0.07, 0), bevel=0.05)
    for x in (-2.75, 2.75):
        m.lathe("Rico1", H("8B4A2B"), [(0.0, 0), (0.34, 0), (0.18, 0.2), (0.3, 0.5), (0.0, 0.5)], (x, 0, 0.45), segments=7)
        m.box("Rico1", H("8B4A2B"), (0.4, 0.5, 0.4), (x, 0.25, -0.6))
    n = 13
    for i in range(n):
        x = -3.12 + 6.24 * (i + 0.5) / n
        c = RED if i % 2 == 0 else WHITE
        w = 6.24 / n / 2
        m.prism("Rico1", c, [(x - w, y + 0.03), (x - w, y - 0.3), (x, y - 0.46), (x + w, y - 0.3), (x + w, y + 0.03)][::-1], 0.05, (0, 0, 1.02), plane="XY")
        m.box("Rico1", c, (2 * w, 0.035, 2.0), (x, y + 0.012, 0.03))
    degrau(m, 1, "Rico1", RED)
    fundo(m, 1, H("7ED0F5"), "Rico1")  # o céu do bairro, o morro e as casinhas
    m.prism("Rico1", H("57B85C"), [(-3.1, y + 0.05), (3.1, y + 0.05), (3.1, y + 0.62), (2.2, y + 0.85), (1.2, y + 0.6), (0, y + 0.95), (-1.3, y + 0.62), (-2.4, y + 0.9), (-3.1, y + 0.6)], 0.03, (0, 0, -0.92), plane="XY")
    for x, h, c in ((-2.6, 0.95, YELLOW), (-1.9, 0.75, PINK), (-0.95, 1.0, H("FF8A3D")), (0.75, 1.05, CYAN), (1.65, 0.8, YELLOW), (2.55, 1.0, PINK)):
        m.box("Rico1", c, (0.52, h, 0.04), (x, y + h / 2, -0.9))
        m.prism("Rico1", H("A8432B"), [(x - 0.34, y + h), (x + 0.34, y + h), (x, y + h + 0.24)], 0.05, (0, 0, -0.89), plane="XY")
    # a pipa presa no poste, com a rabiola
    px, py = -4.05, 9.25
    m.prism("Enfeite1", RED, [(px, py - 0.95), (px + 0.72, py + 0.2), (px, py + 0.85)], 0.05, (0, 0, 0.7), plane="XY")
    m.prism("Enfeite1", YELLOW, [(px, py + 0.85), (px - 0.72, py + 0.2), (px, py - 0.95)], 0.05, (0, 0, 0.7), plane="XY")
    m.tube("PertoEnfeite1", WOOD2, [(px, py - 0.95, 0.74), (px, py + 0.85, 0.74)], 0.03, segments=4, cap_rings=1)
    m.tube("PertoEnfeite1", WOOD2, [(px - 0.7, py + 0.2, 0.74), (px, py + 0.32, 0.78), (px + 0.7, py + 0.2, 0.74)], 0.03, segments=4, cap_rings=1)
    tail = [(px + 0.16 * math.sin(i * 1.15), py - 0.95 - i * 0.26, 0.7) for i in range(7)]
    m.tube("Enfeite1", INK, tail, 0.02, segments=3, cap_rings=1)
    for i, (x, yy, z) in enumerate(tail[1:]):
        m.box("Enfeite1", (BLUE, YELLOW, RED)[i % 3], (0.3, 0.1, 0.03), (x, yy, z), rot=(0, 0, 24 if i % 2 else -24))
    m.tube("Enfeite1", INK, [(px, py + 0.2, 0.75), (-3.65, 8.7, 0.8), (-3.3, 8.45, 0.8)], 0.018, segments=3, cap_rings=1)


def prancha_contorno(half, deep, n=9):
    """O contorno de cima de uma prancha: bico de um lado, rabeta do outro."""
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((-half + 2 * half * t, deep * (math.sin(math.pi * min(1, 0.06 + t * 0.9)) ** 0.42)))
    return pts + [(x, -z) for x, z in reversed(pts)]


def praia(m, rng):
    y = TOPS[1]
    papelao(m, 2, rng)
    out = prancha_contorno(3.75, 0.99)
    m.prism("Pobre2", H("BCD8D2"), out, 0.15, (0, y - 0.075, 0), plane="XZ", bevel=0.04)
    m.prism("Pobre2", H("E9A07E"), [(x, z) for x, z in prancha_contorno(3.72, 0.95) if x < -2.2] + [], 0.02, (0, y + 0.004, 0), plane="XZ")
    for x, a in ((-1.2, 20), (1.9, -14)):  # o remendo
        m.box("PertoPobre2", TAPE, (0.6, 0.2, 0.03), (x, y - 0.07, 0.99), rot=(0, 0, a))
        m.box("PertoPobre2", TAPE, (0.6, 0.2, 0.03), (x, y - 0.07, 1.0), rot=(0, 0, -a * 2))
    degrau(m, 2, "Pobre2", H("D9B98C"))
    m.prism("Rico2", H("18C5D9"), out, 0.17, (0, y - 0.08, 0), plane="XZ", bevel=0.05)
    m.box("Rico2", YELLOW, (6.0, 0.02, 0.24), (0, y + 0.012, 0.62))
    m.box("Rico2", WHITE, (6.0, 0.02, 0.1), (0, y + 0.012, 0.4))
    for s in (-1, 1):  # as quilhas, embaixo
        m.prism("Rico2", PINK, [(2.7, y - 0.12), (3.35, y - 0.12), (3.5, y - 0.6)], 0.08, (0, 0, s * 0.45), plane="XY")
    degrau(m, 2, "Rico2", H("FFE3A3"))
    fundo(m, 2, H("FFC06A"), "Rico2")  # o pôr do sol
    m.prism("Rico2", H("FF7E5B"), arc(0.9, y + 0.55, 0.52, 0, 180, 9), 0.03, (0, 0, -0.92), plane="XY")
    wave = [(-3.1 + 6.2 * i / 24, y + 0.55 + 0.07 * math.sin(i * 1.25)) for i in range(25)]
    m.prism("Rico2", H("1FA7C9"), [(-3.1, y + 0.02), (3.1, y + 0.02)] + wave[::-1], 0.03, (0, 0, -0.9), plane="XY")
    for x in (-2.2, -0.4, 1.9):
        m.box("Rico2", WHITE, (0.6, 0.05, 0.02), (x, y + 0.42, -0.875))
    m.tube("Rico2", H("7B4A2C"), [(-2.55, y + 0.1, -0.87), (-2.4, y + 0.6, -0.87), (-2.5, y + 1.05, -0.87)], 0.05, segments=4, cap_rings=1)
    for a in (200, 250, 320, 20):  # o coqueiro
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.capsule("Rico2", H("2FA95A"), 0.42, 0.07, (-2.5 + c * 0.25, y + 1.08 + s * 0.13, -0.86), rot=(0, 0, a - 90), segments=4, rings=1, scale=(1, 1, 0.5))
    # o guarda-sol, no canto de cima
    ux, uy, uz = 2.7, 10.25, 0.1
    m.tube("Enfeite2", WHITE, [(ux - 0.3, 8.6, uz), (ux, uy, uz)], 0.055, segments=6, cap_rings=1)
    n = 8
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        gomo(m, "Enfeite2", (RED, WHITE)[i % 2], (ux, uy, uz), 1.35, 0.62, a0, a1, 12)
    m.sphere("Enfeite2", YELLOW, 0.1, (ux + 0.12, uy + 0.07, uz), segments=6, rings=4)


def gomo(m, label, color, at, radius, height, a0, a1, tilt):
    """Um gomo do guarda-sol: a fatia da cúpula, com a barra caída."""
    import bmesh as bm_mod  # depois do bpy
    from mathutils import Matrix, Vector

    def shape(bm):
        rings = []
        for k in range(4):
            t = math.pi / 2 * k / 3
            r, h = radius * math.cos(t), height * math.sin(t)
            rings.append([bm.verts.new((r * math.cos(a), h, r * math.sin(a))) for a in ((a0, (a0 + a1) / 2, a1) if r > 1e-4 else (a0,))])
        for lo, hi in zip(rings, rings[1:]):
            if len(hi) == 1:
                bm.faces.new((lo[0], lo[1], hi[0]))
                bm.faces.new((lo[1], lo[2], hi[0]))
            else:
                for i in range(2):
                    bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
        edge = rings[0]
        low = [bm.verts.new((v.co.x * 1.0, v.co.y - 0.16, v.co.z * 1.0)) for v in edge]
        for i in range(2):
            bm.faces.new((edge[i], edge[i + 1], low[i + 1], low[i]))
        geom = bm_mod.ops.solidify(bm, geom=list(bm.faces), thickness=0.035)
        del geom
    m.add(label, color, shape, Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(-tilt), 4, "Z"))


def deserto(m, rng):
    y = TOPS[2]
    papelao(m, 3, rng)
    rust, rust2, rubber = H("B4653A"), H("8F4A2A"), H("33303C")

    def onda(y0, amp, n=26, w=3.28):
        return [(-w + 2 * w * i / n, y0 + amp * (1 if i % 2 else -1)) for i in range(n + 1)]
    top = onda(y - 0.03, 0.045)
    m.prism("Pobre3", rust, top + [(x, yy - 0.06) for x, yy in reversed(top)], 2.02, (0, 0, 0.02), plane="XY")
    m.box("Pobre3", rust2, (6.4, 0.12, 0.3), (0, y - 0.18, 0.55), bevel=0.02)
    m.box("Pobre3", rust2, (6.4, 0.12, 0.3), (0, y - 0.18, -0.55), bevel=0.02)
    m.box("Pobre3", H("D98A55"), (1.1, 0.02, 1.2), (1.7, y + 0.02, 0.35), rot=(0, 12, 0))
    degrau(m, 3, "Pobre3", H("C7A27A"))
    # completa: o para-choque de caminhão, com a faixa refletiva e as lanternas
    m.box("Rico3", H("E9EDF4"), (6.7, 0.2, 2.0), (0, y - 0.1, 0), bevel=0.08, segments=2, **METAL)
    m.box("Rico3", H("E9EDF4"), (6.9, 0.44, 0.16), (0, y - 0.2, 1.0), bevel=0.07, segments=2, **METAL)
    for i in range(9):
        x = -2.28 + 4.56 * i / 8
        m.prism("Rico3", RED if i % 2 == 0 else WHITE, [(x - 0.32, y - 0.32), (x + 0.2, y - 0.32), (x + 0.32, y - 0.08), (x - 0.2, y - 0.08)], 0.03, (0, 0, 1.085), plane="XY")
    for x in (-3.02, 3.02):
        m.cylinder("Rico3", H("FF9A2E"), 0.1, 0.17, (x, y - 0.2, 1.09), axis="Z", segments=10, **NEON)
    degrau(m, 3, "Rico3", rubber)
    fundo(m, 3, H("FFB35C"), "Rico3")
    m.prism("Rico3", H("F06A3E"), [(-3.1, y + 0.02), (3.1, y + 0.02), (3.1, y + 0.7), (2.5, y + 0.7), (2.35, y + 0.98), (1.55, y + 0.98), (1.35, y + 0.55), (-0.3, y + 0.42), (-0.9, y + 0.85), (-1.9, y + 0.85), (-2.2, y + 0.5), (-3.1, y + 0.62)], 0.03, (0, 0, -0.92), plane="XY")
    m.cylinder("Rico3", YELLOW, 0.03, 0.28, (0.35, y + 0.98, -0.92), axis="Z", segments=12)
    m.prism("Rico3", H("4A3D52"), [(-0.55, y + 0.02), (0.55, y + 0.02), (0.1, y + 0.5), (-0.1, y + 0.5)], 0.03, (0, 0, -0.9), plane="XY")  # a estrada
    m.prism("Rico3", YELLOW, [(-0.05, y + 0.05), (0.05, y + 0.05), (0.02, y + 0.42), (-0.02, y + 0.42)], 0.02, (0, 0, -0.875), plane="XY")
    # o cacto de óculos escuros, no chão, do lado
    cx, cz, green = 4.05, -0.15, H("3FAE5A")
    m.lathe("Enfeite3", H("D9633A"), [(0.36, 0), (0.5, 0.5), (0.56, 0.5), (0.56, 0.66), (0.42, 0.66), (0.42, 0.56), (0, 0.56)], (cx, 0, cz), segments=10)
    m.capsule("Enfeite3", green, 1.25, 0.4, (cx, 1.55, cz), segments=10, rings=3)
    m.tube("Enfeite3", green, [(cx - 0.3, 1.35, cz), (cx - 0.72, 1.4, cz), (cx - 0.76, 1.95, cz)], 0.17, segments=6)
    m.tube("Enfeite3", green, [(cx + 0.3, 1.6, cz), (cx + 0.68, 1.66, cz), (cx + 0.72, 2.25, cz)], 0.17, segments=6)
    for s in (-1, 1):
        m.box("Enfeite3", INK, (0.31, 0.22, 0.08), (cx + s * 0.19, 2.02, cz + 0.4), rot=(0, 0, s * -4), bevel=0.05, segments=2)
        m.sphere("PertoEnfeite3", PINK, 0.1, (cx + s * 0.12, 2.62 - 0.04 * s, cz), segments=6, rings=4)
    m.box("Enfeite3", INK, (0.2, 0.06, 0.06), (cx, 2.08, cz + 0.42))
    m.tube("PertoEnfeite3", WHITE, [(cx - 0.16, 1.72, cz + 0.39), (cx, 1.64, cz + 0.41), (cx + 0.18, 1.74, cz + 0.38)], 0.03, segments=4, cap_rings=1)


def neon(m, rng):
    y = TOPS[3]
    papelao(m, 4, rng)
    door = H("8FA0B5")
    m.box("Pobre4", door, (6.6, 0.14, 2.0), (0, y - 0.07, 0), bevel=0.03)
    for x in (-1.55, 1.55):  # uma porta velha deitada: as almofadas dela na frente, e a maçaneta
        m.box("Pobre4", H("74859B"), (2.3, 0.05, 1.3), (x, y - 0.155, 0))
    m.sphere("Pobre4", YELLOW, 0.13, (2.95, y - 0.2, 0.75), segments=8, rings=5)
    for k, (a, b, c) in enumerate(((-3.0, -1.7, INK), (-1.9, 0.4, RED), (0.2, 2.6, RED))):  # o emaranhado de fios embaixo
        m.tube("Pobre4", c, [(a, y - 0.12, 0.96), (a + (b - a) * 0.3, y - 0.42 - 0.05 * k, 1.0), (a + (b - a) * 0.7, y - 0.4, 1.0), (b, y - 0.12, 0.96)], 0.035, segments=4, cap_rings=1)
    degrau(m, 4, "Pobre4", H("6D6880"))
    m.box("Rico4", H("241B3F"), (6.6, 0.16, 2.0), (0, y - 0.08, 0), bevel=0.05)
    m.tube("Rico4", PINK, [(-3.25, y - 0.05, 1.05), (3.25, y - 0.05, 1.05)], 0.06, segments=6, cap_rings=1, **NEON)
    m.tube("Rico4", CYAN, [(-3.25, y - 0.22, 1.02), (3.25, y - 0.22, 1.02)], 0.045, segments=6, cap_rings=1, **NEON)
    degrau(m, 4, "Rico4", H("4A2E8F"))
    fundo(m, 4, H("1C1440"), "Rico4")
    for x, h, c in ((-2.75, 0.8, PURPLE), (-2.1, 1.12, H("3C2C86")), (-1.45, 0.7, PURPLE), (-0.7, 1.0, H("3C2C86")), (0.05, 1.18, PURPLE), (0.8, 0.82, H("3C2C86")), (1.5, 1.08, PURPLE), (2.2, 0.75, H("3C2C86")), (2.8, 1.0, PURPLE)):
        m.box("Rico4", c, (0.6, h, 0.03), (x, y + h / 2, -0.92))
        for j in range(2):
            m.box("Rico4", (CYAN, PINK, YELLOW)[(int(x * 10) + j) % 3], (0.12, 0.09, 0.02), (x - 0.13 + 0.26 * j, y + h - 0.2 - 0.16 * j, -0.9), **NEON)
    # o orelhão, preso no poste da direita
    ox, oy, oz = 3.98, 5.05, 0.15
    m.box("Enfeite4", H("FFB020"), (0.5, 0.16, 0.2), (3.5, oy + 0.1, oz), bevel=0.03)
    m.lathe("Enfeite4", BLUE, [(0.78, -0.55), (0.8, -0.1), (0.7, 0.34), (0.44, 0.66), (0.0, 0.78), (0.0, 0.66), (0.36, 0.54), (0.6, 0.28), (0.69, -0.1), (0.68, -0.55)], (ox, oy + 0.25, oz), scale=(0.86, 1, 0.86), segments=12)
    m.box("Enfeite4", H("FF8A2E"), (0.4, 0.55, 0.22), (ox, oy + 0.15, oz + 0.62), bevel=0.05)
    m.tube("Enfeite4", INK, [(ox - 0.3, oy + 0.36, oz + 0.74), (ox - 0.38, oy + 0.12, oz + 0.78), (ox - 0.3, oy - 0.1, oz + 0.74)], 0.06, segments=5, cap_rings=1)
    for i in range(2):
        for j in range(2):
            m.box("PertoEnfeite4", WHITE, (0.08, 0.08, 0.03), (ox + 0.02 + 0.12 * i, oy + 0.2 - 0.13 * j, oz + 0.74))


def nobre(m, rng):
    y = TOPS[4]
    papelao(m, 5, rng)
    foam = H("F2F0EA")
    m.box("Pobre5", foam, (6.6, 0.2, 2.0), (0, y - 0.1, 0), bevel=0.04)  # isopor que se acha mármore: os veios de canetinha
    for i in range(6):
        x = -2.8 + 1.05 * i
        m.tube("PertoPobre5", H("6F7C93"), [(x, y - 0.19, 1.005), (x + 0.22, y - 0.09, 1.005), (x + 0.5, y - 0.12, 1.005), (x + 0.66, y - 0.02, 1.005)], 0.012, segments=3, cap_rings=1)
    degrau(m, 5, "Pobre5", foam)
    m.box("Rico5", H("FBF8F2"), (6.7, 0.2, 2.06), (0, y - 0.1, 0), bevel=0.05, segments=2)
    m.box("Rico5", GOLD, (6.8, 0.09, 0.09), (0, y - 0.05, 1.05), bevel=0.03, **METAL)
    m.box("Rico5", GOLD, (6.8, 0.07, 0.09), (0, y - 0.22, 1.05), bevel=0.02, **METAL)
    for i in range(7):
        m.lathe("Rico5", GOLD, [(0.0, -0.26), (0.09, -0.16), (0.03, -0.02), (0.0, 0.0)], (-2.85 + 0.95 * i, y - 0.24, 1.03), segments=6, material="Metal")
    degrau(m, 5, "Rico5", H("B3203F"))
    fundo(m, 5, H("6E1637"), "Rico5")  # o veludo com as flores de ouro e a cortina
    for i in range(5):
        star = [((0.25 if k % 2 == 0 else 0.1) * math.cos(math.pi / 4 * k) - 2.2 + 1.1 * i, (0.25 if k % 2 == 0 else 0.1) * math.sin(math.pi / 4 * k) + y + 0.88) for k in range(8)]
        m.prism("Rico5", GOLD2, star, 0.03, (0, 0, -0.92), plane="XY")
    for s in (-1, 1):
        for k in range(3):
            m.cylinder("Rico5", H("D42F55"), 1.3, 0.13, (s * (3.0 - 0.21 * k), y + 0.68, -0.86), segments=6)
    # a coroa enganchada na quina da placa
    kx, ky, kz = -1.98, 9.86, 0.8
    band = [(0.44, -0.12), (0.46, 0.1), (0.4, 0.1), (0.38, -0.12)]
    m.lathe("Enfeite5", GOLD, band, (kx, ky, kz), rot=(0, 0, 16), segments=12, material="Metal")
    for i in range(6):
        a = 2 * math.pi * i / 6
        dx, dz = 0.42 * math.cos(a), 0.42 * math.sin(a)
        t = math.radians(16)
        px, py = dx * math.cos(t) - 0.3 * math.sin(t), dx * math.sin(t) + 0.3 * math.cos(t)
        m.lathe("Enfeite5", GOLD, [(0.13, -0.24), (0.0, 0.2)], (kx + px, ky + py, kz + dz), rot=(0, 0, 16), segments=4, material="Metal")
        m.sphere("Enfeite5", (RED, CYAN)[i % 2], 0.065, (kx + px - 0.05, ky + py + 0.2, kz + dz), segments=5, rings=3, **NEON)


def postes(m, rng):
    """Bambu amarrado de um lado; cano de PVC emendado e cabo de vassoura do outro. Todos de ouro quando a estante fecha."""
    top = 8.62
    bamboo, node = H("D8C25A"), H("9C8A36")
    for z in (0.78, -0.78):
        x = -3.32
        m.cylinder("Poste", bamboo, top, 0.13, (x, top / 2, z), segments=7)
        for k in range(5 if z > 0 else 0):
            m.cylinder("PertoPoste", node, 0.07, 0.155, (x, 1.35 + 1.6 * k, z), segments=7)
    m.cylinder("Poste", H("E9EDF2"), top, 0.14, (3.32, top / 2, 0.78), segments=8)
    for yy in (2.9, 6.1):
        m.cylinder("Poste", H("C7CEDA"), 0.5, 0.185, (3.32, yy, 0.78), segments=8)
    m.cylinder("Poste", H("C8463C"), top, 0.1, (3.32, top / 2, -0.78), segments=6)
    for i, y in enumerate(TOPS):  # a corda no bambu e a fita prata no cano
        m.torus("PertoPoste", H("E8D7B0"), 0.16, 0.055, (-3.32, y - 0.1, 0.78), rot=(8, 0, 0), segments=7, tube_segments=3)
        m.torus("PertoPoste", H("E8D7B0"), 0.16, 0.055, (-3.32, y - 0.2, 0.78), rot=(-6, 0, 0), segments=7, tube_segments=3)
        m.cylinder("PertoPoste", TAPE, 0.24, 0.155, (3.32, y - 0.12, 0.78), segments=7)
    m.box("Poste", WOOD2, (6.9, 0.18, 0.24), (0, top - 0.05, 0.78), rot=(0, 0, 0.7), bevel=0.04)
    for x in (-3.32, 3.32):  # de ouro: colunas torneadas
        for z in (0.78, -0.78):
            m.lathe("Ouro", GOLD, [(0.27, 0), (0.27, 0.16), (0.13, 0.32), (0.13, 4.5), (0.2, 4.62), (0.13, 4.74), (0.13, top - 0.3), (0.23, top - 0.12), (0.23, top + 0.06), (0.0, top + 0.06)],
                    (x, 0, z), segments=8 if z > 0 else 5, material="Metal")
    m.box("Ouro", GOLD, (7.0, 0.22, 0.3), (0, top - 0.05, 0.78), bevel=0.06, segments=2, **METAL)


def placa(m, rng):
    """A placa pregada torta e a gambiarra de lâmpadas (o texto é um SurfaceGui da tela, na frente dela)."""
    for i, (y, a, c) in enumerate(((9.42, 1.2, WOOD), (8.93, -0.8, WOOD2))):
        m.box("Base", c, (4.5 - 0.16 * i, 0.5, 0.14), (0.04 * i, y, 0.92), rot=(0, 0, a), bevel=0.05)
    for x in (-1.6, 1.6):
        m.box("Base", H("8B5A30"), (0.2, 1.55, 0.12), (x, 9.0, 0.8), rot=(0, 0, 2 if x < 0 else -3), bevel=0.03)
        for y in (9.42, 8.93):
            m.sphere("PertoBase", TAPE, 0.05, (x, y, 1.0), segments=5, rings=3)
    wire = []
    for i in range(17):
        t = i / 16
        wire.append((-3.32 + 6.64 * t, 8.42 - 0.34 * math.sin(math.pi * ((t * 2) % 1.0 if t < 1 else 1)), 1.02))
    m.tube("Base", INK, wire, 0.025, segments=3, cap_rings=1)
    for i, c in zip((2, 4, 6, 10, 12, 14), (YELLOW, PINK, CYAN, YELLOW, PINK, CYAN)):
        x, y, z = wire[i]
        m.cylinder("PertoBase", INK, 0.13, 0.055, (x, y - 0.05, z), segments=6)
        m.sphere("Luz", c, 0.12, (x, y - 0.2, z), scale=(1, 1.2, 1), segments=7, rings=5, **NEON)
    # a tomada: um benjamim em cima do outro
    m.box("PertoBase", WHITE, (0.34, 0.42, 0.12), (-3.32, 1.55, 0.98), bevel=0.04)
    m.box("PertoBase", H("E9E2D0"), (0.24, 0.22, 0.22), (-3.32, 1.62, 1.12), bevel=0.04)
    m.box("PertoBase", H("E9E2D0"), (0.24, 0.22, 0.22), (-3.3, 1.5, 1.3), rot=(0, 0, 8), bevel=0.04)
    for k, c in enumerate((INK, RED, INK)):
        m.tube("PertoBase", c, [(-3.3 + 0.1 * (k - 1), 1.5, 1.4), (-3.4 + 0.2 * (k - 1), 1.1, 1.42), (-3.5 + 0.1 * k, 1.9 + 0.3 * k, 1.08), (-3.42 + 0.05 * k, 3.4 + k, 0.98)], 0.022, segments=3, cap_rings=1)


def caramelo(m):
    """O vira-lata caramelo de ouro, sentado, com o quepe torto: só com a estante inteira."""
    y, g = 9.7, "Ouro"
    m.box(g, GOLD2, (1.5, 0.2, 0.95), (0.35, y + 0.08, 0.62), bevel=0.05, **METAL)
    y += 0.18
    x, z = 0.35, 0.55
    m.lathe(g, GOLD, [(0, 0), (0.42, 0.04), (0.46, 0.3), (0.34, 0.75), (0.24, 1.0), (0, 1.05)], (x, y, z), rot=(8, 0, 0), segments=10, material="Metal")
    for s in (-1, 1):
        m.capsule(g, GOLD, 0.6, 0.11, (x + s * 0.2, y + 0.42, z + 0.42), rot=(-6, 0, 0), segments=6, rings=2, **METAL)
        m.sphere(g, GOLD, 0.16, (x + s * 0.21, y + 0.1, z + 0.52), scale=(1, 0.7, 1.35), segments=7, rings=4, **METAL)
        m.sphere(g, GOLD, 0.24, (x + s * 0.38, y + 0.2, z + 0.1), scale=(0.7, 0.9, 1.3), segments=7, rings=5, **METAL)
        m.prism(g, GOLD2, [(0, 0.1), (s * 0.3, -0.06), (s * 0.27, -0.42), (s * 0.05, -0.18)][::s], 0.1, (x + s * 0.27, y + 1.5, z + 0.2), plane="XY", bevel=0.03, **METAL)
        m.sphere(g, INK, 0.05, (x + s * 0.14, y + 1.38, z + 0.56), segments=6, rings=4)
    m.sphere(g, GOLD, 0.36, (x, y + 1.32, z + 0.24), scale=(1, 0.95, 1), segments=10, rings=7, **METAL)
    m.sphere(g, GOLD, 0.2, (x, y + 1.2, z + 0.58), scale=(1, 0.8, 1.2), segments=8, rings=5, **METAL)
    m.sphere(g, INK, 0.075, (x, y + 1.28, z + 0.8), segments=6, rings=4)
    m.tube(g, GOLD, [(x - 0.3, y + 0.15, z - 0.3), (x - 0.62, y + 0.35, z - 0.35), (x - 0.72, y + 0.75, z - 0.3), (x - 0.55, y + 0.95, z - 0.28)], 0.09, segments=6, **METAL)
    m.lathe(g, PURPLE, [(0.3, 0), (0.42, 0.2), (0.4, 0.3), (0, 0.34)], (x + 0.06, y + 1.6, z + 0.2), rot=(6, 0, -13), segments=10)
    m.box(g, INK, (0.44, 0.05, 0.26), (x + 0.02, y + 1.61, z + 0.52), rot=(12, 0, -13), bevel=0.02)


def build():
    rng = random.Random(41)
    m = lp.Model("Estante", limit=12000, view=(0.45, 0.22, 1.35), sharp=math.radians(40))
    for name in ["Poste", "Ouro", "Base", "Luz"] + [kind + str(k) for k in range(1, 6) for kind in ("Pobre", "Rico", "Enfeite")]:
        m.separate(name)  # cada momento da estante com as suas peças: a mesma cor nunca junta dois
        m.separate("Perto" + name)
    postes(m, rng)
    for zona in (bairro, praia, deserto, neon, nobre):
        zona(m, rng)
    placa(m, rng)
    caramelo(m)
    m.pivot()
    return m


if __name__ == "__main__":
    lp.run(build)
