"""O Banco Cofrão por fora e a rua dele (art/blender/Cofrao.py), a zona 6: o que o models.json diz, os vãos que a colisão e o saguão usam e as peças
que se mexem. O quadro do prédio: a origem na soleira, y = 0 no piso do saguão, a praça 1,2 abaixo, a frente em -Z. No mapa ele fica no canto do fim
da zona, virado 45 graus: a calçada passa a 44 studs da porta, na direção (-0,707; -0,707), e os lados e o fundo ficam à vista."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import AVENIDA, BLENDER, rows, seen  # noqa: E402

TOWERS = ("TorreFinanceira1", "TorreFinanceira2", "TorreFinanceira3", "TorreFinanceira4")
LIMITS = {"CofraoPredio": 19000, "CofraoPorco": 6000, "CofraoNome": 3000, "CofraoPraca": 3000, "ArcoFinanceiro": 12000, "PosteFinanceiro": 960,
          "VasoFinanceiro": 800, **{name: 1500 for name in TOWERS}}
PLAZA, PLAZA_R = -1.2, 44.0
WALK, MOUTH = 44.0, 48.0  # da porta até a beira de fora da calçada, e a largura da boca da praça nela
SEWER = (-38.5, -8.0, 2.5)  # o bueiro da rua, que o jogo põe na ponta da praça
LOBBY_X, LOBBY_Y, LOBBY_Z = 26.0, 20.0, 1.6  # o saguão (CofraoDentro.py) começa aqui
PILLAR = 37.0  # os pilares da entrada: a rua de 48 mais a calçada de 10 de cada lado


@pytest.fixture(scope="module")
def desenho():
    """{modelo: Model} do Cofrao.py, como desenhado."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Cofrao

    return {m.name: m for m in Cofrao.build()}


def _verts(model, *labels):
    return [tuple(v.co) for g in model.groups.values() if g["label"] != "Pivot" and (not labels or g["label"] in labels) for v in g["bm"].verts]


def _box(points):
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


def _tree(model, skip=()):
    """(árvore de raios, o rótulo de cada triângulo)."""
    from mathutils.bvhtree import BVHTree

    verts, faces, labels = [], [], []
    for g in model.groups.values():
        if g["label"] in ("Pivot", *skip):
            continue
        base = len(verts)
        g["bm"].verts.index_update()
        verts += [v.co.copy() for v in g["bm"].verts]
        for f in g["bm"].faces:
            faces.append([base + v.index for v in f.verts])
            labels.append(g["label"])
    return BVHTree.FromPolygons(verts, faces, epsilon=0.0), labels


# ---------------------------------------------------------------------------------------------------- os modelos

