"""Natureza em 3D (fase 3, Task 19b): os arbustos, as flores, os canteiros, as cercas vivas, as floreiras, as pedras e o arco
de cerca viva do mapa viram âncoras dos modelos do Blender (art/blender/Natureza.py; as medidas em builder/nature.py), os
dois lagos e as pedras do lado da praça saem, e o sorteio do resto do mapa fica igual.

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Natureza)."""
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import decor  # noqa: E402
import nature  # noqa: E402
import props  # noqa: E402
import swap  # noqa: E402
import world  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import BLENDER, _edge_points, _in_hitbox, _islands, _visible_box, _walk_inst, rows  # noqa: E402
from test_builder import (PART_CLASSES, _attrs, _flag, _kids, _name, _near, _parts, _pos, _rgb, _size, _walk,  # noqa: E402
                          _workspace)

# o Model em blocos de cada ajudante -> os modelos que a âncora dele pode ter
HOLDERS = {"Bush": set(nature.BUSHES), "Flowers": {"Flores"}, "FlowerBed": {"Canteiro"}, "Hedge": {"CercaViva"},
           "Planter": {"Vaso"}, "Rock": set(nature.ROCKS) | set(nature.DESERT_ROCKS), "TopiaryArch": {"ArcoCercaViva"}}
# as peças em blocos da natureza: nenhuma fica solta no mapa, fora de uma âncora (a floreira redonda da praça, Planter,
# não é do props.planter e fica de fora)
NATURE_BLOCKS = {"Bush", "BedBush", "PlanterBush", "Hedge", "HedgeArch", "Rock", "Flower", "FlowerLeaves", "ArchFlower"}
# quantas âncoras de cada modelo o mapa tem pelo menos
# (os dois arcos de cerca viva soltos no gramado do Bairro Nobre saíram: os arcos floridos de lá são os do labirinto, test_labirinto.py)
# as lojas de 27/12 levaram seis cercas-vivas (das quatro casinhas da Pata Suja) e um vaso (do prédio da Pé de Vento): builder/small_shops.py
AT_LEAST = {"Arbusto": 35, "Flores": 50, "Canteiro": 12, "CercaViva": 54, "Vaso": 2, "Pedra": 15, "PedraDeserto": 15}
DESERT = common.MAP["AvenueStartX"] + 2 * common.MAP["ZoneLength"], common.MAP["AvenueStartX"] + 3 * common.MAP["ZoneLength"]


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    """O Workspace gerado e as âncoras (common.ANCHORS) dele."""
    ws = _workspace(tmp_path_factory.mktemp("natureza"))
    return ws, list(common.ANCHORS)


def _holder(item, parents):
    """O Model de âncora (com Model3D) mais perto de `item` subindo pelos pais, ou None."""
    while item is not None:
        if item.get("class") == "Model" and "Model3D" in _attrs(item):
            return item
        item = parents.get(item)
    return None


def _parents(root):
    out = {}
    for item in _walk(root):
        for child in item.findall("Item"):
            out[child] = item
    return out


def _nature_anchors(mp):
    """{nome do Model em blocos: [Model de âncora]} dos ajudantes da natureza (o arbusto de esconder é da fuga: test_hideouts.py)."""
    out = {}
    for m in _walk(mp):
        if m.get("class") == "Model" and _name(m) in HOLDERS and _attrs(m).get("Model3D", "ArbustoEsconde") != "ArbustoEsconde":
            out.setdefault(_name(m), []).append(m)
    return out


# ---------------------------------------------------------------------------- o mapa

def test_no_loose_nature_blocks(mapa):
    """Nenhum Bush, Hedge, Rock ou Flower (e as outras peças em blocos dos ajudantes da natureza) fica solto no mapa: todos
    estão dentro de uma âncora (as flores da floreira da casinha ficam na âncora da casinha)."""
    ws, _ = mapa
    mp = _kids(ws)["Map"]
    parents = _parents(mp)
    loose = [(_name(p), [round(v, 1) for v in _pos(p)]) for p in _parts(mp)
             if _name(p) in NATURE_BLOCKS and _holder(p, parents) is None]
    assert loose == [], (len(loose), loose[:10])


def test_nature_helpers_are_anchors(mapa):
    """Cada ajudante da natureza vira uma âncora do modelo dele (nature.MODELS), com a Anchor no pé (y0) e no meio da versão
    em blocos; só as Hitboxes colidem (com CanQuery, sem toque). As pedras do Deserto são de arenito (PedraDeserto), as do
    resto do mapa cinzas (Pedra)."""
    ws, _ = mapa
    found = _nature_anchors(_kids(ws)["Map"])
    count = {}
    for holder, models in found.items():
        for m in models:
            name = _attrs(m)["Model3D"]
            assert name in HOLDERS[holder], (holder, name)
            assert name in nature.MODELS, name
            key = next(k for k in sorted(AT_LEAST, key=len, reverse=True) if name.startswith(k))
            count[key] = count.get(key, 0) + 1
            ghost = _kids(m)["Anchor"]
            gx, gy, gz = _pos(ghost)
            if holder == "Rock":
                assert (name in nature.DESERT_ROCKS) == (DESERT[0] < gx < DESERT[1]), (name, gx)
            for p in _parts(m):
                if _name(p) == "Hitbox":
                    assert _flag(p, "CanCollide") and not _flag(p, "CanTouch") and _flag(p, "CanQuery"), (name, _pos(p))
                elif _name(p) != "Anchor":
                    assert not _flag(p, "CanCollide"), (name, _name(p), _pos(p))
                    assert gy <= _pos(p)[1], (name, _name(p), gy)
    for key, n in AT_LEAST.items():
        assert count.get(key, 0) >= n, (key, count)


