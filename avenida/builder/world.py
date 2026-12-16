"""
O mapa do Avenida do Assalto (GDD 4 e 13.1): praça, 7 terrenos, avenida, 8 zonas com bioma, obras das zonas 6 a 8
e o horizonte (skyline.py). Os props que se repetem estão em decor.py.

Alturas (topo das peças): chão base 0, piso das zonas 0,05, praça 0,10 a 0,30 (anéis), terrenos 0,10, pista 0,12,
calçada 0,30. Peças encostadas ficam afastadas 0,05 stud ou com as faces viradas para lados opostos (ver check_overlaps
em common.py). Decoração não colide, a não ser postes, prédios, pilares e troncos grossos (decor.py).
"""
import math

import decor
import shops
import skyline
from common import MAP, RNG, SHOPS, ZONE_COLORS, box, ghost, part, wall
from decor import B, C, D, FLOOR, SIDEWALK, Wg, frame, sign
from rbxlx import CF, Inst, Int

TOP = 0.10  # topo da praça (borda) e dos terrenos
ROAD = 0.12  # topo da pista

ZL = MAP["ZoneLength"]
ZW = MAP["ZoneWidth"]
X0 = MAP["AvenueStartX"]
HALF = ZW // 2
ROAD_HALF = MAP["AvenueWidth"] // 2
EDGE = 260  # limite do mundo (muros invisíveis)
WALK0, WALK1 = ROAD_HALF + 0.9, 23.95  # calçada: |z| de 18,9 a 23,95 (as lojas começam em 24)
LAMP_Z = (WALK0 + WALK1) / 2
BARRIER_X = X0 + 5 * ZL
ZONE_SIGNS = {1: ("1 · BAIRRO", "ZONE_1"), 2: ("2 · PRAIA", "ZONE_2"), 3: ("3 · DESERTO", "ZONE_3"),
              4: ("4 · CIDADE NEON", "ZONE_4"), 5: ("5 · BAIRRO NOBRE", "ZONE_5")}


def zone_x0(n):
    return X0 + ZL * (n - 1)


class Placer:
    """Guarda retângulos já ocupados (x, z) para os enfeites das zonas não se sobreporem."""

    def __init__(self):
        self.rects = []

    def reserve(self, cx, cz, w, d, m=0.0):
        self.rects.append((cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m))

    def free(self, cx, cz, w, d, m=1.5):
        x0, z0, x1, z1 = cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m
        return all(x1 <= r[0] or x0 >= r[2] or z1 <= r[1] or z0 >= r[3] for r in self.rects)

    def spot(self, zx0, w, d, zlo, zhi, side, margin=1.5, tries=40, xpad=3):
        """Sorteia um lugar livre w x d na faixa |z| entre zlo e zhi do lado `side` da zona que começa em zx0
        (a pelo menos xpad das pontas da zona)."""
        for _ in range(tries):
            cx = RNG.uniform(zx0 + w / 2 + xpad, zx0 + ZL - w / 2 - xpad)
            cz = side * RNG.uniform(zlo + d / 2, zhi - d / 2)
            if self.free(cx, cz, w, d, margin):
                self.reserve(cx, cz, w, d)
                return cx, cz
        return None


class Keepout:
    """Lugares proibidos no lado oeste (praça, terrenos, caminhos, cerca viva) e o que já foi posto (círculos)."""

    def __init__(self):
        self.circles = []
        self.rects = []
        self.rings = []

    def circle(self, x, z, r):
        self.circles.append((x, z, r))

    def rect(self, cx, cz, ang, ha, hb):
        """Retângulo com meio-comprimento ha no rumo `ang` (graus, no plano XZ) e meia-largura hb."""
        a = math.radians(ang)
        self.rects.append((cx, cz, math.cos(a), math.sin(a), ha, hb))

    def ring(self, r0, r1, a0, a1):
        self.rings.append((r0, r1, a0, a1))

    def free(self, x, z, r):
        if not (-EDGE + 4 + r < x < X0 - 4 - r and abs(z) < EDGE - 4 - r):
            return False
        for cx, cz, cr in self.circles:
            if math.hypot(x - cx, z - cz) < cr + r:
                return False
        for cx, cz, ax, az, ha, hb in self.rects:
            dx, dz = x - cx, z - cz
            if abs(dx * ax + dz * az) < ha + r and abs(-dx * az + dz * ax) < hb + r:
                return False
        rr, ang = math.hypot(x, z), math.degrees(math.atan2(z, x)) % 360
        for r0, r1, a0, a1 in self.rings:
            if r0 - r < rr < r1 + r and a0 <= ang <= a1:
                return False
        return True

    def copy(self):
        k = Keepout()
        k.circles, k.rects, k.rings = list(self.circles), list(self.rects), list(self.rings)
        return k

    def spot(self, x0, x1, z0, z1, r, tries=60, pred=None):
        for _ in range(tries):
            x, z = RNG.uniform(x0, x1), RNG.uniform(z0, z1)
            if (pred is None or pred(x, z)) and self.free(x, z, r):
                self.circle(x, z, r)
                return x, z
        return None


def floor_tiles(m, x0, width, color, material, z_lo=-(EDGE - 1), z_hi=EDGE - 1, cols=4, rows=6, name="Floor"):
    if x0 == X0:  # a pista começa em x = 45: o piso da zona 1 recua 0,05 para as faces não coincidirem
        x0, width = x0 + 0.05, width - 0.05
    if x0 + width == X0 + MAP["AvenueLength"]:  # idem no fim da pista
        width -= 0.05
    tw = width / cols
    td = (z_hi - z_lo) / rows
    for i in range(cols):
        for j in range(rows):
            D(m, name, x0 + tw * (i + 0.5), FLOOR - 0.25, z_lo + td * (j + 0.5), tw, 0.5, td, color, material, solid=True, shadow=False)


def patches(m, pl, x0, colors, n, mat="Grass", zlo=26, zhi=250):
    """Manchas de chão em 2 ou 3 tons (cada uma num lugar livre do Placer, sem se sobrepor)."""
    for _ in range(n):
        w, d = RNG.uniform(10, 26), RNG.uniform(8, 20)
        ry = RNG.uniform(-12, 12)
        c, s_ = abs(math.cos(math.radians(ry))), abs(math.sin(math.radians(ry)))
        side = RNG.choice((-1, 1))
        s = pl.spot(x0, w * c + d * s_, w * s_ + d * c, zlo, zhi, side, 0.5)
        if s:
            decor.grass_patch(m, s[0], s[1], w, d, ry, RNG.choice(colors), mat=mat)


# ------------------------------------------------------------------ casas e prédios das zonas

def house(m, cx, cz, side, w, d, h, wall_c, roof_c, trim=(250, 248, 240), chimney=True):
    """Casinha de frente para a pista: telhado de duas águas (cunhas), chaminé, porta, janelas com moldura e degrau."""
    f = -side  # a frente olha para a pista
    zf = cz + f * d / 2
    D(m, "HouseBody", cx, FLOOR + h / 2, cz, w, h, d, wall_c, solid=True)
    rh = min(w, d) * 0.34
    front_ry = 0 if f < 0 else 180
    for k, ry in ((1, front_ry), (-1, front_ry + 180)):  # água da frente e água de trás
        Wg(m, "Roof", cx, FLOOR + h + rh / 2, cz + k * f * (d + 2) / 4, w + 2, rh, (d + 2) / 2, roof_c, ry=ry, shadow=True)
    if chimney:
        D(m, "Chimney", cx + w / 4, FLOOR + h + rh * 0.55 + 0.9, cz - f * d / 4, 1.6, rh * 0.9 + 1.8, 1.6, (160, 92, 72), "Brick", shadow=True)
    D(m, "DoorFrame", cx, FLOOR + 2.8, zf + f * 0.1, 3.8, 5.6, 0.2, trim)
    D(m, "Door", cx, FLOOR + 2.55, zf + f * 0.3, 3.0, 5.0, 0.2, RNG.choice([(110, 70, 45), (60, 110, 150), (60, 120, 80)]), "Wood")
    for k in (-1, 1):
        x = cx + k * w / 3.2
        D(m, "WindowFrame", x, FLOOR + h * 0.58, zf + f * 0.1, 3.4, 3.4, 0.2, trim)
        D(m, "Window", x, FLOOR + h * 0.58, zf + f * 0.3, 2.6, 2.6, 0.2, (175, 215, 235), exact=True)
    D(m, "Step", cx, FLOOR + 0.2, zf + f * 1.2, 5, 0.4, 1.9, (200, 195, 185), "Concrete")


def mansion(m, cx, cz, side, pal):
    """Mansão do Bairro Nobre: dois andares, pórtico com 4 colunas, frontão em cunhas, escada e janelas."""
    f = -side
    w, d, h = 30, 20, 13
    zf = cz + f * d / 2
    white, gold = pal[1], pal[2]
    D(m, "Mansion", cx, FLOOR + h / 2, cz, w, h, d, white, solid=True)
    D(m, "MansionRoof", cx, FLOOR + h + 0.6, cz, w + 2, 1.2, d + 2, (70, 80, 95), "Slate", shadow=True)
    D(m, "MansionTop", cx, FLOOR + h + 1.2 + 2, cz, w - 10, 4, d - 6, white, shadow=True)
    D(m, "MansionTopRoof", cx, FLOOR + h + 5.2 + 0.4, cz, w - 8, 0.8, d - 4, (70, 80, 95), "Slate", shadow=True)
    # pórtico: laje e frontão triangular apoiados em 4 colunas
    pz = zf + f * 3.5
    D(m, "PorchFloor", cx, FLOOR + 0.35, pz, 16, 0.7, 7, (235, 232, 225), "Marble")
    D(m, "PorchStep", cx, FLOOR + 0.15, zf + f * 7.75, 12, 0.3, 1.4, (235, 232, 225), "Marble")
    for k in range(4):
        C(m, "Column", cx - 6 + k * 4, FLOOR + 0.7 + 4.4, pz + f * 2.5, 8.8, 1.3, white, "Marble", solid=True)
    D(m, "PorchRoof", cx, FLOOR + 9.5 + 0.4, pz, 16.6, 0.8, 7.4, gold, "Metal", shadow=True)
    for k in (-1, 1):  # cunhas de lado (o triângulo olha para a frente), cada uma descendo para fora
        Wg(m, "Pediment", cx + k * 4.15, FLOOR + 10.35 + 1.6, pz, 7.2, 3.2, 8.3, white, ry=90 if k < 0 else -90, shadow=True)
    D(m, "Door", cx, FLOOR + 0.7 + 3, zf + f * 0.15, 4, 6, 0.3, (90, 60, 40), "Wood")
    for k in (-1, 1):
        for fl in range(2):
            x = cx + k * (8 + fl * 0 + 3.5)
            D(m, "WindowFrame", x, FLOOR + 3.6 + fl * 5.6, zf + f * 0.1, 3.4, 4.2, 0.2, gold, "Metal")
            D(m, "Window", x, FLOOR + 3.6 + fl * 5.6, zf + f * 0.3, 2.6, 3.4, 0.2, (175, 215, 235), exact=True)