def test_models_stats():
    """models.json: os onze do Cofrao.py, com a Pivot, até o limite de cada um, e a linha no Config.Models (0 enquanto espera o envio: ficam os blocos)."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        ids = dict(re.findall(r"^\t(\w+) = (\d+),", f.read().split("Config.Models = {")[1].split("\n}")[0], re.M))
    for name, limit in LIMITS.items():
        row = rows().get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Cofrao)"
        assert row["script"] == "Cofrao.py" and row["pivot"] is True and "Pivot" in row["parts"], name
        assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (name, row["drawn"])
        assert all(len(p.split("_")) in (2, 3) for p in row["parts"] if p != "Pivot"), name
        assert name in ids, f"{name} sem linha no Config.Models"
    assert {n for n, r in rows().items() if r["script"] == "Cofrao.py"} == set(LIMITS)


def test_script_builds_all(desenho):
    import build_all

    assert "Cofrao" in build_all.SCRIPTS
    assert set(desenho) == set(LIMITS)


# ---------------------------------------------------------------------------------------------------- o prédio

def _to_street(x, z):
    """(a, b) de um ponto do quadro: a studs da porta para a calçada, b para o lado."""
    r = math.sqrt(0.5)
    return -r * (x + z), r * (x - z)


def test_building_fills_its_frame(desenho):
    """A casca: x ±42 e z até 66 (o rodapé passa 0,62; a cornija e as pilastras, até 1,6), o porco pisa em y = 40, e o pé dela é o chão da praça. Só as
    graças dos lados saem mais da parede (o porquinho até 6,5, o varal e o tapete dos ratos até 3,5), e nada chega na calçada."""
    m = desenho["CofraoPredio"]
    lo, hi = _box(_verts(m, "Pedra2", "Telhado"))
    assert 42.0 <= -lo[0] <= 42.7 and 42.0 <= hi[0] <= 42.7 and 66.0 <= hi[2] <= 66.7, (lo, hi)
    lo, hi = _box(_verts(m))
    assert hi[1] == pytest.approx(40.0, abs=0.02) and PLAZA - 0.15 <= lo[1] < PLAZA, (lo, hi)
    assert lo[0] >= -48.5 and hi[0] <= 45.5 and hi[2] <= 69.5 and lo[2] >= -15.4, (lo, hi)
    assert max(_to_street(p[0], p[2])[0] for p in _verts(m)) < WALK - 6


def test_no_plain_wall_from_any_side(desenho):
    """Quem passa vê os lados e o fundo: em volta toda, a 7 studs do chão, nenhum trecho de parede lisa passa de 9 studs. As janelas têm o tamanho das da
    frente, e cada lado tem a sua graça: o porquinho entalado (-X), as notas no varal (+X) e a porta dos ratos (fundo)."""
    from mathutils import Vector

    m = desenho["CofraoPredio"]
    tree, labels = _tree(m)
    around = [((-60.0, z), (1, 0)) for z in [k * 0.5 for k in range(28, 98)]] + [((60.0, z), (-1, 0)) for z in [k * 0.5 for k in range(28, 98)]] + \
        [((x, 90.0), (0, -1)) for x in [k * 0.5 for k in range(-48, 49)]]
    run, last = 0.0, None
    for (x, z), (dx, dz) in around:
        where, _, index, _ = tree.ray_cast(Vector((x, 7.0, z)), Vector((dx, 0, dz)), 90.0)
        run = 0.0 if labels[index] in ("Vidraca", "Aro", "Reflexo") or (dx, dz) != last else run + 0.5
        last = (dx, dz)
        assert run <= 9.0, (x, z, labels[index], tuple(where))
    lit = [_box([tuple(v.co) for v in f.verts]) for g in m.groups.values() if g["label"] == "Lampada" for f in g["bm"].faces]
    panes = [hi for _, hi in lit if hi[1] == pytest.approx(15.2, abs=0.05)]  # a bandeira redonda de cada janela
    assert len(panes) == 15, len(panes)
    lo, hi = _box(_verts(m, "Porquinho", "Casco"))
    assert hi[1] > 7 and any(p[0] < -45 and 2 < p[1] < 9 for p in _verts(m, "Porquinho")), (lo, hi)
    assert all(p[0] > 38 and 10 < p[1] < 15.5 for p in _verts(m, "Nota", "Nota2", "Nota3"))
    assert any(p[2] > 66.9 and p[1] < 1.2 and abs(p[0]) < 1.5 for p in _verts(m, "Escuro"))


def test_door_ring_has_no_gaps(desenho):
    """Olhando de frente, entre o vão da porta e o tubo dourado só se vê o aro: ele desce até o piso dos dois lados e encosta na beirada do vão, sem
    fresta que mostre o que tem atrás."""
    from mathutils import Vector

    tree, labels = _tree(desenho["CofraoPredio"])
    foot = [(7.2 + 0.1 * k, 0.05 + 0.08 * j) for k in range(18) for j in range(12)]
    jamb = [(x, 0.05 + 0.35 * j) for x in (7.155, 7.165, 7.175) for j in range(34)]
    for side in (-1, 1):
        for x, y in foot + jamb:
            where, _, index, _ = tree.ray_cast(Vector((side * x, y, -3.0)), Vector((0, 0, 1)), 10.0)
            assert index is not None and labels[index] in ("Aro", "Friso", "Aco", "Aco2", "Parafuso"), (side * x, y, index and labels[index], where)


def test_no_hidden_caps(desenho):
    """Nenhum modelo tem duas tampas iguais de costas uma para a outra (dois pedaços de parede encostados): ninguém as vê, e elas riscam a emenda."""
    for name, m in desenho.items():
        seen = set()
        for g in m.groups.values():
            for f in g["bm"].faces:
                key = frozenset(tuple(round(c, 3) for c in v.co) for v in f.verts)
                assert key not in seen, (name, g["label"], tuple(f.calc_center_median()))
                seen.add(key)


def test_way_in_is_open(desenho):
    """Quem anda da rua até o saguão não atravessa nada: o vão de 14 x 12 da porta, do primeiro degrau até o fundo da casca."""
    from mathutils import Vector

    tree, labels = _tree(desenho["CofraoPredio"])
    for i in range(15):
        for j in range(1, 13):
            at = Vector((-6.9 + 13.8 * i / 14, 0.15 + 11.7 * (j - 1) / 11, -7.9))
            if at.y < 0.2:
                at.y = 0.2
            _, _, index, _ = tree.ray_cast(at, Vector((0, 0, 1)), 60.0)
            assert index is None, (tuple(at), labels[index])


def test_windows_show_the_lobby(desenho):
    """As duas janelas da frente mostram o saguão: na frente dele só o vidro translúcido e a cruz do caixilho."""
    from mathutils import Vector

    panes = [g for g in desenho["CofraoPredio"].groups.values() if g["label"] == "Vidro"]
    assert panes and all(g["material"] == "Glass" for g in panes)
    tree, labels = _tree(desenho["CofraoPredio"], skip=("Vidro",))
    for s in (-1, 1):
        for dx in (-2.6, -1.2, 1.2, 2.6):
            for y in (3.0, 6.0, 10.0):
                _, _, index, _ = tree.ray_cast(Vector((s * 20.0 + dx, y, -0.95)), Vector((0, 0, 1)), 60.0)
                assert index is None, (s, dx, y, labels[index])


def test_lobby_starts_where_the_front_wall_ends(desenho):
    """Nem vão nem parede dupla: a cara de dentro da parede da frente é o plano z = 1,6, em que o piso, os lados e o forro do saguão encostam, e
    atrás dela (fora a moldura, a cornija e o rodapé, até 0,6) o prédio não desenha nada até a altura do forro e a parede do fundo."""
    from mathutils import Vector

    verts = _verts(desenho["CofraoPredio"])
    inside = [p for p in verts if abs(p[0]) < LOBBY_X - 0.05 and 0.1 < p[1] < LOBBY_Y - 0.05 and LOBBY_Z + 0.6 < p[2] < 65.0]
    assert inside == []
    tree, labels = _tree(desenho["CofraoPredio"])
    for x, y in ((-24.8, 1.6), (-24.8, 17.6), (-13.0, 4.0), (-13.0, 17.0), (13.0, 4.0), (13.0, 17.0), (24.8, 1.6), (24.8, 17.6), (0.4, 17.6)):
        where, _, index, _ = tree.ray_cast(Vector((x, y, 20.0)), Vector((0, 0, -1)), 40.0)
        assert index is not None and where.z == pytest.approx(LOBBY_Z, abs=0.01), (x, y, where, index is not None and labels[index])
    # o piso da soleira chega no saguão, na altura dele
    for x in (-6.5, 0.0, 6.5):
        where, _, _, _ = tree.ray_cast(Vector((x, 5.0, LOBBY_Z - 0.05)), Vector((0, -1, 0)), 10.0)
        assert where is not None and -0.001 <= where.y <= 0.07, (x, where)


def test_tube_mouth_is_clear(desenho):
    """A boca do tubo: centro (33, 8), furo de raio 3,4. O tubo (raio até 3) entra por ela: a primeira coisa atrás é o fundo escuro."""
    from mathutils import Vector

    tree, labels = _tree(desenho["CofraoPredio"])
    for k in range(12):
        for r in (0.0, 1.6, 3.2):
            a = math.pi * 2 * k / 12
            where, _, index, _ = tree.ray_cast(Vector((33 + r * math.cos(a), 8 + r * math.sin(a), -30.0)), Vector((0, 0, 1)), 60.0)
            assert labels[index] == "Escuro" and where.z == pytest.approx(-0.45, abs=0.02), (r, k, labels[index], where)


def test_columns_stay_in_their_cylinders(desenho):
    """As quatro colunas de moedas cabem no cilindro da colisão: raio 3,2 em volta de x = ±14,2 e ±25,8, z = -4,6."""
    for p in _verts(desenho["CofraoPredio"], "MoedaA", "MoedaB", "MoedaC"):
        if -8.2 < p[2] < -1.0 and 0.9 < p[1] < 16.8 and abs(p[0]) < 30:
            assert min(math.hypot(abs(p[0]) - x, p[2] + 4.6) for x in (14.2, 25.8)) <= 3.25, p


def test_plaza_is_flat_and_opens_to_the_sidewalk(desenho):
    """A praça é de andar por cima: um disco de raio 44 que entra nas paredes dos lados, com uma beirada de 0,4. Na calçada ela abre uma boca de 48 no
    mesmo piso, sem beirada nem degrau; só os dois marcos de moedas são altos, um de cada lado, fora do vão. Nada passa da beira da calçada."""
    from mathutils import Vector

    plaza = desenho["CofraoPraca"]
    street = [(*_to_street(p[0], p[2]), p[1]) for p in _verts(plaza)]
    assert max(a for a, _, _ in street) == pytest.approx(WALK, abs=0.02)
    tall = [(a, b) for a, b, y in street if y > PLAZA + 0.42]
    assert tall and all(MOUTH / 2 < abs(b) < 32 and a > 36 for a, b in tall), "só os marcos são altos"
    assert min(p[1] for p in _verts(plaza)) >= PLAZA - 0.15 and max(p[2] for p in _verts(plaza)) <= 12.5
    # o desenho do piso sobe só um dedo da colisão (y = -1,2): o pé de quem anda não afunda nele
    flat = [y for a, b, y in street if math.hypot(a, b) < 41 and not (a > 34 and abs(b) > MOUTH / 2)]
    assert max(flat) <= PLAZA + 0.16, max(flat)
    # e chega plano até a calçada, em toda a largura da boca
    tree, _ = _tree(plaza)
    r = math.sqrt(0.5)
    for b in [k * 0.5 for k in range(-47, 48)]:
        for a in (30.0, 36.0, 40.0, 43.0, 43.9):
            where, _, _, _ = tree.ray_cast(Vector((r * (b - a), 6.0, -r * (a + b))), Vector((0, -1, 0)), 20.0)
            assert where is not None and PLAZA - 0.05 <= where.y <= PLAZA + 0.1, (a, b, where)


def test_plaza_lamps_mark_the_mouth(desenho):
    """De noite a calçada em volta do Banco não some no preto: em cima de cada marco da boca tem um globo, numa peça só dele (Lampada, a do NightGlow),
    âmbar e não branco (acesa na própria cor, a branca vira um borrão)."""
    row = rows()["CofraoPraca"]
    parts = [p for p in row["parts"] if p.split("_")[0] == "Lampada"]
    assert len(parts) == 1, parts
    color = parts[0].split("_")[1]
    assert int(color[4:6], 16) < 180, f"a cor do globo é quase branca: {color}"
    globes = [(*_to_street(p[0], p[2]), p[1]) for p in _verts(desenho["CofraoPraca"], "Lampada")]
    for side in (-1, 1):
        lo, hi = _box([g for g in globes if g[1] * side > 0])
        assert 39 < (lo[0] + hi[0]) / 2 < 41.5 and 27 < side * (lo[1] + hi[1]) / 2 < 29 and 1.0 < lo[2] < hi[2] < 5.0, (side, lo, hi)


def test_builder_knows_where_the_lamps_are(desenho):
    """O gerador acende os globos de noite, com uma poça de luz embaixo de cada um (0,05 acima do piso e da beirada, para não cintilar), e a colisão
    das pilhas tem o lugar, a largura e a altura do desenho: ninguém fica em pé dentro do globo."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import cofrao
    import swap

    assert swap.NIGHT_BOARDS["CofraoPraca"] == swap.NIGHT_BOARDS["CofraoPredio"] == "Lampada"
    plaza, (wide, tall) = desenho["CofraoPraca"], cofrao.MARK_SIZE
    for u, w in cofrao.MARKS:
        lo, hi = _box([p for p in _verts(plaza, "Lampada") if math.hypot(p[0] - u, p[2] - w) < 3])
        assert (lo[0] + hi[0]) / 2 == pytest.approx(u, abs=0.05) and (lo[2] + hi[2]) / 2 == pytest.approx(w, abs=0.05), (u, w, lo, hi)
        assert hi[1] == pytest.approx(PLAZA + tall, abs=0.05), "até o topo do globo"
        pile = max(math.hypot(p[0] - u, p[2] - w) for p in _verts(plaza) if math.hypot(p[0] - u, p[2] - w) < 3.5 and p[1] > PLAZA + 0.6)
        assert pile == pytest.approx(wide / 2, abs=0.1), "a largura da pilha"
    floor = [p[1] for p in _verts(plaza) if all(math.hypot(p[0] - u, p[2] - w) > wide / 2 + 0.1 for u, w in cofrao.MARKS)]  # tudo menos as pilhas
    assert 0.05 <= PLAZA + cofrao.MARK_POOL["y"] - max(floor) <= 0.2, max(floor)


