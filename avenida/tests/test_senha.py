"""A Senha do dia no mapa (builder/porco.py, Config.DailyCode): o Barão Toucinho no lugar do banco, fora dos caminhos e dos enfeites do mês, a versão em
peças com os mesmos rótulos do modelo, e os números que a tela e o servidor copiaram do montador iguais aos de lá."""
import json
import math
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import plaza  # noqa: E402
import porco  # noqa: E402
from acabamento import SPAWN_AT  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _blocking, _box, _corners, _kids, _name, _parts, _pos, _segment_hits_obb, _size, _walk, _workspace  # noqa: E402

LABELS = {"Corpo", "Barriga", "Janela1", "Janela2", "Janela3", "Janela4", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo", "Placa"}


def _read(*path):
    return open(os.path.join(AVENIDA, *path), encoding="utf-8").read()


CONFIG = _read("src", "ReplicatedStorage", "Shared", "Config.luau")
CODE = re.search(r"\nConfig\.DailyCode = \{\n(.*?)\n\}", CONFIG, re.S).group(1)


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("senha"))


@pytest.fixture(scope="module")
def pig(ws):
    return _kids(_kids(ws)["Map"])["BaraoToucinho"]


def _in_pig(point):
    """Um ponto do mapa no quadro do porco (a frente dele é -Z)."""
    r = math.radians(porco.TURN)
    dx, dz = point[0] - porco.AT[0], point[2] - porco.AT[1]
    return dx * math.cos(r) - dz * math.sin(r), point[1] - porco.FLOOR, dx * math.sin(r) + dz * math.cos(r)


# ---------------------------------------------------------------------------- a peça

def test_the_pig_has_the_labels_of_the_model(pig):
    names = {_name(p) for p in _parts(pig)}
    assert LABELS <= names, LABELS - names
    assert names - LABELS == {"Pedestal", "PlacaTexto", "Anchor", "Hitbox"}
    assert _attrs(pig)["Model3D"] == "BaraoToucinho"
    moving = {k[6:] for k in _attrs(pig) if k.startswith("Pivot_")}
    assert moving == set(porco.SPINS) == {"Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo"}
    solid = [_name(p) for p in _parts(pig) if next((q.text for q in p.find("Properties") if q.get("name") == "CanCollide"), "true") != "false"]
    assert solid == ["Hitbox"]
    assert len(_parts(pig)) <= 110


def test_the_pig_measures(pig):
    """5 x 5 no chão (o focinho e as solas podem passar um dedo), 6,5 de altura, e tudo em peça redonda: bloco reto só o miolo do que tem ponta redonda."""
    pts = [_in_pig(q) for p in _parts(pig) if _name(p) not in ("Anchor", "Hitbox") for q in _corners(p)]
    # (o canto da caixa de um ovo fica fora do ovo: a folga)
    assert max(abs(q[0]) for q in pts) <= 2.75 and min(q[2] for q in pts) >= -2.8 and max(q[2] for q in pts) <= 2.8
    assert 6.3 <= max(q[1] for q in pts) <= 6.75 and min(q[1] for q in pts) >= -0.01
    straight = [_name(p) for p in _parts(pig) if not any(c.get("class") == "SpecialMesh" for c in p.findall("Item"))
                and next((q.text for q in p.find("Properties") if q.get("name") == "shape"), "1") == "1" and _name(p) not in ("Anchor", "Hitbox")]
    assert sorted(straight) == ["Barriga", "Barriga", "Placa", "Placa", "PlacaTexto"]


def test_the_windows_read_left_to_right(pig):
    """Quatro janelas lisas, na ordem de quem olha, no mesmo plano; e o modelo do Blender, quando chegar, tem as dele no mesmo lugar."""
    spots = [_in_pig(_pos(next(p for p in _parts(pig) if _name(p) == f"Janela{i}"))) for i in range(1, 5)]
    assert [round(s[0], 3) for s in spots] == pytest.approx(porco.WINDOWS["x"], abs=0.01)
    assert all(a[0] > b[0] for a, b in zip(spots, spots[1:]))  # +X é a esquerda de quem está de frente para ele
    assert all(abs(s[1] - porco.WINDOWS["y"]) < 0.01 for s in spots) and len({round(s[2], 2) for s in spots}) == 1
    row = rows().get("BaraoToucinho")
    if row:
        for i, x in enumerate(porco.WINDOWS["x"], 1):
            center = next(c for n, c in row["part_centers"].items() if n.split("_")[0] == f"Janela{i}")
            assert center[:2] == pytest.approx((x, porco.WINDOWS["y"]), abs=0.12), i
            assert center[2] >= porco.WINDOWS["front"] - 0.06, "a janela do modelo não passa na frente do desenho"


