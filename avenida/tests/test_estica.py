"""A avenida mais larga e mais comprida (builder/estica.py) e as travessas (builder/travessas.py), no mapa montado:
  • a conta que leva cada ponto da planta de antes para a de agora, e os números do Config que saem dela;
  • as travessas: nada no caminho de quem foge por elas, cada zona com um fim diferente e os dois braços de tamanhos diferentes;
  • as faixas brancas entre as pistas; a boca da praça do Banco livre; o nome das lojas à vista de quem vem da praça pelo meio da pista;
  • o lugar enxuto (enxuga.py) perde só blocos que ninguém alcança."""
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import build  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import enxuga  # noqa: E402
import estica  # noqa: E402
import letreiros  # noqa: E402
import shops  # noqa: E402
import small_shops  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
from test_blender_models import rows  # noqa: E402

CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")
OPEN = common.MAP["ActiveZones"]


@pytest.fixture(scope="module")
def roots():
    """As raízes do lugar montado: o Map, as lojas, as lojinhas e o resto."""
    common.reset()
    return list(world.build_world(build.read_asset_ids()))


@pytest.fixture(scope="module")
def mapa(roots):
    return next(r for r in roots if r.name == "Map")


def _groups(roots):
    """[(nome, Inst)]: cada grupo de primeira linha do lugar."""
    return [(g.name if r.name == "Map" else f"{r.name}/{g.name}", g) for r in roots for g in r.children]


def _walk(inst):
    yield inst
    for child in inst.children:
        yield from _walk(child)


def _solid_boxes(root):
    """[(nome, lo, hi)] do que colide em `root`, menos o terreno do Baseplate e as zonas fantasmas: a caixa de cada peça no mundo."""
    out = []
    for p in _walk(root):
        size, cf = p.props.get("Size"), p.props.get("CFrame")
        if size is None or cf is None or p.props.get("CanCollide") is False or p.cls not in enxuga.PARTS:
            continue
        half = [sum(abs(cf.r[3 * i + k]) * s / 2 for k, s in enumerate((size.x, size.y, size.z))) for i in range(3)]
        out.append((p.name, [cf.p[i] - half[i] for i in range(3)], [cf.p[i] + half[i] for i in range(3)]))
    return out


# ---------------------------------------------------------------------------- a conta

def test_the_new_plan_follows_one_rule():
    """X abre uma tira de 40 em cada corte (um por zona) e Z empurra 11 para fora o que está além da pista. A ordem nunca troca, e o começo de
    cada zona, as lojas grandes e a linha da água do Config são os números de antes passados pela conta."""
    zones = common.MAP["ZoneCount"]
    assert len(estica.CORTES) == zones == 8
    for n in range(1, zones + 1):
        before = 45 + 200 * (n - 1)
        assert before < estica.CORTES[n - 1] < before + 200, n  # um corte dentro de cada zona de antes
        assert estica.X(before) == world.zone_x0(n), n
    xs = [estica.X(-300 + 0.5 * k) for k in range(4200)]
    assert all(b > a for a, b in zip(xs, xs[1:])) and estica.X(45) == 45 and estica.X(-200) == -200
    assert [estica.Z(z) for z in (0, 18, -18, 24, -24, 28)] == [0, 18, -18, 35, -35, 39]
    assert estica.Z(80, mar=True) == common.TERRAIN["Shore"] == 92 and shops.EDGE == estica.Z(24)
    for sid, (zone, start) in estica.LOJAS.items():
        assert common.SHOPS[sid] == (zone, estica.X(45 + start) - 45), sid
    assert common.MAP["AvenueWidth"] == 48 and common.MAP["ZoneLength"] == 240


# ---------------------------------------------------------------------------- as travessas

