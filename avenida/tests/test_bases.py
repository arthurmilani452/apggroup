"""Bases em 3D por completo (fase 3, Task 27; spec A.9 item 2, A.10 "Bases: linhas pintadas" e a esteira da parte D).

O que o gerador põe em cada terreno (as linhas pintadas em volta, na cor da base, com o modelo LinhasBase de cantos
redondos; a âncora Treadmill da esteira) e o que o Blender desenha para o PlotBuilder trocar na hora (Muralha1 a 8 e PortaoMinerio1 a 8,
do art/blender/Muralhas.py; a máquina de dinheiro Farm e a esteira Esteira; art/blender/Bases.py). As medidas do
PlotBuilder chegam aqui pelo Lune (art/blender/baselayout.luau: o PlotBuilder de verdade montando as peças em blocos de
cada coisa, no frame dela). Também o corredor da praça até cada base (a pilha de carros do Ferro-Velho saiu do caminho).
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
MODELS_JSON = os.path.join(BLENDER, "out", "models.json")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import bases  # noqa: E402
import build  # noqa: E402
import common  # noqa: E402
import plaza  # noqa: E402
from decor import OVERLAY  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _corners, _kids, _name, _pos, _prop, _size, _walk  # noqa: E402

ORES = range(1, 9)  # os minérios (Shared/LevelBook)
RUNTIME = ("Cerca1", "Cerca2", "Cerca3", "Portao1", "Portao2", "Portao3", "Farm") + tuple(f"{kind}{n}" for kind in ("Muralha", "PortaoMinerio") for n in ORES) + tuple(f"{kind}{n}" for kind in ("Esteira", "Maquina") for n in range(1, 16))  # o PlotBuilder troca na hora
EPS = 1e-3


def _lune():
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    return lune


_LAYOUT = {}


def _layout():
    """O JSON do baselayout.luau: as medidas do Config.PlotLook e as peças em blocos de cada coisa do PlotBuilder, no frame
    dela (as do lugar gerado: rode o build.py antes)."""
    if "data" not in _LAYOUT:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "baselayout.json")
            subprocess.run([_lune(), "run", os.path.join(BLENDER, "baselayout.luau"), os.path.dirname(AVENIDA), out],
                           check=True, capture_output=True)
            with open(out, encoding="utf-8") as f:
                _LAYOUT["data"] = json.load(f)
    return _LAYOUT["data"]


def _rows():
    with open(MODELS_JSON, encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_WS = {}


def _ws(tmp_path):
    if "ws" not in _WS:
        root = ET.parse(build.build(str(tmp_path / "bases.rbxlx"))).getroot()
        _WS["ws"] = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    return _WS["ws"]


def _plots(tmp_path):
    return {i: _kids(_kids(_ws(tmp_path))["Plots"])[f"Plot{i}"] for i in range(1, 8)}


def _cf(item):
    cf = _prop(item, "CFrame")
    p = [float(cf.find(c).text) for c in "XYZ"]
    r = [float(cf.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
    return p, r


def _to_plot(plot, x, z):
    """(x, z) do mundo no frame do terreno (u = tangente, w = frente, a peça Anchors)."""
    (ax, _, az), r = _cf(_kids(plot)["Anchors"])
    dx, dz = x - ax, z - az
    return dx * r[0] + dz * r[6], dx * r[2] + dz * r[8]


def _footprint_uw(plot, item):
    """Caixa (u0, u1, w0, w1) de uma peça no frame do terreno."""
    pts = [_to_plot(plot, c[0], c[2]) for c in _corners(item)]
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def _ys(item):
    ys = [c[1] for c in _corners(item)]
    return min(ys), max(ys)


def _color(item):
    v = int(_prop(item, "Color3uint8").text)
    return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


def _flag(item, name, default=True):
    el = _prop(item, name)
    return default if el is None else el.text == "true"


# ---------------------------------------------------------------- cores e linhas pintadas (spec A.10)

def test_base_colors_match_config():
    """A cor de cada terreno é uma lista só: o gerador (bases.COLORS: estacas e linhas) e o PlotBuilder
    (Config.PlotLook.Colors: o neon da placa do dono) usam a mesma, na ordem dos terrenos."""
    look = _layout()["look"]
    assert [tuple(c) for c in look["Colors"]] == [tuple(c) for c in bases.COLORS]
    assert len(bases.COLORS) == len(common.MAP["PlotAngles"]) == 7


def test_stakes_keep_the_base_color(tmp_path):
    for i, plot in _plots(tmp_path).items():
        stakes = [p for p in plot.findall("Item") if _name(p) == "Stake"]
        assert len(stakes) == 4 and {_color(s) for s in stakes} == {bases.COLORS[i - 1]}, i


def test_border_lines_painted_around_each_base(tmp_path):
    """Cada terreno tem o Model Lines: a âncora do LinhasBase (Color_Linha = a cor da base, no centro do terreno, no chão
    das camadas finas, girada como o terreno) e as faixas em blocos (sem modelo, nada some): finas, na cor exata da base,
    sem colisão, toque, consulta nem sombra, entre o terreno (TERRAIN Top) e os pisos da base (que começam em world.TOP),
    dentro do terreno, sem passar por baixo do caminho, do pátio da casa nem da terra da farm."""
    import world

    for i, plot in _plots(tmp_path).items():
        kids = _kids(plot)
        assert "Lines" in kids, i
        lines = kids["Lines"]
        attrs = _attrs(lines)
        assert attrs.get("Model3D") == "LinhasBase", attrs
        assert attrs.get("Color_Linha") == bases.COLORS[i - 1], attrs
        ghost = _kids(lines)["Anchor"]
        gx, gy, gz = _pos(ghost)
        cx, _, cz = _pos(kids["Anchors"])
        assert abs(gx - cx) < EPS and abs(gz - cz) < EPS and abs(gy - OVERLAY) < EPS, (i, _pos(ghost))
        (_, _, _), gr = _cf(ghost)
        (_, _, _), ar = _cf(kids["Anchors"])
        assert all(abs(a - b) < 1e-4 for a, b in zip(gr, ar)), i  # o giro do terreno
        strips = [p for p in lines.findall("Item") if p.get("class") in PART_CLASSES and _name(p) == "Line"]
        assert len(strips) == len(bases.line_strips()), (i, len(strips))
        pads = [_footprint_uw(plot, kids[n]) for n in ("Walk", "HousePad", "FarmPad")]
        got = []
        for s in strips:
            assert _color(s) == bases.COLORS[i - 1], i
            assert not _flag(s, "CanCollide") and not _flag(s, "CanQuery") and not _flag(s, "CanTouch"), i
            assert not _flag(s, "CastShadow"), i
            y0, y1 = _ys(s)
            assert abs(y0 - OVERLAY) < EPS and abs(y1 - y0 - bases.LINES["thick"]) < EPS, (i, y0, y1)
            assert y1 < world.TOP - 0.005 and y0 > common.TERRAIN["Top"] + 0.05, (i, y0, y1)
            u0, u1, w0, w1 = _footprint_uw(plot, s)
            got.append((round(u0, 3), round(u1, 3), round(w0, 3), round(w1, 3)))
            assert abs(u0) <= 30 and abs(u1) <= 30 and abs(w0) <= 35 and abs(w1) <= 35, (i, u0, u1, w0, w1)
            for p0, p1, q0, q1 in pads:  # não passa por baixo de piso nenhum (cintilaria de longe)
                assert u1 <= p0 + EPS or u0 >= p1 - EPS or w1 <= q0 + EPS or w0 >= q1 - EPS, (i, (u0, u1, w0, w1), (p0, p1, q0, q1))
        want = sorted(tuple(round(v, 3) for v in r) for r in bases.line_strips())
        assert sorted(got) == want, i


def test_border_line_strips_leave_the_walkway_and_stay_inside():
    """As faixas: um retângulo com a frente aberta no caminho do portão (largura do Walk mais folga), recuado da borda (os
    cercados ficam na borda) e com a frente atrás do portão."""
    L = bases.LINES
    strips = bases.line_strips()
    width = L["width"]
    for u0, u1, w0, w1 in strips:
        assert min(u1 - u0, w1 - w0) == pytest.approx(width)
        assert max(abs(u0), abs(u1)) <= 30 - L["inset"] + EPS and w0 >= -35 + L["inset"] - EPS and w1 <= L["front"] + EPS
        if w0 > 0 and w1 - w0 < 1:  # a frente
            assert u1 <= -L["gap"] + EPS or u0 >= L["gap"] - EPS
    assert L["gap"] >= 4.0 + 0.3  # o caminho (Walk) tem 8 de largura
    assert L["front"] <= 34 - 0.5 - 1.0  # 1 stud antes do portão (Gate, z = 34, espessura Wall)


# ---------------------------------------------------------------- esteira: a âncora e o palco, do lado de fora do muro

def _yaw(degrees):
    """A matriz (por linhas) de um giro em volta de Y, como o CFrame."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [c, 0, s, 0, 1, 0, -s, 0, c]


