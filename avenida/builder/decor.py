"""
Props reaproveitáveis do mapa (Task 20): poste, banco, árvore, palmeira, cacto, arbusto, canteiro,
faixa de pedestre, placa e arco de zona, toldo listrado, caixa de correio (as manchas de grama agora são terreno).
Fase 3, Task 19b: o arbusto, as flores, o canteiro, a cerca viva e a pedra são âncoras dos modelos do Blender
(art/blender/Natureza.py; medidas em nature.py), sorteando o mesmo que os blocos de antes (o mapa é semeado).

Regras (GDD 13.1 e brief da Task 20):
- decoração não colide, não é tocada e fica fora das consultas (raycast), a não ser com solid=True
  (postes, prédios e troncos grossos);
- prop pequeno (maior lado menor que 3 studs) não faz sombra;
- só giro em Y: o teste de cintilação confere qualquer giro em Y (cilindros e bolas ficam de fora dele);
- cor com ±6% de variação (semente fixa), a não ser exact=True (neon, letreiros).
"""
import math

import enfeites
import nature
from common import ANCHORS, BALL, BOXES, CYL, MAP, RNG, SHOPS, TERRAIN, ZONE_COLORS, box, part, vary
from rbxlx import CF, Color, Content, Inst, Token, UDim2
from swap import anchor, hitbox

# O chão é terreno com a superfície em TERRAIN["Top"] (-0,05; medido no motor: -0,047). Os props que ficam em pé no
# chão começam 0,1 ABAIXO dela (FLOOR = -0,15: enterrados um pouco, nada flutua); o que é só uma camada fina por cima
# do chão (campinho, toalha, entrada de garagem, faixas pintadas) fica em OVERLAY = 0,05 (0,1 acima: sem cintilar).
FLOOR = TERRAIN["Top"] - 0.1  # pé dos props no chão de terreno
OVERLAY = TERRAIN["Top"] + 0.1  # fundo das camadas finas por cima do terreno
SIDEWALK = 0.30  # topo da calçada
FONT_BLACK, FACE_FRONT, FACE_BACK, SIZING_PPS = 20, 5, 2, 1

WARM = (255, 214, 150)  # luz quente dos postes
LEAF = [(70, 150, 60), (90, 170, 70), (55, 125, 55), (110, 180, 75)]
FLOWERS = [(255, 111, 181), (255, 200, 61), (255, 90, 80), (170, 120, 255), (255, 255, 255), (255, 150, 60)]


def _kw(solid, size, shadow, kw):
    if not solid:
        kw.setdefault("collide", False)
        kw.setdefault("CanTouch", False)
        kw.setdefault("CanQuery", False)
    if shadow is None:
        shadow = max(size) >= 3
    if not shadow:
        kw["CastShadow"] = False
    return kw


def D(parent, name, cx, cy, cz, sx, sy, sz, color, mat="SmoothPlastic", ry=0.0, solid=False, shadow=None, exact=False, **kw):
    """Bloco de decoração com centro (cx, cy, cz), tamanho (sx, sy, sz) e giro ry (graus) em Y."""
    c = color if exact else vary(color, RNG)
    p = box(name, cx, cy, cz, sx, sy, sz, c, mat, ry, **_kw(solid, (sx, sy, sz), shadow, kw))
    parent.add(p)
    return p


def Wg(parent, name, cx, cy, cz, sx, sy, sz, color, mat="SmoothPlastic", ry=0.0, **kw):
    """Cunha (WedgePart): fundo e costas (+Z local) inteiros, rampa descendo para a frente (-Z local)."""
    return D(parent, name, cx, cy, cz, sx, sy, sz, color, mat, ry, cls="WedgePart", **kw)


def C(parent, name, cx, cy, cz, h, d, color, mat="SmoothPlastic", axis="y", solid=False, shadow=None, exact=False, **kw):
    """Cilindro de altura (comprimento) h e diâmetro d, deitado no eixo `axis` (y = em pé)."""
    c = color if exact else vary(color, RNG)
    rz = math.radians(90) if axis == "y" else 0.0
    ry = math.radians(90) if axis == "z" else 0.0
    p = part(name, (h, d, d), CF.angles(cx, cy, cz, 0, ry, rz), c, mat, shape=CYL, **_kw(solid, (h, d, d), shadow, kw))
    parent.add(p)
    return p


def B(parent, name, cx, cy, cz, d, color, mat="SmoothPlastic", solid=False, shadow=None, exact=False, **kw):
    c = color if exact else vary(color, RNG)
    p = part(name, (d, d, d), CF(cx, cy, cz), c, mat, shape=BALL, **_kw(solid, (d, d, d), shadow, kw))
    parent.add(p)
    return p


def frame(cx, cz, ry):
    """Função (u, w) -> (x, z): u = direita local (X), w = frente local (Z) de algo girado ry graus em Y."""
    r = math.radians(ry)
    xa, za = (math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r))
    return lambda u, w: (cx + u * xa[0] + w * za[0], cz + u * xa[1] + w * za[1])


def light(part_, color=WARM, rng=24.0, brightness=1.2, night=False):
    """PointLight na peça. night=True: a luz de um poste (Task 22), que começa apagada (Enabled = false) e leva o atributo
    NightLight: a tela (NightLights) liga à noite e apaga de dia."""
    extra = dict(Enabled=False, attributes={"NightLight": True}) if night else {}
    part_.add(Inst("PointLight", "Light", Color=Color.rgb(*color), Range=float(rng), Brightness=float(brightness), Shadows=False, **extra))
    return part_


# ------------------------------------------------------------------ letreiros

