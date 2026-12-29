--[[
	Missions (servidor): as missões do dia e o cartão de 7 carimbos (Config.Missions; as contas no Shared/MissionRules).
	O dia, o que conta, o prêmio e quem pode receber são decididos aqui: a tela só pede. A marca de pago e o prêmio moram no mesmo save e
	mudam juntos, sem esperar nada no meio: um save nunca leva um sem o outro, e de dois pedidos juntos só o primeiro acha o prêmio livre.
	Só entra quem já terminou o tutorial, com o perfil carregado, que grava e que não está saindo (saveOf).
	  Missions.OnLoaded(player)             - a lista de hoje, na entrada (Main, depois do Tutorial). Nos outros dias quem olha é o laço
	  Missions.Count(player, tipo, quanto)  - o que o servidor viu: "Caixas" (Shops e Museum: o caixa, não o item da vitrine), "Melhorar"
	                                          (Economy: o que se compra na base). Uma missão nova só precisa chamar isto com o nome dela
	  Missions.Delivered(player, m, quanto) - a entrega na base (Carry): "Vitrine" e "Dinheiro". O que saiu da base de outro jogador não
	                                          conta: dois amigos roubariam um ao outro só para fechar a missão. O da casa de um vizinho que está
	                                          fora do jogo conta: é o jogo que paga, e cada um só pode ser invadido uma vez por dia
	  Missions.Run(player, segundos)        - "Esteira": correndo de verdade na esteira dela (Treadmill)
	  Missions.Chased(quem)                 - "Fuga": quem a polícia persegue agora, a cada passo dela (Police). Despistou quem ficou na
	                                          lista Escape.Chase s e continua fora dela há Escape.Clear s, de pé, com o mesmo personagem
	  Missions.Take(player, qual)           - o pedido da tela (Remotes.Missions): 1 a 3, "Kit" ou "Card" -> (ok, { items, stamp? }?)
	  Missions.State(player) / Card(player) - o que a tela mostra (Economy.Snapshot), ou nil: { Left, Kit, List, Days } e { Stamp, Income }.
	                                          Days = os carimbos do cartão, para a fila dos dias (nil no Natal)
	Virou o dia (meia-noite de Brasília): o prêmio pronto que ninguém pegou entra sozinho e vêm as três novas. A pessoa fica sabendo pelo
	Event "MissionLate" { items }; a missão que fica pronta manda o "MissionDone" { Kind, Goal, Money, Icon }.
	O cartão só abre depois do Natal (MissionRules.CanStamp): o presente do dia do Ladrão Noel e o dele nunca saem juntos.
	  Missions.Make(deps)                   - tudo isto com o relógio, o perfil e os envios de fora (o spec do Lune usa uns falsos)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local NatalRules = require(ReplicatedStorage.Shared.NatalRules)
local Rules = require(ReplicatedStorage.Shared.MissionRules)
local SpeedGate = require(ReplicatedStorage.Shared.SpeedGate)
local Registry = require(script.Parent.Registry)

local Missions = {}

local C = Config.Missions

type Items = { NatalRules.Item }
type Chase = { Since: number, Seen: number, Body: any, Failed: boolean }

export type Deps = {
	Now: () -> number, -- segundos Unix
	Clock: () -> number, -- segundos corridos (a fuga)
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Body: (player: any) -> any?, -- o personagem dele, se está de pé (no jogo, vivo e não nocauteado)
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
		warn("[Missions] " .. what .. " falhou:", err)
	end
end

function Missions.Make(deps: Deps)
	local system = {}

	local late: { [any]: Items } = {} -- o prêmio esquecido que já entrou no save: falta contar para a pessoa
	local steps: { [any]: number } = {} -- a fração de segundo que sobrou da esteira
	local chases: { [any]: Chase } = {}
	local lastDay = Rules.Day(C, deps.Now())

	-- o save de quem pode ter missões agora, ou nil
	local function saveOf(player: any): any
		local profile = deps.Profile(player)
		if not profile or profile.CanSave ~= true or profile.Final == true then
			return nil
		end
		return if (tonumber(profile.Data.Tutorial) or 0) > Config.Tutorial.Steps then profile.Data else nil
	end

	local function incomeOf(data: any): number
		return Formulas.FarmIncome(data.Farm or 1)
	end

	-- soma no save (quem chama já marcou como pago) e conta para o resto do jogo
	local function pay(player: any, data: any, prize: Rules.Prize): Items
		local gift = Rules.Give(C, Config.Escape, data, prize, incomeOf(data))
		if gift.Money > 0 then
			try("o placar", deps.Earned, player, gift.Money)
		end
		try("o State", deps.Push, player)
		return NatalRules.Items(gift)
	end

	-- o save com a lista de hoje, e se ela é nova. As contas da nova vêm antes de mexer no save: um erro nelas não dá nem tira nada
	local function today(player: any): (any, boolean)
		local data = saveOf(player)
		if not data then
			return nil, false
		end
		local day, old = Rules.Day(C, deps.Now()), data.Missions
		local usable = Rules.Usable(C, old, day)
		if usable and old.Day >= day then
			return data, false
		end
		local fresh = Rules.Next(C, day, data, incomeOf(data))
		local owed = if usable then Rules.Owed(C, old) else nil
		data.Missions = fresh
		steps[player] = nil
		if owed then
			late[player] = pay(player, data, owed)
		end
		return data, true
	end

	function system.OnLoaded(player: any)
		today(player)
	end

	function system.Count(player: any, kind: string, amount: number)
		local data = today(player)
		if not data or not Rules.Open(data.Missions.List, kind) then
			return
		end
		for _, i in Rules.Count(data.Missions.List, kind, amount) do
			try("o aviso", deps.Send, player, "MissionDone", {
				Kind = kind,
				Goal = data.Missions.List[i].Goal,
				Money = Rules.Money(C.PaySeconds, incomeOf(data)),
				Icon = Rules.Icon(kind, data.Weapons, SpeedGate.Kmh(data)),
			})
			try("o registro", deps.Log, player, Config.Analytics.MissionDone, 1, { kind = kind, zone = tostring(Rules.Zone(data.Weapons)) })
		end
		deps.Push(player)
	end

	function system.Delivered(player: any, m: any, amount: number)
		if m.Kind ~= "loot" and not (m.Kind == "shop" and m.ShopId) and not m.Neighbor then
			return
		end
		if m.Kind == "loot" then
			system.Count(player, "Vitrine", 1)
		end
		system.Count(player, "Dinheiro", amount)
	end

	function system.Run(player: any, seconds: number)
		local total = (steps[player] or 0) + seconds
		local whole = math.floor(total)
		steps[player] = total - whole
		if whole >= 1 then
			system.Count(player, "Esteira", whole)
		end
	end

	function system.Chased(set: { [any]: boolean })
		local now = deps.Clock()
		for player in set do
			local chase = chases[player]
			if not chase then
				chase = { Since = now, Seen = now, Body = deps.Body(player), Failed = false }
				chases[player] = chase
			end
			chase.Seen = now
		end
		for player, chase in chases do
			if chase.Body == nil or deps.Body(player) ~= chase.Body then
				chase.Failed = true -- caiu, ou voltou com outro personagem
			end
			if not set[player] and now - chase.Seen >= C.Escape.Clear then
				chases[player] = nil
				if not chase.Failed and chase.Seen - chase.Since >= C.Escape.Chase then
					try("a fuga", system.Count, player, "Fuga", 1)
					if Registry.Cards then -- a conta do desenho Fantasma
						Registry.Cards.Count(player, "Fuga")
					end
				end
			end
		end
	end

	function system.Take(player: any, which: any): (boolean, any)
		if not deps.Allow(player) then
			return false, nil
		end
		local data = today(player) -- virou o dia com o dedo no botão: o de ontem já entrou sozinho, e o pedido vale para a lista nova
		if not data then
			return false, nil
		end
		local state = data.Missions
		if which == "Card" then
			local now = deps.Now()
			if not Rules.CanStamp(C, Config.Natal, data.Card, now) then
				return false, nil
			end
			data.Card = Rules.Stamp(data.Card, Rules.Day(C, now))
			local stamp = data.Card.Stamp
			local items = pay(player, data, C.Card[stamp])
			try("o registro", deps.Log, player, Config.Analytics.DayCard, stamp, nil)
			return true, { items = items, stamp = stamp }
		elseif which == "Kit" then
			if Rules.Kit(state) ~= "ready" then
				return false, nil
			end
			state.Kit = true
			local items = pay(player, data, C.Kit)
			try("o registro", deps.Log, player, Config.Analytics.MissionKit, 1, nil)
			return true, { items = items }
		end
		local m = if type(which) == "number" then state.List[which] else nil
		if not m or m.Paid or m.Have < m.Goal then
			return false, nil
		end
		m.Paid = true
		return true, { items = pay(player, data, { Seconds = C.PaySeconds }) }
	end

	-- só lê: a lista de ontem segue na tela até o laço trocar (Tick segundos, no máximo)
	function system.State(player: any): any
		local data, now = saveOf(player), deps.Now()
		if not data or not Rules.Usable(C, data.Missions, Rules.Day(C, now)) then
			return nil
		end
		local money, list = Rules.Money(C.PaySeconds, incomeOf(data)), {}
		for i, m in data.Missions.List do
			list[i] = { Kind = m.Kind, Goal = m.Goal, Have = math.floor(m.Have), Paid = m.Paid, Money = money, Icon = Rules.Icon(m.Kind, data.Weapons, SpeedGate.Kmh(data)) }
		end
		return { Left = Rules.NextAt(C, now) - now, Kit = Rules.Kit(data.Missions), List = list, Days = Rules.Days(C, Config.Natal, data.Card, now) }
	end

	function system.Card(player: any): any
		local data = saveOf(player)
		if not data or not Rules.CanStamp(C, Config.Natal, data.Card, deps.Now()) then
			return nil
		end
		return { Stamp = Rules.Stamps(data.Card), Income = incomeOf(data) }
	end

	-- de tempos em tempos: a virada do dia (a lista e o cartão), quem acabou de terminar o tutorial e o aviso do prêmio esquecido, que
	-- espera o personagem: antes dele a tela da pessoa pode nem existir
	function system.Tick(players: { any })
		local day = Rules.Day(C, deps.Now())
		local turned = day ~= lastDay
		lastDay = day
		for _, player in players do
			try("a lista do dia", function()
				local _, new = today(player)
				if new or turned then
					deps.Push(player)
				end
				if late[player] and deps.Body(player) then
					deps.Send(player, "MissionLate", { items = late[player] })
					late[player] = nil
				end
			end)
		end
	end

	function system.Forget(player: any)
		late[player], steps[player], chases[player] = nil, nil, nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- os ganchos dos outros sistemas passam por aqui: um erro das missões nunca atrapalha o roubo, a compra nem a tela
local function safe(name: string): (...any) -> any
	return function(...)
		if not system then
			return nil
		end
		local ok, result = pcall(system[name], ...)
		if not ok then
			warn("[Missions] " .. name .. " falhou:", result)
			return nil
		end
		return result
	end
end

Missions.OnLoaded = safe("OnLoaded")
Missions.Count = safe("Count")
Missions.Delivered = safe("Delivered")
Missions.Run = safe("Run")
Missions.Chased = safe("Chased")
Missions.State = safe("State")
Missions.Card = safe("Card")
Missions.OnPlayerRemoving = safe("Forget")

function Missions.Take(player: Player, which: any): (boolean, any)
	if not system then
		return false, nil
	end
	local ok, paid, what = pcall(system.Take, player, which)
	if not ok then
		warn("[Missions] o pedido falhou:", paid)
		return false, nil
	end
	return paid, what
end

local function standing(player: Player): Model?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not player.Parent or not character or not humanoid or humanoid.Health <= 0 or character:GetAttribute("Knocked") == true then
		return nil
	end
	return character
end

function Missions.Init()
	system = Missions.Make({
		Now = os.time,
		Clock = os.clock,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Body = standing,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "Missions", C.Rate)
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
	Registry.Remotes.Missions.OnServerInvoke = Missions.Take
	task.spawn(function()
		while true do
			task.wait(C.Tick)
			try("o laço", system.Tick, Players:GetPlayers())
		end
	end)
end

return Missions
