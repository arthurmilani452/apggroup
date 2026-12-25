"""
A casa por dentro (Game/Home, Shared/HomeRules e Shared/HomeLayout): a conferência ao vivo compila nos dois jeitos (ligada e desligada) e cabe no
limite do Open Cloud, e o Main liga a casa depois da invasão. As contas do salão e de quem entra e sai estão no home_spec.luau.
"""
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))

import casa_check  # noqa: E402
import game_check  # noqa: E402


def test_home_starts_after_the_invasion():
    """Na saída do dono (os sistemas são avisados nesta ordem), a invasão paga quem está na base antes de a casa pôr todos na rua."""
    order = game_check.systems()
    assert order.index("Plots") < order.index("Economy") < order.index("Carry") < order.index("Invasion") < order.index("Home")


@pytest.mark.parametrize("on", [True, False])
def test_casa_check_script_compiles(tmp_path, on):
    """O check em si precisa da Open Cloud: rode à mão depois de mexer na casa, na invasão, no malote ou nos terrenos."""
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    script = casa_check.build_script(on)
    assert len(script.encode("utf-8")) < game_check.SIZE_LIMIT
    # (o Config vai apertado, sem espaço em volta do "=": o game_check.tight)
    config = script[re.search(r"Config\.Home ?= ?\{", script).start():]
    assert re.search(r"On ?= ?%s," % ("true" if on else "false"), config).start() < 40
    (tmp_path / "casa.luau").write_text(script, encoding="utf-8")
    (tmp_path / "compila.luau").write_text(
        'local fs, luau, process = require("@lune/fs"), require("@lune/luau"), require("@lune/process")\n'
        'luau.compile(fs.readFile(process.args[1]))\nprint("ok")\n', encoding="utf-8")
    out = subprocess.run([lune, "run", str(tmp_path / "compila.luau"), str(tmp_path / "casa.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]
