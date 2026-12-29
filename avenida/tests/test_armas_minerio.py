"""As armas nos oito minérios da base (art/blender/ArmasMinerio.py e ArmasMinerioTiro.py): existem as 80 e as quatro peças que voam; os tetos de triângulos e de
peças; a mesma pega, o mesmo eixo e a ponta perto da de hoje em todos os degraus; a silhueta que não diminui; cada degrau diferente do anterior sem contar a
cor; o que faz a arma ser ela não sai; nada de verso aparecendo; as tintas do LevelBook; e nenhum modelo de antes foi mexido."""
import importlib
import json
import math
import os
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_armas_raras import _shape, _surface  # noqa: E402
from test_cadeia_modelos import BLENDER, SHARED, box, check_solid, labels, near, parts, points, rows  # noqa: E402

SCRIPTS = {"ArmasMinerio": ("Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola"),
           "ArmasMinerioTiro": ("LancaRede", "EscopetaEspuma", "BazucaGrana")}
ARMAS = [(script, arma) for script, armas in SCRIPTS.items() for arma in armas]
VOAM = ("RedeVoando", "RedePreso", "BolaEspuma", "MacoGrana")
TETO = (1000, 1000, 1000, 1400, 1550, 1650, 1650, 1650)  # triângulos de cada degrau
PECAS = 9  # MeshParts de uma arma
DE_ANTES = ("Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola", "RaraPastel", "RaraPicole", "RaraBrasa", "RaraCabra", "RaraGalaxia", "RaraCuco", "RaraArara", "RaraPorco")
DE_PE = ("TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio")
# o meio da mão e o raio do cabo de hoje (o Slip do WeaponKits: no pé de cabra a mão fica 0,3 para cima)
PALMA = {"TacoMadeira": (0.0, 0.17), "PeDeCabra": (0.3, 0.166), "Estilingue": (0.0, 0.17), "TacoAluminio": (0.0, 0.18)}
TIRO = ("Pistola", "LancaRede", "EscopetaEspuma", "BazucaGrana")
NOMES = [f"Arma{arma}{n}" for _, arma in ARMAS for n in range(1, 9)]
_feitos = {}


def feito(nome):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    if nome in VOAM:
        return importlib.import_module("ArmasMinerioTiro").PECAS[nome]()
    arma, grau = nome[4:-1], int(nome[-1])
    return importlib.import_module(next(s for s, a in ARMAS if a == arma)).faz(arma, grau)


def pele(nome):
    """Pontos por toda a superfície da arma, com o rótulo de cada pedaço."""
    if nome not in _feitos:
        m = feito(nome)
        _feitos[nome] = {rotulo: _surface(m, lambda label, r=rotulo: label == r, 0.05) for rotulo in {g["label"] for g in m.groups.values()}}
    return _feitos[nome]


def todos(nome, *sem):
    return [p for rotulo, ps in pele(nome).items() if rotulo not in sem for p in ps]


def test_there_are_eighty_and_the_flying_pieces():
    pytest.importorskip("bpy")
    import build_all

    assert len(NOMES) == 80
    for script, armas in SCRIPTS.items():
        assert script in build_all.SCRIPTS
        module = importlib.import_module(script)
        assert tuple(module.ARMAS) == armas and all(len(graus) == 8 for graus in module.ARMAS.values())
        assert [m.name for m in module.build()] == [f"Arma{a}{n}" for a in armas for n in range(1, 9)] + (list(VOAM) if "Tiro" in script else [])
    assert set(NOMES) | set(VOAM) <= set(rows())


@pytest.mark.parametrize("nome", NOMES + list(VOAM))
def test_stats(nome):
    """O que vai para o Roblox é o que o script desenha, dentro do teto, sem peça Pivot (a pega é a origem), sem Neon e sem Vidro."""
    row, m = rows()[nome], feito(nome)
    now = m.stats()
    teto = 1000 if nome in VOAM else TETO[int(nome[-1]) - 1]
    assert row["script"] == ("ArmasMinerioTiro" if nome in VOAM or nome[4:-1] in SCRIPTS["ArmasMinerioTiro"] else "ArmasMinerio") + ".py"
    assert now["triangles"] == row["drawn"] == row["triangles"] <= teto == row["limit"], (now["triangles"], row["triangles"], teto)
    for key in ("parts", "part_centers", "min", "max"):
        assert now[key] == row[key], key
    assert "Pivot" not in row["parts"] and len(parts(nome)) <= PECAS, parts(nome)
    assert all(re.fullmatch(r"[A-Za-z0-9]+_[0-9A-F]{6}(_Metal)?", p) for p in parts(nome)), parts(nome)
    assert os.path.getsize(os.path.join(BLENDER, "out", nome + ".fbx")) > 1000
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        block = f.read().split("Config.Models = {")[1].split("\n}")[0]
    assert re.search(rf"^\t{nome} = \d+,", block, re.M), f"{nome} falta no Config.Models (0 até o dono enviar)"


