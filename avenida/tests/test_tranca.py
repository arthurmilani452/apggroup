"""
As portas trancadas por pistões (Config.Hacker): o desenho do Blender (art/blender/Tranca.py), a tranca do mapa (builder/doorlock.py), os números do
Config e os textos contam a mesma história; o pistão descido some no chão; a passagem fica livre para quem está dentro sair; e ninguém entra por
janela, fundo, lado ou teto. No Roblox de verdade, quem confere é o tools/smoke/hacker_check.py.
"""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
OUT = os.path.join(AVENIDA, "art", "blender", "out")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, os.path.join(AVENIDA, "art", "blender"))
import common  # noqa: E402
import doorlock  # noqa: E402
import shops  # noqa: E402

CONFIG = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
STRINGS = open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8").read()
HACKER = CONFIG[CONFIG.index("\nConfig.Hacker = {"):]
HACKER = HACKER[:HACKER.index("\n}\n")]
IDS = tuple(doorlock.LOCKS)
_PARTS, _DRAWN = {}, {}


def number(name):
    return float(re.search(r"\b%s = ([\d.]+)" % name, HACKER).group(1))


def pair(name):
    return [float(v) for v in re.search(r"\b%s = \{ ([-\d.]+), ([-\d.]+) \}" % name, HACKER).groups()]


def parts(shop):
    if shop not in _PARTS:
        _PARTS[shop] = shops.frame_parts(shop)
    return _PARTS[shop]


def drawn(shop):
    """{rótulo: (mín, máx)} do desenho do Tranca.py, no frame da âncora."""
    if not _DRAWN:
        pytest.importorskip("bpy")
        import Tranca

        for m in Tranca.build():
            found = _DRAWN.setdefault(m.name, {})
            for group in m.groups.values():
                for v in group["bm"].verts:
                    lo, hi = found.setdefault(group["label"].split("_")[0], ([1e9] * 3, [-1e9] * 3))
                    for i in range(3):
                        lo[i], hi[i] = min(lo[i], v.co[i]), max(hi[i], v.co[i])
    return _DRAWN["Tranca" + shop]


def test_config_builder_and_models_agree():
    shops_ = dict(re.findall(r"(\w+) = \{ Pistons = (\d)", HACKER))
    assert {k: int(v) for k, v in shops_.items()} == {k: len(v["x"]) for k, v in doorlock.LOCKS.items()} == {"Posto": 2, "Eletronicos": 3, "Joalheria": 4}
    assert number("Travel") == doorlock.TRAVEL
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        stats = {row["name"]: row for row in json.load(f)}
    for shop, look in doorlock.LOCKS.items():
        row = stats["Tranca" + shop]
        assert row["script"] == "Tranca.py" and row["pivot"] is True and row["triangles"] <= 5000, shop
        labels = {part.split("_")[0] for part in row["parts"]}
        for k, x in enumerate(look["x"], 1):
            assert {f"P{k}", f"L{k}"} <= labels, (shop, k)
            lamp = next(at for name, at in row["part_centers"].items() if name.startswith(f"L{k}_"))
            assert abs(lamp[0] - x) < 0.05 and abs(lamp[2] + doorlock.OUT) < 0.05, (shop, k, lamp)
        assert f"P{len(look['x']) + 1}" not in labels, shop
        assert list(look["x"]) == sorted(look["x"], reverse=True), (shop, "o primeiro é o da esquerda de quem olha da rua")


@pytest.mark.parametrize("shop", IDS)
def test_a_lowered_piston_disappears_in_the_floor(shop):
    boxes = drawn(shop)
    for k in range(1, len(doorlock.LOCKS[shop]["x"]) + 1):
        for label in (f"P{k}", f"L{k}"):
            lo, hi = boxes[label]
            assert hi[1] > 6.5, (shop, label, "bem visível da rua", hi[1])
            assert hi[1] - doorlock.TRAVEL < 0.8, (shop, label, "no chão, só a luz aparece", hi[1] - doorlock.TRAVEL)
        assert boxes[f"L{k}"][1][1] - doorlock.TRAVEL > 0.2, (shop, k, "a luz verde continua à vista", boxes[f"L{k}"][1][1] - doorlock.TRAVEL)


