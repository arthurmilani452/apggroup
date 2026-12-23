"""Bases em 3D por completo (fase 3, Task 27; spec A.9 item 2, A.10 "Bases: linhas pintadas" e a esteira da parte D).

O que o gerador põe em cada terreno (as linhas pintadas em volta, na cor da base, com o modelo LinhasBase de cantos
redondos; a âncora Treadmill da esteira) e o que o Blender desenha para o PlotBuilder trocar na hora (Cerca1 a Cerca3, a
máquina de dinheiro Farm, a moldura de neon PlacaDono e a esteira Esteira; art/blender/Bases.py). As medidas do
PlotBuilder chegam aqui pelo Lune (art/blender/baselayout.luau: o PlotBuilder de verdade montando as peças em blocos de
cada coisa, no frame dela). Também o corredor da praça até cada base (a pilha de carros do Ferro-Velho saiu do caminho).
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
MODELS_JSON = os.path.join(BLENDER, "out", "models.json")
sys.path.insert(0, os.path.join(AVENIDA, "builder"))
sys.path.insert(0, HERE)

import bases  # noqa: E402
import build  # noqa: E402
import common  # noqa: E402
import plaza  # noqa: E402
from decor import OVERLAY  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _corners, _kids, _name, _pos, _prop, _size, _walk  # noqa: E402

RUNTIME = ("Cerca1", "Cerca2", "Cerca3", "Farm", "PlacaDono") + tuple(f"{kind}{n}" for kind in ("Esteira", "Maquina") for n in range(1, 16))  # o PlotBuilder troca na hora
EPS = 1e-3


def _lune():
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    return lune


_LAYOUT = {}


def _layout():
    """O JSON do baselayout.luau: as medidas do Config.PlotLook e as peças em blocos de cada coisa do PlotBuilder, no frame
    dela (as do lugar gerado: rode o build.py antes)."""
    if "data" not in _LAYOUT:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "baselayout.json")
            subprocess.run([_lune(), "run", os.path.join(BLENDER, "baselayout.luau"), os.path.dirname(AVENIDA), out],
                           check=True, capture_output=True)
            with open(out, encoding="utf-8") as f:
                _LAYOUT["data"] = json.load(f)
    return _LAYOUT["data"]


def _rows():
    with open(MODELS_JSON, encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_WS = {}


def _ws(tmp_path):
    if "ws" not in _WS:
        root = ET.parse(build.build(str(tmp_path / "bases.rbxlx"))).getroot()
        _WS["ws"] = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    return _WS["ws"]


def _plots(tmp_path):
    return {i: _kids(_kids(_ws(tmp_path))["Plots"])[f"Plot{i}"] for i in range(1, 8)}


def _cf(item):
    cf = _prop(item, "CFrame")
    p = [float(cf.find(c).text) for c in "XYZ"]
    r = [float(cf.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
    return p, r


def _to_plot(plot, x, z):
    """(x, z) do mundo no frame do terreno (u = tangente, w = frente, a peça Anchors)."""
    (ax, _, az), r = _cf(_kids(plot)["Anchors"])
    dx, dz = x - ax, z - az
    return dx * r[0] + dz * r[6], dx * r[2] + dz * r[8]


def _footprint_uw(plot, item):
    """Caixa (u0, u1, w0, w1) de uma peça no frame do terreno."""
    pts = [_to_plot(plot, c[0], c[2]) for c in _corners(item)]
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)


def _ys(item):
    ys = [c[1] for c in _corners(item)]
    return min(ys), max(ys)


def _color(item):
    v = int(_prop(item, "Color3uint8").text)
    return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


def _flag(item, name, default=True):
    el = _prop(item, name)
    return default if el is None else el.text == "true"


# ---------------------------------------------------------------- cores e linhas pintadas (spec A.10)

def test_base_colors_match_config():
    """A cor de cada terreno é uma lista só: o gerador (bases.COLORS: estacas e linhas) e o PlotBuilder
    (Config.PlotLook.Colors: o neon da placa do dono) usam a mesma, na ordem dos terrenos."""
    look = _layout()["look"]
    assert [tuple(c) for c in look["Colors"]] == [tuple(c) for c in bases.COLORS]
    assert len(bases.COLORS) == len(common.MAP["PlotAngles"]) == 7


def test_stakes_keep_the_base_color(tmp_path):
    for i, plot in _plots(tmp_path).items():
        stakes = [p for p in plot.findall("Item") if _name(p) == "Stake"]
        assert len(stakes) == 4 and {_color(s) for s in stakes} == {bases.COLORS[i - 1]}, i


def test_border_lines_painted_around_each_base(tmp_path):
    """Cada terreno tem o Model Lines: a âncora do LinhasBase (Color_Linha = a cor da base, no centro do terreno, no chão
    das camadas finas, girada como o terreno) e as faixas em blocos (sem modelo, nada some): finas, na cor exata da base,
    sem colisão, toque, consulta nem sombra, entre o terreno (TERRAIN Top) e os pisos da base (que começam em world.TOP),
    dentro do terreno, sem passar por baixo do caminho, do pátio da casa nem da terra da farm."""
    import world

    for i, plot in _plots(tmp_path).items():
        kids = _kids(plot)
        assert "Lines" in kids, i
        lines = kids["Lines"]
        attrs = _attrs(lines)
        assert attrs.get("Model3D") == "LinhasBase", attrs
        assert attrs.get("Color_Linha") == bases.COLORS[i - 1], attrs
        ghost = _kids(lines)["Anchor"]
        gx, gy, gz = _pos(ghost)
        cx, _, cz = _pos(kids["Anchors"])
        assert abs(gx - cx) < EPS and abs(gz - cz) < EPS and abs(gy - OVERLAY) < EPS, (i, _pos(ghost))
        (_, _, _), gr = _cf(ghost)
        (_, _, _), ar = _cf(kids["Anchors"])
        assert all(abs(a - b) < 1e-4 for a, b in zip(gr, ar)), i  # o giro do terreno
        strips = [p for p in lines.findall("Item") if p.get("class") in PART_CLASSES and _name(p) == "Line"]
        assert len(strips) == len(bases.line_strips()), (i, len(strips))
        pads = [_footprint_uw(plot, kids[n]) for n in ("Walk", "HousePad", "FarmPad", "TreadPad")]
        got = []
        for s in strips:
            assert _color(s) == bases.COLORS[i - 1], i
            assert not _flag(s, "CanCollide") and not _flag(s, "CanQuery") and not _flag(s, "CanTouch"), i
            assert not _flag(s, "CastShadow"), i
            y0, y1 = _ys(s)
            assert abs(y0 - OVERLAY) < EPS and abs(y1 - y0 - bases.LINES["thick"]) < EPS, (i, y0, y1)
            assert y1 < world.TOP - 0.005 and y0 > common.TERRAIN["Top"] + 0.05, (i, y0, y1)
            u0, u1, w0, w1 = _footprint_uw(plot, s)
            got.append((round(u0, 3), round(u1, 3), round(w0, 3), round(w1, 3)))
            assert abs(u0) <= 30 and abs(u1) <= 30 and abs(w0) <= 35 and abs(w1) <= 35, (i, u0, u1, w0, w1)
            for p0, p1, q0, q1 in pads:  # não passa por baixo de piso nenhum (cintilaria de longe)
                assert u1 <= p0 + EPS or u0 >= p1 - EPS or w1 <= q0 + EPS or w0 >= q1 - EPS, (i, (u0, u1, w0, w1), (p0, p1, q0, q1))
        want = sorted(tuple(round(v, 3) for v in r) for r in bases.line_strips())
        assert sorted(got) == want, i


def test_border_line_strips_leave_the_walkway_and_stay_inside():
    """As faixas: um retângulo com a frente aberta no caminho do portão (largura do Walk mais folga), recuado da borda (os
    cercados ficam na borda) e com a frente atrás do portão."""
    L = bases.LINES
    strips = bases.line_strips()
    width = L["width"]
    for u0, u1, w0, w1 in strips:
        assert min(u1 - u0, w1 - w0) == pytest.approx(width)
        assert max(abs(u0), abs(u1)) <= 30 - L["inset"] + EPS and w0 >= -35 + L["inset"] - EPS and w1 <= L["front"] + EPS
        if w0 > 0 and w1 - w0 < 1:  # a frente
            assert u1 <= -L["gap"] + EPS or u0 >= L["gap"] - EPS
    assert L["gap"] >= 4.0 + 0.3  # o caminho (Walk) tem 8 de largura
    assert L["front"] <= 34 - 0.5 - 1.0  # 1 stud antes do portão (Gate, z = 34, espessura Wall)


# ---------------------------------------------------------------- esteira: a âncora

def test_treadmill_anchor_in_every_base(tmp_path):
    """A âncora Treadmill (onde o PlotBuilder monta a esteira) fica igual em todo terreno, no lugar do Config (o lugar
    antigo, sem a âncora, usa o Config), do outro lado do caminho em frente à máquina de dinheiro."""
    data = _layout()
    at = data["look"]["Treadmill"]["At"]
    assert tuple(at) == bases.TREADMILL
    for i, plot in _plots(tmp_path).items():
        anchors = _kids(_kids(plot)["Anchors"])
        assert "Treadmill" in anchors, i
        cf = _prop(anchors["Treadmill"], "CFrame")
        x, y, z = (float(cf.find(c).text) for c in "XYZ")
        assert (x, y, z) == (bases.TREADMILL[0], 0.0, bases.TREADMILL[1]), (i, x, y, z)
    farm = data["anchors"]["Farm"]
    assert (farm[0], farm[2]) == bases.MINT and at[0] > 4 > -4 > farm[0] and at[1] == farm[2]


def test_treadmill_and_owner_sign_fit_the_base():
    """As peças em blocos da esteira e da placa do dono ficam dentro das linhas pintadas e fora do caminho do portão, da
    farm e da casa; a lona da esteira tem lugar para correr e a placa da esteira (parte D) fica em cima do painel."""
    data = _layout()
    strips = bases.line_strips()
    inner_u = min(abs(u) for r in strips for u in r[:2] if abs(u) > 20)
    for key in ("treadmill", "sign"):
        fx, _, fz = data[key]["frame"]
        for b in data[key]["blocks"]:
            hx, hz = _half_xz(b)
            u0, u1 = fx + b["pos"][0] - hx, fx + b["pos"][0] + hx
            w0, w1 = fz + b["pos"][2] - hz, fz + b["pos"][2] + hz
            assert -inner_u < u0 and u1 < inner_u, (key, b["name"], u0, u1)
            if b["pos"][1] - b["size"][1] / 2 < 6:  # o que fica na altura de quem anda
                assert u1 <= -4.0 or u0 >= 4.0, (key, b["name"], "no caminho")  # o Walk tem 8 de largura
            assert w0 > -2.0, (key, b["name"], "na casa")
            assert not (u1 > -27 and u0 < -13 and w1 > -1 and w0 < 17), (key, b["name"], "na farm")
    T = data["look"]["Treadmill"]
    belt = next(b for b in data["treadmill"]["blocks"] if b["name"] == "Belt")
    assert belt["solid"] and belt["size"][0] >= 8.5 and belt["size"][2] >= 4.5  # quem corre cabe
    assert belt["pos"][1] + belt["size"][1] / 2 == pytest.approx(T["Belt"]["Top"])
    sp = data["treadmill"]["signPoint"]
    console = next(b for b in data["treadmill"]["blocks"] if b["name"] == "Console")
    assert console["solid"] and sp[1] > console["pos"][1] + console["size"][1] / 2 + 0.5


def _half_xz(b):
    r, s = b["rot"], b["size"]
    hx = abs(r[0]) * s[0] / 2 + abs(r[1]) * s[1] / 2 + abs(r[2]) * s[2] / 2
    hz = abs(r[6]) * s[0] / 2 + abs(r[7]) * s[1] / 2 + abs(r[8]) * s[2] / 2
    return hx, hz


# ---------------------------------------------------------------- corredor da praça até cada base (carregado da Task 26)

def _hull(pts):
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _seg_point(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)


def _crosses(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return o(c, d, a) * o(c, d, b) < 0 and o(a, b, c) * o(a, b, d) < 0


def _seg_polygon(poly, a, b):
    """Distância (no chão) do segmento ab ao polígono convexo; -1 se cruza ou entra nele."""
    n = len(poly)
    inside = all((poly[(k + 1) % n][0] - poly[k][0]) * (a[1] - poly[k][1]) - (poly[(k + 1) % n][1] - poly[k][1]) * (a[0] - poly[k][0]) > 0
                 for k in range(n))
    if inside or any(_crosses(a, b, poly[k], poly[(k + 1) % n]) for k in range(n)):
        return -1.0
    d = min(_seg_point(v, a, b) for v in poly)
    return min([d] + [_seg_point(e, poly[k], poly[(k + 1) % n]) for k in range(n) for e in (a, b)])


def test_plaza_to_base_corridors_clear(tmp_path):
    """A linha reta do chafariz até a frente de cada base (o caminho de pedra) não chega a menos de CORRIDOR_CLEAR de
    nenhuma Hitbox que se esbarra andando (fundo abaixo de 6 studs): quem corre em linha reta da praça para casa não
    engancha em nada (a pilha de carros amassados do Ferro-Velho, Task 26, raspava a linha da base de 240 graus)."""
    hits = [i for i in _walk(_ws(tmp_path)) if i.get("class") in PART_CLASSES and _name(i) == "Hitbox" and _ys(i)[0] < 6]
    assert len(hits) > 100
    r0 = plaza.FOUNTAIN["basin"][0] / 2 + 0.5  # a borda do chafariz (a Hitbox dele fica no meio da praça)
    r1 = common.MAP["PlotRadius"] - common.MAP["PlotDepth"] / 2
    worst = {}
    polys = []
    for h in hits:
        shape = _prop(h, "shape")
        if shape is not None and int(shape.text) == common.CYL:  # cilindro em pé (swap.hitbox round_): o círculo
            x, _, z = _pos(h)
            r = _size(h)[1] / 2
            polys.append((h, [(x + r * math.cos(k * math.pi / 12), z + r * math.sin(k * math.pi / 12)) for k in range(24)]))
        else:
            polys.append((h, _hull([(c[0], c[2]) for c in _corners(h)])))
    for ang in common.MAP["PlotAngles"]:
        th = math.radians(ang)
        a, b = (r0 * math.cos(th), r0 * math.sin(th)), (r1 * math.cos(th), r1 * math.sin(th))
        for h, poly in polys:
            d = _seg_polygon(poly, a, b)
            if d < worst.get(ang, (math.inf,))[0]:
                worst[ang] = (d, _pos(h))
    bad = {ang: w for ang, w in worst.items() if w[0] < bases.CORRIDOR_CLEAR}
    assert bad == {}, bad


def test_junk_pile_and_its_cars_moved_together():
    """A pilha de carros amassados (a Hitbox, plaza.PILE) foi 1,5 stud para -x, e os carros do FerroVelho (Carros_...)
    foram junto: o centro de cada MeshPart Carros_ fica na Hitbox."""
    assert plaza.PILE["center"] == (7.35, -2.1)
    row = _rows()["FerroVelho"]
    (cx, cz), (sx, _, sz) = plaza.PILE["center"], plaza.PILE["size"]
    cars = {k: v for k, v in row["part_centers"].items() if k.startswith("Carros_")}
    assert cars
    for name, (x, _, z) in cars.items():
        assert abs(x - cx) <= sx / 2 and abs(z - cz) <= sz / 2, (name, x, z)


# ---------------------------------------------------------------- os modelos do Blender (art/blender/Bases.py)

def test_bases_models_stats():
    """models.json: Cerca1..3, Farm, PlacaDono, Esteira e LinhasBase do Bases.py, com a Pivot, no limite enxuto de cada um
    (bases.TRIS: as bases contam 7 vezes no orçamento por vista), peças <Rótulo>_<RRGGBB>[_<Material>] e os rótulos que o
    PlotBuilder procura: Portao (as folhas do portão viram filhas da peça Gate), Tela (o alambrado, translúcida), Rolo e
    Nota (as peças que se mexem da Farm, no ponto e no eixo do Config), Neon (a moldura, na cor da base), Linha (repintada
    pela âncora)."""
    stats = _rows()
    moving = _layout()["look"]["Machine"]["Moving"]
    for name, limit in bases.TRIS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Bases)"
        assert row.get("script") == "Bases.py", (name, row.get("script"))
        assert row.get("pivot") is True and "Pivot" in row["parts"], name
        assert row["limit"] == limit and row["triangles"] <= limit, (name, row["triangles"], limit)
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert painted and all(len(p.split("_")) in (2, 3) and re.fullmatch(r"[0-9A-F]{6}", p.split("_")[1]) for p in painted), (name, painted)
    labels = {name: {p.split("_")[0] for p in stats[name]["parts"]} for name in bases.TRIS}
    for n in (1, 2, 3):
        assert "Portao" in labels[f"Cerca{n}"], labels[f"Cerca{n}"]
    assert "Tela" in labels["Cerca2"]
    assert {"Rolo", "Nota"} <= labels["Farm"]
    axes = stats["Farm"]["spin_axes"]
    assert set(axes) == set(moving)
    for label, mv in moving.items():
        assert axes[label]["point"] == pytest.approx(mv["Point"], abs=1e-3), label
        n = math.sqrt(sum(a * a for a in mv["Axis"]))
        assert axes[label]["axis"] == pytest.approx([a / n for a in mv["Axis"]], abs=1e-4), label
    assert any(p.startswith("Neon_") and p.endswith("_Neon") for p in stats["PlacaDono"]["parts"])
    assert labels["LinhasBase"] == {"Linha", "Borda", "Pivot"}
    assert any(p.endswith("_Neon") for p in stats["Esteira"]["parts"])


def test_bases_budget_per_base_is_lean():
    """O que cada base acrescenta no pior caso (a cerca mais pesada, 3 máquinas, a placa, a esteira e as linhas) fica
    enxuto: até 3.150 triângulos (a folga que a vista da zona 1 tinha antes da R-A16d, 500.000 com 6 bases à vista; o teto
    da vista é o test_swap_triangle_budget, e os modelos continuam enxutos)."""
    stats = _rows()
    per_base = max(stats[f"Cerca{n}"]["triangles"] for n in (1, 2, 3)) + bases.FARM_MACHINES_MAX * stats["Farm"]["triangles"] \
        + stats["PlacaDono"]["triangles"] + stats["Esteira"]["triangles"] + stats["LinhasBase"]["triangles"]
    assert per_base <= 3150, per_base
    assert bases.FARM_MACHINES_MAX == max(row["Count"] for row in _layout()["look"]["FarmMachines"])


def test_bases_script_in_build_all():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import build_all

    assert "Bases" in build_all.SCRIPTS


_BUILT = {}


def _models():
    pytest.importorskip("bpy")
    if "m" not in _BUILT:
        sys.path.insert(0, BLENDER)
        import Bases

        _BUILT["m"] = {m.name: m for m in Bases.build()}
    return _BUILT["m"]


def _verts(m, labels=None):
    return [v.co for g in m.groups.values() if g["label"] != "Pivot" and (labels is None or g["label"] in labels)
            for v in g["bm"].verts]


def _box(cos):
    return [min(c[i] for c in cos) for i in range(3)], [max(c[i] for c in cos) for i in range(3)]


def _block_box(blocks, names=None):
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for b in blocks:
        if names is not None and b["name"] not in names:
            continue
        r, s = b["rot"], b["size"]
        for a in range(3):
            ext = abs(r[3 * a]) * s[0] / 2 + abs(r[3 * a + 1]) * s[1] / 2 + abs(r[3 * a + 2]) * s[2] / 2
            lo[a] = min(lo[a], b["pos"][a] - ext)
            hi[a] = max(hi[a], b["pos"][a] + ext)
    return lo, hi


def test_fence_models_follow_the_collision_line():
    """Cada Cerca<n> fica dentro do terreno (só a casca do muro passa 0,05 da borda, embrulhando o muro em blocos), chega
    na linha do cercado dos 4 lados, tem a altura do cercado em blocos e o portão (Portao) no vão do Gate; o muro (3)
    embrulha as caixas do muro em blocos (que ficam quase invisíveis, colidindo) por fora e por dentro."""
    data = _layout()
    models = _models()
    pw, pd = data["plot"]["width"], data["plot"]["depth"]
    for fence in data["fences"]:
        n = fence["level"]
        m = models[f"Cerca{n}"]
        lo, hi = _box(_verts(m))
        assert lo[0] >= -pw / 2 - 0.06 and hi[0] <= pw / 2 + 0.06 and lo[2] >= -pd / 2 - 0.06 and hi[2] <= pd / 2 + 0.06, (n, lo, hi)
        blo, bhi = _block_box(fence["blocks"], {"FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR"})
        for a in (0, 2):
            assert lo[a] <= blo[a] + 0.6 and hi[a] >= bhi[a] - 0.6, (n, "xyz"[a], lo, hi, blo, bhi)
        h = data["look"]["FenceHeight"][n - 1]
        assert h - 0.5 <= hi[1] <= h + 3.0, (n, hi[1], h)
        gate = next(b for b in fence["gate"] if b["name"] == "Gate")
        glo, ghi = _box(_verts(m, {"Portao"}))
        gx0, gx1 = gate["pos"][0] - gate["size"][0] / 2, gate["pos"][0] + gate["size"][0] / 2
        assert glo[0] >= gx0 - 0.3 and ghi[0] <= gx1 + 0.3, (n, glo, ghi, gx0, gx1)
        assert abs((glo[2] + ghi[2]) / 2 - gate["pos"][2]) <= 0.4 and ghi[1] <= h + 1.0, (n, glo, ghi)
    wall = models["Cerca3"]
    body = _verts(wall, {"Muro"})
    fence3 = next(f for f in data["fences"] if f["level"] == 3)
    for b in fence3["blocks"]:
        if b["name"] not in ("FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR"):
            continue
        hx, hz = _half_xz(b)
        x, z = b["pos"][0], b["pos"][2]
        # os cantos da casca do modelo em volta da peça (no eixo fino dela)
        if b["name"] in ("FenceL", "FenceR"):
            near = [c for c in body if abs(c.x - x) < 0.8 and abs(c.z - z) <= hz + 0.1]
            assert min(c.x for c in near) <= x - hx - 0.049 and max(c.x for c in near) >= x + hx + 0.049, b["name"]
        else:
            near = [c for c in body if abs(c.z - z) < 0.8 and abs(c.x - x) <= hx + 0.1]
            assert min(c.z for c in near) <= z - hz - 0.049 and max(c.z for c in near) >= z + hz + 0.049, b["name"]
        assert min(c.y for c in near) <= b["pos"][1] - b["size"][1] / 2 + 0.01 and max(c.y for c in near) >= b["pos"][1] + b["size"][1] / 2 + 0.049


def test_farm_model_moving_parts_and_size():
    """A Farm cabe em volta da máquina em blocos (a base e o corpo ficam colidindo, quase invisíveis): o corpo do modelo
    embrulha o corpo em blocos; o Rolo é só dele (nenhuma outra peça na mesma MeshPart) e gira em volta do próprio centro
    (o centro da caixa no eixo do Config); a Nota sai da fenda para a bandeja (o ponto da Nota na frente do corpo)."""
    data = _layout()
    m = _models()["Farm"]
    moving = data["look"]["Machine"]["Moving"]
    for label in moving:
        groups = [g for g in m.groups.values() if label in g["labels"]]
        assert groups and all(g["labels"] == {label} for g in groups), label
    rolo = moving["Rolo"]
    cos = _verts(m, {"Rolo"})
    lo, hi = _box(cos)
    p, a = rolo["Point"], rolo["Axis"]
    off = [(lo[i] + hi[i]) / 2 - p[i] for i in range(3)]
    along = sum(off[i] * a[i] for i in range(3))
    assert math.sqrt(sum((off[i] - a[i] * along) ** 2 for i in range(3))) <= 0.05, off
    blo, bhi = _block_box(data["machine"]["blocks"], {"Body"})
    corpo = _verts(m, {"Corpo"})
    clo, chi = _box(corpo)
    assert clo[0] <= blo[0] - 0.04 and chi[0] >= bhi[0] + 0.04 and clo[2] <= blo[2] - 0.04 and chi[2] >= bhi[2] + 0.04
    alo, ahi = _box(_verts(m))
    tlo, thi = _block_box(data["machine"]["blocks"])
    for i in range(3):
        assert alo[i] >= tlo[i] - 0.6 and ahi[i] <= thi[i] + 0.6, ("xyz"[i], alo, ahi, tlo, thi)
    nota = moving["Nota"]
    assert nota["Point"][0] >= bhi[0] - 0.1 and nota["Axis"][0] > 0 and nota["Axis"][1] < 0  # sai da frente, para baixo


def test_owner_sign_model_frames_the_name():
    """A PlacaDono no frame da placa (no chão, embaixo do ponto Sign, Back atrás dele): só a moldura de neon (Neon) e a
    estrela, flutuando em volta do ponto Sign (fix da Task 27: sem postes, que enfeiavam a base na frente das janelas), toda
    atrás dele (a placa com o nome, da tela, fica por cima e não é cortada pela moldura de frente), no lugar da moldura em
    blocos."""
    data = _layout()
    m = _models()["PlacaDono"]
    S = data["look"]["OwnerSign"]
    sign = data["anchors"]["Sign"]
    fx, _, fz = data["sign"]["frame"]
    point = (sign[0] - fx, sign[1], sign[2] - fz)
    neon = _verts(m, {"Neon"})
    lo, hi = _box(neon)
    assert lo[0] <= point[0] - 4 and hi[0] >= point[0] + 4 and lo[1] < point[1] - 2 and hi[1] > point[1] + 2, (lo, hi)
    assert hi[2] <= point[2] - 0.2, (hi[2], point)
    blo, bhi = _block_box(data["sign"]["blocks"])
    for i in range(3):
        assert abs(lo[i] - blo[i]) <= 0.15 and abs(hi[i] - bhi[i]) <= 0.15, ("xyz"[i], lo, hi, blo, bhi)
    labels = {g["label"] for g in m.groups.values()}
    assert labels == {"Neon", "Estrela", "Pivot"}, labels  # sem postes
    alo, ahi = _box(_verts(m))
    assert alo[1] >= S["Bottom"] - 0.5 and ahi[1] <= S["Top"] + 2.5, (alo, ahi)  # flutua: nada até o chão


def test_owner_sign_has_no_colliding_part():
    """A placa do dono flutua e não segura ninguém nem tiro: nenhuma peça em blocos dela colide (nem postes, que saíram)."""
    rows = _layout()["sign"]["blocks"]
    assert rows and not [b for b in rows if b["solid"]], [b["name"] for b in rows if b["solid"]]
    assert {b["name"] for b in rows} == {"SignFrame"}


def test_treadmill_model_room_to_run():
    """A Esteira: a lona (Lona) cobre a lona em blocos (onde se pisa, colidindo quase invisível) por cima, sem nada em cima
    dela no meio (lugar para o jogador correr: só as alças, perto do painel); o painel fica na frente (-X) e o lugar da
    placa (parte D) fica livre."""
    data = _layout()
    m = _models()["Esteira"]
    T = data["look"]["Treadmill"]
    belt = next(b for b in data["treadmill"]["blocks"] if b["name"] == "Belt")
    lona = _verts(m, {"Lona"})
    lo, hi = _box(lona)
    top = T["Belt"]["Top"]
    assert top + 0.015 <= hi[1] <= top + 0.08, hi[1]
    bx0, bx1 = belt["pos"][0] - belt["size"][0] / 2, belt["pos"][0] + belt["size"][0] / 2
    assert lo[0] <= bx0 + 0.6 and hi[0] >= bx1 - 0.6, (lo, hi, bx0, bx1)
    run_x0 = T["Belt"]["X0"] + 2.6  # depois das alças
    above = [c for c in _verts(m) if run_x0 < c.x < bx1 and abs(c.z) < T["Belt"]["Half"] - 0.6 and c.y > top + 0.1]
    assert above == [], above[:5]
    sp = data["treadmill"]["signPoint"]
    near_sign = [c for c in _verts(m) if math.dist((c.x, c.y, c.z), sp) < 1.0]
    assert near_sign == []
    alo, ahi = _box(_verts(m))
    tlo, thi = _block_box(data["treadmill"]["blocks"])
    for i in (0, 2):
        assert alo[i] >= tlo[i] - 1.0 and ahi[i] <= thi[i] + 1.0, ("xyz"[i], alo, ahi, tlo, thi)


def test_lines_model_rounded_ring():
    """O LinhasBase: a faixa (Linha, repintada na cor da base) no frame da âncora, plana no lado de cima das faixas em blocos
    (y = thick), no mesmo retângulo delas, com os cantos redondos (nada no canto vivo) e a frente aberta no caminho; as
    bordas brancas (Borda) de `edge` de cada lado (a faixa aparece até no gramado verde)."""
    m = _models()["LinhasBase"]
    L = bases.LINES
    core = _verts(m, {"Linha"})
    lo, hi = _box(core)
    strips = bases.line_strips()
    u0, u1 = min(r[0] for r in strips), max(r[1] for r in strips)
    w0, w1 = min(r[2] for r in strips), max(r[3] for r in strips)
    assert lo[0] == pytest.approx(u0, abs=0.01) and hi[0] == pytest.approx(u1, abs=0.01)
    assert lo[2] == pytest.approx(w0, abs=0.01) and hi[2] == pytest.approx(w1, abs=0.01)
    edge = _verts(m, {"Borda"})
    elo, ehi = _box(edge)
    e = L["edge"]
    assert elo[0] == pytest.approx(u0 - e, abs=0.01) and ehi[0] == pytest.approx(u1 + e, abs=0.01)
    assert elo[2] == pytest.approx(w0 - e, abs=0.01) and ehi[2] == pytest.approx(w1 + e, abs=0.01)
    assert all(abs(c.y - L["thick"]) < 1e-4 for c in core + edge)
    for cu, cw in ((u0, w0), (u1, w0), (u0, w1), (u1, w1)):
        assert min(math.hypot(c.x - cu, c.z - cw) for c in core) >= L["radius"] * (math.sqrt(2) - 1) - 0.05, (cu, cw)
    assert not [c for c in core + edge if abs(c.x) < L["gap"] - 0.01 and c.z > 0]


def test_bases_models_closed_and_facing_out():
    """Toda forma fechada dos modelos das bases tem as faces para fora (o Roblox não desenha o verso)."""
    from test_blender_models import _islands

    bad = []
    for m in _models().values():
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
                    bad.append((m.name, g["label"]))
    assert bad == []
    ring = [g for g in _models()["LinhasBase"].groups.values() if g["label"] in ("Linha", "Borda")]
    assert len(ring) == 2
    for g in ring:
        g["bm"].normal_update()
        assert g["bm"].faces and all(f.normal.y > 0.99 for f in g["bm"].faces)  # plana, para cima (o Roblox não desenha o verso)


# ---------------------------------------------------------------- prévia (plots.luau)

def test_preview_bases_carry_the_runtime_models(tmp_path):
    """O plots.luau (pelo export.py) monta as bases com os modelos do PlotBuilder quando o FBX existe (Cerca<n>, Farm,
    PlacaDono, Esteira1..15): cada um vira uma troca no frame onde o PlotBuilder o pôs (o mesmo formato das âncoras); a Farm leva
    a cor de nada (as cores são do desenho), a PlacaDono leva Color_Neon = a cor da base."""
    place = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
    script = os.path.join(AVENIDA, "tools", "preview", "plots.luau")
    fbx = tmp_path / "fbx"
    fbx.mkdir()
    for name in RUNTIME:
        (fbx / f"{name}.fbx").write_bytes(b"")
    out = tmp_path / "plots.json"
    subprocess.run([_lune(), "run", script, place, str(out), str(fbx)], check=True, capture_output=True)
    data = json.loads(out.read_text())
    by = {}
    for s in data["swaps"]:
        by.setdefault(s["name"], []).append(s)
    plots = {p["index"]: p for p in data["plots"]}
    fences = sorted(p["fence"] for p in plots.values() if p["fence"] > 0)
    assert sorted(int(s["name"][5:]) for n in ("Cerca1", "Cerca2", "Cerca3") for s in by.get(n, [])) == fences
    # a máquina de dinheiro: uma por base, a do nível dela (as pequenas só entram sem o modelo grande)
    assert "Farm" not in by and sorted(int(s["name"][7:]) for s in data["swaps"] if s["name"].startswith("Maquina")) == sorted(p["farm"] for p in plots.values())
    assert len(by.get("PlacaDono", [])) == len(plots) and sum(len(by.get(f"Esteira{n}", [])) for n in range(1, 16)) == len(plots)
    # cada terreno com a esteira do nível dele (LEVELS do plots.luau: 0, 5, 9, 12, 80, 40 e 3)
    assert {s["name"] for s in data["swaps"] if s["name"].startswith("Esteira")} == {"Esteira1", "Esteira2", "Esteira3", "Esteira8", "Esteira15"}
    for s in by["PlacaDono"]:
        i = int(s["model"].split("/")[0][4:])
        assert s["colors"] == {"Neon": "%02X%02X%02X" % bases.COLORS[i - 1]}, s
