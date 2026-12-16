"""
O mapa do Avenida do Assalto (GDD 4 e 13.1): praça, 7 terrenos, avenida, 8 zonas com bioma e as obras das zonas 6 a 8.

Alturas (topo das peças): chão base 0, piso das zonas 0,05, praça e terrenos 0,10, pista 0,12, calçada 0,25.
Tudo que encosta é afastado 0,05 stud (ver check_overlaps em common.py). Formas: baixo-poli, peças grandes.
"""
import math

import shops
from common import CYL, MAP, RNG, SHOPS, ZONE_COLORS, ball, box, cyl, ghost, part, pbox, vbox, wall
from rbxlx import CF, Color, Inst, Int, Token, UDim2

FLOOR = 0.05  # topo do piso das zonas
TOP = 0.10  # topo da praça e dos terrenos
ROAD = 0.12  # topo da pista
FONT_BLACK, FACE_FRONT, SIZING_PPS = 20, 5, 1

ZL = MAP["ZoneLength"]
ZW = MAP["ZoneWidth"]
X0 = MAP["AvenueStartX"]
HALF = ZW // 2
ROAD_HALF = MAP["AvenueWidth"] // 2
EDGE = 260  # limite do mundo (muros invisíveis)


def zone_x0(n):
    return X0 + ZL * (n - 1)


class Placer:
    """Guarda retângulos já ocupados (x, z) para os enfeites não se sobreporem."""

    def __init__(self):
        self.rects = []

    def reserve(self, cx, cz, w, d, m=0.0):
        self.rects.append((cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m))

    def free(self, cx, cz, w, d, m=1.5):
        x0, z0, x1, z1 = cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m
        return all(x1 <= r[0] or x0 >= r[2] or z1 <= r[1] or z0 >= r[3] for r in self.rects)

    def spot(self, zx0, w, d, zlo, zhi, side, margin=1.5, tries=40):
        """Sorteia um lugar livre w x d na faixa |z| entre zlo e zhi do lado `side` da zona que começa em zx0."""
        for _ in range(tries):
            cx = RNG.uniform(zx0 + w / 2 + 3, zx0 + ZL - w / 2 - 3)
            cz = side * RNG.uniform(zlo + d / 2, zhi - d / 2)
            if self.free(cx, cz, w, d, margin):
                self.reserve(cx, cz, w, d)
                return cx, cz
        return None


def text_board(parent, name, cx, cy, cz, sx, sy, sz, color, text, text_color, ry=0.0, attrs=None, material="SmoothPlastic"):
    """Tábua com um SurfaceGui + TextLabel na face da frente (-Z local)."""
    board = pbox(parent, name, cx, cy, cz, sx, sy, sz, color, material, ry=ry)
    label = Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
                 Font=Token(FONT_BLACK), TextColor3=Color.rgb(*text_color), attributes=attrs or {})
    board.add(Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=24.0,
                   LightInfluence=0.0, AutoLocalize=False, children=[label]))
    return board


# ------------------------------------------------------------------ peças repetidas

def tree(m, x, z, s=1.0, leaf=(60, 120, 55), trunk=(100, 70, 45), y0=FLOOR):
    h = 5.5 * s
    cyl(m, "Trunk", x, y0 + h / 2, z, h, 1.3 * s, trunk, "Wood")
    ball(m, "Leaves", x, y0 + h + 1.8 * s, z, 7.5 * s, leaf, "LeafyGrass")
    ball(m, "Leaves", x + 1.3 * s, y0 + h + 0.2 * s, z + 0.8 * s, 5 * s, leaf, "LeafyGrass")


def bush(m, x, z, d=2.6, color=(60, 130, 60)):
    ball(m, "Bush", x, FLOOR + d * 0.35, z, d, color, "LeafyGrass")


def rock(m, x, z, s, color=(125, 120, 112)):
    vbox(m, "Rock", x, FLOOR + s * 0.4, z, s * RNG.uniform(1.0, 1.6), s * 0.8, s * RNG.uniform(0.9, 1.4), color, "Rock", ry=RNG.uniform(0, 90))


def lamp(m, x, z, glow=(255, 226, 150), pole=(70, 70, 80), h=8.0):
    cyl(m, "LampPole", x, FLOOR + h / 2, z, h, 0.6, pole, "Metal")
    pbox(m, "LampHead", x, FLOOR + h + 0.45, z, 1.6, 0.9, 1.6, glow, "Neon")


def house(m, cx, cz, side, w, d, h, wall, roof, flat=False):
    """Casinha com a frente (porta e janelas) virada para a pista (z = 0)."""
    zf = cz - side * d / 2
    vbox(m, "Body", cx, FLOOR + h / 2, cz, w, h, d, wall, "SmoothPlastic")
    if flat:
        vbox(m, "Roof", cx, FLOOR + h + 0.5, cz, w + 1, 1, d + 1, roof, "SmoothPlastic")
    else:
        vbox(m, "Roof", cx, FLOOR + h + 0.5, cz, w + 2, 1, d + 2, roof, "SmoothPlastic")
        vbox(m, "RoofTop", cx, FLOOR + h + 1.7, cz, w - 4, 1.4, d, roof, "SmoothPlastic")
        vbox(m, "Chimney", cx + w / 2 - 0.9, FLOOR + h + 2.2, cz - side * 2.5, 1.4, 2.4, 1.4, (150, 90, 70), "Brick")
    vbox(m, "Door", cx, FLOOR + 0.1 + 2.6, zf, 3, 5.2, 0.4, (110, 70, 45), "Wood")
    for k in (-1, 1):
        pbox(m, "Window", cx + k * w / 3.2, FLOOR + h * 0.58, zf, 3, 3, 0.4, (175, 215, 235))


