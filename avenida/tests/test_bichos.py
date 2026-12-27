"""Os bichos da rua e do mar com juntas (art/blender/Bichos.py; Config.CritterLook; o movimento no Shared/CritterMoves): o peso e as peças, as juntas
iguais no desenho e no jogo, o pé no chão, nenhum buraco nas poses de verdade (as do CritterMoves, pelo Lune), o tamanho dentro do de hoje, o gorro de
Natal na cabeça nova, e a tela que só usa o modelo novo quando ele chega."""
import importlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_script, check_solid, check_stats, labels, near, parts, points, rows  # noqa: E402
from test_natal_tela import BAR, TUBE  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
CLIENT = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts")
# nome: (script, teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"BicPombo": ("Bichos", 1100, 11), "BicCaranguejo": ("Bichos", 1390, 14), "BicCao": ("Bichos", 1500, 14), "BicGato": ("Bichos", 1450, 14),
          "BicGaivota": ("Bichos", 1000, 14), "BicGolfinho": ("Bichos", 1400, 14), "BicPeixe": ("Bichos", 850, 14)}
# bicho: (o modelo de hoje, ou None (a gaivota de hoje é de peças simples, feita pela tela), as maiores poses: a lista de [estado, t, speed], um por cima do outro)
WALK = [["Walk", 0.06, 0]]
KINDS = {
    "Pombo": ("Pombo", {
        "anda1": [["Walk", 0.2, 0]], "anda2": [["Walk", 0.45, 0]], "anda3": [["Walk", 0.8, 0]], "bica": WALK + [["Peck", 0.255, 0]], "levanta": WALK + [["Peck", 0.38, 0]],
        "olha1": WALK + [["Look", 0.2, 0]], "olha2": WALK + [["Look", 0.5, 0]], "entorta": WALK + [["Look", 0.8, 0]], "cima": [["Fly", 0.25, 1]], "meio": [["Fly", 0, 1]],
        "baixo": [["Fly", 0.75, 1]], "abrindo": [["Fly", 0.1, 0.5]], "plana": [["Glide", 0.5, 1]]}),
    "Caranguejo": ("Caranguejo", {
        "anda1": [["Walk", 0.05, 1]], "anda2": [["Walk", 0.3, 1]], "anda3": [["Walk", 0.55, 1]], "anda4": [["Walk", 0.8, 1]], "belisca1": [["Walk", 0.1, 0], ["Stop", 0.155, 1]],
        "belisca2": [["Walk", 0.1, 0], ["Stop", 2.55, 1]], "ameaca1": [["Walk", 0.1, 0], ["Threat", 0.185, 1]], "ameaca2": [["Walk", 0.6, 1], ["Threat", 0.37, 1]],
        "vira1": [["Walk", 0.1, 0], ["Spin", 0.02, 1]], "vira2": [["Walk", 0.35, 0], ["Spin", 0.3, 1]], "vira3": [["Walk", 0.75, 1], ["Spin", 0.56, 1]],
        "vira4": [["Walk", 0.1, 0], ["Spin", 0.8, 1]],
        # a pata presa onde pisou e o corpo no limite do que ele anda sem ela (CritterMoves.Tread)
        **{f"presa{i}{lado}": [["Walk", t, 1], ["Tread", x, z]] for i, t in enumerate((0.05, 0.3, 0.55, 0.8), 1)
           for lado, x, z in (("E", -0.13, 0), ("D", 0.13, 0), ("T", 0, 0.15), ("F", 0, -0.15))}}),
    "Cachorro": ("Cachorro", {
        "anda1": [["Walk", 0.1, 1]], "anda2": [["Walk", 0.6, 1]], "trota1": [["Trot", 0.05, 1]], "trota2": [["Trot", 0.3, 1]], "trota3": [["Trot", 0.7, 1]], "corre1": [["Trot", 0.1, 2]],
        "corre2": [["Trot", 0.4, 2]], "corre3": [["Trot", 0.75, 2]], "sentando": [["Sit", 0.1, 0.5]], "senta": [["Sit", 0.1, 1]], "hein": [["Sit", 4.9, 1]],
        "coca1": [["Sit", 0.2, 1], ["Scratch", 0.5, 1]], "coca2": [["Sit", 0.2, 1], ["Scratch", 0.54, 1]]}),
    "Gato": ("Gato", {
        "anda1": [["Walk", 0.12, 1]], "anda2": [["Walk", 0.62, 1]], "trota1": [["Trot", 0.05, 1]], "trota2": [["Trot", 0.3, 1]], "trota3": [["Trot", 0.55, 1]], "corre1": [["Trot", 0.15, 2]],
        "corre2": [["Trot", 0.42, 2]], "corre3": [["Trot", 0.7, 2]], "sentando": [["Sit", 0.8, 0.5]], "senta": [["Sit", 0.8, 1]], "lambe": [["Sit", 0.8, 1], ["Lick", 0.3, 1]],
        "lava1": [["Sit", 0.8, 1], ["Lick", 0.62, 1]], "lava2": [["Sit", 0.8, 1], ["Lick", 0.72, 1]]}),
    "Gaivota": (None, {
        "sobe": [["Flap", 0, 1]], "sobe2": [["Flap", 0.13, 1]], "cima": [["Flap", 0.25, 1]], "desce": [["Flap", 0.5, 1]], "baixo": [["Flap", 0.75, 1]], "plana": [["Flap", 0, 0]],
        "olha1": [["Flap", 0, 0], ["Glide", 2.6, 1]], "olha2": [["Flap", 0, 0], ["Glide", 7.9, -1]]}),
    "Golfinho": ("Golfinho", {
        "sai": [["Leap", 0.03, 1]], "dobra": [["Leap", 0.3, 1]], "alto": [["Leap", 0.45, 1]], "tchau": [["Leap", 0.55, 1]], "desce": [["Leap", 0.75, 1]], "fura": [["Leap", 0.97, 1]],
        "vira1": [["Flip", 0.35, 1]], "vira2": [["Flip", 0.5, 1]], "vira3": [["Flip", 0.65, 1]]}),
    "Peixe": ("Peixe", {
        "sai": [["Leap", 0.04, 1]], "dobra1": [["Leap", 0.31, 1]], "dobra2": [["Leap", 0.38, 1]], "dobra3": [["Leap", 0.44, 1]], "dobra4": [["Leap", 0.56, 1]], "dobra5": [["Leap", 0.69, 1]],
        "fura": [["Leap", 0.97, 1]]}),
}
SEA = {"Gaivota", "Golfinho", "Peixe"}  # estes não pisam no chão
AIR = {"Fly", "Glide"}  # nestes estados ele está no ar: a asa pode descer mais que o pé
# a peça e as cores em que o gorro assenta (o do caranguejo vai num olho só)
HEADS = {"Pombo": ("Cabeca", ["44528A"]), "Caranguejo": ("Corpo", ["EE4B2E"]), "Cachorro": ("Cabeca", ["FFF1DA", "55352B"]), "Gato": ("Cabeca", ["353349"])}
FLOCKS = {"Pombo", "Caranguejo"}  # os que vêm em bando não pesam mais que os de hoje
RAYS = 12000  # com 4.000 raios o acaso sozinho já mexia uns 5 no total, perto demais do limite de 32
# o quanto a ponta aberta de uma peça pode aparecer fora das outras (stud): a de pata, asa, cauda; e a beirada solta de propósito da cabeça e do corpo
# (a pálpebra, a sobrancelha), que no golfinho, de 9,6 studs, é maior
OPEN, RIM = 0.04, {"Golfinho": 0.08}


