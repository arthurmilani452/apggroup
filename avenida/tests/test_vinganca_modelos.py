"""As três peças da vingança (art/blender/Vinganca.py): os rótulos que a tela pinta, a face lisa da foto no lugar do retrato, a origem de cada uma, os
tetos de triângulos, as mesmas medidas da versão em blocos (Shared/MalaLook) e o lugar no models.json. E o estalo dos dedos, no boneco padrão."""
import importlib
import json
import math
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)

SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
ROOT = os.path.dirname(os.path.dirname(HERE))
LUNE = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
# nome: (teto de triângulos, os rótulos)
MODELS = {
    "CartazProcurado": (700, {"Madeira", "Papel", "Foto", "Prego"}),
    "CarimboGigante": (900, {"Sola", "Base", "Virola", "Cabo", "Enfeite"}),
    "MarcaCarimbo": (300, {"Papel", "Tinta", "Prego"}),
}


def _read(name):
    with open(os.path.join(SHARED, name + ".luau"), encoding="utf-8") as f:
        return f.read()


def _built():
    pytest.importorskip("bpy")
    return {m.name: m for m in importlib.import_module("Vinganca").build()}


def _points(m, *labels):
    return [v.co.copy() for g in m.groups.values() if g["label"] != "Pivot" and (not labels or g["label"] in labels) for v in g["bm"].verts]


def _box(points):
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    limit, labels = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py Vinganca)"
    assert row["script"] == "Vinganca.py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    parts = [p for p in row["parts"] if p != "Pivot"]
    assert {p.split("_")[0] for p in parts} == labels and len(parts) <= 14, parts


