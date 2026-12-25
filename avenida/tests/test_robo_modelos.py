"""Os modelos do Delegado Robô (art/blender/Robo.py): o peso e os rótulos do contrato, as juntas que o código gira, as poses das cenas (o pé que apoia
fica no chão), a portinha na frente da bateria, o buraco do tamanho do pé, o mini montado com as cinco peças e os ícones."""
import importlib
import json
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")

ROBO = {"Quadril", "Tronco", "Cabeca", "Bigode", "Sirene", "Portinha", "Bateria", "OmbroE", "AntebracoE", "Rosquinheira", "OmbroD", "AntebracoD", "Cassetete",
        "CoxaE", "CanelaE", "PeE", "CoxaD", "CanelaD", "PeD", "PortaSolta"}
PECAS = {"PecaSirene": "Sirene", "PecaDistintivo": "Distintivo", "PecaBigode": "Bigode", "PecaBateria": "Bateria", "PecaPezinho": "Pezinho"}
# nome -> (triângulos no jogo, os rótulos que o código procura)
CONTRATO = {
    "DelegadoRobo": (15000, ROBO),
    "Rosquinha": (400, {"Rosquinha"}),
    "BuracoPe": (500, {"Buraco", "Lasca", "Tinta"}),
    "Rachadura": (300, {"Buraco", "Lasca"}),
    "MiniDelegado": (2500, {"Tronco", "Cabeca", "OmbroE", "AntebracoE", "OmbroD", "AntebracoD"} | set(PECAS.values())),
    **{name: (350, {label}) for name, label in PECAS.items()},
}
ICONES = ["robo", "peca_sirene", "peca_distintivo", "peca_bigode", "peca_bateria", "peca_pezinho"]


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_FEITOS = {}


def _script():
    pytest.importorskip("bpy")
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    return importlib.import_module("Robo")


def _model(name):
    robo = _script()
    if not _FEITOS:
        _FEITOS.update({m.name: m for m in robo.build()})
    return _FEITOS[name]


def _mesh(name):
    """O modelo como desenhado: rótulo -> os pontos dele, no quadro do modelo (sem o ponto do pivô)."""
    rows = {}
    for g in _model(name).groups.values():
        if g["label"] != "Pivot":
            rows.setdefault(g["label"], []).extend(v.co.copy() for v in g["bm"].verts)
    return rows


def _box(pts):
    return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


def _all(mesh):
    return [p for pts in mesh.values() for p in pts]


def _posed(mesh, juntas, pose):
    """Os pontos de cada rótulo na pose: a conta do CFrame.Angles do Roblox (X vezes Y vezes Z) em volta da junta, no quadro do pai."""
    from mathutils import Matrix

    def angles(rx, ry, rz):
        return Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rz), 4, "Z")

    raiz = pose.get("Raiz", (0, 0, 0, 0, 0, 0))
    root = Matrix.Translation(raiz[3:]) @ Matrix.Translation((0, pose.get("Sobe", 0), 0)) @ angles(*raiz[:3])

    def frame(label):
        parent, point = juntas[label]
        base = frame(parent) if parent else root
        return base @ Matrix.Translation(point) @ angles(*pose.get(label, (0, 0, 0))) @ Matrix.Translation([-v for v in point])

    return {label: [frame(label) @ p for p in pts] for label, pts in mesh.items()}


def _low(pts):
    return min(p[1] for p in pts)


@pytest.mark.parametrize("name", CONTRATO)
def test_models_follow_the_contract(name):
    limit, labels = CONTRATO[name]
    row = _rows()[name]
    assert row["script"] == "Robo.py" and row["triangles"] <= row["drawn"] <= limit and row["limit"] == limit, (name, row["triangles"], row["drawn"])
    assert row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0], name
    assert labels == {p.split("_")[0] for p in row["parts"]} - {"Pivot"}, (name, row["parts"])
    assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000, name
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        assert re.search(rf"^\t{name} = \d+,", f.read(), re.M), f"{name} falta no Config.Models"


def test_script_builds_what_models_json_says():
    _script()
    import build_all

    assert "Robo" in build_all.SCRIPTS
    assert {r["name"] for r in _rows().values() if r["script"] == "Robo.py"} == set(CONTRATO)
    for name in CONTRATO:
        now, row = _model(name).stats(), _rows()[name]
        assert now["triangles"] == row["drawn"], name
        for key in ("parts", "part_centers", "min", "max", "spin_axes"):
            assert now.get(key) == row.get(key), (name, key)


