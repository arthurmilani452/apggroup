"""Cidade Neon caprichada (fase 3, Task 21; spec A.6e e A.6h): asfalto molhado com poças, telões, letreiros com moldura do
Blender (LetreiroNeon), hologramas nos telhados, holofotes, vapor dos bueiros, barraquinhas de lanche, carros voadores, os
outdoors de poste (Outdoor) e o varal de luzes (VaralLuz) em todo o mapa. Os modelos do Blender ficam em art/blender/Neon.py,
as medidas em builder/neon.py, e o que se mexe roda na tela de cada jogador (StarterPlayerScripts/WorldLife.luau).

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Neon)."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import buildings  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import neon  # noqa: E402
import neon_chao  # noqa: E402
import props  # noqa: E402
import shops  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
from common import RNG  # noqa: E402
from decor import B, C, D, FLOOR, frame, rod, sign  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import BLENDER, PENDING_MODELS, _edge_points, _in_hitbox, _islands, _walk_inst, rows  # noqa: E402
from test_builder import PART_CLASSES  # noqa: E402
from test_construcoes import _anchor_box, _color, _geom, _isolated, _parts_of, _same_draws  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(AVENIDA, "src")
CLIENT = os.path.join(SRC, "StarterPlayer", "StarterPlayerScripts")
SHARED = os.path.join(SRC, "ReplicatedStorage", "Shared")
TELAS = os.path.join(AVENIDA, "art", "neon", "telas")
ZONE4 = world.zone_x0(4), world.zone_x0(5)
NEON = common.ZONE_COLORS[4][1:]


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _pos(p):
    return p.props["CFrame"].p


def _size(p):
    s = p.props["Size"]
    return s.x, s.y, s.z


def _rgb(p):
    c = p.props["Color"]
    return c.r, c.g, c.b


def _ghost(m):
    return next(p for p in m.children if p.name == "Anchor").props["CFrame"]


def _yaw(cf):
    return math.degrees(math.atan2(cf.r[2], cf.r[8]))


def _in_zone4(x):
    return ZONE4[0] <= x <= ZONE4[1]


def _anchors(root, names):
    return [m for m in _walk(root) if m.cls == "Model" and m.attributes.get("Model3D") in names]


def _aabb(p):
    """(min, max) da peça no mundo (qualquer giro)."""
    (x, y, z), (sx, sy, sz), r = _pos(p), _size(p), p.props["CFrame"].r
    half = [abs(r[3 * i]) * sx / 2 + abs(r[3 * i + 1]) * sy / 2 + abs(r[3 * i + 2]) * sz / 2 for i in range(3)]
    return [c - h for c, h in zip((x, y, z), half)], [c + h for c, h in zip((x, y, z), half)]


@pytest.fixture(scope="module")
def mapa():
    """O Map gerado (com os IDs de imagem de verdade, Shared/AssetIds.luau), as âncoras e os IDs."""
    common.reset()
    ids = build.read_asset_ids()
    mp = world.build_world(ids)[0]
    return mp, list(common.ANCHORS), ids


def _zone4(mp):
    return next(c for c in mp.children if c.name == "Zone4Decor")


# ---------------------------------------------------------------------------- asfalto molhado e poças

def test_wet_asphalt_in_the_neon_city(mapa):
    """A pista é uma faixa só (da boca da avenida ao fim da zona 8, de sarjeta a sarjeta, topo em 0,12), em uma peça Avenue por zona aberta
    (cada uma com o asfalto dela, travessas.ZONES) e uma para as fechadas: a da Cidade Neon (zona 4, exatamente) molhada, com Reflectance
    0,25; as outras secas."""
    mp, _, _ = mapa
    pieces = sorted((p for p in mp.children if p.name == "Avenue"), key=lambda p: _pos(p)[0])
    spans = [(_pos(p)[0] - _size(p)[0] / 2, _pos(p)[0] + _size(p)[0] / 2) for p in pieces]
    cuts = [world.zone_x0(n) for n in range(1, common.MAP["ActiveZones"] + 2)] + [world.X0 + common.MAP["AvenueLength"]]
    assert cuts[3:5] == [*ZONE4]
    assert [(round(a, 3), round(b, 3)) for a, b in spans] == list(zip(cuts, cuts[1:])), spans
    for p, (a, b) in zip(pieces, spans):
        assert _size(p)[2] == 2 * travessas.ASPHALT and _pos(p)[2] == 0 and _pos(p)[1] + _size(p)[1] / 2 == pytest.approx(world.ROAD)
        wet = a == ZONE4[0]
        assert p.props.get("Reflectance", 0) == (pytest.approx(neon.WET["reflect"]) if wet else 0), (a, b)


def _flat_tops(mp):
    """(nome, topo, retângulo xz) de cada peça visível que não é redonda (o que pode ficar coplanar com uma poça)."""
    out = []
    for p in _walk(mp):
        if p.cls not in PART_CLASSES or p.props.get("Transparency", 0) >= 1:
            continue
        lo, hi = _aabb(p)
        out.append((p.name, hi[1], (lo[0], hi[0], lo[2], hi[2]), p))
    return out


def test_puddles_on_the_wet_road(mapa):
    """Poças (Puddle): discos finos de Glass com Reflectance 0,5 na pista da Cidade Neon, sem colisão, toque nem consulta, sem
    sombra; nenhuma em cima de faixa, tracejado, halo, faixa de pedestre ou bueiro, nem uma na outra; e o topo de cada uma
    a pelo menos 0,02 do topo de qualquer peça embaixo ou em volta (sem cintilar)."""
    mp, _, _ = mapa
    puddles = [p for p in _walk(mp) if p.name == "Puddle" and p.cls == "Part"]
    assert len(puddles) == neon.PUDDLES["count"], len(puddles)
    road = [p for p in mp.children if p.name == "Avenue"]
    others = [t for t in _flat_tops(mp) if t[0] != "Puddle"]
    marks = {"LaneLine", "LaneGlow", "Dash", "DashGlow", "Zebra", "Manhole", "ManholeHole", "BumpStripe", "SlowText", "RoadArrowShaft", "RoadArrowHead",
             "RoadPatchTar", "Stud", "CornerRoad"}
    for p in puddles:
        x, y, z = _pos(p)
        h, d, _ = _size(p)
        r = d / 2
        assert p.props["Shape"].value == common.CYL and abs(p.props["CFrame"].r[3]) == pytest.approx(1)  # disco deitado
        assert p.props["Material"].value == common.M["Glass"] and p.props["Reflectance"] == pytest.approx(0.5)
        assert 0 < p.props.get("Transparency", 0) < 1 and h <= 0.03
        assert neon.PUDDLES["d"][0] <= d <= neon.PUDDLES["d"][1]
        for flag in ("CanCollide", "CanTouch", "CanQuery", "CastShadow"):
            assert p.props.get(flag) is False, flag
        assert _in_zone4(x - r) and _in_zone4(x + r) and abs(z) + r <= travessas.LINE - 2.0, (x, z)
        bottom, top = y - h / 2, y + h / 2
        assert bottom > world.ROAD and top - world.ROAD >= 0.02
        for name, t, (x0, x1, z0, z1), q in others:
            near_x = max(x0 - x, 0, x - x1)
            near_z = max(z0 - z, 0, z - z1)
            if math.hypot(near_x, near_z) >= r:
                continue  # não encosta
            assert name not in marks, (name, round(x, 1), round(z, 1))
            assert q in road or abs(t - top) >= 0.02, (name, t, top)
        for q in puddles:
            if q is not p:
                assert math.hypot(_pos(q)[0] - x, _pos(q)[2] - z) > r + _size(q)[1] / 2, "poças encostadas"


# ---------------------------------------------------------------------------- telões e letreiros

def _towers(z4):
    return [m for m in z4.children if m.cls == "Model" and m.name == "NeonTower"]


def _tower_frame(t):
    """(centro x, centro z, lado, w, h, d, escala, nome) do prédio, pela peça Tower e pela âncora."""
    body = next(p for p in t.children if p.name == "Tower")
    (x, _, z), (w, h, d) = _pos(body), _size(body)
    return x, z, (1 if z > 0 else -1), w, h, d, t.attributes.get("Model3DScale", 1), t.attributes["Model3D"]


def test_screens_on_the_facades(mapa):
    """Telões: SCREEN_COUNT peças Screen na fachada (para a pista) dos prédios de neon da frente, cada uma com o SurfaceGui
    da frente e um ImageLabel, o atributo Screens (as chaves tela_1 a tela_6, separadas por vírgula; a Vida no mapa troca a
    imagem a cada 3 s) e a primeira imagem já posta (o ID do Shared/AssetIds). A tela fica na frente das lajes do modelo,
    dentro da largura do prédio, acima da altura dos outdoors (que ficam na frente dos prédios), fora do letreiro de
    bandeira, sem outro prédio na frente (mais perto da pista, cobrindo a tela); nada colide."""
    mp, _, ids = mapa
    z4 = _zone4(mp)
    screens = [p for p in _walk(z4) if p.name == "Screen" and p.cls == "Part"]
    assert len(screens) == neon.SCREEN_COUNT
    towers = [_tower_frame(t) for t in _towers(z4)]
    blades = [p for p in _walk(z4) if p.name == "BladeSign"]
    for p in screens:
        keys = p.attributes["Screens"].split(",")
        assert len(keys) >= 3 and set(keys) <= set(neon.SCREENS), keys
        (gui,) = [g for g in p.children if g.cls == "SurfaceGui"]
        assert gui.props["Face"].value == decor.FACE_FRONT
        (img,) = [i for i in gui.children if i.cls == "ImageLabel"]
        if keys[0] in ids:
            assert img.props["Image"].url == ids[keys[0]]
        for flag in ("CanCollide", "CanTouch", "CanQuery"):
            assert p.props.get(flag) is False, flag
        x, y, z = _pos(p)
        tx, tz, side, w, h, d, s, _ = min(towers, key=lambda t: math.hypot(t[0] - x, t[1] - z))
        lo, hi = _aabb(p)
        plates = tz - side * (d / 2 + buildings.PLATE_OUT * s)  # a frente das lajes do modelo
        back = hi[2] if side > 0 else lo[2]  # a face de trás da tela (a do lado do prédio)
        assert (plates - back) * side >= 0.05, "a tela entra nas lajes"
        assert lo[0] > tx - w / 2 and hi[0] < tx + w / 2 and lo[1] > FLOOR + 4 and hi[1] < FLOOR + h - 3
        assert lo[1] > FLOOR + neon.MODELS["Outdoor"]["box"][1][1] + 1, "o outdoor da frente esconde a tela"
        assert _yaw(p.props["CFrame"]) % 360 == pytest.approx(0 if side > 0 else 180)  # a frente (-Z) para a pista
        for b in blades:
            blo, bhi = _aabb(b)
            assert any(hi[a] <= blo[a] or lo[a] >= bhi[a] for a in range(3)), "tela no letreiro"
        for ox, oz, oside, ow, oh, od, _, _ in towers:  # nenhum prédio mais perto da pista na frente da tela (da rua se vê)
            if oside == side and abs(oz) < abs(tz) and ox - ow / 2 < hi[0] and ox + ow / 2 > lo[0]:
                assert FLOOR + oh <= lo[1], ("prédio na frente da tela", (round(ox), round(oz)), (round(x), round(z)))


def test_blade_signs_get_the_letreiro_frame(mapa):
    """Os letreiros de bandeira (BladeSign: HOTEL, CINEMA, LANCHES...) ficam cada um numa âncora LetreiroNeon com as 2 faixas
    de neon: o centro da placa no centro da âncora, o +X do modelo para a pista (-X nas lajes), Color_Neon = a cor do neon e
    Blink = "Neon" (a Vida no mapa pisca); o texto do jogo continua na placa, dos dois lados, e nada colide."""
    mp, _, _ = mapa
    holders = _anchors(_zone4(mp), {"LetreiroNeon"})
    # eram 6, um por prédio da frente; desde 25/12 cada fachada tem no máximo um letreiro forte (builder/neon_chao.py); o prédio do LANCHES deu
    # lugar à Pé de Vento em 27/12 (a loja de tênis, builder/small_shops.py): ficou este, dos dois lados da placa
    assert sorted(i.props["Text"] for m in holders for i in _walk(m) if i.cls == "TextLabel") == ["HOTEL", "HOTEL"]
    for m in holders:
        (board,) = [p for p in m.children if p.name == "BladeSign"]
        strips = [p for p in m.children if p.name == "BladeNeon"]
        assert len(strips) == 2 and len([g for g in board.children if g.cls == "SurfaceGui"]) == 2
        g = _ghost(m)
        assert g.p == pytest.approx(_pos(board))
        side = 1 if g.p[2] > 0 else -1
        assert (g.r[0], g.r[3], g.r[6]) == pytest.approx((0, 0, -side), abs=1e-6)  # o +X do modelo sai para a pista
        assert m.attributes["Color_Neon"] == _rgb(strips[0]) and m.attributes["Blink"] == "Neon"
        assert not any(p.props.get("CanCollide", True) for p in _walk(m) if p.cls == "Part" and p.name != "Anchor")


# ---------------------------------------------------------------------------- telhados: hologramas e holofotes

def _roof(towers, x, z):
    """O prédio debaixo de (x, z) (dentro da pegada do corpo), ou None."""
    for t in towers:
        tx, tz, _, w, _, d, _, _ = t
        if abs(x - tx) <= w / 2 and abs(z - tz) <= d / 2:
            return t
    return None


def test_holograms_on_three_roofs(mapa):
    """3 hologramas (Holograma1, 2 e 3: diamante, raio e estrela), cada um no telhado de um prédio de neon da frente (dentro
    da pegada, em cima do telhado do modelo), com o Holo que gira (Spin) e flutua (Hover) em volta do eixo Y, o translúcido
    (Alpha_Holo e Alpha_Feixe) e sem Hitbox; nada colide."""
    mp, _, _ = mapa
    z4 = _zone4(mp)
    towers = [_tower_frame(t) for t in _towers(z4)]
    holos = _anchors(z4, set(neon.HOLOGRAMS))
    assert sorted(m.attributes["Model3D"] for m in holos) == list(neon.HOLOGRAMS)
    used = set()
    for m in holos:
        name = m.attributes["Model3D"]
        g = _ghost(m)
        t = _roof(towers, g.p[0], g.p[2])
        assert t is not None and t[:2] not in used, name
        used.add(t[:2])
        assert g.p[1] == pytest.approx(FLOOR + t[4] + neon.ROOF_SPOT["top"] * t[6], abs=1e-6)
        assert m.attributes["Spin"] == neon.spin_attribute(name) == "Holo:8"
        assert m.attributes["Hover"] == neon.hover_attribute(name) == "Holo:0.6"
        point, axis = neon.SPIN[name]["Holo"]
        assert m.attributes["Pivot_Holo"].y == pytest.approx(point[1]) and m.attributes["Axis_Holo"].y == pytest.approx(1)
        assert m.attributes["Alpha_Holo"] == pytest.approx(0.3) and m.attributes["Alpha_Feixe"] == pytest.approx(0.65)
        parts = [p for p in _walk(m) if p.cls == "Part"]
        assert not any(p.name == "Hitbox" for p in parts)
        assert not any(p.props.get("CanCollide", True) for p in parts if p.name != "Anchor")


def test_searchlights_on_four_roofs(mapa):
    """4 holofotes (Holofote) no telhado de 4 prédios de neon diferentes, cada um com o atributo Sky (o ângulo de saída, em
    graus: a Vida no mapa varre o céu com o feixe), o Attachment Beam na boca do canhão (na âncora) e a cabeça que gira
    (Pivot_Cabeca, Axis_Cabeca); sem Hitbox."""
    mp, _, _ = mapa
    z4 = _zone4(mp)
    towers = [_tower_frame(t) for t in _towers(z4)]
    spots = _anchors(z4, {"Holofote"})
    assert len(spots) == neon.SPOT_COUNT
    roofs = set()
    phases = set()
    for m in spots:
        g = _ghost(m)
        t = _roof(towers, g.p[0], g.p[2])
        assert t is not None, g.p
        roofs.add(t[:2])
        assert g.p[1] == pytest.approx(FLOOR + t[4] + neon.ROOF_SPOT["top"] * t[6], abs=1e-6)
        assert isinstance(m.attributes["Sky"], (int, float))
        phases.add(m.attributes["Sky"])
        anchor_part = next(p for p in m.children if p.name == "Anchor")
        (beam,) = [a for a in anchor_part.children if a.cls == "Attachment" and a.name == "Beam"]
        scale = m.attributes.get("Model3DScale", 1)
        assert scale == pytest.approx(neon.SPOT_SCALE * t[6])  # aparece da rua: maior que o desenho, na escala do prédio
        assert beam.props["CFrame"].p == pytest.approx((0, neon.SPOT["pivot"] * scale, 0))
        assert m.attributes["Axis_Cabeca"].y == pytest.approx(1)
        assert not any(p.name == "Hitbox" for p in _walk(m))
    assert len(roofs) == neon.SPOT_COUNT and len(phases) == neon.SPOT_COUNT


# ---------------------------------------------------------------------------- bueiros com vapor

def test_neon_manholes_steam(mapa):
    """Os bueiros da Cidade Neon (o aro, Manhole) têm o atributo Steam (a Vida no mapa solta o vapor iluminado); os das
    outras zonas não."""
    mp, _, _ = mapa
    rims = [p for p in _walk(mp) if p.name == "Manhole" and p.cls == "Part"]
    steam = [p for p in rims if p.attributes.get("Steam")]
    assert steam and all(_in_zone4(_pos(p)[0]) for p in steam)
    assert all(p.attributes.get("Steam") for p in rims if _in_zone4(_pos(p)[0]))


# ---------------------------------------------------------------------------- barraquinhas

def test_food_stalls_off_the_paths(mapa):
    """As barraquinhas de lanche (BarracaLanche) da Cidade Neon, viradas para a pista, logo depois da calçada (o gerador põe 4; desde 25/12
    ficam 2, para haver menos letreiro: uma na calçada e a do beco do Arcade, virada para a travessa: builder/neon_chao.py): só a Hitbox (o
    balcão) colide; a Hitbox fica fora da pista e da calçada (a 1 stud dela), fora da frente das faixas de pedestre (com 2 de
    folga), longe das lojas e dos pilares dos arcos, e não encosta em nada que colide; o letreiro LANCHES é do jogo (a
    chave NEON_SNACKS), Color_Toldo e Color_Neon repintam o toldo e o neon, e Blink pisca o neon."""
    mp, _, _ = mapa
    stalls = _anchors(_zone4(mp), {"BarracaLanche"})
    assert neon.STALL_COUNT == 4 and len(stalls) == 2
    solid = []
    for p in _walk(mp):
        if p.cls in PART_CLASSES and p.props.get("CanCollide", True) is not False and p.name != "Anchor":
            solid.append(p)
    crossings = [shops.center_x(sid) for sid in common.SHOPS]
    for m in stalls:
        hits = [p for p in m.children if p.name == "Hitbox"]
        assert len(hits) == 1
        (hit,) = hits
        assert hit.props.get("CanTouch") is False and hit.props.get("CanQuery", True) is True
        assert not any(p.props.get("CanCollide", True) for p in _walk(m) if p.cls == "Part" and p.name not in ("Hitbox", "Anchor"))
        lo, hi = _aabb(hit)
        g = _ghost(m)
        side = 1 if g.p[2] > 0 else -1
        alley = math.hypot(g.p[0] - neon_chao.STALL[0], g.p[2] - neon_chao.STALL[1]) < 0.1
        assert _yaw(g) % 360 == pytest.approx(neon_chao.STALL[2] % 360 if alley else 0 if side > 0 else 180)
        assert min(abs(lo[2]), abs(hi[2])) >= world.WALK1 + 1.0 and _in_zone4(lo[0]) and _in_zone4(hi[0]), (lo, hi)
        for cx in crossings:
            assert hi[0] <= cx - decor.CROSSWALK_HALF - 2 or lo[0] >= cx + decor.CROSSWALK_HALF + 2, cx
        for sid in common.SHOPS:
            fx, fz, fw, fd = shops.footprint(sid)
            assert hi[0] < fx - fw / 2 - 2 or lo[0] > fx + fw / 2 + 2 or hi[2] < fz - fd / 2 - 2 or lo[2] > fz + fd / 2 + 2, sid
        for n in range(1, common.MAP["ZoneCount"] + 1):
            assert hi[0] <= world.zone_x0(n) - 8 or lo[0] >= world.zone_x0(n) + 8, n
        for q in solid:
            if q is hit:
                continue
            qlo, qhi = _aabb(q)
            if qhi[1] < 0.5:
                continue  # chão, calçada
            assert any(hi[a] + 1.0 <= qlo[a] or lo[a] - 1.0 >= qhi[a] for a in (0, 2)), (q.name, _pos(q))
        sign_ = next(p for p in _walk(m) if p.name == "StallSign")
        labels = [t for g_ in sign_.children if g_.cls == "SurfaceGui" for t in g_.children]
        assert [t.attributes.get("TextKey") for t in labels] == ["NEON_SNACKS"]
        assert set(m.attributes) >= {"Color_Toldo", "Color_Neon"} and m.attributes["Blink"] == "Neon"


# ---------------------------------------------------------------------------- outdoors

def test_billboards_are_outdoor_anchors(mapa):
    """Os outdoors de poste da Cidade Neon viram âncoras Outdoor: a tela (Billboard) com o texto do jogo no mesmo lugar, o
    -Z do modelo para a pista, Color_Tela = a cor do painel, Color_Neon = a do neon, Blink no neon; só a Hitbox (o poste
    de antes) colide e nenhuma peça Billboard* fica solta na zona."""
    mp, _, _ = mapa
    z4 = _zone4(mp)
    outs = _anchors(z4, {"Outdoor"})
    assert len(outs) == 2  # eram 4: os dois que tapavam a fachada de um prédio com letreiro saíram (25/12, builder/neon_chao.py)
    for m in outs:
        board = next(p for p in m.children if p.name == "Billboard")
        strip = next(p for p in m.children if p.name == "BillboardNeon")
        post = next(p for p in m.children if p.name == "BillboardPost")
        g = _ghost(m)
        side = 1 if g.p[2] > 0 else -1
        assert g.p == pytest.approx((_pos(board)[0], FLOOR, _pos(board)[2]))
        assert _yaw(g) % 360 == pytest.approx(0 if side > 0 else 180)
        assert m.attributes["Color_Tela"] == _rgb(board) and m.attributes["Color_Neon"] == _rgb(strip)
        assert m.attributes["Blink"] == "Neon"
        (hit,) = [p for p in m.children if p.name == "Hitbox"]
        assert _pos(hit) == pytest.approx(_pos(post)) and _size(hit) == pytest.approx(_size(post))
        assert not any(p.props.get("CanCollide", True) for p in _walk(m) if p.cls == "Part" and p.name not in ("Hitbox", "Anchor"))
    loose = [p.name for p in z4.children if p.cls == "Part" and p.name.startswith("Billboard")]
    assert loose == []


def _contrast(a, b):
    """O contraste da WCAG entre duas cores de 0 a 255 (3 é o mínimo da letra grande)."""
    def lum(c):
        return sum(k * (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), (x / 255 for x in c)))
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_billboards_tell_jokes_in_pt_and_en(mapa):
    """Cada outdoor traz um recado engraçado diferente (neon.OUTDOOR_JOKES: três linhas curtas, com a chave do Strings, em PT e EN), na
    letra gordinha dos títulos, branca com borda escura (se lê em qualquer cor de tela). Nada de "24H", "ZAP!" ou "NEON" soltos (#91)."""
    mp, _, _ = mapa
    with open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8") as f:
        text = f.read()
    halves = text[text.index("pt = {"):text.index("en = {")], text[text.index("en = {"):]
    pt, en = ({k: v.replace("\\n", "\n") for k, v in re.findall(r'^\t\t(OUTDOOR_\w+) = "([^"]*)"', half, re.M)} for half in halves)
    assert pt == {key: said for said, key in neon.OUTDOOR_JOKES} and set(en) == set(pt)
    for said in [*pt.values(), *en.values()]:
        assert said.count("\n") == 2 and max(map(len, said.split("\n"))) <= 14, said
    keys = []
    for m in _anchors(_zone4(mp), {"Outdoor"}):
        board = next(p for p in m.children if p.name == "Billboard")
        (label,) = [i for i in _walk(board) if i.cls == "TextLabel"]
        keys.append(label.attributes["TextKey"])
        assert label.props["Text"] == pt[keys[-1]] and label.props["Font"].value == decor.FONT_FAT
        ink, (stroke,) = label.props["TextColor3"], [i for i in label.children if i.cls == "UIStroke"]
        assert _contrast([v * 255 for v in (ink.r, ink.g, ink.b)], [v * 255 for v in _rgb(stroke)]) >= 12 and stroke.props["Thickness"] >= 3, keys[-1]
    assert len(keys) == 2 and len(set(keys)) == 2, keys


# ---------------------------------------------------------------------------- varal de luzes

def _varal_holders(root):
    return _anchors(root, {"VaralLuz"})


def test_string_lights_are_varal_anchors(mapa):
    """Todo varal de luzes do mapa (props.string_lights) é feito de âncoras VaralLuz: nenhuma lâmpada nem cabo fica solto, cada
    trecho tem 4 lâmpadas e o Color_Lampada1..4 delas (as cores de hoje), a âncora no meio da corda do trecho, inclinada ao
    longo dela (o X do modelo na corda), esticada no X (a corda / VARAL["length"]) e no Y (a queda / VARAL["sag"])."""
    mp, _, _ = mapa
    holders = _varal_holders(mp)
    # só no beco do Arcade, de parede a parede: os da avenida, de poste a poste, saíram a pedido do dono (27/12: "aquelas luz que estao nos postes")
    assert len(holders) == 3
    inside = {id(p) for m in holders for p in _walk(m)}
    loose = [p.name for p in _walk(mp) if p.name in ("LightBulb", "LightCable") and id(p) not in inside]
    assert loose == []
    for m in holders:
        bulbs = [p for p in m.children if p.name == "LightBulb"]
        cables = [p for p in m.children if p.name == "LightCable"]
        assert len(bulbs) == neon.VARAL["bulbs"] and len(cables) == 2
        assert [m.attributes[f"Color_Lampada{k}"] for k in range(1, 5)] == [_rgb(b) for b in bulbs]
        ends = []
        for c in cables:
            (x, y, z), length, r = _pos(c), _size(c)[0], c.props["CFrame"].r
            ends.append([(x - r[0] * length / 2, y - r[3] * length / 2, z - r[6] * length / 2),
                         (x + r[0] * length / 2, y + r[3] * length / 2, z + r[6] * length / 2)])
        p0, p1 = min((e for pair in ends for e in pair), key=lambda q: (q[0], q[2])), \
            max((e for pair in ends for e in pair), key=lambda q: (q[0], q[2]))
        chord = [p1[i] - p0[i] for i in range(3)]
        length = math.sqrt(sum(c * c for c in chord))
        g = _ghost(m)
        assert g.p == pytest.approx([(p0[i] + p1[i]) / 2 for i in range(3)], abs=1e-3)
        xaxis = (g.r[0], g.r[3], g.r[6])
        assert abs(sum(xaxis[i] * chord[i] for i in range(3)) / length) == pytest.approx(1, abs=1e-6)
        s = m.attributes["Model3DScale"]
        assert s.x == pytest.approx(length / neon.VARAL["length"], abs=1e-4) and s.z == pytest.approx(1)
        joint = min(ends[0], key=lambda q: min(math.dist(q, e) for e in ends[1]))  # a ponta que os 2 cabos dividem
        sag = (p0[1] + p1[1]) / 2 - joint[1]  # a queda do meio do trecho, embaixo do meio da corda
        assert s.y == pytest.approx(sag / neon.VARAL["sag"], rel=0.05)


def _old_string_lights(parent, p0, p1, colors, sag=2.2, bulbs=8):
    """Cópia literal do props.string_lights em blocos de antes da Task 21 (e967bac)."""
    pts = []
    n = 4
    for k in range(n + 1):
        t = k / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t - sag * 4 * t * (1 - t), p0[2] + (p1[2] - p0[2]) * t))
    for a, b in zip(pts, pts[1:]):
        rod(parent, "LightCable", a, b, 0.12, (30, 30, 40), "Metal", shadow=False)
    for k in range(bulbs):
        t = (k + 0.5) / bulbs
        x = p0[0] + (p1[0] - p0[0]) * t
        z = p0[2] + (p1[2] - p0[2]) * t
        y = p0[1] + (p1[1] - p0[1]) * t - sag * 4 * t * (1 - t) - 0.45
        B(parent, "LightBulb", x, y, z, 0.65, colors[k % len(colors)], "Neon", exact=True)


