"""O skate vivo (Task 112): a prancha das contas (SkateRules) é a do modelo do Blender, e o SkateMoves é o que o Manobras.py assa hoje."""
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art", "blender")
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def _number(pattern, text):
    return float(re.search(pattern, text).group(1))


def test_the_board_of_the_rules_is_the_blender_one():
    """O pé pisa onde a conta diz que a lixa está: se o modelo mudar de medida, estas contas mudam junto."""
    fuga, rules = _read(ART, "Fuga.py"), _read(SHARED, "SkateRules.luau")
    said = dict(re.findall(r"(\w+) = ([\d.]+)", re.search(r"local BLENDER = \{(.+?)\}", rules).group(1)))
    lift = re.search(r"return ([\d.]+) \* max\(0\.0, \(abs\(z\) - ([\d.]+)\) / \(half - ([\d.]+)\)\) \*\* ([\d.]+)", fuga)
    assert lift and lift.group(2) == lift.group(3)
    assert float(said["Top"]) == _number(r"SKATE_TOP = ([\d.]+)", fuga)
    assert float(said["Half"]) * 2 == _number(r"SKATE_LENGTH = ([\d.]+)", fuga)
    assert (float(said["Rise"]), float(said["Flat"])) == (float(lift.group(1)), float(lift.group(2)))
    assert _number(r"local POWER = ([\d.]+)", rules) == float(lift.group(4))


def test_the_moves_are_the_ones_blender_bakes(tmp_path):
    """Ninguém mexe no SkateMoves à mão: assar de novo tem de dar o mesmo arquivo."""
    pytest.importorskip("bpy")
    out = tmp_path / "SkateMoves.luau"
    code = "import sys; sys.path.insert(0, sys.argv[1]); target = sys.argv[2]; del sys.argv[1:]; import Manobras; Manobras.TARGET = target; Manobras.main()"
    run = subprocess.run([sys.executable, "-c", code, ART, str(out)], capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stderr[-800:]
    assert out.read_text(encoding="utf-8") == _read(SHARED, "SkateMoves.luau")


def test_every_style_has_its_own_trick():
    """Cada skate da loja faz a sua manobra, e nenhuma se repete."""
    config, rules = _read(SHARED, "Config.luau"), _read(SHARED, "SkateRules.luau")
    skates = config[config.index("\tSkates = {"):]
    order = re.findall(r'"(\w+)"', re.search(r"Order = \{(.+?)\}", skates).group(1))
    block = re.search(r"SkateRules\.Tricks = \{\n(.+?)\n\}", rules, re.S).group(1)
    tricks = dict(re.findall(r"^\t(\w+) = \{ (.+?) \},", block, re.M))
    assert len(order) == 6 and set(tricks) == set(order) and len(set(tricks.values())) == 6