def test_street_sewer_stays_clear(desenho):
    """O bueiro da rua (é do jogo) fica na ponta da praça: num círculo de 2,5 o piso é liso, com um dedo de folga para a tampa aparecer."""
    x, z, r = SEWER
    for name in ("CofraoPraca", "CofraoPredio"):
        for g in desenho[name].groups.values():
            if g["label"] in ("Piso", "Pivot"):
                continue
            near = [p for p in (v.co for v in g["bm"].verts) if math.hypot(p.x - x, p.z - z) < r - 0.35 and p.y < 5]
            assert near == [], (name, g["label"], near[:2])


# ---------------------------------------------------------------------------------------------------- o porco e o nome

def test_pig_moves(desenho):
    """O porco pisa na origem dele (o contrato: y até 66 no quadro, 26 no dele). A moeda desce na fenda até sumir nas costas; as orelhas e os olhos
    giram no eixo X, cada um numa peça só dele."""
    pig, row = desenho["CofraoPorco"], rows()["CofraoPorco"]
    lo, hi = _box(_verts(pig))
    assert abs(lo[1]) <= 0.05 and hi[1] <= 26.0 and max(-lo[0], hi[0]) <= 10.5, (lo, hi)
    assert set(row["spin_axes"]) == {"Orelhas", "Olhos"} and set(row["slide_axes"]) == {"Moeda"}
    for label in ("Orelhas", "Olhos"):
        assert row["spin_axes"][label]["axis"] == [1.0, 0.0, 0.0], label
    slide = row["slide_axes"]["Moeda"]
    assert slide["direction"] == [0.0, -1.0, 0.0]
    coin, back = _box(_verts(pig, "Moeda"))[1][1], _box(_verts(pig, "Corpo"))[1][1]
    assert coin > back + 5.0, "parada, a moeda aparece de longe"
    assert coin - slide["distance"] < back - 0.5, "no fundo, ela some dentro do porco"


