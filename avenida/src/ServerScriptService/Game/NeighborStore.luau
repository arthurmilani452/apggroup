--[[
	NeighborStore (servidor): os dois DataStores dos VIZINHOS (Config.Neighbors). Só o Game/Neighbors usa.
	- Config.Neighbors.Store: a ficha pública de quem já jogou, só com o que se vê da rua (Shared/NeighborRules). São duas chaves: "u_<id>", a de cada
	  pessoa (para achar a casa de quem invadiu alguém), e "m<nível>", a faixa: as últimas Keep casas daquele nível de máquina.
	- Config.Neighbors.Notes: os recados de quem invadiu, "u_<id>" = até Recados. São lidos e apagados quando a pessoa volta.
	Nunca o save de ninguém, nunca dinheiro. Toda chamada vai com pcall: DataStore fora do ar é faixa vazia, e mais nada. Tudo aqui espera pela rede:
	quem chama está sempre em outra thread.
	  NeighborStore.Make(deps)     - monta com o DataStore, o relógio e a espera de fora (o spec do Lune usa falsos). O que sai:
	    Band(nível, saldo)         - as fichas da faixa, a mais nova primeiro (o que foi lido vale por Cache segundos), ou nil: não deu, ou o saldo acabou
	    Find(id, saldo)            - a ficha de uma pessoa, ou nil. saldo = { Left = n }: cada leitura de verdade gasta uma; uma falha gasta todas
	    Save(ficha, vezes?)        - guarda a ficha na chave dela e na faixa; mudou de nível, sai da faixa antiga. true = guardou
	    Tell(id, recado, vezes?)   - deixa um recado para quem está fora
	    Take(id)                   - os recados que esperavam por ela, e a chave fica limpa
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Rules = require(ReplicatedStorage.Shared.NeighborRules)

local NeighborStore = {}

export type Budget = { Left: number }
export type Deps = {
	Open: (name: string) -> any, -- o DataStore (pode dar erro)
	Now: () -> number, -- segundos Unix
	Wait: (seconds: number) -> (),
	Log: (...any) -> (),
	Real: ((id: number) -> boolean)?, -- esta pessoa pode ser gravada? (sem isto: todas)
}

local C = Config.Neighbors
local CALL_GAP = 0.25 -- espera entre duas chamadas (s)
local TRY_GAP = 2 -- não deu: tenta de novo depois disto (s)

local function keyOf(id: number): string
	return "u_" .. id
end

-- de quem é a chave, para o Roblox saber de quem são os dados (no Studio os ids de teste são negativos, e ele não aceita)
local function tagOf(id: number): { number }?
	return if id > 0 then { id } else nil
end

function NeighborStore.Make(deps: Deps)
	local store = {}
	local bands: { [string]: { At: number, List: { Rules.Record } } } = {}
	local known: { [number]: { At: number, One: Rules.Record? } } = {}

	local function call(fn: () -> any): (boolean, any)
		local ok, got = pcall(fn)
		deps.Wait(CALL_GAP)
		if not ok then
			deps.Log("[NeighborStore] o DataStore não respondeu:", got)
		end
		return ok, got
	end

	local function fresh(at: number): boolean
		return math.abs(deps.Now() - at) < C.Cache
	end

	local function keep(band: string, list: any)
		bands[band] = { At = deps.Now(), List = Rules.List(list, deps.Now()) }
	end

	-- uma leitura de verdade, se ainda há saldo
	local function read(key: string, budget: Budget): (boolean, any)
		if budget.Left <= 0 then
			return false, nil
		end
		budget.Left -= 1
		local ok, got = call(function()
			return deps.Open(C.Store):GetAsync(key)
		end)
		if not ok then
			budget.Left = 0 -- está fora do ar: não insiste nesta busca
		end
		return ok, got
	end

	function store.Band(farm: number, budget: Budget): { Rules.Record }?
		local band = Rules.Band(farm)
		local had = bands[band]
		if not (had and fresh(had.At)) then
			local ok, got = read(band, budget)
			if not ok then
				return nil
			end
			keep(band, got)
		end
		return table.clone(bands[band].List)
	end

	function store.Find(id: number, budget: Budget): Rules.Record?
		local had = known[id]
		if not (had and fresh(had.At)) then
			local ok, got = read(keyOf(id), budget)
			if not ok then
				return nil
			end
			had = { At = deps.Now(), One = Rules.Clean(got, deps.Now()) } -- quem nunca foi guardado também fica anotado, para não perguntar de novo já
			known[id] = had
		end
		return had.One
	end

	local function change(name: string, key: string, fn: (any) -> any, tag: { number }?): (boolean, any)
		return call(function()
			return deps.Open(name):UpdateAsync(key, function(old)
				return fn(old), tag
			end)
		end)
	end

	-- repete até dar certo, no máximo tantas vezes
	local function insist(times: number?, fn: () -> boolean): boolean
		for try = 1, times or 1 do
			if try > 1 then
				deps.Wait(TRY_GAP)
			end
			if fn() then
				return true
			end
		end
		return false
	end

	-- gente inventada nunca é gravada: para quem chama, é como se tivesse dado certo
	local function made(id: number): boolean
		return deps.Real ~= nil and not deps.Real(id)
	end

	function store.Save(record: Rules.Record, times: number?): boolean
		if made(record.Id) then
			return true
		end
		known[record.Id] = { At = deps.Now(), One = record }
		local band = Rules.Band(record.Farm)
		local before: any = nil
		local own = false -- a chave dela já foi: a próxima tentativa só refaz o que faltou
		return insist(times, function()
			own = own or (change(C.Store, keyOf(record.Id), function(old)
				before = old
				return record
			end, tagOf(record.Id)))
			if not own then
				return false
			end
			local was = Rules.Clean(before, deps.Now())
			local left = if was then Rules.Band(was.Farm) else band
			if left ~= band then
				local ok, list = change(C.Store, left, function(old)
					return Rules.Drop(old, record.Id, deps.Now())
				end)
				if ok then
					keep(left, list)
					before = nil
				end
			end
			local ok, list = change(C.Store, band, function(old)
				return Rules.Push(old, record, deps.Now())
			end)
			if ok then
				keep(band, list)
			end
			return ok
		end)
	end

	function store.Tell(id: number, note: Rules.Note, times: number?): boolean
		if made(id) or made(note.Id) then
			return true
		end
		return insist(times, function()
			return (change(C.Notes, keyOf(id), function(old)
				return Rules.AddNote(old, note, deps.Now())
			end, tagOf(id)))
		end)
	end

	function store.Take(id: number): { Rules.Note }
		local ok, got = call(function()
			return deps.Open(C.Notes):GetAsync(keyOf(id))
		end)
		if not ok or got == nil then
			return {} -- quase sempre: ninguém invadiu, e nada é gravado
		end
		local gone, last = call(function()
			return deps.Open(C.Notes):RemoveAsync(keyOf(id))
		end)
		return if gone then Rules.Notes(last, deps.Now()) else {} -- não deu para apagar: fica para a próxima entrada, e ninguém lê duas vezes
	end

	return store
end

return NeighborStore
