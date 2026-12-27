"""O que os testes das duas metades do povo da rua têm em comum (test_povo_a.py e test_povo_b.py: art/blender/PovoA.py e PovoB.py, Config.PedestrianLook): a ficha
de cada pessoa, ela vestida com o corpo de todos, e as conferências, que recebem a turma. Não é um teste: quem roda são os dois arquivos."""
import importlib
import math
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
LIMB = re.compile(r"^(Head|Torso|Hip|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")
WINK = ["HeadPisca", "HeadPiscaRisco"]


def _text():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        return f.read()


def look():
    return re.search(r"^Config\.PedestrianLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)


SHEETS = {re.search(r'\bId = "(\w+)"', p).group(1): p for p in re.findall(r"^\t\t\{(.*?)^\t\t\},", look(), re.S | re.M)}


def names(who, key):
    """Os rótulos de um campo da ficha: { "HeadPisca", ... } ou um só."""
    found = re.search(rf'\b{key} = (?:\{{([^{{}}]*)\}}|("\w+"))', SHEETS[who])
    return re.findall(r'"(\w+)"', found.group(1) or found.group(2) or "") if found else []


def roupa(who):
    """O que ela veste do corpo de todos: { parte: [peça, cor, ...] }, o dela por cima do comum."""
    common = re.search(r"^\tWear = \{\n(.*?)^\t\},", look(), re.S | re.M).group(1)
    base = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", common)}
    own = {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", SHEETS[who])}
    return base | own


def wears(who):
    return {p: p.split("_")[0] for p in rows()["Pov" + who]["parts"] if p != "Pivot"}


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


def cut(pts):
    """Uma face em triângulos virados para o mesmo lado que ela. O leque só serve para a que não tem canto para dentro (o corpo da guitarra tem)."""
    if len(pts) > 4:
        from mathutils import Vector
        from mathutils.geometry import normal, tessellate_polygon

        flat = [Vector(p) for p in pts]
        out, face = [[pts[i] for i in t] for t in tessellate_polygon([flat])], normal(flat)
        return [t if (Vector(t[1]) - Vector(t[0])).cross(Vector(t[2]) - Vector(t[0])).dot(face) > 0 else t[::-1] for t in out]
    return [[pts[0], pts[i], pts[i + 1]] for i in range(1, len(pts) - 1)]


_corpo = {}


class Turma:
    """Uma metade do povo: o script do Blender, os Ids e o que cada uma leva. `extra`: o membro das peças que não ficam em nenhum (a bola vai na raiz)."""

    def __init__(self, script, held, extra=()):
        self.name, self.held, self.extra, self.dressed = script, held, extra, {}
        self.models = {"Pov" + who: (script, TRIS, PARTS) for who in held}

    def script(self):
        pytest.importorskip("bpy")
        return importlib.import_module(self.name)

    def vestido(self, who):
        """Ela de pé, do tamanho do jogo, com o corpo de todos e sem o olho fechado: [(rótulo, [3 pontos])]."""
        if who not in self.dressed:
            tall, wide, head = self.script().SIZES[who]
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
                    out.extend((label, t) for t in cut([place(label, v, k) for v in (f if k > 0 else f[::-1])]))
            add("Head(corpo)", _corpo["Cabeca"])
            for spot, worn in roupa(who).items():
                for piece in worn[::2] if spot in SPOTS else []:
                    for side in ("",) if spot in ("Torso", "Hip") else ("R", "L"):
                        add(f"{spot}{side}(corpo)", _corpo[piece], -1 if side == "L" else 1)
            for g in build("Pov" + who, self.models).groups.values():
                if g["label"] != "Pivot" and g["label"] not in WINK:
                    add(g["label"], [[v.co.copy() for v in f.verts] for f in g["bm"].faces])
            self.dressed[who] = out
        return self.dressed[who]

    # --------------------------------------------------------------------------------------------------------------------- o modelo e a ficha

    def stats(self, who):
        check_stats("Pov" + who, self.models)

    def script_builds_what_models_json_says(self):
        check_script(self.name, self.models)

    def the_sheet_and_the_drawing_agree(self, who):
        """O modelo novo no lugar do antigo, do tamanho do desenho, com os campos do rosto; e todo rótulo começa pelo membro em que vai soldado."""
        sheet, got = SHEETS[who], set(wears(who).values())
        assert f'Model = "Pov{who}"' in sheet and "Eyes = true" in sheet, who
        assert names(who, "Wink") == WINK and names(who, "Scream") == ["HeadBoca"] and names(who, "Mouth") == [], "o rosto é o do modelo"
        assert {"HeadOlho", "HeadPupila", "HeadBoca", *WINK} <= got, sorted(got)
        assert len([p for p, label in wears(who).items() if label == "HeadBoca"]) == 1, "a boca que abre no susto é uma peça só"
        assert (*numbers(sheet, "Scale"), float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))) == self.script().SIZES[who]
        assert all(LIMB.match(label) or label in self.extra for label in got), sorted(got)
        assert rows()["Pov" + who]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
        kit = {p.split("_")[0] for p in rows()["PedCorpo"]["parts"]}
        for spot, worn in roupa(who).items():
            assert set(worn if spot == "Mouth" else worn[::2]) <= kit, (spot, worn)
            for color in worn[1::2] if spot != "Mouth" else []:
                assert re.search(rf"\b{color} = \{{ \d+, \d+, \d+ \}}", sheet), (spot, color)
        assert set(self.held[who]) <= got, "o que ela leva"

    # --------------------------------------------------------------------------------------------------------------------- vestida e em pé

    def nothing_below_the_ground(self, who):
        lo = min(p[1] for _, t in self.vestido(who) for p in t)
        assert -0.06 <= lo <= 0.02, lo

    def dressed_without_holes(self, who):
        """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco)."""
        bad, total = backs(self.vestido(who), 5)
        assert total > 7000 and len(bad) <= 0.006 * total, (len(bad), total, bad[:14])

    def nothing_inside_out(self, who):
        """Membro por membro, sem os outros na frente: de trás de cada face do que é dela não se vê o lado de fora. O que vai na mão vira para todo lado (o mapa em
        pé fica deitado, e o desenho do avesso só apareceria na mania); no resto não vale olhar de baixo (a barra da saia e a do paletó são abertas), e a cabeça
        fica por cima da gola."""
        self.script()
        from mathutils import Vector

        limbs = {}
        for label, t in self.vestido(who):
            limbs.setdefault(re.match(r"Head|Torso|Hip|Root|[A-Z][a-z]+[RL]", label).group(0), []).append((label, [Vector(p) for p in t]))
        limbs["Torso"] += [row for row in limbs["Head"] if row[0] == "Head(corpo)"]
        wrong = {}
        for limb, faces in limbs.items():
            tree = _tree([t for _, t in faces])
            for label, (a, b, c) in faces:
                n = (b - a).cross(c - a)
                if "(corpo)" in label or n.length < 2e-5:
                    continue
                area, n, mid = n.length / 2, n.normalized(), (a + b + c) / 3
                u = n.orthogonal().normalized()
                v = n.cross(u)
                cone = [-n] + [(u * math.cos(q) + v * math.sin(q)) * 0.66 - n * 0.75 for q in (k * math.pi / 4 for k in range(8))]
                free = [d for d in cone if tree.ray_cast(mid + d * 0.004, d, 9)[0] is None and (limb[:4] in ("Hand", "Fore") or d.y > -0.35)]
                if len(free) >= 4:
                    wrong[label] = wrong.get(label, 0) + area
        assert not [k for k, v in wrong.items() if v > 0.08], {k: round(v, 3) for k, v in wrong.items()}

    def nothing_is_loose(self, who):
        """Toda peça encosta no corpo ou em outra peça do mesmo membro: nada boiando em volta dela."""
        self.script()
        from mathutils import Vector

        limbs = {}
        for label, t in self.vestido(who):
            if label not in self.extra:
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

    def the_eyes_are_always_in_sight(self, who):
        """Nada (cabelo, boné, chapéu, nariz, o que leva no ombro) tapa a pupila: de frente, dos lados e de cima, que é de onde a câmera do jogo olha."""
        self.script()
        from mathutils import Vector

        parts = self.vestido(who)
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

    def the_wink_covers_the_eye(self, who):
        """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some. O esquerdo continua aberto."""
        self.script()
        from mathutils import Vector

        m = build("Pov" + who, self.models)
        lid = _tree([[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] in WINK for f in g["bm"].faces])
        pupil = [p for p in points(m, "HeadPupila") if p.x > 0]
        assert len(pupil) >= 6
        for p in pupil:
            assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
        assert min(p.x for p in points(m, *WINK)) > -0.06, "o olho esquerdo continua aberto"

    # --------------------------------------------------------------------------------------------------------------------- uma não é a outra

    def shapes(self):
        """A silhueta de cada uma, de longe: a largura de cada faixa do corpo, de frente e de lado, e a altura."""
        shape = {}
        for who in self.held:
            pts = [p for _, t in self.vestido(who) for p in (*t, tuple(sum(q[k] for q in t) / 3 for k in range(3)))]
            shape[who] = [max((abs(p[axis]) for p in pts if k / 12 <= p[1] / 7 <= (k + 1) / 12), default=0) / 7 for axis in (0, 2) for k in range(12)] + [max(p[1] for p in pts) / 7]
        return shape


def silhouettes(shape):
    """De longe, uma não se confunde com a outra."""
    who = list(shape)
    for a, one in enumerate(who):
        for two in who[a + 1:]:
            gap = sum(abs(x - y) for x, y in zip(shape[one], shape[two])) / 25
            assert gap > 0.02, (one, two, round(gap, 3))
