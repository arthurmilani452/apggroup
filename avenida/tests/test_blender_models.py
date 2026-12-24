"""Modelos 3D do mapa feitos no Blender (avenida/art/blender): o que o out/models.json diz deles, a peça Pivot do
lowpoly e o models_check (que confere o asset enviado num servidor do Roblox) exigindo o Pivot.

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Vulcao Arvores Carros Rua
Placas)."""
import json
import math
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "builder"))
import small_shops  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
MODELS_JSON = os.path.join(BLENDER, "out", "models.json")
SMOKE = os.path.join(AVENIDA, "tools", "smoke")

# modelos do mapa (escala 1, a árvore s = 1 de hoje): altura em studs e limite de triângulos
MAP_MODELS = {
    "Vulcao": (330, 20000),
    "ArvoreRedonda": (11, 800),  # tronco de 5 e copa de uns 8 de largura: a árvore de hoje tem uns 11 de altura
    "Pinheiro": (11, 800),
    "Coqueiro": (14, 800),
    "Cacto": (6, 800),
}
# largura (o maior lado no chão): o diâmetro da base do vulcão e a copa da árvore redonda
MAP_WIDTHS = {"Vulcao": 620, "ArvoreRedonda": 8}
SLACK = 0.10


# âncoras cujo modelo do Blender ainda não foi enviado (sem linha no models.json): fica o corpo de blocos e as contas por modelo
# (triângulos, caixa) as pulam. A Viatura da polícia (parte C, Task 3) até a Task 7 mandar o modelo; sai da lista quando a linha chegar
def rows():
    with open(MODELS_JSON, encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


# modelos de âncora ainda sem linha no models.json: hoje, os das lojinhas (a lista esvazia sozinha quando eles chegam; o
# test_builder.py conta cada um pelo máximo do contrato)
PENDING_MODELS = frozenset(small_shops.max_triangles()) - set(rows())


def test_map_models_stats():
    stats = rows()
    for name, (height, limit) in MAP_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py)"
        assert row.get("pivot") is True, f"{name}: sem \"pivot\": true"
        assert "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == limit, f"{name}: limite {row['limit']} (esperado {limit})"
        assert row["triangles"] <= limit, f"{name}: {row['triangles']} triângulos (limite {limit})"
        assert abs(row["min"][1]) <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        for axis in (0, 2):
            assert abs(row["center"][axis]) <= 0.05 * row["size"][axis], \
                f"{name}: centro {row['center']} longe da origem (lado {row['size']})"
        assert abs(row["size"][1] - height) <= SLACK * height, f"{name}: altura {row['size'][1]} (esperado {height})"
    for name, width in MAP_WIDTHS.items():
        row = stats[name]
        got = max(row["size"][0], row["size"][2])
        assert abs(got - width) <= SLACK * width, f"{name}: largura {got} (esperado {width})"


# Task 10: montanhas, mesa e morro do horizonte (fora dos muros, sem Hitbox). Na escala 1 têm 100 studs de largura (X:
# a silhueta que o jogador vê; o skyline gira a âncora para isso) e a âncora escala por w / 100. Largura / altura alvo de
# cada um (as MontanhaNeve são as MontanhaPedra com a ponta de neve) e os rótulos que o skyline repinta por âncora
# (Color_<Rótulo>: a cor da zona de cada montanha).
MOUNTAIN_MODELS = {
    "MontanhaPedra1": (1.6, ("RockLow", "Rock", "RockHigh", "Stone")),
    "MontanhaPedra2": (2.2, ("RockLow", "Rock", "RockHigh", "Stone")),
    "MontanhaPedra3": (3.0, ("RockLow", "Rock", "RockHigh", "Stone")),
    "MontanhaNeve1": (1.6, ("RockLow", "Rock", "RockHigh", "Stone", "Snow")),
    "MontanhaNeve2": (2.2, ("RockLow", "Rock", "RockHigh", "Stone", "Snow")),
    "MontanhaNeve3": (3.0, ("RockLow", "Rock", "RockHigh", "Stone", "Snow")),
    "Mesa": (2.0, ("SandLow", "Sand", "SandHigh")),
    "Morro": (2.6, ("GrassLow", "Grass", "GrassHigh", "Bush")),
}
MOUNTAIN_TRIS = 3000
MOUNTAIN_WIDTH = 100


def test_mountain_models_stats():
    stats = rows()
    assert len(MOUNTAIN_MODELS) == 8
    for name, (ratio, labels) in MOUNTAIN_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Montanhas)"
        assert row.get("script") == "Montanhas.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == MOUNTAIN_TRIS, f"{name}: limite {row['limit']} (esperado {MOUNTAIN_TRIS})"
        assert row["triangles"] <= MOUNTAIN_TRIS, f"{name}: {row['triangles']} triângulos (limite {MOUNTAIN_TRIS})"
        assert abs(row["min"][1]) <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        assert abs(row["size"][0] - MOUNTAIN_WIDTH) <= 0.05 * MOUNTAIN_WIDTH, f"{name}: largura {row['size'][0]}"
        assert row["size"][2] <= row["size"][0], f"{name}: fundo {row['size'][2]} maior que a largura"
        for axis in (0, 2):
            assert abs(row["center"][axis]) <= 0.05 * row["size"][axis], f"{name}: centro {row['center']} longe da origem"
        got = row["size"][0] / row["size"][1]
        assert abs(got - ratio) <= 0.08 * ratio, f"{name}: largura/altura {got:.2f} (alvo {ratio})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        have = {p.split("_")[0] for p in painted}
        assert set(labels) <= have, f"{name}: faltam os rótulos {set(labels) - have} (peças {painted})"
        if name.startswith("MontanhaPedra"):
            assert "Snow" not in have, f"{name}: montanha de pedra com neve"
    for k in (1, 2, 3):  # a de neve é a de pedra com a ponta branca: mesma silhueta
        rock, snow = stats[f"MontanhaPedra{k}"], stats[f"MontanhaNeve{k}"]
        for axis in range(3):
            assert abs(rock["size"][axis] - snow["size"][axis]) <= 0.03 * rock["size"][axis], \
                f"MontanhaNeve{k}: tamanho {snow['size']} (MontanhaPedra{k}: {rock['size']})"


def test_mountain_colours_are_the_skyline_shades():
    """O skyline repinta cada faixa com a cor da montanha vezes o fator do rótulo (skyline.MOUNTAIN_SHADES / HILL_SHADES,
    a mesa com as cores dela por MESA_LABELS); as cores do models.json são essas contas para a cor padrão (a cordilheira
    azulada ROCKS[0], o verde do Morro e a pal3 da mesa): o modelo sem âncora e o repintado são o mesmo desenho."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import skyline

    stats = rows()

    def colours(name):
        return {p.split("_")[0]: tuple(int(p.split("_")[1][i:i + 2], 16) for i in (0, 2, 4)) for p in stats[name]["parts"]
                if p != "Pivot"}

    for name in MOUNTAIN_MODELS:
        got = colours(name)
        if name.startswith("Montanha"):
            for label, k in skyline.MOUNTAIN_SHADES.items():
                assert got[label] == skyline._shade(skyline.ROCKS[0], k), (name, label, got[label])
        elif name == "Morro":
            base = got["Grass"]
            for label, k in skyline.HILL_SHADES.items():
                assert got[label] == skyline._shade(base, k), (name, label, got[label])
        else:
            pal3 = [(205, 120, 75), (225, 140, 80), (240, 165, 95)]
            assert [got[label] for label in skyline.MESA_LABELS] == pal3, got


def test_mountain_strips_face_out(monkeypatch):
    """As faixas abertas das montanhas (anéis em volta de cada massa, a borda grossa da neve e o topo da mesa) são montadas
    com a normal para fora; o recalc_face_normals do Model.add não pode virar nenhuma (o Roblox não desenha o verso: uma
    faixa virada vira um buraco)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import bmesh
    import lowpoly as lp
    import Montanhas

    flipped, seen = [], []
    add = lp.Model.add

    def spy(self, label, color, builder, matrix=None, material="", **kw):
        if builder in (Montanhas.shape_rings, Montanhas.shape_fan):
            bm = bmesh.new()
            builder(bm, **kw)
            bm.normal_update()
            before = [f.normal.copy() for f in bm.faces]
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.normal_update()
            n = sum(1 for f, b in zip(bm.faces, before) if f.normal.dot(b) < 0)
            seen.append(self.name)
            if n:
                flipped.append((self.name, label, n, len(bm.faces)))
            bm.free()
        return add(self, label, color, builder, matrix, material, **kw)

    monkeypatch.setattr(lp.Model, "add", spy)
    Montanhas.build()
    assert set(seen) == set(MOUNTAIN_MODELS)
    assert flipped == []


# Task 7: carros, objetos de rua, arcos e placas. Cada um no frame da âncora da versão em blocos de hoje (origem no chão
# embaixo do objeto, giro 0): a caixa (min, max) em studs das peças visíveis da versão em blocos e o limite de
# triângulos. test_street_block_boxes_are_todays_builders confere estas caixas contra os geradores.
#   carros: props.car(s = 1), frente +Z: carroceria 4,4 x 8,6, rodas 0,2 para fora de cada lado, faróis 0,1 à frente
#   PosteRua: decor.street_lamp(side = +1), braço para -Z (side = -1 é o mesmo modelo girado 180)
#   PosteJardim: decor.garden_lamp(h = 7); Banco: decor.bench (o props.street_bench é ele na escala 0,88)
#   ArcoZona1: world.build_main_arch (o arco grande com o nome do jogo); ArcoZona2 a 5: decor.zone_arch(half = 26)
#   Placa<Loja>: a placa do nome e as duas pernas (shops.build_shop) da loja da Task 6, origem no topo do telhado embaixo
#   do centro da placa, girada para olhar a pista (frente -Z); na loja da Task 16c tudo vezes S2 (Model3DScale da âncora)
CAR = ((-2.4, 0.0, -4.4), (2.4, 3.6, 4.4))
SIGN = ((-19.5, 0.078, -0.45), (19.5, 8.633, 0.45))
ARCH = ((-2.0, 0.0, -28.0), (2.0, 23.0, 28.0))
STREET_MODELS = {
    "CarroHatch": (CAR, 2500),
    "CarroSeda": (CAR, 2500),
    "CarroPicape": (CAR, 2500),
    "CarroVelho": (CAR, 2500),
    "PosteRua": (((-0.8, 0.0, -4.2), (0.8, 13.0, 0.8)), 1500),
    "PosteJardim": (((-0.8, 0.0, -0.8), (0.8, 9.5, 0.8)), 1500),
    "Banco": (((-2.5, 0.045, -0.9), (2.5, 3.0, 0.8)), 1500),
    "Lixeira": (((-0.65, -0.05, -0.65), (0.65, 1.65, 0.65)), 1500),
    "Hidrante": (((-0.4, -0.05, -0.45), (0.4, 1.7, 0.45)), 1500),
    "PontoOnibus": (((-5.325, 0.0, -1.7), (4.325, 7.275, 2.1)), 1500),
    "Banca": (((-2.8, 0.0, -2.0), (2.8, 4.1, 2.2)), 1500),
    "ArcoZona1": (((-2.8, -0.05, -28.8), (2.8, 30.7, 28.8)), 1500),
    "ArcoZona2": (ARCH, 1500),
    "ArcoZona3": (ARCH, 1500),
    "ArcoZona4": (ARCH, 1500),
    "ArcoZona5": (ARCH, 1500),
    "PlacaPastelaria": (SIGN, 1500),
    "PlacaQuiosque": (SIGN, 1500),
    "PlacaPosto": (SIGN, 1500),
    "PlacaEletronicos": (SIGN, 1500),
    "PlacaJoalheria": (SIGN, 1500),
}
STREET_SLACK = 0.15  # o tamanho e cada lado da caixa do modelo a até 15% do tamanho da versão em blocos naquele eixo


def test_street_models_stats():
    stats = rows()
    assert len(STREET_MODELS) == 21
    for name, ((lo, hi), limit) in STREET_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Carros Rua Placas)"
        assert row.get("pivot") is True, f"{name}: sem \"pivot\": true"
        assert "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == limit, f"{name}: limite {row['limit']} (esperado {limit})"
        assert row["triangles"] <= limit, f"{name}: {row['triangles']} triângulos (limite {limit})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 2 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        for axis in range(3):
            slack = STREET_SLACK * (hi[axis] - lo[axis])
            assert abs(row["size"][axis] - (hi[axis] - lo[axis])) <= slack + 1e-6, \
                f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (versão em blocos {hi[axis] - lo[axis]:.3f})"
            for got, want, side in ((row["min"][axis], lo[axis], "min"), (row["max"][axis], hi[axis], "max")):
                assert abs(got - want) <= slack + 1e-6, \
                    f"{name}: {side}[{'xyz'[axis]}] = {got} (versão em blocos {want}, folga {slack:.3f})"


def _builder():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import common
    import decor
    import props
    import shops
    import world
    return common, decor, props, shops, world


def _visible_box(parts, origin=(0.0, 0.0, 0.0), turn=False):
    """Caixa (min, max) das peças visíveis (Transparency < 1), no frame de origem `origin` (girado 180 se turn)."""
    lo, hi = [float("inf")] * 3, [float("-inf")] * 3
    for p in parts:
        if "Size" not in p.props or "CFrame" not in p.props or p.props.get("Transparency", 0) >= 1:
            continue
        size, cf = p.props["Size"], p.props["CFrame"]
        half = (size.x / 2, size.y / 2, size.z / 2)
        for a in range(3):
            ext = sum(abs(cf.r[3 * a + k]) * half[k] for k in range(3))
            c = cf.p[a] - origin[a]
            if turn and a != 1:
                c = -c
            lo[a], hi[a] = min(lo[a], c - ext), max(hi[a], c + ext)
    return lo, hi


def _flat(box):
    return [*box[0], *box[1]]


def _walk_inst(inst):
    yield inst
    for child in inst.children:
        yield from _walk_inst(child)


def test_street_block_boxes_are_todays_builders():
    """As caixas de STREET_MODELS são as da versão em blocos que os geradores fazem hoje (se um gerador mudar, o modelo do
    Blender tem de mudar junto). O sorteio e os registros do gerador voltam como estavam."""
    common, decor, props, shops, world = _builder()
    from rbxlx import Inst

    builders = {
        "CarroHatch": lambda m: props.car(m, 0, 0, 0, y0=0, s=1.0),
        "CarroVelho": lambda m: props.car(m, 0, 0, 0, y0=0, s=1.0, rusty=True),
        "PosteRua": lambda m: decor.street_lamp(m, 0, 0, 1, y0=0),
        "PosteJardim": lambda m: decor.garden_lamp(m, 0, 0, y0=0),
        "Banco": lambda m: decor.bench(m, 0, 0, 0, y0=0),
        "Lixeira": lambda m: props.bin_(m, 0, 0, y0=0),
        "Hidrante": lambda m: props.hydrant(m, 0, 0, y0=0),
        "PontoOnibus": lambda m: props.bus_stop(m, 0, 0, 0, y0=0),
        "Banca": lambda m: props.newsstand(m, 0, 0, 0, y0=0),
        "ArcoZona2": lambda m: decor.zone_arch(m, 2, 0, "2", "ZONE_2", (1, 1, 1), (1, 1, 1), (1, 1, 1), (1, 1, 1), y0=0,
                                               half=26.0),
        "ArcoZona4": lambda m: decor.zone_arch(m, 4, 0, "4", "ZONE_4", (1, 1, 1), (1, 1, 1), (1, 1, 1), (1, 1, 1),
                                               neon=(1, 1, 1), y0=0, half=26.0),
    }
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        for name, build in builders.items():
            parent = Inst("Model", "Test")
            build(parent)
            lo, hi = _visible_box(list(_walk_inst(parent)))
            assert _flat((lo, hi)) == pytest.approx(_flat(STREET_MODELS[name][0]), abs=0.002), name
        arch = Inst("Model", "Test")
        world.build_main_arch(arch)
        lo, hi = _visible_box(list(_walk_inst(arch)), origin=(world.X0 + 2, decor.FLOOR, 0))
        assert _flat((lo, hi)) == pytest.approx(_flat(STREET_MODELS["ArcoZona1"][0]), abs=0.002)
        roof_top = shops.FLOOR_TOP + (shops.H0 + 1) * shops.SY
        for shop_id, side in shops.SIDE.items():
            shop = shops.build_shop(shop_id)
            parts = [p for p in _walk_inst(shop) if p.name == "Sign" or p.name.startswith("SignLeg")]
            assert len(parts) == 3, shop_id
            sign_z = next(p for p in parts if p.name == "Sign").props["CFrame"].p[2]
            lo, hi = _visible_box(parts, origin=(shops.center_x(shop_id), roof_top, sign_z), turn=side < 0)
            # Task 16c: a placa em blocos é a da Task 6 inteira vezes S2 (a âncora tem Model3DScale = S2)
            want = [v * shops.S2[shop_id] for v in _flat(STREET_MODELS["Placa" + shop_id][0])]
            assert _flat((lo, hi)) == pytest.approx(want, abs=0.002), shop_id
            roof = next(p for p in _walk_inst(shop) if p.name == "Roof")
            assert roof.props["CFrame"].p[1] + roof.props["Size"].y / 2 == pytest.approx(roof_top, abs=1e-6), shop_id
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


