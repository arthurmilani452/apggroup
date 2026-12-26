--[[
	Friends (servidor): o CHAMAR AMIGO (Config.Friends; as contas no Shared/FriendRules). É aqui que se decide quem é amigo de quem e o que cada um ganha:
	a tela só abre a janela de convite do Roblox.
	  • entrou alguém: pergunta ao Roblox se ele é amigo de cada um que já está aqui (IsFriendsWithAsync). Amigo: os dois rendem mais nas lojas (Game/Bonus,
	    a conta "Friends") e a tela dos dois fica sabendo (Event "FriendHere" { id, name })
	  • veio por um convite e nunca terminou a lição: fica anotado quem chamou (save Friends). Quando ele termina, os biscoitos dele saem; os de quem chamou,
	    na primeira vez em que os dois estão no mesmo servidor (quase sempre na mesma hora). Event "FriendGift" { cookies, name, host }
	  Friends.OnLoaded(player)       - o save chegou
	  Friends.Count(player)          - quantos amigos dele estão aqui
	  Friends.State(player)          - { Ids } para o State: os UserId, na ordem em que chegaram
	  Friends.Make(deps)             - tudo isto com o relógio, o Roblox e os envios de fora (o spec do Lune usa uns falsos)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local LookRules = require(ReplicatedStorage.Shared.LookRules)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Rules = require(ReplicatedStorage.Shared.FriendRules)
local Registry = require(script.Parent.Registry)

local Friends = {}

local C = Config.Friends

export type Deps = {
	Now: () -> number, -- segundos Unix
	Wait: (seconds: number) -> (),
	Id: (player: any) -> number,
	Name: (player: any) -> string,
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Same: (a: any, b: any) -> boolean?, -- são amigos no Roblox? nil = ele não respondeu
	Invited: (player: any) -> any, -- o UserId de quem o chamou (GetJoinData), ou nil
	Ready: (player: any) -> boolean, -- já dá para mostrar um aviso para ele?
	Send: (player: any, kind: string, data: any) -> (),
	Push: (player: any) -> (),
	Log: (player: any, event: string, value: number) -> (),
}

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[Friends] " .. what .. " falhou:", err)
	end
end

function Friends.Make(deps: Deps)
	local system = {}
	local near: { [any]: { any } } = {} -- os amigos de cada um que estão aqui, na ordem em que chegaram

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function grown(data: any): boolean -- já terminou a lição
		return (tonumber(data.Tutorial) or 0) > Config.Tutorial.Steps
	end

	local function meet(a: any, b: any)
		table.insert(near[a], b)
		table.insert(near[b], a)
		for one, other in { [a] = b, [b] = a } do
			try("o State", deps.Push, one)
			try("o aviso", deps.Send, one, "FriendHere", { id = deps.Id(other), name = deps.Name(other) })
			try("o registro", deps.Log, one, C.Event, #near[one])
		end
	end

	-- pergunta ao Roblox (espera a resposta). Quem sai no meio disso some das contas
	local function ask(a: any, b: any)
		for turn = 1, C.Tries do
			local same = deps.Same(a, b)
			if not (near[a] and near[b]) then
				return
			elseif same ~= nil then
				if same and not table.find(near[a], b) then
					meet(a, b)
				end
				return
			end
			if turn < C.Tries then
				deps.Wait(C.Retry)
			end
		end
	end

	-- `spawn` roda cada pergunta sozinha (o spec roda uma depois da outra)
	function system.OnAdded(player: any, spawn: (fn: (...any) -> (), ...any) -> ...any)
		if near[player] then
			return
		end
		local others = {}
		for other in near do
			table.insert(others, other)
		end
		near[player] = {}
		for _, other in others do
			spawn(ask, player, other)
		end
	end

	function system.OnPlayerRemoving(player: any)
		local mine = near[player]
		near[player] = nil
		for _, other in mine or {} do
			local list = near[other]
			local at = list and table.find(list, player)
			if at then
				table.remove(list, at)
				try("o State", deps.Push, other)
			end
		end
	end

	function system.OnLoaded(player: any)
		local data = dataOf(player)
		if not data then
			return
		end
		local save = Rules.Clean(data.Friends)
		if Rules.Came(save, deps.Id(player), deps.Invited(player), not grown(data)) then
			data.Friends = save
		end
	end

	function system.Count(player: any): number
		return #(near[player] or {})
	end

	function system.Times(player: any, kind: string): number
		return if kind == "Rob" then Rules.Times(system.Count(player)) else 1
	end

	function system.State(player: any): any
		local ids = {}
		for i, other in near[player] or {} do
			ids[i] = deps.Id(other)
		end
		return { Ids = ids }
	end

	-- os biscoitos entram no save junto da marca de pago (quem chama já marcou)
	local function pay(player: any, data: any, name: string, host: boolean)
		local looks = LookRules.Clean(data.Looks)
		looks.Cookies += C.Cookies
		data.Looks = looks
		try("o State", deps.Push, player)
		try("o aviso", deps.Send, player, "FriendGift", { cookies = C.Cookies, name = name, host = host })
	end

	function system.Tick(players: { any })
		for _, player in players do
			try("o amigo novo", function()
				local data = dataOf(player)
				local save = data and Rules.Clean(data.Friends)
				if not (save and save.By ~= 0 and grown(data) and deps.Ready(player)) then
					return
				end
				local host: any = nil
				for _, other in players do
					if deps.Id(other) == save.By then
						host = other
					end
				end
				if Rules.Grew(save) then
					data.Friends = save
					pay(player, data, if host then deps.Name(host) else "", false)
					try("o registro", deps.Log, player, C.EventNew, 1)
				end
				local his = host and deps.Ready(host) and dataOf(host)
				if not (save.Owe and his and grown(his)) then
					return
				end
				local book = Rules.Clean(his.Friends)
				if Rules.Brought(book, MissionRules.Day(Config.Missions, deps.Now())) then
					save.Owe = false
					data.Friends, his.Friends = save, book
					pay(host, his, deps.Name(player), true)
				end
			end)
		end
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- um erro daqui nunca atrapalha a entrada, a entrega nem o State
local function safe(name: string): (...any) -> any
	return function(...)
		if not system then
			return nil
		end
		local ok, got = pcall(system[name], ...)
		if not ok then
			warn("[Friends] " .. name .. " falhou:", got)
			return nil
		end
		return got
	end
end

Friends.OnLoaded = safe("OnLoaded")
Friends.Count = safe("Count")
Friends.State = safe("State")
Friends.OnPlayerRemoving = safe("OnPlayerRemoving")

function Friends.Init()
	if not C.On then
		return
	end
	system = Friends.Make({
		Now = os.time,
		Wait = task.wait,
		Id = function(player)
			return player.UserId
		end,
		Name = function(player)
			return player.DisplayName
		end,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Same = function(a, b)
			local ok, same = pcall(a.IsFriendsWithAsync, a, b.UserId)
			return if ok then same == true else nil
		end,
		Invited = function(player)
			local ok, data = pcall(player.GetJoinData, player)
			return if ok and type(data) == "table" then data.ReferredByPlayerId else nil
		end,
		Ready = function(player)
			return player.Character ~= nil -- antes dele a tela da pessoa pode nem existir
		end,
		Send = function(player, kind, data)
			Registry.Remotes.Event:FireClient(player, kind, data)
		end,
		Push = function(player)
			if Registry.Economy then
				Registry.Economy.Push(player)
			end
		end,
		Log = function(player, event, value)
			if Registry.Analytics then
				Registry.Analytics.Log(player, event, value)
			end
		end,
	})
	if Registry.Bonus then
		Registry.Bonus.Add("Friends", system.Times)
	end
	local function added(player: Player)
		try("a chegada", system.OnAdded, player, task.spawn)
	end
	Players.PlayerAdded:Connect(added)
	for _, player in Players:GetPlayers() do
		added(player)
	end
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			try("o laço", system.Tick, Players:GetPlayers())
		end
	end)
end

return Friends
