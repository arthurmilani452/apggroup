"""A trava do inglês: quem joga em outro idioma não pode achar texto em português. Falha quando entra texto novo sem o inglês.

  - a tabela inglesa (Strings.en) não tem palavra portuguesa (o strings_spec.luau confere as chaves, os textos iguais e os {espaços});
  - toda placa e todo aviso de tecla do mapa gerado e do servidor tem a chave do texto (TextKey, ActionKey, ObjectKey);
  - o código não escreve frase na tela por fora da tabela;
  - todo nome desenhado em letra 3D ou em imagem tem a versão em inglês (art/blender/NomesIngles.py, CasasIngles.py, rótulos Pt e En).
As telas abertas de verdade, em inglês, são do tools/smoke/ingles_check.py, de onde vem também o detector (portugues).
Uma exceção nova entra na lista dela com o motivo.
"""
import ast
import glob
import math
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))

import build  # noqa: E402
import nomes_ingles  # noqa: E402
from ingles_check import portugues, tabela  # noqa: E402
from test_blender_models import BLENDER, rows  # noqa: E402
from test_builder import CONFIG, SHARED, _attrs, _kids, _lune, _name, _pos, _prop, _walk  # noqa: E402
from test_strings_used import luau_sources  # noqa: E402

PT, EN = tabela("pt"), tabela("en")
# as placas do mapa sem chave: o que está escrito nelas não é palavra
SEM_CHAVE = {"": "o código preenche (o quadro dos mais ricos)", "$": "um sinal", "0:00": "o relógio da corrida", "30:00": "o relógio da corrida (a placa da praça)",
             "KM/H": "a unidade da placa da velocidade mínima (builder/cartao.py), igual nas duas línguas"}


@pytest.fixture(scope="module")
def lugar(tmp_path_factory):
    root = ET.parse(build.build(str(tmp_path_factory.mktemp("ingles") / "m.rbxlx"))).getroot()
    return [item for top in root.findall("Item") for item in _walk(top)]


def _text(item, name):
    el = _prop(item, name)
    return "" if el is None else el.text or ""


# ------------------------------------------------------------------ a tabela e o detector

def test_detector_sees_portuguese_and_lets_english_pass():
    """O detector separa os dois lados da tabela: pega quase toda frase do português e nenhuma do inglês."""
    assert portugues("ASSALTO NA JOALHERIA") and portugues("Pão") and portugues("Volte amanhã")
    assert not portugues("HEIST AT THE JEWELERS") and not portugues("Zé cracked 3 cases!") and not portugues("+$1.5K")
    lost = [k for k, text in PT.items() if text != EN[k] and not portugues(text)]
    assert len(lost) < 40, f"o detector deixou passar {len(lost)} frases em português: {lost[:20]}"
    wrong = {k: portugues(text) for k, text in EN.items() if portugues(text)}
    assert not wrong, f"texto inglês com palavra portuguesa: {wrong}"


# ------------------------------------------------------------------ o mapa

def test_every_sign_of_the_map_has_a_key(lugar):
    """Toda placa (TextLabel) do lugar gerado tem TextKey, com o texto nos dois idiomas; sem chave, só o que não é palavra (SEM_CHAVE, ou um número)."""
    signs = [i for i in lugar if i.get("class") in ("TextLabel", "TextButton", "TextBox")]
    assert len(signs) > 200
    bad = []
    for i in signs:
        key, text = _attrs(i).get("TextKey"), _text(i, "Text")
        if (text not in SEM_CHAVE and not re.fullmatch(r"\d+", text)) if key is None else (key not in PT or key not in EN):
            bad.append((_name(i), text, key))
    assert not bad, f"placa sem o inglês (use key= em decor.sign/face_text e ponha a chave em Strings.pt e Strings.en): {bad}"


