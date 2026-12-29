--[[
	O PAINEL DO DONO e o RECADO na tela (StarterPlayerScripts/AdminPanel, AdminNote e o botão do MenuPanel, de verdade, em tools/preview/telas): só abre para
	quem o servidor marcou, cada toque vira um pedido só, o que não tem volta pede dois toques, e o recado espera a vez dele. O desenho é conferido por foto.
]]
return function(t)
	local fs = require("@lune/fs")
	local luau = require("@lune/luau")
	local roblox = require("@lune/roblox")
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local A = Config.Admin
	local pt = Strings.pt

	local function none() end
	local ANA = { Id = 7, Name = "Ana_9", Display = "Ana", Here = true, Safe = false }
	local LIA = { Id = 8, Name = "Lia_8", Display = "Lia", Here = true, Safe = false, Vip = "Given" }
	local GUI = { Id = 9, Name = "Gui_7", Display = "Gui", Here = true, Safe = false, Vip = "Paid" }
	local DONO = { Id = 1, Name = "Bia", Display = "Bia", Here = true, Safe = true }

	local function new(size: { number }?, lang: string?): any
		local w = Telas(t.readFile, { lang = lang or "pt" })
		w.view = roblox.Vector2.new(table.unpack(size or { 812, 375 }))
		w.services.Workspace.CurrentCamera.ViewportSize = w.view
		w.joined, w.leaving = {}, {}
		local function door(list)
			return { Connect = function(_, fn) list[fn] = true return { Disconnect = function() list[fn] = nil end } end }
		end
		w.services.Players.PlayerAdded, w.services.Players.PlayerRemoving = door(w.joined), door(w.leaving)
		w.Panel = w.client("AdminPanel")
		w.Panel.Start()
		local remote = w.services.ReplicatedStorage.Remotes.Admin
		function w.reply(...)
			remote.OnClientEvent:Fire(...)
		end
		function w.state(people: any?, more: any?)
			local state = { People = people or { ANA, DONO, GUI, LIA }, Log = {}, Seal = true }
			for key, value in more or {} do
				state[key] = value
			end
			w.reply("State", state)
		end
		function w.asks(): string -- o que foi pedido desde a última vez
			local list = {}
			for _, call in w.calls do
				if call[1] == "Admin" then
					local words = {}
					for i = 2, 6 do
						if call[i] ~= nil then
							table.insert(words, tostring(call[i]))
						end
					end
					table.insert(list, table.concat(words, " "))
				end
			end
			table.clear(w.calls)
			return table.concat(list, "|")
		end
		function w.tap(name: string)
			w.press(w.find(name) or error("não há " .. name))
			w.run(0.5) -- (o tempo de um dedo: menos que isso é um toque duplo sem querer)
		end
		function w.open()
			w.player:SetAttribute("GameOwner", true)
			w.Panel.Open()
			w.state()
			w.run(0.5)
			w.asks()
		end
		return w
	end

	---------------------------------------------------------------- só para o dono
	local w = new()
	w.Panel.Open()
	t.eq(w.find("Admin"), nil, "quem não é o dono não abre nada")
	t.eq(w.asks(), "", "nem pergunta ao servidor")
	w.state()
	w.reply("Person", ANA)
	w.reply("Done", true, "ADM_SAY_DONE")
	t.eq(w.find("Admin"), nil, "uma resposta solta não abre a janela")
	w.player:SetAttribute("GameOwner", true)
	w.Panel.Open()
	t.eq(w.asks(), "Look", "o dono abre, e a tela pergunta o que há")
	t.check(w.find("Admin") ~= nil and w.find("Paper") ~= nil, "começa no recado")

	---------------------------------------------------------------- o recado
	w = new()
	w.open()
	w.tap("Here")
	t.eq(w.asks() .. w.toasts[1].text, pt.ADM_SAY_EMPTY, "vazio nem sai daqui")
	local box = w.find("Text", w.find("Paper"))
	box.Text = string.rep("á", 200)
	t.eq(utf8.len(box.Text), A.MaxChars, "o papel não aceita mais que o limite")
	t.eq(w.find("Count").Text, "120/120", "e mostra a conta")
	box.Text = "Oi, gente!"
	w.tap("Here")
	t.eq(w.asks(), "Say Here Oi, gente!", "este servidor: um toque")
	w.tap("Here")
	w.tap("TabPeople")
	w.state() -- alguém entrou no servidor bem agora: não é a resposta do recado
	t.eq(w.asks() .. w.find("TabPeople").Name, "TabPeople", "um pedido de cada vez")
	w.tap("TabSay")
	w.reply("Done", true, "ADM_SAY_DONE")
	t.eq(w.find("Text", w.find("Paper")).Text, "", "saiu: o papel limpa")
	t.eq(w.toasts[#w.toasts].text, pt.ADM_SAY_DONE, "e avisa")
	w.find("Text", w.find("Paper")).Text = "Evento hoje!"
	w.tap("All")
	t.eq(w.asks(), "", "todos os servidores: o primeiro toque só pergunta")
	w.press(w.find("All"))
	t.eq(w.asks(), "Say All Evento hoje!", "o segundo manda")
	w.reply("Done", false, "ADM_FILTER_CUT")
	t.eq(w.find("Text", w.find("Paper")).Text, "Evento hoje!", "o filtro cortou: o texto fica para arrumar")
	t.eq(w.toasts[#w.toasts].text, pt.ADM_FILTER_CUT, "com o motivo")
	w.press(w.find("All"))
	w.press(w.find("All"))
	t.eq(w.asks(), "", "o toque duplo sem querer não conta como dois")
	w.run(A.Again + 0.2)
	w.press(w.find("All"))
	t.eq(w.asks(), "", "esperou demais: pergunta de novo")
	-- o selo
	t.eq(w.find("Switch"):FindFirstChildOfClass("TextLabel").Text, pt.SETTINGS_ON, "o selo está ligado")
	w.tap("Switch")
	t.eq(w.asks(), "Seal false", "a chave pede para desligar")
	w.state(nil, { Seal = false })
	w.reply("Done", true)
	t.eq(w.find("Switch"):FindFirstChildOfClass("TextLabel").Text, pt.SETTINGS_OFF, "e mostra o que o servidor respondeu")
	-- o servidor não respondeu: a tela volta a aceitar toques
	w.tap("Switch")
	w.run(A.Late)
	w.asks()
	w.tap("Switch")
	t.eq(w.asks(), "Seal true", "depois de um tempo sem resposta, tenta de novo")

	---------------------------------------------------------------- as pessoas
	w = new()
	w.open()
	w.tap("TabPeople")
	for _, one in { ANA, LIA, GUI, DONO } do
		t.check(w.find("Person" .. one.Id) ~= nil, one.Name .. " está na lista")
	end
	w.find("Text", w.find("Paper")).Text = "não é nome"
	w.tap("Find")
	t.eq(w.asks(), "", "o que não é nome de conta nem vai")
	w.find("Text", w.find("Paper")).Text = "@Longe_1"
	w.tap("Find")
	t.eq(w.asks(), "Find @Longe_1", "procura")
	w.reply("Person", { Id = 77, Name = "Longe_1", Display = "Longe_1", Here = false, Safe = false })
	w.state()
	w.reply("Done", true)
	w.run(0.5)
	t.check(w.find("Vip") and w.find("Ban") and w.find("Unban") and not w.find("Kick"), "fora daqui: dá VIP, bane e tira o banimento; não há de onde expulsar")
	w.tap("Unban")
	t.eq(w.asks(), "Unban 77", "tira o banimento")
	w.reply("Done", true, "ADM_UNBAN_DONE", { name = "Longe_1" })
	t.eq(w.toasts[#w.toasts].text, "Banimento tirado: Longe_1", "com o nome")
	w.tap("Back")
	w.tap("Person7")
	t.check(w.find("Vip") and w.find("Kick") and w.find("Ban") and not w.find("Unban") and not w.find("NoVip"), "daqui: dá VIP, expulsa e bane")
	w.tap("Vip")
	t.eq(w.asks(), "Vip 7 true", "dá o VIP")
	local given = { Id = 7, Name = "Ana_9", Display = "Ana", Here = true, Safe = false, Vip = "Given" } -- o servidor responde nesta ordem
	w.reply("Person", given)
	w.state({ given, DONO, GUI, LIA })
	w.reply("Done", true, "ADM_VIP_DONE", { name = "Ana_9" })
	t.check(w.find("NoVip") and not w.find("Vip"), "agora dá para tirar")
	w.tap("NoVip")
	t.eq(w.asks(), "", "tirar pede dois toques")
	w.tap("NoVip")
	t.eq(w.asks(), "Vip 7 false", "e tira")
	w.reply("Done", true)
	w.tap("Back")
	w.tap("Person9")
	t.check(not w.find("Vip") and not w.find("NoVip") and w.find("Mark"), "quem comprou o VIP não tem botão de tirar")
	w.tap("Back")
	w.tap("Person1")
	t.check(w.find("Safe") and not w.find("Ban") and not w.find("Kick"), "a conta protegida não tem os botões")
	w.tap("Back")
	w.tap("Person7")
	w.tap("Kick")
	t.eq(w.asks(), "", "expulsar pede dois toques")
	w.tap("Kick")
	t.eq(w.asks(), "Kick 7", "e expulsa")
	w.state({ DONO, GUI, LIA })
	w.reply("Done", true, "ADM_KICK_DONE", { name = "Ana_9" })
	t.check(w.find("List") ~= nil and w.find("Person7") == nil, "volta para a lista, sem ela")

	---------------------------------------------------------------- banir
	w = new({ 390, 844 })
	w.open()
	w.tap("TabPeople")
	w.tap("Person7")
	w.tap("Ban")
	t.eq(w.asks(), "", "abrir a escolha não bane")
	w.tap("Ban")
	w.tap("Ban")
	t.eq(w.asks() .. w.toasts[#w.toasts].text, pt.ADM_BAN_PICK, "sem o tempo e o motivo, o botão só avisa")
	w.tap("SpanWeek")
	w.tap("Ban")
	w.tap("Ban")
	t.eq(w.asks(), "", "falta o motivo")
	w.tap("WhyCheat")
	w.tap("Ban")
	t.eq(w.asks(), "", "o primeiro toque pergunta")
	w.state() -- alguém entrou no meio: nada muda debaixo do dedo
	w.tap("Ban")
	t.eq(w.asks(), "Ban 7 Week Cheat", "o segundo bane, com o tempo e o motivo escolhidos")
	w.reply("Done", false, "ADM_BAN_DOWN")
	t.check(w.find("SpanWeek") ~= nil, "não deu: continua na escolha")
	w.tap("Ban")
	w.tap("SpanHour")
	w.tap("Ban")
	t.eq(w.asks(), "", "mudou a escolha: os dois toques começam de novo")
	w.tap("Back")
	t.check(w.find("Kick") ~= nil and w.find("SpanHour") == nil, "VOLTAR desiste")
	w.tap("Ban")
	t.eq(w.find("SpanHour") ~= nil and w.asks(), "", "e a escolha volta vazia")
	w.tap("Back")
	w.state({ DONO, GUI, LIA })
	t.check(w.find("Kick") == nil and w.find("Unban") ~= nil, "a pessoa saiu do servidor: o cartão dela acompanha")

	---------------------------------------------------------------- o registro e o celular que vira
	w.state(nil, { Log = { { What = "Ban", At = 0, Name = "Ana_9", Span = "Day", Why = "Rude" }, { What = "All", At = 0, Text = "Evento hoje!" } } })
	w.tap("TabLog")
	t.eq(w.find("Text", w.find("Line1")).Text, "Baniu · Ana_9 · 1 DIA · XINGOU", "a linha de um banimento")
	t.eq(w.find("Text", w.find("Line2")).Text, "Recado para todos: Evento hoje!", "e a de um recado")
	w.state(nil, { Log = {} })
	t.eq(w.find("None").Text, pt.ADM_LOG_NONE, "vazio, diz por quê")
	w.tap("TabSay")
	w.find("Text", w.find("Paper")).Text = "meio escrito"
	w.view = roblox.Vector2.new(812, 375)
	w.services.Workspace.CurrentCamera.ViewportSize = w.view
	w.run(0.2)
	t.eq(w.find("Text", w.find("Paper")).Text, "meio escrito", "virar o celular não apaga o que se escreveu")
	w.tap("CloseButton")
	w.run(1)
	t.eq(next(w.joined), nil, "fechou: para de ouvir quem entra")
	t.eq(#w.warns, 0, "nenhum erro: " .. table.concat(w.warns, " / "))
	for _, lang in { "pt", "en" } do
		for _, size in { { 1280, 720 }, { 812, 375 }, { 390, 844 } } do
			w = new(size, lang)
			w.open()
			for _, name in { "TabPeople", "Person7", "Ban", "Back", "Back", "TabLog", "TabSay" } do
				w.tap(name)
			end
			t.eq(#w.warns, 0, lang .. " em " .. size[1] .. ": " .. table.concat(w.warns, " / "))
		end
	end

	---------------------------------------------------------------- o botão no MENU
	for _, owner in { true, false } do
		w = new()
		local opened = 0
		w.fakes.Hud = { On = { Settings = none, Owner = function() opened += 1 end }, Waiting = function() return {} end, GiftView = none }
		w.fakes.NextPrize, w.fakes.Cutscenes, w.fakes.ScreenTurn = { Mount = none, Unmount = none }, { Busy = function() return false end }, { Busy = function() return {} end }
		w.player:SetAttribute("GameOwner", if owner then true else nil)
		local Menu = w.client("MenuPanel")
		Menu.Open()
		w.run(0.5)
		if owner then
			w.tap("Owner")
			t.check(opened == 1 and not Menu.IsOpen(), "o botão DONO fecha o MENU e abre o painel")
		else
			t.check(Menu.IsOpen() and w.find("Owner") == nil, "quem não é o dono não vê botão nenhum a mais")
		end
	end

	---------------------------------------------------------------- o recado na tela de todos
	w = new()
	local busy, panel, prize = {}, false, false
	w.fakes.ScreenTurn = { Start = none, Busy = function() return busy end, PanelOpen = function() return panel end, Prize = function() return prize end }
	local Note = w.client("AdminNote")
	Note.Say("antes de ligar")
	local column = w.make("Frame", w.gui)
	Note.Start({ Host = column, Order = function() return 3 end })
	local event = w.services.ReplicatedStorage.Remotes.Event.OnClientEvent
	local function shown(): string?
		local note = column:FindFirstChild("OwnerNote")
		return if note then note.Card.Text.Text else nil
	end
	event:Fire("OutraCoisa", { Text = "nada" })
	event:Fire("OwnerSay", { Text = 5 })
	event:Fire("OwnerSay", nil)
	w.run(1)
	t.eq(shown(), nil, "só o recado aparece")
	event:Fire("OwnerSay", { Text = "Oi, gente!" })
	w.run(0.5)
	t.eq(shown(), "Oi, gente!", "aparece")
	t.eq(column.OwnerNote.LayoutOrder .. column.OwnerNote.Seal.TagText.Text, "3DONO", "na coluna dos avisos, com o selo")
	t.eq(column.OwnerNote:FindFirstChildWhichIsA("GuiButton", true), nil, "sem botão: não segura o dedo de ninguém")
	w.run(A.Note.Stay[1] + 1)
	t.eq(shown(), nil, "some sozinho")
	for name, set in {
		["a lição"] = function(on) busy.Tutorial = on or nil end, ["uma cena"] = function(on) busy.Cinema = on or nil end, ["uma fuga"] = function(on) busy.Chased = on or nil end,
		["uma janela"] = function(on) panel = on end, ["um cartão grande"] = function(on) prize = on end,
	} do
		set(true)
		event:Fire("OwnerSay", { Text = name })
		w.run(6)
		t.eq(shown(), nil, "não entra por cima: " .. name)
		set(false)
		w.run(1)
		t.eq(shown(), name, "e entra quando acaba: " .. name)
		w.run(A.Note.Stay[2] + 1)
	end
	-- abriu uma janela com ele na tela: sai da frente e volta
	event:Fire("OwnerSay", { Text = "volto já" })
	w.run(1)
	panel = true
	w.run(1)
	t.eq(shown(), nil, "a janela aberta manda")
	panel = false
	w.run(1)
	t.eq(shown(), "volto já", "e o recado volta para ser lido")
	w.run(A.Note.Stay[2] + 1)
	-- a fila não cresce, e o que esperou demais não aparece
	busy.Tutorial = true
	for i = 1, A.Note.Most + 2 do
		event:Fire("OwnerSay", { Text = "recado " .. i })
	end
	busy.Tutorial = nil
	w.run(1)
	t.eq(shown(), "recado 3", "ficam os últimos")
	w.run((A.Note.Stay[2] + 1) * 4)
	busy.Tutorial = true
	event:Fire("OwnerSay", { Text = "velho" })
	w.run(A.Note.Wait + 1)
	busy.Tutorial = nil
	w.run(2)
	t.eq(shown(), nil, "recado velho não aparece")
	t.eq(#w.warns, 0, "nenhum erro: " .. table.concat(w.warns, " / "))

	---------------------------------------------------------------- as ligações
	local main = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/ClientMain.client.luau")
	for _, text in { 'WaitForChild("AdminNote")', "Hud.On.Owner = panel.Open", 'from:GetAttribute("OwnerSeal") == true', 'Locale.T("ADM_SEAL")' } do
		t.check(string.find(main, text, 1, true) ~= nil, "o ClientMain liga: " .. text)
	end
	-- o número da conta do dono não existe em nada que o jogador recebe
	local owner = string.match(t.readFile("avenida/src/ServerScriptService/Game/Admin.luau"), "local OWNER = (%d+)")
	t.check(owner ~= nil and #owner > 6, "o servidor sabe quem é o dono")
	for _, folder in { "ReplicatedStorage/Shared", "StarterPlayer/StarterPlayerScripts", "ReplicatedFirst" } do
		for _, file in fs.readDir("avenida/src/" .. folder) do
			t.check(string.find(t.readFile("avenida/src/" .. folder .. "/" .. file), owner, 1, true) == nil, file .. " não sabe o número da conta do dono")
		end
	end
end
