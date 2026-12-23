"""O helicóptero da cena de abertura (art/blender/Helicoptero.py): as medidas que a cena usa são as do modelo, e a cena passa sem ele."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
OUT = os.path.join(AVENIDA, "art", "blender", "out")
CONFIG = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
SCENE = CONFIG.split("Config.Opening = {", 1)[1].split("\n}\n", 1)[0]
AXIS = {"x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]}


def row():
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        return next(r for r in json.load(f) if r["name"] == "Helicoptero")


def numbers(text):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)]


def test_model_is_ready_to_send():
    heli = row()
    assert heli["script"] == "Helicoptero.py" and heli["pivot"] is True
    assert heli["drawn"] <= heli["limit"] <= 8000 and heli["triangles"] <= 7500  # uma cópia, por três segundos, na tela de um jogador
    assert os.path.getsize(os.path.join(OUT, "Helicoptero.fbx")) > 50000
    assert {"Giroflex_FF2828", "Giroflex_285AFF"} <= set(heli["parts"])  # as duas luzes que a cena pisca
    assert abs(heli["min"][1]) < 0.1 and heli["max"][2] < -heli["min"][2]  # os esquis no chão, e a cauda comprida atrás (a frente é +Z)


def test_scene_uses_the_points_of_the_model():
    heli = row()
    spins = re.findall(r'\{ "(Rotor\w*)", \{([^}]*)\}, "([xyz])", [\d.]+ \}', SCENE)
    assert {name for name, _, _ in spins} == set(heli["spin_axes"]) == {"Rotor", "RotorCauda"}
    for name, point, axis in spins:
        assert numbers(point) == heli["spin_axes"][name]["point"] and AXIS[axis] == heli["spin_axes"][name]["axis"], name
        assert any(p.startswith(name + "_") for p in heli["parts"])
    lamp = numbers(re.search(r'Beam = \{ Who = "Helicoptero", At = \{([^}]*)\}', SCENE).group(1))
    lens = heli["part_centers"]["Lente_FFF3C8_Neon"]
    assert max(abs(a - b) for a, b in zip(lamp, lens)) < 0.2, (lamp, lens)


def test_scene_works_without_the_model():
    """Sem o ID (o modelo ainda não foi enviado), o quadro só fica sem ele: nada de número inventado no Config.Models."""
    line = next(ln for ln in SCENE.split("\n") if 'Model = "Helicoptero"' in ln)
    assert "Optional = true" in line
    sent = re.search(r"^\tHelicoptero = (\d+),", CONFIG, flags=re.M)
    assert sent is None or int(sent.group(1)) > 10 ** 9
