"""O portão das bases que abre e fecha (art/blender/Portoes.py, Portao1 a 3): o peso, os rótulos que a tela procura (GateFX), as folhas com a
dobradiça no lugar do Config, dentro do vão quando fechadas, e abertas sem entrar no poste nem no pilar do cercado."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import bases  # noqa: E402

LEVELS = (1, 2, 3)
GATE_Z = 34.0  # o portão no terreno (Bases.py desenha a cerca no frame do terreno)


def _config():
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"GateLeaf = \{ Hinge = ([\d.]+), Stop = \{ ([\d., ]+) \} \}", text)
    look = re.search(r"GateWidth = ([\d.]+)", text)
    return {"hinge": float(m.group(1)), "stop": [float(v) for v in m.group(2).split(",")], "width": float(look.group(1)), "text": text}


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_MESH = {}


def _mesh(name):
    """O modelo como desenhado: rótulo -> lista de (cor, pontos), no frame dele."""
    pytest.importorskip("bpy")
    if not _MESH:
        sys.path.insert(0, BLENDER)
        import Bases
        import Portoes

        for m in Bases.build() + Portoes.build():
            rows = _MESH.setdefault(m.name, {})
            for g in m.groups.values():
                rows.setdefault(g["label"], []).append((g["color"], [tuple(v.co) for v in g["bm"].verts]))
    return _MESH[name]


_SENT = {}


def _fence(n):
    """A cerca de antes, do FBX que está no Roblox: rótulo -> pontos, no frame do terreno. (Do desenho não sai mais: o Bases.py mede as peças em blocos
    do jogo, e nele o portão de cada nível hoje é o do minério, Muralhas.py, conferido no test_muralhas.)"""
    bpy = pytest.importorskip("bpy")
    if n not in _SENT:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", f"Cerca{n}.fbx"))
        rows = {}
        for o in bpy.data.objects:
            if o.type == "MESH":
                rows.setdefault(o.name.split("_")[0], []).extend((-100 * p.x, 100 * p.z, 100 * p.y) for p in (o.matrix_world @ v.co for v in o.data.vertices))
        _SENT[n] = rows
    return _SENT[n]


def test_gate_models_stats():
    cfg, rows = _config(), _rows()
    for n in LEVELS:
        row = rows[f"Portao{n}"]
        assert row["script"] == "Portoes.py" and row["pivot"] is True
        assert row["limit"] == bases.PORTAO_TRIS[f"Portao{n}"] and row["triangles"] <= 1350, (n, row["triangles"])
        assert {p.split("_")[0] for p in row["parts"]} - {"PertoGonzo"} == {"FolhaE", "FolhaD", "PertoE", "PertoD", "PertoCadeado", "PertoArgola", "Pivot"}, row["parts"]
        assert row["triangles"] - row["near"] <= 900, (n, row["triangles"], row["near"])  # de longe, só as folhas (BaseNear)
        assert len(row["parts"]) <= 20, (n, len(row["parts"]))  # uma MeshPart por cor e folha
        for label, side in (("FolhaE", -1), ("FolhaD", 1)):
            axis = row["spin_axes"][label]
            assert axis["point"] == pytest.approx([side * cfg["hinge"], 0, 0], abs=1e-3) and axis["axis"] == pytest.approx([0, 1, 0], abs=1e-4)
        assert re.search(rf"^\tPortao{n} = \d+,", cfg["text"], re.M), "falta no Config.Models"
    assert "Portoes" in open(os.path.join(BLENDER, "build_all.py"), encoding="utf-8").read()


def test_closed_leaves_fill_the_gateway():
    """Fechado: cada folha no lado dela, da dobradiça ao meio, sem sobrar vão para passar a mão; o cadeado na frente, na altura do peito."""
    cfg = _config()
    for n in LEVELS:
        mesh = _mesh(f"Portao{n}")
        for label, side in (("FolhaE", -1), ("FolhaD", 1)):
            xs = [side * p[0] for _, pts in mesh[label] for p in pts]
            assert min(xs) >= -0.02 and min(xs) <= 0.3 and 3.7 <= max(xs) <= cfg["width"] / 2, (n, label, min(xs), max(xs))
        lock = [p for _, pts in mesh["PertoCadeado"] for p in pts]
        assert min(p[2] for p in lock) > 0 and all(abs(p[0]) < 1.1 for p in lock), n


def _posts(n):
    """O que ladeia o portão no modelo da cerca, por rótulo (o poste ou o pilar, a ponta do muro, a faixa): a face de dentro e as faixas de y e z."""
    out = []
    for label, group in _fence(n).items():
        pts = [p for p in group if 3.5 < abs(p[0]) < 6.4 and abs(p[2] - GATE_Z) < 1.2]
        if pts and label != "Portao":
            inner = min(abs(p[0]) for p in pts)
            face = [p for p in pts if abs(p[0]) < inner + 0.3]
            out.append((inner, min(p[1] for p in face), max(p[1] for p in face), min(p[2] for p in pts) - GATE_Z, max(p[2] for p in pts) - GATE_Z))
    assert out, n
    return out


def test_open_leaves_miss_the_posts():
    """Girando de 0 ao batente (para o quintal e, quando alguém está grudado nele, para a rua), nenhum ponto da folha entra no poste nem no pilar."""
    cfg = _config()
    for n in LEVELS:
        posts, mesh = _posts(n), _mesh(f"Portao{n}")
        for label, side in (("FolhaE", -1), ("FolhaD", 1)):
            # (o tubo da dobradiça encosta no poste e gira no lugar)
            pts = [p for _, ps in mesh[label] + mesh["Perto" + label[-1]] for p in ps if math.hypot(cfg["hinge"] - side * p[0], p[2]) > 0.25]
            for way in (1, -1):
                for step in range(0, 11):
                    a = math.radians(cfg["stop"][n - 1] * step / 10)
                    for x, y, z in pts:
                        # a folha gira para o quintal (-Z): o ponto a d da dobradiça vai para (d cos a, -d sin a)
                        d = cfg["hinge"] - side * x
                        out = cfg["hinge"] - (d * math.cos(a) + way * z * math.sin(a))
                        depth = -way * d * math.sin(a) + z * math.cos(a)
                        for inner, y0, y1, z0, z1 in posts:
                            assert not (out > inner + 0.05 and y0 < y < y1 and z0 < depth < z1), (n, label, way, step, round(out, 3), round(depth, 3), inner)


def test_the_hinges_are_held_by_the_posts():
    """Ninguém vê dobradiça no ar: debaixo de cada tubo tem um gonzo que entra no poste e fica parado (no de ferro, o tubo já encosta no pilar)."""
    cfg = _config()
    for n in LEVELS:
        mesh, inner = _mesh(f"Portao{n}"), min(p[0] for p in _posts(n))
        for side in (-1, 1):
            pins = [side * p[0] for _, pts in mesh.get("PertoGonzo", []) for p in pts if side * p[0] > 0]
            if n == 3:
                assert not pins and max(side * p[0] for _, pts in mesh["FolhaD" if side > 0 else "FolhaE"] for p in pts) >= inner, n
            else:
                assert min(pins) < cfg["hinge"] and inner < max(pins) < inner + 0.2, (n, side, min(pins), max(pins), inner)


def test_old_gate_weight_is_what_the_budget_discounts():
    bpy = pytest.importorskip("bpy")
    for n in LEVELS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", f"Cerca{n}.fbx"))
        old = 0
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name.startswith("Portao_"):
                o.data.calc_loop_triangles()
                old += len(o.data.loop_triangles)
        assert old == bases.PORTAO_VELHO[n], n
