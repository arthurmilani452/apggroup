"""Interior das 5 lojas (fase 3, Task 9): o leiaute (avenida/builder/interiors.py), a versão em blocos e as Hitboxes que o
shops.py monta a partir dele, as vitrines que se veem da calçada e os modelos Interior<ShopId> do Blender
(avenida/art/blender/Interiores.py, out/models.json).

Medidas do leiaute em studs da loja da Task 6 (R-A11), onde o modelo do Blender foi desenhado: u em X a partir do centro
da loja, d a partir da frente (a calçada) para o fundo, y acima do topo do piso (FLOOR_TOP). A loja da Task 16c é S2 vezes
maior: a âncora do interior tem Model3DScale = S2 e o gerador põe tudo vezes S2 (interiors.scaled) até a Task 18."""
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
MODELS_JSON = os.path.join(BLENDER, "out", "models.json")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import interiors  # noqa: E402
import shops  # noqa: E402

EPS = 1e-6
K = shops.S2  # o modelo, a versão em blocos e as Hitboxes do interior na loja de verdade: o leiaute vezes K[loja]
# a loja em que o leiaute foi desenhado (a da Task 6: 66 x 54, paredes de 14)
DRAWN_W, DRAWN_D, DRAWN_H = shops.W0 * shops.S, shops.D0 * shops.S, shops.H6
NEON = common.M["Neon"]
GLASS = common.M["Glass"]

# o conteúdo mínimo de cada loja (o plano, Task 9)
MIN_CONTENT = {
    "Pastelaria": {"Balcao": 1, "VitrinePasteis": 1, "Fritadeira": 1, "Mesa": 3, "Banquinho": 6, "Cardapio": 1},
    "Quiosque": {"BalcaoPalha": 1, "Cocos": 1, "CadeiraSalvaVidas": 1, "Prancha": 3, "Boia": 1, "Isopor": 1},
    "Posto": {"Geladeira": 2, "PrateleiraSalgadinho": 2, "BalcaoCaixa": 1, "PilhaPneus": 1, "Barril": 2},
    "Eletronicos": {"PrateleiraTV": 3, "BalcaoVidro": 1, "ExpositorCelulares": 1, "ExpositorVideogame": 1},
    "Joalheria": {"VitrineJoias": 2, "Coluna": 2, "TapeteVermelho": 1, "CofreGrande": 1},
}
# as peças de jogo de cada loja: ficam como estavam, fora da âncora do interior
GAMEPLAY = ("Register", "Counter", "Pendant", "GuardPosts", "BackDoor", "Alarm")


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


def _placed(sid):
    """Os itens de uma loja como o gerador põe na loja de verdade (o leiaute vezes K da loja)."""
    return [interiors.scaled(it, K[sid]) for it in interiors.LAYOUT[sid]]



# ---------------------------------------------------------------- o leiaute

def test_layout_minimum_content():
    assert set(interiors.LAYOUT) == set(common.SHOPS)
    for sid, wanted in MIN_CONTENT.items():
        names = [it["name"] for it in interiors.LAYOUT[sid]]
        for name, count in wanted.items():
            assert names.count(name) >= count, (sid, name, names.count(name))
        for it in interiors.LAYOUT[sid]:
            assert set(it) == {"name", "u", "d", "y", "size", "solid"}, (sid, it)
            assert len(it["size"]) == 3 and all(v > 0 for v in it["size"]), (sid, it)
    pastelaria = interiors.LAYOUT["Pastelaria"]
    stools = [it for it in pastelaria if it["name"] == "Banquinho"]
    for mesa in (it for it in pastelaria if it["name"] == "Mesa"):  # 3 mesas com 2 banquinhos cada
        near = [b for b in stools if math.hypot(b["u"] - mesa["u"], b["d"] - mesa["d"]) <= 5]
        assert len(near) == 2, mesa
    chair = next(it for it in interiors.LAYOUT["Quiosque"] if it["name"] == "CadeiraSalvaVidas")
    assert abs(chair["u"] + 12) <= 0.5 and abs(chair["d"] - 15) <= 0.5, chair  # no lugar da cadeira de blocos
    carpet = next(it for it in interiors.LAYOUT["Joalheria"] if it["name"] == "TapeteVermelho")
    assert carpet["solid"] is False
    menu = next(it for it in pastelaria if it["name"] == "Cardapio")
    assert abs(interiors.box(menu)[5] - (DRAWN_D - 1.5)) <= 0.1 and menu["solid"] is False  # na parede do fundo


