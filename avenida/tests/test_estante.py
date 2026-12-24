"""
A estante de troféus (art/blender/Estante.py, Shared/TrophyRules, Config.Trophies): o modelo com as peças de cada momento, os tampos iguais aos do
Config, a figurinha de cada troféu na imagem da coleção, na ordem da lista, e as prateleiras da tela com a faixa de cada zona.
"""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
KIT = os.path.join(AVENIDA, "art", "kit")
CONFIG = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
STRINGS = open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8").read()
BLOCK = CONFIG[CONFIG.index("\nConfig.Trophies = {"):]
BLOCK = BLOCK[:BLOCK.index("\n}")]
ZONES = 5
sys.path.insert(0, os.path.join(AVENIDA, "art", "telas3d"))

import trofeus  # noqa: E402


def numbers(key):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", re.search(rf"\b{key} = \{{([^{{}}]*)\}}", BLOCK).group(1))]


def row():
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return next(r for r in json.load(f) if r["name"] == "Estante")


def test_model_has_the_pieces_of_every_moment():
    stats = row()
    labels = {name.split("_")[0].removeprefix("Perto") for name in stats["part_centers"]} - {"Pivot"}
    assert labels == {f"{kind}{z}" for kind in ("Pobre", "Rico", "Enfeite") for z in range(1, ZONES + 1)} | {"Poste", "Ouro", "Base", "Luz"}
    assert stats["pivot"] is True and stats["triangles"] <= stats["limit"] <= 12000
    assert os.path.isfile(os.path.join(AVENIDA, "art", "blender", "out", "Estante.fbx"))
    assert re.search(r"\n\tEstante = \d+", CONFIG[CONFIG.index("Config.Models = {"):])


def test_model_and_config_agree():
    """A miniatura fica no tampo do modelo: as alturas são as mesmas nos dois lugares."""
    source = open(os.path.join(AVENIDA, "art", "blender", "Estante.py"), encoding="utf-8").read()
    tops = [float(v) for v in re.search(r"^TOPS = [\[(]([^\])]*)[\])]", source, re.M).group(1).split(",") if v.strip()]
    step = float(re.search(r"^STEP = [\[(]([\d.]+)", source, re.M).group(1))
    assert tops == numbers("Tops") and len(tops) == ZONES
    assert step == float(re.search(r"\bStep = ([\d.]+)", BLOCK).group(1))
    # a miniatura mais alta não bate na prateleira de cima
    assert numbers("Mini")[1] + step <= min(b - a for a, b in zip(tops, tops[1:])) - 0.15
    x0, x1, z0, z1, top = numbers("Body")
    stats = row()
    assert x0 >= stats["min"][0] and x1 <= stats["max"][0] and top <= stats["max"][1] and z0 >= stats["min"][2] and z1 <= stats["max"][2]


def test_every_trophy_has_its_picture():
    Image = pytest.importorskip("PIL.Image")
    names = trofeus.names()
    cols, cell = (int(re.search(rf"\bShelf = \{{ W = .*?\b{key} = (\d+)", CONFIG).group(1)) for key in ("Cols", "Cell"))
    assert (cols, cell) == (trofeus.COLS, trofeus.CELL)
    with Image.open(os.path.join(KIT, "toy_trofeus.png")) as im:
        assert im.size == (cols * cell, trofeus.ROWS * cell) and max(im.size) <= 1024 and im.mode == "RGBA"
        for i in range(cols * trofeus.ROWS):
            box = (i % cols * cell, i // cols * cell, (i % cols + 1) * cell, (i // cols + 1) * cell)
            solid = im.crop(box).getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
            if i < len(names):
                assert solid and max(solid[2] - solid[0], solid[3] - solid[1]) > cell * 0.7, names[i]
                assert solid[0] > 0 and solid[1] > 0 and solid[2] < cell and solid[3] < cell, f"{names[i]} encosta no quadro vizinho"
            else:
                assert solid is None


def test_boards_of_the_page():
    Image = pytest.importorskip("PIL.Image")
    wide, tall = (int(v) for v in re.search(r"\bShelf = \{ W = .*?\bBoard = \{ (\d+), (\d+) \}", CONFIG).groups())
    for name in ("toy_prateleira_pobre", "toy_prateleira_rica"):
        with Image.open(os.path.join(KIT, name + ".png")) as im:
            assert im.size == (wide, tall * ZONES) and im.mode == "RGBA"
            for z in range(ZONES):
                left, top, right, bottom = im.crop((0, z * tall, wide, (z + 1) * tall)).getchannel("A").getbbox()
                assert left <= 20 and right >= wide - 20 and bottom >= tall - 14, f"{name}, zona {z + 1}"


def test_every_trophy_and_deco_has_a_name():
    """O nome de cada item já existe nas duas línguas; o enfeite de cada zona também."""
    shops = re.compile(r"^Item|^")
    for name in trofeus.names():
        assert len(re.findall(rf"\bITEM_{shops.sub('', name)} = ", STRINGS)) == 2, name
    for z in range(1, ZONES + 1):
        assert STRINGS.count(f"SHELF_DECO_{z} = ") == 2 and STRINGS.count(f"SHELF_TAB_{z} = ") == 2
