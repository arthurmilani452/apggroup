"""Tirolesa e escadas (fase 3, Task 28; spec A.9 item 4).

A tirolesa do morro do Bairro (o único morro dentro dos muros, Config.Terrain.Mound) até a areia seca da Praia e as escadas
de mão em 4 telhados (2 casinhas do Bairro e 2 prédios da Cidade Neon): as medidas de builder/zipline.py, o que o gerador
põe (world.build_zipline e world.build_ladders), os modelos do Blender (art/blender/Tirolesa.py), a regra dos 40 studs de
base e loja, o caminho de quem desce livre de tudo, os telhados com chão de verdade e a ligação com o servidor
(Game/Zipline: Main, Config, Strings, Carry). O tempo e a posição ao longo do cabo estão no zipline_spec.luau (Lune) e a
descida de verdade (Ride num personagem falso, recusas) no tools/smoke/game_check.py.
"""
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SRC = os.path.join(AVENIDA, "src")
CONFIG = os.path.join(SRC, "ReplicatedStorage", "Shared", "Config.luau")
GAME = os.path.join(SRC, "ServerScriptService", "Game")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import build  # noqa: E402
import buildings  # noqa: E402
import common  # noqa: E402
import shops  # noqa: E402
import trampolines  # noqa: E402
import world  # noqa: E402
import zipline as zp  # noqa: E402
from test_builder import (PART_CLASSES, PENDING_MODELS, _attrs, _box, _corners, _flag, _kids, _name, _parts, _pos, _prop, _size,  # noqa: E402
                          _walk, terrain_columns)

EPS = 1e-3
FLOOR = common.TERRAIN["Top"] - 0.1


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


_WS = {}


def _ws(tmp_path):
    """O Workspace do lugar gerado agora (um build só para o arquivo) e as âncoras (common.ANCHORS) dele."""
    if "ws" not in _WS:
        root = ET.parse(build.build(str(tmp_path / "tirolesa.rbxlx"))).getroot()
        _WS["ws"] = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
        _WS["anchors"] = list(common.ANCHORS)
    return _WS["ws"]


def _zipline(tmp_path):
    found = [m for m in _walk(_kids(_ws(tmp_path))["Map"]) if m.get("class") == "Model" and _attrs(m).get("Zipline") is True]
    assert len(found) == 1, len(found)
    return found[0]


def _ladders(tmp_path):
    return [m for m in _walk(_kids(_ws(tmp_path))["Map"]) if m.get("class") == "Model" and _name(m) == "Ladder"]


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _gap(x, z):
    """A menor distância (vista de cima) do ponto a uma base (o retângulo do terreno) ou loja (shops.footprint)."""
    return trampolines.wall_gap(x, z, trampolines.plot_rects(common.MAP), [shops.footprint(s) for s in common.SHOPS])


def _yaw(item):
    cf = _prop(item, "CFrame")
    return math.degrees(math.atan2(float(cf.find("R02").text), float(cf.find("R00").text)))


def _same_yaw(a, b):
    return abs((a - b + 180) % 360 - 180) < 1e-3


def _frame(x, z, ry):
    r = math.radians(ry)
    return lambda u, w: (x + u * math.cos(r) + w * math.sin(r), z - u * math.sin(r) + w * math.cos(r))


# ---------------------------------------------------------------------------- o morro

def test_mound_matches_config():
    """O Config.Terrain.Mound (o TerrainPlan pinta os degraus) é o zipline.MOUND: centro, material e degraus (raio, superfície)."""
    block = re.search(r"Config\.Terrain = \{(.*?)\n\}", _read(CONFIG), re.S).group(1)
    m = re.search(r"Mound = \{ X = (-?[\d.]+), Z = (-?[\d.]+), Material = \"(\w+)\", Tiers = \{ (.*) \} \}", block)
    assert m, "Config.Terrain.Mound"
    tiers = tuple((float(a), float(b)) for a, b in re.findall(r"\{ (-?[\d.]+), (-?[\d.]+) \}", m.group(4)))
    assert (float(m.group(1)), float(m.group(2)), m.group(3), tiers) == \
        (zp.MOUND["x"], zp.MOUND["z"], zp.MOUND["material"], zp.MOUND["tiers"])
    assert zp.PLATEAU == tiers[-1][1]


