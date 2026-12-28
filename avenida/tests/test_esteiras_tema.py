"""
As esteiras tradicionais com tema (art/blender/EsteirasTema.py, 2 e 3: EsteiraTema<n>), sem bicho nenhum: o mesmo corpo de esteira de verdade
em todas, igual dos dois lados, com a lona, as luzes e a tela no lugar de sempre; cabem no palco redondo da frente da base e no limite de triângulos
(também de longe) e de peças; o caminho de quem corre, a tela e os lados ficam livres; cada tema com a silhueta dele; e cada peça que mexe com o
nome, o ponto e o eixo do Config.FX.Treadmill.Theme. Modelo sem número no Config.Models não entra no jogo: fica a EsteiraNova<n>.
"""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import bases  # noqa: E402
from test_esteiras import CONFIG, MOVES, _belt, _numbers, rows  # noqa: E402
from test_esteiras_novas import FRONT, STAGE  # noqa: E402

SCRIPTS = {"EsteirasTema.py": (1, 2, 3, 15), "EsteirasTema2.py": (6, 7, 9, 10, 13), "EsteirasTema3.py": (4, 5, 8, 11, 12, 14)}
PARTS = 26  # peças de cada modelo, com a Pivot
WIDE, LOW = 5.5, 6  # abaixo de LOW studs nada passa de WIDE para os lados: é por onde se anda e onde ficam os mini-jogos
EYE = (14.6, 9.6, 0)  # a câmera de quem corre
NEAR = "Perto"  # o miúdo: some de longe (130 studs; 70 nos gráficos leves)
FLY = {13: {"Pedras", "Chama"}, 15: {"AnelDentro", "Coroa"}}  # o que voa de propósito: as pedras da erupção; a coroa e o anel de dentro do portal
BEASTS = ("Cabeca", "Olho", "Palpebra", "Orelha", "Focinho", "Bico", "Rabo", "Cauda", "Pata", "Garra", "Chifre", "Galho", "Crista", "Lingua", "Pena")
DONE = sorted(int(n) for n in re.findall(r"^\tEsteiraTema(\d+) = \d+,", CONFIG, re.M))
NAMES = [f"EsteiraTema{n}" for n in DONE]


def _life():
    """{ n: { rótulo: (ponto, eixo) ou None (só aparece e some) } } do Config.FX.Treadmill.Theme."""
    block = CONFIG[CONFIG.index("Config.FX.Treadmill.Theme = {"):]
    block = block[:block.index("\n}\n")]
    out = {}
    for n, text in re.findall(r"^\t\[(\d+)\] = \{\n(.*?)^\t\},$", block, re.M | re.S):
        movers = text[text.index("Movers = {"):text.index("Puffs = {")]
        out[int(n)] = {}
        for label, row in re.findall(r"^\t\t\t(\w+) = \{ (.*) \},", movers, re.M):
            spot = re.match(r"At = \{([^}]*)\}, Axis = \{([^}]*)\}", row)
            out[int(n)][label] = (_numbers(spot.group(1)), _numbers(spot.group(2))) if spot else None
            assert spot or re.fullmatch(r"Pulse = 0\.\d+, Rate = [\d.]+", row), (n, label, row)
    return out


def _bodies():
    block = CONFIG[CONFIG.index("\t\tThemeBodies = {"):]
    block = block[:block.index("\n\t\t}")]
    return {int(n): [_numbers(b) for b in re.findall(r"\{([^{}]*)\}", line)] for n, line in re.findall(r"^\t\t\t\[(\d+)\] = \{(.*)\},", block, re.M)}


def test_every_one_is_built_and_light():
    stats = rows()
    assert DONE == list(range(1, 16)) and sorted(n for n in stats if n.startswith("EsteiraTema")) == sorted(NAMES)
    for n, name in zip(DONE, NAMES):
        row = stats[name]
        assert n in SCRIPTS[row["script"]] and row["pivot"] is True, name
        assert row["triangles"] <= bases.ESTEIRA_TRIS, (name, row["triangles"])
        assert row["triangles"] - row["near"] <= bases.LONGE_TRIS, (name, row["triangles"], row["near"])
        assert len(row["parts"]) <= PARTS, (name, len(row["parts"]))
        assert os.path.getsize(os.path.join(BLENDER, "out", name + ".fbx")) > 10000, name


