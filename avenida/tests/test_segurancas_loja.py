"""As pessoas que tomam conta das lojas perto da praça (art/blender/SegurancasLoja.py, Config.StaffLook): o peso e as peças de cada uma, os rótulos do rosto
que o jogo procura, o tamanho igual ao da ficha, nada abaixo do chão, a roupa sem buraco e sem nada solto, o olho sempre à vista, o chapéu com cabeça por
baixo, a arma na mão e a silhueta de cada uma. O jeito de cada uma se mexer fica no staffclips_spec.luau."""
import colorsys
import importlib
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_script, check_stats, points, rows  # noqa: E402
from test_ladroes import _tree, numbers  # noqa: E402

TRIS, PARTS = 1500, 22  # de cada pessoa, com a arma na mão (quem divide o modelo conta só o que veste)
# nome: (script, teto de triângulos do modelo inteiro, máximo de peças sem a Pivot)
MODELS = {"SegPasteleiro": ("SegurancasLoja", 1500, 22), "SegSalvaVidas": ("SegurancasLoja", 1500, 22), "SegPosto": ("SegurancasLoja", 3000, 44), "SegPlantao": ("SegurancasLoja", 1500, 22)}
KINDS = {"Pasteleiro": "Pasteleiro", "SalvaVidas": "SalvaVidas", "Posto1": "Posto", "Posto2": "Posto", "Plantao": "Extra"}
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
SPOTS = ("Torso", "Hip", "Arm", "Fore", "Hand", "Leg", "Shin", "Foot")
FACE = {"HeadOlho", "HeadPupila"}


