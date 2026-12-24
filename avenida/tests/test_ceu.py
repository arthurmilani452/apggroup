"""Céu de desenho (fase 3, Task 29; spec A.9 item 5): as 6 faces do céu (art/ceu/make.py, três horas: dia, tarde e noite), o objeto
Sky do Lighting com as 6 imagens do dia, as nuvens do terreno mais finas e a prévia com o mesmo céu."""
import importlib.util
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "builder"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

import build  # noqa: E402
from rbxlx import Content  # noqa: E402

ART = os.path.join(HERE, "..", "art", "ceu")
# o art/checker também tem um make.py (o test_ground importa como "make"): este vai por outro nome
_spec = importlib.util.spec_from_file_location("ceu_make", os.path.join(ART, "make.py"))
make = importlib.util.module_from_spec(_spec)
sys.modules["ceu_make"] = make
_spec.loader.exec_module(make)
SRC = os.path.join(HERE, "..", "src")
FACES = ["ft", "bk", "lf", "rt", "up", "dn"]
PROPS = dict(ft="SkyboxFt", bk="SkyboxBk", lf="SkyboxLf", rt="SkyboxRt", up="SkyboxUp", dn="SkyboxDn")


def _read(*parts):
    with open(os.path.join(SRC, *parts), encoding="utf-8") as f:
        return f.read()


def test_names_three_phases_six_faces():
    assert make.FACES == FACES
    assert make.PHASES == ["dia", "tarde", "noite"]
    assert [make.name("dia", f) for f in FACES] == [f"ceu_{f}" for f in FACES]
    assert make.name("tarde", "up") == "ceu_tarde_up" and make.name("noite", "dn") == "ceu_noite_dn"


def test_face_images_are_1024_square_rgb():
    for phase in make.PHASES:
        for face, im in make.render(phase).items():
            assert im.size == (1024, 1024) and im.mode == "RGB", (phase, face)


def test_files_on_disk_match_the_renderer():
    """Os PNGs commitados são o que o make.py desenha (rodar o make.py de novo não muda nada)."""
    for phase in make.PHASES:
        faces = make.render(phase)
        for face in FACES:
            path = os.path.join(ART, make.name(phase, face) + ".png")
            assert os.path.exists(path), path
            assert np.array_equal(np.asarray(Image.open(path).convert("RGB")), np.asarray(faces[face])), path


def test_face_convention_and_inverse():
    """A convenção do Roblox (ft = -Z, bk = +Z, rt = +X, lf = -X, up = +Y, dn = -Y) e a conta inversa."""
    z = np.zeros(1)
    want = dict(ft=(0, 0, -1), bk=(0, 0, 1), rt=(1, 0, 0), lf=(-1, 0, 0), up=(0, 1, 0), dn=(0, -1, 0))
    for face, w in want.items():
        assert np.allclose(make.face_dir(face, z, z)[0], w), face
        u, v = np.array([-0.5, 0.0, 0.7]), np.array([0.3, -0.9, 0.2])
        d = make.face_dir(face, u, v)
        for k in range(3):
            f2, px, py = make.pixel_of(d[k])
            assert f2 == face
            assert abs((px + 0.5) / 512 - 1 - u[k]) < 0.002 and abs(1 - (py + 0.5) / 512 - v[k]) < 0.002
    # as faces se encostam: a quina da direita de uma é a da esquerda da próxima, e o alto da frente é a quina da face de cima
    ring = ["ft", "rt", "bk", "lf", "ft"]
    v = np.linspace(-1, 1, 9)
    for a, b in zip(ring, ring[1:]):
        assert np.allclose(make.face_dir(a, np.ones(9), v), make.face_dir(b, -np.ones(9), v)), (a, b)
    u = np.linspace(-1, 1, 9)
    assert np.allclose(make.face_dir("ft", u, np.ones(9)), make.face_dir("up", -u, np.ones(9)))
    assert np.allclose(make.face_dir("bk", u, np.ones(9)), make.face_dir("up", u, -np.ones(9)))
    assert np.allclose(make.face_dir("ft", u, -np.ones(9)), make.face_dir("dn", u, np.ones(9)))


