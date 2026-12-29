"""As luminárias de vidro (o dono, 27/12: "as luminarias tem que ser transparente tambem"): globo transparente, a lâmpada aparecendo dentro, e
nenhum dos postes de bloco fechado sobrou no mapa."""
import json
import os
import re
import sys

AVENIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
import bases  # noqa: E402
import decor  # noqa: E402
import ruas  # noqa: E402
import swap  # noqa: E402
from rbxlx import Inst  # noqa: E402

NEW = ("PosteJardimVidro", "PosteRuaVidro", "PosteBairroVidro", "PostePraiaVidro", "PosteDesertoVidro", "PosteNobreVidro", "PosteFinanceiroVidro", "Quintal4")


def _text(*path):
    with open(os.path.join(AVENIDA, "src", *path), encoding="utf-8") as f:
        return f.read()


def _rows():
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _parts(row):
    return [p if isinstance(p, str) else p["name"] for p in row["parts"]]


def test_every_glass_lamp_has_glass_and_a_bulb_inside():
    rows = _rows()
    for name in NEW:
        parts = _parts(rows[name])
        assert any(p.startswith("Vidro_") for p in parts) and any(p.startswith("Lampada_") for p in parts), (name, parts)
        assert not [p for p in parts if p.startswith(("Bulb_", "Lantern_"))], (name, parts)  # o bloco aceso de antes


def test_the_map_uses_only_the_glass_ones_and_makes_them_see_through():
    place = open(os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx"), encoding="utf-8").read()
    for name in NEW:
        config = _text("ReplicatedStorage", "Shared", "Config.luau")
        assert name in config or name == "Quintal4" and "Quintal3" in config, name  # sem o ID do novo, o ModelNames põe o de antes
    assert 0.35 <= decor.GLASS["Vidro"] <= 0.75
    assert all(row["model"].endswith("Vidro") for row in ruas.LAMPS.values())
    assert not set(swap.NIGHT_BOARDS) & set(ruas.OLD_LAMPS)
    assert place.count("<Item class=") > 1000


def test_street_and_yard_lamps_carry_the_glass_attribute():
    root = Inst("Folder", "Teste")
    decor.street_lamp(root, 0, 0, 1, y0=0)
    decor.street_lamp(root, 0, 0, 1, y0=0, neon=(163, 91, 255))
    decor.garden_lamp(root, 0, 0, y0=0)
    lamps = [m for m in root.children if "Model3D" in m.attributes]
    assert len(lamps) == 3
    for m in lamps:
        assert m.attributes["Model3D"] in NEW and m.attributes["Alpha_Vidro"] == decor.GLASS["Vidro"], m.attributes
    assert "Color_Lampada" in lamps[1].attributes and "Color_Vidro" in lamps[1].attributes
    assert bases.TRIS["Quintal4"] <= bases.TRIS["Quintal2"] + 200


def test_the_door_lantern_and_the_mansion_globes():
    config = _text("ReplicatedStorage", "Shared", "Config.luau")
    size, alpha = map(float, re.search(r"Glass = \{ Size = ([\d.]+), Color = \{[^}]*\}, Alpha = ([\d.]+) \}", config).groups())
    assert 0.9 <= size <= 1.6 and 0.35 <= alpha <= 0.75
    layout = _text("ReplicatedStorage", "Shared", "HomeLayout.luau")
    line = re.search(r"Globes = \{ Bulb = ([\d.]+), Size = ([\d.]+), Alpha = ([\d.]+).*?\[4\] = \{ ([^}]*) \} \}", layout)
    assert float(line.group(1)) < 0.7 and float(line.group(2)) > 1 and 0.35 <= float(line.group(3)) <= 0.75
    parts = _parts(_rows()["CasaDentro4"])
    for label in re.findall(r'"(\w+)"', line.group(4)):
        assert [p for p in parts if p.startswith(label + "_") and p.endswith("_Neon")], (label, parts)