# Onde o jogo escreve: o SurfaceGui fica na peça em blocos (que o Swaps deixa transparente), então a face do modelo
# embaixo do texto fica 0,1 atrás da face da peça em blocos e nada do modelo fica na frente do texto.
# (eixo da normal, face em blocos, para dentro +1/-1, faixa no outro eixo do chão, faixa em y, quanto atrás)
TEXT_FACES = {
    **{f"Placa{shop}": [("z", -0.45, 1, (-19.5, 19.5), (0.856, 8.633), 0.1)]
       for shop in ("Pastelaria", "Quiosque", "Posto", "Eletronicos", "Joalheria")},
    # o nome da zona, dos dois lados da placa (26 x 5,2 x 0,8, olhando -X e +X)
    **{f"ArcoZona{n}": [("x", -0.4, 1, (-13, 13), (17.8, 23.0), 0.1), ("x", 0.4, -1, (-13, 13), (17.8, 23.0), 0.1)]
       for n in range(2, 6)},
    # o nome do jogo (56 x 8 x 1,6) e a placa da zona 1 pendurada embaixo (22 x 4,4 x 0,8), dos dois lados
    "ArcoZona1": [("x", -0.8, 1, (-28, 28), (22.4, 30.4), 0.1), ("x", 0.8, -1, (-28, 28), (22.4, 30.4), 0.1),
                  ("x", -0.4, 1, (-11, 11), (13.4, 17.8), 0.1), ("x", 0.4, -1, (-11, 11), (13.4, 17.8), 0.1)],
    # BANCA na frente da banca (4,6 x 0,8 x 0,12)
    "Banca": [("z", -1.36, 1, (-2.3, 2.3), (2.95, 3.75), 0.1)],
    # PONTO dos dois lados (1,7 x 1,2 x 0,12, olhando -X e +X): a placa em blocos é fina demais para 0,1 dos dois lados;
    # a do modelo é uma tábua de 0,02 no meio (0,05 atrás de cada face)
    "PontoOnibus": [("x", -5.26, 1, (-1.45, 0.25), (5.7, 6.9), 0.05), ("x", -5.14, -1, (-1.45, 0.25), (5.7, 6.9), 0.05)],
    # GASOLINA no totem do posto (Task 13): a placa em blocos de 12 x 4,4 x 0,1 com a face em z = -0,6 (o texto é vermelho
    # sem fundo: o painel creme do modelo fica atrás dele)
    "TotemPosto": [("z", -0.6, 1, (-6.0, 6.0), (23.2, 27.6), 0.1)],
}


def _built_models(scripts):
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import importlib

    out = {}
    for script in scripts:
        for model in importlib.import_module(script).build():
            out[model.name] = model
    return out


def test_sign_text_faces_sit_behind_the_block_faces():
    """Raios de fora para dentro numa grade sobre cada área de texto: o primeiro que o raio acerta no modelo é a face dele,
    a 0,1 (0,05 no PONTO) atrás da face da peça em blocos, em toda a área (nem buraco, nem nada na frente do texto)."""
    models = _built_models(["Placas", "Rua", "Marcos"])
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    for name, faces in TEXT_FACES.items():
        trees = [BVHTree.FromBMesh(g["bm"]) for k, g in models[name].groups.items() if k[0] != "Pivot"]
        for axis, face, inward, (u0, u1), (v0, v1), depth in faces:
            n = 0 if axis == "x" else 2
            other = 2 if axis == "x" else 0
            for i in range(9):
                for j in range(5):
                    p = [0.0, 0.0, 0.0]
                    p[other] = u0 + 0.25 + (u1 - u0 - 0.5) * i / 8
                    p[1] = v0 + 0.25 + (v1 - v0 - 0.5) * j / 4
                    p[n] = face - inward * 1.0
                    d = [0.0, 0.0, 0.0]
                    d[n] = float(inward)
                    hits = [h[0][n] for h in (t.ray_cast(Vector(p), Vector(d), 3.0) for t in trees) if h[0] is not None]
                    assert hits, f"{name}: sem face do modelo atrás do texto em {p}"
                    first = min(hits) if inward > 0 else max(hits)
                    assert abs(first - (face + inward * depth)) <= 0.01, \
                        f"{name}: face em {axis} = {first:.3f} sob o texto em {p} (esperado {face + inward * depth:.3f})"


def test_volcano_has_neon_lava_and_trees_have_color_parts():
    stats = rows()
    assert any(p.endswith("_Neon") for p in stats["Vulcao"]["parts"]), "lava do vulcão em Neon"
    for name in MAP_MODELS:
        painted = [p for p in stats[name]["parts"] if p != "Pivot"]
        assert len(painted) >= 2, f"{name}: pelo menos duas cores"
        assert all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: nomes <Rótulo>_<RRGGBB>[_<Material>]"


def test_model_pivot_part_and_flag():
    """Model.pivot() põe a peça Pivot (cubo de 0,1, nome exato) na origem e o stats() marca "pivot": true."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    # Task 18: o interior de loja dobra (12.000)
    for const, value in (("TREE_TRIS", 800), ("STREET_TRIS", 1500), ("CAR_TRIS", 2500), ("INTERIOR_TRIS", 12000),
                         ("VOLCANO_TRIS", 20000), ("ITEM_TRIS", 1200)):
        assert getattr(lp, const) == value, const
    m = lp.Model("Teste", limit=lp.TREE_TRIS)
    m.box("Body", lp.rgb(255, 0, 0), (2, 2, 2), pos=(0, 1, 0))
    assert "pivot" not in m.stats()
    m.pivot()
    stats = m.stats()
    assert stats["pivot"] is True
    assert stats["parts"] == ["Body_FF0000", "Pivot"]
    assert stats["min"][1] == -0.05 and stats["max"][1] == 2.0
    assert stats["triangles"] == 24


def test_rounded_slab_and_loop_shapes():
    """lowpoly: rounded_outline arredonda os cantos sem sair do contorno; shape_slab extruda com a borda redonda sem
    mudar a caixa; shape_loop é um tubo fechado (achatado na normal) em volta do laço."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    pts = lp.rounded_outline([(-2, -1), (2, -1), (2, 1), (-2, 1)], [0.5, 0.5, 0, 0.5], steps=3)
    assert len(pts) == 4 + 3 * 3  # um ponto no canto vivo, quatro em cada arco
    assert all(-2 - 1e-6 <= u <= 2 + 1e-6 and -1 - 1e-6 <= v <= 1 + 1e-6 for u, v in pts)
    assert (2, 1) in [(round(u, 6), round(v, 6)) for u, v in pts]  # o canto de raio 0 fica vivo
    assert min(math.hypot(u + 2, v + 1) for u, v in pts) > 0.2  # o canto arredondado foi cortado
    m = lp.Model("Teste", limit=lp.STREET_TRIS)
    m.slab("Body", lp.rgb(255, 0, 0), pts, 3.0, pos=(0, 1, 0), bevel=0.3, segments=2)  # pontos (z, y), espessura em X
    stats = m.stats()
    assert stats["min"] == pytest.approx([-1.5, 0, -2], abs=1e-3) and stats["max"] == pytest.approx([1.5, 2, 2], abs=1e-3)
    body = next(g["bm"] for g in m.groups.values() if g["label"] == "Body")
    assert len({round(v.co.x, 4) for v in body.verts}) > 2  # a borda arredondada põe vértices entre as duas faces
    # arco de roda com só 0,15 em cima: a borda de 0,3 engole o pedaço fino e a face cruzaria a si mesma (triângulos
    # para fora, listras escuras no jogo); com 0,8 em cima passa
    arch = [(math.cos(math.pi * (1 - k / 8)), math.sin(math.pi * (1 - k / 8))) for k in range(9)]
    with pytest.raises(ValueError):
        m.slab("Body", lp.rgb(255, 0, 0), [(-2, 0), *arch, (2, 0), (2, 1.15), (-2, 1.15)], 1.0, bevel=0.3)
    m.slab("Body", lp.rgb(255, 0, 0), [(-2, 0), *arch, (2, 0), (2, 1.8), (-2, 1.8)], 1.0, bevel=0.3)
    ring = [(0, v, u) for u, v in lp.rounded_outline([(-3, 5), (3, 5), (3, 9), (-3, 9)], 1.0, steps=3)]
    m = lp.Model("Teste", limit=lp.STREET_TRIS)
    m.loop("Rim", lp.rgb(0, 0, 255), ring, 0.25, depth_radius=0.5, normal=(1, 0, 0), segments=8)
    stats = m.stats()
    assert stats["min"][0] == pytest.approx(-0.5, abs=1e-3) and stats["max"][0] == pytest.approx(0.5, abs=1e-3)
    assert stats["min"][2] < -3.2 and stats["max"][1] > 9.2  # o tubo passa por fora do laço
    rim = next(g["bm"] for g in m.groups.values() if g["label"] == "Rim")
    assert len(rim.faces) == len(ring) * 8 and all(e.is_manifold for e in rim.edges)  # fechado, sem pontas


def _imported_centers(path):
    """Centro (coordenadas do Blender, já sem a escala do FBX) de cada malha de um FBX reimportado."""
    import bpy
    from mathutils import Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    out = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            out[o.name] = sum(pts, Vector()) / 8
    return out


def test_every_fbx_is_turned_for_the_roblox_importer(tmp_path):
    """O importador do Roblox gira todo FBX 180 graus no eixo vertical (o models_check mediu no servidor: a porta do
    Cofre, desenhada no +Z, chega no -Z). Todo FBX sai girado ao contrário, com ou sem Pivot, para chegar como foi
    desenhado. A prévia renderizada não gira."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    def model(name, pivot):
        m = lp.Model(name, limit=lp.TREE_TRIS)
        m.box("Front", lp.rgb(255, 0, 0), (1, 1, 1), pos=(3, 1, -2))  # no +X e na frente (-Z do Roblox)
        m.box("Base", lp.rgb(0, 0, 255), (0.5, 0.5, 0.5), pos=(0, 0.25, 0))
        if pivot:
            m.pivot()
        m.build_files(out_dir=str(tmp_path), render=False)
        return _imported_centers(str(tmp_path / f"{name}.fbx"))

    # import padrão do Blender: x do FBX -> x, -z do FBX -> y (o FBX guarda as coordenadas do Roblox)
    for name, pivot in (("SemPivot", False), ("ComPivot", True)):
        got = model(name, pivot)
        front, base = got["Front_FF0000"], got["Base_0000FF"]
        assert front.x - base.x < 0 and front.y - base.y < 0, f"{name}: o FBX sai girado 180 graus no eixo vertical"
    assert abs(got["Pivot"].length) < 1e-3, "a Pivot continua na origem"


def test_part_centers_match_the_parts():
    """models.json: "part_centers" tem uma entrada por MeshPart exportada, com o centro (espaço do Roblox, como
    desenhado) da caixa da peça."""
    for name, row in rows().items():
        centers = row.get("part_centers")
        assert centers, f"{name}: sem part_centers (rode o build_all.py)"
        assert sorted(centers) == sorted(row["parts"]), f"{name}: part_centers não bate com as peças"
        for part, c in centers.items():
            assert len(c) == 3
            for axis in range(3):
                assert row["min"][axis] - 0.01 <= c[axis] <= row["max"][axis] + 0.01, f"{name}/{part}: fora da caixa"


def test_part_centers_computed_by_model():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp

    m = lp.Model("Teste", limit=lp.TREE_TRIS)
    m.box("Body", lp.rgb(255, 0, 0), (2, 2, 2), pos=(3, 1, -2))
    m.box("Top", lp.rgb(0, 0, 255), (1, 1, 1), pos=(0, 5, 4))
    centers = m.stats()["part_centers"]
    assert centers["Body_FF0000"] == pytest.approx([3, 1, -2], abs=1e-3)
    assert centers["Top_0000FF"] == pytest.approx([0, 5, 4], abs=1e-3)


def _models_check():
    sys.path.insert(0, SMOKE)
    import models_check
    return models_check


def _fake_out(raw):
    return {"init": {"ok": True, "err": False}, "raw": raw, "prepared": {}, "weapons": {}, "logs": []}


def test_models_check_wants_pivot_in_raw_asset(monkeypatch, capsys):
    mc = _models_check()
    fake = [{"name": "Vulcao", "size": [620, 330, 620], "center": [10, 165, -4], "pivot": True},
            {"name": "Cofre", "size": [3.2, 3, 2.4], "center": [0, 0, 0]}]
    monkeypatch.setattr(mc, "blender_rows", lambda: fake)
    monkeypatch.setattr(mc, "weapon_lengths", dict)
    # o centro da caixa no frame da Pivot (o que o Swaps vê) tem de ser o center do Blender
    good = {"Vulcao": {"size": [620, 330, 620], "rot": [0, 0, 0], "pivot": True, "centerInPivot": [10, 165, -4]},
            "Cofre": {"size": [3.2, 3, 2.4], "rot": [0, 0, 0], "pivot": False}}
    assert mc.check(_fake_out(good)) == 0
    bad = {**good, "Vulcao": {**good["Vulcao"], "pivot": False, "centerInPivot": None}}
    assert mc.check(_fake_out(bad)) == 1
    assert "FALHA Vulcao: peça Pivot" in capsys.readouterr().out
    # girado 180 graus no eixo vertical (o importador do Roblox gira o FBX): falha, mesmo com a caixa do mesmo tamanho
    turned = {**good, "Vulcao": {**good["Vulcao"], "centerInPivot": [-10, 165, 4]}}
    assert mc.check(_fake_out(turned)) == 1
    assert "FALHA Vulcao: peça Pivot" in capsys.readouterr().out
    # modelo de mapa do models.json sem ID no Config.Models (não chegou ao servidor): falha
    missing = {"Cofre": good["Cofre"]}
    assert mc.check(_fake_out(missing)) == 1
    assert "FALHA Vulcao: sem ID" in capsys.readouterr().out


def test_models_check_script_compiles_and_skips_pivot_paint(tmp_path):
    """O script do models_check mede o Pivot no asset cru e não cobra cor da peça Pivot (o Swaps apaga ela)."""
    mc = _models_check()
    script = mc.build_script()
    assert 'local pivot = inner:FindFirstChild("Pivot", true)' in script
    assert "pivot.CFrame:PointToObjectSpace(box.Position)" in script
    assert 'd.Name ~= "Pivot"' in script
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


def test_models_check_wants_part_centers_in_raw_asset(monkeypatch, capsys):
    """Todo modelo com part_centers: no asset cru, o vetor de cada peça até a primeira bate com o models.json. Um giro
    de 180 graus no eixo vertical (x e z de sinal trocado) falha, mesmo sem Pivot."""
    mc = _models_check()
    fake = [{"name": "Cofre", "size": [3.2, 3, 2.4], "center": [0, 0, 0],
             "part_centers": {"Corpo_AAAAAA": [0, 1.5, 0], "Porta_BBBBBB": [0.5, 1.5, 1.2], "Roda_CCCCCC": [-1, 0.2, 0.8]}}]
    monkeypatch.setattr(mc, "blender_rows", lambda: fake)
    monkeypatch.setattr(mc, "weapon_lengths", dict)

    def raw(shift, sx, sz):
        # o asset cru: as peças como o Roblox as põe (qualquer origem), com x e z multiplicados por sx e sz
        parts = {n: [shift[0] + sx * c[0], shift[1] + c[1], shift[2] + sz * c[2]]
                 for n, c in fake[0]["part_centers"].items()}
        return {"Cofre": {"size": [3.2, 3, 2.4], "rot": [0, 0, 0], "pivot": False, "partCenters": parts}}

    assert mc.check(_fake_out(raw((7, 2, -3), 1, 1))) == 0  # a origem do asset não importa, só os vetores
    assert mc.check(_fake_out(raw((7, 2, -3), -1, -1))) == 1
    assert "FALHA Cofre: centros das peças" in capsys.readouterr().out
    # a tolerância é 2% do maior lado + 0,02: 0,05 de erro passa, 0,2 falha
    near = raw((0, 0, 0), 1, 1)
    near["Cofre"]["partCenters"]["Porta_BBBBBB"][0] += 0.05
    assert mc.check(_fake_out(near)) == 0
    near["Cofre"]["partCenters"]["Porta_BBBBBB"][0] += 0.15
    assert mc.check(_fake_out(near)) == 1
    capsys.readouterr()
    # asset cru sem as peças medidas: falha
    missing = raw((0, 0, 0), 1, 1)
    del missing["Cofre"]["partCenters"]
    assert mc.check(_fake_out(missing)) == 1
    assert "FALHA Cofre: centros das peças" in capsys.readouterr().out


def test_models_check_script_measures_part_centers():
    script = _models_check().build_script()
    assert "partCenters" in script


# Task 11: casas e prédios dos biomas (art/blender/Casas.py), no frame da âncora da versão em blocos: chão em y = 0, corpo
# centrado em x = z = 0, frente para -Z. As medidas na escala 1 ficam em builder/buildings.py (MODELS[nome]["body"] = W, H,
# D, a caixa das paredes que a Hitbox cobre); a âncora escala pela altura. Limite de triângulos: 4.000 por casa, 6.000 por
# prédio. Os rótulos que a âncora repinta (Color_<Rótulo>): Parede e Telhado em todos, Faixa (o neon) nos prédios de neon e
# nas torres escuras do horizonte; Janela é o vidro (a Task 17, dia e noite, acende as janelas por esse rótulo).
BUILDING_MODELS = {
    "CasinhaBairro1": (4000, ("Parede", "Telhado", "Porta", "Janela")),
    "CasinhaBairro2": (4000, ("Parede", "Telhado", "Porta", "Janela")),
    "CasinhaBairro3": (4000, ("Parede", "Telhado", "Porta", "Janela")),
    "Mansao": (4000, ("Parede", "Telhado", "Janela")),
    "PredioNeon1": (6000, ("Parede", "Telhado", "Faixa", "Janela")),
    "PredioNeon2": (6000, ("Parede", "Telhado", "Faixa", "Janela")),
    "PredioFinanceiro1": (6000, ("Parede", "Telhado", "Janela")),
    "PredioFinanceiro2": (6000, ("Parede", "Telhado", "Janela")),
    "TorreHorizonte": (6000, ("Parede", "Telhado", "Faixa", "Janela")),
}


def _buildings():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import buildings
    return buildings


def test_building_models_stats():
    buildings = _buildings()
    stats = rows()
    assert set(BUILDING_MODELS) == set(buildings.MODELS)
    for name, (limit, labels) in BUILDING_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Casas)"
        assert row.get("script") == "Casas.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == limit, f"{name}: limite {row['limit']} (esperado {limit})"
        assert row["triangles"] <= limit, f"{name}: {row['triangles']} triângulos (limite {limit})"
        assert -0.1 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        W, H, D = buildings.MODELS[name]["body"]
        # a caixa do modelo contém o corpo; beirais, alpendre e pórtico passam um pouco, o centro fica no meio em x
        assert row["min"][0] <= -W / 2 + 0.05 and row["max"][0] >= W / 2 - 0.05, f"{name}: largura {row['size'][0]} (corpo {W})"
        assert row["min"][2] <= -D / 2 + 0.05 and row["max"][2] >= D / 2 - 0.05, f"{name}: fundo {row['size'][2]} (corpo {D})"
        assert row["max"][1] >= H, f"{name}: altura {row['max'][1]} (corpo {H})"
        assert abs(row["center"][0]) <= 0.05 * row["size"][0], f"{name}: centro {row['center']} fora do meio"
        wide = 2 * max(abs(b[0]) + b[3] / 2 for b in buildings.solid_boxes(name))  # as alas da mansão
        assert row["size"][0] <= max(W, wide) * 1.25, f"{name}: largura {row['size'][0]} (corpo {W})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        have = [p.split("_")[0] for p in painted]
        assert set(labels) <= set(have), f"{name}: faltam os rótulos {set(labels) - set(have)} (peças {painted})"
        for label in ("Parede", "Telhado", "Faixa", "Porta"):  # um rótulo repintado é uma peça só (uma cor)
            assert have.count(label) <= 1, f"{name}: {label} em mais de uma peça {painted}"


def test_building_walls_inside_their_hitboxes():
    """As paredes (Parede) de cada modelo, na altura de quem anda (até 6 studs), ficam dentro das caixas que colidem
    (buildings.solid_boxes, a Hitbox) com até 0,5 stud de folga em x e z, e chegam até as faces do corpo (a Hitbox não fica
    maior que a casa que se vê). Mais alto (o oitão do alpendre) pode passar."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Casas

    buildings = _buildings()
    built = {m.name: m for m in Casas.build()}
    assert set(built) == set(BUILDING_MODELS)
    for name, m in built.items():
        boxes = buildings.solid_boxes(name)
        cos = [v.co for g in m.groups.values() if g["label"] == "Parede" for v in g["bm"].verts]
        assert cos, name
        out = []
        for c in cos:
            if c.y <= 6.0 and not any(abs(c.x - b[0]) <= b[3] / 2 + 0.5 and abs(c.z - b[2]) <= (b[3] if b[6] else b[5]) / 2 + 0.5 for b in boxes):
                out.append((round(c.x, 2), round(c.y, 2), round(c.z, 2)))
        assert out == [], (name, len(out), out[:5])
        W, H, D = buildings.MODELS[name]["body"]
        body = [c for c in cos if abs(c.x) <= W / 2 + 0.5 and abs(c.z) <= D / 2 + 0.5 and c.y <= H]
        xs, zs = [c.x for c in body], [c.z for c in body]
        assert min(xs) <= -W / 2 + 0.5 and max(xs) >= W / 2 - 0.5, (name, min(xs), max(xs), W)
        assert min(zs) <= -D / 2 + 0.5 and max(zs) >= D / 2 - 0.5, (name, min(zs), max(zs), D)


