"""A tropa nova (art/blender/Policia2.py, Config.TroopLook): os mesmos cinco policiais, redesenhados, cada um nas três patentes (a de rua, a de colete e capacete e a de
elite): o peso de cada patente, os rótulos que o jogo procura, o tamanho igual ao da ficha, a farda sem buraco e sem nada solto, a silhueta de cada um e a arma
dentro da mão. E, com o modelo de verdade nas poses do Shared/PoliceClips: o olho sempre aparece, ninguém entra no chão e a arma chega na frente em até 0,1 s.
A patente de cada zona e o que acende ficam no policedress_spec.luau; as contas dos clipes, no policeclips_spec.luau."""
import importlib
import math
import os
import random
import re
import shutil

import pytest

from test_policia_3d import CLOSED, FACE, LIMB, PESSOAS, R15, SEEN, SIDED, WHEN, _text, _tree, check_file, numbers  # noqa: E402 (as pastas entram no caminho lá)
from test_cadeia_modelos import box, build, check_script, check_stats, labels, rows  # noqa: E402

PATENTES = ("Rua", "Tropa", "Elite")
MODELS = {"Pol2Corpo": ("Policia2", 2600, 16)} | {f"Pol2{p}": ("Policia2", 3700, 40) for p in PESSOAS}  # nome: (script, teto de triângulos do arquivo, máximo de peças sem a Pivot)
WORN = (2200, 26)  # o teto do que aparece de cada um ao mesmo tempo, numa patente (o arquivo leva as três; o jogo só monta uma)
TODAS = [(who, rank) for who in PESSOAS for rank in PATENTES]


def _look():
    return re.search(r"^Config\.TroopLook = \{\n(.*?)^\}", _text(), re.S | re.M).group(1)


def ficha():
    """A linha de cada um no Config.TroopLook.People, em texto."""
    people = _look().split("\tPeople = {\n")[1]
    return {re.search(r'Id = "(\w+)"', p).group(1): p for p in re.findall(r"^\t\t\{(.*?)^\t\t\},", people, re.S | re.M)}


def lista(who, key):
    return re.findall(r'"(\w+)"', re.search(rf"\b{key} = \{{([^{{}}]*)\}}", ficha()[who]).group(1))


def roupa(who):
    """O que ele veste do corpo: { parte: [peça, cor, ...] }, o dele por cima do da tropa."""
    def wear(text):
        return {key: re.findall(r'"(\w+)"', items) for key, items in re.findall(r"\b(Torso|Hip|Arm|Fore|Hand|Leg|Shin|Foot|Mouth) = \{([^{}]*)\}", text)}
    return wear(re.search(r"^\tWear = \{\n(.*?)^\t\},", _look(), re.S | re.M).group(1)) | wear(re.search(r"\bWear = \{ (.*) \},$", ficha()[who], re.M).group(1))


def script():
    pytest.importorskip("bpy")
    return importlib.import_module("Policia2Base")


def aparece(label, rank):
    base = script()
    return rank in base.SHOWN.get(base.rank_of(label), PATENTES)


_corpo, _em_pe = {}, {}


def em_pe(who):
    """Ele de pé, do tamanho do jogo: [(rótulo, membro, [3 pontos])], o corpo liso e as peças dele, das três patentes."""
    if who in _em_pe:
        return _em_pe[who]
    from mathutils import Vector

    tall, wide, head = script().SIZES[who]
    neck = 3.4

    def place(label, v, mirror):
        x, y, z = (-v.x if mirror else v.x), v.y, v.z
        if label.startswith("Head"):
            return Vector((x * head, neck * tall + (y - neck) * head, z * head))
        return Vector((x * wide, y * tall, z * wide))

    if not _corpo:
        for g in build("Pol2Corpo", MODELS).groups.values():
            _corpo.setdefault(g["label"], []).extend([v.co.copy() for v in f.verts] for f in g["bm"].faces)
    out = []

    def add(label, faces, mirror=False):
        spot = re.match("|".join(R15), label).group(0)
        limb = ({"R": "Right", "L": "Left"}[label[len(spot)]] if spot in SIDED else "") + R15[spot]
        for f in faces:
            pts = [place(label, v, mirror) for v in f]
            pts = pts[::-1] if mirror else pts
            out.extend((label, limb, [pts[0], pts[i], pts[i + 1]]) for i in range(1, len(pts) - 1))
    add("Head(corpo)", _corpo["Cabeca"])
    for spot, pieces in roupa(who).items():
        for piece in pieces[::2] if spot in R15 else []:
            for side in ("R", "L") if spot in SIDED else ("",):
                add(f"{spot}{side}(corpo)", _corpo[piece], side == "L")
    for g in build(f"Pol2{who}", MODELS).groups.values():
        if g["label"] != "Pivot":
            add(g["label"], [[v.co for v in f.verts] for f in g["bm"].faces])
    _em_pe[who] = out
    return out


