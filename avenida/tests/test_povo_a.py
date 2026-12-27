"""Metade do povo da rua, refeita (art/blender/PovoA.py, Config.PedestrianLook): o peso e as peças de cada pessoa, os rótulos do rosto que o jogo procura, o tamanho
igual ao da ficha, nada abaixo do chão, a roupa sem buraco e sem nada solto, o olho sempre à vista (de frente, dos lados e de quem olha de cima) e a silhueta de
cada uma. O jeito de cada uma se mexer fica no pedestres_spec.luau."""
import importlib
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, build, check_script, check_stats, points, rows  # noqa: E402
from test_ladroes import _tree, numbers  # noqa: E402
from test_segurancas_loja import SPOTS, backs  # noqa: E402

TRIS, PARTS = 1450, 22  # do que é só de cada uma (o corpo é o de todos)
WHO = ("Surfista", "Vendedor", "Executivo", "DJ", "Jardineiro", "Madame")
MODELS = {"Pov" + who: ("PovoA", TRIS, PARTS) for who in WHO}
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
WINK = ["HeadPisca", "HeadPiscaRisco"]
HELD = {"Surfista": ("HandRPrancha",), "Vendedor": ("TorsoIsopor", "TorsoTampa", "TorsoPicole1"), "Executivo": ("HandLMaleta", "HandRCopo", "HandRTampa", "ForeLRelogio", "TorsoGravata"),
        "DJ": ("HeadOculos", "HeadFone", "TorsoSom", "TorsoAlto"), "Jardineiro": ("HeadChapeu", "HandRRegador", "HandRBico", "TorsoVaso", "TorsoFolha"), "Madame": ("HeadLenco", "HeadOculos", "HandLBolsa", "HandLCaramelo", "HandLFocinho")}  # o que cada uma leva


def _text():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def _look():
    return re.search(r"^Config\.PedestrianLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)


SHEETS = {re.search(r'\bId = "(\w+)"', p).group(1): p for p in re.findall(r"^\t\t\{(.*?)^\t\t\},", _look(), re.S | re.M)}


def names(who, key):
    """Os rótulos de um campo da ficha: { "HeadPisca", ... } ou um só."""
    found = re.search(rf'\b{key} = (?:\{{([^{{}}]*)\}}|("\w+"))', SHEETS[who])
    return re.findall(r'"(\w+)"', found.group(1) or found.group(2) or "") if found else []


def roupa(who):
    """O que ela veste do corpo de todos: { parte: [peça, cor, ...] }, o dela por cima do comum."""
    common = re.search(r"^\tWear = \{\n(.*?)^\t\},", _look(), re.S | re.M).group(1)
    base = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", common)}
    own = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", SHEETS[who])}
    return base | own


def wears(who):
    return {p: p.split("_")[0] for p in rows()["Pov" + who]["parts"] if p != "Pivot"}


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("PovoA")


_dressed, _corpo = {}, {}


def vestido(who):
    """Ela de pé, do tamanho do jogo, com o corpo de todos e sem o olho fechado: [(rótulo, [3 pontos])]."""
    if who not in _dressed:
        S = script()
        tall, wide, head = S.SIZES[who]
        neck = 3.4

        def place(label, v, k=1):
            if label.startswith("Head"):
                return (v.x * k * head, neck * tall + (v.y - neck) * head, v.z * head)
            return (v.x * k * wide, v.y * tall, v.z * wide)
        if not _corpo:
            for g in sys.modules["Pedestres"].build(["PedCorpo"])[0].groups.values():
                if g["label"] != "Pivot":
                    _corpo.setdefault(g["label"], []).extend([v.co.copy() for v in f.verts] for f in g["bm"].faces)
        out = []

        def add(label, faces, k=1):
            for f in faces:
                pts = [place(label, v, k) for v in (f if k > 0 else f[::-1])]
                out.extend((label, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
        add("Head(corpo)", _corpo["Cabeca"])
        for spot, pieces in roupa(who).items():
            for piece in pieces[::2] if spot in SPOTS else []:
                for side in ("",) if spot in ("Torso", "Hip") else ("R", "L"):
                    add(f"{spot}{side}(corpo)", _corpo[piece], -1 if side == "L" else 1)
        for g in build("Pov" + who, MODELS).groups.values():
            if g["label"] != "Pivot" and g["label"] not in WINK:
                add(g["label"], [[v.co.copy() for v in f.verts] for f in g["bm"].faces])
        _dressed[who] = out
    return _dressed[who]


# ------------------------------------------------------------------------------------------------------------------------------- o modelo e a ficha


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("PovoA", MODELS)


@pytest.mark.parametrize("who", WHO)
def test_the_sheet_and_the_drawing_agree(who):
    """O modelo novo no lugar do antigo, do tamanho do desenho, com os campos do rosto; e todo rótulo começa pelo membro em que vai soldado."""
    sheet, got = SHEETS[who], set(wears(who).values())
    assert f'Model = "Pov{who}"' in sheet and "Eyes = true" in sheet, who
    assert names(who, "Wink") == WINK and names(who, "Scream") == ["HeadBoca"] and names(who, "Mouth") == [], "o rosto é o do modelo"
    assert {"HeadOlho", "HeadPupila", "HeadBoca", *WINK} <= got, sorted(got)
    assert len([p for p, label in wears(who).items() if label == "HeadBoca"]) == 1, "a boca que abre no susto é uma peça só"
    assert (*numbers(sheet, "Scale"), float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))) == script().SIZES[who]
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert rows()["Pov" + who]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{ \d+, \d+, \d+ \}}", sheet), (spot, color)
    assert set(HELD[who]) <= got, "o que ela leva"


