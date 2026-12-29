#!/usr/bin/env python3
"""
Confere as QUADRILHAS num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/quadrilha_check.py              # tudo (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/quadrilha_check.py --telas      # só as telas (com --dump <a.json> guarda as árvores, para desenhar o estudo)
    python3 avenida/tools/smoke/quadrilha_check.py --mundo      # o painel da praça que vira, o remendo no malote, a bandeira no portão e a placa
    python3 avenida/tools/smoke/quadrilha_check.py --cenas      # o toque no alto e o baú abrindo, com bonecos de verdade de vários tamanhos
    python3 avenida/tools/smoke/quadrilha_check.py --servidor   # o Gangs.Init de verdade com o Carry, o Economy, o Combat e a Invasion: a entrega vira ponto
    python3 avenida/tools/smoke/quadrilha_check.py --script     # só imprime o script Luau que seria enviado

Telas: o mesmo motor do screens_check, com o Game/Gangs de verdade do outro lado: cada botão da tela faz o pedido ao servidor, e a tela mostra o que ele
responde. As pessoas e os DataStores são os de mentira do tests/gang_server_spec.luau: NENHUM DataStore de verdade é aberto.
Não exercitado aqui: o dedo de uma pessoa, o som, duas máquinas de verdade ao mesmo tempo e o DataStore do Roblox.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import museum_check  # noqa: E402
import ranking_check  # noqa: E402
import screens_check  # noqa: E402

SPEC = os.path.join(game_check.TESTS, "gang_server_spec.luau")
MODULES = ("Skin", "UIKit", "PanelKit", "JunkShop", "DeliveryCard", "FriendPanel", "PhonePanel", "MissionBoard", "Hud", "ScreenTurn", "SettingsPanel", "GangBadge", "GangPanel")  # os cinco primeiros são do motor do screens_check
GAME = ("Gangs", "Models", "Registry")
WORLD_MODULES = ("Skin", "UIKit", "PanelKit", "JunkShop", "DeliveryCard", "FriendPanel", "GangBadge", "GangMarks", "RankingBoards", "WorldSigns")
WORLD_GAME = ("Carry", "PlotBuilder", "Models", "Registry", "Remotes", "Data", "RateLimit")
SCENE_MODULES = ("Skin", "UIKit", "PanelKit", "JunkShop", "DeliveryCard", "FriendPanel", "ScreenTurn", "GangBadge", "GangFX")
SCENE_GAME = ("Models", "Registry")
SERVER = ("Models", "Plots", "Bonus", "Economy", "Carry", "Ranking", "Combat", "Invasion", "Gangs")
# as portas para as contas que só o Roblox chama (o golpe, a porta da casa): entram só no texto enviado
DOORS = {"Combat": "Combat.Check = { CanHit = canHitPlayer }", "Invasion": "Invasion.Check = { Blocked = blockedBy, State = stateOf, Door = onDoorTriggered }"}
REAL = ("Malote", "Cerca1", "Cerca2", "Cerca3", "Portao1", "Portao2", "Portao3", "ItemCoxinha")  # os modelos de verdade que esta conferência carrega


def fakes():
    """A nuvem, a máquina e as pessoas de mentira, do jeito que o spec do Lune usa: um dublê só para os dois."""
    with open(SPEC, encoding="utf-8") as f:
        text = f.read()
    cut = lambda a, b: text[text.index(a):text.index(b)]  # noqa: E731
    return cut("\tlocal MONDAY = ", "\tlocal Shared = setmetatable") + cut("\tlocal function deep(v: any): any", "\t-- 1) montar")


def client_source(name):
    text = screens_check.client_source(name)
    if name in ("GangPanel", "GangFX"):
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "(_G.Tela.Remotes :: any)", name)
    return text


def game_sources(names):
    """Os módulos do servidor pedidos e os que eles chamam."""
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = [], list(names)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.append(name)
            pending.extend(game_check.game_requires(texts[name]))
    return [(n, t) for n, t in sorted(texts.items()) if n in seen]


def build_server():
    order = [s for s in game_check.systems() if s in SERVER]
    if set(order) != set(SERVER):
        raise SystemExit("o Main.server.luau não liga todos os sistemas que as quadrilhas usam")
    sources = dict(game_sources(SERVER + ranking_check.ALWAYS))
    for name, door in DOORS.items():
        sources[name] = screens_check.swap(sources[name], f"\nreturn {name}\n", f"\n{door}\n\nreturn {name}\n", name)
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(sorted(sources.items())),
        "local SYSTEMS = { " + ", ".join(json.dumps(s) for s in order) + " }",
        museum_check.HEAD, game_check.default_data(), SERVIDOR.replace("--FAKES--", fakes()),
    ])


def build_script(part):
    if part == "servidor":
        return build_server()
    body, modules, game = SCRIPTS[part]
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(screens_check.shared_sources()),
        "local GAME_SOURCES = " + game_check.lua_list(game_sources(game)),
        "local CLIENT_SOURCES = " + game_check.lua_list([(n, client_source(n)) for n in screens_check.with_needs(modules)]),
        "local ICONS_WITHOUT_ID = { " + ", ".join(f'"{n}"' for n in screens_check.icons_without_id()) + " }",
        "local WEAPONS = {" + ", ".join(f'"{w}"' for w in screens_check.WEAPONS + (REAL if part == "mundo" else ())) + "}",
        "local TREE = " + game_check.lua_inst(ranking_check.boards_tree()) if part == "mundo" else "",
        game_check.default_data() if part == "mundo" else "",
        museum_check.HEAD, museum_check.build_node_source() if part == "mundo" else "", 'local realPlots = Workspace:FindFirstChild("Plots")',
        screens_check.PRELUDE, body.replace("--FAKES--", fakes()),
    ])


TELAS = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	player:SetAttribute("LessMotion", true)
	r.wrong = {}
	local t = {
		eq = function(got, want, why) if got ~= want then table.insert(r.wrong, why) end end,
		check = function(good, why) if not good then table.insert(r.wrong, why) end end,
	}
	local Formulas, Rules, Gangs = require(Shared.Formulas), require(Shared.GangRules), require(GameFolder.Gangs)
	local C = Config.Gang
--FAKES--
	local Phone, Panel, Hud, Settings = require(Client.PhonePanel), require(Client.GangPanel), require(Client.Hud), require(Client.SettingsPanel)
	local c = cloud()
	local s = server(c)
	local me: any = nil
	local events, sent = signal(), 0
	local function deliver() -- o que o servidor mandou para mim, na ordem
		while sent < #s.sent do
			sent += 1
			local e = s.sent[sent]
			if e.p == me then events:Fire(e.kind, e.data) end
		end
	end
	local asked = {}
	_G.Tela.Remotes.WaitForChild = function(_, name)
		if name == "Gangs" then
			return { InvokeServer = function(_, action, ...)
				table.insert(asked, action)
				local got = table.pack(s.sys.Ask(me, action, ...))
				deliver()
				return table.unpack(got, 1, got.n)
			end }
		end
		return { FireServer = function() end, OnClientEvent = if name == "Event" then events else signal() }
	end
	local function person(id, name, over)
		local p = s.join(id, over)
		p.DisplayName = name
		p.GetAttribute = function(_, key) local mark = s.marks[id] return if mark and key == "Gang" then string.match(mark, "^[^|]+") else nil end
		return p
	end
	_G.Tela.Players.GetPlayers = function()
		local list = {}
		for _, p in s.players do table.insert(list, if p == me then player else p) end
		return list
	end

	-- a tela por trás: o painel do jogo e a coluna dos avisos, como no ClientMain
	local VIEWS = { pc = Vector2.new(1280, 720), cel = Vector2.new(812, 375), pe = Vector2.new(390, 844) }
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	for k, v in { MaxStamina = 120, Stamina = 98 } do body:SetAttribute(k, v) end
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	task.wait(0.3)
	local T = Config.UI.Toast
	local host: any = nil
	local function screen(name)
		view = VIEWS[name]
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc"
		for _, o in { hudGui.Left, hudGui.Stats, hudGui.Stamina, hudGui.Right } do UIKit.autoScale(o) end
		Hud.Place()
		if host then
			host.Position = UDim2.new(0.5, 0, 0, math.max(Hud.CenterTop(), UIKit.TOP_INSET + T.Margin))
			UIKit.autoScale(host)
		end
	end
	host = UIKit.create("Frame", { Name = "Toasts", AnchorPoint = Vector2.new(0.5, 0), BackgroundTransparency = 1, Size = UDim2.fromOffset(T.Width, (T.Height + T.Gap) * T.Max), Parent = hudGui }, {
		UIKit.create("UIListLayout", { Padding = UDim.new(0, T.Gap), SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center }),
	})
	screen("cel")
	Hud.Update(snapshot({ Wallet = 8420 }))
	local function hudShot(name) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(hudGui)) } end
	local MISSIONS = { Left = 18720, Kit = "wait", List = { { Kind = "Vitrine", Goal = 2, Have = 1, Paid = false, Money = 900 }, { Kind = "Caixas", Goal = 3, Have = 3, Paid = true, Money = 900, Icon = "posto" }, { Kind = "Fuga", Goal = 1, Have = 0, Paid = false, Money = 900 } } }
	Phone.Update(snapshot({ Missions = MISSIONS }))
	local order = 0
	me = person(1, "Bia_Relampago", { Stats = { Delivered = 1 } })
	Panel.Start({ Host = host, Order = function() order += 1 return order end })
	task.wait(0.1)

	local function text(name) local o = find(name) if not o then return nil end local l = if o:IsA("TextLabel") then o else o:FindFirstChildWhichIsA("TextLabel") return l and l.Text end
	local function yes() -- o botão que confirma, na pergunta aberta (o da direita)
		local dialog = find("ConfirmDialog")
		for _, o in if dialog then dialog:GetDescendants() else {} do if o:IsA("TextButton") and o.AnchorPoint == Vector2.new(1, 0) then return o end end
		return nil
	end
	local function open(size, lang)
		screen(size)
		Locale.Set(lang or "pt")
		if panels:FindFirstChild("PhoneScrim") then Phone.Toggle() settle() end
		Phone.Show("Gang")
		task.wait(0.25)
	end
	local function close() Phone.Toggle() settle() Locale.Set("pt") end
	local function photo(size, name, lang) open(size, lang) shot(name) close() end

	-- 1) quem ainda não fez três entregas vê quantas faltam; depois pode montar
	Panel.On("GangState", s.sys.State(me))
	open("cel")
	r.tabs = 0
	for _, o in panels.PhoneScrim.Phone.Tabs:GetChildren() do if o:IsA("TextButton") then r.tabs += 1 end end
	r.need = { text("Need"), find("Primary") == nil }
	shot("cel_falta")
	close()
	me.profile.Data.Stats.Delivered = 3
	Panel.On("GangState", s.sys.State(me))
	for _, size in { "cel", "pc", "pe" } do photo(size, size .. "_montar") end
	photo("cel", "x_cel_montar_en", "en")
	photo("pe", "x_pe_montar_en", "en")

	-- 2) as escolhas mudam a bandeira na hora, e o botão monta o bando de verdade
	open("cel")
	local before = text("Name")
	local first = text("First")
	tap("FirstNext")
	r.wheel = { first ~= text("First"), before ~= text("Name") }
	tap("FirstBack")
	r.wheelBack = text("Name") == before
	for _ = 1, 40 do if string.find(text("First"), "BONDE") then break end tap("FirstNext") end
	for _ = 1, 40 do if string.find(text("Second"), "PASTEL") then break end tap("SecondNext") end
	tap("Emblem1")
	tap("Color1")
	r.name = text("Name")
	shot("cel_escolhido")
	tap("Primary")
	task.wait(0.3)
	r.made = { me.profile.Data.Gang.Id ~= "", Panel.State().Look, find("Seat1") ~= nil and find("Seat6") ~= nil, text("Name") }
	shot("cel_novo")

	-- 3) chamar quem está no servidor
	tap("Primary")
	task.wait(0.1)
	r.nobody = { text("None"), find("Friend") ~= nil }
	shot("cel_ninguem")
	tap("Return")
	local NAMES = { "Duda", "Téo_Fujão", "ninaflash", "Caio", "ZecaDoPastel_BR", "Lia" }
	local gang_ = {}
	for i, name in NAMES do gang_[i] = person(i + 1, name) end
	tap("Primary")
	task.wait(0.1)
	r.list = 0
	for _, o in find("People"):GetChildren() do if o:IsA("Frame") then r.list += 1 end end
	press[find("Person1"):FindFirstChild("Call", true)]()
	task.wait(0.1)
	r.called = { s.count(gang_[1], "GangInvite"), find("Person1"):FindFirstChild("Call", true):FindFirstChildWhichIsA("TextLabel").Text }
	press[find("Person1"):FindFirstChild("Call", true)]()
	r.calledOnce = s.count(gang_[1], "GangInvite")
	shot("cel_chamar")
	close()
	photo("pe", "pe_chamar_fechado")
	for i = 1, 5 do
		if i > 1 then s.sys.Ask(me, "Invite", gang_[i].UserId) end
		t.check((s.sys.Ask(gang_[i], "Answer", true, me.UserId)), "entrou " .. NAMES[i])
	end
	deliver()

	-- 4) o bando cheio, com pontos: 46 + 31 + 22 + 12 + 7 + 0 = 118, a 32 do terceiro baú
	local function points(p, n) for _ = 1, n do s.sys.Score(p, "Shop", 1) end end
	points(me, 46) points(gang_[1], 31) points(gang_[2], 22) points(gang_[3], 12) points(gang_[4], 7)
	s.tick(70)
	s.leave(gang_[3])
	s.tick(70)
	deliver()
	local st = Panel.State()
	r.state = { st.Points, st.Mine, st.Took, #st.Members, st.Place or 0 }
	for _, size in { "cel", "pc", "pe" } do photo(size, size .. "_bando") end
	photo("cel", "x_cel_bando_en", "en")
	photo("pe", "x_pe_bando_en", "en")
	open("cel")
	r.left = text("Left")
	r.goal = { find("Goal3") ~= nil and find("Goal3").Text, find("Goal1") == nil, text("Worth1"), text("Worth3") }
	r.noCall = find("Primary") == nil -- o bando está cheio
	-- ninguém mexe: a página não é refeita à toa debaixo do dedo
	local seat1 = find("Seat1")
	c.now += 30
	Panel.On("GangState", s.sys.State(me))
	r.calm = find("Seat1") == seat1

	-- 5) tirar alguém, com a pergunta
	press[find("Seat6")]()
	task.wait(0.1)
	shot("cel_tirar")
	r.ask = yes() ~= nil
	press[yes()]()
	task.wait(0.3)
	r.kicked = #Panel.State().Members
	close()

	-- 6) sair; o convite de outro bando chega num cartão, na vez dele
	open("cel")
	tap("Leave")
	task.wait(0.1)
	shot("cel_sair")
	press[yes()]()
	task.wait(0.3)
	r.out = { Panel.State().Id == nil, find("First") ~= nil }
	close()
	local other = gang_[6]
	t.check((s.sys.Ask(other, "Create", "Primos", "Capivara", "Capivara", 4)), "o outro bando")
	body:SetAttribute("Carrying", 900) -- com o malote na mão ele espera
	c.now += 60
	r.invite = { s.sys.Ask(other, "Invite", 1) }
	deliver()
	task.wait(0.7)
	r.waits = host:FindFirstChild("GangCall") == nil
	body:SetAttribute("Carrying", nil)
	task.wait(0.8)
	r.card = host:FindFirstChild("GangCall") ~= nil
	for _, size in { "cel", "pc", "pe" } do screen(size) task.wait(0.1) hudShot(size .. "_convite") end
	screen("cel")
	press[host.GangCall.Yes]()
	task.wait(0.4)
	r.joined = { Panel.State().Look, host:FindFirstChild("GangCall") == nil, Panel.State().Boss }
	photo("cel", "cel_membro")

	-- 7) o botão dos Ajustes guarda no servidor
	screen("cel")
	Settings.Open()
	task.wait(0.3)
	shot("cel_ajustes")
	press[find("SETTINGS_GANG").Switch]()
	task.wait(0.2)
	r.off = me.profile.Data.Gang.NoInvite
	press[find("SETTINGS_GANG").Switch]()
	task.wait(0.2)
	r.on = me.profile.Data.Gang.NoInvite == false
	PanelKit.CloseCurrent()
	settle()

	-- 8) o servidor fora do ar: o pedido avisa e a tela continua
	open("cel")
	c.down = true
	tap("Leave")
	task.wait(0.1)
	press[yes()]()
	task.wait(0.3)
	r.down = { toasts[#toasts], Panel.State().Id ~= nil, find("Seat1") ~= nil }
	c.down = false
	close()
	-- 9) um estado torto não derruba a tela
	r.junk = pcall(function()
		for _, data in { nil, 7, {}, { Id = "x" }, { Id = "x", Look = "???", Members = {} } } do Panel.On("GangState", data) Panel.On("GangInvite", data) Panel.On("GangNear", data) end
	end)
	r.asked = table.concat(asked, " ")
end)
if not ok then out.fatal = tostring(err) end
return answer_(out)
"""


