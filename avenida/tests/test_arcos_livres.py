"""A entrada de cada zona fica aberta: só o arco com o nome. A cortina de luz entre os pilares (fase 3, Task 25) saiu a pedido do dono:
ofuscava a entrada e escondia a rua."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

from test_builder import _attrs, _kids, _name, _pos, _size, _walk, _workspace  # noqa: E402

PARTS = ("Part", "MeshPart", "WedgePart")


def test_the_way_through_each_arch_is_open(tmp_path):
    ws = _workspace(tmp_path)
    arches = {_attrs(m)["Zone"]: m for m in _walk(ws) if m.get("class") == "Model" and _name(m).startswith("ZoneArch")}
    assert sorted(arches) == [1, 2, 3, 4, 5, 6]
    assert not [_name(p) for p in _walk(ws) if "Portal" in _attrs(p)]
    parts = [p for p in _walk(_kids(ws)["Map"]) if p.get("class") in PARTS]
    for n, arch in arches.items():
        x = _pos(_kids(arch)["Sign"])[0]
        wide = [_name(p) for p in parts if abs(_pos(p)[0] - x) < 2.5 and abs(_pos(p)[2]) < 10 and _size(p)[0] < 1 and _size(p)[2] > 20
                and _pos(p)[1] - _size(p)[1] / 2 < 8 and _size(p)[1] > 4]
        assert wide == [], (n, wide)
