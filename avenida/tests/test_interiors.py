"""Interior das 5 lojas (fase 3, Tasks 9 e 18): o leiaute (avenida/builder/interiors.py), a versão em blocos e as Hitboxes
que o shops.py monta a partir dele, as vitrines que se veem da calçada, os lugares dos itens das vitrines (LootSpot, a
tabela interiors.LOOT e o módulo gerado Shared/LootSpots.luau) e os modelos Dentro<ShopId> do Blender
(avenida/art/blender/Interiores.py, out/models.json). O balcão, o piso, as paredes e o teto ficam no test_balcoes.py.

Task 18: o leiaute está em studs da loja de verdade (a da Task 16c: 88 x 72, ou 88 x 54 no Quiosque; paredes de 18), com os
três ambientes; a âncora do interior não tem escala. u em X a partir do centro da loja, d a partir da frente (a calçada)
para o fundo, y acima do topo do piso (FLOOR_TOP)."""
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
MODELS_JSON = os.path.join(BLENDER, "out", "models.json")
LOOT_LUAU = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "LootSpots.luau")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import build  # noqa: E402
import common  # noqa: E402
import interiors  # noqa: E402
import shops  # noqa: E402

CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ReplicatedStorage", "Shared", "Config.luau")

EPS = 1e-6
NEON = common.M["Neon"]
GLASS = common.M["Glass"]
CEILING = shops.H - 0.05  # o forro do teto do modelo da fachada (Task 17): nada do interior passa dele

# o conteúdo mínimo de cada loja (a tabela da Task 9, mais o que a Task 18 pede: chapas e cartazes de preço na
# Pastelaria, o carrinho de compras no Posto, o espelho e as almofadas de joia na Joalheria)
MIN_CONTENT = {
    "Pastelaria": {"VitrinePasteis": 1, "Fritadeira": 1, "Mesa": 3, "Banquinho": 6, "Cardapio": 1, "Chapa": 1,
                   "CartazPreco": 2},
    "Quiosque": {"Cocos": 1, "CadeiraSalvaVidas": 1, "Prancha": 3, "Boia": 1, "Isopor": 1},
    "Posto": {"Geladeira": 2, "PrateleiraSalgadinho": 2, "PilhaPneus": 1, "Barril": 2, "CarrinhoCompras": 1},
    "Eletronicos": {"PrateleiraTV": 3, "ExpositorCelulares": 1, "ExpositorVideogame": 1},
    "Joalheria": {"VitrineJoias": 2, "Coluna": 2, "TapeteVermelho": 1, "CofreGrande": 1, "Espelho": 1, "AlmofadaJoias": 1},
}
MIN_ITEMS = 25  # itens por loja, fora os pedestais dos itens das vitrines (Task 18)
WALL_DECOR = {"Quadro", "Relogio", "Cartaz"}  # enfeites de parede: quadros, relógio, cartazes
# os itens das vitrines de cada loja com a raridade de cada um: a lista fechada pelo dono em 17/12 (spec A.10; o modelo do
# Blender de cada um é "Item" + nome, Task 18b). Toda loja tem um item de cada raridade
SPEC_ITEMS = {
    "Pastelaria": {"Coxinha": "Comum", "PastelQueijo": "Comum", "PastelGigante": "Raro", "CaldoCana": "Epico",
                   "TachoOuro": "Lendario"},
    "Quiosque": {"Coco": "Comum", "Chinelo": "Comum", "Prancha": "Raro", "BoiaFlamingo": "Epico", "CocoDourado": "Lendario"},
    "Posto": {"Galao": "Comum", "Pneu": "Comum", "PneuCromado": "Raro", "MotorTurbo": "Epico", "GalaoDourado": "Lendario"},
    "Eletronicos": {"Fone": "Comum", "Celular": "Comum", "Videogame": "Raro", "NotebookGamer": "Epico",
                    "RoboOuro": "Lendario"},
    "Joalheria": {"AnelPrata": "Comum", "ColarPerolas": "Raro", "RelogioOuro": "Raro", "Coroa": "Epico", "Cetro": "Epico",
                  "DiamanteGigante": "Lendario"},
}
# os lugares de cada loja (Task 18b: a Pastelaria e o Quiosque ganham um pedestal, o do Épico)
SLOTS = dict(Pastelaria=5, Quiosque=5, Posto=5, Eletronicos=5, Joalheria=6)
# a cor do brilho de cada raridade (spec A.10): Comum verde, Raro azul, Épico roxo, Lendário dourado
RARITY_HUE = {"Comum": "green", "Raro": "blue", "Epico": "purple", "Lendario": "gold"}
# as peças de jogo de cada loja: ficam como estavam, fora da âncora do interior
GAMEPLAY = ("Register", "Counter", "Pendant", "GuardPosts", "BackDoor", "Alarm", "LootSpots", "LootItems")


def _walk(inst):
    yield inst
    for child in inst.children:
        yield from _walk(child)


@pytest.fixture(scope="module")
def built():
    """As 5 lojas montadas pelo gerador (o sorteio e os registros do gerador voltam como estavam) e as âncoras novas."""
    state, nb, na = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        models = {sid: shops.build_shop(sid) for sid in common.SHOPS}
        anchors = list(common.ANCHORS[na:])
    finally:
        common.RNG.setstate(state)
        del common.BOXES[nb:]
        del common.ANCHORS[na:]
    return models, anchors


def _extent(part):
    cf, size = part.props["CFrame"], part.props["Size"]
    half = (size.x / 2, size.y / 2, size.z / 2)
    lo, hi = [], []
    for a in range(3):
        ext = sum(abs(cf.r[3 * a + k]) * half[k] for k in range(3))
        lo.append(cf.p[a] - ext)
        hi.append(cf.p[a] + ext)
    return lo, hi


def _shop_box(sid, part):
    """(u0, u1, y0, y1, d0, d1) da peça, em coordenadas da loja."""
    s, xc = shops.SIDE[sid], shops.center_x(sid)
    lo, hi = _extent(part)
    d0, d1 = sorted((s * lo[2] - shops.EDGE, s * hi[2] - shops.EDGE))
    return lo[0] - xc, hi[0] - xc, lo[1] - shops.FLOOR_TOP, hi[1] - shops.FLOOR_TOP, d0, d1


def _foot(b):
    """A pegada no chão (u0, u1, d0, d1) de uma caixa (u0, u1, y0, y1, d0, d1)."""
    return b[0], b[1], b[4], b[5]


