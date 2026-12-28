"""As peças da disputa (art/blender/Disputa.py): os rótulos que a tela mexe, a origem de cada uma, os tetos de triângulos, nenhuma face do avesso de lado
nenhum (o Roblox não desenha o avesso: ali apareceria um buraco), as mesmas medidas da versão em peças redondas (Shared/DisputeLook) e o lugar no models.json."""
import importlib
import importlib.util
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

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)

SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
ROOT = os.path.dirname(os.path.dirname(HERE))
LUNE = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
# nome: (teto de triângulos, os rótulos). O que não se mexe sozinho e é da mesma cor sai numa peça só: a Bola vai com o Ouro, a Mascara com a Onda
CROWN = {"Ouro", "Bola", "Onda", "Pedra", "Forro", "Mascara", "Olho"}
CAT = {"Corpo", "Cabeca", "Queixo", "Pisca", "Astuto", "PataFE", "PataFD", "PataTE", "PataTD", "Rabo", "Chave"}
MODELS = {"CoroaAvenida": (3000, CROWN), "CoroaCabeca": (1000, CROWN), "GatoMaquina": (3000, CAT), "CaixaGato": (1200, {"Caixa", "Fundo", "Porta"}),
          "PataGato": (640, {"Pata"}), "NotaFio": (420, {"Nota"}),
          "TenisAsa": (2400, {"Tenis", "AsaE", "AsaD"}), "PegadaOuro": (200, {"Pegada"})}
JOINED = {"Bola", "Mascara"}
PARTS = {"GatoMaquina": 36}  # as peças de cada um: o resto fica em até 14
# de onde se vê cada um (a direção do meio dele até o olho): os da parede, só de fora dela; a nota, de lado e de cima (as pontas dela estão dentro do fio); a pegada, só de cima
SEEN = {"CaixaGato": lambda way: way.z < -0.1, "PataGato": lambda way: way.z < -0.1, "NotaFio": lambda way: abs(way.z) < 0.6 and way.y > -0.2,
        "PegadaOuro": lambda way: way.y > 0.3}
_cache = {}


def _built():
    pytest.importorskip("bpy")
    if not _cache:
        _cache.update({m.name: m for m in importlib.import_module("Disputa").build()})
    return _cache


def _points(m, *labels):
    return [v.co.copy() for g in m.groups.values() if g["label"] != "Pivot" and (not labels or g["label"] in labels) for v in g["bm"].verts]


def _box(points):
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


def _triangles(m):
    """[(rótulo_cor, normal, (a, b, c))]"""
    out = []
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        g["bm"].normal_update()
        for face in g["bm"].faces:
            p = [v.co.copy() for v in face.verts]
            for i in range(1, len(p) - 1):
                out.append((g["label"], face.normal.copy(), (p[0], p[i], p[i + 1])))
    return out


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    limit, labels = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py Disputa)"
    assert row["script"] == "Disputa.py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    parts = [p for p in row["parts"] if p != "Pivot"]
    assert {p.split("_")[0] for p in parts} == labels - JOINED and len(parts) <= PARTS.get(name, 14), parts


def test_script_builds_what_models_json_says():
    built = _built()
    import build_all

    assert "Disputa" in build_all.SCRIPTS and set(built) == set(MODELS)
    for name, m in built.items():
        now, row = m.stats(), rows()[name]
        assert now["triangles"] == row["drawn"], name
        for key in ("parts", "part_centers", "min", "max"):
            assert now.get(key) == row.get(key), (name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000


def test_no_id_was_invented():
    """Até a coordenação enviar, o número é 0 e a tela monta a versão em peças. O lugar dele é a tabela Config.Models, a única que o envio lê."""
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        table = f.read().split("\nConfig.Models = {\n")[1].split("\n}\n")[0]
    for name in MODELS:
        assert re.search(rf"^\t{name} = \d+,", table, re.M), name


@pytest.mark.parametrize("name", sorted(MODELS))
def test_no_face_is_inside_out(name):
    """De todo lado (do chão também: a coroa fica no alto), nenhum raio dá no verso de uma face."""
    faces = _triangles(_built()[name])
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    spots = [p for _, _, t in faces for p in t]
    tree = BVHTree.FromPolygons(spots, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(faces))])
    lo, hi = (Vector(v) for v in _box(spots))
    rng, bad, total = random.Random(7), [], 0
    for _ in range(9000 if name not in SEEN else 24000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        if name in SEEN and not SEEN[name](way):
            continue
        eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.8, 1.6)
        a, b, c = faces[rng.randrange(len(faces))][2]
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = tree.ray_cast(eye, look)
        if where is None or faces[index][1].length < 0.5:
            continue
        total += 1
        if look.dot(faces[index][1]) > 0.05:
            bad.append((faces[index][0], [round(v, 2) for v in where]))
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


