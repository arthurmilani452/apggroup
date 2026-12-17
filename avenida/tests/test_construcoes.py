"""Construções que ainda eram blocos (fase 3, Task 19c): o farol, a caixa-d'água, as casinhas e o muro do Deserto, o
carrossel e os enfeites do Bairro Nobre em volta da Joalheria (o chafariz, os portões, as palmeiras-imperiais, a balaustrada
e as topiarias), e o que mais a varredura achou em blocos sem tarefa (a cobertura do posto, a cerca branca e o parquinho do
Bairro, a passarela da Praia, os morros de neve da zona 7 e o morro com cratera da zona 8) viram âncoras dos modelos do Blender (art/blender/Construcoes.py;
as medidas em builder/structures.py), no lugar e no tamanho dos blocos de hoje (R-A9), sorteando o mesmo que antes.

O fecho do pedido "tudo em 3D" é a varredura test_no_blocky_leftovers: nenhum enfeite em blocos sobra no mapa sem uma tarefa
do plano que o troque (ou sem ser coisa de jogo).

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Construcoes)."""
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
import props  # noqa: E402
import skyline  # noqa: E402
import structures  # noqa: E402
import world  # noqa: E402
from common import RNG  # noqa: E402
from decor import B, C, D, FLOOR, Wg  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import BLENDER, _edge_points, _in_hitbox, _islands, _walk_inst, rows  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _corners, _flag, _kids, _name, _parts, _prop, _workspace  # noqa: E402

PLAN = os.path.join(HERE, "..", "..", "docs", "superpowers", "plans", "2026-12-16-avenida-fase3-mapa-3d.md")
GOLD = (255, 200, 61)

# o Model em blocos de cada construção -> o modelo da âncora dele, e quantas âncoras o mapa tem pelo menos (o portão e as
# topiarias de bola vêm com cada mansão, conferidos no test_structures_are_anchors; quantas mansões cabem depende da semente
# da zona 5)
HOLDERS = {"Lighthouse": {"Farol"}, "WaterTank": {"CaixaDagua"}, "AdobeHouse": {"CasaVila1", "CasaVila2"},
           "DesertWall": {"MuroDeserto"}, "Carousel": {"Carrossel"}, "Fountain": {"FonteNobre"}, "Gate": {"PortaoMansao"},
           "RoyalPalm": {"PalmeiraImperial"}, "Balustrade": {"Balaustrada"}, "Topiary": {"TopiariaBola", "TopiariaTorre"},
           "GasCanopy": {"CoberturaPosto"}, "PicketFence": {"CercaBranca"}, "Playground": {"Parquinho"},
           "Boardwalk": {"Passarela"}}
AT_LEAST = {"Farol": 1, "CaixaDagua": 2, "CasaVila1": 2, "CasaVila2": 2, "MuroDeserto": 2, "Carrossel": 2, "FonteNobre": 2,
            "PortaoMansao": 1, "PalmeiraImperial": 7, "Balaustrada": 10, "TopiariaBola": 2, "TopiariaTorre": 2,
            "CoberturaPosto": 1, "CercaBranca": 10, "Parquinho": 1, "Passarela": 2}


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    """O Workspace gerado e as âncoras (common.ANCHORS) dele."""
    ws = _workspace(tmp_path_factory.mktemp("construcoes"))
    return ws, list(common.ANCHORS)


# ---------------------------------------------------------------------------- a varredura

FLOOR_TOP = 1.0  # peça com o topo até 1 stud acima do chão é chão ou pintura (pista, calçada, piso, faixa, toalha)
TOUCH = 0.3  # peças a até 0,3 stud uma da outra (no mesmo Model) são o mesmo enfeite
MAX_PARTS = 3  # um enfeite de até 3 peças visíveis (a caixa de correio, o cone, a placa no poste) pode ficar em blocos

# O que pode continuar em blocos: (os Models que guardam as peças, os nomes das peças, o porquê). Só coisa de jogo ou o que
# outra tarefa do plano já troca, com o número dela. Um grupo de peças só passa se TODOS os nomes estão aqui; uma linha que
# não acha mais nada tem de sair (a tarefa dela já fez a troca).
LEFTOVERS = [
    (("Map",), ("Barrier", "BarrierPost", "BarrierSign", "BarrierStripe"),
     "jogo: a barreira sólida que fecha o mapa no fim da zona 5 (o visual das obras atrás dela é da Task 33)"),
    (("JunkShop",), ("AwningPost", "AwningStripe", "AwningValance", "Back", "Barrel", "Counter", "CounterTop", "Crate", "Lamp",
                     "Scrap", "ScrapPiston", "ScrapSheet", "Side", "Tire", "Title", "TitleFrame", "TitleLeg"),
     "Task 26: o Ferro-Velho vira o modelo FerroVelho (o balcão de compra continua com o nome e o lugar de jogo)"),
    (("PlazaDecor",), ("FountainBasin", "FountainBowl", "FountainBowlWater", "FountainCup", "FountainJet", "FountainNeck",
                       "FountainPillar", "FountainRim", "FountainSpray", "FountainWater"),
     "Task 26: o chafariz da praça vira o modelo Chafariz"),
    (("StreetLife",), ("LightBulb", "LightCable"), "Task 21: o varal de luzes vira a âncora VaralLuz em todo o mapa"),
    (("Zone4Decor",), ("Billboard", "BillboardFrame", "BillboardNeon", "BillboardPost"),
     "Task 21: os 4 outdoors de poste da Cidade Neon (Zone4Decor, Billboard*) viram âncora Outdoor do Blender (moldura, poste e "
     "luzes), com a tela no mesmo lugar"),
    (("Zone6Decor", "Zone7Decor", "Zone8Decor"),
     ("Column", "FloorSlab", "ScPlank", "ScPole", "ScRail", "CraneBase", "CraneBrace", "CraneCab", "CraneCable",
      "CraneCounterJib", "CraneHook", "CraneJib", "CraneLoad", "CranePeak", "CraneTower", "CraneWeight", "SoonSign", "SignPost"),
     "Task 33: as zonas em obras (world.construction e crane viram Guindaste, Tapume e Operario)"),
    (("BarrierCones",), ("Cone", "ConeBase", "ConeStripe", "ConeTip", "BarLeg", "BarStripe"),
     "Task 33: os cones e cavaletes da barreira das obras (BarrierCones) viram âncoras Cone e Cavalete"),
]


def _visible(p):
    t = _prop(p, "Transparency")
    return t is None or float(t.text) < 1


def _aabb(p):
    pts = _corners(p)
    return [min(q[i] for q in pts) for i in range(3)], [max(q[i] for q in pts) for i in range(3)]