def test_treadmill_anchor_in_every_base(tmp_path):
    """A âncora Treadmill (onde o PlotBuilder monta a esteira) fica igual em todo terreno, no lugar, no giro e na altura do Config (o At,
    o Yaw e o Up, que valem sem a âncora): do lado de fora do muro, em cima do palco. Quem corre olha RETO para o centro da praça (0, 0), onde
    ficam a fonte e a árvore de Natal: no mundo, menos de 1 grau entre o -X da âncora e a direção do centro, nas sete bases."""
    data = _layout()
    look, S = data["look"]["Treadmill"], bases.STAGE
    assert (tuple(look["At"]), look["Up"]) == (bases.TREADMILL, S["top"])
    assert look["Yaw"] == pytest.approx(S["yaw"], abs=0.05)  # as duas contas (o gerador e o Config) dão o mesmo giro
    for i, plot in _plots(tmp_path).items():
        anchors = _kids(_kids(plot)["Anchors"])
        assert "Treadmill" in anchors, i
        cf = _prop(anchors["Treadmill"], "CFrame")
        x, y, z = (float(cf.find(c).text) for c in "XYZ")
        turn = [float(cf.find(f"R{r}{c}").text) for r in range(3) for c in range(3)]
        ux, uz, wx, wz = _axes(i)  # os eixos do terreno no mundo: o u e o w
        ox, oz = _origin(i)
        px, pz = ox + ux * x + wx * z, oz + uz * x + wz * z
        assert (x, y, z) == (bases.TREADMILL[0], S["top"], bases.TREADMILL[1]), i
        assert turn == pytest.approx(_yaw(S["yaw"]), abs=1e-4), (i, turn)
        fu, fw = -turn[0], -turn[6]  # o -X da âncora no frame do terreno, e no mundo
        fx, fz = fu * ux + fw * wx, fu * uz + fw * wz
        off = math.degrees(math.acos(min(1, (fx * -px + fz * -pz) / (math.hypot(px, pz) * math.hypot(fx, fz)))))
        assert off < 1, (i, off)
    ahead = math.sin(math.radians(S["yaw"]))  # quanto do olhar vai para longe do muro
    # a câmera de quem corre (12,5 studs atrás dele) não encosta no muro da frente
    assert (bases.TREADMILL[1] - common.MAP["PlotDepth"] / 2 - 0.5) / ahead > 12.5 + 4
    farm = data["anchors"]["Farm"]
    assert (farm[0], farm[2]) == bases.MINT


def test_training_sign_reads_from_the_gate():
    """A placa de melhorar o treino (Config.FX.Treadmill.Sign, na tela do dono) fica em cima do palco e virada para quem sai do portão pelo
    caminho: os dois pés no tampo, longe dos holofotes, das pedras por onde se chega e de quem corre."""
    sign, S = _layout()["trainingSign"], bases.STAGE
    yaw = math.radians(S["yaw"])

    def at(x, z):  # do frame da esteira para o do terreno (u, w)
        return (bases.TREADMILL[0] + x * math.cos(yaw) + z * math.sin(yaw), bases.TREADMILL[1] - x * math.sin(yaw) + z * math.cos(yaw))

    turn = math.radians(sign["Turn"] + 180)  # o mesmo giro do TreadmillRun; a face da placa é o -Z
    middle = at(sign["X"], sign["Z"])
    face = at(sign["X"] - math.sin(turn), sign["Z"] - math.cos(turn))
    face = (face[0] - middle[0], face[1] - middle[1])
    for w in (38, 45, 50):  # do portão até a altura do palco, no meio do caminho
        d = (-middle[0], w - middle[1])
        assert (face[0] * d[0] + face[1] * d[1]) / math.hypot(*d) > 0.85, w
    half = sign["W"] * 0.32  # onde ficam os dois pés (BaseSign)
    feet = [at(sign["X"] + k * half * math.cos(turn), sign["Z"] - k * half * math.sin(turn)) for k in (-1, 1)]
    front = 180 - S["yaw"]
    spots = [(S["at"][0] + 9.35 * math.cos(math.radians(front + k * a)), S["at"][1] + 9.35 * math.sin(math.radians(front + k * a)))
             for a in S["spots"] for k in (-1, 1)]
    for foot in feet:
        assert math.dist(foot, S["at"]) < S["inner"] - 0.1, foot
        assert min(math.dist(foot, p) for p in spots) > 0.75, foot
        assert min(math.dist(foot, (S["at"][0] + x, S["at"][1] + z)) for x, z in S["stones"]) > 2, foot
    assert abs(sign["Z"]) > 6  # longe da lona e de quem corre


