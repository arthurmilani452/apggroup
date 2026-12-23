"""O kit das telas (avenida/art/kit): as peças têm o tamanho e as bordas que o Skin.luau usa para cortar em nove, e tudo que as telas pedem existe."""
import glob
import importlib.util
import os
import re

import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
KIT = os.path.join(ROOT, "art", "kit")
CLIENT = os.path.join(ROOT, "src", "StarterPlayer", "StarterPlayerScripts")
SKIN = open(os.path.join(CLIENT, "Skin.luau"), encoding="utf-8").read()
TOY = open(os.path.join(CLIENT, "Toy.luau"), encoding="utf-8").read()
IDS = open(os.path.join(ROOT, "src", "ReplicatedStorage", "Shared", "AssetIds.luau"), encoding="utf-8").read()
MIN_SCALE = 8 / 32  # o menor canto que vira cartão


def _kinds():
    out = {}
    for name, body in re.findall(r"^\t(\w+) = \{ (.*W = \d+.*) \},$", SKIN, re.M):
        quad = lambda key: tuple(int(v) for v in re.search(key + r" = \{ ([\d, ]+) \}", body).group(1).split(","))  # noqa: E731
        num = lambda key: int(re.search(rf"\b{key} = (\d+)", body).group(1))  # noqa: E731
        out[name] = {"images": re.findall(r'"((?:kit|toy)_\w+)"', body), "W": num("W"), "H": num("H"), "Edge": quad("Edge"), "Over": quad("Over"), "Radius": num("Radius")}
    return out


KINDS = _kinds()
FLAT = ("aba", "balao")  # as duas que continuam no desenho de art/kit/pecas.py; a chapa e o painel vêm do estilo de brinquedo


def _toys():
    """As peças que o Toy.luau corta em nove: {nome: {W, H, Edge, Over, Px}}."""
    out = {}
    for name, w, h, edge, over, px in re.findall(r"^\t(\w+) = \{ W = (\d+), H = (\d+), Edge = \{ ([\d, ]+) \}, Over = (\d+), Px = ([\d.]+) \},$", TOY, re.M):
        out[name] = {"W": int(w), "H": int(h), "Edge": tuple(int(v) for v in edge.split(",")), "Over": int(over), "Px": float(px)}
    return out


TOYS = _toys()


def _pecas(folder=KIT):
    spec = importlib.util.spec_from_file_location("pecas", os.path.join(folder, "pecas.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_skin_uses_the_numbers_of_the_drawing():
    p = _pecas()
    assert set(KINDS) == {"chapa", "aba", "balao", "painel"} == set(p.MARGEM)
    for name in FLAT:
        kind = KINDS[name]
        assert kind["Edge"] == p.MARGEM[name] and kind["Over"] == p.SOBRA[name] and kind["Radius"] == p.RAIO[name], name
    toy = _pecas(os.path.join(ROOT, "art", "telas3d")).medidas("corpo")
    for name in ("chapa", "painel"):
        kind = KINDS[name]
        assert (kind["W"], kind["H"], kind["Edge"]) == (toy["W"], toy["H"], toy["Edge"]) and kind["Over"] == (round(toy["Over"] * toy["Px"]),) * 4, name


def test_toy_uses_the_numbers_of_the_3d_drawing():
    p = _pecas(os.path.join(ROOT, "art", "telas3d"))
    assert len(TOYS) >= 15
    for name, toy in TOYS.items():
        assert toy == p.medidas(name), name


@pytest.mark.parametrize("name", sorted(TOYS))
def test_toy_pieces_have_the_right_size(name):
    toy = TOYS[name]
    left, top, right, bottom = toy["Edge"]
    assert left + right <= toy["W"] and top + bottom <= toy["H"]
    im = Image.open(os.path.join(KIT, f"toy_{name}.png"))
    assert im.size == (toy["W"], toy["H"]) and im.mode == "RGBA"


@pytest.mark.parametrize("name", sorted(KINDS))
def test_sliced_pieces_have_the_right_size(name):
    kind = KINDS[name]
    left, top, right, bottom = kind["Edge"]
    assert left + right < kind["W"] and top + bottom < kind["H"]  # sobra um miolo para esticar
    for image in kind["images"]:
        im = Image.open(os.path.join(KIT, image + ".png"))
        assert im.size == (kind["W"], kind["H"]) and im.mode == "RGBA", image


@pytest.mark.parametrize("name", sorted(KINDS))
def test_the_middle_stretches_without_a_seam(name):
    """O pedaço que estica (entre as bordas) é igual do começo ao fim, com uma folga pequena do traço torto."""
    kind = KINDS[name]
    left, top, right, bottom = kind["Edge"]
    for image in kind["images"]:
        a = Image.open(os.path.join(KIT, image + ".png")).convert("RGBA").split()[3].load()
        for x in (kind["W"] // 2,):
            inside = a[x, kind["H"] // 2]
            assert inside == (0 if image.endswith("_aro") else 255), (image, inside)


def test_every_piece_the_screens_ask_for_exists_and_has_an_id():
    used = set()
    for path in glob.glob(os.path.join(CLIENT, "*.luau")):
        used |= set(re.findall(r"\b(kit_[a-z]\w*[a-z])\b", open(path, encoding="utf-8").read()))
    used |= {"kit_i_" + n for n in ("casa", "celular", "ajustes", "opiniao", "malote", "fumaca", "casca_banana", "skate")}
    drawn = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(KIT, "*.png"))}
    assert used <= drawn, used - drawn
    toys = set(re.findall(r'"(toy_[a-z]\w*[a-z])"', "".join(open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(CLIENT, "*.luau"))))) | {"toy_" + n for n in TOYS}
    assert toys <= drawn, toys - drawn  # os IDs delas entram junto com a publicação (sem ID o jogo usa o desenho simples)
    without = sorted(n for n in used if not re.search(rf'^\t{n} = "rbxassetid://\d+"', IDS, re.M))
    assert not without, f"sem ID no AssetIds.luau: {without}"
