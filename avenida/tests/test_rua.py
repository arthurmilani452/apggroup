"""Rua mais caprichada (fase 3, Task 20; a rua larga: builder/travessas.py): a calçada de ladrilho (a imagem
art/checker/ladrilho_calcada.png, repetida pela Texture do Roblox na face de cima de cada placa e tingida na cor dela), o meio-fio
com a quina arredondada, as faixas de pedestre de listras largas, os bueiros redondos e, na Cidade Neon, as faixas da pista acesas.

O meio-fio, a faixa e o bueiro são modelos do Blender (art/blender/RuaNova.py) com a versão em blocos de reserva: aqui os dois são
cobrados, os blocos (o que se vê sem modelo) e a peça que entra no lugar deles. Nenhum lugar é número solto: sai do Config.Map
(common.MAP) e das medidas do corte da rua (travessas.py).

O test_no_coplanar_overlaps e o test_road_and_base_paths_are_clear (test_builder.py) continuam valendo para tudo isso."""
import colorsys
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
import hideouts  # noqa: E402
import ruas  # noqa: E402
import shops  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
from PIL import Image  # noqa: E402
from rbxlx import Color, Content, Inst, Token, write_place  # noqa: E402
from test_blender_models import rows  # noqa: E402

ROAD_TOP = world.ROAD
OPEN = common.MAP["ActiveZones"]
SHUT = OPEN + 1  # as zonas fechadas são uma peça só, desta em diante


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


def _look(n):
    """A linha de travessas.ZONES da zona n: as fechadas usam a última."""
    return min(n, max(travessas.ZONES))


def _swaps(inst, *prefixes):
    """Os Models de `inst` que viram um modelo do Blender com o nome começando por um dos `prefixes`."""
    return [m for m in _walk(inst) if m.cls == "Model" and str(m.attributes.get("Model3D", "")).startswith(prefixes)]


@pytest.fixture(scope="module")
def mapa():
    """O Map gerado com os IDs de imagem de verdade (Shared/AssetIds.luau)."""
    common.reset()
    return world.build_world(build.read_asset_ids())[0]


@pytest.fixture(scope="module")
def rua(mapa):
    """O Model AvenueDecor dele: a avenida."""
    (ave,) = [c for c in mapa.children if c.name == "AvenueDecor"]
    return ave


# ---------------------------------------------------------------------------- o traçado, pela conta do mapa

def _runs():
    """[(zona, x0, x1)] dos trechos de cada lado da avenida: da boca da praça ao fim, cada zona aberta e as fechadas juntas (SHUT),
    cortados na boca de cada travessa. A conta é do Config.Map e da tabela das travessas, não do gerador."""
    x0, long = common.MAP["AvenueStartX"], common.MAP["ZoneLength"]
    ends = [x0 + long * k for k in range(SHUT)] + [x0 + common.MAP["AvenueLength"]]
    out = []
    for n, (a, b) in enumerate(zip(ends, ends[1:]), 1):
        for x in sorted(t["x"] for t in travessas.TRAVESSAS.values() if a < t["x"] < b):
            out.append((n, a, x - travessas.MOUTH))
            a = x + travessas.MOUTH
        out.append((n, a, b))
    return out


def _joined(spans, slack=0.01):
    """Emenda os trechos [(a, b)] que se encostam; um não pode passar por cima do outro."""
    out = []
    for a, b in sorted(spans):
        if out and abs(a - out[-1][1]) <= slack:
            out[-1][1] = b
        else:
            assert not out or a > out[-1][1], f"{(a, b)} em cima de {out[-1]}"
            out.append([a, b])
    return out


def _same(got, want, slack=0.01):
    return len(got) == len(want) and all(abs(p - q) <= slack for g, w in zip(got, want) for p, q in zip(g, w))


