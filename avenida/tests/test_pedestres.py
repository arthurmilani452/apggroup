"""Os modelos do povo da rua (art/blender/Pedestres.py, Config.PedestrianLook): o corpo de todos e as 12 pessoas, o peso somado, as peças que o jogo procura
pelo rótulo, as juntas iguais às do Config e o cabelo que não deixa a pele aparecer. O jeito de andar e quem anda onde ficam no pedestres_spec.luau."""
import importlib
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)

AVENIDA = os.path.join(HERE, "..")
CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")
BODY = "PedCorpo"
PEOPLE = ("PedVo", "PedEntregador", "PedExecutivo", "PedEstudante", "PedCraque", "PedSurfista", "PedVendedor", "PedTurista", "PedRoqueiro", "PedDJ", "PedMadame", "PedJardineiro")
TOTAL = 12000  # a malha nova somada
OWN = 950  # as peças só da pessoa
LIMB = re.compile(r"^(Root|Head|Torso|Hip|(Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
_built = {}


def _look():
    with open(CONFIG, encoding="utf-8") as f:
        text = f.read()
    return text, re.search(r"^Config\.PedestrianLook = \{\n(.*?)^\}", text, re.S | re.M).group(1)


def _models():
    pytest.importorskip("bpy")
    if not _built:
        for m in importlib.import_module("Pedestres").build():
            _built[m.name] = m
    return _built


def _labels(name):
    return {p.split("_")[0] for p in rows()[name]["parts"] if p != "Pivot"}


def test_weight():
    """A malha nova somada fica em 12.000 triângulos (o corpo é um só para todos) e cada pessoa na tela, em até 900 além do corpo."""
    got = {name: rows()[name] for name in (BODY, *PEOPLE)}
    assert sum(r["triangles"] for r in got.values()) <= TOTAL, {n: r["triangles"] for n, r in got.items()}
    for name in PEOPLE:
        assert got[name]["triangles"] <= OWN, (name, got[name]["triangles"])
        assert got[name]["script"] == "Pedestres.py" and got[name]["pivot"] is True and got[name]["part_centers"]["Pivot"] == [0, 0, 0], name
        assert got[name]["attach"]["part"] == "R15", f"{name}: as faces escondidas em pé aparecem quando o braço levanta"
        assert 7 <= len(got[name]["parts"]) <= 16, (name, len(got[name]["parts"]))
    assert -0.06 <= got[BODY]["min"][1] <= 0.0, "o pé do boneco no chão"


def test_labels_match_the_game():
    """Toda peça da pessoa começa pelo membro em que vai soldada; o corpo tem as peças que o Config veste; e os nomes estão no Config.Models."""
    text, look = _look()
    for name in PEOPLE:
        assert all(LIMB.match(label) for label in _labels(name)), (name, sorted(_labels(name)))
        assert re.search(rf"^\t{name} = \d+,$", text, re.M), f"{name}: ponha {name} = 0 (ou a ID) no Config.Models"
        # quem já foi refeito (PovoA.py) veste o Pov*; o Ped* dele continua no jogo, sem uso
        assert look.count(f'Model = "{name}"') + look.count(f'Model = "Pov{name[3:]}"') == 1, name
    assert re.search(rf"^\t{BODY} = \d+,$", text, re.M) and f'Body = "{BODY}"' in look
    kit = _labels(BODY)
    worn = {"Cabeca", "Olho", "Pupila", "Susto"}
    for block in re.findall(r"\b(Mouth|Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot) = \{ ([^{}]*) \}", look):
        names = re.findall(r'"(\w+)"', block[1])
        worn |= set(names if block[0] == "Mouth" else names[::2])
    # as bocas do corpo só ficam sem dono quando todo mundo tem a boca no modelo (Mouth = {})
    own = look.count("Mouth = {},") + look.count("Mouth = {} ")
    spare = {"BocaRiso", "Dentes", "BocaMeia"} if own >= len(PEOPLE) - 1 else set()
    assert worn <= kit and kit - worn <= spare, (sorted(worn - kit), sorted(kit - worn))
    # a boca que grita e a bola existem no modelo de quem as tem
    for person in re.findall(r"^\t\t\{(.*?)^\t\t\},", look, re.S | re.M):
        model = re.search(r'Model = "(\w+)"', person).group(1)
        scream = re.search(r'Scream = "(\w+)"', person)
        assert not scream or scream.group(1) in _labels(model), model
        assert ("Ball = " in person) == any(label.startswith("Root") for label in _labels(model)), model


def test_rig_is_the_one_of_the_game():
    """As juntas do Pedestres.py são as do Config.PedestrianLook.Rig (o boneco dobra onde a malha foi feita para dobrar)."""
    pytest.importorskip("bpy")
    P = importlib.import_module("Pedestres")
    _, look = _look()
    assert float(re.search(r"\bRoot = ([\d.]+),", look).group(1)) == P.ROOT_Y
    got = {name: (parent, child, tuple(float(v) for v in at.split(","))) for name, parent, child, at in
           re.findall(r'\{ "(\w+)", "(\w+)", "(\w+)", \{ ([^{}]+) \} \}', look)}
    assert got == {k: (a, b, tuple(float(v) for v in at)) for k, (a, b, at) in P.JOINTS.items()}


def test_scripts_build_what_models_json_says():
    """O que o Pedestres.py desenha hoje é o que está no models.json (e no FBX que vai ser enviado)."""
    built = _models()
    import build_all
    assert "Pedestres" in build_all.SCRIPTS and set(built) == {BODY, *PEOPLE}
    for name, m in built.items():
        now, row = m.stats(), rows()[name]
        assert now["triangles"] == row["drawn"], name
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 1000


@pytest.mark.parametrize("name", PEOPLE)
def test_no_skin_through_the_hair(name):
    """O cabelo, o boné e o lenço cobrem o crânio: nenhum ponto das faces de fora fica por dentro dele (era a pele aparecendo em losangos na nuca)."""
    m = _models()[name]
    P = importlib.import_module("Pedestres")
    from mathutils import Vector
    middle = Vector((0, P.HEAD_Y, 0))
    covers = [g for g in m.groups.values() if g["label"] in ("HeadCabelo", "HeadCapacete", "HeadBone", "HeadLenco", "HeadAba")]
    if not covers:
        pytest.skip("sem casca na cabeça")
    bad = []
    for g in covers:
        for f in g["bm"].faces:
            c = f.calc_center_median()
            if f.normal.dot((c - middle).normalized()) < 0.5 or c.y < P.HEAD_Y - 0.3 or any(P.sunk(v.co, 0.0) > 0.001 for v in f.verts):
                continue  # o avesso, o que cai abaixo da orelha e a beirada, que morre na pele de propósito
            for p in (c, *((a.co + b.co) / 2 for a, b in zip(f.verts, [*f.verts[1:], f.verts[0]]))):
                if P.sunk(p, 0.0) > 0.004:
                    bad.append((g["label"], [round(v, 2) for v in p], round(P.sunk(p, 0.0), 3)))
    assert not bad, bad[:6]


def test_moods_are_pictures_not_words():
    """Nada de texto em cima de gente da rua: o susto, o grito, o celular, o cachorro bravo, o suor e a algema são desenhos (StarterPlayerScripts/Mood)."""
    from PIL import Image
    src = os.path.join(AVENIDA, "src")

    def read(*path):
        with open(os.path.join(src, *path), encoding="utf-8") as f:
            return f.read()
    ids = read("ReplicatedStorage", "Shared", "AssetIds.luau")
    for kind in ("susto", "grito", "celular", "bravo", "suor", "algema", "pergunta"):
        assert re.search(rf'^\tmood_{kind} = "(rbxassetid://\d+)?",$', ids, re.M), kind
        with Image.open(os.path.join(AVENIDA, "art", "icons", f"mood_{kind}.png")) as im:
            assert (im.size, im.mode) == ((512, 512), "RGBA"), kind
            assert all(im.getpixel(at)[3] == 0 for at in ((0, 0), (511, 0), (0, 511), (511, 511))), kind
            box = im.getchannel("A").getbbox()
            assert max(box[2] - box[0], box[3] - box[1]) >= 400, (kind, box)  # enche o quadro: é visto a 40 pixels
    assert "CROWD_" not in read("ReplicatedStorage", "Shared", "Strings.luau")
    client = ("StarterPlayer", "StarterPlayerScripts")
    crowd = read(*client, "Crowd.luau")
    assert "Locale" not in crowd and set(re.findall(r'"(Susto|Grito|Celular|Bravo|Suor|Algema)"', crowd)) == {"Susto", "Grito", "Celular", "Bravo"}
    for text in (crowd, read(*client, "Pedestrians.luau"), read(*client, "Critters.luau"), read("ServerScriptService", "Game", "PedestrianBodies.luau")):
        assert "TextLabel" not in text and "BillboardGui" not in text
