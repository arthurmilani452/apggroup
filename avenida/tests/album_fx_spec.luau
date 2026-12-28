--[[
	A figurinha colando e a festa da página fechada (StarterPlayerScripts/AlbumFX de verdade, em tools/preview/telas): o que aparece a cada entrega, onde,
	por quanto tempo, a vez de cada uma e o PEGAR. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Vector2 = roblox.Vector2
	local PASTE, PARTY = nil, nil

	local function new(size: { any }?): any
		local w = Telas(t.readFile, { lang = "pt", motion = true, pictures = { "mi_estrela", "mi_decod_comum", "mi_decod_epico", "kit_raios" } })
		local view = size or { 812, 375, true }
		w.view = Vector2.new(view[1], view[2])
		w.busy, w.free, w.confetti = false, true, 0
		local HudLayout, Config = w.shared("HudLayout"), w.shared("Config")
		PASTE, PARTY = Config.UI.Album.Paste, Config.UI.Album.Party
		local S = Config.UI.Scale
		w.scale = math.clamp(math.min(view[1] / S.RefW, view[2] / S.RefH), S.Min, S.Max)
		w.screen = { W = view[1], H = view[2], Touch = view[3], Scale = w.scale, Inset = Config.UI.TopInset, Menu = 4, Small = 3, Dock = HudLayout.Slot(view[3], w.scale), DockW = 0 }
		w.fakes.Hud = { Screen = function() return w.screen end }
		w.fakes.Juice = { Confetti = function() w.confetti += 1 end }
		w.fakes.SceneKit = { Busy = function() return w.busy end }
		w.fakes.ScreenTurn = { Free = function(host) return w.free and host:FindFirstChild("AlbumCall") == nil end }
		w.fakes.RouteGuide = { Playing = function() return true end, Marked = function() return nil end, StateOf = function() return "open", 0 end }
		w.Rules, w.Album, w.Shelf = w.shared("TrophyRules"), w.shared("AlbumRules"), w.client("ShelfPanel")
		w.Fx = w.client("AlbumFX")
		w.host = w.make("Frame", w.make("ScreenGui", w.gui))
		local n = 0
		w.Fx.Start({ Host = w.host, Order = function()
			n += 1
			return n
		end })
		w.answer = function() return true, { prize = "Comum" } end
		return w
	end
	-- o recado do servidor (Game/Album.OnDelivered)
	local function news(change: any?): any
		local out = { shop = "Quiosque", item = "BoiaFlamingo", finish = 1, better = false, have = 4, all = 5, gold = 0, total = 24, of = 41, percent = 3, up = 0, closed = false, golden = false }
		for key, value in change or {} do
			out[key] = value
		end
		return { amount = 100, album = out }
	end
	local CLOSED = { shop = "Padaria", item = "SonhoOuro", have = 3, all = 3, up = 1, percent = 4, closed = true, prize = "Comum" }
	local function state(w: any, took: any?)
		local held = {}
		for _, trophy in w.Album.Page("Padaria").Items do
			held[trophy.Item] = 1
		end
		w.Shelf.Update({ Trophies = w.Rules.Encode(held), Album = { Took = took or {} } })
	end
	local function sheet(w: any): any
		return w.gui:FindFirstChild("AvenidaAlbum")
	end
	local function party(w: any): any
		return w.host:FindFirstChild("AlbumCall")
	end
	local function said(w: any, name: string, inside: any): string
		local at = w.find(name, inside)
		assert(at, "não achei " .. name)
		return (if at:IsA("TextLabel") then at else w.find("Text", at)).Text
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end

	---------------------------------------------------------------- a figurinha cai, cola e a conta sobe; a folha sai sozinha
	local w = new()
	w.Fx.On("Delivered", { amount = 100 })
	w.Fx.On("Tutorial", { step = 3 })
	w.Fx.On("Delivered", { album = { shop = "LojaQueNaoExiste" } })
	w.run(1)
	t.check(sheet(w) == nil and #w.warns == 0, "figurinha repetida, outro evento ou loja que esta tela não conhece: nada")
	w.Fx.On("Delivered", news())
	w.run(PASTE.Wait + 0.1)
	local screen = sheet(w)
	t.check(screen ~= nil, "a folha entra")
	t.eq(said(w, "Progress", screen), "3/5", "ainda sem a nova")
	t.eq(said(w, "ShopName", screen), "QUIOSQUE", "a página dela")
	w.run(PASTE.Time - 0.1)
	t.eq(said(w, "Progress", screen), "4/5", "colou: a conta subiu")
	local holes, cards, touch = 0, 0, 0
	for _, one in screen:GetDescendants() do
		if one.Name == "BoiaFlamingo" then
			cards += 1
			t.check(one:FindFirstChild("Back") == nil or (one.Position == w.find("BoiaFlamingo", screen).Position and one:FindFirstChildOfClass("UIScale").Scale == 1), "assentada no lugar dela")
			holes += if one:FindFirstChild("Back") then 0 else 1
		end
		touch += if one:IsA("GuiButton") or one.Active == true then 1 else 0
	end
	t.eq(cards, 2, "a sombra e a figurinha por cima")
	t.eq(holes, 1, "uma sombra")
	t.eq(touch, 0, "nada segura o dedo")
	w.run(PASTE.Hold + PASTE.Out + 0.1)
	t.check(sheet(w) == nil, "e sai sozinha")
	t.check(party(w) == nil, "página aberta: sem festa")
	clean(w, "a colagem")

	-- a dourada por cima da comum conta as douradas; a que fecha a página diz FECHOU!
	w = new()
	w.Fx.On("Delivered", news({ item = "Coco", finish = 2, better = true, gold = 2 }))
	w.run(PASTE.Wait + 0.05)
	t.eq(said(w, "Progress", sheet(w)), "1/5", "tinha uma dourada")
	w.run(PASTE.Time)
	t.eq(said(w, "Progress", sheet(w)), "2/5", "agora duas")
	w.Fx.On("Delivered", news(CLOSED)) -- outra entrega no meio: a folha nova toma o lugar
	w.run(PASTE.Wait + PASTE.Time)
	t.eq(said(w, "ShopName", sheet(w)), "FECHOU!", "a que faltava")
	local sheets = 0
	for _, one in w.gui:GetChildren() do
		sheets += if one.Name == "AvenidaAlbum" then 1 else 0
	end
	t.eq(sheets, 1, "uma folha por vez")
	clean(w, "a dourada e a que fecha")

	-- "menos movimento": aparece pronta
	w = new()
	w.player:SetAttribute("LessMotion", true)
	w.Fx.On("Delivered", news())
	w.run(PASTE.Wait + 0.05)
	t.eq(said(w, "Progress", sheet(w)), "4/5", "já colada")
	local still = w.find("Book", sheet(w)).Position
	w.run(1)
	t.eq(w.find("Book", sheet(w)).Position, still, "parada")
	w.run(PASTE.Time + PASTE.Hold)
	t.check(sheet(w) == nil, "e some")
	clean(w, "menos movimento")

	---------------------------------------------------------------- o canto: inteira na tela, longe do ATACAR, da fuga, dos dedos, do dinheiro e do cartão da entrega, em todo tamanho
	for _, size in {
		{ 812, 375, true }, { 667, 375, true }, { 844, 390, true }, { 375, 812, true }, { 390, 844, true }, { 360, 640, true }, { 1024, 768, true }, { 820, 1180, true }, { 1280, 720, false }, { 1366, 768, false }, { 1920, 1080, false },
	} do
		w = new(size)
		w.Fx.Paste(news().album)
		w.run(PASTE.Time)
		local book, k = w.find("Book", sheet(w)), w.scale
		local box = { X = book.Position.X.Offset - PASTE.W * k, Y = book.Position.Y.Offset, W = PASTE.W * k, H = PASTE.H * k }
		local label = size[1] .. "x" .. size[2]
		t.check(box.X >= 0 and box.Y >= 0 and box.X + box.W <= size[1] and box.Y + box.H <= size[2], label .. ": inteira na tela")
		local L, D = w.shared("HudLayout"), w.shared("Config").UI.Delivery
		local of = L.Of(w.screen)
		local card = { X = (size[1] - D.W * k) / 2, Y = of.CenterTop, W = D.W * k, H = (D.HeadH + D.Drop + D.Tile + D.NameH + D.PlankH + D.Pad) * k } -- com prêmio e a tábua da estante
		local taken = { escape = L.EscapeRect(w.screen, 3), delivery = card, money = of.Stats, prize = of.Prize }
		if size[3] then
			taken.attack, taken.thumbs = L.Attack(w.screen), L.Thumbs(w.screen)
		else
			taken.race = L.Race(w.screen)
		end
		for name, q in taken do
			t.check(box.X >= q.X + q.W or q.X >= box.X + box.W or box.Y >= q.Y + q.H or q.Y >= box.Y + box.H, label .. ": longe de " .. name)
		end
		clean(w, label)
	end

	---------------------------------------------------------------- com fuga, alarme ou cena na tela ela espera; se demorar, desiste; se começar no meio, some
	w = new()
	w.busy = true
	w.Fx.On("Delivered", news())
	w.run(3)
	t.check(sheet(w) == nil, "ocupada: espera")
	w.busy = false
	w.run(0.5)
	t.check(sheet(w) ~= nil, "livre: cola")
	w.busy = true
	w.run(0.4)
	t.check(sheet(w) == nil, "começou uma fuga: some")
	w.Fx.On("Delivered", news())
	w.run(PASTE.Late + 1)
	w.busy = false
	w.run(1)
	t.check(sheet(w) == nil, "demorou demais: deixa para lá")
	clean(w, "a espera")

	---------------------------------------------------------------- a festa: na vez dela, com o prêmio; o PEGAR pede uma vez e ela sai
	w = new()
	state(w)
	w.free = false
	w.Fx.On("Delivered", news(CLOSED))
	w.run(8)
	t.check(party(w) == nil, "o cartão da entrega ainda está lá: espera")
	w.free = true
	w.run(0.8)
	local card = party(w)
	t.check(card ~= nil and card.LayoutOrder == 1, "a vez dela, na ordem dos avisos")
	t.eq(said(w, "Title", card), "PÁGINA FECHADA!", "o que aconteceu")
	t.eq(said(w, "Percent", card), "+1%", "o que ela rende")
	t.eq(w.confetti, 1, "com confete")
	for _, trophy in w.Album.Page("Padaria").Items do
		t.check(w.find(trophy.Item, card) ~= nil, "a figurinha " .. trophy.Item)
	end
	w.answer = function() return false, nil end
	w.press(w.find("Primary", card))
	w.run(0.2)
	t.check(party(w) ~= nil and #w.calls == 1, "o servidor não deu: o cartão fica")
	w.answer = function() return true, { prize = "Comum" } end
	w.press(w.find("Primary", card))
	w.run(0.1)
	t.eq(table.concat(w.calls[2], " "), "Album Padaria", "pede a página certa")
	t.check(not w.find("Primary", card).Visible, "deu: o botão sai")
	w.run(1.5)
	t.check(party(w) == nil, "e o cartão também")
	t.eq(#w.calls, 2, "sem pedir de novo")
	clean(w, "a festa")

	-- cada figurinha do cartão só existe na tela quando chega a vez dela: esperando, com tamanho zero, o contorno ainda seria um pontinho
	for _, still in { false, true } do
		w = new()
		w.player:SetAttribute("LessMotion", still)
		state(w)
		w.Fx.Party(news(CLOSED).album)
		local names = { "Prize" }
		for _, trophy in w.Album.Page("Padaria").Items do
			table.insert(names, trophy.Item)
		end
		local function shown(): number
			local count = 0
			for _, name in names do
				count += if w.find(name, party(w)).Visible then 1 else 0
			end
			return count
		end
		t.eq(shown(), if still then 4 else 0, "no começo (menos movimento: " .. tostring(still) .. ")")
		w.run(0.6)
		t.eq(shown(), 4, "na vez delas, as três e o prêmio")
		clean(w, "a vez de cada figurinha")
	end

	-- sem tocar, sai sozinha; o prêmio continua no álbum (o selo do MENU é do State)
	w = new()
	state(w)
	w.Fx.On("Delivered", news(CLOSED))
	w.run(PASTE.Wait + PASTE.Time + 1)
	t.check(party(w) ~= nil, "apareceu")
	w.run(PARTY.Life + 1)
	t.check(party(w) == nil and #w.calls == 0, "saiu sem pedir nada")
	-- fora do PEGAR, o toque abre o álbum naquela página
	w.Fx.On("Delivered", news(CLOSED))
	w.run(PASTE.Wait + PASTE.Time + 1)
	party(w).Activated:Fire()
	w.run(0.5)
	t.check(party(w) == nil and w.find("ShopName", w.panels).Text == "PADARIA", "o álbum abriu na página dela")
	clean(w, "sem tocar")

	-- já pegou pelo álbum antes da vez dela: a festa foi lá. A dourada não tem prêmio. A que espera demais fica para o álbum
	w = new()
	state(w)
	w.free = false
	w.Fx.On("Delivered", news(CLOSED))
	w.run(2)
	state(w, { Padaria = true })
	w.free = true
	w.run(1)
	t.check(party(w) == nil, "já pegou: sem festa repetida")
	w.Fx.On("Delivered", news({ shop = "Padaria", item = "SonhoOuro", finish = 2, better = true, have = 3, all = 3, gold = 3, up = 1, percent = 5, golden = true }))
	w.run(PASTE.Wait + PASTE.Time + 1)
	t.eq(said(w, "Title", party(w)), "PÁGINA DOURADA!", "toda dourada")
	t.check(w.find("Primary", party(w)) == nil, "sem prêmio para pegar")
	w.run(PARTY.Life + 1)
	w.free = false
	w.Fx.On("Delivered", news({ up = 0, percent = 25, have = 5, closed = true, prize = "Epico" }))
	w.run(PARTY.Late + 2)
	w.free = true
	w.run(1)
	t.check(party(w) == nil, "esperou demais")
	w.Fx.Party(news({ up = 0, percent = 25, have = 5, closed = true, prize = "Epico" }).album)
	t.eq(said(w, "Percent", party(w)), "+25%", "com o álbum no teto, o total")
	clean(w, "as outras festas")
end
