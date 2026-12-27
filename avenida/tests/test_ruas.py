"""A rua de cada zona e a noite mais viva (builder/ruas.py): o chão e o poste de cada zona, poucas peças grandes no lugar das miúdas (o
dono: "para não ficar muita coisa no mapa"), nada no caminho de quem corre, e a luz de noite sem PointLight nova e sem cintilar.

O test_no_coplanar_overlaps, o test_road_and_base_paths_are_clear e os orçamentos (test_builder.py) continuam valendo para tudo isso."""
import collections
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import estica  # noqa: E402
import ruas  # noqa: E402
import shops  # noqa: E402
import small_shops  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
from PIL import Image  # noqa: E402
from rbxlx import Inst  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
PICTURES = ("calcada_caquinho", "calcadao_ondas", "calcada_nobre", "areia_beira", "poca_luz")
DRAFT = {name: f"rbxassetid://{9001 + k}" for k, name in enumerate((*PICTURES, "lua"))}  # IDs de mentira: as imagens novas "enviadas"
ZONES = (1, 2, 3, 5)
OPEN = range(1, common.MAP["ActiveZones"] + 1)
# quantas peças cada zona ganhou (e o teto: menos peças, maiores)
CAME_IN = {
    1: {"ArvoreRedonda": 3, "Bandeirinhas": 1, "Orelhao": 1, "VaralRoupa": 1},  # a quarta árvore deu lugar à vitrine da Pata Suja (27/12)
    2: {"Coqueiro": 3, "VaralLuz": 2, "ChineloPerdido": 1},  # o varal de luz é uma peça só, em duas âncoras
    3: {"Cacto": 2, "CactoChapeu": 1},  # o terceiro cacto ficava na frente da porta da Osso Duro (27/12)
    5: {"VaralLuz": 2, "Canteiro": 4, "CarameloOuro": 1},
}
WENT_OUT = {1: ("Lixeira", "Vaso", "Hidrante"), 2: ("Vaso", "Hidrante"), 3: ("Vaso", "Hidrante"), 5: ("Hidrante", "Balaustrada")}


def _walk(inst, path=()):
    yield inst, path
    for c in inst.children:
        yield from _walk(c, path + (inst.name,))


def _named(inst, name, cls="Part"):
    return [i for i, _ in _walk(inst) if i.name == name and i.cls == cls]


