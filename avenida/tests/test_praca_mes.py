"""A Praça do mês (Config.PlazaMonth; art/blender/PracaMes.py): os modelos de cada tema (medidas, tetos de triângulos, a face que ninguém
vê), o que o Config diz deles (as peças que se mexem, a colisão do palco, os enfeites) e o peso no celular, tudo contra o mapa gerado e o
models.json. O calendário, o presente e o ritmo da banda são do praca_mes_spec.luau; o servidor de verdade, do
tools/smoke/praca_mes_check.py."""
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

import test_builder as tb  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_builder import _attrs, _kids, _name, _parts, _pos, _size, _walk, _workspace  # noqa: E402

sys.path.insert(0, BLENDER)

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
# nome: (teto de triângulos no jogo, máximo de peças sem a Pivot)
MODELS = {"TrioEletrico": (12000, 65), "GiganteLadrao": (1500, 11), "GigantePolicial": (1500, 10), "Serpentina": (500, 5),
          "MascaraPenas": (600, 8)}
PLAZA_CAP = 18000  # um tema inteiro na praça: menos que o Natal (30.000), que é o mais pesado que o celular já aguentou ali
BASE = 11  # o raio da base do chafariz: o palco não passa dela
ROAD_HALF = 24  # a avenida, do meio até a guia
_built = {}


def _lune():
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    return lune


@pytest.fixture(scope="module")
def month(tmp_path_factory):
    """O Config.PlazaMonth de verdade, lido pelo Luau."""
    tmp = tmp_path_factory.mktemp("praca")
    script, out = tmp / "ler.luau", tmp / "praca.json"
    script.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\nlocal process = require("@lune/process")\n'
                      'local C = luau.load(fs.readFile(process.args[1]), { debugName = "Config" })().PlazaMonth\n'
                      'fs.writeFile(process.args[2], require("@lune/serde").encode("json", { Themes = C.Themes, GiverAt = C.GiverAt, PromptUp = C.PromptUp, Test = C.Test }))\n',
                      encoding="utf-8")
    config = os.path.join(ROOT, "avenida", "src", "ReplicatedStorage", "Shared", "Config.luau")
    subprocess.run([_lune(), "run", str(script), config, str(out)], check=True, capture_output=True)
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("mapa"))


@pytest.fixture(scope="module")
def anchors(ws):
    """[(modelo, x, y, z, escala)] de toda âncora do mapa."""
    out = []
    for m in _walk(ws):
        if m.get("class") == "Model" and _attrs(m).get("Model3D"):
            out += [(_attrs(m)["Model3D"], *_pos(p), _attrs(m).get("Model3DScale", 1)) for p in _parts(m) if _name(p) == "Anchor"]
    return out


def _build(name):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    if not _built.get(name):
        for m in importlib.import_module("PracaMes").build():
            _built.setdefault(m.name, []).append(m)
    return _built[name].pop()


def _pieces(name):
    return [p for p in rows()[name]["parts"] if p != "Pivot"]


def _points(m, label, color=None):
    """Os vértices desenhados (studs) de uma peça que se mexe (e só os de uma cor dela)."""
    return [v.co for key, g in m.groups.items() if g["label"] == label and color in (None, key[0]) for v in g["bm"].verts]


# ---------------------------------------------------------------------------- os modelos

@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    limit, parts = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py PracaMes)"
    assert row["script"] == "PracaMes.py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["triangles"] <= limit and row["triangles"] <= row["drawn"] <= row["limit"], (row["triangles"], row["drawn"], row["limit"])
    assert len(_pieces(name)) <= parts, (len(_pieces(name)), sorted(_pieces(name)))
    assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000


def test_script_builds_what_models_json_says():
    pytest.importorskip("bpy")
    import build_all

    assert "PracaMes" in build_all.SCRIPTS
    built = importlib.import_module("PracaMes").build()
    assert {m.name for m in built} == set(MODELS)
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (m.name, key)


def test_the_truck_fits_where_the_tree_was():
    """Em cima da base do chafariz (22 de largura; só as lâmpadas da borda saem um dedo dela): quem anda na praça nunca bate num canto."""
    m, row = _build("TrioEletrico"), rows()["TrioEletrico"]
    far = {g["label"]: max(math.hypot(v.co.x, v.co.z) for v in g["bm"].verts) for g in m.groups.values() if g["label"] != "Pivot"}
    assert all(d <= BASE + (0.35 if label in ("LuzA", "LuzB") else 0.05) for label, d in far.items()), far
    assert -0.06 <= row["min"][1] <= 0 and 17 <= row["max"][1] <= 22
    labels = set().union(*(g["labels"] for g in m.groups.values()))
    assert {"Capivara", "CapivaraBraco", "CapivaraCabeca", "Pombo", "Gato", "GatoBraco", "Globo", "CaixaF", "CaixaT", "LuzA", "LuzB"} <= labels, labels
    for light in ("LuzA", "LuzB"):  # a tela acende uma de cada vez
        assert [p for p in _pieces("TrioEletrico") if p.startswith(light + "_")] and all(
            p.endswith("_Neon") for p in _pieces("TrioEletrico") if p.startswith(light + "_"))


