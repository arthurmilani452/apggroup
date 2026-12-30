--[[
	Analytics (servidor): eventos personalizados do teste fechado (GDD 14), vistos no Creator Hub.
	  Analytics.Log(player, eventName, value?, fields?)  - nunca dá erro; no Studio só imprime (Config.Analytics.LogInStudio liga o envio)
	  Analytics.LogFirst(player, flag, eventName, value?, fields?) - só uma vez por jogador para sempre (flag salva em Stats)
	  Analytics.OnRegisterStarted(player, shopId) - primeiro assalto começado: segundos desde que o personagem nasceu
	                                              pela primeira vez (sem o tempo de carregar e da tela de título)
	  Analytics.OnPlayerRemoving(player)          - sessao_fim
	O funil do começo (Shared/FunnelRules): a cada Check s, o próximo passo de quem é novo vai para o painel do Roblox, uma vez só (Stats.Funnel guarda o último).
	  Analytics.Follow(player)                    - uma volta do funil desta pessoa (o laço do Init chama; a conferência ao vivo também)
	O primeiro roubo por dentro (Config.Analytics.FirstRob): em que ponto quem é novo para, na frente do caixa. Não mexe no funil.
	  Analytics.FirstRob(player, passo, segurou?) - "Seen" (a tela dela avisou: Remotes.FirstRob) | "Began" | "Quit" (segurou = por quanto tempo) | "Done" (o Shops)
	O minuto depois da primeira entrega (Config.Analytics.Later): comprou a arma? roubou e entregou de novo? em quantos segundos? O laço do funil é quem olha.
	  Analytics.Later(player, data)
	Quanto a pessoa espera para jogar (Config.Analytics.Entry): do servidor até o jogo carregar, o filme começar e o botão aparecer.
	  Analytics.Entry(player, passo, segundos?)
	Sem nomes nem UserIds nos campos: só loja, zona, resultado e passo do tutorial.
]]