def test_name_in_two_languages(desenho):
    """BANCO COFRÃO e PIGGY BANK, uma malha por idioma, em cima do painel do frontão. De noite só a cara da letra acende (Nome<idioma>): a grossura
    é do Contorno<idioma>, como nos letreiros das lojas."""
    row = rows()["CofraoNome"]
    assert set(row["languages"]) == {"Pt", "En"} and min(row["languages"].values()) > 400
    assert {p.split("_")[0] for p in row["parts"]} == {"NomePt", "NomeEn", "ContornoPt", "ContornoEn", "Pivot"}
    lo, hi = _box(_verts(desenho["CofraoNome"], "NomePt", "NomeEn"))
    assert -8.2 <= lo[2] and hi[2] <= -6.9 and lo[1] > 20.1 and hi[1] < 33.5 and max(-lo[0], hi[0]) < 22, (lo, hi)


# ---------------------------------------------------------------------------------------------------- a rua da zona

def test_arch_is_a_sister_of_the_others(desenho):
    """As medidas do test_entradas.py na rua larga: leve para quem olha, os pilares na beira de fora da calçada (com a plaquinha presa neles), nada
    em cima da rua nem do meio da calçada a menos de 11,5, o nome nos dois idiomas, a cabeça do pombo que mexe e peças que nenhum irmão tem."""
    import Entradas

    row, arch = rows()["ArcoFinanceiro"], desenho["ArcoFinanceiro"]
    assert seen(row) <= 7700 and len(row["parts"]) <= 54, (seen(row), len(row["parts"]))
    assert row["min"][1] <= 0.05 and row["size"][1] > 28 and row["size"][2] >= 2 * PILLAR
    assert set(row["languages"]) == {"Pt", "En"} and min(row["languages"].values()) > 500
    assert set(row["spin_axes"]) == {"Cabeca"} and row["spin_axes"]["Cabeca"]["axis"] == [0.0, 1.0, 0.0]
    low = min((p[1], p[2]) for p in _verts(arch) if abs(p[2]) <= 33.0)
    assert low[0] >= 11.5, low
    pes = [p[2] for p in _verts(arch) if p[1] < 0.6]
    assert min(abs(z) for z in pes) > 34.0 and {round(abs(z)) for z in pes} >= {35, 39}, "os pilares ficam em z = ±37"
    others = {g["label"] for m in Entradas.build() for g in m.groups.values()}
    assert len({g["label"] for g in arch.groups.values()} - others) >= 4