def test_layout_inside_shop():
    """Cada item dentro das paredes da loja do desenho e, vezes K, dentro das paredes da loja de verdade, sem passar do
    telhado (o que ia até o teto de 14 chega a 14·K, dentro da laje do telhado, e não aparece por cima dela)."""
    roof = shops.ROOF_TOP - shops.FLOOR_TOP
    for sid, items in interiors.LAYOUT.items():
        (w, d), wall = shops.size(sid), shops.scale(sid)
        for it in items:
            u0, u1, y0, y1, d0, d1 = interiors.box(it)
            assert max(-u0, u1) <= DRAWN_W / 2 - 1 + EPS, (sid, it["name"], u0, u1)
            assert d0 >= 1 - EPS and d1 <= DRAWN_D - 1 + EPS, (sid, it["name"], d0, d1)
            assert y0 >= -EPS and y1 <= DRAWN_H + EPS, (sid, it["name"], y0, y1)
            u0, u1, y0, y1, d0, d1 = interiors.box(interiors.scaled(it, K[sid]))
            assert max(-u0, u1) <= w / 2 - wall + EPS, (sid, it["name"], u0, u1)
            assert d0 >= wall - EPS and d1 <= d - wall + EPS, (sid, it["name"], d0, d1)
            assert y1 <= roof - 0.5, (sid, it["name"], y1, roof)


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
           "BackWall": _shop_box(sid, _kid(_kid(shop, "Shell"), "BackWall")), "BackDoor": _shop_box(sid, _kid(shop, "BackDoor"))}
    out["posts"] = [_shop_box(sid, p) for p in _kid(shop, "GuardPosts").children]
    lasers = next((c for c in shop.children if c.name == "Lasers"), None)
    out["lasers"] = [_shop_box(sid, p) for p in lasers.children] if lasers else []
    return out


def _spawn_point(g):
    """Onde nasce o reforço que entra pela porta dos fundos (Guards.spawnExtra: 4 studs da porta, na direção do caixa)."""
    door, reg = g["BackDoor"], g["Register"]
    du, dd = (door[0] + door[1]) / 2, (door[4] + door[5]) / 2
    ru, rd = (reg[0] + reg[1]) / 2, (reg[4] + reg[5]) / 2
    n = math.hypot(ru - du, rd - dd)
    return du + 4 * (ru - du) / n, dd + 4 * (rd - dd) / n


def test_layout_keeps_gameplay_clear(built):
    """Nenhum item que colide: a menos de 1,5 do balcão e do caixa; a menos de 2 de um posto de segurança (nem do ponto
    onde nasce o reforço); em cima de um laser da Joalheria (faixa de 1 stud em volta de cada um); na frente da porta dos
    fundos (a largura dela, no mínimo 5, por 4 de fundo); no corredor de 6 de largura da porta até o balcão."""
    models, _ = built
    bad = []
    for sid in interiors.LAYOUT:
        g = _gameplay(sid, models[sid])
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
        assert counter[2] >= 12 - EPS  # o corredor vai pelo menos até d = 12
        for it in _placed(sid):
            if not it["solid"]:
                continue
            f = _foot(interiors.box(it))
            for label, ref in (("balcão", counter), ("caixa", register)):
                if _gap(f, ref) < 1.5 - EPS:
                    bad.append((sid, it["name"], label, round(_gap(f, ref), 3)))
            for label, z in zones:
                if _overlap(f, z):
                    bad.append((sid, it["name"], label))
    assert bad == [], bad
    assert len(_gameplay("Joalheria", models["Joalheria"])["lasers"]) == 4


def test_counter_dress_wraps_the_counter(built):
    """O enfeite do balcão (Balcao*, o leiaute vezes K) embrulha o Counter de blocos por inteiro e fica logo abaixo do
    caixa, nas lojas da Task 16c como na da Task 6: o balcão e o caixa crescem nas alturas do interior, não nas da parede."""
    models, _ = built
    for sid, shop in models.items():
        drawn = next(it for it in interiors.LAYOUT[sid] if interiors.wraps_counter(it))
        b = interiors.box(interiors.scaled(drawn, K[sid]))
        counter, register = _shop_box(sid, _kid(shop, "Counter")), _shop_box(sid, _kid(shop, "Register"))
        assert b[0] < counter[0] and counter[1] < b[1] and b[4] < counter[4] and counter[5] < b[5], (sid, b, counter)
        assert counter[3] < b[3] <= register[2] + EPS, (sid, counter[3], b[3], register[2])


def test_partition_clear_of_the_interior(built):
    """A divisória da sala dos fundos (Task 16c) não atravessa nenhum item do interior posto na loja (o leiaute vezes K),
    nem os postos de segurança e os lasers; só a faixa de neon das paredes do lado dos Eletrônicos (NeonParede, sem
    colisão, encostada na parede lá no alto) passa por ela e segue na sala dos fundos."""
    models, _ = built
    bad = []
    for sid, shop in models.items():
        g = _gameplay(sid, shop)
        walls = [_shop_box(sid, p) for p in _shell(shop) if p.name == "Partition"]
        assert len(walls) == 2, sid
        others = [(it["name"], interiors.box(it)) for it in _placed(sid) if it["name"] != "NeonParede"]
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
        interior = _kid(shop, f"Interior{sid}")
        inside = {p.name for p in _walk(interior)}
        assert not (inside & {*GAMEPLAY, "Cameras", "Lasers", "Window0", "Window1"}), (sid, inside & set(GAMEPLAY))
    assert "Cameras" in {c.name for c in models["Eletronicos"].children}
    assert "Lasers" in {c.name for c in models["Joalheria"].children}


