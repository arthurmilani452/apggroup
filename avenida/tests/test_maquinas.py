"""
As 15 máquinas de dinheiro (art/blender/Maquinas.py, Shared/MintLook, Config.PlotLook.Mint): as 10 dos níveis e as 5 que abrem com entregas.
Cada uma com o corpo só dela, no limite de triângulos, com o miúdo separado (Perto_), dentro do lugar dela no terreno, com a boca, o monte e o
eixo do que gira iguais aos do Config, o corpo que colide dentro do desenho, o nome nas duas línguas e a figurinha na imagem do álbum.
"""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import bases  # noqa: E402

COUNT, LEVELS = 15, 10
NAMES = [f"Maquina{n}" for n in range(1, COUNT + 1)]
MOVES = {"Gira", "Sobe", "PiscaA", "PiscaB"}
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
CONFIG = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
STRINGS = open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8").read()
CELL = int(re.search(r"\bMint = \{ W = .*?\bCell = (\d+)", CONFIG).group(1))
PATH = -4.0  # o caminho do portão tem 8 de largura
EDGE = -29.5  # o cercado


def rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _numbers(text):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)]


def _stages():
    """As 15 linhas do Config.PlotLook.Mint.Stages: {Slot, Out, Pile, Spin (ponto, eixo) ou None, Delivered ou None, Bodies}."""
    block = CONFIG[CONFIG.index("\n\tMint = {\n\t\tStages = {"):]
    block = re.sub(r"--.*", "", block[:block.index("\n\t\t},")])
    out = []
    for piece in re.split(r"\n\t\t\t\{ Color = ", block)[1:]:
        def get(key):
            m = re.search(rf"\b{key} = \{{([^{{}}]*)\}}", piece)
            return _numbers(m.group(1)) if m else None
        spin = re.search(r"\bSpin = \{ \{([^{}]*)\}, \{([^{}]*)\} \}", piece)
        more = re.search(r"\bDelivered = (\d+)", piece)
        bodies = piece[piece.index("Bodies = {"):]
        out.append({"Slot": get("Slot"), "Out": get("Out"), "Pile": get("Pile"), "Spin": spin and (_numbers(spin.group(1)), _numbers(spin.group(2))),
                    "Delivered": more and int(more.group(1)), "Bodies": [_numbers(b) for b in re.findall(r"\{([^{}]*)\}", bodies)]})
    return out


def test_fifteen_models_in_the_limit():
    stats = rows()
    for name in NAMES:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Maquinas)"
        assert row["script"] == "Maquinas.py" and row["pivot"] is True, name
        assert row["limit"] == bases.MAQUINA_TRIS and row["triangles"] <= bases.MAQUINA_TRIS, (name, row["triangles"])
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 10000, name
    assert f"Maquina{COUNT + 1}" not in stats


def test_far_away_only_the_big_shapes_are_drawn():
    """O miúdo (as peças Perto_ e PertoGira_) some da tela nas bases longe: o que sobra de cada máquina e de cada esteira é leve, e a nota e o que se
    mexe nunca são miúdo."""
    stats = rows()
    for name in NAMES + [f"Esteira{n}" for n in range(1, 16)]:
        row = stats[name]
        tiny = [p for p in row["parts"] if p.startswith("Perto")]
        # (as esteiras mais simples já são leves inteiras)
        assert (row.get("near") or 0) > 0 and tiny or row["triangles"] <= bases.LONGE_TRIS, name
        assert row["triangles"] - (row.get("near") or 0) <= bases.LONGE_TRIS, (name, row["triangles"], row.get("near"))
    limit = re.search(r"^Config\.FX\.Near = \{ Far = (\d+), LowFar = (\d+), Margin = (\d+)", CONFIG, re.M)
    assert limit and int(limit.group(2)) < int(limit.group(1)) <= 150


def test_each_one_has_its_own_shape():
    """Nenhuma é a outra pintada: as medidas de cada par diferem em pelo menos 0,5 stud."""
    stats = rows()
    for i, a in enumerate(NAMES):
        for b in NAMES[i + 1:]:
            diff = max(abs(p - q) for p, q in zip(stats[a]["size"], stats[b]["size"]))
            assert diff >= 0.5, (a, b, diff)


def test_higher_levels_are_bigger_and_richer():
    """Quanto maior o nível, mais bonita: a do último nível é a maior e a mais detalhada, e a segunda metade tem mais detalhe que a primeira."""
    stats = rows()
    levels = [stats[f"Maquina{n}"] for n in range(1, LEVELS + 1)]
    volume = [r["size"][0] * r["size"][1] * r["size"][2] for r in levels]
    detail = [r["triangles"] for r in levels]
    assert max(volume) == volume[-1] and min(volume) == volume[0], volume
    assert max(detail) == detail[-1] and min(detail) == detail[0], detail
    assert sum(detail[5:]) > 1.3 * sum(detail[:5]), detail


