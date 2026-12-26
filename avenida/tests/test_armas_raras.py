"""Os oito visuais raros das armas (art/blender/ArmasRaras.py): só a cara muda. A mesma pega, o mesmo eixo e a ponta perto da ponta da arma base; o teto de
triângulos; os rótulos do estilingue; uma silhueta bem diferente da outra; nada de verso aparecendo; as figurinhas e os sons."""
import importlib
import importlib.util
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_solid, labels, near, parts, points, rows  # noqa: E402

TETO, PECAS = 4500, 24
# modelo: (arma base, raridade), na ordem das figurinhas (rara_1 a rara_8)
RARAS = {
    "RaraPastel": ("Chinelo", "Raro"), "RaraPicole": ("TacoMadeira", "Raro"), "RaraBrasa": ("Chinelo", "Epico"), "RaraCabra": ("PeDeCabra", "Lendario"),
    "RaraGalaxia": ("Estilingue", "Epico"), "RaraCuco": ("TacoAluminio", "Epico"), "RaraArara": ("Pistola", "Lendario"), "RaraPorco": ("TacoAluminio", "Lendario"),
}
MODELS = {n: ("ArmasRaras", TETO, PECAS) for n in RARAS}
LONGE = 0.45  # o quanto a ponta do efeito pode passar da ponta da base
DE_PE = ("TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio")  # o cabo em pé, a pega na origem
# o meio da mão e o raio do cabo da base (o WeaponMoves escorrega a mão 0,3 para cima no pé de cabra: o Slip do WeaponKits)
PALMA = {"TacoMadeira": (0.0, 0.168), "PeDeCabra": (0.3, 0.15), "Estilingue": (0.0, 0.175), "TacoAluminio": (0.0, 0.178)}


def feito(name):
    return build(name, MODELS)


def _shared(name):
    with open(os.path.join(SHARED, name), encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("name", sorted(RARAS))
def test_stats(name):
    """O que vai para o Roblox: até 4.500 triângulos, sem Vidro, e o lugar da ID (0 até o dono enviar)."""
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py ArmasRaras)"
    assert row["script"] == "ArmasRaras.py" and row["limit"] == TETO and row["triangles"] <= row["drawn"] <= TETO, (row["drawn"], row["triangles"])
    assert "Pivot" not in row["parts"]  # arma não tem: a pega é a origem
    assert len(parts(name)) <= PECAS and all(re.fullmatch(r"[A-Za-z]+_[0-9A-F]{6}(_Neon|_Metal)?", p) for p in parts(name)), parts(name)
    block = _shared("Config.luau").split("Config.Models = {")[1].split("\n}")[0]
    assert re.search(rf"^\t{name} = \d+,", block, re.M), f"{name} falta no Config.Models"


