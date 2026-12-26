"""Os três ladrões rivais (art/blender/Ladroes.py, Config.RivalLook): o peso, os rótulos que o jogo procura, o tamanho igual ao da ficha, a roupa sem buraco
e sem nada solto, a silhueta de cada um e o saco; o canto da casa de cada um, o monte de sacos e o que cada um tem na mão (art/blender/CantosRivais.py); as
figurinhas (art/icones_rivais.py) e os sons (art/sons/rivais.py). O jeito de cada um se mexer fica no rivalclips_spec.luau."""
import importlib
import importlib.util
import math
import os
import random
import re
import shutil
import sys

import numpy as np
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


def test_soft_shading():
    """A sombra macia vai no arquivo do modelo: o cabelo é uma nuvem (e não um cristal) e os dedos da luva são redondos (e não papel amassado): quase todo
    ponto deles tem uma normal só, virada para fora."""
    fresh = {m.name: m for m in script().build()}
    for name, labels in (("LadFumaca", ("HeadCabelo", "HeadCabeloAlto")), ("LadMaoLeve", ("HandRLuva", "HandLLuva"))):
        m = fresh[name]
        order = [m.groups[key]["label"] for key in sorted(m.groups)]
        objects = dict(zip(order, m.realize()))
        for label in labels:
            mesh = objects[label].data
            seen, along = {}, []
            for face in mesh.polygons:
                for k in face.loop_indices:
                    n = mesh.corner_normals[k].vector.copy()
                    along.append(n.dot(face.normal))
                    seen.setdefault(mesh.loops[k].vertex_index, []).append(n)
            assert sum(along) / len(along) > 0.75 and sum(1 for d in along if d < 0) < 0.03 * len(along), (label, "normal virada para dentro")  # só a beirada do rosto dobra
            one = sum(1 for ns in seen.values() if all(n.dot(ns[0]) > 0.999 for n in ns))
            assert one >= (0.75 if "Luva" in label else 0.9) * len(seen), (label, one, len(seen))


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


# ------------------------------------------------------------------------------------------- os cantos da casa, o monte e o que vai na mão


# nome: (script, teto do desenho, máximo de peças sem a Pivot); o que vai para o Roblox, já sem as faces que ninguém vê, tem o teto do LEVE
CANTOS = {f"Canto{p}": ("CantosRivais", 3000, 28) for p in PESSOAS}
MONTE = {"MonteSacos": ("CantosRivais", 1500, 15)}
NA_MAO = {"NotasMaoLeve": ("CantosRivais", 260, 4), "LequeFumaca": ("CantosRivais", 260, 4), "PizzaPantufa": ("CantosRivais", 260, 4)}
CASA = CANTOS | MONTE | NA_MAO
LEVE = dict.fromkeys(CANTOS, 2600) | {"MonteSacos": 1300} | dict.fromkeys(NA_MAO, 250)
ROOM = (13.0, 9.0, 9.0)  # largura, altura, fundo: o canto cabe no palco redondo


def canto(who):
    """O Corner da ficha: (modelo, onde fica o dono, o giro, o texto do que vai na mão)."""
    text = re.search(r"\bCorner = \{\n(.*?)^\t\t\t\},", ficha()[who], re.S | re.M).group(1)
    here, hold = text.split("Hold = ")
    return re.search(r'Model = "(\w+)"', here).group(1), numbers(here, "At"), float(re.search(r"Yaw = (-?[\d.]+)", here).group(1)), hold


def _islands(m):
    """Os pedaços soltos do modelo (faces ligadas pelos vértices): [(rótulo, [[3 ou mais pontos]])]."""
    out = []
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        left = set(g["bm"].faces)
        while left:
            grow, group = [left.pop()], []
            while grow:
                f = grow.pop()
                group.append([v.co.copy() for v in f.verts])
                for v in f.verts:
                    for o in v.link_faces:
                        if o in left:
                            left.discard(o)
                            grow.append(o)
            out.append((g["label"], group))
    return out


@pytest.mark.parametrize("name", sorted(CASA))
def test_house_stats(name):
    check_stats(name, CASA)
    assert rows()[name]["triangles"] <= LEVE[name], (rows()[name]["triangles"], LEVE[name])


def test_house_script_builds_what_models_json_says():
    check_script("CantosRivais", CASA)


@pytest.mark.parametrize("name", sorted(CASA))
def test_house_solid(name):
    check_solid(name, build(name, CASA))