def test_moving_parts_match_the_config():
    stats, life = rows(), _life()
    assert sorted(life) == sorted(_bodies()) == DONE
    for n, name in zip(DONE, NAMES):
        labels = {p.split("_")[0] for p in stats[name]["parts"]}
        spin = stats[name].get("spin_axes") or {}
        assert set(life[n]) <= labels, (name, set(life[n]) - labels)
        assert set(spin) <= set(life[n]), (name, "peça que mexe sem jeito no Config", set(spin) - set(life[n]))
        # uma já basta (a do gelo só tem o floco): o dono quer calma, e não um carrossel
        assert 1 <= len(set(life[n]) | (labels & MOVES)) <= 8, (name, "poucas peças mexem, e com calma")
        for label, spot in life[n].items():
            if label in spin:
                assert spot and spin[label]["point"] == pytest.approx(spot[0], abs=0.01), (name, label, spin[label]["point"], spot)
                assert spin[label]["axis"] == pytest.approx(spot[1], abs=1e-6), (name, label, spin[label]["axis"])
            else:
                assert spot is None, (name, label)


def test_solid_bodies_follow_the_drawing():
    stats, bodies, belt = rows(), _bodies(), _belt()
    for n, name in zip(DONE, NAMES):
        lo, hi = stats[name]["min"], stats[name]["max"]
        for x0, x1, top, half in bodies[n]:
            assert lo[0] - 0.05 <= x0 < x1 <= belt["X0"], (name, x0, x1, lo[0])
            assert 1.5 <= top <= hi[1] + 0.05 and 1.5 <= half <= hi[2] + 0.1, (name, top, half, hi)


def test_no_animals():
    """O dono não quer bicho nas esteiras: nenhum rótulo é parte de bicho, e as do guardião não voltam nem para o jogo nem para a lista de envio."""
    stats = rows()
    for name in NAMES:
        assert not {p.split("_")[0] for p in stats[name]["parts"]} & set(BEASTS), name
    assert not [n for n in stats if n.startswith("EsteiraGuarda")]
    assert "EsteiraGuarda" not in CONFIG and not [f for f in os.listdir(os.path.join(BLENDER, "out")) if f.startswith("EsteiraGuarda")]