def test_script_builds_what_models_json_says():
    pytest.importorskip("bpy")
    import build_all
    from test_blender_models import BLENDER

    assert "ArmasRaras" in build_all.SCRIPTS
    script = importlib.import_module("ArmasRaras")
    assert script.BASE == {n: base for n, (base, _) in RARAS.items()} and script.RARIDADE == {n: kind for n, (_, kind) in RARAS.items()}
    built = script.build()
    assert [m.name for m in built] == list(RARAS)
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max", "spin_axes"):
            assert now.get(key) == row.get(key), (m.name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


@pytest.mark.parametrize("name", sorted(RARAS))
def test_light_and_solid(name):
    check_solid(name, feito(name))


@pytest.mark.parametrize("name", sorted(RARAS))
def test_tip_stays_near_the_base_weapon(name):
    """O golpe, o tiro e o efeito saem da ponta da arma base: a cara nova não passa muito dela, nem fica curta demais."""
    base, _ = RARAS[name]
    mine, theirs = rows()[name], rows()[base]
    if base in DE_PE:
        tip, want = mine["max"][1], theirs["max"][1]
        assert mine["size"][1] == max(mine["size"]), "em pé, no eixo Y"
        assert abs(mine["min"][1] - theirs["min"][1]) <= 0.3, "o cabo acaba onde o da base acaba"
    else:
        tip, want = -mine["min"][2], -theirs["min"][2]
        assert mine["size"][2] == max(mine["size"]), "deitada, apontando para -Z"
    assert want - 0.2 <= tip <= want + LONGE, (tip, want)


@pytest.mark.parametrize("name", [n for n, (base, _) in RARAS.items() if base in DE_PE])
def test_the_hand_closes_on_the_same_handle(name):
    """Dentro da palma (0,45 stud de cabo) a grossura é a do cabo da base, em toda a volta; logo acima e logo abaixo, nada que entre nos dedos ou no pulso."""
    base, _ = RARAS[name]
    middle, radius = PALMA[base]
    m = feito(name)
    skin = _surface(m)
    ring = [p for p in skin if abs(p.y - middle) <= 0.22]
    assert len(ring) > 200
    assert max(math.hypot(p.x, p.z) for p in skin if abs(p.y - middle) <= 0.33) <= radius + 0.09
    if name == "RaraPicole":  # o palito é chato como o de verdade: a mesma grossura de lado a lado, mais fino na frente
        lo, hi = box(ring)
        assert abs(hi[0] - radius - 0.03) <= 0.07 and abs(lo[0] + radius + 0.03) <= 0.07 and 0.1 <= hi[2] <= radius + 0.03 and 0.1 <= -lo[2] <= radius + 0.03, (lo, hi)
        return
    far = [math.hypot(p.x, p.z) for p in ring]
    assert max(far) <= radius + 0.06, (max(far), radius)
    for k in range(8):  # não falta cabo de lado nenhum
        side = [math.hypot(p.x, p.z) for p in ring if int((math.atan2(p.z, p.x) + math.pi) / (2 * math.pi) * 8) % 8 == k]
        assert side and max(side) >= radius - 0.06, (k, side and max(side))


def test_the_hand_closes_on_the_slippers():
    """O chinelo e o pastel são seguros pelo calcanhar (a mão fica em z = +0,55): ali eles têm a grossura do chinelo de sempre."""
    lo, hi = box([p for p in _surface(feito("RaraBrasa")) if abs(p.z - 0.55) <= 0.2])
    assert hi[1] - lo[1] <= 0.36 and -0.2 <= lo[1] and hi[0] - lo[0] <= 0.96, (lo, hi)
    lo, hi = box([p for p in _surface(feito("RaraPastel")) if abs(p.z - 0.55) <= 0.12])
    assert hi[1] - lo[1] <= 0.36 and hi[0] - lo[0] <= 0.96, (lo, hi)


def test_the_hand_closes_on_the_macaw_perch():
    """O cabo da arara é o da pistola: a mesma largura, a mesma inclinação e nada das garras onde os dedos fecham."""
    m = feito("RaraArara")
    lo, hi = box([p for p in _surface(m, lambda label: label != "Ouro") if -0.35 <= p.y <= 0.2])
    assert near((lo[0], hi[0]), (-0.25, 0.25), 0.05) and lo[2] >= -0.25 and hi[2] <= 0.52, (lo, hi)
    # o gatilho: só o aro de ouro, fino, na frente dos dedos
    lo, hi = box([p for p in _surface(m, lambda label: label == "Ouro") if -0.3 <= p.y <= 0.2])
    assert hi[2] <= -0.15 and max(-lo[0], hi[0]) <= 0.08, (lo, hi)


def test_slingshot_parts_that_the_game_hides():
    """O WeaponFX esconde Band, Pouch e Stone e estica o elástico dele entre as pontas da forquilha (o Fork do WeaponKits)."""
    m = feito("RaraGalaxia")
    assert {"Band", "Pouch", "Stone"} <= labels("RaraGalaxia")
    fork = [[float(v) for v in p] for p in re.findall(r"\{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}", re.search(r"Fork = \{(.*?)\} \}", _shared("WeaponKits.luau")).group(0))]
    assert len(fork) == 2
    solid = [p for p in _surface(m, lambda label: label not in ("Band", "Pouch", "Stone"))]
    for x, y, z in fork:
        assert min(math.dist(p, (x, y, z)) for p in solid) <= 0.2, "o elástico nasce no braço da forquilha"
        band = points(m, "Band")
        assert min(math.dist(p, (x, y, z)) for p in band) <= 0.22, "o elástico parado também"
    # quando os três somem, não sobra pedra, anel nem bolsa: nada mais mora entre os braços
    left = [p for p in solid if abs(p.x) < 0.25 and p.y > 1.25]
    assert not left, left[:4]
    lo, hi = box(points(m, "Stone"))
    assert abs(lo[0] + hi[0]) / 2 <= 0.06 and near([(a + b) / 2 for a, b in zip(lo, hi)], rows()["Estilingue"]["part_centers"][_stone()], 0.12), (lo, hi)


def _stone():
    return next(p for p in rows()["Estilingue"]["parts"] if p.startswith("Stone"))


def test_moving_parts():
    """O que a cena mexe: o cuco entra e sai da casinha com a mola, as asas da arara abrem do ombro."""
    cuco, arara = rows()["RaraCuco"]["spin_axes"], rows()["RaraArara"]["spin_axes"]
    assert set(cuco) == {"Cuco", "Mola"} and cuco["Cuco"] == cuco["Mola"] and set(arara) == {"AsaD", "AsaE"}
    d, e = arara["AsaD"]["point"], arara["AsaE"]["point"]
    assert d[0] > 0 > e[0] and near((-d[0], *d[1:]), e, 1e-6)
    m = feito("RaraCuco")
    # 0,75 para trás: o passarinho inteiro cabe dentro da casinha, sem furar o telhado nem o fundo
    lo, hi = box(points(m, "Cuco"))
    casa_lo, casa_hi = box(points(m, "Cabo", "Telha", "Vao"))
    assert lo[2] + 0.75 >= -0.85 and hi[2] + 0.75 <= casa_hi[2], (lo, hi, casa_hi)
    assert casa_lo[0] < lo[0] and hi[0] < casa_hi[0] and hi[1] < casa_hi[1]


# ------------------------------------------------------------------------------------------------------------------------- a silhueta


def _surface(m, keep=lambda label: True, step=0.03):
    """Pontos espalhados por todas as faces (studs, no quadro do Roblox): os cantos sozinhos deixariam as faces grandes sem ponto no meio."""
    out = []
    for g in m.groups.values():
        if not keep(g["label"]):
            continue
        for f in g["bm"].faces:
            v = [p.co.copy() for p in f.verts]
            for i in range(1, len(v) - 1):
                a, b, c = v[0], v[i], v[i + 1]
                n = max(1, min(40, math.ceil(max((b - a).length, (c - a).length, (c - b).length) / step)))
                out += [a + (b - a) * (p / n) + (c - a) * (q / n) for p in range(n + 1) for q in range(n + 1 - p)]
    return out


def _shape(m, way):
    """A sombra da arma numa grade de 40 x 40, do tamanho dela (sem cor e sem escala: só o contorno)."""
    from mathutils import Vector

    way = Vector(way).normalized()
    side = way.cross(Vector((0, 1, 0))).normalized()
    up = side.cross(way)
    flat = [(p.dot(side), p.dot(up)) for p in _surface(m, step=0.05)]
    x0, x1, y0, y1 = min(u for u, _ in flat), max(u for u, _ in flat), min(v for _, v in flat), max(v for _, v in flat)
    size = max(x1 - x0, y1 - y0) / 39.99
    dx, dy = (40 * size - (x1 - x0)) / 2, (40 * size - (y1 - y0)) / 2
    return {(int((u - x0 + dx) / size), int((v - y0 + dy) / size)) for u, v in flat}


def test_silhouettes_are_very_different():
    """De frente, de lado, de cima e de três quartos, a sombra de cada uma não parece a de nenhuma outra, nem a da arma base. (Para comparar: os dois tacos de
    sempre têm 97% da sombra igual.)"""
    pytest.importorskip("bpy")
    ways = ((0.05, 0.03, -1), (1, 0.03, -0.05), (0.05, 1, 0.08), (0.8, 0.45, -1))
    shapes = {n: [_shape(feito(n), w) for w in ways] for n in RARAS}
    same = lambda a, b: [len(x & y) / len(x | y) for x, y in zip(a, b)]
    for a, b in itertools.combinations(RARAS, 2):
        got = same(shapes[a], shapes[b])
        assert sum(got) / 4 <= 0.68 and min(got) <= 0.6, (a, b, got)
    for name, (base, _) in RARAS.items():
        plain = importlib.import_module(base).build()
        plain = next(m for m in (plain if isinstance(plain, (list, tuple)) else [plain]) if m.name == base)
        got = same(shapes[name], [_shape(plain, w) for w in ways])
        assert sum(got) / 4 <= 0.68 and min(got) <= 0.6, (name, base, got)


# ---------------------------------------------------------------------------------------------------------------------- o WeaponBuilder


def test_builder_knows_size_and_place_of_every_look():
    """O modelo entra exatamente onde foi desenhado: o maior lado e o centro da caixa do models.json."""
    text = _shared("WeaponBuilder.luau")
    looks = re.findall(r"^\t(Rara\w+) = \{ Base = \"(\w+)\", Length = ([\d.]+), Center = \{ ([^}]*) \}", text, re.M)
    assert {n: b for n, b, _, _ in looks} == {n: b for n, (b, _) in RARAS.items()}
    for name, _, length, center in looks:
        row = rows()[name]
        assert abs(float(length) - row["longest"]) < 1e-3 and near([float(v) for v in center.split(",")], row["center"], 1e-3), name


# a cena (Shared/RareActs) com os vértices de verdade: o tests/rare_acts_spec.luau confere as contas sozinhas -------------------------

FPS = 20


@pytest.fixture(scope="module")
def cena(tmp_path_factory):
    """Todas as linhas da cena, das oito, dos dois lados: { (n, lado): (o resumo dela, [(segundo, linha)]) }."""
    folder = tmp_path_factory.mktemp("raras")
    tempo = {"Raro": 3.6, "Epico": 4.4, "Lendario": 5.4}
    asks = [dict(n=n, t=i / FPS, lado=lado) for n, (_, kind) in enumerate(RARAS.values(), 1) for lado in (1, -1) for i in range(int(tempo[kind] * FPS))]
    with open(folder / "in.json", "w", encoding="utf-8") as f:
        json.dump(asks, f)
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    subprocess.run([lune, "run", "avenida/tools/preview/raras", str(folder / "in.json"), str(folder / "out.json")], cwd=os.path.dirname(os.path.dirname(HERE)), check=True, timeout=180)
    with open(folder / "out.json", encoding="utf-8") as f:
        got = json.load(f)
    out = {}
    for ask, row in zip(asks, got["rows"]):
        out.setdefault((ask["n"], ask["lado"]), (got["kinds"][ask["n"] - 1], []))[1].append((ask["t"], row))
    return out


def _turned(at, pts):
    return pts @ np.array([at[3:6], at[6:9], at[9:12]]).T + np.array(at[:3])


def _placed(name, arm, cache={}):
    """Os vértices da arma na cena, com as peças que se mexem no lugar delas."""
    if name not in cache:
        m = feito(name)
        cache[name] = {label: np.array([tuple(p) for p in points(m, label)]) for label in {g["label"] for g in m.groups.values()}}
    out = []
    for label, pts in cache[name].items():
        move = arm["moves"].get(label) if isinstance(arm["moves"], dict) else None
        if move is not False:
            out.append(_turned(arm["at"], arm["scale"] * (_turned(move, pts) if move else pts)))
    return np.concatenate(out)


def _framed(cam, pts):
    """Onde cada ponto cai no quadro (de -1 a 1, em pé e deitado, 16:9) e a que distância do olho."""
    eye, aim = np.array(cam[:3]), np.array(cam[3:6])
    z = (aim - eye) / np.linalg.norm(aim - eye)
    x = np.cross(z, (0, 1, 0))
    x /= np.linalg.norm(x)
    d = pts - eye
    deep, tall = d @ z, math.tan(math.radians(cam[6] / 2))
    return d @ x / (deep * tall * 16 / 9), d @ np.cross(x, z) / (deep * tall), deep


@pytest.mark.parametrize("n", range(1, 9))
def test_scene_with_the_real_model(cena, n):
    """Nenhum vértice da arma entra no chão, na câmera ou na cabeça de quem ganhou; e na graça e no fim ela aparece inteira."""
    name = list(RARAS)[n - 1]
    for lado in (1, -1):
        info, rows_ = cena[(n, lado)]
        b = info["beats"]
        assert info["id"] == name and info["kind"] == RARAS[name][1]
        for t, row in rows_:
            arm, cam, onde = row.get("arm"), row["cam"], (name, lado, t)
            if not arm:
                assert t < b["Rise"], onde
                continue
            pts = _placed(name, arm)
            assert pts[:, 1].min() >= 0.0, (onde, "entrou no chão", pts[:, 1].min())
            assert np.linalg.norm(pts - np.array(cam[:3]), axis=1).min() >= 1.0, (onde, "em cima da câmera")
            head = np.array(row["body"]["Head"])
            assert np.linalg.norm(pts - _turned([0, 3.1, -6, -1, 0, 0, 0, 1, 0, 0, 0, -1], head[None, :3])[0], axis=1).min() >= 0.62, (onde, "dentro da cabeça")
            hit = n == 4 and b["Hit2"] - 0.12 < t < b["Hit2"] + 0.3  # a cabeçada enche a tela mesmo
            if (b["Act"] + 0.25 <= t <= b["Fly"] and not hit) or t >= b["Catch"] + 0.1:
                x, y, deep = _framed(cam, pts)
                assert deep.min() > 0 and max(abs(x).max(), abs(y).max()) <= 1.0, (onde, "cortada no quadro", abs(x).max(), y.min(), y.max())


# as figurinhas ----------------------------------------------------------------------------------------------------------------------

FIGURINHAS = [f"rara_{n}" for n in range(1, len(RARAS) + 1)] + ["rara_sombra"]


def _sticker(name):
    from PIL import Image

    return Image.open(os.path.join(HERE, "..", "art", "icons", name + ".png"))


@pytest.mark.parametrize("name", FIGURINHAS)
def test_stickers(name):
    """512 x 512, fundo transparente, a arma inteira dentro do quadro e grande, o contorno escuro em volta, e o nome esperando a ID no AssetIds."""
    with _sticker(name) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 470, (x0, y0, x1, y1)
        # quem encosta no fundo é o contorno de tinta, como nas figurinhas das armas de hoje
        rim = [im.getpixel((x, y))[:3] for y in range(1, 511, 3) for x in range(1, 511) if alpha.getpixel((x, y)) > 200 and alpha.getpixel((x - 1, y)) < 200]
        assert sum(max(p) < 90 for p in rim) > 0.9 * len(rim), "sem o contorno escuro"
    assert re.search(rf'^\t{name} = "(rbxassetid://\d+)?",$', _shared("AssetIds.luau"), re.M), f"{name} falta no AssetIds"


def test_stickers_differ_without_colour():
    """Pequenas e em preto, cada figurinha ainda é outra (os dois tacos de hoje se confundem: 0,91)."""
    def dark(name):
        with _sticker(name) as im:
            small = im.getchannel("A").resize((48, 48))
            return {(x, y) for y in range(48) for x in range(48) if small.getpixel((x, y)) > 127}
    shapes = {name: dark(name) for name in FIGURINHAS}
    for a, b in itertools.combinations(FIGURINHAS, 2):
        same = len(shapes[a] & shapes[b]) / len(shapes[a] | shapes[b])
        assert same < 0.75, f"{a} e {b}: {same:.2f}"
    assert len(dark("taco_madeira") & dark("taco_aluminio")) / len(dark("taco_madeira") | dark("taco_aluminio")) > 0.75  # a régua mede o que diz


# os sons (art/sons/raras.py) ---------------------------------------------------------------------------------------------------------

SONS = os.path.join(HERE, "..", "art", "sons")
CHAVES = {"tremor": "RareShake", "abre": "RareOpen", **{f"arma{n}": f"RareAct{n}" for n in range(1, 9)}}


def _sounds():
    """O raras.py importa o make, o ui e o golpes da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    tools = ("make", "ui", "golpes")
    before, path = {n: sys.modules.get(n) for n in tools}, list(sys.path)
    try:
        for name in tools + ("raras",):
            spec = importlib.util.spec_from_file_location(name if name in tools else "sons_raras", os.path.join(SONS, name + ".py"))
            module = importlib.util.module_from_spec(spec)
            if name in tools:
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


raras = _sounds()
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _heard(name, cache={}):
    if name not in cache:
        cache[name] = raras.make.decode(os.path.join(SONS, "raras", name + ".ogg"))
    return cache[name]


def _power(x, a, b):
    return float(np.sqrt(np.mean(x[int(max(0, a) * raras.RATE): int(b * raras.RATE)] ** 2)))


def test_every_sound_has_key_and_file():
    assert raras.KEYS == CHAVES and set(raras.SOUNDS) == set(CHAVES)
    assert sorted(os.listdir(os.path.join(SONS, "raras"))) == sorted(n + ".ogg" for n in CHAVES)
    config, ids = _shared("Config.luau"), _shared("AssetIds.luau")
    block = config[config.index("Config.Sounds = {"):]
    keys = dict(re.findall(r'\b(\w+) = "([^"]*)"', block[:block.index("\n}")]))
    for name, key in CHAVES.items():
        sent = re.search(rf'^\tsom_raras_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys.get(key) == (sent.group(1) if sent else ""), key  # vazia até o som subir; depois, o ID do arquivo dela
    text, done = raras.golpes.link('Config.Sounds = {\n\tRareOpen = "", RareAct1 = "",\n}\n', 'return {\n\tsom_raras_abre = "rbxassetid://7",\n}\n', raras.KEYS, "som_raras_")
    assert done == ["RareOpen"] and text == 'Config.Sounds = {\n\tRareOpen = "rbxassetid://7", RareAct1 = "",\n}\n'


def test_sounds_keep_the_time_of_the_scene(cena):
    """As horas do raras.py são as do RareActs: os trancos, as batidas de cada graça, o voo e a mão; e nenhum som passa do fim da cena com força."""
    for n in range(1, 9):
        b, kind, length = (cena[(n, 1)][0][k] for k in ("beats", "kind", "length"))
        assert raras.KIND[n - 1] == kind
        assert near([b[f"Jolt{k}"] - b["Shake"] for k in (1, 2, 3)], raras.JOLTS, 1e-3) and abs(b["Open"] - b["Shake"] - raras.SHAKE) < 1e-3
        assert near([b[f"Hit{k}"] - b["Act"] for k in (1, 2, 3)], raras.HITS[n - 1], 1e-3), n
        assert abs(b["Fly"] - b["Act"] - raras.FLY[kind]) < 1e-3 and abs(b["Catch"] - b["Act"] - raras.CATCH[kind]) < 1e-3, n
        assert length - b["Act"] <= raras.ENDS[kind] <= length - b["Act"] + 0.25, n


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(CHAVES))
def test_sound_files(name):
    """-18 LUFS, sem estourar e sem estalo no fim; e o arquivo é o deste script."""
    x = _heard(name)
    got, seconds = raras.make.measure(x), len(x) / raras.RATE
    assert x.shape[1] == 1 and -19 <= got["I"] <= -17.5 and got["TP"] <= -2.5, (name, got)
    assert 0.9 <= seconds <= 3.4 and np.max(np.abs(x[-200:])) < 0.02, (name, seconds)
    made = raras.tamed(raras.SOUNDS[name]())
    assert abs(len(made) - len(x)) <= raras.RATE * 0.01, name
    a, b = made[: len(x)], x[: len(made), 0]
    assert float(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b))) > 0.97, name


@needs_ffmpeg
def test_every_hit_is_heard():
    """Em cada batida o som cresce na hora; a mão fecha no acorde; e o que se ouve mais é a graça, não o fim."""
    for at in raras.JOLTS:
        x = _heard("tremor")[:, 0]
        assert _power(x, at, at + 0.06) > 2 * _power(x, at - 0.05, at - 0.005), at
    assert _power(_heard("tremor")[:, 0], 0.62, 0.72) > 1.3 * _power(_heard("tremor")[:, 0], 0.05, 0.15), "cada tranco maior"
    for n in range(1, 9):
        x, kind = _heard(f"arma{n}")[:, 0], raras.KIND[n - 1]
        for at in raras.HITS[n - 1]:
            if (n, at) != (6, 1.13):  # (a terceira do cuco é a nota que desce: logo abaixo)
                assert _power(x, at, at + 0.06) > 1.5 * _power(x, at - 0.06, at - 0.006), (n, at)
        catch, fly = raras.CATCH[kind], raras.FLY[kind]
        assert _power(x, catch, catch + 0.06) > 1.5 * _power(x, catch - 0.06, catch - 0.006), n
        loudest = max(_power(x, i / 20, i / 20 + 0.1) for i in range(int(fly * 20)))
        assert loudest > 0.85 * max(_power(x, catch + i / 20, catch + i / 20 + 0.1) for i in range(6)), n


@needs_ffmpeg
def test_each_act_sounds_like_itself():
    """O que dá para medir sem ouvir: o óleo e a arara são agudos, a cabra treme a voz, o cuco canta uma terça para baixo, a moeda é de metal; e nenhuma parece outra."""
    def spectrum(x, a, b):
        y = x[int(a * raras.RATE): int(b * raras.RATE)] * np.hanning(int(b * raras.RATE) - int(a * raras.RATE))
        return np.fft.rfftfreq(len(y), 1 / raras.RATE), np.abs(np.fft.rfft(y)) ** 2

    def share(x, a, b, low, high):
        f, power = spectrum(x, a, b)
        return power[(f >= low) & (f < high)].sum() / power.sum()

    def note(x, a, b, low, high):
        f, power = spectrum(x, a, b)
        inside = (f >= low) & (f < high)
        return f[inside][np.argmax(power[inside])]

    x = {n: _heard(f"arma{n}")[:, 0] for n in range(1, 9)}
    assert share(x[1], 0.25, 0.48, 1500, 9000) > 0.4 and share(x[7], 1.0, 1.44, 1200, 6000) > 0.7 and share(x[8], 1.5, 1.95, 2000, 9000) > 0.6
    out, again, last = raras.HITS[5]
    for a, b in ((out + 0.05, out + 0.2), (again + 0.05, last + 0.01)):
        cu, co = note(x[6], a, a + 0.1, 450, 1000), note(x[6], b, b + 0.14, 450, 1000)
        assert 1.18 < cu / co < 1.33, (cu, co)
    cry = np.abs(x[4][int(1.46 * raras.RATE): int(1.94 * raras.RATE)])
    slow = np.convolve(cry, np.ones(600) / 600, "same")[::100]
    f, power = np.fft.rfftfreq(len(slow), 100 / raras.RATE), np.abs(np.fft.rfft((slow - slow.mean()) * np.hanning(len(slow)))) ** 2
    assert 10 < f[(f > 5) & (f < 60)][np.argmax(power[(f > 5) & (f < 60)])] < 15, "o bé-é-é da cabra"
    # cada uma, em três pedaços do tempo e dezoito faixas de som
    edges, prints = np.geomspace(80, 11000, 19), {}
    for n in x:
        fly = raras.FLY[raras.KIND[n - 1]]
        rows_ = []
        for k in range(3):
            f, power = spectrum(x[n], fly * k / 3, fly * (k + 1) / 3)
            rows_ += [10 * np.log10(power[(f >= a) & (f < b)].sum() / power.sum() + 1e-5) for a, b in zip(edges, edges[1:])]
        prints[n] = np.array(rows_)
    close = min((float(np.sqrt(np.mean((prints[a] - prints[b]) ** 2))), a, b) for a, b in itertools.combinations(prints, 2))
    assert close[0] > 6, close