def test_mound_is_free_and_away_from_bases_and_shops(tmp_path):
    """No pé do morro não fica nada que colide nem modelo (o terreno subiria em cima), fora a tirolesa; o morro inteiro fica
    a 40 studs ou mais de toda base e loja, dentro dos muros e dentro da zona 1."""
    ws = _ws(tmp_path)
    mx, mz, r = zp.MOUND["x"], zp.MOUND["z"], zp.MOUND["tiers"][0][0]
    mine = {id(p) for p in _walk(_zipline(tmp_path))}
    for p in _parts(_kids(ws)["Map"]):
        if id(p) in mine or _name(p).startswith("Checker"):
            continue
        tr = _prop(p, "Transparency")
        if not _flag(p, "CanCollide") and tr is not None and float(tr.text) >= 1:
            continue  # fantasma (as zonas, os limites)
        x, _, z = _pos(p)
        if _name(p) not in ("Zone1", "Zone2"):
            assert math.hypot(x - mx, z - mz) > r + 2, (_name(p), x, z)
    for name, (x, _, z), _, _ in _WS["anchors"]:
        if name not in ("TorreTirolesa", "TorreTirolesaBaixa"):
            assert math.hypot(x - mx, z - mz) > r + 2, (name, x, z)
    for k in range(72):
        a = 2 * math.pi * k / 72
        assert _gap(mx + r * math.cos(a), mz + r * math.sin(a)) >= zp.MIN_CLEAR
    x0 = common.MAP["AvenueStartX"]
    assert x0 + 4 <= mx - r and mx + r <= x0 + common.MAP["ZoneLength"] - 4
    assert abs(mz) + r <= world.EDGE - 4


def test_mound_on_terrain(tmp_path):
    """No terreno (o TerrainPlan, pelo Lune): o topo do morro plano na altura do PLATEAU embaixo da torre alta, e a âncora
    dela 0,1 abaixo (enterrada como o FLOOR, nada flutua); a areia seca embaixo de onde se cai."""
    cols, cell = terrain_columns(tmp_path)
    c = zp.cable()
    x, y0, z, ry = c["top"]
    L = _frame(x, z, ry)
    h = zp.TOWER["half"] + zp.TRUSS + 1
    for u in (-h, 0, h):
        for w in (-h, 0, h):
            px, pz = L(u, w)
            col = cols[(math.floor(px / cell), math.floor(pz / cell))]
            assert col[0] == pytest.approx(zp.PLATEAU) and col[1] == zp.MOUND["material"] and col[2] is False, (u, w, col)
    assert y0 == pytest.approx(zp.PLATEAU - 0.1)
    lx, ly, lz = c["landing"]
    for dx in (-3, 0, 3):
        for dz in (-3, 0, 3):
            col = cols[(math.floor((lx + dx) / cell), math.floor((lz + dz) / cell))]
            assert col[0] == pytest.approx(common.TERRAIN["Top"]) and col[1] == "Sand" and col[2] is False, (dx, dz, col)
    assert ly == pytest.approx(common.TERRAIN["Top"])


# ---------------------------------------------------------------------------- a tirolesa

