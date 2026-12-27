"""O game_check.py roda em execuções separadas (as conferências e os specs, que se dividem quando não cabem) para caber no limite de
1 MiB do Open Cloud. Usa as funções build_* de verdade, sem rede."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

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


def between(script, start, end):
    m = re.search(rf"local {start} = \{{(.*?)\nlocal {end}", script, re.S)
    return re.findall(r'^\{ "(\w+)", \[=+\[', m.group(1) if m else "", re.M)


def spec_names(script):
    return between(script, "SPEC_SOURCES", "SPEC_FILES")


def test_every_pure_spec_is_in_one_specs_script_and_not_in_the_checks_script():
    names = pure_specs()
    assert len(names) >= 10
    assert sorted(n for script in game_check.build_specs_scripts() for n in spec_names(script)) == names  # todos, uma vez só
    checks = game_check.build_checks_script()
    assert "SPEC_SOURCES" not in checks and "SPEC_FILES" not in checks
    assert "GameCheckSpecs" not in checks
    for name in names:
        assert f'"{name}", [' not in checks  # nem o texto do spec na corrida das conferências


def test_lune_specs_stay_out_of_every_script():
    lune = [e[:-5] for e in os.listdir(TESTS) if e.endswith("_spec.luau")
            and '"@lune/' in open(os.path.join(TESTS, e), encoding="utf-8").read()]
    for script in game_check.build_specs_scripts() + [game_check.build_checks_script()]:
        for name in lune:
            assert f'{{ "{name}", [' not in script


def test_each_script_is_under_the_size_limit():
    for name, script in [("conferências", game_check.build_checks_script())] + [("specs", s) for s in game_check.build_specs_scripts()]:
        size, sent = len(script.encode("utf-8")), len(game_check.luau_exec.pack(script).encode("utf-8"))
        assert size < game_check.SIZE_LIMIT and sent < game_check.SENT_LIMIT, f"a corrida {name} tem {size} bytes, e vão {sent}"
    assert game_check.SENT_LIMIT < 1_048_576


def test_the_packed_script_carries_the_same_text(monkeypatch):
    """O que vai para o Roblox (luau_exec.pack) aberto de novo é o mesmo script: cada texto longo no lugar dele, sem mudar o número das linhas."""
    pack = game_check.luau_exec.pack
    zstandard = pytest.importorskip("zstandard")
    assert pack("return 1") == "return 1"
    monkeypatch.setattr(game_check.luau_exec, "PACK_FROM", 0)
    small = 'local a = [==[\n\nação ]] "x" ]=] fim]==] -- [[comentário]]\nlocal b, c = "[[nem este]]", `{a}[=[`\nreturn a, b, c, [[y]]\n'
    for script in [small, game_check.build_checks_script()]:
        sent = pack(script)
        head, body = sent.split(" end)() ", 1)
        texts = json.loads(zstandard.ZstdDecompressor().decompress(base64.b64decode(re.search(r'fromstring\("([^"]+)"\)', head)[1]), max_output_size=64 << 20))
        assert sent.count("\n") == script.count("\n") and "Z_[" in body
        longs = [m for m in game_check.luau_exec.TOKENS.finditer(script) if m.group(3) is not None]
        assert [m.group(3).removeprefix("\n") for m in longs] == texts
        rest = re.sub(r"Z_\[(\d+)\](\n*)", lambda m: "\0", body)
        assert rest.count("\0") == len(texts) and re.sub(r"\n+", "\n", rest) != ""


def test_near_the_limit_only_what_nobody_asks_for_stays_out(monkeypatch):
    """Perto do limite do envio saem os módulos do Shared que a conferência não pede; quem outro módulo pede, ou é pedido por um nome guardado em tabela, fica."""
    tool = game_check.luau_exec
    items = [("Config", "return {}"), ("Crew", 'local Config = require(script.Parent.Config)\nreturn { Clips = "Clips" }'), ("Clips", "return 1\n\n"),
             ("Acts", 'for _, g in { "ActsBig" } do\n\tprint(require((script.Parent :: any)[g]))\nend'), ("ActsBig", "return 2"), ("Loose", "return 3")]
    tail = ('\nlocal GAME_SOURCES = {\n\t{ "Guards", [[local Crew = require(Shared.Crew)\nrequire(Shared:WaitForChild("Acts"))]] },\n}\n'
            'for _, n in { "Loose" } do print(n) end\n')
    script = "local SHARED_SOURCES = " + game_check.lua_list(items) + tail
    out, gone = tool.lean(script)
    assert gone == ["Clips"] and out.endswith(tail) and out.count("\n") == script.count("\n")
    assert '"Clips", [' not in out and all(f'"{n}", [' in out for n in ("Config", "Crew", "Acts", "ActsBig", "Loose"))
    assert tool.lean("return 1") == ("return 1", [])
    assert tool.pack(script) == script  # pequeno: vai inteiro
    monkeypatch.setattr(tool, "LEAN_FROM", 0)
    assert tool.pack(script) == out
    monkeypatch.undo()
    # a conferência que leva o jogo inteiro cabe, com folga
    import critters_check
    whole = critters_check.build_script()
    left = tool.lean(whole)[1]
    assert "Config" not in left and "Crew" not in left and "PoliceClips" in left and "WeaponClips" in left
    assert len(tool.pack(whole).encode("utf-8")) < game_check.SENT_LIMIT


def test_the_checks_script_carries_what_the_server_asks_for():
    """Do Shared, a corrida das conferências leva tudo o que os sistemas pedem (e o que esses pedem); o que é só das telas fica fora."""
    inside = set(between(game_check.build_checks_script(), "SHARED_SOURCES", "GAME_SOURCES"))
    every = dict(game_check.modules(game_check.SHARED))
    texts = [t for _, t in game_check.modules(game_check.GAME)] + [every[name] for name in inside]
    asked = {name for t in texts for name in re.findall(r'require\([\w.]+\.(\w+)\)', t)} & set(every)
    assert len(asked) > 20 and "Config" in asked and asked <= inside
    assert "BodyClips" not in inside and "OpeningRules" not in inside


def test_the_specs_split_when_they_do_not_fit(monkeypatch):
    """Com o limite apertado saem mais corridas, todas dentro dele, e nenhum spec se perde nem se repete."""
    size = lambda script: len(script.encode("utf-8"))  # noqa: E731
    alone, everyone = size(game_check.specs_script([])), size(game_check.specs_script(sorted(game_check.spec_texts())))
    limit = alone + (everyone - alone) * 3 // 4  # o Shared inteiro vai em todas; os specs têm de se dividir
    monkeypatch.setattr(game_check, "SPECS_LIMIT", limit)
    scripts = game_check.build_specs_scripts()
    assert len(scripts) > 1 and max(size(s) for s in scripts) < limit
    assert sorted(n for script in scripts for n in spec_names(script)) == pure_specs()


def test_slim_does_not_change_the_code(tmp_path):
    """O corte de comentários e recuo (e o aperto dos fontes enormes) dá o mesmo bytecode, com os mesmos números de linha, em todo fonte do jogo
    e em todo spec."""
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    texts = {}
    for folder in (os.path.join(TESTS, "..", "src"), TESTS):
        for base, _, files in os.walk(folder):
            for name in files:
                if name.endswith(".luau"):
                    text = game_check.read(os.path.join(base, name))
                    texts[os.path.join(base, name)] = [text, game_check.slim(text), game_check.tight(text)]
    assert len(texts) > 100 and sum(len(b) for _, b, _ in texts.values()) < 0.8 * sum(len(a) for a, _, _ in texts.values())
    (tmp_path / "textos.json").write_text(json.dumps(texts), encoding="utf-8")
    (tmp_path / "compara.luau").write_text(
        'local fs, luau, serde, process = require("@lune/fs"), require("@lune/luau"), require("@lune/serde"), require("@lune/process")\n'
        'local options = { optimizationLevel = 1, debugLevel = 1, coverageLevel = 0 }\n'
        'for name, pair in serde.decode("json", fs.readFile(process.args[1])) do\n'
        '\tlocal whole = luau.compile(pair[1], options)\n'
        '\tif whole ~= luau.compile(pair[2], options) or whole ~= luau.compile(pair[3], options) then print("MUDOU", name) end\n'
        'end\nprint("fim")\n', encoding="utf-8")
    out = subprocess.run([lune, "run", str(tmp_path / "compara.luau"), str(tmp_path / "textos.json")], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.strip() == "fim", out.stdout[-2000:] + out.stderr[-2000:]


def test_a_huge_source_goes_tight_and_fits_the_source_limit():
    """Um script não escreve um Source de 200 mil letras ou mais: o Config vai apertado, com folga, e o que ainda não couber é avisado aqui."""
    config = dict(game_check.modules(game_check.SHARED))["Config"]
    assert len(game_check.tight(config)) < 0.95 * game_check.SOURCE_LIMIT
    assert game_check.tight('local a: Array<number> = { 1, b = "x = { y }" } -- sai\nlocal c = a == b\n') == \
        'local a: Array<number> ={1,b="x = { y }"}\nlocal c=a==b\n'
    listed = game_check.lua_list([("Config", config), ("Pequeno", "local a = { 1, 2 }\n")])
    assert "Config.Feedback={StoreName=" in listed and "local a = { 1, 2 }" in listed
    with pytest.raises(SystemExit):
        game_check.lua_list([("Enorme", "local a = 1\n" * 20_000)])


def test_the_specs_script_carries_what_the_specs_read():
    for script in game_check.build_specs_scripts():
        names = spec_names(script)
        _, files, game = game_check.specs([item for item in game_check.spec_texts() if item[0] in names])
        for path in files:
            assert f"[{json.dumps(path)}]" in script
        assert set(between(script, "GAME_SOURCES", "SPEC_SOURCES")) == game
        assert "Config" in between(script, "SHARED_SOURCES", "FIRST_SOURCES")  # o Shared vai inteiro
    _, _, game = game_check.specs()
    assert "Feedback" in game and "Registry" in game  # require("ServerScriptService/Game/Feedback") e o que ele requer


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
    assert "Tutorial" not in game or "Registry" in game
