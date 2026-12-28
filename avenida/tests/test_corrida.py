"""A corrida no mapa (builder/corrida.py, Config.Race, Config.FX.Race): a placa da praça à vista e fora dos caminhos, os lugares dos pórticos infláveis sem
poste nem placa atravessando as pernas deles, as garrafinhas e os corredores longe de tudo que trava, e os números que a tela copiou do desenho do Blender
(o painel, a hélice, as juntas e as poses da capivara) iguais aos de lá."""
import ast
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import corrida  # noqa: E402
import ranking  # noqa: E402
from acabamento import SPAWN_AT  # noqa: E402
from PIL import ImageFont  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _blocking, _box, _corners, _hits_rect, _kids, _name, _parts, _pos, _size, _walk, _workspace  # noqa: E402

FLAT = ((1.0, 0.0), (0.0, 1.0))  # os eixos do mundo, no chão


def _read(*path):
    return open(os.path.join(AVENIDA, *path), encoding="utf-8").read()


CONFIG = _read("src", "ReplicatedStorage", "Shared", "Config.luau")
KIT = _read("src", "StarterPlayer", "StarterPlayerScripts", "RaceKit.luau")


def _block(name):
    """Um bloco do Config, sem os comentários."""
    return re.sub(r"--[^\n]*", "", re.search(rf"\n{re.escape(name)} = \{{\n(.*?)\n\}}", CONFIG, re.S).group(1)) + "\n"


RACE, LOOK = _block("Config.Race"), _block("Config.FX.Race")


def _list(block, key):
    return [float(v) for v in re.search(rf"\b{key} = \{{ ([-\d., ]+) \}}", block).group(1).split(",")]


def _table(block, key):
    """Uma linha { a = 1, b = 2 } do Config."""
    return {k: float(v) for k, v in re.findall(r"(\w+) = (-?[\d.]+)", re.search(rf"\b{key} = \{{(.*?)\}},?[ \t]*\n", block).group(1))}


def _number(block, key):
    return float(re.search(rf"\b{key} = (-?[\d.]+)", block).group(1))


FROM, TO, ARCH, GRID = _number(RACE, "From"), _number(RACE, "To"), _table(RACE, "Arch"), _table(RACE, "Grid")


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("corrida"))


@pytest.fixture(scope="module")
def sign(ws):
    return _kids(_kids(ws)["Map"])["CronometroPlaca"]


def _value(item, name):
    return next((p for p in item.find("Properties") if p.get("name") == name), None)


def _seen(ws):
    """[(peça, cantos)] de tudo que aparece ou trava, fora o chão e o que é do tamanho de um quarteirão."""
    out = []
    for p in _parts(ws):
        hidden = _value(p, "Transparency") is not None and float(_value(p, "Transparency").text) >= 1
        solid = _value(p, "CanCollide") is None or _value(p, "CanCollide").text != "false"
        pts = _corners(p)
        if (solid or not hidden) and max(q[1] for q in pts) > 0.9 and max(_size(p)) < 200:
            out.append((p, pts))
    return out


def test_the_sign_says_it_on_both_sides(sign):
    kids = _kids(sign)
    assert _attrs(sign)["Model3D"] == "CronometroPlaca" and _size(kids["Visor"]) == pytest.approx(corrida.VISOR)
    painel = rows()["CronometroPlaca"]["part_centers"]
    y = next(c[1] for n, c in painel.items() if n.split("_")[0] == "Painel")
    assert _pos(kids["Visor"])[1] - _pos(kids["Anchor"])[1] == pytest.approx(y, abs=0.01)  # em cima do vidro do modelo, um fio na frente dele
    guis = _kids(kids["Visor"])
    assert set(guis) == {"Front", "Back"}
    for gui in guis.values():
        labels = _kids(gui)
        assert set(labels) == {"Caption", "Time"} and _attrs(labels["Caption"])["TextKey"] == "RACE_IN" and "TextKey" not in _attrs(labels["Time"])
    solid = [_name(p) for p in _parts(sign) if _value(p, "CanCollide") is None or _value(p, "CanCollide").text != "false"]
    assert solid == ["Hitbox"]
    assert {n for n in _attrs(sign) if n.startswith("Pivot_")} == {"Pivot_AsaD", "Pivot_AsaE", "Pivot_PeD", "Pivot_Botao"}  # o que se mexe no último minuto
    assert len(_parts(sign)) <= 22


