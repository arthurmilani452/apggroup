"""
Esconderijos e bueiros da fuga no mapa (builder/hideouts.py; Config.Escape): quantos por zona, onde ficam, os prompts com os textos
dos dois idiomas, e o resto do mapa igual (nada sorteia).
"""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import decor  # noqa: E402
import hideouts  # noqa: E402
import shops  # noqa: E402
import world  # noqa: E402

SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")


@pytest.fixture(scope="module")
def mapa():
    common.reset()
    return world.build_world()


def _kid(inst, name):
    return next(c for c in inst.children if c.name == name)


def _walk(inst):
    for c in inst.children:
        yield c
        yield from _walk(c)


def _pos(p):
    return p.props["CFrame"].p


def _places(mapa, folder):
    return _kid(mapa[0], folder).children


def test_hiding_models(mapa):
    """Cada esconderijo troca pelo modelo de esconder (e só eles): o jogador vê de longe quais lixeiras e arbustos servem."""
    want = {"Lixeira": "LixeiraEsconde", "Arbusto": "ArbustoEsconde"}
    hides = [(want[p.attributes["Kind"]], _pos(p)[0], _pos(p)[2]) for p in _places(mapa, "Hideouts")]
    got = []
    for c in _walk(mapa[0]):
        if c.attributes.get("Model3D") in want.values():
            x, _, z = _pos(_kid(c, "Anchor"))
            got.append((c.attributes["Model3D"], x, z))
    key = lambda t: (t[0], round(t[1], 1), round(t[2], 1))  # noqa: E731
    assert sorted(map(key, got)) == sorted(map(key, hides))
    for c in _walk(mapa[0]):  # a frente (o -Z do modelo) olha para a rua, que fica em z = 0
        if c.attributes.get("Model3D") in want.values():
            cf = _kid(c, "Anchor").props["CFrame"]
            assert -cf.r[8] * cf.p[2] < 0, (c.attributes["Model3D"], cf.p)
    listed = [a for a in common.ANCHORS if a[0] in want.values()]
    assert sorted(key((n, p[0], p[2])) for n, p, *_ in listed) == sorted(map(key, got))


def test_bushes_stand_outside(mapa):
    """Nenhum arbusto de esconder nasce dentro de uma loja nem embaixo de telhado, e todos ficam plantados no chão."""
    solid = world._walk_parts([i for i in mapa if i.name != "Zones"])
    for p in _places(mapa, "Hideouts"):
        x, _, z = _pos(p)
        if p.attributes["Kind"] == "Arbusto":
            above = [q.name for q, shape, _ in solid if 6.0 <= shape[-2] < hideouts.SKY - 1.0
                     and any(world._span_hit((x - dx, z - dz), (x + dx, z + dz), shape, 0.0) for dx, dz in ((2.5, 0), (0, 2.5)))]
            assert not above, (p.name, x, z, above[:4])
    for c in _walk(_kid(mapa[0], "HideoutDecor")):
        if c.name == "Anchor":
            assert _pos(c)[1] <= world.FLOOR - 0.2


def test_count_per_zone(mapa):
    """De 4 a 6 esconderijos em cada zona de 2 a 6, com lixeira e arbusto em todas, e dois bueiros ou mais; nada nas outras."""
    hides, sewers = _places(mapa, "Hideouts"), _places(mapa, "Sewers")
    for zone in range(1, 9):
        kinds = [p.attributes["Kind"] for p in hides if p.attributes["Zone"] == zone]
        tunnels = [p for p in sewers if p.attributes["Zone"] == zone]
        if zone in hideouts.ZONES:
            assert 4 <= len(kinds) <= 6 and {"Lixeira", "Arbusto"} == set(kinds), (zone, kinds)
            assert len(tunnels) >= 2, zone
        else:
            assert not kinds and not tunnels, zone
    for p in hides + sewers:
        assert hideouts._zone(_pos(p)[0]) == p.attributes["Zone"]
    names = [p.name for p in hides + sewers]
    assert len(names) == len(set(names))


def test_config_agrees():
    """As zonas e as quantidades são as do Config.Escape."""
    text = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    block = text[text.index("Config.Escape = {"):]
    assert re.search(r"PerZone = \{ (\d), (\d) \}, Zones = \{ ([\d, ]+) \}", block).groups() == ("4", "6", "2, 3, 4, 5, 6")
    assert hideouts.PER_ZONE == (4, 6) and hideouts.ZONES == (2, 3, 4, 5, 6)
    assert re.search(r"Sewer = \{[^}]*MinPerZone = 2", block)


