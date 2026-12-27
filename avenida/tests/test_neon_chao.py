"""O chão molhado da Cidade Neon (builder/neon_chao.py; as imagens em art/checker/chao_neon.py). O dono: "chão molhado refletindo as luzes
e menos letreiros brigando entre si". O test_no_coplanar_overlaps e os orçamentos (test_builder.py) continuam valendo para tudo isso."""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import common  # noqa: E402
import neon_chao  # noqa: E402
import world  # noqa: E402
from PIL import Image  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
PICTURES = ("chao_neon", "reflexo_neon", "reflexo_faixas", "poca_neon", "mural_beco", "vidro_beco")
DRAFT = {name: f"rbxassetid://{9101 + k}" for k, name in enumerate(PICTURES)}  # IDs de mentira: as imagens novas "enviadas"


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _pos(p):
    return p.props["CFrame"].p


def _size(p):
    s = p.props["Size"]
    return s.x, s.y, s.z


def _rgb(color):
    return tuple(int(round(v)) for v in (color.r, color.g, color.b))


def _build(ids):
    common.reset()
    m = world.build_world(ids)[0]
    return m, list(common.BOXES)


@pytest.fixture(scope="module")
def sent():
    """O mapa com as seis imagens enviadas (IDs de mentira)."""
    return _build({**build.read_asset_ids(), **DRAFT})


@pytest.fixture(scope="module")
def draft():
    """O mapa com as seis imagens ainda sem ID."""
    return _build({k: v for k, v in build.read_asset_ids().items() if k not in PICTURES})


@pytest.fixture(scope="module")
def before():
    """O mapa sem nada do neon_chao: o que havia."""
    real, neon_chao.build = neon_chao.build, lambda *a, **k: None
    try:
        return _build(build.read_asset_ids())
    finally:
        neon_chao.build = real


def _zone4(m):
    return next(c for c in m.children if c.name == "Zone4Decor")


def _floor(m):
    (p,) = [p for c in m.children if c.name == "Checker" for p in c.children if p.name.startswith("Checker_neon")]
    return p


def _new(m):
    return next(c for c in m.children if c.name == "NeonChao")


def _sheets(m, name):
    return [p for p in _new(m).children if p.name == name]


def _labels(p):
    return [i for i in _walk(p) if i.cls == "ImageLabel"]


# ---------------------------------------------------------------------------- as imagens

def _picture(name):
    return np.asarray(Image.open(os.path.join(AVENIDA, "art", "checker", f"{name}.png")).convert("RGBA"), np.float32)


def test_floor_picture_repeats_and_is_not_black():
    """A pedra em leque repete sem emenda nos dois sentidos, é azul-arroxeada (o azul ganha do verde e do vermelho) e se enxerga: bem mais
    clara do que o xadrez quase preto de antes."""
    img = _picture("chao_neon")[..., :3]
    assert img.shape == (1024, 1024, 3)
    step = np.abs(np.diff(img, axis=0)).mean()
    assert np.abs(img[0] - img[-1]).mean() < 2.2 * step and np.abs(img[:, 0] - img[:, -1]).mean() < 2.2 * step
    r, g, b = img.reshape(-1, 3).mean(axis=0)
    assert b > r > g and b - g > 40
    old = np.asarray(Image.open(os.path.join(AVENIDA, "art", "checker", "xadrez_neon.png")).convert("RGB"), np.float32)
    assert img.mean() > 100 and img.mean() > 2 * old.mean()


def test_streaks_are_thin_long_and_fade_away():
    """Os reflexos são brancos (a tela tinge), a luz nasce em cima da imagem e some embaixo, e a faixa é fina: na metade do caminho o meio
    forte ocupa menos de um quarto da largura."""
    for name, size in (("reflexo_neon", (1024, 256)), ("reflexo_faixas", (1024, 512))):
        img = _picture(name)
        assert img.shape[:2] == size and img[..., :3].min() == 255, name
        alpha = img[..., 3]
        rows = [alpha[int(k * 1024):int((k + 0.1) * 1024)].mean() for k in (0.05, 0.3, 0.55, 0.8)]
        assert rows == sorted(rows, reverse=True) and rows[-1] < 0.25 * rows[0], (name, rows)
        assert alpha[-1].max() <= 2 and alpha[:, 0].max() <= 8 and alpha[:, -1].max() <= 8, name
        middle = alpha[460:560].mean(axis=0)
        assert (middle > 0.5 * middle.max()).mean() < 0.25, name


