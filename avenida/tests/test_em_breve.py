"""Parte E, Task 5: as zonas 6 a 8 ("Em breve") bonitas sem abrir.

A barreira do fim da zona 5 continua sólida de um muro ao outro (os policiais a usam de borda, e a PoliceRules.ZoneAt trata o que passa
da zona 5 como zona 0); na frente dela vem o portal (arco, letreiro NOVAS ZONAS com TextKey e lâmpadas), e as praças das zonas 6, 7 e 8
ganham canteiros, árvores, tufos, tocos, pedras, poças de lava e a cerca de obra, tudo com os modelos que o mapa já tem (builder/em_breve.py).
Nada para roubar lá: nenhuma loja, item, prompt nem polícia.

O orçamento do celular (600.000 triângulos por vista e 10.000 peças) sobrou pouco: esta é a última tarefa de conteúdo e usa no máximo 80%
do que sobrava de cada vista e das peças (test_em_breve_stays_inside_the_budget)."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import em_breve  # noqa: E402
import lawn  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_builder import (PART_CAP, PART_CLASSES, VIEW_CAP, VIEW_RADIUS, _attrs, _flag, _kids, _name, _pos, _prop, _size,  # noqa: E402
                          _walk, _workspace, _zone_centres)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
CONFIG = os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau")
STRINGS = os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "Strings.luau")
X0, ZL, BARRIER_X, EDGE = common.MAP["AvenueStartX"], common.MAP["ZoneLength"], common.MAP["AvenueStartX"] + 5 * common.MAP["ZoneLength"], 260
ZONES = (6, 7, 8)
# A parte do orçamento desta tarefa (regra E5 do ledger da parte E: .superpowers/sdd/2026-12-21-avenida-fase3-parteE-acabamento/progress.md):
# a última tarefa de conteúdo usa até 80% do que sobrava, antes dela, de cada vista (do centro de cada zona, como a conta era então) e das
# peças. O "antes" está congelado: os números que este teste tirava da conta viva quando a parte E fechou (aea68a5; no ledger, 9.538
# peças), então o que vier depois só precisa caber nos tetos de verdade (test_builder.test_swap_triangle_budget e test_part_budget).
SOON_SHARE = 0.80
BEFORE = {0: 555722, 1: 592690, 2: 423506, 3: 391080, 4: 403284, 5: 335686, 6: 219384, 7: 69976, 8: 44484}
BEFORE_PARTS = 9538
EMPTY_MAX = 0.30  # o chão sem nada (num raio de 20 studs) de cada praça, no máximo
SEE = 20.0
WALKWAY = 19.51  # o |z| das pistas dos pedestres das calçadas
HOLDERS = ("EmBreve", "EmBreveCerca", "SoonPortal")  # os Models que esta tarefa põe (praça, cerca de obra e portal)
MODELS = ("ArvoreAlta", "ArvoreFlorida", "TufoFlores", "Toco", "Canteiro", "Pedra1", "Pedra2", "Pedra3", "PocaLava", "Cavalete", "Cone",
          "ArcoEmBreve")
MODEL_TRIS = 600
TREES = ("ArvoreAlta", "ArvoreFlorida")


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    """O Workspace gerado e, do mesmo mapa (antes de qualquer outro teste gerar outro), o chão sem nada de cada praça (as peças em blocos
    e as âncoras do mapa pronto, pela mesma conta do gramado: lawn._Index) e as âncoras do mapa."""
    ws = _workspace(tmp_path_factory.mktemp("embreve"))
    index = lawn._Index()
    empty = {}
    for n in ZONES:
        x0 = X0 + (n - 1) * ZL
        total = free = 0
        for i in range(int((ZL - 12) // 4) + 1):
            for j in range(int((240 - 28) // 4) + 1):
                for side in (-1, 1):
                    x, z = x0 + 6 + 4 * i, side * (28 + 4 * j)
                    total += 1
                    free += not index.hit(x, z, SEE)
        empty[n] = free / total
    return ws, empty, list(common.ANCHORS)


def _map(ws):
    return _kids(ws)["Map"]


def soon_models(ws):
    """Os Models âncora que esta tarefa pôs: [(Model, modelo, (x, z))] (as peças da praça, a cerca de obra e o portal), e os nós todos."""
    holders = [h for h in _walk(_map(ws)) if h.get("class") == "Model" and _name(h) in HOLDERS]
    nodes = {id(n): n for h in holders for n in _walk(h)}
    models = []
    for h in holders:
        for m in _walk(h):
            if m.get("class") == "Model" and "Model3D" in _attrs(m):
                kids = _kids(m)
                ax, _, az = _pos(kids["Anchor"])
                models.append((m, _attrs(m)["Model3D"], (ax, az)))
    return models, nodes


def soon_delta(ws):
    """O que esta tarefa pôs no orçamento do celular: (triângulos por vista, peças novas). As peças são todas as dos Models desta tarefa (a
    Anchor, as Hitboxes e os blocos); os triângulos são os dos modelos de cada âncora nas vistas que as enxergam. As Tasks 2, 3 e 4 tiram
    isto do que o mapa tinha antes delas, para as contas delas seguirem as de antes desta."""
    stats = rows()
    models, nodes = soon_models(ws)
    tris = dict.fromkeys(range(9), 0)
    for _, name, (x, z) in models:
        for n, (cx, cz) in _zone_centres().items():
            if math.hypot(x - cx, z - cz) <= VIEW_RADIUS:
                tris[n] += stats[name]["triangles"]
    parts = sum(1 for n in nodes.values() if n.get("class") in PART_CLASSES)
    return tris, parts


def _config_models():
    text = open(CONFIG, encoding="utf-8").read()
    return dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", text, re.S).group(1), re.M))


# ---------------------------------------------------------------------------------------------------- a barreira

def test_barrier_still_blocks_zone_6(mapa):
    """A barreira continua fechando a avenida do mesmo jeito que antes: a mesma peça Barrier em x = BARRIER_X, sólida, 2 x 14 de altura
    e de um muro ao outro (520 de largura: a mesma dos muros EdgeN e EdgeS), e é a única peça sólida dela (o portal e a cerca não
    fecham nem abrem nada). A polícia segue usando-a de borda: só as zonas 1 a 5 funcionam, e a PoliceRules.ZoneAt trata o que passa
    da zona 5 como zona 0."""
    ws, _, _ = mapa
    kids = _kids(_map(ws))
    barrier = kids["Barrier"]
    bx, by, bz = _pos(barrier)
    assert (bx, by, bz) == (BARRIER_X, 7, 0) and bx == 1045, (bx, by, bz)
    assert _size(barrier) == (2, 14, 2 * EDGE), _size(barrier)
    assert _prop(barrier, "CanCollide") is None  # sólida (o padrão)
    edges = {n: _pos(kids[n]) for n in ("EdgeN", "EdgeS")}
    assert edges["EdgeN"][2] == -EDGE and edges["EdgeS"][2] == EDGE and bz == (edges["EdgeN"][2] + edges["EdgeS"][2]) / 2  # no meio dos muros
    assert bz - _size(barrier)[2] / 2 <= -EDGE and bz + _size(barrier)[2] / 2 >= EDGE  # de um muro ao outro, sem fresta
    config = open(CONFIG, encoding="utf-8").read()
    assert re.search(r"\bActiveZones = 5\b", config), "só as zonas 1 a 5 funcionam (a polícia usa a barreira de borda)"
    zone_at = open(os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "PoliceRules.luau"), encoding="utf-8").read()
    assert "if zone > MAP.ActiveZones then" in zone_at and "return 0" in zone_at


def test_nothing_new_blocks_the_avenue_or_the_lanes(mapa):
    """Nada novo atrapalha: das peças desta tarefa só a Hitbox do tronco das árvores colide (redonda, até 1,6 x a escala de diâmetro, sem
    toque); o portal não tem peça sólida e fica fora das pistas dos pedestres (os pilares a mais de 4 studs delas); e toda peça da praça
    fica a mais de 24 da avenida."""
    ws, _, _ = mapa
    models, nodes = soon_models(ws)
    assert models
    for node in nodes.values():
        if node.get("class") in PART_CLASSES and _flag(node, "CanCollide"):
            assert _name(node) == "Hitbox", (_name(node), _pos(node))
            assert _flag(node, "CanTouch", True) is False
    for m, name, (x, z) in models:
        kids = [_name(k) for k in m.findall("Item")]
        if name in TREES:
            assert kids.count("Hitbox") == 1, (name, kids)
        else:
            assert "Hitbox" not in kids, (name, kids)
        if name != "ArcoEmBreve":  # (o arco do portal: a âncora fica em z = 0 e os pilares, em 25)
            assert abs(z) >= 24.0, (name, x, z)
    portal = next(m for m in _walk(_map(ws)) if m.get("class") == "Model" and _name(m) == "SoonPortal")
    for p in _walk(portal):
        if p.get("class") in PART_CLASSES:
            assert not _flag(p, "CanCollide"), _name(p)
            if _name(p) == "PortalPillar":
                assert abs(abs(_pos(p)[2]) - WALKWAY) > 4.0, _pos(p)


# ---------------------------------------------------------------------------------------------------- o portal

def test_portal_model_stats():
    """models.json: o ArcoEmBreve (PortalEmBreve.py, o único modelo novo desta tarefa), com a Pivot no pé, até 600 triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>] (o arco, os pilares, os pés e as lâmpadas de neon de quatro cores), o pé no chão, os pilares em z = -25 e 25
    (o arco vai de um ao outro, como os ArcoZona) e a ID no Config.Models."""
    row = rows().get("ArcoEmBreve")
    assert row is not None, "ArcoEmBreve não está no models.json (rode o build_all.py PortalEmBreve)"
    assert row.get("script") == "PortalEmBreve.py"
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert row["limit"] == MODEL_TRIS and row["triangles"] <= MODEL_TRIS, (row["limit"], row["triangles"])
    painted = [p for p in row["parts"] if p != "Pivot"]
    assert all(len(p.split("_")) in (2, 3) for p in painted), painted
    assert len([p for p in painted if p.startswith("Luz") and p.endswith("_Neon")]) == 4, painted
    assert abs(row["min"][1]) <= 0.1 + 1e-9 and abs(row["min"][2] + 27.0) < 0.5 and abs(row["max"][2] - 27.0) < 0.5, (row["min"], row["max"])
    assert row["max"][1] > 28, row["max"]  # sobe acima da barreira (14) e do letreiro
    assert int(_config_models().get("ArcoEmBreve", 0)) > 0, "envie o modelo (roblox_assets.py --kind model) e ponha a ID no Config.Models"


def test_portal_model_is_rounded():
    """No estilo dos bichinhos: sombra lisa até lp.ORGANIC_ANGLE e nenhuma aresta entre duas faces que vire mais que isso (nada de quina
    viva), e até 600 triângulos."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import PortalEmBreve
    import lowpoly as lp

    built = {m.name: m for m in PortalEmBreve.build()}
    assert set(built) == {"ArcoEmBreve"}
    m = built["ArcoEmBreve"]
    assert m.sharp == lp.ORGANIC_ANGLE and m.stats()["triangles"] <= MODEL_TRIS
    sharp = []
    for g in m.groups.values():
        if g.get("exact"):
            continue
        bm = g["bm"].copy()
        bm.normal_update()
        n = sum(1 for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > lp.ORGANIC_ANGLE + 1e-3)
        bm.free()
        if n:
            sharp.append((g["label"], n))
    assert sharp == [], f"quinas vivas: {sharp}"