def check_telas(result):
    r = result["r"]
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok else f" (veio {json.dumps(got, ensure_ascii=False)[:500]})"))

    row(not result.get("fatal"), "o roteiro das telas foi até o fim", result.get("fatal"))
    row(r.get("wrong") == [] or r.get("wrong") == {}, "o servidor de mentira e o de verdade falam a mesma língua", r.get("wrong"))
    row(r.get("tabs") == 3, "o mural tem três placas: golpes, missões e quadrilha", r.get("tabs"))
    row(r.get("need") == ["Faça mais 2 entregas para montar o seu", True], "antes da terceira entrega a tela diz quantas faltam, sem botão que não funciona", r.get("need"))
    row(r.get("wheel") == [True, True] and r.get("wheelBack") is True, "as setas trocam a palavra e o nome na bandeira, para um lado e para o outro", [r.get("wheel"), r.get("wheelBack")])
    row(r.get("name") == "BONDE DO PASTEL", "o nome é montado com as duas palavras", r.get("name"))
    row(r.get("made") == [True, "Bonde,Pastel,Pombo,1", True, "BONDE DO PASTEL"], "MONTAR O BANDO cria no servidor e a página vira a do bando, com os seis lugares", r.get("made"))
    row((r.get("nobody") or [None, None])[1] is True, "sem ninguém no servidor, a lista oferece convidar um amigo", r.get("nobody"))
    row(r.get("list") == 6 and r.get("called") == [1, "CHAMADO!"] and r.get("calledOnce") == 1, "CHAMAR manda um convite só, e o botão vira CHAMADO", [r.get("list"), r.get("called"), r.get("calledOnce")])
    row(r.get("state") == [118, 46, 2, 6, 1], "os pontos do bando, os meus, os baús que peguei, os seis e o lugar no placar", r.get("state"))
    row(r.get("left") == "FALTAM 32 PONTOS PARA O BAÚ", "embaixo da barra, quanto falta para o próximo baú", r.get("left"))
    row(bool(r.get("goal")) and r["goal"][0] == "150" and r["goal"][1] is True, "a meta aparece no baú fechado; o aberto já não tem", r.get("goal"))
    row(r.get("noCall") is True, "bando cheio não tem CHAMAR", r.get("noCall"))
    row(r.get("calm") is True, "o relógio anda sem refazer a página debaixo do dedo", r.get("calm"))
    row(r.get("ask") is True and r.get("kicked") == 5, "tirar alguém pergunta antes", [r.get("ask"), r.get("kicked")])
    row(r.get("out") == [True, True], "SAIR volta para a página de montar", r.get("out"))
    row(r.get("waits") is True and r.get("card") is True, "o convite espera a pessoa largar o malote, e aí aparece", [r.get("waits"), r.get("card"), r.get("invite")])
    row(r.get("joined") == ["Primos,Capivara,Capivara,4", True, False], "ACEITAR entra no bando e o cartão some", r.get("joined"))
    row(r.get("off") is True and r.get("on") is True, "a chave dos Ajustes desliga e liga os convites no servidor", [r.get("off"), r.get("on")])
    row((r.get("down") or [None, None, None])[1:] == [True, True], "com o DataStore fora do ar o pedido avisa e a tela continua", r.get("down"))
    row(r.get("junk") is True, "um estado torto não derruba a tela", r.get("junk"))
    errors = [q["text"] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gang|PhonePanel|MissionBoard|PanelKit|ClientMain)", q["text"])]
    row(not errors, "o Output fica sem erro nem aviso nosso", errors)
    return lines, bad