def test_mouth_pile_and_axis_match_the_config():
    """A nota sai de onde o desenho tem a boca, cai no monte que o desenho tem, e o que gira roda no eixo dele."""
    stats, stages = rows(), _stages()
    assert len(stages) == COUNT
    for name, stage in zip(NAMES, stages):
        row = stats[name]
        spin = row["spin_axes"]
        labels = {p.split("_")[0] for p in row["parts"]}
        assert {"Nota", "Pivot"} <= labels and labels & MOVES, (name, labels)
        assert spin["Nota"]["point"] == pytest.approx(stage["Slot"], abs=2e-3), name
        assert spin["Nota"]["axis"] == pytest.approx(stage["Out"], abs=2e-3), name
        assert row["pile"] == pytest.approx(stage["Pile"], abs=2e-3), name
        assert ("Gira" in labels) == ("Gira" in spin) == (stage["Spin"] is not None), name
        if stage["Spin"]:
            assert spin["Gira"]["point"] == pytest.approx(stage["Spin"][0], abs=2e-3), name
            assert spin["Gira"]["axis"] == pytest.approx(stage["Spin"][1], abs=2e-3), name


def test_the_extra_ones_open_with_deliveries():
    needs = [s["Delivered"] for s in _stages()]
    assert needs[:LEVELS] == [None] * LEVELS
    assert needs[LEVELS:] == sorted(set(needs[LEVELS:])) and needs[LEVELS] >= 5


def test_solid_bodies_follow_the_drawing_and_fit_the_lot():
    """O corpo que colide fica dentro do desenho (ninguém bate no ar) e deixa livre o caminho do portão, a casa e o portão; o desenho não
    passa do cercado."""
    stats = rows()
    u, w = bases.MINT
    for name, stage in zip(NAMES, _stages()):
        lo, hi = stats[name]["min"], stats[name]["max"]
        assert len(stage["Bodies"]) == 2, name  # a máquina e o monte de notas
        for x0, x1, z0, z1, top in stage["Bodies"]:
            assert lo[0] - 0.05 <= x0 < x1 <= hi[0] + 0.5 and lo[2] - 0.05 <= z0 < z1 <= hi[2] + 0.05, (name, x0, x1, z0, z1, lo, hi)
            assert 1 <= top <= hi[1] + 0.05, (name, top)
            assert EDGE < u + x0 and u + x1 < PATH, name
            assert -2.5 < w + z0 and w + z1 < 32, name
        assert u + lo[0] > EDGE and u + hi[0] < PATH, (name, "o desenho no caminho ou no cercado", lo[0], hi[0])


def test_inside_the_house_the_drawing_fits_its_band():
    """Dentro de casa (HomeLayout.Machine) o desenho inteiro cabe na faixa dela, a um palmo da parede, e o nome em cima fica embaixo do teto."""
    layout = open(os.path.join(SHARED, "HomeLayout.luau"), encoding="utf-8").read()
    x, z, yaw, scale = map(float, re.search(r"Machine = \{ X = ([-\d.]+), Z = ([-\d.]+), Yaw = ([-\d.]+), Scale = ([-\d.]+) \}", layout).groups())
    x0, x1, z0, z1 = map(float, re.search(r"\{ X0 = ([-\d.]+), X1 = ([-\d.]+), Z0 = ([-\d.]+), Z1 = ([-\d.]+) \}, -- a máquina de dinheiro", layout).groups())
    wall, roof = map(float, re.search(r"Room = \{ X0 = [-\d.]+, X1 = ([-\d.]+), .*? H = ([-\d.]+) \}", layout).groups())
    studs, up = re.search(r"Home = \{.*?Tag = \{ Studs = \{ [-\d.]+, ([-\d.]+) \}, Up = ([-\d.]+)", CONFIG, re.S).groups()
    assert yaw == 180
    stats = rows()
    for name in NAMES:
        lo, hi = stats[name]["min"], stats[name]["max"]
        assert x0 < x - scale * hi[0] and x - scale * lo[0] < min(x1, wall) - 0.4, (name, "para os lados")
        assert z0 < z - scale * hi[2] and z - scale * lo[2] < z1, (name, "para o fundo")
        assert scale * hi[1] + float(up) + float(studs) / 2 < roof - 2, (name, "o nome no teto")


def test_names_in_both_languages():
    for text in (STRINGS[:STRINGS.index("\ten = {")], STRINGS[STRINGS.index("\ten = {"):]):
        names = dict(re.findall(r'MINT_NAME_(\d+) = "([^"]+)"', text))
        assert set(names) == {str(n) for n in range(1, COUNT + 1)} and len(set(names.values())) == COUNT, names


