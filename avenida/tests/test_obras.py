"""Zonas em obras caprichadas (fase 3, Task 33; spec A.9 item 9): o canteiro das zonas fechadas (world.construction: o
guindaste, o andaime, o prédio em obra, o monte de terra e o tapume, no lugar da placa EM BREVE) e os cones e cavaletes da
frente da barreira (BarrierCones) viram âncoras dos modelos do Blender (art/blender/Obras.py; as medidas em
builder/obras.py), no lugar e no tamanho dos blocos de hoje, sorteando o mesmo que antes (o mapa é semeado). O tapume leva a
arte da zona que vem (art/obras/make.py, no Shared/AssetIds) numa chapa visível, e os operários parados de capacete ficam no
alto de cada andaime e do lado dos tapumes. Nada das obras colide, a não ser a Hitbox dos operários.

Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Obras)."""
import importlib.util
import math
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import common  # noqa: E402
import estica  # noqa: E402
import obras  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
from decor import FLOOR, SIDEWALK, D  # noqa: E402
from test_blender_models import BLENDER, _edge_points, _in_hitbox, _islands, rows  # noqa: E402
from test_builder import CONFIG, PART_CLASSES, _attrs, _box, _corners, _flag, _kids, _name, _parts, _pos, _prop, _size, _walk  # noqa: E402
from test_construcoes import _anchor_box, _color, _geom, _isolated, _parts_of  # noqa: E402

ART_DIR = os.path.join(HERE, "..", "art", "obras")
ART_SIZE = (1000, 400)  # a imagem da arte: 2,5 por 1, como a chapa (obras.TAPUME["art"]: 24 x 9,6)
ROAD_HALF = common.MAP["AvenueWidth"] / 2  # a meia pista, do meio à guia
CLOSED = (7, 8)  # as zonas fechadas do teste (Config.ActiveZones = 6, Config.ZoneCount = 8)

# o Model em blocos de cada peça do canteiro -> os modelos da âncora dele, e quantos cada zona fechada tem (os lugares que o
# construction sorteia: 2 de cada, um de cada lado)
HOLDERS = {"Crane": {"Guindaste"}, "Scaffold": {"Andaime2", "Andaime3"}, "Skeleton": {"PredioObra3", "PredioObra4", "PredioObra5"},
           "DirtPile": {"MonteTerra"}, "Hoarding": {"Tapume"}, "Worker": {"Operario"}}
PER_ZONE = {"Crane": 2, "Scaffold": 2, "Skeleton": 2, "DirtPile": 2, "Hoarding": 2}
# os nomes das peças em blocos do canteiro de antes (nenhuma pode sobrar solta, fora de uma âncora)
OLD_NAMES = {"Column", "FloorSlab", "ScPlank", "ScPole", "ScRail", "CraneBase", "CraneBrace", "CraneCab", "CraneCable",
             "CraneCounterJib", "CraneHook", "CraneJib", "CraneLoad", "CranePeak", "CraneTower", "CraneWeight", "SoonSign",
             "SignPost", "Dirt", "Cone", "ConeBase", "ConeStripe", "ConeTip", "BarLeg", "BarStripe"}


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    """O Map gerado, com todos os blocos (o arquivo do lugar sai sem os de trás do muro da obra: builder/enxuga.py), e as âncoras
    (common.ANCHORS) dele."""
    out = build.build(str(tmp_path_factory.mktemp("obras") / "m.rbxlx"), whole=True)
    ws = next(i for i in ET.parse(out).getroot().findall("Item") if i.get("class") == "Workspace")
    return _kids(ws)["Map"], list(common.ANCHORS)


def _rgb(item):
    v = int(_prop(item, "Color3uint8").text)
    return (v >> 16) & 255, (v >> 8) & 255, v & 255


def _ghost(m):
    return _kids(m)["Anchor"]


def _yaw(item):
    """O giro em Y (graus, 0 a 360) de uma peça só girada em Y."""
    _, axes, _ = _box(item)
    return math.degrees(math.atan2(-axes[0][2], axes[0][0])) % 360


def _holders(zone):
    return [m for m in zone.findall("Item") if m.get("class") == "Model" and _name(m) in HOLDERS]


# ---------------------------------------------------------------------------- o canteiro no mapa

def test_construction_sites_are_anchors(mapa):
    """Em cada zona fechada, cada peça do canteiro é âncora do modelo dela (HOLDERS), 2 de cada (PER_ZONE) e pelo menos 2
    operários; nenhuma peça em blocos do canteiro de antes fica solta. Só a Hitbox colide (a dos operários: CanTouch
    desligado, CanQuery ligado); nenhum bloco colide."""
    mp, _ = mapa
    for n in CLOSED:
        zone = _kids(mp)[f"Zone{n}Decor"]
        count = {}
        for m in _holders(zone):
            holder, attrs = _name(m), _attrs(m)
            assert attrs.get("Model3D") in HOLDERS[holder], (n, holder, attrs.get("Model3D"))
            count[holder] = count.get(holder, 0) + 1
            for p in _parts(m):
                if _name(p) == "Hitbox":
                    assert holder == "Worker", (n, holder)
                    assert _flag(p, "CanCollide") and not _flag(p, "CanTouch") and _flag(p, "CanQuery"), (n, holder)
                else:
                    assert not _flag(p, "CanCollide"), (n, holder, _name(p))
        for holder, k in PER_ZONE.items():
            assert count.get(holder, 0) == k, (n, holder, count)
        assert count.get("Worker", 0) >= 2, (n, count)
        loose = [_name(p) for p in zone.findall("Item") if p.get("class") in PART_CLASSES and _name(p) in OLD_NAMES]
        assert loose == [], (n, loose)


