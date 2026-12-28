"""Os cinco policiais (art/blender/Policiais.py, Config.PoliceLook): o peso, os rótulos que o jogo procura, o tamanho igual ao da ficha, a farda sem buraco e
sem nada solto, a cabeça que existe embaixo do quepe, a silhueta de cada um e a arma dentro da mão. E, com o modelo de verdade nas poses do Shared/PoliceClips:
o olho sempre aparece, ninguém entra no chão, a arma chega na frente em até 0,1 s e o joelho não fura a saia. As contas dos clipes ficam no
policeclips_spec.luau."""
import importlib
import math
import os
import random
import re
import shutil
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools", "preview"))

from test_cadeia_modelos import SHARED, box, build, check_script, check_stats, labels, points, rows  # noqa: E402

PESSOAS = ("Novato", "Magrela", "Bigode", "Coxinha", "Lurdinha")
MODELS = {f"Pol{p}": ("Policiais", 1500, 22) for p in PESSOAS}  # nome: (script, teto de triângulos, máximo de peças sem a Pivot)
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
SIDED = ("Arm", "Fore", "Hand", "Leg", "Shin", "Foot")
FACE = {"HeadOlho", "HeadPupila", "HeadPisca", "HeadPiscaRisco", "HeadBoca", "HeadSobra", "HeadBrava"}
CLOSED = {"HeadPisca", "HeadPiscaRisco", "HeadBrava"}  # escondidas: só aparecem quando pisca ou fica bravo
R15 = {"Head": "Head", "Torso": "UpperTorso", "Hip": "LowerTorso", "Arm": "UpperArm", "Fore": "LowerArm", "Hand": "Hand", "Leg": "UpperLeg", "Shin": "LowerLeg", "Foot": "Foot"}