def bichos():
    pytest.importorskip("bpy")
    return importlib.import_module("Bichos")


def feito(name):
    return build(name, MODELS)


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    """O Config.CritterLook e as poses de KINDS, tirados do jogo pelo Lune: (looks, {(bicho, pose): {rótulo: os 12 números}})."""
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    tmp = tmp_path_factory.mktemp("bichos")
    keys = [(kind, name) for kind, (_, poses) in KINDS.items() for name in poses]
    (tmp / "in.json").write_text(json.dumps([{"kind": kind, "acts": KINDS[kind][1][name]} for kind, name in keys]))
    subprocess.run([lune, "run", "avenida/tools/preview/bichos.luau", str(tmp / "in.json"), str(tmp / "out.json")], check=True, cwd=ROOT)
    out = json.loads((tmp / "out.json").read_text())
    return out["looks"], dict(zip(keys, out["frames"]))


def matrix(v):
    from mathutils import Matrix

    return Matrix(((v[3], v[4], v[5], v[0]), (v[6], v[7], v[8], v[1]), (v[9], v[10], v[11], v[2]), (0, 0, 0, 1)))


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("Bichos", MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_solid(name):
    check_solid(name, feito(name))


def test_kinds_and_models_match(game):
    """Cada bicho do Config.CritterLook tem o modelo novo aqui e o de hoje no jogo; o de bando não pesa mais que o de hoje (os outros: o teto de MODELS)."""
    looks, _ = game
    assert {k for k, v in looks.items() if isinstance(v, dict)} == set(KINDS)
    assert {looks[k]["Model"] for k in KINDS} == set(MODELS)
    for kind, (old, _) in KINDS.items():
        assert looks[kind].get("Old") == old
        if kind in FLOCKS:
            assert rows()[looks[kind]["Model"]]["triangles"] <= rows()[old]["triangles"], kind


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_joints_are_the_ones_drawn(kind, game):
    """O ponto e o pai de cada junta são os mesmos no desenho, no models.json e no Config.CritterLook; toda junta tem peça."""
    look = game[0][kind]
    B = bichos()
    if not B.JUNTAS.get(look["Model"]):
        B.build()
    drawn = B.JUNTAS[look["Model"]]
    assert [j["Label"] for j in look["Joints"]] == list(drawn)
    saved = rows()[look["Model"]]["spin_axes"]
    for j in look["Joints"]:
        point, boss = drawn[j["Label"]]
        assert near(j["At"], point, 1e-4) and j.get("Parent") == boss, (j, point, boss)
        assert near(saved[j["Label"]]["point"], point, 1e-3), j
    assert set(drawn) <= labels(look["Model"]), set(drawn) - labels(look["Model"])


@pytest.mark.parametrize("kind", sorted(set(KINDS) - SEA))
def test_feet_on_the_ground(kind, game):
    """Desenhado, ele pisa no zero; em pose nenhuma uma peça afunda no chão."""
    look = game[0][kind]
    m = feito(look["Model"])
    lo, _ = box(points(m))
    assert -0.02 <= lo[1] <= 0.02, lo
    pts = {label: points(m, label) for label in labels(look["Model"])}
    for name, acts in KINDS[kind][1].items():
        if acts[-1][0] in AIR:
            continue
        frame = game[1][kind, name]
        low = min((matrix(frame[label]) @ p if label in frame else p).y for label, ps in pts.items() for p in ps)
        assert low > -0.045, (kind, name, low)


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_no_hole_in_the_real_poses(kind, game):
    """No modelo que vai para o Roblox (já sem as faces escondidas), quase nenhum raio dá no verso de uma face nas maiores poses do jogo."""
    bichos()  # o mathutils vem com o bpy
    import hidden
    from mathutils import Matrix, Vector

    look = game[0][kind]
    m = feito(look["Model"])
    objects = m.realize()
    m.lighten(objects)
    turn = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # do quadro do Blender para o do Roblox
    faces = [(o.name.split("_")[0], [turn @ o.data.vertices[i].co for i in p.vertices]) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    for name in KINDS[kind][1]:
        frame = {label: matrix(v) for label, v in game[1][kind, name].items()}
        triangles = [tuple(frame.get(label, Matrix()) @ p for p in f) for label, f in faces]
        soup = hidden.Soup(triangles)
        lo, hi = (Vector(v) for v in box(soup.points))
        rng, back, total = random.Random(11), [], 0
        for _ in range(RAYS):
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
            a, b, c = triangles[rng.randrange(len(triangles))]
            u, v = sorted((rng.random(), rng.random()))
            ray = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
            where, _, index, _ = soup.tree.ray_cast(eye, ray)
            if where is None:
                continue
            total += 1
            if ray.dot(soup.normals[index]) > 0.02:
                back.append((faces[index][0], round(where.x, 2), round(where.y, 2), round(where.z, 2)))
        assert total > 0.825 * RAYS and len(back) <= 0.008 * total, f"{kind} {name}: {len(back)} de {total} raios no verso: {back[:12]}"


def pieces(m):
    """[ (rótulo, os triângulos, os pontos das beiradas abertas) ] de cada pedaço ligado da malha."""
    import numpy as np

    by, out = {}, []
    for g in m.groups.values():
        if g["label"] != "Pivot":
            by.setdefault(g["label"], []).extend([tuple(round(c, 5) for c in v.co) for v in f.verts] for f in g["bm"].faces)
    for label, faces in by.items():
        boss = {}

        def find(v):
            while boss.setdefault(v, v) != v:
                v = boss[v]
            return v
        for f in faces:
            for v in f[1:]:
                boss[find(v)] = find(f[0])
        lots = {}
        for f in faces:
            lots.setdefault(find(f[0]), []).append(f)
        for lot in lots.values():
            edges = {}
            for f in lot:
                for i in range(len(f)):
                    e = frozenset((f[i], f[(i + 1) % len(f)]))
                    edges[e] = edges.get(e, 0) + 1
            rim = sorted({v for e, n in edges.items() if n == 1 for v in e})
            out.append((label, np.array([(f[0], f[i], f[i + 1]) for f in lot for i in range(1, len(f) - 1)], float), np.array(rim, float).reshape(-1, 3)))
    return out


def outside(pts, tri):
    """Os pontos que estão fora das peças `tri` (o número de voltas da malha em torno do ponto, que não liga para uma casca aberta) e a distância até elas."""
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    a, b, c = (tri[None, :, i] - pts[:, None] for i in range(3))
    la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))

    def dot(u, v):
        return np.einsum("ijk,ijk->ij", u, v)
    turns = np.arctan2(dot(a, np.cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb).sum(1) / (2 * np.pi)
    tree = BVHTree.FromPolygons([Vector(v) for t in tri for v in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))])
    return [(tree.find_nearest(Vector(p))[3], p) for p in pts[np.abs(turns) < 0.5]]


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_open_ends_stay_buried(kind, game):
    """A raiz de uma pata, de uma asa ou de uma cauda é aberta, porque fica enterrada no corpo: em pose nenhuma ela sai dele (vista de trás, a pata parecia
    solta e por dentro dela se via o vazio)."""
    bichos()  # o mathutils vem com o bpy
    import numpy as np

    lots = pieces(feito(game[0][kind]["Model"]))
    assert sum(len(rim) > 0 for _, _, rim in lots) > 2, kind
    for name in KINDS[kind][1]:
        frame = {label: np.array(matrix(v)) for label, v in game[1][kind, name].items()}

        def put(label, pts):
            return pts.reshape(-1, 3) @ frame[label][:3, :3].T + frame[label][:3, 3] if label in frame else pts.reshape(-1, 3)
        posed = [(label, put(label, tri).reshape(-1, 3, 3), put(label, rim)) for label, tri, rim in lots]
        for i, (label, _, rim) in enumerate(posed):
            if len(rim):
                limit = RIM.get(kind, 0.055) if label in ("Corpo", "Cabeca") else OPEN
                out = [(round(d, 3), tuple(p.round(2))) for d, p in outside(rim, np.concatenate([t for j, (_, t, _) in enumerate(posed) if j != i])) if d > limit]
                assert not out, f"{kind} {name}: {label} fora do corpo em {len(out)} pontos, {max(out)}"


