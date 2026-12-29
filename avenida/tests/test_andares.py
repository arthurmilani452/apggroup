"""Os pavimentos que cada nível põe no prédio da base (art/blender/Andares.py): a altura é a do jogo (Shared/LevelBook.Tower.Extra), cabem no prédio, são leves e
vão um em cima do outro sem vão; e os números do telhado do LevelBook são os dos modelos."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
BLENDER = os.path.join(AVENIDA, "art", "blender")
BOOK = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8").read()


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _tower(key):
    return float(re.search(rf"Tower = \{{.*?\b{key} = (-?[\d.]+)", BOOK).group(1))


def test_the_extra_floors_fit_the_game():
    rows, tall = _rows(), _tower("Extra")
    script = open(os.path.join(BLENDER, "Andares.py"), encoding="utf-8").read()
    assert float(re.search(r"^ALTO = ([\d.]+)", script, re.M).group(1)) == tall
    for n in range(2, 9):
        row = rows[f"Andar{n}"]
        assert abs(row["max"][1] - tall) < 0.02 and -0.12 <= row["min"][1] <= 0, (n, row["min"], row["max"])
        assert row["pivot"] is True and row["triangles"] <= 2400 and len(row["parts"]) <= 8, (n, row["triangles"], row["parts"])
        big = rows[f"Predio{n}"]
        for k in (0, 2):
            assert big["min"][k] - 0.1 <= row["min"][k] and row["max"][k] <= big["max"][k] + 0.1, (n, k)
        assert row["max"][0] - row["min"][0] >= 26, n
        assert not [p for p in row["parts"] if re.match(r"P\d_|Topo", p)], (n, row["parts"])  # nada do que é dos passos nem do telhado
        assert os.path.isfile(os.path.join(BLENDER, "out", f"Andar{n}.fbx"))


def test_the_top_of_the_roof_is_the_one_of_the_models():
    rows = _rows()
    tops = [float(v) for v in re.findall(r"\bTop = ([\d.]+) \}", BOOK)]
    assert len(tops) == 8
    for n, top in enumerate(tops, 1):
        assert abs(rows[f"Predio{n}"]["max"][1] - top) < 0.06, (n, top, rows[f"Predio{n}"]["max"][1])