def _inside_poly(x, z, poly):
    c = False
    for i in range(len(poly)):
        (x1, z1), (x2, z2) = poly[i - 1], poly[i]
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
            c = not c
    return c


def test_mesa_hitboxes_inside_the_rock(monkeypatch):
    """R-A13: as Hitboxes da Mesa dentro dos muros (buildings.MESA_SOLIDS, escala 1) ficam dentro do paredão do desenho: em
    cada anel do contorno (Montanhas.MESA_PROFILE e SPIRE_PROFILE, depois do acerto para 100 de largura) na altura da caixa,
    a borda da caixa fica dentro do anel. E pegam o grosso da mesa: a área das caixas de baixo é pelo menos metade da do anel
    do pé do paredão."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Montanhas

    buildings = _buildings()
    rec = {}
    orig = Montanhas.normalize_width

    def spy(m):
        xs = [v.co.x for g in m.groups.values() for v in g["bm"].verts]
        zs = [v.co.z for g in m.groups.values() for v in g["bm"].verts]
        rec.update(k=Montanhas.WIDTH / (max(xs) - min(xs)), cx=(max(xs) + min(xs)) / 2, cz=(max(zs) + min(zs)) / 2)
        orig(m)

    monkeypatch.setattr(Montanhas, "normalize_width", spy)
    Montanhas.mesa()
    k, cx0, cz0 = rec["k"], rec["cx"], rec["cz"]
    height = Montanhas.WIDTH / 2.0

    def rings(outline, bx, bz, h, profile, drift=(0.0, 0.0)):
        out = []
        for _, rs in profile:
            for r in rs:
                y, f, grooved = r[0], r[1], r[2]
                dx, dz = drift if y > 0.56 else (0.0, 0.0)
                poly = [((bx + dx + rr * f * (g if grooved else 1.0) * math.cos(t) - cx0) * k,
                         (bz + dz - rr * f * (g if grooved else 1.0) * math.sin(t) - cz0) * k) for t, rr, g in outline]
                out.append((y * h, poly))
        return out

    # os mesmos números do Montanhas.mesa()
    main = rings(Montanhas.mesa_outline(20, 42, 37, 61), -9.0, 0.0, height, Montanhas.MESA_PROFILE, drift=(2.5, -1.5))
    spire = rings(Montanhas.mesa_outline(10, 10, 9, 64, bumps=0.5, power=2.4), 39.0, 7.0, height * 0.7, Montanhas.SPIRE_PROFILE)
    for cx, cy, cz, sx, sy, sz, _ in buildings.MESA_SOLIDS:
        y0, y1 = cy - sy / 2, cy + sy / 2
        rs = spire if cx > 30 else main
        near = [p for y, p in rs if y0 - 1e-6 <= y <= y1 + 1e-6 and y >= 0.1 * height]  # o cascalho do pé fica de fora
        assert near, (cx, cy, cz)
        for poly in near:
            for a in range(-4, 5):
                for b in (-1, 1):
                    for px, pz in ((cx + sx / 2 * a / 4, cz + sz / 2 * b), (cx + sx / 2 * b, cz + sz / 2 * a / 4)):
                        assert _inside_poly(px, pz, poly), ((cx, cy, cz, sx, sy, sz), (round(px, 2), round(pz, 2)))
    foot = next(p for y, p in main if y >= 0.24 * height)
    area = abs(sum(x1 * z2 - x2 * z1 for (x1, z1), (x2, z2) in zip(foot, foot[1:] + foot[:1]))) / 2
    low = [b for b in buildings.MESA_SOLIDS if b[1] - b[4] / 2 < 1 and b[0] < 30]
    wide, deep = low[0], low[1]
    covered = wide[3] * wide[5] + deep[3] * deep[5] - min(wide[3], deep[3]) * min(wide[5], deep[5])
    assert covered >= 0.5 * area, (covered, area)


# Task 12: barcos e píer da Praia (art/blender/Barcos.py; as medidas em builder/boats.py). Cada barco com a Pivot no nível
# da água (y = 0: a quilha abaixo, a borda acima), proa para +Z local (como o props.boat), até 2.500 triângulos; o casco
# (boats.BOATS[...]["hull"]) é a Hitbox. Por modelo: uma peça que fica na proa (+Z) e uma na popa (-Z), a prova de que a
# proa olha +Z. Pier: píer de madeira de 4 x 24 com estacas, Pivot no chão (no meio do tabuado), o mar no +Z.
BOAT_MODELS = {
    "Lancha": ("Parabrisa", "Motor"),
    "Veleiro": ("Bujarrona", "Retranca"),
    "BarcoPesca": ("Mastro", "Rede"),
    "Caiaque": ("Elastico", "Assento"),
    "BoiaPato": ("Bico", "Asa"),
}
BOAT_TRIS = 2500


def _boats():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import boats
    return boats


def test_boat_models_stats():
    boats = _boats()
    stats = rows()
    assert set(BOAT_MODELS) == set(boats.BOATS)
    for name in (*BOAT_MODELS, "Pier"):
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Barcos)"
        assert row.get("script") == "Barcos.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == BOAT_TRIS, f"{name}: limite {row['limit']} (esperado {BOAT_TRIS})"
        assert row["triangles"] <= BOAT_TRIS, f"{name}: {row['triangles']} triângulos (limite {BOAT_TRIS})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 4 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
    for name, (front, back) in BOAT_MODELS.items():
        row = stats[name]
        W, z0, z1, keel, deck = boats.BOATS[name]["hull"]
        # Pivot no nível da água: a quilha afunda e o convés sai da água
        assert keel < -0.2 and deck > 0.3, (name, keel, deck)
        assert row["min"][1] <= keel + 0.05, f"{name}: fundo em y = {row['min'][1]} (quilha {keel})"
        assert row["max"][1] >= deck, f"{name}: topo em y = {row['max'][1]} (convés {deck})"
        # a caixa do casco (a Hitbox) cabe na do modelo, centrada em x
        assert row["min"][0] <= -W / 2 + 0.05 and row["max"][0] >= W / 2 - 0.05, f"{name}: largura {row['size'][0]} (casco {W})"
        assert row["min"][2] <= z0 + 0.05 and row["max"][2] >= z1 - 0.05, f"{name}: comprimento {row['min'][2]}..{row['max'][2]}"
        assert abs(row["center"][0]) <= 0.05 * row["size"][0], f"{name}: centro {row['center']} fora do meio"
        # proa para +Z: a peça da proa na frente, a da popa atrás
        have = {p.split("_")[0]: c for p, c in row["part_centers"].items()}
        assert front in have and have[front][2] > 0.3, f"{name}: {front} em {have.get(front)} (tem de ficar na proa, +Z)"
        assert back in have and have[back][2] < -0.3, f"{name}: {back} em {have.get(back)} (tem de ficar na popa, -Z)"
        labels = [p.split("_")[0] for p in row["parts"] if p != "Pivot"]
        if boats.BOATS[name]["casco"]:  # a âncora repinta o casco: uma peça só com o rótulo Casco
            assert labels.count("Casco") == 1, f"{name}: Casco em {labels.count('Casco')} peças ({labels})"
    pier = stats["Pier"]
    p = boats.PIER
    assert abs(pier["size"][2] - p["length"]) <= 1.0, f"Pier: comprimento {pier['size'][2]} (tabuado {p['length']})"
    assert p["width"] <= pier["size"][0] <= p["width"] + 1.5, f"Pier: largura {pier['size'][0]} (tabuado {p['width']})"
    assert pier["min"][1] <= -4.5, f"Pier: as estacas descem só até {pier['min'][1]} (o fundo do mar fica a uns -4)"
    for label in ("Tabua", "Estaca", "Corda"):
        assert any(q.split("_")[0] == label for q in pier["parts"]), f"Pier: sem {label} ({pier['parts']})"


def _islands(bm):
    """Ilhas de faces ligadas por arestas de uma malha (cada forma de um grupo de cor)."""
    seen, out = set(), []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, island = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        out.append(island)
    return out


def test_boat_shells_closed_and_facing_out():
    """Toda forma dos barcos e do píer é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox
    não desenha o verso, e uma face virada vira um buraco no casco."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Barcos

    bad = []
    for m in Barcos.build():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                edges = {e for f in island for e in f.edges}
                if any(len(e.link_faces) != 2 for e in edges):
                    bad.append((m.name, g["label"], "aberta", len(island)))
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((m.name, g["label"], "virada", round(vol, 4)))
    assert bad == [], bad[:10]


def test_every_model_shell_faces_out():
    """Em TODO modelo do build_all.SCRIPTS cada peça fechada (ilha de malha fechada) tem volume com sinal positivo (as
    faces para fora): o Roblox só desenha a frente da face, então uma bolinha virada do avesso aparece oca ou some."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import importlib

    import build_all

    bad = []
    for script in build_all.SCRIPTS:
        built = importlib.import_module(script).build()
        for m in built if isinstance(built, list) else [built]:
            for g in m.groups.values():
                bm = g["bm"]
                bm.faces.ensure_lookup_table()
                bm.faces.index_update()
                for island in _islands(bm):
                    edges = {e for f in island for e in f.edges}
                    if any(len(e.link_faces) != 2 for e in edges):
                        continue  # ilha aberta (lâmina, tampa): sem volume
                    vol = 0.0
                    for f in island:
                        vs = [v.co for v in f.verts]
                        for k in range(1, len(vs) - 1):
                            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                    if vol <= 0:
                        bad.append((m.name, g["label"], round(vol, 4)))
    assert bad == [], f"{len(bad)} peças viradas do avesso: {bad}"


def test_boat_hulls_fit_their_hitboxes():
    """O casco desenhado (Casco; o corpo da boia de pato: Corpo) até a altura do convés fica dentro da caixa do casco
    (boats.hull_box, a Hitbox) com 0,3 de folga e chega nas faces dela (a Hitbox não fica maior que o barco que se vê); o
    tabuado do píer (Tabua) é o retângulo de 4 x 24 com o topo em PIER["top"], e as estacas descem até o fundo do mar."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Barcos

    boats = _boats()
    built = {m.name: m for m in Barcos.build()}
    assert set(built) == set(BOAT_MODELS) | {"Pier"}
    for name in BOAT_MODELS:
        W, z0, z1, keel, deck = boats.BOATS[name]["hull"]
        label = "Casco" if boats.BOATS[name]["casco"] else "Corpo"
        cos = [v.co for g in built[name].groups.values() if g["label"] == label for v in g["bm"].verts if v.co.y <= deck + 1e-6]
        assert cos, name
        xs, ys, zs = [c.x for c in cos], [c.y for c in cos], [c.z for c in cos]
        assert -W / 2 - 0.3 <= min(xs) <= -W / 2 + 0.3 and W / 2 - 0.3 <= max(xs) <= W / 2 + 0.3, (name, min(xs), max(xs), W)
        assert z0 - 0.3 <= min(zs) <= z0 + 0.3 and z1 - 0.3 <= max(zs) <= z1 + 0.3, (name, min(zs), max(zs), z0, z1)
        assert keel - 0.3 <= min(ys) <= keel + 0.3, (name, min(ys), keel)
    p = boats.PIER
    cos = [v.co for g in built["Pier"].groups.values() if g["label"].startswith("Tabua") for v in g["bm"].verts]
    xs, ys, zs = [c.x for c in cos], [c.y for c in cos], [c.z for c in cos]
    assert abs(min(xs) + p["width"] / 2) <= 0.05 and abs(max(xs) - p["width"] / 2) <= 0.05, (min(xs), max(xs))
    assert abs(min(zs) + p["length"] / 2) <= 0.1 and abs(max(zs) - p["length"] / 2) <= 0.1, (min(zs), max(zs))
    assert abs(max(ys) - p["top"]) <= 0.02 and min(ys) >= p["top"] - p["thick"] - 0.02, (min(ys), max(ys))
    posts = [v.co.y for g in built["Pier"].groups.values() if g["label"] == "Estaca" for v in g["bm"].verts]
    assert min(posts) <= -4.5, min(posts)


# Task 13: marcos das zonas (art/blender/Marcos.py; as medidas em builder/landmarks.py). Cada um no frame da âncora do marco
# em blocos de hoje (o props.clock_tower, ferris_wheel, windmill, neon_spire, obelisk e gas_pylon na origem, giro 0, chão em
# y = 0): a caixa (min, max) das peças visíveis em blocos; até 4.000 triângulos. As peças que se mexem saem com rótulo
# próprio (Ponteiro e PonteiroMin no relógio, Roda na roda-gigante, Pas no moinho) e o models.json grava o centro de giro
# delas ("spin_axes": rótulo -> ponto e eixo, landmarks.SPIN).
LANDMARK_BOXES = {
    "TorreRelogio": ((-4.5, 0.0, -4.5), (4.5, 38.3, 4.5)),
    "RodaGigante": ((-18.5, 0.0, -4.5), (18.5, 39.338, 4.5)),
    "Moinho": ((-4.5, -0.039, -3.516), (4.5, 26.9, 5.4)),
    "TorreNeon": ((-7.7, 0.0, -7.7), (7.7, 106.72, 7.7)),
    "Obelisco": ((-10.0, 0.0, -10.0), (10.0, 39.4, 10.0)),
    "TotemPosto": ((-6.6, 0.0, -0.75), (6.6, 28.5, 0.5)),
}
LANDMARK_TRIS = 4000
LANDMARK_SLACK = 0.15  # tamanho e cada lado da caixa a até 15% do tamanho em blocos naquele eixo (no mínimo 1 stud: o totem
# tem 1,25 de fundo)
WALK = 6.0  # até esta altura o jogador anda e esbarra: o que o modelo tem ali fica dentro de uma Hitbox


def _landmarks():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import landmarks
    return landmarks


def test_landmark_block_boxes_are_todays_builders():
    """As caixas de LANDMARK_BOXES são as dos marcos em blocos que o props.py faz hoje (o modelo do Blender fica no lugar e
    no tamanho deles). O sorteio e os registros do gerador voltam como estavam."""
    common, decor, props, shops, world = _builder()
    from rbxlx import Inst

    builders = {
        "TorreRelogio": lambda m: props.clock_tower(m, 0, 0, 0, y0=0),
        "RodaGigante": lambda m: props.ferris_wheel(m, 0, 0, 0, y0=0),
        "Moinho": lambda m: props.windmill(m, 0, 0, 0, y0=0),
        "TorreNeon": lambda m: props.neon_spire(m, 0, 0, y0=0),
        "Obelisco": lambda m: props.obelisk(m, 0, 0, y0=0),
        "TotemPosto": lambda m: props.gas_pylon(m, 0, 0, 0, y0=0),
    }
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        for name, build in builders.items():
            parent = Inst("Model", "Test")
            build(parent)
            lo, hi = _visible_box(list(_walk_inst(parent)))
            assert _flat((lo, hi)) == pytest.approx(_flat(LANDMARK_BOXES[name]), abs=0.002), name
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


