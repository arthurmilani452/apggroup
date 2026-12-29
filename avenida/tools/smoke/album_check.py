#!/usr/bin/env python3
"""
Confere o álbum de figurinhas num servidor do Roblox de verdade (Open Cloud, Luau Execution), em três corridas.

    python3 avenida/tools/smoke/album_check.py                  # as três
    python3 avenida/tools/smoke/album_check.py --servidor       # Carry, Economy, Trophies e Album de verdade: a entrega que cola, a página que fecha e o prêmio
    python3 avenida/tools/smoke/album_check.py --tela           # o álbum: a capa, as páginas, a rota e o PEGAR; e toda letra em toda página, em quatro telas
    python3 avenida/tools/smoke/album_check.py --cena           # AlbumFX: a figurinha colando no canto e a festa da página fechada
    python3 avenida/tools/smoke/album_check.py --dump <a.json>  # também grava a árvore das telas, para o estudo de composição
    python3 avenida/tools/smoke/album_check.py --script         # só escreve os scripts

O jogador é uma tabela e o Data é um gravador: nenhum DataStore é tocado. O tamanho de cada letra é a conta do TextScaled com a largura que o Roblox dá
para o texto (numa sessão sem jogador a tela não é desenhada). Não exercitado: o desenho no Roblox, o som, o dedo e um celular de verdade.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import estante_check  # noqa: E402
import game_check  # noqa: E402
import museum_check  # noqa: E402
import screens_check  # noqa: E402

GAME = ("Album", "Trophies", "Carry", "Economy")
SCREENS = ("ShelfPanel", "RouteGuide", "JunkShop", "DeliveryCard", "PanelKit")
LETTER = 12  # px: a menor letra que se lê num celular


def server_script():
    texts = dict(game_check.modules(game_check.GAME))
    seen, pending = set(), list(GAME) + ["Registry"]
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(game_check.game_requires(texts[name]))
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list([(n, t) for n, t in sorted(texts.items()) if n in seen]),
        game_check.default_data(), museum_check.HEAD, SERVER,
    ])


def client_source(name):
    text = screens_check.client_source(name)
    if name == "ShelfPanel":  # quem dá o prêmio é o servidor: aqui, um dublê
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Album", 20) :: any', "_G.Tela.Album :: any", name)
    if name == "AlbumFX":
        text = screens_check.swap(text, 'ReplicatedStorage:WaitForChild("Remotes")', "_G.Tela.Remotes", name)
        text = screens_check.swap(text, 'require(script.Parent:WaitForChild("SceneKit"))', "_G.Tela.SceneKit", name)
    return text


def screen_script(modules, body):
    """O script de tela do screens_check, com os meus dublês e só os módulos pedidos (e os que eles chamam)."""
    keep = screens_check.client_source, screens_check.MODULES
    screens_check.client_source = client_source_of(keep[0])
    try:
        screens_check.MODULES = screens_check.with_needs(modules)
        return screens_check.build_script(HELP + body)
    finally:
        screens_check.client_source, screens_check.MODULES = keep


def client_source_of(real):
    def source(name):
        now, screens_check.client_source = screens_check.client_source, real
        try:
            return client_source(name)
        finally:
            screens_check.client_source = now
    return source


SERVER = r"""
local ok, err = xpcall(function()
	local Config, Rules, Trophies = require(Shared.Config), require(Shared.AlbumRules), require(Shared.TrophyRules)
	local Registry = require(GameFolder.Registry)
	for name in table.clone(Config.Models) do Config.Models[name] = nil end
	local events, saves, asked, logs, states = {}, 0, {}, {}, 0
	local quiet = { FireClient = function() end, FireAllClients = function() end }
	Registry.Remotes = { Effect = quiet, Buy = {}, Album = {}, State = { FireClient = function() states += 1 end },
		Event = { FireClient = function(_, _, kind, data) if kind == "Delivered" then table.insert(events, data) end end, FireAllClients = function() end },
		NotifyPlayer = function() end, NotifyAll = function() end }
	Registry.Data = { Get = function(p) return p.profile end, Save = function() saves += 1 task.wait(0.05) end }
	Registry.RateLimit = { Allow = function(_, key, rate) table.insert(asked, key .. "=" .. tostring(rate)) return true end }
	Registry.Plots = { Of = function(p) return p.plot end, IsInside = function() return true end, IndexOf = function() return 1 end, Rebuild = function() end, SetSignAttributes = function() end, SkinShelf = function() end }
	Registry.Analytics = { Log = function(_, name, value) table.insert(logs, name .. "=" .. tostring(value)) end }
	for _, name in { "Economy", "Trophies", "Carry", "Album" } do
		local system = require(GameFolder[name])
		Registry[name] = system
		system.Init()
	end
	local Carry, Economy = Registry.Carry, Registry.Economy
	local take = Registry.Remotes.Album.OnServerInvoke

	local rig = Players:CreateHumanoidModelFromDescription(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	rig.Name, rig.Parent = "AlbumCheck", Workspace
	rig.HumanoidRootPart.Anchored = true
	local noop = { Connect = function() return { Disconnect = function() end } end }
	local count = 0
	local function person(over)
		count += 1
		local data = defaultData()
		for k, v in over or {} do data[k] = v end
		data.Stats.Delivered = 5 -- não é a primeira entrega da vida
		return { UserId = -7300 - count, Name = "P" .. count, DisplayName = "P" .. count, Parent = Players, CharacterRemoving = noop, Character = rig, plot = Instance.new("Model"),
			profile = { Data = data, CanSave = true, Final = false }, GetAttribute = function() return nil end, SetAttribute = function() end }
	end
	-- a entrega pelo caminho do jogo: o malote nas costas, dentro da base
	local function deliver(p, item, amount, shine, kind)
		local before = p.profile.Data.Wallet
		table.clear(events)
		local trophy = Trophies.Of(item)
		local ok2, why = Carry.Give(p, { Kind = kind or "loot", Amount = amount, ShopId = trophy.ShopId, Item = item, Rarity = trophy.Rarity, Shine = shine, Plain = true })
		if not ok2 then error("o Carry não deu o malote: " .. tostring(why)) end
		local t0 = os.clock()
		while Carry.IsCarrying(p) and os.clock() - t0 < 6 do task.wait(0.05) end
		return p.profile.Data.Wallet - before, events[1] and events[1].album, events[1]
	end
	local function short(news) return news and { news.shop, news.item, news.have, news.all, news.closed, news.golden, news.up, news.percent, news.prize or "", news.better, news.gold } end

	-- 1) a Padaria, figurinha por figurinha: a que fecha a página ainda paga o de antes
	local p = person()
	r.empty = Economy.Snapshot(p).Album
	local small = Rules.Page("Padaria")
	r.three = {}
	for i, trophy in small.Items do
		local paid, news = deliver(p, trophy.Item, 1000)
		r.three[i] = { paid, short(news) }
	end
	r.state = Economy.Snapshot(p).Album
	-- 2) dali em diante todo item de vitrine paga 1% a mais; a figurinha repetida não cola; o caixa não muda
	local paid, news, all = deliver(p, small.Items[1].Item, 1000)
	r.extra = { paid, news == nil, all.amount, all.base }
	local cash, sticker = deliver(p, small.Items[1].Item, 1000, nil, "shop")
	r.cash = { cash, sticker == nil }
	-- 3) o prêmio, uma vez na vida
	local data = p.profile.Data
	local had = data.Decoders.Comum
	table.clear(asked)
	states, saves = 0, 0
	r.take = { take(p, "Padaria") }
	task.wait(0.2)
	r.gave, r.saved, r.pushed, r.rate = data.Decoders.Comum - had, saves, states > 0, asked[1]
	r.took = Economy.Snapshot(p).Album
	r.again = { take(p, "Padaria") }
	r.open_ = { take(p, "Pastelaria") }
	r.wrong = { take(p, "LojaQueNaoExiste"), take(p, nil), take(p, {}) }
	r.still = data.Decoders.Comum - had
	-- 4) a de ouro por cima, e a página toda dourada: mais 1%
	local steps = {}
	for i, trophy in small.Items do steps[i] = short(select(2, deliver(p, trophy.Item, 1000, "Ouro"))) end
	r.gold = steps
	r.goldPay = (deliver(p, small.Items[1].Item, 1000))
	-- 5) quem já tinha a estante cheia antes do álbum: todas as páginas esperando, e o teto
	local full, golden = {}, {}
	for _, trophy in Trophies.List do full[trophy.Item], golden[trophy.Item] = 1, 2 end
	local old = person({ Trophies = { Items = full, Paid = {} } })
	old.profile.Data.Album = nil -- save de antes do álbum
	r.veteran = Economy.Snapshot(old).Album
	r.pages = #Rules.Pages
	local prizes = {}
	for _, page in Rules.Pages do
		local good, got = take(old, page.ShopId)
		prizes[page.Index] = if good then got.prize else "?"
	end
	r.prizes, r.after = prizes, Economy.Snapshot(old).Album.Wait
	local rich = person({ Trophies = { Items = golden, Paid = {} } })
	r.cap = { Economy.Snapshot(rich).Album.Percent, Config.Album.Cap, (deliver(rich, "Coxinha", 1000)) }
	-- 6) o save que não grava: nem figurinha, nem a mais, nem prêmio
	local ghost = person({ Trophies = { Items = table.clone(full), Paid = {} } })
	ghost.profile.CanSave = false
	r.ghost = { (deliver(ghost, "Coxinha", 1000)), (take(ghost, "Padaria")) }
	r.logs = logs
	rig:Destroy()
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return HttpService:JSONEncode(out)
"""

# as três prateleiras de exemplo, as ferramentas de ler a tela e a conta da letra
HELP = r"""
local Rules, Album = require(Shared.TrophyRules), require(Shared.AlbumRules)
local function items(fn) local t = {} for _, one in Rules.List do local v = fn(one) if v then t[one.Item] = v end end return Rules.Encode(t) end
local function text(name, inside) local o = (inside or panels):FindFirstChild(name, true) return o and (if o:IsA("TextLabel") then o.Text else (o:FindFirstChild("Text", true) or o:FindFirstChildWhichIsA("TextLabel", true)).Text) end
-- o tamanho, em px da tela, de um objeto e da letra dele: a escala de cada UIScale do caminho vezes a caixa, e a maior letra (até 100) que cabe nela
local function measureAll(top)
	local list = {}
	local function walk(o, w, h, scale)
		for _, c in o:GetChildren() do
			if c:IsA("GuiObject") and c.Visible then
				local own = c:FindFirstChildOfClass("UIScale")
				local k = scale * (if own then own.Scale else 1)
				local mul = if own then own.Scale else 1
				local cw, ch = w * c.Size.X.Scale * mul + c.Size.X.Offset * k, h * c.Size.Y.Scale * mul + c.Size.Y.Offset * k
				if c.SizeConstraint == Enum.SizeConstraint.RelativeYY then cw = h * c.Size.X.Scale * mul + c.Size.X.Offset * k end
				if c:IsA("TextLabel") and c.Text ~= "" and c.TextTransparency < 1 then
					local best, limit = 0, c:FindFirstChildOfClass("UITextSizeConstraint")
					local low, high = 1, math.min(100, if limit then limit.MaxTextSize else 100)
					while low <= high do
						local f = (low + high) // 2
						local fits = TextService:GetTextSize(c.ContentText, f, c.Font, Vector2.new(cw, 1e5)).Y <= ch + 0.5
						for word in string.gmatch(c.ContentText, "%S+") do fits = fits and TextService:GetTextSize(word, f, c.Font, Vector2.new(1e5, 1e5)).X <= cw + 0.5 end
						if fits then best, low = f, f + 1 else high = f - 1 end
					end
					table.insert(list, { c.Name, c.ContentText, if c.TextScaled then best else c.TextSize })
				end
				walk(c, cw, ch, k)
			end
		end
	end
	walk(top, view.X, view.Y, 1)
	return list