def test_zipline_model(tmp_path):
    """O Model Tirolesa: a âncora TorreTirolesa no topo do morro de frente para o cabo (Hitboxes = zipline.tower_solids), a
    TrussPart atrás do topo do morro até o deck, a âncora TorreTirolesaBaixa na areia (os postes), o cabo da garra do pórtico
    até a trave, as peças fantasmas Start, Stop, Landing e Launch nos pontos do zipline.cable() e o prompt "Descer"."""
    z = _zipline(tmp_path)
    kids = _kids(z)
    c = zp.cable()
    for key in ("start", "stop", "landing", "launch"):
        g = kids[key.capitalize()]
        assert _pos(g) == pytest.approx(c[key], abs=EPS), key
        assert not _flag(g, "CanCollide") and not _flag(g, "CanTouch") and not _flag(g, "CanQuery")
        assert float(_prop(g, "Transparency").text) == 1
    prompt = next(i for i in kids["Launch"].findall("Item") if i.get("class") == "ProximityPrompt")
    assert _name(prompt) == "ZiplinePrompt"
    assert _attrs(prompt) == {"ActionKey": "PROMPT_ZIPLINE", "ObjectKey": "PROMPT_TIROLESA"}
    assert float(_prop(prompt, "HoldDuration").text) == 0 and float(_prop(prompt, "MaxActivationDistance").text) == 8
    assert _prop(prompt, "RequiresLineOfSight").text == "false"
    for holder, model, solids, (x, y0, zz, ry) in ((kids["TorreAlta"], "TorreTirolesa", zp.tower_solids(), c["top"]),
                                                   (kids["TorreBaixa"], "TorreTirolesaBaixa", zp.low_solids(), c["low"])):
        attrs = _attrs(holder)
        assert attrs["Model3D"] == model and "Model3DScale" not in attrs
        ghost = _kids(holder)["Anchor"]
        assert _pos(ghost) == pytest.approx((x, y0, zz), abs=EPS) and _same_yaw(_yaw(ghost), ry)
        hits = [p for p in _parts(holder) if _name(p) == "Hitbox"]
        assert len(hits) == len(solids), model
        L = _frame(x, zz, ry)
        for cx, cy, cz, sx, sy, sz, rnd in solids:
            wx, wz = L(cx, cz)
            want = (sy, sx, sx) if rnd else (sx, sy, sz)
            assert any(_pos(h) == pytest.approx((wx, y0 + cy, wz), abs=EPS) and _size(h) == pytest.approx(want, abs=EPS)
                       for h in hits), (model, cx, cy, cz)
        for p in _parts(holder):
            if _name(p) == "Hitbox":
                assert _flag(p, "CanCollide") and not _flag(p, "CanTouch") and _flag(p, "CanQuery")
                assert float(_prop(p, "Transparency").text) == 1
            else:
                assert not _flag(p, "CanCollide"), (model, _name(p))
    # de frente para o cabo: o -Z da torre alta olha a areia, o da baixa olha o morro
    x, _, zz, ry = c["top"]
    look = (-math.sin(math.radians(ry)), -math.cos(math.radians(ry)))
    assert look == pytest.approx((c["dir"][0], c["dir"][2]), abs=1e-6)
    # a TrussPart: invisível, colide, na consulta, sem toque; 2 x deck x 2, do pé da torre até o topo do deck, atrás
    truss = kids["Truss"]
    assert truss.get("class") == "TrussPart"
    assert _flag(truss, "CanCollide") and _flag(truss, "CanQuery") and not _flag(truss, "CanTouch")
    assert float(_prop(truss, "Transparency").text) == 1
    T = zp.TOWER
    assert _size(truss) == pytest.approx((2, T["deck"], 2))
    tp = _pos(truss)
    assert tp[1] - T["deck"] / 2 == pytest.approx(zp.TOWER_FOOT) and tp[1] + T["deck"] / 2 == pytest.approx(zp.TOWER_FOOT + T["deck"])
    L = _frame(x, zz, ry)
    assert (tp[0], tp[2]) == pytest.approx(L(0, T["half"] + zp.GAP + 1), abs=EPS)
    # o cabo: não colide nem entra em consulta, da roldana do começo até o fim, passando pelo Stop
    cable = kids["Cabo"]
    assert not _flag(cable, "CanCollide") and not _flag(cable, "CanQuery") and not _flag(cable, "CanTouch")
    (p, axes, half) = _box(cable)
    ends = sorted(tuple(p[i] + k * half[0] * axes[0][i] for i in range(3)) for k in (-1, 1))
    for got, want in zip(ends, sorted([c["start"], c["end"]])):
        assert got == pytest.approx(want, abs=EPS)
    d = [c["end"][i] - c["start"][i] for i in range(3)]
    k = (c["stop"][0] - c["start"][0]) / d[0]
    assert c["stop"] == pytest.approx(tuple(c["start"][i] + k * d[i] for i in range(3)), abs=EPS)
    assert math.hypot(c["end"][0] - c["stop"][0], c["end"][2] - c["stop"][2]) == pytest.approx(zp.END_OUT)
    # quem sobe no deck fica embaixo da roldana (erguido LIFT ao segurar), e a roldana para com o pé DROP acima da areia
    assert c["start"][1] - zp.HANG - zp.STAND == pytest.approx(zp.TOWER_FOOT + T["deck"] + zp.LIFT)
    assert c["stop"][1] - zp.HANG - zp.STAND == pytest.approx(common.TERRAIN["Top"] + zp.DROP)
    assert (c["stop"][0], c["stop"][2]) == pytest.approx((c["landing"][0], c["landing"][2]))
    # o prompt no deck, na altura do peito de quem está embaixo da roldana
    assert math.hypot(c["launch"][0] - c["start"][0], c["launch"][2] - c["start"][2]) < EPS
    assert 1.5 <= c["launch"][1] - (zp.TOWER_FOOT + T["deck"]) <= 3.5
    # só a tirolesa: nada mais colide no Model Tirolesa
    solid = [_name(q) for q in _parts(z) if _flag(q, "CanCollide")]
    assert sorted(set(solid)) == ["Hitbox", "Truss"], solid