def hill(m, cx, cz, w, d, h, color, mat="Grass", cap=None, steps=3):
    """Morro em degraus (baixo-poli), cada degrau menor e por cima do anterior."""
    y = 0.0
    sh = h / steps
    for i in range(steps):
        k = 1 - i * 0.28
        c = cap if (cap and i == steps - 1) else color
        vbox(m, "Hill", cx, y + sh / 2, cz, w * k, sh, d * k, c, mat)
        y += sh


def floor_tiles(m, x0, width, color, material, z_lo=-HALF, z_hi=HALF, cols=4, rows=4, name="Floor"):
    if x0 == X0:  # a pista começa em x = 45: o piso da zona 1 recua 0,05 para as faces não coincidirem
        x0, width = x0 + 0.05, width - 0.05
    if x0 + width == X0 + MAP["AvenueLength"]:  # idem no fim da pista
        width -= 0.05
    tw = width / cols
    td = (z_hi - z_lo) / rows
    for i in range(cols):
        for j in range(rows):
            vbox(m, name, x0 + tw * (i + 0.5), FLOOR - 0.25, z_lo + td * (j + 0.5), tw, 0.5, td, color, material)


# ------------------------------------------------------------------ obras (zonas 6 a 8)

def cone(m, x, z):
    vbox(m, "ConeBase", x, FLOOR + 0.15, z, 2, 0.3, 2, (40, 40, 44))
    vbox(m, "Cone", x, FLOOR + 0.3 + 0.9, z, 1.2, 1.8, 1.2, (255, 120, 30))
    pbox(m, "ConeStripe", x, FLOOR + 0.3 + 0.95, z, 1.3, 0.4, 1.3, (255, 255, 255))
    vbox(m, "ConeTip", x, FLOOR + 0.3 + 2.2, z, 0.7, 0.8, 0.7, (255, 120, 30))


def barrier_board(m, x, z):
    """Cavalete listrado vermelho e branco."""
    for k in range(3):
        c = (230, 60, 50) if k % 2 == 0 else (245, 245, 245)
        vbox(m, "BarStripe", x - 2 + k * 2 + 1, FLOOR + 2.4, z, 2, 1.2, 0.4, c)
    for k in (-1, 1):
        vbox(m, "BarLeg", x + k * 2.6, FLOOR + 1.4, z, 0.4, 2.8, 0.6, (90, 90, 100), "Metal")


def scaffold(m, cx, cz, w, d, h):
    for sx in (-1, 1):
        for sz in (-1, 1):
            vbox(m, "ScPole", cx + sx * w / 2, FLOOR + h / 2, cz + sz * d / 2, 0.5, h, 0.5, (200, 200, 208), "Metal")
    for lv in (1, 2):
        y = FLOOR + lv * h / 3
        vbox(m, "ScPlank", cx, y, cz, w - 0.5, 0.3, d - 0.5, (170, 130, 80), "WoodPlanks")
        for sz in (-1, 1):
            vbox(m, "ScRail", cx, y + 1.1, cz + sz * d / 2, w, 0.3, 0.3, (230, 190, 40), "Metal")
    for sz in (-1, 1):
        vbox(m, "ScBrace", cx, FLOOR + h - 0.45, cz + sz * d / 2, w, 0.3, 0.3, (230, 190, 40), "Metal")


def dirt(m, cx, cz, color=(110, 80, 55)):
    vbox(m, "Dirt", cx, FLOOR + 1, cz, 14, 2, 10, color, "Ground")
    vbox(m, "Dirt", cx, FLOOR + 3, cz, 9, 2, 6, color, "Ground")
    vbox(m, "Dirt", cx, FLOOR + 5, cz, 4, 2, 3, color, "Ground")


def crane(m, cx, cz, color=(240, 190, 40)):
    vbox(m, "CraneBase", cx, FLOOR + 1, cz, 7, 2, 7, (90, 90, 100), "Concrete")
    vbox(m, "CraneTower", cx, FLOOR + 2 + 14, cz, 2, 28, 2, color, "Metal")
    top = FLOOR + 30
    vbox(m, "CraneJib", cx + 8, top + 0.75, cz, 30, 1.5, 1.5, color, "Metal")
    vbox(m, "CraneWeight", cx - 9, top + 1.5, cz, 4, 3, 3, (90, 90, 100), "Concrete")
    vbox(m, "CraneCab", cx + 1.5, top + 3.05, cz, 3, 3, 3, (60, 70, 90))
    vbox(m, "CraneCable", cx + 18, top - 5.1, cz, 0.2, 10, 0.2, (40, 40, 44), "Metal")
    vbox(m, "CraneHook", cx + 18, top - 10.4, cz, 1.2, 0.6, 1.2, (40, 40, 44), "Metal")


