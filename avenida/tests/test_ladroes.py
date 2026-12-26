"""Os três ladrões rivais (art/blender/Ladroes.py, Config.RivalLook): o peso, os rótulos que o jogo procura, o tamanho igual ao da ficha, a roupa sem buraco
e sem nada solto, a silhueta de cada um e o saco. O jeito de cada um se mexer fica no rivalclips_spec.luau."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_script, check_solid, check_stats, labels, points, rows  # noqa: E402

PESSOAS = ("MaoLeve", "Fumaca", "Pantufa")
# nome: (script, teto de triângulos, máximo de peças sem a Pivot)
LADROES = {f"Lad{p}": ("Ladroes", 1600, 34) for p in PESSOAS}
SACOS = {f"Saco{p}": ("Ladroes", 700, 8) for p in PESSOAS}
MODELS = LADROES | SACOS
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
SPOT = {"Torso": "Torso", "Hip": "Hip", "Arm": "Arm", "Fore": "Fore", "Hand": "Hand", "Leg": "Leg", "Shin": "Shin", "Foot": "Foot"}  # do Wear para o rótulo


def _text():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A linha de cada um no Config.RivalLook.People, em texto."""
    look = re.search(r"^Config\.RivalLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)
    people = re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)
    return {re.search(r'Id = "(\w+)"', p).group(1): p for p in people}


def _wear(text):
    out = {}
    for block in re.findall(r"\bWear = \{(.*?)\},?\n", text, re.S):
        for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", block):
            out[key] = re.findall(r'"(\w+)"', items)
    return out


def roupa(who):
    """O que ele veste do corpo de todos: { parte: [peça, cor, ...] }, o dele por cima do comum."""
    common = re.search(r"^Config\.PedestrianLook = \{\n.*?^\tWear = \{\n(.*?)^\t\},", _text(), re.S | re.M).group(1)
    base = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", common)}
    own = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", ficha()[who].split("Bag = ")[0])}
    return base | own


def numbers(text, key):
    return [float(v) for v in re.search(rf"\b{key} = \{{([^{{}}]*)\}}", text).group(1).split(",")]


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("Ladroes")


