"""Parte E, Task 4: detalhes no Deserto (zona 3), o disco de nascer da praça e o sapê em camadas do Quiosque.

Quatro modelos novos do Blender (art/blender/DesertoPraca.py): Ossada, PlacaVelha e PosteTorto (espalhados no Deserto por
builder/acabamento.py, cada peça uma âncora de troca com a versão em blocos por baixo) e DiscoNascer (o ponto de nascer da praça,
com a estrela do jogo em relevo, no lugar da placa quadrada de hoje; nada colide nele). A FachadaQuiosque (art/blender/Fachadas.py)
ganha o sapê em camadas e é enviada de novo no mesmo id.

O orçamento do celular (600.000 triângulos por vista e 10.000 peças) sobrou pouco depois das Tasks 1 a 3 e a Task 5 também precisa
de lugar: esta tarefa usa no máximo 50% do que sobrava de cada vista e das peças (test_desert_plaza_stays_inside_the_budget)."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import acabamento  # noqa: E402
import common  # noqa: E402
import shops as shops_mod  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_builder import (PART_CAP, PART_CLASSES, VIEW_CAP, VIEW_RADIUS, _attrs, _corners, _flag, _kids, _name, _pos,  # noqa: E402
                          _prop, _walk, _workspace, _zone_centres)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
MODELS = ("Ossada", "PlacaVelha", "PosteTorto", "DiscoNascer")
DESERT = ("Ossada", "PlacaVelha", "PosteTorto")
MODEL_TRIS = 600
# A parte do orçamento desta tarefa (regra E4 do ledger da parte E: .superpowers/sdd/2026-12-21-avenida-fase3-parteE-acabamento/progress.md):
# no máximo 50% do que sobrava, antes dela, de cada vista (do centro de cada zona, como a conta era então) e das peças. O "antes" está
# congelado: os números que este teste tirava da conta viva quando a parte E fechou (aea68a5; no ledger, zona 1 592.018 e 9.464 peças),
# então o que vier depois só precisa caber nos tetos de verdade (test_builder.test_swap_triangle_budget e test_part_budget).
SHARE = 0.50
BEFORE = {0: 555158, 1: 592018, 2: 418214, 3: 384916, 4: 398100, 5: 335686, 6: 219384, 7: 69976, 8: 44484}
BEFORE_PARTS = 9464
QUIOSQUE_TRIS_BEFORE = 6704  # a FachadaQuiosque antes do sapê em camadas (o que o models.json dizia)
MIN_LAYERS = 7  # as camadas de palha (peças Palha_<cor>, uma cor por camada) do Quiosque: eram 4
CLEAR = 1.0  # folga mínima (studs) do pé de cada peça nova até pista, porta, parede, polícia, detalhe de parede, poça e bola de mato
# a Hitbox que a placa e o poste levam: só o poste (um cilindro redondo de até 0,9 de diâmetro)
HITBOX = {"Ossada": 0, "PlacaVelha": 1, "PosteTorto": 1, "DiscoNascer": 0}


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("deserto"))


def _config_models():
    text = open(os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
    return dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", text, re.S).group(1), re.M))


def _found(ws, names=MODELS):
    """Os Models âncora desta tarefa: [(Model, modelo)]."""
    return [(m, _attrs(m)["Model3D"]) for m in _walk(ws) if m.get("class") == "Model" and _attrs(m).get("Model3D") in names]


# ---------------------------------------------------------------------------------------------------- os modelos

def test_task4_models_stats():
    """models.json: os 4 modelos (DesertoPraca.py), cada um com a Pivot no pé, até 600 triângulos, peças <Rótulo>_<RRGGBB>[_<Material>], o
    pé no chão e a ID no Config.Models; o disco tem o tamanho da placa de hoje (10 de diâmetro)."""
    stats, ids = rows(), _config_models()
    for name in MODELS:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py DesertoPraca)"
        assert row.get("script") == "DesertoPraca.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == MODEL_TRIS and row["triangles"] <= MODEL_TRIS, (name, row["limit"], row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 2 and all(len(p.split("_")) in (2, 3) for p in painted), (name, painted)
        assert abs(row["min"][1]) <= 0.1 + 1e-9, f"{name}: o pé em y = {row['min'][1]}"
        assert int(ids.get(name, 0)) > 0, f"{name}: envie o modelo (roblox_assets.py --kind model) e ponha a ID no Config.Models"
    disc = stats["DiscoNascer"]
    assert abs(disc["size"][0] - acabamento.SPAWN_SIZE) < 0.1 and abs(disc["size"][2] - acabamento.SPAWN_SIZE) < 0.1, disc["size"]
    assert any(p.startswith("Estrela") for p in disc["parts"]), "o disco leva a estrela do jogo em relevo"
    assert disc["max"][1] - acabamento.DISC_Y0 < 0.6, "o relevo da estrela é baixo (o disco não vira degrau)"


def test_task4_models_are_rounded():
    """No estilo dos bichinhos: sombra lisa até lp.ORGANIC_ANGLE e nenhuma aresta entre duas faces que vire mais que isso (nada de
    quina viva), e nenhum modelo passa de 600 triângulos."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import DesertoPraca
    import lowpoly as lp

    built = {m.name: m for m in DesertoPraca.build()}
    assert set(built) == set(MODELS), sorted(built)
    sharp = []
    for name, m in built.items():
        assert m.sharp == lp.ORGANIC_ANGLE, f"{name}: sombra lisa até {math.degrees(m.sharp):.0f} graus"
        assert m.stats()["triangles"] <= MODEL_TRIS, name
        for g in m.groups.values():
            if g.get("exact"):
                continue  # a Pivot
            bm = g["bm"].copy()
            bm.normal_update()
            n = sum(1 for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > lp.ORGANIC_ANGLE + 1e-3)
            bm.free()
            if n:
                sharp.append((name, g["label"], n))
    assert sharp == [], f"quinas vivas: {sharp}"


