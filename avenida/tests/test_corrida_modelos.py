"""Os modelos da Corrida do Camburão (art/blender/Corrida.py): o peso e os rótulos do contrato, o pórtico na medida da rua larga (os pés na calçada, a
pista inteira livre), as faces lisas em que o código escreve a contagem, a perua e a porta dela, o que se veste no R15 e as juntas da capivara e do
pombo que as cenas animam."""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")

# nome -> (triângulos no jogo, os rótulos que o código procura)
CONTRATO = {
    "PorticoLargada": (6000, {"Painel", "Helice"}),
    "PorticoChegada": (6000, {"Painel", "Helice"}),
    "Podio": (2500, {"Numero"}),
    "CronometroPlaca": (2500, {"Painel", "AsaE", "AsaD", "Botao", "Boca", "Olhos", "PeD"}),
    "CapivaraJuiza": (5000, {"Corpo", "Cabeca", "BracoE", "BracoD", "Bandeira", "Apito", "OrelhaE", "OrelhaD", "PeE", "PeD"}),
    "PorticoMurcho": (1500, {"Painel", "Helice", "Pano"}),
    "PorticoMurchoChegada": (1500, {"Painel", "Helice", "Pano"}),
    "FitaChegada": (500, {"FitaE", "FitaD"}),
    "MedalhaOuro": (600, {"Fita", "Medalha", "Numero"}),
    "MedalhaPrata": (600, {"Fita", "Medalha", "Numero"}),
    "MedalhaBronze": (600, {"Fita", "Medalha", "Numero"}),
    "Garrafinha": (500, {"Garrafa", "Tampa"}),  # o ZÉ é vermelho como a tampa: a mesma peça
    "TenisOuro": (900, {"PeE", "PeD"}),
    "PeruaCorrida": (6000, {"PortaLado", "RodaF", "RodaT", "TenisD", "TenisE", "TenisT"}),
    "PomboFotografo": (2500, {"Corpo", "Cabeca", "AsaE", "AsaD", "Camera", "Flash"}),
}
PORTICOS = ("PorticoLargada", "PorticoChegada")
MURCHOS = {"PorticoLargada": "PorticoMurcho", "PorticoChegada": "PorticoMurchoChegada"}
# a rua larga (frentes/rua.md): a calçada vai de 24,9 a 34,95 do meio da pista; metade dela tem de sobrar para quem anda
CALCADA = (24.9, 34.95)


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_MESH = {}


def _script():
    pytest.importorskip("bpy")
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    import Corrida

    return Corrida


def _mesh(name):
    """O modelo como desenhado: rótulo -> os pontos dele, no frame do modelo."""
    corrida = _script()
    if not _MESH:
        for m in corrida.build():
            rows = _MESH.setdefault(m.name, {})
            for g in m.groups.values():
                rows.setdefault(g["label"], []).extend(tuple(v.co) for v in g["bm"].verts)
    return _MESH[name]


def _box(pts):
    return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


@pytest.mark.parametrize("name", CONTRATO)
def test_models_follow_the_contract(name):
    limit, labels = CONTRATO[name]
    row = _rows()[name]
    assert row["script"] == "Corrida.py" and row["triangles"] <= limit, (name, row["triangles"])
    assert row["pivot"] is True or "attach" in row, name
    assert labels <= {p.split("_")[0] for p in row["parts"]}, (name, labels - {p.split("_")[0] for p in row["parts"]})
    assert os.path.exists(os.path.join(BLENDER, "out", name + ".fbx")), name
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        assert re.search(rf"^\t{name} = \d+,", f.read(), re.M), f"{name} falta no Config.Models"


def test_every_model_of_the_script_is_in_the_contract():
    assert {r["name"] for r in _rows().values() if r["script"] == "Corrida.py"} == set(CONTRATO)


@pytest.mark.parametrize("name", PORTICOS)
def test_the_arch_leaves_the_road_and_the_walkway_free(name):
    """Embaixo do pórtico passa todo mundo: nada abaixo de 15 studs em cima da pista e do meio-fio; o pé inteiro fica na calçada e deixa 5 studs dela livres."""
    pts = [p for label, ps in _mesh(name).items() if label != "Pivot" for p in ps]
    low = [p for p in pts if p[1] < 15 and abs(p[0]) < CALCADA[0] - 0.05]
    assert not low, (name, min(abs(p[0]) for p in low))
    assert CALCADA[1] - max(abs(p[0]) for p in pts) >= 5, name


