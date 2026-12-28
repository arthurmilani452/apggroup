--[[
	NeighborRules: as contas dos VIZINHOS (Config.Neighbors), sem Roblox (o Lune testa). Com pouca gente no servidor, vagas da praça viram a casa de
	jogadores de verdade que estão fora do jogo. Quem lê, grava, monta e paga é o servidor (Game/Neighbors e Game/NeighborStore).
	A ficha guarda só o que se vê da rua: { Id, Name, House, Fence, Farm, Look, Tier, Speed, Pistons, Dog, Guard, At }. Look = o visual que a máquina
	mostra; Tier e Speed = a esteira e o nível dela; At = quando foi guardada (segundos Unix). Nunca dinheiro, nunca o save.
	  NeighborRules.Record(id, nome, save, jogou, agora) - a ficha de quem joga (jogou = segundos de jogo na vida), ou nil: ainda é novato, não tem o que mostrar
	  NeighborRules.Clean(ficha, agora)              - a mesma, sem nada torto (sempre uma tabela nova); nil = não serve, ou já venceu
	  NeighborRules.Band(nível)                      - o nome da faixa ("m3"): um punhado de casas por nível de máquina
	  NeighborRules.Bands(nível)                     - todos os níveis, do mais perto para o mais longe do dele
	  NeighborRules.List(lista, agora)               - a faixa lida: só as fichas que servem, uma por pessoa, a mais nova primeiro
	  NeighborRules.Push(lista, ficha, agora)        - a faixa com mais esta, na frente (no máximo Keep)
	  NeighborRules.Drop(lista, id, agora)           - a faixa sem a desta pessoa (ela mudou de nível)
	  NeighborRules.Home(ficha)                      - os níveis no formato do save, para o PlotBuilder montar a casa como a de qualquer jogador
	  NeighborRules.Away(dono)                       - este dono de casa é um vizinho que está fora (a tabela do Game/Neighbors), e não um Player?
	  NeighborRules.Power(save ou ficha)             - o tamanho da base num número só
	  NeighborRules.Count(pessoas, terrenos)         - quantos vizinhos cabem com tantas pessoas no servidor
	  NeighborRules.Pick(lista, força, papel, sorte) - a ficha certa para o papel (Config.Neighbors.Roles); sorte(n) = um número de 1 a n
	  NeighborRules.Spot(livres, donos, casas)       - em que terreno ele fica: um do lado de alguém, os outros espalhados pela praça
	  NeighborRules.Farthest(vizinhos, donos)        - qual deles devolve o terreno: o mais longe de todo mundo
	  NeighborRules.Loot(save)                       - quanto a invasão paga: um assalto da lojinha da zona mais alta que esta pessoa já roubou
	  NeighborRules.Today(estado, agora)             - o campo Neighbors do save dela, de hoje: { Day, Done = { ids } }
	  NeighborRules.Refuse(estado, id, agora)        - nil, ou por que não pode invadir este (chave do Strings)
	  NeighborRules.Mark(estado, id, agora)          - o estado com este vizinho já invadido hoje
	  NeighborRules.Notes(lista, agora)              - os recados de quem invadiu: { { Id, Name, Took, At } }, o mais novo primeiro
	  NeighborRules.AddNote(lista, recado, agora)    - com mais um (a mesma pessoa outra vez: soma)
]]

local Config = require(script.Parent.Config)
local HomeGuardRules = require(script.Parent.HomeGuardRules)
local MintLook = require(script.Parent.MintLook)
local MissionRules = require(script.Parent.MissionRules)
local ShopBook = require(script.Parent.ShopBook)
local TreadmillRules = require(script.Parent.TreadmillRules)

local NeighborRules = {}

export type Record = {
	Id: number, Name: string, House: number, Fence: number, Farm: number, Look: number, Tier: number, Speed: number,
	Pistons: { [string]: number }, Dog: number, Guard: number, At: number,
}
export type Note = { Id: number, Name: string, Took: number, At: number }
export type Today = { Day: number, Done: { number } }

