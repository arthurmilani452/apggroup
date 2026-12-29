"""As peças do BOA NOITE, LADRÃO (art/blender/BoaNoite.py): a cama tem a altura que a cena usa (Shared/BedtimeActs), a touca e o tapa-olho cabem na cabeça do R15, a coberta tapa
as pernas, tudo leve para o celular, e a lua do botão (art/telas3d/pecas.py) está desenhada."""
import os
import re
import sys

import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import test_malas_modelos as malas  # noqa: E402

SCRIPT = "BoaNoite"
# nome: (teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"CamaGrana": (3400, 9), "CobertaLadrao": (1500, 6), "ToucaDormir": (900, 6), "TapaOlho": (700, 6)}
malas.MODELS |= {name: (SCRIPT, *limits) for name, limits in MODELS.items()}
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")


def _source(name):
    with open(os.path.join(SHARED, name), encoding="utf-8") as f:
        return f.read()


def _box(name):
    return malas._box(malas._points(malas._build(name)))


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    malas.test_stats(name)


def test_script_builds_what_models_json_says():
    malas.test_script_builds_what_models_json_says(SCRIPT)


def test_each_one_has_its_place_for_the_number():
    table = _source("Config.luau").split("\nConfig.Models = {\n")[1].split("\n}\n")[0]
    for name in MODELS:
        assert re.search(rf"^\t{name} = \d+,", table, re.M), name


def test_the_bed_is_as_high_as_the_scene_thinks():
    lie = float(re.search(r"^local LIE = ([\d.]+)", _source("BedtimeActs.luau"), re.M).group(1))
    lo, hi = _box("CamaGrana")
    assert lie - 0.45 <= hi[1] - 1 <= lie + 0.2 and -0.12 <= lo[1] <= 0.05, (lo, hi, lie)
    assert 8.4 <= hi[0] - lo[0] <= 9.6 and 6 <= hi[2] - lo[2] <= 7.6, "cabe uma pessoa deitada, e sobra dinheiro em volta"


def test_what_he_wears_fits_the_head():
    lo, hi = _box("TapaOlho")  # a cabeça do R15 tem 1,2 de lado
    assert 1.2 <= hi[0] - lo[0] <= 1.5 and hi[1] - lo[1] <= 0.6, (lo, hi)
    lo, hi = _box("ToucaDormir")
    assert lo[0] <= -0.6 and hi[2] - lo[2] >= 1.25, "a barra dá a volta na cabeça"


def test_the_blanket_covers_the_legs():
    lo, hi = _box("CobertaLadrao")
    assert hi[0] - lo[0] >= 3 and hi[2] - lo[2] >= 2.4 and -0.1 <= lo[1], (lo, hi)


def test_the_moon_of_the_button():
    with Image.open(os.path.join(HERE, "..", "art", "kit", "toy_boanoite.png")) as im:
        assert im.size == (256, 256) and im.mode == "RGBA"
        box, alpha = im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox(), im.getchannel("A")
        assert max(box[2] - box[0], box[3] - box[1]) >= 230 and min(box[0], box[1], 256 - box[2], 256 - box[3]) >= 1, box
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (0, 255), (255, 0), (255, 255)))