def test_training_sign_touches_no_treadmill():
    """Nenhuma das esteiras (as 15 e as refeitas) encosta na placa de treino nem nos pés dela: os vértices de cada desenho contra a placa."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import importlib

    sign = _layout()["trainingSign"]
    turn = math.radians(sign["Turn"] + 180)
    right, back = (math.cos(turn), -math.sin(turn)), (math.sin(turn), math.cos(turn))
    half, low, high = sign["W"] * 0.32, sign["Up"] - 0.2, sign["Up"] + sign["H"] + 0.2  # como o BaseSign monta: a moldura passa 0,2 da placa
    scripts = sorted({row["script"] for name, row in _rows().items() if name.startswith("Esteira")})
    seen = 0
    for script in scripts:
        for m in importlib.import_module(script[:-3]).build():
            if not m.name.startswith("Esteira"):
                continue
            seen += 1
            for g in m.groups.values():
                if g["label"] == "Pivot":
                    continue
                for v in g["bm"].verts:
                    dx, dz = v.co.x - sign["X"], v.co.z - sign["Z"]
                    side, depth = dx * right[0] + dz * right[1], dx * back[0] + dz * back[1]
                    if low <= v.co.y <= high:
                        gap = math.hypot(max(0, abs(side) - sign["W"] / 2 - 0.2), max(0, abs(depth) - 0.25))
                    elif v.co.y < low:
                        gap = min(math.hypot(side - k * half, depth - 0.12) for k in (-1, 1)) - 0.21
                    else:
                        continue
                    assert gap > 0.3, (m.name, g["label"], [round(c, 2) for c in v.co], round(gap, 2))
    assert seen >= 24, (seen, scripts)


def _origin(i):
    """o meio do terreno i no mundo (x, z)"""
    a = math.radians(common.MAP["PlotAngles"][i - 1])
    return common.MAP["PlotRadius"] * math.cos(a), common.MAP["PlotRadius"] * math.sin(a)


def _axes(i):
    """os eixos u (para o lado) e w (para a praça) do terreno i no mundo: (ux, uz, wx, wz)"""
    a = math.radians(common.MAP["PlotAngles"][i - 1])
    return -math.sin(a), math.cos(a), -math.cos(a), -math.sin(a)


def _tall_things(ws, knee):
    """Tudo o que se vê e passa do joelho no mapa: (nome, os cantos no mundo). Uma âncora com modelo do Blender vale a caixa do modelo
    (models.json); peça invisível (região, parede do mapa) não tapa nada."""
    with open(MODELS_JSON, encoding="utf-8") as f:
        sizes = {r["name"]: (r["min"], r["max"]) for r in json.load(f)}
    out, todo = [], [ws]
    while todo:
        item = todo.pop()
        name = _attrs(item).get("Model3D") if item.get("class") == "Model" else None
        if name in sizes and "Anchor" in _kids(item):
            p, r = _cf(_kids(item)["Anchor"])
            scale = _attrs(item).get("Model3DScale", 1)
            scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
            lo, hi = sizes[name]
            box = [[(lo, hi)[pick >> k & 1][k] for k in range(3)] for pick in range(8)]
            if name == "OnibusSucata":  # o Ferro-Velho: a volta dele no chão, não a caixa (a caixa tem um canto vazio na frente da cara)
                box = [[x, y, z] for x, z in plaza.BUS_OUTLINE for y in (lo[1], hi[1])]
            if name == "PosteJardimVidro":  # o poste é redondo: em pé, um círculo com a largura da caixa
                box = [[hi[0] * math.cos(n * math.pi / 8), y, hi[0] * math.sin(n * math.pi / 8)] for n in range(16) for y in (lo[1], hi[1])]
            corners = []
            for spot in box:
                v = [spot[k] * scale[k] for k in range(3)]
                corners.append(tuple(p[row] + sum(r[row * 3 + k] * v[k] for k in range(3)) for row in range(3)))
        elif item.get("class") in PART_CLASSES:
            alpha = _prop(item, "Transparency")
            if alpha is not None and float(alpha.text) >= 1:
                continue
            name, corners = _name(item), _corners(item)
        else:
            todo += item.findall("Item")
            continue
        if max(c[1] for c in corners) > knee:
            out.append((name, corners))
    return out


def test_nothing_tall_between_the_stage_and_the_plaza(tmp_path):
    """Quem corre vê a fonte e a árvore: nas sete bases, um corredor de 4 studs do palco até a beira da praça, na linha do centro, sem nada
    mais alto que o joelho (poste, banco, árvore, arbusto, toco, tufo alto); as florzinhas podem ficar."""
    S = bases.STAGE
    assert S["sight"] == 2.0  # a meia largura do corredor
    things = [(name, _hull([(round(x, 4), round(z, 4)) for x, _, z in corners])) for name, corners in _tall_things(_ws(tmp_path), 1.9)
              if name != "PalcoEsteira"]  # os próprios palcos ficam de fora (o vizinho mais perto está a mais de 60 studs)
    for i in range(1, 8):
        (ox, oz), (ux, uz, wx, wz) = _origin(i), _axes(i)
        sx, sz = ox + ux * S["at"][0] + wx * S["at"][1], oz + uz * S["at"][0] + wz * S["at"][1]
        far = math.hypot(sx, sz)
        a, b = ((sx * k, sz * k) for k in (1 - S["radius"] / far, common.MAP["PlazaRadius"] / far))
        gaps = sorted((_seg_polygon(poly, a, b), name) for name, poly in things if len(poly) > 2)
        assert gaps[0][0] >= S["sight"], (i, gaps[:4])
        assert gaps[0][0] < 14, (i, gaps[0])  # a conta passou pelo gramado: um poste da praça, o Ferro-Velho ou um painel de líderes fica do lado


def test_games_board_stands_beside_the_stage(tmp_path):
    """O quadro dos jogos (Shared/TreadmillMenu, na tela de cada um) fica na grama logo depois do palco, do lado de lá do caminho do portão: o de
    quem passa e o do dono, em qualquer tela, nas sete bases. Não encosta em poste, árvore, muro ou casa, não entra no caminho, não chega na placa
    de treino e o de quem passa está virado para quem vem do portão e para quem corre."""
    board, S = _layout()["gamesBoard"], bases.STAGE
    yaw = math.radians(S["yaw"])

    def at(x, z):  # do frame da esteira para o do terreno (u, w)
        return (bases.TREADMILL[0] + x * math.cos(yaw) + z * math.sin(yaw), bases.TREADMILL[1] - x * math.sin(yaw) + z * math.cos(yaw))

    assert "stand" in board["places"] and len(board["places"]) >= 6
    things = _tall_things(_ws(tmp_path), 1.0)
    hulls = []
    for name, corners in things:
        poly = _hull([(round(x, 4), round(z, 4)) for x, _, z in corners])
        if len(poly) > 2 and name != "PalcoEsteira":
            hulls.append((name, poly, min(c[1] for c in corners), max(c[1] for c in corners)))
    for screen, p in board["places"].items():
        turn, k = math.radians(p["Yaw"]), p["K"]
        right, front = (-math.cos(turn), math.sin(turn)), (-math.sin(turn), -math.cos(turn))
        half = board["W"] / 2 * k
        ends = [at(p["X"] + s * half * right[0], p["Z"] + s * half * right[1]) for s in (-1, 1)]
        lean = board["H"] / 2 * k * math.sin(math.radians(board["Tilt"])) + 0.3  # deitada para trás: quanto ela ocupa no chão para cada lado
        low = p["Y"] + S["top"] - board["H"] / 2 * k
        high = p["Y"] + S["top"] + (board["H"] / 2 + board["Ears"]) * k
        # fora do caminho do portão (a beirada mais 3 studs) e fora do tampo do palco
        assert min(u for u, _ in ends) - lean > 4.65 + 3, (screen, ends)
        foot = at(p["X"], p["Z"])
        assert math.dist(foot, S["at"]) > S["radius"] + 0.4, (screen, foot)
        assert low > 1.6, (screen, low)  # quem passa por baixo da ponta não some dentro dela
        for i in range(1, 8):
            (ox, oz), (ux, uz, wx, wz) = _origin(i), _axes(i)
            a, b = ((ox + ux * u + wx * w, oz + uz * u + wz * w) for u, w in ends)
            near = sorted((_seg_polygon(poly, a, b), name) for name, poly, y0, y1 in hulls if y0 < high and y1 > low)
            assert near[0][0] > lean + 0.2, (screen, i, near[:3])
        if screen == "stand":
            middle = at(p["X"], p["Z"])
            face = at(p["X"] + front[0], p["Z"] + front[1])
            face = (face[0] - middle[0], face[1] - middle[1])
            for spot, least in (((0, 40), 0.75), ((5.7, 51.6), 0.65), (at(12.4, 0), 0.85)):  # o portão, a chegada pelas pedras, a câmera de quem corre
                d = (spot[0] - middle[0], spot[1] - middle[1])
                assert (face[0] * d[0] + face[1] * d[1]) / math.hypot(*d) > least, (spot, face)


def test_treadmill_fits_the_stage():
    """As peças em blocos da esteira cabem no palco; o frame dela não mudou: a lona tem lugar para correr e a placa da esteira (parte D)
    fica em cima do painel."""
    data = _layout()
    S, T = bases.STAGE, data["look"]["Treadmill"]
    for b in data["treadmill"]["blocks"]:
        hx, hz = _half_xz(b)
        reach = max(math.hypot(b["pos"][0] + S["back"] + sx * hx, b["pos"][2] + sz * hz) for sx in (-1, 1) for sz in (-1, 1))
        assert reach <= S["inner"] - 0.2, (b["name"], reach)
        assert b["pos"][1] - b["size"][1] / 2 > -S["top"], b["name"]  # nada fura o palco
    belt = next(b for b in data["treadmill"]["blocks"] if b["name"] == "Belt")
    assert belt["solid"] and belt["size"][0] >= 8.5 and belt["size"][2] >= 4.5  # quem corre cabe
    assert belt["pos"][1] + belt["size"][1] / 2 == pytest.approx(T["Belt"]["Top"])
    sp = data["treadmill"]["signPoint"]
    console = next(b for b in data["treadmill"]["blocks"] if b["name"] == "Console")
    assert console["solid"] and sp[1] > console["pos"][1] + console["size"][1] / 2 + 0.5


def test_from_the_gate_to_the_treadmill_counts_as_home():
    """A esteira e a placa de melhorar o treino ficam do lado de fora do muro, e ali a pessoa também compra (Config.PlotLook.Treadmill.Near):
    o raio, contado do meio da lona, cobre o portão inteiro, o caminho e o palco, sem buraco, e pouco mais do que isso."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        config = f.read()
    radius = float(re.search(r"Near = \{ Radius = ([\d.]+), Down", config).group(1))
    belt = re.search(r"Belt = \{ X0 = (-?[\d.]+), X1 = (-?[\d.]+)", config)
    middle, yaw = (float(belt.group(1)) + float(belt.group(2))) / 2, math.radians(bases.STAGE["yaw"])
    x, z = bases.TREADMILL[0] + middle * math.cos(yaw), bases.TREADMILL[1] - middle * math.sin(yaw)
    stage = math.dist((x, z), bases.STAGE["at"]) + bases.STAGE["radius"]
    gate = max(math.dist((x, z), (u, 34)) for u in (-4, 4))  # a passagem do portão (âncora Gate em z = 34), da largura do caminho
    need = max(stage, gate)
    assert need <= radius <= need + 2, (stage, gate, radius)