end
"""

TELA = r"""
local ok, err = xpcall(function()
	local Panel, Route, HeistBook = require(Client.ShelfPanel), require(Client.RouteGuide), require(Shared.HeistBook)
	local some = items(function(one) return if one.ShopId == "Quiosque" and one.Place % 2 == 1 then 1 elseif one.ShopId == "Padaria" then 1 elseif one.Zone == 1 and one.Index % 2 == 0 then 1 + one.Index % 3 else nil end)
	local full = items(function() return 2 end)
	Locale.Set("pt")
	-- as lojas: a rodada, e a vitrine do Quiosque com uma coisa de cada jeito
	local shops = Workspace:FindFirstChild("Shops") or Instance.new("Folder")
	shops.Name, shops.Parent = "Shops", Workspace
	shops:SetAttribute("RoundEndsAt", Workspace:GetServerTimeNow() + 193)
	local kiosk = shops:FindFirstChild("Quiosque") or Instance.new("Model")
	kiosk.Name, kiosk.Parent = "Quiosque", shops
	kiosk:SetAttribute("Stock", 2) kiosk:SetAttribute("Closed", false)
	local old = kiosk:FindFirstChild("LootItems")
	if old then old:Destroy() end
	local loot = Instance.new("Folder")
	loot.Name = "LootItems"
	local missing = {}
	for _, trophy in Album.Page("Quiosque").Items do
		local item = Instance.new("Model")
		item:SetAttribute("Item", trophy.Item)
		if Rules.Held(Rules.Decode(some), trophy.Item) == 0 then
			table.insert(missing, trophy.Item)
			if #missing > 1 then item:SetAttribute("Taken", true) end
		end
		item.Parent = loot
	end
	loot.Parent = kiosk

	-- 1) a capa: quantas páginas, quantas figurinhas, quanto rende, o prêmio que espera
	Panel.Open(snapshot({ Trophies = some, Album = { Took = {}, Wait = 1, Percent = 1 } }))
	settle()
	local tiles = 0
	for _, d in panels:GetDescendants() do if string.match(d.Name, "^Page%d+$") then tiles += 1 end end
	r.cover = { text("Pages"), text("Progress"), text("Bonus"), text("Call"), text("Where"), tiles, #Album.Pages }
	r.have = Rules.Count(Rules.Decode(some)) .. "/" .. #Rules.List
	-- 2) a página: as que tem, as que faltam, o que a vitrine tem agora
	tap("Page" .. Album.Page("Quiosque").Index)
	settle()
	local stage = find("Stage")
	local function cells() local n = { have = 0, miss = 0, now = 0 } for _, trophy in Rules.List do local c = find(trophy.Item) if c then if c:FindFirstChild("Back") then n.have += 1 else n.miss += 1 local tag = c:FindFirstChild("TitlePlate") if tag and tag.Visible then n.now += 1 end end end end return n end
	r.page = { find("ShopName").Text, text("Progress"), cells(), find("Foot").Title.Text, find("Foot").Text.Text }
	press[find(missing[2])]() -- a que já levaram
	r.back = find("Foot").Text.Text
	press[find(missing[1])]()
	r.now = find("Foot").Text.Text
	Panel.Update(snapshot({ Trophies = some, Album = { Took = {}, Wait = 1, Percent = 1 }, Wallet = 5 }))
	r.same = find("Stage") == stage
	-- 3) a rota: no tutorial não; depois marca, e o álbum sai da frente
	local anchors = Instance.new("Folder")
	anchors.Name, anchors.Parent = "Anchors", plot
	local spawn = Instance.new("Part")
	spawn.Name, spawn.Anchored, spawn.CFrame, spawn.Parent = "Spawn", true, CFrame.new(-160, 1, 0), anchors
	if Workspace.CurrentCamera then Workspace.CurrentCamera.CFrame = root.CFrame end
	Route.Start(function() end)
	Route.Update(snapshot({ Tutorial = 3 }))
	table.clear(toasts)
	tap("Primary")
	r.tutorial = { toasts[1], Route.Marked() == nil, Locale.T("PHONE_TUTORIAL") }
	Route.Update(snapshot({ Tutorial = 99 }))
	Route.Mark(nil)
	kiosk:SetAttribute("Closed", true) kiosk:SetAttribute("Stock", 0)
	table.clear(toasts)
	tap("Primary")
	r.shut = { #toasts, Route.Marked() == nil }
	kiosk:SetAttribute("Closed", false) kiosk:SetAttribute("Stock", 2)
	-- aberta, mas ela ainda corre pouco para roubar ali: diz quanto falta, e não traça. Treinou: traça
	table.clear(toasts)
	tap("Primary")
	r.slow = { toasts[1], Route.Marked() == nil, #toasts }
	Panel.Update(snapshot({ Trophies = some, Album = { Took = {}, Wait = 1, Percent = 1 }, Wallet = 5, Treadmill = { Tier = 1, Level = 80, Bar = 0 } }))
	tap("Primary")
	task.wait(0.5)
	r.route = { Route.Marked(), find("ShelfPanelScrim") == nil }
	Panel.Page(nil, "Quiosque")
	settle()
	r.going = { text("Primary"), Locale.T("PHONE_STOP") }
	tap("Primary")
	r.stopped = Route.Marked() == nil
	PanelKit.CloseCurrent()
	settle()
	-- 4) o PEGAR: um pedido, o aviso, e o botão sai quando o State chega
	local gives, reply = {}, function() return true, { prize = "Comum" } end
	_G.Tela.Album = { InvokeServer = function(_, shop) table.insert(gives, shop) task.wait(0.1) return reply() end }
	Panel.Page(snapshot({ Trophies = some, Album = { Took = {} } }), "Padaria")
	settle()
	local button = find("Primary")
	r.ready = { find("Goal").Title.Text, text("Primary") }
	table.clear(toasts)
	press[button]() press[button]()
	task.wait(0.4)
	r.took = { #gives, gives[1], #toasts, toasts[1] }
	Panel.Update(snapshot({ Trophies = some, Album = { Took = { Padaria = true } } }))
	r.gone = find("Primary") == nil or find("Primary").Parent.Name ~= "Goal"
	PanelKit.CloseCurrent()
	settle()
	-- save antigo, sem nada
	Panel.Open(snapshot())
	settle()
	r.old = { text("Pages"), text("Progress"), text("Bonus") }
	PanelKit.CloseCurrent()
	task.wait(3) -- o confete do prêmio cai e some
	r.left = {}
	for _, c in panels:GetChildren() do table.insert(r.left, c.Name) end
	-- 5) toda página, nas duas línguas e em quatro telas: a menor letra
	player:SetAttribute("LessMotion", true) -- tudo no tamanho final na hora
	player:SetAttribute("LessMotionManual", true)
	out.small, out.count, out.least = {}, 0, {}
	for name, v in { celular = { 812, 375 }, pequeno = { 667, 375 }, empe = { 390, 844 }, tablet = { 1024, 768 }, pc = { 1280, 720 } } do
		view = Vector2.new(v[1], v[2])
		for _, lang in { "pt", "en" } do
			Locale.Set(lang)
			for i = 0, #Album.Pages do
				for _, kind in { "falta", "cheia" } do
					local state = snapshot({ Trophies = if kind == "falta" then some else full, Album = { Took = {} } })
					if i == 0 then Panel.Open(state) else Panel.Page(state, Album.Pages[i].ShopId) end
					task.wait()
					local where = name .. " " .. lang .. " " .. (if i == 0 then "capa" else Album.Pages[i].ShopId) .. " " .. kind
					for _, one in measureAll(panels) do
						out.count += 1
						if not out.least[name] or one[3] < out.least[name][1] then out.least[name] = { one[3], where, one[1], one[2] } end
						if one[3] < LETTER then table.insert(out.small, { where, one[1], one[2], one[3] }) end
					end
					if lang == "pt" and (i == 0 or Album.Pages[i].ShopId == "Quiosque" or Album.Pages[i].ShopId == "Padaria") then shot(name .. "_" .. i .. "_" .. kind) end
					PanelKit.CloseCurrent()
					task.wait()
				end
			end
		end
	end
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return answer_(out)
"""

CENA = r"""
local ok, err = xpcall(function()
	local events = signal()
	_G.Tela.Remotes = { WaitForChild = function() return { OnClientEvent = events } end }
	local busy = false
	_G.Tela.SceneKit = { Busy = function() return busy end }
	local gives = {}
	_G.Tela.Album = { InvokeServer = function(_, shop) table.insert(gives, shop) task.wait(0.1) return true, { prize = "Comum" } end }
	local Fx, Panel = require(Client.AlbumFX), require(Client.ShelfPanel)
	local P, W = Config.UI.Album.Paste, Config.UI.Album.Party
	Locale.Set("pt")
	local host = Instance.new("Frame")
	host.Name, host.Position, host.Size, host.BackgroundTransparency = "Toasts", UDim2.fromOffset(0, 96), UDim2.new(1, 0, 1, -96), 1
	local screen = Instance.new("ScreenGui")
	screen.Name, screen.Parent = "Avisos", playerGui
	host.Parent = screen
	Instance.new("UIListLayout").Parent = host
	local n = 0
	Fx.Start({ Host = host, Order = function() n += 1 return n end })
	r.heard = events:Count()
	local function sheet() return playerGui:FindFirstChild("AvenidaAlbum") end
	local function party() return host:FindFirstChild("AlbumCall") end
	local function news(over) local t = { shop = "Quiosque", item = Album.Page("Quiosque").Items[1].Item, finish = 1, better = false, have = 4, all = 5, gold = 0, total = 24, of = 41, percent = 3, up = 0, closed = false, golden = false } for k, v in over or {} do t[k] = v end return { amount = 100, album = t } end
	local function photo(name) out.shots[name] = { w = view.X, h = view.Y, lang = Locale.Language(), tree = round(dump(playerGui)) } end
	-- 1) a figurinha: entra, cola, conta, sai, no tempo pedido
	view = Vector2.new(812, 375)
	local t0 = os.clock()
	events:Fire("Delivered", news())
	while not sheet() and os.clock() - t0 < 3 do task.wait() end
	local came = os.clock()
	r.first = text("Progress", sheet())
	while sheet() and text("Progress", sheet()) == r.first and os.clock() - came < 3 do task.wait() end
	r.stuck = { os.clock() - came, sheet() and text("Progress", sheet()) }
	task.wait(P.Time - (os.clock() - came) + 0.15)
	local book = sheet().Book
	r.where = { book.Position.X.Offset, book.Position.Y.Offset, P.W * UIKit.currentScale(), P.H * UIKit.currentScale() }
	r.card = sheet():FindFirstChild(news().album.item, true) ~= nil
	r.letters = measureAll(sheet())
	photo("celular_figurinha")
	while sheet() and os.clock() - came < 6 do task.wait() end
	r.time = { os.clock() - came, P.Time + P.Hold + P.Out }
	-- 2) uma fuga: some; e espera
	events:Fire("Delivered", news())
	task.wait(P.Wait + 0.3)
	local there = sheet() ~= nil
	busy = true
	task.wait(0.4)
	r.busy = there and sheet() == nil
	events:Fire("Delivered", news())
	task.wait(P.Wait + 0.4)
	r.waits = sheet() == nil
	busy = false
	task.wait(0.4)
	r.comes = sheet() ~= nil
	while sheet() do task.wait() end
	-- 3) a página fechou: a festa na vez dela, o PEGAR uma vez, e ela sai
	local all = items(function(one) return if one.ShopId == "Padaria" then 1 else nil end)
	Panel.Update(snapshot({ Trophies = all, Album = { Took = {} } }))
	local other = Instance.new("Frame") -- o cartão da entrega ainda na coluna
	other.Name, other.Parent = "Delivery", host
	local last = Album.Page("Padaria").Items[3].Item
	local close = news({ shop = "Padaria", item = last, have = 3, all = 3, closed = true, up = 1, percent = 4, prize = "Comum" })
	events:Fire("Delivered", close)
	task.wait(P.Wait + P.Time + 0.1)
	r.done = sheet() and find and (sheet():FindFirstChild("ShopName", true)).Text
	photo("celular_fechou")
	task.wait(1)
	r.turn = party() == nil
	other:Destroy()
	task.wait(1.2)
	local card = party()
	r.party = card and { card:FindFirstChild("Title", true).Text, card:FindFirstChild("Percent", true).Text, card:FindFirstChild(last, true) ~= nil }
	r.partyLetters = card and measureAll(host)
	photo("celular_festa")
	local button = card:FindFirstChild("Primary", true)
	press[button]() press[button]()
	task.wait(1.6)
	r.take = { #gives, gives[1], party() == nil }
	-- 4) menos movimento: já colada, parada
	player:SetAttribute("LessMotion", true)
	Fx.Paste(news().album)
	r.calm = { text("Progress", sheet()), sheet():FindFirstChild("Flash", true) == nil, sheet().Book.Position.X.Offset }
	task.wait(P.Time + P.Hold + 0.3)
	r.gone = sheet() == nil
	player:SetAttribute("LessMotion", false)
	-- 5) as outras telas: inteira, e a dourada
	r.fit = {}
	for name, v in { pequeno = { 667, 375 }, empe = { 390, 844 }, tablet = { 1024, 768 }, pc = { 1280, 720 } } do
		view = Vector2.new(v[1], v[2])
		_G.Tela.UserInputService.TouchEnabled = name ~= "pc"
		Fx.Paste(news({ shop = "Padaria", item = last, finish = 2, better = true, gold = 3, have = 3, all = 3, golden = true }).album)
		task.wait(P.Time + 0.25)
		local b, k = sheet().Book, UIKit.currentScale()
		r.fit[name] = { b.Position.X.Offset - P.W * k, b.Position.Y.Offset, b.Position.X.Offset, b.Position.Y.Offset + P.H * k, v[1], v[2] }
		photo(name .. "_dourada")
	end
	_G.Tela.UserInputService.TouchEnabled = true
