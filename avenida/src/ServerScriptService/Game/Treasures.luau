--[[
	Treasures (servidor): os TESOUROS (as contas: Shared/TreasureRules; os números: Shared/TreasureBook; o desenho: StarterPlayerScripts/TreasureStand).
	O item de vitrine entregue vai sozinho para o mostruário da frente da base e rende dinheiro por segundo no cofre dela (o Economy soma). Outro jogador
	pode levar um: ele vai nas costas como qualquer malote (Carry, Kind = "treasure") e, entregue na base dele, é dele.
	  Treasures.OnDelivered(player, m)   - o Carry chama em cada entrega de loja ou vitrine: o recado da tela (TreasureRules.News mais First) ou nil
	  Treasures.Income(player)           - $ por segundo do mostruário, sem o bônus (o Economy põe)
	  Treasures.State(player)            - { Text, Income, Next } para o State
	  Treasures.Try(player, index)       - o botão LEVAR no mostruário do terreno index
	  Treasures.Arrived(player, m)       - o Carry: quem levou chegou em casa
	  Treasures.Back(m, player, motivo)  - o Carry: caiu, apanhou, demorou ou saiu. O tesouro nunca saiu do save do dono: só volta a aparecer
	  Treasures.OnPlot(index)            - o Built foi refeito: põe o botão de novo
	  Treasures.Make(deps)               - as mesmas regras com o relógio e o jogo de fora (o spec do Lune usa um falso)
	ATENÇÃO: enquanto alguém leva, o tesouro continua no save da vítima, marcado (Out). Só muda de dono na entrega, dos dois lados no mesmo instante. A vítima
	saiu do jogo no meio: ele fica com ela, e quem levava volta de mãos vazias.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Book = require(ReplicatedStorage.Shared.TreasureBook)
local LevelRules = require(ReplicatedStorage.Shared.LevelRules)
local Config = require(ReplicatedStorage.Shared.Config)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local Rules = require(ReplicatedStorage.Shared.TreasureRules)
local SpeedGate = require(ReplicatedStorage.Shared.SpeedGate)
local TrophyRules = require(ReplicatedStorage.Shared.TrophyRules)
local Registry = require(script.Parent.Registry)

local Treasures = {}

local S = Book.Steal

export type Deps = {
	Now: () -> number,
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Shield: (player: any) -> number, -- segundos do escudo de novato
	Friend: (player: any, owner: any) -> boolean, -- é da mesma quadrilha?
	Give: (player: any, m: any) -> (boolean, string?), -- põe nas costas (Carry.Give)
	Near: (player: any, owner: any) -> boolean, -- está na frente do mostruário?
	PlayerOf: (userId: number) -> any?,
	Changed: (player: any) -> (), -- o mostruário dele mudou: o atributo do terreno e o State
	Alarm: (owner: any, on: boolean, who: any?) -> (),
	Tell: (player: any, key: string, args: any?, kind: string) -> (),
	Event: (player: any, name: string, payload: any) -> (),
	Pay: (player: any, amount: number) -> (),
	Log: (player: any, event: string, value: number, fields: { [string]: string }?) -> (),
}

-- quanto os tesouros rendem: a parte deles na renda da base é sempre a mesma, então crescem com a máquina (LevelRules.Scale)
local function income(save: any, data: any): number
	return Rules.Income(save, data.House) * LevelRules.Scale(LevelRules.Level(data))
end

function Treasures.Make(deps: Deps)
	local system = {}
	local lastOf: { [any]: number } = {} -- vítima -> quando levaram o último dela

	local function dataOf(player: any): any
		local profile = deps.Profile(player)
		return if type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function grown(data: any): boolean -- já terminou a lição
		return (tonumber(data.Tutorial) or 0) > Config.Tutorial.Steps
	end

	-- o save em ordem. Quem já jogava antes dos tesouros estreia com os melhores da estante dele, uma vez só
	local function open(data: any): Rules.Save
		local save = Rules.Clean(data.Treasures)
		if not save.Given and type(data.Trophies) == "table" and type(data.Trophies.Items) == "table" and next(data.Trophies.Items) ~= nil then
			Rules.Fill(save, data.House, data.Trophies.Items)
			save.Given = true
		end
		data.Treasures = save
		return save
	end

	function system.OnLoaded(player: any)
		local data = dataOf(player)
		if not data then
			return
		end
		local save = open(data)
		for _, one in save.List do
			one.Out = nil -- o servidor de antes caiu com alguém levando: ele é do dono
		end
	end

	function system.Income(player: any): number
		local profile = deps.Profile(player)
		local data = if type(profile) == "table" then profile.Data else nil
		return if type(data) == "table" then income(data.Treasures, data) else 0
	end

	function system.State(player: any): any
		local data = dataOf(player)
		if not data or not Book.On then
			return nil
		end
		return {
			Text = Rules.Encode(data.Treasures, data.House),
			Slots = Rules.Slots(data.House),
			Income = income(data.Treasures, data),
			Times = LevelRules.Scale(LevelRules.Level(data)), -- quantas vezes o rendimento de cada um cresceu com a base (a tela mostra já com ele)
			Next = Rules.Next(data.Treasures, data.House, MissionRules.Zone(data.Weapons, SpeedGate.Kmh(data))), -- (a seta da rua leva até a loja dele: só onde a pessoa já pode roubar)
		}
	end

	local function put(player: any, data: any, item: any, finish: any): any
		local save = Rules.Clean(data.Treasures)
		local news: any = Rules.Put(save, data.House, item, finish)
		if news then
			data.Treasures = save
			news.Income = income(save, data)
			news.Rate, news.Gain = math.floor(news.Rate * LevelRules.Scale(LevelRules.Level(data)) + 0.5), math.floor(news.Gain * LevelRules.Scale(LevelRules.Level(data)) + 0.5)
			deps.Changed(player)
			deps.Log(player, Book.Event, news.Income, { item = news.Item })
		end
		return news
	end

	function system.OnDelivered(player: any, m: any): any
		local data = dataOf(player)
		if not data or not Book.On then
			return nil
		end
		local save = open(data)
		local item, finish = nil, 1
		if m.Kind == "loot" then
			item, finish = m.Item, TrophyRules.Finish[m.Shine] or 1
		elseif m.Kind == "shop" and not save.Given then
			item = Book.First -- a primeira entrega da vida: no meio do dinheiro veio um
		end
		if not item then
			return nil
		end
		local first = not save.Given
		save.Given = true
		local news = put(player, data, item, finish)
		if news then
			news.First = first
		end
		return news
	end

	---------------------------------------------------------------- levar o dos outros

	function system.Check(player: any, owner: any): (boolean, string?)
		local mine, data = dataOf(player), dataOf(owner)
		if not (mine and data) or player == owner or not deps.Near(player, owner) then
			return false, nil
		elseif not grown(mine) then
			return false, "TREASURE_LESSON"
		elseif deps.Friend(player, owner) then
			return false, "GANG_FRIEND"
		end
		return Rules.CanSteal({ Save = data.Treasures, House = data.House, Shield = deps.Shield(owner), Grown = grown(data), Last = lastOf[owner] }, deps.Now())
	end

	function system.Try(player: any, owner: any): (boolean, string?)
		local ok, why = system.Check(player, owner)
		if not ok then
			return false, why
		end
		local data = dataOf(owner)
		local save = Rules.Clean(data.Treasures)
		-- vai o segundo que mais rende: dói, mas o xodó da pessoa fica
		local one = save.List[math.min(2, #save.List)]
		local trophy = TrophyRules.Of(one.Item) :: TrophyRules.Trophy
		local gave, key = deps.Give(player, {
			Kind = "treasure", Amount = Rules.Rate(one.Item, one.Finish), Item = one.Item, Finish = one.Finish, ShopId = trophy.ShopId, Rarity = trophy.Rarity,
			Shine = if one.Finish == TrophyRules.Finish.Ouro then "Ouro" elseif one.Finish == TrophyRules.Finish.ArcoIris then "ArcoIris" else nil,
			VictimId = owner.UserId, Load = S.Load, Plain = true,
		})
		if not gave then
			return false, key
		end
		one.Out = true
		data.Treasures = save
		lastOf[owner] = deps.Now()
		deps.Changed(owner)
		deps.Alarm(owner, true, player)
		deps.Tell(owner, "TREASURE_THIEF", { who = player.DisplayName, item = one.Item }, "bad")
		deps.Event(player, "TreasureTaken", { item = one.Item, finish = one.Finish, owner = owner.DisplayName })
		return true, nil
	end

	-- o marcado do dono, se ele ainda está aqui
	local function held(m: any): (any, any, any, any)
		local owner = deps.PlayerOf(m.VictimId)
		local data = if owner then dataOf(owner) else nil
		if not data then
			return nil, nil, nil, nil
		end
		local save = Rules.Clean(data.Treasures)
		for _, one in save.List do
			if one.Out and one.Item == m.Item and one.Finish == m.Finish then
				return owner, data, save, one
			end
		end
		return owner, data, save, nil
	end

	function system.Back(m: any, player: any, reason: string)
		local owner, data, save, one = held(m)
		if one then
			one.Out = nil
			data.Treasures = save
			deps.Changed(owner)
			deps.Alarm(owner, false)
			deps.Tell(owner, "TREASURE_BACK", { item = m.Item }, "good")
		end
		if reason ~= "left" then
			deps.Tell(player, "TREASURE_LOST", { item = m.Item }, "bad")
		end
	end

	function system.Arrived(player: any, m: any)
		local owner, data, save, one = held(m)
		local mine = dataOf(player)
		if not one or not mine then
			deps.Tell(player, "TREASURE_LOST", { item = m.Item }, "bad") -- o dono foi embora com ele
			return
		end
		Rules.Remove(save, m.Item, m.Finish)
		data.Treasures = save
		deps.Changed(owner)
		deps.Alarm(owner, false)
		deps.Tell(owner, "TREASURE_GONE", { who = player.DisplayName, item = m.Item }, "bad")
		open(mine).Given = true
		local news = put(player, mine, m.Item, m.Finish)
		local cash = 0
		if not news then -- os dele são todos melhores: vira dinheiro
			cash = math.floor(Rules.Rate(m.Item, m.Finish) * LevelRules.Scale(LevelRules.Level(mine)) * S.Cash + 0.5) -- (o que ele renderia na base dele, como na placa)
			deps.Pay(player, cash)
		end
		deps.Event(player, "TreasureStolen", { item = m.Item, finish = m.Finish, owner = owner.DisplayName, news = news, cash = cash })
		deps.Log(player, Book.EventStolen, Rules.Rate(m.Item, m.Finish), { item = m.Item })
	end

	function system.OnPlayerRemoving(player: any)
		lastOf[player] = nil
		local data = dataOf(player)
		if data and type(data.Treasures) == "table" then
			local save = Rules.Clean(data.Treasures)
			for _, one in save.List do
				one.Out = nil -- ele sai do jogo com tudo o que é dele
			end
			data.Treasures = save
		end
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local system: any = nil

-- um erro daqui nunca atrapalha a entrega, a renda, a saída nem o State
local function safe(name: string, otherwise: any?): (...any) -> ...any
	return function(...)
		if not system then
			return otherwise
		end
		local ok, got, more = pcall(system[name], ...)
		if not ok then
			warn("[Treasures] " .. name .. " falhou:", got)
			return otherwise
		end
		return got, more
	end
end

Treasures.OnLoaded = safe("OnLoaded")
Treasures.OnDelivered = safe("OnDelivered")
Treasures.Income = safe("Income", 0)
Treasures.State = safe("State")
Treasures.Back = safe("Back")
Treasures.Arrived = safe("Arrived")
Treasures.OnPlayerRemoving = safe("OnPlayerRemoving")
Treasures.Try = safe("Try", false)

local function standOf(owner: any): BasePart?
	local plot = Registry.Plots.Of(owner)
	local built = plot and plot:FindFirstChild("Built")
	local stand = built and built:FindFirstChild("Treasures")
	local anchor = stand and stand:FindFirstChild("Anchor")
	return if anchor and anchor:IsA("BasePart") then anchor else nil
end

function Treasures.OnPlot(player: Player)
	local index = Registry.Plots.IndexOf(player)
	local anchor = standOf(player)
	if not system or not index or not anchor or anchor:FindFirstChild("TakePrompt") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "TakePrompt"
	prompt:SetAttribute("For", "Invader")
	prompt:SetAttribute("PlotIndex", index)
	prompt:SetAttribute("ActionKey", "PROMPT_TREASURE")
	prompt:SetAttribute("ObjectKey", "PROMPT_TREASURE_AT")
	prompt.ActionText, prompt.ObjectText = "Levar", "Tesouro"
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = S.Hold, S.Prompt, false
	local since: { [Player]: number } = {} -- quem está segurando, desde quando: o tempo é conferido aqui também
	prompt.PromptButtonHoldBegan:Connect(function(who: Player)
		since[who] = os.clock()
	end)
	prompt.PromptButtonHoldEnded:Connect(function(who: Player)
		task.defer(function()
			since[who] = nil
		end)
	end)
	prompt.Triggered:Connect(function(who: Player)
		local from = since[who]
		since[who] = nil
		if not from or os.clock() - from < S.Hold * Config.Invasion.HoldTolerance or not Registry.RateLimit.Allow(who, "Treasures", Book.Rate) then
			return
		end
		local ok, why = Treasures.Try(who, player)
		if not ok and why then
			Registry.Remotes.NotifyPlayer(who, why, {}, "bad")
		end
	end)
	prompt.Parent = anchor
end

function Treasures.Init()
	if not Book.On then
		return
	end
	system = Treasures.Make({
		Now = os.clock,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Shield = function(player)
			return if Registry.Invasion then Registry.Invasion.ShieldLeft(player) else 0
		end,
		Friend = function(player, owner)
			return Registry.Gangs ~= nil and Registry.Gangs.Same(player, owner)
		end,
		Give = function(player, m)
			return Registry.Carry.Give(player, m)
		end,
		Near = function(player, owner)
			local anchor = standOf(owner)
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			-- do lado de dentro do muro: quem segura o botão pela grade não leva
			local plot = Registry.Plots.Of(owner)
			return anchor ~= nil and root ~= nil and (root.Position - anchor.Position).Magnitude <= S.Prompt + S.Slack
				and plot ~= nil and Registry.Plots.IsInside(player, plot, true)
		end,
		PlayerOf = function(userId)
			return Registry.Carry.PlayerOf(userId)
		end,
		Changed = function(player)
			if Registry.Plots then
				Registry.Plots.SetSignAttributes(player)
			end
			if Registry.Economy then
				Registry.Economy.Push(player)
			end
		end,
		Alarm = function(owner, on, who)
			if Registry.Invasion then
				Registry.Invasion.RivalAlarm(owner, if who then who.DisplayName else "", on)
			end
		end,
		Tell = function(player, key, args, kind)
			if player.Parent then
				Registry.Remotes.NotifyPlayer(player, key, { who = args and args.who, loot = args and args.item }, kind) -- loot = o nome do item: a tela traduz
			end
		end,
		Event = function(player, name, payload)
			Registry.Remotes.Event:FireClient(player, name, payload)
		end,
		Pay = function(player, amount)
			Registry.Economy.AddWallet(player, amount)
		end,
		Log = function(player, event, value, fields)
			if Registry.Analytics then
				Registry.Analytics.Log(player, event, value, fields)
			end
		end,
	})
end

return Treasures
