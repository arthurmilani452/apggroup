"""
As esteiras refeitas (art/blender/EsteirasNovas.py, 2 e 3: EsteiraNova<n>, a mesma ideia da Esteira<n> com outro acabamento): cabem no palco redondo da
frente da base, no limite de triângulos (também de longe), com a lona no mesmo lugar, o caminho de quem corre livre, a tela visível, e cada
peça que mexe com o nome, o ponto e o eixo do Shared/TreadmillLives.New. Modelo sem número no Config.Models não entra no jogo: fica a de sempre.
"""
import json
import math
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
from test_esteiras import CONFIG, LIVES, MOVES, _belt, _numbers, rows  # noqa: E402

STAGE = (-2.5, 9.5)  # o palco: o meio em x e até onde o desenho vai, em volta dele
FRONT = 11.7  # a cara (o lado -X, virado para o meio da praça): até onde ela vai, da origem
SCRIPTS = {"EsteirasNovas.py", "EsteirasNovas2.py", "EsteirasNovas3.py"}
DONE = [int(n) for n in re.findall(r"^\tEsteiraNova(\d+) = \d+,", CONFIG, re.M)]
NAMES = [f"EsteiraNova{n}" for n in DONE]


def _new():
    """{ n: { rótulo: (ponto, eixo) } } do Shared/TreadmillLives.New."""
    block = LIVES[LIVES.index("TreadmillLives.New = {"):]
    block = block[:block.index("\n}\n")]
    out = {}
    for n, text in re.findall(r"^\t\[(\d+)\] = \{\n(.*?)^\t\},$", block, re.M | re.S):
        movers = text[text.index("Movers = {"):text.index("Puffs = {")]
        out[int(n)] = {label: (_numbers(at), _numbers(axis)) for label, at, axis in re.findall(r"^\t\t\t(\w+) = \{ At = \{([^}]*)\}, Axis = \{([^}]*)\}", movers, re.M)}
    return out


def _bodies():
    block = CONFIG[CONFIG.index("\t\tNewBodies = {"):]
    block = block[:block.index("\n\t\t}")]
    return {int(n): [_numbers(b) for b in re.findall(r"\{([^{}]*)\}", line)] for n, line in re.findall(r"^\t\t\t\[(\d+)\] = \{(.*)\},", block, re.M)}


def test_every_one_is_built_and_light():
    stats = rows()
    assert DONE and sorted(n for n in stats if n.startswith("EsteiraNova")) == sorted(NAMES)
    for name in NAMES:
        row = stats[name]
        assert row["script"] in SCRIPTS and row["pivot"] is True, name
        assert row["triangles"] <= bases.ESTEIRA_TRIS, (name, row["triangles"])
        assert row["triangles"] - row["near"] <= bases.LONGE_TRIS, (name, row["triangles"], row["near"])
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 10000, name


def test_better_finished_than_the_old_ones():
    """O capricho em números: mais cores e materiais, e mais peças que mexem que a de hoje."""
    stats, new = rows(), _new()
    for n in DONE:
        old, name = stats[f"Esteira{n}"]["parts"], f"EsteiraNova{n}"
        moving = {p.split("_")[0] for p in stats[name]["parts"]} & (set(new[n]) | MOVES)
        assert len(stats[name]["parts"]) >= 1.3 * len(old), (name, len(stats[name]["parts"]), len(old))
        assert len(moving) >= 5 and len(moving) > len({p.split("_")[0] for p in old} & MOVES), (name, moving)


def test_moving_parts_match_the_config():
    stats, new = rows(), _new()
    assert sorted(new) == sorted(_bodies()) == sorted(DONE)
    for n, name in zip(DONE, NAMES):
        labels = {p.split("_")[0] for p in stats[name]["parts"]}
        spin = stats[name].get("spin_axes") or {}
        assert set(new[n]) <= labels, (name, set(new[n]) - labels)
        assert set(spin) <= set(new[n]), (name, "peça que mexe sem jeito no Config", set(spin) - set(new[n]))
        for label, (at, axis) in new[n].items():
            if label in spin:
                assert spin[label]["point"] == pytest.approx(at, abs=0.01), (name, label, spin[label]["point"], at)
                assert spin[label]["axis"] == pytest.approx(axis, abs=1e-6), (name, label)
            else:
                assert label in MOVES, (name, label)


def test_solid_bodies_follow_the_drawing():
    stats, bodies, belt = rows(), _bodies(), _belt()
    for n, name in zip(DONE, NAMES):
        lo, hi = stats[name]["min"], stats[name]["max"]
        for x0, x1, top, half in bodies[n]:
            assert lo[0] - 0.05 <= x0 < x1 <= belt["X0"], (name, x0, x1, lo[0])
            assert 1.5 <= top <= hi[1] + 0.05 and 1.5 <= half <= hi[2] + 0.1, (name, top, half, hi)


@pytest.fixture(scope="module")
def drawn():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import EsteirasNovas
    import EsteirasNovas2
    import EsteirasNovas3

    return {m.name: m for m in EsteirasNovas.build() + EsteirasNovas2.build() + EsteirasNovas3.build()}


def test_fits_the_round_stage(drawn):
    assert sorted(drawn) == sorted(NAMES)
    for name, m in drawn.items():
        far = max((math.hypot(v.co.x - STAGE[0], v.co.z), g["label"]) for g in m.groups.values() if g["label"] != "Pivot" for v in g["bm"].verts)
        assert far[0] <= STAGE[1] + 0.05, (name, far)
        front = max((math.hypot(v.co.x, v.co.z), g["label"]) for g in m.groups.values() if g["label"] != "Pivot" for v in g["bm"].verts if v.co.x < -5)
        assert front[0] <= FRONT, (name, front)


def test_room_to_run(drawn):
    """A lona cobre a lona que se pisa, um tico por cima; nada do desenho no meio dela, da metade para trás, até a altura de uma pessoa com folga."""
    belt = _belt()
    for name, m in drawn.items():
        verts = [(g["label"], v.co) for g in m.groups.values() if g["label"] != "Pivot" for v in g["bm"].verts]
        lona = [c for label, c in verts if label == "Lona" and abs(c.z) <= belt["Half"]]
        assert lona, name
        assert belt["Top"] - 0.02 <= max(c.y for c in lona) <= belt["Top"] + 0.08, (name, max(c.y for c in lona))
        assert min(c.x for c in lona) <= belt["X0"] + 0.6 and max(c.x for c in lona) >= belt["X1"] - 0.6, name
        run = [(label, round(c.x, 2), round(c.y, 2), round(c.z, 2)) for label, c in verts
               if belt["X0"] + 2.6 < c.x < belt["X1"] and abs(c.z) < belt["Half"] - 0.5 and belt["Top"] + 0.12 < c.y < belt["Top"] + 6]
        assert run == [], (name, run[:6])
