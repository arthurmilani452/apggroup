"""As entradas das zonas (#91): os cinco arcos da avenida, cada um de um jeito, e o tapume NOVAS ZONAS do fim dela.

O dono reclamou de duas coisas: um cartão escuro que voava em cima das placas (ZoneInfoSign: não existe mais) e as placas "genéricas". O que se
vê agora é o art/blender/Entradas.py: o nome em letras 3D (uma malha por idioma), o número da zona como peça do cenário, um bicho mascarado que
se mexe pouco e uma frase pintada à mão na frente e atrás. Aqui: os modelos, a rua livre, as frases nas tábuas e o que o mapa põe
(builder/placas.py)."""
import os
import re
import sys

import pytest
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import decor  # noqa: E402
import estica  # noqa: E402
import neon  # noqa: E402
import placas  # noqa: E402
import world  # noqa: E402
from rbxlx import Inst  # noqa: E402
from test_blender_models import BLENDER, rows, seen  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
MODELS = [a["model"] for a in placas.ARCHES.values()] + [placas.SOON["model"]]
SEEN_TRIS = 7700  # o que uma pessoa vê de cada um, no máximo (são o marco da zona: de um lugar se veem um ou dois de perto)
PAIR_TRIS = 7190  # as entradas 1 e 2 somadas: do pior lugar da avenida (x = 135) se veem as duas, e com a festa de Natal só sobra isto no celular
PARTS_MAX = 54  # as MeshParts de cada um (as cores somadas por rótulo)
# em cima da pista (|z| até 18) nada fica a menos disto do chão. No desenho dos modelos, feito para a rua estreita: no mapa os dois crescem com o arco
# (de 25 para dentro, nada a menos de 16)
ROAD, FREE = 18.0, 11.5
# o lugar de cada um: no começo da zona dele, 2 para dentro; o da Praia fica 2 para fora e o do Deserto 3 para dentro (world.ARCH_IN)
X = {n: common.MAP["AvenueStartX"] + common.MAP["ZoneLength"] * (n - 1) + {2: -2.0, 3: 3.0}.get(n, 2.0) for n in range(1, common.MAP["ActiveZones"] + 1)}
PILLAR = 26.0  # |z| dos pilares no desenho dos modelos (a rua estreita): no mapa eles caem em estica.Z(PILLAR), e o arco inteiro cresce junto
WIDE = {6}  # os que já foram desenhados na medida da rua larga: o modelo não cresce
NAME_EDGE = 17.55  # no desenho do Bairro: até que u o nome tapa a tábua do cachorro, da câmera do carregamento (medido na foto)
SOLID = {1: (4.6, 22.0), 6: (3.8, 14.5)}  # a Hitbox de cada pilar (largura, altura) antes de crescer; as outras entradas: (3.6, 17)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _strings():
    """{"pt": {chave: texto}, "en": {...}} do Shared/Strings.luau."""
    text = _read(os.path.join(SHARED, "Strings.luau"))
    cut = text.index("\n\ten = {")
    return {lang: {k: v.replace("\\n", "\n") for k, v in re.findall(r'^\t\t(\w+) = "(.*?)",', part, re.M)}
            for lang, part in (("pt", text[:cut]), ("en", text[cut:]))}


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


@pytest.fixture(scope="module")
def mapa():
    common.reset()
    root = Inst("Folder", "Workspace", children=world.build_world({}))
    return {m.name: m for m in _walk(root) if m.cls == "Model" and (m.name.startswith("ZoneArch") or m.name in ("SoonPortal", "SoonArch"))}