def test_stage_in_every_base(tmp_path):
    """O palco da esteira em todo terreno, com ou sem dono: a âncora do PalcoEsteira com a cor da base e as lentes que acendem de noite, a
    luz de noite na própria Anchor (uma só, apagada de dia, sem sombra), a reserva em peças sem colisão e as duas Hitbox redondas dos degraus
    (baixos: sobe andando). Fora do terreno, do caminho e do canteiro, sem encostar em Hitbox nenhuma e sem flor, arbusto ou tufo do sorteio
    embaixo."""
    S = bases.STAGE
    assert S["at"][1] - S["radius"] > 39.6 and S["at"][0] - S["radius"] > 4.65 + 0.5  # o canteiro de fora e a beirada do caminho
    assert 0 < S["step"] <= 0.5 and 0 < S["top"] - S["step"] <= 0.5
    ws = _ws(tmp_path)
    stages = {}
    for i, plot in _plots(tmp_path).items():
        stage = _kids(plot)["Stage"]
        attrs = _attrs(stage)
        assert attrs["Model3D"] == "PalcoEsteira" and attrs["Color_Cor"] == bases.COLORS[i - 1], (i, attrs)
        assert attrs["NightGlow"] == "Lampada" and attrs["NightSign"] is True, (i, attrs)
        (_, _, _), turn = _cf(_kids(stage)["Anchor"])
        assert turn == pytest.approx(_cf(_kids(plot)["Anchors"])[1], abs=1e-4), i
        rim = _kids(stage)["StageRim"]
        u0, u1, w0, w1 = _footprint_uw(plot, rim)
        assert ((u0 + u1) / 2, (w0 + w1) / 2) == pytest.approx(S["at"], abs=EPS) and _size(rim)[1] == pytest.approx(2 * S["radius"], abs=EPS), i
        boxes = [p for p in stage.findall("Item") if _name(p) == "Hitbox"]
        assert sorted(round(_ys(b)[1] - 0.1, 3) for b in boxes) == [S["step"], S["top"]], i
        assert all(int(_prop(b, "shape").text) == common.CYL and _flag(b, "CanCollide") for b in boxes), i
        for p in stage.findall("Item"):
            if p.get("class") in PART_CLASSES and _name(p) != "Hitbox":
                assert not _flag(p, "CanCollide") and not _flag(p, "CanQuery"), (i, _name(p))
        x, _, z = _pos(_kids(stage)["Anchor"])
        stages[i] = (x, z, set(map(id, boxes)))
        lamps = [d for d in _walk(stage) if d.get("class") in ("PointLight", "SpotLight", "SurfaceLight")]
        assert lamps == list(_kids(_kids(stage)["Anchor"])["NightSpot"].findall("Item")) and len(lamps) == 1, i
        assert _attrs(lamps[0]).get("NightLight") is True and not _flag(lamps[0], "Enabled") and not _flag(lamps[0], "Shadows"), i
    for hit in _walk(ws):
        if hit.get("class") not in PART_CLASSES or _name(hit) != "Hitbox" or _ys(hit)[0] > 6:
            continue
        shape = _prop(hit, "shape")
        for i, (x, z, own) in stages.items():
            if id(hit) in own:
                continue
            if shape is not None and int(shape.text) == common.CYL:
                hx, _, hz = _pos(hit)
                gap = math.hypot(hx - x, hz - z) - _size(hit)[1] / 2
            else:
                gap = _seg_polygon(_hull([(c[0], c[2]) for c in _corners(hit)]), (x, z), (x + 1e-6, z))
            assert gap > S["radius"], (i, _pos(hit), gap)
    for name, at, _, _ in common.ANCHORS:
        if name in ("PalcoEsteira", "LinhasBase", "Quintal4"):
            continue
        for i, (x, z, _) in stages.items():
            assert math.hypot(at[0] - x, at[2] - z) > S["radius"] + 1, (i, name, at)