@pytest.fixture(scope="module")
def models():
    """{ nome: [as peças do desenho] }, sem a Pivot. Cada uma tem o rótulo ("label") e a malha ("bm")."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import importlib

    out = {}
    for script in (s for s in SCRIPTS if os.path.exists(os.path.join(BLENDER, s))):
        for m in importlib.import_module(script[:-3]).build():
            out[m.name] = [g for g in m.groups.values() if g["label"] != "Pivot"]
    return out


@pytest.fixture(scope="module")
def drawn(models):
    """{ nome: [(rótulo, x, y, z), ...] } dos vértices de cada desenho."""
    return {name: [(g["label"], v.co.x, v.co.y, v.co.z) for g in groups for v in g["bm"].verts] for name, groups in models.items()}


def _mesh(groups):
    """Todas as peças numa malha só: (pontos, triângulos)."""
    points, tris = [], []
    for g in groups:
        g["bm"].verts.index_update()
        base = len(points)
        points += [v.co.copy() for v in g["bm"].verts]
        tris += [tuple(corner.vert.index + base for corner in t) for t in g["bm"].calc_loop_triangles()]
    return points, tris


def _pieces(groups):
    """Os pedaços inteiros de cada peça: [(rótulo, pontos, árvore)]. Dois pontos no mesmo lugar são um só (a quina viva vem repartida)."""
    from mathutils.bvhtree import BVHTree

    out = []
    for g in groups:
        points, tris = _mesh([g])
        spot, up = {}, []
        same = [spot.setdefault(tuple(round(c, 3) for c in p), len(spot)) for p in points]
        up = list(range(len(spot)))

        def root(a):
            while up[a] != a:
                up[a] = up[up[a]]
                a = up[a]
            return a
        for t in tris:
            for i in t[1:]:
                up[root(same[i])] = root(same[t[0]])
        parts = {}
        for t in tris:
            parts.setdefault(root(same[t[0]]), []).append(t)
        for part in parts.values():
            used = {i: k for k, i in enumerate(sorted({i for t in part for i in t}))}
            mine = [points[i] for i in used]
            out.append((g["label"], mine, BVHTree.FromPolygons(mine, [tuple(used[i] for i in t) for t in part])))
    return out


def _floating(groups, reach):
    """Os pedaços que não se apoiam em nada que chegue ao chão, com folga de `reach` studs."""
    pieces = _pieces(groups)
    held = [p for p in pieces if min(q.y for q in p[1]) < 0.6]
    left, new = [p for p in pieces if min(q.y for q in p[1]) >= 0.6], held
    while new and left:
        def touches(piece):
            return any(piece[2].overlap(one[2]) or any(one[2].find_nearest(q, reach)[0] for q in piece[1]) or any(piece[2].find_nearest(q, reach)[0] for q in one[1])
                       for one in new)
        new = [p for p in left if touches(p)]
        left = [p for p in left if all(p is not q for q in new)]
    return left


def _hollow(groups, way, step=0.3):
    """O maior afundado (studs²) que aparece quando o miúdo some, olhando na direção `way` (1: da praça; -1: de trás de quem corre): onde havia
    desenho e agora a vista bate mais de um stud para dentro. A pena e a coroa que somem na beirada, com o céu atrás, não contam."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    near, far = (BVHTree.FromPolygons(*_mesh(some)) for some in (groups, _far(groups)))
    ray, deep, big = Vector((way, 0, 0)), set(), 0
    for i in range(-40, 41):
        for k in range(1, 66):
            eye = Vector((-40 * way, k * step, i * step))
            before, after = near.ray_cast(eye, ray)[3], far.ray_cast(eye, ray)[3]
            if None not in (before, after) and after - before > 1:
                deep.add((i, k))
    while deep:
        stack, size = [deep.pop()], 0
        while stack:
            i, k = stack.pop()
            size += 1
            more = {(i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)} & deep
            deep -= more
            stack += more
        big = max(big, size)
    return big * step * step


def _far(groups):
    """O que a tela mostra de longe. (O Fogo só aparece com alguém correndo.)"""
    return [g for g in groups if g["label"] not in (NEAR, "Fogo")]


def test_far_away_nothing_floats_and_the_body_stays_whole(models):
    """A esteira vista do outro lado da praça: nenhum pedaço no ar (fora o que voa de propósito), a frente inteira para quem corre e as costas cheias para a praça."""
    for name, groups in models.items():
        assert {p[0] for p in _floating(_far(groups), 0.2)} <= FLY.get(int(name[11:]), set()), name
        for way, most in ((1, 8), (-1, 3)):
            assert _hollow(groups, way) <= most, (name, "da praça" if way > 0 else "de trás", round(_hollow(groups, way), 1))


def test_fits_the_round_stage(drawn):
    assert sorted(drawn) == sorted(NAMES)
    for name, verts in drawn.items():
        far = max((math.hypot(x - STAGE[0], z), label) for label, x, y, z in verts)
        assert far[0] <= STAGE[1] + 0.05, (name, far)
        front = max((math.hypot(x, z), label) for label, x, y, z in verts if x < -5)
        assert front[0] <= FRONT, (name, front)
        wide = max((abs(z), label) for label, x, y, z in verts if y < LOW)
        assert wide[0] <= WIDE, (name, wide)