def test_zipline_far_from_bases_and_shops(tmp_path):
    """Regra dos 40 studs: as duas torres, o cabo inteiro (visto de cima, de stud em stud) e onde se cai ficam a pelo menos
    zipline.MIN_CLEAR de toda base e loja (shops.footprint: as lojas grandes de 88 x 72). Quem desce não sai no meio do caminho,
    então ninguém cai dentro de uma base ou loja; nem nocauteado (o Combat desce até o chão embaixo do cabo)."""
    _ws(tmp_path)
    c = zp.cable()
    s, e = c["start"], c["end"]
    n = int(math.hypot(e[0] - s[0], e[2] - s[2])) + 1
    for i in range(n + 1):
        x, z = s[0] + (e[0] - s[0]) * i / n, s[2] + (e[2] - s[2]) * i / n
        assert _gap(x, z) >= zp.MIN_CLEAR, (round(x, 1), round(z, 1), round(_gap(x, z), 1))
    for x, _, z, ry in (c["top"], c["low"]):
        L = _frame(x, z, ry)
        h = zp.TOWER["half"] + zp.TRUSS + 1
        for u in (-h, h):
            for w in (-h, h):
                assert _gap(*L(u, w)) >= zp.MIN_CLEAR
    assert _gap(c["landing"][0], c["landing"][2]) >= zp.MIN_CLEAR


def _model_box(name, x, y0, z, ry, scale):
    """A caixa (min, max) no mundo do modelo `name` posto na âncora (o models.json na escala, girado)."""
    row = _rows()[name]
    sv = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    L = _frame(x, z, ry)
    pts = [L(a * sv[0], b * sv[2]) for a in (row["min"][0], row["max"][0]) for b in (row["min"][2], row["max"][2])]
    return ((min(p[0] for p in pts), y0 + row["min"][1] * sv[1], min(p[1] for p in pts)),
            (max(p[0] for p in pts), y0 + row["max"][1] * sv[1], max(p[1] for p in pts)))


def _model_obb(name, x, y0, z, ry, scale):
    """A caixa girada (centro, 3 eixos, meio-tamanho) do modelo `name` posto na âncora."""
    row = _rows()[name]
    sv = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    lo = [row["min"][i] * sv[i] for i in range(3)]
    hi = [row["max"][i] * sv[i] for i in range(3)]
    cu, cy, cw = [(lo[i] + hi[i]) / 2 for i in range(3)]
    cx, cz = _frame(x, z, ry)(cu, cw)
    r = math.radians(ry)
    axes = [(math.cos(r), 0.0, -math.sin(r)), (0.0, 1.0, 0.0), (math.sin(r), 0.0, math.cos(r))]
    return (cx, y0 + cy, cz), axes, [(hi[i] - lo[i]) / 2 for i in range(3)]


def _obb_hits_aabb(obb, box):
    """Teste de eixos separadores em 3D entre uma caixa girada (centro, eixos, meio-tamanho) e uma caixa alinhada (min, max)."""
    c, axes, half = obb
    bc = [(box[0][i] + box[1][i]) / 2 for i in range(3)]
    bh = [(box[1][i] - box[0][i]) / 2 for i in range(3)]
    world = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
    tests = list(world) + list(axes)
    for a in axes:
        for w in world:
            n = (a[1] * w[2] - a[2] * w[1], a[2] * w[0] - a[0] * w[2], a[0] * w[1] - a[1] * w[0])
            if sum(v * v for v in n) > 1e-9:
                tests.append(n)
    d = [bc[i] - c[i] for i in range(3)]
    for t in tests:
        ra = sum(half[k] * abs(sum(axes[k][i] * t[i] for i in range(3))) for k in range(3))
        rb = sum(bh[i] * abs(t[i]) for i in range(3))
        if abs(sum(d[i] * t[i] for i in range(3))) >= ra + rb - 1e-6:
            return False
    return True


def _rider_boxes(c):
    """As caixas (min, max) de quem desce, de stud em stud: deslizando (do pé à roldana, 1,2 de raio em volta) e caindo na
    areia (do Stop ao Landing)."""
    s, t = c["start"], c["stop"]
    n = int(math.hypot(t[0] - s[0], t[2] - s[2])) + 1
    out = []
    for i in range(n + 1):
        p = [s[k] + (t[k] - s[k]) * i / n for k in range(3)]
        out.append(((p[0] - 1.2, p[1] - zp.HANG - zp.STAND, p[2] - 1.2), (p[0] + 1.2, p[1] + 0.5, p[2] + 1.2)))
    lx, ly, lz = c["landing"]
    out.append(((lx - 1.2, ly + 0.05, lz - 1.2), (lx + 1.2, t[1] + 0.5, lz + 1.2)))
    return out


def _hit(a, b):
    return all(a[0][i] < b[1][i] and b[0][i] < a[1][i] for i in range(3))