def test_the_plate_is_a_text_key(pig):
    gui = _kids(next(p for p in _parts(pig) if _name(p) == "PlacaTexto"))["Gui"]
    assert _attrs(_kids(gui)["Title"])["TextKey"] == "CODE_TITLE"


def test_the_pig_draws_nothing_at_random():
    common.reset()
    common.reseed(7)
    before = common.RNG.getstate()
    porco.build()
    assert common.RNG.getstate() == before


# ---------------------------------------------------------------------------- o lugar

def test_it_took_the_place_of_two_benches(ws):
    """Saíram dois bancos: o do lugar dele (Config.DailyCode.Place) e o da frente do painel TOP DA SEMANA, que paga os triângulos do porco (com o
    Natal, a vista mais cheia do mapa passava do teto); nem os outros nem as floreiras mudaram."""
    deco = _kids(_kids(ws)["Map"])["PlazaDecor"]
    at = {}
    for m in deco:
        if m.get("class") == "Model" and _attrs(m).get("Model3D") in ("Banco", "CanteiroPraca"):
            x, _, z = _pos(_kids(m)["Anchor"])
            at.setdefault(_attrs(m)["Model3D"], []).append((round(math.degrees(math.atan2(z, x))) % 360, round(math.hypot(x, z), 1)))
    assert (porco.ANGLE, porco.RADIUS) == (135, 36.2)
    assert sorted(at["Banco"]) == [(a, 36.2) for a in (105, 165, 195, 225, 255)]
    assert sorted(at["CanteiroPraca"]) == [(45, 29.5), (225, 29.5)]


def test_the_pig_looks_at_the_middle(pig):
    x, _, z = _pos(_kids(pig)["Anchor"])
    assert (x, z) == pytest.approx(porco.AT, abs=0.01) and z > 0  # do lado oposto ao Ferro-Velho (-Z)
    r = math.radians(porco.TURN)
    front = (-math.sin(r), -math.cos(r))
    assert front[0] * -x + front[1] * -z == pytest.approx(math.hypot(x, z), abs=0.01)


def test_nobody_trips_on_the_pig(ws, pig):
    """Um stud livre em volta dele; longe do nascimento, da saída para a avenida, dos caminhos das bases, das pistas dos pedestres e dos pombos."""
    x, _, z = _pos(_kids(pig)["Anchor"])
    mine, half = {id(p) for p in _walk(pig)}, porco.WIDE / 2
    for p, pts in _blocking(ws):
        if id(p) in mine:
            continue
        at, axes, size = _box(p)
        if abs(axes[0][1]) > 0.99 and next((q.text for q in p.find("Properties") if q.get("name") == "shape"), "1") == "2":  # o cilindro em pé: a volta dele
            assert math.hypot(x - at[0], z - at[2]) - size[1] >= half + 1, (_name(p), at)
            continue
        for h in (1.0, 3.0, 5.0):
            d = [(x, h, z)[k] - at[k] for k in range(3)]
            gap = math.sqrt(sum(max(0.0, abs(sum(d[k] * axis[k] for k in range(3))) - s) ** 2 for axis, s in zip(axes, size)))
            assert gap >= half + 1, (_name(p), at, round(gap, 2))
    assert math.hypot(x - SPAWN_AT[0], z - SPAWN_AT[1]) > 15
    assert abs(z) - half > 14, "a boca da avenida fica livre"
    for a in range(90, 271, 30):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        assert x * c + z * s < 0 or abs(-x * s + z * c) > 5 + half, a
    lanes = [p for p in _walk(_kids(ws)["Map"]) if _name(p) in ("Lane", "Pombos") and p.get("class") == "Part"]
    assert len(lanes) > 10
    for p in lanes:
        at, axes, size = _box(p)
        d = (x - at[0], 0.0, z - at[2])
        gap = math.hypot(*(max(0.0, abs(sum(d[k] * axes[i][k] for k in range(3))) - (size[i] if i == 0 or _name(p) == "Pombos" else 0)) for i in (0, 2)))
        assert gap > half + 1, (_name(p), at, round(gap, 2))