def _hitbox_boxes(m):
    return sorted((tuple(round(v, 3) for v in _pos(h)), tuple(round(v, 3) for v in _size(h)))
                  for h in _parts(m) if _name(h) == "Hitbox")


def _isolated(build):
    """Roda `build(parent)` sem mexer no sorteio nem nos registros do gerador; devolve o parent."""
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        parent = Inst("Model", "Test")
        build(parent)
        return parent
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


def _inst_anchors(parent):
    return [m for m in _walk_inst(parent) if m.cls == "Model" and "Model3D" in m.attributes]


def _blocks(m, name):
    return [p for p in _walk_inst(m) if p.name == name and p.cls in PART_CLASSES]


def test_hitboxes_only_where_the_blocks_collided():
    """A cerca viva alta (h >= 3) tem a Hitbox de cada trecho, a baixa nenhuma; a pedra de s >= 3 tem a Hitbox da pedra
    grande (o bloco que colidia), a menor nenhuma; o arco de cerca viva tem as 2 Hitboxes dos pilares; arbusto, flores,
    canteiro e floreira não colidem. Nenhuma peça em blocos colide."""
    def check(build, want):
        parent = _isolated(build)
        for p in _walk_inst(parent):
            if p.cls in PART_CLASSES and p.name not in ("Hitbox", "Anchor"):
                assert p.props.get("CanCollide") is False, p.name
        got = sorted(((round(h.props["CFrame"].p[0], 3), round(h.props["CFrame"].p[1], 3), round(h.props["CFrame"].p[2], 3)),
                      (round(h.props["Size"].x, 3), round(h.props["Size"].y, 3), round(h.props["Size"].z, 3)))
                     for h in _walk_inst(parent) if h.name == "Hitbox")
        want = sorted(tuple(tuple(round(v, 3) for v in t) for t in w) for w in want)
        assert got == want, (got, want)

    check(lambda m: decor.hedge(m, 0, 0, 10, 2.4, 2.6), [])
    check(lambda m: decor.hedge(m, 0, 0, 9.6, 2.2, 3.2), [((0, decor.FLOOR + 1.6, 0), (9.6, 3.2, 2.2))])
    check(lambda m: decor.hedge(m, 0, 0, 20, 2.6, 3.5), [((-5, decor.FLOOR + 1.75, 0), (10, 3.5, 2.6)), ((5, decor.FLOOR + 1.75, 0), (10, 3.5, 2.6))])
    check(lambda m: props.topiary_arch(m, 0, 0, 0), [((k * 3.0, decor.FLOOR + 3.0, 0), (1.6, 6.0, 1.6)) for k in (-1, 1)])
    for build in (lambda m: decor.bush(m, 0, 0, decor.FLOOR, 3.0), lambda m: decor.flowers(m, 0, 0),
                  lambda m: decor.flowerbed(m, 0, 0, 8, 3), lambda m: props.planter(m, 0, 0, 0), lambda m: decor.rock(m, 0, 0, 2.5)):
        check(build, [])
    parent = _isolated(lambda m: decor.rock(m, 0, 0, 3.5))
    big = _blocks(parent, "Rock")[0]
    hit = [h for h in _walk_inst(parent) if h.name == "Hitbox"]
    assert len(hit) == 1 and hit[0].props["CFrame"].p == big.props["CFrame"].p and hit[0].props["CFrame"].r == big.props["CFrame"].r
    assert (hit[0].props["Size"].x, hit[0].props["Size"].y, hit[0].props["Size"].z) == (big.props["Size"].x, big.props["Size"].y, big.props["Size"].z)


def _scale(m):
    s = m.attributes.get("Model3DScale", 1)
    return (s.x, s.y, s.z) if hasattr(s, "x") else (s, s, s)


def _yaw(ghost):
    r = ghost.props["CFrame"].r
    return math.degrees(math.atan2(-r[6], r[0]))


