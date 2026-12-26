"""O Natal na tela do jogador (docs/superpowers/plans/2026-12-23-avenida-natal.md, Frente C). As contas (luzes, placa, itens, a vez do
cartão, a neve por zona) são do natal_tela_spec.luau; as telas montadas e tocadas, do avenida/tools/smoke/screens_check.py --natal, num
servidor do Roblox. Aqui fica o que dá para conferir lendo os arquivos:
  • quem liga o quê (ClientMain, Critters, Weather) e que um módulo que falha não derruba a tela;
  • nada por quadro, e nada de varrer o mapa;
  • as chaves de texto são as do plano, com o mesmo texto;
  • o gorro de cada bichinho assenta na cabeça desenhada no Bichinhos.py (a barra nem enterrada, nem boiando);
  • os gorros e a cena cabem no teto de triângulos por vista."""
import json
import math
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(AVENIDA, "tools", "smoke"))

import screens_check  # noqa: E402
import test_builder as tb  # noqa: E402

CLIENT = os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
PLAN = os.path.join(AVENIDA, "..", "docs", "superpowers", "plans", "2026-12-23-avenida-natal.md")
NEW_ART = {"presente", "noel", "som_natal_presente", "som_natal_caixinha"}  # ainda podem não ter ID: a tela não pode depender deles
HAT_LIMIT = 200  # o teto de triângulos do GorroNatal no plano
SCENE_LIMIT = 26000  # o teto do Natal inteiro na praça, no plano
KINDS = ("Pombo", "Caranguejo", "Cachorro", "Gato")
BAR, TUBE = 0.385, 0.115  # a barra do gorro (art/blender/Natal.py): o raio do meio dela e a grossura, com 1 stud de largura


def _read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def _code(*parts):
    """O arquivo sem os comentários (o cabeçalho cita nomes que o código não usa)."""
    text = re.sub(r"--\[\[.*?\]\]", "", _read(*parts), flags=re.S)
    return re.sub(r"--[^\n]*", "", text)


def _hats():
    rows = re.findall(r"^\t(\w+) = \{ Scale = ([\d.]+), At = \{ ([^}]*) \}, Tilt = ([\d.]+) \},$", _read(SHARED, "NatalScreenRules.luau"), re.M)
    return {n: (float(s), tuple(float(v) for v in at.split(",")), float(t)) for n, s, at, t in rows}


# ---------------------------------------------------------------------------- quem liga o quê

def test_client_main_wires_natal():
    """O ClientMain carrega o Natal num pcall (com um substituto mudo), entrega o State e o Event "NatalGift", e o liga junto dos outros
    do mundo na tela, com a coluna dos avisos."""
    main = _read(CLIENT, "ClientMain.client.luau")
    assert re.search(r'local natalLoaded, Natal = pcall\(function\(\)\n\treturn require\(script\.Parent:WaitForChild\("Natal"\)\)', main)
    stub = re.search(r"Natal = \{ (.*) \}\n", main).group(1)
    module = _code(CLIENT, "Natal.luau")
    called = set(re.findall(r"\bNatal\.(\w+)\(", main))
    assert called == {"Start", "SetSnapshot", "Gift"}
    for name in called:
        assert f"{name} = function() end" in stub and f"function Natal.{name}(" in module, name
    assert re.search(r'elseif kind == "NatalGift" then\n\t+Natal\.Gift\(data\)', main)
    assert re.search(r"\t\tNatal = function\(\)\n\t+Natal\.Start\(\{ Host = toastHost,", main)


def test_natal_never_works_per_frame():
    """Sem ligação por quadro; as lâmpadas são achadas só na pasta do Natal e na decoração da praça; o laço espera no mínimo 0,2 s perto e
    1 s longe, e só roda com o atributo Natal do Workspace."""
    code = _code(CLIENT, "Natal.luau")
    assert not re.search(r"RenderStepped|Heartbeat|PreRender|PreSimulation|\bStepped\b|BindToRenderStep", code)
    assert code.count(":GetDescendants()") == 1 and "for _, d in root:GetDescendants() do" in code
    assert re.search(r'child\.Name == "Natal" then', code) and re.search(r'elseif child\.Name ~= "PlazaDecor" then\n\t+return', code)
    near, far = re.search(r"^local NEAR, FAR = ([\d.]+), ([\d.]+)", code, re.M).groups()
    assert float(near) >= 0.2 and float(far) >= 1
    assert "while on() do" in code and 'Workspace:GetAttribute("Natal") == true' in code
    rules = _read(SHARED, "NatalScreenRules.luau")
    assert re.search(r"\.Step = 0\.6\b", rules) and re.search(r"\.LightRange = 220\b", rules) and re.search(r"\.MusicRange = 70\b", rules)