def _text():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A linha de cada um no Config.PoliceLook.People, em texto."""
    look = re.search(r"^Config\.PoliceLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)
    return {re.search(r'Id = "(\w+)"', p).group(1): p for p in re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)}


def lista(who, key):
    return re.findall(r'"(\w+)"', re.search(rf"\b{key} = \{{([^{{}}]*)\}}", ficha()[who]).group(1))


def roupa(who):
    """O que ele veste do corpo de todos: { parte: [peça, cor, ...] }, o dele por cima do comum."""
    def wear(text):
        return {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", text)}
    common = re.search(r"^Config\.PedestrianLook = \{\n.*?^\tWear = \{\n(.*?)^\t\},", _text(), re.S | re.M).group(1)
    return wear(common) | wear(re.search(r"\bWear = \{ (.*) \},$", ficha()[who], re.M).group(1))


def numbers(text, key):
    return [float(v) for v in re.search(rf"\b{key} = \{{([^{{}}]*)\}}", text).group(1).split(",")]


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("Policiais")


_corpo, _em_pe = {}, {}


def em_pe(who):
    """Ele de pé, do tamanho do jogo: [(rótulo, membro, [3 pontos])], o corpo de todos e as peças dele."""
    if who in _em_pe:
        return _em_pe[who]
    from mathutils import Vector

    L = script()
    P = sys.modules["Pedestres"]
    tall, wide, head = L.SIZES[who]
    neck = 3.4

    def place(label, v, mirror):
        x, y, z = (-v.x if mirror else v.x), v.y, v.z
        if label.startswith("Head"):
            return Vector((x * head, neck * tall + (y - neck) * head, z * head))
        return Vector((x * wide, y * tall, z * wide))

    if not _corpo:
        for g in P.build(["PedCorpo"])[0].groups.values():
            _corpo.setdefault(g["label"], []).extend([v.co.copy() for v in f.verts] for f in g["bm"].faces)
    out = []

    def add(label, faces, mirror=False):
        spot = re.match("|".join(R15), label).group(0)
        limb = ({"R": "Right", "L": "Left"}[label[len(spot)]] if spot in SIDED else "") + R15[spot]
        for f in faces:
            pts = [place(label, v, mirror) for v in f]
            pts = pts[::-1] if mirror else pts
            out.extend((label, limb, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    add("Head(corpo)", _corpo["Cabeca"])
    for spot, pieces in roupa(who).items():
        for piece in pieces[::2] if spot in R15 else []:
            for side in ("R", "L") if spot in SIDED else ("",):
                add(f"{spot}{side}(corpo)", _corpo[piece], side == "L")
    for g in build(f"Pol{who}", MODELS).groups.values():
        if g["label"] != "Pivot":
            add(g["label"], [[v.co for v in f.verts] for f in g["bm"].faces])
    _em_pe[who] = out
    return out


def vestido(who, without=()):
    return [(label, t) for label, _, t in em_pe(who) if label not in without]


# tipo: os instantes conferidos (partes do clipe)
WHEN = {"Idle": 24, "Walk": 12, "Run": 12, "Alert": 8, "SwingA": 10, "SwingB": 10, "Ready": 8, "Fly": 8, "Down": 16, "Brace": 8, "Hit": 6, "Fall": 14, "Up": 10, "Tired": 8, "Gloat": 14}
_poses = {}


def poses():
    """{ (quem, tipo): [(segundo, { membro: matriz })] }: as poses do PoliceClips, resolvidas pelo Lune."""
    if not _poses:
        if not (shutil.which("lune") or os.path.exists(os.path.expanduser("~/.local/bin/lune"))):
            pytest.skip("lune não instalado")
        script()
        import ladroes

        length = ladroes.ask_lune([], "policia")["clips"]
        keys, asks = [], []
        for i, who in enumerate(PESSOAS):
            for kind, count in WHEN.items():
                name = f"Pol{who}{kind}"
                for k in range(count):
                    keys.append((who, kind, length[name] * k / count))
                    asks.append(dict(person=i + 1, clip=name, t=keys[-1][2]))
        for (who, kind, t), pose in zip(keys, ladroes.ask_lune(asks, "policia")["poses"]):
            _poses.setdefault((who, kind), []).append((t, pose))
    return _poses


def posto(who, pose, only=None, without=()):
    """O modelo na pose: [(rótulo, [3 pontos])]."""
    from mathutils import Matrix, Vector

    at = {limb: (Matrix((m[3:6], m[6:9], m[9:12])), Vector(m[:3])) for limb, m in pose.items()}
    out = []
    for label, limb, t in em_pe(who):
        if label in without or (only and not only(label)):
            continue
        r, o = at[limb]
        out.append((label, [r @ p + o for p in t]))
    return out


def _tree(faces):
    from mathutils.bvhtree import BVHTree

    pts, polys = [], []
    for f in faces:
        polys.append(list(range(len(pts), len(pts) + len(f))))
        pts += f
    return BVHTree.FromPolygons(pts, polys)


# ------------------------------------------------------------------------------------------------------------------------------- o modelo


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("Policiais", MODELS)


def check_file(name, models):
    """O FBX que vai para o Roblox, lido de volta: os triângulos do desenho, no mesmo lugar e virados para o mesmo lado (o Roblox não desenha o avesso)."""
    pytest.importorskip("bpy")
    import bmesh
    import bpy
    import lowpoly as lp
    from mathutils import Matrix, Vector
    from mathutils.kdtree import KDTree

    drawn = []
    for g in build(name, models).groups.values():
        bm = g["bm"].copy()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        drawn += [(f.calc_center_median(), f.normal.copy(), g["label"]) for f in bm.faces if f.calc_area() > 1e-6]
        bm.free()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "..", "art", "blender", "out", name + ".fbx"))
    back = lp.ROBLOX_TO_BLENDER.inverted() @ lp.ROBLOX_IMPORT_TURN @ Matrix.Scale(100, 4)  # o arquivo sai 100 vezes menor e de costas, como o Roblox espera
    filed = []
    for o in bpy.context.scene.objects:
        for face in o.data.polygons if o.type == "MESH" else []:
            pts = [back @ (o.matrix_world @ o.data.vertices[i].co) for i in face.vertices]
            assert len(pts) == 3, "o arquivo vai em triângulos"
            filed.append((sum(pts, Vector()) / 3, (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()))
    assert len(filed) == rows()[name]["triangles"]
    tree = KDTree(len(filed))
    for i, (middle, _) in enumerate(filed):
        tree.insert(middle, i)
    tree.balance()
    wrong = []
    for middle, normal, label in drawn:
        near = [normal.dot(filed[i][1]) for _, i, d in tree.find_n(middle, 8) if d < 0.03]
        if not near or max(near) < 0.5:
            wrong.append((label, "do avesso" if near else "não está no arquivo", [round(v, 2) for v in middle]))
    assert not wrong, (len(wrong), wrong[:8])


@pytest.mark.parametrize("name", sorted(MODELS))
def test_the_file_is_what_the_script_draws(name):
    check_file(name, MODELS)


@pytest.mark.parametrize("who", PESSOAS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; os rótulos do rosto e do que voa existem no modelo; e tudo começa pelo membro."""
    sheet, name = ficha()[who], f"Pol{who}"
    assert list(ficha()) == list(PESSOAS), "a ordem dos cinco é contrato"
    tall, wide = numbers(sheet, "Scale")
    assert (tall, wide, float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))) == script().SIZES[who]
    assert 0.8 <= tall <= 1.22 and 0.8 <= wide <= 1.3
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert FACE <= got, sorted(FACE - got)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    assert set(lista(who, "Hat")) <= got and any(label.startswith("HandR") and label != "HandRDedos" for label in got), sorted(got)
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    colors = re.search(r"Colors = \{(.*?)\} \},", sheet).group(1) + " }"
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", colors), (spot, color)


