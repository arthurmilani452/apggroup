"""Parte E, Task 3: os enfeites de bloco viram modelo do Blender (art/blender/Enfeites.py): a caixa de correio, a trave do campinho,
o balanço de pneu da árvore, a toalha de praia, a bola de mato, o telão de neon e a poça de lava. Cada enfeite de hoje vira uma
âncora de troca (Model3D) no mesmo lugar, com a versão em blocos por baixo (o que já havia, sem colisão) e, onde os blocos colidiam
(os 4 postes das traves), a Hitbox no lugar deles. Nada aqui sorteia: o lugar, a cor e o tamanho de cada enfeite são os de hoje, e
a variedade (giro, tamanho e cor do modelo) sai de uma conta fixa do lugar (builder/enfeites.py), sem tocar no RNG do mapa.

O orçamento do celular (600.000 triângulos por vista e 10.000 peças) sobrou pouco depois das Tasks 1 e 2, e as Tasks 4 e 5 também
precisam de lugar: esta tarefa usa no máximo 40% do que sobrava de cada vista e das peças (o test_props_stay_inside_the_budget)."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import decor  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_em_breve import soon_models  # noqa: E402
from test_builder import (PART_CAP, PART_CLASSES, VIEW_CAP, VIEW_RADIUS, _attrs, _corners, _flag, _kids, _name, _pos,  # noqa: E402
                          _prop, _walk, _workspace, _zone_centres)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
# os 7 modelos e quantas âncoras cada um tem hoje (o que o mapa já tinha em blocos): as 16 caixas de correio (7 nos terrenos das bases
# e 9 nas casinhas do Bairro), as 2 traves do campinho, o balanço de pneu da árvore, as 4 toalhas da praia, as 7 bolas de mato do
# Deserto, os 4 telões da Cidade Neon e as 6 poças de lava do Vulcão (as três lojas de 27/12, Pata Suja, Onda Braba e Osso Duro, entraram no
# lugar de três caixas de correio, uma toalha e uma bola de mato: builder/small_shops.py)
PROPS = {"CaixaCorreio": 16, "Trave": 2, "Balanco": 1, "ToalhaPraia": 4, "BolaMato": 7, "TelaoNeon": 4, "PocaLava": 6}
PROP_TRIS = 600
# o que a versão em blocos de cada âncora tem (nomes das peças) e quantas Hitboxes ela leva
BLOCKS = {
    "CaixaCorreio": ({"MailPost", "Mailbox", "MailFlag"}, 0),
    "Trave": ({"GoalPost", "GoalBar"}, 2),
    "Balanco": ({"Branch", "SwingRope", "TireSwing"}, 0),
    "ToalhaPraia": ({"Towel"}, 0),
    "BolaMato": ({"Tumbleweed"}, 0),
    "TelaoNeon": ({"ScreenFrame", "ScreenNeon", "Screen"}, 0),
    "PocaLava": ({"Lava"}, 0),
}
GROUND = ("ToalhaPraia", "BolaMato", "PocaLava")  # enfeite de chão: nada de colisão, nem Hitbox
# A parte do orçamento desta tarefa (regra E2 do ledger da parte E: .superpowers/sdd/2026-12-21-avenida-fase3-parteE-acabamento/progress.md):
# no máximo 40% do que sobrava, antes dela, de cada vista (do centro de cada zona, como a conta era então) e das peças. O "antes" está
# congelado: os números que este teste tirava da conta viva quando a parte E fechou (aea68a5; no ledger, zona 1 587.930 e 9.411 peças),
# então o que vier depois só precisa caber nos tetos de verdade (test_builder.test_swap_triangle_budget e test_part_budget).
PROPS_SHARE = 0.40
BEFORE = {0: 551870, 1: 587930, 2: 412458, 3: 380108, 4: 394292, 5: 334598, 6: 219384, 7: 68456, 8: 42660}
BEFORE_PARTS = 9411
CLEAR = 0.0  # os enfeites ficam onde estavam (a versão em blocos): o modelo não pode invadir uma pista


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("enfeites"))


def _props(ws):
    """Os Models âncora dos 7 modelos: [(Model, modelo)]."""
    mine = {id(m) for m, _, _ in soon_models(ws)[0]}  # (as poças de lava que a Task 5 pôs nas praças das zonas 6 a 8 são dela)
    return [(m, _attrs(m)["Model3D"]) for m in _walk(ws) if m.get("class") == "Model" and _attrs(m).get("Model3D") in PROPS and id(m) not in mine]


def _config_models():
    text = open(os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
    return dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", text, re.S).group(1), re.M))


# ---------------------------------------------------------------------------------------------------- os modelos

def test_prop_models_stats():
    """models.json: os 7 modelos (Enfeites.py), cada um com a Pivot no pé, até 600 triângulos, peças <Rótulo>_<RRGGBB>[_<Material>],
    o pé em y = 0 e a ID no Config.Models."""
    stats, ids = rows(), _config_models()
    for name in PROPS:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Enfeites)"
        assert row.get("script") == "Enfeites.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == PROP_TRIS and row["triangles"] <= PROP_TRIS, (name, row["limit"], row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 2 and all(len(p.split("_")) in (2, 3) for p in painted), (name, painted)
        sunk = 0.8 if name == "PocaLava" else 0.1  # as pedras da borda da poça ficam meio enterradas
        assert abs(row["min"][1]) <= sunk + 1e-9, f"{name}: o pé em y = {row['min'][1]}"
        assert int(ids.get(name, 0)) > 0, f"{name}: envie o modelo (roblox_assets.py --kind model) e ponha a ID no Config.Models"
    labels = {n: {p.split("_")[0] for p in stats[n]["parts"]} for n in PROPS}
    assert {"Caixa", "Bandeira"} <= labels["CaixaCorreio"]  # a cor de cada caixa e da bandeirinha
    assert {"Toalha", "Listra"} <= labels["ToalhaPraia"]
    assert "Lava" in labels["PocaLava"] and "Neon" in labels["TelaoNeon"]
    assert any(p.endswith("_Neon") for p in stats["PocaLava"]["parts"]), "a lava acesa é Neon"
    assert any(p.endswith("_Neon") for p in stats["TelaoNeon"]["parts"]), "a moldura do telão acende"


def test_prop_models_are_rounded():
    """No estilo dos bichinhos: sombra lisa até lp.ORGANIC_ANGLE e nenhuma aresta entre duas faces que vire mais que isso (nada de
    quina viva), e nenhum modelo passa de 600 triângulos."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Enfeites
    import lowpoly as lp

    built = {m.name: m for m in Enfeites.build()}
    assert set(built) == set(PROPS), sorted(built)
    sharp = []
    for name, m in built.items():
        assert m.sharp == lp.ORGANIC_ANGLE, f"{name}: sombra lisa até {math.degrees(m.sharp):.0f} graus"
        assert m.stats()["triangles"] <= PROP_TRIS, name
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


