"""Modelos 3D do mapa feitos no Blender (avenida/art/blender): o que o out/models.json diz deles, a peça Pivot do
lowpoly e o models_check (que confere o asset enviado num servidor do Roblox) exigindo o Pivot.

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Vulcao Arvores)."""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
MODELS_JSON = os.path.join(BLENDER, "out", "models.json")
SMOKE = os.path.join(AVENIDA, "tools", "smoke")

# modelos do mapa (escala 1, a árvore s = 1 de hoje): altura em studs e limite de triângulos
MAP_MODELS = {
    "Vulcao": (330, 20000),
    "ArvoreRedonda": (11, 800),  # tronco de 5 e copa de uns 8 de largura: a árvore de hoje tem uns 11 de altura
    "Pinheiro": (11, 800),
    "Coqueiro": (14, 800),
    "Cacto": (6, 800),
}
# largura (o maior lado no chão): o diâmetro da base do vulcão e a copa da árvore redonda
MAP_WIDTHS = {"Vulcao": 620, "ArvoreRedonda": 8}
SLACK = 0.10


def rows():
    with open(MODELS_JSON, encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def test_map_models_stats():
    stats = rows()
    for name, (height, limit) in MAP_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py)"
        assert row.get("pivot") is True, f"{name}: sem \"pivot\": true"
        assert "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == limit, f"{name}: limite {row['limit']} (esperado {limit})"
        assert row["triangles"] <= limit, f"{name}: {row['triangles']} triângulos (limite {limit})"
        assert abs(row["min"][1]) <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        for axis in (0, 2):
            assert abs(row["center"][axis]) <= 0.05 * row["size"][axis], \
                f"{name}: centro {row['center']} longe da origem (lado {row['size']})"
        assert abs(row["size"][1] - height) <= SLACK * height, f"{name}: altura {row['size'][1]} (esperado {height})"
    for name, width in MAP_WIDTHS.items():
        row = stats[name]
        got = max(row["size"][0], row["size"][2])
        assert abs(got - width) <= SLACK * width, f"{name}: largura {got} (esperado {width})"


def test_volcano_has_neon_lava_and_trees_have_color_parts():
    stats = rows()
    assert any(p.endswith("_Neon") for p in stats["Vulcao"]["parts"]), "lava do vulcão em Neon"
    for name in MAP_MODELS:
        painted = [p for p in stats[name]["parts"] if p != "Pivot"]
        assert len(painted) >= 2, f"{name}: pelo menos duas cores"
        assert all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: nomes <Rótulo>_<RRGGBB>[_<Material>]"


def test_model_pivot_part_and_flag():
    """Model.pivot() põe a peça Pivot (cubo de 0,1, nome exato) na origem e o stats() marca "pivot": true."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    for const, value in (("TREE_TRIS", 800), ("STREET_TRIS", 1500), ("CAR_TRIS", 2500), ("INTERIOR_TRIS", 6000),
                         ("VOLCANO_TRIS", 20000)):
        assert getattr(lp, const) == value, const
    m = lp.Model("Teste", limit=lp.TREE_TRIS)
    m.box("Body", lp.rgb(255, 0, 0), (2, 2, 2), pos=(0, 1, 0))
    assert "pivot" not in m.stats()
    m.pivot()
    stats = m.stats()
    assert stats["pivot"] is True
    assert stats["parts"] == ["Body_FF0000", "Pivot"]
    assert stats["min"][1] == -0.05 and stats["max"][1] == 2.0
    assert stats["triangles"] == 24


def _imported_centers(path):
    """Centro (coordenadas do Blender, já sem a escala do FBX) de cada malha de um FBX reimportado."""
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    out = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            out[o.name] = sum(pts, Vector()) / 8
    return out


def test_every_fbx_is_turned_for_the_roblox_importer(tmp_path):
    """O importador do Roblox gira todo FBX 180 graus no eixo vertical (o models_check mediu no servidor: a porta do
    Cofre, desenhada no +Z, chega no -Z). Todo FBX sai girado ao contrário, com ou sem Pivot, para chegar como foi
    desenhado. A prévia renderizada não gira."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    def model(name, pivot):
        m = lp.Model(name, limit=lp.TREE_TRIS)
        m.box("Front", lp.rgb(255, 0, 0), (1, 1, 1), pos=(3, 1, -2))  # no +X e na frente (-Z do Roblox)
        m.box("Base", lp.rgb(0, 0, 255), (0.5, 0.5, 0.5), pos=(0, 0.25, 0))
        if pivot:
            m.pivot()
        m.build_files(out_dir=str(tmp_path), render=False)
        return _imported_centers(str(tmp_path / f"{name}.fbx"))

    # import padrão do Blender: x do FBX -> x, -z do FBX -> y (o FBX guarda as coordenadas do Roblox)
    for name, pivot in (("SemPivot", False), ("ComPivot", True)):
        got = model(name, pivot)
        front, base = got["Front_FF0000"], got["Base_0000FF"]
        assert front.x - base.x < 0 and front.y - base.y < 0, f"{name}: o FBX sai girado 180 graus no eixo vertical"
    assert abs(got["Pivot"].length) < 1e-3, "a Pivot continua na origem"


def test_part_centers_match_the_parts():
    """models.json: "part_centers" tem uma entrada por MeshPart exportada, com o centro (espaço do Roblox, como
    desenhado) da caixa da peça."""
    for name, row in rows().items():
        centers = row.get("part_centers")
        assert centers, f"{name}: sem part_centers (rode o build_all.py)"
        assert sorted(centers) == sorted(row["parts"]), f"{name}: part_centers não bate com as peças"
        for part, c in centers.items():
            assert len(c) == 3
            for axis in range(3):
                assert row["min"][axis] - 0.01 <= c[axis] <= row["max"][axis] + 0.01, f"{name}/{part}: fora da caixa"