def test_puddle_water_is_darker_than_the_stone():
    """A poça não é um adesivo: a água é mais escura do que a pedra, o céu rosa aparece só numa parte dela, a borda some aos poucos na pedra
    encharcada (nada de linha branca em volta) e os cantos da imagem são vazios."""
    img = _picture("poca_neon")
    assert img.shape == (704, 1024, 4)
    rgb, alpha = img[..., :3], img[..., 3] / 255
    stone = _picture("chao_neon")[..., :3].mean(axis=(0, 1))
    seen = rgb * alpha[..., None] + stone * (1 - alpha[..., None])  # a poça em cima da pedra
    light, dry = seen.mean(axis=2), stone.mean()
    water = alpha > 0.85
    pink = water & (rgb[..., 0] > 150)
    assert 0.30 < water.mean() < 0.60
    assert 0.12 < pink.sum() / water.sum() < 0.50
    assert np.median(light[water]) < 0.75 * dry
    ring = (alpha > 0.12) & (alpha < 0.55)
    assert light[ring].max() < 1.02 * dry  # em volta a pedra só escurece
    assert (rgb[water].min(axis=1) > 215).mean() < 0.01  # nenhum contorno branco
    assert alpha[:12].max() == 0 or alpha[:4].max() < 0.02
    for corner in (alpha[:40, :40], alpha[-40:, :40], alpha[:40, -40:], alpha[-40:, -40:]):
        assert corner.max() < 0.02


# ---------------------------------------------------------------------------- o chão

def test_floor_is_the_same_part_with_the_new_stone(sent, draft, before):
    """O calçadão é a peça do xadrez de antes (o mesmo lugar, tamanho e nome da Texture: o Natal procura por ele), agora clara e um tiquinho
    molhada. Sem o ID da pedra em leque, a pedra em ondas da Praia, tingida: nunca o xadrez quase preto."""
    for m, _ in (sent, draft):
        new, old = _floor(m), _floor(before[0])
        assert new.name == old.name and _pos(new) == _pos(old) and _size(new) == _size(old)
        assert [c.name for c in new.children] == ["Xadrez"]
        assert sum(_rgb(new.props["Color"])) > 2.5 * sum(_rgb(old.props["Color"])) and 0 < new.props["Reflectance"] <= 0.1
    stone, spare = _floor(sent[0]).children[0], _floor(draft[0]).children[0]
    assert stone.props["Texture"].url == DRAFT["chao_neon"] and stone.props["StudsPerTileU"] == stone.props["StudsPerTileV"] == 16
    assert spare.props["Texture"].url == build.read_asset_ids()["calcadao_ondas"] and 0.3 < spare.props["Transparency"] < 0.6


def test_everything_else_stays_where_it_was(sent, before):
    """Fora da Cidade Neon nada muda: as mesmas peças, no mesmo lugar (o neon_chao não sorteia com o RNG do mapa). Dentro dela, os prédios,
    os telões, as escadas e o céu ficam; só andam os hologramas, e das quatro barraquinhas iguais da calçada ficam duas: uma do outro lado
    da avenida, onde já estava, e a do beco."""
    def rows(m, names):
        return [(g.name, i.name, _pos(i), _size(i)) for g in m.children if g.name in names for i in _walk(g) if "Size" in i.props and "CFrame" in i.props]
    others = {g.name for g in before[0].children} - {"Zone4Decor", "Checker"}
    assert rows(sent[0], others) == rows(before[0], others)

    def spots(m, name):
        return sorted(neon_chao._spot(c) for c in _zone4(m).children if c.name == name)
    for name in ("NeonTower", "NeonScreen", "NeonSpire", "Ladder", "Searchlight", "SkyRoutes"):
        assert spots(sent[0], name) == spots(before[0], name), name
    was, now = spots(before[0], "FoodStall"), spots(sent[0], "FoodStall")
    assert len(was) == 4 and len(now) == 2
    (kept,), (new,) = set(now) & set(was), set(now) - set(was)
    assert kept[2] < 0 and (new[0], new[2]) == neon_chao.STALL[:2]


# ---------------------------------------------------------------------------- menos letreiro, uma cor por quarteirão

SIGNS = ("NeonLetreiro", "Outdoor", "NeonScreen", "Hologram", "NeonSign")