# ---------------------------------------------------------------------------------------------------- as âncoras

def test_props_are_anchors_with_blocks_underneath(mapa):
    """Cada enfeite de bloco de hoje vira uma âncora (Model com Model3D e a peça fantasma Anchor) com a versão em blocos dentro, e
    são tantas quantas havia: 16 caixas de correio (duas casinhas deram lugar à Padaria e três à Pata Suja), 2 traves, 1 balanço, 4 toalhas (uma
    deu lugar à Onda Braba), 7 bolas de mato (duas deram lugar ao trem e uma à Osso Duro), 4 telões e 6 poças."""
    found = _props(mapa)
    ids = _config_models()
    got = {n: [m for m, k in found if k == n] for n in PROPS}
    assert {n: len(v) for n, v in got.items()} == PROPS, {n: len(v) for n, v in got.items()}
    for name, models in got.items():
        names, hitboxes = BLOCKS[name]
        for m in models:
            kids = [c for c in m.findall("Item") if c.get("class") in PART_CLASSES]
            kinds = {_name(c) for c in kids}
            assert "Anchor" in kinds, (name, kinds)
            assert names <= kinds, (name, kinds)
            assert sum(1 for c in kids if _name(c) == "Hitbox") == hitboxes, (name, kinds)
            assert name in ids, name
    # a Screen do telão leva o SurfaceGui das imagens (o WorldLife troca elas): continua na peça em blocos
    for m in got["TelaoNeon"]:
        screen = _kids(m)["Screen"]
        assert _attrs(screen).get("Screens"), "a Screen do telão perdeu o atributo Screens"
        assert screen.find("Item[@class='SurfaceGui']") is not None
    # as 7 bolas de mato (2 bolas cada) e as 2 traves (2 postes cada) mantêm as peças de antes
    assert sum(1 for m in got["BolaMato"] for c in m.findall("Item") if _name(c) == "Tumbleweed") == 14
    assert sum(1 for m in got["Trave"] for c in m.findall("Item") if _name(c) == "GoalPost") == 4