def _place(axis, out, forward=1, middle=0.0):
    """Uma função que leva uma peça para o frame de uma beira de rua: ((ao longo, altura, para fora), os meios-tamanhos nesses três rumos).
    axis: o rumo da rua ("x", a avenida; "z", o braço `forward` da travessa com o meio em x = middle); out: o lado. O "para fora" da
    travessa é medido como o da avenida: a pedra do meio-fio cai em travessas.CURB nas duas."""
    def place(p):
        (x, y, z), r, s = _pos(p), p.props["CFrame"].r, _size(p)
        hx, hy, hz = (sum(abs(r[3 * i + k]) * s[k] / 2 for k in range(3)) for i in range(3))
        if axis == "x":
            return (x, y, out * z), (hx, hy, hz)
        return (forward * z, y, out * (x - middle) + travessas.CURB - travessas.SIDE_CURB), (hz, hy, hx)
    return place


# ---------------------------------------------------------------------------- calçada de ladrilho

def _paved(p, n, ids, service, side_street=False):
    """A Texture da placa `p` da calçada da zona n: a faixa de serviço é sempre o ladrilho miúdo tingido na cor dela; a faixa de andar leva a
    calçada desenhada da zona (ruas.GROUND), que já vem com as cores dela, ou o ladrilho tingido. Devolve a imagem desenhada, se é ela."""
    (tex,) = [c for c in p.children if c.cls == "Texture"]
    assert tex.name == "Ladrilho" and tex.props["Face"].value == 1  # Enum.NormalId.Top
    c, tile = tex.props["Color3"], (tex.props["StudsPerTileU"], tex.props["StudsPerTileV"])
    tint = tuple(round(v * 255) for v in (c.r, c.g, c.b))
    assert _size(p)[1] == pytest.approx(decor.SIDEWALK - decor.FLOOR)
    look = ruas.GROUND[n]["walk"] if n in ruas.GROUND and not service else {}
    if look.get("image"):
        want = look["tile"]
        if side_street and want[0] != want[1]:  # o desenho que cobre a calçada de fora a fora cobre a da travessa, mais estreita, do mesmo jeito
            want = (want[0], travessas.MOUTH - travessas.SIDE0)
        assert tex.props["Texture"].url == ids[look["image"]] and tile == pytest.approx(want) and tint == (255, 255, 255), n
        return tex.props["Texture"].url
    assert tex.props["Texture"].url == ids[world.PAVING] and tint == _rgb(p), n
    assert tile == ((travessas.SERVICE_TILE,) * 2 if service else ruas.PLAIN_TILE), n
    if service:
        assert _rgb(p) == travessas.ZONES[n]["service"], n
    return None


def test_sidewalk_has_paving_texture(mapa, rua):
    """A calçada (Sidewalk) vai de ponta a ponta dos dois lados da avenida, em duas faixas (a de serviço, até SPLIT, e a de andar), sem
    buraco nem uma placa em cima da outra, e só para na boca das travessas. Toda placa leva uma Texture "Ladrilho" na face de cima com a
    imagem do ladrilho enviada ao grupo (o ID no Shared/AssetIds), tingida na cor da placa (a imagem é quase branca), ou com a calçada
    desenhada da zona (_paved), e colide. A calçada das travessas é a mesma da avenida e começa na esquina."""
    ids = build.read_asset_ids()
    assert world.PAVING in ids, "a imagem do ladrilho não foi enviada (falta o ID no AssetIds.luau)"
    drawn, spans = set(), {}
    for p in _named(rua, "Sidewalk"):
        x, _, z = _pos(p)
        sx, _, sz = _size(p)
        service = abs(z) < travessas.SPLIT
        strip = (travessas.WALK0, travessas.SPLIT) if service else (travessas.SPLIT, travessas.WALK1)
        assert (abs(z) - sz / 2, abs(z) + sz / 2) == pytest.approx(strip) and p.props.get("CanCollide") is not False
        drawn.add(_paved(p, _look(_zone(x)), ids, service))
        spans.setdefault((z > 0, service), []).append((x - sx / 2, x + sx / 2))
    whole = _joined([(a, b) for _, a, b in _runs()])
    assert set(spans) == {(k, s) for k in (True, False) for s in (True, False)}
    for key, got in spans.items():
        assert _same(_joined(got), whole), (key, _joined(got))
    assert drawn - {None} == {ids[g["walk"]["image"]] for g in ruas.GROUND.values() if g["walk"]["image"]}, "falta uma calçada desenhada no mapa"
    for n, t in travessas.TRAVESSAS.items():
        (street,) = [c for c in mapa.children if c.name == f"Travessa{n}"]
        for forward in (1, -1):
            for out in (1, -1):
                place, starts = _place("z", out, forward, t["x"]), []
                for p in _named(street, "Sidewalk"):
                    (u, _, w), (hu, _, hw) = place(p)
                    if u < 0 or w < travessas.CURB:
                        continue
                    assert (w - hw, w + hw) == pytest.approx((travessas.WALK0, travessas.WALK0 + travessas.MOUTH - travessas.SIDE0))
                    assert n > OPEN or p.props.get("CanCollide") is not False
                    _paved(p, n, ids, False, side_street=True)
                    starts.append((u - hu, u + hu))
                assert _joined(starts)[0][0] == pytest.approx(travessas.CORNER), (n, forward, out)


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

