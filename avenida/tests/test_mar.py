"""Mar mais vivo (fase 3, Task 31; spec A.9 item 7): o gerador marca no mar da Praia o que a tela de cada jogador mexe
(StarterPlayerScripts/WorldLife.luau; as contas no Shared/WorldLifeRules, testadas no mar_spec.luau). A água do terreno não
muda (cor, ondas e transparência ficam como estão): só entra o que fica em cima dela.
  • a espuma: uma faixa fina (Espuma) de cada lado, na linha da água (o TERRAIN["Shore"]), sem colisão, toque nem consulta.
    A própria peça é a faixa de espuma (branca, meio transparente); por cima, a Texture de espuma (avenida/art/checker/
    espuma.png, desenhada por script) põe a renda, que o motor pode ou não apagar junto com a transparência da peça: a faixa
    aparece de um jeito ou de outro. O atributo Foam é quantos studs ela vai e volta, para a areia e para o mar;
  • os pontos dos saltos: uma peça fantasma SaltosPeixe (atributo Fish) e uma SaltosGolfinho (atributo Dolphin) de cada lado,
    com um Attachment Salto em cada ponto (o meio do arco, no nível da água). O arco inteiro, em qualquer rumo, fica dentro
    do mar, longe do cabo da tirolesa, do píer e dos barcos, sem tocar a areia do fundo; o golfinho, longe da areia;
  • os modelos Peixe e Golfinho do Blender (art/blender/Mar.py), que a tela clona poucas vezes e reaproveita.
Nada disso sorteia: o resto do mapa sai igual."""
import json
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
import world  # noqa: E402
import zipline  # noqa: E402
from rbxlx import Content, Inst, Token, write_place  # noqa: E402
from test_builder import MESH_CAP, VIEW_CAP, VIEW_RADIUS, _flat_tree, _zone_centres, terrain_columns  # noqa: E402
from test_blender_models import PENDING_MODELS, rows  # noqa: E402
from test_preview_swaps import load_export  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
CONFIG = os.path.join(SHARED, "Config.luau")
ASSET_IDS = os.path.join(SHARED, "AssetIds.luau")
WORLDLIFE = os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts", "WorldLife.luau")
CHECKER = os.path.join(AVENIDA, "art", "checker")

SHORE = common.TERRAIN["Shore"]
WATER = common.TERRAIN["WaterTop"]
EPS = 1e-6


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _pos(p):
    return p.props["CFrame"].p


@pytest.fixture(scope="module")
def mapa():
    """O Workspace que o gerador monta (Map, Plots, Zones e Shops numa pasta), as âncoras e as peças (common.BOXES)."""
    common.reset()
    root = Inst("Folder", "Workspace", children=world.build_world(build.read_asset_ids()))
    return root, list(common.ANCHORS), list(common.BOXES)


@pytest.fixture(scope="module")
def chao(tmp_path_factory):
    return terrain_columns(tmp_path_factory.mktemp("mar"))


def _zone2(root):
    return next(c for c in _walk(root) if c.name == "Zone2Decor")


def _worldlife_block():
    return re.search(r"Config\.WorldLife = \{(.*?)\n\}", _read(CONFIG), re.S).group(1)


def _table(block, key):
    """O corpo da tabela `<key> = { ... }` do bloco: a de várias linhas (fecha em "\t},") ou a de uma linha só."""
    m = re.search(rf"\n\t{key} = \{{\n(.*?)\n\t\}},", block, re.S) or re.search(rf"^\t{key} = \{{(.*)\}},$", block, re.M)
    assert m, key
    return m.group(1)


def _numbers(block, key):
    """Os números de `<key> = { a, b }` ou `<key> = a` dentro do bloco do Config."""
    m = re.search(rf"\b{key} = (\{{[^}}]*\}}|-?[\d.]+)", block)
    assert m, key
    return [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", m.group(1))]


def _seg_dist(px, pz, ax, az, bx, bz):
    """Distância (no chão) do ponto (px, pz) ao segmento a-b."""
    dx, dz = bx - ax, bz - az
    n = dx * dx + dz * dz
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / n))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def _yaw(p):
    """O giro em Y (graus) da peça, o ry do CFrame.Angles(0, ry, 0): r02 = sen ry, r22 = cos ry."""
    r = p.props["CFrame"].r
    return math.degrees(math.atan2(r[2], r[8]))