def test_stage_glow_on_the_grass(monkeypatch):
    """A poça de luz na grama em volta do palco (a imagem das poças dos postes, que só entra no mapa depois de enviada): uma peça invisível,
    sem colisão, deitada e centrada nele, apagada de dia (NightPool: a tela a acende de noite, também com gráficos baixos)."""
    import world

    S = bases.STAGE
    at = lambda u, w: (u, w)
    boxes, anchors = list(common.BOXES), list(common.ANCHORS)
    monkeypatch.delitem(world.ASSET_IDS, "poca_luz", raising=False)
    try:
        assert "StagePool" not in {c.name for c in world.build_stage(at, 0.0, (1, 2, 3)).children}  # sem a imagem, nada de peça vazia
        monkeypatch.setitem(world.ASSET_IDS, "poca_luz", "rbxassetid://1")
        pool = next(c for c in world.build_stage(at, 0.0, (1, 2, 3)).children if c.name == "StagePool")
    finally:
        common.BOXES[:], common.ANCHORS[:] = boxes, anchors
    assert pool.props["Transparency"] == 1 and pool.props["CanCollide"] is False and pool.props["CanQuery"] is False
    x, y, z = pool.props["CFrame"].p
    assert (x, z) == S["at"] and world.TOP + 0.05 < y < world.TOP + S["step"]  # por cima da grama e do caminho, dentro do degrau
    gui = pool.children[0]
    assert gui.props["Enabled"] is False and gui.attributes["NightPool"] is True and gui.props["LightInfluence"] == 0
    assert S["pool"]["size"] / 2 > S["radius"] + 6  # ilumina a grama em volta, não só o palco


def test_stage_model():
    """O PalcoEsteira: o tampo e o degrau nas alturas das Hitbox (quem corre pisa no que vê), a origem no meio, o anel na cor da base e a
    frente do velocímetro (o vermelho) do lado do painel da esteira. Os holofotes em volta: a caixa escura, o aro dourado e a lente em cada um,
    no aro do palco, com um vão na frente (o bico da esteira) e outro atrás (por onde se sobe na lona); nada mais alto que o joelho."""
    m, S = _models()["PalcoEsteira"], bases.STAGE
    top = _verts(m, {"Aco"})
    assert max(c.y for c in top if math.hypot(c.x, c.z) < S["inner"] - 0.3) == pytest.approx(S["top"], abs=0.01)
    ring = _verts(m, {"Cor"})
    assert max(c.y for c in ring) == pytest.approx(S["step"], abs=0.01)
    assert S["radius"] - 0.5 < max(math.hypot(c.x, c.z) for c in ring) <= S["radius"]
    lo, hi = _box(_verts(m))
    assert hi[1] <= 2 and lo[1] >= -0.1, (lo, hi)
    red = _verts(m, {"MarcaVermelha"})
    ahead = (-math.cos(math.radians(S["yaw"])), math.sin(math.radians(S["yaw"])))
    mean = [sum(v) / len(red) for v in ((c.x for c in red), (c.z for c in red))]
    assert (mean[0] * ahead[0] + mean[1] * ahead[1]) / math.hypot(*mean) > 0.99
    front, want = 180 - S["yaw"], sorted(side * deg for side in (-1, 1) for deg in S["spots"])
    assert min(map(abs, want)) >= 50 and max(map(abs, want)) <= 130  # a frente (o bico da esteira) e a subida, atrás, ficam livres
    for label in ("Caixa", "Ouro", "Lampada"):
        around = {}
        for c in _verts(m, {label}):
            turn = (math.degrees(math.atan2(c.z, c.x)) - front + 180) % 360 - 180
            spot = min(want, key=lambda deg: abs(deg - turn))
            around.setdefault(spot, []).append(c)
            assert abs(turn - spot) < 6, (label, turn)
        assert sorted(around) == want, (label, sorted(around))
        for part in around.values():
            assert S["inner"] - 0.3 < min(math.hypot(c.x, c.z) for c in part) and max(math.hypot(c.x, c.z) for c in part) < S["radius"] + 0.4, label


def _half_xz(b):
    r, s = b["rot"], b["size"]
    hx = abs(r[0]) * s[0] / 2 + abs(r[1]) * s[1] / 2 + abs(r[2]) * s[2] / 2
    hz = abs(r[6]) * s[0] / 2 + abs(r[7]) * s[1] / 2 + abs(r[8]) * s[2] / 2
    return hx, hz


# ---------------------------------------------------------------- corredor da praça até cada base (carregado da Task 26)

def _hull(pts):
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _seg_point(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)


