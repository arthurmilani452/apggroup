--[[
	A tela limpa e o MENU (StarterPlayerScripts/Hud, WeaponBar, NextPrize e MenuPanel de verdade, em tools/preview/telas): só dois botões na tela, a janela que
	abre e fecha no mesmo botão e nunca no meio de uma fuga, os ladrilhos, as bolinhas, a mochila com os decodificadores contados, a bolsinha do cinto e o
	botão que sai de baixo de um cartãozinho. O desenho em si é conferido por foto.
]]
return function(t)
	local fs = require("@lune/fs")
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local V2 = roblox.Vector2
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/MenuRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local M = Config.UI.Menu
	local DONE = Config.Tutorial.Steps + 1
	local NOT_YET = { Dispute = true, Garage = true } -- as telas que chegam de outra parte do jogo

	-- o que o servidor manda (sem dinheiro para melhorar nada)
	local function snap(change: any?): any
		local state: any = {
			Wallet = 0, Vault = 0, VaultCap = 5000, Income = 0, House = 1, Fence = 1, Farm = 1, Stamina = 1, Treadmill = { Tier = "Comum", Level = 1, Bar = 0 }, Decoders = { Comum = 3, Raro = 1, Epico = 0 }, Parts = 6,
			Blueprints = {}, Weapons = { Chinelo = 1, TacoMadeira = 1 }, Escape = { Smoke = 2, Banana = 0, Skate = 0 }, Tutorial = DONE, PlotIndex = 1, Trophies = "", Looks = { Cookies = 2, Own = {}, On = {} },
		}
		for key, value in change or {} do
			state[key] = value
		end
		return state
	end

	local function none() end
	local function new(x: any?): any
		local opts = x or {}
		local w = Telas(t.readFile, { lang = opts.lang or "pt", motion = opts.motion })
		w.view = V2.new(table.unpack(opts.size or { 812, 375 }))
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.services.UserInputService.TouchEnabled, w.services.UserInputService.KeyboardEnabled = not opts.keys, opts.keys == true
		w.busy, w.film, w.opened, w.taps = {}, false, {}, 0
		w.services.StarterGui = { SetCoreGuiEnabled = none, SetCore = none }
		w.fakes.Cutscenes = { Busy = function() return w.film end }
		w.fakes.ScreenTurn = { Busy = function() return w.busy end, Start = none, PanelOpen = function() return false end }
		w.fakes.PhonePanel = { Show = function(tab) table.insert(w.opened, "Phone " .. tab) end }
		w.fakes.RouteGuide = { Mark = none, Marked = none }
		w.fakes.Wayfinder = { new = function() return { Clear = none, Hide = none, Show = none } end, Home = none, Find = none, On = none }
		w.body = w.make("Model")
		w.make("Part", w.body).Name = "HumanoidRootPart"
		w.make("Humanoid", w.body)
		w.bag = w.make("Folder")
		for i, id in { "Chinelo", "TacoMadeira" } do
			local tool = w.make("Tool", if i == 1 then w.body else w.bag)
			tool.Name = id
			tool:SetAttribute("WeaponId", id)
		end
		w.player.Character = w.body
		w.player.FindFirstChildOfClass = function(_, class) return if class == "Backpack" then w.bag else nil end
		local gui = w.make("ScreenGui", w.panels.Parent)
		gui.Name, gui.AbsoluteSize = "AvenidaHud", w.view
		w.hud = gui
		w.Hud, w.Bar, w.Menu, w.Next = w.client("Hud"), w.client("WeaponBar"), w.client("MenuPanel"), w.client("NextPrize")
		w.Hud.Mount(gui)
		w.Bar.Start(gui)
		for _, name in Rules.Tiles do
			if not NOT_YET[name] or opts.all then
				w.Hud.On[name] = function() table.insert(w.opened, name .. (if w.Menu.IsOpen() then " com o MENU aberto" else "")) end
			end
		end
		w.Hud.OnStore = function() table.insert(w.opened, "Store") end
		w.Menu.Start()
		w.Next.Start({ Open = none, Close = w.Menu.Close })
		function w.send(state: any)
			w.Hud.Update(state)
			w.Bar.Update(state)
			w.Menu.Update(state)
			w.Next.Update(state)
			w.run(0.1)
		end
		w.send(opts.state or snap())
		w.menu, w.store = w.find("Menu", gui), w.find("Store", gui)
		function w.window(): any
			return w.panels:FindFirstChild("Menu", true)
		end
		function w.tile(name: string): any
			local window = w.window()
			return window and window.Body:FindFirstChild(name)
		end
		function w.open()
			w.Menu.Open()
			w.run(1)
			t.check(w.Menu.IsOpen(), "abriu")
		end
		return w
	end
	local function badge(button: any): string -- o que se lê na bolinha ("" = sem bolinha)
		return if button.Badge.Visible then button.Badge:FindFirstChildWhichIsA("TextLabel", true).Text else ""
	end
	local function tag(w: any, name: string): string -- a plaquinha do ladrilho
		local pill = w.tile(name).Tag
		return if pill.Visible then pill.Text.Text else ""
	end
	local function clean(w: any, where: string)
		t.eq(table.concat(w.warns, " | "), "", where .. ": nenhum erro")
	end
	local function last(w: any): string
		return if #w.toasts > 0 then w.toasts[#w.toasts].text else ""
	end

	---------------------------------------------------------------- a tela limpa: MENU e LOJA, e mais nada para tocar (fora as armas)
	local w = new()
	local buttons = {}
	for _, one in w.hud:GetDescendants() do
		if one:IsA("GuiButton") and one:FindFirstAncestorOfClass("ScreenGui") and not string.find(one:GetFullName(), "Weapon") then
			buttons[one.Name] = (buttons[one.Name] or 0) + 1
		end
	end
	t.check(buttons.Menu == 1 and buttons.Store == 1, "os dois botões")
	for _, name in { "Base", "Phone", "Settings", "Dance", "Gifts", "Friend", "Next", "Comum", "Raro", "Epico" } do
		t.check(buttons[name] == nil, name .. ": não fica solto na tela")
	end
	t.check(w.menu.Word.Text == "MENU" and w.store.Word.Text == "LOJA", "cada um com o nome")
	t.check(w.find("Key", w.hud) == nil, "no celular, sem letra de tecla")
	t.check(not w.Menu.IsOpen() and w.window() == nil, "e a janela fechada")

	---------------------------------------------------------------- abre e fecha no mesmo botão; fecha tocando fora
	w.press(w.menu)
	w.run(1)
	t.check(w.Menu.IsOpen() and w.window() ~= nil, "o botão abre")
	t.eq(w.find("Title", w.window()).Text, "MENU")
	w.press(w.menu)
	w.run(1)
	t.check(not w.Menu.IsOpen() and w.window() == nil, "e o mesmo botão fecha")
	w.press(w.menu)
	w.run(1)
	w.find("MenuScrim").Activated:Fire()
	w.run(1)
	t.check(not w.Menu.IsOpen() and w.window() == nil, "tocar fora fecha")
	w.press(w.store)
	t.check(w.opened[1] == "Store" and #w.opened == 1 and not w.Menu.IsOpen(), "a LOJA é direta: não passa pelo MENU")
	clean(w, "abre e fecha")

	---------------------------------------------------------------- nunca no meio de cena, fuga ou briga: um aviso curto, e só
	w = new()
	local function refuses(why: string)
		local before = #w.toasts
		w.press(w.menu)
		w.run(0.2)
		t.check(not w.Menu.IsOpen() and w.window() == nil, why .. ": não abre")
		t.check(#w.toasts == before + 1 and last(w) == Strings.pt.MENU_LATER and w.toasts[#w.toasts].kind == "bad", why .. ": e diz por quê")
	end
	for _, reason in { "Chased", "Racing", "Knocked", "Alarm", "Hidden", "Comic", "Title" } do
		w.busy = { [reason] = true }
		refuses(reason)
	end
	w.busy, w.film = {}, true
	refuses("uma cena")
	w.film = false
	w.player:SetAttribute("HandsBusy", true)
	refuses("num cofre")
	w.player:SetAttribute("Treading", true)
	w.press(w.menu)
	w.run(0.2)
	t.check(w.Menu.IsOpen(), "na esteira as mãos também estão ocupadas, mas pode")
	w.press(w.menu)
	w.player:SetAttribute("HandsBusy", nil)
	w.player:SetAttribute("Treading", nil)
	w.run(1)
	w.body:SetAttribute("LastHit", w.now)
	refuses("levou uma pancada")
	w.run(M.Fight)
	w.press(w.menu)
	w.run(0.2)
	t.check(w.Menu.IsOpen(), "a briga passou")
	-- e, aberta, ela sai da frente quando uma dessas começa
	for _, start in { function() w.busy = { Chased = true } end, function() w.film = true end, function() w.body:SetAttribute("LastHit", w.now) end } do
		w.busy, w.film = {}, false
		w.body:SetAttribute("LastHit", nil)
		w.Menu.Open()
		w.run(1)
		t.check(w.Menu.IsOpen(), "aberta, sossegada")
		start()
		w.run(M.Look + 0.3)
		t.check(not w.Menu.IsOpen(), "começou: ela fecha sozinha")
	end
	clean(w, "na hora errada")

	---------------------------------------------------------------- os ladrilhos: só o que existe, cada um com o nome, o desenho e o que abre
	w = new()
	w.open()
	local text = {}
	for _, name in Rules.Tiles do
		local one = w.tile(name)
		t.check((one ~= nil) == not NOT_YET[name], name .. ": aparece só se há o que abrir")
		if one then
			table.insert(text, one.Word.Text)
			t.eq(one.Word.Text, Strings.pt["MENU_" .. name], name .. ": o nome")
			t.check(one:FindFirstChild("Icon") ~= nil and one.Icon.ClassName == "ImageLabel" and one.Icon.Image ~= "", name .. ": um desenho, mesmo antes do novo chegar")
		end
	end
	t.check(w.tile("Store") == nil, "a LOJA não está lá dentro")
	for _, name in Rules.Tiles do
		if not NOT_YET[name] then
			w.Menu.Open()
			w.run(0.6)
			table.clear(w.opened)
			w.press(w.tile(name))
			w.run(0.6)
			t.check(#w.opened == 1 and w.opened[1] == name, name .. ": fecha o MENU e abre a tela dele (" .. tostring(w.opened[1]) .. ")")
			t.check(not w.Menu.IsOpen(), name .. ": e o MENU não fica atrás")
		end
	end
	-- a tela da DISPUTA chegou (e a GARAGEM também): os ladrilhos entram, com ele aberto ou não
	w.open()
	w.Hud.On.Dispute = function() table.insert(w.opened, "Dispute") end
	w.Hud.On.Garage = function() end
	w.send(snap())
	t.check(w.tile("Dispute") ~= nil and w.tile("Garage") ~= nil, "apareceram")
	table.clear(w.opened)
	w.press(w.tile("Dispute"))
	t.eq(w.opened[1], "Dispute")
	clean(w, "os ladrilhos")

	---------------------------------------------------------------- na lição: a BASE e os GOLPES abrem; o resto avisa que vem depois, sem fechar
	w = new({ state = snap({ Tutorial = 2 }) })
	w.open()
	for _, name in { "Gifts", "Missions", "Album", "Gang", "Friends", "Card" } do
		local before = #w.toasts
		w.press(w.tile(name))
		w.run(0.5)
		t.check(w.Menu.IsOpen() and #w.opened == 0 and #w.toasts == before + 1 and last(w) == Strings.pt.MENU_LOCKED, name .. ": trancado")
		t.check(w.tile(name).Lock.Visible and w.tile(name).Lock.Image ~= "", name .. ": com o cadeado")
	end
	t.check(not w.tile("Base").Lock.Visible and not w.tile("Heists").Lock.Visible, "os que a lição usa, sem cadeado")
	w.send(snap())
	for _, name in { "Gifts", "Missions", "Album", "Gang", "Friends", "Card" } do
		t.check(not w.tile(name).Lock.Visible, name .. ": acabou a lição, destrancou")
	end
	w.send(snap({ Tutorial = 2 }))
	w.press(w.tile("Base"))
	w.run(0.5)
	t.check(w.opened[1] == "Base" and not w.Menu.IsOpen(), "a BASE abre: é ela que a lição pede")
	clean(w, "na lição")

	---------------------------------------------------------------- as bolinhas: a de cada ladrilho, e a do MENU com a soma
	w = new()
	t.check(badge(w.menu) == "" and badge(w.store) == "", "nada esperando: nada de vermelho")
	w.Hud.Gifts({ Text = "0:42", Ready = 0 })
	w.Hud.Count("Store", 2)
	t.check(badge(w.menu) == "" and badge(w.store) == "2", "a da LOJA é só dela")
	w.Hud.Count("Store", 0)
	w.open()
	t.check(tag(w, "Gifts") == "0:42" and badge(w.tile("Gifts")) == "", "o presente ainda não saiu: quanto falta")
	w.Hud.Gifts({ Text = "PRONTO", Ready = 2 })
	w.Hud.News(true, "Malas")
	w.send(snap({ Missions = { Left = 900, Kit = "wait", List = { { Kind = "Heists", Goal = 3, Have = 3, Paid = false, Money = 500 }, { Kind = "Loot", Goal = 10, Have = 4, Paid = false, Money = 800 } } }, Album = { Took = {}, Wait = 1, Percent = 3 } }))
	local sum = 0
	for name, want in { Gifts = "2", Base = "1", Missions = "1", Album = "1", Gang = "", Friends = "", Card = "", Dance = "", Settings = "" } do
		t.eq(badge(w.tile(name)), want, name .. ": a bolinha")
		sum += tonumber(want) or 0
	end
	t.eq(badge(w.menu), tostring(sum), "a do MENU é a soma do que está dentro")
	t.check(tag(w, "Gifts") == "" and tag(w, "Album") == "+3%", "a plaquinha: o presente pronto não conta tempo; o álbum diz quanto paga")
	w.Hud.News(false, "Malas")
	w.Hud.Gifts(nil)
	w.send(snap())
	t.check(badge(w.menu) == "" and badge(w.tile("Base")) == "" and badge(w.tile("Gifts")) == "", "pegou tudo: some")
	-- as plaquinhas verdes: a dos amigos (o FriendSeat que manda) e a de "dá para melhorar a base", que não conta na bolinha
	w.Menu.Tag("Friends", "+10%")
	t.eq(tag(w, "Friends"), "+10%")
	w.Menu.Tag("Friends", nil)
	t.eq(tag(w, "Friends"), "")
	t.eq(tag(w, "Base"), "", "sem dinheiro, nada")
	w.send(snap({ Wallet = 1e8 }))
	t.check(tag(w, "Base") == "+" and badge(w.menu) == "", "com dinheiro, o convite")
	clean(w, "as bolinhas")

	---------------------------------------------------------------- a mochila: os decodificadores contados, mesmo o que é zero; e o número muda na hora
	w = new()
	w.open()
	local function count(id: string): string
		return w.find(id, w.window().Body.Bag).Count.Text
	end
	t.check(count("Comum") == "x3" and count("Raro") == "x1" and count("Epico") == "x0", "os três decodificadores")
	t.check(count("Parts") == "x6" and count("Cookies") == "x2" and count("Smoke") == "x2" and count("Banana") == "x0", "e o resto")
	t.eq(w.find("Decoders", w.window().Body.Bag).Title.Text, Strings.pt.MENU_DECODERS, "com o nome escrito")
	w.send(snap({ Decoders = { Comum = 2, Raro = 1, Epico = 1 }, Parts = 12500 }))
	t.check(count("Comum") == "x2" and count("Epico") == "x1", "usou um, ganhou outro")
	t.check(#count("Parts") <= 6, "um número grande fica curto: " .. count("Parts"))
	t.check(w.find("Plan", w.window().Body.Bag) == nil, "sem planta, sem bolso")
	w.send(snap({ Blueprints = { Pistola = true } }))
	t.check(w.find("Plan", w.window().Body.Bag) ~= nil and count("Plan") == "x1", "achou a planta de uma arma: o bolso dela")
	clean(w, "a mochila")

	---------------------------------------------------------------- o bilhete do próximo prêmio: pronto, o papel inteiro se toca, fecha o MENU e leva até lá
	w = new({ state = snap({ Missions = { Left = 900, Kit = "wait", List = { { Kind = "Heists", Goal = 3, Have = 3, Paid = false, Money = 500 } } } }) })
	t.check(w.Next.Now() == nil, "com o MENU fechado ele não anda")
	w.open()
	local ticket = w.window().Body.Next.Ticket
	t.check(w.Next.Now() ~= nil and w.Next.Now().Ready == true and ticket.Take.Visible and ticket.Tap.Visible, "a missão pronta")
	t.check(ticket.Tap.Size.X.Scale == 1 and ticket.Tap.Size.Y.Scale == 1, "o dedo acerta em qualquer lugar do papel")
	t.eq(ticket.Text.Text, "PRONTO! MISSÃO +$500")
	w.press(ticket.Tap)
	w.run(0.6)
	t.check(w.opened[1] == "Phone Missions" and not w.Menu.IsOpen(), "leva até as missões")
	w.send(snap())
	w.open()
	ticket = w.window().Body.Next.Ticket
	w.run(2)
	t.check(not ticket.Take.Visible and not ticket.Tap.Visible and ticket.Bar.Visible, "o que ainda falta: a barra, sem botão")
	-- a janela arrancada da tela sem o Unmount (29/12, tablets no jogo no ar: "Shade is not a valid member"): ele percebe e larga, sem aviso de erro
	ticket.Parent:Destroy()
	w.run(6)
	w.send(snap({ Missions = { Left = 900, Kit = "wait", List = { { Kind = "Heists", Goal = 3, Have = 3, Paid = false, Money = 500 } } } }))
	w.run(6)
	t.eq(w.Next.Now(), nil, "sem bilhete na tela, ele não conta mais como aberto")
	clean(w, "o bilhete")

	---------------------------------------------------------------- no controle: abriu, a escolha já está na BASE
	w = new()
	w.services.UserInputService.PreferredInput = roblox.Enum.PreferredInput.Gamepad
	w.open()
	t.check(w.services.GuiService.SelectedObject == w.tile("Base"), "a BASE vem escolhida")
	w.Menu.Close()
	w.run(1)
	t.eq(w.services.GuiService.SelectedObject, nil, "fechou: solta")
	clean(w, "no controle")
	-- as DANÇAS não são uma janela do PanelKit (o guarda-sol tem a tela dele), mas no controle têm de se comportar como uma
	for _, motion in { true, false } do -- com movimento, as rodinhas nascem escondidas e aparecem uma por vez
		w = new({ motion = motion })
		w.fakes.Doll, w.fakes.StoreOffer = { New = none }, { Close = none, Try = none }
		w.fakes.StorePanel = { Own = function() return { Own = {} } end, Price = function() return "49" end, Ask = none }
		local held: { [string]: any } = {}
		local Keys, Gui, Kit, Wheel = w.services.ContextActionService, w.services.GuiService, w.client("PanelKit"), w.client("DanceWheel")
		Keys.BindActionAtPriority = function(_, name, act, _, _, ...)
			held[name] = { Act = act, Keys = { ... } }
		end
		Keys.UnbindAction = function(_, name)
			held[name] = nil
		end
		local function push(key: any)
			for _, one in table.clone(held) do
				if table.find(one.Keys, key) then
					one.Act("", roblox.Enum.UserInputState.Begin)
				end
			end
			w.run(1)
		end
		local place = w.make("Folder")
		Wheel.Start(place)
		local function wheel(): any
			return place.AvenidaDance:FindFirstChild("Wheel")
		end
		w.Hud.On.Dance = Wheel.Toggle
		w.services.UserInputService.PreferredInput = roblox.Enum.PreferredInput.Gamepad
		w.open()
		w.press(w.tile("Dance"))
		w.run(1)
		local first = Gui.SelectedObject
		t.check(wheel() ~= nil and not w.Menu.IsOpen(), "o ladrilho troca o MENU pela roda")
		t.check(first ~= nil and first:IsDescendantOf(wheel()) and first.Visible, "a roda vem com uma dança escolhida")
		t.eq(first and first.Name, "Ventilador", "e é uma que todo mundo tem: um A a mais não abre venda nenhuma")
		push(roblox.Enum.KeyCode.ButtonB)
		t.check(wheel() == nil and Gui.SelectedObject == nil, "o B fecha a roda e solta a escolha")
		t.eq(next(held), nil, "e o B volta a ser do jogo")
		Wheel.Open()
		w.run(1)
		push(roblox.Enum.KeyCode.Escape)
		t.check(wheel() == nil, "o Esc também fecha")
		Wheel.Open()
		w.run(1)
		w.open()
		t.check(wheel() == nil and Gui.SelectedObject == w.tile("Base"), "outra janela fecha a roda")
		w.Menu.Close()
		w.run(1)
		Wheel.Open()
		w.run(1)
		t.check(Kit.IsOpen(), "a roda conta como janela aberta")
		Kit.CloseCurrent() -- é o que a largada da corrida e as cenas chamam
		w.run(1)
		t.check(wheel() == nil and not Kit.IsOpen(), "a corrida e as cenas fecham a roda")
		clean(w, "as danças no controle")
	end
	-- a tecla e o botão do controle são só dele: nem outra tela os lê, nem outra coisa do Config os usa
	local SCREENS = "avenida/src/StarterPlayer/StarterPlayerScripts"
	for _, key in M.Keys do
		local dot, quoted = "KeyCode." .. key, '"' .. key .. '"'
		for _, file in fs.readDir(SCREENS) do
			local text = if string.match(file, "%.luau$") then t.readFile(SCREENS .. "/" .. file) else ""
			t.check(string.find(text, dot .. "%f[%W]") == nil and string.find(text, "[^%w]K%." .. key .. "%f[%W]") == nil, file .. " usa " .. key)
		end
		local _, uses = string.gsub(t.readFile("avenida/src/ReplicatedStorage/Shared/Config.luau"), quoted, "")
		t.eq(uses, 1, key .. " no Config")
	end
	t.check(string.find(t.readFile(SCREENS .. "/ClientMain.client.luau"), "Config.UI.Menu.Keys", 1, true) ~= nil, "quem ouve as duas é o ClientMain")

	---------------------------------------------------------------- a bolsinha do cinto: sempre à vista, com o que ela tem; sem nenhum, some
	w = new()
	local function pouch(): any
		return w.find("Pouch", w.hud)
	end
	t.check(pouch() ~= nil and pouch().Visible and pouch().ComumCount.Text == "x3" and pouch().RaroCount.Text == "x1", "quantos ela tem, sem abrir nada")
	t.check(pouch():FindFirstChild("EpicoCount") == nil, "só os que ela tem")
	w.send(snap({ Decoders = { Comum = 3, Raro = 0, Epico = 120 } }))
	t.check(pouch().EpicoCount.Text == "x99" and pouch():FindFirstChild("RaroCount") == nil, "e o número cabe")
	w.body:SetAttribute("Carrying", 1)
	w.run(0.3)
	t.check(pouch().Visible, "com o malote ela fica: é na porta trancada que se precisa dela")
	w.body:SetAttribute("Carrying", 0)
	w.send(snap({ Decoders = {} }))
	t.check(not pouch().Visible, "sem nenhum, some")
	w.send(snap({ Decoders = { Comum = 1 } }))
	w.run(0.5)
	t.check(pouch().Visible and pouch().ComumCount.Text == "x1", "ganhou um: volta")
	clean(w, "a bolsinha")

	---------------------------------------------------------------- a seta da lição: o MENU e, com ele aberto, o ladrilho BASE
	w = new({ state = snap({ Tutorial = 4 }) })
	w.menu.AbsolutePosition, w.menu.AbsoluteSize = V2.new(10, 200), V2.new(45, 45)
	local at, size, inside = w.Hud.BaseRect()
	t.check(at == V2.new(10, 200) and size == V2.new(45, 45) and inside == false, "fechado: aponta o botão do MENU")
	w.open()
	w.tile("Base").AbsolutePosition, w.tile("Base").AbsoluteSize = V2.new(60, 80), V2.new(100, 110)
	at, size, inside = w.Hud.BaseRect()
	t.check(at == V2.new(60, 80) and size == V2.new(100, 110) and inside == true, "aberto: aponta a BASE, lá dentro")
	w.Menu.Close()
	w.run(1)
	at, _, inside = w.Hud.BaseRect()
	t.check(at == V2.new(10, 200) and inside == false, "fechou: volta para o botão")
	clean(w, "a seta")

	---------------------------------------------------------------- um cartãozinho parado em cima da LOJA (celular estreito): ela sai, e volta depois dele
	w = new({ size = { 568, 320 } })
	local function lay(one: any, x: number, y: number, wide: number, tall: number)
		one.AbsolutePosition, one.AbsoluteSize = V2.new(x, y), V2.new(wide, tall)
	end
	lay(w.menu, 10, 100, 45, 45)
	lay(w.menu.Word, 8, 142, 50, 13)
	lay(w.store, 64, 100, 45, 45)
	lay(w.store.Word, 62, 142, 50, 13)
	local card = w.make("Frame", w.make("ScreenGui", w.panels.Parent))
	card.Parent.Name = "AvenidaRate"
	for x = -200, 70, 30 do -- entrando: só passa por cima
		lay(card, x, 90, 150, 100)
		w.run(0.26)
		t.check(w.menu.Visible and w.store.Visible, "quem só passa por cima não esconde nada")
	end
	lay(card, 70, 90, 150, 100)
	w.run(0.8)
	t.check(w.menu.Visible and not w.store.Visible, "parou em cima da LOJA: ela dá o lugar, e o MENU fica")
	lay(card, 130, 90, 150, 100)
	w.run(0.8)
	t.check(w.store.Visible, "saiu de cima: ela volta")
	lay(card, 0, 0, 568, 320)
	w.run(0.8)
	t.check(w.menu.Visible and w.store.Visible, "o clarão que enche a tela não é um cartão")
	lay(card, 70, 90, 150, 100)
	w.run(0.8)
	card.Visible = false
	w.run(0.6)
	t.check(w.store.Visible, "o cartão fechou: ela volta")
	clean(w, "o cartãozinho")

	---------------------------------------------------------------- em toda tela: cada ladrilho cabe na janela, não pisa no vizinho e o dedo acerta
	for _, q in { { 667, 375 }, { 812, 375 }, { 568, 320 }, { 1024, 768 }, { 1280, 720, true }, { 1920, 1080, true }, { 390, 844 } } do
		for _, all in { true, false } do
			for _, lang in { "pt", "en" } do
				local where = q[1] .. "x" .. q[2] .. (if all then "" else ", sem as duas") .. " " .. lang
				w = new({ size = { q[1], q[2] }, keys = q[3], all = all, lang = lang, state = snap({ Blueprints = { Pistola = true } }) })
				w.open()
				local k = w.client("UIKit").currentScale()
				local window = w.window()
				local body = window.Body
				local room = body.AbsoluteSize
				t.check(window.Size.X.Offset * k <= q[1] and window.Size.Y.Offset * k <= q[2], where .. ": a janela cabe")
				local boxes = {}
				for _, name in Rules.Tiles do
					local one = w.tile(name)
					if one then
						local s, p = one.Size, one.Position
						local box = { Name = name, X = p.X.Offset - s.X.Offset / 2, Y = p.Y.Offset - s.Y.Offset / 2, W = s.X.Offset, H = s.Y.Offset }
						t.check(box.W * k >= 44 and box.H * k >= 44, ("%s: %s com %d x %d px de toque"):format(where, name, box.W * k, box.H * k))
						t.eq(one.Word.Text, Strings[lang]["MENU_" .. name], where .. ": o nome")
						t.check(one.Word.Size.Y.Offset * k >= 12, where .. ": " .. name .. ": letra de 12 px para cima")
						table.insert(boxes, box)
					end
				end
				for _, name in { "Bag", "Next" } do
					local one = body[name]
					local s, p, a = one.Size, one.Position, one.AnchorPoint
					table.insert(boxes, { Name = name, X = p.X.Offset - s.X.Offset * a.X, Y = p.Y.Offset - s.Y.Offset * a.Y, W = s.X.Offset, H = s.Y.Offset })
				end
				t.eq(#boxes, (if all then 12 else 10) + 2, where .. ": está tudo ali, sem rolar")
				for i, a in boxes do
					t.check(a.X >= -0.5 and a.Y >= -0.5 and a.X + a.W <= room.X + 0.5 and a.Y + a.H <= room.Y + 0.5, where .. ": " .. a.Name .. " dentro da janela")
					for j = i + 1, #boxes do
						local b = boxes[j]
						t.check(a.X + a.W <= b.X or b.X + b.W <= a.X or a.Y + a.H <= b.Y or b.Y + b.H <= a.Y, where .. ": " .. a.Name .. " pisa em " .. b.Name)
					end
				end
				for _, pocket in body.Bag:GetDescendants() do
					if pocket.Name == "Count" then
						t.check(pocket.Size.Y.Offset * k >= 12, where .. ": o número da mochila com 12 px para cima")
					end
				end
				if q[3] then
					t.eq(w.find("Key", w.hud).Text, "M", where .. ": no computador, a letra da tecla")
				end
				clean(w, where)
			end
		end
	end
end
