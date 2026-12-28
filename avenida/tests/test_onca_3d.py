"""A fera da polícia (art/blender/Onca.py, Config.BeastLook): a onça-pintada da tropa, inteira num modelo só. O peso, uma pele por osso, os dois lados iguais, nada solto, nada
do avesso (em pé e correndo, onde as juntas abrem), as juntas dentro da carne, os olhos sempre à vista e as patas sem afundar. A ficha, o apoio das patas e a
montagem no servidor ficam no onca_spec.luau."""
import math
import os
import random
import re
import shutil

import pytest

from test_policia2_3d import ilhas  # noqa: E402
from test_policia_3d import _text, _tree, check_file  # noqa: E402 (as pastas entram no caminho lá)
from test_cadeia_modelos import box, build, check_script, check_stats, labels, rows  # noqa: E402

MODELS = {"PolOnca": ("Onca", 4500, 55)}  # nome: (script, teto de triângulos, máximo de peças sem a Pivot)
EYES = {"HeadOlho", "HeadIris", "HeadPupila"}
# tipo: os instantes conferidos (partes do clipe)
WHEN = {"Idle": 20, "Walk": 12, "Run": 16, "Alert": 8, "SwingA": 8, "SwingB": 8, "Ready": 8, "Fly": 8, "Down": 14, "Brace": 8, "Hit": 6, "Fall": 14, "Up": 10, "Tired": 8, "Gloat": 10}


def ferramenta():
    pytest.importorskip("bpy")
    import onca

    return onca


_em_pe, _poses = [], {}