def _count(m):
    return {name: sum(1 for c in _zone4(m).children if c.name == name) for name in (*SIGNS, "NeonSignPost", "Crate")}


def test_fewer_signs_and_nothing_loose(sent, before):
    """Eram 21 letreiros de neon na zona e ficaram 10; os postinhos, as placas e os caixotes soltos saíram todos. (Eram 23 e 11: o prédio que deu
    lugar à loja de tênis, em 27/12, levou a placa e o outdoor dele. O holograma foi para outro prédio do quarteirão.)"""
    assert _count(before[0]) == dict(NeonLetreiro=5, Outdoor=3, NeonScreen=4, Hologram=3, NeonSign=6, NeonSignPost=6, Crate=8)
    assert _count(sent[0]) == dict(NeonLetreiro=1, Outdoor=2, NeonScreen=4, Hologram=3, NeonSign=0, NeonSignPost=0, Crate=0)
    assert [sum(_count(m)[k] for k in SIGNS) for m in (before[0], sent[0])] == [21, 10]


def test_one_strong_sign_per_front(sent):
    """Cada prédio da frente tem no máximo um letreiro forte: o telão, a placa de bandeira ou o holograma do telhado; e nenhum outdoor fica
    colado na frente de uma fachada com letreiro."""
    z4 = _zone4(sent[0])
    holos = [neon_chao._spot(c) for c in z4.children if c.name == "Hologram"]
    outdoors = [neon_chao._spot(c) for c in z4.children if c.name == "Outdoor"]
    towers = [t for t in neon_chao.towers_of(z4) if abs(t["front"]) < neon_chao.FRONT_ROW]
    assert len(towers) == 8  # o nono deu lugar à loja de tênis (27/12)
    for t in towers:
        strong = [bool(t["screen"]), bool(t["blade"]), any(neon_chao._over(t, x) and abs(z - t["cz"]) < t["d"] / 2 for x, _, z in holos)]
        assert sum(strong) == 1, (t["cx"], t["cz"], strong)
        assert not any(neon_chao._over(t, x) and 0 < t["side"] * (t["front"] - z) < 15 for x, _, z in outdoors if t["screen"] or t["blade"])


def test_each_block_has_its_own_color(sent):
    """Do lado do Arcade, o quarteirão rosa e o âmbar; do outro, o ciano: tudo o que é neon (prédio, telão, letreiro, outdoor, barraquinha e
    holograma) usa a cor do quarteirão, no modelo do Blender (Color_*) e na versão em blocos. Nenhuma parede é preta."""
    z4 = _zone4(sent[0])
    seen = set()
    for hold in z4.children:
        if hold.name not in neon_chao.ROLES and hold.name != "Hologram":
            continue
        x, _, z = neon_chao._spot(hold)
        block = neon_chao.block_of(x, z)
        look = neon_chao.BLOCKS[block]
        seen.add(block)
        if hold.name == "Hologram":
            assert neon_chao.HOLO_BLOCK[int(hold.attributes["Model3D"][-1])] == block
            continue
        for label, role in neon_chao.ROLES[hold.name].items():
            assert hold.attributes[f"Color_{label}"] == look[role], (hold.name, label)
        for p in _walk(hold):
            if p.name in neon_chao.BLOCK_PARTS:
                assert _rgb(p.props["Color"]) == look[neon_chao.BLOCK_PARTS[p.name]], p.name
    assert seen == {"rosa", "ambar", "ciano"}
    for look in neon_chao.BLOCKS.values():
        assert sum(look["wall"]) > 150 and max(look["glass"]) <= 110  # a janela é Neon: clara, ela estoura


# ---------------------------------------------------------------------------- os reflexos