VARAIS = [((705, 13.2, 21.4), (695, 13.2, -21.4), [(1, 2, 3), (4, 5, 6), (7, 8, 9), (10, 11, 12)], 2.2, 8),
          ((705, 13.2, 21.4), (735, 13.2, -21.4), [(10, 11, 12), (7, 8, 9), (4, 5, 6), (1, 2, 3)], 2.6, 9)]


@pytest.mark.parametrize("seed", [1, 7, 20261215])
def test_string_lights_draw_the_same(seed):
    """O varal novo sorteia o mesmo que o de antes (a cor de cada trecho de cabo), na mesma ordem; com 8 lâmpadas põe os
    mesmos blocos de antes (o cabo e as lâmpadas nos mesmos lugares e cores), só que dentro das âncoras; com 9, 8 lâmpadas
    nas cores de antes, na ordem."""
    for p0, p1, cols, sag, n in VARAIS:
        a, b = _same_draws(lambda p: props.string_lights(p, p0, p1, cols, sag, n), lambda p: _old_string_lights(p, p0, p1, cols, sag, n), seed)
        assert a == b, n
    p0, p1, cols, sag, n = VARAIS[0]
    common.RNG.seed(seed)
    got = _isolated(lambda p: props.string_lights(p, p0, p1, cols, sag, n))
    common.RNG.seed(seed)
    want = _isolated(lambda p: _old_string_lights(p, p0, p1, cols, sag, n))
    blocks = [p for p in _parts_of(got) if p.name != "Anchor"]
    assert sorted((_geom(p), _color(p)) for p in blocks) == sorted((_geom(p), _color(p)) for p in _parts_of(want))
    p0, p1, cols, sag, n = VARAIS[1]
    got = _isolated(lambda p: props.string_lights(p, p0, p1, cols, sag, n))
    bulbs = sorted((p for p in _parts_of(got) if p.name == "LightBulb"), key=lambda p: -_pos(p)[2])
    assert [_color(p) for p in bulbs] == [cols[k % 4] for k in range(8)]


