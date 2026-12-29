"""O prédio dos 30 níveis da base (art/blender/Predios.py): um modelo por minério. O começo do nome de cada peça diz em que passo ela aparece, os andares
assentam um no outro sem fresta, cada passo se vê da praça, nada passa do terreno nem entra na portaria (da Pedra em diante ele é a base; a Madeira é o puxadinho
atrás do barraco), e o peso cabe no celular."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import BLENDER, check_script, check_solid, parts, points, rows  # noqa: E402

ANDARES = range(1, 9)
TETO = {n: 4600 if n in (2, 8) else 4000 for n in ANDARES}  # triângulos do que vai para o Roblox: são sete bases na praça, no celular
MALHAS = 16
PASSOS = {n: 3 if n < 3 else 4 for n in ANDARES}  # quantos níveis tem cada minério (Shared/LevelBook)
# os começos de nome de cada um; os outros nomes não têm "_" antes da cor
COMECOS = {1: {"P2", "P3"}, 2: {"P2", "Topo", "Topo2", "Topo3"}} | {n: {"P2", "P3", "Topo", "Topo3", "Topo4"} for n in range(3, 9)}
ANEXO = {n: "P2" if n == 2 else "P3" for n in range(2, 9)}
FUNDO = {n: 16.0 if n == 2 else 8.0 for n in range(2, 9)}  # a altura do andar (a Pedra são dois)
CASA = (14, 18, 8, 3.4)  # o barraco (Config.PlotLook.House[1]): W, D, H, Rise
PORTA = -2.0  # a âncora Door no terreno (builder/world.py)
_feitos = {}


def _livro():
    """Onde o prédio e a portaria ficam (LevelBook, Tower e Porch): o meio do prédio e a portaria no quadro dele, { x, y, z0, z1 }."""
    with open(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8") as f:
        texto = f.read()
    z = float(re.search(r"Tower = \{ Z = (-?[\d.]+)", texto).group(1))
    w, h, frente, fundo = (float(v) for v in re.search(r"Porch = \{ W = ([\d.]+), H = ([\d.]+), Front = (-?[\d.]+), Back = (-?[\d.]+)", texto).groups())
    return z, (w / 2, h, PORTA + fundo - z, PORTA + frente - z)


def modelo(n):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    if not _feitos.get(n):
        for m in importlib.import_module("Predios").build():
            _feitos.setdefault(int(m.name[-1]), []).append(m)
    return _feitos[n].pop()


def comeco(nome):
    k = re.match(r"(P\d|Topo\d?)_", nome)
    return k.group(1) if k else ""


def fica(nome, passo, topo):
    """O que o servidor deixa: até o passo de agora, e o telhado só no último andar."""
    c = comeco(nome)
    return not c or (topo or not c.startswith("Topo")) and int(re.sub(r"\D", "", c) or 1) <= passo


def faces(m, quais=lambda nome: True):
    """[(rótulo, triângulos)] dos grupos do modelo (como desenhado, no quadro do Roblox), menos a Pivot."""
    out = []
    for g in m.groups.values():
        if g["label"] == "Pivot" or not quais(g["label"]):
            continue
        for f in g["bm"].faces:
            q = [v.co.copy() for v in f.verts]
            out += [(g["label"], (q[0], q[k], q[k + 1])) for k in range(1, len(q) - 1)]
    return out


def arvore(tris):
    from mathutils.bvhtree import BVHTree

    return BVHTree.FromPolygons([p for t in tris for p in t], [(i, i + 1, i + 2) for i in range(0, 3 * len(tris), 3)])


@pytest.mark.parametrize("n", ANDARES)
def test_stats(n):
    row, nomes = rows()[f"Predio{n}"], parts(f"Predio{n}")
    assert row["script"] == "Predios.py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["triangles"] <= TETO[n] and row["drawn"] <= row["limit"], (row["triangles"], row["drawn"])
    assert len(nomes) <= MALHAS and all(re.fullmatch(r"((P[234]|Topo[234]?)_)?[A-Z][A-Za-z]*\d?_[0-9A-F]{6}(_Metal)?", p) for p in nomes), nomes
    assert {comeco(p) for p in nomes} - {""} == COMECOS[n]
    assert (n == 1) == all(comeco(p) for p in nomes), "só o puxadinho não tem nada antes do passo 2"


def test_script_builds_what_models_json_says():
    check_script("Predios", {f"Predio{n}": None for n in ANDARES})


@pytest.mark.parametrize("n", ANDARES)
def test_solid(n):
    check_solid(f"Predio{n}", modelo(n))


@pytest.mark.parametrize("n", ANDARES)
def test_each_step_piece_is_a_mesh_of_its_own(n):
    """Apagar as peças de um passo não leva pedaço de outro junto: a malha com começo de nome só tem o rótulo dela."""
    for g in modelo(n).groups.values():
        assert len({comeco(r) for r in g["labels"]}) == 1 and (not comeco(g["label"]) or g["labels"] == {g["label"]}), g["labels"]


@pytest.mark.parametrize("n", ANDARES)
def test_no_hole_in_any_step(n):
    """Em cada passo, sendo o último andar ou não, o que sobra é inteiro: quase nenhum raio dá no verso de uma face (a face que uma peça de outro
    passo tapava não pode ter saído na limpeza)."""
    m = modelo(n)
    objetos = [o for o in _leve(m) if o.name != "Pivot"]
    from mathutils import Vector

    tris = {o.name: [tuple(Vector((v.x, v.z, -v.y)) for v in (o.data.vertices[i].co for i in p.vertices)) for p in o.data.polygons] for o in objetos}
    rng = random.Random(n)
    for passo in range(2 if n == 1 else 1, PASSOS[n] + 1):
        for topo in (True, False)[:1 if n == 1 else 2]:
            soup = [t for nome, ts in tris.items() if fica(nome, passo, topo) for t in ts]
            laje = [Vector(q) for q in ((-15.5, -0.01, -25), (15.5, -0.01, -25), (15.5, -0.01, 12.5), (-15.5, -0.01, 12.5))]  # o andar de baixo
            tree, verso, total = arvore(soup + [(laje[0], laje[2], laje[1]), (laje[0], laje[3], laje[2])]), [], 0
            for _ in range(1500):
                olho = Vector((rng.uniform(-60, 60), rng.uniform(-6 if n > 2 else 1, 40), rng.uniform(-70, 70)))
                if abs(olho.x) < 22 and abs(olho.z) < 32:
                    continue
                a, b, c = soup[rng.randrange(len(soup))]
                u, v = sorted((rng.random(), rng.random()))
                jeito = (a * u + b * (v - u) + c * (1 - v) - olho).normalized()
                onde, nor, qual, _ = tree.ray_cast(olho, jeito)
                if onde is None or qual >= len(soup) or onde.y < 0.02:
                    continue
                total += 1
                if jeito.dot(nor) > 0.02:
                    verso.append(tuple(round(k, 2) for k in onde))
            assert total > 700 and len(verso) <= 0.008 * total, (passo, topo, total, verso[:8])


def _leve(m):
    objetos = m.realize()
    m.lighten(objetos)
    return objetos


@pytest.mark.parametrize("n", ANDARES)
def test_stays_on_the_plot_and_out_of_the_porch(n):
    m = modelo(n)
    _, (lado, alto, z0, z1) = _livro()
    for rot in {g["label"] for g in m.groups.values()} - {"Pivot"}:
        ps = points(m, rot)
        fundo = -31 if n > 1 and (comeco(rot) == ANEXO[n]) else -27
        assert max(abs(p.x) for p in ps) <= 17 + 1e-3 and min(p.z for p in ps) >= fundo and min(p.y for p in ps) >= -0.15, rot
        if n == 1:  # fica atrás da cumeeira do barraco (a menos de 19 do ponto do terreno), menos a sacadinha, que sai do lado dele
            assert all(p.z <= 19 for p in ps if p.x < 7.8), rot
        else:  # nada passa da linha da porta
            assert max(p.z for p in ps) <= z1 + 1e-3, rot
    if n == 2:  # o térreo: a parede acaba onde a portaria começa, e nada dele entra nela nem fica na frente da porta
        assert abs(z0 - 13) <= 0.05, "a portaria encosta na parede do prédio"
        for _, t in faces(m):
            assert not (max(p.z for p in t) > z0 + 0.1 and min(p.y for p in t) < alto - 0.05 and min(p.x for p in t) < lado - 0.05 and max(p.x for p in t) > 0.05 - lado), [tuple(round(k, 2) for k in p) for p in t]


@pytest.mark.parametrize("n", range(2, 9))
def test_storeys_sit_on_each_other(n):
    """O corpo acaba numa laje reta em 8 (a Pedra, em 16), que chega até a beirada, e o pé do andar de cima cai inteiro em cima dela."""
    from mathutils import Vector

    m, alto = modelo(n), FUNDO[n]
    assert abs(max(p.y for g in m.groups.values() if not comeco(g["label"]) and g["label"] != "Pivot" for p in (v.co for v in g["bm"].verts)) - alto) <= 1e-3
    assert max(p.y for p in points(m, *[g["label"] for g in m.groups.values() if comeco(g["label"]) in ("P2", "P3")])) <= alto + 1e-3
    tree = arvore([t for _, t in faces(m, lambda r: not comeco(r).startswith("Topo"))])
    if n == 8:
        return
    for rot, (a, b, c) in faces(modelo(n + 1), lambda r: not comeco(r).startswith("Topo")):
        for p in (a, b, c, (a + b + c) / 3):
            if p.y > 0.03 or comeco(rot) == "P2":
                continue
            hit = tree.ray_cast(Vector((p.x, alto + 6, p.z)), Vector((0, -1, 0)))[0]
            folga = 0.1 if comeco(rot) else 0.03  # o anexo encosta na dobra da beirada
            assert hit is not None and abs(hit.y - alto) <= folga, (rot, tuple(round(k, 2) for k in p), hit)


def _frente(n):
    """O que está na frente, em bruto, no quadro do prédio, a base deste andar e o Z do olho na praça: o barraco (as paredes e o telhado de duas águas)
    ou, da Pedra em diante, a portaria."""
    from mathutils import Vector

    y = {1: 0, 2: 0, 3: 16}.get(n, 16 + 8 * (n - 3))  # a base deste andar
    if n > 1:
        meio, (w, h, z0, z1) = _livro()
        q = lambda x, y_, z: Vector((x, y_ - y, z))  # noqa: E731
        quadros = [[q(-w, 0, z1), q(w, 0, z1), q(w, h, z1), q(-w, h, z1)], [q(-w, h, z1), q(w, h, z1), q(w, h, z0), q(-w, h, z0)],
                   [q(-w, 0, z0), q(-w, 0, z1), q(-w, h, z1), q(-w, h, z0)], [q(w, 0, z1), q(w, 0, z0), q(w, h, z0), q(w, h, z1)]]
        return [t for a, b, c, d in quadros for t in ((a, b, c), (a, c, d))], y, 95 - meio
    w, d, h, sobe = CASA
    w, z1, z0 = w / 2 + 0.7, 36.0 + 1.1, 36.0 - d - 1.1
    A, B, C_, D_ = (Vector((x, h - y, z)) for x, z in ((-w, z1), (w, z1), (w, z0), (-w, z0)))
    E, F = Vector((-w, h + sobe - y, (z0 + z1) / 2)), Vector((w, h + sobe - y, (z0 + z1) / 2))
    G, H = Vector((-w, -y, z1)), Vector((w, -y, z1))
    return [(A, B, F), (A, F, E), (D_, E, F), (D_, F, C_), (G, H, B), (G, B, A), (B, C_, F), (A, E, D_)], y, 96


@pytest.mark.parametrize("n", ANDARES)
def test_every_step_shows_from_the_plaza(n):
    """Da praça, por cima e dos lados do barraco ou da portaria, cada passo muda o desenho: pelo menos 3% do que se vê deste andar é peça que acabou de chegar."""
    from mathutils import Vector

    todas = faces(modelo(n))
    casa, base, longe = _frente(n)
    for passo in range(2, PASSOS[n] + 1):
        agora = [(r, t) for r, t in todas if fica(r, passo, True)]
        antes = {r for r, _ in todas if fica(r, passo - 1, True)}
        novo = visto = 0
        tree = arvore([t for _, t in agora] + casa)
        for ox in (-26, 0, 26):
            olho = Vector((ox, 11 - base, longe))  # no quadro da torre: o meio da praça, na altura da câmera
            for i in range(60):
                for j in range(70):
                    alvo = Vector((-18 + 36 * i / 59, 32 * j / 69, 6))
                    k = tree.ray_cast(olho, (alvo - olho).normalized())[2]
                    if k is None or k >= len(agora):
                        continue
                    visto += 1
                    novo += agora[k][0] not in antes
        assert visto > 300 and novo >= 0.03 * visto, (passo, novo, visto)


def test_colours_are_the_ores():
    """As três cores de cada minério são os Tone do LevelBook (o branco do Diamante um tico abaixo do branco puro)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    tons = importlib.import_module("Predios").TOM
    with open(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8") as f:
        livro = [[tuple(int(c) for c in t.split(",")) for t in re.findall(r"\{ (\d+, \d+, \d+) \}", linha)] for linha in f if "Tone = {" in linha]
    assert len(livro) == 8
    for n, cores in enumerate(livro, 1):
        assert all(math.dist(a, b) <= 14 for a, b in zip(tons[n], cores)), (n, tons[n], cores)
        assert "".join(f"{c:02X}" for c in tons[n][0]) in " ".join(parts(f"Predio{n}")), "e a do corpo está no prédio"


def test_the_top_in_the_level_book_is_the_one_of_the_model():
    """O alto de cada andar com o enfeite do telhado (LevelBook, Top): é em cima dele que a coroa da disputa pousa (LevelRules.Roof)."""
    with open(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8") as f:
        tops = [float(v) for v in re.findall(r'\{ Id = "\w+", .*Top = ([\d.]+) \}', f.read())]
    assert len(tops) == 8
    for n in ANDARES:
        assert 0 <= tops[n - 1] - rows()[f"Predio{n}"]["max"][1] + 0.02 < 0.1, (n, tops[n - 1], rows()[f"Predio{n}"]["max"][1])
