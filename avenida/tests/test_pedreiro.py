"""O pedreiro do café (art/blender/Pedreiro.py, Config.WorksLook): o peso dele e o do canto dele, os rótulos que o jogo procura, o tamanho igual ao da ficha, a roupa sem
buraco, nada solto e as mãos segurando o que é dele. E, com o modelo de verdade nas poses do Shared/WorksClips, na calçada de verdade: ele é baixinho e está sentado no balde,
as mãos dão a volta na barriga, o café cai reto (dentro da caneca e, depois, no pé do chinelo), o que ele esconde aparece para quem chega pela rua, nada entra no muro, na
placa, no cavalete, no cone nem no meio-fio, e o canto dele fica fora do caminho do povo da rua. As contas dos clipes ficam no worksclips_spec.luau; quem põe na calçada e
toca é o Clerks (clerks_spec)."""
import importlib
import math
import os
import random
import re
import shutil
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "preview"))

from test_atendentes_balcao import LIMB, R15, SIDED, _tree, area  # noqa: E402
from test_cadeia_modelos import SHARED, box, build, check_script, check_stats, labels, rows  # noqa: E402

NAME, HIS, CORNER = "ObrPedreiro", (1500, 22), (400, 3)  # o que é só dele e o canto dele: { triângulos, peças (no canto, cores) }
MODELS = {NAME: ("Pedreiro", HIS[0] + CORNER[0], HIS[1] + CORNER[1])}
FACE = {"HeadOlho", "HeadPupila", "HeadPisca", "HeadFala"}
KINDS = {"Idle": 80, "Greet": 32, "Scare": 10, "Hide": 6, "Peek": 14, "Rise": 12}  # tipo: os instantes conferidos
STREET = ((-30, 14), (-12, 16), (-30, 30), (8, 18))  # de onde olha quem chega: { graus para a esquerda dele (a rua fica à direita), graus para cima }


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("Pedreiro")


@pytest.fixture(autouse=True)
def _blender():
    """O mathutils só existe depois do bpy: assim cada teste também roda sozinho (e, sem o Blender, todos ficam de fora)."""
    script()


_data = {}


def data():
    """A ficha de verdade (o Config rodado), o tempo de cada clipe e as poses do WorksClips, resolvidas pelo Lune: poses = { tipo: [(segundo, { membro: matriz })] }."""
    if not _data:
        if not (shutil.which("lune") or os.path.exists(os.path.expanduser("~/.local/bin/lune"))):
            pytest.skip("lune não instalado")
        script()
        import ladroes

        first = ladroes.ask_lune([], "obra")
        keys = [(kind, first["clips"][NAME + kind] * k / count) for kind, count in KINDS.items() for k in range(count)]
        poses = {}
        for (kind, t), pose in zip(keys, ladroes.ask_lune([dict(person=1, clip=NAME + kind, t=t) for kind, t in keys], "obra")["poses"]):
            poses.setdefault(kind, []).append((t, pose))
        _data.update(look=first["look"], person=first["look"]["People"][0], long=first["clips"], poses=poses)
    return _data


def at(kind, t):
    """A pose conferida mais perto daquele segundo."""
    return min(data()["poses"][kind], key=lambda row: abs(row[0] - t))


def moments():
    return [(r["Label"], r["Kind"], r["From"], r["To"], bool(r.get("Grow"))) for r in data()["person"]["Props"]]


def hidden_parts():
    """O que não se vê fora da hora: o olho fechado e as peças de momento."""
    return {"HeadPisca"} | {label for label, *_ in moments()}


def lit(kind, t):
    """O que está aceso naquele instante (sem as que ainda crescem)."""
    return {label for label, k, a, b, grow in moments() if k == kind and a <= t < b and not grow}


_body = []


