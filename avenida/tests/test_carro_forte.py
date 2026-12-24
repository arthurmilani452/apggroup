"""O carro-forte (Config.Armored; Shared/ArmoredRules, Game/Armored, StarterPlayerScripts/ArmoredTruck; modelo em art/blender/CarroForte.py):
o que a tela mexe tem de existir no modelo, com os eixos e as dobradiças no mesmo lugar; o que aparece de cada vez tem peso certo; e o
caminho dele, do portão das NOVAS ZONAS até a vaga da praça e de volta, não passa por dentro de nada sólido do mapa.

As regras (relógio, vida, prêmio, freio) são testadas no armored_spec.luau e, no servidor do Roblox, no tools/smoke/forte_check.py."""
import importlib
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
BLENDER = os.path.join(HERE, "..", "art", "blender")
sys.path.insert(0, HERE)
sys.path.insert(0, BLENDER)

from test_builder import _attrs, _corners, _flag, _name, _walk, _workspace  # noqa: E402


def _read(*path):
    with open(os.path.join(SRC, *path), encoding="utf-8") as f:
        return f.read()


CONFIG = _read("ReplicatedStorage", "Shared", "Config.luau")
CLIENT = _read("StarterPlayer", "StarterPlayerScripts", "ArmoredTruck.luau")
ARMORED = re.search(r"^Config\.Armored = \{(.*?)^\}", CONFIG, re.S | re.M).group(1)
LOOK = re.search(r"^Config\.Armored\.Look = \{(.*?)^\}", CONFIG, re.S | re.M).group(1)


def _num(block, key):
    return float(re.search(rf"\b{key} = (-?[\d.]+)", block).group(1))


def _table(block, key):
    return re.search(rf"\b{key} = \{{ ([^}}]*) \}}", block).group(1)


def _row():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return next(m for m in json.load(f) if m["name"] == "CarroForte")


def _labels():
    return {p.split("_")[0] for p in _row()["parts"]}


def test_axles_and_hinges_are_the_models():
    """A tela gira a roda e abre a porta nos pontos do Config: são os do modelo (models.json)."""
    axes = _row()["spin_axes"]
    wheel, axles = _num(LOOK, "Wheel"), _table(LOOK, "Axles")
    for label in ("RodaF", "RodaT"):
        assert axes[label] == {"point": [0.0, wheel, _num(axles, label)], "axis": [1.0, 0.0, 0.0]}, label
    x, y, z = (float(v) for v in _table(LOOK, "Hinge").split(","))
    assert axes["PortaE"]["point"] == [-x, y, z] and axes["PortaD"]["point"] == [x, y, z]


def test_every_moving_part_exists():
    """Tudo o que a tela mexe, mostra ou esconde pelo nome existe no modelo; e o caminhão de peças (enquanto o modelo não tem ID)
    usa os mesmos nomes."""
    moved = set(re.findall(r"\bF\.(\w+) =", CLIENT)) | set(re.findall(r'\blabel == "(\w+)"', CLIENT)) | {"RodaF", "RodaT", "Luz"}
    moved -= {"Pastel"}  # o pastel é outro modelo (ItemPastelGigante)
    assert {"CaoCabeca", "Santo", "Buzina", "PlacaE", "Queixo", "Bandeira", "Dente", "Galo", "PortaE"} <= moved
    labels = _labels()
    assert moved <= labels, moved - labels
    assert {f"Lata{i}" for i in range(4)} <= labels, "a lataria inteira e os três amassados"
    blocks = set(re.findall(r'\{ "(\w+)", \{', re.search(r"local BLOCKS.*?= \{(.*?)^\}", CLIENT, re.S | re.M).group(1)))
    assert blocks <= labels, blocks - labels
    assert {"Lata0", "RodaF", "RodaT", "PortaE", "PortaD"} <= blocks


def test_model_fits_the_box_people_hit():
    """A caixa onde se bate (Config.Armored.Size) é a do carro: nem apanha no ar, nem tem lata do lado de fora."""
    size, row = _table(ARMORED, "Size"), _row()
    assert abs(_num(size, "Long") - row["size"][2]) < 1.2 and abs(_num(size, "High") - row["max"][1]) < 0.6
    assert abs(_num(size, "Wide") - 2 * row["max"][0]) < 0.8, "(o retrovisor da esquerda e a bandeira ficam para fora)"
    assert row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0] and -0.06 <= row["min"][1] <= 0