CURB_FACE = travessas.CURB - travessas.CURB_W / 2  # o lado da pista da pedra
SIDE_STREETS = [n for n in sorted(travessas.TRAVESSAS) if n <= OPEN]  # as travessas de verdade: a de uma zona fechada é só o desenho do chão


def _curb_lines(mapa):
    """[(zona, o Model, o frame, o rumo da pista, de, até)] de cada linha reta de meio-fio: os trechos dos dois lados da avenida e os dois lados de
    cada braço das travessas abertas, que começam na esquina e vão até onde o fim dela deixar (até: None)."""
    kids = {c.name: c for c in mapa.children}
    lines = [(n, kids["AvenueDecor"], _place("x", k), (0, -k), a, b) for n, a, b in _runs() for k in (-1, 1)]
    return lines + [(n, kids[f"Travessa{n}"], _place("z", k, side, travessas.TRAVESSAS[n]["x"]), (-k, 0), travessas.CORNER, None)
                    for n in SIDE_STREETS for side in (1, -1) for k in (-1, 1)]


def _curb_parts(inside, name, place, a, b):
    """[(peça, meio, meio-tamanho)] das peças `name` na linha do meio-fio, entre a e b."""
    got = [(p, *place(p)) for p in _named(inside, name)]
    return [(p, c, h) for p, c, h in got if c[0] > a and (b is None or c[0] < b) and abs(c[2] - travessas.CURB) < 1]


