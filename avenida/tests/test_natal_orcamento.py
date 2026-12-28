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
    assert len(scene) == 2, len(scene)  # os 2 bonecos de neve: o dono mandou tirar os varais e as bengalas (27/12)
    return [("ArvoreNatal", 0.0, 0.0), ("LadraoNoel", float(giver.group(1)), float(giver.group(2))), *scene]


def _christmas(ws, stats):
    """(o que a praça ganha, os gorros, até onde os enfeites chegam)."""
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
    return extra - stats["Chafariz"] - stats["EstatuaMascote"], hats, max(math.hypot(x, z) for _, x, z in scene)


def test_christmas_fits_the_phone(tmp_path):
    ws = _workspace(tmp_path)
    stats = {name: row["triangles"] for name, row in tb._models_json().items()}
    today = tb._budget_numbers(ws)
    plaza, hats, far = _christmas(ws, stats)
    near = [n for n, (_, x, z) in today["pior por zona"].items() if math.hypot(x, z) <= tb.VIEW_RADIUS + far]
    assert near
    for zone, (tris, x, z) in today["pior por zona"].items():
        christmas = tris + hats * stats["GorroNatal"] + (plaza if zone in near else 0)
        assert christmas <= tb.VIEW_CAP, (zone, christmas, x, z)
    print(json.dumps({"natal na praça": plaza, "gorros": hats, "pior hoje": today["pior"][0]}))


def test_christmas_and_the_big_ones_fit_the_phone_too(tmp_path):
    """O Delegado Robô (com o buraco, a rachadura e as rosquinhas) e o carro-forte, que nunca vêm juntos, na mesma vista do Natal: enquanto
    um deles está na rua o miúdo de longe some mais perto (ModelCull.Crowd), e a conta continua no teto."""
    ws = _workspace(tmp_path)
    stats = {name: row["triangles"] for name, row in tb._models_json().items()}
    busy = tb._budget_numbers(ws, crowd=True)
    plaza, hats, far = _christmas(ws, stats)
    robot = re.search(r"^Config\.Robo = \{(.*?)^\}", tb._config(), re.S | re.M).group(1)
    at = float(re.search(r"\bAt = \{ (\d+), 0 \}", robot).group(1))
    donuts = int(re.search(r"\bDonut = \{.*?\bCount = (\d+)", robot).group(1)) * 2  # as que caem e as da vez passada, ainda deitadas
    boss = stats["DelegadoRobo"] + stats["BuracoPe"] + stats["Rachadura"] + donuts * stats["Rosquinha"]
    for zone, (tris, x, z) in busy["pior por zona"].items():
        christmas = tris + hats * stats["GorroNatal"] + (plaza if math.hypot(x, z) <= tb.VIEW_RADIUS + far else 0)
        robo = boss if math.hypot(x - at, z) <= tb.VIEW_RADIUS else 0  # o carro-forte passa por toda a avenida
        assert christmas + max(robo, stats["CarroForte"]) <= tb.VIEW_CAP, (zone, christmas, robo, stats["CarroForte"], x, z)
    assert tb._budget_numbers(ws)["pior"][0] - busy["pior"][0] >= 13000  # o que o miúdo devolve (com a praça limpa, em 25/12, sobrou menos miúdo)