def test_zipline_ride_is_clear(tmp_path):
    """O caminho de quem desce (deslizando e caindo na areia) não encosta em nenhuma peça que colide (as Hitboxes das próprias
    torres também contam: os postes do pórtico e da trave ficam dos lados) nem em nenhum modelo do mapa (a caixa de cada
    âncora no models.json, na escala), fora os das duas torres da tirolesa; e passa por cima de toda peça visível (o chão, o
    tapete e as camadas finas ficam abaixo de 0,5)."""
    ws = _ws(tmp_path)
    c = zp.cable()
    rider = _rider_boxes(c)
    zl = _zipline(tmp_path)
    # o cabo e as peças em blocos das próprias torres (ficam embaixo do modelo) não contam; as Hitboxes delas contam
    skip = {id(_kids(zl)["Cabo"])} | {id(q) for h in ("TorreAlta", "TorreBaixa") for q in _parts(_kids(zl)[h]) if _name(q) != "Hitbox"}
    bad = []
    for p in _parts(ws):
        if id(p) in skip:
            continue
        tr = _prop(p, "Transparency")
        visible = tr is None or float(tr.text) < 1
        if not (_flag(p, "CanCollide") or visible):
            continue
        pts = _corners(p)
        box = (tuple(min(q[i] for q in pts) for i in range(3)), tuple(max(q[i] for q in pts) for i in range(3)))
        if box[1][1] <= 0.5:
            continue
        if any(_hit(r, box) and _obb_hits_aabb(_box(p), r) for r in rider):
            bad.append((_name(p), [round(v, 1) for v in _pos(p)]))
    for name, (x, y0, z), ry, scale in _WS["anchors"]:
        if name in ("TorreTirolesa", "TorreTirolesaBaixa") or name in PENDING_MODELS:
            continue
        box = _model_box(name, x, y0, z, ry, scale)
        if box[1][1] <= 0.5:
            continue
        if any(_hit(r, box) and _obb_hits_aabb(_model_obb(name, x, y0, z, ry, scale), r) for r in rider):
            bad.append(("M:" + name, round(x, 1), round(z, 1)))
    assert bad == [], bad[:10]


# ---------------------------------------------------------------------------- as escadas

def _building_of(ladder, tmp_path):
    """O prédio (Model House ou NeonTower) atrás do qual a escada está: o da mesma zona com a TrussPart mais perto."""
    zone = next(z for z in _kids(_kids(_ws(tmp_path))["Map"]).values() if any(c is ladder for c in z.findall("Item")))
    t = _pos(_kids(ladder)["Truss"])
    kind = _attrs(ladder)["Ladder"]
    best = min((m for m in zone.findall("Item") if m.get("class") == "Model" and _name(m) == kind),
               key=lambda m: math.hypot(_pos(_kids(m)["Anchor"])[0] - t[0], _pos(_kids(m)["Anchor"])[2] - t[2]))
    return zone, best


def test_four_ladders(tmp_path):
    """4 escadas: 2 em casinhas do Bairro (zona 1, de cumeeira na largura) e 2 em prédios da Cidade Neon (zona 4), cada uma no
    Model Ladder (atributo Ladder = o tipo do prédio) na zona do prédio."""
    found = {}
    for lad in _ladders(tmp_path):
        zone, b = _building_of(lad, tmp_path)
        found.setdefault((_name(zone), _attrs(lad)["Ladder"]), []).append(_attrs(b)["Model3D"])
    assert {k: len(v) for k, v in found.items()} == {("Zone1Decor", "House"): 2, ("Zone4Decor", "NeonTower"): 2}, found
    assert set(found[("Zone1Decor", "House")]) <= set(zp.ROOFS)


