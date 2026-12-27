"""O Ladrão Noel vivo (art/blender/LadraoNoel.py, Config.NoelLook): o peso dele e o somado com o corpo (não pode passar o da estátua que ele troca), os rótulos que o jogo
procura, o tamanho igual ao da ficha, a roupa sem buraco, nada solto. E, com o modelo de verdade nas poses do Shared/NoelClips: no primeiro quadro ele é a estátua (a mesma
silhueta de três lados, a mesma altura, as mesmas cores, o presente e o saco no mesmo lugar); a mão da corda está na corda; o presente não entra na cara nem na barriga; os
presentes do saco não saem voando quando ele pula; o rosto aparece para quem nasce na praça; e ele cabe onde a estátua fica, entre os presentes da árvore. As contas dos
clipes ficam no noelclips_spec.luau; quem troca um pelo outro e toca é o Clerks (clerks_spec)."""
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

from test_atendentes_balcao import LIMB, R15, SIDED, _tree, area  # noqa: E402
from test_cadeia_modelos import SHARED, box, build, check_script, check_stats, labels, rows  # noqa: E402

NAME, STATUE = "NoeLadrao", "LadraoNoel"
MODELS = {NAME: ("LadraoNoel", 2032, 26)}  # nome: (script, teto de triângulos, máximo de peças sem a Pivot)
NATAL = {STATUE: ("Natal", 0, 0), "ArvoreNatal": ("Natal", 0, 0)}
FACE = {"HeadOlho", "HeadPisca", "HeadBoca", "HeadBarba", "HeadBarbaCaida"}
KINDS = {"Idle": 104, "Greet": 32, "Give": 34}  # tipo: os instantes conferidos
SPAWN = (0.0, 4.4, -19.8)  # o olho de quem nasce, no quadro dele: o disco fica a 20 studs, à frente
TREE = 9.1  # a distância do pé dele até o meio da árvore (Config.Natal.GiverAt), que fica atrás


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("LadraoNoel")


@pytest.fixture(autouse=True)
def _blender():
    """O mathutils só existe depois do bpy: assim cada teste também roda sozinho (e, sem o Blender, todos ficam de fora)."""
    script()


_data = {}


def data():
    """A ficha de verdade (o Config rodado), o tempo de cada clipe e as poses do NoelClips, resolvidas pelo Lune: poses = { tipo: [(segundo, { membro: matriz })] }."""
    if not _data:
        if not (shutil.which("lune") or os.path.exists(os.path.expanduser("~/.local/bin/lune"))):
            pytest.skip("lune não instalado")
        script()
        import ladroes

        first = ladroes.ask_lune([], "noel")
        clip = {kind: "NoeNoel" + kind for kind in KINDS}
        keys = [(kind, first["clips"][clip[kind]] * k / count) for kind, count in KINDS.items() for k in range(count)]
        poses = {}
        for (kind, t), pose in zip(keys, ladroes.ask_lune([dict(person=1, clip=clip[kind], t=t) for kind, t in keys], "noel")["poses"]):
            poses.setdefault(kind, []).append((t, pose))
        _data.update(look=first["look"], person=first["look"]["People"][0], long={kind: first["clips"][clip[kind]] for kind in KINDS}, poses=poses)
    return _data


def every():
    """Todos os instantes conferidos: (tipo, segundo, pose)."""
    return [(kind, t, pose) for kind, found in data()["poses"].items() for t, pose in found]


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
    """Ele de pé no tamanho do jogo: [(rótulo, membro, [3 pontos])]; o corpo de todos vem como "membro(corpo)"."""
    if _body:
        return _body
    from mathutils import Vector

    S = script()
    import Pedestres as P

    tall, wide, head = S.SIZE

    def place(label, v, mirror):
        x, y, z = (-v.x if mirror else v.x), v.y, v.z
        if label.startswith("Head"):
            return Vector((x * head, S.NECK * tall + (y - S.NECK) * head, z * head))
        return Vector((x * wide, y * tall, z * wide))

    def add(label, faces, mirror=False):
        where = re.match("|".join(R15), label).group(0)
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