def test_landmark_models_stats():
    landmarks = _landmarks()
    stats = rows()
    assert set(LANDMARK_BOXES) == set(landmarks.MODELS)
    for name, (lo, hi) in LANDMARK_BOXES.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Marcos)"
        assert row.get("script") == "Marcos.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == LANDMARK_TRIS, f"{name}: limite {row['limit']} (esperado {LANDMARK_TRIS})"
        assert row["triangles"] <= LANDMARK_TRIS, f"{name}: {row['triangles']} triângulos (limite {LANDMARK_TRIS})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 5 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        assert -0.1 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        for axis in range(3):
            size = hi[axis] - lo[axis]
            slack = max(LANDMARK_SLACK * size, 1.0)
            assert abs(row["size"][axis] - size) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (blocos {size:.2f})"
            for got, want, side in ((row["min"][axis], lo[axis], "min"), (row["max"][axis], hi[axis], "max")):
                assert abs(got - want) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {want}, folga {slack:.2f})"
        labels = {p.split("_")[0] for p in painted}
        for label in landmarks.ALPHAS.get(name, {}):  # o que a âncora deixa transparente (a água do chafariz)
            assert label in labels, f"{name}: sem a peça {label} ({sorted(labels)})"
    assert "Seta" in {p.split("_")[0] for p in stats["TotemPosto"]["parts"]}  # a seta que o gas_pylon esconde (arrow_dir -1)
    assert any(p.endswith("_Neon") for p in stats["TorreNeon"]["parts"]), "torre neon sem Neon"


def test_landmark_spin_axes():
    """models.json: "spin_axes" (rótulo -> ponto e eixo, no frame do modelo, escala 1) é o landmarks.SPIN: o gerador grava
    esses mesmos números na âncora (Pivot_/Axis_) e o Swaps põe o pivô do Model de cada peça que se mexe ali."""
    landmarks = _landmarks()
    stats = rows()
    assert set(landmarks.SPIN) == {"TorreRelogio", "RodaGigante", "Moinho"}
    assert set(landmarks.SPIN["RodaGigante"]) == {"Roda"} and set(landmarks.SPIN["Moinho"]) == {"Pas"}
    assert {"Ponteiro", "PonteiroMin"} <= set(landmarks.SPIN["TorreRelogio"])
    assert landmarks.spin_attribute("RodaGigante") == "Roda:0.5" and landmarks.spin_attribute("Moinho") == "Pas:3"
    for name in LANDMARK_BOXES:
        row = stats[name]
        want = landmarks.SPIN.get(name, {})
        got = row.get("spin_axes", {})
        assert set(got) == set(want), (name, sorted(got), sorted(want))
        for label, (point, axis) in want.items():
            assert abs(math.sqrt(sum(a * a for a in axis)) - 1) < 1e-9, (name, label, axis)
            assert got[label]["point"] == pytest.approx(list(point), abs=1e-3), (name, label)
            assert got[label]["axis"] == pytest.approx(list(axis), abs=1e-6), (name, label)
            assert [p for p in row["parts"] if p.split("_")[0] == label], f"{name}: sem peça {label}_... ({row['parts']})"
            for a in range(3):
                assert row["min"][a] <= point[a] <= row["max"][a], (name, label, point)


def test_landmark_moving_parts_turn_about_their_axis():
    """Cada peça que se mexe é só dela (nenhuma outra peça na mesma MeshPart) e gira em volta do eixo do spin_axes: a roda
    e as pás com o centro da caixa no eixo; os ponteiros desenhados apontando para as 12, rentes ao mostrador, o dos
    minutos mais comprido que o das horas."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Marcos
    from mathutils import Vector

    landmarks = _landmarks()
    built = {m.name: m for m in Marcos.build()}
    assert set(built) == set(LANDMARK_BOXES)
    for name, spins in landmarks.SPIN.items():
        m = built[name]
        reach = {}
        for label, (point, axis) in spins.items():
            groups = [g for g in m.groups.values() if g["label"] == label]
            assert groups, (name, label)
            assert all(g["labels"] == {label} for g in groups), (name, label, [g["labels"] for g in groups])
            p, a = Vector(point), Vector(axis)
            cos = [v.co for g in groups for v in g["bm"].verts]
            lo = Vector([min(c[i] for c in cos) for i in range(3)])
            hi = Vector([max(c[i] for c in cos) for i in range(3)])
            off = (lo + hi) / 2 - p
            radial = [((c - p) - a * (c - p).dot(a)).length for c in cos]
            if label.startswith("Ponteiro"):
                assert all(abs((c - p).dot(a)) <= 0.3 for c in cos), (name, label, "longe do mostrador")
                assert hi.y - p.y >= 1.0 and lo.y - p.y >= -0.8, (name, label, "não aponta para as 12", lo.y - p.y, hi.y - p.y)
                side = Vector((1, 0, 0)) if abs(a.x) < 0.5 else Vector((0, 0, 1))
                assert all(abs((c - p).dot(side)) <= 0.4 for c in cos), (name, label, "torto")
                reach[label] = hi.y - p.y
            else:
                assert (off - a * off.dot(a)).length <= 0.15, (name, label, "o centro da caixa fora do eixo", tuple(off))
                assert max(radial) >= 4.0, (name, label, max(radial))
        for label, r in reach.items():
            if label.startswith("PonteiroMin"):
                hour = "Ponteiro" + label[len("PonteiroMin"):]
                assert r > reach[hour] + 0.3, (name, label, r, reach[hour])
    for m in built.values():  # quem não se mexe não tem rótulo de peça que se mexe
        moving = set(landmarks.SPIN.get(m.name, {}))
        for g in m.groups.values():
            assert not (g["labels"] & moving) or g["labels"] <= moving, (m.name, g["labels"])


def _in_hitbox(c, box, slack, yslack):
    cx, cy, cz, sx, sy, sz, rnd = box
    if not (cy - sy / 2 - yslack <= c.y <= cy + sy / 2 + yslack):
        return False
    if rnd:
        return math.hypot(c.x - cx, c.z - cz) <= sx / 2 + slack
    return abs(c.x - cx) <= sx / 2 + slack and abs(c.z - cz) <= sz / 2 + slack


def _edge_points(bm, step=0.5):
    """Os vértices e pontos a cada `step` ao longo de cada aresta (um tubo comprido não tem vértice no meio)."""
    out = [v.co.copy() for v in bm.verts]
    for e in bm.edges:
        a, b = e.verts[0].co, e.verts[1].co
        n = int((b - a).length / step)
        out += [a.lerp(b, k / (n + 1)) for k in range(1, n + 1)]
    return out


def test_landmark_models_fit_their_hitboxes():
    """Até WALK de altura, o que o modelo tem (menos as peças que se mexem e a água) fica dentro de uma Hitbox de
    landmarks.solid_boxes, com 0,5 de folga em x e z (0,6 em y); e cada Hitbox chega no modelo: na faixa de altura dela, o
    desenho encosta em cada lado (a 0,6), então ninguém esbarra em ar. Os pontos são os vértices e pontos ao longo das
    arestas (as pernas inclinadas são tubos de duas pontas)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Marcos

    landmarks = _landmarks()
    built = {m.name: m for m in Marcos.build()}
    for name, m in built.items():
        boxes = landmarks.solid_boxes(name)
        assert boxes, name
        skip = set(landmarks.SPIN.get(name, {})) | set(landmarks.ALPHAS.get(name, {})) | {"Pivot"}
        cos = [c for g in m.groups.values() if not (g["labels"] & skip) for c in _edge_points(g["bm"])]
        out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos
               if c.y <= WALK and not any(_in_hitbox(c, b, 0.5, 0.6) for b in boxes)]
        assert out == [], (name, len(out), out[:6])
        for b in boxes:
            cx, cy, cz, sx, sy, sz, rnd = b
            near = [c for c in cos if _in_hitbox(c, b, 0.6, 0.0)]
            assert near, (name, b)
            if rnd:
                assert max(math.hypot(c.x - cx, c.z - cz) for c in near) >= sx / 2 - 0.6, (name, b)
            else:
                assert min(c.x for c in near) <= cx - sx / 2 + 0.6 and max(c.x for c in near) >= cx + sx / 2 - 0.6, (name, b)
                assert min(c.z for c in near) <= cz - sz / 2 + 0.6 and max(c.z for c in near) >= cz + sz / 2 - 0.6, (name, b)


# Task 14: o trampolim (art/blender/Trampolim.py; as medidas em builder/trampolines.py). Ø 10, até 2.500 triângulos; a Lona
# é uma peça só dela (rótulo próprio, o models.json grava "spin_axes": o ponto e o eixo em cima da lona) e a Hitbox é o
# cilindro da base até a altura da lona.
TRAMPOLINE_TRIS = 2500


def _trampolines():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import trampolines
    return trampolines


def test_trampoline_model_stats():
    t = _trampolines()
    row = rows().get(t.MODEL)
    assert row is not None, f"{t.MODEL} não está no models.json (rode o build_all.py Trampolim)"
    assert row.get("script") == "Trampolim.py"
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert row["limit"] == TRAMPOLINE_TRIS and row["triangles"] <= TRAMPOLINE_TRIS, (row["limit"], row["triangles"])
    assert abs(row["min"][1]) <= 0.05 + 1e-9, row["min"]
    for axis in (0, 2):
        assert abs(row["size"][axis] - t.DIAMETER) <= 0.3, (axis, row["size"])
        assert abs(row["center"][axis]) <= 0.05, row["center"]
    assert t.MAT_TOP <= row["size"][1] <= t.MAT_TOP + 1.0, row["size"]
    labels = {p.split("_")[0] for p in row["parts"] if p != "Pivot"}
    assert {"Lona", "Mola", "Borda"} <= labels, labels
    assert set(row["spin_axes"]) == {"Lona"}
    got, (point, axis) = row["spin_axes"]["Lona"], t.SPIN[t.MODEL]["Lona"]
    assert got["point"] == pytest.approx(list(point), abs=1e-3) and got["axis"] == pytest.approx(list(axis), abs=1e-6)
    assert all(len(p.split("_")) in (2, 3) for p in row["parts"] if p != "Pivot"), row["parts"]


def test_trampoline_mat_and_hitbox():
    """A Lona é só dela, redonda, com o topo em MAT_TOP; o resto do modelo até o topo da lona cabe no cilindro da Hitbox
    (ninguém atravessa o que vê) e a Hitbox chega na borda do modelo (ninguém esbarra em ar)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Trampolim

    t = _trampolines()
    m = {x.name: x for x in Trampolim.build()}[t.MODEL]
    mat = [g for g in m.groups.values() if g["label"] == "Lona"]
    assert mat and all(g["labels"] == {"Lona"} for g in mat)
    cos = [v.co for g in mat for v in g["bm"].verts]
    assert abs(max(c.y for c in cos) - t.MAT_TOP) <= 0.02, max(c.y for c in cos)
    assert abs(max(math.hypot(c.x, c.z) for c in cos) - t.MAT_RADIUS) <= 0.1
    boxes = t.solid_boxes()
    pts = [c for g in m.groups.values() if g["label"] not in ("Lona", "Pivot") for c in _edge_points(g["bm"])]
    out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in pts if not any(_in_hitbox(c, b, 0.05, 0.3) for b in boxes)]
    assert out == [], (len(out), out[:6])
    assert max(math.hypot(c.x, c.z) for c in pts) >= t.DIAMETER / 2 - 0.1  # a borda chega na Hitbox


# Task 15: a praia caprichada (art/blender/Praia.py; as medidas em builder/beach.py). Cada modelo no frame da versão em blocos
# de hoje: props.lifeguard_tower (side = -1), beach_hut (side = 1), umbrella, beach_chair (giro 0), sandcastle e volley_net
# na origem com y0 = 0 (nesses o -Z do modelo é o -Z do mundo). A caixa (min, max) das peças visíveis em blocos; a planta
# (decor.flowers) tem sorteio e entra só pelo tamanho (PLANT_SIZE).
BEACH_BOXES = {
    "TorreSalvaVidas": ((-2.8, 0.0, -2.8), (2.8, 13.4, 4.4)),
    "QuiosquePraia": ((-6.3, -0.1, -8.3), (8.214, 9.2, 6.5)),
    "GuardaSol": ((-4.0, 0.0, -4.0), (4.0, 7.2, 4.0)),
    "CadeiraPraia": ((-0.85, -0.005, -2.2), (0.85, 2.3, 2.4)),
    "CasteloAreia": ((-2.0, 0.0, -2.0), (2.0, 3.55, 2.0)),
    "RedeVolei": ((-0.2, 0.0, -5.2), (3.6, 4.8, 5.2)),
}
PLANT_SIZE = ((0.9, 1.6), (0.9, 1.6), (0.9, 1.6))  # (mínimo, máximo) do tamanho da PlantaPraia em x, y e z
BEACH_SLACK = 0.15  # tamanho e cada lado da caixa a até 15% do tamanho em blocos naquele eixo (no mínimo 1 stud)
BEACH_WALK = 5.5  # até esta altura quem anda esbarra (o salva-vidas passa embaixo do posto da torre)
# uma peça que fica na frente (-Z) e uma no fundo (+Z): a janela do salva-vidas olha o mar e a escada fica atrás; o balcão
# do quiosque olha a pista; o encosto da espreguiçadeira fica na cabeceira (+Z)
BEACH_FRONT = {"TorreSalvaVidas": ("Janela", "Escada"), "QuiosquePraia": ("Balcao", None), "CadeiraPraia": (None, "Encosto")}


def _beach():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import beach
    return beach


def test_beach_block_boxes_are_todays_builders():
    """As caixas de BEACH_BOXES são as da versão em blocos que o props.py faz hoje (o modelo do Blender fica no lugar e no
    tamanho dela). O sorteio e os registros do gerador voltam como estavam."""
    common, decor, props, shops, world = _builder()
    from rbxlx import Inst

    white = (250, 250, 250)
    builders = {
        "TorreSalvaVidas": lambda m: props.lifeguard_tower(m, 0, 0, -1, y0=0),
        "QuiosquePraia": lambda m: props.beach_hut(m, 0, 0, 1, white, white, y0=0),
        "GuardaSol": lambda m: props.umbrella(m, 0, 0, white, y0=0),
        "CadeiraPraia": lambda m: props.beach_chair(m, 0, 0, 0, white, y0=0),
        "CasteloAreia": lambda m: props.sandcastle(m, 0, 0, y0=0),
        "RedeVolei": lambda m: props.volley_net(m, 0, 0, y0=0),
    }
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        for name, build in builders.items():
            parent = Inst("Model", "Test")
            build(parent)
            lo, hi = _visible_box(list(_walk_inst(parent)))
            assert _flat((lo, hi)) == pytest.approx(_flat(BEACH_BOXES[name]), abs=0.002), name
        parent = Inst("Model", "Test")
        props.beach_plant(parent, 0, 0, y0=0)
        lo, hi = _visible_box(list(_walk_inst(parent)))
        for a in range(3):
            assert PLANT_SIZE[a][0] <= hi[a] - lo[a] <= PLANT_SIZE[a][1], (a, lo, hi)
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


def test_beach_models_stats():
    """models.json: os 7 modelos da praia (beach.MODELS) do Praia.py, com a Pivot no chão, até o limite de triângulos de
    cada um (a torre e o quiosque 3.000, o resto 1.200), peças <Rótulo>_<RRGGBB>[_<Material>], a caixa da versão em blocos,
    os rótulos que a âncora repinta, a frente para -Z e a bola de vôlei em beach.BALL."""
    beach = _beach()
    stats = rows()
    assert set(beach.MODELS) == {"TorreSalvaVidas", "QuiosquePraia", "GuardaSol", "CadeiraPraia", "CasteloAreia", "RedeVolei",
                                 "PlantaPraia"}
    for name, spec in beach.MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Praia)"
        assert row.get("script") == "Praia.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert spec["tris"] == (3000 if name in ("TorreSalvaVidas", "QuiosquePraia") else 1200), name
        assert row["limit"] == spec["tris"], f"{name}: limite {row['limit']} (esperado {spec['tris']})"
        assert row["triangles"] <= spec["tris"], f"{name}: {row['triangles']} triângulos (limite {spec['tris']})"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        assert -0.15 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        labels = {p.split("_")[0] for p in painted}
        assert set(spec["colors"]) <= labels, f"{name}: sem as peças {set(spec['colors']) - labels} que a âncora repinta"
        for label in spec["colors"]:  # cada rótulo repintado é uma cor só (uma MeshPart)
            assert sum(1 for p in painted if p.split("_")[0] == label) == 1, (name, label, painted)
        if name == "PlantaPraia":
            for axis in range(3):
                lo, hi = PLANT_SIZE[axis]
                assert lo <= row["size"][axis] <= hi, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]}"
            continue
        blo, bhi = BEACH_BOXES[name]
        for axis in range(3):
            size = bhi[axis] - blo[axis]
            slack = max(BEACH_SLACK * size, 1.0)
            assert abs(row["size"][axis] - size) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (blocos {size:.2f})"
            for got, want, side in ((row["min"][axis], blo[axis], "min"), (row["max"][axis], bhi[axis], "max")):
                assert abs(got - want) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {want}, folga {slack:.2f})"
    for name, (front, back) in BEACH_FRONT.items():
        have = {p.split("_")[0]: c for p, c in stats[name]["part_centers"].items()}
        if front:
            assert front in have and have[front][2] < -0.5, f"{name}: {front} em {have.get(front)} (tem de ficar na frente, -Z)"
        if back:
            assert back in have and have[back][2] > 0.5, f"{name}: {back} em {have.get(back)} (tem de ficar atrás, +Z)"
    ball = {p.split("_")[0]: c for p, c in stats["RedeVolei"]["part_centers"].items() if p.startswith("Bola_")}
    bx, by, bz, bd = beach.BALL
    for label, c in ball.items():  # cada gomo da bola fica dentro dela
        assert math.dist(c, (bx, by, bz)) <= bd / 2, (label, c)
    assert ball, stats["RedeVolei"]["parts"]


def test_beach_shells_closed_and_facing_out():
    """Toda forma dos modelos da praia é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox
    não desenha o verso, e uma face virada vira um buraco (o gomo do guarda-sol, a bola, as pétalas). E o Praia está no
    build_all (o test_every_model_shell_faces_out confere de novo)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import build_all
    import Praia

    assert "Praia" in build_all.SCRIPTS
    built = Praia.build()
    assert {m.name for m in built} == set(_beach().MODELS)
    bad = []
    for m in built:
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                edges = {e for f in island for e in f.edges}
                if any(len(e.link_faces) != 2 for e in edges):
                    bad.append((m.name, g["label"], "aberta", len(island)))
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((m.name, g["label"], "virada", round(vol, 4)))
    assert bad == [], bad[:10]


