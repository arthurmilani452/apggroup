"""
As cenas do roubo do caixa (Shared/RobActs) e dos itens das vitrines (Shared/RobItems), do lado do que não é conta: as ferramentas têm o tamanho do desenho do Blender, estão registradas no
Config.Models, e as medidas do caixa e do saco que o RobStage usa são as dos modelos. As contas de cada instante estão no roubo_spec.luau; o
desenho de verdade, no tools/smoke/roubo_check.py.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "src" / "ReplicatedStorage" / "Shared"
CLIENT = ROOT / "src" / "StarterPlayer" / "StarterPlayerScripts"


def _rows():
    return {row["name"]: row for row in json.loads((ROOT / "art" / "blender" / "out" / "models.json").read_text(encoding="utf-8"))}


def _numbers(text):
    return [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", text)]


def test_the_tools_match_the_blender_models():
    text = (SHARED / "RobActs.luau").read_text(encoding="utf-8")
    block = re.search(r"^RobActs\.Tools = \{\n(.*?)^\}", text, re.S | re.M).group(1)
    config = (SHARED / "Config.luau").read_text(encoding="utf-8")
    rows, seen = _rows(), set()
    for name, size, center in re.findall(r"(\w+) = \{ Size = \{([^}]*)\}, Center = \{([^}]*)\}", block):
        row = rows[name]
        assert all(abs(a - b) < 0.002 for a, b in zip(_numbers(size), row["size"])), f"{name}: o tamanho mudou no Blender ({row['size']})"
        assert all(abs(a - b) < 0.002 for a, b in zip(_numbers(center), row["center"])), f"{name}: o meio mudou no Blender ({row['center']})"
        assert re.search(rf"^\t{name} = \d+,$", config, re.M), f"{name} não está no Config.Models"
        seen.add(name)
    acts = "".join((SHARED / (name + ".luau")).read_text(encoding="utf-8") for name in ("RobActsBig", "RobActsSmall", "RobItemsBig", "RobItemsSmall"))
    used = set(re.findall(r'^\t(?:Model|Prop) = "(\w+)"', acts, re.M))
    assert used <= seen and seen <= used, f"ferramentas: nas cenas {sorted(used)}, em RobActs.Tools {sorted(seen)}"


def test_the_bag_is_as_tall_as_the_model():
    tall = float(re.search(r"^local BAG_TALL = ([\d.]+)", (CLIENT / "RobStage.luau").read_text(encoding="utf-8"), re.M).group(1))
    row = _rows()["Malote"]
    assert abs(tall - (row["max"][1] - row["min"][1])) < 0.01, row