def test_portal_arch_sign_and_lights(mapa):
    """O portal: um Model SoonPortal na frente da barreira (do lado da zona 5, a até 6 dela, sem encostar na face), com o arco (a âncora
    do ArcoEmBreve: pilares altos nas calçadas e o arco, com as lâmpadas de Neon de mais de uma cor na versão em blocos) e o letreiro
    NOVAS ZONAS entre os pilares, virado para a zona 5, com o texto do jogo (TextKey SOON_PORTAL). A placa EM BREVE da barreira (TextKey
    SOON) fica onde estava."""
    ws, _, _ = mapa
    portal = [m for m in _walk(_map(ws)) if m.get("class") == "Model" and _name(m) == "SoonPortal"]
    assert len(portal) == 1
    arch = [m for m in portal[0].findall("Item") if _attrs(m).get("Model3D") == "ArcoEmBreve"]
    assert len(arch) == 1
    parts = [p for p in _walk(portal[0]) if p.get("class") in PART_CLASSES]
    by = {}
    for p in parts:
        by.setdefault(_name(p), []).append(p)
    ax, ay, az = _pos(_kids(arch[0])["Anchor"])
    assert BARRIER_X - 6 <= ax < BARRIER_X - 1.5 and az == 0, (ax, az)
    assert len(by["PortalPillar"]) == 2 and len(by["PortalFoot"]) == 2
    assert len(by["PortalArc"]) >= 5 and len(by["PortalBulb"]) >= 6
    colors = {_prop(b, "Color3uint8").text for b in by["PortalBulb"]}
    assert len(colors) >= 3, colors
    for p in by["PortalPillar"]:
        x, y, z = _pos(p)
        sx, sy, sz = _size(p)
        assert max(sx, sy, sz) >= 20 and x < BARRIER_X - 1.5 and BARRIER_X - x <= 6 and abs(abs(z) - 25.0) < 0.01, (x, y, z)
    sign = by["PortalSign"][0]
    sx, sy, sz = _pos(sign)
    assert sx < BARRIER_X - 1.5 and abs(sz) < 1 and sign in portal[0].findall("Item")  # fora da âncora: o texto não some com o Swaps
    labels = [i for i in _walk(sign) if i.get("class") == "TextLabel"]
    assert len(labels) == 1 and _attrs(labels[0]).get("TextKey") == "SOON_PORTAL"
    assert _prop(labels[0], "Text").text == "NOVAS ZONAS"
    old = [i for i in _walk(_map(ws)) if i.get("class") == "TextLabel" and _attrs(i).get("TextKey") == "SOON"]
    assert len(old) >= 3 and all(_prop(i, "Text").text == "EM BREVE" for i in old)
    assert len(parts) == em_breve.PORTAL_PARTS, len(parts)