def test_curb_round_is_visual_only(mapa):
    """O meio-fio vai de ponta a ponta dos dois lados da avenida e das travessas, e só para nas bocas (as esquinas redondas são outra peça).
    Em cada trecho, na versão em blocos: a pedra (Curb), um cilindro deitado (CurbRound) na quina do lado da pista, do mesmo comprimento e
    cor, e o fundo da sarjeta (Gutter), mais baixo que a pista. O cilindro cobre a quina (o canto do bloco fica dentro dele), passa no
    máximo 0,1 stud das faces de cima e do lado e não entra na calçada. Quem colide é uma Hitbox comprida, do tamanho da pedra; o que se vê
    não tem colisão, toque, consulta nem sombra. Nas zonas fechadas não há modelo: a pedra em blocos colide."""
    lines = _curb_lines(mapa)
    assert len(SIDE_STREETS) == OPEN and len(lines) == 2 * len(_runs()) + 4 * OPEN, "uma travessa em cada zona aberta"
    seen = 0
    for n, inside, place, _, a, b in lines:
        where = (n, inside.name, a, b)
        (curb, (u, y, w), (hu, hy, hw)), = _curb_parts(inside, "Curb", place, a, b)
        end = u + hu if b is None else b
        assert (u - hu, u + hu) == pytest.approx((a, end)) and end > a + 1, where
        assert w == pytest.approx(travessas.CURB) and 2 * hw == pytest.approx(travessas.CURB_W) and y + hy == pytest.approx(travessas.CURB_TOP), where
        (r, (ru, ry, rw), (rhu, rad, _)), = _curb_parts(inside, "CurbRound", place, a, b)
        assert _visual_only(r), r.props
        length, d, d2 = _size(r)
        assert r.props["Shape"].value == common.CYL and d == d2 and ru == pytest.approx(u) and rhu == pytest.approx(hu) == length / 2  # deitado
        assert _rgb(r) == _rgb(curb) and r.props["Material"].value == curb.props["Material"].value
        top = y + hy
        assert math.hypot(rw - CURB_FACE, ry - top) < rad, "o canto do bloco aparece"
        assert 0 < CURB_FACE - (rw - rad) <= 0.1 and 0 < ry + rad - top <= 0.1, where
        assert rw + rad < travessas.WALK0  # não entra na calçada
        (g, (gu, gy, gw), (ghu, ghy, ghw)), = _curb_parts(inside, "Gutter", place, a, b)
        assert _visual_only(g) and (gu, ghu) == pytest.approx((u, hu)) and gy + ghy < ROAD_TOP, where
        assert (gw - ghw, gw + ghw) == pytest.approx((travessas.ASPHALT, CURB_FACE)), "a sarjeta vai do asfalto à pedra"
        walls = _curb_parts(inside, "Hitbox", place, a, b)
        if n == SHUT:
            assert walls == [] and curb.props.get("CanCollide") is not False and curb.props.get("CanQuery") is not False, where
            continue
        seen += 1
        assert _visual_only(curb), curb.props
        assert _same(_joined([(c[0] - h[0], c[0] + h[0]) for _, c, h in walls]), [(a, end)]), where
        for p, c, h in walls:
            assert p.props["Transparency"] == 1 and p.props.get("CanCollide") is not False and p.props.get("CanQuery") is not False
            assert c[2] - h[2] == pytest.approx(CURB_FACE) and CURB_FACE + travessas.CURB_W - 1e-6 <= c[2] + h[2] <= travessas.WALK0 + 1e-6, "a pedra inteira"
            assert c[1] + h[1] == pytest.approx(travessas.CURB_TOP) and c[1] - h[1] < ROAD_TOP
        # os três blocos moram no mesmo Model, que vira o modelo: com ele no lugar, saem juntos
        (owner,) = [m for m in _swaps(inside, "RuaMeioFio") if curb in m.children]
        assert r in owner.children and g in owner.children, where
    assert seen == 2 * sum(n <= OPEN for n, _, _ in _runs()) + 4 * OPEN