def soon_sign(m, cx, cz, side):
    """Placa "Em breve" virada para a pista (a tela troca o texto pela chave SOON)."""
    ry = 0 if side > 0 else 180
    for k in (-1, 1):
        vbox(m, "SignPost", cx + k * 10, FLOOR + 4, cz, 0.8, 8, 0.8, (90, 90, 100), "Metal")
    text_board(m, "SoonSign", cx, FLOOR + 9.4, cz - side * 0.0, 26, 6, 0.6, (255, 200, 61), "EM BREVE", (40, 40, 48), ry, {"TextKey": "SOON"})


def construction(m, pl, zone, x0, pal):
    """Canteiro de obras das zonas 6 a 8: cones, cavaletes, andaimes, terra, guindaste e a placa."""
    for side in (-1, 1):
        for _ in range(9):
            s = pl.spot(x0, 2, 2, 22, 34, side, 0.5)
            if s:
                cone(m, *s)
        for _ in range(4):
            s = pl.spot(x0, 6, 1, 23, 40, side, 1.0)
            if s:
                barrier_board(m, *s)
        for _ in range(2):
            s = pl.spot(x0, 14, 10, 40, 100, side, 3.0)
            if s:
                scaffold(m, s[0], s[1], 12, 8, 12)
        for _ in range(2):
            s = pl.spot(x0, 14, 10, 40, 110, side, 3.0)
            if s:
                dirt(m, *s, color=pal[1] if zone == 8 else (110, 80, 55))
    s = pl.spot(x0, 8, 8, 70, 110, 1, 3.0)
    if s:
        crane(m, *s)
    s = pl.spot(x0, 28, 2, 30, 50, -1, 2.0)
    if s:
        soon_sign(m, s[0], s[1], -1)
    s = pl.spot(x0, 28, 2, 30, 50, 1, 2.0)
    if s:
        soon_sign(m, s[0], s[1], 1)


# ------------------------------------------------------------------ biomas

def biome_bairro(m, pl, x0):
    pal = ZONE_COLORS[1]
    floor_tiles(m, x0, ZL, pal[0], "Grass")
    for side in (-1, 1):
        for _ in range(6):
            w, d, h = RNG.uniform(12, 17), RNG.uniform(12, 16), RNG.uniform(6, 8)
            s = pl.spot(x0, w + 2, d + 2, 28, 105, side, 2.0)
            if s:
                house(m, s[0], s[1], side, w, d, h, pal[1], pal[2])
        for _ in range(7):
            s = pl.spot(x0, 8, 8, 28, 115, side, 1.0)
            if s:
                tree(m, *s, s=RNG.uniform(0.9, 1.4))
        for _ in range(6):
            s = pl.spot(x0, 3, 3, 27, 115, side, 0.5)
            if s:
                bush(m, *s)
        for _ in range(6):
            s = pl.spot(x0, 4, 3, 27, 100, side, 0.5)
            if s:
                for k, c in enumerate(((255, 111, 181), (255, 200, 61), (255, 255, 255))):
                    vbox(m, "Flower", s[0] - 1.2 + k * 1.2, FLOOR + 0.4, s[1], 0.8, 0.8, 0.8, c)
        for _ in range(4):
            s = pl.spot(x0, 1.4, 1.4, 22.5, 25, side, 4.0)
            if s:
                lamp(m, *s)


