"""A casa por dentro, níveis 1 e 2 (art/blender/CasaDentroA.py), contra o contrato (Shared/HomeLayout.luau): o caminho da porta ao
cofre, a volta do cofre, a estante, os pedestais e a máquina de dinheiro livres; o palco na altura certa; o vão da porta aberto; nenhum buraco para o
vazio; as luzes e os móveis cheios dentro das regras; e, quando o HomeLayout traz as listas (Moves, Lights e Solids), iguais às daqui."""
import json
import math
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
LAYOUT = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "HomeLayout.luau")
LEVELS = {1: "CasaDentro1", 2: "CasaDentro2"}
TRIS = 20000  # por cenário, com o lado de fora
PARTS = 110  # cada peça é uma MeshPart: só um cenário aparece por vez
HEAD = 9.0  # até aqui o caminho fica livre: a cabeça do boneco e a câmera atrás dele
FLOOR = 0.3  # tapete, giz, soleira e o estrado da máquina: pisa em cima
MOVING = ("Gira_", "Balanca_")
LAMP = 1.6  # a lâmpada de verdade fica junto da peça acesa (Luz_) dela
MACHINE, MACHINE_H = (10.5, 26, -31, -16), 14.0  # a faixa da máquina de dinheiro (X, Z) e a altura dela (a maior tem 13)

READ = """
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
local layout = luau.load(fs.readFile(process.args[1]))()
layout.Globes = nil -- mistura nomes e número de casa (o JSON não aceita); quem confere os globos é o test_luminarias
fs.writeFile(process.args[2], serde.encode("json", layout))
"""


@pytest.fixture(scope="module")
def layout(tmp_path_factory):
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    tmp = tmp_path_factory.mktemp("casa")
    script, out = tmp / "ler.luau", tmp / "layout.json"
    script.write_text(READ, encoding="utf-8")
    subprocess.run([lune, "run", str(script), LAYOUT, str(out)], check=True, capture_output=True)
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