@pytest.mark.parametrize("who", PESSOAS)
def test_nothing_below_the_ground(who):
    lo = min(p.y for _, t in vestido(who) for p in t)
    assert -0.03 <= lo <= 0.02, lo


@pytest.mark.parametrize("who", PESSOAS)
@pytest.mark.parametrize("hat", ["com o quepe", "sem o quepe"])
def test_dressed_without_holes(who, hat):
    """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco), nem depois que o quepe voa."""
    from mathutils import Vector

    dressed = vestido(who, CLOSED | (set(lista(who, "Hat")) if hat == "sem o quepe" else set()))
    names, triangles = [label for label, _ in dressed], [t for _, t in dressed]
    tree = _tree(triangles)
    normals = [(b - a).cross(c - a) for a, b, c in triangles]
    lo, hi = (Vector(v) for v in box([p for t in triangles for p in t]))
    rng, bad, total = random.Random(5), [], 0
    for _ in range(9000):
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
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


@pytest.mark.parametrize("who", PESSOAS)
def test_there_is_a_head_under_the_hat(who):
    """Quando o quepe voa, de cima se vê o alto da cabeça (ou o cabelo), e não um vão."""
    from mathutils import Vector

    hat = set(lista(who, "Hat"))
    bare = [(label, t) for label, t in vestido(who, CLOSED | hat) if label.startswith("Head")]
    eyes = [p for label, t in vestido(who) if label == "HeadPupila" for p in t]
    middle = sum(eyes, Vector()) / len(eyes)
    tree = _tree([t for _, t in bare])
    normals = [(t[1] - t[0]).cross(t[2] - t[0]) for _, t in bare]
    for x in (-0.36, -0.18, 0, 0.18, 0.36):
        for z in (0.0, 0.25, 0.5):
            where, _, index, _ = tree.ray_cast(Vector((x, middle.y + 4, middle.z + 0.45 + z)), Vector((0, -1, 0)))
            assert where is not None and normals[index].y > 0, (x, z, "sem cabeça embaixo do quepe")
            assert where.y > middle.y + 0.25, (x, z, bare[index][0], round(where.y - middle.y, 2), "a cabeça acaba na altura do olho")
    # e o que voa fica mesmo na cabeça: nada do rosto vai junto
    assert not hat & (FACE | {"HeadOlho", "HeadPescoco", "HeadCabelo", "HeadOrelha"}), hat