@pytest.mark.parametrize("name,tabela", [("DelegadoRobo", "JUNTAS"), ("MiniDelegado", "JUNTAS_MINI")])
def test_joints(name, tabela):
    """As juntas do models.json são as da tabela, todo rótulo tem a dele, o ponto fica dentro (ou na beirada) da peça, E é o lado -X e D o lado +X."""
    juntas = getattr(_script(), tabela)
    axes, mesh = _rows()[name]["spin_axes"], _mesh(name)
    assert set(juntas) == set(mesh) == set(axes)
    folga = 0.7 if name == "DelegadoRobo" else 0.12
    for label, (parent, point) in juntas.items():
        assert parent is None or parent in juntas, label
        assert axes[label]["point"] == pytest.approx(list(point), abs=1e-3), label
        lo, hi = _box(mesh[label])
        assert all(lo[k] - folga <= point[k] <= hi[k] + folga for k in range(3)), (label, point, lo, hi)
        if label[-1] in "ED" and label[:-1] + "E" in juntas and label[:-1] + "D" in juntas:
            assert (point[0] < 0) == (label[-1] == "E"), label


def test_he_is_24_tall_and_fits_the_road():
    """24 studs do chão ao topo da sirene, os dois pés no chão, e parado ele cabe na pista de 48 com folga para a gente correr em volta."""
    mesh = _mesh("DelegadoRobo")
    lo, hi = _box(_all(mesh))
    assert abs(lo[1]) < 0.02 and hi[1] == pytest.approx(24, abs=0.05) and hi[0] - lo[0] < 30, (lo, hi)
    assert max(p[1] for p in mesh["Sirene"]) == hi[1]
    assert abs(_low(mesh["PeE"])) < 0.02 and abs(_low(mesh["PeD"])) < 0.02
    assert max(p[0] for p in mesh["PeE"]) < 0 < min(p[0] for p in mesh["PeD"])


def test_poses_keep_the_feet_on_the_ground():
    """As poses só citam peças que existem. O pé que apoia encosta no chão; preso, o esquerdo afunda no buraco; caído, ele deita em cima do asfalto."""
    robo = _script()
    mesh = _mesh("DelegadoRobo")
    assert {"parado", "pisada", "preso", "bravo", "caindo", "aterrissa", "continencia", "caido"} <= set(robo.POSES)
    for name, pose in robo.POSES.items():
        assert set(pose) <= ROBO | {"Sobe", "Raiz"}, name
        now = _posed(mesh, robo.JUNTAS, pose)
        left, right, all_low = _low(now["PeE"]), _low(now["PeD"]), _low(_all(now))
        if name in ("parado", "bravo", "aterrissa", "continencia"):
            assert abs(left) < 0.12 and abs(right) < 0.12, (name, left, right)
        elif name == "pisada":
            assert left > 4 and abs(right) < 0.12, (name, left, right)
        elif name == "preso":
            assert -1.5 < left < -0.9 and abs(right) < 0.12, (name, left, right)
        elif name == "caindo":
            assert all_low > 6, (name, all_low)
        assert all_low > -0.15 or name == "preso", (name, all_low)
    assert max(p[1] for p in _all(_posed(mesh, robo.JUNTAS, robo.POSES["caido"]))) < 14, "caído, ele fica deitado"


def test_the_little_door_hides_the_battery_until_it_opens():
    """Fechada, a Portinha cobre a Bateria inteira por trás; aberta (a pose do pé preso), a bateria fica livre para bater."""
    robo = _script()
    mesh = _mesh("DelegadoRobo")
    (blo, bhi), (dlo, dhi) = _box(mesh["Bateria"]), _box(mesh["Portinha"])
    assert dlo[0] <= blo[0] and dhi[0] >= bhi[0] and dlo[1] <= blo[1] and dhi[1] >= bhi[1] and dhi[2] > bhi[2], (blo, bhi, dlo, dhi)
    aberta = robo.POSES["preso"]["Portinha"]
    now = _posed(mesh, robo.JUNTAS, {"Portinha": aberta})
    assert max(p[0] for p in now["Portinha"]) < blo[0] + 0.3, "aberta, a porta sai da frente da bateria"
    assert any(p.startswith("Bateria_") and p.endswith("_Neon") for p in _rows()["DelegadoRobo"]["parts"]), "a bateria pisca"


def test_siren_has_one_red_and_one_blue_light():
    """O código pisca as duas luzes separando as peças de néon pela cor."""
    for name in ("DelegadoRobo", "MiniDelegado"):
        lights = [p.split("_")[1] for p in _rows()[name]["parts"] if p.startswith("Sirene_") and p.endswith("_Neon")]
        assert len(lights) == 2 and sum(int(c[:2], 16) > int(c[4:], 16) for c in lights) == 1, (name, lights)


