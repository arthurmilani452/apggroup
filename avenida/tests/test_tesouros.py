"""O mostruário dos tesouros no quintal da base (Shared/TreasureBook, art/blender/Tesouros.py): os lugares e a plaquinha do modelo são os do jogo, tudo fica do lado de
DENTRO do muro (29/12, pedido do dono), longe do caminho do portão, com lugar para parar na frente, e as caixas que seguram o corpo cabem no modelo."""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
sys.path.insert(0, os.path.join(AVENIDA, "art", "blender"))
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
import bases  # noqa: E402

BOOK = open(os.path.join(SHARED, "TreasureBook.luau"), encoding="utf-8").read()
CONFIG = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
ART = json.load(open(os.path.join(AVENIDA, "art", "tesouros.json"), encoding="utf-8"))
NAMES = [f"VitrineTesouro{k}" for k in range(1, 5)]
NUMBER = r"-?\d+(?:\.\d+)?"


def stands():
    block = BOOK[BOOK.index("\tStand = {") : BOOK.index("\tLook = {")]
    out = []
    for spots, body, sign in re.findall(r"Spots = \{(.*?)\},\n\s*Body = \{(.*?)\},\n\s*Sign = \{(.*?)\}", block):
        rows = lambda text: [[float(v) for v in re.findall(NUMBER, row)] for row in re.findall(r"\{([^{}]*)\}", text + " }")]  # noqa: E731
        out.append({"Spots": rows(spots), "Body": rows(body), "Sign": {k: float(v) for k, v in re.findall(rf"(\w+) = ({NUMBER})", sign)}})
    return out


def models():
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {r["name"]: r for r in json.load(f) if r["name"] in NAMES}


def test_the_numbers_are_the_ones_of_the_art():
    slots = [int(v) for v in re.search(r"Slots = \{ ([\d, ]+) \}", BOOK).group(1).split(",")]
    list_ = stands()
    assert len(list_) == 4 and re.search(r'Models = \{ "VitrineTesouro1", "VitrineTesouro2", "VitrineTesouro3", "VitrineTesouro4" \}', BOOK)
    for k, (name, one) in enumerate(zip(NAMES, list_)):
        assert one["Spots"] == ART[name] and len(one["Spots"]) == slots[k], name
        plate = ART["Placa"][name]
        assert [one["Sign"][a] for a in "XYZ"] == plate["Meio"] and one["Sign"]["Tilt"] == plate["Inclina"], name


def test_the_models_are_light_and_the_boxes_fit_in_them():
    rows = models()
    assert sorted(rows) == NAMES
    for name, one in zip(NAMES, stands()):
        row = rows[name]
        assert row["pivot"] is True and row["triangles"] <= row["limit"] <= 9000, name
        assert os.path.isfile(os.path.join(AVENIDA, "art", "blender", "out", name + ".fbx"))
        for x0, x1, high, z0, z1 in one["Body"]:
            assert row["min"][0] - 0.05 <= x0 < x1 <= row["max"][0] + 0.05 and row["min"][2] - 0.05 <= z0 < z1 <= row["max"][2] + 0.05, (name, x0, x1, z0, z1)
            for sx, sy, sz in one["Spots"]:  # o item fica por cima da caixa, nunca enterrado nela
                assert not (x0 < sx < x1 and z0 < sz < z1) or high < sy, (name, "lugar enterrado")


def test_the_items_do_not_touch_each_other():
    w, _, d = (float(v) for v in re.search(r"Item = \{ ([\d., ]+) \}", BOOK).group(1).split(","))
    for name, one in zip(NAMES, stands()):
        for i, a in enumerate(one["Spots"]):
            for b in one["Spots"][i + 1 :]:
                assert abs(a[0] - b[0]) >= w or abs(a[2] - b[2]) >= d, (name, a, b)


def test_it_stands_inside_the_wall_and_off_the_paths():
    Y = bases.YARD
    u, w, su, sw = Y["treasure"]
    wall = 34 - 0.5  # a âncora Gate, menos meio muro
    floor = Y["pads"]["FarmPad"]
    assert w - sw / 2 > floor[1] + floor[3] / 2 and w + sw / 2 < bases.LINES["front"] - bases.LINES["width"]
    x, z = (float(v) for v in re.search(rf"At = \{{ X = ({NUMBER}), Z = ({NUMBER}) \}}", BOOK).groups())
    for name, row in models().items():
        assert u - su / 2 <= x + row["min"][0] and x + row["max"][0] <= u + su / 2, (name, "fora do piso")
        assert w - sw / 2 <= z + row["min"][2] and z + row["max"][2] <= w + sw / 2, (name, "fora do piso")
        assert x + row["max"][0] < -5.5, (name, "no caminho do portão")
        assert wall - (z + row["max"][2]) > 5, (name, "sem lugar para parar na frente")
        assert math.hypot(row["size"][0], row["size"][2]) < 18, name
