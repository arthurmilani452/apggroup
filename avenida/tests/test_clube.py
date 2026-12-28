"""As figurinhas da comunidade e do like (art/icones_clube.py): o arquivo de cada uma, o nome no AssetIds e, enquanto a nova não é enviada, um desenho antigo que
já tem número no lugar dela (Config.UI.Club.Looks)."""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
ART = os.path.join(HERE, "..", "art")
NOMES = ("comunidade", "curtir")


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("name", NOMES)
def test_sticker(name):
    """512 x 512, fundo transparente, o desenho inteiro dentro do quadro e grande, e o nome no AssetIds (vazio até o envio)."""
    from PIL import Image

    with Image.open(os.path.join(ART, "icons", name + ".png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 420, (x0, y0, x1, y1)
    assert re.search(rf'^\t{name} = "(rbxassetid://\d+)?",$', _read(SHARED, "AssetIds.luau"), re.M), f"{name} falta no AssetIds"
    assert os.path.getsize(os.path.join(ART, "icons", name + ".png")) < 400_000


def test_drawn_by_the_script_without_letters():
    script = _read(ART, "icones_clube.py")
    assert set(re.search(r"^ICONS = \{(.+)\}$", script, re.M).group(1).replace('"', "").replace(":", ",").replace(" ", "").split(",")) == set(NOMES)
    assert "shape_text" not in script and ".text(" not in script


def test_an_old_drawing_stands_in_until_the_new_one_is_sent():
    looks = re.search(r"\nConfig\.UI\.Club = \{\n\tLooks = \{(.+?)\n\t\}", _read(SHARED, "Config.luau"), re.S).group(1)
    rows = re.findall(r"Icons = \{ (.+?) \}", looks)
    ids = _read(SHARED, "AssetIds.luau")
    assert len(rows) == 2
    for row in rows:
        names = re.findall(r'"(\w+)"', row)
        assert names[0] in NOMES
        assert any(re.search(rf'^\t{n} = "rbxassetid://\d+",$', ids, re.M) for n in names[1:]), names
