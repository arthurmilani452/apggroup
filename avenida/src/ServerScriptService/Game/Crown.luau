--[[
	Crown (servidor): A COROA DA AVENIDA (Config.Crown; as contas no Shared/CrownRules) e o placar da disputa (Shared/DisputeRules).
	Quem decide é aqui: a tela não pede nada, só mostra.
	- Uma por servidor. Sem dono, vai para a base cuja máquina mais imprime (fora do escudo de novato e com a lição feita). O dono saiu do jogo: vai
	  para a próxima melhor. As casas dos vizinhos que não estão jogando (Registry.Neighbors.Bases, se existir) concorrem também: com uma pessoa só no
	  servidor, ela pode ter de ir buscar a coroa na casa de um deles.
	- Tomar: quem rouba o cofre da base coroada sai com a marca no registro do malote (Invasion.giveBag -> Crown.Mark). O saco chegou em casa
	  (Carry.deliver -> Crown.OnDelivered): a coroa é de quem entregou. Enquanto o saco está no chão ou com a polícia, ela não muda de dono; quem foge da
	  cadeia e entrega a metade que sobrou leva a coroa inteira, como na Vingança. Depois de trocar, descansa (na casa de um vizinho, não: ele não perde
	  nada, e lá cada um só entra uma vez por dia).
	- Vale: a máquina de quem está com ela solta notas de ouro (Config.Crown.Bonus) por uma parte de cada hora.
	  Crown.Mark(player, plot)      - a marca para o malote de quem roubou aquele terreno, ou nil
	  Crown.Stuck(player, plot)     - o aviso { Key, Args } para quem segura o cofre dali e ainda não pode levar a coroa, ou nil (Invasion.onVaultBegan)
	  Crown.OnDelivered(player, m)  - { From, Count } ou nil: vai no aviso da entrega
	  Crown.Times(player)           - quantas vezes mais a máquina dele imprime agora. Só a máquina (Economy) e o que o gato puxa dela (Tap): fica fora do
	                                  Bonus "Farm" de propósito, que paga também o cofre da noite, as malas, a senha do dia e o baú da quadrilha
	  Crown.Holder() / Where()      - o jogador daqui que está com ela (nil = ninguém, ou um vizinho); o terreno onde ela está
	  Crown.Make(deps)              - as mesmas regras com o relógio, as bases e os envios de fora (o spec do Lune usa falsos)
	  Crown.Board(deps)             - o placar: a cada passo recebe as linhas das casas e diz quando o SAPATO DE OURO muda de esteira
	As telas leem os atributos de ReplicatedStorage.Dispute, nos segundos do servidor:
	  Crown (o terreno; 0 = nenhuma), CrownUser, CrownName, CrownFrom (o telhado de antes), CrownHow, CrownRest e CrownGold (até quando) e CrownAt,
	  que é escrito por último: quando ele muda, os outros já são os novos
	  Shoe (o terreno; 0 = ninguém treinou ainda), ShoeUser, ShoeFrom e ShoeAt, do mesmo jeito
	  Rows, as linhas do placar em JSON (DisputeRules)
	E a lista de jogadores do Roblox (leaderstats) ganha "$/s" (a máquina e os tesouros) e "km/h" (a esteira), depois do "$" do Ranking.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Dispute = require(ReplicatedStorage.Shared.DisputeRules)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local Rules = require(ReplicatedStorage.Shared.CrownRules)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local Registry = require(script.Parent.Registry)

local Crown = {}

local C = Config.Crown

Crown.Warn = warn -- o spec troca

-- quem está no servidor, e onde fica a lista de jogadores de cada um (as conferências trocam: lá os jogadores são de mentira)
function Crown.PlayerList(): { Player }
	return game:GetService("Players"):GetPlayers()
end

function Crown.StatsOf(player: Player): Instance?
	return player:FindFirstChild("leaderstats")
end

export type Deps = {
	Profile: (player: any) -> any?, -- o perfil carregado (Data.Get)
	Now: () -> number, -- segundos Unix
	Bases: () -> { Rules.Base }, -- as casas que existem agora; Player = o dono, se ele está no servidor
	Same: (a: any, b: any) -> boolean, -- os dois são da mesma quadrilha? (jogador ou UserId)
	-- trocou de dono (ou o dono entrou no jogo, ou saiu): os avisos. Here = quem estava com ela estava jogando
	Changed: (state: Rules.State, prev: { Id: number?, Name: string?, Plot: number?, Here: boolean }) -> (),
	Show: (state: Rules.State, gold: number) -> (), -- o que toda tela lê; gold = até quando as notas são de ouro
}

-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Crown.Make(deps: Deps)
	local system = {}
	local state = Rules.New()
	local born: number? = nil -- quando este servidor começou a contar
	local holder: any = nil -- o jogador que está com ela
	local gold = 0 -- até quando a máquina dele solta notas de ouro

	local function after(fn: (...any) -> (), ...: any)
		local ok, err = pcall(fn, ...)
		if not ok then
			Crown.Warn("[Crown] o depois falhou:", err)
		end
	end

	-- o campo Crown do save, sempre inteiro; nil = não dá para escrever nele agora
	local function saveOf(player: any): Rules.Save?
		local profile = if player then deps.Profile(player) else nil
		if not open(profile) then
			return nil
		end
		local data = (profile :: any).Data
		local save = Rules.Clean(data.Crown)
		data.Crown = save
		return save
	end

	local function find(bases: { Rules.Base }, id: number?): Rules.Base?
		for _, base in bases do
			if base.Id == id then
				return base
			end
		end
		return nil
	end

	-- as notas de ouro de quem está com ela; true = mudou
	local function shine(now: number): boolean
		local before = gold
		local save = saveOf(holder)
		if save then
			save.Gold, gold = Rules.Gold(save.Gold, now)
		else
			gold = 0
		end
		return gold ~= before
	end

	-- quem está com ela agora, para os avisos de depois
	local function was()
		return { Id = state.Id, Name = state.Name, Plot = state.Plot, Here = holder ~= nil }
	end

	local function changed(bases: { Rules.Base }, prev: any, now: number)
		local base = find(bases, state.Id)
		holder = if base then base.Player else nil
		shine(now)
		after(deps.Show, state, gold)
		after(deps.Changed, state, prev)
	end

	function system.Tick(dt: number)
		local now = deps.Now()
		born = born or now
		if now - (born :: number) < C.Settle then
			return
		end
		local bases = deps.Bases()
		local prev = was()
		local moved = Rules.Settle(state, bases, now)
		-- a coroa não saiu do lugar, mas a casa mudou de mãos: era de um vizinho e a dona dela entrou no jogo (ou o contrário)
		local base = find(bases, state.Id)
		if moved or (if base then base.Player else nil) ~= holder then
			changed(bases, prev, now)
			return
		end
		local save = saveOf(holder)
		if save then
			save.Seconds += dt
		end
		if shine(now) then
			after(deps.Show, state, gold)
		end
	end

	function system.Mark(player: any, plot: number): number?
		local mark = Rules.Mark(state, plot, player.UserId, deps.Now())
		if not mark or not open(deps.Profile(player)) then
			return nil
		end
		local mine = find(deps.Bases(), player.UserId)
		return if mine and not mine.Off then mark else nil -- de escudo ninguém poderia tomar dele: ainda não carrega a coroa
	end

	-- quem começou a segurar o cofre da casa coroada mas ainda não pode levar a coroa: o aviso { Key, Args }, antes de a pessoa gastar a vez dela ali
	function system.Stuck(player: any, plot: number): { Key: string, Args: { [string]: any } }?
		if state.Plot ~= plot or state.Id == player.UserId then
			return nil
		end
		local mine = find(deps.Bases(), player.UserId)
		if not mine or mine.Off then
			return { Key = "CROWN_ROOKIE", Args = {} }
		end
		local left = math.ceil(Rules.RestLeft(state, deps.Now()))
		if left > Config.Invasion.StealHold then
			return { Key = "CROWN_REST", Args = { time = string.format("%d:%02d", left // 60, left % 60) } }
		end
		return nil
	end

	function system.OnDelivered(player: any, m: any): any?
		if type(m) ~= "table" or not Rules.Takes(state, m.Crown, player.UserId) then
			return nil
		end
		local bases = deps.Bases()
		local mine, save = find(bases, player.UserId), saveOf(player)
		if not mine or mine.Off or not save or (state.Id ~= nil and deps.Same(player, state.Id)) then
			return nil
		end
		local now = deps.Now()
		local prev = was()
		Rules.Take(state, mine, now)
		save.Took += 1
		changed(bases, prev, now)
		return { From = prev.Name, Count = save.Took }
	end

	function system.Times(player: any): number
		return if holder ~= nil and player == holder and deps.Now() < gold then C.Bonus else 1
	end

	function system.Holder(): any?
		return holder
	end

	function system.Where(): number?
		return state.Plot
	end

	return system
end

export type BoardDeps = {
	Rows: (rows: { Dispute.Row }) -> (), -- o placar de agora, a cada passo
	-- o sapato mudou de esteira; trained = quem ficou com ele acabou de subir de nível (foi treinando, e não porque o outro saiu do jogo)
	Shoe: (now: Dispute.Row?, before: Dispute.Row?, trained: boolean) -> (),
}

function Crown.Board(deps: BoardDeps)
	local board = {}
	local shoe: Dispute.Row? = nil
	local levels: { [number]: number } = {} -- o nível de esteira de cada um no passo anterior

	function board.Step(rows: { Dispute.Row })
		local before = shoe
		local best = Dispute.Shoe(rows, if before then before.Id else nil)
		local last = if best then levels[best.Id] else nil
		local trained = best ~= nil and last ~= nil and (best.Level :: number) > last
		table.clear(levels)
		for _, row in rows do
			if not row.Neighbor then -- o vizinho que entra no jogo chega com o nível dele: não treinou agora
				levels[row.Id] = row.Level :: number
			end
		end
		shoe = best
		if (if best then best.Id else nil) ~= (if before then before.Id else nil) or best and before and best.Plot ~= before.Plot then
			deps.Shoe(best, before, trained)
		end
		deps.Rows(rows)
	end

	return board
end

---------------------------------------------------------------------
-- O servidor de verdade
---------------------------------------------------------------------

local TOLD = { CROWN_LOST = "bad", CROWN_GOT = "good", CROWN_TOOK = "info", SHOE_GOT = "good", SHOE_LOST = "bad" } -- a cor de cada aviso

local since: { [number]: number } = {} -- quando cada um chegou: o desempate de quem imprime igual

-- de escudo de novato ou na lição: a casa dele ninguém invade, então ainda não concorre
local function isOff(player: Player): boolean
	return Registry.Invasion.ShieldLeft(player) > 0 or Registry.Tutorial.Step(player) <= Config.Tutorial.Steps
end

-- em que nível uma máquina imprime isto (o vizinho só diz quanto a dele rende)
local function farmOf(income: number): number
	for level = 1, Config.Farm.MaxLevel do
		if Formulas.FarmIncome(level) >= income then
			return level
		end
	end
	return Config.Farm.MaxLevel
end

-- as casas de agora: a de cada jogador já carregado e as dos vizinhos que não estão jogando. A mesma linha serve à coroa e ao placar
local function bases(): { any }
	local list = {}
	for index, plot in Registry.Plots.Models() do
		local player = Registry.Plots.OwnerOf(plot)
		local profile: any = if player then Registry.Data.Get(player) else nil
		if player and type(profile) == "table" and type(profile.Data) == "table" and profile.Final ~= true then
			local data = profile.Data
			local id, farm = player.UserId, math.clamp(math.floor(tonumber(data.Farm) or 1), 1, Config.Farm.MaxLevel)
			since[id] = since[id] or os.clock()
			table.insert(list, {
				Plot = index, Id = id, Name = player.DisplayName, Player = player, Since = since[id], Off = isOff(player),
				Farm = farm, Income = Formulas.FarmIncome(farm), Level = TreadmillRules.LevelOf(data),
			})
		end
	end
	local neighbors = Registry.Neighbors
	if neighbors and type(neighbors.Bases) == "function" then
		local ok, others = pcall(neighbors.Bases)
		if not ok then
			Crown.Warn("[Crown] Neighbors.Bases falhou:", others)
		elseif type(others) == "table" then
			for _, other in others do
				local income = tonumber(other.Income) or 0
				table.insert(list, {
					Plot = other.Plot, Id = other.Id, Name = tostring(other.Name), Neighbor = true, Farm = farmOf(income), Income = income, Level = tonumber(other.Level),
				})
			end
		end
	end
	return list
end

-- uma coluna da lista de jogadores do Roblox. A pasta é do Ranking, que põe o "$" nela primeiro: a ordem das colunas é a de chegada
local function column(player: Player, name: string, value: number)
	local folder = Crown.StatsOf(player)
	if not folder then
		return
	end
	value = math.min(value, 9e18) -- o IntValue não passa disso
	local stat = folder:FindFirstChild(name) :: IntValue?
	if not stat then
		stat = Instance.new("IntValue");
		(stat :: IntValue).Name = name;
		(stat :: IntValue).Value = value;
		(stat :: IntValue).Parent = folder
	elseif stat.Value ~= value then
		stat.Value = value
	end
end

-- com a coroa desligada (Config.Crown.On), a máquina de todos é a de sempre
function Crown.Times(_: any): number
	return 1
end

function Crown.Init()
	if not C.On then
		return
	end
	local HttpService = game:GetService("HttpService")
	local folder = Crown.Folder()

	local function set(name: string, value: any)
		if folder:GetAttribute(name) ~= value then
			folder:SetAttribute(name, value)
		end
	end
	local function playerOf(id: number?): Player?
		for _, player in Crown.PlayerList() do
			if player.UserId == id then
				return player
			end
		end
		return nil
	end

	local system = Crown.Make({
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Now = function()
			return workspace:GetServerTimeNow()
		end,
		Bases = bases,
		Same = function(a, b)
			local gangs = Registry.Gangs
			local ok, same = pcall(function()
				return gangs ~= nil and gangs.Same(a, b) == true
			end)
			return ok and same
		end,
		Show = function(state, gold)
			set("Crown", state.Plot or 0)
			set("CrownUser", state.Id or 0)
			set("CrownName", state.Name or "")
			set("CrownFrom", state.From or 0)
			set("CrownHow", state.How or "")
			set("CrownRest", state.Rest)
			set("CrownGold", gold)
			set("CrownAt", state.At or 0) -- por último: é por ele que as telas sabem que ela voou
		end,
		Changed = function(state, prev)
			for _, player in Crown.PlayerList() do
				local key = Rules.Told(state, prev, player.UserId)
				if key then
					Registry.Remotes.NotifyPlayer(player, key, { name = state.Name }, TOLD[key])
				end
			end
			for _, id in { prev.Id or 0, state.Id or 0 } do
				local player = playerOf(id)
				if player then
					Registry.Economy.Push(player) -- o que a máquina rende mudou
				end
			end
		end,
	})
	Crown.Mark = system.Mark
	Crown.Stuck = system.Stuck
	Crown.Times = system.Times
	Crown.Holder = system.Holder
	Crown.Where = system.Where
	function Crown.OnDelivered(player: Player, m: any): any?
		local from = system.Holder()
		local got = system.OnDelivered(player, m)
		if got and Registry.Analytics then
			Registry.Analytics.Log(player, C.Event, got.Count, { de = if from then "jogador" else "vizinho" })
		end
		return got
	end

	local board = Crown.Board({
		Rows = function(rows)
			local out = {}
			for _, row in rows :: { any } do
				table.insert(out, { Id = row.Id, Name = row.Name, Plot = row.Plot, Farm = row.Farm, Income = row.Income, Level = row.Level, Neighbor = row.Neighbor })
				if row.Player then
					column(row.Player, "$/s", math.floor(row.Income + (if Registry.Treasures then Registry.Treasures.Income(row.Player) else 0))) -- a base inteira: a máquina e os tesouros
					column(row.Player, "km/h", Dispute.Value(row, "Speed") or 0)
				end
			end
			table.sort(out, function(a, b)
				return a.Plot < b.Plot
			end)
			set("Rows", HttpService:JSONEncode(out))
		end,
		Shoe = function(now, before, trained)
			set("Shoe", if now then now.Plot else 0)
			set("ShoeUser", if now then now.Id else 0)
			set("ShoeFrom", if before then before.Plot else 0)
			set("ShoeAt", workspace:GetServerTimeNow()) -- por último, como o CrownAt
			for _, player in Crown.PlayerList() do
				local key = Dispute.Told(now, before, trained, player.UserId)
				if key then
					Registry.Remotes.NotifyPlayer(player, key, { name = (now :: Dispute.Row).Name }, TOLD[key])
				end
			end
		end,
	})

	task.spawn(function()
		local last = os.clock()
		while true do
			task.wait(C.Tick)
			local now = os.clock()
			local dt = math.min(now - last, 5)
			last = now
			local ok, err = pcall(system.Tick, dt)
			if not ok then
				Crown.Warn("[Crown] o passo falhou:", err)
			end
			local fine, problem = pcall(function()
				board.Step(bases())
			end)
			if not fine then
				Crown.Warn("[Crown] o placar falhou:", problem)
			end
		end
	end)
end

-- a pasta que as telas leem: a coroa, o sapato, o placar e os gatos (Game/Tap). Quem precisar dela primeiro a cria
function Crown.Folder(): Folder
	local folder = ReplicatedStorage:FindFirstChild("Dispute")
	if not folder then
		folder = Instance.new("Folder");
		(folder :: Folder).Name = "Dispute";
		(folder :: Folder).Parent = ReplicatedStorage
	end
	return folder :: Folder
end

function Crown.OnPlayerRemoving(player: Player)
	since[player.UserId] = nil
end

return Crown