def test_every_front_has_its_reflection(sent, draft):
    """Na frente de cada fachada, uma folha invisível deitada no chão, do pé da parede para a rua, sem entrar na calçada nem no Arcade; as
    luzes dela são da cor do letreiro do prédio, mais a faixa da quina. Sem os IDs, a luz redonda dos postes no lugar."""
    for m, _ in (sent, draft):
        sheets = _sheets(m, "Reflexo")
        towers = [t for t in neon_chao.towers_of(_zone4(m)) if abs(t["front"]) < neon_chao.FRONT_ROW]
        assert len(sheets) == len(towers) + len(neon_chao.WALL_GLOWS)
        for t in towers:
            (p,) = [p for p in sheets if abs(_pos(p)[0] - t["cx"]) < 0.01 and 0 < t["side"] * (t["front"] - _pos(p)[2]) < 25]
            long, _, wide = _size(p)
            foot, end = abs(_pos(p)[2]) + long / 2, abs(_pos(p)[2]) - long / 2
            assert abs(t["front"]) - 1.5 < foot < abs(t["front"]) and end >= world.WALK1 and t["w"] < wide < t["w"] + 6
            if t["side"] > 0 and abs(t["cx"] - neon_chao.ALLEY[0]) < 18:
                assert end >= neon_chao.ALLEY[1] or abs(t["front"]) < neon_chao.ALLEY[1]
            look = neon_chao.BLOCKS[t["block"]]
            colors = [tuple(round(v * 255) for v in (c.r, c.g, c.b)) for c in (i.props["ImageColor3"] for i in _labels(p))]
            assert set(colors) == {look["neon"], look["second"]} and len(colors) == (3 if t["screen"] or t["blade"] else 2)
        for p in sheets + _sheets(m, "PocaNeon"):
            assert p.props["Transparency"] == 1 and not p.props["CanCollide"] and not p.props["CanQuery"] and not p.props["CanTouch"]
            (gui,) = p.children
            assert gui.props["Face"].value == 1 and gui.props["LightInfluence"] == 0 and gui.props["MaxDistance"] <= 300
            assert gui.attributes["Shine"] is True and _labels(p)
            assert all(i.props["Image"].url.startswith("rbxassetid://") for i in _labels(p))
    assert {i.props["Image"].url for p in _sheets(draft[0], "Reflexo") for i in _labels(p)} == {build.read_asset_ids()["poca_luz"]}


def test_reflection_starts_at_the_wall(sent):
    """A luz nasce no pé da parede: a borda de cima da imagem (v = 0) fica no lado do prédio. A SurfaceGui de cima corre no Y pelo -X da
    peça, então o -X da folha aponta para a rua."""
    for t in neon_chao.towers_of(_zone4(sent[0])):
        for p in (p for p in _sheets(sent[0], "Reflexo") if abs(_pos(p)[0] - t["cx"]) < 0.01 and 0 < t["side"] * (t["front"] - _pos(p)[2]) < 25):
            r = p.props["CFrame"].r
            assert (-r[0], -r[6]) == pytest.approx((0, -t["side"]), abs=1e-6)


# ---------------------------------------------------------------------------- as poças grandes

def _puddles(m):
    return _sheets(m, "PocaNeon")


def test_puddles_lie_on_free_ground(sent):
    """8 poças grandes, atrás da calçada e dentro da zona, longe umas das outras: nada em pé em cima da água (dá para correr por dentro
    delas), e pelo menos cinco ficam perto da calçada, no caminho de quem foge."""
    m, boxes = sent
    puddles = _puddles(m)
    assert len(puddles) == len(neon_chao.PUDDLES) == 8
    x0 = world.X0 + 3 * world.ZL
    near = 0
    for p in puddles:
        (x, y, z), r, water = _pos(p), p.props["CFrame"].r, p.attributes["Water"]
        assert p.attributes["Zone"] == 4 and 3 <= min(water.x, water.z) and max(water.x, water.z) <= 6.5
        assert x0 + 3 < x < x0 + world.ZL - 3 and abs(z) - 5.4 > world.WALK1 and y > 0
        near += abs(z) < world.WALK1 + 16
        for name, (bx, by, bz), (sx, sy, sz), ry, _ in boxes:
            if by + sy / 2 < 0.35 or by - sy / 2 > 5.5 or name in ("PocaNeon", "Reflexo") or name.startswith(("Zone", "Checker", "Hideout", "SafeZone")):
                continue
            reach = math.hypot(sx, sz) / 2
            dx, dz = bx - x, bz - z
            if math.hypot(dx, dz) > reach + 7 or max(sx, sz) > 150:
                continue
            c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry))
            for k in range(24):  # a beira da água não encosta em nada
                a = 2 * math.pi * k / 24
                u, w = water.x * math.cos(a), water.z * math.sin(a)
                px, pz = r[0] * u + r[2] * w - dx, r[6] * u + r[8] * w - dz
                assert not (abs(px * c - pz * s) < sx / 2 and abs(px * s + pz * c) < sz / 2), (name, (bx, bz), (x, z))
    assert near >= 5
    for i, a in enumerate(puddles):
        assert all(math.hypot(_pos(a)[0] - _pos(b)[0], _pos(a)[2] - _pos(b)[2]) > 18 for b in puddles[:i])


