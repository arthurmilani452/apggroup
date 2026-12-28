--[[
	Neighbors (servidor): os VIZINHOS (Config.Neighbors; as contas no Shared/NeighborRules, os DataStores no NeighborStore). Com pouca gente no
	servidor, duas ou três vagas da praça viram a casa de jogadores de verdade que estão fora do jogo: a mesma casa, o muro, a máquina, a esteira, o
	cachorro e o segurança que eles deixaram, com o nome no portão. É casa, nunca gente: ninguém anda por eles.
	- Quem aparece: primeiro quem invadiu alguém daqui nas últimas 24 h (a VINGANÇA vale com ele fora); depois um um pouco melhor, um parecido e um
	  mais fraco. Nunca quem está no servidor, nem quem é da mesma quadrilha.
	- A vaga é de quem chega: precisou do terreno, um vizinho sai na hora (Yield, dentro do Plots.Assign). Quem estava na casa dele vai para a rua.
	  Fora isso, ninguém some nem aparece com gente por perto.
	- Para os outros sistemas, o dono da casa é um "ghost": { UserId, Name, DisplayName, Neighbor = true, Index, Data }, uma tabela no lugar do Player
	  (Plots.HolderOf). Data tem o formato do save, mas nasce da ficha pública e morre com a casa: não é o save de ninguém e nunca é gravado.
	- Invadir: as regras de sempre do Invasion. O dinheiro é do jogo (Loot), cada vizinho uma vez por dia e PerDay por dia para cada pessoa; a conta fica
	  no save de quem invadiu (Neighbors). O dono de verdade recebe um recado e, quando volta, a marca da vingança.
	  Neighbors.OnLoaded(player)            - o save chegou, antes do terreno: a casa dele, se estava aqui, vai embora; e os recados que o esperavam
	  Neighbors.OnPlayerRemoving(player)    - guarda a ficha dele
	  Neighbors.Yield()                     - um terreno de volta, já (nil: não há vizinho)
	  Neighbors.Refuse(player, dono)        - nil, ou por que ele não pode invadir este (chave do Strings)
	  Neighbors.Friend(player, dono)        - os dois são da mesma quadrilha?
	  Neighbors.Loot(player)                - quanto a invasão paga a ele
	  Neighbors.Stolen(player, dono, valor) - o malote saiu: a conta do dia, o recado e a medição
	  Neighbors.Avenged(player, m)          - o malote de um vizinho chegou com a vingança paga: a medição
	  Neighbors.PlotOf(id)                  - o número do terreno em que está a casa desta pessoa (que está fora), ou nil
	  Neighbors.Bases()                     - as casas de pé: { { Plot = número do terreno, Id, Name, Income, Level } }. Income = a máquina pura
	                                          (Formulas.FarmIncome); Level = o nível da esteira
	  Neighbors.Back(player)                - quem invadiu a casa dele enquanto estava fora: { { Id, Name } }, ou nil (o cartão da volta)
	  Neighbors.Make(deps)                  - as mesmas regras com o relógio, os terrenos e os DataStores de fora (o spec do Lune usa falsos)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Formulas = require(ReplicatedStorage.Shared.Formulas)
local RevengeRules = require(ReplicatedStorage.Shared.RevengeRules)
local Rules = require(ReplicatedStorage.Shared.NeighborRules)
local TreadmillRules = require(ReplicatedStorage.Shared.TreadmillRules)
local NeighborStore = require(script.Parent.NeighborStore)
local Registry = require(script.Parent.Registry)

local Neighbors = {}

local C = Config.Neighbors

-- no fim do nome dos DataStores: "" no jogo; "_check" nas conferências ao vivo e no Studio (nunca mexem nas fichas de verdade)
Neighbors.StoreSuffix = ""
Neighbors.Warn = warn -- o spec troca

export type Ghost = { UserId: number, Name: string, DisplayName: string, Neighbor: boolean, Index: number, Data: any }
export type Home = { Ghost: Ghost, Record: Rules.Record, Role: number, Robbed: number? } -- Role 0 = invadiu alguém daqui; Robbed = quando levaram por último
export type Person = { Player: any, Id: number, Name: string, Plot: number, Data: any }
export type Deps = {
	Now: () -> number, -- segundos Unix
	People: () -> { Person }, -- quem está jogando, com save aberto e terreno
	Profile: (player: any) -> any?,
	Played: (player: any) -> number, -- segundos de jogo na vida
	Lots: () -> ({ number }, number), -- os terrenos vagos, e quantos existem
	Settle: (index: number, ghost: Ghost) -> boolean, -- levanta a casa
	Vacate: (index: number) -> (),
	Inside: (index: number) -> boolean, -- tem gente dentro do terreno (ou da casa)
	Near: (index: number) -> boolean, -- ou perto dele
	Mates: (player: any) -> { [number]: boolean }, -- os da mesma quadrilha
	Random: (n: number) -> number, -- de 1 a n
	Later: (fn: () -> ()) -> (), -- em outra thread
	Told: (player: any) -> (), -- os recados já estão no save: mostrar
	Event: (player: any, name: string, value: number, fields: { [string]: string }?) -> (),
	Store: any, -- NeighborStore.Make
}

local LEAVE_TRIES = 3 -- quem saiu não tem próxima volta: tenta de novo algumas vezes
local MATES_FOR = 5 -- (s) a lista da quadrilha de alguém vale este tempo

-- sem carregar, só-leitura ou já saindo: o que se desse agora se perderia
local function open(profile: any): boolean
	return type(profile) == "table" and type(profile.Data) == "table" and profile.CanSave == true and profile.Final ~= true
end

function Neighbors.Make(deps: Deps)
	local system = {}
	local homes: { [number]: Home } = {} -- por terreno
	local queue: { { Record: Rules.Record, Role: number } } = {} -- já escolhidos, esperando a vez de levantar
	local back: { [any]: { { Id: number, Name: string } } } = {}
	local searchAt, buildAt = 0, 0 -- quando procurar de novo, e quando a próxima casa pode levantar
	local saveAt: number? = nil
	local searching = false
	local turn = 0 -- de quem é a vez de servir de medida
	local pending = 0

	local function dataOf(player: any): any
		local profile: any = deps.Profile(player)
		return if open(profile) then profile.Data else nil
	end

	-- os da quadrilha dela: a pergunta monta uma lista inteira, e cada golpe no portão passa por aqui
	local mates: { [any]: { At: number, Set: { [number]: boolean } } } = setmetatable({}, { __mode = "k" }) :: any
	local function matesOf(player: any): { [number]: boolean }
		local had = mates[player]
		if not had or math.abs(deps.Now() - had.At) >= MATES_FOR then
			had = { At = deps.Now(), Set = deps.Mates(player) }
			mates[player] = had
		end
		return had.Set
	end

	local function later(what: string, fn: () -> ())
		pending += 1
		deps.Later(function()
			local ok, err = pcall(fn)
			pending -= 1
			if not ok then
				Neighbors.Warn("[Neighbors] " .. what .. " falhou:", err)
			end
		end)
	end

	local function soon()
		searchAt = math.min(searchAt, deps.Now() + C.First)
	end

	local function count(): number
		local n = 0
		for _ in homes do
			n += 1
		end
		return n
	end

	local function plotOf(id: number): number?
		for index, home in homes do
			if home.Ghost.UserId == id then
				return index
			end
		end
		return nil
	end

	local function leave(index: number)
		if not homes[index] then
			return
		end
		homes[index] = nil
		local ok, err = pcall(deps.Vacate, index)
		if not ok then
			Neighbors.Warn("[Neighbors] tirar a casa do terreno " .. index .. " falhou:", err)
		end
	end

	local function settle(index: number, record: Rules.Record, role: number): boolean
		local data = Rules.Home(record)
		data.Vault = math.floor(Formulas.VaultCap(record.House, record.Farm) * C.Pile) -- só a pilha que se vê lá dentro: ninguém sabe quanto ele tem
		data.ProtectedUntil, data.ShieldUntil = 0, 0
		local ghost: Ghost = { UserId = record.Id, Name = record.Name, DisplayName = record.Name, Neighbor = true, Index = index, Data = data }
		homes[index] = { Ghost = ghost, Record = record, Role = role }
		local ok, done = pcall(deps.Settle, index, ghost)
		if not ok or not done then
			Neighbors.Warn("[Neighbors] levantar a casa no terreno " .. index .. " falhou:", done)
			leave(index)
			return false
		end
		return true
	end

	local function owners(people: { Person }): { number }
		local list = {}
		for _, person in people do
			table.insert(list, person.Plot)
		end
		return list
	end

	-- quem invadiu alguém daqui e paga vingança agora, do que levou mais ao que levou menos. Já invadido de volta hoje: não precisa vir
	local function thieves(people: { Person }, now: number): { number }
		local marks = {}
		for _, person in people do
			local state = RevengeRules.Clean(person.Data.Revenge, now)
			for _, mark in state.List do
				if RevengeRules.From(state, mark.Id, now) <= now and Rules.Refuse(person.Data.Neighbors, mark.Id, now) == nil then
					table.insert(marks, mark)
				end
			end
		end
		table.sort(marks, function(a, b)
			return if a.Took ~= b.Took then a.Took > b.Took else a.Id < b.Id
		end)
		local list = {}
		for _, mark in marks do
			table.insert(list, mark.Id)
		end
		return list
	end

	-- todo mundo daqui já invadiu este hoje: não tem mais graça
	local function spent(people: { Person }, id: number, now: number): boolean
		for _, person in people do
			if not table.find(Rules.Today(person.Data.Neighbors, now).Done, id) then
				return false
			end
		end
		return #people > 0
	end

	local function here(people: { Person }): { [number]: boolean }
		local set = {}
		for _, person in people do
			set[person.Id] = true
		end
		return set
	end

	-- quem está aqui e quem é da quadrilha de alguém daqui
	local function kin(people: { Person }): { [number]: boolean }
		local set = here(people)
		for _, person in people do
			for id in matesOf(person.Player) do
				set[id] = true
			end
		end
		return set
	end

	-- quem não pode ser vizinho agora
	local function barred(people: { Person }): { [number]: boolean }
		local set = kin(people)
		for _, home in homes do
			set[home.Ghost.UserId] = true
		end
		for _, one in queue do
			set[one.Record.Id] = true
		end
		return set
	end

	-- espera pelo DataStore: o que achou entra na fila, e o passo confere tudo de novo antes de levantar
	local function search(people: { Person }, need: number)
		local now = deps.Now()
		local budget = { Left = C.Reads }
		local out = barred(people)
		local function add(record: Rules.Record, role: number)
			out[record.Id] = true
			need -= 1
			table.insert(queue, { Record = record, Role = role })
		end
		for _, id in thieves(people, now) do
			local record = if out[id] then nil else deps.Store.Find(id, budget)
			if record then
				add(record, 0)
			end
		end
		if need <= 0 then
			return
		end
		turn += 1
		local person = people[(turn - 1) % #people + 1]
		local pool = {}
		for i, farm in Rules.Bands(person.Data.Farm) do
			local list = deps.Store.Band(farm, budget)
			if not list or (i > C.Reads and #pool >= C.Among * need) then
				break
			end
			for _, one in list do
				if not out[one.Id] and not spent(people, one.Id, now) then
					table.insert(pool, one)
				end
			end
		end
		local power = Rules.Power(person.Data)
		local taken = {}
		for _, home in homes do
			taken[home.Role] = true
		end
		for _, one in queue do
			taken[one.Role] = true
		end
		for step = 1, #C.Roles * 2 do -- primeiro os papéis que faltam; depois, qualquer um
			local role = (step - 1) % #C.Roles + 1
			local one = if need > 0 and (step > #C.Roles or not taken[role]) then Rules.Pick(pool, power, role, deps.Random) else nil
			if one then
				table.remove(pool, table.find(pool, one) :: number)
				add(one, role)
			end
		end
	end

	-- um vizinho comum que pode sair sem ninguém ver: o mais longe de todo mundo
	local function idle(people: { Person }): number?
		local list = {}
		for index, home in homes do
			if home.Role > 0 and not deps.Near(index) then
				table.insert(list, index)
			end
		end
		return Rules.Farthest(list, owners(people))
	end

	-- levanta o primeiro da fila que ainda serve
	local function build(people: { Person }, room: number, free: { number })
		local out = kin(people)
		while #queue > 0 do
			local one = table.remove(queue, 1) :: any
			local fits = not out[one.Record.Id] and not plotOf(one.Record.Id)
			if fits and count() >= room then
				local spare = if one.Role == 0 and room > 0 then idle(people) else nil -- quem invadiu tem prioridade: um comum dá o lugar
				if spare then
					leave(spare)
					table.insert(free, spare)
				else
					fits = false
				end
			end
			if fits then
				local calm, houses = {}, owners(people)
				for _, index in free do
					if not deps.Near(index) then -- ninguém fica preso numa parede, nem na esteira e na placa, que ficam do lado de fora do muro
						table.insert(calm, index)
					end
				end
				for index in homes do
					table.insert(houses, index)
				end
				local spot = Rules.Spot(calm, owners(people), houses)
				if spot then
					settle(spot, one.Record, one.Role)
				end
				return
			end
		end
	end

	function system.Step()
		local now = deps.Now()
		local people = deps.People()
		if #people == 0 then
			return
		end
		local present, friends = here(people), kin(people)
		for index, home in table.clone(homes) do
			local id = home.Ghost.UserId
			if present[id] then
				leave(index)
			elseif friends[id] and not deps.Near(index) then -- chegou gente do bando dele, que não pode invadir esta: dá lugar a outra
				leave(index)
				soon()
			end
		end
		-- quem está jogando também é guardado, de tempos em tempos
		saveAt = saveAt or now + C.Every
		if now >= saveAt :: number then
			saveAt = now + C.Every
			later("guardar quem joga", function()
				for _, person in people do
					local record = Rules.Record(person.Id, person.Name, person.Data, deps.Played(person.Player), now)
					if record and not deps.Store.Save(record) then
						return -- o DataStore está fora: fica para a próxima volta
					end
				end
			end)
		end
		local free, total = deps.Lots()
		local room = Rules.Count(#people, total)
		if count() > room then -- chegou gente: um de cada vez, sem ninguém por perto
			local list = {}
			for index in homes do
				if not deps.Near(index) then
					table.insert(list, index)
				end
			end
			local out = Rules.Farthest(list, owners(people))
			if out then
				leave(out)
			end
			return
		end
		for index, home in table.clone(homes) do
			if home.Robbed and now - home.Robbed >= C.Swap and spent(people, home.Ghost.UserId, now) and not deps.Near(index) then
				leave(index)
				soon()
				return
			end
		end
		if #queue > 0 then
			if now >= buildAt then
				buildAt = now + C.Gap
				build(people, room, free)
			end
			return
		end
		if now < searchAt or searching or room == 0 then
			return
		end
		searchAt = now + C.Again
		local wanted = count() < room
		for _, id in thieves(people, now) do
			wanted = wanted or not (present[id] or plotOf(id))
		end
		if wanted then
			searching = true
			later("procurar vizinho", function()
				local ok, err = pcall(search, people, room - count())
				searching = false
				if not ok then
					error(err, 0)
				end
			end)
		end
	end

	---------------------------------------------------------------------
	-- Quem chega e quem sai
	---------------------------------------------------------------------

	function system.OnLoaded(player: any)
		soon()
		local index = plotOf(player.UserId)
		if index then
			leave(index)
		end
		if not dataOf(player) then
			return
		end
		later("ler os recados", function()
			local notes = deps.Store.Take(player.UserId)
			local data = dataOf(player)
			if #notes == 0 or not data then
				return
			end
			local now = deps.Now()
			local same = matesOf(player)
			local state = RevengeRules.Clean(data.Revenge, now)
			local list = {}
			for i = #notes, 1, -1 do -- do mais antigo ao mais novo: se não couber, sai o mais antigo
				local note = notes[i]
				if note.Id ~= player.UserId and not same[note.Id] then -- da mesma quadrilha não se marca
					RevengeRules.Mark(state, note.Id, note.Name, note.Took, now, true) -- com ele fora: quem pagou foi o jogo, e a tela não diz LEVOU
					table.insert(list, 1, { Id = note.Id, Name = note.Name })
				end
			end
			if #list > 0 then
				data.Revenge = state
				back[player] = list
				soon() -- a casa de quem invadiu vem para a praça
				deps.Told(player)
			end
		end)
	end

	function system.OnPlayerRemoving(player: any)
		back[player] = nil
		soon()
		local data = dataOf(player)
		local record = if data then Rules.Record(player.UserId, player.DisplayName, data, deps.Played(player), deps.Now()) else nil
		if record then
			later("guardar quem saiu", function()
				deps.Store.Save(record, LEAVE_TRIES)
			end)
		end
	end

	function system.Yield(): number?
		local all, calm = {}, {}
		for index in homes do
			table.insert(all, index)
			if not deps.Inside(index) then
				table.insert(calm, index)
			end
		end
		local index = Rules.Farthest(if #calm > 0 then calm else all, owners(deps.People()))
		if index then
			leave(index)
		end
		return index
	end

	---------------------------------------------------------------------
	-- A invasão
	---------------------------------------------------------------------

	function system.Refuse(player: any, ghost: Ghost): string?
		local data = dataOf(player)
		return if data then Rules.Refuse(data.Neighbors, ghost.UserId, deps.Now()) else nil
	end

	function system.Friend(player: any, ghost: Ghost): boolean
		return matesOf(player)[ghost.UserId] == true
	end

	function system.Loot(player: any): number
		return (Rules.Loot(dataOf(player)))
	end

	function system.Stolen(player: any, ghost: Ghost, amount: number)
		local data = dataOf(player)
		if not data then
			return
		end
		local now = deps.Now()
		data.Neighbors = Rules.Mark(data.Neighbors, ghost.UserId, now)
		local home = homes[ghost.Index]
		if home and home.Ghost == ghost then
			home.Robbed = now
			ghost.Data.Vault = math.max(Config.Invasion.MinVault, math.floor(ghost.Data.Vault * (1 - Config.Invasion.StealCut))) -- a pilha de lá baixa, como em qualquer cofre
		end
		later("deixar o recado", function()
			deps.Store.Tell(ghost.UserId, { Id = player.UserId, Name = player.DisplayName, Took = amount, At = now }, LEAVE_TRIES)
		end)
		local _, zone = Rules.Loot(data)
		deps.Event(player, C.Event, amount, { zona = tostring(zone) })
	end

	function system.Avenged(player: any, m: any)
		if type(m) == "table" and m.Neighbor and type(m.Revenge) == "table" and m.Revenge.Done == true then
			deps.Event(player, C.EventRevenge, m.Revenge.Extra)
		end
	end

	---------------------------------------------------------------------
	-- Para os outros sistemas
	---------------------------------------------------------------------

	function system.PlotOf(id: any): number?
		return plotOf(id)
	end

	function system.Home(index: number): Home?
		return homes[index]
	end

	function system.Bases(): { { Plot: number, Id: number, Name: string, Income: number, Level: number } }
		local list = {}
		for index, home in homes do
			local ghost = home.Ghost
			table.insert(list, { Plot = index, Id = ghost.UserId, Name = ghost.DisplayName, Income = Formulas.FarmIncome(home.Record.Farm), Level = TreadmillRules.LevelOf(ghost.Data) })
		end
		table.sort(list, function(a, b)
			return a.Plot < b.Plot
		end)
		return list
	end

	function system.Back(player: any): { { Id: number, Name: string } }?
		return back[player]
	end

	function system.Pending(): number
		return pending
	end

	return system
end

---------------------------------------------------------------------
-- No Roblox
---------------------------------------------------------------------

local system: any = nil

-- as portas que a conferência ao vivo troca (lá não há jogadores de verdade): quem está no servidor, e o DataStore pelo nome
function Neighbors.PlayerList(): { any }
	return game:GetService("Players"):GetPlayers()
end

function Neighbors.Open(name: string): any
	return game:GetService("DataStoreService"):GetDataStore(name .. Neighbors.StoreSuffix)
end

-- um erro daqui nunca segura a entrada, a saída nem a invasão de ninguém; desligado, responde como se não houvesse vizinho
local function hook(name: string, fallback: any): (...any) -> any
	return function(...: any): any
		if not system then
			return fallback
		end
		local ok, got = pcall(system[name], ...)
		if not ok then
			Neighbors.Warn("[Neighbors] " .. name .. " falhou:", got)
			return fallback
		end
		return got
	end
end

Neighbors.OnLoaded = hook("OnLoaded", nil)
Neighbors.OnPlayerRemoving = hook("OnPlayerRemoving", nil)
Neighbors.Yield = hook("Yield", nil)
Neighbors.Refuse = hook("Refuse", nil)
Neighbors.Friend = hook("Friend", false)
Neighbors.Loot = hook("Loot", 0)
Neighbors.Stolen = hook("Stolen", nil)
Neighbors.Avenged = hook("Avenged", nil)
Neighbors.PlotOf = hook("PlotOf", nil)
Neighbors.Back = hook("Back", nil)
Neighbors.Home = hook("Home", nil)
Neighbors.Step = hook("Step", nil)

function Neighbors.Bases(): { any }
	return hook("Bases", nil)() or {}
end

function Neighbors.Init()
	if not C.On then
		return
	end
	if game:GetService("RunService"):IsStudio() then
		Neighbors.StoreSuffix = "_check"
	end
	local dice = Random.new()

	system = Neighbors.Make({
		Now = os.time,
		People = function()
			local list = {}
			for _, player in Neighbors.PlayerList() do
				local profile, index = Registry.Data.Get(player), Registry.Plots.IndexOf(player)
				if index and open(profile) then
					table.insert(list, { Player = player, Id = player.UserId, Name = player.DisplayName, Plot = index, Data = profile.Data })
				end
			end
			return list
		end,
		Profile = function(player)
			return Registry.Data.Get(player)
		end,
		Played = function(player)
			return Registry.Data.PlayTimeNow(player)
		end,
		Lots = function()
			return Registry.Plots.Vacant()
		end,
		Settle = function(index, ghost)
			return Registry.Plots.Settle(index, ghost)
		end,
		Vacate = function(index)
			Registry.Plots.Vacate(index)
		end,
		Inside = function(index)
			return Registry.Plots.Crowded(index, 0)
		end,
		Near = function(index)
			return Registry.Plots.Crowded(index, C.Near)
		end,
		Mates = function(player)
			local set = {}
			local state = if Registry.Gangs then Registry.Gangs.State(player) else nil
			for _, member in if state and state.Members then state.Members else {} do
				set[member.Id] = true
			end
			return set
		end,
		Random = function(n)
			return dice:NextInteger(1, n)
		end,
		Later = task.defer,
		Told = function(player)
			Registry.Economy.Push(player) -- a marca e o recado vão no State
		end,
		Event = function(player, name, value, fields)
			if Registry.Analytics then
				Registry.Analytics.Log(player, name, value, fields)
			end
		end,
		Store = NeighborStore.Make({
			Open = function(name)
				return Neighbors.Open(name)
			end,
			Now = os.time,
			Wait = task.wait,
			Log = warn,
			Real = function(id)
				return id > 0 or Neighbors.StoreSuffix ~= "" -- os ids de teste são negativos: nos DataStores do jogo, só gente de verdade
			end,
		}),
	})

	task.spawn(function()
		while true do
			task.wait(C.Tick)
			Neighbors.Step()
		end
	end)

	-- o servidor fechando espera as fichas de quem saiu (por pouco tempo)
	game:BindToClose(function()
		local started = os.clock()
		task.wait()
		while system.Pending() > 0 and os.clock() - started < 10 do
			task.wait(0.1)
		end
	end)
end

return Neighbors
