"""O helicóptero (art/blender/Helicoptero.py): saiu da cena de abertura, que ficou curta, e voa na chuva de dinheiro (Config.Clima)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
OUT = os.path.join(AVENIDA, "art", "blender", "out")
CONFIG = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()


def row():
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        return next(r for r in json.load(f) if r["name"] == "Helicoptero")


def test_model_is_ready_to_send():
    heli = row()
    assert heli["script"] == "Helicoptero.py" and heli["pivot"] is True
    assert heli["drawn"] <= heli["limit"] <= 8000 and heli["triangles"] <= 7500  # uma cópia, por três segundos, na tela de um jogador
    assert os.path.getsize(os.path.join(OUT, "Helicoptero.fbx")) > 50000
    assert {"Giroflex_FF2828", "Giroflex_285AFF"} <= set(heli["parts"])  # as duas luzes que a cena pisca
    assert abs(heli["min"][1]) < 0.1 and heli["max"][2] < -heli["min"][2]  # os esquis no chão, e a cauda comprida atrás (a frente é +Z)


def test_it_is_in_the_game():
    assert re.search(r"^\tHelicoptero = \d{6,},", CONFIG, flags=re.M) and 'Model = "Helicoptero"' in CONFIG.split("Config.Opening = {", 1)[1].split("\n}\n", 1)[1]