def test_new_art_is_optional():
    """Toda imagem e todo som que a tela do Natal usa já tem ID, ou é um dos quatro novos, que ela confere antes de usar."""
    ids = set(re.findall(r"^\t(\w+) = \"rbxassetid://", _read(SHARED, "AssetIds.luau"), re.M))
    code = _code(CLIENT, "Natal.luau")
    used = set(re.findall(r"\bAssetIds\.(\w+)", code))
    assert NEW_ART <= used and used - NEW_ART <= ids, used - NEW_ART - ids
    assert "if AssetIds.presente then" in code and "if AssetIds.noel then" in code
    for name in ("som_natal_presente", "som_natal_caixinha"):
        assert re.search(rf"local id = AssetIds\.{name}\n\t+if not id then\n\t+return", code), name
    icons = set(re.findall(r'= "(\w+)"', re.search(r"local ICON.*?\nlocal DECODER[^\n]*", _read(SHARED, "NatalScreenRules.luau"), re.S).group(0)))
    # o biscoito de ouro só vem nos presentes por tempo de jogo (Shared/GiftRules), que usam a mesma tabela de figurinhas
    assert icons - {"biscoito_ouro"} == {"malote", "fumaca", "casca_banana", "pecas", "decod_comum", "decod_raro", "decod_epico"}
    assert icons - {"biscoito_ouro"} <= ids


# ---------------------------------------------------------------------------- os textos

def _strings():
    """{"pt": {...}, "en": {...}} só com as chaves NATAL_ do Strings.luau (vazio enquanto a frente do servidor não junta)."""
    text = _read(SHARED, "Strings.luau")
    out = {}
    for lang in ("pt", "en"):
        block = re.search(rf"^\t{lang} = \{{(.*?)^\t\}},?$", text, re.S | re.M).group(1)
        out[lang] = {k: json.loads(f'"{v}"') for k, v in re.findall(r'^\t\t(NATAL_\w+) = "((?:[^"\\]|\\.)*)"', block, re.M)}
    return out


def test_text_keys_are_the_plans():
    """A tela usa só chaves do plano, e os textos de mentira do screens_check são os dele (e os do Strings.luau, quando ele tem a chave)."""
    plan = dict(re.findall(r'(NATAL_\w+) "([^"]+)"', _read(PLAN)))
    used = set(re.findall(r'"(NATAL_\w+)"', _code(CLIENT, "Natal.luau")))
    fake = screens_check.NATAL_TEXT
    assert used and used <= set(plan), used - set(plan)
    assert set(fake["pt"]) == set(fake["en"]) == used
    assert all(fake["pt"][k] == plan[k] for k in used)
    for lang, words in _strings().items():
        for k in used & set(words):
            assert words[k] == fake[lang][k], (lang, k)


# ---------------------------------------------------------------------------- o gorro

def _distance(p, center, half):
    """Quanto o ponto está fora (+) ou dentro (-) do elipsoide, em studs (primeira ordem)."""
    q = [(p[i] - center[i]) / half[i] for i in range(3)]
    k = math.sqrt(sum(v * v for v in q))
    return (k - 1) * k / math.sqrt(sum((q[i] / half[i]) ** 2 for i in range(3)))


def _heads():
    """Onde o gorro assenta: o elipsoide da cabeça de cada bicho (hc e hh do Bichinhos.py) e, no caranguejo, o do casco."""
    text = _read(AVENIDA, "art", "blender", "Bichinhos.py")
    out = {}
    for name in KINDS:
        body = re.search(rf"^def {name.lower()}\(\):\n(.*?)^    return m$", text, re.S | re.M).group(1)
        found = re.search(r"shell_ball = \((\([^)]*\)), (\([^)]*\))\)", body) or re.search(r"hc, hh = (\([^)]*\)), (\([^)]*\))", body)
        out[name] = tuple(tuple(float(v) for v in part.strip("()").split(",")) for part in found.groups())
    return out


