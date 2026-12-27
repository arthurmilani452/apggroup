"""Os quatro atendentes das lojas grandes (art/blender/AtendentesBarraca.py, Config.VendorLook): o que cada um pesa vestido, o estrado do tamanho do Spot, a ficha igual ao
desenho (o tamanho, as cores, os rótulos do rosto e as peças que só aparecem num momento), nada abaixo do chão, sem buraco e sem nada solto, o olho sempre à vista, o que
vai na mão no lugar que os clipes pensam, e quatro silhuetas. O jeito de cada um se mexer fica no vendorclips_spec.luau."""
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
from test_segurancas_elite import NECK, SPOTS, names, numbers, tree  # noqa: E402

MODELO = {"Quiosque": "VenQuiosque", "Posto": "VenPosto", "Eletronicos": "VenEletronicos", "Joalheria": "VenJoalheria"}
TODOS = tuple(MODELO)
SOBEM = ("Quiosque", "Posto", "Eletronicos")  # quem fica em cima de um estrado, atrás do balcão (o da Joalheria fica no chão, na frente do dele)
EACH, STAND = (1500, 22), (400, 3)  # triângulos e peças da pessoa, com o que ela segura; e do estrado, por fora
STAND_WIDE = 3.4
MODELS = {name: ("AtendentesBarraca", EACH[0] + STAND[0], EACH[1] + STAND[1]) for name in MODELO.values()}
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL]|Stand)[A-Z][A-Za-z0-9]*$")
# o que vai na mão: o rótulo de cada coisa do VendorClips.Things, na ordem dele
COISAS = {"Quiosque": ("HandRCoco", "HandLAbano"), "Posto": (), "Eletronicos": ("HandRCapa", "HandLCapa"), "Joalheria": ("HandLBandeja", "HandLTampa")}


