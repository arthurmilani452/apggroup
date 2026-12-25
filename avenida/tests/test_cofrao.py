"""Banco Cofrão, o golpe da zona 6 (builder/cofrao.py): o prédio no quadro dele, a colisão inteira, as âncoras do contrato e a hora de entrar
no mapa. Os números do golpe são do Config (tests/cofrao_spec.luau); aqui se confere que o prédio foi feito nas medidas dele.

A colisão é conferida andando: uma malha de meio em meio stud, um boneco de quatro bolas em pé em cada ponto e tudo o que colide no prédio. De
onde se nasce, a água da torneira (o flood) tem de chegar em todo lugar livre: lugar livre aonde não se chega é lugar em que alguém fica preso."""
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import cofrao  # noqa: E402
import common  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import rows  # noqa: E402

CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")
DUMP = """
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
local Config = luau.load(fs.readFile(process.args[1]), { debugName = "Config" })()
print(serde.encode("json", { Cofrao = Config.Cofrao, Heist = Config.BigHeists.Cofrao, Map = Config.Map, Route = Config.Route, Look = Config.GuardLook.Kinds.RoboCofrao }))
"""
# os modelos do contrato e a âncora de cada um: nome do Model -> o ponto no quadro do prédio
ANCHORS = dict(CofraoPredio=(0, 0, 0), CofraoPraca=(0, 0, 0), CofraoNome=(0, 0, 0), CofraoPorco=(0, 40, 26), CofraoSaguao=(0, 0, 0), CofraoParede=(0, 0, 0),
               CofraoPorta=(8.6, 0, 30), CofraoSala=(0, 0, 0), CofraoTubo=(0, 0, 0), CofraoRelogio=(0, 13, 63), CofraoMontanha=(0, 0, 0))
PENDING = {"CofraoFuradeira", "CofraoPilhaNota", "CofraoPilhaMoeda", "CofraoPilhaOuro"}  # cada tela desenha os seus: não têm âncora


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    if not os.path.exists(lune):
        pytest.skip("lune não instalado")
    script = tmp_path_factory.mktemp("cofrao") / "dump.luau"
    script.write_text(DUMP, encoding="utf-8")
    return json.loads(subprocess.run([lune, "run", str(script), CONFIG], check=True, capture_output=True, text=True).stdout)


def _walk(inst):
    yield inst
    for child in inst.children:
        yield from _walk(child)


