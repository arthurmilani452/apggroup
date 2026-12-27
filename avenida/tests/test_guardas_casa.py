"""Os cinco seguranças da casa do jogador (art/blender/GuardasCasa.py, contrato da seção 3): as 24 peças no models.json, com o ponto de encaixe igual ao do
Config.GuardLook; a peça que serve nos dois lados; as cores e a pele de cada um; o tamanho bem diferente; a versão simples de cada peça para enquanto o
modelo não foi enviado; as figurinhas; e o boneco vestido, parado e andando, sem buraco, sem perna furando a saia nem a capa e sem nada debaixo do chão.

Quem veste de verdade é o GuardBody: tests/guardas_casa_spec.luau roda ele no Lune com as mesmas medidas."""
import json
import os
import random
import re
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402
from test_cadeia_modelos import check_script, check_stats, parts  # noqa: E402
from test_guard_look import CONFIG, DUMP, STRINGS, _lune, simple_versions  # noqa: E402

sys.path.insert(0, BLENDER)
ICONS = os.path.join(HERE, "..", "art", "icons")
ASSET_IDS = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "AssetIds.luau")

# quem é quem, na ordem do nível: a peça principal (até 1.000 triângulos) e as outras (até 700)
CASA = {
    "CasaZe": ("BigodeZe", "QuepeZe", "BarrigaZe", "ChavesZe", "LanternaZe"),
    "CasaNeide": ("CabeloNeide", "VestidoNeide", "MangaNeide", "SaiaNeide", "PantufaNeide", "ChineloNeide"),
    "CasaTonhao": ("TernoTonhao", "MangaTonhao", "BarbaTonhao"),
    "CasaTrovao": ("MascaraTrovao", "CapaTrovao", "CinturaoTrovao", "MunhequeiraTrovao"),
    "CasaCavaleiro": ("ElmoOuro", "PeitoralOuro", "OmbreiraOuro", "SaioteOuro", "MartelaoOuro", "EscudoOuro"),
}
DO_FARDAS = {"CasaTonhao": ("Oculos", "Ponto")}  # as que já existiam
MODELS = {n: ("GuardasCasa", 1000 if n == ps[0] else 700, 12) for ps in CASA.values() for n in ps}
# o membro de cada uma, e as que servem nos dois lados: Turn = meia-volta em Y, Same = como está
LIMB = {"QuepeZe": "Head", "BigodeZe": "Head", "BarrigaZe": "UpperTorso", "ChavesZe": "LowerTorso", "LanternaZe": "RightHand",
        "CabeloNeide": "Head", "VestidoNeide": "UpperTorso", "MangaNeide": "RightUpperArm", "SaiaNeide": "LowerTorso", "PantufaNeide": "RightFoot",
        "ChineloNeide": "RightHand", "TernoTonhao": "UpperTorso", "MangaTonhao": "RightUpperArm", "BarbaTonhao": "Head", "MascaraTrovao": "Head",
        "CapaTrovao": "UpperTorso", "CinturaoTrovao": "LowerTorso", "MunhequeiraTrovao": "RightLowerArm", "ElmoOuro": "Head", "PeitoralOuro": "UpperTorso",
        "OmbreiraOuro": "RightUpperArm", "SaioteOuro": "LowerTorso", "MartelaoOuro": "RightHand", "EscudoOuro": "LeftLowerArm"}
BOTH = {"MangaNeide": "Turn", "MangaTonhao": "Turn", "MunhequeiraTrovao": "Turn", "OmbreiraOuro": "Turn", "PantufaNeide": "Same"}
FACE = {"BigodeZe", "CabeloNeide", "BarbaTonhao", "MascaraTrovao", "ElmoOuro"}  # as que trazem o rosto
# o braço e a perna indo e voltando uns 40 graus, com o cotovelo e o joelho dobrados
PARADO = {"RightShoulder": (0, 0, 4), "LeftShoulder": (0, 0, -4)}
ANDANDO = {"RightShoulder": (40, 0, 0), "LeftShoulder": (-40, 0, 0), "RightElbow": (20, 0, 0), "LeftElbow": (20, 0, 0), "RightHip": (-40, 0, 0), "LeftHip": (40, 0, 0),
           "RightKnee": (-20, 0, 0), "LeftKnee": (-10, 0, 0)}
