"""Os painéis do ranking na praça (builder/ranking.py): um de cada lado da entrada da avenida, à vista do disco de nascer, fora dos caminhos, leves,
com a tela que o RankingBoards escreve e o ponto do boneco do primeiro lugar."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import estica  # noqa: E402
import ranking  # noqa: E402
from acabamento import SPAWN_AT  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _blocking, _box, _corners, _hits_rect, _kids, _name, _parts, _pos, _size, _walk, _workspace  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

BOARDS = {"Board_Now": "RANKING_TITLE_NOW", "Board_Week": "RANKING_TITLE_WEEK"}
PATH_HALF = 3.0  # meia largura livre de cada caminho reto do disco até uma saída


def _boards(tmp_path):
    ws = _workspace(tmp_path)
    folder = _kids(_kids(ws)["Map"])["Ranking"]
    assert folder.get("class") == "Folder"
    return ws, _kids(folder)


def _seg(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)


def _foot(board):
    """Os 4 cantos do painel no chão (x, z), pela Hitbox."""
    pts = sorted({(round(x, 3), round(z, 3)) for x, _, z in _corners(_kids(board)["Hitbox"])})
    assert len(pts) == 4
    cx, cz = sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4
    return sorted(pts, key=lambda p: math.atan2(p[1] - cz, p[0] - cx))


def _value(item, name):
    return next((p for p in item.find("Properties") if p.get("name") == name), None)


def test_two_light_boards(tmp_path):
    _, boards = _boards(tmp_path)
    assert set(boards) == set(BOARDS)
    assert sum(len(list(_parts(b))) for b in boards.values()) <= 12
    for name, board in boards.items():
        assert _attrs(board)["Model3D"] == "PainelRanking", name
        solid = [_name(p) for p in _parts(board) if _value(p, "CanCollide") is None or _value(p, "CanCollide").text != "false"]
        assert solid == ["Hitbox"], solid
    assert {"PainelRanking", "Coroa"} <= set(_config_models())


def test_screen_matches_the_contract(tmp_path):
    """A peça Screen fica onde o modelo deixou a tela livre (12 x 9 x 0,2, o centro em (0; 6,5; -0,55), na escala da âncora) e leva o
    título, o aviso e as 10 linhas vazias."""
    _, boards = _boards(tmp_path)
    for name, board in boards.items():
        kids = _kids(board)
        s = _attrs(board)["Model3DScale"]
        assert [round(v / s, 3) for v in _size(kids["Screen"])] == [12, 9, 0.2]
        (ax, ay, az), (x, y, z) = _pos(kids["Anchor"]), _pos(kids["Screen"])
        ry = math.radians(ranking.yaw(ax, az))
        front = ((x - ax) * -math.sin(ry) + (z - az) * -math.cos(ry), (x - ax) * math.cos(ry) - (z - az) * math.sin(ry))
        assert abs(front[0] / s - 0.55) < 0.01 and abs(front[1]) < 0.01 and abs((y - ay) / s - 6.5) < 0.01, (name, front)
        gui = _kids(kids["Screen"])["Gui"]
        labels = _kids(gui)
        assert gui.get("class") == "SurfaceGui" and _attrs(labels["Title"])["TextKey"] == BOARDS[name]
        assert _attrs(labels["Status"])["TextKey"] == "RANKING_LOADING"
        for k in range(1, 11):
            row = labels[f"Row{k}"]
            assert _value(row, "Visible").text == "false"
            assert {"Place", "PlayerName", "Value"} <= set(_kids(row))
            assert all(not _value(c, "Text").text for c in _kids(row).values() if c.get("class") == "TextLabel")
        assert ("Statue" in _kids(kids["Anchor"])) == (name == "Board_Now")


def test_boards_mirror_each_other_beside_the_avenue_and_do_not_hide_each_other(tmp_path):
    _, boards = _boards(tmp_path)
    spans, places = [], []
    for name, board in boards.items():
        x, _, z = _pos(_kids(board)["Screen"])
        out = math.copysign(estica.LADO, z)  # o tanto que a avenida abriu para cada lado: cada painel andou com o lado dele
        assert math.hypot(x - SPAWN_AT[0], z - SPAWN_AT[1]) >= 30, name  # não colado em quem nasce,
        assert math.hypot(x - SPAWN_AT[0], z - out - SPAWN_AT[1]) <= 66, name  # e ainda dá para ver de lá: sem contar esse tanto, o limite de sempre
        foot = _foot(board)
        assert max(math.hypot(px, pz - out) for px, pz in foot) <= common.MAP["PlazaRadius"] + 5.5, name  # na beira da praça (também sem esse tanto)
        assert min(abs(p[1]) for p in foot) >= common.MAP["AvenueWidth"] / 2, name  # fora da pista da avenida
        angles = [math.degrees(math.atan2(pz - SPAWN_AT[1], px - SPAWN_AT[0])) for px, pz in foot]
        spans.append((min(angles), max(angles)))
        ry = math.radians(ranking.yaw(*_pos(_kids(board)["Anchor"])[::2]))
        assert -math.sin(ry) < -0.99, name  # a frente (-Z da âncora) olha reto para a praça
        places.append((round(_pos(_kids(board)["Anchor"])[0], 3), _pos(_kids(board)["Anchor"])[1], abs(_pos(_kids(board)["Anchor"])[2]), ry))
    assert places[0] == places[1], places  # mesma altura, mesma distância e o mesmo giro, um de cada lado
    (a, b), (c, d) = sorted(spans)
    assert b < c, spans  # do disco, um não tapa o outro


def test_boards_stay_out_of_the_way(tmp_path):
    ws, boards = _boards(tmp_path)
    r = common.MAP["PlazaRadius"]
    exits = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in common.MAP["PlotAngles"]] + [(r, 0.0)]
    mine = {id(p) for b in boards.values() for p in _walk(b)}
    feet = {name: _foot(b) for name, b in boards.items()}
    for name, foot in feet.items():
        for e in exits:
            assert min(_seg(p, SPAWN_AT, e) for p in foot) >= PATH_HALF - 0.05, (name, e)
    # nada que colide encosta neles
    for board in boards.values():
        hit = _kids(board)["Hitbox"]
        (x, _, z), axes, half = _box(hit)
        flat = [(axes[0][0], axes[0][2]), (axes[2][0], axes[2][2])]
        near = [_name(p) for p, pts in _blocking(ws) if id(p) not in mine and _hits_rect(p, pts, (x, z), flat, (half[0] + 0.5, half[2] + 0.5))]
        assert near == [], (_name(board), near)
    # os pedestres e os pombos passam longe
    for item in _walk(_kids(ws)["Map"]):
        if _name(item) in ("Lane", "Pombos") and item.get("class") == "Part":
            x, _, z = _pos(item)
            for name, foot in feet.items():
                cx, cz = sum(p[0] for p in foot) / 4, sum(p[1] for p in foot) / 4
                assert math.hypot(x - cx, z - cz) > 1.5, (name, _name(item))


def test_boards_do_not_draw(tmp_path):
    common.reset()
    common.reseed(7)
    before = common.RNG.getstate()
    ranking.build()
    assert common.RNG.getstate() == before


def test_models_when_they_arrive():
    stats = rows()
    for name in ("PainelRanking", "Coroa"):
        if name in stats:
            assert stats[name]["triangles"] <= 1200 and stats[name]["pivot"] is True, name
