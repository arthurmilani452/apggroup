"""Praça e Ferro-Velho em 3D (fase 3, Task 26; spec A.9 item 1): o Ferro-Velho (desde 25/12 um ônibus velho que virou loja, o
OnibusSucata do art/blender/FerroVelho.py: o balcão de compra, a porta dobrável, o guindaste com o ímã, a pilha de carros amassados e o
nome em letras 3D nos dois idiomas), o chafariz de 3 níveis com água, a estátua dourada do mascote (personagem original: um
ladrãozinho de desenho com o malote) e os canteiros redondos viram âncoras dos modelos do Blender (art/blender/Praca.py; as
medidas em builder/plaza.py), no lugar e no tamanho dos blocos de hoje, sorteando o mesmo que antes.

O balcão de compra é coisa de jogo: o Model Map.JunkShop e o Attachment PromptPoint na peça Counter (o Economy põe o prompt
nele, o JunkShop da tela mede a distância até ele, o TutorialUI aponta para ele) ficam com o mesmo nome e no mesmo lugar da loja.

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Praca, e FerroVelho)."""
import importlib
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
import plaza  # noqa: E402
import world  # noqa: E402
from common import RNG  # noqa: E402
from decor import B, C, D  # noqa: E402
from rbxlx import CF, Inst, Int  # noqa: E402
from test_blender_models import BLENDER, _edge_points, _in_hitbox, _islands, _walk_inst, rows  # noqa: E402
from test_builder import CONFIG, _attrs, _corners, _flag, _kids, _name, _parts, _pos, _size, _walk, _workspace  # noqa: E402
from test_cadeia_modelos import check_solid  # noqa: E402
from test_construcoes import PART_CLASSES, _anchor_box, _color, _geom, _isolated, _parts_of  # noqa: E402

TOP = world.TOP
JX, JZ = plaza.JUNK["at"]
# os modelos que estão no mapa (o barraco de antes, FerroVelho, continua na tabela só para o Praca.py) e o arquivo de cada um
LIVE = {name: spec for name, spec in plaza.MODELS.items() if name not in plaza.RETIRED}
SCRIPT = {"OnibusSucata": "FerroVelho"}
WAITING = {"OnibusSucata"}  # sem ID enquanto esperam o envio: o mapa mostra os blocos
HOLDERS = {"OnibusSucata": "JunkShop", "Chafariz": "PlazaFountain", "EstatuaMascote": "MascotStatue", "CanteiroPraca": "PlazaPlanter"}
COUNT = {"OnibusSucata": 1, "Chafariz": 1, "EstatuaMascote": 1}  # (as duas floreiras redondas saíram: a praça sem flor e sem arbusto, 25/12)
# a praça nova (25/12): os blocos que o piso (com a vaga do Ferro-Velho) e os bancos novos mostram até o modelo chegar, a laje que segura a pessoa na
# vaga (PlazaBay, conferida à parte) e o que saiu dela
NOVOS = {"PavingRing", "PavingBay", "PlazaBay", "BenchSeat", "BenchBack", "BenchLeg"}
SAIU_MODELO, SAIU_PECA = {"FlowerBed", "Bush", "Bench"}, {"PlazaSpoke", "Planter", "PlanterSoil"}


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    """O Workspace gerado e as âncoras (common.ANCHORS) dele."""
    ws = _workspace(tmp_path_factory.mktemp("praca"))
    return ws, list(common.ANCHORS)


def _xz_box(item):
    """(x0, x1), (z0, z1), y0: a caixa da peça no chão (pelas 8 quinas) e o pé dela."""
    pts = _corners(item)
    return ((min(q[0] for q in pts), max(q[0] for q in pts)), (min(q[2] for q in pts), max(q[2] for q in pts)),
            min(q[1] for q in pts))


def _overlaps(box, area, below):
    """Se a caixa (_xz_box) cruza a área ((x0, x1), (z0, z1)) com o pé abaixo de `below`."""
    (x0, x1), (z0, z1), y0 = box
    return x0 < area[0][1] and area[0][0] < x1 and z0 < area[1][1] and area[1][0] < z1 and y0 < below


def _anchors_of(mp):
    """{modelo da Task 26: [Model de âncora]} no Map."""
    out = {}
    for m in _walk(mp):
        if m.get("class") == "Model" and _attrs(m).get("Model3D") in plaza.MODELS:
            out.setdefault(_attrs(m)["Model3D"], []).append(m)
    return out


# ---------------------------------------------------------------------------- o mapa

def test_plaza_and_junkyard_are_anchors(mapa):
    """O Ferro-Velho (o Map.JunkShop), o chafariz e a estátua são âncoras dos modelos
    deles; só as Hitboxes colidem (CanTouch desligado, CanQuery ligado) e nenhum bloco colide. Nenhuma peça em blocos do
    chafariz, da floreira ou da estátua fica solta, fora da âncora."""
    ws, _ = mapa
    mp = _kids(ws)["Map"]
    found = _anchors_of(mp)
    assert {k: len(v) for k, v in found.items()} == COUNT
    assert found["OnibusSucata"][0] is _kids(mp)["JunkShop"]
    for name, models in found.items():
        for m in models:
            assert _name(m) == HOLDERS[name], (name, _name(m))
            for p in _parts(m):
                if _name(p) == "Hitbox":
                    assert _flag(p, "CanCollide") and not _flag(p, "CanTouch") and _flag(p, "CanQuery"), name
                elif _name(p) != "Anchor":
                    assert not _flag(p, "CanCollide"), (name, _name(p))
    inside = {id(p) for ms in found.values() for m in ms for p in _parts(m)}
    deco = _kids(mp)["PlazaDecor"]
    loose = [_name(p) for p in _parts(deco) if id(p) not in inside
             and (_name(p).startswith(("Fountain", "Statue")) or _name(p) in ("Planter", "PlanterSoil"))]
    assert loose == [], loose