@pytest.mark.parametrize("kind", sorted(HEADS))
def test_christmas_hat_sits_on_the_new_head(kind, game):
    """A barra do gorro encosta na cabeça a volta toda (como em test_natal_tela, mas na malha): nem enterrada, nem boiando, e com os olhos de fora."""
    bichos()  # o mathutils vem com o bpy
    from mathutils import Vector

    from Caes import casco
    from LojinhasKit import C

    look = game[0][kind]
    hat = look["Hat"]
    m = feito(look["Model"])
    label, colors = HEADS[kind]
    assert hat.get("On", "Cabeca") == label and any(j["Label"] == label for j in look["Joints"])
    tree = casco(m, label, cores=[C(c) for c in colors])
    at, a = Vector(hat["At"]), math.radians(hat["Tilt"])
    r, tube = BAR * hat["Scale"], TUBE * hat["Scale"]
    for k in range(24):
        w = 2 * math.pi * k / 24
        d = Vector((math.cos(w), -math.sin(w) * math.sin(a), math.sin(w) * math.cos(a)))
        hit = tree.ray_cast(at + d * (r + 0.08), -d)[0]
        assert hit is not None, (kind, k)
        assert -0.75 * tube <= r - (hit - at).length <= 1.1 * tube, (kind, k, r - (hit - at).length, tube)


