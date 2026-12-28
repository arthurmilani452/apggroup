"""
As peças de ouro da ficha limpa (art/blender/Ouros.py, Config.Rebirth.Pieces): cada modelo no membro em que foi desenhado, leve, com a
figurinha dele na imagem da tela, na ordem do Config, e tudo desligado enquanto o dono não aprovar as regras.
"""
import json
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
CONFIG = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
CLIENT = os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts")
BLOCK = CONFIG[CONFIG.index("\nConfig.Rebirth = {"):]
BLOCK = BLOCK[:BLOCK.index("\n}")]
PIECE = re.compile(r'\{ Model = "(\w+)", Part = "(\w+)", At = \{([^}]*)\}, Size = \{([^}]*)\} \}')
STAMP = "OuroCarimbo"


def numbers(text):
    return [float(v) for v in text.split(",")]


def rows():
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {r["name"]: r for r in json.load(f) if r["name"].startswith("Ouro")}


def order():
    """Os modelos na ordem em que a pessoa ganha (o chinelo é um modelo só, nos dois pés)."""
    return list(dict.fromkeys(name for name, *_ in PIECE.findall(BLOCK)))


def test_off_until_the_owner_says_yes():
    assert "\tEnabled = false," in BLOCK


def test_every_piece_fits_the_limb_it_was_drawn_for():
    models, pieces = rows(), PIECE.findall(BLOCK)
    assert len(order()) == int(re.search(r"\tMax = (\d+)", BLOCK).group(1)) == 5 and set(models) == set(order()) | {STAMP}
    for name, part, at, size in pieces:
        attach = models[name]["attach"]
        side = part.replace("Left", "Right")  # o par é o mesmo modelo
        assert (attach["part"], attach["point"], attach["size"]) == (side, numbers(at), numbers(size)), name
    assert models[STAMP].get("attach") is None


def test_light_enough_for_a_phone():
    models = rows()
    for name, row in models.items():
        assert row["triangles"] <= row["limit"] and row["pivot"] is True, name
        assert os.path.isfile(os.path.join(AVENIDA, "art", "blender", "out", name + ".fbx")), name
        assert re.search(rf"\n\t{name} = \d+", CONFIG[CONFIG.index("Config.Models = {"):]), name
    # as cinco peças de uma pessoa (o chinelo vai nos dois pés), e as oito pessoas de ouro mais perto
    whole = sum(models[n]["triangles"] * (2 if n == "OuroChinelo" else 1) for n in order())
    assert whole <= 8000 and whole * int(re.search(r"\bMax = (\d+), LowMax", BLOCK).group(1)) <= 64000


def test_every_piece_has_its_picture():
    Image = pytest.importorskip("PIL.Image")
    cell = int(re.search(r"\bRebirth = \{\s*W = .*?\bCell = (\d+)", CONFIG).group(1))
    script = open(os.path.join(AVENIDA, "art", "telas3d", "ouros.py"), encoding="utf-8").read()
    names = order() + [STAMP]
    found = [n for n in re.findall(r'"(Ouro\w+)"', script)]
    assert found[:len(names)] == names, "a imagem tem outra ordem que a do Config"
    with Image.open(os.path.join(AVENIDA, "art", "kit", "toy_ouros.png")) as im:
        assert im.size == (3 * cell, 2 * cell) and im.mode == "RGBA"
        for i, name in enumerate(names):
            box = (i % 3 * cell, i // 3 * cell, (i % 3 + 1) * cell, (i // 3 + 1) * cell)
            left, top, right, bottom = im.crop(box).getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
            assert max(right - left, bottom - top) > cell * 0.8 and left > 0 and top > 0 and right < cell and bottom < cell, name


def test_without_the_models_there_are_plain_shapes():
    text = open(os.path.join(CLIENT, "GoldLook.luau"), encoding="utf-8").read()
    plain = text[text.index("local PLAIN"):text.index("local R6")]
    assert set(re.findall(r"^\t(\w+) = \{", plain, re.M)) == set(order()) | {STAMP}