def test_curb_models_go_end_to_end(mapa):
    """As peças do Blender do meio-fio (RuaMeioFio e RuaMeioFioCurto, esticados no comprimento; a rampa na frente de cada faixa de pedestre; a
    boca de lobo) cobrem o mesmo trecho dos blocos, uma encostada na outra, sem buraco nem uma em cima da outra, no chão, com a frente para a
    pista. O comprimento de cada uma é o desenhado (models.json), e o rejunte passa um tico para dentro da vizinha. No perfil valem as regras dos
    blocos: passa no máximo 0,1 do alto da pedra (só a boca de lobo é mais alta, com as orelhas do lobo) e a sarjeta começa na beira do
    asfalto. A pedra leva a cor dos blocos, e cada zona a família dela (a da Cidade Neon acende, a do Bairro Nobre tem o filete dourado)."""
    stats, ramps, drains = rows(), [], []
    for n, inside, place, road, a, b in _curb_lines(mapa):
        (curb, (u, _, _), (hu, _, _)), = _curb_parts(inside, "Curb", place, a, b)
        end, chain, zone = u + hu if b is None else b, [], travessas.ZONES[_look(n)]
        for m in _swaps(inside, "RuaMeioFio", "RuaRampa", "RuaBocaLobo"):
            name, ghost = m.attributes["Model3D"], m.find("Anchor")
            (u, y, w), _ = place(ghost)
            if "Quina" in name or not (a < u < end and abs(w - travessas.CURB) < 1):
                continue
            row, r, s = stats[name], ghost.props["CFrame"].r, m.attributes.get("Model3DScale")
            assert s is None or (name.startswith("RuaMeioFio") and s.y == s.z == 1), (name, "só o meio-fio estica, e só no comprimento")
            length = round(row["size"][0])
            assert 0.1 <= row["size"][0] - length <= 0.4 and row["min"][0] == pytest.approx(-row["max"][0]), name
            chain.append((u - length * (s.x if s else 1) / 2, u + length * (s.x if s else 1) / 2))
            assert (y, w) == pytest.approx((0, travessas.CURB)) and (-r[2], -r[8]) == pytest.approx(road, abs=1e-6), (name, u)
            assert row["max"][1] <= travessas.CURB_TOP + (0.8 if name == "RuaBocaLobo" else 0.1), name
            assert 0 < travessas.ASPHALT - (travessas.CURB + row["min"][2]) <= 0.1, (name, "a sarjeta entra um tico na beira do asfalto")
            assert m.attributes["Color_Pedra"] == _rgb(curb) == travessas.H(zone["curb"]["Pedra"]), (name, n)
            assert m.attributes["Color_Sarjeta"] == travessas.H(zone["curb"]["Sarjeta"]), (name, n)
            if name == "RuaRampa":
                ramps.append((round(u, 3), road[1]))
            elif name == "RuaBocaLobo":
                drains.append((u, -road[1]))
            else:
                assert name.removeprefix("RuaMeioFio").removeprefix("Curto").removeprefix("Longo") == zone["kind"], (name, n)
        assert _same(_joined(chain, 0.02), [] if n == SHUT else [(a, end)], 0.02), (n, inside.name, a, _joined(chain, 0.02))
    assert sorted(ramps) == sorted((round(shops.center_x(sid), 3), k) for sid in common.SHOPS for k in (-1, 1)), "uma rampa em cada ponta da faixa"
    assert sorted(drains) == sorted(travessas.ROADSIDE["drains"])


# ---------------------------------------------------------------------------- faixa de pedestre

def _same_stripes(m, stripes, place, worn, name):
    """A faixa do Blender que entra no lugar das listras em blocos: a gasta nas zonas batidas, no meio delas, rente à pista e do mesmo tamanho."""
    row, ghost = rows()[m.attributes["Model3D"]], m.find("Anchor")
    assert m.attributes["Model3D"] == name + ("Gasta" if worn else ""), m.attributes["Model3D"]
    spots = [place(p) for p in stripes]
    lo, hi = ([f(c[i] + k * h[i] for c, h in spots) for i in (0, 2)] for f, k in ((min, -1), (max, 1)))
    (u, y, w), _ = place(ghost)
    assert (u, w) == pytest.approx([(p + q) / 2 for p, q in zip(lo, hi)]) and y == pytest.approx(ROAD_TOP)
    assert sorted((row["size"][0], row["size"][2])) == pytest.approx(sorted(q - p for p, q in zip(lo, hi)), abs=0.05), (name, row["size"])