def _text(path):
    with open(os.path.join(SHARED, path), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A linha de cada um no Config.VendorLook.People, em texto."""
    look = re.search(r"^Config\.VendorLook = \{\n(.*?)^\}", _text("Config.luau"), re.S | re.M).group(1)
    people = re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)
    return {re.search(r'Id = "(\w+)"', p).group(1): p for p in people}


def lugar(who):
    return {k: float(v) for k, v in re.findall(r"(U|Back|Up) = (-?[\d.]+)", re.search(r"Spot = \{([^{}]*)\}", ficha()[who]).group(1))}


def momentos(who):
    """Os rótulos que nascem escondidos e só aparecem num trecho de um clipe (Props)."""
    return set(re.findall(r'Label = "(\w+)"', ficha()[who]))


def roupa(who):
    """O que ele veste do corpo de todos: { parte: [peça, cor, ...] }, o dele por cima do comum."""
    common = re.search(r"^Config\.PedestrianLook = \{\n.*?^\tWear = \{\n(.*?)^\t\},", _text("Config.luau"), re.S | re.M).group(1)
    base = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", common)}
    own = re.search(r"\bWear = \{(.*)\},\n", ficha()[who]).group(1)
    return base | {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(rf"\b({'|'.join(SPOTS)}|Mouth) = \{{([^{{}}]*)\}}", own)}


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("AtendentesBarraca")


def coisas(who):
    """O lado, o giro e o meio de cada coisa que ele segura, como os clipes sabem: [(lado, giro, meio)]."""
    text = _text("VendorClips.luau")
    order = re.search(r"VendorClips\.Things = \{(.*?)\} ::", text, re.S).group(1)
    out = []
    for name in re.findall(r"\w+", re.search(rf"\b{who} = \{{([^{{}}]*)\}}", order).group(1)):
        row = re.search(rf"^local {name}: Thing = \{{ Side = \"(\w+)\", Grip = \{{([^{{}}]*)\}}, Mid = \{{([^{{}}]*)\}} \}}", text, re.M)
        out.append((row.group(1), *([float(v) for v in row.group(k).split(",")] for k in (2, 3))))
    return out


_corpo, _vestido = {}, {}


def vestido(who, stand=False):
    """Ele de pé, do tamanho do jogo: [(rótulo, [3 pontos])], o corpo de todos e as peças dele (stand: só o estrado)."""
    if who not in _vestido:
        tall, wide, head = script().SIZES[who]

        def place(label, v, mirror=False):
            x, y, z = (-v.x if mirror else v.x), v.y, v.z
            if label.startswith("Stand"):
                return (x, y, z)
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
                triangulate(g["bm"], faces=g["bm"].faces)
                add(g["label"], [[v.co.copy() for v in f.verts] for f in g["bm"].faces])
        _vestido[who] = out
    return [row for row in _vestido[who] if row[0].startswith("Stand") == stand]


def limb(label):
    return re.match(r"Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL]|Stand", label).group(0)


# ------------------------------------------------------------------------------------------------------------------------- os modelos


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"


def test_script_builds_what_models_json_says():
    check_script("AtendentesBarraca", MODELS)


# ------------------------------------------------------------------------------------------------------------------------- cada um


@pytest.mark.parametrize("who", TODOS)
def test_the_weight_of_each_one(who):
    """O que cada um tem de dele, com o que segura; e o estrado, por fora dessa conta."""
    mine, stand = script().weight(build(MODELO[who], MODELS))
    assert mine[0] <= EACH[0] and mine[1] <= EACH[1], (who, mine)
    assert stand[0] <= STAND[0] and stand[1] <= STAND[1] and (stand[0] > 0) == (who in SOBEM), (who, stand)


@pytest.mark.parametrize("who", SOBEM)
def test_the_stand_goes_from_the_floor_to_the_feet(who):
    """O estrado tem a altura do Spot, cabe atrás do balcão e o pé pisa nele inteiro."""
    lo, hi = box([p for _, t in vestido(who, stand=True) for p in t])
    up = lugar(who)["Up"]
    assert script().RISE[who] == up
    assert abs(lo[1] + up) < 0.03 and -0.03 < hi[1] < 0.005, (lo, hi)
    assert hi[0] - lo[0] <= STAND_WIDE + 0.01 and hi[2] - lo[2] <= STAND_WIDE + 0.01, (lo, hi)
    top = tree([t for _, t in vestido(who, stand=True)])
    pytest.importorskip("bpy")
    from mathutils import Vector

    soles = [Vector(p) for label, t in vestido(who) if label.startswith("Foot") for p in t if p[1] < 0.05]
    held = sum(top.ray_cast(p + Vector((0, 0.3, 0)), Vector((0, -1, 0)), 0.5)[0] is not None for p in soles)
    assert held >= 0.9 * len(soles), (who, held, len(soles))


@pytest.mark.parametrize("who", TODOS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho, a cara e as peças de um momento só existem no modelo, e a roupa existe no corpo."""
    sheet, name = ficha()[who], MODELO[who]
    assert list(ficha()) == list(TODOS)
    assert re.search(r'Model = "(\w+)"', sheet).group(1) == name and re.search(r'Kind = "(\w+)"', sheet).group(1) == who
    assert (*numbers(sheet, "Scale"), float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))) == script().SIZES[who]
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert "Eyes = true" in sheet and {"HeadOlho", "HeadPupila"} <= got
    calm = names(sheet, "Calm") if " Calm = " in sheet else []  # (a sobrancelha do Monsieur Quilate é da cor do cabelo e vai com ele)
    face = {re.search(r'Scream = "(\w+)"', sheet).group(1), *names(sheet, "Wink"), *calm}
    assert face <= got and names(sheet, "Wink") == ["HeadPisca", "HeadPiscaRisco"], sorted(face - got)
    assert momentos(who) <= got, sorted(momentos(who) - got)
    assert not re.search(r"\b(Tool|Swing|Angry) = ", sheet), "atendente não bate em ninguém"
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    colors = re.search(r"Colors = \{(.*)\},\n", sheet).group(1)
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", colors), (spot, color)


