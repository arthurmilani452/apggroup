"""Os quatro painéis de líderes (builder/ranking.py), nos dois gramados da boca da avenida: o mesmo tamanho, a mesma altura e a mesma tela, dois a dois numa linha,
um lado o espelho do outro, virados para a praça, com nada na frente (o pedido do dono) e o ponto do boneco do primeiro lugar em cima do dos ricos."""
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import ranking  # noqa: E402
import swap  # noqa: E402
from acabamento import SPAWN_AT  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _blocking, _box, _corners, _hits_rect, _kids, _name, _parts, _pos, _size, _walk, _workspace  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

BOARDS = {"Board_Now": ("PainelRicos", "RANKING_TITLE_NOW"), "Board_Thieves": ("PainelLadroes", "RANKING_TITLE_THIEVES"),
          "Board_Time": ("PainelTempo", "RANKING_TITLE_TIME"), "Board_Gangs": ("PainelQuadrilha", "RANKING_TITLE_GANGS")}
PAIRS = (("Board_Now", "Board_Gangs"), ("Board_Thieves", "Board_Time"))  # um de cada lado da avenida: o de dentro e o de fora
WIDE, TALL = 22.2, 21.0
BASES = range(90, 271, 30)
GRID = [k / 3 - 1 for k in range(7)]


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("lideres"))


@pytest.fixture(scope="module")
def boards(ws):
    folder = _kids(_kids(ws)["Map"])["Ranking"]
    assert folder.get("class") == "Folder"
    return _kids(folder)


def _value(item, name):
    return next((p for p in item.find("Properties") if p.get("name") == name), None)


def _yaw(name):
    return math.radians(ranking.places()[name][2])


def _local(name, x, z):
    """(u, w) de um ponto do mapa no quadro do painel: u para o lado, w para trás (negativo = na frente dele)."""
    bx, bz, _ = ranking.places()[name]
    a = _yaw(name)
    return (x - bx) * math.cos(a) - (z - bz) * math.sin(a), (x - bx) * math.sin(a) + (z - bz) * math.cos(a)


def test_four_light_boards_that_only_the_hitbox_holds(boards):
    assert set(boards) == set(BOARDS)
    assert sum(len(list(_parts(b))) for b in boards.values()) <= 120
    for name, board in boards.items():
        assert _attrs(board)["Model3D"] == BOARDS[name][0], name
        solid = [_name(p) for p in _parts(board) if _value(p, "CanCollide") is None or _value(p, "CanCollide").text != "false"]
        assert solid == ["Hitbox"], solid
        assert "PainelRanking" not in str(_attrs(board)), "o modelo antigo é o da versão no ar"
    assert {row[0] for row in BOARDS.values()} | {"Coroa"} <= set(_config_models())