@pytest.mark.parametrize("name, tall, wide", [("CoroaAvenida", 8.8, 11.6), ("CoroaCabeca", 1.4, 2.0)])
def test_crown_stands_on_its_foot(name, tall, wide):
    """O pé no chão e no meio (ela gira em volta dele), e duas máscaras na grande: uma para cada lado."""
    m = _built()[name]
    lo, hi = _box(_points(m))
    assert -0.06 <= lo[1] <= 0.02 and tall - 0.3 <= hi[1] <= tall + 0.1, (lo, hi)
    assert max(math.hypot(p.x, p.z) for p in _points(m)) <= wide / 2 + 0.7, "nada longe do meio"
    eyes = _points(m, "Olho")
    assert min(p.z for p in eyes) < 0 and (max(p.z for p in eyes) > 0) == (name == "CoroaAvenida")
    assert abs(sum(p.x for p in eyes)) < 1e-3 * len(eyes), "a cara no meio"


# as juntas do gatinho, as do Config.TapLook.Cat: cada uma tem de cair dentro da peça que gira nela e encostada na peça que a segura
def _tap_look():
    text = _config()
    return text[text.index("\nConfig.TapLook = {"):]


def test_the_cat_stands_and_its_joints_hold():
    m = _built()["GatoMaquina"]
    lo, hi = _box(_points(m))
    assert -0.06 <= lo[1] <= 0.02 and 2.2 <= hi[1] <= 2.6, (lo, hi)
    assert max(p.z for p in _points(m, "Pisca")) < 0 and min(p.z for p in _points(m, "Rabo")) > 0, "a frente é -Z e o rabo fica atrás"
    joints = re.findall(r'\{ Label = "(\w+)", Parent = "(\w+)", At = \{ ([^}]*) \} \}', _tap_look())
    assert {j[0] for j in joints} == CAT - {"Corpo"}, "toda peça que se mexe tem a junta dela"
    for label, parent, at in joints:
        x, y, z = (float(v) for v in at.split(","))
        for who, slack in ((label, 0.12), (parent, 0.2)):
            a, b = _box(_points(m, who))
            assert all(a[k] - slack <= v <= b[k] + slack for k, v in enumerate((x, y, z))), (label, who, (x, y, z), a, b)


def test_the_box_fits_the_server_part_and_the_cat_head():
    """A caixinha do modelo é a do servidor (Config.Tap.BoxSize, o botão ARRANCAR), as costas na parede, e a cabeça do gatinho passa no buraco da porta."""
    text = _config()
    wide, tall, deep = (float(v) for v in re.search(r"BoxSize = \{ ([^}]*) \}", text[text.index("\nConfig.Tap = {"):]).group(1).split(","))
    m = _built()["CaixaGato"]
    lo, hi = _box(_points(m, "Porta", "Fundo"))
    assert abs(hi[0] - lo[0] - wide) < 0.2 and abs(hi[1] - lo[1] - tall) < 0.2 and -deep - 0.15 <= lo[2] and hi[2] <= 0.1, (lo, hi)
    look = _tap_look()
    scale, up = (float(re.search(rf"\b{k} = ([\d.]+)", look).group(1)) for k in ("HeadScale", "HoleUp"))
    ring = min(math.hypot(p.x, p.y - up) for p in _points(m, "Porta") if p.z < -0.7)
    skull = [p for p in _points(_built()["GatoMaquina"], "Cabeca") if abs(p.x) < 0.7 and p.y < 2.0]  # sem os bigodes, que dobram
    assert ring >= 0.78 and max(abs(p.x) for p in skull) * scale <= ring + 0.02, (ring, scale)


def _shoe_look():
    text = _config()
    return text[text.index("\nConfig.ShoeLook = {"):]


def test_wings_turn_on_their_joints():
    """A junta de cada asa no Config (ShoeLook.Wing) é a do modelo, e cai dentro dela e encostada no tênis."""
    m = _built()["TenisAsa"]
    shoe = _points(m, "Tenis")
    for label, at in re.findall(r"(Asa[ED]) = \{ ([-\d., ]+) \}", _shoe_look()):
        joint = [float(v) for v in at.split(",")]
        lo, hi = _box(_points(m, label))
        assert all(lo[k] - 0.05 <= joint[k] <= hi[k] + 0.05 for k in range(3)), (label, joint, lo, hi)
        assert min(sum((p[k] - joint[k]) ** 2 for k in range(3)) for p in shoe) < 0.45 ** 2, label
        assert list(rows()["TenisAsa"]["spin_axes"][label]["point"]) == pytest.approx(joint, abs=0.02)


