"""Bases em 3D por completo (fase 3, Task 27; spec A.9 item 2, A.10 "Bases: linhas pintadas" e a esteira da parte D).

Os modelos que o PlotBuilder troca na hora (cada um no frame onde o PlotBuilder monta a peça em blocos dele, que fica no
jogo colidindo, quase invisível, ou invisível; as peças em blocos e as medidas do Config.PlotLook vêm do Lune pelo
baselayout.luau, o PlotBuilder de verdade) e o modelo das linhas pintadas (uma âncora do gerador, medidas em
builder/bases.py):
  Cerca1     a cerca de madeira: estacas de ponta, ripas e o portão de tábuas com o cadeado (frame do terreno: o centro, no
             chão; +Z = a frente, o portão);
  Cerca2     o alambrado: postes de cano (um a cada dois dos postes em blocos), os canos em cima, no meio e embaixo, a tela
             (Tela: o PlotBuilder deixa translúcida) e o portão de cano com tela;
  Cerca3     o muro de tijolo: o muro embrulha as caixas do muro em blocos (0,05 para fora e para dentro), a capa, os pilares,
             os pilares do portão com a faixa dourada e o lampião, e o portão de grade com as lanças douradas;
             nas três, as folhas do portão e o cadeado (Portao) ficam numa MeshPart só delas: o PlotBuilder põe na peça Gate
             (o Invasion apaga e acende junto ao abrir);
  Farm       a máquina de dinheiro (frame da máquina: no chão, a frente +X, para o caminho): o corpo, o capô redondo, a janela
             de luz verde, o Rolo que gira (Spin) e a Nota que sai da fenda para a bandeja (Print), as notas, a engrenagem,
             os botões e a chaminé; o Rolo e a Nota no ponto e no eixo do Config.PlotLook.Machine.Moving;
  Esteira    a esteira de velocidade (frame da âncora Treadmill; a lona corre no X, o painel no -X): o tapete, a base
             cromada, a lona escura com frisos, os trilhos, as faixas de neon azul (Faixa), o rolo de trás, a torre do painel
             com o capô do motor e o raio dourado, a cabeça do painel com a tela (Tela) e as alças com os punhos; em cima da
             lona, do meio para trás, nada (lugar de correr) e em cima do painel o lugar da placa da esteira (parte D);
  LinhasBase a faixa pintada em volta da base, de cantos redondos, aberta no caminho do portão, no frame da âncora (o chão
             das camadas finas em y = 0), plana no lado de cima das faixas em blocos: o miolo (Linha, a âncora repinta na
             cor da base) e as duas bordas brancas (Borda);
  Quintal2   o chão arrumado de cada base (frame do terreno, medidas no bases.YARD): o piso claro da máquina de dinheiro e o tapete
             redondo da mesa do plano, com a beirada na cor da base (Cor, a âncora repinta), as pedras até o caminho, os canteiros da
             frente, as lampadinhas, o cantinho dos caixotes e dos sacos de dinheiro e a mesa: um carretel de cabo com o mapa do golpe,
             a lanterna e o maço de notas em cima, e três caixotes para sentar. (O Quintal de antes tinha o tapete da esteira e os halteres:
             ela foi para o lado de fora. Ele segue no grupo enquanto o jogo no ar usa.)
  PalcoEsteira  o palco redondo da esteira, do lado de fora do muro (bases.STAGE; frame do terreno, a origem no meio dele, no chão): a
             porta de um cofre deitada na grama. O anel de fora é da cor da base (Cor), com os pinos de aço da porta para fora e uma
             lâmpada entre um e outro; o degrau de cima tem uma fita de luz em volta (Lampada, acende de noite), e o tampo escuro leva as
             marcas de um velocímetro, que ficam vermelhas do lado da frente da esteira; no meio, o volante do cofre, que só aparece quando
             o terreno está sem dono.
Tudo enxuto (bases.TRIS): as bases contam 7 vezes nas vistas (R-A16c).

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Bases"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

import bases  # noqa: E402

GROW = 0.05  # o muro do modelo embrulha o muro em blocos por tanto

WHITE = lp.rgb(250, 250, 248)
GOLD = lp.rgb(255, 200, 61)
GOLD_DARK = lp.rgb(214, 150, 36)
INK = lp.rgb(34, 36, 44)
CHROME = lp.rgb(226, 232, 240)
RED = lp.rgb(226, 58, 52)
GREEN_NEON = lp.rgb(40, 230, 100)
BILL = lp.rgb(96, 170, 86)
BILL_DARK = lp.rgb(70, 136, 66)
BAND = lp.rgb(246, 240, 214)
BLUE_NEON = lp.rgb(60, 190, 255)
MAT = lp.rgb(60, 66, 76)
NEON = dict(material="Neon")
METAL = dict(material="Metal")


# ---------------------------------------------------------------------------
# as peças em blocos do PlotBuilder (pelo Lune)
# ---------------------------------------------------------------------------

_LAYOUT = None


def layout():
    """O JSON do baselayout.luau (as medidas do Config.PlotLook e as peças em blocos de cada coisa, no frame dela)."""
    global _LAYOUT
    if _LAYOUT is None:
        lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "baselayout.json")
            subprocess.run([lune, "run", os.path.join(HERE, "baselayout.luau"), ROOT, out], check=True, capture_output=True)
            with open(out, encoding="utf-8") as f:
                _LAYOUT = json.load(f)
    return _LAYOUT


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def block_matrix(b):
    """A matriz (posição e giro) de uma peça em blocos."""
    r, p = b["rot"], b["pos"]
    return Matrix(((r[0], r[1], r[2], p[0]), (r[3], r[4], r[5], p[1]), (r[6], r[7], r[8], p[2]), (0.0, 0.0, 0.0, 1.0)))


def rgb_of(b):
    return lp.rgb(*b["color"])


def blocks(rows, *names):
    return [b for b in rows if b["name"] in names]


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel)


# ---------------------------------------------------------------------------
# formas enxutas (sem as faces que ninguém vê)
# ---------------------------------------------------------------------------

def shape_post(bm, w, d, h, tip=0.0):
    """Poste de seção w x d do pé (y = 0) até h, sem o fundo (fica no chão), com a ponta em pirâmide de altura tip (0: topo
    reto): 10 ou 12 triângulos."""
    corners = ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))
    low = [bm.verts.new((x, 0.0, z)) for x, z in corners]
    high = [bm.verts.new((x, h, z)) for x, z in corners]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((low[i], low[j], high[j], high[i]))
    if tip > 0:
        apex = bm.verts.new((0.0, h + tip, 0.0))
        for i in range(4):
            bm.faces.new((high[i], high[(i + 1) % 4], apex))
    else:
        bm.faces.new(high)


def shape_bar(bm, size):
    """Barra (ripa, cano quadrado) de tamanho size no eixo X, sem as pontas (encostam nos postes): 8 triângulos."""
    sx, sy, sz = size
    corners = ((-sy / 2, -sz / 2), (sy / 2, -sz / 2), (sy / 2, sz / 2), (-sy / 2, sz / 2))
    a = [bm.verts.new((-sx / 2, y, z)) for y, z in corners]
    b = [bm.verts.new((sx / 2, y, z)) for y, z in corners]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((a[i], a[j], b[j], b[i]))


def shape_pole(bm, r, h, segments=6):
    """Poste redondo do pé (y = 0) até h, sem o fundo, com a tampa de cima."""
    low = [bm.verts.new((r * math.cos(2 * math.pi * k / segments), 0.0, r * math.sin(2 * math.pi * k / segments))) for k in range(segments)]
    high = [bm.verts.new((v.co.x, h, v.co.z)) for v in low]
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((low[k], low[k2], high[k2], high[k]))
    bm.faces.new(high)


def shape_pipe(bm, length, r, segments=6):
    """Cano no eixo X, sem as pontas (encostam em poste): 2 x segments triângulos."""
    rings = []
    for x in (-length / 2, length / 2):
        rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments)))
                      for k in range(segments)])
    a, b = rings
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((a[k], a[k2], b[k2], b[k]))


def add_lane(m, label, color, path, a, b, y):
    """Uma faixa plana (só o lado de cima, em y) ao longo de path [(u, w, nu, nw)] (a linha do meio e a normal para fora),
    de ponto + normal * a até ponto + normal * b. Como o Model.add, mas sem recalcular as normais (numa forma plana e aberta
    o recalc do Blender pode virar tudo para baixo): cada quadra sai com a normal para cima."""
    tmp = bmesh.new()
    rows = [(tmp.verts.new((u + nu * a, y, w + nw * a)), tmp.verts.new((u + nu * b, y, w + nw * b))) for u, w, nu, nw in path]
    for (p0, q0), (p1, q1) in zip(rows, rows[1:]):
        f = tmp.faces.new((p0, p1, q1, q0))
        f.normal_update()
        if f.normal.y < 0:
            f.normal_flip()
    key = (lp.hexcolor(color), "") + ((label,) if label in m.own else ())
    group = m.groups.get(key)
    if group is None:
        group = {"label": label, "labels": set(), "color": color, "material": "", "bm": bmesh.new()}
        m.groups[key] = group
    group["labels"].add(label)
    mesh = bpy.data.meshes.new("tmp")
    tmp.to_mesh(mesh)
    tmp.free()
    group["bm"].from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def draw(m, label, color, b, kind="box", material="", grow=0.0, tip=0.0, segments=6):
    """Uma peça em blocos (b) redesenhada: box (fechada), post (sem o fundo, com ponta), bar (sem as pontas), pole (redondo,
    sem o fundo), pipe (cilindro do Roblox: no X local, sem as pontas), rod (cilindro fechado no X local), ball."""
    sx, sy, sz = (s + 2 * grow for s in b["size"])
    M = block_matrix(b)
    if kind == "box":
        m.add(label, color, lp.shape_box, M, material, size=(sx, sy, sz))
    elif kind == "post":
        m.add(label, color, shape_post, M @ Matrix.Translation((0, -sy / 2, 0)), material, w=sx, d=sz, h=sy, tip=tip)
    elif kind == "bar":
        m.add(label, color, shape_bar, M, material, size=(sx, sy, sz))
    elif kind == "pole":
        m.add(label, color, shape_pole, M @ Matrix.Rotation(math.radians(-90), 4, "Z") @ Matrix.Translation((0, -sx / 2, 0)),
              material, r=sy / 2, h=sx, segments=segments)
    elif kind == "pipe":
        m.add(label, color, shape_pipe, M, material, length=sx, r=sy / 2, segments=segments)
    elif kind == "rod":
        m.add(label, color, lp.shape_cylinder, M, material, length=sx, radius=sy / 2, axis="X", segments=segments)
    elif kind == "ball":
        m.add(label, color, lp.shape_sphere, M, material, radius=sx / 2, segments=segments, rings=4)
    else:
        raise ValueError(kind)


def fence_model(level):
    m = lp.Model(f"Cerca{level}", limit=bases.TRIS[f"Cerca{level}"], view=(0.85, 0.45, 1.1))
    m.separate("Portao")
    return m


def padlock(m, gate):
    """O cadeado do portão (Portao: some junto com as folhas)."""
    for b in gate:
        if b["name"] in ("Hasp", "Padlock"):
            draw(m, "Portao", rgb_of(b), b, "box", **METAL)
        elif b["name"] == "Shackle":
            draw(m, "Portao", rgb_of(b), b, "rod", segments=6, **METAL)


# ---------------------------------------------------------------------------
# cercas
# ---------------------------------------------------------------------------

def cerca1(f):
    """Cerca de madeira: cada estaca com a ponta, as ripas e o portão de tábuas (estacas e travessas) com o cadeado."""
    m = fence_model(1)
    for b in f["blocks"]:
        if b["name"] == "Post":
            draw(m, "Poste", rgb_of(b), b, "post", tip=0.32)
        elif b["name"] == "GatePost":
            draw(m, "Poste", rgb_of(b), b, "post", tip=0.45)
        elif b["name"] == "Rail":
            # a ripa corre no maior lado do bloco
            draw(m, "Ripa", rgb_of(b), _along_x(b), "bar")
    for b in f["gate"]:
        if b["name"] in ("Stile", "GateRail"):
            draw(m, "Portao", rgb_of(b), b, "box")
        elif b["name"] == "Picket":
            draw(m, "Portao", rgb_of(b), b, "post", tip=0.3)
    padlock(m, f["gate"])
    m.pivot()
    return m


def _along_x(b):
    """A mesma peça com o X local no maior lado no chão (as ripas e canos em blocos ficam alinhados ao terreno: as que
    correm no Z giram 90 graus)."""
    sx, sy, sz = b["size"]
    if sz <= sx:
        return b
    r = b["rot"]
    # gira o frame da peça 90 graus em Y: X local vira o antigo Z
    cols = [(r[0], r[3], r[6]), (r[1], r[4], r[7]), (r[2], r[5], r[8])]
    x, y, z = cols[2], cols[1], tuple(-c for c in cols[0])
    rot = [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]
    return {**b, "rot": rot, "size": [sz, sy, sx]}


def _keep_every_other(posts):
    """Os postes do alambrado no modelo: um sim, um não em cada linha do cercado (as pontas sempre)."""
    lines = {}
    for b in posts:
        x, _, z = b["pos"]
        if abs(abs(x) - 29.5) < 0.1:
            key, along = ("side", math.copysign(1, x)), z
        elif z < 0:
            key, along = ("back", 0), x
        else:
            key, along = ("front", math.copysign(1, x)), x
        lines.setdefault(key, []).append((along, b))
    kept = []
    for items in lines.values():
        items.sort(key=lambda t: t[0])
        for k, (_, b) in enumerate(items):
            if k % 2 == 0 or k == len(items) - 1:
                kept.append(b)
    return kept


def cerca2(f):
    """Alambrado: postes de cano (um a cada dois), os canos, a tela (Tela) e o portão de cano com tela e o cadeado."""
    m = fence_model(2)
    mesh = f["blocks"]
    for b in _keep_every_other(blocks(mesh, "Post")):
        draw(m, "Poste", rgb_of(b), b, "pole", segments=6, **METAL)
    for b in mesh:
        if b["name"] == "Pipe":
            draw(m, "Cano", rgb_of(b), b, "pipe", segments=6, **METAL)
        elif b["name"] == "Mesh":
            draw(m, "Tela", rgb_of(b), b, "box", material="DiamondPlate")
        elif b["name"] == "GatePost":
            draw(m, "Poste", rgb_of(b), b, "pole", segments=6, **METAL)
        elif b["name"] == "GatePostCap":
            draw(m, "Poste", rgb_of(b), b, "ball", segments=6, **METAL)
    for b in f["gate"]:
        if b["name"] == "Stile":
            draw(m, "Portao", rgb_of(b), b, "pipe", segments=6, **METAL)
        elif b["name"] == "GateRail":
            draw(m, "Portao", rgb_of(b), b, "pipe", segments=6, **METAL)
        elif b["name"] == "GateMesh":
            draw(m, "Portao", rgb_of(b), b, "box", material="DiamondPlate")
    padlock(m, f["gate"])
    m.pivot()
    return m


def cerca3(f):
    """Muro de tijolo: o muro embrulhando as caixas em blocos (que ficam quase invisíveis, colidindo), a capa, os pilares
    com a tampa, os pilares do portão com a faixa dourada, a tampa e o lampião, e o portão de grade com as lanças."""
    m = fence_model(3)
    look = layout()["look"]["Fence"][2]
    wall = f["blocks"]
    for b in wall:
        name = b["name"]
        if name in ("FenceL", "FenceR"):
            draw(m, "Muro", lp.rgb(*look["Color"]), b, "box", grow=GROW, material="Brick")
        elif name in ("FenceBack", "FenceFrontL", "FenceFrontR"):
            # as pontas ficam dentro do muro do lado (sem faces no mesmo plano); a do portão cresce também
            x0, x1 = b["pos"][0] - b["size"][0] / 2, b["pos"][0] + b["size"][0] / 2
            gx = 0.0 if name == "FenceBack" else GROW
            lo = x0 - (gx if x0 > -29 else 0.0)
            hi = x1 + (gx if x1 < 29 else 0.0)
            sy, sz = b["size"][1], b["size"][2] + 2 * GROW
            rbox(m, "Muro", lp.rgb(*look["Color"]), (hi - lo, sy + GROW, sz), ((lo + hi) / 2, b["pos"][1] + GROW / 2, b["pos"][2]),
                 material="Brick")
        elif name == "Coping":
            draw(m, "Capa", rgb_of(b), b, "box")
        elif name in ("Pillar", "GatePillar"):
            draw(m, "Coluna", rgb_of(b), b, "post", material="Brick")
        elif name in ("PillarCap", "GatePillarCap"):
            draw(m, "Capa", rgb_of(b), b, "box")
        elif name == "GateBand":
            draw(m, "Faixa", rgb_of(b), b, "box", **METAL)
        elif name == "GateLamp":
            draw(m, "Lampiao", rgb_of(b), b, "ball", segments=6, **NEON)
    for b in f["gate"]:
        if b["name"] in ("Stile", "GateRail", "Bar"):
            draw(m, "Portao", rgb_of(b), b, "box", **METAL)
        elif b["name"] == "Spear":
            r = b["size"][0] / 2
            m.add("Portao", rgb_of(b), lp.shape_cylinder, block_matrix(b) @ Matrix.Translation((0, r * 0.3, 0)), "Metal",
                  length=r * 2.4, radius=r * 0.9, radius2=0.0, segments=4)
    padlock(m, f["gate"])
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# máquina de dinheiro
# ---------------------------------------------------------------------------

def farm():
    """A máquina de dinheiro (frame da máquina, a frente +X): no lugar da máquina em blocos (Base e Body ficam colidindo)."""
    data = layout()
    look = data["look"]["Machine"]
    rows = data["machine"]["blocks"]
    m = lp.Model("Farm", limit=bases.TRIS["Farm"], view=(1.3, 0.7, 0.9))
    for label, mv in look["Moving"].items():
        m.spin(label, mv["Point"], mv["Axis"])
    body = lp.rgb(*look["BodyColor"])
    base = blocks(rows, "Base")[0]
    draw(m, "Base", lp.rgb(*look["Base"]), base, "box", grow=GROW)
    b = blocks(rows, "Body")[0]
    (bx, by, bz), (sx, sy, sz) = b["pos"], b["size"]
    rbox(m, "Corpo", body, (sx + 2 * GROW, sy + 0.05, sz + 2 * GROW), (bx, by + 0.025, bz), bevel=0.12, **METAL)
    top = by + sy / 2
    # o capô redondo (meio cilindro em cima do corpo), o friso dourado e a janela de luz verde na frente do capô
    m.cylinder("Capo", lp.rgb(76, 82, 98), sz - 0.2, sx / 2, pos=(bx, top, bz), axis="Z", segments=10, **METAL)
    rbox(m, "Friso", GOLD, (sx + 0.2, 0.22, sz + 0.2), (bx, top - 0.2, bz), **METAL)
    rbox(m, "Luz", GREEN_NEON, (0.1, 0.36, sz - 1.0), (bx + sx / 2 * 0.72, top + sx / 2 * 0.7, bz), rot=(0, 0, 45), **NEON)
    # o Rolo (o tambor verde com 2 frisos dourados, gira no eixo dele) e a fenda de onde a Nota sai
    rolo = look["Moving"]["Rolo"]
    (rx, ry, rz), length = rolo["Point"], sz - 1.1
    m.cylinder("Rolo", lp.rgb(46, 158, 90), length, 0.3, pos=(rx, ry, rz), axis="Z", segments=8)
    for k in range(2):
        a = math.pi * k
        rbox(m, "Rolo", GOLD, (0.12, 0.12, length + 0.1), (rx + 0.28 * math.cos(a), ry + 0.28 * math.sin(a), rz), **METAL)
    nota = look["Moving"]["Nota"]
    (nx, ny, nz), (ax, ay, _) = nota["Point"], nota["Axis"]
    tilt = math.degrees(math.atan2(ay, ax))
    rbox(m, "Fenda", INK, (0.06, 0.16, length + 0.1), (bx + sx / 2 + GROW + 0.02, ny, nz))
    # a Nota: a nota saindo (metade ainda dentro da fenda), ao longo do eixo, com a faixa de papel
    center = (nx + ax * 0.3, ny + ay * 0.3, nz)
    rbox(m, "Nota", BILL, (1.0, 0.05, 1.5), center, rot=(0, 0, tilt))
    rbox(m, "Nota", BAND, (0.2, 0.07, 1.54), center, rot=(0, 0, tilt))
    # a bandeja dourada e os maços de notas em cima (o lugar dos Bills e da BillBand em blocos)
    tray = blocks(rows, "Tray")[0]
    draw(m, "Bandeja", GOLD, tray, "box", **METAL)
    for bl in blocks(rows, "Bills"):
        draw(m, "Notas", BILL_DARK, bl, "box")
    band = blocks(rows, "BillBand")[0]
    draw(m, "Notas", BAND, band, "box", grow=0.02)
    # a engrenagem dourada do lado, os botões (verde e vermelho) e a chaminé
    gear = blocks(rows, "Gear")[0]
    gx, gy, gz = gear["pos"]
    m.cylinder("Engrenagem", GOLD_DARK, 0.2, 0.8, pos=(gx, gy, gz), axis="Z", segments=6, **METAL)
    for k, color in enumerate((GREEN_NEON, RED)):
        btn = blocks(rows, "Button")[k]
        draw(m, "Botao", color, btn, "box", **NEON)
    pipe = blocks(rows, "Pipe")[0]
    px, py, pz = pipe["pos"]
    m.add("Chamine", lp.rgb(64, 68, 80), shape_pole, at((px, top + 0.3, pz)), r=0.24, h=py + pipe["size"][0] / 2 + 0.45 - top - 0.3,
          segments=6)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# esteira
# ---------------------------------------------------------------------------

def esteira():
    """A esteira de velocidade no lugar da lona e do painel em blocos (que ficam colidindo, quase invisíveis)."""
    data = layout()
    T = data["look"]["Treadmill"]
    belt, con = T["Belt"], T["Console"]
    x0, x1, half, top = belt["X0"], belt["X1"], belt["Half"], belt["Top"]
    m = lp.Model("Esteira", limit=bases.TRIS["Esteira"], view=(0.9, 0.55, 1.2))
    frame = lp.rgb(*T["Colors"]["Frame"])
    # o tapete de borracha embaixo, a base cromada e a lona escura com 3 frisos claros
    rbox(m, "Tapete", MAT, (x1 - con["X0"] + 1.2, 0.07, 2 * half + 1.2), ((x1 + con["X0"]) / 2, -0.035, 0))
    rbox(m, "Quadro", frame, (x1 - x0 + 0.1, 0.87, 2 * half + 0.1), ((x0 + x1) / 2, (0.72 - 0.15) / 2, 0), bevel=0.1, **METAL)
    lona_x0, lona_x1 = x0 + 0.1, x1 - 0.3
    rbox(m, "Lona", lp.rgb(*T["Colors"]["Belt"]), (lona_x1 - lona_x0, 0.14, 2 * half - 0.9), ((lona_x0 + lona_x1) / 2, top - 0.03, 0))
    for k in range(3):
        x = lona_x0 + (lona_x1 - lona_x0) * (k + 1) / 4
        rbox(m, "Lona", lp.rgb(70, 74, 88), (0.18, 0.012, 2 * half - 0.95), (x, top + 0.046, 0))
    # os trilhos dos lados, as faixas de neon azul (Faixa) e o rolo de trás
    for s in (-1, 1):
        rbox(m, "Quadro", frame, (x1 - x0 - 0.1, 0.22, 0.5), ((x0 + x1) / 2, top + 0.01, s * (half - 0.2)), **METAL)
        rbox(m, "Faixa", BLUE_NEON, (x1 - x0 - 0.4, 0.2, 0.06), ((x0 + x1) / 2, 0.36, s * (half + 0.08)), **NEON)
    m.cylinder("Quadro", CHROME, 2 * half + 0.1, 0.36, pos=(x1 - 0.05, 0.36, 0), axis="Z", segments=6, **METAL)
    # a torre do painel: as colunas, o capô do motor (vermelho, com o raio dourado para o caminho) e a cabeça com a tela
    cx = (con["X0"] + x0) / 2
    for s in (-1, 1):
        rbox(m, "Quadro", frame, (0.5, con["Top"] - 0.6, 0.5), (cx, (con["Top"] - 0.6) / 2 + 0.3, s * (half - 0.3)), **METAL)
    rbox(m, "Capo", RED, (x0 - con["X0"] + 0.1, 1.9, 2 * half - 1.0), (cx, 0.8, 0), bevel=0.18, **METAL)
    bolt = [(0.1, 0.62), (0.42, 0.62), (0.12, 0.08), (0.36, 0.08), (-0.18, -0.66), (0.0, -0.12), (-0.24, -0.12)]
    m.prism("Raio", GOLD, bolt, 0.08, pos=(con["X0"] - 0.1, 0.85, 0), rot=(0, -90, 0), plane="XY", **METAL)
    head_x0, head_x1 = con["X0"] - 0.05, x0 + 0.35
    rbox(m, "Cabeca", lp.rgb(46, 50, 62), (head_x1 - head_x0, 1.1, 2 * half + 0.1), ((head_x0 + head_x1) / 2, con["Top"] - 0.5, 0),
         bevel=0.15, **METAL)
    rbox(m, "Ouro", GOLD, (head_x1 - head_x0 + 0.06, 0.12, 2 * half + 0.16), ((head_x0 + head_x1) / 2, con["Top"] - 1.02, 0), **METAL)
    rbox(m, "Tela", BLUE_NEON, (0.08, 0.62, 2.6), (head_x1 + 0.02, con["Top"] - 0.5, 0), rot=(0, 0, 18), **NEON)
    # as alças (do painel para trás, dos lados) com os punhos vermelhos
    for s in (-1, 1):
        hb = [b for b in data["treadmill"]["blocks"] if b["name"] == "Handle" and b["pos"][2] * s > 0][0]
        hx, hy, hz = hb["pos"]
        m.cylinder("Quadro", CHROME, hb["size"][0], 0.12, pos=(hx, hy, hz), axis="X", segments=6, **METAL)
        m.cylinder("Punho", RED, 0.7, 0.17, pos=(hx + hb["size"][0] / 2 - 0.35, hy, hz), axis="X", segments=6)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# linhas pintadas
# ---------------------------------------------------------------------------

def linhas():
    """A faixa pintada em volta da base (cantos redondos), aberta no caminho do portão, plana em y = thick (o lado de cima
    das faixas em blocos): o miolo na cor da base (Linha, a âncora repinta) e as duas bordas brancas (Borda: a faixa
    aparece em qualquer chão, até a verde no gramado)."""
    L = bases.LINES
    m = lp.Model("LinhasBase", limit=bases.TRIS["LinhasBase"], view=(0.5, 1.6, 0.7))
    m.separate("Linha")  # a âncora repinta só o miolo
    path, half, edge = bases.line_path(steps=4), L["width"] / 2, L["edge"]
    add_lane(m, "Linha", WHITE, path, -half, half, L["thick"])
    add_lane(m, "Borda", WHITE, path, half, half + edge, L["thick"])
    add_lane(m, "Borda", WHITE, path, -half - edge, -half, L["thick"])
    m.pivot()
    return m


CREAM, CREAM_DARK = lp.rgb(240, 226, 198), lp.rgb(222, 204, 170)
NAVY, NAVY_LIGHT = lp.rgb(58, 64, 108), lp.rgb(88, 96, 150)
CURB, SOIL = lp.rgb(236, 232, 222), lp.rgb(112, 76, 50)
WOOD, PLANK, SACK = lp.rgb(178, 116, 64), lp.rgb(228, 174, 108), lp.rgb(214, 176, 118)
BULB = lp.rgb(255, 226, 150)


def pad(m, label, color, u, w, su, sw, radius, top, thick=0.24, steps=3):
    box = [(u - su / 2, w - sw / 2), (u + su / 2, w - sw / 2), (u + su / 2, w + sw / 2), (u - su / 2, w + sw / 2)]
    m.prism(label, color, lp.rounded_outline(box, radius, steps=steps), thick, pos=(0, top - thick / 2, 0), plane="XZ")


def shape_shell(bm, profile, segments=40):
    """Torno sem as tampas: o perfil [(raio, y), ...] vai do chão, por fora, subindo e entrando; raio 0 no fim fecha o meio."""
    rings = []
    for r, y in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, y, 0.0))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segments), y, -r * math.sin(2 * math.pi * k / segments))) for k in range(segments)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            j = (k + 1) % segments
            bm.faces.new((a[k], a[j], b[0]) if len(b) == 1 else (a[k], a[j], b[j], b[k]))


def shape_ticks(bm, rows, y):
    """Riscos pintados num tampo: [(graus, raio de dentro, raio de fora, meia largura)], só a face de cima, na altura y."""
    for deg, r0, r1, half in rows:
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        corners = ((r0, half), (r0, -half), (r1, -half), (r1, half))
        face = bm.faces.new([bm.verts.new((r * c - t * s, y, r * s + t * c)) for r, t in corners])
        if face.normal.y < 0 or face.calc_center_median() is None:
            face.normal_flip()


def round_pad(m, label, color, u, w, radius, top, thick=0.24, segments=18):
    ring = [(u + radius * math.cos(2 * math.pi * k / segments), w + radius * math.sin(2 * math.pi * k / segments)) for k in range(segments)]
    m.prism(label, color, ring, thick, pos=(0, top - thick / 2, 0), plane="XZ")


STEEL, STEEL_LIGHT = lp.rgb(58, 62, 80), lp.rgb(96, 102, 126)
GLOW = lp.rgb(255, 214, 120)
LENS = lp.rgb(255, 247, 222)  # a lente do holofote: vidro claro de dia, acesa de noite (swap.NIGHT_BOARDS)
PAPER = lp.rgb(250, 238, 206)


def spot(m, deg, r, y, look):
    """Um holofote do palco, em pé no aro, na direção `deg`: o pezinho e o garfo de ferro, a caixa escura, o aro dourado e a lente, que olha
    para `look` e um pouco para cima (da praça ela aparece quase de frente, e a luz cai na grama em volta)."""
    M = lp.place((r * math.cos(math.radians(deg)), y, r * math.sin(math.radians(deg))), (0, -look, 0))
    m.add("Ferro", STEEL_LIGHT, lp.shape_box, M @ lp.place((0, 0.06, 0)), size=(0.56, 0.12, 1.3))
    for side in (-1, 1):
        m.add("Ferro", STEEL_LIGHT, lp.shape_box, M @ lp.place((0, 0.44, 0.59 * side)), size=(0.26, 0.76, 0.1))
    front = M @ lp.place((0, 0.74, 0), (0, 0, -62))  # o +Y daqui é o eixo da luz: 28 graus acima do chão
    back = M @ lp.place((0, 0.74, 0), (0, 0, 118))
    m.add("Caixa", INK, shape_shell, back, profile=[(0.5, -0.2), (0.36, 0.56), (0, 0.56)], segments=8)
    m.add("Ouro", GOLD, shape_shell, front, "Metal", profile=[(0.5, 0.14), (0.66, 0.22), (0.66, 0.5), (0.53, 0.5)], segments=8)
    m.add("Lampada", LENS, shape_shell, front, profile=[(0.53, 0.45), (0, 0.6)], segments=8)


def palco():
    """O palco da esteira (bases.STAGE): a porta de cofre deitada, com o velocímetro no tampo e os holofotes em volta."""
    S = bases.STAGE
    out, inner, step, top = S["radius"], S["inner"], S["step"], S["top"]
    m = lp.Model("PalcoEsteira", limit=bases.TRIS["PalcoEsteira"], view=(-0.35, 0.75, 1.1))
    m.separate("Cor")
    m.separate("Lampada")
    # o anel de fora na cor da base, a fita de luz no degrau e o tampo escuro
    # (a beirada branca separa a cor da base da grama, como na faixa pintada do chão)
    m.add("Marca", WHITE, shape_shell, None, profile=[(out, -0.05), (out, step - 0.08), (out - 0.1, step), (out - 0.34, step)], segments=36)
    m.add("Cor", WHITE, shape_shell, None, profile=[(out - 0.34, step), (inner, step)], segments=36)
    m.add("Fita", GLOW, shape_shell, None, "Neon", profile=[(inner, step), (inner, top - 0.1)], segments=36)
    m.add("Aco", STEEL, shape_shell, None, profile=[(inner, top - 0.1), (inner - 0.12, top), (0, top)], segments=36)
    m.add("Friso", STEEL_LIGHT, shape_shell, None, profile=[(inner - 0.55, top + 0.04), (inner - 0.85, top + 0.04)], segments=36)
    # as marcas do velocímetro: em volta da frente da esteira (o -X dela, girado S["yaw"]) elas passam do branco para o amarelo e o vermelho
    front = 180 - S["yaw"]
    ticks = {"white": [], "gold": [], "red": []}
    for k in range(36):
        deg = 10 * k
        off = abs((deg - front + 180) % 360 - 180)
        tone = "red" if off <= 40 else "gold" if off <= 75 else "white"
        long = k % 3 == 0
        ticks[tone].append((deg, inner - (2.35 if long else 1.85), inner - 1.15, 0.13 if long else 0.08))
    m.add("Marca", WHITE, shape_ticks, None, rows=ticks["white"], y=top + 0.04)
    m.add("MarcaAmarela", GOLD, shape_ticks, None, rows=ticks["gold"], y=top + 0.04)
    m.add("MarcaVermelha", RED, shape_ticks, None, rows=ticks["red"], y=top + 0.04)
    # os holofotes: dos dois lados, meio virados para a praça; a frente (o bico da esteira) e a subida, atrás, ficam livres
    for side in (-1, 1):
        for deg in S["spots"]:
            spot(m, front + side * deg, (out + inner) / 2 - 0.05, step, front + side * (deg - 30))
    # o volante do cofre, no meio (a esteira fica em cima dele)
    m.add("Cromo", CHROME, shape_shell, None, "Metal", profile=[(2.75, top), (2.75, top + 0.14), (2.25, top + 0.14), (2.25, top)], segments=16)
    for k in range(5):
        M = lp.place((0, 0, 0), (0, 72 * k, 0))
        m.add("Cromo", CHROME, lp.shape_box, M @ lp.place((1.35, top + 0.06, 0)), "Metal", size=(2.0, 0.12, 0.34))
    m.add("Cromo", CHROME, shape_shell, None, "Metal", profile=[(0.72, top), (0.72, top + 0.2), (0, top + 0.28)], segments=10)
    # as duas pedras que levam do caminho do portão (do lado -X do terreno) para a subida, atrás
    for x, z in S["stones"]:
        round_pad(m, "Piso", CREAM, x, z, 1.05, 0.14, thick=0.2, segments=8)
    m.pivot()
    return m


def table(m):
    """A mesa do plano: o carretel de cabo em pé, com o mapa do golpe em cima, e os caixotes de sentar."""
    u, w, rug = bases.YARD["table"]
    round_pad(m, "Cor", WHITE, u, w, rug, 0.17)
    round_pad(m, "Piso", CREAM, u, w, rug - 0.55, 0.21)
    for x, r in ((5.9, 0.95), (8.3, 0.8), (10.6, 0.9)):  # as pedras até o caminho
        round_pad(m, "Piso", CREAM, x, w - 0.5 + (0.5 if x == 8.3 else 0), r, 0.14, thick=0.2, segments=8)
    m.cylinder("Caixote", WOOD, 0.3, 2.0, pos=(u, 0.36, w), segments=14)
    m.cylinder("Caixote", WOOD, 1.9, 1.15, pos=(u, 1.4, w), segments=8)
    m.cylinder("Ripa", PLANK, 0.34, 2.45, pos=(u, 2.5, w), segments=16)
    # o mapa: o papel, a rua, dois prédios de brinquedo, o tracejado e o X vermelho
    M = lp.place((u, 2.67, w), (0, -14, 0))
    m.add("Papel", PAPER, lp.shape_box, M @ lp.place((0, 0.03, 0)), size=(3.5, 0.06, 2.4))
    m.add("Faixa", NAVY_LIGHT, lp.shape_box, M @ lp.place((0.1, 0.07, 0.35)), size=(3.1, 0.04, 0.42))
    m.add("Flor2", lp.rgb(255, 206, 60), lp.shape_box, M @ lp.place((-1.1, 0.26, -0.55)), size=(0.62, 0.42, 0.55))
    m.add("Flor", lp.rgb(255, 120, 176), lp.shape_box, M @ lp.place((-0.25, 0.36, -0.62)), size=(0.5, 0.62, 0.5))
    for k in range(3):
        m.add("Marca", RED, lp.shape_box, M @ lp.place((-0.75 + 0.55 * k, 0.1, 0.35 - 0.12 * k), (0, 12, 0)), size=(0.32, 0.04, 0.13))
    for turn in (45, -45):
        m.add("Marca", RED, lp.shape_box, M @ lp.place((1.1, 0.1, -0.35), (0, turn, 0)), size=(0.95, 0.05, 0.2))
    # a lanterna acesa e o maço de notas segurando as pontas do papel
    L = lp.place((u + 1.55, 2.86, w + 1.05), (0, 128, 0))
    m.add("Poste", INK, lp.shape_cylinder, L @ lp.place((0, 0, 0), (0, 0, 90)), length=1.0, radius=0.15, segments=6)
    m.add("Marca", RED, lp.shape_cylinder, L @ lp.place((0.62, 0, 0), (0, 0, 90)), length=0.36, radius=0.26, segments=6)
    m.add("Lampada", BULB, lp.shape_cylinder, L @ lp.place((0.83, 0, 0), (0, 0, 90)), "Neon", length=0.08, radius=0.21, segments=6)
    N = lp.place((u - 1.65, 2.83, w + 0.75), (0, 32, 0))
    m.add("Nota", BILL, lp.shape_box, N, size=(1.0, 0.32, 0.55))
    m.add("Papel", PAPER, lp.shape_box, N, size=(0.26, 0.35, 0.58))
    # os três caixotes de sentar
    for turn, s in ((205, 1.55), (330, 1.45), (88, 1.6)):
        x, z = u + 3.45 * math.cos(math.radians(turn)), w + 3.45 * math.sin(math.radians(turn))
        M = lp.place((x, 0.2 + s / 2, z), (0, -turn + 9, 0))
        m.add("Caixote", WOOD, lp.shape_box, M, size=(s * 0.94, s * 0.94, s * 0.94))
        m.add("Ripa", PLANK, lp.shape_box, M @ lp.place((0, s * 0.4, 0)), size=(s, s * 0.2, s))


OLD_BED = (-16.6, 29.9, 19.6, 2.9)  # o canteiro da esquerda, que saiu para dar lugar aos tesouros (os quintais de antes ainda o têm)


def quintal(treasure=False):
    """treasure: o piso dos tesouros no lugar do canteiro da esquerda e do cantinho dos caixotes (o Quintal4, do PostesVidro.py)."""
    from Natureza import flower, puff

    Y = bases.YARD
    m = lp.Model("Quintal2", limit=bases.TRIS["Quintal2"], view=(0.35, 1.0, 1.1))
    m.separate("Cor")
    # o piso da máquina: a beirada na cor da base, o miolo claro e as emendas das lajotas
    u, w, su, sw = Y["pads"]["FarmPad"]
    pad(m, "Cor", WHITE, u, w, su, sw, 2.2, 0.17)
    pad(m, "Piso", CREAM, u, w, su - 1.1, sw - 1.1, 1.7, 0.21)
    for k in range(1, 4):
        m.box("Emenda", CREAM_DARK, (0.16, 0.05, sw - 1.3), pos=(u - su / 2 + su * k / 4, 0.215, w))
        m.box("Emenda", CREAM_DARK, (su - 1.3, 0.05, 0.16), pos=(u, 0.215, w - sw / 2 + sw * k / 4))
    for u, w, su, sw in Y["links"]:
        pad(m, "Piso", CREAM, u, w, su, sw, 0.6, 0.14, thick=0.2, steps=2)
    table(m)
    # os canteiros da frente: a beirada redonda, a terra, os arbustos e as flores
    tones = (("Flor", lp.rgb(255, 120, 176)), ("Flor2", lp.rgb(255, 206, 60)), ("Flor3", WHITE))
    for side, (u, w, su, sw) in enumerate([OLD_BED] + Y["beds"]):
        if treasure and side == 0:
            continue
        box = [(u - su / 2, w - sw / 2), (u + su / 2, w - sw / 2), (u + su / 2, w + sw / 2), (u - su / 2, w + sw / 2)]
        rim = lp.rounded_outline([(a + math.copysign(0.3, u - a), b + math.copysign(0.3, w - b)) for a, b in box], 0.8, steps=1)
        m.loop("Beirada", CURB, [(a, 0.3, b) for a, b in rim], 0.3, normal=(0, 1, 0), segments=5)
        pad(m, "Terra", SOIL, u, w, su - 0.7, sw - 0.7, 0.6, 0.48, thick=0.3, steps=1)
        for k in range(3):
            at = u + (k - 1) * su * 0.39
            puff(m, 0, 1.05, (at, 1.2, w), scale=(1.2, 0.95, 1), seed=20 * side + k)
            puff(m, 2, 0.55, (at + 0.4, 1.9, w - 0.1), detail=0)
            if k < 2:
                mid = at + su * 0.195
                puff(m, 1, 0.5, (mid, 0.6, w), scale=(4.6, 0.75, 1.7), detail=0)
                for j in range(3):  # três flores por vão, a do meio mais alta
                    label, color = tones[(j + side) % 3]
                    flower(m, label, color, (mid + (j - 1) * 1.55, 1.3 if j == 1 else 1.08, w + (0.35 if j == 1 else -0.35)), 0.62,
                           tilt=(8 * (1 if j == 1 else -1), 20 * j, 8 * (1 - j)), round_=False)
    # as lampadinhas redondas do caminho
    for u, w in Y["lamps"]:
        m.cylinder("Poste", INK, 2.6, 0.16, pos=(u, 1.3, w), segments=6)
        m.cylinder("Ouro", GOLD, 0.2, 0.42, pos=(u, 2.62, w), segments=6, **METAL)
        m.sphere("Lampada", BULB, 0.55, pos=(u, 3.1, w), segments=8, rings=4, **NEON)
    if treasure:  # a beirada na cor da base, o miolo claro e as emendas, como o piso da máquina
        u, w, su, sw = Y["treasure"]
        pad(m, "Cor", WHITE, u, w, su, sw, 2.2, 0.17)
        pad(m, "Piso", CREAM, u, w, su - 1.1, sw - 1.1, 1.7, 0.21)
        for k in range(1, 4):
            m.box("Emenda", CREAM_DARK, (0.16, 0.05, sw - 1.3), pos=(u - su / 2 + su * k / 4, 0.215, w))
        for k in range(1, 3):
            m.box("Emenda", CREAM_DARK, (su - 1.3, 0.05, 0.16), pos=(u, 0.215, w - sw / 2 + sw * k / 3))
        u, w, su, sw = Y["step"]
        pad(m, "Piso", CREAM, u, w, su, sw, 0.6, 0.14, thick=0.2, steps=2)
        m.pivot()
        return m
    # o cantinho do lucro: caixotes e sacos de dinheiro, na frente da máquina
    for x, y, z, s, turn in ((-23.6, 0, 24.8, 2.6, 8), (-23.3, 2.6, 24.9, 1.9, -16)):
        M = lp.place((x, y + s / 2, z), (0, turn, 0))
        m.add("Caixote", WOOD, lp.shape_box, M, size=(s * 0.94, s * 0.94, s * 0.94))
        for sy in (-1, 1):
            m.add("Ripa", PLANK, lp.shape_box, M @ lp.place((0, sy * s * 0.41, 0)), size=(s, s * 0.18, s))
    for x, z, r in ((-20.6, 25.0, 1.15), (-19.0, 24.2, 0.9)):
        m.lathe("Saco", SACK, [(r * 0.8, 0.0), (r, r * 0.55), (r * 0.86, r * 1.15), (r * 0.34, r * 1.62), (r * 0.5, r * 2.0), (0.01, r * 1.95)], pos=(x, 0.02, z), segments=8)
        m.torus("Corda", GOLD_DARK, r * 0.36, r * 0.1, pos=(x, r * 1.64, z), segments=8, tube_segments=3)
    m.pivot()
    return m


def build():
    fences = {f["level"]: f for f in layout()["fences"]}
    return [cerca1(fences[1]), cerca2(fences[2]), cerca3(fences[3]), farm(), esteira(), linhas(), quintal(), palco()]


if __name__ == "__main__":
    lp.run(build)
