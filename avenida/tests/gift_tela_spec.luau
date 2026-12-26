--[[
	Os presentes por tempo de jogo na tela (StarterPlayerScripts/Gifts, GiftPanel e Hud de verdade, em tools/preview/telas): o botão da lateral, o armário
	do correio, o PEGAR que vai ao servidor uma vez só, os avisos e a porta da galeria. O desenho em si é conferido por foto.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local What = t.require("ReplicatedStorage/Shared/GiftRules").What -- o que o servidor manda em cada um
	local LIST = Config.Gifts.List
	local PICTURES = { "biscoito_ouro", "pombo_correio", "presente_voador" }
	for n = 1, #LIST do
		table.insert(PICTURES, "pac_" .. n)
		table.insert(PICTURES, "pac_" .. n .. "_aberto")
	end
	for n = 1, #Config.HomeGuards.Dog.Looks do
		table.insert(PICTURES, "fera_" .. n)
	end

	-- a tela com tudo ligado; w.scene decide se há lugar para o pombo
	local function new(lang: string?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = PICTURES })
		w.scenes, w.notices, w.confetti, w.gallery, w.scene = {}, {}, 0, 0, false
		w.fakes.ZoneLight = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.GiftScene = { Play = function(k, items, done)
			table.insert(w.scenes, { k = k, items = items, done = done })
			return w.scene
		end }
		w.fakes.MissionBoard = setmetatable({ Notice = function(_, order, opts)
			opts.order = order
			table.insert(w.notices, opts)
		end }, { __index = function() return function() return nil end end })
		w.fakes.Juice = { Confetti = function() w.confetti += 1 end }
		w.fakes.ScreenTurn = { Free = function() return w.busy ~= true end }
		local gui = w.make("ScreenGui", w.panels.Parent)
		w.Hud, w.Gifts, w.Panel = w.client("Hud"), w.client("Gifts"), w.client("GiftPanel")
		w.Hud.Mount(gui)
		local host = w.make("Frame", gui)
		local order = 0
		w.Gifts.Start({ Host = host, Order = function()
			order += 1
			return order
		end, Gallery = function() w.gallery += 1 end })
		w.button = w.find("Gifts", gui)
		return w
	end
	local function snap(w: any, played: number, got: number, count: number?, cookies: number?): any
		return { Wallet = 100, Parts = 0, Gifts = { Since = w.now - played, Got = got, Turn = w.now + 9e4, Income = 100, Count = count or 0 }, Looks = { Cookies = cookies or 0, Own = {}, On = "" } }
	end
	local function said(w: any, name: string, inside: any?): string
		local at = w.find(name, inside)
		local label = if at:IsA("TextButton") then at:FindFirstChildOfClass("TextLabel") else at
		return label.Text
	end
	local function clean(w: any, label: string)
		t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
	end

	---------------------------------------------------------------- no tutorial não há botão; depois ele aparece, conta o tempo e o aviso vem uma vez
	local w = new()
	w.Gifts.SetSnapshot({ Wallet = 0 })
	w.run(1)
	t.check(w.button ~= nil and not w.button.Visible, "no tutorial, sem botão")
	w.Gifts.Open()
	t.check(w.find("GiftPanel") == nil, "nem tela")
	w.busy = true
	w.Gifts.SetSnapshot(snap(w, 60, 0))
	w.run(1)
	t.check(w.button.Visible, "acabou o tutorial: o botão")
	t.check(string.match(w.button:FindFirstChildOfClass("TextLabel").Text, "^[01]:[05]%d$") ~= nil, "falta um minuto: " .. w.button:FindFirstChildOfClass("TextLabel").Text)
	t.eq(w.button.Badge.Visible, false, "nada pronto ainda")
	t.eq(#w.notices, 0, "com outro cartão na tela, o aviso espera")
	w.busy = false
	w.run(0.6)
	t.eq(#w.notices, 1, "o aviso de que os presentes existem")
	t.eq(w.notices[1].Icon, "pombo_correio")
	w.Gifts.SetSnapshot(snap(w, 62, 0))
	w.run(1)
	t.eq(#w.notices, 1, "uma vez só")
	w.sounds = {}
	w.run(62)
	t.eq(w.button.Badge.Visible, true, "ficou pronto")
	t.eq(said(w, "Text", w.button.Badge), "1")
	t.check(table.find(w.sounds, "GiftPru") ~= nil, "e o pombo chama")
	w.Hud.Lead(true)
	t.eq(w.button.Visible, false, "na cena, some com os outros")
	w.Hud.Lead(false)
	t.eq(w.button.Visible, true, "e volta")
	clean(w, "botão")

	---------------------------------------------------------------- o armário: cada nicho no seu jeito, e o PEGAR
	w.press(w.button)
	w.run(0.2)
	t.check(w.find("GiftPanel") ~= nil, "o botão abre o armário")
	for n in LIST do
		local cell = w.find("Gift" .. n)
		t.eq(cell.Go.Visible, n == 1, n .. ": PEGAR só no que está pronto")
		t.eq(cell.Stamp.Visible, false, n .. ": sem carimbo")
	end
	t.check(string.match(said(w, "Mark", w.find("Gift2")), "^%d:%d%d$") ~= nil, "o segundo conta o tempo")
	t.eq(said(w, "Mark", w.find("Gift12")), "1 H")
	w.press(w.find("Gift3"))
	w.run(0.3)
	t.eq(#w.calls, 0, "o que não está pronto não pede nada")
	w.answer = function() -- o servidor demora um pouco
		table.insert(w.later, { w.now + 0.4, coroutine.running() })
		coroutine.yield()
		return true, { k = 1, items = What(1, 100) }
	end
	w.press(w.find("Gift1"))
	w.press(w.find("Gift1"))
	w.run(0.6)
	t.eq(#w.calls, 1, "dois toques, um pedido")
	t.check(w.calls[1][1] == "Gifts" and w.calls[1][2] == 1, "o primeiro")
	t.eq(#w.scenes, 1, "tentou chamar o pombo")
	t.check(w.find("GiftPanel") ~= nil and #w.toasts == 1 and w.toasts[1].kind == "good" and w.confetti == 1, "sem lugar para a cena: estoura ali mesmo, com o aviso")
	t.check(string.find(w.toasts[1].text, "3.000", 1, true) ~= nil, "que diz o que veio: " .. w.toasts[1].text)
	w.run(2)
	t.eq(w.find("Gift1").Stamp.Visible, true, "e leva o carimbo")
	t.eq(w.find("Gift1").Go.Visible, false)
	t.eq(w.button.Badge.Visible, false, "o botão volta a contar")
	w.press(w.find("Gift1"))
	w.run(0.3)
	t.eq(#w.calls, 1, "o que já foi não pede de novo")

	-- dois esperando: o primeiro abre ali mesmo; no último o armário sai da frente e o pombo entrega
	w.Gifts.SetSnapshot(snap(w, 500, 1, 1, 2))
	w.run(0.5)
	t.eq(said(w, "Text", w.button.Badge), "2", "dois esperando")
	w.scene = true
	w.answer = function() return true, { k = 2, items = What(2, 100) } end
	w.press(w.find("Gift2"))
	w.run(0.6)
	t.check(#w.scenes == 1 and w.find("GiftPanel") ~= nil and #w.toasts == 2 and w.confetti == 2, "com outro esperando, abre no armário")
	w.answer = function() return true, { k = 3, items = What(3, 100) } end
	w.press(w.find("Gift3"))
	w.run(0.6)
	t.check(#w.scenes == 2 and w.scenes[2].k == 3 and #w.scenes[2].items == 1, "o último quem traz é o pombo")
	t.check(w.find("GiftPanel") == nil and #w.toasts == 2, "e a tela sai da frente")
	w.scenes[2].done()
	w.run(0.1)
	t.eq(#w.toasts, 3, "acabou a cena: o recado do que veio")
	-- o servidor disse não: avisa, e nada muda
	w.Gifts.SetSnapshot(snap(w, 600, 7, 3, 2))
	w.Gifts.Open()
	w.answer = function() return false end
	w.press(w.find("Gift4"))
	w.run(0.5)
	t.check(#w.scenes == 2 and w.toasts[#w.toasts].kind == "bad" and w.find("Gift4").Go.Visible, "não valeu: continua lá")
	-- os biscoitos e a galeria
	t.eq(said(w, "Count"), "2", "dois biscoitos no pote")
	w.press(w.find("Gallery"))
	w.run(0.3)
	t.eq(w.gallery, 1, "VER abre os visuais raros")
	-- ontem ficou um pronto
	w.Gifts.On("GiftLate", { items = What(12, 100) })
	w.run(1)
	t.check(#w.notices == 2 and #w.notices[2].Items == 2 and w.notices[2].Items[1].Icon == "biscoito_ouro", "o pombo guardou o de ontem")
	clean(w, "armário")

	---------------------------------------------------------------- os doze pegos: a fita, e o botão sem conta
	w = new("en")
	w.Gifts.SetSnapshot(snap(w, 4000, 2 ^ #LIST - 1, 40, 90))
	w.run(1)
	w.Gifts.Open()
	w.run(0.2)
	for n in LIST do
		t.check(w.find("Gift" .. n).Stamp.Visible and not w.find("Gift" .. n).Go.Visible, n .. ": pego")
	end
	t.check(w.button.Visible and not w.button.Badge.Visible, "o botão continua, quieto")
	clean(w, "fim")

	---------------------------------------------------------------- nada sai do nicho nem do painel, em nenhuma tela
	for _, lang in { "pt", "en" } do
		w = new(lang)
		for _, size in { { 1280, 720 }, { 750, 381 }, { 390, 844 } } do
			w.view = roblox.Vector2.new(size[1], size[2])
			w.services.Workspace.CurrentCamera.ViewportSize = w.view
			w.Gifts.SetSnapshot(snap(w, 1000, 3, 2, 1))
			w.Gifts.Open()
			w.run(0.2)
			local body = w.find("Gift1").Parent
			local seen = {}
			for n in LIST do
				local cell = w.find("Gift" .. n)
				local x, y = cell.Position.X.Offset, cell.Position.Y.Offset
				t.check(x >= 0 and y >= 0, `{lang} {size[1]}: nicho {n} no armário`)
				t.check(seen[x .. "," .. y] == nil, `{lang} {size[1]}: nicho {n} no lugar de outro`)
				seen[x .. "," .. y] = true
				t.check(cell.Size.X.Offset >= 100 and cell.Size.Y.Offset >= 120, `{lang} {size[1]}: nicho {n} com {cell.Size.X.Offset} x {cell.Size.Y.Offset}`)
			end
			t.check(body ~= nil)
			w.Panel.Close()
			w.run(0.6)
		end
		clean(w, lang)
	end
end
