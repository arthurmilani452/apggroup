"""A entrada do jogo: a tela de carregamento (ReplicatedFirst) no lugar gerado e no pacote, e a cena de abertura (Config.Opening) no mapa."""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "builder"))

import build  # noqa: E402


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def prop(item, name):
    el = next((e for e in item.find("Properties") if e.get("name") == name), None)
    return None if el is None else el.text


@pytest.fixture(scope="module")
def first(tmp_path_factory):
    root = ET.parse(build.build(str(tmp_path_factory.mktemp("lugar") / "a.rbxlx"))).getroot()
    service = next(i for i in root.findall("Item") if i.get("class") == "ReplicatedFirst")
    return {prop(i, "Name"): i for i in service.findall("Item")}


def test_carregamento_no_replicatedfirst(first):
    kinds = {name: item.get("class") for name, item in first.items()}
    assert kinds == {"Loading": "LocalScript", "LoadingRules": "ModuleScript", "LoadingView": "ModuleScript", "LoadingLetters": "ModuleScript", "LoadingImages": "ModuleScript"}
    for name, file in {"Loading": "Loading.client.luau", **{n: n + ".luau" for n in ("LoadingRules", "LoadingView", "LoadingLetters")}}.items():
        assert prop(first[name], "Source").strip() == read("src", "ReplicatedFirst", file).strip()


def test_imagens_do_carregamento_sao_as_do_assetids(first):
    """A cópia que viaja com o ReplicatedFirst tem os mesmos IDs do Shared/AssetIds: nada escrito à mão."""
    ids = dict(re.findall(r'(\w+) = "(rbxassetid://\d+)"', read("src", "ReplicatedStorage", "Shared", "AssetIds.luau")))
    got = dict(re.findall(r'(\w+) = "(rbxassetid://\d+)"', prop(first["LoadingImages"], "Source")))
    assert got == {k: ids[k] for k in (*build.LOADING_IMAGES, build.LOADING_SOUND) if k in ids}


def test_imagem_sem_id_fica_de_fora():
    """Sem a foto do letreiro (ou sem uma parte dela), a tela se vira com o nome em texto."""
    some = prop_source(build.loading_images({"entrada_pt_neve_1": "rbxassetid://1", "outra": "rbxassetid://3"}))
    assert 'entrada_pt_neve_1 = "rbxassetid://1"' in some and "outra" not in some
    assert "rbxassetid" not in prop_source(build.loading_images({})).split("return", 1)[1]


def test_o_clique_da_letra_e_o_mesmo_nome_dos_dois_lados():
    """O som que o build leva é o que a tela procura, e sem ele a tela só fica muda."""
    assert f'Name = "{build.LOADING_SOUND}"' in read("src", "ReplicatedFirst", "LoadingRules.luau")
    assert f'{build.LOADING_SOUND} = "rbxassetid://7"' in prop_source(build.loading_images({build.LOADING_SOUND: "rbxassetid://7"}))
    assert "if images[Rules.Click.Name] then" in read("src", "ReplicatedFirst", "Loading.client.luau")


def test_as_imagens_pedidas_sao_as_que_a_tela_procura():
    """O build leva a foto (duas metades, com e sem neve) e as letras de cada língua: os nomes do LoadingRules.Image, e nenhum a mais."""
    rules = read("src", "ReplicatedFirst", "LoadingRules.luau")
    assert "`entrada_{lang}_letras`" in rules and "`entrada_{lang}_{season}_{part}`" in rules
    langs, seasons = re.findall(r"^\t(pt|en) = \{$", rules, flags=re.M), set(re.findall(r'"(neve|normal)"', rules))
    want = {f"entrada_{lang}_{part}" for lang in langs for part in ["letras"] + [f"{s}_{n}" for s in seasons for n in (1, 2)]}
    assert set(build.LOADING_IMAGES) == want and len(want) == 10


def prop_source(inst):
    return inst.props["Source"][1] if isinstance(inst.props["Source"], tuple) else inst.props["Source"]


def test_carregamento_nao_depende_do_resto_do_jogo():
    """O ReplicatedFirst chega antes de tudo: os scripts dele só pedem uns aos outros."""
    for name in os.listdir(os.path.join(ROOT, "src", "ReplicatedFirst")):
        code = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", read("src", "ReplicatedFirst", name), flags=re.S)
        assert "ReplicatedStorage" not in code, name
        for target in re.findall(r"require\(([^\n]*)\)", code):
            if target == "module":
                continue  # o LoadingImages, achado na mesma pasta
            assert re.match(r"(script\.Parent|folder):WaitForChild\(\"Loading\w+\"", target), f"{name}: {target}"