@pytest.fixture(scope="module")
def scenes():
    """{nível: [(rótulo, [triângulos])]} de cada cenário, como desenhado."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import CasaDentroA

    out = {}
    for m in CasaDentroA.build():
        level = next(n for n, name in LEVELS.items() if name == m.name)
        out[level] = [(g["label"], [[tuple(v.co) for v in f.verts] for f in g["bm"].faces]) for (_, g) in sorted(m.groups.items())
                      if g["label"] != "Pivot"]
    assert set(out) == set(LEVELS)
    return out


def cut(poly, box):
    """O pedaço do polígono dentro da caixa (x0, x1, y0, y1, z0, z1): os cantos dele, ou nada."""
    for axis in range(3):
        for edge, sign in ((box[2 * axis], 1), (box[2 * axis + 1], -1)):
            out = []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                da, db = sign * (a[axis] - edge), sign * (b[axis] - edge)
                if da >= 0:
                    out.append(a)
                if da > 0 > db or da < 0 < db:
                    t = da / (da - db)
                    out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
            poly = out
            if len(poly) < 3:
                return []
    return poly


def inside(scene, box, skip=()):
    """{rótulo: o canto mais fundo} do que entra na caixa (encostar na face, a menos de 0,02, não conta)."""
    e = 0.02
    small = (box[0] + e, box[1] - e, box[2] + e, box[3] - e, box[4] + e, box[5] - e)
    bad = {}
    for label, faces in scene:
        if label.startswith(tuple(skip) or ("\0",)):
            continue
        for face in faces:
            piece = cut(face, small)
            if piece and label not in bad:
                bad[label] = tuple(round(v, 2) for v in piece[0])
    return bad


@pytest.mark.parametrize("level", LEVELS)
def test_scene_weight(rows, level):
    row = rows.get(LEVELS[level])
    assert row, f"{LEVELS[level]} não está no models.json (rode o build_all.py CasaDentroA)"
    assert row["script"] == "CasaDentroA.py" and row["pivot"] is True
    assert row["triangles"] <= TRIS, row["triangles"]
    assert len(row["parts"]) <= PARTS, len(row["parts"])


@pytest.mark.parametrize("level", LEVELS)
def test_the_walking_strips_are_free(scenes, layout, level):
    """HomeLayout.Clear: do piso até a cabeça não entra nada, fora o palco (que é o chão da volta do cofre)."""
    stage = layout["Stage"]
    bad = {}
    for strip in layout["Clear"]:
        x0, x1, z0, z1 = strip["X0"], strip["X1"], strip["Z0"], strip["Z1"]
        if (x0, x1, z0, z1) == MACHINE:
            continue  # test_the_money_machine_has_room
        # antes do palco; o batente da porta tem 0,45 de grossura
        bad.update(inside(scenes[level], (x0, x1, FLOOR, HEAD, max(z0, stage["Z1"] + 0.3), min(z1, -0.45)), ("Frente_Porta",)))
        if z0 < stage["Z1"]:  # em cima dele e da beirada
            bad.update(inside(scenes[level], (x0, x1, stage["Top"] + 0.1, HEAD, z0, stage["Z1"] + 0.3), ("Frente_",)))
    assert bad == {}


@pytest.mark.parametrize("level", LEVELS)
def test_the_vault_the_piles_the_shelf_and_the_heroes_have_room(scenes, layout, level):
    """O cofre (3,2 x 3 x 2,4 vezes Scale), as pilhas de dinheiro, a estante (9,7 x 11,9) e os pedestais vêm de fora."""
    vault, top = layout["Vault"], layout["Stage"]["Top"]
    k = vault["Scale"]
    boxes = {"cofre": (vault["X"] - 1.6 * k, vault["X"] + 1.6 * k, top + 0.1, top + 3 * k, vault["Z"] - 1.2 * k, vault["Z"] + 1.2 * k)}
    for i, (x, z) in enumerate(layout["Piles"]):
        boxes[f"pilha {i + 1}"] = (x - 1.2, x + 1.2, top + 0.1, top + 3, z - 1.2, z + 1.2)
    shelf = layout["Shelf"]
    boxes["estante"] = (layout["Room"]["X0"] + 0.6, shelf["X"] + 1.6, FLOOR, 11.9, shelf["Z"] - 4.85, shelf["Z"] + 4.85)  # 0,6: o relevo da parede
    for i, (x, z) in enumerate(layout["Heroes"]["At"]):
        boxes[f"pedestal {i + 1}"] = (x - 1.5, x + 1.5, FLOOR, layout["Heroes"]["Top"] + 4, z - 1.5, z + 1.5)
    bad = {name: hit for name, box in boxes.items() if (hit := inside(scenes[level], box))}
    assert bad == {}


@pytest.mark.parametrize("level", LEVELS)
def test_the_money_machine_has_room(scenes, lists, layout, level):
    """A máquina de dinheiro mora na faixa da direita: do piso até 14 não entra nada (o tapete ou o estrado dela tem até 0,3), nem móvel cheio."""
    room, (x0, x1, z0, z1) = layout["Room"], MACHINE
    assert inside(scenes[level], (x0, room["X1"] - 1, 0.3, MACHINE_H, z0 + 0.35, z1)) == {}  # o relevo da parede do lado e do arco do fundo
    for box in lists["Solids"][level]:
        assert not (box[0] < x1 - 0.01 and x0 + 0.01 < box[1] and box[4] < z1 - 0.01 and z0 + 0.01 < box[5]), box


@pytest.mark.parametrize("level", LEVELS)
def test_the_door_is_open_all_the_way(scenes, layout, level):
    """O vão da porta (Door) e o tapete de quem entra (Enter; perto da porta se sai: Leave) ficam livres. O que é grosso na parede da porta se chama
    Frente_: some quando a câmera passa para trás dela, e aí nada da sala tapa a vista."""
    from mathutils import Vector

    w, h = layout["Door"]["W"] / 2, layout["Door"]["H"]
    assert inside(scenes[level], (-w + 0.05, w - 0.05, FLOOR, h - 0.05, layout["Enter"][1] - 2, -0.02), ("Frente_",)) == {}
    assert inside(scenes[level], (-w + 0.05, w - 0.05, FLOOR, h - 0.05, layout["Enter"][1] - 2, -0.7)) == {}  # a maçaneta
    tree, eye, bad = _tree(scenes[level], ("Frente_",)), Vector((0, 8.6, 7)), []
    for i in range(41):
        for j in range(20):  # até a ponta dos caibros, no alto
            goal = Vector((-20 + i, 0.5 + 0.85 * j, -1))
            way = (goal - eye).normalized()
            at = eye.copy()
            for _ in range(40):
                hit, normal, _, _ = tree.ray_cast(at, way)
                if hit is None or hit.z < -0.5:
                    break
                if normal.dot(way) < 0:
                    bad.append(tuple(round(v, 1) for v in hit))
                    break
                at = hit + way * 1e-3
    assert bad == [], bad[:8]


def _tree(scene, skip=()):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    points, faces = [], []
    for label, polys in scene:
        if label.startswith(tuple(skip) or ("\0",)):
            continue
        for poly in polys:
            faces.append(tuple(range(len(points), len(points) + len(poly))))
            points += [Vector(p) for p in poly]
    return BVHTree.FromPolygons(points, faces)


@pytest.mark.parametrize("level", LEVELS)
def test_the_stage_is_flat_and_at_the_right_height(scenes, layout, level):
    """De cima para baixo, em todo o palco se pisa em Top (mais ou menos 0,1): o servidor põe a colisão, o cofre e as pilhas ali."""
    from mathutils import Vector

    stage, tree = layout["Stage"], _tree(scenes[level])
    bad = []
    for i in range(19):
        for j in range(12):
            x = stage["X0"] + 0.3 + (stage["X1"] - stage["X0"] - 0.6) * i / 18
            z = stage["Z0"] + 0.3 + (stage["Z1"] - stage["Z0"] - 0.6) * j / 11
            if min(x - stage["X0"], stage["X1"] - x) < 1.0 and min(z - stage["Z0"], stage["Z1"] - z) < 1.0:
                continue  # o canto redondo
            hit = tree.ray_cast(Vector((x, stage["Top"] + 2.5, z)), Vector((0, -1, 0)))[0]
            if hit is None or abs(hit.y - stage["Top"]) > 0.1:
                bad.append((round(x, 1), round(z, 1), hit and round(hit.y, 2)))
    assert bad == []


@pytest.mark.parametrize("level", LEVELS)
def test_no_hole_to_the_void(scenes, layout, level):
    """De onde o jogador e a câmera ficam, todo olhar acaba numa face de frente (o Roblox não desenha as costas): parede, móvel ou
    o céu pintado lá fora. O salão fica 260 studs no ar: por um buraco se veria o mapa."""
    from mathutils import Vector

    tree = _tree(scenes[level])
    eyes = [(0, 7, -4), (0, 7, -16), (0, 7, -29), (-20, 7, -14), (-20, 7, -29), (20, 11, -8), (12, 9, -20), (8, 8, -34), (-8, 8, -34),
            (3, 13, -10), (-6, 15, -22)]
    room, bad, total = layout["Room"], [], 0
    golden = math.pi * (3 - math.sqrt(5))
    for eye in eyes:
        assert room["X0"] < eye[0] < room["X1"] and room["Z0"] < eye[2] < room["Z1"]
        for n in range(900):
            y = 1 - 2 * (n + 0.5) / 900
            r = math.sqrt(1 - y * y)
            way = Vector((r * math.cos(golden * n), y, r * math.sin(golden * n)))
            at, seen = Vector(eye), False
            for _ in range(60):  # atravessa as faces de costas, como a tela
                hit, normal, _, _ = tree.ray_cast(at, way)
                if hit is None:
                    break
                if normal.dot(way) < 0:
                    seen = True
                    break
                at = hit + way * 1e-3
            total += 1
            if not seen:
                bad.append((eye, tuple(round(v, 2) for v in way)))
    assert len(bad) <= total * 0.001, (len(bad), total, bad[:12])


@pytest.fixture(scope="module")
def lists():
    """As listas do script do cenário: {"Lights": {nível: linhas}, "Solids": {nível: caixas}}."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import CasaDentroA

    return {"Lights": CasaDentroA.LIGHTS, "Solids": {level: [row[1:] for row in boxes] for level, boxes in CasaDentroA.SOLIDS.items()}}