def sign(parent, name, cx, cy, cz, sx, sy, sz, color, text, text_color, ry=0.0, key=None, back=False, mat="SmoothPlastic",
         solid=False, shadow=None):
    """Tábua com texto (SurfaceGui + TextLabel) na face da frente (-Z local) e, com back=True, também atrás.
    key vira o atributo TextKey do TextLabel (a tela troca o texto pelo idioma do jogador)."""
    board = D(parent, name, cx, cy, cz, sx, sy, sz, color, mat, ry, solid=solid, shadow=shadow, exact=True)
    for face in (FACE_FRONT, FACE_BACK) if back else (FACE_FRONT,):
        label = Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
                     Font=Token(FONT_BLACK), TextColor3=Color.rgb(*text_color), attributes={"TextKey": key} if key else {})
        board.add(Inst("SurfaceGui", "Gui" if face == FACE_FRONT else "GuiBack", Face=Token(face), SizingMode=Token(SIZING_PPS),
                       PixelsPerStud=24.0, LightInfluence=0.0, AutoLocalize=False, children=[label]))
    return board


# ------------------------------------------------------------------ postes

def street_lamp(parent, x, z, side, y0=SIDEWALK, glow=WARM, pole=(64, 66, 78), neon=None, lit=True, h=12.0):
    """Poste da calçada no lado `side` (+1/-1 em Z): base e coluna sólidas, braço e lanterna sobre a guia.
    neon = cor: na Cidade Neon a coluna é de neon e a luz tem a cor dela.
    Âncora do modelo PosteRua (desenhado com h = 12 e o braço para -Z, o de side = +1; side = -1 gira 180): Color_Iron,
    Color_Bulb e Color_Gold repintam o ferro e a luz das variantes neon e dourada. Só a Hitbox (a coluna) colide."""
    m = Inst("Model", "StreetLamp")
    D(m, "Base", x, y0 + 0.5, z, 1.6, 1.0, 1.6, pole, "Metal", shadow=False)
    colors = {}
    if neon:
        C(m, "Pole", x, y0 + 1 + h / 2, z, h, 0.7, neon, "Neon", exact=True, shadow=False)
        glow = neon
        colors = {"Iron": neon, "Bulb": neon, "Gold": (235, 235, 245)}
    else:
        C(m, "Pole", x, y0 + 1 + h / 2, z, h, 0.7, pole, "Metal")
        if tuple(pole) != (64, 66, 78):
            colors["Iron"] = pole
        if tuple(glow) != WARM:
            colors["Bulb"] = glow
    top = y0 + 1 + h
    D(m, "Arm", x, top - 0.2, z - side * 1.6, 0.4, 0.4, 3.6, pole, "Metal")
    D(m, "Head", x, top - 0.55, z - side * 3.2, 1.4, 0.6, 2.0, pole, "Metal")
    g = D(m, "Glow", x, top - 0.95, z - side * 3.2, 1.0, 0.2, 1.5, glow, "Neon", exact=True)
    if lit:
        light(g, glow, 30.0, 1.3, night=True)
    anchor(m, "PosteRua", x, y0, z, ry=0 if side > 0 else 180, scale=(1 + h) / 13, colors=colors)
    hitbox(m, x, y0 + (1 + h) / 2, z, 0.7, 1 + h, 0.7, round_=True)
    parent.add(m)
    return m


def garden_lamp(parent, x, z, y0=FLOOR, glow=WARM, pole=(60, 62, 72), h=7.0, lit=True):
    """Poste baixo de jardim (praça e caminhos das bases): coluna e lanterna quadrada. Âncora do modelo PosteJardim (desenhado
    com h = 7; a escala acompanha o h), Color_Iron e Color_Lantern para outras cores; só a Hitbox (a coluna) colide."""
    m = Inst("Model", "GardenLamp")
    D(m, "Base", x, y0 + 0.4, z, 1.2, 0.8, 1.2, pole, "Metal", shadow=False)
    C(m, "Pole", x, y0 + 0.8 + h / 2, z, h, 0.45, pole, "Metal")
    top = y0 + 0.8 + h
    D(m, "Lantern", x, top + 0.6, z, 1.1, 1.2, 1.1, glow, "Neon", exact=True)
    D(m, "Hat", x, top + 1.45, z, 1.6, 0.5, 1.6, pole, "Metal")
    if lit:
        light(m.children[-2], glow, 20.0, 1.0, night=True)
    colors = {}
    if tuple(pole) != (60, 62, 72):
        colors["Iron"] = pole
    if tuple(glow) != WARM:
        colors["Lantern"] = glow
    anchor(m, "PosteJardim", x, y0, z, scale=h / 7, colors=colors)
    hitbox(m, x, y0 + (0.8 + h) / 2, z, 0.5, 0.8 + h, 0.5, round_=True)
    parent.add(m)
    return m


# ------------------------------------------------------------------ móveis e plantas

def bench(parent, x, z, ry, y0=FLOOR, wood=(165, 112, 66), metal=(55, 58, 68)):
    """Banco virado para +Z local (giro ry): assento, encosto e dois pés. Âncora do modelo Banco; só a Hitbox (a caixa do
    assento) colide."""
    m = Inst("Model", "Bench")
    L = frame(x, z, ry)
    DL(m, "BenchSeat", L, 0, 0, y0 + 1.4, 5, 0.35, 1.6, wood, "WoodPlanks", ry)
    DL(m, "BenchBack", L, 0, -0.75, y0 + 2.3, 5, 1.4, 0.3, wood, "WoodPlanks", ry)
    for k in (-1, 1):
        DL(m, "BenchLeg", L, k * 2.05, -0.1, y0 + 0.62, 0.4, 1.15, 1.5, metal, "Metal", ry)
    anchor(m, "Banco", x, y0, z, ry=ry)
    hitbox(m, x, y0 + 0.8, z, 5, 1.6, 1.6, ry=ry)
    parent.add(m)
    return m


