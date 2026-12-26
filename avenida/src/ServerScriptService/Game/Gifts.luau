--[[
	Gifts (servidor): os doze PRESENTES por tempo de jogo de cada dia (Config.Gifts; as contas no Shared/GiftRules). O tempo é o que o servidor conta
	(Data.PlayTimeNow), e é aqui que se decide o que já abriu e se paga: a tela só pede "o número tal". A marca de pego e o prêmio entram no save juntos,
	sem esperar nada no meio: de dois pedidos iguais só o primeiro acha o presente.
	O relógio do dia começa quando a pessoa entra, mas só quem já terminou o tutorial vê e pega: o primeiro presente costuma estar esperando ali.
	Virou o dia (meia-noite de Brasília): o que estava pronto e ninguém pegou entra sozinho e a pessoa fica sabendo (Event "GiftLate" { items }).
	  Gifts.OnLoaded(player)     - o save chegou: começa (ou continua) o dia dele
	  Gifts.Take(player, k)      - o pedido da tela (Remotes.Gifts) -> (ok, { items, k }?), ou (false, "LATE") se virou o dia e o de ontem acabou de entrar
	  Gifts.State(player)        - { Since, Got, Turn, Income, Count } para o State, ou nil. Since = a hora em que o dia dele começou, descontado o tempo
	                               fora: agora - Since = quanto ele jogou hoje. Turn = a hora da virada
	  Gifts.Make(deps)           - tudo isto com o relógio, o perfil e os envios de fora (o spec do Lune usa uns falsos)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Rules = require(ReplicatedStorage.Shared.GiftRules)
local Registry = require(script.Parent.Registry)

local Gifts = {}

local C = Config.Gifts

type Items = { Rules.Item }

export type Deps = {
	Now: () -> number, -- segundos Unix
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Played: (player: any) -> number, -- o tempo de jogo da vida toda (Data.PlayTimeNow)
	Ready: (player: any) -> boolean, -- já dá para mostrar um aviso para ele?
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Send: (player: any, kind: string, data: any) -> (), -- Event para a tela dele
	Push: (player: any) -> (), -- o State de novo
	Earned: (player: any, money: number) -> (), -- dinheiro ganho: o placar da semana
	Log: (player: any, event: string, value: number, fields: { [string]: string }?) -> (),
}

-- um erro num envio só avisa: nunca desfaz o prêmio nem segura o resto
local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[Gifts] " .. what .. " falhou:", err)
	end
end

function Gifts.Make(deps: Deps)
	local system = {}
	local late: { [any]: Items } = {} -- o de ontem já entrou no save: falta contar para a pessoa

	-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function grown(data: any): boolean -- já terminou o tutorial
		return (tonumber(data.Tutorial) or 0) > Config.Tutorial.Steps
	end

	-- põe no save o que veio nesses presentes (quem chama já marcou) e conta para o resto do jogo
	local function pay(player: any, data: any, which: { number }): Items
		local items = Rules.Give(Config.Escape, data, which, Formulas.FarmIncome(data.Farm or 1))
		for _, item in items do
			if item.kind == "Money" then
				try("o placar", deps.Earned, player, item.amount)
			end
		end
		try("o State", deps.Push, player)
		return items
	end

	-- o save de hoje dele. As contas vêm antes de mexer: um erro nelas não dá nem tira nada
	local function today(player: any, data: any): (Rules.Save, boolean)
		local save, owed = Rules.Visit(data.Gifts, deps.Now(), deps.Played(player))
		local old = data.Gifts
		local turned = type(old) ~= "table" or old.Day ~= save.Day
		data.Gifts = save
		if #owed > 0 then
			late[player] = pay(player, data, owed)
		end
		return save, turned
	end

	function system.OnLoaded(player: any)
		local data = dataOf(player)
		if data then
			today(player, data)
		end
	end

	function system.Take(player: any, k: any): (boolean, any)
		if not deps.Allow(player) then
			return false, nil
		end
		local data = dataOf(player)
		if not data or not grown(data) then
			return false, nil
		end
		-- virou o dia com o dedo no botão: o de ontem entrou sozinho, e o pedido vale para os de hoje
		local save = today(player, data)
		if not Rules.Take(save, k, deps.Played(player) + C.Grace) then
			return false, if late[player] then "LATE" else nil -- "LATE": o de ontem acabou de entrar, e o aviso já vem (Tick)
		end
		local items = pay(player, data, { k })
		try("o registro", deps.Log, player, C.Event, k, nil)
		return true, { items = items, k = k }
	end

	-- só lê: a lista de ontem segue na tela até o laço trocar (Tick segundos, no máximo)
	function system.State(player: any): any
		local data = dataOf(player)
		if not data or not grown(data) or type(data.Gifts) ~= "table" then
			return nil
		end
		local save, now = Rules.Clean(data.Gifts), deps.Now()
		return {
			Since = now - Rules.Played(save, deps.Played(player)), Got = save.Got, Count = save.Count,
			Turn = MissionRules.NextAt(Config.Missions, now), Income = Formulas.FarmIncome(data.Farm or 1),
		}
	end

	function system.Tick(players: { any })
		for _, player in players do
			try("a virada do dia", function()
				local data = dataOf(player)
				if not data then
					return
				end
				local _, turned = today(player, data)
				if turned then
					deps.Push(player)
				end
				if late[player] and grown(data) and deps.Ready(player) then
					deps.Send(player, "GiftLate", { items = late[player] })
					late[player] = nil
				end
			end)
		end
	end

	function system.Forget(player: any)
		late[player] = nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- um erro dos presentes nunca atrapalha a entrada nem o State
local function safe(name: string): (...any) -> ...any
	return function(...)
		if not system then
			return nil
		end
		local ok, a, b = pcall(system[name], ...)
		if not ok then
			warn("[Gifts] " .. name .. " falhou:", a)
			return nil
		end
		return a, b
	end
end

Gifts.OnLoaded = safe("OnLoaded")
Gifts.State = safe("State")
Gifts.OnPlayerRemoving = safe("Forget")

function Gifts.Take(player: Player, k: any): (boolean, any)
	local ok, got = safe("Take")(player, k)
	return ok == true, got
end

function Gifts.Init()
	system = Gifts.Make({
		Now = os.time,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Played = function(player)
			return Registry.Data.PlayTimeNow(player)
		end,
		Ready = function(player)
			return player.Character ~= nil -- antes dele a tela da pessoa pode nem existir
		end,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "Gifts", C.Rate)
		end,
		Send = function(player, kind, data)
			Registry.Remotes.Event:FireClient(player, kind, data)
		end,
		Push = function(player)
			if Registry.Economy then
				Registry.Economy.Push(player)
			end
		end,
		Earned = function(player, money)
			if Registry.Ranking then
				Registry.Ranking.Earned(player, money)
			end
		end,
		Log = function(player, event, value, fields)
			if Registry.Analytics then
				Registry.Analytics.Log(player, event, value, fields)
			end
		end,
	})
	Registry.Remotes.Gifts.OnServerInvoke = Gifts.Take
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			try("o laço", system.Tick, Players:GetPlayers())
		end
	end)
end

return Gifts
