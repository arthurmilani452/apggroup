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


# as câmeras do jogo (tela larga dos dois lados e celular em pé) e o que a pessoa tem de ver em cada uma: { nome, { pontos no frame da esteira } }
SIGHT = DUMP.split("local Config, Toys")[0] + """
local Config, Play, Sets = get("Config"), get("TreadmillPlay"), get("TreadmillSets")
local V, S = Config.FX.TreadmillPlay, Config.FX.TreadmillSets
local TOP = Config.PlotLook.Treadmill.Belt.Top
local function grid(x, ys, zs)
	local out = {}
	for _, y in ys do for _, z in zs do table.insert(out, { x, y, z }) end end
	return out
end
local WIDE = { -1.8, -1.2, -0.6, 0, 0.6, 1.2, 1.8 }
local SEE = { Hop = {}, Catch = {}, Laser = {}, Safe = {}, Slap = {} }
for _, x in { 3, 1.5, 0, -1.5 } do table.insert(SEE.Hop, { "o que vem, em x " .. x, grid(x, { TOP + 0.3, TOP + 0.9, TOP + 1.5 }, { -0.8, 0, 0.8 }) }) end
for _, lane in { -1, 0, 1 } do
	for _, x in { 2.5, 0, -2 } do
		local z = lane * Config.TreadmillPlay.Catch.Lane
		table.insert(SEE.Catch, { `faixa {lane}, em x {x}`, grid(x, { TOP + 0.4, TOP + 1.2, TOP + 2 }, { z - 0.5, z, z + 0.5 }) })
	end
end
for _, x in { V.RunX.Laser, 1, -0.5, -2 } do
	table.insert(SEE.Laser, { `feixe de baixo, em x {x}`, grid(x, { TOP + S.Laser.Low }, WIDE) })
	table.insert(SEE.Laser, { `feixe de cima, em x {x}`, grid(x, { TOP + S.Laser.High }, WIDE) })
end
local track = {}
for a = 0, 345, 15 do
	local r = S.Safe.Track * S.Safe.Size
	table.insert(track, { S.Safe.X, TOP + S.Safe.Y + r * math.cos(math.rad(a)), r * math.sin(math.rad(a)) })
end
table.insert(SEE.Safe, { "a trilha do verde", track })
for hole = 1, Config.TreadmillPlay.Slap.Holes do
	local x, z = Sets.Hole(hole)
	table.insert(SEE.Slap, { "a cara do bueiro " .. hole, grid(x, { 0.7, 1.2, 1.8, 2.4 }, { z - 0.7, z - 0.35, z, z + 0.35, z + 0.7 }) })
end
local out = {}
for kind, see in SEE do
	for _, screen in { { "deitado", 1, 16 / 9, 0.82 }, { "do outro lado", -1, 16 / 9, 0.82 }, { "em pé", 1, 390 / 844, 0.8 } } do
		local view = Play.View(kind, 14, screen[2], screen[3], screen[4])
		local p, a = math.rad(-view.Pitch), math.rad(view.Yaw)
		table.insert(out, {
			Name = kind .. " " .. screen[1], See = see,
			Eye = { view.X + view.Far * math.cos(p) * math.cos(a), TOP + view.Y + view.Far * math.sin(p), view.Z + view.Far * math.cos(p) * math.sin(a) },
		})
	end
end
print(serde.encode("json", out))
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


# ---------------------------------------------------------------------------
# as esteiras com tema não tapam o jogo: a linha do olho até cada coisa, na forma de verdade de cada .fbx (os corrimãos são finos: a tabela do
# tests/treadmill_theme.luau não serve para eles)
# ---------------------------------------------------------------------------
CELL, LOW, SHAPE = 0.2, (-13.0, 0.0, -12.0), (95, 85, 120)
SEEN = 0.85


def _fbx(path):
    """{nome: (vértices no frame da esteira, faces)} de um .fbx, lido com o leitor que vem com o Blender."""
    import bpy  # noqa: F401 (é ele que põe o leitor no caminho)
    import numpy as np
    from io_scene_fbx import parse_fbx

    root, _ = parse_fbx.parse(path)

    def child(e, name):
        return [c for c in e.elems if c.id == name]

    objects = child(root, b"Objects")[0].elems
    links = {}
    for c in child(root, b"Connections")[0].elems:
        links.setdefault(c.props[1], []).append(c.props[2])
    models = {}
    for e in objects:
        if e.id == b"Model":
            t = {b"Lcl Translation": (0, 0, 0), b"Lcl Rotation": (0, 0, 0), b"Lcl Scaling": (1, 1, 1)}
            for p in child(e, b"Properties70")[0].elems if child(e, b"Properties70") else []:
                if p.props[0] in t:
                    t[p.props[0]] = tuple(p.props[-3:])
            models[e.props[0]] = (e.props[1].split(b"\x00")[0].decode(), t)
    out = {}
    for e in objects:
        if e.id != b"Geometry":
            continue
        v = np.array(child(e, b"Vertices")[0].props[0]).reshape(-1, 3)
        faces, face = [], []
        for i in child(e, b"PolygonVertexIndex")[0].props[0]:
            face.append(i if i >= 0 else -i - 1)
            if i < 0:
                faces.append(face)
                face = []
        for m in links.get(e.props[0], []):
            if m in models:
                name, t = models[m]
                (cx, cy, cz), (sx, sy, sz) = np.cos(np.radians(t[b"Lcl Rotation"])), np.sin(np.radians(t[b"Lcl Rotation"]))
                turn = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
                w = (v * np.array(t[b"Lcl Scaling"])) @ turn.T + np.array(t[b"Lcl Translation"])
                out[name] = (w * np.array([-1, 1, 1]), faces)  # no jogo o painel fica no -X
    return out


def _solid(path):
    """As casas de CELL studs em que a esteira tem alguma face (a lona, os trilhos e o tampo não contam)."""
    import numpy as np

    grid = np.zeros(SHAPE, bool)
    for w, faces in _fbx(path).values():
        for face in faces:
            for k in range(1, len(face) - 1):
                a, b, c = w[face[0]], w[face[k]], w[face[k + 1]]
                n = int(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / (CELL * 0.8))) + 1
                s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
                inside = s + t <= 1.0001
                i = np.floor((a + s[inside][:, None] * (b - a) + t[inside][:, None] * (c - a) - LOW) / CELL).astype(int)
                i = i[((i >= 0) & (i < SHAPE)).all(1)]
                grid[i[:, 0], i[:, 1], i[:, 2]] = True
    middle = slice(int((-2.7 - LOW[2]) / CELL), int((2.7 - LOW[2]) / CELL))
    grid[:, : int(1.2 / CELL), middle] = False
    return grid


def _seen(grid, eye, points):
    """Que parte dos pontos o olho vê (o último meio stud é da própria coisa)."""
    import numpy as np

    eye, free = np.array(eye), 0
    for q in np.array(points, float):
        far = np.linalg.norm(q - eye)
        i = np.floor((eye + (np.arange(0, far - 0.5, CELL * 0.6) / far)[:, None] * (q - eye) - LOW) / CELL).astype(int)
        i = i[((i >= 0) & (i < SHAPE)).all(1)]
        free += not grid[i[:, 0], i[:, 1], i[:, 2]].any()
    return free / len(points)


def _themes():
    out = os.path.join(BLENDER, "out")
    return sorted((f for f in os.listdir(out) if f.startswith("EsteiraTema") and f.endswith(".fbx")), key=lambda f: int(f[11:-4]))


@pytest.fixture(scope="module")
def sights(tmp_path_factory):
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    if not os.path.exists(lune):
        pytest.skip("lune não instalado")
    script = tmp_path_factory.mktemp("vistas") / "vistas.luau"
    script.write_text(SIGHT, encoding="utf-8")
    out = subprocess.run([lune, "run", str(script), SHARED], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout)


@pytest.mark.parametrize("theme", _themes())
def test_the_treadmills_do_not_hide_the_games(theme, sights):
    pytest.importorskip("bpy")
    grid = _solid(os.path.join(BLENDER, "out", theme))
    assert grid.sum() > 3000, "a esteira tem corpo (o leitor leu mesmo)"
    assert len(sights) == 15
    bad = [f"{s['Name']}: {what} aparece só {part:.0%}" for s in sights for what, points in s["See"] if (part := _seen(grid, s["Eye"], points)) < SEEN]
    assert not bad, bad