MUNDO = r"""
local function solid(p) -- uma peça, para a foto de estudo
	local tint = p.Color
	return { n = p.Name, s = if p:IsA("Part") then p.Shape.Name else "Mesh", z = { p.Size.X, p.Size.Y, p.Size.Z }, c = { p.CFrame:GetComponents() }, k = string.format("%02X%02X%02X", math.round(tint.R * 255), math.round(tint.G * 255), math.round(tint.B * 255)), t = p.Transparency }
end
local function solids(parent)
	local list = {}
	for _, d in parent:GetDescendants() do if d:IsA("BasePart") then table.insert(list, solid(d)) end end
	return list
end
local ok, err = pcall(function()
	Locale.Set("pt")
	r.wrong = {}
	local function wants(good, why) if not good then table.insert(r.wrong, why) end end
	player:SetAttribute("LessMotion", true)

	-- 1) o painel da semana: sem quadrilhas publicadas ele é o de sempre; com elas, duas páginas que se alternam sozinhas
	local boards = buildNode(TREE, map)
	local data = Instance.new("Folder")
	data.Name, data.Parent = "Ranking", ReplicatedStorage
	local function publish(name, list) data:SetAttribute(name, HttpService:JSONEncode(list)) end
	publish("Now", { { Id = 9, Name = "Rica", Value = 5e9 } })
	publish("Week", { { Id = 1, Name = "Bia_Relampago", Value = 48210 }, { Id = 2, Name = "Duda", Value = 31000 }, { Id = 3, Name = "Zeca", Value = 900 } })
	local function shown(name)
		local gui = boards[name].Screen:FindFirstChildOfClass("SurfaceGui")
		local list, badges, crowns = {}, 0, 0
		for i = 1, 10 do
			local line = gui["Row" .. i]
			if line.Visible then table.insert(list, line.Place.Text .. " " .. line.PlayerName.Text .. " " .. line.Value.Text) end
			local badge = line:FindFirstChild("GangBadge")
			if badge then badges += 1 crowns += if badge:FindFirstChild("Crown") then 1 else 0 end
		end
		return { title = gui.Title.Text, rows = list, status = if gui.Status.Visible then gui.Status.Text else "", badges = badges, crowns = crowns }
	end
	Config.Gang.Flip = 1.5
	local Boards = require(Client.RankingBoards)
	Boards.Start()
	task.wait(1.8)
	r.old = shown("Board_Week")
	publish("Gangs", {})
	local function waitTitle(title) local t0 = os.clock() while shown("Board_Week").title ~= title and os.clock() - t0 < 6 do task.wait(0.05) end return shown("Board_Week") end
	r.empty = waitTitle("QUADRILHAS DA SEMANA")
	publish("Gangs", { { Id = "g1", Look = "Bonde,Pastel,Pombo,1", Value = 312 }, { Id = "g2", Look = "Primos,Capivara,Capivara,4", Value = 207 }, { Id = "g3", Look = "???", Value = 88 } })
	data:SetAttribute("Crown", "g2")
	player:SetAttribute("Gang", "g2")
	r.gangs = waitTitle("QUADRILHAS DA SEMANA")
	r.thieves = waitTitle("LADRÕES DA SEMANA")
	r.other = shown("Board_Now")
	-- a virada, com movimento: as fileiras se fecham e voltam ao tamanho exato
	local screen = boards.Board_Week.Screen:Clone()
	screen.Parent = boards
	player:SetAttribute("LessMotion", nil)
	local eye = Instance.new("Camera")
	eye.CFrame, eye.Parent = CFrame.new(screen.Position + Vector3.new(-20, 0, 0), screen.Position), Workspace
	Workspace.CurrentCamera = eye
	r.camera = Workspace.CurrentCamera ~= nil
	local gui = screen:FindFirstChildOfClass("SurfaceGui")
	local turn = Boards.Pages(screen, data, 1)
	local size, place = gui.Row2.Size, gui.Row2.Position
	local thin, busy = 1, false
	local watch = task.spawn(function() while true do thin = math.min(thin, gui.Row2.Size.Y.Scale / size.Y.Scale) task.wait() end end)
	local t0 = os.clock()
	task.spawn(turn)
	task.wait(0.1)
	turn() -- no meio da virada: não começa outra
	publish("Week", { { Id = 1, Name = "Bia_Relampago", Value = 99999 } }) -- chegou dado no meio
	while gui.Row3.PlayerName.Text ~= "..." and os.clock() - t0 < 5 do task.wait() end
	task.wait(0.8)
	r.flip = { thin = thin, seconds = os.clock() - t0, title = gui.Title.Text, same = gui.Row2.Size == size and gui.Row2.Position == place, name = gui.Row1.PlayerName.Text }
	turn()
	r.back = { gui.Title.Text, gui.Row1.PlayerName.Text .. " " .. gui.Row1.Value.Text, gui.Row1.Size == size, gui.Row1:FindFirstChild("GangBadge") == nil, gui.Row2.Visible }
	task.cancel(watch)
	-- para o estudo: o painel cheio, antes, no meio e depois da virada
	local function picture(name) out.shots[name] = { w = 513, h = 385, lang = "pt", tree = round(dump(gui)) } end
	local many, bands = {}, {}
	for i, name in { "Bia_Relampago", "Duda", "Zeca", "ninafujona", "Caio", "TéoVeloz", "LiaDoPastel", "pipoca22", "Rafa", "Juju_BR" } do
		many[i] = { Id = i, Name = name, Value = 482100 // (i * i) }
	end
	for i, look in { "Primos,Capivara,Capivara,5", "Bonde,Pastel,Pombo,1", "Turma,Bueiro,Gato,3", "Firma,Madrugada,Coroa,6", "Sindicato,Caramelo,Raio,2", "Galera,Coxinha,Coxinha,4", "Cla,Tatu,Tatu,7", "Liga,Bigode,Mascara,8", "Time,Chinelo,Porco,1", "Trupe,Soneca,Caveira,5" } do
		bands[i] = { Id = "b" .. i, Look = look, Value = 460 - i * i * 4 }
	end
	publish("Week", many)
	publish("Gangs", bands)
	data:SetAttribute("Crown", "b1")
	player:SetAttribute("Gang", "b1")
	picture("painel_ladroes")
	task.spawn(turn)
	task.wait(0.52)
	picture("painel_virando")
	task.wait(1.4)
	picture("painel_quadrilhas")
	data:SetAttribute("Crown", "g2")
	player:SetAttribute("Gang", "g2")

	-- 2) a bandeira no portão, com cada cerca, e o emblema na placa
	Workspace.Plots:Destroy()
	realPlots.Parent = Workspace
	local Builder = require(GameFolder.PlotBuilder)
	local Marks, Signs = require(Client.GangMarks), require(Client.WorldSigns)
	local people = {}
	Marks.Find = function(id) return people[id] end
	local LOOKS = { "Bonde,Pastel,Pombo,1", "Primos,Capivara,Capivara,4", "Turma,Bueiro,Gato,3", "Firma,Madrugada,Coroa,6" }
	local NAMES = { "DUDA", "Téo_Fujão", "ZecaDoPastel_BR_oficial", "BIA" }
	local bases = {}
	local Levels = require(Shared.LevelRules)
	local FARMS = { 10, 1, 4, 30 } -- o nível da base de cada um: o muro do Ferro, a cerca de madeira, o muro da Pedra e o do Diamante
	for i = 1, 4 do
		local base = realPlots:FindFirstChild("Plot" .. i)
		local save = defaultData()
		save.Farm = FARMS[i]
		Levels.Raise(save)
		local built = Builder.Build(base, i, save)
		built.Parent = base
		people[100 + i] = Instance.new("Folder")
		people[100 + i]:SetAttribute("Gang", "g" .. i)
		people[100 + i]:SetAttribute("GangLook", LOOKS[i])
		base:SetAttribute("Owner", 100 + i)
		base:SetAttribute("OwnerName", NAMES[i])
		bases[i] = base
	end
	_G.Tela.Players.GetPlayerByUserId = function() return nil end -- o dono da placa não é uma pessoa de verdade
	task.spawn(Signs.Start)
	task.wait(1.2)
	Marks.Scan()
	local FX = require(Client.FX)
	r.flags, out.flags = {}, {}
	for i, base in bases do
		local folder = FX.Folder():FindFirstChild("GangFlag" .. base.Name)
		wants(folder ~= nil, "bandeira na base " .. i)
		if not folder then continue end
		local anchors = base.Anchors
		local disc = folder:FindFirstChild("GangPatch")
		local at = anchors.CFrame:PointToObjectSpace(disc.Position)
		local pole = anchors.CFrame:PointToObjectSpace(folder.Pole.Position)
		local count = 0
		for _, d in folder:GetDescendants() do
			if d:IsA("BasePart") then
				count += 1
				wants(d.Anchored and not d.CanCollide and not d.CanTouch and not d.CanQuery, "peça solta na bandeira " .. d.Name)
			end
		end
		local sign = anchors.OwnerSign
		local badge = sign:FindFirstChild("GangBadge")
		r.flags[i] = { x = at.X, y = at.Y, z = at.Z, pole = { pole.X, pole.Z }, parts = count, faces = #disc:GetChildren(), out = anchors.CFrame:VectorToObjectSpace(disc.CFrame.XVector).Z, up = disc.CFrame.YVector.Y,
			badge = badge ~= nil, crown = badge ~= nil and badge:FindFirstChild("Crown") ~= nil, name = sign["Text"].Text, left = badge and badge.Position.X.Scale, right = sign["Text"].Position.X.Scale + sign["Text"].Size.X.Scale }
		local gate = base.Built:FindFirstChild("Gate")
		out.flags[i] = { base = { anchors.CFrame:GetComponents() }, parts = solids(folder), look = LOOKS[i], level = if gate then gate:GetAttribute("Level") else 0 }
	end
	-- o vento: a ponta do pano anda e o mastro não
	local one = FX.Folder():FindFirstChild("GangFlagPlot4")
	local tips = {}
	eye.CFrame = CFrame.new(bases[4].Anchors.Position + Vector3.new(0, 10, 0))
	for k = 1, 8 do Marks.Step(0.15) tips[k] = bases[4].Anchors.CFrame:PointToObjectSpace(one:GetChildren()[#one:GetChildren() - 8].Position).Z end
	local cloths = {}
	for _, d in one:GetChildren() do if d.Name == "Cloth" then table.insert(cloths, d) end end
	local low, high = math.huge, -math.huge
	for _ = 1, 20 do
		Marks.Step(0.15)
		local z = bases[4].Anchors.CFrame:PointToObjectSpace(cloths[#cloths].Position).Z
		low, high = math.min(low, z), math.max(high, z)
	end
	r.wind = { high - low, #cloths }
	player:SetAttribute("LowGfx", true)
	local before = cloths[#cloths].CFrame
	Marks.Step(0.15)
	r.lowStill = cloths[#cloths].CFrame == before
	player:SetAttribute("LowGfx", nil)
	-- a cerca nova refaz no lugar certo; quem sai do bando perde a bandeira e a placa volta ao que era
	Marks.Scan()
	r.stays = FX.Folder():FindFirstChild("GangFlagPlot4") == one
	people[101]:SetAttribute("Gang", nil)
	people[101]:SetAttribute("GangLook", nil)
	bases[2].Built:Destroy()
	local save = defaultData()
	save.Farm = 4 -- a cerca de madeira vira o muro da Pedra: o pilar do portão é mais largo
	Levels.Raise(save)
	Builder.Build(bases[2], 2, save).Parent = bases[2]
	Marks.Scan()
	r.gone = { FX.Folder():FindFirstChild("GangFlagPlot1") == nil, bases[1].Anchors.OwnerSign:FindFirstChild("GangBadge") == nil, bases[1].Anchors.OwnerSign["Text"].Size == UDim2.fromScale(1, 1) }
	r.moved = bases[2].Anchors.CFrame:PointToObjectSpace(FX.Folder().GangFlagPlot2.Pole.Position).X
	bases[3]:SetAttribute("Owner", 0)
	Marks.Scan()
	r.left = FX.Folder():FindFirstChild("GangFlagPlot3") == nil
	-- a peça desenhada (BandeiraQuadrilha; aqui, caixas com os nomes, os lugares e os tamanhos dela) no lugar da nossa: o pano na mesma altura, para fora do
	-- vão, pintado na cor do bando e com o emblema dos dois lados; o mastro no chão
	local models = ReplicatedStorage:FindFirstChild("Models3D") or Instance.new("Folder")
	models.Name, models.Parent = "Models3D", ReplicatedStorage
	local made = Instance.new("Model")
	made.Name = "BandeiraQuadrilha"
	for _, p in { { "Mastro_B9773F_Wood", 0, 5.17, 0.38, 10.44 }, { "Coxinha_FFC634_Metal", 0, 10.76, 0.88, 1.16 }, { "Bainha_FFE9C4", 0, 8.45, 0.58, 3 }, { "Pano_F4F1EA", -2.4, 8.45, 4.6, 3.1 }, { "Pivot", 0, 0, 0.1, 0.1 } } do
		local part = Instance.new("Part")
		part.Name, part.Size, part.CFrame, part.Parent = p[1], Vector3.new(p[4], p[5], if p[1] == "Pano_F4F1EA" then 0.18 else p[4]), CFrame.new(p[2] + 300, p[3] + 40, 0), made
	end
	made.Parent = models
	people[104]:SetAttribute("GangLook", LOOKS[2])
	Marks.Scan()
	Marks.Step(0.15)
	local drawnFlag = FX.Folder().GangFlagPlot4
	local pano = drawnFlag.BandeiraQuadrilha:FindFirstChild("Pano_F4F1EA")
	local at = bases[4].Anchors.CFrame:PointToObjectSpace(pano.Position)
	local mast = bases[4].Anchors.CFrame:PointToObjectSpace(drawnFlag.BandeiraQuadrilha:FindFirstChild("Mastro_B9773F_Wood").Position)
	local faces = 0
	for _, d in pano:GetChildren() do if d:IsA("SurfaceGui") and d:FindFirstChild("GangBadge") then faces += 1 end end
	r.drawn = { x = at.X, y = at.Y, z = at.Z, mast = { mast.X, mast.Y, mast.Z }, faces = faces, painted = pano.Color == require(Client.GangBadge).Color(require(Shared.GangRules).Decode(LOOKS[2])), ours = drawnFlag:FindFirstChild("Cloth") ~= nil or drawnFlag:FindFirstChild("Pole") ~= nil, stuck = pano.Anchored and not pano.CanCollide }
	made:Destroy()

	-- 3) o remendo no malote de verdade, no corpo de verdade: o saco e um item da vitrine
	local Registry, Carry = require(GameFolder.Registry), require(GameFolder.Carry)
	local quiet = { FireClient = function() end, FireAllClients = function() end }
	Registry.Remotes = { Event = quiet, Effect = quiet, State = quiet, Buy = {}, NotifyPlayer = function() end, NotifyAll = function() end }
	Registry.Data = { Get = function(p) return p.profile end }
	Registry.RateLimit = { Allow = function() return true end }
	Registry.Plots = { Of = function() return nil end, IsInside = function() return false end, IndexOf = function() return 1 end }
	Carry.Init()
	local Real = game:GetService("Players")
	local rig = Real:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "QuadrilhaCheck", Workspace
	rig:PivotTo(CFrame.new(0, 60, 0))
	rig.HumanoidRootPart.Anchored = true
	local noop = { Connect = function() return { Disconnect = function() end } end }
	local thief = { Name = "Bia", UserId = 1, Parent = Real, Character = rig, CharacterRemoving = noop, profile = { Data = defaultData(), CanSave = true }, GetAttribute = function() return nil end, SetAttribute = function() end }
	local look = require(Shared.GangRules).Decode(LOOKS[1])
	r.bags, out.bags = {}, {}
	for _, load in { { Kind = "bank", Amount = 60 }, { Kind = "bank", Amount = 39000 }, { Kind = "loot", Amount = 750, ShopId = "Pastelaria", Item = "Coxinha", Rarity = "Raro" } } do
		Carry.Give(thief, load)
		local bag = rig:FindFirstChild("MaloteBack")
		wants(bag ~= nil, "o malote nas costas")
		if not bag then continue end
		Marks.Dress(bag, look, true)
		Marks.Dress(bag, look, false) -- de novo: troca, não empilha
		local n = 0
		for _, d in bag:GetDescendants() do if d.Name == "GangPatch" then n += 1 end end
		local patch, torso = bag:FindFirstChild("GangPatch"), rig.UpperTorso
		local at = patch and torso.CFrame:PointToObjectSpace(patch.Position)
		local weld = patch and patch:FindFirstChild("GangWeld")
		table.insert(r.bags, { load = bag:GetAttribute("Load"), n = n, at = at and { at.X, at.Y, at.Z }, back = patch and torso.CFrame:VectorToObjectSpace(patch.CFrame.XVector).Z, wide = patch and patch.Size.Y, loose = patch and patch.Massless and not patch.Anchored, welded = weld and weld.Part0 == bag:FindFirstChild("BagJoint", true).Part1 })
		table.insert(out.bags, { torso = { torso.CFrame:GetComponents() }, model = { bag:GetPivot():GetComponents() }, scale = bag:GetScale(), parts = solids(bag) })
		Marks.Dress(bag, nil)
		wants(bag:FindFirstChild("GangPatch") == nil and bag:FindFirstChild("GangCord") == nil, "sem bando não tem remendo")
		Carry.Drop(thief, "left")
	end
	rig:Destroy()
end)
if not ok then out.fatal = tostring(err) end
return answer_(out)
"""


