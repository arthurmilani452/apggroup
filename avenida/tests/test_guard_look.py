"""Farda nova dos seguranças (parte C, Task 8; spec C.1): o Config.GuardLook liga cada tipo de segurança às peças do Blender
da Task 7 (avenida/art/blender/Fardas.py, em Config.Models), que o GuardBody solda no R15.

- Cada peça citada num Kinds.*.Gear tem uma linha no Config.GuardLook.Gear (o membro, o ponto da Pivot e o giro), um modelo
  no models.json com "attach" e um ID no Config.Models. O membro e o ponto são os do attach (o GuardBody não lê o
  models.json), e o Config.GuardLook.R15 do membro é o tamanho do R15 padrão em que a peça foi desenhada (attach.size): o
  GuardBody escala a peça por membro de verdade / R15.
- Os tipos: Posto = Policial (Outfit "Police"), Eletronicos = tropa de choque ("Riot"), Joalheria = agente do FBI ("FBI"),
  o Kinds.Policial (a patrulha da Task 4) com a mesma farda do Posto, e o Pasteleiro e o SalvaVidas com as peças deles.
- As letras do colete (texto do jogo, não do modelo): GUARD_VEST_POLICIA e GUARD_VEST_FBI em pt e en, ligadas aos tipos com
  colete (Letters.Key), numa placa na frente lisa do colete do Blender (Config.GuardLook.VestLetters, Fardas.colete).

O Config é lido pelo Lune (o Config.luau de verdade, sem regex).
"""
import json
import os
import re
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
CONFIG = os.path.join(SHARED, "Config.luau")
STRINGS = os.path.join(SHARED, "Strings.luau")
FARDAS = os.path.join(AVENIDA, "art", "blender", "Fardas.py")
MODELS_JSON = os.path.join(AVENIDA, "art", "blender", "out", "models.json")
GUARD_BODY = os.path.join(AVENIDA, "src", "ServerScriptService", "Game", "GuardBody.luau")

DUMP = """
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
local Config = luau.load(fs.readFile(process.args[1]), { debugName = "Config" })()
local Strings = luau.load(fs.readFile(process.args[2]), { debugName = "Strings" })()
print(serde.encode("json", { GuardLook = Config.GuardLook, Models = Config.Models, Guards = Config.Guards, Strings = Strings }))
"""