def test_script_builds_what_models_json_says():
    built = _built()
    import build_all

    assert "Vinganca" in build_all.SCRIPTS and set(built) == set(MODELS)
    for name, m in built.items():
        now, row = m.stats(), rows()[name]
        assert now["triangles"] == row["drawn"], name
        for key in ("parts", "part_centers", "min", "max"):
            assert now.get(key) == row.get(key), (name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000


def test_painted_by_the_game():
    """O que muda de cor com o carimbo da pessoa é uma peça só e fosca: a Base do carimbo e a Tinta da marca."""
    for name, label in (("CarimboGigante", "Base"), ("MarcaCarimbo", "Tinta")):
        mine = [p for p in rows()[name]["parts"] if p.split("_")[0] == label]
        assert len(mine) == 1 and not mine[0].endswith(("_Metal", "_Neon")), mine


def test_poster_photo_and_origin():
    """A origem no meio das costas; a Foto lisa, no lugar do retrato da folha do jogo, com os pregos no papel e nada na frente dela."""
    m = _built()["CartazProcurado"]
    lo, hi = _box(_points(m))
    assert abs(hi[2]) < 0.001 and lo[2] >= -0.4 and 2.9 <= hi[1] - lo[1] <= 3.1 and 2.2 <= hi[0] - lo[0] <= 2.5, (lo, hi)
    assert abs(hi[0] + lo[0]) < 0.12 and abs(hi[1] + lo[1]) < 0.12, "no meio"
    photo = _points(m, "Foto")
    a, b = _box(photo)
    face = [p for p in photo if abs(p.z - a[2]) < 1e-5]
    assert len(face) == 4 and abs((a[0] + b[0]) / 2) < 0.01 and abs((a[1] + b[1]) / 2 - 0.26) < 0.01 and abs(b[0] - a[0] - 1.14) < 0.03, (a, b)
    front = [p for p in _points(m, "Papel", "Prego", "Madeira") if a[0] + 0.02 < p.x < b[0] - 0.02 and a[1] + 0.02 < p.y < b[1] - 0.02 and p.z < a[2]]
    assert not front, "nada tapa o retrato"
    pane = re.search(r"Pane = \{ ([\d.]+), ([\d.]+), ([\d.]+) \}", _read("Config"))
    w, h, depth = (float(v) for v in pane.groups())
    flat = [p for p in _points(m, "Papel") if p.z < -depth]
    assert min(p.z for p in _points(m, "Foto")) > -depth, "a folha do jogo (o retrato e as letras) fica na frente da face lisa"
    assert all(p.y < -h / 2 + 0.75 for p in flat), "só o canto enrolado passa na frente dela"


def test_stamp_origin_is_the_rubber():
    """O meio da borracha é a origem: é ela que encosta no malote; o cabo sobe, redondo, no meio."""
    m = _built()["CarimboGigante"]
    lo, hi = _box(_points(m))
    assert abs(lo[1]) < 0.001 and 2.5 <= hi[1] <= 2.75 and abs(hi[0] + lo[0]) < 0.01 and abs(hi[2] + lo[2]) < 0.02, (lo, hi)
    handle = [p for p in _points(m, "Cabo")]
    assert max(math.hypot(p.x, p.z) for p in handle) <= 0.52 and min(p.y for p in handle) > 0.9
    assert _box(_points(m, "Sola"))[1][1] <= 0.2


def test_mark_is_flat():
    """A marca é um papel fino: 2,3 de largura, e a tinta não passa da folha do jogo, onde ficam as letras."""
    m = _built()["MarcaCarimbo"]
    lo, hi = _box(_points(m))
    assert abs(hi[2]) < 0.001 and 2.2 <= hi[0] - lo[0] <= 2.4 and 2.2 <= hi[1] - lo[1] <= 2.4, (lo, hi)
    depth = float(re.search(r"SealPane = \{ [\d.]+, [\d.]+, ([\d.]+) \}", _read("Config")).group(1))
    assert min(p.z for p in _points(m, "Papel", "Tinta")) > -depth


def test_same_size_as_the_block_version():
    """Sem o modelo o jogo monta a versão em blocos: ninguém muda de tamanho nem de lugar quando o modelo chegar."""
    text = _read("MalaLook")
    for name, want in (("CartazProcurado", (2.34, 3.02)), ("CarimboGigante", (2.3, 2.6)), ("MarcaCarimbo", (2.3, 2.3))):
        assert f"built.{name} = function(put)" in text
        row = rows()[name]
        assert abs(row["size"][0] - want[0]) <= 0.12 and abs(row["size"][1] - want[1]) <= 0.12, (name, row["size"])


def test_knuckles_hands_meet(tmp_path):
    """O estalo dos dedos no boneco padrão: do começo aos dois estalos (Config.Revenge.Enter.Cracks) as mãos estão juntas, na frente do peito; no
    fim (Enter.Hit, a pancada da música) os braços já abriram."""
    if not os.path.exists(LUNE):
        pytest.skip("sem lune")
    enter = re.search(r"Enter = \{ Wait = [\d.]+, Cracks = \{ ([\d.]+), ([\d.]+) \}, Hit = ([\d.]+)", _read("Config"))
    first, second, hit = (float(v) for v in enter.groups())
    ask, got = tmp_path / "ask.json", tmp_path / "got.json"
    ask.write_text(json.dumps([{"clip": "Estalo", "t": t} for t in (0, 0.28, first, (first + second) / 2, second, hit)]))
    subprocess.run([LUNE, "run", "avenida/tools/preview/poses", str(ask), str(got)], cwd=ROOT, check=True, capture_output=True)
    poses = json.loads(got.read_text())
    for pose in poses[:-1]:
        right, left = pose["parts"]["RightHand"][:3], pose["parts"]["LeftHand"][:3]
        chest = pose["parts"]["UpperTorso"]
        assert math.dist(right, left) < 1.05, (pose["t"], "as mãos não se encontram", right, left)
        assert max(right[2], left[2]) < chest[2] - 0.8 and abs(right[1] - chest[1]) < 0.6, (pose["t"], "na frente do peito", right, chest[:3])
    push = [p["parts"]["RightHand"][2] for p in poses]
    assert push[2] < push[1] - 0.4, "o estalo é o empurrão para a frente"
    assert math.dist(poses[-1]["parts"]["RightHand"][:3], poses[-1]["parts"]["LeftHand"][:3]) > 2.5, "no fim os braços abrem"


def test_owner_guide_has_the_revenge_effect():
    """O dono troca o efeito do carimbo pelo nome: o guia dele diz qual é, e é o nome que o jogo pede."""
    with open(os.path.join(HERE, "..", "docs", "animacoes-do-dono.md"), encoding="utf-8") as f:
        assert re.search(r"^\| `Juros` \| .+ \| .+ \| .+ \|$", f.read(), re.M)
    screen = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts")
    with open(os.path.join(screen, "RevengeWorld.luau"), encoding="utf-8") as f:
        assert 'FX.Play("Juros"' in f.read()
    with open(os.path.join(screen, "FX.luau"), encoding="utf-8") as f:
        assert re.search(r"^handlers\.Juros = function", f.read(), re.M)


def test_the_poster_and_the_seal_sit_on_every_wall():
    """O cartaz e o carimbo no portão (Config.RevengeLook.Gate.Spots) ficam na frente do muro de cada minério, nunca enterrados no pilar, e encostados
    nele: nada flutua."""
    pytest.importorskip("bpy")
    from mathutils import Vector

    import test_muralhas

    block = re.search(r"\tGate = \{\n\t\tFar = 110.*?Spots = \{\n(.*?)\n\t\t\}", _read("Config"), re.S).group(1)
    spots = {int(n): [float(v) for v in at] for n, *at in re.findall(r"\[(\d)\] = \{ X = ([\d.]+), Y = ([\d.]+), Z = ([\d.]+) \}", block)}
    lift = float(re.search(r"SealY = ([\d.]+)", _read("Config")).group(1))
    stats = rows()
    for n in test_muralhas.LEVELS:
        tree = test_muralhas._tree(test_muralhas._tris(f"Muralha{n}"))
        x, y, z = spots[min(n, max(spots))]
        for name, side, up in (("CartazProcurado", 1, 0), ("MarcaCarimbo", -1, lift)):
            row = stats[name]
            front, back, wide, tall = z - row["min"][2], z - row["max"][2], row["size"][0] / 2, row["size"][1] / 2  # (a frente da peça é o -Z dela, virado para a rua)
            seen = []
            for i in range(9):
                for j in range(9):
                    at = Vector((side * x + wide * (i / 4 - 1) * 0.95, y + up + tall * (j / 4 - 1) * 0.95, 60))
                    hit = tree.ray_cast(at, Vector((0, 0, -1)), 30)
                    if hit[0] is not None:
                        seen.append(hit[0].z - test_muralhas.GATE_Z)
            assert seen and max(seen) < front - 0.03, (n, name, "enterrado no muro", round(max(seen), 2), round(front, 2))
            assert max(seen) > back - 0.3, (n, name, "solto no ar", round(max(seen), 2), round(back, 2))