def body():
    """Ele de pé no tamanho do jogo e o canto dele: [(rótulo, membro, [3 pontos])]; o corpo de todos vem como "membro(corpo)"."""
    if _body:
        return _body
    from mathutils import Vector

    P, S = script() and sys.modules["Pedestres"], script()
    tall, wide, head = S.SIZE
    neck = 3.4

    def place(label, v, mirror):
        x, y, z = (-v.x if mirror else v.x), v.y, v.z
        if label.startswith("Stand"):
            return Vector((x, y, z))
        if label.startswith("Head"):
            return Vector((x * head, neck * tall + (y - neck) * head, z * head))
        return Vector((x * wide, y * tall, z * wide))

    def add(label, faces, mirror=False):
        where = "Root" if label.startswith("Stand") else re.match("|".join(R15), label).group(0)
        limb = ({"R": "Right", "L": "Left"}[label[len(where)]] if where in SIDED else "") + R15[where]
        for f in faces:
            pts = [place(label, v, mirror) for v in f]
            pts = pts[::-1] if mirror else pts
            _body.extend((label, limb, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    common = {}
    for g in P.build(["PedCorpo"])[0].groups.values():
        common.setdefault(g["label"], []).extend([v.co.copy() for v in f.verts] for f in g["bm"].faces)
    add("Head(corpo)", common["Cabeca"])
    for where, pieces in {**data()["look"]["Wear"], **data()["person"]["Wear"]}.items():
        for piece in pieces[::2] if where in R15 else []:
            for side in ("R", "L") if where in SIDED else ("",):
                add(f"{where}{side}(corpo)", common[piece], side == "L")
    for g in build(NAME, MODELS).groups.values():
        if g["label"] != "Pivot":
            add(g["label"], [[v.co for v in f.verts] for f in g["bm"].faces])
    return _body


def dressed(without=(), only=None):
    """Sem os contrapesos (um triângulo de nada, que só diz ao jogo de onde a peça cresce)."""
    return [(label, t) for label, _, t in body() if label not in without and area(t) > 1.5e-4 and (not only or only(label))]


def posed(pose, without=(), only=None):
    """O modelo na pose: [(rótulo, [3 pontos])]."""
    from mathutils import Matrix, Vector

    limbs = {limb: (Matrix((m[3:6], m[6:9], m[9:12])), Vector(m[:3])) for limb, m in pose.items()}
    limbs.setdefault("HumanoidRootPart", (Matrix.Identity(3), Vector()))
    out = []
    for label, limb, t in body():
        if label not in without and area(t) > 1.5e-4 and (not only or only(label)):
            r, o = limbs[limb]
            out.append((label, [r @ p + o for p in t]))
    return out


def scene(kind, t, pose, **kw):
    """O que se vê naquele instante."""
    return posed(pose, without=hidden_parts() - lit(kind, t), **kw)


def islands(faces):
    """Os pedaços que não se tocam."""
    left, out = list(range(len(faces))), []
    while left:
        group, grow = [], [left.pop()]
        while grow:
            i = grow.pop()
            group.append(faces[i])
            near = [j for j in left if any((p - q).length < 0.02 for p in faces[i] for q in faces[j])]
            left = [j for j in left if j not in near]
            grow += near
        out.append(group)
    return out


def middle(faces):
    from mathutils import Vector

    lo, hi = box([p for f in faces for p in f])
    return (Vector(lo) + Vector(hi)) / 2


def drawn(pose, limb, p):
    """Onde está, na pose, um ponto do desenho (os números do Pedreiro.py) que vai com aquele membro."""
    from mathutils import Matrix, Vector

    (tall, wide, _), (high, broad, _) = script().SIZE, script().DRAWN
    m = pose[limb]
    return Matrix((m[3:6], m[6:9], m[9:12])) @ Vector((p.x / broad * wide, p.y / high * tall, p.z / broad * wide)) + Vector(m[:3])


def in_belly(pose, p):
    """Quanto um ponto está para dentro da pança (a forma POT do desenho, só a parte da frente e dos lados, que é a que ele tem): 0 = fora."""
    from mathutils import Matrix, Vector

    S, m = script(), pose["UpperTorso"]
    (tall, wide, _), (high, broad, _) = S.SIZE, S.DRAWN
    q = Matrix((m[3:6], m[6:9], m[9:12])).transposed() @ (p - Vector(m[:3]))
    x, y, z = q.x / wide * broad, q.y / tall * high, q.z / wide * broad
    for a, b in zip(S.POT.rings, S.POT.rings[1:]):
        if a[0] < y <= b[0]:
            w, d, cx, cz = (a[i] + (b[i] - a[i]) * (y - a[0]) / (b[0] - a[0]) for i in range(1, 5))
            far = math.hypot(x - cx, z - cz)
            k = ((abs(x - cx) / w) ** 2.15 + (abs(z - cz) / d) ** 2.15) ** (1 / 2.15)
            return max(0.0, far / k - far) * S.SMALL if k > 1e-6 and abs(math.atan2(x - cx, cz - z)) < math.radians(108) else 0.0
    return 0.0


# ------------------------------------------------------------------------------------------------------------------------------- o modelo


def test_stats():
    check_stats(NAME, MODELS)
    (his, parts), (corner, colors) = script().weight(build(NAME, MODELS))
    assert his <= HIS[0] and parts <= HIS[1], (his, parts)
    assert corner <= CORNER[0] and colors <= CORNER[1], (corner, colors)
    assert not [p for p in rows()[NAME]["parts"] if "Neon" in p], "nada dele brilha sozinho"


def test_script_builds_what_models_json_says():
    check_script("Pedreiro", MODELS)


def test_the_file_is_what_the_script_draws():
    """O FBX que vai para o Roblox, lido de volta: os triângulos do desenho, no mesmo lugar e virados para o mesmo lado (o Roblox não desenha o avesso)."""
    script()
    import bmesh
    import bpy
    import lowpoly as lp
    from mathutils import Matrix, Vector
    from mathutils.kdtree import KDTree

    drawn = []
    for g in build(NAME, MODELS).groups.values():
        bm = g["bm"].copy()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        drawn += [(f.calc_center_median(), f.normal.copy(), g["label"]) for f in bm.faces if f.calc_area() > 1.5e-4]
        bm.free()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "..", "art", "blender", "out", NAME + ".fbx"))
    back = lp.ROBLOX_TO_BLENDER.inverted() @ lp.ROBLOX_IMPORT_TURN @ Matrix.Scale(100, 4)  # o arquivo sai 100 vezes menor e de costas, como o Roblox espera
    filed = []
    for o in bpy.context.scene.objects:
        for face in o.data.polygons if o.type == "MESH" else []:
            pts = [back @ (o.matrix_world @ o.data.vertices[i].co) for i in face.vertices]
            filed.append((sum(pts, Vector()) / 3, (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()))
    assert len(filed) == rows()[NAME]["triangles"]
    tree = KDTree(len(filed))
    for i, (center, _) in enumerate(filed):
        tree.insert(center, i)
    tree.balance()
    wrong = []
    for center, normal, label in drawn:
        near = [normal.dot(filed[i][1]) for _, i, d in tree.find_n(center, 8) if d < 0.03]
        if not near or max(near) < 0.5:
            wrong.append((label, "do avesso" if near else "não está no arquivo", [round(v, 2) for v in center]))
    assert not wrong, (len(wrong), wrong[:8])


def test_the_sheet_and_the_drawing_agree():
    """O tamanho da ficha é o do desenho; os rótulos do rosto e das peças de momento existem; e tudo diz de quem é: do membro ou do canto dele (Stand)."""
    S, person, got = script(), data()["person"], labels(NAME)
    assert (*person["Scale"], person["Head"]) == S.SIZE
    assert all(a / b == pytest.approx(S.SMALL, rel=0.01) for a, b in zip(S.SIZE, S.DRAWN)), "ele encolhe por igual: os clipes e o canto dele contam com isso"
    assert all(LIMB.match(label) or label.startswith("Stand") for label in got), sorted(got)
    assert FACE <= got and {*person["Wink"], person["Scream"]} <= got
    assert rows()[NAME]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    assert {label for label, *_ in moments()} <= got, "peça de momento que o modelo não tem"
    assert not {label for label, *_ in moments()} & {"HeadOlho", "HeadPupila", "HeadFala", "HeadCabelo"}
    assert not [label for label, *_ in moments() if label.startswith("Stand")], "o canto dele fica no chão: a tela só acende e apaga o que está no corpo"
    kit, colors = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}, person["Colors"]
    for where, pieces in person["Wear"].items():
        assert set(pieces if where == "Mouth" else pieces[::2]) <= kit, (where, pieces)
        assert where == "Mouth" or set(pieces[1::2]) <= set(colors), (where, pieces)
    # os fios de café são desenhados para as poses em que ele os derrama: os números são os mesmos dos dois lados
    with open(os.path.join(SHARED, "WorksClips.luau"), encoding="utf-8") as f:
        clips = f.read()
    for name, want in (("POUR", S.POUR), ("SPILL", S.SPILL)):
        found = re.search(rf"^local {name} = \{{ ([^{{}}]*) \}}", clips, re.M).group(1)
        assert tuple(float(v) for v in found.split(",")) == want, (name, found, want)


