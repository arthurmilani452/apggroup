"""Limpeza de peso: os modelos do mapa perdem as faces que ninguém consegue ver (art/blender/hidden.py) e as curvas miúdas que
ninguém distingue (simplify.py) na hora de exportar, e o jogo apaga os blocos que sobram depois da troca (CullRules.Leftover).
Aqui se prova que nada visível some: uma conta separada solta raios de câmeras sorteadas no modelo de antes e no de depois."""
import collections
import json
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, HERE)
sys.path.insert(0, BLENDER)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import enxuga  # noqa: E402
import small_shops  # noqa: E402
import test_builder as tb  # noqa: E402

INDOOR = {"Lixeira": 1.5}  # a da salinha do Banco: em cima do piso de dentro, que é 1,2 mais alto que a praça (cofrao.PLAZA); ninguém a vê por baixo
LOW = 0.35  # a loja fica na calçada e a grama do lado é mais baixa: até isto abaixo do pé do modelo ainda aparece
# peças do mapa com tudo trocado: os blocos que ficam mais as dos modelos (eram 17.588 na versão 13). As entradas das zonas (#91) somam 163 e os
# letreiros das lojas grandes (#93) 173, uma por cor e com as letras em duas línguas (a tela desenha só uma): o teto vai de 12.000 a 12.400. Os portões que abrem (#106), uma peça a
# mais em cada um dos dois primeiros: 12.450. As lojas grandes por dentro (interiors.ROOM_LIMITS: 19 modelos, o balcão, o piso, as paredes e o teto e a
# peça viva de cada loja, uma peça por cor, com o máximo de cores de cada um no test_balcoes.py) somam 250, e as cinco lojinhas por dentro (a sala,
# o balcão e o que se mexe, umas 32 cores em cada uma no lugar das paredes lisas) somam 150: 12.850
# Na versão de 25/12 entraram a rua larga e comprida com as seis travessas, a zona 6 com o Banco, o trem, o labirinto e a roda-gigante: 15.229 medidas
# (eram 12.406 na 408; a conta por grupo sai de pecas.py, na junção). A vista mais cheia continua abaixo do teto de triângulos (test_builder.VIEW_CAP)
# e o que está longe não é desenhado no celular (LowGfx). O teto vai a 15.500, e o dos blocos que ficam, de 3.000 a 3.500
PARTS_IN_GAME_CAP, BLOCKS_CAP = 15500, 3500


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


@pytest.fixture(scope="module")
def anchors(tmp_path_factory):
    """(nome do modelo, atributos, altura da Anchor, âncora) de cada âncora do mapa."""
    ws = tb._workspace(tmp_path_factory.mktemp("leve"))
    out = []
    for item in tb._walk(ws):
        attrs = tb._attrs(item) if item.get("class") == "Model" else {}
        if "Model3D" in attrs:
            y = [tb._box(k)[0][1] for k in item.findall("Item") if tb._name(k) == "Anchor"]
            out.append((attrs["Model3D"], attrs, y[0], item))
    return ws, out


# ---------------------------------------------------------------- as listas do hidden.py valem para o mapa de hoje

def test_floor_and_scale_tables_match_the_map(anchors):
    """O modelo tratado como "sempre no chão" tem todas as âncoras no chão (até 0,35; para baixo pode, entra na terra) e nenhum fica
    maior no mapa do que o hidden.py pensa: senão sairia uma face que alguém vê (os de BIGGER_NOW foram conferidos à parte)."""
    pytest.importorskip("bpy")
    import hidden

    high, big = {}, {}
    for name, attrs, y, _ in anchors[1]:
        if hidden.on_floor(name) and y > INDOOR.get(name, 0.35):
            high[name] = max(y, high.get(name, 0))
        scale = attrs.get("Model3DScale")
        if scale is not None:
            top = max(float(v) for v in re.findall(r"\d+(?:\.\d+)?", str(scale)))
            if top > max(hidden.scale_of(name), hidden.BIGGER_NOW.get(name, 0)) + 1e-6:
                big[name] = max(top, big.get(name, 0))
    assert high == {}, f"ficam no alto: ponha em hidden.FLOATS: {high}"
    assert big == {}, f"maiores no mapa que no hidden.SCALE: {big}"