def _crosses(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return o(c, d, a) * o(c, d, b) < 0 and o(a, b, c) * o(a, b, d) < 0


def _seg_polygon(poly, a, b):
    """Distância (no chão) do segmento ab ao polígono convexo; -1 se cruza ou entra nele."""
    n = len(poly)
    inside = all((poly[(k + 1) % n][0] - poly[k][0]) * (a[1] - poly[k][1]) - (poly[(k + 1) % n][1] - poly[k][1]) * (a[0] - poly[k][0]) > 0
                 for k in range(n))
    if inside or any(_crosses(a, b, poly[k], poly[(k + 1) % n]) for k in range(n)):
        return -1.0
    d = min(_seg_point(v, a, b) for v in poly)
    return min([d] + [_seg_point(e, poly[k], poly[(k + 1) % n]) for k in range(n) for e in (a, b)])


def test_plaza_to_base_corridors_clear(tmp_path):
    """A linha reta do chafariz até a frente de cada base (o caminho de pedra) não chega a menos de CORRIDOR_CLEAR de
    nenhuma Hitbox que se esbarra andando (fundo abaixo de 6 studs): quem corre em linha reta da praça para casa não
    engancha em nada (a pilha de carros amassados do Ferro-Velho, Task 26, raspava a linha da base de 240 graus). O próprio
    caminho de pedra (topo a menos de 0,3 stud) é chão: nele se pisa."""
    hits = [i for i in _walk(_ws(tmp_path)) if i.get("class") in PART_CLASSES and _name(i) == "Hitbox" and _ys(i)[0] < 6 and _ys(i)[1] > 0.3]
    assert len(hits) > 100
    r0 = plaza.FOUNTAIN["basin"][0] / 2 + 0.5  # a borda do chafariz (a Hitbox dele fica no meio da praça)
    r1 = common.MAP["PlotRadius"] - common.MAP["PlotDepth"] / 2
    worst = {}
    polys = []
    for h in hits:
        shape = _prop(h, "shape")
        if shape is not None and int(shape.text) == common.CYL:  # cilindro em pé (swap.hitbox round_): o círculo
            x, _, z = _pos(h)
            r = _size(h)[1] / 2
            polys.append((h, [(x + r * math.cos(k * math.pi / 12), z + r * math.sin(k * math.pi / 12)) for k in range(24)]))
        else:
            polys.append((h, _hull([(c[0], c[2]) for c in _corners(h)])))
    for ang in common.MAP["PlotAngles"]:
        th = math.radians(ang)
        a, b = (r0 * math.cos(th), r0 * math.sin(th)), (r1 * math.cos(th), r1 * math.sin(th))
        for h, poly in polys:
            d = _seg_polygon(poly, a, b)
            if d < worst.get(ang, (math.inf,))[0]:
                worst[ang] = (d, _pos(h))
    bad = {ang: w for ang, w in worst.items() if w[0] < bases.CORRIDOR_CLEAR}
    assert bad == {}, bad


def test_junk_pile_and_its_cars_moved_together():
    """A pilha de carros amassados (a Hitbox, plaza.PILE) foi 1,5 stud para -x, e os carros do Ferro-Velho (Carros_... do OnibusSucata)
    ficam nela: o centro de cada MeshPart Carros_ fica na Hitbox."""
    assert plaza.PILE["center"] == (7.35, -2.1)
    row = _rows()["OnibusSucata"]
    (cx, cz), (sx, _, sz) = plaza.PILE["center"], plaza.PILE["size"]
    cars = {k: v for k, v in row["part_centers"].items() if k.startswith("Carros_")}
    assert cars
    for name, (x, _, z) in cars.items():
        assert abs(x - cx) <= sx / 2 and abs(z - cz) <= sz / 2, (name, x, z)


# ---------------------------------------------------------------- os modelos do Blender (art/blender/Bases.py)

def test_bases_models_stats():
    """models.json: Cerca1..3, Farm, Esteira e LinhasBase do Bases.py, com a Pivot, no limite enxuto de cada um
    (bases.TRIS: as bases contam 7 vezes no orçamento por vista), peças <Rótulo>_<RRGGBB>[_<Material>] e os rótulos que o
    PlotBuilder procura: Portao (o portão desenhado na cerca, que sai: as folhas são o Portao<n>), Tela (o alambrado, translúcida), Rolo e
    Nota (as peças que se mexem da Farm, no ponto e no eixo do Config) e Linha (repintada pela âncora)."""
    stats = _rows()
    moving = _layout()["look"]["Machine"]["Moving"]
    for name, limit in bases.TRIS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Bases)"
        assert row.get("script") == ("PostesVidro.py" if name in ("Quintal3", "Quintal4") else "Bases.py"), (name, row.get("script"))
        assert row.get("pivot") is True and "Pivot" in row["parts"], name
        assert row["limit"] == limit and row["triangles"] <= limit, (name, row["triangles"], limit)
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert painted and all(len(p.split("_")) in (2, 3) and re.fullmatch(r"[0-9A-F]{6}", p.split("_")[1]) for p in painted), (name, painted)
    labels = {name: {p.split("_")[0] for p in stats[name]["parts"]} for name in bases.TRIS}
    for n in (1, 2, 3):
        assert "Portao" in labels[f"Cerca{n}"], labels[f"Cerca{n}"]
    assert "Tela" in labels["Cerca2"]
    assert {"Rolo", "Nota"} <= labels["Farm"]
    axes = stats["Farm"]["spin_axes"]
    assert set(axes) == set(moving)
    for label, mv in moving.items():
        assert axes[label]["point"] == pytest.approx(mv["Point"], abs=1e-3), label
        n = math.sqrt(sum(a * a for a in mv["Axis"]))
        assert axes[label]["axis"] == pytest.approx([a / n for a in mv["Axis"]], abs=1e-4), label
    assert labels["LinhasBase"] == {"Linha", "Borda", "Pivot"}
    assert any(p.endswith("_Neon") for p in stats["Esteira"]["parts"])


def test_bases_budget_per_base_is_lean():
    """O que cada base acrescenta no pior caso (a cerca mais pesada, 3 máquinas, a esteira e as linhas) fica
    enxuto: até 3.150 triângulos (a folga que a vista da zona 1 tinha antes da R-A16d, 500.000 com 6 bases à vista; o teto
    da vista é o test_swap_triangle_budget, e os modelos continuam enxutos)."""
    stats = _rows()
    per_base = max(stats[f"Cerca{n}"]["triangles"] for n in (1, 2, 3)) + bases.FARM_MACHINES_MAX * stats["Farm"]["triangles"] \
        + stats["Esteira"]["triangles"] + stats["LinhasBase"]["triangles"]
    assert per_base <= 3150, per_base
    assert bases.FARM_MACHINES_MAX == max(row["Count"] for row in _layout()["look"]["FarmMachines"])


def test_bases_script_in_build_all():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import build_all

    assert "Bases" in build_all.SCRIPTS


_BUILT = {}


def _models():
    pytest.importorskip("bpy")
    if "m" not in _BUILT:
        sys.path.insert(0, BLENDER)
        import Bases

        _BUILT["m"] = {m.name: m for m in Bases.build()}
    return _BUILT["m"]


def _verts(m, labels=None):
    return [v.co for g in m.groups.values() if g["label"] != "Pivot" and (labels is None or g["label"] in labels)
            for v in g["bm"].verts]


def _box(cos):
    return [min(c[i] for c in cos) for i in range(3)], [max(c[i] for c in cos) for i in range(3)]


def _block_box(blocks, names=None):
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for b in blocks:
        if names is not None and b["name"] not in names:
            continue
        r, s = b["rot"], b["size"]
        for a in range(3):
            ext = abs(r[3 * a]) * s[0] / 2 + abs(r[3 * a + 1]) * s[1] / 2 + abs(r[3 * a + 2]) * s[2] / 2
            lo[a] = min(lo[a], b["pos"][a] - ext)
            hi[a] = max(hi[a], b["pos"][a] + ext)
    return lo, hi