# o porco de quem olha, em três cilindros em pé (raio, até que altura): o corpo, a cabeça com as orelhas e a cartola
SHAPE = ((2.55, 4.6), (1.95, 6.0), (0.95, 6.5))
GRID = [k / 4.5 - 1 for k in range(10)]


def _covered(eye, points):
    """Quantos dos pontos o porco tampa de quem olha de eye."""
    out = 0
    for p in points:
        d = [p[k] - eye[k] for k in range(3)]
        ox, oz = eye[0] - porco.AT[0], eye[2] - porco.AT[1]
        a, b = d[0] ** 2 + d[2] ** 2, ox * d[0] + oz * d[2]
        for r, top in SHAPE:
            disc = b * b - a * (ox ** 2 + oz ** 2 - r * r)
            if disc > 0:
                t0, t1 = max(0.0, (-b - math.sqrt(disc)) / a), min(1.0, (-b + math.sqrt(disc)) / a)
                if t0 < t1 and min(eye[1] + d[1] * t0, eye[1] + d[1] * t1) < porco.FLOOR + top:
                    out += 1
                    break
    return out


def test_the_pig_hides_no_board_and_no_junkyard(ws):
    """Quem vem de qualquer base e atravessa a praça até a avenida, com a câmera do jogo atrás do boneco (12,5 studs, 18 graus para baixo), vê os dois
    painéis do ranking e o Ferro-Velho: o porco não entra na frente de nenhum (nem um vigésimo de um painel, em ponto nenhum do caminho)."""
    targets, worst = {}, {}
    for board in _kids(_kids(_kids(ws)["Map"])["Ranking"]).values():
        screen = _kids(board)["Screen"] if "Screen" in _kids(board) else next(p for p in _walk(board) if _name(p) == "Screen")
        at, axes, size = _box(screen)
        targets[_name(board)] = [tuple(at[k] + u * axes[0][k] * size[0] + v * axes[1][k] * size[1] for k in range(3)) for u in GRID for v in GRID]
    x0, z0 = plaza.JUNK["at"]
    targets["FerroVelho"] = [(x0 + u, h, z0 + 3.5) for u in (-6.5, -3, 0, 3, 6.5) for h in (1.5, 5, 8, 12)]
    assert set(targets) == {"Board_Now", "Board_Week", "FerroVelho"}
    for base in range(90, 271, 30):
        a = math.radians(base)
        side = 1 if base <= 180 else -1
        way = [(r * math.cos(a), r * math.sin(a)) for r in (75, 45)] + ([(-9, 14 * side), (6, 14.5 * side)] if 120 < base < 240 else []) + [(46, 5 * side)]
        for (x1, z1), (x2, z2) in zip(way, way[1:]):
            far = math.hypot(x2 - x1, z2 - z1)
            dx, dz = (x2 - x1) / far, (z2 - z1) / far
            for k in range(int(far)):
                eye = (x1 + dx * (k - 11.9), 4.7 + 3.9, z1 + dz * (k - 11.9))
                for name, points in targets.items():
                    ahead = [p for p in points if (p[0] - eye[0]) * dx + (p[2] - eye[2]) * dz > 0.63 * math.hypot(p[0] - eye[0], p[2] - eye[2])]
                    worst[name, base] = max(worst.get((name, base), (0,)), (_covered(eye, ahead) / len(points), round(eye[0]), round(eye[2])))
    assert len(worst) == 21 and max(worst.values())[0] < 0.05, sorted(worst.items(), key=lambda kv: kv[1])[-3:]