def test_the_foot_and_the_corner_are_on_the_ground():
    lo = min(p.y for label, t in dressed() if not label.startswith(("Root", "Stand")) for p in t)
    assert -0.03 <= lo <= 0.02, lo
    corner = dressed(only=lambda label: label.startswith("Stand"))
    assert abs(min(p.y for _, t in corner for p in t)) < 0.005
    # cada coisa do canto está no chão ou em cima de outra
    pieces = islands([t for _, t in corner])
    assert len(pieces) >= 6, "o balde, a tinta escorrida, a marmita com o arroz e a linguiça, e três tijolos"
    for k, piece in enumerate(pieces):
        if min(p.y for f in piece for p in f) > 0.02:
            tree = _tree([f for n, other in enumerate(pieces) if n != k for f in other])
            assert min(tree.find_nearest(p)[3] for f in piece for p in f) < 0.03, ("boiando", [round(v, 2) for v in middle(piece)])


def test_dressed_without_holes():
    """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco): parado, com cada peça de momento aparecendo, e o canto dele."""
    from mathutils import Vector

    states = [set()]
    for label, kind, a, b, grow in moments():
        on = lit(kind, (a + min(b, data()["long"][NAME + kind])) / 2) | {label}
        if on not in states:
            states.append(on)
    shown = [dressed(hidden_parts() - on, only=lambda label: not label.startswith("Stand")) for on in states] + [dressed(only=lambda label: label.startswith("Stand"))]
    for on, faces in zip([*states, "o canto"], shown):
        names, triangles = [label for label, _ in faces], [t for _, t in faces]
        tree = _tree(triangles)
        normals = [(b - a).cross(c - a) for a, b, c in triangles]
        lo, hi = (Vector(v) for v in box([p for label, t in faces if not label.startswith("Root") for p in t]))
        rng, bad, total = random.Random(5), [], 0
        for _ in range(4000):
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
            eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
            eye.y = max(eye.y, 0.3)
            a, b, c = triangles[rng.randrange(len(triangles))]
            u, v = sorted((rng.random(), rng.random()))
            look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
            where, _, index, _ = tree.ray_cast(eye, look)
            if where is None or normals[index].length < 1e-9:
                continue
            total += 1
            if look.dot(normals[index].normalized()) > 0.05:
                bad.append((names[index], [round(v, 2) for v in where]))
        assert total > 3000 and len(bad) <= 0.008 * total, (on, len(bad), total, bad[:14])


