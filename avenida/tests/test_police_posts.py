"""Postos policiais e viaturas no mapa (fase 3, parte C, Task 3).

Workspace.Police tem, para cada zona com polícia (2 a 6, nenhuma na 1 nem na praça): o Post_<zona>, uma peça fantasma no chão da
calçada, com o atributo Zone, a até 3 studs de uma pista (Map.Walkways) da mesma zona; e a Viatura_<zona>, a âncora de troca
Viatura na rua junto do meio-fio, com Model3D, Anchor fantasma e Hitbox que colide, que não cobre nenhuma pista (o pedestre não
bate). O corpo de blocos leva duas peças Giroflex de 0,5 stud (atributo Color 1 ou 2) no teto; a tela as pisca (WorldLife, atributo
Siren; a conta pura, SirenLit, no Shared/WorldLifeRules; Config.Police.Post).
"""
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(AVENIDA, "src")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import build  # noqa: E402
import common  # noqa: E402
from test_builder import _attrs, _box, _flag, _kids, _lanes, _name, _prop, _seg_point, _walk  # noqa: E402

ZONES = (2, 3, 4, 5, 6)
SCALE = 1.45  # quantas vezes o modelo do Blender: builder/police.py, Config.Police.Post.Scale e Config.Opening.Scale
_WS = {}


def _read(*path):
    with open(os.path.join(SRC, *path), encoding="utf-8") as f:
        return f.read()


def _ws(tmp_path):
    if "ws" not in _WS:
        root = ET.parse(build.build(str(tmp_path / "policia.rbxlx"))).getroot()
        _WS["ws"] = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    return _WS["ws"]


def _police(tmp_path):
    kids = _kids(_ws(tmp_path))
    assert "Police" in kids, sorted(kids)
    return _kids(kids["Police"])


def test_five_posts_with_zone(tmp_path):
    police = _police(tmp_path)
    posts = {n: p for n, p in police.items() if n.startswith("Post_")}
    assert sorted(posts) == [f"Post_{z}" for z in ZONES]
    for z in ZONES:
        post = posts[f"Post_{z}"]
        assert _attrs(post).get("Zone") == z
        assert not _flag(post, "CanCollide") and _prop(post, "Transparency").text == "1"
    assert not any(_attrs(p).get("Zone") in (0, 1) for p in police.values())
    assert sorted(n for n in police if n.startswith("Viatura_")) == [f"Viatura_{z}" for z in ZONES]


def test_post_next_to_lane_of_its_zone(tmp_path):
    ws = _ws(tmp_path)
    police = _police(tmp_path)
    lanes = _lanes(ws)
    for z in ZONES:
        px, _, pz = _box(police[f"Post_{z}"])[0]
        near = [_seg_point(a, b, px, pz) for _, a, b, zone in lanes if zone == z]
        assert near and min(near) <= 3.0, (z, min(near, default=None))


def test_every_lane_is_on_the_street_side_of_the_limit(tmp_path):
    """Além de Config.Police.Cut.Street (|z|) é dentro de uma loja: ali o policial marca por onde passou e, sem nada a fazer, sai (Game/Police). A ronda
    anda pelas pistas: uma pista além do limite faria dele alguém sempre perdido."""
    street = float(re.search(r"\bCut = \{[^}]*\bStreet = ([\d.]+)", _read("ReplicatedStorage", "Shared", "Config.luau")).group(1))
    far = [(zone, a, b) for _, a, b, zone in _lanes(_ws(tmp_path)) if zone in ZONES and max(abs(a[2]), abs(b[2])) > street - 2]
    assert 30 < street < 36 and not far, (street, far[:4])


def test_zone_6_post_is_by_the_arch_and_out_of_the_way(tmp_path):
    """O posto do Centro Financeiro fica logo depois do arco, do lado +Z (longe da praça do Banco), e a viatura parada na mão certa: para +X, a
    direita de quem chega, como os carros daquele lado. Entre ela e o começo da esquina da travessa sobram mais de 4 studs, e ela não tapa a pista."""
    import travessas
    police = _police(tmp_path)
    px, _, pz = _box(police["Post_6"])[0]
    p, axes, half = _box(_kids(police["Viatura_6"])["Hitbox"])
    assert 1248 < px < 1290 and pz > 24 and p[2] > 0, (px, pz)
    ry = _prop(_kids(police["Viatura_6"])["Anchor"], "CFrame")
    assert float(ry.find("R02").text) == pytest.approx(1.0)  # a frente (+Z do modelo) olha para +X
    corner = travessas.TRAVESSAS[6]["x"] - travessas.MOUTH
    assert corner - (p[0] + half[2]) > 4.0 and p[0] - half[2] > 1245 + 4.0, p  # depois do arco e antes da esquina
    assert p[2] - half[0] > 14.0  # o meio da rua fica livre


def _rect(item):
    """O pé da caixa (centro, eixos, meias medidas no chão)."""
    p, axes, half = _box(item)
    return (p[0], p[2]), [(axes[j][0], axes[j][2]) for j in (0, 2)], (half[0], half[2])


def _inside(rect, x, z, pad=0.0):
    c, (u, v), (hu, hv) = rect
    du, dv = x - c[0], z - c[1]
    return abs(du * u[0] + dv * u[1]) <= hu + pad and abs(du * v[0] + dv * v[1]) <= hv + pad


