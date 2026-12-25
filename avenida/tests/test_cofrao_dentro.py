"""Os modelos do Banco Cofrão por dentro (art/blender/CofraoDentro.py): os limites e o registro, a porta que abre sem raspar na parede (as trancas,
o volante e o disco no eixo certo), a furadeira que encosta nela, as pilhas que somem em degraus, o tubo que cabe no furo da fachada, o saguão que
deixa livres a rua, a passagem e o caminho da porta, e o robô vestido no R15."""
import importlib
import json
import math
import os
import re
import struct
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import AVENIDA, BLENDER, rows  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

sys.path.insert(0, BLENDER)

SCRIPT = "CofraoDentro"
# nome: limite de triângulos
MODELS = {
    "CofraoSaguao": 10000, "CofraoSala": 8000, "CofraoMontanha": 2400, "CofraoPorta": 5000, "CofraoParede": 3000, "CofraoTubo": 3000, "CofraoFuradeira": 2500,
    "CofraoRelogio": 1500, "CofraoPilhaNota": 500, "CofraoPilhaMoeda": 500, "CofraoPilhaOuro": 500,
    "CofraoRoboCorpo": 1500, "CofraoRoboBase": 230, "CofraoRoboBraco": 290, "CofraoRoboMao": 330, "CofraoRoboPerna": 150, "CofraoRoboPe": 310,
}
# quantas vezes cada peça aparece num robô
ROBOT = {"CofraoRoboCorpo": 1, "CofraoRoboBase": 1, "CofraoRoboBraco": 4, "CofraoRoboMao": 2, "CofraoRoboPerna": 4, "CofraoRoboPe": 2}
# o teto do robô inteiro. Ele pesa 4.539 e só existe durante o golpe: os dois (9.078) por cima da vista mais cheia da zona 6 (332.859, medida na
# cópia junta em 25/12) dão 341.937 triângulos, de 600.000 que o test_swap_triangle_budget deixa (VIEW_CAP)
ROBOT_LIMIT = 4600
# em volta do eixo da dobradiça: até BARREL é o cano, que gira nele mesmo, meio enterrado na parede; até HINGE, a raiz das duas alças, presa nele
BARREL, HINGE = 1.12, 2.15
# desenhados no lugar deles no quadro do prédio (a Pivot é a soleira da porta da rua)
IN_PLACE = {"CofraoSaguao", "CofraoSala", "CofraoMontanha", "CofraoParede", "CofraoTubo"}


@pytest.fixture(scope="module")
def built():
    pytest.importorskip("bpy")
    return {m.name: m for m in importlib.import_module(SCRIPT).build()}


@pytest.fixture(scope="module")
def art():
    pytest.importorskip("bpy")
    return importlib.import_module(SCRIPT)


def _verts(model, *labels):
    """Os pontos do modelo (só os rótulos pedidos), menos os da Pivot."""
    return [v.co.copy() for g in model.groups.values() if not g.get("exact") and (not labels or g["label"] in labels) for v in g["bm"].verts if v.link_faces]


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {SCRIPT})"
    assert row["script"] == SCRIPT + ".py" and row["pivot"] is True and "Pivot" in row["parts"]
    assert row["limit"] == MODELS[name] and row["triangles"] <= row["drawn"] <= MODELS[name], (row["limit"], row["drawn"], row["triangles"])
    assert all(len(p.split("_")) in (2, 3) for p in row["parts"] if p != "Pivot"), row["parts"]
    assert row["part_centers"]["Pivot"] == [0, 0, 0]
    assert name in _config_models(), f"{name}: ponha {name} = 0 (ou a ID) no Config.Models"