def DL(parent, name, L, u, w, cy, sx, sy, sz, color, mat="SmoothPlastic", ry=0.0, **kw):
    """D em coordenadas locais (u, w) de um frame()."""
    x, z = L(u, w)
    return D(parent, name, x, cy, z, sx, sy, sz, color, mat, ry, **kw)


def rod(parent, name, p0, p1, d, color, mat="SmoothPlastic", solid=False, shadow=None, exact=False, **kw):
    """Cilindro de diâmetro d de p0 a p1 (qualquer direção: cabos, galhos, pernas inclinadas).
    O teste de cintilação deixa cilindros de fora ("round"), então o giro livre não atrapalha a conferência."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    X = (dx / length, dy / length, dz / length)
    if abs(X[1]) < 0.999:
        n = math.hypot(X[0], X[2])
        Z = (-X[2] / n, 0.0, X[0] / n)
    else:
        Z = (0.0, 0.0, 1.0)
    Y = (Z[1] * X[2] - Z[2] * X[1], Z[2] * X[0] - Z[0] * X[2], Z[0] * X[1] - Z[1] * X[0])
    r = (X[0], Y[0], Z[0], X[1], Y[1], Z[1], X[2], Y[2], Z[2])
    c = color if exact else vary(color, RNG)
    cx, cy, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2
    p = part(name, (length, d, d), CF(cx, cy, cz, r), c, mat, shape=CYL, **_kw(solid, (length, d, d), shadow, kw))
    parent.add(p)
    return p


# ------------------------------------------------------------------ árvores: poucas, longe de onde se corre, só o tronco colide
TREE_MODELS = ("ArvoreRedonda", "Pinheiro", "Coqueiro", "Cacto")
TREE_MAX = 80  # dentro dos muros (Config.Terrain.Edge)
TREE_WALLS = (-260, 1700, 260)  # oeste, leste, lado
TREE_CLEAR = 6  # folga até a pista, a praça, os caminhos das bases, as lojas e os lagos
TREE_QUOTA = 8  # por zona da avenida (o fundo das bases tem 16): o corte espalha em vez de esvaziar uma ponta


def _rect_dist(x, z, cx, cz, hx, hz, c=1.0, s=0.0):
    dx, dz = x - cx, z - cz
    u, v = dx * c + dz * s, -dx * s + dz * c
    return math.hypot(max(abs(u) - hx, 0), max(abs(v) - hz, 0))


def _tree_region(x):
    return -1 if x < 45 else int((x - 45) // MAP["ZoneLength"])


def tree_spot_ok(x, z):
    """Se cabe mais uma árvore aqui: dentro dos muros, no máximo TREE_MAX e a cota da região, e a TREE_CLEAR de
    onde se corre. Fora dos muros (o horizonte) é sempre sim."""
    west, east, side = TREE_WALLS
    if not (west <= x <= east and abs(z) <= side):
        return True
    import lawn  # (as redondas trocadas por árvore alta ou florida, lawn.replace_tree, continuam contando na cota)
    placed = [p for n, p, _, _ in ANCHORS if n in TREE_MODELS and west <= p[0] <= east and abs(p[2]) <= side]
    placed += [(x, 0.0, z) for x, z in lawn.REPLACED if west <= x <= east and abs(z) <= side]
    if len(placed) >= TREE_MAX:
        return False
    region = _tree_region(x)
    if sum(1 for p in placed if _tree_region(p[0]) == region) >= (16 if region < 0 else TREE_QUOTA):
        return False
    if x >= MAP["AvenueStartX"] and _rect_dist(x, z, (45 + east) / 2, 0, (east - 45) / 2, 24) < TREE_CLEAR:
        return False
    if math.hypot(x, z) < MAP["PlazaRadius"] + TREE_CLEAR:
        return False
    r0, r1 = MAP["PlazaRadius"], MAP["PlotRadius"] - MAP["PlotDepth"] / 2
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)
        if _rect_dist(x, z, (r0 + r1) / 2 * c, (r0 + r1) / 2 * s, (r1 - r0) / 2, 5, c, s) < TREE_CLEAR:
            return False
    import shops
    for sid in SHOPS:
        cx, cz, w, d = shops.footprint(sid)
        if _rect_dist(x, z, cx, cz, w / 2, d / 2) < TREE_CLEAR:
            return False
    for px, pz, sx, sz in TERRAIN["Ponds"]:
        if _rect_dist(x, z, px, pz, sx / 2, sz / 2) < TREE_CLEAR:
            return False
    return True


def _tree_model(parent, name, label, x, z, y0, s, ry, trunk_d, hit):
    """Model da árvore em blocos (nada colide) com a âncora; `hit`: põe o cilindro do tronco (só dentro dos muros)."""
    m = Inst("Model", label)
    anchor(m, name, x, y0, z, ry=ry, scale=s)
    if hit:
        hitbox(m, x, y0 + 2.5 * s, z, trunk_d * s, 5 * s, trunk_d * s, round_=True)
    parent.add(m)
    return m


def tree(parent, x, z, y0=FLOOR, s=1.0, kind="round", leaf=None, trunk=(110, 76, 48)):
    """Árvore baixo-poli com a copa em vários volumes (cada árvore sorteia o arranjo): âncora do modelo ArvoreRedonda
    (round e block) ou Pinheiro (pine); só o cilindro do tronco colide. Devolve False (e nada é posto) se o lugar não presta
    (ver tree_spot_ok).
    kind: round (bolas de tamanhos diferentes e, nas grandes, um galho), block (cubos girados, como as artes) ou pine."""
    if not tree_spot_ok(x, z):
        return False
    import lawn  # parte E, Task 2: um terço das árvores redondas do gramado vira árvore alta ou florida
    variant = lawn.variant_for(x, z, kind, s)
    if variant:
        # a redonda é desenhada de mentira (some do mapa) para gastar os mesmos sorteios de antes; a nova sorteia à parte e o RNG volta
        # ao ponto em que a redonda o deixaria: o resto do mapa sai igual
        boxes, anchors = len(BOXES), len(ANCHORS)
        _round_tree(Inst("Model", "Skipped"), x, z, y0, s, kind, leaf, trunk)
        del BOXES[boxes:]
        del ANCHORS[anchors:]
        after = RNG.getstate()
        lawn.replace_tree(parent, variant, x, z, y0, s, RNG.uniform(0, 360), leaf)
        RNG.setstate(after)
        return True
    return _round_tree(parent, x, z, y0, s, kind, leaf, trunk)


def _round_tree(parent, x, z, y0, s, kind, leaf, trunk):
    """Os blocos da árvore redonda, do bloco ou do pinheiro (o corpo do tree, depois de conferir o lugar)."""
    parent = _tree_model(parent, "Pinheiro" if kind == "pine" else "ArvoreRedonda", "Tree", x, z, y0, s, RNG.uniform(0, 360), 1.3, True)
    leaf = leaf or RNG.choice(LEAF)
    dark = tuple(int(c * 0.82) for c in leaf)
    light_ = tuple(min(255, int(c * 1.12)) for c in leaf)
    solid = False  # quem colide é só a Hitbox
    if kind == "pine":
        C(parent, "Trunk", x, y0 + 1.6 * s, z, 3.2 * s, 1.2 * s, trunk, "Wood", solid=solid)
        tiers = 4 if s >= 1.15 else 3
        for i in range(tiers):
            w = (7.6 - i * (6.0 / tiers)) * s
            hgt = 2.5 * s
            D(parent, "Pine", x, y0 + (3.0 + i * 2.15 + 1.25) * s, z, w, hgt, w, dark if i % 2 else leaf, "LeafyGrass",
              ry=RNG.uniform(0, 90))
        return True
    h = 5.0 * s * RNG.uniform(0.9, 1.12)
    C(parent, "Trunk", x, y0 + h / 2, z, h, 1.3 * s, trunk, "Wood", solid=solid)
    if kind == "block":
        a = 7.0 * s
        D(parent, "Leaves", x, y0 + h + a * 0.4, z, a, a * 0.85, a, leaf, "LeafyGrass", ry=RNG.uniform(0, 90))
        b = a * 0.62
        D(parent, "Leaves", x + RNG.uniform(-1, 1) * s, y0 + h + a * 0.82 + b * 0.25, z + RNG.uniform(-1, 1) * s, b, b * 0.8, b,
          dark, "LeafyGrass", ry=RNG.uniform(0, 90))
        ang = RNG.uniform(0, 2 * math.pi)
        c = a * 0.5
        D(parent, "Leaves", x + a * 0.48 * math.cos(ang), y0 + h + a * 0.18, z + a * 0.48 * math.sin(ang), c, c * 0.85, c,
          light_, "LeafyGrass", ry=RNG.uniform(0, 90))
        return True
    # copa: uma bola grande e três menores em volta (baixa de um lado, alta do outro e uma de frente)
    big = 7.5 * s * RNG.uniform(0.92, 1.08)
    B(parent, "Leaves", x, y0 + h + 2.0 * s, z, big, leaf, "LeafyGrass")
    a = RNG.uniform(0, 2 * math.pi)
    B(parent, "Leaves", x + 2.1 * s * math.cos(a), y0 + h + 0.7 * s, z + 2.1 * s * math.sin(a), 5.2 * s, dark, "LeafyGrass")
    B(parent, "Leaves", x - 1.7 * s * math.cos(a + 0.6), y0 + h + 3.7 * s, z - 1.7 * s * math.sin(a + 0.6), 4.6 * s, light_, "LeafyGrass")
    b = a + math.pi * RNG.uniform(0.45, 0.65)
    B(parent, "Leaves", x + 2.6 * s * math.cos(b), y0 + h + 1.6 * s, z + 2.6 * s * math.sin(b), 4.2 * s, leaf, "LeafyGrass")
    if s >= 1.3:  # galho aparecendo embaixo da copa, na direção da bola de baixo
        rod(parent, "Branch", (x, y0 + h * 0.62, z), (x + 2.0 * s * math.cos(a), y0 + h + 0.1 * s, z + 2.0 * s * math.sin(a)), 0.55 * s, trunk, "Wood")
    return True


def palm(parent, x, z, y0=FLOOR, s=1.0, lean=None, far=False):
    """Coqueiro: tronco em 3 gomos inclinando para um lado e 5 folhas em cunha caindo para fora.
    far=True: versão do horizonte (sem Hitbox e sem sombra). Âncora do modelo Coqueiro. Devolve False se o lugar não presta."""
    if not far and not tree_spot_ok(x, z):
        return False
    lean = RNG.uniform(0, 360) if lean is None else lean
    parent = _tree_model(parent, "Coqueiro", "Palm", x, z, y0, s, lean, 1.3, not far)
    dx, dz = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    tones = [(150, 110, 70), (170, 128, 82)]
    y = y0
    for k in range(3):
        hseg = 3.4 * s
        w = (1.3 - k * 0.15) * s
        off = (k * 0.55) * s
        D(parent, "PalmTrunk", x + dx * off, y + hseg / 2, z + dz * off, w, hseg, w, tones[k % 2], "Wood", ry=lean, shadow=not far)
        y += hseg
    cx, cz = x + dx * 1.4 * s, z + dz * 1.4 * s
    base = RNG.uniform(0, 72)
    for k in range(5):
        ry = base + k * 72
        r = math.radians(ry)
        # -Z local (ponta da folha) apontando para fora: centro deslocado 3 studs (vezes s) na direção da ponta
        ox, oz = -math.sin(r) * 3.0 * s, -math.cos(r) * 3.0 * s
        Wg(parent, "Frond", cx + ox, y + 0.35 * s + k * 0.06, cz + oz, 2.1 * s, 1.5 * s, 5.6 * s, RNG.choice([(60, 165, 85), (80, 180, 90), (45, 140, 75)]),
           "LeafyGrass", ry=ry, shadow=not far)
    B(parent, "Coconut", cx, y - 0.2 * s, cz, 1.3 * s, (120, 85, 50), "Wood", shadow=False)
    return True


def cactus(parent, x, z, y0=FLOOR, s=1.0, color=(90, 150, 80), ry=None):
    """Cacto: âncora do modelo Cacto; só a coluna (diâmetro 1,6 do modelo) colide, os braços não. False se o lugar não presta."""
    if not tree_spot_ok(x, z):
        return False
    ry = RNG.uniform(0, 90) if ry is None else ry
    parent = _tree_model(parent, "Cacto", "Cactus", x, z, y0, s, ry, 1.6, True)
    L = frame(x, z, ry)
    h = 6.5 * s
    D(parent, "Cactus", x, y0 + h / 2, z, 1.5 * s, h, 1.5 * s, color, "LeafyGrass", ry)
    a1 = RNG.uniform(0.35, 0.55) * h
    DL(parent, "CactusArm", L, 1.55 * s, 0, y0 + a1, 1.6 * s, 0.9 * s, 0.9 * s, color, "LeafyGrass", ry)
    DL(parent, "CactusArm", L, 2.0 * s, 0, y0 + a1 + 1.2 * s, 0.9 * s, 2.5 * s, 0.85 * s, color, "LeafyGrass", ry)
    a2 = RNG.uniform(0.5, 0.7) * h
    DL(parent, "CactusArm", L, -1.4 * s, 0, y0 + a2, 1.3 * s, 0.85 * s, 0.8 * s, color, "LeafyGrass", ry)
    DL(parent, "CactusArm", L, -1.8 * s, 0, y0 + a2 + 0.95 * s, 0.85 * s, 1.9 * s, 0.75 * s, color, "LeafyGrass", ry)
    if RNG.random() < 0.6:
        D(parent, "CactusFlower", x, y0 + h + 0.25 * s, z, 0.7 * s, 0.5 * s, 0.7 * s, RNG.choice([(255, 111, 181), (255, 200, 61)]), ry=ry)
    return True


def skipped(helper):
    """O ajudante `helper` que sorteia o mesmo, sem pôr nada no mapa nem nos registros do gerador: o mapa é semeado, e o
    enfeite que sai (para caber no orçamento de triângulos, R-A14) não muda o lugar do resto."""
    def run(parent, *args, **kw):
        boxes, anchors = len(BOXES), len(ANCHORS)
        helper(Inst("Model", "Skipped"), *args, **kw)
        del BOXES[boxes:]
        del ANCHORS[anchors:]
    return run


def bush(parent, x, z, y0=FLOOR, d=2.8, color=None):
    """Arbusto: âncora do modelo Arbusto1 (a bola só, d < 2,4) ou Arbusto2 / Arbusto3 (com a bola menor no +X, girado para o
    lado sorteado; nature.py) na escala d / nature.BUSH_D, com as folhas na cor sorteada (Color_Folha e os tons). Os blocos:
    a bola e, de d = 2,4 para cima, a bola menor do lado. Nada colide."""
    color = color or RNG.choice(LEAF)
    m = Inst("Model", "Bush")
    B(m, "Bush", x, y0 + d * 0.32, z, d, color, "LeafyGrass")
    name, ry = "Arbusto1", (x * 37 + z * 61) % 360  # o giro sem sortear (o resto do mapa fica igual)
    if d >= 2.4:
        a = RNG.uniform(0, 2 * math.pi)
        B(m, "Bush", x + d * 0.4 * math.cos(a), y0 + d * 0.22, z + d * 0.4 * math.sin(a), d * 0.7, tuple(int(c * 0.85) for c in color), "LeafyGrass")
        name, ry = ("Arbusto2" if a < math.pi else "Arbusto3"), -math.degrees(a)  # o +X do modelo para a bola menor
    anchor(m, name, x, y0, z, ry=ry, scale=d / nature.BUSH_D, colors=nature.tones(color, "Folha"))
    parent.add(m)
    return m


def flower_tuft(parent, x, z, y0=FLOOR, n=3, spread=1.6, colors=None):
    """Os blocos do tufo de flores, sem âncora (a PlantaPraia da praia põe a dela): um montinho de folhas e n flores redondas
    em cima, em alturas diferentes (não colidem, sem sombra). Devolve (a cor da primeira flor, a cor das folhas, a cor da
    segunda flor, o giro das folhas), as sorteadas antes da variação de ±6%."""
    colors = colors or FLOWERS
    c = RNG.choice(colors)
    leaf = RNG.choice(LEAF)
    ry = RNG.uniform(0, 90)
    D(parent, "FlowerLeaves", x, y0 + 0.3, z, spread * 1.3, 0.6, spread * 1.1, leaf, "LeafyGrass", ry=ry)
    second = c
    for k in range(n):
        a = k * 2 * math.pi / n + RNG.uniform(-0.4, 0.4)
        r = spread * RNG.uniform(0.2, 0.42)
        d = RNG.uniform(0.6, 0.8)
        y = y0 + 0.62 + RNG.uniform(0.0, 0.3)
        fc = c if k % 2 == 0 else RNG.choice(colors)
        if k == 1:
            second = fc
        B(parent, "Flower", x + r * math.cos(a), y, z + r * math.sin(a), d, fc)
    return c, leaf, second, ry


def flowers(parent, x, z, y0=FLOOR, n=3, spread=1.6, colors=None):
    """Tufo de flores: âncora do modelo Flores (nature.py) na escala spread / nature.FLOWERS_SPREAD, no giro das folhas, com
    Color_Flor e Color_Flor2 (as duas cores sorteadas das flores) e as folhas (Color_Folha e os tons). Os blocos: os do
    flower_tuft. Nada colide. Devolve (a cor da primeira flor, a cor das folhas)."""
    m = Inst("Model", "Flowers")
    c, leaf, second, ry = flower_tuft(m, x, z, y0, n, spread, colors)
    anchor(m, "Flores", x, y0, z, ry=ry, scale=spread / nature.FLOWERS_SPREAD,
           colors={"Flor": c, "Flor2": second, **nature.tones(leaf, "Folha")})
    parent.add(m)
    return c, leaf


def flowerbed(parent, cx, cz, w, d, ry=0.0, y0=FLOOR, border=(200, 195, 185), soil=(105, 75, 52), colors=None):
    """Canteiro: âncora do modelo Canteiro (nature.py) esticado no tamanho w x d (Model3DScale em Vector3; o lado comprido no
    X do modelo), com Color_Flor, Color_Flor2 e Color_Flor3 = as 3 cores sorteadas das flores. Os blocos: borda de pedra,
    terra, flores em grade e um arbusto em cada ponta (se couber). Nada colide."""
    m = Inst("Model", "FlowerBed")
    L = frame(cx, cz, ry)
    D(m, "BedBorder", cx, y0 + 0.3, cz, w, 0.6, d, border, "Concrete", ry)
    D(m, "BedSoil", cx, y0 + 0.62, cz, w - 0.7, 0.2, d - 0.7, soil, "Ground", ry)
    top = y0 + 0.72
    step = 1.3
    cols = max(1, int((w - 1.0) // step))
    rows = max(1, int((d - 0.6) // step))
    colors = colors or FLOWERS
    pal = RNG.sample(colors, min(len(colors), 3))
    for k in (-1, 1):  # arbustinho em cada ponta
        if w >= 6:
            x, z = L(k * (w / 2 - 1.0), 0)
            B(m, "BedBush", x, top + 0.45, z, 1.5, RNG.choice(LEAF), "LeafyGrass")
    for i in range(cols):
        for j in range(rows):
            u = -((cols - 1) * step) / 2 + i * step
            v = -((rows - 1) * step) / 2 + j * step
            if w >= 6 and abs(u) > w / 2 - 1.7:
                continue
            fx, fz = L(u, v)
            B(m, "Flower", fx, top + RNG.uniform(0.2, 0.45), fz, RNG.uniform(0.7, 0.9), pal[(i // 2 + j) % len(pal)])
    bw, bd = nature.BED
    long_x = w >= d
    anchor(m, "Canteiro", cx, y0, cz, ry=ry if long_x else ry + 90, scale=(w / bw, 1, d / bd) if long_x else (d / bw, 1, w / bd),
           colors=dict(zip(("Flor", "Flor2", "Flor3"), [pal[k % len(pal)] for k in range(3)])))
    parent.add(m)
    return m


HEDGE_TONES = (1.0, 0.97, 1.03)  # o tom de cada trecho da cerca viva comprida, sem sortear (um pouco diferente do vizinho)


def hedge(parent, x, z, w, d=2.4, h=2.6, ry=0.0, y0=FLOOR, color=(40, 110, 55), shadow=None):
    """Cerca viva: trechos iguais de no máximo nature.HEDGE_PIECE, cada um âncora do modelo CercaViva (nature.py) esticado no
    comprimento, na altura e na grossura (Model3DScale em Vector3), com as folhas na cor (Color_Folha e os tons). Os blocos:
    um bloco de folhas por trecho, na cor variada uma vez para a cerca toda (como o bloco único de antes). A alta (h >= 3)
    colide pela Hitbox de cada trecho; os blocos não."""
    c = vary(color, RNG)
    n = math.ceil(w / nature.HEDGE_PIECE)
    L = frame(x, z, ry)
    hw, hh, hd = nature.HEDGE
    pieces = []
    for k in range(n):
        px, pz = L(-w / 2 + w / n * (k + 0.5), 0)
        m = Inst("Model", "Hedge")
        tone = HEDGE_TONES[k % len(HEDGE_TONES)]
        D(m, "Hedge", px, y0 + h / 2, pz, w / n, h, d, tuple(min(255, round(v * tone)) for v in c), "LeafyGrass", ry, shadow=shadow,
          exact=True)
        anchor(m, "CercaViva", px, y0, pz, ry=ry, scale=(w / n / hw, h / hh, d / hd), colors=nature.tones(color, "Folha"))
        if h >= 3:
            hitbox(m, px, y0 + h / 2, pz, w / n, h, d, ry=ry)
        parent.add(m)
        pieces.append(m)
    return pieces


def rock(parent, x, z, s, y0=FLOOR, color=(125, 120, 112), mat="Rock"):
    """Pedra: âncora do modelo Pedra1..3 (cinza) ou, em arenito (mat Sandstone, o Deserto), PedraDeserto1..2 (nature.py),
    esticada nos lados sorteados do bloco grande (Model3DScale em Vector3), na cor dela (Color_Pedra e os tons). Os blocos:
    a pedra e, de s = 2 para cima, a pedrinha de cima. A grande (s >= 3) colide pela Hitbox do bloco; os blocos não."""
    ry = RNG.uniform(0, 90)
    sx, sz = s * RNG.uniform(1.0, 1.5), s * RNG.uniform(0.9, 1.3)
    m = Inst("Model", "Rock")
    D(m, "Rock", x, y0 + s * 0.38, z, sx, s * 0.8, sz, color, mat, ry)
    if s >= 2:
        D(m, "Rock", x + s * 0.35, y0 + s * 0.62, z - s * 0.2, s * 0.6, s * 0.55, s * 0.6, tuple(int(c * 1.08) for c in color), mat, ry + 30)
    names = nature.DESERT_ROCKS if mat == "Sandstone" else nature.ROCKS
    rx, rh, rz = nature.ROCK
    anchor(m, names[int(ry) % len(names)], x, y0, z, ry=ry, scale=(sx / rx, s * 0.8 / rh, sz / rz), colors=nature.tones(color, "Pedra"))
    if s >= 3:
        hitbox(m, x, y0 + s * 0.38, z, sx, s * 0.8, sz, ry=ry)
    parent.add(m)
    return m


def mailbox(parent, x, z, ry, y0=FLOOR, color=(200, 60, 50)):
    """Caixa de correio no poste (virada para +Z local)."""
    m = Inst("Model", "Mailbox")
    L = frame(x, z, ry)
    D(m, "MailPost", x, y0 + 1.6, z, 0.35, 3.2, 0.35, (120, 85, 55), "Wood", ry)
    DL(m, "Mailbox", L, 0, 0.15, y0 + 3.55, 1.1, 0.9, 1.7, color, "Metal", ry)
    DL(m, "MailFlag", L, 0.65, 0.3, y0 + 3.9, 0.12, 0.9, 0.25, (255, 200, 61), ry=ry, exact=True)
    enfeites.mailbox(m, x, y0, z, ry, color)  # parte E, Task 3: o modelo CaixaCorreio; sem ele ficam os blocos (nada colide)
    parent.add(m)


# ------------------------------------------------------------------ pista

# Task 20 (fase 3): listras mais largas (eram 1,6 de largura com 1,4 de vão, faixa de 8) e bueiro redondo com grade
ZEBRA_W, ZEBRA_GAP = 2.4, 1.2  # largura de cada listra e vão entre elas (no Z, atravessando a pista)
CROSSWALK_HALF = 4.5  # meio comprimento das listras (no X, o sentido da pista)
MANHOLE_D, MANHOLE_HOLE = 2.8, 2.2  # diâmetro do aro e do fundo escuro do bueiro


def crosswalk(parent, x, half=CROSSWALK_HALF, road_top=0.12, road_half=18):
    """Faixa de pedestre atravessando a pista em x: listras brancas largas, simétricas, fora da faixa central amarela (0,6
    de largura, com 0,6 de folga) e antes das faixas da borda (z = road_half - 2,2, com 0,5 de largura)."""
    zc = 0.3 + 0.6 + ZEBRA_W / 2
    while zc + ZEBRA_W / 2 <= road_half - 2.5:
        for s in (-1, 1):
            D(parent, "Zebra", x, road_top + 0.025, s * zc, half * 2, 0.05, ZEBRA_W, (245, 245, 240), ry=0, exact=True, shadow=False)
        zc += ZEBRA_W + ZEBRA_GAP


def manhole(parent, x, z, road_top=0.12, exact=False):
    """Bueiro redondo com grade: o aro claro (Manhole, o cilindro de sempre, que sorteia a cor como antes), o fundo
    escuro um pouco mais alto (ManholeHole) e 5 barras paralelas por cima (ManholeBar), do comprimento que cabe no fundo.
    As alturas sobem de 0,03 em 0,03 (sem cintilar); nada colide. Devolve o aro (a Cidade Neon põe nele o vapor, Task 21)."""
    rim = C(parent, "Manhole", x, road_top + 0.02, z, 0.04, MANHOLE_D, (160, 162, 170), shadow=False, exact=exact)
    C(parent, "ManholeHole", x, road_top + 0.05, z, 0.04, MANHOLE_HOLE, (34, 34, 40), exact=True, shadow=False)
    r, w = MANHOLE_HOLE / 2, 0.22
    for k in range(-2, 3):
        off = k * 0.42
        length = 2 * math.sqrt(r * r - (abs(off) + w / 2) ** 2)
        D(parent, "ManholeBar", x + off, road_top + 0.08, z, w, 0.04, length, (128, 132, 144), exact=True, shadow=False)
    return rim


# ------------------------------------------------------------------ toldo

def awning(parent, cx, cy, cz, w, d, colors, ry=0.0, n=None, rise=1.4):
    """Toldo listrado inclinado (cunhas): a parte baixa olha para -Z local (para a rua), mais a barra da frente."""
    L = frame(cx, cz, ry)
    n = n or max(3, int(round(w / 3.0)))
    sw = w / n
    for k in range(n):
        u = -w / 2 + sw * (k + 0.5)
        DL(parent, "AwningStripe", L, u, 0, cy + rise / 2, sw, rise, d, colors[k % len(colors)], ry=ry, exact=True, cls="WedgePart")
    for k in range(n):
        u = -w / 2 + sw * (k + 0.5)
        DL(parent, "AwningValance", L, u, -d / 2 - 0.1, cy - 0.35, sw, 0.7, 0.2, colors[(k + 1) % len(colors)], ry=ry, exact=True)


# ------------------------------------------------------------------ arcos de zona

PORTAL_ALPHA = 0.6  # Transparency da cortina (Config.WorldLife.Portal.Alpha; o pytest confere)
PORTAL_TEXTURE = "rbxasset://textures/particles/sparkles_main.dds"  # brilhos que o WorldLife desliza pela cortina
PORTAL_TILE = 8.0  # studs por ladrilho da Texture (Config.WorldLife.Portal.Tile)
# as bandeirinhas embaixo da viga dos arcos (art/blender/Placas.py, pennants: nas zonas ARCH_FLAGS) balançam (Task 24, a Vida
# no mapa): as peças Flag_ do modelo são a peça que se mexe Flag, girando em volta da linha de onde pendem (o pé da viga, a
# H - 2 = 15 do chão, ao longo de Z), até PENNANT_SWAY graus (o atributo Sway = "Flag:<graus>")
ARCH_FLAGS = (2, 3, 5)
PENNANTS = {"Flag": ((0.0, 15.0, 0.0), (0.0, 0.0, 1.0))}
PENNANT_SWAY = 10.0


def zone_portal(parent, n, x, y0, half, h, foot, beam_drop, dx=0.0):
    """Portal da zona n (Task 25): a cortina brilhante entre os pilares do arco, na cor da zona (ZONE_COLORS[n][1]). Uma peça
    fina (0,2 em X) sem colisão, toque nem consulta, com o atributo Portal (a zona) e uma Texture de brilhos em cada face
    (o WorldLife a desliza e pulsa a transparência). Fica entre o pé dos pilares (largura foot) e abaixo da viga (que
    desce beam_drop do topo h), 0,2 de folga de cada lado: não encosta no arco nem no modelo. Vai ao lado do Model do
    arco, não dentro (o Swaps esconde as peças em blocos de dentro da âncora). Não sorteia nada (cor exata)."""
    zlen = 2 * half - foot - 0.4
    bottom = y0 + 0.3
    top = y0 + h - beam_drop - 0.2
    c = ZONE_COLORS[n][1]
    p = D(parent, "Portal", x + dx, (bottom + top) / 2, 0, 0.2, top - bottom, zlen, c, "Neon", exact=True, shadow=False,
          transparency=PORTAL_ALPHA, attributes={"Portal": n})
    for face in (0, 3):  # Right e Left: a cortina é fina em X
        p.add(Inst("Texture", f"Brilho{face}", Face=Token(face), StudsPerTileU=PORTAL_TILE, StudsPerTileV=PORTAL_TILE,
                   Texture=Content(PORTAL_TEXTURE), Transparency=0.35, Color3=Color.rgb(*c)))
    return p


def zone_arch(parent, n, x, text, key, pillar, beam, board, text_color, neon=None, y0=SIDEWALK, half=25.0, h=17.0):
    """Arco "N · NOME" sobre a pista na entrada da zona n: dois pilares fora da pista, viga e placa sem colisão (a placa
    tem texto dos dois lados). O Attachment SignPoint é o apoio da placa da zona. Âncora do modelo ArcoZona<n> (desenhado
    com half = 26 e h = 17, nas cores de cada zona); só as 2 Hitboxes (os pilares) colidem. Nas zonas com bandeirinhas
    (ARCH_FLAGS), elas balançam (Sway e a peça que se mexe Flag, PENNANTS: a Vida no mapa)."""
    m = Inst("Model", f"ZoneArch{n}", attributes={"Zone": n})
    for k in (-1, 1):
        D(m, "Pillar", x, y0 + 0.05 + h / 2, k * half, 3.2, h, 3.2, pillar, "Concrete")
        D(m, "PillarCap", x, y0 + h + 0.4, k * half, 4.0, 0.8, 4.0, beam, "Concrete")
        D(m, "PillarFoot", x, y0 + 0.6, k * half, 4.0, 1.2, 4.0, beam, "Concrete")
        if neon:
            D(m, "PillarNeon", x - 1.65, y0 + h / 2, k * half, 0.15, h - 2, 0.5, neon, "Neon", exact=True, shadow=False)
    D(m, "Beam", x, y0 + h - 1.0, 0, 2.6, 2.0, 2 * half - 3.2 - 0.1, beam, "Concrete")
    y = y0 + h + 0.8 + 2.6
    s = sign(m, "Sign", x, y, 0, 26, 5.2, 0.8, board, text, text_color, ry=90, key=key, back=True)
    s.add(Inst("Attachment", "SignPoint", CFrame=CF(0, 4.5, 0)))
    for k in (-1, 1):
        D(m, "SignLeg", x, y0 + h + 0.4, k * 9, 1.0, 0.8, 1.0, beam, "Metal", exact=False)
    if neon:
        D(m, "SignNeon", x, y - 2.85, 0, 0.9, 0.3, 26.4, neon, "Neon", exact=True, shadow=False)
    flags = n in ARCH_FLAGS
    anchor(m, f"ArcoZona{n}", x, y0, 0, parts=PENNANTS if flags else None)
    if flags:
        m.attributes["Sway"] = f"Flag:{PENNANT_SWAY:g}"
    for k in (-1, 1):
        hitbox(m, x, y0 + (h + 0.05) / 2, k * half, 3.6, h + 0.05, 3.6)
    parent.add(m)
    zone_portal(parent, n, x, y0, half, h, 4.0, 2.0)
    return m