local C = Config.Neighbors

-- o último nível que está à venda
local function last(levels: any): number
	local best = 0
	for i, def in levels do
		best = if def.Enabled then math.max(best, i) else best
	end
	return best
end

local FARMS, TIERS, STAGES = Config.Farm.MaxLevel, #Config.Treadmill.Tiers, #Config.PlotLook.Mint.Stages
local HOUSES, FENCES = last(Config.House), last(Config.Fence)
local LIFE = C.Days * 86400
local AHEAD = 3600 -- (s) o relógio de outro servidor pode estar um pouco adiantado
local NAME_MAX = 80 -- bytes: um nome público tem 20 letras, e cada uma ocupa até 4

-- um número de verdade; o resto (nil, texto, NaN, infinito) vira `other`
local function number(value: any, other: number): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else other
end

local function level(value: any, low: number, high: number): number
	return math.clamp(math.floor(number(value, low)), low, high)
end

-- o UserId de alguém: inteiro (no Studio os jogadores de teste têm ids negativos)
local function valid(id: any): boolean
	return number(id, 0) ~= 0 and id % 1 == 0
end

local function named(name: any): boolean
	return type(name) == "string" and name ~= "" and #name <= NAME_MAX
end

local function rows(list: any): { any }
	return if type(list) == "table" then list else {}
end

---------------------------------------------------------------------
-- A ficha
---------------------------------------------------------------------

local function pistonsOf(raw: any): { [string]: number }
	local out = {}
	for id, def in Config.Pistons do
		if def.Enabled then
			out[id] = level(if type(raw) == "table" then raw[id] else nil, 0, Config.House[HOUSES].Slots)
		end
	end
	return out
end

-- os níveis que se veem da rua, do save de quem está jogando
local function seen(data: any): any
	local stats = data.Stats
	local farm = level(data.Farm, 1, FARMS)
	return {
		House = data.House, Fence = data.Fence, Farm = farm,
		Look = MintLook.Stage(farm, tonumber(data.MintLook), if type(stats) == "table" then tonumber(stats.Delivered) else nil),
		Tier = TreadmillRules.TierOf(data), Speed = TreadmillRules.LevelOf(data), Pistons = data.Pistons,
		Dog = if type(data.Guards) == "table" then data.Guards.Dog else 0, Guard = if type(data.Guards) == "table" then data.Guards.Guard else 0,
	}
end

function NeighborRules.Clean(raw: any, now: number): Record?
	if type(raw) ~= "table" or not valid(raw.Id) or not named(raw.Name) then
		return nil
	end
	local at = number(raw.At, 0)
	if at > now + AHEAD or now - at > LIFE then
		return nil
	end
	local guards = HomeGuardRules.Clean({ Dog = raw.Dog, Guard = raw.Guard })
	return {
		Id = raw.Id, Name = raw.Name, At = at,
		House = level(raw.House, 1, HOUSES), Fence = level(raw.Fence, 0, FENCES), Farm = level(raw.Farm, 1, FARMS), Look = level(raw.Look, 1, STAGES),
		Tier = level(raw.Tier, 1, TIERS), Speed = level(raw.Speed, 0, Config.Treadmill.MaxLevel), Pistons = pistonsOf(raw.Pistons), Dog = guards.Dog, Guard = guards.Guard,
	}
end

function NeighborRules.Record(id: any, name: any, data: any, played: number, now: number): Record?
	if type(data) ~= "table" or not (number(played, 0) >= Config.Invasion.NewbieShield) then
		return nil -- quem ainda está no escudo de novato não é invadido, nem aqui
	end
	local raw = seen(data)
	raw.Id, raw.Name, raw.At = id, name, now
	return NeighborRules.Clean(raw, now)
end

