--[[
	Tutorial (servidor): os 5 passos do GDD 12, salvos em Data.Tutorial.
	  0 = jogador novo (passo 1 ainda não cumprido) · 1..5 = passo atual · 6 = terminou.
	  1 Vá até a Pastelaria  -> a raiz do personagem entra em Workspace.Zones.Zone1 (conferido a cada ZoneCheck s)
	  2 Segure E no caixa    -> "RegisterDone" (o roubo terminou: o malote está nas costas)
	  3 Leve para casa!      -> "Delivered" (primeira entrega)
	  4 Melhore a farm       -> "Bought" com kind "Farm" (Farm >= Config.Tutorial.FarmLevel)
	  5 Compre o Chinelo     -> "Bought" com kind "Weapon" (o Chinelo ou qualquer outra) ou a entrega Config.Tutorial.Enough (StartRules.Armed)
	O atributo `Tutorial` do jogador espelha o valor (a tela lê no título); a tela recebe Event("Tutorial", {step}).
	Quem já fez as coisas pula os passos cumpridos (ex.: Farm >= 2 pula o 4).
	  Tutorial.Step(player): number        - passo atual (1..6; jogador novo = 1)
	  Tutorial.Advance(player, fromStep)   - só avança se o passo atual for fromStep
	  Tutorial.OnEvent(player, name, data) - chamado pelos outros sistemas (Shops, Carry, Economy, Invasion)
	  Tutorial.OnLoaded(player)            - depois de carregar os dados, antes do personagem nascer
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local StartRules = require(ReplicatedStorage.Shared.StartRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Tutorial = {}

local T = Config.Tutorial
local DONE = T.Steps + 1

local started: { [Player]: boolean } = {} -- recebeu OnLoaded (antes disso nada avança)

local function dataOf(player: Player): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

function Tutorial.Step(player: Player): number
	local data = dataOf(player)
	if not data then
		return 1
	end
	local value = tonumber(data.Tutorial) or 0
	return math.clamp(math.floor(value), 1, DONE)
end

-- a condição do passo já está cumprida pelo que o jogador tem/fez?
local function met(data: any, step: number): boolean
	local delivered = data.Stats and (tonumber(data.Stats.Delivered) or 0) > 0
	if step == 1 or step == 2 or step == 3 then
		return delivered == true -- quem já entregou um malote não precisa dos passos 1 a 3
	elseif step == 4 then
		return (tonumber(data.Farm) or 1) >= T.FarmLevel
	elseif step == 5 then
		return StartRules.Armed(data)
	end
	return false
end

local function publish(player: Player, data: any)
	player:SetAttribute("Tutorial", data.Tutorial)
	if Registry.Remotes then
		Registry.Remotes.Event:FireClient(player, "Tutorial", { step = Tutorial.Step(player) })
	end
	if Registry.Economy and Registry.Economy.Push then
		Registry.Economy.Push(player)
	end
end

-- pula os passos já cumpridos a partir do valor salvo (0 = novo); devolve true se o passo mudou
local function settle(data: any, raw: number): boolean
	local current = math.clamp(math.floor(raw), 1, DONE)
	local step = current
	while step <= T.Steps and met(data, step) do
		step += 1
	end
	if step == current then
		return false
	end
	data.Tutorial = step
	return true
end

function Tutorial.Advance(player: Player, fromStep: number): boolean
	local data = dataOf(player)
	if not data or not started[player] then
		return false
	end
	if Tutorial.Step(player) ~= fromStep or fromStep > T.Steps then
		return false
	end
	data.Tutorial = fromStep + 1
	settle(data, data.Tutorial)
	publish(player, data)
	return true
end

function Tutorial.OnLoaded(player: Player)
	local data = dataOf(player)
	if not data then
		return
	end
	local raw = tonumber(data.Tutorial) or 0
	data.Tutorial = raw
	if raw < DONE then
		settle(data, raw)
	end
	started[player] = true
	player:SetAttribute("Tutorial", data.Tutorial)
end

function Tutorial.OnEvent(player: Player, name: string, _info: any)
	local data = dataOf(player)
	if not data or not started[player] or Tutorial.Step(player) >= DONE then
		return
	end
	if name == "RegisterDone" then
		if Tutorial.Step(player) == 1 then
			Tutorial.Advance(player, 1)
		end
		Tutorial.Advance(player, 2)
	elseif name == "Delivered" or name == "Bought" then
		-- Stats.Delivered e Farm/Weapons já foram atualizados antes do evento: met() resolve os passos 3 a 5
		if settle(data, tonumber(data.Tutorial) or 0) then
			publish(player, data)
		end
	end
end

-- passo 1: o jogador entrou na zona 1?
local function insideZone1(player: Player): boolean
	local zones = Workspace:FindFirstChild("Zones")
	local box = zones and zones:FindFirstChild(T.Zone1)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (box and box:IsA("BasePart") and root and root:IsA("BasePart")) then
		return false
	end
	local rel = box.CFrame:PointToObjectSpace(root.Position)
	local half = box.Size / 2
	return math.abs(rel.X) <= half.X and math.abs(rel.Y) <= half.Y and math.abs(rel.Z) <= half.Z
end

function Tutorial.Init()
	task.spawn(function()
		while true do
			task.wait(T.ZoneCheck)
			for _, player in Players:GetPlayers() do
				if started[player] and Tutorial.Step(player) == 1 then
					local ok, err = pcall(function()
						if insideZone1(player) then
							Tutorial.Advance(player, 1)
						end
					end)
					if not ok then
						warn("[Tutorial] zona 1 falhou:", err)
					end
				end
			end
		end
	end)
end

function Tutorial.OnPlayerRemoving(player: Player)
	started[player] = nil
end

return Tutorial