def test_arch_back_is_for_whoever_comes_home(desenho):
    """As costas do arco, como as dos irmãos, levam uma frase pintada pelo jogo: o lugar dela (ARCO_FRASES, no jeito do plaquinhas.json) cai inteiro em
    cima do papel do extrato, sem nada desenhado na frente, e o resto do painel também tem o que ver."""
    import Cofrao
    from mathutils import Vector

    with open(os.path.join(BLENDER, "plaquinhas.json"), encoding="utf-8") as f:
        spots = json.load(f).get("ArcoFinanceiro")
    if spots:  # quando a entrada da zona 6 estiver no placas.py, é o mesmo lugar (a cor da letra é de lá)
        clean = {k: [{a: b for a, b in q.items() if a != "cor"} for q in (v if isinstance(v, list) else [v])] for k, v in spots.items()}
        assert clean == {k: v if isinstance(v, list) else [v] for k, v in Cofrao.ARCO_FRASES.items()}
    arch = desenho["ArcoFinanceiro"]
    tree, labels = _tree(arch)
    assert len(Cofrao.ARCO_FRASES["costas"]) == 1
    for q in Cofrao.ARCO_FRASES["costas"]:
        c, s = math.cos(math.radians(q["giro"])), math.sin(math.radians(q["giro"]))
        for i in range(-10, 11):
            for j in range(-4, 5):
                a, b = i / 10 * q["larg"] * 0.45, j / 4 * q["alt"] * 0.43  # a letra ocupa 0,9 x 0,86 da tábua (placas.painted)
                where, _, index, _ = tree.ray_cast(Vector((20.0, q["v"] + a * s + b * c, q["u"] + a * c - b * s)), Vector((-1, 0, 0)), 40.0)
                assert index is not None and labels[index] == "Extrato" and 0.4 < where.x <= -q["w"] + 1e-3, (i, j, where, labels[index])
    behind = {g["label"] for g in arch.groups.values() if g["label"] != "Pivot" and any(v.co.x > 0.44 and abs(v.co.z) < 31 and 12 < v.co.y < 22 for v in g["bm"].verts)}
    assert {"Extrato", "Carimbo", "Durex"} <= behind, behind