def test_see_through_labels_never_hide_anything(anchors):
    """Todo rótulo que uma âncora deixa translúcido (Alpha_<Rótulo>) está na lista do hidden.py: atrás dele se vê. Os nomes por idioma (NomeEn,
    PiscaEn: a tela mostra só um) não precisam: são peças que se separam (Model.separate), e o hidden.py já não deixa uma delas esconder o resto.
    As travas que a loja não usa (TravaLendario) também se separam."""
    pytest.importorskip("bpy")
    import hidden
    import TravaLendario

    locks = {k[6:] for name, attrs, _, _ in anchors[1] if name == "TravaLendario" for k in attrs if k.startswith("Alpha_")}
    assert locks and locks <= set(TravaLendario.build().own), locks
    labels = {k[6:] for name, attrs, _, _ in anchors[1] if name != "TravaLendario" for k in attrs if k.startswith("Alpha_")}
    spoken = {k for k in labels if k.endswith(("Pt", "En"))}
    assert labels - spoken and labels - spoken <= hidden.SEE_THROUGH, labels - spoken - hidden.SEE_THROUGH
    movers = {k for row in _rows().values() for k in row.get("spin_axes", {})}
    assert spoken and not spoken & hidden.SEE_THROUGH and not spoken & movers, spoken


# ---------------------------------------------------------------- as regras, em formas simples

def _model(draw, name="TesteLeve"):
    pytest.importorskip("bpy")
    import lowpoly as lp

    m = lp.Model(name, limit=10 ** 6)
    draw(m)
    m.pivot()
    return m


def _faces(m):
    """Triângulos por rótulo antes e depois de deixar leve."""
    objects = m.realize()
    before = {o.name.split("_")[0]: len(o.data.polygons) for o in objects}
    m.lighten(objects)
    return before, {o.name.split("_")[0]: len(o.data.polygons) for o in objects}


def test_buried_shape_goes_and_its_box_stays():
    red, blue = (255, 0, 0), (0, 0, 255)

    def draw(m):
        m.box("Fora", red, (6, 6, 6), pos=(0, 6, 0))
        m.box("Dentro", blue, (1, 1, 1), pos=(0, 6, 0))

    before, after = _faces(_model(draw))
    assert before["Dentro"] == 12 and after["Fora"] == 12
    assert 1 <= after["Dentro"] <= 6, "sobram só os triângulos que seguram a caixa da peça"


def test_room_furniture_and_glass_stay():
    """O que está num cômodo fechado continua (a câmera entra lá), e o vidro não esconde o que tem atrás."""
    def room(m):
        for x, z, sx, sz in ((-6, 0, 0.5, 12), (6, 0, 0.5, 12), (0, -6, 12, 0.5), (0, 6, 12, 0.5)):
            m.box("Parede", (200, 200, 200), (sx, 8, sz), pos=(x, 4, z))
        m.box("Teto", (90, 90, 90), (13, 0.5, 13), pos=(0, 8.2, 0))
        m.box("Mesa", (120, 80, 40), (2, 1, 2), pos=(0, 3, 0))

    before, after = _faces(_model(room))
    assert after["Mesa"] == before["Mesa"] == 12

    def glass(m):
        m.box("Vidro", (180, 220, 255), (3, 3, 3), pos=(0, 5, 0), material="Glass")
        m.box("Joia", (255, 220, 0), (1, 1, 1), pos=(0, 5, 0))

    before, after = _faces(_model(glass))
    assert after["Joia"] == before["Joia"] == 12