def test_nothing_is_loose():
    """Toda peça encosta no corpo ou em outra peça do mesmo membro. (O vaporzinho sai da boca da caneca, e a colher que descansa está deitada nos tijolos.)"""
    parts, limb = {}, {}
    for label, where, t in body():
        if area(t) > 1.5e-4:
            parts.setdefault(label, []).append(t)
            limb[label] = where
    pieces = [(label, piece) for label, faces in parts.items() if "(corpo)" not in label for piece in islands(faces)]
    loose = []
    for k, (label, piece) in enumerate(pieces):
        rest = [f for other, fs in parts.items() if "(corpo)" in other and limb[other] == limb[label] for f in fs]
        rest += [f for n, (other, fs) in enumerate(pieces) if n != k and limb[other] == limb[label] for f in fs]
        tree = _tree(rest)
        gap = min(tree.find_nearest(a.lerp(b, i / 8))[3] for f in piece for a, b in zip(f, (*f[1:], f[0])) for i in range(8))
        if gap > (0.12 if label == "HandLVapor" else 0.05):
            loose.append((label, round(gap, 3), [round(v, 2) for v in middle(piece)]))
    assert not loose, loose


def test_the_wink_covers_the_eyes():
    """O olho fechado fica na frente de cada olho inteiro: quando ele aparece, a pupila some."""
    from mathutils import Vector

    faces = dressed(hidden_parts() - {"HeadPisca"})
    pupil = [p for label, t in faces if label == "HeadPupila" for p in t]
    assert len({p.x > 0 for p in pupil}) == 2
    lid = _tree([t for label, t in faces if label.startswith("Head") and label not in ("HeadPupila", "HeadOlho")])
    bad = [[round(v, 2) for v in p] for p in pupil if lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is None]
    assert not bad, bad