def _gap(a, b):
    """Distância entre dois retângulos (u0, u1, d0, d1); 0 se encostam ou se cruzam."""
    du = max(b[0] - a[1], a[0] - b[1], 0.0)
    dd = max(b[2] - a[3], a[2] - b[3], 0.0)
    return math.hypot(du, dd)


def _overlap(a, b):
    """Os dois retângulos (u0, u1, d0, d1) se cruzam de verdade (área > 0)."""
    return min(a[1], b[1]) - max(a[0], b[0]) > EPS and min(a[3], b[3]) - max(a[2], b[2]) > EPS


def _kid(inst, name):
    return next(c for c in inst.children if c.name == name)


def _shell(shop):
    """As filhas do Model Shell (a casca da loja, âncora da fachada da Task 17)."""
    return _kid(shop, "Shell").children


def _pedestal(it):
    return it["name"].startswith("Pedestal")


def _rooms(sid, shop):
    """{ambiente: (d0, d1)} da loja montada (a pasta Rooms da Task 16c)."""
    return {r.name: _shop_box(sid, r)[4:6] for r in _kid(shop, "Rooms").children}


# ---------------------------------------------------------------- o leiaute

def test_layout_minimum_content():
    """A tabela da Task 9 continua (com as mesas de 2 banquinhos, a cadeira do salva-vidas no lugar de sempre, o tapete sem
    colisão) e a Task 18 enche as lojas: pelo menos 25 itens fora os pedestais, com enfeites de parede, planta, caixas,
    neon pequeno e prateleira ou geladeira cheia em todas; o cardápio da Pastelaria fica na divisória, de frente para o
    salão."""
    assert set(interiors.LAYOUT) == set(common.SHOPS)
    for sid, wanted in MIN_CONTENT.items():
        names = [it["name"] for it in interiors.LAYOUT[sid]]
        for name, count in wanted.items():
            assert names.count(name) >= count, (sid, name, names.count(name))
        for it in interiors.LAYOUT[sid]:
            assert set(it) == {"name", "u", "d", "y", "size", "solid", "face"}, (sid, it)
            assert it["face"] in ("front", "back", "center"), (sid, it)
            assert len(it["size"]) == 3 and all(v > 0 for v in it["size"]), (sid, it)
        plain = [n for n in names if not n.startswith("Pedestal")]
        assert len(plain) >= MIN_ITEMS, (sid, len(plain))
        assert sum(n in WALL_DECOR for n in plain) >= 2, (sid, "enfeites de parede")
        for kind in ("Planta", "Caixas", "NeonPlaca"):
            assert kind in plain, (sid, kind)
        assert any(n == "Estante" or n.startswith(("Geladeira", "Prateleira")) for n in plain), (sid, "prateleira")
    pastelaria = interiors.LAYOUT["Pastelaria"]
    stools = [it for it in pastelaria if it["name"] == "Banquinho"]
    for mesa in (it for it in pastelaria if it["name"] == "Mesa"):  # cada mesa com 2 banquinhos
        near = [b for b in stools if math.hypot(b["u"] - mesa["u"], b["d"] - mesa["d"]) <= 6.5]
        assert len(near) == 2, mesa
    chair = next(it for it in interiors.LAYOUT["Quiosque"] if it["name"] == "CadeiraSalvaVidas")
    assert abs(chair["u"] + 12) <= 0.5 and abs(chair["d"] - 15) <= 0.5, chair  # no lugar da cadeira de blocos
    carpet = next(it for it in interiors.LAYOUT["Joalheria"] if it["name"] == "TapeteVermelho")
    assert carpet["solid"] is False
    menu = next(it for it in pastelaria if it["name"] == "Cardapio")
    front = shops.PARTITION_D["Pastelaria"] - shops.PARTITION_T / 2
    assert abs(interiors.box(menu)[5] - front) <= 0.1 and menu["solid"] is False  # na divisória, olhando o salão


def test_layout_inside_shop():
    """Cada item dentro das paredes da loja de verdade, do chão ao forro do teto (o teto do modelo da fachada)."""
    for sid, items in interiors.LAYOUT.items():
        (w, d), wall = shops.size(sid), shops.scale(sid)
        inner = w / 2 - wall
        for it in items:
            u0, u1, y0, y1, d0, d1 = interiors.box(it)
            assert max(-u0, u1) <= inner + EPS, (sid, it["name"], u0, u1)
            assert d0 >= wall - EPS and d1 <= d - wall + EPS, (sid, it["name"], d0, d1)
            assert y0 >= -EPS and y1 <= CEILING + EPS, (sid, it["name"], y0, y1)


def test_layout_items_do_not_overlap():
    """Duas caixas não se cruzam (os blocos de reserva não cintilam e os modelos não se atravessam)."""
    for sid, items in interiors.LAYOUT.items():
        for i, a in enumerate(items):
            ba = interiors.box(a)
            for b in items[i + 1:]:
                bb = interiors.box(b)
                cross = all(min(ba[k + 1], bb[k + 1]) - max(ba[k], bb[k]) > EPS for k in (0, 2, 4))
                assert not cross, (sid, a["name"], b["name"])


def _gameplay(sid, shop):
    """Caixas (em coordenadas da loja) das peças de jogo de uma loja montada."""
    out = {"Counter": _shop_box(sid, _kid(shop, "Counter")), "Register": _shop_box(sid, _kid(shop, "Register")),
           "BackWall": _shop_box(sid, _kid(_kid(shop, "Shell"), "BackWall")), "BackDoor": _shop_box(sid, _kid(shop, "BackDoor")),
           "Lintel": _shop_box(sid, _kid(_kid(shop, "Shell"), "Lintel"))}
    out["posts"] = [_shop_box(sid, p) for p in _kid(shop, "GuardPosts").children]
    lasers = next((c for c in shop.children if c.name == "Lasers"), None)
    out["lasers"] = [_shop_box(sid, p) for p in lasers.children] if lasers else []
    cams = next((c for c in shop.children if c.name == "Cameras"), None)
    out["cameras"] = [_shop_box(sid, p) for p in cams.children] if cams else []
    return out


def _spawn_point(g):
    """Onde nasce o reforço que entra pela porta dos fundos (Guards.backDoorSpot): bem em frente a ela, a Config.GuardAI.Extra.Step studs, reto para dentro."""
    door = g["BackDoor"]
    step = float(re.search(r"Extra = \{ Step = ([\d.]+),", open(CONFIG, encoding="utf-8").read()).group(1))
    return (door[0] + door[1]) / 2, (door[4] + door[5]) / 2 - step