def test_props_keep_lanes_clear(mapa):
    """Nada engancha: a toalha, a poça e a bola de mato não colidem; nenhuma peça em blocos de nenhum enfeite colide (só as 4
    Hitboxes dos postes das traves, no lugar dos blocos que colidiam); a Hitbox não tem toque; e o pé de cada modelo (a caixa do
    models.json, na escala e no giro da âncora) não invade uma pista de pedestre (Map.Walkways), um caminho de base, a faixa de
    pedestre, o bueiro ou uma porta."""
    stats = rows()
    collide = []
    for m, name in _props(mapa):
        for p in _walk(m):
            if p.get("class") not in PART_CLASSES or _name(p) == "Anchor":
                continue
            if _name(p) == "Hitbox":
                assert name == "Trave", f"{name} não devia ter Hitbox"
                assert _flag(p, "CanCollide") and not _flag(p, "CanTouch"), name
                continue
            if _flag(p, "CanCollide"):  # (sem a propriedade, o Roblox põe true)
                collide.append((name, _name(p)))
        if name in GROUND:
            assert not any(_name(p) == "Hitbox" for p in _walk(m)), name
    assert collide == [], collide
    hits = [m for m, n in _props(mapa) if n == "Trave"]
    boxes = [_pos(p) for m in hits for p in m.findall("Item") if _name(p) == "Hitbox"]
    assert len(boxes) == 4 and all(abs(b[1] - (decor.FLOOR + 1.6)) < 0.01 for b in boxes), boxes  # os 4 postes de hoje

    mp = _kids(mapa)["Map"]
    obstacles = []
    for lane in _kids(_kids(mp)["Walkways"]).values():
        obstacles.append(("pista de pedestre", [(c[0], c[2]) for c in _corners(lane)]))
    R, pw, pd, r0 = common.MAP["PlotRadius"], common.MAP["PlotWidth"], common.MAP["PlotDepth"], common.MAP["PlazaRadius"]
    for ang in common.MAP["PlotAngles"]:
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)
        mid, ha, hb = (r0 + R - pd / 2) / 2, (R - pd / 2 - r0) / 2, 3.0
        obstacles.append(("caminho de base", [(mid * c + a * ha * c - b * hb * s, mid * s + a * ha * s + b * hb * c)
                                              for a in (-1, 1) for b in (-1, 1)]))
    for p in _walk(mp):
        if p.get("class") in PART_CLASSES and _name(p) in ("Zebra", "Manhole", "Door", "DoorFrame", "Crosswalk"):
            obstacles.append((_name(p), [(c[0], c[2]) for c in _corners(p)]))
    bad = []
    for m, name in _props(mapa):
        foot = _footprint(m, stats[name])
        for what, poly in obstacles:
            if _overlap(foot, poly, CLEAR):
                bad.append((name, round(foot[0][0]), round(foot[0][1]), what))
    assert bad == [], bad[:10]


def _footprint(m, row):
    """O pé de uma âncora: o retângulo (x, z) da caixa do models.json, na escala e no giro dela."""
    attrs = _attrs(m)
    sc = attrs.get("Model3DScale", 1.0)
    sx, sz = (sc[0], sc[2]) if isinstance(sc, tuple) else (sc, sc)
    ax, ay, az = _pos(_kids(m)["Anchor"])
    cf = _prop(_kids(m)["Anchor"], "CFrame")
    r00, r02 = float(cf.find("R00").text), float(cf.find("R02").text)
    return [(ax + mx * sx * r00 + mz * sz * r02, az - mx * sx * r02 + mz * sz * r00)
            for mx in (row["min"][0], row["max"][0]) for mz in (row["min"][2], row["max"][2])]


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


def test_props_vary(mapa):
    """A família que se repete não parece cópia, sem custo de triângulo: as toalhas, as caixas de correio e as bolas de mato saem em
    cores, giros e tamanhos diferentes (atributos Color_<Rótulo>, Model3DScale e o giro da âncora)."""
    def look(m):
        attrs = _attrs(m)
        cf = _prop(_kids(m)["Anchor"], "CFrame")
        ry = round(math.degrees(math.atan2(float(cf.find("R02").text), float(cf.find("R00").text))) / 4)
        paints = tuple(sorted((k, tuple(v)) for k, v in attrs.items() if k.startswith("Color_")))
        return ry, attrs.get("Model3DScale", 1.0), paints

    found = _props(mapa)
    for name, least in (("ToalhaPraia", 4), ("CaixaCorreio", 12), ("BolaMato", 7)):
        looks = [look(m) for m, n in found if n == name]
        assert len(set(looks)) >= least, (name, len(set(looks)), len(looks))
    towels = [look(m) for m, n in found if n == "ToalhaPraia"]
    assert len({p for _, _, p in towels}) >= 3, "as toalhas precisam de cores diferentes"  # 3 cores em 4 toalhas (a rosa saiu com o quiosque da Onda Braba)
    mail = [_attrs(m) for m, n in found if n == "CaixaCorreio"]
    assert len({tuple(a["Color_Caixa"]) for a in mail}) >= 4, "as caixas de correio precisam de cores diferentes"
    assert len({a.get("Model3DScale", 1.0) for a in mail}) >= 3, "as caixas de correio precisam de tamanhos diferentes"