# ---------------------------------------------------------------------------- o beco atrás do Arcade

def _holds(m):
    return {c.name: c for c in _new(m).children if c.cls == "Model"}


def _box(p):
    """O meio e o tamanho no mundo de uma peça girada de 90 em 90 graus."""
    r, s = p.props["CFrame"].r, _size(p)
    return _pos(p), tuple(sum(abs(r[3 * i + j]) * s[j] for j in range(3)) for i in range(3))


def test_alley_models_have_blocks_and_never_block_the_way(sent, draft):
    """O BecoArcade, o gato e os dois cavaletes entram por âncora, com a versão em blocos por baixo e ID 0 até o envio; nada disso colide (o
    beco é rota de fuga), e o chão do corredor, do lado de fora do rodapé, fica livre até o alto da cabeça."""
    text = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        rows = {r["name"]: r for r in json.load(f)}
    for m, _ in (sent, draft):
        names = [h.attributes["Model3D"] for h in _new(m).children if h.cls == "Model" and h.name != "StringLights"]
        assert sorted(names) == ["BecoArcade", "GatoBandido", "PlacaMolhado", "PlacaMolhado"]
        for p in _walk(_new(m)):
            if "Size" in p.props and "CFrame" in p.props:
                assert p.props["CanCollide"] is False, p.name
        for hold in (h for h in _new(m).children if h.cls == "Model"):
            assert any("Size" in p.props and p.name != "Anchor" and p.props.get("Transparency", 0) == 0 for p in hold.children), hold.name
    for name in ("BecoArcade", "GatoBandido", "PlacaMolhado"):
        assert re.search(rf"\t{name} = \d+,", text), name
        assert rows[name]["triangles"] <= rows[name]["limit"] and rows[name]["pivot"], name
    assert sum(rows[n]["triangles"] for n in ("BecoArcade", "GatoBandido", "PlacaMolhado")) < 5000  # a cota da frente no contrato
    for p in _walk(_holds(sent[0])["BecoParede"]):
        if "CFrame" in p.props and p.name not in ("Anchor", "Grelha"):
            (x, y, z), size = _box(p)
            if z > neon_chao.ALLEY[1] and y - size[1] / 2 < 6:
                assert z + size[2] / 2 < neon_chao.ALLEY[1] + 1.2, p.name


def test_the_lamp_is_in_the_hand_of_the_mural(sent, draft):
    """A lâmpada de verdade sai da parede no ponto pintado como a mão do mico: o mesmo número no desenho da imagem (mural_beco.py), no
    modelo (Beco.py) e no mapa. Sem a imagem, a lua rosa fica atrás dela."""
    def number(path, name):
        text = open(os.path.join(AVENIDA, *path), encoding="utf-8").read()
        return tuple(float(v) for v in re.search(rf"^{name} = \(([^)]*)\)", text, re.M).group(1).split(","))
    painted, model = number(("art", "checker", "mural_beco.py"), "BULB"), number(("art", "blender", "Beco.py"), "BULB")
    (u, v), (w, h) = neon_chao.MURAL["at"], neon_chao.MURAL["size"]
    assert model == neon_chao.BULB and (u - w / 2 + painted[0], v + h / 2 - painted[1]) == pytest.approx(model[:2], abs=0.02)
    assert number(("art", "blender", "Beco.py"), "GRATE") == neon_chao.GRATE
    wide, tall = Image.open(os.path.join(AVENIDA, "art", "checker", "mural_beco.png")).size
    assert wide / tall == pytest.approx(w / h, abs=0.001)
    for m, bare in ((sent[0], False), (draft[0], True)):
        (p,) = _sheets(m, "BecoMural")
        assert p.props["Transparency"] == 1 and len(_labels(p)) == (0 if bare else 1) and len(_sheets(m, "BecoLua")) == bare
        x, _, z = _pos(p)
        assert z > neon_chao.ALLEY[1] and x + w / 2 < neon_chao.ALLEY[0] + 18
        assert [c.props["Shadows"] for c in p.children if c.cls == "SpotLight"] == [False]


