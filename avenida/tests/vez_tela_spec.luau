--[[
	A vez de cada tela: um cartão grande por vez, sem um tapar o outro (StarterPlayerScripts/ScreenTurn, DeliveryCard e quem espera por ele, todos de
	verdade, em tools/preview/telas). O servidor manda a entrega, a missão pronta e o baú do bando no mesmo passo: aqui chegam no mesmo quadro.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LIFE = Config.UI.Delivery.Settle + Config.UI.Delivery.Life + Config.UI.Motion.CloseTime -- do recado do servidor até o cartão da entrega sair
	local LATE = 1 -- quem espera a vez olha a tela a cada 0,25 s: entra antes disto

	local function new(): any
		local w = Telas(t.readFile, { lang = "pt", motion = true })
		w.view = roblox.Vector2.new(812, 375)
		local none = setmetatable({}, { __index = function() return function() return nil end end })
		w.fakes.ZoneLight, w.fakes.FX, w.fakes.Juice, w.fakes.ShineFX, w.fakes.FriendPanel = none, none, none, none, none
		w.fakes.Alarm = { IsActive = function() return w.alarm == true end }
		for _, name in { "PromptButtonHoldBegan", "PromptButtonHoldEnded" } do
			w.services.ProximityPromptService[name] = w.make("BindableEvent").Event
		end
		w.client("UIKit").countTo = function(_, _, to, _, paint) paint(to) end -- (o NumberValue de mentira não conta)
		local body = w.make("Model")
		w.make("Humanoid", body).Health = 100
		w.player.Character = body
		-- a coluna dos avisos, com os nomes do ClientMain
		local gui = w.make("ScreenGui", w.gui)
		gui.Name = "AvenidaToasts"
		w.column = w.make("Frame", gui)
		w.column.Name = "Toasts"
		w.order = 0
		w.next = function()
			w.order += 1
			return w.order
		end
		w.Turn, w.Delivery = w.client("ScreenTurn"), w.client("DeliveryCard")
		return w
	end
	local function deliver(w: any, money: ((number) -> string)?)
		w.services.ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event").OnClientEvent:Fire("Delivered", { amount = 1200 })
		coroutine.wrap(w.Delivery.Show)(w.column, w.next(), { amount = 1200 }, money or tostring)
	end
	-- anda `seconds` olhando a tela a cada quadro
	local function watch(w: any, seconds: number, look: (number) -> ())
		local from = w.now
		while w.now - from < seconds do
			w.step(1 / 30)
			look(w.now - from)
		end
	end
	local function clean(w: any, what: string)
		t.eq(#w.warns, 0, what .. ": " .. tostring(w.warns[1]))
	end

	---------------------------------------------------------------- a entrega que completa a missão do dia: o cartão dela primeiro, e o aviso só quando ele sai
	do
		local w = new()
		local Missions = w.client("Missions")
		Missions.Start({ Host = w.column, Order = w.next, Open = function() end })
		deliver(w)
		t.check(not w.Turn.Free(w.column), "o cartão da entrega está a caminho: a vez já é dele")
		Missions.On("MissionDone", { Kind = "Caixas", Goal = 3, Money = 500, Icon = "malote" })
		local card, call, both = nil, nil, 0
		watch(w, LIFE + LATE, function(at)
			local here, there = w.column:FindFirstChild("Delivery"), w.column:FindFirstChild("MissionCall")
			card, call = card or (here and at), call or (there and at)
			both += if here and there then 1 else 0
		end)
		t.eq(both, 0, "a entrega e a missão nunca juntas na tela")
		t.check(card ~= nil and card < Config.UI.Delivery.Settle + 0.1, "a entrega entra na hora de sempre: " .. tostring(card))
		t.check(call ~= nil and call > Config.UI.Delivery.Life, "e a missão depois que ela sai: " .. tostring(call))
		clean(w, "a entrega e a missão")

		-- a volta de câmera da primeira entrega segura o cartão, e a vez continua dele
		w = new()
		local film = w.make("ScreenGui", w.gui)
		film.Name = "AvenidaCinema"
		deliver(w)
		w.run(2)
		t.check(w.column:FindFirstChild("Delivery") == nil and w.column:GetAttribute("Coming") == true, "com a câmera girando ele espera, sem perder a vez")
		film:Destroy()
		w.run(0.2)
		t.check(w.column:FindFirstChild("Delivery") ~= nil and w.column:GetAttribute("Coming") == nil, "e entra quando ela acaba")

		-- duas entregas quase juntas: a primeira desiste e a vez é da segunda; e um cartão que falha não prende a coluna
		deliver(w)
		w.step(1 / 30)
		deliver(w)
		w.run(Config.UI.Delivery.Settle - 1 / 30)
		t.eq(w.column:GetAttribute("Coming"), true, "a primeira desistiu, mas a segunda ainda vem")
		w.run(0.2)
		t.eq(w.column:GetAttribute("Coming"), nil, "chegou")
		clean(w, "duas entregas")
		deliver(w, function()
			error("sem número")
		end)
		w.run(LIFE + LATE)
		t.check(#w.warns > 0 and w.Turn.Free(w.column), "o cartão falhou: a coluna está livre de novo")
	end

	---------------------------------------------------------------- a entrega que abre o baú da semana do bando: o cartão, e depois o baú inteiro, com o "+$"
	do
		local Acts = new().shared("GangActs")
		local G = Config.Gang
		local CHEST = { Level = 1, Count = 1, Money = 9000, Next = 70 }
		local TOLD = Acts.Burst + 0.95 -- daqui em diante o dinheiro já está escrito
		local function gang(): any
			local w = new()
			w.fakes.SceneKit = { Busy = function() return w.alarm == true end, Still = function() return false end, Low = function() return false end }
			w.fakes.GangBadge = { Draw = function() end }
			w.fakes.FX = setmetatable({ Block = function(parent, size)
				local part = w.make("Part", parent)
				part.Size = size
				return part
			end }, { __index = function() return function() end end })
			w.player:SetAttribute("GangLook", table.concat({ G.First[1], G.Second[1], G.Emblems[1], "1" }, ","))
			w.client("GangFX").Start({ Host = w.column })
			return w
		end
		local function send(w: any, kind: string, data: any)
			w.services.ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Event").OnClientEvent:Fire(kind, data)
		end
		-- quanto tempo cada baú ficou na tela, e o que os avisos disseram
		local function chests(w: any, seconds: number, look: ((number, any) -> ())?): { number }
			local long: { number }, before = {}, nil
			watch(w, seconds, function(at)
				local scene = w.gui:FindFirstChild("SceneGang")
				if scene and scene ~= before then
					table.insert(long, 0)
				end
				if scene then
					long[#long] += 1 / 30
				end
				before = scene
				if look then
					look(at, scene)
				end
			end)
			return long
		end
		local function said(w: any, words: string): number
			local n = 0
			for _, toast in w.toasts do
				n += if string.find(toast.text, words, 1, true) then 1 else 0
			end
			return n
		end

		local w = gang()
		deliver(w)
		send(w, "GangChest", CHEST) -- o servidor manda os dois no mesmo passo
		local both = 0
		local long = chests(w, LIFE + LATE + Acts.Length.Chest + 0.5, function(_, scene)
			both += if scene and w.column:FindFirstChild("Delivery") then 1 else 0
		end)
		t.check(#long == 1 and long[1] > Acts.Length.Chest - 0.1, "o baú passa uma vez, inteiro: " .. table.concat(long, ", "))
		t.eq(both, 0, "e não por cima do cartão da entrega")
		t.check(said(w, "PRÓXIMO BAÚ") == 1 and said(w, "+$9") == 0, "depois dele, só o próximo baú: o quanto já foi dito na cena")
		clean(w, "o baú depois da entrega")

		-- enquanto ele passa, a missão pronta espera
		w = gang()
		local Missions = w.client("Missions")
		Missions.Start({ Host = w.column, Order = w.next, Open = function() end })
		send(w, "GangChest", CHEST)
		w.run(0.3)
		Missions.On("MissionDone", { Kind = "Caixas", Goal = 3, Money = 500, Icon = "malote" })
		both = 0
		long = chests(w, Acts.Length.Chest + LATE, function(_, scene)
			both += if scene and w.column:FindFirstChild("MissionCall") then 1 else 0
		end)
		t.check(both == 0 and #long == 1 and long[1] > Acts.Length.Chest - 0.4, "a missão não corta o baú: " .. both .. " quadros juntos")
		t.check(w.column:FindFirstChild("MissionCall") ~= nil, "e entra quando ele acaba")
		clean(w, "o baú e a missão")

		-- abriu um painel antes de o dinheiro aparecer: o baú sai da frente e volta quando o painel fecha; depois de dito, não repete
		for _, at in { 0.6, TOLD + 0.2 } do
			w = gang()
			send(w, "GangChest", CHEST)
			w.run(at)
			local panel = w.client("PanelKit").Shell({ Name = "Teste", Width = 600, Height = 400, Title = "TESTE" })
			w.run(0.5)
			t.check(w.gui:FindFirstChild("SceneGang") == nil, "o painel abriu: o baú sai da frente")
			panel.Close()
			long = chests(w, LATE + Acts.Length.Chest + 0.5)
			if at < TOLD then
				t.check(#long == 1 and long[1] > Acts.Length.Chest - 0.1, "e volta inteiro quando ele fecha: " .. table.concat(long, ", "))
			else
				t.eq(#long, 0, "o dinheiro já tinha aparecido: não abre duas vezes")
			end
			t.check(said(w, "PRÓXIMO BAÚ") == 1 and said(w, "+$9") == 0, "e o próximo baú é dito uma vez")
		end

		-- cortado e sem a tela ficar livre a tempo: o aviso conta quanto foi
		w = gang()
		send(w, "GangChest", CHEST)
		w.run(0.6)
		w.alarm = true
		w.run(G.Fx.Wait + LATE)
		t.check(said(w, "+$9") == 1 and w.gui:FindFirstChild("SceneGang") == nil, "a tela não ficou livre: o aviso diz o quanto")
		clean(w, "o baú cortado")

		-- uma cena que ficou presa por um erro não segura as outras telas para sempre
		w = new()
		w.make("ScreenGui", w.gui).Name = "SceneQuebrada"
		t.check(not w.Turn.Free() and w.Turn.Free(nil, "SceneQuebrada"), "a cena segura todo mundo, menos quem é dela")
		w.run(21)
		t.check(w.Turn.Free(), "passou do tempo de qualquer cena: livre")
	end

	---------------------------------------------------------------- a oferta em Robux: nunca em cima nem embaixo de uma festa ou de um prêmio, e o X sempre livre
	do
		local O = Config.Store.Offer
		local OUT = 0.4 -- quando a festa entra, em até este tempo a oferta já saiu da tela
		local function shop(): any
			local w = new()
			local HudLayout, k = w.shared("HudLayout"), Config.UI.Scale.Min
			w.fakes.Hud = { Screen = function()
				return { W = 812, H = 375, Touch = true, Scale = k, Inset = Config.UI.TopInset, Dock = HudLayout.Slot(true, k), DockW = HudLayout.DockWidth(6, true, k) }
			end }
			w.fakes.Doll = { New = function() return nil end }
			w.fakes.StoreFX = { Try = function() return function() w.stopped = true end end }
			w.fakes.StorePanel = {
				Own = function() return { Own = {} } end, Price = function() return "99" end, Term = function() return "para sempre" end, LookOf = function() return nil end, Open = function() end,
				Ask = function(_, what) w.asked = what end,
			}
			w.player:SetAttribute("Tutorial", Config.Tutorial.Steps + 1)
			w.Offer = w.client("StoreOffer")
			coroutine.wrap(w.Offer.Start)()
			w.now += O.First -- no começo do jogo não há oferta
			for _ = 1, O.Deliveries do
				w.Offer.Delivered(1000)
			end
			return w
		end
		local function offer(w: any): any
			return w.gui.AvenidaOffer:FindFirstChild("Offer")
		end
		local function album(w: any): any -- a festa da página fechada, na coluna
			local card = w.make("TextButton", w.column)
			card.Name = "AlbumCall"
			return card
		end

		-- a entrega boa que fecha a página: o cartão, a festa e só depois a oferta
		local w = shop()
		deliver(w)
		w.Offer.Delivered(2000)
		local party, both = nil, 0
		watch(w, LIFE + 9, function(at)
			if not party and at > LIFE + 0.2 then
				party = album(w)
			end
			both += if offer(w) and (party or w.column:FindFirstChild("Delivery")) then 1 else 0
		end)
		t.eq(both, 0, "com o cartão da entrega ou a festa na tela, nenhuma oferta")
		party:Destroy()
		w.run(0.7)
		t.check(offer(w) == nil, "a festa acabou de sair: quem está na fila passa na frente")
		w.run(1.5)
		t.check(offer(w) ~= nil, "e aí a oferta aparece")
		clean(w, "a oferta depois da festa")

		-- aberta, e a festa chega: ela sai da frente, e o botão do preço já não vende enquanto ela sai
		local open = offer(w)
		w.run(1)
		party = album(w)
		w.run(0.2)
		w.press(w.find("Buy", open))
		t.eq(w.asked, nil, "saindo, ela não vende")
		w.run(OUT - 0.2)
		t.check(offer(w) == nil, "a festa chegou: a oferta saiu da frente")

		-- cada festa e cada prêmio que o jogo tem, na coluna ou por cima dela
		local function show(inside: any, name: string): any
			local one = w.make(if inside == w.gui then "ScreenGui" else "TextButton", inside)
			one.Name = name
			return one
		end
		party:Destroy()
		t.check(not w.Turn.Prize(), "a tela limpa")
		for _, row in {
			{ w.column, "Delivery" }, { w.column, "NatalCall" }, { w.column, "MissionCall" }, { w.column, "GangCall" }, { w.column, "AlbumCall" }, { w.column, "RideCall" },
			{ w.gui, "SceneGang" }, { w.gui, "SceneFuga" }, { w.gui, "SceneCrown" }, { w.gui, "AvenidaAlbum" }, { w.gui, "AvenidaRoboCard" }, { w.gui, "AvenidaMala" }, { w.gui, "AvenidaParty", "PartyTitle" },
			{ w.gui, "AvenidaRace", "Watch" },
		} do
			w.Offer.Show("Money")
			w.run(1)
			t.check(offer(w) ~= nil, "aberta antes de " .. row[2])
			local one = show(row[1], row[2])
			if row[3] then -- a tela fica; o que conta é a peça, e só à vista
				t.check(not w.Turn.Prize(), row[2] .. " vazia não é prêmio")
				local part = w.make("Frame", one)
				part.Name, part.Visible = row[3], false
				t.check(not w.Turn.Prize(), row[3] .. " escondida também não")
				part.Visible = true
			end
			w.run(OUT)
			t.check(offer(w) == nil, "sai da frente de " .. row[2])
			one:Destroy()
			w.run(1.2)
		end

		-- provar no próprio boneco tem o mesmo cartão de preço, com o mesmo X
		w.Offer.Try("Vovo")
		t.check(offer(w) ~= nil and not w.stopped, "tela livre: prova")
		party = album(w)
		w.run(OUT + 0.5)
		t.check(offer(w) == nil and w.stopped, "a festa chegou: a prova acaba e o cartão sai")
		w.toasts = {}
		w.Offer.Try("Vovo")
		t.check(offer(w) == nil and #w.toasts == 1 and w.toasts[1].text == "Não deu agora. Tente de novo em instantes", "com a festa na tela, não começa")
		clean(w, "a oferta e as festas")
	end
end
