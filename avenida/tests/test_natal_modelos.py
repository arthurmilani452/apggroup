"""Os modelos do Natal (art/blender/Natal.py, plano 2026-12-23-avenida-natal, frente A): as medidas, os tetos de triângulos, as lâmpadas
em Luz1, Luz2 e Luz3, o lado de +Z da base livre para o Ladrão Noel, a barriga do varal, a origem do gorro, nada de face que ninguém vê
nem de verso aparecendo, os ícones e os sons (art/sons/natal.py). Os nomes no Config.Models são de quem monta a praça."""
import importlib
import importlib.util
import math
import os
import random
import shutil
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)

# nome: (teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"ArvoreNatal": (13000, 16), "VaralNatal": (450, 5), "BengalaDoce": (420, 4), "BonecoNeve": (1100, 10), "LadraoNoel": (3500, 14),
          "GorroNatal": (200, 2)}
LUZES = ("Luz1", "Luz2", "Luz3")
ICONS = ("presente", "noel")
_built = {}


def _build(name):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    if not _built.get(name):
        for m in importlib.import_module("Natal").build():
            _built.setdefault(m.name, []).append(m)
    return _built[name].pop()


def _parts(name):
    return [p for p in rows()[name]["parts"] if p != "Pivot"]


def _points(m, *labels, but=()):
    """Os vértices desenhados (studs) dos grupos com um destes rótulos (nenhum: todos), menos a Pivot."""
    return [v.co for g in m.groups.values() if g["label"] != "Pivot" and (not labels or g["labels"] & set(labels)) and g["label"] not in but
            for v in g["bm"].verts]


def _shapes(m, label):
    """As formas soltas de um rótulo: uma lista de pontos por lâmpada."""
    out = []
    bm = next(g["bm"] for g in m.groups.values() if g["label"] == label)
    seen = set()
    for v in bm.verts:
        if v in seen:
            continue
        shape, todo = [], [v]
        seen.add(v)
        while todo:
            w = todo.pop()
            shape.append(w.co.copy())
            for e in w.link_edges:
                o = e.other_vert(w)
                if o not in seen:
                    seen.add(o)
                    todo.append(o)
        out.append(shape)
    return out


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    limit, parts = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py Natal)"
    assert row["script"] == "Natal.py" and row["pivot"] is True and "Pivot" in row["parts"]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    assert len(_parts(name)) <= parts and all(len(p.split("_")) in (2, 3) for p in _parts(name)), _parts(name)
    assert row["part_centers"]["Pivot"] == [0, 0, 0]