def biome_praia(m, pl, x0):
    pal = ZONE_COLORS[2]
    floor_tiles(m, x0, ZL, pal[0], "Sand")
    for side in (-1, 1):
        # mar raso com espuma
        vbox(m, "Water", x0 + ZL / 2, FLOOR + 0.15, side * 100, ZL, 0.3, 40, pal[1], "SmoothPlastic", collide=False, transparency=0.35)
        pbox(m, "Foam", x0 + ZL / 2, FLOOR + 0.35, side * 79, ZL, 0.1, 2.5, pal[2], "SmoothPlastic", collide=False)
        for _ in range(6):
            s = pl.spot(x0, 9, 9, 26, 76, side, 1.0)
            if s:
                x, z = s
                for k in range(3):
                    vbox(m, "PalmTrunk", x + k * 0.5, FLOOR + 1.6 + k * 3.2, z, 1.2, 3.2, 1.2, (150, 110, 70), "Wood")
                for k, (dx, dz) in enumerate(((3, 0), (-3, 0), (0, 3), (0, -3))):
                    vbox(m, "Frond", x + 1 + dx * 0.9, FLOOR + 10.1, z + dz * 0.9, 4 if dx else 1.2, 0.4, 4 if dz else 1.2, (60, 160, 90), "LeafyGrass")
        for _ in range(5):
            s = pl.spot(x0, 8, 8, 26, 74, side, 0.8)
            if s:
                x, z = s
                cyl(m, "UmbrellaPole", x, FLOOR + 3.2, z, 6.4, 0.4, (240, 240, 240))
                cyl(m, "Umbrella", x, FLOOR + 6.7, z, 0.8, 8, RNG.choice([(255, 111, 181), (255, 200, 61), pal[1]]))
                vbox(m, "Towel", x + 3.2, FLOOR + 0.1, z, 2.2, 0.2, 4.4, RNG.choice([(255, 111, 181), (255, 255, 255), (255, 200, 61)]))
        for _ in range(2):
            s = pl.spot(x0, 10, 10, 30, 74, side, 1.5)
            if s:
                x, z = s
                zf = z - side * 5
                vbox(m, "HutBody", x, FLOOR + 3, z, 10, 6, 10, pal[2])
                vbox(m, "HutRoof", x, FLOOR + 6.7, z, 12, 1.4, 12, (205, 170, 105), "Fabric")
                pbox(m, "HutDoor", x, FLOOR + 0.1 + 2.2, zf, 3, 4.4, 0.4, pal[1])
        for _ in range(4):
            s = pl.spot(x0, 5, 5, 26, 74, side, 0.5)
            if s:
                vbox(m, "Castle", s[0], FLOOR + 0.8, s[1], 4, 1.6, 4, (230, 205, 140), "Sand")
                vbox(m, "Castle", s[0], FLOOR + 2.0, s[1], 2.4, 0.8, 2.4, (230, 205, 140), "Sand")
        for _ in range(2):
            s = pl.spot(x0, 14, 6, 83, 112, side, 1.0)
            if s:
                vbox(m, "BoatHull", s[0], FLOOR + 0.85, s[1], 12, 1.6, 4, (230, 230, 235))
                vbox(m, "BoatStripe", s[0], FLOOR + 1.0, s[1] - 2.05, 12.1, 0.5, 0.1, (200, 60, 50))
                vbox(m, "BoatMast", s[0], FLOOR + 5, s[1], 0.4, 8, 0.4, (150, 110, 70), "Wood")
        for _ in range(4):
            s = pl.spot(x0, 1.4, 1.4, 22.5, 25, side, 4.0)
            if s:
                lamp(m, *s, pole=(240, 240, 240))
    for side in (-1, 1):
        for k in range(3):
            s = pl.spot(x0, 40, 30, 130, 230, side, 4.0)
            if s:
                hill(m, s[0], s[1], 40, 30, 8, pal[0], "Sand")


def biome_deserto(m, pl, x0):
    pal = ZONE_COLORS[3]
    floor_tiles(m, x0, ZL, pal[0], "Sand")
    for side in (-1, 1):
        for _ in range(3):
            w, d = RNG.uniform(11, 14), RNG.uniform(11, 13)
            s = pl.spot(x0, w + 2, d + 2, 28, 100, side, 2.0)
            if s:
                house(m, s[0], s[1], side, w, d, 6, pal[1], pal[0], flat=True)
        for _ in range(8):
            s = pl.spot(x0, 6, 4, 26, 118, side, 1.0)
            if s:
                x, z = s
                vbox(m, "Cactus", x, FLOOR + 3, z, 1.4, 6, 1.4, pal[2], "LeafyGrass")
                vbox(m, "CactusArm", x + 1.6, FLOOR + 3.4, z, 1.8, 0.9, 0.9, pal[2], "LeafyGrass")
                vbox(m, "CactusArmUp", x + 2.35, FLOOR + 4.4, z, 0.9, 2.2, 0.8, pal[2], "LeafyGrass")
        for _ in range(9):
            s = pl.spot(x0, 5, 5, 26, 118, side, 0.5)
            if s:
                rock(m, s[0], s[1], RNG.uniform(1.6, 3.4), (150, 95, 70))
        for _ in range(3):
            s = pl.spot(x0, 24, 16, 40, 115, side, 2.0)
            if s:
                vbox(m, "Dune", s[0], FLOOR + 1.0, s[1], 24, 2, 16, (225, 140, 62), "Sand")
                vbox(m, "Dune", s[0], FLOOR + 2.6, s[1], 14, 1.2, 9, (225, 140, 62), "Sand")
        for _ in range(3):
            s = pl.spot(x0, 40, 30, 125, 235, side, 4.0)
            if s:
                hill(m, s[0], s[1], 40, 30, RNG.uniform(14, 22), pal[1], "Sandstone")
        for _ in range(3):
            s = pl.spot(x0, 1.4, 1.4, 22.5, 25, side, 4.0)
            if s:
                lamp(m, *s, pole=(110, 70, 50))


def biome_neon(m, pl, x0):
    pal = ZONE_COLORS[4]
    floor_tiles(m, x0, ZL, pal[0], "Asphalt")
    neon = pal[1:]
    for side in (-1, 1):
        for _ in range(6):
            w, d, h = RNG.uniform(18, 26), RNG.uniform(16, 22), RNG.uniform(24, 52)
            s = pl.spot(x0, w + 2, d + 2, 28, 115, side, 2.0)
            if s:
                x, z = s
                zf = z - side * d / 2
                c = RNG.choice(neon)
                vbox(m, "Tower", x, FLOOR + h / 2, z, w, h, d, (34, 34, 50), "Concrete")
                for k in range(3):
                    pbox(m, "NeonBand", x, FLOOR + 3 + k * (h - 6) / 2, zf, w - 1, 0.6, 0.3, c if k != 1 else RNG.choice(neon), "Neon")
                for row in range(5):
                    for col in range(3):
                        if RNG.random() < 0.45:
                            pbox(m, "Lit", x + (col - 1) * w / 3.4, FLOOR + 6 + row * (h - 12) / 4, zf, 2, 2.4, 0.4, RNG.choice(neon), "Neon")
                vbox(m, "RoofBox", x - w / 4, FLOOR + h + 1.2, z, 5, 2.4, 5, (50, 50, 66), "Metal")
        for _ in range(2):
            s = pl.spot(x0, 14, 2, 30, 60, side, 2.0)
            if s:
                x, z = s
                vbox(m, "BillboardPost", x, FLOOR + 6, z, 1, 12, 1, (60, 60, 75), "Metal")
                pbox(m, "Billboard", x, FLOOR + 13, z, 14, 6, 0.6, RNG.choice(neon), "Neon")
        for _ in range(6):
            s = pl.spot(x0, 1.4, 1.4, 22.5, 25, side, 4.0)
            if s:
                lamp(m, *s, glow=RNG.choice(neon), pole=(60, 60, 75), h=9)
        for _ in range(3):
            s = pl.spot(x0, 40, 30, 125, 235, side, 4.0)
            if s:
                hill(m, s[0], s[1], 40, 34, RNG.uniform(30, 55), (30, 30, 46), "Concrete", steps=2)