def statue(*which):
    """A estátua do Natal.py, no mesmo quadro: [(rótulo, [3 pontos])]."""
    out = []
    for g in build(STATUE, NATAL).groups.values():
        if g["label"] != "Pivot" and (not which or g["labels"] & set(which)):
            for f in g["bm"].faces:
                pts = [v.co.copy() for v in f.verts]
                out.extend((g["label"], [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    return out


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


def limb_at(pose, limb, p):
    """Onde está, na pose, um ponto do boneco em pé que vai com aquele membro."""
    from mathutils import Matrix, Vector

    m = pose[limb]
    return Matrix((m[3:6], m[6:9], m[9:12])) @ Vector(p) + Vector(m[:3])


def palm(pose, side):
    tall, wide, _ = script().SIZE
    return limb_at(pose, side + "Hand", (0.97 * wide * (1 if side == "Right" else -1), 1.65 * tall, 0))


# ------------------------------------------------------------------------------------------------------------------------------- o modelo


def test_stats():
    check_stats(NAME, MODELS)
    assert not [p for p in rows()[NAME]["parts"] if "Neon" in p], "nada dele brilha sozinho"


def test_he_weighs_no_more_than_the_statue():
    """Ele entra no lugar dela: o que é dele, mais as peças do corpo de todos que ele veste (as de lado, duas vezes)."""
    drawn = len([1 for _ in body()])
    assert drawn <= rows()[STATUE]["triangles"] <= 3500, (drawn, rows()[STATUE]["triangles"])
    # nem com tudo o que ele não mostra junto (as peças de momento somem, mas pesam): a conta acima já é com elas
    assert {"HeadBarbaCaida", "HipCalombo", "HipBicho", "HeadPisca"} <= {label for label, *_ in body()}


def test_script_builds_what_models_json_says():
    check_script("LadraoNoel", MODELS)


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
    """O tamanho da ficha é o do desenho; os rótulos do rosto e das peças de momento existem; tudo diz de que membro é; e o pé dos clipes é o da bota desenhada."""
    S, person, got = script(), data()["person"], labels(NAME)
    assert (*person["Scale"], person["Head"]) == S.SIZE
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert FACE <= got and {*person["Wink"], person["Scream"]} <= got and "HeadPupila" not in got, "a pupila é um furo no branco do olho"
    assert rows()[NAME]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    assert {label for label, *_ in moments()} <= got, "peça de momento que o modelo não tem"
    assert {label for label in got if label.startswith("HandR")} == {"HandRPresente", "HandRFita"}
    kit, colors = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}, person["Colors"]
    for where, pieces in person["Wear"].items():
        assert set(pieces if where == "Mouth" else pieces[::2]) <= kit, (where, pieces)
        assert where == "Mouth" or set(pieces[1::2]) <= set(colors), (where, pieces)
    with open(os.path.join(SHARED, "NoelClips.luau"), encoding="utf-8") as f:
        toe = float(re.search(r"^local TOE = ([\d.]+)", f.read(), re.M).group(1))
    boot = [p for label, t in dressed(only=lambda label: label == "FootRBota") for p in t]
    assert toe == pytest.approx(-min(p.z for p in boot), abs=0.02), "o pé dos clipes não é o da bota"


def test_the_foot_is_on_the_ground():
    assert -0.03 <= min(p.y for label, t in dressed() for p in t) <= 0.02


def test_dressed_without_holes():
    """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco): parado, e com cada peça de momento aparecendo."""
    from mathutils import Vector

    states = []
    for _, kind, a, b, _ in moments():
        now = (a + min(b, data()["long"][kind])) / 2
        on = {label for label, k, since, to, _ in moments() if k == kind and since <= now < to}  # com as que ainda crescem
        assert ("HandRPresente" in on) == ("HandRFita" in on), "a fita e o presente aparecem juntos"
        if on not in states:
            states.append(on)
    for on in states:
        faces = dressed(hidden_parts() - on)
        names, triangles = [label for label, _ in faces], [t for _, t in faces]
        tree = _tree(triangles)
        normals = [(b - a).cross(c - a) for a, b, c in triangles]
        lo, hi = (Vector(v) for v in box([p for t in triangles for p in t]))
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
    """Toda peça encosta no corpo ou em outra peça do mesmo membro (os presentes do saco, no saco: vão com o tronco, e o saco com o quadril)."""
    parts, limb = {}, {}
    for label, where, t in body():
        if area(t) > 1.5e-4:
            parts.setdefault(label, []).append(t)
            limb[label] = "tronco" if where in ("UpperTorso", "LowerTorso") else where
    pieces = [(label, piece) for label, faces in parts.items() if "(corpo)" not in label for piece in islands(faces)]
    loose = []
    for k, (label, piece) in enumerate(pieces):
        rest = [f for other, fs in parts.items() if "(corpo)" in other and limb[other] == limb[label] for f in fs]
        rest += [f for n, (other, fs) in enumerate(pieces) if n != k and limb[other] == limb[label] for f in fs]
        tree = _tree(rest)
        gap = min(tree.find_nearest(a.lerp(b, i / 8))[3] for f in piece for a, b in zip(f, (*f[1:], f[0])) for i in range(8))
        if gap > 0.05:
            loose.append((label, round(gap, 3), [round(v, 2) for v in middle(piece)]))
    assert not loose, loose


def test_the_money_sign_lies_on_the_sack():
    """O cifrão é uma fita sem beirada: deitado no pano do saco, parece pintado; solto dele, de lado aparecia voando."""
    from mathutils import Vector

    faces = dressed(only=lambda label: label in ("HipCifrao", "HipSaco"))
    sack = _tree([t for label, t in faces if label == "HipSaco"])
    gaps = []
    for a, b, c in (t for label, t in faces if label == "HipCifrao"):
        for p in (a + (b - a) * i / 8 + (c - a) * j / 8 for i in range(9) for j in range(9 - i)):
            gaps.append(sack.ray_cast(p + Vector((0, 0, 2)), Vector((0, 0, -1)), 4)[3] - 2)
    assert len(gaps) > 500 and min(gaps) > 0 and max(gaps) < 0.04, (len(gaps), round(min(gaps), 3), round(max(gaps), 3))


def test_the_boots_open_only_at_the_sole():
    """O cano fecha em volta da canela (da mesma cor). Aberto, a perna que se inclina no aceno passava por ele, e a borda sobrava dos lados, em dentes."""
    for boot in ("FootRBota", "FootLBota"):
        edges = {}
        for _, t in dressed(only=lambda label, boot=boot: label == boot):
            corners = [tuple(round(v, 3) for v in p) for p in t]
            for pair in zip(corners, (*corners[1:], corners[0])):
                edges.setdefault(frozenset(pair), []).append(max(p[1] for p in pair))
        loose = [high for (high, *more) in edges.values() if not more]
        assert len(loose) == 8 and max(loose) < 0.05, (boot, len(loose), loose)


def test_the_wink_covers_the_eyes():
    """O olho fechado fica na frente do branco de cada olho e do furo da pupila: quando ele aparece, não sobra olho aberto."""
    from mathutils import Vector

    faces = dressed(hidden_parts() - {"HeadPisca"})
    white = [t for label, t in faces if label == "HeadOlho"]
    assert len({t[0].x > 0 for t in white}) == 2
    lid = _tree([t for label, t in faces if label.startswith("Head") and label != "HeadOlho"])
    spots = [sum(t, Vector()) / 3 for t in white if min(p.z for p in t) < max(p.z for f in white for p in f) - 0.05]
    bad = [[round(v, 2) for v in p] for p in spots if lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is None]
    assert len(spots) > 20 and not bad, (len(spots), bad)


# ------------------------------------------------------------------------------------------------------------------------- a mesma pessoa da estátua


def first():
    return data()["poses"]["Idle"][0][1]


def hexes(name):
    return {p.split("_")[1] for p in rows()[name]["parts"] if p != "Pivot"}


def test_same_size_and_same_colors_as_the_statue():
    """A altura, a largura, a frente e o fundo são os dela; cada cor dele é uma dela (ou quase: duas peças da mesma cor no mesmo membro levam um tom vizinho)."""
    lo, hi = box([p for _, t in scene("Idle", 0, first()) for p in t])
    slo, shi = rows()[STATUE]["min"], rows()[STATUE]["max"]
    assert abs(hi[1] - shi[1]) < 0.05 and 5.1 < hi[1] < 5.3, (hi[1], shi[1])
    assert all(abs(a - b) < 0.22 for a, b in zip((*lo, *hi), (*slo, *shi))), ([round(v, 2) for v in (*lo, *hi)], [round(v, 2) for v in (*slo, *shi)])
    def rgb(h):
        return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    hers = [rgb(h) for h in hexes(STATUE)]
    lamps = {p.split("_")[1] for p in rows()[NAME]["parts"] if p.startswith("HipBicho")}  # os olhos de quem mora no saco: a estátua não tem ninguém lá dentro
    for h in hexes(NAME) - lamps:
        assert min(max(abs(a - b) for a, b in zip(rgb(h), c)) for c in hers) <= 6, h
    skin = data()["person"]["Colors"]
    assert all(min(max(abs(a - b) for a, b in zip(c, h)) for h in hers) <= 6 for c in skin.values()), skin


def silhouette(faces, eye, up=(0, 1, 0), step=0.08):
    """As casas de uma grade que o desenho cobre, visto de `eye` (câmera reta, olhando para o meio dele)."""
    from mathutils import Vector

    way = (Vector((0, 2.6, 0)) - Vector(eye)).normalized()
    side = way.cross(Vector(up)).normalized()
    top = side.cross(way)
    tree, out = _tree([t for _, t in faces]), set()
    for i in range(-36, 37):
        for j in range(-36, 37):
            p = Vector((0, 2.6, 0)) + side * (i * step) + top * (j * step) - way * 20
            if tree.ray_cast(p, way)[0] is not None:
                out.add((i, j))
    return out


def test_the_first_frame_is_the_statue():
    """A troca não pula aos olhos: de frente (de onde se nasce), de lado e de três quartos, a mancha dos dois é quase a mesma."""
    his, hers = scene("Idle", 0, first()), statue()
    for eye, least in (((0, 4.4, -19.8), 0.93), ((14, 5, -14), 0.92), ((-14, 5, -14), 0.92), ((-20, 4, 0), 0.9)):
        a, b = silhouette(his, eye), silhouette(hers, eye)
        same = len(a & b) / len(a | b)
        assert same >= least, (eye, round(same, 3))


def test_the_same_things_in_the_same_places():
    """O presente na mão, o rosto, o gorro, o saco e o cifrão ficam onde estavam."""
    def mid(faces):
        return middle([t for _, t in faces])
    pose = first()
    his = {"gift": mid(posed(pose, only=lambda label: label == "HandRPresente")), "eyes": mid(posed(pose, only=lambda label: label == "HeadOlho")),
           "nose": mid(posed(pose, only=lambda label: label == "HeadNariz")), "money": mid(posed(pose, only=lambda label: label == "HipCifrao")),
           "sack": mid(posed(pose, only=lambda label: label == "HipSaco"))}
    green = statue("Cifrao")  # (o presente da mão e o cifrão do saco são da mesma cor: uma peça só)
    hers = {"gift": mid([f for f in green if f[1][0].z < 0]), "eyes": mid(statue("Olho")), "nose": mid(statue("Nariz")), "money": mid([f for f in green if f[1][0].z > 1]),
            "sack": mid(statue("Saco"))}
    far = {k: round((his[k] - hers[k]).length, 2) for k in his}
    assert all(d < (0.22 if k == "gift" else 0.15) for k, d in far.items()), far


# ------------------------------------------------------------------------------------------------------------------------------- nas poses


def test_the_hand_is_on_the_rope_and_in_the_sack():
    """Parado, a mão do saco fecha na corda; e, enquanto remexe, a do presente está encostada no saco e o que ela segura, dentro da boca dele."""
    from mathutils import Vector

    rope = [t for label, t in posed(first(), only=lambda label: label == "HipCorda")]
    near = min(_tree(rope).find_nearest(palm(first(), "Left"))[3], 9)
    assert near < 0.16, ("a corda passa longe da mão", round(near, 2))
    cloth = [p for label, t in dressed(only=lambda label: label == "HipSaco") for p in t]
    rim = [p for p in cloth if p.y > max(q.y for q in cloth) - 0.3]
    mouth, wide = sum(rim, Vector()) / len(rim), 0.62  # o meio da boca do saco e o raio dela por dentro
    gone = min(b for label, kind, a, b, grow in moments() if (label, kind) == ("HandRPresente", "Give"))
    grows = min(a for label, kind, a, b, grow in moments() if (label, kind, grow) == ("HandRPresente", "Give", True))
    checked = 0
    for t, pose in data()["poses"]["Give"]:
        if gone + 0.03 <= t <= grows:
            sack = _tree([f for _, f in posed(pose, only=lambda label: label in ("HipSaco", "HipCorda"))])
            far = sack.find_nearest(palm(pose, "Right"))[3]
            assert far < 0.3, ("a mão não chega ao saco", round(t, 2), round(far, 2))
            gift = [p for _, f in posed(pose, only=lambda label: label == "HandRPresente") for p in f]
            away = sum(gift, Vector()) / len(gift) - limb_at(pose, "LowerTorso", mouth)
            assert math.hypot(away.x, away.z) < wide and -0.75 < away.y < 0.3, ("o presente não está na boca do saco", round(t, 2), [round(v, 2) for v in away])
            checked += 1
    assert checked >= 5


def test_the_present_stays_out_of_him():
    """O presente encosta na orelha e passa pela barriga, mas não entra neles: nenhum canto da caixa passa mais que um dedo da pele ou do casaco."""
    from mathutils import Vector

    worst = {}
    for kind, t, pose in every():
        if "HandRPresente" not in lit(kind, t):
            continue
        gift = [p for _, f in posed(pose, only=lambda label: label == "HandRPresente") for p in f]
        center = sum(gift, Vector()) / len(gift)
        for where in ("Head", "Torso"):
            skin = [(label, f) for label, f in scene(kind, t, pose) if label.startswith(where) and label not in ("TorsoAzul", "TorsoOuro")]
            tree = _tree([f for _, f in skin])
            for p in gift:
                way = p - center
                hit = tree.ray_cast(center, way.normalized(), way.length)
                if hit[0] is not None:
                    deep = way.length - hit[3]
                    if deep > worst.get(where, (0,))[0]:
                        worst[where] = (round(deep, 2), kind, round(t, 2), skin[hit[2]][0])
    assert all(v[0] < 0.2 for v in worst.values()), worst


def test_the_sack_keeps_what_comes_out_of_it():
    """O saco pula com o quadril e os presentes dele vão com o tronco: em toda pose eles continuam na boca do saco, e o saco não arrasta no chão."""
    from mathutils import Vector

    lowest = 9.0
    for kind, t, pose in every():
        faces = posed(pose, only=lambda label: label in ("HipSaco", "HipCorda"))
        tree = _tree([f for _, f in faces])
        lowest = min(lowest, min(p.y for label, f in faces if label == "HipSaco" for p in f))
        blue = [p for _, f in posed(pose, only=lambda label: label == "TorsoAzul") for p in f]
        foot = min(p.y for p in blue)
        base = [p for p in blue if p.y < foot + 0.2]
        spot = sum(base, Vector()) / len(base)
        gap = tree.find_nearest(spot)[3]
        assert gap < 0.42, ("o presente do saco está voando", kind, round(t, 2), round(gap, 2))
    assert lowest > 0.35, ("o saco arrasta no chão", round(lowest, 2))


def test_the_face_shows_from_the_spawn():
    """De onde se nasce, o rosto está sempre à vista: nem o presente no ouvido nem a mão do aceno tapam os dois olhos. (Quando ele olha para o saco, um basta.)"""
    from mathutils import Vector

    eye = Vector(SPAWN)
    hidden = []
    for kind, t, pose in every():
        faces = scene(kind, t, pose)
        tree = _tree([f for _, f in faces])
        seen = {}
        for label, f in faces:
            if label in ("HeadOlho", "HeadPisca", "HeadBarbaCaida") and f[0].y > 3:
                mid = sum(f, Vector()) / 3
                way = mid - eye
                hit = tree.ray_cast(eye, way.normalized())
                side = "R" if (limb_at(pose, "Head", (0.3, 0, 0)) - limb_at(pose, "Head", (0, 0, 0))).dot(mid - limb_at(pose, "Head", (0, 3.4, 0))) > 0 else "L"
                seen[side] = seen.get(side, 0) + (hit[0] is not None and abs(hit[3] - way.length) < 0.02)
        if sum(1 for n in seen.values() if n >= 3) < (1 if kind == "Idle" else 2):
            hidden.append((kind, round(t, 2), seen))
    assert not hidden, hidden[:8]


def tree_faces():
    """A árvore no quadro dele: [(rótulo, [3 pontos])]. Ele olha para fora, de costas para o tronco, em cima da base (y = 1)."""
    from mathutils import Vector

    out = []
    for g in build("ArvoreNatal", NATAL).groups.values():
        for f in g["bm"].faces if g["label"] != "Pivot" else []:
            pts = [Vector((-v.co.x, v.co.y - 1.0, TREE - v.co.z)) for v in f.verts]
            if min(p.length for p in pts) < 7:
                out.extend((g["label"], [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    return out


def test_the_lamp_stays_behind_the_hat():
    """Uma lâmpada da árvore fica atrás do gorro (o da estátua já encosta nela): nem quando ele ri para trás ela aparece na frente da cabeça dele."""
    from mathutils import Vector

    lamp = [f for label, f in tree_faces() if label.startswith("Luz") and all(p.y > 4 and abs(p.x) < 1.2 and abs(p.z) < 1.4 for p in f)]
    assert len(lamp) > 30, "a lâmpada mudou de lugar?"
    bulb, spots = _tree(lamp), [sum(f, Vector()) / 3 for f in lamp]
    seen = []  # os pontos dela que cada olho vê: (o olho, para onde, a que distância)
    for eye in (Vector(SPAWN), Vector((0, 4.2, -9)), Vector((4, 4.4, -9)), Vector((-4, 4.4, -9))):
        ways = [((p - eye).normalized(), (p - eye).length) for p in spots]
        seen.append([(eye, way, far) for way, far in ways if abs(bulb.ray_cast(eye, way)[3] - far) < 0.01])
    for kind, t, pose in every():
        head = _tree([f for label, f in scene(kind, t, pose) if label.startswith("Head")])
        front = max(sum((head.ray_cast(eye, way)[3] or 0) > far for eye, way, far in rays) for rays in seen)
        assert front <= 0.1 * len(lamp), (kind, round(t, 2), front, len(lamp))


def test_he_fits_where_the_statue_stands():
    """Entre os presentes da árvore, em cima da base: em nenhuma pose ele chega perto deles, nem passa dos números do pedido (x de -1,9 a 1,7 e z de -1,6 a 2,4) mais que
    um braço. (O galho de cima fica de fora: a lâmpada dele já encosta no gorro da estátua.)"""
    around = [f for _, f in tree_faces() if min(p.y for p in f) < 4.5 and max(p.y for p in f) > 0.05]
    assert len(around) > 100
    tree, close = _tree(around), 9.0
    lo, hi = [9.0] * 3, [-9.0] * 3
    for kind, t, pose in every():
        pts = [p for _, f in scene(kind, t, pose) for p in f]
        a, b = box(pts)
        lo, hi = [min(x, y) for x, y in zip(lo, a)], [max(x, y) for x, y in zip(hi, b)]
        close = min(close, min(tree.find_nearest(p)[3] for p in pts[::7]))
    assert close > 0.5, ("encosta nos presentes da árvore", round(close, 2))
    assert lo[0] > -2.6 and hi[0] < 2.4 and lo[2] > -2.2 and hi[2] < 2.75 and hi[1] < 5.45, ([round(v, 2) for v in lo], [round(v, 2) for v in hi])


def test_the_beard_falls_and_comes_back():
    """A barba caída fica pendurada: inteira abaixo da boca, com o elástico subindo até as orelhas, e o queixo de fora com a barba por fazer."""
    faces = dressed(only=lambda label: label in ("HeadBarba", "HeadBarbaCaida", "HeadBoca", "HeadOlho"))
    def of(label):
        return [p for name, t in faces if name == label for p in t]
    mouth, on = box(of("HeadBoca")), box(of("HeadBarba"))
    assert on[0][1] < mouth[0][1] and on[1][1] > mouth[1][1], "no lugar, a barba dá a volta na boca"
    white = [p for name, t in faces if name == "HeadBarbaCaida" for p in t if abs(p.x) < 0.35 and p.z < -0.6 and p.y < mouth[0][1] + 0.1]
    assert white and max(p.y for p in white) < mouth[0][1] + 0.1, "caída, ela não tapa a boca"
    fallen = box(of("HeadBarbaCaida"))
    assert fallen[0][1] < on[0][1] - 0.35 and fallen[1][1] > on[1][1] - 0.1, (fallen, on)