def test_every_prompt_of_the_map_has_a_key(lugar):
    prompts = [i for i in lugar if i.get("class") == "ProximityPrompt"]
    assert len(prompts) > 30
    bad = []
    for i in prompts:
        for field, key in (("ActionText", "ActionKey"), ("ObjectText", "ObjectKey")):
            if _text(i, field) and _attrs(i).get(key) not in EN:
                bad.append((_name(i), field, _text(i, field), _attrs(i).get(key)))
    assert not bad, f"aviso de tecla sem o inglês: {bad}"


# ------------------------------------------------------------------ o código

LITERAL = r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\]|\\.)*`'
# quem recebe a frase é o registro de erros do servidor (o nome da tarefa que falhou), nunca a tela
LOG = re.compile(r'\b(?:[Ww]arn|print|error|assert|try|after|safely|guard|loop|forever|later)\s*\(|"\[\w+\] ')
LOG_SOLTO = {" s para montar o R15: corpo de blocos (tenta o R15 de novo em ", "ficha que não dá para ler: fica como está"}  # a segunda metade de um deles
POR_FORA = {  # arquivo -> o motivo de ter frase em português fora da tabela
    "LoadingRules.luau": "a tela de carregar roda antes da tabela chegar: tem a dela, nos dois idiomas (carregando_spec.luau)",
    "PlazaMonthRules.luau": "os motivos que o teste do calendário da praça lê (plaza_month_spec.luau)",
    "Config.luau": "o nome de dentro da casa, da cerca, da zona e de cada pessoa (Name): o jogo se acha por ele e não escreve nenhum",
    "WeatherRules.luau": "o nome de dentro da zona (Config.Zones)",
}
NA_TELA = {"GR4N4", "VIP"}  # texto fixo igual nas duas línguas: a placa do carro-forte e quem está sem nome na vitrine da loja


def _code():
    return {os.path.basename(f): text for f, text in luau_sources().items()}


def test_code_writes_no_portuguese_outside_the_table():
    bad = []
    for name, text in _code().items():
        for line in text.split("\n") if name not in POR_FORA else ():
            if LOG.search(line):
                continue
            for m in re.finditer(LITERAL, line):
                phrase = m.group(0)[1:-1]
                if any(PT.get(key) == phrase for key in re.findall(r'"([A-Z][A-Z0-9_]+)"', line)):
                    continue  # a chave vai junto, na mesma linha, e o português dela é este: a tela troca pelo idioma da pessoa
                if len(phrase) > 1 and phrase not in LOG_SOLTO and re.search(r" |[À-ÿ]", phrase) and portugues(phrase) and not re.search(r"(?:Action|Object)Text|makePrompt", line):
                    bad.append(f"{name}: {phrase}   ({line.strip()[:90]})")
    assert not bad, "frase em português no código (ponha em Strings, nos dois idiomas, e use Locale.T):\n  " + "\n  ".join(bad)


def test_code_puts_no_fixed_word_on_the_screen():
    """Text = "palavra" direto na tela: só chave da tabela ou o que é igual nas duas línguas (NA_TELA)."""
    bad = [f"{name}: {m.group(0)}" for name, text in _code().items() if name != "LoadingRules.luau"
           for m in re.finditer(r'\b(?:Text|PlaceholderText)\s*=\s*"([^"\n]*[A-Za-zÀ-ÿ]{2}[^"\n]*)"', text) if m.group(1) not in EN and m.group(1) not in NA_TELA]
    assert not bad, f"palavra fixa na tela (use Locale.T): {bad}"


def test_server_prompts_carry_the_keys():
    """O aviso de tecla que o servidor cria leva o texto em português só de reserva: a tela traduz pela chave (PromptFilter)."""
    seen, bad = 0, []
    for name, text in _code().items():
        for chunk in text.split('Instance.new("ProximityPrompt")')[1:]:
            chunk = chunk[:1800]
            for field, key in (("ActionText", "ActionKey"), ("ObjectText", "ObjectKey")):
                m = re.search(field + r"[^=\n]*=\s*(.*)", chunk)
                if m and "Locale.T" not in m.group(1):
                    seen += 1
                    if f'"{key}"' not in chunk:
                        bad.append((name, field, m.group(1)[:60]))
    assert seen > 15 and not bad, f"aviso de tecla do servidor sem a chave do idioma: {bad}"


def test_goodbye_messages_speak_the_language_of_the_player():
    """O texto de quem sai do servidor é do Roblox, não da nossa tela: o servidor escolhe o idioma da pessoa (Locale.For)."""
    calls = [(name, m.group(1), m.group(2)) for name, text in _code().items() for m in re.finditer(r"\b(\w+):Kick\((.*)", text)]
    assert len(calls) >= 3
    for name, who, rest in calls:
        m = re.match(r'Locale\.For\(' + who + r', "(\w+)"\)', rest)
        assert m and m.group(1) in EN, f"aviso de saída sem o idioma da pessoa (use Locale.For({who}, chave)): {name}: {rest[:80]}"


# ------------------------------------------------------------------ o que é desenhado: letra 3D

DUAS_LINGUAS = "o mesmo modelo tem as duas letras (rótulos Pt e En: signs_spec.luau)"
DESENHADO = {  # script -> (as frases em português que ele desenha, onde está o inglês delas)
    "CasaDentroA.py": ({"CÉU", "SÓ VOLTE RICO", "NÃO É", "ROUBADO", "O PLANO", "MEU CURRÍCULO", "FRÁGIL", "BANCO DO MALANDRO", "LEVA O CASAQUINHO!", "COFRINHO DA VÓ",
                        "NÃO CONTE À VÓ", "CLUBE DO ASSALTO", "POLÍCIA NÃO ENTRA", "GOLPE"}, "CasasIngles.py: CasaDentro1En e CasaDentro2En vão por cima"),
    "CasaDentroB.py": ({"LAR DOCE", "GOLPE"}, "CasasIngles.py: CasaDentro3En vai por cima (a placa PARE também)"),
    "Cofrao.py": ({"CENTRO FINANCEIRO", "BANCO", "COFRÃO"}, DUAS_LINGUAS),
    "Entradas.py": ({"DESERTO", "BAIRRO", "PRAIA", "BAIRRO NOBRE", "ROUBE A", "AVENIDA", "CIDADE", "NOVAS", "ZONAS"}, DUAS_LINGUAS),
    "Fardas.py": ({"POLÍCIA"}, "só na folha de conferir: no jogo o colete é o texto GUARD_VEST_POLICE"),
    "FerroVelho.py": ({"FERRO-VELHO"}, DUAS_LINGUAS),
    "Letreiros.py": ({"PASTEL", "& CIA", "POSTO", "ESTRADA", "ELETRO", "JOALHERIA", "ESTRELA", "MARÉ", "FIADO", "SÓ", "AMANHÃ"}, DUAS_LINGUAS),
    "Lojinhas.py": ({"PÃO & PROSA", "GELA COCO", "PULA-PULA", "RELOJOARIA"}, "NomesIngles.py: um modelo por loja, no lugar da letra antiga"),
    "Museu.py": ({"MUSEU DO SOL"}, "NomesIngles.py: NomeMuseuEn, no lugar da letra antiga"),
    "RuaNova.py": ({"DEVAGAR"}, DUAS_LINGUAS),
    "SalaRelojoaria.py": ({"VOLTO JÁ"}, DUAS_LINGUAS),
    # as seis lojas de 27/12: o nome já nasce com as duas letras na Fachada (test_new_shops_have_both_names)
    **{f"Loja{sid}.py": ({PT["SIGN_" + sid].upper()}, DUAS_LINGUAS) for sid in ("PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio") if "SIGN_" + sid in PT},
}


def _drawn(path):
    """As frases em MAIÚSCULAS e em português dos textos de um script do Blender, fora das explicações."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr)}
    texts = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs}
    return {t for t in texts if t == t.upper() and "\n" not in t and re.search(r"[A-ZÀ-Ú]{2}", t) and not re.fullmatch(r"[0-9A-F]{6}", t) and portugues(t)}


def test_every_drawn_word_has_its_english():
    found = {os.path.basename(p): _drawn(p) for p in sorted(glob.glob(os.path.join(BLENDER, "*.py")))}
    found = {name: words for name, words in found.items() if words and name != "CasasIngles.py"}  # este repete a frase antiga para medir o espaço dela
    known = {name: words for name, (words, _) in DESENHADO.items() if os.path.exists(os.path.join(BLENDER, name))}
    assert found == known, "letra 3D em português: faça a letra em inglês e ponha a frase aqui, com o lugar dela"
    drawn_again = open(os.path.join(BLENDER, "CasasIngles.py"), encoding="utf-8").read()
    left = {w for name in ("CasaDentroA.py",) for w in found[name] if f'"{w}"' not in drawn_again}
    assert left == {"BANCO DO MALANDRO"}, "frase da casa sem a troca em CasasIngles.py (a do cofre é tampada pela placa inteira)"


def test_new_shops_have_both_names():
    """As lojas novas: a Fachada tem o nome em 3D nas duas línguas (NomePt e NomeEn), e o inglês desenhado é o da tabela (SIGN_)."""
    models, seen = rows(), 0
    for script in sorted(glob.glob(os.path.join(BLENDER, "Loja*.py"))):
        sid = os.path.basename(script)[4:-3]
        if "SIGN_" + sid not in EN or f"Fachada{sid}" not in models:
            continue
        seen += 1
        labels = {p.split("_")[0] for p in models[f"Fachada{sid}"]["parts"]}
        assert {"NomePt", "NomeEn"} <= labels, (sid, labels)
        assert f'"{EN["SIGN_" + sid].upper()}"' in open(script, encoding="utf-8").read(), f"o nome em inglês da {sid} no 3D não é o da tabela ({EN['SIGN_' + sid]})"
    assert seen >= 5


def _constant(script, name):
    tree = ast.parse(open(os.path.join(BLENDER, script), encoding="utf-8").read())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == name)


def test_english_names_of_the_buildings_are_the_table_names():
    """A letra 3D em inglês diz o mesmo nome que a placa em blocos (SIGN_) e que os avisos (SHOP_)."""
    names = _constant("NomesIngles.py", "TEXTOS")
    assert set(names) == set(nomes_ingles.COVERS)
    for place, text in names.items():
        assert text == EN["SHOP_MuseuSol" if place == "Museu" else "SIGN_" + place].upper(), place


def test_english_models_are_only_for_who_reads_english(lugar):
    """Cada prédio com a letra antiga tem, ao lado da âncora dele e no mesmo lugar, a do nome em inglês: escondida para os outros (Alpha_), e
    dizendo que letra antiga some (Covers) quando ela chega."""
    models = rows()
    config = open(CONFIG, encoding="utf-8").read()
    for place, (sibling, old) in nomes_ingles.COVERS.items():
        name = nomes_ingles.model_name(place)
        found = [(parent, i) for parent in lugar for i in parent.findall("Item") if _attrs(i).get("Model3D") == name]
        assert len(found) == 1 and re.search(rf"^\t{name} = \d+,", config, re.M), name
        parent, sign = found[0]
        building = _kids(parent)[sibling]
        a, b = _kids(sign)["Anchor"], _kids(building)["Anchor"]
        assert math.dist(_pos(a), _pos(b)) < 1e-6 and [_prop(a, "CFrame").find(k).text for k in ("R00", "R02")] == [_prop(b, "CFrame").find(k).text for k in ("R00", "R02")], place
        attrs = _attrs(sign)
        labels = {p.split("_")[0] for p in models[name]["parts"]} - {"Pivot"}
        assert labels and all(attrs.get("Alpha_" + label) == 1 for label in labels), (place, labels)
        assert attrs["Covers"] == f"{sibling}:{','.join(old)}"
        drawn = {p.split("_")[0] for p in models[_attrs(building)["Model3D"]]["parts"]}
        assert set(old) <= drawn, (place, "a letra antiga mudou de rótulo", drawn)


def _fbx(name):
    """{rótulo: (triângulos, a altura mais baixa, a mais alta)} de um FBX, em studs."""
    bpy = pytest.importorskip("bpy")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", name + ".fbx"))
    out = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            label, high = o.name.split("_")[0], [(o.matrix_world @ v.co).z * 100 for v in o.data.vertices]
            weigh, low, top = out.get(label, (0, math.inf, -math.inf))
            out[label] = (weigh + sum(len(face.vertices) - 2 for face in o.data.polygons), min(low, *high), max(top, *high))
    return out


def test_new_letters_take_the_place_of_the_old_ones():
    """A conta dos triângulos por vista (test_builder) supõe que o nome em inglês entra no lugar da letra antiga: o peso dela é o do FBX que está
    no jogo, com os rótulos que o Covers esconde. E o nome novo fica na altura do antigo (a caixa do modelo desce ao chão só por causa do pivô)."""
    assert set(nomes_ingles.OLD) == set(nomes_ingles.COVERS)
    for place, (sibling, old) in nomes_ingles.COVERS.items():
        was, now = _fbx("MuseuPredio" if place == "Museu" else sibling + place), _fbx(nomes_ingles.model_name(place))
        assert sum(was[label][0] for label in old) == nomes_ingles.OLD[place], (place, {label: was.get(label) for label in old})
        low, top = min(was[label][1] for label in old), max(was[label][2] for label in old)
        for label, (_, bottom, high) in now.items():
            assert label == "Pivot" or low - 0.8 < bottom and high < top + 0.8, (place, label, "fora do lugar da letra antiga", bottom, high, low, top)
    assert nomes_ingles.replaced("NomeMuseuEn") == nomes_ingles.OLD["Museu"] and nomes_ingles.replaced("MuseuPredio") == nomes_ingles.replaced(None) == 0


def test_houses_with_words_have_the_english_over_them():
    names = rows()
    config = open(CONFIG, encoding="utf-8").read()
    for level in (1, 2, 3):  # a 4 não tem nada escrito
        assert f"CasaDentro{level}En" in names and re.search(rf"^\tCasaDentro{level}En = \d+,", config, re.M), level
    code = _code()["HomeInside.luau"]
    assert re.search(r'if Locale\.Language\(\) == "en" then FX\.Prop\("CasaDentro" \.\. level \.\. "En"\) else nil', code)


# ------------------------------------------------------------------ as fotos dos lugares

KIT = os.path.join(HERE, "..", "art", "kit")
UMA_FOTO_SO = {  # a foto que serve para as duas línguas, e por quê
    "arcade": "o nome é igual nas duas", "arcade2": "idem (a foto nova, com a Cidade Neon mais escura)", "base": "não aparece letreiro nenhum",
}


def test_photo_of_every_place_has_the_english_sign():
    """A foto de um lugar (os golpes no celular e a Estante) mostra o letreiro: cada uma tem a irmã _en, do mesmo tamanho e com linha no AssetIds."""
    places = {os.path.basename(p)[len("toy_foto_"):-4] for p in glob.glob(os.path.join(KIT, "toy_foto_*.png"))}
    english = {p[:-3] for p in places if p.endswith("_en")}
    plain = {p for p in places if not p.endswith("_en")}
    assert plain - english == set(UMA_FOTO_SO), f"falta a foto _en, ou o motivo em UMA_FOTO_SO: {sorted((plain - english) ^ set(UMA_FOTO_SO))}"
    assert english <= plain, f"foto _en sem a de sempre: {sorted(english - plain)}"
    ids = open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8").read()
    for place in english:
        with Image.open(os.path.join(KIT, f"toy_foto_{place}.png")) as old, Image.open(os.path.join(KIT, f"toy_foto_{place}_en.png")) as new:
            assert new.size == old.size and new.tobytes() != old.tobytes(), place
        assert re.search(rf'^\ttoy_foto_{place}_en = "', ids, re.M), f"toy_foto_{place}_en falta no AssetIds"


def _photos(tmp_path, ids, places):
    """O que o Toy.Photo responde em inglês e depois em português, com esses IDs."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    photo = re.search(r"^function Toy\.Photo\(.*?^end\n", _code()["Toy.luau"], re.M | re.S)[0]
    script = tmp_path / "foto.luau"
    script.write_text("local AssetIds: { [string]: string } = { " + ", ".join(f'{k} = "{v}"' for k, v in ids.items()) + ' }\nlocal lang, Toy = "en", {}\n'
                      "local Locale = { Language = function() return lang end }\n" + photo
                      + 'local seen = {}\nfor _, l in { "en", "pt" } do\n\tlang = l\n\tfor _, p in { ' + ", ".join(f'"{p}"' for p in places)
                      + ' } do table.insert(seen, Toy.Photo(p)) end\nend\nprint(table.concat(seen, " "))\n', encoding="utf-8")
    return subprocess.run([lune, "run", str(script)], check=True, capture_output=True, text=True).stdout.split()


def test_photo_follows_the_language_and_waits_for_its_id(tmp_path):
    """Toy.Photo: a foto em inglês só para quem lê em inglês, e só depois de enviada; as duas telas que mostram foto de lugar pegam por ele."""
    out = _photos(tmp_path, {"toy_foto_padaria_en": "", "toy_foto_posto_en": "rbxassetid://1"}, ("Padaria", "Posto", "Arcade"))
    assert out == ["toy_foto_padaria", "toy_foto_posto_en", "toy_foto_arcade", "toy_foto_padaria", "toy_foto_posto", "toy_foto_arcade"]
    code = _code()
    assert "Toy.Photo(goal)" in code["PhonePanel.luau"] and "Toy.Photo(shopId)" in code["ShelfPanel.luau"]
    assert not [n for n, text in code.items() if n != "Toy.luau" and '"toy_foto_"' in text]


def test_newer_photo_of_a_place_replaces_the_old_one_only_with_an_id(tmp_path):
    """O lugar que mudou de cara tem a foto nova com um 2 no nome (a antiga está no ar e não muda): ela só entra depois de enviada, cada língua por si."""
    old = {"toy_foto_arcade": "rbxassetid://1", "toy_foto_eletronicos": "rbxassetid://2", "toy_foto_eletronicos_en": "rbxassetid://3"}
    places = ("Arcade", "Eletronicos")
    new = {"toy_foto_arcade2": "", "toy_foto_eletronicos2": "", "toy_foto_eletronicos2_en": ""}
    assert _photos(tmp_path, {**old, **new}, places) == ["toy_foto_arcade", "toy_foto_eletronicos_en", "toy_foto_arcade", "toy_foto_eletronicos"]
    half = {**new, "toy_foto_arcade2": "rbxassetid://4", "toy_foto_eletronicos2": "rbxassetid://5"}
    assert _photos(tmp_path, {**old, **half}, places) == ["toy_foto_arcade2", "toy_foto_eletronicos_en", "toy_foto_arcade2", "toy_foto_eletronicos2"]
    full = {**half, "toy_foto_eletronicos2_en": "rbxassetid://6"}
    assert _photos(tmp_path, {**old, **full}, places) == ["toy_foto_arcade2", "toy_foto_eletronicos2_en", "toy_foto_arcade2", "toy_foto_eletronicos2"]