def biome_nobre(m, pl, x0):
    pal = ZONE_COLORS[5]
    floor_tiles(m, x0, ZL, pal[0], "Grass")
    for side in (-1, 1):
        for _ in range(3):
            w, d, h = 26, 20, 11
            s = pl.spot(x0, w + 4, d + 4, 30, 112, side, 2.0)
            if s:
                x, z = s
                zf = z - side * d / 2
                vbox(m, "Mansion", x, FLOOR + h / 2, z, w, h, d, pal[1])
                vbox(m, "MansionRoof", x, FLOOR + h + 0.6, z, w + 2, 1.2, d + 2, pal[2], "Metal")
                vbox(m, "Pediment", x, FLOOR + h + 2.4, z, w - 10, 2.4, d - 4, pal[1])
                for k in range(4):
                    vbox(m, "Column", x - 7.5 + k * 5, FLOOR + 0.15 + (h - 1) / 2, zf - side * 1.2, 1.4, h - 1, 1.4, pal[2])
                vbox(m, "Door", x, FLOOR + 0.1 + 2.8, zf, 4, 5.6, 0.4, (90, 60, 40), "Wood")
                for k in (-1, 1):
                    pbox(m, "Window", x + k * 9, FLOOR + 6, zf, 3, 4, 0.4, (175, 215, 235))
        for _ in range(8):
            w = RNG.uniform(6, 12)
            s = pl.spot(x0, w, 2.4, 25.5, 118, side, 0.8)
            if s:
                vbox(m, "Hedge", s[0], FLOOR + 1.3, s[1], w, 2.6, 2.4, (30, 95, 50), "LeafyGrass")
        for _ in range(6):
            s = pl.spot(x0, 8, 8, 28, 118, side, 1.0)
            if s:
                tree(m, *s, s=RNG.uniform(1.0, 1.5), leaf=(40, 105, 55))
        s = pl.spot(x0, 12, 12, 40, 110, side, 2.0)
        if s:
            cyl(m, "FountainBasin", s[0], FLOOR + 0.7, s[1], 1.4, 12, (230, 230, 235), "Marble")
            cyl(m, "FountainWater", s[0], FLOOR + 1.35, s[1], 0.2, 10, (46, 214, 200), "SmoothPlastic", transparency=0.3)
            cyl(m, "FountainPillar", s[0], FLOOR + 3.5, s[1], 4.4, 1.6, (255, 200, 61), "Metal")
        for _ in range(5):
            s = pl.spot(x0, 1.4, 1.4, 22.5, 25, side, 4.0)
            if s:
                lamp(m, *s, glow=(255, 200, 61), pole=(255, 200, 61), h=9)
        for _ in range(3):
            s = pl.spot(x0, 40, 30, 125, 235, side, 4.0)
            if s:
                hill(m, s[0], s[1], 40, 30, RNG.uniform(10, 16), pal[0], "Grass")


def biome_financeiro(m, pl, x0):
    pal = ZONE_COLORS[6]
    floor_tiles(m, x0, ZL, pal[0], "Concrete")
    construction(m, pl, 6, x0, pal)
    for side in (-1, 1):
        for _ in range(2):
            s = pl.spot(x0, 22, 22, 55, 115, side, 3.0)
            if s:
                x, z = s
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        vbox(m, "Column", x + sx * 9, FLOOR + 14, z + sz * 9, 1.6, 28, 1.6, pal[1], "Concrete")
                for lv in (1, 2, 3):
                    vbox(m, "FloorSlab", x, FLOOR + lv * 9, z, 21, 0.8, 21, pal[0], "Concrete")
        for _ in range(3):
            s = pl.spot(x0, 40, 30, 125, 235, side, 4.0)
            if s:
                hill(m, s[0], s[1], 36, 30, RNG.uniform(30, 50), pal[1], "Concrete", steps=2)