# ---------------------------------------------------------------------------- a espuma

def _foams(root):
    return [p for p in _walk(_zone2(root)) if p.name == "Espuma"]


def test_foam_image_is_drawn_and_uploaded():
    """A imagem da espuma sai do script (art/checker/espuma.py: PNG com transparência, que repete sem emenda ao longo da
    praia) e tem ID no Shared/AssetIds (o roblox_assets.py --kind image)."""
    from PIL import Image
    sys.path.insert(0, CHECKER)
    import espuma
    im = espuma.render()
    assert im.mode == "RGBA" and im.size == (espuma.WIDTH, espuma.HEIGHT)
    saved = Image.open(os.path.join(CHECKER, "espuma.png")).convert("RGBA")
    assert saved.size == im.size and saved.tobytes() == im.tobytes(), "rode python3 avenida/art/checker/espuma.py"
    alpha = im.getchannel("A")
    w, h = im.size
    # tem branco cheio e tem buraco (a água aparece entre as bolhas), e a borda esquerda emenda com a direita
    values = list(alpha.getdata())
    assert max(values) >= 230 and min(values) == 0
    assert sum(1 for v in values if v == 0) > 0.25 * len(values)
    left = [alpha.getpixel((0, y)) for y in range(h)]
    right = [alpha.getpixel((w - 1, y)) for y in range(h)]
    assert sum(abs(a - b) for a, b in zip(left, right)) / h < 40, "a imagem repete sem emenda"
    ids = build.read_asset_ids()
    assert re.fullmatch(r"rbxassetid://\d+", ids.get(beach.FOAM["image"], "")), "envie a espuma (roblox_assets.py)"


def test_foam_strips_on_the_water_line(mapa):
    """Uma faixa Espuma de cada lado, na linha da água: o meio (a renda da imagem) out (até 1 stud) depois da linha da água,
    em |z| = Shore. A peça é a faixa de espuma: branca, SmoothPlastic, meio transparente (beach.FOAM alpha, de 0,5 a 0,7, no
    intervalo que a tela usa, Config.WorldLife.Foam.Part), sem colisão, toque, consulta nem sombra, com o atributo Foam (o vai
    e volta); por cima, a Texture de espuma na face de cima (a renda; repete a cada tile studs ao longo da praia, uma vez na
    largura), que aparece ou não apagada junto com a peça conforme o motor: a faixa vale nos dois casos. Ao longo do mar
    todo (de uma ponta de areia seca à outra) e acima da água (lift): a água não muda. O -Z da faixa olha a areia (o vai e
    volta anda nele)."""
    root, _, _ = mapa
    F = beach.FOAM
    foams = _foams(root)
    assert len(foams) == 2, len(foams)
    s0, s1 = beach.sea_x(world.zone_x0(2), world.ZL)
    url = build.read_asset_ids()[F["image"]]
    sides = set()
    for p in foams:
        x, y, z = _pos(p)
        side = 1 if z > 0 else -1
        sides.add(side)
        sx, sy, sz = (p.props["Size"].x, p.props["Size"].y, p.props["Size"].z)
        part = _numbers(_table(_worldlife_block(), "Foam"), "Part")
        assert p.props["Transparency"] == F["alpha"] and 0.5 <= F["alpha"] <= 0.7, p.props["Transparency"]
        assert 0.5 <= part[0] <= F["alpha"] <= part[1] <= 0.7, part  # a tela anima a peça nesse intervalo
        assert (p.props["Color"].r, p.props["Color"].g, p.props["Color"].b) == (255, 255, 255)
        assert p.props["Material"].value == common.M["SmoothPlastic"]
        assert p.props["CanCollide"] is False
        assert p.props["CanTouch"] is False and p.props["CanQuery"] is False and p.props["CastShadow"] is False
        assert p.props["Anchored"] is True
        assert p.attributes["Foam"] == F["amp"] and 0 < F["amp"] <= 1.5
        assert sy == F["thick"] <= 0.2 and sz == F["width"]
        assert abs(sx - (s1 - s0 - 2 * F["inset"])) < EPS and abs(x - (s0 + s1) / 2) < EPS, (x, sx)
        assert abs(abs(z) - SHORE - F["out"]) < EPS and 0 < F["out"] <= 1, z  # a renda beirando a areia
        assert abs(y + sy / 2 - (WATER + F["lift"])) < EPS and F["lift"] >= 0.15, y  # acima das ondas da água
        assert abs(((_yaw(p) - (0 if side > 0 else 180)) + 180) % 360 - 180) < 1e-6, _yaw(p)
        assert abs(-p.props["CFrame"].r[8] + side) < 1e-6  # o LookVector (o -Z) olha a areia
        tex = [c for c in p.children if c.cls == "Texture"]
        assert len(tex) == 1
        t = tex[0].props
        assert t["Face"].value == 1 and t["Texture"].url == url  # Top
        assert t["StudsPerTileU"] == F["tile"] and t["StudsPerTileV"] == F["width"]
    assert sides == {1, -1}