def test_anchor_scale_follows_the_blocks():
    """A âncora fica no tamanho da versão em blocos: o arbusto na escala d / BUSH_D (o 1 sem a bola do lado, o 2 e o 3 com
    ela, girados para ela); as flores spread / FLOWERS_SPREAD; o canteiro e a pedra esticados (Vector3) pelos lados do
    bloco (o canteiro com o lado comprido no X do modelo); a cerca viva em trechos de no máximo HEDGE_PIECE, cada um
    esticado no comprimento, na altura e na grossura, cobrindo o comprimento todo."""
    m = _inst_anchors(_isolated(lambda p: decor.bush(p, 0, 0, 0.0, 2.0)))[0]
    assert m.attributes["Model3D"] == "Arbusto1" and _scale(m) == pytest.approx((2.0 / nature.BUSH_D,) * 3)
    parent = _isolated(lambda p: decor.bush(p, 0, 0, 0.0, 4.2))
    m = _inst_anchors(parent)[0]
    assert m.attributes["Model3D"] in ("Arbusto2", "Arbusto3") and _scale(m) == pytest.approx((1.5,) * 3)
    main, side = _blocks(parent, "Bush")
    toward = (side.props["CFrame"].p[0] - main.props["CFrame"].p[0], side.props["CFrame"].p[2] - main.props["CFrame"].p[2])
    ghost = next(p for p in m.children if p.name == "Anchor")
    r = ghost.props["CFrame"].r
    assert math.atan2(toward[1], toward[0]) == pytest.approx(math.atan2(r[6], r[0]), abs=1e-6)  # o +X do modelo vai para a bola menor
    m = _inst_anchors(_isolated(lambda p: decor.flowers(p, 0, 0, 0.0, 2, 0.8)))[0]
    assert m.attributes["Model3D"] == "Flores" and _scale(m) == pytest.approx((0.5,) * 3)
    bw, bd = nature.BED
    m = _inst_anchors(_isolated(lambda p: decor.flowerbed(p, 0, 0, 10, 2.8, ry=30)))[0]
    assert _scale(m) == pytest.approx((10 / bw, 1, 2.8 / bd)) and _yaw(next(c for c in m.children if c.name == "Anchor")) == pytest.approx(30)
    m = _inst_anchors(_isolated(lambda p: decor.flowerbed(p, 0, 0, 3.2, 6.5)))[0]
    assert _scale(m) == pytest.approx((6.5 / bw, 1, 3.2 / bd)) and abs(_yaw(next(c for c in m.children if c.name == "Anchor"))) == pytest.approx(90)
    hw, hh, hd = nature.HEDGE
    for w in (7.0, 14.0, 53.07):
        pieces = _inst_anchors(_isolated(lambda p: decor.hedge(p, 0, 0, w, 2.6, 3.2, ry=20)))
        n = math.ceil(w / nature.HEDGE_PIECE)
        assert len(pieces) == n, (w, len(pieces))
        for m in pieces:
            assert m.attributes["Model3D"] == "CercaViva" and _scale(m) == pytest.approx((w / n / hw, 3.2 / hh, 2.6 / hd))
            assert len(_blocks(m, "Hedge")) == 1
        lengths = sum(_blocks(m, "Hedge")[0].props["Size"].x for m in pieces)
        assert lengths == pytest.approx(w)
    rx, ry_, rz = nature.ROCK
    for s, mat, names in ((2.5, "Rock", nature.ROCKS), (3.5, "Sandstone", nature.DESERT_ROCKS)):
        parent = _isolated(lambda p: decor.rock(p, 0, 0, s, 0.0, mat=mat))
        m = _inst_anchors(parent)[0]
        big = _blocks(m, "Rock")[0].props["Size"]
        assert m.attributes["Model3D"] in names
        assert _scale(m) == pytest.approx((big.x / rx, big.y / ry_, big.z / rz))


def test_nature_recolour_like_the_blocks(mapa):
    """As cores de hoje vão na âncora (Color_<Rótulo>): as folhas (Folha, com o tom escuro e o claro de nature.tones) do
    arbusto, das flores, da cerca viva, da floreira e do arco; as flores (Flor, Flor2, Flor3); a caixa da floreira (Vaso);
    a pedra (Pedra e os tons). Cada rótulo repintado é uma peça só do modelo (models.json). O mapa continua com cores
    variadas."""
    ws, _ = mapa
    stats = rows()
    found = _nature_anchors(_kids(ws)["Map"])
    seen = {}
    for holder, models in found.items():
        for m in models:
            name = _attrs(m)["Model3D"]
            got = {k[6:]: v for k, v in _attrs(m).items() if k.startswith("Color_")}
            assert set(got) == set(nature.MODELS[name]["colors"]), (name, sorted(got))
            painted = [p.split("_")[0] for p in stats[name]["parts"]]
            for label in got:
                assert painted.count(label) == 1, (name, label, stats[name]["parts"])
            first = {}
            for p in _parts(m):
                first.setdefault(_name(p), p)
            leafy = {"Bush": "Bush", "Flowers": "FlowerLeaves", "Hedge": "Hedge", "Planter": "PlanterBush", "TopiaryArch": "HedgeArch"}
            if holder in leafy:
                base = got["Folha"]
                assert _near(_rgb(first[leafy[holder]]), base, 0.1), (name, base, _rgb(first[leafy[holder]]))
                assert {k: got[k] for k in ("Folha", "FolhaEscura", "FolhaClara")} == nature.tones(base, "Folha"), (name, got)
            if holder == "Rock":
                assert _near(_rgb(first["Rock"]), got["Pedra"]), (name, got)
                assert {k: got[k] for k in ("Pedra", "PedraEscura", "PedraClara")} == nature.tones(got["Pedra"], "Pedra")
            if holder == "Flowers":
                assert _near(_rgb(first["Flower"]), got["Flor"]), (name, got)
            if holder == "FlowerBed":
                flowers = {_rgb(p) for p in _parts(m) if _name(p) == "Flower"}
                assert all(any(_near(c, got[k]) for k in ("Flor", "Flor2", "Flor3")) for c in flowers), (got, flowers)
            if holder == "Planter":
                assert _near(_rgb(first["Planter"]), got["Vaso"]), got
            if holder == "TopiaryArch":
                assert _rgb(first["ArchFlower"]) == got["Flor"], got
            for label, rgb in got.items():
                seen.setdefault((holder, label), set()).add(rgb)
    assert len(seen[("Bush", "Folha")]) >= 3 and len(seen[("Flowers", "Flor")]) >= 4, seen
    # os vasos que ficaram são os da Cidade Neon, todos escuros (os das outras zonas saíram com a rua de cada uma, ruas.OUT)
    assert len(seen[("Rock", "Pedra")]) >= 3 and seen[("Planter", "Vaso")], seen


