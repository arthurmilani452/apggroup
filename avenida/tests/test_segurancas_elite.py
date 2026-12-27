"""Os seis seguranças das lojas ricas (art/blender/SegurancasElite.py, Config.EliteLook): o que cada um pesa vestido, os rótulos que o jogo procura, a ficha igual
ao desenho (o tamanho, o Skip e as cores), nada abaixo do chão, sem buraco e sem nada solto, o olho sempre à vista, a cabeça que aparece quando o chapéu voa, a arma
do tamanho que os golpes pensam que ela tem e três silhuetas em cada trio. O jeito de cada um se mexer fica no eliteclips_spec.luau."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_script, check_stats, labels, rows  # noqa: E402

TRIOS = {"EliGamer": ("Eletronicos1", "Eletronicos2", "Eletronicos3"), "EliMordomo": ("Joalheria1", "Joalheria2", "Joalheria3")}
MODELO = {who: name for name, trio in TRIOS.items() for who in trio}
SEIS = tuple(MODELO)
EACH = (1500, 22)  # triângulos e peças do que cada um veste do modelo, com a arma
MODELS = {name: ("SegurancasElite", 3 * EACH[0], 3 * EACH[1]) for name in TRIOS}
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
SPOTS = ("Torso", "Hip", "Arm", "Fore", "Hand", "Leg", "Shin", "Foot")
NECK = 3.4
# até onde vai a arma para lá e para cá do cabo, e a meia largura dela (studs): os pontos do WEAPONS no eliteclips_spec.luau
ARMAS = {"Eletronicos1": (2.13, 0.2, 0.43), "Eletronicos2": (1.57, 0.14, 0.68), "Eletronicos3": (2.84, 0.4, 0.4), "Joalheria1": (0.77, 0.02, 0.78), "Joalheria2": (2.23, 0.59, 0.82), "Joalheria3": (1.94, 0.5, 0.35)}


def _config():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A linha de cada um no Config.EliteLook.People, em texto."""
    look = re.search(r"^Config\.EliteLook = \{\n(.*?)^\}", _config(), re.S | re.M).group(1)
    people = re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)
    return {re.search(r'Id = "(\w+)"', p).group(1): p for p in people}


def lista():
    """Os rótulos com dono de cada modelo, os que o Config separa no Skip."""
    table = re.search(r"^for model, labels in \{[^\n]*\n(.*?)^\} :: \{ \[string\]: \{ string \} \} do", _config().split("Config.EliteLook = {")[1], re.S | re.M).group(1)
    return {name: re.findall(r'"(\w+)"', body) for name, body in re.findall(r"^\t(\w+) = \{\n(.*?)^\t\},", table, re.S | re.M)}


def names(text, key):
    return re.findall(r'"(\w+)"', re.search(rf"\b{key} = \{{([^{{}}]*)\}}", text).group(1))


def numbers(text, key):
    return [float(v) for v in re.search(rf"\b{key} = \{{([^{{}}]*)\}}", text).group(1).split(",")]


def roupa(who):
    """O que ele veste do corpo de todos: { parte: [peça, cor, ...] }, o dele por cima do comum."""
    common = re.search(r"^Config\.PedestrianLook = \{\n.*?^\tWear = \{\n(.*?)^\t\},", _config(), re.S | re.M).group(1)
    base = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", common)}
    own = re.search(r"\bWear = \{(.*)\},\n", ficha()[who]).group(1)
    return base | {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(rf"\b({'|'.join(SPOTS)}|Mouth) = \{{([^{{}}]*)\}}", own)}


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("SegurancasElite")


def veste(who, label):
    """Este rótulo é dele? (o número no fim é o de quem veste; sem número, é do trio)"""
    return not label[-1].isdigit() or label[-1] == who[-1]


_corpo, _vestido = {}, {}