def test_ghosts_with_prompts(mapa):
    """Cada lugar é uma peça fantasma (não colide, não aparece) com um prompt de um toque, ligado pelo Game/Escape."""
    text = open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8").read()
    for folder, name in (("Hideouts", "HidePrompt"), ("Sewers", "SewerPrompt")):
        for p in _places(mapa, folder):
            assert p.props["CanCollide"] is False and p.props["Transparency"] == 1 and p.props["CanQuery"] is False
            (prompt,) = p.children
            assert prompt.cls == "ProximityPrompt" and prompt.name == name and prompt.props["HoldDuration"] == 0.0
            assert prompt.props["MaxActivationDistance"] == hideouts.REACH
            for key in ("ActionKey", "ObjectKey"):
                assert len(re.findall(rf"\b{prompt.attributes[key]} = ", text)) == 2, prompt.attributes[key]


def test_hideouts_are_on_their_objects(mapa):
    """Cada esconderijo está no meio de uma lixeira ou de um arbusto grande de verdade, longe um do outro e da porta das lojas."""
    bins = [_pos(c) for c in _walk(mapa[0]) if c.name == "Bin" and c.cls == "Part"]
    bushes = [_pos(c) for c in _walk(_kid(mapa[0], "HideoutDecor")) if c.name == "Bush" and c.cls == "Part"]
    hides = _places(mapa, "Hideouts")
    for p in hides:
        x, _, z = _pos(p)
        near = bins if p.attributes["Kind"] == "Lixeira" else bushes
        assert min(math.hypot(x - q[0], z - q[2]) for q in near) < 0.01, p.name
        assert abs(z) > world.ROAD_HALF, "na calçada ou depois dela, nunca na pista"
        if p.attributes["Kind"] == "Arbusto":
            for q in hides:
                if q is not p:
                    assert math.hypot(x - _pos(q)[0], z - _pos(q)[2]) >= hideouts.APART, (p.name, q.name)
            for sid in common.SHOPS:
                if (shops.SIDE[sid] > 0) == (z > 0):
                    assert abs(x - shops.center_x(sid)) >= hideouts.DOOR_FREE, (p.name, sid)


def test_bank_plaza_has_no_bush(mapa):
    """Na zona 6 nenhum arbusto nasce na praça do Banco Cofrão nem na frente dele (o chão dela é baixo e parecia vago)."""
    import travessas
    bank = travessas.BANK
    for p in _places(mapa, "Hideouts"):
        x, _, z = _pos(p)
        if p.attributes["Kind"] == "Arbusto":
            assert not (z * bank["side"] > 0 and bank["lot"][0] < x < bank["lot"][1]), (p.name, x, z)


def test_bushes_clear(mapa):
    """Nenhum arbusto novo encosta em algo que colide nem fica em cima de uma pista dos pedestres."""
    parts = world._walk_parts([c for c in mapa if c.name not in ("Plots", "Zones")])
    solid = [(p, s) for p, s, _ in parts if p.props.get("CanCollide", True) and s[-1] > world.FLOOR + 0.6 and s[-2] < world.FLOOR + 5]
    lanes = [world._walk_shape(p) for p in _kid(mapa[0], "Walkways").children]
    for p in _places(mapa, "Hideouts"):
        if p.attributes["Kind"] == "Arbusto":
            x, _, z = _pos(p)
            r = hideouts.BUSH_D / 2
            for part, s in solid:
                assert not world._span_hit((x - r, z), (x + r, z), s, 0), (p.name, part.name)
            for s in lanes:
                assert not world._span_hit((x - r, z), (x + r, z), s, 0), p.name


def test_sewers_on_manholes(mapa):
    """Cada bueiro-túnel está em cima de um bueiro da pista, e os da mesma zona ficam longe um do outro (vale a viagem)."""
    rims = [_pos(c) for c in _walk(mapa[0]) if c.name == "Manhole"]
    sewers = _places(mapa, "Sewers")
    for p in sewers:
        x, y, z = _pos(p)
        assert any(math.hypot(x - q[0], z - q[2]) < 0.01 for q in rims) and abs(z) + decor.MANHOLE_D / 2 < world.ROAD_HALF
        assert abs(y - world.ROAD) < 0.3
        mates = [_pos(q) for q in sewers if q is not p and q.attributes["Zone"] == p.attributes["Zone"]]
        assert min(math.hypot(x - q[0], z - q[2]) for q in mates) >= hideouts.SEWER_APART


def test_same_every_build(mapa):
    """Dois mapas montados em seguida põem os esconderijos nos mesmos lugares."""
    want = [(p.name, _pos(p)) for f in ("Hideouts", "Sewers") for p in _places(mapa, f)]
    common.reset()
    again = world.build_world()
    assert want == [(p.name, _pos(p)) for f in ("Hideouts", "Sewers") for p in _places(again, f)]
