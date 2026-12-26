"""Os presentes do dia (art/blender/Pacotes.py): o pombo-correio e as doze embalagens. O tamanho e os rótulos do contrato, o peso, nada de buraco, as juntas
que o jogo usa (Shared/GiftLook), e a cena inteira (Shared/GiftActs, no Lune) com os pontos dos modelos: nada entra no chão, nada fura a caixa."""
import importlib
import json
import math
import os
import random
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import SHARED, box, build, check_script, labels, near, parts, points, rows  # noqa: E402

PACOTES = ("PacPao", "PacSapato", "PacBiscoito", "PacSorvete", "PacPizza", "PacMarmita", "PacFragil", "PacIsopor", "PacFerramenta", "PacBau", "PacCofre", "PacDourado")
# nome: (script, teto de triângulos do que vai para o jogo, máximo de peças sem a Pivot)
MODELS = {"PomboCorreio": ("Pacotes", 3000, 34)} | {n: ("Pacotes", 2000, 28) for n in PACOTES}
POMBO = {"Corpo", "Cabeca", "Bico", "OlhoE", "OlhoD", "AsaE", "AsaD", "PontaE", "PontaD", "Rabo", "PeE", "PeD", "Solto"}
DUAS_ABAS = {"PacFragil", "PacFerramenta"}


def pacotes():
    pytest.importorskip("bpy")
    return importlib.import_module("Pacotes")