function NeighborRules.Home(record: Record): any
	return {
		House = record.House, Fence = record.Fence, Farm = record.Farm, MintLook = record.Look,
		Stats = { Delivered = 1e9 }, -- o visual já foi conferido quando a ficha foi feita: aqui ele aparece como ela o deixou
		Treadmill = { Tier = record.Tier, Level = record.Speed, Bar = 0 },
		Pistons = table.clone(record.Pistons),
		Guards = { Dog = record.Dog, Guard = record.Guard, Name = 0, Out = 0 },
	}
end

-- um Player de verdade nem tem o campo Neighbor (perguntar a ele daria erro)
function NeighborRules.Away(holder: any): boolean
	return type(holder) == "table" and holder.Neighbor == true
end

function NeighborRules.Power(from: any): number
	local view = if from.At and from.Tier then from else seen(from)
	local total = 0
	for key, weight in C.Weight do
		total += number(view[key], 0) * weight
	end
	return total
end

---------------------------------------------------------------------
-- As faixas
---------------------------------------------------------------------

function NeighborRules.Band(farm: any): string
	return "m" .. level(farm, 1, FARMS)
end

function NeighborRules.Bands(farm: any): { number }
	local mine = level(farm, 1, FARMS)
	local list = { mine }
	for step = 1, FARMS do
		for _, one in { mine + step, mine - step } do -- o de cima primeiro: é quem dá vontade de passar
			if one >= 1 and one <= FARMS then
				table.insert(list, one)
			end
		end
	end
	return list
end

function NeighborRules.List(list: any, now: number): { Record }
	local out: { Record } = {}
	local at: { [number]: number } = {}
	for _, raw in rows(list) do
		local one = NeighborRules.Clean(raw, now)
		if one then
			local i = at[one.Id]
			if not i then
				table.insert(out, one)
				at[one.Id] = #out
			elseif one.At > out[i].At then
				out[i] = one
			end
		end
	end
	table.sort(out, function(a, b)
		return if a.At ~= b.At then a.At > b.At else a.Id < b.Id
	end)
	return out
end

function NeighborRules.Drop(list: any, id: any, now: number): { Record }
	local out = {}
	for _, one in NeighborRules.List(list, now) do
		if one.Id ~= id and #out < C.Keep then
			table.insert(out, one)
		end
	end
	return out
end

function NeighborRules.Push(list: any, record: Record, now: number): { Record }
	local out = NeighborRules.Drop(list, record.Id, now)
	table.insert(out, 1, record)
	if #out > C.Keep then
		table.remove(out)
	end
	return out
end

---------------------------------------------------------------------
-- Quem aparece, e onde
---------------------------------------------------------------------

function NeighborRules.Count(people: number, plots: number): number
	return math.clamp(C.Count[people] or 0, 0, math.max(0, plots - people - 1))
end

