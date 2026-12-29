"""Museu do Sol (docs/superpowers/plans/2026-12-22-avenida-museu.md): os dois modelos do Blender e o prédio no Deserto."""
import math
import os
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

from test_blender_models import BLENDER, rows  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

MODELS = {"MuseuPredio": 20000, "MuseuReliquia": 4000}  # nome: limite de triângulos


# ---------------------------------------------------------------------------------------------------- os modelos

def test_museum_models():
    """models.json: os dois do Museu.py com a Pivot, até o limite, com ID no Config.Models. As letras do nome não são Neon (de dia o
    nome é lido; de noite a âncora acende) e toda peça da relíquia é Sol_..., para o Spin girar a máscara inteira."""
    for name, limit in MODELS.items():
        row = rows().get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Museu)"
        assert row["script"] == "Museu.py" and row["pivot"] is True and "Pivot" in row["parts"]
        assert row["limit"] == limit and row["triangles"] <= limit, (name, row["triangles"])
        assert int(_config_models().get(name, 0)) > 0, f"{name}: envie o modelo e ponha a ID no Config.Models"
    letters = [p for p in rows()["MuseuPredio"]["parts"] if p.startswith("Letra")]
    assert letters and not [p for p in letters if p.endswith("_Neon")], letters
    relic = [p for p in rows()["MuseuReliquia"]["parts"] if p != "Pivot"]
    assert relic and all(p.startswith("Sol_") for p in relic), relic
    assert abs(rows()["MuseuPredio"]["min"][1]) <= 0.06, "o pé do prédio no chão"


def test_museum_script_builds_both():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Museu
    import build_all

    assert "Museu" in build_all.SCRIPTS
    assert {m.name for m in Museu.build()} == set(MODELS)


# ---------------------------------------------------------------------------------------------------- o prédio no mapa

import build  # noqa: E402
import common  # noqa: E402
import estica  # noqa: E402
import museum  # noqa: E402
import shops  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _blocking, _flag, _name, _pos, _prop, _size, _walk  # noqa: E402


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    out = build.build(str(tmp_path_factory.mktemp("museu") / "m.rbxlx"))  # monta aqui: a lista das âncoras tem de ser a deste mapa
    ws, anchors = next(i for i in ET.parse(out).getroot().findall("Item") if i.get("class") == "Workspace"), list(common.ANCHORS)
    folder = next(i for i in ws.findall("Item") if _name(i) == "BigHeists")
    return ws, folder, folder.find("Item"), anchors


def _child(parent, name):
    return next(i for i in parent.findall("Item") if _name(i) == name)


def _inside(x, z, slack=0.0):
    cx, cz, w, d = museum.footprint()
    return abs(x - cx) < w / 2 + slack and abs(z - cz) < d / 2 + slack


def test_museum_is_its_own_folder(mapa):
    ws, folder, model, _ = mapa
    assert [_name(i) for i in folder.findall("Item")] == ["MuseuSol", "Cofrao"], "os dois golpes grandes, cada um na pasta dele"
    assert _attrs(model)["ShopId"] == "MuseuSol" and _attrs(model)["Zone"] == 3
    shop_folder = next(i for i in ws.findall("Item") if _name(i) == "Shops")
    assert {_name(i) for i in shop_folder.findall("Item")} == set(common.SHOPS), "o museu não é loja"
    assert {"Shell", "Relic", "Hall", "Register", "Alarm", "FrontDoor", "Lights"} <= {_name(i) for i in model.findall("Item")}
    shell, relic = _attrs(_child(model, "Shell")), _attrs(_child(model, "Relic"))
    assert shell["Model3D"] == "MuseuPredio" and shell["NightGlow"] == "Letra" and shell["NightSign"] is True
    assert relic["Model3D"] == "MuseuReliquia" and relic["Spin"].startswith("Sol:") and "Pivot_Sol" in relic and "Axis_Sol" in relic
    light = _child(model, "Alarm").find("Item")
    assert light.get("class") == "PointLight" and not _flag(light, "Enabled")