def _treadmills():
    """{ esteira: onde a sola do tênis paira } do Config.ShoeLook.Perch."""
    look = _shoe_look()
    look = look[look.index("Perch = {"):look.index("Plain = {")]
    out = {}
    for kind, body in re.findall(r"(Esteira\w*) = \{(.*?)\n\t\t\}", look, re.S):
        for i, (x, y) in enumerate(re.findall(r"\{ (-?[\d.]+), ([\d.]+) \}", body)):
            out[f"{kind}{i + 1}"] = float(x), float(y)
    return out


def test_shoe_hovers_just_above_every_treadmill():
    """Em cima de cada uma das 45 esteiras ele não encosta em nada (nem na orelha, nem no chifre, nem virando) e não fica perdido no ar."""
    bpy = pytest.importorskip("bpy")
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    shoe = _built()["TenisAsa"]
    size = float(re.search(r"\bSize = ([\d.]+), Bob", _shoe_look()).group(1))
    low = {}  # o ponto mais baixo do tênis em cada quadradinho visto de cima, com ele virado como fica parado (e o tanto que balança)
    for turn in (-21, -14, -7):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for p in [p * size for p in _points(shoe, "Tenis", "AsaE", "AsaD")]:
            key = round((p.x * c + p.z * s) / 0.12), round((-p.x * s + p.z * c) / 0.12)
            low[key] = min(low.get(key, 99), p.y)
    places = _treadmills()
    assert len(places) == 45
    for name, (x, y) in places.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", name + ".fbx"))
        points, faces = [], []
        for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
            base = len(points)
            points += [Vector((-w.x * 100, w.z * 100, w.y * 100)) for w in (ob.matrix_world @ v.co for v in ob.data.vertices)]
            faces += [[base + i for i in f.vertices] for f in ob.data.polygons]
        lo, hi = _box(points)
        row = rows()[name]
        assert lo == pytest.approx(row["min"], abs=0.05) and hi == pytest.approx(row["max"], abs=0.05), name  # a leitura está no quadro do jogo
        tree = BVHTree.FromPolygons(points, faces)
        gap = 99.0
        for (i, k), bottom in low.items():
            hit = tree.ray_cast(Vector((x + i * 0.12, 60, k * 0.12)), Vector((0, -1, 0)))[0]
            if hit is not None:
                gap = min(gap, y + bottom - hit.y)
        assert 0.14 <= gap <= 1.1, (name, round(gap, 2))


def test_fallback_has_the_same_measures(tmp_path):
    """As peças redondas do DisputeLook (é o que aparece até os modelos subirem) ocupam o mesmo lugar do modelo, com os mesmos rótulos."""
    script = tmp_path / "mede.luau"
    script.write_text('''
local fs, luau, serde = require("@lune/fs"), require("@lune/luau"), require("@lune/serde")
local loaded = {}
local function shared(name)
	if loaded[name] == nil then
		local env = { script = { Parent = setmetatable({}, { __index = function(_, key) return key end }) }, require = function(key) return shared(key) end }
		loaded[name] = luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"), { environment = env, injectGlobals = true })()
	end
	return loaded[name]
end
local out = {}
for _, name in shared("DisputeLook").Names() do
	out[name] = shared("DisputeLook").Get(name)
end
print(serde.encode("json", out))
''', encoding="utf-8")
    look = json.loads(subprocess.run([LUNE, "run", str(script)], cwd=ROOT, check=True, capture_output=True, text=True).stdout)
    assert set(look) == set(MODELS)
    for name, pieces in look.items():
        row = rows()[name]
        size = [row["max"][k] - row["min"][k] for k in range(3)]
        assert {p["Label"] for p in pieces} <= MODELS[name][1] and len(pieces) <= 64, (name, len(pieces))
        for k in range(3):
            lo, hi = min(p["At"][k] for p in pieces), max(p["At"][k] for p in pieces)  # o meio das peças: dentro da caixa do modelo, e quase até a beira dela
            assert lo >= row["min"][k] - 0.05 * size[k] and hi <= row["max"][k] + 0.05 * size[k], (name, k, lo, hi)
            assert hi - lo >= 0.6 * size[k], (name, k, lo, hi)