def _lune():
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    return lune


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    script = tmp_path_factory.mktemp("guard_look") / "dump.luau"
    script.write_text(DUMP, encoding="utf-8")
    out = subprocess.run([_lune(), "run", str(script), CONFIG, STRINGS], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


@pytest.fixture(scope="module")
def blender():
    with open(MODELS_JSON, encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _close(a, b, eps=1e-6):
    return len(a) == len(b) and all(abs(x - y) <= eps for x, y in zip(a, b))


def simple_versions():
    """As peças que têm versão simples no GuardBody (a tabela SIMPLE): as dos cinco seguranças da casa."""
    with open(GUARD_BODY, encoding="utf-8") as f:
        table = f.read().split("\nlocal SIMPLE")[1].split("\n}\n")[0]
    return set(re.findall(r"^\t(\w+) = \{", table, re.M))


def test_every_gear_piece_has_a_row_and_a_model(game, blender):
    """A peça de quem trabalha na rua tem de estar enviada. A dos cinco da casa (Outfit House) tem de ter a linha no Config.Models e pode esperar o envio
    com 0, porque o GuardBody tem a versão simples dela para esse tempo."""
    look, simple = game["GuardLook"], simple_versions()
    gear = look.get("Gear") or {}
    used = set()
    for kind, k in look["Kinds"].items():
        for name in k.get("Gear") or []:
            used.add(name)
            assert name in gear, f"{kind}: a peça {name} não tem linha no Config.GuardLook.Gear"
            assert name in blender and blender[name].get("attach"), f"{kind}: {name} não está no models.json (com attach)"
            assert name in game["Models"], f"{kind}: {name} sem linha no Config.Models"
            assert int(game["Models"][name]) > 0 or (k["Outfit"] == "House" and name in simple), f"{kind}: {name} sem ID no Config.Models"
    assert used, "nenhum tipo de segurança usa peça do Blender"
    # nenhuma linha sobrando (o Gear é só das peças que algum segurança veste)
    assert set(gear) == used, f"linhas do Gear que ninguém veste: {sorted(set(gear) - used)}"


def test_gear_rows_match_the_blender_attach(game, blender):
    """Part e Offset são o attach do models.json (o membro e o ponto da Pivot, no R15 padrão); Rot é um giro em graus; o
    R15 do membro é o tamanho em que a peça foi desenhada."""
    look = game["GuardLook"]
    for name, row in look["Gear"].items():
        attach = blender[name]["attach"]
        assert row["Part"] == attach["part"], f"{name}: membro {row['Part']}, o Blender desenhou para {attach['part']}"
        assert _close(row["Offset"], attach["point"]), f"{name}: Offset {row['Offset']}, a Pivot do Blender em {attach['point']}"
        assert len(row["Rot"]) == 3 and all(-180 <= a <= 180 for a in row["Rot"]), f"{name}: Rot em graus (X, Y, Z)"
        assert _close(look["R15"][row["Part"]], attach["size"]), f"{name}: R15.{row['Part']} diferente do attach.size"
    # só a mão gira a peça (o cassetete); quepe, coletes e o resto ficam como o Blender desenhou
    assert [n for n, row in look["Gear"].items() if any(row["Rot"])] == ["Cassetete"]


def test_new_outfits(game):
    kinds = game["GuardLook"]["Kinds"]
    want = {
        "Posto": ("Police", ["Quepe", "Distintivo", "Radio", "Cassetete"]),
        "Eletronicos": ("Riot", ["Capacete", "ColetePolicia"]),
        "Joalheria": ("FBI", ["ColeteFBI", "Oculos", "Ponto"]),
        "Pasteleiro": ("Chef", ["ChapeuChef", "Avental"]),
        "SalvaVidas": ("Lifeguard", ["Apito", "Boia"]),
    }
    for kind, (outfit, gear) in want.items():
        assert kinds[kind]["Outfit"] == outfit, kind
        assert kinds[kind]["Gear"] == gear, kind
    # todo segurança de loja tem farda (o Guards monta pelo Config.Guards)
    assert set(game["Guards"]) <= set(kinds)
    # a farda azul-escura: camisa e calça escuras e azuis, de manga comprida
    police = kinds["Posto"]
    for field in ("Shirt", "Pants"):
        r, g, b = police[field]
        assert b > r and b > g and max(r, g, b) <= 140, f"Posto.{field} azul-escuro"
    assert not police.get("ShortSleeves")
    # tropa de choque de luva preta; o colete de reserva (o de código) preto
    assert max(kinds["Eletronicos"]["Gloves"]) <= 40 and max(kinds["Eletronicos"]["Vest"]) <= 40
    # agente do FBI de terno preto
    assert max(kinds["Joalheria"]["Shirt"]) <= 40 and max(kinds["Joalheria"]["Pants"]) <= 40


def test_policial_kind_is_the_posto_uniform(game):
    kinds = game["GuardLook"]["Kinds"]
    assert "Policial" in kinds, "falta o Kinds.Policial (a patrulha da Task 4 monta com GuardBody.Build(nome, \"Policial\", n))"
    assert kinds["Policial"] == kinds["Posto"], "o policial da patrulha veste a farda do Posto"


def test_vest_letter_keys_in_pt_and_en(game):
    strings = game["Strings"]
    assert strings["pt"]["GUARD_VEST_POLICIA"] == "POLÍCIA"
    assert strings["en"]["GUARD_VEST_POLICIA"] == "POLICE"
    assert strings["pt"]["GUARD_VEST_FBI"] == "FBI"
    assert strings["en"]["GUARD_VEST_FBI"] == "FBI"
    kinds = game["GuardLook"]["Kinds"]
    assert kinds["Eletronicos"]["Letters"]["Key"] == "GUARD_VEST_POLICIA"
    assert kinds["Joalheria"]["Letters"]["Key"] == "GUARD_VEST_FBI"
    vests = {"ColetePolicia", "ColeteFBI"}
    for kind, k in kinds.items():
        if k.get("Letters"):
            assert vests & set(k.get("Gear") or []), f"{kind}: letras sem colete"
            color = k["Letters"]["Color"]
            assert len(color) == 3 and all(0 <= c <= 255 for c in color)
    # FBI em amarelo, POLÍCIA em branco
    r, g, b = kinds["Joalheria"]["Letters"]["Color"]
    assert r > 200 and g > 180 and b < 100
    assert min(kinds["Eletronicos"]["Letters"]["Color"]) > 220


def _fardas_vest():
    """A frente do colete do Fardas.py: VEST_FRONT, o corpo (caixa, centro e bevel) e o topo dos bolsos."""
    text = open(FARDAS, encoding="utf-8").read()
    front = float(re.search(r"^VEST_FRONT = (-?[\d.]+)", text, re.M).group(1))
    m = re.search(r'm\.box\("Colete", body, \(([\d.]+), ([\d.]+), [\d.]+\), pos=\(0, (-?[\d.]+), 0\), bevel=([\d.]+)', text)
    width, height, cy, bevel = (float(v) for v in m.groups())
    p = re.search(r'm\.box\("Bolso", detail, \([\d.]+, ([\d.]+), [\d.]+\), pos=\(x, (-?[\d.]+),', text)
    pocket_top = float(p.group(2)) + float(p.group(1)) / 2
    return front, width / 2 - bevel, cy + height / 2 - bevel, pocket_top


def test_vest_letters_sit_on_the_blender_vest(game):
    """A placa das letras fica na frente lisa do colete (sem a borda redonda, acima dos bolsos), no frame do tronco do R15
    padrão: o GuardBody escala tudo pelo tamanho do tronco de verdade, como o colete."""
    front, half_flat, flat_top, pocket_top = _fardas_vest()
    spot = game["GuardLook"]["VestLetters"]
    assert abs(spot["Front"] - front) < 1e-6, "as letras na frente do colete do Blender (Fardas.VEST_FRONT)"
    assert spot["Distance"] > 0 and spot["PixelsPerStud"] > 0
    for kind, k in game["GuardLook"]["Kinds"].items():
        if k.get("Letters"):
            w, h = k["Letters"]["Size"]
            assert w / 2 <= half_flat, f"{kind}: letras mais largas que o peito liso do colete"
            assert spot["Y"] + h / 2 <= flat_top + 1e-6, f"{kind}: letras passam do peito liso (em cima)"
            assert spot["Y"] - h / 2 >= pocket_top, f"{kind}: letras em cima dos bolsos"
