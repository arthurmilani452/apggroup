"""Interior das 5 lojas (fase 3, Tasks 9 e 18): InteriorPastelaria, InteriorQuiosque, InteriorPosto, InteriorEletronicos
e InteriorJoalheria, um modelo por loja com tudo o que fica dentro dela, lido do leiaute avenida/builder/interiors.py (a
mesma fonte do gerador, que põe a versão em blocos, as Hitboxes e os lugares dos itens das vitrines).

Frame da âncora (shops._interior): origem no chão da frente da loja, no meio, em (xc, FLOOR_TOP, s·EDGE), giro 0 do lado
s = +1 e 180 do lado s = −1 (shops.SIDE), sem escala: o modelo vem no tamanho da loja da Task 16c. Cada item vai em
x = s·u, z = d e é desenhado dentro da caixa dele (o teste test_interior_items_drawn_inside_their_boxes confere). A frente
de um item olha a calçada (−z), o fundo (+z, o relógio em cima da porta) ou o meio da loja (os encostados numa parede do
lado). Os desenhos da Task 9 foram feitos na loja da Task 6 e saem S2 vezes maiores (draw_scale); os da Task 18 (o que
enche as lojas e os pedestais) já são desenhados em studs.

Estilo: brinquedo arredondado, cores saturadas; joias, telas, óleo quente e luzes em Neon (brilham no jogo); todo vidro
é a peça Vidro_<RRGGBB>_Glass, que a âncora deixa transparente (interiors.GLASS_ALPHA, atributo Alpha_Vidro do Swaps).
As vitrines da frente (Vitrine*) são o que quem passa na calçada vê pelo vão da parede: pastéis e salgados na estufa,
cocos e pranchas, bebidas e salgadinhos, TVs e videogames ligados, colares e anéis. Os pedestais (Pedestal<Raridade>) têm
a caixa de vidro e o anel de luz na cor da raridade, onde a Task 18b põe os itens."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import interiors  # noqa: E402
import shops  # noqa: E402

VIEW = (0.0, 1.35, -0.75)  # de cima e da frente: a folha mostra a loja inteira por dentro
INF = float("inf")

# ---------------------------------------------------------------------------
# cores
# ---------------------------------------------------------------------------
WHITE = lp.rgb(250, 250, 250)
CREAM = lp.rgb(255, 238, 200)
RED = lp.rgb(230, 56, 50)
DRED = lp.rgb(168, 34, 40)
ORANGE = lp.rgb(255, 142, 48)
YELLOW = lp.rgb(255, 206, 60)
GOLD = lp.rgb(255, 196, 58)
GREEN = lp.rgb(86, 186, 74)
DGREEN = lp.rgb(36, 112, 64)
LEAF = lp.rgb(64, 168, 86)
TEAL = lp.rgb(40, 206, 196)
CYAN = lp.rgb(46, 230, 214)
BLUE = lp.rgb(58, 128, 236)
PINK = lp.rgb(255, 104, 176)
PURPLE = lp.rgb(158, 88, 255)
VIOLET = lp.rgb(110, 50, 170)
DARK = lp.rgb(40, 42, 54)
INK = lp.rgb(26, 26, 36)
STEEL = lp.rgb(196, 200, 210)
GREY = lp.rgb(128, 134, 148)
WOOD = lp.rgb(168, 108, 62)
LWOOD = lp.rgb(222, 176, 112)
STRAW = lp.rgb(228, 190, 112)
GLASS = lp.rgb(176, 226, 248)
GOLDEN = lp.rgb(240, 172, 70)  # massa frita
DOUGH = lp.rgb(250, 226, 176)  # massa crua
WARM = lp.rgb(255, 214, 140)  # luz quente (Neon)
ICE = lp.rgb(214, 244, 255)  # luz fria (Neon)
MARBLE = lp.rgb(246, 246, 242)
VELVET = lp.rgb(150, 30, 60)
NEON = dict(material="Neon")
METAL = dict(material="Metal")


# ---------------------------------------------------------------------------
# o item: desenha no frame dele e guarda a caixa do que desenhou
# ---------------------------------------------------------------------------

class Item:
    """Um item do leiaute no frame dele: origem no centro do chão da caixa, frente para −z (a calçada), para +z (o fundo)
    ou girada para o meio da loja (facing ±x); W x H x D é a caixa nesse frame, na medida do desenho: o desenho sai k vezes
    maior na loja (os itens da Task 9 foram desenhados na loja da Task 6 e ficam S2 vezes maiores; os da Task 18 já são
    desenhados em studs, k = 1). Guarda a caixa, os materiais e as cores de Neon do que desenhou."""

    def __init__(self, m, it, s, facing="-z", k=1.0, sid=""):
        self.m, self.it, self.k, self.sid = m, it, k, sid
        su, sy, sd = (v / k for v in it["size"])
        yaw = {"-z": 0.0, "+z": 180.0, "+x": -90.0, "-x": 90.0}[facing]
        self.W, self.H, self.D = (sd, sy, su) if facing in ("+x", "-x") else (su, sy, sd)
        self.M = Matrix.Translation(Vector((s * it["u"], it["y"], it["d"]))) @ Matrix.Rotation(math.radians(yaw), 4, "Y") \
            @ Matrix.Diagonal((k, k, k, 1.0))
        self.lo, self.hi = [INF] * 3, [-INF] * 3
        self.materials = set()
        self.neon_colors = set()

    def add(self, label, color, builder, local=None, material="", **kw):
        if material == "Glass":
            label = "Vidro"  # todo vidro com o mesmo rótulo: a âncora deixa transparente
        key = (lp.hexcolor(color), material)
        group = self.m.groups.get(key)
        before = len(group["bm"].verts) if group else 0
        self.m.add(label, color, builder, self.M if local is None else self.M @ local, material, **kw)
        bm = self.m.groups[key]["bm"]
        bm.verts.ensure_lookup_table()
        for i in range(before, len(bm.verts)):
            co = bm.verts[i].co
            for a in range(3):
                self.lo[a] = min(self.lo[a], co[a])
                self.hi[a] = max(self.hi[a], co[a])
        self.materials.add(material or "SmoothPlastic")
        if material == "Neon":
            self.neon_colors.add(tuple(int(c) for c in color))

    def box(self, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), r=0.0, seg=1, material=""):
        r = min(r, 0.45 * min(size))
        self.add(label, color, lp.shape_box, lp.place(pos, rot), material, size=size, bevel=r, segments=seg)

    def cyl(self, label, color, length, radius, pos=(0, 0, 0), rot=(0, 0, 0), axis="Y", radius2=None, seg=12, bevel=0.0,
            material=""):
        self.add(label, color, lp.shape_cylinder, lp.place(pos, rot), material, length=length, radius=radius,
                 radius2=radius2, segments=seg, axis=axis, bevel=bevel)

    def sphere(self, label, color, radius, pos=(0, 0, 0), scale=(1, 1, 1), seg=8, rings=6, material=""):
        self.add(label, color, lp.shape_sphere, lp.place(pos), material, radius=radius, segments=seg, rings=rings,
                 scale=scale)

    def lathe(self, label, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, material=""):
        self.add(label, color, lp.shape_lathe, lp.place(pos, rot, scale), material, profile=profile, segments=seg)

    def slab(self, label, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XY", bevel=0.0, seg=1, material=""):
        self.add(label, color, lp.shape_slab, lp.place(pos, rot), material, outline=outline, depth=depth, plane=plane,
                 bevel=bevel, segments=seg)

    def prism(self, label, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XY", material=""):
        self.add(label, color, lp.shape_prism, lp.place(pos, rot), material, outline=outline, depth=depth, plane=plane)

    def torus(self, label, color, radius, tube, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, tseg=4, material=""):
        self.add(label, color, lp.shape_torus, lp.place(pos, rot, scale), material, radius=radius, tube=tube,
                 segments=seg, tube_segments=tseg)

    def sweep(self, label, color, points, radius, seg=6, caps=True, material=""):
        self.add(label, color, lp.shape_sweep, None, material, points=points, radius=radius, segments=seg, caps=caps)

    def loop(self, label, color, points, radius, depth_radius=None, normal=(0, 0, 1), seg=6, material=""):
        self.add(label, color, lp.shape_loop, None, material, points=points, radius=radius, depth_radius=depth_radius,
                 normal=normal, segments=seg)

    def blob(self, label, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), sub=1, lumps=0.0, seed=0,
             floor=None, material=""):
        self.add(label, color, lp.shape_blob, None, material, radius=radius, subdivisions=sub, scale=scale, lumps=lumps,
                 seed=seed, where=lp.place(pos, rot), floor=floor)


# ---------------------------------------------------------------------------
# peças que se repetem
# ---------------------------------------------------------------------------

def half_moon(r, n=5, k=0.66):
    """Meia-lua (o pastel visto de cima): o arco para −z e a boca reta em z = 0, pontos (x, z)."""
    return [(r * math.cos(math.pi * i / n), -k * r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def pastel(t, pos, r=0.7, color=GOLDEN, rot=0.0, round_=True, stand=0.0):
    """Pastel: meia-lua estufada (borda redonda) ou chata (round_=False, a massa crua); deitado, ou de pé com a boca
    embaixo e a cara inclinada para a rua (stand = graus em X)."""
    if round_:
        t.slab("Pastel", color, half_moon(r), 0.3, pos=pos, rot=(stand, rot, 0), plane="XZ", bevel=0.09, seg=1)
    else:
        t.prism("Pastel", color, half_moon(r, n=4), 0.14, pos=pos, rot=(stand, rot, 0), plane="XZ")


def coxinha(t, pos, h=1.1, color=lp.rgb(232, 150, 60)):
    r = 0.42 * h
    t.lathe("Coxinha", color, [(0.0, 0.0), (0.85 * r, 0.06 * h), (r, 0.32 * h), (0.6 * r, 0.7 * h), (0.0, h)], pos=pos,
            seg=6)


def bottle(t, color, pos, h=1.6, r=0.3, cap=WHITE, seg=6):
    """Garrafa de refri (corpo, gargalo e tampinha)."""
    x, y, z = pos
    t.lathe("Bottle", color, [(0.0, 0.0), (r, 0.0), (r, 0.6 * h), (0.38 * r, 0.86 * h), (0.0, 0.93 * h)], pos=pos, seg=seg)
    t.cyl("Cap", cap, 0.09 * h, 0.4 * r, pos=(x, y + 0.91 * h + 0.045 * h, z), seg=4)


def can(t, color, pos, h=0.9, r=0.3, seg=6):
    x, y, z = pos
    t.cyl("Can", color, h, r, pos=(x, y + h / 2, z), seg=seg)
    t.cyl("Lid", STEEL, 0.06, 0.8 * r, pos=(x, y + h + 0.03, z), seg=seg)


def screen(t, pos, w, h, color, depth=0.3, bezel=INK, frame=0.22, stand=True):
    """TV de tela plana: moldura arredondada e a tela acesa (Neon) na frente; pos = centro de baixo da moldura."""
    x, y, z = pos
    t.box("Bezel", bezel, (w, h, depth), pos=(x, y + h / 2, z), r=0.12)
    t.box("Screen", color, (w - 2 * frame, h - 2 * frame, 0.06), pos=(x, y + h / 2, z - depth / 2 - 0.02), **NEON)
    if stand:
        t.box("Stand", bezel, (0.6, 0.35, 0.3), pos=(x, y - 0.17, z))


def gem(t, color, pos, r=0.35, seg=6):
    """Pedra lapidada (Neon): ponta embaixo, coroa e mesa em cima."""
    t.lathe("Gem", color, [(0.0, 0.0), (r, 0.62 * r), (0.6 * r, 0.92 * r), (0.0, 0.95 * r)], pos=pos, seg=seg, **NEON)


def ring(t, pos, r=0.32, stone=CYAN, metal=GOLD):
    """Anel em pé (aro dourado) com a pedra acesa em cima."""
    x, y, z = pos
    t.torus("Gold", metal, r, 0.07, pos=(x, y + r + 0.07, z), rot=(90, 0, 0), seg=8, tseg=3, **METAL)
    gem(t, stone, (x, y + 2 * r + 0.04, z), r=0.2, seg=5)


def text_bars(t, color, x0, x1, y, z, n=3, gap=0.45, h=0.12, depth=0.05):
    """Linhas de "texto" (barrinhas) de um cardápio ou etiqueta."""
    for i in range(n):
        w = (x1 - x0) * (1.0 - 0.18 * (i % 2))
        t.box("Line", color, (w, h, depth), pos=(x0 + w / 2, y - i * gap, z))


def star_outline(cx, cy, r_out, r_in, n=5, rot=0.0):
    return [(cx + (r_out if i % 2 == 0 else r_in) * math.sin(rot + math.pi * i / n),
             cy + (r_out if i % 2 == 0 else r_in) * math.cos(rot + math.pi * i / n)) for i in range(2 * n)]


def frame_loop(t, label, color, cx, cy, z, hw, hh, r, tube=0.07, material=""):
    """Moldura (tubo) retangular de cantos redondos em pé, olhando −z, centro (cx, cy) e meias medidas hw x hh."""
    pts = lp.rounded_outline([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], r, steps=1)
    t.loop(label, color, [(cx + a, cy + b, z) for a, b in pts], tube, normal=(0, 0, 1), seg=4, material=material)


SILL = 3.8  # o peitoril do vão da vitrine (shops.WINDOW_OPENING): o que fica acima dele se vê da calçada


def window_base(t, color, trim):
    """Base da vitrine da frente, até o peitoril, arredondada, com a faixa de cima na cor `trim`."""
    t.box("Base", color, (t.W, SILL - 0.3, t.D), pos=(0, (SILL - 0.3) / 2, 0), r=0.25)
    t.box("Trim", trim, (t.W, 0.3, t.D), pos=(0, SILL - 0.15, 0))


def counter_shell(t, body, top, kick=None, top_mat="", body_mat=""):
    """O enfeite do balcão: o corpo embrulha o Counter de blocos (no desenho: u ±10,5, d ±2,25, até 4,667) com 0,1 de
    folga e o tampo cobre tudo (os últimos 0,35 da altura, logo abaixo do caixa); sobra 0,3 na frente do corpo para o
    enfeite da frente. Devolve a coordenada z da frente do corpo."""
    W, H, D = t.W, t.H, t.D
    t.box("Counter", body, (W - 0.6, H - 0.35, D - 0.6), pos=(0, (H - 0.35) / 2, 0), r=0.2, material=body_mat)
    t.box("Top", top, (W, 0.35, D), pos=(0, H - 0.175, 0), r=0.12, material=top_mat)
    front = -(D - 0.6) / 2
    if kick is not None:
        t.box("Kick", kick, (W - 1.0, 0.45, 0.1), pos=(0, 0.3, front - 0.05))
    return front


# ---------------------------------------------------------------------------
# Pastelaria
# ---------------------------------------------------------------------------

def balcao(t, k):
    """Balcão vermelho com azulejo xadrez branco na frente, tampo creme e um pastel dourado no meio."""
    front = counter_shell(t, RED, CREAM, kick=DRED)
    z = front - 0.05
    for row, y in enumerate((2.85, 3.75)):
        for i in range(10):
            x = -9.45 + 2.1 * i + (1.05 if row else 0.0)
            if abs(x) <= 10.0:
                t.box("Tile", WHITE, (1.0, 0.9, 0.1), pos=(x, y, z))
    t.slab("Pastel", GOLDEN, half_moon(1.2, n=6), 0.12, pos=(0, 1.6, z - 0.01), rot=(-90, 0, 0), plane="XZ", bevel=0.04)


def estufa(t, frame_color, fill, glow=WARM):
    """Estufa de salgados em cima da base: fundo aceso de luz quente (os salgados aparecem contra ele, de fora), 2
    prateleiras, vidro dos lados e `fill(t, y, w, d)` em cada prateleira (a frente fica aberta para o vidro da vitrine da
    loja). Devolve a altura do topo."""
    W, D = t.W, t.D
    window_base(t, frame_color, CREAM)
    y0, h = SILL, 3.2
    w, d = W - 0.6, D - 0.4
    t.box("Back", glow, (w, h, 0.12), pos=(0, y0 + h / 2, d / 2 - 0.06), **NEON)
    for x in (-w / 2 + 0.15, w / 2 - 0.15):
        t.box("Post", frame_color, (0.3, h, 0.3), pos=(x, y0 + h / 2, -d / 2 + 0.15))
    t.box("Lid", frame_color, (w, 0.25, d), pos=(0, y0 + h + 0.125, 0), r=0.1)
    for yy in (y0 + 0.08, y0 + 1.65):
        t.box("Shelf", STEEL, (w - 0.5, 0.1, d - 0.5), pos=(0, yy, 0.05), **METAL)
        fill(t, yy + 0.05, w - 1.2, d - 0.9)
    t.box("Rail", frame_color, (w, 0.3, 0.3), pos=(0, y0 + 0.15, -d / 2 + 0.15))
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        t.box("Glass", GLASS, (0.08, h - 0.1, d - 0.4), pos=(x, y0 + h / 2, 0.05), material="Glass")
    return y0 + h + 0.25


def vitrine_pasteis(t, k):
    def fill(t, y, w, d):
        for i in range(4):
            x = -w / 2 + w * (i + 0.5) / 4
            pastel(t, (x, y + 0.1, 0.15), r=1.15, rot=6 * (i % 3 - 1), stand=62)
    top = estufa(t, RED, fill)
    # letreiro de neon: um pastel dourado aceso com a borda de garfinho
    t.slab("Sign", lp.rgb(255, 190, 70), [(a, -b) for a, b in half_moon(1.2, n=6, k=0.75)], 0.16,
           pos=(0, top + 0.08, 0.3), plane="XY", bevel=0.05, material="Neon")
    for i in range(5):
        t.box("Crimp", ORANGE, (0.12, 0.22, 0.2), pos=(-0.8 + 0.4 * i, top + 0.2, 0.3), **NEON)


def vitrine_salgados(t, k):
    def fill(t, y, w, d):
        for i in range(3):
            coxinha(t, (-w / 2 + 0.8 + 1.5 * i, y, 0.1 - 0.25 * (i % 2)), h=1.35)
        for i in range(2):
            t.blob("Kibe", lp.rgb(176, 96, 52), 0.62, pos=(w / 2 - 1.0 - 1.7 * i, y + 0.36, 0.0), scale=(1.4, 0.75, 0.9),
                   sub=1, seed=i)
    top = estufa(t, RED, fill)
    # coxinha de neon (contorno de gota)
    drop = [(math.sin(a) * 0.45, 0.47 - math.cos(a) * 0.45) for a in (math.radians(-140 + 280 * i / 8) for i in range(9))]
    t.slab("Sign", ORANGE, list(reversed(drop)) + [(0.0, 1.0)], 0.16, pos=(0, top + 0.05, 0.3), plane="XY", bevel=0.05,
           material="Neon")


def fritadeira(t, k):
    W, H, D = t.W, t.H, t.D
    t.box("Body", STEEL, (W, 3.6, D - 0.6), pos=(0, 1.8, -0.3), r=0.3, **METAL)
    t.box("Kick", DARK, (W - 0.6, 0.35, 0.1), pos=(0, 0.25, -D / 2 + 0.25))
    t.box("Splash", STEEL, (W, H - 3.3, 0.5), pos=(0, 3.3 + (H - 3.3) / 2, D / 2 - 0.25), r=0.15, **METAL)
    t.box("Hood", RED, (W - 0.4, 0.4, 0.1), pos=(0, H - 0.4, D / 2 - 0.55))
    for side in (-1, 1):
        x = side * 2.35
        t.box("Rim", DARK, (4.0, 0.12, 3.0), pos=(x, 3.62, -0.5))
        t.box("Oil", ORANGE, (3.5, 0.1, 2.5), pos=(x, 3.66, -0.5), **NEON)
        t.box("Basket", GREY, (2.9, 0.55, 2.0), pos=(x, 3.95, -0.3), r=0.08, **METAL)
        t.sweep("Handle", INK, [(x, 4.15, -1.3), (x, 4.6, -1.9), (x, 4.65, -2.3)], 0.12, seg=4)
        pastel(t, (x, 4.25, -0.2), r=0.6, rot=15 * side)
        t.sphere("Bubble", YELLOW, 0.14, pos=(x - 0.9 * side, 3.72, -1.45), seg=6, rings=4, **NEON)
    for i in range(3):
        t.cyl("Knob", (RED, INK, RED)[i], 0.25, 0.28, pos=(-1.5 + 1.5 * i, 2.6, -D / 2 + 0.6 - 0.12), axis="Z", seg=6)
    t.box("Label", YELLOW, (2.6, 0.7, 0.08), pos=(0, 1.6, -D / 2 + 0.56))


def bancada(t, k):
    """Bancada de inox: massa, rolo, bandeja de pastéis crus, tigela de recheio e queijo; saco e caixote embaixo."""
    W, D = t.W, t.D
    t.box("Top", STEEL, (W, 0.3, D), pos=(0, 3.15, 0), r=0.1, **METAL)
    for sx in (-1, 1):
        for sz in (-1, 1):
            t.box("Leg", GREY, (0.3, 3.0, 0.3), pos=(sx * (W / 2 - 0.35), 1.5, sz * (D / 2 - 0.35)), **METAL)
    t.box("Shelf", GREY, (W - 0.4, 0.15, D - 0.4), pos=(0, 0.7, 0), **METAL)
    t.blob("Sack", WHITE, 0.9, pos=(-2.5, 1.4, 0.3), scale=(1.5, 0.75, 1.1), sub=1, seed=3)
    t.box("Crate", LWOOD, (2.6, 1.2, 2.4), pos=(2.6, 1.38, 0.2))
    y = 3.3
    t.blob("Dough", DOUGH, 0.75, pos=(-3.2, y + 0.35, 0.4), scale=(1.2, 0.6, 1.1), sub=2, seed=1)
    t.cyl("Pin", LWOOD, 2.4, 0.2, pos=(-3.0, y + 0.2, -1.4), axis="X", seg=8)
    t.cyl("Pin", WOOD, 3.4, 0.09, pos=(-3.0, y + 0.2, -1.4), axis="X", seg=4)
    t.box("Tray", DARK, (3.4, 0.12, 2.4), pos=(0.4, y + 0.06, 0.0))
    for i in range(2):
        for j in range(2):
            pastel(t, (-0.4 + 1.5 * i, y + 0.19, -0.3 + 1.0 * j), r=0.55, color=DOUGH, round_=False)
    t.lathe("Bowl", RED, [(0.0, 0.0), (0.45, 0.0), (0.85, 0.5), (0.0, 0.5)], pos=(3.4, y, -0.6), seg=8)
    t.blob("Filling", lp.rgb(150, 70, 40), 0.66, pos=(3.4, y + 0.48, -0.6), scale=(1.0, 0.3, 1.0), sub=1, seed=4)
    t.prism("Cheese", YELLOW, [(-0.6, -0.4), (0.7, -0.1), (-0.5, 0.5)], 0.5, pos=(3.3, y + 0.25, 1.2), plane="XZ")


def cardapio(t, k):
    """Quadro de giz na parede do fundo: moldura de madeira, faixa vermelha, três colunas (desenho, linhas, preço) e o
    contorno de neon amarelo."""
    W, H, D = t.W, t.H, t.D
    t.box("Board", lp.rgb(44, 64, 54), (W - 0.6, H - 0.6, 0.2), pos=(0, H / 2, D / 2 - 0.1))
    for y in (0.17, H - 0.17):
        t.box("Frame", WOOD, (W, 0.34, 0.4), pos=(0, y, D / 2 - 0.2))
    for x in (-W / 2 + 0.17, W / 2 - 0.17):
        t.box("Frame", WOOD, (0.34, H - 0.68, 0.4), pos=(x, H / 2, D / 2 - 0.2))
    z = D / 2 - 0.23
    t.box("Header", RED, (W - 4, 0.9, 0.06), pos=(0, H - 1.0, z))
    for i in range(3):
        t.box("Line", WHITE, (5.0 - 1.2 * (i % 2), 0.22, 0.06), pos=(-6.5 + 6.5 * i, H - 1.0, z - 0.04))
    for col, x in enumerate((-7.5, 0.0, 7.5)):
        if col == 0:
            t.prism("Pastel", GOLDEN, [(x - 2.4 + a, 2.7 - b) for a, b in half_moon(0.8, n=4)], 0.06, pos=(0, 0, z),
                    plane="XY")
        elif col == 1:
            t.prism("Coxinha", ORANGE, [(x - 3.0, 2.1), (x - 1.8, 2.1), (x - 2.4, 3.5)], 0.06, pos=(0, 0, z), plane="XY")
        else:
            t.prism("Cup", WHITE, [(x - 3.0, 3.4), (x - 1.8, 3.4), (x - 2.0, 2.1), (x - 2.8, 2.1)], 0.06, pos=(0, 0, z),
                    plane="XY")
        text_bars(t, WHITE, x - 1.2, x + 2.6, 3.2, z, n=3, gap=0.55)
        t.box("Price", YELLOW, (1.4, 0.4, 0.06), pos=(x + 1.9, 1.2, z))
    frame_loop(t, "Neon", YELLOW, 0.0, H / 2, z - 0.05, W / 2 - 0.65, H / 2 - 0.6, 0.6, tube=0.06, material="Neon")


def geladeira_refri(t, k):
    """Geladeira de refri vermelha: caixa oca, porta de vidro, luz branca no fundo e garrafas nas prateleiras."""
    W, H, D = t.W, t.H, t.D
    body_h = H - 1.3
    t.box("Kick", INK, (W - 0.4, 0.3, D - 0.4), pos=(0, 0.15, 0))
    for x in (-W / 2 + 0.25, W / 2 - 0.25):
        t.box("Body", RED, (0.5, body_h, D), pos=(x, 0.3 + body_h / 2, 0), r=0.12)
    t.box("Body", RED, (W - 1.0, body_h, 0.4), pos=(0, 0.3 + body_h / 2, D / 2 - 0.2))
    t.box("Body", RED, (W - 1.0, 0.4, D - 0.4), pos=(0, 0.5, -0.2))
    t.box("Light", ICE, (W - 1.2, body_h - 1.0, 0.06), pos=(0, 0.3 + body_h / 2, D / 2 - 0.45), **NEON)
    colors = (RED, ORANGE, GREEN, lp.rgb(120, 70, 40))
    for i, y in enumerate((0.7, 3.0, 5.3)):
        t.box("Shelf", STEEL, (W - 1.1, 0.08, D - 1.2), pos=(0, y, 0.0), **METAL)
        for j in range(4):
            x = -1.65 + 1.1 * j
            t.cyl("Drink", colors[(i + j) % 4], 1.5, 0.34, pos=(x, y + 0.04 + 0.75, 0.2), seg=6)
            t.cyl("Cap", WHITE, 0.25, 0.15, pos=(x, y + 0.04 + 1.62, 0.2), seg=4)
    # topo aceso (recuado: o letreiro fica na frente dele, dentro da caixa) e porta de vidro
    t.box("Top", RED, (W, 1.3, D - 0.2), pos=(0, H - 0.65, 0.1), r=0.2)
    t.box("Panel", WHITE, (W - 0.8, 0.8, 0.06), pos=(0, H - 0.65, -D / 2 + 0.17), **NEON)
    t.sweep("Wave", RED, [(-2.2, H - 0.75, -D / 2 + 0.07), (-0.8, H - 0.45, -D / 2 + 0.07), (0.6, H - 0.85, -D / 2 + 0.07),
                          (2.2, H - 0.55, -D / 2 + 0.07)], 0.07, seg=4)
    t.box("Frame", RED, (W - 0.9, 0.3, 0.12), pos=(0, 0.75, -D / 2 + 0.06))
    t.box("Glass", GLASS, (W - 1.0, body_h - 0.8, 0.08), pos=(0, 0.3 + body_h / 2 + 0.25, -D / 2 + 0.1), material="Glass")
    t.box("Handle", STEEL, (0.18, 2.2, 0.18), pos=(W / 2 - 0.8, 4.6, -D / 2 + 0.09), **METAL)


def sacos_farinha(t, k):
    W, D = t.W, t.D
    for i in range(3):
        t.box("Pallet", LWOOD, (W, 0.14, 0.9), pos=(0, 0.43, -D / 2 + 0.45 + i * (D - 0.9) / 2))
    for x in (-W / 2 + 0.4, W / 2 - 0.4):
        t.box("Pallet", WOOD, (0.5, 0.36, D), pos=(x, 0.18, 0))
    for i, (x, y, z) in enumerate(((-1.4, 1.15, -0.5), (1.4, 1.15, -0.5), (0.0, 2.05, 0.3))):
        t.blob("Sack", WHITE if i % 2 == 0 else CREAM, 1.0, pos=(x, y, z), scale=(1.4, 0.62, 1.4), sub=2, seed=i)
        t.box("Stripe", RED, (1.0, 0.36, 0.06), pos=(x, y + 0.05, z - 1.28))


def mesa(t, k):
    """Mesa redonda: tampo creme com saia vermelha, pé escuro, pratinho com pastel, ketchup e guardanapos."""
    r = t.W / 2
    t.lathe("Base", DARK, [(0.0, 0.0), (1.4, 0.0), (0.3, 0.3), (0.0, 0.3)], seg=8)
    t.cyl("Leg", DARK, 2.8, 0.22, pos=(0, 1.6, 0), seg=6)
    t.cyl("Rim", RED, 0.3, r - 0.08, pos=(0, 3.0, 0), seg=16)
    t.cyl("Top", CREAM, 0.12, r, pos=(0, 3.2, 0), seg=16)
    t.cyl("Plate", WHITE, 0.06, 0.62, pos=(0.5, 3.29, -0.6), seg=8)
    pastel(t, (0.5, 3.34, -0.5), r=0.5)
    t.lathe("Ketchup", RED, [(0.0, 0.0), (0.18, 0.0), (0.18, 0.4), (0.0, 0.6)], pos=(-0.7, 3.26, 0.5), seg=6)
    t.box("Napkins", WHITE, (0.5, 0.45, 0.3), pos=(0.4, 3.485, 0.75))


def banquinho(t, k):
    r = t.W / 2
    t.cyl("Base", DARK, 0.15, r - 0.2, pos=(0, 0.075, 0), seg=8)
    t.cyl("Pole", STEEL, 1.75, 0.13, pos=(0, 1.0, 0), seg=6, **METAL)
    t.lathe("Seat", RED, [(0.0, 1.85), (r - 0.05, 1.85), (r, 2.25), (0.0, 2.4)], seg=12)


def luminaria(t, k):
    H = t.H
    t.cyl("Cord", INK, H - 1.2, 0.05, pos=(0, 1.2 + (H - 1.2) / 2, 0), seg=4)
    t.lathe("Shade", RED, [(0.0, 1.35), (0.3, 1.3), (1.18, 0.4), (0.0, 0.4)], seg=8)
    t.sphere("Bulb", WARM, 0.32, pos=(0, 0.36, 0), seg=6, rings=4, **NEON)


# ---------------------------------------------------------------------------
# Quiosque
# ---------------------------------------------------------------------------

def balcao_palha(t, k):
    """Balcão de bambu com tampo de madeira e saia de palha franjada, estrela-do-mar e coco na frente."""
    front = counter_shell(t, LWOOD, WOOD)
    z = front - 0.12
    for i in range(8):
        x = -9.7 + 19.4 * i / 7
        t.cyl("Bamboo", lp.rgb(200, 186, 96), 3.0, 0.14, pos=(x, 1.5, z + 0.04), seg=6)
    zig = [(-10.6, 4.32), (10.6, 4.32)]
    n = 24
    for i in range(n, -1, -1):
        zig.append((-10.6 + 21.2 * i / n, 3.0 if i % 2 else 3.4))
    t.prism("Straw", STRAW, zig, 0.12, pos=(0, 0, z - 0.1), plane="XY")
    t.slab("Star", ORANGE, star_outline(0, 0, 0.9, 0.4), 0.1, pos=(-5.0, 1.5, z - 0.1), rot=(0, 0, 10), plane="XY",
           bevel=0.04)
    t.cyl("Coco", GREEN, 0.1, 0.75, pos=(5.0, 1.5, z - 0.1), axis="Z", seg=10)


def vitrine_cocos(t, k):
    """Banca de cocos verdes no gelo, com canudos e guarda-chuvinhas, e um coqueiro de neon atrás."""
    W, D = t.W, t.D
    window_base(t, LWOOD, WOOD)
    for i in range(3):
        t.box("Plank", WOOD, (W - 0.2, 0.12, 0.06), pos=(0, 0.9 + 1.0 * i, -D / 2 + 0.03))
    t.box("Ice", WHITE, (W - 1.0, 0.4, D - 0.6), pos=(0, SILL + 0.2, 0), r=0.15)
    spots = [(-5.0, -0.3), (-3.2, 0.35), (-1.4, -0.3), (0.4, 0.3), (2.2, -0.3), (3.9, 0.35)]
    for i, (x, z) in enumerate(spots):
        t.sphere("Coco", GREEN if i % 3 else LEAF, 0.72, pos=(x, SILL + 0.95, z), scale=(1, 0.95, 1), seg=8, rings=5)
        if i % 2 == 0:
            t.cyl("Straw", PINK if i % 4 else YELLOW, 1.1, 0.07, pos=(x + 0.2, SILL + 1.95, z), rot=(0, 0, -12), seg=4)
        if i % 4 == 2:
            t.cyl("Umbrella", (PINK, YELLOW, CYAN)[i % 3], 0.35, 0.55, radius2=0.02, pos=(x - 0.35, SILL + 2.45, z),
                  seg=6)
    # suqueira de vidro com água de coco e a torneirinha
    t.lathe("Glass", GLASS, [(0.0, 0.0), (0.62, 0.0), (0.66, 1.5), (0.5, 1.75), (0.0, 1.78)], pos=(5.4, SILL + 0.4, 0.1),
            seg=10, material="Glass")
    t.cyl("Water", lp.rgb(240, 236, 200), 1.2, 0.55, pos=(5.4, SILL + 1.05, 0.1), seg=10)
    t.cyl("Lid", WOOD, 0.2, 0.55, pos=(5.4, SILL + 2.25, 0.1), seg=10)
    t.box("Tap", RED, (0.25, 0.25, 0.4), pos=(5.4, SILL + 0.65, -0.65))
    # coqueiro de neon na placa do fundo
    zb = D / 2 - 0.22
    t.box("Board", lp.rgb(20, 70, 80), (5.4, 2.0, 0.12), pos=(-3.2, 7.2, D / 2 - 0.1))
    t.sweep("Palm", YELLOW, [(-3.8, 6.45, zb), (-3.5, 7.05, zb), (-3.0, 7.65, zb)], 0.08, seg=4, **NEON)
    for dx, dy in ((-1.1, -0.3), (1.0, -0.25), (-0.6, 0.3), (0.7, 0.32)):
        t.sweep("Leaf", LEAF, [(-3.0, 7.65, zb), (-3.0 + dx * 0.6, 7.65 + dy + 0.15, zb), (-3.0 + dx, 7.65 + dy - 0.15, zb)],
                0.07, seg=4, **NEON)
    t.sphere("Coco", ORANGE, 0.2, pos=(-2.9, 7.45, zb), seg=6, rings=4, **NEON)
    t.box("Price", WHITE, (2.4, 1.3, 0.1), pos=(3.6, 7.2, D / 2 - 0.12))
    t.box("Price", RED, (1.6, 0.4, 0.06), pos=(3.6, 7.3, D / 2 - 0.2))


def surfboard(t, color, stripe, x, y0, h, w, z=0.0, tilt=0.0, depth=0.32):
    """Prancha em pé (contorno no plano XY: bico em cima, rabeta embaixo) com a faixa na frente; tilt gira em X em volta
    do pé (positivo: o bico vai para +z)."""
    shape = [(0.3, 0.0), (0.42, 0.06), (0.48, 0.22), (0.5, 0.42), (0.46, 0.62), (0.34, 0.8), (0.17, 0.93), (0.0, 1.0)]
    half = [(w * r, h * y) for r, y in shape]
    outline = [(x + r, y0 + y) for r, y in half[:-1]] + [(x, y0 + h)] + [(x - r, y0 + y) for r, y in reversed(half[:-1])]
    t.slab("Board", color, outline, depth, pos=(0, 0, z), rot=(tilt, 0, 0), plane="XY", bevel=min(0.1, depth / 3))
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    ym, zf = y0 + h * 0.48, -depth / 2 - 0.02  # o meio da faixa, na frente da prancha (antes do giro)
    t.box("Stripe", stripe, (0.22, h * 0.78, 0.05), pos=(x, ym * c - zf * s, ym * s + zf * c + z), rot=(tilt, 0, 0))


def vitrine_pranchas(t, k):
    W, D = t.W, t.D
    window_base(t, TEAL, WHITE)
    t.box("Rack", WOOD, (W - 1.0, 0.5, 1.0), pos=(0, SILL + 0.25, 0.6))
    for i, (x, c, s) in enumerate(((-4.0, PINK, WHITE), (0.0, YELLOW, RED), (4.0, CYAN, PINK))):
        surfboard(t, c, s, x, SILL + 0.1, 4.2 - 0.4 * (i % 2), 1.7, z=0.4)
    wave = [(-6.2 + 12.4 * i / 10, 8.0 + 0.22 * math.sin(i * math.pi / 2.5), D / 2 - 0.25) for i in range(11)]
    t.sweep("Wave", CYAN, wave, 0.1, seg=4, **NEON)
    t.sphere("Sun", YELLOW, 0.3, pos=(6.0, 7.6, D / 2 - 0.35), seg=6, rings=4, **NEON)


def cadeira_salva_vidas(t, k):
    """Cadeira alta de salva-vidas: pernas brancas, travessas vermelhas, escada na frente, assento, encosto com a cruz e a
    bandeira vermelha."""
    W, H, D = t.W, t.H, t.D
    seat = 7.6
    for sx in (-1, 1):
        for sz in (-1, 1):
            t.box("Leg", WHITE, (0.4, seat, 0.4), pos=(sx * (W / 2 - 0.3), seat / 2, sz * (D / 2 - 0.3)), r=0.08)
        for y in (2.4, 5.0):
            t.box("Brace", RED, (0.25, 0.3, D - 0.6), pos=(sx * (W / 2 - 0.3), y, 0))
    for i in range(5):
        t.box("Rung", RED, (W - 0.9, 0.22, 0.3), pos=(0, 1.2 + 1.25 * i, -D / 2 + 0.3))
    t.box("Brace", RED, (W - 0.9, 0.3, 0.25), pos=(0, 3.7, D / 2 - 0.3))
    t.box("Seat", WHITE, (W, 0.35, D - 0.4), pos=(0, seat + 0.175, 0.1), r=0.1)
    for sx in (-1, 1):
        t.box("Arm", WHITE, (0.3, 0.3, 2.2), pos=(sx * (W / 2 - 0.2), seat + 1.4, 0.6))
        t.box("ArmPost", WHITE, (0.25, 1.1, 0.25), pos=(sx * (W / 2 - 0.2), seat + 0.8, -0.3))
        t.box("BackPost", WHITE, (0.3, 2.7, 0.3), pos=(sx * (W / 2 - 0.4), seat + 1.6, D / 2 - 0.35))
    t.box("Backrest", RED, (W - 0.8, 1.8, 0.2), pos=(0, seat + 1.9, D / 2 - 0.35), r=0.08)
    t.prism("Cross", WHITE, [(-0.2, -0.6), (0.2, -0.6), (0.2, -0.2), (0.6, -0.2), (0.6, 0.2), (0.2, 0.2), (0.2, 0.6),
                             (-0.2, 0.6), (-0.2, 0.2), (-0.6, 0.2), (-0.6, -0.2), (-0.2, -0.2)], 0.06,
            pos=(0, seat + 1.9, D / 2 - 0.48), plane="XY")
    t.cyl("FlagPole", WHITE, H - seat - 0.5, 0.07, pos=(W / 2 - 0.4, seat + 0.5 + (H - seat - 0.5) / 2, D / 2 - 0.35), seg=6)
    t.prism("Flag", RED, [(0.0, 0.0), (1.2, -0.35), (0.0, -0.8)], 0.06, pos=(W / 2 - 0.35 - 1.25, H - 0.1, D / 2 - 0.35),
            plane="XY")


def cocos(t, k):
    """Carrinho de coco: caixa de madeira com rodas, cocos em cima, um com canudo, e a plaquinha de preço."""
    W, D = t.W, t.D
    t.box("Cart", LWOOD, (W - 1.0, 1.9, D - 0.4), pos=(0, 1.8, 0), r=0.2)
    for i in range(2):
        t.box("Plank", WOOD, (W - 0.9, 0.16, 0.06), pos=(0, 1.3 + 0.8 * i, -D / 2 + 0.17))
    for sx in (-1, 1):
        t.cyl("Wheel", DARK, 0.4, 0.85, pos=(sx * (W / 2 - 0.2), 0.85, 0.6), axis="X", seg=10)
        t.cyl("Hub", YELLOW, 0.44, 0.3, pos=(sx * (W / 2 - 0.2), 0.85, 0.6), axis="X", seg=6)
    t.box("Leg", WOOD, (0.3, 0.85, 0.3), pos=(0, 0.43, -D / 2 + 0.8))
    for i, (x, z) in enumerate(((-1.9, -1.1), (-0.5, -1.2), (0.9, -1.1), (-1.2, 0.2), (0.2, 0.2), (1.6, 0.0),
                                (-0.5, 1.4))):
        t.sphere("Coco", GREEN if i % 3 else LEAF, 0.62, pos=(x, 3.33, z), seg=8, rings=5)
    t.cyl("Straw", PINK, 1.0, 0.07, pos=(0.35, 4.15, 0.2), rot=(0, 0, -10), seg=4)
    t.box("Sign", WHITE, (1.5, 1.0, 0.1), pos=(2.4, 3.6, 1.6))
    t.box("Price", RED, (1.0, 0.3, 0.06), pos=(2.4, 3.65, 1.52))
    t.cyl("Stick", WOOD, 1.0, 0.06, pos=(2.4, 2.95, 1.66), seg=4)


PRANCHAS = [(TEAL, YELLOW), (PINK, WHITE), (YELLOW, BLUE)]


def prancha(t, k):
    color, stripe = PRANCHAS[k % 3]
    # encostada na parede: a rabeta no chão, o bico apoiado atrás (o +z do item é a parede)
    surfboard(t, color, stripe, 0.0, 0.05, t.H - 0.3, t.W - 0.6, z=-0.42, tilt=5.0, depth=0.36)
    t.prism("Fin", INK, [(0.0, 0.15), (0.45, 0.15), (0.0, 1.05)], 0.12, pos=(0, 0, 0), rot=(0, -90, 0), plane="XY")


def boia(t, k):
    """Boia salva-vidas pendurada na parede do fundo (anel vermelho e branco) e o pino."""
    cy, r, tube = t.H / 2, 1.45, 0.34
    for q in range(4):
        pts = [(r * math.cos(math.radians(90 * q + 90 * i / 3)), cy + r * math.sin(math.radians(90 * q + 90 * i / 3)), 0.0)
               for i in range(4)]
        t.sweep("Ring", RED if q % 2 else WHITE, pts, tube, seg=6, caps=True)
    t.cyl("Peg", WOOD, 0.3, 0.12, pos=(0, cy + r + tube - 0.15, 0.2), axis="Z", seg=6)


def isopor(t, k):
    W, D = t.W, t.D
    t.box("Box", WHITE, (W, 2.4, D), pos=(0, 1.2, 0), r=0.3)
    t.box("Lid", BLUE, (W, 0.55, D), pos=(0, 2.4 + 0.275, 0), r=0.2)
    t.box("Band", BLUE, (W - 0.1, 0.25, D - 0.1), pos=(0, 0.9, 0))
    t.sweep("Handle", WHITE, [(-1.4, 2.95, 0.0), (-1.2, 3.1, 0.0), (1.2, 3.1, 0.0), (1.4, 2.95, 0.0)], 0.09, seg=4)
    t.box("Logo", RED, (1.4, 0.4, 0.06), pos=(0, 1.6, -D / 2 + 0.03))


def prateleira_chinelos(t, k):
    """Prateleira de parede com pares de chinelos coloridos e a placa laranja em cima."""
    W, H, D = t.W, t.H, t.D
    t.box("Back", LWOOD, (W, H, 0.3), pos=(0, H / 2, D / 2 - 0.15))
    colors = [PINK, CYAN, YELLOW, GREEN, ORANGE, BLUE]
    sole = [(0.0, -0.75), (0.34, -0.5), (0.34, 0.45), (0.0, 0.75), (-0.34, 0.45), (-0.34, -0.5)]
    for row, y in enumerate((0.9, 3.4, 5.9)):
        t.box("Shelf", WOOD, (W - 0.2, 0.18, D - 0.3), pos=(0, y, -0.05))
        for pair in range(2):
            c = colors[(row * 2 + pair) % len(colors)]
            for side in (-1, 1):
                x = -2.0 + 4.0 * pair + side * 0.45
                t.prism("Sole", c, [(x + a, b) for a, b in sole], 0.14, pos=(0, y + 0.16, -0.05), plane="XZ")
                t.sweep("Strap", WHITE, [(x - 0.3, y + 0.24, 0.05), (x, y + 0.45, -0.35), (x + 0.3, y + 0.24, 0.05)], 0.06,
                        seg=3)
    t.box("Sign", ORANGE, (W - 1.0, 0.9, 0.1), pos=(0, H - 0.6, D / 2 - 0.35))
    text_bars(t, WHITE, -2.5, 2.5, H - 0.5, D / 2 - 0.42, n=1)


def espreguicadeira(t, k):
    """Espreguiçadeira de praia: armação branca, lona listrada, encosto levantado no fundo e toalha enrolada."""
    W, D = t.W, t.D
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.25)
        t.sweep("Frame", WHITE, [(x, 0.15, -D / 2 + 0.3), (x, 1.2, -D / 2 + 0.4), (x, 1.3, 0.8), (x, 3.1, D / 2 - 0.4),
                                 (x, 0.15, D / 2 - 0.25)], 0.14, seg=6)
    for i in range(4):
        t.box("Fabric", TEAL if i % 2 else WHITE, (W - 0.7, 0.12, 1.2), pos=(0, 1.28 + 0.02 * i, -D / 2 + 0.8 + 1.2 * i))
    for i in range(3):
        t.box("Fabric", WHITE if i % 2 else TEAL, (W - 0.7, 0.12, 0.85), pos=(0, 1.62 + 0.58 * i, 1.25 + 0.52 * i),
              rot=(-48, 0, 0))
    t.cyl("Towel", PINK, W - 1.0, 0.35, pos=(0, 1.75, -D / 2 + 0.8), axis="X", seg=8)


# ---------------------------------------------------------------------------
# Posto
# ---------------------------------------------------------------------------

POSTO_GREEN = lp.rgb(70, 160, 84)
SNACKS = [(RED, YELLOW), (YELLOW, RED), (BLUE, WHITE), (ORANGE, GREEN), (PURPLE, YELLOW), (GREEN, WHITE)]


def balcao_caixa(t, k):
    """Balcão verde de loja de conveniência com faixa amarela e a prateleira de doces na frente."""
    front = counter_shell(t, POSTO_GREEN, WHITE, kick=INK)
    z = front
    t.box("Stripe", YELLOW, (t.W - 1.0, 0.35, 0.1), pos=(0, 4.0, z - 0.05))
    colors = [RED, YELLOW, BLUE, PINK, ORANGE, PURPLE, CYAN, GREEN]
    for row, y in enumerate((1.4, 2.6)):
        t.box("Rack", WHITE, (12.0, 0.1, 0.28), pos=(0, y - 0.05, z - 0.14))
        for i in range(8):
            t.box("Candy", colors[(i + row * 3) % 8], (1.1, 0.8, 0.22), pos=(-5.25 + 1.5 * i, y + 0.4, z - 0.14))


def step_stand(t, color, steps=3, w=None, d=None, h=0.7):
    """Degraus de expositor em cima da base (cada um mais alto e mais para o fundo); devolve [(y, z), ...] do topo."""
    w = (t.W - 0.8) if w is None else w
    d = (t.D - 0.4) if d is None else d
    out = []
    step_d = d / steps
    for i in range(steps):
        z = -d / 2 + step_d * (i + 0.5)
        hh = h * (i + 1)
        t.box("Step", color, (w, hh, step_d), pos=(0, SILL + hh / 2, z))
        out.append((SILL + hh, z))
    return out


def vitrine_bebidas(t, k):
    """Bebidas geladas em degraus, contra um painel aceso (as garrafas aparecem em silhueta) e o cubo de gelo de neon."""
    W, D = t.W, t.D
    window_base(t, POSTO_GREEN, YELLOW)
    t.box("Panel", lp.rgb(150, 220, 255), (W - 1.0, 3.9, 0.08), pos=(0, SILL + 2.35, D / 2 - 0.1), **NEON)
    t.box("Stripe", BLUE, (W - 1.0, 0.5, 0.06), pos=(0, SILL + 3.6, D / 2 - 0.17))
    tops = step_stand(t, WHITE, steps=3, d=D - 0.6, h=0.5)
    colors = [RED, ORANGE, GREEN, BLUE, YELLOW, PINK]
    for row, (y, z) in enumerate(tops):
        for i in range(6):
            x = -5.4 + 2.15 * i + (0.5 if row % 2 else -0.2)
            c = colors[(i + row * 2) % len(colors)]
            if (i + row) % 3 == 1:
                can(t, c, (x, y, z), h=1.0, r=0.4)
            else:
                bottle(t, c, (x, y, z), h=2.1, r=0.42)
    pts = lp.rounded_outline([(-0.6, -0.5), (0.6, -0.5), (0.6, 0.5), (-0.6, 0.5)], 0.2, steps=1)
    t.loop("Sign", CYAN, [(5.2 + a, 7.75 + b, D / 2 - 0.25) for a, b in pts], 0.08, seg=4, **NEON)


def snack_bag(t, color, label, pos, w=1.2, h=1.5, d=0.5, rot=(0, 0, 0)):
    x, y, z = pos
    t.box("Bag", color, (w, h, d), pos=(x, y + h / 2, z), rot=rot, r=0.18)
    t.box("Label", label, (w * 0.6, h * 0.35, 0.06), pos=(x, y + h * 0.55, z - d / 2), rot=rot)


def vitrine_salgadinhos(t, k):
    D = t.D
    window_base(t, POSTO_GREEN, YELLOW)
    tops = step_stand(t, WHITE, steps=2, d=D - 0.6, h=0.6)
    for row, (y, z) in enumerate(tops):
        for i in range(5 - row):
            c, lab = SNACKS[(i + row * 2) % len(SNACKS)]
            x = -5.0 + 2.5 * i + (1.25 if row else 0.0)
            snack_bag(t, c, lab, (x, y, z), w=1.5, h=1.9, rot=(0, 0, 6 * ((i % 3) - 1)))
    for x in (-4.0, 0.0, 4.0):
        t.box("PriceTag", YELLOW, (1.6, 0.35, 0.08), pos=(x, 7.9, D / 2 - 0.3), **NEON)


def geladeira(t, k):
    """Geladeira de bebidas de duas portas de vidro: caixa oca, luz fria no fundo, letreiro azul aceso em cima."""
    W, H, D = t.W, t.H, t.D
    body_h = H - 1.4
    t.box("Kick", INK, (W - 0.4, 0.3, D - 0.4), pos=(0, 0.15, 0))
    for x in (-W / 2 + 0.25, W / 2 - 0.25):
        t.box("Frame", STEEL, (0.5, body_h, D), pos=(x, 0.3 + body_h / 2, 0), r=0.1, **METAL)
    t.box("Frame", STEEL, (0.3, body_h, 0.6), pos=(0, 0.3 + body_h / 2, -D / 2 + 0.3), **METAL)
    t.box("Back", STEEL, (W - 1.0, body_h, 0.4), pos=(0, 0.3 + body_h / 2, D / 2 - 0.2), **METAL)
    t.box("Floor", STEEL, (W - 1.0, 0.4, D - 0.4), pos=(0, 0.5, -0.2), **METAL)
    t.box("Light", ICE, (W - 1.2, body_h - 1.0, 0.06), pos=(0, 0.3 + body_h / 2, D / 2 - 0.45), **NEON)
    colors = [RED, ORANGE, GREEN, BLUE, YELLOW, PINK]
    for i, y in enumerate((0.75, 3.35, 5.95)):
        t.box("Shelf", GREY, (W - 1.1, 0.08, D - 1.4), pos=(0, y, 0.1), **METAL)
        for j in range(4):
            x = (-2.8, -1.2, 1.2, 2.8)[j]
            c = colors[(i * 2 + j) % len(colors)]
            t.cyl("Drink", c, 1.7, 0.36, pos=(x, y + 0.04 + 0.85, 0.3), seg=6)
    t.box("Top", BLUE, (W, 1.4, D - 0.2), pos=(0, H - 0.7, 0.1), r=0.2)
    t.box("Panel", ICE, (W - 0.8, 0.8, 0.06), pos=(0, H - 0.7, -D / 2 + 0.17), **NEON)
    t.sweep("Snow", BLUE, [(-2.6, H - 0.7, -D / 2 + 0.07), (2.6, H - 0.7, -D / 2 + 0.07)], 0.07, seg=4)
    for sx in (-1, 1):
        x = sx * (W / 4 + 0.1)
        t.box("Glass", GLASS, (W / 2 - 0.7, body_h - 0.6, 0.08), pos=(x, 0.3 + body_h / 2, -D / 2 + 0.1), material="Glass")
        t.box("Handle", STEEL, (0.18, 2.2, 0.18), pos=(sx * 0.55, 4.8, -D / 2 + 0.09), **METAL)


def prateleira_salgadinho(t, k):
    """Gôndola de dois lados com salgadinhos coloridos e o letreiro vermelho em cima."""
    W, H, D = t.W, t.H, t.D
    t.box("Base", INK, (W, 0.45, D), pos=(0, 0.225, 0), r=0.1)
    t.box("Spine", WHITE, (W, H - 1.3, 0.3), pos=(0, 0.45 + (H - 1.3) / 2, 0))
    t.box("Header", RED, (W, 0.85, 0.5), pos=(0, H - 0.425, 0), r=0.12)
    t.box("Neon", YELLOW, (W - 0.8, 0.16, 0.56), pos=(0, H - 0.43, 0), **NEON)
    for side in (-1, 1):
        for row, y in enumerate((0.45, 2.05, 3.65)):
            t.box("Shelf", GREY, (W - 0.2, 0.1, D / 2 - 0.25), pos=(0, y + 0.05, side * (D / 4 + 0.07)), **METAL)
            for i in range(4):
                c, lab = SNACKS[(i + row + (side > 0) * 3) % len(SNACKS)]
                x = -W / 2 + 1.2 + (W - 2.4) * i / 3
                t.box("Bag", c, (1.5, 1.3, 0.55), pos=(x, y + 0.75, side * (D / 4 + 0.15)))
            t.box("Label", YELLOW, (W - 0.6, 0.2, 0.06), pos=(0, y + 0.12, side * (D / 2 - 0.05)))


def freezer_sorvete(t, k):
    """Freezer horizontal de sorvete: tampa de vidro, picolés coloridos por baixo dela e o picolé de enfeite na frente."""
    W, D = t.W, t.D
    t.box("Body", WHITE, (W, 3.1, D - 0.2), pos=(0, 1.55, 0.1), r=0.3)
    t.box("Band", BLUE, (W - 0.1, 0.5, D - 0.3), pos=(0, 2.6, 0.1))
    colors = [PINK, YELLOW, CYAN, ORANGE, GREEN, PURPLE]
    for i in range(10):
        x = -W / 2 + 0.9 + (W - 1.8) * i / 9
        t.box("Popsicle", colors[i % len(colors)], (0.55, 0.28, 0.95), pos=(x, 3.25, -0.5 + 1.2 * (i % 2)))
    t.box("Glass", GLASS, (W - 0.5, 0.12, D - 0.7), pos=(0, 3.48, 0.1), material="Glass")
    for z in (-D / 2 + 0.35, D / 2 - 0.15):
        t.box("Rim", BLUE, (W, 0.12, 0.3), pos=(0, 3.48, z))
    pop = lp.rounded_outline([(-0.7, 0.0), (0.7, 0.0), (0.7, 1.6), (-0.7, 1.6)], [0.1, 0.1, 0.7, 0.7], steps=2)
    t.slab("Sign", PINK, [(a, 0.9 + b) for a, b in pop], 0.1, pos=(-2.2, 0, -D / 2 + 0.08), plane="XY", bevel=0.03)
    t.box("Stick", LWOOD, (0.25, 0.8, 0.08), pos=(-2.2, 0.55, -D / 2 + 0.06))
    t.box("Logo", BLUE, (2.6, 0.6, 0.08), pos=(1.6, 1.5, -D / 2 + 0.06))


def pilha_pneus(t, k):
    W = t.W
    r1, r0, hh = W / 2 - 0.1, 0.95, 1.3
    for i in range(4):
        y = i * hh
        t.lathe("Tire", INK, [(r0, y), (r1, y + 0.25), (r1, y + hh - 0.25), (r0, y + hh), (r0, y)],
                pos=(0.08 * (-1) ** i, 0, 0), seg=8)
    t.cyl("Rim", STEEL, 0.2, 1.0, pos=(0, 4 * hh - 0.15, 0), seg=8, **METAL)
    t.box("Sign", YELLOW, (1.8, 0.4, 0.06), pos=(0, 4 * hh + 0.2, 0.0))


def barril(t, k):
    color = (RED, BLUE)[k % 2]
    r, H = t.W / 2 - 0.12, t.H
    t.lathe("Drum", color, [(0.0, 0.0), (r - 0.1, 0.0), (r, 0.12), (r, H - 0.12), (r - 0.1, H), (0.0, H)], seg=10)
    dark = lp.rgb(int(color[0] * 0.75), int(color[1] * 0.75), int(color[2] * 0.75))
    for y in (H * 0.25, H * 0.75):
        t.cyl("Rib", dark, 0.18, r + 0.04, pos=(0, y, 0), seg=10)
    t.cyl("Band", WHITE, 0.5, r + 0.02, pos=(0, H * 0.5, 0), seg=10)
    t.slab("Drop", YELLOW, [(0.0, 0.5), (0.3, 0.0), (0.2, -0.25), (0.0, -0.32), (-0.2, -0.25), (-0.3, 0.0)], 0.08,
           pos=(0, H * 0.5, -r - 0.04), plane="XY", bevel=0.02)
    t.cyl("Bung", GREY, 0.1, 0.22, pos=(0.6, H - 0.05, 0.3), seg=6)


# ---------------------------------------------------------------------------
# Eletrônicos
# ---------------------------------------------------------------------------

def balcao_vidro(t, k):
    """Balcão escuro com frente de vidro iluminada (celulares acesos atrás do vidro) e filete de neon no tampo."""
    z = counter_shell(t, lp.rgb(36, 36, 52), INK)
    t.box("Neon", CYAN, (t.W - 0.4, 0.1, 0.1), pos=(0, 4.42, -t.D / 2 + 0.05), **NEON)
    t.box("Neon", PINK, (t.W - 1.0, 0.12, 0.1), pos=(0, 0.6, z - 0.05), **NEON)
    colors = [CYAN, PINK, PURPLE, YELLOW, CYAN]
    for i in range(5):
        x = -8.0 + 4.0 * i
        t.box("Light", INK, (3.2, 2.0, 0.06), pos=(x, 2.4, z - 0.03))
        for j in range(3):
            t.box("Phone", lp.rgb(60, 60, 76), (0.7, 1.3, 0.04), pos=(x - 0.9 + 0.9 * j, 2.4, z - 0.08))
            t.box("PhoneScreen", colors[(i + j) % len(colors)], (0.55, 1.1, 0.02), pos=(x - 0.9 + 0.9 * j, 2.4, z - 0.11),
                  **NEON)
    t.box("Glass", GLASS, (t.W - 1.0, 2.5, 0.06), pos=(0, 2.4, z - 0.2), material="Glass")


def vitrine_tvs(t, k):
    """Três TVs ligadas em degraus (a do meio, grande, com o botão de play)."""
    W, D = t.W, t.D
    window_base(t, INK, PURPLE)
    t.box("Neon", PURPLE, (W - 0.4, 0.12, 0.08), pos=(0, 3.5, -D / 2 + 0.04), **NEON)
    screen(t, (0, SILL + 0.55, 0.3), 6.6, 3.8, CYAN, depth=0.4)
    t.prism("Play", YELLOW, [(0.5, -0.6), (-0.7, 0.0), (0.5, 0.6)], 0.05, pos=(0, SILL + 2.45, 0.3 - 0.2 - 0.07),
            plane="XY", **NEON)
    for sx, c in ((-1, PINK), (1, PURPLE)):
        screen(t, (sx * 5.0, SILL + 0.55, -0.2), 3.4, 2.4, c, depth=0.35)
        t.box("Wave", WHITE, (2.2, 0.16, 0.04), pos=(sx * 5.0, SILL + 1.75, -0.2 - 0.175 - 0.06), **NEON)


def vitrine_games(t, k):
    """Videogames: monitor com o joguinho aceso, dois consoles, controles e o fone; controle de neon na placa."""
    W, D = t.W, t.D
    window_base(t, INK, CYAN)
    t.box("Neon", CYAN, (W - 0.4, 0.12, 0.08), pos=(0, 3.5, -D / 2 + 0.04), **NEON)
    sx0, zs = -2.2, 0.5 - 0.175 - 0.05
    screen(t, (sx0, SILL + 0.55, 0.5), 6.0, 3.4, lp.rgb(40, 60, 160), depth=0.35)
    t.box("Ground", GREEN, (5.0, 0.5, 0.04), pos=(sx0, SILL + 1.15, zs - 0.01), **NEON)
    t.cyl("Coin", YELLOW, 0.06, 0.3, pos=(sx0 + 1.2, SILL + 2.3, zs - 0.02), axis="Z", seg=8, **NEON)
    t.box("Hero", RED, (0.5, 0.8, 0.04), pos=(sx0 - 1.0, SILL + 1.8, zs - 0.02), **NEON)
    t.box("Console", WHITE, (2.2, 0.7, 1.6), pos=(3.6, SILL + 0.35, 0.3), r=0.2)
    t.box("Light", CYAN, (1.6, 0.06, 0.06), pos=(3.6, SILL + 0.4, 0.3 - 0.83), **NEON)
    t.box("Console", INK, (0.8, 2.0, 1.6), pos=(5.8, SILL + 1.0, 0.4), r=0.15)
    t.box("Light", PINK, (0.06, 1.4, 0.06), pos=(5.8, SILL + 1.0, 0.4 - 0.83), **NEON)
    for x, c in ((1.4, PURPLE), (3.4, RED)):
        t.box("Pad", c, (1.3, 0.35, 0.75), pos=(x, SILL + 0.2, -0.75), r=0.15)
        for sx in (-1, 1):
            t.sphere("Grip", c, 0.28, pos=(x + sx * 0.55, SILL + 0.18, -0.95), seg=6, rings=4)
    t.torus("Headset", INK, 0.75, 0.1, pos=(3.6, SILL + 1.5, 0.3), rot=(90, 0, 0), seg=8, tseg=3)
    for sx in (-1, 1):
        t.cyl("Cup", PINK, 0.3, 0.32, pos=(3.6 + sx * 0.75, SILL + 0.95, 0.3), axis="X", seg=8)
    pad = lp.rounded_outline([(-1.0, -0.4), (1.0, -0.4), (1.0, 0.4), (-1.0, 0.4)], 0.35, steps=1)
    t.loop("Sign", PURPLE, [(4.5 + a, 7.6 + b, D / 2 - 0.25) for a, b in pad], 0.08, seg=4, **NEON)


def prateleira_tv(t, k):
    """Estante escura com três TVs ligadas (cores diferentes em cada estante) e o filete de neon em cima."""
    W, H, D = t.W, t.H, t.D
    a, b, c = ((PURPLE, CYAN, PINK), (CYAN, PINK, YELLOW), (PINK, PURPLE, CYAN))[k % 3]
    shelf = lp.rgb(52, 52, 68)
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        t.box("Side", shelf, (0.4, H - 0.3, D), pos=(x, (H - 0.3) / 2, 0), r=0.1, **METAL)
    for y in (0.15, 3.95):
        t.box("Shelf", shelf, (W - 0.6, 0.3, D - 0.2), pos=(0, y + 0.15, 0), **METAL)
    t.box("Back", INK, (W - 0.6, H - 0.6, 0.15), pos=(0, (H - 0.6) / 2 + 0.3, D / 2 - 0.1))
    t.box("Top", shelf, (W, 0.3, D), pos=(0, H - 0.15, 0), r=0.1, **METAL)
    t.box("Neon", a, (W - 0.4, 0.12, 0.1), pos=(0, H - 0.15, -D / 2 + 0.05), **NEON)
    for x, col in ((-3.1, b), (3.1, c)):
        screen(t, (x, 0.85, 0.1), 5.4, 2.9, col, depth=0.4)
    screen(t, (0, 4.65, 0.1), 10.8, 4.6, a, depth=0.4)
    t.prism("Play", WHITE, [(0.5, -0.6), (-0.7, 0.0), (0.5, 0.6)], 0.04, pos=(0, 6.95, 0.1 - 0.2 - 0.07), plane="XY",
            **NEON)


def expositor_celulares(t, k):
    """Mesa branca de celulares: 6 telefones em pezinhos, telas acesas, anel de neon no pé."""
    W, D = t.W, t.D
    t.box("Foot", INK, (3.0, 2.9, 2.0), pos=(0, 1.45, 0), r=0.2)
    t.box("Neon", CYAN, (3.06, 0.14, 2.06), pos=(0, 0.6, 0), **NEON)
    t.box("Top", WHITE, (W, 0.4, D), pos=(0, 3.1, 0), r=0.18)
    colors = [CYAN, PINK, PURPLE, YELLOW, GREEN, BLUE]
    cases = [WHITE, INK, PINK, GOLD, BLUE, INK]
    for i in range(6):
        x, z = -3.0 + 1.2 * i, -0.6 + 0.8 * (i % 2)
        t.box("Dock", GREY, (0.5, 0.18, 0.5), pos=(x, 3.39, z))
        t.box("Phone", cases[i], (0.7, 1.25, 0.14), pos=(x, 3.95, z + 0.05), rot=(-15, 0, 0), r=0.06)
        t.box("PhoneScreen", colors[i], (0.58, 1.05, 0.03), pos=(x, 3.95 - 0.02, z + 0.05 - 0.085), rot=(-15, 0, 0), **NEON)


def expositor_videogame(t, k):
    """Móvel de videogame: monitor no topo com o jogo aceso, console e controles, faixas roxas."""
    W, D = t.W, t.D
    t.box("Cabinet", INK, (W, 2.6, D - 0.2), pos=(0, 1.3, 0.1), r=0.2)
    for y in (2.2, 0.4):
        t.box("Neon", PURPLE, (W - 0.3, 0.14, 0.08), pos=(0, y, -D / 2 + 0.06), **NEON)
    t.box("Neck", GREY, (0.5, 0.5, 0.4), pos=(0, 2.85, 0.8), **METAL)
    screen(t, (0, 3.2, 0.8), 5.2, 1.75, lp.rgb(36, 50, 150), depth=0.3, stand=False)
    t.box("Ground", GREEN, (4.4, 0.3, 0.04), pos=(0, 3.55, 0.8 - 0.15 - 0.05), **NEON)
    t.cyl("Coin", YELLOW, 0.05, 0.22, pos=(1.0, 4.3, 0.8 - 0.15 - 0.06), axis="Z", seg=8, **NEON)
    t.box("Console", WHITE, (1.8, 0.5, 1.2), pos=(-2.6, 2.85, -0.6), r=0.18)
    for x, c in ((0.6, CYAN), (2.6, PINK)):
        t.box("Pad", c, (1.2, 0.3, 0.7), pos=(x, 2.75, -1.1), r=0.13)


def cadeira_gamer(t, k):
    """Cadeira gamer roxa e preta, encosto alto com faixa rosa, base de estrela."""
    for i in range(5):
        a = math.radians(72 * i)
        t.box("Star", INK, (0.25, 0.2, 1.35), pos=(0.65 * math.sin(a), 0.3, 0.65 * math.cos(a)),
              rot=(0, math.degrees(a), 0))
        t.cyl("Caster", GREY, 0.2, 0.15, pos=(1.3 * math.sin(a), 0.1, 1.3 * math.cos(a)), seg=6)
    t.cyl("Lift", GREY, 1.2, 0.14, pos=(0, 1.0, 0), seg=6, **METAL)
    t.box("Seat", PURPLE, (2.6, 0.5, 2.4), pos=(0, 1.75, -0.15), r=0.2)
    back = lp.rounded_outline([(-1.2, 0.0), (1.2, 0.0), (1.0, 2.6), (-1.0, 2.6)], [0.1, 0.1, 0.5, 0.5], steps=2)
    t.slab("Back", INK, [(a, 1.9 + b) for a, b in back], 0.45, pos=(0, 0, 0.75), rot=(6, 0, 0), plane="XY", bevel=0.12)
    c, s = math.cos(math.radians(6)), math.sin(math.radians(6))
    zf = -0.225 - 0.03  # na frente do encosto (antes do giro)
    t.box("Stripe", PINK, (0.4, 2.1, 0.06), pos=(0, 3.2 * c - zf * s, 3.2 * s + zf * c + 0.75), rot=(6, 0, 0))
    for sx in (-1, 1):
        t.box("Arm", INK, (0.3, 0.2, 1.6), pos=(sx * 1.35, 2.45, -0.1))
        t.box("ArmPost", GREY, (0.2, 0.55, 0.2), pos=(sx * 1.35, 2.1, 0.2))


def caixa_som(t, k):
    """Caixa de som alta com dois alto-falantes de anel aceso."""
    W, H, D = t.W, t.H, t.D
    t.box("Cabinet", INK, (W, H, D - 0.2), pos=(0, H / 2, 0.1), r=0.25)
    for y, r, c in ((2.0, 1.05, PINK), (5.0, 0.7, CYAN)):
        t.lathe("Cone", GREY, [(0.0, 0.0), (r, 0.0), (0.0, 0.32)], pos=(0, y, -D / 2 + 0.12), rot=(90, 0, 0), seg=10)
        t.torus("Ring", c, r, 0.08, pos=(0, y, -D / 2 + 0.12), rot=(90, 0, 0), seg=10, tseg=3, **NEON)
    t.cyl("Tweeter", GREY, 0.2, 0.25, pos=(0, 6.3, -D / 2 + 0.16), axis="Z", seg=8)


def neon_parede(t, k):
    """Faixa de neon na parede do lado: raio em zigue-zague e um filete reto em outra cor."""
    W, H = t.W, t.H
    c1, c2 = (CYAN, PINK) if k % 2 == 0 else (PINK, CYAN)
    n = 14
    pts = [(-W / 2 + 0.2 + (W - 0.4) * i / n, H / 2 + (0.22 if i % 2 else -0.22), 0.0) for i in range(n + 1)]
    t.sweep("Zig", c1, pts, 0.1, seg=4, **NEON)
    t.box("Bar", c2, (W - 0.2, 0.1, 0.1), pos=(0, 0.06, 0.1), **NEON)


# ---------------------------------------------------------------------------
# Joalheria
# ---------------------------------------------------------------------------

STONES = [CYAN, PINK, lp.rgb(255, 60, 80), PURPLE, YELLOW, lp.rgb(90, 255, 140)]


def balcao_marmore(t, k):
    """Balcão de mármore branco com frisos dourados e três painéis de veludo verde de moldura dourada."""
    z = counter_shell(t, MARBLE, MARBLE, body_mat="Marble", top_mat="Marble")
    for y in (0.35, 4.1):
        t.box("Gold", GOLD, (t.W - 1.0, 0.18, 0.1), pos=(0, y, z - 0.05), **METAL)
    for x in (-7.0, 0.0, 7.0):
        t.box("Panel", DGREEN, (5.6, 2.6, 0.06), pos=(x, 2.2, z - 0.03))
        frame_loop(t, "Gold", GOLD, x, 2.2, z - 0.08, 2.9, 1.4, 0.4, tube=0.07, material="Metal")


def velvet_base(t):
    """Base verde de friso dourado e o painel de mármore com moldura dourada atrás das joias."""
    window_base(t, lp.rgb(40, 96, 58), GOLD)
    t.box("Back", MARBLE, (t.W - 0.6, 4.2, 0.2), pos=(0, SILL + 2.1, t.D / 2 - 0.15), material="Marble")
    frame_loop(t, "Gold", GOLD, 0.0, SILL + 2.1, t.D / 2 - 0.3, 6.4, 1.9, 0.6, tube=0.08, material="Metal")


def vitrine_colares(t, k):
    """Três bustos de veludo com colares de ouro e pingentes acesos; estrelinhas de brilho de neon."""
    velvet_base(t)
    for i, x in enumerate((-4.2, 0.0, 4.2)):
        # busto de veludo (ombros e pescoço, recortado e com a borda redonda) e o colar em U com o pingente aceso
        half = [(1.35, 0.0), (1.35, 0.35), (1.15, 0.95), (0.6, 1.4), (0.46, 1.7), (0.46, 2.55), (0.3, 2.75)]
        bust = [(x + a, SILL + b) for a, b in half] + [(x - a, SILL + b) for a, b in reversed(half)]
        t.slab("Bust", VIOLET, bust, 0.9, pos=(0, 0, 0.35), plane="XY", bevel=0.25, seg=2)
        chain = [(x + 0.55 * math.sin(a), SILL + 1.62 - 0.62 * math.cos(a) ** 2 * 1.0, 0.35 - 0.47) for a in
                 (math.radians(-80 + 160 * j / 8) for j in range(9))]
        t.sweep("Necklace", GOLD, chain, 0.06, seg=4, **METAL)
        gem(t, STONES[i], (x, SILL + 0.62, 0.35 - 0.55), r=0.34)
    for x, y in ((-6.0, 7.6), (6.1, 7.3), (-2.1, 8.0), (2.2, 7.9)):
        t.prism("Sparkle", WHITE, star_outline(x, y, 0.35, 0.1, n=4), 0.05, pos=(0, 0, t.D / 2 - 0.3), plane="XY", **NEON)


def vitrine_aneis(t, k):
    """Anéis em caixinhas de veludo e, no meio, uma coroa com pedras acesas num pedestal debaixo de uma redoma."""
    velvet_base(t)
    for x, stone in ((-5.2, CYAN), (-2.6, PINK), (2.6, lp.rgb(255, 60, 80)), (5.2, PURPLE)):
        t.box("RingBox", VELVET, (1.2, 0.6, 1.0), pos=(x, SILL + 0.3, -0.3))
        t.box("RingLid", VELVET, (1.2, 0.9, 0.18), pos=(x, SILL + 0.95, 0.15), rot=(-15, 0, 0))
        ring(t, (x, SILL + 0.6, -0.3), r=0.28, stone=stone)
    t.lathe("Pedestal", MARBLE, [(0.0, 0.0), (1.1, 0.0), (0.6, 0.45), (0.6, 1.2), (0.95, 1.35), (0.0, 1.35)],
            pos=(0, SILL, 0.1), seg=10, material="Marble")
    cy = SILL + 1.35
    t.lathe("Crown", GOLD, [(0.0, 0.0), (0.85, 0.0), (0.9, 0.45), (0.0, 0.45)], pos=(0, cy, 0.1), seg=10, **METAL)
    for i in range(5):
        a = math.radians(72 * i)
        px, pz = 0.78 * math.sin(a), 0.1 + 0.78 * math.cos(a)
        t.cyl("Spike", GOLD, 0.7, 0.13, radius2=0.03, pos=(px, cy + 0.8, pz), seg=4, **METAL)
        gem(t, STONES[i], (px, cy + 0.12, pz - 0.0), r=0.14, seg=4)
    t.lathe("Glass", GLASS, [(1.15, 0.0), (1.15, 2.1), (0.9, 2.7), (0.0, 3.0)], pos=(0, cy - 0.05, 0.1), seg=10,
            material="Glass")


def coluna(t, k):
    """Coluna dourada do chão ao teto: base em degraus, fuste e capitel, com a cinta de mármore no meio."""
    H, r = t.H, t.W / 2
    t.lathe("Column", GOLD, [(0.0, 0.0), (r, 0.0), (r, 0.45), (r - 0.3, 0.75), (r - 0.5, 1.1), (r - 0.5, H - 1.1),
                             (r - 0.3, H - 0.75), (r, H - 0.45), (r, H), (0.0, H)], seg=12, **METAL)
    t.cyl("Band", WHITE, 0.3, r - 0.42, pos=(0, H / 2, 0), seg=12, material="Marble")


def tapete_vermelho(t, k):
    W, H, D = t.W, t.H, t.D
    t.box("Border", GOLD, (W, H * 0.6, D), pos=(0, H * 0.3, 0), material="Fabric")
    t.box("Carpet", lp.rgb(196, 30, 46), (W - 0.8, H, D - 0.8), pos=(0, H / 2, 0), material="Fabric")


def vitrine_joias(t, k):
    """Balcão de mármore com caixa de vidro em cima: veludo verde com anéis, colares e pedras acesas."""
    W, H, D = t.W, t.H, t.D
    t.box("Base", MARBLE, (W, 3.0, D), pos=(0, 1.5, 0), r=0.2, material="Marble")
    t.box("Gold", GOLD, (W - 0.1, 0.2, D - 0.1), pos=(0, 2.85, 0), **METAL)
    t.box("Kick", GOLD, (W - 0.3, 0.3, D - 0.3), pos=(0, 0.15, 0), **METAL)
    t.box("Velvet", DGREEN, (W - 0.6, 0.12, D - 0.6), pos=(0, 3.06, 0), material="Fabric")
    for i in range(5):
        x = -W / 2 + 1.4 + (W - 2.8) * i / 4
        if i % 2 == 0:
            ring(t, (x, 3.12, -0.6), r=0.3, stone=STONES[(i + k) % 6])
            gem(t, STONES[(i + 2 + k) % 6], (x + 0.2, 3.12, 0.8), r=0.34)
        else:
            t.torus("Necklace", GOLD, 0.6, 0.06, pos=(x, 3.2, 0.2), seg=10, tseg=3, **METAL)
            gem(t, STONES[(i + k) % 6], (x, 3.12, -0.45), r=0.28, seg=5)
    t.box("Glass", GLASS, (W - 0.3, H - 3.2, D - 0.3), pos=(0, 3.2 + (H - 3.2) / 2, 0), r=0.08, material="Glass")


def cofre_grande(t, k):
    """Cofre gigante: caixa de aço arredondada, porta redonda com volante dourado, parafusos, teclado aceso e barras de
    ouro em cima."""
    W, H, D = t.W, t.H, t.D
    body_h = H - 0.8
    steel = lp.rgb(112, 122, 142)
    t.box("Body", steel, (W, body_h, D - 1.2), pos=(0, body_h / 2, 0.6), r=0.5, **METAL)
    z = -D / 2 + 1.2  # a frente da caixa
    door = lp.rgb(150, 160, 178)
    t.cyl("Door", door, 0.35, 4.0, pos=(0, 5.4, z - 0.175), axis="Z", seg=16, **METAL)
    t.cyl("Door", lp.rgb(170, 180, 196), 0.1, 3.3, pos=(0, 5.4, z - 0.4), axis="Z", seg=16, **METAL)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        t.cyl("Bolt", GOLD, 0.12, 0.2, pos=(3.65 * math.cos(a), 5.4 + 3.65 * math.sin(a), z - 0.4), axis="Z", seg=6,
              **METAL)
    t.torus("Wheel", GOLD, 1.3, 0.16, pos=(0, 5.4, z - 0.75), rot=(90, 0, 0), seg=12, tseg=3, **METAL)
    for i in range(3):
        t.box("Spoke", GOLD, (2.6, 0.2, 0.15), pos=(0, 5.4, z - 0.75), rot=(0, 0, 60 * i), **METAL)
    t.cyl("Hub", GOLD, 0.4, 0.4, pos=(0, 5.4, z - 0.75), axis="Z", seg=8, **METAL)
    t.box("Keypad", INK, (1.2, 1.6, 0.12), pos=(4.0, 2.0, z - 0.06))
    t.box("Keys", lp.rgb(80, 255, 140), (0.8, 0.9, 0.04), pos=(4.0, 1.9, z - 0.14), **NEON)
    for sy in (-1, 1):
        t.box("Hinge", GOLD, (0.5, 1.4, 0.5), pos=(-4.15, 5.4 + sy * 2.2, z - 0.25), **METAL)
    for sx in (-1, 1):
        t.box("Foot", INK, (1.2, 0.4, 1.2), pos=(sx * (W / 2 - 1.0), 0.2, 0.6))
    bar = [(-0.6, 0.0), (0.6, 0.0), (0.45, 0.4), (-0.45, 0.4)]
    for x, zz, y in ((-1.4, -0.6, 0.0), (0.0, -0.6, 0.0), (1.4, -0.6, 0.0), (-0.7, 0.4, 0.0), (0.7, 0.4, 0.0),
                     (0.0, -0.1, 0.4)):
        t.prism("GoldBar", GOLD, [(x + a, body_h + y + b) for a, b in bar], 0.7, pos=(0, 0, zz + 0.8), plane="XY", **METAL)


def lustre(t, k):
    """Lustre dourado: haste no teto, aro com gotas de cristal acesas e velas com chama de neon."""
    H = t.H
    t.cyl("Rod", GOLD, 1.2, 0.08, pos=(0, H - 0.6, 0), seg=6, **METAL)
    t.lathe("Body", GOLD, [(0.0, 0.8), (0.8, 1.4), (0.5, 2.0), (0.25, 2.6), (0.0, 2.7)], seg=8, **METAL)
    t.torus("Ring", GOLD, 3.2, 0.14, pos=(0, 1.6, 0), seg=12, tseg=3, **METAL)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        x, z = 3.2 * math.sin(a), 3.2 * math.cos(a)
        t.lathe("Crystal", ICE, [(0.0, 0.0), (0.2, 0.4), (0.0, 1.5)], pos=(x, 0.3, z), seg=4, **NEON)
        if i % 2 == 0:
            xa, za = 2.0 * math.sin(a + 0.4), 2.0 * math.cos(a + 0.4)
            t.sweep("Arm", GOLD, [(0.0, 1.4, 0.0), (xa * 0.6, 1.5, za * 0.6), (xa, 1.9, za)], 0.07, seg=4, **METAL)
            t.cyl("Candle", WHITE, 0.5, 0.12, pos=(xa, 2.15, za), seg=6)
            t.cyl("Flame", WARM, 0.4, 0.12, radius2=0.0, pos=(xa, 2.6, za), seg=4, **NEON)


def pufe(t, k):
    r, H = t.W / 2, t.H
    t.cyl("Base", GOLD, 0.25, r - 0.3, pos=(0, 0.125, 0), seg=10, **METAL)
    t.lathe("Seat", DGREEN, [(0.0, 0.25), (r - 0.15, 0.25), (r, 0.6), (r, H - 0.5), (r - 0.4, H - 0.12), (0.0, H - 0.1)],
            seg=12, material="Fabric")
    t.sphere("Button", GOLD, 0.14, pos=(0, H - 0.14, 0), seg=6, rings=4, **METAL)


# ---------------------------------------------------------------------------
# Task 18: o que enche as lojas (desenhado em studs, k = 1)
# ---------------------------------------------------------------------------

CARDBOARD = lp.rgb(204, 156, 100)
TAPE = lp.rgb(232, 206, 150)
CHALK = lp.rgb(44, 64, 54)
VELVET_RED = lp.rgb(170, 32, 58)
SILVER = lp.rgb(214, 224, 236)
# a cor de cada loja nos enfeites que se repetem: (destaque, moldura)
THEME = dict(
    Pastelaria=(RED, WOOD),
    Quiosque=(TEAL, LWOOD),
    Posto=(lp.rgb(70, 160, 84), YELLOW),
    Eletronicos=(PURPLE, INK),
    Joalheria=(DGREEN, GOLD),
)
# o pedestal de cada loja: (corpo, acabamento, material do corpo)
PEDESTAL_LOOK = dict(
    Pastelaria=(RED, CREAM, ""),
    Quiosque=(LWOOD, TEAL, ""),
    Posto=(lp.rgb(70, 160, 84), YELLOW, ""),
    Eletronicos=(lp.rgb(36, 36, 52), PURPLE, ""),
    Joalheria=(MARBLE, GOLD, "Marble"),
)


def pedestal(t, k):
    """O pedestal de um item das vitrines (Task 18): pé e tampo no acabamento da loja, o corpo, a faixa de luz em volta
    e o anel de luz no tampo na cor da raridade (o item fica no meio do anel), e a caixa de vidro (Vidro, que a âncora
    deixa transparente) com as quinas e a tampa. O do Lendário fica num tablado redondo aceso, tem a coroa dourada em
    cima e a estrela na frente."""
    rarity = t.it["name"][len("Pedestal"):]
    glow = lp.rgb(*interiors.RARITY_COLOR[rarity])
    body, trim, mat = PEDESTAL_LOOK[t.sid]
    metal = "Metal" if trim == GOLD else ""
    W, H = t.W, t.H
    top = interiors.pedestal_of(rarity)["top"]
    legend = rarity == "Lendario"
    y0, w = 0.0, W
    if legend:  # o tablado: o pedestal fica em cima, no meio
        t.cyl("Podium", trim, 0.5, W / 2, pos=(0, 0.25, 0), seg=16, material=metal)
        t.cyl("Glow", glow, 0.1, W / 2 - 0.35, pos=(0, 0.55, 0), seg=16, **NEON)
        y0, w = 0.6, 5.0
    t.box("Plinth", trim, (w, 0.55, w), pos=(0, y0 + 0.275, 0), material=metal)
    t.box("Glow", glow, (w - 0.5, 0.14, w - 0.5), pos=(0, y0 + 0.62, 0), **NEON)
    bh = top - 1.05 - y0
    t.box("Body", body, (w - 0.9, bh, w - 0.9), pos=(0, y0 + 0.55 + bh / 2, 0), r=0.3, material=mat)
    t.box("Band", glow, (w - 0.8, 0.22, w - 0.8), pos=(0, top - 0.85, 0), **NEON)
    t.box("Top", trim, (w, 0.4, w), pos=(0, top - 0.2, 0), r=0.15, material=metal)
    t.torus("Ring", glow, (w - 1.1) / 2, 0.12, pos=(0, top + 0.02, 0), seg=12, tseg=3, **NEON)
    cap = H - (0.6 if legend else 0.0)  # o topo da tampa; o Lendário tem a coroa dourada em cima dela
    gh = cap - top - 0.4
    t.box("Glass", GLASS, (w - 0.6, gh, w - 0.6), pos=(0, top + gh / 2, 0), material="Glass")
    for sx in (-1, 1):
        for sz in (-1, 1):
            t.box("Post", trim, (0.22, gh, 0.22), pos=(sx * (w / 2 - 0.32), top + gh / 2, sz * (w / 2 - 0.32)), material=metal)
    t.box("Cap", trim, (w - 0.2, 0.4, w - 0.2), pos=(0, cap - 0.2, 0), r=0.15, material=metal)
    if legend:
        for i in range(8):
            a = math.radians(45 * i)
            t.cyl("Spike", GOLD, 0.6, 0.18, radius2=0.03, pos=((w / 2 - 0.5) * math.sin(a), cap + 0.3,
                                                                 (w / 2 - 0.5) * math.cos(a)), seg=4, **METAL)
        t.slab("Star", GOLD, star_outline(0, 0, 0.75, 0.32), 0.12, pos=(0, y0 + 1.9, -w / 2 + 0.38), plane="XY", bevel=0.04,
               material="Metal")


def planta(t, k):
    """Planta num vaso, do jeito de cada loja: arbusto com flores (Pastelaria e Posto), coqueirinho (Quiosque), espada
    de são jorge (Eletrônicos) e topiária num vaso dourado (Joalheria)."""
    W, H = t.W, t.H
    pots = dict(Pastelaria=RED, Quiosque=lp.rgb(230, 200, 150), Posto=lp.rgb(200, 110, 80), Eletronicos=INK, Joalheria=GOLD)
    pot = pots[t.sid]
    ph = 1.6
    t.lathe("Pot", pot, [(0.0, 0.0), (W * 0.3, 0.0), (W * 0.42, ph - 0.2), (W * 0.46, ph), (0.0, ph)], seg=10,
            material="Metal" if pot == GOLD else "")
    t.cyl("Soil", lp.rgb(90, 60, 40), 0.1, W * 0.4, pos=(0, ph, 0), seg=8)
    if t.sid == "Quiosque":
        t.sweep("Trunk", lp.rgb(150, 110, 70), [(0, ph, 0), (0.15, ph + 1.6, 0.05), (0.05, H - 0.8, 0)], 0.16, seg=5)
        for i in range(6):
            a = math.radians(60 * i + 15)
            tip = (1.35 * math.sin(a), H - 1.5, 1.35 * math.cos(a))
            mid = (0.75 * math.sin(a), H - 0.4, 0.75 * math.cos(a))
            t.sweep("Leaf", LEAF if i % 2 else DGREEN, [(0.05, H - 0.8, 0), mid, tip], 0.17, seg=3)
        for i in range(3):
            t.sphere("Coco", lp.rgb(120, 80, 45), 0.2, pos=(0.25 * math.cos(2.1 * i), H - 1.05, 0.25 * math.sin(2.1 * i)),
                     seg=6, rings=4)
    elif t.sid == "Eletronicos":
        for i in range(7):
            a = math.radians(52 * i)
            r = 0.35 + 0.1 * (i % 3)
            h = H - ph - 0.4 - 0.6 * (i % 3)
            t.prism("Leaf", DGREEN if i % 2 else LEAF, [(-0.22, 0.0), (0.22, 0.0), (0.0, h)], 0.12,
                    pos=(r * math.sin(a), ph, r * math.cos(a)), rot=(0, math.degrees(a), 4 * (i % 3 - 1)), plane="XY")
    elif t.sid == "Joalheria":
        t.cyl("Stem", WOOD, H - ph - 2.2, 0.12, pos=(0, ph + (H - ph - 2.2) / 2, 0), seg=5)
        t.sphere("Topiary", DGREEN, 1.25, pos=(0, H - 1.25, 0), seg=9, rings=5)
        t.sphere("Topiary", LEAF, 0.55, pos=(0, ph + 0.55, 0), seg=7, rings=4)
    else:
        t.blob("Bush", LEAF, 1.35, pos=(0, ph + 1.45, 0), scale=(1.0, 0.95, 1.0), sub=1, seed=k + 3)
        t.blob("Bush", DGREEN, 0.95, pos=(0.35, ph + 2.6, -0.1), scale=(1.0, 0.9, 1.0), sub=1, seed=k + 7)
        flower = PINK if t.sid == "Posto" else YELLOW
        for i in range(5):
            a = math.radians(72 * i + 20)
            t.sphere("Flower", flower if i % 2 else WHITE, 0.22, pos=(1.15 * math.sin(a), ph + 1.7 + 0.4 * (i % 3),
                                                                        1.15 * math.cos(a)), seg=5, rings=3)


def quadro(t, k):
    """Quadro na parede: moldura e a pintura do tema da loja (o pastel, o pôr do sol na praia, o raio de neon, a paisagem
    de morros; na Joalheria, com a moldura de ouro)."""
    W, H, D = t.W, t.H, t.D
    frame = THEME[t.sid][1]
    z = D / 2 - 0.12
    t.box("Frame", frame, (W, H, 0.24), pos=(0, H / 2, z), r=0.08, material="Metal" if frame == GOLD else "")
    zc = z - 0.14
    sky = (lp.rgb(120, 200, 255), lp.rgb(255, 170, 90), lp.rgb(150, 210, 255), lp.rgb(40, 30, 70), lp.rgb(170, 220, 255))
    style = list(THEME).index(t.sid)
    t.box("Canvas", sky[style], (W - 0.7, H - 0.7, 0.05), pos=(0, H / 2, zc))
    zf = zc - 0.05
    w2, h0 = (W - 0.9) / 2, 0.45
    if t.sid == "Pastelaria":
        t.slab("Pastel", GOLDEN, [(a, -b) for a, b in half_moon(1.5, n=6, k=0.7)], 0.08, pos=(0, H / 2 - 0.6, zf),
               plane="XY", bevel=0.03)
        t.sphere("Sun", YELLOW, 0.5, pos=(w2 - 0.5, H - 1.0, zf), scale=(1, 1, 0.2), seg=8, rings=4)
    elif t.sid == "Quiosque":
        t.box("Sea", BLUE, (W - 0.7, 1.4, 0.05), pos=(0, h0 + 0.7, zf))
        t.sphere("Sun", YELLOW, 0.7, pos=(0, h0 + 1.5, zc - 0.01), scale=(1, 1, 0.1), seg=10, rings=4)
        t.box("Sand", STRAW, (W - 0.7, 0.5, 0.06), pos=(0, h0 + 0.25, zf - 0.01))
    elif t.sid == "Eletronicos":
        t.prism("Bolt", YELLOW, [(-0.3, 1.4), (0.6, 1.4), (0.1, 0.2), (0.7, 0.2), (-0.5, -1.4), (-0.1, -0.1), (-0.7, -0.1)],
                0.06, pos=(0, H / 2, zf), plane="XY", **NEON)
    else:
        for i, (x, h, c) in enumerate(((-w2 * 0.45, 2.2, lp.rgb(90, 150, 110)), (w2 * 0.35, 1.6, lp.rgb(70, 130, 90)))):
            t.prism("Hill", c, [(x - 1.6, h0), (x + 1.6, h0), (x, h0 + h)], 0.05, pos=(0, 0, zf - 0.01 * i), plane="XY")
        t.sphere("Sun", YELLOW if t.sid != "Joalheria" else WHITE, 0.4, pos=(w2 - 0.6, H - 1.0, zf), scale=(1, 1, 0.2),
                 seg=8, rings=4)


def relogio(t, k):
    """Relógio redondo de parede: aro na cor da loja, mostrador branco, marcas das horas e os ponteiros."""
    W, H, D = t.W, t.H, t.D
    accent = THEME[t.sid][0]
    r = W / 2
    cy, z = H / 2, D / 2 - 0.15
    t.cyl("Rim", accent, 0.3, r, pos=(0, cy, z), axis="Z", seg=14)
    t.cyl("Face", WHITE, 0.06, r - 0.25, pos=(0, cy, z - 0.17), axis="Z", seg=12)
    for i in range(4):
        a = math.radians(90 * i)
        t.box("Tick", INK, (0.14, 0.4, 0.04), pos=((r - 0.55) * math.sin(a), cy + (r - 0.55) * math.cos(a), z - 0.22),
              rot=(0, 0, -90 * i))
    t.box("Hand", INK, (0.14, r - 0.7, 0.04), pos=(0.0, cy + (r - 0.7) / 2, z - 0.26))
    t.box("Hand", accent, (0.1, r - 0.45, 0.04), pos=((r - 0.45) / 2 * 0.87, cy - (r - 0.45) / 2 * 0.5, z - 0.3),
          rot=(0, 0, 120))
    t.cyl("Hub", INK, 0.12, 0.16, pos=(0, cy, z - 0.3), axis="Z", seg=6)


def cartaz(t, k):
    """Cartaz de papel na parede: faixa de cima na cor da loja, o desenho e as linhas de texto."""
    W, H, D = t.W, t.H, t.D
    accent = THEME[t.sid][0]
    z = D / 2 - 0.06
    paper = lp.rgb(255, 250, 236) if t.sid != "Eletronicos" else lp.rgb(36, 24, 70)
    t.box("Paper", paper, (W, H, 0.12), pos=(0, H / 2, z))
    zf = z - 0.08
    t.box("Header", accent, (W - 0.5, 1.1, 0.05), pos=(0, H - 0.85, zf))
    text_bars(t, WHITE, -W / 2 + 0.6, W / 2 - 1.2, H - 0.85, zf - 0.03, n=1)
    icon = (YELLOW, ORANGE, RED, CYAN, GOLD)[list(THEME).index(t.sid)]
    if t.sid == "Eletronicos":
        t.box("Screen", CYAN, (W - 1.4, 2.2, 0.05), pos=(0, H / 2 + 0.1, zf), **NEON)
        t.prism("Play", WHITE, [(0.5, -0.6), (-0.7, 0.0), (0.5, 0.6)], 0.04, pos=(0, H / 2 + 0.1, zf - 0.04), plane="XY",
                **NEON)
    else:
        t.prism("Badge", icon, star_outline(0, 0, 1.2, 0.6, n=8), 0.06, pos=(0, H / 2 + 0.2, zf), plane="XY")
        t.box("Price", RED if icon != RED else WHITE, (1.3, 0.5, 0.04), pos=(0, H / 2 + 0.2, zf - 0.05))
    text_bars(t, INK if t.sid != "Eletronicos" else PINK, -W / 2 + 0.6, W / 2 - 0.6, 1.6, zf, n=3, gap=0.45, h=0.16)


def neon_placa(t, k):
    """Letreiro de neon pequeno na parede: o painel escuro e o desenho aceso do tema (pastel, coqueiro, xícara de café,
    raio, diamante)."""
    W, H, D = t.W, t.H, t.D
    z = D / 2 - 0.08
    t.box("Panel", lp.rgb(28, 26, 36), (W, H, 0.16), pos=(0, H / 2, z), r=0.06)
    zf = z - 0.12
    cy = H / 2
    if t.sid == "Pastelaria":
        t.loop("Neon", lp.rgb(255, 190, 70), [(a, cy - 0.6 - b, zf) for a, b in half_moon(1.6, n=6, k=0.8)], 0.09, seg=4,
               **NEON)
        for i in range(3):
            t.sweep("Steam", WHITE, [(-0.8 + 0.8 * i, cy + 0.6, zf), (-0.6 + 0.8 * i, cy + 1.1, zf),
                                     (-0.8 + 0.8 * i, cy + 1.55, zf)], 0.07, seg=4, **NEON)
        t.sweep("Word", PINK, [(-3.3, cy - 1.2, zf), (-3.3, cy + 1.2, zf)], 0.08, seg=4, **NEON)
        t.sweep("Word", PINK, [(3.3, cy - 1.2, zf), (3.3, cy + 1.2, zf)], 0.08, seg=4, **NEON)
    elif t.sid == "Quiosque":
        t.sweep("Palm", YELLOW, [(-0.4, cy - 1.4, zf), (-0.1, cy - 0.2, zf), (0.3, cy + 0.9, zf)], 0.09, seg=4, **NEON)
        for dx, dy in ((-1.6, -0.4), (1.5, -0.3), (-0.9, 0.5), (1.0, 0.45)):
            t.sweep("Leaf", LEAF, [(0.3, cy + 0.9, zf), (0.3 + dx * 0.6, cy + 0.9 + dy + 0.3, zf),
                                   (0.3 + dx, cy + 0.9 + dy - 0.25, zf)], 0.08, seg=4, **NEON)
        wave = [(-3.4 + 6.8 * i / 8, cy - 1.45 + 0.2 * math.sin(i * math.pi / 2), zf) for i in range(9)]
        t.sweep("Wave", CYAN, wave, 0.09, seg=4, **NEON)
    elif t.sid == "Posto":
        cup = lp.rounded_outline([(-0.9, -1.0), (0.9, -1.0), (1.1, 0.9), (-1.1, 0.9)], 0.2, steps=1)
        t.loop("Cup", ORANGE, [(a - 1.0, cy + b, zf) for a, b in cup], 0.09, seg=4, **NEON)
        t.sweep("Steam", WHITE, [(-1.3, cy + 1.1, zf), (-1.0, cy + 1.5, zf), (-1.2, cy + 1.85, zf)], 0.07, seg=4, **NEON)
        t.sweep("Steam", WHITE, [(-0.7, cy + 1.1, zf), (-0.4, cy + 1.5, zf), (-0.6, cy + 1.85, zf)], 0.07, seg=4, **NEON)
        for i in range(3):
            t.box("Bar", YELLOW, (1.5 - 0.3 * i, 0.22, 0.06), pos=(2.2, cy + 0.7 - 0.7 * i, zf), **NEON)
    elif t.sid == "Eletronicos":
        bolt = [(-0.3, 1.5), (0.7, 1.5), (0.1, 0.2), (0.8, 0.2), (-0.6, -1.5), (-0.1, -0.15), (-0.8, -0.15)]
        t.loop("Bolt", YELLOW, [(a - 1.8, cy + b, zf) for a, b in bolt], 0.08, seg=4, **NEON)
        for r in (0.6, 1.2):
            arc = [(1.9 + r * math.cos(math.radians(a)), cy - 0.9 + r * math.sin(math.radians(a)), zf) for a in (40, 90, 140)]
            t.sweep("Wifi", CYAN, arc, 0.08, seg=4, **NEON)
        t.sphere("Dot", PINK, 0.25, pos=(1.9, cy - 0.9, zf), scale=(1, 1, 0.3), seg=6, rings=4, **NEON)
    else:
        gem_o = [(0.0, -1.6), (1.6, 0.4), (1.0, 1.2), (-1.0, 1.2), (-1.6, 0.4)]
        t.loop("Gem", CYAN, [(a, cy + b, zf) for a, b in gem_o], 0.09, seg=4, **NEON)
        t.sweep("Facet", WHITE, [(-1.6, cy + 0.4, zf - 0.02), (1.6, cy + 0.4, zf - 0.02)], 0.06, seg=4, **NEON)
        for x, y in ((-2.9, 1.2), (2.8, -0.9), (2.6, 1.3)):
            t.prism("Sparkle", YELLOW, star_outline(x, cy + y, 0.4, 0.1, n=4), 0.05, pos=(0, 0, zf), plane="XY", **NEON)


def caixas(t, k):
    """Pilha de caixas de papelão com fita e etiqueta (duas embaixo, uma em cima girada)."""
    W, H, D = t.W, t.H, t.D
    accent = THEME[t.sid][0]
    a = (W / 2 - 0.1, H * 0.5, D - 0.2)
    for i, x in enumerate((-W / 4 + 0.05, W / 4 - 0.05)):
        t.box("Box", CARDBOARD if i == 0 else lp.rgb(190, 142, 90), (a[0] - 0.1, a[1], a[2]), pos=(x, a[1] / 2, 0), r=0.06)
        t.box("Tape", TAPE, (0.5, 0.04, a[2] + 0.02), pos=(x, a[1] + 0.02, 0))
        t.box("Label", accent if i == 0 else WHITE, (1.0, 0.7, 0.04), pos=(x, a[1] * 0.55, -a[2] / 2 - 0.02))
    h2 = H - a[1]
    t.box("Box", lp.rgb(214, 170, 112), (W * 0.55, h2, D * 0.6), pos=(-0.3, a[1] + h2 / 2, 0.2), rot=(0, 14, 0), r=0.06)
    t.box("Tape", TAPE, (W * 0.55 + 0.02, 0.04, 0.5), pos=(-0.3, H - 0.02, 0.2), rot=(0, 14, 0))


ESTANTE_STOCK = dict(
    Pastelaria=((lp.rgb(255, 200, 80), 0.9), (RED, 1.1), (WHITE, 1.3), (ORANGE, 0.8), (lp.rgb(150, 90, 50), 1.0)),
    Quiosque=((PINK, 0.8), (CYAN, 1.0), (YELLOW, 0.9), (WHITE, 1.2), (ORANGE, 0.7)),
    Posto=((lp.rgb(70, 160, 84), 1.2), (YELLOW, 1.4), (RED, 1.0), (BLUE, 1.2), (INK, 0.9)),
    Eletronicos=((WHITE, 1.4), (INK, 1.1), (PURPLE, 1.2), (CYAN, 0.9), (PINK, 1.0)),
    Joalheria=((VELVET, 0.7), (DGREEN, 0.6), (INK, 0.8), (GOLD, 0.6), (VELVET_RED, 0.7)),
)


def estante(t, k):
    """Estante de estoque encostada na parede: as laterais, 4 prateleiras e o estoque do tema da loja (potes e latas,
    toalhas e protetor, galões e caixas, caixas de aparelho, estojos de joia)."""
    W, H, D = t.W, t.H, t.D
    wood = WOOD if t.sid in ("Pastelaria", "Quiosque") else (GREY if t.sid != "Joalheria" else lp.rgb(90, 50, 40))
    mat = "Metal" if wood == GREY else ""
    for x in (-W / 2 + 0.15, W / 2 - 0.15):
        t.box("Side", wood, (0.3, H, D), pos=(x, H / 2, 0), material=mat)
    t.box("Back", lp.rgb(int(wood[0] * 0.7), int(wood[1] * 0.7), int(wood[2] * 0.7)), (W - 0.3, H - 0.2, 0.1),
          pos=(0, H / 2, D / 2 - 0.05))
    shelves = (0.25, 2.45, 4.65, 6.85)
    stock = ESTANTE_STOCK[t.sid]
    for row, y in enumerate(shelves):
        t.box("Shelf", wood, (W - 0.3, 0.18, D - 0.1), pos=(0, y, 0), material=mat)
        x = -W / 2 + 0.55
        i = 0
        while True:
            color, w = stock[(i + row * 2 + k) % len(stock)]
            if x + w > W / 2 - 0.45:
                break
            h = 1.1 + 0.35 * ((i + row) % 3)
            if t.sid in ("Pastelaria", "Posto") and i % 3 == 1:
                t.cyl("Can", color, h, w / 2, pos=(x + w / 2, y + 0.09 + h / 2, -0.1), seg=6)
            else:
                t.box("Stock", color, (w, h, D - 0.7), pos=(x + w / 2, y + 0.09 + h / 2, -0.05))
            x += w + 0.18
            i += 1
    t.box("Top", wood, (W, 0.25, D), pos=(0, H - 0.125, 0), material=mat)


def cartaz_preco(t, k):
    """Cartaz de preço pendurado do teto atrás do balcão: dois fios, o quadro verde de giz com a faixa vermelha, os
    desenhos (pastel, coxinha, copo) e os preços amarelos, e o filete de neon embaixo."""
    W, H, D = t.W, t.H, t.D
    bh = 3.6
    for x in (-W / 2 + 0.8, W / 2 - 0.8):
        t.cyl("Cord", INK, H - bh, 0.04, pos=(x, bh + (H - bh) / 2, 0), seg=4)
    t.box("Board", CHALK, (W, bh, D - 0.2), pos=(0, bh / 2, 0.05), r=0.08)
    z = 0.05 - (D - 0.2) / 2 - 0.02
    t.box("Header", RED, (W - 0.6, 0.7, 0.05), pos=(0, bh - 0.55, z))
    text_bars(t, WHITE, -W / 2 + 1.2, W / 2 - 1.2, bh - 0.55, z - 0.03, n=1, h=0.18)
    for i in range(3):
        x = -W / 2 + 1.3 + i * (W - 2.6) / 2
        if (i + k) % 3 == 0:
            t.prism("Pastel", GOLDEN, [(x + a, 1.6 - b) for a, b in half_moon(0.65, n=4)], 0.05, pos=(0, 0, z), plane="XY")
        elif (i + k) % 3 == 1:
            t.prism("Coxinha", ORANGE, [(x - 0.5, 1.15), (x + 0.5, 1.15), (x, 2.2)], 0.05, pos=(0, 0, z), plane="XY")
        else:
            t.prism("Cup", WHITE, [(x - 0.45, 2.1), (x + 0.45, 2.1), (x + 0.3, 1.1), (x - 0.3, 1.1)], 0.05, pos=(0, 0, z),
                    plane="XY")
        t.box("Price", YELLOW, (1.6, 0.42, 0.05), pos=(x, 0.6, z))
    t.box("Neon", YELLOW, (W - 0.4, 0.1, 0.1), pos=(0, 0.06, z + 0.02), **NEON)


def chapa(t, k):
    """A chapa da Pastelaria: armário de inox, a chapa preta com hambúrgueres, pastéis e ovos fritando, a coifa
    vermelha atrás com a luz quente, a espátula e os botões."""
    W, H, D = t.W, t.H, t.D
    t.box("Body", STEEL, (W, 3.7, D - 0.6), pos=(0, 1.85, -0.3), r=0.3, **METAL)
    t.box("Kick", DARK, (W - 0.6, 0.35, 0.1), pos=(0, 0.25, -D / 2 + 0.25))
    for i in range(2):
        t.box("Door", lp.rgb(210, 214, 222), ((W - 1.2) / 2 - 0.2, 2.2, 0.08), pos=((i - 0.5) * (W - 1.2) / 2, 1.7,
                                                                               -D / 2 + 0.6 - 0.05), **METAL)
        t.box("Handle", DARK, (1.4, 0.16, 0.14), pos=((i - 0.5) * (W - 1.2) / 2, 2.55, -D / 2 + 0.6 - 0.16))
    t.box("Plate", INK, (W - 0.8, 0.25, D - 1.6), pos=(0, 3.82, -0.5), **METAL)
    t.box("Heat", ORANGE, (W - 0.6, 0.1, 0.1), pos=(0, 3.62, -D / 2 + 0.6 - 0.06), **NEON)
    for i in range(3):
        x = -W / 2 + 1.8 + i * 1.7
        t.cyl("Bun", lp.rgb(120, 62, 40), 0.3, 0.6, pos=(x, 4.1, -0.9 + 0.8 * (i % 2)), seg=8)
    for i in range(2):
        pastel(t, (1.0 + 1.7 * i, 4.05, -0.6), r=0.62, rot=10 * i)
    t.cyl("Egg", WHITE, 0.08, 0.55, pos=(W / 2 - 1.3, 3.99, -1.2), seg=8)
    t.sphere("Yolk", YELLOW, 0.22, pos=(W / 2 - 1.3, 4.05, -1.2), scale=(1, 0.5, 1), seg=6, rings=4)
    t.box("Splash", STEEL, (W, H - 3.95, 0.5), pos=(0, 3.95 + (H - 3.95) / 2, D / 2 - 0.25), r=0.15, **METAL)
    t.box("Hood", RED, (W - 0.4, 0.5, 0.12), pos=(0, H - 0.4, D / 2 - 0.56))
    t.box("Lamp", WARM, (W - 1.0, 0.12, 0.6), pos=(0, H - 0.75, D / 2 - 0.9), **NEON)
    t.box("Spatula", GREY, (0.9, 0.06, 0.7), pos=(-W / 2 + 1.0, 4.0, -D / 2 + 1.1), **METAL)
    t.box("Spatula", INK, (0.16, 0.16, 0.7), pos=(-W / 2 + 1.0, 4.05, -D / 2 + 0.45))
    for i in range(4):
        t.cyl("Knob", (RED, INK)[i % 2], 0.25, 0.26, pos=(-W / 2 + 1.5 + i * (W - 3) / 3, 3.25, -D / 2 + 0.6 - 0.12), axis="Z",
              seg=6)


def guarda_sol(t, k):
    """Guarda-sol de praia num balde de areia: o mastro, a lona listrada em gomos e a ponta."""
    W, H = t.W, t.H
    t.lathe("Bucket", BLUE, [(0.0, 0.0), (0.55, 0.0), (0.7, 0.9), (0.0, 0.9)], seg=8)
    t.cyl("Sand", STRAW, 0.08, 0.66, pos=(0, 0.88, 0), seg=8)
    t.cyl("Pole", WHITE, H - 1.6, 0.1, pos=(0, 0.9 + (H - 1.6) / 2, 0), seg=6)
    r, top = W / 2 - 0.05, H - 0.35
    for i in range(8):
        a0, a1 = math.radians(45 * i), math.radians(45 * (i + 1))
        pts = [(0.0, 0.0), (r * math.sin(a0), r * math.cos(a0)), (r * math.sin(a1), r * math.cos(a1))]
        t.prism("Canopy", PINK if i % 2 else WHITE, pts, 0.08, pos=(0, top - 0.9, 0), plane="XZ")
    t.lathe("Cone", PINK, [(0.0, 0.0), (r * 0.98, 0.0), (0.0, 0.85)], pos=(0, top - 0.85, 0), seg=8)
    t.sphere("Tip", WHITE, 0.16, pos=(0, top + 0.1, 0), seg=6, rings=4)


def prateleira_oculos(t, k):
    """Expositor giratório de óculos de sol: pé redondo, coluna, três andares de óculos coloridos e a placa em cima."""
    W, H = t.W, t.H
    t.cyl("Base", INK, 0.3, W / 2 - 0.1, pos=(0, 0.15, 0), seg=10)
    t.cyl("Pole", GREY, H - 1.2, 0.12, pos=(0, 0.3 + (H - 1.2) / 2, 0), seg=6, **METAL)
    lens = (PINK, CYAN, YELLOW, ORANGE, PURPLE, GREEN)
    for tier, y in enumerate((2.0, 3.6, 5.2)):
        t.cyl("Ring", WHITE, 0.12, 1.05, pos=(0, y - 0.35, 0), seg=8)
        for i in range(4):
            a = math.radians(90 * i + 45 * (tier % 2))
            x, z = 1.15 * math.sin(a), 1.15 * math.cos(a)
            t.box("Frame", INK, (0.9, 0.12, 0.1), pos=(x, y, z), rot=(0, math.degrees(a), 0))
            t.box("Lens", lens[(i + tier) % 6], (0.8, 0.32, 0.06), pos=(x * 1.04, y - 0.18, z * 1.04),
                  rot=(0, math.degrees(a), 0))
    t.box("Sign", ORANGE, (1.8, 0.7, 0.12), pos=(0, H - 0.45, 0), r=0.05)
    t.sphere("Sun", YELLOW, 0.22, pos=(0, H - 0.45, -0.09), scale=(1, 1, 0.3), seg=6, rings=4)


def rede_pesca(t, k):
    """Rede de pesca pendurada na divisória: as cordas em grade, as boias, a estrela-do-mar, o peixe e a concha."""
    W, H, D = t.W, t.H, t.D
    z = D / 2 - 0.15
    for i in range(7):
        x = -W / 2 + 0.4 + i * (W - 0.8) / 6
        t.sweep("Rope", STRAW, [(x, 0.2, z), (x + 0.3, H / 2, z - 0.05), (x, H - 0.3, z)], 0.05, seg=3)
    for j in range(4):
        y = 0.6 + j * (H - 1.2) / 3
        t.sweep("Rope", STRAW, [(-W / 2 + 0.3, y, z), (0.0, y - 0.35, z - 0.05), (W / 2 - 0.3, y, z)], 0.05, seg=3)
    for i in range(4):
        t.sphere("Float", (ORANGE, WHITE, RED, YELLOW)[i], 0.32, pos=(-W / 2 + 1.2 + i * (W - 2.4) / 3, H - 0.4, z - 0.05),
                 scale=(1, 1, 0.5), seg=6, rings=4)
    t.slab("Star", ORANGE, star_outline(0, 0, 0.9, 0.38), 0.12, pos=(-2.2, 2.2, z - 0.15), plane="XY", bevel=0.04)
    fish = [(-1.0, 0.0), (-0.3, 0.55), (0.6, 0.4), (1.0, 0.0), (0.6, -0.4), (-0.3, -0.55)]
    t.prism("Fish", CYAN, [(2.0 + a, 3.4 + b) for a, b in fish], 0.1, pos=(0, 0, z - 0.15), plane="XY")
    t.prism("Tail", BLUE, [(3.0, 3.4), (3.7, 3.95), (3.7, 2.85)], 0.1, pos=(0, 0, z - 0.15), plane="XY")
    shell = [(0.0, 0.0)] + [(0.65 * math.cos(math.radians(a)), 0.65 * math.sin(math.radians(a))) for a in range(20, 161, 35)]
    t.prism("Shell", PINK, [(0.6 + a, 1.2 + b) for a, b in shell], 0.12, pos=(0, 0, z - 0.15), plane="XY")


def carrinho(t, k):
    """Carrinho de compras de arame: o cesto (fundo, lados de grade), o puxador com a pega vermelha, as quatro rodinhas
    e umas compras dentro (refri, salgadinho, caixa)."""
    W, H, D = t.W, t.H, t.D
    wire = SILVER
    y0, y1 = 1.6, H - 0.6
    zf, zb = -D / 2 + 0.6, D / 2 - 0.4
    t.box("Floor", wire, (W - 0.4, 0.1, zb - zf), pos=(0, y0, (zf + zb) / 2), **METAL)
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        for y in (y0 + (y1 - y0) / 2, y1):
            t.box("Wire", wire, (0.08, 0.08, zb - zf), pos=(x, y, (zf + zb) / 2), **METAL)
        for j in range(4):
            z = zf + (zb - zf) * j / 3
            t.box("Wire", wire, (0.08, y1 - y0, 0.08), pos=(x, (y0 + y1) / 2, z), **METAL)
    for z in (zf, zb):
        for y in (y0 + (y1 - y0) / 2, y1):
            t.box("Wire", wire, (W - 0.4, 0.08, 0.08), pos=(0, y, z), **METAL)
    for x in (-W / 2 + 0.4, W / 2 - 0.4):
        t.box("Frame", GREY, (0.14, y0 - 0.25, 0.14), pos=(x, (y0 + 0.25) / 2, zb), **METAL)
        t.box("Frame", GREY, (0.14, 0.14, zb - zf), pos=(x, 0.45, (zf + zb) / 2), **METAL)
        for z in (zf + 0.2, zb - 0.1):
            t.cyl("Wheel", INK, 0.2, 0.25, pos=(x, 0.25, z), axis="X", seg=4)
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        t.box("Bar", wire, (0.08, 0.4, 0.3), pos=(x, y1 + 0.15, zb + 0.1), rot=(-40, 0, 0), **METAL)
    t.cyl("Grip", RED, W - 0.3, 0.12, pos=(0, y1 + 0.3, zb + 0.2), axis="X", seg=6)
    bottle(t, (RED, ORANGE)[k % 2], (-0.6, y0 + 0.05, 0.1), h=1.7, r=0.3)
    t.box("Bag", YELLOW, (1.1, 1.3, 0.45), pos=(0.6, y0 + 0.7, -0.4), rot=(0, 0, 8))
    t.box("Box", BLUE, (0.9, 0.7, 0.8), pos=(0.4, y0 + 0.4, 0.8))


def maquina_cafe(t, k):
    """Cantinho do café do Posto: o armário, a máquina de café (painel aceso e bico), a jarra, a pilha de copos e o
    letreiro de xícara."""
    W, H, D = t.W, t.H, t.D
    t.box("Cabinet", lp.rgb(150, 90, 60), (W, 3.6, D), pos=(0, 1.8, 0), r=0.2)
    t.box("Top", INK, (W, 0.2, D), pos=(0, 3.7, 0), r=0.05)
    for i in range(2):
        t.box("Door", lp.rgb(170, 108, 74), (W / 2 - 0.4, 2.6, 0.06), pos=((i - 0.5) * W / 2, 1.7, -D / 2 + 0.03))
    mx = -0.6
    t.box("Machine", lp.rgb(50, 52, 62), (2.4, 2.4, 2.0), pos=(mx, 3.8 + 1.2, 0.3), r=0.2, **METAL)
    t.box("Display", CYAN, (1.4, 0.45, 0.05), pos=(mx, 3.8 + 1.85, 0.3 - 1.02), **NEON)
    t.box("Spout", STEEL, (0.4, 0.4, 0.5), pos=(mx, 3.8 + 1.05, 0.3 - 1.1), **METAL)
    t.cyl("Cup", WHITE, 0.5, 0.25, pos=(mx, 3.8 + 0.25, -0.95), seg=6)
    t.lathe("Pot", GLASS, [(0.0, 0.0), (0.45, 0.0), (0.5, 0.7), (0.3, 0.95), (0.0, 0.95)], pos=(1.4, 3.8, -0.4), seg=8,
            material="Glass")
    t.cyl("Coffee", lp.rgb(90, 50, 30), 0.45, 0.42, pos=(1.4, 3.8 + 0.25, -0.4), seg=8)
    for i in range(4):
        t.cyl("Cups", WHITE if i % 2 else ORANGE, 0.3, 0.3 - 0.01 * i, pos=(1.4, 3.8 + 1.1 + 0.3 * i, 0.6), seg=6)
    t.box("Sign", INK, (W - 0.6, 1.4, 0.12), pos=(0, H - 0.7, D / 2 - 0.1), r=0.05)
    cup = lp.rounded_outline([(-0.5, -0.45), (0.5, -0.45), (0.6, 0.45), (-0.6, 0.45)], 0.12, steps=1)
    t.loop("Neon", ORANGE, [(a - 0.7, H - 0.7 + b, D / 2 - 0.2) for a, b in cup], 0.07, seg=4, **NEON)
    t.box("Neon", YELLOW, (1.2, 0.18, 0.06), pos=(0.9, H - 0.7, D / 2 - 0.2), **NEON)


def prateleira_oleo(t, k):
    """Estante de óleo de motor e aditivos encostada na divisória: duas prateleiras de galões coloridos, as caixas de
    baixo e o letreiro verde com a faixa amarela."""
    W, H, D = t.W, t.H, t.D
    green, yellow = lp.rgb(70, 160, 84), YELLOW
    for x in (-W / 2 + 0.2, W / 2 - 0.2):
        t.box("Side", GREY, (0.4, H - 1.2, D), pos=(x, (H - 1.2) / 2, 0), **METAL)
    t.box("Back", lp.rgb(60, 66, 80), (W - 0.4, H - 1.2, 0.12), pos=(0, (H - 1.2) / 2, D / 2 - 0.06))
    t.box("Header", green, (W, 1.2, 0.6), pos=(0, H - 0.6, D / 2 - 0.3), r=0.1)
    t.box("Stripe", yellow, (W - 0.6, 0.25, 0.06), pos=(0, H - 0.6, D / 2 - 0.63))
    jugs = (YELLOW, RED, BLUE, green, ORANGE, INK)
    for row, y in enumerate((0.3, 2.5, 4.7)):
        t.box("Shelf", GREY, (W - 0.8, 0.14, D - 0.2), pos=(0, y, 0), **METAL)
        n = 6
        for i in range(n):
            x = -W / 2 + 1.2 + i * (W - 2.4) / (n - 1)
            c = jugs[(i + row * 2) % len(jugs)]
            if row == 0:
                t.box("Box", CARDBOARD, (1.7, 1.3, D - 0.6), pos=(x, y + 0.72, 0))
            else:
                t.box("Jug", c, (1.3, 1.6, 0.9), pos=(x, y + 0.87, -0.2))
                t.box("Cap", WHITE if c != WHITE else RED, (0.3, 0.25, 0.3), pos=(x + 0.3, y + 1.8, -0.2))
                t.box("Label", WHITE, (0.8, 0.55, 0.04), pos=(x, y + 0.85, -0.67))


def telao(t, k):
    """Telão pendurado no teto das vitrines: dois cabos, a moldura preta, a tela acesa com o jogo (a fase verde, o herói,
    a moeda) e a faixa de neon embaixo."""
    W, H, D = t.W, t.H, t.D
    sh = H - 1.6  # a altura da moldura
    for x in (-W / 2 + 1.0, W / 2 - 1.0):
        t.cyl("Cable", INK, H - sh, 0.05, pos=(x, sh + (H - sh) / 2, 0), seg=4)
    t.box("Frame", INK, (W, sh, D - 0.2), pos=(0, sh / 2, 0), r=0.15)
    z = -(D - 0.2) / 2 - 0.02
    screen_c = (lp.rgb(40, 60, 170), lp.rgb(120, 40, 160))[k % 2]
    t.box("Screen", screen_c, (W - 0.7, sh - 0.7, 0.05), pos=(0, sh / 2, z), **NEON)
    zf = z - 0.04
    if k % 2 == 0:
        t.box("Ground", GREEN, (W - 1.2, 0.7, 0.04), pos=(0, 1.0, zf), **NEON)
        t.box("Hero", RED, (0.6, 1.0, 0.04), pos=(-2.6, 1.85, zf), **NEON)
        for i in range(3):
            t.cyl("Coin", YELLOW, 0.05, 0.3, pos=(-0.5 + 1.2 * i, 2.8, zf), axis="Z", seg=8, **NEON)
        t.prism("Hill", LEAF, [(1.6, 1.35), (4.4, 1.35), (3.0, 2.9)], 0.04, pos=(0, 0, zf), plane="XY", **NEON)
    else:
        t.prism("Play", WHITE, [(0.9, 0.0), (-0.7, -1.0), (-0.7, 1.0)], 0.04, pos=(0, sh / 2, zf), plane="XY", **NEON)
        for i in range(5):
            t.box("Bar", (CYAN, PINK, YELLOW)[i % 3], (0.5, 0.4 + 0.35 * i, 0.04), pos=(2.4 + 0.65 * (i - 2) * 0.9 + 0.6,
                                                                                    0.7 + (0.4 + 0.35 * i) / 2, zf), **NEON)
    t.box("Neon", (CYAN, PINK)[k % 2], (W - 0.3, 0.14, 0.14), pos=(0, 0.1, z), **NEON)


def mesa_notebooks(t, k):
    """Mesa de notebooks: tampo branco com filete de neon, pés escuros, três notebooks abertos com a tela acesa e as
    etiquetas de preço."""
    W, D = t.W, t.D
    th = 3.2
    for sx in (-1, 1):
        t.box("Leg", INK, (0.5, th - 0.3, D - 0.8), pos=(sx * (W / 2 - 0.6), (th - 0.3) / 2, 0))
    t.box("Top", WHITE, (W, 0.3, D), pos=(0, th - 0.15, 0), r=0.12)
    t.box("Neon", (CYAN, PINK)[k % 2], (W - 0.2, 0.1, 0.1), pos=(0, th - 0.25, -D / 2 + 0.06), **NEON)
    colors = (CYAN, PINK, PURPLE, YELLOW)
    for i in range(3):
        x = -W / 2 + 1.7 + i * (W - 3.4) / 2
        t.box("Base", lp.rgb(70, 72, 88), (2.4, 0.12, 1.6), pos=(x, th + 0.06, -0.3), **METAL)
        t.box("Keys", INK, (2.0, 0.02, 0.9), pos=(x, th + 0.13, -0.4))
        t.box("Lid", lp.rgb(70, 72, 88), (2.4, 1.5, 0.1), pos=(x, th + 0.12 + 0.72, 0.55), rot=(-12, 0, 0), **METAL)
        t.box("Screen", colors[(i + k) % 4], (2.1, 1.2, 0.03), pos=(x, th + 0.12 + 0.72, 0.48), rot=(-12, 0, 0), **NEON)
        t.box("Tag", YELLOW, (0.8, 0.4, 0.05), pos=(x + 0.9, th + 0.02, -D / 2 + 0.2), rot=(-20, 0, 0))


def prateleira_fones(t, k):
    """Parede de fones de ouvido: o painel furado escuro, os ganchos, seis fones coloridos e o filete de neon em cima."""
    W, H, D = t.W, t.H, t.D
    z = D / 2 - 0.15
    t.box("Board", lp.rgb(36, 36, 50), (W, H, 0.3), pos=(0, H / 2, z), r=0.08)
    t.box("Neon", CYAN, (W - 0.4, 0.14, 0.08), pos=(0, H - 0.3, z - 0.2), **NEON)
    colors = (PINK, CYAN, WHITE, PURPLE, YELLOW, RED)
    for i in range(6):
        x = -W / 2 + 1.0 + (i % 3) * (W - 2.0) / 2
        y = H - 1.6 - 2.3 * (i // 3)
        c = colors[(i + k) % 6]
        t.box("Hook", GREY, (0.12, 0.12, 0.5), pos=(x, y + 0.65, z - 0.4), **METAL)
        t.torus("Band", c if c != WHITE else INK, 0.6, 0.09, pos=(x, y + 0.05, z - 0.55), rot=(90, 0, 0), seg=8, tseg=3)
        for sx in (-1, 1):
            t.cyl("Cup", c, 0.3, 0.32, pos=(x + sx * 0.62, y - 0.45, z - 0.55), axis="X", seg=8)


def rack_servidor(t, k):
    """Rack de servidor dos fundos: armário preto, as gavetas com as luzinhas acesas, as grades e o feixe de cabos."""
    W, H, D = t.W, t.H, t.D
    t.box("Cabinet", lp.rgb(28, 30, 40), (W, H, D - 0.5), pos=(0, H / 2, 0.25), r=0.2, **METAL)
    z = -D / 2 + 0.5 - 0.03
    for j in range(7):
        y = 1.0 + j * (H - 2.0) / 6
        t.box("Unit", lp.rgb(48, 52, 66), (W - 0.8, 1.1, 0.08), pos=(0, y, z), **METAL)
        for i in range(4):
            t.box("Led", (CYAN, lp.rgb(90, 255, 140), PINK, YELLOW)[(i + j) % 4], (0.22, 0.12, 0.05),
                  pos=(-W / 2 + 0.8 + 0.45 * i, y + 0.2, z - 0.05), **NEON)
        t.box("Vent", INK, (1.8, 0.5, 0.04), pos=(W / 2 - 1.5, y, z - 0.05))
    t.box("Neon", PURPLE, (W - 0.2, 0.14, 0.1), pos=(0, H - 0.3, z), **NEON)
    t.sweep("Cable", (CYAN, YELLOW)[k % 2], [(W / 2 - 0.4, H - 0.6, z - 0.1), (W / 2 - 0.2, H - 2.0, z - 0.3),
                                              (W / 2 - 0.3, 0.3, z - 0.3)], 0.1, seg=4)


def espelho(t, k):
    """Espelho de pé da Joalheria: o oval prateado (com os reflexos de luz), a moldura de ouro e o pé de duas pernas."""
    W, H, D = t.W, t.H, t.D
    cy, rx, ry = H - 3.7, W / 2 - 0.35, 3.0
    oval = [(rx * math.cos(2 * math.pi * i / 16), cy + ry * math.sin(2 * math.pi * i / 16)) for i in range(16)]
    t.slab("Mirror", lp.rgb(214, 232, 246), oval, 0.12, pos=(0, 0, 0.0), plane="XY", bevel=0.03, material="Metal")
    t.loop("Frame", GOLD, [(x, y, 0.0) for x, y in oval], 0.18, seg=4, **METAL)
    for dx, dy, h in ((-0.6, 0.9, 1.4), (0.2, 0.6, 2.0)):
        t.box("Glint", WHITE, (0.14, h, 0.03), pos=(dx, cy + dy - 0.6, -0.09), rot=(0, 0, -25), **NEON)
    for sz in (-1, 1):
        t.box("Leg", GOLD, (0.2, cy - ry + 0.4, 0.2), pos=(0, (cy - ry + 0.4) / 2, sz * 0.15), rot=(sz * 14, 0, 0), **METAL)
    t.box("Foot", GOLD, (0.4, 0.2, D - 0.2), pos=(0, 0.1, 0), r=0.06, **METAL)
    t.box("Foot", GOLD, (W - 0.6, 0.2, 0.4), pos=(0, 0.1, 0), r=0.06, **METAL)
    t.sphere("Crown", GOLD, 0.3, pos=(0, cy + ry + 0.35, 0), seg=6, rings=4, **METAL)


def poltrona(t, k):
    """Poltrona de veludo: o assento, o encosto redondo com botões, os braços e os pés de ouro."""
    W, H, D = t.W, t.H, t.D
    for sx in (-1, 1):
        for sz in (-1, 1):
            t.cyl("Foot", GOLD, 0.6, 0.16, radius2=0.1, pos=(sx * (W / 2 - 0.55), 0.3, sz * (D / 2 - 0.55)), seg=6, **METAL)
    t.box("Seat", VELVET_RED, (W - 0.4, 1.2, D - 0.6), pos=(0, 1.2, -0.2), r=0.45, material="Fabric")
    t.box("Cushion", lp.rgb(196, 44, 72), (W - 1.4, 0.45, D - 1.4), pos=(0, 1.95, -0.4), r=0.2, material="Fabric")
    back = lp.rounded_outline([(-W / 2 + 0.3, 0.0), (W / 2 - 0.3, 0.0), (W / 2 - 0.3, H - 1.6), (-W / 2 + 0.3, H - 1.6)],
                              [0.0, 0.0, 1.0, 1.0], steps=2)
    t.slab("Back", VELVET_RED, [(a, 1.6 + b) for a, b in back], 0.7, pos=(0, 0, D / 2 - 0.45), plane="XY", bevel=0.15,
           seg=1, material="Fabric")
    for x, y in ((-0.9, 3.3), (0.9, 3.3), (0.0, 4.0)):
        t.sphere("Button", GOLD, 0.12, pos=(x, y, D / 2 - 0.82), seg=6, rings=4, **METAL)
    for sx in (-1, 1):
        t.box("Arm", VELVET_RED, (0.6, 1.3, D - 0.6), pos=(sx * (W / 2 - 0.3), 2.0, -0.1), r=0.25, material="Fabric")


def almofada_joias(t, k):
    """Mesinha de mármore com três almofadas de veludo e as joias em cima (anel, colar e pedra acesa)."""
    W, D = t.W, t.D
    th = 2.9
    t.box("Base", MARBLE, (W - 1.0, th - 0.5, D - 1.0), pos=(0, (th - 0.5) / 2, 0), r=0.2, material="Marble")
    t.box("Gold", GOLD, (W - 0.9, 0.16, D - 0.9), pos=(0, 0.3, 0), **METAL)
    t.box("Top", MARBLE, (W, 0.5, D), pos=(0, th - 0.25, 0), r=0.15, material="Marble")
    t.box("Gold", GOLD, (W, 0.1, D - 0.02), pos=(0, th - 0.52, 0), **METAL)
    for i, x in enumerate((-W / 2 + 1.1, 0.0, W / 2 - 1.1)):
        c = (VELVET_RED, DGREEN, VIOLET)[(i + k) % 3]
        t.box("Cushion", c, (1.7, 0.55, 1.7), pos=(x, th + 0.27, 0), r=0.24, material="Fabric")
        y = th + 0.55
        if i == 0:
            ring(t, (x, y, -0.1), r=0.3, stone=STONES[(i + k) % 6])
        elif i == 1:
            t.torus("Necklace", GOLD, 0.6, 0.06, pos=(x, y + 0.05, 0.0), seg=10, tseg=3, **METAL)
            gem(t, STONES[(i + 2 + k) % 6], (x, y + 0.02, -0.6), r=0.3, seg=5)
        else:
            gem(t, STONES[(i + 3 + k) % 6], (x, y, 0.0), r=0.45)
    t.box("Sign", GOLD, (1.2, 0.5, 0.06), pos=(0, th - 0.25, -D / 2 + 0.03), **METAL)


def cortina(t, k):
    """Cortina de veludo na divisória: o varão de ouro, o bandô franzido, as duas cortinas com as dobras (tons de
    vermelho) presas pelas abraçadeiras douradas, e o painel de veludo verde no meio com o letreiro de diamante."""
    W, H, D = t.W, t.H, t.D
    z = D / 2 - 0.25
    t.cyl("Rod", GOLD, W, 0.12, pos=(0, H - 0.3, z), axis="X", seg=6, **METAL)
    for sx in (-1, 1):
        t.sphere("Finial", GOLD, 0.24, pos=(sx * (W / 2 - 0.26), H - 0.3, z), seg=6, rings=4, **METAL)
    t.box("Panel", DGREEN, (W * 0.4, H - 2.0, 0.1), pos=(0, (H - 2.0) / 2 + 0.2, D / 2 - 0.06), material="Fabric")
    gem_o = [(0.0, -1.3), (1.3, 0.3), (0.8, 1.0), (-0.8, 1.0), (-1.3, 0.3)]
    t.loop("Gem", CYAN, [(a, H / 2 + b, D / 2 - 0.15) for a, b in gem_o], 0.08, seg=4, **NEON)
    fold = W * 0.3 / 5
    for sx in (-1, 1):
        for i in range(5):
            x = sx * (W / 2 - fold * (i + 0.5))
            c = VELVET_RED if i % 2 == 0 else lp.rgb(130, 24, 46)
            t.box("Drape", c, (fold, H - 1.2, 0.5 if i % 2 == 0 else 0.35), pos=(x, (H - 1.2) / 2, z - 0.05 * (i % 2)),
                  material="Fabric")
        t.box("Tie", GOLD, (W * 0.3, 0.35, 0.55), pos=(sx * (W / 2 - W * 0.15), H * 0.45, z - 0.02), **METAL)
    t.box("Valance", VELVET_RED, (W, 1.0, 0.6), pos=(0, H - 0.9, z - 0.05), material="Fabric")
    for i in range(10):
        x = -W / 2 + W * (i + 0.5) / 10
        t.prism("Scallop", lp.rgb(130, 24, 46), [(x - W / 20, H - 1.4), (x + W / 20, H - 1.4), (x, H - 1.9)], 0.56,
                pos=(0, 0, z - 0.05), plane="XY")
    t.box("Fringe", GOLD, (W, 0.12, 0.56), pos=(0, H - 1.42, z - 0.05), **METAL)


def holofote(t, k):
    """O holofote pendurado no teto em cima do Lendário: a haste, a lata dourada, a lâmpada acesa e o facho de luz (um
    cone de vidro, que a âncora deixa transparente) descendo até o pedestal."""
    W, H = t.W, t.H
    t.cyl("Rod", INK, 0.8, 0.08, pos=(0, H - 0.4, 0), seg=4)
    t.lathe("Can", GOLD, [(0.0, 0.0), (0.8, 0.0), (0.62, 1.0), (0.0, 1.0)], pos=(0, H - 1.8, 0), seg=10, **METAL)
    t.cyl("Bulb", WARM, 0.1, 0.66, pos=(0, H - 1.85, 0), seg=10, **NEON)
    t.lathe("Beam", lp.rgb(255, 236, 170), [(0.0, 0.0), (W / 2 - 0.15, 0.0), (0.66, H - 1.9), (0.0, H - 1.9)], seg=10,
            material="Glass")


def botijao(t, k):
    """Botijão de gás da cozinha: o corpo arredondado, a alça de cima e a válvula."""
    W, H = t.W, t.H
    r = W / 2 - 0.05
    t.lathe("Tank", (RED, lp.rgb(60, 110, 200))[k % 2], [(0.0, 0.0), (r - 0.1, 0.0), (r, 0.3), (r, H - 1.4), (r - 0.4, H - 0.9),
                                                         (0.0, H - 0.85)], seg=10, material="Metal")
    t.cyl("Ring", GREY, 0.2, r + 0.02, pos=(0, 0.3, 0), seg=10, **METAL)
    t.torus("Handle", GREY, 0.55, 0.08, pos=(0, H - 0.6, 0), seg=8, tseg=3, **METAL)
    t.cyl("Valve", STEEL, 0.4, 0.18, pos=(0, H - 0.75, 0), seg=6, **METAL)


# ---------------------------------------------------------------------------
# montagem
# ---------------------------------------------------------------------------

DRAW = dict(
    Balcao=balcao, VitrinePasteis=vitrine_pasteis, VitrineSalgados=vitrine_salgados, Fritadeira=fritadeira,
    Bancada=bancada, Cardapio=cardapio, GeladeiraRefri=geladeira_refri, SacosFarinha=sacos_farinha, Mesa=mesa,
    Banquinho=banquinho, Luminaria=luminaria,
    BalcaoPalha=balcao_palha, VitrineCocos=vitrine_cocos, VitrinePranchas=vitrine_pranchas,
    CadeiraSalvaVidas=cadeira_salva_vidas, Cocos=cocos, Prancha=prancha, Boia=boia, Isopor=isopor,
    PrateleiraChinelos=prateleira_chinelos, Espreguicadeira=espreguicadeira,
    BalcaoCaixa=balcao_caixa, VitrineBebidas=vitrine_bebidas, VitrineSalgadinhos=vitrine_salgadinhos, Geladeira=geladeira,
    PrateleiraSalgadinho=prateleira_salgadinho, FreezerSorvete=freezer_sorvete, PilhaPneus=pilha_pneus, Barril=barril,
    BalcaoVidro=balcao_vidro, VitrineTVs=vitrine_tvs, VitrineGames=vitrine_games, PrateleiraTV=prateleira_tv,
    ExpositorCelulares=expositor_celulares, ExpositorVideogame=expositor_videogame, CadeiraGamer=cadeira_gamer,
    CaixaSom=caixa_som, NeonParede=neon_parede,
    BalcaoMarmore=balcao_marmore, VitrineColares=vitrine_colares, VitrineAneis=vitrine_aneis, Coluna=coluna,
    TapeteVermelho=tapete_vermelho, VitrineJoias=vitrine_joias, CofreGrande=cofre_grande, Lustre=lustre, Pufe=pufe,
)
# os da Task 9 foram desenhados na loja da Task 6: na loja da Task 16c ficam S2 vezes maiores (a estante de TVs, 1,2 vez,
# para não passar de 12 de altura); os da Task 18 já são desenhados em studs
TASK9 = set(DRAW)
TASK9_SCALE = dict(PrateleiraTV=1.2)
DRAW.update(
    Planta=planta, Quadro=quadro, Relogio=relogio, Cartaz=cartaz, NeonPlaca=neon_placa, Caixas=caixas, Estante=estante,
    CartazPreco=cartaz_preco, Chapa=chapa, GuardaSol=guarda_sol, PrateleiraOculos=prateleira_oculos,
    RedePesca=rede_pesca, CarrinhoCompras=carrinho, MaquinaCafe=maquina_cafe, PrateleiraOleo=prateleira_oleo,
    Telao=telao, MesaNotebooks=mesa_notebooks, PrateleiraFones=prateleira_fones, RackServidor=rack_servidor,
    Espelho=espelho, Poltrona=poltrona, AlmofadaJoias=almofada_joias, Cortina=cortina, Holofote=holofote,
    Botijao=botijao,
    **{f"Pedestal{r}": pedestal for r in interiors.RARITIES},
)


def facing(it, s):
    """Para onde o item olha no frame da âncora: a calçada (−z), o fundo (+z) ou o meio da loja (±x)."""
    if it["face"] == "center":
        return "-x" if s * it["u"] > 0 else "+x"
    return {"front": "-z", "back": "+z"}[it["face"]]


def draw_scale(shop_id, name):
    """Quantas vezes o desenho do item sai maior na loja (k do Item)."""
    if name not in TASK9:
        return 1.0
    return TASK9_SCALE.get(name, shops.S2[shop_id])


def interior(shop_id):
    s = shops.SIDE[shop_id]
    m = lp.Model(f"Interior{shop_id}", limit=lp.INTERIOR_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.items = []
    seen = {}
    for it in interiors.LAYOUT[shop_id]:
        k = seen.get(it["name"], 0)
        seen[it["name"]] = k + 1
        t = Item(m, it, s, facing(it, s), k=draw_scale(shop_id, it["name"]), sid=shop_id)
        DRAW[it["name"]](t, k)
        drawn = t.lo[0] < INF
        m.items.append(dict(item=it, lo=t.lo if drawn else None, hi=t.hi if drawn else None, materials=t.materials,
                            neon_colors=t.neon_colors))
    m.pivot()
    return m


def build():
    return [interior(sid) for sid in shops.SIDE]


if __name__ == "__main__":
    lp.run(build)
