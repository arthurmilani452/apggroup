#!/usr/bin/env python3
"""
Confere o CHAMAR AMIGO (Config.Friends), as ARMAS RARAS (Config.RareArms) e o FUNIL (Config.Analytics.Funnel) num servidor do Roblox de verdade (Open Cloud,
Luau Execution).

    python3 avenida/tools/smoke/amigos_check.py              # as duas partes ao mesmo tempo (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/amigos_check.py --servidor   # só o servidor
    python3 avenida/tools/smoke/amigos_check.py --telas      # só as telas (com --dump <a.json> guarda as árvores para desenhar)
    python3 avenida/tools/smoke/amigos_check.py --servidor --script   # só imprime o script Luau que seria enviado

Servidor: os sistemas de verdade (Economy, Plots, Bonus, Carry, Combat, Friends, RareArms e Analytics), com malotes entregues no terreno de cada um. Os jogadores são
tabelas e o Data é um gravador: nenhum DataStore é tocado. Quem responde se dois são amigos e de quem veio o convite é o teste (os jogadores não são do Roblox), mas a
conferência pergunta ao motor (ReflectionService) se cada função dessas existe com esse nome e esses argumentos. Os passos do funil ficam anotados aqui, sem ir para o painel.
Telas: o mesmo motor do screens_check, com o lugar do amigo do lado do dinheiro, a telinha do convite, os visuais raros no ferro-velho e o cartão da entrega.
Não exercitado aqui: a janela de convite do Roblox, uma amizade de verdade, o som e o save de verdade.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casa_check  # noqa: E402
import game_check  # noqa: E402
import screens_check  # noqa: E402

EXTRA_SYSTEMS = ("Bonus", "Friends", "RareArms")
SENT = "AnalyticsService:LogOnboardingFunnelStepEvent(player, step, A.Funnel.Steps[step].Name)"


def patched(name, text):
    """As portas que só o teste usa: a chegada de um jogador de mentira, o relógio do amigo novo e os passos do funil."""
    if name == "Friends":
        text = screens_check.swap(text, "\tPlayers.PlayerAdded:Connect(added)\n", "\tFriends.Added, Friends.Tick = added, system.Tick\n\tPlayers.PlayerAdded:Connect(added)\n", name)
    if name == "Analytics":
        text = screens_check.swap(text, SENT, "_G.Funnel(player, step, A.Funnel.Steps[step].Name)", name)
        text = screens_check.swap(text, "function Analytics.Init()\n", "Analytics.Track = track\nfunction Analytics.Init()\n", name)
    return text


def build_servidor():
    casa_check.WANTED = tuple(casa_check.WANTED) + tuple(s for s in EXTRA_SYSTEMS if s not in casa_check.WANTED)
    names = ", ".join(json.dumps(s) for s in casa_check.systems())
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([(n, patched(n, t)) for n, t in casa_check.game_sources()]),
        f"local SYSTEMS = {{ {names} }}",
        casa_check.HOOK, game_check.default_data(), casa_check.HEAD, casa_check.BODY, SERVER, casa_check.TAIL,
    ])


SERVER = r"""
	machines() scenes()
	local Friends, Arms, Rules = Registry.Friends, Registry.RareArms, require(Shared.ArmRules)
	local F, A = Config.Friends, Config.RareArms
	local states, sent, logs, steps, asks = {}, {}, {}, {}, 0
	Registry.Tutorial = { Step = function(p) return p.profile.Data.Tutorial end, OnRobbed = function() end, OnDelivered = function() end }
	Registry.Remotes.State = { FireClient = function(_, who, state) states[who.Name] = state end }
	Registry.Remotes.Event = { FireClient = function(_, who, kind, data) table.insert(sent, { who = who.Name, kind = kind, data = data }) end }
	Registry.Analytics.Log = function(who, name, value, fields) table.insert(logs, { who.Name, name, value, fields and fields.arma }) end
	_G.Funnel = function(who, step, name) table.insert(steps, { who.Name, step, name }) end

	-- 0) o motor tem cada função que o jogo chama, com esses argumentos
	local function method(class, name)
		for _, m in game:GetService("ReflectionService"):GetMethodsOfClass(class) do
			if m.Name == name then
				local list = {}
				for _, q in m.Parameters do table.insert(list, q.Name) end
				return table.concat(list, " ")
			end
		end
		return "não existe"
	end
	r.engine = {
		friends = method("Player", "IsFriendsWithAsync"), join = method("Player", "GetJoinData"), can = method("SocialService", "CanSendGameInviteAsync"),
		invite = method("SocialService", "PromptGameInvite"), funnel = method("AnalyticsService", "LogOnboardingFunnelStepEvent"),
	}
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	r.remote = remotes and remotes:FindFirstChild("Arms") and remotes.Arms.ClassName

	local function join(name, over, mates, host)
		local p = fake(name, over)
		p.UserId = 9e9 + #people -- os números dos jogadores de verdade são positivos: um convite de um negativo não conta
		local bag = Instance.new("Backpack")
		p.profile.CanSave, p.profile.Final = true, false
		p.Bag, p.Mates = bag, mates or {}
		p.FindFirstChildOfClass = function(_, class) return if class == "Backpack" then bag else nil end
		p.IsFriendsWithAsync = function(_, id) asks += 1 task.wait(0.1) return p.Mates[id] == true end
		p.GetJoinData = function() return { ReferredByPlayerId = host } end
		p.CharacterAdded = noop
		Plots.Assign(p)
		Friends.OnLoaded(p)
		Friends.Added(p)
		task.wait(0.4)
		return p
	end
	local function state(p) Economy.Push(p) task.wait(0.3) return states[p.Name] end
	local function ids(p) local s = state(p).Friends return if s then s.Ids else "sem Friends" end
	local function last(who, kind) for k = #sent, 1, -1 do if sent[k].who == who.Name and sent[k].kind == kind then return sent[k].data end end return nil end
	local function gifts(who) local n = 0 for _, e in sent do if e.who == who.Name and e.kind == "FriendGift" then n += 1 end end return n end
	-- um malote já no terreno dele: entra na carteira no passo seguinte. Devolve o aviso da entrega e quanto entrou
	local function deliver(p, m)
		pivot(p, baseOf(Plots.IndexOf(p)) * CFrame.new(0, 0.1 + standing(p), 20))
		local wallet, before = p.profile.Data.Wallet, #sent
		local gave, why_ = Carry.Give(p, m)
		if not gave then return { why = tostring(why_) }, 0 end
		waitFor(function() return not Carry.IsCarrying(p) end, 3)
		return if #sent > before then last(p, "Delivered") or {} else {}, p.profile.Data.Wallet - wallet
	end
	local function shop(id, amount) return { Kind = "shop", ShopId = id, Amount = amount or 100 } end

	-- 1) quem é amigo de quem, e o bônus dos dois
	local grown = { Tutorial = 6, House = 1, Wallet = 1000, Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1 } }
	local ana = join("Ana", grown)
	r.alone = ids(ana)
	local _, solo = deliver(ana, shop("Padaria"))
	local beto = join("Beto", grown, { [ana.UserId] = true })
	r.pair = { ids(ana), ids(beto), ana.UserId, beto.UserId }
	local news, both = deliver(ana, shop("Padaria"))
	r.bonus = { solo, both, news.base, news.amount, #(news.friends or {}) }
	local caio = join("Caio", grown)
	local _, apart = deliver(caio, shop("Padaria"))
	r.stranger = { ids(caio), apart, #ids(ana) }
	local raided, taken = deliver(ana, { Kind = "invasion", Amount = 100, VictimId = caio.UserId })
	r.raid = { taken, raided.friends == nil } -- do cofre dos outros, sem bônus
	r.asked = asks
	Friends.OnPlayerRemoving(beto)
	r.left = { ids(ana), select(2, deliver(ana, shop("Padaria"))) }

	-- 2) o amigo novo: a lição terminada paga os dois, uma vez só
	local function cookies(p) return (p.profile.Data.Looks or {}).Cookies or 0 end
	local davi = join("Davi", { Tutorial = 2, Wallet = 0 }, { [ana.UserId] = true }, ana.UserId)
	r.came = { davi.profile.Data.Friends.By == ana.UserId, cookies(davi), cookies(ana) }
	Friends.Tick(people)
	r.early = { cookies(davi), cookies(ana), gifts(davi) }
	davi.profile.Data.Tutorial = 6
	Friends.Tick(people)
	r.grew = { cookies(davi), cookies(ana), gifts(davi), gifts(ana) }
	local his, hers = last(davi, "FriendGift") or {}, last(ana, "FriendGift") or {}
	r.told = { his.cookies, his.name, his.host, hers.cookies, hers.name, hers.host }
	Friends.OnLoaded(davi)
	for _ = 1, 3 do Friends.Tick(people) end
	r.once = { cookies(davi), cookies(ana), gifts(davi), gifts(ana) }
	local eva = join("Eva", { Tutorial = 6 }, {}, ana.UserId) -- já jogava: o convite não a faz nova
	Friends.Tick(people)
	r.old = { cookies(eva), cookies(ana), (eva.profile.Data.Friends or {}).By or 0 }

	-- 3) as armas raras: a conta, a certeza no fim, a ferramenta nova na mochila e na mão
	local function tool(p, weapon)
		for _, box in { p.Bag, p.Character } do
			for _, one in box:GetChildren() do
				if one:IsA("Tool") and one:GetAttribute("WeaponId") == weapon then return one, box == p.Character end
			end
		end
		return nil
	end
	local function seen(p, weapon) local one, held = tool(p, weapon) return { if one then one:GetAttribute("Look") or "" else "sem arma", held == true, if one then #one:GetChildren() else 0 } end
	A.Odds.Raro.Chance, A.Flat = 0, 1 -- só neste teste: sai só na certeza
	Combat.GiveWeapons(ana)
	r.usual = seen(ana, "Chinelo")
	local tries = { false, false, false, false, false }
	for n = 1, A.Odds.Raro.Sure do
		local got = (deliver(ana, shop("Pastelaria", 10))).arm
		if n <= 2 or n >= A.Odds.Raro.Sure - 1 then tries[if n <= 2 then n else n - A.Odds.Raro.Sure + 4] = got and { got.Id, got.Won, got.Have, got.Need } end
	end
	r.tries = tries
	r.wearing = seen(ana, "Chinelo")
	r.save = { ana.profile.Data.Arms.Own.Pastel, ana.profile.Data.Arms.On.Chinelo, ana.profile.Data.Arms.Miss.Pastel == nil }
	r.over = (deliver(ana, shop("Pastelaria", 10))).arm == nil -- já é dela
	local armsState = state(ana).Arms
	r.screen = armsState and { armsState.Own.Pastel, armsState.On.Chinelo }
	ana.Character:FindFirstChildOfClass("Humanoid"):EquipTool((tool(ana, "Chinelo")))
	task.wait(1 / A.Rate)
	local function wear(p, weapon, id) task.wait(1 / A.Rate + 0.03) return Arms.Wear(p, weapon, id) end
	r.off = { wear(ana, "Chinelo", ""), seen(ana, "Chinelo") }
	r.on = { wear(ana, "Chinelo", "Pastel"), seen(ana, "Chinelo") }
	r.wrong = { wear(ana, "Chinelo", "Brasa"), wear(ana, "TacoMadeira", "Pastel"), wear(ana, "Chinelo", 5), wear(ana, nil, "Pastel"), wear(beto, "Chinelo", "Pastel") }
	local hurry = 0
	for _ = 1, 12 do if Arms.Wear(ana, "Chinelo", "Pastel") then hurry += 1 end end
	r.rate = hurry <= A.Rate
	-- o saco tomado de um ladrão rival conta; o troco da cadeia, não; e na lição nada sai nem conta
	local stolen, change = shop("Sorveteria"), shop("Sorveteria")
	stolen.Plain, stolen.Rival, change.Plain = true, "Fumaca", true
	local fromRival = (deliver(ana, stolen)).arm
	r.rival = { fromRival and fromRival.Id, fromRival and fromRival.Have, (deliver(ana, change)).arm == nil }
	eva.profile.Data.Tutorial = 4
	r.lesson = { (deliver(eva, shop("Pastelaria"))).arm == nil, next((eva.profile.Data.Arms or {}).Miss or {}) == nil }
	r.damage = { Config.Weapons.Chinelo.Damage, Rules.Def("Pastel").Damage == nil }
	r.logs = {}
	for _, row in logs do if row[2] == A.Event or row[2] == F.EventNew then table.insert(r.logs, row) end end

	-- 4) o funil: um passo por vez, na ordem, e só gente nova
	local nova = fake("Nova", { Tutorial = 0 })
	local played = { [nova] = 1, [ana] = 1e5 }
	Registry.Data.PlayTimeNow = function(p) return played[p] or 0 end
	nova.CharacterAdded = noop
	nova.Character, nova.Body = nil, nova.Character
	Registry.Analytics.Track(nova)
	Registry.Analytics.Follow(nova)
	r.entered = table.clone(steps)
	nova.Character = nova.Body
	Registry.Analytics.Track(nova)
	for lesson = 1, 6 do
		nova.profile.Data.Tutorial = lesson
		Registry.Analytics.Follow(nova)
		Registry.Analytics.Follow(nova)
	end
	nova.profile.Data.Stats.ShopsRobbed = { Pastelaria = true, Padaria = true }
	Registry.Analytics.Follow(nova)
	played[nova] = Config.Analytics.Funnel.Stay
	Registry.Analytics.Follow(nova)
	Registry.Analytics.Follow(ana) -- já jogava: fica de fora
	r.steps = steps
	r.json = pcall(function() return HttpService:JSONEncode({ ana.profile.Data, davi.profile.Data, nova.profile.Data }) end)