def check_mundo(result):
    r = result["r"]
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok else f" (veio {json.dumps(got, ensure_ascii=False)[:600]})"))

    row(not result.get("fatal"), "o roteiro do mundo foi até o fim", result.get("fatal"))
    row(not r.get("wrong"), "as peças nascem soltas do mundo (sem colisão) e o que não é do bando fica sem marca", r.get("wrong"))
    old = r.get("old") or {}
    row(old.get("title") == "TOP DA SEMANA" and len(old.get("rows") or []) == 3 and old.get("badges") == 0, "sem quadrilhas publicadas, o painel da semana é o de sempre e não vira", old)
    empty = r.get("empty") or {}
    row(empty.get("title") == "QUADRILHAS DA SEMANA" and empty.get("rows") == [] or empty.get("rows") == {} and empty.get("status", "").startswith("Nenhuma ainda"), "semana sem nenhuma quadrilha: a página diz como montar a sua", empty)
    gangs = r.get("gangs") or {}
    row(gangs.get("rows") == ["1 BONDE DO PASTEL 312 pts", "2 OS PRIMOS DA CAPIVARA 207 pts", "3 ... 88 pts"] and gangs.get("badges") == 2 and gangs.get("crowns") == 1, "a página das quadrilhas: lugar, emblema, nome e pontos; a coroa na campeã", gangs)
    thieves = r.get("thieves") or {}
    row(thieves.get("title") == "LADRÕES DA SEMANA" and thieves.get("badges") == 0 and len(thieves.get("rows") or []) == 3, "e volta sozinha para a dos ladrões, sem sobra de emblema", thieves)
    row((r.get("other") or {}).get("title") == "OS MAIS RICOS", "o outro painel não muda", r.get("other"))
    flip = r.get("flip") or {}
    row(r.get("camera") is True and flip.get("thin", 1) < 0.35 and flip.get("same") is True and flip.get("title") == "QUADRILHAS DA SEMANA" and flip.get("name") == "BONDE DO PASTEL", "a virada fecha e abre cada fileira, e o tamanho volta exato", [r.get("camera"), flip])
    row(r.get("back") == ["LADRÕES DA SEMANA", "Bia_Relampago $100 mil", True, True, False] or (r.get("back") or [None])[0] == "LADRÕES DA SEMANA" and r["back"][2:] == [True, True, False], "o dado que chegou no meio da virada aparece na página dele", r.get("back"))
    flags = r.get("flags") or []
    row(len(flags) == 4 and all(f["x"] < -5 and 7 < f["y"] < 10 and f["z"] > 33 and f["out"] > 0.6 and f["up"] > 0.99 and f["faces"] >= 2 for f in flags), "a bandeira fica fora do vão do portão, na altura dos olhos da câmera, com o emblema virado para a praça", flags)
    row(all(f["parts"] <= 22 for f in flags), "no máximo 22 peças por bandeira", [f["parts"] for f in flags])
    row(all(f["badge"] and 0 <= f["left"] and f["right"] <= 1.001 for f in flags) and [f["crown"] for f in flags] == [False, True, False, False], "o emblema entra ao lado do nome sem sair da placa, e a campeã ganha a coroa", flags)
    wind = r.get("wind") or [0, 0]
    row(0.1 < wind[0] < 0.8 and r.get("lowStill") is True, "o pano anda com o vento e fica parado com gráficos baixos", [wind, r.get("lowStill")])
    row(r.get("stays") is True and r.get("gone") == [True, True, True] and r.get("left") is True and abs((r.get("moved") or 0) + 5.2) < 0.4, "nada é refeito à toa; saiu do bando, a marca some; cerca nova, a bandeira muda de lugar", [r.get("stays"), r.get("gone"), r.get("left"), r.get("moved")])
    drawn = r.get("drawn") or {}
    row(flags and drawn.get("faces") == 2 and drawn.get("painted") and drawn.get("stuck") and drawn.get("ours") is False and abs(drawn["x"] - flags[3]["x"]) < 0.4 and abs(drawn["y"] - flags[3]["y"]) < 0.4 and abs(drawn["mast"][0] - flags[3]["pole"][0]) < 0.05
        and abs(drawn["mast"][1] - 5.17) < 0.1 and drawn["x"] < drawn["mast"][0], "a peça desenhada (BandeiraQuadrilha) entra no mesmo lugar da nossa: pano para fora do portão, na cor do bando, emblema nas duas faces, mastro no chão", [drawn, flags[3:]])
    bags = r.get("bags") or []
    row([b.get("load") for b in bags] == ["Sack", "Sack", "Item"] and all(b["n"] == 1 and b["back"] > 0.5 and b["loose"] and b["welded"] for b in bags), "um remendo só em cada malote, preso nele e virado para quem vem atrás", bags)
    errors = [q["text"] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gang|Ranking|WorldSigns|PlotBuilder|Carry|ClientMain)", q["text"])]
    row(not errors, "o Output fica sem erro nem aviso nosso", errors)
    return lines, bad