def test_fountain_attribute_and_water(mapa):
    """O chafariz tem o atributo Fountain (a Task 24 põe os jatos nele) e a água translúcida (Alpha_Agua e Alpha_Jato)."""
    ws, _ = mapa
    fountain = _anchors_of(_kids(ws)["Map"])["Chafariz"][0]
    attrs = _attrs(fountain)
    assert attrs["Fountain"] is True
    for label, alpha in plaza.ALPHAS["Chafariz"].items():
        assert attrs[f"Alpha_{label}"] == pytest.approx(alpha), label


def test_statue_stands_on_the_fountain_facing_the_spawn(mapa):
    """A estátua fica em cima da taça do chafariz (a âncora no meio dele, na altura da taça) e olha para o nascimento (+Z, de
    onde o jogador chega); o modelo do chafariz acaba na altura da taça (a estátua pisa nela) e o da estátua começa no chão."""
    ws, anchors = mapa
    spots = {name: (pos, ry) for name, pos, ry, _ in anchors if name in plaza.MODELS}
    (fx, fy, fz), _ = spots["Chafariz"]
    (sx, sy, sz), ry = spots["EstatuaMascote"]
    assert (fx, fy, fz) == pytest.approx((0.0, plaza.FOUNTAIN["top"], 0.0))
    assert (sx, sy, sz) == pytest.approx((0.0, plaza.FOUNTAIN["top"] + plaza.FOUNTAIN["cup"], 0.0))
    assert ry % 360 == pytest.approx(180)  # o -Z do modelo (a frente) vira +Z: o Spawn
    spawn = _kids(_kids(ws)["Map"])["Spawn"]
    assert _pos(spawn)[2] > 0
    stats = rows()
    assert stats["Chafariz"]["max"][1] == pytest.approx(plaza.FOUNTAIN["cup"], abs=0.05)
    assert -0.15 <= stats["EstatuaMascote"]["min"][1] <= 0.05


def test_junkshop_counter_keeps_its_gameplay_place(mapa):
    """O balcão de compra fica no lugar: o Attachment PromptPoint (o único do Ferro-Velho) está no mesmo ponto do quadro da loja de sempre (a loja
    inteira mudou de lugar em 25/12 e em 29/12, para não tampar os painéis de líderes: plaza.JUNK). A peça Counter dele encurtou de 13 para 10 e foi 1,6 para a direita, para a porta do ônibus caber do lado (o deslocamento do ponto na peça
    compensa). O nome em blocos continua com o texto do jogo (TextKey SIGN_JUNKSHOP) e a lâmpada com a luz. Na frente do balcão (até o
    alcance do prompt) não há Hitbox, nem na frente da porta."""
    ws, _ = mapa
    junk = _kids(_kids(ws)["Map"])["JunkShop"]
    counters = [p for p in junk.findall("Item") if _name(p) == "Counter"]
    assert len(counters) == 1
    counter = counters[0]
    assert _pos(counter) == pytest.approx((JX + 1.6, TOP + 1.6, JZ + 1.5)) and _size(counter) == pytest.approx((10, 3.2, 2.4))
    points = [i for i in _walk(junk) if i.get("class") == "Attachment" and _name(i) == "PromptPoint"]
    assert len(points) == 1 and points[0] in counter.findall("Item")
    cf = points[0].find("Properties/CoordinateFrame[@name='CFrame']")
    offset = [float(cf.find(c).text) for c in "XYZ"]
    assert offset == pytest.approx([-1.6, 2.6, 1.4])
    assert [a + b for a, b in zip(_pos(counter), offset)] == pytest.approx([JX, TOP + 4.2, JZ + 2.9])  # o ponto de sempre
    keys = [_attrs(i).get("TextKey") for i in _walk(junk) if i.get("class") == "TextLabel"]
    assert "SIGN_JUNKSHOP" in keys
    assert any(i.get("class") == "PointLight" for i in _walk(junk))
    config = open(CONFIG, encoding="utf-8").read()
    reach = float(re.search(r"ShopPromptDistance = ([\d.]+)", config).group(1))
    front = ((JX - 6.5, JX + 6.5), (JZ + 2.75, JZ + 2.7 + reach))  # x e z na frente do balcão, até o alcance do prompt
    bad = [(_pos(h), _size(h)) for h in _parts(_kids(ws)["Map"]) if _name(h) == "Hitbox" and _overlaps(_xz_box(h), front, 6.0)]
    assert bad == [], ("Hitbox na frente do balcão", bad)
    (x0, x1), _ = plaza.DOOR["x"], plaza.DOOR["y"]
    door = ((JX + x0, JX + x1), (JZ + 0.5, JZ + 0.5 + reach))
    bad = [(_pos(h), _size(h)) for h in _parts(_kids(ws)["Map"]) if _name(h) == "Hitbox" and _overlaps(_xz_box(h), door, 6.0)]
    assert bad == [], ("Hitbox na frente da porta", bad)