@pytest.mark.parametrize("name,size", [("PorticoLargada", (14, 4)), ("PorticoChegada", (14, 4)), ("CronometroPlaca", (4.5, 2))])
def test_the_panel_is_one_flat_face_on_both_sides(name, size):
    """O código escreve a contagem no Painel: uma caixa lisa (12 triângulos), de frente para -Z e para +Z, e nada do modelo na frente dela."""
    mesh = _mesh(name)
    lo, hi = _box(mesh["Painel"])
    assert len(mesh["Painel"]) == 8 and hi[0] - lo[0] >= size[0] - 1e-3 and hi[1] - lo[1] >= size[1] - 1e-3, (name, lo, hi)
    assert abs(lo[0] + hi[0]) < 1e-3 and abs(lo[2] + hi[2]) < 1e-3, (name, lo, hi)
    for label, pts in mesh.items():
        for x, y, z in pts:
            ahead = abs(z) > hi[2] + 0.02 and lo[0] + 0.02 < x < hi[0] - 0.02 and lo[1] + 0.02 < y < hi[1] - 0.02
            assert label == "Painel" or not ahead, (name, label, round(x, 2), round(y, 2), round(z, 2))


def test_the_plaza_clock_fits_the_sidewalk():
    """Fica na calçada o dia inteiro: até 6 studs de largura com as asas (também batendo), de pé no chão, uns 7 de altura."""
    mesh = _mesh("CronometroPlaca")
    lo, hi = _box([p for label, ps in mesh.items() if label != "Pivot" for p in ps])
    assert hi[0] - lo[0] <= 6 and abs(lo[1]) < 0.02 and 6.5 <= hi[1] <= 8, (lo, hi)


def _solid(name, *fora):
    return [p for label, ps in _mesh(name).items() if label != "Pivot" and label not in fora for p in ps]


@pytest.mark.parametrize("cheio,murcho", MURCHOS.items())
def test_the_deflated_arch_lies_where_the_full_one_stands(cheio, murcho):
    """A cena troca um pelo outro enquanto o ventilador sopra: os mesmos pés na calçada, o ventilador no mesmo ponto, e o pano baixinho."""
    rows = _rows()
    assert rows[murcho]["spin_axes"]["Helice"] == rows[cheio]["spin_axes"]["Helice"]
    a, b = _box(_solid(cheio)), _box(_solid(murcho))
    for k in (0, 1):
        assert a[k][0] == pytest.approx(b[k][0], abs=0.3), (cheio, a, b)
    assert b[1][1] < 5.2, (murcho, b)


def test_the_ribbon_halves_meet_in_the_middle():
    """Uma fita só até alguém passar: as metades vão das pernas ao meio, sem buraco, na altura do peito; cada uma gira na sua perna."""
    axes = _rows()["FitaChegada"]["spin_axes"]
    (elo, ehi), (dlo, dhi) = _box(_mesh("FitaChegada")["FitaE"]), _box(_mesh("FitaChegada")["FitaD"])
    assert elo[0] <= -CALCADA[0] and dhi[0] >= CALCADA[0], (elo, dhi)
    assert 0 <= ehi[0] - dlo[0] < 0.6, (ehi, dlo)
    assert 1.9 < min(elo[1], dlo[1]) and max(ehi[1], dhi[1]) < 3.7
    assert axes["FitaE"]["point"][0] == -axes["FitaD"]["point"][0] and axes["FitaE"]["axis"] == [0.0, 1.0, 0.0]


@pytest.mark.parametrize("name", ["MedalhaOuro", "MedalhaPrata", "MedalhaBronze"])
def test_the_medal_hangs_on_the_chest(name):
    """No frame do UpperTorso do R15 (2 x 1,6 x 1, a origem no pé do pescoço): o disco na frente do peito, sem entrar nele, e a fita por cima dos ombros."""
    row, mesh = _rows()[name], _mesh(name)
    assert row["attach"]["part"] == "UpperTorso", row["attach"]
    lo, hi = _box(mesh["Medalha"])
    assert hi[2] <= -0.5 and -1.7 < lo[1] and hi[1] < 0 and abs(lo[0] + hi[0]) < 0.02, (lo, hi)
    assert max(p[2] for p in mesh["Fita"]) >= 0.5 and max(p[1] for p in mesh["Fita"]) < 0.3


def test_the_golden_sneakers_wear_the_r15_feet():
    """O pé do R15 (1 x 0,3 x 1, em x = -0,5 e 0,5) some inteiro dentro de cada tênis, e a sola pisa no chão."""
    mesh = _mesh("TenisOuro")
    for label, x in (("PeE", -0.5), ("PeD", 0.5)):
        lo, hi = _box(mesh[label])
        assert lo[0] < x - 0.5 and hi[0] > x + 0.5 and lo[2] < -0.5 and hi[2] > 0.5 and hi[1] > 0.6 and abs(lo[1]) < 0.02, (label, lo, hi)