def test_glass_windows_light_the_corridor(sent, draft):
    """O corredor não é uma parede lisa e escura: duas janelas de tijolo de vidro, no alto (ninguém tenta entrar), acesas por dentro, cada uma
    com uma luz morna na frente. Sem a imagem, a chapa acesa."""
    for m, bare in ((sent[0], False), (draft[0], True)):
        panes = _sheets(m, "BecoVidro")
        assert len(panes) == 2
        for p in panes:
            assert len(_labels(p)) == (0 if bare else 1) and p.props.get("Transparency", 0) == (0 if bare else 1)
            assert _pos(p)[1] - _size(p)[1] / 2 > 6
            (light,) = [i for i in _walk(p) if i.cls == "PointLight"]
            assert light.props["Shadows"] is False and light.props["Range"] <= 16


def test_the_cat_lies_on_the_air_conditioner(sent):
    """O gato mora em cima do ar-condicionado do lado do Arcade: o pé da âncora dele no tampo do aparelho, a cara para a travessa, o rabo no
    eixo do modelo e uma luz fraca embaixo, para quem passa na avenida ver."""
    cat = _holds(sent[0])["GatoDoBeco"]
    (at,) = [p for p in cat.children if p.name == "Anchor"]
    cx, cy, cz = _pos(at)
    ((x, y, z), (_, tall, deep)) = min(((b[1], b[2]) for b in sent[1] if b[0] == "Body"), key=lambda b: math.dist(b[0], (cx, cy, cz)))  # o corpo do aparelho
    assert abs(cx - x) < deep / 2 and abs(cz - z) < 0.1 and cy == pytest.approx(y + tall / 2, abs=0.05)
    r = at.props["CFrame"].r
    assert (-r[2], -r[8]) == pytest.approx((1, 0), abs=1e-6)  # -Z, a frente, para +X
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        axis = next(r for r in json.load(f) if r["name"] == "GatoBandido")["spin_axes"]["Rabo"]
    assert (axis["point"], axis["axis"]) == ([*neon_chao.CAT["tail"][0]], [*neon_chao.CAT["tail"][1]])
    assert cat.attributes["Sway"] == "Rabo:9"
    (light,) = [i for i in _walk(cat) if i.cls == "PointLight"]
    assert light.props["Shadows"] is False


# ---------------------------------------------------------------------------- a conta das peças e a prévia

def test_more_pieces_leave_than_come_in(sent, draft, before):
    """O dono: "não quero deixar poluído". Sai mais peça do que entra na zona."""
    def parts(m):
        return sum(1 for i in _walk(m) if "CFrame" in i.props)
    for m, _ in (sent, draft):
        assert parts(m) < parts(before[0])


def test_preview_shows_the_wet_floor(tmp_path):
    """A prévia (tools/preview/export.py) leva o chão novo e as folhas de luz, que ficam acesas de dia também (always)."""
    ids = {**build.read_asset_ids(), **DRAFT}
    real, build.read_asset_ids = build.read_asset_ids, lambda *a: ids
    try:
        place = build.build(str(tmp_path / "m.rbxlx"))
    finally:
        build.read_asset_ids = real
    text = open(place, encoding="utf-8").read()
    head = "local AssetIds: { [string]: string } = {"
    text = text.replace(head, head + "".join(f'\n\t{k} = "{v}",' for k, v in DRAFT.items()), 1)
    open(place, "w", encoding="utf-8").write(text)
    out = str(tmp_path / "m.json")
    subprocess.run([sys.executable, os.path.join(AVENIDA, "tools", "preview", "export.py"), place, out], check=True, stdout=subprocess.DEVNULL)
    with open(out, encoding="utf-8") as f:
        data = json.load(f)
    (floor,) = [c for c in data["checker"] if c["key"] == "neon"]
    assert floor["image"] == "chao_neon" and floor["tile"] == [16, 16] and floor["alpha"] == 1
    shine = [p for p in data["pools"] if p.get("always")]
    assert sum(p["image"] == "poca_neon" for p in shine) == 8 and all(p["order"] == 0 for p in shine if p["image"] == "poca_neon")
    # de dia também só o que tem Shine: as folhas daqui e a luz dos balcões das lojas (shops.py); a luz redonda dos postes apaga
    assert {p["image"] for p in shine} - {"poca_luz"} == set(PICTURES) - {"chao_neon"}
    assert any(not p.get("always") for p in data["pools"] if p["image"] == "poca_luz")