@pytest.mark.parametrize("who", PESSOAS)
def test_corner_fits_the_stage(who):
    """O canto cabe em 13 x 9 x 9, no meio do palco, e nada fica debaixo do chão; o dono fica dentro dele, de frente para a praça."""
    name, at, yaw, _ = canto(who)
    assert name == f"Canto{who}"
    lo, hi = box(points(build(name, CASA)))
    assert all(-ROOM[k] / 2 <= lo[k] and hi[k] <= ROOM[k] / 2 for k in (0, 2)) and -0.03 <= lo[1] <= 0.03 and hi[1] <= ROOM[1], (lo, hi)
    assert at[1] == 0 and abs(at[0]) < 3 and abs(at[2]) < 3 and abs(yaw) <= 20, (at, yaw)


@pytest.mark.parametrize("name", sorted(CANTOS | MONTE))
def test_nothing_floats(name):
    """Tudo se apoia: cada pedaço está no chão ou encosta em alguma coisa que está."""
    from mathutils import Vector

    islands = _islands(build(name, CASA))
    trees = [_tree(faces) for _, faces in islands]
    held = {k for k, (_, faces) in enumerate(islands) if min(p.y for f in faces for p in f) <= 0.03}
    grow = list(held)
    assert held
    while grow:
        k = grow.pop()
        for n in range(len(islands)):
            if n in held:
                continue
            touch = trees[k].overlap(trees[n]) or any(trees[k].find_nearest(q)[3] <= 0.03 for f in islands[n][1] for q in (*f, sum(f, Vector()) / len(f)))
            if touch:
                held.add(n)
                grow.append(n)
    loose = [(islands[n][0], [round(v, 2) for v in islands[n][1][0][0]]) for n in range(len(islands)) if n not in held]
    assert not loose, loose


@pytest.mark.parametrize("who", PESSOAS)
def test_the_owner_fits_in_the_corner(who):
    """Quem senta tem o assento na altura que o Rest pede (RivalClips.Seat); quem fica em pé não está dentro de nada."""
    from mathutils import Vector

    name, at, yaw, _ = canto(who)
    m = build(name, CASA)
    tree = _tree([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] != "Pivot" for f in g["bm"].faces])
    with open(os.path.join(SHARED, "RivalClips.luau"), encoding="utf-8") as f:
        seats = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"^RivalClips\.Seat = \{([^}]*)\}", f.read(), re.M).group(1))}
    assert sorted(seats) == ["Fumaca", "Pantufa"]
    if who in seats:
        assert sys.modules["CantosRivais"].SEAT[who] == tuple(at), "a ficha e o desenho falam do mesmo lugar"
        turn = math.radians(yaw)
        for x, z in ((-0.4, 0.2), (0.4, 0.2), (0, 0.5)):
            p = Vector((at[0] + x * math.cos(turn) + z * math.sin(turn), 2.0, at[2] - x * math.sin(turn) + z * math.cos(turn)))
            hit = tree.ray_cast(p, Vector((0, -1, 0)))[0]
            assert hit is not None and abs(hit.y - seats[who]) <= 0.25, (hit, seats[who])
    else:
        for k in range(24):
            for y in (0.4, 1.5, 3.0, 4.5, 6.0):
                way = Vector((math.cos(math.radians(15 * k)), 0, math.sin(math.radians(15 * k))))
                hit = tree.ray_cast(Vector((at[0], y, at[2])), way, 0.95)[0]
                assert hit is None, [round(v, 2) for v in hit]


def planta(who):
    """As caixas (Solid) e a saída (Out) da ficha, no quadro do palco."""
    text = re.search(r"\bCorner = \{\n(.*?)^\t\t\t\},", ficha()[who], re.S | re.M).group(1)
    return [[tuple(float(v) for v in row.split(",")) for row in re.findall(r"\{ (-?[\d.][-\d., ]*) \}", re.search(rf"^\t+{key} = (.*?\}}) \}},", text, re.M).group(1))] for key in ("Solid", "Out")]


