"""Os veículos da corrida (art/blender/Veiculos.py, Config.Rides): o peso, as juntas e os pontos do corpo do contrato, o Shared/RideShapes.luau em dia com o desenho,
as faces para fora e nada furando o chão; e as figurinhas da garagem (art/icones_veiculos.py). O jeito de andar (o pé no pedal, a mão no guidão) é do
rides_moves_spec.luau, que usa os mesmos pontos."""
import itertools
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")

# nome -> (triângulos, peças, as juntas que o movimento procura, os pontos do corpo)
CONTRATO = {
    "VeicBicicleta": (2500, 24, {"Guidao", "RodaF", "RodaT", "Pedivela", "PedalD", "PedalE", "FitaA", "FitaB", "FitaC", "Pombo"}, {"PeD", "PeE", "MaoD", "MaoE", "Assento"}),
    "VeicPatinete": (2500, 24, {"Guidao", "RodaF", "RodaT", "Catavento", "Pato", "Ponta", "Tabua", "Freio"}, {"PeD", "PeE", "PeFreio", "MaoD", "MaoE"}),
    "VeicHoverboard": (2500, 24, {"Corpo", "AsaE", "AsaD", "Rabo", "Ponta"}, {"PeD", "PeE"}),
    # o caixote da cena de quem abriu um veículo (Shared/RideCut)
    "VeicCaixa": (2500, 24, {"Fundo", "ParedeF", "ParedeT", "ParedeE", "ParedeD", "Tampa", "Sol", "Mico"}, {"Topo"}),
}
FIGURINHAS = ["veic_bicicleta", "veic_patinete", "veic_rolima", "veic_hoverboard", "veic_carrinho", "veic_capivara"]


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def _rows():
    return {row["name"]: row for row in json.loads(_read(BLENDER, "out", "models.json"))}


_BUILT = {}


def _script():
    pytest.importorskip("bpy")
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    import Veiculos

    if not _BUILT:
        _BUILT.update({m.name: m for m in Veiculos.build()})
    return Veiculos


@pytest.mark.parametrize("name", CONTRATO)
def test_ride_models_follow_the_contract(name):
    limit, parts, joints, _ = CONTRATO[name]
    row = _rows()[name]
    assert row["script"] == "Veiculos.py" and row["pivot"] is True
    assert row["triangles"] <= limit and row["limit"] <= limit, row["triangles"]
    assert len(row["parts"]) <= parts, len(row["parts"])
    labels = {p.split("_")[0] for p in row["parts"]}
    assert joints <= labels, joints - labels
    assert os.path.exists(os.path.join(BLENDER, "out", name + ".fbx"))
    assert re.search(rf"^\t{name} = \d+,", _read(SHARED, "Config.luau"), re.M), f"{name} falta no Config.Models"


def test_shapes_file_is_what_the_drawing_says():
    """As juntas e os pontos que o jogo usa são os do desenho de agora: mexeu no Veiculos.py, rode o build_all.py Veiculos."""
    veiculos = _script()
    assert _read(SHARED, "RideShapes.luau") == veiculos.texto()


def test_the_tail_lamp_is_glass_with_the_light_inside():
    """Luminária nova tem o vidro transparente e a lâmpada acesa aparecendo dentro: o vidro em volta, o neon no miolo, na mesma junta."""
    parts = _rows()["VeicHoverboard"]["parts"]
    assert any(p.startswith("Ponta_") and p.endswith("_Glass") for p in parts) and any(p.startswith("Ponta_") and p.endswith("_Neon") for p in parts), parts
    assert "_Glass$" in _read(SHARED, "RideModel.luau"), "quem deixa o vidro transparente é o RideModel"


@pytest.mark.parametrize("name", CONTRATO)
def test_joints_and_points_exist_in_the_drawing(name):
    veiculos = _script()
    _, _, joints, points = CONTRATO[name]
    assert joints <= set(veiculos.JUNTAS[name]) and points <= set(veiculos.PONTOS[name])
    seen = set()
    for label, (_, parent) in veiculos.JUNTAS[name].items():
        assert parent is None or parent in seen, f"{label}: o pai vem antes"
        seen.add(label)
    drawn = {g["label"] for g in _BUILT[name].groups.values()}
    assert set(veiculos.JUNTAS[name]) <= drawn, "junta sem peça"
    assert len(veiculos.RESERVA[name]) >= 6, "sem o modelo enviado, a silhueta aparece em bolas"