@pytest.mark.parametrize("nome", NOMES + list(VOAM))
def test_no_back_faces(nome):
    check_solid(nome, feito(nome))


def test_older_models_were_not_touched():
    """A versão no ar usa os de antes: os FBX, os scripts e as linhas do models.json deles são os de quando estas armas chegaram."""
    root = os.path.normpath(os.path.join(HERE, "..", ".."))
    git = lambda *a: subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, check=True).stdout  # noqa: E731
    try:
        born = git("log", "--diff-filter=A", "--format=%H", "--", "avenida/art/blender/ArmasMinerioKit.py").split()
        if not born:
            pytest.skip("ainda sem commit")
        before = json.loads(git("show", born[-1] + "~1:avenida/art/blender/out/models.json"))
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("sem o git daqui")
    old = {row["name"]: row for row in before}
    assert not set(NOMES + list(VOAM)) & set(old), "os nomes são novos"
    mine = [f"avenida/art/blender/out/{n}.fbx" for n in DE_ANTES] + [f"avenida/art/blender/{n}.py" for n in DE_ANTES[:6] + ("ArmasRaras",)]
    for nome in DE_ANTES:
        assert rows()[nome] == old[nome], nome
    changed = git("log", "--format=%h %s", f"{born[-1]}~1..HEAD", "--", *mine).splitlines()
    assert not changed, changed


# ---------------------------------------------------------------------------------------------------------------------------- a pega e a ponta


@pytest.mark.parametrize("arma", DE_PE)
def test_hand_closes_on_todays_handle(arma):
    """Dentro da palma o cabo tem a grossura do de hoje, em toda a volta, em todos os degraus; e ele acaba embaixo onde o de hoje acaba."""
    meio, raio = PALMA[arma]
    base = rows()[arma]
    for n in range(1, 9):
        nome = f"Arma{arma}{n}"
        anel = [p for p in todos(nome) if abs(p.y - meio) <= 0.22]
        longe = [math.hypot(p.x, p.z) for p in anel]
        assert len(anel) > 100 and max(longe) <= raio + 0.075, (nome, max(longe))
        for k in range(8):
            lado = [math.hypot(p.x, p.z) for p in anel if int((math.atan2(p.z, p.x) + math.pi) / (2 * math.pi) * 8) % 8 == k]
            assert lado and max(lado) >= raio - 0.06, (nome, k)
        assert -0.3 <= rows()[nome]["min"][1] - base["min"][1] <= 0.3 and rows()[nome]["size"][1] == max(rows()[nome]["size"]), nome


def test_hand_closes_on_todays_slipper():
    """O chinelo é seguro pelo calcanhar (z = +0,55): fino e estreito ali, como o de hoje."""
    for n in range(1, 9):
        lo, hi = box([p for p in todos(f"ArmaChinelo{n}") if abs(p.z - 0.55) <= 0.15])
        assert hi[1] - lo[1] <= 0.42 and hi[0] - lo[0] <= 0.96 and hi[0] - lo[0] >= 0.5, (n, lo, hi)


@pytest.mark.parametrize("arma", TIRO)
def test_guns_share_the_pistol_grip(arma):
    """O punho das quatro de atirar é o da Pistola: a mesma largura, a mesma inclinação, e nada além do aro do gatilho na frente dos dedos."""
    for n in range(1, 9):
        nome = f"Arma{arma}{n}"
        lo, hi = box([p for p in todos(nome) if -0.35 <= p.y <= 0.12 and p.z > -0.21])
        assert near((lo[0], hi[0]), (-0.25, 0.25), 0.06) and hi[2] <= 0.5, (nome, lo, hi)
        assert rows()[nome]["size"][2] == max(rows()[nome]["size"]) or n > 4, nome