def test_beach_models_fit_their_hitboxes():
    """Até BEACH_WALK de altura, o que o modelo tem (menos os rótulos `loose` de beach.MODELS: a escada, as pranchas, o
    toldo, a rede e a bola, que não colidem nos blocos também) fica dentro de uma Hitbox de beach.solid_boxes, com 0,5 de
    folga em x e z (0,6 em y); e cada Hitbox chega no modelo (a 0,6 de cada lado), então ninguém esbarra em ar."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Praia

    beach = _beach()
    built = {m.name: m for m in Praia.build()}
    for name, spec in beach.MODELS.items():
        boxes = beach.solid_boxes(name)
        if not boxes:
            continue
        m = built[name]
        skip = set(spec["loose"]) | {"Pivot"}
        cos = [c for g in m.groups.values() if not (g["labels"] & skip) for c in _edge_points(g["bm"])]
        out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos
               if c.y <= BEACH_WALK and not any(_in_hitbox(c, b, 0.5, 0.6) for b in boxes)]
        assert out == [], (name, len(out), out[:6])
        for b in boxes:
            cx, cy, cz, sx, sy, sz, rnd = b
            near = [c for c in cos if _in_hitbox(c, b, 0.6, 0.0)]
            assert near, (name, b)
            assert min(c.x for c in near) <= cx - sx / 2 + 0.6 and max(c.x for c in near) >= cx + sx / 2 - 0.6, (name, b)
            assert min(c.z for c in near) <= cz - sz / 2 + 0.6 and max(c.z for c in near) >= cz + sz / 2 - 0.6, (name, b)


# Task 16: as casas das bases (art/blender/CasasBase.py), no frame da casa (a âncora Door do terreno, no chão; a casa em -Z).
# A planta (Shared/HouseLayout.luau) e a casa em blocos de cada nível montada pelo PlotBuilder de verdade vêm do Lune
# (art/blender/houselayout.luau). O modelo embrulha a casa em blocos (que fica no jogo, quase invisível, colidindo).
HOUSE_TRIS = 12000
HOUSE_SLACK = 0.6  # cada lado da caixa do modelo a até 0,6 stud do da casa em blocos (as paredes engrossam 0,05, o telhado
# fica por cima do de blocos, os arbustos são redondos)
_HOUSE_LAYOUT = {}


def _house_layout(tmp_path_factory=None):
    """O JSON do houselayout.luau (a planta e a casa em blocos de cada nível)."""
    if "data" not in _HOUSE_LAYOUT:
        lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
        if not lune:
            pytest.skip("lune não instalado")
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "houselayout.json")
            subprocess.run([lune, "run", os.path.join(BLENDER, "houselayout.luau"), os.path.dirname(AVENIDA), out], check=True,
                           capture_output=True)
            with open(out, encoding="utf-8") as f:
                _HOUSE_LAYOUT["data"] = json.load(f)
    return _HOUSE_LAYOUT["data"]


def test_house_layout_export():
    """O exportador do Lune dá os 4 níveis com a planta (móveis com a caixa, luzes, áreas livres) e a casa em blocos do
    PlotBuilder no frame da casa: a fachada em z = -0,05 e a casa toda atrás da porta (menos a varanda e os enfeites)."""
    data = _house_layout()
    assert [lv["level"] for lv in data["levels"]] == [1, 2, 3, 4]
    assert data["vault"] == [0, -12]
    for lv in data["levels"]:
        names = {b["name"] for b in lv["blocks"]}
        assert {"WallL", "WallR", "WallBack", "WallFrontL", "WallFrontR", "Lintel", "Floor", "Roof", "Gable"} <= names, lv["level"]
        wall = next(b for b in lv["blocks"] if b["name"] == "WallFrontL")
        assert abs(wall["pos"][2] + wall["size"][2] / 2 - lv["shell"]["Front"]) < 1e-3, lv["level"]
        assert lv["items"] and all(len(it["Box"]) == 2 for it in lv["items"]), lv["level"]
        assert {c["Name"] for c in lv["clear"]} == {"Porta", "GiroPorta", "Caminho", "Cofre", "Travas"}
        assert lv["box"]["max"][2] < 4 and lv["box"]["min"][2] < lv["shell"]["Back"], lv["box"]


def test_house_models_stats():
    """models.json: Casa1..4 do CasasBase.py, com a Pivot, até 12.000 triângulos, peças <Rótulo>_<RRGGBB>[_<Material>], o
    vidro das janelas (Vidro_..._Glass, que o PlotBuilder deixa transparente), luz acesa (Neon) e a caixa da casa em blocos
    do nível (cada lado a até HOUSE_SLACK)."""
    stats = rows()
    data = _house_layout()
    for lv in data["levels"]:
        name = f"Casa{lv['level']}"
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py CasasBase)"
        assert row.get("script") == "CasasBase.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == HOUSE_TRIS, f"{name}: limite {row['limit']}"
        assert row["triangles"] <= HOUSE_TRIS, f"{name}: {row['triangles']} triângulos"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: {painted}"
        assert any(p.startswith("Vidro_") and p.endswith("_Glass") for p in painted), f"{name}: sem vidro"
        assert all(p.startswith("Vidro_") for p in painted if p.endswith("_Glass") and p.split("_")[0] in ("Vidro", "Janela"))
        assert any(p.endswith("_Neon") for p in painted), f"{name}: sem luz acesa"
        lo, hi = lv["box"]["min"], lv["box"]["max"]
        for axis in range(3):
            for got, want, side in ((row["min"][axis], lo[axis], "min"), (row["max"][axis], hi[axis], "max")):
                assert abs(got - want) <= HOUSE_SLACK, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {want})"


def _houses():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import CasasBase

    return {m.name: m for m in CasasBase.build()}


def test_house_items_drawn_inside_their_boxes():
    """Cada móvel da planta é desenhado (nenhum some) e fica dentro da caixa dele (a Hitbox dos grandes): quem anda pela
    casa esbarra no que vê."""
    houses = _houses()
    data = _house_layout()
    for lv in data["levels"]:
        m = houses[f"Casa{lv['level']}"]
        assert len(m.items) == len(lv["items"])
        for drawn in m.items:
            it = drawn["item"]
            assert drawn["lo"] is not None, (m.name, it["Name"])
            (cx, cy, cz), (sx, sy, sz) = it["Box"]
            for a, (c, s) in enumerate(((cx, sx), (cy, sy), (cz, sz))):
                assert drawn["lo"][a] >= c - s / 2 - 0.02 and drawn["hi"][a] <= c + s / 2 + 0.02, \
                    (m.name, it["Name"], "xyz"[a], round(drawn["lo"][a], 3), round(drawn["hi"][a], 3), c - s / 2, c + s / 2)


def test_house_models_leave_door_pistons_and_vault_free():
    """Nenhum vértice do modelo dentro das áreas livres da planta: o vão e o giro da porta (a Porta continua peça do jogo e
    gira na invasão), o caminho da porta até o cofre, o cofre e as travas do lado de fora (os tapetes e o piso ficam
    abaixo delas)."""
    houses = _houses()
    data = _house_layout()
    eps = 0.02
    for lv in data["levels"]:
        m = houses[f"Casa{lv['level']}"]
        bad = []
        for zone in lv["clear"]:
            lo, hi = zone["Min"], zone["Max"]
            for g in m.groups.values():
                for v in g["bm"].verts:
                    c = v.co
                    if all(lo[a] + eps < c[a] < hi[a] - eps for a in range(3)):
                        bad.append((zone["Name"], g["label"], round(c.x, 2), round(c.y, 2), round(c.z, 2)))
        assert bad == [], (m.name, len(bad), bad[:8])


def test_house_model_wraps_the_block_structure():
    """O modelo embrulha a estrutura em blocos (que fica no jogo quase invisível): as paredes de fora 0,05 para fora das de
    blocos, o forro abaixo do teto de blocos e o piso acima do de blocos, para a casa em blocos não aparecer por cima."""
    houses = _houses()
    data = _house_layout()
    for lv in data["levels"]:
        m = houses[f"Casa{lv['level']}"]
        sh = lv["shell"]
        walls = [v.co for g in m.groups.values() if g["label"] == "Parede" for v in g["bm"].verts]
        assert min(c.x for c in walls) <= -sh["W"] / 2 - 0.049 and max(c.x for c in walls) >= sh["W"] / 2 + 0.049, m.name
        assert max(c.z for c in walls) >= sh["Front"] + 0.049 and min(c.z for c in walls) <= sh["Back"] - 0.049, m.name
        x0, x1 = sh["Inside"][0], sh["Inside"][1]
        for y in (sh["FloorTop"] + 0.02, sh["Ceiling"] - 0.05):  # o piso por cima do de blocos e o forro por baixo do teto
            plane = [v.co for g in m.groups.values() if g["label"] in ("Piso", "Teto") for v in g["bm"].verts
                     if abs(v.co.y - y) < 1e-4]
            assert plane and min(c.x for c in plane) <= x0 + 1e-4 and max(c.x for c in plane) >= x1 - 1e-4, (m.name, y)


def test_house_shells_closed_and_facing_out():
    """Toda forma fechada das casas tem as faces para fora (o Roblox não desenha o verso) e o CasasBase está no build_all."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import build_all

    assert "CasasBase" in build_all.SCRIPTS
    bad = []
    for m in _houses().values():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                edges = {e for f in island for e in f.edges}
                if any(len(e.link_faces) != 2 for e in edges):
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((m.name, g["label"], round(vol, 4)))
    assert bad == [], bad[:10]


# ---------------------------------------------------------------- fachadas das lojas (Task 17)

FACADE_TRIS = 8000
EAVE = 2.0  # o modelo passa da caixa da loja em blocos (a Shell) por até tanto em cada lado: o beiral
GROW = 0.05  # o modelo embrulha a casca em blocos (que fica no jogo quase invisível e colidindo) por tanto
FACADE_SHOPS = ("Pastelaria", "Quiosque", "Posto", "Eletronicos", "Joalheria")


def _shops():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import shops
    return shops


def _part_box(p):
    """(min, max) de uma peça de shops.shell_parts (no frame da âncora)."""
    half = [v / 2 for v in p["size"]]
    lo, hi = [], []
    for a in range(3):
        ext = sum(abs(p["rot"][3 * a + k]) * half[k] for k in range(3))
        lo.append(p["pos"][a] - ext)
        hi.append(p["pos"][a] + ext)
    return lo, hi


def _shell_box(sid):
    """A caixa da loja em blocos: as peças visíveis da Shell, no frame da âncora Fachada<ShopId>."""
    lo, hi = [float("inf")] * 3, [float("-inf")] * 3
    for p in _shops().shell_parts(sid):
        if p["transparency"] >= 1:
            continue
        plo, phi = _part_box(p)
        lo = [min(a, b) for a, b in zip(lo, plo)]
        hi = [max(a, b) for a, b in zip(hi, phi)]
    return lo, hi


def test_facade_models_stats():
    """models.json: Fachada<ShopId> das 5 lojas, do Fachadas.py, com a Pivot, até 8.000 triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], o vidro das vitrines (Vidro_..._Glass, que a âncora deixa transparente) e luz acesa
    (Neon). A caixa do modelo fica dentro da caixa da loja em blocos (a Shell, no frame da âncora), com até 2 studs a mais
    de beiral, e passa das paredes e do telhado em blocos de todos os lados (o modelo embrulha a casca)."""
    shops = _shops()
    stats = rows()
    for sid in FACADE_SHOPS:
        name = f"Fachada{sid}"
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Fachadas)"
        assert row.get("script") == "Fachadas.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == FACADE_TRIS and row["triangles"] <= FACADE_TRIS, (name, row["limit"], row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: {painted}"
        assert any(p.startswith("Vidro_") and p.endswith("_Glass") for p in painted), f"{name}: sem vidro"
        assert all(p.startswith("Vidro_") for p in painted if p.endswith("_Glass")), f"{name}: vidro sem o rótulo Vidro"
        assert any(p.endswith("_Neon") for p in painted), f"{name}: sem luz acesa"
        lo, hi = _shell_box(sid)
        for a in range(3):
            assert row["min"][a] >= lo[a] - EAVE - 1e-6, (name, "min", "xyz"[a], row["min"][a], lo[a])
            assert row["max"][a] <= hi[a] + EAVE + 1e-6, (name, "max", "xyz"[a], row["max"][a], hi[a])
        w, d = shops.size(sid)
        roof = next(p for p in shops.shell_parts(sid) if p["name"] == "Roof")
        top = _part_box(roof)[1][1]
        assert row["min"][0] <= -w / 2 - GROW + 1e-3 and row["max"][0] >= w / 2 + GROW - 1e-3, (name, row["min"], row["max"])
        assert row["min"][2] <= -GROW + 1e-3 and row["max"][2] >= d + GROW - 1e-3, (name, row["min"], row["max"])
        assert row["max"][1] >= top + GROW - 1e-3, (name, row["max"][1], top)


def _facades():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Fachadas

    return {m.name: m for m in Fachadas.build()}


def _built_shop(sid):
    """A loja montada pelo gerador (o sorteio e os registros do gerador voltam como estavam)."""
    common, _, _, shops, _ = _builder()
    state, nb, na = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        return shops.build_shop(sid)
    finally:
        common.RNG.setstate(state)
        del common.BOXES[nb:]
        del common.ANCHORS[na:]


def _shop_frame_box(shops, sid, part):
    """(u0, u1, y0, y1, d0, d1) de uma peça montada, em coordenadas da loja (u = X - xc, y acima do FLOOR_TOP, d da frente)."""
    s, xc = shops.SIDE[sid], shops.center_x(sid)
    cf, size = part.props["CFrame"], part.props["Size"]
    half = (size.x / 2, size.y / 2, size.z / 2)
    lo, hi = [], []
    for a in range(3):
        ext = sum(abs(cf.r[3 * a + k]) * half[k] for k in range(3))
        lo.append(cf.p[a] - ext)
        hi.append(cf.p[a] + ext)
    d0, d1 = sorted((s * lo[2] - shops.EDGE, s * hi[2] - shops.EDGE))
    return lo[0] - xc, hi[0] - xc, lo[1] - shops.FLOOR_TOP, hi[1] - shops.FLOOR_TOP, d0, d1


def _grow(b, du, dy, dd):
    return b[0] - du, b[1] + du, b[2] - dy, b[3] + dy, b[4] - dd, b[5] + dd


def _facade_clear_zones(shops, sid, shop):
    """As áreas (u0, u1, y0, y1, d0, d1, em coordenadas da loja) onde a fachada não põe nada: a passagem da porta da frente
    (a Task 19 põe a porta), o vão de cada vitrine (fora o vidro), o vão da divisória, o balcão e o caixa até o teto, cada
    posto de segurança, as câmeras, os lasers, a frente da porta dos fundos, o alarme e o meio dos três ambientes (o
    interior e as vitrines de itens da Task 18)."""
    def kid(inst, name):
        return next(c for c in inst.children if c.name == name)

    def walk(inst):
        yield inst
        for c in inst.children:
            yield from walk(c)

    box = lambda p: _shop_frame_box(shops, sid, p)  # noqa: E731
    shell = kid(shop, "Shell")
    t, depth = shops.scale(sid), shops.size(sid)[1]
    lintel = box(kid(shell, "Lintel"))
    zones = [("porta", (-shops.DOOR + 0.1, shops.DOOR - 0.1, 0.5, lintel[2] - 0.1, -1.5, t + 1.5))]
    op = shops.window_opening(sid)
    (o0, o1), (h0, h1) = op["u"], op["y"]
    for k in (-1, 1):
        a, b = sorted((k * o0, k * o1))
        zones.append(("vitrine", (a + 0.05, b - 0.05, h0 + 0.05, h1 - 0.05, -1.5, t + 0.5)))
    walls = [box(p) for p in shell.children if p.name == "Partition"]
    mid = (walls[0][4] + walls[0][5]) / 2
    zones.append(("vão da divisória", (shops.PASSAGE[0] + 0.05, shops.PASSAGE[1] - 0.05, 0.5, shops.H - 0.5, mid - 1.5, mid + 1.5)))
    counter, register = box(kid(shop, "Counter")), box(kid(shop, "Register"))
    zones.append(("caixa", (min(counter[0], register[0]) - 1, max(counter[1], register[1]) + 1, 0.5, shops.H - 0.4,
                            min(counter[4], register[4]) - 1, max(counter[5], register[5]) + 1)))
    for p in kid(shop, "GuardPosts").children:
        b = box(p)
        u, d = (b[0] + b[1]) / 2, (b[4] + b[5]) / 2
        zones.append(("posto", (u - 2, u + 2, 0.5, 7.0, d - 2, d + 2)))
    for p in walk(shop):
        if p.name.startswith("Camera") and "CFrame" in p.props or p.name.startswith("Lens"):
            b = box(p)
            zones.append(("câmera", (b[0] - 0.5, b[1] + 0.5, b[2] - 0.5, b[3], b[4] - 0.5, b[5] + 0.5)))
        elif p.name.startswith("Laser") and "CFrame" in p.props:
            b = _grow(box(p), 0.3, 0.3, 0.3)
            zones.append(("laser", (b[0], b[1], 0.1, b[3], b[4], b[5])))  # o desenho do piso fica embaixo
    door = box(kid(shop, "BackDoor"))
    zones.append(("porta dos fundos", (door[0] - 0.3, door[1] + 0.3, door[2], door[3] + 0.3, depth + 0.1, door[5] + 1.0)))
    zones.append(("alarme", _grow(box(kid(shop, "Alarm")), 0.3, 0.3, 0.3)))
    for room in kid(shop, "Rooms").children:
        b = box(room)
        zones.append((room.name, (b[0] + 1, b[1] - 1, 1.0, 16.5, b[4] + 1, b[5] - 1)))
    return zones