def test_staff_door_is_on_the_back_wall(built):
    """A porta da sala das câmeras (interiors.STAFF_DOOR): encostada na face de dentro da parede do fundo, em frente à BackDoor e olhando para a loja; o reforço
    nasce no chão livre em frente a ela, de corpo inteiro fora da parede, e Deep studs para trás disso já está dentro da parede (some)."""
    models, _ = built
    deep = float(re.search(r"Extra = \{.*?Deep = ([\d.]+),", open(CONFIG, encoding="utf-8").read()).group(1))
    for sid in interiors.LAYOUT:
        shop = models[sid]
        home = next((c for c in shop.children if c.name == "PortaReforco"), None)
        assert (home is not None) == (sid in interiors.STAFF_DOOR["shops"]) == any(c.name == "Cameras" for c in shop.children), sid  # só quem tem câmera chama reforço
        if home is None:
            continue
        g = _gameplay(sid, shop)
        wall, (su, sd) = g["BackWall"][4], _spawn_point(g)
        at = _shop_box(sid, _kid(home, "Anchor"))
        assert abs((at[0] + at[1]) / 2 - su) < EPS and abs((at[4] + at[5]) / 2 - wall) < 0.05, (sid, at, su, wall)
        assert wall - sd > 1.6 and sd + deep - wall > 1.0, (sid, sd, wall)
        front = [_shop_box(sid, p) for p in home.children if p.name in ("Folha", "Fundo", "BatenteE", "BatenteD", "BatenteT")]
        assert len(front) == 5 and all(b[4] > wall - 1.0 and b[5] < wall + EPS for b in front), front
        # a folha aberta (108 graus) e o reforço não batem em nada que colide
        half = interiors.STAFF_DOOR["hinge"][0]
        for it in interiors.LAYOUT[sid]:
            if it["solid"]:
                assert not _overlap(_foot(interiors.box(it)), (su - half - 1.5, su + half + 1.5, wall - 2 * half - 0.3, wall)), it["name"]


def test_layout_keeps_gameplay_clear(built):
    """Nenhum item que colide: a menos de 1,5 do balcão e do caixa; a menos de 2 de um posto de segurança (nem do ponto
    onde nasce o reforço); em cima de um laser da Joalheria (faixa de 1 stud em volta de cada um); na frente da porta dos
    fundos (a largura dela, no mínimo 5, por 4 de fundo); no corredor de 6 de largura da porta até o balcão; na frente e
    atrás do vão da divisória (o vão e 1 stud de cada lado, 4 de fundo de cada lado). E nada (nem enfeite) onde as folhas
    da porta da frente abrem (Task 19: meia porta de cada lado, para dentro), fora o que é chato no chão (o tapete) ou fica
    acima da porta; nem nas câmeras dos Eletrônicos."""
    models, _ = built
    bad = []
    for sid in interiors.LAYOUT:
        g = _gameplay(sid, models[sid])
        wall = shops.scale(sid)
        counter, register = _foot(g["Counter"]), _foot(g["Register"])
        zones = [("posto", (pu - 2, pu + 2, pd - 2, pd + 2))
                 for pu, pd in (((p[0] + p[1]) / 2, (p[4] + p[5]) / 2) for p in g["posts"])]
        su, sd = _spawn_point(g)
        zones.append(("reforço", (su - 2, su + 2, sd - 2, sd + 2)))
        for lz in g["lasers"]:
            dm = (lz[4] + lz[5]) / 2
            zones.append(("laser", (lz[0], lz[1], dm - 1, dm + 1)))
        door, back = g["BackDoor"], g["BackWall"][4]
        dm, half = (door[0] + door[1]) / 2, max(5.0, door[1] - door[0]) / 2
        zones.append(("porta dos fundos", (dm - half, dm + half, back - 4, back)))
        zones.append(("corredor", (-3.0, 3.0, 0.0, counter[2])))
        mid = shops.PARTITION_D[sid]
        zones.append(("vão da divisória", (shops.PASSAGE[0] - 1, shops.PASSAGE[1] + 1, mid - 4.5, mid + 4.5)))
        assert counter[2] >= 12 - EPS  # o corredor vai pelo menos até d = 12
        swing = (-shops.DOOR - 0.5, shops.DOOR + 0.5, 0.0, wall + shops.DOOR + 0.5)
        for it in interiors.LAYOUT[sid]:
            b = interiors.box(it)
            f = _foot(b)
            if it["size"][1] > 0.2 and b[2] < g["Lintel"][2] and _overlap(f, swing):
                bad.append((sid, it["name"], "folhas da porta"))
            for cam in g["cameras"]:
                if all(min(b[k + 1], cam[k + 1]) - max(b[k], cam[k]) > -0.5 for k in (0, 2, 4)):
                    bad.append((sid, it["name"], "câmera"))
            if not it["solid"]:
                continue
            for label, ref in (("balcão", counter), ("caixa", register)):
                if _gap(f, ref) < 1.5 - EPS:
                    bad.append((sid, it["name"], label, round(_gap(f, ref), 3)))
            for label, z in zones:
                if _overlap(f, z):
                    bad.append((sid, it["name"], label))
    assert bad == [], bad
    assert len(_gameplay("Joalheria", models["Joalheria"])["lasers"]) == 4


def test_partition_clear_of_the_interior(built):
    """A divisória da sala dos fundos (Task 16c) não atravessa nenhum item do interior, nem os postos de segurança e os
    lasers: cada item fica inteiro num ambiente."""
    models, _ = built
    bad = []
    for sid, shop in models.items():
        g = _gameplay(sid, shop)
        walls = [_shop_box(sid, p) for p in _shell(shop) if p.name == "Partition"]
        assert len(walls) == 2, sid
        others = [(it["name"], interiors.box(it)) for it in interiors.LAYOUT[sid]]
        for p in g["posts"]:  # o segurança ocupa 2 studs em volta do posto
            pu, pd = (p[0] + p[1]) / 2, (p[4] + p[5]) / 2
            others.append(("posto", (pu - 2, pu + 2, p[2], p[3], pd - 2, pd + 2)))
        others += [("laser", lz) for lz in g["lasers"]]
        for w in walls:
            for name, b in others:
                if all(min(w[k + 1], b[k + 1]) - max(w[k], b[k]) > -0.05 for k in (0, 2, 4)):
                    bad.append((sid, name))
    assert bad == [], bad