def test_museum_lot_is_empty(mapa):
    """Nada do mapa entra no prédio: nem âncora de modelo (com 2 studs de folga), nem peça que colide. Só a plaquinha do cartão do ladrão
    e a placa da velocidade em cima dela encostam, na parede da frente (o lugar das duas é do test_cartao), e as letras em inglês do próprio prédio (test_ingles)."""
    ws, folder, _, anchors = mapa
    mine = {id(i) for i in _walk(folder)}
    near = [(n, p) for n, p, _, _ in anchors if n not in (museum.BUILDING, museum.RELIC, "NomeMuseuEn", "PlacaCartao", "PlacaVelocidade") and _inside(p[0], p[2], 2.0)]
    assert near == []
    hits = []
    for p, cs in _blocking(ws):
        if id(p) in mine or min(c[1] for c in cs) > 40:
            continue
        (cx, cz, w, d) = museum.footprint()
        if max(c[0] for c in cs) > cx - w / 2 and min(c[0] for c in cs) < cx + w / 2 and max(c[2] for c in cs) > cz - d / 2 and min(c[2] for c in cs) < cz + d / 2:
            hits.append((_name(p), _pos(p)))
    assert hits == []


def _solid_boxes(model):
    out = []
    for p in _walk(model):
        if p.get("class") in PART_CLASSES and _flag(p, "CanCollide"):
            c, s = _pos(p), _size(p)
            out.append((_name(p), [c[k] - s[k] / 2 for k in range(3)], [c[k] + s[k] / 2 for k in range(3)]))
    return out


def test_museum_way_in_is_wide_and_leads_to_the_pedestal(mapa):
    """Do meio-fio até o pedestal, um corredor de 8 studs sem nada entre o joelho e a cabeça; e a porta é a única entrada."""
    _, _, model, _ = mapa
    boxes = _solid_boxes(model)
    ped = next(b for b in boxes if b[0] == "Register")
    for name, lo, hi in boxes:
        if name in ("Register", "Floor") or lo[1] > 6.5:
            continue
        crosses = lo[0] < museum.X + 4 and hi[0] > museum.X - 4 and hi[2] > ped[2][2] and lo[2] < -18
        assert not crosses, (name, lo, hi)
    # quem está fora não alcança o prompt: a distância das paredes de fora até o pedestal passa do PromptDistance
    reach = _config_number("PromptDistance")
    cx, cz = museum.X, museum.Z + museum.PEDESTAL[2]
    for name, lo, hi in boxes:
        if name in ("BackWall", "WallL", "WallR", "Pane"):
            dx = max(lo[0] - cx, 0, cx - hi[0]) if name == "Pane" else max(abs(lo[0] - cx), abs(hi[0] - cx)) if name[:4] == "Wall" else 0
            dz = (hi[2] - cz) if name == "Pane" else (cz - lo[2]) if name == "BackWall" else 0
            assert math.hypot(dx, dz) + 0.5 > reach, (name, math.hypot(dx, dz), reach)


def _config_number(key):
    import re

    from test_builder import _config
    block = re.search(r"^Config\.BigHeists = \{(.*?)^\}", _config(), re.M | re.S).group(1)
    return float(re.search(rf"\b{key} = ([\d.]+)", block).group(1))


def test_museum_hall_is_closed(mapa):
    """As paredes e o forro se encostam: nenhum vão no fundo, dos lados nem em cima."""
    _, _, model, _ = mapa
    b = {n: (lo, hi) for n, lo, hi in _solid_boxes(model)}
    assert b["WallL"][0][2] <= b["BackWall"][1][2] and b["WallR"][0][2] <= b["BackWall"][1][2]
    assert b["BackWall"][0][0] <= b["WallL"][1][0] and b["BackWall"][1][0] >= b["WallR"][0][0]
    assert b["Ceiling"][0][1] <= min(b[n][1][1] for n in ("BackWall", "WallL", "WallR"))
    assert all(b["Floor"][0][k] <= b["WallL"][0][k] for k in (0, 2)) and b["Floor"][1][0] >= b["WallR"][1][0]


def test_museum_door_faces_the_street(mapa):
    """A polícia corre para 4 studs à frente do Center: tem de ser a calçada, fora do prédio."""
    _, _, model, _ = mapa
    center = _child(_child(model, "FrontDoor"), "Center")
    cf = _prop(center, "CFrame")
    look = [-float(cf.find(k).text) for k in ("R02", "R12", "R22")]
    x, y, z = _pos(center)
    assert look[2] > 0.99 and estica.Z(-26) < z + 4 * look[2] < -common.MAP["AvenueWidth"] / 2 and abs(x - museum.X) < 1
