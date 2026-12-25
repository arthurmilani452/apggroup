"""Os modelos da Corrida do Camburão (art/blender/Corrida.py): o peso e os rótulos do contrato, o pórtico na medida da rua larga (os pés na calçada, a
pista inteira livre), as faces lisas em que o código escreve a contagem, e as juntas da capivara que a cena anima."""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")

# nome -> (triângulos no jogo, os rótulos que o código procura)
CONTRATO = {
    "PorticoLargada": (6000, {"Painel", "Helice"}),
    "PorticoChegada": (6000, {"Painel", "Helice"}),
    "Podio": (2500, {"Numero"}),
    "CronometroPlaca": (2500, {"Painel", "AsaE", "AsaD", "Botao", "Boca", "Olhos", "PeD"}),
    "CapivaraJuiza": (5000, {"Corpo", "Cabeca", "BracoE", "BracoD", "Bandeira", "Apito", "OrelhaE", "OrelhaD", "PeE", "PeD"}),
}
PORTICOS = ("PorticoLargada", "PorticoChegada")
# a rua larga (frentes/rua.md): a calçada vai de 24,9 a 34,95 do meio da pista; metade dela tem de sobrar para quem anda
CALCADA = (24.9, 34.95)


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_MESH = {}


def _script():
    pytest.importorskip("bpy")
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    import Corrida

    return Corrida


def _mesh(name):
    """O modelo como desenhado: rótulo -> os pontos dele, no frame do modelo."""
    corrida = _script()
    if not _MESH:
        for m in corrida.build():
            rows = _MESH.setdefault(m.name, {})
            for g in m.groups.values():
                rows.setdefault(g["label"], []).extend(tuple(v.co) for v in g["bm"].verts)
    return _MESH[name]


def _box(pts):
    return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


@pytest.mark.parametrize("name", CONTRATO)
def test_models_follow_the_contract(name):
    limit, labels = CONTRATO[name]
    row = _rows()[name]
    assert row["script"] == "Corrida.py" and row["triangles"] <= limit, (name, row["triangles"])
    assert row["pivot"] is True or "attach" in row, name
    assert labels <= {p.split("_")[0] for p in row["parts"]}, (name, labels - {p.split("_")[0] for p in row["parts"]})
    assert os.path.exists(os.path.join(BLENDER, "out", name + ".fbx")), name
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        assert re.search(rf"^\t{name} = \d+,", f.read(), re.M), f"{name} falta no Config.Models"


def test_every_model_of_the_script_is_in_the_contract():
    assert {r["name"] for r in _rows().values() if r["script"] == "Corrida.py"} == set(CONTRATO)


@pytest.mark.parametrize("name", PORTICOS)
def test_the_arch_leaves_the_road_and_the_walkway_free(name):
    """Embaixo do pórtico passa todo mundo: nada abaixo de 15 studs em cima da pista e do meio-fio; o pé inteiro fica na calçada e deixa 5 studs dela livres."""
    pts = [p for label, ps in _mesh(name).items() if label != "Pivot" for p in ps]
    low = [p for p in pts if p[1] < 15 and abs(p[0]) < CALCADA[0] - 0.05]
    assert not low, (name, min(abs(p[0]) for p in low))
    assert CALCADA[1] - max(abs(p[0]) for p in pts) >= 5, name


@pytest.mark.parametrize("name,size", [("PorticoLargada", (14, 4)), ("PorticoChegada", (14, 4)), ("CronometroPlaca", (4.5, 2))])
def test_the_panel_is_one_flat_face_on_both_sides(name, size):
    """O código escreve a contagem no Painel: uma caixa lisa (12 triângulos), de frente para -Z e para +Z, e nada do modelo na frente dela."""
    mesh = _mesh(name)
    lo, hi = _box(mesh["Painel"])
    assert len(mesh["Painel"]) == 8 and hi[0] - lo[0] >= size[0] - 1e-3 and hi[1] - lo[1] >= size[1] - 1e-3, (name, lo, hi)
    assert abs(lo[0] + hi[0]) < 1e-3 and abs(lo[2] + hi[2]) < 1e-3, (name, lo, hi)
    for label, pts in mesh.items():
        for x, y, z in pts:
            ahead = abs(z) > hi[2] + 0.02 and lo[0] + 0.02 < x < hi[0] - 0.02 and lo[1] + 0.02 < y < hi[1] - 0.02
            assert label == "Painel" or not ahead, (name, label, round(x, 2), round(y, 2), round(z, 2))


def test_the_plaza_clock_fits_the_sidewalk():
    """Fica na calçada o dia inteiro: até 6 studs de largura com as asas (também batendo), de pé no chão, uns 7 de altura."""
    mesh = _mesh("CronometroPlaca")
    lo, hi = _box([p for label, ps in mesh.items() if label != "Pivot" for p in ps])
    assert hi[0] - lo[0] <= 6 and abs(lo[1]) < 0.02 and 6.5 <= hi[1] <= 8, (lo, hi)


def test_capybara_joints_and_poses():
    """As juntas do models.json são as da tabela JUNTAS; as poses só citam peças que existem; ela tem uns 5,5 studs."""
    corrida = _script()
    row, mesh = _rows()["CapivaraJuiza"], _mesh("CapivaraJuiza")
    for label, (parent, point) in corrida.JUNTAS.items():
        assert label in mesh and (parent is None or parent in corrida.JUNTAS), label
        if label != "Corpo":
            assert row["spin_axes"][label]["point"] == pytest.approx(list(point), abs=1e-3), label
    assert {"esperando", "tres", "dois", "um", "ja", "comemorando"} <= set(corrida.POSES)
    for pose in corrida.POSES.values():
        assert set(pose) <= set(corrida.JUNTAS) | {"Sobe"}
    lo, hi = _box([p for label, ps in mesh.items() if label not in ("Pivot", "Bandeira") for p in ps])
    assert abs(lo[1]) < 0.03 and 5.2 <= hi[1] <= 6, (lo, hi)


def test_podium_steps():
    """O lugar de cada campeão (PODIO) é o tampo de verdade do degrau dele, o 1 no meio e mais alto."""
    corrida = _script()
    tops = _mesh("Podio")["Tampo"]
    for place, (x, y, z) in corrida.PODIO.items():
        near = [p[1] for p in tops if abs(p[0] - x) < 1.0 and abs(p[2] - z) < 1.0]
        assert near and max(near) == pytest.approx(y, abs=0.1), place
    assert corrida.PODIO[1][1] > corrida.PODIO[2][1] > corrida.PODIO[3][1]