"""

TELAS = r"""
local ok, err = pcall(function()
	Locale.Set("pt")
	player:SetAttribute("LessMotion", true)
	local NAMES = { [11] = "Bia_Games", [12] = "Leo", [13] = "xX_Capivara_BR_2012", [14] = "Zeca" }
	_G.Tela.Players.GetPlayerByUserId = function(_, id) return if NAMES[id] then { UserId = id, DisplayName = NAMES[id] } else nil end
	local able, invites, looked = true, {}, 0
	_G.Tela.SocialService = {
		CanSendGameInviteAsync = function(_, who) looked += 1 task.wait(0.1) return able and who == player end,
		PromptGameInvite = function(_, who, options) table.insert(invites, { who == player, options.ClassName, options.PromptMessage }) end,
	}
	local stateSignal, eventSignal, asked, wears = signal(), signal(), {}, true
	_G.Tela.Remotes = { WaitForChild = function(_, name)
		return if name == "State" then { OnClientEvent = stateSignal } elseif name == "Event" then { OnClientEvent = eventSignal } else { FireServer = function() end, OnClientEvent = signal() }
	end }
	_G.Tela.Arms = { InvokeServer = function(_, weapon, id) table.insert(asked, weapon .. " " .. id) task.wait(0.1) return wears end }
	local Hud, Panel, Seat = require(Client.Hud), require(Client.FriendPanel), require(Client.FriendSeat)
	local hudGui = Instance.new("ScreenGui")
	hudGui.Name, hudGui.Parent = "AvenidaHud", playerGui
	player.CharacterAdded = signal()
	Hud.Mount(hudGui)
	local host = UIKit.create("Frame", { Name = "Toasts", Size = UDim2.fromOffset(400, 200), BackgroundTransparency = 1, Parent = hudGui })
	local gallery = 0
	local function snap(friends, over)
		local s = snapshot({ Friends = { Ids = friends } })
		for k, v in over or {} do s[k] = v end
		return s
	end
	local VIEWS = { pc = Vector2.new(1280, 720), celular = Vector2.new(750, 381), empe = Vector2.new(390, 844), iphone = Vector2.new(832, 440), tablet = Vector2.new(1180, 820), tv = Vector2.new(1920, 1080) }
	local function screen(name)
		view = VIEWS[name]
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc" and name ~= "tv"
	end
	-- 1) o lugar do lado do dinheiro
	screen("pc")
	Hud.Update(snap({}, { Tutorial = 3 }))
	Seat.Start({ Host = host, Order = function() return 1 end, State = snap({}, { Tutorial = 3 }), Gallery = function() gallery += 1 end })
	task.wait(0.5)
	local button = hudGui:FindFirstChild("Friend", true)
	local function look() return { button.Visible, button:FindFirstChildOfClass("TextLabel").Text, button.Icon.Visible, button:FindFirstChild("Photo") ~= nil } end
	r.lesson = button.Visible == false
	local function state(s) Hud.Update(s) stateSignal:Fire(s) task.wait(0.6) end
	state(snap({}))
	r.alone = look()
	state(snap({ 11 }))
	r.one = look()
	r.arrived = #toasts
	state(snap({ 11, 12, 13, 14 }))
	task.wait(1)
	r.four = look()
	r.greeted = #toasts
	state(snap({ 12 }))
	r.back = look()
	-- a chegada com os movimentos ligados: a foto voa, senta, e nada sobra
	player:SetAttribute("LessMotion", false)
	state(snap({}))
	local before = #toasts
	stateSignal:Fire(snap({ 13 }))
	local flew = false
	for _ = 1, 24 do task.wait(0.1) flew = flew or hudGui:FindFirstChild("FriendHello") ~= nil end
	r.flight = { flew, hudGui:FindFirstChild("FriendHello") == nil, #toasts - before }
	r.landed = look()
	player:SetAttribute("LessMotion", true)
	-- os biscoitos do amigo novo: o cartão no canto
	Seat.Gift({ cookies = 2, name = "Leo", host = true }) -- (o ClientMain entrega assim o que chega do servidor)
	task.wait(0.8)
	r.gift = host:FindFirstChildWhichIsA("GuiObject", true) ~= nil

	-- 2) a telinha, nos seis tamanhos e nas duas línguas
	local fits = {}
	local function inside(name) -- nada passa da folha, e todo texto cabe na caixa dele
		local page = find("Page")
		local low = page.AbsolutePosition
		local high = low + page.AbsoluteSize
		for _, d in page:GetDescendants() do
			if d:IsA("GuiObject") and d.Visible and d.Rotation == 0 and d.AbsoluteSize.X > 0 then
				local a, b = d.AbsolutePosition, d.AbsolutePosition + d.AbsoluteSize
				local up = d.Parent
				while up ~= page do -- o que um pai corta (a listra dentro da barra do bônus) não aparece: vale o pedaço que sobra
					if up:IsA("GuiObject") and up.ClipsDescendants then a, b = a:Max(up.AbsolutePosition), b:Min(up.AbsolutePosition + up.AbsoluteSize) end
					up = up.Parent
				end
				local seen = b.X > a.X and b.Y > a.Y
				if seen and (a.X < low.X - 24 or b.X > high.X + 24 or a.Y < low.Y - 24 or b.Y > high.Y + 24) then table.insert(fits, name .. " " .. d.Name) end
			end
		end
	end
	for _, case in { { "pc", {} }, { "celular", { 11 } }, { "empe", { 11, 12 } }, { "iphone", { 11, 12, 13 } }, { "tablet", {} }, { "tv", { 13 } }, { "celular", {} }, { "empe", {} } } do
		for _, lang in { "pt", "en" } do
			screen(case[1])
			Locale.Set(lang)
			Panel.Update(case[2], true)
			Panel.Open()
			task.wait(0.35)
			local name = "amigos_" .. case[1] .. "_" .. #case[2] .. "_" .. lang
			inside(name)
			shot(name)
			PanelKit.CloseCurrent()
			settle()
		end
	end
	r.outside = table.concat(fits, " | ")
	-- 3) chamar: dois toques, um convite; e quem não pode convidar recebe o aviso
	Locale.Set("pt")
	screen("pc")
	Panel.Update({}, true)
	press[button]()
	task.wait(0.3)
	r.opened = find("Primary") ~= nil
	press[find("Primary")]() press[find("Primary")]()
	task.wait(0.4)
	r.invite = invites
	r.length = utf8.len(invites[1] and invites[1][3] or "")
	able = false
	before = #toasts
	press[find("Primary")]()
	task.wait(0.4)
	r.cannot = { #invites, #toasts - before }
	able = true
	PanelKit.CloseCurrent() settle()

	-- 4) os visuais raros no ferro-velho
	local arms = { Own = { Pastel = true, Cabra = true }, On = { Chinelo = "Pastel", PeDeCabra = "Cabra" }, Miss = { Brasa = 11, Picole = 4 } }
	local rich = snapshot({ Wallet = 128400, Weapons = { Soco = 1, Chinelo = 2, TacoMadeira = 1, PeDeCabra = 1, TacoAluminio = 1 }, Arms = arms })
	for _, case in { { "pc", "Chinelo", 0 }, { "pc", "Chinelo", 2 }, { "celular", "TacoMadeira", 1 }, { "empe", "PeDeCabra", 0 }, { "empe", "TacoAluminio", 2 }, { "iphone", "Pistola", 1 }, { "tv", "Estilingue", 1 } } do
		for _, lang in { "pt", "en" } do
			screen(case[1])
			Locale.Set(lang)
			JunkShop.Open(rich)
			tap(case[2])
			if case[3] > 0 then tap("Look" .. case[3]) end
			task.wait(0.35)
			shot("raras_" .. case[1] .. "_" .. case[2] .. case[3] .. "_" .. lang)
			JunkShop.Close()
			settle()
		end
	end
	Locale.Set("pt")
	screen("pc")
	JunkShop.Open(rich)
	tap("Chinelo") task.wait(0.2)
	r.worn = { find("Card").Title.Text, find("Look0") ~= nil, find("Look1") ~= nil, find("Look2") ~= nil, find("Look3") == nil, find("Weapon") ~= nil }
	table.clear(asked)
	tap("Look0") task.wait(0.3)
	r.usual = { asked[1], find("Card").Title.Text }
	tap("Look1") tap("Look1") task.wait(0.4)
	r.again = { #asked, asked[2], find("Card").Title.Text }
	tap("Look2") task.wait(0.2)
	r.missing = { #asked, find("Card").Title.Text, find("Primary"):FindFirstChildOfClass("TextLabel").Text }
	wears = false
	tap("Look1") tap("Look0") task.wait(0.4)
	r.refused = { #asked, find("Card").Title.Text, #toasts > before }
	wears = true
	tap("Estilingue") task.wait(0.2)
	r.other = { find("Look1") ~= nil, find("Look2") == nil }
	tap("Tab2") task.wait(0.3)
	r.noLooks = find("Look0") == nil
	JunkShop.Close() settle()

	-- 5) o cartão da entrega: a barra do que falta, a que saiu, e o amigo que rendeu mais
	local UI, T = UIKit, Config.UI.Toast
	local some = { Decoders = { Comum = 1 }, Pistons = { Ferro = 2 }, Parts = 3, Blueprints = {} }
	local cards = 0
	for _, case in {
		{ "pc_falta", "pt", { amount = 72, base = 60, drops = some, friends = { 11, 12 }, arm = { Id = "Pastel", Won = false, Have = 4, Need = 15 } } },
		{ "celular_saiu", "en", { amount = 1500, base = 1500, drops = some, arm = { Id = "Brasa", Won = true, Have = 9, Need = 30 } } },
		{ "empe_rival", "pt", { amount = 750, base = 750, drops = {}, rival = "Fumaca", friends = { 13 }, arm = { Id = "Cabra", Won = false, Have = 22, Need = 60 } } },
		{ "celular_torto", "pt", { amount = 750, drops = {}, friends = "x", arm = 5 } },
	} do
		screen(string.match(case[1], "^%a+"))
		Locale.Set(case[2])
		local column = UI.create("Frame", { Name = "Toasts" .. case[1], AnchorPoint = Vector2.new(0.5, 0), BackgroundTransparency = 1, Position = UDim2.new(0.5, 0, 0, UI.TOP_INSET + T.Margin), Size = UDim2.fromOffset(700, 400), Parent = panels },
			{ UI.create("UIListLayout", { Padding = UDim.new(0, T.Gap), SortOrder = Enum.SortOrder.LayoutOrder, HorizontalAlignment = Enum.HorizontalAlignment.Center }) })
		UI.autoScale(column)
		task.spawn(Card.Show, column, 1, case[3], PanelKit.Full)
		task.wait(1.4)
		if column:FindFirstChildWhichIsA("GuiObject") then cards += 1 end
		shot("cartao_" .. case[1])
		column:Destroy()
		task.wait(0.1)
	end
	r.cards = cards
	Locale.Set("pt")
	r.stuck = 0
	for _, c in panels:GetChildren() do if c:IsA("GuiObject") then r.stuck += 1 end end
	hudGui:Destroy()
end)
if not ok then r.err = tostring(err) end
playerGui:Destroy() Client:Destroy()
return answer_(out)
"""


def client_source(name, usual=screens_check.client_source):
    text = usual(name)
    if name in ("FriendPanel", "FriendSeat"):
        text = text.replace('game:GetService("SocialService")', "(setmetatable({}, { __index = function(_, k) return _G.Tela.SocialService[k] end }) :: any)")  # o cartão a carrega antes do dublê
    if name == "FriendSeat":
        text = screens_check.swap(text, 'local remotes = ReplicatedStorage:WaitForChild("Remotes")', "local remotes = _G.Tela.Remotes :: any", name)
    if name == "JunkShop":  # quem veste é o servidor: aqui, o do teste
        text = screens_check.swap(text, '(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Arms", 10) :: any)', "(_G.Tela.Arms :: any)", name)
    return text


def build_telas():
    screens_check.client_source = client_source
    screens_check.MODULES = screens_check.with_needs(("PanelKit", "JunkShop", "DeliveryCard", "FriendPanel", "FriendSeat"))
    return screens_check.build_script(TELAS)


def judge(result):
    lines = []

    def row(ok, text):
        lines.append((bool(ok), text))

    return result["r"].get, row, lines


def check_servidor(result):
    get, row, lines = judge(result)
    row(all(i["ok"] for i in result["inits"]), f"os sistemas ligam ({[i for i in result['inits'] if not i['ok']] or len(result['inits'])})")
    row(not get("err"), f"a conferência roda até o fim {get('err') or ''}")
    engine = get("engine") or {}
    row(engine.get("friends") == "userId" and engine.get("join") == "", f"o motor tem a amizade e o convite de quem chegou ({engine})")
    row(engine.get("can") == "player recipientId" and engine.get("invite") == "player experienceInviteOptions", "e o convite do Roblox, com os argumentos que a tela manda")
    row(engine.get("funnel") == "player step stepName customFields", "e o passo do funil")
    row(get("remote") == "RemoteFunction", f"o pedido do visual existe ({get('remote')})")
    pair = get("pair") or [0] * 4
    row(get("alone") == [] and pair[0] == [pair[3]] and pair[1] == [pair[2]], f"os dois amigos sabem um do outro ({get('alone')}, {pair})")
    row(get("bonus") == [100, 110, 100, 110, 1], f"com o amigo aqui, a loja rende 10% a mais, e o cartão sabe por quê ({get('bonus')})")
    row(get("stranger") == [[], 100, 1], f"quem não é amigo não muda nada ({get('stranger')})")
    row(get("raid") == [100, True], f"do cofre de outro jogador, sem bônus ({get('raid')})")
    row(get("asked") == 3, f"uma pergunta ao Roblox por par ({get('asked')})")
    row(get("left") == [[], 100], f"o amigo saiu, o bônus sai com ele ({get('left')})")
    row(get("came") == [True, 0, 0] and get("early") == [0, 0, 0], f"veio pelo convite: fica anotado, e nada sai antes da lição ({get('came')}, {get('early')})")
    row(get("grew") == [2, 2, 1, 1], f"terminou a lição: dois biscoitos para cada um ({get('grew')})")
    row(get("told") == [2, "Ana", False, 2, "Davi", True], f"cada um recebe o seu aviso ({get('told')})")
    row(get("once") == [2, 2, 1, 1], f"voltou, esperou: nada de novo ({get('once')})")
    row(get("old") == [0, 2, 0], f"quem já jogava não conta como novo ({get('old')})")
    row((get("usual") or [])[:2] == ["", False], f"o chinelo de sempre na mochila ({get('usual')})")
    row(get("tries") == [["Pastel", False, 1, 15], ["Pastel", False, 2, 15], False, ["Pastel", False, 14, 15], ["Pastel", True, 15, 15]] or
        get("tries") == [["Pastel", False, 1, 15], ["Pastel", False, 2, 15], ["Pastel", False, 14, 15], ["Pastel", True, 15, 15], False], f"a conta anda e na 15ª é certeza ({get('tries')})")
    worn = get("wearing") or ["", False, 0]
    row(worn[0] == "Pastel" and worn[2] > 0 and get("save") == [True, "Pastel", True], f"a ferramenta troca na hora e o save guarda ({worn}, {get('save')})")
    row(get("over") is True and get("screen") == [True, "Pastel"], f"o que já é dela não sai de novo, e a tela sabe ({get('over')}, {get('screen')})")
    off, on = get("off") or [0, [0]], get("on") or [0, [0]]
    row(off[0] is True and off[1][:2] == ["", True] and on[0] is True and on[1][:2] == ["Pastel", True], f"troca com ela na mão, e a nova fica na mão ({off}, {on})")
    row(get("wrong") == [False] * 5 and get("rate") is True, f"pedido torto ou apressado não vale ({get('wrong')}, {get('rate')})")
    row(get("rival") == ["Picole", 1, True], f"o saco do ladrão rival conta; o troco da cadeia, não ({get('rival')})")
    row(get("lesson") == [True, True], f"na lição nada sai nem conta ({get('lesson')})")
    row(get("damage") == [8, True], f"a força é a de sempre ({get('damage')})")
    row(["Ana", "arma_rara", 15, "Pastel"] in (get("logs") or []) and any(q[:3] == ["Davi", "amigo_novo", 1] for q in get("logs") or []), f"os dois registros ({get('logs')})")
    steps = get("steps") or []
    row(get("entered") == [["Nova", 1, "1 Entrou no jogo"]], f"entrou e ainda está na abertura: só o primeiro passo ({get('entered')})")
    row([s[1] for s in steps] == list(range(1, 10)) and {s[0] for s in steps} == {"Nova"}, f"os nove passos, um de cada vez, só da pessoa nova ({[s[1] for s in steps]})")
    row(get("json") is True, "o save cabe em JSON")
    errors = [q["text"][:240] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(Friends|RareArms|Analytics|Carry|Combat|Economy|Plots|Bonus)\]", q["text"])]
    row(not errors, f"nenhum erro na Saída {errors[:4] if errors else ''}")
    return lines


def check_telas(result):
    get, row, lines = judge(result)
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    row(get("lesson") is True and get("alone") == [True, "CHAMAR", True, False], f"some na lição; sozinho, os dois ladrõezinhos e CHAMAR ({get('alone')})")
    row(get("one") == [True, "+10%", False, True] and get("arrived") == 1, f"chegou um amigo: a foto dele, +10% e um aviso ({get('one')}, {get('arrived')})")
    row(get("four") == [True, "+30%", False, True] and get("greeted") == 4, f"com quatro, o bônus para em 30% ({get('four')}, {get('greeted')})")
    row(get("back") == [True, "+10%", False, True], f"saíram três, volta a +10% ({get('back')})")
    row(get("flight") == [True, True, 1] and get("landed") == [True, "+10%", False, True], f"a foto entra voando, senta e nada sobra ({get('flight')}, {get('landed')})")
    row(get("gift") is True, "os biscoitos do amigo novo viram um cartão")
    row(get("outside") == "", f"na telinha nada passa da folha ({get('outside')})")
    invite = get("invite") or []
    row(get("opened") is True and len(invite) == 1 and invite[0][:2] == [True, "ExperienceInviteOptions"] and 0 < (get("length") or 0) <= 50,
        f"tocou no lugar, abriu; dois toques no botão, um convite, com o texto que cabe na janela do Roblox ({invite}, {get('length')})")
    row(get("cannot") == [1, 1], f"quem não pode convidar recebe o aviso ({get('cannot')})")
    worn = get("worn") or [""]
    row(worn[1:] == [True] * 5, f"o chinelo tem a cara de sempre e dois visuais, com o 3D de quem ele usa ({worn})")
    usual, again, missing, refused = get("usual") or [0, 0], get("again") or [0, 0, 0], get("missing") or [0, 0, 0], get("refused") or [0, 0, 0]
    row(usual[0] == "Chinelo " and usual[1] != worn[0], f"tocou na de sempre: um pedido, e o nome muda ({usual})")
    row(again == [2, "Chinelo Pastel", worn[0]], f"dois toques na rara: um pedido, e ela volta ({again})")
    row(missing[0] == 2 and missing[1] not in (usual[1], worn[0]) and missing[2], f"a que falta só aparece, sem pedido ({missing})")
    row(refused == [3, worn[0], True], f"recusado: avisa e fica como estava ({refused})")
    row(get("other") == [True, True] and get("noLooks") is True, f"cada arma com os seus, e nas outras abas nenhum ({get('other')}, {get('noLooks')})")
    row(get("cards") == 4, f"os quatro cartões da entrega montam, até com aviso torto ({get('cards')})")
    row(get("stuck") == 0, f"nada fica na tela ({get('stuck')})")
    shots = result.get("shots") or {}
    sliced, tight = screens_check.skin_fit(shots)
    row(len(shots) == 34 and sliced > 100 and not tight, f"as bordas do kit cabem em tudo ({len(shots)} telas, {sliced} imagens; apertadas: {tight[:6]})")
    errors = [q["text"][:200] for q in result["logs"] if q["kind"] == "MessageError" or re.search(r"\[(FriendSeat|FriendPanel|JunkShop|PanelKit|Hud|DeliveryCard|Models)\]", q["text"])]
    row(not errors, f"o Output fica sem erro nem aviso {errors[:4]}")
    return lines


def main():
    parts = {"servidor": (build_servidor, check_servidor), "telas": (build_telas, check_telas)}
    chosen = [n for n in parts if "--" + n in sys.argv] or list(parts)
    scripts = {n: parts[n][0]() for n in chosen}
    if "--script" in sys.argv:
        print("\n".join(scripts.values()))
        return 0
    with ThreadPoolExecutor(len(chosen)) as pool:
        results = dict(zip(chosen, pool.map(lambda n: game_check.run_one(f"dos amigos ({n})", scripts[n], "180s"), chosen)))
    if "--dump" in sys.argv and results.get("telas"):
        with open(sys.argv[sys.argv.index("--dump") + 1], "w", encoding="utf-8") as f:
            json.dump(results["telas"], f, ensure_ascii=False)
    total = bad = 0
    for name in chosen:
        print("--", name)
        for ok, text in parts[name][1](results[name]) if results[name] else [(False, "o Roblox não respondeu")]:
            print("ok     " + text if ok else "FALHOU " + text)
            total, bad = total + 1, bad + (not ok)
    print(f"\n{total - bad} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