def test_crane_stretches_to_its_tower(mapa):
    """O guindaste é âncora do Guindaste no pé da base, sem giro (a lança para +X, como os blocos), esticado só no Y para o
    alto da torre sorteada (obras.crane_scale: 44, 52 e 60)."""
    mp, _ = mapa
    heights = set()
    for n in CLOSED:
        for m in _holders(_kids(mp)[f"Zone{n}Decor"]):
            if _name(m) != "Crane":
                continue
            kids = _kids(m)
            h = _size(kids["CraneTower"])[1]
            heights.add(h)
            sx, sy, sz = obras.crane_scale(h)
            got = _attrs(m).get("Model3DScale", (1.0, 1.0, 1.0))
            assert got == pytest.approx((sx, sy, sz), abs=1e-6), (n, h, got)
            bx, _, bz = _pos(kids["CraneBase"])
            assert _pos(_ghost(m)) == pytest.approx((bx, FLOOR, bz)) and _yaw(_ghost(m)) == pytest.approx(0.0, abs=1e-6)
    assert heights <= {44.0, 52.0, 60.0} and len(heights) >= 2, heights


def test_variants_follow_the_blocks(mapa):
    """O andaime é o Andaime<andares> da altura sorteada (2 andares em 12, 3 em 18), o prédio em obra é o PredioObra<lajes>
    (uma laje a cada 8), com Color_Pilar = a cor do primeiro pilar em blocos, e o monte de terra leva Color_Terra = a cor do
    primeiro bloco de terra e Color_Camada = a dela mais escura (obras.layer_color). Revisão: a terra é a clara e quente de
    obras.EARTH (com a variação de 6% dos blocos; o Vulcão continua com a cor de lava da zona). Todos de frente (-Z do modelo)
    para a pista."""
    mp, _ = mapa
    seen = set()
    for n in CLOSED:
        for m in _holders(_kids(mp)[f"Zone{n}Decor"]):
            attrs, holder = _attrs(m), _name(m)
            parts = [p for p in _parts(m) if _name(p) not in ("Anchor", "Hitbox")]
            gz = _pos(_ghost(m))[2]
            if holder == "Scaffold":
                h = max(_size(p)[1] for p in parts if _name(p) == "ScPole")
                assert attrs["Model3D"] == f"Andaime{obras.scaffold_levels(h)}", (n, h, attrs["Model3D"])
            elif holder == "Skeleton":
                columns = [p for p in parts if _name(p) == "Column"]
                h = _size(columns[0])[1]
                assert attrs["Model3D"] == f"PredioObra{int(h // obras.SKELETON['floor'])}", (n, h)
                assert attrs["Color_Pilar"] == _rgb(columns[0]), n
            elif holder == "DirtPile":
                earth = _rgb(next(p for p in parts if _name(p) == "Dirt"))
                assert attrs["Color_Terra"] == earth and attrs["Color_Camada"] == obras.layer_color(earth), n
                if n != 8:
                    assert all(abs(a / b - earth[0] / obras.EARTH[0]) < 0.02 for a, b in zip(earth, obras.EARTH)), (n, earth)
                    assert 0.94 <= earth[0] / obras.EARTH[0] <= 1.06, (n, earth)
            else:
                continue
            seen.add(attrs["Model3D"])
            assert _yaw(_ghost(m)) == pytest.approx(0.0 if gz > 0 else 180.0, abs=1e-6), (n, holder, gz)
    # o andaime de cada altura que o sorteio pode dar: nas zonas fechadas de hoje só sai o de 12 (os de 18 eram os da zona 6, que abriu)
    for h in obras.SCAFFOLD["heights"]:
        m, = [c for c in _isolated(lambda p: world.scaffold(p, 0, 0, obras.SCAFFOLD["w"], obras.SCAFFOLD["d"], h, 1)).children if "Model3D" in c.attributes]
        assert max(c.props["Size"].y for c in m.children if c.name == "ScPole") == h and m.attributes["Model3D"] == f"Andaime{obras.scaffold_levels(h)}", h
        seen.add(m.attributes["Model3D"])
    assert {"MonteTerra", "Andaime2", "Andaime3"} <= seen and len([s for s in seen if s.startswith("PredioObra")]) >= 2, seen


def test_hoardings_show_the_zone_art(mapa):
    """Cada tapume (âncora Tapume, de frente para a pista) tem a chapa da arte TapumeArte no meio dele, fora da âncora e
    visível (a arte nunca fica numa peça que o Swaps deixa transparente), sem colisão, do tamanho de obras.TAPUME["art"],
    com o SurfaceGui na face da frente (a da pista) e o ImageLabel com a imagem da zona (obras.ART, o ID do Shared/AssetIds);
    a placa de cima (SoonSign, na âncora) leva o texto EM BREVE do jogo (TextKey SOON)."""
    mp, _ = mapa
    ids = build.read_asset_ids()
    aw, ah, ad, ay = obras.TAPUME["art"]
    for n in CLOSED:
        zone = _kids(mp)[f"Zone{n}Decor"]
        hoardings = [m for m in _holders(zone) if _name(m) == "Hoarding"]
        arts = [p for p in zone.findall("Item") if p.get("class") == "Part" and _name(p) == "TapumeArte"]
        assert len(arts) == len(hoardings) == 2, (n, len(arts), len(hoardings))
        for h in hoardings:
            gx, gy, gz = _pos(_ghost(h))
            ry = _yaw(_ghost(h))
            assert ry == pytest.approx(0.0 if gz > 0 else 180.0, abs=1e-6), (n, gz, ry)
            art = next(p for p in arts if abs(_pos(p)[0] - gx) < 1e-6 and abs(_pos(p)[2] - gz) < 1e-6)
            assert _pos(art)[1] == pytest.approx(gy + ay) and _size(art) == pytest.approx((aw, ah, ad)), n
            assert _yaw(art) == pytest.approx(ry, abs=1e-6), n
            t = _prop(art, "Transparency")
            assert (t is None or float(t.text) == 0) and not _flag(art, "CanCollide"), n
            gui = art.find("Item[@class='SurfaceGui']")
            assert gui is not None and int(_prop(gui, "Face").text) == 5, n  # Front: o -Z da chapa
            _, axes, _ = _box(art)
            assert -axes[2][2] * gz < 0, (n, "a frente da chapa não olha a pista")
            label = gui.find("Item[@class='ImageLabel']")
            url = _prop(label, "Image").find("url").text
            assert url == ids[obras.ART[n]], (n, url)
            header = _kids(h)["SoonSign"]
            text = header.find("Item[@class='SurfaceGui']/Item[@class='TextLabel']")
            assert _attrs(text).get("TextKey") == "SOON", n