def same(a, b, slack=0.011):
    return len(a) == len(b) and all(len(p) == len(q) and all(abs(x - y) <= slack for x, y in zip(p, q)) for p, q in zip(a, b))


@pytest.mark.parametrize("level", LEVELS)
def test_what_moves(rows, layout, level):
    """Cada peça Gira_ e Balanca_ tem o ponto e o eixo no models.json, e o HomeLayout.Moves traz os mesmos."""
    row = rows[LEVELS[level]]
    drawn = {name: list(spin["point"]) + list(spin["axis"]) for name, spin in row["spin_axes"].items()}
    assert set(drawn) == {"_".join(p.split("_")[:2]) for p in row["parts"] if p.startswith(MOVING)}
    for name, spin in drawn.items():
        assert abs(math.hypot(*spin[3:]) - 1) <= 0.01, name
    moves = layout["Moves"][level - 1]
    assert set(moves) == set(drawn)
    for name, spin in moves.items():
        assert same([spin], [drawn[name]], 0.02), (name, spin, drawn[name])


@pytest.mark.parametrize("level", LEVELS)
def test_the_lights(lists, layout, level):
    room, lights = layout["Room"], lists["Lights"][level]
    assert 3 <= len(lights) <= 6
    for x, y, z, reach, bright, r, g, b in lights:
        assert room["X0"] < x < room["X1"] and 0 < y < room["H"] and room["Z0"] < z < room["Z1"]
        assert 8 <= reach <= 40 and 0 < bright <= 3 and all(0 <= c <= 255 for c in (r, g, b))
    assert same(layout["Lights"][level - 1], lights)