def test_car_anchor_and_hitbox_clear_of_lanes(tmp_path):
    ws = _ws(tmp_path)
    police = _police(tmp_path)
    lanes = _lanes(ws)
    for z in ZONES:
        car = police[f"Viatura_{z}"]
        attrs = _attrs(car)
        assert attrs["Model3D"] == "Viatura" and attrs.get("Siren") is True
        kids = _kids(car)
        assert {"Anchor", "Hitbox"} <= set(kids)
        anchor, hit = kids["Anchor"], kids["Hitbox"]
        assert not _flag(anchor, "CanCollide") and _prop(anchor, "Transparency").text == "1"
        assert _flag(hit, "CanCollide") and not _flag(hit, "CanTouch") and _flag(hit, "CanQuery")
        # do tamanho do boneco: o teto (3,6 no modelo) na altura da cabeça dele (5,3), e o que colide cobre a carroceria toda
        assert attrs["Model3DScale"] == SCALE and 3.6 * SCALE == pytest.approx(5.3, abs=0.2)
        assert _box(hit)[2][0] * 2 == pytest.approx(4.52 * SCALE, abs=0.1) and _box(hit)[2][2] * 2 == pytest.approx(9.33 * SCALE, abs=0.1)
        rect = _rect(hit)
        for _, a, b, _zone in lanes:  # nenhuma pista (a faixa do pedestre inteira, com o corpo) passa por dentro do carro
            n = 40
            for k in range(n + 1):
                x, zz = a[0] + (b[0] - a[0]) * k / n, a[2] + (b[2] - a[2]) * k / n
                assert not _inside(rect, x, zz, pad=1.0), (z, a, b)
        # o carro está na rua (|z| menor que a meia pista) e perto do posto da zona
        cx, _, cz = _box(hit)[0]
        px, _, pz = _box(police[f"Post_{z}"])[0]
        assert abs(cz) < common.MAP["AvenueWidth"] / 2 and math.hypot(cx - px, cz - pz) < 25.0, (z, cx, cz, px, pz)
        assert (cz > 0) == (pz > 0)


def test_car_blocks_body_has_two_giroflex(tmp_path):
    police = _police(tmp_path)
    for z in ZONES:
        car = police[f"Viatura_{z}"]
        parts = [p for p in car.findall("Item") if _name(p) == "Giroflex"]
        assert len(parts) == 2, z
        assert sorted(_attrs(p).get("Color") for p in parts) == [1, 2]
        for p in parts:
            assert _box(p)[2] == pytest.approx((0.25, 0.25, 0.25))  # 0,5 stud de lado
            assert not _flag(p, "CanCollide")
        names = {_name(p) for p in _walk(car)}
        assert {"CarBody", "CarCabin", "Wheel"} <= names


def test_config_post_and_client_siren():
    config = _read("ReplicatedStorage", "Shared", "Config.luau")
    police = config[config.index("Config.Police = {"):]
    police = police[:police.index("\n}\n")]
    assert re.search(r"Post = \{\s*Flash = 0\.5,\s*Colors = \{ \{ 255, 40, 40 \}, \{ 40, 90, 255 \} \},\s*Light = 9,\s*Scale = 1\.45", police)
    # a mesma viatura na cena de abertura
    assert re.search(r"Scale = \{ Viatura = 1\.45 \}", config[config.index("Config.Opening = {"):]) and SCALE == 1.45
    life = _read("StarterPlayer", "StarterPlayerScripts", "WorldLife.luau")
    block = life[re.search(r"\n\tSiren = \{", life).start():]
    assert "R.SirenLit(" in block and "GetServerTimeNow()" in block and "Config.Police.Post" in life
    assert "R.SirenSide(d.Name" in life  # a busca dos giroflex pelo nome e pelo Color é a conta pura (testada no Lune)
    # a luz só nasce sem "gráficos baixos" e sai quando apaga, dorme ou o giroflex sai do mapa
    assert block.index("if on and not low then") < block.index('Instance.new("PointLight")')
    assert block.count(":Destroy()") >= 1 and "sleep = function" in block and "drop = sirenReset" in block
    assert "low ~= e.low" in block  # ligar os gráficos baixos no meio da corrida tira a luz na hora
    assert 'light:Destroy()' in life[life.index("local function sirenOff"):life.index("-- põe os giroflex")]
    rules = _read("ReplicatedStorage", "Shared", "WorldLifeRules.luau")
    assert "function WorldLifeRules.SirenLit(" in rules and "function WorldLifeRules.SirenSide(" in rules


def test_car_not_over_crosswalk_or_manhole(tmp_path):
    ws = _ws(tmp_path)
    police = _police(tmp_path)
    paint = [p for p in _walk(_kids(ws)["Map"]) if _name(p) in ("Zebra", "Manhole")]
    assert paint
    for z in ZONES:
        rect = _rect(_kids(police[f"Viatura_{z}"])["Hitbox"])
        for p in paint:  # a pintura (de lado alinhado ao mundo) em grade de 0,25: nenhum ponto dela a menos de 0,5 da viatura
            (px, _, pz), _, (hx, _, hz) = _box(p)
            for i in range(int(2 * hx / 0.25) + 1):
                for j in range(int(2 * hz / 0.25) + 1):
                    assert not _inside(rect, px - hx + i * 0.25, pz - hz + j * 0.25, pad=0.5), (z, _name(p), px, pz)