@pytest.fixture(scope="module")
def desenho():
    """{modelo: [(rótulo, vértices no frame da âncora)]} do Entradas.py e do arco do Cofrao.py, como desenhados."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Cofrao
    import Entradas

    models = [*Entradas.build(), Cofrao.arco_financeiro()]
    return {m.name: [(g["label"], [tuple(v.co) for v in g["bm"].verts]) for g in m.groups.values() if g["label"] != "Pivot"] for m in models}


# ---------------------------------------------------------------------------------------------------- os modelos

def test_models_stats():
    """models.json: os seis do Entradas.py e o do Centro Financeiro (Cofrao.py), com a Pivot, os pés no chão, leves para o que são (o que uma
    pessoa vê e quantas peças) e o nome nos dois idiomas. A linha deles existe no Config.Models (0 enquanto espera o envio: ficam os blocos de
    reserva)."""
    stats, config = rows(), _read(os.path.join(SHARED, "Config.luau"))
    ids = dict(re.findall(r"^\t(\w+) = (\d+),", config.split("Config.Models = {")[1].split("\n}")[0], re.M))
    for name in MODELS:
        row = stats[name]
        script = "Cofrao.py" if name == "ArcoFinanceiro" else "Entradas.py"
        assert row["script"] == script and row["pivot"] is True and "Pivot" in row["parts"], name
        assert seen(row) <= SEEN_TRIS and len(row["parts"]) <= PARTS_MAX, (name, seen(row), len(row["parts"]))
        assert row["min"][1] <= 0.05 and row["size"][1] > 28 and row["size"][2] > 50, (name, row["min"], row["size"])
        assert set(row["languages"]) == {"Pt", "En"} and min(row["languages"].values()) > 500, (name, row["languages"])
        assert name in ids, name
        assert all(len(p.split("_")) in (2, 3) for p in row["parts"] if p != "Pivot"), name
        assert row["spin_axes"], f"{name}: nada se mexe"
    assert seen(stats["ArcoBairro"]) + seen(stats["ArcoPraia"]) <= PAIR_TRIS, (seen(stats["ArcoBairro"]), seen(stats["ArcoPraia"]))
    assert not [n for n in stats if n.startswith("ArcoZona") or n == "ArcoEmBreve"], "os arcos antigos saíram"


def test_road_stays_free(desenho):
    """Em cima da pista e das faixas (|z| até 18) nada dos arcos fica a menos de 11,5 studs do chão: ninguém atravessa letra nem bicho correndo. (O
    tapume fica na barreira, onde ninguém passa; ele só não cobre as artes das zonas que vêm, que vão até 6,2.)"""
    for name, groups in desenho.items():
        floor = 6.3 if name == placas.SOON["model"] else FREE
        low = min((y, label) for label, verts in groups for x, y, z in verts if abs(z) <= ROAD)
        assert low[0] >= floor, (name, low)


def test_every_entrance_is_its_own_piece(desenho):
    """Nenhum é o outro pintado de outra cor: tirando o nome, a plaquinha e o que é de madeira, prego e corda, cada um tem peças que nenhum outro
    tem, e a silhueta (o alto do arco visto de frente, de 2 em 2 studs) é diferente da de todos os outros."""
    comum = {"NomePt", "NomeEn", "PiscaPt", "PiscaEn", "Plaquinha", "Prego", "Corda", "Fio"}
    labels = {name: {label for label, _ in groups} - comum for name, groups in desenho.items()}
    for name, mine in labels.items():
        others = set().union(*(v for k, v in labels.items() if k != name))
        assert len(mine - others) >= 4, (name, sorted(mine - others))

    def skyline(groups):
        top = {}
        for _, verts in groups:
            for x, y, z in verts:
                k = round(z / 2)
                top[k] = max(top.get(k, 0.0), y)
        return [top.get(k, 0.0) for k in range(-14, 15)]

    lines = {name: skyline(groups) for name, groups in desenho.items()}
    names = sorted(lines)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            gap = sum(abs(p - q) for p, q in zip(lines[a], lines[b])) / len(lines[a])
            assert gap > 1.5, (a, b, round(gap, 2))


# ---------------------------------------------------------------------------------------------------- as frases

def test_phrases_exist_in_both_languages():
    """Cada frase pintada tem a chave em PT (igual à do gerador) e em EN, diferente (o humor adaptado), em maiúsculas de pintor de placa, e tantas
    quantas são as tábuas do plaquinhas.json."""
    texts = _strings()
    keys = []
    for model, says in placas.NOTES.items():
        spot = placas.PAINTED[model]
        assert len(says["back"]) == len(spot["costas"]) and ("board" in says) == ("tabua" in spot), model
        for key, pt in [says["note"], *says["back"]] + [says[k] for k in ("behind", "board") if k in says]:
            keys.append(key)
            assert texts["pt"][key] == pt, key
            assert texts["en"][key] != pt and texts["en"][key], key
    assert len(keys) == len(set(keys)) == 16  # (as 2 do Centro Financeiro são as mais novas)
    assert set(placas.PAINTED) - {"_"} == set(MODELS)


@pytest.mark.parametrize("language", ["pt", "en"])
def test_phrases_are_big_enough_to_read(language):
    """O TextScaled aperta a frase na tábua: com a letra larga do pincel (0,62 da altura cada uma), a maiúscula fica com 0,5 stud ou mais (as da
    avenida se leem a uns 20 studs) e as das costas, que quem foge lê de longe, com 1 stud ou mais."""
    texts = _strings()[language]
    for model, says in placas.NOTES.items():
        spot = placas.PAINTED[model]
        places = [(says["note"], spot["plaquinha"], 0.5), *[(line, q, 1.0) for line, q in zip(says["back"], spot["costas"])]]
        if "board" in says:
            places.append((says["board"], spot["tabua"], 0.8))
        for (key, _), q, least in places:
            lines = texts[key].split("\n")
            size = min(q["alt"] * 0.86 / len(lines), q["larg"] * 0.9 / (0.62 * max(len(s) for s in lines)))
            assert size * 0.72 >= least, (key, language, round(size * 0.72, 2))


@pytest.mark.parametrize("language", ["pt", "en"])
def test_dog_note_is_clear_of_the_name(mapa, language):
    """A plaquinha do cachorro fica meio atrás do nome: da câmera em que o jogo começa (a da foto do carregamento), o último A de AVENIDA, com a chapa
    dele, tapa a tábua até NAME_EDGE. No tamanho que o TextScaled do Roblox dá à letra de pincel (medido lá: a linha é a altura inteira da fonte), as
    duas linhas que ficam na altura do nome começam depois disso, e nenhuma chega na beirada da direita."""
    font = ImageFont.truetype(os.path.join(BLENDER, "fontes", "PermanentMarker-Regular.ttf"), 1000)
    note = next(p for p in _parts(mapa["ZoneArch1"]) if p.name == "Note")
    g, q = estica.Z(PILLAR) / PILLAR, placas.PAINTED["ArcoBairro"]["plaquinha"]
    at, wide, tall = note.props["CFrame"].p[2] / g, note.props["Size"].x / g, note.props["Size"].y / g
    lines = [font.getlength(s) / sum(font.getmetrics()) for s in _strings()[language]["ARCH1_NOTE"].split("\n")]
    line = min(tall / len(lines), wide / max(lines))
    assert len(lines) == 3 and min(at - w * line / 2 for w in lines[:2]) > NAME_EDGE + 0.2, language
    assert at + max(lines) * line / 2 < q["u"] + q["larg"] / 2 - 0.3, language


# ---------------------------------------------------------------------------------------------------- no mapa

def _parts(m):
    return [p for p in _walk(m) if "Size" in p.props and "CFrame" in p.props]


def test_arches_stand_where_they_always_did(mapa):
    """Uma por zona aberta, no lugar de sempre (o x da âncora), com as mesmas duas Hitboxes nos pilares, logo depois da calçada, e mais nada
    que colida; o modelo e as Hitboxes crescem igual, do desenho (PILLAR) até lá; a âncora leva as peças que se mexem do modelo (Pivot_ e
    Axis_) e o nome em inglês escondido por padrão (a tela de cada um troca)."""
    stats, side = rows(), estica.Z(PILLAR)
    g = side / PILLAR
    assert side > world.WALK1 and set(placas.ARCHES) == set(X)
    for n, a in placas.ARCHES.items():
        m = mapa[f"ZoneArch{n}"]
        at = m.attributes
        assert at["Zone"] == n and at["Model3D"] == a["model"] and at["Alpha_NomeEn"] == 1, n
        kids = {c.name: c for c in m.children}
        assert kids["Anchor"].props["CFrame"].p == pytest.approx((X[n], decor.FLOOR, 0)), n
        solid = [p for p in _parts(m) if p.props.get("CanCollide", True)]
        assert sorted(p.name for p in solid) == ["Hitbox", "Hitbox"], n
        assert at.get("Model3DScale", 1.0) == pytest.approx(1.0 if n in WIDE else g), n
        wide, tall = SOLID.get(n, (3.6, 17.0))
        w, h = wide * g, tall * g + 0.05
        for p in solid:
            s = p.props["Size"]
            assert (s.x, s.y, s.z) == pytest.approx((w, h, w)) and abs(p.props["CFrame"].p[2]) == pytest.approx(side), n
            assert p.props["CFrame"].p[1] == pytest.approx(decor.FLOOR + h / 2), n
        row = stats[a["model"]]
        assert {k[6:] for k in at if k.startswith("Pivot_")} == set(row["spin_axes"]), n
        for label, axis in row["spin_axes"].items():
            v = at[f"Pivot_{label}"]
            assert (v.x, v.y, v.z) == pytest.approx(axis["point"], abs=1e-3), (n, label)


def test_things_only_swing_a_little(mapa):
    """Nada gira sem parar nem voa: só um balanço de poucos graus (Sway, até 14) nas peças que o modelo separou, e na Cidade Neon uma letra que falha
    de leve (Blink com BlinkMode "falha"). Nenhum BillboardGui: o que se lê está pintado na placa."""
    stats = rows()
    for name in [f"ZoneArch{n}" for n in placas.ARCHES] + ["SoonArch"]:
        m = mapa[name]
        at = m.attributes
        assert not {"Spin", "Hover", "Bob"} & set(at), (name, sorted(at))
        sway = dict(piece.split(":") for piece in at["Sway"].split(","))
        assert set(sway) == set(stats[at["Model3D"]]["spin_axes"]) and all(0 < float(v) <= 14 for v in sway.values()), (name, sway)
        assert not [i for i in _walk(m) if i.cls == "BillboardGui"], name
    neon = mapa["ZoneArch4"].attributes
    assert neon["Blink"] == "PiscaPt,PiscaEn" and neon["BlinkMode"] == "falha" and neon["Alpha_PiscaEn"] == 1
    assert "Blink" not in mapa["ZoneArch1"].attributes


def test_names_light_up_at_night(mapa):
    """De noite o nome acende na cor dele, nos dois idiomas (NightGlow, NightSign e NightTone: a tela, NightLights), menos na Cidade Neon, que já é de
    neon; as peças que acendem existem no modelo."""
    stats = rows()
    for name in [f"ZoneArch{n}" for n in placas.ARCHES] + ["SoonArch"]:
        at = mapa[name].attributes
        if name == "ZoneArch4":
            assert "NightGlow" not in at
            continue
        assert at["NightSign"] is True and 0.4 <= at["NightTone"] <= 0.7, name
        assert set(at["NightGlow"].split(",")) == {"NomePt", "NomeEn"} == {"Nome" + k for k in stats[at["Model3D"]]["languages"]}, name


def test_the_flying_card_is_gone():
    """O cartão escuro que voava em cima dos arcos (ZoneInfoSign, um BillboardGui de tamanho fixo na tela: enorme no celular) não existe mais."""
    for folder, _, files in os.walk(os.path.join(AVENIDA, "src")):
        for f in files:
            if f.endswith(".luau"):
                assert "ZoneInfoSign" not in _read(os.path.join(folder, f)), f


def test_nothing_flies_over_the_names():
    """Os carros voadores da Cidade Neon passavam sem parar em cima das entradas 4 e 5: as rotas baixas (até 60 de altura) ficam entre as duas, a 30
    studs ou mais de cada entrada."""
    x0 = world.zone_x0(4)
    low = [[x0 + dx for dx, _ in pts] for y, _, _, pts in neon.SKY_ROUTES if y <= 60]
    assert low
    for xs in low:
        for x in X.values():
            assert min(abs(v - x) for v in xs) >= 30 and len({v > x for v in xs}) == 1, (x, xs)


def test_text_of_the_blocks_leaves_with_them(mapa):
    """O nome em texto é só da reserva em blocos (BlockOnly: o Swaps apaga quando o modelo chega, com as letras 3D); as frases pintadas ficam, na letra
    de pincel do jogo e com a chave do idioma. A frase fica até 0,05 na frente da tábua do modelo."""
    for name in [f"ZoneArch{n}" for n in placas.ARCHES] + ["SoonArch"]:
        m = mapa[name]
        names, phrases = [], []
        for gui in (i for i in _walk(m) if i.cls == "SurfaceGui"):
            (names if gui.attributes.get("BlockOnly") else phrases).append(gui)
        assert names and phrases, name
        for gui in names:
            label = next(i for i in _walk(gui) if i.cls == "TextLabel")
            assert label.attributes["TextKey"] in ("GAME_NAME", "SOON_PORTAL") or label.attributes["TextKey"].startswith("ZONE_"), name
        for gui in phrases:
            label = next(i for i in _walk(gui) if i.cls == "TextLabel")
            assert re.match(r"ARCH\d_|SOON_(NOTE|BOARD)$", label.attributes["TextKey"]) and label.props["Font"].value == placas.FONT_HAND, name


def test_hoarding_closes_the_avenue(mapa):
    """NOVAS ZONAS: um tapume só (SoonPortal > SoonArch) na frente da barreira, sem nada que colida, a menos de 5 studs da face dela."""
    m = mapa["SoonArch"]
    assert m in mapa["SoonPortal"].children and m.attributes["Model3D"] == "ArcoObra" and m.attributes["Alpha_NomeEn"] == 1
    x, _, z = next(c for c in m.children if c.name == "Anchor").props["CFrame"].p
    assert z == 0 and 1 < world.BARRIER_X - 1 - x < 5
    assert not [p.name for p in _parts(m) if p.props.get("CanCollide", True)]


def test_old_seed_is_kept():
    """Os arcos novos têm cor certa e não sorteiam nada; os antigos sorteavam: placas.skip_colors gasta os mesmos sorteios e o resto do mapa sai igual."""
    state = common.RNG.getstate()
    try:
        common.RNG.seed(5)
        for _ in range(7):
            common.vary((10, 20, 30), common.RNG)
        want = common.RNG.random()
        common.RNG.seed(5)
        placas.skip_colors(7)
        assert common.RNG.random() == want
        before = common.RNG.getstate()
        placas.zone_entrance(Inst("Model", "Test"), 3, 0.0)
        assert common.RNG.getstate() == before
    finally:
        common.RNG.setstate(state)
        common.reset()
