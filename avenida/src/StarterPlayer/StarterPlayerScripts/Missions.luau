--[[
	Missions (ModuleScript em StarterPlayer > StarterPlayerScripts): as missões do dia e o cartão de 7 carimbos na tela do jogador. Pede os
	prêmios ao servidor (é ele quem confere, paga e vira o dia), avisa quando uma missão fica pronta ou quando o prêmio de ontem ficou
	guardado, conta uma vez que elas existem para quem acabou de sair do tutorial, e abre o cartão uma vez por dia. O desenho é do
	MissionBoard; a hora de cada um aparecer, do ScreenTurn.
	  Missions.Start({ Host, Order, Open })   Host = a coluna dos avisos; Order() = o próximo lugar nela; Open() abre o mural nas MISSÕES
	  Missions.SetSnapshot(snapshot)          guarda State.Missions e State.Card (só existe quando dá para carimbar hoje)
	  Missions.On(kind, data)                 os eventos "MissionDone" { Kind, Goal, Money, Icon } e "MissionLate" { items } (já pago)
	  Missions.Take(which)                    pede um prêmio: 1 a 3, "Kit" ou "Card"
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local NatalScreenRules = require(Shared:WaitForChild("NatalScreenRules"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local MissionBoard = require(script.Parent:WaitForChild("MissionBoard"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local PrizeWords = require(script.Parent:WaitForChild("PrizeWords"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local Missions = {}

Missions.Gate = nil :: any -- a vez do cartão de carimbos quando a pessoa volta num dia novo (Tomorrow)

local WAIT = 0.25 -- s entre as espiadas de quem espera a vez
local CALM = 1.5 -- s com a tela livre antes de o cartão abrir
local AGAIN = 1 -- s até o mesmo botão valer de novo: o State com o prêmio já pego chega nesse meio-tempo
local LATER = 30 -- s até o cartão tentar de novo, se o servidor não carimbou
local CONFETTI = 45

local host: GuiObject? = nil
local order: () -> number = function()
	return 0
end
local openBoard: () -> () = function() end
local missions: any = nil -- State.Missions
local stamps: any = nil -- State.Card
local learning = false -- estava no tutorial até o State anterior (MissionRules.News)
local queue: { any } = {} -- os avisos esperando a vez: { Kind, Data }
local asking: { [number | string]: boolean } = {}
local board: any = nil -- o cartão aberto
local cardAt = 0 -- antes disto (os.clock) o cartão não abre
local waiting = false

local function party()
	UISound.Play("UiBuy")
	local gui = host and host:FindFirstAncestorOfClass("ScreenGui")
	if gui then
		Juice.Confetti(gui, CONFETTI)
	end
end

local function paid(kind: string): boolean
	for _, mission in if missions then missions.List else {} do
		if mission.Kind == kind then
			return mission.Paid
		end
	end
	return false
end

local function notice(entry: any)
	local column = host :: GuiObject
	if entry.Kind == "MissionLate" then
		MissionBoard.Notice(column, order(), { Icon = "malote", Title = Locale.T("MISSION_LATE"), Text = Locale.T("MISSION_LATE_SUB"), Items = NatalScreenRules.Items(entry.Data.items) })
		party()
		return
	elseif entry.Kind == "MissionNews" then
		if missions and missions.List[1] then
			MissionBoard.Notice(column, order(), {
				Icon = "celular", Title = Locale.T("MISSIONS_NEWS"), Text = Locale.T("MISSIONS_NEWS_SUB", { amount = PanelKit.Full(missions.List[1].Money) }), Press = openBoard,
			})
			UISound.Play("LevelUp")
		end
		return
	end
	local mission = entry.Data
	MissionBoard.Notice(column, order(), {
		Mission = mission, Title = Locale.T("MISSION_NAME_" .. mission.Kind), Text = Locale.T("MISSION_CALL", { amount = PanelKit.Full(mission.Money) }), Press = openBoard,
	})
	UISound.Play("LevelUp")
end

local function openCard()
	local gate = Missions.Gate
	board = MissionBoard.Card(stamps, function()
		cardAt = os.clock() + LATER
		Missions.Take("Card")
	end, if gate and gate.First() then Locale.T("BACK_TITLE") else nil)
	if gate then
		gate.Open(board.Panel)
	end
end

-- uma espera só, e só enquanto houver o que mostrar
local function pump()
	if waiting or host == nil then
		return
	end
	waiting = true
	task.spawn(function()
		local calm = 0
		while #queue > 0 or stamps ~= nil do
			local gate = Missions.Gate
			calm = if ScreenTurn.Free(host) then calm + WAIT else 0
			if calm > 0 and #queue > 0 and (gate == nil or gate.Calm()) then
				local entry = table.remove(queue, 1)
				if entry.Kind ~= "MissionDone" or not paid(entry.Data.Kind) then -- já pegou pelo mural: o aviso não faz mais falta
					local ok, err = pcall(notice, entry)
					if not ok then
						warn("[Missions] o aviso falhou:", err)
					end
				end
			elseif calm >= CALM and stamps ~= nil and os.clock() >= cardAt and (gate == nil or gate.May()) then
				local ok, err = pcall(openCard)
				if not ok then
					cardAt = os.clock() + LATER
					warn("[Missions] o cartão falhou:", err)
					pcall(PanelKit.CloseCurrent)
				end
			end
			task.wait(WAIT)
		end
		waiting = false
	end)
end

function Missions.SetSnapshot(snapshot: any)
	local state = if type(snapshot) == "table" then snapshot else {}
	missions = if type(state.Missions) == "table" then state.Missions else nil
	stamps = if type(state.Card) == "table" then state.Card else nil
	local news = false
	learning, news = MissionRules.News(learning, tonumber(state.Tutorial), Config.Tutorial.Steps, missions)
	if news then
		table.insert(queue, { Kind = "MissionNews" })
	end
	if stamps or news then
		pump()
	end
end

function Missions.On(kind: string, data: any)
	if type(data) ~= "table" then
		return
	end
	if kind == "MissionLate" then
		table.clear(queue) -- o dia virou: os avisos de ontem viraram este prêmio
	elseif Locale.T("MISSION_NAME_" .. tostring(data.Kind)) == "MISSION_NAME_" .. tostring(data.Kind) then
		return -- um tipo que esta tela não conhece
	end
	table.insert(queue, { Kind = kind, Data = data })
	pump()
end

-- o que entrou, em palavras: o kit pelo nome dele, a não ser que uma ferramenta tenha virado dinheiro
local function told(which: number | string, items: { NatalScreenRules.Item }): string
	if which == "Kit" and not (items[1] and items[1].Kind == "Money") then
		return Locale.T("MISSIONS_KIT_NAME")
	end
	return PrizeWords.Line(items)
end

function Missions.Take(which: number | string)
	if asking[which] then
		return
	end
	asking[which] = true
	task.spawn(function()
		local remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("Missions", 20) :: any
		local called, ok, got = pcall(function()
			return remote:InvokeServer(which)
		end)
		if called and ok == true and type(got) == "table" then
			if which == "Card" then
				stamps, cardAt = nil, os.clock() + LATER
				if board then
					board.Stamped()
				end
			end
			party()
			MissionBoard.Paid(which)
			PanelKit.Toast("MISSION_GOT", "good", { what = told(which, NatalScreenRules.Items(got.items)) })
		else
			PanelKit.Toast("MISSION_LATER", "bad")
			if which == "Card" and board then
				board.Close()
			end
		end
		task.wait(AGAIN)
		asking[which] = nil
	end)
end

function Missions.Start(options: { Host: GuiObject, Order: () -> number, Open: () -> () })
	ScreenTurn.Start()
	host, order, openBoard = options.Host, options.Order, options.Open
	pump()
end

return Missions
