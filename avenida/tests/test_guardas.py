"""Os guardas da casa (Config.HomeGuards) contra o resto do projeto: o quintal das contas é o do mapa, a casinha cabe no canto dela, as juntas do cachorro são
as do Blender, e cada som, figurinha e modelo que o jogo pede existe. As regras em si estão nos *_spec.luau (homeguard, dog_moves, guard_scenes, keeper_acts)."""
import importlib
import json
import math
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
SCREENS = os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts")
SERVER = os.path.join(AVENIDA, "src", "ServerScriptService", "Game")
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import bases  # noqa: E402

RARE = ["Cristal", "Anjo", "Dragao", "Carneiro", "Galaxia"]  # os visuais raros (DogLook.Rigs[6] a [10])
DUMP = """
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
local Config = luau.load(fs.readFile(process.args[1]), { debugName = "Config" })()
local out = { HomeGuards = Config.HomeGuards, Guards = Config.Guards, Sounds = Config.Sounds, Models = Config.Models, House = Config.PlotLook.House, Ui = Config.UI.Guards }
print(serde.encode("json", out))
"""


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    if not os.path.exists(lune):
        pytest.skip("lune não instalado")
    script = tmp_path_factory.mktemp("guardas") / "dump.luau"
    script.write_text(DUMP, encoding="utf-8")
    out = subprocess.run([lune, "run", str(script), os.path.join(SHARED, "Config.luau")], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def models():
    return {m["name"]: m for m in json.loads(read(BLENDER, "out", "models.json"))}


def fixed():
    """As caixas paradas do quintal, como o HomeGuardRules as escreve: { x0, x1, z0, z1 }."""
    block = re.search(r"local FIXED: \{ Box \} = \{\n(.*?)\n\}", read(SHARED, "HomeGuardRules.luau"), re.S).group(1)
    return [[float(v) for v in row.split(",")] for row in re.findall(r"\{ (.*?) \}", block)]


def kennel_corners(k, half):
    c, s = math.cos(math.radians(k["Yaw"])), math.sin(math.radians(k["Yaw"]))
    return [(k["X"] + a * c + b * s, k["Z"] - a * s + b * c) for a in (-half[0], half[0]) for b in (-half[1], half[1])]


def test_the_yard_of_the_rules_is_the_yard_of_the_map():
    boxes = fixed()
    u, w, _ = bases.YARD["table"]
    assert boxes[0] == pytest.approx([u - 4.2, u + 4.2, w - 4.2, w + 4.2])  # a mesa e os banquinhos (o tapete dela ele pisa)
    beds = {tuple(round(v, 2) for v in (x - a / 2, x + a / 2, z - b / 2, z + b / 2)) for x, z, a, b in bases.YARD["beds"]}
    assert {tuple(boxes[1])} == beds
    at = re.search(r"\tAt = \{ X = (-?[\d.]+), Z = (-?[\d.]+) \}", read(SHARED, "TreasureBook.luau"))
    x, z = float(at.group(1)), float(at.group(2))
    assert boxes[2] == pytest.approx([x - 7.3, x + 7.3, z - 4.35, z + 4.35])  # o mostruário dos tesouros
    x, z, a, b = bases.YARD["pads"]["FarmPad"]
    assert abs((boxes[3][0] + boxes[3][1]) / 2 - x) < 1e-6 and abs((boxes[3][2] + boxes[3][3]) / 2 - z) < 1e-6
    assert boxes[3][1] - boxes[3][0] <= a and boxes[3][3] - boxes[3][2] <= b  # as máquinas ficam dentro do piso delas


def test_the_kennel_fits_in_its_corner(game, models):
    dog = game["HomeGuards"]["Dog"]
    k = dog["Kennel"]
    side = bases.MAP["PlotWidth"] / 2
    others = fixed() + [[u - 0.6, u + 0.6, w - 0.6, w + 0.6] for u, w in bases.YARD["lamps"]]
    others += [[-h["W"] / 2, h["W"] / 2, -2 - h["D"], -2] for h in game["House"]]
    rest = (k["X"] - math.sin(math.radians(k["Yaw"])) * k["Rest"], k["Z"] - math.cos(math.radians(k["Yaw"])) * k["Rest"])
    for level in range(6):
        m = models["CasinhaCao%d" % level]
        half = [max(abs(m["min"][i]), abs(m["max"][i])) for i in (0, 2)]
        assert max(half) <= k["Half"] + 0.1, (level, half)  # a caixa que ele contorna cobre o desenho
        assert k["Body"][0] <= 2 * half[0] + 0.1 and k["Body"][2] <= 2 * half[1] + 0.3 and k["Body"][1] <= m["max"][1], level  # nada de parede invisível para fora
        for x, z in kennel_corners(k, half):
            assert abs(x) < side - 1 and z < bases.LINES["front"], (level, x, z)
            assert not any(x0 < x < x1 and z0 < z < z1 for x0, x1, z0, z1 in others), (level, x, z)
        plate = [v for name, v in m["part_centers"].items() if name.startswith("Placa")]
        assert len(plate) == 1 and plate[0][2] < 0, level  # a tábua do nome olha para quem chega
    body = dog["Body"]
    assert not any(x0 - body < rest[0] < x1 + body and z0 - body < rest[1] < z1 + body for x0, x1, z0, z1 in others), rest  # e ele deita no gramado limpo


def test_the_joints_are_the_ones_of_blender():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    assert importlib.import_module("caes_juntas").text() == read(SHARED, "DogLook.luau"), "rode avenida/art/blender/caes_juntas.py"


def test_everything_the_game_asks_for_exists(game, models):
    guards = game["HomeGuards"]
    names = ["Cao" + v["Kind"] for v in guards["Dog"]["Levels"]] + ["CasinhaCao%d" % i for i in range(6)] + ["PanoCalca", "OssoCao", "CaixaPet"]
    for name in names:
        assert name in models and name in game["Models"], name
    for v in guards["Guard"]["Levels"]:
        assert v["Kind"] in game["Guards"], v["Kind"]
    ids = read(SHARED, "AssetIds.luau")
    for icon in ["cao_%d" % i for i in range(1, 6)] + ["cao_osso", "cao_pata", "cao_coracao", "cao_zzz", "cao_bronca"]:
        assert re.search(rf"^\t{icon} = ", ids, re.M) and os.path.exists(os.path.join(AVENIDA, "art", "icons", icon + ".png")), icon
    for i in range(1, 6):  # a linha das figurinhas dos seguranças é conferida no test_guardas_casa: elas podem estar esperando o envio
        assert os.path.exists(os.path.join(AVENIDA, "art", "icons", f"seg_{i}.png")), i


def test_seven_yards_fit_the_phone(game, models):
    """A praça com as sete bases tem 540 mil triângulos (test_leve) e o limite do celular é 600 mil: sobra para sete quintais com o mais pesado de todos."""
    levels = game["HomeGuards"]["Dog"]["Levels"]
    heavy = max(models["Cao" + v["Kind"]]["triangles"] + models["CasinhaCao%d" % i]["triangles"] for i, v in enumerate(levels, 1))
    rare = max(models["Cao" + kind]["triangles"] for kind in RARE) + max(models["CasinhaCao%d" % i]["triangles"] for i in range(6))  # o raro mora em qualquer casinha
    assert 7 * max(heavy, rare) <= 42_000, (heavy, rare)


def test_the_rare_looks_have_everything(game, models):
    """Os cinco visuais raros depois dos cinco níveis: as juntas, o tom do latido e a distância da mordida de cada um, o biscoito e os sons da transformação."""
    kinds = re.findall(r'^\t\tKind = "(\w+)"', read(SHARED, "DogLook.luau"), re.M)
    assert kinds == [v["Kind"] for v in game["HomeGuards"]["Dog"]["Levels"]] + RARE
    show = game["HomeGuards"]["Dog"]["Show"]
    assert len(show["Voice"]) == len(show["Grip"]) == len(set(show["Voice"])) == len(kinds)  # cada um late no seu tom
    assert all(0.6 <= v <= 1.5 for v in show["Voice"]) and all(1.8 <= v <= 2.5 for v in show["Grip"]), show
    for name in ["Cao" + kind for kind in RARE] + ["BiscoitoOuro"]:
        assert name in models, name
    assert {"FeraCroc", "FeraSobe", "FeraNasce"} <= set(game["Sounds"])


@pytest.mark.parametrize("screen", ["HomeDogs", "HomeToss", "HomeKeeper"])
def test_every_sound_has_a_key(game, screen):
    code = read(SCREENS, screen + ".luau")
    said = set(re.findall(r'(?:FX\.Sound\(|say\(\w+, |^\t\{ [\w.\[\] +]+, )"(\w+)"', code, re.M))
    assert said, screen
    for name in said:
        assert name in game["Sounds"], (screen, name)


ASKED = {"HomeDogs": {"Pet"}, "GuardPanel": {"Name", "Look"}}


def test_only_the_server_decides():
    """A tela pede carinho, nome e visual, e mais nada: preço, biscoito, pancada, mordida e quem voa são do servidor."""
    rules, server = read(SHARED, "HomeGuardRules.luau"), read(SERVER, "HomeGuards.luau")
    assert "DamagePlayer" in server and "Remotes" not in rules
    for screen in ("HomeDogs", "HomeToss", "HomeKeeper", "GuardPanel"):
        code = read(SCREENS, screen + ".luau")
        asked = set(re.findall(r'InvokeServer(?:\(|, \w+, )"(\w+)"', code))
        assert asked == ASKED.get(screen, set()), (screen, asked)
        assert "FireServer" not in code, screen


def test_the_winner_stays_until_the_throw(game):
    toss = game["HomeGuards"]["Toss"]
    for v in game["HomeGuards"]["Guard"]["Levels"]:
        assert toss["At"] <= game["Guards"][v["Kind"]]["Gloat"] <= 3
    code = read(SERVER, "Guards.luau")
    # liga ao derrubar e solta na hora; o que estiver no meio (comemorando, bufando, chegando) o settle solta quando ele cai (tests/volta_spec.luau)
    assert code.count('SetAttribute("Gloat", true)') == 1 and code.count('SetAttribute("Gloat", nil)') == 1
    settle = code[code.index("local function settle("):]
    assert '"Gloat"' in settle[:settle.index("\nend\n")] and code.count("settle(guard)") >= 2


def test_nobody_turns_to_the_very_spot_where_he_stands():
    """Virar para um ponto igual ao seu dá um CFrame sem número, e o Roblox joga a peça para fora do mapa: quem vira para alguém passa pelo `turnTo`."""
    code = read(SERVER, "Guards.luau")
    assert code.count("turnTo(root, targetRoot.Position)") == 2
    assert not re.search(r"lookAt\([^\n]*targetRoot", code)
    turn = code[code.index("local function turnTo("):]
    assert "if way.Magnitude > 0.05 then" in turn[:turn.index("\nend\n")]