def test_gameplay_objects_stay_out_of_the_interior(built):
    models, _ = built
    for sid, shop in models.items():
        names = {c.name for c in shop.children}
        assert set(GAMEPLAY) <= names, sid
        interior = _kid(shop, f"Dentro{sid}")
        inside = {p.name for p in _walk(interior)}
        assert not (inside & {*GAMEPLAY, "LootSpot", "LootItem", "Cameras", "Lasers", "Window0", "Window1"}), \
            (sid, inside & set(GAMEPLAY))
    assert "Cameras" in {c.name for c in models["Eletronicos"].children}
    assert "Lasers" in {c.name for c in models["Joalheria"].children}


# ---------------------------------------------------------------- a âncora, os blocos e as Hitboxes

def test_interior_anchor_per_shop(built):
    """A âncora Dentro<ShopId>, sem escala (Task 18: o modelo vem no tamanho da loja), com o vidro transparente, uma
    Hitbox do tamanho de cada item que colide e a versão em blocos de cada item dentro da caixa dele; nada da âncora
    colide, toca ou entra em consulta, fora as Hitboxes."""
    models, anchors = built
    for sid, shop in models.items():
        s, xc = shops.SIDE[sid], shops.center_x(sid)
        name = f"Dentro{sid}"
        holder = _kid(shop, name)
        assert holder.cls == "Model" and holder.attributes["Model3D"] == name, sid
        assert "Model3DScale" not in holder.attributes, sid
        assert holder.attributes.get("Alpha_Vidro") == interiors.GLASS_ALPHA["Vidro"], sid
        ghost = _kid(holder, "Anchor")
        cf = ghost.props["CFrame"]
        assert cf.p == pytest.approx((xc, shops.FLOOR_TOP, s * shops.EDGE)), sid
        assert cf.r[0] == pytest.approx(1.0 if s > 0 else -1.0, abs=1e-9), sid  # giro 0 (s = +1) ou 180 (s = -1)
        ry = 0 if s > 0 else 180
        assert (name, (xc, shops.FLOOR_TOP, s * shops.EDGE), ry, 1.0) in [(n, tuple(p), r, k) for n, p, r, k in anchors], sid
        hits = [c for c in holder.children if c.name == "Hitbox"]
        solid = [it for it in interiors.LAYOUT[sid] if it["solid"]]
        assert len(hits) == len(solid), (sid, len(hits), len(solid))
        boxes = [_shop_box(sid, h) for h in hits]
        for it in solid:
            want = interiors.box(it)
            assert any(all(abs(a - b) < 1e-6 for a, b in zip(want, got)) for got in boxes), (sid, it["name"], want)
        for p in _walk(holder):
            if "CFrame" not in p.props or p.name == "Anchor":
                continue
            if p.name == "Hitbox":
                assert p.props.get("CanCollide", True) is True and p.props["CanTouch"] is False, sid
                assert p.props.get("CanQuery", True) is True and p.props["Transparency"] == 1, sid
            else:
                assert p.props.get("CanCollide") is False, (sid, p.name)
                assert p.props.get("CanTouch") is False and p.props.get("CanQuery") is False, (sid, p.name)
        for it in interiors.LAYOUT[sid]:
            blocks = [p for p in holder.children if p.name.startswith(it["name"]) and "CFrame" in p.props]
            want = interiors.box(it)
            inside = [b for b in blocks if all(want[2 * k] - EPS <= _shop_box(sid, b)[2 * k] and
                                               _shop_box(sid, b)[2 * k + 1] <= want[2 * k + 1] + EPS for k in range(3))]
            assert inside, (sid, it["name"])


def test_interior_hitboxes_follow_the_model(built):
    """O modelo do Blender desenha cada item no frame da âncora (x = s·u, y, z = d); o Swaps põe o modelo com
    ScaleTo(Model3DScale, 1 sem o atributo) em volta da origem e PivotTo(Anchor.CFrame). Feita essa mesma conta com a
    caixa de cada item que colide, cai em cima de uma Hitbox do interior."""
    models, _ = built
    for sid, shop in models.items():
        s = shops.SIDE[sid]
        holder = _kid(shop, f"Dentro{sid}")
        k = holder.attributes.get("Model3DScale", 1)
        cf = _kid(holder, "Anchor").props["CFrame"]
        hits = [_extent(h) for h in holder.children if h.name == "Hitbox"]
        for it in interiors.LAYOUT[sid]:
            if not it["solid"]:
                continue
            u0, u1, y0, y1, d0, d1 = interiors.box(it)
            corners = [(s * u, y, d) for u in (u0, u1) for y in (y0, y1) for d in (d0, d1)]
            world = [[cf.p[a] + sum(cf.r[3 * a + j] * k * v[j] for j in range(3)) for a in range(3)] for v in corners]
            lo = [min(w[a] for w in world) for a in range(3)]
            hi = [max(w[a] for w in world) for a in range(3)]
            assert any(all(abs(h[0][a] - lo[a]) < 1e-6 and abs(h[1][a] - hi[a]) < 1e-6 for a in range(3)) for h in hits), \
                (sid, it["name"], lo, hi)