def vestido(who, rank, without=()):
    """O que se vê dele naquela patente (rank None = as peças das três de uma vez: o que couber assim cabe em qualquer uma)."""
    return [(label, t) for label, _, t in em_pe(who) if label not in without and (rank is None or aparece(label, rank))]


def chapeu(who, rank):
    return {label for label in lista(who, "Hat") if aparece(label, rank)}


_poses = {}


def poses():
    """{ (quem, tipo): [(segundo, { membro: matriz })] }: as poses do PoliceClips, resolvidas pelo Lune."""
    if not _poses:
        if not (shutil.which("lune") or os.path.exists(os.path.expanduser("~/.local/bin/lune"))):
            pytest.skip("lune não instalado")
        script()
        import ladroes

        length = ladroes.ask_lune([], "tropa")["clips"]
        keys, asks = [], []
        for i, who in enumerate(PESSOAS):
            for kind, count in WHEN.items():
                name = f"Pol{who}{kind}"
                for k in range(count):
                    keys.append((who, kind, length[name] * k / count))
                    asks.append(dict(person=i + 1, clip=name, t=keys[-1][2]))
        for (who, kind, t), pose in zip(keys, ladroes.ask_lune(asks, "tropa")["poses"]):
            _poses.setdefault((who, kind), []).append((t, pose))
    return _poses


def posto(who, pose, only=None, without=()):
    """O modelo na pose, com as peças das três patentes: [(rótulo, [3 pontos])]."""
    from mathutils import Matrix, Vector

    at = {limb: (Matrix((m[3:6], m[6:9], m[9:12])), Vector(m[:3])) for limb, m in pose.items()}
    out = []
    for label, limb, t in em_pe(who):
        if label not in without and (not only or only(label)):
            r, o = at[limb]
            out.append((label, [r @ p + o for p in t]))
    return out