def test_street_lamp_and_pot(desenho):
    """O poste segue os irmãos do RuaZonas.py: a lâmpada (Bulb) em z = -3,2, para a pista. O vaso cabe na calçada."""
    lo, hi = _box(_verts(desenho["PosteFinanceiro"], "Bulb"))
    assert (lo[2] + hi[2]) / 2 == pytest.approx(-3.2, abs=0.05) and lo[1] > 10.5
    lo, hi = _box(_verts(desenho["PosteFinanceiro"]))
    assert lo[1] >= -0.06 and hi[1] <= 14.5 and hi[2] <= 1.0
    lo, hi = _box(_verts(desenho["VasoFinanceiro"]))
    assert lo[1] >= -0.06 and hi[1] <= 5.1 and max(-lo[0], hi[0], -lo[2], hi[2]) <= 1.45


def test_towers_do_not_repeat(desenho):
    """Quatro contornos bem diferentes, para a rua não parecer cenário repetido: a altura e a largura mudam, a Bolsa é a baixa e larga, e cada uma tem
    salas que acendem de noite (Janela)."""
    size = {}
    for name in TOWERS:
        verts = _verts(desenho[name])
        lo, hi = _box(verts)
        assert -0.1 <= lo[1] <= 0.05 and max(-lo[0], hi[0]) <= 24.5 and max(-lo[2], hi[2]) <= 15.0, (name, lo, hi)
        size[name] = (hi[0] - lo[0], hi[1])
        assert any(g["label"] == "Janela" for g in desenho[name].groups.values()), name
        assert len(rows()[name]["parts"]) <= 13, (name, rows()[name]["parts"])
    heights = sorted(h for _, h in size.values())
    assert all(b - a >= 5 for a, b in zip(heights, heights[1:])), size
    assert size["TorreFinanceira3"][1] == heights[0] and size["TorreFinanceira3"][0] == max(w for w, _ in size.values()) > 45, size