def test_nothing_stands_in_the_side_streets(roots):
    """Da calçada da avenida até o fim de cada braço, nada que colide entra na rua nem na calçada da travessa: nem prédio, nem cerca, nem enfeite do
    bairro. O que é dela (o meio-fio, a árvore da calçada, o que mora no fim) fica fora dos 14 de asfalto."""
    solid = [(name, *box) for name, g in _groups(roots) for box in _solid_boxes(g)]
    assert any(name.startswith("Shops/") for name, *_ in solid)
    for n, T in travessas.TRAVESSAS.items():
        for side in (1, -1):
            lo, hi = sorted((side * travessas.CORNER, side * (T["ends"][side] - 18.0)))
            for group, name, a, b in solid:
                if b[1] < 0.75 or a[1] > 12 or name in ("Zone", f"Zone{n}") or group == "FallbackGround":
                    continue  # o chão, o que passa por cima e as caixas invisíveis das zonas
                mine = group == f"Travessa{n}"
                reach = travessas.HALF - 1.0 if mine else travessas.MOUTH
                inside = a[0] < T["x"] + reach and b[0] > T["x"] - reach and a[2] < hi and b[2] > lo
                assert not inside, (n, side, group, name, [round(v, 1) for v in (*a, *b)])


def test_each_zone_ends_its_street_in_its_own_way(mapa):
    """"e nao sao todas iguais e no mesmo estilo": o que mora no fim das travessas (os modelos a até 24 studs dele) muda de zona para zona, e os dois
    braços não têm o mesmo comprimento."""
    seen = {}
    for n, T in travessas.TRAVESSAS.items():
        street = next(c for c in mapa.children if c.name == f"Travessa{n}")
        assert abs(T["ends"][1] - T["ends"][-1]) >= 20, n
        ends = set()
        for m in _walk(street):
            ghost = next((c for c in m.children if c.name == "Anchor"), None)
            if m.attributes.get("Model3D") and ghost is not None:
                x, _, z = ghost.props["CFrame"].p
                if math.hypot(x - T["x"], abs(z) - T["ends"][1 if z > 0 else -1]) <= 24 and not m.attributes["Model3D"].startswith("RuaMeioFio"):
                    ends.add(m.attributes["Model3D"])
        ends -= {"Banco"}  # o banco de sentar tem em toda parte
        assert ends or n == 4, n  # (na Cidade Neon o fim é o poste apagado e os anéis de neon)
        assert frozenset(ends) not in seen, (n, seen.get(frozenset(ends)), ends)
        seen[frozenset(ends)] = n
    assert len({travessas.ENDS[n] for n in travessas.TRAVESSAS}) == len(travessas.TRAVESSAS) == OPEN


# ---------------------------------------------------------------------------- a avenida

def test_white_lines_between_the_lanes(mapa):
    """Duas pistas de cada mão, com a linha branca tracejada no meio delas (|z| = 12): os dois lados iguais, traços no asfalto e sem colisão, até a
    barreira. Eles param nas bocas das travessas, nas faixas de pedestre e na lombada."""
    dashes = [p for p in _walk(mapa) if p.name == "LaneDash"]
    spots = {side: sorted(p.props["CFrame"].p[0] for p in dashes if p.props["CFrame"].p[2] * side > 0) for side in (1, -1)}
    assert min(len(xs) for xs in spots.values()) >= 28
    for x in set(spots[1]) ^ set(spots[-1]):  # os dois lados iguais: um traço só falta de um lado onde há um remendo
        assert any(abs(x - q[1]) <= world.LANES["long"] / 2 + 5.5 for q in travessas.ROADSIDE["patches"]), x
    busy = [(shops.center_x(sid), decor.CROSSWALK_HALF) for sid in common.SHOPS if common.SHOPS[sid][0] <= OPEN]
    busy += [(x, travessas.HALF) for x, _ in travessas.mouths()] + [(x, 1.5) for x in travessas.ROADSIDE["bumps"]]
    for p in dashes:
        (x, y, z), size = p.props["CFrame"].p, p.props["Size"]
        assert abs(z) == world.LANES["z"] == 12.0 and p.props["CanCollide"] is False and p.props["CanQuery"] is False
        assert y - size.y / 2 == pytest.approx(world.ROAD, abs=1e-6) and size.y <= 0.06 and x + size.x / 2 < world.BARRIER_X
        assert all(abs(x - at) >= half + size.x / 2 for at, half in busy), x
    for xs in spots.values():  # onde falta um traço tem um motivo
        for a, b in zip(xs, xs[1:]):
            why = [x for x, _ in busy if a < x < b] + [q[1] for q in travessas.ROADSIDE["patches"] if a < q[1] < b]
            assert b - a <= world.LANES["every"] + 1e-6 or why, (a, b)