def _fold(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").upper()


def _make():
    spec = importlib.util.spec_from_file_location("obras_make", os.path.join(ART_DIR, "make.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_art_for_every_closed_zone():
    """Uma arte por zona fechada (de Config.ActiveZones + 1 a Config.ZoneCount): o PNG de art/obras na proporção da chapa,
    com o ID no Shared/AssetIds, e o título desenhado (art/obras/make.py) é o nome da zona no Config.Zones, em português,
    com o número dela."""
    from PIL import Image

    text = open(CONFIG, encoding="utf-8").read()
    active = int(re.search(r"\bActiveZones = (\d+)", text).group(1))
    total = int(re.search(r"\bZoneCount = (\d+)", text).group(1))
    names = re.findall(r'^\t\{ Name = "([^"]+)"', re.search(r"^Config\.Zones = \{(.*?)^\}", text, re.S | re.M).group(1), re.M)
    assert set(obras.ART) == set(range(active + 1, total + 1)) == set(CLOSED), (active, total)
    ids = build.read_asset_ids()
    make = _make()
    aw, ah, _, _ = obras.TAPUME["art"]
    assert ART_SIZE[0] / ART_SIZE[1] == pytest.approx(aw / ah)
    for n, key in obras.ART.items():
        assert key in ids, key
        with Image.open(os.path.join(ART_DIR, key + ".png")) as im:
            assert im.size == ART_SIZE, (key, im.size)
        title = make.TITLES[key]
        assert _fold(title) == f"{n} · {_fold(names[n - 1])}", (key, title)


def test_zone_name_over_the_art_follows_the_language(mapa):
    """A arte do tapume é uma imagem só, com o nome da zona desenhado em português: por cima da faixa dele vai a etiqueta com o nome no
    idioma de cada pessoa (TextKey), da cor da faixa. Ela tapa toda a letra desenhada e não passa do contorno da faixa."""
    from PIL import Image

    mp, _ = mapa
    strings = open(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "Strings.luau"), encoding="utf-8").read()
    make = _make()
    assert set(obras.TITLE) == set(CLOSED)
    for n, (key, text, band, x0, x1) in obras.TITLE.items():
        assert text == make.TITLES[obras.ART[n]] and f'{key} = "{text}"' in strings, n
        labels = [i for i in _walk(mp) if _name(i) == "Title" and _attrs(i).get("TextKey") == key]
        arts = [p for p in _walk(mp) if _name(p) == "TapumeArte" and p.find("Item[@class='SurfaceGui']/Item[@class='ImageLabel']") is not None]
        assert len(labels) >= 2 and all(any(i in list(_walk(p)) for p in arts) for i in labels), n
        x, y, w, h = obras.title_box(n)
        left, top, right, bottom = x * 1000, y * 400, (x + w) * 1000, (y + h) * 400
        with Image.open(os.path.join(ART_DIR, obras.ART[n] + ".png")) as im:
            im = im.convert("RGB")
            for px in ((left - 4, 54), (right + 4, 54), (500, top - 1)):  # em volta da etiqueta ainda é a faixa
                assert max(abs(a - b) for a, b in zip(im.getpixel(px), band)) < 12, (n, px, im.getpixel(px))
            white = [(u, v) for v in range(20, 90) for u in range(int(x0) + 5, int(x1) - 5) if min(im.getpixel((u, v))) > 200]
        ink = 8  # a borda escura da letra desenhada
        assert left <= min(u for u, _ in white) - ink and max(u for u, _ in white) + ink <= right, n
        assert min(v for _, v in white) >= top and max(v for _, v in white) <= bottom, n


def test_workers_on_the_scaffolds_and_beside_the_hoardings(mapa):
    """Os operários (âncoras Operario, de frente para a pista, com o capacete, o colete e a pele de obras.WORKER_LOOKS):
    um no alto de cada andaime, em pé na tábua de cima (o pé da âncora no topo dela, dentro dos tubos) e, onde cabe, um do
    lado de cada tapume (obras.WORKER_BESIDE do meio dele, no X dele). A Hitbox é a de obras.worker_hitbox e não entra em
    nenhuma peça do mapa."""
    mp, _ = mapa
    looks = {tuple(map(tuple, look)) for look in obras.WORKER_LOOKS}
    _, hy, _, hsx, hsy, hsz, _ = obras.worker_hitbox()
    # o que pode encostar no operário: o que colide ou aparece, acima das camadas do chão (o xadrez, a lava rasa)
    others = [p for p in _parts(mp) if _name(p) != "Anchor" and (_flag(p, "CanCollide") or _visible(p)) and _aabb(p)[1][1] > 0.5]
    beside = 0
    for n in CLOSED:
        zone = _kids(mp)[f"Zone{n}Decor"]
        workers = [m for m in _holders(zone) if _name(m) == "Worker"]
        on_top = set()
        for s in (m for m in _holders(zone) if _name(m) == "Scaffold"):
            sx, _, sz = _pos(_ghost(s))
            top = max(_pos(p)[1] + _size(p)[1] / 2 for p in _parts(s) if _name(p) == "ScPlank")
            w, d = obras.SCAFFOLD["w"], obras.SCAFFOLD["d"]
            here = [m for m in workers if abs(_pos(_ghost(m))[0] - sx) < w / 2 - hsx / 2
                    and abs(_pos(_ghost(m))[2] - sz) < d / 2 - hsz / 2]
            assert len(here) == 1, (n, sx, sz, len(here))
            assert _pos(_ghost(here[0]))[1] == pytest.approx(top), (n, "o operário não pisa na tábua de cima")
            on_top.add(id(here[0]))
        hoardings = [m for m in _holders(zone) if _name(m) == "Hoarding"]
        for m in workers:
            gx, gy, gz = _pos(_ghost(m))
            attrs = _attrs(m)
            assert (attrs["Color_Capacete"], attrs["Color_Colete"], attrs["Color_Pele"]) in looks, attrs
            assert _yaw(_ghost(m)) == pytest.approx(0.0 if gz > 0 else 180.0, abs=1e-6), (n, gz)
            if id(m) not in on_top:
                near = [h for h in hoardings if abs(abs(_pos(_ghost(h))[0] - gx) - obras.WORKER_BESIDE) < 1e-6
                        and abs(_pos(_ghost(h))[2] - gz) < 1e-6 and abs(_pos(_ghost(h))[1] - gy) < 1e-6]
                assert len(near) == 1, (n, gx, gz)
                beside += 1
            hits = [p for p in _parts(m) if _name(p) == "Hitbox"]
            assert len(hits) == 1, n
            assert _size(hits[0]) == pytest.approx((hsx, hsy, hsz)) and _pos(hits[0]) == pytest.approx((gx, gy + hy, gz)), n
            mine = {id(p) for p in _parts(m)}
            lo, hi = _aabb(hits[0])
            bad = [_name(p) for p in others if id(p) not in mine and _overlap((lo, hi), _aabb(p))]
            assert bad == [], (n, (round(gx, 2), round(gz, 2)), bad[:6])
    assert beside >= 3, beside


def _visible(p):
    t = _prop(p, "Transparency")
    return t is None or float(t.text) < 1


def _aabb(p):
    pts = _corners(p)
    return [min(q[i] for q in pts) for i in range(3)], [max(q[i] for q in pts) for i in range(3)]


def _overlap(a, b, eps=0.02):
    return all(a[0][i] < b[1][i] - eps and b[0][i] < a[1][i] - eps for i in range(3))


def test_barrier_shows_the_coming_zones(mapa):
    """Revisão da Task 33: a barreira do fim da zona 6 é o tapume que o jogador vê da pista. Na face dela do lado da zona 6
    (o Model BarrierArt), as artes das zonas fechadas (obras.ART: 7 e 8, as mesmas imagens) ficam lado a lado, na ordem
    em que as zonas vêm, da esquerda para a direita de quem olha da pista (para +X, a direita é +Z): a frente da chapa (o
    SurfaceGui na Front) olha a zona 5 (-X) e a direita da imagem é +Z (não fica espelhada). Visíveis, sem colisão, do
    tamanho de obras.BARRIER_ART na proporção da arte, na frente da barreira e das faixas, dentro da pista (longe das pistas
    da calçada), acima do chão e embaixo do tapume NOVAS ZONAS (placas.hoarding): nada dele, nem dos blocos nem do modelo, cobre
    as artes. A barreira continua do mesmo tamanho e colidindo."""
    mp, _ = mapa
    kids = _kids(mp)
    ids = build.read_asset_ids()
    bx = world.BARRIER_X
    barrier = kids["Barrier"]
    assert _size(barrier) == pytest.approx((2, 14, 2 * world.EDGE)) and _pos(barrier) == pytest.approx((bx, 7, 0))
    assert _flag(barrier, "CanCollide")
    stripes = [_aabb(p) for p in mp.findall("Item") if _name(p) == "BarrierStripe"]
    front = min(lo[0] for lo, _ in stripes)
    planks = [_aabb(p) for p in _walk(kids["SoonPortal"]) if p.get("class") in PART_CLASSES and _name(p) in ("Planks", "Sign", "Note", "Board")]
    assert len(planks) == 4
    low = min(lo[1] for lo, _ in planks)
    arts = sorted(kids["BarrierArt"].findall("Item"), key=lambda p: _pos(p)[2])
    assert [_name(p) for p in arts] == ["TapumeArte"] * len(obras.ART), [_name(p) for p in arts]
    urls = [_prop(p.find("Item[@class='SurfaceGui']/Item[@class='ImageLabel']"), "Image").find("url").text for p in arts]
    assert urls == [ids[obras.ART[n]] for n in sorted(obras.ART)], urls
    w = obras.BARRIER_ART["w"]
    for p in arts:
        gui = p.find("Item[@class='SurfaceGui']")
        assert int(_prop(gui, "Face").text) == 5, "a arte fica na Front"
        _, axes, _ = _box(p)
        assert [-a for a in axes[2]] == pytest.approx([-1, 0, 0], abs=1e-6), "a frente não olha a zona 6"
        assert [-a for a in axes[0]] == pytest.approx([0, 0, 1], abs=1e-6), "a imagem fica espelhada"
        t = _prop(p, "Transparency")
        assert (t is None or float(t.text) == 0) and not _flag(p, "CanCollide")
        sx, sy, sz = _size(p)
        assert (sx, sy) == pytest.approx((w, w / obras.art_ratio()))
        lo, hi = _aabb(p)
        assert front - 0.5 <= hi[0] <= front - 0.05, (hi[0], front)
        assert -ROAD_HALF <= lo[2] and hi[2] <= ROAD_HALF, (lo[2], hi[2])
        assert world.ROAD + 1.0 <= lo[1] and hi[1] < low, (lo[1], hi[1], low)
    for a, b in zip(arts, arts[1:]):
        assert _aabb(a)[1][2] < _aabb(b)[0][2], "as artes se cobrem"


def test_barrier_cones_and_sawhorses_are_anchors(mapa):
    """Os 9 cones na pista (de ponta a ponta dela, abertos na mesma conta em que ela alargou) e os 2 cavaletes no meio da faixa de
    andar da calçada, na frente da barreira (BarrierCones), são âncoras Cone e Cavalete, no lugar dos blocos (o cone no meio do pé,
    o cavalete no meio da caixa dele, obras.CAVALETE["at"]); nada sobra solto e nada colide (como os blocos: enfeite)."""
    mp, _ = mapa
    obra = _kids(mp)["BarrierCones"]
    kids = obra.findall("Item")
    assert all(k.get("class") == "Model" and "Model3D" in _attrs(k) for k in kids), [_name(k) for k in kids]
    cones = sorted(_pos(_ghost(k)) for k in kids if _attrs(k)["Model3D"] == "Cone")
    saws = sorted(_pos(_ghost(k)) for k in kids if _attrs(k)["Model3D"] == "Cavalete")
    bx = world.BARRIER_X
    step, walk = 4.2 * common.MAP["AvenueWidth"] / estica.MAPA["AvenueWidth"], (travessas.SPLIT + travessas.WALK1) / 2
    want_cones = sorted((bx - 5, world.ROAD - 0.03, k * step) for k in range(-4, 5))
    want_saws = sorted((bx - 8 + obras.CAVALETE["at"], SIDEWALK, k * walk) for k in (-1, 1))
    assert [v for p in cones for v in p] == pytest.approx([v for p in want_cones for v in p])
    assert [v for p in saws for v in p] == pytest.approx([v for p in want_saws for v in p])
    assert not any(_flag(p, "CanCollide") for p in _parts(obra)) and not any(_name(p) == "Hitbox" for p in _parts(obra))


# ---------------------------------------------------------------------------- os ajudantes: o sorteio e os blocos

# Cópias literais do código em blocos de antes da Task 33 (world.py em 0165f56): provam que os ajudantes novos sorteiam o
# mesmo e põem os mesmos blocos enquanto a versão em blocos (o reserva sem modelo) existir.

def _old_cone(m, x, z, y0=FLOOR):
    D(m, "ConeBase", x, y0 + 0.15, z, 2, 0.3, 2, (40, 40, 44))
    D(m, "Cone", x, y0 + 0.3 + 0.9, z, 1.2, 1.8, 1.2, (255, 120, 30))
    D(m, "ConeStripe", x, y0 + 0.3 + 0.95, z, 1.3, 0.4, 1.3, (255, 255, 255), exact=True)
    D(m, "ConeTip", x, y0 + 0.3 + 2.2, z, 0.7, 0.8, 0.7, (255, 120, 30))


def _old_barrier_board(m, x, z, y0=FLOOR):
    for k in range(3):
        c = (230, 60, 50) if k % 2 == 0 else (245, 245, 245)
        D(m, "BarStripe", x - 2 + k * 2 + 1, y0 + 2.4, z, 2, 1.2, 0.4, c)
    for k in (-1, 1):
        D(m, "BarLeg", x + k * 2.6, y0 + 1.4, z, 0.4, 2.8, 0.6, (90, 90, 100), "Metal")


def _old_scaffold(m, cx, cz, w, d, h):
    for sx in (-1, 1):
        for sz in (-1, 1):
            D(m, "ScPole", cx + sx * w / 2, FLOOR + h / 2, cz + sz * d / 2, 0.5, h, 0.5, (200, 200, 208), "Metal", shadow=True)
    for lv in range(1, int(h // 6) + 1):
        y = FLOOR + lv * h / (int(h // 6) + 1)
        D(m, "ScPlank", cx, y, cz, w - 0.5, 0.3, d - 0.5, (170, 130, 80), "WoodPlanks", shadow=True)
        for sz in (-1, 1):
            D(m, "ScRail", cx, y + 1.1, cz + sz * d / 2, w, 0.3, 0.3, (230, 190, 40), "Metal", shadow=True)


def _old_skeleton(m, cx, cz, w, h, color):
    floors = int(h // 8)
    for sx in (-1, 1):
        for sz in (-1, 1):
            D(m, "Column", cx + sx * (w / 2 - 1), FLOOR + h / 2, cz + sz * (w / 2 - 1), 1.6, h, 1.6, color, "Concrete", shadow=True)
    for lv in range(1, floors + 1):
        D(m, "FloorSlab", cx, FLOOR + lv * 8, cz, w, 0.8, w, (150, 155, 165), "Concrete", shadow=True)


def _old_dirt(m, cx, cz, color=(110, 80, 55)):
    D(m, "Dirt", cx, FLOOR + 1, cz, 14, 2, 10, color, "Ground", shadow=True)
    D(m, "Dirt", cx, FLOOR + 3, cz, 9, 2, 6, color, "Ground", shadow=True)
    D(m, "Dirt", cx, FLOOR + 5, cz, 4, 2, 3, color, "Ground", shadow=True)


def _old_crane(m, cx, cz, h=52, color=(240, 190, 40)):
    D(m, "CraneBase", cx, FLOOR + 1, cz, 8, 2, 8, (90, 90, 100), "Concrete", shadow=True)
    D(m, "CraneTower", cx, FLOOR + 2 + h / 2, cz, 2.4, h, 2.4, color, "Metal", shadow=True)
    for k in range(int(h // 6)):
        D(m, "CraneBrace", cx, FLOOR + 5 + k * 6, cz, 2.9, 0.4, 2.9, (200, 150, 30), "Metal", shadow=False)
    top = FLOOR + 2 + h
    D(m, "CraneJib", cx + 12, top + 0.9, cz, 36, 1.8, 1.8, color, "Metal", shadow=True)
    D(m, "CraneCounterJib", cx - 9, top + 0.9, cz, 14, 1.4, 1.4, color, "Metal", shadow=True)
    D(m, "CraneWeight", cx - 13, top - 1.2, cz, 4, 3, 3, (90, 90, 100), "Concrete", shadow=True)
    D(m, "CraneCab", cx + 1.8, top - 1.4, cz, 3, 3, 3, (60, 70, 90), shadow=True)
    D(m, "CranePeak", cx, top + 4.5, cz, 1.2, 5.4, 1.2, color, "Metal", shadow=True)
    D(m, "CraneCable", cx + 26, top - 7.1, cz, 0.2, 14, 0.2, (40, 40, 44), "Metal")
    D(m, "CraneHook", cx + 26, top - 14.4, cz, 1.4, 0.6, 1.4, (40, 40, 44), "Metal")
    D(m, "CraneLoad", cx + 26, top - 15.9, cz, 8, 2.4, 2.4, (200, 90, 50), "Metal", shadow=True)


def _old_soon_sign(m, cx, cz, side):
    ry = 0 if side > 0 else 180
    for k in (-1, 1):
        D(m, "SignPost", cx + k * 10, FLOOR + 4, cz, 0.8, 8, 0.8, (90, 90, 100), "Metal", shadow=True)
    world.sign(m, "SoonSign", cx, FLOOR + 9.4, cz, 26, 6, 0.6, (255, 200, 61), "EM BREVE", (40, 40, 48), ry, key="SOON", shadow=True)


# (nome, novo, velho): o mesmo lugar e os mesmos parâmetros, com os que mudam o sorteio
CASES = [
    ("cone", lambda p: world.cone(p, 1040, 8.4, world.ROAD - 0.03), lambda p: _old_cone(p, 1040, 8.4, world.ROAD - 0.03)),
    ("cavalete", lambda p: world.barrier_board(p, 1037, -21.4, SIDEWALK), lambda p: _old_barrier_board(p, 1037, -21.4, SIDEWALK)),
    ("andaime baixo", lambda p: world.scaffold(p, 1100, 60, 12, 8, 12, 1), lambda p: _old_scaffold(p, 1100, 60, 12, 8, 12)),
    ("andaime alto", lambda p: world.scaffold(p, 1100, -60, 12, 8, 18, -1), lambda p: _old_scaffold(p, 1100, -60, 12, 8, 18)),
    ("prédio 24", lambda p: world.skeleton(p, 1150, 70, 20, 24, (60, 70, 90), 1), lambda p: _old_skeleton(p, 1150, 70, 20, 24, (60, 70, 90))),
    ("prédio 32", lambda p: world.skeleton(p, 1150, -70, 20, 32, (140, 150, 165), -1),
     lambda p: _old_skeleton(p, 1150, -70, 20, 32, (140, 150, 165))),
    ("prédio 40", lambda p: world.skeleton(p, 1500, 80, 20, 40, (255, 90, 30), 1), lambda p: _old_skeleton(p, 1500, 80, 20, 40, (255, 90, 30))),
    ("terra", lambda p: world.dirt(p, 1180, 50, 1, color=(110, 80, 55)), lambda p: _old_dirt(p, 1180, 50)),
    ("terra do vulcão", lambda p: world.dirt(p, 1480, -50, -1, color=(255, 90, 30)), lambda p: _old_dirt(p, 1480, -50, color=(255, 90, 30))),
    ("guindaste 44", lambda p: world.crane(p, 1220, -100, h=44), lambda p: _old_crane(p, 1220, -100, h=44)),
    ("guindaste 60", lambda p: world.crane(p, 1220, 100, h=60), lambda p: _old_crane(p, 1220, 100, h=60)),
]


def _same_draws(new, old, seed):
    states = []
    for build_ in (new, old):
        common.RNG.seed(seed)
        _isolated(build_)
        states.append(common.RNG.random())
    return states


@pytest.mark.parametrize("seed", [1, 7, 20261216])
def test_helpers_draw_the_same_random_numbers(seed):
    """Cada ajudante das obras sorteia o mesmo que a versão em blocos de antes, na mesma ordem (o mapa é semeado: sortear a
    mais ou a menos muda o que vem depois na zona), o tapume novo também (os 2 postes, como a placa de antes) e o operário
    não sorteia nada."""
    for name, new, old in CASES + [("tapume", lambda p: world.soon_sign(p, 1118, 44, 1, CLOSED[0]), lambda p: _old_soon_sign(p, 1118, 44, 1))]:
        a, b = _same_draws(new, old, seed)
        assert a == b, name
    a, b = _same_draws(lambda p: world.worker(p, 0, FLOOR, 0, 0, obras.WORKER_LOOKS[0]), lambda p: None, seed)
    assert a == b


@pytest.mark.parametrize("name,new,old", CASES, ids=[c[0] for c in CASES])
def test_blocks_stay_and_nothing_collides(name, new, old):
    """R-A9: cada ajudante põe os mesmos blocos de antes (nome, lugar, tamanho e cor), dentro de um Model com a âncora, e
    nada colide (como antes: nenhum bloco das obras colidia) nem leva Hitbox."""
    common.RNG.seed(11)
    got = _isolated(new)
    common.RNG.seed(11)
    want = _isolated(old)
    blocks = [p for p in _parts_of(got) if p.name not in ("Hitbox", "Anchor")]
    assert sorted((_geom(p), _color(p)) for p in blocks) == sorted((_geom(p), _color(p)) for p in _parts_of(want)), name
    assert all(p.props.get("CanCollide") is False for p in _parts_of(got)), name
    holders = [m for m in got.children if m.cls == "Model" and "Model3D" in m.attributes]
    assert len(holders) == len(got.children) == 1, name
    assert any(p.name == "Anchor" for p in holders[0].children), name


def test_hoarding_blocks():
    """O tapume em blocos (o reserva sem modelo): os 2 postes nos pés de concreto, a placa de cima com EM BREVE (TextKey SOON)
    na âncora e, fora dela, a chapa da arte com a imagem da zona; nada colide."""
    ids = {key: f"rbxassetid://{100 + n}" for n, key in obras.ART.items()}
    saved = dict(world.ASSET_IDS)
    world.ASSET_IDS.clear()
    world.ASSET_IDS.update(ids)
    try:
        got = _isolated(lambda p: world.soon_sign(p, 0, 0, -1, 7))
    finally:
        world.ASSET_IDS.clear()
        world.ASSET_IDS.update(saved)
    holder = next(m for m in got.children if m.cls == "Model")
    assert holder.attributes["Model3D"] == "Tapume"
    names = sorted(p.name for p in _parts_of(holder))
    assert names == ["Anchor", "SignPost", "SignPost", "SoonSign", "TapumeFoot", "TapumeFoot"], names
    arts = [p for p in got.children if p.cls == "Part"]
    assert [p.name for p in arts] == ["TapumeArte"]
    label = arts[0].children[0].children[0]
    assert label.cls == "ImageLabel" and label.props["Image"].url == ids["tapume_montanha"]
    header = next(p for p in holder.children if p.name == "SoonSign")
    assert header.children[0].children[0].attributes.get("TextKey") == "SOON"
    assert all(p.props.get("CanCollide") is False for p in _parts_of(got))


BUILDERS = {
    "Guindaste": lambda m: world.crane(m, 0, 0, h=obras.CRANE["h"]),
    "Tapume": lambda m: world.soon_sign(m, 0, 0, 1, CLOSED[0]),
    "Operario": lambda m: world.worker(m, 0, 0, 0, 0, obras.WORKER_LOOKS[0]),
    "Cone": lambda m: world.cone(m, 0, 0, 0.0),
    "Cavalete": lambda m: world.barrier_board(m, -obras.CAVALETE["at"], 0, 0.0),
    "Andaime2": lambda m: world.scaffold(m, 0, 0, obras.SCAFFOLD["w"], obras.SCAFFOLD["d"], 12, 1),
    "Andaime3": lambda m: world.scaffold(m, 0, 0, obras.SCAFFOLD["w"], obras.SCAFFOLD["d"], 18, 1),
    "PredioObra3": lambda m: world.skeleton(m, 0, 0, obras.SKELETON["w"], 24, (60, 70, 90), 1),
    "PredioObra4": lambda m: world.skeleton(m, 0, 0, obras.SKELETON["w"], 32, (60, 70, 90), 1),
    "PredioObra5": lambda m: world.skeleton(m, 0, 0, obras.SKELETON["w"], 40, (60, 70, 90), 1),
    "MonteTerra": lambda m: world.dirt(m, 0, 0, 1),
}


def test_obras_block_boxes_are_todays_builders():
    """As caixas de obras.MODELS são as da versão em blocos de hoje, no frame da âncora (o modelo fica no lugar e no tamanho
    dela), e as Hitboxes da tabela são as que o ajudante põe (só o operário tem)."""
    assert set(BUILDERS) == set(obras.MODELS)
    for name, build_ in BUILDERS.items():
        ms = [m for m in _isolated(build_).children if m.cls == "Model" and m.attributes.get("Model3D") == name]
        assert len(ms) == 1, name
        lo, hi = _anchor_box(ms[0])
        want = obras.MODELS[name]["box"]
        assert [*lo, *hi] == pytest.approx([*want[0], *want[1]], abs=0.002), (name, [round(v, 3) for v in (*lo, *hi)])
        hits = sorted(tuple(round(v, 3) for v in (*h.props["CFrame"].p, h.props["Size"].x, h.props["Size"].y, h.props["Size"].z))
                      for h in ms[0].children if h.name == "Hitbox")
        want_hits = sorted(tuple(round(v, 3) for v in b[:6]) for b in obras.solid_boxes(name))
        assert hits == want_hits, (name, hits)


# ---------------------------------------------------------------------------- os modelos do Blender

SLACK = 0.15  # x e z: tamanho e cada lado da caixa do modelo a até 15% do tamanho em blocos (no mínimo 0,3 stud)
WALK = 6.0  # até esta altura o jogador anda e esbarra: o que o operário tem ali fica dentro da Hitbox dele


def test_obras_models_stats():
    """models.json: os modelos das obras (obras.MODELS) do Obras.py, com a Pivot no chão, até o limite de triângulos, peças
    <Rótulo>_<RRGGBB>[_<Material>], uma peça para cada rótulo que a âncora repinta, e a pegada (x e z) da versão em blocos;
    a altura até `tall` vezes a dos blocos."""
    stats = rows()
    for name, spec in obras.MODELS.items():
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Obras)"
        assert row.get("script") == "Obras.py", f"{name}: script {row.get('script')}"
        assert row.get("pivot") is True and "Pivot" in row["parts"], f"{name}: sem a peça Pivot"
        assert row["limit"] == spec["tris"] and row["triangles"] <= spec["tris"], (name, row["triangles"], spec["tris"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), f"{name}: peças {painted}"
        assert -0.15 <= row["min"][1] <= 0.05 + 1e-9, f"{name}: fundo em y = {row['min'][1]} (tem de ser o chão)"
        labels = [p.split("_")[0] for p in painted]
        for label in spec["colors"]:
            assert labels.count(label) == 1, (name, label, painted)
        blo, bhi = spec["box"]
        for axis in (0, 2):
            size = bhi[axis] - blo[axis]
            slack = max(SLACK * size, 0.3)
            assert abs(row["size"][axis] - size) <= slack, f"{name}: tamanho em {'xyz'[axis]} = {row['size'][axis]} (blocos {size:.2f})"
            for got, w, side in ((row["min"][axis], blo[axis], "min"), (row["max"][axis], bhi[axis], "max")):
                assert abs(got - w) <= slack, f"{name}: {side}[{'xyz'[axis]}] = {got} (blocos {w}, folga {slack:.2f})"
        assert 0.8 * bhi[1] <= row["max"][1] <= spec["tall"] * bhi[1] + 0.3, f"{name}: altura {row['max'][1]} (blocos {bhi[1]})"
    assert any(p.endswith("_Neon") for p in stats["Tapume"]["parts"]), "as lâmpadas do tapume em Neon"


def _obras_models():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Obras
    return {m.name: m for m in Obras.build()}


def test_obras_shells_closed_and_facing_out():
    """Toda forma dos modelos das obras é fechada (sem aresta solta) e com as faces para fora (volume positivo): o Roblox não
    desenha o verso. O Obras está no build_all e só ele tem "obras" no nome (o build_all.py Obras não refaz outra família)."""
    built = _obras_models()
    import build_all

    assert "Obras" in build_all.SCRIPTS and [s for s in build_all.SCRIPTS if "obras" in s.lower()] == ["Obras"]
    assert set(built) == set(obras.MODELS)
    bad = []
    for m in built.values():
        for g in m.groups.values():
            bm = g["bm"]
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for island in _islands(bm):
                if any(len(e.link_faces) != 2 for f in island for e in f.edges):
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


def test_worker_fits_its_hitbox():
    """Review Focus 3: o que o operário tem na altura de quem anda (acima de 0,8 até WALK) fica dentro da Hitbox dele (0,35
    de folga) e a Hitbox chega no modelo dos lados (nada de parede invisível em volta)."""
    built = _obras_models()
    box = obras.worker_hitbox()
    cos = [c for g in built["Operario"].groups.values() if g["label"] != "Pivot" for c in _edge_points(g["bm"])]
    out = [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for c in cos if 0.8 < c.y <= WALK and not _in_hitbox(c, box, 0.35, 0.3)]
    assert out == [], (len(out), out[:6])
    cx, _, cz, sx, _, sz, _ = box
    for axis, half in ((0, sx / 2), (2, sz / 2)):
        reach = max(abs(c[axis] - (cx if axis == 0 else cz)) for c in cos if 0.8 < c.y <= WALK)
        assert reach >= half - 0.4, ("xyz"[axis], reach, half)


def test_hoarding_frame_leaves_the_art_and_the_text_clear():
    """O tapume é a moldura: nada do modelo entra na chapa da arte (a peça TapumeArte, visível, com 0,05 de folga), e na
    placa de cima a face do modelo fica 0,1 atrás da face da placa em blocos, onde o jogo escreve EM BREVE, em toda a área
    (nem buraco, nem nada na frente do texto)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    built = _obras_models()
    aw, ah, ad, ay = obras.TAPUME["art"]
    inside = [(round(v.co.x, 2), round(v.co.y, 2), round(v.co.z, 2)) for g in built["Tapume"].groups.values() if g["label"] != "Pivot"
              for v in g["bm"].verts if abs(v.co.x) < aw / 2 + 0.05 and abs(v.co.y - ay) < ah / 2 + 0.05 and abs(v.co.z) < ad / 2 + 0.05]
    assert inside == [], inside[:6]
    # e nenhuma face do modelo atravessa a chapa: um raio de frente para trás no meio da chapa não acha nada até a face de trás
    trees = [BVHTree.FromBMesh(g["bm"]) for k, g in built["Tapume"].groups.items() if k[0] != "Pivot"]
    for i in range(9):
        for j in range(5):
            p = Vector((-aw / 2 + 0.3 + (aw - 0.6) * i / 8, ay - ah / 2 + 0.3 + (ah - 0.6) * j / 4, -ad / 2 - 0.05))
            hits = [h[0] for h in (t.ray_cast(p, Vector((0, 0, 1)), ad + 0.1) for t in trees) if h[0] is not None]
            assert hits == [], (tuple(p), hits)
    hw, hh, hd, hy = obras.TAPUME["header"]
    face = -hd / 2
    for i in range(9):
        for j in range(5):
            p = Vector((-hw / 2 + 0.25 + (hw - 0.5) * i / 8, hy - hh / 2 + 0.25 + (hh - 0.5) * j / 4, face - 1.0))
            hits = [h[0].z for h in (t.ray_cast(p, Vector((0, 0, 1)), 3.0) for t in trees) if h[0] is not None]
            assert hits, f"sem face do modelo atrás do texto em {tuple(p)}"
            assert abs(min(hits) - (face + 0.1)) <= 0.01, f"face em z = {min(hits):.3f} sob o texto em {tuple(p)}"


def test_dirt_pile_is_low_wide_matte_earth():
    """Revisão: o monte de terra é de terra cavada, não uma bola escura e lisa: a terra (Terra e Camada, as peças que a âncora
    repinta) fosca (material Ground) na cor clara de obras.EARTH (a camada de baixo, obras.layer_color dela), baixa (até 3/4
    da altura dos blocos) e larga (pelo menos 85% da pegada dos blocos em x e z), com pedras cinza e a pá fincada."""
    stats = rows()["MonteTerra"]
    earth = [p for p in stats["parts"] if p.split("_")[0] in ("Terra", "Camada")]
    assert sorted(earth) == sorted([f"Terra_{''.join(f'{c:02X}' for c in obras.EARTH)}_Ground",
                                    f"Camada_{''.join(f'{c:02X}' for c in obras.layer_color(obras.EARTH))}_Ground"]), earth
    labels = {p.split("_")[0] for p in stats["parts"]}
    assert {"Pedra", "Cabo", "Lamina"} <= labels, labels
    built = _obras_models()["MonteTerra"]
    cos = [v.co for g in built.groups.values() if g["label"] in ("Terra", "Camada") for v in g["bm"].verts]
    (blo, bhi) = obras.MODELS["MonteTerra"]["box"]
    assert max(c.y for c in cos) <= 0.75 * bhi[1], max(c.y for c in cos)
    for axis in (0, 2):
        span = max(c[axis] for c in cos) - min(c[axis] for c in cos)
        assert span >= 0.85 * (bhi[axis] - blo[axis]), ("xyz"[axis], span)


def test_scaffold_top_plank_is_where_the_worker_stands():
    """No andaime do Blender, a tábua de cima fica onde a dos blocos: o operário em pé nela (world.scaffold) pisa no modelo,
    sem afundar nem flutuar (um raio de cima para baixo no lugar dos pés acha a tábua no topo da tábua em blocos)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    built = _obras_models()
    u, w = obras.SCAFFOLD["worker"]
    for h in obras.SCAFFOLD["heights"]:
        model = built[f"Andaime{obras.scaffold_levels(h)}"]
        trees = [BVHTree.FromBMesh(g["bm"]) for k, g in model.groups.items() if k[0] != "Pivot"]
        top = obras.scaffold_planks(h)[-1] + 0.15
        for du in (-0.5, 0.0, 0.5):
            for dw in (-0.4, 0.0, 0.4):
                p = Vector((u + du, top + 3.0, w + dw))
                hits = [hit[0].y for hit in (t.ray_cast(p, Vector((0, -1, 0)), 6.0) for t in trees) if hit[0] is not None]
                assert hits and max(hits) == pytest.approx(top, abs=0.02), (h, tuple(p), hits)