def test_the_school_paints_real_parts(game):
    """O que a tela pinta em cada peixe do cardume existe no modelo: as escamas (a frente e a metade de trás) e as nadadeiras; o resto (faixas, olhos, boca) fica."""
    tones = game[0]["Peixe"]["Paint"]
    got = {tone: {p.split("_")[0] for p in parts("BicPeixe") if p.endswith("_" + tone)} for tone in tones}
    fins = max(tones, key=tones.get)
    assert got.pop(fins) == {"Crista", "Cauda", "Rabo", "NadadeiraE", "NadadeiraD"} and tones[fins] > 0
    assert list(got.values()) == [{"Corpo", "Cauda"}] and min(tones.values()) == 0
    assert not {k for k, look in game[0].items() if isinstance(look, dict) and "Paint" in look} - {"Peixe"}


def test_the_old_models_were_not_touched():
    """O que está no jogo no ar continua igual: os scripts dos bichos de hoje e as linhas deles no models.json não mudaram de rótulo nem de peso."""
    today = {"Pombo": 1267, "Caranguejo": 1393, "Cachorro": 1357, "Gato": 1324, "Peixe": 573, "Golfinho": 1091}
    for name, triangles in today.items():
        assert rows()[name]["triangles"] == triangles, name


# ------------------------------------------------------------------------------------------------------------------------------ a tela