def test_the_van_is_fifteen_long_and_its_door_slides():
    """Uns 15 de comprimento, de rodas no chão. A porta do lado direito corre para trás, por fora da lataria, e o vão que ela abre deixa um boneco passar;
    aberta, ela não passa da traseira."""
    row, mesh = _rows()["PeruaCorrida"], _mesh("PeruaCorrida")
    lo, hi = _box(_solid("PeruaCorrida"))
    assert 14 <= hi[2] - lo[2] <= 15.5 and abs(lo[1]) < 0.05 and hi[0] - lo[0] < 9, (lo, hi)
    door = row["slide_axes"]["PortaLado"]
    dlo, dhi = _box(mesh["PortaLado"])
    assert door["direction"] == [0.0, 0.0, 1.0] and dlo[0] > 2 and dhi[2] + door["distance"] < hi[2] - 2, (door, dlo, dhi)
    assert dhi[2] - dlo[2] >= 2.9 and dhi[1] - dlo[1] >= 4.5 and door["distance"] >= dhi[2] - dlo[2] - 0.2
    for label in ("RodaF", "RodaT"):
        point = row["spin_axes"][label]["point"]
        assert min(p[1] for p in mesh[label]) == pytest.approx(0, abs=0.05) and point[1] == pytest.approx(max(p[1] for p in mesh[label]) / 2, abs=0.05), label


def test_pigeon_joints_and_poses():
    """As juntas do models.json são as da tabela JUNTAS_POMBO, as poses só citam peças que existem, e o flash fica por cima da câmera."""
    corrida = _script()
    row, mesh = _rows()["PomboFotografo"], _mesh("PomboFotografo")
    for label, (parent, point) in corrida.JUNTAS_POMBO.items():
        assert label in mesh and (parent is None or parent in corrida.JUNTAS_POMBO), label
        if label != "Corpo":
            assert row["spin_axes"][label]["point"] == pytest.approx(list(point), abs=1e-3), label
    assert {"esperando", "mirando", "clique", "comemorando"} <= set(corrida.POSES_POMBO)
    for pose in corrida.POSES_POMBO.values():
        assert set(pose) <= set(corrida.JUNTAS_POMBO) | {"Sobe"}
    lo, hi = _box(_solid("PomboFotografo"))
    assert abs(lo[1]) < 0.05 and 2.4 <= hi[1] <= 3, (lo, hi)
    assert min(p[1] for p in mesh["Flash"]) > max(p[1] for p in mesh["AsaE"]), "o flash fica livre das asas"


def test_capybara_joints_and_poses():
    """As juntas do models.json são as da tabela JUNTAS; as poses só citam peças que existem; ela tem uns 5,5 studs."""
    corrida = _script()
    row, mesh = _rows()["CapivaraJuiza"], _mesh("CapivaraJuiza")
    for label, (parent, point) in corrida.JUNTAS.items():
        assert label in mesh and (parent is None or parent in corrida.JUNTAS), label
        if label != "Corpo":
            assert row["spin_axes"][label]["point"] == pytest.approx(list(point), abs=1e-3), label
    assert {"esperando", "tres", "dois", "um", "ja", "comemorando"} <= set(corrida.POSES)
    for pose in corrida.POSES.values():
        assert set(pose) <= set(corrida.JUNTAS) | {"Sobe"}
    lo, hi = _box([p for label, ps in mesh.items() if label not in ("Pivot", "Bandeira") for p in ps])
    assert abs(lo[1]) < 0.03 and 5.2 <= hi[1] <= 6, (lo, hi)


def test_podium_steps():
    """O lugar de cada campeão (PODIO) é o tampo de verdade do degrau dele, o 1 no meio e mais alto."""
    corrida = _script()
    tops = _mesh("Podio")["Tampo"]
    for place, (x, y, z) in corrida.PODIO.items():
        near = [p[1] for p in tops if abs(p[0] - x) < 1.0 and abs(p[2] - z) < 1.0]
        assert near and max(near) == pytest.approx(y, abs=0.1), place
    assert corrida.PODIO[1][1] > corrida.PODIO[2][1] > corrida.PODIO[3][1]


@pytest.mark.parametrize("name", ["corrida", "medalha_1", "medalha_2", "medalha_3", "garrafinha"])
def test_icons(name):
    """256 x 256, fundo transparente, o desenho inteiro dentro do quadro, e o nome na lista de imagens."""
    from PIL import Image

    with Image.open(os.path.join(AVENIDA, "art", "icons", name + ".png")) as im:
        assert im.size == (256, 256) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (255, 0), (0, 255), (255, 255)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 1 and y0 >= 1 and x1 <= 255 and y1 <= 255 and max(x1 - x0, y1 - y0) >= 200
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "AssetIds.luau"), encoding="utf-8") as f:
        assert re.search(rf'^\t{name} = "', f.read(), re.M), f"{name} falta no AssetIds"