def vestido(who):
    """Ele de pé, do tamanho do jogo: [(rótulo, [3 pontos])], o corpo de todos e as peças dele."""
    if who in _vestido:
        return _vestido[who]
    tall, wide, head = script().SIZES[who]

    def place(label, v, mirror=False):
        x, y, z = (-v.x if mirror else v.x), v.y, v.z
        if label.startswith("Head"):
            return (x * head, NECK * tall + (y - NECK) * head, z * head)
        return (x * wide, y * tall, z * wide)

    if not _corpo:
        for g in sys.modules["Pedestres"].build(["PedCorpo"])[0].groups.values():
            _corpo.setdefault(g["label"], []).extend([v.co.copy() for v in f.verts] for f in g["bm"].faces)
    out = []

    def add(label, faces, mirror=False):
        for f in faces:
            pts = [place(label, v, mirror) for v in f]
            pts = pts[::-1] if mirror else pts
            out.extend((label, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    add("Head(corpo)", _corpo["Cabeca"])
    for spot, pieces in roupa(who).items():
        for piece in pieces[::2] if spot in SPOTS else []:
            for side in ("",) if spot in ("Torso", "Hip") else ("R", "L"):
                add(f"{spot}{side}(corpo)", _corpo[piece], side == "L")
    from bmesh.ops import triangulate

    for g in build(MODELO[who], MODELS).groups.values():
        if g["label"] != "Pivot" and veste(who, g["label"]):
            triangulate(g["bm"], faces=g["bm"].faces)  # como sai no arquivo: um contorno com reentrância não se corta em leque
            add(g["label"], [[v.co.copy() for v in f.verts] for f in g["bm"].faces])
    _vestido[who] = out
    return out


def tree(faces):
    from mathutils.bvhtree import BVHTree

    pts, polys = [], []
    for f in faces:
        polys.append(list(range(len(pts), len(pts) + len(f))))
        pts += f
    return BVHTree.FromPolygons(pts, polys)


# ------------------------------------------------------------------------------------------------------------------------- os dois modelos


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"


def test_script_builds_what_models_json_says():
    check_script("SegurancasElite", MODELS)


# ------------------------------------------------------------------------------------------------------------------------- os seis


@pytest.mark.parametrize("who", SEIS)
def test_the_weight_of_each_one(who):
    """O que cada um veste do modelo, com a arma: muitos deles aparecem juntos num celular fraco."""
    mine = script().worn(build(MODELO[who], MODELS), who[-1])
    assert sum(k for _, k in mine) <= EACH[0], (who, sum(k for _, k in mine))
    assert len(mine) <= EACH[1], (who, len(mine), sorted(label for label, _ in mine))
    assert any(label.startswith("HandR") for label, _ in mine), "a arma faz parte do modelo"


@pytest.mark.parametrize("who", SEIS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; a cara, o que voa e a arma da ficha existem no modelo; e o que é dos outros dois ele pula."""
    sheet, name = ficha()[who], MODELO[who]
    assert list(ficha()) == list(SEIS), "a ordem dos seis é contrato"
    assert re.search(r'Model = "(\w+)"', sheet).group(1) == name
    head = float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))
    assert (*numbers(sheet, "Scale"), head) == script().SIZES[who]
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert set(lista()[name]) == {label for label in got if label[-1].isdigit()}, "rode o script que refaz a lista de rótulos do Config"
    mine = {label for label in got if veste(who, label)}
    n = who[-1]
    assert "Eyes = true" in sheet and {"HeadOlho", "HeadPupila"} <= mine, "os olhos são dos três: a tela procura por este nome"
    assert names(sheet, "Wink") == [f"HeadPisca{n}", f"HeadPiscaRisco{n}"] and names(sheet, "Calm") == [f"HeadSobra{n}"] and names(sheet, "Angry") == [f"HeadBrava{n}"]
    face = {re.search(r'Scream = "(\w+)"', sheet).group(1), *names(sheet, "Wink"), *names(sheet, "Calm"), *names(sheet, "Angry")}
    assert face <= mine, sorted(face - mine)
    hat = names(sheet, "Hat")
    assert 1 <= len(hat) <= 8 and set(hat) <= mine and not set(hat) & face, hat
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    colors = re.search(r"Colors = \{(.*)\},\n", sheet).group(1)
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", colors), (spot, color)


@pytest.mark.parametrize("who", SEIS)
def test_nothing_below_the_ground(who):
    lo = min(p[1] for _, t in vestido(who) for p in t)
    assert -0.03 <= lo <= 0.02, lo


@pytest.mark.parametrize("who", SEIS)
def test_dressed_without_holes(who):
    """Vestido e de pé, de nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    from mathutils import Vector

    triangles, tags = [t for _, t in vestido(who)], [label for label, _ in vestido(who)]
    bvh = tree(triangles)
    normals = [(Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)) for a, b, c in triangles]
    lo, hi = (Vector(v) for v in box([Vector(p) for t in triangles for p in t]))
    rng, bad, total = random.Random(5), [], 0
    for _ in range(9000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
        eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
        eye.y = max(eye.y, 0.3)
        a, b, c = (Vector(p) for p in triangles[rng.randrange(len(triangles))])
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = bvh.ray_cast(eye, look)
        if where is None or normals[index].length < 1e-9:
            continue
        total += 1
        if look.dot(normals[index].normalized()) > 0.05:
            bad.append((tags[index], [round(v, 2) for v in where]))
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


@pytest.mark.parametrize("who", SEIS)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dele."""
    from mathutils import Vector

    parts = {}
    for label, t in vestido(who):
        parts.setdefault(label, []).append([Vector(p) for p in t])
    islands = []  # os pedaços de cada rótulo que não se tocam contam em separado
    for label, faces in parts.items():
        if "(corpo)" in label:
            continue
        left = list(range(len(faces)))
        while left:
            group, grow = [], [left.pop()]
            while grow:
                i = grow.pop()
                group.append(i)
                close = {j for j in left if any((p - q).length < 0.02 for p in faces[i] for q in faces[j])}
                left = [j for j in left if j not in close]
                grow += close
            islands.append((label, [faces[i] for i in group]))
    limb = {label: re.match(r"Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL]", label).group(0) for label in parts}
    loose = []
    for k, (label, faces) in enumerate(islands):
        rest = [f for other, fs in parts.items() if "(corpo)" in other and limb[other] == limb[label] for f in fs]
        rest += [f for n, (other, fs) in enumerate(islands) if n != k and limb[other] == limb[label] for f in fs]
        bvh = tree(rest)
        gap = min(bvh.find_nearest(p)[3] for f in faces for p in (*f, sum(f, Vector()) / 3))
        if gap > 0.03:
            loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who", SEIS)
def test_the_eyes_are_always_in_sight(who):
    """De frente, de lado e do alto da câmera, o que se vê no lugar da pupila é a pupila: nada de aba, viseira, franja ou óculos na frente do olho."""
    from mathutils import Vector

    shown = [(label, t) for label, t in vestido(who) if not re.match(r"HeadPisca|HeadBrava", label)]  # começam escondidos
    bvh = tree([t for _, t in shown])
    for side in (-1, 1):
        pupil = [t for label, t in shown if label == "HeadPupila" and side * t[0][0] > 0]
        middles = [sum((Vector(p) for p in t), Vector()) / 3 for t in pupil]
        middles = [m for m in middles if m.z < min(q.z for q in middles) + 0.06]
        assert len(middles) >= 3
        for yaw, pitch in ((0, 0), (0, 20), (0, 35), (25 * side, 10), (-25 * side, 10), (40 * side, 15)):
            a, b = math.radians(yaw), math.radians(pitch)
            back = Vector((math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b)))
            seen = sum(shown[bvh.ray_cast(m + back * 9, -back)[2]][0] in ("HeadPupila", "HeadOlho") for m in middles)
            assert seen >= 0.8 * len(middles), (who, side, yaw, pitch, seen, len(middles))


@pytest.mark.parametrize("who", SEIS)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some."""
    from mathutils import Vector

    lid = tree([t for label, t in vestido(who) if label.startswith("HeadPisca")])
    pupil = [Vector(p) for label, t in vestido(who) if label == "HeadPupila" for p in t if p[0] > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    assert min(p[0] for label, t in vestido(who) if label.startswith("HeadPisca") for p in t) > -0.06, "o olho esquerdo continua aberto"


@pytest.mark.parametrize("who", SEIS)
def test_there_is_a_head_under_the_hat(who):
    """Quando o que ele tem na cabeça voa, fica uma cabeça inteira embaixo (e nenhum pedaço dela aparecia por fora do chapéu)."""
    from mathutils import Vector

    hat = set(names(ficha()[who], "Hat"))
    bare = tree([t for label, t in vestido(who) if label.startswith("Head") and label not in hat])
    P = sys.modules["Pedestres"]
    tall, _, head = script().SIZES[who]
    middle = Vector((0, NECK * tall + (P.HEAD_Y - NECK) * head, 0))
    for turn in range(0, 360, 20):
        for down in range(0, 100, 20):
            way = (P.skull(turn, down, 1) - Vector((0, P.HEAD_Y, 0))).normalized()
            assert bare.ray_cast(middle + way * 6, -way)[0] is not None, (who, turn, down)
    # por fora do chapéu não aparece pele: nenhum ponto das faces de fora fica por dentro do crânio
    bad = []
    for g in build(MODELO[who], MODELS).groups.values():
        if g["label"] not in hat | {f"HeadCabelo{who[-1]}"} or not veste(who, g["label"]):
            continue
        for f in g["bm"].faces:
            c = f.calc_center_median()
            if f.normal.dot((c - Vector((0, P.HEAD_Y, 0))).normalized()) < 0.5 or c.y < P.HEAD_Y - 0.3 or any(P.sunk(v.co, 0.0) > 0.001 for v in f.verts):
                continue
            for p in (c, *((a.co + b.co) / 2 for a, b in zip(f.verts, [*f.verts[1:], f.verts[0]]))):
                if P.sunk(p, 0.0) > 0.004:
                    bad.append((g["label"], [round(v, 2) for v in p]))
    assert not bad, bad[:6]


@pytest.mark.parametrize("who", SEIS)
def test_the_weapon_is_as_long_as_the_blows_think(who):
    """O tamanho da arma a partir do cabo: os golpes e o teste deles contam com ele. E a mão a segura: o cabo passa por dentro da mão."""
    from mathutils import Matrix, Vector

    sheet = ficha()[who]
    tool = re.search(r"Tool = \{ At = \{([^{}]*)\}, Turn = \{([^{}]*)\} \}", sheet)
    at, turn = ([float(v) for v in tool.group(k).split(",")] for k in (1, 2))
    tall, wide, _ = script().SIZES[who]
    grip = Vector((at[0] * wide, at[1] * tall, at[2] * wide))
    spin = Matrix.Rotation(math.radians(turn[0]), 3, "X") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[2]), 3, "Z")
    pts = [spin.inverted() @ (Vector(p) - grip) for label, t in vestido(who) if label.startswith("HandR") and "(corpo)" not in label for p in t]
    far, near, half = ARMAS[who]
    assert abs(max(p.y for p in pts) - far) < 0.06 and -min(p.y for p in pts) <= near + 0.06, (who, round(max(p.y for p in pts), 2), round(-min(p.y for p in pts), 2))
    assert abs(max(abs(p.x) for p in pts) - half) < 0.08, (who, round(max(abs(p.x) for p in pts), 2))
    fist = [t for label, t in vestido(who) if label == "HandR(corpo)"]
    held = tree([t for label, t in vestido(who) if label.startswith("HandR") and "(corpo)" not in label])
    gap = min(tree(fist).find_nearest(grip + spin @ p)[3] for p in pts), min(held.find_nearest(Vector(p))[3] for t in fist for p in t)
    assert min(gap) < 0.05, ("a arma não encosta na mão", gap)


@pytest.mark.parametrize("name", sorted(TRIOS))
def test_three_silhouettes_in_each_shop(name):
    """O comprido, o largo e o pequeno: de longe, um não se confunde com o outro (a altura e a largura de cada faixa do corpo, sem a arma)."""
    trio, shape, top = TRIOS[name], {}, {}
    for who in trio:
        pts = [p for label, t in vestido(who) if not label.startswith("HandR") for p in (*t, tuple(sum(q[k] for q in t) / 3 for k in range(3)))]
        top[who] = max(p[1] for p in pts)
        shape[who] = [max([abs(p[0]) for p in pts if k / 12 <= p[1] / top[who] <= (k + 1) / 12] or [0]) / top[who] for k in range(12)]
    for a in range(3):
        for b in range(a + 1, 3):
            gap = sum(abs(x - y) for x, y in zip(shape[trio[a]], shape[trio[b]])) / 12
            assert gap > 0.035, (trio[a], trio[b], round(gap, 3))
    size = script().SIZES
    assert size[trio[0]][0] > 1.05 * size[trio[1]][0] > 1.15 * size[trio[2]][0], "o comprido, o largo e o pequeno"
    assert size[trio[1]][1] > 1.35 * max(size[trio[0]][1], size[trio[2]][1])


@pytest.mark.parametrize("name", sorted(TRIOS))
def test_the_same_team(name):
    """A turma se conhece pela roupa: os três com a mesma cor de casaco, de calçado e de enfeite, e nenhuma letra em ninguém."""
    sheets = [ficha()[who] for who in TRIOS[name]]
    for color in ("Shirt", "Shoes", "Sole"):
        assert len({tuple(numbers(s, color)) for s in sheets}) == 1, color
    mark = {"EliGamer": "70A822_Neon", "EliMordomo": "FFC842"}[name]
    for who in TRIOS[name]:
        mine = {p for p in rows()[name]["parts"] if p != "Pivot" and veste(who, p.split("_")[0])}
        assert any(p.startswith("Torso") and p.split("_", 1)[1] == mark for p in mine), (who, mark, sorted(p for p in mine if p.startswith("Torso")))
