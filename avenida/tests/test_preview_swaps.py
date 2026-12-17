import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import swap  # noqa: E402
from rbxlx import Inst, write_place  # noqa: E402


def load_export():
    spec = importlib.util.spec_from_file_location("preview_export", os.path.join(HERE, "..", "tools", "preview", "export.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def place_with_anchor(tmp_path, ry=90, scale=1.5, colors=None, alphas=None, parts=None):
    common.reset()
    banco = Inst("Model", "Banco1")
    swap.anchor(banco, "Banco", 10, 0.05, -30, ry=ry, scale=scale, colors=colors, alphas=alphas, parts=parts)
    banco.add(common.box("Seat", 10, 1, -30, 4, 1, 2, (200, 100, 50)))
    swap.hitbox(banco, 10, 1, -30, 4, 2, 2)
    plain = Inst("Model", "Poste")
    plain.add(common.box("Pole", 0, 3, 0, 1, 6, 1, (90, 90, 90)))
    world = Inst("Folder", "World", children=[banco, plain])
    path = str(tmp_path / "place.rbxlx")
    write_place(path, [Inst("Lighting", "Lighting"), Inst("Workspace", "Workspace", children=[world])])
    return path


def test_export_lists_swaps(tmp_path):
    place = place_with_anchor(tmp_path)
    out = str(tmp_path / "m.json")
    load_export().export(place, out, bases=False)
    data = json.load(open(out))
    assert len(data["swaps"]) == 1
    s = data["swaps"][0]
    assert s["name"] == "Banco" and s["model"] == "Workspace/World/Banco1"
    assert s["pos"] == [10, 0.05, -30] or all(abs(a - b) < 1e-3 for a, b in zip(s["pos"], [10, 0.05, -30]))
    assert abs(s["yaw"] - 90) < 1e-3
    assert s["scale"] == 1.5
    # só as peças da âncora levam o caminho do Model (a prévia esconde elas quando o FBX carrega)
    tagged = [p for p in data["parts"] if len(p) > 20]
    assert len(tagged) == 1 and tagged[0][20] == "Workspace/World/Banco1"


def test_export_swaps_default_scale_and_negative_yaw(tmp_path):
    place = place_with_anchor(tmp_path, ry=-30, scale=1.0)
    out = str(tmp_path / "m.json")
    load_export().export(place, out, bases=False)
    s = json.load(open(out))["swaps"][0]
    assert s["scale"] == 1 and abs(s["yaw"] + 30) < 1e-3


def test_export_swaps_carry_colors(tmp_path):
    place = place_with_anchor(tmp_path, colors={"Wood": (10, 200, 30), "Iron": (255, 0, 128)})
    out = str(tmp_path / "m.json")
    load_export().export(place, out, bases=False)
    s = json.load(open(out))["swaps"][0]
    assert s["colors"] == {"Wood": "0AC81E", "Iron": "FF0080"}
    assert s["scale"] == 1.5 and s["name"] == "Banco"  # os outros atributos continuam lidos certo


def test_export_swaps_without_colors(tmp_path):
    out = str(tmp_path / "m.json")
    load_export().export(place_with_anchor(tmp_path), out, bases=False)
    assert json.load(open(out))["swaps"][0]["colors"] == {}


def test_export_swaps_carry_alphas(tmp_path):
    """Alpha_<Rótulo> da âncora (o vidro dos interiores) vai para "alphas"; sem o atributo, {}."""
    out = str(tmp_path / "m.json")
    load_export().export(place_with_anchor(tmp_path, alphas={"Vidro": 0.55}), out, bases=False)
    s = json.load(open(out))["swaps"][0]
    assert s["alphas"] == {"Vidro": 0.55} and s["scale"] == 1.5
    out2 = str(tmp_path / "m2.json")
    load_export().export(place_with_anchor(tmp_path), out2, bases=False)
    assert json.load(open(out2))["swaps"][0]["alphas"] == {}


def test_export_reads_past_vector3_attributes(tmp_path):
    """Pivot_/Axis_ (Vector3, as peças que se mexem da Task 13) não atrapalham a leitura dos outros atributos."""
    out = str(tmp_path / "m.json")
    place = place_with_anchor(tmp_path, colors={"Wood": (10, 200, 30)}, alphas={"Vidro": 0.5},
                              parts={"Roda": ((0, 22, 0), (0, 0, 1))})
    load_export().export(place, out, bases=False)
    s = json.load(open(out))["swaps"][0]
    assert s["colors"] == {"Wood": "0AC81E"} and s["alphas"] == {"Vidro": 0.5}
    assert s["scale"] == 1.5 and s["name"] == "Banco"
