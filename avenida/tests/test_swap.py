import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder"))

import common  # noqa: E402
import swap  # noqa: E402
from rbxlx import Inst  # noqa: E402

CYLINDER = common.CYL


def setup_function():
    common.reset()


def test_anchor_sets_attributes_and_ghost():
    m = Inst("Model", "Banco")
    a = swap.anchor(m, "Banco", 10, 0.05, -30, ry=90, scale=1.5)
    assert m.attributes == {"Model3D": "Banco", "Model3DScale": 1.5}
    assert a.name == "Anchor" and a in m.children
    assert a.props["Transparency"] == 1.0
    assert a.props["CanCollide"] is False and a.props["CanQuery"] is False and a.props["CanTouch"] is False
    assert common.ANCHORS[-1] == ("Banco", (10, 0.05, -30), 90, 1.5)


def test_anchor_without_scale_has_no_scale_attribute():
    m = Inst("Model", "Lixeira")
    swap.anchor(m, "Lixeira", 0, 0, 0)
    assert m.attributes == {"Model3D": "Lixeira"}


def test_hitbox_is_invisible_solid_and_queryable():
    m = Inst("Model", "Banco")
    h = swap.hitbox(m, 1, 2, 3, 4, 5, 6)
    assert h.name == "Hitbox" and h in m.children
    assert h.props["Transparency"] == 1.0
    assert h.props.get("CanCollide", True) is True
    assert h.props["CanTouch"] is False
    assert h.props.get("CanQuery", True) is True
    r = swap.hitbox(m, 0, 1, 0, 2, 3, 2, round_=True)
    assert r.props["Shape"].value == CYLINDER
    assert r.props["Size"].x == 3 and r.props["Size"].y == 2  # altura no eixo do cilindro, diâmetro nos outros


def test_reset_clears_anchors():
    swap.anchor(Inst("Model", "A"), "A", 0, 0, 0)
    assert common.ANCHORS
    common.reset()
    assert common.ANCHORS == []


def test_anchor_colors_attribute():
    import base64
    import struct

    m = Inst("Model", "Carro")
    swap.anchor(m, "CarroHatch", 0, 0, 0, scale=1.15, colors={"Body": (255, 0, 0), "Trim": (10, 200, 30)})
    assert m.attributes["Color_Body"] == (255, 0, 0) and m.attributes["Color_Trim"] == (10, 200, 30)
    assert m.attributes["Model3D"] == "CarroHatch" and m.attributes["Model3DScale"] == 1.15
    import rbxlx

    data = base64.b64decode(rbxlx._attributes_blob({"Color_Body": (255, 0, 128)}))
    n, kl = struct.unpack_from("<II", data, 0)
    assert n == 1 and data[8:8 + kl] == b"Color_Body"
    assert data[8 + kl] == 0x0F  # Color3
    r, g, b = struct.unpack_from("<fff", data, 9 + kl)
    assert (r, g, round(b, 4)) == (1.0, 0.0, round(128 / 255, 4)) and len(data) == 9 + kl + 12


def test_anchor_without_colors_has_no_color_attributes():
    m = Inst("Model", "Banco")
    swap.anchor(m, "Banco", 0, 0, 0, colors={})
    assert not [k for k in m.attributes if k.startswith("Color_")]


def test_anchor_alphas_attribute():
    """alphas: Alpha_<Rótulo> (número) deixa as peças <Rótulo>_... do modelo transparentes depois da troca (o vidro)."""
    m = Inst("Model", "InteriorJoalheria")
    swap.anchor(m, "InteriorJoalheria", 0, 0.2, 24, alphas={"Vidro": 0.55})
    assert m.attributes["Alpha_Vidro"] == 0.55 and isinstance(m.attributes["Alpha_Vidro"], float)
    n = Inst("Model", "Banco")
    swap.anchor(n, "Banco", 0, 0, 0)
    assert not [k for k in n.attributes if k.startswith("Alpha_")]


def test_hitboxes_place_model_boxes_in_the_anchor_frame():
    """swap.hitboxes: as caixas do modelo (frame da âncora, escala 1) viram Hitboxes escaladas, giradas e no lugar."""
    m = Inst("Model", "Casa")
    hs = swap.hitboxes(m, [(0, 2, 0, 4, 4, 6, False), (1, 3, -5, 0.5, 6, 0.5, True)], 100, -0.15, 50, ry=180, scale=2)
    assert len(hs) == 2 and all(h.name == "Hitbox" and h in m.children for h in hs)
    body, post = hs
    assert tuple(round(c, 6) for c in body.props["CFrame"].p) == (100, 3.85, 50)
    assert (body.props["Size"].x, body.props["Size"].y, body.props["Size"].z) == (8, 8, 12)
    # giro 180: o +X e o -Z do modelo viram -X e +Z do mundo
    assert tuple(round(c, 6) for c in post.props["CFrame"].p) == (98, 5.85, 60)
    assert post.props["Shape"].value == CYLINDER and post.props["Size"].x == 12 and post.props["Size"].y == 1