def test_ladders_climb_to_a_walkable_roof(tmp_path):
    """Cada escada: a TrussPart (invisível, colide, na consulta, sem toque; 2 x L x 2, L par) atrás do prédio (o lado longe da
    pista), encostada no beiral da casinha / nas lajes do prédio (GAP), do chão (FLOOR) até 0,3 a 2,3 acima da beirada do
    telhado; os lances do modelo Escada em cima dela, da altura do chão até UP acima da beirada, com os ganchos para a parede;
    nada mais colide, a não ser as águas do telhado da casinha. E o telhado tem chão: logo depois da beirada, para dentro, há
    uma peça que colide com a face de cima entre a beirada e 2 studs acima (a casinha: as 2 Hitboxes inclinadas na face de
    cima do telhado do modelo; o prédio de neon: a Hitbox do corpo)."""
    for lad in _ladders(tmp_path):
        zone, b = _building_of(lad, tmp_path)
        kind = _attrs(lad)["Ladder"]
        attrs = _attrs(b)
        name, s = attrs["Model3D"], float(attrs.get("Model3DScale", 1))
        g = _kids(b)["Anchor"]
        bx, _, bz = _pos(g)
        ry = _yaw(g)
        L = _frame(bx, bz, ry)
        assert (L(0, 1)[1] - bz) * bz > 0, "atrás = longe da pista"
        inner, edge = zp.ladder_spot(kind, name, s)
        truss = _kids(lad)["Truss"]
        assert truss.get("class") == "TrussPart"
        assert _flag(truss, "CanCollide") and _flag(truss, "CanQuery") and not _flag(truss, "CanTouch")
        assert float(_prop(truss, "Transparency").text) == 1
        sx, length, sz = _size(truss)
        assert (sx, sz) == (2, 2) and length % 2 == 0
        tx, ty, tz = _pos(truss)
        assert ty - length / 2 == pytest.approx(FLOOR)
        assert edge + 0.3 <= length <= edge + 2.3, (name, length, edge)
        assert (tx, tz) == pytest.approx(L(0, inner + 1), abs=EPS)
        # o prédio: atrás dele fica a face de dentro da TrussPart, GAP depois do beiral (casinha) ou das lajes (neon)
        W, H, Dp = buildings.MODELS[name]["body"]
        back = zp.eave(name)[0] if kind == "House" else Dp / 2 + buildings.PLATE_OUT
        assert inner == pytest.approx(back * s + zp.GAP)
        # os lances do modelo Escada: em pé, do chão até UP acima da beirada, na face de fora da TrussPart, ganchos para a parede
        steps = sorted((m for m in lad.findall("Item") if m.get("class") == "Model"), key=lambda m: _pos(_kids(m)["Anchor"])[1])
        assert steps and all(_attrs(m)["Model3D"] == "Escada" for m in steps)
        sy = _attrs(steps[0])["Model3DScale"][1]
        seg = zp.LADDER["seg"] * sy
        for k, m in enumerate(steps):
            gx, gy, gz = _pos(_kids(m)["Anchor"])
            assert gy == pytest.approx(FLOOR + k * seg, abs=EPS)
            assert (gx, gz) == pytest.approx(L(0, inner + 2 - 0.2), abs=EPS)
            assert _same_yaw(_yaw(_kids(m)["Anchor"]), ry + 180)  # o +Z do lance (os ganchos) para a parede
            assert tuple(_attrs(m)["Model3DScale"]) == pytest.approx((1, sy, 1))
            assert not any(_flag(p, "CanCollide") for p in _parts(m) if _name(p) != "Anchor")
        assert len(steps) * seg == pytest.approx(edge + zp.LADDER["up"])
        assert 0.6 <= sy <= 1.4
        others = [p for p in lad.findall("Item") if p.get("class") in PART_CLASSES and _name(p) not in ("Truss",)]
        assert all(_name(p) == "Hitbox" for p in others)
        assert len(others) == (2 if kind == "House" else 0)
        # o chão do telhado logo depois da beirada, para dentro (no meio da escada)
        roof = edge + FLOOR
        colliders = [p for p in _parts(b) + others if _flag(p, "CanCollide")]
        for w in (back * s - 0.6, back * s - 1.5):
            x, z = L(0, w)
            tops = [_top_at(p, x, z) for p in colliders]
            tops = [t for t in tops if t is not None]
            assert tops and roof - 0.1 <= max(tops) <= roof + 2.0, (name, w, roof, tops)


def _top_at(part, x, z):
    """A altura da face de cima da peça (caixa, girada como for) na vertical que passa em (x, z), ou None."""
    p, axes, half = _box(part)
    best = None
    # a vertical cruza a caixa onde as projeções nos eixos ficam dentro: procura o y mais alto de 0,02 em 0,02
    lo, hi = p[1] - sum(abs(axes[k][1]) * half[k] for k in range(3)), p[1] + sum(abs(axes[k][1]) * half[k] for k in range(3))
    n = max(2, int((hi - lo) / 0.02))
    for i in range(n + 1):
        y = lo + (hi - lo) * i / n
        d = (x - p[0], y - p[1], z - p[2])
        if all(abs(sum(d[j] * axes[k][j] for j in range(3))) <= half[k] + 1e-6 for k in range(3)):
            best = y
    return best