# ---------------------------------------------------------------------------- o resto da zona 4 sorteia o mesmo

def _old_neon_tower(m, cx, cz, side, name, s, neon_, blade=None):
    """Cópia literal do world.neon_tower de antes da Task 21 (e967bac), sem a âncora do prédio (que não mudou)."""
    from rbxlx import Inst as I
    f = -side
    ry = 0 if side > 0 else 180
    W, H, Dp = buildings.MODELS[name]["body"]
    w, h, d = W * s, H * s, Dp * s
    zf = cz + f * d / 2
    L = frame(cx, cz, ry)
    hold = I("Model", "NeonTower")
    body = (34, 34, 50)
    c1, c2 = RNG.sample(neon_, 2)
    lit = RNG.choice(world.WINDOW_LIT)
    D(hold, "Tower", cx, FLOOR + h / 2, cz, w, h, d, body, "Concrete")
    bot, top = 4.0, h - 3.0
    D(hold, "TowerWindows", cx, FLOOR + (bot + top) / 2, zf + f * 0.15, w - 2.4, top - bot, 0.2, lit, "Neon", exact=True, shadow=False)
    floors = max(2, int((top - bot) // 5))
    for k in range(floors + 1):
        y = FLOOR + bot + k * (top - bot) / floors
        if k == floors:
            D(hold, "TowerNeonBand", cx, y, zf + f * 0.45, w - 1.6, 1.4, 0.3, c1, "Neon", exact=True, shadow=False)
        else:
            D(hold, "TowerSlab", cx, y, zf + f * 0.45, w - 1.6, 1.4, 0.3, (46, 46, 64), "Concrete", shadow=False)
    cols = max(2, int(w // 6))
    for k in range(1, cols):
        x = cx - (w - 2.4) / 2 + k * (w - 2.4) / cols
        D(hold, "TowerMullion", x, FLOOR + (bot + top) / 2, zf + f * 0.435, 0.7, top - bot, 0.23, (46, 46, 64), "Concrete", shadow=False)
    x, z = L(-(w / 2 + 0.15), -d / 2 + 1.2)
    D(hold, "CornerNeon", x, FLOOR + h / 2, z, 0.3, h - 4, 0.6, c2, "Neon", exact=True, shadow=False)
    D(hold, "RoofBox", cx - w / 4, FLOOR + h + 1.2, cz, 5, 2.4, 5, (50, 50, 66), "Metal")
    D(hold, "RoofSign", cx + w / 5, FLOOR + h + 2.05, zf - f * 2.5, w * 0.45, 4, 0.6, c1, "Neon", exact=True)
    C(hold, "Antenna", cx - w / 4, FLOOR + h + 2.4 + 4, cz, 8, 0.35, (160, 160, 170), "Metal", shadow=False)
    B(hold, "AntennaLight", cx - w / 4, FLOOR + h + 10.6, cz, 0.8, (255, 60, 80), "Neon", exact=True)
    m.add(hold)
    if blade:
        text, key = blade
        k = RNG.choice((-1, 1))
        bx = cx + k * (W / 2 - buildings.BLADE_INSET) * s
        by = FLOOR + min(h - 6, RNG.uniform(10, 16))
        bz = zf + f * (buildings.PLATE_OUT * s + 3.0)
        sign(m, "BladeSign", bx, by, bz, 6.0, 2.6, 0.5, (24, 22, 36), text, c2, ry=90, key=key, back=True, shadow=True)
        for dy in (-1.45, 1.45):
            D(m, "BladeNeon", bx, by + dy, bz, 0.6, 0.3, 6.2, c2, "Neon", exact=True, shadow=False)


def _old_billboard(m, x, z, side, text, neon_):
    """Cópia literal do outdoor em blocos do world.biome_neon de antes da Task 21 (e967bac)."""
    c = RNG.choice(neon_)
    D(m, "BillboardPost", x, FLOOR + 7, z + side * 0.9, 1, 14, 1, (60, 60, 75), "Metal", solid=True, shadow=True)
    D(m, "BillboardFrame", x, FLOOR + 17, z + side * 0.4, 16, 7, 0.4, (40, 40, 52), "Metal", shadow=True)
    sign(m, "Billboard", x, FLOOR + 17, z, 15, 6, 0.4, c, text, (255, 255, 255), ry=0 if side > 0 else 180)
    D(m, "BillboardNeon", x, FLOOR + 13.35, z - side * 0.05, 16.2, 0.3, 0.5, RNG.choice(neon_), "Neon", exact=True, shadow=False)


@pytest.mark.parametrize("seed", [1, 7, 20261215])
def test_neon_helpers_draw_the_same(seed):
    """O prédio de neon com o letreiro na âncora LetreiroNeon e o outdoor na âncora Outdoor sorteiam o mesmo que os blocos de
    antes, na mesma ordem (o mapa é semeado)."""
    cases = [
        (lambda p: world.neon_tower(p, 700, 60, 1, "PredioNeon1", 1.1, NEON, blade=("HOTEL", "NEON_HOTEL")),
         lambda p: _old_neon_tower(p, 700, 60, 1, "PredioNeon1", 1.1, NEON, blade=("HOTEL", "NEON_HOTEL"))),
        (lambda p: world.neon_tower(p, 700, -80, -1, "PredioNeon2", 0.9, NEON, blade=("CINEMA", "NEON_CINEMA")),
         lambda p: _old_neon_tower(p, 700, -80, -1, "PredioNeon2", 0.9, NEON, blade=("CINEMA", "NEON_CINEMA"))),
        (lambda p: world.neon_tower(p, 700, 150, 1, "PredioNeon2", 1.0, NEON), lambda p: _old_neon_tower(p, 700, 150, 1, "PredioNeon2", 1.0, NEON)),
        (lambda p: props.billboard(p, 703, -36, -1, "ZAP!", NEON), lambda p: _old_billboard(p, 703, -36, -1, "ZAP!", NEON)),
        (lambda p: props.billboard(p, 770, 52, 1, "24H", NEON), lambda p: _old_billboard(p, 770, 52, 1, "24H", NEON)),
    ]
    for k, (new, old) in enumerate(cases):
        a, b = _same_draws(new, old, seed)
        assert a == b, k


def test_neon_helpers_keep_the_blocks():
    """Os blocos de antes continuam (nome, lugar, tamanho e cor): o letreiro dentro da âncora LetreiroNeon, o outdoor dentro da
    âncora Outdoor (mais as luminárias novas em cima); a Hitbox do outdoor é o poste que colidia e nenhum bloco colide."""
    for new, old in (
            (lambda p: world.neon_tower(p, 700, -80, -1, "PredioNeon2", 0.9, NEON, blade=("CINEMA", "NEON_CINEMA")),
             lambda p: _old_neon_tower(p, 700, -80, -1, "PredioNeon2", 0.9, NEON, blade=("CINEMA", "NEON_CINEMA"))),
            (lambda p: props.billboard(p, 703, -36, -1, "ZAP!", NEON), lambda p: _old_billboard(p, 703, -36, -1, "ZAP!", NEON))):
        common.RNG.seed(5)
        got = _isolated(new)
        common.RNG.seed(5)
        want = _isolated(old)
        mine = [(_geom(p), _color(p)) for p in _parts_of(got) if p.name not in ("Hitbox", "Anchor")]
        before = [(_geom(p), _color(p)) for p in _parts_of(want) if p.name not in ("Hitbox", "Anchor")]
        for b in before:
            assert b in mine, b[0][0]
        extra = [g[0] for g, c in mine if (g, c) not in before]
        assert set(extra) <= {"BillboardLamp"}, extra
        solid = sorted(_geom(p)[1:] for p in _parts_of(want) if p.props.get("CanCollide", True) is not False
                       and p.name.startswith("Billboard"))
        hits = sorted(_geom(p)[1:] for p in _parts_of(got) if p.name == "Hitbox" and not _in_tower(p, got))
        assert hits == solid
        assert not any(p.props.get("CanCollide", True) for p in _parts_of(got) if p.name not in ("Hitbox", "Anchor"))


def _in_tower(p, root):
    return any(p in list(_walk_inst(m)) for m in _walk_inst(root) if m.cls == "Model" and m.name == "NeonTower")


def _old_biome_neon(m, pl, x0):
    """Cópia do world.biome_neon de antes da Task 21 (e967bac), com o prédio e o outdoor de antes."""
    pal = common.ZONE_COLORS[4]
    neon_ = pal[1:]
    s = pl.spot(x0, 18, 18, 120, 180, 1, 4.0, xpad=60)
    if s:
        props.neon_spire(m, *s)
    s = pl.spot(x0, 36, 16, 27, 50, 1, 2.0, xpad=24)
    if s:
        x, z = s
        props.parking_lines(m, x - 16.25, x + 16.25, z - 7, z + 7, 5)
        for k in range(5):
            if k != 2:
                props.car(m, x - 13 + k * 6.5, z + 0.5, 180)
    blades = list(world.BLADES)
    RNG.shuffle(blades)
    for side in (-1, 1):
        for row, n, (wa, wb), (da, db), (ha, hb), (zlo, zhi), margin in (
                ("front", 5, (18, 26), (16, 22), (26, 56), (30, 120), 2.0), ("back", 3, (22, 30), (20, 26), (40, 70), (125, 240), 3.0)):
            for _ in range(n):
                w, d, h = RNG.uniform(wa, wb), RNG.uniform(da, db), RNG.uniform(ha, hb)
                name = buildings.tower_model("neon", w, h)
                k, (w, h, d) = buildings.fit(name, h)
                s = pl.spot(x0, w + 3, d + 3, zlo, zhi, side, margin, xpad=18)
                if s:
                    _old_neon_tower(m, s[0], s[1], side, name, k, neon_, blade=(blades.pop() if blades else None) if row == "front" else None)
        for text in RNG.sample(["24H", "ZAP!", "$$$", "NEON", "★★★"], 2):
            s = pl.spot(x0, 16, 3, 30, 70, side, 2.0)
            if s:
                _old_billboard(m, s[0], s[1], side, text, neon_)
        for _ in range(3):
            s = pl.spot(x0, 1.4, 1.4, 27, 80, side, 1.5)
            if s:
                c = RNG.choice(neon_)
                D(m, "NeonSignPost", s[0], FLOOR + 1.5, s[1], 0.4, 3, 0.4, (60, 60, 75), "Metal")
                D(m, "NeonSign", s[0], FLOOR + 5, s[1], 1.2, 4, 0.3, c, "Neon", exact=True, ry=RNG.choice((0, 90)))
        for _ in range(4):
            s = pl.spot(x0, 2, 2, 26, 110, side, 0.5)
            if s:
                D(m, "Crate", s[0], FLOOR + 0.6, s[1], 1.2, 1.2, 1.2, (50, 50, 66), "Metal", ry=RNG.uniform(0, 90))


def test_neon_city_layout_unchanged():
    """Tudo o que a Cidade Neon tinha fica onde estava (o mesmo sorteio): os prédios, os letreiros, os outdoors, as placas, os
    caixotes, a torre de TV e o estacionamento; o que é novo vem depois (e ocupa o que sobrou)."""
    def run(fn):
        common.RNG.seed(common.SEED * 10 + 4)
        pl = world.Placer()
        for sid in common.SHOPS:
            pl.reserve(*shops.footprint(sid))
        for n in range(1, common.MAP["ZoneCount"] + 1):
            pl.reserve(world.zone_x0(n), 26, 8, 8)
            pl.reserve(world.zone_x0(n), -26, 8, 8)
        return _isolated(lambda p: fn(p, pl, world.zone_x0(4)))

    old = run(_old_biome_neon)
    new = run(world.biome_neon)
    keep = {"Tower", "TowerWindows", "RoofSign", "BladeSign", "BladeNeon", "Billboard", "BillboardPost", "BillboardFrame",
            "BillboardNeon", "NeonSign", "NeonSignPost", "Crate", "SpireBase", "CarBody", "ParkingLine"}
    want = sorted((_geom(p), _color(p)) for p in _parts_of(old) if p.name in keep)
    got = sorted((_geom(p), _color(p)) for p in _parts_of(new) if p.name in keep)
    assert want and got == want


# ---------------------------------------------------------------------------- carros voadores

def test_sky_routes(mapa):
    """Os carros voadores: a pasta SkyRoutes da Cidade Neon com as rotas (Route1...) de pontos fantasmas (P1, P2... na ordem,
    invisíveis, sem colisão, toque nem consulta), cada rota com a velocidade (Speed) e a cor do carro (Color_Body); lá no alto
    (acima de 30) e longe dos prédios, da torre de TV e dos hologramas (a linha entre dois pontos não passa a menos de 6 de
    nenhum, contando a antena)."""
    mp, _, _ = mapa
    z4 = _zone4(mp)
    (folder,) = [c for c in z4.children if c.name == "SkyRoutes"]
    assert folder.cls == "Folder"
    routes = [r for r in folder.children if r.name.startswith("Route")]
    assert len(routes) == len(neon.SKY_ROUTES) >= 3
    obstacles = []
    for t in _towers(z4):
        tx, tz, _, w, h, d, _, _ = _tower_frame(t)
        obstacles.append((tx - w / 2, tx + w / 2, tz - d / 2, tz + d / 2, FLOOR + h + 14))
    spire = next(m for m in z4.children if m.name == "NeonSpire")
    sx, _, sz = next(p for p in spire.children if p.name == "SpireBase").props["CFrame"].p
    obstacles.append((sx - 8, sx + 8, sz - 8, sz + 8, 130))
    for r in routes:
        pts = sorted((p for p in r.children if p.cls == "Part"), key=lambda p: int(p.name[1:]))
        assert [p.name for p in pts] == [f"P{k}" for k in range(1, len(pts) + 1)] and len(pts) >= 4
        assert r.attributes["Speed"] > 0 and len(r.attributes["Color_Body"]) == 3
        for p in pts:
            assert p.props.get("Transparency") == 1 and p.props.get("CanCollide") is False
            assert p.props.get("CanTouch") is False and p.props.get("CanQuery") is False
            assert _pos(p)[1] > 30
        xyz = [_pos(p) for p in pts]
        for a, b in zip(xyz, xyz[1:] + xyz[:1]):
            for k in range(41):
                t = k / 40
                x, y, z = (a[i] + (b[i] - a[i]) * t for i in range(3))
                for x0, x1, z0, z1, top in obstacles:
                    near = math.hypot(max(x0 - x, 0, x - x1), max(z0 - z, 0, z - z1))
                    assert near >= 6 or y >= top + 6, (r.name, round(x), round(y), round(z))


# ---------------------------------------------------------------------------- âncoras e orçamento

def test_neon_anchors_only_hitboxes_collide(mapa):
    """Em toda âncora da Task 21 só a Hitbox colide (CanTouch desligado, CanQuery ligado); os blocos não colidem."""
    mp, _, _ = mapa
    found = _anchors(mp, set(neon.MODELS))
    assert {m.attributes["Model3D"] for m in found} == set(neon.MODELS) - {"CarroVoador"}
    for m in found:
        for p in _walk(m):
            if p.cls not in PART_CLASSES or p.name == "Anchor":
                continue
            if p.name == "Hitbox":
                assert p.props.get("CanCollide", True) and p.props.get("CanTouch") is False and p.props.get("CanQuery", True)
            else:
                assert p.props.get("CanCollide") is False, (m.attributes["Model3D"], p.name)


def test_flying_cars_fit_the_view_budget(mapa):
    """R-A16b com os carros voadores (só na tela, fora do common.ANCHORS): a vista da Cidade Neon (as âncoras a até 300 do
    centro da zona e as bases a até 300) mais um CarroVoador por rota fica abaixo dos 600.000 triângulos do test_leve (eram 450.000,
    com a Arcade e a Relojoaria quase vazias por dentro)."""
    _, anchors, _ = mapa
    stats = rows()
    cx = (ZONE4[0] + ZONE4[1]) / 2
    view = sum(stats[n]["triangles"] for n, (x, _, z), _, _ in anchors if n not in PENDING_MODELS and math.hypot(x - cx, z) <= 300)
    view += len(neon.SKY_ROUTES) * stats["CarroVoador"]["triangles"]
    assert view <= 600000, view


# ---------------------------------------------------------------------------- a tabela e os modelos do Blender

def _block_builders():
    half = neon.VARAL["length"] / 2
    return {
        **{name: (lambda m, k=k: props.hologram(m, k, 0, 0.0, 0, 0)) for k, name in enumerate(neon.HOLOGRAMS, 1)},
        "BarracaLanche": lambda m: props.food_stall(m, 0, 0, 0, (255, 111, 181), y0=0.0),
        "LetreiroNeon": lambda m: props.neon_blade(m, 0, 0, 0, "HOTEL", "NEON_HOTEL", (46, 230, 214), 1),
        # um varal de 4 lâmpadas: um trecho só, sem inclinar, na escala 1 (a corda de length, caindo sag)
        "VaralLuz": lambda m: props.string_lights(m, (-half, 0.0, 0), (half, 0.0, 0), [(1, 2, 3)] * 4, neon.VARAL["sag"], 4),
        "Outdoor": lambda m: props.billboard(m, 0, 0, 1, "ZAP!", NEON, y0=0.0),
        "Holofote": lambda m: props.searchlight(m, 0, 0.0, 0, 0, 0.0),
    }


def test_neon_block_boxes_are_the_table():
    """As caixas de neon.MODELS são as da versão em blocos de hoje, no frame da âncora (o modelo fica no lugar e no tamanho
    dela), e as Hitboxes da tabela são as que o ajudante põe."""
    for name, make in _block_builders().items():
        ms = [m for m in _walk_inst(_isolated(make)) if m.cls == "Model" and m.attributes.get("Model3D") == name]
        assert ms, name
        m = ms[0]
        lo, hi = _anchor_box(m)
        want = neon.MODELS[name]["box"]
        assert [*lo, *hi] == pytest.approx([*want[0], *want[1]], abs=0.002), (name, [round(v, 4) for v in (*lo, *hi)])
        g = _ghost(m)
        hits = sorted(tuple(round(v, 3) for v in (h.props["CFrame"].p[0] - g.p[0], h.props["CFrame"].p[1] - g.p[1],
                                                  h.props["CFrame"].p[2] - g.p[2], *_size(h))) for h in m.children if h.name == "Hitbox")
        want_hits = sorted(tuple(round(v, 3) for v in b[:6]) for b in neon.solid_boxes(name))
        assert hits == want_hits, (name, hits)


SLACK = 0.15  # tamanho e cada lado da caixa do modelo a até 15% do tamanho em blocos (no mínimo 0,3 stud)
WALK = 6.0  # até esta altura o jogador anda e esbarra


def test_neon_models_stats():
    """models.json: os modelos de neon.MODELS do Neon.py, com a Pivot, até o limite de triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], os rótulos que a âncora repinta, gira ou deixa translúcidos (uma peça só deles), neon
    onde brilha, e a caixa da versão em blocos (x e z dentro da folga; a altura até `tall` vezes a dos blocos)."""
    stats = rows()
    for name, spec in neon.MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Neon)"
        assert row.get("script") == "Neon.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == spec["tris"] and row["triangles"] <= spec["tris"] <= 2500, (name, row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        labels = [p.split("_")[0] for p in painted]
        for label in (*spec["colors"], *neon.ALPHAS.get(name, {}), *neon.SPIN.get(name, {})):
            assert label in labels, (name, label, painted)
        for label in spec["colors"]:
            assert labels.count(label) == 1, (name, label, painted)
        assert any(p.endswith("_Neon") for p in painted), (name, "sem neon")
        blo, bhi = spec["box"]
        for axis in range(3):
            size = bhi[axis] - blo[axis]
            slack = max(SLACK * size, 0.3)
            if axis == 1 and blo[1] >= 0:
                assert -0.15 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
                assert 0.8 * bhi[1] <= row["max"][1] <= spec["tall"] * bhi[1] + 0.3, f"{name}: altura {row['max'][1]}"
                continue
            assert abs(row["size"][axis] - size) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} ({size:.2f})"
            for got, w, side in ((row["min"][axis], blo[axis], "min"), (row["max"][axis], bhi[axis], "max")):
                assert abs(got - w) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {w}, folga {slack:.2f})"
    for name in neon.HOLOGRAMS:
        assert any(p.startswith("Holo_") and p.endswith("_Neon") for p in stats[name]["parts"]), name
    for k in range(1, 5):
        assert any(p.startswith(f"Lampada{k}_") and p.endswith("_Neon") for p in stats["VaralLuz"]["parts"])


def test_neon_spin_axes_in_models_json():
    """O Holo dos hologramas e a Cabeca do holofote giram em volta do eixo que o gerador põe na âncora (spin_axes)."""
    stats = rows()
    for name, spins in neon.SPIN.items():
        got = stats[name].get("spin_axes", {})
        assert set(got) == set(spins), (name, got)
        for label, (point, axis) in spins.items():
            assert got[label]["point"] == pytest.approx(list(point), abs=1e-3) and got[label]["axis"] == pytest.approx(list(axis))


def _neon_models():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Neon
    return {m.name: m for m in Neon.build()}


def test_neon_shells_closed_and_facing_out():
    """Toda forma dos modelos de neon é fechada (sem aresta solta) e com as faces para fora; o Neon está no build_all."""
    built = _neon_models()
    import build_all

    assert "Neon" in build_all.SCRIPTS
    assert set(built) == set(neon.MODELS)
    bad = []
    for m in built.values():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                if any(len(e.link_faces) != 2 for f in island for e in f.edges):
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


def test_neon_models_fit_their_hitboxes():
    """Review Focus 3: o que a barraquinha e o outdoor têm na altura de quem anda (acima de 0,8, até WALK) fica dentro da
    Hitbox (0,35 de folga), menos os rótulos `loose` (os postes finos e as lanternas, a comida no balcão); e cada Hitbox chega no
    modelo."""
    built = _neon_models()
    for name, spec in neon.MODELS.items():
        boxes = [b[:7] for b in neon.solid_boxes(name)]
        if not boxes:
            continue
        cos = [c for g in built[name].groups.values() if g["label"] != "Pivot" and g["label"] not in spec["loose"]
               for c in _edge_points(g["bm"])]
        out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos if 0.8 < c.y <= WALK
               and not any(_in_hitbox(c, b, 0.35, 0.3) for b in boxes)]
        assert out == [], (name, len(out), out[:6])
        for b in boxes:
            assert [c for c in cos if _in_hitbox(c, b, 0.4, 0.0)], (name, b)