def test_the_hands_hold_it():
    """O que é dele passa por dentro da luva: a asa da caneca, a da garrafa e o cabo da colher."""
    from mathutils import Vector

    tall, wide, _ = script().SIZE
    for tool in ("HandLCaneca", "HandRTampa", "HandRColher"):
        palm = Vector((0.99 * wide * (1 if tool.startswith("HandR") else -1), 1.66 * tall, 0.0))
        near = min((p - palm).length for label, t in dressed(only=lambda label, tool=tool: label == tool) for a, b in zip(t, (*t[1:], t[0])) for p in (a, a.lerp(b, 0.5)))
        assert near < 0.27, (tool, round(near, 2))


def test_a_silhouette_of_his_own():
    """De longe é ele: baixinho (de capacete, o mesmo que um jogador de cabelo), a pança na frente de tudo, o capacete mais largo que a cabeça, o bigode quase da largura da
    cara, uma bota e um chinelo."""
    def size(*which, axis=0):
        lo, hi = box([p for label, t in dressed(only=lambda label: label in which) for p in t])
        return hi[axis] - lo[axis]

    tall = max(p.y for label, t in dressed(hidden_parts()) if label.startswith("Head") for p in t)
    assert tall < 5.6, ("com capacete e tudo", round(tall, 2))
    belly = -min(p.z for label, t in dressed(only=lambda label: label == "TorsoPanca") for p in t)
    boot = -min(p.z for label, t in dressed(only=lambda label: label == "FootRBota") for p in t)
    assert belly > 1.15 and belly > boot, ("em pé, ele não vê o próprio pé", round(belly, 2), round(boot, 2))
    assert size("HeadCapacete") > 1.2 * size("Head(corpo)")
    high, _, head = script().SIZE
    moustache = [p for label, t in dressed(only=lambda label: label == "HeadCabelo") for p in t if 3.27 < 3.4 + (p.y - 3.4 * high) / head < 3.68 and p.z < -0.5 * head]
    assert max(p.x for p in moustache) - min(p.x for p in moustache) > 0.8 * size("Head(corpo)")
    assert [label for label in labels(NAME) if label.startswith("Foot")] == ["FootRBota"], "o outro pé vai de chinelo, que é do corpo"


# ------------------------------------------------------------------------------------------------------------------------------- nas poses


