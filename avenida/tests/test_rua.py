"""Rua mais caprichada (fase 3, Task 20): a calçada de ladrilho (a imagem art/checker/ladrilho_calcada.png, repetida pela
Texture do Roblox na face de cima de cada placa e tingida na cor dela), o meio-fio com a quina arredondada (um cilindro
deitado, só visual: a peça do meio-fio colide como antes), as faixas de pedestre de listras mais largas, os bueiros redondos
com grade e, na Cidade Neon, as faixas da pista com um halo de brilho.

O test_no_coplanar_overlaps e o test_road_and_base_paths_are_clear (test_builder.py) continuam valendo para tudo isso."""
import importlib.util
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "builder"))
sys.path.insert(0, os.path.join(HERE, "..", "art", "checker"))

import build  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import shops  # noqa: E402
import world  # noqa: E402
from PIL import Image  # noqa: E402
from rbxlx import Color, Content, Inst, Token, write_place  # noqa: E402

ROAD_TOP = world.ROAD
ZONES = common.MAP["ZoneCount"]


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _named(inst, name):
    return [p for p in _walk(inst) if p.name == name and p.cls == "Part"]


def _rgb(p):
    c = p.props["Color"]
    return c.r, c.g, c.b


def _pos(p):
    return p.props["CFrame"].p


def _size(p):
    s = p.props["Size"]
    return s.x, s.y, s.z


def _visual_only(p):
    return (p.props.get("CanCollide") is False and p.props.get("CanTouch") is False and p.props.get("CanQuery") is False
            and p.props.get("CastShadow") is False)