def test_weight_of_what_is_on_screen():
    """As quatro latarias ficam no mesmo arquivo, mas só uma aparece: o peso que importa é o do que se vê de cada vez."""
    pytest.importorskip("bpy")
    truck = importlib.import_module("CarroForte")
    row = _row()
    assert row["triangles"] <= row["drawn"] <= row["limit"] == truck.LIMIT
    for stage in (0, 3):
        m = truck.build((stage,))
        hidden = {"Bandeira"} | ({"Dente"} if stage else {"Roxo", "Curativo", "Galo"})
        for key in [k for k, g in m.groups.items() if g["labels"] <= hidden]:
            del m.groups[key]
        objects = m.realize()
        m.lighten(objects)
        seen = sum(len(o.data.polygons) for o in objects)
        assert seen <= 7300, f"amassado {stage}: {seen} triângulos de uma vez"


def _road():
    """O caminho do ArmoredRules.At, na ida, na meia-volta e na volta: (x, z, para onde aponta) a cada 2 studs."""
    path = _table(ARMORED, "Path")
    p = {k: _num(path, k) for k in ("Gate", "Clear", "Merge", "Lane", "Mouth", "Bay", "BayZ", "Park", "Turn")}

    def smooth(k):
        k = min(max(k, 0), 1)
        return k * k * (3 - 2 * k)

    line = []
    x = p["Clear"]
    while x >= p["Park"]:
        lane = -p["Lane"] * smooth((p["Clear"] - x) / (p["Clear"] - p["Merge"]))
        line.append((x, lane - (p["BayZ"] - p["Lane"]) * smooth((p["Mouth"] - x) / (p["Mouth"] - p["Bay"]))))
        x -= 2
    for i in range(13):
        a = math.pi * i / 12
        line.append((p["Park"] - p["Turn"] * math.sin(a), -p["BayZ"] + p["Turn"] * (1 - math.cos(a))))
    x, back = p["Park"], p["Turn"] * 2 - p["BayZ"]
    while x <= p["Clear"]:
        line.append((x, back * (1 - smooth((x - p["Merge"]) / (p["Clear"] - p["Merge"])))))
        x += 2
    return [(*a, math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(line, line[1:])]


def test_nothing_solid_on_the_way(tmp_path):
    """Do portão à vaga, na meia-volta e na volta, a caixa dele não encosta em nada sólido do mapa (o tapume do portão enrola na tela;
    os carros do trânsito e a viatura são da tela e do servidor, conferidos no forte_check)."""
    size = _table(ARMORED, "Size")
    long, wide, high = _num(size, "Long") / 2, _num(size, "Wide") / 2, _num(size, "High")
    road = _road()
    grid = {}
    for item in _walk(_workspace(tmp_path)):
        if item.get("class") not in ("Part", "MeshPart", "WedgePart", "CornerWedgePart") or not _flag(item, "CanCollide"):
            continue
        pts = _corners(item)
        low, top = min(q[1] for q in pts), max(q[1] for q in pts)
        if top < 0.8 or low > high:
            continue  # o asfalto, a guia e o que passa por cima dele
        box = (min(q[0] for q in pts), max(q[0] for q in pts), min(q[2] for q in pts), max(q[2] for q in pts))
        if box[3] < -16 or box[2] > 16:
            continue  # fora da rua e da praça
        for cell in range(int(box[0] // 20), int(box[1] // 20) + 1):
            grid.setdefault(cell, []).append((box, _name(item)))
    assert grid, "não achou nada sólido perto da rua: o teste está lendo o mapa errado"
    hits = set()
    for x, z, a in road:
        ca, sa = math.cos(a), math.sin(a)
        for cell in range(int((x - 9) // 20), int((x + 9) // 20) + 1):
            for box, name in grid.get(cell, []):
                # o ponto da caixa do mapa mais perto do meio dele, visto do carro
                dx, dz = min(max(x, box[0]), box[1]) - x, min(max(z, box[2]), box[3]) - z
                if abs(dx * ca + dz * sa) < long and abs(dz * ca - dx * sa) < wide:
                    hits.add((name, round(box[0]), round(box[2])))
    assert not hits, sorted(hits)[:8]


def test_the_schedule_and_the_prize_the_owner_saw():
    """O que foi combinado com o dono: de 10 em 10 minutos, uma viagem de roubo, pago como roubo (o dinheiro 2x vale), sem marca de verdade."""
    assert _num(ARMORED, "Every") == 600 and 60 <= _num(ARMORED, "Stay") <= 75
    assert _num(ARMORED, "Warn") == 30 and _num(ARMORED, "Counter") == 60
    prize = _table(ARMORED, "Prize")
    assert _num(prize, "Trips") == 1 and _num(prize, "Least") == 120 and _num(prize, "Top") == 0.2
    server = _read("ServerScriptService", "Game", "Armored.luau")
    assert 'Kind = "Rob"' in server and "Money" not in server.replace("shop.Money", ""), "o prêmio só sai pelas notas (Game/NoteRain)"
    assert "Bonus" in _read("ServerScriptService", "Game", "NoteRain.luau")