def test_he_sits_on_the_bucket():
    """Na mania inteira o traseiro está em cima do balde: nem boiando nem afundado."""
    from mathutils import Vector

    S = script()
    seat = S.SEAT * S.SMALL
    for t, pose in data()["poses"]["Idle"]:
        tree, gaps = _tree([f for _, f in posed(pose, only=lambda label: label.startswith(("Hip", "Leg", "Torso")))]), []
        for i in range(36):
            r, a = (0.1, 0.3, 0.45)[i % 3], i // 3 * math.pi / 6
            hit = tree.ray_cast(Vector((seat.x + r * math.sin(a), seat.y - 1, seat.z + r * math.cos(a))), Vector((0, 1, 0)), 3)[0]
            gaps.append(hit.y - seat.y if hit else 3)
        assert -0.15 < min(gaps) < 0, ("boiando ou afundado", round(t, 2), round(min(gaps), 2))


def test_the_hands_go_around_the_belly():
    """O braço é curto e a pança é grande, mas nada atravessa: as mãos e o que elas seguram encostam nela, e a caneca vai para as costas pelo lado de fora."""
    limit = {"HandLLuva": 0.34, "HandRLuva": 0.34, "HandLCaneca": 0.22, "HandRTermica": 0.22, "HandRTampa": 0.22, "HandRColher": 0.22}
    bad = {}
    for kind in ("Idle", "Greet"):
        for t, pose in data()["poses"][kind]:
            for label, f in scene(kind, t, pose, only=lambda label: label in limit):
                deep = max(in_belly(pose, p) for p in (*f, sum(f[1:], f[0]) / 3))
                if deep > limit[label]:
                    bad[kind, round(t, 2), label] = max(round(deep, 2), bad.get((kind, round(t, 2), label), 0))
    assert not bad, bad


def test_the_coffee_falls_straight():
    """Da garrafa ele cai reto dentro da caneca; quando ele olha a hora, cai reto da caneca no pé do chinelo."""
    from mathutils import Vector

    S, who = script(), script().Obra()

    def stream(label, t, pose):
        dots = [p for _, f in scene("Idle", t, pose, only=lambda other: other == label) for p in f]
        high, low = max(p.y for p in dots), min(p.y for p in dots)
        ends = [sum((p for p in dots if abs(p.y - y) < 0.16), Vector()) / sum(1 for p in dots if abs(p.y - y) < 0.16) for y in (high, low)]
        return ends, math.degrees((ends[1] - ends[0]).angle(Vector((0, -1, 0))))

    poured = spilled = 0
    for t, pose in data()["poses"]["Idle"]:
        on = lit("Idle", t)
        if "HandRFio" in on:
            (start, end), lean = stream("HandRFio", t, pose)
            floor, rim = (drawn(pose, "LeftHand", S.held(who, -1) @ (S.MUG + Vector((0, y, 0)))) for y in (-0.42, 0.4))
            assert lean < 7, ("o fio da garrafa sai torto", round(t, 2), round(lean, 1))
            assert math.hypot(end.x - rim.x, end.z - rim.z) < 0.25 and floor.y < end.y < rim.y, ("o café não cai dentro da caneca", round(t, 2), [round(v, 2) for v in end], [round(v, 2) for v in rim])
            assert start.y - rim.y > 0.35, ("não se vê o café cair", round(t, 2), round(start.y - rim.y, 2))
            poured += 1
        if "HandLJorro" in on:
            (_, end), lean = stream("HandLJorro", t, pose)
            lo, hi = box([p for _, f in posed(pose, only=lambda label: label == "FootL(corpo)") for p in f])
            assert lean < 7, ("o café da caneca cai torto", round(t, 2), round(lean, 1))
            assert lo[0] - 0.25 < end.x < hi[0] + 0.1 and lo[2] - 0.25 < end.z < hi[2] and lo[1] < end.y < hi[1] + 0.3, ("não é no pé dele", [round(v, 2) for v in end], lo, hi)
            spilled += 1
    assert poured >= 5 and spilled >= 3, (poured, spilled)