def _text():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A ficha de cada uma no Config.StaffLook.People, em texto, na ordem."""
    look = re.search(r"^Config\.StaffLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)
    people = re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)
    return {re.search(r'\bId = "(\w+)"', p).group(1): p for p in people}


SHEETS = ficha()
WHO = tuple(SHEETS)


def names(who, key):
    """Os rótulos de um campo da ficha: { "HeadPisca", ... } ou um só."""
    found = re.search(rf'\b{key} = (?:\{{([^{{}}]*)\}}|("\w+"))', SHEETS[who])
    return set(re.findall(r'"(\w+)"', found.group(1) or found.group(2))) if found else set()


def model_of(who):
    return re.search(r'\bModel = "(\w+)"', SHEETS[who]).group(1)


def hidden(who):
    """O que começa invisível: o olho fechado e a sobrancelha de bravo."""
    return names(who, "Wink") | names(who, "Angry")


def roupa(who):
    """O que ela veste do corpo de todos: { parte: [peça, cor, ...] }, o dela por cima do comum."""
    common = re.search(r"^Config\.PedestrianLook = \{\n.*?^\tWear = \{\n(.*?)^\t\},", _text(), re.S | re.M).group(1)
    base = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", common)}
    own = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", SHEETS[who])}
    return base | own


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("SegurancasLoja")


def wears(who):
    """As peças do modelo que são dela: { "Rótulo_Cor": rótulo }, sem o que é só de quem divide o modelo com ela."""
    skip = names(who, "Skip")
    return {p: p.split("_")[0] for p in rows()[model_of(who)]["parts"] if p != "Pivot" and p.split("_")[0] not in skip}


_dressed, _corpo = {}, {}


def vestido(who, without=frozenset(), showing=frozenset()):
    """Ela de pé, do tamanho do jogo, como fica no posto (sem o que começa invisível nem o que estiver em `without`; `showing` = o que a tela acendeu):
    [(rótulo, [3 pontos])]."""
    if who not in _dressed:
        S = script()
        P = sys.modules["Pedestres"]
        tall, wide, head = S.SIZES[who]
        neck = 3.4

        def place(label, v, mirror=False):
            x, y, z = (-v.x if mirror else v.x), v.y, v.z
            if label.startswith("Head"):
                return (x * head, neck * tall + (y - neck) * head, z * head)
            return (x * wide, y * tall, z * wide)

        if not _corpo:
            for g in P.build(["PedCorpo"])[0].groups.values():
                if g["label"] != "Pivot":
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
        mine = set(wears(who).values())
        for g in build(model_of(who), MODELS).groups.values():
            if g["label"] in mine:
                add(g["label"], [[v.co for v in f.verts] for f in g["bm"].faces])
        _dressed[who] = out
    gone = without | hidden(who) - showing
    return [(label, t) for label, t in _dressed[who] if label not in gone]


# ------------------------------------------------------------------------------------------------------------------------------- o modelo e a ficha


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("SegurancasLoja", MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_the_file_is_what_the_script_draws(name):
    """O FBX que vai para o Roblox tem os triângulos do desenho, no mesmo lugar e virados para o mesmo lado (o Roblox não desenha o avesso)."""
    script()
    import bpy
    import lowpoly as lp
    from mathutils import Matrix, Vector
    script()
    from mathutils.kdtree import KDTree

    drawn = []
    for g in build(name, MODELS).groups.values():
        bm = g["bm"].copy()
        lp.bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        drawn += [(f.calc_center_median(), f.normal.copy(), g["label"]) for f in bm.faces if f.calc_area() > 1e-6]
        bm.free()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "..", "art", "blender", "out", name + ".fbx"))
    back = lp.ROBLOX_TO_BLENDER.inverted() @ lp.ROBLOX_IMPORT_TURN @ Matrix.Scale(100, 4)  # (o arquivo sai 100 vezes menor e de costas, para o importador)
    filed = []
    for o in bpy.context.scene.objects:
        for p in o.data.polygons if o.type == "MESH" else []:
            pts = [back @ (o.matrix_world @ o.data.vertices[i].co) for i in p.vertices]
            assert len(pts) == 3, "o arquivo vai em triângulos"
            filed.append((sum(pts, Vector()) / 3, (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()))
    assert len(filed) == rows()[name]["triangles"]
    tree = KDTree(len(filed))
    for i, (c, _) in enumerate(filed):
        tree.insert(c, i)
    tree.balance()
    lost, flipped = [], []
    for c, n, label in drawn:
        near = [filed[i][1] for _, i, d in tree.find_n(c, 8) if d < 0.03]
        if not near:
            lost.append(label)
        elif max(n.dot(other) for other in near) < 0.5:
            flipped.append(label)
    assert not lost and not flipped, (lost[:8], flipped[:8])


def test_who_is_who():
    """A ordem e o tipo de cada uma (o do Config.Guards) são contrato com o servidor."""
    assert {who: re.search(r'\bKind = "(\w+)"', sheet).group(1) for who, sheet in SHEETS.items()} == KINDS
    assert {model_of(who) for who in WHO} == set(MODELS)


@pytest.mark.parametrize("who", WHO)
def test_the_weight_of_each_one(who):
    """Até 1.500 triângulos e 22 peças por pessoa, com a arma: contando só o que ela veste."""
    mine = wears(who)
    m = build(model_of(who), MODELS)
    count = sum(len(f.verts) - 2 for g in m.groups.values() if g["label"] in mine.values() for f in g["bm"].faces)
    assert len(mine) <= PARTS and count <= TRIS, (len(mine), count, sorted(mine))


@pytest.mark.parametrize("who", WHO)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; todo rótulo que a ficha cita existe no que ela veste; e tudo começa pelo membro."""
    sheet, got = SHEETS[who], set(wears(who).values())
    tall, wide = numbers(sheet, "Scale")
    head = float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))
    assert (tall, wide, head) == script().SIZES[who]
    assert 0.8 <= tall <= 1.22 and 0.8 <= wide <= 1.3
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert rows()[model_of(who)]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    wanted = FACE | names(who, "Wink") | names(who, "Scream") | names(who, "Calm") | names(who, "Angry") | names(who, "Hat")
    assert "Eyes = true" in sheet and wanted <= got, sorted(wanted - got)
    for key, start in (("Wink", "HeadPisca"), ("Scream", "HeadBoca"), ("Calm", "HeadSobra"), ("Angry", "HeadBrava")):
        assert names(who, key) and all(label.startswith(start) for label in names(who, key)), (key, names(who, key))
    assert 1 <= len(names(who, "Hat")) and len([p for p, label in wears(who).items() if label in names(who, "Hat")]) <= 8, "o chapéu que voa"
    everyone = {p.split("_")[0] for p in rows()[model_of(who)]["parts"]}
    assert names(who, "Skip") <= everyone, "pula o que não existe"
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        assert spot == "Mouth" or len(pieces) >= 2, (spot, "sem a peça principal o corpo cai na reserva")
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", re.search(r"Colors = \{(.*?)\} \},", sheet).group(1) + " }"), (spot, color)
    assert numbers(sheet, "At") == list(script().GRIP) and numbers(sheet, "Turn") == list(script().TURN), "o cabo da arma"