def test_lamp_hat_keeps_its_underside():
    """O chapéu do poste entra um pouco no globo aceso, que não faz sombra: sem a face de baixo do chapéu, o sol abria um risco na sombra."""
    def lamp(material):
        def draw(m):
            m.box("Chapeu", (40, 40, 60), (3, 0.4, 3), pos=(0, 8.2, 0))
            m.box("Globo", (255, 240, 180), (4, 2, 4), pos=(0, 7.05, 0), material=material)
        return _faces(_model(draw))[1]["Chapeu"]

    assert lamp("Neon") == 12 and lamp("SmoothPlastic") < 12


def test_bottom_goes_only_on_the_floor():
    def draw(m):
        m.box("Caixa", (200, 100, 0), (3, 3, 3), pos=(0, 1.5, 0))

    _, on_floor = _faces(_model(draw))
    _, flying = _faces(_model(draw, "ItemTeste"))
    assert on_floor["Caixa"] == 10 and flying["Caixa"] == 12


def test_strip_between_the_foot_and_the_lawn_stays():
    """A parede entra 0,3 na terra; a grama do lado fica 0,2 abaixo do pé da loja. A faixa entre os dois aparece: não pode sumir."""
    def draw(m):
        m.box("Parede", (250, 250, 250), (8, 5, 0.6), pos=(0, 2.5, 0))
        m.box("Rodape", (20, 90, 40), (8, 0.3, 0.8), pos=(0, -0.15, 0))

    before, after = _faces(_model(draw))
    assert before["Rodape"] == 12 and after["Rodape"] >= 8  # os 4 lados ficam


def test_moving_piece_is_never_hidden_by_the_rest():
    """A peça que se mexe sai do lugar: o que ela esconde agora aparece depois, e ela também."""
    def draw(m):
        m.spin("Roda", (0, 6, 0), (0, 0, 1))
        m.box("Corpo", (90, 90, 90), (6, 6, 6), pos=(0, 6, 0))
        m.box("Roda", (255, 255, 0), (1, 1, 1), pos=(0, 6, 0))

    before, after = _faces(_model(draw))
    assert after["Roda"] == before["Roda"] == 12 and after["Corpo"] == 12


def test_simplified_ball_stays_within_the_tolerance():
    pytest.importorskip("bpy")
    import hidden
    import simplify

    def draw(m):
        m.sphere("Bola", (255, 0, 0), 0.4, pos=(0, 5, 0), segments=24, rings=16)
        m.box("Tampo", (0, 0, 255), (4, 0.3, 4), pos=(0, 1, 0), bevel=0.05, segments=3)

    m = _model(draw)
    objects = m.realize()
    old = {o.name: _triangles(o) for o in objects}
    m.lighten(objects)
    limit = simplify.tolerance(m.name, hidden.scale_of(m.name))
    ball = next(o for o in objects if o.name.startswith("Bola"))
    assert len(ball.data.polygons) < 0.8 * len(old[ball.name])
    a, b = simplify.Surface(old[ball.name]), simplify.Surface(_triangles(ball))
    assert not a.off(b, limit + 1e-4) and not b.off(a, limit + 1e-4)
    assert simplify._box(old[ball.name]) == pytest.approx(simplify._box(_triangles(ball)), abs=1e-3)
    # o sombreado continua redondo: a normal de cada canto aponta para fora do centro da bola
    centre = sum((p for t in old[ball.name] for p in t), start=old[ball.name][0][0] * 0) / (3 * len(old[ball.name]))
    for poly in ball.data.polygons:
        for k in poly.loop_indices:
            out = (ball.data.vertices[ball.data.loops[k].vertex_index].co - centre).normalized()
            assert ball.data.corner_normals[k].vector.dot(out) > 0.93


# ---------------------------------------------------------------- nos modelos de verdade

def _triangles(obj):
    vs = obj.data.vertices
    return [tuple(vs[i].co.copy() for i in p.vertices) for p in obj.data.polygons]


PROOF = {"PosteJardim": "Rua", "Banco": "Rua", "Chafariz": "Praca", "CasinhaBairro1": "Casas", "BarracaLanche": "Neon", "Lancha": "Barcos"}