# ------------------------------------------------------------------------------------------------------------------------------- o modelo


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("Policia2", MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_the_file_is_what_the_script_draws(name):
    check_file(name, MODELS)


@pytest.mark.parametrize("who", PESSOAS)
def test_the_weight_of_each_rank(who):
    script()
    m = build(f"Pol2{who}", MODELS)
    worn = {rank: m.worn(rank) for rank in PATENTES}
    assert all(triangles <= WORN[0] and pieces <= WORN[1] for triangles, pieces in worn.values()), worn


def test_the_game_and_the_drawing_agree_on_the_ranks():
    """O fim do rótulo que diz em que patente a peça aparece é o mesmo no Blender e no Config."""
    shown = re.search(r"\bShown = \{ (.*) \},$", _look(), re.M).group(1)
    assert {key: tuple(re.findall(r'"(\w+)"', items)) for key, items in re.findall(r"(\w+) = \{([^{}]*)\}", shown)} == script().SHOWN
    # e tudo o que muda de cor numa patente existe em alguém: a peça ou a cor
    have = set()
    for who in PESSOAS:
        for part in rows()[f"Pol2{who}"]["parts"]:
            have |= set(part.split("_")[:2])
    dress = re.search(r"^\tDress = \{\n(.*?)^\t\},", _look(), re.S | re.M).group(1)
    for gear in re.findall(r"\bGear = \{(.*)\},$", dress, re.M):
        for key in re.findall(r'(?:\["(\w+)"\]|(\w+)) = \{', gear):
            assert (key[0] or key[1]) in have, key


@pytest.mark.parametrize("who", PESSOAS)
def test_the_sheet_and_the_drawing_agree(who):
    """O tamanho da ficha é o do desenho; os rótulos do rosto e do que voa existem no modelo; e tudo começa pelo membro."""
    sheet, name = ficha()[who], f"Pol2{who}"
    assert list(ficha()) == list(PESSOAS), "a ordem dos cinco é contrato"
    tall, wide = numbers(sheet, "Scale")
    assert (tall, wide, float(re.search(r"\bHead = ([\d.]+)", sheet).group(1))) == script().SIZES[who]
    got = labels(name)
    assert all(LIMB.match(label) for label in got), sorted(got)
    assert FACE | {"HeadIris"} <= got, sorted(FACE - got)
    assert rows()[name]["attach"]["part"] == "R15", "as faces escondidas em pé aparecem quando o braço levanta"
    hat = set(lista(who, "Hat"))
    assert hat <= got and len(hat) <= 8 and any(label.startswith("HandR") and label != "HandRDedos" for label in got), sorted(hat - got)
    kit = {p.split("_")[0] for p in rows()["Pol2Corpo"]["parts"]}
    colors = re.search(r"Colors = \{(.*?)\} \},", sheet).group(1) + " }"
    for spot, pieces in roupa(who).items():
        assert set(pieces if spot == "Mouth" else pieces[::2]) <= kit, (spot, pieces)
        for color in pieces[1::2] if spot != "Mouth" else []:
            assert re.search(rf"\b{color} = \{{", colors), (spot, color)


@pytest.mark.parametrize("who,rank", TODAS)
def test_nothing_below_the_ground(who, rank):
    lo = min(p.y for _, t in vestido(who, rank) for p in t)
    assert -0.03 <= lo <= 0.02, lo


@pytest.mark.parametrize("who,rank", TODAS)
def test_dressed_without_holes(who, rank):
    """De nenhum lado se vê o verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco), nem depois que o quepe voa."""
    from mathutils import Vector

    hat = chapeu(who, rank)
    for off in (set(), hat) if hat else (set(),):
        dressed = vestido(who, rank, CLOSED | off)
        names, triangles = [label for label, _ in dressed], [t for _, t in dressed]
        tree = _tree(triangles)
        normals = [(b - a).cross(c - a) for a, b, c in triangles]
        lo, hi = (Vector(v) for v in box([p for t in triangles for p in t]))
        rng, bad, total = random.Random(5), [], 0
        aims = rng.choices(triangles, [n.length for n in normals], k=9000)  # pela área: uma capa tem poucas faces, mas é o que mais se vê
        for a, b, c in aims:
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            way.y = abs(way.y) * 0.8 - 0.1 * abs(way.z)
            eye = (lo + hi) / 2 + way.normalized() * (hi - lo).length * rng.uniform(0.8, 1.6)
            eye.y = max(eye.y, 0.3)
            u, v = sorted((rng.random(), rng.random()))
            look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
            where, _, index, _ = tree.ray_cast(eye, look)
            if where is None or normals[index].length < 1e-9:
                continue
            total += 1
            if look.dot(normals[index].normalized()) > 0.05:
                bad.append((names[index], [round(v, 2) for v in where]))
        seen = {}
        for label, where in bad:
            seen.setdefault(label, []).append(where)
        assert total > 7000 and len(bad) <= 0.006 * total, ("sem o quepe" if off else "vestido", len(bad), total, {k: (len(v), v[:3]) for k, v in seen.items()})


@pytest.mark.parametrize("who,rank", [(who, rank) for who, rank in TODAS if rank != "Tropa" or who == "Lurdinha"])  # (o capacete da tropa é preso no queixo: não voa)
def test_there_is_a_head_under_the_hat(who, rank):
    """Quando o quepe voa, de cima se vê o alto da cabeça (ou o cabelo), e não um vão."""
    from mathutils import Vector

    hat = chapeu(who, rank)
    assert hat, "o que voa"
    bare = [(label, t) for label, t in vestido(who, rank, CLOSED | hat) if label.startswith("Head")]
    eyes = [p for label, t in vestido(who, rank) if label == "HeadPupila" for p in t]
    middle = sum(eyes, Vector()) / len(eyes)
    tree = _tree([t for _, t in bare])
    normals = [(t[1] - t[0]).cross(t[2] - t[0]) for _, t in bare]
    for x in (-0.36, -0.18, 0, 0.18, 0.36):
        for z in (0.0, 0.25, 0.5):
            where, _, index, _ = tree.ray_cast(Vector((x, middle.y + 4, middle.z + 0.45 + z)), Vector((0, -1, 0)))
            assert where is not None and normals[index].y > 0, (x, z, "sem cabeça embaixo do quepe")
            assert where.y > middle.y + 0.2, (x, z, bare[index][0], round(where.y - middle.y, 2), "a cabeça acaba na altura do olho")
    # e o que voa fica mesmo na cabeça: nada do rosto vai junto
    assert not hat & (FACE | {"HeadIris", "HeadCabelo", "HeadOrelha", "HeadRosto", "HeadGola"}), hat


def ilhas(faces):
    """Os pedaços de uma peça que não se tocam (cada um tem de estar preso em alguma coisa)."""
    from mathutils.kdtree import KDTree

    tree = KDTree(3 * len(faces))
    for i, f in enumerate(faces):
        for k, p in enumerate(f):
            tree.insert(p, 3 * i + k)
    tree.balance()
    left, out = set(range(len(faces))), []
    while left:
        grow, group = [left.pop()], []
        while grow:
            i = grow.pop()
            group.append(i)
            near = {j // 3 for p in faces[i] for _, j, _ in tree.find_range(p, 0.02)} & left
            left -= near
            grow += near
        out.append([faces[i] for i in group])
    return out


@pytest.mark.parametrize("who,rank", TODAS)
def test_nothing_is_loose(who, rank):
    """Toda peça está presa no corpo, direto ou por outra peça do mesmo membro: nada boiando em volta dele."""
    limbs = {}
    for label, limb, t in em_pe(who):
        if aparece(label, rank):
            limbs.setdefault(limb, {}).setdefault(label, []).append(t)
    loose = []
    for parts in limbs.values():
        # (o crânio da Magrela fica no alto do pescoço, com a cabeça do corpo escondida dentro dele: é ele que segura o resto)
        inside = {label for label in parts if "(corpo)" in label or label == "HeadRosto"}
        pieces = [("corpo", [f for label in inside for f in parts[label]])] + [(label, one) for label, fs in parts.items() if label not in inside for one in ilhas(fs)]
        trees = [_tree(fs) for _, fs in pieces]
        boxes = [box([p for f in fs for p in f]) for _, fs in pieces]

        def touch(i, j):
            (lo, hi), (lo2, hi2) = boxes[i], boxes[j]
            if any(lo[k] > hi2[k] + 0.03 or lo2[k] > hi[k] + 0.03 for k in range(3)):
                return False
            if trees[i].overlap(trees[j]):
                return True
            return any(trees[b].find_nearest(p, 0.03)[0] is not None for a, b in ((i, j), (j, i)) for f in pieces[a][1] for p in f)
        held, grow = {0}, [0]
        while grow:
            i = grow.pop()
            new = [j for j in range(len(pieces)) if j not in held and touch(i, j)]
            held |= set(new)
            grow += new
        loose += [(pieces[j][0], [round(v, 2) for v in pieces[j][1][0][0]]) for j in range(len(pieces)) if j not in held]
    assert not loose, loose


@pytest.mark.parametrize("who", PESSOAS)
def test_the_wink_covers_the_eye(who):
    """O olho fechado fica na frente do olho direito inteiro: quando ele aparece, a pupila some; e o esquerdo continua aberto."""
    from mathutils import Vector

    dressed = vestido(who, None)
    lid = _tree([t for label, t in dressed if label in ("HeadPisca", "HeadPiscaRisco")])
    pupil = [p for label, t in dressed if label == "HeadPupila" for p in t if p.x > 0]
    assert len(pupil) >= 6
    for p in pupil:
        assert lid.ray_cast(p + Vector((0, 0, -4)), Vector((0, 0, 1)), 3.995)[0] is not None, [round(v, 2) for v in p]
    assert min(p.x for label, t in dressed if label == "HeadPisca" for p in t) > -0.08


@pytest.mark.parametrize("who", PESSOAS)
def test_the_hand_holds_the_weapon(who):
    """O cabo passa por dentro da mão direita e os dedos fecham em volta dele."""
    from mathutils import Vector

    tall, wide, _ = script().SIZES[who]
    x, y, z = numbers(ficha()[who], "At")
    palm = Vector((x * wide, y * tall, z * wide))
    tool = [t for label, t in vestido(who, None) if label.startswith("HandR") and label not in ("HandRDedos", "HandR(corpo)")]
    along = [p.z for t in tool for p in t if math.hypot(p.x - palm.x, p.y - palm.y) < 0.4]
    assert min(along) < palm.z - 0.2 and max(along) > palm.z + 0.12, "a mão segura a ponta do cabo, ou nem isso"
    lo, hi = box([p for label, t in vestido(who, None) if label == "HandRDedos" for p in t])
    assert all(lo[k] - 0.12 < palm[k] < hi[k] + 0.12 for k in range(3)), (lo, hi, palm)
    assert max(hi[k] - lo[k] for k in range(3)) > 0.25, "a mão não tem dedo"


def contorno(who, rank):
    """A meia largura de cada faixa de altura, de frente, em partes da altura dele."""
    pts = [p for _, t in vestido(who, rank, CLOSED) for p in (*t, sum(t[1:], t[0]) / 3)]
    top = max(p.y for p in pts)
    return [max(abs(p.x) for p in pts if k / 12 <= p.y / top <= (k + 1) / 12) / top for k in range(12)], top


@pytest.mark.parametrize("rank", PATENTES)
def test_five_silhouettes(rank):
    """De longe, um não se confunde com o outro, e cada patente é a mesma tropa: o mais alto e a mais baixa são sempre os mesmos."""
    shape = {who: contorno(who, rank)[0] for who in PESSOAS}
    for a, one in enumerate(PESSOAS):
        for two in PESSOAS[a + 1:]:
            assert sum(abs(x - y) for x, y in zip(shape[one], shape[two])) / 12 > 0.035, (one, two, [round(x - y, 2) for x, y in zip(shape[one], shape[two])])
    eye = {who: max(p.y for label, t in vestido(who, rank) if label == "HeadPupila" for p in t) for who in PESSOAS}
    assert min(eye, key=eye.get) == "Lurdinha" and max(eye, key=eye.get) == "Magrela" and eye["Magrela"] > 1.4 * eye["Lurdinha"], eye


@pytest.mark.parametrize("who", PESSOAS)
def test_the_rank_reads_from_afar(who):
    """Quem é de elite se vê pelo contorno, não só pela cor: a capa e as lâminas de ouro no ombro mudam a silhueta."""
    street, elite = contorno(who, "Rua")[0], contorno(who, "Elite")[0]
    assert max(abs(a - b) for a, b in zip(street, elite)) > 0.05, [round(a - b, 2) for a, b in zip(street, elite)]


# ------------------------------------------------------------------------------------------------------------------------------- nas poses


@pytest.mark.parametrize("who", PESSOAS)
def test_the_eyes_always_show(who):
    """Nem o quepe, nem a viseira, nem a ombreira, nem a mão, nem a arma ficam na frente dos olhos (com as peças das três patentes de uma vez)."""
    from mathutils import Vector

    script()
    still = [t for label, _, t in em_pe(who) if label == "HeadPupila"]
    views = ((0, 10), (-35, 10), (35, 10), (0, 30))
    bad = []
    for kind, least in SEEN.items():
        looks = []
        for t, pose in poses()[who, kind]:
            tree = _tree([f for _, f in posto(who, pose, without=CLOSED | {"HeadPupila", "HeadIris", "HeadOlho"})])
            pupil = [f for _, f in posto(who, pose, only=lambda label: label == "HeadPupila")]
            for yaw, up in views:
                a, e = math.radians(yaw), math.radians(up)
                way = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
                seen = 0
                for right in (True, False):
                    dots = [sum(f[1:], f[0]) / 3 for f, s in zip(pupil, still) if (s[0].x > 0) == right]
                    seen += sum(1 for p in dots if tree.ray_cast(p + way * 0.03, way)[0] is None) > 0.5 * len(dots)
                looks.append((round(t, 2), (yaw, up), seen))
        part = sum(1 for look in looks if look[2]) / len(looks)
        if who == "Magrela" and kind == "Idle":
            least = 0.6  # a mania dela é olhar de binóculo
        if part < least:
            bad.append((kind, round(part, 2), [(t, view) for t, view, n in looks if not n]))
    assert not bad, bad


@pytest.mark.parametrize("who", PESSOAS)
def test_nobody_sinks(who):
    """Com o modelo de verdade, nas três patentes: nem o pé, nem a mão, nem a arma, nem a cabeça entram no chão. (A saia e a capa são duras: abaixado e deitado, passam; em pé
    e andando, não. E, deitado de barriga, o colete e o que ele tem no peito amassam embaixo dele, onde ninguém vê: até meio palmo do boneco.)"""
    tall = script().SIZES[who][0]
    soft = {label for label, _, _ in em_pe(who) if re.match(r"HipSaia|HipBarra|HipFralda|HipOuro|TorsoCapa|TorsoForro|TorsoFita|TorsoBarra", label)}
    deep = []
    for kind in WHEN:
        for t, pose in poses()[who, kind]:
            for (label, face), (_, _, still) in zip(posto(who, pose), em_pe(who)):
                if kind == "Ready" and re.match("Leg|Shin|Foot|Hip", label):
                    continue  # o aviso do bote não mexe nas pernas: elas são da corrida, que está por baixo
                hem = label == "TorsoOmbreiraElite" and max(p.y for p in still) < 3.0 * tall  # a beirada e a estrela da capa
                if (label in soft or hem) and kind in ("Ready", "Down", "Fall", "Up"):
                    continue
                low = min(p.y for p in face)
                under = kind in ("Down", "Fall", "Up") and re.match("Torso|Hip|HandRTira", label)
                if low < (-0.6 if under else -0.18):
                    deep.append((round(low, 2), kind, round(t, 2), label))
    worst = {}
    for low, kind, t, label in sorted(deep):
        worst.setdefault((kind, label), (low, t))
    assert not worst, worst


@pytest.mark.parametrize("who", PESSOAS)
@pytest.mark.parametrize("kind", ["SwingA", "SwingB"])
def test_the_weapon_arrives_in_time(who, kind):
    """O servidor avisa quando JÁ acertou: em até 0,1 s a ponta da arma está lá na frente, na altura de quem apanha."""
    tall = script().SIZES[who][0]
    reach = 0
    for t, pose in poses()[who, kind]:
        if t <= 0.1:
            tool = [p for _, face in posto(who, pose, only=lambda label: label.startswith("HandR") and "(corpo)" not in label) for p in face]
            reach = max([reach] + [-p.z for p in tool if abs(p.x) < 1.2 and 0.6 < p.y < 4.8])
    assert reach > 1.9 * tall, round(reach, 2)


@pytest.mark.parametrize("kind", ["Walk", "Run", "Brace", "Idle", "Gloat", "Alert"])
def test_the_knee_stays_under_the_skirt(kind):
    """De frente e de lado, em cima da barra da saia da Lurdinha só se vê saia (e o xale, a bolsa, o braço)."""
    from mathutils import Vector

    script()
    bad = []
    for t, pose in poses()["Lurdinha", kind]:
        body = posto("Lurdinha", pose)
        tree = _tree([f for _, f in body])
        lo, hi = box([p for label, f in body if label == "HipSaia" for p in f])
        for yaw in range(-90, 91, 15):
            way = Vector((math.sin(math.radians(yaw)), 0, -math.cos(math.radians(yaw))))
            side = Vector((way.z, 0, -way.x))
            for k in range(9):
                for off in (-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6):
                    y = lo[1] + 0.3 + (hi[1] - lo[1] - 0.3) * k / 8
                    where, _, index, _ = tree.ray_cast(Vector(((lo[0] + hi[0]) / 2, y, (lo[2] + hi[2]) / 2)) + way * 6 + side * off, -way)
                    if where is not None and re.match("Leg|Shin|Foot", body[index][0]):
                        bad.append((round(t, 2), body[index][0], [round(v, 2) for v in where]))
    assert not bad, (len(bad), bad[:8])