@pytest.mark.parametrize("who", PESSOAS)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dele."""
    from mathutils import Vector

    parts, limb = {}, {}
    for label, where, t in em_pe(who):
        parts.setdefault(label, []).append(t)
        limb[label] = where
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
    loose = []
    for k, (label, faces) in enumerate(islands):
        rest = [f for other, fs in parts.items() if "(corpo)" in other and limb[other] == limb[label] for f in fs]
        rest += [f for n, (other, fs) in enumerate(islands) if n != k and limb[other] == limb[label] for f in fs]
        tree = _tree(rest)
        # (também pelo meio das arestas: a caneta atravessa o coque, e as pontas dela ficam longe dele)
        gap = min(tree.find_nearest(a.lerp(b, k / 8))[3] for f in faces for a, b in zip(f, [*f[1:], sum(f, Vector()) / 3]) for k in range(8))
        if gap > 0.03:
            loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who", PESSOAS)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some; e o esquerdo continua aberto."""
    from mathutils import Vector

    dressed = vestido(who)
    lid = _tree([t for label, t in dressed if label in ("HeadPisca", "HeadPiscaRisco")])
    pupil = [p for label, t in dressed if label == "HeadPupila" for p in t if p.x > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    assert min(p.x for label, t in dressed if label == "HeadPisca" for p in t) > -0.08


@pytest.mark.parametrize("who", PESSOAS)
def test_the_hand_holds_the_weapon(who):
    """O cabo passa por dentro da mão direita e os dedos fecham em volta dele."""
    from mathutils import Vector

    tall, wide, _ = script().SIZES[who]
    x, y, z = numbers(ficha()[who], "At")
    palm = Vector((x * wide, y * tall, z * wide))
    tool = [t for label, t in vestido(who) if label.startswith("HandR") and label not in ("HandRDedos", "HandR(corpo)")]
    along = [p.z for t in tool for p in t if math.hypot(p.x - palm.x, p.y - palm.y) < 0.4]
    assert min(along) < palm.z - 0.2 and max(along) > palm.z + 0.12, "a mão segura a ponta do cabo, ou nem isso"
    lo, hi = box([p for label, t in vestido(who) if label == "HandRDedos" for p in t])
    assert all(lo[k] - 0.12 < palm[k] < hi[k] + 0.12 for k in range(3)), (lo, hi, palm)
    assert max(hi[k] - lo[k] for k in range(3)) > 0.25, "a mão não tem dedo"


def test_five_silhouettes():
    """De longe, um não se confunde com o outro: a altura, a largura de cada faixa do corpo e o que mais chama a atenção em cada um."""
    size, shape = {}, {}
    for who in PESSOAS:
        pts = [p for _, t in vestido(who, CLOSED) for p in (*t, sum(t[1:], t[0]) / 3)]
        top = max(p.y for p in pts)
        size[who] = max(p.y for label, t in vestido(who) if label == "HeadPupila" for p in t)  # a altura do olho: o coque da Lurdinha não conta
        shape[who] = [max(abs(p.x) for p in pts if k / 12 <= p.y / top <= (k + 1) / 12) / top for k in range(12)]
    for a, one in enumerate(PESSOAS):
        for two in PESSOAS[a + 1:]:
            assert sum(abs(x - y) for x, y in zip(shape[one], shape[two])) / 12 > 0.035, (one, two, [round(x - y, 2) for x, y in zip(shape[one], shape[two])])
    assert min(size, key=size.get) == "Lurdinha" and max(size, key=size.get) == "Magrela" and size["Magrela"] > 1.4 * size["Lurdinha"], size

    def wide(who, *labels_, axis=0):
        lo, hi = box([p for label, t in vestido(who) if label in labels_ for p in t])
        return hi[axis] - lo[axis]
    head = {who: wide(who, "Head(corpo)") for who in PESSOAS}
    assert wide("Novato", "HeadQuepe") > 1.5 * head["Novato"] and wide("Novato", "HeadOrelha") > 1.35 * head["Novato"], "o quepe três números maior e o orelhão"
    assert wide("Magrela", "HeadQuepe") < 0.75 * wide("Novato", "HeadQuepe"), "o quepinho"
    assert wide("Magrela", "HeadPescoco", axis=1) > 1.7, "o pescoço de girafa"
    assert wide("Bigode", "HeadBigode") > 1.6 * head["Bigode"], "o bigode do tamanho de uma vassoura"
    belly = min(p.z for label, t in vestido("Coxinha") if label.startswith("Torso") for p in t)
    assert -belly > 1.5 * max(-min(p.z for label, t in vestido(who) if label.startswith("Torso") for p in t) for who in ("Novato", "Magrela")), "a barriga chega na frente"


# ------------------------------------------------------------------------------------------------------------------------------- nas poses


def olhos(who, pose, yaw, up):
    """Quantas das duas pupilas uma câmera a `yaw` graus da frente dele e `up` graus acima vê (sem contar o olho fechado e a sobrancelha de bravo)."""
    from mathutils import Vector

    body = posto(who, pose, without=CLOSED | {"HeadLente", "HeadPupila", "HeadOlho"})
    tree = _tree([t for _, t in body])
    pupil = [t for _, t in posto(who, pose, only=lambda label: label == "HeadPupila")]
    side = [t for label, _, t in em_pe(who) if label == "HeadPupila"]
    a, e = math.radians(yaw), math.radians(up)
    way = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
    seen = 0
    for right in (True, False):
        faces = [t for t, still in zip(pupil, side) if (still[0].x > 0) == right]
        dots = [sum(t[1:], t[0]) / 3 for t in faces]
        free = sum(1 for p in dots if tree.ray_cast(p + way * 0.03, way)[0] is None)
        seen += free > 0.5 * len(dots)
    return seen


# tipo: em quantos dos olhares (três câmeras à altura de quem joga e uma de cima, onde a câmera do jogo costuma ficar) dá para ver pelo menos um olho
SEEN = {"Idle": 0.9, "Walk": 0.9, "Run": 0.95, "Alert": 0.9, "SwingA": 0.8, "SwingB": 0.9, "Ready": 0.9, "Brace": 0.95, "Tired": 0.9, "Gloat": 0.9}


@pytest.mark.parametrize("who", PESSOAS)
def test_the_eyes_always_show(who):
    """Nem o quepe, nem a mão, nem a arma ficam na frente dos olhos."""
    script()
    bad = []
    for kind, least in SEEN.items():
        looks = [(t, (yaw, up), olhos(who, pose, yaw, up)) for t, pose in poses()[who, kind] for yaw, up in ((0, 10), (-35, 10), (35, 10), (0, 30))]
        part = sum(1 for look in looks if look[2]) / len(looks)
        if who == "Magrela" and kind == "Idle":
            least = 0.6  # a mania dela é olhar de binóculo
        if part < least:
            bad.append((kind, round(part, 2), [(round(t, 2), view) for t, view, n in looks if not n]))
    assert not bad, bad


@pytest.mark.parametrize("who", PESSOAS)
def test_nobody_sinks(who):
    """Com o modelo de verdade: nem o pé, nem a arma, nem a barriga entram no chão. (A saia é dura: sentada e deitada, ela passa.)"""
    script()
    deep = []
    for kind in WHEN:
        for t, pose in poses()[who, kind]:
            for label, face in posto(who, pose, without={"HipSaia"}):
                if kind == "Ready" and re.match("Leg|Shin|Foot|Hip", label):
                    continue  # o aviso do bote não mexe nas pernas: elas são da corrida, que está por baixo
                low = min(p.y for p in face)
                if low < -0.16:
                    deep.append((round(low, 2), kind, round(t, 2), label))
    worst = {}
    for low, kind, t, label in sorted(deep):
        worst.setdefault((kind, label), (low, t))
    assert not worst, worst


@pytest.mark.parametrize("who", PESSOAS)
@pytest.mark.parametrize("kind", ["SwingA", "SwingB"])
def test_the_weapon_arrives_in_time(who, kind):
    """O servidor avisa quando JÁ acertou: em até 0,1 s a ponta da arma está lá na frente, na altura de quem apanha."""
    script()
    tall = script().SIZES[who][0]
    reach = 0
    for t, pose in poses()[who, kind]:
        if t <= 0.1:
            tool = [p for _, face in posto(who, pose, only=lambda label: label.startswith("HandR") and "(corpo)" not in label) for p in face]
            reach = max([reach] + [-p.z for p in tool if abs(p.x) < 1.2 and 0.6 < p.y < 4.8])
    assert reach > 1.9 * tall, round(reach, 2)


@pytest.mark.parametrize("kind", ["Walk", "Run", "Brace", "Idle", "Gloat", "Alert"])
def test_the_knee_stays_under_the_skirt(kind):
    """De frente e de lado, em cima da barra da saia da Lurdinha só se vê saia (e o xale, a bolsa, o braço)."""
    from mathutils import Vector

    script()
    bad = []
    for t, pose in poses()["Lurdinha", kind]:
        body = posto("Lurdinha", pose)
        tree = _tree([f for _, f in body])
        skirt = [p for label, f in body if label == "HipSaia" for p in f]
        lo, hi = box(skirt)
        for yaw in range(-90, 91, 15):
            way = Vector((math.sin(math.radians(yaw)), 0, -math.cos(math.radians(yaw))))
            side = Vector((way.z, 0, -way.x))
            for k in range(9):
                for off in (-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6):
                    y = lo[1] + 0.3 + (hi[1] - lo[1] - 0.3) * k / 8
                    where, _, index, _ = tree.ray_cast(Vector(((lo[0] + hi[0]) / 2, y, (lo[2] + hi[2]) / 2)) + way * 6 + side * off, -way)
                    if where is not None and re.match("Leg|Shin|Foot", body[index][0]):
                        bad.append((round(t, 2), body[index][0], [round(v, 2) for v in where]))
    assert not bad, (len(bad), bad[:8])