def test_house_roof_hitboxes_follow_the_model_roof(tmp_path):
    """Nas 2 casinhas, as Hitboxes das águas ficam na face de cima do telhado do modelo (zipline.roof_top, a conta do
    gable_house), da cumeeira até a ponta do beiral, no comprimento todo do telhado."""
    for lad in _ladders(tmp_path):
        if _attrs(lad)["Ladder"] != "House":
            continue
        _, b = _building_of(lad, tmp_path)
        attrs = _attrs(b)
        name, s = attrs["Model3D"], float(attrs.get("Model3DScale", 1))
        g = _kids(b)["Anchor"]
        bx, _, bz = _pos(g)
        L = _frame(bx, bz, _yaw(g))
        hits = [p for p in lad.findall("Item") if _name(p) == "Hitbox"]
        e = zp.eave(name)[0]
        R = zp.ROOFS[name]
        W = buildings.MODELS[name]["body"][0]
        for u in (-(W / 2 + R["side"]) + 0.1, 0.0, W / 2 + R["side"] - 0.1):
            for w in (-e + 0.1, -e / 2, -0.1, 0.1, e / 2, e - 0.1):
                x, z = L(u * s, w * s)
                tops = [t for t in (_top_at(h, x, z) for h in hits) if t is not None]
                assert tops and max(tops) == pytest.approx(FLOOR + zp.roof_top(name, w) * s, abs=0.02), (name, u, w, tops)