def test_quiosque_thatch_has_layers():
    """O sapê do Quiosque (FachadaQuiosque, enviada de novo no mesmo id) tem pelo menos 3 camadas de palha, peças Palha_<cor>: a conta
    é uma peça por camada (cada fileira de sapê num tom), e a conta de triângulos fica enxuta (até 200 a mais que antes)."""
    row = rows()["FachadaQuiosque"]
    layers = [p for p in row["parts"] if p.startswith("Palha_")]
    assert len(layers) >= MIN_LAYERS, layers
    assert len(layers) >= 3
    assert row["triangles"] <= QUIOSQUE_TRIS_BEFORE + 200, row["triangles"]
    assert row["triangles"] <= row["limit"]
    assert int(_config_models().get("FachadaQuiosque", 0)) == 87193667680333, "o Quiosque é enviado de novo no MESMO id"


# ---------------------------------------------------------------------------------------------------- o Deserto

def test_desert_gets_details(mapa):
    """A zona 3 (o Deserto) ganha pelo menos 12 peças novas, das três famílias, cada uma uma âncora com a versão em blocos por baixo
    (e a Hitbox só no poste da placa e do poste de luz); nenhuma fora da zona."""
    x0, zl = common.MAP["AvenueStartX"] + 2 * common.MAP["ZoneLength"], common.MAP["ZoneLength"]
    found = [(m, n) for m, n in _found(mapa, DESERT)]
    assert len(found) >= 12, len(found)
    for name in DESERT:
        assert sum(1 for _, n in found if n == name) >= 4, name
    ids = _config_models()
    for m, name in found:
        kids = [c for c in m.findall("Item") if c.get("class") in PART_CLASSES]
        kinds = [_name(c) for c in kids]
        assert "Anchor" in kinds and len(kinds) >= 3, (name, kinds)
        assert sum(1 for k in kinds if k == "Hitbox") == HITBOX[name], (name, kinds)
        assert name in ids
        x, _, z = _pos(_kids(m)["Anchor"])
        assert x0 <= x <= x0 + zl and abs(z) <= acabamento.Z_MAX, (name, x, z)
        assert _name(m) == acabamento.DESERT[name]["label"]


