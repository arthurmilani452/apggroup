"""Parte E, Task 2: o gramado com mais vida. Quatro modelos novos do Blender (ArvoreAlta, ArvoreFlorida, TufoFlores e Toco, em
art/blender/Natureza.py; as medidas em builder/nature.py, LAWN) espalhados em volta das bases e nos gramados das zonas 1 e 5
(builder/lawn.py), cada peça uma âncora de troca com a versão em blocos por baixo.

O espalhar usa o sorteio de semente fixa, cada gramado na sua semente (common.PART_SEEDS, "lawn_*"), e é limitado pelos
orçamentos do celular: o teto de 600.000 triângulos por vista (o que o test_swap_triangle_budget confere) e as 10.000 peças são
repartidos com as Tasks 3, 4 e 5, então esta tarefa usa no máximo 40% do que sobrava de cada um (LAWN_SHARE)."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import lawn  # noqa: E402
import nature  # noqa: E402
import shops as shops_mod  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_builder import (PART_CAP, PART_CLASSES, VIEW_CAP, VIEW_RADIUS, _attrs, _box, _corners, _flag, _kids, _name, _pos,  # noqa: E402
                          _prop, _walk, _workspace, _zone_centres)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
MODELS = ("ArvoreAlta", "ArvoreFlorida", "TufoFlores", "Toco")
TREES = ("ArvoreAlta", "ArvoreFlorida")
TREE_TRIS, SMALL_TRIS = 1500, 600
CLEAR = 2.0  # a folga mínima (studs) de qualquer peça nova até pista, caminho, terreno, porta, parede e detalhe de parede
RADIUS = 12.0  # vizinhos a até isso não podem parecer cópia

# A parte do orçamento desta tarefa (regra E3 do ledger da parte E: .superpowers/sdd/2026-12-21-avenida-fase3-parteE-acabamento/progress.md):
# no máximo 40% do que sobrava, antes dela, de cada vista (VIEW_CAP, do centro de cada zona, como a conta era então) e das peças
# (PART_CAP). O "antes" está congelado: são os números que este teste tirava da conta viva quando a parte E fechou (aea68a5; o ledger tem
# os mesmos: praça 524.956 e zona 1 580.270), então o que vier depois da parte E não mexe nele e só precisa caber nos tetos de verdade
# (test_builder.test_swap_triangle_budget, do pior ponto de cada vista, e test_part_budget).
LAWN_SHARE = 0.40
BEFORE = {0: 524956, 1: 580270, 2: 409694, 3: 380108, 4: 379132, 5: 315286, 6: 201980, 7: 68456, 8: 42660}
BEFORE_PARTS = 9058
ROUND_TRIS = "ArvoreRedonda"  # o que cada árvore trocada (lawn.replace_tree) era
ROUND_PARTS = 7  # as peças dela: Anchor, Hitbox, Trunk e 4 Leaves (8 com o galho; a conta é a favor do gramado: não conta a mais)


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    """O Workspace gerado, as âncoras (common.ANCHORS), as caixas (common.BOXES) e os pedaços de BOXES de cada peça do gramado."""
    ws = _workspace(tmp_path_factory.mktemp("gramado"))
    return ws, list(common.ANCHORS), list(common.BOXES), list(lawn.PIECES)


def _pieces(ws):
    """Os Models do gramado (âncoras dos 4 modelos): [(Model, modelo, (x, z), giro, escala)]."""
    out = []
    for m in _walk(_kids(ws)["Map"]):
        attrs = _attrs(m)
        if m.get("class") == "Model" and attrs.get("Model3D") in MODELS and _name(m).startswith("Lawn"):
            ax, ay, az = _pos(_kids(m)["Anchor"])
            cf = _prop(_kids(m)["Anchor"], "CFrame")
            ry = math.degrees(math.atan2(float(cf.find("R02").text), float(cf.find("R00").text)))
            out.append((m, attrs["Model3D"], (ax, az), ry, attrs.get("Model3DScale", 1.0)))
    return out


def _replaced(ws):
    """As árvores redondas que viraram ArvoreAlta ou ArvoreFlorida (lawn.replace_tree): o Model continua chamado Tree."""
    return [(m, _attrs(m)["Model3D"], _pos(_kids(m)["Anchor"])) for m in _walk(_kids(ws)["Map"])
            if m.get("class") == "Model" and _name(m) == "Tree" and _attrs(m).get("Model3D") in TREES]


def _dist_rect(x, z, pts):
    """A distância do ponto (x, z) ao polígono convexo pts (lista de (x, z)); 0 se está dentro."""
    hull = _hull(pts)
    inside = True
    best = math.inf
    for k in range(len(hull)):
        (ax, az), (bx, bz) = hull[k], hull[(k + 1) % len(hull)]
        ex, ez = bx - ax, bz - az
        t = max(0.0, min(1.0, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez or 1.0)))
        best = min(best, math.hypot(x - (ax + t * ex), z - (az + t * ez)))
        if ex * (z - az) - ez * (x - ax) < 0:
            inside = False
    return 0.0 if inside else best


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _foot(item):
    return [(c[0], c[2]) for c in _corners(item)]


def _spec(name):
    return nature.LAWN[name]


def _config_models():
    text = open(os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
    return dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", text, re.S).group(1), re.M))


# ---------------------------------------------------------------------------------------------------- os modelos

def test_lawn_specs():
    """nature.LAWN: os 4 modelos, até 1.500 triângulos (as árvores) e 600 (o resto); as árvores têm o tronco (a Hitbox redonda,
    do pé até o começo da copa) e o resto não colide."""
    assert nature.LAWN_MODELS == MODELS and nature.LAWN_TREES == TREES
    assert set(nature.LAWN) == set(MODELS)
    for name in MODELS:
        spec = _spec(name)
        assert spec["tris"] <= (TREE_TRIS if name in TREES else SMALL_TRIS), name
        assert (name in TREES) == bool(spec["solids"]), name
        for cx, cy, cz, sx, sy, sz, rnd in spec["solids"]:
            assert rnd and sx == sz <= 1.6 and abs(cy - sy / 2) < 1e-6, (name, spec["solids"])  # cilindro em pé, do chão
        assert set(spec["colors"]) <= set(nature.LEAVES) | {"Flor", "Flor2", "Copa", "CopaEscura", "CopaClara"}, name


def test_lawn_budget_costs_are_the_real_ones():
    """As contas do orçamento do gramado (lawn.TRIS) são os triângulos de verdade do models.json (se um modelo mudar, a conta muda
    junto), e lawn.PARTS são as peças da versão em blocos (a Anchor, a Hitbox das árvores, o tronco e as copas)."""
    stats = rows()
    assert lawn.TRIS == {n: stats[n]["triangles"] for n in MODELS}, ({n: stats[n]["triangles"] for n in MODELS}, lawn.TRIS)
    assert lawn.PARTS == {"ArvoreAlta": 5, "ArvoreFlorida": 5, "TufoFlores": 3, "Toco": 2}
    # a revisão final da parte E deixou os 4 modelos mais leves sem mexer no gramado: as cotas continuam contando cada peça pelo que ela
    # custava quando o gramado foi espalhado (lawn.LAYOUT_TRIS, os triângulos de antes), que é mais do que custa hoje (a conta fica a favor
    # do celular e nenhuma peça muda de lugar)
    assert lawn.LAYOUT_TRIS == {"ArvoreAlta": 752, "ArvoreFlorida": 812, "TufoFlores": 272, "Toco": 340}
    assert all(lawn.LAYOUT_TRIS[n] >= lawn.TRIS[n] for n in MODELS), (lawn.LAYOUT_TRIS, lawn.TRIS)


def test_lawn_models_stats():
    """models.json: os 4 modelos do Natureza.py com a Pivot no chão, dentro da trava de triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], cada rótulo repintado uma peça só, a caixa parecida com a de nature.LAWN, e todos com ID."""
    stats, ids = rows(), _config_models()
    for name in MODELS:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Natureza)"
        spec = _spec(name)
        assert row.get("script") == "Natureza.py", (name, row.get("script"))
        assert row.get("pivot") is True and "Pivot" in row["parts"], name
        assert row["limit"] == spec["tris"] and row["triangles"] <= spec["tris"], (name, row["limit"], row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 2 and all(len(p.split("_")) in (2, 3) for p in painted), (name, painted)
        labels = [p.split("_")[0] for p in painted]
        for label in spec["colors"]:
            assert labels.count(label) == 1, (name, label, painted)
        assert abs(row["min"][1]) <= 0.05 + 1e-9, f"{name}: o pé em y = {row['min'][1]}"
        (x0, y0, z0), (x1, y1, z1) = spec["box"]
        for axis, (lo, hi) in enumerate(((x0, x1), (y0, y1), (z0, z1))):
            slack = max(0.12 * (hi - lo), 0.3)
            assert abs(row["min"][axis] - lo) <= slack and abs(row["max"][axis] - hi) <= slack, (name, axis, row["min"], row["max"])
        assert int(ids.get(name, 0)) > 0, f"{name}: envie o modelo (roblox_assets.py --kind model) e ponha o ID no Config.Models"
    assert rows()["ArvoreAlta"]["size"][1] >= 13 and rows()["ArvoreRedonda"]["size"][1] < 12  # a alta é mesmo mais alta
    assert rows()["Toco"]["size"][1] <= 1.6 and max(rows()["TufoFlores"]["size"]) <= 3.2


def _built():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Natureza
    return {m.name: m for m in Natureza.build()}


def test_lawn_models_rounded_closed_and_facing_out():
    """No estilo dos bichinhos: sombra lisa até lp.ORGANIC_ANGLE, nenhuma aresta que vire mais que isso (fora a barriga de baixo,
    virada para o chão, que ninguém vê), cada forma fechada e com as faces para fora (o Roblox não desenha o verso)."""
    built = _built()
    import lowpoly as lp
    assert set(MODELS) <= set(built)
    sharp, bad = [], []
    for name in MODELS:
        m = built[name]
        assert m.sharp == lp.ORGANIC_ANGLE, name
        for g in m.groups.values():
            if g.get("exact"):
                continue
            bm = g["bm"].copy()
            bm.normal_update()
            # (a barriga de baixo, virada para o chão, nunca aparece: as arestas dela não contam)
            n = sum(1 for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > lp.ORGANIC_ANGLE + 1e-3
                    and all(f.normal.y > -0.3 for f in e.link_faces))
            bm.free()
            if n:
                sharp.append((name, g["label"], n))
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                if any(len(e.link_faces) != 2 for e in {e for f in island for e in f.edges}):
                    bad.append((name, g["label"], "aberta"))
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((name, g["label"], "virada"))
    assert sharp == [] and bad == [], (sharp, bad[:8])


def _islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        seen.add(f.index)
        stack, island = [f], []
        while stack:
            g = stack.pop()
            island.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        out.append(island)
    return out


def test_lawn_tree_trunks_fit_their_hitbox():
    """Quem bate na árvore bate no que vê: o tronco (a peça Tronco) até a altura da Hitbox cabe nela (0,25 de folga), e a copa
    começa acima do tronco."""
    built = _built()
    for name in TREES:
        (cx, cy, cz, sx, sy, sz, _), = _spec(name)["solids"]
        trunk = next(g for g in built[name].groups.values() if g["label"] == "Tronco")
        for v in trunk["bm"].verts:
            if v.co.y <= sy:
                assert math.hypot(v.co.x - cx, v.co.z - cz) <= sx / 2 + 0.25, (name, tuple(v.co))
        top = max(v.co.y for g in built[name].groups.values() if g["label"] != "Tronco" and not g.get("exact") for v in g["bm"].verts)
        assert top > sy + 3, (name, top, sy)


# ---------------------------------------------------------------------------------------------------- o mapa

def test_lawn_scatter_places_every_family(mapa):
    """Os 4 modelos aparecem no mapa, nos três gramados (as bases, a zona 1 e a zona 5), e só aí."""
    ws, _, _, _ = mapa
    found = _pieces(ws)
    by_model = {n: [p for p in found if p[1] == n] for n in MODELS}
    assert all(len(v) >= 3 for v in by_model.values()), {n: len(v) for n, v in by_model.items()}
    zl, x0 = common.MAP["ZoneLength"], common.MAP["AvenueStartX"]
    sites = set()
    for _, _, (x, z), _, _ in found:
        site = "bases" if x < x0 else ("zona1" if x0 <= x < x0 + zl else ("zona5" if x0 + 4 * zl <= x < x0 + 5 * zl else "fora"))
        sites.add(site)
    assert sites == {"bases", "zona1", "zona5"}, sites


def test_lawn_scatter_keeps_paths_clear(mapa):
    """Nenhuma peça nova fica a menos de 2 studs de: uma pista de pedestre (Map.Walkways), um caminho de base, um terreno de base
    (PlotRadius e o tamanho do terreno), a praça, a pista e as calçadas da avenida (faixas e bueiros inclusive), uma porta, a
    parede de uma loja ou um detalhe de parede (Task 1: a pasta WallDetails, que sai até 2,4 da parede), um posto de polícia ou uma
    viatura (Workspace.Police) ou outra âncora. A conta é do pé da peça (o raio dela: tufo 1,3, toco 1,0, árvore, o tronco 0,7)."""
    ws, anchors, _, _ = mapa
    pieces = _pieces(ws) + [(m, n, (p[0], p[2]), 0.0, _attrs(m).get("Model3DScale", 1.0)) for m, n, p in _replaced(ws)]  # (as trocadas também)
    assert pieces
    kids = _kids(ws)
    mp = _kids(ws)["Map"]
    obstacles = []  # (o que, o polígono do pé no chão)
    for lane in _kids(_kids(mp)["Walkways"]).values():
        obstacles.append(("pista de pedestre", _foot(lane)))
    R, pw, pd, r0 = common.MAP["PlotRadius"], common.MAP["PlotWidth"], common.MAP["PlotDepth"], common.MAP["PlazaRadius"]
    for ang in common.MAP["PlotAngles"]:
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)

        def rect(mid, ha, hb):
            cx, cz = mid * c, mid * s
            return [(cx + a * ha * c - b * hb * s, cz + a * ha * s + b * hb * c) for a in (-1, 1) for b in (-1, 1)]

        obstacles.append(("terreno de base", rect(R, pd / 2, pw / 2)))
        r1 = R - pd / 2
        obstacles.append(("caminho de base", rect((r0 + r1) / 2, (r1 - r0) / 2, 3.0)))
    for sid, shop in _kids(kids["Shops"]).items():
        cx, cz, w, d = shops_mod.footprint(sid)
        obstacles.append(("parede de loja", [(cx + a * (w - 4) / 2, cz + b * (d - 4) / 2) for a in (-1, 1) for b in (-1, 1)]))
        for p in _walk(_kids(shop).get("WallDetails", shop)):
            if p.get("class") in PART_CLASSES:
                obstacles.append(("detalhe de parede", _foot(p)))
        for p in _walk(shop):
            if p.get("class") in PART_CLASSES and "Door" in _name(p):
                obstacles.append(("porta", _foot(p)))
    for item in _kids(kids["Police"]).values():
        obstacles += [("polícia", _foot(p)) for p in _walk(item) if p.get("class") in PART_CLASSES]
    road = common.MAP["AvenueWidth"] / 2 + 5.0  # a pista e as calçadas (até |z| 24)
    obstacles.append(("avenida", [(common.MAP["AvenueStartX"] - 8, -road), (1700, -road), (1700, road), (common.MAP["AvenueStartX"] - 8, road)]))
    for p in _walk(mp):  # as faixas de pedestre, os bueiros e as portas dentro do mapa
        if p.get("class") in PART_CLASSES and _name(p) in ("Zebra", "Manhole", "Door", "DoorFrame", "Crosswalk"):
            obstacles.append((_name(p), _foot(p)))
    bad = []
    for m, name, (x, z), ry, scale in pieces:
        foot = nature.LAWN[name]["foot"] * (scale if isinstance(scale, float) else 1.0)
        if math.hypot(x, z) < r0 + CLEAR + foot:
            bad.append((name, round(x), round(z), "praça"))
        for what, poly in obstacles:
            if _dist_rect(x, z, poly) < CLEAR + foot:
                bad.append((name, round(x), round(z), what))
    assert bad == [], bad[:12]


def _anchor_footprint(m, stats):
    """O pé de uma âncora de outro modelo: o retângulo (x, z) da caixa do models.json, na escala e no giro dela."""
    attrs = _attrs(m)
    row = stats[attrs["Model3D"]]
    sc = attrs.get("Model3DScale", 1.0)
    sx, sz = (sc if isinstance(sc, float) else 1.0), (sc if isinstance(sc, float) else 1.0)
    if not isinstance(sc, float):
        sx, sz = sc[0], sc[2]
    ax, ay, az = _pos(_kids(m)["Anchor"])
    cf = _prop(_kids(m)["Anchor"], "CFrame")
    r00, r02 = float(cf.find("R00").text), float(cf.find("R02").text)
    pts = []
    for mx in (row["min"][0], row["max"][0]):
        for mz in (row["min"][2], row["max"][2]):
            u, w = mx * sx, mz * sz
            pts.append((ax + u * r00 + w * r02, az - u * r02 + w * r00))
    return pts


def test_lawn_pieces_stay_off_other_things(mapa):
    """Nenhuma peça nova (o pé dela) cai em cima de outra âncora do mapa (o retângulo da caixa do modelo dela), de uma Hitbox ou de
    uma peça em blocos do mapa que fica rente ao chão (a base de baixo até 3 studs): sem tufo em cima de caminho, entrada de
    garagem, campinho, cerca ou banco."""
    ws, _, _, _ = mapa
    stats = rows()
    pieces = _pieces(ws)
    mp = _kids(ws)["Map"]
    mine = {id(p[0]) for p in pieces}
    anchored = []
    for m in _walk(mp):
        if m.get("class") == "Model" and "Model3D" in _attrs(m) and id(m) not in mine and "Anchor" in _kids(m):
            anchored.append((m, _anchor_footprint(m, stats)))
    bad = []
    for _, name, (x, z), ry, scale in pieces:
        foot = nature.LAWN[name]["foot"] * (scale if isinstance(scale, float) else 1.0)
        for m, poly in anchored:
            if _dist_rect(x, z, poly) < foot * 0.5:
                bad.append((name, round(x), round(z), _attrs(m)["Model3D"]))
    blocks = []
    for p in _walk(mp):
        if p.get("class") not in PART_CLASSES or _name(p) in ("Anchor", "FallbackGround") or id(p) in {id(q) for q in _own_parts(pieces)}:
            continue
        pts = _corners(p)
        sizes = [max(q[i] for q in pts) - min(q[i] for q in pts) for i in range(3)]
        if sizes[0] > 150 or sizes[2] > 150 or min(q[1] for q in pts) > 3.0 or _prop(p, "Transparency") is not None and float(_prop(p, "Transparency").text) >= 1 and _name(p) != "Hitbox":
            continue
        blocks.append((_name(p), _foot(p)))
    for _, name, (x, z), ry, scale in pieces:
        foot = nature.LAWN[name]["foot"] * (scale if isinstance(scale, float) else 1.0)
        for what, poly in blocks:
            if _dist_rect(x, z, poly) < foot * 0.5:
                bad.append((name, round(x), round(z), what))
    assert bad == [], bad[:12]


def _own_parts(pieces):
    return [p for m, *_ in pieces for p in _walk(m) if p.get("class") in PART_CLASSES]


def test_lawn_collides_only_at_the_trunk(mapa):
    """Boneco e pedestre nunca se enganchariam: a árvore só tem a Hitbox (o cilindro do tronco, até 1,6 de diâmetro); o tufo e o
    toco não colidem, não são tocados nem entram na consulta; e as peças em blocos de baixo não colidem em nenhum dos quatro."""
    ws, _, _, _ = mapa
    extra = [(m, n, (p[0], p[2]), 0, _attrs(m).get("Model3D") and _attrs(m).get("Model3DScale", 1.0)) for m, n, p in _replaced(ws)]
    for m, name, (x, z), ry, scale in _pieces(ws) + extra:
        k = scale if isinstance(scale, float) else 1.0
        hits = [p for p in _walk(m) if p.get("class") in PART_CLASSES and _flag(p, "CanCollide")]
        names = [_name(p) for p in hits]
        if name in TREES:
            assert names == ["Hitbox"], (name, names)
            (cx, cy, cz, sx, sy, sz, _), = _spec(name)["solids"]
            size = _prop(hits[0], "size")
            sizes = sorted(float(size.find(c).text) for c in "XYZ")
            assert abs(sizes[0] - sx * k) < 1e-3 and abs(sizes[2] - sy * k) < 1e-3, (name, sizes, sx * k, sy * k)
            assert sx * k <= 3.2, (name, k)  # o tronco não vira parede
            assert _flag(hits[0], "CanTouch", True) is False
        else:
            assert hits == [], (name, names)
            for p in _walk(m):
                if p.get("class") in PART_CLASSES:
                    assert not _flag(p, "CanQuery") and not _flag(p, "CanTouch"), (name, _name(p))


def test_lawn_keeps_blocks_underneath(mapa):
    """Sem o modelo (não carregou), a versão em blocos aparece e nada some: cada âncora tem a peça fantasma Anchor e pelo menos
    uma peça em blocos visível, e as árvores levam o tronco e a copa."""
    ws, _, _, _ = mapa
    for m, name, _, _, _ in _pieces(ws):
        kids = _kids(m)
        assert _prop(kids["Anchor"], "Transparency").text == "1", name
        shown = [p for n, p in kids.items() if n not in ("Anchor", "Hitbox") and p.get("class") in PART_CLASSES]
        assert shown, (name, "sem a versão em blocos")
        if name in TREES:
            assert {"Trunk", "Leaves"} <= set(kids), (name, sorted(kids))


def test_lawn_scatter_varies(mapa):
    """Nada de cópia: vizinhos a até 12 studs mudam de tipo, de giro ou de escala (nenhum par igual e alinhado: o mesmo modelo,
    no mesmo giro e na mesma escala); o gramado usa os 4 modelos, giros de todos os lados e pelo menos 5 escalas diferentes por
    modelo (tufo e toco: pelo menos 5; as árvores: pelo menos 3) e nenhuma árvore tem dois vizinhos do mesmo tipo a menos de 12."""
    ws, _, _, _ = mapa
    found = _pieces(ws)
    twins = []
    for i, (_, na, (xa, za), ra, sa) in enumerate(found):
        for _, nb, (xb, zb), rb, sb in found[i + 1:]:
            if math.hypot(xa - xb, za - zb) > RADIUS or na != nb:
                continue
            dr = abs((ra - rb + 180) % 360 - 180)
            same_scale = abs((sa if isinstance(sa, float) else sa[0]) - (sb if isinstance(sb, float) else sb[0])) < 0.05
            if dr < 15 and same_scale:
                twins.append((na, round(xa), round(za)))
    assert twins == [], twins[:10]
    scales = {n: {round(s if isinstance(s, float) else s[0], 2) for _, nn, _, _, s in found if nn == n} for n in MODELS}
    for n in MODELS:
        assert len(scales[n]) >= (3 if n in TREES else 5), (n, sorted(scales[n]))
    turns = {int(((r % 360) // 45)) for _, _, _, r, _ in found}
    assert len(turns) >= 6, turns
    for i, (_, na, (xa, za), _, _) in enumerate(found):
        if na in TREES:
            near = [1 for j, (_, nb, (xb, zb), _, _) in enumerate(found) if j != i and nb == na and math.hypot(xa - xb, za - zb) < RADIUS]
            assert len(near) <= 1, (na, round(xa), round(za), len(near))
    # as árvores de verdade são de dois tipos e os tufos e tocos não são a maioria sozinhos
    assert sum(1 for p in found if p[1] in TREES) >= 10


def _tris_by_view(pieces, stats):
    out = dict.fromkeys(range(9), 0)
    for _, name, (x, z), _, _ in pieces:
        for n, (cx, cz) in _zone_centres().items():
            if math.hypot(x - cx, z - cz) <= VIEW_RADIUS:
                out[n] += stats[name]["triangles"]
    return out


def _task_delta(ws):
    """O que esta tarefa pôs no orçamento: (triângulos por vista, do centro de cada zona, e peças), as peças do gramado mais a troca das
    redondas (a nova menos a redonda de antes)."""
    stats = rows()
    found, replaced = _pieces(ws), _replaced(ws)
    tris = _tris_by_view(found, stats)
    swap = _tris_by_view([(None, n, (p[0], p[2]), 0, 0) for _, n, p in replaced], stats)
    round_ = _tris_by_view([(None, ROUND_TRIS, (p[0], p[2]), 0, 0) for _, _, p in replaced], stats)
    delta = {n: tris[n] + swap[n] - round_[n] for n in tris}
    parts = sum(1 for _ in _own_parts(found)) + sum(len([p for p in _walk(m) if p.get("class") in PART_CLASSES]) - ROUND_PARTS
                                                    for m, _, _ in replaced)
    return delta, parts


def test_lawn_stays_inside_the_budget(mapa):
    """O que a tarefa pôs (as peças do gramado e a troca das redondas) usa no máximo 40% do que sobrava de cada vista (600.000
    triângulos menos BEFORE, o que o mapa tinha antes dela) e das peças (10.000 menos BEFORE_PARTS). Cada gramado fica dentro da
    cota dele (lawn.QUOTAS), e as cotas somam dentro dos 40%. (Os tetos de verdade, do mapa inteiro, são os do test_builder.)"""
    ws, _, _, _ = mapa
    delta, parts = _task_delta(ws)
    for n, base in BEFORE.items():
        assert delta[n] <= LAWN_SHARE * (VIEW_CAP - base) + 1e-6, (n, delta[n], LAWN_SHARE * (VIEW_CAP - base))
    assert parts <= LAWN_SHARE * (PART_CAP - BEFORE_PARTS), (parts, LAWN_SHARE * (PART_CAP - BEFORE_PARTS))
    quotas = lawn.QUOTAS
    assert sum(q["parts"] for q in quotas.values()) <= LAWN_SHARE * (PART_CAP - BEFORE_PARTS)
    for n, base in BEFORE.items():
        assert sum(q["tris"].get(n, 0) for q in quotas.values()) <= LAWN_SHARE * (VIEW_CAP - base) + 1e-6, n
    found, stats = _pieces(ws), rows()
    for name, q in quotas.items():  # cada gramado ficou dentro da cota dele (com o custo da cota: lawn.LAYOUT_TRIS)
        mine = [p for p in found if lawn.site_of(p[2][0], p[2][1]) == name]
        assert mine, name
        got = _tris_by_view(mine, {n: {"triangles": lawn.LAYOUT_TRIS[n]} for n in MODELS})
        assert all(got[n] <= q["tris"].get(n, 0) for n in got), (name, got, q["tris"])
        assert all(_tris_by_view(mine, stats)[n] <= got[n] for n in got), name  # (e o custo de verdade é menor)
        assert sum(1 for p in _own_parts(mine)) <= q["parts"], name


def test_round_trees_are_replaced_by_tall_and_flowering(mapa):
    """Contra o "mesmas árvores redondas em todo lugar": uma parte das árvores redondas do gramado (as bases e as zonas 1 e 5) é
    trocada, de um em um, por ArvoreAlta ou ArvoreFlorida (lawn.variant_for, pela posição, sem sortear); as duas aparecem, a troca fica longe
    da avenida e só o tronco colide, e as redondas continuam no resto do mapa."""
    ws, anchors, _, _ = mapa
    swapped = _replaced(ws)
    assert {n for _, n, _ in swapped} == set(TREES), [(n, p) for _, n, p in swapped]
    left = [m for m in _walk(_kids(ws)["Map"]) if m.get("class") == "Model" and _attrs(m).get("Model3D") == "ArvoreRedonda"
            and lawn.eligible(_pos(_kids(m)["Anchor"])[0], _pos(_kids(m)["Anchor"])[2], "round", _attrs(m).get("Model3DScale", 1.0))]
    share = len(swapped) / (len(swapped) + len(left))
    assert 0.22 <= share <= 0.40, (len(swapped), len(left), share)  # de um quarto a um terço das redondas elegíveis (com a rua larga são 28)
    for m, n, (x, y, z) in swapped:
        assert abs(z) >= 30 and lawn.site_of(x, z) is not None, (n, x, z)
        hits = [_name(p) for p in _walk(m) if p.get("class") in PART_CLASSES and _flag(p, "CanCollide")]
        assert hits == ["Hitbox"], (n, hits)
        assert {"Trunk", "Leaves"} <= set(_kids(m)), (n, sorted(_kids(m)))
    assert sum(1 for a in anchors if a[0] == "ArvoreRedonda") >= 60


def test_lawn_tufts_and_stumps_are_big_enough_to_notice(mapa):
    """Tufo e toco saem grandes (a escala não custa triângulo): o tufo de 1,6 a 2,2 vezes (3,8 a 5,3 studs de largura) e o toco de 1,3 a 1,8."""
    ws, _, _, _ = mapa
    for _, name, _, _, scale in _pieces(ws):
        if name in TREES:
            continue
        lo, hi = {"TufoFlores": (1.6, 2.2), "Toco": (1.3, 1.8)}[name]
        assert lo - 1e-6 <= scale <= hi + 1e-6, (name, scale)


def test_lawn_density_achieved(mapa):
    """A densidade que coube: a meta do plano era uma peça a cada 400 studs² livres, mas o orçamento manda (o teto de peças e o da
    zona 1 são pequenos) e a densidade ficou onde lawn.DENSITY diz: pelo menos uma peça a cada DENSITY['free'] studs² livres
    do gramado, contando o gramado livre de cada lugar (lawn.free_area: o que sobra depois das lojas, pistas, terrenos, caminhos e
    de tudo que já estava no mapa)."""
    ws, _, boxes, own = mapa
    found = _pieces(ws)
    free = lawn.free_area(boxes, own)
    assert set(free) == set(lawn.QUOTAS), free
    for site, area in free.items():
        n = sum(1 for p in found if lawn.site_of(p[2][0], p[2][1]) == site)
        assert area > 0 and n > 0, (site, area, n)
        assert area / n <= lawn.DENSITY["free"][site], (site, round(area), n, round(area / n))
    assert lawn.DENSITY["goal"] == 400
    assert sum(free.values()) / len(found) <= lawn.DENSITY["overall"], (sum(free.values()), len(found))


def test_lawn_draws_from_its_own_seeds(tmp_path_factory):
    """Cada gramado tem a semente dele (common.PART_SEEDS: lawn_bases, lawn_zona1, lawn_zona5, todas diferentes das outras), e o
    mapa sai sempre igual: um sorteio a mais antes das bases não muda o gramado da zona 5, nem o contrário."""
    seeds = [common.PART_SEEDS[k] for k in ("lawn_bases", "lawn_zona1", "lawn_zona5")]
    assert len(set(seeds)) == 3 and len(set(common.PART_SEEDS.values())) == len(common.PART_SEEDS)

    def spots():
        common.reset()
        import world
        world.build_world({})
        return sorted((n, tuple(round(c, 3) for c in p), round(ry, 3), s if isinstance(s, float) else tuple(s))
                      for n, p, ry, s in common.ANCHORS if n in MODELS)

    first, second = spots(), spots()
    assert first == second and len(first) >= 40, len(first)


def test_lawn_scatter_gives_the_rng_back():
    """O gramado sorteia na semente dele e devolve o sorteio do mapa do jeito que estava (como o decor.tree faz com a árvore trocada):
    o que vier depois dele no gerador não sorteia na semente do gramado."""
    from rbxlx import Inst

    common.reset()
    lawn.reset()
    common.RNG.random()  # (um ponto qualquer do sorteio do mapa)
    state = common.RNG.getstate()
    placed = lawn.scatter(Inst("Model", "Gramado"), "zona1", lawn.SITE_BOUNDS["zona1"], lambda x, z, r: True, lambda x, z, r: None)
    assert placed, "o gramado de teste não pôs nada"
    assert common.RNG.getstate() == state
    common.reset()
    lawn.reset()


BARRIER_X = common.MAP["AvenueStartX"] + 6 * common.MAP["ZoneLength"]  # a barreira do fim da zona 6 (x = 1485, 14 de altura)
BARRIER_CLEAR = 15.0  # nenhuma árvore do gramado a menos disso da barreira, do lado da zona 6


def test_lawn_trees_stay_off_the_barrier(mapa):
    """Revisão final da parte E: dois jogadores, um em cima do outro, subiam num tronco do gramado a 4 ou 5 studs da barreira (a de 14
    de altura do fim da zona 5, então) e pulavam para a zona fechada. Nenhuma árvore do gramado (nem a redonda trocada) fica do lado da zona
    aberta a menos de BARRIER_CLEAR da barreira (x > 1470); tufo e toco podem (não colidem). O lawn.static_blocked guarda a regra para as árvores."""
    ws, _, _, _ = mapa
    trees = [(n, xz) for _, n, xz, _, _ in _pieces(ws) if n in TREES] + [(n, (p[0], p[2])) for _, n, p in _replaced(ws)]
    assert trees
    near = [(n, round(x, 2), round(z, 2)) for n, (x, z) in trees if BARRIER_X - BARRIER_CLEAR < x < BARRIER_X]
    assert near == [], near
    for m in _walk(_kids(ws)["Map"]):  # (e nenhuma Hitbox de tronco do gramado ali)
        if m.get("class") == "Model" and _name(m).startswith("Lawn"):
            for p in _walk(m):
                if _name(p) == "Hitbox":
                    assert not BARRIER_X - BARRIER_CLEAR < _pos(p)[0] < BARRIER_X, (_name(m), _pos(p))
    assert lawn.BARRIER_X == BARRIER_X and lawn.BARRIER_CLEAR == BARRIER_CLEAR
    assert lawn.static_blocked(BARRIER_X - 10, 150.0, 0.7, tree=True) and not lawn.static_blocked(BARRIER_X - 10, 150.0, 0.7)
    assert not lawn.static_blocked(BARRIER_X - BARRIER_CLEAR - 1.0, 150.0, 0.7, tree=True)
