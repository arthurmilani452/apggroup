"""O Natal no celular: com o evento ligado, a pior vista do mapa continua dentro do teto de triângulos (o do test_builder), somando a
árvore, os enfeites da Config.Natal.Scene, o Ladrão Noel e o gorro de cada bichinho ao que o mapa já tem. O chafariz e a estátua saem."""
import json
import math
import re

import test_builder as tb
from test_builder import _workspace

CHRISTMAS_CAP = 30000  # o Natal inteiro na praça, com a árvore (13.000) e sem descontar o chafariz e a estátua


def _scene():
    text = tb._config()
    natal = re.search(r"^Config\.Natal = \{(.*?)^\}", text, re.S | re.M).group(1)
    scene = [(name, float(x), float(z)) for name, x, z in re.findall(r'\{ "(\w+)", (-?[\d.]+), -?[\d.]+, (-?[\d.]+), -?[\d.]+, [\d.]+ \}', natal)]
    giver = re.search(r"GiverAt = \{ (-?[\d.]+), -?[\d.]+, (-?[\d.]+) \}", natal)
    assert len(scene) == 24, len(scene)  # 8 varais, 14 bengalas e 2 bonecos de neve
    return [("ArvoreNatal", 0.0, 0.0), ("LadraoNoel", float(giver.group(1)), float(giver.group(2))), *scene]


def test_christmas_fits_the_phone(tmp_path):
    ws = _workspace(tmp_path)
    stats = {name: row["triangles"] for name, row in tb._models_json().items()}
    today = tb._budget_numbers(ws)
    scene = _scene()
    extra = sum(stats[name] for name, _, _ in scene)
    assert extra <= CHRISTMAS_CAP, (extra, {name: stats[name] for name, _, _ in scene})
    # os gorros: um por bichinho que a tela põe (os pombos, os caranguejos e os bichos dos pedestres), todos na mesma vista
    text = tb._config()
    block = re.search(r"^Config\.Critters = \{(.*?)\n\}", text, re.S | re.M).group(1)
    per = {"Pombos": int(re.search(r"\bPerFlock = (\d+)", block).group(1)), "outros": int(re.search(r"\bPerArea = (\d+)", block).group(1))}
    walkers = int(re.search(r"^Config\.Pedestrians = \{ PerPlayer = (\d+)", text, re.M).group(1))
    every = int(re.search(r"\bPets = \{ Every = (\d+)", block).group(1))
    hats = sum(per.get(name, per["outros"]) for _, name, *_ in tb._critter_spots(ws)) + walkers // every
    far = max(math.hypot(x, z) for _, x, z in scene)
    gone = stats["Chafariz"] + stats["EstatuaMascote"]
    near = [n for n, (_, x, z) in today["pior por zona"].items() if math.hypot(x, z) <= tb.VIEW_RADIUS + far]
    assert near
    for zone, (tris, x, z) in today["pior por zona"].items():
        christmas = tris + hats * stats["GorroNatal"] + (extra - gone if zone in near else 0)
        assert christmas <= tb.VIEW_CAP, (zone, christmas, x, z)
    print(json.dumps({"natal na praça": extra, "gorros": hats, "pior hoje": today["pior"][0]}))
