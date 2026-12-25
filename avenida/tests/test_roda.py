"""A Roda das Frutas (builder/fruit_wheel.py, art/blender/RodaFrutas.py): o lugar dela na Praia, o que o servidor e a tela leem do mapa (o eixo, onde
se espera, onde se sai, os atributos), o que colide, o peso, as peças que giram, as luzes da noite, e que nenhuma cabine bate em nada na volta
inteira, nem com o balanço do Config.Wheel.Swing. O voo de guarda-sol não alcança nenhuma base."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
for folder in (HERE, os.path.join(AVENIDA, "builder"), os.path.join(AVENIDA, "art", "blender")):
    sys.path.insert(0, folder)

import build  # noqa: E402
import common  # noqa: E402
import fruit_wheel as fw  # noqa: E402
import props  # noqa: E402
import trampolines  # noqa: E402
import world  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import rows  # noqa: E402

CONFIG = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
STRINGS = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Strings.luau"), encoding="utf-8").read()
CABINS = [f"Cabine{f}" for f in fw.FRUITS]
MODELS = ["RodaFrutas", "RodaBase", "SiriRoda", "GuardaSolVoo", *CABINS]
W = fw.WHEEL


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _kid(inst, name):
    return next(c for c in inst.children if c.name == name)


def _spot(inst, name):
    """Onde uma peça fantasma está no frame da roda (u, y, w), com a roda na origem e sem giro."""
    return _kid(inst, name).props["CFrame"].p


def _number(block, key):
    return float(re.search(rf"\b{key} = (-?[\d.]+)", block).group(1))


@pytest.fixture(scope="module")
def wheel():
    return fw.build(Inst("Model", "Praia"), 0, 0, 0, 0)


@pytest.fixture(scope="module")
def ride():
    """O bloco Config.Wheel, sem os comentários."""
    block = re.search(r"Config\.Wheel = \{\n(.*?)\n\}", CONFIG, re.S).group(1)
    return re.sub(r"--[^\n]*", "", block)


def test_every_piece_is_listed_and_fits_the_budget():
    stats, ids = rows(), dict(re.findall(r"^\t(\w+) = (\d+),$", CONFIG.split("Config.Models = {")[1].split("\n}")[0], re.M))
    assert set(fw.TRIS) == set(MODELS)
    for name in MODELS:
        assert name in ids, f"{name}: ponha {name} = 0 (ou o ID) no Config.Models"
        row = stats[name]
        assert row["script"] == "RodaFrutas.py" and row["triangles"] <= fw.TRIS[name], (name, row["triangles"])
        spins = row.get("spin_axes", {})
        assert set(spins) == set(fw.SPIN.get(name, {})), name
        for label, (point, axis) in fw.SPIN.get(name, {}).items():
            assert spins[label]["point"] == pytest.approx(list(point), abs=1e-3) and spins[label]["axis"] == pytest.approx(list(axis), abs=1e-6), (name, label)
            assert any(p.split("_")[0] == label for p in row["parts"]), (name, label)


def test_the_map_tells_where_everything_is(wheel):
    """O que o Game/Wheel e o WheelRide leem: os atributos, o eixo, onde se espera e onde se sai (no deck, longe da beirada) e as doze cabines, cada
    uma com o número dela e a âncora no pino."""
    a = wheel.attributes
    assert a["Wheel"] is True and a["Radius"] == W["r"] and a["Pods"] == W["pods"] == 12 and a["Rpm"] == W["rpm"]
    assert _spot(wheel, "Hub") == pytest.approx((0, W["hub"], 0))
    deck, top = fw.DECK, fw.DECK["top"]
    for name in ("Board", "Leave"):
        u, y, w = _spot(wheel, name)
        assert y == pytest.approx(top + 3.0) and abs(u) <= deck["x"] - 2 and deck["z0"] + 1.5 <= w <= deck["z1"] - 1, name
        ghost = _kid(wheel, name)
        assert ghost.props["Transparency"] == 1 and not any(ghost.props[k] for k in ("CanCollide", "CanTouch", "CanQuery"))
    pods = sorted((c for c in wheel.children if c.name == "Cabin"), key=lambda c: c.attributes["Pod"])
    assert [c.attributes["Pod"] for c in pods] == list(range(1, 13))
    for k, cabin in enumerate(pods):
        assert cabin.attributes["Model3D"] == f"Cabine{fw.FRUITS[k % 6]}"
        assert _spot(cabin, "Anchor") == pytest.approx((*fw.pin(k), 0.0)), k
    # quem senta fica dentro da cabine de baixo, e quem espera alcança ela com um pulinho
    seat = (0, W["hub"] - W["r"] + fw.SEAT[1], fw.SEAT[2])
    assert math.dist(seat, _spot(wheel, "Board")) < 6 and math.dist(seat, _spot(wheel, "Leave")) < 9
    # a roda não gira pela Vida no mapa (atributo Spin): com gente dentro, quem manda é a hora do servidor
    assert not any("Spin" in c.attributes for c in _walk(wheel))


def test_the_call_to_ride_is_in_both_languages(wheel):
    prompt = _kid(_kid(wheel, "Board"), "WheelPrompt")
    assert prompt.props["ActionText"] == fw.STRINGS["PROMPT_WHEEL"] and prompt.attributes["ActionKey"] == "PROMPT_WHEEL"
    assert prompt.props["ObjectText"] == fw.STRINGS["PROMPT_WHEEL_NAME"] and prompt.attributes["ObjectKey"] == "PROMPT_WHEEL_NAME"
    pt, en = STRINGS.split("\n\ten = {")
    for key, text in fw.STRINGS.items():
        written = text.replace("\n", "\\n")
        assert f'\t\t{key} = "{written}",' in pt and re.search(rf'\t\t{key} = "[^"]+",', en), key


def test_only_the_base_can_be_bumped_into(wheel):
    holders = {c.name: c for c in wheel.children}
    for name, holder in holders.items():
        for q in _walk(holder):
            if "CanCollide" in q.props and q.name != "Hitbox":
                assert not q.props["CanCollide"], (name, q.name)
        hits = [q for q in holder.children if q.name == "Hitbox"]
        assert len(hits) == (len(fw.solid_boxes("RodaBase")) if name == "Base" else 0), name
    # nada no caminho de quem sobe a escadinha até onde se espera
    for cx, _, cz, sx, _, sz, _ in fw.solid_boxes("RodaBase"):
        on_way = abs(cx) - sx / 2 < fw.STEPS["x"] - 0.7 and cz + sz / 2 < fw.DECK["z1"] and cz - sz / 2 > -14
        assert not on_way or cx == 0, (cx, cz)


def test_the_lights_are_calm(wheel):
    """À noite acendem só as lampadinhas (as peças Lampada), na cor delas; de dia nada é neon."""
    stats = rows()
    for name, model in (("Base", "RodaBase"), ("Wheel", "RodaFrutas")):
        attrs = _kid(wheel, name).attributes
        assert attrs["NightGlow"] == "Lampada" and attrs["NightSign"] is True and 0.5 <= attrs["NightTone"] <= 1
        assert any(p.startswith("Lampada_") for p in stats[model]["parts"]), model
    assert not any(p.endswith("_Neon") for name in MODELS for p in stats[name]["parts"])


# ------------------------------------------------------------------------------------------------------------------ a volta inteira

@pytest.fixture(scope="module")
def shapes():
    pytest.importorskip("bpy")
    import RodaFrutas
    return {m.name: m for m in RodaFrutas.build()}


def _edges(model, step=0.05):
    """Pontos ao longo de todas as arestas do modelo."""
    np = pytest.importorskip("numpy")
    out = []
    for g in model.groups.values():
        for e in g["bm"].edges:
            a, b = (np.array(v.co[:]) for v in e.verts)
            out.append(a + np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / step) + 2))[:, None] * (b - a))
    return np.concatenate(out)


def _outline(points):
    """A silhueta de uma cabine vista de frente: em cada altura (e em cada largura), só os dois pontos mais de fora."""
    np = pytest.importorskip("numpy")
    keep = []
    for along, across in ((1, 0), (0, 1)):
        bins = np.round(points[:, along] / 0.08).astype(int)
        order = np.lexsort((points[:, across], bins))
        b = bins[order]
        first = np.concatenate(([True], b[1:] != b[:-1]))
        last = np.concatenate((b[1:] != b[:-1], [True]))
        keep += [points[order][first][:, :2], points[order][last][:, :2]]
    return np.concatenate(keep)


def test_no_cabin_touches_its_neighbour(shapes, ride):
    """Na volta inteira, com as duas balançando o máximo uma contra a outra, sobra espaço entre toda cabine e a vizinha."""
    np = pytest.importorskip("numpy")
    outlines = [_outline(_edges(shapes[name])) for name in CABINS]
    swing = math.radians(_number(ride, "Max"))
    for k, mine in enumerate(outlines):
        other = outlines[(k + 1) % 6]
        moves = swing * (np.linalg.norm(mine, axis=1).max() + np.linalg.norm(other, axis=1).max())
        for deg in range(0, 360, 5):
            a, b = math.radians(deg), math.radians(deg + 30)
            d = np.array([W["r"] * (math.cos(b) - math.cos(a)), W["r"] * (math.sin(b) - math.sin(a))])
            gap = math.sqrt(((mine[:, None] - (other + d)[None]) ** 2).sum(-1).min())
            assert gap > moves + 0.05, (CABINS[k], CABINS[(k + 1) % 6], deg, round(gap, 2), round(moves, 2))


def test_no_cabin_touches_the_wheel_the_legs_or_the_sand(shapes):
    np = pytest.importorskip("numpy")
    cabins = np.concatenate([_edges(shapes[name]) for name in CABINS])
    depth, reach, low = abs(cabins[:, 2]).max(), np.linalg.norm(cabins[:, :2], axis=1).max(), cabins[:, 1].min()
    assert depth < W["gap"] and -low <= W["drop"] + 0.4
    # a roda: entre os dois planos, só o miolo (que a cabine de cima não alcança) e os pinos
    p = _edges(shapes["RodaFrutas"], 0.2)
    radius = np.hypot(p[:, 0], p[:, 1] - W["hub"])
    between = abs(p[:, 2]) < depth + 0.05
    assert not (between & (radius > W["r"] - reach - 0.05) & (radius < W["r"] - 0.7)).any(), sorted(radius[between].round(1))[-5:]
    # o que não gira: fora do caminho das cabines, ou embaixo delas
    p = _edges(shapes["RodaBase"], 0.2)
    swept = (np.hypot(p[:, 0], p[:, 1] - W["hub"]) < W["r"] + reach) & (np.hypot(p[:, 0], p[:, 1] - W["hub"]) > W["r"] - reach)
    lowest = W["hub"] - W["r"] + low
    assert lowest > 0.3, lowest
    assert not (swept & (abs(p[:, 2]) < depth + 0.1) & (p[:, 1] > lowest - 0.1)).any()


# ------------------------------------------------------------------------------------------------------------------ na Praia

@pytest.fixture(scope="module")
def beach():
    common.reset()
    root = Inst("Folder", "Workspace", children=world.build_world(build.read_asset_ids()))
    found = [m for m in _walk(root) if m.name == "FruitWheel"]
    assert len(found) == 1
    return root, found[0]


def test_it_stands_on_the_dry_sand(beach):
    """No lugar da roda de antes: na areia seca, entre a calçada e o mar, longe da travessa da zona, com nada do cenário dentro dela."""
    root, wheel = beach
    x, y, z = _kid(wheel, "Hub").props["CFrame"].p
    x0 = world.zone_x0(2)
    assert x0 + 25 < x < x0 + world.ZL - 25 and y == pytest.approx(world.FLOOR + W["hub"])
    inner = common.MAP["AvenueWidth"] / 2 + 10  # a pista e a calçada
    out = max(abs(c[2]) for c in _corners(wheel))
    assert min(abs(c[2]) for c in _corners(wheel)) > inner and out < common.TERRAIN["Shore"], out
    boxes = [m for m in _walk(root) if m.cls == "Model" and m.attributes.get("Model3D") and m not in list(_walk(wheel))]
    near = [m for m in boxes if any(c.name == "Anchor" and math.dist(_flat(c), (x, z)) < 9 for c in m.children)]
    assert not near, [m.attributes["Model3D"] for m in near]


def _flat(part):
    p = part.props["CFrame"].p
    return p[0], p[2]


def _corners(wheel):
    """Os cantos da base no mapa: as pernas, a escadinha, o siri e a placa da altura."""
    for c in _walk(wheel):
        if c.name == "Hitbox":
            yield c.props["CFrame"].p


def test_the_old_wheel_draws_the_same_from_the_map():
    """O sorteio do mapa anda igual ao da roda de antes: 18 tons, e mais nada."""
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        common.RNG.seed(5)
        for _ in range(18):
            common.vary((0, 0, 0), common.RNG)
        after = common.RNG.getstate()
        common.RNG.seed(5)
        props.ferris_wheel(Inst("Model", "Praia"), 0, 0, 0, 0)
        assert common.RNG.getstate() == after
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


def test_the_parasol_never_reaches_a_base(beach, ride):
    """O voo mais longo (do alto, em linha reta, com toda a folga que o servidor dá) acaba bem antes de qualquer base: não vira atalho por cima do muro."""
    fly = re.search(r"Fly = \{(.*?)\}", ride, re.S).group(1)
    hop, fall = _number(fly, "Hop"), _number(fly, "Fall")
    settle = (hop + fall) / _number(fly, "Gravity")
    high = W["hub"] + W["r"] + fw.SEAT[1] + 3  # do banco lá em cima até o fundo da água rasa
    seconds = settle + (high + (hop - fall) / 2 * settle) / fall + _number(fly, "Late")
    far = seconds * _number(fly, "Speed") + _number(fly, "Slack")
    x, _, z = _kid(beach[1], "Hub").props["CFrame"].p
    corner = math.hypot(common.MAP["PlotWidth"], common.MAP["PlotDepth"]) / 2
    for cx, cz, *_ in trampolines.plot_rects(common.MAP):
        assert math.hypot(cx - x, cz - z) - corner > far + 10, (cx, cz, far)
