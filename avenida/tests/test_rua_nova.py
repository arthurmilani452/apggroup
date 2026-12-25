"""A rua nova: os modelos do chão (art/blender/RuaNova.py) e o asfalto de cada zona (art/checker/asfalto.py). O que o mapa precisa para encaixar as
peças: os nomes e os rótulos que a âncora repinta, as medidas, a mesma ponta em todo pedaço de meio-fio, a carreira montada sem fresta nenhuma para quem
passa, a tinta rente ao chão e as imagens que repetem sem emenda."""
import functools
import importlib
import importlib.util
import math
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
CHECKER = os.path.join(AVENIDA, "art", "checker")
sys.path.insert(0, BLENDER)

CURB, CORNER, PIECE = 220, 160, 500  # os tetos do contrato: o pedaço de 20 studs, a quina e o resto
STONE = {"Pedra", "Sarjeta"}
SQUARE = STONE | {"Asfalto", "Calcada", "Raio"}
# modelo: (teto de triângulos, os rótulos dele)
MODELS = {
    "RuaMeioFio": (CURB, STONE | {"Racha"}), "RuaMeioFioCurto": (CURB, STONE), "RuaMeioFioQuina": (CORNER, SQUARE),
    "RuaMeioFioNeon": (CURB, STONE | {"Friso"}), "RuaMeioFioCurtoNeon": (CURB, STONE | {"Friso"}), "RuaMeioFioQuinaNeon": (CORNER, SQUARE | {"Friso"}),
    "RuaMeioFioNobre": (CURB, STONE | {"Filete"}), "RuaMeioFioCurtoNobre": (CURB, STONE | {"Filete"}), "RuaMeioFioQuinaNobre": (CORNER, SQUARE | {"Filete"}),
    "RuaRampa": (PIECE, STONE | {"Azul", "Simbolo", "Tatil"}),
    "RuaBocaLobo": (PIECE, STONE | {"Agua", "Brilho", "Escuro", "Grade", "Bicho", "Olhos", "Focinho"}),
    "RuaAgua": (160, {"Agua", "Brilho", "Papel"}),
    "RuaBueiro": (PIECE, {"Aro", "Tampa", "Relevo", "Moeda"}), "RuaLombada": (PIECE, {"Amarelo", "Preto", "Gasto"}), "RuaTachao": (80, {"Tachao", "Vidrinho"}),
    "RuaRemendo1": (220, {"Remendo", "Rolo", "Piche"}), "RuaRemendo2": (220, {"Remendo", "Piche"}), "RuaRemendo3": (220, {"Remendo", "Rolo", "Piche", "Registro"}),
    "RuaTrinca1": (160, {"Trinca"}), "RuaTrinca2": (200, {"Trinca"}), "RuaTrinca3": (200, {"Trinca", "Mato", "Flor", "Miolo"}),
    "RuaFaixa": (PIECE, {"Tinta"}), "RuaFaixaRua": (200, {"Tinta"}), "RuaFaixaGasta": (PIECE, {"Tinta", "Gasto"}), "RuaFaixaRuaGasta": (200, {"Tinta", "Gasto"}),
    "RuaSeta": (160, {"Tinta"}), "RuaDevagar": (PIECE, {"NomePt", "NomeEn"}),
}
# o que a peça ocupa no chão: (X de, X até, Z de, Z até, o alto), com a Pivot na origem. No meio-fio, o rejunte passa 0,14 da ponta (0,10 nos
# dois pedaços que o mapa estica), por dentro da pedra do vizinho, e a sarjeta começa em -1,50: 0,05 para dentro do asfalto, por baixo da beirada dele, que
# para em -1,45 (|z| = 23,00 no mapa)
PLACE = {
    "RuaMeioFio": (-10.1, 10.1, -1.50, 0.49, 0.457), "RuaMeioFioCurto": (-2.6, 2.6, -1.50, 0.49, 0.45),
    "RuaMeioFioQuina": (-0.05, 7.50, -7.50, 0.05, 0.45), "RuaRampa": (-3.14, 3.14, -1.50, 1.94, 0.45), "RuaBocaLobo": (-2.64, 2.64, -1.50, 0.64, 1.22),
    "RuaAgua": (-6.7, 6.6, -0.86, 0.05, 0.495), "RuaBueiro": (-1.4, 1.4, -1.4, 1.4, 0.155), "RuaLombada": (-1.5, 1.5, -23.0, 23.0, 0.457),
    "RuaTachao": (-0.23, 0.23, -0.25, 0.25, 0.16), "RuaRemendo1": (-2.95, 2.95, -1.9, 1.9, 0.05), "RuaRemendo2": (-1.87, 1.87, -1.5, 1.5, 0.05),
    "RuaRemendo3": (-1.06, 1.06, -5.45, 5.45, 0.076), "RuaTrinca1": (-3.6, 3.7, -1.7, 1.6, 0.05), "RuaTrinca2": (-2.3, 2.25, -1.75, 1.75, 0.05),
    "RuaTrinca3": (-2.6, 2.7, -1.4, 0.64, 0.725), "RuaFaixa": (-4.5, 4.5, -22.4, 22.4, 0.05), "RuaFaixaGasta": (-4.5, 4.5, -22.4, 22.4, 0.05),
    "RuaFaixaRua": (-3.5, 3.5, -6.2, 6.2, 0.05), "RuaFaixaRuaGasta": (-3.5, 3.5, -6.2, 6.2, 0.05), "RuaSeta": (-1.3, 1.3, -4.0, 4.0, 0.05),
    "RuaDevagar": (-4.89, 4.89, -2.5, 2.5, 0.05),
}
FLAT = {"Tinta", "NomePt", "NomeEn", "Remendo", "Rolo", "Piche", "Trinca", "Gasto"}  # o que é pintado, colado ou aberto no chão
ZONES = {"bairro": (112, 114, 124), "praia": (147, 143, 138), "deserto": (132, 110, 96), "neon": (110, 107, 147), "nobre": (128, 128, 139),
         "financeiro": (107, 112, 130)}  # a cor do meio de cada imagem: a do asfalto da quina e a base do remendo