# ---------------------------------------------------------------- a âncora, os blocos e as Hitboxes

def test_interior_anchor_per_shop(built):
    models, anchors = built
    for sid, shop in models.items():
        s, xc = shops.SIDE[sid], shops.center_x(sid)
        name = f"Interior{sid}"
        holder = _kid(shop, name)
        assert holder.cls == "Model" and holder.attributes["Model3D"] == name, sid
        assert holder.attributes.get("Alpha_Vidro") == interiors.GLASS_ALPHA["Vidro"], sid
        ghost = _kid(holder, "Anchor")
        cf = ghost.props["CFrame"]
        assert cf.p == pytest.approx((xc, shops.FLOOR_TOP, s * shops.EDGE)), sid
        assert cf.r[0] == pytest.approx(1.0 if s > 0 else -1.0, abs=1e-9), sid  # giro 0 (s = +1) ou 180 (s = -1)
        ry = 0 if s > 0 else 180
        assert holder.attributes.get("Model3DScale", 1) == K[sid], sid  # o modelo da loja da Task 6, K vezes maior (até a Task 18)
        assert (name, (xc, shops.FLOOR_TOP, s * shops.EDGE), ry, K[sid]) in [(n, tuple(p), r, k) for n, p, r, k in anchors], sid
        hits = [c for c in holder.children if c.name == "Hitbox"]
        solid = [it for it in _placed(sid) if it["solid"]]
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
        # a versão em blocos: cada item tem bloco(s) dentro da caixa dele, menos o enfeite do balcão (o Counter é ele)
        for drawn, it in zip(interiors.LAYOUT[sid], _placed(sid)):
            blocks = [p for p in holder.children if p.name.startswith(it["name"]) and "CFrame" in p.props]
            want = interiors.box(it)
            inside = [b for b in blocks if all(want[2 * k] - EPS <= _shop_box(sid, b)[2 * k] and
                                               _shop_box(sid, b)[2 * k + 1] <= want[2 * k + 1] + EPS for k in range(3))]
            if interiors.wraps_counter(drawn):
                assert not blocks, (sid, it["name"])
            else:
                assert inside, (sid, it["name"])


def test_interior_hitboxes_follow_the_scaled_model(built):
    """O modelo do Blender desenha cada item no frame da âncora (x = s·u, y, z = d, na medida do leiaute); o Swaps põe o
    modelo com ScaleTo(Model3DScale) em volta da origem e PivotTo(Anchor.CFrame). Feita essa mesma conta com a caixa de
    cada item que colide, cai em cima de uma Hitbox do interior: o modelo maior e as Hitboxes maiores ficam juntos."""
    models, _ = built
    for sid, shop in models.items():
        s = shops.SIDE[sid]
        holder = _kid(shop, f"Interior{sid}")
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
    """Em models.json, cada Interior<ShopId>: peça Pivot, até 6.000 triângulos, peças <Rótulo>_<RRGGBB>[_<Material>]
    com Neon (joias, telas, luzes), todo vidro com o rótulo Vidro (a âncora deixa transparente), e a caixa dentro das
    paredes da loja (a Pivot, um cubinho de 0,1, fica no chão da frente)."""
    stats = _models_json()
    for sid in common.SHOPS:
        row = stats.get(f"Interior{sid}")
        assert row is not None, f"Interior{sid} não está no models.json (rode o build_all.py Interiores)"
        assert row.get("pivot") is True and "Pivot" in row["parts"], sid
        assert row["limit"] == 6000 and row["triangles"] <= 6000, (sid, row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 5 and all(len(p.split("_")) in (2, 3) for p in painted), (sid, painted)
        assert any(p.endswith("_Neon") for p in painted), sid
        glass = [p for p in painted if p.endswith("_Glass")]
        assert all(p.startswith("Vidro_") for p in glass), (sid, glass)
        lo, hi = row["min"], row["max"]  # na medida do desenho (a loja da Task 6); o mapa põe K vezes maior
        assert max(-lo[0], hi[0]) <= DRAWN_W / 2 - 1 + EPS, (sid, lo, hi)
        assert lo[1] >= -0.05 - EPS and hi[1] <= DRAWN_H + EPS, (sid, lo, hi)
        assert lo[2] >= -0.05 - EPS and hi[2] <= DRAWN_D - 1 + EPS, (sid, lo, hi)
        deepest = max(interiors.box(it)[5] for it in interiors.LAYOUT[sid])
        assert hi[2] >= deepest - 1, (sid, hi[2], deepest)  # o modelo chega aos itens do fundo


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
        holder = _kid(shop, f"Interior{sid}")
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
            for it in _placed(sid):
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
    vidro; todo vidro tem o rótulo Vidro."""
    models = _blender_interiors()
    for sid in common.SHOPS:
        m = models[f"Interior{sid}"]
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
        for g in m.groups.values():
            if g["material"] == "Glass":
                assert g["label"] == "Vidro", (sid, g["label"])