def test_script_builds_what_models_json_says(built):
    """O build_all monta este script, e o que ele desenha hoje é o que está no models.json (e no FBX)."""
    import build_all

    assert SCRIPT in build_all.SCRIPTS
    assert set(built) == set(MODELS)
    for name, m in built.items():
        now, row = m.stats(), rows()[name]
        assert now["triangles"] == row["drawn"], name
        for key in ("parts", "part_centers", "min", "max", "spin_axes", "slide_axes", "attach"):
            assert json.loads(json.dumps(now.get(key))) == row.get(key), (name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000


# ---- a porta

def test_door_parts_and_axes(art):
    """Cada coisa que se mexe é um rótulo só dela, com o ponto e o eixo do cabeçalho do script (no frame da porta fechada)."""
    row = rows()["CofraoPorta"]
    labels = {p.split("_")[0] for p in row["parts"]} - {"Pivot"}
    assert labels == {"Disco", "Volante"} | {f"Pino{k}" for k in range(1, 13)}
    assert row["spin_axes"]["Disco"] == {"point": [0, 0, 0], "axis": [0, 1, 0]}
    wheel = row["spin_axes"]["Volante"]
    assert wheel["point"][:2] == [-8.6, 8.0] and wheel["axis"] == [0, 0, 1]
    assert set(row["slide_axes"]) == {f"Pino{k}" for k in range(1, 13)}
    for k, angle in enumerate(art.PINOS):
        slide, a = row["slide_axes"][f"Pino{k + 1}"], math.radians(angle)
        assert slide["direction"] == pytest.approx([-math.cos(a), -math.sin(a), 0], abs=1e-4) and slide["distance"] == pytest.approx(art.CURSO)


def _tree(*models, move=None):
    """(a árvore de colisão das faces dos modelos, [(rótulo, meio) de cada face]), com cada ponto levado por move(rótulo, ponto)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    points, faces, info = [], [], []
    for g in [g for m in models for g in m.groups.values() if not g.get("exact")]:
        base = len(points)
        g["bm"].verts.index_update()
        points += [Vector(move(g["label"], v.co)) if move else v.co.copy() for v in g["bm"].verts]
        for f in g["bm"].faces:
            faces.append([base + v.index for v in f.verts])
            info.append((g["label"], sum((points[k] for k in faces[-1]), Vector()) / len(faces[-1])))
    return BVHTree.FromPolygons(points, faces, epsilon=0.0), info


def _swing(art, angle, back):
    """move(rótulo, ponto): onde fica no quadro do prédio um ponto da porta, com o disco girado `angle` graus e as trancas recolhidas `back` (0 a 1)."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    hx, _, hz = art.EIXO

    def move(label, v):
        a, slide = (math.radians(art.PINOS[int(label[4:]) - 1]), back * art.CURSO) if label.startswith("Pino") else (0, 0)
        x, y, z = v.x - slide * math.cos(a), v.y - slide * math.sin(a), v.z
        return hx + c * x + s * z, y, hz - s * x + c * z

    return move


def _door(built, art, angle, back):
    """[(rótulo, x, y, z)]: os pontos da porta no quadro do prédio (veja _swing)."""
    move = _swing(art, angle, back)
    return [(label, *move(label, v)) for label in ["Disco", "Volante"] + [f"Pino{k}" for k in range(1, 13)] for v in _verts(built["CofraoPorta"], label)]


def test_door_is_locked_when_the_pins_are_out(built, art):
    """Trancada, a ponta de cada pino passa da beirada do vão (raio 7); recolhida, nenhuma passa da beirada do disco."""
    for back, ok in ((0, lambda r: r > 8.5), (1, lambda r: r < 8.0)):
        for k in range(12):
            reach = max(math.hypot(x, y - 8) for label, x, y, z in _door(built, art, 0, back) if label == f"Pino{k + 1}")
            assert ok(reach), (k + 1, back, reach)


def test_door_opens_without_scraping_the_wall(built, art):
    """De fechada até 110 graus, com as trancas recolhidas, nenhuma face da porta cruza a parede do cofre (argolas, aro, raios) nem o saguão (tapete, moeda
    do piso, balcões), fora o cano da dobradiça e a raiz das alças. O pé passa por cima do aro da moeda (0,1) e, do lado do cofre, tudo cabe no vão."""
    hx, _, hz = art.EIXO
    around = {name: _tree(built[name]) for name in ("CofraoParede", "CofraoSaguao")}
    for angle in range(0, -111, -2):
        for label, x, y, z in _door(built, art, angle, 1):
            assert y > 0.1, (angle, label, y)
            if z > 30.02 and math.hypot(x - hx, z - hz) > BARREL:
                assert math.hypot(x, y - 8) < art.VAO + 0.26 or abs(x) < 3.5, (angle, label, round(x, 2), round(y, 2), round(z, 2))
        door, mine = _tree(built["CofraoPorta"], move=_swing(art, angle, 1))
        for name, (tree, theirs) in around.items():
            crossed = {(mine[i][0], theirs[k][0]) for i, k in door.overlap(tree) if math.hypot(mine[i][1].x - hx, mine[i][1].z - hz) > HINGE}
            assert not crossed, (angle, name, crossed)


# ---- a furadeira, o relógio, as pilhas, o tubo

def test_drill(built, art):
    """Com a Pivot em (0, 0, 27), sem girar, a ponta encosta na chapa da porta fechada; a Broca gira no eixo dela e o Ponteiro, no meio do mostrador."""
    row, tip = rows()["CofraoFuradeira"], max(v.z for v in _verts(built["CofraoFuradeira"]))
    front = max(z for label, x, y, z in _door(built, art, 0, 0) if label == "Disco" and math.hypot(x, y - 4.2) < 0.5 and z < 28.6)
    assert 0 <= 27 + tip - front < 0.35, (tip, front)
    assert set(row["spin_axes"]) == {"Broca", "Ponteiro"} and row["spin_axes"]["Broca"]["axis"] == [0, 0, 1]
    x, y, _ = row["spin_axes"]["Broca"]["point"]
    assert all(math.hypot(v.x - x, v.y - y) < 0.7 for v in _verts(built["CofraoFuradeira"], "Broca"))
    assert -0.06 <= row["min"][1] <= 0.02 and row["max"][1] < 7.2


def test_clock(built):
    """O ponteiro nasce no meio-dia, cabe no mostrador e gira em volta do eixo que sai para quem olha (o mesmo da âncora do builder/cofrao.py)."""
    row, hand = rows()["CofraoRelogio"], _verts(built["CofraoRelogio"], "Ponteiro")
    assert row["spin_axes"] == {"Ponteiro": {"point": [0, 0, 0], "axis": [0, 0, -1]}}
    top = max(hand, key=lambda v: v.y)
    assert abs(top.x) < 0.02 and 1.6 < top.y < 2.0 and max(v.length for v in hand) < 2.1
    assert row["max"][2] < 1.0  # não passa da parede, 1 stud atrás do meio


@pytest.mark.parametrize("name", ["CofraoPilhaNota", "CofraoPilhaMoeda", "CofraoPilhaOuro", "CofraoMontanha"])
def test_piles_vanish_from_the_top_down(built, name):
    """Cada pilha é uma torre de degraus com rótulo próprio: escondendo do último para o primeiro, o que sobra continua inteiro no chão."""
    steps = sorted({p.split("_")[0] for p in rows()[name]["parts"]} - {"Pivot"})
    assert steps == [f"Monte{k}" for k in range(1, (4 if name == "CofraoMontanha" else 3) + 1)]
    tops, feet = [], []
    for label in steps:
        ys = [v.y for v in _verts(built[name], label)]
        tops.append(max(ys))
        feet.append(min(ys))
    assert tops == sorted(tops) and feet == sorted(feet) and abs(feet[0]) < 0.2
    assert all(foot <= top + 1e-6 for foot, top in zip(feet[1:], tops)), (feet, tops)  # cada degrau pisa no de baixo: nada flutua
    if name != "CofraoMontanha":
        size = rows()[name]["size"]
        assert size[0] < 3.2 and size[2] < 3.2 and size[1] < 3.3, size


def test_tube_fits_the_hole_and_the_cabin(built, art):
    """Na fachada o tubo inteiro cabe num raio de 3 em volta de (33, 8); no cofre a cabine é larga e alta para uma pessoa."""
    verts = _verts(built["CofraoTubo"])
    mouth = [v for v in verts if v.z < 12]
    assert mouth and max(math.hypot(v.x - 33, v.y - 8) for v in mouth) <= 3.0
    assert min(v.z for v in verts) >= -1.5
    a, b, y = art.TUBO_R, art.TUBO_PORTA, art.TUBO_PORTA_ALTO
    assert 2 * a * math.sin(math.radians(b[1] - b[0]) / 2) > 3.0 and y >= 6.0


# ---- as salas

def test_lobby_leaves_the_way_free(built, art):
    """O saguão não desenha a parede da frente, não tapa a passagem da salinha e não põe nada no caminho da porta do cofre."""
    verts = _verts(built["CofraoSaguao"])
    assert min(v.z for v in verts) >= 1.55 and max(v.z for v in verts) <= 30.0
    middle, half, spring = art.PASSAGEM
    for v in verts:
        if v.x < -25.0 and abs(v.z - middle) < half - 0.05 and v.y < spring:
            pytest.fail(f"na passagem: {tuple(round(k, 2) for k in v)}")
        # a porta aberta varre um círculo em volta da dobradiça: 8,6 até o meio dela, e o disco de raio 7,8 (com a grossura, 8)
        away = math.hypot(v.x - art.EIXO[0], v.z - art.EIXO[2]) - 8.6
        if v.x >= -8.4 and abs(away) < 8.0 and abs(v.y - 8) < math.sqrt(64 - away * away) and v.y > 0.2:
            pytest.fail(f"no caminho da porta: {tuple(round(k, 2) for k in v)}")
    for x, z, length in art.BALCOES:  # o balcão cabe na colisão do builder/cofrao.py: 2,4 de fundo, até y = 7,4
        assert abs(x) + length / 2 <= 26.05 and length >= 11


def test_teller_windows_are_open(built, art):
    """No meio de cada balcão não há vidro: quem está na frente vê a cabeça do jabuti e a da galinha pelo arco do guichê, sem nada no caminho."""
    from mathutils import Vector

    m = built["CofraoSaguao"]
    glass, (tree, info) = _verts(m, "Vidro"), _tree(m)
    for (x, z, length), who in zip(art.BALCOES, ("Jabuti", "Branco")):  # a galinha é a única coisa branca naquele balcão
        mine = [v for v in glass if abs(v.z - z) < 0.3 and abs(v.x - x) < length / 2]
        assert len(mine) >= 8 and min(abs(v.x - x) for v in mine) >= art.GUICHE - 0.01 and max(v.y for v in mine) <= 7.4
        body = [v for v in _verts(m, who) if abs(v.x - x) < length / 2 and 0 < v.z - z < 5]
        head = [v for v in body if v.y > max(b.y for b in body) - 0.9]
        middle = sum(head, Vector()) / len(head)
        assert middle.y > 5.4 and all(abs(v.x - x) < art.GUICHE for v in head), (who, middle)
        for dx in (-1.5, 0.0, 1.5):  # os olhos de um boneco de 5 studs, a 5 do balcão
            eye = Vector((x + dx, 4.5, z - 5))
            seen_at, _, face, _ = tree.ray_cast(eye, middle - eye)
            assert seen_at is not None and (seen_at - middle).length < 1.3, (who, dx, seen_at, middle, info[face][0])


def _piles():
    """[(tipo, x, z)]: os lugares das pilhas, do Config.Cofrao.Piles."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        block = f.read().split("Config.Cofrao = {")[1].split("\tPiles = {")[1].split("\n\t},")[0]
    return [(kind, float(x), float(z)) for kind, x, z in re.findall(r'\{ "(\w+)", (-?[\d.]+), (-?[\d.]+) \}', block)]


def test_vault_keeps_the_way_and_the_pile_spots_free(built):
    """Com as pilhas nos lugares do Config.Cofrao: nenhuma peça do cofre nem da montanha entra no lugar de uma pilha, para onde quer que ela esteja virada;
    da porta aberta até a montanha o meio é livre; e do meio até cada pilha uma pessoa anda reto sem atravessar nada."""
    from mathutils import Vector

    room = [built[name] for name in ("CofraoSala", "CofraoMontanha")]
    solid = [v for m in room for v in _verts(m) if 0.2 < v.y < 8]
    tree, info = _tree(*room, built["CofraoParede"])

    def walk(a, b):
        way = Vector((b[0] - a[0], 0, b[1] - a[1]))
        side = Vector((way.z, 0, -way.x)).normalized()
        for off in (-1.0, 0.0, 1.0):
            for y in (0.4, 2.0, 3.5, 5.0):
                hit = tree.ray_cast(Vector((a[0], y, a[1])) + side * off, way, way.length)
                assert hit[0] is None, (a, b, info[hit[2]][0], tuple(hit[0]))

    walk((0, 29), (0, 57))
    spots = _piles()
    assert len(spots) == 14
    for kind, x, z in spots:
        reach = max(math.hypot(v.x, v.z) for v in _verts(built["CofraoPilha" + kind]))
        assert min(math.hypot(v.x - x, v.z - z) for v in solid) > reach + 0.1, (kind, x, z)
        turn = min(z, 56.0)  # as duas do fundo ficam ao lado da montanha: chega-se nelas pela frente
        walk((2 if x > 0 else -2, turn), (x, turn))
        if z > turn:
            walk((x, turn), (x, z))


# ---- o robô

def test_robot_weight():
    total = sum(rows()[name]["triangles"] * times for name, times in ROBOT.items())
    assert total <= ROBOT_LIMIT, total


def test_robot_pieces_attach_to_the_r15(art):
    """Cada peça foi desenhada num membro do R15 de 5 studs, centrada nele (o `attach` do models.json); a tabela do script diz onde ela entra nos outros."""
    for name in ROBOT:
        attach = rows()[name]["attach"]
        limb, offset, _ = art.VESTE[name][0]
        assert attach["part"] == limb and attach["size"] == list(art.MEMBRO[limb]) and attach["point"] == pytest.approx(list(offset)), (name, attach)


def test_robot_screen_is_where_the_table_says(built, art):
    """A tela do corpo, onde o jogo cola a cara, é o retângulo do TELA; a cara de peças (Rosto) é um rótulo só dela."""
    m = built["CofraoRoboCorpo"]
    screen = _verts(m, "Tela")
    assert screen and {"Tela", "Rosto"} <= {g["label"] for g in m.groups.values()}
    x, y, z = art.TELA["centro"]
    w, h = art.TELA["tamanho"]
    assert abs(sum(v.x for v in screen) / len(screen) - x) < 0.05
    assert max(v.x for v in screen) - min(v.x for v in screen) == pytest.approx(w, abs=0.3)
    assert abs((max(v.y for v in screen) + min(v.y for v in screen)) / 2 - y) < 0.1 and max(v.y for v in screen) - min(v.y for v in screen) == pytest.approx(h, abs=0.3)
    assert abs((max(v.z for v in screen) + min(v.z for v in screen)) / 2 - z) < 0.2


def test_faces_fit_the_screen(art):
    """As três caras (art/cofrao) são PNG na proporção da tela, leves e com nome de AssetIds."""
    folder = os.path.join(BLENDER, "..", "cofrao")
    for name in ("cofrao_calmo", "cofrao_bravo", "cofrao_negado"):
        path = os.path.join(folder, name + ".png")
        with open(path, "rb") as f:
            head = f.read(24)
        assert head[:8] == b"\x89PNG\r\n\x1a\n", name
        w, h = struct.unpack(">II", head[16:24])
        assert w <= 256 and w / h == pytest.approx(art.TELA["tamanho"][0] / art.TELA["tamanho"][1], rel=0.02), (name, w, h)
        assert os.path.getsize(path) < 40000
