--[[
	Tomorrow (ModuleScript em StarterPlayer > StarterPlayerScripts): o AMANHÃ na tela (Config.Tomorrow). Aqui se escolhe a hora de cada coisa; os desenhos
	são do TomorrowCard, as contas do Shared/TomorrowRules, e quem dá, conta e grava é o servidor (Game/Tomorrow).
	  • a mala do amanhã: na entrega em que ela é dada, o cartão com o que tem dentro e quando abre. Espera a tela livre, e volta se teve de sair
	    antes de dar tempo de ler (começou uma perseguição). Com o bilhete na tela, espera ele sair; se ele ainda esperava, passa na frente;
	  • o bilhete: uma vez por entrada, depois de uma entrega, com Note.After segundos de jogo. Nunca encosta em outro cartãozinho: espera o respiro
	    (Note.Apart) depois da mala do amanhã, da nota rápida e da oferta da loja, e a volta acabar. E sempre à mão, no pé do quadro de missões;
	  • a volta, na primeira entrada de um dia novo: abre um só, o maior (o cofre da noite ou o carimbo), com o título "VOCÊ VOLTOU!" e a folhinha do
	    dia; sem nenhum dos dois, um cartão pequeno. O resto não se atropela: a linha do PRÓXIMO PRÊMIO leva a um por vez, e o que se abre sozinho
	    só faz isso Back.Gap segundos depois do anterior.
	  Tomorrow.Wire({ Night, Stamp, Mala, Noel, Board })   os módulos que passam a esperar a vez (NightCard, Missions, Malas, Natal) e o quadro
	  Tomorrow.SetSnapshot(snapshot)   cada State, antes dos outros: é por ele que se sabe se o dia é novo
	  Tomorrow.Delivered(data)         o Event "Delivered": true = é a da mala do amanhã (a nota rápida e a oferta da loja ficam para outra)
	  Tomorrow.Note()                  true = depois desta entrega vem o bilhete
	  Tomorrow.Prizes(x)               o que espera a pessoa, para a linha do próximo prêmio (NextSources)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local MissionRules = require(Shared:WaitForChild("MissionRules"))
local NextRules = require(Shared:WaitForChild("NextRules"))
local NightRules = require(Shared:WaitForChild("NightRules"))
local Rules = require(Shared:WaitForChild("TomorrowRules"))
local PhonePanel = require(script.Parent:WaitForChild("PhonePanel"))
local RateCard = require(script.Parent:WaitForChild("RateCard"))
local RouteGuide = require(script.Parent:WaitForChild("RouteGuide"))
local ScreenTurn = require(script.Parent:WaitForChild("ScreenTurn"))
local TomorrowCard = require(script.Parent:WaitForChild("TomorrowCard"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local Tomorrow = {}

local T = Config.Tomorrow
local TICK = T.Note.Tick
local player = Players.LocalPlayer
local bornAt = os.clock()

local parts: { [string]: any } = {}
local latest: any = nil
local queue = Rules.Queue(false)
local known, back = false, false -- já chegou um State: sabe se o dia é novo; e é a primeira entrada dele
local noted, waiting = false, false -- o bilhete já apareceu nesta entrada; alguém dos dois cartões está esperando a tela
local given = 0 -- quantas malas do amanhã chegaram nesta entrada

-- chama a função de uma das partes, se ela existe (a que não carregou é uma tabela vazia)
local function ask(id: string, name: string): any
	local module = parts[id]
	local f = module and module[name]
	return if f then f() else nil
end

local function free(): boolean
	return RateCard.Free(TomorrowCard.Name)
end

-- espera a tela ficar livre por um instante, e sem outro cartão daqui (o free não conta os de casa: quem já está na tela pergunta a ele se fica);
-- false = desistiu. rest = conta também o respiro depois do último cartãozinho
local function settle(limit: number, rest: boolean?): boolean
	local gui, till, calm = player:WaitForChild("PlayerGui"), os.clock() + limit, 0
	while calm < T.Note.Settle do
		if os.clock() >= till then
			return false
		end
		task.wait(TICK)
		local alone = free() and not gui:FindFirstChild(TomorrowCard.Name)
		calm = if alone and (not rest or ScreenTurn.Rested()) then calm + TICK else 0
	end
	return true
end

---------------------------------------------------------------------
-- A volta: o que espera a pessoa, e a vez de cada um
---------------------------------------------------------------------

local function order(): { string }
	local snap = latest
	if not snap then
		return {}
	end
	local card, night, stamp = snap.Card, snap.Night, 0
	if type(card) == "table" then
		local row = Config.Missions.Card[(tonumber(card.Stamp) or 0) + 1]
		stamp = math.max(1, MissionRules.Money(row and row.Seconds or 0, tonumber(card.Income) or 0)) -- (o dia que só dá ferramenta também conta)
	end
	return Rules.Arrival({
		Night = if type(night) == "table" then NightRules.Take(night) else 0,
		Stamp = stamp,
		Mala = #(ask("Mala", "Ready") or {}),
		Noel = ask("Noel", "Ready") == true,
		Wanted = PhonePanel.Wanted ~= nil and PhonePanel.Wanted() ~= nil,
	})
end

-- ainda não apareceu nada, e a pessoa acabou de chegar: o próximo é quem diz "VOCÊ VOLTOU!"
local function greets(): boolean
	return queue.On and queue.First == nil and os.clock() - bornAt < T.Back.Late
end

local function came(id: string)
	Rules.Came(queue, id, os.clock())
end

local function gate(id: string): any
	return {
		May = function(): boolean
			return not queue.On or Rules.May(queue, order(), id, os.clock(), greets())
		end,
		-- os avisos pequenos (a missão que ficou guardada): só depois do primeiro
		Calm = function(): boolean
			return not queue.On or queue.First ~= nil
		end,
		First = greets,
		Open = function(panel: Instance?)
			local first = greets()
			came(id)
			if id == "Night" then
				came("Mala") -- a que o Zé destrancou vai numa linha do cartão dele
			end
			if panel then
				if first then
					TomorrowCard.Day(panel, latest.Tomorrow.Days)
				end
				panel.Destroying:Once(function() -- o respiro do próximo conta de quando este fecha
					came(id)
				end)
			end
		end,
	}
end

-- sem o cofre da noite nem o carimbo: um cartão pequeno, com a primeira coisa que espera por ela
local function hello(id: string?)
	local line = ask("Night", "Extra") -- a mala destrancada (e a parada do túnel): o mesmo desenho, e ele já marca que a pessoa ficou sabendo
	local told = if line then "Mala" elseif id == "Noel" then "Noel" else "Hello"
	if told == "Noel" then
		line = TomorrowCard.Noel
		ask("Noel", "Told")
	end
	came(told)
	TomorrowCard.Hello(latest.Tomorrow.Days, line, {
		Free = free, Stay = T.Back.Hello,
		Gone = function()
			came(told)
		end,
	})
end

local function arrive()
	local calm, stuck, head = 0, 0, nil :: string?
	while queue.On do
		task.wait(TICK)
		local list, now, clear = order(), os.clock(), free()
		local id = Rules.Next(queue, list, now)
		if greets() and Rules.Small(id) then
			calm = if clear then calm + TICK else 0
			if calm >= T.Note.Settle then
				local ok, err = pcall(hello, id)
				if not ok then
					warn("[Tomorrow] a volta falhou:", err)
					came("Hello")
				end
			end
		end
		-- quem está na vez e não abre (falhou, ou não se abre sozinho) não prende os outros
		stuck = if clear and id ~= nil and id == head then stuck + TICK else 0
		head = id
		if id and stuck >= T.Back.Wait then
			Rules.Came(queue, id, now - T.Back.Gap) -- (não apareceu nada: ninguém tem de esperar o respiro dele)
		elseif Rules.Over(queue, list, now, greets()) then
			queue.On = false
		end
	end
end

---------------------------------------------------------------------
-- A linha do próximo prêmio
---------------------------------------------------------------------

-- as setas até o Ladrão Noel, na praça: ele não é um golpe, e a rota marcada não o conhece
local guide = Wayfinder.new("AvenidaAmanhaFX")
local walking = 0
local function toNoel()
	walking += 1
	local mine, till = walking, os.clock() + T.Walk.Time
	RouteGuide.Mark(nil)
	while walking == mine and os.clock() < till and RouteGuide.Marked() == nil and ask("Noel", "Ready") do
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		local goal = Wayfinder.On(ask("Noel", "Point"), T.Walk.Lift)
		if not (root and root:IsA("BasePart") and goal) or ((goal.WorldPosition - root.Position) * Vector3.new(1, 0, 1)).Magnitude <= T.Walk.Arrive then
			break
		end
		guide:Show(root, goal, { Color = Config.Route.Color, Icon = "noel", Arrive = T.Walk.Arrive, Arrows = player:GetAttribute("RouteOff") ~= true })
		task.wait()
	end
	if walking == mine then
		guide:Clear()
	end
end

local function prize(id: string, now: number): any
	local one: any = { Id = id, Key = "NEXT_DONE", Have = 1, Need = 1, Seconds = 0, Ready = true }
	local function call() -- tocou: a vez é dele, e o cartão se abre
		if not greets() then -- (o primeiro já vem sozinho, com o "VOCÊ VOLTOU!")
			came(id)
		end
	end
	if id == "Night" then
		one.Icon, one.Color, one.What, one.Go = "cofre", "Purple", { "NEXT_NIGHT_NAME" }, call
	elseif id == "Stamp" then
		one.Icon, one.Color, one.What, one.Go = "medalha_1", "Pink", { "NEXT_STAMP_NAME" }, call
	elseif id == "Mala" then
		local list = ask("Mala", "Ready")
		return if list and list[1] then NextRules.Mala(list[1], math.max(now, list[1].Ready)) else nil
	elseif id == "Noel" then
		one.Icon, one.Color, one.What, one.Go = "presente", "Red", { "NEXT_GIFT_NAME" }, function()
			task.spawn(toNoel)
		end
	else
		local who = PhonePanel.Wanted and PhonePanel.Wanted()
		if not who then
			return nil
		end
		one.Id, one.Icon, one.Color, one.Key, one.N, one.Go = "Wanted" .. who.Id, "cara_3", "Red", "NEXT_WANTED", Config.Revenge.Share * 100, "Plot" .. who.Plot
	end
	return one
end

-- na visita da volta, na ordem dela e na frente do resto. Num dia qualquer, só o presente do Noel, se a pessoa ainda não foi buscar
function Tomorrow.Prizes(x: any): { any }
	local out = {}
	for i, id in order() do
		local one = if back or id == "Noel" then prize(id, x.Now) else nil
		if one then
			one.Seconds = if back then (i - 10) * 1000 else 0 -- bem longe um do outro: a linha só troca quando a diferença é clara
			table.insert(out, one)
		end
	end
	return out
end

---------------------------------------------------------------------
-- A mala do amanhã e o bilhete
---------------------------------------------------------------------

local function lines(): { any }
	return Rules.Lines(latest and latest.Tomorrow, ask("Mala", "Mine"), Workspace:GetServerTimeNow())
end

function Tomorrow.Delivered(data: any): boolean
	local got = if type(data) == "table" then data.tomorrow else nil
	if type(got) ~= "table" or not Config.Malas.Kinds[got.Kind] or type(got.Ready) ~= "number" then
		return false
	end
	waiting = true
	given += 1
	task.spawn(function()
		local till = os.clock() + T.Gift.Wait
		while settle(till - os.clock()) do
			local at, gone, tapped = os.clock(), false, false
			local ok, err = pcall(TomorrowCard.Case, got, {
				Free = free, Stay = T.Gift.Stay,
				Gone = function(byHand)
					gone, tapped = true, byHand
				end,
			})
			if not ok then
				warn("[Tomorrow] o cartão da mala falhou:", err)
				break
			end
			while not gone do
				task.wait(TICK)
			end
			if tapped or os.clock() - at >= T.Gift.Read then
				break
			end
		end
		waiting = false
	end)
	return true
end

function Tomorrow.Note(): boolean
	if waiting or not Rules.Show(noted, os.clock() - bornAt, #lines()) or not ScreenTurn.Rested() or not Rules.Idle(queue, order(), os.clock()) then
		return false
	end
	waiting = true
	local before = given
	task.spawn(function()
		local list = if settle(T.Note.Wait, true) then lines() else {}
		if given ~= before then
			return -- a mala do amanhã chegou enquanto ele esperava: a vez é dela, e o bilhete fica para a próxima entrega
		end
		waiting = false
		if #list > 0 then -- senão, fica para a próxima entrega
			noted = true
			local ok, err = pcall(TomorrowCard.Note, list, { Free = free, Stay = T.Note.Stay })
			if not ok then
				warn("[Tomorrow] o bilhete falhou:", err)
			end
		end
	end)
	return true
end

---------------------------------------------------------------------
-- Entradas
---------------------------------------------------------------------

function Tomorrow.SetSnapshot(snapshot: any)
	latest = if type(snapshot) == "table" then snapshot else nil
	local mine = latest and latest.Tomorrow
	if type(mine) == "table" and not known then
		known, back = true, mine.Back == true
		queue = Rules.Queue(back)
		if queue.On then
			task.spawn(arrive)
		end
	end
end

function Tomorrow.Wire(modules: { [string]: any })
	parts = modules
	for _, id in { "Night", "Stamp", "Mala", "Noel" } do
		if parts[id] then
			parts[id].Gate = gate(id)
		end
	end
	if parts.Board then
		parts.Board.Foot = function(panel: GuiObject, tall: boolean): Instance?
			local list = lines()
			return if #list > 0 then TomorrowCard.Strip(panel, list, tall) else nil
		end
		parts.Board.Noel = function()
			task.spawn(toNoel)
		end
	end
end

return Tomorrow