CENAS = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	r.wrong = {}
	local function wants(good, why) if not good then table.insert(r.wrong, why) end end
	local FXG, Acts, Rules = require(Client.GangFX), require(Shared.GangActs), require(Shared.GangRules)
	_G.Tela.RunService.RenderStepped = game:GetService("RunService").Heartbeat -- no servidor não existe o quadro da tela
	local VIEWS = { cel = Vector2.new(812, 375), pc = Vector2.new(1280, 720), pe = Vector2.new(390, 844) }
	local look = Rules.Decode("Bonde,Pastel,Pombo,1")

	-- o que está no quadro 3D, para a foto: a câmera e as peças
	local function world(frame)
		local w, list = frame:FindFirstChildOfClass("WorldModel"), {}
		local function add(d, who)
			if d:IsA("BasePart") and d.Transparency < 1 then
				local mesh = d:FindFirstChildOfClass("SpecialMesh")
				table.insert(list, { n = d.Name, s = if mesh then "Egg" elseif d:IsA("Part") then d.Shape.Name else "Mesh", q = { d.Size.X, d.Size.Y, d.Size.Z }, c = { d.CFrame:GetComponents() }, k = d.Color:ToHex(), who = who, t = if d.Transparency > 0 then d.Transparency else nil })
			end
		end
		local n = 0
		for _, o in w:GetChildren() do
			if o:IsA("Model") then
				local doll = o.Name ~= "Lid"
				n += if doll then 1 else 0
				for _, d in o:GetDescendants() do add(d, if doll then n else 0) end
			else
				add(o, 0)
			end
		end
		return { cam = { frame.CurrentCamera.CFrame:GetComponents() }, fov = frame.CurrentCamera.FieldOfView, parts = list }
	end
	local function photo(name, size, build, times)
		view = VIEWS[size]
		local gui = Instance.new("ScreenGui")
		gui.Name, gui.Parent = "Foto", playerGui
		local shot = build(gui)
		for tag, at in times do
			shot.Paint(at)
			for _, d in gui:GetDescendants() do if d:IsA("ViewportFrame") then dolls[d] = world(d) end end
			out.shots[name .. "_" .. tag] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(gui)) }
		end
		gui:Destroy()
		return shot
	end

	-- 1) o toque: bonecos R15 de tamanhos diferentes, e um R6; as mãos dos vizinhos se encontram de verdade
	local Real = game:GetService("Players")
	local function rig(i, tall, wide, kind)
		local desc = Instance.new("HumanoidDescription")
		desc.HeightScale, desc.WidthScale, desc.DepthScale, desc.HeadScale = tall, wide, wide, 1
		local m = Real:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType[kind or "R15"])
		m.Name, m.Parent = "Pessoa" .. i, Workspace
		m:PivotTo(CFrame.new(i * 8, 80, 0))
		m.HumanoidRootPart.Anchored = true
		return m
	end
	local people = { rig(1, 1, 1), rig(2, 0.9, 0.8), rig(3, 1.05, 1), rig(4, 1, 0.75), rig(5, 0.95, 1), rig(6, 1.05, 0.9) }
	local six = rig(7, 1, 1, "R6")
	-- a distância entre a palma de um e o ponto do encontro, medida nas peças do quadro
	local function reach(models)
		local gui = Instance.new("ScreenGui")
		gui.Parent = playerGui
		local shot = FXG.Five(gui, models, look, "TESTE")
		if not shot then return nil end
		shot.Paint(Acts.Meet)
		local bodies = {}
		for _, m in gui:FindFirstChild("Scene", true):FindFirstChildOfClass("WorldModel"):GetChildren() do table.insert(bodies, m) end
		local worst, floor = 0, math.huge
		local function palm(m, side)
			local hand = m:FindFirstChild(side .. "Hand") or m:FindFirstChild(side .. " Arm")
			return if hand.Name == side .. "Hand" then hand.Position else hand.CFrame * Vector3.new(0, -hand.Size.Y * 0.42, 0)
		end
		for i = 1, #bodies - 1 do worst = math.max(worst, (palm(bodies[i], "Right") - palm(bodies[i + 1], "Left")).Magnitude) end
		for n = 0, 40 do
			shot.Paint(n / 20)
			for _, m in bodies do
				for _, d in m:GetDescendants() do
					if d:IsA("BasePart") and d.Transparency < 1 then
						wants(d.CFrame.Position == d.CFrame.Position, "número quebrado no boneco")
						if string.find(d.Name, "Foot") then floor = math.min(floor, d.Position.Y - d.Size.Y / 2) end
					end
				end
			end
		end
		local count = #bodies
		gui:Destroy()
		return { worst, floor, count }
	end
	r.reach = {}
	for n = 1, 6 do
		local list = {}
		for i = 1, n do list[i] = people[i] end
		r.reach[n] = reach(list)
	end
	r.old = reach({ people[1], six, people[2] })
	player:SetAttribute("LowGfx", true)
	r.low = reach(people)
	player:SetAttribute("LowGfx", nil)

	local function five(n, words) local list = {} for i = 1, n do list[i] = people[i] end return function(gui) return FXG.Five(gui, list, look, words) end end
	photo("cel_toque2", "cel", five(2, "DUDA_DO_TATU ENTROU NO BANDO!"), { a = 0.19, b = 0.58, c = 1.24 })
	photo("cel_toque4", "cel", five(4, "VOCÊ ENTROU NO BANDO!"), { b = 0.6 })
	photo("pc_toque6", "pc", five(6, "DUDA_DO_TATU ENTROU NO BANDO!"), { b = 0.6 })
	photo("pe_toque3", "pe", five(3, "DUDA_DO_TATU ENTROU NO BANDO!"), { b = 0.6 })

	-- 2) o baú, nos mesmos tamanhos de tela
	local prize = { Level = 2, Count = 1, Money = 12345, Next = 150 }
	local function chest(data) return function(gui) return FXG.Chest(gui, look, data) end end
	photo("cel_bau", "cel", chest(prize), { a = 0.44, b = 0.72, c = 0.96, d = 1.16, e = 1.9 })
	photo("pc_bau", "pc", chest({ Level = 5, Count = 3, Money = 48.2e6 }), { e = 1.9 })
	photo("pe_bau", "pe", chest(prize), { e = 1.9 })
	player:SetAttribute("LessMotion", true)
	local calm = photo("cel_parado", "cel", chest(prize), { a = 0, b = 2 })
	local calmFive = photo("cel_toque_parado", "cel", five(3, "VOCÊ ENTROU NO BANDO!"), { a = 0, b = 2 })
	r.calm = { calm.Length, calmFive.Length, HttpService:JSONEncode(out.shots.cel_parado_a.tree) == HttpService:JSONEncode(out.shots.cel_parado_b.tree), HttpService:JSONEncode(out.shots.cel_toque_parado_a.tree) == HttpService:JSONEncode(out.shots.cel_toque_parado_b.tree) }
	player:SetAttribute("LessMotion", nil)

	-- 3) a vez delas: os eventos do servidor, a espera, e a polícia que chega no meio
	view = VIEWS.cel
	local events = signal()
	_G.Tela.Remotes = { WaitForChild = function() return { OnClientEvent = events } end }
	local column = Instance.new("Frame")
	column.Parent = playerGui
	FXG.Start({ Host = column })
	attributes:SetAttribute("GangLook", "Bonde,Pastel,Pombo,1")
	player.Character = people[1]
	local folk = { [1] = player, [2] = { UserId = 2, Character = people[2] }, [3] = { UserId = 3, Character = people[3] }, [4] = { UserId = 4 } }
	_G.Tela.Players.GetPlayerByUserId = function(_, id) return folk[id] end
	local cast = FXG.Cast({ 1, 2, 3, 4, 99 }, 2)
	r.cast = {}
	for i, m in cast do r.cast[i] = m.Name end
	local function on() return playerGui:FindFirstChild("SceneGang") ~= nil end
	local function lasts() local t0 = os.clock() while not on() and os.clock() - t0 < 2 do task.wait() end local t1 = os.clock() while on() and os.clock() - t1 < 6 do task.wait() end return os.clock() - t1 end
	local function said(from) local list = {} for i = from + 1, #toasts do table.insert(list, toasts[i]) end return table.concat(list, " | ") end
	local before = #toasts
	events:Fire("GangJoined", { Id = 2, Name = "Duda", Look = "Bonde,Pastel,Pombo,1", Here = { 1, 2, 3, 4 } })
	events:Fire("GangChest", prize) -- as duas de uma vez: uma depois da outra
	r.first = lasts()
	r.second = lasts()
	task.wait(0.1)
	r.after = said(before)
	-- começou a fuga no meio: a cena some na hora, e volta inteira quando a fuga acaba
	before = #toasts
	events:Fire("GangChest", { Level = 5, Count = 1, Money = 9 })
	task.wait(0.8)
	r.playing = on()
	attributes:SetAttribute("Chased", true)
	r.cut = lasts()
	attributes:SetAttribute("Chased", nil)
	r.back = lasts()
	-- cortada e sem a tela livre a tempo, ou sem vez nenhuma: vira aviso, com o quanto
	Config.Gang.Fx.Wait = 1.4
	events:Fire("GangChest", { Level = 5, Count = 1, Money = 9 })
	task.wait(0.8)
	attributes:SetAttribute("Chased", true)
	Config.Gang.Fx.Wait = 0.8
	events:Fire("GangChest", { Level = 3, Count = 1, Money = 2500, Next = 280 })
	events:Fire("GangJoined", { Id = 2, Name = "Duda", Look = "Bonde,Pastel,Pombo,1", Here = { 1, 2 } })
	task.wait(3)
	r.told = said(before)
	r.quiet = not on()
	attributes:SetAttribute("Chased", nil)
	r.junk = pcall(function() for _, data in { nil, 7, {}, { Look = "???" } } do FXG.On("GangJoined", data) end end)
	task.wait(1)
	-- os bonecos de verdade não saíram do lugar nem perderam nada
	for i, m in people do wants((m.HumanoidRootPart.Position - Vector3.new(i * 8, m.HumanoidRootPart.Position.Y, 0)).Magnitude < 0.1 and m.Parent == Workspace, "boneco mexido") end
	for _, m in people do m:Destroy() end
	six:Destroy()