def _models_json():
    if not os.path.exists(MODELS_JSON):
        pytest.fail("out/models.json não existe (rode o build_all.py)")
    with open(MODELS_JSON, encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def test_interior_models_match_layout():
    """Em models.json, cada Dentro<ShopId>: peça Pivot, até 12.000 triângulos (Task 18), peças
    <Rótulo>_<RRGGBB>[_<Material>] com Neon (joias, telas, luzes e o anel de cada raridade, na cor dela), todo vidro com o
    rótulo Vidro (a âncora deixa transparente), e a caixa dentro das paredes da loja de verdade."""
    stats = _models_json()
    for sid in common.SHOPS:
        row = stats.get(f"Dentro{sid}")
        assert row is not None, f"Dentro{sid} não está no models.json (rode o build_all.py Interiores)"
        assert row.get("pivot") is True and "Pivot" in row["parts"], sid
        assert row["limit"] == 12000 and row["triangles"] <= 12000, (sid, row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 5 and all(len(p.split("_")) in (2, 3) for p in painted), (sid, painted)
        assert any(p.endswith("_Neon") for p in painted), sid
        glass = [p for p in painted if p.endswith("_Glass")]
        assert glass and all(p.startswith("Vidro_") for p in glass), (sid, glass)
        for rarity in {spot["rarity"] for spot in interiors.LOOT[sid]}:
            hexa = "".join(f"{c:02X}" for c in interiors.RARITY_COLOR[rarity])
            assert any(p.endswith(f"_{hexa}_Neon") for p in painted), (sid, rarity, hexa)
        (w, d), wall = shops.size(sid), shops.scale(sid)
        lo, hi = row["min"], row["max"]
        assert max(-lo[0], hi[0]) <= w / 2 - wall + EPS, (sid, lo, hi)
        assert lo[1] >= -0.05 - EPS and hi[1] <= CEILING + EPS, (sid, lo, hi)
        assert lo[2] >= -0.05 - EPS and hi[2] <= d - wall + EPS, (sid, lo, hi)  # a Pivot fica na frente do chão
        deepest = max(interiors.box(it)[5] for it in interiors.LAYOUT[sid])
        assert hi[2] >= deepest - 1, (sid, hi[2], deepest)  # o modelo chega aos itens do fundo


def test_rarity_colors():
    """As 4 raridades na ordem e com o brilho da spec (verde, azul, roxo, dourado)."""
    assert interiors.RARITIES == ("Comum", "Raro", "Epico", "Lendario")
    for rarity, hue in RARITY_HUE.items():
        r, g, b = interiors.RARITY_COLOR[rarity]
        top = max(r, g, b)
        if hue == "green":
            assert g == top and g - max(r, b) >= 60, rarity
        elif hue == "blue":
            assert b == top and b - max(r, g) >= 60, rarity
        elif hue == "purple":
            assert min(r, b) - g >= 60, rarity
        else:
            assert r >= 230 and 150 <= g <= 215 and b <= 90, rarity


# ---------------------------------------------------------------- os lugares dos itens das vitrines (LootSpot)

def test_loot_table():
    """Os lugares de cada loja (Slot 1 a N: 5, e 6 na Joalheria), um para cada item da lista fechada pelo dono (spec A.10),
    com a raridade dele: toda loja tem um item de cada raridade, o Lendário um só e no último lugar, na ordem das
    raridades. Cada lugar fica em cima de um pedestal da raridade dele (Pedestal<Raridade>, no meio do tampo), e cada
    pedestal tem o seu lugar."""
    assert set(interiors.LOOT) == set(common.SHOPS)
    for sid, spots in interiors.LOOT.items():
        assert len(spots) == SLOTS[sid], (sid, len(spots))
        assert [s["slot"] for s in spots] == list(range(1, len(spots) + 1)), sid
        for spot in spots:
            assert set(spot) == {"slot", "item", "rarity", "u", "d"}, spot
            assert spot["rarity"] in interiors.RARITIES, spot
        assert {s["item"]: s["rarity"] for s in spots} == SPEC_ITEMS[sid], sid
        assert len({s["item"] for s in spots}) == len(spots), sid  # cada item uma vez
        assert set(s["rarity"] for s in spots) == set(interiors.RARITIES), sid
        order = [interiors.RARITIES.index(s["rarity"]) for s in spots]
        assert order == sorted(order) and spots[-1]["rarity"] == "Lendario", sid
        assert [s["rarity"] for s in spots].count("Lendario") == 1, sid
        pedestals = [it for it in interiors.LAYOUT[sid] if _pedestal(it)]
        assert len(pedestals) == len(spots), sid
        for spot in spots:
            mine = [it for it in pedestals if (it["u"], it["d"]) == (spot["u"], spot["d"])]
            assert len(mine) == 1 and mine[0]["name"] == f"Pedestal{spot['rarity']}", (sid, spot)
            assert mine[0]["solid"] is True, (sid, spot)
            assert interiors.spot_top(spot) < mine[0]["size"][1] - 3, (sid, spot)  # o vidro passa 3 acima do tampo


def test_item_table():
    """Task 18b: interiors.ITEMS, a tabela única dos 26 itens das vitrines (o Itens.py desenha, o gerador monta a versão em
    blocos, os testes conferem): a loja e a raridade da lista do dono, a caixa do item (a versão em blocos, de pé no eixo
    do giro, ITEM_FLOAT acima do tampo) dentro da caixa de vidro do pedestal da raridade dele, com folga, e a cor."""
    want = {item: (sid, rarity) for sid, items in SPEC_ITEMS.items() for item, rarity in items.items()}
    assert len(want) == 26
    assert {k: (v["shop"], v["rarity"]) for k, v in interiors.ITEMS.items()} == want
    assert 0.2 <= interiors.ITEM_FLOAT <= 0.5  # acima do anel de luz do tampo (0,14), flutuando
    for name, spec in interiors.ITEMS.items():
        assert set(spec) == {"shop", "rarity", "size", "color", "material", "front"}, name
        w, h, d = spec["size"]
        cw, ch = interiors.pedestal_of(spec["rarity"])["case"]
        assert w <= cw - 0.3 + EPS and d <= cw - 0.3 + EPS, (name, spec["size"], cw)
        assert interiors.ITEM_FLOAT + h <= ch - 0.15 + EPS, (name, spec["size"], ch)
        assert min(w, h, d) >= 0.4 and max(w, h) >= 2.4, (name, "pequeno demais para ler de longe")
        assert len(spec["color"]) == 3 and all(0 <= c <= 255 for c in spec["color"]), name
        assert spec["material"] in ("SmoothPlastic", "Metal", "Neon", "Glass", "Fabric"), name
        assert spec["front"] is None or len(spec["front"]) == 3, name
    assert interiors.PEDESTAL["case"] == (3.8, 5.2) and interiors.PEDESTAL_LENDARIO["case"] == (4.4, 5.0)
    assert interiors.item_spin_attribute() == f"Item:{interiors.ITEM_RPM:g}" and 2 <= interiors.ITEM_RPM <= 10
    assert interiors.ITEM_SPIN == {"Item": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))}