def _dots(m, skip=(), low=0.65, high=5.9):
    """Pontos do desenho, de 0,2 em 0,2 studs, na altura em que alguém esbarra: [(rótulo, x, y, z)]."""
    out = []
    for g in m.groups.values():
        if g["label"] == "Pivot" or g["label"].startswith(tuple(skip) or ("Pivot",)):
            continue
        for f in g["bm"].faces:
            a, *rest = [v.co for v in f.verts]
            for b, c in zip(rest, rest[1:]):
                n = max(1, math.ceil(max((a - b).length, (b - c).length, (c - a).length) / 0.2))
                for i in range(n + 1):
                    for j in range(n + 1 - i):
                        p = a + (b - a) * (i / n) + (c - a) * (j / n)
                        if low < p.y < high:
                            out.append((g["label"], p.x, p.y, p.z))
    return out


def _gap(box, x, z):
    """A distância, vista de cima, de um ponto até a caixa."""
    return math.hypot(max(box[0] - x, 0, x - box[1]), max(box[2] - z, 0, z - box[3]))


PANO = ("Camisa", "Meia", "Pregador", "Pau", "Franja", "Luz")  # o que não segura ninguém: a roupa e o arame do varal e a franja do abajur...
GARRAFA = (3.1, -1.75)  # ...e a garrafa ao lado das pizzas
CORPO = dict(MaoLeve=1.0, Fumaca=1.0, Pantufa=1.4)  # o raio de cada um, andando


@pytest.mark.parametrize("who", PESSOAS)
def test_the_boxes_hug_the_furniture(who):
    """As caixas invisíveis ficam em volta dos móveis: nenhuma parede no meio do nada, nenhum móvel de fora."""
    name, at, _, _ = canto(who)
    boxes, _ = planta(who)
    dots = _dots(build(name, CASA), high=9)
    assert 2 <= len(boxes) <= 5
    for box in boxes:
        x0, x1, z0, z1, top = box
        inside = [(x, y, z) for _, x, y, z in dots if x0 - 0.05 <= x <= x1 + 0.05 and z0 - 0.05 <= z <= z1 + 0.05]
        assert x0 < x1 and z0 < z1 and inside, box
        xs, ys, zs = zip(*inside)
        assert max(min(xs) - x0, x1 - max(xs), min(zs) - z0, z1 - max(zs)) <= 0.3, (box, min(xs), max(xs), min(zs), max(zs))
        assert 0.6 < top <= max(ys) + 0.3, (box, max(ys))
    seat = CORPO[who] + 0.3  # onde ele senta fica livre; a cúpula do abajur passa por cima da cabeça
    out = [d for d in dots if d[2] < 5.2 and not d[0].startswith(PANO) and (who != "Pantufa" or math.hypot(d[1] - GARRAFA[0], d[3] - GARRAFA[1]) > 0.6) and min(_gap(b, d[1], d[3]) for b in boxes) > 0.3 and max(abs(d[1] - at[0]), abs(d[3] - at[2])) > seat]
    assert not out, sorted({(d[0], round(d[1], 1), round(d[2], 1), round(d[3], 1)) for d in out})[:12]


@pytest.mark.parametrize("who", PESSOAS)
def test_the_way_out(who):
    """Do lugar dele até passar da beirada do palco, do lado da praça, o corpo não atravessa nenhuma caixa nem nenhum móvel."""
    name, at, _, _ = canto(who)
    boxes, path = planta(who)
    assert 1 <= len(path) <= 3 and math.hypot(*path[-1]) > 10 and -11.5 <= path[-1][1] <= -9.8
    dots = [(x, z) for _, x, _, z in _dots(build(name, CASA), ("Camisa", "Meia", "Pregador", "Sofa", "Poltrona"))]
    stops = [(at[0], at[2]), *path]
    for (x0, z0), (x1, z1) in zip(stops, stops[1:]):
        n = math.ceil(math.hypot(x1 - x0, z1 - z0) / 0.1)
        for k in range(n + 1):
            x, z = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n
            assert min(_gap(b, x, z) for b in boxes) >= CORPO[who] - 0.01, (x, z)
            near = min(math.hypot(x - a, z - b) for a, b in dots)
            assert near >= CORPO[who] - 0.02, (x, z, near)


def test_smoke_comes_out_of_the_spout():
    """O Fumo é o bico da chaleira, em cima do fogareiro e longe do rosto dela: é dali que o jogo solta o vapor."""
    m = build("CantoFumaca", CASA)
    lo, hi = box(points(m, "Fumo"))
    middle = [(a + b) / 2 for a, b in zip(lo, hi)]
    assert all(b - a < 0.6 for a, b in zip(lo, hi)), (lo, hi)
    assert min(math.dist(middle, p) for p in points(m, "Chaleira")) < 0.35
    assert middle[1] > box(points(m, "Liquinho"))[1][1] + 0.8 and math.hypot(middle[0], middle[2]) > 2.2, middle
    want = next(c for p, c in rows()["CantoFumaca"]["part_centers"].items() if p.startswith("Fumo_"))
    assert math.dist(want, middle) < 0.05