@pytest.mark.parametrize("name", sorted(PROOF))
def test_no_hole_opens_in_the_real_models(name):
    """Câmeras sorteadas em volta e dentro do modelo: cada ponto que se via antes tem, no modelo leve, uma face da mesma peça,
    virada para a câmera, a menos da tolerância dali. (A prova de todos os modelos fica no build: ver o LEIA-ME.)"""
    pytest.importorskip("bpy")
    import importlib

    from mathutils import Vector

    import hidden
    import simplify

    built = importlib.import_module(PROOF[name]).build()
    m = next(x for x in (built if isinstance(built, list) else [built]) if x.name == name)
    objects = [o for o in m.realize() if o.name != "Pivot"]
    old = [(t, o.name) for o in objects for t in _triangles(o)]
    m.lighten(list(m_objects(m)))
    new = [(t, o.name) for o in m_objects(m) if o.name != "Pivot" for t in _triangles(o)]
    assert len(new) < len(old)
    a, b = hidden.Soup([t for t, _ in old]), hidden.Soup([t for t, _ in new])
    scale = hidden.scale_of(name)
    near = max((simplify.tolerance(name, scale) or 0) * 1.5, 1e-3)
    gap = hidden.GAP / scale
    rng = random.Random(4321)
    lo = Vector([min(p[k] for p in a.points) for k in range(3)])
    hi = Vector([max(p[k] for p in a.points) for k in range(3)])
    rays, holes = 0, []
    while rays < 4000:
        if rng.random() < 0.4:
            eye = Vector([rng.uniform(lo[k], hi[k]) for k in range(3)])
        else:
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.6, 1.5)
        if (hidden.on_floor(name) and eye.z < (0.5 - LOW) / scale) or a.tree.find_nearest(eye)[3] < gap / 2 or not a.free(eye):
            continue
        for _ in range(25):
            u, v = sorted((rng.random(), rng.random()))
            p, q, r = old[rng.randrange(len(old))][0]
            way = (p * u + q * (v - u) + r * (1 - v)) - eye
            rays += 1
            hit = a.first_front(eye, way.normalized())
            if hit is None or (hidden.on_floor(name) and hit[1].z < -LOW):
                continue
            found = b.tree.find_nearest_range(hit[1], near)
            if any(new[i][1] == old[hit[0]][1] and b.normals[i].dot(way.normalized()) < 0.25 for _, _, i, _ in found):
                continue
            if _is_a_hole(a, b, old, new, eye, hit, near):
                holes.append((old[hit[0]][1], tuple(round(c, 2) for c in hit[1])))
    assert holes == [], f"{len(holes)} de {rays} raios: {holes[:5]}"


def _is_a_hole(a, b, old, new, eye, hit, near):
    """Um raio sozinho pode escapar pela emenda de dois triângulos, sem que ninguém veja nada. É furo quando, dos 8 raios em volta
    que viam a mesma peça no mesmo fundo, 3 ou mais agora veem outra coisa."""
    far = (hit[1] - eye).length
    way = (hit[1] - eye).normalized()
    side = way.orthogonal().normalized()
    up = way.cross(side)
    was = lost = 0
    for k in range(8):
        step = max(2e-3, 1e-3 * far)
        ray = (way * far + side * step * math.cos(k * math.pi / 4) + up * step * math.sin(k * math.pi / 4)).normalized()
        before = a.first_front(eye, ray)
        if before is None or old[before[0]][1] != old[hit[0]][1] or abs((before[1] - eye).length - far) > 0.1 + 0.02 * far:
            continue
        was += 1
        now = b.first_front(eye, ray)
        if now is None or new[now[0]][1] != old[hit[0]][1] or (now[1] - before[1]).length > max(0.06, 4 * near):
            lost += 1
    return was >= 6 and lost >= 3