@pytest.fixture(scope="module", autouse=True)
def pools():
    """Com a imagem da poça de luz, como no mapa de verdade: sem ela o Banco sai sem as duas poças, e a conta dependia de quem rodou antes."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(cofrao.shops.ASSET_IDS, cofrao.ruas.POOL["image"], "rbxassetid://1")
        yield


@pytest.fixture(scope="module")
def bank():
    """O prédio no quadro dele: a soleira na origem, sem giro."""
    common.reset()
    return cofrao.build(0.0, 0.0, 0.0, 0.0)


def _find(bank, *names):
    at = bank
    for name in names:
        at = next(i for i in at.children if i.name == name)
    return at


def _at(part):
    return tuple(float(v) for v in part.props["CFrame"].p)


def _parts(inst):
    return [i for i in _walk(inst) if i.cls in ("Part", "WedgePart")]


def _v3(v):
    return np.array([float(v.x), float(v.y), float(v.z)])


def _solid(part):
    """(o tamanho, o meio, a matriz do giro e a forma) da peça."""
    p = part.props
    return _v3(p["Size"]), np.array(_at(part)), np.array([float(v) for v in p["CFrame"].r]).reshape(3, 3), getattr(p.get("Shape"), "value", None)


# ---------------------------------------------------------------------------------------------------- a hora e o lugar

STREETS = {"hoje": None, "rua larga": (240, 48, 35)}  # o comprimento da zona, a largura da pista e onde a calçada acaba (None = os do gerador)


@pytest.fixture(params=STREETS)
def opened_map(request, monkeypatch):
    """O que o mapa ganha com a zona 6 aberta, na rua de hoje e na rua larga: (o Model, a beira de fora da calçada)."""
    if STREETS[request.param]:
        length, width, edge = STREETS[request.param]
        monkeypatch.setitem(common.MAP, "ZoneLength", length)
        monkeypatch.setitem(common.MAP, "AvenueWidth", width)
        monkeypatch.setattr(cofrao.shops, "EDGE", edge)
    monkeypatch.setattr(cofrao, "active_zones", lambda path=None: 6)
    common.reset()
    folder = Inst("Folder", "BigHeists")
    cofrao.grow(folder)
    return folder.children[0], cofrao.shops.EDGE


def test_bank_waits_for_zone_6(game):
    """Com a zona fechada, nada do Banco no mapa."""
    folder = Inst("Folder", "BigHeists")
    cofrao.grow(folder)
    assert [i.name for i in folder.children] == (["Cofrao"] if game["Map"]["ActiveZones"] >= 6 else [])


def test_the_corner_of_the_avenue(game, opened_map):
    """Aberta, ele no canto do fim da zona, para fora da calçada, virado para quem chega da praça central, com a frente inteira à vista."""
    model, edge = opened_map
    h = game["Heist"]
    assert model.name == "Cofrao" and model.attributes["ShopId"] == "Cofrao" and model.attributes["Zone"] == h["Zone"] == 6
    x, y, z = _at(_find(model, "Frame"))
    end = common.MAP["AvenueStartX"] + 6 * common.MAP["ZoneLength"]
    assert (x, z) == (end - h["Back"], h["Side"] * (edge + cofrao.WALK)) and y == pytest.approx(0.30 + 1.2), "a soleira 1,2 acima da calçada"
    look = [-float(_find(model, "Frame").props["CFrame"].r[k]) for k in (2, 5, 8)]
    a = math.radians(h["Turn"])
    assert look == pytest.approx([-math.sin(a), 0, -h["Side"] * math.cos(a)], abs=1e-9)
    if edge == 35:
        assert (x, z) == (1392, -79), "o lugar combinado na rua larga"
    assert common.check_overlaps(common.BOXES) == [], "duas faces no mesmo plano cintilam"


def test_the_phone_marks_the_same_door(game):
    """O celular e a rota (Shared/HeistBook) fazem a mesma conta do gerador, com os números do Config."""
    h, m = game["Heist"], game["Map"]
    x, _, z, ry = cofrao.door_place()
    assert (m["AvenueStartX"] + h["Zone"] * m["ZoneLength"] - h["Back"], h["Side"] * (game["Route"]["ShopZ"] + h["Deep"])) == (x, z)
    assert (cofrao.SIDE, cofrao.BACK, cofrao.TURN, cofrao.HALF, cofrao.DEEP) == (h["Side"], h["Back"], h["Turn"], h["Half"], h["Depth"])
    assert ry == (0 if h["Side"] > 0 else 180) + h["Side"] * h["Turn"]


def _reaches(part):
    """O menor e o maior X e Z da peça no mundo."""
    size, at, r, shape = _solid(part)
    if shape == common.CYL:
        half = np.abs(r[:, 0]) * size[0] / 2 + np.sqrt(np.clip(1 - r[:, 0] ** 2, 0, 1)) * size[1] / 2
    elif shape == common.BALL:
        half = np.full(3, size.min() / 2)
    else:
        half = np.abs(r) @ size / 2
    return at - half, at + half


def test_the_avenue_stays_free(opened_map):
    """A rua passa reta do lado do Banco: nenhuma peça dele, à vista ou de colisão, entra na calçada, e nenhuma passa do fim da zona. Só a poça de
    luz dos dois postes, que é um desenho (a peça não se vê nem segura ninguém), cobre a calçada, e ela acaba no meio-fio."""
    model, edge = opened_map
    end = common.MAP["AvenueStartX"] + 6 * common.MAP["ZoneLength"]
    pools = [p for p in _parts(model) if p.name == "MarkPool"]
    assert len(pools) == len(cofrao.MARKS) == 2
    for p in pools:
        assert p.props["Transparency"] == 1 and p.props["CanCollide"] is False and p.props["CanQuery"] is False
    for p in _parts(model):
        low, high = _reaches(p)
        assert high[2] <= -(common.MAP["AvenueWidth"] / 2 if p in pools else edge) + 1e-3, (p.name, "na calçada", high[2])
        assert high[0] <= end and low[0] >= end - 240 / 2 - 30, (p.name, low[0], high[0])


def test_the_copy_never_lands_in_the_repository(tmp_path):
    with pytest.raises(SystemExit):
        cofrao._copy(os.path.join(AVENIDA, "place", "banco.rbxlx"), False)


def test_measures_are_the_config_ones(game):
    c = game["Cofrao"]
    assert cofrao.PLAZA == c["Plaza"]
    assert list(cofrao.HINGE) == c["Door"]["Hinge"] and list(cofrao.DOOR_AT) == c["Door"]["At"] and cofrao.DOOR_R == c["Door"]["Radius"]
    assert cofrao.DOOR_ANGLE == c["Door"]["Angle"] and len(cofrao.PINS) == c["Door"]["Pins"] and cofrao.PIN_SLIDE == c["Door"]["Slide"]
    assert list(cofrao.DRILL_AT) == c["DrillAt"] and list(cofrao.CLOCK_AT) == c["ClockAt"]
    assert list(cofrao.TUBE_IN) == c["Tube"]["In"] and list(cofrao.TUBE_OUT) == c["Tube"]["Out"]
    assert list(cofrao.STREET_SEWER) == c["Sewer"]["Street"] and list(cofrao.ROOM_SEWER) == c["Sewer"]["Room"]


# ---------------------------------------------------------------------------------------------------- as âncoras do contrato

def test_anchors_of_the_contract(bank):
    found = {}
    for m in _walk(bank):
        name = m.attributes.get("Model3D") if m.cls == "Model" else None
        if name and name.startswith("Cofrao"):
            assert name not in found, f"duas âncoras de {name}"
            found[name] = m
            assert _at(_find(m, "Anchor")) == pytest.approx(ANCHORS[name]), name
            nested = [i for i in _walk(m) if i is not m and i.attributes.get("Model3D")]
            assert nested == [], f"{name}: âncora dentro de âncora"
    assert set(found) == set(ANCHORS)
    # o que se mexe tem o ponto e o eixo na âncora e, na versão em blocos, um Model com o nome do rótulo (o Swaps junta as peças do clone assim)
    moving = dict(CofraoPorta=["Disco", "Volante", *(f"Pino{k}" for k in range(1, 13))], CofraoRelogio=["Ponteiro"], CofraoPorco=["Moeda", "Orelhas", "Olhos"],
                  CofraoMontanha=[f"Monte{k}" for k in range(1, 5)])  # as camadas que cada tela esconde (CofraoPiles)
    for name, labels in moving.items():
        for label in labels:
            a = found[name].attributes
            assert f"Pivot_{label}" in a and f"Axis_{label}" in a, (name, label)
            assert _find(found[name], label).cls == "Model" and _parts(_find(found[name], label)), (name, label)
    for m in found.values():  # nada do bloco colide fora das Hitboxes: a troca deixaria uma casca invisível na rua
        for p in _parts(m):
            assert p.name in ("Hitbox", "Anchor") or p.props.get("CanCollide") is False, (m.name, p.name)


def test_the_lobby_shows_through_the_glass(bank):
    """Todo modelo do Banco com vidro (a peça Vidro_ do material Glass) pede ao Swaps para deixar ver o que tem atrás, como o das lojas: sem isso o vidro
    do Roblox fica opaco, e da rua não se vê o saguão."""
    glass = set()
    for m in _walk(bank):
        row = rows().get(m.attributes.get("Model3D")) if m.cls == "Model" else None
        if row and any(p.startswith("Vidro_") and p.endswith("_Glass") for p in row["parts"]):
            glass.add(row["name"])
            assert m.attributes["Alpha_Vidro"] == 0.6, row["name"]
    assert {"CofraoPredio", "CofraoSaguao", "CofraoTubo"} <= glass


def test_moving_pieces_are_where_the_art_drew_them(bank):
    """O eixo de cada tranca aponta para o meio da porta; a dobradiça é a do Config; o volante gira no meio da porta."""
    door = _find(bank, "Door")
    a = door.attributes
    hinge = _at(_find(door, "Anchor"))
    for k, angle in enumerate(cofrao.PINS, 1):
        axis, pivot = [float(getattr(a[f"Axis_Pino{k}"], c)) for c in "xyz"], [float(getattr(a[f"Pivot_Pino{k}"], c)) for c in "xyz"]
        assert axis == pytest.approx([-math.cos(math.radians(angle)), -math.sin(math.radians(angle)), 0], abs=1e-6)
        assert [hinge[i] + pivot[i] for i in range(2)] == pytest.approx(cofrao.DOOR_AT[:2])
    wheel = [float(getattr(a["Pivot_Volante"], c)) for c in "xyz"]
    assert [hinge[i] + wheel[i] for i in range(2)] == pytest.approx(cofrao.DOOR_AT[:2])


def test_robot_pieces_match_the_blender_ones(game):
    """O membro e o ponto de cada peça do robô no Config são os do attach do models.json (quando a arte já estiver nesta cópia)."""
    seen = {}
    for row in game["Cofrao"]["Robots"]["Wear"]:
        seen.setdefault(row["Model"], row)
        assert (row["Offset"][0] == 0) != bool(row.get("Sides")), f"{row['Model']}: peça de um lado só tem espelho; a do meio, não"
    assert set(seen) == {"CofraoRobo" + n for n in ("Corpo", "Base", "Braco", "Mao", "Perna", "Pe")}
    for name, row in seen.items():
        art = rows().get(name)
        if art is None:
            continue
        attach = art["attach"]
        assert attach["part"].replace("Right", "") == row["Part"] and attach["point"] == pytest.approx(row["Offset"]), name
        assert attach["size"] == pytest.approx(row["Size"]), name


# ---------------------------------------------------------------------------------------------------- a colisão

STEP = 0.5
BODY, FEET = 1.0, (1.3, 2.5, 3.7, 4.8)  # o boneco: quatro bolas de raio 1 (a mais baixa começa 0,3 acima do chão)
U, W = np.arange(-52.0, 52.01, STEP), np.arange(-52.0, 72.01, STEP)


def _floor(w):
    """A altura do piso: a praça, a rampa dos degraus e o saguão."""
    return np.clip((w + 12.0) / 12.0, 0.0, 1.0) * 1.2 - 1.2


def _solids(bank, off=(), on=()):
    out = []
    for p in _parts(bank):
        solid = p.props.get("CanCollide") is not False
        if p.name in off or (not solid and p.name not in on):
            continue
        out.append(p)
    return out


def _free(parts):
    """Em que pontos da malha o boneco cabe em pé: uma matriz [u][w]."""
    uu, ww = np.meshgrid(U, W, indexing="ij")
    free = np.ones(uu.shape, dtype=bool)
    ground = _floor(ww)
    for p in parts:
        size, c, r, shape = _solid(p)
        top = c[1] + np.abs(r[1]) @ size / 2
        bottom = c[1] - np.abs(r[1]) @ size / 2
        if p.cls == "WedgePart":
            continue  # a rampa dos degraus: é o chão
        for h in FEET:
            y = ground + h
            if (y - BODY > top).all() or (y + BODY < bottom).all():
                continue
            d = np.stack([uu - c[0], y - c[1], ww - c[2]], axis=-1) @ r  # no espaço da peça
            if shape == common.CYL:  # deitado no X dela
                axial, radial = np.abs(d[..., 0]) - size[0] / 2, np.hypot(d[..., 1], d[..., 2]) - size[1] / 2
                dist = np.hypot(np.maximum(axial, 0), np.maximum(radial, 0))
            elif shape == common.BALL:
                dist = np.maximum(np.linalg.norm(d, axis=-1) - size[0] / 2, 0)
            else:
                dist = np.linalg.norm(np.maximum(np.abs(d) - size / 2, 0), axis=-1)
            free &= dist >= BODY
    return free


def _reach(free, *seeds):
    """Aonde se chega andando, a partir dos pontos (u, w) dados."""
    seen = np.zeros_like(free)
    queue = []
    for u, w in seeds:
        i, k = round((u - U[0]) / STEP), round((w - W[0]) / STEP)
        assert free[i, k], f"({u}, {w}) está dentro de alguma coisa"
        seen[i, k] = True
        queue.append((i, k))
    while queue:
        i, k = queue.pop()
        for a, b in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)):
            if 0 <= a < free.shape[0] and 0 <= b < free.shape[1] and free[a, b] and not seen[a, b]:
                seen[a, b] = True
                queue.append((a, b))
    return seen


def _box(area, slack=0.0):
    x0, x1, z0, z1 = area
    return (U[:, None] >= x0 + slack) & (U[:, None] <= x1 - slack) & (W[None, :] >= z0 + slack) & (W[None, :] <= z1 - slack)


def _has(mask, u, w):
    return bool(mask[round((u - U[0]) / STEP), round((w - W[0]) / STEP)])


def _where(mask):
    i, k = np.nonzero(mask)
    return [(float(U[a]), float(W[b])) for a, b in list(zip(i, k))[:12]]


@pytest.fixture(scope="module")
def closed(bank):
    free = _free(_solids(bank))
    return free, _reach(free, (0, -40))


@pytest.fixture(scope="module")
def opened(bank):
    free = _free(_solids(bank, off=("DoorBlock",), on=("DoorLeaf",)))
    return free, _reach(free, (0, -40))


def test_way_in_and_the_locked_vault(game, closed):
    """Da praça se chega no saguão, na frente da furadeira, na salinha e nos dois bueiros. No cofre fechado, não; e o único jeito de entrar no
    prédio é pela porta (tampada, ninguém chega no saguão)."""
    c = game["Cofrao"]
    free, reach = closed
    for name, (u, w) in dict(saguao=(0, 10), furadeira=(0, 24), salinha=(-34, 20), passagem=(-26.5, 26), bueiro=(-34, 14), rua=(-38.5, -8), queda=(33, -17),
                             robo1=(-11, 13), robo2=(11, 13)).items():
        assert _has(reach, u, w), name
    inside = reach & _box(c["Vault"], 3.5)
    assert not inside.any(), ("dá para entrar no cofre fechado", _where(inside))
    door = free.copy()
    door[(np.abs(U[:, None]) < 8) & (np.abs(W[None, :]) < 1.6)] = False
    leak = _reach(door, (0, -40)) & (_box(c["Lobby"], 2) | _box(c["Room"], 1))
    assert not leak.any(), ("entra sem passar pela porta", _where(leak))


def test_nobody_gets_stuck(game, closed, opened):
    """Todo lugar em que o boneco cabe, na praça, nos degraus, no saguão, na salinha e no cofre aberto, tem caminho até a rua. Vale também o vão
    entre a coluna de moedas e a parede, na saída do tubo."""
    c = game["Cofrao"]
    front = _box((-46, 46, -46, -0.2))
    for state, (free, reach) in dict(fechado=closed, aberto=opened).items():
        rooms = [front, _box(c["Lobby"]), _box(c["Room"])] + ([_box(c["Vault"])] if state == "aberto" else [])
        lost = free & ~reach & np.any(rooms, axis=0)
        assert not lost.any(), (state, _where(lost))


def test_globe_posts_hold_and_leave_the_sewer_free(bank, closed):
    """Os dois marcos da boca da praça (a pilha de moedas com o globo) seguram quem anda. Entre o mais perto e a tampa do bueiro passam duas pessoas
    lado a lado, e em volta dele, dos dois marcos e da tampa, todo lugar livre tem caminho até a rua."""
    free, reach = closed
    su, _, sw = cofrao.STREET_SEWER
    plaza = [_solid(p) for p in _parts(_find(bank, "Plaza")) if p.name == "Hitbox"]
    for u, w in cofrao.MARKS:
        size, c, _, shape = next(s for s in plaza if math.hypot(s[1][0] - u, s[1][2] - w) < 0.01)
        assert shape == common.CYL and abs(c[1] - size[0] / 2 - cofrao.PLAZA) < 0.01, "em pé no piso"
        assert not _has(free, round(2 * u) / 2, round(2 * w) / 2), (u, w)
        assert math.hypot(u - su, w - sw) - size[1] / 2 - 2.5 >= 4 * BODY, "a passagem entre o marco e a tampa"
    for u, w in (*cofrao.MARKS, (su, sw)):
        lost = free & ~reach & (np.hypot(U[:, None] - u, W[None, :] - w) <= 12)
        assert not lost.any(), ((u, w), _where(lost))
    lid = np.hypot(U[:, None] - su, W[None, :] - sw) <= 5.0  # em cima da tampa e em volta dela, nada segura
    assert (reach | ~lid).all(), _where(lid & ~reach)


def test_every_pile_can_be_taken(game, opened):
    """Aberta, a porta deixa um corredor de pelo menos 6 studs, até o pé da montanha do fundo, e cada pilha fica ao alcance de quem anda (Reach, com
    0,5 de folga)."""
    c = game["Cofrao"]
    free, reach = opened
    for kind, u, w in c["Piles"]:
        near = np.hypot(U[:, None] - u, W[None, :] - w) <= c["Reach"] - 0.5
        assert (reach & near).any(), (kind, u, w)
        assert _has(free, u, w), ("a pilha está dentro de alguma coisa", kind, u, w)
    lane = (np.abs(U[:, None]) <= 2.0) & (W[None, :] >= 20) & (W[None, :] <= 56.5)  # o meio do boneco anda 4: com 1 de cada lado, 6 studs
    assert (reach | ~lane).all(), _where(lane & ~reach)
    assert (reach & (np.hypot(U[:, None] - c["Tube"]["In"][0], W[None, :] - c["Tube"]["In"][2]) <= 4.5)).any(), "o tubo"


def test_landing_spots_are_on_the_plaza(game, closed):
    """Quem sai pelo tubo cai na praça, de frente para a rua, cada um num lugar livre e longe do bueiro."""
    t = game["Cofrao"]["Tube"]
    free, reach = closed
    u, y, w = t["Land"]
    assert y == cofrao.PLAZA
    for k in range(-1, 2):  # os três lugares do CofraoRules.Launch
        assert _has(reach, u + k * t["Spread"], w) and math.hypot(u + k * t["Spread"], w) < cofrao.PLAZA_R - 2, (k, "a queda é na praça")
    # e a boca do tubo não tem nada na frente
    for d in np.arange(1.0, 8.0, 0.5):
        assert _has(free, t["Out"][0], -1.0 - d - 1.0), d


def test_whoever_the_tube_spits_walks_to_the_sidewalk(game, bank, closed):
    """Da queda até a calçada sem sair do piso da praça: ela abre a boca do lado da rua, no mesmo piso, sem degrau nem beirada que segure."""
    floor = np.zeros((len(U), len(W)), dtype=bool)
    uu, ww = np.meshgrid(U, W, indexing="ij")
    for p in _solids(bank):
        size, c, r, shape = _solid(p)
        if p.cls != "Part" or abs(_reaches(p)[1][1] - cofrao.PLAZA) > 0.01:
            continue
        if shape == common.CYL:
            floor |= np.hypot(uu - c[0], ww - c[2]) <= size[1] / 2
        else:
            d = np.stack([uu - c[0], np.zeros_like(uu), ww - c[2]], axis=-1) @ r
            floor |= (np.abs(d[..., 0]) <= size[0] / 2) & (np.abs(d[..., 2]) <= size[2] / 2)
    t = game["Cofrao"]["Tube"]
    walk = _reach(closed[0] & floor, *[(t["Land"][0] + k * t["Spread"], t["Land"][2]) for k in range(-1, 2)])
    du, dw = cofrao.street()
    for side in np.arange(-22, 22.1, 2):  # de ponta a ponta da boca, a meio passo da calçada
        u, w = du * (cofrao.WALK - 0.5) - dw * side, dw * (cofrao.WALK - 0.5) + du * side
        assert _has(walk, u, w), (side, u, w)
    # e o bueiro da praça fica fora do caminho: longe da calçada (o botão não pula para quem passa) e da reta da calçada até a porta
    u, _, w = cofrao.STREET_SEWER
    assert cofrao.WALK - (u * du + w * dw) >= cofrao.REACH + 3, "o botão do bueiro aparece para quem passa na calçada"
    assert abs(u * dw - w * du) >= cofrao.REACH + 7, "no caminho da porta"


def test_prompts_and_what_the_server_looks_for(game, bank):
    c = game["Cofrao"]
    register = _find(bank, "Register")
    assert register.attributes["ShopId"] == "Cofrao" and math.dist(_at(register)[::2], c["DrillAt"][::2]) < 1
    assert _find(bank, "DoorBlock").props.get("CanCollide") is not False and _find(bank, "DoorLeaf").props["CanCollide"] is False
    posts = _find(bank, "GuardPosts").children
    assert len(posts) == 2 and {p.attributes["Kind"] for p in posts} == {c["Robots"]["Kind"]}
    for name, at in (("Street", c["Sewer"]["Street"]), ("Room", c["Sewer"]["Room"])):
        ghost = _find(bank, "Sewers", name)
        assert _at(ghost)[::2] == pytest.approx((at[0], at[2])) and ghost.children[0].cls == "ProximityPrompt"
    # a sala e o saguão não se enxergam: quem sai do bueiro está fora da vista dos robôs
    assert c["Sewer"]["Room"][2] < c["Lobby"][3] - 6
    center = _find(bank, "FrontDoor", "Center")
    assert -44 < _at(center)[2] - 4 < -12, "a polícia corre para a praça, na frente da porta"
    light = _find(bank, "Alarm").children[0]
    assert light.cls == "PointLight" and light.props["Enabled"] is False
    assert len([i for i in _walk(bank) if i.cls == "PointLight"]) <= 8, "poucas luzes, e boas"
    # sem o modelo a versão em blocos é inteira; com ele, sobra só o que colide e a salinha
    assert sum(1 for _ in _walk(bank)) <= 640
