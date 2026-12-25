"""Itens dourados e arco-íris (Config.Loot.Shine.Street) no mapa pronto: em cima de cada loja cabe o boneco inflável sem encostar em nada, e o
cavalete fica na calçada sem tapar a porta, a pista dos pedestres nem outra peça. Os modelos (art/blender/Brilho.py) com o tamanho do contrato."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import cartao  # noqa: E402
import common  # noqa: E402
import shops  # noqa: E402
import small_shops as small  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _config, _name, _pos, _prop, _size, _walk, _workspace  # noqa: E402

MODELS = os.path.join(HERE, "..", "art", "blender", "out", "models.json")
RING = 7.3  # do meio da boia até o tijolo, no tamanho do desenho (ShineStreet.BRICKS)
LANE = 19.5  # |z| da pista dos pedestres e o que um deles ocupa para cada lado
WALKER = 0.9


def _spots():
    text = _config()
    big, little = map(float, re.search(r"Big = \{ ([\d.]+), ([\d.]+) \}", text).groups())
    rows = re.findall(r"(\w+) = \{ Roof = \{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}, Board = \{ (-?[\d.]+), (-?[\d.]+) \} \}", text)
    return {r[0]: ((big if r[0] in common.SHOPS else little), tuple(map(float, r[1:4])), tuple(map(float, r[4:]))) for r in rows}


SPOTS = _spots()


def _models():
    with open(MODELS, encoding="utf-8") as f:
        return {m["name"]: m for m in json.load(f)}


@pytest.fixture(scope="module")
def caixas(tmp_path_factory):
    """[(nome, canto menor, canto maior)] de tudo o que se vê no mapa: as peças e as âncoras com a caixa do modelo delas."""
    ws = _workspace(tmp_path_factory.mktemp("dourados"))
    out, models = [], _models()
    # os blocos de reserva de uma âncora saem do jogo quando o modelo dela chega: quem conta é a caixa do modelo, logo abaixo
    spare = {p for m in _walk(ws) if m.get("class") == "Model" and _attrs(m).get("Model3D") in models for p in _walk(m)}
    for p in _walk(ws):
        if p.get("class") not in PART_CLASSES or p in spare or _attrs(p).get("EditOnly") \
                or float(getattr(_prop(p, "Transparency"), "text", None) or 0) >= 1:
            continue
        c, s, r = _pos(p), _size(p), _prop(p, "CFrame")
        half = [sum(abs(float(r.find(f"R{i}{j}").text)) * s[j] / 2 for j in range(3)) for i in range(3)]
        out.append((_name(p), [c[k] - half[k] for k in range(3)], [c[k] + half[k] for k in range(3)]))
    assert len(out) > 500, "as peças soltas do mapa têm de entrar na conta"
    for name, (x, y, z), yaw, scale in common.ANCHORS:
        m = models.get(name)
        if m is None:
            continue
        sc = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        a = math.radians(yaw)
        xs, zs = [], []
        for ex in ("min", "max"):
            for ez in ("min", "max"):
                px, pz = m[ex][0] * sc[0], m[ez][2] * sc[2]
                xs.append(x + math.cos(a) * px + math.sin(a) * pz)
                zs.append(z - math.sin(a) * px + math.cos(a) * pz)
        out.append((name, [min(xs), y + m["min"][1] * sc[1], min(zs)], [max(xs), y + m["max"][1] * sc[1], max(zs)]))
    return out


def _shell(name, sid):
    """a casca e a fachada da própria loja (a caixa delas é a loja inteira); o letreiro dela conta como as outras peças. O nome em inglês
    (Nome<ShopId>En) fica no lugar da letra da fachada, lá no alto: a caixa dele só desce até o chão por causa do pivô (test_ingles.py)"""
    return name.removesuffix("En").endswith(sid) and not name.startswith(("Placa", "Letreiro"))


def _touching(caixas, lo, hi):
    return [(n, [round(v, 1) for v in a], [round(v, 1) for v in b]) for n, a, b in caixas if all(b[k] > lo[k] and a[k] < hi[k] for k in range(3))]


def test_every_shop_has_its_spot():
    assert sorted(SPOTS) == sorted(list(common.SHOPS) + list(small.SHOPS))


def _foot(big):
    unit = big / SPOTS["Pastelaria"][0]
    return unit, RING * 1.1 * unit  # a boia mais larga (fit até 1,1): o tijolo da ponta


def test_giant_stands_on_the_roof(caixas):
    """O pé inteiro (a boia e os tijolos) em cima da loja, e nada na altura do boneco, nem o letreiro, a claraboia ou a antena."""
    for sid, (big, (x, y, z), _) in SPOTS.items():
        unit, reach = _foot(big)
        cx, cz, w, d = shops.footprint(sid) if sid in common.SHOPS else small.footprint(sid)
        edge = 6.0 * 1.1 * unit  # a boia: nenhum pedaço dela fora do telhado (o tijolo pode passar um pouco da beira de trás)
        assert abs(x - cx) + edge <= w / 2 + 0.2 and abs(z - cz) + edge <= d / 2 + 0.2, (sid, "fora do telhado")
        hits = _touching(caixas, [x - edge, y + 0.6, z - edge], [x + edge, y + big + 1.5, z + edge])
        hits = [h for h in hits if not _shell(h[0], sid)]
        assert hits == [], (sid, hits)


def test_rainbow_legs_are_on_the_roof(caixas):
    """O arco-íris atrás do boneco: as duas pernas dele em cima do telhado, sem atravessar o letreiro nem outra peça."""
    size, behind = map(float, re.search(r"Arch = \{ Size = ([\d.]+), Behind = ([\d.]+) \}", _config()).groups())
    turn = float(re.search(r"Turn = (\d+), Floor", _config()).group(1))
    wide = _models()["ArcoIris"]["max"][0]
    for sid, (big, (x, y, z), _) in SPOTS.items():
        unit = big / SPOTS["Pastelaria"][0]
        cx, cz, w, d = shops.footprint(sid) if sid in common.SHOPS else small.footprint(sid)
        a = math.radians(turn if z > 0 else 180 - turn)
        for leg in (-wide * size * unit, wide * size * unit):
            px, pz = x + math.cos(a) * leg + math.sin(a) * behind * unit, z - math.sin(a) * leg + math.cos(a) * behind * unit
            assert abs(px - cx) <= w / 2 and abs(pz - cz) <= d / 2, (sid, round(px, 1), round(pz, 1))
            half = 1.7 * size * unit  # a nuvem do pé dele
            hits = [h for h in _touching(caixas, [px - half, y + 0.6, pz - half], [px + half, y + 10 * unit, pz + half]) if not _shell(h[0], sid)]
            assert hits == [], (sid, "a perna do arco", hits)


def test_board_stands_clear_on_the_walk(caixas):
    """O cavalete na calçada: fora da pista dos pedestres, sem encostar em poste, banco, lixeira, vaso ou na porta que abre para fora, e sem ficar
    na frente da plaquinha do cartão do ladrão (builder/cartao.py)."""
    cards, wide = cartao.places(), cartao.table()[2]["W"]
    fits = list(map(float, re.search(r"Stand = \{ ([\d.]+), ([\d.]+) \}", _config()).groups()))
    for sid, (_, _, (x, z)) in SPOTS.items():
        side, k = 1 if z > 0 else -1, fits[0 if sid in common.SHOPS else 1]
        a = math.radians(90 - 24 * side)
        xs, zs = [], []
        for px in (-1.75 * k, 1.75 * k):  # os pés (o chinelo que segura um deles fica no chão)
            for pz in (-1.2 * k, 1.2 * k):
                xs.append(x + math.cos(a) * px + math.sin(a) * pz)
                zs.append(z - math.sin(a) * px + math.cos(a) * pz)
        near = min(abs(v) for v in zs)
        assert near >= LANE + WALKER, (sid, "na pista dos pedestres", near)
        hits = _touching(caixas, [min(xs), 0.75, min(zs)], [max(xs), 5.2, max(zs)])
        hits = [h for h in hits if not _shell(h[0], sid)]
        assert hits == [], (sid, hits)
        cx, half = cards[sid][0], wide * cards[sid][4] / 2
        assert max(xs) <= cx - half or min(xs) >= cx + half, (sid, "tapa a plaquinha do cartão")


def test_models_match_their_drawing():
    """O tamanho que o ShineStreet conta (a boia de 11,6 com os tijolos em volta, o arco de 22 e o cavalete de 5), até 1500 triângulos."""
    models = _models()
    for name, (wide, high) in {"BaseInflavel": (15.0, 3.0), "ArcoIris": (22.6, 11.0), "CavaleteOferta": (4.1, 5.2)}.items():
        m = models[name]
        assert m["triangles"] <= 1500 and m["pivot"] is True, name
        assert abs(m["size"][0] - wide) < 1.6 and abs(m["size"][1] - high) < 1.6, (name, m["size"])
        assert abs(m["min"][1]) < 0.15, (name, "o pé no chão")


def test_screens_show_the_finish():
    """O cartão da entrega, a cena do roubo e a rua usam o acabamento (a tela não cabe na corrida dos specs dentro do Roblox: a leitura fica aqui)."""
    client = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts")
    for file, piece in {"DeliveryCard.luau": "data.shine", "RobStage.luau": "ShineFX.Dress", "ClientMain.client.luau": "ShineStreet = ShineStreet.Start"}.items():
        with open(os.path.join(client, file), encoding="utf-8") as f:
            assert piece in f.read(), file