def test_the_hole_detector_sees_a_missing_face():
    """A prova do teste de cima: tirar uma face à vista tem que acusar furo."""
    pytest.importorskip("bpy")
    import hidden
    from mathutils import Vector

    m = _model(lambda m: m.box("Caixa", (200, 100, 0), (3, 3, 3), pos=(0, 5, 0)), "ItemTeste")
    old = [(t, o.name) for o in m.realize() if o.name != "Pivot" for t in _triangles(o)]
    up = [i for i, (t, _) in enumerate(old) if (t[1] - t[0]).cross(t[2] - t[0]).normalized().z > 0.9]
    new = [t for i, t in enumerate(old) if i not in up]
    a, b = hidden.Soup([t for t, _ in old]), hidden.Soup([t for t, _ in new])
    eye = Vector((0.3, 0.2, 20))
    hit = a.first_front(eye, Vector((0, 0, -1)))
    assert _is_a_hole(a, b, old, new, eye, hit, 0.02)
    assert not _is_a_hole(a, a, old, old, eye, hit, 0.02)


def m_objects(m):
    """Os objetos do modelo na cena, na ordem do realize()."""
    import bpy

    return [bpy.context.scene.objects[m.part_name(m.groups[key])] for key in sorted(m.groups)]


# ---------------------------------------------------------------- a conta

def test_every_map_model_went_through_the_diet():
    """models.json: "drawn" é a conta do desenho e "triangles" a do arquivo, nunca maior. As armas e a farda saem inteiras.
    Os 8% são a média do mapa, dos carros e das placas (que escondem um quarto das faces) às lojinhas (que mostram quase tudo: de 2% a 6%). As seis
    lojas de 28/12 (os scripts Loja*.py) são desse segundo tipo e a dieta tirou 3% delas: contam à parte, com o teto delas, e o resto do mapa
    continua nos mesmos 8%. Juntar as duas contas reprovaria por 506 triângulos sem que nada tivesse engordado."""
    rows = _rows()
    for name, row in rows.items():
        assert row["triangles"] <= row["drawn"], name
        if not row.get("pivot") or row.get("attach"):
            assert row["triangles"] == row["drawn"], f"{name}: visto de perto, de qualquer lado"
    map_rows = [r for r in rows.values() if r.get("pivot") and not r.get("attach")]
    new_shops = {f"Loja{sid}.py" for sid in small_shops.SHOPS if small_shops.bilingual(sid)}
    for rate, group in ((0.92, [r for r in map_rows if r["script"] not in new_shops]), (0.975, [r for r in map_rows if r["script"] in new_shops])):
        assert group and sum(r["triangles"] for r in group) <= rate * sum(r["drawn"] for r in group), rate


def test_parts_in_game_budget(anchors):
    """As peças que o celular guarda com o mapa trocado: em cada âncora, os blocos que ainda servem (a regra do CullRules.Leftover) e as
    peças do modelo; fora delas, tudo. O miúdo das zonas fechadas que a tela nunca desenha não vai no lugar (enxuga.unseen, test_estica)."""
    ws, found = anchors
    rows, kept = _rows(), collections.Counter()
    inside, live, stats = set(), enxuga.live_models(), enxuga._stats()
    for name, _, _, item in found:
        if name not in rows:
            continue
        look = tb._attrs(item)
        if enxuga.unseen(name, tb._pos(tb._kids(item)["Anchor"])[0], look.get("Model3DScale", 1), any(k.startswith("Pivot_") for k in look), live, stats):
            inside.update(tb._walk(item))
            continue
        kept["modelos"] += len(rows[name]["parts"]) - 1  # a Pivot sai
        for part in tb._walk(item):
            if part.get("class") not in tb.PART_CLASSES:
                continue
            inside.add(part)
            children = {k.get("class") for k in part.findall("Item")}
            if tb._name(part) in enxuga.KEEP or tb._flag(part, "CanCollide") or tb._flag(part, "CanTouch") \
                    or set(tb._attrs(part)) - {"NightGlow"} or children - {"SpecialMesh", "BlockMesh", "CylinderMesh"}:
                kept["blocos"] += 1
    kept["soltas"] = sum(1 for i in tb._walk(ws) if i.get("class") in tb.PART_CLASSES and i not in inside)
    assert kept["blocos"] < BLOCKS_CAP, kept
    assert sum(kept.values()) <= PARTS_IN_GAME_CAP, kept
    assert math.isfinite(sum(kept.values()))


