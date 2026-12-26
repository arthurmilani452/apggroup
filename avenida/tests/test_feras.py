"""Os cinco visuais raros dos cachorros e o biscoito de ouro (art/blender/Feras.py): os tetos de triângulos e de peças, as juntas de sempre e as novas (asas, auréola,
anel), o olho que abre e fecha, nenhuma junta que abra buraco quando gira, e o tamanho entre os dos cachorros da casa."""
import importlib
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_solid, labels, near, parts, points, rows  # noqa: E402
from test_caes import GIROS, JUNTAS, _arvore  # noqa: E402

TETO, PECAS = 3900, 36
FERAS = {n: ("Feras", 4000, PECAS) for n in ("CaoCristal", "CaoAnjo", "CaoDragao", "CaoCarneiro", "CaoGalaxia")}
MODELS = {**FERAS, "BiscoitoOuro": ("Feras", 500, 4)}
NOVOS = {"CaoAnjo": {"AsaE", "AsaD", "Aro"}, "CaoDragao": {"AsaE", "AsaD"}, "CaoGalaxia": {"Aro"}}
NEON = {"CaoCristal": 1, "CaoAnjo": 1, "CaoDragao": 3, "CaoCarneiro": 1, "CaoGalaxia": 3}  # as peças que acendem, no mínimo


def feras():
    pytest.importorskip("bpy")
    return importlib.import_module("Caes"), importlib.import_module("Feras")


def feito(name):
    return build(name, MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    """O que vai para o Roblox: até 3.900 triângulos e 36 peças (a Pivot não conta). Sem ID ainda, a linha no Config.Models não é cobrada aqui."""
    script, limit, most = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["drawn"], row["triangles"])
    if name in FERAS:
        assert row["triangles"] <= TETO, row["triangles"]
    assert len(parts(name)) <= most and all(len(p.split("_")) in (2, 3) for p in parts(name)), (len(parts(name)), parts(name))