def test_no_name_twice():
    """Ninguém da rua tem o nome de outra pessoa do jogo que se vê de perto (já existe um Seu Zé na portaria das casas)."""
    found = re.findall(r'\bId = "\w+", Name = "([^"]+)"', _look())
    assert len(found) == len(set(found)) == 12, found


# ------------------------------------------------------------------------------------------------------------------------------- vestida e em pé


@pytest.mark.parametrize("who", WHO)
def test_nothing_below_the_ground(who):
    lo = min(p[1] for _, t in vestido(who) for p in t)
    assert -0.06 <= lo <= 0.02, lo


@pytest.mark.parametrize("who", WHO)
def test_dressed_without_holes(who):
    """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
    bad, total = backs(vestido(who), 5)
    assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])


def pieces(faces):
    """Os pedaços de uma malha que não dividem nenhum ponto."""
    boss = list(range(len(faces)))

    def top(i):
        while boss[i] != i:
            boss[i] = boss[boss[i]]
            i = boss[i]
        return i
    seen = {}
    for i, f in enumerate(faces):
        for p in f:
            boss[top(i)] = top(seen.setdefault(tuple(round(v, 3) for v in p), i))
    out = {}
    for i, f in enumerate(faces):
        out.setdefault(top(i), []).append(f)
    return list(out.values())


@pytest.mark.parametrize("who", WHO)
def test_nothing_is_loose(who):
    """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dela."""
    script()
    from mathutils import Vector

    limbs = {}
    for label, t in vestido(who):
        limbs.setdefault(re.match(r"Head|Torso|Hip|[A-Z][a-z]+[RL]", label).group(0), {}).setdefault(label, []).append([Vector(p) for p in t])
    loose = []
    for limb, by_label in limbs.items():
        islands = [("", [t for label, ts in by_label.items() if "(corpo)" in label for t in ts])]
        islands += [(label, faces) for label, ts in by_label.items() if "(corpo)" not in label for faces in pieces(ts)]
        trees = [_tree(faces) for _, faces in islands]
        for i, (label, faces) in enumerate(islands):
            spots = [p for f in faces for p in (*f, sum(f, Vector()) / 3)]
            gap = min((tree.find_nearest(p)[3] for k, tree in enumerate(trees) if k != i for p in spots), default=9)
            if label and gap > 0.035:
                loose.append((label, round(gap, 3), [round(v, 2) for v in faces[0][0]]))
    assert not loose, loose


@pytest.mark.parametrize("who", WHO)
def test_the_eyes_are_always_in_sight(who):
    """Nada (cabelo, boné, chapéu, nariz, o que leva no ombro) tapa a pupila: de frente, dos lados e de cima, que é de onde a câmera do jogo olha."""
    script()
    from mathutils import Vector

    parts = vestido(who)
    tree, labels = _tree([t for _, t in parts]), [label for label, _ in parts]
    for side in (-1, 1):
        spots = [sum((Vector(p) for p in t), Vector()) / 3 for label, t in parts if label == "HeadPupila" and side * sum(p[0] for p in t) > 0]
        assert len(spots) >= 5, "são duas pupilas"
        for turn, up in ((0, 0), (0.35, 0.1), (-0.35, 0.1), (0, 0.25), (0, 0.466)):  # o último: 25 graus de cima
            seen = 0
            for p in spots:
                eye = p + Vector((turn, up, -1)).normalized() * 6
                _, _, index, _ = tree.ray_cast(eye, (p - eye).normalized())
                seen += index is not None and labels[index] in ("HeadPupila", "HeadOlho")
            assert seen >= 0.8 * len(spots), (who, side, (turn, up), seen, len(spots))


@pytest.mark.parametrize("who", WHO)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some. O esquerdo continua aberto."""
    script()
    from mathutils import Vector

    m = build("Pov" + who, MODELS)
    lid = _tree([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] in WINK for f in g["bm"].faces])
    pupil = [p for p in points(m, "HeadPupila") if p.x > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    assert min(p.x for p in points(m, *WINK)) > -0.06, "o olho esquerdo continua aberto"


# ------------------------------------------------------------------------------------------------------------------------------- uma não é a outra


def test_silhouettes():
    """De longe, uma não se confunde com a outra: a largura de cada faixa do corpo, de frente e de lado."""
    shape = {}
    for who in WHO:
        pts = [p for _, t in vestido(who) for p in (*t, tuple(sum(q[k] for q in t) / 3 for k in range(3)))]
        shape[who] = [max((abs(p[axis]) for p in pts if k / 12 <= p[1] / 7 <= (k + 1) / 12), default=0) / 7 for axis in (0, 2) for k in range(12)] + [max(p[1] for p in pts) / 7]
    for a, one in enumerate(WHO):
        for two in WHO[a + 1:]:
            gap = sum(abs(x - y) for x, y in zip(shape[one], shape[two])) / 25
            assert gap > 0.02, (one, two, round(gap, 3))