def test_loot_item_anchors(built):
    """Task 18b: a pasta LootItems da loja (fora da âncora do interior) com um item em cada lugar: o Model LootItem, âncora
    do modelo "Item" + nome do item no ponto do LootSpot (o meio do tampo do pedestal), com o giro do interior (a frente do
    item olha a porta da loja), sem escala e sem Hitbox (quem colide é o pedestal); os atributos ShopId, Slot, Rarity e
    Item do lugar; o Spin ("Item:<rpm>", a Vida no mapa gira devagar) com o pivô no ponto e o eixo para cima (Pivot_Item,
    Axis_Item); a versão em blocos (Item) e a luz da vitrine (a peça fantasma ItemLight com a PointLight sem sombra, no alto
    da caixa, do lado da porta) dentro da caixa de vidro, sem colidir, tocar nem entrar em consulta."""
    models, anchors = built
    table = shops.loot_spots()
    listed = [(n, tuple(p), r, k) for n, p, r, k in anchors]
    for sid, shop in models.items():
        s = shops.SIDE[sid]
        items = _kid(shop, "LootItems").children
        mine = [row for row in table if row["ShopId"] == sid]
        assert len(items) == len(mine) == SLOTS[sid], sid
        for m, row in zip(sorted(items, key=lambda m: m.attributes["Slot"]), mine):
            name = "Item" + row["Item"]
            a = m.attributes
            assert m.cls == "Model" and m.name == "LootItem", (sid, m.name)
            assert a["Model3D"] == name and "Model3DScale" not in a, (sid, a)
            assert {k: a[k] for k in ("ShopId", "Slot", "Rarity", "Item")} == \
                {k: row[k] for k in ("ShopId", "Slot", "Rarity", "Item")}, (sid, a)
            assert a["Spin"] == interiors.item_spin_attribute(), (sid, a)
            point, axis = a["Pivot_Item"], a["Axis_Item"]
            assert (point.x, point.y, point.z) == (0.0, 0.0, 0.0) and (axis.x, axis.y, axis.z) == (0.0, 1.0, 0.0), sid
            ghost = _kid(m, "Anchor")
            cf = ghost.props["CFrame"]
            assert cf.p == pytest.approx(row["Position"]), (sid, row)
            assert cf.r[0] == pytest.approx(1.0 if s > 0 else -1.0, abs=1e-9), sid  # o giro do interior
            assert (name, tuple(row["Position"]), 0 if s > 0 else 180, 1.0) in listed, (sid, name)
            assert "Hitbox" not in {c.name for c in m.children}, sid
            parts = [c for c in m.children if "CFrame" in c.props and c.name != "Anchor"]
            assert sorted(c.name for c in parts) == ["Item", "ItemLight"], (sid, [c.name for c in parts])
            cw, ch = interiors.pedestal_of(row["Rarity"])["case"]
            x, y, z = row["Position"]
            lamp = _kid(m, "ItemLight")
            light = _kid(lamp, "Light")
            assert light.cls == "PointLight" and light.props["Shadows"] is False, sid
            assert light.props["Range"] == interiors.ITEM_LIGHT["range"], sid
            assert light.props["Brightness"] == interiors.ITEM_LIGHT["brightness"], sid
            assert lamp.props["Transparency"] == 1, sid
            ly, lz = interiors.item_light_at(row["Rarity"])
            assert lamp.props["CFrame"].p == pytest.approx((x, y + ly, z + s * lz)), sid  # o lado da porta é -s em z
            assert lz < 0, sid
            for b in parts:
                assert b.props.get("CanCollide") is False and b.props.get("CanTouch") is False, (sid, b.name)
                assert b.props.get("CanQuery") is False, (sid, b.name)
                lo, hi = _extent(b)
                assert lo[1] >= y + interiors.ITEM_FLOAT - EPS and hi[1] <= y + ch - 0.15 + EPS, (sid, b.name, lo, hi)
                for k, c in ((0, x), (2, z)):
                    assert lo[k] >= c - cw / 2 + 0.15 - EPS and hi[k] <= c + cw / 2 - 0.15 + EPS, (sid, b.name, k)


def test_loot_spots_where_they_belong(built):
    """O Lendário fica na sala dos fundos e os outros nas vitrines (DisplayArea); cada lugar a 6 studs ou mais do caixa
    (no chão), para o prompt do item não brigar com o do caixa."""
    models, _ = built
    for sid, spots in interiors.LOOT.items():
        rooms = _rooms(sid, models[sid])
        reg = _foot(_shop_box(sid, _kid(models[sid], "Register")))
        for spot in spots:
            d0, d1 = rooms["BackRoom" if spot["rarity"] == "Lendario" else "DisplayArea"]
            assert d0 <= spot["d"] <= d1, (sid, spot, d0, d1)
            assert _gap((spot["u"], spot["u"], spot["d"], spot["d"]), reg) >= 6, (sid, spot)


def test_loot_spot_parts(built):
    """Na loja, a pasta LootSpots com uma peça fantasma LootSpot por lugar (atributos ShopId, Slot, Rarity e Item), no
    ponto onde o item fica (o meio do tampo do pedestal, no mundo): o mesmo de shops.loot_spots(), que vira o módulo
    gerado."""
    models, _ = built
    table = shops.loot_spots()
    for sid, shop in models.items():
        parts = _kid(shop, "LootSpots").children
        mine = [row for row in table if row["ShopId"] == sid]
        assert len(parts) == len(mine) == len(interiors.LOOT[sid]), sid
        for p, row in zip(sorted(parts, key=lambda p: p.attributes["Slot"]), mine):
            assert p.name == "LootSpot", p.name
            assert p.attributes == {"ShopId": sid, "Slot": row["Slot"], "Rarity": row["Rarity"], "Item": row["Item"]}, sid
            assert p.props["CFrame"].p == pytest.approx(row["Position"]), (sid, row)
            assert p.props["Transparency"] == 1 and p.props["CanCollide"] is False, sid
            assert p.props["CanTouch"] is False and p.props["CanQuery"] is False and p.props.get("Anchored", True), sid
    for row, (sid, spot) in zip(table, ((sid, spot) for sid in common.SHOPS for spot in interiors.LOOT[sid])):
        s, xc = shops.SIDE[sid], shops.center_x(sid)
        want = (xc + spot["u"], shops.FLOOR_TOP + interiors.spot_top(spot), s * (shops.EDGE + spot["d"]))
        assert row["Position"] == pytest.approx(want), (sid, spot)