function NeighborRules.Pick(list: { Record }, power: number, role: number, random: (n: number) -> number): Record?
	local aim = C.Roles[(role - 1) % #C.Roles + 1].Aim
	local ranked = {}
	for _, one in list do
		local gap = NeighborRules.Power(one) - power
		local side = aim == 0 or gap * aim > 0 -- maior que a dele quando é para ser maior, menor quando é para ser menor
		table.insert(ranked, { One = one, Side = side, Off = math.abs(gap - aim) })
	end
	table.sort(ranked, function(a, b)
		if a.Side ~= b.Side then
			return a.Side
		elseif a.Off ~= b.Off then
			return a.Off < b.Off
		end
		return a.One.Id < b.One.Id
	end)
	local most = 0
	for i = 1, math.min(C.Among, #ranked) do
		if ranked[i].Side == ranked[1].Side then
			most = i
		end
	end
	return if most > 0 then ranked[math.clamp(random(most), 1, most)].One else nil
end

-- a distância até a casa mais perto (em terrenos)
local function gap(index: number, others: { number }): number
	local best = math.huge
	for _, other in others do
		best = math.min(best, math.abs(index - other))
	end
	return best
end

function NeighborRules.Spot(free: { number }, owners: { number }, houses: { number }): number?
	local best: number?, score = nil, -math.huge
	local alone: { number } = {} -- quem ainda não tem ninguém do lado
	for _, owner in owners do
		local others = {}
		for _, house in houses do
			if house ~= owner then
				table.insert(others, house)
			end
		end
		if gap(owner, others) > 1 then
			table.insert(alone, owner)
		end
	end
	for _, index in free do
		local value = math.min(gap(index, houses), 99) + (if #alone > 0 and gap(index, alone) == 1 then 100 else 0)
		if value > score or (value == score and best ~= nil and index < best) then
			best, score = index, value
		end
	end
	return best
end

function NeighborRules.Farthest(neighbors: { number }, owners: { number }): number?
	local best: number?, score = nil, -math.huge
	for _, index in neighbors do
		local value = math.min(gap(index, owners), 99)
		if value > score or (value == score and best ~= nil and index > best) then
			best, score = index, value
		end
	end
	return best
end

---------------------------------------------------------------------
-- A invasão
---------------------------------------------------------------------

function NeighborRules.Loot(data: any): (number, number)
	local stats = if type(data) == "table" then data.Stats else nil
	local reach = 1
	for id, done in rows(if type(stats) == "table" then stats.ShopsRobbed else nil) do
		local shop = if done == true then ShopBook.Any(id) else nil
		if shop then
			reach = math.max(reach, shop.Zone)
		end
	end
	for zone = reach, 1, -1 do -- a zona dele pode não ter lojinha: vale a de trás
		local id = ShopBook.InZone(zone)
		if id then
			return Config.SmallShops[id].Money, zone
		end
	end
	return 0, 0
end

function NeighborRules.Today(raw: any, now: number): Today
	local day = MissionRules.Day(Config.Missions, now)
	local state: Today = { Day = day, Done = {} }
	if type(raw) == "table" and raw.Day == day then
		for _, id in rows(raw.Done) do
			if valid(id) and not table.find(state.Done, id) then
				table.insert(state.Done, id)
			end
		end
	end
	return state
end

function NeighborRules.Refuse(raw: any, id: any, now: number): string?
	local state = NeighborRules.Today(raw, now)
	if table.find(state.Done, id) then
		return "NEIGHBOR_DONE"
	end
	return if #state.Done >= C.PerDay then "NEIGHBOR_LIMIT" else nil
end

function NeighborRules.Mark(raw: any, id: any, now: number): Today
	local state = NeighborRules.Today(raw, now)
	if valid(id) and not table.find(state.Done, id) then
		table.insert(state.Done, id)
	end
	return state
end

---------------------------------------------------------------------
-- Os recados
---------------------------------------------------------------------

function NeighborRules.Notes(list: any, now: number): { Note }
	local out: { Note } = {}
	for _, raw in rows(list) do
		if type(raw) == "table" and valid(raw.Id) and named(raw.Name) then
			local at, took = number(raw.At, 0), number(raw.Took, 0)
			if took > 0 and at <= now + AHEAD and now - at <= LIFE then
				table.insert(out, { Id = raw.Id, Name = raw.Name, Took = took, At = at })
			end
		end
	end
	table.sort(out, function(a, b)
		return if a.At ~= b.At then a.At > b.At else a.Id < b.Id
	end)
	for i = #out, C.Recados + 1, -1 do
		out[i] = nil
	end
	return out
end

function NeighborRules.AddNote(list: any, note: Note, now: number): { Note }
	local all = NeighborRules.Notes(list, now)
	local new = table.clone(note)
	for i, one in all do
		if one.Id == note.Id then
			new.Took += one.Took
			table.remove(all, i)
			break
		end
	end
	table.insert(all, 1, new)
	return NeighborRules.Notes(all, now)
end

return NeighborRules