def test_crosswalk_stripes_are_wider(mapa, rua):
    """Uma faixa de pedestre na porta de cada estabelecimento, com listras mais largas (ZEBRA_W ou mais, eram 1,6) e mais compridas (2 x
    CROSSWALK_HALF, era 8), simétricas dos dois lados do meio da rua e dentro das linhas da borda da pista, que ela alcança dos dois lados (a
    rua larga inteira). A listra do meio fica no lugar da faixa central: o tracejado para antes da faixa de pedestre. A da boca de cada
    travessa, igual, no asfalto estreito dela, com listras mais largas que o vão. O modelo (RuaFaixa, e RuaFaixaRua na travessa) ocupa o
    lugar das listras."""
    assert decor.ZEBRA_W >= 2.4 and decor.CROSSWALK_HALF >= 4.5
    dashes = _named(rua, "Dash") + _named(rua, "DashGlow") + _named(rua, "LaneDash")
    edge = travessas.LINE - 0.25 - 0.05  # a linha da borda tem 0,5 de largura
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
            assert sx == 2 * decor.CROSSWALK_HALF and sz >= decor.ZEBRA_W
            assert z + sz / 2 <= edge + 1e-6, z
        assert max(z + _size(p)[2] / 2 for z, p in zip(map(abs, zs), stripes)) >= edge - 0.5, "a faixa vai de sarjeta a sarjeta"
        assert dashes and min(abs(_pos(p)[0] - x) - _size(p)[0] / 2 for p in dashes) >= decor.CROSSWALK_HALF, (x, "o tracejado entra na faixa")
        (m,) = [m for m in _swaps(rua, "RuaFaixa") if abs(_pos(m.find("Anchor"))[0] - x) < 1]
        _same_stripes(m, stripes, _place("x", 1), travessas.ZONES[_zone(x)]["worn"], "RuaFaixa")
    for n in SIDE_STREETS:
        (street,) = [c for c in mapa.children if c.name == f"Travessa{n}"]
        walks, xc = _swaps(street, "RuaFaixaRua"), travessas.TRAVESSAS[n]["x"]
        assert sorted(_pos(m.find("Anchor"))[2] for m in walks) == pytest.approx([-travessas.SIDE_CROSS, travessas.SIDE_CROSS]), n
        for m in walks:
            stripes, place = _named(m, "Zebra"), _place("x", 1)
            offs = sorted(_pos(p)[0] - xc for p in stripes)
            assert offs == pytest.approx([-u for u in reversed(offs)]) and len(offs) >= 3, (n, offs)
            gap = max(q - p for p, q in zip(offs, offs[1:])) - min(_size(p)[2] for p in stripes)
            for p in stripes:
                (x, _, _), (hx, _, hz) = place(p)
                assert 2 * hx > gap and 2 * hz >= 7 and abs(x - xc) + hx <= travessas.HALF - 0.5, (n, x, gap)
            _same_stripes(m, stripes, place, travessas.ZONES[n]["worn"], "RuaFaixaRua")


# ---------------------------------------------------------------------------- bueiros

def test_manholes_round_with_grate(rua):
    """Um bueiro por zona aberta, dois nas que têm esconderijo (hideouts.ZONES: a entrada e a saída do túnel). Em blocos: o aro (Manhole, um
    cilindro em pé, a peça da fumaça da Task 21) e a tampa por cima (ManholeHole, um cilindro menor, um pouco mais alto e bem mais claro). A
    grade virou o relevo do modelo (RuaBueiro, no mesmo lugar e do mesmo tamanho: o cofrinho, a moeda e as bolinhas em volta;
    test_models_match_their_blocks). Nada colide; fora das faixas de pedestre e da boca das travessas."""
    rims, lids = _named(rua, "Manhole"), _named(rua, "ManholeHole")
    assert len(rims) == len(lids) and sorted(_zone(_pos(p)[0]) for p in rims) == sorted([*range(1, SHUT), *hideouts.ZONES])
    row = rows()["RuaBueiro"]
    assert {p.split("_")[0] for p in row["parts"]} >= {"Aro", "Tampa", "Relevo", "Moeda"}
    crossings = [(shops.center_x(sid), decor.CROSSWALK_HALF) for sid in common.SHOPS]
    mouths = [(t["x"], travessas.MOUTH) for t in travessas.TRAVESSAS.values()]
    for rim in rims:
        x, y, z = _pos(rim)
        h, d, _ = _size(rim)
        assert rim.props["Shape"].value == common.CYL and d == decor.MANHOLE_D and y - h / 2 == pytest.approx(ROAD_TOP)
        (lid,) = [q for q in lids if math.hypot(_pos(q)[0] - x, _pos(q)[2] - z) < 1e-6]
        hh, hd, _ = _size(lid)
        assert hd < d and _pos(lid)[1] + hh / 2 > y + h / 2 and sum(_rgb(lid)) - sum(_rgb(rim)) >= 60, "a tampa se separa do aro pelo tom"
        (m,) = [m for m in _swaps(rua, "RuaBueiro") if rim in m.children]
        assert lid in m.children and _pos(m.find("Anchor")) == pytest.approx((x, ROAD_TOP, z)) and "Model3DScale" not in m.attributes
        assert max(row["size"][0], row["size"][2]) == pytest.approx(d, abs=0.05)
        for cx, half in crossings + mouths:
            assert abs(x - cx) >= half + d / 2, (x, cx)
    assert all(_visual_only(p) for p in rims + lids)