def _foot(item):
    return [(c[0], c[2]) for c in _corners(item)]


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


def _overlap(a, b, gap=0.0):
    """Se os dois polígonos convexos (x, z) se cruzam, com `gap` de folga (eixos separadores)."""
    for poly in (_hull(a), _hull(b)):
        for k in range(len(poly)):
            (x0, z0), (x1, z1) = poly[k], poly[(k + 1) % len(poly)]
            nx, nz = z0 - z1, x1 - x0
            n = math.hypot(nx, nz) or 1.0
            pa = [(x * nx + z * nz) / n for x, z in a]
            pb = [(x * nx + z * nz) / n for x, z in b]
            if max(pa) + gap < min(pb) or max(pb) + gap < min(pa):
                return False
    return True


def _model_foot(m, row):
    """O pé de uma âncora: o retângulo (x, z) da caixa do models.json, na escala e no giro dela."""
    attrs = _attrs(m)
    sc = attrs.get("Model3DScale", 1.0)
    sx, sz = (sc[0], sc[2]) if isinstance(sc, tuple) else (sc, sc)
    ax, ay, az = _pos(_kids(m)["Anchor"])
    cf = _prop(_kids(m)["Anchor"], "CFrame")
    r00, r02 = float(cf.find("R00").text), float(cf.find("R02").text)
    return [(ax + mx * sx * r00 + mz * sz * r02, az - mx * sx * r02 + mz * sz * r00)
            for mx in (row["min"][0], row["max"][0]) for mz in (row["min"][2], row["max"][2])]


