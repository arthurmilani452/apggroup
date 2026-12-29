import importlib.util
import json
import math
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


def test_bases_carry_the_house_models(tmp_path):
    """Task 16: o plots.luau (pelo export.py) monta as bases como no jogo com a Casa<n> do Blender quando o FBX existe: a casa
    vira uma troca no frame da âncora Door (no chão, girada como o terreno), com o vidro transparente; sem a pasta dos FBX,
    as bases ficam em blocos e sem trocas. A casa é só dos níveis de antes do prédio (Shared/LevelBook: até chegar a Pedra); daí em
    diante a base é o prédio, e a casa não entra nem com o FBX dela na pasta."""
    import re
    import shutil
    import subprocess

    import pytest

    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    place = os.path.join(HERE, "..", "place", "AvenidaDoAssalto.rbxlx")
    script = os.path.join(HERE, "..", "tools", "preview", "plots.luau")
    fbx = tmp_path / "fbx"
    fbx.mkdir()
    for n in (1, 2, 3):
        (fbx / f"Casa{n}.fbx").write_bytes(b"")
    out = tmp_path / "plots.json"
    subprocess.run([lune, "run", script, place, str(out), str(fbx)], check=True, capture_output=True)
    data = json.loads(out.read_text())
    swaps = {s["model"]: s for s in data["swaps"]}
    levels = {p["index"]: p["house"] for p in data["plots"]}
    with open(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8") as f:
        tower = int(re.findall(r'Id = "\w+", From = (\d+),', f.read())[1])  # o nível em que o prédio chega
    farm = {p["index"]: p["farm"] for p in data["plots"]}
    want = {i for i, lv in levels.items() if lv in (1, 2, 3) and farm[i] < tower}
    assert len(want) >= 2 and {i for i, lv in levels.items() if lv in (1, 2, 3)} - want, (levels, farm, "a prévia mostra base com casa e base com prédio")
    # os estandartes da disputa (Shared/TreasureBook.Rank) também são trocas e ficam em qualquer base: aqui, só as casas
    swaps = {m: s for m, s in swaps.items() if "/Treasures/" not in m}
    assert {int(m.split("/")[0][4:]) for m in swaps} == want, (sorted(swaps), levels)
    for model, s in swaps.items():
        assert s["name"] == f"Casa{levels[int(model.split('/')[0][4:])]}" and s["scale"] == 1, s
        assert s["alphas"] == {"Vidro": 0.55}, s
    # terreno 1 (Barraco, frente para -Z na praça a +Z): a âncora Door fica 2 studs atrás do centro do terreno
    one = next(s for m, s in swaps.items() if m.startswith("Plot1/"))
    assert one["pos"][0] == pytest.approx(0, abs=1e-3) and one["pos"][2] == pytest.approx(162, abs=1e-3), one
    assert one["yaw"] == pytest.approx(180, abs=1e-3), one
    subprocess.run([lune, "run", script, place, str(out)], check=True, capture_output=True)
    assert [s for s in json.loads(out.read_text()).get("swaps", []) if "/Treasures/" not in s["model"]] == []


def test_export_marks_shop_door_leaves(tmp_path):
    """Task 19: as folhas da porta da frente (as âncoras PortaLojaFolha em Shops/<Id>/FrontDoor) saem com door = {shop,
    turn}: turn é o giro em graus (Config.ShopDoors.Angle, do Config embutido no lugar) que, somado ao yaw, leva a ponta
    da folha para dentro da loja (o render.mjs abre a porta de cada loja pedida com --portas)."""
    import build

    place = build.build(str(tmp_path / "p.rbxlx"))
    out = str(tmp_path / "m.json")
    load_export().export(place, out, bases=False)
    data = json.load(open(out))
    leaves = [s for s in data["swaps"] if s["name"] == "PortaLojaFolha"]
    assert len(leaves) == 2 * len(common.SHOPS), len(leaves)
    count = {}
    for s in leaves:
        door = s.get("door")
        assert door and door["shop"] in common.SHOPS and abs(abs(door["turn"]) - 95) < 1e-6, s
        reg = data["marks"]["shops"][door["shop"]]
        # a ponta da folha (a 7,6 da dobradiça, no +X do modelo): fechada no vão, girada yaw + turn bem para dentro
        for turn, inward in ((0, False), (door["turn"], True)):
            a = math.radians(s["yaw"] + turn)
            tip_z = s["pos"][2] - 7.6 * math.sin(a)
            deeper = abs(tip_z) > abs(s["pos"][2]) + 5
            assert deeper == inward and (tip_z > 0) == (reg[2] > 0), (s, turn)
        count[door["shop"]] = count.get(door["shop"], 0) + 1
    assert sorted(count.values()) == [2] * len(common.SHOPS), count
    others = [s for s in data["swaps"] if s["name"] != "PortaLojaFolha"]
    assert others and all("door" not in s for s in others)


def test_export_lights_in_invisible_parts(tmp_path):
    """Task 18b: a PointLight de uma peça invisível (a luz da vitrine de cada item, a peça fantasma ItemLight) acende no
    Roblox, então a prévia também acende: a luz vai para "lights" no ponto da peça; a peça invisível não é desenhada."""
    import decor

    common.reset()
    item = Inst("Model", "LootItem")
    lamp = common.ghost(item, "ItemLight", 4, 9, -2, 0.2, 0.2, 0.2)
    decor.light(lamp, (255, 244, 228), 6.0, 2.5)
    path = str(tmp_path / "place.rbxlx")
    write_place(path, [Inst("Lighting", "Lighting"), Inst("Workspace", "Workspace", children=[item])])
    out = str(tmp_path / "m.json")
    load_export().export(path, out, bases=False)
    data = json.load(open(out))
    assert data["parts"] == []
    assert len(data["lights"]) == 1
    x, y, z, color, rng, brightness = data["lights"][0][:6]
    assert (x, y, z) == (4, 9, -2) and rng == 6 and brightness == 2.5, data["lights"][0]
