"""Natal (plano docs/superpowers/plans/2026-12-23-avenida-natal.md, frente B): o que o Game/Natal supõe do mapa gerado e do
models.json. O chafariz que vira árvore, o lugar de cada enfeite (nas fórmulas do plano, no chão certo e longe do que já existe), o
xadrez e os telhados que recebem neve, os rótulos da NatalRules.SnowColor, a ordem do Main e o campo do save. As contas do presente e
da data são do natal_spec.luau; o servidor de verdade, do tools/smoke/natal_check.py."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _kids, _name, _parts, _pos, _prop, _size, _walk, _workspace  # noqa: E402

SRC = os.path.join(HERE, "..", "src")
MODELS = ("ArvoreNatal", "BengalaDoce", "BonecoNeve", "GorroNatal", "LadraoNoel", "VaralNatal")


def _read(*path):
    with open(os.path.join(SRC, *path), encoding="utf-8") as f:
        return f.read()


def _natal():
    return re.search(r"^Config\.Natal = \{\n(.*?)\n\}", _read("ReplicatedStorage", "Shared", "Config.luau"), re.S | re.M).group(1)


def _nums(name):
    return [float(v) for v in re.search(rf"\b{name} = \{{ ([^}}]*) \}}", _natal()).group(1).split(",")]


def _num(name):
    return float(re.search(rf"\b{name} = (-?[\d.]+)", _natal()).group(1))


def _scene():
    """{modelo: [(x, y, z, giro, escala)]} da Config.Natal.Scene."""
    out = {}
    for name, nums in re.findall(r'\{ "(\w+)", ([-\d., ]+) \}', _natal()):
        out.setdefault(name, []).append(tuple(float(v) for v in nums.split(",")))
    return out


def _snow():
    """{modelo: {rótulo: quanto, ou {cor: quanto}}} da lista SNOW do NatalRules (as tabelas com nome já no lugar)."""
    text = _read("ReplicatedStorage", "Shared", "NatalRules.luau")

    def table(body):
        out = {}
        for key, inner, num in re.findall(r"(\w+) = (?:\{([^}]*)\}|([\d.]+))", body):
            out[key] = {k: float(v) for k, v in re.findall(r'\["(\w+)"\] = ([\d.]+)', inner)} if inner else float(num)
        return out
    named = {n: table(b) for n, b in re.findall(r"^local ([A-Z_]+) = \{(.*)\}(?: --.*)?$", text, re.M) if n != "WHITE"}
    body = re.search(r"^local SNOW[^\n]*\n(.*?)^\}", text, re.S | re.M).group(1)
    out = {}
    for name, ref in re.findall(r"\b(\w+) = ([A-Z_]+)\b", body):
        out[name] = named[ref]
    for name, inner in re.findall(r"\b(\w+) = \{ ((?:[^{}]|\{[^}]*\})*) \}", body):
        if name not in ("Leaves", "Pine"):
            out[name] = table(inner)
    return out


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("natal"))


def _anchors(ws, name):
    return [m for m in _walk(ws) if m.get("class") == "Model" and _attrs(m).get("Model3D") == name]


# ---------------------------------------------------------------------------- o chafariz e a árvore

def test_the_fountain_can_become_the_tree(ws):
    """Um chafariz só e uma estátua só no Map; a Anchor no pé da base (y 0,3), os jatos são os únicos filhos dela, e as 2 Hitboxes
    que ficam são a base (Ø 22, topo em 1,3) e o miolo (Ø 3): as medidas da base e do tronco do modelo ArvoreNatal. Nenhum bloco
    dos dois tem luz, letreiro ou atributo: na troca o Swaps apaga todos (CullRules.Leftover) e nada fica dentro da árvore."""
    mp = _kids(ws)["Map"]
    fountain, = _anchors(mp, "Chafariz")
    statue, = _anchors(mp, "EstatuaMascote")
    assert _attrs(fountain).get("Fountain") is not None
    parts = _parts(fountain)
    anchor, = [p for p in parts if _name(p) == "Anchor"]
    assert _pos(anchor) == pytest.approx((0, 0.3, 0), abs=1e-6)
    assert {(k.get("class"), _name(k)) for k in anchor.findall("Item")} == {("Attachment", "Jato")}
    hits = sorted((_size(p), _pos(p)) for p in parts if _name(p) == "Hitbox")
    assert len(hits) == 2
    base = next((s, p) for s, p in hits if max(s) == 22)
    core = next((s, p) for s, p in hits if max(s) != 22)
    assert base[1][1] + base[0][0] / 2 == pytest.approx(1.3) and sorted(core[0])[:2] == [3, 3]
    for model in (fountain, statue):
        for p in _parts(model):
            if _name(p) not in ("Hitbox", "Anchor"):
                kids = [k.get("class") for k in p.findall("Item")]
                assert not set(kids) - {"SpecialMesh", "BlockMesh", "CylinderMesh"}, (_name(p), kids)
                assert not _attrs(p), (_name(p), _attrs(p))
                assert _prop(p, "CanCollide").text == "false", _name(p)
    assert not [p for p in _parts(statue) if _name(p) == "Hitbox"]  # sai inteira sem deixar buraco na colisão


def test_the_giver_stands_on_the_tree_base():
    """O Ladrão Noel: em cima da base (o topo da Hitbox, 1,3), com a colisão dele inteira nela e fora do miolo, do lado do disco de
    nascer (+Z) e de frente para ele."""
    x, y, z = _nums("GiverAt")
    wide, tall = _nums("GiverHit")
    assert (x, y) == (0, 1.3) and _num("GiverTurn") == 180 and tall >= 4
    assert 1.5 + wide / 2 < z < 11 - wide / 2
    assert 0 < _num("PromptUp") < tall


# ---------------------------------------------------------------------------- os enfeites

def test_the_scene_follows_the_plan():
    """As contas: 8 varais no meio da árvore, nos ângulos dos postes; 14 bengalas em par (raio 46,5 no eixo de cada caminho das bases, a
    5,2 dele), o gancho (-X do modelo) para dentro; 2 bonecos no raio 52, a 62 e 255 graus (em 298 agora é o Ferro-Velho), de frente para a árvore."""
    scene = _scene()
    assert {k: len(v) for k, v in scene.items()} == {"VaralNatal": 8, "BengalaDoce": 14, "BonecoNeve": 2}
    # o +X do modelo girado de t graus aponta para o ângulo -t da praça (x = r cos a, z = r sen a)
    assert all((x, y, z, s) == (0, 0.3, 0, 1) for x, y, z, _, s in scene["VaralNatal"])
    assert sorted(-t % 360 for *_, t, _ in scene["VaralNatal"]) == [30, 105, 135, 165, 195, 225, 255, 285]
    want = []
    for a in range(90, 271, 30):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for side in (-1, 1):
            want.append((round(46.5 * c - side * 5.2 * s, 2), round(46.5 * s + side * 5.2 * c, 2), a, side))
    canes = {(x, z): t for x, y, z, t, s in scene["BengalaDoce"] if y == -0.15 and s == 1}
    assert len(canes) == 14
    for x, z, a, side in want:
        near = [t for (cx, cz), t in canes.items() if math.hypot(cx - x, cz - z) < 0.02]
        assert len(near) == 1, (x, z)
        t = math.radians(near[0])
        hook = (-math.cos(t), math.sin(t))  # o -X do modelo no mundo
        inward = (side * math.sin(math.radians(a)), -side * math.cos(math.radians(a)))
        assert hook == pytest.approx(inward, abs=1e-6), (x, z, near[0])
    for x, y, z, t, s in scene["BonecoNeve"]:
        assert (y, s) == (-0.15, 1) and math.hypot(x, z) == pytest.approx(52, abs=0.01)
        front = (-math.sin(math.radians(t)), -math.cos(math.radians(t)))
        assert front == pytest.approx((-x / 52, -z / 52), abs=1e-3)


def test_the_tree_lights_stand_outside_the_leaves():
    """De noite: as luzes ficam do lado de fora da copa (raio até 8,5 embaixo e 6 no meio) e alcançam as folhas; poucas, sem sombra."""
    at = [tuple(map(float, row)) for row in re.findall(r"\{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}", _natal().split("\tAt = {", 1)[1].split("} }", 1)[0] + "}")]
    reach = _num("Range")
    assert 4 <= len(at) <= 6
    for x, y, z in at:
        assert 9 <= math.hypot(x, z) <= 16 and 6 <= y <= 33 and math.hypot(x, z) - 3 < reach <= 60, (x, y, z)


def test_the_garlands_end_on_the_garden_lamps(ws):
    """Cada varal aponta para um poste de jardim da praça de verdade, à distância em que o fio do modelo acaba (41,6; plano, frente A)."""
    lamps = [_pos(p) for m in _walk(_kids(ws)["Map"]) if m.get("class") == "Model" and "Poste" in str(_attrs(m).get("Model3D"))
             for p in _parts(m) if _name(p) == "Anchor"]
    ring = [(math.degrees(math.atan2(z, x)) % 360, math.hypot(x, z)) for x, _, z in lamps if 20 < math.hypot(x, z) < 45]
    for x, y, z, t, s in _scene()["VaralNatal"]:
        near = [r for a, r in ring if abs((a + t + 180) % 360 - 180) < 1.0]
        assert near and abs(near[0] - 41.6) < 0.6, (t, near, sorted((round(a, 1), round(r, 1)) for a, r in ring))


def test_canes_and_snowmen_have_room(ws):
    """No gramado (o topo do xadrez é y = 0; o pé entra 0,15, como o das árvores) e a 3 studs ou mais de qualquer objeto do mapa e das outras âncoras (a bengala tem 1,5 de
    largura e o boneco 3): ninguém nasce dentro de um banco, de um arbusto ou de um poste."""
    mp = _kids(ws)["Map"]
    others = []
    for m in _walk(ws):
        if m.get("class") == "Model" and _attrs(m).get("Model3D"):
            others += [(_attrs(m)["Model3D"], _pos(p)) for p in _parts(m) if _name(p) == "Anchor"]
    rows_ = [(n, x, z) for n in ("BengalaDoce", "BonecoNeve") for x, _, z, *_ in _scene()[n]]
    tops = {round(_pos(p)[1] + _size(p)[1] / 2, 3) for p in _parts(_kids(mp)["Checker"]) if _name(p).startswith("Checker_bairro_")}
    assert tops == {0.0}
    for name, x, z in rows_:
        d, who = min((math.hypot(px - x, pz - z), n) for n, (px, py, pz) in others)
        assert d > 3, (name, x, z, who, d)


# ---------------------------------------------------------------------------- a neve

def test_snowy_ground_regions_exist(ws):
    """As três regiões têm piso em xadrez no mapa, cada peça com a Texture Xadrez, e a imagem é um AssetIds enviado; as quentes ficam."""
    ground = re.findall(r'"(\w+)"', re.search(r"\bGround = \{([^}]*)\}", _natal()).group(1))
    assert ground == ["bairro", "nobre", "financeiro"]
    parts = [p for p in _parts(_kids(_kids(ws)["Map"])["Checker"])]
    regions = {re.match(r"Checker_([a-z]+)_\d+$", _name(p)).group(1) for p in parts}
    assert set(ground) < regions and {"praia", "deserto", "vulcao", "neon"} <= regions - set(ground)
    for p in parts:
        if _name(p).split("_")[1] in ground:
            assert [(k.get("class"), _name(k)) for k in p.findall("Item")] == [("Texture", "Xadrez")], _name(p)
    image = re.search(r'\bImage = "(\w+)"', _natal()).group(1)
    assert re.search(rf'\b{image} = "rbxassetid://\d+"', _read("ReplicatedStorage", "Shared", "AssetIds.luau")), image


def test_snowy_roofs_exist(ws):
    """O telhado em bloco das lojas dos bairros nevados: Shops/<id>/Shell/Roof ou SmallShops/<id>/Hall/Roof."""
    ids = re.findall(r'"(\w+)"', re.search(r"\bRoofs = \{([^}]*)\}", _natal()).group(1))
    assert ids == ["Pastelaria", "Joalheria", "Padaria", "Relojoaria", "PetShop", "Antiquario"]
    big, small = _kids(_kids(ws)["Shops"]), _kids(_kids(ws)["SmallShops"])
    for sid in ids:
        hall = _kids(big[sid])["Shell"] if sid in big else _kids(small[sid])["Hall"]
        assert len([p for p in _parts(hall) if _name(p) == "Roof"]) == 1, sid


def test_snow_labels_are_real():
    """Cada modelo da lista está no models.json, e cada rótulo (e cada cor, quando a neve muda pela cor) é de uma peça de verdade dele:
    um nome errado deixaria o objeto verde sem ninguém ver. Nenhum rótulo é de tronco, parede, vidro, porta, vaso, flor ou pedra."""
    models = rows()
    snow = _snow()
    assert len(snow) >= 30, len(snow)
    for name, labels in snow.items():
        assert name in models, name
        parts = {}
        for piece in models[name]["part_centers"]:
            m = re.match(r"(.+?)_([0-9A-F]{6})(?:_\w+)?$", piece)
            if m:
                parts.setdefault(m.group(1), set()).add(m.group(2))
        used = 0
        for label, much in labels.items():
            assert not re.search(r"Tronco|Trunk|Wood|Parede|Wall|Vidro|Glass|Porta$|Door|Flor\d*$|Pedra|Stone|Terra|Soil", label), (name, label)
            if label in parts:
                used += 1
                if isinstance(much, dict):
                    assert set(much) == parts[label], (name, label, sorted(parts[label]))
                    assert all(0 < v <= 1 for v in much.values())
                else:
                    assert 0 <= much <= 1
        assert used, (name, sorted(parts))


def test_warm_places_and_small_things_stay_without_snow():
    """O que é da Praia, do Deserto e da Cidade Neon, os itens, os bichos, as fardas e os interiores: nenhum na lista."""
    snow = set(_snow())
    for name in rows():
        if re.match(r"Palmeira|Coqueiro|Cacto|PlantaPraia|BolaMato|Quiosque|GuardaSol|PredioNeon|Cofre|Malote|Porta$|Trava|Farda|Gato|Cachorro|Pombo|"
                    r"Museu|Item|Arma|Taco|Movel|Sofa|Estante|Cama|Barco|Carro|Viatura", name):
            assert name not in snow, name


# ---------------------------------------------------------------------------- o resto do servidor

def test_config_and_wiring():
    """O Config publicado nunca liga o evento à força, os seis modelos têm lugar no Config.Models, o Natal liga entre o Models e o Swaps
    (e antes do TerrainBuilder, que pinta o capim) e o save novo tem o campo."""
    natal = _natal()
    assert re.search(r"^\tTest = nil\b", natal, re.M), "Config.Natal.Test tem de ficar nil"
    assert (_num("From"), _num("Until")) == (1797994800, 1799290800)
    config = _read("ReplicatedStorage", "Shared", "Config.luau")
    ids = dict(re.findall(r"^\t(\w+) = (\d+),", config.split("Config.Models = {")[1].split("\n}")[0], re.M))
    assert set(MODELS) <= set(ids), sorted(set(MODELS) - set(ids))
    systems = re.findall(r'"(\w+)"', re.search(r"local SYSTEMS: \{ string \} = \{([^}]*)\}", _read("ServerScriptService", "Main.server.luau")).group(1))
    assert systems[:4] == ["Models", "Natal", "PlazaMonth", "Swaps"] and systems.index("TerrainBuilder") > 3, systems
    data = _read("ServerScriptService", "Game", "Data.luau")
    assert "Natal = { Day = 0, Count = 0 }" in re.search(r"local function defaultData\(\)(.*?)\nend\n", data, re.S).group(1)
    colors = re.search(r"^Config\.Terrain = \{(.*?)\n\}", config, re.S | re.M).group(1)
    for material in re.findall(r"(\w+) = \{ \d", re.search(r"\bTerrain = \{(.*?)\} \}", natal).group(1)):
        assert re.search(rf"\b{material} = \{{", colors), material
