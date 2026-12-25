"""O modelo da mala do AMANHÃ (art/blender/MalaAmanha.py): cabe no lugar das outras, tem as juntas e a janela onde o jogo as procura (Shared/MalaPose),
a lua dorme inteira em cima do tampo sem tapar o vulto do achado, as duas caras dela vão juntas, e a plaquinha tem lugar para o nome."""
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import test_malas_modelos as malas  # noqa: E402
from test_blender_models import rows  # noqa: E402

SCRIPT = "MalaAmanha"
# nome: (teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"MalaAmanha": (1800, 34), "LuaAmanha": (1500, 9), "LuaAcordada": (1500, 9), "MalaEtiqueta": (300, 4)}
malas.MODELS |= {name: (SCRIPT, *limits) for name, limits in MODELS.items()}  # o _build e o _parts de lá servem para estes
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")


def _source(name):
    with open(os.path.join(SHARED, name), encoding="utf-8") as f:
        return f.read()


def _numbers(text):
    return [float(n) for n in re.findall(r"-?\d+\.?\d*", text)]


def _pose(name):
    return _numbers(re.search(rf"^MalaPose\.{name} = \{{(.*?)\}}", _source("MalaPose.luau"), re.M).group(1))


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    malas.test_stats(name)


def test_script_builds_what_models_json_says():
    malas.test_script_builds_what_models_json_says(SCRIPT)


def test_not_uploaded_yet_the_game_shows_the_blocks():
    """Sem número inventado: até o coordenador enviar os quatro, o ID é 0 e aparece a versão em peças. O lugar do número é dentro da tabela
    Config.Models, a única que o envio lê (tests/test_roblox_assets.py)."""
    table = _source("Config.luau").split("\nConfig.Models = {\n")[1].split("\n}\n")[0]
    for name in MODELS:
        assert re.search(rf"^\t{name} = \d+,", table, re.M), name


def test_case_fits_its_place():
    lo, hi = malas._box(malas._points(malas._build("MalaAmanha")))
    assert hi[0] - lo[0] <= 2.3 and hi[2] - lo[2] <= 1.2 and 1.2 <= hi[1] <= 1.8, (lo, hi)
    assert -0.02 <= lo[1] <= 0.1 and abs(hi[0] + lo[0]) <= 0.02, (lo, hi)


def test_joints_are_the_ones_the_screen_turns():
    text = re.search(r"^MalaPose\.Hinge\.Amanha, MalaPose\.Grip\.Amanha, MalaPose\.Locks\.Amanha = (.*)$", _source("MalaPose.luau"), re.M).group(1)
    y, z, grip, *lock = _numbers(text)
    axes = rows()["MalaAmanha"]["spin_axes"]
    assert set(axes) == {"Tampa", "Alca", "Cadeado1"}
    assert axes["Tampa"] == {"point": [0, y, z], "axis": [1, 0, 0]} and axes["Cadeado1"]["point"] == lock
    lo, hi = malas._box([p for p in malas._points(malas._build("MalaAmanha"), "Alca") if abs(p.x) < 0.2])
    assert abs((lo[1] + hi[1]) / 2 - grip) <= 0.05, (lo, hi, grip)
    assert malas._labels("MalaAmanha") == {"Corpo", "Tampa", "Alca", "Brilho", "Janela", "Cadeado1", "Sono", "Acordada"}


def test_the_find_shows_whole_in_the_window():
    """O vulto do achado (MalaPose.Window: o meio e o maior lado) fica na frente do vidro, dentro dele, e a touca da lua não o tapa."""
    x, y, z, side = _pose("Window")
    m = malas._build("MalaAmanha")
    lo, hi = malas._box(malas._points(m, "Janela"))
    assert abs((lo[0] + hi[0]) / 2 - x) < 0.01 and abs((lo[1] + hi[1]) / 2 - y) < 0.01 and (hi[0] - lo[0]) / 2 >= side / 2 and z < lo[2], (lo, hi)
    top = max(p.y for p in malas._points(m, "Cadeado1"))
    assert top <= y - side / 2 + 0.03, top


def test_the_moon_has_two_faces():
    m = malas._build("MalaAmanha")
    moon, asleep, awake = (malas._box(malas._points(m, label)) for label in ("Cadeado1", "Sono", "Acordada"))
    for lo, hi in (asleep, awake):
        assert all(moon[0][k] <= lo[k] and hi[k] <= moon[1][k] for k in (0, 1)) and lo[2] < moon[0][2] + 0.1, (moon, lo, hi)


def test_plate_has_room_for_the_name():
    _, _, width, height = _pose("Tag")
    m = malas._build("MalaEtiqueta")
    faces = [f for g in m.groups.values() if g["label"] != "Pivot" for f in g["bm"].faces if f.normal.z < -0.999 and f.calc_area() > 0.5]
    face = min(faces, key=lambda f: f.calc_center_median().z)  # a de papel, na frente da de ouro
    lo, hi = malas._box([v.co for v in face.verts])
    assert hi[0] - lo[0] >= width and hi[1] - lo[1] >= height and abs(lo[2] + 0.03) < 0.005, (lo, hi)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    malas.test_light_and_solid(name)
