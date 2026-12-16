--[[
	Analytics (servidor): eventos personalizados do teste fechado (GDD 14), vistos no Creator Hub.
	  Analytics.Log(player, eventName, value?, fields?)  - nunca dá erro; no Studio só imprime (Config.Analytics.LogInStudio liga o envio)
	  Analytics.LogFirst(player, flag, eventName, value?, fields?) - só uma vez por jogador para sempre (flag salva em Stats)
	  Analytics.OnRegisterStarted(player, shopId) - primeiro assalto começado: segundos desde que o personagem nasceu
	                                              pela primeira vez (sem o tempo de carregar e da tela de título)
	  Analytics.OnPlayerRemoving(player)          - sessao_fim
	Sem nomes nem UserIds nos campos: só loja, zona, resultado e passo do tutorial.
]]

local AnalyticsService = game:GetService("AnalyticsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Registry = require(script.Parent.Registry)

local Analytics = {}

local A = Config.Analytics
local joinedAt: { [Player]: number } = {} -- os.clock() da entrada nesta sessão
local spawnedAt: { [Player]: number } = {} -- os.clock() do primeiro personagem (o jogador começou a jogar)
local printed: { [string]: boolean } = {} -- Studio: um print por nome de evento

local function fieldKey(index: number): any
	return (Enum.AnalyticsCustomFieldKeys :: any)["CustomField0" .. index]
end

-- até 3 campos, em ordem de chave (estável), como "chave=valor"
local function buildFields(fields: { [string]: string }?): { [any]: string }?
	if type(fields) ~= "table" then
		return nil
	end
	local keys = {}
	for key in fields do
		table.insert(keys, key)
	end
	if #keys == 0 then
		return nil
	end
	table.sort(keys)
	local out = {}
	for i = 1, math.min(#keys, A.MaxFields) do
		out[fieldKey(i)] = tostring(keys[i]) .. "=" .. tostring(fields[keys[i]])
	end
	return out
end

local function round(value: number, step: number): number
	return math.floor(value / step + 0.5) * step
end

function Analytics.Log(player: Player, eventName: string, value: number?, fields: { [string]: string }?)
	local ok, err = pcall(function()
		local amount = if type(value) == "number" and value == value then value else 1
		if RunService:IsStudio() and not A.LogInStudio then
			if not printed[eventName] then
				printed[eventName] = true
				print("[Analytics] (Studio, não enviado) " .. eventName, amount, fields)
			end
			return
		end
		AnalyticsService:LogCustomEvent(player, eventName, amount, buildFields(fields))
	end)
	if not ok then
		warn("[Analytics] falhou:", err)
	end
end

function Analytics.LogFirst(player: Player, flag: string, eventName: string, value: number?, fields: { [string]: string }?)
	local profile = Registry.Data and Registry.Data.Get(player)
	local stats = profile and profile.Data and profile.Data.Stats
	if type(stats) ~= "table" or stats[flag] then
		return
	end
	stats[flag] = true -- grava antes de enviar: nunca duas vezes, mesmo se o envio falhar
	Analytics.Log(player, eventName, value, fields)
end

-- primeiro assalto começado (caixa segurado), contado uma vez por jogador
function Analytics.OnRegisterStarted(player: Player, shopId: string)
	local joined = spawnedAt[player] or joinedAt[player]
	if not joined then
		return
	end
	local profile = Registry.Data and Registry.Data.Get(player)
	local stats = profile and profile.Data and profile.Data.Stats
	if type(stats) ~= "table" or (tonumber(stats.Robberies) or 0) > 0 then
		return
	end
	local seconds = round(os.clock() - joined, A.SecondsStep)
	Analytics.LogFirst(player, "FirstHeistLogged", A.FirstHeist, seconds, { shop = shopId })
end

function Analytics.OnPlayerRemoving(player: Player)
	local joined = joinedAt[player]
	joinedAt[player] = nil
	spawnedAt[player] = nil
	if not joined then
		return
	end
	local profile = Registry.Data and Registry.Data.Get(player)
	local step = profile and profile.Data and profile.Data.Tutorial
	local minutes = round((os.clock() - joined) / 60, A.MinutesStep)
	Analytics.Log(player, A.SessionEnd, minutes, { tutorial = tostring(step or 0) })
end

local function track(player: Player)
	joinedAt[player] = joinedAt[player] or os.clock()
	-- o primeiro personagem nasce depois do título (TitleDone): o "primeiro assalto" conta daqui
	local function spawned()
		if spawnedAt[player] == nil and player.Parent then
			spawnedAt[player] = os.clock()
		end
	end
	if player.Character then
		spawned()
	end
	player.CharacterAdded:Connect(spawned)
end

function Analytics.Init()
	Players.PlayerAdded:Connect(track)
	for _, player in Players:GetPlayers() do
		track(player)
	end
end

return Analytics
