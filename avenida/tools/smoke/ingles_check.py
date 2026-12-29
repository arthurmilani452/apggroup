#!/usr/bin/env python3
"""
Abre o jogo EM INGLÊS num servidor do Roblox de verdade (Open Cloud, Luau Execution) e lista todo texto à vista que ainda tem cara de português ou
que não cabe na caixa dele.

    python3 avenida/tools/smoke/ingles_check.py                    # as telas principais, as placas e as casas (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/ingles_check.py --so=loja,placas   # só estas (os nomes são os de TELAS, mais "placas" e "casas")
    python3 avenida/tools/smoke/ingles_check.py --todas            # também as telas menores (MENORES)
    python3 avenida/tools/smoke/ingles_check.py --dump <a.json>    # também grava a árvore de cada tela aberta

As telas são as que as outras conferências já abrem: aqui cada uma corre de novo com o idioma travado em inglês (o Locale.Set delas não troca
nada) e só os textos interessam; quem julga a tela continua sendo a conferência dela. O tamanho da letra é calculado aqui, com a caixa de cada texto
e a largura das palavras medida no Roblox, no celular deitado (812 x 375) e em pé (375 x 812), no computador (1280 x 720) e nos outros tamanhos
que elas abrem.
"placas": o mapa publicado com o WorldSigns de verdade, e os cinco prédios que têm o nome em inglês num modelo à parte (builder/nomes_ingles.py),
com modelos de mentira: a letra antiga só some para quem lê em inglês, e só quando a nova chegou; de noite a nova acende na mesma cor da antiga
(NightLights). "casas": o salão de cada casa com os letreiros em inglês por cima (HomeInside).
O mapa gerado e o código inteiros são do tests/test_ingles.py, que usa o mesmo detector (portugues). Não exercitado: a tela que nenhuma conferência
abre, o que o próprio Roblox escreve (a janela de compra) e a letra desenhada dentro de uma imagem.
"""
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
STRINGS = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Strings.luau")

# ------------------------------------------------------------------ o detector

# palavra portuguesa que também é inglesa: sozinha não acusa ninguém
AMBIGUAS = {"real", "some", "laser", "videogame", "gamer", "fiscal", "pare", "legal", "disco", "monte", "mole", "cara", "pro", "sim", "era", "nova", "vista", "moral",
            "bate", "passe", "taxa", "dos", "mas", "num", "combo", "par", "fora", "ande", "tire", "come", "pose"}
COMUNS = set("lar doce roubado aluga vende perigo cuidado proibido entrada saída gerente promoção oferta desconto aviso silêncio puxe empurre segredo tesouro "
             "bandido bem vindo boas vindas parabéns desculpe obrigada clique toque segure ajuda ligar desligar".split())  # além do que a tabela já usa
NOMES = {"zé"}  # o chaveiro Zé Gazua: nome não se traduz


def tabela(idioma):
    """Os textos do Strings.luau num idioma ("pt" ou "en")."""
    with open(STRINGS, encoding="utf-8") as f:
        text = f.read()
    start, middle = text.index("pt = {"), text.index("en = {")
    part = text[start:middle] if idioma == "pt" else text[middle:]
    return dict(re.findall(r'^\t\t([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"((?:[^"\\]|\\.)*)"', part, re.M))