def test_the_bank_square_opens_to_the_sidewalk(roots):
    """A boca da praça do Banco (travessas.BANK) não tem poste, banco, lixeira nem placa na calçada."""
    B = travessas.BANK
    x0, x1 = B["gate"]
    for group, g in _groups(roots):
        for name, a, b in _solid_boxes(g):
            if b[1] < 0.75 or a[1] > 12 or name.startswith("Zone"):
                continue
            inside = a[0] < x1 and b[0] > x0 and a[2] < -travessas.WALK0 and b[2] > -travessas.WALK1
            assert not inside, (group, name, a, b)


def _hits(eye, spot, box):
    """O segmento do olho ao ponto (menos o finalzinho) cruza a caixa girada (meio, giro, meio-lados)?"""
    p, r, half = box
    near, far = 0.0, 0.985
    for k in range(3):
        axis = (r[k], r[3 + k], r[6 + k])
        o = sum((eye[i] - p[i]) * axis[i] for i in range(3))
        v = sum((spot[i] - eye[i]) * axis[i] for i in range(3))
        if abs(v) < 1e-9:
            if abs(o) > half[k]:
                return False
            continue
        t0, t1 = sorted(((-half[k] - o) / v, (half[k] - o) / v))
        near, far = max(near, t0), min(far, t1)
        if near > far:
            return False
    return True


def _names(roots):
    """{loja: [pontos do nome no mundo]}: a placa da frente das lojinhas e o nome em letras gigantes das lojas grandes."""
    stats, out = rows(), {}
    for sid, shop in ((s.name, s) for f in roots if f.name in ("Shops", "SmallShops") for s in f.children):
        if sid in small_shops.SHOPS:
            for p in _walk(shop):
                texts = [t.props.get("Text") for g in p.children if g.cls == "SurfaceGui" for t in g.children if t.cls == "TextLabel"]
                if small_shops.SHOPS[sid]["sign"] in texts and sid not in out:
                    (x, y, z), size = p.props["CFrame"].p, p.props["Size"]
                    front = z - math.copysign(size.z / 2 + 0.1, z)
                    out[sid] = [(x + 16.0 * (a / 40 - 0.5), y + size.y * 0.8 * (b / 2 - 0.5), front) for a in range(41) for b in range(3)]
        elif sid in letreiros.LETREIROS:
            ghost = next(c for c in next(c for c in shop.children if c.name == f"Placa{sid}").children if c.name == "Anchor")
            cf, row = ghost.props["CFrame"], stats[letreiros.model_name(sid)]
            for a in range(21):
                for v in (2.5, 6.0, 9.5):
                    q = (row["min"][0] * 0.8 + (row["max"][0] - row["min"][0]) * 0.8 * a / 20, v, row["min"][2])
                    out.setdefault(sid, []).append(tuple(cf.p[i] + sum(cf.r[3 * i + k] * q[k] for k in range(3)) for i in range(3)))
    return out


