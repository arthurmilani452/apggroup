--[[
	Clima (servidor): o clima maluco (Config.Clima; as contas no Shared/ClimaRules). De 10 em 10 minutos, no meio do caminho entre dois carros-fortes,
	o mapa muda por 2 minutos: apagão, neblina de pastel ou chuva de dinheiro. Aqui se anuncia, se avisa e se paga; a luz, a fumaça, a vela e o
	helicóptero são da tela de cada um (StarterPlayerScripts/ClimaFX).
	  Clima.Dark(): boolean            - é apagão? A câmera e o laser das lojas (Game/Guards) perguntam
	  Clima.Sight(radius): number?     - até onde a polícia enxerga a pessoa (Game/Police); sem neblina, o que veio
	  Clima.Lost(): number             - quantos segundos antes ela desiste
	  Clima.Step(now)                  - um passo (o laço chama; a conferência ao vivo também)
	A tela lê os atributos do Workspace: Clima (o tipo, ou nil), ClimaAt (quando começou) e ClimaNext (quando vem o próximo).
	A chuva de dinheiro cai pelo Game/NoteRain, que paga cada nota uma vez, pela posição. Quem ainda está na lição não é chamado nem recebe.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local ClimaRules = require(ReplicatedStorage.Shared.ClimaRules)
local GameFolder = script.Parent
local Registry = require(GameFolder.Registry)

local Clima = {}

local C = Config.Clima
local TICK = 0.25

local kind: string? = nil
local at = 0
local warnedFor = 0 -- o próximo que já foi avisado
local given: { [Player]: { Wave: number, Prize: { number } } } = {} -- nesta chuva: até que vez já caiu para ele, e quanto vale cada nota

local function dataOf(player: Player): any
	local profile = Registry.Data and Registry.Data.Get(player)
	return if profile then profile.Data else nil
end

local function ready(player: Player): boolean
	local data = dataOf(player)
	return data ~= nil and (tonumber(data.Tutorial) or 0) > Config.Tutorial.Steps
end

local function tell(key: string, tone: string)
	for _, player in Players:GetPlayers() do
		if ready(player) then
			Registry.Remotes.NotifyPlayer(player, key, {}, tone)
		end
	end
end

function Clima.Dark(): boolean
	return kind == "Apagao"
end

function Clima.Sight(radius: number?): number?
	return ClimaRules.Sight(kind, radius)
end

function Clima.Lost(): number
	return ClimaRules.Lost(kind)
end

local function rain(now: number)
	local wave = ClimaRules.Wave(now - at)
	for _, player in Players:GetPlayers() do
		local mine = given[player]
		if wave < 1 or (mine and mine.Wave >= wave) or not ready(player) then
			continue
		end
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if not (root and root:IsA("BasePart")) then
			continue
		end
		if not mine then
			mine = { Wave = 0, Prize = ClimaRules.Prize(dataOf(player).Weapons) }
			given[player] = mine :: any
		end
		(mine :: any).Wave = wave -- a marca vem antes: quem entrou no meio só pega dali em diante
		if Registry.NoteRain then
			Registry.NoteRain.Drop(player, {
				Points = ClimaRules.Spots(root.Position.X, player.UserId % 97 + wave * 13), Values = ClimaRules.Share((mine :: any).Prize, wave), Kind = "Rob",
				Seconds = C.Dinheiro.Stay,
			})
		end
	end
end

function Clima.Step(now: number)
	local is, start = ClimaRules.At(now)
	if is ~= kind or (start or 0) ~= at then
		local was = kind
		kind, at = is, start or 0
		table.clear(given)
		Workspace:SetAttribute("ClimaAt", start)
		Workspace:SetAttribute("Clima", is)
		if is then
			tell("CLIMA_ON_" .. is, if is == "Dinheiro" then "good" else "info")
		elseif was == "Apagao" then
			tell("CLIMA_OFF_Apagao", "info")
		end
	end
	local nextAt, nextKind = ClimaRules.Next(now)
	if Workspace:GetAttribute("ClimaNext") ~= nextAt then
		Workspace:SetAttribute("ClimaNext", nextAt)
	end
	if nextAt - now <= C.Warn and warnedFor ~= nextAt then
		warnedFor = nextAt
		tell("CLIMA_SOON_" .. nextKind, "info")
	end
	if kind == "Dinheiro" then
		rain(now)
	end
end

function Clima.OnPlayerRemoving(player: Player)
	given[player] = nil
end

function Clima.Init()
	task.spawn(function()
		while true do
			local ok, err = pcall(Clima.Step, Workspace:GetServerTimeNow())
			if not ok then
				warn("[Clima]", err)
			end
			task.wait(TICK)
		end
	end)
end

return Clima