def _zone(x):
    return int((x - world.X0) // world.ZL) + 1


@pytest.fixture(scope="module")
def rua():
    """O Model AvenueDecor do mapa gerado com os IDs de imagem de verdade (Shared/AssetIds.luau)."""
    common.reset()
    mp = world.build_world(build.read_asset_ids())[0]
    (ave,) = [c for c in mp.children if c.name == "AvenueDecor"]
    return ave


# ---------------------------------------------------------------------------- calçada de ladrilho

def test_sidewalk_has_paving_texture(rua):
    """Toda placa da calçada (Sidewalk, zonas 1 a 8) leva uma Texture "Ladrilho" na face de cima com a imagem do ladrilho
    enviada ao grupo (o ID no Shared/AssetIds), repetida a cada PAVING_TILE studs e tingida na cor da placa (a imagem é
    quase branca: as placas continuam nos dois tons), ou com a calçada desenhada da zona (ruas.GROUND), que já vem com as cores
    dela. A placa continua igual: colide e é a mesma peça de antes."""
    ids = build.read_asset_ids()
    assert world.PAVING in ids, "a imagem do ladrilho não foi enviada (falta o ID no AssetIds.luau)"
    import ruas
    art = {ids[g["walk"]["image"]]: g["walk"]["tile"] for g in ruas.GROUND.values() if g["walk"]["image"]}
    drawn = set()
    walks = _named(rua, "Sidewalk")
    assert len(walks) == 2 * (world.BARRIER_X - world.X0) // 20 + 2 * (ZONES - 5), len(walks)
    for p in walks:
        (tex,) = [c for c in p.children if c.cls == "Texture"]
        assert tex.name == "Ladrilho" and tex.props["Face"].value == 1  # Enum.NormalId.Top
        c = tex.props["Color3"]
        tint = tuple(round(v * 255) for v in (c.r, c.g, c.b))
        if tex.props["Texture"].url in art:
            assert (tex.props["StudsPerTileU"], tex.props["StudsPerTileV"]) == art[tex.props["Texture"].url] and tint == (255, 255, 255)
            drawn.add(tex.props["Texture"].url)
        else:
            assert tex.props["StudsPerTileU"] == tex.props["StudsPerTileV"] == world.PAVING_TILE
            assert tex.props["Texture"].url == ids[world.PAVING] and tint == _rgb(p)
        assert p.props.get("CanCollide") is not False and _size(p)[1] == pytest.approx(decor.SIDEWALK - decor.FLOOR)
    assert drawn == set(art), "falta uma calçada desenhada no mapa"


def test_sidewalk_texture_needs_its_image():
    """Sem o ID da imagem (não enviada), a calçada fica lisa como antes; com o ID, toda placa leva a Texture dele."""
    common.reset()
    ave = next(c for c in world.build_world({})[0].children if c.name == "AvenueDecor")
    assert not [c for p in _named(ave, "Sidewalk") for c in p.children]
    common.reset()
    ave = next(c for c in world.build_world({world.PAVING: "rbxassetid://7"})[0].children if c.name == "AvenueDecor")
    assert all([c.props["Texture"].url for c in p.children] == ["rbxassetid://7"] for p in _named(ave, "Sidewalk"))


def test_paving_image():
    """A imagem ladrilho_calcada.png (art/checker/ladrilho.py): 256 x 256, 2 x 2 ladrilhos de 4 gomos com rejunte em volta;
    o gomo é quase branco (a Texture tinge na cor da placa) com a borda de cima/esquerda clara e a de baixo/direita escura
    (cara de relevo); o rejunte é bem mais escuro; repete sem emenda (as bordas da imagem são rejunte); o arquivo no
    repositório é o que o script gera."""
    import ladrilho
    im = ladrilho.render()
    assert im.size == (256, 256) and im.mode == "RGB"
    saved = Image.open(os.path.join(HERE, "..", "art", "checker", f"{world.PAVING}.png")).convert("RGB")
    assert list(saved.getdata()) == list(im.getdata())
    face = im.getpixel((33, 33))  # o meio do primeiro gomo (cada ladrilho tem 128 px e 2 x 2 gomos)
    grout = im.getpixel((0, 0))
    assert min(face) >= 225, face
    assert all(g < 0.75 * f for g, f in zip(grout, face)), (grout, face)
    for k in range(256):  # as bordas da imagem são rejunte: a repetição não tem emenda
        assert im.getpixel((k, 0)) == im.getpixel((k, 255)) == grout and im.getpixel((0, k)) == im.getpixel((255, k)) == grout
    light, dark = im.getpixel((ladrilho.GROUT + 1, 33)), im.getpixel((64 - ladrilho.GROOVE // 2 - 2, 33))  # bordas do gomo
    assert sum(light) > sum(face) >= sum(dark) and sum(dark) > sum(grout), (light, face, dark, grout)


# ---------------------------------------------------------------------------- meio-fio

def test_curb_round_is_visual_only(rua):
    """Cada trecho do meio-fio (Curb) continua o bloco que colide de hoje (mesmo tamanho e lugar) e ganha um cilindro
    deitado (CurbRound) na quina do lado da pista: do mesmo comprimento e cor, sem colisão, toque, consulta nem sombra; o
    cilindro cobre a quina (o canto do bloco fica dentro dele) e passa no máximo 0,1 stud das faces de cima e do lado; não
    entra na calçada."""
    curbs, rounds = _named(rua, "Curb"), _named(rua, "CurbRound")
    assert len(curbs) == len(rounds) == 2 * ZONES
    for c in curbs:
        x, y, z = _pos(c)
        assert _size(c) == (world.ZL, 0.4, 0.8) and y == pytest.approx(0.25) and abs(z) == pytest.approx(world.ROAD_HALF + 0.45)
        assert c.props.get("CanCollide") is not False and c.props.get("CanQuery") is not False
        side = 1 if z > 0 else -1
        (r,) = [q for q in rounds if abs(_pos(q)[0] - x) < 1e-6 and _pos(q)[2] * side > 0]
        assert _visual_only(r), r.props
        assert r.props["Shape"].value == common.CYL and r.props["CFrame"].r[0] == pytest.approx(1)  # deitado no X
        length, d, d2 = _size(r)
        assert length == world.ZL and d == d2 and _rgb(r) == _rgb(c) and r.props["Material"].value == c.props["Material"].value
        rad = d / 2
        _, ry, rz = _pos(r)
        edge, top = abs(z) - 0.4, y + 0.2  # a quina do lado da pista
        assert math.hypot(abs(rz) - edge, ry - top) < rad, "o canto do bloco aparece"
        assert 0 < edge - (abs(rz) - rad) <= 0.1 and 0 < ry + rad - top <= 0.1
        assert abs(rz) + rad < world.WALK0  # não entra na calçada


# ---------------------------------------------------------------------------- faixa de pedestre

def test_crosswalk_stripes_are_wider(rua):
    """Uma faixa de pedestre na porta de cada estabelecimento, com listras mais largas (ZEBRA_W, eram 1,6) e mais
    compridas (2 x CROSSWALK_HALF, era 8), simétricas dos dois lados da faixa central, fora da faixa central (com folga) e
    dentro das faixas da borda da pista (z = 15,8 +- 0,25)."""
    assert decor.ZEBRA_W >= 2.4 and decor.CROSSWALK_HALF >= 4.5
    zebras = _named(rua, "Zebra")
    by_x = {}
    for p in zebras:
        by_x.setdefault(round(_pos(p)[0], 3), []).append(p)
    assert sorted(by_x) == sorted(round(shops.center_x(sid), 3) for sid in common.SHOPS)
    for x, stripes in by_x.items():
        zs = sorted(_pos(p)[2] for p in stripes)
        assert zs == pytest.approx([-z for z in reversed(zs)]) and len(zs) >= 8, zs
        for p in stripes:
            sx, _, sz = _size(p)
            z = abs(_pos(p)[2])
            assert sx == 2 * decor.CROSSWALK_HALF and sz == decor.ZEBRA_W
            assert z - sz / 2 >= 0.3 + 0.5 and z + sz / 2 <= 15.8 - 0.25 - 0.05, z


# ---------------------------------------------------------------------------- bueiros

def test_manholes_round_with_grate(rua):
    """Um bueiro por zona, dois nas zonas 2 a 5 (Manhole: o aro, um cilindro em pé, a mesma peça de antes, para a fumaça da Task 21), com o fundo
    escuro (ManholeHole, cilindro menor, um pouco mais alto) e a grade (ManholeBar, barras paralelas por cima do fundo,
    dentro do aro); nada colide; fora das faixas de pedestre."""
    rims, holes, bars = _named(rua, "Manhole"), _named(rua, "ManholeHole"), _named(rua, "ManholeBar")
    # a fuga: as zonas 2 a 5 têm dois (a entrada e a saída do túnel: builder/hideouts.py)
    assert len(rims) == len(holes) and sorted(_zone(_pos(p)[0]) for p in rims) == sorted([*range(1, ZONES + 1), 2, 3, 4, 5])
    crossings = [shops.center_x(sid) for sid in common.SHOPS]
    for rim in rims:
        x, y, z = _pos(rim)
        h, d, _ = _size(rim)
        assert rim.props["Shape"].value == common.CYL and d == decor.MANHOLE_D and y - h / 2 == pytest.approx(ROAD_TOP)
        (hole,) = [q for q in holes if math.hypot(_pos(q)[0] - x, _pos(q)[2] - z) < 1e-6]
        hh, hd, _ = _size(hole)
        assert hd < d and _pos(hole)[1] + hh / 2 > y + h / 2 and sum(_rgb(hole)) < sum(_rgb(rim))
        mine = [q for q in bars if math.hypot(_pos(q)[0] - x, _pos(q)[2] - z) < d / 2]
        assert len(mine) >= 4
        for b in mine:
            bx, by, bz = _pos(b)
            sx, sy, sz = _size(b)
            assert by + sy / 2 > _pos(hole)[1] + hh / 2 and by - sy / 2 >= y + h / 2
            for cx in (bx - sx / 2, bx + sx / 2):
                for cz in (bz - sz / 2, bz + sz / 2):
                    assert math.hypot(cx - x, cz - z) <= d / 2, "barra fora do aro"
        for cx in crossings:
            assert abs(x - cx) >= decor.CROSSWALK_HALF + d / 2, (x, cx)
    assert all(p.props.get("CanCollide") is False for p in rims + holes + bars)


# ---------------------------------------------------------------------------- Cidade Neon

def test_neon_lane_lines_glow(rua):
    """Na Cidade Neon (zona 4) cada faixa da pista de neon (LaneLine das bordas e Dash do meio) tem um halo de brilho em
    volta (LaneGlow e DashGlow): neon da mesma cor, translúcido, bem mais largo, centrado nela, por baixo do topo dela e
    por cima da pista, sem colisão. Fora da Cidade Neon, nenhum halo."""
    glows = {"LaneLine": _named(rua, "LaneGlow"), "Dash": _named(rua, "DashGlow")}
    for line, halos in glows.items():
        neon = [p for p in _named(rua, line) if _zone(_pos(p)[0]) == 4]
        assert neon and all(_zone(_pos(h)[0]) == 4 for h in halos) and len(halos) == len(neon), (line, len(neon), len(halos))
        for p in neon:
            x, y, z = _pos(p)
            (h,) = [q for q in halos if abs(_pos(q)[0] - x) < 1e-6 and abs(_pos(q)[2] - z) < 1e-6]
            assert h.props["Material"].value == common.M["Neon"] and _rgb(h) == _rgb(p)
            assert 0.5 <= h.props["Transparency"] <= 0.85
            assert _size(h)[2] >= 2.5 * _size(p)[2] and _size(h)[0] != _size(p)[0]
            top, bottom = _pos(h)[1] + _size(h)[1] / 2, _pos(h)[1] - _size(h)[1] / 2
            assert ROAD_TOP < bottom and top < y + _size(p)[1] / 2
            assert _visual_only(h)


# ---------------------------------------------------------------------------- calçada livre na faixa

def test_street_furniture_clear_of_crosswalks():
    """Os móveis da calçada (StreetLife: bancos, lixeiras, floreiras, hidrantes, pontos de ônibus, bancas e a placa de rua)
    ficam fora da frente de cada faixa de pedestre, com 2 studs de folga (quem atravessa chega na calçada livre)."""
    common.reset()
    mp = world.build_world({})[0]
    (life,) = [c for c in mp.children if c.name == "StreetLife"]
    bad = []
    for p in _walk(life):
        if p.cls != "Part" or p.props.get("Transparency", 0) >= 1:
            continue
        x, y, z = _pos(p)
        r, (sx, sy, sz) = p.props["CFrame"].r, _size(p)
        half = [abs(r[3 * i]) * sx / 2 + abs(r[3 * i + 1]) * sy / 2 + abs(r[3 * i + 2]) * sz / 2 for i in range(3)]
        if y - half[1] > 3 or not (world.WALK0 - 0.5 < abs(z) < world.WALK1 + 0.5):
            continue  # os varais de luz passam por cima; só o que fica na calçada
        for cx in (shops.center_x(sid) for sid in common.SHOPS):
            if abs(x - cx) < decor.CROSSWALK_HALF + 2 + half[0] - 1e-6:
                bad.append((p.name, round(x, 1), round(z, 1), round(cx, 1)))
    assert bad == [], bad[:10]


# ---------------------------------------------------------------------------- prévia

def _load_export():
    spec = importlib.util.spec_from_file_location("preview_export", os.path.join(HERE, "..", "tools", "preview", "export.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_preview_draws_part_textures(tmp_path):
    """A prévia (export.py) lista as Textures da face de cima das peças com o nome da imagem (pelo Shared/AssetIds embutido
    no lugar: art/checker/<nome>.png), o centro e o tamanho da face, a repetição e a cor de tinta; imagem sem nome no
    AssetIds fica de fora."""
    common.reset()
    p = common.box("Sidewalk", 10, 0.075, 21.4, 20, 0.45, 5.05, (214, 205, 190), "Concrete")
    p.add(Inst("Texture", "Ladrilho", Face=Token(1), StudsPerTileU=5.0, StudsPerTileV=5.0, Texture=Content("rbxassetid://77"),
               Color3=Color.rgb(214, 205, 190)))
    q = common.box("Other", 40, 0.5, 0, 2, 1, 2, (90, 90, 90))
    q.add(Inst("Texture", "X", Face=Token(1), Texture=Content("rbxassetid://99")))
    ids = Inst("ModuleScript", "AssetIds", Source='local AssetIds = {\n\tladrilho_calcada = "rbxassetid://77",\n}\nreturn AssetIds\n')
    place = str(tmp_path / "p.rbxlx")
    write_place(place, [Inst("Lighting", "Lighting"), Inst("ReplicatedStorage", "ReplicatedStorage", children=[ids]),
                        Inst("Workspace", "Workspace", children=[Inst("Folder", "Map", children=[p, q])])])
    out = str(tmp_path / "m.json")
    _load_export().export(place, out, bases=False)
    data = json.load(open(out))
    (t,) = data["textures"]
    assert t["image"] == "ladrilho_calcada" and t["tile"] == [5, 5] and t["color"] == 0xD6CDBE
    assert t["c"] == pytest.approx([10, 0.3, 21.4]) and sorted([t["w"], t["h"]]) == pytest.approx([5.05, 20])
    assert len(data["parts"]) == 2  # a peça continua sendo desenhada (a textura vai por cima)