# nomes que os scripts procuram em OUTRO lugar (no corpo de alguém, no modelo já trocado, numa peça que fica) e que também batizam um bloco que some
# (Folha: a da porta do reforço; o modelo dela tem uma com o mesmo nome. Olho e Pupila: os do rosto dos bonecos, que a abertura procura no corpo copiado.
# Bone: o desenho do osso na janela dos cachorros. Gable: a frente do telhado da casa da base, que o servidor monta em blocos e a sirene procura.
# Key: o desenho da tecla no botão de segurar, na tela. Paper: o papel do aviso do roubo, também na tela)
HOMONIMOS = {"Areia", "Beam", "Board", "Body", "Bone", "Botao", "Caixa", "Counter", "Dome", "Door", "Farol", "Folha", "Frame", "Gable", "Handle", "Head", "Item", "Key", "Mark", "Mountain", "Olho",
             "Paper", "Pupila", "Ring", "Roof", "Screen", "Stand", "Step", "Wheel"}


def test_names_the_game_looks_for_survive_the_swap(anchors):
    """Nenhum script procura pelo nome um bloco que some na troca: a tampa redonda do asfalto sumia, e o túnel do Bairro ficava sem saída (25/12)."""
    ws, found = anchors
    gone = set()
    for _, _, _, item in found:
        for part in tb._walk(item):
            children = {k.get("class") for k in part.findall("Item")}
            if part.get("class") in tb.PART_CLASSES and tb._name(part) not in enxuga.KEEP and not tb._flag(part, "CanCollide") \
                    and not tb._flag(part, "CanTouch") and not children - {"SpecialMesh", "BlockMesh", "CylinderMesh"}:
                gone.add(tb._name(part))
    wanted = set()
    for root, _, files in os.walk(os.path.join(AVENIDA, "src")):
        for name in files:
            with open(os.path.join(root, name), encoding="utf-8") as f:
                for a, b in re.findall(r'(?:FindFirstChild|WaitForChild|FindFirstDescendant)\(\s*"(\w+)"|\.Name\s*[=~]=\s*"(\w+)"', f.read()):
                    wanted.add(a or b)
    assert gone & wanted <= HOMONIMOS, "o jogo procura e a troca apaga: põe no KEEP do CullRules (e do enxuga) ou, se é outra coisa com o mesmo nome, aqui"
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "CullRules.luau"), encoding="utf-8") as f:
        keep = re.search(r"^local KEEP = \{(.*)\}$", f.read(), re.M).group(1)
    assert set(re.findall(r"(\w+) = true", keep)) == enxuga.KEEP, "as duas listas são a mesma"


def test_every_tunnel_stop_has_a_lid_after_the_swap(anchors):
    """Cada parada do túnel sai num bueiro da fuga ou, onde não há (o Bairro), na tampa redonda do asfalto, que fica no mapa depois da troca."""
    ws, _ = anchors
    zones = {int(z) for z in re.findall(r"\bZone = (\d+)", re.search(r"^Config\.Tunnel = \{(.*?)^\}", open(enxuga.CONFIG, encoding="utf-8").read(), re.S | re.M).group(1))}
    assert zones, "as paradas de Config.Tunnel"
    start, length = tb.common.MAP["AvenueStartX"], tb.common.MAP["ZoneLength"]
    lids = {1 + int((tb._box(p)[0][0] - start) // length) for p in tb._walk(ws) if p.get("class") in tb.PART_CLASSES and tb._name(p) == "Manhole"}
    sewers = next(i for i in tb._walk(ws) if tb._name(i) == "Sewers" and i.get("class") in ("Folder", "Model"))
    lids |= {1 + int((tb._box(p)[0][0] - start) // length) for p in sewers.findall("Item") if p.get("class") in tb.PART_CLASSES}
    assert "Manhole" in enxuga.KEEP and zones <= lids, (zones, lids)