def test_screen_uses_the_joints_only_when_near():
    """A tela pega o modelo de juntas quando ele existe e o de sempre quando não; as contas das juntas têm um portão só, com a distância, os gráficos
    baixos e o menos movimento; nenhum laço novo por quadro."""
    code = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", read(CLIENT, "Critters.luau"), flags=re.S)
    source = re.search(r"local function sourceOf\(.*?\nend", code, re.S).group(0)
    assert "template(look.Model)" in source and "return template(kind), nil" in source
    gate = re.search(r"local function lively\(.*?\nend", code, re.S).group(0)
    assert re.search(r"if low or calm or view == nil then\n\t+return false", gate) and "LOOK.Near" in gate and "LookVector" in gate
    assert code.count("RunService.Heartbeat:Connect(") == 1 and code.count(":BulkMoveTo(") == 1 and "RenderStepped" not in code
    assert "GetAttribute(\"LessMotion\") == true" in code


def test_sea_screen_uses_the_joints_only_when_near():
    """A tela do mar (WorldLife): a gaivota de juntas quando o modelo chega e a de peças simples enquanto não; as contas das juntas têm um portão só, com a
    distância, os gráficos baixos, o menos movimento e a frente da câmera; nenhum laço novo por quadro."""
    code = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", read(CLIENT, "WorldLife.luau"), flags=re.S)
    gate = re.search(r"local function lively\(.*?\nend", code, re.S).group(0)
    assert re.search(r"if low or calm or view == nil then\n\t+return 0\n", gate) and "look.Near or LOOK.Near" in gate and "LookVector" in gate
    gulls = re.search(r"\n\tGulls = \{.*?\n\t\},", code, re.S).group(0)
    assert "if e.source then gullPuppet(e.source, n) else makeGull()" in gulls and "R.GullWing(t, plan)" in gulls and "t + W.Retry" in gulls
    fly = re.search(r"local function flyGull\(.*?\nend", code, re.S).group(0)
    assert re.search(r"local much = lively\(.*?if b\.rig and much > 0 then.*?CM\.Pose", fly, re.S)
    leap = re.search(r"local function stepLeap\(.*?\nend", code, re.S).group(0)
    assert re.search(r"local much = if body\.rig then lively\(.*? else 0\n\t+if much > 0 then\n\t+CM\.Pose\(", leap)
    start = re.search(r"local function startLeap\(.*?\nend", code, re.S).group(0)
    assert "local template = jointed or modelNamed(model)" in start and "puppet(model, jointed, 1) else plain(template)" in start
    assert code.count("CM.Pose(") == fly.count("CM.Pose(") + leap.count("CM.Pose(") + 1  # a outra é a da gaivota parada, uma vez, ao montar
    assert code.count("RunService.Heartbeat:Connect(") == 1 and code.count(":BulkMoveTo(") == 1 and "RenderStepped" not in code


def test_roof_pig_blinks_only_when_seen():
    """O porco do telhado do Banco (CofraoWorld): pisca pintando o branco dos olhos da cor da máscara dele e abana as orelhas, com as juntas que o modelo do
    jogo já tem; só de perto e sem gráficos baixos nem menos movimento, e a cor só é trocada quando ele abre ou fecha o olho."""
    code = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", read(CLIENT, "CofraoWorld.luau"), flags=re.S)
    pig = rows()["CofraoPorco"]
    assert {"Olhos_FFFFFF", "Olhos_1A2852", "Mascara_1A2852", "Orelhas_FF96AA", "Orelhas_EE6A8A"} <= set(pig["parts"]) and near(pig["spin_axes"]["Orelhas"]["axis"], (1, 0, 0), 1e-6)
    config = read(CLIENT, "..", "..", "ReplicatedStorage", "Shared", "Config.luau")
    look = re.search(r"^Config\.CofraoPig = \{(.*?)^\}", config, re.S | re.M).group(1)
    assert re.search(r"Shut = \{ 26, 40, 82 \}", look)  # 1A2852, a cor da máscara
    face = re.search(r"local function drawFace\(.*?\nend", code, re.S).group(0)
    assert re.search(r"local on = near and not low\(\) and not UI\.lessMotion\(\)", face)
    assert "CritterMoves.Blink(" in face and "CritterMoves.EarFlap(" in face and re.search(r"if shut ~= b\.Asleep then", face)
    assert face.count(".Color = ") == 1 and code.count("RunService.Heartbeat:Connect(") == 1