def test_script_builds_what_models_json_says():
    feras()
    import build_all
    from test_blender_models import BLENDER

    assert "Feras" in build_all.SCRIPTS
    built = importlib.import_module("Feras").build()
    assert {m.name for m in built} == set(MODELS)
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max", "spin_axes"):
            assert now.get(key) == row.get(key), (m.name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    check_solid(name, feito(name))


@pytest.mark.parametrize("name", sorted(FERAS))
def test_size_joints_and_glow(name):
    """Os rótulos de sempre e os novos, a esquerda dele em -X, o focinho para -Z, as patas no chão, o tamanho entre o menor e o maior cachorro da casa, e o que acende."""
    Caes, _ = feras()
    m, all_rows = feito(name), rows()
    want = JUNTAS | NOVOS.get(name, set())
    assert labels(name) == want == set(Caes.JUNTAS[name])
    axes = all_rows[name]["spin_axes"]
    for label, (p, axis) in Caes.JUNTAS[name].items():
        assert near(axes[label]["point"], p, 1e-3) and near(axes[label]["axis"], axis, 1e-3), label
        lo, hi = box(points(m, label))
        if label != "Aro":  # a auréola e o anel giram em volta de um lugar vazio
            folga = 0.36 if label.startswith("Olho") else 0.3  # a pálpebra gira em volta do meio do olho, e o olho dos raros é maior
            assert all(lo[k] - folga <= p[k] <= hi[k] + folga for k in range(3)), (label, p, lo, hi)
    for label in want:
        if label[-1] == "E" and label[:-1] + "D" in want:
            e, d = axes[label]["point"], axes[label[:-1] + "D"]["point"]
            assert e[0] < 0 < d[0] and near(e[1:], d[1:], 0.12), label
    assert axes["PataFE"]["point"][2] < 0 < axes["PataTE"]["point"][2] and axes["Cabeca"]["point"][2] < -0.3 and axes["Rabo"]["point"][2] > 0.6
    lo, hi = box(points(m))
    casa = [all_rows[n]["size"] for n in ("CaoCaramelo", "CaoSalsicha", "CaoMarombeiro", "CaoAgente", "CaoTresCabecas")]
    assert -0.03 <= lo[1] <= 0.03 and min(s[1] for s in casa) <= hi[1] <= max(s[1] for s in casa), (lo, hi)
    assert min(s[2] for s in casa) <= hi[2] - lo[2] <= max(s[2] for s in casa) and hi[0] - lo[0] <= max(s[0] for s in casa), (lo, hi)
    assert len([p for p in parts(name) if p.endswith("_Neon")]) >= NEON[name]
    if name in ("CaoCristal", "CaoAnjo", "CaoCarneiro"):  # quem usa ouro
        assert any(p.endswith("_Metal") for p in parts(name)), parts(name)


@pytest.mark.parametrize("name", sorted(FERAS))
def test_points(name):
    """A boca fica na ponta do focinho, logo atrás do nariz, e a altura do ombro é a das patas da frente."""
    Caes, _ = feras()
    m, ponto = feito(name), Caes.PONTOS[name]
    x, y, z = ponto["boca"]
    perto = [p for p in points(m, "Cabeca", "Boca") if abs(p.x - x) < 0.3 and abs(p.y - y) < 0.35]
    assert perto and -0.25 <= min(p.z for p in perto) - z <= 0.05, (z, min((p.z for p in perto), default=None))
    assert 0.35 <= ponto["ombro"] / rows()[name]["size"][1] <= 0.75
    assert ponto["solto"][0] in Caes.JUNTAS[name] and set(Caes.ORELHA[name]) == {"OrelhaE", "OrelhaD"}
    assert ("asa" in ponto) == ("AsaE" in Caes.JUNTAS[name]) and ("aro" in ponto) == ("Aro" in Caes.JUNTAS[name])


def abre(Caes, name):
    """Quanto a pálpebra de cada um abre: para cima e para o nariz (o DogMoves gira nesta ordem)."""
    sobe, nariz = Caes.PONTOS[name].get("palpebra", (Caes.OLHO_ABRE, 0))
    return {"OlhoE": [("Y", -nariz), ("X", sobe)], "OlhoD": [("Y", nariz), ("X", sobe)]}


@pytest.mark.parametrize("name", sorted(FERAS))
def test_eyelid_covers_the_eye_and_hides_when_open(name):
    """De frente: fechada, a pálpebra tapa a pupila inteira; aberta, some por baixo da testa e sobra o olho."""
    Caes, _ = feras()
    from mathutils import Vector

    m = feito(name)
    tinta = tuple(Caes.TINTA)
    for label in ("OlhoE", "OlhoD"):
        dele = [[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] == "Cabeca" for f in g["bm"].faces]
        testa = _arvore(dele)
        tampa = [[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] == label for f in g["bm"].faces]
        lo, hi = box([p for f in tampa for p in f])
        fechada, longe = _arvore(tampa), Vector((0, 0.06, -1)).normalized() * 6
        olho = [v.co.copy() for g in m.groups.values() if g["label"] == "Cabeca" and tuple(g["color"]) == tinta for v in g["bm"].verts
                if lo[0] < v.co.x < hi[0] and abs(v.co.y - (lo[1] + hi[1]) / 2) < 0.4 * (hi[1] - lo[1]) and fechada.find_nearest(v.co)[3] < 0.09]
        olho = [p for p in olho if (testa.ray_cast(p + longe, -longe.normalized())[0] - p).length < 0.03]
        assert len(olho) >= 8, (label, len(olho))
        for turn, coberto in (([], True), (abre(Caes, name)[label], False)):
            gira = Caes.pose(name, {label: turn})[label] if turn else None
            tree = _arvore([[gira @ p if gira else p for p in f] for f in tampa])
            hit = sum(tree.ray_cast(p + longe, -longe.normalized(), longe.length - 0.004)[0] is not None for p in olho)
            assert (hit == len(olho)) if coberto else (hit <= 0.2 * len(olho)), (label, turn, hit, len(olho))


@pytest.mark.parametrize("name", sorted(FERAS))
def test_no_hole_when_a_joint_turns(name):
    """No modelo que vai para o Roblox (já sem as faces escondidas), quase nenhum raio dá no verso de uma face, nas maiores poses do jogo e com as asas abertas."""
    Caes, _ = feras()
    import hidden
    from mathutils import Matrix, Vector

    m = feito(name)
    objects = m.realize()
    m.lighten(objects)
    volta = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # do quadro do Blender para o do Roblox
    faces = [(o.name.split("_")[0], [volta @ o.data.vertices[i].co for i in p.vertices]) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    asa = Caes.PONTOS[name].get("asa", {"aberta": {}, "chao": {}})
    eixo = lambda v: {k: (Vector(e), g) for k, (e, g) in v.items()}
    for nome, giros in GIROS.items():
        if nome == "barriga":
            giros = giros | {"Cabeca": ("X", -Caes.PONTOS[name].get("queixo", 52))}
        extra = {"late": {**Caes.ORELHA[name], **eixo(asa["aberta"])}, "galope": eixo(asa["aberta"]), "barriga": eixo(asa["chao"])}.get(nome, {})
        giros = {k: v if isinstance(v, list) else [v] for k, v in (abre(Caes, name) | giros | extra).items() if k in Caes.JUNTAS[name]}
        giros = {k: [({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[e] if isinstance(e, str) else e, g) for e, g in v] for k, v in giros.items()}
        gira = Caes.pose(name, giros)
        triangles = [tuple(gira[label] @ p for p in f) for label, f in faces]
        soup = hidden.Soup(triangles)
        lo, hi = (Vector(v) for v in box(soup.points))
        rng, back, total = random.Random(11), [], 0
        for _ in range(4000):
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            way.y = abs(way.y)
            eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
            a, b, c = triangles[rng.randrange(len(triangles))]
            u, v = sorted((rng.random(), rng.random()))
            look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
            where, _, index, _ = soup.tree.ray_cast(eye, look)
            if where is None:
                continue
            total += 1
            if look.dot(soup.normals[index]) > 0.02:
                back.append((faces[index][0], round(where.x, 2), round(where.y, 2), round(where.z, 2)))
        assert total > 3300 and len(back) <= 0.008 * total, f"{nome}: {len(back)} de {total} raios no verso: {back[:12]}"