def _walls():
    """Os muros e portões dos oito minérios (Muralhas.py), como desenhados."""
    pytest.importorskip("bpy")
    if "walls" not in _BUILT:
        sys.path.insert(0, BLENDER)
        import Muralhas

        _BUILT["walls"] = {m.name: m for m in Muralhas.build()}
    return _BUILT["walls"]


def test_fence_models_follow_the_collision_line():
    """Cada Muralha<n> fica dentro do terreno (só a casca do muro passa 0,05 da borda, embrulhando o muro em blocos), chega
    na linha do cercado dos 4 lados, tem a altura do cercado em blocos, e as folhas do PortaoMinerio<n> ficam no vão do Gate; da Pedra
    em diante ela embrulha as caixas dos lados e do fundo (opacas, colidindo) por fora, por dentro e por cima. As da frente são invisíveis: é grade."""
    data = _layout()
    models = _walls()
    pw, pd = data["plot"]["width"], data["plot"]["depth"]
    assert [f["level"] for f in data["fences"]] == list(range(1, 9))
    for fence in data["fences"]:
        n = fence["level"]
        m = models[f"Muralha{n}"]
        lo, hi = _box(_verts(m))
        assert lo[0] >= -pw / 2 - 0.06 and hi[0] <= pw / 2 + 0.06 and lo[2] >= -pd / 2 - 0.06 and hi[2] <= pd / 2 + 0.06, (n, lo, hi)
        line = {b["name"]: b for b in fence["blocks"] if b["name"] in ("FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR")}
        assert len(line) == 5 and all(b["solid"] for b in line.values()), (n, sorted(line))
        blo, bhi = _block_box(line.values())
        for a in (0, 2):
            assert lo[a] <= blo[a] + 0.6 and hi[a] >= bhi[a] - 0.6, (n, "xyz"[a], lo, hi, blo, bhi)
        h = data["look"]["FenceHeight"][n - 1]
        assert h - 0.5 <= hi[1] <= h + 3.0, (n, hi[1], h)
        gate = next(b for b in fence["gate"] if b["name"] == "Gate")
        glo, ghi = _box(_verts(models[f"PortaoMinerio{n}"], {"FolhaE", "FolhaD"}))  # no frame do portão: o meio do vão, no chão
        half = gate["size"][0] / 2
        assert gate["pos"][0] == 0 and glo[0] >= -half - 0.3 and ghi[0] <= half + 0.3, (n, glo, ghi, half)
        assert abs(glo[2] + ghi[2]) / 2 <= 0.4 and ghi[1] <= h + 1.5, (n, glo, ghi)
        for b in line.values():
            if n == 1 or b["name"].startswith("FenceFront"):
                assert b["alpha"] == 1, (n, b["name"], "a caixa que os vãos mostrariam é invisível")
                continue
            assert b["alpha"] == 0, (n, b["name"], "a câmera do Roblox só respeita a caixa opaca")
            hx, hz = _half_xz(b)
            x, z = b["pos"][0], b["pos"][2]
            # os cantos da casca do modelo em volta da peça (no eixo fino dela), sem os enfeites dos passos seguintes; ela vai até o chão (a caixa entra 0,3 nele)
            body = _verts(m, {g["label"] for g in m.groups.values() if not re.match(r"P\d_", g["label"])})
            if b["name"] in ("FenceL", "FenceR"):
                near = [c for c in body if abs(c.x - x) < 0.8 and abs(c.z - z) <= hz + 0.1]
                assert min(c.x for c in near) <= x - hx - 0.049 and max(c.x for c in near) >= x + hx + 0.049, (n, b["name"])
            else:
                near = [c for c in body if abs(c.z - z) < 0.8 and abs(c.x - x) <= hx + 0.1]
                assert min(c.z for c in near) <= z - hz - 0.049 and max(c.z for c in near) >= z + hz + 0.049, (n, b["name"])
            assert min(c.y for c in near) <= 0.01 and max(c.y for c in near) >= b["pos"][1] + b["size"][1] / 2 + 0.049, (n, b["name"])


def test_farm_model_moving_parts_and_size():
    """A Farm cabe em volta da máquina em blocos (a base e o corpo ficam colidindo, quase invisíveis): o corpo do modelo
    embrulha o corpo em blocos; o Rolo é só dele (nenhuma outra peça na mesma MeshPart) e gira em volta do próprio centro
    (o centro da caixa no eixo do Config); a Nota sai da fenda para a bandeja (o ponto da Nota na frente do corpo)."""
    data = _layout()
    m = _models()["Farm"]
    moving = data["look"]["Machine"]["Moving"]
    for label in moving:
        groups = [g for g in m.groups.values() if label in g["labels"]]
        assert groups and all(g["labels"] == {label} for g in groups), label
    rolo = moving["Rolo"]
    cos = _verts(m, {"Rolo"})
    lo, hi = _box(cos)
    p, a = rolo["Point"], rolo["Axis"]
    off = [(lo[i] + hi[i]) / 2 - p[i] for i in range(3)]
    along = sum(off[i] * a[i] for i in range(3))
    assert math.sqrt(sum((off[i] - a[i] * along) ** 2 for i in range(3))) <= 0.05, off
    blo, bhi = _block_box(data["machine"]["blocks"], {"Body"})
    corpo = _verts(m, {"Corpo"})
    clo, chi = _box(corpo)
    assert clo[0] <= blo[0] - 0.04 and chi[0] >= bhi[0] + 0.04 and clo[2] <= blo[2] - 0.04 and chi[2] >= bhi[2] + 0.04
    alo, ahi = _box(_verts(m))
    tlo, thi = _block_box(data["machine"]["blocks"])
    for i in range(3):
        assert alo[i] >= tlo[i] - 0.6 and ahi[i] <= thi[i] + 0.6, ("xyz"[i], alo, ahi, tlo, thi)
    nota = moving["Nota"]
    assert nota["Point"][0] >= bhi[0] - 0.1 and nota["Axis"][0] > 0 and nota["Axis"][1] < 0  # sai da frente, para baixo


def test_treadmill_model_room_to_run():
    """A Esteira: a lona (Lona) cobre a lona em blocos (onde se pisa, colidindo quase invisível) por cima, sem nada em cima
    dela no meio (lugar para o jogador correr: só as alças, perto do painel); o painel fica na frente (-X) e o lugar da
    placa (parte D) fica livre."""
    data = _layout()
    m = _models()["Esteira"]
    T = data["look"]["Treadmill"]
    belt = next(b for b in data["treadmill"]["blocks"] if b["name"] == "Belt")
    lona = _verts(m, {"Lona"})
    lo, hi = _box(lona)
    top = T["Belt"]["Top"]
    assert top + 0.015 <= hi[1] <= top + 0.08, hi[1]
    bx0, bx1 = belt["pos"][0] - belt["size"][0] / 2, belt["pos"][0] + belt["size"][0] / 2
    assert lo[0] <= bx0 + 0.6 and hi[0] >= bx1 - 0.6, (lo, hi, bx0, bx1)
    run_x0 = T["Belt"]["X0"] + 2.6  # depois das alças
    above = [c for c in _verts(m) if run_x0 < c.x < bx1 and abs(c.z) < T["Belt"]["Half"] - 0.6 and c.y > top + 0.1]
    assert above == [], above[:5]
    sp = data["treadmill"]["signPoint"]
    near_sign = [c for c in _verts(m) if math.dist((c.x, c.y, c.z), sp) < 1.0]
    assert near_sign == []
    alo, ahi = _box(_verts(m))
    tlo, thi = _block_box(data["treadmill"]["blocks"])
    for i in (0, 2):
        assert alo[i] >= tlo[i] - 1.0 and ahi[i] <= thi[i] + 1.0, ("xyz"[i], alo, ahi, tlo, thi)