def test_house_roof_matches_the_blender_house():
    """zipline.roof_top é a face de cima do telhado do modelo do Blender (art/blender/Casas.py), atrás (+Z, onde a escada
    chega): o raio de cima para baixo bate no telhado na altura da conta."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Casas

    for fn, name in ((Casas.casinha1, "CasinhaBairro1"), (Casas.casinha2, "CasinhaBairro2")):
        faces = [[tuple(v.co) for v in f.verts] for g in fn().groups.values() if "Telhado" in g["labels"] for f in g["bm"].faces]
        e = zp.eave(name)[0]
        for u in (0.8, 3.0, 5.0, e - 0.4):
            assert _ray_down(faces, -1.5, u) == pytest.approx(zp.roof_top(name, u), abs=0.02), (name, u)


def _ray_down(faces, x, z):
    best = None
    for f in faces:
        for i in range(1, len(f) - 1):
            a, b, c = f[0], f[i], f[i + 1]
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-9:
                continue
            l1 = ((b[0] - x) * (c[2] - z) - (c[0] - x) * (b[2] - z)) / d
            l2 = ((c[0] - x) * (a[2] - z) - (a[0] - x) * (c[2] - z)) / d
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) >= -1e-6:
                y = l1 * a[1] + l2 * b[1] + l3 * c[1]
                best = y if best is None else max(best, y)
    return best


def test_ladders_far_from_bases_and_shops(tmp_path):
    """Regra dos 40 studs: cada escada (a TrussPart) e o prédio inteiro dela ficam a pelo menos zipline.MIN_CLEAR de toda base e
    loja (de cima do telhado não se pula para dentro de uma)."""
    for lad in _ladders(tmp_path):
        for q in _corners(_kids(lad)["Truss"]):
            assert _gap(q[0], q[2]) >= zp.MIN_CLEAR
        _, b = _building_of(lad, tmp_path)
        for p in _parts(b):
            if _name(p) == "Hitbox":
                for q in _corners(p):
                    assert _gap(q[0], q[2]) >= zp.MIN_CLEAR, (_name(b), q)


def test_ladder_spot_is_clear(tmp_path):
    """Nada além do próprio prédio fica no lugar da escada (a TrussPart com 0,5 de folga): nem peça que colide, nem peça
    visível acima do chão, nem modelo (a caixa da âncora), fora os lances da própria escada."""
    ws = _ws(tmp_path)
    for lad in _ladders(tmp_path):
        _, b = _building_of(lad, tmp_path)
        mine = {id(p) for p in _walk(lad)} | {id(p) for p in _walk(b)}
        pts = _corners(_kids(lad)["Truss"])
        box = ((min(q[0] for q in pts) - 0.5, 0.5, min(q[2] for q in pts) - 0.5), (max(q[0] for q in pts) + 0.5, 99, max(q[2] for q in pts) + 0.5))
        for p in _parts(_kids(ws)["Map"]):
            if id(p) in mine:
                continue
            tr = _prop(p, "Transparency")
            if not _flag(p, "CanCollide") and tr is not None and float(tr.text) >= 1:
                continue
            q = _corners(p)
            other = (tuple(min(v[i] for v in q) for i in range(3)), tuple(max(v[i] for v in q) for i in range(3)))
            assert not _hit(box, other) or _name(p).startswith(("Zone", "Checker")), (_name(p), _pos(p))
        bx, _, bz = _pos(_kids(b)["Anchor"])
        for name, (x, y0, z), ry, scale in _WS["anchors"]:
            if name == "Escada" or name in PENDING_MODELS or (abs(x - bx) < 1e-6 and abs(z - bz) < 1e-6):
                continue
            mb = _model_box(name, x, y0, z, ry, scale)
            assert not _hit(box, (mb[0], (mb[1][0], max(mb[1][1], 0.6), mb[1][2]))) or mb[1][1] <= 0.5, (name, x, z)


# ---------------------------------------------------------------------------- os modelos do Blender

def test_tirolesa_models_stats():
    """Os 3 modelos no models.json (python3 avenida/art/blender/build_all.py Tirolesa): a peça Pivot, o limite de triângulos de
    zipline.MODELS, o pé no chão e o tamanho do que o gerador espera (a torre alta até o pórtico, a baixa até a trave, o lance
    da escada de SEG com os ganchos de HOOK para +Z); e o Config.Models com o ID de cada um."""
    rows = _rows()
    for name, spec in zp.MODELS.items():
        row = rows.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Tirolesa)"
        assert row.get("script") == "Tirolesa.py" and row.get("pivot") is True and "Pivot" in row["parts"]
        assert row["limit"] == spec["tris"] and row["triangles"] <= spec["tris"], name
        assert -0.06 <= row["min"][1] <= 0.0, name
    T, Lw, La = zp.TOWER, zp.LOW, zp.LADDER
    top = rows["TorreTirolesa"]
    assert T["gantry"] <= top["max"][1] <= T["gantry"] + 4.5
    assert top["min"][0] >= -T["half"] - 0.6 and top["max"][0] <= T["half"] + 1.2  # a bandeira passa um pouco do lado
    assert top["min"][2] >= -T["half"] - 0.1 and top["max"][2] <= T["half"] + zp.GAP + zp.TRUSS + 0.1  # a escada atrás
    low = rows["TorreTirolesaBaixa"]
    assert Lw["top"] <= low["max"][1] <= Lw["top"] + 3.5
    assert low["min"][2] >= -zp.END_OUT - 2.6  # o tapete embaixo de onde se cai
    lad = rows["Escada"]
    assert lad["size"][1] == pytest.approx(La["seg"], abs=0.1)
    assert lad["max"][2] == pytest.approx(La["hook"] + 0.09, abs=0.02) and lad["min"][2] == pytest.approx(-La["rail"][1] / 2, abs=0.02)
    assert lad["max"][0] == pytest.approx(La["rail_x"] + La["rail"][0] / 2, abs=0.05)
    ids = re.search(r"Config\.Models = \{(.*?)\n\}", _read(CONFIG), re.S).group(1)
    for name in zp.MODELS:
        assert re.search(rf"\b{name} = \d{{6,}},", ids), f"Config.Models.{name} (envie com o tools/roblox_assets.py)"


# ---------------------------------------------------------------------------- o servidor

def test_zipline_server_wiring():
    """O Zipline liga com o Main (depois do Carry e do Combat, de quem ele lê o malote e o nocaute), o Config.Zipline tem os
    números do plano (Time = 6, Cooldown = 2) e o Hang do gerador, o Carry.Give recusa quem está descendo (nenhum malote anda
    no cabo) e os textos existem."""
    main = _read(os.path.join(SRC, "ServerScriptService", "Main.server.luau"))
    systems = re.findall(r'"(\w+)"', re.search(r"local SYSTEMS: \{ string \} = \{([^}]*)\}", main).group(1))
    assert "Zipline" in systems and systems.index("Zipline") > max(systems.index("Carry"), systems.index("Combat"))
    cfg = re.search(r"^Config\.Zipline = \{(.*?)\}", _read(CONFIG), re.M | re.S)
    assert cfg, "Config.Zipline"
    assert re.match(r" Time = 6, Cooldown = 2,", cfg.group(1)), cfg.group(1)
    assert float(re.search(r"\bHang = ([\d.]+)", cfg.group(1)).group(1)) == zp.HANG
    carry = _read(os.path.join(GAME, "Carry.luau"))
    give = carry[carry.index("function Carry.Give"):carry.index("local function mergeDrops")]
    assert re.search(r"Registry\.Zipline and Registry\.Zipline\.IsRiding\(player\)", give)
    assert '"ZIPLINE_RIDING"' in give
    assert os.path.exists(os.path.join(GAME, "Zipline.luau"))
    strings = _read(os.path.join(SRC, "ReplicatedStorage", "Shared", "Strings.luau"))
    for key in ("PROMPT_ZIPLINE", "PROMPT_TIROLESA", "ZIPLINE_CARRYING", "ZIPLINE_KNOCKED", "ZIPLINE_RIDING"):
        assert len(re.findall(rf"\b{key} = ", strings)) == 2, key