def _segment_hits_triangle(a, b, tri, eps=1e-9):
    """O segmento a-b cruza o triângulo (Möller–Trumbore)?"""
    v0, v1, v2 = tri
    direction = b - a
    e1, e2 = v1 - v0, v2 - v0
    p = direction.cross(e2)
    det = e1.dot(p)
    if abs(det) < eps:
        return False
    inv = 1.0 / det
    tv = a - v0
    u = tv.dot(p) * inv
    if u < 0 or u > 1:
        return False
    q = tv.cross(e1)
    v = direction.dot(q) * inv
    if v < 0 or u + v > 1:
        return False
    t = e2.dot(q) * inv
    return 0.0 <= t <= 1.0


def _sight_lines(shops, sid, shop):
    """Linhas (a, b, nome) em coordenadas da loja que o modelo não pode tapar (o vidro, transparente, não conta): a câmera
    da revelação (Cutscenes.Show) até o caixa, do começo e do fim do movimento, e quem anda na calçada olhando o
    interior pelas vitrines (da altura dos olhos até a da câmera)."""
    import re

    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        text = f.read()
    show = re.search(r"Show = \{ Seconds = [\d.]+, Offset = \{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}.*?Push = ([\d.]+)", text)
    ox, oy, oz, push = (float(v) for v in show.groups())
    reg = next(c for c in shop.children if c.name == "Register")
    b = _shop_frame_box(shops, sid, reg)
    r = ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2)
    cam = (r[0] + ox, r[1] + oy, r[2] - oz)  # o recuo vai para o lado da pista (d < 0)
    end = tuple(cam[i] + (r[i] - cam[i]) * push for i in range(3))
    lines = [(cam, r, "câmera da revelação (início)"), (end, r, "câmera da revelação (fim)")]
    op = shops.window_opening(sid)
    t = shops.scale(sid)
    for k in (-1, 1):
        u = k * sum(op["u"]) / 2
        for y in (5.0, 6.5, 8.0):
            lines.append(((u, y, -8.0), (u, y, t + 1.0), f"vitrine {k:+d} a {y}"))
    return lines


def test_facade_models_leave_gameplay_free():
    """A fachada não tapa nada do jogo: nenhum vértice nas áreas livres (_facade_clear_zones) e nenhum triângulo opaco (o
    vidro não conta) nas linhas da câmera da revelação até o caixa e de quem olha as vitrines da calçada."""
    models = _facades()
    from mathutils import Vector  # depois do bpy

    shops = _shops()
    eps = 0.02
    bad = []
    for sid in FACADE_SHOPS:
        m, s = models[f"Fachada{sid}"], shops.SIDE[sid]
        shop = _built_shop(sid)
        zones = _facade_clear_zones(shops, sid, shop)
        lines = [(Vector((s * a[0], a[1], a[2])), Vector((s * b[0], b[1], b[2])), name)
                 for a, b, name in _sight_lines(shops, sid, shop)]
        for g in m.groups.values():
            if g["label"] == "Pivot":
                continue
            bm = g["bm"].copy()
            for v in bm.verts:
                u, y, d = s * v.co.x, v.co.y, v.co.z
                for name, z in zones:
                    if z[0] + eps < u < z[1] - eps and z[2] + eps < y < z[3] - eps and z[4] + eps < d < z[5] - eps:
                        bad.append((sid, name, g["label"], round(u, 2), round(y, 2), round(d, 2)))
            if g["label"] != "Vidro":
                import bmesh

                bmesh.ops.triangulate(bm, faces=bm.faces)
                for f in bm.faces:
                    tri = [v.co.copy() for v in f.verts]
                    for a, b, name in lines:
                        if _segment_hits_triangle(a, b, tri):
                            bad.append((sid, name, g["label"], [round(c, 2) for c in tri[0]]))
            bm.free()
    assert bad == [], (len(bad), bad[:12])


def test_facade_wraps_the_block_shell():
    """O modelo embrulha a casca em blocos, que fica no jogo quase invisível (WallModelAlpha) e colidindo: as paredes de
    fora 0,05 para fora das de blocos, o piso 0,02 acima do de blocos, o forro 0,05 abaixo do telhado de blocos e a
    divisória 0,05 mais grossa dos dois lados; e o Fachadas está no build_all."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import build_all

    assert "Fachadas" in build_all.SCRIPTS
    shops = _shops()
    models = _facades()
    for sid in FACADE_SHOPS:
        m = models[f"Fachada{sid}"]
        (w, depth), t = shops.size(sid), shops.scale(sid)
        verts = lambda *labels: [v.co for g in m.groups.values() if g["labels"] & set(labels) for v in g["bm"].verts]  # noqa: E731
        walls = verts("Parede")
        assert min(c.x for c in walls) <= -w / 2 - GROW + 1e-4 and max(c.x for c in walls) >= w / 2 + GROW - 1e-4, sid
        assert min(c.z for c in walls) <= -GROW + 1e-4 and max(c.z for c in walls) >= depth + GROW - 1e-4, sid
        roof = next(p for p in shops.shell_parts(sid) if p["name"] == "Roof")
        (rx0, ry0, rz0), (rx1, ry1, rz1) = _part_box(roof)
        cover = verts("Telhado")
        assert min(c.x for c in cover) <= rx0 - GROW + 1e-4 and max(c.x for c in cover) >= rx1 - 1e-4, sid
        assert min(c.z for c in cover) <= rz0 - GROW + 1e-4 and max(c.y for c in cover) >= ry1 + GROW - 1e-4, sid
        x0, x1 = -w / 2 + t + GROW, w / 2 - t - GROW
        for y, labels in ((0.02, ("Piso",)), (ry0 - GROW, ("Teto",))):
            plane = [c for c in verts(*labels) if abs(c.y - y) < 1e-4]
            assert plane and min(c.x for c in plane) <= x0 + 1e-4 and max(c.x for c in plane) >= x1 - 1e-4, (sid, labels, y)
            assert min(c.z for c in plane) <= t + GROW + 1e-4 and max(c.z for c in plane) >= depth - t - GROW - 1e-4, (sid, y)
        for p in shops.shell_parts(sid):
            if p["name"] != "Partition":
                continue
            (px0, _, pz0), (px1, _, pz1) = _part_box(p)
            near = [c for c in verts("Divisoria") if px0 - 0.01 <= c.x <= px1 + 0.01]
            assert near and min(c.z for c in near) <= pz0 - GROW + 1e-4 and max(c.z for c in near) >= pz1 + GROW - 1e-4, sid


# ---------------------------------------------------------------- porta das lojas (fase 3, Task 19)

DOOR_MODEL = "PortaLojaFolha"
DOOR_TRIS = 1500  # como os objetos de rua e as placas


def _door_angle():
    import re

    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        return float(re.search(r"^Config\.ShopDoors = \{[^}]*\bAngle = ([\d.]+)", f.read(), re.M).group(1))


def _door_leaves(shop):
    """As folhas Leaf1 e Leaf2 da porta da frente de uma loja montada: [(Anchor, Panel)] (as peças do gerador)."""
    door = next(c for c in shop.children if c.name == "FrontDoor")
    out = []
    for name in ("Leaf1", "Leaf2"):
        leaf = next(c for c in door.children if c.name == name)
        out.append((next(c for c in leaf.children if c.name == "Anchor"), next(c for c in leaf.children if c.name == "Panel")))
    return out


def _to_anchor(anchor, part):
    """A caixa (lo, hi) de uma peça (sem giro em relação à âncora) no frame da âncora."""
    a, p = anchor.props["CFrame"], part.props["CFrame"]
    d = [p.p[i] - a.p[i] for i in range(3)]
    c = [sum(a.r[3 * i + j] * d[i] for i in range(3)) for j in range(3)]  # R^T d (colunas de r: os eixos da âncora)
    size = part.props["Size"]
    half = (size.x / 2, size.y / 2, size.z / 2)
    return [c[k] - half[k] for k in range(3)], [c[k] + half[k] for k in range(3)]


def _leaf_box():
    """O Panel da folha (a colisão dela) no frame da âncora PortaLojaFolha: o mesmo nas 10 folhas das 5 lojas."""
    shops = _shops()
    boxes = []
    for sid in FACADE_SHOPS:
        for anchor, panel in _door_leaves(_built_shop(sid)):
            boxes.append(_to_anchor(anchor, panel))
    first = boxes[0]
    for b in boxes[1:]:
        assert b[0] == pytest.approx(first[0], abs=1e-4) and b[1] == pytest.approx(first[1], abs=1e-4), (b, first)
    assert shops.DOOR == 8
    return first


def test_door_models_stats():
    """models.json: PortaLojaFolha, do Portas.py: a Pivot na dobradiça (no chão), até 1.500 triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], a Moldura (que a âncora repinta na cor da loja), o vidro (Vidro_..._Glass, que a âncora
    deixa transparente) e o Puxador. O tamanho é o da folha em blocos (o Panel, a colisão dela): da dobradiça até o meio
    do vão (quase 8) e do chão até perto da verga (quase 12); o puxador sai um pouco do vidro dos dois lados."""
    row = rows().get(DOOR_MODEL)
    assert row is not None, f"{DOOR_MODEL} não está no models.json (rode o build_all.py Portas)"
    assert row.get("script") == "Portas.py", row.get("script")
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert row["limit"] == DOOR_TRIS and row["triangles"] <= DOOR_TRIS, (row["limit"], row["triangles"])
    painted = [p for p in row["parts"] if p != "Pivot"]
    assert all(len(p.split("_")) in (2, 3) for p in painted), painted
    assert any(p.startswith("Moldura_") for p in painted), painted
    assert any(p.startswith("Vidro_") and p.endswith("_Glass") for p in painted), painted
    assert all(p.startswith("Vidro_") for p in painted if p.endswith("_Glass")), painted
    assert any(p.startswith("Puxador_") for p in painted), painted
    lo, hi = _leaf_box()
    assert hi[0] - lo[0] > 7.8 and hi[1] - lo[1] > 11, (lo, hi)
    assert row["min"][0] == pytest.approx(lo[0], abs=0.05) and row["max"][0] == pytest.approx(hi[0], abs=0.05), (row, lo, hi)
    assert row["max"][1] == pytest.approx(hi[1], abs=0.05) and row["min"][1] >= -0.05 - 1e-6, (row, lo, hi)
    assert -0.7 <= row["min"][2] and row["max"][2] <= 0.7, row


def _portas():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Portas

    return {m.name: m for m in Portas.build()}


def test_door_model_fits_its_leaf():
    """O modelo cabe na folha em blocos: a moldura e o vidro dentro do Panel (a colisão; quem vê a porta esbarra nela) e só
    o puxador sai dele, até 0,5 de cada lado, na altura da mão; o Portas está no build_all."""
    m = _portas()[DOOR_MODEL]
    import build_all

    assert "Portas" in build_all.SCRIPTS
    lo, hi = _leaf_box()
    eps = 1e-3
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        for v in g["bm"].verts:
            c = v.co
            inside_xy = lo[0] - eps <= c.x <= hi[0] + eps and lo[1] - eps <= c.y <= hi[1] + eps
            if g["label"] == "Puxador":
                assert inside_xy and abs(c.z) <= hi[2] + 0.5 and 2.5 <= c.y <= 9, ("Puxador", tuple(c))
            else:
                assert inside_xy and lo[2] - eps <= c.z <= hi[2] + eps, (g["label"], tuple(c))


def test_door_model_open_and_closed_leave_the_shop_free():
    """A porta do Blender em cada loja, fechada e aberta (Config.ShopDoors.Angle pela dobradiça, para dentro e para fora,
    girando no eixo Y como o ShopDoors): nenhum triângulo opaco (o vidro não conta) na linha da câmera da revelação até o
    caixa (do começo e do fim do movimento) e, aberta, nenhum vértice da fachada (Fachada<ShopId>) nem do interior
    (Interior<ShopId>) dentro da folha."""
    import bmesh
    from mathutils import Vector

    import Fachadas
    import Interiores

    door = _portas()[DOOR_MODEL]
    others = {m.name: m for m in Fachadas.build() + Interiores.build()}
    shops = _shops()
    angle = math.radians(_door_angle())
    lo, hi = _leaf_box()
    bad = []
    for sid in FACADE_SHOPS:
        s, xc = shops.SIDE[sid], shops.center_x(sid)
        shop = _built_shop(sid)
        lines = [(Vector((s * a[0], a[1], a[2])), Vector((s * b[0], b[1], b[2])), name)
                 for a, b, name in _sight_lines(shops, sid, shop)[:2]]
        # o resto da loja no frame da fachada (x = s·u, y acima do piso, z = d)
        solid = [(name, v.co.copy()) for name in (f"Fachada{sid}", f"Interior{sid}") for g in others[name].groups.values()
                 if g["label"] != "Pivot" for v in g["bm"].verts]
        for anchor, _ in _door_leaves(shop):
            cf = anchor.props["CFrame"]
            yaw = math.atan2(cf.r[2], cf.r[0])  # o giro da âncora em Y (0 ou 180)
            for way in (0, 1, -1):
                # o mesmo sinal do ShopDoors: para dentro (+s em z no mundo) a ponta da folha anda (vz, -vx) por ângulo
                vx = math.cos(yaw)
                a = yaw + (way * angle * (1 if -vx * s > 0 else -1) if way else 0.0)

                def world(p, a=a):
                    x, y, z = p
                    return (cf.p[0] + x * math.cos(a) + z * math.sin(a), cf.p[1] + y, cf.p[2] - x * math.sin(a) + z * math.cos(a))

                def frame(p):  # do mundo para o frame da fachada
                    return Vector((s * (p[0] - xc), p[1] - shops.FLOOR_TOP, s * p[2] - shops.EDGE))

                for g in door.groups.values():
                    if g["label"] in ("Pivot", "Vidro"):
                        continue
                    bm = g["bm"].copy()
                    bmesh.ops.triangulate(bm, faces=bm.faces)
                    for f in bm.faces:
                        tri = [frame(world(v.co)) for v in f.verts]
                        for p0, p1, name in lines:
                            if _segment_hits_triangle(p0, p1, tri):
                                bad.append((sid, way, name, g["label"]))
                    bm.free()
                if way == 0:
                    continue
                # a folha aberta (a caixa do Panel, girada) não tem vértice da fachada nem do interior dentro
                ca, sa = math.cos(a), math.sin(a)
                for name, q in solid:
                    wx, wy, wz = xc + s * q.x, q.y + shops.FLOOR_TOP, s * (q.z + shops.EDGE)
                    dx, dz = wx - cf.p[0], wz - cf.p[2]
                    lx, lz = dx * ca - dz * sa, dx * sa + dz * ca  # de volta para o frame da folha
                    ly = wy - cf.p[1]
                    if lo[0] + 0.02 < lx < hi[0] - 0.02 and lo[1] + 0.02 < ly < hi[1] - 0.02 and lo[2] + 0.02 < lz < hi[2] - 0.02:
                        bad.append((sid, way, name, round(q.x, 2), round(q.y, 2), round(q.z, 2)))
    assert bad == [], (len(bad), bad[:12])


# ---------------------------------------------------------------- os itens das vitrines (Task 18b)

ITEM_TRIS = 1200  # cada item das vitrines (Task 18b)
ITEM_SLACK = 0.25  # o modelo e a caixa do item (a versão em blocos, interiors.ITEMS) a até 25% (no mínimo 0,4 stud)
GOLD_HUE = ((230, 255), (150, 215), (0, 110))  # o dourado: R, G, B (o brilho do Lendário)


def _items_table():
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import interiors
    return interiors


def _part_hex(part):
    """(RRGGBB, material) de uma peça <Rótulo>_<RRGGBB>[_<Material>]."""
    bits = part.split("_")
    return bits[1], (bits[2] if len(bits) > 2 else "")


def test_item_models_stats():
    """models.json: os 26 itens das vitrines (interiors.ITEMS; o modelo é "Item" + nome) do Itens.py, cada um com a Pivot
    no meio do tampo do pedestal (o ponto do LootSpot), até 1.200 triângulos, todas as peças com o rótulo Item (o Model
    que gira: "spin_axes" Item no eixo Y que passa pela Pivot), coloridas (pelo menos 3 cores), na caixa da versão em blocos
    (com folga; a caixa do models.json desce até a Pivot, o fundo do item o teste do Blender confere) e dentro da caixa de
    vidro do pedestal da raridade. Quanto mais raro, mais caprichado: o Lendário tem o dourado de metal (o brilho) e o
    dourado aceso (Neon)."""
    interiors = _items_table()
    stats = rows()
    assert len(interiors.ITEMS) == 26
    for item, spec in interiors.ITEMS.items():
        name = "Item" + item
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Itens)"
        assert row.get("script") == "Itens.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == ITEM_TRIS and row["triangles"] <= ITEM_TRIS, (name, row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert all(p.split("_")[0] == "Item" and len(p.split("_")) in (2, 3) for p in painted), (name, painted)
        assert len({_part_hex(p)[0] for p in painted}) >= 3, (name, "poucas cores", painted)
        spin = {"Item": {"point": [0.0, 0.0, 0.0], "axis": [0.0, 1.0, 0.0]}}
        assert row.get("spin_axes") == spin, (name, row.get("spin_axes"))
        w, h, d = spec["size"]
        lo = (-w / 2, interiors.ITEM_FLOAT, -d / 2)
        hi = (w / 2, interiors.ITEM_FLOAT + h, d / 2)
        for a in range(3):
            slack = max(ITEM_SLACK * (hi[a] - lo[a]), 0.4)
            assert abs(row["max"][a] - hi[a]) <= slack, (name, "xyz"[a], "max", row["max"][a], hi[a])
            if a != 1:
                assert abs(row["min"][a] - lo[a]) <= slack, (name, "xyz"[a], "min", row["min"][a], lo[a])
        assert row["min"][1] == -0.05, (name, "nada abaixo da Pivot (o tampo do pedestal)", row["min"][1])
        cw, ch = interiors.pedestal_of(spec["rarity"])["case"]
        assert row["max"][1] <= ch - 0.15, (name, "bate na tampa da caixa de vidro", row["max"][1])
        for a in (0, 2):
            assert max(-row["min"][a], row["max"][a]) <= cw / 2 - 0.15, (name, "xyz"[a], "fora do vidro")
        if spec["rarity"] == "Lendario":
            def gold(hexa):
                rgb = [int(hexa[k:k + 2], 16) for k in (0, 2, 4)]
                return all(lo_ <= c <= hi_ for c, (lo_, hi_) in zip(rgb, GOLD_HUE))
            assert any(gold(_part_hex(p)[0]) and _part_hex(p)[1] == "Metal" for p in painted), (name, "sem ouro", painted)
            assert any(gold(_part_hex(p)[0]) and _part_hex(p)[1] == "Neon" for p in painted), (name, "sem brilho", painted)


def test_item_models_face_the_front():
    """A frente de cada item que tem frente (a tela do celular, o mostrador do relógio, os olhos do robô...: a peça da cor
    interiors.ITEMS[item]["front"]) fica para -Z, o lado que a âncora vira para a porta da loja."""
    interiors = _items_table()
    stats = rows()
    fronts = {item: spec["front"] for item, spec in interiors.ITEMS.items() if spec["front"]}
    assert len(fronts) >= 8, sorted(fronts)
    for item, color in fronts.items():
        hexa = "".join(f"{c:02X}" for c in color)
        centers = [c for p, c in stats["Item" + item]["part_centers"].items() if p != "Pivot" and _part_hex(p)[0] == hexa]
        assert centers, (item, hexa, sorted(stats["Item" + item]["part_centers"]))
        assert all(c[2] <= -0.1 for c in centers), (item, hexa, centers)


def _itens():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Itens
    return {m.name: m for m in Itens.build()}


def test_item_shells_closed_and_facing_out():
    """Toda forma dos itens é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox não desenha
    o verso, e uma face virada vira um buraco no item. E o Itens está no build_all (o test_every_model_shell_faces_out
    confere de novo)."""
    built = _itens()
    import build_all

    assert "Itens" in build_all.SCRIPTS
    assert set(built) == {"Item" + item for item in _items_table().ITEMS}
    bad = []
    for m in built.values():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                edges = {e for f in island for e in f.edges}
                if any(len(e.link_faces) != 2 for e in edges):
                    bad.append((m.name, g["label"], "aberta", len(island)))
                    continue
                vol = 0.0
                for f in island:
                    vs = [v.co for v in f.verts]
                    for k in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                if vol <= 0:
                    bad.append((m.name, g["label"], "virada", round(vol, 4)))
    assert bad == [], bad[:10]


def test_item_models_spin_inside_the_glass():
    """Girando em volta do eixo Y da Pivot (o Spin), nenhum ponto do item passa da caixa de vidro do pedestal: a distância
    ao eixo fica até a metade da largura de dentro do vidro menos 0,15 (as quinas e o vidro ficam de fora); o item flutua
    acima do anel de luz do tampo (0,2 ou mais acima da Pivot). E o Itens.py montado hoje dá os mesmos itens do
    models.json (e do Roblox)."""
    interiors = _items_table()
    built = _itens()
    stats = rows()
    for item, spec in interiors.ITEMS.items():
        m = built["Item" + item]
        cw, _ = interiors.pedestal_of(spec["rarity"])["case"]
        verts = [v.co for g in m.groups.values() if g["label"] != "Pivot" for v in g["bm"].verts]
        reach = max(math.hypot(c.x, c.z) for c in verts)
        assert reach <= cw / 2 - 0.15, (item, round(reach, 3), cw)
        assert min(c.y for c in verts) >= 0.2, (item, "encosta no anel de luz do tampo", round(min(c.y for c in verts), 3))
        now, row = m.stats(), stats["Item" + item]
        assert now["triangles"] == row["drawn"], row["name"]
        for key in ("parts", "part_centers", "min", "max"):
            assert now[key] == row[key], (item, key)



# Task 35: os bichinhos (Bichinhos.py), que a tela de cada jogador põe (StarterPlayerScripts/Critters): até 1.500 triângulos cada
# (Task 35b: eram 600; o limite de rua e placa, para as formas ficarem redondas), a Pivot no chão, no meio do bicho (a tela põe a
# Pivot no ponto do chão), a frente para -Z e, de altura, o tamanho do desenho
CRITTER_MODELS = {"Pombo": 1.4, "Caranguejo": 1.0, "Cachorro": 2.0, "Gato": 1.7}
CRITTER_TRIS = 1500
CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")


def _critters_config():
    text = open(CONFIG, encoding="utf-8").read()
    return re.search(r"^Config\.Critters = \{(.*?)\n\}", text, re.S | re.M).group(1)


def test_critter_models_stats():
    stats = rows()
    for name, height in CRITTER_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Bichinhos)"
        assert row.get("script") == "Bichinhos.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == CRITTER_TRIS and row["triangles"] <= CRITTER_TRIS, f"{name}: {row['triangles']} triângulos"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 4 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        # o bicho em pé no chão (o fundo é o cubo da Pivot, 0,05 abaixo), no meio em X (simétrico) e pequeno
        assert abs(row["min"][1] + 0.05) <= 1e-6, f"{name}: fundo em y = {row['min'][1]}"
        assert abs(row["min"][0] + row["max"][0]) <= 0.01, f"{name}: torto em X ({row['min'][0]}, {row['max'][0]})"
        assert abs(row["max"][1] - height) <= 0.1 * height, f"{name}: altura {row['max'][1]} (esperado {height})"
        assert row["longest"] <= 3, f"{name}: maior lado {row['longest']}"
    # as asas do pombo: peças só delas (AsaE à esquerda, -X; AsaD à direita, +X), giradas pela tela em volta do eixo Z na
    # dobradiça (o models.json grava; o Config.Critters.Pigeons.Hinge é a da direita)
    pombo = stats["Pombo"]
    assert any(p.startswith("AsaE_") for p in pombo["parts"]) and any(p.startswith("AsaD_") for p in pombo["parts"])
    assert pombo["part_centers"][next(p for p in pombo["parts"] if p.startswith("AsaD_"))][0] > 0.2
    spin = pombo["spin_axes"]
    hinge = [float(v) for v in re.search(r"\bHinge = \{ ([^}]*) \}", _critters_config()).group(1).split(",")]
    assert spin["AsaD"]["point"] == pytest.approx(hinge) and spin["AsaD"]["axis"] == [0, 0, 1]
    assert spin["AsaE"]["point"] == pytest.approx([-hinge[0], hinge[1], hinge[2]]) and spin["AsaE"]["axis"] == [0, 0, 1]
    # o caranguejo é largo (anda de lado, no X) e os bichos dos pedestres compridos (andam para a frente, no Z)
    assert stats["Caranguejo"]["size"][0] > stats["Caranguejo"]["size"][2]
    for name in ("Cachorro", "Gato", "Pombo"):
        assert stats[name]["size"][2] > stats[name]["size"][0], name


def test_pets_fit_the_pedestrian_lane():
    """Task 35: o cachorro e o gato andam AO LADO do dono (CritterRules.PetSpot), como na guia: o meio do bicho a Side da linha da
    pista, pelo menos a meia largura do dono (world.WALK["body"], os ombros do R15), a do bicho mais largo (a caixa do models.json)
    e uma folga; no máximo 0,8 (Ahead) na frente. O gerador mede o lado (world.CRITTERS["pet"]) com o mesmo Side e uma caixa que
    cobre os dois bichos. Atrás do dono (nos trechos bloqueados do meio da pista), o focinho não encosta nele (Heel). Que o bicho
    muda de lugar aos poucos e nunca passa pelo corpo do dono, em toda pista do mapa, é o critters_spec (Lune) que confere."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    sys.path.insert(0, os.path.join(os.path.dirname(AVENIDA), "tools"))
    import world

    pets = re.search(r"^\tPets = \{(.*)\},?$", _critters_config(), re.M).group(1)

    def num(key):
        return float(re.search(rf"\b{key} = ([\d.]+)", pets).group(1))

    stats = rows()
    half = max(max(-stats[n]["min"][0], stats[n]["max"][0]) for n in ("Cachorro", "Gato"))
    long = max(max(-stats[n]["min"][2], stats[n]["max"][2]) for n in ("Cachorro", "Gato"))
    body, gap = world.WALK["body"], 0.1
    assert num("Side") >= body + half + gap - 1e-9, (num("Side"), body, half)
    assert 0 <= num("Ahead") <= 0.8, num("Ahead")
    assert num("Heel") >= body + long + gap - 1e-9, (num("Heel"), long)
    pet = world.CRITTERS["pet"]
    assert pet["side"] == num("Side")
    assert pet["half"][0] >= long and pet["half"][1] >= half, (pet["half"], long, half)