def test_smoke_and_doughnut_points():
    """ESCAPE é a boca dos dois canos e BOCA a ponta do lança-rosquinha: os pontos ficam no desenho, do lado certo."""
    robo = _script()
    mesh = _mesh("DelegadoRobo")
    for side, point in robo.ESCAPE.items():
        assert (point[0] < 0) == (side == "E") and point[2] > 2
        assert min(math.dist(point, p) for p in mesh["Tronco"]) < 0.8, side
    lo, hi = _box(mesh["Rosquinheira"])
    assert all(lo[k] - 0.3 <= robo.BOCA[k] <= hi[k] + 0.3 for k in range(3)) and robo.BOCA[1] < (lo[1] + hi[1]) / 2, (lo, hi)


def test_the_hole_is_the_size_of_the_foot():
    """O pé preso entra no BuracoPe: a boca do buraco é maior que o pé, nada dele passa do joelho, e tudo nasce rente ao asfalto."""
    lo, hi = _box(_mesh("DelegadoRobo")["PeE"])
    hole = _mesh("BuracoPe")
    hlo, hhi = _box(hole["Buraco"])
    assert hhi[0] - hlo[0] > (hi[0] - lo[0]) and hhi[2] - hlo[2] > (hi[2] - lo[2]), (hlo, hhi, lo, hi)
    for name, tall, wide in (("BuracoPe", 1.8, 14), ("Rachadura", 1.4, 24)):
        blo, bhi = _box(_all(_mesh(name)))
        assert -0.2 < blo[1] <= 0.05 and bhi[1] < tall and max(bhi[0] - blo[0], bhi[2] - blo[2]) < wide, (name, blo, bhi)


def test_doughnut_rolls():
    """Redonda para rolar: a largura e o comprimento iguais, o furo no meio, a cobertura para cima."""
    lo, hi = _box(_mesh("Rosquinha")["Rosquinha"])
    assert hi[0] - lo[0] == pytest.approx(hi[2] - lo[2], rel=0.05) and hi[1] - lo[1] < (hi[0] - lo[0]) / 2, (lo, hi)
    assert min(math.hypot(p[0], p[2]) for p in _mesh("Rosquinha")["Rosquinha"]) > 0.4


def test_the_mini_wears_the_five_pieces():
    """2,6 studs, em pé no chão; cada peça que a pessoa junta tem o rótulo dela no mini (some e aparece sozinha); as poses só citam peças que existem."""
    robo = _script()
    mesh = _mesh("MiniDelegado")
    lo, hi = _box(_all(mesh))
    assert abs(lo[1]) < 0.02 and hi[1] == pytest.approx(2.6, abs=0.05), (lo, hi)
    assert {"guarda", "continencia"} <= set(robo.POSES_MINI)
    for pose in robo.POSES_MINI.values():
        assert set(pose) <= set(robo.JUNTAS_MINI) | {"Sobe"}
    now = _posed(mesh, robo.JUNTAS_MINI, robo.POSES_MINI["continencia"])
    (hlo, hhi), hand = _box(now["Cabeca"]), now["AntebracoD"]
    assert max(p[1] for p in hand) > hlo[1] + 0.5 * (hhi[1] - hlo[1]), "a mão chega na testa"
    for name, label in PECAS.items():
        plo, phi = _box(_mesh(name)[label])
        assert 1.5 < max(phi[k] - plo[k] for k in range(3)) < 3.4, (name, plo, phi)


@pytest.mark.parametrize("name", CONTRATO)
def test_light_and_solid(name):
    """O modelo exportado é o do models.json e, de fora, quase nenhum raio dá no verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    m = _model(name)
    import hidden
    from mathutils import Vector

    objects = m.realize()
    m.lighten(objects)
    count = sum(len(o.data.polygons) for o in objects)
    assert abs(count - _rows()[name]["triangles"]) <= max(3, 0.005 * count), (count, _rows()[name]["triangles"])
    triangles = [tuple(o.data.vertices[i].co.copy() for i in p.vertices) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    soup = hidden.Soup(triangles)
    lo = Vector([min(p[k] for p in soup.points) for k in range(3)])
    hi = Vector([max(p[k] for p in soup.points) for k in range(3)])
    rng, back, total = random.Random(7), [], 0
    for _ in range(6000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        if hidden.on_floor(name):
            way.z = abs(way.z)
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
    assert total > 5000 and len(back) <= 0.006 * total, f"{len(back)} de {total} raios no verso: {back[:12]}"


@pytest.mark.parametrize("name", ICONES)
def test_icons(name):
    """256 x 256, fundo transparente, o desenho inteiro dentro do quadro, e o nome na lista de imagens."""
    from PIL import Image

    with Image.open(os.path.join(AVENIDA, "art", "icons", name + ".png")) as im:
        assert im.size == (256, 256) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (255, 0), (0, 255), (255, 255)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 1 and y0 >= 1 and x1 <= 255 and y1 <= 255 and max(x1 - x0, y1 - y0) >= 200
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "AssetIds.luau"), encoding="utf-8") as f:
        assert re.search(rf'^\t{name} = "', f.read(), re.M), f"{name} falta no AssetIds"
