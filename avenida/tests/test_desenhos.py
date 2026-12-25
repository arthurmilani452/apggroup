"""Os desenhos da senha do dia, do cartão do ladrão e da quadrilha (art/blender/Toucinho.py e Desenhos.py, art/desenhos_*.py): as medidas e os
rótulos que as telas procuram, os tetos de triângulos, nada de verso aparecendo, e as imagens (tamanho, fundo, nome no AssetIds)."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")

# nome: (script, teto de triângulos do arquivo, máximo de peças sem a Pivot)
MODELS = {"BaraoToucinho": ("Toucinho", 4500, 44), "Porquinho": ("Toucinho", 600, 6), "PlacaCartao": ("Desenhos", 250, 4), "BandeiraQuadrilha": ("Desenhos", 300, 5)}
_built = {}


def _build(name):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    if not _built.get(name):
        for m in importlib.import_module(MODELS[name][0]).build():
            _built.setdefault(m.name, []).append(m)
    return _built[name].pop()


def _parts(name):
    return [p for p in rows()[name]["parts"] if p != "Pivot"]


def _labels(name):
    return {p.split("_")[0] for p in _parts(name)}


def _points(m, *labels):
    return [v.co.copy() for g in m.groups.values() if g["label"] != "Pivot" and (not labels or g["label"] in labels) for v in g["bm"].verts]


def _box(points):
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    script, limit, parts = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["triangles"] <= limit and row["triangles"] <= row["drawn"] <= row["limit"], (row["triangles"], row["drawn"], row["limit"])
    assert len(_parts(name)) <= parts and all(len(p.split("_")) in (2, 3) for p in _parts(name)), (len(_parts(name)), _parts(name))
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        ids = f.read().split("Config.Models = {")[1].split("\n}")[0]
    assert re.search(rf"^\t{name} = \d+,", ids, re.M), f"{name} sem linha no Config.Models"


@pytest.mark.parametrize("script", sorted({s for s, _, _ in MODELS.values()}))
def test_script_builds_what_models_json_says(script):
    pytest.importorskip("bpy")
    import build_all

    assert script in build_all.SCRIPTS
    built = importlib.import_module(script).build()
    assert {m.name for m in built} == {n for n, (s, _, _) in MODELS.items() if s == script}
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max", "spin_axes", "slide_axes"):
            assert now.get(key) == row.get(key), (m.name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


def test_pig_measures():
    """O contrato da senha: 5 de largura, 6,5 de altura, em cima do chão, olhando para -Z."""
    lo, hi = _box(_points(_build("BaraoToucinho")))
    assert 4.95 <= hi[0] - lo[0] <= 5.1 and 6.4 <= hi[1] <= 6.5 and -0.01 <= lo[1] <= 0.02, (lo, hi)
    assert hi[2] - lo[2] <= 5.3 and abs(hi[0] + lo[0]) < 0.05 and max(-lo[2], hi[2]) <= 2.7, (lo, hi)


def test_pig_windows():
    """As quatro janelas são lisas, de 0,95, de frente, no mesmo plano, na altura 3, na ordem de quem olha (a 1 é a da esquerda, +X), e nada do
    porco passa na frente delas para quem olha da altura da câmera do jogo."""
    m = _build("BaraoToucinho")
    xs = []
    for i in range(1, 5):
        lo, hi = _box(_points(m, f"Janela{i}"))
        assert abs(hi[0] - lo[0] - 0.95) < 1e-3 and abs(hi[1] - lo[1] - 0.95) < 1e-3 and hi[2] - lo[2] < 1e-3, (i, lo, hi)
        assert abs((lo[1] + hi[1]) / 2 - 3) < 1e-3 and abs(lo[2] + 1.94) < 1e-3, (i, lo, hi)
        xs.append((lo[0] + hi[0]) / 2)
        (g,) = [g for g in m.groups.values() if g["label"] == f"Janela{i}"]
        assert all(f.normal.z < -0.99 for f in g["bm"].faces) or g["bm"].normal_update() is None and all(f.normal.z < -0.99 for f in g["bm"].faces)
    assert xs == sorted(xs, reverse=True) and all(abs(a - b - 1.025) < 1e-3 for a, b in zip(xs, xs[1:])), xs
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    trees = [BVHTree.FromBMesh(g["bm"]) for g in m.groups.values() if not g["label"].startswith(("Janela", "Pivot"))]
    for x in xs:
        for dx in (-0.4, 0, 0.4):
            for dy in (-0.4, 0, 0.4):
                p = Vector((x + dx, 3 + dy, -1.95))
                for olho in ((0, 4.5, -9), (3, 6, -8), (-3, 6, -8)):
                    d = Vector(olho) - p
                    assert not any(t.ray_cast(p, d.normalized(), d.length)[0] for t in trees), (x, dx, dy, olho)


def test_pig_labels_and_joints():
    """O que a tela procura: a barriga que balança, as orelhas, as pálpebras, o focinho, a cartola que voa, o monóculo, o rabo e a chapinha."""
    want = {"Corpo", "Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo", "Placa"} | {f"Janela{i}" for i in range(1, 5)}
    assert _labels("BaraoToucinho") == want
    axes = rows()["BaraoToucinho"]["spin_axes"]
    assert set(axes) == {"Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo"}
    assert axes["OlhoE"]["axis"] == axes["OlhoD"]["axis"] == [1, 0, 0] and axes["OrelhaE"]["axis"] == [0, 0, 1]
    m = _build("BaraoToucinho")
    for label, a in axes.items():  # o ponto do giro fica na peça (ou encostado nela)
        lo, hi = _box(_points(m, label))
        assert all(lo[k] - 0.3 <= a["point"][k] <= hi[k] + 0.3 for k in range(3)), (label, a["point"], lo, hi)
    assert _box(_points(m, "OrelhaE"))[1][0] < 0 < _box(_points(m, "OrelhaD"))[0][0], "E é o lado -X"
    # a chapinha: lisa, de frente, na beirada do pedestal, com lugar para o nome
    lo, hi = _box([v.co for g in m.groups.values() if g["label"] == "Placa" and not g["material"] for v in g["bm"].verts])
    assert hi[0] - lo[0] >= 2.3 and hi[1] - lo[1] >= 0.58 and hi[2] - lo[2] < 1e-3 and lo[1] >= 0.05, (lo, hi)


def test_miniature():
    """A miniatura troca de metal pelo Color_Corpo (o maior pedaço dela) e tem tamanho de estante."""
    lo, hi = _box(_points(_build("Porquinho")))
    assert 1.7 <= hi[1] - lo[1] <= 1.8 and hi[0] - lo[0] <= 1.25 and hi[2] - lo[2] <= 1.25 and -0.01 <= lo[1] <= 0.01, (lo, hi)
    assert _labels("Porquinho") == {"Base", "Corpo", "Fita", "Brilho"} and "Corpo_FFC634_Metal" in _parts("Porquinho")


def test_card_board():
    """A plaquinha do cartão: 2,6 x 1,9, o meio das costas no zero, a face Cartao lisa, de frente, na medida do desenho (512 x 352), e só o prego na
    frente dela, para cima do lugar do cartão (a tela desenha 0,03 na frente da face)."""
    m = _build("PlacaCartao")
    lo, hi = _box(_points(m, "Tabua", "Tabua2"))
    assert abs(hi[0] - lo[0] - 2.6) < 0.02 and abs(hi[1] - lo[1] - 1.9) < 0.01 and abs(hi[2]) < 1e-3 and lo[2] >= -0.3, (lo, hi)
    lo, hi = _box(_points(m, "Cartao"))
    assert abs(hi[0] - 1.03) < 1e-3 and abs(lo[0] + 1.03) < 1e-3 and abs(hi[1] - 0.708) < 1e-3 and abs(lo[1] + 0.708) < 1e-3 and abs(lo[2] + 0.3) < 1e-3, (lo, hi)
    assert abs((hi[0] - lo[0]) / (hi[1] - lo[1]) - 512 / 352) < 0.001
    (g,) = [g for g in m.groups.values() if g["label"] == "Cartao"]
    g["bm"].normal_update()
    front = max(g["bm"].faces, key=lambda f: f.calc_area())
    assert front.normal.z < -0.999 and front.calc_area() > 0.98 * 2.06 * 1.416, "uma face só, virada para a rua"
    assert all(p.y > 0.72 for p in _points(m, "Prego")) and _labels("PlacaCartao") == {"Tabua", "Tabua2", "Cartao", "Prego"}
    lo, hi = _box(_points(m, "Prego"))
    assert lo[0] < 0 < hi[0] and lo[1] < 0.98 < hi[1], "o prego fica onde a plaquinha balança (0; 0,98)"


def test_gang_flag():
    """A bandeira: o mastro no eixo Y com o pé no zero, o pano para o lado -X, liso dos dois lados, e lugar para o emblema no meio dele."""
    m = _build("BandeiraQuadrilha")
    lo, hi = _box(_points(m, "Pano"))
    assert abs(hi[0] - lo[0] - 4.6) < 0.02 and abs(hi[1] - lo[1] - 3.1) < 0.01 and hi[0] < 0 and abs(hi[1] - 10) < 0.01, (lo, hi)
    (g,) = [g for g in m.groups.values() if g["label"] == "Pano"]
    g["bm"].normal_update()
    for side in (-1, 1):  # a tela põe o emblema numa folha encostada na caixa da peça: o pano tem de ser chato, dos dois lados
        flat = [f for f in g["bm"].faces if f.normal.z * side > 0.999]
        assert sum(f.calc_area() for f in flat) > 0.85 * 4.6 * 3.1 and all(abs(v.co.z - side * 0.09) < 1e-3 for f in flat for v in f.verts)
    x, y, r = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.84 * 3.1 / 2
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(g["bm"])
    for k in range(24):
        p = Vector((x + r * math.cos(math.pi * k / 12), y + r * math.sin(math.pi * k / 12), -2))
        assert tree.ray_cast(p, Vector((0, 0, 1)))[0] is not None, "o emblema cabe no pano, longe do rabo de andorinha"
    lo, hi = _box(_points(m, "Mastro"))
    assert abs(lo[1]) < 1e-3 and 10.2 < hi[1] < 10.5 and abs(hi[0] + lo[0]) < 0.05 and "Pano_F4F1EA" in _parts("BandeiraQuadrilha")
    assert rows()["BandeiraQuadrilha"]["spin_axes"]["Pano"]["axis"] == [0, 1, 0]


def _ball(rng):
    z = rng.uniform(-1, 1)
    a = rng.uniform(0, 2 * math.pi)
    return (math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_solid_from_where_people_look(name):
    """O verso de uma face é um buraco no Roblox: de fora, na altura de gente, quase nenhum raio pode bater nele."""
    m = _build(name)  # antes do mathutils, que só existe depois do bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    points, faces = [], []
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        g["bm"].verts.index_update()
        n = len(points)
        points += [v.co.copy() for v in g["bm"].verts]
        faces += [[n + v.index for v in f.verts] for f in g["bm"].faces]
    tree = BVHTree.FromPolygons(points, faces, epsilon=0.0)
    lo, hi = _box(points)
    mid, r = Vector([(a + b) / 2 for a, b in zip(lo, hi)]), max(hi[k] - lo[k] for k in range(3))
    rng, back, hits = random.Random(7), 0, 0
    for _ in range(6000):
        d = Vector(_ball(rng))
        d.y = abs(d.y) * 0.9 - 0.05  # de quem está em pé perto dele, um pouco de baixo até o alto
        eye = mid + d.normalized() * r * 2
        aim = Vector([rng.uniform(a, b) for a, b in zip(lo, hi)])
        p, n, _, _ = tree.ray_cast(eye, (aim - eye).normalized())
        if p is not None:
            hits += 1
            back += n.dot(aim - eye) > 0
    # a bandeira é só o mastro na maior parte da caixa dela: menos raios acertam
    assert hits > (1500 if name == "BandeiraQuadrilha" else 2500) and back <= hits * 0.006, (hits, back)


# ------------------------------------------------------------------------------------------------------------------------------ as imagens

ICONS = os.path.join(HERE, "..", "art", "icons")
SENHA = ("SenhaCoxinha", "SenhaPastel", "SenhaPombo", "SenhaDiamante", "SenhaChave", "SenhaColher", "SenhaMascara", "SenhaNota")
TABS = ("Quadrilha", "BauQuadrilha", "BauQuadrilhaAberto", "MeuCartao", "SenhaDoDia", "Vinganca", "DonoDaRua")  # as abas e os avisos
TRANSPARENT = {n: (256, 256) for n in SENHA + TABS}  # nome: tamanho (fundo transparente, o desenho no meio)


def _image(name):
    from PIL import Image

    return Image.open(os.path.join(ICONS, name + ".png"))


def _in_asset_ids(name):
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        return re.search(rf'^\t{name} = "(rbxassetid://\d+)?",', f.read(), re.M) is not None


@pytest.mark.parametrize("name", sorted(TRANSPARENT))
def test_drawing(name):
    im = _image(name)
    w, h = TRANSPARENT[name]
    assert im.size == (w, h) and im.mode == "RGBA", (im.size, im.mode)
    alpha = im.getchannel("A")
    assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))), "os cantos são transparentes"
    x0, y0, x1, y1 = alpha.point(lambda a: 255 if a > 127 else 0).getbbox()
    assert max((x1 - x0) / w, (y1 - y0) / h) >= 0.8 and min(x0, y0, w - x1, h - y1) >= 2, "o desenho enche o quadro sem encostar na beirada"
    assert _in_asset_ids(name), f"{name} sem linha no AssetIds"


def test_code_signs_differ_without_colour():
    """Tem criança que não distingue cores: em preto e branco e com 40 pixels, cada desenho da senha é outro desenho, na forma e nos tons."""
    import itertools

    from PIL import Image, ImageChops, ImageStat

    small = {}
    for name in SENHA:
        im = _image(name).convert("RGBA")
        tile = Image.new("RGBA", im.size, (255, 248, 230, 255))
        tile.alpha_composite(im)
        small[name] = (tile.convert("L").resize((40, 40), Image.LANCZOS), im.getchannel("A").resize((40, 40), Image.LANCZOS).point(lambda a: 255 if a > 127 else 0))
    for a, b in itertools.combinations(SENHA, 2):
        (tone_a, shape_a), (tone_b, shape_b) = small[a], small[b]
        difference = ImageStat.Stat(ImageChops.difference(tone_a, tone_b)).mean[0]
        same = ImageStat.Stat(ImageChops.darker(shape_a, shape_b)).sum[0] / ImageStat.Stat(ImageChops.lighter(shape_a, shape_b)).sum[0]
        assert difference >= 32 and same <= 0.78, (a, b, round(difference, 1), round(same, 2))


# os cartões do ladrão, na ordem do Config.Card.Styles
CARDS = tuple("Marca" + n for n in ("Pombo", "Coxinha", "Capivara", "Raio", "Coroa", "Fantasma", "Porco", "Sol", "Tatu", "Gato", "Fogo", "Diamante"))
CARD, NAME, CORNER = (512, 352), (56, 268, 400, 58), 44  # o tamanho, o lugar do nome (x, y, largura, altura) e o canto: os do Shared/CardLook.luau


@pytest.mark.parametrize("name", CARDS)
def test_card(name):
    """O cartão inteiro: 512 x 352, cantos redondos, sem buraco no meio, e a etiqueta do nome lisa e clara (a tela escreve com letra escura)."""
    im = _image(name)
    assert im.size == CARD and im.mode == "RGBA" and _in_asset_ids(name), (name, im.size, im.mode)
    alpha = im.getchannel("A")
    w, h = CARD
    assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (6, 6)))
    assert alpha.crop((0, CORNER, w, h - CORNER)).getextrema()[0] == 255 and alpha.crop((CORNER, 0, w - CORNER, h)).getextrema()[0] == 255
    x, y, a, b = NAME
    label = im.convert("RGB").crop((x, y, x + a, y + b))
    assert all(lo >= 225 and hi - lo <= 6 for lo, hi in label.getextrema()), label.getextrema()


def test_cards_are_twelve_different_cards():
    """De longe (64 pixels, na plaquinha do outro lado da rua) cada cartão é outro: nas cores e também em preto e branco."""
    import itertools

    from PIL import Image, ImageChops, ImageStat

    def far(name, mode):
        tile = Image.new("RGBA", CARD, (110, 67, 38, 255))
        tile.alpha_composite(_image(name))
        return tile.crop((0, 0, 512, 262)).convert(mode).resize((64, 33), Image.LANCZOS)
    colour, grey = {n: far(n, "RGB") for n in CARDS}, {n: far(n, "L") for n in CARDS}
    for a, b in itertools.combinations(CARDS, 2):
        in_colour = sum(ImageStat.Stat(ImageChops.difference(colour[a], colour[b])).mean) / 3
        in_grey = ImageStat.Stat(ImageChops.difference(grey[a], grey[b])).mean[0]
        assert in_colour >= 30 and in_grey >= 18, (a, b, round(in_colour, 1), round(in_grey, 1))


def test_golden_frame():
    """A moldura de quem é dono da avenida: a beirada inteira de ouro, e o bicho e o nome aparecendo inteiros por dentro dela."""
    im = _image("MarcaMoldura")
    assert im.size == CARD and im.mode == "RGBA" and _in_asset_ids("MarcaMoldura")
    alpha = im.getchannel("A")
    x, y, a, b = NAME
    assert alpha.crop((x, y, x + a, y + b)).getextrema()[1] <= 2, "nada em cima do nome"
    assert alpha.crop((120, 36, 470, 256)).getextrema()[1] <= 2, "nada em cima do bicho"
    for p in [(x, y) for x in range(60, 460, 20) for y in (8, 343)] + [(x, y) for y in range(80, 290, 20) for x in (8, 503)]:
        r, g, b, o = im.getpixel(p)
        assert o == 255 and r > 180 and g > 100 and b < 140, (p, r, g, b, o)


# na ordem do Config.Gang.Emblems: o jogo escolhe a forma do fundo por ela, (posição - 1) % 3 + 1
EMBLEMS = ("Pombo", "Capivara", "Tatu", "Gato", "Coxinha", "Mascara", "Chave", "Raio", "Colher", "Porco", "Coroa", "Caveira")
PATCH = (512, 512)


@pytest.mark.parametrize("shape", (1, 2, 3))
def test_emblem_backdrop(shape):
    """O fundo do emblema: cinza puro (a cor do bando multiplica), claro no miolo, com o contorno escuro e a volta inteira dentro da imagem."""
    im = _image(f"EmblemaFundo{shape}")
    assert im.size == PATCH and im.mode == "RGBA" and _in_asset_ids(f"EmblemaFundo{shape}")
    r, g, b, alpha = im.split()
    assert r.tobytes() == g.tobytes() == b.tobytes(), "só cinza"
    assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
    x0, y0, x1, y1 = alpha.point(lambda a: 255 if a > 8 else 0).getbbox()
    assert min(x0, y0, 512 - x1, 512 - y1) >= 1 and min(x1 - x0, y1 - y0) >= 496, (x0, y0, x1, y1)
    assert alpha.crop((156, 156, 356, 356)).getextrema()[0] == 255
    assert r.crop((156, 156, 356, 356)).getextrema()[0] >= 180, "o miolo escuro apaga a cor do bando"


@pytest.mark.parametrize("name", EMBLEMS)
def test_emblem(name):
    """O emblema: branco, cinza e tinta (nenhuma cor), grande, sem sair da forma de fundo dele."""
    from PIL import ImageChops, ImageStat

    im = _image("Emblema" + name)
    assert im.size == PATCH and im.mode == "RGBA" and _in_asset_ids("Emblema" + name)
    alpha = im.getchannel("A")
    body = alpha.point(lambda a: 255 if a > 200 else 0)
    r, g, b = im.convert("RGB").split()
    high, low = ImageChops.lighter(ImageChops.lighter(r, g), b), ImageChops.darker(ImageChops.darker(r, g), b)
    assert ImageStat.Stat(ImageChops.subtract(high, low), body).mean[0] <= 14, "tem cor no emblema"
    light = ImageStat.Stat(im.convert("L").point(lambda v: 255 if v > 170 else 0), body).mean[0] / 255
    assert light >= 0.3, f"pouca parte clara ({light:.2f}): some em cima do fundo"
    x0, y0, x1, y1 = body.getbbox()
    assert max(x1 - x0, y1 - y0) >= 0.6 * 512 and ImageStat.Stat(body).mean[0] / 255 >= 0.15, "pequeno demais"
    back = _image(f"EmblemaFundo{EMBLEMS.index(name) % 3 + 1}").getchannel("A").point(lambda a: 255 if a > 200 else 0)
    out = ImageStat.Stat(ImageChops.subtract(body, back)).sum[0] / ImageStat.Stat(body).sum[0]
    assert out <= 0.01, f"{out:.1%} do desenho fora do remendo"


def test_emblems_are_twelve_different_emblems():
    """Numa etiqueta de 40 pixels, em preto e branco e com a mesma cor de fundo, cada emblema ainda é outro."""
    import itertools

    from PIL import Image, ImageChops, ImageStat

    far = {}
    for i, name in enumerate(EMBLEMS):
        tile = Image.new("RGBA", PATCH, (128, 128, 128, 255))
        tile.alpha_composite(_image("Emblema" + name))
        far[name] = tile.convert("L").resize((40, 40), Image.LANCZOS)
    for a, b in itertools.combinations(EMBLEMS, 2):
        apart = ImageStat.Stat(ImageChops.difference(far[a], far[b])).mean[0]
        assert apart >= 17, (a, b, round(apart, 1))
