"""As plaquinhas do cartão do ladrão (builder/cartao.py, Config.Card): uma ao lado da porta de cada golpe, na altura do peito, no mesmo lugar que as
regras (Shared/CardRules) calculam; só um ponto por plaquinha no arquivo do lugar, sem colisão; fora do vão da porta; com o cartão à vista de quem
passa na calçada, sem nada na frente; e a conta de peças e de triângulos. Em cima de cada uma, da zona 2 em diante, a placa da velocidade mínima."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import cartao  # noqa: E402
import common  # noqa: E402
import shops  # noqa: E402
import small_shops  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _box, _flag, _kids, _name, _parts, _prop, _segment_hits_obb, _walk, _workspace  # noqa: E402

HALF_DOOR = {**{sid: shops.DOOR for sid in common.SHOPS}, **{sid: small_shops.DOOR[0] for sid in small_shops.SHOPS}, "MuseuSol": 4.0, "Cofrao": 9.0}
SEEN = 4.0  # até tantos studs na frente do cartão não pode ter nada: é de onde a pessoa lê
ALL = tuple(common.SHOPS) + tuple(small_shops.SHOPS) + ("MuseuSol", "Cofrao")


def _config():
    with open(cartao.CONFIG, encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("cartao"))


@pytest.fixture(scope="module")
def spots(ws):
    folder = next(i for i in _walk(ws) if i.get("class") == "Folder" and _name(i) == "CardSpots")
    return {_name(m): m for m in folder.findall("Item")}


def _frame(model):
    """(ponto, para onde o cartão olha, para o lado) no chão, da âncora."""
    p, axes, _ = _box(_kids(model)["Anchor"])
    return p, tuple(-v for v in axes[2]), axes[0]


def test_one_plaque_for_each_heist(spots):
    assert set(spots) == set(ALL) and len(spots) == len(common.SHOPS) + len(small_shops.SHOPS) + 2  # o Museu e o Cofrão
    for sid, model in spots.items():
        assert model.get("class") == "Model" and _attrs(model)["Model3D"] == cartao.MODEL, sid
        parts = _parts(model)
        assert [_name(p) for p in parts] == ["Anchor"], (sid, "só o ponto: a madeira em blocos é de cada tela")
        assert float(_prop(parts[0], "Transparency").text) == 1
        assert not any(_flag(parts[0], flag) for flag in ("CanCollide", "CanTouch", "CanQuery")), (sid, "ninguém esbarra")


def test_every_plaque_is_in_the_table():
    front, doors, board = cartao.table()
    assert set(doors) == set(ALL)
    assert front == {"Shops": shops.EDGE, "SmallShops": small_shops.EDGE, "BigHeists": 43.0}, "a linha da frente é a das lojas de verdade"
    assert (board["W"], board["H"]) == (2.6, 1.9), "a medida do contrato com a peça PlacaCartao"
    for sid, row in doors.items():
        assert 0 <= row[2] <= 7.5 and (len(row) < 4 or abs(row[3]) <= 40) and (len(row) < 5 or 0.8 <= row[4] <= 1), sid


def test_plaque_is_beside_the_door_at_chest_height(spots):
    front, doors, board = cartao.table()
    for sid, model in spots.items():
        p, (fx, _, fz), (rx, _, rz) = _frame(model)
        k = _attrs(model).get("Model3DScale", 1)
        dx, dz, (ox, oz) = cartao.door_line(sid, front)
        side = (p[0] - dx) * -oz + (p[2] - dz) * ox
        turned = abs(-oz * rx + ox * rz)
        near = abs(side) - board["W"] / 2 * k * turned
        assert near >= HALF_DOOR[sid] - 0.05, (sid, "fora do vão da porta", round(near, 2))
        assert abs(side) <= 14, (sid, "ao lado da porta, e não no fim da fachada")
        assert 2.4 <= p[1] - board["H"] / 2 * k and p[1] + board["H"] / 2 * k <= 8, (sid, "na altura do peito e dos olhos")
        assert fx * ox + fz * oz >= math.cos(math.radians(40)), (sid, "o cartão olha para a rua")


def _hits(a, b, part, c, axes, half):
    """O segmento a-b entra na peça? O cilindro (a coluna de moedas do Banco) é medido redondo, e não pela caixa dele."""
    if not _segment_hits_obb(a, b, c, axes, half):
        return False
    shape = _prop(part, "shape")
    if shape is None or int(shape.text) != common.CYL:
        return True
    for n in range(41):
        q = [a[i] + (b[i] - a[i]) * n / 40 - c[i] for i in range(3)]
        along = sum(q[i] * axes[0][i] for i in range(3))
        if abs(along) <= half[0] and math.sqrt(max(0.0, sum(v * v for v in q) - along * along)) <= half[1]:
            return True
    return False


def test_nothing_stands_in_front_of_the_card(ws, spots):
    """Dos cantos e do meio do cartão até SEEN studs para fora (e um pouco para os lados): nenhuma peça que se vê, e nada que segure quem vem ler. (A
    Hitbox da própria parede é invisível e passa um pouco dela: a da coluna do Banco, 0,55. Por isso ela só conta a 1 stud do cartão.)"""
    _, _, board = cartao.table()
    solid = []
    for p in _parts(ws):
        seen = float(_prop(p, "Transparency").text if _prop(p, "Transparency") is not None else 0) < 0.6
        if seen or _name(p) == "Hitbox":
            solid.append((p, *_box(p)))
    bad = []
    for sid, model in spots.items():
        p, f, r = _frame(model)
        k = _attrs(model).get("Model3DScale", 1)
        near = [row for row in solid if math.dist(row[1], p) <= SEEN + 8 + max(row[3])]
        for u in (-1, 0, 1):
            for v in (-0.8, 0, 0.8):
                a = [p[i] + r[i] * u * k + (v * k if i == 1 else 0) + f[i] * (board["D"] + 0.1) for i in range(3)]
                for lean in (-0.5, 0, 0.5):
                    way = [f[i] + r[i] * lean for i in range(3)]
                    b, off = [a[i] + way[i] * SEEN for i in range(3)], [a[i] + way[i] for i in range(3)]
                    bad += [(sid, _name(q)) for q, c, axes, half in near if _hits(off if _name(q) == "Hitbox" else a, b, q, c, axes, half)]
    assert not bad, sorted(set(bad))


def test_rounded_blocks_fill_the_board():
    """A madeira em blocos (a que aparece enquanto o modelo não vem): a medida do contrato, com as pontas redondas, poucas peças, e o cartão cabe nela."""
    text = _config()
    blocks = [(a, [float(n) for n in b.split(",")], [float(n) for n in c.split(",")]) for a, b, c in re.findall(
        r'\{ "(Block|Disc)", \{ ([-\d., ]+) \}, \{ ([-\d., ]+) \}, -?[\d.]+, \{ [\d, ]+ \} \}', text)]
    _, _, board = cartao.table()
    assert 6 <= len(blocks) <= 8 and sum(1 for b in blocks if b[0] == "Disc") >= 4
    wood = [b for b in blocks if b[2][1] > 0.5]
    lo, hi = [min(b[1][i] - b[2][i] / 2 for b in wood) for i in range(3)], [max(b[1][i] + b[2][i] / 2 for b in wood) for i in range(3)]
    assert abs(hi[0] - lo[0] - board["W"]) <= 0.1 and abs(hi[1] - lo[1] - board["H"]) <= 0.1, (lo, hi)
    assert abs(hi[2]) < 1e-6 and -board["D"] <= lo[2], "as costas na parede, a frente na medida"
    face = [float(v) for v in re.search(r"Board = \{.*?Face = \{ ([\d.]+), ([\d.]+) \}", text).groups()]
    assert face[0] < board["W"] and face[1] < board["H"] and abs(face[0] / face[1] - 512 / 352) < 0.01, "a face tem a proporção do desenho"


def test_model_is_light_and_fits():
    """Quando o modelo do Blender chegar: até TRIANGLES triângulos e na medida das regras."""
    row = rows().get(cartao.MODEL)
    if row is None:
        assert cartao.max_triangles() == {cartao.MODEL: 250}  # ainda não veio: a conta do mapa usa o máximo do contrato
        return
    _, _, board = cartao.table()
    assert row["triangles"] <= cartao.TRIANGLES
    assert abs(row["max"][0] - row["min"][0] - board["W"]) <= 0.4 and abs(row["max"][1] - row["min"][1] - board["H"]) <= 0.7


def test_speed_sign_above_each_card_with_the_number_of_the_zone(ws, spots):
    """A placa redonda da velocidade mínima (Config.SpeedGate): uma por golpe da zona 2 em diante, no plano da plaquinha do cartão, em cima dela e sem
    encostar, na altura de quem chega, fora do vão da porta, sem segurar ninguém, com o número da zona escrito para a rua."""
    folder = next(i for i in _walk(ws) if i.get("class") == "Folder" and _name(i) == "SpeedSpots")
    signs = {_name(m): m for m in folder.findall("Item")}
    need = [int(n) for n in re.search(r"^Config\.SpeedGate = \{ Min = \{ ([\d, ]+) \}", _config(), re.M).group(1).split(",")]
    assert need[0] == 0 and need == sorted(need) and len(need) == 6, "a primeira zona é livre, e cada uma pede mais"
    zones = {sid: cartao.zone_of(sid) for sid in ALL}
    assert set(signs) == {sid for sid in ALL if zones[sid] > 1}
    front, _, board = cartao.table()
    for sid, model in signs.items():
        assert _attrs(model)["Model3D"] == cartao.SPEED, sid
        parts = {_name(p): p for p in _parts(model)}
        assert set(parts) == {"Anchor", "Face"} and not any(_flag(p, flag) for p in parts.values() for flag in ("CanCollide", "CanTouch", "CanQuery")), sid
        texts = {_name(i): _prop(i, "Text").text for i in _walk(model) if i.get("class") == "TextLabel"}
        assert texts == {"Num": str(need[zones[sid] - 1]), "Unit": "KM/H"}, (sid, texts)
        p, f, r = _frame(model)
        q, g, _ = _frame(spots[sid])
        k, card = _attrs(model).get("Model3DScale", 1), _attrs(spots[sid]).get("Model3DScale", 1)
        assert math.dist((p[0], p[2]), (q[0], q[2])) < 1e-3 and math.dist(f, g) < 1e-3, (sid, "no mesmo lugar da parede")
        gap = (p[1] - cartao.SPEED_R * k) - (q[1] + board["H"] / 2 * card)
        assert 0.05 <= gap <= 0.4 and p[1] + cartao.SPEED_R * k <= 11.5, (sid, "logo em cima do cartão", round(gap, 2), round(p[1], 2))
        dx, dz, (ox, oz) = cartao.door_line(sid, front)
        side = abs((p[0] - dx) * -oz + (p[2] - dz) * ox)
        assert side - cartao.SPEED_R * k * abs(-oz * r[0] + ox * r[2]) >= HALF_DOOR[sid] - 0.6, (sid, "fora do vão da porta", round(side, 2))
        c, _, _ = _box(parts["Face"])
        assert sum((c[i] - p[i]) * f[i] for i in range(3)) > 0.2, (sid, "o número na frente da placa")
    row = rows().get(cartao.SPEED)
    assert row is None or row["triangles"] <= cartao.SPEED_TRIANGLES