def test_lines_model_rounded_ring():
    """O LinhasBase: a faixa (Linha, repintada na cor da base) no frame da âncora, plana no lado de cima das faixas em blocos
    (y = thick), no mesmo retângulo delas, com os cantos redondos (nada no canto vivo) e a frente aberta no caminho; as
    bordas brancas (Borda) de `edge` de cada lado (a faixa aparece até no gramado verde)."""
    m = _models()["LinhasBase"]
    L = bases.LINES
    core = _verts(m, {"Linha"})
    lo, hi = _box(core)
    strips = bases.line_strips()
    u0, u1 = min(r[0] for r in strips), max(r[1] for r in strips)
    w0, w1 = min(r[2] for r in strips), max(r[3] for r in strips)
    assert lo[0] == pytest.approx(u0, abs=0.01) and hi[0] == pytest.approx(u1, abs=0.01)
    assert lo[2] == pytest.approx(w0, abs=0.01) and hi[2] == pytest.approx(w1, abs=0.01)
    edge = _verts(m, {"Borda"})
    elo, ehi = _box(edge)
    e = L["edge"]
    assert elo[0] == pytest.approx(u0 - e, abs=0.01) and ehi[0] == pytest.approx(u1 + e, abs=0.01)
    assert elo[2] == pytest.approx(w0 - e, abs=0.01) and ehi[2] == pytest.approx(w1 + e, abs=0.01)
    assert all(abs(c.y - L["thick"]) < 1e-4 for c in core + edge)
    for cu, cw in ((u0, w0), (u1, w0), (u0, w1), (u1, w1)):
        assert min(math.hypot(c.x - cu, c.z - cw) for c in core) >= L["radius"] * (math.sqrt(2) - 1) - 0.05, (cu, cw)
    assert not [c for c in core + edge if abs(c.x) < L["gap"] - 0.01 and c.z > 0]


def test_bases_models_closed_and_facing_out():
    """Toda forma fechada dos modelos das bases tem as faces para fora (o Roblox não desenha o verso)."""
    from test_blender_models import _islands

    bad = []
    for m in _models().values():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                edges = {e for f in island for e in f.edges}
                if any(len(e.link_faces) != 2 for e in edges):
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((m.name, g["label"]))
    assert bad == []
    ring = [g for g in _models()["LinhasBase"].groups.values() if g["label"] in ("Linha", "Borda")]
    assert len(ring) == 2
    for g in ring:
        g["bm"].normal_update()
        assert g["bm"].faces and all(f.normal.y > 0.99 for f in g["bm"].faces)  # plana, para cima (o Roblox não desenha o verso)


# ---------------------------------------------------------------- prévia (plots.luau)

def test_preview_bases_carry_the_runtime_models(tmp_path):
    """O plots.luau (pelo export.py) monta as bases com os modelos do PlotBuilder quando o FBX existe (Muralha<n>, PortaoMinerio<n>, Farm,
    Esteira1..15): cada um vira uma troca no frame onde o PlotBuilder o pôs (o mesmo formato das âncoras)."""
    place = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
    script = os.path.join(AVENIDA, "tools", "preview", "plots.luau")
    fbx = tmp_path / "fbx"
    fbx.mkdir()
    for name in RUNTIME:
        (fbx / f"{name}.fbx").write_bytes(b"")
    out = tmp_path / "plots.json"
    subprocess.run([_lune(), "run", script, place, str(out), str(fbx)], check=True, capture_output=True)
    data = json.loads(out.read_text())
    by = {}
    for s in data["swaps"]:
        by.setdefault(s["name"], []).append(s)
    plots = {p["index"]: p for p in data["plots"]}
    fences = sorted(p["fence"] for p in plots.values() if p["fence"] > 0)
    assert len(fences) == len(plots)  # toda base tem muro: o do minério do nível dela
    assert sorted(int(s["name"][7:]) for n in ORES for s in by.get(f"Muralha{n}", [])) == fences
    # as folhas do portão do mesmo minério; a base invadida, com ele arrombado
    assert sorted(int(s["name"][13:]) for n in ORES for s in by.get(f"PortaoMinerio{n}", [])) == fences
    assert not any(name.startswith("Cerca") or re.fullmatch(r"Portao\d", name) for name in by)  # os de antes não entram mais
    broken = [s for n in ORES for s in by.get(f"PortaoMinerio{n}", []) if s.get("moves")]
    assert [s["model"].split("/")[0] for s in broken] == [f"Plot{p['index']}" for p in plots.values() if p["open"]]
    assert {m["label"] for m in broken[0]["moves"]} >= {"FolhaE", "FolhaD", "PertoE", "PertoD", "PertoCadeado", "PertoArgola"}
    # a máquina de dinheiro: uma por base, a do nível dela (as pequenas só entram sem o modelo grande)
    assert "Farm" not in by and sorted(int(s["name"][7:]) for s in data["swaps"] if s["name"].startswith("Maquina")) == sorted(p["farm"] for p in plots.values())
    assert sum(len(by.get(f"Esteira{n}", [])) for n in range(1, 16)) == len(plots)
    # cada terreno com a esteira do nível dele (LEVELS do plots.luau: 0, 5, 9, 12, 80, 40 e 3)
    assert {s["name"] for s in data["swaps"] if s["name"].startswith("Esteira")} == {"Esteira1", "Esteira2", "Esteira3", "Esteira8", "Esteira15"}


def test_lugar_do_predio():
    """O prédio (Shared/LevelBook.Tower: da Pedra em diante, no lugar da casa, com o anexo para trás) e o puxadinho do barraco (Lean) não nascem dentro de
    árvore, toco nem pedra do gramado: o gerador limpa do mais à frente ao mais atrás dos dois."""
    book = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8").read()
    line = re.search(r"Tower = \{[^\n]*", book).group(0)
    num = lambda key: float(re.search(r"\b%s = (-?[\d.]+)" % key, line).group(1))
    lean = float(re.search(r"Lean = \{ Z = (-?[\d.]+)", line).group(1))
    T, deep = bases.TOWER, num("D") / 2
    assert T["from"] == pytest.approx(-num("Z") - deep) and T["to"] == pytest.approx(max(-num("Z") + deep + num("Back"), -lean + deep)) and T["half"] == num("W") / 2