@pytest.mark.parametrize("who", TODOS)
def test_nothing_below_the_feet(who):
    lo = min(p[1] for _, t in vestido(who) for p in t)
    assert -0.03 <= lo <= 0.02, lo


def versos(shown, aim, rays):
    """De uns tantos lados, olhando para as faces `aim`: quantas vezes aparece alguma face, e onde ela está de costas."""
    from mathutils import Vector

    triangles, tags = [t for _, t in shown], [label for label, _ in shown]
    bvh = tree(triangles)
    normals = [(Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)) for a, b, c in triangles]
    lo, hi = (Vector(v) for v in box([Vector(p) for t in triangles for p in t]))
    rng, bad, total = random.Random(5), [], 0
    for _ in range(rays):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
        eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
        eye.y = max(eye.y, 0.3)
        a, b, c = (Vector(p) for p in triangles[aim[rng.randrange(len(aim))]])
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = bvh.ray_cast(eye, look)
        if where is None or normals[index].length < 1e-9:
            continue
        total += 1
        # (a folha e o abano têm as duas faces no mesmo lugar: a que está de costas não conta quando a outra está ali)
        if look.dot(normals[index].normalized()) > 0.05 and not any(look.dot(normals[i]) < 0 for _, _, i, _ in bvh.find_nearest_range(where, 0.004)):
            bad.append((tags[index], [round(v, 2) for v in where]))
    return total, bad


@pytest.mark.parametrize("who", TODOS)
def test_dressed_without_holes(who):
    """Vestido e de pé, de nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    pytest.importorskip("bpy")
    shown = [(label, t) for label, t in vestido(who) if label not in momentos(who)]
    total, bad = versos(shown, range(len(shown)), 9000)
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


@pytest.mark.parametrize("who", TODOS)
def test_the_pieces_of_a_moment_have_no_holes(who):
    """E cada peça de hora marcada (o topete, a bandeja, o diamante, a bochecha...), quando aparece, também está inteira."""
    pytest.importorskip("bpy")
    body = [(label, t) for label, t in vestido(who) if label not in momentos(who)]
    for piece in sorted(momentos(who)):
        shown = body + [(label, t) for label, t in vestido(who) if label == piece]
        total, bad = versos(shown, range(len(body), len(shown)), 1500)
        bad = [b for b in bad if b[0] == piece]
        assert total > 1100 and len(bad) <= 0.006 * total, (piece, len(bad), total, bad[:14])


@pytest.mark.parametrize("who", TODOS)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dele."""
    pytest.importorskip("bpy")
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
    loose = []
    for k, (label, faces) in enumerate(islands):
        rest = [f for other, fs in parts.items() if "(corpo)" in other and limb(other) == limb(label) for f in fs]
        rest += [f for n, (other, fs) in enumerate(islands) if n != k and limb(other) == limb(label) for f in fs]
        bvh = tree(rest)
        gap = min(bvh.find_nearest(p)[3] for f in faces for p in (*f, sum(f, Vector()) / 3))
        if gap > 0.03:
            loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who", TODOS)
