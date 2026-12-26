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

	-- a tela com tudo ligado; w.scene decide se há lugar para o pombo. motion = com os movimentos quadro a quadro; broken = a cena do pombo não carrega
	local function new(lang: string?, motion: boolean?, broken: boolean?): any
		local w = Telas(t.readFile, { lang = lang or "pt", pictures = PICTURES, motion = motion })
		w.scenes, w.notices, w.confetti, w.gallery, w.scene = {}, {}, 0, 0, false
		w.fakes.ZoneLight = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.GiftScene = { Play = function(k, items, done)
			table.insert(w.scenes, { k = k, items = items, done = done })
			return w.scene
		end }
		if broken then
			w.fakes.GiftScene = nil
			setmetatable(w.fakes, { __index = function(_, name) return if name == "GiftScene" then error("a cena quebrou ao carregar") else nil end })
		end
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

	---------------------------------------------------------------- toca em quatro PEGAR depressa: nenhum toque se perde, e vão um de cada vez
	w = new()
	w.answer = function() -- o servidor de verdade: demora, e responde sobre o que foi pedido
		local k = w.calls[#w.calls][2]
		table.insert(w.later, { w.now + 0.35, coroutine.running() })
		coroutine.yield()
		return true, { k = k, items = What(k, 100) }
	end
	w.Gifts.SetSnapshot(snap(w, 1000, 0)) -- os seis primeiros
	w.Gifts.Open()
	w.run(0.2)
	for _, k in { 1, 2, 2, 1, 3, 4 } do
		w.press(w.find("Gift" .. k))
	end
	w.run(0.2)
	t.eq(#w.calls, 1, "um pedido no ar por vez")
	w.run(2)
	local order = ""
	for _, call in w.calls do
		order ..= call[2]
	end
	t.eq(order, "1234", "os quatro foram pegos, na ordem dos toques")
	t.eq(#w.toasts, 4, "com o aviso de cada um")
	-- o servidor disse não: um aviso só, e os outros não insistem
	w.answer = function()
		table.insert(w.later, { w.now + 0.35, coroutine.running() })
		coroutine.yield()
		return false
	end
	w.press(w.find("Gift5"))
	w.press(w.find("Gift6"))
	w.run(2)
	t.check(#w.calls == 5 and #w.toasts == 5 and w.toasts[5].kind == "bad", `não valeu: {#w.calls} pedidos, {#w.toasts} avisos`)
	-- virou o dia com o dedo no botão: o de ontem já entrou sozinho, e quem conta é o aviso do pombo
	w.answer = function() return false, "LATE" end
	w.press(w.find("Gift5"))
	w.run(1)
	t.check(#w.calls == 6 and #w.toasts == 5, "o que entrou sozinho não vira aviso de erro")
	-- a caixa dourada chama o pombo: os outros esperam no armário
	w.Gifts.SetSnapshot(snap(w, 4000, 15, 4))
	w.run(0.5)
	w.scene = true
	w.answer = function()
		local k = w.calls[#w.calls][2]
		table.insert(w.later, { w.now + 0.35, coroutine.running() })
		coroutine.yield()
		return true, { k = k, items = What(k, 100) }
	end
	w.press(w.find("Gift12"))
	w.press(w.find("Gift5"))
	w.run(2)
	t.check(#w.calls == 7 and #w.scenes == 1 and w.scenes[1].k == 12 and w.find("GiftPanel") == nil, "a cena é dela")
	clean(w, "depressa")

	---------------------------------------------------------------- a cena do pombo não carregou: os presentes continuam, todos abrindo no armário
	w = new("pt", nil, true)
	w.Gifts.SetSnapshot(snap(w, 130, 0))
	w.run(0.5)
	w.Gifts.Open()
	w.answer = function() return true, { k = 1, items = What(1, 100) } end
	w.press(w.find("Gift1"))
	w.run(0.2)
	t.check(w.button.Visible and w.find("GiftPanel") ~= nil and #w.toasts == 1 and w.confetti == 1, "sem a cena, estoura ali mesmo")
	t.eq(#w.warns, 1, "e só avisa no registro")

	---------------------------------------------------------------- com os movimentos: o estouro termina no carimbo, venha o State antes ou depois da resposta
	local function moving(w: any): number
		local n = 0
		for _ in w.tweens do
			n += 1
		end
		return n
	end
	for _, first in { true, false } do
		local label = if first then "State antes da resposta" else "State depois da resposta"
		w = new("pt", true)
		w.Gifts.SetSnapshot(snap(w, 300, 0)) -- dois prontos
		w.run(2)
		local quiet = moving(w) -- o botão da lateral pulando
		w.Gifts.Open()
		w.run(0.5)
		w.answer = function()
			local function state()
				w.Gifts.SetSnapshot(snap(w, 301, 1, 1))
			end
			if first then
				state()
			else
				table.insert(w.later, { w.now + 0.1, state })
			end
			return true, { k = 1, items = What(1, 100) }
		end
		local cell = w.find("Gift1")
		local rays, pack = cell:FindFirstChild("Rays", true), cell.Pack
		w.press(cell)
		w.run(0.5)
		t.check(rays.Visible and rays.ImageTransparency == 0 and not cell.Stamp.Visible and not cell.Go.Visible, label .. ": estourando, os raios acesos e o carimbo ainda não")
		t.check(pack.ImageColor3 == roblox.Color3.new(1, 1, 1) and pack.ZIndex == 7, label .. ": a embalagem na frente, na cor dela")
		w.run(1.5)
		t.check(not rays.Visible and cell.Stamp.Visible and pack.ZIndex == 5, label .. ": acabou, só o carimbo")
		for _, row in w.tweens do
			t.check(row.Object ~= rays and row.Object ~= pack, label .. ": nada mais se mexe nele")
		end
		-- fechou: nada fica se mexendo escondido
		w.Panel.Close()
		w.run(1)
		w.Gifts.Open()
		w.run(1)
		w.Panel.Close()
		w.run(1)
		t.eq(moving(w), quiet, label .. ": fechado, só o botão da lateral")
		clean(w, label)
	end

	---------------------------------------------------------------- sacode o que está fechado, vira o celular e sacode de novo: a embalagem não sai do lugar
	w = new("pt", true)
	w.view = roblox.Vector2.new(750, 381)
	w.services.Workspace.CurrentCamera.ViewportSize = w.view
	w.Gifts.SetSnapshot(snap(w, 60, 0))
	w.Gifts.Open()
	w.run(0.5)
	w.press(w.find("Gift8"))
	w.run(0.6)
	w.view = roblox.Vector2.new(390, 844)
	w.services.Workspace.CurrentCamera.ViewportSize = w.view
	w.run(0.6)
	local home = w.find("Gift8").Pack.Position
	w.press(w.find("Gift8"))
	w.run(0.1)
	w.press(w.find("Gift8")) -- duas seguidas também voltam para o mesmo lugar
	w.run(0.6)
	t.check(w.find("Gift8").Pack.Position == home, `voltou para {w.find("Gift8").Pack.Position}, e o lugar é {home}`)
	clean(w, "sacudida")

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