def test_the_pile_grows():
    """Um, dois ou três: cada passo aparece de longe, e o que sobra em cada um se segura sozinho."""
    m = build("MonteSacos", CASA)
    assert labels("MonteSacos") == {"Monte1", "Monte2", "Monte3"}
    steps = [box(points(m, *("Monte1", "Monte2", "Monte3")[:n])) for n in (1, 2, 3)]
    wide, tall = [hi[0] - lo[0] for lo, hi in steps], [hi[1] for _, hi in steps]
    assert wide[1] > 1.3 * wide[0] and tall[2] > 1.2 * tall[1], (wide, tall)
    assert wide[2] <= 5.5 and steps[2][1][2] - steps[2][0][2] <= 5.5 and tall[2] <= 4.0, (steps[2], wide)
    for n in (1, 2, 3):
        for label in ("Monte1", "Monte2", "Monte3")[:n]:
            assert box(points(m, label))[0][1] <= 0.03, label


@pytest.mark.parametrize("who", PESSOAS)
def test_what_the_owner_holds(who):
    """As notas, o leque e a pizza: a origem fica onde a mão segura e o tamanho é de coisa que cabe na mão."""
    *_, hold = canto(who)
    name = re.search(r'Model = "(\w+)"', hold).group(1)
    assert name in NA_MAO and re.search(r'Limb = "Hand[RL]"', hold) and len(numbers(hold, "At")) == len(numbers(hold, "Turn")) == 3
    lo, hi = box(points(build(name, CASA)))
    assert all(-1.6 <= a <= 0.3 and -0.3 <= b <= 1.7 for a, b in zip(lo, hi)), (lo, hi)


# ------------------------------------------------------------------------------------------------------------------------- as figurinhas


ICONES = ("rival_1", "rival_2", "rival_3", "rival_casa", "rival_saco", "rival_tonto")


@pytest.mark.parametrize("name", ICONES)
def test_icons(name):
    """512 x 512, fundo transparente, o desenho inteiro dentro do quadro e grande, e o nome esperando a ID no AssetIds."""
    from PIL import Image

    with Image.open(os.path.join(HERE, "..", "art", "icons", name + ".png")) as im:
        assert (im.size, im.mode) == ((512, 512), "RGBA")
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(at) == 0 for at in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 > 0 and y0 > 0 and x1 < 512 and y1 < 512 and max(x1 - x0, y1 - y0) >= 440, (x0, y0, x1, y1)
        colors = im.convert("RGB").resize((64, 64)).getcolors(4096)
        assert len(colors) > 200, "um desenho de verdade, não uma mancha"
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        assert re.search(rf'^\t{name} = "(rbxassetid://\d+)?",$', f.read(), re.M), f"{name} falta no AssetIds"


def test_the_icons_wear_the_same_clothes():
    """O busto da figurinha veste as peças e as cores da ficha: mudou uma, muda a outra."""
    pytest.importorskip("bpy")
    sys.path.insert(0, os.path.join(HERE, "..", "art"))
    import icones_rivais

    for who in PESSOAS:
        colors = {k: tuple(int(v) for v in c.split(",")) for k, c in re.findall(r"(\w+) = \{ ([\d, ]+) \}", re.search(r"Colors = \{(.*?)\} \},", ficha()[who]).group(1) + "}")}
        wear = roupa(who)
        assert icones_rivais.ROUPA[who]["Head"] == ("Cabeca", colors["Skin"])
        for spot in ("Torso", "Arm", "Fore", "Hand"):
            piece, color = wear[spot][:2]
            assert icones_rivais.ROUPA[who][spot] == (piece, colors[color]), (who, spot)


# ---------------------------------------------------------------------------------------------------------------------------------- os sons