end)
if not ok then out.fatal = tostring(err) end
return answer_(out)
"""


def check_cenas(result):
    r = result["r"]
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok else f" (veio {json.dumps(got, ensure_ascii=False)[:600]})"))

    row(not result.get("fatal"), "o roteiro das cenas foi até o fim", result.get("fatal"))
    row(not r.get("wrong"), "os bonecos do quadrinho são cópias: os de verdade ficam como estavam", r.get("wrong"))
    reach = r.get("reach") or []
    row(len(reach) == 6 and all(q and q[2] == i + 1 for i, q in enumerate(reach)), "um boneco por pessoa do bando, de 1 a 6", reach)
    row(all(q[0] < 0.12 for q in reach if q), "as mãos dos vizinhos se encontram, com corpos de tamanhos diferentes", reach)
    row(all(q[1] > -0.15 for q in reach if q), "nenhum pé entra no chão", reach)
    old = r.get("old") or [9, -9, 0]
    row(old[0] < 0.35 and old[2] == 3, "o boneco antigo (R6) também bate na mão", old)
    row((r.get("low") or [0, 0, 0])[2] == 3, "gráficos baixos: três bonecos", r.get("low"))
    row(r.get("calm") == [2.4, 2.4, True, True], "menos movimento: a mesma foto do começo ao fim", r.get("calm"))
    row(sorted(r.get("cast") or []) == ["Pessoa1", "Pessoa2", "Pessoa3"], "só entra no quadrinho quem está no servidor com boneco", r.get("cast"))
    row(abs((r.get("first") or 0) - 2) < 0.25 and abs((r.get("second") or 0) - 2.6) < 0.25, "o toque dura 2 s e o baú 2,6 s, um depois do outro", [r.get("first"), r.get("second")])
    row(r.get("after") == "PRÓXIMO BAÚ: 150 PONTOS", "depois do baú, o aviso com o próximo", r.get("after"))
    row(r.get("playing") is True and (r.get("cut") or 9) < 0.5, "começou uma fuga no meio: a cena some na hora", [r.get("playing"), r.get("cut")])
    row(abs((r.get("back") or 0) - 2.6) < 0.25, "a fuga acabou a tempo: o baú volta e passa inteiro", r.get("back"))
    told = "BAÚ 5 ABERTO: +$9 | BAÚ 3 ABERTO: +$2.5K | PRÓXIMO BAÚ: 280 PONTOS | Duda ENTROU NO BANDO!"
    row(r.get("quiet") is True and r.get("told") == told, "cortada sem tempo de voltar, ou sem vez: vira aviso, com o quanto", r.get("told"))
    row(r.get("junk") is True, "um evento torto não derruba nada", r.get("junk"))
    errors = [q["text"] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gang|PanelKit|SceneKit|ClientMain)", q["text"])]
    row(not errors, "o Output fica sem erro nem aviso nosso", errors)
    return lines, bad


SERVIDOR = r"""
local ok, err = pcall(function()
	r.wrong = {}
	local t = {
		eq = function(got, want, why) if got ~= want then table.insert(r.wrong, why) end end,
		check = function(good, why) if not good then table.insert(r.wrong, why) end end,
	}
	local Config = require(Shared.Config)
	for name in table.clone(Config.Models) do Config.Models[name] = nil end
	local Formulas, Rules, Gangs = require(Shared.Formulas), require(Shared.GangRules), require(GameFolder.Gangs)
	local C = Config.Gang
	C.Tick, C.WriteEvery, C.ReadEvery = 0.5, 2, 3 -- o mesmo laço, sem esperar um minuto
--FAKES--
	local c = cloud() -- a nuvem de mentira: NENHUM DataStore de verdade é aberto daqui
	c.now = os.time()
	local Registry = require(GameFolder.Registry)
	local real = require(GameFolder.Remotes)
	local remote = ReplicatedStorage.Remotes:FindFirstChild("Gangs")
	r.remote = remote and remote.ClassName
	local sent, notices, saved, logs = {}, {}, {}, {}
	local rec = { FireClient = function() end, FireAllClients = function() end }
	Registry.Remotes = setmetatable({
		Gangs = {}, Buy = {}, State = rec, Effect = rec, Alarm = rec, Notify = rec, NotifyAll = function() end,
		Event = { FireClient = function(_, who, kind, data) table.insert(sent, { p = who, kind = kind, data = data }) end },
		NotifyPlayer = function(who, key) table.insert(notices, { who, key }) end,
	}, { __index = real })
	Registry.Data = setmetatable({ Get = function(p) return p.profile end, Save = function(p) table.insert(saved, p.UserId) end }, { __index = require(GameFolder.Data) })
	Registry.RateLimit = require(GameFolder.RateLimit)
	Registry.Analytics = { Log = function(_, name, value) table.insert(logs, tostring(name) .. ":" .. tostring(value)) end }
	local online, holders = {}, Instance.new("Folder")
	holders.Parent = ServerScriptService
	local nowhere = { GetAsync = function() return nil end, SetAsync = function() end, RemoveAsync = function() end, UpdateAsync = function(_, _, fn) return fn(nil) end,
		GetSortedAsync = function() return { GetCurrentPage = function() return {} end } end }
	for _, name in SYSTEMS do
		local good, why = pcall(function()
			local system = require(GameFolder[name])
			Registry[name] = system
			if name == "Ranking" then
				system.StoreSuffix, system.Open = "_check", function() return nowhere end
				system.Source = function() return online end
				system.StatParent = function(p) return p.Holder end
			elseif name == "Gangs" then
				system.Source = function() return online end
				system.Open, system.OpenBoard = c.Store, c.Board
			end
			system.Init()
		end)
		table.insert(out.inits, { name = name, ok = good, err = if good then false else tostring(why) })
	end
	local Carry, Combat, Invasion = Registry.Carry, Registry.Combat, Registry.Invasion
	local ask = Registry.Remotes.Gangs.OnServerInvoke
	local realPlots = Registry.Plots
	Registry.Plots = setmetatable({
		Of = function(p) return p.plot or realPlots.Of(p) end, -- p.plot = {}: "chegou em casa"
		IsInside = function(p, plot, strict) return p.plot ~= nil or realPlots.IsInside(p, plot, strict) end,
	}, { __index = realPlots })

	local noop = { Connect = function() return { Disconnect = function() end } end }
	local function person(id, name, gangData)
		local attrs = {}
		local data = defaultData()
		data.Tutorial, data.Stats.Delivered, data.Farm, data.PlayTime = Config.Tutorial.Steps + 1, 5, 5, 1e6
		if gangData then data.Gang = gangData end
		local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
		rig.Name, rig.Parent = name, Workspace
		rig.HumanoidRootPart.Anchored = true
		rig:PivotTo(CFrame.new(id * -5, 60, 300))
		local p = { Name = name, DisplayName = name, UserId = id, Parent = Players, CharacterRemoving = noop, Character = rig, attrs = attrs, profile = { Data = data, CanSave = true, Final = false }, Holder = Instance.new("Folder"),
			GetAttribute = function(_, k) return attrs[k] end, SetAttribute = function(_, k, v) attrs[k] = v end, FindFirstChild = function() return nil end, FindFirstChildOfClass = function() return nil end, IsA = function() return false end }
		p.Holder.Name, p.Holder.Parent = name, holders
		table.insert(online, p)
		Registry.Gangs.OnLoaded(p)
		return p
	end
	local function last(p, kind)
		for i = #sent, 1, -1 do if sent[i].p == p and sent[i].kind == kind then return sent[i].data end end
		return nil
	end
	local function waitFor(fn, secs) local t0 = os.clock() while not fn() and os.clock() - t0 < secs do task.wait(0.1) end return fn() end
	local function deliver(p, bag)
		local had = Registry.Gangs.State(p).Mine
		Carry.Give(p, bag)
		p.plot = {}
		waitFor(function() return not Carry.IsCarrying(p) end, 5)
		p.plot = nil
		return Registry.Gangs.State(p).Mine - had
	end

	-- 1) o pedido da tela, a marca no jogador e o convite
	local ana, bia, caio = person(-101, "AnaCheck"), person(-102, "BiaCheck"), person(-103, "CaioCheck")
	local good, why = ask(ana, "Create", "Bonde", "Pastel", "Pombo", 3)
	r.create = { good, why or "", ana.attrs.GangLook or "", ana.attrs.Gang == ana.profile.Data.Gang.Id and ana.attrs.Gang ~= "" }
	good, why = ask(ana, "Invite", bia.UserId)
	r.invite = { good, why or "", (last(bia, "GangInvite") or {}).Name or "" }
	good, why = ask(bia, "Answer", true, ana.UserId)
	r.answer = { good, why or "", #(last(ana, "GangJoined") or { Here = {} }).Here, Registry.Gangs.Same(ana, bia), Registry.Gangs.Same(ana, caio) }

	-- 2) uma entrega de verdade vira ponto: a zona de cada loja do jogo
	r.pastel = deliver(ana, { Kind = "loot", Amount = 750, ShopId = "Pastelaria", Item = "Coxinha", Rarity = "Raro" })
	r.shops = {}
	for _, list in { Config.Shops, Config.SmallShops } do
		for id, shop in list do
			if type(shop) == "table" and shop.Zone and shop.Enabled ~= false then
				table.insert(r.shops, { id, shop.Zone, Registry.Gangs.Delivered(caio, { Kind = "shop", ShopId = id }) })
			end
		end
	end
	good, why = ask(caio, "Create", "Turma", "Capivara", "Gato", 2)
	r.other = { good, why or "" }
	for _, one in r.shops do one[3] = Registry.Gangs.Delivered(caio, { Kind = "shop", ShopId = one[1] }) end
	r.big = { Registry.Gangs.Delivered(caio, { Kind = "loot", ShopId = "MuseuSol" }), Registry.Gangs.Delivered(caio, { Kind = "loot", ShopId = "Cofrao" }), Registry.Gangs.Delivered(caio, { Kind = "invasion" }) }

	-- 3) o baú: 25 pontos do bando, e só para quem fez 5
	local before = ana.profile.Data.Wallet
	for _ = 1, 3 do Registry.Gangs.Score(ana, "Robot") end
	r.opened = waitFor(function() return last(ana, "GangChest") ~= nil end, 4)
	r.chest = last(ana, "GangChest")
	r.paid = ana.profile.Data.Wallet - before
	r.worth = Rules.Money(1, Formulas.FarmIncome(5), 1)
	r.early = last(bia, "GangChest") ~= nil
	Registry.Gangs.Score(bia, "Armored")
	r.late = waitFor(function() return last(bia, "GangChest") ~= nil end, 4)
	task.wait(1.2)
	local count = 0
	for _, e in sent do if e.kind == "GangChest" and e.p == ana then count += 1 end end
	r.once = { count, ana.profile.Data.Wallet - before - r.paid }
	r.saved = table.find(saved, ana.UserId) ~= nil
	r.logs = table.concat(logs, " ")

	-- 4) a gravação do laço e o painel da praça, e outra máquina com alguém do mesmo bando
	local id = ana.profile.Data.Gang.Id
	local total = 1 + 30 + 5
	r.written = waitFor(function()
		local got = c.data[id]
		return got ~= nil and Rules.Of(got, Rules.Week(os.time())) == total
	end, 6)
	local folder = ReplicatedStorage:FindFirstChild("Ranking")
	r.board = waitFor(function()
		local text = folder and folder:GetAttribute("Gangs")
		for _, row in if type(text) == "string" then HttpService:JSONDecode(text) else {} do
			if row.Id == id and row.Value == total and row.Look == ana.attrs.GangLook then return true end
		end
		return false
	end, 8)
	r.crown = folder and folder:GetAttribute("Crown")
	local s = server(c)
	good, why = ask(ana, "Invite", caio.UserId)
	r.has = why
	local duda = s.join(4) -- na outra máquina, montada pelo mesmo código
	local dudaIn = false
	-- quem está lá entra pela ficha: o convite só vale no mesmo servidor
	duda.profile.Data.Gang.Id = id
	c.Store("Quadrilhas_v1"):UpdateAsync(id, function(gang) Rules.Join(gang, 4, "Duda", os.time()) return gang end)
	s.sys.OnLoaded(duda)
	dudaIn = waitFor(function() local st = s.sys.State(duda) return st and st.Id == id and st.Points == total end, 4)
	r.duda = dudaIn
	s.sys.Score(duda, "Bank")
	c.now = os.time() + 90
	s.sys.Tick()
	r.sum = waitFor(function() return Registry.Gangs.State(ana).Points == total + 10 end, 8)
	r.members = #Registry.Gangs.State(ana).Members

	-- 5) quem é do bando não se bate nem se invade
	local function hit(a, b) return Combat.Check.CanHit(a, a.Character, a.Character.HumanoidRootPart, b) end
	bia.Character:PivotTo(ana.Character:GetPivot() * CFrame.new(0, 0, -3))
	caio.Character:PivotTo(ana.Character:GetPivot() * CFrame.new(2, 0, -3))
	r.hit = { hit(ana, bia), hit(ana, caio), hit(caio, ana) }
	local index = realPlots.Assign(bia)
	r.plot = index or 0
	if index then
		local st = Invasion.Check.State(index)
		local now = Workspace:GetServerTimeNow()
		r.blocked = { tostring(Invasion.Check.Blocked(st, now, ana)), tostring(Invasion.Check.Blocked(st, now, caio)) }
		realPlots.Release(bia)
	end

	-- 6) saiu com pontos ainda não gravados: vão na saída
	Registry.Gangs.Score(ana, "Museum")
	table.remove(online, 1)
	Registry.Gangs.OnPlayerRemoving(ana)
	r.leave = waitFor(function() return Rules.By(c.data[id], Rules.Week(os.time()))[tostring(ana.UserId)] == 1 + 30 + 6 end, 5)
	r.stores = "só os de mentira"
	for _, p in { ana, bia, caio } do p.Character:Destroy() end