# ---------------------------------------------------------------------------------------------------------------------------------- os sons

SONS = os.path.join(HERE, "..", "art", "sons")
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _load_sons():
    """O disputa.py importa o make, o ui e o golpes da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    tools = ("make", "ui", "golpes")
    before, path = {n: sys.modules.get(n) for n in tools}, list(sys.path)
    try:
        for name in (*tools, "disputa"):
            spec = importlib.util.spec_from_file_location(name if name in tools else "sons_disputa", os.path.join(SONS, name + ".py"))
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


sons = _load_sons()


def _hear(name):
    return sons.make.decode(os.path.join(SONS, "disputa", name + ".ogg"))


def _config():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def test_every_sound_key_has_a_file():
    assert set(sons.SOUNDS) == set(sons.KEYS) == set(sons.LOUD)
    assert sorted(os.listdir(os.path.join(SONS, "disputa"))) == sorted(n + ".ogg" for n in sons.SOUNDS)
    block = _config()[_config().index("Config.Sounds = {"):]
    keys = dict(re.findall(r'\b(\w+) = "([^"]*)"', block[:block.index("\n}")]))
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        ids = f.read()
    for name, key in sons.KEYS.items():
        sent = re.search(rf'^\tsom_disputa_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys.get(key) == (sent.group(1) if sent else ""), key  # vazia até o som subir; depois, o ID do arquivo dela


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(sons.SOUNDS))
def test_sounds_short_and_not_loud(name):
    x = _hear(name)
    got = sons.make.measure(x)
    # uma batida só: quem manda é o pico, e ela fica abaixo dos outros
    low, high = {"coroa_pousa": (-22.5, -17)}.get(name, (-19, -17))
    assert x.shape[1] == 1 and low <= got["I"] <= high and got["TP"] <= -2.5, (name, got)
    assert 0.3 <= len(x) / sons.make.RATE <= 2.8, name


def test_the_flight_sound_keeps_the_time_of_the_crown():
    """O som do voo agacha, pula e chega nos mesmos segundos da coroa (Config.Crown e Config.CrownLook)."""
    text = _config()
    look = text[text.index("\nConfig.CrownLook = {"):]
    crouch, settle = (float(re.search(rf"\b{k} = ([\d.]+)", look).group(1)) for k in ("Crouch", "Settle"))
    fly = float(re.search(r"\bFly = ([\d.]+)", text[text.index("\nConfig.Crown = {"):]).group(1))
    assert sons.CROUCH == crouch and abs(sons.LANDS - (fly - settle)) < 1e-6
    assert os.path.exists(os.path.join(SONS, "disputa", "coroa_voa.ogg"))


def test_the_kitten_sounds_keep_the_time_of_the_scene():
    """As patinhas batem no passo da corrida, o assobio sai no mergulho, e a corda estica pelo tempo de segurar o botão (Config.TapLook, Config.Tap)."""
    text = _config()
    look = text[text.index("\nConfig.TapLook = {"):]
    run, stride = (float(re.search(rf"\b{k} = ([\d.]+)", look[look.index("Escape = {"):]).group(1)) for k in ("Run", "Stride"))
    hold = float(re.search(r"\bCutHold = ([\d.]+)", text[text.index("\nConfig.Tap = {"):]).group(1))
    assert abs(sons.GALOPE - stride / run) < 1e-6 and sons.SEGURA == hold
    acts = open(os.path.join(SHARED, "TapActs.luau"), encoding="utf-8").read()
    assert "EscapeBeats" in acts and 1.3 <= sons.CORRE <= 1.5  # o tap_cena_spec mede a corrida de verdade


def test_the_shoe_sounds_keep_the_time_of_the_flight():
    """As asinhas batem no compasso do voo, o vento começa quando ele sai e acaba quando encosta (ShoeActs e Config.ShoeLook.Fly)."""
    fly = float(re.search(r"\bFly = ([\d.]+)", _shoe_look()).group(1))
    with open(os.path.join(SHARED, "ShoeActs.luau"), encoding="utf-8") as f:
        acts = f.read()
    leaves, stops = (float(v) for v in re.search(r"local LEAVES, STOPS = ([\d.]+), ([\d.]+)", acts).groups())
    beat = float(re.search(r"local BEAT, OPEN = ([\d.]+)", acts).group(1))
    assert sons.DECOLA == leaves and abs(sons.ENCOSTA - (fly - stops)) < 1e-6 and sons.BATIDAS == beat