@pytest.mark.parametrize("name", CONTRATO)
def test_ride_shells_face_out_and_stay_above_the_ground(name):
    from mathutils import Vector

    _script()
    low = 0.0
    for g in _BUILT[name].groups.values():
        bm = g["bm"]
        bm.faces.ensure_lookup_table()
        todo = set(bm.faces)
        while todo:
            island, queue = [], [todo.pop()]
            while queue:
                f = queue.pop()
                island.append(f)
                for e in f.edges:
                    for other in e.link_faces:
                        if other in todo:
                            todo.discard(other)
                            queue.append(other)
            if all(len(e.link_faces) == 2 for f in island for e in f.edges):
                vol = sum(f.verts[0].co.dot(f.verts[k].co.cross(f.verts[k + 1].co)) for f in island for k in range(1, len(f.verts) - 1))
                assert vol > 0, f"{g['label']}: peça virada do avesso"
        low = min([low] + [Vector(v.co).y for v in bm.verts])
    assert low >= -0.06, low


# as figurinhas ----------------------------------------------------------------------------------------------------------------------

def _sticker(name):
    from PIL import Image

    return Image.open(os.path.join(AVENIDA, "art", "icons", name + ".png"))


@pytest.mark.parametrize("name", FIGURINHAS + ["veic_taca"])
def test_stickers(name):
    """512 x 512, fundo transparente, o desenho inteiro e grande no quadro, o contorno escuro em volta, e o nome esperando a ID no AssetIds."""
    with _sticker(name) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 460, (x0, y0, x1, y1)
        rim = [im.getpixel((x, y))[:3] for y in range(1, 511, 3) for x in range(1, 511) if alpha.getpixel((x, y)) > 200 and alpha.getpixel((x - 1, y)) < 200]
        assert sum(max(p) < 90 for p in rim) > 0.9 * len(rim), "sem o contorno escuro"
    for key in [name] + ([name + "_sombra"] if name in FIGURINHAS else []):
        assert re.search(rf'^\t{key} = "(rbxassetid://\d+)?",$', _read(SHARED, "AssetIds.luau"), re.M), f"{key} falta no AssetIds"


@pytest.mark.parametrize("name", FIGURINHAS)
def test_the_shadow_hides_the_colour_and_keeps_the_shape(name):
    """A sombra é o mesmo veículo, no mesmo lugar do quadro, sem o contorno e sem entregar a cor: só azul de noite."""
    with _sticker(name) as day, _sticker(name + "_sombra") as night:
        assert night.size == (512, 512) and night.mode == "RGBA"
        lit = {(x, y) for y in range(0, 512, 4) for x in range(0, 512, 4) if night.getpixel((x, y))[3] > 127}
        full = {(x, y) for y in range(0, 512, 4) for x in range(0, 512, 4) if day.getpixel((x, y))[3] > 127}
        assert len(lit - full) <= 0.01 * len(lit) and 0.45 < len(lit) / len(full) < 0.97, (len(lit), len(full))
        for x, y in lit:
            r, g, b, _ = night.getpixel((x, y))
            assert b > r + 20 and b > g + 10, (x, y, r, g, b)


def test_shadows_are_very_different():
    """Quem olha a garagem sabe que são seis coisas diferentes, mesmo no escuro."""
    def dark(name):
        with _sticker(name + "_sombra") as im:
            small = im.getchannel("A").resize((48, 48))
            return {(x, y) for y in range(48) for x in range(48) if small.getpixel((x, y)) > 127}
    shapes = {name: dark(name) for name in FIGURINHAS}
    for a, b in itertools.combinations(FIGURINHAS, 2):
        same = len(shapes[a] & shapes[b]) / len(shapes[a] | shapes[b])
        assert same < 0.7, f"{a} e {b}: {same:.2f}"


def test_the_garage_looks_from_the_same_side_as_the_sticker():
    """Sem a figurinha enviada, a garagem mostra o próprio modelo (RidePic), visto do mesmo lado que ela: quando ela chega, nada pula de lugar."""
    def eyes(text):
        return {k: tuple(float(v) for v in xyz.split(",")) for k, xyz in re.findall(r'"?(\w+)"?(?: =|:) (?:Vector3\.new)?\(([-\d., ]+)\)', text)}
    drawn, seen = _read(AVENIDA, "art", "icones_veiculos.py"), _read(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts", "RidePic.luau")
    drawn, seen = drawn[drawn.index("VISTAS = {"):], seen[seen.index("local EYES"):]
    views = eyes(drawn[: drawn.index("}")])
    assert len(views) == 6 and views == eyes(seen[seen.index("= {"): seen.index("\n}")])