def em_pe():
    """Ela de pé: [(rótulo, osso, [3 pontos])]."""
    if not _em_pe:
        bone_of = ferramenta().bone_of
        for g in build("PolOnca", MODELS).groups.values():
            for f in g["bm"].faces if g["label"] != "Pivot" else ():
                pts = [v.co.copy() for v in f.verts]
                _em_pe.extend((g["label"], bone_of(g["label"]), [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    return _em_pe


def poses():
    """{ tipo: [(segundo, { osso: 12 números })] }: as poses do BeastClips, resolvidas pelo Lune."""
    if not _poses:
        if not (shutil.which("lune") or os.path.exists(os.path.expanduser("~/.local/bin/lune"))):
            pytest.skip("lune não instalado")
        tool = ferramenta()
        length = tool.ask([])["clips"]
        keys = [(kind, length[kind] * k / count) for kind, count in WHEN.items() for k in range(count)]
        for (kind, t), pose in zip(keys, tool.ask([dict(kind=kind, t=t) for kind, t in keys])["poses"]):
            _poses.setdefault(kind, []).append((t, pose))
    return _poses


def posto(pose, only=None, without=()):
    from mathutils import Matrix, Vector

    at = {bone: (Matrix((m[3:6], m[6:9], m[9:12])), Vector(m[:3])) for bone, m in pose.items()}
    out = []
    for label, bone, t in em_pe():
        if label not in without and (not only or label in only):
            r, o = at[bone]
            out.append((label, [r @ p + o for p in t]))
    return out


THIN = re.compile("Ouro|Pinta|Creme|Luz|Olho|Iris|Pupila|Lingua")  # frisos, pintura e olhos: folhas finas por cima da pele; o verso delas não deixa ver nada por dentro


def avesso(body, seed=5, rays=9000):
    """De quantos olhares em volta dela se vê o verso de uma face, que o Roblox não desenha: (os da pele e da armadura, por onde se veria o bicho oco; os das folhas finas; de
    quantos olhares; onde)."""
    from mathutils import Vector

    names, triangles = [label for label, _ in body], [t for _, t in body]
    tree = _tree(triangles)
    normals = [(b - a).cross(c - a) for a, b, c in triangles]
    lo, hi = (Vector(v) for v in box([p for t in triangles for p in t]))
    rng, bad, total = random.Random(seed), {}, 0
    aims = rng.choices(triangles, [n.length for n in normals], k=rays)  # pela área: uma placa grande tem poucas faces, mas é o que mais se vê
    for a, b, c in aims:
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
        eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
        eye.y = max(eye.y, 0.3)
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = tree.ray_cast(eye, look)
        if where is None or normals[index].length < 1e-9:
            continue
        total += 1
        if look.dot(normals[index].normalized()) > 0.05:
            bad.setdefault(names[index], []).append([round(v, 2) for v in where])
    thin = sum(len(v) for k, v in bad.items() if THIN.search(k))
    return sum(map(len, bad.values())) - thin, thin, total, {k: (len(v), v[:3]) for k, v in bad.items() if not THIN.search(k)}


# ------------------------------------------------------------------------------------------------------------------------------- o modelo


def test_stats():
    check_stats("PolOnca", MODELS)


def test_script_builds_what_models_json_says():
    check_script("Onca", MODELS)


def test_the_file_is_what_the_script_draws():
    check_file("PolOnca", MODELS)


def test_one_skin_for_each_bone():
    """O servidor faz de cada osso a peça <osso>Pele, e prende o resto nela: uma por osso, de uma cor só, e todo rótulo começa por um osso."""
    bones = ferramenta().BONES
    parts = [p for p in rows()["PolOnca"]["parts"] if p != "Pivot"]
    assert len(bones) == 18
    for bone in bones:
        assert len([p for p in parts if p.split("_")[0] == bone + "Pele"]) == 1, bone
    assert all(re.match(rf"^(?:{'|'.join(bones)})[A-Z]\w*$", label) for label in labels("PolOnca")), sorted(labels("PolOnca"))
    assert EYES | {"HeadLuz", "TorsoSirene", "TorsoGiro"} <= labels("PolOnca"), "o que acende"
    assert rows()["PolOnca"]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando ela corre"


def test_big_and_the_same_on_both_sides():
    """Grande: a cabeça na altura da de um policial, e mais comprida que alta. E um lado é o espelho do outro (a pintura pode variar)."""
    lo, hi = box([p for _, _, t in em_pe() for p in t])
    assert 5 < hi[1] < 7 and hi[2] - lo[2] > 9 and 3.6 < hi[0] - lo[0] < 5.4, (lo, hi)
    assert -0.03 <= lo[1] <= 0.02, lo[1]
    for bone in ("Arm", "Fore", "Hand", "Leg", "Shin", "Foot"):
        a, b = (box([p for label, _, t in em_pe() if label == f"{bone}{side}Pele" for p in t]) for side in "RL")
        assert abs(a[0][0] + b[1][0]) < 0.01 and abs(a[1][0] + b[0][0]) < 0.01 and all(abs(a[i][k] - b[i][k]) < 0.01 for i in (0, 1) for k in (1, 2)), bone


def test_the_joints_are_inside_the_flesh():
    """Cada junta da ficha fica dentro da pele, no meio da perna: girando, o osso não sai da carne. (A bola do cotovelo e a do joelho são do osso de cima.)"""
    rig = re.search(r"^Config\.BeastLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)
    skin = {}
    for label, bone, t in em_pe():
        if label == bone + "Pele":
            skin.setdefault(bone, []).extend(t)
    limbs = {"Front": "ArmR", "Fore": "ForeR", "Paw": "HandR", "Hind": "LegR", "Shank": "ShinR", "Hock": "FootR", "Nape": "Head", "Jaw": "Jaw", "TailA": "TailA", "TailB": "TailB", "Spine": "Torso"}
    above = {"ForeR": "ArmR", "ShinR": "LegR"}
    found = 0
    for name, bone in limbs.items():
        line = re.search(rf'"{name}R?".*?\{{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}}', rig)
        assert line, name
        found += 1
        at = [float(v) for v in line.groups()]
        lo, hi = box(skin[bone] + skin.get(above.get(bone), []))
        assert all(lo[k] - 0.15 <= at[k] <= hi[k] + 0.15 for k in range(3)), (name, at, [round(v, 2) for v in lo], [round(v, 2) for v in hi])
    assert found == len(limbs)


def test_dressed_without_holes():
    hollow, thin, total, where = avesso([(label, t) for label, _, t in em_pe()])
    assert total > 7000 and hollow <= 0.002 * total and thin <= 0.02 * total, (hollow, thin, total, where)


def test_nothing_is_loose():
    """Toda peça está presa na pele do osso dela, direto ou por outra peça do mesmo osso: nada boiando em volta. (A pintura do pelo é uma folha fina por cima da pele, que é
    facetada: no meio de cada faceta sobra até 0,06.)"""
    bones = {}
    for label, bone, t in em_pe():
        bones.setdefault(bone, {}).setdefault(label, []).append(t)
    loose = []
    for bone, parts in bones.items():
        pieces = [("pele", parts[bone + "Pele"])] + [(label, one) for label, fs in parts.items() if label != bone + "Pele" for one in ilhas(fs)]
        trees = [_tree(fs) for _, fs in pieces]
        boxes = [box([p for f in fs for p in f]) for _, fs in pieces]

        def touch(i, j):
            (lo, hi), (lo2, hi2) = boxes[i], boxes[j]
            near = 0.06 if any(re.search("Pinta|Creme", pieces[k][0]) for k in (i, j)) else 0.03
            if any(lo[k] > hi2[k] + near or lo2[k] > hi[k] + near for k in range(3)):
                return False
            return bool(trees[i].overlap(trees[j])) or any(trees[b].find_nearest(p, near)[0] is not None for a, b in ((i, j), (j, i)) for f in pieces[a][1] for p in f)
        held, grow = {0}, [0]
        while grow:
            i = grow.pop()
            new = [j for j in range(len(pieces)) if j not in held and touch(i, j)]
            held |= set(new)
            grow += new
        loose += [(pieces[j][0], [round(v, 2) for v in pieces[j][1][0][0]]) for j in range(len(pieces)) if j not in held]
    assert not loose, loose


# ------------------------------------------------------------------------------------------------------------------------------- nas poses


@pytest.mark.parametrize("kind", ["Walk", "Run", "Fly", "Alert", "Gloat"])
def test_the_joints_never_open_a_hole(kind):
    """Correndo, no pulo e sentada: onde a perna dobra não aparece o lado de dentro da pele."""
    count = {}
    for k, (t, pose) in enumerate(poses()[kind]):
        if k % 2 == 0:
            hollow, thin, total, where = avesso(posto(pose), seed=k, rays=3000)
            if hollow > 0.004 * total or thin > 0.025 * total:
                count[round(t, 2)] = (hollow, thin, total, where)
    assert not count, count


def test_the_eyes_always_show():
    """De frente, de lado e de cima, onde a câmera do jogo fica: pelo menos um dos dois olhos à vista, sempre que ela está atrás de alguém."""
    from mathutils import Vector

    still = [t for label, _, t in em_pe() if label == "HeadPupila"]
    least = {"Idle": 0.8, "Walk": 0.95, "Run": 0.9, "Alert": 0.8, "Ready": 0.9, "Fly": 0.9, "SwingA": 0.8, "SwingB": 0.8, "Brace": 0.9}
    bad = []
    for kind, part in least.items():
        looks = []
        for t, pose in poses()[kind]:
            tree = _tree([f for _, f in posto(pose, without=EYES)])
            pupil = [f for _, f in posto(pose, only={"HeadPupila"})]
            for yaw, up in ((0, 10), (-35, 10), (35, 10), (0, 30)):
                a, e = math.radians(yaw), math.radians(up)
                way = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
                seen = 0
                for right in (True, False):
                    dots = [sum(f[1:], f[0]) / 3 for f, s in zip(pupil, still) if (s[0].x > 0) == right]
                    seen += sum(1 for p in dots if tree.ray_cast(p + way * 0.03, way)[0] is None) > 0.5 * len(dots)
                looks.append((round(t, 2), (yaw, up), seen))
        share = sum(1 for look in looks if look[2]) / len(looks)
        if share < part:
            bad.append((kind, round(share, 2), [(t, view) for t, view, n in looks if not n]))
    assert not bad, bad


def test_nobody_sinks():
    """Com o modelo de verdade: nem a pata, nem a barriga, nem o queixo entram no chão. (O rabo é mole: deitada, ele encosta.)"""
    worst = {}
    for kind in WHEN:
        for t, pose in poses()[kind]:
            for label, face in posto(pose):
                low = min(p.y for p in face)
                if low < (-0.24 if label.startswith("Tail") else -0.16):
                    worst[kind, label] = min(worst.get((kind, label), (0, 0)), (round(low, 2), round(t, 2)))
    assert not worst, worst
