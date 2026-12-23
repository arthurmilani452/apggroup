"""Os modelos do Blender da fuga (art/blender/Fuga.py) e do ranking (Ranking.py): a Pivot, o limite de triângulos, nada de face que
ninguém vê nem de verso aparecendo, os esconderijos do tamanho da lixeira e do arbusto de hoje, a tela do painel livre, a coroa do
tamanho da cabeça e a prévia renderizada."""
import importlib
import math
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

sys.path.insert(0, BLENDER)

# nome: (script, limite de triângulos)
MODELS = {
    "BombaFumaca": ("Fuga", 600), "CascaBanana": ("Fuga", 600), "Skate": ("Fuga", 600), "LixeiraEsconde": ("Fuga", 600),
    "ArbustoEsconde": ("Fuga", 600), "PainelRanking": ("Ranking", 1200), "Coroa": ("Ranking", 1200),
}
# o esconderijo novo: (o modelo de hoje no mesmo lugar, os rótulos que a âncora repinta)
HIDEOUTS = {
    "LixeiraEsconde": ("Lixeira", {"Bin"}),
    "ArbustoEsconde": ("Arbusto2", {"Folha", "FolhaEscura", "FolhaClara"}),
}
SIZE_SLACK = 0.10
# o corpo de cada modelo, que é o que dá o contorno (fora daqui: adesivos, bordas finas, a faísca e o raio, de ponta de propósito)
BODY = {
    "BombaFumaca": {"Bola", "Gargalo", "Pavio"}, "CascaBanana": {"Ponta"}, "Skate": {"Roda", "Miolo", "Eixo"},
    "LixeiraEsconde": {"Bin", "Band", "Lid"}, "ArbustoEsconde": {"Folha", "FolhaEscura", "FolhaClara", "Florzinha"},
    "PainelRanking": {"Moldura", "Luz", "Pe"}, "Coroa": {"Bolinha"},
}


def _build(name):
    pytest.importorskip("bpy")
    return next(m for m in importlib.import_module(MODELS[name][0]).build() if m.name == name)


def _parts(name):
    return [p for p in rows()[name]["parts"] if p != "Pivot"]


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    script, limit = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and "Pivot" in row["parts"]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    assert len(_parts(name)) >= 3 and all(len(p.split("_")) in (2, 3) for p in _parts(name)), _parts(name)
    assert -0.06 <= row["min"][1] <= 0.0 and row["part_centers"]["Pivot"] == [0, 0, 0], f"o pé em y = {row['min'][1]}"
    assert name in _config_models(), f"{name}: ponha {name} = 0 (ou a ID) no Config.Models"