def seen(kind, t, pose, wanted, view, skip=()):
    """Quanto daquela peça uma câmera a `view` { graus para o lado, graus para cima } vê, com ele e o canto dele na frente (0 a 1)."""
    from mathutils import Vector

    faces = scene(kind, t, pose)
    tree = _tree([f for label, f in faces if label not in skip])
    a, e = math.radians(view[0]), math.radians(view[1])
    way = Vector((-math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))  # (+ = a câmera à esquerda dele)
    free = total = 0
    for label, f in faces:
        if label in wanted and (f[1] - f[0]).cross(f[2] - f[0]).dot(way) > 0:
            size, center = area(f), sum(f[1:], f[0]) / 3
            total += size
            free += size if tree.ray_cast(center + way * 0.03, way)[0] is None else 0
    return free / total if total else 0.0


def test_the_joke_shows_from_the_street():
    """Quem chega pela rua vê os olhos, vê o café cair, e vê a caneca (e o vapor dela) que ele acha que escondeu, com a colher trabalhando do outro lado."""
    eyes = {}
    for kind, least in (("Idle", 0.8), ("Greet", 0.7)):
        for t, pose in data()["poses"][kind][::2]:
            if "HeadPisca" in lit(kind, t):
                continue
            for view in STREET:
                eyes.setdefault(kind, []).append((seen(kind, t, pose, {"HeadPupila"}, view, ("HeadOlho",)) > 0.3, round(t, 2), view))
        part = sum(1 for on, *_ in eyes[kind] if on) / len(eyes[kind])
        assert part >= least, (kind, round(part, 2), [row[1:] for row in eyes[kind] if not row[0]])
    for kind, when, label, least in (("Idle", 0.9, "HandRFio", 0.4), ("Idle", 1.3, "HandLVapor", 0.5), ("Idle", 3.0, "HandLCaneca", 0.4), ("Idle", 4.8, "HandLJorro", 0.6), ("Idle", 5.5, "FootL(corpo)", 0.3),
                                     ("Greet", 1.0, "HandLCaneca", 0.2), ("Greet", 1.0, "HandLVapor", 0.5), ("Greet", 1.3, "HandLVapor", 0.3), ("Greet", 1.0, "HandRColher", 0.4), ("Greet", 1.3, "HandRColher", 0.4)):
        t, pose = at(kind, when)
        best = [round(seen(kind, t, pose, {label}, view), 2) for view in STREET[:3]]
        assert max(best) >= least, (kind, when, label, best)


def test_he_does_not_go_through_his_own_things():
    """A bota não entra nos tijolos, nem o chinelo na marmita, nem ele nela: parado e fingindo que trabalha. E a colher não passa por dentro da perna."""
    corner = [f for _, f in dressed(only=lambda label: label.startswith("Stand"))]
    bricks = _tree([f for f in corner if min(p.x for p in f) > 0.7])
    tray = _tree([f for f in corner if max(p.z for p in f) < -1])
    for kind in ("Idle", "Greet"):
        for t, pose in data()["poses"][kind]:
            mine = _tree([f for label, f in scene(kind, t, pose) if not label.startswith(("Stand", "Root"))])
            assert not mine.overlap(bricks), (kind, round(t, 2), "nos tijolos")
            assert not mine.overlap(tray), (kind, round(t, 2), "na marmita")
            if "HandRColher" in lit(kind, t):
                tool, legs = (_tree([f for _, f in posed(pose, only=lambda label, names=names: label.startswith(names))]) for names in ("HandRColher", "Leg"))
                assert not tool.overlap(legs), (kind, round(t, 2), "a colher na perna")


# ------------------------------------------------------------------------------------------------------------------------------- na calçada de verdade