def _blocky_objects(mp):
    """Os enfeites em blocos do mapa: [(nome do Model que guarda as peças, [(nome, min, max)])]. Fica de fora o que está
    dentro de uma âncora (o Swaps troca), o invisível e o chão (topo até FLOOR_TOP). As peças soltas de cada Model (ou Folder)
    que se tocam (a até TOUCH) são um enfeite só."""
    out = []

    def visit(holder):
        loose = []
        for child in holder.findall("Item"):
            cls = child.get("class")
            if cls == "Model" and "Model3D" in _attrs(child):
                continue
            if cls in ("Model", "Folder"):
                visit(child)
            elif cls in PART_CLASSES and _visible(child):
                lo, hi = _aabb(child)
                if hi[1] > FLOOR_TOP:
                    loose.append((_name(child), lo, hi))
        parent = list(range(len(loose)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        order = sorted(range(len(loose)), key=lambda i: loose[i][1][0])
        for n, i in enumerate(order):
            for j in order[n + 1:]:
                if loose[j][1][0] > loose[i][2][0] + TOUCH:
                    break
                if all(loose[j][1][a] <= loose[i][2][a] + TOUCH and loose[i][1][a] <= loose[j][2][a] + TOUCH for a in range(3)):
                    parent[find(i)] = find(j)
        groups = {}
        for i in range(len(loose)):
            groups.setdefault(find(i), []).append(loose[i])
        out.extend((_name(holder), g) for g in groups.values())

    visit(mp)
    return out


def test_no_blocky_leftovers(mapa):
    """Todo enfeite do Map com mais de 3 peças visíveis é âncora (o Swaps troca pelo modelo do Blender) ou está na lista
    LEFTOVERS, com o motivo: coisa de jogo ou o que outra tarefa do plano já troca (o número da tarefa, que existe no plano).
    O mapa põe quase todo enfeite como peças soltas no Model da zona: as peças que se tocam são um enfeite (o que está dentro
    de uma âncora, o invisível e o chão ficam de fora). Uma linha da lista que não acha mais nada tem de sair."""
    ws, _ = mapa
    plan = open(PLAN, encoding="utf-8").read()
    tasks = set(re.findall(r"^### Task (\w+):", plan, re.M))
    for holders, names, why in LEFTOVERS:
        m = re.match(r"(?:Task (\w+)|jogo):", why)
        assert m, why
        assert m.group(1) is None or m.group(1) in tasks, (why, "tarefa que não existe no plano")
    used = [0] * len(LEFTOVERS)
    bad = []
    for holder, parts in _blocky_objects(_kids(ws)["Map"]):
        if len(parts) <= MAX_PARTS:
            continue
        names = {n for n, _, _ in parts}
        hit = [k for k, (holders, allowed, _) in enumerate(LEFTOVERS) if holder in holders and names <= set(allowed)]
        if hit:
            used[hit[0]] += 1
            continue
        lo = [min(p[1][a] for p in parts) for a in range(3)]
        bad.append((holder, sorted(names), len(parts), (round(lo[0]), round(lo[2]))))
    assert bad == [], bad[:12]
    stale = [LEFTOVERS[k][2] for k, n in enumerate(used) if n == 0]
    assert stale == [], stale


# ---------------------------------------------------------------------------- as âncoras no mapa

def _holders(mp):
    """{nome do Model em blocos: [Model de âncora]} das construções."""
    out = {}
    for m in mp.iter("Item"):
        if m.get("class") == "Model" and _name(m) in HOLDERS and "Model3D" in _attrs(m):
            out.setdefault(_name(m), []).append(m)
    return out


def test_structures_are_anchors(mapa):
    """Cada construção é âncora do modelo dela (HOLDERS), quantas o mapa tem (AT_LEAST), e cada mansão tem o portão e as
    2 topiarias de bola dela (o world.biome_nobre põe os três junto com a mansão); só as Hitboxes colidem (CanTouch
    desligado, CanQuery ligado) e nenhum bloco colide. Nenhuma peça em blocos delas fica solta, fora da âncora."""
    ws, anchors = mapa
    mp = _kids(ws)["Map"]
    found = _holders(mp)
    count = {}
    for holder, models in found.items():
        for m in models:
            name = _attrs(m)["Model3D"]
            assert name in HOLDERS[holder], (holder, name)
            count[name] = count.get(name, 0) + 1
            for p in _parts(m):
                if _name(p) == "Hitbox":
                    assert _flag(p, "CanCollide") and not _flag(p, "CanTouch") and _flag(p, "CanQuery"), name
                elif _name(p) != "Anchor":
                    assert not _flag(p, "CanCollide"), (name, _name(p))
    for name, n in AT_LEAST.items():
        assert count.get(name, 0) >= n, (name, count)
    mansions = sum(1 for a in anchors if a[0] == "Mansao")
    assert count.get("PortaoMansao", 0) == mansions and count.get("TopiariaBola", 0) == 2 * mansions, (mansions, count)
    inside = {id(p) for m in mp.iter("Item") if m.get("class") == "Model" and "Model3D" in _attrs(m) for p in _parts(m)}
    names = {"LighthouseRock", "LighthouseLamp", "LighthouseRoof", "WaterTank", "TankLeg", "TankRoof", "TankLadder", "AdobeBody",
             "AdobeRoof", "ArchRock", "GazeboFloor", "GazeboColumn", "GazeboRoof", "GatePillar", "GateBar", "GateRail",
             "PalmCrown", "Frond", "BalPillar", "BalRail", "TopiaryPot", "Topiary", "CanopyRoof", "GasPump", "FencePost",
             "FenceBoard", "SlideDeck", "SwingPost", "Boardwalk", "BoardwalkRail"}
    zone5 = _kids(mp)["Zone5Decor"]
    loose = [_name(p) for p in _parts(mp) if _name(p) in names and id(p) not in inside]
    loose += [_name(p) for p in _parts(zone5) if _name(p).startswith("Fountain") and id(p) not in inside]
    assert loose == [], loose[:10]


def test_zone7_hills_are_mountain_anchors(mapa):
    """Os morros de neve da zona 7 (4 lajes de 60 x 50 na escada, a de cima de neve) são âncoras do modelo do horizonte
    (MontanhaNeve<k>, skyline.mountain_model) esticadas para a altura dos blocos, as faixas na cor dos blocos e a neve na cor
    da neve; nada colide."""
    ws, _ = mapa
    zone = _kids(_kids(ws)["Map"])["Zone7Decor"]
    hills = [m for m in zone.findall("Item") if m.get("class") == "Model" and _name(m) == "Hill"]
    assert hills
    for m in hills:
        attrs = _attrs(m)
        assert attrs["Model3D"].startswith("MontanhaNeve"), attrs
        k = skyline.MOUNTAIN_RATIOS[int(attrs["Model3D"][-1])]
        assert attrs["Model3DScale"] == pytest.approx((0.6, 49 / (100 / k), 0.6), abs=1e-6)
        assert attrs["Color_Snow"] == common.ZONE_COLORS[7][0]
        assert attrs["Color_Rock"] == common.ZONE_COLORS[7][1]
        blocks = [p for p in _parts(m) if _name(p) == "Hill"]
        assert len(blocks) == 4 and not any(_flag(p, "CanCollide") for p in _parts(m)), len(blocks)
    loose = [p for p in zone.findall("Item") if p.get("class") == "Part" and _name(p) == "Hill"]
    assert loose == []


def test_zone8_hill_is_mountain_anchor(mapa):
    """O morro com cratera da zona 8 (5 lajes de 90 x 80 na escada e a cratera de lava em cima) é âncora do modelo de
    montanha com ponta (MontanhaNeve<k>, world.lava_hill) esticada para a altura dos blocos (91), as faixas na cor das lajes
    e a ponta na cor da lava; a cratera fica dentro da âncora e nada colide."""
    ws, _ = mapa
    zone = _kids(_kids(ws)["Map"])["Zone8Decor"]
    hills = [m for m in zone.findall("Item") if m.get("class") == "Model" and _name(m) == "Hill"]
    assert hills
    pal = common.ZONE_COLORS[8]
    for m in hills:
        attrs = _attrs(m)
        assert attrs["Model3D"].startswith("MontanhaNeve"), attrs
        k = skyline.MOUNTAIN_RATIOS[int(attrs["Model3D"][-1])]
        assert attrs["Model3DScale"] == pytest.approx((0.9, 91 / (100 / k), 0.9), abs=1e-6)
        assert attrs["Color_Snow"] == pal[1]
        assert attrs["Color_Rock"] == pal[0]
        names = [_name(p) for p in _parts(m) if _name(p) != "Anchor"]
        assert sorted(names) == ["Crater"] + ["Hill"] * 5 and not any(_flag(p, "CanCollide") for p in _parts(m)), names
    loose = [p for p in zone.findall("Item") if p.get("class") == "Part" and _name(p) in ("Hill", "Crater")]
    assert loose == []


def test_bases_decor_full_again(mapa):
    """R-A16: o orçamento por vista deixa as bases com a decoração toda de volta (a Task 19b tinha tirado um tufo de flores em
    cada 2 e um arbusto de fora em cada 2): 100 tufos de flores e 58 arbustos no mapa, como antes da 19b."""
    _, anchors = mapa
    names = [a[0] for a in anchors]
    assert names.count("Flores") == 100, names.count("Flores")
    assert sum(1 for n in names if n.startswith("Arbusto")) == 58


def test_spin_and_glass_attributes(mapa):
    """A luz do farol e o giro do carrossel são peças que se mexem: Spin = "<rótulo>:<rpm>" e Pivot_/Axis_ (structures.SPIN,
    que o models.json também grava); o vidro da lanterna e a água do chafariz com Alpha_ (structures.ALPHAS)."""
    ws, _ = mapa
    mp = _kids(ws)["Map"]
    seen = set()
    for m in mp.iter("Item"):
        if m.get("class") != "Model" or "Model3D" not in _attrs(m):
            continue
        attrs = _attrs(m)
        name = attrs["Model3D"]
        if name not in structures.MODELS:
            continue
        seen.add(name)
        assert attrs.get("Spin") == structures.spin_attribute(name), (name, attrs.get("Spin"))
        for label, (point, axis) in structures.SPIN.get(name, {}).items():
            assert attrs[f"Pivot_{label}"] == pytest.approx(point, abs=1e-5) and attrs[f"Axis_{label}"] == pytest.approx(axis), name
        for label, alpha in structures.ALPHAS.get(name, {}).items():
            assert attrs[f"Alpha_{label}"] == pytest.approx(alpha), name
    assert structures.spin_attribute("Farol") == "Luz:4" and structures.spin_attribute("Carrossel") == "Giro:3"
    assert {"Farol", "Carrossel", "FonteNobre"} <= seen
    stats = rows()
    for name, spins in structures.SPIN.items():
        got = stats[name].get("spin_axes", {})
        assert set(got) == set(spins), (name, got)
        for label, (point, axis) in spins.items():
            assert got[label]["point"] == pytest.approx(list(point), abs=1e-3) and got[label]["axis"] == pytest.approx(list(axis))


# ---------------------------------------------------------------------------- os ajudantes: o sorteio, os blocos e as Hitboxes

def _isolated(build):
    """Roda `build(parent)` sem mexer no sorteio nem nos registros do gerador; devolve o parent."""
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        parent = Inst("Model", "Test")
        build(parent)
        return parent
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


# Cópias literais do código em blocos de antes da Task 19c (props.py, skyline.py e world.py em 19a0189): provam que os
# ajudantes novos sorteiam o mesmo e põem os mesmos blocos enquanto a versão em blocos (o reserva sem modelo) existir. Quando
# esses ajudantes pararem de desenhar blocos, estas cópias e os testes que as usam podem sair.

def _old_royal_palm(parent, x, z, y0=FLOOR, s=1.0):
    h1, h2 = 6.5 * s, 5.5 * s
    C(parent, "PalmTrunk", x, y0 + h1 / 2, z, h1, 1.5 * s, (200, 195, 185), "Concrete", solid=s >= 0.9)
    C(parent, "PalmTrunk", x, y0 + h1 + h2 / 2, z, h2, 1.25 * s, (210, 205, 195), "Concrete")
    top = y0 + h1 + h2
    C(parent, "PalmCrown", x, top + 1.1 * s, z, 2.2 * s, 1.3 * s, (90, 150, 70), "LeafyGrass")
    base = RNG.uniform(0, 60)
    for k in range(6):
        ry = base + k * 60
        r = math.radians(ry)
        ox, oz = -math.sin(r) * 2.8 * s, -math.cos(r) * 2.8 * s
        Wg(parent, "Frond", x + ox, top + 2.0 * s + k * 0.05, z + oz, 1.9 * s, 1.4 * s, 5.4 * s,
           RNG.choice([(50, 140, 70), (70, 160, 80), (40, 125, 65)]), "LeafyGrass", ry=ry, shadow=True)


def _old_topiary(parent, x, z, y0=FLOOR, kind="ball", pot=(240, 240, 235), leaf=(40, 110, 55)):
    D(parent, "TopiaryPot", x, y0 + 0.6, z, 1.6, 1.2, 1.6, pot, "Marble")
    if kind == "stack":
        for k, (d, y) in enumerate(((2.2, 2.2), (1.7, 3.8), (1.2, 5.0))):
            B(parent, "Topiary", x, y0 + y, z, d, leaf, "LeafyGrass")
    else:
        C(parent, "TopiaryStem", x, y0 + 2.0, z, 1.8, 0.3, (110, 76, 48), "Wood")
        B(parent, "Topiary", x, y0 + 3.7, z, 2.6, leaf, "LeafyGrass")


def _old_balustrade(parent, x0, x1, z, y0=decor.SIDEWALK, gold=GOLD):
    w = x1 - x0 - 0.2
    cx = (x0 + x1) / 2
    D(parent, "BalBase", cx, y0 + 0.2, z, w, 0.4, 0.7, (235, 232, 225), "Marble", shadow=False)
    D(parent, "BalSpindles", cx, y0 + 0.9, z, w - 0.4, 1.1, 0.3, (240, 238, 232), "Marble", shadow=False)
    D(parent, "BalRail", cx, y0 + 1.55, z, w, 0.3, 0.6, (245, 243, 238), "Marble", shadow=False)
    for x in (x0 + 0.55, x1 - 0.55):
        D(parent, "BalPillar", x, y0 + 0.925, z, 1.0, 1.95, 1.0, (245, 243, 238), "Marble", shadow=False)
        B(parent, "BalBall", x, y0 + 2.2, z, 0.7, gold, "Metal", exact=True)


def _old_pump_island(parent, x, z, ry, y0=FLOOR):
    L = decor.frame(x, z, ry)
    decor.DL(parent, "PumpIsland", L, 0, 0, y0 + 0.4, 2.2, 0.8, 7.0, (220, 220, 225), "Concrete", ry, solid=True, shadow=False)
    for k in (-1, 1):
        decor.DL(parent, "GasPump", L, 0, k * 1.9, y0 + 0.8 + 1.6, 1.5, 3.2, 1.1, (200, 60, 50), "SmoothPlastic", ry, solid=True,
                 shadow=True, exact=True)
        decor.DL(parent, "GasPumpScreen", L, 0.8, k * 1.9, y0 + 0.8 + 2.4, 0.1, 0.8, 0.8, (46, 230, 160), "Neon", ry, exact=True)
        decor.DL(parent, "GasPumpTop", L, 0, k * 1.9, y0 + 0.8 + 3.35, 1.7, 0.3, 1.3, (255, 245, 220), "SmoothPlastic", ry, exact=True)


def _old_gas_canopy(parent, x, z, ry, w=24.0, d=14.0, y0=FLOOR, color=(200, 60, 50)):
    m = Inst("Model", "GasCanopy")
    L = decor.frame(x, z, ry)
    hgt = 8.2
    for k in (-1, 1):
        for j in (-1, 1):
            decor.DL(m, "CanopyPost", L, k * (w / 2 - 3), j * (d / 2 - 2.5), y0 + hgt / 2, 0.9, hgt, 0.9, (235, 235, 240), "Metal", ry,
                     solid=True)
    decor.DL(m, "CanopyRoof", L, 0, 0, y0 + hgt + 0.6, w, 1.2, d, (250, 250, 250), "SmoothPlastic", ry, shadow=True)
    decor.DL(m, "CanopyStripe", L, 0, 0, y0 + hgt + 0.55, w + 0.2, 0.6, d + 0.2, color, "SmoothPlastic", ry, exact=True, shadow=False)
    glow = decor.DL(m, "CanopyLight", L, 0, 0, y0 + hgt - 0.08, w - 4, 0.12, 1.2, (255, 250, 230), "Neon", ry, exact=True)
    decor.light(glow, (255, 245, 220), 26.0, 1.0)
    for k in (-1, 1):
        _old_pump_island(m, *L(k * (w / 2 - 7.5), 0), ry, y0)
    parent.add(m)
    return m


def _old_lighthouse(m, x, z):
    y = common.TERRAIN["WaterTop"] - 0.6
    skyline._sk(m, "LighthouseRock", x, y + 2.5, z, 26, 5, 22, (120, 115, 110), "Rock", ry=20)
    for i, c in enumerate(((245, 245, 245), (220, 60, 50), (245, 245, 245), (220, 60, 50))):
        C(m, "Lighthouse", x, y + 5 + i * 7 + 3.5, z, 7, 9 - i * 0.8, c, exact=True, shadow=False)
    C(m, "LighthouseLamp", x, y + 5 + 28 + 2, z, 4, 5, (255, 230, 150), "Neon", exact=True, shadow=False)
    C(m, "LighthouseRoof", x, y + 5 + 28 + 5, z, 2, 6.5, (220, 60, 50), exact=True, shadow=False)


def _old_tank(m, x, z):
    for dx, dz in ((-3, -3), (-3, 3), (3, -3), (3, 3)):
        D(m, "TankLeg", x + dx, FLOOR + 6, z + dz, 0.6, 12, 0.6, (120, 90, 70), "Wood", solid=True, shadow=True)
    C(m, "WaterTank", x, FLOOR + 15, z, 6, 9, (110, 160, 190), "Metal", solid=True, shadow=True)
    C(m, "TankRoof", x, FLOOR + 18.6, z, 1.2, 10, (190, 100, 70), "Metal", shadow=True)
    C(m, "TankRoofTop", x, FLOOR + 19.7, z, 1.0, 4, (190, 100, 70), "Metal")
    D(m, "TankLadder", x + 4.7, FLOOR + 8, z, 0.3, 16, 1.4, (90, 70, 60), "Metal")


def _old_adobe(m, x, z, w, d, side, wall):
    zf = z - side * d / 2
    D(m, "AdobeBody", x, FLOOR + 3.2, z, w, 6.4, d, wall, "Sandstone", solid=True)
    D(m, "AdobeRoof", x, FLOOR + 6.4 + 0.4, z, w + 1, 0.8, d + 1, (170, 90, 65), "Sandstone", shadow=True)
    D(m, "Door", x, FLOOR + 2.5, zf - side * 0.15, 3, 5, 0.3, (110, 70, 45), "Wood")
    D(m, "Window", x + w / 3.2, FLOOR + 4, zf - side * 0.15, 2.4, 2, 0.3, (90, 60, 45), "Wood")
    decor.awning(m, x, FLOOR + 5.4, zf - side * 1.3, 4.6, 2.4, [(90, 150, 80), (240, 230, 200)], ry=0 if side > 0 else 180)


def _old_arch(m, x, z):
    for k in (-1, 1):
        D(m, "ArchRock", x + k * 9, FLOOR + 7, z, 6, 14, 7, (200, 110, 75), "Sandstone", ry=k * 4, solid=True, shadow=True)
    D(m, "ArchRock", x, FLOOR + 15.5, z, 26, 4.2, 6.4, (210, 120, 80), "Sandstone", ry=2, shadow=True)
    D(m, "ArchRock", x - 2, FLOOR + 18.2, z + 0.4, 15, 1.6, 4.6, (220, 135, 85), "Sandstone", ry=5, shadow=True)


def _old_gazebo(m, x, z, gold):
    C(m, "GazeboFloor", x, FLOOR + 0.3, z, 0.6, 11, (240, 240, 235), "Marble")
    for k in range(6):
        a = k * math.pi / 3
        C(m, "GazeboColumn", x + 4.4 * math.cos(a), FLOOR + 3.6, z + 4.4 * math.sin(a), 6.6, 0.7, (250, 250, 250), "Marble", solid=True)
    C(m, "GazeboRoof", x, FLOOR + 7.3, z, 0.8, 11.4, gold, "Metal", exact=True)
    C(m, "GazeboRoofTop", x, FLOOR + 8.1, z, 0.8, 6, (240, 240, 235), "Marble")


def _old_fountain(m, x, z, gold):
    C(m, "FountainBasin", x, FLOOR + 0.7, z, 1.4, 12, (235, 235, 240), "Marble", solid=True)
    C(m, "FountainWater", x, FLOOR + 1.45, z, 0.2, 10.4, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(m, "FountainPillar", x, FLOOR + 3.4, z, 4, 1.6, (235, 235, 240), "Marble", solid=True)
    C(m, "FountainBowl", x, FLOOR + 5.6, z, 0.6, 5, gold, "Metal", exact=True)
    B(m, "FountainTop", x, FLOOR + 6.5, z, 1.4, gold, "Metal", exact=True)


def _old_gate(m, x, gz, gold):
    for k in (-1, 1):
        D(m, "GatePillar", x + k * 5.2, FLOOR + 3, gz, 1.6, 6, 1.6, (245, 245, 240), "Marble", solid=True)
        B(m, "GatePillarBall", x + k * 5.2, FLOOR + 6.6, gz, 1.4, gold, "Metal", exact=True)
        decor.hedge(m, x + k * 11.2, gz, 9.6, 2.2, 3.2, color=(35, 100, 50))
    for k in range(7):
        D(m, "GateBar", x - 3.3 + k * 1.1, FLOOR + 2.4, gz, 0.3, 4.6, 0.3, gold, "Metal", exact=True, solid=True)
    D(m, "GateRail", x, FLOOR + 4.85, gz, 8.6, 0.4, 0.4, gold, "Metal", exact=True)
    D(m, "GateRail", x, FLOOR + 0.7, gz, 8.6, 0.3, 0.35, gold, "Metal", exact=True)


def _old_fence(m, cx, zy, k, u0, u1, trim):
    fx = cx + k * (u0 + u1) / 2
    D(m, "FenceRail", fx, FLOOR + 1.45, zy, u1 - u0, 0.3, 0.25, trim, "WoodPlanks", shadow=False)
    D(m, "FenceBoard", fx, FLOOR + 0.75, zy, u1 - u0 - 0.1, 0.9, 0.2, trim, "WoodPlanks", shadow=False)
    D(m, "FencePost", cx + k * u0, FLOOR + 1.0, zy, 0.45, 2.0, 0.45, trim, "WoodPlanks")
    D(m, "FencePost", cx + k * (u1 - 0.15), FLOOR + 0.95, zy, 0.4, 1.9, 0.4, trim, "WoodPlanks")


def _old_playground(m, x, z):
    D(m, "SlideDeck", x - 3, FLOOR + 4, z, 3, 0.5, 3, (255, 200, 61), exact=True, shadow=True)
    for dx, dz in ((-1.3, -1.3), (-1.3, 1.3), (1.3, -1.3), (1.3, 1.3)):
        D(m, "SlideLeg", x - 3 + dx, FLOOR + 1.9, z + dz, 0.3, 3.8, 0.3, (60, 120, 220), "Metal", exact=True)
    Wg(m, "Slide", x + 1.5, FLOOR + 2.0, z, 2.2, 3.8, 6, (60, 190, 230), ry=-90, exact=True, shadow=True)
    for dx in (6.0, 9.5):
        D(m, "SwingPost", x + dx, FLOOR + 2.6, z - 2.6, 0.35, 5.2, 0.35, (255, 90, 80), "Metal", exact=True, solid=True)
        D(m, "SwingPost", x + dx, FLOOR + 2.6, z + 2.6, 0.35, 5.2, 0.35, (255, 90, 80), "Metal", exact=True, solid=True)
        D(m, "SwingBar", x + dx, FLOOR + 5.35, z, 0.35, 0.3, 5.6, (255, 90, 80), "Metal", exact=True)
        D(m, "SwingSeat", x + dx, FLOOR + 1.3, z, 1.4, 0.2, 0.7, (255, 200, 61), exact=True)
        D(m, "SwingRope", x + dx, FLOOR + 3.3, z, 0.12, 3.9, 0.12, (60, 60, 60))


def _old_boardwalk(m, px, z0, z1):
    D(m, "Boardwalk", px, 0.2, (z0 + z1) / 2, 4.6, 0.8, abs(z1 - z0), (175, 130, 85), "WoodPlanks", solid=True, shadow=False)
    for k in (-1, 1):
        D(m, "BoardwalkRail", px + k * 2.45, 1.6, (z0 + z1) / 2, 0.3, 0.3, abs(z1 - z0) - 6, (240, 240, 235), "Wood", shadow=False)
        for t in (0.06, 0.5, 0.94):
            D(m, "BoardwalkPost", px + k * 2.45, 0.9, z0 + (z1 - z0) * t, 0.4, 1.6, 0.4, (240, 240, 235), "Wood")


def _old_hills(m, x, z, pal):
    for i in range(4):
        k = 1 - i * 0.24
        c = pal[0] if i == 3 else pal[1]
        D(m, "Hill", x, FLOOR + i * 12 + 6.5, z, 60 * k, 13, 50 * k, c, "Snow" if i == 3 else "Slate", ry=i * 7, shadow=True)


def _old_lava_hill(m, x, z, pal):
    for i in range(5):
        k = 1 - i * 0.18
        D(m, "Hill", x, FLOOR + i * 18 + 9.5, z, 90 * k, 19, 80 * k, pal[0], "Slate", ry=i * 6, shadow=True)
    D(m, "Crater", x, FLOOR + 91 + 0.3, z, 26, 0.6, 22, pal[1], "Neon", exact=True, ry=24, shadow=False)


def _hedge(m, x, gz):
    return lambda k: decor.hedge(m, x + k * 11.2, gz, 9.6, 2.2, 3.2, color=(35, 100, 50))


# (nome, novo, velho): o mesmo lugar e os mesmos parâmetros, com os que mudam o sorteio
CASES = [
    ("palmeira", lambda p: props.royal_palm(p, 3, 4, FLOOR, 1.07), lambda p: _old_royal_palm(p, 3, 4, FLOOR, 1.07)),
    ("palmeira baixa", lambda p: props.royal_palm(p, 3, 4, FLOOR, 0.8), lambda p: _old_royal_palm(p, 3, 4, FLOOR, 0.8)),
    ("topiaria", lambda p: props.topiary(p, 3, 4), lambda p: _old_topiary(p, 3, 4)),
    ("topiaria torre", lambda p: props.topiary(p, 3, 4, kind="stack"), lambda p: _old_topiary(p, 3, 4, kind="stack")),
    ("cobertura", lambda p: props.gas_canopy(p, 500, 40, 180), lambda p: _old_gas_canopy(p, 500, 40, 180)),
    ("farol", lambda p: skyline.lighthouse(p, 370, 330), lambda p: _old_lighthouse(p, 370, 330)),
    ("caixa-d'água", lambda p: props.water_tank(p, 470, -43), lambda p: _old_tank(p, 470, -43)),
    ("casinha", lambda p: props.adobe_house(p, 495, -57, 11.4, 11.2, -1, (190, 100, 70), 0),
     lambda p: _old_adobe(p, 495, -57, 11.4, 11.2, -1, (190, 100, 70))),
    ("casinha 2", lambda p: props.adobe_house(p, 513, 62, 13.7, 12.7, 1, (190, 100, 70), 1),
     lambda p: _old_adobe(p, 513, 62, 13.7, 12.7, 1, (190, 100, 70))),
    ("muro", lambda p: props.desert_wall(p, 601, -95), lambda p: _old_arch(p, 601, -95)),
    ("carrossel", lambda p: props.carousel(p, 870, 113, GOLD), lambda p: _old_gazebo(p, 870, 113, GOLD)),
    ("chafariz", lambda p: props.nobre_fountain(p, 868, 44, GOLD), lambda p: _old_fountain(p, 868, 44, GOLD)),
    ("portão", lambda p: props.mansion_gate(p, 919, 61.5, 1, GOLD, _hedge(p, 919, 61.5)), lambda p: _old_gate(p, 919, 61.5, GOLD)),
    ("portão do outro lado", lambda p: props.mansion_gate(p, 959, -93, -1, GOLD, _hedge(p, 959, -93)),
     lambda p: _old_gate(p, 959, -93, GOLD)),
    ("cerca", lambda p: props.picket_fence(p, 140, 52, 1, 1.7, 8.9, (250, 248, 240)),
     lambda p: _old_fence(p, 140, 52, 1, 1.7, 8.9, (250, 248, 240))),
    ("cerca do outro lado", lambda p: props.picket_fence(p, 140, -52, -1, 1.7, 9.4, (250, 248, 240)),
     lambda p: _old_fence(p, 140, -52, -1, 1.7, 9.4, (250, 248, 240))),
    ("parquinho", lambda p: props.playground(p, 115, 62), lambda p: _old_playground(p, 115, 62)),
    ("passarela", lambda p: props.boardwalk(p, 388, 24.2, 71.95), lambda p: _old_boardwalk(p, 388, 24.2, 71.95)),
    ("passarela do outro lado", lambda p: props.boardwalk(p, 300, -24.2, -71.95), lambda p: _old_boardwalk(p, 300, -24.2, -71.95)),
    ("morros", lambda p: world.snow_hill(p, 1270, 190, common.ZONE_COLORS[7]), lambda p: _old_hills(p, 1270, 190, common.ZONE_COLORS[7])),
    ("morro do vulcão", lambda p: world.lava_hill(p, 1580, 200, common.ZONE_COLORS[8]),
     lambda p: _old_lava_hill(p, 1580, 200, common.ZONE_COLORS[8])),
]
BALUSTRADES = [(860.0, 882.0), (888.0, 894.7), (904.0, 917.5), (1030.0, 1036.2)]


def _same_draws(new, old, seed):
    states = []
    for build in (new, old):
        common.RNG.seed(seed)
        _isolated(build)
        states.append(common.RNG.random())
    return states


@pytest.mark.parametrize("seed", [1, 7, 20261215])
def test_helpers_draw_the_same_random_numbers(seed):
    """Cada construção sorteia o mesmo que a versão em blocos de antes, na mesma ordem (o mapa é semeado: sortear a mais ou a
    menos muda tudo o que vem depois), também a balaustrada em trechos."""
    for name, new, old in CASES:
        a, b = _same_draws(new, old, seed)
        assert a == b, name
    for x0, x1 in BALUSTRADES:
        a, b = _same_draws(lambda p: props.balustrade(p, x0, x1, 24.4, FLOOR), lambda p: _old_balustrade(p, x0, x1, 24.4, FLOOR), seed)
        assert a == b, (x0, x1)


def _geom(p):
    """(nome, forma, a peça no mundo) sem depender de como o giro foi escrito: as 8 quinas arredondadas do bloco; do cilindro
    (forma 2), o centro, o comprimento, o diâmetro e o eixo (um cilindro em pé girado em Y é o mesmo cilindro)."""
    s, cf = p.props["Size"], p.props["CFrame"]
    shape = p.props.get("Shape")
    if shape is not None and shape.value == common.CYL:
        axis = tuple(round(abs(cf.r[3 * i]), 3) + 0.0 for i in range(3))
        return p.name, shape.value, (tuple(round(c, 3) + 0.0 for c in cf.p), round(s.x, 3), round(s.y, 3), axis)
    pts = []
    for a in (-1, 1):
        for b in (-1, 1):
            for c in (-1, 1):
                loc = (a * s.x / 2, b * s.y / 2, c * s.z / 2)
                pts.append(tuple(round(cf.p[i] + sum(cf.r[3 * i + k] * loc[k] for k in range(3)), 3) + 0.0 for i in range(3)))
    return p.name, -1 if shape is None else shape.value, tuple(sorted(pts))


def _color(p):
    c = p.props["Color"]
    return c.r, c.g, c.b


def _parts_of(parent):
    return [p for p in _walk_inst(parent) if p.cls in PART_CLASSES]


@pytest.mark.parametrize("name,new,old", CASES, ids=[c[0] for c in CASES])
def test_blocks_stay_and_hitboxes_are_the_old_solid_blocks(name, new, old):
    """R-A9: cada ajudante põe os mesmos blocos de antes (nome, lugar, tamanho e cor), só que nenhum colide; as Hitboxes são
    exatamente os blocos que colidiam (a mesma peça no mundo); e a âncora fica dentro do Model dos blocos."""
    common.RNG.seed(11)
    got = _isolated(new)
    common.RNG.seed(11)
    want = _isolated(old)
    blocks = [p for p in _parts_of(got) if p.name not in ("Hitbox", "Anchor")]
    before = [p for p in _parts_of(want) if p.name not in ("Hitbox", "Anchor")]  # (as cercas vivas do portão já eram âncoras)
    assert sorted((_geom(p), _color(p)) for p in blocks) == sorted((_geom(p), _color(p)) for p in before), name
    assert all(p.props.get("CanCollide") is False for p in blocks), name
    hits = sorted(_geom(p)[1:] for p in _parts_of(got) if p.name == "Hitbox")
    solid = sorted(_geom(p)[1:] for p in _parts_of(want) if p.props.get("CanCollide", True) is not False)
    assert hits == solid, (name, len(hits), len(solid))
    holders = [m for m in _walk_inst(got) if m.cls == "Model" and "Model3D" in m.attributes]
    assert holders, name
    for m in holders:
        assert any(p.name == "Anchor" for p in m.children)


def test_balustrade_pieces_cover_the_old_one():
    """A balaustrada vira trechos de BALUSTER["piece"] (mais ou menos: a escala do X da âncora entre 0,7 e 1,35) entre os
    pilares das pontas de antes, cada um uma âncora do modelo Balaustrada com os blocos dele; os blocos cobrem o mesmo que o
    rodapé, os balaústres e o corrimão de antes (as emendas ficam dentro de um pilar), os pilares das pontas e as bolas ficam
    onde ficavam, nas cores sorteadas antes, e nada colide."""
    for x0, x1 in BALUSTRADES:
        common.RNG.seed(3)
        got = _isolated(lambda p: props.balustrade(p, x0, x1, 24.4, FLOOR))
        common.RNG.seed(3)
        want = _isolated(lambda p: _old_balustrade(p, x0, x1, 24.4, FLOOR))
        pieces = [m for m in got.children if m.attributes.get("Model3D") == "Balaustrada"]
        assert pieces and len(pieces) == len(got.children)
        piece = structures.BALUSTER["piece"]
        step = (x1 - x0 - 1.1) / len(pieces)
        for m in pieces:
            s = m.attributes.get("Model3DScale")
            sx = s.x if s is not None else 1.0
            assert 0.7 <= sx <= 1.35 and sx == pytest.approx(step / piece), (x0, x1, sx)
            assert not [p for p in _parts_of(m) if p.name == "Hitbox"]
        old = {p.name: p for p in _parts_of(want) if p.name in ("BalBase", "BalSpindles", "BalRail")}
        for label, p in old.items():
            segs = sorted((q.props["CFrame"].p[0] - q.props["Size"].x / 2, q.props["CFrame"].p[0] + q.props["Size"].x / 2)
                          for q in _parts_of(got) if q.name == label)
            lo, hi = p.props["CFrame"].p[0] - p.props["Size"].x / 2, p.props["CFrame"].p[0] + p.props["Size"].x / 2
            assert segs[0][0] == pytest.approx(lo) and segs[-1][1] == pytest.approx(hi), label
            pillars = [q.props["CFrame"].p[0] for q in _parts_of(got) if q.name == "BalPillar"]
            for a, b in zip(segs, segs[1:]):  # a emenda fica dentro de um pilar (1 de largura)
                assert any(c - 0.5 <= a[1] <= b[0] <= c + 0.5 for c in pillars), (label, a, b)
            assert {_color(q) for q in _parts_of(got) if q.name == label} == {_color(p)}, label
        ends = sorted((_geom(p), _color(p)) for p in _parts_of(want) if p.name in ("BalPillar", "BalBall"))
        mine = {(_geom(p), _color(p)) for p in _parts_of(got) if p.name in ("BalPillar", "BalBall")}
        assert set(ends) <= mine, (x0, x1)
        assert not any(p.props.get("CanCollide", True) is not False for p in _parts_of(got) if p.name != "Anchor")


def test_anchor_frame_and_scale_follow_the_blocks():
    """A âncora fica no frame dos blocos: a casinha esticada (Vector3) no corpo sorteado, com o -Z para a pista e a cor da
    parede; a palmeira na escala s, girada como a primeira folha; o portão e a cobertura girados para a pista; a cerca
    esticada no comprimento do lado, com o pilar do portãozinho no -X do modelo; a passarela no comprimento dela, com o pé
    no fundo do tabuado; o farol girado como a pedra."""
    def holder(build, name):
        ms = [m for m in _walk_inst(_isolated(build)) if m.cls == "Model" and m.attributes.get("Model3D") == name]
        assert len(ms) == 1, name
        return ms[0]

    def ghost(m):
        return next(p for p in m.children if p.name == "Anchor").props["CFrame"]

    def yaw(cf):
        return math.degrees(math.atan2(-cf.r[6], cf.r[0]))

    W, H, Dp = structures.VILLA
    for side, k, name in ((1, 0, "CasaVila1"), (-1, 1, "CasaVila2")):
        m = holder(lambda p: props.adobe_house(p, 10, side * 50, 13.2, 11.6, side, (190, 100, 70), k), name)
        s = m.attributes["Model3DScale"]
        assert (s.x, s.y, s.z) == pytest.approx((13.2 / W, 1.0, 11.6 / Dp))
        assert yaw(ghost(m)) % 360 == pytest.approx(0 if side > 0 else 180)
        body = next(p for p in m.children if p.name == "AdobeBody")
        assert m.attributes["Color_Parede"] == _color(body)
    m = holder(lambda p: props.royal_palm(p, 0, 0, FLOOR, 1.1), "PalmeiraImperial")
    fronds = [p for p in m.children if p.name == "Frond"]
    assert m.attributes["Model3DScale"] == pytest.approx(1.1) and yaw(ghost(m)) == pytest.approx(yaw(fronds[0].props["CFrame"]))
    for side in (1, -1):
        m = holder(lambda p: props.mansion_gate(p, 0, 0, side, GOLD, lambda k: None), "PortaoMansao")
        assert yaw(ghost(m)) % 360 == pytest.approx(0 if side > 0 else 180)
    for ry in (0, 180):
        m = holder(lambda p: props.gas_canopy(p, 0, 0, ry), "CoberturaPosto")
        assert yaw(ghost(m)) % 360 == pytest.approx(ry) and "Model3DScale" not in m.attributes
    for k in (1, -1):
        m = holder(lambda p: props.picket_fence(p, 0, 0, k, 1.7, 10.3, (250, 248, 240)), "CercaBranca")
        s = m.attributes["Model3DScale"]
        assert (s.x, s.y, s.z) == pytest.approx((8.6 / structures.FENCE["length"], 1, 1))
        g = ghost(m)
        assert g.p[0] == pytest.approx(k * 6.0) and yaw(g) % 360 == pytest.approx(0 if k > 0 else 180)
        gate = next(p for p in m.children if p.name == "FencePost")  # o primeiro é o do portãozinho
        local = (gate.props["CFrame"].p[0] - g.p[0]) * g.r[0]
        assert local == pytest.approx(-4.3)
    m = holder(lambda p: props.boardwalk(p, 0, 24.2, 71.95), "Passarela")
    s = m.attributes.get("Model3DScale")
    assert s is None or (s.x, s.y, s.z) == pytest.approx((1, 1, 1))
    assert ghost(m).p == pytest.approx((0, -0.2, (24.2 + 71.95) / 2))
    m = holder(lambda p: skyline.lighthouse(p, 0, 0), "Farol")
    rock = next(p for p in m.children if p.name == "LighthouseRock")
    assert yaw(ghost(m)) == pytest.approx(yaw(rock.props["CFrame"])) == pytest.approx(structures.LIGHTHOUSE["ry"])
    assert ghost(m).p[1] == pytest.approx(common.TERRAIN["WaterTop"] - 0.6)


# ---------------------------------------------------------------------------- a tabela e os modelos do Blender

BUILDERS = {
    "Farol": lambda m: skyline.lighthouse(m, 0, 0),
    "CaixaDagua": lambda m: props.water_tank(m, 0, 0, y0=0.0),
    "CasaVila1": lambda m: props.adobe_house(m, 0, 0, *structures.VILLA[::2], 1, (190, 100, 70), 0, y0=0.0),
    "CasaVila2": lambda m: props.adobe_house(m, 0, 0, *structures.VILLA[::2], 1, (190, 100, 70), 1, y0=0.0),
    "MuroDeserto": lambda m: props.desert_wall(m, 0, 0, y0=0.0),
    "Carrossel": lambda m: props.carousel(m, 0, 0, GOLD, y0=0.0),
    "PalmeiraImperial": lambda m: props.royal_palm(m, 0, 0, y0=0.0, s=1.0),
    "Balaustrada": lambda m: props.balustrade(m, -structures.BALUSTER["piece"] / 2 - 0.55, structures.BALUSTER["piece"] / 2 + 0.55,
                                              0, y0=0.0),
    "TopiariaBola": lambda m: props.topiary(m, 0, 0, y0=0.0),
    "TopiariaTorre": lambda m: props.topiary(m, 0, 0, y0=0.0, kind="stack"),
    "PortaoMansao": lambda m: props.mansion_gate(m, 0, 0, 1, GOLD, lambda k: None, y0=0.0),
    "FonteNobre": lambda m: props.nobre_fountain(m, 0, 0, GOLD, y0=0.0),
    "CoberturaPosto": lambda m: props.gas_canopy(m, 0, 0, 0, y0=0.0),
    "CercaBranca": lambda m: props.picket_fence(m, -1.7 - structures.FENCE["length"] / 2, 0, 1, 1.7, 1.7 + structures.FENCE["length"],
                                                (250, 248, 240), y0=0.0),
    "Parquinho": lambda m: props.playground(m, 0, 0, y0=0.0),
    "Passarela": lambda m: props.boardwalk(m, 0, -structures.BOARDWALK[2] / 2, structures.BOARDWALK[2] / 2),
}


def _anchor_box(m):
    """A caixa (min, max) das peças visíveis em blocos de `m`, no frame da Anchor dela (o frame do modelo)."""
    g = next(p for p in m.children if p.name == "Anchor").props["CFrame"]
    axes = [(g.r[0], g.r[3], g.r[6]), (g.r[1], g.r[4], g.r[7]), (g.r[2], g.r[5], g.r[8])]
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for p in _walk_inst(m):
        if p.cls not in PART_CLASSES or p.name in ("Hitbox", "Anchor") or p.props.get("Transparency", 0) >= 1:
            continue
        s, cf = p.props["Size"], p.props["CFrame"]
        for a in (-1, 1):
            for b in (-1, 1):
                for c in (-1, 1):
                    loc = (a * s.x / 2, b * s.y / 2, c * s.z / 2)
                    w = [cf.p[i] + sum(cf.r[3 * i + k] * loc[k] for k in range(3)) - g.p[i] for i in range(3)]
                    q = [sum(axes[j][i] * w[i] for i in range(3)) for j in range(3)]
                    lo = [min(u, v) for u, v in zip(lo, q)]
                    hi = [max(u, v) for u, v in zip(hi, q)]
    return lo, hi


def test_structure_block_boxes_are_todays_builders():
    """As caixas de structures.MODELS são as da versão em blocos de hoje, no frame da âncora (o modelo fica no lugar e no
    tamanho dela), e as Hitboxes da tabela são as que o ajudante põe."""
    assert set(BUILDERS) == set(structures.MODELS)
    for name, build in BUILDERS.items():
        ms = [m for m in _walk_inst(_isolated(build)) if m.cls == "Model" and m.attributes.get("Model3D") == name]
        assert len(ms) == 1, name
        lo, hi = _anchor_box(ms[0])
        want = structures.MODELS[name]["box"]
        assert [*lo, *hi] == pytest.approx([*want[0], *want[1]], abs=0.002), (name, [round(v, 3) for v in (*lo, *hi)])
        hits = sorted(tuple(round(v, 3) for v in (*h.props["CFrame"].p, h.props["Size"].x, h.props["Size"].y, h.props["Size"].z))
                      for h in ms[0].children if h.name == "Hitbox")
        want_hits = []
        for b in structures.solid_boxes(name):
            cx, cy, cz, sx, sy, sz, rnd = b[:7]
            size = (sy, sx, sx) if rnd else (sx, sy, sz)
            want_hits.append(tuple(round(v, 3) for v in (cx, cy, cz, *size)))
        if name == "Passarela":
            want_hits = [(0.0, 0.2, 0.0, *structures.BOARDWALK)]
        assert hits == sorted(want_hits), (name, hits)


SLACK = 0.15  # x e z: tamanho e cada lado da caixa do modelo a até 15% do tamanho em blocos (no mínimo 0,3 stud)
WALK = 6.0  # até esta altura o jogador anda e esbarra: o que o modelo tem ali fica dentro de uma Hitbox (menos o `loose`)


def test_structure_models_stats():
    """models.json: as construções (structures.MODELS) do Construcoes.py, com a Pivot no chão, até o limite de triângulos,
    peças <Rótulo>_<RRGGBB>[_<Material>], os rótulos que a âncora repinta, gira ou deixa transparente (uma peça cada),
    neon na luz do farol, e a pegada (x e z) da versão em blocos; a altura até `tall` vezes a dos blocos."""
    stats = rows()
    for name, spec in structures.MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Construcoes)"
        assert row.get("script") == "Construcoes.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == spec["tris"] and row["triangles"] <= spec["tris"], (name, row["triangles"], spec["tris"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        assert -0.15 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        labels = [p.split("_")[0] for p in painted]
        for label in (*spec["colors"], *structures.ALPHAS.get(name, {}), *structures.SPIN.get(name, {})):
            assert label in labels, (name, label, painted)
        for label in spec["colors"]:
            assert labels.count(label) == 1, (name, label, painted)
        blo, bhi = spec["box"]
        for axis in (0, 2):
            size = bhi[axis] - blo[axis]
            slack = max(SLACK * size, 0.3)
            assert abs(row["size"][axis] - size) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (blocos {size:.2f})"
            for got, w, side in ((row["min"][axis], blo[axis], "min"), (row["max"][axis], bhi[axis], "max")):
                assert abs(got - w) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {w}, folga {slack:.2f})"
        assert 0.8 * bhi[1] <= row["max"][1] <= spec["tall"] * bhi[1] + 0.3, f"{name}: altura {row['max'][1]} (blocos {bhi[1]})"
    assert any(p.startswith("Luz_") and p.endswith("_Neon") for p in stats["Farol"]["parts"]), stats["Farol"]["parts"]


def _construcoes():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Construcoes
    return {m.name: m for m in Construcoes.build()}


def test_structure_shells_closed_and_facing_out():
    """Toda forma das construções é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox não desenha
    o verso. E o Construcoes está no build_all."""
    built = _construcoes()
    import build_all

    assert "Construcoes" in build_all.SCRIPTS
    assert set(built) == set(structures.MODELS)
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


def test_structure_models_fit_their_hitboxes():
    """Review Focus 3: o que o modelo tem na altura de quem anda (do chão, acima de 0,8, até WALK) fica dentro de uma Hitbox
    (0,35 de folga), menos os rótulos `loose` (o que nos blocos também não colidia: a escada, os cavalinhos, as ripas, o
    escorregador); e cada Hitbox chega no modelo (nada de parede invisível). O farol fica no mar, fora dos muros: sem
    Hitbox."""
    from mathutils import Vector

    built = _construcoes()

    def inside(c, b, yaw, slack, yslack):
        r = math.radians(yaw)
        dx, dz = c.x - b[0], c.z - b[2]
        u, w = dx * math.cos(r) - dz * math.sin(r), dx * math.sin(r) + dz * math.cos(r)
        return _in_hitbox(Vector((b[0] + u, c.y, b[2] + w)), b, slack, yslack)

    for name, spec in structures.MODELS.items():
        boxes = [b[:7] for b in structures.solid_boxes(name)]
        yaws = [b[7] if len(b) > 7 else 0.0 for b in structures.solid_boxes(name)]
        cos = [c for g in built[name].groups.values() if g["label"] != "Pivot" and g["label"] not in spec["loose"]
               for c in _edge_points(g["bm"])]
        if boxes:  # sem Hitbox (o farol no mar, a balaustrada e as topiarias): nada colidia nos blocos
            out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos if 0.8 < c.y <= WALK
                   and not any(inside(c, b, yw, 0.35, 0.3) for b, yw in zip(boxes, yaws))]
            assert out == [], (name, len(out), out[:6])
        for b, yw in zip(boxes, yaws):
            near = [c for c in cos if inside(c, b, yw, 0.4, 0.0)]
            assert near, (name, b)


def test_moving_parts_turn_about_their_axis():
    """A luz do farol e o giro do carrossel são peças só delas (nenhuma outra na mesma MeshPart), com o centro da caixa no
    eixo do spin_axes (giram em volta dele sem sair do lugar)."""
    from mathutils import Vector

    built = _construcoes()
    for name, spins in structures.SPIN.items():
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
        for g in m.groups.values():
            assert not (g["labels"] & set(spins)) or g["labels"] <= set(spins), (name, g["labels"])
