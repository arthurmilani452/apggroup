--[[
	Ranking (servidor): os líderes do jogo, nos painéis grandes dos dois gramados da boca da avenida: os mais ricos, os ladrões da semana (roubos
	entregues) e o tempo de jogo. O das quadrilhas é do Game/Gangs, que publica na mesma pasta.
	  Ranking.Init()                   - liga a gravação, a leitura e o que é ao vivo (Config.Ranking) e cria ReplicatedStorage.Ranking
	  Ranking.Earned(player, amount)   - dinheiro GANHO (entrega, parte da invasão, renda da base): soma no Week do save.
	                                     Recolher o cofre, devolução de roubo e gasto não passam por aqui
	  Ranking.Heist(player)            - entregou um roubo (caixa, vitrine, golpe grande ou invasão): mais um no Week.Heists do save
	  Ranking.Changed(player)          - o dinheiro mudou: atualiza a lista do canto (leaderstats); a próxima gravação leva o valor
	  Ranking.OnPlayerRemoving(player) - grava uma vez, em outra thread, com o valor de depois dos ganchos de saída dos outros sistemas
	  Ranking.Make(deps)               - monta o sistema com o DataStore, o relógio e os avisos de fora (o spec do Lune usa falsos)
	O primeiro do Now vira o boneco de coroa em cima do painel dele (RankingStatue).
	De LiveEvery em LiveEvery (Live) o que foi lido do DataStore se junta com o que o servidor já sabe de quem está nele e, se algo mudou no que se lê
	na tela, é publicado de novo, na ordem nova. As telas leem os atributos de ReplicatedStorage.Ranking: Now, Thieves e Time (JSON: lista de
	{ Id, Name, Value }, até Config.Ranking.Top), Here (JSON: UserId -> { Now, Thieves, Time } de quem está aqui, para a linha VOCÊ) e
	UpdatedAt. Só o nome público da conta e o valor saem daqui. Nada disso segura o jogo: tudo que espera (DataStore, nomes, o
	boneco) roda nas threads daqui, com pcall; falhou, o painel fica com a última leitura e tenta de novo na próxima volta.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.RankingRules)
local Registry = require(script.Parent.Registry)

local C = Config.Ranking
local A = Config.Analytics

local Ranking = {}

-- no fim do nome dos DataStores: "" no jogo; "_check" nas conferências ao vivo e no Studio (nunca mexem no ranking de verdade)
Ranking.StoreSuffix = ""

export type Row = { Id: number, Name: string, Value: number }
export type Deps = {
	Store: (name: string) -> any, -- o OrderedDataStore (pode dar erro)
	Now: () -> number,
	Players: () -> { any },
	Profile: (player: any) -> any?,
	NameOf: (id: number) -> string, -- o nome público de quem não está no servidor (pode demorar e dar erro)
	SetStat: (player: any, value: number) -> (),
	Played: (player: any) -> number, -- o tempo de jogo da vida, em segundos
	Publish: (board: string, rows: { Row }) -> (),
	Here: (values: { [string]: { [string]: number } }) -> (), -- UserId -> os valores de quem está aqui
	First: (id: number?) -> (), -- quem está em primeiro no Now (o boneco da praça); não pode esperar
	Notify: (key: string, args: { [string]: any }) -> (),
	Event: (player: any, name: string) -> (),
	Wait: (seconds: number) -> (),
	Later: (fn: () -> ()) -> (),
	Log: (...any) -> (),
}

local CALL_GAP = 0.25 -- espera entre duas chamadas de DataStore (s)
local LEAVE_TRIES, LEAVE_GAP = 3, 2 -- quem saiu não tem próxima volta: tenta de novo algumas vezes (s)
local PAGE_MAX = 100 -- limite do Roblox por página

-- Text = o que se lê na tela: só quando ele muda o painel é publicado de novo
local BOARDS = {
	{ Name = "Now", Notice = "RANKING_ENTERED", Event = A.TopNow, Text = Rules.Short },
	{ Name = "Thieves", Notice = "RANKING_ENTERED_WEEK", Event = A.TopWeek, Text = tostring },
	{ Name = "Time", Notice = "RANKING_ENTERED_TIME", Event = A.TopTime, Text = Rules.Played },
}

local function moneyOf(data: any): number
	return math.floor((tonumber(data.Wallet) or 0) + (tonumber(data.Vault) or 0))
end

-- o valor do painel: mais o que ficou para trás na ficha limpa (Game/Rebirth), que não derruba ninguém dos mais ricos
local function richOf(data: any): number
	local left = type(data.Rebirth) == "table" and tonumber(data.Rebirth.Left)
	return moneyOf(data) + (left or 0)
end

function Ranking.Make(deps: Deps)
	local system = {}
	local cents: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any -- jogador -> fração ainda não somada
	local gone: { [any]: boolean } = setmetatable({}, { __mode = "k" }) :: any
	local written: { [string]: { [number]: number } } = {} -- store -> UserId -> último valor gravado por este servidor
	local names: { [number]: string } = {}
	local last: { [string]: { store: string, ids: { number } } } = {} -- painel -> quem estava nele da última vez
	local base: { [string]: { store: string, rows: { Rules.Entry } } } = {} -- painel -> a última leitura do DataStore
	local shown: { [string]: string } = {} -- painel -> o que está escrito nele agora
	local told: { [string]: boolean } = {} -- quem já foi avisado que entrou (uma vez por painel)
	local pending = 0

	local function weekKey(): string
		return Rules.WeekKey(deps.Now(), C.UtcOffset)
	end

	local function storeName(board: string, key: string): string
		return if board == "Now" then C.NowStore elseif board == "Time" then C.TimeStore else C.ThievesPrefix .. key
	end

	local function dataOf(player: any): any?
		local profile = deps.Profile(player)
		return if profile and type(profile.Data) == "table" then profile.Data else nil
	end

	-- o save que pode ir para o ranking: carregou de verdade (senão um save de emergência zerado apagaria o valor) e não é conta de fora
	local function savedData(player: any): any?
		local profile = deps.Profile(player)
		if not profile or profile.CanSave ~= true or type(player.UserId) ~= "number" or table.find(C.Exclude, player.UserId) then
			return nil
		end
		return dataOf(player)
	end

	local function save(board: string, key: string, id: number, value: number): boolean
		local name = storeName(board, key)
		local done = written[name]
		if done and done[id] == value then
			return true
		end
		local ok, err = pcall(function()
			deps.Store(name):SetAsync(tostring(id), value)
		end)
		deps.Wait(CALL_GAP)
		if not ok then
			deps.Log("[Ranking] gravar falhou:", err)
			return false
		end
		written[name] = written[name] or {}
		written[name][id] = value
		return true
	end

	-- os valores de um jogador (os do momento de cada gravação)
	local function saveAll(id: number, data: any, played: number): boolean
		if not save("Now", "", id, Rules.Pack(richOf(data))) then
			return false
		end
		local key = weekKey()
		local heists = Rules.Heists(data.Week, key)
		if heists > 0 and not save("Thieves", key, id, heists) then
			return false
		end
		return played < 1 or save("Time", "", id, math.floor(played))
	end

	function system.Earned(player: any, amount: number)
		local data = dataOf(player)
		if not data or type(amount) ~= "number" or not (amount > 0 and amount < math.huge) then
			return
		end
		if type(data.Week) ~= "table" then
			data.Week = { Key = "", Earned = 0 }
		end
		local total = (cents[player] or 0) + amount -- a renda da base é fracionada: os centavos esperam virar 1
		local whole = math.floor(total + 1e-6)
		cents[player] = total - whole
		Rules.AddEarned(data.Week, whole, weekKey())
	end

	function system.Heist(player: any)
		local data = dataOf(player)
		if not data then
			return
		end
		if type(data.Week) ~= "table" then
			data.Week = { Key = "", Earned = 0 }
		end
		Rules.AddHeist(data.Week, weekKey())
	end

	function system.Changed(player: any)
		local data = dataOf(player)
		if data then
			deps.SetStat(player, moneyOf(data))
		end
	end

	-- uma volta de gravação: só quem mudou. A primeira falha encerra a volta (o DataStore está fora: tenta na próxima)
	function system.WriteAll()
		local key = weekKey()
		for name in written do -- a semana passada não volta
			if name ~= C.NowStore and name ~= C.TimeStore and name ~= storeName("Thieves", key) then
				written[name] = nil
			end
		end
		for _, player in deps.Players() do
			local data = savedData(player)
			if data and not saveAll(player.UserId, data, deps.Played(player)) then
				return
			end
		end
	end

	-- quem saiu continua no painel com o último valor daqui, até a próxima leitura
	local function keep(id: number, data: any, played: number)
		local key = weekKey()
		for name, value in { Now = richOf(data), Thieves = Rules.Heists(data.Week, key), Time = math.floor(played) } do
			local read = base[name]
			if read and read.store == storeName(name, key) then
				read.rows = Rules.Merge(read.rows, { [id] = value }, C.Exclude, math.huge)
			end
		end
	end

	function system.OnPlayerRemoving(player: any)
		local data = savedData(player)
		if not data or gone[player] then
			return
		end
		gone[player] = true
		cents[player] = nil
		pending += 1
		local played = deps.Played(player) -- daqui a pouco o perfil dele não existe mais
		deps.Later(function()
			local id = player.UserId
			keep(id, data, played)
			for try = 1, LEAVE_TRIES do
				if saveAll(id, data, played) then
					break
				elseif try < LEAVE_TRIES then
					deps.Wait(LEAVE_GAP)
				end
			end
			for _, done in written do
				done[id] = nil
			end
			pending -= 1
		end)
	end

	function system.Pending(): number
		return pending
	end

	local function fetch(name: string): { Row }?
		local ok, result = pcall(function()
			local size = math.min(PAGE_MAX, C.Fetch + #C.Exclude) -- os de fora não tiram o lugar de ninguém
			local entries = {}
			for _, item in deps.Store(name):GetSortedAsync(false, size, 1):GetCurrentPage() do
				local id = tonumber(item.key)
				if id and type(item.value) == "number" then
					table.insert(entries, { Id = id, Value = Rules.Unpack(item.value) })
				end
			end
			return Rules.Clean(entries, C.Exclude, C.Fetch)
		end)
		deps.Wait(CALL_GAP)
		if not ok then
			deps.Log("[Ranking] ler falhou:", result)
			return nil
		end
		return result :: any
	end

	local function nameOf(id: number, here: { [number]: any }): string
		if here[id] then
			names[id] = here[id].Name
		elseif not names[id] then
			local ok, name = pcall(deps.NameOf, id)
			if ok and type(name) == "string" then
				names[id] = name
			end
		end
		return names[id] or ""
	end

	local function hereNow(): ({ [number]: any }, { [string]: { [string]: number } })
		local here, values = {}, {}
		local key = weekKey()
		for _, player in deps.Players() do
			here[player.UserId] = player
			local data = savedData(player)
			if data then
				values[tostring(player.UserId)] = { Now = richOf(data), Thieves = Rules.Heists(data.Week, key), Time = math.floor(deps.Played(player)) }
			end
		end
		return here, values
	end

	local function first(): number?
		return last.Now and last.Now.ids[1]
	end

	-- um painel com o que foi lido e o que se sabe de quem está aqui. Nada aqui espera. true = o que está escrito mudou
	local function show(board: any, here: { [number]: any }, values: { [string]: { [string]: number } }): boolean
		local read = base[board.Name]
		if not read then
			return false -- a primeira leitura ainda não veio: o painel diz que está carregando
		end
		local store = storeName(board.Name, weekKey())
		local live = {}
		for id, own in values do
			live[tonumber(id) :: number] = own[board.Name]
		end
		local rows: any = Rules.Merge(if read.store == store then read.rows else {}, live, C.Exclude, C.Top) -- a semana virou: começa vazio
		local ids, said = {}, { store }
		for i, row in rows do
			ids[i] = row.Id
			row.Name = if here[row.Id] then here[row.Id].Name else names[row.Id] or ""
			table.insert(said, `{row.Id} {row.Name} {board.Text(row.Value)}`)
		end
		local text = table.concat(said, "\n")
		if shown[board.Name] == text then
			return false
		end
		shown[board.Name] = text
		deps.Publish(board.Name, rows)
		local before = last[board.Name]
		last[board.Name] = { store = store, ids = ids }
		if before and before.store == store and #before.ids >= C.Top then -- só com a lista cheia: aí quem entrou passou alguém
			for _, id in Rules.Entered(before.ids, ids) do
				local mark = store .. id
				if here[id] and not told[mark] then
					told[mark] = true
					deps.Notify(board.Notice, { name = here[id].Name })
					deps.Event(here[id], board.Event)
				end
			end
		end
		return true
	end

	local function sayHere(values: { [string]: { [string]: number } })
		local said = {}
		for id, own in values do
			for _, board in BOARDS do
				table.insert(said, `{id} {board.Name} {board.Text(own[board.Name])}`)
			end
		end
		table.sort(said)
		local text = table.concat(said, "\n")
		if shown.Here ~= text then
			shown.Here = text
			deps.Here(values)
		end
	end

	-- uma volta de leitura: os três Top 10, os nomes de quem está neles e o que as telas mostram
	function system.ReadAll()
		for _, board in BOARDS do
			local name = storeName(board.Name, weekKey())
			local rows: any = fetch(name)
			if rows then
				local here = {}
				for _, player in deps.Players() do
					here[player.UserId] = player
				end
				for i = 1, math.min(C.Top, #rows) do
					nameOf(rows[i].Id, here)
				end
				base[board.Name] = { store = name, rows = rows }
				local now, values = hereNow()
				show(board, now, values)
				sayHere(values)
				if board.Name == "Now" then
					deps.First(first())
				end
			end
		end
	end

	-- entre uma leitura e outra: só o que o servidor já sabe, sem falar com o DataStore
	function system.Live()
		local here, values = hereNow()
		for _, board in BOARDS do
			local top = if board.Name == "Now" then first() else nil
			if show(board, here, values) and board.Name == "Now" and first() ~= top then
				deps.First(first())
			end
		end
		sayHere(values)
	end

	return system
end

---------------------------------------------------------------------
-- No jogo
---------------------------------------------------------------------

-- as três portas para o Roblox que a conferência ao vivo troca (ela não tem jogadores): quem está no servidor, onde fica a
-- leaderstats de um jogador (nil = não é um Player de verdade) e o OrderedDataStore pelo nome
function Ranking.Source(): { any }
	return game:GetService("Players"):GetPlayers()
end

function Ranking.StatParent(player: any): Instance?
	return if typeof(player) == "Instance" then player else nil
end

function Ranking.Open(name: string): any
	return game:GetService("DataStoreService"):GetOrderedDataStore(name .. Ranking.StoreSuffix)
end

local stats: { [any]: IntValue } = setmetatable({}, { __mode = "k" }) :: any

local function setStat(player: any, money: number)
	local value = math.min(money, 9e18) -- o IntValue não passa disso
	local stat = stats[player]
	if not stat then
		local parent = Ranking.StatParent(player)
		if not parent then
			return
		end
		local folder = Instance.new("Folder")
		folder.Name = "leaderstats" -- o nome que a lista de jogadores do Roblox procura
		stat = Instance.new("IntValue")
		stat.Name = C.StatName
		stat.Value = value
		stat.Parent = folder
		folder.Parent = parent
		stats[player] = stat
	elseif stat.Value ~= value then
		stat.Value = value
	end
end

function Ranking.Init()
	local HttpService = game:GetService("HttpService")
	local Players = game:GetService("Players")
	local Statue = require(script.Parent.RankingStatue)

	if game:GetService("RunService"):IsStudio() then
		Ranking.StoreSuffix = "_check"
	end
	local folder = Instance.new("Folder")
	folder.Name = "Ranking"
	folder.Parent = ReplicatedStorage

	local system = Ranking.Make({
		Store = function(name)
			return Ranking.Open(name)
		end,
		Now = os.time,
		Players = function()
			return Ranking.Source()
		end,
		Profile = function(player)
			return Registry.Data and Registry.Data.Get(player)
		end,
		NameOf = function(id)
			return Players:GetNameFromUserIdAsync(id)
		end,
		SetStat = setStat,
		Played = function(player)
			return if Registry.Data and Registry.Data.PlayTimeNow then Registry.Data.PlayTimeNow(player) else 0
		end,
		Publish = function(board, rows)
			folder:SetAttribute(board, HttpService:JSONEncode(rows))
			folder:SetAttribute("UpdatedAt", os.time())
		end,
		Here = function(values)
			folder:SetAttribute("Here", HttpService:JSONEncode(values))
		end,
		First = Statue.Set,
		Notify = function(key, args)
			Registry.Remotes.NotifyAll(key, args, "good")
		end,
		Event = function(player, name)
			if Registry.Analytics then
				Registry.Analytics.Log(player, name)
			end
		end,
		Wait = task.wait,
		Later = task.defer, -- depois dos ganchos de saída dos outros sistemas (o Invasion ainda mexe no cofre de quem sai)
		Log = warn,
	})
	Ranking.Earned = system.Earned
	Ranking.Heist = system.Heist
	Ranking.Changed = system.Changed
	Ranking.OnPlayerRemoving = system.OnPlayerRemoving
	Ranking.WriteAll = system.WriteAll
	Ranking.ReadAll = system.ReadAll
	Ranking.Live = system.Live

	local function loop(name: string, every: number | () -> number, first: number, fn: () -> ())
		task.delay(first, function()
			while true do
				local ok, err = pcall(fn)
				if not ok then
					warn("[Ranking] " .. name .. " falhou:", err)
				end
				task.wait(if type(every) == "function" then every() else every)
			end
		end)
	end
	loop("leitura", function()
		return Rules.ReadEvery(#Ranking.Source(), C)
	end, 0, system.ReadAll)
	loop("ao vivo", C.LiveEvery, C.LiveEvery, system.Live)
	loop("gravação", C.WriteEvery, C.WriteEvery, system.WriteAll)

	-- o servidor fechando espera as gravações de quem saiu (por pouco tempo)
	game:BindToClose(function()
		local started = os.clock()
		task.wait()
		while system.Pending() > 0 and os.clock() - started < 10 do
			task.wait(0.1)
		end
	end)
end

return Ranking