def test_props_task4_keep_lanes_clear(mapa):
    """Nada engancha: o pé de cada peça do Deserto (a caixa do models.json, na escala e no giro da âncora) fica a pelo menos 1 stud de
    uma pista de pedestre (Map.Walkways), da avenida e das calçadas (faixas de pedestre e bueiros inclusive), de uma porta, da parede
    de uma loja, de um detalhe de parede (Task 1), do posto de polícia e da viatura (Workspace.Police), de uma poça de lava e de uma
    bola de mato (Task 3), de outra âncora e de uma peça em blocos baixa e visível; só a Hitbox do poste (placa e poste de luz)
    colide, redonda e pequena; e a ossada, o disco e o resto em blocos nunca colidem."""
    stats = rows()
    pieces = _found(mapa, DESERT)
    assert pieces
    kids = _kids(mapa)
    mp = kids["Map"]
    mine = {id(m) for m, _ in pieces}
    obstacles = []
    for lane in _kids(_kids(mp)["Walkways"]).values():
        obstacles.append(("pista de pedestre", _foot(lane)))
    road = common.MAP["AvenueWidth"] / 2 + 5.0
    obstacles.append(("avenida", [(common.MAP["AvenueStartX"] - 8, -road), (1700, -road), (1700, road), (common.MAP["AvenueStartX"] - 8, road)]))
    for sid, shop in _kids(kids["Shops"]).items():
        cx, cz, w, d = shops_mod.footprint(sid)
        obstacles.append(("parede de loja", [(cx + a * w / 2, cz + b * d / 2) for a in (-1, 1) for b in (-1, 1)]))
        for p in _walk(_kids(shop).get("WallDetails", shop)):
            if p.get("class") in PART_CLASSES:
                obstacles.append(("detalhe de parede", _foot(p)))
        for p in _walk(shop):
            if p.get("class") in PART_CLASSES and "Door" in _name(p):
                obstacles.append(("porta", _foot(p)))
    for item in _kids(kids["Police"]).values():
        obstacles += [("polícia", _foot(p)) for p in _walk(item) if p.get("class") in PART_CLASSES]
    for m in _walk(mp):  # as outras âncoras (poças de lava e bolas de mato inclusive) e as peças em blocos baixas e visíveis
        if m.get("class") == "Model" and "Model3D" in _attrs(m) and id(m) not in mine and "Anchor" in _kids(m):
            if _attrs(m)["Model3D"] in stats:
                obstacles.append(("âncora " + _attrs(m)["Model3D"], _model_foot(m, stats[_attrs(m)["Model3D"]])))
    own = {id(p) for m, _ in pieces for p in _walk(m)}
    for p in _walk(mp):
        if p.get("class") not in PART_CLASSES or id(p) in own or _name(p) in ("Anchor", "FallbackGround", "Spawn"):
            continue
        pts = _corners(p)
        sizes = [max(q[i] for q in pts) - min(q[i] for q in pts) for i in range(3)]
        invisible = _prop(p, "Transparency") is not None and float(_prop(p, "Transparency").text) >= 1
        if sizes[0] > 150 or sizes[2] > 150 or min(q[1] for q in pts) > 3.0 or (invisible and _name(p) != "Hitbox"):
            continue
        obstacles.append((_name(p), _foot(p)))
    for p in _walk(mp):
        if p.get("class") in PART_CLASSES and _name(p) in ("Zebra", "Manhole", "Door", "DoorFrame", "Crosswalk"):
            obstacles.append((_name(p), _foot(p)))
    bad = []
    for m, name in pieces:
        foot = _model_foot(m, stats[name])
        for what, poly in obstacles:
            if _overlap(foot, poly, CLEAR):
                bad.append((name, round(foot[0][0]), round(foot[0][1]), what))
        for p in _walk(m):
            if p.get("class") not in PART_CLASSES or _name(p) == "Anchor":
                continue
            if _name(p) == "Hitbox":
                assert HITBOX[name] == 1, f"{name} não devia ter Hitbox"
                size = _prop(p, "size")
                sizes = sorted(float(size.find(c).text) for c in "XYZ")
                assert _flag(p, "CanCollide") and not _flag(p, "CanTouch"), name
                assert sizes[0] <= 0.9 * _attrs(m).get("Model3DScale", 1.0) + 1e-6 and sizes[1] <= 0.9 * _attrs(m).get("Model3DScale", 1.0) + 1e-6, (name, sizes)
            else:
                # (sem a propriedade, o Roblox põe true: o teste cobra o false escrito)
                assert not _flag(p, "CanCollide"), (name, _name(p))
                assert not _flag(p, "CanQuery") and not _flag(p, "CanTouch"), (name, _name(p))
    assert bad == [], bad[:12]


def test_desert_details_vary(mapa):
    """Nada de cópia lado a lado: as ossadas e as placas saem em giros e tamanhos diferentes, as placas em tons diferentes."""
    def look(m):
        attrs = _attrs(m)
        cf = _prop(_kids(m)["Anchor"], "CFrame")
        ry = round(math.degrees(math.atan2(float(cf.find("R02").text), float(cf.find("R00").text))) / 5)
        return ry, attrs.get("Model3DScale", 1.0), tuple(sorted((k, tuple(v)) for k, v in attrs.items() if k.startswith("Color_")))

    found = _found(mapa, DESERT)
    for name in DESERT:
        looks = [look(m) for m, n in found if n == name]
        assert len(set(looks)) >= len(looks) - 1, (name, len(set(looks)), len(looks))
        assert len({s for _, s, _ in looks}) >= 3, name
    assert len({c for m, n in found if n == "PlacaVelha" for c in [tuple(_attrs(m)["Color_Tabua"])]}) >= 3


# ---------------------------------------------------------------------------------------------------- o disco de nascer