local AnalyticsService = game:GetService("AnalyticsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local FunnelRules = require(ReplicatedStorage.Shared.FunnelRules)
local StartRules = require(ReplicatedStorage.Shared.StartRules)
local Registry = require(script.Parent.Registry)

local Analytics = {}

local A = Config.Analytics
local joinedAt: { [Player]: number } = {} -- os.clock() da entrada nesta sessão
local spawnedAt: { [Player]: number } = {} -- os.clock() do primeiro personagem (o jogador começou a jogar)
local playingAt: { [Player]: number } = {} -- quando saiu da abertura (ou do título): "Over"
local robbing: { [Player]: { [string]: string } } = {} -- o primeiro roubo: os passos já contados nesta visita, e o Device
local entered: { [Player]: { [string]: boolean } } = {} -- os passos da entrada (Config.Analytics.Entry) que já contaram
local robbedAt: { [Player]: number } = {} -- os.clock() do primeiro roubo
local later: { [Player]: { [string]: any } | false } = {} -- depois da primeira entrega: At = quando foi, e os passos já contados; false = foi em outra visita
local printed: { [string]: boolean } = {} -- Studio: um print por nome de evento

-- a chave é o NOME (texto): com o item do Enum o Roblox aceita calado e joga o campo fora
local function fieldKey(index: number): string
	return (Enum.AnalyticsCustomFieldKeys :: any)["CustomField0" .. index].Name
end

-- até 3 campos, em ordem de chave (estável), como "chave=valor"
local function buildFields(fields: { [string]: string }?): { [string]: string }?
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
	local joined = playingAt[player] or spawnedAt[player] or joinedAt[player]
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

function Analytics.FirstRob(player: Player, step: string, held: number?)
	local F = A.FirstRob
	local profile = Registry.Data and Registry.Data.Get(player)
	local data = profile and profile.Data
	local told = robbing[player] or {}
	if not F.Steps[step] or told[step] or not data or type(data.Stats) ~= "table" or tonumber(data.Stats.Funnel) == nil then
		return -- (sem o Funnel no save, já jogava antes: o painel só quer saber de gente nova)
	elseif not StartRules.FirstRob(tonumber(data.Tutorial) or 0, "PROMPT_ROB", Config.Tutorial.TargetShop) then
		return
	end
	robbing[player], told[step] = told, step
	if step == "Done" then
		robbedAt[player] = os.clock()
	end
	local fields: { [string]: string } = { passo = F.Steps[step], aparelho = told.Device or "?" }
	if held then
		for _, row in F.Held do
			if held < row[1] then
				fields.segurou = row[2]
				break
			end
		end
	end
	local since = playingAt[player] or spawnedAt[player] or joinedAt[player]
	Analytics.Log(player, F.Event, if since then round(os.clock() - since, A.SecondsStep) else 0, fields)
end

-- a tela dela: o botão apareceu. De resto quem conta é o servidor
function Analytics.OnSeen(player: Player, device: any)
	if device == "Loaded" or device == "Film" or device == "Skip" or device == "Over" then
		if Registry.RateLimit.Allow(player, "Entry", A.Entry.Rate) then
			if device == "Over" then
				playingAt[player] = playingAt[player] or os.clock()
				if not (entered[player] and entered[player].Film) then
					return -- quem volta sai do título quando quer: não é espera
				end
			end
			Analytics.Entry(player, device)
		end
		return
	end
	local name = if type(device) == "string" then A.FirstRob.Devices[device] else nil
	if name and Registry.RateLimit.Allow(player, "FirstRob", A.FirstRob.Rate) and not (robbing[player] and robbing[player].Device) then
		robbing[player] = robbing[player] or {}
		robbing[player].Device = name
		Analytics.FirstRob(player, "Seen")
		Analytics.Entry(player, "Seen")
	end
end

-- quanto a pessoa esperou para jogar, passo a passo
function Analytics.Entry(player: Player, step: string, seconds: number?)
	local E, joined = A.Entry, joinedAt[player]
	local told = entered[player] or {}
	if not joined or not E.Steps[step] or told[step] then
		return
	end
	entered[player], told[step] = told, true
	Analytics.Log(player, E.Event, round(seconds or os.clock() - joined, A.SecondsStep), { passo = E.Steps[step] })
end

-- já saiu da abertura? A tela diz (Over); se o aviso se perder, quem roubou o caixa com certeza está jogando
function Analytics.Playing(player: Player, data: any): boolean
	return spawnedAt[player] ~= nil and (playingAt[player] ~= nil or (tonumber(data.Tutorial) or 0) >= 3)
end

-- o próximo passo do funil. Quem já jogava antes do funil não conta: o painel só quer saber de gente nova
function Analytics.Follow(player: Player)
	local profile = Registry.Data and Registry.Data.Get(player)
	local data = profile and profile.Data
	if not data or type(data.Stats) ~= "table" then
		return
	end
	local seconds = Registry.Data.PlayTimeNow(player)
	if FunnelRules.New(data, seconds) then
		data.Stats.Funnel = 0
	end
	local last = tonumber(data.Stats.Funnel)
	if not last then
		return
	end
	Analytics.Later(player, data)
	for step = last + 1, FunnelRules.Reach(last, FunnelRules.Facts(data, seconds, Analytics.Playing(player, data))) do
		data.Stats.Funnel = step -- grava antes de enviar: nunca duas vezes
		if not RunService:IsStudio() or A.LogInStudio then
			AnalyticsService:LogOnboardingFunnelStepEvent(player, step, A.Funnel.Steps[step].Name)
		end
	end
end

function Analytics.Later(player: Player, data: any)
	local L = A.Later
	local delivered = tonumber(data.Stats.Delivered) or 0
	local one = later[player]
	if one == nil then
		later[player] = if delivered <= 0 then {} else false
		return
	elseif not one or (delivered <= 0 and not one.At) then
		return
	end
	local now = os.clock()
	local function tell(step: string, since: number)
		if not one[step] then
			one[step] = true
			Analytics.Log(player, L.Event, round(now - since, A.SecondsStep), { passo = L.Steps[step] })
		end
	end
	one.At = one.At or now
	tell("Home", robbedAt[player] or now)
	local character = player.Character
	local bag = character and tonumber(character:GetAttribute("Carrying")) or 0
	if StartRules.Armed({ Weapons = data.Weapons }) then
		tell("Armed", one.At)
	end
	if delivered >= 2 or bag > 0 then
		tell("Robbed", one.At)
	end
	if delivered >= 2 then
		tell("Again", one.At)
	end
end

function Analytics.OnPlayerRemoving(player: Player)
	later[player], robbedAt[player] = nil, nil
	local joined = joinedAt[player]
	joinedAt[player] = nil
	spawnedAt[player], playingAt[player] = nil, nil
	if Registry.Joined then
		Registry.Joined[player] = nil
	end
	robbing[player] = nil
	entered[player] = nil
	if not joined then
		return
	end
	local profile = Registry.Data and Registry.Data.Get(player)
	local step = profile and profile.Data and profile.Data.Tutorial
	local minutes = round((os.clock() - joined) / 60, A.MinutesStep)
	Analytics.Log(player, A.SessionEnd, minutes, { tutorial = tostring(step or 0) })
end

local function track(player: Player)
	joinedAt[player] = joinedAt[player] or (Registry.Joined and Registry.Joined[player]) or os.clock() -- (o Main anota quem entra antes de ligar os sistemas)
	-- o primeiro personagem nasce depois do título, ou no começo do filme de quem é novo (TitleDone)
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
	Registry.Remotes.FirstRob.OnServerEvent:Connect(Analytics.OnSeen) -- (depois do track: o que a tela já mandou chega agora)
	task.spawn(function()
		while true do
			task.wait(A.Funnel.Check)
			for player in joinedAt do
				local ok, err = pcall(Analytics.Follow, player)
				if not ok then
					warn("[Analytics] funil:", err)
				end
			end
		end
	end)
end

return Analytics
