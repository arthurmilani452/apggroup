"""Os letreiros gigantes das cinco lojas grandes (builder/letreiros.py, art/blender/Letreiros.py):
  • a tabela LETREIROS bate com o models.json: as peças que se mexem (o "spin_axes"), as lâmpadas de neon e um nome por idioma;
  • no mapa: a âncora no topo do telhado, sem colisão, o inglês escondido pelo servidor, o texto em blocos só de reserva;
  • o nome aparece inteiro para quem corre no meio da rua, dos dois lados e nos dois idiomas (raios nas letras do modelo de verdade);
  • nada chega perto da tirolesa, dos trampolins nem das câmeras das cenas que passam por cima da avenida."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import letreiros  # noqa: E402
import placas as arcos  # noqa: E402
import shops  # noqa: E402
import trampolines  # noqa: E402
import world  # noqa: E402
import zipline  # noqa: E402
from test_blender_models import rows  # noqa: E402

CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")
SHOPS = sorted(letreiros.LETREIROS)
EYE = 7.5  # a altura da câmera do jogo, atrás do boneco


def _label(part):
    return part.split("_")[0]


@pytest.fixture(scope="module")
def placas():
    """{loja: o Model Placa<Loja> que o shops.build_shop faz}"""
    common.reset()
    out = {}
    for shop_id in SHOPS:
        shop = shops.build_shop(shop_id)
        out[shop_id], = [c for c in shop.children if c.name == f"Placa{shop_id}"]
    return out


def _to_world(placa):
    """O frame da âncora no mundo: f(x, y, z do modelo) -> (x, y, z do mundo)."""
    ghost, = [c for c in placa.children if c.name == "Anchor"]
    cf = ghost.props["CFrame"]
    return lambda q: tuple(cf.p[i] + sum(cf.r[3 * i + k] * q[k] for k in range(3)) for i in range(3))


def _world_box(placa, row):
    place = _to_world(placa)
    corners = [place((x, y, z)) for x in (row["min"][0], row["max"][0]) for y in (row["min"][1], row["max"][1]) for z in (row["min"][2], row["max"][2])]
    return [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]


def test_every_shop_front_looks_at_the_road(placas):
    """A pista corre no Z = 0 e a caixa registradora do Blender olha para ela (Shops.dressRegister): só vale enquanto toda loja olhar também.
    A placa em blocos não pode ser o guia: a troca pelo letreiro 3D a apaga antes de o Shops ligar."""
    for shop_id in SHOPS:
        ghost, = [c for c in placas[shop_id].children if c.name == "Anchor"]
        cf = ghost.props["CFrame"]
        look = (-cf.r[2], -cf.r[8])  # o -Z da âncora, em x e z
        assert cf.p[2] * look[1] < 0 and abs(look[1]) > 0.99, (shop_id, cf.p, look)
    code = open(os.path.join(AVENIDA, "src", "ServerScriptService", "Game", "Shops.luau"), encoding="utf-8").read()
    assert 'if register.Position.Z > 0 then -1 else 1' in code and 'FindFirstChild("Sign"' not in code


def test_every_big_shop_has_its_own_sign():
    assert SHOPS == sorted(common.SHOPS)
    stats = rows()
    drawings = set()
    for shop_id in SHOPS:
        row = stats[letreiros.model_name(shop_id)]
        assert row["script"] == "Letreiros.py" and row["pivot"] is True
        assert row["triangles"] <= row["limit"] <= 9000, (shop_id, row["triangles"])
        languages = {lang: n for lang, n in row["languages"].items()}
        assert set(languages) == set(letreiros.LANGUAGES), (shop_id, languages)
        for lang, n in languages.items():  # quem lê num idioma não desenha as letras do outro
            other = sum(languages.values()) - n
            assert row["triangles"] - other <= 7000, (shop_id, lang, row["triangles"] - other)
        drawings.add(tuple(row["size"]))
    assert len(drawings) == 5


def test_table_matches_the_models():
    """Pivot_/Axis_ são o "spin_axes" do models.json; o balanço é leve (até 6 graus) e a pedra gira devagar; as lâmpadas do Blink são de
    neon; cada peça de nome tem as duas malhas (<Rótulo>Pt e <Rótulo>En), com as mesmas cores."""
    stats = rows()
    for shop_id, spec in letreiros.LETREIROS.items():
        row = stats[letreiros.model_name(shop_id)]
        labels = {_label(p) for p in row["parts"]}
        axes = row["spin_axes"]
        assert set(axes) == set(spec["parts"]), shop_id
        for label, (point, axis) in spec["parts"].items():
            assert axes[label]["point"] == pytest.approx(list(point), abs=1e-3), (shop_id, label)
            assert axes[label]["axis"] == pytest.approx(list(axis), abs=1e-6), (shop_id, label)
            assert label in labels, (shop_id, label)
        movers = set()
        for key, most in (("sway", 6), ("spin", 6)):
            if key in spec:
                label, number = spec[key].split(":")
                assert 0 < float(number) <= most, (shop_id, key)
                movers.add(label)
        assert movers == set(spec["parts"]), shop_id
        for label in spec["blink"].split(","):
            assert any(p.startswith(label + "_") and p.endswith("_Neon") for p in row["parts"]), (shop_id, label)
        assert spec["mode"] in ("corre", "falha", "pisca")
        colors = {lang: {p.replace(lang + "_", "_", 1) for p in row["parts"] if _label(p).endswith(lang)} for lang in letreiros.LANGUAGES}
        assert colors["Pt"] == colors["En"], shop_id
        assert {_label(p) for p in colors["Pt"]} == set(spec["names"]), shop_id
        # a cara das letras acende à noite no tom dela (NightLights); a do Eletro Zap, onde é sempre fim de tarde, já traz um fio de
        # neon no meio de cada letra (a letra inteira de neon sumia no brilho da zona)
        faces = [p.endswith("_Neon") for p in row["parts"] if p.startswith("NomePt_")]
        assert faces and not all(faces) and any(faces) != ("tone" in spec), shop_id
        assert ("tone" in spec) != (shop_id == "Eletronicos"), shop_id
        assert 0.4 <= spec.get("tone", 1) <= 1, shop_id


def test_anchor_sits_on_the_roof(placas):
    stats = rows()
    for shop_id, placa in placas.items():
        a = placa.attributes
        spec = letreiros.LETREIROS[shop_id]
        assert a["Model3D"] == letreiros.model_name(shop_id) and "Model3DScale" not in a
        assert a["Sway"] == spec["sway"] and a["Blink"] == spec["blink"] and a["BlinkMode"] == spec["mode"] and a.get("Spin") == spec.get("spin")
        for label in spec["names"]:  # o servidor já esconde o inglês; a tela de quem joga em inglês troca (WorldSigns)
            assert a[f"Alpha_{label}En"] == 1 and f"Alpha_{label}Pt" not in a, (shop_id, label)
        if "tone" in spec:
            assert a["NightGlow"] == "NomePt,NomeEn" and a["NightSign"] is True and a["NightTone"] == spec["tone"]
        guis = [g for board in placa.children for g in board.children if g.cls == "SurfaceGui"]
        assert guis and all(g.attributes.get("BlockOnly") is True for g in guis), shop_id  # o texto em blocos é só a reserva
        assert all(p.props.get("CanCollide") is False for p in placa.children if "Size" in p.props), shop_id
        # em cima do telhado e dentro da largura da loja: não alcança porta, vitrine nem o vizinho
        lo, hi = _world_box(placa, stats[a["Model3D"]])
        cx = shops.center_x(shop_id)
        assert lo[1] >= shops.ROOF_TOP - 1.01, (shop_id, lo)
        assert cx - 44 <= lo[0] and hi[0] <= cx + 44, (shop_id, lo, hi)
        assert min(abs(lo[2]), abs(hi[2])) >= 8, (shop_id, lo, hi)  # e não passa do meio da rua


def _gap(point, box):
    lo, hi = box
    return math.sqrt(sum(max(lo[i] - point[i], 0, point[i] - hi[i]) ** 2 for i in range(3)))


def _along(a, b, step=0.5):
    n = max(1, math.ceil(math.dist(a, b) / step))
    return [tuple(p + (q - p) * i / n for p, q in zip(a, b)) for i in range(n + 1)]


def _flight():
    """O voo da abertura pela avenida (Config.Opening, do letreiro até a porta da joalheria): os pontos da câmera, em ordem. É também o da tela
    de título quando a pessoa aperta JOGAR. Entre um ponto e outro a curva do OpeningRules nunca passa do ponto: a caixa dos dois a contém."""
    text = open(CONFIG, encoding="utf-8").read().split("Config.Opening = {", 1)[1]
    points = []
    for shot in ("letreiro", "saida"):
        block = text.split(f'Id = "{shot}"', 1)[1].split("Camera = {", 1)[1].split("\n\t\t\t},", 1)[0]
        points += [tuple(map(float, p)) for p in re.findall(r"\{ [\d.]+, \{ ([-\d.]+), ([-\d.]+), ([-\d.]+) \}", block)]
    return points


def test_signs_stay_clear_of_the_zip_line_trampolines_and_cameras(placas):
    stats = rows()
    boxes = {shop_id: _world_box(placa, stats[letreiros.model_name(shop_id)]) for shop_id, placa in placas.items()}
    cable = zipline.cable()
    flight = _flight()
    assert len(flight) >= 10 and flight[0][0] < 47 and max(p[0] for p in flight) > 1190, flight
    for shop_id, box in boxes.items():
        assert min(_gap(p, box) for p in _along(cable["start"], cable["end"])) >= 40, shop_id
        # os trampolins ficam a trampolines.MIN_CLEAR das paredes da loja (test_builder), e o letreiro quase não passa delas
        cx, cz, w, d = shops.footprint(shop_id)
        out = max(cx - w / 2 - box[0][0], box[1][0] - cx - w / 2, cz - d / 2 - box[0][2], box[1][2] - cz - d / 2)
        assert trampolines.MIN_CLEAR - out >= 25, (shop_id, out)
        for a, b in zip(flight, flight[1:]):  # a câmera da abertura e do título passa pela avenida, por baixo deles
            assert min(_gap(p, box) for p in _along(a, b, 2)) >= 6, (shop_id, a, b)


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def test_robbery_scenes_stay_under_the_roof():
    """As cenas da loja (Config.Cutscenes.Show, que mostra a loja nova da rua até o caixa, e Heist, a volta em torno do ladrão) ficam mais
    baixas que o telhado, onde o letreiro começa; as do golpe são dentro da sala. Nenhuma linha de câmera passa pelo letreiro."""
    text = open(CONFIG, encoding="utf-8").read()
    up = float(re.search(r"\n\tShow = \{[^\n]*Offset = \{ [-\d.]+, ([-\d.]+), [-\d.]+ \}", text).group(1))
    orbit = float(re.search(r"\n\tHeist = \{[^\n]*Height = ([\d.]+)", text).group(1))
    common.reset()
    for shop_id in SHOPS:
        register, = [p for p in _walk(shops.build_shop(shop_id)) if p.name == "Register"]
        assert register.props["CFrame"].p[1] + up <= shops.ROOF_TOP - 5, shop_id
        assert shops.FLOOR_TOP + 5 + orbit <= shops.ROOF_TOP - 5, shop_id  # (o meio do boneco fica a 3 do chão, e a cena mira 2 acima)


def test_opening_camera_flies_under_the_zone_arches():
    """A câmera da abertura (e a do título, no JOGAR) atravessa a avenida por baixo dos letreiros das zonas: no meio da rua e baixa. O vão deles
    é livre até 11,5 studs no desenho, em qualquer largura da pista (test_entradas.test_road_stays_free), e cresce com o arco."""
    flight = _flight()
    passed = 0
    for n, arch in arcos.ARCHES.items():
        x = world.arch_x(n)
        for a, b in zip(flight, flight[1:]):
            if a[0] <= x <= b[0]:
                passed += 1
                assert max(a[1], b[1]) <= arcos.FLOOR + 11.5 * arch.get("grow", arcos.GROW) - 3, (n, a, b)
                assert max(abs(a[2]), abs(b[2])) <= 4, (n, a, b)
    assert passed == 5  # a joalheria fica na zona 5: o arco da 6 fica depois dela


def test_name_is_whole_from_the_street(placas):
    """Quem corre no meio da rua, com a câmera do jogo, lê o nome inteiro de 100 studs antes até 100 depois da loja: de cada pedaço da cara
    das letras sai um raio até a câmera, e o que tapa é o resto do letreiro (a borda, o bicho, os fios) ou a fachada (o frontão, a palha);
    um traço da letra na frente do outro, visto de lado, não conta."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Fachadas
    import Letreiros
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    def tree(bm, place):
        bm.verts.index_update()
        return BVHTree.FromPolygons([Vector(place(v.co)) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])

    fronts = {m.name: m for m in Fachadas.build()}
    for model in Letreiros.build():
        shop_id = model.name[8:]
        side = shops.SIDE[shop_id]
        place = _to_world(placas[shop_id])
        cx = shops.center_x(shop_id)
        front = -0.9 if "tone" in letreiros.LETREIROS[shop_id] else -0.6  # a cara reta da letra; a de tubo (Eletro Zap) tem a quina para a rua

        def shell(q):  # a fachada: a origem no chão da frente da loja
            return cx + side * q[0], shops.FLOOR_TOP + q[1], side * (shops.EDGE + q[2])

        walls = [tree(g["bm"], shell) for g in fronts[f"Fachada{shop_id}"].groups.values() if "Pivot" not in g["labels"]]
        parts = {model.part_name(g): g["bm"] for g in model.groups.values() if "Pivot" not in g["labels"]}
        for lang in letreiros.LANGUAGES:
            other, = set(letreiros.LANGUAGES) - {lang}
            block = walls + [tree(bm, place) for name, bm in parts.items() if not _label(name).endswith(other) and _label(name) != "Nome" + lang]
            spots = []
            for name, bm in parts.items():
                if _label(name) == "Nome" + lang:
                    for f in bm.faces:
                        a, b, c = [Vector(place(v.co)) for v in f.verts[:3]]
                        if (b - a).cross(c - a).normalized().z * side < front:
                            spots.append((sum((Vector(place(v.co)) for v in f.verts), Vector()) / len(f.verts), f.calc_area()))
            total = sum(area for _, area in spots)
            assert total > 60, (shop_id, lang, total)
            for dx in (-100, -80, -60, -45, -30, 0, 30, 45, 60, 80, 100):
                eye = Vector((cx + dx, EYE, 0))
                seen = 0.0
                for at, area in spots:
                    ray = eye - at
                    start = at + ray.normalized() * 0.15
                    if not any(t.ray_cast(start, ray.normalized(), (eye - start).length)[0] is not None for t in block):
                        seen += area
                assert seen / total >= (0.85 if abs(dx) == 100 else 0.92), (shop_id, lang, dx, round(seen / total, 2))