def test_foam_floats_over_the_sea(mapa, chao):
    """No vai e volta inteiro (amp para cada lado) a faixa fica em cima da água: a parte do mar (|z| >= Shore) acima da areia
    do fundo, com folga; para o lado da areia ela passa da linha da água no máximo 2 studs (a borda dela, transparente, e a
    onda subindo na areia: somem embaixo da areia molhada), e o meio (a renda) nunca passa de 0,5."""
    root, _, _ = mapa
    cols, cell = chao
    F = beach.FOAM
    for p in _foams(root):
        x, y, z = _pos(p)
        side = 1 if z > 0 else -1
        bottom = y - p.props["Size"].y / 2
        near_edge = abs(z) - F["width"] / 2  # a borda da areia, parada
        assert near_edge - F["amp"] >= SHORE - 2.0  # a borda entra na areia no máximo 2
        assert abs(z) - F["amp"] >= SHORE - 0.5  # a renda (o meio da faixa) no máximo 0,5
        length = p.props["Size"].x
        seen = 0
        for k in range(0, 101):
            px = x - length / 2 + length * k / 100
            w = SHORE
            while w <= abs(z) + F["width"] / 2 + F["amp"] + 1e-9:
                col = cols.get((math.floor(px / cell), math.floor(side * (w + 1e-3) / cell)))
                assert col is not None and col[2] is not False, (px, w)
                assert col[0] < bottom - 0.5, (px, w, col)  # a areia do fundo bem abaixo da faixa
                assert col[2] == WATER, (px, w, col)  # água de verdade embaixo
                seen += 1
                w += 0.5
        assert seen > 500


def test_foam_not_coplanar(mapa):
    """A faixa é uma peça visível (meio transparente), e o teste de cintilação confere ela como as outras peças (motivo None):
    nenhuma face dela coincide com a de outra peça, ou ela e a Texture cintilariam. E ela não fica no plano da água nem no do
    chão."""
    _, _, boxes = mapa
    foam = [e for e in boxes if e[0] == "Espuma"]
    assert len(foam) == 2 and all(e[4] is None for e in foam), foam
    problems = [p for p in common.check_overlaps(boxes) if "Espuma" in p]
    assert problems == []
    for _, (cx, cy, cz), (sx, sy, sz), _, _ in foam:
        top, bottom = cy + sy / 2, cy - sy / 2
        assert top - WATER >= 0.15 and bottom - WATER >= 0.05, (top, bottom)  # a face da Texture bem acima da água
        assert common.TERRAIN["Top"] - top >= 0.1, top  # e longe do chão seco


# ---------------------------------------------------------------------------- os pontos dos saltos

def _config_leaps():
    block = _worldlife_block()
    return {"Peixe": _table(block, "Fish"), "Golfinho": _table(block, "Dolphin")}


