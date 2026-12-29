--[[
	Admin (servidor): o PAINEL DO DONO. O dono do jogo manda recado, bane, expulsa e dá VIP de presente; o selo DONO aparece no nome dele.
	  • quem é o dono: um número de conta só (OWNER, aqui embaixo). Ele não existe em mais nenhum lugar do jogo, nem na tela. O atributo GameOwner só
	    faz o botão aparecer: todo pedido é conferido aqui de novo pelo UserId, e quem não é o dono não recebe resposta nenhuma;
	  • o recado passa pelo filtro do Roblox antes de sair. Filtro fora do ar, ou qualquer palavra cortada: não sai, e o dono fica sabendo. Para todos os
	    servidores ele vai pelo MessagingService; a entrega de lá não é garantida;
	  • o banimento é o do Roblox (Players:BanAsync): vale para o jogo inteiro, com um motivo pronto (Shared/AdminRules), nunca texto digitado. O dono e
	    o dono do grupo nunca são banidos nem expulsos; sem saber quem é o dono do grupo, ninguém é banido;
	  • o VIP de presente mora numa DataStore só dele (AdminRules.Numbers.Store) e soma ao passe comprado no Game/Store. O save das pessoas não é tocado;
	  • o registro das últimas ações fica só na memória deste servidor. Nada disto vai para os números do jogo (Analytics).
	Não faz, de propósito: dar dinheiro, item ou nível, mexer em save e levar gente de um lugar para outro.
	  Admin.Make(deps)            - as regras, com o mundo de fora em deps (o admin_spec testa com um mundo falso)
	  Admin.OnLoaded(player)      - o save carregou: é o dono? tem VIP de presente? (pergunta uma vez, sem segurar a entrada)
	Remoto Admin: o dono manda ("Look" | "Say" | "Find" | "Vip" | "Kick" | "Ban" | "Unban" | "Seal", ...) e recebe
	  ("State", { People, Log, Seal }), ("Person", pessoa) e ("Done", deu certo?, chave do aviso?, args?), a resposta de cada pedido (menos do "Look")
	  Pessoa = { Id, Name, Display, Here, Vip = "Paid" | "Given" | nil, Safe = não se bane nem se expulsa }
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.AdminRules)
local Registry = require(script.Parent.Registry)

local OWNER = 9317657700 -- smurfzada27

local A = Rules.Numbers
local Admin = { Warn = warn :: (...any) -> () }

export type Deps = {
	Owner: number, -- o UserId do dono do jogo
	GroupOwner: () -> number, -- pergunta ao Roblox quem é o dono do grupo (pode dar erro)
	Allow: (player: any) -> boolean, -- a taxa de pedidos
	Reply: (player: any, kind: string, ...any) -> (), -- só para o dono
	People: () -> { any },
	PlayerById: (id: number) -> any?,
	Filter: (text: string, player: any) -> string, -- o filtro do Roblox (pode dar erro)
	Show: (text: string) -> (), -- o recado na tela de todos deste servidor
	Publish: (packet: any) -> (), -- para os outros servidores (pode dar erro)
	IdOf: (name: string) -> number, -- a conta que tem esse nome (dá erro se não existe)
	NameOf: (id: number) -> string,
	Ban: (config: any) -> (), -- Players:BanAsync (pode dar erro)
	Unban: (config: any) -> (),
	Kick: (player: any) -> (),
	Store: () -> any, -- a DataStore dos presentes (pode dar erro)
	Gift: (player: any, on: boolean, now: boolean) -> boolean, -- soma ou tira o VIP de presente de quem está aqui
	Whose: (player: any) -> string?, -- "Paid" | "Given" | nil
	Tell: (player: any, key: string) -> (), -- um aviso para quem ganhou ou perdeu o presente
	Mark: (player: any, open: boolean, seal: boolean) -> (), -- escreve no jogador quem abre o painel e quem tem o selo
	Now: () -> number,
	Clock: () -> number,
}

function Admin.Make(deps: Deps)
	local system = {}
	local log: { any } = {}
	local names: { [number]: string } = {} -- as contas que o painel já mostrou: só com elas se faz alguma coisa
	local seal = true
	local saidAt: { [string]: number } = {}
	local groupOwner: number? = nil

	-- chama o Roblox; um erro só avisa no Output, sem o nome de ninguém
	local function try(what: string, fn: (...any) -> ...any, ...: any): (boolean, any)
		local ok, result = pcall(fn, ...)
		if not ok then
			Admin.Warn("[Admin] " .. what .. " falhou:", result)
		end
		return ok, result
	end

	local function isOwner(player: any): boolean
		return player ~= nil and player.UserId == deps.Owner
	end

	local function groupOwnerId(): number?
		if not groupOwner then
			local ok, id = try("o dono do grupo", deps.GroupOwner)
			groupOwner = if ok then Rules.Id(id) else nil
		end
		return groupOwner
	end

	local function note(what: string, id: number?, extra: { [string]: any }?)
		local entry: { [string]: any } = extra or {}
		entry.What, entry.At, entry.Name = what, deps.Now(), if id then names[id] else nil
		Rules.Push(log, entry)
	end

	local function person(id: number, given: boolean?): any
		local player = deps.PlayerById(id)
		return {
			Id = id, Name = names[id], Display = if player then player.DisplayName else names[id], Here = player ~= nil,
			Vip = (if player then deps.Whose(player) else nil) or (if given then "Given" else nil),
			Safe = id == deps.Owner or id == groupOwner,
		}
	end

	local function look(player: any)
		local people = {}
		for _, other in deps.People() do
			names[other.UserId] = other.Name
			table.insert(people, person(other.UserId))
		end
		table.sort(people, function(a, b)
			return string.lower(a.Display) < string.lower(b.Display)
		end)
		deps.Reply(player, "State", { People = people, Log = log, Seal = seal })
	end

	-- a conta que o pedido diz: uma que o painel mostrou, e não a do dono do jogo nem a do dono do grupo
	local function target(id: any): (number?, string?)
		local who = Rules.Id(id)
		if not who or not names[who] then
			return nil, "ADM_FAIL"
		elseif who == deps.Owner then
			return nil, "ADM_SELF"
		end
		return who, nil
	end

	local function given(id: number): (boolean, boolean) -- (respondeu?, tem o presente?)
		local ok, value = try("ler o presente", function()
			return deps.Store():GetAsync(tostring(id))
		end)
		return ok, ok and type(value) == "table"
	end

	---------------------------------------------------------------------
	-- Os pedidos do painel. Cada um devolve: deu certo?, a chave do aviso e os args dele
	---------------------------------------------------------------------
	local actions: { [string]: (any, any, any, any) -> (boolean, string?, any?) } = {}

	function actions.Say(player: any, scope: any, text: any): (boolean, string?, any?)
		if scope ~= "Here" and scope ~= "All" then
			return false, "ADM_FAIL", nil
		end
		local clean, why = Rules.Clean(text)
		if not clean then
			return false, why, nil
		end
		local before, now = saidAt[scope], deps.Clock()
		if before and now - before < (if scope == "All" then A.AllEvery else A.SayEvery) then
			return false, "ADM_SAY_WAIT", nil
		end
		saidAt[scope] = now -- antes do filtro, que espera o Roblox: dois toques juntos não mandam dois
		local ok, safe = try("o filtro", deps.Filter, clean, player)
		if not ok or not Rules.Same(clean, safe) then
			saidAt[scope] = before
			return false, if ok then "ADM_FILTER_CUT" else "ADM_FILTER_DOWN", nil
		end
		if scope == "All" and not try("avisar os outros servidores", deps.Publish, { Kind = "Say", Text = safe }) then
			saidAt[scope] = before
			return false, "ADM_ALL_DOWN", nil
		end
		deps.Show(safe)
		note(scope, nil, { Text = safe })
		return true, "ADM_SAY_DONE", nil
	end

	function actions.Find(player: any, text: any): (boolean, string?, any?)
		local name = Rules.Name(text)
		if not name then
			return false, "ADM_NAME_BAD", nil
		end
		local found, id = pcall(deps.IdOf, name) -- sem essa conta, o Roblox responde com um erro
		local who = if found then Rules.Id(id) else nil
		if not who then
			return false, "ADM_NAME_NONE", nil
		end
		local ok, exact = pcall(deps.NameOf, who)
		names[who] = if ok and type(exact) == "string" then exact else name
		groupOwnerId() -- para o painel já mostrar que essa conta é protegida
		local _, has = given(who)
		deps.Reply(player, "Person", person(who, has))
		return true, nil, nil
	end

	function actions.Vip(player: any, id: any, on: any): (boolean, string?, any?)
		local who = Rules.Id(id)
		if not who or not names[who] or type(on) ~= "boolean" then
			return false, "ADM_FAIL", nil
		end
		local saved = try("guardar o presente", function()
			local store = deps.Store()
			if on then
				store:SetAsync(tostring(who), { By = deps.Owner, At = deps.Now() }, { who })
			else
				store:RemoveAsync(tostring(who))
			end
		end)
		if not saved then
			return false, "ADM_STORE_DOWN", nil
		end
		local other = deps.PlayerById(who)
		if other then
			system.Give(other, on)
		else
			try("avisar os outros servidores", deps.Publish, { Kind = "Vip", Id = who, On = on }) -- não chegou? Vale na próxima entrada dela
		end
		note(if on then "Vip" else "NoVip", who)
		deps.Reply(player, "Person", person(who, on))
		return true, if on then "ADM_VIP_DONE" else "ADM_NOVIP_DONE", { name = names[who] }
	end

	function actions.Kick(_: any, id: any): (boolean, string?, any?)
		local who, why = target(id)
		if not who then
			return false, why, nil
		elseif who == groupOwnerId() then
			return false, "ADM_GROUP_OWNER", nil
		end
		local other = deps.PlayerById(who)
		if not other then
			return false, "ADM_GONE", nil
		end
		if not try("expulsar", deps.Kick, other) then
			return false, "ADM_FAIL", nil
		end
		note("Kick", who)
		return true, "ADM_KICK_DONE", { name = names[who] }
	end

	function actions.Ban(_: any, id: any, span: any, reason: any): (boolean, string?, any?)
		local who, why = target(id)
		if not who then
			return false, why, nil
		end
		local config = Rules.Ban(who, span, reason)
		if not config then
			return false, "ADM_BAN_PICK", nil
		end
		local top = groupOwnerId()
		if not top then
			return false, "ADM_GROUP_DOWN", nil -- sem saber quem é o dono do grupo, melhor não banir ninguém
		elseif who == top then
			return false, "ADM_GROUP_OWNER", nil
		end
		if not try("banir", deps.Ban, config) then
			return false, "ADM_BAN_DOWN", nil
		end
		note("Ban", who, { Span = span, Why = reason })
		return true, "ADM_BAN_DONE", { name = names[who] }
	end

	function actions.Unban(_: any, id: any): (boolean, string?, any?)
		local who = Rules.Id(id)
		if not who or not names[who] then
			return false, "ADM_FAIL", nil
		end
		if not try("tirar o banimento", deps.Unban, { UserIds = { who }, ApplyToUniverse = true }) then
			return false, "ADM_BAN_DOWN", nil
		end
		note("Unban", who)
		return true, "ADM_UNBAN_DONE", { name = names[who] }
	end

	function actions.Seal(player: any, on: any): (boolean, string?, any?)
		if type(on) ~= "boolean" then
			return false, "ADM_FAIL", nil
		end
		seal = on
		deps.Mark(player, true, on)
		try("guardar o selo", function() -- para lembrar na próxima visita; se não guardar, vale só nesta
			deps.Store():SetAsync("Selo", { On = on })
		end)
		return true, nil, nil
	end

	-- um pedido chegou. Quem não é o dono não recebe resposta nenhuma
	function system.Request(player: any, action: any, a: any, b: any, c: any)
		if not isOwner(player) then
			return
		end
		local run = if type(action) == "string" then actions[action] else nil
		if action == "Look" then -- só olhar: vem o estado, sem "Done" (a tela pode estar esperando a resposta de outro pedido)
			if deps.Allow(player) then
				look(player)
			end
			return
		elseif not run then
			return
		elseif not deps.Allow(player) then
			deps.Reply(player, "Done", false, "ADM_SLOW")
			return
		end
		local ran, ok, key, args = pcall(run, player, a, b, c)
		if not ran then
			Admin.Warn("[Admin] o pedido " .. action .. " falhou:", ok)
			ok, key, args = false, "ADM_FAIL", nil
		end
		look(player)
		deps.Reply(player, "Done", ok, key, args)
	end

	---------------------------------------------------------------------
	-- O VIP de presente de quem está aqui, e o que chega dos outros servidores
	---------------------------------------------------------------------
	function system.Give(player: any, on: boolean)
		local before = deps.Whose(player)
		if deps.Gift(player, on, true) then
			local after = deps.Whose(player)
			if on and before == nil then
				deps.Tell(player, "ADM_VIP_GOT")
			elseif not on and after == nil then
				deps.Tell(player, "ADM_VIP_OVER")
			end
		end
	end

	function system.Heard(data: any)
		local packet = Rules.Packet(data)
		if not packet then
			return
		elseif packet.Kind == "Say" then
			deps.Show(packet.Text :: string)
		else
			local player = deps.PlayerById(packet.Id :: number)
			if player then
				system.Give(player, packet.On == true)
			end
		end
	end

	-- a entrada: `wait` roda o que espera o Roblox em outra linha, para não segurar a pessoa
	local RETRY = { 5, 20, 60, 180 } -- quanto esperar antes de cada nova tentativa (s)
	function system.Enter(player: any, wait: (() -> ()) -> ())
		if isOwner(player) then
			deps.Mark(player, true, false) -- o selo espera a resposta: quem o desligou não aparece com ele nem por um instante
			wait(function()
				local ok, saved = try("ler o selo", function()
					return deps.Store():GetAsync("Selo")
				end)
				seal = not (ok and type(saved) == "table" and saved.On == false)
				deps.Mark(player, true, seal)
				groupOwnerId() -- já fica sabido, para o painel mostrar a conta protegida
			end)
		end
		wait(function()
			local answered, has = given(player.UserId)
			for _, seconds in RETRY do -- o Roblox não respondeu: pergunta de novo daqui a pouco, senão o VIP dele não valeria nesta visita
				if answered then
					break
				end
				deps.Pause(seconds)
				if deps.PlayerById(player.UserId) ~= player then
					return
				end
				answered, has = given(player.UserId)
			end
			if has and deps.PlayerById(player.UserId) == player then -- (pode ter saído enquanto o Roblox respondia)
				deps.Gift(player, true, false)
			end
		end)
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

function Admin.OnLoaded(player: Player)
	if system then
		system.Enter(player, task.spawn)
	end
end

function Admin.Init()
	local Players = game:GetService("Players")
	local Messages = game:GetService("MessagingService")
	local Text = game:GetService("TextService")
	local Locale = require(ReplicatedStorage.Shared.Locale)
	local NameTag = require(script.Parent.NameTag)
	local Remotes, server = Registry.Remotes, game.JobId
	local store: any = nil

	local function show(text: string)
		Remotes.Event:FireAllClients("OwnerSay", { Text = text })
	end

	local made = Admin.Make({
		Owner = OWNER,
		GroupOwner = function()
			return game:GetService("GroupService"):GetGroupInfoAsync(Config.Club.Group).Owner.Id
		end,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "Admin", A.UseRate)
		end,
		Reply = function(player, kind, ...)
			if player.Parent then
				Remotes.Admin:FireClient(player, kind, ...)
			end
		end,
		People = function()
			return Players:GetPlayers()
		end,
		PlayerById = function(id)
			return Players:GetPlayerByUserId(id)
		end,
		Filter = function(text, player)
			return Text:FilterStringAsync(text, player.UserId, Enum.TextFilterContext.PublicChat):GetNonChatStringForBroadcastAsync()
		end,
		Show = show,
		Publish = function(packet)
			packet.From = server
			Messages:PublishAsync(A.Topic, packet)
		end,
		IdOf = function(name)
			return Players:GetUserIdFromNameAsync(name)
		end,
		NameOf = function(id)
			return Players:GetNameFromUserIdAsync(id)
		end,
		Ban = function(config)
			(Players :: any):BanAsync(config)
		end,
		Unban = function(config)
			(Players :: any):UnbanAsync(config)
		end,
		Kick = function(player)
			player:Kick(Locale.For(player, "ADM_KICKED"))
		end,
		Store = function()
			if not store then
				store = game:GetService("DataStoreService"):GetDataStore(A.Store)
			end
			return store
		end,
		Gift = function(player, on, now)
			return Registry.Store ~= nil and Registry.Store.Gift(player, "Vip", on, now)
		end,
		Whose = function(player)
			return if Registry.Store then Registry.Store.Whose(player, "Vip") else nil
		end,
		Tell = function(player, key)
			Remotes.NotifyPlayer(player, key, nil, if key == "ADM_VIP_GOT" then "good" else "info")
		end,
		Mark = function(player, open, seal)
			player:SetAttribute("GameOwner", if open then true else nil)
			player:SetAttribute("OwnerSeal", if seal then true else nil)
			task.spawn(NameTag.Paint, player)
		end,
		Now = os.time,
		Clock = os.clock,
		Pause = task.wait,
	})
	system = made
	Remotes.Admin.OnServerEvent:Connect(function(player: Player, action: any, a: any, b: any, c: any)
		made.Request(player, action, a, b, c)
	end)
	-- ouve os outros servidores (o recado daqui já apareceu aqui)
	task.spawn(function()
		for _ = 1, 5 do
			local ok, err = pcall(function()
				Messages:SubscribeAsync(A.Topic, function(message: any)
					local data = message.Data
					if type(data) == "table" and data.From ~= server then
						made.Heard(data)
					end
				end)
			end)
			if ok then
				return
			end
			Admin.Warn("[Admin] ouvir os outros servidores falhou:", err)
			task.wait(15)
		end
	end)
end

return Admin