end, function(e) return debug.traceback(tostring(e), 2) end)
r.err = if ok then nil else tostring(err)
task.wait(0.2)
return answer_(out)
"""


def check_server(result):
    lines, bad, row = estante_check.rows("servidor")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    row(get("empty") == {"Took": [], "Wait": 0, "Percent": 0}, f"quem começa: álbum vazio no State ({get('empty')})")
    three = get("three") or []
    row([x[0] for x in three] == [1000, 1000, 1000], f"as três da Padaria pagam o valor delas, a que fecha a página também ({[x[0] for x in three]})")
    news = [x[1] or [] for x in three]
    row([n[2:4] for n in news] == [[1, 3], [2, 3], [3, 3]] and [n[4] for n in news] == [False, False, True] and news[-1][5:9] == [False, 1, 1, "Comum"], f"o recado da tela: 1/3, 2/3, 3/3 e a página fechada, com o prêmio ({news})")
    row(get("state") == {"Took": [], "Wait": 1, "Percent": 1}, f"o State: um prêmio esperando e 1% ({get('state')})")
    row(get("extra") == [1010, True, 1010, 1000], f"dali em diante um item de $1.000 paga $1.010; a figurinha repetida não cola ({get('extra')})")
    row(get("cash") == [1000, True], f"o caixa da loja não muda ({get('cash')})")
    row(get("take") == [True, {"prize": "Comum"}] and get("gave") == 1 and get("saved") == 1 and get("pushed") is True and get("rate") == "Album=3", f"o PEGAR dá um decodificador, grava na hora e manda o State ({get('take')}, {get('saved')} gravação, taxa {get('rate')})")
    row(get("took") == {"Took": {"Padaria": True}, "Wait": 0, "Percent": 1}, f"marcado ({get('took')})")
    row(get("again") == [False, "ALBUM_TOOK"] and get("open_") == [False, "ALBUM_NOT_FULL"] and get("still") == 1, f"a segunda vez não dá; página aberta não dá ({get('again')}, {get('open_')})")
    row(not any(x for x in get("wrong") or [True]), f"pedido torto não dá nada ({get('wrong')})")
    gold = get("gold") or []
    row([g[9] for g in gold] == [True] * 3 and [g[10] for g in gold] == [1, 2, 3] and [g[5] for g in gold] == [False, False, True] and gold[-1][6:8] == [1, 2] and get("goldPay") == 1020,
        f"dourada por cima da comum; toda dourada rende mais 1% ({gold}, ${get('goldPay')})")
    pages = get("pages") or 0
    old = get("veteran") or {}
    row(pages >= 10 and old.get("Wait") == pages and old.get("Took") == [] and len(get("prizes") or []) == pages and "?" not in get("prizes") and get("after") == 0,
        f"save de antes do álbum: as {pages} páginas esperando o prêmio, todas dadas ({get('prizes')})")
    cap = get("cap") or [0, 1, 0]
    row(cap[0] == cap[1] and cap[2] == 1000 + 10 * cap[1], f"tudo dourado: para no teto de {cap[1]}% ({cap})")
    row(get("ghost") == [1000, False], f"save que não grava: sem a mais e sem prêmio ({get('ghost')})")
    sent = [x for x in get("logs") or [] if x.startswith("album_")]
    row(sent[:2] == ["album_pagina=1", "album_premio=2"], f"a página fechada e o prêmio vão para a análise ({sent[:4]})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_screen(result):
    lines, bad, row = estante_check.rows("tela")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo monta sem erro {get('err') or ''}")
    cover = get("cover") or [""] * 7
    row(cover[0] == f"1 DE {cover[6]} PÁGINAS" and cover[1] == get("have") and cover[2] == "+1%" and cover[3] == "PEGAR" and cover[4] == "Padaria" and cover[5] == cover[6], f"a capa: páginas, figurinhas, o que rende e o prêmio que espera ({cover})")
    page = get("page") or ["", "", {}, "", ""]
    row(page[0] == "QUIOSQUE" and page[1] == f"{page[2].get('have')}/{page[2].get('have', 0) + page[2].get('miss', 0)}" and page[2].get("now") == 1, f"a página: as que tem, as sombras e o TEM AGORA na que está na vitrine ({page})")
    row(bool(get("back")) and get("back") != get("now") and page[4] == get("now"), f"tocar numa sombra diz dela: '{get('back')}' e '{get('now')}'")
    row(get("same") is True, "State igual não refaz a tela")
    t = get("tutorial") or ["", False, "?"]
    row(t[1] is True and bool(t[0]), f"no tutorial não traça rota ({t})")
    row(get("shut") == [1, True], f"loja fechada: avisa e não traça ({get('shut')})")
    slow = get("slow") or ["", False, 0]
    row("90 km/h" in str(slow[0]) and slow[1] is True and slow[2] == 1, f"quem corre pouco para aquela loja: diz quanto falta, e não traça ({slow})")
    row(get("route") == ["Quiosque", True] and (get("going") or [0, 1])[0] == (get("going") or [0, 1])[1] and get("stopped") is True, f"traça a rota, o álbum sai da frente, e o botão vira o de parar ({get('route')}, {get('going')})")
    row(get("ready") == ["PÁGINA FECHADA!", "PEGAR"] and (get("took") or [0])[:3] == [1, "Padaria", 1] and get("gone") is True, f"o PEGAR pede uma vez, avisa e some com o State novo ({get('took')})")
    old = get("old") or ["", "", ""]
    row(old[0].startswith("0 DE ") and old[1].startswith("0/") and "25%" in old[2], f"save antigo abre vazio ({old})")
    row(get("left") == [], f"nada sobra na tela ({get('left')})")
    least = result.get("least") or {}
    for name, one in sorted(least.items()):
        row(one[0] >= LETTER or name in ("tablet", "pc"), f"{name}: a menor letra tem {one[0]} px ({one[1]}: {one[2]} '{one[3]}')")
    pieces, tight = screens_check.skin_fit(result.get("shots") or {})
    row(pieces > 60 and not tight, f"as peças do kit cabem em tudo ({pieces} peças; apertadas: {tight[:6]})")
    row((result.get("count") or 0) > 1000 and not result.get("small"), f"{result.get('count')} textos medidos, nenhum abaixo de {LETTER} px {sorted({(x[1], x[2], x[3]) for x in result.get('small') or []}, key=lambda x: x[2])[:12]}")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def check_scene(result):
    lines, bad, row = estante_check.rows("cena")
    r = result["r"]
    get = r.get
    row(not get("err"), f"tudo roda sem erro {get('err') or ''}")
    stuck, time = get("stuck") or [9, ""], get("time") or [9, 0]
    row(get("heard") == 1 and get("first") == "3/5" and stuck[1] == "4/5" and stuck[0] <= 0.65 and get("card") is True, f"a figurinha cola em {stuck[0]:.2f} s e a conta sobe ({get('first')} para {stuck[1]})")
    row(abs(time[0] - time[1]) < 0.5, f"a folha sai sozinha em {time[0]:.1f} s")
    x, y, w, h = get("where") or [0, 0, 0, 0]
    row(w > 0 and x - w >= 0 and x <= 812 and y >= 0 and y + h <= 89, f"no celular ela cabe em cima do ATACAR ({x - w:.0f} a {x:.0f}, {y:.0f} a {y + h:.0f})")
    row(get("busy") is True and get("waits") is True and get("comes") is True, "com fuga ou cena ela some, e a próxima espera acabar")
    row(get("done") == "FECHOU!", f"a que fecha a página diz isso ({get('done')})")
    row(get("turn") is True and get("party") == ["PÁGINA FECHADA!", "+1%", True], f"a festa espera o cartão da entrega sair ({get('party')})")
    row(get("take") == [1, "Padaria", True], f"o PEGAR da festa pede uma vez e ela sai ({get('take')})")
    calm = get("calm") or ["", False, 0]
    row(calm[0] == "4/5" and calm[1] is True and get("gone") is True, f"menos movimento: já colada, sem clarão ({calm})")
    fit = get("fit") or {}
    row(len(fit) == 4 and all(a >= 0 and b >= 0 and c <= e and d <= f for a, b, c, d, e, f in fit.values()), f"inteira nas outras telas ({ {k: [round(x) for x in v[:4]] for k, v in fit.items()} })")
    letters = (get("letters") or []) + (get("partyLetters") or [])
    row(len(letters) > 5 and min(x[2] for x in letters) >= LETTER, f"nenhuma letra abaixo de {LETTER} px no celular (a menor: {min(letters, key=lambda x: x[2]) if letters else '?'})")
    row(not result["logs"], f"o Output fica sem erro nem aviso {result['logs'][:3]}")
    return lines, bad[0]


def main():
    letter = f"local LETTER = {LETTER}\n"
    return estante_check.run([
        ("do servidor", server_script, check_server, "--servidor"),
        ("da tela", lambda: screen_script(SCREENS, letter + TELA), check_screen, "--tela"),
        ("da cena", lambda: screen_script(SCREENS + ("AlbumFX",), letter + CENA), check_scene, "--cena"),
    ])


if __name__ == "__main__":
    sys.exit(main())