def biome_montanha(m, pl, x0):
    pal = ZONE_COLORS[7]
    floor_tiles(m, x0, ZL, pal[0], "SmoothPlastic")
    construction(m, pl, 7, x0, pal)
    for side in (-1, 1):
        for _ in range(8):
            s = pl.spot(x0, 8, 8, 26, 118, side, 1.0)
            if s:
                x, z = s
                cyl(m, "PineTrunk", x, FLOOR + 1.5, z, 3, 1.1, (90, 65, 45), "Wood")
                for i in range(3):
                    sz = 7 - i * 2
                    vbox(m, "PineCone", x, FLOOR + 3 + i * 2.6 + 1.3, z, sz, 2.6, sz, (40, 95, 70) if i % 2 else (50, 110, 80), "LeafyGrass")
        for _ in range(3):
            s = pl.spot(x0, 60, 50, 125, 240, side, 4.0)
            if s:
                hill(m, s[0], s[1], 60, 50, RNG.uniform(40, 70), pal[1], "Slate", cap=pal[0], steps=4)


def biome_vulcao(m, pl, x0):
    pal = ZONE_COLORS[8]
    floor_tiles(m, x0, ZL, pal[0], "Slate")
    construction(m, pl, 8, x0, pal)
    for side in (-1, 1):
        for _ in range(3):
            s = pl.spot(x0, 16, 12, 45, 115, side, 2.0)
            if s:
                pbox(m, "Lava", s[0], FLOOR + 0.1, s[1], 14, 0.2, 10, pal[1], "Neon", collide=False)
        for _ in range(3):
            s = pl.spot(x0, 8, 8, 26, 118, side, 1.0)
            if s:
                rock(m, s[0], s[1], RNG.uniform(2, 4), (60, 45, 45))
    s = pl.spot(x0, 90, 80, 135, 240, 1, 4.0)
    if s:
        hill(m, s[0], s[1], 90, 80, 90, pal[0], "Slate", cap=(255, 90, 30), steps=4)
    for side in (-1,):
        s = pl.spot(x0, 60, 50, 135, 240, side, 4.0)
        if s:
            hill(m, s[0], s[1], 60, 50, 55, pal[0], "Slate", steps=3)


BIOMES = {1: biome_bairro, 2: biome_praia, 3: biome_deserto, 4: biome_neon, 5: biome_nobre, 6: biome_financeiro, 7: biome_montanha, 8: biome_vulcao}


# ------------------------------------------------------------------ praça

def build_plaza(m):
    R = MAP["PlazaRadius"]
    # zona segura: cilindro invisível de raio 45
    plaza = part("Plaza", (40, R * 2, R * 2), CF.angles(0, 20, 0, 0, 0, math.radians(90)), (255, 255, 255), shape=CYL,
                 collide=False, transparency=1, CanTouch=False, CanQuery=False)
    plaza.attributes["SafeZone"] = True
    m.add(plaza)
    cyl(m, "PlazaFloor", 0, TOP - 0.5, 0, 1, R * 2, (150, 150, 158), "Concrete")
    cyl(m, "PlazaInner", 0, TOP + 0.05, 0, 0.1, 62, (172, 172, 180), "Cobblestone", vary_color=True)
    # chafariz
    cyl(m, "FountainBasin", 0, TOP + 0.8, 0, 1.4, 22, (225, 225, 232), "Marble")
    cyl(m, "FountainWater", 0, TOP + 1.45, 0, 0.2, 19, (46, 214, 200), "SmoothPlastic", vary_color=False, transparency=0.25)
    cyl(m, "FountainPillar", 0, TOP + 1.55 + 2.5, 0, 5, 3, (225, 225, 232), "Marble")
    cyl(m, "FountainBowl", 0, TOP + 6.95, 0, 0.8, 9, (225, 225, 232), "Marble")
    cyl(m, "FountainBowlWater", 0, TOP + 7.4, 0, 0.1, 8, (46, 214, 200), "SmoothPlastic", vary_color=False, transparency=0.25)
    ball(m, "FountainJet", 0, TOP + 8.9, 0, 3, (140, 235, 240), "Neon", transparency=0.3)
    # canteiros, árvores, bancos e postes em volta
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, z = 21 * math.cos(a), 21 * math.sin(a)
        vbox(m, "FlowerBed", x, TOP + 0.35, z, 4, 0.7, 4, RNG.choice([(255, 111, 181), (255, 200, 61), (255, 90, 80), (170, 120, 255)]))
        ry = math.degrees(math.atan2(-math.cos(a), -math.sin(a)))
        bx, bz = 33 * math.cos(a + 0.2), 33 * math.sin(a + 0.2)
        r = math.radians(ry)
        zz = (math.sin(r), math.cos(r))
        vbox(m, "BenchSeat", bx, TOP + 1, bz, 5, 0.5, 1.6, (150, 105, 65), "WoodPlanks", ry=ry)
        vbox(m, "BenchBack", bx - zz[0] * 0.8, TOP + 1.9, bz - zz[1] * 0.8, 4.8, 1.4, 0.4, (150, 105, 65), "WoodPlanks", ry=ry)
        lamp_a = math.radians(22.5 + 45 * k)
        lx, lz = 40 * math.cos(lamp_a), 40 * math.sin(lamp_a)
        cyl(m, "LampPole", lx, TOP + 4, lz, 8, 0.6, (70, 70, 80), "Metal")
        pbox(m, "LampHead", lx, TOP + 8.45, lz, 1.6, 0.9, 1.6, (255, 226, 150), "Neon")
    for k in range(4):
        a = math.radians(45 + 90 * k)
        tree(m, 28 * math.cos(a), 28 * math.sin(a), 1.2, y0=TOP)
    # ponto de nascimento
    m.add(box("Spawn", 0, TOP + 0.4, 28, 10, 0.6, 10, (255, 200, 61), "SmoothPlastic", cls="SpawnLocation", Neutral=True, Duration=Int(0)))
    build_junkshop(m)
    build_arch(m)


