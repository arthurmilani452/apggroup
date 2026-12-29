"""
As 15 esteiras dos níveis (art/blender/Esteiras.py, Shared/TreadmillLook, Config.Treadmill.Stages): cada uma com o corpo só dela, no
limite de triângulos, com a lona no mesmo lugar (é onde se pisa), o caminho do corredor livre, a tela visível, as peças que se mexem com o
nome que o TreadmillFX procura, o eixo do que gira igual ao do Config e o corpo que colide dentro do desenho.
"""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import bases  # noqa: E402

COUNT = 15
NAMES = [f"Esteira{n}" for n in range(1, COUNT + 1)]
MOVES = {"Gira", "Sobe", "PiscaA", "PiscaB", "Fogo"}
CONFIG = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
LIVES = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "TreadmillLives.luau"), encoding="utf-8").read()
STRINGS = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Strings.luau"), encoding="utf-8").read()


def rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _numbers(text):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)]


def _belt():
    look = CONFIG[CONFIG.index("\n\tTreadmill = {", CONFIG.index("Config.PlotLook = {")):]
    block = re.search(r"\bBelt = \{([^}]*)\}", look).group(1)
    return {k: float(v) for k, v in re.findall(r"(\w+) = (-?[\d.]+)", block)}


def _bodies():
    block = CONFIG[CONFIG.index("\n\tTreadmill = {"):]
    block = block[block.index("\t\tBodies = {"):]
    block = block[:block.index("\n\t\t}")]
    return [[_numbers(b) for b in re.findall(r"\{([^{}]*)\}", re.sub(r"--.*", "", line))] for line in block.splitlines()[1:] if line.strip()]


def test_fifteen_models_in_the_limit():
    stats = rows()
    for name in NAMES:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Esteiras)"
        assert row["script"] == "Esteiras.py" and row["pivot"] is True, name
        assert row["limit"] == bases.ESTEIRA_TRIS and row["triangles"] <= 7300, (name, row["triangles"])
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 10000, name
    assert f"Esteira{COUNT + 1}" not in stats


def test_each_one_has_its_own_shape():
    """Nenhuma é a outra pintada: as medidas (comprimento, altura, largura) de cada par diferem em pelo menos uma delas em 0,5 stud, e as cores das
    peças quase não se repetem."""
    stats = rows()
    for i, a in enumerate(NAMES):
        for b in NAMES[i + 1:]:
            diff = max(abs(p - q) for p, q in zip(stats[a]["size"], stats[b]["size"]))
            assert diff >= 0.5, (a, b, diff)
            colors = [{p.split("_")[1] for p in stats[n]["parts"] if p != "Pivot"} for n in (a, b)]
            assert len(colors[0] & colors[1]) <= 0.5 * min(len(c) for c in colors), (a, b, colors[0] & colors[1])


def test_moving_parts_and_axis_match_the_config():
    stats = rows()
    axis = {int(k): float(v) for k, v in re.findall(r"\[(\d+)\] = (-?[\d.]+)", re.search(r"\bAxis = \{([^}]*)\}", CONFIG[CONFIG.index("Config.FX = {"):]).group(1))}
    for n, name in enumerate(NAMES, 1):
        labels = {p.split("_")[0] for p in stats[name]["parts"]}
        spin = stats[name].get("spin_axes") or {}
        assert set(spin) <= {"Gira"}, name
        assert ("Gira" in labels) == ("Gira" in spin) == (n in axis), (name, spin, axis.get(n))
        if n in axis:
            assert spin["Gira"]["point"] == pytest.approx([axis[n], 0, 0], abs=1e-3), name
            assert spin["Gira"]["axis"] == pytest.approx([0, 1, 0], abs=1e-6), name
        assert labels & MOVES, f"{name}: nada se mexe"


def test_solid_bodies_follow_the_drawing():
    """O corpo que colide fica dentro do desenho (ninguém bate no ar) e na frente da lona."""
    stats, bodies, belt = rows(), _bodies(), _belt()
    assert len(bodies) == COUNT, len(bodies)
    for name, boxes in zip(NAMES, bodies):
        lo, hi = stats[name]["min"], stats[name]["max"]
        assert boxes, name
        for x0, x1, top, half in boxes:
            assert lo[0] - 0.05 <= x0 < x1 <= belt["X0"], (name, x0, x1, lo[0])
            assert 1.5 <= top <= hi[1] + 0.05 and 1.5 <= half <= hi[2] + 0.1, (name, top, half, hi)


def test_names_in_both_languages():
    for text in (STRINGS[:STRINGS.index("\ten = {")], STRINGS[STRINGS.index("\ten = {"):]):
        names = dict(re.findall(r'TREAD_NAME_(\d+) = "([^"]+)"', text))
        assert set(names) == {str(n) for n in range(1, COUNT + 1)} and len(set(names.values())) == COUNT, names


@pytest.fixture(scope="module")
def drawn():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Esteiras

    return {m.name: m for m in Esteiras.build()}


def test_room_to_run(drawn):
    """A lona de cada uma cobre a lona que se pisa, um tico por cima; o corredor cabe em cima dela: nada do desenho no meio da lona, da
    metade para trás, até a altura de uma pessoa com folga."""
    belt = _belt()
    assert sorted(drawn) == sorted(NAMES)
    for name, m in drawn.items():
        verts = [(g["label"], v.co) for g in m.groups.values() if g["label"] != "Pivot" for v in g["bm"].verts]
        lona = [c for label, c in verts if label == "Lona"]
        assert lona, name
        assert belt["Top"] - 0.02 <= max(c.y for c in lona) <= belt["Top"] + 0.08, (name, max(c.y for c in lona))
        assert min(c.x for c in lona) <= belt["X0"] + 0.6 and max(c.x for c in lona) >= belt["X1"] - 0.6, name
        run = [(label, round(c.x, 2), round(c.y, 2), round(c.z, 2)) for label, c in verts
               if belt["X0"] + 2.6 < c.x < belt["X1"] and abs(c.z) < belt["Half"] - 0.5 and belt["Top"] + 0.12 < c.y < belt["Top"] + 6]
        assert run == [], (name, run[:6])
