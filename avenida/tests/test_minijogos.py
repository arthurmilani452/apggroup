"""Os modelos dos mini-jogos da esteira (art/blender/Minijogos.py): cada um se monta inteiro, com as faces para fora e no peso dele; o quadro de escolher
na conta do que aparece de uma vez; as medidas que o script copia do Config; e os rótulos que o jogo procura (o quadro monta por rótulo, e os bustos e as
sacolas vêm num modelo só: Toys.Models diz de quem é cada peça)."""
import json
import math
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")

# o contrato do quadro: na tela de uma vez, até 1.800 triângulos e 16 peças
QUADRO = (1800, 16)
KINDS = ("Hop", "Catch", "Laser", "Safe", "Slap", "Stack")
# o que o TreadmillPicker procura no quadro: ...Lado e ...Alta conforme o lugar, o molde do aro sem e com medalha, a coroa dos seis de ouro
QUADRO_PECAS = {"Quadro", "Claro", "MolduraLado", "MolduraAlta", "Aro", "AroMedalha", "Coroa", *KINDS}
MODELOS = {
    "QuadroJogos", "JogoCofre", "JogoPorta", "JogoFocinho", "JogoTrava", "JogoPonteiro", "JogoPilar", "JogoLente", "JogoBueiro", "JogoTampa", "JogoCabecas",
    "JogoCaminhao", "JogoGuindaste", "JogoSacola",
}
DUMP = """
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
local base = process.args[1]
local loaded = {}
local script = { Parent = setmetatable({}, { __index = function(_, name) return name end }) }
local function get(name)
	if loaded[name] == nil then
		loaded[name] = luau.load(fs.readFile(base .. "/" .. name .. ".luau"), { debugName = name, environment = { require = get, script = script, game = nil } })()
	end
	return loaded[name]
end
local Config, Toys = get("Config"), get("TreadmillToys")
local uses = {}
for thing, m in Toys.Models do uses[thing] = { m.Model, m.Only or "" } end
print(serde.encode("json", { Menu = Config.FX.TreadmillMenu, Sets = Config.FX.TreadmillSets, Uses = uses }))
"""


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    if not os.path.exists(lune):
        pytest.skip("lune não instalado")
    script = tmp_path_factory.mktemp("minijogos") / "dump.luau"
    script.write_text(DUMP, encoding="utf-8")
    out = subprocess.run([lune, "run", str(script), SHARED], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def script():
    pytest.importorskip("bpy")
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    import Minijogos

    return Minijogos


@pytest.fixture(scope="module")
def built(script):
    """nome -> o modelo, ou o erro que ele deu: um quebrado não esconde os outros."""
    out = {}
    for name, make in script.MODELOS.items():
        try:
            out[name] = make()
        except Exception as wrong:  # noqa: BLE001
            out[name] = f"{type(wrong).__name__}: {wrong}"
    return out


@pytest.fixture(scope="module")
def shells(built):
    """nome -> [(rótulo, fechada, volume, triângulos)], uma por forma."""
    import lowpoly

    out = {}
    for name, m in built.items():
        rows = out[name] = []
        for g in [] if isinstance(m, str) else m.groups.values():
            g["bm"].faces.index_update()
            for island in lowpoly._islands(g["bm"]):
                closed = all(len(e.link_faces) == 2 for f in island for e in f.edges)
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    vol += sum(vs[0].dot(vs[k].cross(vs[k + 1])) / 6 for k in range(1, len(vs) - 1))
                rows.append((g["label"], closed, vol, sum(len(f.verts) - 2 for f in island)))
    return out


@pytest.fixture(scope="module")
def light(built, shells):
    """nome -> {peça: triângulos}, depois de tirar o que ninguém vê (lighten), como no build_all."""
    out = {}
    for name, m in built.items():
        if not isinstance(m, str):
            objects = m.realize()
            m.lighten(objects)
            out[name] = {o.name: len(o.data.polygons) for o in objects}
    return out


def _label(part):
    return part.split("_")[0].split(".")[0]


def test_every_model_is_built(built):
    assert set(built) == MODELOS
    assert {n: m for n, m in built.items() if isinstance(m, str)} == {}


def test_shapes_face_out(shells):
    """Toda forma fechada com o volume positivo: do avesso ela aparece oca no Roblox."""
    bad = [(name, label, round(vol, 4), tris) for name, rows in shells.items() for label, closed, vol, tris in rows if closed and vol <= 0]
    assert bad == []


def test_numbers_are_the_ones_of_the_config(script, game):
    menu, safe, slap = game["Menu"], game["Sets"]["Safe"], game["Sets"]["Slap"]
    mine = [script.W, script.H, script.COLS, script.FILAS, script.LIFT, script.R, script.TILT, script.ATRAS, script.POSTE, script.MASTRO, script.MEDALHA]
    assert mine == [menu["W"], menu["H"], menu["Cols"], menu["Rows"], menu["Lift"], menu["R"], menu["Tilt"], menu["Back"], menu["Pole"], menu["High"]["Mast"], menu["Medal"]]
    colors = menu["Colors"]
    assert [list(c) for c in (script.NOITE, script.OURO, script.CREME, script.ARO)] == [colors["Board"], colors["Rim"], colors["Light"], colors["Ring"]]
    assert {k: list(script.CORES[k]) for k in KINDS} == {k: colors[k] for k in KINDS}
    assert math.isclose(script.SAFE_Y, safe["Y"] / safe["Size"], abs_tol=0.01), "os pés do porco na lona"
    assert list(script.BOLTS) == safe["Bolts"]
    assert script.CHIN == slap["Chin"]


def test_labels_are_the_ones_the_game_looks_for(built, game):
    uses = {}
    for model, only in game["Uses"].values():
        uses.setdefault(model, set()).add(only)
    for name, m in built.items():
        labels = {g["label"] for g in m.groups.values()} - {"Pivot"}
        if name == "QuadroJogos":
            assert labels == QUADRO_PECAS, name
        elif name in ("JogoCabecas", "JogoSacola"):
            assert labels == uses[name], name
        else:
            assert uses[name] == {""}, name


def test_weight(built, light):
    """O limite de cada um; e o quadro na conta do que se vê: a placa, uma moldura, os seis botões com o aro da medalha e a coroa."""
    drawn = {name: m.stats()["triangles"] for name, m in built.items() if m.stats()["triangles"] > m.limit}
    assert drawn == {}, "o build_all para no que passa do limite como foi desenhado"
    for name, parts in light.items():
        assert sum(parts.values()) <= built[name].limit, (name, sum(parts.values()), built[name].limit)
    parts = {p: n for p, n in light["QuadroJogos"].items() if _label(p) not in ("Pivot", "Aro", "AroMedalha")}
    ring = {p: n for p, n in light["QuadroJogos"].items() if _label(p) == "AroMedalha"}
    assert len(ring) == 1, ring
    for other in ("MolduraLado", "MolduraAlta"):
        seen = {p: n for p, n in parts.items() if _label(p) != other}
        tris, count = sum(seen.values()) + 6 * sum(ring.values()), len(seen) + 6
        text = ", ".join(f"{_label(p)} {n}" for p, n in sorted(seen.items(), key=lambda row: -row[1]))
        assert tris <= QUADRO[0] and count <= QUADRO[1], f"{tris} triângulos em {count} peças: {text}; o aro com a medalha, {sum(ring.values())} cada um"
