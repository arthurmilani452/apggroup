"""Vida no mapa (fase 3, Task 24; spec A.8 item 4, A.6c e A.6d): o gerador marca o que a tela de cada jogador mexe
(StarterPlayerScripts/WorldLife.luau, as contas no Shared/WorldLifeRules, testadas no worldlife_spec.luau):
  • o chafariz da praça (Fountain) ganha os jatos: os Attachments Jato da Anchor (plaza.JETS), arcos de água em volta da
    estátua, das bordas das bacias e na bacia grande, sem passar pela estátua;
  • as gaivotas da Praia: as peças fantasma Gaivotas (beach.GULLS) em cima do mar, 6 no total;
  • os letreiros piscam (Blink): os de neon da Cidade Neon (Task 21) e as lâmpadas da placa de cada loja;
  • as bandeirinhas e os varais balançam (Sway): o varal de luzes inteiro em volta da corda e as bandeirinhas dos arcos das
    zonas em volta da linha de onde pendem (Pivot_Flag/Axis_Flag);
  • os barcos (Bob), os marcos (Spin) e o relógio (Clock) já vinham marcados (Tasks 12, 13, 18b, 19c, 21 e 26): os atributos
    batem com as peças que se mexem.
Nada disso sorteia: o mapa continua o mesmo (só ganha atributos, os Attachments do chafariz e as 2 peças fantasma)."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import beach  # noqa: E402
import boats  # noqa: E402
import build  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import landmarks  # noqa: E402
import letreiros  # noqa: E402
import neon  # noqa: E402
import plaza  # noqa: E402
import world  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import rows  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _pos(p):
    return p.props["CFrame"].p


@pytest.fixture(scope="module")
def mapa():
    """O que o gerador põe no Workspace (Map, Plots, Zones e Shops, numa pasta só) e as âncoras."""
    common.reset()
    root = Inst("Folder", "Workspace", children=world.build_world(build.read_asset_ids()))
    return root, list(common.ANCHORS)


def _anchors(mp, pred=lambda m: True):
    return [m for m in _walk(mp) if m.cls == "Model" and "Model3D" in m.attributes and pred(m)]


def _worldlife_block():
    text = open(CONFIG, encoding="utf-8").read()
    return re.search(r"Config\.WorldLife = \{(.*?)\n\}", text, re.S).group(1)


def _config_numbers(block, key):
    """Os números de `<key> = { a, b }` ou `<key> = a` dentro do bloco do Config."""
    m = re.search(rf"\b{key} = (\{{[^}}]*\}}|-?[\d.]+)", block)
    assert m, key
    return [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", m.group(1))]


# ---------------------------------------------------------------------------- o chafariz

def _arc(reach, rise, drop, n=60):
    """Os pontos (alcance, altura) do arco de um jato a partir da boca (a forma não depende da gravidade)."""
    g = 1.0
    vy = math.sqrt(2 * g * rise)
    T = vy / g + math.sqrt(2 * (rise + drop) / g)
    vh = reach / T
    return [(vh * T * i / n, vy * T * i / n - g * (T * i / n) ** 2 / 2) for i in range(n + 1)]


def _jets(mp):
    fountain = next(m for m in _anchors(mp) if m.attributes["Model3D"] == "Chafariz")
    ghost = fountain.find("Anchor")
    return fountain, ghost, [c for c in ghost.children if c.cls == "Attachment" and c.name == "Jato"]


def test_fountain_jets_are_attachments(mapa):
    """O chafariz (Fountain = true) leva um Attachment Jato na Anchor por jato de plaza.JETS: na boca (raio, altura e ângulo,
    no frame do modelo), olhando (LookVector) para onde a água vai no chão (para fora, ou para a coluna nos esguichos), com
    Style, Reach (o alcance no chão), Rise (quanto sobe acima da boca) e Drop (quanto o fim fica abaixo da boca). Cada estilo
    está no Config.WorldLife.Fountain.Styles."""
    mp, _ = mapa
    fountain, ghost, jets = _jets(mp)
    assert fountain.attributes["Fountain"] is True
    assert len(jets) == len(plaza.JETS) == 24
    styles = re.search(r"Styles = \{(.*?)\n\t\t\}", _worldlife_block(), re.S).group(1)
    for att, (style, r, y, ang, reach, rise, drop) in zip(jets, plaza.JETS):
        a = att.attributes
        assert a["Style"] == style and re.search(rf"\b{style} = \{{", styles), style
        assert a["Reach"] == pytest.approx(abs(reach)) and a["Rise"] == pytest.approx(rise) and a["Drop"] == pytest.approx(drop)
        cf = att.props["CFrame"]
        t = math.radians(ang)
        assert cf.p == pytest.approx((r * math.cos(t), y, r * math.sin(t)), abs=1e-6), style
        look = (-cf.r[2], -cf.r[5], -cf.r[8])  # a coluna Z da matriz, trocada de sinal
        way = 1 if reach > 0 else -1
        assert look == pytest.approx((way * math.cos(t), 0.0, way * math.sin(t)), abs=1e-6), style
    counts = {s: sum(1 for j in plaza.JETS if j[0] == s) for s in ("Esguicho", "Taca", "Cortina", "Bacia")}
    assert counts == {"Esguicho": 4, "Taca": 6, "Cortina": 6, "Bacia": 8}


def test_fountain_jets_start_on_the_model(mapa):
    """Cada jato nasce onde a água está no modelo Chafariz (art/blender/Praca.py, as bordas em plaza.RIMS): os esguichos no
    bico dourado de cada um dos 4 (o arco do modelo, até a coluna), os da taça na borda dela, em volta dos pés da estátua, as
    gotas na borda da bacia do meio (descendo a cortina) e os repuxos na água da bacia grande."""
    cup_r, cup_y = plaza.RIMS["cup"]
    plate_r, plate_y = plaza.RIMS["plate"]
    nozzle_r, nozzle_y = plaza.RIMS["nozzle"]
    for style, r, y, ang, reach, rise, drop in plaza.JETS:
        if style == "Esguicho":
            assert abs(r - nozzle_r) <= 0.15 and 0 < y - nozzle_y <= 0.4 and ang % 90 == 45 and reach < 0
        elif style == "Taca":
            assert 0 <= r - cup_r <= 0.15 and abs(y - cup_y) <= 0.1 and reach > 0
        elif style == "Cortina":
            assert 0 <= r - plate_r <= 0.1 and abs(y - plate_y) <= 0.1 and reach > 0 and rise == 0
        else:
            assert plaza.FOUNTAIN["pillar"][0] / 2 + 3 < r < plaza.RIMS["basin"] - 1 and reach > 0 and rise > 1


def test_fountain_jets_go_around_the_statue(mapa):
    """Nenhum arco passa pela estátua do mascote (a caixa dela no chafariz, girada como ela, com folga) e todos caem dentro
    da bacia grande, acima do fundo: a água fica no chafariz."""
    (x0, _, z0), (x1, h, z1) = plaza.MODELS["EstatuaMascote"]["box"]
    ry = math.radians(plaza.STATUE["ry"])
    cup = plaza.FOUNTAIN["cup"]
    pad = 0.15
    for style, r, y, ang, reach, rise, drop in plaza.JETS:
        t = math.radians(ang)
        way = 1 if reach > 0 else -1
        for d, dy in _arc(abs(reach), rise, drop):
            rr = r + way * d
            px, pz, py = rr * math.cos(t), rr * math.sin(t), y + dy
            # no frame da estátua (girada ry em Y, como CFrame.Angles)
            sx = px * math.cos(ry) - pz * math.sin(ry)
            sz = px * math.sin(ry) + pz * math.cos(ry)
            inside = x0 - pad < sx < x1 + pad and z0 - pad < sz < z1 + pad and cup - pad < py < cup + h + pad
            assert not inside, (style, ang, round(px, 2), round(py, 2), round(pz, 2))
            assert abs(rr) <= plaza.RIMS["basin"] and py >= 0.7, (style, ang, rr, py)


# ---------------------------------------------------------------------------- as gaivotas

def test_gulls_fly_over_the_sea(mapa):
    """6 gaivotas na Praia: as peças fantasma Gaivotas (invisíveis, sem colisão, toque nem consulta) com o atributo Gulls (quantas
    voam dali), em cima do mar dos dois lados, dentro da zona; a volta mais larga (o centro mais longe, Config Gulls.Spread, mais
    o raio maior) não chega na roda-gigante nem passa do muro do mundo."""
    mp, anchors = mapa
    zone = next(c for c in _walk(mp) if c.name == "Zone2Decor")
    spots = [p for p in _walk(zone) if p.name == "Gaivotas"]
    assert len(spots) == len(beach.GULLS["spots"]) == 2
    assert sum(p.attributes["Gulls"] for p in spots) == 6
    block = _worldlife_block()
    gulls = re.search(r"Gulls = \{(.*?)\n\t\},", block, re.S).group(1)
    reach = _config_numbers(gulls, "Spread")[0] + max(_config_numbers(gulls, "Radius"))
    height = _config_numbers(gulls, "Height")[0] + _config_numbers(gulls, "Bob")[0]
    x0 = world.zone_x0(2)
    wheel = next(pos for name, pos, *_ in anchors if name == "RodaGigante")
    shore = common.TERRAIN["Shore"]
    sides = set()
    for p in spots:
        x, y, z = _pos(p)
        assert p.props["Transparency"] == 1 and p.props["CanCollide"] is False and p.props["CanQuery"] is False
        assert p.props["CanTouch"] is False
        assert x0 < x < x0 + world.ZL and abs(z) - reach > shore - 10 and abs(z) + reach < world.EDGE, (x, z)
        assert 20 < y - height and y + height < 50, y
        # a roda-gigante: o aro (raio WHEEL["pod_r"] + a cápsula) em volta do eixo, e os pés no chão
        gap = math.hypot(x - wheel[0], z - wheel[2])
        assert gap > reach + landmarks.WHEEL["pod_r"] + 3, (x, z, wheel)
        sides.add(z > 0)
    assert sides == {True, False}


# ---------------------------------------------------------------------------- letreiros que piscam

def test_shop_signs_blink(mapa):
    """O letreiro de cada loja grande (Letreiro<Loja>) pisca as lâmpadas de neon do jeito dele (Blink e BlinkMode de
    letreiros.LETREIROS) e os letreiros da Cidade Neon continuam piscando o neon (Task 21). Todo rótulo do Blink tem peças de
    Neon no modelo."""
    mp, _ = mapa
    stats = rows()
    signs = {letreiros.model_name(shop): spec for shop, spec in letreiros.LETREIROS.items()}
    found = _anchors(mp, lambda m: m.attributes["Model3D"] in signs)
    assert sorted(m.attributes["Model3D"] for m in found) == sorted(signs)
    for m in found:
        spec = signs[m.attributes["Model3D"]]
        assert m.attributes["Blink"] == spec["blink"] and m.attributes["BlinkMode"] == spec["mode"]
    blinking = _anchors(mp, lambda m: "Blink" in m.attributes)
    kinds = {m.attributes["Model3D"] for m in blinking}
    assert {"LetreiroNeon", "Outdoor", "BarracaLanche"} <= kinds
    for m in blinking:
        parts = stats[m.attributes["Model3D"]]["parts"]
        for label in m.attributes["Blink"].split(","):
            assert any(p.startswith(label + "_") and p.endswith("_Neon") for p in parts), (m.attributes["Model3D"], label)


# ---------------------------------------------------------------------------- bandeirinhas e varais

def test_string_lights_and_pennants_sway(mapa):
    """Todo trecho do varal de luzes (VaralLuz) balança inteiro em volta da corda (Sway = neon.SWAY graus, um número: a tela
    gira o clone em volta do X da âncora, a corda). As bandeirinhas dos arcos das zonas (as peças Flag_ do modelo ArcoZona<n>,
    nas zonas de decor.ARCH_FLAGS) balançam em volta da linha de onde pendem: Sway = "Flag:<graus>" com Pivot_Flag e
    Axis_Flag (decor.PENNANTS: embaixo da viga, ao longo de Z); os arcos sem bandeirinhas não balançam."""
    mp, _ = mapa
    stats = rows()
    varais = _anchors(mp, lambda m: m.attributes["Model3D"] == "VaralLuz")
    assert varais
    for m in varais:
        assert m.attributes["Sway"] == pytest.approx(neon.SWAY) and 0 < neon.SWAY <= 15
    arches = _anchors(mp, lambda m: m.attributes["Model3D"].startswith("ArcoZona"))
    assert sorted(m.attributes["Model3D"] for m in arches) == [f"ArcoZona{n}" for n in range(1, 6)]
    (point, axis), = decor.PENNANTS.values()
    for m in arches:
        n = int(m.attributes["Model3D"][8:])
        flags = any(p.startswith("Flag_") for p in stats[m.attributes["Model3D"]]["parts"])
        assert flags == (n in decor.ARCH_FLAGS), n
        if flags:
            assert m.attributes["Sway"] == f"Flag:{decor.PENNANT_SWAY:g}"
            assert m.attributes["Pivot_Flag"].y == pytest.approx(point[1]) and m.attributes["Axis_Flag"].z == pytest.approx(1)
        else:
            assert "Sway" not in m.attributes and "Pivot_Flag" not in m.attributes


# ---------------------------------------------------------------------------- tudo o que se mexe bate com as peças

def test_life_attributes_match_the_moving_parts(mapa):
    """No mapa inteiro: Spin e Sway com rótulo ("<rótulo>:<número>") têm as peças que se mexem desse rótulo (Pivot_ e Axis_
    da âncora, as peças <rótulo>_ no modelo); o rpm é devagar (até 10) e o balanço pequeno; Hover só com Spin do mesmo rótulo;
    Bob só nos barcos; Clock só na torre do relógio, com os 8 ponteiros (os PonteiroMin... dos minutos)."""
    mp, _ = mapa
    stats = rows()
    seen = set()
    for m in _anchors(mp):
        a = m.attributes
        model = a["Model3D"]
        for key in ("Spin", "Sway"):
            value = a.get(key)
            if isinstance(value, str):
                label, number = value.split(":")
                seen.add(key)
                assert f"Pivot_{label}" in a and f"Axis_{label}" in a, (model, key)
                assert any(p.startswith(label + "_") for p in stats[model]["parts"]), (model, label)
                assert 0 < float(number) <= (10 if key == "Spin" else 15), (model, value)
        if "Hover" in a:
            assert a["Hover"].split(":")[0] == a["Spin"].split(":")[0], model
        if "Bob" in a:
            assert model in boats.BOATS, model
        if "Clock" in a:
            assert model == "TorreRelogio"
            hands = sorted(k[6:] for k in a if k.startswith("Pivot_"))
            assert len(hands) == 8 and sum(h.startswith("PonteiroMin") for h in hands) == 4
    assert seen == {"Spin", "Sway"}