def test_hats_sit_on_the_heads():
    """O meio da barra encosta na cabeça a volta toda: no máximo meia grossura para dentro (senão a cabeça passa pelo gorro) e uma para
    fora (senão ele boia). O gorro fica no meio do bicho, e a barra não chega na frente da cabeça, onde estão os olhos."""
    hats, heads = _hats(), _heads()
    assert set(hats) == set(heads) == set(KINDS)
    for name, (scale, at, tilt) in hats.items():
        center, half = heads[name]
        a = math.radians(tilt)
        ring = []
        for k in range(24):
            w = 2 * math.pi * k / 24
            side, fwd = BAR * scale * math.cos(w), BAR * scale * math.sin(w)
            ring.append((at[0] + side, at[1] - fwd * math.sin(a), at[2] + fwd * math.cos(a)))
        gaps = [_distance(p, center, half) for p in ring]
        assert -0.5 * TUBE * scale <= min(gaps) and max(gaps) <= TUBE * scale, (name, min(gaps), max(gaps))
        assert at[0] == 0 and at[1] > center[1], name
        assert min(p[2] for p in ring) - TUBE * scale > center[2] - half[2], name


def test_hats_use_the_same_batch_and_leave_low_graphics():
    """Uma peça a mais por cor na mesma lista do BulkMoveTo; sem gorro com LowGfx, sem o evento ou sem o modelo."""
    code = _code(CLIENT, "Critters.luau")
    assert code.count(":BulkMoveTo(") == 1 and '"GorroNatal"' in code
    on = re.search(r"local function hatOn\(\).*?\nend", code, re.S).group(0)
    assert re.search(r"\blow\b", on) and '"Natal"' in on, on


# ---------------------------------------------------------------------------- triângulos

def test_christmas_fits_the_view_budget(tmp_path):
    """O pior ponto do mapa (a conta do test_builder) mais o Natal inteiro: um gorro em cada bichinho do mapa, mesmo os que não se veem
    dali, e a cena da praça no teto do plano, ou no tamanho dos modelos de verdade quando já estão no models.json e a lista
    Config.Natal.Scene existe. A árvore entra no lugar do chafariz e da estátua dele, que saem do mapa (Natal.plantTree)."""
    ws = tb._workspace(tmp_path)
    worst = tb._budget_numbers(ws)["pior"]
    stats = tb._models_json()
    hat = stats.get("GorroNatal", {"triangles": HAT_LIMIT})["triangles"]
    assert hat <= HAT_LIMIT
    config = _read(SHARED, "Config.luau")
    critters = re.search(r"^Config\.Critters = \{(.*?)\n\}", config, re.S | re.M).group(1)
    per = {n: int(re.search(rf"\b{n} = (\d+)", critters).group(1)) for n in ("PerFlock", "PerArea", "Every")}
    walkers = int(re.search(r"^Config\.Pedestrians = \{ PerPlayer = (\d+)", config, re.M).group(1))
    count = sum(per["PerFlock"] if name == "Pombos" else per["PerArea"] for _, name, *_ in tb._critter_spots(ws)) + walkers // per["Every"]
    scene = re.search(r"^\tScene = \{(.*?)^\t\}", config, re.S | re.M)
    names = re.findall(r'\{ "(\w+)"', scene.group(1)) + ["ArvoreNatal", "LadraoNoel"] if scene else []
    total = sum(stats[n]["triangles"] for n in names) if names and all(n in stats for n in names) else SCENE_LIMIT
    server = _read(AVENIDA, "src", "ServerScriptService", "Game", "Natal.luau")
    assert 'plantTree(fountain, fountainGhost, findAnchor(map, "EstatuaMascote"))' in server
    total -= stats["Chafariz"]["triangles"] + stats["EstatuaMascote"]["triangles"]
    print(f"pior vista {worst[0]}; {count} gorros x {hat} = {count * hat}; cena {total}{'' if names else ' (o teto do plano)'}")
    assert worst[0] + count * hat + total <= tb.VIEW_CAP, (worst, count, hat, total)


# ---------------------------------------------------------------------------- a conferência no servidor

@pytest.mark.parametrize("body", ["BODY", "NATAL"])
def test_screens_engine_check_scripts_compile(tmp_path, body):
    """Os dois scripts do screens_check.py (as telas e o Natal) compilam como Luau. O check em si precisa da Open Cloud: rode à mão depois
    de mexer nas telas."""
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    script = screens_check.build_script(getattr(screens_check, body))
    assert "_G.Tela.Eye()" in script and 'game:GetService("ProximityPromptService")' not in script
    (tmp_path / "check.luau").write_text(script, encoding="utf-8")
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]
