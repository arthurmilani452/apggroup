"""Os guardas da casa (art/blender/Caes.py e Casinhas.py): os cinco cachorros com as juntas do contrato, o olho que abre e fecha, nenhuma junta que abra
buraco quando gira, o pano, o osso, a caixa em que eles chegam, as seis casinhas com a tábua do nome, e as figurinhas."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_script, check_solid, check_stats, labels, near, points, rows  # noqa: E402

# nome: (script, teto de triângulos, máximo de peças sem a Pivot)
CAES = {"CaoCaramelo": ("Caes", 2600, 36), "CaoSalsicha": ("Caes", 2600, 36), "CaoMarombeiro": ("Caes", 2800, 36), "CaoAgente": ("Caes", 2800, 36),
        "CaoTresCabecas": ("Caes", 4200, 60)}
SOLTAS = {"PanoCalca": ("Caes", 300, 3), "OssoCao": ("Caes", 200, 1), "CaixaPet": ("Caes", 700, 12)}
CASINHAS = {f"CasinhaCao{i}": ("Casinhas", limit, 18) for i, limit in enumerate((900, 1100, 1200, 1300, 1300, 1600))}
MODELS = CAES | SOLTAS | CASINHAS
# altura e comprimento do contrato, e a maior largura
MEDIDAS = {"CaoCaramelo": (2.7, 3.2, 1.8), "CaoSalsicha": (2.3, 4.4, 1.7), "CaoMarombeiro": (3.1, 3.4, 2.5), "CaoAgente": (3.8, 3.8, 1.6),
           "CaoTresCabecas": (4.4, 4.6, 3.8)}
JUNTAS = {"Corpo", "Cabeca", "Boca", "OlhoE", "OlhoD", "OrelhaE", "OrelhaD", "Rabo", "PataFE", "PataFD", "PataTE", "PataTD", "Solto"}
LADOS = {"CabecaE", "BocaE", "OlhosE", "CabecaD", "BocaD", "OlhosD"}
FIGURINHAS = ("cao_1", "cao_2", "cao_3", "cao_4", "cao_5", "cao_osso", "cao_pata", "cao_coracao", "cao_zzz", "cao_bronca")


def caes():
    pytest.importorskip("bpy")
    return importlib.import_module("Caes")


def feito(name):
    return build(name, MODELS)


def pai(name, label):
    """Com quem cada rótulo vai junto (o jogo faz igual)."""
    if label in ("Corpo", None):
        return None
    if label == "Solto":
        return caes().PONTOS[name]["solto"][0]
    if label.endswith("E") and label[:-1] in ("Boca", "Olhos"):
        return "CabecaE"
    if label.endswith("D") and label[:-1] in ("Boca", "Olhos"):
        return "CabecaD"
    return "Cabeca" if label.startswith(("Boca", "Olho", "Orelha")) else "Corpo"


def pose(name, giros):
    """rótulo -> matriz, com cada peça girando em volta do seu pivô e levando as filhas. giros: rótulo -> (eixo, graus)."""
    from mathutils import Matrix, Vector

    juntas = caes().JUNTAS[name]

    def total(label):
        if label is None:
            return Matrix.Identity(4)
        at = Matrix.Translation(Vector(juntas[label][0]))
        axis, turn = giros.get(label, ("X", 0))
        return total(pai(name, label)) @ at @ Matrix.Rotation(math.radians(turn), 4, axis) @ at.inverted()

    return {label: total(label) for label in juntas}


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_scripts_build_what_models_json_says():
    check_script("Caes", CAES | SOLTAS)
    check_script("Casinhas", CASINHAS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    check_solid(name, feito(name))


@pytest.mark.parametrize("name", sorted(MODELS))
def test_nothing_below_the_ground(name):
    if name in ("PanoCalca", "OssoCao"):  # estes vão no dente e no ar
        return
    lo, _ = box(points(feito(name)))
    assert -0.03 <= lo[1] <= 0.03, (name, lo)


# ------------------------------------------------------------------------------------------------------------------------------- os cachorros


@pytest.mark.parametrize("name", sorted(CAES))
def test_dog_joints_and_size(name):
    """Os rótulos e os pivôs do contrato (E à esquerda dele, em -X), o focinho para -Z e o tamanho da tabela."""
    Caes = caes()
    m = feito(name)
    want = JUNTAS | (LADOS if name == "CaoTresCabecas" else set())
    assert labels(name) == want == set(Caes.JUNTAS[name])
    axes = rows()[name]["spin_axes"]
    for label, (p, axis) in Caes.JUNTAS[name].items():
        assert near(axes[label]["point"], p, 1e-3) and near(axes[label]["axis"], axis, 1e-3), label
        lo, hi = box(points(m, label))
        assert all(lo[k] - 0.3 <= p[k] <= hi[k] + 0.3 for k in range(3)), (label, p, lo, hi)
    for label in want:
        if label[-1] == "E" and label[:-1] + "D" in want:
            e, d = axes[label]["point"], axes[label[:-1] + "D"]["point"]
            assert e[0] < 0 < d[0] and near(e[1:], d[1:], 0.12), label
    assert axes["PataFE"]["point"][2] < 0 < axes["PataTE"]["point"][2] and axes["Cabeca"]["point"][2] < -0.3 and axes["Rabo"]["point"][2] > 0.7
    (x0, _, z0), (x1, y1, z1) = box(points(m))
    alto, comprido, largo = MEDIDAS[name]
    assert abs(y1 - alto) <= 0.06 and abs(z1 - z0 - comprido) <= 0.2 and x1 - x0 <= largo, (y1, z1 - z0, x1 - x0)


@pytest.mark.parametrize("name", sorted(CAES))
def test_dog_points(name):
    """A boca fica na ponta do focinho, logo atrás do nariz, e a altura do ombro é a das patas da frente."""
    Caes = caes()
    m, ponto = feito(name), Caes.PONTOS[name]
    pares = [("Cabeca", ponto["boca"])] + list(ponto.get("bocas", {}).items())
    for label, (x, y, z) in pares:
        cabeca = {"Cabeca": ("Cabeca", "Boca")}.get(label) or (label.replace("Boca", "Cabeca"), label.replace("Cabeca", "Boca"))
        perto = [p for p in points(m, *cabeca) if abs(p.x - x) < 0.3 and abs(p.y - y) < 0.35]
        assert perto and -0.2 <= min(p.z for p in perto) - z <= 0.05, (label, z, min((p.z for p in perto), default=None))
    assert 0.4 <= ponto["ombro"] / MEDIDAS[name][0] <= 0.75
    assert ponto["solto"][0] in Caes.JUNTAS[name] and set(Caes.ORELHA[name]) == {"OrelhaE", "OrelhaD"}


def _arvore(faces):
    from mathutils.bvhtree import BVHTree

    pts, polys = [], []
    for f in faces:
        polys.append(list(range(len(pts), len(pts) + len(f))))
        pts += f
    return BVHTree.FromPolygons(pts, polys)


@pytest.mark.parametrize("name", sorted(CAES))
def test_eyelid_covers_the_eye_and_hides_when_open(name):
    """De frente: fechada, a pálpebra tapa o olho inteiro; aberta (OLHO_ABRE), some por baixo da testa e sobra o olho."""
    Caes = caes()
    from mathutils import Vector

    m = feito(name)
    tinta = tuple(Caes.TINTA)
    for label in [x for x in Caes.JUNTAS[name] if x.startswith("Olho")]:
        cabeca = pai(name, label)
        dele = [f for g in m.groups.values() if g["label"] == cabeca for f in [[v.co.copy() for v in f.verts] for f in g["bm"].faces]]
        testa = _arvore(dele)
        tampa = [[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] == label for f in g["bm"].faces]
        # a pupila (ou as duas): os pontos de tinta da cabeça que ficam logo atrás da pálpebra, e que aparecem de frente
        lo, hi = box([p for f in tampa for p in f])
        fechada, longe = _arvore(tampa), Vector((0, 0.06, -1)).normalized() * 6
        olho = [v.co.copy() for g in m.groups.values() if g["label"] == cabeca and tuple(g["color"]) == tinta for v in g["bm"].verts
                if lo[0] < v.co.x < hi[0] and abs(v.co.y - (lo[1] + hi[1]) / 2) < 0.4 * (hi[1] - lo[1]) and fechada.find_nearest(v.co)[3] < 0.06]
        olho = [p for p in olho if (testa.ray_cast(p + longe, -longe.normalized())[0] - p).length < 0.03]
        assert len(olho) >= (16 if label.startswith("Olhos") else 8), (label, len(olho))
        for turn, coberto in ((0, True), (Caes.OLHO_ABRE, False)):
            gira = pose(name, {label: ("X", turn)})[label]
            tree = _arvore([[gira @ p for p in f] for f in tampa])
            hit = sum(tree.ray_cast(p + longe, -longe.normalized(), longe.length - 0.004)[0] is not None for p in olho)
            assert (hit == len(olho)) if coberto else (hit <= 0.2 * len(olho)), (label, turn, hit, len(olho))


GIROS = {
    "late": {"Boca": ("X", -32), "BocaE": ("X", -32), "BocaD": ("X", -32), "Cabeca": ("X", 14), "Rabo": ("X", -20)},
    "corre": {"PataFE": ("X", 35), "PataFD": ("X", -35), "PataTE": ("X", -35), "PataTD": ("X", 35), "Rabo": ("Y", 35)},
    "vira": {"Cabeca": ("Y", 35), "CabecaE": ("Y", -35), "CabecaD": ("Y", 35), "Rabo": ("Y", -35)},
    "sobe": {"Cabeca": ("X", 35), "CabecaE": ("X", 35), "CabecaD": ("X", 35)},
    "baixa": {"Cabeca": ("X", -35), "CabecaE": ("X", -35), "CabecaD": ("X", -35)},
}


@pytest.mark.parametrize("name", sorted(CAES))
def test_no_hole_when_a_joint_turns(name):
    """No modelo que vai para o Roblox (já sem as faces escondidas), quase nenhum raio dá no verso de uma face, com cada junta girada 35 graus."""
    Caes = caes()
    import hidden
    from mathutils import Matrix, Vector

    m = feito(name)
    objects = m.realize()
    m.lighten(objects)
    volta = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # do quadro do Blender para o do Roblox
    faces = [(o.name.split("_")[0], [volta @ o.data.vertices[i].co for i in p.vertices]) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    abre = {x: ("X", Caes.OLHO_ABRE) for x in Caes.JUNTAS[name] if x.startswith("Olho")}
    levanta = Caes.ORELHA[name]
    for nome, giros in GIROS.items():
        giros = {k: v for k, v in (abre | giros | (levanta if nome == "late" else {})).items() if k in Caes.JUNTAS[name]}
        gira = pose(name, giros)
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


# ------------------------------------------------------------------------------------------------------------------------------ as peças soltas


def test_loose_pieces():
    """O pano pendura da origem (os dentes) para baixo; o osso fica deitado em X com a origem no meio."""
    lo, hi = box(points(feito("PanoCalca")))
    assert 1.2 <= hi[0] - lo[0] <= 1.6 and lo[1] <= -1.2 and 0 <= hi[1] <= 0.15 and hi[2] - lo[2] <= 0.4, (lo, hi)
    lo, hi = box(points(feito("OssoCao")))
    assert 1.5 <= hi[0] - lo[0] <= 1.7 and near([(a + b) / 2 for a, b in zip(lo, hi)], (0, 0, 0), 0.02), (lo, hi)


def test_box_flaps_open():
    """A caixa de 4,4: as abas giram em Z na beirada (x -2,2 e +2,2), tapam a boca fechadas e deixam a boca livre abertas."""
    caes()
    from mathutils import Matrix, Vector

    m = feito("CaixaPet")
    assert labels("CaixaPet") == {"Caixa", "TampaE", "TampaD"}
    axes = rows()["CaixaPet"]["spin_axes"]
    assert near(axes["TampaE"]["point"], (-2.2, 4.34, 0), 0.06) and near(axes["TampaD"]["point"], (2.2, 4.34, 0), 0.06)
    assert all(near(axes[k]["axis"], (0, 0, 1), 1e-6) for k in ("TampaE", "TampaD"))
    lo, hi = box(points(m, "Caixa"))
    assert 4.3 <= hi[0] - lo[0] <= 4.5 and 4.2 <= hi[1] <= box(points(m))[1][1] <= 4.45 and hi[2] <= 2.25, (lo, hi)
    tampas = {k: [[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] == k for f in g["bm"].faces] for k in ("TampaE", "TampaD")}
    for abre in (0, 140):
        faces = []
        for k, sinal in (("TampaE", 1), ("TampaD", -1)):
            at = Matrix.Translation(Vector(axes[k]["point"]))
            gira = at @ Matrix.Rotation(math.radians(sinal * abre), 4, "Z") @ at.inverted()
            faces += [[gira @ p for p in f] for f in tampas[k]]
        tree = _arvore(faces)
        olhos = [Vector((x / 10, 9, z / 10)) for x in range(-18, 19, 4) for z in range(-18, 19, 4)]
        tapa = sum(tree.ray_cast(p, Vector((0, -1, 0)))[0] is not None for p in olhos)
        assert tapa >= 0.9 * len(olhos) if abre == 0 else tapa == 0, (abre, tapa, len(olhos))
    # aberta, o fundo aparece
    caixa = _arvore([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] == "Caixa" for f in g["bm"].faces])
    fundo = caixa.ray_cast(Vector((0.3, 9, 0.3)), Vector((0, -1, 0)))
    assert fundo[0] is not None and fundo[0].y < 0.3 and fundo[1].y > 0.9


# -------------------------------------------------------------------------------------------------------------------------------- as casinhas


@pytest.mark.parametrize("name", sorted(CASINHAS))
def test_houses(name):
    """Cabem na medida, a porta deixa ver lá dentro e a Placa é uma tábua chata de 2,6 x 0,8, virada para -Z, no lugar que o relatório diz."""
    caes()
    import Casinhas
    from mathutils import Vector

    m = feito(name)
    assert {"Casa", "Placa"} <= labels(name) <= {"Casa", "Placa", "Perto"}
    (x0, _, z0), (x1, y1, z1) = box(points(m))
    assert -2.82 <= x0 and x1 <= 2.82 and -3.2 <= z0 and z1 - z0 <= 6 and 4.8 <= y1 <= 6.2, (x0, x1, y1, z0, z1)
    face = max((f for g in m.groups.values() if g["label"] == "Placa" for f in g["bm"].faces if f.normal.z < -0.999), key=lambda f: f.calc_area())
    assert face.calc_area() > 1.6, face.calc_area()
    meio, giro = Casinhas.PLACA[name], Casinhas.GIRO[name]
    assert near(face.calc_center_bounds(), meio, 0.03), (face.calc_center_bounds(), meio)
    a = math.radians(giro)
    ao_longo = [p.x * math.cos(a) + p.y * math.sin(a) for p in points(m, "Placa")]
    em_pe = [p.y * math.cos(a) - p.x * math.sin(a) for p in points(m, "Placa")]
    assert abs(max(ao_longo) - min(ao_longo) - 2.6) <= 0.03 and abs(max(em_pe) - min(em_pe) - 0.8) <= 0.03
    # nada na frente da tábua, e ela fica em cima da porta
    tudo = _arvore([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] != "Pivot" for f in g["bm"].faces])
    for u in (-1.15, 0, 1.15):
        for v in (-0.28, 0, 0.28):
            p = Vector((meio[0] + u * math.cos(a) - v * math.sin(a), meio[1] + v * math.cos(a) + u * math.sin(a), -9))
            hit = tudo.ray_cast(p, Vector((0, 0, 1)))[0]
            assert hit is not None and abs(hit.z - meio[2]) <= 0.02, (u, v, hit)
    porta = tudo.ray_cast(Vector((0, 1.2, -9)), Vector((0, 0, 1)))[0]
    assert porta is not None and porta.z > meio[2] + 1.5, porta


def test_houses_glow():
    """A luzinha vermelha da guarita e as duas tochas do castelo são Neon."""
    assert [p for p in rows()["CasinhaCao4"]["parts"] if p == "Casa_FF2B3A_Neon"]
    assert len([p for p in rows()["CasinhaCao5"]["parts"] if p.startswith("Casa_") and p.endswith("_Neon")]) >= 2


# ------------------------------------------------------------------------------------------------------------------------------ as figurinhas


@pytest.mark.parametrize("name", FIGURINHAS)
def test_stickers(name):
    """512 x 512, fundo transparente, o desenho inteiro dentro do quadro e grande, e o nome esperando a ID no AssetIds."""
    from PIL import Image

    with Image.open(os.path.join(HERE, "..", "art", "icons", name + ".png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 420, (x0, y0, x1, y1)
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        assert re.search(rf'^\t{name} = "', f.read(), re.M), f"{name} falta no AssetIds"