def _keepouts(anchors):
    """O que os saltos evitam, como segmentos no chão com o raio de cada um: o cabo da tirolesa (da roldana no alto ao fim
    na trave), cada píer (o tabuado inteiro) e cada barco (a caixa do casco em volta da âncora)."""
    c = zipline.cable()
    out = [("cabo", c["start"][0], c["start"][2], c["end"][0], c["end"][2], 0.0)]
    x0 = world.zone_x0(2)
    for name, (x, _, z), ry, _ in anchors:
        if not (x0 <= x <= x0 + world.ZL):
            continue
        if name == "Pier":
            half = boats.PIER["length"] / 2
            r = math.radians(ry)
            dx, dz = -math.sin(r) * half, -math.cos(r) * half  # o comprimento ao longo do Z da âncora
            out.append(("píer", x - dx, z - dz, x + dx, z + dz, boats.PIER["width"] / 2))
        elif name in boats.BOATS:
            W, z0, z1, _, _ = boats.BOATS[name]["hull"]
            out.append((name, x, z, x, z, math.hypot(W / 2, max(abs(z0), abs(z1)))))
    return out


def _leap_ghosts(root, kind):
    L = beach.LEAPS[kind]
    return [p for p in _walk(_zone2(root)) if p.name == L["ghost"]]


def _spots(p):
    x, y, z = _pos(p)
    out = []
    for a in p.children:
        assert a.cls == "Attachment" and a.name == "Salto", (a.cls, a.name)
        dx, dy, dz = a.props["CFrame"].p
        assert a.props["CFrame"].r == (1, 0, 0, 0, 1, 0, 0, 0, 1)
        out.append((x + dx, y + dy, z + dz))
    return out


def test_leap_reach_covers_the_config():
    """O raio do arco no chão que o gerador deixa livre (beach.LEAPS reach) cobre o salto do Config: metade do alcance e, no
    cardume, o vizinho mais longe do ponto (Spread * (School - 1) / 2)."""
    cfg = _config_leaps()
    fish, dolphin = cfg["Peixe"], cfg["Golfinho"]
    need = _numbers(fish, "Length")[0] / 2 + _numbers(fish, "Spread")[0] * (_numbers(fish, "School")[0] - 1) / 2
    assert need <= beach.LEAPS["Peixe"]["reach"] <= need + 2, need
    need = _numbers(dolphin, "Length")[0] / 2
    assert need <= beach.LEAPS["Golfinho"]["reach"] <= need + 2, need
    # as medidas do mar batem com o Config.Terrain.Beach (a água vai de snap(x0) + Margin a snap(x1) - Margin)
    terrain = re.search(r"Beach = \{([^}]*)\}", _read(CONFIG)).group(1)
    assert _numbers(terrain, "Margin")[0] == beach.SEA["margin"]
    assert _numbers(_read(CONFIG), "Voxel")[0] == beach.SEA["voxel"]