def test_scripts_build_what_models_json_says():
    """O build_all monta estes scripts e o que eles desenham hoje é o que está no models.json (e no FBX)."""
    pytest.importorskip("bpy")
    import build_all

    for script in sorted({s for s, _ in MODELS.values()}):
        assert script in build_all.SCRIPTS
        built = importlib.import_module(script).build()
        assert {m.name for m in built} == {n for n, (s, _) in MODELS.items() if s == script}
        for m in built:
            now, row = m.stats(), rows()[m.name]
            assert now["triangles"] == row["drawn"], m.name
            for key in ("parts", "part_centers", "min", "max"):
                assert now[key] == row[key], (m.name, key)
            assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    """O modelo exportado não tem face que ninguém vê (passar o hidden.py de novo não tira mais nada) e, de fora, nenhum raio dá no
    verso de uma face: o Roblox não desenha o verso, ali apareceria um buraco."""
    m = _build(name)
    import hidden
    from mathutils import Vector

    objects = m.realize()
    m.lighten(objects)
    count = sum(len(o.data.polygons) for o in objects)
    # até 2 de diferença: a ordem das faces das bolas muda a cada vez que o Blender roda, e com ela os raios sorteados do hidden.py;
    # uma face quase toda enterrada (a da bolinha na ponta da coroa) ora sai, ora fica
    assert abs(count - rows()[name]["triangles"]) <= 2, (count, rows()[name]["triangles"])
    again = m.lighten(objects)
    assert again <= 0.01 * count, f"{again} faces escondidas sobraram"

    triangles = [tuple(o.data.vertices[i].co.copy() for i in p.vertices) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    soup = hidden.Soup(triangles)
    lo = Vector([min(p[k] for p in soup.points) for k in range(3)])
    hi = Vector([max(p[k] for p in soup.points) for k in range(3)])
    rng, back, total = random.Random(7), [], 0
    for _ in range(9000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        if hidden.on_floor(name):
            way.z = abs(way.z)  # ninguém olha por baixo do que fica no chão
        eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
        a, b, c = triangles[rng.randrange(len(triangles))]
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = soup.tree.ray_cast(eye, look)
        if where is None:
            continue
        total += 1
        if look.dot(soup.normals[index]) > 0.02:
            back.append(tuple(round(k, 2) for k in where))
    assert total > 8000 and len(back) <= 0.002 * total, f"{len(back)} de {total} raios no verso: {back[:6]}"


@pytest.mark.parametrize("name", sorted(MODELS))
def test_rounded(name):
    """No estilo dos bichinhos: sombra lisa até lp.ORGANIC_ANGLE e, no corpo do modelo exportado, nenhuma quina de caixa (90 graus)."""
    m = _build(name)
    import bmesh
    import lowpoly as lp

    assert m.sharp == lp.ORGANIC_ANGLE
    objects = m.realize()
    m.lighten(objects)
    sharp, seen = {}, set()
    for o in objects:
        label = o.name.split("_")[0]
        if label not in BODY[name]:
            continue
        seen.add(label)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.normal_update()
        worst = max(math.degrees(e.calc_face_angle(0)) for e in bm.edges if e.is_manifold and e.is_convex)
        bm.free()
        if worst > 80:
            sharp[label] = round(worst)
    assert seen == BODY[name] and sharp == {}, f"quinas vivas: {sharp}"


@pytest.mark.parametrize("name", sorted(HIDEOUTS))
def test_hideouts_take_the_place_of_todays_props(name):
    """A mesma Pivot, a mesma frente e o mesmo tamanho (até 10%) do objeto de hoje, com os rótulos que a âncora dele repinta."""
    old, labels = HIDEOUTS[name]
    new_row, old_row = rows()[name], rows()[old]
    for axis in range(3):
        slack = SIZE_SLACK * old_row["size"][axis]
        assert abs(new_row["size"][axis] - old_row["size"][axis]) <= slack, (axis, new_row["size"], old_row["size"])
        for side in ("min", "max"):
            assert abs(new_row[side][axis] - old_row[side][axis]) <= slack, (side, axis, new_row[side], old_row[side])
    assert labels <= {p.split("_")[0] for p in _parts(name)} and labels <= {p.split("_")[0] for p in _parts(old)}
    # quem espia (os olhinhos) e o vão ficam na frente, -Z
    front = {p.split("_")[0]: c for p, c in new_row["part_centers"].items()}
    assert front["Olho" if name == "LixeiraEsconde" else "Vao"][2] < -0.25, front


def test_skate_carries_a_character():
    """4,6 de comprimento no eixo Z, a lixa reta no meio na altura SKATE_TOP e as rodinhas no chão."""
    m = _build("Skate")
    import Fuga
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    row = rows()["Skate"]
    assert abs(row["size"][2] - 4.6) <= 0.1 and 1.2 <= row["size"][0] <= 1.6, row["size"]
    trees = [BVHTree.FromBMesh(g["bm"]) for g in m.groups.values() if g["label"] in ("Prancha", "Lixa")]
    for z in (-1.0, -0.5, 0.0, 0.5, 1.0):
        top = max(h[0].y for h in (t.ray_cast(Vector((0.3, 3, z)), Vector((0, -1, 0))) for t in trees) if h[0] is not None)
        assert abs(top - Fuga.SKATE_TOP) <= 0.03, (z, top)
    wheels = next(g["bm"] for g in m.groups.values() if g["label"] == "Roda")
    assert abs(min(v.co.y for v in wheels.verts)) <= 0.02


def test_board_screen_is_free():
    """O painel: base no chão, até 13 de altura, e a tela útil (12 x 9, centro em y = 6,5) sem nada do modelo na frente da peça Screen
    (12 x 9 x 0,2 com centro em z = -0,55) nem atravessando ela: o fundo escuro fica logo atrás, plano, em toda a área."""
    m = _build("PainelRanking")
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    row = rows()["PainelRanking"]
    assert row["max"][1] <= 13.0 and row["size"][0] <= 15 and row["size"][2] <= 3, row["size"]
    trees = {g["label"]: BVHTree.FromBMesh(g["bm"]) for g in m.groups.values() if not g.get("exact")}
    screen_back = -0.55 + 0.1
    for i in range(25):
        for j in range(19):
            x, y = -5.99 + 11.98 * i / 24, 2.01 + 8.98 * j / 18
            hits = {k: h[0].z for k, h in ((k, t.ray_cast(Vector((x, y, -20)), Vector((0, 0, 1)))) for k, t in trees.items()) if h[0] is not None}
            first = min(hits, key=hits.get)
            assert first == "Tela" and screen_back < hits[first] <= screen_back + 0.1, (x, y, hits)
    # a moldura passa da frente da tela: a SurfaceGui (z = -0,65) fica dentro dela
    assert min(v.co.z for g in m.groups.values() if g["label"] == "Moldura" for v in g["bm"].verts) < -0.7


def test_crown_fits_the_head():
    """A coroa numa cabeça de 1,2 de largura: o aro um pouco mais largo que a cabeça, o pé em y = 0 e no meio, e a pedra grande na frente."""
    row = rows()["Coroa"]
    assert 1.2 <= row["size"][0] <= 1.7 and 0.7 <= row["size"][1] <= 1.2, row["size"]
    assert abs(row["center"][0]) <= 0.02 and abs(row["center"][2]) <= 0.1, row["center"]
    band = [v.co for g in _build("Coroa").groups.values() if g["label"] == "Ouro" for v in g["bm"].verts if v.co.y < 0.12]
    assert max(math.hypot(c.x, c.z) for c in band) <= 0.72, "o pé do aro não passa muito da cabeça"
    ruby = next(c for p, c in row["part_centers"].items() if p.startswith("Pedra_F0"))
    assert ruby[2] < -0.55 and abs(ruby[0]) < 0.01, ruby


@pytest.mark.parametrize("name", sorted(MODELS))
def test_preview_renders(name, tmp_path):
    m = _build(name)
    import lowpoly as lp
    from PIL import Image

    m.realize()
    path = str(tmp_path / f"{name}.png")
    lp.render_preview(path, m.view, size=96)
    with Image.open(path) as im:
        assert im.size == (96, 96)
        assert len(im.convert("RGB").getcolors(96 * 96)) > 200, "a prévia saiu vazia"