def _palavras(text):
    text = re.sub(r"\{\w+\}|<[^>]*>", " ", text).replace("\\n", " ")
    return [w.lower() for w in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", text)]


_pt, _en = ({w for text in tabela(idioma).values() for w in _palavras(text)} for idioma in ("pt", "en"))
VOCABULARIO = ({w for w in _pt if len(w) > 2} | COMUNS) - _en - AMBIGUAS


def portugues(text):
    """As palavras de `text` com cara de português: as que o jogo só escreve no lado português da tabela, e qualquer uma com acento."""
    return [w for w in _palavras(text) if w not in NOMES and (w in VOCABULARIO or re.search(r"[À-ÖØ-öø-ÿ]", w))]


# ------------------------------------------------------------------ as telas

# conferência -> as opções que fazem dela só a parte das telas
TELAS = {"screens": ["--telas"], "loja": [], "cartao": [], "missoes": ["--telas"], "quadrilha": ["--telas"], "malas": ["--tela"], "tunel": ["--tela"], "senha": [], "proximo": []}
MENORES = {"guia": [], "estante": ["--tela"], "renascer": ["--tela"], "vinganca": ["--tela"], "esteira": [], "maquina": [], "corrida_tela": ["--contas"], "cofrao_ui": [],
           "robo": [], "cenas": []}
# o celular em pé e o deitado das conferências, trocados pelos menores que o jogo promete atender
CELULARES = {"390, 844": "375, 812", "750, 381": "812, 375"}
# o nome de um jogador (Bia_Relampago, ZecaDoPastel_BR): não é texto do jogo, e sozinho ocupa o mesmo espaço nas duas línguas
GENTE = re.compile(r"[A-ZÀ-Ú][a-zà-ÿ]\w*_\w+")


def em_ingles():
    """Toda conferência de tela pega o Shared por aqui: o idioma do servidor já é o inglês, e o Locale.Set delas deixa de trocar."""
    import screens_check
    plain = screens_check.shared_sources

    def locked():
        return [(n, screens_check.swap(t, "\tlang = code\n", "\tlocal _ = code\n", n) if n == "Locale" else t) for n, t in plain()]
    screens_check.shared_sources = locked


def textos(node, path=""):
    """(caminho, texto) de tudo o que está à vista numa tela (a árvore do screens_check: o que está no valor de sempre não vem escrito)."""
    if node.get("visible") is False:
        return
    path = f"{path}/{node.get('name', '?')}"
    for field in ("text", "hint"):
        if node.get(field):
            yield path, node[field]
    for child in filhos(node):
        yield from textos(child, path)


def uma(name, options):
    """Corre uma conferência de tela em inglês, neste processo. Devolve {tela: a foto dela (w, h e a árvore)}."""
    import game_check
    em_ingles()
    shots, real = {}, game_check.run_one

    def listen(run, script, timeout):
        for size, small in CELULARES.items():
            script = script.replace(size, small)
        one = real(run, script, timeout)
        shots.update((one or {}).get("shots") or {})
        return one
    game_check.run_one = listen
    sys.argv = [name] + options
    try:
        importlib.import_module(name + "_check").main()
    except (Exception, SystemExit) as err:  # a conferência espera ler português: o julgamento dela aqui não vale, só as telas que ela abriu
        print(f"({type(err).__name__}: {err})")
    return shots


def abrir(name, options):
    """A mesma coisa num processo à parte: uma conferência troca pedaços da outra (as listas do screens_check). Sem tela nenhuma, tenta de novo."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "telas.json")
        for _ in range(2):
            talk = subprocess.run([sys.executable, os.path.abspath(__file__), "--uma=" + name, path, *options], capture_output=True, text=True)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    shots = json.load(f)
                if shots:
                    return {f"{name}/{shot}": photo for shot, photo in shots.items()}
    print(f"{name}: nenhuma tela\n" + (talk.stdout + talk.stderr)[-600:])
    return {}


# ------------------------------------------------------------------ o tamanho da letra

def filhos(node, kind=None):
    c = node.get("children") or []
    return [x for x in (c if isinstance(c, list) else c.values()) if kind is None or x.get("class") == kind]


MENOR = 8.0  # px: letra menor que isto não se lê em celular nenhum


def linhas(m, size, width):
    """Em quantas linhas o texto quebra com a letra de `size` px numa caixa de `width` px, e se todas as palavras cabem inteiras."""
    n, at, whole = 1, 0.0, True
    for _, w in m["words"]:
        w *= size / 100
        whole = whole and w <= width + 0.5
        if at and at + m["space"] * size / 100 + w > width + 0.5:
            n, at = n + 1, w
        else:
            at += (m["space"] * size / 100 if at else 0) + w
    return n, whole


def letra(node, w, h, k):
    """(tamanho da letra em px, cabe) do texto de um nó numa caixa de w x h px. k: a escala acumulada (os UIScale de cima)."""
    m = node["m"]
    if not node.get("scaled"):
        size = node.get("textSize", 8) * k
        if not node.get("wrap"):
            return size, m["whole"] * size / 100 <= w + 1
        n, whole = linhas(m, size, w)
        return size, whole and n * size <= h + 1
    limit = next(iter(filhos(node, "UITextSizeConstraint")), {})
    size, low = min(limit.get("max", 100), 100) * k, limit.get("min", 1) * k
    while size > low:
        n, whole = linhas(m, size, w)
        if whole and n * size <= h + 0.5:
            return size, True
        size -= 0.5
    n, whole = linhas(m, low, w)
    return low, whole and n * low <= h + 0.5


def medidas(node, w, h, k=1.0, path=""):
    """(caminho, texto, px, cabe, caixa) de cada texto à vista. w, h: a área que o pai deixa; as posições não importam para o tamanho da letra."""
    if node.get("visible") is False:
        return
    path = f"{path}/{node.get('name', '?')}"
    if node.get("size"):
        sx, ox, sy, oy = node["size"]
        own = next((c.get("scale", 1) for c in filhos(node, "UIScale")), 1)
        w, h, k = ((h if node.get("square") else w) * sx + ox * k) * own, (h * sy + oy * k) * own, k * own
        ratio = next((c.get("ratio") for c in filhos(node, "UIAspectRatioConstraint")), None)
        if ratio and h > 0:
            w, h = min(w, h * ratio), min(h, w / ratio)
    for pad in filhos(node, "UIPadding"):
        left, top, right, bottom = pad.get("padding") or (0, 0, 0, 0)
        w, h = w - (left + right) * k, h * (1 - pad.get("level", 0)) - (top + bottom) * k
    if node.get("text") and node.get("m"):
        yield (path, node["text"], *letra(node, w, h, k), (round(w), round(h)))
    for child in filhos(node):
        yield from medidas(child, w, h, k, path)


# ------------------------------------------------------------------ as placas

# o kit de telas de mentira para o WorldSigns (o de verdade é da tela do jogador): cria os mesmos objetos, sem as molduras
KIT = """local UI = { Colors = setmetatable({}, { __index = function() return Color3.new() end }), TitleFont = Enum.Font.Cartoon, upper = string.upper }
function UI.create(class, props, children)
	local o = Instance.new(class)
	for k, v in props do if k ~= "Parent" and k ~= "Skin" then (o :: any)[k] = v end end
	for _, c in children or {} do c.Parent = o end
	o.Parent = props.Parent
	return o
end
function UI.label(props) return UI.create("TextLabel", props) end
function UI.corner() return Instance.new("UICorner") end
function UI.border() return Instance.new("UIStroke") end
return UI
"""

PLACAS = r"""
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {}, map = {}, sem = {}, com = {}, pt = {}, noite = {}, dia = {} }
local link = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then table.insert(out.logs, string.sub(message, 1, 300)) end
end)
for _, old in { ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game"), ReplicatedStorage:FindFirstChild("Models3D"), Workspace:FindFirstChild("Plots") } do old:Destroy() end
local function folder(parent, name, list)
	local f = Instance.new("Folder")
	f.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name, m.Source, m.Parent = item[1], item[2], f
	end
	f.Parent = parent
	return f
end
folder(Workspace, "Plots", {}) -- os terrenos são do screens_check: aqui, nenhum
local Shared = folder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local Game = folder(ServerScriptService, "Game", GAME_SOURCES)
local screens = folder(ReplicatedStorage, "InglesCheck", SCREEN_SOURCES)
local shelf = folder(ReplicatedStorage, "Models3D", {})
local Models, Swaps, Locale = require(Game.Models), require(Game.Swaps), require(Shared.Locale)
local language = "en"
Locale.Language = function() return language end

-- um prédio do gerador: a âncora com a letra antiga e a do nome em inglês, lado a lado como no mapa
local function build(from, home)
	for i, place in PLACES do
		local m = Instance.new("Model")
		m.Name = place.place
		for _, a in place.anchors do
			local one = Instance.new("Model")
			one.Name = a.name
			for k, v in a.attrs do one:SetAttribute(k, v) end
			local ghost = Instance.new("Part")
			ghost.Name, ghost.Anchored, ghost.CanCollide, ghost.Transparency, ghost.Size = "Anchor", true, false, 1, Vector3.one
			ghost.CFrame = CFrame.new(from + Vector3.new(i * 80, 0, 0))
			ghost.Parent = one
			one.Parent = m
		end
		m.Parent = home
	end
end
local function arrive(english)
	for _, place in PLACES do
		for _, a in place.anchors do
			local name = a.attrs.Model3D
			if (string.sub(name, -2) == "En") == english and not shelf:FindFirstChild(name) then
				local t = Instance.new("Model")
				t.Name = name
				for _, row in a.parts do
					local p = Instance.new("MeshPart")
					p.Name, p.Size, p.Anchored, p.CFrame, p.Parent = row[1], Vector3.one, true, CFrame.new(row[2], row[3], row[4]), t
				end
				local pivot = Instance.new("Part")
				pivot.Name, pivot.Size, pivot.Anchored, pivot.Transparency, pivot.CFrame, pivot.Parent = "Pivot", Vector3.one * 0.2, true, 1, CFrame.new(), t
				Models.Prepare(t)
				t.Parent = shelf
			end
		end
	end
end
-- o que cada pessoa vê: a transparência de cada rótulo, por prédio e por âncora
local function read(home)
	local all = {}
	for _, m in home:GetChildren() do
		local one = {}
		for _, d in m:GetDescendants() do
			if d:IsA("MeshPart") then
				local anchor = d:FindFirstAncestor("Model3D").Parent.Name
				one[anchor] = one[anchor] or {}
				one[anchor][string.match(d.Name, "^[^_]+")] = d.Transparency
			end
		end
		all[m.Name] = one
	end
	return all
end
-- os painéis de líderes desta cópia no lugar dos publicados: o mapa novo pode ainda não estar no ar
local map = Workspace:WaitForChild("Map", 10)
if map:FindFirstChild("Ranking") then map.Ranking:Destroy() end
buildNode(RANKING, map)
local english = folder(Workspace, "InglesPlacas", {})
build(Vector3.new(6000, 300, 6000), english)
arrive(false)
Swaps.Init()
task.wait(0.5)
task.spawn(require(screens.WorldSigns).Start)
task.wait(2.5)
out.sem = read(english)
arrive(true)
task.wait(3)
out.com = read(english)
for _, d in Workspace:GetDescendants() do -- o mapa publicado, para quem lê em inglês
	if (d:IsA("TextLabel") or d:IsA("TextButton")) and d.Text ~= "" and d.Visible then table.insert(out.map, { d:GetFullName(), d.Text }) end
end
-- a noite: a letra nova acende como a antiga
local function letters(home)
	local all = {}
	for _, m in home:GetChildren() do
		local one = {}
		for _, d in m:GetDescendants() do
			local label = if d:IsA("MeshPart") then string.match(d.Name, "^[^_]+") else nil
			if label == "Letra" or label == "LetraEn" then one[label] = { d.Material == Enum.Material.Neon, "#" .. d.Color:ToHex() } end
		end
		all[m.Name] = one
	end
	return all
end
_G.InglesPlayer = Instance.new("Folder")
local NightLights = require(screens.NightLights)
NightLights.Hold(true)
NightLights.Start()
task.wait(0.3)
out.noite = letters(english)
NightLights.Hold(false)
task.wait(0.3)
out.dia = letters(english)
-- quem lê em português: os mesmos prédios, que chegam agora
language = "pt"
local portuguese = folder(Workspace, "PortuguesPlacas", {})
build(Vector3.new(6000, 300, 7000), portuguese)
for _, d in portuguese:GetDescendants() do -- (o Swaps só procura âncoras quando começa: aqui a troca é na mão, com a mesma função)
	if d:IsA("Model") and d:GetAttribute("Model3D") then Swaps.Apply(d, shelf:FindFirstChild(d:GetAttribute("Model3D"))) end
end
task.wait(3)
out.pt = read(portuguese)
link:Disconnect()
return HttpService:JSONEncode(out)
"""


def predios():
    """Os cinco prédios do gerador: as duas âncoras de cada um (os atributos de verdade) e as peças do modelo delas (models.json)."""
    sys.path.insert(0, os.path.join(AVENIDA, "builder"))
    import common
    import museum
    import nomes_ingles
    import small_shops
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        facts = {row["name"]: row["part_centers"] for row in json.load(f)}
    common.reset()
    out = []
    for place, (sibling, old) in nomes_ingles.COVERS.items():
        built = museum.build().children[0] if place == "Museu" else small_shops.build_shop(place)  # (o museu vem dentro da pasta dos grandes roubos)
        pair = [next(c for c in built.children if c.name == name) for name in (sibling, "NomeIngles")]
        out.append(dict(place=place, sibling=sibling, old=list(old), anchors=[
            dict(name=a.name, attrs=a.attributes, parts=[[n, *c] for n, c in facts[a.attributes["Model3D"]].items() if n != "Pivot"]) for a in pair]))
    return out


def placas():
    """(linhas, falhas, {tela: textos}) do mapa publicado em inglês e dos prédios com o nome em inglês à parte."""
    import game_check
    import museum_check
    import ranking_check
    from letreiros_check import lua
    from screens_check import swap
    places = predios()
    signs, night = (game_check.read(os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts", n + ".luau")) for n in ("WorldSigns", "NightLights"))
    night = swap(night, "local player = Players.LocalPlayer", "local player = _G.InglesPlayer", "NightLights")
    script = "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([(n, t) for n, t in game_check.modules(game_check.GAME) if n in ("Models", "Swaps", "Registry")]),
        "local SCREEN_SOURCES = " + game_check.lua_list([("WorldSigns", signs), ("NightLights", night), ("UIKit", KIT)]),
        "local PLACES = " + lua(places), "local RANKING = " + game_check.lua_inst(ranking_check.boards_tree()), museum_check.build_node_source(), PLACAS])
    result = game_check.run_one("das placas", script, "120s")
    if result is None:
        return ["FALHOU a corrida das placas não terminou"], 1, {}
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + text)

    for p in places:
        name, sibling, old = p["place"], p["sibling"], set(p["old"])
        before, after, other = (result[k].get(name) or {} for k in ("sem", "com", "pt"))
        rest = lambda seen: {k: v for k, v in (seen.get(sibling) or {}).items() if k not in old}  # noqa: E731
        letters = lambda seen: [(seen.get(sibling) or {}).get(k) for k in old]  # noqa: E731
        row("NomeIngles" not in before and letters(before) == [0] * len(old), f"{name}: sem o modelo do inglês, a letra de sempre continua à vista")
        new = after.get("NomeIngles") or {}
        row(letters(after) == [1] * len(old) and new and set(new.values()) == {0} and rest(after) == rest(before),
            f"{name}: quem lê em inglês vê só o nome novo ({', '.join(sorted(new))}); a letra antiga some e o resto do prédio não muda")
        new = other.get("NomeIngles") or {}
        row(letters(other) == [0] * len(old) and new and set(new.values()) == {1} and rest(other) == rest(before), f"{name}: quem lê em português vê só o de sempre")
        lit, day = result["noite"].get(name) or {}, result["dia"].get(name) or {}
        row(lit.get("LetraEn") and lit["LetraEn"] == lit.get("Letra") and lit["LetraEn"][0] and day["LetraEn"] == day["Letra"] and not day["LetraEn"][0],
            f"{name}: de noite o nome novo acende na mesma cor do antigo ({(lit.get('LetraEn') or [0, '?'])[1]}), e de dia apaga ({(day.get('LetraEn') or [0, '?'])[1]})")
    boards = {path: text for path, text in result["map"] if ".Map.Ranking." in path and path.endswith(".Title")}
    row(len(boards) == 4 and not any(portugues(text) for text in boards.values()), f"os quatro painéis de líderes têm o título em inglês ({sorted(boards.values())})")
    row(not result["logs"], "placas: nenhum erro nem aviso no servidor" + "".join("\n         " + x for x in result["logs"][:4]))
    return lines, bad, {"mapa": [tuple(x) for x in result["map"]]}


# ------------------------------------------------------------------ as casas

def casas():
    """(linhas, falhas): o salão de cada casa ganha os letreiros em inglês (de mentira, nos lugares do models.json), e a casa sem modelo não quebra."""
    import casa_cena_check
    import game_check
    from screens_check import swap
    em_ingles()
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        facts = {row["name"]: row["part_centers"] for row in json.load(f)}
    words = {n: facts[f"CasaDentro{n}En"] for n in (1, 2, 3)}
    table = "local WORDS: any = { " + ", ".join(f"[{n}] = {{ " + ", ".join(f'{{ "{k}", {x}, {y}, {z} }}' for k, (x, y, z) in parts.items()) + " }" for n, parts in words.items()) + " }\n"
    script = table + casa_cena_check.build_script()
    script = swap(script, 'local model = fake("CasaDentro" .. n, HALLS[n])', 'local model = fake("CasaDentro" .. n, HALLS[n])\n\t\t\tlocal letters = WORDS[n] and fake("CasaDentro" .. n .. "En", WORDS[n])', "casa_cena_check")
    script = swap(script, "local rows, lost, used = {}, {}, {}\n", """local rows, lost, used = {}, {}, {}
			local seen, off = {}, 0
			for _, row in WORDS[n] or {} do
				local part = if row[1] ~= "Pivot" then scene:FindFirstChild(row[1], true) else nil
				if part then
					table.insert(seen, row[1])
					off = math.max(off, (hall(1):PointToObjectSpace(part.Position) - Vector3.new(row[2], row[3], row[4])).Magnitude)
				end
			end
			r.letreiros = r.letreiros or {}
			r.letreiros[tostring(n)] = { pecas = #seen, longe = off }
			if letters then letters:Destroy() end
""", "casa_cena_check")
    result = game_check.run_one("das casas", script, "240s")
    if result is None:
        return ["FALHOU a corrida das casas não terminou"], 1
    lines, bad = [], 0
    for n in (1, 2, 3, 4):
        got = ((result.get("r") or {}).get("letreiros") or {}).get(str(n)) or {}
        want = len(words[n]) - ("Pivot" in words[n]) if n in words else 0
        ok = got.get("pecas") == want and got.get("longe", 9) < 0.02
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + f"casa {n}: " + (f"os letreiros em inglês estão no lugar ({got.get('pecas')} de {want} peças, a {got.get('longe', 0):.3f} studs)" if want else "não tem nada escrito"))
    return lines, bad


def main():
    alone = next((k for k, a in enumerate(sys.argv) if a.startswith("--uma=")), None)
    if alone:
        name, path, options = sys.argv[alone][6:], sys.argv[alone + 1], sys.argv[alone + 2:]
        shots = uma(name, options)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(shots, f, ensure_ascii=False)
        return 0
    asked = next((a[5:].split(",") for a in sys.argv if a.startswith("--so=")), None)
    screens = {**TELAS, **(MENORES if asked or "--todas" in sys.argv else {})}
    lines, bad, read, photos = [], 0, {}, {}
    if not asked or "placas" in asked:
        more, worse, signs = placas()
        lines, bad = lines + more, bad + worse
        read.update(signs)
    if not asked or "casas" in asked:
        more, worse = casas()
        lines, bad = lines + more, bad + worse
    names = [name for name in screens if not asked or name in asked]
    for name in names:
        shots = abrir(name, screens[name])
        texts = {screen: list(textos(shot["tree"])) for screen, shot in shots.items()}
        count = sum(len(t) for t in texts.values())
        ok = count > 0
        bad += not ok
        lines.append(("ok     " if ok else "FALHOU ") + f"{name}: {len(shots)} telas abertas em inglês, {count} textos lidos")
        read.update(texts)
        photos.update(shots)
    seen = {}
    for screen, texts in read.items():
        for path, text in texts:
            words = portugues(GENTE.sub("", text))
            if words:
                seen.setdefault((text, " ".join(words)), []).append(f"{screen}{path}" if path.startswith("/") else path)
    for (text, words), where in sorted(seen.items()):
        bad += 1
        lines.append(f"FALHOU ainda em português: {text!r} ({words}) em {where[0]}" + (f" e mais {len(where) - 1}" if len(where) > 1 else ""))
    tight, measured = {}, 0
    for screen, photo in photos.items():
        if not (photo.get("w") and photo.get("h")):
            continue
        for path, text, px, fits, box in medidas(photo["tree"], photo["w"], photo["h"]):
            measured += 1
            if (not fits or px < MENOR) and not GENTE.fullmatch(text):
                tight.setdefault(text, []).append((px, fits, box, f"{screen} ({photo['w']:.0f}x{photo['h']:.0f}){path}"))
    for text, where in sorted(tight.items()):
        px, fits, box, screen = min(where, key=lambda one: (one[1], one[0]))
        bad += 1
        lines.append(f"FALHOU {'letra pequena demais' if fits else 'não cabe'}: {text!r}, {px:.1f} px numa caixa de {box[0]} x {box[1]}, em {screen}" + (f" e mais {len(where) - 1}" if len(where) > 1 else ""))
    if photos:
        lines.append(f"{measured} textos medidos, {len(tight)} sem espaço ou pequenos demais")
    total = len({text for texts in read.values() for _, text in texts})
    lines.append(f"{total} textos diferentes lidos em inglês, {len(seen)} com cara de português")
    if "--dump" in sys.argv:
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(photos, f, ensure_ascii=False)
    print("\n".join(lines))
    print(f"\n{bad} falha(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