def test_cube_is_seamless():
    """Nas 12 quinas do cubo os pixels dos dois lados têm a mesma cor (a imagem é o céu na direção de cada pixel): limpo, a diferença
    é de 1 a 2 níveis; com nuvens, só a borda de uma nuvem muda numa quina (menos de 1 pixel de distância)."""
    rng = np.random.default_rng(3)
    axes = dict(ft=(0, 0, -1), bk=(0, 0, 1), rt=(1, 0, 0), lf=(-1, 0, 0), up=(0, 1, 0), dn=(0, -1, 0))
    for phase in make.PHASES:
        for clouds in (False, True):
            faces = {f: np.asarray(im).astype(float) for f, im in make.render(phase, clouds).items()}
            diffs = []
            for a in FACES:
                for b in FACES:
                    if a >= b or np.dot(axes[a], axes[b]) != 0:
                        continue
                    for _ in range(40):
                        third = [i for i in range(3) if axes[a][i] == 0 and axes[b][i] == 0][0]
                        d = np.array(axes[a], float) + np.array(axes[b], float)
                        d[third] = rng.uniform(-0.99, 0.99)
                        pa = make.pixel_of(d, a)
                        pb = make.pixel_of(d, b)
                        diffs.append(np.abs(faces[a][pa[2], pa[1]] - faces[b][pb[2], pb[1]]).max())
            diffs = np.array(diffs)
            assert len(diffs) == 12 * 40
            if clouds:
                assert (diffs > 40).mean() < 0.03 and diffs.mean() < 6, (phase, diffs.mean(), (diffs > 40).mean())
            else:
                assert diffs.max() <= 3, (phase, diffs.max())


def test_gradient_is_soft_blue_day_and_dark_night():
    """Dia: azul de desenho que escurece do horizonte ao zênite e é azul (B > R). Noite: bem mais escuro que o dia, nada de céu
    de meio-dia às 23 h."""
    def mean(phase, el):
        e = np.radians(el)
        d = np.array([[np.cos(e) * np.sin(a), np.sin(e), -np.cos(e) * np.cos(a)] for a in np.linspace(0, 2 * np.pi, 7)[:-1]])
        return make.sky_color(phase, d, clouds=False).mean(axis=0)

    for el in (10, 45, 85):
        r, g, b = mean("dia", el)
        assert b > r + 40 and b > g, el
    assert mean("dia", 85).sum() < mean("dia", 10).sum()  # o zênite é mais fundo que o horizonte
    for el in (10, 45, 85):
        assert mean("noite", el).sum() < 0.45 * mean("dia", el).sum(), el
        assert mean("noite", el).max() < 140, el
    # a tarde é quente perto do horizonte (R > B) e azul-roxa no alto
    r, g, b = mean("tarde", 3)
    assert r > b + 20
    r, g, b = mean("tarde", 85)
    assert b > r


def test_no_drawn_sun():
    """Sem sol desenhado (o do Roblox continua): nenhum pixel do céu limpo é branco puro, e as nuvens são o único branco."""
    for face in FACES:
        clean = make.render("dia", clouds=False)[face]
        assert np.asarray(clean).min(axis=2).max() < 235, face  # sem disco branco no azul limpo