def test_neon_text_faces_sit_behind_the_block_faces():
    """Raios de fora para dentro numa grade sobre cada área de texto do jogo (o letreiro de bandeira dos dois lados, o
    outdoor e o letreiro da barraquinha): o primeiro que o raio acerta no modelo é a face dele, 0,1 atrás da face da peça em
    blocos, em toda a área (nem buraco, nem nada na frente do texto)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    built = _neon_models()
    for name, spec in neon.MODELS.items():
        trees = [BVHTree.FromBMesh(g["bm"]) for k, g in built[name].groups.items() if k[0] != "Pivot"]
        for axis, face, inward, (u0, u1), (v0, v1) in spec["text"]:
            n = 0 if axis == "x" else 2
            other = 2 if axis == "x" else 0
            for i in range(9):
                for j in range(5):
                    p = [0.0, 0.0, 0.0]
                    p[other] = u0 + 0.25 + (u1 - u0 - 0.5) * i / 8
                    p[1] = v0 + 0.25 + (v1 - v0 - 0.5) * j / 4
                    p[n] = face - inward * 1.0
                    d = [0.0, 0.0, 0.0]
                    d[n] = float(inward)
                    hits = [h[0][n] for h in (t.ray_cast(Vector(p), Vector(d), 3.0) for t in trees) if h[0] is not None]
                    assert hits, f"{name}: sem face do modelo atrás do texto em {p}"
                    first = min(hits) if inward > 0 else max(hits)
                    assert abs(first - (face + inward * 0.1)) <= 0.01, f"{name}: face em {first:.3f} sob o texto em {p}"


def test_neon_moving_parts_turn_about_their_axis():
    """O Holo e a Cabeca são peças só deles (nenhuma outra na mesma MeshPart), com o centro da caixa no eixo (giram sem sair
    do lugar)."""
    from mathutils import Vector

    built = _neon_models()
    for name, spins in neon.SPIN.items():
        m = built[name]
        for label, (point, axis) in spins.items():
            groups = [g for g in m.groups.values() if g["label"] == label]
            assert groups and all(g["labels"] == {label} for g in groups), (name, label)
            p, a = Vector(point), Vector(axis)
            cos = [v.co for g in groups for v in g["bm"].verts]
            lo = Vector([min(c[i] for c in cos) for i in range(3)])
            hi = Vector([max(c[i] for c in cos) for i in range(3)])
            off = (lo + hi) / 2 - p
            assert (off - a * off.dot(a)).length <= 0.15, (name, label, tuple(off))


# ---------------------------------------------------------------------------- envio: modelos, telas e o Config

def test_neon_models_and_screens_uploaded():
    """Cada modelo da Task 21 tem ID no Config.Models e cada tela (art/neon/telas/tela_1..6.png, 512 x 288, desenhadas pelo
    script de lá) tem ID no Shared/AssetIds."""
    from PIL import Image

    config = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    models = dict(re.findall(r"^\t(\w+) = (\d+),$", config.split("Config.Models = {")[1].split("\n}")[0], re.M))
    for name in neon.MODELS:
        assert int(models.get(name, 0)) > 0, f"{name} sem ID no Config.Models"
    ids = build.read_asset_ids()
    for key in neon.SCREENS:
        path = os.path.join(TELAS, key + ".png")
        assert os.path.exists(path), path
        with Image.open(path) as im:
            assert im.size == (512, 288), (key, im.size)
            assert len(set(im.convert("RGB").resize((32, 18)).getdata())) > 20, key  # desenho, não uma cor só
        assert key in ids, f"{key} sem ID no AssetIds"
    assert os.path.exists(os.path.join(TELAS, "desenhar.py"))


# ---------------------------------------------------------------------------- a Vida no mapa (WorldLife)

def _src(*parts):
    return open(os.path.join(*parts), encoding="utf-8").read()


def test_world_life_client():
    """O WorldLife roda na tela de cada jogador (StarterPlayerScripts, ligado pelo ClientMain com os outros do mundo): um laço
    só (Heartbeat), uma tabela de efeitos por atributo (Screens, Hover, Sky, Steam) mais as rotas do céu (SkyRoutes), parado
    longe da câmera (Config.WorldLife.Range) e mais leve com "gráficos baixos" (LowGfx); as contas puras ficam no
    Shared/WorldLifeRules (o spec do Lune confere)."""
    src = _src(CLIENT, "WorldLife.luau")
    assert len(re.findall(r"\.Heartbeat:Connect", src)) == 1
    for attr in ("Screens", "Hover", "Sky", "Steam"):
        assert re.search(rf"^\t{attr} = \{{", src, re.M), attr
    assert "SkyRoutes" in src and "LowGfx" in src and "CurrentCamera" in src and "Config.WorldLife" in src
    assert "WorldLifeRules" in src and os.path.exists(os.path.join(SHARED, "WorldLifeRules.luau"))
    main = _src(CLIENT, "ClientMain.client.luau")
    # revisão final (M1): puro enfeite, carrega num pcall com um substituto vazio (um erro dele não derruba o HUD)
    assert "local worldLifeLoaded, WorldLife = pcall(function()" in main
    assert re.search(r'return require\(script\.Parent:WaitForChild\("WorldLife"\)\)', main)
    assert "WorldLife = { Start = function() end }" in main
    assert "local WorldLife = require(" not in main
    assert re.search(r"WorldLife = WorldLife\.Start,", main)
    config = _src(SHARED, "Config.luau")
    assert re.search(r"^Config\.WorldLife = \{", config, re.M)
    assert re.search(r"ScreenEvery = 3,", config)


# ---------------------------------------------------------------------------- prévia

def test_anchor_tilt_and_preview_export(tmp_path):
    """A âncora aceita a inclinação ao longo do X (tilt, graus, o varal): o frame da Anchor é giro em Y e depois em Z; sem tilt,
    a âncora é a de sempre; a prévia (export.py) manda o tilt (e o yaw certo) da âncora inclinada."""
    import importlib.util
    import json

    import swap
    from rbxlx import write_place

    m = Inst("Model", "Varal")
    swap.anchor(m, "VaralLuz", 1, 2, 3, ry=30, tilt=-6, scale=(1.1, 0.9, 1.0))
    g = _ghost(m)
    want = common.CF.angles(1, 2, 3, 0, math.radians(30), math.radians(-6))
    assert g.r == pytest.approx(want.r) and g.p == pytest.approx((1, 2, 3))
    plain = Inst("Model", "Bench")
    swap.anchor(plain, "Banco", 1, 2, 3, ry=30)
    assert _ghost(plain).r == pytest.approx(common.CF.angles(0, 0, 0, 0, math.radians(30), 0).r)
    place = str(tmp_path / "p.rbxlx")
    write_place(place, [Inst("Lighting", "Lighting"), Inst("Workspace", "Workspace", children=[Inst("Folder", "Map", children=[m, plain])])])
    spec = importlib.util.spec_from_file_location("preview_export", os.path.join(AVENIDA, "tools", "preview", "export.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = str(tmp_path / "m.json")
    mod.export(place, out, bases=False)
    swaps = {s["name"]: s for s in json.load(open(out))["swaps"]}
    assert swaps["VaralLuz"]["yaw"] == pytest.approx(30, abs=1e-3) and swaps["VaralLuz"]["tilt"] == pytest.approx(-6, abs=1e-3)
    assert swaps["Banco"]["yaw"] == pytest.approx(30, abs=1e-3) and "tilt" not in swaps["Banco"]