SONS = os.path.join(HERE, "..", "art", "sons")
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _load_sons():
    """O rivais.py importa o make, o ui e o golpes da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    tools = ("make", "ui", "golpes")
    before, path = {n: sys.modules.get(n) for n in tools}, list(sys.path)
    try:
        for name in (*tools, "rivais"):
            spec = importlib.util.spec_from_file_location(name if name in tools else "sons_rivais", os.path.join(SONS, name + ".py"))
            module = importlib.util.module_from_spec(spec)
            if name in tools:
                sys.modules[name] = module
            spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = path
        for name, old in before.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


rivais = _load_sons()


def _hear(name):
    return rivais.make.decode(os.path.join(SONS, "rivais", name + ".ogg"))


def _tone(x, low, high):
    """A nota mais forte (Hz) entre duas frequências."""
    size = np.abs(np.fft.rfft(x[:, 0]))
    f = np.fft.rfftfreq(len(x), 1 / rivais.make.RATE)
    inside = (f >= low) & (f <= high)
    return float(f[inside][np.argmax(size[inside])])


def test_every_sound_key_has_a_file():
    assert set(rivais.SOUNDS) == set(rivais.KEYS) == set(rivais.LOUD)
    assert sorted(rivais.KEYS.values()) == ["RivalCai", "RivalFumaca", "RivalPassos", "RivalRi1", "RivalRi2", "RivalRi3", "RivalUi"]
    assert sorted(os.listdir(os.path.join(SONS, "rivais"))) == sorted(n + ".ogg" for n in rivais.SOUNDS)
    block = _text()[_text().index("Config.Sounds = {"):]
    keys = dict(re.findall(r'\b(\w+) = "([^"]*)"', block[:block.index("\n}")]))
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        ids = f.read()
    for name, key in rivais.KEYS.items():
        sent = re.search(rf'^\tsom_rival_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys.get(key) == (sent.group(1) if sent else ""), key  # vazia até o som subir; depois, o ID do arquivo dela


def test_the_link_of_the_sounds():
    config = 'Config.Sounds = {\n\tRivalUi = "", RivalCai = "",\n}\n'
    ids = 'return {\n\tsom_rival_ui = "rbxassetid://7",\n\tsom_golpe_cai = "rbxassetid://8",\n}\n'
    text, done = rivais.golpes.link(config, ids, rivais.KEYS, "som_rival_")
    assert done == ["RivalUi"] and text == 'Config.Sounds = {\n\tRivalUi = "rbxassetid://7", RivalCai = "",\n}\n'


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(rivais.SOUNDS))
def test_sounds_short_and_not_loud(name):
    x = _hear(name)
    got = rivais.make.measure(x)
    low, high = (-29, -25) if name == "passos" else (-19, -17)
    assert x.shape[1] == 1 and low <= got["I"] <= high and got["TP"] <= -2.5, (name, got)
    assert 0.35 <= len(x) / rivais.make.RATE <= 1.6, name


@needs_ffmpeg
def test_three_different_laughs():
    """O risinho agudo, a vilã no meio e a barriga grave: a nota de cada um não se confunde com a do outro."""
    notes = [_tone(_hear(f"ri{k}"), 80, 1200) for k in (1, 2, 3)]
    assert notes[0] > 1.15 * notes[1] and notes[1] > 2 * notes[2], notes


@needs_ffmpeg
def test_the_fall_lands_with_the_sound():
    """O PUM cai na hora em que ele bate no chão (LANDS, no meio do FallTime do RivalClips), e os dois pés do plim-plim têm o mesmo tempo entre um e o outro."""
    rate = rivais.make.RATE
    x = _hear("cai")[:, 0]
    step = int(0.01 * rate)
    loud = [float(np.sqrt(np.mean(x[i:i + step] ** 2))) for i in range(0, len(x) - step, step)]
    jump = max(range(3, len(loud)), key=lambda i: loud[i] - loud[i - 2]) * 0.01
    assert abs(jump - rivais.LANDS) <= 0.03, jump
    with open(os.path.join(SHARED, "RivalClips.luau"), encoding="utf-8") as f:
        assert rivais.LANDS < float(re.search(r"^RivalClips\.FallTime = ([\d.]+)", f.read(), re.M).group(1)) == rivais.SITS
    y = _hear("passos")[:, 0]
    first, second = (np.max(np.abs(y[int(a * rate):int(b * rate)])) for a, b in ((0, 0.05), (rivais.STEP, rivais.STEP + 0.05)))
    quiet = np.max(np.abs(y[int((rivais.STEP - 0.05) * rate):int((rivais.STEP - 0.005) * rate)]))
    assert min(first, second) > 4 * quiet, (first, second, quiet)