VOLTANDO = {k.replace("Right", "#").replace("Left", "Right").replace("#", "Left"): v for k, v in ANDANDO.items()}
POSES = {"parado": PARADO, "andando": ANDANDO, "voltando": VOLTANDO}


@pytest.fixture(scope="module")
def look(tmp_path_factory):
    """O Config.GuardLook de verdade, lido pelo Lune."""
    script = tmp_path_factory.mktemp("guardas_casa") / "dump.luau"
    script.write_text(DUMP, encoding="utf-8")
    out = subprocess.run([_lune(), "run", str(script), CONFIG, STRINGS], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)["GuardLook"]


@pytest.fixture(scope="module")
def roupas():
    pytest.importorskip("bpy")
    import GuardasCasa

    return GuardasCasa


@pytest.fixture(scope="module")
def vestidos(roupas):
    """{(quem, pose): (triângulos, de que rótulo e cor é cada um, o esqueleto)}, no mundo, de pé no chão."""
    out = {}
    for kind in CASA:
        for nome, pose in POSES.items():
            m = roupas.boneco(kind, pose)
            tri, own = [], []
            for g in m.groups.values():
                for f in g["bm"].faces:
                    vs = [v.co.copy() for v in f.verts]
                    for i in range(1, len(vs) - 1):
                        tri.append((vs[0], vs[i], vs[i + 1]))
                        own.append((g["label"], tuple(g["color"])))
            out[kind, nome] = (tri, own, roupas.esqueleto(roupas.GUARDAS[kind]["Scale"], pose))
    return out


def hexa(rgb):
    return "%02X%02X%02X" % tuple(rgb)


def on_limb(where, limbs, *names):
    """Se o ponto do mundo está num destes membros (na caixa dele)."""
    for name in names:
        at, size = limbs[name]
        p = at.inverted() @ where
        if all(abs(c) <= s / 2 + 0.02 for c, s in zip(p, size)):
            return True
    return False


# ------------------------------------------------------------------------------------------------------------------------------------- as peças


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)
    attach = rows()[name]["attach"]
    assert attach["part"] == LIMB[name], f"{name}: encosta em {attach['part']}"
    assert all(abs(c) <= s / 2 + 1e-6 for c, s in zip(attach["point"], attach["size"])), f"{name}: a Pivot fora do membro"


def test_script_builds_what_models_json_says():
    check_script("GuardasCasa", MODELS)


def test_weight_of_each_guard():
    """Sete bases ao mesmo tempo na praça: o peso de um segurança inteiro, contando a peça que vai nos dois lados."""
    for kind, names in CASA.items():
        names = names + DO_FARDAS.get(kind, ())
        tris = sum(rows()[n]["triangles"] * (2 if n in BOTH else 1) for n in names)
        meshes = sum(len(parts(n)) * (2 if n in BOTH else 1) for n in names)
        assert tris <= 3600 and meshes <= 44, (kind, tris, meshes)


def test_the_piece_for_both_sides(roupas):
    """A do lado esquerdo é a mesma, com meia-volta (então ela é igual de frente e de costas) ou como está (igual dos dois lados)."""
    assert roupas.BOTH == BOTH
    for name, mode in BOTH.items():
        row = rows()[name]
        axis = 2 if mode == "Turn" else 0
        for part, center in row["part_centers"].items():
            assert part == "Pivot" or abs(center[axis]) <= 0.03, (name, part, center)
        assert abs(row["min"][axis] + row["max"][axis]) <= 0.03, (name, row["min"], row["max"])
        assert row["attach"]["part"].startswith("Right") and abs(row["attach"]["point"][axis]) < 1e-6, name


def test_rounded(roupas):
    """Nada de quina viva comprida (o dono não quer bloco): a aresta que vira mais que a sombra lisa só aparece em miudeza (cordão, beirada, chave) e no
    desenho do raio, que é de ponta mesmo."""
    import lowpoly as lp

    for m in roupas.build():
        assert m.sharp == lp.ORGANIC_ANGLE, m.name
        for g in m.groups.values():
            if g.get("exact"):
                continue  # a Pivot
            bm = g["bm"].copy()
            bm.normal_update()
            longest = max((e.calc_length() for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > lp.ORGANIC_ANGLE + 1e-3), default=0)
            bm.free()
            assert longest <= 0.95 or g["label"] == "Raio", (m.name, g["label"], round(longest, 2))


# ------------------------------------------------------------------------------------------------------------------------------------- o Config


