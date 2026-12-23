"""Os modelos das cinco lojinhas novas (art/blender/Lojinhas.py, LojinhasItens.py e LojinhasMoveis.py): medidas e triângulos do contrato,
a Pivot, o vão da porta livre e o letreiro que se lê de frente."""
import importlib
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, BLENDER)

LOJAS = {"Padaria": "PÃO&PROSA", "Sorveteria": "GELACOCO", "Brinquedos": "PULA-PULA", "Arcade": "ARCADE", "Relojoaria": "RELOJOARIA"}
# largura (X), altura (Y) e fundo (Z) de cada peça em studs, no máximo (a altura também no mínimo)
TELHADOS = {"TelhadoPadaria": (14, 8, 8), "TelhadoSorveteria": (8, 16, 8), "TelhadoBrinquedos": (12, 15, 8), "TelhadoArcade": (16, 9, 7),
            "TelhadoRelojoaria": (12, 14, 5)}
MOVEIS = {"VitrinePaes": (8, 4, 3), "FornoPadaria": (7, 8, 4), "FreezerSorvete": (8, 4, 3), "MesaSorvete": (4, 7, 4), "EstanteBrinquedos": (8, 8, 2.5),
          "TremBrinquedo": (8, 3, 3), "Fliperama": (3.5, 7, 3.5), "MaquinaGarra": (5, 8, 5), "RelogioPendulo": (3, 9, 2.5), "BalcaoRelojoeiro": (8, 4, 3)}
ITENS = ("PaoFrances", "BoloMorango", "SonhoOuro", "Picole", "MilkShake", "SorveteDiamante", "Piao", "RoboCorda", "UrsoGigante", "FichasArcade",
         "CartuchoRaro", "PeluciaGarra", "Despertador", "RelogioCuco", "RelogioBolso")
FOLGA = 0.15  # studs
# rótulos que se mexem sozinhos (WorldLife): o nome da peça e o ponto do eixo
MEXEM = {"TelhadoBrinquedos": {"Aceno", "Corda"}, "TelhadoRelojoaria": {"Ponteiro", "PonteiroMin"}, "RelogioPendulo": {"Pendulo"}}


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _confere(name, medida, limite, script):
    row = _rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py)"
    assert row["script"] == script
    assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a Pivot"
    assert row["limit"] == limite and row["triangles"] <= row["drawn"] <= limite, (name, row["drawn"], limite)
    assert abs(row["min"][1]) <= 0.05 + 1e-6, f"{name}: o fundo tem de ficar no chão ({row['min'][1]})"
    for eixo, m in enumerate(medida):
        assert row["size"][eixo] <= m + FOLGA, f"{name}: lado {'XYZ'[eixo]} com {row['size'][eixo]} (contrato {m})"
    assert row["size"][1] >= 0.93 * medida[1], f"{name}: baixo demais ({row['size'][1]} de {medida[1]})"
    for eixo in (0, 2):
        assert abs(row["center"][eixo]) <= 0.12 * medida[eixo], f"{name}: fora do meio da Pivot {row['center']}"
    for parte in row["parts"]:
        assert parte == "Pivot" or re.fullmatch(r"[A-Z]\w*?_[0-9A-F]{6}(_(Metal|Glass|Neon))?", parte), (name, parte)
    assert MEXEM.get(name, set()) <= set(row.get("spin_axes", {})), (name, row.get("spin_axes"))
    return row


@pytest.mark.parametrize("name", sorted(TELHADOS))
def test_roofs(name):
    row = _confere(name, TELHADOS[name], 1500, "Lojinhas.py")
    assert row["size"][0] >= 0.9 * TELHADOS[name][0], "o marco tem de encher a largura: é ele que se vê de longe"


@pytest.mark.parametrize("loja", sorted(LOJAS))
def test_facades(loja):
    name = "Fachada" + loja
    row = _rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py)"
    assert row.get("pivot") is True and "Pivot" in row["parts"] and row["script"] == "Lojinhas.py"
    assert row["limit"] == 2500 and row["triangles"] <= row["drawn"] <= 2500, (name, row["drawn"])
    assert abs(row["min"][1]) <= 0.05 + 1e-6
    assert row["size"][0] == pytest.approx(36, abs=0.05) and row["max"][1] == pytest.approx(13, abs=0.05)
    assert row["min"][2] >= -3.5 - 0.05 and row["max"][2] <= 0.6 + 0.05


@pytest.mark.parametrize("name", MOVEIS)
def test_moveis_nas_medidas_do_contrato(name):
    """Ficam de costas para a parede do fundo e de frente para a porta: por trás podem ser abertos, na frente não."""
    row = _confere(name, MOVEIS[name], 700, "LojinhasMoveis.py")
    vidro = [part for part in row["parts"] if part.endswith("_Glass")]
    assert bool(vidro) == (name in ("VitrinePaes", "FreezerSorvete", "MaquinaGarra", "RelogioPendulo")), (name, vidro)


@pytest.mark.parametrize("name", ITENS)
def test_items(name):
    """O item inteiro gira em pé (rótulo Item, como os do Itens.py), cabe na vitrine do pedestal e tem uns 2,4 de altura."""
    row = _rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py)"
    assert row["script"] == "LojinhasItens.py" and row.get("pivot") is True
    assert row["limit"] == 400 and row["triangles"] <= row["drawn"] <= 400, (name, row["drawn"])
    assert {p.split("_")[0] for p in row["parts"]} == {"Item", "Pivot"}
    assert row["spin_axes"] == {"Item": {"point": [0.0, 0.0, 0.0], "axis": [0.0, 1.0, 0.0]}}
    assert abs(row["min"][1]) <= 0.05 + 1e-6 and 2.1 <= row["size"][1] <= 2.85, (name, row["size"])
    lado = max(abs(row[k][e]) for k in ("min", "max") for e in (0, 2))
    assert lado <= 1.6, f"{name}: gira para fora do pedestal ({lado})"


