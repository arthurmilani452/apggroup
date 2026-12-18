"""O game_check.py roda em DUAS execuções (conferências e specs) para caber no limite de 1 MiB do Open Cloud.
Usa as funções build_* de verdade, sem rede."""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "smoke"))

import game_check  # noqa: E402

TESTS = os.path.dirname(os.path.abspath(__file__))


def pure_specs():
    """Os *_spec.luau sem Lune, lidos do disco (não da função do game_check)."""
    out = []
    for entry in sorted(os.listdir(TESTS)):
        if entry.endswith("_spec.luau"):
            with open(os.path.join(TESTS, entry), encoding="utf-8") as f:
                if '"@lune/' not in f.read():
                    out.append(entry[:-5])
    return out


def spec_names(script):
    m = re.search(r"local SPEC_SOURCES = \{(.*?)\nlocal SPEC_FILES", script, re.S)
    return set(re.findall(r'^\t\{ "(\w+)", \[=+\[', m.group(1) if m else "", re.M))


def test_every_pure_spec_is_in_the_specs_script_and_not_in_the_checks_script():
    names = set(pure_specs())
    assert len(names) >= 10
    assert spec_names(game_check.build_specs_script()) == names
    checks = game_check.build_checks_script()
    assert "SPEC_SOURCES" not in checks and "SPEC_FILES" not in checks
    assert "GameCheckSpecs" not in checks
    for name in names:
        assert f'"{name}", [' not in checks  # nem o texto do spec: nenhuma das duas partes do script de conferências


def test_lune_specs_stay_out_of_both_scripts():
    lune = [e[:-5] for e in os.listdir(TESTS) if e.endswith("_spec.luau")
            and '"@lune/' in open(os.path.join(TESTS, e), encoding="utf-8").read()]
    for script in (game_check.build_specs_script(), game_check.build_checks_script()):
        for name in lune:
            assert f'{{ "{name}", [' not in script


def test_each_script_is_under_the_size_limit():
    for name, script in (("conferências", game_check.build_checks_script()), ("specs", game_check.build_specs_script())):
        size = len(script.encode("utf-8"))
        assert size < game_check.SIZE_LIMIT, f"a corrida {name} tem {size} bytes"
    assert game_check.SIZE_LIMIT < 1_048_576


def test_the_specs_script_carries_what_the_specs_read():
    script = game_check.build_specs_script()
    _, files, game = game_check.specs()
    for path in files:
        assert f'[{__import__("json").dumps(path)}]' in script
    assert "Feedback" in game and "Registry" in game  # require("ServerScriptService/Game/Feedback") e o que ele requer
    assert "Config" in script  # o Shared vai inteiro


def test_size_guard_names_the_run_and_its_size():
    lines, over = game_check.sized([("pequena", "x"), ("grande", "x" * (game_check.SIZE_LIMIT + 1))])
    assert over == [("grande", game_check.SIZE_LIMIT + 1)]
    assert len(lines) == 2 and "pequena" in lines[0] and "grande" in lines[1]


def test_check_specs_reports_failures():
    ok = {"logs": [], "specs": [{"name": f"s{i}", "errors": [], "count": 0, "ms": 1} for i in range(10)]}
    lines, bad = game_check.check_specs(ok)
    assert bad == 0 and all(x.startswith("ok") for x in lines)
    ok["specs"][0] = {"name": "s0", "errors": ["x"], "count": 1, "ms": 1}
    lines, bad = game_check.check_specs(ok)
    assert bad == 2 and sum(x.startswith("FALHOU") for x in lines) == 2


def test_game_requires_follows_every_form_and_skips_comments():
    text = '''
local GameFolder = script.Parent
local A = require(script.Parent.Alpha)
local B = require(GameFolder.Beta)
local C = require(game.ServerScriptService.Game.Gamma)
local D = require(game:GetService("ServerScriptService").Game.Delta)
-- require(script.Parent.NoLine)
--[[ require(GameFolder.NoBlock) ]]
--[==[
require(script.Parent.NoLong)
]==]
'''
    assert game_check.game_requires(text) == {"Alpha", "Beta", "Gamma", "Delta"}


def test_embedded_game_modules_have_their_game_dependencies_embedded():
    _, _, game = game_check.specs()
    assert game
    for name in game:
        for dep in game_check.game_requires(game_check.read(os.path.join(game_check.GAME, name + ".luau"))):
            assert dep in game, f"{name} requer {dep}, que não vai na corrida dos specs"
    script = game_check.build_specs_script()
    m = re.search(r"local GAME_SOURCES = \{(.*?)\nlocal SPEC_SOURCES", script, re.S)
    embedded = set(re.findall(r'^\t\{ "(\w+)", \[=+\[', m.group(1), re.M))
    assert embedded == game
    assert "Tutorial" not in embedded or "Registry" in embedded