@pytest.mark.parametrize("arma", [a for _, a in ARMAS if a not in ("Soco", "LancaRede", "EscopetaEspuma", "BazucaGrana")])
def test_reach_stays_and_size_grows_at_most_a_quarter(arma):
    """O alcance é do jogo e não muda: a ponta fica na de hoje nos primeiros degraus e passa dela até 25% do comprimento nos últimos."""
    base, eixo = rows()[arma], 1 if arma in DE_PE else 2
    for n in range(1, 9):
        row = rows()[f"Arma{arma}{n}"]
        minha, dela = (row["max"][1], base["max"][1]) if eixo == 1 else (-row["min"][2], -base["min"][2])
        folga = (0.1 if n <= 3 else 0.25) * base["longest"] + 0.02
        assert dela - 0.16 <= minha <= dela + folga, (arma, n, minha, dela)
        assert row["size"][eixo] <= 1.27 * base["size"][eixo] + 0.12, (arma, n, row["size"][eixo])


def test_new_guns_keep_barrel_and_support_hand():
    """As três novas: a boca do cano e a mão de apoio escritas no alto do script valem para os oito degraus."""
    tiro = importlib.import_module("ArmasMinerioTiro")
    for arma in SCRIPTS["ArmasMinerioTiro"]:
        x, y, z = tiro.BOCA[arma]
        ax, ay, az = tiro.APOIO[arma]
        for n in range(1, 9):
            nome = f"Arma{arma}{n}"
            boca = [p for p in todos(nome) if math.hypot(p.x - x, p.y - y) <= 0.3]
            assert abs(-min(p.z for p in boca) + z) <= 0.3, (nome, min(p.z for p in boca))
            perto = [p for p in todos(nome) if abs(p.x) <= 0.3 and abs(p.z - az) <= 0.25 and p.y <= ay + 0.35]
            fundo = min(p.y for p in perto)
            assert (abs(fundo - ay) <= 0.22 if arma != "BazucaGrana" else abs(fundo + 0.27) <= 0.06), (nome, fundo)


def test_glove_covers_the_hand_and_fits_both():
    """A luva esconde a mão do boneco (1 x 1 x 0,3, do RightGripAttachment para trás) e é igual dos dois lados, para servir nas duas mãos."""
    for n in range(1, 9):
        nome = f"ArmaSoco{n}"
        row, ps = rows()[nome], todos(nome)
        for y in (-0.5, 0.0, 0.5):
            for x in (-0.48, 0.48):
                assert any(p.x * x > 0 and abs(p.x) >= 0.49 and abs(p.y - y) <= 0.12 and abs(p.z - 0.15) <= 0.12 for p in ps), (nome, x, y)
        assert row["max"][2] >= 0.55 and row["min"][2] <= -0.55, nome  # cobre o pulso e passa dos dedos
        assert abs(row["min"][0] + row["max"][0]) <= 0.12, (nome, row["min"], row["max"])
        frente = min(ps, key=lambda p: p.z)
        assert abs(frente.y) <= 0.6, nome


# ---------------------------------------------------------------------------------------------------------------------------- a cara de cada uma

VISTAS = ((0.05, 0.03, -1), (1, 0.03, -0.05), (0.8, 0.45, -1))


def _area(nome):
    """A sombra da arma, somada em três vistas, em studs quadrados."""
    pele(nome)  # (traz o bpy, que vem antes do mathutils)
    from mathutils import Vector

    out = []
    for way in VISTAS + (((0.05, 1, 0.08),) if "Chinelo" in nome else ()):
        way = Vector(way).normalized()
        side = way.cross(Vector((0, 1, 0))).normalized()
        up = side.cross(way)
        out.append(len({(round(p.dot(side) / 0.05), round(p.dot(up) / 0.05)) for p in todos(nome)}) * 0.0025)
    return sum(out)


@pytest.mark.parametrize("arma", [a for _, a in ARMAS])
def test_silhouette_never_shrinks(arma):
    """A criança vê que ficou melhor: a sombra não diminui de um degrau para o outro, e a do Diamante é bem maior que a da Madeira."""
    areas = [_area(f"Arma{arma}{n}") for n in range(1, 9)]
    for n, (a, b) in enumerate(zip(areas, areas[1:]), 1):
        assert b >= 0.94 * a, (arma, n, [round(x, 2) for x in areas])
    assert min(areas[4:]) >= 0.98 * max(areas[:3]) and areas[7] >= 1.1 * areas[0], (arma, [round(x, 2) for x in areas])