def test_the_dolls_are_giants_and_face_the_front():
    """Um boneco de Olinda tem quase três pessoas de altura (a nossa tem 5 studs), de rosto para a frente (-Z) e de pés no chão."""
    for name in ("GiganteLadrao", "GigantePolicial"):
        row = rows()[name]
        assert 12.5 <= row["max"][1] <= 14.5 and -0.06 <= row["min"][1] <= 0, (name, row["min"], row["max"])
        nose = next(c for p, c in row["part_centers"].items() if p.startswith("Nariz_"))
        assert nose[2] < -1.5 and nose[1] > 9, (name, nose)


def test_the_mask_is_worn_on_the_face():
    """A máscara: presa na cabeça do boneco da pessoa, na frente do rosto, e as penas para cima sem descer nos ombros."""
    row = rows()["MascaraPenas"]
    assert row["attach"] == {"part": "Head", "point": [0, 0, 0], "size": [1.2, 1.2, 1.2]}
    mask = row["part_centers"][next(p for p in _pieces("MascaraPenas") if p.startswith("Mascara_"))]
    eyes = row["part_centers"][next(p for p in _pieces("MascaraPenas") if p.startswith("Olho_"))]
    assert abs(mask[0]) < 0.05 and abs(mask[1]) < 0.35 and abs(eyes[0]) < 0.05 and eyes[2] < -0.5, (mask, eyes)
    assert row["min"][1] > -0.6 and 1.2 < row["max"][1] < 2.2, (row["min"], row["max"])
    assert len({p.split("_")[1] for p in _pieces("MascaraPenas") if p.startswith("Pena_")}) >= 5, "penas coloridas"