def _config_models():
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        bloco = f.read().split("Config.Models = {")[1].split("\n}")[0]
    return dict(re.findall(r"^\t(\w+) = (\d+),$", bloco, re.M))


def test_every_model_has_its_line_in_config():
    """O nome é o do contrato: a frente das lojas usa o mesmo. 0 enquanto o modelo não foi enviado."""
    ids = _config_models()
    assert {n for n in [*TELHADOS, *("Fachada" + x for x in LOJAS), *MOVEIS, *ITENS] if n not in ids} == set()


# ---------------------------------------------------------------- na forma desenhada (precisa do bpy)

@pytest.fixture(scope="module")
def lojinhas():
    pytest.importorskip("bpy")
    return {m.name: m for m in importlib.import_module("Lojinhas").build()}


def _faces(m, so=None):
    """(rótulo, cantos (x, y, z)) de cada face, sem a Pivot."""
    for g in m.groups.values():
        if g["label"] != "Pivot" and (so is None or g["label"] in so):
            for f in g["bm"].faces:
                yield g["label"], [tuple(v.co) for v in f.verts]


@pytest.mark.parametrize("loja", sorted(LOJAS))
def test_door_way_and_awning(lojinhas, loja):
    """Nada dentro do vão da porta (10 x 10 no meio), nem na frente dele abaixo do toldo, e o que passa da parede fica no alto."""
    m = lojinhas["Fachada" + loja]
    for rotulo, cantos in _faces(m):
        xs, ys, zs = zip(*cantos)
        assert not (min(xs) < 5 - 0.02 and max(xs) > -5 + 0.02 and min(ys) < 10 - 0.02), (rotulo, cantos)
        assert min(zs) > -2.0 or min(ys) >= 9.9, f"{rotulo}: avança na calçada abaixo do toldo: {cantos}"


@pytest.mark.parametrize("loja", sorted(LOJAS))
def test_shop_windows_are_glass(lojinhas, loja):
    """As duas vitrines (|x| de 6,5 a 16,5, y de 3 a 10) são de vidro e nada as tapa no meio."""
    m = lojinhas["Fachada" + loja]
    vidro = [c for r, cantos in _faces(m, {"Vidro"}) for c in cantos]
    assert vidro and {round(abs(x), 2) for x, _, _ in vidro} == {6.5, 16.5}
    for rotulo, cantos in _faces(m):
        if rotulo != "Vidro":
            xs, ys, _ = zip(*cantos)
            assert not (max(abs(x) for x in xs) < 14.5 and min(abs(x) for x in xs) > 8.5 and min(ys) > 4.8 and max(ys) < 8.4), (rotulo, cantos)


@pytest.mark.parametrize("loja", sorted(LOJAS))
def test_sign_reads_from_the_street(lojinhas, loja):
    """Quem olha da rua (de -Z para +Z) tem a direita dele em -X: as letras andam nesse sentido, de frente para a rua, dentro da faixa
    de 24 x 2,6, e o contorno de cada uma é o da fonte, não o espelho."""
    import LojinhasKit as k

    m = lojinhas["Fachada" + loja]
    pts, tris = [], []
    for _, cantos in _faces(m, {"Letra"}):
        pts += cantos
        a, b, c = cantos[:3]
        n = [(b[i] - a[i]) * (c[j] - a[j]) - (b[j] - a[j]) * (c[i] - a[i]) for i, j in ((1, 2), (2, 0), (0, 1))]
        tris.append((n[2], math.dist((0, 0, 0), n)))
    assert pts, "sem letras"
    assert max(abs(x) for x, _, _ in pts) <= 12 and min(y for _, y, _ in pts) >= k.PLACA_V - 1.3 and max(y for _, y, _ in pts) <= k.PLACA_V + 1.3
    frente = sum(t for nz, t in tris if nz < -0.9 * t)
    assert frente > 0 and not [1 for nz, t in tris if nz > 0.5 * t], "letra virada para dentro do prédio"
    onde = m.letreiro  # [(letra, u do meio)] na ordem de leitura; u cresce para a direita de quem olha
    assert "".join(c for c, _ in onde) == LOJAS[loja]
    us = [u for _, u in onde]
    assert us == sorted(us)
    # P: embaixo só a haste (à esquerda); L: em cima só a haste; C: no meio, as costas (à esquerda). No espelho, seria o contrário
    vistas = 0
    for i, (letra, u) in enumerate(onde):
        largo = min(abs(u - v) for j, (_, v) in enumerate(onde) if j != i) * 0.5
        da_letra = [(-x - u, y - k.PLACA_V) for x, y, _ in pts if abs(-x - u) < largo]
        alto, meio, baixo = ([a for a, b in da_letra if cond(b)] for cond in (lambda b: b > 0.45, lambda b: abs(b) < 0.3, lambda b: b < -0.45))
        if letra == "P":
            assert max(baixo) < max(alto) - 0.15, "P espelhado"
        elif letra == "L":
            assert max(alto) < max(baixo) - 0.15, "L espelhado"
        elif letra == "C":
            assert sum(meio) / len(meio) < -0.05, "C espelhado"
        vistas += letra in "PLC"
    assert vistas