@pytest.mark.parametrize("shop", IDS)
def test_nothing_of_the_lock_blocks_who_is_inside(shop):
    solid = [p for p in parts(shop) if p["path"].startswith("DoorLock/") and p["collide"]]
    assert [p["name"] for p in solid] == ["Hitbox", "Hitbox"], [p["name"] for p in solid]
    for p in solid:
        assert abs(p["pos"][0]) - p["size"][0] / 2 >= 8 - 1e-6, (shop, "o vão continua com 16 studs", p["pos"], p["size"])
    card = next(p for p in parts(shop) if p["path"] == "DoorLock/Card")
    assert card["pos"][1] - card["size"][1] / 2 > 8, (shop, "a placa passa por cima da cabeça", card["pos"])


def test_the_screens_wall_covers_the_whole_doorway():
    assert number("U") >= 8  # o primeiro U é o de Inside: a loja toda
    wall = HACKER[HACKER.index("Wall = {"):]
    across, high = (float(re.search(r"\b%s = ([\d.]+)" % k, wall).group(1)) for k in ("U", "H"))
    near, far = (float(v) for v in re.search(r"W = \{ ([-\d.]+), ([-\d.]+) \}", wall).groups())
    assert across >= 8 and high >= shops.DOOR_TOP
    for shop in IDS:
        assert near <= 0 and far >= doorlock.OUT + doorlock.LOCKS[shop]["r"], (shop, near, far)  # da parede até a frente do pistão


def _hit(p, start, step):
    """Quanto do segmento falta para bater na peça (caixa girada), ou None."""
    r, size = p["rot"], p["size"]
    d = [start[i] - p["pos"][i] for i in range(3)]
    t0, t1 = 0.0, 1.0
    for axis in range(3):
        o = sum(r[3 * i + axis] * d[i] for i in range(3))
        v = sum(r[3 * i + axis] * step[i] for i in range(3))
        half = size[axis] / 2
        if abs(v) < 1e-9:
            if abs(o) > half:
                return None
            continue
        a, b = sorted(((-half - o) / v, (half - o) / v))
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return None
    return t0


@pytest.mark.parametrize("shop", IDS)
def test_the_only_way_in_is_the_front_door(shop):
    solid = [p for p in parts(shop) if p["collide"] and not p["path"].startswith("FrontDoor")]
    holes = []

    def ray(x, y, z, dx, dy, dz):
        if not any(_hit(p, (x, y, z), (dx, dy, dz)) is not None for p in solid):
            holes.append((x, y, z))

    for y in (1, 3, 5, 7, 9, 11, 13):
        for u in range(-42, 43, 3):
            if abs(u) > 8.5 or y > shops.DOOR_TOP:
                ray(u, y, -6, 0, 0, 11)
            ray(u, y, 78, 0, 0, -11)
        for z in range(3, 71, 4):
            ray(-50, y, z, 14, 0, 0)
            ray(50, y, z, -14, 0, 0)
    for u in range(-41, 42, 6):
        for z in range(3, 71, 6):
            ray(u, 60, z, 0, -58, 0)
    assert not holes, (shop, len(holes), holes[:6])
    before = len(solid)
    ray(0, 3, -6, 0, 0, 11)
    assert holes and before, (shop, "o vão da porta é aberto na conta (senão o teste não prova nada)")


def test_card_texts_are_the_games():
    for shop, (big, small) in doorlock.CARD_TEXT.items():
        pt = re.search(r'\bLOCK_%s = "((?:[^"\\]|\\.)*)"' % shop, STRINGS).group(1)
        assert pt == f"{big}\\n{small}", (shop, pt)


def test_the_lock_does_not_touch_the_maps_draw():
    state = common.RNG.getstate()
    from rbxlx import Inst

    boxes, anchors = len(common.BOXES), len(common.ANCHORS)
    try:
        for shop in IDS:
            assert doorlock.build(Inst("Model", shop), shop, 0, 0.2, 24, 0) is not None
        assert doorlock.build(Inst("Model", "Pastelaria"), "Pastelaria", 0, 0.2, 24, 0) is None
        assert common.RNG.getstate() == state
    finally:
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]