@pytest.mark.parametrize("kind", ["Peixe", "Golfinho"])
def test_leap_spots_in_the_open_sea(mapa, chao, kind):
    """Uma peça fantasma de saltos de cada lado (invisível, sem colisão, toque nem consulta, com o atributo Fish ou Dolphin)
    com pelo menos 8 pontos (Attachments Salto no nível da água). O arco no chão (um círculo de raio reach em volta do ponto)
    fica dentro do mar (longe das pontas de areia seca e do muro), na faixa da areia (near a far da linha da água), a clear do
    cabo da tirolesa, do píer e dos barcos; e embaixo dele o fundo fica abaixo do bicho no ponto mais fundo do salto (a fundura
    Depth mais meia altura do modelo): não raspa na areia."""
    root, anchors, _ = mapa
    cols, cell = chao
    L = beach.LEAPS[kind]
    cfg = _config_leaps()[kind]
    depth = _numbers(cfg, "Depth")[0]
    body = rows()[kind]["size"][1] / 2
    ghosts = _leap_ghosts(root, kind)
    assert len(ghosts) == 2
    s0, s1 = beach.sea_x(world.zone_x0(2), world.ZL)
    keep = _keepouts(anchors)
    assert sum(1 for k in keep if k[0] == "píer") >= 1 and sum(1 for k in keep if k[0] in boats.BOATS) >= 6
    sides = set()
    for p in ghosts:
        assert p.attributes[L["attr"]] is True
        assert p.props["Transparency"] == 1 and p.props["CanCollide"] is False
        assert p.props["CanTouch"] is False and p.props["CanQuery"] is False
        spots = _spots(p)
        assert len(spots) >= 8, len(spots)
        side = 1 if _pos(p)[2] > 0 else -1
        sides.add(side)
        r = L["reach"]
        for x, y, z in spots:
            assert abs(y - WATER) < EPS
            assert z * side > 0
            assert s0 + L["clear"] <= x - r and x + r <= s1 - L["clear"], x
            assert SHORE + L["near"] - EPS <= abs(z) <= SHORE + L["far"] + EPS, z
            assert abs(z) + r <= world.EDGE - L["clear"], z
            for name, ax, az, bx, bz, rad in keep:
                gap = _seg_dist(x, z, ax, az, bx, bz) - rad - r
                assert gap >= L["clear"] - EPS, (kind, name, x, z, gap)
            lowest = WATER - depth - body
            for k in range(16):
                for f in (0.0, 0.5, 1.0):
                    px, pz = x + f * r * math.cos(k * math.pi / 8), z + f * r * math.sin(k * math.pi / 8)
                    col = cols.get((math.floor(px / cell), math.floor(pz / cell)))
                    assert col is not None and col[2] == WATER, (px, pz, col)
                    assert col[0] < lowest - 0.3, (kind, px, pz, col[0], lowest)
    assert sides == {1, -1}


def test_dolphin_far_from_the_sand(mapa):
    """O golfinho salta longe da areia: o arco mais perto da praia fica a mais de 50 studs da linha da água, bem depois dos
    peixes."""
    root, _, _ = mapa
    near_dolphin = min(abs(z) for p in _leap_ghosts(root, "Golfinho") for _, _, z in _spots(p)) - beach.LEAPS["Golfinho"]["reach"]
    near_fish = min(abs(z) for p in _leap_ghosts(root, "Peixe") for _, _, z in _spots(p)) - beach.LEAPS["Peixe"]["reach"]
    assert near_dolphin - SHORE >= 50, near_dolphin
    assert near_dolphin > near_fish + 30


def test_sea_life_draws_nothing(monkeypatch):
    """O mar novo não sorteia: sem ele (world.sea_life desligado) o mapa sai igual, peça por peça, menos a espuma e as
    peças dos saltos; e ele não mexe no sorteio (common.RNG)."""
    common.reset()
    with_sea = world.build_world(build.read_asset_ids())
    calls = []
    orig = world.sea_life

    def watched(*args):
        state = common.RNG.getstate()
        out = orig(*args)
        calls.append(state == common.RNG.getstate())
        return out

    monkeypatch.setattr(world, "sea_life", watched)
    common.reset()
    world.build_world(build.read_asset_ids())
    assert calls == [True]
    monkeypatch.setattr(world, "sea_life", lambda *a: None)
    common.reset()
    without = world.build_world(build.read_asset_ids())
    new = {"Espuma", "SaltosPeixe", "SaltosGolfinho"}

    def flat(folders):
        out = []
        for top in folders:
            for c in top.children:
                out.extend(_flat_tree(c, skip=new))
        return out

    a, b = flat(with_sea), flat(without)
    assert a == b
    added = sum(1 for top in with_sea for i in _walk(top) if i.name in new)
    assert added == 6, added


# ---------------------------------------------------------------------------- os modelos e a tela

MODELS = {"Peixe": (3.0, 800), "Golfinho": (9.0, 1500)}  # comprimento (Z, studs) e limite de triângulos


