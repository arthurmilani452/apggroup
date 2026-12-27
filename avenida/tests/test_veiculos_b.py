"""A outra metade dos veículos da corrida (art/blender/VeiculosB.py): o peso, as juntas e os pontos do corpo, o Shared/RideShapesB.luau em dia com o desenho, as
faces para fora, nada furando o chão e a roda sem quina. O jeito de andar é do rides_moves_b_spec.luau, que usa os mesmos pontos."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")

# nome -> (triângulos, peças, as juntas que o movimento procura, os pontos do corpo)
CONTRATO = {
    "VeicRolima": (2500, 24, {"Eixo", "RodaF", "RodaT", "CordaD", "CordaE", "Freio", "Haste", "Bandeira", "BandeiraP", "CataVento", "Porco"},
                   {"PeD", "PeE", "MaoD", "MaoE", "Alavanca", "Assento"}),
    "VeicCarrinho": (2500, 24, {"RodaT", "GarfoD", "GarfoE", "RodaD", "RodaE", "Extintor", "Melancia", "Panela", "Compras"},
                     {"PeD", "PeE", "MaoD", "MaoE", "Jato"}),
    "VeicCapivara": (4000, 24, {"Cabeca", "Orelhas", "Oculos", "Tangerina", "Redeas", "Fita", "PernaFD", "PataFD", "PernaTD", "PataTD", "PernaFE", "PataFE", "PernaTE", "PataTE"},
                     {"PeD", "PeE", "MaoD", "MaoE", "Assento"}),
}


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def _rows():
    return {row["name"]: row for row in json.loads(_read(BLENDER, "out", "models.json"))}


_BUILT = {}


def _script():
    pytest.importorskip("bpy")
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    import VeiculosB

    if not _BUILT:
        _BUILT.update({"Veic" + nome: faz() for nome, faz in VeiculosB.MODELOS})
    return VeiculosB


@pytest.mark.parametrize("name", CONTRATO)
def test_ride_models_follow_the_contract(name):
    limit, parts, joints, _ = CONTRATO[name]
    row = _rows()[name]
    assert row["script"] == "VeiculosB.py" and row["pivot"] is True
    assert row["triangles"] <= limit and row["limit"] <= limit, row["triangles"]
    assert len(row["parts"]) <= parts, len(row["parts"])
    labels = {p.split("_")[0] for p in row["parts"]}
    assert joints <= labels, joints - labels
    assert os.path.exists(os.path.join(BLENDER, "out", name + ".fbx"))
    assert re.search(rf"^\t{name} = \d+,", _read(SHARED, "Config.luau"), re.M), f"{name} falta no Config.Models"


def test_shapes_file_is_what_the_drawing_says():
    """As juntas e os pontos que o jogo usa são os do desenho de agora: mexeu no VeiculosB.py, rode o build_all.py VeiculosB."""
    veiculos = _script()
    assert _read(SHARED, "RideShapesB.luau") == veiculos.texto()


@pytest.mark.parametrize("name", CONTRATO)
def test_joints_and_points_exist_in_the_drawing(name):
    _script()
    import Veiculos

    _, _, joints, points = CONTRATO[name]
    assert joints <= set(Veiculos.JUNTAS[name]) and points <= set(Veiculos.PONTOS[name])
    seen = set()
    for label, (_, parent) in Veiculos.JUNTAS[name].items():
        assert parent is None or parent in seen, f"{label}: o pai vem antes"
        seen.add(label)
    drawn = {g["label"] for g in _BUILT[name].groups.values()}
    assert set(Veiculos.JUNTAS[name]) <= drawn, "junta sem peça"
    assert len(Veiculos.RESERVA[name]) >= 6, "sem o modelo enviado, a silhueta aparece em bolas"


@pytest.mark.parametrize("name", CONTRATO)
def test_ride_shells_face_out_and_stay_above_the_ground(name):
    _script()
    low = 0.0
    for g in _BUILT[name].groups.values():
        bm = g["bm"]
        bm.faces.ensure_lookup_table()
        todo = set(bm.faces)
        while todo:
            island, queue = [], [todo.pop()]
            while queue:
                f = queue.pop()
                island.append(f)
                for e in f.edges:
                    for other in e.link_faces:
                        if other in todo:
                            todo.discard(other)
                            queue.append(other)
            if all(len(e.link_faces) == 2 for f in island for e in f.edges):
                vol = sum(f.verts[0].co.dot(f.verts[k].co.cross(f.verts[k + 1].co)) for f in island for k in range(1, len(f.verts) - 1))
                assert vol > 0, f"{g['label']}: peça virada do avesso"
        low = min([low] + [v.co.y for v in bm.verts])
    assert low >= -0.06, low


@pytest.mark.parametrize("name, wheels", [("VeicRolima", ("RodaF", "RodaT")), ("VeicCarrinho", ("RodaT", "RodaD", "RodaE"))])
def test_wheels_have_no_corners(name, wheels):
    """O dono quer tudo redondo, sem quina na roda: 20 lados ou mais na beirada de fora."""
    _script()
    import Veiculos

    for label in wheels:
        _, y, z = Veiculos.JUNTAS[name][label][0]
        rim = [(math.hypot(v.co.y - y, v.co.z - z), math.atan2(v.co.z - z, v.co.y - y)) for g in _BUILT[name].groups.values() if g["label"] == label for v in g["bm"].verts]
        edge = max(r for r, _ in rim)
        sides = {round(math.degrees(a)) % 360 for r, a in rim if r > edge - 0.005}
        assert len(sides) >= 20, f"{label}: {len(sides)} lados"
