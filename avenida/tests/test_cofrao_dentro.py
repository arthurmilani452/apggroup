"""Os modelos do Banco Cofrão por dentro (art/blender/CofraoDentro.py): os limites e o registro, a porta que abre sem raspar na parede (as trancas,
o volante e o disco no eixo certo), a furadeira que encosta nela, as pilhas que somem em degraus, o tubo que cabe no furo da fachada, o saguão que
deixa livres a rua, a passagem e o caminho da porta, e o robô vestido no R15."""
import importlib
import json
import math
import os
import struct
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402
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
ROBOT_LIMIT = 4500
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


def _door(built, art, angle, back):
    """Os pontos da porta no quadro do prédio, com o disco girado `angle` graus e as trancas recolhidas `back` (0 a 1)."""
    m, c, s = built["CofraoPorta"], math.cos(math.radians(angle)), math.sin(math.radians(angle))
    hx, _, hz = art.EIXO
    out = []
    for k in range(-2, 12):
        label = ("Disco", "Volante")[k + 2] if k < 0 else f"Pino{k + 1}"
        a = math.radians(art.PINOS[k]) if k >= 0 else 0
        slide = back * art.CURSO if k >= 0 else 0
        for v in _verts(m, label):
            x, y, z = v.x - slide * math.cos(a), v.y - slide * math.sin(a), v.z
            out.append((label, hx + c * x + s * z, y, hz - s * x + c * z))
    return out


def test_door_is_locked_when_the_pins_are_out(built, art):
    """Trancada, a ponta de cada pino passa da beirada do vão (raio 7); recolhida, nenhuma passa da beirada do disco."""
    for back, ok in ((0, lambda r: r > 8.5), (1, lambda r: r < 8.0)):
        for k in range(12):
            reach = max(math.hypot(x, y - 8) for label, x, y, z in _door(built, art, 0, back) if label == f"Pino{k + 1}")
            assert ok(reach), (k + 1, back, reach)


def test_door_opens_without_scraping_the_wall(built, art):
    """De fechada até 110 graus, com as trancas recolhidas, nada da porta entra na parede do cofre fora do vão, nem no piso."""
    for angle in range(0, -111, -5):
        for label, x, y, z in _door(built, art, angle, 1):
            assert y > 0.1, (angle, label, y)
            if z > 30.02:  # do lado do cofre: só dentro do vão
                assert math.hypot(x, y - 8) < art.VAO + 0.26 or abs(x) < 3.5, (angle, label, round(x, 2), round(y, 2), round(z, 2))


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
    assert all(low < high for low, high in zip(feet[1:], tops)), (feet, tops)  # um encosta no outro: nada flutua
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
    """No meio de cada balcão não há vidro: é pelo arco do guichê que se vê o jabuti e a galinha, com a cabeça dentro dele."""
    m = built["CofraoSaguao"]
    glass = _verts(m, "Vidro")
    for (x, z, length), who in zip(art.BALCOES, ("Jabuti", "Crista")):
        mine = [v for v in glass if abs(v.z - z) < 0.3 and abs(v.x - x) < length / 2]
        assert len(mine) >= 8 and min(abs(v.x - x) for v in mine) >= art.GUICHE - 0.01 and max(v.y for v in mine) <= 7.4
        head = [v for v in _verts(m, who) if v.y > 6]
        assert head and all(abs(v.x - x) < art.GUICHE and z < v.z < z + 4 for v in head), who


def test_vault_keeps_the_way_and_the_pile_spots_free(built):
    """Entre y = 0,2 e 8 nada do cofre invade o corredor do meio nem os 14 lugares das pilhas (o Config.Cofrao.Piles vai até x = 15,5)."""
    for v in _verts(built["CofraoSala"]):
        if 0.2 < v.y < 8:
            assert abs(v.x) > 16.4 or v.z > 63 or v.z < 34.6, tuple(round(k, 2) for k in v)
    for v in _verts(built["CofraoMontanha"]):
        assert v.z > 57.0 and v.z < 65.9 and abs(v.x) < 7.0, tuple(round(k, 2) for k in v)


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
