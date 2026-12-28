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
end
