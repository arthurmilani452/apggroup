"""Os desenhos do dinheiro na LOJA (art/icones_loja.py): o arquivo de cada um, o nome no AssetIds e, enquanto o novo não é enviado, um desenho antigo que já tem
número no lugar dele (StorePanel, ICONS)."""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
ART = os.path.join(HERE, "..", "art")
NOMES = ("dinheiro_maco", "dinheiro_mala", "dinheiro_caminhao")


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("name", NOMES)
def test_drawing(name):
    """512 x 512, fundo transparente, o desenho inteiro dentro do quadro e grande, e o nome no AssetIds (vazio até o envio)."""
    from PIL import Image

    path = os.path.join(ART, "icons", name + ".png")
    with Image.open(path) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 420, (x0, y0, x1, y1)
    assert re.search(rf'^\t{name} = "(rbxassetid://\d+)?",$', _read(SRC, "ReplicatedStorage", "Shared", "AssetIds.luau"), re.M), f"{name} falta no AssetIds"
    assert os.path.getsize(path) < 400_000


def test_an_old_drawing_stands_in_until_the_new_one_is_sent():
    ids = _read(SRC, "ReplicatedStorage", "Shared", "AssetIds.luau")
    icons = re.search(r"\nlocal ICONS[^\n]*= \{(.+?)\n\}", _read(SRC, "StarterPlayer", "StarterPlayerScripts", "StorePanel.luau"), re.S).group(1)
    rows = re.findall(r"(\w+) = \{ ([^}]+) \}", icons)
    assert {"Money", "Money4", "Train4", "Cash1", "Cash2", "Cash3", "Cash4"} <= {k for k, _ in rows}
    for key, row in rows:
        names = re.findall(r'"(\w+)"', row)
        assert any(re.search(rf'^\t{n} = "rbxassetid://\d+",$', ids, re.M) for n in names), (key, names)


def test_drawn_by_the_script_without_letters():
    script = _read(ART, "icones_loja.py")
    assert set(re.findall(r'"(\w+)": \w+', re.search(r"^ICONS = \{(.+)\}$", script, re.M).group(1))) == set(NOMES)
    assert "shape_text" not in script and ".text(" not in script
