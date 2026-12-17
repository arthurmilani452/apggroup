"""Portais das zonas (fase 3, Task 25): uma cortina brilhante na cor da zona entre os pilares de cada arco de zona. Peça fina,
sem colisão, toque nem consulta, com o atributo Portal; o WorldLife (StarterPlayerScripts) a faz ondular."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
from common import ZONE_COLORS  # noqa: E402
from test_builder import _attrs, _prop, _size, _workspace  # noqa: E402
from test_builder import _walk as _walk_xml  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _portals(tmp_path):
    """{zona: item da peça Portal} do mapa montado (XML)."""
    ws = _workspace(tmp_path)
    return {_attrs(i)["Portal"]: i for i in _walk_xml(ws) if "Portal" in _attrs(i)}


def _color_xml(item):
    c = _prop(item, "Color3uint8")
    v = int(c.text)
    return (v >> 16) & 255, (v >> 8) & 255, v & 255


def test_zone_portals(tmp_path):
    ports = _portals(tmp_path)
    assert sorted(ports) == [1, 2, 3, 4, 5]
    for n, p in ports.items():
        assert float(_prop(p, "Transparency").text) == pytest.approx(0.6), n
        for k in ("CanCollide", "CanTouch", "CanQuery", "CastShadow"):
            assert _prop(p, k).text == "false", (n, k)
        assert _color_xml(p) == ZONE_COLORS[n][1], n
        sx, sy, sz = _size(p)
        assert sx <= 0.5 and sz > 30 and sy > 8, n
        assert [t.get("class") for t in p.findall("Item")] == ["Texture", "Texture"], n


def test_portal_texture_both_faces():
    root = decor.Inst("Model", "T")
    decor.zone_arch(root, 2, 300.0, "2 · X", "K", (250, 250, 250), (46, 214, 200), (46, 214, 200), (255, 255, 255), y0=decor.FLOOR, half=26.0)
    portal = [c for c in root.children if "Portal" in c.attributes]
    assert len(portal) == 1
    faces = sorted(t.props["Face"].value for t in portal[0].children if t.cls == "Texture")
    assert faces == [0, 3]  # direita e esquerda (a cortina é fina em X)


def test_portal_does_not_touch_pillars_or_beam():
    common.BOXES.clear()
    root = decor.Inst("Model", "T")
    decor.zone_arch(root, 2, 300.0, "2", "K", (250, 250, 250), (46, 214, 200), (46, 214, 200), (255, 255, 255), y0=decor.FLOOR, half=26.0)
    assert common.check_overlaps(common.BOXES) == []
    portal = next(b for b in common.BOXES if b[2][0] <= 0.5 and b[2][2] > 30)
    for name, pos, size, ry, reason in common.BOXES:
        if name in ("Pillar", "PillarCap", "PillarFoot", "Beam"):
            gap_z = abs(pos[2] - portal[1][2]) - size[2] / 2 - portal[2][2] / 2
            gap_y = abs(pos[1] - portal[1][1]) - size[1] / 2 - portal[2][1] / 2
            assert max(gap_z, gap_y) > 0.05, name


def test_portal_draws_no_random_numbers():
    state = []
    for with_portal in (True, False):
        common.RNG.seed(7)
        root = decor.Inst("Model", "T")
        if with_portal:
            decor.zone_portal(root, 3, 100.0, decor.FLOOR, 26.0, 17.0, 4.0, 2.0)
        state.append(common.RNG.random())
    assert state[0] == state[1]


def test_portal_config_matches_builder():
    text = open(CONFIG, encoding="utf-8").read()
    m = re.search(r"Portal = \{[^}]*Alpha = ([\d.]+)", text)
    assert m and float(m.group(1)) == pytest.approx(decor.PORTAL_ALPHA)


def test_portal_does_not_cover_the_zone_sign(tmp_path):
    """Revisão final (T25): a cortina de cada zona não fica na frente da placa da zona (a do arco). Onde a cortina passa a
    menos de 2 studs da placa em X (a zona 1: a placa pende entre os pilares, na linha da cortina), a cortina termina abaixo
    da placa; nas outras zonas a placa fica em cima da viga, longe da cortina."""
    from test_builder import _kids, _name, _pos
    ws = _workspace(tmp_path)
    ports = _portals(tmp_path)
    arches = {_attrs(i)["Zone"]: i for i in _walk_xml(ws) if i.get("class") == "Model" and _name(i).startswith("ZoneArch")}
    assert sorted(arches) == [1, 2, 3, 4, 5]
    near = 0
    for n, arch in arches.items():
        sign = _kids(arch)["Sign"]
        sx, sy, sz = _pos(sign)
        sign_bottom = sy - _size(sign)[1] / 2
        px, py, pz = _pos(ports[n])
        portal_top = py + _size(ports[n])[1] / 2
        if abs(px - sx) < 2.0:
            near += 1
            assert portal_top <= sign_bottom - 0.1, (n, round(portal_top, 2), round(sign_bottom, 2))
    assert near >= 1  # a zona 1 é conferida de verdade