def test_room_to_run(drawn):
    """A lona cobre a lona que se pisa, um tico por cima; nada do desenho no meio dela, da metade para trás, até a altura de uma pessoa com folga.
    (As peças da mesma cor e material são uma malha só: aqui vale onde está cada coisa, não o nome dela.)"""
    belt = _belt()
    for name, verts in drawn.items():
        lona = [x for label, x, y, z in verts if abs(z) <= belt["Half"] and belt["Top"] - 0.02 <= y <= belt["Top"] + 0.08]
        assert lona and min(lona) <= belt["X0"] + 0.6 and max(lona) >= belt["X1"] - 0.6, name
        run = [(label, round(x, 2), round(y, 2), round(z, 2)) for label, x, y, z in verts
               if belt["X0"] + 2.6 < x < belt["X1"] and abs(z) < belt["Half"] - 0.5 and belt["Top"] + 0.12 < y < belt["Top"] + 6]
        assert run == [], (name, run[:6])
        # o vão livre que o tests/treadmill_theme.luau promete aos mini-jogos (AIR): entre o arco e a ponta dos corrimãos, nada
        air = [(label, round(x, 2), round(y, 2), round(z, 2)) for label, x, y, z in verts if -3.4 < x < 3.5 and 1 < y < 5 and abs(z) < 2.5]
        assert air == [], (name, air[:6])


def test_the_runner_sees_the_whole_screen(drawn):
    """Entre a câmera de quem corre e a tela (a placa no SignPoint, W por H) não tem nada."""
    look = CONFIG[CONFIG.index("\n\tTreadmill = {", CONFIG.index("Config.PlotLook = {")):]
    x0, y0 = _numbers(re.search(r"SignPoint = \{([^}]*)\}", look).group(1))
    screen = re.search(r"\bScreen = \{\s*W = ([\d.]+), H = ([\d.]+)", look)
    wide, high = (float(v) for v in screen.groups())
    for name, verts in drawn.items():
        over = []
        for label, x, y, z in verts:
            if x <= x0 + 0.12 or x >= EYE[0] - 1:
                continue
            t = (EYE[0] - x0) / (EYE[0] - x)
            py, pz = EYE[1] + (y - EYE[1]) * t, EYE[2] + (z - EYE[2]) * t
            if abs(py - y0) < high / 2 - 0.05 and abs(pz) < wide / 2 - 0.05:
                over.append((label, round(x, 2), round(y, 2), round(z, 2)))
        assert over == [], (name, over[:6])


def test_the_body_is_a_real_treadmill_on_both_sides(drawn):
    """O arco e os dois corrimãos: quase tudo tem o par do outro lado, a menos de meio stud (o que sobra é enfeite: um remendo, uma toalha), e o
    corrimão desce de perto do arco até o chão de trás."""
    import numpy as np

    for name, verts in drawn.items():
        side = [np.array([(x, y, z * s) for _, x, y, z in verts if y < 8 and 2.6 < z * s <= WIDE]) for s in (-1, 1)]
        for one, other in (side, side[::-1]):
            alone = [np.abs(other - p).max(axis=1).min() > 0.5 for p in one]
            assert sum(alone) <= 0.2 * len(alone), (name, sum(alone), len(alone))
        for s in (-1, 1):
            side = [(x, y) for label, x, y, z in verts if y < 8 and 2.6 < z * s <= WIDE]
            rail = [max(y for x, y in side if k <= x < k + 1) for k in range(-4, 4)]
            assert rail[0] >= 4.4 and rail[-1] <= 3.4 and max(rail[:3]) > max(rail[3:6]) > rail[-1], (name, rail)


def test_each_theme_has_its_own_silhouette(drawn):
    """O que passa por cima do arco, visto por quem corre: enorme, e a largura em cada altura muda de uma para outra."""
    shape = {}
    for name, verts in drawn.items():
        high = [(y, abs(z)) for label, x, y, z in verts if y > 8.6]
        shape[name] = [max((z for y, z in high if low <= y < low + 1.2), default=0) for low in (8.6, 9.8, 11, 12.2, 13.4, 14.6, 15.8, 17)]
        assert max(y for y, z in high) >= (11 if name in ("EsteiraTema1", "EsteiraTema2") else 14), (name, "o tema aparece de longe (a do ferro-velho e a da academia são as simples)")
    names = sorted(shape)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert max(abs(p - q) for p, q in zip(shape[a], shape[b])) >= 0.6, (a, b, shape[a], shape[b])