def build_junkshop(m):
    """Ferro-Velho: balcão com toldo, placa e sucata; o ProximityPrompt vai no Attachment PromptPoint."""
    shop = Inst("Model", "JunkShop")
    cx, cz = -26.0, -24.0  # de costas para a borda da praça, frente para o chafariz (+Z)
    vbox(shop, "Back", cx, TOP + 4.05, cz - 3.5, 14, 7.9, 0.8, (110, 105, 100), "CorrodedMetal")
    for k in (-1, 1):
        vbox(shop, "Side", cx + k * 6.4, TOP + 4.2, cz - 0.9, 0.8, 7.8, 5.4, (110, 105, 100), "CorrodedMetal")
    counter = vbox(shop, "Counter", cx, TOP + 1.6, cz + 1.5, 13, 3.2, 2.4, (90, 70, 55), "WoodPlanks")
    counter.add(Inst("Attachment", "PromptPoint", CFrame=CF(0, 2.6, 1.4)))
    vbox(shop, "Awning", cx, TOP + 8.3, cz - 0.2, 15, 0.6, 7, (200, 60, 50))
    for k in range(4):
        pbox(shop, "AwningStripe", cx - 5.6 + k * 3.75, TOP + 8.65, cz - 0.2, 1.8, 0.1, 7, (250, 245, 235))
    text_board(shop, "Title", cx, TOP + 10.2, cz + 3.0, 12, 2.4, 0.4, (40, 40, 48), "FERRO-VELHO", (255, 200, 61))
    # sucata em cima e ao lado do balcão
    vbox(shop, "Scrap", cx - 3, TOP + 3.65, cz + 1.5, 2, 0.9, 1.6, (150, 90, 60), "CorrodedMetal")
    cyl(shop, "ScrapPiston", cx + 2, TOP + 3.7, cz + 1.5, 1, 1.2, (170, 170, 180), "Metal")
    for k in range(3):
        cyl(shop, "Barrel", cx + 9 + (k % 2) * 2.4, TOP + 1.1 + (k // 2) * 2.2, cz - 1, 2.2, 2, (200, 70, 50), "CorrodedMetal")
    vbox(shop, "Crate", cx - 9, TOP + 1.2, cz - 1, 2.4, 2.4, 2.4, (150, 105, 65), "WoodPlanks")
    vbox(shop, "Crate", cx - 9, TOP + 3.6, cz - 1, 1.6, 2.4, 1.6, (150, 105, 65), "WoodPlanks")
    m.add(shop)


def build_arch(m):
    """Arco na boca da avenida com o nome do jogo (a placa olha para a praça)."""
    ax = X0 + 2
    for k in (-1, 1):
        vbox(m, "ArchPillar", ax, FLOOR + 8, k * 24, 3, 16, 3, (225, 225, 232), "Concrete")
    text_board(m, "ArchTitle", ax, FLOOR + 16 + 3.05, 0, 51, 6, 1.6, (22, 33, 62), "AVENIDA DO ASSALTO", (255, 200, 61), ry=90)


# ------------------------------------------------------------------ avenida, terrenos, zonas

def build_avenue(m):
    L = MAP["AvenueLength"]
    W = MAP["AvenueWidth"]
    m.add(box("Avenue", X0 + L / 2, ROAD - 0.5, 0, L, 1, W, (58, 58, 66), "Asphalt"))
    m.add(box("Apron", X0 - 3.5, ROAD - 0.5, 0, 7, 1, W, (58, 58, 66), "Asphalt"))
    for k in (-1, 1):
        vbox(m, "Curb", X0 + L / 2, 0.25 - 0.325, k * (W / 2 + 2), L, 0.65, 4, (170, 170, 176), "Concrete")
    for i in range(64):
        pbox(m, "Dash", X0 + 12 + i * 25, ROAD + 0.025, 0, 8, 0.05, 0.6, (255, 215, 80))


def build_plot(i, ang):
    R = MAP["PlotRadius"]
    th = math.radians(ang)
    cx, cz = round(R * math.cos(th), 3), round(R * math.sin(th), 3)
    ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
    r = math.radians(ry)
    xa, za = (math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r))  # eixos locais (X: tangente, Z: frente) no mundo

    def L(u, w):
        return cx + u * xa[0] + w * za[0], cz + u * xa[1] + w * za[1]

    def B(parent, name, u, y, w, su, sy, sw, color, mat="SmoothPlastic", **kw):
        x, z = L(u, w)
        return vbox(parent, name, x, y, z, su, sy, sw, color, mat, ry=ry, **kw)

    pw, pd = MAP["PlotWidth"], MAP["PlotDepth"]
    plot = Inst("Model", f"Plot{i}", attributes={"Index": i, "AngleDeg": ang})
    B(plot, "Ground", 0, TOP - 0.5, 0, pw, 1, pd, (110, 175, 90), "Grass")
    x, z = L(0, 0)
    bounds = ghost(plot, "Bounds", x, TOP + 20, z, pw, 40, pd, ry=ry)
    # caminho do portão até a casa, pátio da casa e terra da farm
    B(plot, "Walk", 0, TOP + 0.05, 17, 8, 0.1, 36, (200, 195, 185), "Concrete")
    B(plot, "HousePad", 0, TOP + 0.05, -14, 30, 0.1, 24, (165, 160, 152), "Concrete")
    B(plot, "FarmPad", -20, TOP + 0.05, 8, 14, 0.1, 18, (120, 90, 62), "Ground")
    # estacas coloridas nos cantos (cada terreno tem a sua cor)
    flag = [(255, 90, 80), (255, 160, 60), (255, 220, 70), (90, 200, 110), (60, 190, 230), (110, 120, 250), (230, 110, 220)][i - 1]
    for su in (-1, 1):
        for sw in (-1, 1):
            B(plot, "Stake", su * 29, TOP + 1.5, sw * 34, 0.8, 3, 0.8, flag)
    # caminho da praça até a frente do terreno
    mid = (MAP["PlazaRadius"] + R - pd / 2) / 2
    plen = R - pd / 2 - MAP["PlazaRadius"]
    px, pz = mid * math.cos(th), mid * math.sin(th)
    vbox(plot, "PlazaPath", px, TOP - 0.15, pz, 8, 0.3, plen, (200, 195, 185), "Concrete", ry=ry)
    # âncoras: Part invisível no centro do terreno, orientada como o terreno (frente = +Z local)
    anchors = ghost(plot, "Anchors", x, TOP, z, 1, 0.2, 1, ry=ry)
    for name, (u, y, w) in dict(House=(0, 0, -14), Door=(0, 0, -2), Vault=(0, 1, -14), Farm=(-20, 0, 8), Gate=(0, 0, 34), Sign=(0, 24, -14), Spawn=(0, 0, 24)).items():
        anchors.add(Inst("Attachment", name, CFrame=CF(u, y, w)))
    return plot


def build_zone_parts(zones):
    for n in range(1, MAP["ZoneCount"] + 1):
        x0 = zone_x0(n)
        z = ghost(zones, f"Zone{n}", x0 + ZL / 2, 30, 0, ZL, 60, ZW)
        z.attributes["Zone"] = n


def build_edges(m):
    """Muros invisíveis no limite do mundo e a barreira sólida no fim da zona 5."""
    walls = [
        ("EdgeN", (720, 40, -EDGE), (1962, 80, 2)), ("EdgeS", (720, 40, EDGE), (1962, 80, 2)),
        ("EdgeW", (-EDGE, 40, 0), (2, 80, 2 * EDGE)), ("EdgeE", (X0 + MAP["AvenueLength"] + 55, 40, 0), (2, 80, 2 * EDGE)),
    ]
    for name, (cx, cy, cz), (sx, sy, sz) in walls:
        wall(m, name, cx, cy, cz, sx, sy, sz)
    # barreira: vai de um muro ao outro, 14 de altura
    bx = X0 + 5 * ZL
    m.add(box("Barrier", bx, 7, 0, 2, 14, 2 * EDGE, (150, 150, 158), "Concrete"))
    for k in range(30):
        c = (230, 60, 50) if k % 2 == 0 else (250, 250, 250)
        pbox(m, "BarrierStripe", bx - 1.2, 3.2, -58.5 + k * 4, 0.3, 2.4, 4, c)
    for k in (-1, 1):
        pbox(m, "BarrierPost", bx - 1.4, 7, k * 18, 0.4, 14, 1.0, (255, 200, 61), "Metal")
    text_board(m, "BarrierSign", bx - 1.45, 9.4, 0, 30, 6, 0.4, (255, 200, 61), "EM BREVE", (40, 40, 48), ry=90, attrs={"TextKey": "SOON"})


def build_world():
    m = Inst("Model", "Map")
    # chão do mundo e piso do lado oeste (a praça e os terrenos)
    m.add(box("BaseGround", (X0 + MAP["AvenueLength"] + 55 - EDGE) / 2, -1, 0, X0 + MAP["AvenueLength"] + 55 + EDGE, 2, 2 * EDGE, (95, 150, 80), "Grass"))
    floor_tiles(m, -EDGE + 1, X0 + EDGE - 1.05, ZONE_COLORS[1][0], "Grass", z_lo=-EDGE + 1, z_hi=EDGE - 1, cols=6, rows=8, name="WestFloor")
    build_plaza(m)
    build_avenue(m)

    pl = Placer()
    for sid in SHOPS:
        pl.reserve(*shops.footprint(sid))
    for n in range(1, MAP["ZoneCount"] + 1):
        decor = Inst("Model", f"Zone{n}Decor")
        BIOMES[n](decor, pl, zone_x0(n))
        m.add(decor)
    build_edges(m)

    plots = Inst("Folder", "Plots")
    for i, ang in enumerate(MAP["PlotAngles"], 1):
        plots.add(build_plot(i, ang))
    zones = Inst("Folder", "Zones")
    build_zone_parts(zones)
    return [m, plots, zones, shops.build_shops()]
