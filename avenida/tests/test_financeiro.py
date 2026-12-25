"""O Centro Financeiro (a zona 6, builder/financeiro.py): as torres, os vasos, os bancos de praça e o chão em volta do Banco Cofrão.

O dono pediu a zona muito bem feita em 3D, sem prédio repetido e sem poluir, com o Banco no canto como a estrela. Aqui: quatro torres diferentes,
cada uma com os blocos e as caixas dela; nada no caminho de quem corre, de quem anda, da travessa e da porta do Banco; a vista livre do arco até
o Banco; o chão até o fundo do prédio; e o bairro sem sortear nada (o resto do mapa sai igual)."""
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import financeiro  # noqa: E402
import ground  # noqa: E402
import placas  # noqa: E402
import police  # noqa: E402
import skyline  # noqa: E402
import swap  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import rows  # noqa: E402

SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
X0, X1 = world.zone_x0(6), world.zone_x0(6) + common.MAP["ZoneLength"]
BANK = (1340.0, 1476.0, -156.0)  # o lote do Banco no gerador: de x a x, e o fundo dele
PARTS, TRIS = 420, 18000  # o que o bairro inteiro (sem o Banco) pode gastar: peças em blocos e triângulos das torres e dos vasos


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _box(p):
    """(x0, x1, y0, y1, z0, z1) da peça, contando o giro dela."""
    f, s = p.props["CFrame"], p.props["Size"]
    half = [sum(abs(f.r[3 * i + j]) * v / 2 for j, v in enumerate((s.x, s.y, s.z))) for i in range(3)]
    return tuple(v for i in range(3) for v in (f.p[i] - half[i], f.p[i] + half[i]))


@pytest.fixture(scope="module")
def mapa():
    common.reset()
    root = Inst("Folder", "Workspace", children=world.build_world({}))
    return root, list(common.ANCHORS)


def _pieces(m):
    return [p for p in _walk(m) if "Size" in p.props and "CFrame" in p.props]


def _ours(root):
    """Os Models do bairro: os do gramado (Zone6Decor) e os da calçada da zona (StreetLife)."""
    game = next(c for c in root.children if c.name == "Map")
    kids = {c.name: c for c in game.children}
    return [m for m in [*kids["Zone6Decor"].children, *kids["StreetLife"].children]
            if m.cls == "Model" and all(X0 < p.props["CFrame"].p[0] < X1 for p in _pieces(m))]


def _solids(root):
    """[(Model, peça)] do que colide no bairro."""
    return [(m, p) for m in _ours(root) for p in _pieces(m) if p.props.get("CanCollide", True)]


def _seen(p):
    return p.props.get("Transparency", 0) < 1


def test_six_zones_open():
    """A zona 6 está aberta: o muro da obra foi para o fim dela e o que era obra dela saiu."""
    assert common.MAP["ActiveZones"] == 6 and world.BARRIER_X == X1 == 1485
    assert set(placas.ARCHES) == {1, 2, 3, 4, 5, 6} and 6 in police.ZONES


def test_every_tower_is_a_different_one(mapa):
    """Quatro torres, nenhuma repetida e nenhuma da altura da outra, de frente para a avenida, cada uma com o corpo em blocos por baixo do
    modelo e com caixa que colide; a peça do Blender cabe no que o contrato deu."""
    root, anchors = mapa
    towers = [m for m in _ours(root) if m.name == "OfficeTower"]
    models = [m.attributes["Model3D"] for m in towers]
    assert sorted(models) == sorted(t[0] for t in financeiro.TOWERS) and len(set(models)) == 4, models
    stats, tops = rows(), []
    for m in towers:
        name = m.attributes["Model3D"]
        assert stats[name]["triangles"] <= financeiro.MODELS[name]["tris"], name
        blocks = [p for p in _pieces(m) if _seen(p)]
        hits = [p for p in m.children if p.name == "Hitbox"]
        assert len(blocks) >= 20 and len(hits) == len(financeiro.MODELS[name]["solids"]), (name, len(blocks), len(hits))
        x, y, z = next(c for c in m.children if c.name == "Anchor").props["CFrame"].p
        ry = next(ry for n, p, ry, _ in anchors if n == name and abs(p[0] - x) < 1e-6 and abs(p[2] - z) < 1e-6)
        assert ry == (0.0 if z > 0 else 180.0), (name, ry)  # a frente do modelo é o -Z dele
        tops.append(stats[name]["size"][1])
    assert all(abs(a - b) > 5 for i, a in enumerate(tops) for b in tops[i + 1:]), tops


def test_far_towers_are_not_all_alike(mapa):
    """No horizonte, atrás do bairro, as torres de vidro têm cinco caras (parede, vidro e telhado) e a vizinha nunca é da mesma cor."""
    root, _ = mapa
    far = [m for m in _walk(root) if m.cls == "Model" and str(m.attributes.get("Model3D", "")).startswith("PredioFinanceiro")]
    for side in (-1, 1):
        row = []
        for m in far:
            x, _, z = next(c for c in m.children if c.name == "Anchor").props["CFrame"].p
            if z * side > 0:
                colors = [m.attributes[f"Color_{label}"] for label in ("Parede", "Janela", "Telhado")]
                row.append((x, tuple(colors)))
        row.sort()
        assert len(row) == 7 and len({look for _, look in row}) == len(skyline.GLASS_TOWERS) == 5, (side, row)
        assert all(a[1][k] != b[1][k] for a, b in zip(row, row[1:]) for k in range(3)), (side, row)


