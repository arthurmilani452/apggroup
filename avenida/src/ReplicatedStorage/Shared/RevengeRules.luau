--[[
	RevengeRules: as contas da VINGANÇA (Config.Revenge), sem Roblox (o Lune testa). Quem marca, paga e guarda é o servidor (Game/Revenge); a tela
	só mostra. Levaram dinheiro do cofre da pessoa: o ladrão fica marcado por 24 horas, e invadir ele de volta paga metade a mais.
	`state` é o campo Revenge do save da VÍTIMA: { List = { { Id, Name, Took, Until, Away? } }, Paid = { ["id"] = até quando }, Count, Day, Today }.
	Took = quanto ele levou nestas 24 h (o teto da vingança); Away = quanto disso foi com ela fora do jogo (o recado dos vizinhos): quem pagou foi o
	jogo, dela não saiu nada (nil = nenhum; o save de antes não tem); Until e Paid = segundos Unix do servidor; Count = vinganças da vida; Today = as
	pagas no dia Day.
	  RevengeRules.Clean(state, agora)                  - o que veio do save, sem nada torto nem vencido (sempre uma tabela nova e completa)
	  RevengeRules.Mark(state, id, nome, levou, agora, fora?) - marca o ladrão (o mesmo renova: soma o que levou e o relógio recomeça). Passou de Max: sai
	                                                      o que ia acabar primeiro. fora = foi com ela fora do jogo. Devolve a marca, ou nil
	  RevengeRules.Lost(marca)                          - quanto saiu mesmo do cofre dela: o número que a tela mostra (0 = só invadiu com ela fora)
	  RevengeRules.Find(state, id, agora)               - a marca dele, se ainda está de pé
	  RevengeRules.From(state, id, agora)               - desde quando ele paga: já (agora), quando fizer 24 h da última vingança nele, ou quando o
	                                                      dia virar (as PerDay de hoje acabaram)
	  RevengeRules.Extra(state, id, roubado, renda, agora) - quanto invadir ele agora paga a mais, em dólares inteiros (0 = nada): Share do que ela
	                                                      tirou do cofre dele, sem passar do que ele levou nem de Minutes minutos da máquina dela
	  RevengeRules.Pay(state, id, extra, renda, agora)  - o malote chegou em casa: a marca sai, a conta anda. { Extra, Count, Stamp, New } ou nil. As
	                                                      travas são refeitas aqui; a marca que venceu com o malote na rua ainda vale
	  RevengeRules.Stamp(quantas) / Next(quantas)       - o carimbo de quem tem tantas (0 = nenhum ainda); { Left, Id } do próximo, ou nil no último
	  RevengeRules.Day(agora) / NextDay(agora)          - o dia de Brasília (o das missões), e quando ele vira
	Para a tela (RevengeFX):
	  RevengeRules.Live(lista, agora, bases)            - da lista do State, quem paga agora e está no servidor, o que levou mais primeiro: { { Id, Name,
	                                                      Took, Plot, Away? } }. bases = { [id do dono] = número da base }
	  RevengeRules.Seal(carimbo, até) / Sealed(texto, agora) - o atributo Juros do terreno ("2|1798200600"): escreve, e lê (nil = nenhum, ou já passou)
]]

local Config = require(script.Parent.Config)
local MissionRules = require(script.Parent.MissionRules)

local RevengeRules = {}

export type Mark = { Id: number, Name: string, Took: number, Until: number, Away: number? }
export type State = { List: { Mark }, Paid: { [string]: number }, Count: number, Day: number, Today: number }
export type Paid = { Extra: number, Count: number, Stamp: number, New: boolean }

local C = Config.Revenge
local SPAN = C.Hours * 3600
local NAMELESS = "???"

-- um número de verdade; o resto (nil, texto, NaN, infinito) vira `other`
local function number(value: any, other: number): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else other
end

-- o UserId de alguém: inteiro (no Studio os jogadores de teste têm ids negativos)
local function valid(id: any): boolean
	return number(id, 0) ~= 0 and id % 1 == 0
end

function RevengeRules.Day(now: number): number
	return MissionRules.Day(Config.Missions, now)
end

function RevengeRules.NextDay(now: number): number
	return MissionRules.NextAt(Config.Missions, now)
end

-- o Away de uma marca, do save ou da tela: nunca mais que o Took dela, e nil quando não há
local function away(one: any): number?
	local paid = math.clamp(number(one.Away, 0), 0, math.max(0, number(one.Took, 0)))
	return if paid > 0 then paid else nil
end

function RevengeRules.Lost(one: any): number
	return math.floor(math.max(0, number(one.Took, 0)) - (away(one) or 0))
end

---------------------------------------------------------------------
-- O save
---------------------------------------------------------------------

local function indexOf(list: { Mark }, id: any): number?
	for i, one in list do
		if one.Id == id then
			return i
		end
	end
	return nil
end