def test_part_centers_computed_by_model():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    m = lp.Model("Teste", limit=lp.TREE_TRIS)
    m.box("Body", lp.rgb(255, 0, 0), (2, 2, 2), pos=(3, 1, -2))
    m.box("Top", lp.rgb(0, 0, 255), (1, 1, 1), pos=(0, 5, 4))
    centers = m.stats()["part_centers"]
    assert centers["Body_FF0000"] == pytest.approx([3, 1, -2], abs=1e-3)
    assert centers["Top_0000FF"] == pytest.approx([0, 5, 4], abs=1e-3)


def _models_check():
    sys.path.insert(0, SMOKE)
    import models_check
    return models_check


def _fake_out(raw):
    return {"init": {"ok": True, "err": False}, "raw": raw, "prepared": {}, "weapons": {}, "logs": []}


def test_models_check_wants_pivot_in_raw_asset(monkeypatch, capsys):
    mc = _models_check()
    fake = [{"name": "Vulcao", "size": [620, 330, 620], "center": [10, 165, -4], "pivot": True},
            {"name": "Cofre", "size": [3.2, 3, 2.4], "center": [0, 0, 0]}]
    monkeypatch.setattr(mc, "blender_rows", lambda: fake)
    monkeypatch.setattr(mc, "weapon_lengths", dict)
    # o centro da caixa no frame da Pivot (o que o Swaps vê) tem de ser o center do Blender
    good = {"Vulcao": {"size": [620, 330, 620], "rot": [0, 0, 0], "pivot": True, "centerInPivot": [10, 165, -4]},
            "Cofre": {"size": [3.2, 3, 2.4], "rot": [0, 0, 0], "pivot": False}}
    assert mc.check(_fake_out(good)) == 0
    bad = {**good, "Vulcao": {**good["Vulcao"], "pivot": False, "centerInPivot": None}}
    assert mc.check(_fake_out(bad)) == 1
    assert "FALHA Vulcao: peça Pivot" in capsys.readouterr().out
    # girado 180 graus no eixo vertical (o importador do Roblox gira o FBX): falha, mesmo com a caixa do mesmo tamanho
    turned = {**good, "Vulcao": {**good["Vulcao"], "centerInPivot": [-10, 165, 4]}}
    assert mc.check(_fake_out(turned)) == 1
    assert "FALHA Vulcao: peça Pivot" in capsys.readouterr().out
    # modelo de mapa do models.json sem ID no Config.Models (não chegou ao servidor): falha
    missing = {"Cofre": good["Cofre"]}
    assert mc.check(_fake_out(missing)) == 1
    assert "FALHA Vulcao: sem ID" in capsys.readouterr().out


def test_models_check_script_compiles_and_skips_pivot_paint(tmp_path):
    """O script do models_check mede o Pivot no asset cru e não cobra cor da peça Pivot (o Swaps apaga ela)."""
    mc = _models_check()
    script = mc.build_script()
    assert 'local pivot = inner:FindFirstChild("Pivot", true)' in script
    assert "pivot.CFrame:PointToObjectSpace(box.Position)" in script
    assert 'd.Name ~= "Pivot"' in script
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


def test_models_check_wants_part_centers_in_raw_asset(monkeypatch, capsys):
    """Todo modelo com part_centers: no asset cru, o vetor de cada peça até a primeira bate com o models.json. Um giro
    de 180 graus no eixo vertical (x e z de sinal trocado) falha, mesmo sem Pivot."""
    mc = _models_check()
    fake = [{"name": "Cofre", "size": [3.2, 3, 2.4], "center": [0, 0, 0],
             "part_centers": {"Corpo_AAAAAA": [0, 1.5, 0], "Porta_BBBBBB": [0.5, 1.5, 1.2], "Roda_CCCCCC": [-1, 0.2, 0.8]}}]
    monkeypatch.setattr(mc, "blender_rows", lambda: fake)
    monkeypatch.setattr(mc, "weapon_lengths", dict)

    def raw(shift, sx, sz):
        # o asset cru: as peças como o Roblox as põe (qualquer origem), com x e z multiplicados por sx e sz
        parts = {n: [shift[0] + sx * c[0], shift[1] + c[1], shift[2] + sz * c[2]]
                 for n, c in fake[0]["part_centers"].items()}
        return {"Cofre": {"size": [3.2, 3, 2.4], "rot": [0, 0, 0], "pivot": False, "partCenters": parts}}

    assert mc.check(_fake_out(raw((7, 2, -3), 1, 1))) == 0  # a origem do asset não importa, só os vetores
    assert mc.check(_fake_out(raw((7, 2, -3), -1, -1))) == 1
    assert "FALHA Cofre: centros das peças" in capsys.readouterr().out
    # a tolerância é 2% do maior lado + 0,02: 0,05 de erro passa, 0,2 falha
    near = raw((0, 0, 0), 1, 1)
    near["Cofre"]["partCenters"]["Porta_BBBBBB"][0] += 0.05
    assert mc.check(_fake_out(near)) == 0
    near["Cofre"]["partCenters"]["Porta_BBBBBB"][0] += 0.15
    assert mc.check(_fake_out(near)) == 1
    capsys.readouterr()
    # asset cru sem as peças medidas: falha
    missing = raw((0, 0, 0), 1, 1)
    del missing["Cofre"]["partCenters"]
    assert mc.check(_fake_out(missing)) == 1
    assert "FALHA Cofre: centros das peças" in capsys.readouterr().out


def test_models_check_script_measures_part_centers():
    script = _models_check().build_script()
    assert "partCenters" in script