def test_config_gear(look, roupas):
    for name in MODELS:
        row = look["Gear"][name]
        assert row.get("Both") == BOTH.get(name), name
        assert bool(row.get("Face")) == (name in FACE), name
        assert row["Rot"] == [0, 0, 0] and row["Part"] == LIMB[name], name
    # o lado esquerdo tem a medida do direito
    for limb in ("Hand", "UpperArm", "LowerArm", "Foot"):
        assert look["R15"]["Left" + limb] == look["R15"]["Right" + limb], limb


def test_config_kinds(look, roupas):
    """As cores, o tamanho e as peças do Config são os do boneco das fotos: a foto não mente."""
    for kind, names in CASA.items():
        k, g = look["Kinds"][kind], roupas.GUARDAS[kind]
        assert k["Outfit"] == "House" and set(k["Gear"]) == set(names + DO_FARDAS.get(kind, ())) == set(g["Gear"]), kind
        assert [*k["Scale"], k["Head"]] == pytest.approx(g["Scale"]), kind
        for field in ("Skin", "Shirt", "Pants", "Shoes", "Hips", "Boots", "Gloves"):
            assert (k.get(field) is None) == (g.get(field) is None) and (k.get(field) is None or tuple(k[field]) == tuple(g[field])), (kind, field)
        for field in ("ShortSleeves", "BareArms", "Shorts"):
            assert field == "BareArms" and kind == "CasaTrovao" or bool(k.get(field)) == bool(g.get(field)), (kind, field)
        # a pele desenhada na peça é a do dono dela
        for name in names:
            skins = {p.split("_")[1] for p in parts(name) if p.split("_")[0] == "Pele"}
            assert skins <= {hexa(k["Skin"])}, (name, skins)


def test_five_different_sizes(look):
    """Seu Zé baixinho e barrigudo, Dona Neide pequenina, Tonhão enorme, El Trovão largo e o Cavaleiro alto."""
    size = {kind: look["Kinds"][kind]["Scale"] for kind in CASA}
    ze, neide, tonhao, trovao, cavaleiro = (size[k] for k in CASA)
    assert max(max(s) for s in size.values()) <= 1.35 and min(min(s) for s in size.values()) >= 0.7
    assert neide == [min(s[i] for s in size.values()) for i in range(3)], "a menor em tudo"
    assert tonhao == [max(s[i] for s in size.values()) for i in range(3)], "o maior em tudo"
    assert ze[0] <= 0.9 and ze[2] >= 1.2 * ze[0], "baixinho e barrigudo"
    assert trovao[1] >= 1.2 * trovao[0], "largo"
    assert cavaleiro[0] >= 1.15 and cavaleiro[1] < cavaleiro[0], "alto"
    kinds = list(size)
    for i, a in enumerate(kinds):
        for b in kinds[i + 1:]:
            assert max(abs(x - y) for x, y in zip(size[a], size[b])) >= 0.15, (a, b)


def test_every_piece_has_a_simple_version(look):
    """Com o modelo em 0 o boneco continua reconhecível: o GuardBody tem a versão de bolas de cada peça."""
    assert set(MODELS) <= simple_versions()


# ------------------------------------------------------------------------------------------------------------------------------- as figurinhas


# os números das figurinhas do tempo do braço de bloco: continuam no ar no Roblox, mas mostram outra pessoa e não podem voltar para o AssetIds
VELHAS = {"104097620455765", "104958639063839", "108840188768489", "90843067507144", "87078647691339"}