def feito(name):
    return build(name, MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    """O peso e os rótulos. (A linha do Config.Models só entra quando a peça tiver o número dela no Roblox: até lá o jogo usa as peças simples.)"""
    script, limit, most = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["triangles"] <= limit and len(parts(name)) <= most, (row["triangles"], len(parts(name)))
    assert all(len(p.split("_")) in (2, 3) for p in parts(name)), parts(name)
    assert labels(name) == (POMBO if name == "PomboCorreio" else {"Corpo", "Tampa", "Corda", "Dentro"} | ({"Tampa2"} if name in DUAS_ABAS else set()))


def test_script_builds_what_models_json_says():
    check_script("Pacotes", MODELS)


def fendas(m, aberta, raios=6000):
    """De cada 100 olhares de fora, quantos atravessam uma face virada para o outro lado (o Roblox não desenha o verso) e só encontram algo bem mais atrás.
    A embalagem fechada, sem a piada, é olhada de todo lado; a aberta, sem a corda, de cima."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    P = pacotes()
    dados = P.DADOS.get(m.name, {})
    fora = {"Pivot"} | (({"Corda", "Tampa"} if dados.get("Swap") else {"Corda"}) if aberta else {"Dentro"})
    moves, pts, faces = P.aberto(m) if aberta else {}, [], []
    for g in m.groups.values():
        if g["label"] in fora:
            continue
        bm, move = g["bm"].copy(), moves.get(g["label"])
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        for f in bm.faces:
            faces.append((len(pts), len(pts) + 1, len(pts) + 2))
            pts += [(move @ v.co) if move else v.co.copy() for v in f.verts]
        bm.free()
    tree = BVHTree.FromPolygons(pts, faces)
    normal = [(pts[b] - pts[a]).cross(pts[c] - pts[a]) for a, b, c in faces]
    lo, hi = (Vector(v) for v in box(pts))
    sorte, ruins, total = random.Random(7), 0, 0
    for _ in range(raios):
        way = Vector([sorte.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = abs(way.y) if aberta else way.y
        eye = (lo + hi) / 2 + way * (hi - lo).length * sorte.uniform(0.7, 1.6)
        a, b, c = (pts[i] for i in faces[sorte.randrange(len(faces))])
        u, v = sorted((sorte.random(), sorte.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, i, _ = tree.ray_cast(eye, look)
        if where is None:
            continue
        total += 1
        if look.dot(normal[i]) <= 0.02 * normal[i].length:
            continue
        start, longe = where, 9.0
        for _ in range(6):
            p, _, j, _ = tree.ray_cast(start + look * 0.002, look)
            if p is None:
                break
            if look.dot(normal[j]) < 0:
                longe = (p - where).length
                break
            start = p
        ruins += longe > 0.15
    assert total > 0.8 * raios
    return 100 * ruins / total


@pytest.mark.parametrize("name", sorted(MODELS))
def test_no_face_is_turned_the_wrong_way(name):
    m = feito(name)
    assert fendas(m, False) <= 0.9, "fechada"
    assert name == "PomboCorreio" or fendas(m, True) <= 0.9, "aberta"


@pytest.mark.parametrize("name", sorted(MODELS))
def test_size_and_ground(name):
    """Pousadas no chão, com a frente para -Z, no tamanho do pedido: o pombo com uns 2,3 studs de comprimento; as embalagens de 1,8 a 3 (sem a corda)."""
    m = feito(name)
    if name == "PomboCorreio":
        lo, hi = box(points(m))
        assert -0.03 <= lo[1] <= 0.03 and 2.0 <= hi[2] - lo[2] <= 2.6 and hi[1] <= 3.2, (lo, hi)
        assert near((lo[0] + hi[0],), (0,), 0.5)
        return
    lo, hi = box(points(m, "Corpo", "Tampa", "Tampa2"))
    assert -0.03 <= lo[1] <= 0.03 and 1.8 <= max(hi[k] - lo[k] for k in range(3)) <= 3.0, (lo, hi)


def test_the_joints_are_the_ones_of_blender():
    pacotes()
    with open(os.path.join(SHARED, "GiftLook.luau"), encoding="utf-8") as f:
        assert importlib.import_module("pacotes_juntas").text() == f.read(), "rode o art/blender/pacotes_juntas.py"


# ------------------------------------------------------------------------------------------------------------------------------- a cena com os modelos


@pytest.fixture(scope="module")
def cena(tmp_path_factory):
    """As linhas do GiftActs das doze embalagens, de 1/30 em 1/30 s, do jeito que a prévia lê."""
    lune = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
    if not os.path.exists(lune):
        pytest.skip("sem o Lune")
    folder = tmp_path_factory.mktemp("presente")
    asks = [dict(n=n + 1, t=i / 30) for n in range(12) for i in range(151)]
    (folder / "e.json").write_text(json.dumps(asks))
    subprocess.run([lune, "run", "avenida/tools/preview/presente", str(folder / "e.json"), str(folder / "s.json")], cwd=os.path.join(HERE, "..", ".."), check=True, timeout=240)
    answer = json.loads((folder / "s.json").read_text())
    return answer["rows"], answer["beats"]


def vai(cf, p):
    return [cf[k] + sum(cf[3 + 3 * k + j] * p[j] for j in range(3)) for k in range(3)]


def giro(cf):
    return [math.sqrt(sum(cf[3 + 3 * k + j] ** 2 for k in range(3))) for j in range(3)]


@pytest.mark.parametrize("name", PACOTES)
def test_nothing_goes_through_the_ground_or_the_box(name, cena):
    """Os pontos do modelo em cada quadro: nada passa do chão (a tampa caída, a porta do cofre, o pano aberto), e a piada não fura a caixa quando salta."""
    linhas, beats = cena
    n = PACOTES.index(name)
    m = feito(name)
    pts = {label: [tuple(p) for p in points(m, label)][::3] for label in labels(name)}
    lo, hi = box(points(m, "Corpo"))
    for i, row in enumerate(linhas[n * 151:(n + 1) * 151]):
        t, pack = i / 30, row["pack"]
        for label, lista in pts.items():
            move = pack["moves"].get(label)
            if move is False or (label == "Corda" and t > beats["Thud"]):
                continue
            local = [vai(move, p) for p in lista] if move else lista
            fundo = min(vai(pack["at"], [p[k] * pack["scale"][k] for k in range(3)])[1] for p in local)
            assert fundo > -0.09, f"{name}, {label}, em {t:.2f} s: {fundo:.2f} no chão"
            if label == "Dentro" and name != "PacMarmita" and t < beats["Burst"] + 0.2:
                for p in local:
                    if p[1] < 0.6 * hi[1]:
                        assert lo[0] - 0.03 <= p[0] <= hi[0] + 0.03 and lo[2] - 0.03 <= p[2] <= hi[2] + 0.03 and p[1] > -0.03, f"{name}: a piada fura a caixa em {t:.2f} s: {p}"


def test_the_bird_never_touches_the_ground(cena):
    linhas, _ = cena
    m = feito("PomboCorreio")
    pts = {label: [tuple(p) for p in points(m, label)][::4] for label in labels("PomboCorreio")}
    vistos = 0
    for i, row in enumerate(linhas[:151] + linhas[11 * 151:]):
        bird = row.get("bird")
        if not bird:
            continue
        vistos += 1
        for label, lista in pts.items():
            move = bird["moves"][label]
            assert all(abs(v - 1) < 1e-3 for v in giro(move)), (label, "torto")
            assert min(vai(bird["at"], vai(move, p))[1] for p in lista) > 0.05, (label, (i % 151) / 30)
    assert vistos > 150


def test_the_bird_stands_on_the_pack(cena):
    """Na continência os pés encostam na embalagem: nem no ar, nem enterrados."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    linhas, beats = cena
    pombo = feito("PomboCorreio")
    pes = [(label, tuple(p)) for label in ("PeE", "PeD") for p in points(pombo, label)]
    for n, name in enumerate(PACOTES):
        m = feito(name)
        pts, faces = [], []
        for g in m.groups.values():
            if g["label"] in ("Corpo", "Tampa", "Tampa2"):
                for f in g["bm"].faces:
                    faces.append(list(range(len(pts), len(pts) + len(f.verts))))
                    pts += [v.co.copy() for v in f.verts]
        tree = BVHTree.FromPolygons(pts, faces)
        row = linhas[n * 151 + round((beats["Salute"] + 0.3) * 30)]
        pack, bird = row["pack"], row["bird"]
        sola = [vai(bird["at"], vai(bird["moves"][label], p)) for label, p in pes]
        base = min(p[1] for p in sola)
        folga = []
        for p in sola:
            if p[1] < base + 0.06:
                hit = tree.ray_cast(Vector((p[0], 9, p[2])), Vector((0, -1, 0)))[0]
                folga.append(p[1] - (hit.y * pack["scale"][1] + pack["at"][1] if hit else -9))
        assert folga and -0.15 < min(folga) < 0.1, (name, min(folga))  # na dourada ele pisa no meio do laço