@pytest.mark.parametrize("level", LEVELS)
def test_the_furniture_that_holds_the_body(scenes, lists, layout, level):
    """Solids: até 14 móveis, dentro da sala, fora de Clear, da entrada, do palco com as rampinhas, da estante e dos pedestais. Cada caixa cobre um
    móvel desenhado (o desenho chega perto de todos os lados dela), então ninguém esbarra no ar."""
    room, stage, boxes = layout["Room"], layout["Stage"], lists["Solids"][level]
    assert 6 <= len(boxes) <= 14
    ramp = 1.6
    keep = [(c["X0"], c["X1"], c["Z0"], c["Z1"]) for c in layout["Clear"]]
    keep += [(-4, 4, layout["Enter"][1] - 3, 0), (stage["X0"] - ramp, stage["X1"] + ramp, stage["Z0"], stage["Z1"] + ramp),
             (room["X0"], room["X0"] + 3.1, layout["Shelf"]["Z"] - 4.85, layout["Shelf"]["Z"] + 4.85)]
    keep += [(x - 1.3, x + 1.3, z - 1.3, z + 1.3) for x, z in layout["Heroes"]["At"]]
    for box in boxes:
        x0, x1, y0, y1, z0, z1 = box
        assert room["X0"] <= x0 < x1 <= room["X1"] and 0 <= y0 < y1 <= room["H"] and room["Z0"] <= z0 < z1 <= room["Z1"], box
        assert not any(x0 < b - 0.01 and a + 0.01 < x1 and z0 < d - 0.01 and c + 0.01 < z1 for a, b, c, d in keep), box
        near = [p for _, faces in scenes[level] for f in faces for p in cut(f, (x0 - 0.6, x1 + 0.6, max(0.3, y0), y1 + 0.6, z0 - 0.6, z1 + 0.6))]
        assert near, box
        for axis, lo, hi in ((0, x0, x1), (1, y0, y1), (2, z0, z1)):
            assert max(p[axis] for p in near) >= hi - 0.7, (box, axis, "a caixa sobra em cima ou do lado")
            assert axis == 1 or min(p[axis] for p in near) <= lo + 0.7, (box, axis, "a caixa sobra do lado")
    assert same(layout["Solids"][level - 1], boxes)