function RevengeRules.Clean(raw: any, now: number): State
	local box = if type(raw) == "table" then raw else {}
	local day = RevengeRules.Day(now)
	local state: State = {
		List = {},
		Paid = {},
		Count = math.max(0, math.floor(number(box.Count, 0))),
		Day = math.max(0, math.floor(number(box.Day, 0))),
		Today = 0,
	}
	if state.Day == day then
		state.Today = math.max(0, math.floor(number(box.Today, 0)))
	end
	for _, one in if type(box.List) == "table" then box.List else {} do
		if #state.List >= C.Max then
			break
		end
		if type(one) == "table" and valid(one.Id) and not indexOf(state.List, one.Id) then
			local took, untilAt = number(one.Took, 0), math.min(number(one.Until, 0), now + SPAN)
			if took > 0 and untilAt > now then
				table.insert(state.List, { Id = one.Id, Name = if type(one.Name) == "string" and one.Name ~= "" then one.Name else NAMELESS, Took = took, Until = untilAt, Away = away(one) })
			end
		end
	end
	for id, untilAt in if type(box.Paid) == "table" then box.Paid else {} do
		local at = math.min(number(untilAt, 0), now + SPAN)
		if type(id) == "string" and at > now then
			state.Paid[id] = at
		end
	end
	return state
end

---------------------------------------------------------------------
-- A marca
---------------------------------------------------------------------

function RevengeRules.Find(state: State, id: any, now: number): Mark?
	local i = indexOf(state.List, id)
	local one = if i then state.List[i] else nil
	return if one and one.Until > now then one else nil
end

function RevengeRules.Mark(state: State, id: any, name: any, took: any, now: number, outside: boolean?): Mark?
	if not valid(id) or not (number(took, 0) > 0) then
		return nil
	end
	local old = RevengeRules.Find(state, id, now)
	local paid = (if old then old.Away or 0 else 0) + (if outside then took else 0)
	local new: Mark = {
		Id = id,
		Name = if type(name) == "string" and name ~= "" then name else NAMELESS,
		Took = took + (if old then old.Took else 0),
		Until = now + SPAN,
		Away = if paid > 0 then paid else nil,
	}
	local at = indexOf(state.List, id)
	if at then
		state.List[at] = new
		return new
	end
	table.insert(state.List, new)
	while #state.List > C.Max do
		local first = 1
		for i, one in state.List do
			if one.Until < state.List[first].Until then
				first = i
			end
		end
		table.remove(state.List, first)
	end
	return new
end

---------------------------------------------------------------------
-- Quanto paga, e desde quando
---------------------------------------------------------------------

function RevengeRules.From(state: State, id: any, now: number): number
	local from = math.max(now, number(state.Paid[tostring(id)], 0))
	local today = if state.Day == RevengeRules.Day(now) then state.Today else 0
	return if today >= C.PerDay then math.max(from, RevengeRules.NextDay(now)) else from
end

-- o teto: nunca mais que Minutes minutos da máquina de dinheiro dela
local function top(income: any): number
	return math.floor(C.Minutes * 60 * math.max(0, number(income, 0)))
end

function RevengeRules.Extra(state: State, id: any, stolen: any, income: any, now: number): number
	local one = RevengeRules.Find(state, id, now)
	if not one or RevengeRules.From(state, id, now) > now then
		return 0
	end
	return math.floor(math.min(math.max(0, number(stolen, 0)) * C.Share, one.Took, top(income)))
end

function RevengeRules.Pay(state: State, id: any, extra: any, income: any, now: number): Paid?
	local money = math.floor(math.min(number(extra, 0), top(income)))
	if not valid(id) or money < 1 or RevengeRules.From(state, id, now) > now then
		return nil
	end
	local day = RevengeRules.Day(now)
	local before = RevengeRules.Stamp(state.Count)
	state.Today = (if state.Day == day then state.Today else 0) + 1
	state.Day = day
	state.Count += 1
	state.Paid[tostring(id)] = now + SPAN
	local at = indexOf(state.List, id)
	if at then
		table.remove(state.List, at)
	end
	local stamp = RevengeRules.Stamp(state.Count)
	return { Extra = money, Count = state.Count, Stamp = stamp, New = stamp > before }
end

---------------------------------------------------------------------
-- O carimbo
---------------------------------------------------------------------

function RevengeRules.Stamp(count: any): number
	local best = 0
	for i, stamp in C.Stamps do
		if number(count, 0) >= stamp.At then
			best = i
		end
	end
	return best
end

function RevengeRules.Next(count: any): { Left: number, Id: string }?
	local have = math.max(0, math.floor(number(count, 0)))
	local stamp = C.Stamps[RevengeRules.Stamp(have) + 1]
	return if stamp then { Left = stamp.At - have, Id = stamp.Id } else nil
end

---------------------------------------------------------------------
-- A tela
---------------------------------------------------------------------

export type Live = { Id: number, Name: string, Took: number, Plot: number, Away: number? }

function RevengeRules.Live(list: any, now: number, plots: { [number]: number }): { Live }
	local out: { Live } = {}
	for _, one in if type(list) == "table" then list else {} do
		local plot = if type(one) == "table" and valid(one.Id) then plots[one.Id] else nil
		if plot and number(one.From, math.huge) <= now and number(one.Until, 0) > now then
			table.insert(out, { Id = one.Id, Name = if type(one.Name) == "string" then one.Name else NAMELESS, Took = math.max(0, number(one.Took, 0)), Plot = plot, Away = away(one) })
		end
	end
	table.sort(out, function(a, b)
		return if a.Took == b.Took then a.Id < b.Id else a.Took > b.Took
	end)
	return out
end

function RevengeRules.Seal(stamp: number, untilAt: number): string
	return stamp .. "|" .. math.floor(untilAt)
end

function RevengeRules.Sealed(text: any, now: number): number?
	local stamp, untilAt = string.match(if type(text) == "string" then text else "", "^(%d+)|(%d+)$")
	local index = tonumber(stamp)
	return if index and C.Stamps[index] and tonumber(untilAt) :: number > now then index else nil
end

return RevengeRules