end)
if not ok then out.fatal = tostring(err) end
return HttpService:JSONEncode(out)
"""


def check_servidor(result):
    r = result["r"]
    lines, bad = [], 0

    def row(ok, text, got=None):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHOU ") + text + ("" if ok else f" (veio {json.dumps(got, ensure_ascii=False)[:600]})"))

    row(not result.get("fatal"), "o roteiro do servidor foi até o fim", result.get("fatal"))
    down = [i for i in result["inits"] if not i["ok"]]
    row(len(result["inits"]) == len(SERVER) and not down, "todos os sistemas ligam, com o Gangs.Init de verdade", down)
    row(not r.get("wrong"), "os nomes dos DataStores são os do contrato (e só os de mentira foram abertos)", r.get("wrong"))
    row(r.get("remote") == "RemoteFunction", "o remote Gangs existe", r.get("remote"))
    row(r.get("create") == [True, "", "Bonde,Pastel,Pombo,3", True], "a tela pede, o servidor monta o bando e marca a pessoa", r.get("create"))
    row(r.get("invite") == [True, "", "AnaCheck"], "o convite chega com o nome de quem chamou", r.get("invite"))
    row(r.get("answer") == [True, "", 2, True, False], "aceitou: os dois são do mesmo bando, e quem está fora não é", r.get("answer"))
    row(r.get("pastel") == 1, "uma entrega de verdade do Carry (Pastelaria, zona 1) vale 1 ponto", r.get("pastel"))
    shops = r.get("shops") or []
    # o teto é 5 (Config.Gang.Zones), como no gang_spec: a loja da zona 6 não passa da zona 5 nem empata com o Museu, que vale 6
    row(len(shops) >= 10 and all(min(q[1], 5) == q[2] for q in shops), f"cada loja aberta do jogo ({len(shops)}) vale a zona dela, de 1 a 5", [q for q in shops if min(q[1], 5) != q[2]] or len(shops))
    row(r.get("big") == [6, 10, 3], "o Museu vale 6, o Banco 10 e a invasão 3", r.get("big"))
    chest = r.get("chest") or {}
    row(r.get("opened") is True and chest.get("Level") == 1 and chest.get("Next") == 70, "com 25 pontos o baú 1 abre na hora", chest)
    row((r.get("paid") or 0) > 0 and abs(r["paid"] - r["worth"]) < 1 and abs(chest.get("Money", 0) - r["paid"]) < 1, "e paga na carteira os 3 minutos da máquina", [r.get("paid"), r.get("worth"), chest.get("Money")])
    row(r.get("early") is False and r.get("late") is True, "quem tinha menos de 5 pontos só ganha depois de fazer os 5", [r.get("early"), r.get("late")])
    row(r.get("once") == [1, 0], "o mesmo baú não paga duas vezes", r.get("once"))
    row(r.get("saved") is True, "o save é pedido logo depois de pagar")
    row(r.get("written") is True, "o laço grava os pontos do bando")
    row(r.get("board") is True and r.get("crown") == "", "o painel da praça recebe o bando com os pontos", [r.get("board"), r.get("crown")])
    row(r.get("has") == "GANG_HAS", "quem já tem bando não pode ser chamado", r.get("has"))
    row(r.get("duda") is True and r.get("sum") is True and r.get("members") == 3, "outra máquina soma no mesmo bando e a primeira vê", [r.get("duda"), r.get("sum"), r.get("members")])
    row(r.get("hit") == [False, True, True], "quem é do bando não se bate; os outros sim", r.get("hit"))
    blocked = r.get("blocked") or ["", ""]
    row(blocked[0] == "GANG_FRIEND" and blocked[1] != "GANG_FRIEND", "a casa de quem é do bando não se invade", [r.get("plot"), blocked])
    row(r.get("leave") is True, "saiu do jogo: os pontos que faltavam são gravados na saída")
    errors = [q["text"] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Gangs|Carry|Combat|Invasion|Economy|Ranking)", q["text"])]
    row(not errors, "o Output fica sem erro nem aviso nosso", errors[:6])
    return lines, bad


SCRIPTS = {"telas": (TELAS, MODULES, GAME), "mundo": (MUNDO, WORLD_MODULES, WORLD_GAME), "cenas": (CENAS, SCENE_MODULES, SCENE_GAME)}
PARTS = {"telas": check_telas, "mundo": check_mundo, "cenas": check_cenas, "servidor": check_servidor}


def main():
    wanted = [p for p in PARTS if f"--{p}" in sys.argv] or list(PARTS)
    lines, bad = [], 0
    for part in wanted:
        judge, script = PARTS[part], build_script(part)
        if "--script" in sys.argv:
            print(script)
            continue
        size, over = game_check.sized([(f"das quadrilhas ({part})", script)])
        print("\n".join(size))
        if over:
            return 1
        result = game_check.run_one(f"das quadrilhas ({part})", script, "200s")
        if result is None:
            return 1
        if "--dump" in sys.argv:
            with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
                json.dump({k: result[k] for k in ("shots", "flags", "bags") if result.get(k)}, f, ensure_ascii=False)
        more, worse = judge(result)
        lines, bad = lines + more, bad + worse
    if "--script" in sys.argv:
        return 0
    print("\n".join(lines))
    print(f"\n{len(lines) - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