@pytest.mark.parametrize("who", WHO)
def test_not_the_police(who):
    """Gente de loja: nada do azul da farda, nem na roupa nem nas peças."""
    colors = [tuple(int(p.split("_")[1][k:k + 2], 16) for k in (0, 2, 4)) for p in wears(who)]
    colors += [tuple(int(v) for v in c) for c in re.findall(r"\w+ = \{ (\d+), (\d+), (\d+) \}", re.search(r"Colors = \{(.*?)\} \},", SHEETS[who]).group(1) + " }")]
    for r, g, b in colors:
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        assert not (0.55 < h < 0.72 and s > 0.4 and v < 0.8), (who, (r, g, b))


# ------------------------------------------------------------------------------------------------------------------------------- vestida e em pé


@pytest.mark.parametrize("who", WHO)
def test_nothing_below_the_ground(who):
    lo = min(p[1] for _, t in vestido(who) for p in t)
    assert -0.03 <= lo <= 0.02, lo


def backs(parts, seed, above=None):
    """Quantos raios, de volta dela, dão no verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    script()
    from mathutils import Vector

    triangles, labels = [t for _, t in parts], [label for label, _ in parts]
    tree = _tree(triangles)
    normals = [(Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)) for a, b, c in triangles]
    lo, hi = (Vector(v) for v in box([Vector(p) for t in triangles for p in t]))
    aim = [k for k, t in enumerate(triangles) if above is None or min(p[1] for p in t) > above]
    rng, bad, total = random.Random(seed), [], 0
    for _ in range(9000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
        eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
        eye.y = max(eye.y, 0.3)
        a, b, c = (Vector(p) for p in triangles[aim[rng.randrange(len(aim))]])
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = tree.ray_cast(eye, look)
        if where is None or normals[index].length < 1e-9:
            continue
        total += 1
        if look.dot(normals[index].normalized()) > 0.05:
            bad.append((labels[index], [round(v, 2) for v in where]))
    return bad, total


@pytest.mark.parametrize("who", WHO)
def test_dressed_without_holes(who):
    bad, total = backs(vestido(who), 5)
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


@pytest.mark.parametrize("who", WHO)
def test_a_head_under_the_hat(who):
    """O chapéu voa no nocaute: o que fica é uma cabeça inteira, sem buraco, e mais baixa do que com ele."""
    hat = names(who, "Hat")
    bare = vestido(who, frozenset(hat))
    neck = 3.4 * script().SIZES[who][0]
    bad, total = backs(bare, 11, neck + 0.4)
    assert total > 5000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])
    top = max(p[1] for _, t in vestido(who) for p in t if not _.startswith("Hand"))
    skull = max(p[1] for label, t in bare if label == "Head(corpo)" for p in t)
    assert top > skull + 0.1, "o chapéu nem aparece"


@pytest.mark.parametrize("who", WHO)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dela."""
    script()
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
                near = [j for j in left if any((p - q).length < 0.02 for p in faces[i] for q in faces[j])]
                left = [j for j in left if j not in near]
                grow += near
            islands.append((label, [faces[i] for i in group]))
    limb = {label: re.match(r"Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL]", label).group(0) for label in parts}
    loose = []
    for k, (label, faces) in enumerate(islands):
        rest = [f for other, fs in parts.items() if "(corpo)" in other and limb[other] == limb[label] for f in fs]
        rest += [f for n, (other, fs) in enumerate(islands) if n != k and limb[other] == limb[label] for f in fs]
        tree = _tree(rest)
        gap = min(tree.find_nearest(p)[3] for f in faces for p in (*f, sum(f, Vector()) / 3))
        if gap > 0.035:
            loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who", WHO)
def test_the_eyes_are_always_in_sight(who):
    """De frente, um pouco de cima e dos dois lados, a pupila é a primeira coisa que se vê: nem o chapéu, nem o óculos, nem a sobrancelha tapam."""
    script()
    from mathutils import Vector

    parts = vestido(who)
    tree, labels = _tree([t for _, t in parts]), [label for label, _ in parts]
    for side in (-1, 1):
        spots = [sum((Vector(p) for p in t), Vector()) / 3 for label, t in parts if label == "HeadPupila" and side * sum(p[0] for p in t) > 0]
        assert len(spots) >= 5, "são duas pupilas"
        seen, total = 0, 0
        for turn, up in ((0, 0), (0.35, 0.1), (-0.35, 0.1), (0, 0.35)):
            for p in spots:
                eye = p + Vector((turn, up, -1)).normalized() * 6
                _, _, index, _ = tree.ray_cast(eye, (p - eye).normalized())
                seen += index is not None and labels[index] in ("HeadPupila", "HeadOlho")
                total += 1
        assert seen > 0.9 * total, (who, side, seen, total)