def label(part):
    return part.split("_")[0]


@functools.lru_cache(maxsize=None)
def built():
    pytest.importorskip("bpy")
    return {m.name: m for m in importlib.import_module("RuaNova").build()}


def faces(name, spot=(0.0, 0.0), turn=0.0, stretch=1.0):
    """[(rótulo, pontos)] do modelo (sem a Pivot) no lugar do mapa: a Pivot em spot = (x, z), o giro em graus e quanto ele estica no comprimento."""
    c, s, k = math.cos(math.radians(turn)), math.sin(math.radians(turn)), stretch
    return [(g["label"], [(v.co.x * k * c + v.co.z * s + spot[0], v.co.y, v.co.z * c - v.co.x * k * s + spot[1]) for v in f.verts])
            for g in built()[name].groups.values() if g["label"] != "Pivot" for f in g["bm"].faces]


def tree_of(soup):
    """A árvore de raios de uma lista de faces (cada uma uma lista de pontos)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    points, polygons = [], []
    for face in soup:
        polygons.append(tuple(range(len(points), len(points) + len(face))))
        points += [Vector(p) for p in face]
    return BVHTree.FromPolygons(points, polygons)


# ------------------------------------------------------------------------------------------------- o contrato

@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    limit, labels = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py RuaNova)"
    assert row["script"] == "RuaNova.py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    parts = [p for p in row["parts"] if p != "Pivot"]
    assert {label(p) for p in parts} == labels and all(len(p.split("_")) in (2, 3) for p in parts), parts
    assert name in _config_models(), f"{name}: ponha {name} = 0 (ou a ID) no Config.Models"
    assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000


def test_script_builds_what_models_json_says():
    """O build_all monta este script e o que ele desenha hoje é o que está no models.json (e no FBX)."""
    pytest.importorskip("bpy")
    import build_all

    assert "RuaNova" in build_all.SCRIPTS and set(built()) == set(MODELS) == {n for n, r in rows().items() if r["script"] == "RuaNova.py"}
    for name, m in built().items():
        now, row = m.stats(), rows()[name]
        assert now["triangles"] == row["drawn"], name
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (name, key)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_every_piece_has_the_measure_of_the_map(name):
    """O que cada peça ocupa no chão é o combinado com o mapa (0,05 de folga), e nada afunda mais que o pé da pedra."""
    row = rows()[name]
    x0, x1, z0, z1, top = PLACE[name.replace("Neon", "").replace("Nobre", "")]
    got = (row["min"][0], row["max"][0], row["min"][2], row["max"][2])
    assert all(abs(a - b) <= 0.05 for a, b in zip(got, (x0, x1, z0, z1))), got
    assert abs(row["max"][1] - top) <= 0.01 and row["min"][1] >= -0.05, (row["min"][1], row["max"][1])


def test_the_word_on_the_road_has_one_mesh_per_language():
    """DEVAGAR e SLOW: a tela de cada um mostra só a palavra da língua dela (WorldSigns.localizeMesh), como nas entradas."""
    row = rows()["RuaDevagar"]
    assert set(row["languages"]) == {"Pt", "En"} and min(row["languages"].values()) > 60, row["languages"]


# ------------------------------------------------------------------------------------------------- o encaixe

@pytest.mark.parametrize("kind", ["", "Neon", "Nobre"])
def test_every_curb_piece_ends_in_the_same_cut(kind):
    """Todo pedaço de meio-fio acaba no mesmo corte (o CURB da pedra e a GUTTER da sarjeta): qualquer um encosta em qualquer um."""
    pytest.importorskip("bpy")
    import RuaNova as R

    pieces = {f"RuaMeioFio{kind}": 10.0, f"RuaMeioFioCurto{kind}": 2.5, f"RuaMeioFioQuina{kind}": None}
    if not kind:
        pieces.update(RuaRampa=3.0, RuaBocaLobo=2.5)
    for name, half in pieces.items():
        points = [(g, p) for g, face in faces(name) for p in face]
        if half is None:  # a quina: o caminho andado no meio da pedra e a distância até ela
            points = [(g, (R.RADIUS * math.atan2(x, -z), y, R.RADIUS - math.hypot(x, z))) for g, (x, y, z) in points if math.hypot(x, z) > 5]
            ends = (0.0, R.RADIUS * math.pi / 2)
        else:
            ends = (-half, half)
        for end in ends:
            for group, cut in (("Pedra", R.CURB), ("Sarjeta", [(z, y - dip) for (z, y), dip in zip(R.GUTTER, R.DIP)])):
                near = [(z, y) for g, (x, y, z) in points if g == group and abs(x - end) <= 0.4]
                for z, y in cut:
                    assert min((math.dist((z, y), p) for p in near), default=9) <= 0.002, (name, end, group, (z, y))


@pytest.mark.parametrize("kind", ["", "Neon", "Nobre"])
def test_no_gap_in_a_run_of_curb(kind):
    """Uma carreira montada como no mapa (o pedaço de 20, a rampa, a boca de lobo, o curto, a quina e a travessa, na medida e esticados como o
    builder/travessas.py faz) com o asfalto parando em |z| = 23,00, a calçada começando em 24,90 e o gramado da zona passando por baixo de tudo em y = 0:
    de nenhum olho de quem anda na rua ou na calçada se vê um buraco, o gramado ou o verso de uma face (que o Roblox não desenha)."""
    pytest.importorskip("bpy")
    from mathutils import Vector

    # a origem é o meio da curva: a avenida corre no X, com o meio-fio em z = -6, e a travessa no Z, em x = 6
    at, joints = 0.0, [0.0]
    long, short = f"RuaMeioFio{kind}", f"RuaMeioFioCurto{kind}"
    row = [(short, 5.0, 1.5), ("RuaBocaLobo", 5.0, 1.0), ("RuaRampa", 6.0, 1.0), (long, 20.0, 2.4), (short, 5.0, 1.0), (long, 20.0, 1.0)]
    placed = [(f"RuaMeioFioQuina{kind}", (0.0, 0.0), 0.0, 1.0), (short, (6.0, 2.5), -90.0, 1.0), (long, (6.0, 35.0), -90.0, 3.0)]
    for name, size, stretch in row:
        placed.append((name, (at - size * stretch / 2, -6.0), 0.0, stretch))
        at -= size * stretch
        joints.append(at)

    def slab(x0, x1, z0, z1, y):
        """O alto da chapa do mapa e os quatro lados dela."""
        ring = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
        sides = [[(ax, y, az), (ax, y - 1, az), (bx, y - 1, bz), (bx, y, bz)] for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1])]
        return [[(x, y, z) for x, z in ring], *sides]
    soup = [face for name, spot, turn, stretch in placed for _, face in faces(name, spot, turn, stretch)]
    soup += slab(-120, 60, -60, -7.45, 0.12) + slab(7.45, 60, -7.45, 60, 0.12)  # o asfalto da avenida e o da travessa
    soup += slab(-120, 0, -5.55, 60, 0.30) + slab(0, 5.55, 0, 60, 0.30)  # a calçada das duas
    grass = len(soup)
    soup.append([(-120, 0, -60), (-120, 0, 60), (60, 0, 60), (60, 0, -60)])
    tree, rng, holes, backs, total = tree_of(soup), random.Random(3), [], [], 40000
    for i in range(total):
        # um ponto do meio-fio (um em cada três, bem em cima de uma junta) e o olho de quem está em pé, no carro ou no pulo
        where = rng.random()
        if where < 0.55:  # (o último pedaço fica de fora: a ponta dele está aberta)
            x, z = rng.choice(joints[1:-2]) + rng.uniform(-0.12, 0.12) if i % 3 == 0 else rng.uniform(at + 15, 0), rng.uniform(-7.5, -5.5)
        elif where < 0.9:
            a, r = rng.uniform(0, math.pi / 2), rng.uniform(5.4, 8.5)
            x, z = r * math.sin(a), -r * math.cos(a)
        else:
            x, z = rng.uniform(5.5, 7.5), rng.uniform(0, 6)
        way, far, high = rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 22), rng.uniform(1.0, 11)
        eye = Vector((x + far * math.cos(way), high, z + far * math.sin(way)))
        look = (Vector((x, 0.12, z)) - eye).normalized()
        hit, normal, index, _ = tree.ray_cast(eye, look)
        if hit is None or index == grass:
            holes.append((round(x, 2), round(z, 2), tuple(round(c, 1) for c in eye)))
        elif look.dot(normal) > 0.02:
            backs.append((tuple(round(c, 2) for c in hit), tuple(round(c, 1) for c in eye)))
    assert not holes, holes[:12]
    assert len(backs) <= 0.001 * total, f"{len(backs)} de {total}: {backs[:12]}"  # (um raio raso que entra na junta e acerta a pedra do lado por dentro)


def test_corner_fills_its_square():
    """A quina cobre sozinha o quadrado de 7,45 da esquina: em volta o mapa só põe retângulos."""
    pytest.importorskip("bpy")
    from mathutils import Vector

    for kind in ("", "Neon", "Nobre"):
        tree = tree_of([face for _, face in faces(f"RuaMeioFioQuina{kind}")])
        for i in range(60):
            for k in range(60):
                x, z = 0.02 + 7.41 * i / 59, -(0.02 + 7.41 * k / 59)
                if min(x, -z) < 0.2 and 5.4 < math.hypot(x, z) < 6.5:
                    continue  # a meia junta das duas pontas: quem fecha é o rejunte do pedaço do lado
                hit, normal, _, _ = tree.ray_cast(Vector((x, 3, z)), Vector((0, -1, 0)))
                assert hit is not None and normal.y > 0, (kind, x, z)
                assert hit.y >= -0.03 and (abs(math.hypot(x, z) - 6) > 0.1 or hit.y > 0.3), (kind, x, z, hit.y)


# ------------------------------------------------------------------------------------------------- o que fica no asfalto

def test_what_lies_on_the_road_is_flat_and_looks_up():
    """A tinta, o remendo e a trinca: um tico acima do asfalto (nada que tropece ou que cintile com ele), toda face virada para cima."""
    pytest.importorskip("bpy")
    from mathutils import Vector

    for name in MODELS:
        if name == "RuaLombada" or name.startswith(("RuaMeioFio", "RuaRampa", "RuaBoca", "RuaAgua", "RuaBueiro", "RuaTachao")):
            continue
        for group, face in faces(name):
            if group not in FLAT:
                continue
            a, b, c = (Vector(p) for p in face[:3])
            assert (b - a).cross(c - a).normalized().y > 0, (name, group, face)  # (a beirada da letra é quase em pé)
            assert -0.021 <= min(p[1] for p in face) and max(p[1] for p in face) <= 0.0501, (name, group, face)
        tops = [max(p[1] for p in face) for group, face in faces(name) if group in FLAT]
        assert min(tops) >= 0.007, name


def test_the_arrow_and_the_word_read_forward():
    """A seta aponta para a frente (-Z) e a palavra se lê andando para a frente: as letras vão da esquerda (-X) para a direita e o pé delas fica em +Z."""
    pytest.importorskip("bpy")
    tip = [p for _, face in faces("RuaSeta") for p in face if p[2] < -3.8]
    tail = [p for _, face in faces("RuaSeta") for p in face if p[2] > 3.8]
    assert tip and max(abs(p[0]) for p in tip) < 0.15 and tail and max(abs(p[0]) for p in tail) > 0.35
    slow = [p for group, face in faces("RuaDevagar") if group == "NomeEn" for p in face]
    left, right = min(p[0] for p in slow), max(p[0] for p in slow)
    # o L, a segunda letra: a perna em pé do lado esquerdo e a barra no pé, em +Z (no alto dela, só a perna)
    letters = [p for p in slow if left + 0.27 * (right - left) < p[0] < left + 0.44 * (right - left)]
    high = [p[0] for p in letters if p[2] < -1.5]
    low = [p[0] for p in letters if p[2] > 1.5]
    assert high and low and max(low) - min(low) > 1.6 * (max(high) - min(high)), (high, low)
    assert min(high) - min(low) < 0.4, "a perna do L fica à esquerda"


# ------------------------------------------------------------------------------------------------- as imagens do asfalto e as cores de cada zona

def test_asphalt_pictures():
    """Uma imagem de 512 px por zona, a que o script desenha: repete sem emenda nos dois sentidos, é discreta e a cor do meio é a que a quina usa."""
    np = pytest.importorskip("numpy")
    from PIL import Image

    sys.path.insert(0, CHECKER)
    import asfalto

    assert set(asfalto.IMAGES) == {f"asfalto_{zone}" for zone in ZONES} and asfalto.SIZE == 512 and asfalto.TILE == 16.0
    for zone, mean in ZONES.items():
        path = os.path.join(CHECKER, f"asfalto_{zone}.png")
        saved = Image.open(path).convert("RGB")
        assert saved.size == (512, 512) and os.path.getsize(path) < 230_000, zone
        a = np.asarray(saved).astype(float)
        drawn = np.clip(asfalto.IMAGES[f"asfalto_{zone}"]().round(), 0, 255)
        assert np.abs(a - drawn).mean() < 2.5, (zone, "o PNG não é o que o script desenha (rode o asfalto.py)")
        light = ((a / 255) ** 2.2).mean((0, 1)) ** (1 / 2.2) * 255
        assert np.abs(light - np.array(mean)).max() <= 1, (zone, light)
        for axis in (0, 1):  # a emenda: da última linha para a primeira muda tanto quanto de uma linha para a outra lá dentro
            seam = np.abs(np.take(a, 0, axis) - np.take(a, -1, axis)).mean()
            inside = np.abs(np.diff(a, axis=axis)).mean((1 - axis, 2))
            assert seam <= inside.max() * 1.05, (zone, axis, seam, inside.max())
        # discreta: em quadros de 2 studs nenhum foge muito da cor do meio (nada que marque a repetição de longe)
        blocks = a.mean(2).reshape(8, 64, 8, 64).mean((1, 3))
        assert blocks.std() <= 9 and np.abs(blocks - blocks.mean()).max() <= 26, (zone, blocks.std(), np.abs(blocks - blocks.mean()).max())


def test_the_proof_street_paints_labels_that_exist():
    """As cores por zona da rua de prova (tools/preview/rua.py), que o mapa copia: todo rótulo que ela pinta existe na peça, e o asfalto da quina é a cor
    do meio da imagem da zona."""
    spec = importlib.util.spec_from_file_location("rua_de_prova", os.path.join(AVENIDA, "tools", "preview", "rua.py"))
    rua = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rua)
    assert set(rua.PALETTE) == set(ZONES)
    for zone, (_, walk, _, road, paint, sun) in rua.PALETTE.items():
        assert tuple(int(road[i:i + 2], 16) for i in (0, 2, 4)) == ZONES[zone], zone
        assert os.path.exists(os.path.join(CHECKER, walk[0] + ".png")) and len(sun) == 2
        kind = {"neon": "Neon", "nobre": "Nobre"}.get(zone, "")
        known = MODELS[f"RuaMeioFio{kind}"][1] | MODELS["RuaAgua"][1]
        assert set(paint) <= known and {"Pedra", "Sarjeta", "Agua", "Brilho"} <= set(paint), (zone, set(paint) - known)
    assert set(rua.TAR) == {"Remendo", "Rolo", "Piche", "Trinca"}
    world = {"lighting": {}, "zones": []}
    for zone in ZONES:
        used = {s["name"] for s in rua.scene(zone, world)["swaps"]}
        assert used <= set(rows()), (zone, used - set(rows()))
        assert len([n for n in used if n in MODELS]) >= 17, zone