def test_the_shop_names_show_from_the_middle_of_the_road(roots, mapa):
    """Quem vem da praça pelo meio da pista lê o nome de cada loja: de 100 a 20 studs antes dela, nenhum poste, árvore ou placa da calçada risca mais
    que um pedacinho do nome (o nome das lojinhas é baixo: os postes foram para o vão entre as lojas, world.FOR_THE_NAMES)."""
    names = _names(roots)
    assert set(names) == set(small_shops.SHOPS) | set(letreiros.LETREIROS)
    walls = []
    for g in mapa.children:
        if g.name in ("Zones", "FallbackGround", "Checker"):
            continue
        for p in _walk(g):
            size, cf = p.props.get("Size"), p.props.get("CFrame")
            if size is None or cf is None or p.props.get("Transparency", 0) >= 0.6 or p.cls not in enxuga.PARTS or max(size.x, size.y, size.z) > 60:
                continue
            if 1.0 < cf.p[1] + size.y / 2 and 18 < abs(cf.p[2]) < 40:
                walls.append((p.name, (cf.p, cf.r, (size.x / 2, size.y / 2, size.z / 2)), math.hypot(size.x, size.z) / 2))
    for sid, spots in names.items():
        cx, side = sum(q[0] for q in spots) / len(spots), math.copysign(1, spots[0][2])
        near = [(name, box, r) for name, box, r in walls if box[0][2] * side > 0 and cx - 110 < box[0][0] < cx + 25]
        for dx, enough in ((-100, 0.72), (-80, 0.8), (-60, 0.9), (-40, 0.9), (-20, 0.9)):
            eye = (cx + dx, 9.0, 0.0)
            hidden = [q for q in spots if any(_hits(eye, q, box) for _, box, _ in near)]
            assert 1 - len(hidden) / len(spots) >= enough, (sid, dx, round(1 - len(hidden) / len(spots), 2))


# ---------------------------------------------------------------------------- o lugar enxuto

def test_the_lean_place_only_drops_blocks_nobody_reaches():
    """O enxuga.lean tira do arquivo do lugar só a versão em blocos do que já tem o modelo no ar e fica atrás dos muros, ou é miudeza em que
    ninguém esbarra (enxuga.MIUDO): nenhuma Hitbox, nada que colide e mais nada da área de jogo. E só sai inteira, com a âncora, a miudeza das
    zonas fechadas que a tela nunca chega a desenhar (enxuga.unseen): pequena, parada e a mais de 195 studs do muro da obra."""
    common.reset()
    roots = world.build_world(build.read_asset_ids())
    live = enxuga.live_models()
    holders = [(m, list(_walk(m))) for r in roots for m in _walk(r) if m.cls == "Model" and m.attributes.get("Model3D")]
    wall = common.MAP["AvenueStartX"] + common.MAP["ActiveZones"] * common.MAP["ZoneLength"]
    before = sum(1 for r in roots for _ in _walk(r))
    gone = enxuga.lean(roots)
    assert gone > 1800
    left, taken = 0, 0
    here = {id(i) for r in roots for i in _walk(r)}
    away = [(m, kids) for m, kids in holders if id(m) not in here]
    holders = [(m, kids) for m, kids in holders if id(m) in here]
    assert 10 <= len(away) <= 40, len(away)
    for m, kids in away:
        name, x = m.attributes["Model3D"], next(c for c in m.children if c.name == "Anchor").props["CFrame"].p[0]
        assert name in live and x > wall + 170 + 25, (name, x)  # o alcance do Config.Details, com a folga dele
        scale = m.attributes.get("Model3DScale", 1)
        scale = scale if isinstance(scale, (int, float)) else max(scale.x, scale.y, scale.z)
        assert max(rows()[name]["size"]) * scale <= 5 and not any(k.startswith("Pivot_") for k in m.attributes), name
        assert all(c.name != "Hitbox" for c in kids) or name.startswith("Pedra"), name
        taken += len(kids)
    for m, kids in holders:
        ghost, now = next(c for c in m.children if c.name == "Anchor"), {id(c) for c in _walk(m)}  # toda âncora fica
        out = [c for c in kids if id(c) not in now]
        taken += len(out)
        if not out:
            left += 1
            continue
        name, (x, _, z) = m.attributes["Model3D"], ghost.props["CFrame"].p
        assert name in live, name  # sem o modelo no ar, os blocos são o que se vê
        assert all(c.name not in enxuga.KEEP and c.props.get("CanCollide") is False for c in out if c.cls in enxuga.PARTS), name
        assert enxuga.out_of_reach(x, z) or (name in enxuga.MIUDO and not any(c.name == "Hitbox" for c in kids)), (name, x, z)
    assert before - sum(1 for r in roots for _ in _walk(r)) == taken and left > 800  # nada mais saiu do mapa