# Task 8a: a gaveta da caixa registradora (art/blender/Caixa.py) é uma peça só dela, "Gaveta_<cor>", numa cavidade do corpo; o
# models.json grava "slide_axes": rótulo -> direção (vetor unitário, espaço do Roblox como desenhado; -Z é a frente) e distância
# em studs (Config.RobberyFX.DrawerOut), para o cliente deslizá-la ao roubar.
def test_caixa_has_drawer_part_and_slide_data():
    row = rows()["Caixa"]
    drawer = [p for p in row["parts"] if p.split("_")[0] == "Gaveta"]
    assert drawer, f"Caixa sem peça Gaveta_... ({row['parts']})"
    assert all(len(p.split("_")) == 2 for p in drawer), drawer
    assert set(row["slide_axes"]) == {"Gaveta"}
    slide = row["slide_axes"]["Gaveta"]
    assert slide["direction"] == [0.0, 0.0, -1.0]  # reto para a frente da caixa (a frente olha para -Z)
    assert slide["distance"] == pytest.approx(0.8)  # Config.RobberyFX.DrawerOut
    assert row["triangles"] <= row["limit"] == 3000
    assert row["size"][0] == pytest.approx(4.0, abs=0.01)  # o jogo escala pelo maior lado (Shops.dressRegister)
    assert row["size"][1] == pytest.approx(3.245, abs=0.01)


# Task 8 (achado da revisão da 8a): a frente da gaveta fechada fica um fio para dentro da frente do corpo (não no mesmo plano,
# que pisca no Roblox), dentro da cavidade (não passa do teto CAV_TOP), e o puxador encosta nela (não fica solto no ar).
def test_caixa_drawer_front_sits_inside_the_cavity():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import bmesh
    import lowpoly as lp
    import Caixa

    shapes = []
    add = lp.Model.add

    def spy(self, label, color, builder, matrix=None, material="", **kw):
        bm = bmesh.new()
        builder(bm, **kw)
        if matrix is not None:
            bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
        xs, ys, zs = zip(*(tuple(v.co) for v in bm.verts))
        shapes.append((label, lp.hexcolor(color), (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))))
        bm.free()
        return add(self, label, color, builder, matrix, material, **kw)

    lp.Model.add = spy
    try:
        Caixa.build()
    finally:
        lp.Model.add = add
    body_front = min(lo[2] for label, _, lo, _ in shapes if label == "Body")
    assert body_front == pytest.approx(-1.25, abs=1e-4)
    plate = [(lo, hi) for label, hexc, lo, hi in shapes if label == "Gaveta" and hexc == lp.hexcolor(Caixa.DRAWER)]
    assert len(plate) == 1, plate
    lo, hi = plate[0]
    assert lo[2] >= body_front + 0.005, f"a frente da gaveta (z {lo[2]:.3f}) no mesmo plano da frente do corpo ({body_front})"
    assert Caixa.CAV_BOTTOM - 1e-6 <= lo[1] and hi[1] <= Caixa.CAV_TOP + 1e-6, f"a frente da gaveta sai da cavidade em y {lo[1], hi[1]}"
    handle = [(hlo, hhi) for label, hexc, hlo, hhi in shapes if label == "Gaveta" and hhi[2] <= lo[2] + 1e-6]
    assert len(handle) == 1, handle
    assert handle[0][1][2] == pytest.approx(lo[2], abs=1e-4), "o puxador encosta na frente da gaveta"
    for label, _, glo, ghi in shapes:
        if label == "Gaveta" and (glo, ghi) != handle[0]:
            assert glo[2] >= body_front + 0.005 - 1e-6, f"peça da gaveta para fora da frente: {glo, ghi}"


# Parte C, Task 7: as peças da farda dos seguranças (art/blender/Fardas.py) e a viatura (Carros.py). Cada peça é feita no
# tamanho de um R15 padrão, com a Pivot no ponto onde ela encosta no membro; o models.json grava o tamanho e o "attach" (o membro
# e o ponto da Pivot no frame dele, no R15 padrão), que a Task 8 lê para soldar e escalar pelo membro de cada segurança.
GEAR_TRIS = 400
POLICE_CAR_TRIS = 1500
R15 = {"Head": (1.2, 1.2, 1.2), "UpperTorso": (2.0, 1.6, 1.0), "RightHand": (1.0, 0.3, 1.0)}
# peça -> (membro, onde a Pivot fica no membro): topo da cabeça, frente do rosto, lado direito (+X) da cabeça, meio do membro
# (o colete veste o tronco inteiro; o cassetete na mão), frente do tronco (-Z), pescoço (o topo do tronco) e costas (+Z)
GEAR_MODELS = {
    "Quepe": ("Head", "top"),
    "Capacete": ("Head", "top"),
    "ChapeuChef": ("Head", "top"),
    "Oculos": ("Head", "front"),
    "Ponto": ("Head", "right"),
    "ColetePolicia": ("UpperTorso", "center"),
    "ColeteFBI": ("UpperTorso", "center"),
    "Distintivo": ("UpperTorso", "front"),
    "Radio": ("UpperTorso", "front"),
    "Avental": ("UpperTorso", "front"),
    "Apito": ("UpperTorso", "top"),
    "Boia": ("UpperTorso", "back"),
    "Cassetete": ("RightHand", "center"),
}
POLICE_MODELS = [*GEAR_MODELS, "Viatura"]


def _on_face(point, size, face):
    """Se o ponto (frame do membro) está na face pedida da caixa do membro (ou no meio dele)."""
    half = [s / 2 for s in size]
    inside = all(abs(c) <= h + 1e-6 for c, h in zip(point, half))
    on = {
        "center": all(abs(c) <= 1e-6 for c in point),
        "top": abs(point[1] - half[1]) <= 1e-6,
        "front": abs(point[2] + half[2]) <= 1e-6,
        "back": abs(point[2] - half[2]) <= 1e-6,
        "right": abs(point[0] - half[0]) <= 1e-6,
    }[face]
    return inside and on


def test_gear_models_stats():
    stats = rows()
    assert len(GEAR_MODELS) == 13
    for name, (part, face) in GEAR_MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Fardas)"
        assert row.get("script") == "Fardas.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == GEAR_TRIS and row["triangles"] <= GEAR_TRIS, f"{name}: {row['triangles']} triângulos"
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert painted and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        # o tamanho de cada peça (a Task 8 lê): no tamanho de um R15 padrão, nem miniatura nem gigante (o R15 tem 4 studs de
        # largura com os braços)
        assert len(row["size"]) == 3 and 0.15 <= row["longest"] <= 4.0, f"{name}: maior lado {row['longest']}"
        # a Pivot no ponto onde a peça encosta no membro
        attach = row.get("attach")
        assert attach, f"{name}: sem \"attach\" no models.json"
        assert attach["part"] == part, f"{name}: encosta em {attach['part']} (esperado {part})"
        assert attach["size"] == pytest.approx(R15[part]), f"{name}: membro {attach['size']} (R15 padrão {R15[part]})"
        assert _on_face(attach["point"], R15[part], face), f"{name}: Pivot em {attach['point']} (esperado: {face} do {part})"


def test_gear_pieces_sit_on_their_limb():
    """A forma de cada peça em volta da Pivot: o que vai no topo da cabeça desce em volta dela (a faixa, a aba), os óculos vão
    para trás pelos lados da cabeça, o que vai na frente do tronco fica na frente (nada entra no tronco), o colete veste o tronco
    inteiro e o cassetete sai da mão."""
    stats = rows()
    for name in ("Quepe", "Capacete", "ChapeuChef"):
        row = stats[name]
        assert row["min"][1] <= -0.2 and row["max"][1] > 0.1, f"{name}: de y {row['min'][1]} a {row['max'][1]}"
        assert row["size"][0] >= 1.2 and row["size"][2] >= 1.2, f"{name}: mais estreito que a cabeça ({row['size']})"
    oculos = stats["Oculos"]
    assert oculos["size"][0] >= 1.2 and oculos["max"][2] >= 0.4, f"Oculos: {oculos['size']}, até z {oculos['max'][2]}"
    for name in ("Distintivo", "Radio"):
        assert stats[name]["max"][2] <= 0.06, f"{name}: entra no tronco (até z {stats[name]['max'][2]})"
    for name in ("ColetePolicia", "ColeteFBI"):
        size = stats[name]["size"]
        assert size[0] >= 2.0 and size[2] >= 1.0, f"{name}: não veste o tronco ({size})"
    assert stats["Cassetete"]["longest"] >= 1.8
    assert stats["Avental"]["min"][1] <= -1.6, "o avental desce até as coxas"