def test_there_is_room_to_pass_on_both_sides(ws, pig):
    """Quatro studs livres de cada lado dele, da altura do pé à da cabeça: nada que segure quem passa."""
    mine, half = {id(p) for p in _walk(pig)}, porco.WIDE / 2
    solid = [_box(p) for p, _ in _blocking(ws) if id(p) not in mine]
    for side in (-1, 1):
        for out in (0.5, 1.5, 2.5, 3.5, 4.0):
            for deep in (-2.5, -1.25, 0, 1.25, 2.5):
                x, z = porco.at(side * (half + out), deep)
                for box in solid:
                    assert not _segment_hits_obb((x, 0.6, z), (x, 6.0, z), *box), (side, out, box[0])


def test_who_is_born_sees_the_pig(ws, pig):
    """Do ponto de nascer dá para ver a barriga dele: nada sólido no meio."""
    mine = {id(p) for p in _walk(pig)}
    x, _, z = _pos(_kids(pig)["Anchor"])
    for h in (3.0, 5.0):
        for p, _ in _blocking(ws):
            if id(p) not in mine:
                assert not _segment_hits_obb((SPAWN_AT[0], 5.0, SPAWN_AT[1]), (x, h, z), *_box(p)), _name(p)


def _scenes():
    """[(o que é, x, z)] de tudo que a Praça do mês (qualquer tema) e o Natal põem na praça."""
    month = re.search(r"\nConfig\.PlazaMonth = \{\n(.*?)\n\}", CONFIG, re.S).group(1)
    out = [(name, float(x), float(z)) for name, x, z in re.findall(r'\{ "(\w+)", (-?[\d.]+), -?[\d.]+, (-?[\d.]+)', month)]
    natal = re.search(r"\nConfig\.Natal = \{\n(.*?)\n\}", CONFIG, re.S).group(1)
    for name, spots in re.findall(r"\b(BengalaDoce|BonecoNeve) = \{(.*?)\},?\n", natal):
        out += [(name, float(x), float(z)) for x, z in re.findall(r"\{ (-?[\d.]+), -?[\d.]+, (-?[\d.]+)", spots)]
    return out


def test_the_monthly_plaza_and_christmas_have_room(pig):
    stats, half = rows(), porco.WIDE / 2
    scenes = [s for s in _scenes() if math.hypot(s[1], s[2]) > 1]
    assert {"Serpentina", "GiganteLadrao"} <= {s[0] for s in scenes}, scenes
    for name, x, z in scenes:
        wide = max(stats[name]["size"][0], stats[name]["size"][2]) / 2
        assert math.hypot(x - porco.AT[0], z - porco.AT[1]) > half + wide + 1, name


def test_the_christmas_lights_pass_over_the_hat():
    """O varal do alto da árvore até o poste de 42 graus passa quase em cima dele: por cima da cartola, com folga."""
    sys.path.insert(0, os.path.join(AVENIDA, "art", "blender"))
    code = _read("art", "blender", "Natal.py")
    line = eval("dict(" + re.search(r"^VARAL = dict\((.*?)\)$", code, re.M).group(1) + ")")
    (x0, y0), (x1, y1) = line["comeco"], line["fim"]
    for i in range(101):
        t = i / 100
        r, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 4 * line["barriga"] * t * (1 - t)
        if porco.RADIUS - 3 <= r <= porco.RADIUS + 3:
            assert y > porco.FLOOR + porco.TALL + 1.5, (round(r, 1), round(y, 1))


# ---------------------------------------------------------------------------- os números copiados

def test_coins_stay_out_of_the_flowers():
    """As moedas do espirro não caem dentro dos canteiros: a conta do servidor (Config.DailyCode.Rain.Beds) é a do montador (world.build_plaza)."""
    world = _read("builder", "world.py")
    first, every, r, w, d = (float(v) for v in re.search(
        r"a = ([\d.]+) \+ (\d+) \* k\n +r = math\.radians\(a\)\n +decor\.flowerbed\(deco, (\d+) \* math\.cos\(r\), \d+ \* math\.sin\(r\), ([\d.]+), ([\d.]+),", world).groups())
    beds = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"Beds = \{(.*?)\}", CODE).group(1))}
    assert (beds["First"], beds["Every"], beds["Radius"], beds["Wide"], beds["Deep"]) == (first, every, r, w, d)