# ---------------------------------------------------------------------------- Cidade Neon

def _hue(rgb):
    return colorsys.rgb_to_hsv(*(v / 255 for v in rgb))[0] * 360


def test_neon_lane_lines_glow(rua):
    """Na Cidade Neon (zona 4) as faixas da pista são de neon. A do meio (Dash) tem um halo de brilho em volta (DashGlow): neon da mesma cor,
    translúcido, bem mais largo, centrado nela, por baixo do topo dela e por cima da pista, sem colisão. Ao lado da linha da borda
    (LaneLine), que vai de ponta a ponta da zona, quem brilha é o friso do meio-fio (RuaMeioFioNeon: a peça Friso, de Neon, na família de cor
    da linha), também de ponta a ponta (test_curb_models_go_end_to_end). Fora da Cidade Neon, nem halo nem friso."""
    neon = {line: [p for p in _named(rua, line) if _zone(_pos(p)[0]) == 4] for line in ("LaneLine", "Dash")}
    for line, parts in neon.items():
        assert parts and all(p.props["Material"].value == common.M["Neon"] and _visual_only(p) for p in parts), line
        assert not [p for p in _named(rua, line) if _zone(_pos(p)[0]) != 4 and p.props["Material"].value == common.M["Neon"]], line
    halos = _named(rua, "DashGlow")
    assert all(_zone(_pos(h)[0]) == 4 for h in halos + _named(rua, "LaneGlow")) and len(halos) == len(neon["Dash"])
    for p in neon["Dash"]:
        x, y, z = _pos(p)
        (h,) = [q for q in halos if abs(_pos(q)[0] - x) < 1e-6 and abs(_pos(q)[2] - z) < 1e-6]
        assert h.props["Material"].value == common.M["Neon"] and _rgb(h) == _rgb(p)
        assert 0.5 <= h.props["Transparency"] <= 0.85
        assert _size(h)[2] >= 2.5 * _size(p)[2] and _size(h)[0] != _size(p)[0]
        top, bottom = _pos(h)[1] + _size(h)[1] / 2, _pos(h)[1] - _size(h)[1] / 2
        assert ROAD_TOP < bottom and top < y + _size(p)[1] / 2
        assert _visual_only(h)
    runs = _joined([(a, b) for n, a, b in _runs() if n == 4])
    for k in (-1, 1):
        lines = [p for p in neon["LaneLine"] if _pos(p)[2] * k > 0]
        assert _same(_joined([(_pos(p)[0] - _size(p)[0] / 2, _pos(p)[0] + _size(p)[0] / 2) for p in lines]), runs), k
        assert all(abs(_pos(p)[2]) == pytest.approx(travessas.LINE) and abs(_pos(p)[2]) + _size(p)[2] / 2 <= travessas.ASPHALT for p in lines)
    strips = [m for m in _swaps(rua, "RuaMeioFio") if "Color_Friso" in m.attributes]
    assert strips and {_zone(_pos(m.find("Anchor"))[0]) for m in strips} == {4}
    for m in strips:
        assert [p for p in rows()[m.attributes["Model3D"]]["parts"] if p.startswith("Friso_") and p.endswith("_Neon")], m.attributes["Model3D"]
        assert abs(_hue(m.attributes["Color_Friso"]) - _hue(_rgb(neon["LaneLine"][0]))) <= 25, "o friso é da família de cor da linha"