def test_o_pacote_leva_o_replicatedfirst():
    assert 'pack("ReplicatedFirst"' in read("tools", "pacote", "montar.luau")
    assert re.search(r'for _, key in \{[^}]*"ReplicatedFirst"', read("tools", "pacote", "pacote.py"))


def test_modelos_da_cena_existem():
    """Todo modelo e som que a cena de abertura pede está no jogo (nenhum nome inventado); sem ID, só o que ela marca como Optional."""
    config = read("src", "ReplicatedStorage", "Shared", "Config.luau")
    block = config.split("Config.Opening = {", 1)[1].split("\n}\n", 1)[0]
    models = set(re.findall(r"^\t(\w+) = \d{6,},", config, flags=re.M))
    names, extra = set(re.findall(r'Model = "(\w+)"', block)), set(re.findall(r'Model = "(\w+)", Optional = true', block))
    assert {"Viatura", "CascaBanana", "Helicoptero"} == names and names - extra <= models, names - models
    assert "Malote" in models  # o saco do ladrão
    with open(os.path.join(ROOT, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        assert extra <= {row["name"] for row in json.load(f)}
    sounds = config.split("Config.Sounds = {", 1)[1].split("\n}\n", 1)[0]
    asked = re.findall(r'\{ [\d.]+, "(\w+)" \}', block)
    assert len(asked) >= 6
    made = {key: file for file, key in re.findall(r'"(\w+)": "(\w+)"', read("art", "sons", "golpes.py"))}
    for name in asked + ["Siren"]:
        got = re.search(r"\b" + name + r" = \"(rbxassetid://\d+)?\"", sounds)
        # som novo, que ainda não subiu: a chave vazia (muda) e o arquivo pronto para enviar
        assert got and (got.group(1) or os.path.exists(os.path.join(ROOT, "art", "sons", "golpes", made[name] + ".ogg"))), name


def test_nada_de_logo_por_cima_do_letreiro():
    """O nome do jogo na entrada é o letreiro da avenida: nem a cena nem o título desenham logo, palavra grande ou clarão."""
    cut = read("src", "StarterPlayer", "StarterPlayerScripts", "Cutscenes.luau").split("function Cutscenes.Title(", 1)[1]
    scene = read("src", "StarterPlayer", "StarterPlayerScripts", "Opening.luau")
    for code in (cut, scene):
        assert "UI.burst" not in code and "GAME_NAME" not in code and '"Logo"' not in code and "Clarao" not in code
    assert "OpeningRules.Camera(shot, 0)" in cut  # a vista do título é o primeiro quadro da abertura


def test_ninguem_fica_preso_no_titulo():
    """O título avisa a tela de carregamento em todos os caminhos: pronto, saindo e quando falha."""
    cut = read("src", "StarterPlayer", "StarterPlayerScripts", "Cutscenes.luau")
    main = read("src", "StarterPlayer", "StarterPlayerScripts", "ClientMain.client.luau")
    assert cut.count('SetAttribute("TitleStage", "Pronto")') == 1 and len(re.findall(r"^\t+ready\(\)$", cut, flags=re.M)) == 4
    assert 'SetAttribute("TitleStage", "Pronto")' in main.split("titleSent = true", 1)[1].split("\n", 3)[1]


def test_o_boneco_escondido_sempre_volta():
    """Atrás da cena de abertura o boneco fica invisível e sem controles; todo jeito de sair passa pelo mesmo lugar, que os devolve."""
    cut = read("src", "StarterPlayer", "StarterPlayerScripts", "Cutscenes.luau")
    title = cut.split("function Cutscenes.Title(", 1)[1]
    assert title.count("pcall(onPlay)") == 1 and title.count("double.Free()") == 1  # um aviso só ao servidor, uma saída só
    free = title.split("local function releaseCamera(", 1)[1].split("\n\tend\n", 1)[0]
    assert "pcall(restoreCamera)" in free and "double.Free()" in free
    assert title.count("releaseCamera(") == 2 and "leave(false)" in title and "leave(true)" in title
