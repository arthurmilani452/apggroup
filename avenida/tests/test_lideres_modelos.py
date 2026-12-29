"""Os quatro painéis grandes de líderes no Blender (art/blender/Lideres.py): o peso, a mesma moldura e a mesma tela nos quatro, a tela e o letreiro livres, cada um
com a cara dele, nada de Neon, e de nenhum lado se vê o verso de uma face."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import ranking  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

sys.path.insert(0, BLENDER)

LIMIT = 3500
# o que diz de quem é cada um: tem de estar no modelo
FACES = {
    "PainelRicos": {"Medalhao", "Cifrao", "Volante", "Dobradica", "Rebite"}, "PainelLadroes": {"Gorro", "Mascara", "Luva", "Malote", "Listra", "Ferro"},
    "PainelTempo": {"Relogio", "Sino", "Engrenagem", "Areia", "Vidro"}, "PainelQuadrilha": {"Focinho", "Gato", "Pombo", "Pano", "Mastro", "Radio"},
}


@pytest.fixture(scope="module")
def models():
    pytest.importorskip("bpy")
    return {m.name: m for m in importlib.import_module("Lideres").build()}


def _corners(m, skip=()):
    for g in m.groups.values():
        for f in g["bm"].faces:
            yield g, [v.co for v in f.verts]


def test_stats():
    import build_all
    assert "Lideres" in build_all.SCRIPTS and {b[1] for b in ranking.BOARDS} == set(FACES)
    for name in FACES:
        row = rows().get(name)
        assert row and row["script"] == "Lideres.py" and row["pivot"] is True, name
        assert row["triangles"] <= LIMIT and len(row["parts"]) <= 24, (name, row["triangles"], len(row["parts"]))
        assert -0.07 <= row["min"][1] <= 0 and row["part_centers"]["Pivot"] == [0, 0, 0], name
        assert not [p for p in row["parts"] if p.endswith("_Neon")], name
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000
        assert name in _config_models(), f"{name}: ponha {name} = 0 (ou o número) no Config.Models"
        # dentro do lugar que o mapa guarda para cada um: um não encosta no outro
        assert max(-row["min"][0], row["max"][0]) <= 12.7 and row["min"][2] >= -3.9 and row["max"][2] <= 3.1 and row["max"][1] <= 26.5, name
    names = {n for n in rows() if re.match(r"Painel[A-Z]", n)}
    assert "PainelRanking" in names, "o antigo continua: é o da versão que está no ar"


def test_built_is_what_the_table_says(models):
    assert set(models) == set(FACES)
    for name, m in models.items():
        now, row = m.stats(), rows()[name]
        assert now["triangles"] == row["drawn"] and now["parts"] == row["parts"] and now["min"] == row["min"] and now["max"] == row["max"], name
        labels = set().union(*(g["labels"] for g in m.groups.values()))
        assert FACES[name] <= labels, (name, FACES[name] - labels)


def test_the_screen_and_the_sign_are_clear(models):
    """Nada do modelo fica na frente da tela nem do letreiro: o mapa põe as duas peças ali. Só o volante e as pilhas de moeda passam na frente da moldura."""
    import Lideres
    assert Lideres.SCREEN == ranking.SCREEN[:2] and Lideres.SCREEN_Y == ranking.SCREEN[2] and Lideres.HEADER == ranking.HEADER[:2] and Lideres.HEADER_Y == ranking.HEADER[2]
    for name, m in models.items():
        for w, h, y, z in (ranking.SCREEN, ranking.HEADER):
            for g, pts in _corners(m):
                x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
                y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
                if x0 < w / 2 - 0.35 and x1 > -w / 2 + 0.35 and y0 < y + h / 2 - 0.35 and y1 > y - h / 2 + 0.35:  # o canto redondo da moldura morde a beirada
                    front = min(p.z for p in pts)
                    if h > 5:  # o volante, embaixo, encosta na beirada da tela; o letreiro cobre um fio do alto
                        assert front > z - 0.11 or y1 < y - h / 2 + 0.95 or y0 > y + h / 2 - 0.45, (name, sorted(g["labels"]), front)
                    else:
                        assert front > z - 0.06 or "Luva" in g["labels"] or y0 > y + h / 2 - 0.6, (name, sorted(g["labels"]), front)


def test_the_statue_has_its_place(models):
    """Em cima do letreiro dos ricos não tem nada: é o lugar do boneco do primeiro."""
    top = max(p.y for _, pts in _corners(models["PainelRicos"]) if min(q.x for q in pts) < 5 and max(q.x for q in pts) > -5 for p in pts)
    assert top == pytest.approx(ranking.STATUE_Y, abs=0.25)


def test_no_open_back(models):
    """De qualquer lado (também das costas, para quem vem da avenida), nenhum raio dá no verso de uma face: o Roblox não desenha o verso."""
    import hidden
    from mathutils import Vector

    for name, m in models.items():
        objects = m.realize()
        m.lighten(objects)
        triangles = [tuple(o.data.vertices[i].co.copy() for i in p.vertices) for o in objects if o.name != "Pivot" for p in o.data.polygons]
        soup = hidden.Soup(triangles)
        lo, hi = (Vector([f(p[k] for p in soup.points) for k in range(3)]) for f in (min, max))
        rng, back, total = random.Random(7), [], 0
        for _ in range(7000):
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            way.z = abs(way.z) * 0.8
            eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
            a, b, c = triangles[rng.randrange(len(triangles))]
            u, v = sorted((rng.random(), rng.random()))
            look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
            where, _, index, _ = soup.tree.ray_cast(eye, look)
            if where is not None:
                total += 1
                if look.dot(soup.normals[index]) > 0.02:
                    back.append(tuple(round(k, 2) for k in where))
        assert total > 6000 and len(back) <= 0.004 * total, f"{name}: {len(back)} de {total} raios no verso: {back[:6]}"
        assert math.isfinite(total)