def test_neon_screens_fit_their_frames(mapa):
    """O modelo do telão estica pelo tamanho da tela de cada prédio (a mesma escala em X e Y, 16:9 como a tela; a grossura fica):
    a moldura do modelo cobre a moldura em blocos de hoje, e a Screen (a tela com as imagens) fica de frente para a rua."""
    stats = rows()["TelaoNeon"]
    size = stats["size"]
    for m, name in _props(mapa):
        if name != "TelaoNeon":
            continue
        sc = _attrs(m).get("Model3DScale", (1.0, 1.0, 1.0))
        assert isinstance(sc, tuple) and abs(sc[0] - sc[1]) < 1e-6 and sc[2] == 1.0, sc
        frame = _kids(m)["ScreenFrame"]
        fx, fy, fz = (float(_prop(frame, "size").find(c).text) for c in "XYZ")
        assert abs(size[0] * sc[0] - fx) <= 0.08 * fx, (size, sc, fx)  # o modelo tem o tamanho da moldura em blocos
        assert abs(size[1] * sc[1] - fy) <= 0.12 * fy + 0.7, (size, sc, fy)  # (mais a faixa de neon embaixo)


# ---------------------------------------------------------------------------------------------------- o orçamento

def _tris_by_view(found, stats):
    out = dict.fromkeys(range(9), 0)
    for m, name in found:
        x, _, z = _pos(_kids(m)["Anchor"])
        for n, (cx, cz) in _zone_centres().items():
            if math.hypot(x - cx, z - cz) <= VIEW_RADIUS:
                out[n] += stats[name]["triangles"]
    return out


def props_delta(ws):
    """O que esta tarefa pôs no orçamento do celular: (triângulos por vista, do centro de cada zona, e peças novas = as Anchors e as
    Hitboxes)."""
    found = _props(ws)
    parts = sum(1 for m, _ in found for p in m.findall("Item") if p.get("class") in PART_CLASSES and _name(p) in ("Anchor", "Hitbox"))
    return _tris_by_view(found, rows()), parts


def test_props_stay_inside_the_budget(mapa):
    """O que a tarefa pôs usa no máximo 40% do que sobrava de cada vista (600.000 triângulos menos BEFORE, o que o mapa tinha antes dela)
    e das peças (10.000 menos BEFORE_PARTS). (Os tetos de verdade, do mapa inteiro, são os do test_builder.)"""
    delta, parts = props_delta(mapa)
    for n, base in BEFORE.items():
        assert delta[n] <= PROPS_SHARE * (VIEW_CAP - base) + 1e-6, (n, delta[n], PROPS_SHARE * (VIEW_CAP - base))
    assert parts <= PROPS_SHARE * (PART_CAP - BEFORE_PARTS), (parts, PROPS_SHARE * (PART_CAP - BEFORE_PARTS))
    assert any(v > 0 for v in delta.values())


def test_props_draw_nothing_from_the_map_seed(tmp_path):
    """A variedade dos enfeites não mexe no RNG do mapa: construir duas vezes dá o mesmo lugar, e o RNG termina no mesmo estado com
    ou sem os modelos (os enfeites só leem uma conta fixa do lugar)."""
    import enfeites

    for x, z in ((12.0, -34.5), (-180.9, 49.4), (503.6, -67.5)):
        assert enfeites.mix(x, z, 1) == enfeites.mix(x, z, 1)
        assert 0.0 <= enfeites.unit(x, z, 7) < 1.0
    assert enfeites.mix(1.0, 2.0, 1) != enfeites.mix(1.0, 2.0, 2)
    state = common.RNG.getstate()
    enfeites.unit(3.0, 4.0, 5)
    assert common.RNG.getstate() == state