def test_the_screen_and_the_sign(boards):
    """A tela e o letreiro ficam onde o modelo deixou livre (art/blender/Lideres.py), na medida em que o RankingBoards desenha."""
    for name, board in boards.items():
        kids = _kids(board)
        for part, (w, h, y, z), label, key in (("Screen", ranking.SCREEN, "Status", "RANKING_LOADING"), ("Header", ranking.HEADER, "Title", BOARDS[name][1])):
            piece = kids[part]
            assert _size(piece)[:2] == pytest.approx((w, h)) and _pos(piece)[1] == pytest.approx(ranking.FLOOR + y)
            u, back = _local(name, _pos(piece)[0], _pos(piece)[2])
            assert (u, back) == pytest.approx((0, z), abs=0.01), (name, part)
            gui = _kids(piece)["Gui"]
            assert gui.get("class") == "SurfaceGui" and float(_value(gui, "PixelsPerStud").text) == ranking.PPS and float(_value(gui, "MaxDistance").text) >= 250
            assert _attrs(_kids(gui)[label])["TextKey"] == key
        assert ("Statue" in _kids(kids["Anchor"])) == (name == "Board_Now")
    # a tela que o RankingBoards desenha
    code = open(os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts", "RankingBoards.luau"), encoding="utf-8").read()
    assert f"local W, H = {round(ranking.SCREEN[0] * ranking.PPS)}, {round(ranking.SCREEN[1] * ranking.PPS)}" in code


def test_they_mirror_each_other_and_face_the_plaza(boards):
    places = ranking.places()
    for a, b in PAIRS:  # o mesmo lugar dos dois lados da avenida: a mesma altura, a mesma distância e o mesmo giro, espelhados
        (xa, za, ra), (xb, zb, rb) = places[a], places[b]
        assert (xa, za) == pytest.approx((xb, -zb)) and ra + rb == pytest.approx(180)
        assert _pos(_kids(boards[a])["Anchor"])[1] == _pos(_kids(boards[b])["Anchor"])[1]
    sizes = {tuple(round(v, 3) for v in _size(_kids(b)["Hitbox"])) for b in boards.values()}
    assert len(sizes) == 1, sizes  # o mesmo tamanho
    for inner, outer in (("Board_Now", "Board_Thieves"), ("Board_Gangs", "Board_Time")):  # os dois de cada lado, numa linha só, com um respiro entre eles
        u, w = _local(inner, *places[outer][:2])
        assert abs(w) < 1e-6 and places[inner][2] == places[outer][2] and 25.5 <= abs(u) <= 28
    for name, (x, z, _) in places.items():
        front = (-math.sin(_yaw(name)), -math.cos(_yaw(name)))
        far = math.hypot(x, z)
        assert (front[0] * -x + front[1] * -z) / far > 0.75, name  # de cara para o meio da praça
        assert far - WIDE / 2 > common.MAP["PlazaRadius"] + 15, name  # no gramado, fora do caminho de quem anda na praça


def test_nothing_touches_them_and_nobody_walks_into_them(ws, boards):
    mine = {id(p) for b in boards.values() for p in _walk(b)}
    for name, board in boards.items():
        (x, _, z), axes, half = _box(_kids(board)["Hitbox"])
        flat = [(axes[0][0], axes[0][2]), (axes[2][0], axes[2][2])]
        near = [_name(p) for p, pts in _blocking(ws) if id(p) not in mine and _hits_rect(p, pts, (x, z), flat, (half[0] + 1.5, half[2] + 2.0))]
        assert near == [], (name, near)
        foot = {(round(px, 2), round(pz, 2)) for px, _, pz in _corners(_kids(board)["Hitbox"])}
        assert min(abs(pz) for _, pz in foot) >= common.MAP["AvenueWidth"] / 2 + 10, name  # longe da pista e da calçada
    for item in _walk(_kids(ws)["Map"]):
        if _name(item) in ("Lane", "Pombos") and item.get("class") == "Part":
            for name in boards:
                u, w = _local(name, _pos(item)[0], _pos(item)[2])
                assert abs(u) > WIDE / 2 + 1 or abs(w) > 4, (name, _name(item))


LOW = 0.8  # studs: até aqui é chão (o piso, o xadrez, a pedra do caminho)


def test_nothing_stands_in_front_of_them(ws, boards):
    """O pedido do dono: nada na frente dos rankings (nem árvore, nem carro, nem flor, nem poste, nem o Ferro-Velho). Da tela até a beira da praça (ou até 40
    studs, de onde já não se lê), na largura do painel, só tem grama. O que se vê da praça é o teste de baixo que mede."""
    mine = {id(p) for b in boards.values() for p in _walk(b)}
    found = {}
    for top in ("Map", "Plots", "Zones"):
        root = _kids(ws).get(top)
        for item in _walk(root) if root is not None else ():
            if item.get("class") not in ("Part", "WedgePart", "MeshPart") or id(item) in mine or _value(item, "Transparency") is not None and float(_value(item, "Transparency").text) >= 0.99:
                continue
            pts = _corners(item)
            if max(p[1] for p in pts) < LOW or min(p[1] for p in pts) > 24:
                continue
            for name in boards:
                x, z, _ = ranking.places()[name]
                far = min(40, math.hypot(x, z) - common.MAP["PlazaRadius"])
                for px, _, pz in pts:
                    u, w = _local(name, px, pz)
                    if abs(u) < WIDE / 2 + 1 and -far < w < -1.5:
                        found.setdefault(name, {})[_name(item)] = max(w, found.get(name, {}).get(_name(item), -99))
    assert found == {}


def _covered(eye, points, things):
    from test_senha import _segment_hits_obb
    return sum(any(_segment_hits_obb(eye, p, *b) for b in things) for p in points) / len(points)


def _seen_things(ws, tops):
    """As caixas do que se vê (o chão, não) dos grupos do mapa com esses nomes. O chafariz, no meio de tudo, não entra na conta: some com dois passos."""
    mp = _kids(ws)["Map"]
    out = [_box(p) for name in tops if name in _kids(mp) for p in _parts(_kids(mp)[name])
           if (_value(p, "Transparency") is None or float(_value(p, "Transparency").text) < 0.9) and "Fountain" not in _name(p) and "Statue" not in _name(p)
           and max(q[1] for q in _corners(p)) > LOW]
    assert len(out) > 40
    return out


def _eye(x, z, tx, tz, solid=()):
    """A câmera do jogo, atrás e em cima do boneco em (x, z) que olha para (tx, tz). Se tem uma das coisas de solid no meio, ela chega para perto, como no
    Roblox."""
    from test_senha import _segment_hits_obb
    far, head = math.hypot(tx - x, tz - z), (x, 5.0, z)
    for k in range(12, 1, -1):
        eye = (x - (tx - x) / far * 11.9 * k / 12, 5.0 + 3.6 * k / 12, z - (tz - z) / far * 11.9 * k / 12)
        if not any(_segment_hits_obb(head, eye, *b) for b in solid):
            break
    return eye


def _face(piece):
    at, axes, size = _box(piece)
    return [tuple(at[k] + u * axes[0][k] * size[0] + v * axes[1][k] * size[1] for k in range(3)) for u in GRID for v in GRID]


# de onde se olha: o disco de nascer (o meio e a volta dele), o meio da praça e a volta do chafariz (a bacia tem 11 de raio)
SPOTS = {"nascer": [SPAWN_AT, *((SPAWN_AT[0] + 5 * math.cos(math.radians(a)), SPAWN_AT[1] + 5 * math.sin(math.radians(a))) for a in range(0, 360, 45))],
         "meio": [(0.0, 0.0)], "chafariz": [(14 * math.cos(math.radians(a)), 14 * math.sin(math.radians(a))) for a in range(0, 360, 15)]}


def test_the_four_are_seen_whole_from_the_plaza(ws, boards):
    """Do disco de nascer, do meio da praça e de toda a volta do chafariz, com a câmera do jogo atrás do boneco, os QUATRO painéis aparecem inteiros. De quem
    vem pelos caminhos das bases também, menos os dois do lado do Ferro-Velho para quem ainda está longe, atrás dele, nos caminhos de 210 e 240 graus."""
    things = _seen_things(ws, ("JunkShop", "PlazaDecor", "DailyCode", "CronometroPlaca"))
    points = {name: _face(_kids(board)["Screen"]) for name, board in boards.items()}

    bus = [_box(p) for p in _parts(_kids(_kids(ws)["Map"])["JunkShop"])]

    def seen(name, x, z):
        return 1 - _covered(_eye(x, z, points[name][24][0], points[name][24][2], bus), points[name], things)
    for where, spots in SPOTS.items():
        for name in boards:
            shares = [seen(name, x, z) for x, z in spots]
            # (o poste ou o porco bem do lado da câmera cobre uma tira por um passo)
            assert min(shares) >= 0.9 and sum(shares) / len(shares) >= 0.98, (where, name, [round(v, 2) for v in shares])
    for name in boards:
        for base in BASES:
            if ranking.places()[name][1] < 0 and base in (210, 240):  # (passa atrás do ônibus: um deles some por uns passos e volta)
                continue
            way = [seen(name, r * math.cos(math.radians(base)), r * math.sin(math.radians(base))) for r in range(65, 111, 15)]
            assert min(way) >= 0.6 and sum(way) / len(way) >= 0.85, (name, base, [round(v, 2) for v in way])


def test_the_junk_shop_is_easy_to_find_and_hides_nobody(ws):
    """Quem nasce vê o Ferro-Velho quase de frente: o letreiro e o balcão, sem nada no meio (o chafariz conta, aqui). E ele não tampa a base de ninguém: de
    onde se nasce, o portão e a frente da casa das bases dos dois lados dele aparecem."""
    mp = _kids(ws)["Map"]
    shop = _kids(mp)["JunkShop"]
    x, _, z = _pos(_kids(shop)["Anchor"])
    away = abs(math.degrees(math.atan2(x - SPAWN_AT[0], SPAWN_AT[1] - z)))
    assert away <= 20, "a menos de 20 graus de para onde se olha quando nasce"
    things = [_box(p) for name in _kids(mp) if name not in ("JunkShop", "FallbackGround", "Checker") for p in _parts(_kids(mp)[name])
              if (_value(p, "Transparency") is None or float(_value(p, "Transparency").text) < 0.9) and max(q[1] for q in _corners(p)) > LOW]
    for part, least in (("Title", 0.9), ("Counter", 0.4)):
        share = 1 - _covered(_eye(*SPAWN_AT, x, z), _face(_kids(shop)[part]), things)
        assert share >= least, (part, share)
    bus = [_box(p) for p in _parts(shop)]
    for base in (210, 240, 270):
        gate = _front_of(base, common.MAP["PlotRadius"] - common.MAP["PlotDepth"] / 2)
        assert _covered(_eye(*SPAWN_AT, *gate), [(gate[0], h, gate[1]) for h in (1, 3, 5, 7, 9)], bus) == 0, base


def _front_of(base, r):
    return r * math.cos(math.radians(base)), r * math.sin(math.radians(base))


def test_the_mouth_of_the_avenue_is_free(ws):
    """Os dois painéis pequenos saíram da boca da avenida: ali só fica o relógio da corrida."""
    near = {_name(m) for m in _walk(_kids(ws)["Map"]) if m.get("class") == "Model" and _attrs(m).get("Model3D") in ("PainelRanking", *(b[0] for b in BOARDS.values()))
            and abs(_pos(_kids(m)["Anchor"])[2]) < 45}
    assert near == set()


def test_boards_do_not_draw():
    common.reset()
    common.reseed(7)
    before = common.RNG.getstate()
    ranking.build()
    assert common.RNG.getstate() == before


def test_night_light(boards):
    """De noite cada painel tem uma luz só, na frente dele, que acende e apaga com os postes. Nada nele é Neon."""
    for name, board in boards.items():
        lights = [i for i in _walk(board) if i.get("class") == "PointLight"]
        assert len(lights) == 1 and _attrs(lights[0]).get("NightLight") is True and _value(lights[0], "Enabled").text == "false", name
        assert not [p for p in rows()[BOARDS[name][0]]["parts"] if p.endswith("_Neon")], name
        assert BOARDS[name][0] not in swap.NIGHT_BOARDS