def test_script_builds_what_models_json_says():
    pytest.importorskip("bpy")
    import build_all

    assert "Natal" in build_all.SCRIPTS
    built = importlib.import_module("Natal").build()
    assert {m.name for m in built} == set(MODELS)
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (m.name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


@pytest.mark.parametrize("name", ["ArvoreNatal", "VaralNatal"])
def test_lamps_in_three_neon_parts(name):
    """Luz1, Luz2 e Luz3: cada uma numa peça de Neon só, de cor própria, com lâmpadas parecidas em número e espalhadas."""
    lamps = {label: [p for p in _parts(name) if p.startswith(label + "_")] for label in LUZES}
    assert all(len(v) == 1 and v[0].endswith("_Neon") for v in lamps.values()), lamps
    assert len({v[0].split("_")[1] for v in lamps.values()}) == 3
    m = _build(name)
    for g in m.groups.values():
        if g["label"] in LUZES:
            assert g["labels"] == {g["label"]}, "a lâmpada não divide a peça com mais nada"
    counts = [len(_shapes(m, label)) for label in LUZES]
    assert max(counts) - min(counts) <= 1 and sum(counts) == (14 if name == "VaralNatal" else 45), counts


def test_tree_measures():
    """A base de 22 com o topo liso em y = 1, o tronco em 3 de largura até y = 6, a folha de 6,6 a 33 com até 8,5 de raio e a estrela até 38."""
    m = _build("ArvoreNatal")
    row = rows()["ArvoreNatal"]
    assert abs(row["size"][0] - 22) <= 0.05 and abs(row["size"][2] - 22) <= 0.05 and abs(row["max"][1] - 38) <= 0.05, row["size"]
    trunk = _points(m, "Tronco")
    assert max(math.hypot(p.x, p.z) for p in trunk if p.y <= 6) <= 1.5 and max(p.y for p in trunk) > 6.6
    leaf = _points(m, "Folha")
    assert 6.5 <= min(p.y for p in leaf) <= 6.8 and 32.5 <= max(p.y for p in leaf) <= 33.1
    assert 8.3 <= max(math.hypot(p.x, p.z) for p in leaf) <= 8.55
    # quem passa embaixo da saia tem 4,5 livres em cima da base: nem as lâmpadas penduradas descem até ali
    assert min(p.y for p in _points(m, "Folha", "Avesso", *LUZES)) >= 5.5
    # a estrela: a moldura dourada gorda e, em relevo dos dois lados, a de Neon, que não é das que piscam
    gold = [p for p in _points(m, "Estrela") if p.y > 33.5]
    glow = _points(m, "EstrelaBrilho")
    assert max(p.z for p in gold) >= 0.65 and min(p.z for p in gold) <= -0.65
    assert max(p.z for p in glow) >= 0.9 and min(p.z for p in glow) <= -0.9
    assert [p for p in _parts("ArvoreNatal") if p.startswith("EstrelaBrilho_")] == ["EstrelaBrilho_FFE066_Neon"]


def test_tree_top_of_the_base_is_flat_and_free_towards_plus_z():
    """O topo da base é liso em y = 1 e o setor de 50 graus em volta de +Z está livre de presentes, do montinho do tronco até a beirada
    (é onde fica o Ladrão Noel); fora dele, os presentes ficam em cima da base."""
    m = _build("ArvoreNatal")
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    trees = [BVHTree.FromBMesh(g["bm"]) for g in m.groups.values() if g["label"] != "Pivot"]

    def top(x, z):
        return max(h[0].y for h in (t.ray_cast(Vector((x, 5.5, z)), Vector((0, -1, 0))) for t in trees) if h[0] is not None)

    for deg in range(-25, 26, 5):
        for r in (4.0, 5.0, 6.0, 7.0, 8.2, 9.0, 10.0, 10.5):
            a = math.radians(deg)
            y = top(r * math.sin(a), r * math.cos(a))
            assert abs(y - 1.0) <= 0.02, (deg, r, y)
    tall = [p for p in _points(m, but=("Tronco", "Avesso", *LUZES)) if 1.1 < p.y < 5.4 and math.hypot(p.x, p.z) > 3.6]
    assert len(tall) > 400
    assert min(abs(math.degrees(math.atan2(p.x, p.z))) for p in tall) >= 25
    assert max(math.hypot(p.x, p.z) for p in tall) <= 10.5
    assert len({int(math.degrees(math.atan2(p.x, p.z)) // 40) for p in tall}) >= 7, "presentes em toda a volta"


def test_string_of_lights_sags():
    """O fio vai de (1,2; 31; 0) a (41,6; 10; 0) com barriga suave, e nada desce de 9,5."""
    m = _build("VaralNatal")
    wire = _points(m, "Fio")
    ends = min(wire, key=lambda p: p.x), max(wire, key=lambda p: p.x)
    assert math.dist(ends[0], (1.2, 31, 0)) <= 0.12 and math.dist(ends[1], (41.6, 10, 0)) <= 0.12, ends
    assert min(p.y for p in _points(m)) >= 9.5
    assert max(abs(p.z) for p in _points(m)) <= 0.4
    sag = [31 - 21 * (p.x - 1.2) / 40.4 - p.y for p in wire]
    assert 3.0 <= max(sag) <= 6.0 and min(sag) >= -0.15, (min(sag), max(sag))
    # as lâmpadas penduradas no fio, em distâncias iguais
    xs = sorted(sum(p.x for p in s) / len(s) for label in LUZES for s in _shapes(m, label))
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    assert len(xs) == 14 and max(gaps) - min(gaps) <= 0.1, gaps


def test_small_ones_measure():
    size = {n: rows()[n] for n in MODELS}
    assert abs(size["BengalaDoce"]["max"][1] - 6.0) <= 0.1
    assert abs(size["BonecoNeve"]["max"][1] - 5.5) <= 0.1
    assert abs(size["LadraoNoel"]["max"][1] - 5.2) <= 0.1
    for n in ("BengalaDoce", "BonecoNeve", "LadraoNoel"):  # em pé no chão
        assert -0.06 <= size[n]["min"][1] <= 0.0, n
        assert abs(min(p.y for p in _points(_build(n)))) <= 0.02, n
    stripes = {p.split("_")[1] for p in _parts("BengalaDoce") if p.startswith("Bengala_")}
    assert len(stripes) == 2, "vermelho e branco"


def test_hat_sits_on_the_head():
    """1 stud de largura na barra e a Pivot no meio dela."""
    m = _build("GorroNatal")
    brim = [p for p in _points(m) if p.y <= 0.1 and math.hypot(p.x, p.z) <= 0.6]
    for axis in (0, 2):
        lo, hi = min(p[axis] for p in brim), max(p[axis] for p in brim)
        assert abs(hi - lo - 1.0) <= 0.05 and abs(hi + lo) <= 0.02, (axis, lo, hi)
    low, high = min(p.y for p in brim), max(p.y for p in brim)
    assert abs(low + high) <= 0.03, "a barra fica metade para cima e metade para baixo da Pivot"


def test_thief_santa_is_the_mascot():
    """A máscara de ladrão, o saco nas costas (+Z) com o $ e o presente estendido na frente (-Z), na mão de +X, sem tapar o rosto."""
    m = _build("LadraoNoel")
    labels = set().union(*(g["labels"] for g in m.groups.values()))
    assert {"Mascara", "Olho", "Nariz", "Casaco", "Pele", "Saco", "Cifrao", "Presente", "Fita"} <= labels, labels
    centers = {p.split("_")[0]: c for p, c in rows()["LadraoNoel"]["part_centers"].items()}
    assert centers["Saco"][2] > 1.0 and centers["Olho"][2] < -0.9
    gift = [v.co for g in m.groups.values() if g["label"] == "Presente" for v in g["bm"].verts if v.co.z < -0.7]
    assert gift and min(p.x for p in gift) > 0.6 and min(p.z for p in gift) < -1.5
    eyes = _points(m, "Olho")
    assert max(p.y for p in gift) < min(p.y for p in eyes if p.y > 3.1)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    """O modelo exportado não tem face que ninguém vê e, de fora, quase nenhum raio dá no verso de uma face (o Roblox não desenha o
    verso: ali apareceria um buraco)."""
    m = _build(name)
    import hidden
    from mathutils import Vector

    objects = m.realize()
    m.lighten(objects)
    count = sum(len(o.data.polygons) for o in objects)
    assert abs(count - rows()[name]["triangles"]) <= max(3, 0.005 * count), (count, rows()[name]["triangles"])
    triangles = [tuple(o.data.vertices[i].co.copy() for i in p.vertices) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    soup = hidden.Soup(triangles)
    lo = Vector([min(p[k] for p in soup.points) for k in range(3)])
    hi = Vector([max(p[k] for p in soup.points) for k in range(3)])
    rng, back, total = random.Random(7), [], 0
    for _ in range(9000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        if hidden.on_floor(name):
            way.z = abs(way.z)  # ninguém olha por baixo do que fica no chão
        eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
        a, b, c = triangles[rng.randrange(len(triangles))]
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = soup.tree.ray_cast(eye, look)
        if where is None:
            continue
        total += 1
        if look.dot(soup.normals[index]) > 0.02:
            back.append(tuple(round(k, 2) for k in where))
    # o que sobra é de raspão, por trás do $ e do brilho dos olhos, que são faces soltas a centésimos da superfície
    assert total > 8000 and len(back) <= 0.003 * total, f"{len(back)} de {total} raios no verso: {back[:12]}"


@pytest.mark.parametrize("name", sorted(MODELS))
def test_preview_renders(name, tmp_path):
    m = _build(name)
    import lowpoly as lp
    from PIL import Image

    m.realize()
    path = str(tmp_path / f"{name}.png")
    lp.render_preview(path, m.view, size=96)
    with Image.open(path) as im:
        assert im.size == (96, 96)
        # o varal é um fio fino: poucos pontos da foto
        assert len(im.convert("RGB").getcolors(96 * 96)) > (60 if name == "VaralNatal" else 200), "a prévia saiu vazia"


@pytest.mark.parametrize("name", ICONS)
def test_icons(name):
    """Os ícones do evento: 512 x 512, fundo transparente, o desenho inteiro dentro do quadro."""
    from PIL import Image

    with Image.open(os.path.join(HERE, "..", "art", "icons", name + ".png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 400


# ---------------------------------------------------------------- os sons
SONS = os.path.join(HERE, "..", "art", "sons")
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _load_sounds():
    """O natal.py importa o make e o ui da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    before, path = {n: sys.modules.get(n) for n in ("make", "ui")}, list(sys.path)
    try:
        for name in ("make", "ui", "natal"):
            spec = importlib.util.spec_from_file_location(name if name != "natal" else "sons_natal", os.path.join(SONS, name + ".py"))
            module = importlib.util.module_from_spec(spec)
            if name != "natal":
                sys.modules[name] = module
            spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = path
        for name, old in before.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


sons = _load_sounds()


def _sound(name):
    return sons.make.decode(os.path.join(SONS, "natal", name + ".ogg"))


@needs_ffmpeg
@pytest.mark.parametrize("name, target, shortest, longest", [("presente", -24, 0.8, 1.6), ("caixinha", -30, 16, 24)])
def test_sound_length_and_loudness(name, target, shortest, longest):
    assert sorted(os.listdir(os.path.join(SONS, "natal"))) == sorted(n + ".ogg" for n in sons.SOUNDS) == ["caixinha.ogg", "presente.ogg"]
    x = _sound(name)
    got, seconds = sons.make.measure(x), len(x) / sons.RATE
    assert shortest <= seconds <= longest, seconds
    assert abs(got["I"] - target) <= 1.0 and got["TP"] <= -5.5, got


@needs_ffmpeg
def test_gift_sound_starts_and_ends_quiet():
    x = _sound("presente")
    assert x.shape[1] == 1 and np.max(np.abs(x[-200:])) < 0.004 and abs(x[0, 0]) < 0.01


@needs_ffmpeg
def test_music_box_loop_has_no_seam():
    """16 compassos exatos em estéreo; na volta, o salto é menor que os saltos comuns do próprio som e o volume não muda."""
    x = _sound("caixinha")
    assert x.shape == (sons.BARS * 4 * sons.BEAT, 2)
    jump, usual, change = sons.seam(x)
    assert jump <= usual and abs(change) <= 1.5, (jump, usual, change)


@needs_ffmpeg
def test_music_box_plays_the_tune():
    """Em cada nota da melodia, a frequência dela está entre as fortes do trecho: o arquivo toca a partitura do natal.py."""
    x = _sound("caixinha").mean(axis=1)
    assert len(sons.tune()) == 51 and len(sons.HARMONY.split()) == sons.BARS
    for beat, name in sons.tune():
        start = int(sons.LEAD * sons.RATE + beat * sons.BEAT) + 400
        part = np.take(x, np.arange(start, start + 7000), mode="wrap") * np.hanning(7000)
        spectrum, f = np.abs(np.fft.rfft(part, 1 << 16)), np.fft.rfftfreq(1 << 16, 1 / sons.RATE)
        high = (f > 740) & (f < 1300)
        assert abs(f[high][np.argmax(spectrum[high])] / sons.frequency(name) - 1) < 0.02, (beat, name)