@pytest.mark.parametrize("who", WHO)
def test_the_brows_can_be_read(who):
    """A sobrancelha de sempre e a de bravo aparecem de frente, inteiras, sem sumir embaixo do cabelo, da franja ou do chapéu: é por elas que se vê que ele ficou bravo."""
    script()
    from mathutils import Vector

    calm, angry = names(who, "Calm"), names(who, "Angry")
    slope = {}
    for mood, show, hide in (("calmo", calm, angry), ("bravo", angry, calm)):
        parts = vestido(who, without=hide, showing=show)
        tree, labels = _tree([t for _, t in parts]), [label for label, _ in parts]
        for side in (-1, 1):
            mine = [(sum((Vector(p) for p in t), Vector()) / 3, t) for label, t in parts if label in show and side * sum(p[0] for p in t) > 0]
            front = [c for c, t in mine if (Vector(t[1]) - Vector(t[0])).cross(Vector(t[2]) - Vector(t[0])).normalized().z < -0.4]
            assert len(front) >= 4, (who, mood, side, len(front))
            seen = 0
            for c in front:
                _, _, index, _ = tree.ray_cast(c + Vector((0, 0, -6)), Vector((0, 0, 1)))
                seen += index is not None and labels[index] in show
            assert seen > 0.75 * len(front), (who, mood, side, seen, len(front))
            points_ = [Vector(p) for _, t in mine for p in t]
            inner, outer = min(points_, key=lambda p: side * p.x), max(points_, key=lambda p: side * p.x)
            slope[mood, side] = (inner.y - outer.y) / abs(inner.x - outer.x)
    for side in (-1, 1):
        assert slope["bravo", side] < -0.25 and slope["calmo", side] > slope["bravo", side] + 0.35, (who, slope)


@pytest.mark.parametrize("who", WHO)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some. O esquerdo continua aberto."""
    script()
    from mathutils import Vector

    m = build(model_of(who), MODELS)
    lid = _tree([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] in names(who, "Wink") for f in g["bm"].faces])
    pupil = [p for p in points(m, "HeadPupila") if p.x > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    lo, _ = box(points(m, *names(who, "Wink")))
    assert lo[0] > -0.06, "o olho esquerdo continua aberto"


@pytest.mark.parametrize("who", WHO)
def test_the_tool_is_in_the_hand(who):
    """O cabo passa por dentro da mão fechada e a arma aparece dos dois lados dela: ele segura de verdade."""
    script()
    from mathutils import Vector

    S = script()
    tall, wide, _ = S.SIZES[who]
    grip = Vector((S.GRIP[0] * wide, S.GRIP[1] * tall, S.GRIP[2] * wide))
    tool = [[Vector(p) for p in t] for label, t in vestido(who) if label.startswith("HandR") and "(corpo)" not in label and "Luva" not in label and "Dedo" not in label]
    hand = [Vector(p) for label, t in vestido(who) if label == "HandR(corpo)" for p in t]
    assert tool and _tree(tool).find_nearest(grip)[3] < 0.2, "o cabo longe da mão"
    lo, hi = box(hand)
    pts = [p for t in tool for p in t]
    assert min(p.z for p in pts) < lo[2] - 0.6 and max(p.z for p in pts) > lo[2] + 0.1, "a arma não sai da mão para a frente"


# ------------------------------------------------------------------------------------------------------------------------------- um não é o outro


def test_silhouettes():
    """De longe, uma não se confunde com a outra: a largura de cada faixa do corpo, de frente e de lado."""
    shape = {}
    for who in WHO:
        pts = [p for label, t in vestido(who) for p in (*t, tuple(sum(q[k] for q in t) / 3 for k in range(3)))]
        top = max(p[1] for p in pts)
        shape[who] = [max(abs(p[axis]) for p in pts if k / 12 <= p[1] / 7 <= (k + 1) / 12) / 7 if any(k / 12 <= p[1] / 7 <= (k + 1) / 12 for p in pts) else 0 for axis in (0, 2) for k in range(12)] + [top / 7]
    for a, one in enumerate(WHO):
        for two in WHO[a + 1:]:
            gap = sum(abs(x - y) for x, y in zip(shape[one], shape[two])) / 25
            assert gap > 0.02, (one, two, round(gap, 3))