def test_sea_models():
    """Peixe e Golfinho do Blender: desenho animado gordinho e com poucos triângulos, a Pivot no meio do corpo (o ponto que
    anda no arco), o nariz para -Z (a frente) e as costas para +Y; o comprimento é o maior lado. O corpo e as nadadeiras do
    peixe têm rótulo próprio (Corpo, Barbatana): a tela pinta cada peixe de uma cor. Os dois têm ID no Config.Models."""
    stats = rows()
    models = dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", _read(CONFIG), re.S).group(1), re.M))
    for name, (length, limit) in MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name}: rode python3 avenida/art/blender/build_all.py Mar"
        assert row.get("pivot") is True and "Pivot" in row["parts"]
        assert row["limit"] == limit and row["triangles"] <= limit, (name, row["triangles"])
        sx, sy, sz = row["size"]
        assert abs(sz - length) <= 0.15 * length and sz == row["longest"], (name, row["size"])
        assert sy < sz and sx < sz
        for axis in range(3):
            assert abs(row["center"][axis]) <= 0.2 * row["size"][axis], (name, row["center"])
        eyes = [c for part, c in row["part_centers"].items() if part.startswith("Olho_")]
        assert eyes and all(c[2] < -0.2 * sz and c[1] > 0 for c in eyes), (name, eyes)  # os olhos na frente, em cima
        assert int(models.get(name, 0)) > 0, f"{name}: envie o modelo (roblox_assets.py --kind model)"
    labels = {part.split("_")[0] for part in stats["Peixe"]["parts"]}
    assert {"Corpo", "Barbatana"} <= labels


def test_worldlife_handles_the_sea():
    """A tela: Fish, Dolphin e Foam na tabela HANDLERS do WorldLife (o mesmo laço e o mesmo alcance), os clones do Peixe e do
    Golfinho do Models3D (sem modelo, sem salto) e as contas do WorldLifeRules; o worldlife_check troca a linha da câmera, que
    tem de aparecer uma vez só."""
    src = _read(WORLDLIFE)
    handlers = src[src.index("local HANDLERS"):src.index("-- as rotas do céu")]
    for key in ("Fish", "Dolphin", "Foam"):
        assert re.search(rf"\n\t{key} = ", handlers), key
    for call in ("R.Leap(", "R.LeapSurface(", "R.LeapGap(", "R.LeapDir(", "R.School(", "R.Foam("):
        assert call in src, call
    assert '"Peixe"' in src and '"Golfinho"' in src
    assert src.count("local camera = Workspace.CurrentCamera") == 1
    assert src.count("RunService.Heartbeat:Connect") == 1


def test_sea_triangle_budget(mapa):
    """R-A16d com os bichos do mar: a vista da Praia (as âncoras a até VIEW_RADIUS do meio da zona 2; as bases ficam mais
    longe) mais os clones da tela (de cada lado, o cardume inteiro e o golfinho, e as gaivotas todas) continua até 600.000, e a malha guardada
    (os modelos diferentes, as casas e o resto das bases que o PlotBuilder põe, mais o Peixe e o Golfinho) até o MESH_CAP: o mesmo teto do
    test_builder.test_swap_triangle_budget desde o pacote de 24/12 (cada zona com a sua rua, os arcos e os letreiros são modelos novos).
    Os bichos de juntas (Config.CritterLook): na vista conta o mais pesado entre o de hoje e o novo; na malha, os dois."""
    _, anchors, _ = mapa
    stats = rows()
    cx, cz = _zone_centres()[2]
    for ang in common.MAP["PlotAngles"]:
        px, pz = common.MAP["PlotRadius"] * math.cos(math.radians(ang)), common.MAP["PlotRadius"] * math.sin(math.radians(ang))
        assert math.hypot(px - cx, pz - cz) > VIEW_RADIUS
    view = sum(stats[name]["triangles"] for name, (x, _, z), _, _ in anchors if name not in PENDING_MODELS and math.hypot(x - cx, z - cz) <= VIEW_RADIUS)
    school = _numbers(_config_leaps()["Peixe"], "School")[0]
    fish, dolphin = (max(stats[n]["triangles"] for n in (old, f"Bic{old}") if n in stats) for old in ("Peixe", "Golfinho"))
    gulls = sum(count for *_, count in beach.GULLS["spots"]) * stats["BicGaivota"]["triangles"]
    clones = 2 * (school * fish + dolphin) + gulls
    assert view + clones <= VIEW_CAP, (view, clones)
    used = {name for name, *_ in anchors}
    runtime = [f"Casa{n}" for n in range(1, 5)] + [f"{kind}{n}" for kind in ("Cerca", "Portao") for n in range(1, 4)] + ["Farm"] \
        + [name for kind in ("Esteira", "Maquina")  # uma de cada por base (ModelNames.ServerOnly)
           for name in sorted((f"{kind}{n}" for n in range(1, 16)), key=lambda name: -stats[name]["triangles"])[:7]]
    unique = sum(stats[n]["triangles"] for n in used | set(runtime) if n in stats)
    unique += stats["Peixe"]["triangles"] + stats["Golfinho"]["triangles"] + sum(row["triangles"] for n, row in stats.items() if n.startswith("Bic"))
    assert unique <= MESH_CAP, unique