def test_the_half_hour_countdown_fits_the_sign(sign):
    """A corrida é de meia em meia hora: de 30:00 para baixo o número tem uma letra a mais, enche a altura toda do visor e ainda sobra dos lados."""
    assert _number(RACE, "Every") == 1800
    label = _kids(_kids(_kids(sign)["Visor"])["Front"])["Time"]
    assert _value(label, "Text").text == "30:00" and _value(label, "TextScaled").text == "true"
    size = {k: float(_value(label, "Size").find(k).text) for k in ("XS", "YS")}
    wide, high = corrida.VISOR[0] * corrida.PPS * size["XS"], corrida.VISOR[1] * corrida.PPS * size["YS"]
    font = ImageFont.truetype(os.path.join(AVENIDA, "art", "blender", "fontes", "LuckiestGuy-Regular.ttf"), high)
    for left in range(0, 1801):
        text = f"{left // 60}:{left % 60:02d}"
        assert font.getlength(text) < wide * 0.9, text


def test_the_sign_is_in_sight_and_out_of_the_way(ws, sign):
    x, _, z = _pos(_kids(sign)["Anchor"])
    assert 30 <= math.hypot(x - SPAWN_AT[0], z - SPAWN_AT[1]) <= 70 and abs(z) > 14  # de quem nasce dá para ler, e a pista fica livre
    mine = {id(p) for p in _walk(sign)}
    (hx, _, hz), axes, half = _box(_kids(sign)["Hitbox"])
    flat = [(axes[0][0], axes[0][2]), (axes[2][0], axes[2][2])]
    near = [_name(p) for p, pts in _blocking(ws) if id(p) not in mine and _hits_rect(p, pts, (hx, hz), flat, (half[0] + 0.5, half[2] + 0.5))]
    assert near == []
    for item in _walk(_kids(ws)["Map"]):
        if _name(item) in ("Lane", "Pombos") and item.get("class") == "Part":
            px, _, pz = _pos(item)
            assert math.hypot(px - x, pz - z) > 3.4, _name(item)


def test_the_sign_draws_nothing_at_random():
    common.reset()
    common.reseed(7)
    before = common.RNG.getstate()
    corrida.build()
    assert common.RNG.getstate() == before
    assert ranking  # entra logo depois do ranking no world.py


def test_nothing_stands_where_the_arches_blow_up(ws):
    """Os pés (na calçada, dos dois lados) e a travessa: nem poste, nem banco, nem placa, nem fio atravessa. Só o babado de um toldo, lá em cima,
    pode encostar de leve (menos de meio stud) no lado de fora do pano."""
    def brushes(pts):
        return min(q[1] for q in pts) > 12 and min(abs(q[2]) for q in pts) > 27.3 + 2.3 - 0.5

    seen = [(p, pts) for p, pts in _seen(ws) if not brushes(pts)]
    foot, inside, outside = 2.75, ARCH["Inside"], ARCH["Outside"]
    for line in (FROM, TO):
        for side in (-1, 1):
            center = (line, side * (inside + outside - 1.6) / 2)
            half = (foot, (outside - 1.6 - inside) / 2)
            hits = sorted({_name(p) for p, pts in seen if min(q[1] for q in pts) < 18 and _hits_rect(p, pts, center, FLAT, half)})
            assert hits == [], (line, side, hits)
        hits = sorted({_name(p) for p, pts in seen if min(q[1] for q in pts) < 24 and max(q[1] for q in pts) > 15.5 and _hits_rect(p, pts, (line, 0), FLAT, (2.6, 29))})
        assert hits == [], (line, hits)


def test_the_feet_match_the_models():
    """O que o Config diz dos pés é o que o Blender desenhou: por dentro passa a pista toda, e por fora ninguém esbarra."""
    for name in ("PorticoLargada", "PorticoChegada"):
        row = rows()[name]
        assert row["max"][0] == pytest.approx(-row["min"][0], abs=0.01) and row["max"][0] <= ARCH["Outside"] - 1.5, name
        assert ARCH["Inside"] >= 24 and row["max"][0] - 5 > ARCH["Inside"], name
        assert max(abs(row["min"][2]), 4.5) <= ARCH["Foot"], name


def test_nothing_stands_where_people_race(ws):
    """Os lugares da largada, as faixas das garrafinhas e a chegada: nada que trava, na pista, em cima deles."""
    zones = [float(x) for x in re.findall(r"X0 = (\d+)", re.search(r"Config\.Zones = \{(.*?)\n\}", CONFIG, re.S).group(1))] if "X0 = " in CONFIG else [45.0 + 240 * i for i in range(5)]
    spots = [(FROM + GRID["Behind"] + GRID["Back"] * row, (k - (GRID["PerRow"] - 1) / 2) * GRID["Gap"], 1.6) for row in range(2) for k in range(int(GRID["PerRow"]))]
    spots += [(TO + dx, z, 2.0) for dx in (-6, -2, 2, 6) for z in range(-12, 13, 4)]
    lanes, parts = _list(RACE, "Lanes"), _list(RACE, "Rows")
    spots += [(z0 + 240 * p, lane, 1.6) for z0 in zones[:5] for p in parts for lane in lanes]
    blocking = [(p, pts) for p, pts in _blocking(ws) if min(q[1] for q in pts) < 6 and max(_size(p)) < 200]
    for x, z, r in spots:
        hits = sorted({_name(p) for p, pts in blocking if _hits_rect(p, pts, (x, z), FLAT, (r, r))})
        assert hits == [], (x, z, hits)