def test_portal_sign_key_exists_in_pt_and_en():
    """A chave do letreiro existe em PT e em EN no Shared/Strings.luau (o WorldSigns troca o texto pelo idioma do jogador)."""
    text = open(STRINGS, encoding="utf-8").read()
    keys = re.findall(r'^\t\tSOON_PORTAL = "(.*?)",', text, re.M)
    assert keys == ["NOVAS ZONAS", "NEW ZONES"], keys
    assert text.index("SOON_PORTAL") < text.index("\n\ten = {") < text.rindex("SOON_PORTAL")  # um em pt, o outro em en


# ---------------------------------------------------------------------------------------------------- as praças

def test_plazas_are_mostly_filled(mapa):
    """Cada praça das zonas 6 a 8 tem no máximo 30% do chão sem nada num raio de 20 studs (uma grade de 4 x 4 de x = zona + 6 a zona + 194
    e |z| de 28 a 240; "nada" = nenhuma peça em blocos do mapa pronto nem âncora a menos de 20 studs: lawn._Index)."""
    _, empty, _ = mapa
    for n in ZONES:
        assert empty[n] <= EMPTY_MAX, (n, round(empty[n], 3))


def test_each_plaza_has_its_theme(mapa):
    """O que cada praça ganhou, no tema dela: o Centro Financeiro, canteiros e árvores (altas e floridas) e tufos; a Montanha Nevada,
    árvores de folha escura, tocos e pedras; o Vulcão, as poças de lava (a Task 3), pedras e tocos; e a cerca de obra (cavaletes e cones)
    na frente dos prédios em obra das três."""
    ws, _, _ = mapa
    models, _ = soon_models(ws)
    zone = lambda x: int((x - X0) // ZL) + 1  # noqa: E731
    count = {n: {} for n in ZONES}
    for _, name, (x, z) in models:
        if zone(x) in count:
            count[zone(x)][name] = count[zone(x)].get(name, 0) + 1
    assert sum(len(v) for v in count.values()) and set(count) == set(ZONES)
    c6, c7, c8 = count[6], count[7], count[8]
    assert c6.get("Canteiro", 0) >= 2 and c6.get("ArvoreAlta", 0) + c6.get("ArvoreFlorida", 0) >= 3, c6
    assert c6.get("ArvoreAlta", 0) >= 1 and c6.get("ArvoreFlorida", 0) >= 1 and c6.get("TufoFlores", 0) >= 1, c6
    assert c7.get("ArvoreAlta", 0) + c7.get("ArvoreFlorida", 0) >= 2 and c7.get("Toco", 0) >= 2, c7
    assert sum(c7.get(n, 0) for n in ("Pedra1", "Pedra2", "Pedra3")) >= 2, c7
    assert c8.get("PocaLava", 0) >= 5 and sum(c8.get(n, 0) for n in ("Pedra1", "Pedra2", "Pedra3")) >= 4, c8
    for n in ZONES:
        assert count[n].get("Cavalete", 0) >= 3 and count[n].get("Cone", 0) >= 2, (n, count[n])


def test_pieces_vary(mapa):
    """Contra o "tudo igual": nas peças da praça o tipo, o giro e a escala variam (6 ou mais giros de 45 graus, 6 ou mais escalas, mais de
    um tipo por zona) e dois vizinhos do mesmo modelo a até 12 studs não são cópia (mesmo giro e mesma escala)."""
    ws, _, _ = mapa
    models, _ = soon_models(ws)
    found = []
    for m, name, (x, z) in models:
        a = _prop(_kids(m)["Anchor"], "CFrame")
        ry = math.degrees(math.atan2(float(a.find("R02").text), float(a.find("R00").text)))
        scale = _attrs(m).get("Model3DScale", 1.0)
        scale = round(scale if isinstance(scale, float) else scale[0], 2)
        found.append((name, x, z, ry, scale))
    big = [f for f in found if f[0] not in ("Cavalete", "Cone")]
    assert len({int((f[3] % 360) // 45) for f in big}) >= 6
    assert len({round(f[4], 1) for f in big}) >= 6
    for n in ZONES:
        kinds = {f[0] for f in big if int((f[1] - X0) // ZL) + 1 == n}
        assert len(kinds) >= 3, (n, kinds)
    for i, a in enumerate(big):
        for b in big[i + 1:]:
            if a[0] == b[0] and math.hypot(a[1] - b[1], a[2] - b[2]) <= 12.0:
                assert not (abs((a[3] - b[3] + 180) % 360 - 180) < 15 and abs(a[4] - b[4]) < 0.05), (a, b)


def test_blocks_stay_under_every_model(mapa):
    """Sem o modelo nada some: cada peça (Model com Model3D) leva as peças em blocos por baixo (além da Anchor e da Hitbox, pelo menos uma
    visível), e o modelo dela existe no Config.Models (nenhum modelo novo nesta tarefa: só os que o mapa já tinha)."""
    ws, _, _ = mapa
    ids, stats = _config_models(), rows()
    models, _ = soon_models(ws)
    assert len(models) >= 80, len(models)
    for m, name, _ in models:
        assert name in MODELS, name
        assert int(ids.get(name, 0)) > 0 and name in stats, name
        visible = [k for k in m.findall("Item") if k.get("class") in PART_CLASSES and _name(k) not in ("Anchor", "Hitbox")]
        assert visible, (name, [_name(k) for k in m.findall("Item")])


def test_nothing_to_rob_in_zones_6_to_8(mapa):
    """Nada para roubar lá: nenhuma loja, item, prompt ou polícia nas zonas 6 a 8 (x a partir da barreira): nenhum ProximityPrompt nem
    ClickDetector depois da barreira (o prompt fica dentro de uma peça: a conta é pela posição da peça dele), nenhuma peça da pasta Shops
    nem da polícia passando da zona 5, e as peças novas são só os modelos de enfeite (MODELS)."""
    ws, _, anchors = mapa
    root = _kids(ws)

    def visit(node, here):
        if node.get("class") in PART_CLASSES:
            here = _pos(node)
        for c in node.findall("Item"):
            if c.get("class") in ("ProximityPrompt", "ClickDetector"):
                assert here is not None and here[0] < BARRIER_X, (_name(c), here)
            visit(c, here)

    visit(ws, None)
    for name in ("Shops", "Police"):
        for folder in root.values():
            if _name(folder) == name or _name(folder).startswith(name):
                for p in _walk(folder):
                    if p.get("class") in PART_CLASSES:
                        assert _pos(p)[0] < BARRIER_X, (name, _name(p), _pos(p))
    for name, (x, y, z), ry, scale in anchors:  # (as lojas e as portas são âncoras de antes da barreira)
        if x >= BARRIER_X:
            assert not name.startswith(("Fachada", "PortaLoja", "Cofre", "Caixa", "Viatura", "Guarda")), (name, x)
    models, _ = soon_models(ws)
    assert models and all(name in MODELS for _, name, _ in models)


# ---------------------------------------------------------------------------------------------------- o orçamento

def test_em_breve_stays_inside_the_budget(mapa):
    """A última tarefa de conteúdo usa no máximo 80% do que sobrava de cada vista (600.000 triângulos menos BEFORE, o que o mapa tinha
    antes dela) e das peças (10.000 menos BEFORE_PARTS), e fica dentro das cotas dela (em_breve.PARTS_CAP). (Os tetos de verdade, do
    mapa inteiro, são os do test_builder.)"""
    ws, _, _ = mapa
    delta, parts = soon_delta(ws)
    for n, base in BEFORE.items():
        assert delta[n] <= SOON_SHARE * (VIEW_CAP - base) + 1e-6, (n, delta[n], SOON_SHARE * (VIEW_CAP - base))
    assert parts <= SOON_SHARE * (PART_CAP - BEFORE_PARTS), (parts, SOON_SHARE * (PART_CAP - BEFORE_PARTS))
    assert parts <= em_breve.PARTS_CAP + 1e-6 and delta[6] > 0 and delta[8] > 0


def test_em_breve_costs_cover_the_models():
    """em_breve.TRIS são os triângulos com que as praças foram montadas (a cota TRIS_CAP conta com eles): nenhum é menos que o modelo de
    hoje (a revisão final da parte E deixou alguns modelos mais leves sem mexer nas praças, então a conta continua a favor do celular)."""
    stats = rows()
    real = {"ArvoreAlta": "ArvoreAlta", "ArvoreFlorida": "ArvoreFlorida", "Tufo": "TufoFlores", "Toco": "Toco", "Canteiro": "Canteiro",
            "Poca": "PocaLava", "Cavalete": "Cavalete", "Cone": "Cone"}
    assert set(em_breve.TRIS) == set(real) | {"Pedra"}, sorted(em_breve.TRIS)
    for key, name in real.items():
        assert em_breve.TRIS[key] >= stats[name]["triangles"], (key, em_breve.TRIS[key], stats[name]["triangles"])
    assert em_breve.TRIS["Pedra"] >= max(stats[f"Pedra{n}"]["triangles"] for n in (1, 2, 3))


def test_task5_draws_nothing_from_the_map_seed():
    """A praça e o portal não mexem no RNG do mapa: o tipo, o giro, o tamanho e as cores saem do embaralhado fixo do lugar (enfeites.mix) e
    os blocos levam cor exata; o mapa sai igual duas vezes e as mesmas peças saem nos mesmos lugares."""
    import world

    def spots():
        common.reset()
        world.build_world({})
        return sorted((n, tuple(round(c, 3) for c in p), round(ry, 3), s if isinstance(s, float) else tuple(s))
                      for n, p, ry, s in common.ANCHORS if p[0] >= BARRIER_X)

    state = common.RNG.getstate()
    em_breve._pick(6, 3, True)
    em_breve._look("ArvoreAlta", 6, 1100.0, 60.0)
    assert common.RNG.getstate() == state
    first, second = spots(), spots()
    assert first == second and len(first) >= 100, len(first)
    assert em_breve._look("Tufo", 7, 1300.0, -80.0) == em_breve._look("Tufo", 7, 1300.0, -80.0)


def test_lava_pool_blocks_match_the_anchor(mapa):
    """Sem o modelo, a poça em blocos fica onde o modelo ficaria: o retângulo aceso (Lava) tem o giro e o tamanho da âncora PocaLava
    (14 x 10 do modelo na escala de cada lado dela), não os de outra conta."""
    ws, _, _ = mapa
    stats = rows()["PocaLava"]
    pools = [m for m in _walk(_map(ws)) if m.get("class") == "Model" and _name(m) == "SoonPoca"]
    assert pools
    for m in pools:
        kids = _kids(m)
        cf = _prop(kids["Anchor"], "CFrame")
        ry = math.degrees(math.atan2(float(cf.find("R02").text), float(cf.find("R00").text)))
        sx, _, sz = _attrs(m)["Model3DScale"]
        lava = kids["Lava"]
        lcf = _prop(lava, "CFrame")
        lry = math.degrees(math.atan2(float(lcf.find("R02").text), float(lcf.find("R00").text)))
        size = _size(lava)
        assert abs((lry - ry + 180) % 360 - 180) < 0.05, (ry, lry)
        assert size[0] == pytest.approx(14 * sx, abs=1e-3) and size[2] == pytest.approx(10 * sz, abs=1e-3), (size, sx, sz)
        assert abs(stats["size"][0] - 14) < 1.5 and abs(stats["size"][2] - 10) < 1.5  # (o modelo tem mesmo 14 x 10)


def test_anchor_colors_name_the_model_parts(mapa):
    """Cada cor que uma âncora do mapa repinta (atributo Color_<Rótulo>) é de um rótulo que o modelo dela tem (o Swaps não acha a peça de
    um rótulo que não existe): a ArvoreFlorida das praças das zonas 6 a 8 levava Color_FolhaClara, que ela não tem."""
    ws, _, _ = mapa
    stats = rows()
    bad = set()
    for m in _walk(ws):
        attrs = _attrs(m)
        if m.get("class") == "Model" and "Model3D" in attrs:
            labels = {p.split("_")[0] for p in stats[attrs["Model3D"]]["parts"]}
            bad |= {(attrs["Model3D"], k, _name(m)) for k in attrs if k.startswith("Color_") and k[6:] not in labels}
    assert bad == set(), sorted(bad)