def _walkable(sid, shop, radius, step=0.5):
    """Os pontos (u, d) do chão aonde se chega andando da porta da frente, com folga `radius` em volta do corpo, entre
    as peças que colidem na altura do corpo (o mesmo andar do test_shop_rooms_are_reachable)."""
    solid = []
    for p in _walk(shop):
        if "CFrame" not in p.props or p.props.get("CanCollide", True) is False:
            continue
        b = _shop_box(sid, p)
        if b[3] <= 0.6 or b[2] >= 5.2:  # fora da altura do corpo
            continue
        solid.append(b)
    (w, depth), wall = shops.size(sid), shops.scale(sid)
    inner = w / 2 - wall
    nu, nd = int(2 * inner / step), int((depth - wall) / step)

    def free(i, j):
        u, d = -inner + (i + 0.5) * step, (j + 0.5) * step
        return all(u + radius <= b[0] or u - radius >= b[1] or d + radius <= b[4] or d - radius >= b[5] for b in solid) \
            and abs(u) + radius <= inner and wall + radius <= d

    cells = {(i, j) for i in range(nu) for j in range(nd) if free(i, j)}
    start = (nu // 2, int((wall + radius + 0.5) / step))
    assert start in cells, sid
    seen, todo = {start}, [start]
    while todo:
        i, j = todo.pop()
        for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if n in cells and n not in seen:
                seen.add(n)
                todo.append(n)
    return [(-inner + (i + 0.5) * step, (j + 0.5) * step) for i, j in seen]


def test_loot_spots_reachable(built):
    """Cada lugar de item se alcança a pé: entrando pela porta da frente (folga de 1,5 em volta do corpo do jogador), chega
    a até 6 studs dele, no chão (o meio do tablado do Lendário fica a 3,4 da borda; o prompt da parte D alcança isso)."""
    models, _ = built
    for sid, spots in interiors.LOOT.items():
        pts = _walkable(sid, models[sid], 1.5)
        for spot in spots:
            near = min(math.hypot(u - spot["u"], d - spot["d"]) for u, d in pts)
            assert near <= 6.0, (sid, spot, round(near, 2))


def test_loot_spots_module_matches_table():
    """O módulo Shared/LootSpots.luau (que a parte D lê) é o que o gerador escreve da tabela: rode o build.py."""
    with open(LOOT_LUAU, encoding="utf-8") as f:
        assert f.read() == interiors.loot_luau(shops.loot_spots())


def test_build_writes_the_loot_spots_module(tmp_path, monkeypatch):
    """O build.py (o lugar de verdade, sem out_path) escreve o LootSpots.luau da tabela antes de juntar os scripts, e o
    lugar leva o módulo em ReplicatedStorage.Shared. Montado em outro arquivo (o pytest), não mexe em src."""
    out = tmp_path / "LootSpots.luau"
    monkeypatch.setattr(build, "LOOT_SPOTS", str(out))
    build.build(str(tmp_path / "other.rbxlx"))
    assert not out.exists()
    monkeypatch.setattr(build, "OUT", str(tmp_path / "m.rbxlx"))
    place = build.build()
    want = interiors.loot_luau(shops.loot_spots())
    assert out.read_text(encoding="utf-8") == want
    root = ET.parse(place).getroot()
    sources = [i.find("Properties/string[@name='Source']") for i in root.iter("Item")
               if i.get("class") == "ModuleScript" and i.find("Properties/string[@name='Name']").text == "LootSpots"]
    assert len(sources) == 1 and sources[0].text == want


def test_loot_spots_module_shape():
    """O módulo gerado: uma lista de { ShopId, Slot, Rarity, Item, Position = { X, Y, Z } } na ordem das lojas e dos
    lugares, com o tipo exportado e o aviso de arquivo gerado."""
    table = shops.loot_spots()
    text = interiors.loot_luau(table)
    assert text.startswith("--!strict\n") and "build.py" in text.split("\n", 3)[1] + text.split("\n", 3)[2]
    assert "export type Spot" in text and text.rstrip().endswith("return LootSpots")
    assert [(r["ShopId"], r["Slot"]) for r in table] == [(sid, s["slot"]) for sid in common.SHOPS for s in interiors.LOOT[sid]]
    for r in table:
        line = (f'{{ ShopId = "{r["ShopId"]}", Slot = {r["Slot"]}, Rarity = "{r["Rarity"]}", Item = "{r["Item"]}", '
                f'Position = {{ X = {r["Position"][0]:.3f}, Y = {r["Position"][1]:.3f}, Z = {r["Position"][2]:.3f} }} }},')
        assert line in text, line


# ---------------------------------------------------------------- as vitrines que se veem da calçada

def _segment_hits(a, b, lo, hi):
    """O segmento a-b atravessa a caixa (lo, hi) alinhada aos eixos?"""
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-12:
            if a[i] < lo[i] or a[i] > hi[i]:
                return False
            continue
        u0, u1 = sorted(((lo[i] - a[i]) / d, (hi[i] - a[i]) / d))
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1:
            return False
    return True


def test_layout_has_window_displays(built):
    """Atrás de cada vitrine da frente (Window0 e Window1) um item Vitrine* sem colisão, a até 3 studs, com bloco de
    Neon ou vidro; e da calçada, olhando pela vitrine, nada opaco da loja (fora o próprio interior) tapa a vista: o
    vão da parede está aberto atrás do vidro."""
    models, _ = built
    for sid, shop in models.items():
        s, xc = shops.SIDE[sid], shops.center_x(sid)
        holder = _kid(shop, f"Dentro{sid}")
        inner = {id(p) for p in _walk(holder)}
        opaque = [p for p in _walk(shop) if "CFrame" in p.props and id(p) not in inner and p.props.get("Transparency", 0) < 0.45]
        windows = [c for c in _shell(shop) if c.name.startswith("Window")]
        assert len(windows) == 2, sid
        for w in windows:
            wb = _shop_box(sid, w)
            # o vidro (que colide) cobre o vão aberto: ninguém passa pela vitrine e a linha de visão é a mesma
            opening = shops.window_opening(sid)
            (o0, o1), (h0, h1) = opening["u"], opening["y"]
            assert w.props.get("CanCollide", True) is True, (sid, w.name)
            lo_u, hi_u = (-o1, -o0) if wb[0] < 0 else (o0, o1)
            assert wb[0] <= lo_u and hi_u <= wb[1] and wb[2] <= h0 and h1 <= wb[3], (sid, w.name, wb)
            shows = []
            for it in interiors.LAYOUT[sid]:
                b = interiors.box(it)
                cover = min(b[1], wb[1]) - max(b[0], wb[0])
                if it["name"].startswith("Vitrine") and cover >= 0.8 * (b[1] - b[0]) and -EPS <= b[4] - wb[5] <= 3 + EPS:
                    shows.append(it)
            assert shows, (sid, w.name)
            for it in shows:
                assert it["solid"] is False, (sid, it["name"])
                blocks = [p for p in holder.children if p.name.startswith(it["name"]) and "Material" in p.props]
                assert any(p.props["Material"].value in (NEON, GLASS) for p in blocks), (sid, it["name"])
                u = (wb[0] + wb[1]) / 2
                for y in (5.0, 6.5, 8.0):  # da altura dos olhos de quem anda na calçada até a câmera
                    a = (xc + u, shops.FLOOR_TOP + y, s * (shops.EDGE - 8))
                    b = (xc + u, shops.FLOOR_TOP + y, s * (shops.EDGE + it["d"]))
                    blockers = [p.name for p in opaque if _segment_hits(a, b, *_extent(p))]
                    assert blockers == [], (sid, it["name"], y, blockers)


# ---------------------------------------------------------------- o desenho do Blender

def _blender_interiors():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Interiores

    return {m.name: m for m in Interiores.build()}


def test_interior_items_drawn_inside_their_boxes():
    """Cada item do leiaute é desenhado (no frame da âncora: x = s·u, z = d) dentro da caixa dele; as vitrines têm Neon ou
    vidro; todo vidro tem o rótulo Vidro; cada pedestal tem o vidro e o anel de Neon na cor da raridade."""
    models = _blender_interiors()
    for sid in common.SHOPS:
        m = models[f"Dentro{sid}"]
        s = shops.SIDE[sid]
        drawn = m.items
        assert [d["item"] for d in drawn] == interiors.LAYOUT[sid], sid
        for d in drawn:
            it = d["item"]
            u0, u1, y0, y1, d0, d1 = interiors.box(it)
            x0, x1 = sorted((s * u0, s * u1))
            want_lo, want_hi = (x0, y0, d0), (x1, y1, d1)
            assert d["lo"] is not None, (sid, it["name"], "nada desenhado")
            for k in range(3):
                assert d["lo"][k] >= want_lo[k] - 0.02 and d["hi"][k] <= want_hi[k] + 0.02, \
                    (sid, it["name"], "xyz"[k], round(d["lo"][k], 3), round(d["hi"][k], 3), want_lo[k], want_hi[k])
            if it["name"].startswith("Vitrine"):
                assert d["materials"] & {"Neon", "Glass"}, (sid, it["name"])
            if _pedestal(it):
                rarity = it["name"][len("Pedestal"):]
                assert {"Glass", "Neon"} <= d["materials"], (sid, it["name"])
                assert interiors.RARITY_COLOR[rarity] in d["neon_colors"], (sid, it["name"])
        for g in m.groups.values():
            if g["material"] == "Glass":
                assert g["label"] == "Vidro", (sid, g["label"])


def test_interior_models_built_from_this_layout():
    """O Interiores.py, montado hoje com este leiaute, dá os mesmos modelos que estão no models.json (e no Roblox): mudou o
    leiaute, rode o build_all.py Interiores e mande a versão nova (roblox_assets.py update)."""
    models = _blender_interiors()
    stats = _models_json()
    for sid in common.SHOPS:
        now, row = models[f"Dentro{sid}"].stats(), stats[f"Dentro{sid}"]
        assert now["triangles"] == row["drawn"], row["name"]
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (sid, key)


def test_facade_lights_clear_of_the_hanging_interior(monkeypatch):
    """Task 17 → 18: as luminárias do forro da Fachada<ShopId> não batem no que pendura do teto ou chega perto dele no
    interior (luminárias, lustre, telões, cartazes de preço) nem na luz do caixa (Pendant). O Fachadas.py tira do forro a
    luminária que cairia em cima de uma peça alta do interior: montado hoje, com o interior novo, ele dá a mesma fachada
    que foi enviada ao Roblox (a linha dela no models.json), então o interior não mexeu nas luminárias enviadas."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Fachadas

    lights = {}
    orig = Fachadas.Facade.rbox

    def spy(self, label, color, size, pos, *a, **kw):
        if label == "Luminaria":
            lights.setdefault(self.sid, []).append((size, pos))
        return orig(self, label, color, size, pos, *a, **kw)

    monkeypatch.setattr(Fachadas.Facade, "rbox", spy)
    facades = {m.name: m for m in Fachadas.build()}
    stats = _models_json()
    state, nb, na = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        built_shops = {sid: shops.build_shop(sid) for sid in common.SHOPS}
    finally:
        common.RNG.setstate(state)
        del common.BOXES[nb:]
        del common.ANCHORS[na:]
    for sid in common.SHOPS:
        row, now = stats[f"Fachada{sid}"], facades[f"Fachada{sid}"].stats()
        assert now["triangles"] == row["drawn"], row["name"]
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (sid, key)
        s = shops.SIDE[sid]
        near = [(it["name"], interiors.box(it)) for it in interiors.LAYOUT[sid] if interiors.box(it)[3] > shops.H - 3]
        near += [(p.name, _shop_box(sid, p)) for p in built_shops[sid].children if p.name.startswith("Pendant")]
        assert lights.get(sid), sid
        for (sx, sy, sz), (x, y, z) in lights[sid]:
            lo, hi = (s * x - sx / 2, y - sy / 2, z - sz / 2), (s * x + sx / 2, y + sy / 2, z + sz / 2)
            for name, b in near:
                hit = all(min(hi[k], b[2 * k + 1]) - max(lo[k], b[2 * k]) > -0.1 for k in range(3))
                assert not hit, (sid, name, (x, y, z))


# a luz que chega no chão de cada loja e do Banco: a Pastelaria recebe 1,2 e se vê tudo; o Banco recebia 3,2 e o Quiosque 1,9, e na gravação do dono
# (28/12) os dois saíam brancos. "Nada muito claro" vale para todos
BRIGHTEST = 1.5



def _lit(*tops):
    """O ponto mais claro do chão (a 1 stud dele): cada PointLight acesa cai reta até o fim do alcance, como na conta das casas."""
    lamps = [(i.props["CFrame"].p, float(light.props["Range"]), float(light.props["Brightness"])) for top in tops for i in _walk(top) if "CFrame" in i.props
             for light in i.children if light.cls == "PointLight" and light.props.get("Enabled", True)]
    spots = [(p[0] + dx, 1.0, p[2] + dz) for p, _, _ in lamps for dx in (-4, 0, 4) for dz in (-4, 0, 4)]
    return max(sum(b * max(0.0, 1 - math.dist(at, p) / r) for p, r, b in lamps) for at in spots)


@pytest.mark.parametrize("sid", list(common.SHOPS))
def test_no_shop_is_blown_out(built, sid):
    light = _lit(built[0][sid])
    assert 0.7 <= light <= BRIGHTEST, light


def test_the_bank_is_not_blown_out():
    import cofrao
    common.reset()
    light = _lit(cofrao.build(0.0, 0.0, 0.0, 0.0))
    assert 0.7 <= light <= BRIGHTEST, light