def vestido(who):
    """Ele de pé, do tamanho do jogo: [(rótulo, [3 pontos])], o corpo de todos e as peças dele."""
    L = script()
    P = sys.modules["Pedestres"]
    tall, wide, head = L.SIZES[who]
    neck = 3.4

    def place(label, v, mirror=False):
        x, y, z = (-v.x if mirror else v.x), v.y, v.z
        if label.startswith("Head"):
            return (x * head, neck * tall + (y - neck) * head, z * head)
        return (x * wide, y * tall, z * wide)

    if "corpo" not in _corpo:
        _corpo["corpo"] = [(g["label"], [[v.co.copy() for v in f.verts] for f in g["bm"].faces]) for g in P.build(["PedCorpo"])[0].groups.values() if g["label"] != "Pivot"]
    out = []

    def add(label, faces, mirror=False):
        for f in faces:
            pts = [place(label, v, mirror) for v in f]
            pts = pts[::-1] if mirror else pts
            out.extend((label, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    kit = {}
    for label, faces in _corpo["corpo"]:
        kit.setdefault(label, []).extend(faces)
    add("Head(corpo)", kit["Cabeca"])
    for spot, pieces in roupa(who).items():
        for piece in pieces[::2] if spot in SPOT else []:
            for side in ("",) if spot in ("Torso", "Hip") else ("R", "L"):
                add(f"{spot}{side}(corpo)", kit[piece], side == "L")
    for g in build(f"Lad{who}", MODELS).groups.values():
        if g["label"] != "Pivot":
            add(g["label"], [[v.co for v in f.verts] for f in g["bm"].faces])
    return out


_corpo = {}


# ------------------------------------------------------------------------------------------------------------------------------- os seis


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("Ladroes", MODELS)


# ------------------------------------------------------------------------------------------------------------------------------- os três


@pytest.mark.parametrize("who", PESSOAS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; os olhos, a boca que grita e o olho fechado da ficha existem no modelo; e tudo começa pelo membro."""
    sheet, name = ficha()[who], f"Lad{who}"
    assert list(ficha()) == list(PESSOAS), "a ordem dos três é contrato"
    tall, wide = numbers(sheet, "Scale")
    head = float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))
    assert (tall, wide, head) == script().SIZES[who]
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    wanted = {"HeadOlho", "HeadPupila", re.search(r'Scream = "(\w+)"', sheet).group(1), *re.findall(r'"(\w+)"', re.search(r"Wink = \{([^{}]*)\}", sheet).group(1))}
    assert "Eyes = true" in sheet and {"HeadPisca", "HeadPiscaRisco"} <= wanted <= got, sorted(wanted - got)
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", re.search(r"Colors = \{(.*?)\} \},", sheet).group(1) + " }"), (spot, color)


@pytest.mark.parametrize("who", PESSOAS)
def test_nothing_below_the_ground(who):
    lo = min(p[1] for _, t in vestido(who) for p in t)
    assert -0.03 <= lo <= 0.02, lo


def _tree(faces):
    from mathutils.bvhtree import BVHTree

    pts, polys = [], []
    for f in faces:
        polys.append(list(range(len(pts), len(pts) + len(f))))
        pts += f
    return BVHTree.FromPolygons(pts, polys)


@pytest.mark.parametrize("who", PESSOAS)
def test_dressed_without_holes(who):
    """Vestido e de pé, de nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    from mathutils import Vector

    triangles = [t for _, t in vestido(who)]
    names = [label for label, _ in vestido(who)]
    tree = _tree(triangles)
    normals = [(Vector(b) - Vector(a)).cross(Vector(c) - Vector(a)) for a, b, c in triangles]
    lo, hi = Vector(box([Vector(p) for t in triangles for p in t])[0]), Vector(box([Vector(p) for t in triangles for p in t])[1])
    rng, bad, total = random.Random(5), [], 0
    for _ in range(9000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
        eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
        eye.y = max(eye.y, 0.3)
        a, b, c = (Vector(p) for p in triangles[rng.randrange(len(triangles))])
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = tree.ray_cast(eye, look)
        if where is None or normals[index].length < 1e-9:
            continue
        total += 1
        if look.dot(normals[index].normalized()) > 0.05:
            bad.append((names[index], [round(v, 2) for v in where]))
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


@pytest.mark.parametrize("who", PESSOAS)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dele."""
    from mathutils import Vector

    parts = {}
    for label, t in vestido(who):
        parts.setdefault(label, []).append([Vector(p) for p in t])
    # os pedaços de cada rótulo que não se tocam contam em separado
    islands = []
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
        if gap > 0.03:
            loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who,covers", [("MaoLeve", ("HeadTouca", "HeadBarra")), ("Fumaca", ("HeadCabelo", "HeadCabeloAlto")), ("Pantufa", ("HeadGorro",))])
def test_no_skin_through_the_hat(who, covers):
    """O gorro e o cabelão cobrem o crânio: nenhum ponto das faces de fora fica por dentro dele."""
    P = importlib.import_module("Pedestres") if script() else None
    from mathutils import Vector

    middle, bad = Vector((0, P.HEAD_Y, 0)), []
    for g in build(f"Lad{who}", MODELS).groups.values():
        for f in g["bm"].faces if g["label"] in covers else []:
            c = f.calc_center_median()
            if f.normal.dot((c - middle).normalized()) < 0.5 or c.y < P.HEAD_Y - 0.3 or any(P.sunk(v.co, 0.0) > 0.001 for v in f.verts):
                continue
            for p in (c, *((a.co + b.co) / 2 for a, b in zip(f.verts, [*f.verts[1:], f.verts[0]]))):
                if P.sunk(p, 0.0) > 0.004:
                    bad.append((g["label"], [round(v, 2) for v in p]))
    assert not bad, bad[:6]


@pytest.mark.parametrize("who", PESSOAS)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some."""
    from mathutils import Vector

    m = build(f"Lad{who}", MODELS)
    lid = _tree([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] in ("HeadPisca", "HeadPiscaRisco") for f in g["bm"].faces])
    pupil = [p for p in points(m, "HeadPupila") if p.x > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    lo, hi = box(points(m, "HeadPisca"))
    assert lo[0] > -0.06, "o olho esquerdo continua aberto"


def test_three_silhouettes():
    """De longe, um não se confunde com o outro: a altura, a largura de cada faixa do corpo e o que mais chama a atenção em cada um."""
    size, shape = {}, {}
    for who in PESSOAS:
        pts = [p for _, t in vestido(who) for p in (*t, tuple(sum(q[k] for q in t) / 3 for k in range(3)))]
        top = max(p[1] for p in pts)
        size[who] = (top, max(abs(p[0]) for p in pts), max(p[2] for p in pts) - min(p[2] for p in pts))
        shape[who] = [max(abs(p[0]) for p in pts if k / 12 <= p[1] / top <= (k + 1) / 12) / top for k in range(12)]
    for a in range(3):
        for b in range(a + 1, 3):
            one, two = shape[PESSOAS[a]], shape[PESSOAS[b]]
            assert sum(abs(x - y) for x, y in zip(one, two)) / 12 > 0.035, (PESSOAS[a], PESSOAS[b], [round(x - y, 2) for x, y in zip(one, two)])
    # o ombro: o comprido, a baixinha e o largo
    SIZES = script().SIZES
    shoulder = {who: 3.4 * SIZES[who][0] for who in PESSOAS}
    assert shoulder["MaoLeve"] > 1.2 * shoulder["Pantufa"] > 1.4 * shoulder["Fumaca"]
    # a luvona, a nuvem e a barriga
    luva, mao = box(points(build("LadMaoLeve", MODELS), "HandRLuva")), rows()["PedCorpo"]
    assert mao and (luva[1][1] - luva[0][1]) * SIZES["MaoLeve"][0] > 0.9, luva
    nuvem = box(points(build("LadFumaca", MODELS), "HeadCabelo", "HeadCabeloAlto"))
    assert nuvem[1][0] - nuvem[0][0] > 2.6 and nuvem[1][1] - nuvem[0][1] > 2.2, "o cabelão é maior que a cabeça"
    barriga = box(points(build("LadPantufa", MODELS), "TorsoRegata", "TorsoPele"))
    assert -barriga[0][2] * SIZES["Pantufa"][1] > 1.2, "a barriga chega na frente dele"


# ------------------------------------------------------------------------------------------------------------------------------- os sacos


@pytest.mark.parametrize("who", PESSOAS)
def test_sacks(who):
    """A origem é o nó: a nota sai por cima dele, a barriga pende para baixo e para trás, e o fundo bate com o Floor da ficha (o saco em pé no chão)."""
    name = f"Saco{who}"
    m = build(name, MODELS)
    assert {"Saco", "Corda", "Nota", "Cifrao", "Remendo"} <= labels(name), labels(name)
    lo, hi = box(points(m))
    floor = numbers(ficha()[who], "Floor")
    assert abs(lo[1] + floor[1]) <= 0.04, (lo[1], floor)
    assert box(points(m, "Nota"))[1][1] > 0.45, "a nota sai da boca"
    knot = box(points(m, "Corda"))
    assert all(abs((knot[0][k] + knot[1][k]) / 2) < 0.02 for k in range(3)), "a origem fica no nó, onde a mão segura"
    belly = [p for p in points(m, "Saco") if p.y < 0.4 * lo[1]]
    assert sum(p.z for p in belly) / len(belly) > 0.25, "a barriga cai para trás (+Z)"
    assert box(points(m, "Cifrao"))[1][2] > 0.9 * hi[2], "o cifrão fica nas costas do saco, para quem corre atrás"


def test_the_big_sack_is_really_big():
    size = {}
    for who in PESSOAS:
        lo, hi = box(points(build(f"Saco{who}", MODELS), "Saco"))
        size[who] = math.prod(hi[k] - lo[k] for k in range(3))
    assert size["Pantufa"] > 2.5 * max(size["MaoLeve"], size["Fumaca"]), size


@pytest.mark.parametrize("name", sorted(SACOS))
def test_sacks_light_and_solid(name):
    check_solid(name, build(name, MODELS))