def test_the_eyes_are_always_in_sight(who):
    """De frente, de lado e do alto da câmera, o que se vê no lugar da pupila é a pupila: nada de aba, franja, cílio ou fone na frente do olho."""
    pytest.importorskip("bpy")
    from mathutils import Vector

    shown = [(label, t) for label, t in vestido(who) if not label.startswith("HeadPisca") and label not in momentos(who)]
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
    pytest.importorskip("bpy")
    from mathutils import Vector

    lid = tree([t for label, t in vestido(who) if label.startswith("HeadPisca")])
    pupil = [Vector(p) for label, t in vestido(who) if label == "HeadPupila" for p in t if p[0] > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    assert min(p[0] for label, t in vestido(who) if label.startswith("HeadPisca") for p in t) > -0.06, "o olho esquerdo continua aberto"


@pytest.mark.parametrize("who", TODOS)
def test_what_he_holds_is_where_the_clips_think(who):
    """O giro e o meio do que vai na mão são os do VendorClips (senão a coisa apareceria torta, ou longe da boca), e a mão encosta nela."""
    pytest.importorskip("bpy")
    from mathutils import Matrix, Vector

    tall, wide, _ = script().SIZES[who]
    rows_ = coisas(who)
    assert len(rows_) == len(COISAS[who])
    for (side, turn, middle), label in zip(rows_, COISAS[who]):
        k = 1 if side == "Right" else -1
        assert label.startswith("HandR" if k > 0 else "HandL")
        palm = Vector((k * wide, 1.65 * tall, 0))
        spin = Matrix.Rotation(math.radians(turn[0]), 3, "X") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[2]), 3, "Z")
        faces = [t for name, t in vestido(who) if name == label]
        pts = [spin.inverted() @ (Vector(p) - palm) for t in faces for p in t]
        lo, hi = box(pts)
        if any(middle):
            gap = max(abs((lo[i] + hi[i]) / 2 - middle[i]) for i in range(3))
            assert gap < 0.16, (who, label, [round((lo[i] + hi[i]) / 2, 2) for i in range(3)], middle)
        fist = [t for name, t in vestido(who) if name == limb(label) + "(corpo)"]
        held = tree([t for name, t in vestido(who) if limb(name) == limb(label) and "(corpo)" not in name])
        near = min(held.find_nearest(Vector(p))[3] for t in fist for p in t)
        assert near < 0.06, (who, label, "a mão não encosta no que segura", round(near, 2))


def test_the_wheel_of_the_clips_is_the_one_of_the_counter():
    """A Rosinha dirige o volante do BalcaoPosto: o lugar, o raio e a inclinação dele no VendorClips (e o meio dele no Spot dela) são os do desenho do balcão."""
    with open(os.path.join(HERE, "..", "art", "blender", "SalaoPosto.py"), encoding="utf-8") as f:
        drawn = f.read()
    x, high, z, tilt = (float(v) for v in re.search(r"at = k\.at\(\((-?[\d.]+), ([\d.]+), ([\d.]+)\), \(([\d.]+), 0, 0\)\)\n\s+at\.torus\(\"Borracha\"", drawn).groups())
    radius, cab = float(re.search(r"at\.torus\(\"Borracha\", RUBBER, ([\d.]+)", drawn).group(1)), float(re.search(r"^CAB = ([\d.]+)", drawn, re.M).group(1))
    row = re.search(r"^local WHEEL = \{(.*)\}$", _text("VendorClips.luau"), re.M).group(1)
    wheel = {k: [float(n) for n in v.strip("{} ").split(",")] for k, v in re.findall(r"(\w+) = (\{[^{}]*\}|[\d.]+)", row)}
    s, c = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
    want = {"High": [high], "Deep": [z - cab], "Radius": [radius], "Up": [s, -c], "Face": [c, s]}
    assert set(wheel) == set(want)
    for key, numbers_ in want.items():
        assert all(abs(a - b) < 0.01 for a, b in zip(wheel[key], numbers_)), (key, wheel[key], numbers_)
    assert abs(lugar("Posto")["U"] - x) < 0.05


def test_four_silhouettes():
    """De longe, um não se confunde com o outro: a altura e a largura de cada faixa do corpo, sem o que vai na mão."""
    shape, top = {}, {}
    for who in TODOS:
        pts = [p for label, t in vestido(who) if not label.startswith("Hand") for p in (*t, tuple(sum(q[k] for q in t) / 3 for k in range(3)))]
        top[who] = max(p[1] for p in pts)
        shape[who] = [max([abs(p[0]) for p in pts if k / 12 <= p[1] / top[who] <= (k + 1) / 12] or [0]) / top[who] for k in range(12)]
    for i, a in enumerate(TODOS):
        for b in TODOS[i + 1:]:
            gap = sum(abs(x - y) for x, y in zip(shape[a], shape[b])) / 12
            assert gap > 0.03, (a, b, round(gap, 3))