# ---------------------------------------------------------------------------- a prévia

def test_preview_exports_the_sea(tmp_path):
    """A prévia (tools/preview/export.py): a faixa de espuma sai como as outras peças (branca, com a transparência dela) e a
    Texture da face de cima dela sai em textures com part (a Transparency da peça: a prévia desenha a imagem com o alfa dela,
    depois da água); a Texture de uma peça opaca sai sem part, como antes (o ladrilho). As peças dos saltos saem em
    life.leaps (o modelo, os pontos)."""
    common.reset()
    foam = common.box("Espuma", 300, -0.65, 81.5, 100, 0.1, 3, (255, 255, 255), transparency=beach.FOAM["alpha"], collide=False)
    foam.add(Inst("Texture", "Espuma", Face=Token(1), StudsPerTileU=12.0, StudsPerTileV=3.0, Texture=Content("rbxassetid://77")))
    walk = common.box("Sidewalk", 300, 0.15, 20, 10, 0.3, 5, (200, 200, 200))
    walk.add(Inst("Texture", "Ladrilho", Face=Token(1), StudsPerTileU=5.0, StudsPerTileV=5.0, Texture=Content("rbxassetid://78")))
    fish = common.ghost(Inst("Folder", "x"), "SaltosPeixe", 300, WATER, 120, 1, 1, 1, attributes={"Fish": True})
    fish.add(Inst("Attachment", "Salto", CFrame=common.CF(5, 0, -2)))
    dolphin = common.ghost(Inst("Folder", "y"), "SaltosGolfinho", 300, WATER, 200, 1, 1, 1, attributes={"Dolphin": True})
    dolphin.add(Inst("Attachment", "Salto", CFrame=common.CF(0, 0, 0)))
    ids = Inst("ModuleScript", "AssetIds", Source='return { espuma = "rbxassetid://77", ladrilho_calcada = "rbxassetid://78" }')
    path = str(tmp_path / "mar.rbxlx")
    write_place(path, [Inst("Lighting", "Lighting"), Inst("ReplicatedStorage", "ReplicatedStorage", children=[ids]),
                       Inst("Workspace", "Workspace", children=[Inst("Folder", "Mar", children=[foam, walk, fish, dolphin])])])
    out = str(tmp_path / "m.json")
    load_export().export(path, out, bases=False)
    data = json.load(open(out))
    tex = [t for t in data["textures"] if t["image"] == "espuma"]
    assert len(tex) == 1 and abs(tex[0]["c"][1] + 0.6) < 1e-3 and tex[0]["w"] == 100 and tex[0]["h"] == 3
    assert abs(tex[0]["part"] - beach.FOAM["alpha"]) < 1e-3
    tile = [t for t in data["textures"] if t["image"] == "ladrilho_calcada"]
    assert len(tile) == 1 and "part" not in tile[0]  # a peça opaca: como antes
    strip = [p for p in data["parts"] if abs(p[2] + 0.65) < 1e-3 and abs(p[13] - 100) < 1e-3]
    assert len(strip) == 1 and abs(strip[0][18] - beach.FOAM["alpha"]) < 1e-3  # a faixa, meio transparente
    leaps = data["life"]["leaps"]
    assert sorted(entry["model"] for entry in leaps) == ["Golfinho", "Peixe"]
    fish_entry = next(entry for entry in leaps if entry["model"] == "Peixe")
    assert fish_entry["spots"] == [[305, WATER, 118]] or all(
        abs(a - b) < 1e-3 for a, b in zip(fish_entry["spots"][0], [305, WATER, 118]))