def test_album_picture_has_every_machine():
    """A imagem do álbum (art/telas3d/maquinas.py): 4 por 4 quadros, um por máquina na ordem delas, cada figurinha inteira dentro do quadro."""
    Image = pytest.importorskip("PIL.Image")
    image = Image.open(os.path.join(AVENIDA, "art", "kit", "toy_maquinas.png")).convert("RGBA")
    assert image.size == (CELL * 4, CELL * 4) and max(image.size) <= 1024  # o Roblox encolhe o que passa de 1024
    seen = set()
    for n in range(16):
        cell = image.crop((n % 4 * CELL, n // 4 * CELL, n % 4 * CELL + CELL, n // 4 * CELL + CELL))
        box = cell.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
        if n >= COUNT:
            assert box is None, "o último quadro fica vazio"
            continue
        assert box and box[2] - box[0] > CELL * 0.5 and box[3] - box[1] > CELL * 0.6, (n + 1, box)
        assert box[0] >= 2 and box[1] >= 2 and box[2] <= CELL - 2 and box[3] <= CELL - 2, (n + 1, box)
        seen.add(cell.tobytes())
    assert len(seen) == COUNT


# ---------------------------------------------------------------- o quintal da base

def test_yard_keeps_the_way_clear():
    """O Quintal4 (o piso da máquina, o dos tesouros, a mesa do plano, o canteiro, as lampadinhas) fica dentro das linhas pintadas e fora do caminho."""
    row = rows()["Quintal4"]
    inner = 30 - bases.LINES["inset"] - bases.LINES["width"]
    assert -inner <= row["min"][0] and row["max"][0] <= inner, (row["min"], row["max"])
    assert row["max"][2] <= bases.LINES["front"] - bases.LINES["width"] and row["min"][1] >= -0.15, row
    Y = bases.YARD
    for u, w, su, sw in list(Y["pads"].values()) + Y["beds"] + Y["links"] + [Y["treasure"], Y["step"]]:
        assert abs(u) - su / 2 >= 4, (u, w, su, sw)
    for u, w in Y["lamps"]:
        assert abs(u) > 5 and w < 32
    # o piso debaixo da máquina, inteira, e a mesa do plano do outro lado do caminho, com lugar para andar em volta
    farm = Y["pads"]["FarmPad"]
    assert abs(farm[0] - bases.MINT[0]) < 1 and farm[1] == bases.MINT[1]
    u, w, rug = Y["table"]
    assert u - rug >= 4 + 5 and u + rug <= inner - 4 and w + rug <= bases.LINES["front"] - 10 and w - rug >= 2, Y["table"]


def _corners():
    """O Config.PlotLook.Corner: por casa, os modelos (nome, x, z, giro, tamanho) e as caixas que colidem, no frame da âncora Farm."""
    block = CONFIG[CONFIG.index("\n\tCorner = {\n"):]
    block = re.sub(r"--.*", "", block[:block.index("\n\t},")])
    out = []
    for piece in block.split("Items = {")[1:]:
        items, bodies = piece.split("Bodies = {")
        out.append(([(name, *_numbers(rest)) for name, rest in re.findall(r'\{ "(\w+)", ([^{}]*)\}', items)],
                    [_numbers(b) for b in re.findall(r"\{([^{}]*)\}", bodies)]))
    return out


def test_the_old_corner_of_the_yard_is_a_little_garden():
    """Com a máquina dentro de casa, o piso dela no quintal ganha um cantinho por casa: só modelos que o jogo já tem, leve, inteiro em cima do piso,
    com a entrada (as pedras que vêm do caminho) livre."""
    stats, corners = rows(), _corners()
    ids = CONFIG[CONFIG.index("Config.Models = {"):]
    pad_u, pad_w, size_u, size_w = bases.YARD["pads"]["FarmPad"]
    x0, x1 = pad_u - size_u / 2 - bases.MINT[0], pad_u + size_u / 2 - bases.MINT[0]
    z0, z1 = pad_w - size_w / 2 - bases.MINT[1], pad_w + size_w / 2 - bases.MINT[1]
    assert len(corners) == 4 and len({tuple(i[0] for i in items) for items, _ in corners}) == 4  # um para cada casa
    for level, (items, bodies) in enumerate(corners, 1):
        assert sum(stats[i[0]]["triangles"] for i in items) <= 4200, level
        for name, x, z, yaw, scale in items:
            assert re.search(rf"\b{name} = \d{{6,}}", ids), (name, "sem modelo no grupo")
            lo, hi, a = stats[name]["min"], stats[name]["max"], math.radians(yaw)
            spots = [(x + scale * (px * math.cos(a) + pz * math.sin(a)), z + scale * (pz * math.cos(a) - px * math.sin(a)))
                     for px in (lo[0], hi[0]) for pz in (lo[2], hi[2])]
            for px, pz in spots:
                assert x0 <= px <= x1 and z0 <= pz <= z1, (level, name, "fora do piso", round(px, 2), round(pz, 2))
            assert not (max(px for px, _ in spots) > 6.2 and min(pz for _, pz in spots) < 2.4 and max(pz for _, pz in spots) > -2.4), (level, name, "na entrada")
        for bx0, bx1, bz0, bz1, top in bodies:
            assert x0 <= bx0 < bx1 <= 6.2 and z0 <= bz0 < bz1 <= z1 and 0 < top < 8, (level, bx0, bx1)