def test_no_pond_by_the_plaza(mapa):
    """Os dois lagos do lado da praça (em x = 22, z = +-80) saíram: nenhum lago (Config.Terrain.Ponds, que o
    test_terrain_matches_config confere igual) a menos de 150 studs do meio da praça, nem as vitórias-régias, os juncos e as
    pedras da beira deles (a 2,2 da borda). O gramado onde eles ficavam continua livre (world.PLAZA_LAWNS)."""
    ws, anchors = mapa
    for px, pz, sx, sz in common.TERRAIN["Ponds"]:
        assert math.hypot(abs(px) - sx / 2, abs(pz) - sz / 2) > 150, (px, pz)
    assert world.PLAZA_LAWNS == [(22, -80, 20, 16), (22, 80, 20, 16)]
    names = {_name(p) for p in _parts(_kids(ws)["Map"])}
    assert not names & {"LilyPad", "Reed", "PondRim", "Pond"}, names & {"LilyPad", "Reed"}
    for x, z, sx, sz in world.PLAZA_LAWNS:
        near = [(n, p) for n, p, _, _ in anchors if abs(p[0] - x) <= sx / 2 + 2.5 and abs(p[2] - z) <= sz / 2 + 2.5]
        assert near == [], near


# ---------------------------------------------------------------------------- o sorteio fica igual

# As versões em blocos de antes (Task 20 a 25), copiadas como eram: o ajudante novo tem de sortear o mesmo, na mesma ordem.
def _old_bush(parent, x, z, y0=decor.FLOOR, d=2.8, color=None):
    B, LEAF, RNG = decor.B, decor.LEAF, common.RNG
    color = color or RNG.choice(LEAF)
    B(parent, "Bush", x, y0 + d * 0.32, z, d, color, "LeafyGrass")
    if d >= 2.4:
        a = RNG.uniform(0, 2 * math.pi)
        B(parent, "Bush", x + d * 0.4 * math.cos(a), y0 + d * 0.22, z + d * 0.4 * math.sin(a), d * 0.7, tuple(int(c * 0.85) for c in color), "LeafyGrass")


def _old_flowers(parent, x, z, y0=decor.FLOOR, n=3, spread=1.6, colors=None):
    B, D, LEAF, RNG = decor.B, decor.D, decor.LEAF, common.RNG
    colors = colors or decor.FLOWERS
    c = RNG.choice(colors)
    leaf = RNG.choice(LEAF)
    D(parent, "FlowerLeaves", x, y0 + 0.3, z, spread * 1.3, 0.6, spread * 1.1, leaf, "LeafyGrass", ry=RNG.uniform(0, 90))
    for k in range(n):
        a = k * 2 * math.pi / n + RNG.uniform(-0.4, 0.4)
        r = spread * RNG.uniform(0.2, 0.42)
        d = RNG.uniform(0.6, 0.8)
        B(parent, "Flower", x + r * math.cos(a), y0 + 0.62 + RNG.uniform(0.0, 0.3), z + r * math.sin(a), d, c if k % 2 == 0 else RNG.choice(colors))
    return c, leaf