@pytest.mark.parametrize("level", range(1, 6))
def test_portraits(level):
    """seg_1 a seg_5 (art/icones_guardas.py), na ordem do nível: 512 x 512, fundo transparente e o busto inteiro no quadro. No AssetIds o nome ou não tem linha (a
    figurinha espera o envio, e o painel fica sem retrato) ou tem o número da imagem nova: nunca vazio, nunca o da antiga."""
    from PIL import Image

    name = f"seg_{level}"
    with Image.open(os.path.join(ICONS, name + ".png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 4 and y0 >= 4 and x1 <= 508 and y1 <= 508 and max(x1 - x0, y1 - y0) >= 460 and min(x1 - x0, y1 - y0) >= 320, (x0, y0, x1, y1)
    with open(ASSET_IDS, encoding="utf-8") as f:
        lines = re.findall(rf"^\t{name} = .*$", f.read(), re.M)
    assert len(lines) <= 1 and all(re.fullmatch(rf'\t{name} = "rbxassetid://\d+",', v) for v in lines), lines
    assert not any(old in v for v in lines for old in VELHAS), f"{name} aponta para a figurinha antiga"
    with open(os.path.join(HERE, "..", "art", "icones_guardas.py"), encoding="utf-8") as f:
        assert f'"{name}": (busto("{list(CASA)[level - 1]}"' in f.read(), "a figurinha do nível é a do segurança do nível"


def test_the_portraits_have_their_own_outline():
    """O próximo da fila aparece como vulto, a mesma figurinha pintada de escuro: só pelo contorno, nenhum se confunde com outro."""
    from PIL import Image, ImageChops

    def shape(level):
        with Image.open(os.path.join(ICONS, f"seg_{level}.png")) as im:
            return im.getchannel("A").resize((90, 90)).point(lambda a: 255 if a > 127 else 0)

    def area(im):
        return im.histogram()[255]
    shapes = {level: shape(level) for level in range(1, 6)}
    for a in shapes:
        for b in range(a + 1, 6):
            same = area(ImageChops.multiply(shapes[a], shapes[b])) / area(ImageChops.lighter(shapes[a], shapes[b]))
            assert same <= 0.8, (a, b, round(same, 2))


# ---------------------------------------------------------------------------------------------------------------------------- o boneco vestido


@pytest.mark.parametrize("kind", CASA)
def test_nothing_below_the_floor(kind, vestidos):
    tri, own, _ = vestidos[kind, "parado"]
    low = min((p.y, o) for t, o in zip(tri, own) for p in t)
    assert -0.03 <= low[0] <= 0.05, low


@pytest.mark.parametrize("pose", POSES)
@pytest.mark.parametrize("kind", CASA)
def test_no_holes_when_dressed(kind, pose, vestidos):
    """De qualquer lado que se olhe, quase nenhum raio dá no verso de uma face (o Roblox não desenha o verso: ali apareceria um buraco). E a coxa da Dona
    Neide não fura a saia."""
    import hidden
    from mathutils import Vector

    tri, own, limbs = vestidos[kind, pose]
    soup = hidden.Soup(tri)
    lo, hi = (Vector([f(p[i] for p in soup.points) for i in range(3)]) for f in (min, max))
    hips, size = limbs["LowerTorso"]
    hem = (hips @ Vector((0, -0.8 * size.y / 0.4, 0))).y
    rng, total, back, thigh = random.Random(7), 0, [], 0
    for _ in range(8000):
        way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
        way.y = max(way.y, -0.1)
        eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
        a, b, c = tri[rng.randrange(len(tri))]
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = soup.tree.ray_cast(eye, look)
        if where is None:
            continue
        total += 1
        if look.dot(soup.normals[index]) > 0.02:
            back.append((own[index], tuple(round(x, 2) for x in where)))
        elif kind == "CasaNeide" and own[index][0] == "Corpo" and where.y > hem and on_limb(where, limbs, "RightUpperLeg", "LeftUpperLeg"):
            thigh += 1
    assert total > 7000 and len(back) <= 0.006 * total, f"{len(back)} de {total} raios no verso: {back[:10]}"
    assert thigh <= 0.004 * total, f"a coxa fura a saia em {thigh} de {total} raios"


@pytest.mark.parametrize("pose", ("andando", "voltando"))
def test_the_cape_clears_the_heel(pose, vestidos):
    """Quem vê o El Trovão andando de costas vê a capa inteira: nem a perna nem o calcanhar passam por ela."""
    from mathutils import Vector
    import hidden

    tri, own, limbs = vestidos["CasaTrovao", pose]
    soup = hidden.Soup(tri)
    hem = limbs["UpperTorso"][0].translation.y - 1.9 * limbs["UpperTorso"][1].y / 1.6
    for i in range(13):
        for j in range(14):
            where, _, index, _ = soup.tree.ray_cast(Vector((-1.2 + 0.2 * i, hem + 0.2 * j, 20)), Vector((0, 0, -1)))
            assert where is not None, "a capa não cobre as costas"
            legs = [side + part for side in ("Right", "Left") for part in ("UpperLeg", "LowerLeg", "Foot")]
            assert not on_limb(where, limbs, *legs), (own[index], tuple(round(c, 2) for c in where))