def test_gear_models_are_rounded():
    """No estilo dos bichinhos (sem quina viva): sombra lisa até lp.ORGANIC_ANGLE (65 graus) e nenhuma aresta entre duas faces
    que vire mais que isso (bordas arredondadas, cápsulas e cúpulas)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp
    import Fardas

    built = {m.name: m for m in Fardas.build()}
    assert set(built) == set(GEAR_MODELS), "Fardas.build() faz só as 13 peças (o boneco da foto não vira modelo)"
    sharp = []
    for name, m in built.items():
        assert m.sharp == lp.ORGANIC_ANGLE, f"{name}: sombra lisa até {math.degrees(m.sharp):.0f} graus"
        for g in m.groups.values():
            if g.get("exact"):
                continue  # a Pivot
            bm = g["bm"].copy()
            bm.normal_update()
            n = sum(1 for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > lp.ORGANIC_ANGLE + 1e-3)
            bm.free()
            if n:
                sharp.append((name, g["label"], n))
    assert sharp == [], f"quinas vivas: {sharp}"


def test_vest_letters_come_from_game_text():
    """As letras do colete (POLÍCIA, FBI) são texto do jogo por cima dele (Task 8): o modelo não tem letra nenhuma, nem a cor
    amarela das letras do FBI."""
    stats = rows()
    for name in ("ColetePolicia", "ColeteFBI"):
        labels = {p.split("_")[0].lower() for p in stats[name]["parts"]}
        assert not labels & {"letra", "letras", "texto", "text", "policia", "fbi"}, f"{name}: {stats[name]['parts']}"
    for part in stats["ColeteFBI"]["parts"]:
        if part == "Pivot":
            continue
        hexc, _ = _part_hex(part)
        rgb = [int(hexc[i:i + 2], 16) for i in (0, 2, 4)]
        assert not all(lo <= c <= hi for c, (lo, hi) in zip(rgb, GOLD_HUE)), f"ColeteFBI: peça amarela {part}"
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp
    import Fardas

    used = []
    add = lp.Model.add

    def spy(self, label, color, builder, matrix=None, material="", **kw):
        used.append((self.name, builder.__name__))
        return add(self, label, color, builder, matrix, material, **kw)

    lp.Model.add = spy
    try:
        Fardas.build()
    finally:
        lp.Model.add = add
    assert not [u for u in used if u[1] == "shape_text"], "nenhuma peça da farda desenha letra (shape_text)"
    assert {n for n, _ in used} >= {"ColetePolicia", "ColeteFBI"}


def test_viatura_model_stats():
    row = rows().get("Viatura")
    assert row is not None, "Viatura não está no models.json (rode o build_all.py Carros)"
    assert row.get("script") == "Carros.py"
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert row["limit"] == POLICE_CAR_TRIS and row["triangles"] <= POLICE_CAR_TRIS, f"Viatura: {row['triangles']} triângulos"
    # as duas luzes do giroflex no teto, uma de cada lado, que a tela pisca (acha pelo prefixo Giroflex)
    giro = sorted(p for p in row["parts"] if p.startswith("Giroflex"))
    assert giro == ["Giroflex_285AFF", "Giroflex_FF2828"], giro
    centers = row["part_centers"]
    assert all(centers[p][1] >= 3.5 for p in giro), {p: centers[p] for p in giro}
    assert centers["Giroflex_FF2828"][0] * centers["Giroflex_285AFF"][0] < 0, "uma luz de cada lado"
    # no estilo e no frame dos carros de hoje (props.car em s = 1: frente +Z, chão em y = 0): a mesma pegada, mais alto só
    # pelo giroflex
    (lo, hi) = CAR
    for axis in (0, 2):
        slack = STREET_SLACK * (hi[axis] - lo[axis])
        assert abs(row["min"][axis] - lo[axis]) <= slack and abs(row["max"][axis] - hi[axis]) <= slack, \
            f"Viatura: {'xyz'[axis]} de {row['min'][axis]} a {row['max'][axis]} (carro {lo[axis]} a {hi[axis]})"
    assert abs(row["min"][1] + 0.05) <= 1e-6 and 3.6 <= row["max"][1] <= 4.6, (row["min"][1], row["max"][1])
    # azul-escuro e branco
    colors = [_part_hex(p)[0] for p in row["parts"] if p.split("_")[0] == "Body"]
    rgbs = [[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in colors]
    assert any(b >= 70 and b > r + 30 and r <= 70 and g <= 90 for r, g, b in rgbs), f"Viatura: sem azul-escuro ({colors})"
    assert any(min(c) >= 235 for c in rgbs), f"Viatura: sem branco ({colors})"


def test_police_models_uploaded():
    """Cada peça da farda e a viatura têm ID no Config.Models (o Models carrega em Models3D; a Task 8 solda as peças e a
    âncora Viatura da Task 3 troca o carro de blocos)."""
    config = open(CONFIG, encoding="utf-8").read()
    models = dict(re.findall(r"^\t(\w+) = (\d+),$", config.split("Config.Models = {")[1].split("\n}")[0], re.M))
    for name in POLICE_MODELS:
        assert int(models.get(name, 0)) > 0, f"{name} sem ID no Config.Models (envie com o tools/roblox_assets.py)"


def test_photo_mannequin_is_not_a_model():
    """O boneco R15 da foto (Fardas.boneco) só existe na foto 42_fardas: não vai para o models.json nem para o Config.Models."""
    assert not [n for n in rows() if n.lower().startswith(("boneco", "manequim")) and n != "BonecoNeve"]  # o boneco de neve do Natal
    config = open(CONFIG, encoding="utf-8").read()
    assert not re.search(r"^\t(Boneco(?!Neve)|Manequim)\w* = ", config, re.M)


# ---------------------------------------------------------------- detalhes de parede das lojas (parte E, Task 1)

WALL_DETAILS = ("JanelaLateral", "Calha", "ArCondicionado", "CaixaLuz", "Cartaz")
WALL_DETAIL_TRIS = 600
# a Pivot fica no pé do detalhe, rente à parede: a parede é o plano z = 0 do modelo (a parte que entra na parede fica em
# z de 0 a WALL_EMBED) e o detalhe sai para o -Z (o "Front" do Studio), até WALL_REACH
WALL_EMBED = 0.15
WALL_REACH = 3.0


def test_wall_detail_models_stats():
    """models.json: os 5 detalhes de parede (DetalhesParede.py), cada um com a Pivot no pé, até 600 triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], o fundo rente à parede (z de 0 a 0,15, saindo até 3 studs) e o pé em y = 0; todos com ID."""
    stats = rows()
    models = dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", open(
        os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read(), re.S).group(1), re.M))
    for name in WALL_DETAILS:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py DetalhesParede)"
        assert row.get("script") == "DetalhesParede.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == WALL_DETAIL_TRIS and row["triangles"] <= WALL_DETAIL_TRIS, (name, row["limit"], row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 2 and all(len(p.split("_")) in (2, 3) for p in painted), (name, painted)
        assert abs(row["min"][1]) <= 0.05 + 1e-9, f"{name}: o pé em y = {row['min'][1]}"
        assert 0 <= row["max"][2] <= WALL_EMBED + 1e-6, f"{name}: o fundo em z = {row['max'][2]} (rente à parede)"
        assert -WALL_REACH - 1e-6 <= row["min"][2] <= -0.2, f"{name}: sai até z = {row['min'][2]}"
        assert abs(row["center"][0]) <= 0.05 * max(row["size"][0], 1) + 1e-6, f"{name}: centro {row['center']}"
        assert int(models.get(name, 0)) > 0, f"{name}: envie o modelo (roblox_assets.py --kind model)"
    for name in ("JanelaLateral", "Cartaz"):  # a moldura e o papel se repintam por loja
        labels = {p.split("_")[0] for p in stats[name]["parts"]}
        assert labels & {"Frame", "Poster"}, (name, labels)


def test_wall_detail_models_are_rounded():
    """No estilo dos bichinhos: sombra lisa até lp.ORGANIC_ANGLE e nenhuma aresta entre duas faces que vire mais que isso."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import lowpoly as lp
    import DetalhesParede

    built = {m.name: m for m in DetalhesParede.build()}
    assert set(built) == set(WALL_DETAILS), sorted(built)
    sharp = []
    for name, m in built.items():
        assert m.sharp == lp.ORGANIC_ANGLE, f"{name}: sombra lisa até {math.degrees(m.sharp):.0f} graus"
        for g in m.groups.values():
            if g.get("exact"):
                continue  # a Pivot
            bm = g["bm"].copy()
            bm.normal_update()
            n = sum(1 for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > lp.ORGANIC_ANGLE + 1e-3)
            bm.free()
            if n:
                sharp.append((name, g["label"], n))
    assert sharp == [], f"quinas vivas: {sharp}"


# ---------------------------------------------------------------- a casa por dentro: os cenários 3 e 4 e as peças do cofre

HOME_ROOMS = {"CasaDentro3": "sobrado", "CasaDentro4": "mansao"}
HOME_ROOM_TRIS = 20000  # o salão inteiro com o mundo do lado de fora: só um aparece por vez, e só para quem está dentro
HOME_ROOM_PARTS = 125
HOME_PIECES = {"PedestalTrofeu": 700, "PilhaGrana1": 500, "PilhaGrana2": 500, "PilhaGrana3": 500}
HOME_LAYOUT = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "HomeLayout.luau")
HOME_LAMPS = 8  # as peças Luz_ viram lâmpadas de verdade na tela
# o lugar da máquina de dinheiro (Maquina1 a Maquina15, em X 18,2 e Z -23,5, escala 0,76): livre do piso até 14 de altura. A maior vai até
# X 25,2; daí até a parede, só o relevo dela
HOME_MACHINE = (10.5, 25.1, 0.3, 13.9, -31.0, -16.0)


def _home_layout():
    """O que o HomeLayout.luau reserva: as faixas Clear, os pedestais, a estante, o cofre e as pilhas (x0, x1, z0, z1)."""
    source = open(HOME_LAYOUT, encoding="utf-8").read()
    num = r"(-?[\d.]+)"
    clear = re.search(r"\tClear = \{(.*?)\n\t\}", source, re.S).group(1)
    strips = [tuple(map(float, row)) for row in re.findall(rf"X0 = {num}, X1 = {num}, Z0 = {num}, Z1 = {num}", clear)]
    heroes = [tuple(map(float, row)) for row in re.findall(rf"\{{ {num}, {num} \}}", re.search(r"Heroes = (.*)", source).group(1))]
    piles = [tuple(map(float, row)) for row in re.findall(rf"\{{ {num}, {num} \}}", re.search(r"Piles = (.*?), --|Piles = (.*)", source).group(0))]
    top = float(re.search(r"Heroes = \{ Top = ([\d.]+)", source).group(1))
    vault = tuple(map(float, re.search(rf"Vault = \{{ X = {num}, Z = {num}, Scale = {num}", source).groups()))
    shelf = tuple(map(float, re.search(rf"Shelf = \{{ X = {num}, Z = {num}", source).groups()))
    assert len(strips) >= 3 and len(heroes) == 3 and len(piles) == 4, (strips, heroes, piles)
    return dict(clear=strips, heroes=heroes, piles=piles, top=top, vault=vault, shelf=shelf)


def _cut_by_box(poly, box):
    """O pedaço do polígono dentro da caixa (x0, x1, y0, y1, z0, z1): vazio quando ele não entra nela."""
    for axis in range(3):
        for side, limit in ((1, box[2 * axis]), (-1, box[2 * axis + 1])):
            out = []
            for k, b in enumerate(poly):
                a = poly[k - 1]
                da, db = side * (a[axis] - limit), side * (b[axis] - limit)
                if (da > 0) != (db > 0):
                    t = da / (da - db)
                    out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
                if db > 0:
                    out.append(b)
            poly = out
            if not poly:
                return poly
    return poly


@pytest.fixture(scope="module")
def home_rooms():
    """Os dois salões montados de novo pelo CasaDentroB.py: nome -> [(rótulos do grupo, polígono)]."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import CasaDentroB

    out = {}
    for name, build in HOME_ROOMS.items():
        model = getattr(CasaDentroB, build)()
        assert model.name == name
        out[name] = [(g["label"], [tuple(v.co) for v in face.verts]) for g in model.groups.values() if not g.get("exact") for face in g["bm"].faces]
    return out


def test_home_room_models_stats():
    """models.json: CasaDentro3 e CasaDentro4 (CasaDentroB.py), com a Pivot, até 20 mil triângulos com o mundo de fora, poucas peças, até 8
    lâmpadas, a parede da porta em peças Frente_ e o que se mexe com o ponto e o eixo do giro."""
    stats = rows()
    for name in HOME_ROOMS:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py CasaDentroB)"
        assert row.get("script") == "CasaDentroB.py" and row.get("pivot") is True and "Pivot" in row["parts"], name
        assert row["limit"] == HOME_ROOM_TRIS and row["triangles"] <= HOME_ROOM_TRIS, (name, row["limit"], row["triangles"])
        assert len(row["parts"]) <= HOME_ROOM_PARTS, f"{name}: {len(row['parts'])} peças"
        lamps = {p.rsplit("_", 2)[0] for p in row["parts"] if p.startswith("Luz_")}
        assert 4 <= len(lamps) <= HOME_LAMPS, (name, sorted(lamps))
        assert any(p.startswith("Frente_") for p in row["parts"]), f"{name}: a parede da porta tem de sumir (Frente_)"
        moving = {p.split("_")[0] + "_" + p.split("_")[1] for p in row["parts"] if p.startswith(("Gira", "Balanca"))}
        assert len(moving) >= 3 and moving <= set(row["spin_axes"]), (name, sorted(moving), sorted(row["spin_axes"]))
        assert row["min"][2] < -90 and row["max"][1] > 40, f"{name}: sem o mundo do lado de fora ({row['min']}, {row['max']})"


def test_home_pieces_stats():
    """models.json: o pedestal com o tampo na altura do HomeLayout.Heroes, a redoma (Vidro) e o aro (Neon), e as três pilhas, cada uma maior."""
    stats, layout = rows(), _home_layout()
    for name, limit in HOME_PIECES.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py CasaDentroB)"
        assert row.get("script") == "CasaDentroB.py" and row.get("pivot") is True and "Pivot" in row["parts"], name
        assert row["limit"] == limit and row["triangles"] <= limit, (name, row["limit"], row["triangles"])
        assert -0.1 <= row["min"][1] <= 0.05, f"{name}: o pé em y = {row['min'][1]}"
    parts = stats["PedestalTrofeu"]["parts"]
    assert any(p.startswith("Vidro") for p in parts) and any(p.endswith("_Neon") for p in parts), parts
    assert stats["PedestalTrofeu"]["max"][1] > layout["top"] + 2.5, "a redoma tem de cobrir o troféu"
    volumes = [math.prod(stats[f"PilhaGrana{k}"]["size"]) for k in (1, 2, 3)]
    assert volumes[0] < volumes[1] < volumes[2], volumes


def test_home_rooms_leave_the_way_free(home_rooms):
    """Nenhuma face do cenário nas faixas Clear (acima do palco), em cima dos pedestais, na frente da estante, em volta do cofre, nas pilhas nem no
    lugar da máquina de dinheiro."""
    layout = _home_layout()
    boxes = {}
    for k, (x0, x1, z0, z1) in enumerate(layout["clear"]):
        # do palco para trás, a faixa começa no tampo dele; o último palmo antes da porta é o batente dela
        for a, b, low in ((max(z0, -31.6), min(z1, -1.2), 0.3), (z0, min(z1, -31.6), 1.0)):
            if a < b:
                boxes[f"Clear{k + 1} a partir de {low}"] = (x0, x1, low, 9.5, a, b)
    for k, (x, z) in enumerate(layout["heroes"]):
        boxes[f"pedestal {k + 1}"] = (x - 1.6, x + 1.6, 0.3, 8.0, z - 1.6, z + 1.6)
    for k, (x, z) in enumerate(layout["piles"]):
        boxes[f"pilha {k + 1}"] = (x - 1.3, x + 1.3, 1.0, 4.0, z - 1.3, z + 1.3)
    x, z, scale = layout["vault"]
    boxes["cofre"] = (x - 1.6 * scale, x + 1.6 * scale, 1.0, 0.8 + 3 * scale, z - 1.2 * scale, z + 1.2 * scale)
    x, z = layout["shelf"]
    boxes["estante"] = (x - 0.9, x + 1.5, 0.3, 11.9, z - 4.9, z + 4.9)
    boxes["maquina"] = HOME_MACHINE
    bad = {}
    for name, faces in home_rooms.items():
        for label, poly in faces:
            for where, box in boxes.items():
                if _cut_by_box(poly, box):
                    bad.setdefault((name, where), set()).add(label)
    assert bad == {}, bad


def test_home_rooms_door_wall_disappears(home_rooms):
    """A parede da porta inteira (as faces de pé rentes a z = 0) está em peças Frente_: a tela some com ela quando a câmera recua."""
    for name, faces in home_rooms.items():
        stuck = {label for label, poly in faces if not label.startswith("Frente")
                 and all(z > -0.6 and abs(x) < 25 and 0.5 < y < 19 and z < 1.5 for x, y, z in poly)}
        assert stuck == set(), f"{name}: na parede da porta sem Frente_: {sorted(stuck)}"
        assert any(label.startswith("Frente") for label, _ in faces), name
