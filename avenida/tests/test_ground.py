import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "checker"))

import build  # noqa: E402
import common  # noqa: E402
import ground  # noqa: E402
import make  # noqa: E402

KEYS = ["bairro", "praia", "deserto", "neon", "nobre", "financeiro", "montanha", "vulcao"]
IDS = {f"xadrez_{k}": f"rbxassetid://{1000 + i}" for i, k in enumerate(KEYS)}


def setup_function():
    common.reset()


def _inside(regions, x, z):
    return any(x0 <= x <= x1 and z0 <= z <= z1 for _, x0, x1, z0, z1 in regions)


def test_regions_cover_floor_without_water():
    regs = ground.regions()
    assert {r[0] for r in regs} == set(KEYS)
    for _, x0, x1, z0, z1 in regs:
        assert x1 - x0 <= 2048 and z1 - z0 <= 2048 and x1 > x0 and z1 > z0
    for px, pz, sx, sz in common.TERRAIN["Ponds"]:
        assert not _inside([r for r in regs if r[1] < px + sx / 2 and r[2] > px - sx / 2], px, pz)
        assert not any(x0 < px + sx / 2 and x1 > px - sx / 2 and z0 < pz + sz / 2 and z1 > pz - sz / 2 for _, x0, x1, z0, z1 in regs)
    # o mar da praia (zona 2, de |z| = Shore para fora) fica de fora; a areia seca e a avenida ficam dentro
    zx = 45 + 200 + 100
    assert not _inside(regs, zx, common.TERRAIN["Shore"] + 40) and not _inside(regs, zx, -(common.TERRAIN["Shore"] + 40))
    assert _inside(regs, zx, 0) and _inside(regs, zx, 60)
    # a cobertura é a do chão plano: praça, bases e cada zona
    assert _inside(regs, 0, 0) and _inside(regs, -250, 250) and _inside(regs, 1600, 0)


def test_layer_is_visual_only():
    layer = ground.layer(IDS)
    assert layer.name == "Checker" and layer.children
    top = common.TERRAIN["Top"] + 0.05
    for p in layer.children:
        assert p.props["CanCollide"] is False and p.props["CanTouch"] is False and p.props["CanQuery"] is False
        assert p.props["CastShadow"] is False
        assert abs(p.props["Size"].y - 0.12) < 1e-9
        assert abs(p.props["CFrame"].p[1] + p.props["Size"].y / 2 - top) < 1e-9
        (tex,) = p.children
        assert tex.cls == "Texture" and tex.props["Face"].value == 1
        assert tex.props["StudsPerTileU"] == 16 and tex.props["StudsPerTileV"] == 16
        assert tex.props["Texture"].url.startswith("rbxassetid://")


def test_layer_reads_asset_ids():
    assert ground.layer({}).children == []
    only = ground.layer({"xadrez_praia": "rbxassetid://7"})
    assert len(only.children) == 1 and only.children[0].children[0].props["Texture"].url == "rbxassetid://7"
    assert len(ground.layer(IDS).children) == len(ground.regions())


def test_checker_layer_not_coplanar(tmp_path):
    """Nenhuma peça visível com a face de cima no plano do topo da camada (cintilaria)."""
    build.build(str(tmp_path / "a.rbxlx"))
    top = common.TERRAIN["Top"] + 0.05
    regs = ground.regions()
    bad = []
    for name, (cx, cy, cz), (sx, sy, sz), ry, reason in common.BOXES:
        if reason or name.startswith("Checker") or not _inside(regs, cx, cz):
            continue
        if abs(cy + sy / 2 - top) < 0.05 - 1e-9:
            bad.append((name, round(cx, 1), round(cz, 1), cy + sy / 2))
    assert bad == [], bad[:10]


def test_make_png_two_tones():
    for key, (light, dark) in ground.TONES.items():
        im = make.render(key)
        assert im.size == (256, 256) and im.mode == "RGB"
        assert im.getpixel((64, 64)) == light and im.getpixel((192, 64)) == dark
        assert im.getpixel((64, 192)) == dark and im.getpixel((192, 192)) == light
        border = im.getpixel((2, 2))
        assert border != light and all(b < a for a, b in zip(light, border))