def test_spawn_disc_replaces_the_plate(mapa):
    """O ponto de nascer da praça é a âncora DiscoNascer, no mesmo lugar e do mesmo tamanho da placa de hoje (10 x 10 em (0, 28)), com a
    versão em blocos por baixo; nada dela colide (nem toque nem consulta), e o Spawn (a SpawnLocation que põe o jogador ali) continua
    no mesmo lugar e do mesmo tamanho, invisível e sem colisão."""
    mp = _kids(_kids(mapa)["Map"])
    spawn = mp["Spawn"]
    assert spawn.get("class") == "SpawnLocation"
    assert _pos(spawn) == pytest.approx((0.0, 0.21, 28.0))
    size = _prop(spawn, "size")
    assert tuple(float(size.find(c).text) for c in "XYZ") == pytest.approx((10.0, 0.3, 10.0))
    assert not _flag(spawn, "CanCollide") and float(_prop(spawn, "Transparency").text) == 1.0  # (o padrão do Roblox é colidir)
    discs = [m for m, n in _found(mapa, ("DiscoNascer",))]
    assert len(discs) == 1
    disc = discs[0]
    ax, ay, az = _pos(_kids(disc)["Anchor"])
    assert (ax, az) == pytest.approx(acabamento.SPAWN_AT) and (ax, az) == pytest.approx(_pos(spawn)[::2])
    assert ay == pytest.approx(acabamento.DISC_Y0)
    parts = [p for p in disc.findall("Item") if p.get("class") in PART_CLASSES]
    names = [_name(p) for p in parts]
    assert "Anchor" in names and "Disc" in names and "Star" in names, names
    assert "Hitbox" not in names
    for p in parts:
        # (sem a propriedade, o Roblox põe true: o teste cobra o false escrito nas três)
        assert not _flag(p, "CanCollide") and not _flag(p, "CanTouch") and not _flag(p, "CanQuery"), _name(p)
    top = max(c[1] for p in parts if _name(p) in ("Disc", "Star") for c in _corners(p))
    assert top <= acabamento.DISC_Y0 + 0.6, top  # o relevo é baixo: nenhum degrau
    # a praça: nenhuma outra peça (Hitbox, tronco, banco) em cima do disco
    for p in _walk(_kids(mapa)["Map"]):
        if p.get("class") in PART_CLASSES and _name(p) == "Hitbox":
            hx, _, hz = _pos(p)
            assert math.hypot(hx - ax, hz - az) > 6.0, (hx, hz)


def test_spawn_disc_sits_on_the_floor(mapa):
    """Revisão final da parte E: o disco não colide, então quem nasce fica no piso da praça (o topo do PlazaInner, 0,25), e os pés
    afundavam 0,31 no disco (o topo do modelo ficava em 0,56). Agora o mármore aparece logo acima do piso (pelo menos 0,04, para não
    cintilar com ele) e o topo do disco, com a estrela, fica no máximo 0,15 acima do piso: os pés não somem nele. Vale para o modelo
    (o topo do models.json) e para a versão em blocos."""
    floor = None
    sx, sz = acabamento.SPAWN_AT
    for p in _walk(_kids(mapa)["Map"]):  # o topo do piso sólido da praça embaixo do ponto de nascer
        if p.get("class") in PART_CLASSES and _name(p).startswith("Plaza") and _flag(p, "CanCollide", True):
            pts = _corners(p)
            radius = (max(c[0] for c in pts) - min(c[0] for c in pts)) / 2
            px, _, pz = _pos(p)
            if math.hypot(sx - px, sz - pz) <= radius:
                floor = max(floor or -1e9, max(c[1] for c in pts))
    assert floor == pytest.approx(0.25), floor
    row = rows()["DiscoNascer"]
    marble = row["part_centers"]  # (o mármore é a peça Disco_<cor>: a de baixo, do pé até a borda de cima)
    disco = next(n for n in row["parts"] if n.startswith("Disco_"))
    top = acabamento.DISC_Y0 + row["max"][1]
    assert top - floor <= 0.15, (top, floor)
    assert acabamento.DISC_Y0 + 2 * marble[disco][1] - floor >= 0.04, (acabamento.DISC_Y0, marble[disco], floor)
    disc = next(m for m, n in _found(mapa, ("DiscoNascer",)))
    blocks = [p for p in disc.findall("Item") if p.get("class") in PART_CLASSES and _name(p) in ("Disc", "Star")]
    assert max(c[1] for p in blocks for c in _corners(p)) - floor <= 0.15
    assert max(c[1] for p in blocks if _name(p) == "Disc" for c in _corners(p)) - floor >= 0.04