# ---------------------------------------------------------------------------- as peças do Blender, de perto

def test_models_match_their_blocks(mapa, rua):
    """O desenho de cada peça do Blender é o dos blocos que ela troca: as listras da faixa de pedestre nos mesmos lugares e do mesmo comprimento
    (nada pula quando o modelo entra); a pedra do meio-fio com a quina do lado da pista redonda (o canto do bloco fica no ar) e sem passar por
    cima da calçada; e a tampa do bueiro com o relevo (a grade de antes): pelo menos quatro peças separadas, mais altas que a tampa, todas
    dentro do aro, a moeda entre elas."""
    from test_rua_nova import faces

    def spans(points_of, faces_):
        """Os trechos que as faces cobrem num eixo, emendando os que se encostam."""
        out = []
        for lo, hi in sorted((min(v), max(v)) for v in ([points_of(p) for p in f] for f in faces_)):
            if out and lo <= out[-1][1] + 0.02:
                out[-1][1] = max(out[-1][1], hi)
            else:
                out.append([lo, hi])
        return out

    streets = [c for c in mapa.children if c.name.startswith("Travessa")]
    for name, inside in (("RuaFaixa", [rua]), ("RuaFaixaGasta", [rua]), ("RuaFaixaRua", streets), ("RuaFaixaRuaGasta", streets)):
        m = next(m for i in inside for m in _swaps(i, name) if m.attributes["Model3D"] == name)
        ghost, blocks = m.find("Anchor"), []
        (x, _, z), r = _pos(ghost), ghost.props["CFrame"].r
        for p in _named(m, "Zebra"):  # no frame da peça: o Z dela atravessa as listras
            at = (_pos(p)[0] - x) * r[2] + (_pos(p)[2] - z) * r[8]
            blocks.append((at - _size(p)[2] / 2, at + _size(p)[2] / 2))
        paint = [f for label, f in faces(name) if label == "Tinta"]
        assert _same(spans(lambda p: p[2], paint), sorted(blocks), 0.05), (name, spans(lambda p: p[2], paint), sorted(blocks))
        long = max(p[0] for f in paint for p in f) - min(p[0] for f in paint for p in f)
        assert long == pytest.approx(_size(_named(m, "Zebra")[0])[0], abs=0.05), (name, long)  # (a ponta da listra gasta é irregular)
    for name in ("RuaMeioFio", "RuaMeioFioCurto", "RuaMeioFioNeon", "RuaMeioFioNobre"):
        points = [p for _, f in faces(name) for p in f]
        front = max(y for x, y, z in points if z <= CURB_FACE - travessas.CURB + 0.03)
        assert front < travessas.CURB_TOP - 0.05, (name, "a quina do lado da pista é redonda")
        assert max(y for x, y, z in points if z >= travessas.WALK0 - travessas.CURB) <= decor.SIDEWALK, (name, "não passa por cima da calçada")
    parts = {}
    for label, f in faces("RuaBueiro"):
        parts.setdefault(label, []).append(f)
    lid = max(p[1] for f in parts["Tampa"] for p in f)
    relief = parts["Relevo"] + parts["Moeda"]
    assert all(math.hypot(p[0], p[2]) <= decor.MANHOLE_D / 2 for f in relief for p in f), "relevo fora do aro"
    islands = []  # as peças do relevo que não se encostam
    for f in relief:
        spot = {tuple(round(v, 4) for v in p) for p in f}
        touching = [i for i in islands if i & spot]
        islands = [i for i in islands if not (i & spot)] + [spot.union(*touching)]
    tall = [i for i in islands if max(p[1] for p in i) >= lid + 0.03]
    assert len(tall) >= 4 and max(p[1] for f in parts["Moeda"] for p in f) >= lid + 0.03, len(tall)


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