def neon_tower(m, cx, cz, side, w, d, h, neon):
    """Prédio da Cidade Neon: faixas de janela em neon na frente, faixa vertical na quina, letreiro e antena no topo."""
    f = -side
    zf = cz + f * d / 2
    D(m, "Tower", cx, FLOOR + h / 2, cz, w, h, d, (34, 34, 50), "Concrete", solid=True)
    c1, c2 = RNG.sample(neon, 2)
    rows = int((h - 8) // 6)
    for k in range(rows):
        D(m, "WindowBand", cx, FLOOR + 6 + k * 6, zf + f * 0.15, w - 3, 1.2 if k % 2 else 0.8, 0.3, c1 if k % 3 else c2, "Neon", exact=True, shadow=False)
    D(m, "CornerNeon", cx + (w / 2 + 0.15) * RNG.choice((-1, 1)), FLOOR + h / 2, zf - f * 1.2, 0.3, h - 4, 0.6, c2, "Neon", exact=True, shadow=False)
    D(m, "RoofBox", cx - w / 4, FLOOR + h + 1.2, cz, 5, 2.4, 5, (50, 50, 66), "Metal")
    D(m, "RoofSign", cx + w / 5, FLOOR + h + 2.05, zf - f * 2.5, w * 0.45, 4, 0.6, c1, "Neon", exact=True)
    C(m, "Antenna", cx - w / 4, FLOOR + h + 2.4 + 4, cz, 8, 0.35, (160, 160, 170), "Metal", shadow=False)
    B(m, "AntennaLight", cx - w / 4, FLOOR + h + 10.6, cz, 0.8, (255, 60, 80), "Neon", exact=True)


# ------------------------------------------------------------------ obras (zonas 6 a 8)

def cone(m, x, z):
    D(m, "ConeBase", x, FLOOR + 0.15, z, 2, 0.3, 2, (40, 40, 44))
    D(m, "Cone", x, FLOOR + 0.3 + 0.9, z, 1.2, 1.8, 1.2, (255, 120, 30))
    D(m, "ConeStripe", x, FLOOR + 0.3 + 0.95, z, 1.3, 0.4, 1.3, (255, 255, 255), exact=True)
    D(m, "ConeTip", x, FLOOR + 0.3 + 2.2, z, 0.7, 0.8, 0.7, (255, 120, 30))


def barrier_board(m, x, z, y0=FLOOR):
    """Cavalete listrado vermelho e branco."""
    for k in range(3):
        c = (230, 60, 50) if k % 2 == 0 else (245, 245, 245)
        D(m, "BarStripe", x - 2 + k * 2 + 1, y0 + 2.4, z, 2, 1.2, 0.4, c)
    for k in (-1, 1):
        D(m, "BarLeg", x + k * 2.6, y0 + 1.4, z, 0.4, 2.8, 0.6, (90, 90, 100), "Metal")


def scaffold(m, cx, cz, w, d, h):
    for sx in (-1, 1):
        for sz in (-1, 1):
            D(m, "ScPole", cx + sx * w / 2, FLOOR + h / 2, cz + sz * d / 2, 0.5, h, 0.5, (200, 200, 208), "Metal", shadow=True)
    for lv in range(1, int(h // 6) + 1):
        y = FLOOR + lv * h / (int(h // 6) + 1)
        D(m, "ScPlank", cx, y, cz, w - 0.5, 0.3, d - 0.5, (170, 130, 80), "WoodPlanks", shadow=True)
        for sz in (-1, 1):
            D(m, "ScRail", cx, y + 1.1, cz + sz * d / 2, w, 0.3, 0.3, (230, 190, 40), "Metal", shadow=True)


def skeleton(m, cx, cz, w, h, color):
    """Prédio em construção: pilares e lajes de concreto (aparece de longe, por cima da barreira)."""
    floors = int(h // 8)
    for sx in (-1, 1):
        for sz in (-1, 1):
            D(m, "Column", cx + sx * (w / 2 - 1), FLOOR + h / 2, cz + sz * (w / 2 - 1), 1.6, h, 1.6, color, "Concrete", shadow=True)
    for lv in range(1, floors + 1):
        D(m, "FloorSlab", cx, FLOOR + lv * 8, cz, w, 0.8, w, (150, 155, 165), "Concrete", shadow=True)


def dirt(m, cx, cz, color=(110, 80, 55)):
    D(m, "Dirt", cx, FLOOR + 1, cz, 14, 2, 10, color, "Ground", shadow=True)
    D(m, "Dirt", cx, FLOOR + 3, cz, 9, 2, 6, color, "Ground", shadow=True)
    D(m, "Dirt", cx, FLOOR + 5, cz, 4, 2, 3, color, "Ground", shadow=True)


def crane(m, cx, cz, h=52, color=(240, 190, 40)):
    """Guindaste de torre (alto: aparece de longe, por cima da barreira)."""
    D(m, "CraneBase", cx, FLOOR + 1, cz, 8, 2, 8, (90, 90, 100), "Concrete", shadow=True)
    D(m, "CraneTower", cx, FLOOR + 2 + h / 2, cz, 2.4, h, 2.4, color, "Metal", shadow=True)
    for k in range(int(h // 6)):
        D(m, "CraneBrace", cx, FLOOR + 5 + k * 6, cz, 2.9, 0.4, 2.9, (200, 150, 30), "Metal", shadow=False)
    top = FLOOR + 2 + h
    D(m, "CraneJib", cx + 12, top + 0.9, cz, 36, 1.8, 1.8, color, "Metal", shadow=True)
    D(m, "CraneCounterJib", cx - 9, top + 0.9, cz, 14, 1.4, 1.4, color, "Metal", shadow=True)
    D(m, "CraneWeight", cx - 13, top - 1.2, cz, 4, 3, 3, (90, 90, 100), "Concrete", shadow=True)
    D(m, "CraneCab", cx + 1.8, top - 1.4, cz, 3, 3, 3, (60, 70, 90), shadow=True)
    D(m, "CranePeak", cx, top + 4.5, cz, 1.2, 5.4, 1.2, color, "Metal", shadow=True)
    D(m, "CraneCable", cx + 26, top - 7.1, cz, 0.2, 14, 0.2, (40, 40, 44), "Metal")
    D(m, "CraneHook", cx + 26, top - 14.4, cz, 1.4, 0.6, 1.4, (40, 40, 44), "Metal")
    D(m, "CraneLoad", cx + 26, top - 15.9, cz, 8, 2.4, 2.4, (200, 90, 50), "Metal", shadow=True)


def soon_sign(m, cx, cz, side):
    """Placa "Em breve" virada para a pista (a tela troca o texto pela chave SOON)."""
    ry = 0 if side > 0 else 180
    for k in (-1, 1):
        D(m, "SignPost", cx + k * 10, FLOOR + 4, cz, 0.8, 8, 0.8, (90, 90, 100), "Metal", shadow=True)
    sign(m, "SoonSign", cx, FLOOR + 9.4, cz, 26, 6, 0.6, (255, 200, 61), "EM BREVE", (40, 40, 48), ry, key="SOON", shadow=True)


def construction(m, pl, zone, x0, pal):
    """Canteiro de obras das zonas 6 a 8 (atrás da barreira de 14 studs): andaimes, terra, prédios em obra,
    guindastes altos e a placa. Os cones e cavaletes ficam na frente da barreira (build_edges)."""
    for side in (-1, 1):
        s = pl.spot(x0, 14, 10, 40, 100, side, 3.0)
        if s:
            scaffold(m, s[0], s[1], 12, 8, RNG.choice((12, 18)))
        s = pl.spot(x0, 22, 22, 45, 110, side, 3.0)
        if s:
            skeleton(m, s[0], s[1], 20, RNG.choice((24, 32, 40)), pal[-1] if zone != 7 else (140, 150, 165))
        s = pl.spot(x0, 14, 10, 40, 110, side, 3.0)
        if s:
            dirt(m, *s, color=pal[1] if zone == 8 else (110, 80, 55))
        s = pl.spot(x0, 10, 10, 60, 115, side, 3.0)
        if s:
            crane(m, *s, h=RNG.choice((44, 52, 60)))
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
    patches(m, pl, x0, [(118, 190, 90), (80, 150, 68), (135, 185, 85)], 16)
    walls = [pal[1], (250, 240, 215), (240, 225, 200), (255, 245, 230)]
    roofs = [pal[2], (185, 70, 55), (210, 85, 60)]
    # marcos: campinho de futebol, árvore grande com casa na árvore e parquinho
    s = pl.spot(x0, 44, 28, 34, 70, -1, 2.0)
    if s:
        x, z = s
        D(m, "Pitch", x, FLOOR + 0.04, z, 40, 0.08, 24, (90, 175, 80), "Grass", shadow=False)
        for dz in (-11.6, 11.6):
            D(m, "PitchLine", x, FLOOR + 0.1, z + dz, 40, 0.04, 0.4, (250, 250, 250), exact=True, shadow=False)
        for dx in (-19.6, 0, 19.6):
            D(m, "PitchLine", x + dx, FLOOR + 0.1, z, 0.4, 0.04, 22.8, (250, 250, 250), exact=True, shadow=False)
        for k in (-1, 1):
            for dz in (-3, 3):
                D(m, "GoalPost", x + k * 20.6, FLOOR + 1.6, z + dz, 0.4, 3.2, 0.4, (250, 250, 250), exact=True, solid=True)
            D(m, "GoalBar", x + k * 20.6, FLOOR + 3.4, z, 0.4, 0.4, 6.4, (250, 250, 250), exact=True)
    s = pl.spot(x0, 22, 22, 30, 70, 1, 2.0)
    if s:
        x, z = s
        decor.tree(m, x, z, FLOOR, 2.1, "round", leaf=(70, 150, 60))
        D(m, "Branch", x + 3.6, FLOOR + 8.2, z, 5.6, 0.8, 0.8, (110, 76, 48), "Wood", shadow=True)
        D(m, "SwingRope", x + 5.6, FLOOR + 5.6, z, 0.15, 4.4, 0.15, (90, 80, 60))
        C(m, "TireSwing", x + 5.6, FLOOR + 2.4, z, 0.8, 2.4, (40, 40, 44), "Slate", axis="z")
        decor.bench(m, x - 6, z + 5, 120)
    s = pl.spot(x0, 22, 12, 34, 80, 1, 2.0)
    if s:
        x, z = s
        D(m, "SlideDeck", x - 3, FLOOR + 4, z, 3, 0.5, 3, (255, 200, 61), exact=True, shadow=True)
        for dx, dz in ((-1.3, -1.3), (-1.3, 1.3), (1.3, -1.3), (1.3, 1.3)):
            D(m, "SlideLeg", x - 3 + dx, FLOOR + 1.9, z + dz, 0.3, 3.8, 0.3, (60, 120, 220), "Metal", exact=True)
        Wg(m, "Slide", x + 1.5, FLOOR + 2.0, z, 2.2, 3.8, 6, (60, 190, 230), ry=-90, exact=True, shadow=True)
        for dx in (6.0, 9.5):
            D(m, "SwingPost", x + dx, FLOOR + 2.6, z - 2.6, 0.35, 5.2, 0.35, (255, 90, 80), "Metal", exact=True, solid=True)
            D(m, "SwingPost", x + dx, FLOOR + 2.6, z + 2.6, 0.35, 5.2, 0.35, (255, 90, 80), "Metal", exact=True, solid=True)
            D(m, "SwingBar", x + dx, FLOOR + 5.35, z, 0.35, 0.3, 5.6, (255, 90, 80), "Metal", exact=True)
            D(m, "SwingSeat", x + dx, FLOOR + 1.3, z, 1.4, 0.2, 0.7, (255, 200, 61), exact=True)
            D(m, "SwingRope", x + dx, FLOOR + 3.3, z, 0.12, 3.9, 0.12, (60, 60, 60))
    for side in (-1, 1):
        for _ in range(10):
            w, d, h = RNG.uniform(12, 16), RNG.uniform(11, 15), RNG.uniform(6, 8)
            s = pl.spot(x0, w + 4, d + 6, 30, 235, side, 2.0)
            if s:
                house(m, s[0], s[1], side, w, d, h, RNG.choice(walls), RNG.choice(roofs))
                fx = s[0] + RNG.choice((-1, 1)) * (w / 2 + 1.6)
                decor.mailbox(m, fx, s[1] - side * (d / 2 + 2), 0 if side < 0 else 180)
        for _ in range(14):
            s = pl.spot(x0, 8, 8, 28, 245, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(0.9, 1.4), RNG.choice(("round", "round", "block")))
        for _ in range(8):
            s = pl.spot(x0, 3, 3, 26, 200, side, 0.5)
            if s:
                decor.bush(m, *s, FLOOR, RNG.uniform(2.2, 3.2))
        for _ in range(9):
            s = pl.spot(x0, 3, 3, 26, 160, side, 0.5)
            if s:
                decor.flowers(m, *s, FLOOR, 3)
        for _ in range(2):
            s = pl.spot(x0, 8, 3, 26, 60, side, 1.0)
            if s:
                decor.flowerbed(m, s[0], s[1], 7, 2.6)


def biome_praia(m, pl, x0):
    pal = ZONE_COLORS[2]
    shore = 78
    floor_tiles(m, x0, ZL, pal[0], "Sand", z_lo=-shore, z_hi=shore, rows=2)
    for side in (-1, 1):
        lo, hi = (shore, EDGE - 1) if side > 0 else (-(EDGE - 1), -shore)
        floor_tiles(m, x0, ZL, (30, 140, 160), "Sand", z_lo=lo, z_hi=hi, rows=2, name="Seabed")
        # mar: água translúcida por cima do fundo, espuma na beira e ondas
        mid = side * (shore + EDGE - 1) / 2
        D(m, "Sea", x0 + ZL / 2, FLOOR + 0.25, mid, ZL - 0.1, 0.4, EDGE - 1 - shore - 0.1, (46, 200, 215), "Glass", transparency=0.3, exact=True, shadow=False)
        D(m, "Foam", x0 + ZL / 2, FLOOR + 0.5, side * (shore + 1.2), ZL - 0.2, 0.12, 2.4, pal[2], exact=True, shadow=False)
        for k in range(10):
            D(m, "Wave", RNG.uniform(x0 + 20, x0 + ZL - 20), FLOOR + 0.48 + 0.01 * k, side * RNG.uniform(shore + 8, 240), RNG.uniform(14, 34), 0.08,
              RNG.uniform(0.8, 1.4), (235, 250, 255), ry=RNG.uniform(-10, 10), shadow=False)
        pl.reserve(x0 + ZL / 2, side * (shore + EDGE) / 2, ZL, EDGE - shore)
        for _ in range(7):
            s = pl.spot(x0, 9, 9, 28, shore - 6, side, 1.0)
            if s:
                decor.palm(m, *s, FLOOR, RNG.uniform(0.95, 1.25))
        for _ in range(5):
            s = pl.spot(x0, 8, 8, 28, shore - 4, side, 0.8)
            if s:
                x, z = s
                c1 = RNG.choice([(255, 111, 181), (255, 200, 61), pal[1], (255, 90, 80)])
                C(m, "UmbrellaPole", x, FLOOR + 3.2, z, 6.4, 0.4, (240, 240, 240), shadow=False)
                C(m, "Umbrella", x, FLOOR + 6.6, z, 0.6, 8, c1, exact=True, shadow=True)
                C(m, "UmbrellaTop", x, FLOOR + 7.05, z, 0.3, 4, (255, 255, 255), exact=True)
                D(m, "Towel", x + 3, FLOOR + 0.06, z, 2.2, 0.12, 4.4, RNG.choice([(255, 111, 181), (255, 255, 255), (255, 200, 61), (60, 190, 230)]), "Fabric")
        # marco: torre de salva-vidas (uma de cada lado), virada para o mar
        s = pl.spot(x0, 8, 8, 46, shore - 6, side, 2.0)
        if s:
            x, z = s
            for dx, dz in ((-2, -2), (-2, 2), (2, -2), (2, 2)):
                D(m, "TowerLeg", x + dx, FLOOR + 3, z + dz, 0.5, 6, 0.5, (250, 250, 250), "Wood", exact=True, solid=True)
            D(m, "TowerDeck", x, FLOOR + 6.2, z, 5.6, 0.4, 5.6, (230, 230, 230), "WoodPlanks", shadow=True)
            D(m, "TowerCabin", x, FLOOR + 7.9, z, 4.4, 3, 4.4, (240, 60, 50), shadow=True)
            Wg(m, "TowerRoof", x, FLOOR + 10.15, z - 1.3, 5.4, 1.5, 2.6, (250, 250, 250), ry=0, exact=True)
            Wg(m, "TowerRoof", x, FLOOR + 10.15, z + 1.3, 5.4, 1.5, 2.6, (250, 250, 250), ry=180, exact=True)
            D(m, "TowerLadder", x, FLOOR + 3.1, z - side * 3.0, 1.6, 6.2, 0.3, (200, 170, 120), "WoodPlanks")
            C(m, "FlagPole", x + 2.5, FLOOR + 6.4 + 3.5, z + 2.5, 7, 0.25, (230, 230, 230), shadow=False)
            D(m, "Flag", x + 2.5, FLOOR + 12.6, z + 3.5, 0.1, 1.2, 1.8, (255, 200, 61), exact=True)
        for _ in range(2):
            s = pl.spot(x0, 12, 12, 34, shore - 6, side, 1.5)
            if s:
                x, z = s
                zf = z - side * 5
                D(m, "HutBody", x, FLOOR + 3, z, 10, 6, 10, pal[2], solid=True)
                D(m, "HutRoof", x, FLOOR + 6.7, z, 12.5, 1.4, 12.5, (205, 170, 105), "Fabric", shadow=True)
                D(m, "HutRoofTop", x, FLOOR + 8.0, z, 7, 1.2, 7, (215, 180, 115), "Fabric", shadow=True)
                D(m, "HutDoor", x, FLOOR + 0.1 + 2.2, zf - side * 0.15, 3, 4.4, 0.3, pal[1], exact=True)
                decor.awning(m, x, FLOOR + 5.2, zf - side * 1.6, 8, 3, [pal[1], (255, 255, 255)], ry=0 if side > 0 else 180)
        for _ in range(3):
            s = pl.spot(x0, 5, 5, 28, shore - 4, side, 0.5)
            if s:
                D(m, "Castle", s[0], FLOOR + 0.8, s[1], 4, 1.6, 4, (230, 205, 140), "Sand", shadow=False)
                D(m, "Castle", s[0], FLOOR + 2.0, s[1], 2.4, 0.9, 2.4, (230, 205, 140), "Sand")
                D(m, "CastleFlag", s[0], FLOOR + 3.0, s[1], 0.5, 1.1, 0.1, (255, 90, 80), exact=True)
        # marco: vôlei de praia e píer com barco
        s = pl.spot(x0, 14, 10, 30, shore - 6, side, 1.5)
        if s:
            x, z = s
            for k in (-1, 1):
                D(m, "NetPost", x, FLOOR + 2.4, z + k * 5, 0.4, 4.8, 0.4, (250, 250, 250), exact=True, solid=True)
            D(m, "Net", x, FLOOR + 3.6, z, 0.1, 1.6, 9.6, (250, 250, 250), exact=True, transparency=0.2)
            B(m, "Ball", x + 3, FLOOR + 0.6, z + 1, 1.2, (255, 200, 61), exact=True)
        px = RNG.uniform(x0 + 30, x0 + ZL - 30)
        pz0, pz1 = side * (shore - 4), side * (shore + 40)
        D(m, "Pier", px, FLOOR + 1.3, (pz0 + pz1) / 2, 5, 0.4, abs(pz1 - pz0), (170, 125, 80), "WoodPlanks", shadow=True)
        for k in range(4):
            C(m, "PierPost", px + 2.8 * (1 if k % 2 else -1), FLOOR + 0.9, pz0 + side * (6 + k * 10), 2.2, 0.8, (120, 90, 60), "Wood")
        bz = (pz0 + pz1) / 2 + side * 6
        D(m, "BoatHull", px + 7, FLOOR + 0.95, bz, 4, 1.6, 11, (240, 240, 245), shadow=True)
        D(m, "BoatStripe", px + 9.05, FLOOR + 1.1, bz, 0.1, 0.5, 11.1, (200, 60, 50), exact=True)
        D(m, "BoatMast", px + 7, FLOOR + 5, bz, 0.4, 7, 0.4, (150, 110, 70), "Wood")
        Wg(m, "BoatSail", px + 7.3, FLOOR + 5.2, bz + side * 2, 0.2, 6, 4, (255, 255, 255), ry=180 if side > 0 else 0, exact=True)
        for _ in range(4):
            s = pl.spot(x0, 2, 2, 28, shore - 4, side, 0.5)
            if s:
                decor.flowers(m, *s, FLOOR, 2, 0.8, colors=[(255, 140, 180), (255, 220, 120)])


def biome_deserto(m, pl, x0):
    pal = ZONE_COLORS[3]
    floor_tiles(m, x0, ZL, pal[0], "Sand")
    patches(m, pl, x0, [(225, 140, 62), (245, 165, 85), (215, 130, 70)], 14, mat="Sand")
    sand = (225, 140, 62)
    for side in (-1, 1):
        # marcos: mesa de pedra grande, arco de rocha e caixa-d'água
        s = pl.spot(x0, 46, 34, 110, 200, side, 4.0)
        if s:
            x, z = s
            for i, (k, c) in enumerate(zip((1.0, 0.86, 0.74), ((190, 100, 70), (210, 120, 75), (225, 140, 85)))):
                D(m, "Mesa", x, FLOOR + 6 + i * 11, z, 42 * k, 12.2, 30 * k, c, "Sandstone", ry=i * 3, solid=True, shadow=True)
        s = pl.spot(x0, 26, 10, 40, 110, side, 3.0)
        if s:
            x, z = s
            for k in (-1, 1):
                D(m, "ArchRock", x + k * 9, FLOOR + 7, z, 6, 14, 7, (200, 110, 75), "Sandstone", ry=k * 4, solid=True, shadow=True)
            D(m, "ArchRock", x, FLOOR + 15.5, z, 26, 4.2, 6.4, (210, 120, 80), "Sandstone", ry=2, shadow=True)
            D(m, "ArchRock", x - 2, FLOOR + 18.2, z + 0.4, 15, 1.6, 4.6, (220, 135, 85), "Sandstone", ry=5, shadow=True)
        s = pl.spot(x0, 10, 10, 36, 100, side, 2.0)
        if s:
            x, z = s
            for dx, dz in ((-3, -3), (-3, 3), (3, -3), (3, 3)):
                D(m, "TankLeg", x + dx, FLOOR + 6, z + dz, 0.6, 12, 0.6, (120, 90, 70), "Wood", solid=True, shadow=True)
            C(m, "WaterTank", x, FLOOR + 15, z, 6, 9, (110, 160, 190), "Metal", solid=True, shadow=True)
            C(m, "TankRoof", x, FLOOR + 18.6, z, 1.2, 10, (190, 100, 70), "Metal", shadow=True)
            C(m, "TankRoofTop", x, FLOOR + 19.7, z, 1.0, 4, (190, 100, 70), "Metal")
            D(m, "TankLadder", x + 4.7, FLOOR + 8, z, 0.3, 16, 1.4, (90, 70, 60), "Metal")
        for _ in range(2):
            w, d = RNG.uniform(11, 14), RNG.uniform(11, 13)
            s = pl.spot(x0, w + 2, d + 4, 30, 100, side, 2.0)
            if s:
                x, z = s
                zf = z - side * d / 2
                D(m, "AdobeBody", x, FLOOR + 3.2, z, w, 6.4, d, pal[1], "Sandstone", solid=True)
                D(m, "AdobeRoof", x, FLOOR + 6.4 + 0.4, z, w + 1, 0.8, d + 1, (170, 90, 65), "Sandstone", shadow=True)
                D(m, "Door", x, FLOOR + 2.5, zf - side * 0.15, 3, 5, 0.3, (110, 70, 45), "Wood")
                D(m, "Window", x + w / 3.2, FLOOR + 4, zf - side * 0.15, 2.4, 2, 0.3, (90, 60, 45), "Wood")
                decor.awning(m, x, FLOOR + 5.4, zf - side * 1.3, 4.6, 2.4, [(90, 150, 80), (240, 230, 200)], ry=0 if side > 0 else 180)
        for _ in range(15):
            s = pl.spot(x0, 6, 6, 27, 240, side, 1.0)
            if s:
                decor.cactus(m, *s, FLOOR, RNG.uniform(0.9, 1.6), pal[2])
        for _ in range(12):
            s = pl.spot(x0, 5, 5, 27, 240, side, 0.5)
            if s:
                decor.rock(m, s[0], s[1], RNG.uniform(1.6, 4.0), FLOOR, (175, 105, 75), "Sandstone")
        for _ in range(4):
            s = pl.spot(x0, 2, 2, 27, 120, side, 0.5)
            if s:
                B(m, "Tumbleweed", s[0], FLOOR + 0.6, s[1], 1.4, (170, 130, 80), "Wood")
        for _ in range(2):
            s = pl.spot(x0, 24, 16, 40, 200, side, 2.0)
            if s:
                D(m, "Dune", s[0], FLOOR + 1.0, s[1], 24, 2, 16, sand, "Sand", ry=RNG.uniform(-8, 8), shadow=False)
                D(m, "Dune", s[0] + 2, FLOOR + 2.6, s[1], 14, 1.2, 9, sand, "Sand", ry=RNG.uniform(-8, 8))


def biome_neon(m, pl, x0):
    pal = ZONE_COLORS[4]
    floor_tiles(m, x0, ZL, pal[0], "Asphalt")
    neon = pal[1:]
    for side in (-1, 1):
        for _ in range(5):
            w, d, h = RNG.uniform(18, 26), RNG.uniform(16, 22), RNG.uniform(26, 56)
            s = pl.spot(x0, w + 3, d + 3, 30, 120, side, 2.0, xpad=18)
            if s:
                neon_tower(m, s[0], s[1], side, w, d, h, neon)
        for _ in range(3):
            w, d, h = RNG.uniform(22, 30), RNG.uniform(20, 26), RNG.uniform(40, 70)
            s = pl.spot(x0, w + 3, d + 3, 125, 240, side, 3.0, xpad=18)
            if s:
                neon_tower(m, s[0], s[1], side, w, d, h, neon)
        # outdoor (letreiro grande com texto) e letreiros verticais
        for text in RNG.sample(["24H", "ZAP!", "$$$", "NEON", "★★★"], 2):
            s = pl.spot(x0, 16, 3, 30, 70, side, 2.0)
            if s:
                x, z = s
                c = RNG.choice(neon)
                D(m, "BillboardPost", x, FLOOR + 7, z + side * 0.9, 1, 14, 1, (60, 60, 75), "Metal", solid=True, shadow=True)
                D(m, "BillboardFrame", x, FLOOR + 17, z + side * 0.4, 16, 7, 0.4, (40, 40, 52), "Metal", shadow=True)
                sign(m, "Billboard", x, FLOOR + 17, z, 15, 6, 0.4, c, text, (255, 255, 255), ry=0 if side > 0 else 180)
        for _ in range(3):
            s = pl.spot(x0, 1.4, 1.4, 27, 80, side, 1.5)
            if s:
                c = RNG.choice(neon)
                D(m, "NeonSignPost", s[0], FLOOR + 1.5, s[1], 0.4, 3, 0.4, (60, 60, 75), "Metal")
                D(m, "NeonSign", s[0], FLOOR + 5, s[1], 1.2, 4, 0.3, c, "Neon", exact=True, ry=RNG.choice((0, 90)))
        for _ in range(6):
            s = pl.spot(x0, 2, 2, 26, 110, side, 0.5)
            if s:
                D(m, "Crate", s[0], FLOOR + 0.6, s[1], 1.2, 1.2, 1.2, (50, 50, 66), "Metal", ry=RNG.uniform(0, 90))


def biome_nobre(m, pl, x0):
    pal = ZONE_COLORS[5]
    floor_tiles(m, x0, ZL, (66, 130, 66), "Grass")  # gramado aparado; o verde-escuro da paleta fica nas cercas vivas
    patches(m, pl, x0, [(80, 145, 72), pal[0], (58, 118, 60)], 14)
    gold = pal[2]
    for side in (-1, 1):
        for _ in range(2):
            s = pl.spot(x0, 36, 48, 40, 150, side, 3.0)
            if s:
                x, z = s
                mansion(m, x, z + side * 10, side, pal)
                # marco: portão dourado com cerca viva dos lados, na frente da mansão
                gz = z - side * 21
                for k in (-1, 1):
                    D(m, "GatePillar", x + k * 5.2, FLOOR + 3, gz, 1.6, 6, 1.6, (245, 245, 240), "Marble", solid=True)
                    B(m, "GatePillarBall", x + k * 5.2, FLOOR + 6.6, gz, 1.4, gold, "Metal", exact=True)
                    decor.hedge(m, x + k * 11.2, gz, 9.6, 2.2, 3.2, color=(35, 100, 50))
                for k in range(7):
                    D(m, "GateBar", x - 3.3 + k * 1.1, FLOOR + 2.4, gz, 0.3, 4.6, 0.3, gold, "Metal", exact=True, solid=True)
                D(m, "GateRail", x, FLOOR + 4.85, gz, 8.6, 0.4, 0.4, gold, "Metal", exact=True)
                D(m, "GateRail", x, FLOOR + 0.7, gz, 8.6, 0.3, 0.35, gold, "Metal", exact=True)
                D(m, "Driveway", x, FLOOR + 0.04, z - side * 14.8, 6, 0.08, 11.6, (225, 220, 210), "Concrete", shadow=False)
        for _ in range(7):
            w = RNG.uniform(7, 12)
            s = pl.spot(x0, w, 2.4, 26.5, 200, side, 0.8)
            if s:
                decor.hedge(m, s[0], s[1], w, 2.4, 2.6)
        for _ in range(5):
            s = pl.spot(x0, 6, 6, 28, 230, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.0, 1.4), "pine", leaf=(40, 105, 55))
        for _ in range(4):
            s = pl.spot(x0, 8, 8, 30, 230, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.1, 1.5), "round", leaf=(45, 115, 60))
        s = pl.spot(x0, 13, 13, 30, 110, side, 2.0)
        if s:
            x, z = s
            C(m, "FountainBasin", x, FLOOR + 0.7, z, 1.4, 12, (235, 235, 240), "Marble", solid=True)
            C(m, "FountainWater", x, FLOOR + 1.45, z, 0.2, 10.4, (70, 185, 235), "Glass", exact=True, transparency=0.3)
            C(m, "FountainPillar", x, FLOOR + 3.4, z, 4, 1.6, (235, 235, 240), "Marble", solid=True)
            C(m, "FountainBowl", x, FLOOR + 5.6, z, 0.6, 5, gold, "Metal", exact=True)
            B(m, "FountainTop", x, FLOOR + 6.5, z, 1.4, gold, "Metal", exact=True)
        s = pl.spot(x0, 12, 12, 40, 140, side, 2.0)
        if s:
            x, z = s
            C(m, "GazeboFloor", x, FLOOR + 0.3, z, 0.6, 11, (240, 240, 235), "Marble")
            for k in range(6):
                a = k * math.pi / 3
                C(m, "GazeboColumn", x + 4.4 * math.cos(a), FLOOR + 3.6, z + 4.4 * math.sin(a), 6.6, 0.7, (250, 250, 250), "Marble", solid=True)
            C(m, "GazeboRoof", x, FLOOR + 7.3, z, 0.8, 11.4, gold, "Metal", exact=True)
            C(m, "GazeboRoofTop", x, FLOOR + 8.1, z, 0.8, 6, (240, 240, 235), "Marble")
        for _ in range(3):
            s = pl.spot(x0, 8, 3.4, 26, 80, side, 1.0)
            if s:
                decor.flowerbed(m, s[0], s[1], 7.4, 3, colors=[(255, 255, 255), (255, 200, 61), (255, 111, 181)])
        for _ in range(5):
            s = pl.spot(x0, 3, 3, 26, 200, side, 0.5)
            if s:
                decor.flowers(m, *s, FLOOR, 3, colors=[(255, 255, 255), (255, 200, 61), (255, 150, 200)])


def biome_financeiro(m, pl, x0):
    pal = ZONE_COLORS[6]
    floor_tiles(m, x0, ZL, pal[0], "Concrete")
    construction(m, pl, 6, x0, pal)


def biome_montanha(m, pl, x0):
    pal = ZONE_COLORS[7]
    floor_tiles(m, x0, ZL, pal[0], "Snow")
    construction(m, pl, 7, x0, pal)
    for side in (-1, 1):
        for _ in range(7):
            s = pl.spot(x0, 8, 8, 26, 240, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.0, 1.5), "pine", leaf=(40, 95, 70))
        for _ in range(2):
            s = pl.spot(x0, 60, 50, 130, 245, side, 4.0)
            if s:
                x, z = s
                for i in range(4):
                    k = 1 - i * 0.24
                    c = pal[0] if i == 3 else pal[1]
                    D(m, "Hill", x, FLOOR + i * 12 + 6.5, z, 60 * k, 13, 50 * k, c, "Snow" if i == 3 else "Slate", ry=i * 7, shadow=True)


def biome_vulcao(m, pl, x0):
    pal = ZONE_COLORS[8]
    floor_tiles(m, x0, ZL, pal[0], "Slate")
    construction(m, pl, 8, x0, pal)
    for side in (-1, 1):
        for _ in range(3):
            s = pl.spot(x0, 16, 12, 45, 200, side, 2.0)
            if s:
                D(m, "Lava", s[0], FLOOR + 0.1, s[1], 14, 0.2, 10, pal[1], "Neon", exact=True, shadow=False)
        for _ in range(4):
            s = pl.spot(x0, 8, 8, 26, 240, side, 1.0)
            if s:
                decor.rock(m, s[0], s[1], RNG.uniform(2, 4), FLOOR, (60, 45, 45), "Slate")
    s = pl.spot(x0, 90, 80, 140, 245, 1, 4.0)
    if s:
        x, z = s
        for i in range(5):
            k = 1 - i * 0.18
            D(m, "Hill", x, FLOOR + i * 18 + 9.5, z, 90 * k, 19, 80 * k, pal[0], "Slate", ry=i * 6, shadow=True)
        D(m, "Crater", x, FLOOR + 91 + 0.3, z, 26, 0.6, 22, pal[1], "Neon", exact=True, ry=24, shadow=False)


BIOMES = {1: biome_bairro, 2: biome_praia, 3: biome_deserto, 4: biome_neon, 5: biome_nobre, 6: biome_financeiro, 7: biome_montanha, 8: biome_vulcao}


# ------------------------------------------------------------------ praça

def build_plaza(m):
    R = MAP["PlazaRadius"]
    # zona segura: cilindro invisível de raio 45
    plaza = part("Plaza", (40, R * 2, R * 2), CF.angles(0, 20, 0, 0, 0, math.radians(90)), (255, 255, 255), shape=2,
                 collide=False, transparency=1, CanTouch=False, CanQuery=False)
    plaza.attributes["SafeZone"] = True
    m.add(plaza)
    deco = Inst("Model", "PlazaDecor")
    # piso em anéis (cada anel um pouco mais alto que o de fora)
    C(m, "PlazaFloor", 0, TOP - 0.5, 0, 1, R * 2, (214, 208, 198), "Concrete", solid=True, shadow=False)
    C(deco, "PlazaRing", 0, 0.10, 0, 0.1, 86.4, (160, 120, 96), "Brick", solid=True, shadow=False)
    C(deco, "PlazaRing", 0, 0.15, 0, 0.1, 83.6, (222, 216, 204), "Concrete", solid=True, shadow=False)
    C(m, "PlazaInner", 0, 0.2, 0, 0.1, 62, (196, 186, 170), "Cobblestone", solid=True, shadow=False)
    C(deco, "PlazaCenter", 0, 0.25, 0, 0.1, 30, (230, 224, 214), "Marble", solid=True, shadow=False)
    top = 0.30
    for k in range(8):  # raios claros no anel de pedra, entre os canteiros
        a = k * 45
        r = math.radians(a)
        rc = 22.9
        D(deco, "PlazaSpoke", rc * math.cos(r), 0.27, rc * math.sin(r), 15, 0.04, 1.4, (232, 226, 214), "Concrete", ry=-a, exact=False, shadow=False)
    # chafariz: bacia, borda de pedra em 12 blocos, água azul (vidro), coluna, bacia de cima e jatos
    C(deco, "FountainBasin", 0, top + 0.5, 0, 1.0, 22, (232, 232, 238), "Marble", solid=True)
    for k in range(12):
        a = k * 30
        r = math.radians(a)
        hgt = 0.9 if k % 2 else 0.95
        D(deco, "FountainRim", 10.6 * math.cos(r), top + 0.75 - 0.05 * (k % 2) + hgt / 2, 10.6 * math.sin(r), 1.3, hgt, 5.9, (205, 200, 196), "Granite", ry=-a)
    C(deco, "FountainWater", 0, top + 1.25, 0, 0.1, 20.2, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(deco, "FountainPillar", 0, top + 1.0 + 2.5, 0, 5, 3, (232, 232, 238), "Marble", solid=True)
    C(deco, "FountainBowl", 0, top + 6.4, 0, 0.8, 9, (232, 232, 238), "Marble")
    C(deco, "FountainBowlWater", 0, top + 6.82, 0, 0.1, 8, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(deco, "FountainNeck", 0, top + 7.9, 0, 2.2, 1.4, (232, 232, 238), "Marble")
    C(deco, "FountainCup", 0, top + 9.25, 0, 0.5, 3.6, (255, 200, 61), "Metal", exact=True)
    C(deco, "FountainJet", 0, top + 10.75, 0, 2.5, 0.8, (170, 235, 250), "Glass", exact=True, transparency=0.35)
    B(deco, "FountainSpray", 0, top + 12.2, 0, 1.8, (200, 245, 255), "Glass", exact=True, transparency=0.4)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        C(deco, "FountainJet", 6.4 * math.cos(a), top + 2.1, 6.4 * math.sin(a), 1.6, 0.5, (170, 235, 250), "Glass", exact=True, transparency=0.35)
    # canteiros entre os raios
    for k in range(8):
        a = 22.5 + 45 * k
        r = math.radians(a)
        decor.flowerbed(deco, 22 * math.cos(r), 22 * math.sin(r), 7.5, 3.2, ry=90 - a, y0=0.25)
    # bancos e postes nos vãos entre os caminhos das bases (os caminhos saem a 90, 120, ..., 270 graus)
    for a in (105, 135, 165, 195, 255, 45, 315):
        r = math.radians(a)
        decor.bench(deco, 36.2 * math.cos(r), 36.2 * math.sin(r), 270 - a, y0=0.2)
    for a in (105, 135, 165, 195, 255, 30, 60, 300, 330):
        r = math.radians(a)
        decor.garden_lamp(deco, 41.6 * math.cos(r), 41.6 * math.sin(r), y0=0.2, h=7.5)
    # duas árvores grandes em canteiros redondos, do lado da avenida
    for a in (45, 315):
        r = math.radians(a)
        x, z = 29.5 * math.cos(r), 29.5 * math.sin(r)
        C(deco, "Planter", x, 0.25 + 0.5, z, 1.0, 7, (190, 184, 176), "Concrete", solid=True)
        C(deco, "PlanterSoil", x, 1.28, z, 0.06, 6.2, (95, 70, 50), "Ground")
        decor.tree(deco, x, z, 1.3, 1.25, "round")
    m.add(deco)
    # ponto de nascimento
    m.add(box("Spawn", 0, TOP + 0.4, 28, 10, 0.6, 10, (236, 222, 196), "Marble", cls="SpawnLocation", Neutral=True, Duration=Int(0)))
    build_junkshop(m)


def build_junkshop(m):
    """Ferro-Velho: balcão com toldo listrado, placa e sucata; o ProximityPrompt vai no Attachment PromptPoint."""
    shop = Inst("Model", "JunkShop")
    cx, cz = -26.0, -24.0  # de costas para a borda da praça, frente para o chafariz (+Z)
    D(shop, "Back", cx, TOP + 4.05, cz - 3.5, 14, 7.9, 0.8, (110, 105, 100), "CorrodedMetal", solid=True)
    for k in (-1, 1):
        D(shop, "Side", cx + k * 6.4, TOP + 4.2, cz - 0.9, 0.8, 7.8, 5.4, (110, 105, 100), "CorrodedMetal", solid=True)
    counter = D(shop, "Counter", cx, TOP + 1.6, cz + 1.5, 13, 3.2, 2.4, (90, 70, 55), "WoodPlanks", solid=True)
    counter.add(Inst("Attachment", "PromptPoint", CFrame=CF(0, 2.6, 1.4)))
    D(shop, "CounterTop", cx, TOP + 3.3, cz + 1.5, 13.2, 0.2, 2.8, (200, 60, 50))
    decor.awning(shop, cx, TOP + 8.1, cz + 0.6, 15, 7.4, [(200, 60, 50), (250, 245, 235)], ry=180, rise=1.6)
    for k in (-1, 1):
        D(shop, "AwningPost", cx + k * 7.2, TOP + 4.0, cz + 4.0, 0.5, 8.0, 0.5, (70, 70, 80), "Metal", solid=True, shadow=False)
    sign(shop, "Title", cx, TOP + 11.4, cz - 2.6, 13, 2.6, 0.4, (40, 40, 48), "FERRO-VELHO", (255, 200, 61), ry=180, key="SIGN_JUNKSHOP", shadow=True)
    D(shop, "TitleFrame", cx, TOP + 11.4, cz - 2.95, 13.8, 3.2, 0.3, (255, 200, 61), "Metal", exact=True, shadow=True)
    for k in (-1, 1):
        D(shop, "TitleLeg", cx + k * 5, TOP + 8.9, cz - 3.5, 0.6, 1.8, 0.6, (70, 70, 80), "Metal")
    D(shop, "Lamp", cx, TOP + 7.6, cz - 0.5, 2.4, 0.3, 1.0, (255, 226, 150), "Neon", exact=True)
    decor.light(shop.children[-1], (255, 214, 150), 18.0, 1.0)
    # sucata em cima e ao lado do balcão
    D(shop, "Scrap", cx - 3, TOP + 3.85, cz + 1.4, 2, 0.9, 1.6, (150, 90, 60), "CorrodedMetal", ry=12)
    C(shop, "ScrapPiston", cx + 2.5, TOP + 3.95, cz + 1.5, 1.0, 1.2, (170, 170, 180), "Metal")
    for k in range(3):
        C(shop, "Barrel", cx + 9 + (k % 2) * 2.4, TOP + 1.1 + (k // 2) * 2.2, cz - 1.2, 2.2, 2, (200, 70, 50), "CorrodedMetal")
    for k in range(3):
        C(shop, "Tire", cx + 9.8, TOP + 0.3 + k * 0.62, cz + 2.6, 0.6, 2.6, (40, 40, 44), "Slate", shadow=False)
    D(shop, "Crate", cx - 9, TOP + 1.2, cz - 1, 2.4, 2.4, 2.4, (150, 105, 65), "WoodPlanks", ry=8)
    D(shop, "Crate", cx - 9.2, TOP + 3.55, cz - 1.1, 1.6, 2.3, 1.6, (160, 115, 70), "WoodPlanks", ry=22)
    D(shop, "ScrapSheet", cx - 9.5, TOP + 1.1, cz + 2.3, 3.2, 2.0, 0.3, (120, 125, 135), "CorrodedMetal", ry=-15)
    m.add(shop)


def build_main_arch(m):
    """Arco grande na boca da avenida: o nome do jogo (olhando a praça e de volta) e a placa da zona 1."""
    ax = X0 + 2
    navy, gold, cream = (22, 33, 62), (255, 200, 61), (238, 234, 226)
    arch = Inst("Model", "ZoneArch1", attributes={"Zone": 1})
    half, h = 26.0, 22.0
    for k in (-1, 1):
        D(arch, "ArchPillar", ax, FLOOR + 0.05 + h / 2, k * half, 4.2, h, 4.2, cream, "Concrete", solid=True)
        D(arch, "ArchFoot", ax, FLOOR + 0.95, k * half, 5.4, 2, 5.4, navy, "Concrete", solid=True)
        D(arch, "ArchBand", ax, FLOOR + 6, k * half, 4.6, 1.2, 4.6, gold, "Metal", exact=True)
        D(arch, "ArchCap", ax, FLOOR + h + 0.6, k * half, 5.6, 1.2, 5.6, gold, "Metal", exact=True)
        B(arch, "ArchBall", ax, FLOOR + h + 2.6, k * half, 2.6, gold, "Metal", exact=True)
    D(arch, "ArchBeam", ax, FLOOR + h - 1.4, 0, 3.2, 2.4, 2 * half - 4.3, navy, "Concrete")
    sign(arch, "ArchTitle", ax, FLOOR + h + 4.4, 0, 56, 8, 1.6, navy, "AVENIDA DO ASSALTO", gold, ry=90, key="GAME_NAME", back=True, shadow=True)
    D(arch, "ArchTitleNeon", ax, FLOOR + h + 0.25, 0, 1.0, 0.3, 56.6, gold, "Neon", exact=True)
    D(arch, "ArchTitleNeon", ax, FLOOR + h + 8.55, 0, 1.0, 0.3, 56.6, gold, "Neon", exact=True)
    s = sign(arch, "Sign", ax, FLOOR + h - 6.4, 0, 22, 4.4, 0.8, (200, 60, 50), ZONE_SIGNS[1][0], (255, 255, 255), ry=90, key=ZONE_SIGNS[1][1], back=True)
    s.add(Inst("Attachment", "SignPoint", CFrame=CF(0, 3.5, 0)))
    for k in (-1, 1):
        D(arch, "SignChain", ax, FLOOR + h - 3.3, k * 9, 0.3, 1.8, 0.3, (60, 60, 70), "Metal")
    m.add(arch)


# ------------------------------------------------------------------ avenida

def build_avenue(m):
    L = MAP["AvenueLength"]
    W = MAP["AvenueWidth"]
    asphalt = (92, 92, 102)
    m.add(box("Avenue", X0 + L / 2, ROAD - 0.5, 0, L, 1, W, asphalt, "Asphalt"))
    m.add(box("Apron", X0 - 3.5, ROAD - 0.5, 0, 7, 1, W, asphalt, "Asphalt"))
    ave = Inst("Model", "AvenueDecor")
    # meio-fio e calçada em placas de dois tons, dos dois lados
    for n in range(1, MAP["ZoneCount"] + 1):
        x0 = zone_x0(n)
        for k in (-1, 1):
            D(ave, "Curb", x0 + ZL / 2, 0.25, k * (ROAD_HALF + 0.45), ZL, 0.4, 0.8, (214, 214, 218), "Concrete", solid=True, shadow=False)
            D(ave, "LaneLine", x0 + ZL / 2, ROAD + 0.025, k * 15.8, ZL, 0.05, 0.5, (240, 240, 235), exact=True, shadow=False)
    tile = 20
    for i in range(int((BARRIER_X - X0) // tile)):
        for k in (-1, 1):
            c = (214, 205, 190) if i % 2 else (190, 180, 168)
            D(ave, "Sidewalk", X0 + tile * (i + 0.5), (SIDEWALK + FLOOR) / 2, k * (WALK0 + WALK1) / 2, tile, SIDEWALK - FLOOR, WALK1 - WALK0, c, "Concrete", solid=True, shadow=False)
    for n in range(6, MAP["ZoneCount"] + 1):
        for k in (-1, 1):
            D(ave, "Sidewalk", zone_x0(n) + ZL / 2, (SIDEWALK + FLOOR) / 2, k * (WALK0 + WALK1) / 2, ZL, SIDEWALK - FLOOR, WALK1 - WALK0, (200, 192, 180), "Concrete", solid=True, shadow=False)
    for i in range(64):
        D(ave, "Dash", X0 + 12 + i * 25, ROAD + 0.025, 0, 8, 0.05, 0.6, (255, 215, 80), exact=True, shadow=False)
    # faixa de pedestre na porta de cada estabelecimento e bueiros
    for sid in SHOPS:
        decor.crosswalk(ave, shops.center_x(sid))
    for n in range(1, MAP["ZoneCount"] + 1):
        decor.manhole(ave, zone_x0(n) + RNG.uniform(60, 120), RNG.choice((-1, 1)) * 9)
    # postes: um a cada 40 studs de cada lado (desencontrados), até a barreira; na Cidade Neon, de neon; no Bairro Nobre, dourados
    neon = ZONE_COLORS[4][1:]
    for side, first in ((1, X0 + 20), (-1, X0 + 10)):
        x = first
        k = 0
        while x < BARRIER_X:
            zone = int((x - X0) // ZL) + 1
            glow = neon[k % len(neon)] if zone == 4 else None
            decor.street_lamp(ave, x, side * LAMP_Z, side, neon=glow,
                              glow=(255, 200, 61) if zone == 5 else decor.WARM, pole=(200, 170, 70) if zone == 5 else (64, 66, 78))
            x += 40
            k += 1
    # hidrantes e lixeiras na calçada (longe das portas)
    for n in range(1, 6):
        x0 = zone_x0(n)
        for k, side in enumerate((1, -1)):
            x = x0 + 40 + k * 70
            D(ave, "Hydrant", x, SIDEWALK + 0.7, side * (WALK1 - 0.9), 0.9, 1.4, 0.9, (220, 50, 45), "Metal")
            D(ave, "HydrantCap", x, SIDEWALK + 1.55, side * (WALK1 - 0.9), 0.6, 0.3, 0.6, (240, 200, 60), "Metal")
            D(ave, "Bin", x + 60, SIDEWALK + 0.8, side * (WALK1 - 0.9), 1.2, 1.6, 1.2, (60, 140, 90), "Metal")
    m.add(ave)
    # arcos das zonas 2 a 5
    styles = {
        2: dict(pillar=(250, 250, 250), beam=(46, 214, 200), board=(46, 214, 200), text=(255, 255, 255)),
        3: dict(pillar=(205, 120, 80), beam=(170, 90, 65), board=(240, 220, 160), text=(150, 70, 45)),
        4: dict(pillar=(34, 34, 48), beam=(26, 26, 38), board=(22, 22, 32), text=(46, 230, 214), neon=(163, 91, 255)),
        5: dict(pillar=(250, 250, 250), beam=(255, 200, 61), board=(40, 90, 50), text=(255, 200, 61)),
    }
    for n, st in styles.items():
        text, key = ZONE_SIGNS[n]
        decor.zone_arch(m, n, zone_x0(n), text, key, st["pillar"], st["beam"], st["board"], st["text"], neon=st.get("neon"), y0=FLOOR, half=26.0)


def build_boulevard(pl):
    """Árvores logo depois da calçada, entre os postes (20 studs de cada poste): árvores no Bairro e no Bairro Nobre,
    coqueiros na Praia. Fora das frentes das lojas e dos pilares dos arcos."""
    m = Inst("Model", "Boulevard")
    z0 = WALK1 + 3.6
    for side, first in ((1, X0 + 40), (-1, X0 + 30)):
        x = first
        while x < BARRIER_X - 6:
            zone = int((x - X0) // ZL) + 1
            near_arch = min(abs(x - zone_x0(n)) for n in range(1, 7)) < 9
            near_shop = any(shops.SIDE[sid] == side and abs(x - shops.center_x(sid)) < shops.footprint(sid)[2] / 2 + 4 for sid in SHOPS)
            if zone in (1, 2, 5) and not near_arch and not near_shop:
                z = side * z0
                if zone == 2:
                    decor.palm(m, x, z, FLOOR, RNG.uniform(1.0, 1.2), lean=RNG.choice((80, 100)) if side > 0 else RNG.choice((260, 280)))
                else:
                    decor.tree(m, x, z, FLOOR, RNG.uniform(1.0, 1.15), "round", leaf=(45, 115, 60) if zone == 5 else None)
                pl.reserve(x, z, 8, 8)
            x += 40
    return m


def build_plot(i, ang):
    R = MAP["PlotRadius"]
    th = math.radians(ang)
    cx, cz = round(R * math.cos(th), 3), round(R * math.sin(th), 3)
    ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
    L = frame(cx, cz, ry)  # eixos locais (X: tangente, Z: frente) no mundo

    def Bx(parent, name, u, y, w, su, sy, sw, color, mat="SmoothPlastic", **kw):
        x, z = L(u, w)
        return D(parent, name, x, y, z, su, sy, sw, color, mat, ry=ry, **kw)

    pw, pd = MAP["PlotWidth"], MAP["PlotDepth"]
    plot = Inst("Model", f"Plot{i}", attributes={"Index": i, "AngleDeg": ang})
    Bx(plot, "Ground", 0, TOP - 0.5, 0, pw, 1, pd, (110, 175, 90), "Grass", solid=True, shadow=False)
    x, z = L(0, 0)
    ghost(plot, "Bounds", x, TOP + 20, z, pw, 40, pd, ry=ry)
    # caminho do portão até a casa, pátio da casa e terra da farm
    Bx(plot, "Walk", 0, TOP + 0.05, 17, 8, 0.1, 36, (205, 198, 186), "Concrete", solid=True, shadow=False)
    Bx(plot, "HousePad", 0, TOP + 0.05, -14, 30, 0.1, 24, (168, 162, 154), "Concrete", solid=True, shadow=False)
    Bx(plot, "FarmPad", -20, TOP + 0.05, 8, 14, 0.1, 18, (120, 90, 62), "Ground", solid=True, shadow=False)
    # estacas coloridas nos cantos (cada terreno tem a sua cor)
    flag = [(255, 90, 80), (255, 160, 60), (255, 220, 70), (90, 200, 110), (60, 190, 230), (110, 120, 250), (230, 110, 220)][i - 1]
    for su in (-1, 1):
        for sw in (-1, 1):
            Bx(plot, "Stake", su * 29, TOP + 1.5, sw * 34, 0.8, 3, 0.8, flag, exact=True)
    # caminho de pedra da praça até a frente do terreno, com bordas
    mid = (MAP["PlazaRadius"] + R - pd / 2) / 2
    plen = R - pd / 2 - MAP["PlazaRadius"]
    px, pz = mid * math.cos(th), mid * math.sin(th)
    D(plot, "PlazaPath", px, TOP - 0.15, pz, 8, 0.3, plen, (196, 186, 170), "Cobblestone", ry=ry, solid=True, shadow=False)
    P = frame(px, pz, ry)
    for k in (-1, 1):
        bx, bz = P(k * 4.35, 0)
        D(plot, "PathBorder", bx, TOP - 0.1 + 0.09, bz, 0.6, 0.38, plen - 0.2, (150, 140, 128), "Concrete", ry=ry, solid=True, shadow=False)
    # âncoras: Part invisível no centro do terreno, orientada como o terreno (frente = +Z local)
    anchors = ghost(plot, "Anchors", x, TOP, z, 1, 0.2, 1, ry=ry)
    for name, (u, y, w) in dict(House=(0, 0, -14), Door=(0, 0, -2), Vault=(0, 1, -14), Farm=(-20, 0, 8), Gate=(0, 0, 34), Sign=(0, 24, -14), Spawn=(0, 0, 24)).items():
        anchors.add(Inst("Attachment", name, CFrame=CF(u, y, w)))
    return plot


# ------------------------------------------------------------------ em volta das bases (lado oeste)

def build_bases_decor(m):
    """Cerca viva e árvores atrás da meia-lua, canteiro e caixa de correio na frente de cada terreno,
    postes de jardim nos caminhos, lagos, manchas de grama, flores e arbustos (nada dentro dos 60 x 70)."""
    deco = Inst("Model", "BasesDecor")
    R, pw, pd = MAP["PlotRadius"], MAP["PlotWidth"], MAP["PlotDepth"]
    ko = Keepout()
    ko.circle(0, 0, MAP["PlazaRadius"] + 2)
    ko.rect(X0 - 1, 0, 0, 8, 30)  # boca da avenida
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        ko.rect(R * math.cos(th), R * math.sin(th), ang, pd / 2 + 2, pw / 2 + 2)
        mid = (MAP["PlazaRadius"] + R - pd / 2) / 2
        ko.rect(mid * math.cos(th), mid * math.sin(th), ang, (R - pd / 2 - MAP["PlazaRadius"]) / 2 + 1, 6.5)
    ko_patch = ko.copy()
    # cerca viva em anel atrás das bases (segmentos de 15 graus, alturas alternadas)
    rh = R + pd / 2 + 6
    for k, a in enumerate(range(75, 285, 15)):
        r = math.radians(a + 7.5)
        seg = 2 * rh * math.sin(math.radians(7.5)) + 0.6
        hgt = 3.2 + 0.3 * (k % 2)
        y0 = FLOOR - 0.1 * (k % 2)
        decor.hedge(deco, rh * math.cos(r), rh * math.sin(r), seg, 2.6, hgt, ry=-(a + 7.5) + 90, y0=y0, color=(45, 120, 60))
    ko.ring(rh - 2, rh + 2, 70, 290)
    # árvores grandes nos vãos entre as bases (no fundo) e atrás da cerca viva
    for a in range(105, 256, 30):
        r = math.radians(a)
        x, z = (R + 26) * math.cos(r), (R + 26) * math.sin(r)
        decor.tree(deco, x, z, FLOOR, RNG.uniform(1.4, 1.8), RNG.choice(("round", "block")))
        ko.circle(x, z, 6)
    for _ in range(22):
        s = ko.spot(-256, 40, -256, 256, 4.5, pred=lambda x, z: math.hypot(x, z) > rh + 5)
        if s:
            decor.tree(deco, *s, FLOOR, RNG.uniform(1.2, 1.9), RNG.choice(("round", "round", "block", "pine")))
    # na frente de cada terreno: dois canteiros e a caixa de correio (fora dos 60 x 70 e fora do caminho)
    for i, ang in enumerate(MAP["PlotAngles"], 1):
        th = math.radians(ang)
        ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
        L = frame(R * math.cos(th), R * math.sin(th), ry)
        for k in (-1, 1):
            x, z = L(k * 15, pd / 2 + 3.2)
            decor.flowerbed(deco, x, z, 10, 2.8, ry=ry)
            ko.circle(x, z, 5.5)
        x, z = L(6.6, pd / 2 + 2.4)
        decor.mailbox(deco, x, z, ry, color=[(255, 90, 80), (255, 160, 60), (255, 220, 70), (90, 200, 110), (60, 190, 230), (110, 120, 250), (230, 110, 220)][i - 1])
        ko.circle(x, z, 1.5)
        # postes de jardim ao longo do caminho, alternando os lados
        for j, rr in enumerate((62, 88, 114)):
            off = 7.2 * (1 if j % 2 == 0 else -1)
            lx, lz = rr * math.cos(th) - off * math.sin(th), rr * math.sin(th) + off * math.cos(th)
            decor.garden_lamp(deco, lx, lz, FLOOR, h=6.5, lit=j != 1)
            ko.circle(lx, lz, 1.5)
    # dois lagos com vitória-régia, entre a primeira e a última base e a avenida
    for side in (-1, 1):
        x, z = 22, side * 80
        C(deco, "PondRim", x, FLOOR + 0.2, z, 0.4, 21, (170, 165, 155), "Rock", solid=True, shadow=False)
        C(deco, "Pond", x, FLOOR + 0.45, z, 0.1, 18.6, (60, 170, 210), "Glass", exact=True, transparency=0.25)
        C(deco, "PondBed", x, FLOOR + 0.41, z, 0.02, 18.4, (40, 110, 120), "Ground", exact=True)
        for k in range(4):
            a = RNG.uniform(0, 2 * math.pi)
            r = RNG.uniform(2, 7)
            C(deco, "LilyPad", x + r * math.cos(a), FLOOR + 0.53, z + r * math.sin(a), 0.06, RNG.uniform(1.4, 2.2), (70, 160, 70))
        for k in range(5):
            a = math.radians(200 + k * 30) if side > 0 else math.radians(-20 + k * 30)
            D(deco, "Reed", x + 9.8 * math.cos(a), FLOOR + 1.1, z + 9.8 * math.sin(a), 0.3, 2.2, 0.3, (90, 140, 60), "LeafyGrass")
        decor.rock(deco, x + 10.5, z - side * 4, 2.2, FLOOR, (140, 135, 125))
        ko.circle(x, z, 12.5)
    # mais vida perto da praça, entre os caminhos: bancos de frente para o caminho, arvorezinhas, arbustos e flores
    inner = lambda x, z: 52 < math.hypot(x, z) < 124  # noqa: E731
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        side = 1 if ang % 60 == 0 else -1
        bx, bz = 96 * math.cos(th) - side * 9.2 * math.sin(th), 96 * math.sin(th) + side * 9.2 * math.cos(th)
        if ko.free(bx, bz, 3):
            ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th))) + (90 if side > 0 else -90)
            decor.bench(deco, bx, bz, ry)
            ko.circle(bx, bz, 3)
    for _ in range(9):
        s = ko.spot(-150, 36, -150, 150, 3.2, pred=inner)
        if s:
            decor.tree(deco, *s, FLOOR, RNG.uniform(0.75, 0.88), RNG.choice(("round", "block")))
    for _ in range(14):
        s = ko.spot(-150, 36, -150, 150, 1.6, pred=inner)
        if s:
            decor.bush(deco, *s, FLOOR, RNG.uniform(1.8, 2.8))
    for _ in range(30):
        s = ko.spot(-150, 36, -150, 150, 1.3, pred=inner)
        if s:
            decor.flowers(deco, *s, FLOOR, 3)
    # manchas de grama em 3 tons (não se sobrepõem)
    for _ in range(46):
        w, d = RNG.uniform(10, 26), RNG.uniform(8, 18)
        s = ko_patch.spot(-250, 36, -250, 250, math.hypot(w, d) / 2)
        if s:
            decor.grass_patch(deco, *s, w, d, RNG.uniform(0, 90), RNG.choice([(118, 190, 90), (82, 150, 66), (135, 190, 85)]))
    # arbustos, flores e pedras
    for _ in range(26):
        s = ko.spot(-250, 38, -250, 250, 1.8)
        if s:
            decor.bush(deco, *s, FLOOR, RNG.uniform(2.0, 3.2))
    for _ in range(42):
        s = ko.spot(-250, 38, -250, 250, 1.4)
        if s:
            decor.flowers(deco, *s, FLOOR, 3)
    for _ in range(10):
        s = ko.spot(-250, 38, -250, 250, 2.2)
        if s:
            decor.rock(deco, *s, RNG.uniform(1.4, 2.6), FLOOR)
    m.add(deco)


def build_zone_parts(zones):
    for n in range(1, MAP["ZoneCount"] + 1):
        x0 = zone_x0(n)
        z = ghost(zones, f"Zone{n}", x0 + ZL / 2, 30, 0, ZL, 60, ZW)
        z.attributes["Zone"] = n


def build_edges(m):
    """Muros invisíveis no limite do mundo e a barreira sólida no fim da zona 5 (os enfeites dela não colidem)."""
    walls = [
        ("EdgeN", (720, 40, -EDGE), (1962, 80, 2)), ("EdgeS", (720, 40, EDGE), (1962, 80, 2)),
        ("EdgeW", (-EDGE, 40, 0), (2, 80, 2 * EDGE)), ("EdgeE", (X0 + MAP["AvenueLength"] + 55, 40, 0), (2, 80, 2 * EDGE)),
    ]
    for name, (cx, cy, cz), (sx, sy, sz) in walls:
        wall(m, name, cx, cy, cz, sx, sy, sz)
    # barreira: vai de um muro ao outro, 14 de altura
    bx = BARRIER_X
    m.add(box("Barrier", bx, 7, 0, 2, 14, 2 * EDGE, (150, 150, 158), "Concrete"))
    for k in range(30):
        c = (230, 60, 50) if k % 2 == 0 else (250, 250, 250)
        D(m, "BarrierStripe", bx - 1.2, 3.2, -58.5 + k * 4, 0.3, 2.4, 4, c, exact=True, shadow=False)
    for k in (-1, 1):
        D(m, "BarrierPost", bx - 1.4, 7, k * 18, 0.4, 14, 1.0, (255, 200, 61), "Metal", exact=True, shadow=False)
    sign(m, "BarrierSign", bx - 1.45, 9.4, 0, 30, 6, 0.4, (255, 200, 61), "EM BREVE", (40, 40, 48), ry=90, key="SOON", shadow=False)
    # cones na frente da barreira (enfeite: não colidem)
    obra = Inst("Model", "BarrierCones")
    for k in range(-4, 5):
        cone(obra, bx - 5, k * 4.2)
    for k in (-1, 1):
        barrier_board(obra, bx - 8, k * 21.4, SIDEWALK)
    m.add(obra)


def build_world():
    m = Inst("Model", "Map")
    # chão do mundo e piso do lado oeste (a praça e os terrenos)
    m.add(box("BaseGround", (X0 + MAP["AvenueLength"] + 55 - EDGE) / 2, -1, 0, X0 + MAP["AvenueLength"] + 55 + EDGE, 2, 2 * EDGE, (95, 150, 80), "Grass"))
    floor_tiles(m, -EDGE + 1, X0 + EDGE - 1.05, ZONE_COLORS[1][0], "Grass", z_lo=-EDGE + 1, z_hi=EDGE - 1, cols=6, rows=8, name="WestFloor")
    build_plaza(m)
    build_main_arch(m)
    build_avenue(m)
    build_bases_decor(m)

    pl = Placer()
    for sid in SHOPS:
        pl.reserve(*shops.footprint(sid))
    for n in range(1, MAP["ZoneCount"] + 1):
        pl.reserve(zone_x0(n), 26, 8, 8)  # pilares dos arcos
        pl.reserve(zone_x0(n), -26, 8, 8)
    m.add(build_boulevard(pl))
    for n in range(1, MAP["ZoneCount"] + 1):
        deco = Inst("Model", f"Zone{n}Decor")
        BIOMES[n](deco, pl, zone_x0(n))
        m.add(deco)
    build_edges(m)
    m.add(skyline.build_skyline())

    plots = Inst("Folder", "Plots")
    for i, ang in enumerate(MAP["PlotAngles"], 1):
        plots.add(build_plot(i, ang))
    zones = Inst("Folder", "Zones")
    build_zone_parts(zones)
    return [m, plots, zones, shops.build_shops()]