@pytest.mark.parametrize("arma", [a for _, a in ARMAS])
def test_every_step_is_another_drawing(arma):
    """Não basta trocar a cor: sem cor nenhuma, a sombra de cada degrau difere da de todos os outros da mesma arma."""
    formas = [[_shape(feito(f"Arma{arma}{n}"), w) for w in VISTAS] for n in range(1, 9)]
    for i in range(8):
        for j in range(i + 1, 8):
            igual = [len(a & b) / len(a | b) for a, b in zip(formas[i], formas[j])]
            assert min(igual) <= 0.9, (arma, i + 1, j + 1, [round(x, 2) for x in igual])


def test_each_weapon_is_still_itself():
    """O que faz a arma ser ela fica em todos os degraus: a cor (sem o resto do nome) está em alguma peça."""
    fica = {"TacoMadeira": ("Fita_D4403C",), "PeDeCabra": ("D4403C",), "Estilingue": ("Band_FF8C28", "Pouch_", "Stone_"), "TacoAluminio": ("Pega_2C2E38", "FFCE36", "EB4B44"),
            "Pistola": ("FF8A2B",), "LancaRede": ("EBD6A6", "C9A66C", "FF8A2B"), "EscopetaEspuma": ("Espuma_E2E4F6", "FF8A2B"), "BazucaGrana": ("Nota_63B96A", "FF8A2B")}
    for arma, marcas in fica.items():
        for n in range(1, 9):
            for marca in marcas:
                assert any(marca in p for p in parts(f"Arma{arma}{n}")), (arma, n, marca)


def test_slingshot_parts_that_the_game_hides():
    """O WeaponFX esconde Band, Pouch e Stone e estica o elástico dele entre as pontas da forquilha (o Fork do WeaponKits)."""
    with open(os.path.join(SHARED, "WeaponKits.luau"), encoding="utf-8") as f:
        fork = [[float(v) for v in p] for p in re.findall(r"\{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}", re.search(r"Fork = \{(.*?)\} \}", f.read()).group(0))]
    for n in range(1, 9):
        nome = f"ArmaEstilingue{n}"
        assert {"Band", "Pouch", "Stone"} <= labels(nome)
        resto = todos(nome, "Band", "Pouch", "Stone")
        for p in fork:
            assert min(math.dist(q, p) for q in resto) <= 0.2 and min(math.dist(q, p) for q in pele(nome)["Band"]) <= 0.22, (nome, p)
        assert not [q for q in resto if abs(q.x) < 0.25 and q.y > 1.25], nome


def test_colours_are_the_ones_of_the_base():
    """O corpo e o claro de cada minério são os Tone do LevelBook (o branco do diamante desce um tom, para não estourar), e pelo menos um deles está na arma."""
    k = importlib.import_module("ArmasMinerioKit")
    with open(os.path.join(SHARED, "LevelBook.luau"), encoding="utf-8") as f:
        text = f.read()
    tom = r"\{ (\d+), (\d+), (\d+) \}"
    ores = re.findall(r'Id = "(\w+)".*?Tone = \{ ' + ", ".join([tom] * 3), text)
    assert tuple(r[0] for r in ores) == k.MINERIOS
    for n, row in enumerate(ores, 1):
        want = [tuple(map(int, row[i:i + 3])) for i in (1, 4, 7)]
        for got, cor in zip(k.TOM[n], want):
            assert near(got, cor, 3 if (n, cor) != (8, (255, 255, 255)) else 24), (row[0], got, cor)
        tintas = {"%02X%02X%02X" % c for c in k.TOM[n]}
        for _, arma in ARMAS:
            assert any(t in p for t in tintas for p in parts(f"Arma{arma}{n}")), (arma, n)


def test_flying_pieces():
    """A rede aberta é larga e chata, a presa cabe as duas pernas (2,1 x 1,1) e as outras duas cabem na boca de quem atira."""
    voa, presa, bola, maco = (rows()[n] for n in VOAM)
    assert voa["size"][0] >= 3 and voa["size"][1] >= 3 and voa["size"][2] <= 1.3
    dentro = [p for p in points(feito("RedePreso")) if abs(p.y) < 0.7]
    assert min(max(abs(p.x) / 1.05, abs(p.z) / 0.55) for p in dentro) >= 0.98
    assert presa["size"][0] <= 3 and presa["size"][2] <= 2.4 and 1.2 <= bola["longest"] <= 1.6 and 1.2 <= maco["longest"] <= 1.6