# ---------------------------------------------------------------------------------------------------- o orçamento

def _tris_by_view(found, stats):
    out = dict.fromkeys(range(9), 0)
    for _, name, (x, z) in found:
        for n, (cx, cz) in _zone_centres().items():
            if math.hypot(x - cx, z - cz) <= VIEW_RADIUS:
                out[n] += stats[name]["triangles"]
    return out


def desert_delta(ws):
    """O que esta tarefa pôs no orçamento do celular: (triângulos por vista, peças novas). As peças são as âncoras do Deserto e do
    disco (a Anchor, a Hitbox e os blocos; o Spawn e os blocos que já existiam não entram, e a placa de antes era uma peça só, que
    continua); os triângulos são os dos modelos novos mais o que o sapê em camadas pôs a mais na FachadaQuiosque (nas vistas que a
    enxergam). As Tasks 2 e 3 tiram isto do que o mapa tinha antes delas, para as contas delas seguirem as de antes desta."""
    stats = rows()
    found = [(m, n, (lambda p: (p[0], p[2]))(_pos(_kids(m)["Anchor"]))) for m, n in _found(ws)]
    tris = _tris_by_view(found, stats)
    thatch = stats["FachadaQuiosque"]["triangles"] - QUIOSQUE_TRIS_BEFORE
    for name, (x, _, z), _, _ in common.ANCHORS:
        if name == "FachadaQuiosque":
            for n, (cx, cz) in _zone_centres().items():
                if math.hypot(x - cx, z - cz) <= VIEW_RADIUS:
                    tris[n] += thatch
    parts = sum(1 for m, _ in _found(ws) for p in _walk(m) if p.get("class") in PART_CLASSES)
    return tris, parts


def test_desert_plaza_stays_inside_the_budget(mapa):
    """O que a tarefa pôs usa no máximo 50% do que sobrava de cada vista (600.000 triângulos menos BEFORE, o que o mapa tinha antes dela)
    e das peças (10.000 menos BEFORE_PARTS). (Os tetos de verdade, do mapa inteiro, são os do test_builder.)"""
    delta, parts = desert_delta(mapa)
    for n, base in BEFORE.items():
        assert delta[n] <= SHARE * (VIEW_CAP - base) + 1e-6, (n, delta[n], SHARE * (VIEW_CAP - base))
    assert parts <= SHARE * (PART_CAP - BEFORE_PARTS), (parts, SHARE * (PART_CAP - BEFORE_PARTS))
    assert delta[3] > 0 and delta[0] > 0  # o Deserto e a praça (o disco)


def test_task4_draws_nothing_from_the_map_seed():
    """A variedade do Deserto e do disco não mexe no RNG do mapa: a conta é o embaralhado fixo do lugar (enfeites.mix), os blocos levam
    cor exata e o espalhar não chama o RNG; o mapa sai igual duas vezes, e as famílias novas têm as âncoras no mesmo lugar."""
    import world

    def spots():
        common.reset()
        world.build_world({})
        return sorted((n, tuple(round(c, 3) for c in p), round(ry, 3), s if isinstance(s, float) else tuple(s))
                      for n, p, ry, s in common.ANCHORS if n in MODELS)

    state = common.RNG.getstate()
    acabamento._slots(445.0, "Ossada")
    acabamento._look("Ossada", 480.0, 90.0, 1)
    assert common.RNG.getstate() == state
    first, second = spots(), spots()
    assert first == second and len(first) >= 13, len(first)
    assert acabamento._look("PlacaVelha", 480.0, 90.0, 1) == acabamento._look("PlacaVelha", 480.0, 90.0, 1)
