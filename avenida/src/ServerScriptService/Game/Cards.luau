--[[
	Cards (servidor): o CARTÃO DO LADRÃO (Config.Card; as contas no Shared/CardRules). Quem roubou por último deixa a marca na plaquinha da porta.
	Quem rouba fica com o cartão no bolso até sair da loja: a menos de Throw.Reach da porta ele voa e gruda (Throw.Time s depois); saiu por outro
	lado (o bueiro, o tubo), ele só aparece. Caiu antes de sair, ou demorou mais que Throw.Wait: não tem cartão. A marca vale neste servidor, até
	alguém cobrir, e fica mesmo se a pessoa for embora.
	  Cards.Robbed(player, porta)      - o malote saiu (Shops.Robbed chama: passam por lá as 5 lojas, as 5 lojinhas, o Museu e o Banco)
	  Cards.Count(player, conta)       - soma 1 num contador dos desenhos (Config.Card.Styles, Count): o Hacker, a Missions (a fuga) e o Escape (o bueiro)
	  Cards.Delivered(player, m)       - a entrega na base (Carry): a que veio de uma loja, de noite, conta para o Gato
	  Cards.Pick(player, desenho)      - o pedido da tela (Remotes.Mark): ok, a chave do aviso. Os cartões dela que já estão na rua trocam junto
	  Cards.State(player)              - o que a tela mostra (Economy.Snapshot): { Style, Own, Have, Zones }
	  Cards.Next(player)               - o prêmio mais perto: { Zone? , Avenue, Left, Ids, Money? } (nil = as 12 já são dela; sem Money = os de hoje
	                                     já vieram todos)
	  Cards.Make(deps)                 - tudo isto com o relógio, as pessoas e os envios de fora (o cards_spec usa uns de mentira)
	A tela lê os atributos: em Workspace.Map.CardSpots.<porta>, Owner (o UserId), OwnerName, Style e, por último, Stick (a hora do servidor em que o
	cartão gruda: no futuro, ele está voando); na pasta, King (quem tem as 12: a moldura dourada; 0 = ninguém). Os recados vão pelo Event "Card":
	  { What = "Stuck", Shop, Marks, Total, Again?, Zone?, ZoneMoney?, Avenue?, AvenueMoney?, Next?, Quiet? }, { What = "Covered", Shop, Name } e
	  { What = "Style", Ids }
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CardRules = require(ReplicatedStorage.Shared.CardRules)
local Config = require(ReplicatedStorage.Shared.Config)
local DayCycle = require(ReplicatedStorage.Shared.DayCycle)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local SpeedGate = require(ReplicatedStorage.Shared.SpeedGate)
local Registry = require(script.Parent.Registry)

local Cards = {}

local C = Config.Card
local FROM_SHOP = { shop = true, loot = true } -- o Kind do malote que saiu de uma loja (o cofre de outra pessoa não conta)

export type Deps = {
	Clock: () -> number, -- a hora do servidor (a mesma que a tela lê)
	Now: () -> number, -- os.time: o dia dos prêmios
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Place: (player: any) -> (number?, number?), -- onde a pessoa está no chão (x, z), de pé; nil = caiu, ou está sem boneco
	Show: (id: string, who: CardRules.Who, stick: number?) -> (), -- os atributos da plaquinha; sem `stick`, só o desenho mudou
	King: (userId: number) -> (), -- quem tem as 12 (0 = ninguém)
	Find: (userId: number) -> any?, -- a pessoa, se ainda está neste servidor
	Pay: (player: any, money: number) -> (),
	Send: (player: any, data: any) -> (),
	Shout: (player: any, money: number) -> (), -- DONO DA AVENIDA: o servidor inteiro fica sabendo
	Log: (player: any, event: string, value: number) -> (),
	Push: (player: any) -> (), -- manda o State
	Night: () -> boolean,
}
type Fly = { Id: string, UserId: number, Name: string, At: number, Before: CardRules.Who?, Again: boolean, Zone: boolean, Avenue: boolean }

function Cards.Make(deps: Deps)
	local system = {}
	local owners: CardRules.Owners = {}
	local pending: { [any]: { Id: string, At: number } } = {} -- quem roubou e ainda não saiu
	local flying: { Fly } = {} -- os cartões no ar, na ordem em que grudam
	local told: { [any]: number } = {} -- a hora do último "cobriram a sua marca" de cada pessoa

	local function dataOf(player: any): any
		local profile = deps.Profile(player)
		return if profile and not profile.Final then profile.Data else nil
	end

	local function markOf(data: any): any
		if type(data.Mark) ~= "table" then
			data.Mark = { Style = C.Styles[1].Id, Own = {}, Counts = {}, Day = 0, Zones = 0 }
		end
		return data.Mark
	end

	local function learning(data: any): boolean
		return (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps
	end

	-- a pessoa saiu da loja: a porta passa a ser dela agora; o recado e o prêmio esperam o cartão grudar
	local function throw(player: any, id: string, stick: number)
		local data = dataOf(player)
		local zone = (CardRules.Door(id) :: CardRules.Door).Zone
		local mine = owners[id] ~= nil and owners[id].UserId == player.UserId
		local hadZone, hadAvenue = CardRules.King(owners, zone) == player.UserId, CardRules.King(owners) == player.UserId
		local who = { UserId = player.UserId, Name = player.DisplayName, Style = CardRules.Current(if data then data.Mark else nil) }
		local put = CardRules.Put(owners, id, who)
		table.insert(flying, {
			Id = id, UserId = who.UserId, Name = who.Name, At = stick, Before = if put then put.Before else nil, Again = mine, Zone = hadZone, Avenue = hadAvenue,
		})
		deps.Show(id, who, stick)
	end

	local function land(fly: Fly, now: number)
		deps.King(CardRules.King(owners) or 0)
		local victim = fly.Before and deps.Find(fly.Before.UserId)
		if victim and now - (told[victim] or -math.huge) >= C.Covered then
			told[victim] = now
			deps.Send(victim, { What = "Covered", Shop = fly.Id, Name = fly.Name })
		end
		local player = deps.Find(fly.UserId)
		if not player or owners[fly.Id].UserId ~= fly.UserId then
			return -- foi embora, ou alguém cobriu com o cartão ainda no ar
		end
		local data = dataOf(player)
		local news: any = { What = "Stuck", Shop = fly.Id, Marks = CardRules.Count(owners, fly.UserId), Total = CardRules.Total(), Again = fly.Again or nil }
		if data then
			local mark, day, income = markOf(data), CardRules.Day(deps.Now()), Formulas.FarmIncome(data.Farm or 1)
			local zone = (CardRules.Door(fly.Id) :: CardRules.Door).Zone
			local money = 0
			-- marcar e pagar no mesmo instante: um save no meio nunca grava um lado sem o outro
			if CardRules.King(owners, zone) == fly.UserId then
				news.ZoneMoney = CardRules.Pay(mark, day, zone, income)
				news.Zone = if news.ZoneMoney or not fly.Zone then zone else nil
				money += news.ZoneMoney or 0
			end
			if CardRules.King(owners) == fly.UserId then
				news.AvenueMoney = CardRules.Pay(mark, day, "Avenue", income)
				news.Avenue = if news.AvenueMoney or not fly.Avenue then true else nil
				money += news.AvenueMoney or 0
			end
			if money > 0 then
				deps.Pay(player, money)
			end
			if news.ZoneMoney then
				deps.Log(player, C.Events.Zone, zone)
			end
			if news.AvenueMoney then
				CardRules.Bump(mark, "Avenida", 1)
				deps.Log(player, C.Events.Avenue, news.AvenueMoney)
				deps.Shout(player, news.AvenueMoney)
			end
			news.Next = system.Next(player)
			news.Quiet = learning(data) or nil
			deps.Push(player)
		end
		deps.Send(player, news)
	end

	function system.Robbed(player: any, id: string)
		if CardRules.Counts()[id] then
			system.Count(player, id)
		end
		if CardRules.Door(id) then
			pending[player] = { Id = id, At = deps.Clock() }
		end
	end

	function system.Step()
		local now = deps.Clock()
		for player, wait in pending do
			local x, z = deps.Place(player)
			local how = if x and z then CardRules.When(CardRules.Door(wait.Id) :: CardRules.Door, x, z) else nil
			if not x or now - wait.At > C.Throw.Wait then
				pending[player] = nil
			elseif how then
				pending[player] = nil
				throw(player, wait.Id, if how == "throw" then now + C.Throw.Time else now)
			end
		end
		local n = 1
		while flying[n] do
			if now >= flying[n].At then
				land(table.remove(flying, n) :: Fly, now)
			else
				n += 1
			end
		end
	end

	function system.Count(player: any, key: string)
		local data = dataOf(player)
		if data then
			CardRules.Bump(markOf(data), key, 1)
		end
	end

	function system.Delivered(player: any, m: any)
		if FROM_SHOP[m.Kind] and m.ShopId ~= nil and deps.Night() then
			system.Count(player, "Noite")
		end
	end

	-- de tempos em tempos: os desenhos que ficaram prontos. Espera o boneco (antes dele a tela pode nem existir) e o fim do tutorial
	function system.Check(players: { any })
		for _, player in players do
			local data = dataOf(player)
			if data and not learning(data) and deps.Place(player) then
				markOf(data)
				local new = CardRules.Earned(data)
				if #new > 0 then
					deps.Push(player)
					deps.Send(player, { What = "Style", Ids = new })
					deps.Log(player, C.Events.Style, #new)
				end
			end
		end
	end

	function system.Pick(player: any, id: any): (boolean, string?)
		local data = dataOf(player)
		if not data then
			return false, nil
		end
		local ok, why = CardRules.Pick(markOf(data), id)
		if ok then
			for door, who in owners do
				if who.UserId == player.UserId and who.Style ~= id then
					who.Style = id
					deps.Show(door, who, nil)
				end
			end
			deps.Push(player)
		end
		return ok, why
	end

	function system.State(player: any): any
		local data = dataOf(player)
		return if data then CardRules.State(data, CardRules.Day(deps.Now())) else nil
	end

	function system.Next(player: any): any
		local data = dataOf(player)
		if not data then
			return nil
		end
		local day = CardRules.Day(deps.Now())
		local nxt: any = CardRules.Next(owners, player.UserId, data.Mark, day, data.Weapons, SpeedGate.Kmh(data))
		local what = if nxt then nxt.Zone or "Avenue" else nil
		if what and not CardRules.Paid(data.Mark, day, what) then -- já veio hoje: a tela não promete outro
			nxt.Money = CardRules.Worth(what, Formulas.FarmIncome(data.Farm or 1))
		end
		return nxt
	end

	function system.Forget(player: any)
		pending[player], told[player] = nil, nil
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- os ganchos dos outros sistemas passam por aqui: um erro do cartão nunca atrapalha o roubo, a entrega nem a tela
local function safe(name: string): (...any) -> ...any
	return function(...)
		if not system then
			return nil
		end
		local result = table.pack(pcall(system[name], ...))
		if not result[1] then
			warn("[Cards] " .. name .. " falhou:", result[2])
			return nil
		end
		return table.unpack(result, 2, result.n)
	end
end

Cards.Robbed = safe("Robbed")
Cards.Count = safe("Count")
Cards.Delivered = safe("Delivered")
Cards.Pick = safe("Pick")
Cards.State = safe("State")
Cards.Next = safe("Next")
Cards.OnPlayerRemoving = safe("Forget")

local function try(what: string, fn: (...any) -> ...any, ...: any)
	local ok, err = pcall(fn, ...)
	if not ok then
		warn("[Cards] " .. what .. " falhou:", err)
	end
end

-- a plaquinha de cada porta no mapa. Um mapa sem elas (o de uma versão antiga) ganha uns Models vazios, só para guardar de quem é
local spots: Instance? = nil
local function spotOf(id: string): Instance
	local folder = spots
	if not folder or not folder.Parent then
		local map = workspace:FindFirstChild("Map") or workspace
		folder = map:FindFirstChild("CardSpots")
		if not folder then
			folder = Instance.new("Folder")
			folder.Name = "CardSpots"
			folder.Parent = map
		end
		spots = folder
	end
	local spot = (folder :: Instance):FindFirstChild(id)
	if not spot then
		spot = Instance.new("Model")
		spot.Name = id
		spot.Parent = folder
	end
	return spot
end

function Cards.Init()
	local Players = game:GetService("Players") -- só aqui: o resto roda no Lune
	for _, door in CardRules.Doors() do
		spotOf(door.Id)
	end
	system = Cards.Make({
		Clock = function()
			return workspace:GetServerTimeNow()
		end,
		Now = os.time,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Place = function(player)
			local character = player.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			local humanoid = character and character:FindFirstChildOfClass("Humanoid")
			if player.Parent and root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 and character:GetAttribute("Knocked") ~= true then
				return root.Position.X, root.Position.Z
			end
			return nil, nil
		end,
		Show = function(id, who, stick)
			local spot = spotOf(id)
			spot:SetAttribute("Style", who.Style)
			spot:SetAttribute("OwnerName", who.Name)
			spot:SetAttribute("Owner", who.UserId)
			if stick then
				spot:SetAttribute("Stick", stick) -- por último: é ele que faz a tela jogar o cartão
			end
		end,
		King = function(userId)
			(spotOf(CardRules.Doors()[1].Id).Parent :: Instance):SetAttribute("King", userId)
		end,
		Find = function(userId)
			return Players:GetPlayerByUserId(userId)
		end,
		Pay = function(player, money)
			if Registry.Economy then
				try("o prêmio", Registry.Economy.AddWallet, player, money)
			end
			if Registry.Ranking then
				try("o ranking", Registry.Ranking.Earned, player, money)
			end
		end,
		Send = function(player, data)
			if player.Parent and Registry.Remotes then
				Registry.Remotes.Event:FireClient(player, "Card", data)
			end
		end,
		Shout = function(player, money)
			if Registry.Remotes then
				Registry.Remotes.NotifyAll("MARK_AVENUE_ALL", { name = player.DisplayName, amount = money }, "good")
			end
		end,
		Log = function(player, event, value)
			if Registry.Analytics then
				try("o registro", Registry.Analytics.Log, player, event, value)
			end
		end,
		Push = function(player)
			if Registry.Economy then
				try("o State", Registry.Economy.Push, player)
			end
		end,
		Night = function()
			return DayCycle.IsNight(DayCycle.ClockAt(workspace:GetServerTimeNow(), Config.DayCycle), Config.DayCycle)
		end,
	})
	Registry.Remotes.Mark.OnServerInvoke = function(player: Player, what: any, id: any)
		if what ~= "Style" or not Registry.RateLimit.Allow(player, "Mark", C.Rate) then
			return false, nil
		end
		return Cards.Pick(player, id)
	end
	task.spawn(function()
		while true do
			task.wait(C.Throw.Tick)
			try("o arremesso", system.Step)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(C.Check)
			try("a conta dos desenhos", system.Check, Players:GetPlayers())
		end
	end)
end

return Cards
