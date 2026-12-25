"""O balcão, o piso, as paredes e o teto das cinco lojas grandes (interiors.ROOM, o pedido do dono de deixar as lojas "bem mais feitas"): as
âncoras Dentro, Balcao, Piso, Salao e Vivo<ShopId>, a versão em blocos, o que colide e os modelos do Blender (SalaoPosto.py, SalaoPastelaria.py...).

O frame é o das âncoras do interior: x = s·u, y acima do piso, z = d (a calçada em −z). O que não pode mudar: o caixa, a colisão do balcão, o lugar
do ladrão na cena do caixa (RobActsBig) e o do atendente que aparece atrás do balcão quando o alarme toca (Crowd)."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
sys.path.insert(0, HERE)
sys.path.insert(0, BLENDER)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import interiors  # noqa: E402
import shops  # noqa: E402
from test_interiors import CEILING, _kid, _shop_box, _walk, built  # noqa: E402, F401  (built é a fixture das lojas montadas)

STILL = ("Dentro", "Balcao", "Piso", "Salao")  # as âncoras que somem de longe (CullAt); a Vivo, com a peça que se mexe, não pode
# o lado do balcão em que o ladrão sobe, de frente para a loja (RobActsBig: Side), já no x do modelo, e até onde ele e as câmeras da cena chegam
THIEF = dict(Pastelaria=1, Quiosque=1, Posto=-1, Eletronicos=-1, Joalheria=1)
THIEF_REACH = 10.5
CORRIDOR = 2.9  # a passagem de cada lado do balcão (o R15 tem 2 studs de largura)
REACH_EPS = 1e-3
LIVE_ABOVE = 13.0  # acima disto a peça viva pode ficar na frente do balcão (o ventilador do Quiosque): a câmera mais alta das cinco cenas vai a 12,7


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


ROWS = _rows()
DRAWN = sorted(n for n in interiors.max_triangles() if n in ROWS)  # os modelos que já existem (os outros mostram a versão em blocos)


def _of(name):
    """(tipo, loja) de um modelo: "BalcaoPosto" -> ("Balcao", "Posto")."""
    kind = next(k for k in (*STILL, "Vivo") if name.startswith(k))
    return kind, name[len(kind):]


def _parts(holder):
    return [p for p in _walk(holder) if "CFrame" in p.props and p.name != "Anchor"]


def _cross(a, b, by=1e-6):
    """Duas caixas (u0, u1, y0, y1, d0, d1) se cruzam em mais de `by`."""
    return all(min(a[k + 1], b[k + 1]) - max(a[k], b[k]) > by for k in (0, 2, 4))


# ---------------------------------------------------------------- as âncoras

def test_every_shop_has_its_room_anchors(built):
    """Cada loja: Dentro, Balcao, Piso e Salao com CullAt (nada que se mexe dentro delas) e a Vivo, só onde há peça viva (LIVE), sem CullAt;
    todas no ponto e no giro da âncora do interior. O Interior<ShopId> velho, com o balcão de caixote, saiu."""
    models, anchors = built
    for sid, shop in models.items():
        s, at = shops.SIDE[sid], (shops.center_x(sid), shops.FLOOR_TOP, shops.SIDE[sid] * shops.EDGE)
        kids = [c.name for c in shop.children]
        assert f"Interior{sid}" not in kids
        kinds = [*STILL, *(["Vivo"] if sid in interiors.LIVE else [])]
        assert [n for n in kids if n.endswith(sid) and n != f"Placa{sid}"] == [k + sid for k in kinds], sid
        for kind in kinds:
            holder = _kid(shop, kind + sid)
            a = holder.attributes
            assert a["Model3D"] == kind + sid and "Model3DScale" not in a
            assert (kind + sid, at, 0 if s > 0 else 180, 1.0) in [(n, tuple(p), r, k) for n, p, r, k in anchors], (sid, kind)
            moving = [k for k in a if k.startswith("Pivot_")]
            if kind == "Vivo":
                assert "CullAt" not in a and moving and (a.get("Spin") or a.get("Sway")), sid
            else:
                assert a["CullAt"] == interiors.CULL_AT and not moving and not (a.get("Spin") or a.get("Sway")), (sid, kind)


def test_live_pieces_are_few_and_slow():
    """No máximo uma peça viva por loja, devagar: giro até 10 rpm e balanço até 15 graus."""
    for sid, live in interiors.LIVE.items():
        assert len(live["parts"]) == 1, sid
        (label, (point, axis)), = live["parts"].items()
        assert len(point) == 3 and any(axis), sid
        for key, value in live["moves"].items():
            name, number = value.split(":")
            assert key in ("Spin", "Sway") and name == label and 0 < float(number) <= (10 if key == "Spin" else 15), (sid, value)


# ---------------------------------------------------------------- o balcão que colide

def test_counter_still_collides_but_the_model_is_what_shows(built):
    """O Counter continua no lugar, do mesmo tamanho e colidindo (os guardas, o ladrão e o atendente usam a caixa dele), mas invisível: sem o
    modelo, quem aparece é a cópia dele na âncora do balcão, da mesma cor."""
    models, _ = built
    for sid, shop in models.items():
        counter, c = _kid(shop, "Counter"), interiors.counter(sid)
        assert _shop_box(sid, counter) == pytest.approx((-c["u"], c["u"], 0, c["top"], c["d0"], c["d1"]), abs=2e-3), sid
        assert _shop_box(sid, _kid(shop, "Register"))[2] == pytest.approx(c["register"], abs=2e-3), sid
        assert counter.props["Transparency"] == 1
        assert counter.props.get("CanCollide", True) is True and counter.props.get("CanQuery", True) is True, sid
        copy = _kid(_kid(shop, f"Balcao{sid}"), "Balcao")
        assert _shop_box(sid, copy) == pytest.approx(_shop_box(sid, counter)) and copy.props.get("Transparency", 0) == 0
        assert vars(copy.props["Color"]) == vars(counter.props["Color"]) and copy.props["CanCollide"] is False, sid


def test_only_the_sides_and_the_back_of_the_counter_collide_more(built):
    """As Hitbox a mais ficam dos lados e atrás do balcão (até COUNTER_AROUND) e nunca na frente, que é o lugar do boneco. No piso, nas paredes, no teto
    e na peça viva nada colide."""
    models, _ = built
    for sid, shop in models.items():
        c, around = interiors.counter(sid), interiors.COUNTER_AROUND
        for p in _parts(_kid(shop, f"Balcao{sid}")):
            if p.name != "Hitbox":
                continue
            assert p.props.get("CanCollide", True) is True and p.props["CanTouch"] is False and p.props["Transparency"] == 1
            u0, u1, y0, y1, d0, d1 = b = _shop_box(sid, p)
            assert max(-u0, u1) <= c["u"] + around + REACH_EPS and c["d0"] - REACH_EPS <= d0 and d1 <= c["d1"] + around + REACH_EPS, (sid, b)
            assert u1 <= -c["u"] + REACH_EPS or u0 >= c["u"] - REACH_EPS or d0 >= c["d1"] - REACH_EPS, (sid, b, "por cima do balcão")
            assert y0 >= -REACH_EPS and y1 <= CEILING, (sid, b)
        for kind in ("Piso", "Salao", "Vivo"):
            holder = next((k for k in shop.children if k.name == kind + sid), None)
            assert not holder or not [p for p in _parts(holder) if p.name == "Hitbox" or p.props.get("CanCollide") is not False], (sid, kind)


def test_block_version_is_light_and_only_decorates(built):
    """Sem os modelos (ID 0), poucos blocos fazem a mesma figura: até 14 por loja, sem colisão, toque nem consulta, dentro dos limites."""
    models, _ = built
    for sid, shop in models.items():
        inner = shops.size(sid)[0] / 2 - shops.scale(sid)
        blocks = 0
        for kind in ("Balcao", "Piso", "Salao", "Vivo"):
            holder = next((k for k in shop.children if k.name == kind + sid), None)
            for p in _parts(holder) if holder else []:
                if p.name == "Hitbox":
                    continue
                if p.props.get("Transparency") == 1:  # a luz dos faróis (MOOD: beams) não é desenho
                    assert all(p.props.get(k) is False for k in ("CanCollide", "CanTouch", "CanQuery")), (sid, p.name)
                    continue
                blocks += 1
                assert all(p.props.get(k) is False for k in ("CanCollide", "CanTouch", "CanQuery")), (sid, p.name)
                u0, u1, y0, y1, d0, d1 = b = _shop_box(sid, p)
                assert -inner - REACH_EPS <= u0 and u1 <= inner + REACH_EPS and y0 >= -REACH_EPS and y1 <= CEILING + REACH_EPS, (sid, p.name, b)
                assert d0 >= shops.scale(sid) - REACH_EPS, (sid, p.name, b)
                if kind == "Balcao":
                    assert d0 >= interiors.counter(sid)["d0"] - interiors.COUNTER_FRONT - REACH_EPS, (sid, p.name, b)
                if kind == "Piso":
                    assert y1 <= interiors.FLOOR_RELIEF + REACH_EPS, (sid, p.name, b)
        assert 4 <= blocks <= 14, (sid, blocks)


def test_there_is_a_wide_way_around_the_counter(built):
    """Entre o que colide do lado do balcão e o móvel mais perto passa um guarda correndo: CORRIDOR studs ou mais."""
    models, _ = built
    for sid, shop in models.items():
        c = interiors.counter(sid)
        boxes = [_shop_box(sid, p) for p in _parts(_kid(shop, f"Balcao{sid}")) if p.name == "Hitbox"]
        others = [_shop_box(sid, p) for p in _parts(_kid(shop, f"Dentro{sid}")) if p.name == "Hitbox"]
        for side in (1, -1):
            edge = max([c["u"], *(max(side * b[0], side * b[1]) for b in boxes)])
            near = [min(side * o[0], side * o[1]) for o in others if min(o[5], c["d1"] + 2.5) - max(o[4], c["d0"]) > 0.1 and side * (o[0] + o[1]) > 0]
            assert not near or min(near) - edge >= CORRIDOR, (sid, side, edge, min(near))


def _clerk_spots(sid, shop):
    """As caixas (u0, u1, y0, y1, d0, d1) do atendente que aparece com o alarme, na ordem em que o jogo tenta (CrowdRules.Spots e Crowd.luau)."""
    with open(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        row = re.search(r"\n\tClerk = \{(.+)\},\n", f.read()).group(1)
    C = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", row)}
    wide, tall, deep = (float(v) for v in re.search(r"Box = \{ ([\d.]+), ([\d.]+), ([\d.]+) \}", row).groups())
    c, reg = interiors.counter(sid), _shop_box(sid, _kid(shop, "Register"))
    mid, half, d = (reg[0] + reg[1]) / 2, (reg[1] - reg[0]) / 2, c["d1"] + C["Gap"]
    out = []
    for step in (0, 2.6, 5.2):
        for side in (1, -1):
            u = mid + side * (half + C["Beside"] + step)
            if abs(u) <= c["u"] - C["Edge"]:
                out.append((u - wide / 2, u + wide / 2, 0.3, 0.3 + max(0, c["top"] - C["Show"]) + tall, d - deep / 2, d + deep / 2))
    return out


def test_the_clerk_shows_up_in_an_empty_place(built):
    """O atendente aparece no primeiro lugar vazio atrás do balcão, e ali nenhum desenho entra no corpo dele (2 de largo por 1,2 de fundo; a caixa em que o
    jogo procura é maior). Na Joalheria a tampa aberta do porta-joias ocupa os do meio: ele vai para o de fora, a 10,8 do meio, em vez de aparecer
    dentro do espelho."""
    models, _ = built
    for sid, shop in models.items():
        solid = [_shop_box(sid, p) for p in _parts(shop) if p.props.get("CanQuery") is not False]
        spots = _clerk_spots(sid, shop)
        free = [s for s in spots if not any(all(min(s[2 * k + 1], b[2 * k + 1]) - max(s[2 * k], b[2 * k]) > REACH_EPS for k in range(3)) for b in solid)]
        assert free and free[0] == (spots[4] if sid == "Joalheria" else spots[0]), (sid, spots, free)
        if sid == "Joalheria":
            assert free[0][0] == pytest.approx(10.8 - 1.1)
        if f"Balcao{sid}" in ROWS:
            s = shops.SIDE[sid]
            u0, u1 = sorted((s * (free[0][0] + 0.1), s * (free[0][1] - 0.1)))
            body = (u0, u1, free[0][2], free[0][3], free[0][4] + 0.3, free[0][5] - 0.3)
            inside = {label for label, tri in _faces(f"Balcao{sid}") if _touches(tri, body)}
            assert not inside, (sid, inside)


# ---------------------------------------------------------------- a luz da loja

def _bright(rgb):
    """O quanto a cor brilha (a luminância, de 0 a 1)."""
    return sum(k * (v / 255) ** 2.2 for k, v in zip((0.2126, 0.7152, 0.0722), rgb))


def test_ceiling_lamps_are_weaker_and_warmer_than_the_counter(built):
    """O dono reclamou de lugar iluminado demais: na loja com MOOD, a calha do forro é quente e brilha menos da metade do que o desenho da fachada pedia, a
    parede e o teto ficam mais escuros que lá, e nada que acende nos móveis brilha mais que o farol do balcão. A fachada já está no ar: o que muda
    é só a cor que a âncora manda pintar, e cada rótulo existe no modelo."""
    models, _ = built
    lamp = _bright((255, 232, 178))
    for sid, mood in interiors.MOOD.items():
        shop = models[sid]
        for holder, model, colors in ((_kid(shop, "Shell"), f"Fachada{sid}", mood["shell"]), (_kid(shop, f"Dentro{sid}"), f"Dentro{sid}", mood["inside"])):
            for label, rgb in colors.items():
                assert tuple(holder.attributes[f"Color_{label}"]) == rgb, (sid, label)
                parts = [p for p in ROWS[model]["parts"] if p.startswith(label + "_")]
                assert parts, (model, label)
                for part in parts:
                    was = next(q for q in part[len(label) - len(label.split("_")[-1]):].split("_") if re.fullmatch("[0-9A-F]{6}", q))
                    was = tuple(int(was[i:i + 2], 16) for i in (0, 2, 4))
                    assert _bright(rgb) < (0.5 if part.endswith("Neon") else 0.9) * _bright(was), (sid, part, rgb, was)
                    if part.endswith("Neon"):
                        assert _bright(rgb) < 0.5 * lamp, (sid, part)
        lamps = next(rgb for label, rgb in mood["shell"].items() if label.startswith(("Luminaria", "Lampada")))
        assert lamps[0] > lamps[1] > lamps[2], (sid, lamps)


def test_headlights_throw_two_warm_patches_on_the_floor():
    """Os faróis do Posto fazem duas manchas no chão, na frente do para-choque e embaixo de cada farol: a imagem da poça de luz que o jogo já tem, numa
    peça invisível que não colide nem é consultada, logo acima do piso."""
    shops.ASSET_IDS["poca_luz"] = "rbxassetid://1"
    try:
        holder = _kid(shops.build_shop("Posto"), "BalcaoPosto")
    finally:
        shops.ASSET_IDS.clear()
    p, = [p for p in _parts(holder) if p.name == "FarolChao"]
    assert p.props["Transparency"] == 1 and all(p.props[k] is False for k in ("CanCollide", "CanTouch", "CanQuery"))
    u0, u1, y0, y1, d0, d1 = _shop_box("Posto", p)
    assert interiors.FLOOR_RELIEF + 0.05 <= y0 and y1 <= 0.3 and d0 > 8 and d1 <= interiors.counter("Posto")["d0"], (y0, y1, d0, d1)
    gui, = [g for g in p.children if g.cls == "SurfaceGui"]
    images = [i for i in gui.children if i.cls == "ImageLabel"]
    # na face de cima, o Y da tela é o -X da peça: o meio de cada imagem cai no farol (|x| = 12,7)
    middles = sorted((0.5 - (i.props["Position"].v[2] + i.props["Size"].v[2] / 2)) * (u1 - u0) for i in images)
    assert middles == pytest.approx([-12.7, 12.7], abs=0.01)
    for i in images:
        assert -1e-6 <= i.props["Position"].v[2] and i.props["Position"].v[2] + i.props["Size"].v[2] <= 1 + 1e-6 and 0.3 <= i.props["ImageTransparency"] <= 0.8


def test_each_counter_has_at_most_one_light_of_its_own(built):
    """A luz da frente do balcão (interiors.COUNTER_LIGHT): no máximo uma por loja, sem sombra, em cima do salão e na frente do balcão, fraca (força até 2,
    alcance até 28), numa peça fantasma que não atrapalha ninguém."""
    models, _ = built
    assert set(interiors.COUNTER_LIGHT) == set(shops.SIDE)
    for sid, lamp in interiors.COUNTER_LIGHT.items():
        holder = _kid(models[sid], f"Balcao{sid}")
        lights = [q for q in _walk(holder) if q.cls in ("PointLight", "SpotLight", "SurfaceLight")]
        assert len(lights) == (1 if lamp else 0), sid
        if not lamp:
            continue
        light, ghost = lights[0], _kid(holder, "BalcaoLuz")
        assert light in ghost.children and light.props["Shadows"] is False, sid
        assert light.props["Brightness"] == pytest.approx(lamp["brightness"]) and 0 < lamp["brightness"] <= 2 and light.props["Range"] == lamp["range"] <= 28, sid
        assert ghost.props["Transparency"] == 1 and all(ghost.props[k] is False for k in ("CanCollide", "CanTouch", "CanQuery")), sid
        u0, u1, y0, y1, d0, d1 = _shop_box(sid, ghost)
        assert (u0 + u1) / 2 == pytest.approx(lamp["at"][0], abs=1e-6) and (d0 + d1) / 2 == pytest.approx(lamp["at"][2], abs=1e-6), sid
        assert 5 <= y0 < y1 <= CEILING and shops.scale(sid) < d0 < d1 < interiors.counter(sid)["d0"], sid


# ---------------------------------------------------------------- quem usa o balcão: o atendente e o ladrão

def _crowd():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        row = re.search(r"\tClerk = \{ Time = .*", f.read()).group(0)
    num = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)[,\s]", row)}
    return num, tuple(float(v) for v in re.search(r"Box = \{ ([\d.]+), ([\d.]+), ([\d.]+) \}", row).groups())


def clerk_spots(sid):
    """As caixas (u0, u1, y0, y1, d0, d1) em que o atendente pode aparecer (CrowdRules.Spots e Crowd.spotOf)."""
    num, (w, h, deep) = _crowd()
    c = interiors.counter(sid)
    half = c["u"] * 2 / 7  # meia largura do caixa: 4 num balcão de 28, 3 num de 21
    lift = max(0.0, c["top"] - num["Show"])
    d = c["d1"] + num["Gap"]
    out = []
    for step in (0, 2.6, 5.2):
        for side in (1, -1):
            u = side * (half + num["Beside"] + step)
            if abs(u) <= c["u"] - num["Edge"]:
                out.append((u - w / 2, u + w / 2, 0.3, 0.3 + lift + h, d - deep / 2, d + deep / 2))
    return out


def test_clerk_still_has_a_place_behind_the_counter(built):
    """Atrás do balcão sobram pelo menos dois lugares vazios para o atendente (menos na Pastelaria, que já tem o pasteleiro e a bancada ali)."""
    models, _ = built
    for sid, shop in models.items():
        if sid == "Pastelaria":
            continue
        solid = [_shop_box(sid, p) for p in _walk(shop) if "CFrame" in p.props and p.props.get("CanQuery", True) is not False]
        free = [b for b in clerk_spots(sid) if not any(_cross(b, q) for q in solid)]
        assert len(free) >= 2, (sid, free)


def test_thief_side_matches_the_robbery_scenes():
    """O lado do ladrão desta tabela é o das cenas (RobActsBig: Side)."""
    with open(os.path.join(SHARED, "RobActsBig.luau"), encoding="utf-8") as f:
        text = f.read()
    for sid, side in THIEF.items():
        block = text[text.index(f"\nActs.{sid} = {{"):]
        assert int(re.search(r"\tSide = (-?1),", block).group(1)) == side, sid


# ---------------------------------------------------------------- os modelos

def test_room_models_are_registered_and_the_old_ones_are_gone():
    """Todo modelo da tabela tem lugar no Config.Models (ID 0 até o envio) e o Interior<ShopId> saiu de lá e do models.json."""
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        ids = dict(re.findall(r"^\t(\w+) = (\d+),$", f.read().split("Config.Models = {")[1].split("\n}")[0], re.M))
    want = {f"{k}{sid}" for sid in shops.SIDE for k in STILL} | {f"Vivo{sid}" for sid in interiors.LIVE}
    assert want == set(interiors.max_triangles()) and want <= set(ids), want - set(ids)
    old = {f"Interior{sid}" for sid in shops.SIDE}
    assert not old & set(ids) and not old & set(ROWS)


@pytest.mark.parametrize("name", DRAWN)
def test_room_model_fits_its_place(name):
    """Cada modelo desenhado: a cota de triângulos, poucas cores (cada uma é uma peça a mais no celular) e a caixa do lugar dele."""
    row, (kind, sid) = ROWS[name], _of(name)
    (w, _), wall = shops.size(sid), shops.scale(sid)
    lo, hi, c = row["min"], row["max"], interiors.counter(sid)
    assert row.get("pivot") is True and row["triangles"] <= interiors.max_triangles()[name], row["triangles"]
    if kind == "Dentro":
        return  # as contas dele estão no test_interiors.py
    assert len(row["parts"]) - 1 <= {"Balcao": 18, "Piso": 6, "Salao": 18, "Vivo": 8}[kind], row["parts"]
    inner, end = w / 2 - wall, shops.PARTITION_D[sid] - shops.PARTITION_T / 2
    # a Pivot (0,1) fica na origem, na frente do chão: a caixa do desenho começa depois dela
    assert max(-lo[0], hi[0]) <= inner + REACH_EPS and hi[1] <= CEILING + REACH_EPS and lo[1] >= -0.05 - REACH_EPS, (lo, hi)
    if kind == "Balcao":
        assert max(-lo[0], hi[0]) <= c["u"] + interiors.COUNTER_AROUND + REACH_EPS and hi[2] <= c["d1"] + interiors.COUNTER_AROUND + REACH_EPS, (lo, hi)
    else:
        assert hi[2] <= end + REACH_EPS, (hi, end)
    if kind == "Piso":
        assert hi[1] <= interiors.FLOOR_RELIEF + REACH_EPS, hi
        assert hi[0] - lo[0] >= 2 * inner - 1 and hi[2] >= c["d1"] + 1.5, (lo, hi)  # o salão inteiro, de parede a parede
    if kind == "Vivo":
        live = interiors.LIVE[sid]
        assert set(row["spin_axes"]) == set(live["parts"])
        for label, (point, axis) in live["parts"].items():
            n = math.sqrt(sum(a * a for a in axis))
            assert row["spin_axes"][label]["point"] == pytest.approx(point, abs=2e-3), name
            assert row["spin_axes"][label]["axis"] == pytest.approx([a / n for a in axis], abs=2e-3), name


@pytest.fixture(scope="module")
def ceiling_lights():
    """{loja: [caixas (x0, x1, y0, y1, z0, z1)]} das luminárias que a Fachada<ShopId> põe no forro."""
    pytest.importorskip("bpy")
    import Fachadas

    out, orig = {}, Fachadas.Facade.rbox

    def spy(self, label, color, size, pos, *a, **kw):
        if label == "Luminaria":
            out.setdefault(self.sid, []).append(tuple(v for k in range(3) for v in (pos[k] - size[k] / 2, pos[k] + size[k] / 2)))
        return orig(self, label, color, size, pos, *a, **kw)

    Fachadas.Facade.rbox = spy
    try:
        Fachadas.build()
    finally:
        Fachadas.Facade.rbox = orig
    return out


def _faces(name):
    """[(rótulo, [pontos])] de cada triângulo do desenho, no frame da âncora."""
    pytest.importorskip("bpy")
    import importlib

    module = os.path.splitext(ROWS[name]["script"])[0]
    built_ = importlib.import_module(module).build()
    m = next(x for x in (built_ if isinstance(built_, list) else [built_]) if x.name == name)
    out = []
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        for f in g["bm"].faces:
            p = [tuple(v.co) for v in f.verts]
            out += [(g["label"], (p[0], p[i], p[i + 1])) for i in range(1, len(p) - 1)]
    return out


def _touches(tri, b):
    """A caixa do triângulo cruza a caixa (x0, x1, y0, y1, z0, z1)."""
    return all(min(max(p[k] for p in tri), b[2 * k + 1]) - max(min(p[k] for p in tri), b[2 * k]) > 0.02 for k in range(3))


@pytest.mark.parametrize("name", [n for n in DRAWN if _of(n)[0] in ("Balcao", "Vivo")])
def test_counter_model_leaves_the_register_and_the_thief_alone(name):
    """O tampo é liso e livre no lado em que o ladrão sobe, do caixa até THIEF_REACH; o caixa (que o jogo desenha) fica inteiro à vista; e na
    frente nada passa de COUNTER_FRONT (a peça viva, só abaixo de LIVE_ABOVE: no teto ela fica fora do boneco e da câmera)."""
    kind, sid = _of(name)
    c, side = interiors.counter(sid), THIEF[sid]
    k = c["u"] / 14  # o Quiosque é 3/4 das outras
    reg = c["u"] * 2 / 7
    front = c["d0"] - interiors.COUNTER_FRONT
    x0, x1 = sorted((side * reg, side * THIEF_REACH * k))
    keep = [("o lugar do ladrão", (x0, x1, c["register"], c["register"] + 7.0 * k, front - 20, c["d1"])),
            ("o caixa", (-reg, reg, c["register"], c["register"] + 7.3 * k, front - 20, c["d1"] - 0.4 * k)),
            ("a frente do balcão", (-99, 99, -1, 99 if kind == "Balcao" else LIVE_ABOVE, front - 20, front - REACH_EPS))]
    bad = {(label, what) for label, tri in _faces(name) for what, b in keep if _touches(tri, b)}
    assert not bad, bad


@pytest.mark.parametrize("name", [n for n in DRAWN if _of(n)[0] == "Balcao"])
def test_counter_model_has_a_top_where_things_stand(name):
    """O tampo do modelo fica logo abaixo do caixa e do pé do ladrão: um raio de cima para baixo acha o tampo entre o topo do Counter e a base do caixa."""
    _, sid = _of(name)
    c, side = interiors.counter(sid), THIEF[sid]
    k = c["u"] / 14
    tris = [t for _, t in _faces(name)]
    for x, z in [(0, 28), (-3.5, 26), (3.5, 30), *[(side * u, z) for u in (5.2, 6.5, 8.0, 9.5) for z in (26, 27.3, 29)]]:
        px, pz = x * k, z if sid != "Quiosque" else c["d0"] + (z - 25) * k
        best = -99.0
        for a, b, d in tris:
            det = (b[0] - a[0]) * (d[2] - a[2]) - (d[0] - a[0]) * (b[2] - a[2])
            if abs(det) < 1e-9:
                continue
            u = ((px - a[0]) * (d[2] - a[2]) - (d[0] - a[0]) * (pz - a[2])) / det
            v = ((b[0] - a[0]) * (pz - a[2]) - (px - a[0]) * (b[2] - a[2])) / det
            if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9:
                y = a[1] + u * (b[1] - a[1]) + v * (d[1] - a[1])
                if y <= c["register"] + 0.02:
                    best = max(best, y)
        assert c["top"] - 0.05 <= best <= c["register"] + 0.02, (name, round(px, 2), round(pz, 2), round(best, 3))


@pytest.mark.parametrize("name", [n for n in DRAWN if _of(n)[0] == "Salao"])
def test_room_model_stays_on_the_walls_and_the_ceiling(name, built, ceiling_lights):  # noqa: F811
    """O que veste a sala não atravessa o caminho (abaixo de WALK só sai WALL_REACH da parede), os móveis, as folhas da porta, as câmeras, os lasers,
    a luz do caixa nem as luminárias do forro da fachada."""
    _, sid = _of(name)
    shop = built[0][sid]
    (w, _), wall = shops.size(sid), shops.scale(sid)
    inner, end = w / 2 - wall, shops.PARTITION_D[sid] - shops.PARTITION_T / 2
    swing = (-shops.DOOR, shops.DOOR, 0, shops.DOOR_TOP, wall, wall + shops.DOOR + 0.5)
    keep = [("as folhas da porta", swing)]
    for folder in ("Cameras", "Lasers"):
        keep += [(folder, _shop_box(sid, p)) for f in shop.children if f.name == folder for p in f.children]
    keep += [(n, _shop_box(sid, _kid(shop, n))) for n in ("Pendant", "PendantShade")]
    s = shops.SIDE[sid]
    boxes = [(what, (min(s * b[0], s * b[1]), max(s * b[0], s * b[1]), *b[2:])) for what, b in keep]
    boxes += [("luminária do forro", b) for b in ceiling_lights[sid]]
    for it in interiors.LAYOUT[sid]:
        b = interiors.box(it)
        boxes.append((it["name"], (min(s * b[0], s * b[1]) + 0.1, max(s * b[0], s * b[1]) - 0.1, b[2], b[3] - 0.1, b[4] + 0.1, b[5] - 0.1)))
    bad = set()
    for label, tri in _faces(name):
        bad |= {(label, what) for what, b in boxes if _touches(tri, b)}
        for x, y, z in tri:
            if y < interiors.WALK and min(inner - abs(x), z - wall, abs(end - z)) > interiors.WALL_REACH:
                bad.add((label, "no caminho", round(x, 1), round(y, 1), round(z, 1)))
    assert not bad, sorted(bad, key=str)[:12]


# ---------------------------------------------------------------- o para-choque do Posto

def test_bumper_phrase_is_in_both_languages(built):
    """A frase do para-choque é um texto do jogo (TextKey, em português e em inglês) numa tábua colada no para-choque: com o modelo, a tábua fica
    transparente e só a frase aparece."""
    holder = _kid(built[0]["Posto"], "BalcaoPosto")
    boards = [p for p in _parts(holder) if any(g.cls == "SurfaceGui" and any(t.cls == "TextLabel" for t in g.children) for g in p.children)]
    assert len(boards) == 1
    board, = boards
    gui, = (g for g in board.children if g.cls == "SurfaceGui")
    assert not gui.attributes.get("BlockOnly")
    label, = (t for t in gui.children if t.cls == "TextLabel")
    key = label.attributes["TextKey"]
    with open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8") as f:
        texts = re.findall(rf'^\t+{key} = "(.*?)",', f.read(), re.M)
    assert texts == ["SE ESTOU DEVAGAR, É O MALOTE", "IF I'M SLOW, BLAME THE LOOT"] and label.props["Text"] == texts[0]
    _, _, y0, y1, d0, _ = _shop_box("Posto", board)
    assert d0 >= interiors.counter("Posto")["d0"] - interiors.COUNTER_FRONT - REACH_EPS and 0.3 <= y0 < y1 <= 3, (y0, y1, d0)
