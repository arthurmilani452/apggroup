"""Os atendentes das lojas pequenas (art/blender/AtendentesBalcao.py e, os das seis lojas novas, AtendentesNovos*.py; Config.ClerkLook): o peso, os rótulos que o jogo procura, o tamanho igual ao da ficha,
a roupa sem buraco (também com cada peça de momento aparecendo), nada solto, a silhueta de cada um por cima do balcão e as mãos segurando o que é deles. E, com o
modelo de verdade nas poses do Shared/ClerkClips e o balcão na frente: o olho sempre aparece, escondido ninguém passa muito por cima, ninguém afunda nem atravessa o
balcão. As contas dos clipes ficam no clerkclips_spec.luau; quem põe na loja e toca é o Clerks (clerks_spec.luau)."""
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

from test_cadeia_modelos import SHARED, box, build, check_script, check_stats, labels, rows  # noqa: E402

# quem é (na ordem da ficha) e o script que desenha
SCRIPTS = {**dict.fromkeys(("Padaria", "Sorveteria", "Brinquedos", "Arcade", "Relojoaria"), "AtendentesBalcao"), "PetShop": "AtendentesNovos", "Surf": "AtendentesNovos",
           "Fosseis": "AtendentesNovosB", "Tenis": "AtendentesNovosB", "Antiquario": "AtendentesNovosC", "Cambio": "AtendentesNovosC"}