def _zone(x):
    return int((x - world.X0) // world.ZL) + 1


def _pos(p):
    return p.props["CFrame"].p


def _size(p):
    s = p.props["Size"]
    return s.x, s.y, s.z


def _rgb(p):
    c = p.props["Color"]
    return tuple(round(v * 255) if isinstance(v, float) and v <= 1 else v for v in (c.r, c.g, c.b))


def _half(p):
    """O meio-tamanho da caixa da peça nos eixos do mundo."""
    r, s = p.props["CFrame"].r, _size(p)
    return [sum(abs(r[3 * i + j]) * s[j] / 2 for j in range(3)) for i in range(3)]


def _anchors(inst):
    """[(modelo, x, y, z)] das âncoras de modelo embaixo de `inst`."""
    out = []
    for m, _ in _walk(inst):
        if m.cls == "Model" and m.attributes.get("Model3D"):
            (a,) = [c for c in m.children if c.name == "Anchor"]
            out.append((m.attributes["Model3D"], *_pos(a)))
    return out


@pytest.fixture(scope="module")
def lugar():
    """O mundo inteiro (o mapa e as pastas das lojas) com as imagens novas já enviadas (IDs de mentira)."""
    common.reset()
    return Inst("Folder", "Tudo", children=world.build_world({**build.read_asset_ids(), **DRAFT}))


@pytest.fixture(scope="module")
def mapa(lugar):
    return lugar.children[0]


@pytest.fixture(scope="module")
def avenida(mapa):
    return next(c for c in mapa.children if c.name == "AvenueDecor")


@pytest.fixture(scope="module")
def ruas_do_mapa(mapa):
    return next(c for c in mapa.children if c.name == "StreetZones")


# ------------------------------------------------------------------ o chão e o poste

def test_each_zone_walks_on_its_own_ground(avenida):
    """A faixa de andar da calçada de cada zona tem a imagem dela, repetida no tamanho certo; a do Deserto é o ladrilho de sempre na cor da
    areia; a Cidade Neon e as zonas sem imagem ficam no ladrilho. A faixa de serviço (até travessas.SPLIT) é o ladrilho miúdo tingido, na cor da
    zona. As duas cobrem a zona inteira dos dois lados da avenida, menos a boca da travessa, e colidem."""
    paving = build.read_asset_ids()[world.PAVING]
    walked = collections.Counter()
    for p in _named(avenida, "Sidewalk"):
        n = _zone(_pos(p)[0])
        service = abs(_pos(p)[2]) < travessas.SPLIT
        (tex,) = [c for c in p.children if c.cls == "Texture"]
        tile = (tex.props["StudsPerTileU"], tex.props["StudsPerTileV"])
        look = ruas.GROUND.get(n)
        if look and look["walk"]["image"] and not service:
            assert tex.props["Texture"].url == DRAFT[look["walk"]["image"]], n
            assert sorted(tile) == pytest.approx(sorted(look["walk"]["tile"])), n
        else:
            assert tex.props["Texture"].url == paving and tile == ((travessas.SERVICE_TILE,) * 2 if service else ruas.PLAIN_TILE), n
        if service and n in OPEN:
            assert _rgb(p) == travessas.ZONES[n]["service"], n
        if n == 3:
            r, g, b = _rgb(p)
            assert r > g > b and r - b > 60, "a calçada do Deserto é cor de areia"
        assert p.props.get("CanCollide") is not False and _size(p)[1] == pytest.approx(decor.SIDEWALK - decor.FLOOR)
        walked[n, service] += _size(p)[0]
    whole = 2 * (common.MAP["ZoneLength"] - 2 * travessas.MOUTH)  # os dois lados, sem a boca da travessa da zona
    for n in OPEN:
        assert walked[n, True] == walked[n, False] == pytest.approx(whole), (n, walked)


def test_ground_colours_differ_between_zones():
    """Pista, meio-fio, faixa de serviço, imagem do asfalto e poste: nenhuma zona repete a da outra (a cara vem do chão e da cor)."""
    looks = [travessas.ZONES[n] for n in OPEN]
    for key, colours in (("road", [z["road"] for z in looks]), ("image", [z["image"] for z in looks]), ("service", [z["service"] for z in looks]),
                         ("curb", [z["curb"]["Pedra"] for z in looks]), ("gutter", [z["curb"]["Sarjeta"] for z in looks])):
        assert len(set(colours)) == len(colours) == len(OPEN), key
    lamps = list(ruas.LAMPS.values())
    assert set(ZONES) <= set(ruas.LAMPS) and len({row["pole"] for row in lamps}) == len({row["model"] for row in lamps}) == len(lamps)


def _avenue_lamps(mapa):
    """{zona: [(poste, x, lado)]} dos postes da calçada da avenida (a linha world.LAMP_Z), até a barreira."""
    out = collections.defaultdict(list)
    for m, _ in _walk(mapa):
        if m.cls == "Model" and str(m.attributes.get("Model3D", "")).startswith("Poste"):
            x, _, z = _pos([c for c in m.children if c.name == "Anchor"][0])
            if world.X0 <= x < world.BARRIER_X and abs(abs(z) - world.LAMP_Z) < 1e-6:
                out[_zone(x)].append((m, x, 1 if z > 0 else -1))
    return out


def test_lamps_changed_only_the_model(mapa):
    """Os postes estão na linha deles (world.LAMP_Z, a faixa de serviço), nos lugares da conta (world.LAMP_X), todos: nenhum some na frente da
    porta de uma lojinha. Cada zona tem de cada lado pelo menos os da planta de antes (um a cada 40) e a avenida tem mais um por zona de cada
    lado, o da boca da travessa; todos com o modelo da zona, a coluna que colide e a luz de antes."""
    by_zone = _avenue_lamps(mapa)
    before = int(estica.MAPA["ZoneLength"] // 40)
    assert sorted(by_zone) == list(OPEN) and sum(map(len, by_zone.values())) == 2 * len(OPEN) * (before + 1)
    for n in OPEN:
        want = sorted((x, side) for side in (1, -1) for x in world.lamp_xs(side) if _zone(x) == n)
        assert sorted((x, side) for _, x, side in by_zone[n]) == want, n
        assert min(sum(side == k for _, side in want) for k in (1, -1)) >= before, (n, want)
        for m, x, side in by_zone[n]:
            if n in ruas.LAMPS:
                assert m.attributes["Model3D"] == ruas.LAMPS[n]["model"], n
            else:
                assert m.attributes["Model3D"] not in {row["model"] for row in ruas.LAMPS.values()}, "a Cidade Neon não muda"
            assert len([c for c in m.children if c.name == "Hitbox"]) == 1, (n, x)
            lights = [i for i, _ in _walk(m) if i.cls in ("PointLight", "SpotLight")]
            assert len(lights) == 1 and lights[0].attributes.get("NightLight") is True, (n, x)


# ------------------------------------------------------------------ poucas peças, no lugar certo

def test_few_big_pieces_and_the_small_ones_left(mapa, ruas_do_mapa):
    """Entram as 20 peças da lista e nenhuma a mais; as miúdas que saíram não estão em lugar nenhum da calçada da zona."""
    got = collections.defaultdict(collections.Counter)
    for name, x, _, _ in _anchors(ruas_do_mapa):
        got[_zone(x)][name] += 1
    assert {n: dict(c) for n, c in got.items()} == CAME_IN
    pieces = sum(sum(c.values()) for c in CAME_IN.values()) - 2  # cada varal de luz são duas âncoras
    assert pieces == 20
    gone = [(name, round(x), round(z)) for name, x, _, z in _anchors(mapa)
            if x < world.BARRIER_X and x >= world.X0 and world.WALK0 - 0.5 < abs(z) < world.WALK1 + 2
            and name in WENT_OUT.get(_zone(x), ())]
    left = [g for g in gone if g[0] != "Lixeira"]
    assert left == [], left[:8]
    bins = [g for g in gone if g[0] == "Lixeira"]
    assert len(bins) <= 2, bins  # só a do esconderijo da fuga (hideouts.py), que é do jogo, não enfeite


def test_new_pieces_stay_out_of_the_way(ruas_do_mapa):
    """O que colide fica fora da pista e das duas pistas dos pedestres, e longe da porta de cada loja; o que passa por cima da avenida
    passa bem no alto. A calçada tem duas faixas (travessas.py): os pedestres andam na de fora, com 1 stud de corpo para cada lado
    (world.LANE_Z), e o que colide mora na de serviço, entre a pista e ela, ou depois da calçada."""
    lane = world.LANE_Z - 1.0  # a beira de dentro da pista dos pedestres
    assert world.WALK0 < world.LAMP_Z < travessas.SPLIT <= lane < world.WALK1
    doors = [shops.center_x(sid) for sid in common.SHOPS]
    solid = 0
    for p, path in _walk(ruas_do_mapa):
        if p.cls != "Part" or p.name in ("PocaLuz", "Anchor"):
            continue
        x, y, z = _pos(p)
        hx, hy, hz = _half(p)
        if p.props.get("CanCollide") is not False:
            assert p.name == "Hitbox", (p.name, path)
            solid += 1
            beyond, service = abs(z) - hz > world.WALK1, world.WALK0 <= abs(z) - hz and abs(z) + hz <= travessas.SPLIT
            assert beyond or service, (path, round(x, 1), round(abs(z) - hz, 2), round(abs(z) + hz, 2))
            assert beyond or "Orelhao" in path, ("só o orelhão fica na calçada", path)
            assert all(abs(x - c) > hx + 9 for c in doors), (path, round(x, 1))
        elif abs(z) - hz < world.ROAD_HALF:
            assert y - hy > decor.SIDEWALK + 8, (p.name, path, round(y - hy, 1))
    assert solid >= 12


def test_strings_pass_high_above_the_road():
    """O ponto mais baixo das bandeirinhas e dos varais fica acima de um caminhão (e a corda não passa do alto dos postes)."""
    assert ruas.TOP - ruas.STRING["sag"] - 2.0 > 8.0
    assert len(ruas.FLAGS) == 1 and len(ruas.LIGHTS) == 2, "poucos trechos: a avenida não vira feira"


def test_the_map_draw_is_left_alone():
    """O sorteio do mapa sai do ruas.build como entrou: o resto do mapa fica igual com ele ou sem ele."""
    common.reset()
    before = common.RNG.getstate()
    ruas.build(DRAFT)
    assert common.RNG.getstate() == before
    common.reset()


# ------------------------------------------------------------------ textos

def test_hand_written_signs_have_both_languages(ruas_do_mapa):
    """As três plaquinhas têm chave no Strings, com PT e EN, em duas linhas curtas; o texto do lugar é o PT de hoje."""
    src = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Strings.luau"), encoding="utf-8").read()
    boards = _named(ruas_do_mapa, "HandSign")
    assert len(boards) == len(ruas.SIGNS) == 3
    texts = {}
    for b in boards:
        (label,) = [i for i, _ in _walk(b) if i.cls == "TextLabel"]
        texts[label.attributes["TextKey"]] = label.props["Text"]
        assert label.props["Font"].value == ruas.INK_FONT
    for name, s in ruas.SIGNS.items():
        rows = re.findall(rf'\b{s["key"]}\s*=\s*"((?:[^"\\]|\\.)*)"', src)
        assert len(rows) == 2, (s["key"], rows)
        pt, en = (r.replace("\\n", "\n") for r in rows)
        assert pt == s["text"] == texts[s["key"]] and en != pt, name
        for text in (pt, en):
            assert text.count("\n") == 1 and max(len(line) for line in text.split("\n")) <= 14, text


# ------------------------------------------------------------------ a noite

def _tops(p):
    """As faces planas da peça viradas para cima: [(altura, x0, x1, z0, z1)]."""
    r, s, (px, py, pz) = p.props["CFrame"].r, _size(p), _pos(p)
    axes = [(r[j], r[3 + j], r[6 + j]) for j in range(3)]
    out = []
    for j in range(3):
        if abs(axes[j][1]) > 0.996:
            hx, hz = (sum(abs(axes[k][i]) * s[k] / 2 for k in range(3) if k != j) for i in (0, 2))
            out.append((py + s[j] / 2, px - hx, px + hx, pz - hz, pz + hz))
    return out


def _pool_spots(part):
    """O (x, z) do meio de cada poça de luz desenhada na peça. Na face de cima do Roblox, o X da tela fica no Z da peça e o Y da tela no -X dela
    (o rua_check.py mede no servidor)."""
    (x, _, z), (w, _, d) = _pos(part), _size(part)
    (gui,) = part.children
    out = []
    for img in gui.children:
        (ax, _, ay, _), (sx, _, sy, _) = img.props["Position"].v, img.props["Size"].v
        out.append((x + (0.5 - ay - sy / 2) * w, z + (ax + sx / 2 - 0.5) * d))
    return out


def test_every_lamp_has_its_pool_of_light(lugar, mapa):
    """Cada poste das zonas com chão próprio (ruas.LAMPS), dos que estão mesmo no mapa, tem a poça de luz dele, uma só; e nenhuma poça sobra sem
    poste."""
    lamps = sorted((round(x, 3), side) for n in ruas.LAMPS for _, x, side in _avenue_lamps(mapa)[n])
    pools = sorted((round(x, 3), 1 if z > 0 else -1) for part in _named(lugar, "PocaLuz") for x, z in _pool_spots(part))
    dark, alone = sorted(set(lamps) - set(pools)), sorted(set(pools) - set(lamps))
    assert (dark, alone) == ([], []), f"postes sem poça de luz (x, lado): {dark}; poças sem poste: {alone}"
    assert pools == lamps


def test_pools_of_light_do_not_flicker(lugar, mapa):
    """A poça de luz embaixo dos postes de cada zona com chão próprio: uma imagem deitada, apagada de dia, sem PointLight; uma peça só para cada
    par de postes (um de cada lado). A face dela fica longe (POOL_LIFT) da face de cima de toda peça que está embaixo: faixa da rua, calçada,
    meio-fio, tapete de loja, base de placa, deque; e do alto de cada peça do Blender da rua (art/blender/RuaNova.py), que troca os blocos."""
    parts = _named(lugar, "PocaLuz")
    assert len(parts) >= len(ruas.LAMPS) * estica.MAPA["ZoneLength"] // 40
    faces = [(p.name, *f) for p, _ in _walk(lugar) if p.cls in ("Part", "SpawnLocation") and p.name != "PocaLuz"
             and p.props.get("Transparency", 0) < 1 and abs(_pos(p)[2]) < 60 for f in _tops(p) if 0 < f[0] < 2]
    under, pools = set(), []
    for part in parts:
        x, y, z = _pos(part)
        w, t, d = _size(part)
        top = y + t / 2
        assert _zone(x) in ruas.LAMPS and part.props["Transparency"] == 1 and part.props.get("CanCollide") is False
        assert part.props.get("CanQuery") is False and part.props.get("CanTouch") is False
        (gui,) = part.children
        assert gui.cls == "SurfaceGui" and gui.props["Enabled"] is False and gui.attributes["NightPool"] is True
        assert len(gui.children) == 2
        for img in gui.children:
            (_, axo, _, ayo), (sx, sxo, sy, syo) = img.props["Position"].v, img.props["Size"].v
            assert img.props["Image"].url == DRAFT["poca_luz"] and (axo, ayo, sxo, syo) == (0, 0, 0, 0)
            assert (sy * w, sx * d) == pytest.approx(ruas.POOL["size"])
        spots = _pool_spots(part)
        for px, pz in spots:
            assert min(abs(px - lx) for lx in world.lamp_xs(1 if pz > 0 else -1)) < 1e-6, "embaixo do poste"
            assert abs(pz) == pytest.approx(ruas.POOL["z"])
        # o par é igual virado de ponta-cabeça: a imagem cai embaixo dos mesmos postes para qualquer um dos dois lados da face
        assert sum(s[0] for s in spots) / 2 == pytest.approx(x) and sum(s[1] for s in spots) / 2 == pytest.approx(z)
        pools += spots
        for name, h, x0, x1, z0, z1 in faces:
            if x0 < x + w / 2 and x1 > x - w / 2 and z0 < z + d / 2 and z1 > z - d / 2:
                assert abs(h - top) >= ruas.POOL_LIFT - 1e-6, (name, round(h, 3), round(top, 3), round(x))
                if h < top:
                    under.add(name)
    assert {"LaneLine", "Sidewalk", "Curb", "Zebra"} <= under  # a conferência olhou a faixa da rua
    stats = {r["name"]: r for r in json.load(open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8"))}
    tops = {name: y + stats[name]["max"][1] for name, _, y, _ in _anchors(mapa) if name in travessas.MODELS}
    near = {name: round(h, 3) for name, h in tops.items() if abs(h - ruas.POOL["y"] - ruas.POOL["thick"] / 2) < ruas.POOL_LIFT - 1e-6}
    assert {"RuaMeioFio", "RuaLombada", "RuaBocaLobo"} <= set(tops) and near == {}, near
    wide, deep = ruas.POOL["size"]
    over = [(round(ax, 1), round(bx, 1), 1 if az > 0 else -1) for i, (ax, az) in enumerate(pools) for bx, bz in pools[:i]
            if abs(ax - bx) < wide - 1e-6 and abs(az - bz) < deep - 1e-6]
    assert over == [], f"poça em cima da outra (os postes, o lado): {over}; uma poça tem {wide:g} de largura"


def test_no_new_dynamic_light(ruas_do_mapa):
    assert not [i for i, _ in _walk(ruas_do_mapa) if i.cls in ("PointLight", "SpotLight", "SurfaceLight")]


def test_signs_light_up_at_night(lugar):
    """À noite acendem (além dos letreiros das lojas grandes: test_letreiros) as lâmpadas de todos os postes das zonas e das bandeirinhas (NightSign:
    sempre) e, num tom mais fundo (NightTone), que se lê de longe em vez de virar um borrão de luz, o nome de cada lojinha; o que mais tem tom
    próprio (o Banco Cofrão, a roda-gigante) também fica abaixo do tom cheio."""
    lit, toned, there = collections.Counter(), {}, collections.Counter()
    for m, _ in _walk(lugar):
        if m.cls == "Model" and m.attributes.get("Model3D"):
            name = m.attributes["Model3D"]
            there[name] += 1
            if m.attributes.get("NightSign") is True:
                lit[name] += 1
                if "NightTone" in m.attributes and not name.startswith(("Letreiro", "Arco")):  # (o tom deles: test_letreiros, test_entradas)
                    toned[name] = m.attributes["NightTone"]
    small = {name: tone for name, tone in toned.items() if name.startswith("Fachada")}
    assert small == {f"Fachada{sid}": small_shops.NIGHT_TONE for sid in small_shops.SHOPS} and small, small
    assert all(0.4 < tone < 0.9 for tone in toned.values()), toned
    for row in ruas.LAMPS.values():
        assert lit[row["model"]] == there[row["model"]] > 0, row["model"]
    assert lit["Bandeirinhas"] == 1
    src = open(os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts", "NightLights.luau"), encoding="utf-8").read()
    for name in ("NightPool", "NightTone", "NightSign"):
        assert f'GetAttribute("{name}")' in src, name


def test_moon_only_with_its_image():
    """A lua do jogo entra no céu só com a imagem enviada; sem ela, a do Roblox no tamanho de sempre. As estrelas entram nos dois."""
    ids = build.read_asset_ids()
    with_moon = build.sky_inst({**ids, **DRAFT})
    assert with_moon.props["MoonTextureId"].url == DRAFT["lua"] and with_moon.props["MoonAngularSize"] == ruas.SKY["moon"] <= 60
    plain = build.sky_inst({k: v for k, v in ids.items() if k != "lua"})
    assert "MoonTextureId" not in plain.props and "MoonAngularSize" not in plain.props
    for sky in (with_moon, plain):
        assert sky.props["StarCount"].value == ruas.SKY["stars"] <= 5000  # 5000 é o teto do Roblox (medido num servidor)


# ------------------------------------------------------------------ desenhos

def test_pictures_on_disk_match_the_scripts():
    """As imagens novas: o arquivo no repositório é o que o script desenha; as calçadas repetem sem emenda; a lua e a poça somem na beira."""
    sys.path.insert(0, os.path.join(AVENIDA, "art", "ceu"))
    import lua
    saved = Image.open(os.path.join(AVENIDA, "art", "ceu", "lua.png"))
    assert saved.mode == "RGBA" and saved.size == (lua.SIZE, lua.SIZE)
    assert saved.tobytes() == lua.moon().tobytes()
    edge = [saved.getpixel((k, 0)) for k in range(0, lua.SIZE, 8)] + [saved.getpixel((0, k)) for k in range(0, lua.SIZE, 8)]
    assert max(max(px) for px in edge) == 0, "a imagem some na beira: nenhum quadrado no céu"
    halo = saved.getpixel((round(lua.SIZE * (0.5 - lua.DISC / 2 * 1.16)), lua.SIZE // 2))
    assert max(halo[:3]) <= halo[3] + 2, "o halo escurece junto com o alfa (a lua do Roblox é somada ao céu)"
    pool = Image.open(os.path.join(AVENIDA, "art", "checker", "poca_luz.png")).convert("RGBA")
    w, h = pool.size
    assert max(pool.getpixel((x, y))[3] for x in range(w) for y in (0, h - 1)) <= 2
    for name in ("calcada_caquinho", "calcadao_ondas", "calcada_nobre"):
        im = Image.open(os.path.join(AVENIDA, "art", "checker", f"{name}.png")).convert("RGB")
        w, h = im.size

        def step(a, b):
            return sum(abs(p - q) for p, q in zip(a, b))
        seam = sum(step(im.getpixel((0, y)), im.getpixel((w - 1, y))) for y in range(h)) / h
        inside = sum(step(im.getpixel((w // 2, y)), im.getpixel((w // 2 - 1, y))) for y in range(h)) / h
        assert seam <= max(3 * inside, 24), (name, round(seam, 1), round(inside, 1))


def test_models_are_built_and_light():
    """Os dez modelos das quatro zonas (art/blender/RuaZonas.py) e o poste do Centro Financeiro (Cofrao.py) estão no models.json, cada um embaixo
    do teto dele e da regra da rua; os dez juntos, no teto de sempre."""
    rows = {r["name"]: r for r in json.load(open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8"))}
    for name, limit in ruas.MODELS.items():
        assert limit["tris"] <= ruas.STREET_TRIS
        assert rows[name]["triangles"] <= limit["tris"], (name, rows[name]["triangles"])
        assert os.path.exists(os.path.join(AVENIDA, "art", "blender", "out", f"{name}.fbx")), name
    ten = set(ruas.MODELS) - {ruas.LAMPS[6]["model"]}
    assert len(ten) == 10 and sum(rows[name]["triangles"] for name in ten) <= 8000