@pytest.mark.parametrize("level", (3, 4))
def test_the_tables_of_the_other_houses(rows, layout, level):
    """As casas 3 e 4 (CasaDentroB.py) no HomeLayout: o que se mexe tem o ponto e o eixo do modelo, cada peça Luz_ tem a lâmpada dela, e os móveis
    ficam dentro da sala e fora das faixas livres. O desenho delas se confere no test_blender_models.py."""
    row, room = rows[f"CasaDentro{level}"], layout["Room"]
    drawn = {name: list(spin["point"]) + list(spin["axis"]) for name, spin in row["spin_axes"].items()}
    moves = layout["Moves"][level - 1]
    assert set(moves) == set(drawn) == {"_".join(p.split("_")[:2]) for p in row["parts"] if p.startswith(("Gira_", "Girax_", "Giraz_", "Balanca_"))}
    for name, spin in moves.items():
        assert same([spin], [drawn[name]], 0.02), (name, spin, drawn[name])
    lights = layout["Lights"][level - 1]
    assert 3 <= len(lights) <= 8
    for x, y, z, reach, bright, r, g, b in lights:
        assert room["X0"] < x < room["X1"] and 0 < y < room["H"] and room["Z0"] < z < room["Z1"]
        assert 8 <= reach <= 60 and 0 < bright <= 3 and all(0 <= c <= 255 for c in (r, g, b))
    for name, at in row["part_centers"].items():
        if name.startswith("Luz_"):
            assert min(math.dist(at, lamp[:3]) for lamp in lights) <= LAMP, (name, at)
    boxes = layout["Solids"][level - 1]
    assert 6 <= len(boxes) <= 14
    for x0, x1, y0, y1, z0, z1 in boxes:
        assert room["X0"] <= x0 < x1 <= room["X1"] and 0 <= y0 < y1 <= room["H"] and room["Z0"] <= z0 < z1 <= room["Z1"], (x0, x1, z0, z1)
        for c in layout["Clear"]:
            assert not (x0 < c["X1"] - 0.01 and c["X0"] + 0.01 < x1 and z0 < c["Z1"] - 0.01 and c["Z0"] + 0.01 < z1), (x0, x1, z0, z1, c)


@pytest.mark.parametrize("level", (1, 2, 3, 4))
def test_everything_is_a_walk_away(layout, level):
    """De quem entra se anda até o cofre, em volta dele e até os troféus, e nenhum pedaço de chão fica sem caminho: com os móveis da casa, os
    pedestais, o cofre, a estante e o lugar inteiro da máquina de dinheiro. O corpo é um quadrado de 1,8; o que tem até 1,2 de altura se sobe."""
    half, step = 0.9, 0.25
    room, vault, shelf = layout["Room"], layout["Vault"], layout["Shelf"]
    k = vault["Scale"]
    boxes = [(b[0], b[1], b[4], b[5]) for b in layout["Solids"][level - 1] if b[2] < 3.6 and b[3] > 1.2]
    boxes += [(x - 1.5, x + 1.5, z - 1.5, z + 1.5) for x, z in layout["Heroes"]["At"]]
    boxes += [(vault["X"] - 1.6 * k, vault["X"] + 1.6 * k, vault["Z"] - 1.2 * k, vault["Z"] + 1.2 * k),
              (room["X0"], shelf["X"] + 1.2, shelf["Z"] - 4.9, shelf["Z"] + 4.9), (11, 25.2, -30.5, -16.5)]
    wide, deep = round((room["X1"] - room["X0"]) / step), round((room["Z1"] - room["Z0"]) / step)

    def cell(x, z):
        return round((x - room["X0"]) / step), round((z - room["Z0"]) / step)

    free = set()
    for i in range(wide + 1):
        for j in range(deep + 1):
            x, z = room["X0"] + i * step, room["Z0"] + j * step
            if room["X0"] + half <= x <= room["X1"] - half and room["Z0"] + half <= z <= room["Z1"] - half \
                    and not any(x + half > a and x - half < b and z + half > c and z - half < d for a, b, c, d in boxes):
                free.add((i, j))
    start = cell(*layout["Enter"])
    assert start in free
    seen, queue = {start}, [start]
    while queue:
        i, j = queue.pop()
        for near in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if near in free and near not in seen:
                seen.add(near)
                queue.append(near)
    for name, x, z in (("a frente do cofre", 0, -35.5), ("o lado do cofre", -6.5, -39.5), ("o outro lado", 6.5, -39.5),
                       ("os troféus", -20, -30), ("a estante", -20, -20), ("o último pedestal", -20, -9)):
        assert cell(x, z) in seen, name
    lost = free - seen
    assert not lost, (len(lost), [(room["X0"] + i * step, room["Z0"] + j * step) for i, j in sorted(lost)[:4]])