def _behind_the_head(eye, look, where):
    """O raio bateu na cabeça de quem usa a máscara (um cilindro de 1,2 de largura e de altura, em pé) antes de chegar em `where`?"""
    a, b = look.x ** 2 + look.y ** 2, eye.x * look.x + eye.y * look.y
    d = b * b - a * (eye.x ** 2 + eye.y ** 2 - 0.62 ** 2)
    if a < 1e-9 or d <= 0:
        return False
    enter, leave = sorted((-b - math.sqrt(d), -b + math.sqrt(d))[k] / a for k in (0, 1))
    low, high = sorted((side - eye.z) / look.z for side in (-0.6, 0.6)) if abs(look.z) > 1e-9 else (-1e9, 1e9)
    return max(enter, low) < min(leave, high) and max(enter, low) < (where - eye).length


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    """O modelo exportado não tem face que ninguém vê e, de fora, quase nenhum raio dá no verso de uma face (o Roblox não desenha o
    verso: ali apareceria um buraco). A mesma conta do test_natal_modelos; a fita de papel tem as duas faces no mesmo lugar, e a máscara
    está na cabeça de alguém."""
    m = _build(name)
    import hidden
    from mathutils import Vector

    objects = m.realize()
    m.lighten(objects)
    count = sum(len(o.data.polygons) for o in objects)
    assert abs(count - rows()[name]["triangles"]) <= max(3, 0.005 * count), (count, rows()[name]["triangles"])
    triangles = [tuple(o.data.vertices[i].co.copy() for i in p.vertices) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    soup = hidden.Soup(triangles)
    lo = Vector([min(p[k] for p in soup.points) for k in range(3)])
    hi = Vector([max(p[k] for p in soup.points) for k in range(3)])
    rng, back, total = random.Random(7), [], 0
    for _ in range(9000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        if hidden.on_floor(name):
            way.z = abs(way.z)  # ninguém olha por baixo do que fica no chão
        eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
        a, b, c = triangles[rng.randrange(len(triangles))]
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = soup.tree.ray_cast(eye, look)
        if where is None:
            continue
        total += 1
        if name == "MascaraPenas" and _behind_the_head(eye, look, where):
            continue
        if look.dot(soup.normals[index]) > 0.02 and not any(look.dot(soup.normals[k]) < -0.02 for _, _, k, _ in soup.tree.find_nearest_range(where, 2e-3)):
            back.append(tuple(round(k, 2) for k in where))
    assert total > 8000 and len(back) <= 0.003 * total, f"{len(back)} de {total} raios no verso: {back[:12]}"


# ---------------------------------------------------------------------------- o que o Config diz deles

def test_never_published_with_the_test_on(month):
    assert month.get("Test") is None


def test_every_model_is_in_the_game_list(month):
    """O palco e os enfeites de cada tema estão no models.json e no Config.Models (sem a linha ali, o modelo enviado nunca entraria)."""
    text = tb._config()
    listed = set(re.findall(r"\b(\w+) = \d+", re.search(r"^Config\.Models = \{(.*?)^\}", text, re.S | re.M).group(1)))
    for theme in month["Themes"]:
        for name in {theme["Stage"], *(row[0] for row in theme["Scene"])}:
            assert name in rows() and name in listed, name
    assert "MascaraPenas" in listed


def test_nothing_of_it_is_in_the_everyday_map(anchors, month):
    """Fora da época a praça é a de sempre: o mapa gerado não tem nada dos temas (quem monta é o servidor, na data)."""
    names = {name for theme in month["Themes"] for name in (theme["Stage"], *(row[0] for row in theme["Scene"]))}
    assert not names & {name for name, *_ in anchors}
    assert [name for name, *_ in anchors].count("Chafariz") == 1


def test_moving_parts_are_the_models(month):
    """Cada peça que se mexe tem no Config o ponto e o eixo do models.json: fora deles, o braço da capivara giraria solto no ar. E toda
    peça que o modelo separou para se mexer está no Config."""
    for theme in month["Themes"]:
        axes = rows()[theme["Stage"]]["spin_axes"]
        assert set(theme["Movers"]) == set(axes)
        for label, move in theme["Movers"].items():
            point, axis = axes[label]["point"], axes[label]["axis"]
            assert move["Pivot"] == pytest.approx(point, abs=1e-3), label
            size = math.sqrt(sum(v * v for v in move["Axis"]))
            assert [v / size for v in move["Axis"]] == pytest.approx(axis, abs=1e-3), label


def test_the_mallet_comes_down_on_the_drum(month):
    """O giro da capivara leva a maceta do alto até a pele do surdo: nem parada no ar, nem furando o couro."""
    pytest.importorskip("bpy")
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    m = _build("TrioEletrico")
    movers = month["Themes"][0]["Movers"]
    move = movers["CapivaraBraco"]
    pivot = Vector(move["Pivot"])
    turn = Matrix.Rotation(math.radians(move["Turn"]), 3, Vector(move["Axis"]).normalized())
    ball = _points(m, "CapivaraBraco", "FFFFFF")
    assert len(ball) > 20
    up = sum(ball, Vector()) / len(ball)
    down = turn @ (up - pivot) + pivot
    still = [BVHTree.FromBMesh(g["bm"]) for g in m.groups.values() if g["label"] != "Pivot" and g["label"] not in movers]
    below = [h[0].y for h in (t.ray_cast(down + Vector((0, 0.3, 0)), Vector((0, -1, 0))) for t in still) if h[0] is not None]
    assert up.y - down.y > 1.2, (up, down)
    assert 0.2 <= down.y - max(below) <= 0.65, (down, max(below))  # a bola tem 0,44 de raio


def test_the_giver_stands_at_the_gift(month):
    """Quem dá o presente está no palco, no mesmo lugar do Ladrão Noel: a capivara de frente para o disco de nascer (+Z)."""
    x, y, z = month["GiverAt"]
    assert (x, y) == (0, 1.3) and 0 < month["PromptUp"] < 4.4
    m = _build("TrioEletrico")
    head, eyes = _points(m, "CapivaraCabeca"), _points(m, "CapivaraCabeca", "FFFFFF")
    middle = [(min(p[k] for p in head) + max(p[k] for p in head)) / 2 for k in range(3)]
    assert abs(middle[0] - x) < 0.3 and abs(middle[2] - z) < 0.8 and 3 < middle[1] < 7, middle
    assert sum(p.z for p in eyes) / len(eyes) > middle[2] + 0.3, "os olhos para o lado do disco de nascer"


def test_collision_is_the_drawing(month):
    """As caixas do palco ficam em cima da base e dentro do desenho: ninguém bate no ar. E o que uma pessoa alcança é sólido."""
    for theme in month["Themes"]:
        row = rows()[theme["Stage"]]
        for x, y, z, sx, sy, sz, *_ in theme["Hits"]:
            assert y - sy / 2 >= 0.9, "a base já tem a colisão do chafariz"
            assert y + sy / 2 <= row["max"][1]
            assert math.hypot(abs(x) + sx / 2, abs(z) + sz / 2) <= BASE + 0.3, (x, z, sx, sz)


# ---------------------------------------------------------------------------- os enfeites em volta

def _front(turn):
    """Para onde olha a frente (-Z) de um modelo girado de `turn` graus."""
    return -math.sin(math.radians(turn)), -math.cos(math.radians(turn))


def test_few_and_big(month):
    """O dono não quer a praça poluída: no máximo 8 peças em volta do palco, contando tudo."""
    for theme in month["Themes"]:
        assert len(theme["Scene"]) <= 8, theme["Id"]


def test_streamers_hug_the_garden_lamps(month, anchors):
    """Cada serpentina está enrolada num poste de jardim que já existe na praça: no pé dele e na mesma escala, um poste diferente cada."""
    lamps = [(x, y, z, s) for name, x, y, z, s in anchors if name == "PosteJardimVidro" and math.hypot(x, z) < 45]
    used = set()
    for name, x, y, z, _, s in (row[:6] for theme in month["Themes"] for row in theme["Scene"] if row[0] == "Serpentina"):
        d, lamp = min((math.dist((x, y, z), lamp[:3]), lamp) for lamp in lamps)
        assert d < 0.02, (x, z, d)
        scale = lamp[3] if isinstance(lamp[3], (int, float)) else max(lamp[3])
        assert abs(s - scale) < 0.01, (s, lamp[3])
        used.add(lamp[:3])
    assert len(used) == len(lamps) == 5, "os cinco postes da borda, todos enfeitados"


def test_the_giants_have_room(month, ws):
    """Os dois bonecos embaixo do arco da avenida, um de cada lado e olhando para quem chega (+X), na frente das costas dos painéis do
    ranking. Ninguém tropeça neles: um stud ou mais de tudo que é sólido, fora da pista (e do corredor na beira dela), dos caminhos das
    bases e longe do disco de nascer. E quem vem da avenida vê os dois: nada tampa a barriga nem a cabeça."""
    giants = [row for theme in month["Themes"] for row in theme["Scene"] if row[0].startswith("Gigante")]
    assert len(giants) == 2 and giants[0][3] == -giants[1][3]
    pads = [(_name(p), _pos(p)) for p in _walk(ws) if _name(p) == "SpawnLocation" or p.get("class") == "SpawnLocation"]
    solid = [(tb._box(p), _name(p)) for p, pts in tb._blocking(ws) if max(q[1] for q in pts) > 1 and min(q[1] for q in pts) < 11]
    for name, x, y, z, turn, scale, wide, tall in giants:
        assert _front(turn) == pytest.approx((1, 0), abs=1e-6) and y == 0 and scale == 1
        assert abs(z) - wide / 2 >= ROAD_HALF + 3, "a pista e três studs de calçada livres ao lado dele"
        for a in range(90, 271, 30):  # os caminhos das bases: do meio da praça para fora, com 10 de largura
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            along, across = x * c + z * s, abs(-x * s + z * c)
            assert along < 0 or across > 5 + wide / 2, (name, a, across)
        for pad, (px, _, pz) in pads:
            assert math.hypot(px - x, pz - z) > 20, (name, pad)
        for (at, axes, half), who in solid:
            for h in (1.2, 3, 5, 7, 9, 11):
                d = [(x, h, z)[k] - at[k] for k in range(3)]
                gap = math.sqrt(sum(max(0.0, abs(sum(d[k] * axis[k] for k in range(3))) - size) ** 2 for axis, size in zip(axes, half)))
                assert gap >= wide / 2 + 1, (name, who, h, round(gap, 2), at)
        for eye in ((80, 6, 0), (110, 6, 0), (110, 6, 12), (110, 6, -12), (160, 6, 0)):
            for h in (3.5, 8.5):  # (um poste, com menos de 1 stud de largura, não esconde um boneco de 4)
                hit = [who for box, who in solid if sorted(box[2])[1] >= 0.5 and tb._segment_hits_obb(eye, (x + wide / 2, h, z), *box)]
                assert not hit, (name, eye, h, hit)
        assert abs(wide - 4) <= 1 and tall < rows()[name]["max"][1]


# ---------------------------------------------------------------------------- o celular

def test_a_theme_fits_the_phone(month, ws):
    """Com o tema ligado, a pior vista do mapa continua dentro do teto de triângulos do test_builder; e ele pesa menos que o Natal."""
    stats = {name: row["triangles"] for name, row in tb._models_json().items()}
    today = tb._budget_numbers(ws)
    gone = stats["Chafariz"] + stats["EstatuaMascote"]
    for theme in month["Themes"]:
        scene = [(theme["Stage"], 0, 0), *((row[0], row[1], row[3]) for row in theme["Scene"])]
        extra = sum(stats[name] for name, _, _ in scene)
        assert extra <= PLAZA_CAP, (theme["Id"], extra)
        far = max(math.hypot(x, z) for _, x, z in scene)
        near = [n for n, (_, x, z) in today["pior por zona"].items() if math.hypot(x, z) <= tb.VIEW_RADIUS + far]
        assert near
        for zone in near:
            tris, x, z = today["pior por zona"][zone]
            assert tris + extra - gone <= tb.VIEW_CAP, (theme["Id"], zone, tris + extra - gone, x, z)
        print(json.dumps({theme["Id"]: extra, "sai": gone, "pior hoje": today["pior"][0]}))
