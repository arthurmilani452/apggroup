--[[
	DailyCode (servidor): a SENHA DO DIA do BARÃO TOUCINHO, o porco-cofre da praça (Config.DailyCode; as contas no Shared/CodeRules).
	A senha é a mesma no mundo inteiro: desde o dia Config.DailyCode.From ela sai da data (CodeRules.OfDay, a conta que o robô do Discord também faz). Num
	dia de sorteio, o primeiro servidor grava a dele no DataStore e os outros leem. A tela só recebe as cores de cada palpite; a senha, só depois do fim.
	  DailyCode.Init()                 - o botão do porco, o dia, o placar do mundo e o RemoteFunction DailyCode
	  DailyCode.State(player)          - o CodeRules.State para o Economy.Snapshot (nil antes de o save carregar)
	  DailyCode.Try(player, day, list) - um palpite: { Ok, Why?, Result?, Money?, State } (Result = o do CodeRules.Try; Money = quanto o porco espirra)
	  DailyCode.Make(deps)             - as regras com o DataStore, o relógio e a gente de fora (o code_spec usa falsos)
	O DataStore (Store, uma chave por dia) guarda { Code, Opened }. Leu uma vez, este servidor não pergunta mais naquele dia. Não deu: segue sozinho
	(Own), sem o placar do mundo, até a rede voltar. Num dia de sorteio, a que já está lá vale mais que a daqui, mas só troca enquanto ninguém daqui
	tentou; num dia da conta, a da data vale mais que a de lá (um teste ou uma versão antiga podem ter gravado outra), e o placar continua.
	O prêmio são moedas de verdade no chão (Game/NoteRain), e cada dólar é pago uma vez: a tentativa entra no save antes de tudo, o que a pessoa não
	pega fica anotado aqui (owed) e vai para a carteira quando a chuva acaba, quando ela sai ou quando o servidor fecha.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local MissionRules = require(ReplicatedStorage.Shared.MissionRules)
local NoteRules = require(ReplicatedStorage.Shared.NoteRules)
local Rules = require(ReplicatedStorage.Shared.CodeRules)
local Registry = require(script.Parent.Registry)

local DailyCode = { Warn = warn :: (...any) -> () } -- o teste troca o aviso

local C = Config.DailyCode
local CLOSE_TRIES, CLOSE_GAP = 3, 1 -- fechando, não tem próxima volta: tenta de novo algumas vezes (s)

export type Deps = {
	Store: () -> any, -- o DataStore da senha (pode dar erro)
	Now: () -> number,
	Rand: () -> number, -- sem semente
	Wait: (seconds: number) -> (), Later: (seconds: number, fn: () -> ()) -> (), -- numa thread à parte, depois de tanto
	Profile: (player: any) -> any?,
	Allow: (player: any) -> boolean,
	Refuse: (player: any) -> string?, -- por que esta pessoa não pode tentar agora (longe, com malote...)
	Pay: (player: any, amount: number) -> number, -- o dinheiro com o bônus dela
	Rain: (player: any, coins: { number }, gold: number, got: (amount: number) -> ()) -> boolean, -- espirra as moedas; false = não deu
	Give: (player: any, amount: number) -> (), -- o resto da chuva, direto na carteira
	Paid: (player: any) -> (), -- recebeu tudo: gravar o save
	Done: (player: any, result: Rules.Result, money: number) -> (), -- a tentativa já está no save: placar, aviso e State
	Turned: () -> (), -- o dia virou ou a senha chegou: a tela de todo mundo
	Known: ((day: number, code: string) -> ())?, -- a senha do mundo para este dia: o recado do Discord (Game/DiscordInfo)
}
-- a senha de um dia neste servidor. Own = ainda não falou com o mundo; Used = alguém daqui já tentou; Opened = a última conta do mundo; Add = os daqui que ainda
-- não foram somados lá
type Today = { Day: number, Code: string?, Own: boolean, Used: boolean, Opened: number?, Add: number }

function DailyCode.Make(deps: Deps)
	local system = {}
	local today: Today
	local owed: { [any]: { { Left: number } } } = {} -- o que cada chuva de cada um ainda não pagou
	local pending = 0

	local function dataOf(player: any): any?
		local profile = deps.Profile(player)
		return if profile and profile.CanSave == true and profile.Final ~= true then profile.Data else nil
	end

	local function after(what: string, fn: (...any) -> ...any, ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			DailyCode.Warn("[DailyCode] " .. what .. " falhou:", err)
		end
	end

	---------------------------------------------------------------------
	-- A senha do dia
	---------------------------------------------------------------------

	local function fresh(day: number): string
		return if Rules.Fixed(day) then Rules.OfDay(day) else Rules.Draw(deps.Rand)
	end

	-- lê a do mundo, ou grava a primeira. O UpdateAsync chama a função de novo se outro servidor gravou no meio: vale a última resposta
	local function read(mine: Today): boolean
		local first = { Code = fresh(mine.Day), Opened = 0 }
		local found: any = nil
		local ok, err = pcall(function()
			deps.Store():UpdateAsync(Rules.Key(mine.Day), function(old: any): any
				if type(old) == "table" and Rules.Is(old.Code) then
					if Rules.Fixed(mine.Day) and old.Code ~= first.Code then
						found = { Code = first.Code, Opened = old.Opened } -- não é a da data: conserta, sem perder o placar
						return found
					end
					found = old
					return nil -- já tem: não grava
				end
				found = first
				return first
			end)
		end)
		if not ok or not found then
			DailyCode.Warn("[DailyCode] a senha de " .. Rules.Key(mine.Day) .. " não veio:", err)
			return false
		end
		if mine.Used and found.Code ~= mine.Code then
			return false -- alguém daqui já tentou com outra: a daqui fica até a meia-noite
		end
		mine.Code, mine.Own, mine.Opened = found.Code, false, math.max(0, math.floor(tonumber(found.Opened) or 0))
		if deps.Known then
			after("o recado do Discord", deps.Known, mine.Day, found.Code)
		end
		return true
	end

	local function load(mine: Today)
		pending += 1
		for try = 0, #C.Again do
			if try > 0 then
				deps.Wait(C.Again[try])
			end
			if today ~= mine or read(mine) then
				break
			end
		end
		pending -= 1
		if today == mine and not mine.Code then
			mine.Code, mine.Own = fresh(mine.Day), true
			DailyCode.Warn("[DailyCode] sem DataStore: por enquanto este servidor segue sem o placar do mundo")
		end
		if today == mine then
			after("a senha nova", deps.Turned)
		end
	end

	-- soma no mundo os que abriram aqui; sem ninguém para somar, só olha a conta. Falhou: guarda para a próxima e a linha some da tela
	local function flush(mine: Today): boolean
		if mine.Own or not mine.Code then
			return true
		end
		local add, count = mine.Add, nil :: number?
		mine.Add = 0
		local ok, err = pcall(function()
			local store, key = deps.Store(), Rules.Key(mine.Day)
			if add == 0 then
				local now = store:GetAsync(key)
				count = if type(now) == "table" then tonumber(now.Opened) else nil
				return
			end
			store:UpdateAsync(key, function(old: any): any
				if type(old) ~= "table" or not Rules.Is(old.Code) then
					count = nil
					return nil
				end
				local total = math.max(0, math.floor(tonumber(old.Opened) or 0)) + add
				count = total
				return { Code = if Rules.Fixed(mine.Day) then mine.Code else old.Code, Opened = total }
			end)
		end)
		if ok and count then
			mine.Opened = count
			return true
		end
		mine.Add += add
		mine.Opened = nil
		if not ok then
			DailyCode.Warn("[DailyCode] o placar do mundo não gravou:", err)
		end
		return false
	end

	local function last(mine: Today) -- não vai ter outra volta (o dia virou, ou o servidor fecha): insiste um pouco
		if mine.Add == 0 or (mine.Own and not Rules.Fixed(mine.Day)) then
			return
		end
		pending += 1
		for try = 1, CLOSE_TRIES do
			if (not mine.Own or read(mine)) and flush(mine) then
				break
			elseif try < CLOSE_TRIES then
				deps.Wait(CLOSE_GAP)
			end
		end
		pending -= 1
	end

	-- começa o dia de agora, se ainda não é o que está valendo
	function system.Turn(): boolean
		local day = Rules.Day(deps.Now())
		if today and today.Day == day then
			return false
		end
		local old, mine = today, { Day = day, Code = nil, Own = false, Used = false, Opened = nil, Add = 0 } :: Today
		today = mine
		deps.Later(0, function()
			load(mine)
		end)
		if old then
			deps.Later(0, function()
				last(old)
			end)
			after("o dia novo", deps.Turned)
		end
		return true
	end

	function system.Flush()
		local mine = today
		if mine.Own then
			if not mine.Code or (mine.Used and not Rules.Fixed(mine.Day)) then
				return
			end
			if not read(mine) then
				return
			end
			after("a senha do mundo", deps.Turned) -- o DataStore voltou: agora é a do mundo
			if mine.Add == 0 then
				return
			end
		end
		flush(mine)
	end

	function system.Close()
		last(today)
	end

	function system.Pending(): number
		return pending
	end

	local function world(): number?
		return if today.Opened and not today.Own then today.Opened + today.Add else nil
	end

	---------------------------------------------------------------------
	-- A pessoa
	---------------------------------------------------------------------

	function system.State(player: any): Rules.State?
		local data = dataOf(player)
		if not data then
			return nil
		end
		system.Turn()
		return Rules.State(if type(data.Code) == "table" then data.Code else {}, today.Day, today.Code, deps.Now(), world())
	end

	-- o que a chuva não pagou vai para a carteira. Uma vez só: a conta sai da lista antes do dinheiro
	local function settle(player: any, debt: { Left: number }, leaving: boolean?)
		local list = owed[player]
		local at = if list then table.find(list, debt) else nil
		if not at then
			return
		end
		table.remove(list, at)
		if #list == 0 then
			owed[player] = nil
		end
		if debt.Left > 0 then
			after("o resto das moedas", deps.Give, player, debt.Left)
		end
		if not leaving then -- quem está saindo é gravado logo em seguida
			after("o save do prêmio", deps.Paid, player)
		end
	end

	local function pay(player: any, result: Rules.Result, data: any): number
		local income, zone = Formulas.FarmIncome(data.Farm), MissionRules.Zone(data.Weapons)
		local base = deps.Pay(player, Rules.Money(result.Minutes, income, zone))
		local extra = if result.Extra > 0 then deps.Pay(player, Rules.Money(result.Extra, income, zone)) else 0
		local rain, gold = C.Rain, if result.Extra > 0 then C.Rain.Gold else 0
		local coins = NoteRules.Split(base, if result.Won then rain.Coins - gold else rain.Lost)
		if gold > 0 then
			table.move(NoteRules.Split(extra, gold), 1, gold, #coins + 1, coins)
		end
		local debt = { Left = base + extra }
		owed[player] = owed[player] or {}
		table.insert(owed[player], debt)
		deps.Later(if result.Won then rain.Delay else rain.LostDelay, function() -- na hora do espirro na tela dela
			if not (owed[player] and table.find(owed[player], debt)) then
				return -- já saiu, e já recebeu
			end
			local ok, rained = pcall(deps.Rain, player, coins, gold, function(amount)
				debt.Left = math.max(0, debt.Left - amount)
				if debt.Left <= 0 then
					settle(player, debt) -- pegou a última: grava já
				end
			end)
			if not ok then
				DailyCode.Warn("[DailyCode] a chuva de moedas falhou:", rained)
			end
			deps.Later(if ok and rained then rain.Seconds + 1 else 0, function()
				settle(player, debt)
			end)
		end)
		return debt.Left
	end

	function system.Try(player: any, day: any, list: any): any
		if not deps.Allow(player) then
			return nil
		end
		local data = dataOf(player)
		if not data then
			return nil
		end
		system.Turn()
		local function no(why: string?): any
			return { Ok = false, Why = why, State = system.State(player) }
		end
		local why = if (tonumber(data.Tutorial) or 0) <= Config.Tutorial.Steps then "CODE_NO_TUTORIAL" else deps.Refuse(player)
		if why then
			return no(why)
		end
		local mine = today
		local guess = Rules.Clean(list)
		if day ~= mine.Day then
			return no("CODE_CHANGED") -- virou a meia-noite com a tela aberta: ninguém perde a tentativa
		elseif not mine.Code then
			return no("CODE_WAIT")
		elseif not guess then
			return no(nil)
		end
		if type(data.Code) ~= "table" then
			data.Code = {}
		end
		-- daqui até o pay nada espera: de dois pedidos juntos, só o primeiro acha o cofre fechado
		Rules.Start(data.Code, mine.Day)
		local result, reason = Rules.Try(data.Code, mine.Day, mine.Code :: string, guess)
		if not result then
			return no(if reason == "Same" then "CODE_SAME" else nil)
		end
		mine.Used = true
		local money = 0
		if result.Over then
			if result.Won then
				mine.Add += 1
			end
			money = pay(player, result, data)
		end
		after("o depois da tentativa", deps.Done, player, result, money)
		return { Ok = true, Result = result, Money = money, State = system.State(player) }
	end

	function system.OnPlayerRemoving(player: any)
		for _, debt in table.clone(owed[player] or {}) do
			settle(player, debt, true)
		end
	end

	function system.SettleAll() -- o servidor fechando
		for player in table.clone(owed) do
			system.OnPlayerRemoving(player)
		end
	end

	return system
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

DailyCode.StoreSuffix = "" -- no Studio e nas conferências, "_check": o dia de verdade nunca é tocado por um teste

local anchor: BasePart? = nil -- a âncora do porco (builder/porco.py): o pé dele no chão, com a frente para o meio da praça
local spot: Attachment? = nil -- o botão, na frente dele: a distância conta daqui
local system: any = nil

local function near(player: Player): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not (spot and character and root and root:IsA("BasePart") and humanoid) or humanoid.Health <= 0 or character:GetAttribute("Knocked") == true then
		return false
	end
	return (root.Position - spot.WorldPosition).Magnitude <= C.PromptDistance + Config.Economy.DistanceSlack
end

local function refuse(player: Player): string?
	if not near(player) then
		return "CODE_NO_FAR"
	elseif Registry.Carry and Registry.Carry.IsCarrying(player) then
		return "CODE_NO_CARRYING"
	elseif player:GetAttribute("Chased") == true then
		return "CODE_NO_CHASED"
	end
	return nil
end

-- as moedas caem na frente do porco, só onde dá para andar: nem embaixo dele, nem dentro do chafariz ou do enfeite do mês
local function rain(player: Player, coins: { number }, gold: number, got: (amount: number) -> ()): boolean
	local foot = anchor
	if not (foot and Registry.NoteRain) then
		return false
	end
	local R = C.Rain
	local at = foot.CFrame
	local front, mouth = (at * CFrame.new(0, 0, -R.Ahead)).Position, (at * CFrame.new(R.From[1], R.From[2], R.From[3])).Position
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace:FindFirstChild("Map") :: Instance }
	params.RespectCanCollide = true
	local points = NoteRules.Spread({
		X = front.X, Z = front.Z, Count = #coins, Inner = R.Inner, Outer = R.Outer, Gap = R.Gap, Seed = player.UserId % 97,
		Free = function(x: number, z: number): boolean
			if at:PointToObjectSpace(Vector3.new(x, at.Y, z)).Z > -R.Clear then
				return false
			end
			local hit = workspace:Raycast(Vector3.new(x, at.Y + 12, z), Vector3.new(0, -16, 0), params)
			return hit ~= nil and hit.Position.Y < at.Y + R.Flat
		end,
	})
	return Registry.NoteRain.Drop(player, {
		Points = points, Values = coins, Gold = gold, From = mouth, Seconds = R.Seconds, Floor = at.Y, Keep = true, Look = "Coin", Got = got,
	}) ~= nil
end

local function each(fn: (player: Player) -> ())
	for _, player in game:GetService("Players"):GetPlayers() do
		local ok, err = pcall(fn, player)
		if not ok then
			DailyCode.Warn("[DailyCode]", err)
		end
	end
end

local function start()
	system = DailyCode.Make({
		Store = function()
			return game:GetService("DataStoreService"):GetDataStore(C.Store .. DailyCode.StoreSuffix)
		end,
		Now = os.time,
		Rand = function()
			return Random.new():NextNumber()
		end,
		Wait = task.wait,
		Later = task.delay,
		Profile = function(player)
			return Registry.Data and Registry.Data.Get(player)
		end,
		Allow = function(player)
			return Registry.RateLimit.Allow(player, "DailyCode", C.Rate)
		end,
		Refuse = refuse,
		Pay = function(player, amount)
			return if Registry.Bonus then Registry.Bonus.Pay(player, "Farm", amount) else amount
		end,
		Rain = rain,
		Give = function(player, amount)
			Registry.Economy.AddWallet(player, amount, "CODE_KEPT")
			if Registry.Ranking then -- dinheiro ganho conta na semana, como o das moedas
				Registry.Ranking.Earned(player, amount)
			end
		end,
		Paid = function(player)
			task.spawn(Registry.Data.Save, player) -- espera a rede: numa thread à parte
		end,
		Done = function(player, result, _money)
			if Registry.Economy then
				Registry.Economy.Push(player)
			end
			if not result.Over then
				return
			end
			if result.Pig and Registry.Plots then
				Registry.Plots.SetSignAttributes(player) -- o porquinho no salão, também para quem visita
			end
			if Registry.Analytics then
				Registry.Analytics.Log(player, C.Event, if result.Won then result.N else 0, { abriu = if result.Won then "sim" else "nao" })
			end
			if result.Won and result.N <= C.Fast then
				task.delay(C.Rain.Delay, function() -- depois do espirro: na tela dela o aviso não estraga a surpresa
					Registry.Remotes.NotifyAll(if result.N == 1 then "CODE_FAST_ONE" else "CODE_FAST", { name = player.DisplayName, n = result.N }, "good")
				end)
			end
		end,
		Turned = function()
			each(Registry.Economy.Push)
		end,
		Known = function(day, code)
			if Registry.DiscordInfo then
				Registry.DiscordInfo.Day(day, code)
			end
		end,
	})
	DailyCode.Try = system.Try
	DailyCode.State = system.State
	DailyCode.OnPlayerRemoving = system.OnPlayerRemoving
	DailyCode.OnClosing = system.SettleAll
	DailyCode.System = system
	system.Turn()
end

function DailyCode.State(_player: any): any
	return nil
end

function DailyCode.OnPlayerRemoving(_player: any) end

function DailyCode.OnClosing() end

function DailyCode.Init()
	if game:GetService("RunService"):IsStudio() then
		DailyCode.StoreSuffix = "_check"
	end
	local pig = workspace:FindFirstChild("Map") and workspace.Map:FindFirstChild("BaraoToucinho", true)
	local foot = pig and pig:FindFirstChild("Anchor")
	if not (foot and foot:IsA("BasePart")) then
		DailyCode.Warn("[DailyCode] o mapa não tem o porco: a senha do dia fica desligada")
		return
	end
	local point = Instance.new("Attachment")
	point.Name = "PromptPoint"
	point.Position = Vector3.new(0, C.PromptUp, -C.PromptAhead)
	point.Parent = foot
	anchor, spot = foot, point
	start()

	local prompt = Instance.new("ProximityPrompt") -- quem abre a tela é ela mesma (CodeGame); o servidor só confere cada palpite
	prompt.Name = "CodePrompt"
	prompt.ActionText, prompt.ObjectText = "Tentar a senha", "Barão Toucinho"
	prompt.RequiresLineOfSight = false
	prompt.HoldDuration = C.Hold
	prompt.MaxActivationDistance = C.PromptDistance
	prompt:SetAttribute("For", "All")
	prompt:SetAttribute("PlotIndex", 0)
	prompt:SetAttribute("ActionKey", "PROMPT_CODE")
	prompt:SetAttribute("ObjectKey", "PROMPT_CODE_NAME")
	prompt.Parent = point

	Registry.Remotes.DailyCode.OnServerInvoke = function(player: Player, day: any, list: any)
		return DailyCode.Try(player, day, list)
	end
	local function loop(name: string, every: number, fn: () -> ())
		task.spawn(function()
			while true do
				task.wait(every)
				local ok, err = pcall(fn)
				if not ok then
					DailyCode.Warn("[DailyCode] " .. name .. " falhou:", err)
				end
			end
		end)
	end
	loop("o dia", C.Tick, function()
		system.Turn()
	end)
	loop("o placar do mundo", C.Flush, system.Flush)
	-- fechando: soma no mundo o que falta (quem ainda tem moeda no chão já recebeu: o Main chama o OnClosing antes de gravar os saves)
	game:BindToClose(function()
		local started = os.clock()
		task.spawn(system.Close)
		while system.Pending() > 0 and os.clock() - started < 10 do
			task.wait(0.1)
		end
	end)
end

return DailyCode