@pytest.fixture(scope="module")
def around(tmp_path_factory):
    """O mapa do gerador em volta dele, no quadro dele: [(nome, canto de baixo, canto de cima)] das peças que aparecem, e as pistas do povo da rua."""
    import build as builder
    from test_builder import _corners, _kids, _name, _prop, _walk

    x0, y0, z0, turn = data()["person"]["Place"]
    assert turn == 90, "a frente dele é o -X do mundo: a direita dele é o -Z"
    root = ET.parse(builder.build(str(tmp_path_factory.mktemp("obra") / "m.rbxlx"), whole=True)).getroot()
    world = _kids(next(i for i in root.findall("Item") if i.get("class") == "Workspace"))["Map"]
    solid, lanes = [], []
    for item in _walk(world):
        if item.get("class") not in ("Part", "WedgePart", "CornerWedgePart", "TrussPart"):
            continue
        pts = [(z0 - z, y - y0, x - x0) for x, y, z in _corners(item)]
        lo, hi = ([f(p[k] for p in pts) for k in range(3)] for f in (min, max))
        if any(lo[k] > 12 or hi[k] < -12 for k in range(3)):
            continue
        if _name(item) == "Lane":
            lanes.append((lo, hi))
        elif float(getattr(_prop(item, "Transparency"), "text", 0)) < 1:
            solid.append((_name(item), lo, hi))
    return solid, lanes


def test_his_corner_is_on_the_sidewalk(around):
    """A calçada passa inteira embaixo dele e do canto dele, na altura da ficha; e a pista do povo da rua acaba antes dele: ninguém atravessa a caneca nem pisa na marmita."""
    solid, lanes = around
    floor = [(lo, hi) for name, lo, hi in solid if name == "Sidewalk"]
    foot = {(round(p.x, 1), round(p.z, 1)) for label, t in dressed(only=lambda label: label.startswith("Stand")) for p in t if p.y < 0.35}
    _, home = data()["poses"]["Idle"][0]
    foot |= {(round(p.x, 1), round(p.z, 1)) for label, f in posed(home, only=lambda label: label.startswith("Foot")) for p in f if p.y < 0.1}
    for x, z in foot:
        tops = [hi[1] for lo, hi in floor if lo[0] <= x <= hi[0] and lo[2] <= z <= hi[2]]
        assert tops and max(tops) == pytest.approx(0, abs=1e-3), ("fora da calçada", (x, z), tops)
    from world import PEDREIRO

    x0, _, z0, _ = data()["person"]["Place"]
    assert PEDREIRO[0] == (x0, z0), "o mapa guarda o lugar de outra pessoa"
    reach = max(math.hypot(p.x, p.z) for t, pose in data()["poses"]["Idle"] for label, f in scene("Idle", t, pose) if not label.startswith("Stand") for p in f)
    assert reach <= PEDREIRO[1], ("a caneca vai mais longe do que o mapa sabe", round(reach, 2))
    assert lanes, "a pista dele sumiu do quadro"
    for lo, hi in lanes:
        gap = math.hypot(max(lo[0], -hi[0], 0), max(lo[2], -hi[2], 0))
        assert gap > PEDREIRO[1] - 0.05, ("alguém atravessa a caneca", [round(v, 1) for v in (*lo, *hi)], round(gap, 2))


def test_nothing_of_him_enters_the_map(around):
    """O corpo dele, em todas as poses, e o canto dele não entram em nada que aparece no mapa: o muro e as faixas, o pé da placa, o cavalete, o cone, o meio-fio."""
    solid, _ = around
    names = {name for name, *_ in solid}
    assert {"Barrier", "BarrierStripe", "Pillar", "Cone", "BarStripe", "Curb"} <= names, sorted(names)
    boxes = [(name, lo, hi) for name, lo, hi in solid if hi[1] > 0.02 and name not in ("Sidewalk",)]
    bad = {}
    for kind, frames in data()["poses"].items():
        for t, pose in frames:
            faces = scene(kind, t, pose)
            low = min(p.y for _, f in faces for p in f)
            assert low > -0.1, (kind, round(t, 2), "entra no chão", round(low, 2))
            for label, f in faces:
                for a, b in zip(f, (*f[1:], f[0])):
                    for p in (a, a.lerp(b, 0.5)):
                        for name, lo, hi in boxes:
                            if all(lo[k] + 0.03 < p[k] < hi[k] - 0.03 for k in range(3)):
                                bad.setdefault((kind, label, name), (round(t, 2), [round(v, 2) for v in p]))
    assert not bad, bad