PESSOAS = tuple(SCRIPTS)
MODELS = {f"Atd{p}": (file, 1500, 22) for p, file in SCRIPTS.items()}  # nome: (script, teto de triângulos, máximo de peças sem a Pivot)
LIMB = re.compile(r"^(Head|Torso|Hip|Root|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
SIDED = ("Arm", "Fore", "Hand", "Leg", "Shin", "Foot")
FACE = {"HeadOlho", "HeadPupila", "HeadPisca", "HeadPiscaRisco", "HeadBoca"}
R15 = {"Head": "Head", "Torso": "UpperTorso", "Hip": "LowerTorso", "Root": "HumanoidRootPart", "Arm": "UpperArm", "Fore": "LowerArm", "Hand": "Hand", "Leg": "UpperLeg",
       "Shin": "LowerLeg", "Foot": "Foot"}
COUNTER, BACK, HALF, DEEP = 3.1, 1.6, 4.0, 3.0  # o balcão pequeno: a altura, a distância do pé até ele, metade da largura e a fundura (studs)
OLHOS = {"Arcade": 1}  # o Cabelo só tem um olho de fora; os outros, dois
# o que cada um segura desde o começo: { o começo do rótulo do que está na mão: os dedos que fecham em volta }
MAO = {"Sorveteria": {"HandRCabo": "HandRDedos", "HandLCasca": "HandLDedos"}, "Arcade": {"HandRJogo": "HandRDedos"}, "Relojoaria": {"HandRRelogio": "HandRDedos"},
       "PetShop": {"HandREscova": "HandRLuva"}, "Surf": {"HandRParafina": "HandRDedos"}, "Fosseis": {"HandRCabo": "HandRDedos", "HandLOsso": "HandLDedos"},
       "Tenis": {"HandLCadarco": "HandLDedos"}, "Antiquario": {"HandRCabo": "HandRDedos"}, "Cambio": {"HandLMaco": "HandLDedos"}}


def _text():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def ficha():
    """A linha de cada um no Config.ClerkLook.People, em texto."""
    look = re.search(r"^Config\.ClerkLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)
    return {re.search(r'Id = "(\w+)"', p).group(1): p for p in re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M)}


def lune(asks=()):
    """A ficha de verdade (o Config rodado) e as poses pedidas, pelo Lune."""
    if not (shutil.which("lune") or os.path.exists(os.path.expanduser("~/.local/bin/lune"))):
        pytest.skip("lune não instalado")
    script()
    import ladroes

    return ladroes.ask_lune(list(asks), "balcao")


_momentos = {}


def momentos(who):
    """As peças que só aparecem num trecho: [(rótulo, clipe, de, até, cresce?)]."""
    if not _momentos:
        _momentos.update({p["Id"]: [(r["Label"], r["Kind"], r["From"], r["To"], bool(r.get("Grow"))) for r in p.get("Props") or ()] for p in lune()["look"]["People"]})
    return _momentos[who]


def escondidas(who):
    """O que não se vê com ele parado à toa: o olho fechado e as peças de momento."""
    return {"HeadPisca", "HeadPiscaRisco"} | {label for label, *_ in momentos(who)}


def acesas(who, kind, t):
    """O que está escondido naquele instante do clipe, e as que estão crescendo com o tamanho delas (como na tela)."""
    on, grow = set(), {}
    for label, k, a, b, up in momentos(who):
        if k == kind and a <= t < b:
            on.add(label)
            if up:
                grow[label] = 0.15 + 0.85 * ((t - a) / (b - a)) ** 0.6
    return escondidas(who) - on, grow


def roupa(who):
    """O que ele veste do corpo de todos: { parte: [peça, cor, ...] }, o dele por cima do comum."""
    def wear(text):
        return {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", text)}
    common = re.search(r"^Config\.PedestrianLook = \{\n.*?^\tWear = \{\n(.*?)^\t\},", _text(), re.S | re.M).group(1)
    return wear(common) | wear(re.search(r"\bWear = \{ (.*) \},$", ficha()[who], re.M).group(1))


def numbers(text, key):
    return [float(v) for v in re.search(rf"\b{key} = \{{([^{{}}]*)\}}", text).group(1).split(",")]


def spot(who):
    return {k: float(v) for k, v in re.findall(r"\b(U|Back|Up) = (-?[\d.]+)", re.search(r"\bSpot = \{([^{}]*)\}", ficha()[who]).group(1))}


def script(who="Padaria"):
    pytest.importorskip("bpy")
    return importlib.import_module(SCRIPTS[who])


_corpo, _em_pe = {}, {}


def em_pe(who):
    """Ele de pé, do tamanho do jogo: [(rótulo, membro, [3 pontos])], o corpo de todos e as peças dele."""
    if who in _em_pe:
        return _em_pe[who]
    from mathutils import Vector

    L = script(who)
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
        where = re.match("|".join(R15), label).group(0)
        limb = ({"R": "Right", "L": "Left"}[label[len(where)]] if where in SIDED else "") + R15[where]
        for f in faces:
            pts = [place(label, v, mirror) for v in f]
            pts = pts[::-1] if mirror else pts
            out.extend((label, limb, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    add("Head(corpo)", _corpo["Cabeca"])
    for where, pieces in roupa(who).items():
        for piece in pieces[::2] if where in R15 else []:
            for side in ("R", "L") if where in SIDED else ("",):
                add(f"{where}{side}(corpo)", _corpo[piece], side == "L")
    for g in build(f"Atd{who}", MODELS).groups.values():
        if g["label"] != "Pivot":
            add(g["label"], [[v.co for v in f.verts] for f in g["bm"].faces])
    _em_pe[who] = out
    return out


def area(t):
    return (t[1] - t[0]).cross(t[2] - t[0]).length / 2


def vestido(who, without=()):
    """Sem os contrapesos (um triângulo de nada, que só diz ao jogo de onde a peça cresce)."""
    return [(label, t) for label, _, t in em_pe(who) if label not in without and area(t) > 1.5e-4]


# tipo: os instantes conferidos (partes do clipe)
WHEN = {"Idle": 48, "Greet": 10, "Scare": 10, "Hide": 8, "Peek": 14, "Rise": 12}
_poses = {}


def poses():
    """{ (quem, tipo): [(segundo, { membro: matriz })] }: as poses do ClerkClips, resolvidas pelo Lune."""
    if not _poses:
        length = lune()["clips"]
        keys, asks = [], []
        for i, who in enumerate(PESSOAS):
            for kind, count in WHEN.items():
                name = f"Atd{who}{kind}"
                for k in range(count):
                    keys.append((who, kind, length[name] * k / count))
                    asks.append(dict(person=i + 1, clip=name, t=keys[-1][2]))
        for (who, kind, t), pose in zip(keys, lune(asks)["poses"]):
            _poses.setdefault((who, kind), []).append((t, pose))
    return _poses


def posto(who, pose, only=None, without=(), grow=None):
    """O modelo na pose: [(rótulo, [3 pontos])]; grow = { rótulo: tamanho }, em volta do meio da caixa da peça, como na tela."""
    from mathutils import Matrix, Vector

    at = {limb: (Matrix((m[3:6], m[6:9], m[9:12])), Vector(m[:3])) for limb, m in pose.items()}
    at.setdefault("HumanoidRootPart", (Matrix.Identity(3), Vector()))
    middle = {}
    for label in grow or {}:
        lo, hi = box([p for other, _, t in em_pe(who) if other == label for p in t])
        middle[label] = (Vector(lo) + Vector(hi)) / 2
    out = []
    for label, limb, t in em_pe(who):
        if label in without or (only and not only(label)) or area(t) <= 1.5e-4:
            continue
        r, o = at[limb]
        if label in middle:
            t = [middle[label] + (p - middle[label]) * grow[label] for p in t]
        out.append((label, [r @ p + o for p in t]))
    return out


def balcao(who):
    """As faces do balcão no lugar dele, visto do pé do atendente: o chão da loja fica em -Up e o meio do balcão, em -U."""
    from mathutils import Vector

    where = spot(who)
    # u = para a direita de quem sai da loja; o atendente olha para a porta: a direita dele é a mesma
    x0, x1, y0, y1, z0, z1 = -HALF - where["U"], HALF - where["U"], -where["Up"], COUNTER - where["Up"], -BACK - DEEP, -BACK
    c = [Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return [[c[i] for i in q] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]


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


@pytest.mark.parametrize("file", sorted(set(SCRIPTS.values())))
def test_script_builds_what_models_json_says(file):
    check_script(file, {name for name, row in MODELS.items() if row[0] == file})


@pytest.mark.parametrize("name", sorted(MODELS))
def test_the_file_is_what_the_script_draws(name):
    """O FBX que vai para o Roblox, lido de volta: os triângulos do desenho, no mesmo lugar e virados para o mesmo lado (o Roblox não desenha o avesso)."""
    script()
    import bmesh
    import bpy
    import lowpoly as lp
    from mathutils import Matrix, Vector
    from mathutils.kdtree import KDTree

    drawn = []
    for g in build(name, MODELS).groups.values():
        bm = g["bm"].copy()
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        drawn += [(f.calc_center_median(), f.normal.copy(), g["label"]) for f in bm.faces if f.calc_area() > 1.5e-4]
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


@pytest.mark.parametrize("who", PESSOAS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; os rótulos do rosto e das peças de momento existem no modelo; e tudo começa pelo membro."""
    sheet, name = ficha()[who], f"Atd{who}"
    assert list(ficha()) == list(PESSOAS), "a ordem deles é contrato"
    tall, wide = numbers(sheet, "Scale")
    assert (tall, wide, float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))) == script(who).SIZES[who]
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert FACE <= got, sorted(FACE - got)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    assert {label for label, *_ in momentos(who)} <= got, sorted({label for label, *_ in momentos(who)} - got)
    # o jogo procura a peça pelo rótulo: a que aparece num momento não pode ter o nome da que está sempre lá
    assert not {label for label, *_ in momentos(who)} & {"HeadOlho", "HeadPupila", "HeadBoca", "HeadCabelo"}
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    colors = re.search(r"Colors = \{(.*?)\} \},", sheet).group(1) + " }"
    for where, pieces in roupa(who).items():
        assert set(pieces if where == "Mouth" else pieces[::2]) <= kit, (where, pieces)
        for color in pieces[1::2] if where != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", colors), (where, color)


def test_the_lamp_of_the_house_stays_low():
    """Pedido do dono (27/12): menos brilho dentro das lojas. Nenhuma peça deles brilha sozinha."""
    for name in MODELS:
        assert not [p for p in rows()[name]["parts"] if "Neon" in p], name


@pytest.mark.parametrize("who", PESSOAS)
def test_the_foot_is_on_the_ground(who):
    # quem fica em cima de alguma coisa: ela vai do pé até o chão da loja, e quem fica no chão não tem nada embaixo (as rodas do Rolimã andam com o pé)
    base = ("RootBloco", "RootBanco", "FootRRoda", "FootLRoda")
    lo = min(p.y for label, t in vestido(who) if not label.startswith("Root") and label not in base for p in t)
    assert -0.03 <= lo <= 0.02, lo
    under = [p.y for label, t in vestido(who) if label in base for p in t]
    up = spot(who)["Up"]
    assert (up > 0) == bool(under), (up, who)
    if under:
        # a placa do patim do Rolimã entra um tiquinho na sola, para não sobrar fresta com o pé inclinado
        assert -0.1 <= max(under) <= (0.05 if who == "Tenis" else 0.01) and abs(min(under) + up) < 0.12, (min(under), max(under), up)


# quem usa aro, viseira ou espanador tem uma fita sem a face de dentro. A foto deles sem o verso das faces (28/12) não tem buraco: só some o lado de dentro do aro dos óculos, do
# monóculo e das penas, e a cara fica até mais clara. A conta sobe por isso, e o limite deles é o número de hoje com um tiquinho de folga
AVESSO = {"Tenis": 0.013, "Antiquario": 0.027, "Cambio": 0.016}


@pytest.mark.parametrize("who", PESSOAS)
def test_dressed_without_holes(who):
    """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco): parado à toa e com cada peça de momento aparecendo."""
    from mathutils import Vector

    states = [set()]
    for label, kind, a, b, _ in momentos(who):
        on = {other for other, k, c, d, _ in momentos(who) if k == kind and c <= (a + b) / 2 < d}
        if on not in states:
            states.append(on)
    for on in states:
        dressed = vestido(who, escondidas(who) - on)
        names, triangles = [label for label, _ in dressed], [t for _, t in dressed]
        tree = _tree(triangles)
        normals = [(b - a).cross(c - a) for a, b, c in triangles]
        lo, hi = (Vector(v) for v in box([p for label, t in dressed if not label.startswith("Root") for p in t]))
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
        assert total > 3000 and len(bad) <= AVESSO.get(who, 0.008) * total, (sorted(on), len(bad), total, bad[:14])


@pytest.mark.parametrize("who", PESSOAS)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dele. (O pão no ar é a mania do Seu Manuel; o resto do que aparece num
    momento encosta em alguma coisa também.)"""
    from mathutils import Vector

    parts, limb = {}, {}
    for label, where, t in em_pe(who):
        if area(t) > 1.5e-4 and not label.startswith("Root"):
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
        gap = min(tree.find_nearest(a.lerp(b, k / 8))[3] for f in faces for a, b in zip(f, [*f[1:], sum(f, Vector()) / 3]) for k in range(8))
        if gap > (0.08 if who == "PetShop" and label in ("HeadCabelo", "TorsoEspuma") else 0.04):  # a espuma do Zeca é de bolhas: a mais solta fica a uma unha da camisa
            loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who", PESSOAS)
def test_the_wink_covers_the_eyes(who):
    """O olho fechado fica na frente de cada olho inteiro (os dois piscam juntos): quando ele aparece, a pupila some."""
    from mathutils import Vector

    dressed = vestido(who, escondidas(who) - {"HeadPisca", "HeadPiscaRisco"})
    pupil = [p for label, t in dressed if label == "HeadPupila" for p in t]
    assert len({p.x > 0 for p in pupil}) == OLHOS.get(who, 2)
    lid = _tree([t for label, t in dressed if label.startswith("Head") and label not in ("HeadPupila", "HeadOlho")])
    bad = [[round(v, 2) for v in p] for p in pupil if lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is None]
    assert not bad, bad


@pytest.mark.parametrize("who", sorted(MAO))
def test_the_hand_holds_it(who):
    """O que é dele passa por dentro da mão, e os dedos fecham em volta."""
    tall, wide, _ = script(who).SIZES[who]
    for tool, fingers in MAO[who].items():
        side = 1 if tool.startswith("HandR") else -1
        palm = (0.99 * wide * side, 1.66 * tall, 0.0)
        lo, hi = box([p for label, t in vestido(who) if label == tool for p in t])
        assert all(lo[k] - 0.25 < palm[k] < hi[k] + 0.25 for k in range(3)), (tool, "longe da mão", lo, hi, palm)
        lo, hi = box([p for label, t in vestido(who) if label == fingers and (p_side := sum(q.x for q in t) * side) > 0 for p in t])
        assert all(lo[k] - 0.2 < palm[k] < hi[k] + 0.2 for k in range(3)), (fingers, lo, hi, palm)
        assert max(hi[k] - lo[k] for k in range(3)) > 0.25, "a mão não tem dedo"


def test_what_grows_grows_from_its_place():
    """A peça que cresce sai do meio da caixa dela: a bola de chiclete, da boca; o cuco, do bolso; o pãozinho, da mão que jogou."""
    from mathutils import Vector

    def middle(who, label):
        lo, hi = box([p for other, _, t in em_pe(who) if other == label for p in t])
        return (Vector(lo) + Vector(hi)) / 2

    def nearest(who, point, only):
        tree = _tree([t for label, t in vestido(who) if only(label)])
        return tree.find_nearest(point)[3]
    assert nearest("Arcade", middle("Arcade", "HeadChiclete"), lambda label: label == "HeadBoca") < 0.25
    for label in ("TorsoMola", "TorsoCuco", "TorsoCucoBico", "TorsoCucoOlho"):
        assert nearest("Relojoaria", middle("Relojoaria", label), lambda other: other == "TorsoCorrente") < 0.3, label
    # e o que elas viram: a bola maior que a boca, o cuco inteiro para fora do bolso, acima do ombro
    lo, hi = box([p for label, t in vestido("Arcade") if label == "HeadChiclete" for p in t])
    assert hi[0] - lo[0] > 0.9 and lo[2] < min(p.z for label, t in vestido("Arcade") if label == "HeadNariz" for p in t) - 0.4, (lo, hi)
    lo, hi = box([p for label, t in vestido("Relojoaria") if label == "TorsoCuco" for p in t])
    assert (lo[1] + hi[1]) / 2 > middle("Relojoaria", "TorsoCuco").y + 0.9, (lo, hi)


def test_no_two_silhouettes_alike():
    """Da porta, o que aparece por cima do balcão não se confunde: a largura de cada faixa da cabeça e do ombro, e o que mais chama a atenção em cada um."""
    shape = {}
    for who in PESSOAS:
        dressed = vestido(who, escondidas(who))
        eye = max(p.y for label, t in dressed if label == "HeadPupila" for p in t)
        pts = [p for label, t in dressed if not label.startswith("Root") for a, b in zip(t, (*t[1:], t[0])) for p in (a, a.lerp(b, 0.5))]
        rows_ = []
        for k in range(-7, 8):  # de 0,35 em 0,35 stud, do peito até acima da cabeça, para cada lado
            inside = [p.x for p in pts if eye + 0.35 * k <= p.y < eye + 0.35 * (k + 1)]
            rows_ += [max([0.0, *inside]), max([0.0, *(-x for x in inside)])]
        shape[who] = rows_
    for a, one in enumerate(PESSOAS):
        for two in PESSOAS[a + 1:]:
            far = sum(abs(x - y) for x, y in zip(shape[one], shape[two])) / len(shape[one])
            assert far > 0.17, (one, two, round(far, 2))

    def wide(who, *labels_, axis=0):
        lo, hi = box([p for label, t in vestido(who) if label in labels_ for p in t])
        return hi[axis] - lo[axis]
    head = {who: wide(who, "Head(corpo)") for who in PESSOAS}
    belly = min(p.z for label, t in vestido("Padaria") if label.startswith("Torso") for p in t)
    assert belly > -BACK, "a barriga do Seu Manuel encosta no balcão, mas não entra"
    assert -belly > 1.3 * max(-min(p.z for label, t in vestido(who) if label == "Torso(corpo)" for p in t) for who in ("Sorveteria", "Arcade", "Relojoaria")), "e chega na frente da dos outros"
    assert wide("Padaria", "HeadBigode") > 0.75 * head["Padaria"] and wide("Padaria", "HeadBoina") > 1.05 * head["Padaria"], "o bigodão e a boina"
    assert wide("Sorveteria", "HeadCabelo") > 1.6 * head["Sorveteria"], "os dois coques, uma bola de cada lado"
    assert wide("Arcade", "HeadCabelo") > 1.25 * head["Arcade"], "o cabelão"
    puppet = [p for label, t in vestido("Brinquedos") if label in ("HandLFantoche", "HandLOlho") for p in t]
    assert max(b - a for a, b in zip(*box(puppet))) > 0.55 * head["Brinquedos"], "o fantoche tem de se ver da porta"
    assert wide("Relojoaria", "HeadCabelo") > 1.7 * head["Relojoaria"], "as duas nuvens"
    lens = {side: [p for label, t in vestido("Relojoaria") if label == "HeadPupila" for p in t if (p.x > 0) == side] for side in (True, False)}
    big, small = (box(lens[s])[1][0] - box(lens[s])[0][0] for s in (False, True))
    assert big > 1.7 * small, ("a lupa deixa um olho enorme", round(big, 2), round(small, 2))
    # e os das lojas novas
    assert wide("PetShop", "HeadPato", axis=1) > 0.6 * head["PetShop"], "o pato em cima da espuma"
    assert wide("Surf", "HeadCabelo", "HeadMecha") > 1.7 * head["Surf"], "o cabelão queimado de sol"
    assert wide("Fosseis", "HeadChapeu") > 1.4 * head["Fosseis"], "o capacete de explorador"
    assert wide("Tenis", "HeadCabelo") > 1.5 * head["Tenis"], "o cabelão redondo"
    assert wide("Antiquario", "HeadBigode") > 1.2 * head["Antiquario"] and wide("Antiquario", "HeadCartola", axis=1) > 0.8 * head["Antiquario"], "o bigodão e a cartola"
    assert wide("Cambio", "HeadViseira") > 1.2 * head["Cambio"], "a viseira de caixa"


# ------------------------------------------------------------------------------------------------------------------------------- nas poses


def olhos(who, kind, t, pose, yaw, up, extra=()):
    """Quantas das pupilas uma câmera a `yaw` graus da frente dele e `up` graus acima vê, com o balcão na frente."""
    from mathutils import Vector

    hide, grow = acesas(who, kind, t)
    # de olho fechado também se vê o olho (a pálpebra pesada do Parafina e o olho enorme no monóculo do Seu Ferrugem são o olho deles): o que não pode é uma coisa na frente
    lids = {"HeadPisca", "HeadPiscaRisco", "HeadAperto", "HeadPreguica", "HeadOlhao", "HeadPupilao"}
    tree = _tree([f for _, f in posto(who, pose, without=hide | lids | {"HeadPupila", "HeadOlho", "HeadTedio", "HeadGelo"}, grow=grow)] + list(extra))
    pupil = [f for _, f in posto(who, pose, only=lambda label: label == "HeadPupila")]
    still = [f for label, _, f in em_pe(who) if label == "HeadPupila"]
    a, e = math.radians(yaw), math.radians(up)
    way = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
    seen = 0
    for right in {f[0].x > 0 for f in still}:
        dots = [sum(f[1:], f[0]) / 3 for f, was in zip(pupil, still) if (was[0].x > 0) == right]
        seen += sum(1 for p in dots if tree.ray_cast(p + way * 0.03, way)[0] is None) > 0.5 * len(dots)
    return seen


# tipo: em quantos dos olhares (três câmeras à altura de quem entra e uma de cima, onde a câmera do jogo costuma ficar) dá para ver pelo menos um olho
SEEN = {"Idle": 0.9, "Greet": 0.95}


@pytest.mark.parametrize("who", PESSOAS)
def test_the_eyes_always_show(who):
    """Nem o balcão, nem a mão, nem o que ele segura ficam na frente dos olhos."""
    script()
    bad = []
    counter = balcao(who)
    for kind, least in SEEN.items():
        looks = [(t, view, olhos(who, kind, t, pose, *view, counter)) for t, pose in poses()[who, kind][::2] for view in ((0, 10), (-30, 10), (30, 10), (0, 30))]
        part = sum(1 for look in looks if look[2]) / len(looks)
        if part < least:
            bad.append((kind, round(part, 2), [(round(t, 2), view) for t, view, n in looks if not n]))
    assert not bad, bad


# quanto passa do balcão com a pessoa escondida, em quem tem mais alguma coisa em cima da cabeça: o coque da Sandrinha é uma bola de sorvete, o Rolimã é black power, e o
# pato do Zeca e o rato da cartola do Seu Ferrugem (com a tampa dela) ficam de vigia no lugar deles. A cabeça mesmo passa no máximo 1, e os olhos ficam embaixo
ALTO = {"Sorveteria": 2.4, "PetShop": 2.7, "Tenis": 2.8, "Antiquario": 3.8}


@pytest.mark.parametrize("who", PESSOAS)
def test_peeking_over_the_counter(who):
    """Escondido, só o alto da cabeça passa do balcão; na espiada o olho aparece (no Tio Pipo, quem espia é o fantoche)."""
    script()
    up = spot(who)["Up"]
    counter = balcao(who)
    for t, pose in poses()[who, "Hide"]:
        hide, _ = acesas(who, "Hide", t)
        rows = [(label, f) for label, f in posto(who, pose, without=hide) if not label.startswith("Root")]
        top, skull = (max(p.y for label, f in rows if one in label for p in f) + up for one in ("", "Head(corpo)"))
        eyes = max(p.y for label, f in posto(who, pose, only=lambda label: label == "HeadPupila") for p in f) + up
        assert top < COUNTER + ALTO.get(who, 2.0), (round(t, 2), round(top, 2))
        assert skull < COUNTER + (1.6 if who == "Brinquedos" else 1.0) and eyes < COUNTER - 0.3, (round(t, 2), round(skull, 2), round(eyes, 2))  # o Tio Pipo está no bloco
    seen = 0
    for t, pose in poses()[who, "Peek"]:
        if who == "Brinquedos":
            seen += min(p.y for label, f in posto(who, pose, only=lambda label: label == "HandLOlho") for p in f) + up > COUNTER + 0.4
        else:
            seen += any(olhos(who, "Peek", t, pose, *view, counter) for view in ((0, 10), (-30, 10), (30, 10), (0, 30)))
    assert seen >= 0.5 * len(poses()[who, "Peek"]), seen


@pytest.mark.parametrize("who", PESSOAS)
def test_nobody_sinks_or_comes_out_of_the_table(who):
    """Com o modelo de verdade: nada entra no chão, e ninguém brota no meio do tampo: na altura dele, a cabeça fica atrás da beira de trás do balcão (até 0,6 stud) e o
    chapéu, o cabelo e a mão, até 1,2. O pano do avental, que de verdade dobraria no chão, pode passar dele (é atrás do balcão)."""
    script()
    up, worst = spot(who)["Up"], {}
    for kind in WHEN:
        for t, pose in poses()[who, kind]:
            hide, grow = acesas(who, kind, t)
            for label, face in posto(who, pose, without=hide, grow=grow):
                if label.startswith("Root"):
                    continue
                low = min(p.y for p in face) + (up if label in ("FootRRoda", "FootLRoda") else 0)  # a roda do patim fica no chão, Up abaixo do pé dele
                if low < (-0.7 if label in ("HipAvental", "HipSaia") else -0.16):
                    worst[kind, label, "chão"] = min(worst.get((kind, label, "chão"), (0, 0)), (round(low, 2), round(t, 2)))
                for a, b in zip(face, (*face[1:], face[0])):  # onde a face corta o tampo
                    ya, yb = a.y + up - COUNTER, b.y + up - COUNTER
                    if ya * yb < 0:
                        inside = -a.lerp(b, ya / (ya - yb)).z - BACK
                        if inside > (0.6 if label == "Head(corpo)" else 1.2):
                            worst[kind, label, "tampo"] = max(worst.get((kind, label, "tampo"), (0, 0)), (round(inside, 2), round(t, 2)))
    assert not worst, worst


@pytest.mark.parametrize("who", PESSOAS)
def test_the_joke_shows_from_the_door(who):
    """A piada de cada um acontece por cima do balcão: a peça do momento aparece para quem está na porta e para a câmera alta do celular."""
    from mathutils import Vector

    script()
    joke = {"Padaria": ("HeadPao", 4.6), "Sorveteria": ("HeadGelo", 3.6), "Brinquedos": ("HandLFantoche", 4.2), "Arcade": ("HeadChiclete", 3.9), "Relojoaria": ("TorsoCuco", 5.55),
            "PetShop": ("HeadBicoFom", 6.06), "Surf": ("RootRespingo", 5.1), "Fosseis": ("RootPo", 4.2), "Tenis": ("RootLaco", 6.3), "Antiquario": ("HeadOlhao", 2.1), "Cambio": ("HandLNota", 1.4)}
    label, when = joke[who]
    t, pose = min(poses()[who, "Idle"], key=lambda row: abs(row[0] - when))
    hide, grow = acesas(who, "Idle", t)
    assert label not in hide, (label, "não está aparecendo em", t)
    tree = _tree([f for _, f in posto(who, pose, without=hide | {label}, grow=grow)] + balcao(who))
    dots = [sum(f[1:], f[0]) / 3 for _, f in posto(who, pose, only=lambda other: other == label, grow=grow)]
    for yaw, high in ((0, 12), (0, 30), (-25, 12), (25, 12)):
        a, e = math.radians(yaw), math.radians(high)
        way = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
        free = sum(1 for p in dots if tree.ray_cast(p + way * 0.02, way)[0] is None)
        assert free > 0.2 * len(dots), (label, (yaw, high), free, len(dots))