def test_the_panel_and_the_fan_are_where_blender_drew_them():
    board, fan = _table(LOOK, "Board"), _list(LOOK, "At")
    for name in ("PorticoLargada", "PorticoChegada"):
        row = rows()[name]
        panel = next(c for n, c in row["part_centers"].items() if n.split("_")[0] == "Painel")
        assert panel[1] == pytest.approx(board["Y"], abs=0.01) and board["W"] < 14 and board["H"] < 4, name  # o painel é 14 x 4 x 6,6
        assert 3.3 < board["Z"] < 3.45, name  # um fio na frente
        assert row["spin_axes"]["Helice"]["point"] == pytest.approx(fan, abs=0.01), name


@pytest.mark.parametrize("name, joints, poses, names", [
    ("CapivaraJuiza", "JUNTAS", "POSES", {"Wait": "esperando", "3": "tres", "2": "dois", "1": "um", "0": "ja", "Cheer": "comemorando"}),
    ("PomboFotografo", "JUNTAS_POMBO", "POSES_POMBO", {"Wait": "esperando", "Aim": "mirando", "Click": "clique", "Cheer": "comemorando"}),
])
def test_the_animals_move_like_blender_drew_them(name, joints, poses, names):
    """As juntas e as poses da capivara e do pombo no RaceKit são as do art/blender/Corrida.py."""
    art = ast.parse(_read("art", "blender", "Corrida.py"))
    drawn = {n.targets[0].id: n.value for n in art.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    joints, poses = ast.literal_eval(drawn[joints]), ast.literal_eval(drawn[poses])
    figure = re.search(rf"\n\t{name} = \{{\n(\t\tJoints = .*?)\n\t\}},\n", KIT, re.S).group(1)
    text = re.search(r"Joints = \{\n(.*?)\n\t\t\}", figure, re.S).group(1)
    mine = {n: (None if h == "nil" else h.strip('"'), tuple(float(v) for v in p.split(","))) for n, h, p in re.findall(r'\{ "(\w+)", (nil|"\w+"), Vector3\.new\(([^)]+)\) \}', text)}
    assert mine == {k: (h, tuple(float(v) for v in p)) for k, (h, p) in joints.items()}
    order = list(mine)
    assert all(h is None or order.index(h) < order.index(k) for k, (h, _) in mine.items())  # quem segura vem antes
    text = re.search(r"Poses = \{\n(.*?)\n\t\t\}", figure, re.S).group(1)
    found = {}
    for key, body in re.findall(r'\n?\t\t\t\[?"?(\w+)"?\]? = \{(.*?)\n?(?:\t\t\t)?\},(?=\n\t\t\t\[?"?\w+"?\]? = \{|\Z)', text, re.S):
        found[key] = {k: tuple(float(v) for v in p.split(",")) for k, p in re.findall(r"(\w+) = \{ ([-\d., ]+) \}", body)}
        rise = re.search(r"Rise = ([\d.]+)", body)
        assert float(rise.group(1) if rise else 0) == poses[names[key]].get("Sobe", 0), key
    assert {names[k]: v for k, v in found.items()} == {k: {j: tuple(float(a) for a in v) for j, v in p.items() if j != "Sobe"} for k, p in poses.items()}


def test_the_tape_goes_from_leg_to_leg():
    """A cena da chegada estica a fita que o Blender desenhou: cada metade presa na perna do pórtico, uma encostada na outra no meio da pista."""
    row, finish = rows()["FitaChegada"], re.search(r"\bFinish = \{(.*)", LOOK, re.S).group(1)
    half, post = _number(finish, "Half"), _number(finish, "Post")
    for name, side in (("FitaE", -1), ("FitaD", 1)):
        assert row["spin_axes"][name]["point"] == pytest.approx((side * half, post, 0), abs=0.01), name
    assert row["max"][0] == pytest.approx(half, abs=0.05) and rows()["PorticoChegada"]["max"][0] > half > ARCH["Inside"]


def test_the_podium_fits_on_the_sidewalk(ws):
    """O pódio (Config.FX.Race.Podium) enche num pedaço livre da calçada da praça, sem pedestre atravessando; a capivara, o pombo e a câmera também cabem,
    e nada tapa a vista. Os degraus são os do desenho."""
    spot = LOOK[LOOK.index("Podium = {"):]
    x, _, z = _list(spot, "At")
    seen = _seen(ws)

    def free(cx, cz, hx, hz, top, low=0.9):
        return sorted({_name(p) for p, pts in seen if min(q[1] for q in pts) < top and max(q[1] for q in pts) > low and _hits_rect(p, pts, (cx, cz), FLAT, (hx, hz))})

    pod = rows()["Podio"]
    low, high = pod["min"], pod["max"]
    assert free(x, z, (high[0] - low[0]) / 2 + 0.6, (high[2] - low[2]) / 2 + 0.6, 12) == []
    judge, pigeon = _table(spot, "Judge"), _list(re.search(r"Pigeon = \{.*", spot).group(0), "Side")
    side = _list(re.search(r"Judge = \{.*", spot).group(0), "Side")
    assert free(x, z - judge["Behind"], 6.4, 1.6, 12) == []  # atrás dos degraus, onde ela pula (o quadro do desenho está de costas para o mapa)
    assert free(x - side[0], z - side[1], 1.6, 1.6, 7) == [] and free(x - pigeon[0], z - pigeon[1], 1, 1, 4) == []
    keys = [[float(v) for v in row.split(",")] for row in re.findall(r"\{ ([-\d., ]+) \},", spot[spot.index("Eye = {"):spot.index("Bits = {")])]
    assert len(keys) >= 4
    for key in keys:
        assert free(x + key[1], z + key[3], 0.8, 0.8, key[2] + 1, key[2] - 1) == [], key  # a câmera não fica dentro de nada
    assert free(x, z + 9, 5, 6, 10) == []  # e, entre ela e o pódio, nada
    steps = [[float(v) for v in row.split(",")] for row in re.search(r"Steps = \{ \{ (.*?) \} \}", spot).group(1).split(" }, { ")]
    tops = ast.literal_eval(re.sub(r"(\d) \* GOMO|GOMO", lambda m: str(int(m.group(1) or 1) * 1.28), re.search(r"\nPODIO = (.*?\})", _read("art", "blender", "Corrida.py")).group(1)))
    assert steps == [pytest.approx([tops[n][0], tops[n][1]]) for n in (1, 2, 3)]
    for item in _walk(_kids(ws)["Map"]):
        if _name(item) == "Lane" and item.get("class") == "Part" and abs(_pos(item)[0] - x) < _size(item)[0] / 2 + 8:
            assert abs(_pos(item)[2] - z) > high[2] - low[2], "pedestre por dentro do pódio"


def test_the_van_has_room_to_brake(ws):
    """A perua (Config.FX.Race.Start.Van) vem pelo meio da pista, para atravessada atrás da fila e sai numa curva: nada parado no caminho (a viatura da
    calçada fica de fora). A câmera, na frente da fila, também não passa por dentro de nada."""
    spot = LOOK[LOOK.index("Start = {"):LOOK.index("Podium = {")]
    van = re.search(r"Van = \{.*", spot).group(0)
    row = rows()["PeruaCorrida"]
    (stop_x, stop_z), radius, coming, wide, long, tall = _list(van, "Stop"), _number(van, "Radius"), _number(van, "From"), row["max"][0], row["max"][2], row["max"][1]
    seen = _seen(ws)

    def free(x0, x1, z0, z1, top, low=0.9):
        center, half = ((x0 + x1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (z1 - z0) / 2)
        return sorted({_name(p) for p, pts in seen if min(q[1] for q in pts) < top and max(q[1] for q in pts) > low and _hits_rect(p, pts, center, FLAT, half)})

    x = FROM + stop_x
    assert free(x - wide - 0.5, x + coming, stop_z - wide - 0.5, stop_z + wide + 0.5, tall + 0.3) == []  # a chegada, reta
    turning = math.hypot(wide, long) + 0.3
    assert free(x - wide - 0.5, x + turning, stop_z - turning, stop_z + turning, tall + 0.3) == []  # a freada, girando
    assert free(x + radius, x + coming, stop_z + radius - wide - 0.3, stop_z + radius + wide + 0.3, tall + 0.3) == []  # e a saída
    eye = re.search(r"Eye = \{.*", spot).group(0)
    assert free(FROM + _number(eye, "Far") - 0.6, FROM + _number(eye, "Near") + 0.6, -19, 19, _number(eye, "Y") + 1) == []
    row_x = FROM + GRID["Behind"]
    assert free(row_x, x, -19, 19, 9) == []  # nada entre a fila e a perua