def _old_flowerbed(parent, cx, cz, w, d, ry=0.0, y0=decor.FLOOR, border=(200, 195, 185), soil=(105, 75, 52), colors=None):
    B, D, LEAF, RNG = decor.B, decor.D, decor.LEAF, common.RNG
    L = decor.frame(cx, cz, ry)
    D(parent, "BedBorder", cx, y0 + 0.3, cz, w, 0.6, d, border, "Concrete", ry)
    D(parent, "BedSoil", cx, y0 + 0.62, cz, w - 0.7, 0.2, d - 0.7, soil, "Ground", ry)
    top = y0 + 0.72
    step = 1.3
    cols = max(1, int((w - 1.0) // step))
    rows_ = max(1, int((d - 0.6) // step))
    colors = colors or decor.FLOWERS
    pal = RNG.sample(colors, min(len(colors), 3))
    for k in (-1, 1):
        if w >= 6:
            x, z = L(k * (w / 2 - 1.0), 0)
            B(parent, "BedBush", x, top + 0.45, z, 1.5, RNG.choice(LEAF), "LeafyGrass")
    for i in range(cols):
        for j in range(rows_):
            u = -((cols - 1) * step) / 2 + i * step
            v = -((rows_ - 1) * step) / 2 + j * step
            if w >= 6 and abs(u) > w / 2 - 1.7:
                continue
            fx, fz = L(u, v)
            B(parent, "Flower", fx, top + RNG.uniform(0.2, 0.45), fz, RNG.uniform(0.7, 0.9), pal[(i // 2 + j) % len(pal)])


def _old_hedge(parent, x, z, w, d=2.4, h=2.6, ry=0.0, y0=decor.FLOOR, color=(40, 110, 55)):
    decor.D(parent, "Hedge", x, y0 + h / 2, z, w, h, d, color, "LeafyGrass", ry, solid=h >= 3)


def _old_rock(parent, x, z, s, y0=decor.FLOOR, color=(125, 120, 112), mat="Rock"):
    D, RNG = decor.D, common.RNG
    ry = RNG.uniform(0, 90)
    D(parent, "Rock", x, y0 + s * 0.38, z, s * RNG.uniform(1.0, 1.5), s * 0.8, s * RNG.uniform(0.9, 1.3), color, mat, ry, solid=s >= 3)
    if s >= 2:
        D(parent, "Rock", x + s * 0.35, y0 + s * 0.62, z - s * 0.2, s * 0.6, s * 0.55, s * 0.6, tuple(int(c * 1.08) for c in color), mat, ry + 30)


def _old_planter(parent, x, z, ry, y0=decor.SIDEWALK, box=(190, 184, 176), leaf=None, flowers_=None):
    B, D, RNG = decor.B, decor.D, common.RNG
    L = decor.frame(x, z, ry)
    D(parent, "Planter", x, y0 + 0.55, z, 3.2, 1.1, 1.3, box, "Concrete", ry, shadow=False)
    B(parent, "PlanterBush", x, y0 + 1.35, z, 1.5, leaf or RNG.choice([(70, 150, 60), (55, 125, 55)]), "LeafyGrass")
    cols = flowers_ or [(255, 111, 181), (255, 200, 61), (255, 90, 80), (170, 120, 255)]
    for k in (-1, 1):
        fx, fz = L(k * 1.05, 0)
        B(parent, "Flower", fx, y0 + 1.25, fz, 0.75, RNG.choice(cols))


def _old_topiary_arch(parent, x, z, ry, y0=decor.FLOOR, leaf=(40, 105, 55), flower=(255, 111, 181)):
    B, DL = decor.B, decor.DL
    L = decor.frame(x, z, ry)
    for k in (-1, 1):
        DL(parent, "HedgeArch", L, k * 3.0, 0, y0 + 3.0, 1.6, 6.0, 1.6, leaf, "LeafyGrass", ry, solid=True, shadow=True)
        fx, fz = L(k * 3.0, -0.75)
        B(parent, "ArchFlower", fx, y0 + 4.2, fz, 0.8, flower, exact=True)
    DL(parent, "HedgeArch", L, 0, 0, y0 + 6.7, 7.6, 1.4, 1.8, leaf, "LeafyGrass", ry, shadow=True)
    for k in (-1, 0, 1):
        fx, fz = L(k * 2.4, -0.85)
        B(parent, "ArchFlower", fx, y0 + 6.6, fz, 0.8, flower if k else (255, 255, 255), exact=True)


def _old_ponds(ko):
    """O laço dos dois lagos do world.build_bases_decor de antes (as pedras da beira, as vitórias-régias e os juncos)."""
    RNG, C, D = common.RNG, decor.C, decor.D
    deco = Inst("Model", "Old")
    rock_y, reed_y = common.TERRAIN["Top"] - 0.45, common.TERRAIN["Top"] - 0.85
    for x, z, sx, sz in world.PLAZA_LAWNS:
        for k in range(10):
            t = (k + RNG.uniform(0.2, 0.8)) / 10
            per = 2 * (sx + sz)
            d = t * per
            if d < sx:
                px, pz = x - sx / 2 + d, z - sz / 2 - 2.2
            elif d < sx + sz:
                px, pz = x + sx / 2 + 2.2, z - sz / 2 + (d - sx)
            elif d < 2 * sx + sz:
                px, pz = x + sx / 2 - (d - sx - sz), z + sz / 2 + 2.2
            else:
                px, pz = x - sx / 2 - 2.2, z + sz / 2 - (d - 2 * sx - sz)
            if px > x + sx / 2:
                continue
            _old_rock(deco, px, pz, RNG.uniform(1.2, 1.9), rock_y, (150, 145, 135))
        for k in range(5):
            C(deco, "LilyPad", x + RNG.uniform(-sx / 2 + 2.5, sx / 2 - 2.5), common.TERRAIN["WaterTop"] + 0.03,
              z + RNG.uniform(-sz / 2 + 2.5, sz / 2 - 2.5), 0.06, RNG.uniform(1.4, 2.2), (70, 160, 70))
        for k in range(5):
            D(deco, "Reed", x + sx / 2 + 1.0, reed_y + 1.1, z + (k - 2) * sz / 5.5, 0.3, 2.2, 0.3, (90, 140, 60), "LeafyGrass")
        ko.circle(x, z, math.hypot(sx, sz) / 2 + 2.5)


def _same_draws(new, old, seed):
    """O estado do sorteio depois de `new` e de `old`, os dois começando da semente `seed` (registros do gerador intactos)."""
    states = []
    for build in (new, old):
        common.RNG.seed(seed)
        _isolated(build)
        states.append(common.RNG.random())
    return states


@pytest.mark.parametrize("seed", [1, 7, 20261215])
def test_helpers_draw_the_same_random_numbers(seed):
    """Cada ajudante da natureza sorteia o mesmo que a versão em blocos de antes, na mesma ordem (o mapa é semeado: sortear
    a mais ou a menos muda tudo o que vem depois), com e sem os parâmetros que mudam o sorteio; e o world.gone_ponds sorteia o
    que os dois lagos sorteavam (e reserva o mesmo gramado), e o decor.skipped (o enfeite que sai) sorteia o mesmo sem pôr nada."""
    cases = [
        (lambda p: decor.bush(p, 3, 4, decor.FLOOR, 2.2), lambda p: _old_bush(p, 3, 4, decor.FLOOR, 2.2)),
        (lambda p: decor.bush(p, 3, 4, decor.FLOOR, 3.1), lambda p: _old_bush(p, 3, 4, decor.FLOOR, 3.1)),
        (lambda p: decor.bush(p, 3, 4, 1.3, 4.2, (1, 2, 3)), lambda p: _old_bush(p, 3, 4, 1.3, 4.2, (1, 2, 3))),
        (lambda p: decor.flowers(p, 3, 4, decor.FLOOR, 3), lambda p: _old_flowers(p, 3, 4, decor.FLOOR, 3)),
        (lambda p: decor.flowers(p, 3, 4, 0.0, 2, 0.8, [(1, 1, 1), (2, 2, 2)]), lambda p: _old_flowers(p, 3, 4, 0.0, 2, 0.8, [(1, 1, 1), (2, 2, 2)])),
        (lambda p: decor.flowerbed(p, 3, 4, 10, 2.8, ry=30), lambda p: _old_flowerbed(p, 3, 4, 10, 2.8, ry=30)),
        (lambda p: decor.flowerbed(p, 3, 4, 3.2, 6.5, colors=decor.FLOWERS[:3]),
         lambda p: _old_flowerbed(p, 3, 4, 3.2, 6.5, colors=decor.FLOWERS[:3])),
        (lambda p: decor.hedge(p, 3, 4, 53.07, 2.6, 3.5, ry=-37.5), lambda p: _old_hedge(p, 3, 4, 53.07, 2.6, 3.5, ry=-37.5)),
        (lambda p: decor.hedge(p, 3, 4, 9.6, 2.2, 3.2), lambda p: _old_hedge(p, 3, 4, 9.6, 2.2, 3.2)),
        (lambda p: decor.rock(p, 3, 4, 1.5), lambda p: _old_rock(p, 3, 4, 1.5)),
        (lambda p: decor.rock(p, 3, 4, 3.9, mat="Sandstone"), lambda p: _old_rock(p, 3, 4, 3.9, mat="Sandstone")),
        (lambda p: props.planter(p, 3, 4, 0), lambda p: _old_planter(p, 3, 4, 0)),
        (lambda p: props.planter(p, 3, 4, 0, leaf=(1, 2, 3), flowers_=[(1, 1, 1), (2, 2, 2)]),
         lambda p: _old_planter(p, 3, 4, 0, leaf=(1, 2, 3), flowers_=[(1, 1, 1), (2, 2, 2)])),
        (lambda p: props.topiary_arch(p, 3, 4, 0), lambda p: _old_topiary_arch(p, 3, 4, 0)),
    ]
    for k, (new, old) in enumerate(cases):
        a, b = _same_draws(new, old, seed)
        assert a == b, k
    kos = []

    def ponds(fn):
        def build(_):
            ko = world.Keepout()
            fn(ko)
            kos.append(ko)
        return build

    a, b = _same_draws(ponds(world.gone_ponds), ponds(_old_ponds), seed)
    assert a == b
    assert kos[0].circles == kos[1].circles and kos[0].circles
    # o enfeite que sai para caber no orçamento (decor.skipped) sorteia o mesmo e não deixa nada
    a, b = _same_draws(lambda p: decor.skipped(decor.flowers)(p, 3, 4, decor.FLOOR, 3), lambda p: _old_flowers(p, 3, 4, decor.FLOOR, 3), seed)
    assert a == b
    boxes, anchors = len(common.BOXES), len(common.ANCHORS)
    parent = Inst("Model", "Test")
    decor.skipped(decor.bush)(parent, 3, 4, decor.FLOOR, 3.0)
    assert parent.children == [] and len(common.BOXES) == boxes and len(common.ANCHORS) == anchors


# ---------------------------------------------------------------------------- Model3DScale em Vector3

def test_anchor_writes_vector3_scale():
    """A âncora aceita a escala por eixo (x, y, z), no frame do modelo: vira o atributo Model3DScale em Vector3 (o Swaps
    estica cada eixo) e vai assim no common.ANCHORS; (1, 1, 1) é sem escala."""
    m = Inst("Model", "Hedge")
    swap.anchor(m, "CercaViva", 1, 0, 2, ry=30, scale=(2.0, 1.25, 0.5))
    s = m.attributes["Model3DScale"]
    assert (s.x, s.y, s.z) == (2.0, 1.25, 0.5)
    assert common.ANCHORS[-1] == ("CercaViva", (1, 0, 2), 30, (2.0, 1.25, 0.5))
    m = Inst("Model", "Hedge")
    swap.anchor(m, "CercaViva", 1, 0, 2, scale=(1, 1, 1))
    assert "Model3DScale" not in m.attributes
    common.ANCHORS.clear()


def test_preview_exports_vector3_scale(tmp_path):
    """A prévia (export.py) passa a escala por eixo como lista [x, y, z] (o main.js estica cada eixo)."""
    from test_preview_swaps import load_export, place_with_anchor

    place = place_with_anchor(tmp_path, scale=(2.0, 1.0, 0.5))
    out = str(tmp_path / "m.json")
    load_export().export(place, out, bases=False)
    s = json.load(open(out))["swaps"][0]
    assert s["scale"] == [2.0, 1.0, 0.5]
    main = open(os.path.join(HERE, "..", "tools", "preview", "main.js"), encoding="utf-8").read()
    assert "Array.isArray(s.scale)" in main


def test_swaps_stretches_by_vector3_scale():
    """O Swaps (servidor) aceita o Model3DScale em Vector3 (cada eixo do frame do modelo) e o swaps_check confere isso num
    servidor de verdade (a âncora G)."""
    src = open(os.path.join(HERE, "..", "src", "ServerScriptService", "Game", "Swaps.luau"), encoding="utf-8").read()
    assert 'typeof(scale) == "Vector3"' in src
    check = open(os.path.join(HERE, "..", "tools", "smoke", "swaps_check.py"), encoding="utf-8").read()
    assert 'newAnchor("G"' in check and "Vector3.new(4, 1, 0.5)" in check


# ---------------------------------------------------------------------------- os modelos do Blender

SLACK = 0.15  # tamanho e cada lado da caixa do modelo a até 15% do tamanho em blocos naquele eixo (no mínimo 0,3 stud)
FLOWERS_SIZE = ((1.4, 2.4), (0.9, 1.5), (1.4, 2.4))  # (mínimo, máximo) do tamanho do modelo Flores em x, y e z


def test_nature_block_boxes_are_todays_builders():
    """As caixas de nature.MODELS são as da versão em blocos de hoje (o modelo fica no lugar e no tamanho dela): a floreira,
    o arco, o canteiro de BED, a cerca viva de HEDGE, o arbusto de BUSH_D (o 1 sem a bola do lado; o 2 e o 3 com ela para
    +X) e a pedra de s = 1 (o bloco grande, nos lados do meio do sorteio)."""
    def box(build, origin=(0.0, 0.0, 0.0)):
        parent = _isolated(build)
        lo, hi = _visible_box([p for p in _walk_inst(parent) if p.cls in PART_CLASSES and p.name != "Hitbox"], origin)
        return [round(v, 2) for v in (*lo, *hi)]

    def want(name):
        lo, hi = nature.MODELS[name]["box"]
        return [round(v, 2) for v in (*lo, *hi)]

    assert box(lambda m: props.planter(m, 0, 0, 0, y0=0.0)) == want("Vaso")
    assert box(lambda m: props.topiary_arch(m, 0, 0, 0, y0=0.0)) == want("ArcoCercaViva")
    bw, bd = nature.BED
    assert box(lambda m: decor.flowerbed(m, 0, 0, bw, bd, y0=0.0)) == want("Canteiro")
    hw, hh, hd = nature.HEDGE
    assert box(lambda m: decor.hedge(m, 0, 0, hw, hd, hh, y0=0.0)) == want("CercaViva")
    d = nature.BUSH_D  # a bola de d com o centro a 0,32 d do chão; nos de d >= 2,4, a bola menor (0,7 d) a 0,4 d para +X
    assert want("Arbusto1") == pytest.approx([-d / 2, 0, -d / 2, d / 2, 0.82 * d, d / 2], abs=0.01)
    for name in ("Arbusto2", "Arbusto3"):
        assert want(name) == pytest.approx([-d / 2, 0, -d / 2, 0.75 * d, 0.82 * d, d / 2], abs=0.01)
    rx, rh, rz = nature.ROCK
    assert (rx, rh, rz) == (1.25, 0.8, 1.1)
    for name in nature.ROCKS + nature.DESERT_ROCKS:
        assert nature.MODELS[name]["box"] == ((-rx / 2, -0.02, -rz / 2), (rx / 2, 0.78, rz / 2)), name


def test_nature_models_stats():
    """models.json: os modelos da natureza (nature.MODELS) do Natureza.py, com a Pivot no chão, até o limite de triângulos de
    cada um, peças <Rótulo>_<RRGGBB>[_<Material>], os rótulos que a âncora repinta (uma peça cada) e a caixa da versão em
    blocos (as Flores pelo tamanho, FLOWERS_SIZE: o tufo é sorteado)."""
    stats = rows()
    assert set(nature.MODELS) == {"Arbusto1", "Arbusto2", "Arbusto3", "Flores", "Canteiro", "CercaViva", "Vaso", "Pedra1",
                                  "Pedra2", "Pedra3", "PedraDeserto1", "PedraDeserto2", "ArcoCercaViva"}
    for name, spec in nature.MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Natureza)"
        assert row.get("script") == "Natureza.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == spec["tris"] <= 1500, f"{name}: limite {row['limit']} (esperado {spec['tris']})"
        assert row["triangles"] <= spec["tris"], f"{name}: {row['triangles']} triângulos (limite {spec['tris']})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        assert -0.15 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        labels = [p.split("_")[0] for p in painted]
        for label in spec["colors"]:  # cada rótulo repintado é uma cor só (uma MeshPart)
            assert labels.count(label) == 1, (name, label, painted)
        if name == "Flores":
            for axis in range(3):
                lo, hi = FLOWERS_SIZE[axis]
                assert lo <= row["size"][axis] <= hi, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]}"
            continue
        blo, bhi = spec["box"]
        for axis in range(3):
            size = bhi[axis] - blo[axis]
            slack = max(SLACK * size, 0.3)
            lo = max(blo[axis], 0.0) if axis == 1 else blo[axis]  # o bloco enterra um pouco; o modelo começa no chão
            assert abs(row["size"][axis] - (bhi[axis] - lo)) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (blocos {size:.2f})"
            for got, w, side in ((row["min"][axis], lo, "min"), (row["max"][axis], bhi[axis], "max")):
                assert abs(got - w) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {w}, folga {slack:.2f})"


def _natureza():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Natureza
    return {m.name: m for m in Natureza.build()}


def test_nature_shells_closed_and_facing_out():
    """Toda forma dos modelos da natureza é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox
    não desenha o verso (uma folha ou uma pétala virada some). E o Natureza está no build_all."""
    built = _natureza()
    import build_all

    assert "Natureza" in build_all.SCRIPTS
    assert set(built) == set(nature.MODELS) | set(nature.LAWN)  # (os 4 do gramado, parte E Task 2, têm os testes deles no test_lawn_scatter)
    bad = []
    for m in built.values():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                edges = {e for f in island for e in f.edges}
                if any(len(e.link_faces) != 2 for e in edges):
                    bad.append((m.name, g["label"], "aberta", len(island)))
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((m.name, g["label"], "virada", round(vol, 4)))
    assert bad == [], bad[:10]


def test_nature_models_fit_their_hitboxes():
    """O que colide de cada modelo fica dentro da Hitbox: o arco até a altura dos pilares (a viga passa por cima) dentro das
    Hitboxes dos pilares (0,5 de folga), e cada Hitbox chega no modelo; a cerca viva e a pedra (que colidem pela caixa do
    bloco: a cerca alta e a pedra grande) inteiras dentro da caixa de nature.MODELS (0,12 de folga, que a escala aumenta
    no máximo 4 vezes)."""
    built = _natureza()
    arch = built["ArcoCercaViva"]
    boxes = nature.solid_boxes("ArcoCercaViva")
    cos = [c for g in arch.groups.values() if g["label"] != "Pivot" for c in _edge_points(g["bm"])]
    out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos if c.y <= 5.5 and not any(_in_hitbox(c, b, 0.5, 0.6) for b in boxes)]
    assert out == [], (len(out), out[:6])
    for b in boxes:
        cx, cy, cz, sx, sy, sz, _ = b
        near = [c for c in cos if _in_hitbox(c, b, 0.6, 0.0)]
        assert min(c.x for c in near) <= cx - sx / 2 + 0.6 and max(c.x for c in near) >= cx + sx / 2 - 0.6, b
    for name in ("CercaViva",) + nature.ROCKS + nature.DESERT_ROCKS:
        (x0, y0, z0), (x1, y1, z1) = nature.MODELS[name]["box"]
        cos = [v.co for g in built[name].groups.values() if g["label"] != "Pivot" for v in g["bm"].verts]
        out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos
               if not (x0 - 0.12 <= c.x <= x1 + 0.12 and y0 - 0.12 <= c.y <= y1 + 0.12 and z0 - 0.12 <= c.z <= z1 + 0.12)]
        assert out == [], (name, len(out), out[:6])