def test_magnet_bobs_and_turns(mapa):
    """O ímã do guindaste (Ima) balança no cabo (Hover) e gira devagar (Spin) na tela de cada jogador (a Vida no mapa já
    mexe as âncoras com Hover e Spin no mesmo rótulo): Pivot_Ima e Axis_Ima no topo do cabo, para cima."""
    ws, _ = mapa
    attrs = _attrs(_kids(_kids(ws)["Map"])["JunkShop"])
    assert attrs["Hover"] == plaza.hover_attribute("OnibusSucata") == "Ima:0.4"
    assert attrs["Spin"] == plaza.spin_attribute("OnibusSucata") == "Ima:2"
    point, axis = plaza.SPIN["OnibusSucata"]["Ima"]
    assert attrs["Pivot_Ima"] == pytest.approx(point) and attrs["Axis_Ima"] == pytest.approx(axis)
    life = open(os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts", "WorldLife.luau"), encoding="utf-8").read()
    assert "\tHover = {" in life and 'GetAttribute("Spin")' in life


def test_bus_door_and_name(mapa):
    """A porta dobrável do ônibus: cada folha (PortaA e PortaB) vira um Model com o pivô na dobradiça da borda de fora dela, em pé (a cena de
    entrar dobra as duas). O nome em letras 3D existe nos dois idiomas (NomeEn escondido até a tela trocar), acende à noite, e as lâmpadas do
    trilho correm; o nome em blocos some com a troca (BlockOnly)."""
    ws, _ = mapa
    junk = _kids(_kids(ws)["Map"])["JunkShop"]
    attrs = _attrs(junk)
    (x0, x1), (y0, _) = plaza.DOOR["x"], plaza.DOOR["y"]
    for leaf, edge in (("PortaA", x0), ("PortaB", x1)):
        x, y, z = attrs["Pivot_" + leaf]
        assert abs(x - edge) <= 0.1 and y == pytest.approx(y0) and abs(z - plaza.SHOP_FRONT) <= 0.15, leaf
        assert attrs["Axis_" + leaf] == pytest.approx((0, 1, 0))
    assert attrs["Alpha_NomeEn"] == 1 and attrs["NightGlow"] == "NomePt,NomeEn" and attrs["NightSign"] is True
    assert attrs["Blink"] == "LampA,LampB,LampC" and attrs["BlinkMode"] == "corre"
    row = rows()["OnibusSucata"]
    labels = {p.split("_")[0] for p in row["parts"]}
    assert {"PortaA", "PortaB", "Degrau", "Ima", "Carros", "NomePt", "NomeEn", "LampA", "LampB", "LampC"} <= labels
    assert set(row["languages"]) == {"Pt", "En"} and not [n for n in labels if n.endswith(("Pt", "En")) and n not in ("NomePt", "NomeEn")]
    guis = [i for i in _walk(junk) if i.get("class") == "SurfaceGui"]
    assert guis and all(_attrs(g).get("BlockOnly") is True for g in guis)


def test_spawn_and_the_way_out_stay_clear(mapa):
    """Nenhuma Hitbox onde o jogador nasce (o Spawn e 1 stud em volta), nem no caminho da praça para a avenida (de x = 12 até
    a boca da avenida, |z| até 12); as Hitboxes novas da Task 26 ficam longe dos caminhos das bases (o test_builder confere
    os caminhos de fora da praça)."""
    ws, _ = mapa
    mp = _kids(ws)["Map"]
    spawn = _kids(mp)["Spawn"]
    sx, _, sz = _pos(spawn)
    ssx, _, ssz = _size(spawn)
    pad = ((sx - ssx / 2 - 1, sx + ssx / 2 + 1), (sz - ssz / 2 - 1, sz + ssz / 2 + 1))
    way = ((12.0, common.MAP["AvenueStartX"] - 1.0), (-12.0, 12.0))
    bad = []
    for h in (p for p in _parts(mp) if _name(p) == "Hitbox"):
        box = _xz_box(h)
        if _overlaps(box, pad, 10.0):
            bad.append(("spawn", _pos(h)))
        if _overlaps(box, way, 10.0):
            bad.append(("avenida", _pos(h)))
    assert bad == [], bad


def test_task26_anchors_stay_lean(mapa):
    """A praça é a vista mais cheia (R-A16c): os modelos dela somam até 18.000 triângulos no mapa (a malha das 2 floreiras é a mesma), e cada
    um fica no limite dele. Eram 15.000 com o barraco (limite 6.000); o ônibus que entrou no lugar dele tem limite de 9.000."""
    _, anchors = mapa
    stats = rows()
    total = sum(stats[name]["triangles"] for name, *_ in anchors if name in LIVE)
    assert total <= 18000, total
    for name, spec in LIVE.items():
        assert stats[name]["triangles"] <= spec["tris"], name


def test_plaza_models_uploaded():
    """Cada modelo da praça tem ID no Config.Models (o Models carrega, o Swaps troca); o que espera o envio tem a linha com 0."""
    config = open(CONFIG, encoding="utf-8").read()
    models = dict(re.findall(r"^\t(\w+) = (\d+),$", config.split("Config.Models = {")[1].split("\n}")[0], re.M))
    for name in LIVE:
        assert name in models, f"{name} sem linha no Config.Models"
        assert int(models[name]) > 0 or name in WAITING, f"{name} sem ID no Config.Models"


# ---------------------------------------------------------------------------- os ajudantes: o sorteio, os blocos e as Hitboxes

# Cópias literais do código em blocos de antes da Task 26 (world.py em afef6c0): provam que a praça nova sorteia o mesmo e põe
# os mesmos blocos enquanto a versão em blocos (o reserva sem modelo) existir.

def _old_junkshop(m):
    shop = Inst("Model", "JunkShop")
    cx, cz = JX, JZ
    D(shop, "Back", cx, TOP + 4.05, cz - 3.5, 14, 7.9, 0.8, (110, 105, 100), "CorrodedMetal", solid=True)
    for k in (-1, 1):
        D(shop, "Side", cx + k * 6.4, TOP + 4.2, cz - 0.9, 0.8, 7.8, 5.4, (110, 105, 100), "CorrodedMetal", solid=True)
    counter = D(shop, "Counter", cx, TOP + 1.6, cz + 1.5, 13, 3.2, 2.4, (90, 70, 55), "WoodPlanks", solid=True)
    counter.add(Inst("Attachment", "PromptPoint", CFrame=CF(0, 2.6, 1.4)))
    D(shop, "CounterTop", cx, TOP + 3.3, cz + 1.5, 13.2, 0.2, 2.8, (200, 60, 50))
    decor.awning(shop, cx, TOP + 8.1, cz + 0.6, 15, 7.4, [(200, 60, 50), (250, 245, 235)], ry=180, rise=1.6)
    for k in (-1, 1):
        D(shop, "AwningPost", cx + k * 7.2, TOP + 4.0, cz + 4.0, 0.5, 8.0, 0.5, (70, 70, 80), "Metal", solid=True, shadow=False)
    decor.sign(shop, "Title", cx, TOP + 11.4, cz - 2.6, 13, 2.6, 0.4, (40, 40, 48), "FERRO-VELHO", (255, 200, 61), ry=180,
               key="SIGN_JUNKSHOP", shadow=True)
    D(shop, "TitleFrame", cx, TOP + 11.4, cz - 2.95, 13.8, 3.2, 0.3, (255, 200, 61), "Metal", exact=True, shadow=True)
    for k in (-1, 1):
        D(shop, "TitleLeg", cx + k * 5, TOP + 8.9, cz - 3.5, 0.6, 1.8, 0.6, (70, 70, 80), "Metal")
    D(shop, "Lamp", cx, TOP + 7.6, cz - 0.5, 2.4, 0.3, 1.0, (255, 226, 150), "Neon", exact=True)
    decor.light(shop.children[-1], (255, 214, 150), 18.0, 1.0)
    D(shop, "Scrap", cx - 3, TOP + 3.85, cz + 1.4, 2, 0.9, 1.6, (150, 90, 60), "CorrodedMetal", ry=12)
    C(shop, "ScrapPiston", cx + 2.5, TOP + 3.95, cz + 1.5, 1.0, 1.2, (170, 170, 180), "Metal")
    for k in range(3):
        C(shop, "Barrel", cx + 9 + (k % 2) * 2.4, TOP + 1.1 + (k // 2) * 2.2, cz - 1.2, 2.2, 2, (200, 70, 50), "CorrodedMetal")
    for k in range(3):
        C(shop, "Tire", cx + 9.8, TOP + 0.3 + k * 0.62, cz + 2.6, 0.6, 2.6, (40, 40, 44), "Slate", shadow=False)
    D(shop, "Crate", cx - 9, TOP + 1.2, cz - 1, 2.4, 2.4, 2.4, (150, 105, 65), "WoodPlanks", ry=8)
    D(shop, "Crate", cx - 9.2, TOP + 3.55, cz - 1.1, 1.6, 2.3, 1.6, (160, 115, 70), "WoodPlanks", ry=22)
    D(shop, "ScrapSheet", cx - 9.5, TOP + 1.1, cz + 2.3, 3.2, 2.0, 0.3, (120, 125, 135), "CorrodedMetal", ry=-15)
    m.add(shop)


def _old_fountain(deco, top):
    C(deco, "FountainBasin", 0, top + 0.5, 0, 1.0, 22, (232, 232, 238), "Marble", solid=True)
    for k in range(12):
        a = k * 30
        r = math.radians(a)
        hgt = 0.9 if k % 2 else 0.95
        D(deco, "FountainRim", 10.6 * math.cos(r), top + 0.75 - 0.05 * (k % 2) + hgt / 2, 10.6 * math.sin(r), 1.3, hgt, 5.9,
          (205, 200, 196), "Granite", ry=-a)
    C(deco, "FountainWater", 0, top + 1.25, 0, 0.1, 20.2, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(deco, "FountainPillar", 0, top + 1.0 + 2.5, 0, 5, 3, (232, 232, 238), "Marble", solid=True)
    C(deco, "FountainBowl", 0, top + 6.4, 0, 0.8, 9, (232, 232, 238), "Marble")
    C(deco, "FountainBowlWater", 0, top + 6.82, 0, 0.1, 8, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(deco, "FountainNeck", 0, top + 7.9, 0, 2.2, 1.4, (232, 232, 238), "Marble")
    C(deco, "FountainCup", 0, top + 9.25, 0, 0.5, 3.6, (255, 200, 61), "Metal", exact=True)
    C(deco, "FountainJet", 0, top + 10.75, 0, 2.5, 0.8, (170, 235, 250), "Glass", exact=True, transparency=0.35)
    B(deco, "FountainSpray", 0, top + 12.2, 0, 1.8, (200, 245, 255), "Glass", exact=True, transparency=0.4)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        C(deco, "FountainJet", 6.4 * math.cos(a), top + 2.1, 6.4 * math.sin(a), 1.6, 0.5, (170, 235, 250), "Glass", exact=True,
          transparency=0.35)


def _old_planter(deco, x, z):
    C(deco, "Planter", x, 0.25 + 0.5, z, 1.0, 7, (190, 184, 176), "Concrete", solid=True)
    C(deco, "PlanterSoil", x, 1.28, z, 0.06, 6.2, (95, 70, 50), "Ground")


def _old_plaza(m):
    R = common.MAP["PlazaRadius"]
    plaza_ = common.part("Plaza", (40, R * 2, R * 2), CF.angles(0, 20, 0, 0, 0, math.radians(90)), (255, 255, 255), shape=2,
                         collide=False, transparency=1, CanTouch=False, CanQuery=False)
    plaza_.attributes["SafeZone"] = True
    m.add(plaza_)
    deco = Inst("Model", "PlazaDecor")
    C(m, "PlazaFloor", 0, TOP - 0.5, 0, 1, R * 2, (214, 208, 198), "Concrete", solid=True, shadow=False)
    C(deco, "PlazaRing", 0, 0.10, 0, 0.1, 86.4, (160, 120, 96), "Brick", solid=True, shadow=False)
    C(deco, "PlazaRing", 0, 0.15, 0, 0.1, 83.6, (222, 216, 204), "Concrete", solid=True, shadow=False)
    C(m, "PlazaInner", 0, 0.2, 0, 0.1, 62, (196, 186, 170), "Cobblestone", solid=True, shadow=False)
    C(deco, "PlazaCenter", 0, 0.25, 0, 0.1, 30, (230, 224, 214), "Marble", solid=True, shadow=False)
    top = 0.30
    for k in range(8):
        a = k * 45
        r = math.radians(a)
        rc = 22.9
        D(deco, "PlazaSpoke", rc * math.cos(r), 0.27, rc * math.sin(r), 15, 0.04, 1.4, (232, 226, 214), "Concrete", ry=-a, exact=False,
          shadow=False)
    _old_fountain(deco, top)
    for k in range(8):
        a = 22.5 + 45 * k
        r = math.radians(a)
        decor.flowerbed(deco, 22 * math.cos(r), 22 * math.sin(r), 7.5, 3.2, ry=90 - a, y0=0.25)
    for a in (105, 135, 165, 195, 255, 45, 225):
        r = math.radians(a)
        # o de 135 graus deu lugar ao Barão Toucinho (porco.py), e o de 45 pagou o peso dele: sorteiam o de sempre, mas não aparecem
        decor.bench(deco if a not in (135, 45) else Inst("Model", "Out"), 36.2 * math.cos(r), 36.2 * math.sin(r), 270 - a, y0=0.2)
    for a in plaza.LAMPS:
        r = math.radians(a)
        # os três do lado da avenida saíram da frente dos painéis de líderes: sorteiam o de sempre, mas não aparecem
        decor.garden_lamp(deco if a not in plaza.LAMPS_OUT else Inst("Model", "Out"), 41.6 * math.cos(r), 41.6 * math.sin(r), y0=0.2, h=7.5)
    for a in plaza.PLANTER["angles"]:
        r = math.radians(a)
        x, z = 29.5 * math.cos(r), 29.5 * math.sin(r)
        _old_planter(deco, x, z)
        decor.bush(deco, x, z, 1.3, 4.2)
    m.add(deco)
    # (parte E, Task 4: o Spawn continua no mesmo lugar e do mesmo tamanho, mas invisível e sem colisão; o disco DiscoNascer é o que se vê)
    m.add(common.box("Spawn", 0, 0.21, 28, 10, 0.3, 10, (236, 222, 196), "Marble", cls="SpawnLocation", Neutral=True, Duration=Int(0),
                     collide=False, transparency=1, CanQuery=False, CastShadow=False))
    _old_junkshop(m)


def _same_draws(new, old, seed):
    states = []
    for build in (new, old):
        RNG.seed(seed)
        _isolated(build)
        states.append(RNG.random())
    return states


# (nome, novo, velho): o mesmo lugar e os mesmos parâmetros
CASES = [
    ("praça inteira", world.build_plaza, _old_plaza),
    ("Ferro-Velho", world.build_junkshop, _old_junkshop),
    ("chafariz", lambda p: world.plaza_fountain(p, 0.30), lambda p: _old_fountain(p, 0.30)),
    ("floreira", lambda p: world.plaza_planter(p, 20.9, -20.9), lambda p: _old_planter(p, 20.9, -20.9)),
]


@pytest.mark.parametrize("seed", [1, 7, 20261216])
def test_plaza_draws_the_same_random_numbers(seed):
    """A praça (com o Ferro-Velho, que sorteia na semente da praça, PART_SEEDS["plaza"], depois dela) sorteia o mesmo que a
    versão em blocos de antes, na mesma ordem: o mapa é semeado, e sortear a mais ou a menos muda tudo o que vem depois. A
    estátua não sorteia nada (cores exatas)."""
    for name, new, old in CASES:
        a, b = _same_draws(new, old, seed)
        assert a == b, name
    a, b = _same_draws(lambda p: world.mascot_statue(p, 0, 9.8, 0, 180), lambda p: None, seed)
    assert a == b


def _top_jet(geom):
    """O jato e o borrifo do alto do chafariz de antes, no lugar de onde a estátua fica agora."""
    name, _, g = geom
    return name == "FountainSpray" or (name == "FountainJet" and g[0][0] == 0 and g[0][2] == 0)


def test_plaza_blocks_stay_and_only_hitboxes_collide():
    """R-A9: a praça põe os mesmos blocos de antes (nome, lugar, tamanho e cor), menos o jato e o borrifo do alto do chafariz
    (a estátua fica ali), mais os blocos da estátua (Statue*) e com o ônibus no lugar do barraco do Ferro-Velho; os blocos das âncoras não
    colidem. O que colide (Hitboxes e peças sólidas) é o mesmo de antes fora do Ferro-Velho; nele, o ônibus inteiro numa caixa só (no
    lugar do fundo e dos lados do barraco), o balcão encurtado e a pilha de carros. Saíram os dois postes do toldo: o da esquerda ficaria
    na frente da porta.
    Na praça nova (25/12) saíram os canteiros, as floreiras com o arbusto, os raios claros e os bancos retos, e entraram o piso
    (PavingRing, que não colide) e os bancos em arco: o chão que se pisa é o de sempre, os cinco cilindros, agora invisíveis."""
    RNG.seed(11)
    got = _isolated(world.build_plaza)
    RNG.seed(11)
    want = _isolated(_old_plaza)
    bus, shack = (next(m for m in _walk_inst(side) if m.cls == "Model" and m.name == "JunkShop") for side in (got, want))
    shop = {id(p) for m in (bus, shack) for p in _parts_of(m)}

    def stayed(parent):  # as peças, sem o que saiu da praça nova nem o que entrou nela
        for child in parent.children:
            if child.name in SAIU_MODELO and child.cls == "Model" or child.name in SAIU_PECA | NOVOS:
                continue
            if child.cls in PART_CLASSES:
                yield child
            yield from stayed(child)

    def visible(parent):
        return [p for p in stayed(parent) if p.name not in ("Hitbox", "Anchor") and id(p) not in shop]

    disc = [m for m in _walk_inst(got) if m.cls == "Model" and m.attributes.get("Model3D") == "DiscoNascer"]  # o disco do Spawn (Task 4)
    assert len(disc) == 1
    mine = {id(p) for p in _parts_of(disc[0])}
    blocks = sorted((_geom(p), _color(p)) for p in visible(got) if not p.name.startswith("Statue") and id(p) not in mine)
    before = sorted((_geom(p), _color(p)) for p in visible(want) if not _top_jet(_geom(p)))
    assert blocks == before
    assert len([p for p in visible(want) if _top_jet(_geom(p))]) == 2
    assert {p.name for p in visible(got) if p.name.startswith("Statue")} >= {"StatueBase", "StatueBody", "StatueHead", "StatueBag"}
    anchored = [m for m in _walk_inst(got) if m.cls == "Model" and m.attributes.get("Model3D") in LIVE]
    assert sorted(m.attributes["Model3D"] for m in anchored) == sorted(n for n, k in COUNT.items() for _ in range(k))
    for m in anchored:
        assert not [p.name for p in _parts_of(m) if p.name not in ("Hitbox", "Anchor") and p.props.get("CanCollide") is not False]

    def solid(parent, inside=False):
        return [_geom(p)[1:] for p in stayed(parent) if p.props.get("CanCollide", True) is not False and (id(p) in shop) == inside]

    assert sorted(solid(got)) == sorted(solid(want))
    (px, pz), (sx, sy, sz) = plaza.PILE["center"], plaza.PILE["size"]
    boxes = [(-1.25, 4.95, -3.45, 16.4, 9.9, 7.7), (1.6, 1.6, 1.5, 10, 3.2, 2.4), (px, sy / 2, pz, sx, sy, sz)]
    parts = [common.box("Hitbox", JX + x, TOP + y, JZ + z, *size, (255, 255, 255)) for x, y, z, *size in boxes]
    del common.BOXES[-len(parts):]
    assert sorted(solid(got, True)) == sorted(_geom(p)[1:] for p in parts)

    # o piso novo: a âncora no meio da praça, e os cinco cilindros de sempre só colidem
    floor = [m for m in _walk_inst(got) if m.cls == "Model" and m.attributes.get("Model3D") == "PisoPraca2"]
    assert len(floor) == 1 and next(p for p in floor[0].children if p.name == "Anchor").props["CFrame"].p == (0, 0, 0)
    assert not [p for p in _parts_of(floor[0]) if p.props.get("CanCollide", True) is not False and p.name != "Anchor"]
    bays = [p for p in _parts_of(got) if p.name == "PlazaBay"]  # a vaga do Ferro-Velho: três lajes invisíveis que colidem, rentes com a beira da praça
    assert len(bays) == 3
    for bay in bays:
        assert bay.props["Transparency"] == 1 and bay.props.get("CanCollide", True) is not False
        assert bay.props["CFrame"].p[1] + bay.props["Size"].y / 2 == pytest.approx(plaza.VAGA["top"]) == plaza.PISO["levels"][0] == TOP
    ground = [p for p in _parts_of(got) if p.name in ("PlazaFloor", "PlazaRing", "PlazaInner", "PlazaCenter")]
    assert len(ground) == 5 and all(p.props["Transparency"] == 1 and p.props.get("CanCollide", True) is not False for p in ground)
    tops = sorted({round(p.props["CFrame"].p[1] + p.props["Size"].x / 2, 3) for p in ground})
    assert tops == pytest.approx(plaza.PISO["levels"]), "o piso desenhado tem a altura do que se pisa"
    # os bancos em arco: de frente para o chafariz, um em cada vão, e só a caixa do assento colide
    benches = [m for m in _walk_inst(got) if m.cls == "Model" and m.attributes.get("Model3D") == "BancoPraca"]
    where = []
    for m in benches:
        cf = next(p for p in m.children if p.name == "Anchor").props["CFrame"]
        where.append(round(math.degrees(math.atan2(cf.p[2], cf.p[0]))) % 360)
        assert math.hypot(cf.p[0], cf.p[2]) == pytest.approx(plaza.BANCO["radius"], abs=0.01) and cf.p[1] == plaza.PISO["levels"][2]
        front = (cf.r[2], cf.r[8])  # para onde aponta o +Z do modelo
        assert front[0] * -cf.p[0] + front[1] * -cf.p[2] == pytest.approx(plaza.BANCO["radius"], abs=0.01)
        assert [p.name for p in _parts_of(m) if p.props.get("CanCollide", True) is not False] == ["Hitbox"]
    assert sorted(where) == sorted(plaza.BANCO["angles"])


def test_junkshop_keeps_the_gameplay_counter():
    """No ajudante: a peça Counter fica direto no Model JunkShop (o Map.JunkShop), com o PromptPoint; a âncora do OnibusSucata é o próprio
    JunkShop, no lugar do barraco de antes e sem giro (a frente para +Z)."""
    got = _isolated(world.build_junkshop)
    shop = next(m for m in got.children if m.name == "JunkShop")
    assert shop.attributes["Model3D"] == "OnibusSucata"
    counter = next(p for p in shop.children if p.name == "Counter")
    assert counter.props["CFrame"].p == pytest.approx((JX + 1.6, TOP + 1.6, JZ + 1.5))
    point = next(a for a in counter.children if a.name == "PromptPoint")
    assert point.cls == "Attachment" and point.props["CFrame"].p == pytest.approx((-1.6, 2.6, 1.4))
    ghost = next(p for p in shop.children if p.name == "Anchor").props["CFrame"]
    assert ghost.p == pytest.approx((JX, TOP, JZ)) and ghost.r[0] == pytest.approx(1)


# ---------------------------------------------------------------------------- a tabela e os modelos do Blender

BUILDERS = {
    "OnibusSucata": world.build_junkshop,
    "Chafariz": lambda m: world.plaza_fountain(m, plaza.FOUNTAIN["top"]),
    "EstatuaMascote": lambda m: world.mascot_statue(m, 0, 0, 0, plaza.STATUE["ry"]),
    "CanteiroPraca": lambda m: world.plaza_planter(m, 0, 0),
}


def test_plaza_block_boxes_are_todays_builders():
    """As caixas de plaza.MODELS são as da versão em blocos de hoje, no frame da âncora (o modelo fica no lugar e no tamanho
    dela), e as Hitboxes da tabela são as que o ajudante põe."""
    assert set(BUILDERS) == set(LIVE)
    for name, build in BUILDERS.items():
        ms = [m for m in _walk_inst(_isolated(build)) if m.cls == "Model" and m.attributes.get("Model3D") == name]
        assert len(ms) == 1, name
        lo, hi = _anchor_box(ms[0])
        want = plaza.MODELS[name]["box"]
        assert [*lo, *hi] == pytest.approx([*want[0], *want[1]], abs=0.002), (name, [round(v, 3) for v in (*lo, *hi)])
        g = next(p for p in ms[0].children if p.name == "Anchor").props["CFrame"]
        hits = []
        for h in ms[0].children:
            if h.name != "Hitbox":
                continue
            c, s = h.props["CFrame"].p, h.props["Size"]  # o cilindro em pé: Size = (altura, diâmetro, diâmetro)
            hits.append(tuple(round(v, 3) + 0.0 for v in (c[0] - g.p[0], c[1] - g.p[1], c[2] - g.p[2], s.x, s.y, s.z)))
        want_hits = []
        for cx, cy, cz, sx, sy, sz, rnd in plaza.solid_boxes(name):
            want_hits.append(tuple(round(v, 3) + 0.0 for v in (cx, cy, cz, *((sy, sx, sx) if rnd else (sx, sy, sz)))))
        assert sorted(hits) == sorted(want_hits), (name, hits)


SLACK = 0.15  # x e z: tamanho e cada lado da caixa do modelo a até 15% do tamanho em blocos (no mínimo 0,3 stud)
WALK = 6.0  # até esta altura o jogador anda e esbarra: o que o modelo tem ali fica dentro de uma Hitbox (menos o `loose`)


def test_plaza_models_stats():
    """models.json: os modelos da praça (plaza.MODELS, menos o barraco aposentado) do Praca.py e do FerroVelho.py, com a Pivot no chão, até o limite de triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], os rótulos que a âncora repinta, gira ou deixa transparente (o ímã numa peça só dele), a
    pegada (x e z) da versão em blocos e a altura até `tall` vezes a dos blocos; o Praca está no build_all."""
    sys.path.insert(0, BLENDER)
    import build_all

    assert {"Praca", "FerroVelho"} <= set(build_all.SCRIPTS)
    stats = rows()
    for name, spec in LIVE.items():
        row, script = stats.get(name), SCRIPT.get(name, "Praca")
        assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
        assert row.get("script") == script + ".py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == spec.get("drawn", spec["tris"]) and row["triangles"] <= spec["tris"], (name, row["triangles"], spec["tris"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        assert -0.15 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        labels = [p.split("_")[0] for p in painted]
        for label in (*spec["colors"], *plaza.ALPHAS.get(name, {}), *plaza.SPIN.get(name, {})):
            assert label in labels, (name, label, painted)
        blo, bhi = spec["box"]
        for axis in (0, 2):
            size = bhi[axis] - blo[axis]
            slack = max(SLACK * size, 0.3)
            assert abs(row["size"][axis] - size) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (blocos {size:.2f})"
            for got, w, side in ((row["min"][axis], blo[axis], "min"), (row["max"][axis], bhi[axis], "max")):
                assert abs(got - w) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {w}, folga {slack:.2f})"
        assert 0.8 * bhi[1] <= row["max"][1] <= spec["tall"] * bhi[1] + 0.3, f"{name}: altura {row['max'][1]} (blocos {bhi[1]})"
    for name in LIVE:
        got = stats[name].get("spin_axes", {})
        assert set(got) == set(plaza.SPIN.get(name, {})), name
        for label, (point, axis) in plaza.SPIN.get(name, {}).items():
            assert got[label]["point"] == pytest.approx(list(point), abs=1e-3) and got[label]["axis"] == pytest.approx(list(axis)), (name, label)
    gold = [p for p in stats["EstatuaMascote"]["parts"] if p != "Pivot"]
    assert all(p.endswith("_Metal") for p in gold), gold  # a estátua é toda de metal dourado
    assert any(p.startswith("Agua_") and p.endswith("_Glass") for p in stats["Chafariz"]["parts"])


def _praca(*scripts):
    """Os modelos do mapa recém-desenhados: os dos scripts pedidos ou, sem nenhum, os da praça inteira."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    return {m.name: m for script in scripts or ("Praca", "FerroVelho") for m in importlib.import_module(script).build() if m.name in LIVE}


def test_junkshop_shows_no_back_faces():
    """O ônibus tem formas abertas onde ninguém vê (atrás do que encosta): quase nenhum raio, de lugar nenhum em volta, dá no verso de uma
    face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    for name, m in _praca("FerroVelho").items():
        check_solid(name, m)


def test_plaza_shells_closed_and_facing_out():
    """Toda forma dos modelos do Praca.py é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox não desenha o
    verso. (O ônibus tem formas abertas atrás: test_junkshop_shows_no_back_faces.)"""
    built = _praca("Praca")
    assert set(built) == set(LIVE) - set(SCRIPT)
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


def test_plaza_models_fit_their_hitboxes():
    """Review Focus 3: o que o modelo tem na altura de quem anda (do chão, acima de 0,8, até WALK) fica dentro de uma Hitbox
    (0,35 de folga), menos os rótulos `loose` (o que nos blocos também não colidia: a borda do chafariz e a água caindo, as
    flores da floreira, o degrau e o ímã do Ferro-Velho) e o que fica em cima do balcão dele (`top`: a balança e o toldo); e cada
    Hitbox chega no modelo (nada de parede invisível)."""
    built = _praca()
    for name, spec in LIVE.items():
        boxes = plaza.solid_boxes(name)
        cos = [c for g in built[name].groups.values() if g["label"] != "Pivot" and g["label"] not in spec["loose"]
               for c in _edge_points(g["bm"])]
        if "top" in spec:
            lo, hi = spec["top"]
            cos = [c for c in cos if not all(lo[k] <= c[k] <= hi[k] for k in range(3))]
        if boxes:
            out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos if 0.8 < c.y <= WALK
                   and not any(_in_hitbox(c, b, 0.35, 0.3) for b in boxes)]
            assert out == [], (name, len(out), out[:6])
        for b in boxes:
            assert [c for c in cos if _in_hitbox(c, b, 0.4, 0.0)], (name, b)


def test_magnet_turns_about_its_cable():
    """O ímã (com o cabo) é peça só dele (nenhuma outra na mesma MeshPart), com o centro da caixa no eixo do Pivot_Ima (gira
    sem sair do lugar), pendurado entre o alto da pilha de carros e o carrinho do guindaste."""
    m = _praca("FerroVelho")["OnibusSucata"]
    from mathutils import Vector  # (o mathutils só existe depois do bpy)

    for label, (point, axis) in ((k, v) for k, v in plaza.SPIN["OnibusSucata"].items() if k == "Ima"):
        groups = [g for g in m.groups.values() if g["label"] == label]
        assert groups and all(g["labels"] == {label} for g in groups), label
        p, a = Vector(point), Vector(axis)
        cos = [v.co for g in groups for v in g["bm"].verts]
        lo = Vector([min(c[i] for c in cos) for i in range(3)])
        hi = Vector([max(c[i] for c in cos) for i in range(3)])
        off = (lo + hi) / 2 - p
        assert (off - a * off.dot(a)).length <= 0.15, (label, tuple(off))
        amp = float(plaza.HOVER["OnibusSucata"][1])
        assert lo.y - amp > plaza.PILE["size"][1] + 0.5 and hi.y <= p.y + 0.05, (lo.y, hi.y)
        reach = max(math.hypot(c.x - p.x, c.z - p.z) for c in cos)  # o raio que o ímã varre girando (do prato para baixo: acima dele é só o cabo)
        near = [(g["label"], tuple(round(x, 2) for x in c)) for g in m.groups.values() if g["label"] not in ("Ima", "Pivot")
                for c in _edge_points(g["bm"])
                if lo.y - amp <= c.y <= plaza.SHOP_MAGNET["top"] + amp and math.hypot(c.x - p.x, c.z - p.z) < reach + 0.05]
        assert near == [], ("o ímã girando bate no ônibus", near[:5])
    for g in m.groups.values():
        assert not (g["labels"] & {"Ima"}) or g["labels"] == {"Ima"}, g["labels"]