def test_nothing_in_the_way(mapa):
    """Nada do bairro fica na pista, na faixa de andar da calçada, na travessa nem na boca da praça do Banco, e nada que dê para subir fica a
    menos de 12 studs do muro da obra."""
    root, _ = mapa
    solids = _solids(root)
    assert len(solids) >= 30, len(solids)
    tx, bank = travessas.TRAVESSAS[6]["x"], travessas.BANK
    for m, p in solids:
        x0, x1, _, _, z0, z1 = _box(p)
        lo, hi = (z0, z1) if z0 > 0 else (-z1, -z0)
        where = (m.name, m.attributes.get("Model3D"), [round(v, 2) for v in _box(p)])
        assert lo > travessas.CURB, where  # fora da pista e do meio-fio
        assert hi < travessas.SPLIT + 0.35 or lo > travessas.WALK1 - 0.35, where  # a faixa de andar inteira livre
        assert x1 < tx - travessas.MOUTH or x0 > tx + travessas.MOUTH, where
        if z1 < 0:
            assert x1 < 1368 or x0 > 1416, where  # a boca da praça
        assert x1 < X1 - 12, where


def test_the_bank_is_seen_from_the_arch(mapa):
    """Quem passa pelo arco vê o Banco: de vários pontos da pista na boca da zona até a porta, o letreiro e o porco, nenhuma torre, árvore ou vaso
    corta a linha."""
    root, _ = mapa
    tall = [_box(p) for m in _ours(root) for p in _pieces(m) if _seen(p) or p.props.get("CanCollide", True)]
    for eye in ((X0 + 3, 6.0, 12.0), (X0 + 3, 6.0, 0.0), (X0 + 3, 6.0, -12.0), (X0 + 20, 6.0, 0.0)):
        for target in ((1392.0, 8.0, -79.0), (1382.0, 24.0, -79.0), (1402.0, 24.0, -69.0), (1408.0, 48.0, -95.0)):
            for k in range(1, 100):
                x, y, z = (a + (b - a) * k / 100 for a, b in zip(eye, target))
                hit = next((b for b in tall if b[0] < x < b[1] and b[2] < y < b[3] and b[4] < z < b[5]), None)
                assert hit is None, (eye, target, [round(v, 1) for v in hit])


def test_ground_reaches_behind_the_bank(mapa):
    """O chão da zona 6 vai até o fundo do Banco e além (a grama aparada, que usa a do Bairro Nobre enquanto a imagem dela não tem ID), e no lote
    dele não há muro, morro nem prédio do horizonte."""
    root, _ = mapa
    x0, x1, back = BANK
    lawn = [r for r in ground.regions() if r[0] == "financeiro"]
    assert any(a <= x0 and b >= x1 and c <= back for _, a, b, c, _ in lawn), lawn
    choices = [name for name, _ in ground.IMAGES["financeiro"]]
    assert choices == ["gramado_financeiro", "xadrez_nobre"]
    assert os.path.exists(os.path.join(HERE, "..", "art", "checker", choices[0] + ".png"))
    for ids, want in (({"xadrez_nobre": "a", "xadrez_financeiro": "b"}, "a"), ({"gramado_financeiro": "c", "xadrez_nobre": "a"}, "c"),
                      ({"xadrez_financeiro": "b"}, "b")):
        sheet = next(p for p in ground.layer(ids).children if p.name.startswith("Checker_financeiro"))
        assert sheet.children[0].props["Texture"].url == want
    known = {id(p) for c in _walk(root) if c.name == "Cofrao" for p in _walk(c)}
    for p in _pieces(root):
        if id(p) in known or not _seen(p):
            continue
        a, b, _, top, c, d = _box(p)
        if top > 3 and a < x1 and b > x0 and c < -100 and d > back:
            raise AssertionError((p.name, [round(v, 1) for v in _box(p)]))


def test_nothing_is_drawn_by_chance():
    """O bairro não sorteia nada: abrir a zona 6 não muda uma folha das outras."""
    state = common.RNG.getstate()
    try:
        common.RNG.seed(77)
        before = common.RNG.getstate()
        pl = type("Pl", (), {"reserve": lambda *a, **k: None})()
        m = Inst("Model", "Zone6Decor")
        financeiro.build(m, pl)
        financeiro.street(m)
        assert common.RNG.getstate() == before and len(m.children) > 20
    finally:
        common.RNG.setstate(state)


def test_signs_have_both_languages():
    """O nome da rua, o do beco e a placa do banco sem taxa têm texto em português e em inglês."""
    with open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8") as f:
        text = f.read()
    for key in ("ZONE_6", "ZONE_JOKE_6", "STREET_FAZ_ME_RIR", "STREET_BOLETO", "STREET_NO_FEE", "ARCH6_NOTE", "ARCH6_BACK"):
        found = re.findall(rf'^\t\t{key} = "(.+?)",', text, re.M)
        assert len(found) == 2 and found[0] != found[1], (key, found)


def test_calm_at_night(mapa):
    """De noite as torres acendem só as janelas (swap.NIGHT_WINDOWS) e o bairro não põe luz própria: quem ilumina é o poste."""
    root, _ = mapa
    for model, *_ in financeiro.TOWERS:
        assert model in swap.NIGHT_WINDOWS, model
    for m in _ours(root):
        assert not [c for c in _walk(m) if c.cls in ("PointLight", "SpotLight", "SurfaceLight")], m.name


def test_few_big_pieces(mapa):
    """Poucas peças boas: o bairro inteiro, sem o Banco, cabe em PARTS peças em blocos e TRIS triângulos dos modelos dele."""
    root, anchors = mapa
    parts = sum(len(_pieces(m)) for m in _ours(root))
    stats = rows()
    tris = sum(stats[name]["triangles"] for name, *_ in anchors if name in financeiro.MODELS)
    assert parts <= PARTS and tris <= TRIS, (parts, tris)
