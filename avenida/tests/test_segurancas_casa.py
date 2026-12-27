"""Os seguranças que se compra para a casa (art/blender/SegurancasCasa.py, Config.KeeperLook): o que cada um pesa, os rótulos que o jogo procura, a ficha igual ao
desenho, nada abaixo do chão, sem buraco e sem nada solto, o olho sempre à vista, a cabeça que aparece quando o chapéu voa, a mão fechada na arma, a arma do tamanho
que os golpes pensam que ela tem, uma silhueta para cada um e as cores de quem o dono já conhece. O jeito de cada um se mexer fica no keeperclips_spec.luau."""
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

MODELO = {"Ze": "CasZe", "Neide": "CasNeide", "Tonhao": "CasTonhao", "Trovao": "CasTrovao", "Cavaleiro": "CasCavaleiro"}
TODOS = tuple(MODELO)
KIND = {"Ze": "CasaZe", "Neide": "CasaNeide", "Tonhao": "CasaTonhao", "Trovao": "CasaTrovao", "Cavaleiro": "CasaCavaleiro"}
EACH = (2600, 30)  # triângulos e peças de cada um, com a arma (é um por casa; o boneco de blocos ia até 3.600)
MODELS = {name: ("SegurancasCasa", *EACH) for name in MODELO.values()}
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
SPOTS = ("Torso", "Hip", "Arm", "Fore", "Hand", "Leg", "Shin", "Foot")
NECK = 3.4
# até onde vai a arma para lá e para cá do cabo, e a meia largura dela (studs): os pontos do WEAPONS no keeperclips_spec.luau. A mão que fecha nela não conta
ARMAS = {"Ze": (1.08, 0.66, 0.49), "Neide": (1.61, 0.44, 0.36), "Cavaleiro": (2.0, 0.78, 0.5)}
MAO = {"HandRMao"}
SEM_CHAPEU = {"Trovao"}  # a máscara de lutador não sai nunca
SEM_ARMA = {"Tonhao", "Trovao"}
MASCARA = {"Trovao": "AZUL"}  # a cabeça do corpo é a máscara dele (a cor dela no GuardasCasa); a pele que aparece é a do peito, a Shirt


def _config():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A linha de cada um no Config.KeeperLook.People, em texto."""
    look = re.search(r"^Config\.KeeperLook = \{\n(.*?)^\}", _config(), re.S | re.M).group(1)
    people = re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)
    return {re.search(r'\bId = "(\w+)"', p).group(1): p for p in people}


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
    return importlib.import_module("SegurancasCasa")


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
        if g["label"] != "Pivot":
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


def cabo(who):
    """Onde fica o cabo da arma no boneco em pé, do tamanho dele, e o giro dela: os números da ficha."""
    from mathutils import Matrix, Vector

    tool = re.search(r"Tool = \{ At = \{([^{}]*)\}, Turn = \{([^{}]*)\} \}", ficha()[who])
    at, turn = ([float(v) for v in tool.group(k).split(",")] for k in (1, 2))
    tall, wide, _ = script().SIZES[who]
    spin = Matrix.Rotation(math.radians(turn[0]), 3, "X") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[2]), 3, "Z")
    return Vector((at[0] * wide, at[1] * tall, at[2] * wide)), spin


# ------------------------------------------------------------------------------------------------------------------------- os modelos


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"


def test_script_builds_what_models_json_says():
    check_script("SegurancasCasa", MODELS)


@pytest.mark.parametrize("who", TODOS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; o tipo é o do Config.Guards; e a cara, o que voa e a roupa da ficha existem no modelo."""
    sheet, name = ficha()[who], MODELO[who]
    assert list(ficha()) == list(TODOS), "a ordem deles é a dos níveis da casa"
    assert re.search(r'Model = "(\w+)"', sheet).group(1) == name and re.search(r'Kind = "(\w+)"', sheet).group(1) == KIND[who]
    assert re.search(rf"^\t{KIND[who]} = \{{", _config(), re.M), "o tipo tem de existir no Config.Guards"
    head = float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))
    assert (*numbers(sheet, "Scale"), head) == script().SIZES[who]
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert "Eyes = true" in sheet and {"HeadOlho", "HeadPupila"} <= got, "os olhos são os do modelo: a tela procura por este nome"
    assert names(sheet, "Wink") == ["HeadPisca", "HeadPiscaRisco"] and names(sheet, "Calm") == ["HeadSobra"] and names(sheet, "Angry") == ["HeadBrava"]
    face = {re.search(r'Scream = "(\w+)"', sheet).group(1), *names(sheet, "Wink"), *names(sheet, "Calm"), *names(sheet, "Angry")}
    assert face <= got, sorted(face - got)
    hat = names(sheet, "Hat")
    assert len(hat) <= 8 and set(hat) <= got and not set(hat) & face, hat
    assert bool(hat) == (who not in SEM_CHAPEU)
    parts = [p.split("_")[0] for p in rows()[name]["parts"]]
    assert parts.count("HeadBoca") == 1, "o grito estica uma peça só"
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    colors = re.search(r"Colors = \{(.*)\},\n", sheet).group(1)
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        assert pieces or spot == "Mouth", "uma lista vazia deixa o boneco sem esse membro"
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", colors), (spot, color)