def test_clouds_are_white_with_lilac_shade_and_stay_off_the_zenith():
    faces = make.render("dia")
    clean = make.render("dia", clouds=False)
    diff = {f: np.abs(np.asarray(faces[f]).astype(int) - np.asarray(clean[f]).astype(int)).sum(axis=2) > 12 for f in FACES}
    side = np.mean([diff[f].mean() for f in ("ft", "bk", "lf", "rt")])
    assert 0.04 < side < 0.30, side  # limpo, sem entulho: as nuvens cobrem uma parte pequena
    assert diff["up"].mean() < 0.02 and diff["dn"].mean() == 0  # o zênite fica liso (a orientação do Up não importa) e o chão sem nuvem
    # há branco e há sombra lilás (R e B acima de G) nas nuvens
    px = np.concatenate([np.asarray(faces[f])[diff[f]] for f in ("ft", "bk", "lf", "rt")]).astype(int)
    assert (px.min(axis=1) > 240).sum() > 2000, "nuvem branca"
    lilac = (px[:, 2] > px[:, 1] + 10) & (px[:, 0] > px[:, 1] + 5) & (px.min(axis=1) > 150)
    assert lilac.sum() > 1000, "sombra lilás"


def test_sky_object_uses_the_six_day_ids():
    ids = {f"ceu_{f}": f"rbxassetid://{500 + i}" for i, f in enumerate(FACES)}
    sky = build.sky_inst(ids)
    assert sky.cls == "Sky" and sky.name == "Sky"
    for i, f in enumerate(FACES):
        c = sky.props[PROPS[f]]
        assert isinstance(c, Content) and c.url == f"rbxassetid://{500 + i}", f
    assert sky.props["CelestialBodiesShown"] is True  # o sol e a lua do Roblox continuam


def test_no_sky_without_every_id():
    """Sem ID não há Sky: o céu padrão do Roblox fica."""
    assert build.sky_inst({}) is None
    ids = {f"ceu_{f}": f"rbxassetid://{500 + i}" for i, f in enumerate(FACES)}
    del ids["ceu_up"]
    assert build.sky_inst(ids) is None


def test_place_has_the_sky_and_thin_3d_clouds(tmp_path):
    import xml.etree.ElementTree as ET

    root = ET.parse(build.build(str(tmp_path / "t.rbxlx"))).getroot()
    lighting = next(i for i in root.findall("Item") if i.get("class") == "Lighting")
    skies = [i for i in lighting.findall("Item") if i.get("class") == "Sky"]
    assert len(skies) == 1
    urls = {c.get("name"): c.find("url").text for c in skies[0].find("Properties") if c.tag == "Content"}
    assert set(urls) == set(PROPS.values()) | {"MoonTextureId"}, urls  # as seis faces e a lua do jogo (ruas.SKY)
    assert all(re.fullmatch(r"rbxassetid://\d+", u) for u in urls.values()), urls
    # os IDs são os do AssetIds (as imagens enviadas)
    ids = build.read_asset_ids()
    assert [urls[PROPS[f]] for f in FACES] == [ids[f"ceu_{f}"] for f in FACES] and urls["MoonTextureId"] == ids["lua"]
    ws = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    terrain = next(i for i in ws.findall("Item") if i.get("class") == "Terrain")
    clouds = next(i for i in terrain.findall("Item") if i.get("class") == "Clouds")
    props = {p.get("name"): float(p.text) for p in clouds.find("Properties") if p.tag in ("float", "double")}
    assert props["Cover"] <= 0.2, "as nuvens de 3D ficam finas: as de desenho do céu são as nuvens"


def test_every_phase_has_ids_for_the_client():
    ids = build.read_asset_ids()
    for phase in make.PHASES:
        for f in FACES:
            assert make.name(phase, f) in ids, make.name(phase, f)


def test_client_swaps_the_sky_by_phase():
    zone = _read("StarterPlayer", "StarterPlayerScripts", "ZoneLight.luau")
    assert "SkyPhase" in zone and "AssetIds" in zone and "Sky" in zone


def test_preview_uses_the_same_six_faces():
    main = open(os.path.join(HERE, "..", "tools", "preview", "main.js"), encoding="utf-8").read()
    render = open(os.path.join(HERE, "..", "tools", "preview", "render.mjs"), encoding="utf-8").read()
    assert "/ceu/" in main and "/ceu/" in render
    for f in FACES:
        assert f in main
    assert "SkyPhase" in main or "skyPhase" in main
