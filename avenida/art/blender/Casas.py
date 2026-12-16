"""Casas e prédios dos biomas (fase 3, Task 11), no lugar das casas e prédios em blocos do world.py e do skyline.py. Cada um
no frame da âncora da versão em blocos (chão em y = 0, o corpo centrado em x = z = 0, frente para -Z, a pista), com as
medidas de avenida/builder/buildings.py (o corpo W x H x D é a caixa das paredes, a Hitbox; a âncora escala pela altura):
  CasinhaBairro1: chalé quadrado, telhado de duas águas com a cumeeira na largura, porta de arco no meio, floreiras
  CasinhaBairro2: casinha com alpendre (deque, duas colunas e um telhadinho de empena) e janelas de veneziana
  CasinhaBairro3: casinha larga com a empena para a rua, janela grande de duas folhas, olho-de-boi no oitão
  Mansao: a mansão do Bairro Nobre no tamanho da de blocos: dois andares, telhado de quatro águas de ardósia com duas
    águas-furtadas, alas baixas, pórtico de 4 colunas com frontão, escadaria, porta dupla e janelas de moldura dourada
  PredioNeon1 e PredioNeon2: prédio baixo e alto da Cidade Neon: miolo de janelas acesas (neon fraco) entre lajes de cantos
    redondos, montantes, faixa de neon no alto, neon na quina, letreiro, caixa-d'água e antena com luz
  PredioFinanceiro1 e PredioFinanceiro2: torres de vidro do Centro Financeiro (horizonte) em degraus, aletas e antena
  TorreHorizonte: a torre escura com faixas de neon do horizonte da Cidade Neon (pouca coisa: fica longe)

A âncora repinta (Color_<Rótulo>): Parede, Telhado, Porta (a porta e as venezianas), Faixa e Quina (os neons), Janela
(o vidro; a Task 17 acende as janelas de noite por esse rótulo). Cada rótulo repintado tem uma cor só no desenho (uma peça)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import buildings  # noqa: E402

HOUSE_TRIS = 4000
BUILDING_TRIS = 6000
VIEW_HOUSE = (0.85, 0.62, -1.35)  # de frente, um pouco de lado e de cima
VIEW_TOWER = (0.9, 0.45, -1.3)

# cores padrão (a âncora repinta Parede, Telhado, Porta, Faixa, Quina e Janela com as cores da versão em blocos)
CREAM = lp.rgb(245, 232, 200)  # world.HOUSE_WALLS[0]
RED_ROOF = lp.rgb(200, 60, 50)  # world.HOUSE_ROOFS[0]
DOOR = lp.rgb(110, 70, 45)  # world.DOORS[0]
TRIM = lp.rgb(250, 248, 240)  # moldura branca (world.house trim)
GLASS = lp.rgb(175, 215, 235)  # as janelas em blocos
BASE = lp.rgb(190, 182, 170)  # rodapé de concreto
STEP = lp.rgb(204, 198, 188)
BRICK = lp.rgb(176, 96, 74)
BRICK_CAP = lp.rgb(122, 72, 60)
WOOD = lp.rgb(150, 100, 65)
DECK = lp.rgb(196, 146, 96)
LEAF = lp.rgb(76, 160, 66)
LEAF_DARK = lp.rgb(52, 128, 60)
FLOWERS = [lp.rgb(255, 111, 181), lp.rgb(255, 200, 61), lp.rgb(255, 90, 80)]
GOLD = lp.rgb(255, 200, 61)
LAMP = lp.rgb(255, 214, 150)
NEON = dict(material="Neon")
METAL = dict(material="Metal")


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def face(side, W, D, u=0.0, y=0.0):
    """Frame de uma parede: origem na face, a `u` do meio dela (positivo para a direita de quem olha a parede de fora) e na
    altura y; -Z local para fora. side: "front" (-Z), "back" (+Z), "left" (-X), "right" (+X)."""
    if side == "front":
        return Matrix.Translation((-u, y, -D / 2))
    if side == "back":
        return Matrix.Translation((u, y, D / 2)) @ Matrix.Rotation(math.radians(180), 4, "Y")
    if side == "right":
        return Matrix.Translation((W / 2, y, -u)) @ Matrix.Rotation(math.radians(-90), 4, "Y")
    if side == "left":
        return Matrix.Translation((-W / 2, y, u)) @ Matrix.Rotation(math.radians(90), 4, "Y")
    raise ValueError(side)


def add(m, label, color, builder, M, material="", **kw):
    m.add(label, color, builder, M, material, **kw)


def rbox(m, label, color, size, M, bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    add(m, label, color, lp.shape_box, M, material, size=size, bevel=bevel, segments=segments)


def frame_loop(m, label, color, M, hw, hh, corner, tube, depth, z=0.0, steps=1, segments=6, material=""):
    """Moldura (tubo) em volta de um retângulo 2·hw x 2·hh de cantos redondos, no plano XY do frame M, em z."""
    ring = lp.rounded_outline([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], corner, steps=steps)
    pts = [tuple(M @ Vector((a, b, z))) for a, b in ring]
    normal = tuple((M.to_3x3() @ Vector((0, 0, 1))).normalized())
    m.loop(label, color, pts, tube, depth_radius=depth, normal=normal, segments=segments, material=material)


# ---------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------

def gable_outline(span, H, rise, r_eave=0.12):
    """Perfil de casa (pentágono) de largura span: pé em y = 0, beiral em H, cumeeira em H + rise."""
    h = span / 2
    return lp.rounded_outline([(-h, 0.0), (h, 0.0), (h, H), (0.0, H + rise), (-h, H)], [0.0, 0.0, r_eave, 0.3, r_eave],
                              steps=2)


def roof_outline(span, H, rise, over, thick):
    """Perfil do telhado de duas águas (um V de cabeça para baixo, grosso): a face de baixo encosta no oitão da casa
    (span, H, rise) e passa `over` do beiral; as pontas são cortadas em esquadro com a água e a cumeeira fica redonda."""
    k = rise / (span / 2)
    n = math.hypot(1.0, k)
    e = span / 2 + over
    ye = H - k * over
    ex, ey = thick * k / n, thick / n  # a ponta em esquadro: da quina de baixo, na normal da água
    return lp.rounded_outline([(-e, ye), (0.0, H + rise), (e, ye), (e + ex, ye + ey), (0.0, H + rise + thick * n),
                               (-e - ex, ye + ey)], [0.0, 0.0, 0.0, 0.12, 0.6, 0.12], steps=2)


def shape_hip(bm, w, d, h, ridge):
    """Telhado de quatro águas maciço: base w x d em y = 0, cumeeira de comprimento `ridge` (no eixo X) em y = h."""
    v = [bm.verts.new(p) for p in ((-w / 2, 0, -d / 2), (w / 2, 0, -d / 2), (w / 2, 0, d / 2), (-w / 2, 0, d / 2),
                                   (-ridge / 2, h, 0), (ridge / 2, h, 0))]
    for f in ((v[0], v[1], v[5], v[4]), (v[2], v[3], v[4], v[5]), (v[3], v[0], v[4]), (v[1], v[2], v[5]),
              (v[3], v[2], v[1], v[0])):
        bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=0.18, segments=1, profile=0.5, affect="EDGES",
                    clamp_overlap=True)


# ---------------------------------------------------------------------------
# peças das casas
# ---------------------------------------------------------------------------

def gable_house(m, W, H, D, rise, wall, roof, ridge="x", over=1.0, over_side=0.8, thick=0.7, rows=3):
    """Corpo com o oitão e o telhado de duas águas, as quinas de madeira branca e fileiras de telha (ripas da cor do
    telhado: a sombra delas risca as águas). ridge "x": a cumeeira na largura (os beirais na frente e atrás); "z": a
    empena (o triângulo) virada para a frente."""
    span, length = (D, W) if ridge == "x" else (W, D)
    plane = "ZY" if ridge == "x" else "XY"
    m.slab("Parede", wall, gable_outline(span, H, rise), length, plane=plane, bevel=0.12, segments=1)
    m.slab("Telhado", roof, roof_outline(span, H, rise, over, thick), length + 2 * over_side, plane=plane, bevel=0.14,
           segments=2)
    rbox(m, "Base", BASE, (W + 0.36, 0.62, D + 0.36), at((0, 0.25, 0)), bevel=0.12)
    for sx in (-1, 1):
        for sz in (-1, 1):
            rbox(m, "Moldura", TRIM, (0.42, H - 0.5, 0.42), at((sx * (W / 2 - 0.09), 0.5 + (H - 0.5) / 2, sz * (D / 2 - 0.09))))
    # fileiras de telha: ripas deitadas na água, do beiral para a cumeeira
    k = rise / (span / 2)
    n = math.hypot(1.0, k)
    ang = math.degrees(math.atan(k))
    e = span / 2 + over
    for side in (-1, 1):
        for i in range(rows):
            t = (i + 0.7) / (rows + 0.4)  # do beiral (0) à cumeeira (1)
            u = e * (1 - t)  # distância ao meio
            y = H + rise - k * u + thick * n + 0.02
            rot = (side * ang, 0, 0) if ridge == "x" else (0, 0, -side * ang)
            pos = (0, y, side * u) if ridge == "x" else (side * u, y, 0)
            size = (length + 2 * over_side - 0.5, 0.16, 0.42) if ridge == "x" else (0.42, 0.16, length + 2 * over_side - 0.5)
            rbox(m, "Telhado", roof, size, at(pos, rot))


def window(m, M, w, h, frame=TRIM, sill=True, shutters=None, panes=(2, 2), label="Moldura", material="", segments=6,
           glass=GLASS):
    """Janela no frame M (origem no centro dela, na face da parede; -Z para fora): vidro, moldura redonda e travessas
    (rótulo `label`, cor `frame`), peitoril branco e, se pedir, venezianas (na cor `shutters`, rótulo Porta)."""
    rbox(m, "Janela", glass, (w, h, 0.16), M @ at((0, 0, -0.03)))
    frame_loop(m, label, frame, M, w / 2 + 0.06, h / 2 + 0.06, 0.32, 0.2, 0.13, z=-0.1, segments=segments,
               material=material)
    nx, ny = panes
    for k in range(1, nx):
        rbox(m, label, frame, (0.16, h, 0.12), M @ at((-w / 2 + k * w / nx, 0, -0.14)), material=material)
    for k in range(1, ny):
        rbox(m, label, frame, (w, 0.16, 0.12), M @ at((0, -h / 2 + k * h / ny, -0.14)), material=material)
    if sill:
        rbox(m, "Moldura", TRIM, (w + 0.8, 0.26, 0.5), M @ at((0, -h / 2 - 0.3, -0.2)), bevel=0.08)
    if shutters is not None:
        for k in (-1, 1):
            rbox(m, "Porta", shutters, (0.72, h + 0.15, 0.14), M @ at((k * (w / 2 + 0.68), 0, -0.07)), bevel=0.05)
            for j in (-1, 1):  # as ripas
                rbox(m, "Porta", shutters, (0.6, 0.1, 0.08), M @ at((k * (w / 2 + 0.68), j * h * 0.22, -0.17)))


def flower_box(m, M, w, y, colors):
    rbox(m, "Floreira", WOOD, (w + 0.4, 0.7, 0.75), M @ at((0, y, -0.5)), bevel=0.1)
    rbox(m, "Folha", LEAF_DARK, (w + 0.1, 0.25, 0.55), M @ at((0, y + 0.42, -0.5)), bevel=0.1)
    n = len(colors)
    for i, c in enumerate(colors):
        x = -w / 2 + 0.45 + i * (w - 0.9) / max(1, n - 1)
        add(m, "Flor", c, lp.shape_blob, M @ at((x, y + 0.62, -0.55)), radius=0.36, subdivisions=1, seed=i,
            scale=(1.0, 0.75, 1.0))


def door(m, M, w, h, color, frame=TRIM, arch=True, knob=GOLD, step=True, hood=None, label="Moldura", material=""):
    """Porta no frame M (origem no pé dela, na face da parede): folha de topo em arco (ou reta), moldura, maçaneta,
    degrau e, se pedir, um chapéu (na cor `hood`, rótulo Telhado) por cima."""
    r = w / 2 - 0.05 if arch else 0.25
    outline = lp.rounded_outline([(-w / 2, 0.0), (w / 2, 0.0), (w / 2, h), (-w / 2, h)], [0.0, 0.0, r, r], steps=4)
    add(m, "Porta", color, lp.shape_slab, M @ at((0, 0, -0.06)), outline=outline, depth=0.24, plane="XY", bevel=0.06,
        segments=1)
    o = 0.12
    ring = lp.rounded_outline([(-w / 2 - o, 0.0), (w / 2 + o, 0.0), (w / 2 + o, h + o), (-w / 2 - o, h + o)],
                              [0.0, 0.0, r + o, r + o], steps=4)
    ring = ring[1:] + ring[:1]  # do pé da direita, por cima, até o pé da esquerda (sem o lado de baixo)
    m.sweep(label, frame, [tuple(M @ Vector((a, b, -0.16))) for a, b in ring], 0.17, segments=6, material=material)
    add(m, "Macaneta", knob, lp.shape_blob, M @ at((w / 2 - 0.45, h * 0.47, -0.25)), radius=0.15, subdivisions=1,
        material="Metal")
    if step:
        rbox(m, "Degrau", STEP, (w + 1.6, 0.42, 1.5), M @ at((0, 0.16, -0.72)), bevel=0.1)
    if hood is not None:
        rbox(m, "Telhado", hood, (w + 1.4, 0.3, 1.2), M @ at((0, h + 0.55, -0.55), (-12, 0, 0)), bevel=0.1)


def wall_lamp(m, M):
    """Arandela ao lado da porta: braço de metal e a cúpula de luz quente (Neon)."""
    rbox(m, "Ferro", lp.rgb(60, 62, 72), (0.22, 0.6, 0.3), M @ at((0, 0, -0.14)), **METAL)
    add(m, "Luz", LAMP, lp.shape_blob, M @ at((0, -0.05, -0.42)), radius=0.26, subdivisions=1, scale=(1, 1.3, 1), **NEON)


def chimney(m, x, z, y0, y1):
    rbox(m, "Chamine", BRICK, (1.7, y1 - y0, 1.7), at((x, (y0 + y1) / 2, z)), bevel=0.12)
    rbox(m, "ChamineTopo", BRICK_CAP, (2.15, 0.42, 2.15), at((x, y1 + 0.1, z)), bevel=0.1)


def bush(m, x, z, r, seed):
    m.blob("Arbusto", LEAF, r, pos=(x, r * 0.62, z), scale=(1.15, 0.85, 1.0), subdivisions=2, lumps=0.08, seed=seed,
           floor=0.0)


def roof_y(H, rise, span, u, thick=0.6):
    """Altura da face de cima do telhado a `u` do meio (na direção do vão)."""
    k = rise / (span / 2)
    return H + rise - k * abs(u) + thick * math.hypot(1.0, k)


# ---------------------------------------------------------------------------
# as casinhas do Bairro
# ---------------------------------------------------------------------------

def casinha1():
    """Chalé quadrado: cumeeira na largura, porta de arco no meio com chapéu, duas janelas com floreira, janela dos lados,
    respiro redondo nos oitões e a chaminé atrás à direita."""
    name = "CasinhaBairro1"
    W, H, D = buildings.MODELS[name]["body"]
    rise = 4.5
    m = lp.Model(name, limit=HOUSE_TRIS, view=VIEW_HOUSE, sharp=lp.ORGANIC_ANGLE)
    gable_house(m, W, H, D, rise, CREAM, RED_ROOF, ridge="x")
    door(m, face("front", W, D, 0.0, 0.0), 3.0, 5.0, DOOR, hood=RED_ROOF)
    wall_lamp(m, face("front", W, D, 2.25, 4.3))
    for u in (-3.95, 3.95):
        F = face("front", W, D, u, 4.2)
        window(m, F, 2.4, 2.5)
        flower_box(m, F, 2.4, -2.1, FLOWERS)
    for side in ("left", "right"):
        window(m, face(side, W, D, 0.0, 4.2), 2.2, 2.3)
        # respiro redondo no oitão
        F = face(side, W, D, 0.0, H + rise * 0.42)
        add(m, "Janela", GLASS, lp.shape_cylinder, F @ at((0, 0, -0.03), (90, 0, 0)), length=0.2, radius=0.62, segments=10)
        frame_loop(m, "Moldura", TRIM, F, 0.62, 0.62, 0.62, 0.16, 0.11, z=-0.12, steps=1, segments=5)
    chimney(m, 3.2, 3.0, H + 0.6, roof_y(H, rise, D, 3.0) + 1.9)
    bush(m, -2.6, -D / 2 - 1.2, 0.9, 1)
    bush(m, 2.7, -D / 2 - 1.1, 0.75, 2)
    m.pivot()
    return m


def casinha2():
    """Casinha com alpendre: deque de madeira, duas colunas redondas e um telhadinho de empena na frente da porta;
    janelas com venezianas na cor da porta; chaminé atrás à esquerda."""
    name = "CasinhaBairro2"
    W, H, D = buildings.MODELS[name]["body"]
    rise = 4.6
    m = lp.Model(name, limit=HOUSE_TRIS, view=VIEW_HOUSE, sharp=lp.ORGANIC_ANGLE)
    gable_house(m, W, H, D, rise, lp.rgb(192, 228, 205), lp.rgb(60, 86, 140), ridge="x")
    door(m, face("front", W, D, 0.0, 0.36), 3.0, 4.9, DOOR, step=False)
    wall_lamp(m, face("front", W, D, -2.2, 4.4))
    for u in (-4.75, 4.75):
        window(m, face("front", W, D, u, 4.2), 2.3, 2.6, shutters=DOOR)
    for side in ("left", "right"):
        window(m, face(side, W, D, 0.0, 4.2), 2.2, 2.3)
    # alpendre: deque, degraus, duas colunas (as Hitboxes redondas de buildings), viga e o telhadinho de empena
    posts = buildings.MODELS[name]["solids"]
    pz = posts[0][2]
    deck_d = -pz - D / 2 + 1.1
    rbox(m, "Deque", DECK, (7.4, 0.36, deck_d), at((0, 0.18, -D / 2 - deck_d / 2 + 0.05)), bevel=0.08)
    rbox(m, "Degrau", STEP, (3.4, 0.2, 1.0), at((0, 0.08, pz - 1.4)), bevel=0.06)
    top = posts[0][4]
    for x, _, z, d, h, _, _ in posts:
        m.cylinder("Moldura", TRIM, top - 0.36, d / 2, pos=(x, 0.36 + (top - 0.36) / 2, z), segments=10)
        rbox(m, "Moldura", TRIM, (d + 0.3, 0.3, d + 0.3), at((x, 0.5, z)), bevel=0.06)
        rbox(m, "Moldura", TRIM, (d + 0.3, 0.3, d + 0.3), at((x, top - 0.12, z)), bevel=0.06)
    rbox(m, "Moldura", TRIM, (6.2, 0.45, 0.5), at((0, top + 0.2, pz)), bevel=0.1)
    porch_len = -pz - D / 2 + 0.9
    zc = -D / 2 - porch_len / 2 + 0.05
    add(m, "Telhado", lp.rgb(60, 86, 140), lp.shape_slab, at((0, 0, zc)),
        outline=roof_outline(6.4, top + 0.4, 1.7, 0.45, 0.5), depth=porch_len, plane="XY", bevel=0.1, segments=2)
    y0 = top + 0.42
    add(m, "Parede", lp.rgb(192, 228, 205), lp.shape_prism, at((0, 0, pz - 0.05)),
        outline=[(-3.0, y0), (3.0, y0), (0.0, y0 + 1.6)], depth=0.3, plane="XY")
    chimney(m, -3.6, 3.0, H + 0.6, roof_y(H, rise, D, 3.0) + 1.9)
    bush(m, -5.2, -D / 2 - 1.1, 0.85, 3)
    bush(m, 5.3, -D / 2 - 1.0, 0.8, 4)
    m.pivot()
    return m


def casinha3():
    """Casinha larga com a empena para a rua: porta à esquerda, janela grande de duas folhas com floreira à direita,
    olho-de-boi no oitão da frente, janela dos lados e a chaminé na água da direita."""
    name = "CasinhaBairro3"
    W, H, D = buildings.MODELS[name]["body"]
    rise = 4.8
    m = lp.Model(name, limit=HOUSE_TRIS, view=VIEW_HOUSE, sharp=lp.ORGANIC_ANGLE)
    gable_house(m, W, H, D, rise, lp.rgb(250, 226, 165), lp.rgb(210, 95, 55), ridge="z", over=1.0, over_side=0.9)
    door(m, face("front", W, D, -3.7, 0.0), 3.0, 5.0, DOOR, arch=False, hood=lp.rgb(210, 95, 55))
    wall_lamp(m, face("front", W, D, -1.45, 4.3))
    F = face("front", W, D, 3.3, 4.0)
    window(m, F, 4.4, 2.8, panes=(2, 1))
    flower_box(m, F, 4.4, -2.25, FLOWERS + [lp.rgb(170, 120, 255)])
    F = face("front", W, D, 0.0, H + rise * 0.38)
    add(m, "Janela", GLASS, lp.shape_cylinder, F @ at((0, 0, -0.03), (90, 0, 0)), length=0.2, radius=0.85, segments=12)
    frame_loop(m, "Moldura", TRIM, F, 0.85, 0.85, 0.85, 0.18, 0.12, z=-0.12, steps=2, segments=5)
    rbox(m, "Moldura", TRIM, (1.7, 0.14, 0.1), F @ at((0, 0, -0.12)))
    rbox(m, "Moldura", TRIM, (0.14, 1.7, 0.1), F @ at((0, 0, -0.12)))
    for side in ("left", "right"):
        window(m, face(side, W, D, 0.0, 4.0), 2.4, 2.3)
    chimney(m, 4.2, 2.2, H + 0.6, roof_y(H, rise, W, 4.2) + 1.9)
    bush(m, 0.3, -D / 2 - 1.0, 0.8, 5)
    bush(m, 6.6, -D / 2 - 1.2, 0.9, 6)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# a mansão do Bairro Nobre
# ---------------------------------------------------------------------------

WHITE = lp.rgb(255, 255, 255)  # ZONE_COLORS[5][1]
SLATE = lp.rgb(64, 74, 100)  # a ardósia do world.mansion
MARBLE = lp.rgb(245, 243, 238)
PLINTH = lp.rgb(205, 200, 190)
PAVE = lp.rgb(235, 232, 225)
DARK_WOOD = lp.rgb(90, 60, 40)
GOLD_M = dict(label="Dourado", material="Metal")


def gold(m, size, M, bevel=0.08):
    rbox(m, "Dourado", GOLD, size, M, bevel=bevel, material="Metal")


def mansion_window(m, M, w, h, cap="flat"):
    """Janela da mansão: moldura dourada, travessa no meio, peitoril branco e por cima uma cornija reta ou um frontãozinho."""
    window(m, M, w, h, frame=GOLD, segments=4, panes=(2, 1), **GOLD_M)
    if cap == "flat":
        rbox(m, "Marmore", MARBLE, (w + 1.0, 0.32, 0.55), M @ at((0, h / 2 + 0.45, -0.22)))
    elif cap == "pediment":
        add(m, "Marmore", MARBLE, lp.shape_prism, M @ at((0, h / 2 + 0.3, -0.25)),
            outline=[(-w / 2 - 0.55, 0.0), (w / 2 + 0.55, 0.0), (0.0, 0.9)], depth=0.5, plane="XY")


def mansao():
    name = "Mansao"
    W, H, D = buildings.MODELS[name]["body"]
    m = lp.Model(name, limit=HOUSE_TRIS, view=VIEW_HOUSE, sharp=math.radians(35))
    # corpo de dois andares: rodapé, faixa dourada entre os andares, cornija e o telhado de quatro águas de ardósia
    rbox(m, "Parede", WHITE, (W, H, D), at((0, H / 2, 0)), bevel=0.25, segments=2)
    rbox(m, "Base", PLINTH, (W + 0.4, 1.0, D + 0.3), at((0, 0.5, 0)), bevel=0.15)
    gold(m, (W + 0.3, 0.5, D + 0.3), at((0, 6.6, 0)))
    rbox(m, "Marmore", MARBLE, (W + 1.2, 0.8, D + 1.2), at((0, H + 0.4, 0)), bevel=0.2)
    roof_w, roof_d, roof_h = W + 1.0, D + 1.0, 6.0
    add(m, "Telhado", SLATE, shape_hip, at((0, H + 0.8, 0)), w=roof_w, d=roof_d, h=roof_h, ridge=roof_w - roof_d)
    gold(m, (roof_w - roof_d + 0.6, 0.35, 0.6), at((0, H + 0.8 + roof_h + 0.05, 0)))  # cumeeira dourada
    # duas águas-furtadas na água da frente
    slope = roof_h / (roof_d / 2)
    for x in (-6.5, 6.5):
        zf = -6.6
        y0 = H + 0.8 + (roof_d / 2 + zf) * slope - 0.6
        rbox(m, "Parede", WHITE, (3.0, 2.9, 4.2), at((x, y0 + 1.45, zf + 2.1)), bevel=0.15)
        add(m, "Telhado", SLATE, lp.shape_slab, at((x, 0, zf + 2.0)), outline=roof_outline(3.0, y0 + 2.9, 1.3, 0.3, 0.4),
            depth=4.6, plane="XY", bevel=0.08, segments=1)
        mansion_window(m, Matrix.Translation((x, y0 + 1.4, zf)), 1.6, 1.7, cap=None)
    # chaminés atrás
    for x in (-10.0, 10.0):
        rbox(m, "Chamine", lp.rgb(235, 230, 222), (1.9, 7.0, 1.9), at((x, H + 0.8 + 4.0, 2.6)), bevel=0.12)
        rbox(m, "Marmore", MARBLE, (2.4, 0.4, 2.4), at((x, H + 0.8 + 7.55, 2.6)), bevel=0.1)
    # alas baixas dos lados (um pouco para trás), com balaústre e bolas douradas na frente
    for k in (-1, 1):
        wx, wz, ww, wh, wd = buildings.MODELS[name]["solids"][0 if k < 0 else 1][0], 2.0, 9.0, 9.0, 14.0
        rbox(m, "Parede", WHITE, (ww, wh, wd), at((wx, wh / 2, wz)), bevel=0.2, segments=2)
        rbox(m, "Base", PLINTH, (ww + 0.3, 1.0, wd + 0.3), at((wx, 0.5, wz)), bevel=0.12)
        gold(m, (ww + 0.6, 0.6, wd + 0.6), at((wx, wh + 0.3, wz)))
        rbox(m, "Marmore", MARBLE, (ww + 0.2, 0.9, wd + 0.2), at((wx, wh + 1.05, wz)), bevel=0.15)
        mansion_window(m, Matrix.Translation((wx, 4.6, wz - wd / 2)), 2.6, 3.4)
    # janelas da frente (dois andares) e uma de cada lado no andar de cima, na frente das alas
    for x in (-11.5, 11.5):
        mansion_window(m, Matrix.Translation((x, 3.6, -D / 2)), 2.6, 3.4)
        mansion_window(m, Matrix.Translation((x, 9.2, -D / 2)), 2.6, 3.4, cap="pediment")
    for k in (-1, 1):
        mansion_window(m, Matrix.Translation((k * W / 2, 9.2, -7.2)) @ Matrix.Rotation(math.radians(-90 * k), 4, "Y"), 2.4, 3.2,
                       cap="pediment")
    # pórtico: piso, escada, 4 colunas, entablamento e frontão com o medalhão dourado
    piso, cols = buildings.MODELS[name]["solids"][2], buildings.MODELS[name]["solids"][3:]
    px, py, pz, psx, psy, psz, _ = piso
    rbox(m, "Piso", PAVE, (psx, psy, psz), at((px, py, pz)), bevel=0.1)
    rbox(m, "Piso", PAVE, (13.0, 0.47, 1.3), at((0, 0.235, pz - psz / 2 - 0.6)), bevel=0.08)
    rbox(m, "Piso", PAVE, (14.0, 0.24, 1.3), at((0, 0.12, pz - psz / 2 - 1.7)), bevel=0.06)
    for x, cy, cz, d, h, _, _ in cols:
        y0 = cy - h / 2
        r = d / 2
        m.lathe("Marmore", MARBLE, [(r + 0.28, 0.0), (r + 0.28, 0.35), (r + 0.05, 0.5), (r, 0.9), (r * 0.9, h - 0.8),
                                    (r + 0.05, h - 0.55), (r + 0.3, h - 0.3), (r + 0.3, h)],
                pos=(x, y0, cz), segments=8)
    ent = 9.5
    rbox(m, "Marmore", MARBLE, (psx + 0.6, 0.9, psz + 0.4), at((px, ent + 0.45, pz)), bevel=0.12)
    gold(m, (psx + 0.7, 0.24, psz + 0.5), at((px, ent + 0.12, pz)))
    add(m, "Parede", WHITE, lp.shape_prism, at((px, 0, pz)), outline=[(-psx / 2 - 0.3, ent + 0.9), (psx / 2 + 0.3, ent + 0.9),
                                                                       (0.0, ent + 4.1)], depth=psz + 0.4, plane="XY", bevel=0.1)
    add(m, "Dourado", GOLD, lp.shape_cylinder, at((px, ent + 2.0, pz - psz / 2 - 0.25), (90, 0, 0)), length=0.2, radius=0.7,
        segments=10, material="Metal")
    # porta dupla de madeira com moldura dourada e a bandeira de vidro em arco
    F = Matrix.Translation((0, 0.7, -D / 2))
    door(m, F, 4.0, 6.0, DARK_WOOD, frame=GOLD, step=False, label="Dourado", material="Metal")
    rbox(m, "Dourado", GOLD, (0.12, 4.0, 0.1), F @ at((0, 2.0, -0.2)), material="Metal")
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# os prédios
# ---------------------------------------------------------------------------

NIGHT_BODY = lp.rgb(34, 34, 50)  # o corpo do world.neon_tower
SLAB = lp.rgb(46, 46, 64)  # as lajes e os montantes
LIT = lp.rgb(54, 46, 100)  # world.WINDOW_LIT[0]
NEON_A = lp.rgb(163, 91, 255)  # ZONE_COLORS[4][1]
NEON_B = lp.rgb(46, 230, 214)  # ZONE_COLORS[4][2]
ROOF_BOX = lp.rgb(50, 50, 66)
RED_LIGHT = lp.rgb(255, 60, 80)


def plate(m, label, color, w, d, y, thick, corner, bevel=0.0, steps=2, material=""):
    """Laje de cantos redondos (w x d) com o meio em y."""
    out = lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], corner, steps=steps)
    if bevel > 0:
        add(m, label, color, lp.shape_slab, at((0, y, 0)), material, outline=out, depth=thick, plane="XZ", bevel=bevel,
            segments=1)
    else:
        add(m, label, color, lp.shape_prism, at((0, y, 0)), material, outline=out, depth=thick, plane="XZ")


def ring(m, label, color, w, d, y, corner, tube, material="", steps=1, segments=6):
    """Tubo (neon) em volta de um retângulo w x d de cantos redondos, deitado em y."""
    pts = [(a, y, b) for a, b in lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)],
                                                    corner, steps=steps)]
    m.loop(label, color, pts, tube, normal=(0, 1, 0), segments=segments, material=material)


def antenna(m, x, y, z, h, r=0.18, color=ROOF_BOX):
    m.cylinder("Telhado", color, h, r, pos=(x, y + h / 2, z), segments=6, material="Metal")
    add(m, "Luz", RED_LIGHT, lp.shape_blob, at((x, y + h + 0.2, z)), radius=0.45, subdivisions=1, material="Neon")


def predio_neon(name):
    """Prédio da Cidade Neon: térreo escuro com a entrada (portas de vidro, marquise com neon), miolo de janelas acesas
    (Janela, neon fraco) entre lajes de cantos redondos a cada ~5 studs, colunas redondas nas quinas, montantes (a placa de
    bandeira encosta nos da frente), coroa com a faixa de neon (Faixa) em volta, neon na quina (Quina), letreiro no
    telhado, caixa de máquinas, caixa-d'água e antena com luz vermelha."""
    W, H, D = buildings.MODELS[name]["body"]
    out = buildings.PLATE_OUT
    m = lp.Model(name, limit=BUILDING_TRIS, view=VIEW_TOWER, sharp=math.radians(35))
    base, crown = 4.0, 3.0
    rbox(m, "Parede", NIGHT_BODY, (W, base, D), at((0, base / 2, 0)), bevel=0.3)
    rbox(m, "Janela", LIT, (W - 0.8, H - base - crown + 0.2, D - 0.8), at((0, (base + H - crown) / 2, 0)), material="Neon")
    n = max(2, round((H - base - crown) / 5.0))
    for k in range(0, n + 1):
        y = base + k * (H - base - crown) / n
        plate(m, "Laje", SLAB, W + 2 * out, D + 2 * out, y, 0.9, 1.3, bevel=0.15 if k in (0, n) else 0.0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cylinder("Parede", NIGHT_BODY, H - base - crown, 0.9, pos=(sx * (W / 2 - 0.5), (base + H - crown) / 2,
                                                                        sz * (D / 2 - 0.5)), segments=10)
    mid = (base + H - crown) / 2
    hgt = H - base - crown
    inset = buildings.BLADE_INSET
    for x in (-(W / 2 - inset), -W / 6, W / 6, W / 2 - inset):  # montantes da frente e de trás
        for zs in (-1, 1):
            rbox(m, "Laje", SLAB, (0.7, hgt, 0.5), at((x, mid, zs * (D / 2 + out - 0.25))))
    for z in (-D / 5, D / 5):  # e dos lados
        for xs in (-1, 1):
            rbox(m, "Laje", SLAB, (0.5, hgt, 0.7), at((xs * (W / 2 + out - 0.25), mid, z)))
    # coroa, faixa de neon em volta, telhado
    rbox(m, "Parede", NIGHT_BODY, (W + 0.4, crown, D + 0.4), at((0, H - crown / 2, 0)), bevel=0.3)
    ring(m, "Faixa", NEON_A, W + 0.6, D + 0.6, H - crown / 2, 1.0, 0.28, material="Neon")
    rbox(m, "Telhado", ROOF_BOX, (W - 0.8, 0.3, D - 0.8), at((0, H + 0.1, 0)), material="Metal")
    # quina de neon (do lado direito de quem olha a frente: -X), da marquise até a coroa
    m.cylinder("Quina", NEON_B, hgt - 1.0, 0.26, pos=(-(W / 2 + 0.45), mid, -D / 2 + 2.3), segments=6, material="Neon")
    # entrada: portas de vidro, moldura e marquise com neon embaixo
    rbox(m, "Entrada", lp.rgb(70, 78, 112), (6.0, 3.0, 0.2), at((0, 1.6, -D / 2 - 0.02)))
    rbox(m, "Laje", SLAB, (0.25, 3.0, 0.16), at((0, 1.6, -D / 2 - 0.12)))
    rbox(m, "Laje", SLAB, (8.4, 0.45, 2.6), at((0, 3.55, -D / 2 - 1.2)), bevel=0.12)
    rbox(m, "Faixa", NEON_A, (8.0, 0.16, 0.16), at((0, 3.3, -D / 2 - 2.45)), material="Neon")
    # no telhado: casa de máquinas, caixa-d'água em pés, antena e o letreiro em duas pernas
    rbox(m, "Telhado", ROOF_BOX, (5.0, 2.4, 5.0), at((-W / 4, H + 1.4, D / 6)), bevel=0.2, material="Metal")
    antenna(m, -W / 4, H + 2.6, D / 6, 6.5 if H > 40 else 4.5)
    m.cylinder("Telhado", ROOF_BOX, 2.4, 1.5, pos=(W / 4, H + 2.6, D / 4), segments=10, material="Metal")
    for dx in (-0.9, 0.9):
        rbox(m, "Telhado", ROOF_BOX, (0.3, 1.4, 0.3), at((W / 4 + dx, H + 0.8, D / 4)), material="Metal")
    sw = W * 0.45
    sy = H + 2.6
    rbox(m, "Faixa", NEON_A, (sw, 3.2, 0.3), at((W / 6, sy, -D / 2 + 2.5)), material="Neon")
    frame_loop(m, "Laje", SLAB, Matrix.Translation((W / 6, sy, -D / 2 + 2.5)), sw / 2 + 0.1, 1.7, 0.5, 0.22, 0.22,
               segments=5)
    for dx in (-sw / 3, sw / 3):
        rbox(m, "Laje", SLAB, (0.35, 1.2, 0.35), at((W / 6 + dx, H + 0.6, -D / 2 + 2.5)))
    m.pivot()
    return m


def torre_horizonte():
    """Torre escura do horizonte da Cidade Neon (fica a 300+ studs): miolo aceso, lajes simples, colunas nas quinas,
    coroa com a faixa de neon em volta e antena."""
    name = "TorreHorizonte"
    W, H, D = buildings.MODELS[name]["body"]
    m = lp.Model(name, limit=BUILDING_TRIS, view=VIEW_TOWER, sharp=math.radians(35))
    base, crown = 5.0, 4.0
    rbox(m, "Parede", lp.rgb(36, 34, 52), (W, base, D), at((0, base / 2, 0)))
    rbox(m, "Janela", LIT, (W - 1.0, H - base - crown + 0.2, D - 1.0), at((0, (base + H - crown) / 2, 0)), material="Neon")
    n = 7
    for k in range(1, n):
        plate(m, "Laje", SLAB, W + 0.6, D + 0.6, base + k * (H - base - crown) / n, 1.2, 1.5, steps=1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cylinder("Parede", lp.rgb(36, 34, 52), H - base - crown, 1.0, pos=(sx * (W / 2 - 0.6), (base + H - crown) / 2,
                                                                              sz * (D / 2 - 0.6)), segments=6)
    rbox(m, "Parede", lp.rgb(36, 34, 52), (W + 0.4, crown, D + 0.4), at((0, H - crown / 2, 0)))
    ring(m, "Faixa", NEON_A, W + 0.7, D + 0.7, H - crown / 2, 1.2, 0.45, material="Neon", segments=4)
    ring(m, "Faixa", NEON_A, W + 0.7, D + 0.7, base + (H - base - crown) * 0.5, 1.2, 0.4, material="Neon", segments=4)
    rbox(m, "Telhado", ROOF_BOX, (W * 0.5, 4.0, D * 0.5), at((0, H + 2.0, 0)), material="Metal")
    antenna(m, W * 0.15, H + 4.0, 0.0, 9.0, r=0.3)
    m.pivot()
    return m


STEEL = lp.rgb(134, 152, 186)  # o corpo das torres de vidro do skyline
SKY_GLASS = lp.rgb(170, 215, 245)  # as faixas de vidro
CROWN = lp.rgb(96, 110, 140)  # a coroa de metal


def glass_tier(m, w, d, y0, y1, fins, plates):
    """Um bloco da torre de vidro: miolo de vidro de cantos redondos, aletas verticais e lajes."""
    out = lp.rounded_outline([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], 1.6, steps=2)
    add(m, "Janela", SKY_GLASS, lp.shape_prism, at((0, (y0 + y1) / 2, 0)), outline=out, depth=y1 - y0, plane="XZ")
    for k in range(1, fins + 1):
        u = -w / 2 + k * w / (fins + 1)
        for s in (-1, 1):
            rbox(m, "Parede", STEEL, (0.7, y1 - y0, 0.8), at((u, (y0 + y1) / 2, s * (d / 2 + 0.2))))
            rbox(m, "Parede", STEEL, (0.8, y1 - y0, 0.7), at((s * (w / 2 + 0.2), (y0 + y1) / 2, u)))
    for k in range(1, plates + 1):
        plate(m, "Parede", STEEL, w + 0.8, d + 0.8, y0 + k * (y1 - y0) / (plates + 1), 0.8, 1.8, steps=1)


def predio_financeiro(name):
    """Torre de vidro do Centro Financeiro (horizonte): em degraus (cada bloco mais estreito), aletas, lajes, coroa de
    metal e antena (a alta tem uma agulha)."""
    W, H, D = buildings.MODELS[name]["body"]
    m = lp.Model(name, limit=BUILDING_TRIS, view=VIEW_TOWER, sharp=math.radians(35))
    rbox(m, "Parede", STEEL, (W, 8.0, D), at((0, 4.0, 0)), bevel=0.4)
    rbox(m, "Entrada", lp.rgb(70, 90, 120), (W * 0.5, 5.0, 0.3), at((0, 2.6, -D / 2 - 0.05)))
    if name == "PredioFinanceiro1":
        tiers = [(W - 1.0, D - 1.0, 8.0, 80.0, 3, 5), (W - 6.0, D - 6.0, 80.0, H - 5.0, 2, 1)]
    else:
        tiers = [(W - 1.0, D - 1.0, 8.0, 100.0, 3, 6), (W - 5.0, D - 5.0, 100.0, 132.0, 2, 1),
                 (W - 9.0, D - 9.0, 132.0, H - 5.0, 1, 1)]
    for w, d, y0, y1, fins, plates in tiers:
        plate(m, "Parede", STEEL, w + 1.2, d + 1.2, y0, 1.0, 2.0, steps=1)
        glass_tier(m, w, d, y0, y1, fins, plates)
    w, d = tiers[-1][0], tiers[-1][1]
    rbox(m, "Telhado", CROWN, (w + 0.6, 5.0, d + 0.6), at((0, H - 2.5, 0)), bevel=0.4, material="Metal")
    if name == "PredioFinanceiro1":
        antenna(m, w * 0.25, H, d * 0.2, 10.0, r=0.35, color=CROWN)
        antenna(m, -w * 0.25, H, -d * 0.2, 6.0, r=0.3, color=CROWN)
    else:
        m.cylinder("Telhado", CROWN, 18.0, 1.2, radius2=0.15, pos=(0, H + 9.0, 0), segments=8,
                   material="Metal")
        add(m, "Luz", RED_LIGHT, lp.shape_blob, at((0, H + 18.3, 0)), radius=0.6, subdivisions=1, material="Neon")
    m.pivot()
    return m


def build():
    return [casinha1(), casinha2(), casinha3(), mansao(), predio_neon("PredioNeon1"), predio_neon("PredioNeon2"),
            predio_financeiro("PredioFinanceiro1"), predio_financeiro("PredioFinanceiro2"), torre_horizonte()]


if __name__ == "__main__":
    lp.run(build)