@pytest.mark.parametrize("who", TODOS)
def test_the_same_person_as_before(who):
    """É a mesma pessoa de quando o corpo era de blocos: a pele, a camisa e a calça têm a cor que o dono já viu, e as cores das peças dele também continuam lá."""
    script()
    old = sys.modules["GuardasCasa"].GUARDAS[KIND[who]]
    sheet = ficha()[who]
    head = getattr(sys.modules["GuardasCasa"], MASCARA[who]) if who in MASCARA else old["Skin"]
    for color, want in {"Skin": head, "Shirt": old["Shirt"], "Pants": old["Pants"]}.items():
        assert numbers(sheet, color) == list(want), color
    now = {g["color"] for g in build(MODELO[who], MODELS).groups.values()}
    before = {g["color"] for gear in old["Gear"] if gear in sys.modules["GuardasCasa"].BUILDERS for g in sys.modules["GuardasCasa"].BUILDERS[gear]().groups.values()}
    kept = [c for c in before if any(sum(abs(a - b) for a, b in zip(c, d)) < 48 for d in now)]
    assert len(kept) >= 0.7 * len(before), sorted(before - set(kept))


@pytest.mark.parametrize("who", TODOS)
def test_nothing_below_the_ground(who):
    lo = min(p[1] for _, t in vestido(who) for p in t)
    assert -0.03 <= lo <= 0.02, lo


@pytest.mark.parametrize("who", TODOS)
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


@pytest.mark.parametrize("who", TODOS)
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


@pytest.mark.parametrize("who", TODOS)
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


@pytest.mark.parametrize("who", TODOS)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some."""
    from mathutils import Vector

    lid = tree([t for label, t in vestido(who) if label.startswith("HeadPisca")])
    pupil = [Vector(p) for label, t in vestido(who) if label == "HeadPupila" for p in t if p[0] > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    assert min(p[0] for label, t in vestido(who) if label.startswith("HeadPisca") for p in t) > -0.06, "o olho esquerdo continua aberto"


@pytest.mark.parametrize("who", TODOS)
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
        if g["label"] not in hat:
            continue
        for f in g["bm"].faces:
            c = f.calc_center_median()
            if f.normal.dot((c - Vector((0, P.HEAD_Y, 0))).normalized()) < 0.5 or c.y < P.HEAD_Y - 0.3 or any(P.sunk(v.co, 0.0) > 0.001 for v in f.verts):
                continue
            for p in (c, *((a.co + b.co) / 2 for a, b in zip(f.verts, [*f.verts[1:], f.verts[0]]))):
                if P.sunk(p, 0.0) > 0.004:
                    bad.append((g["label"], [round(v, 2) for v in p]))
    assert not bad, bad[:6]


@pytest.mark.parametrize("who", [w for w in TODOS if w not in SEM_ARMA])
def test_the_weapon_is_as_long_as_the_blows_think(who):
    """O tamanho da arma a partir do cabo: os golpes e o teste deles contam com ele."""
    from mathutils import Vector

    grip, spin = cabo(who)
    pts = [spin.inverted() @ (Vector(p) - grip) for label, t in vestido(who) if label.startswith("HandR") and "(corpo)" not in label and label not in MAO for p in t]
    far, near, half = ARMAS[who]
    assert abs(max(p.y for p in pts) - far) < 0.06 and -min(p.y for p in pts) <= near + 0.06, (who, round(max(p.y for p in pts), 2), round(-min(p.y for p in pts), 2))
    assert abs(max(abs(p.x) for p in pts) - half) < 0.08, (who, round(max(abs(p.x) for p in pts), 2))


@pytest.mark.parametrize("who", [w for w in TODOS if w not in SEM_ARMA])
def test_the_hand_closes_around_the_handle(who):
    """A mão segura a arma de verdade: o cabo passa por dentro dela, e em volta dele há dedo por todos os lados (por cima, por baixo, por dentro e por fora)."""
    from mathutils import Vector

    grip, spin = cabo(who)
    hand = [t for label, t in vestido(who) if label in MAO]
    held = tree([t for label, t in vestido(who) if label.startswith("HandR") and "(corpo)" not in label and label not in MAO])
    bvh, walls = tree(hand), 0
    for k in range(12):
        a = 2 * math.pi * k / 12
        way = spin @ Vector((math.cos(a), 0, math.sin(a)))
        hit = [bvh.ray_cast(grip + spin @ Vector((0, y, 0)), way, 0.6)[0] is not None for y in (-0.2, 0.0, 0.2)]
        walls += any(hit)
    assert walls >= 10, ("a mão está aberta", walls)
    assert min(held.find_nearest(Vector(p))[3] for t in hand for p in t) < 0.06, "a arma não encosta na mão"


def test_a_silhouette_for_each_one():
    """De longe, um não se confunde com o outro: as sombras de frente (sem a arma), postas na mesma altura, uma em cima da outra. A conta é o pedaço que só um dos dois
    cobre, dentro do que os dois cobrem juntos."""
    from mathutils import Vector

    shade = {}
    for who in TODOS:
        faces = [t for label, t in vestido(who) if not label.startswith("HandR")]
        bvh, top = tree(faces), max(p[1] for t in faces for p in t)
        shade[who] = {(i, k) for i in range(-24, 25) for k in range(48) if bvh.ray_cast(Vector((i / 48 * top, (k + 0.5) / 48 * top, -9)), Vector((0, 0, 1)))[0] is not None}
        assert len(shade[who]) > 500
    for i, a in enumerate(TODOS):
        for b in TODOS[i + 1:]:
            apart = len(shade[a] ^ shade[b]) / len(shade[a] | shade[b])
            assert apart > 0.2, (a, b, round(apart, 3))
