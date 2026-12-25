--[[
	TomorrowRules: as contas do amanhã (Config.Tomorrow), sem Roblox (o Lune testa): a mala da terceira entrega, os dias de quem volta, o que o
	bilhete mostra e a ordem da chegada. Quem dá, conta e grava é o servidor (Game/Tomorrow); a tela (Tomorrow, TomorrowCard) só mostra.
	O campo do save: Tomorrow = { Mala = já ganhou a mala do amanhã, Days = em quantos dias diferentes já jogou, Last = o último deles }.
	O dia é o de Brasília, o mesmo das missões e da senha do dia (MissionRules.Day).
	  TomorrowRules.Due(data, casa)                   - a mala do amanhã é nesta entrega? (Stats.Delivered já conta com ela; casa = há bancada)
	  TomorrowRules.Ready(agora)                      - a hora em que ela abre: 12 h, e nunca no mesmo dia
	  TomorrowRules.Find(achados, prometidos)         - o achado que ela guarda: o primeiro que falta em Config.Tomorrow.Finds; nil = tem os oito
	  TomorrowRules.Visit(estado, vistoEm, agora)     - (o estado novo, voltou?): o dia conta uma vez; faltar não tira nada
	  TomorrowRules.Gift(Config, data, agora, renda)  - o presente do dia seguinte: { Kind = "Natal" | "Carimbo", Items = { { kind, amount, id? } } }
	  TomorrowRules.Lines(amanha, malas, agora)       - as coisas certas do bilhete, no máximo três: { Id = "Gift" | "Mala" | "Turn" | "Night", ... }
	  TomorrowRules.When(hora, agora, fuso, lingua)   - { Key, Time }: a chave do texto ("hoje às", "amanhã às") e a hora no relógio da pessoa
	  TomorrowRules.Show(jaViu, segundos, quantas)    - o bilhete pode aparecer sozinho?
	  TomorrowRules.Arrival(espera)                   - a ordem da chegada: { "Night", "Stamp", "Mala", "Noel", "Wanted" } só com o que há
	  TomorrowRules.Queue(dia novo?) / Next(fila, ordem, agora) / May(fila, ordem, id, agora, saudando) / Came(fila, id, agora)
	                                                  - a vez de cada um abrir sozinho: um por vez, com um respiro entre eles
	  TomorrowRules.Small(id) / Over(fila, ordem, agora, saudando)   - quem dá o "VOCÊ VOLTOU!" é o cartão pequeno? / a chegada acabou?
	  TomorrowRules.Idle(fila, ordem, agora)          - a chegada não tem mais nada para abrir sozinha: dá para o bilhete
]]

local Config = require(script.Parent.Config)
local MissionRules = require(script.Parent.MissionRules)
local NatalRules = require(script.Parent.NatalRules)

local TomorrowRules = {}

export type State = { Mala: boolean, Days: number, Last: number }
export type Item = { kind: string, amount: number, id: string? }
export type Gift = { Kind: string, Items: { Item } }
export type Queue = { On: boolean, Came: { [string]: boolean }, First: string?, Free: number }
export type Line = { Id: string, Gift: Gift?, Mala: any, At: number?, Money: number? }

local T = Config.Tomorrow
local RANK: { [string]: number } = {}
for i, kind in Config.Malas.Order do
	RANK[kind] = i
end

-- um número de verdade; o resto (nil, texto, NaN, infinito) vale 0
local function number(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else 0
end

local function field(box: any, key: string): any
	return if type(box) == "table" then box[key] else nil
end

---------------------------------------------------------------------
-- A mala do amanhã
---------------------------------------------------------------------

function TomorrowRules.Due(data: any, home: boolean): boolean
	return home and number(field(field(data, "Stats"), "Delivered")) >= T.At and field(field(data, "Tomorrow"), "Mala") ~= true
end

function TomorrowRules.Ready(now: number): number
	local ready = now + Config.Malas.Kinds[T.Kind].Time
	local midnight = MissionRules.NextAt(Config.Missions, now)
	local late = now - (midnight - 86400) < T.Dawn * 3600 -- de madrugada ainda é a noite de ontem: depois de dormir já é o amanhã dele
	return if late then ready else math.max(ready, midnight)
end

function TomorrowRules.Find(found: any, promised: any): string?
	for _, id in T.Finds do
		if not field(found, id) and not field(promised, id) then
			return id
		end
	end
	return nil
end

---------------------------------------------------------------------
-- Os dias da pessoa
---------------------------------------------------------------------

function TomorrowRules.Visit(state: any, lastSeen: any, now: number): (State, boolean)
	local out: State = { Mala = field(state, "Mala") == true, Days = math.max(0, math.floor(number(field(state, "Days")))), Last = number(field(state, "Last")) }
	local day = MissionRules.Day(Config.Missions, now)
	if day <= out.Last then
		return out, false
	end
	local seen = number(lastSeen)
	if out.Days == 0 and seen > 0 and MissionRules.Day(Config.Missions, seen) < day then
		out.Days = 1 -- já jogava antes de o contador existir: aquele dia também vale
	end
	local again = out.Days > 0
	out.Days += 1
	out.Last = day
	return out, again
end

---------------------------------------------------------------------
-- O bilhete
---------------------------------------------------------------------

function TomorrowRules.Gift(config: any, data: any, now: number, income: number): Gift
	local money = math.max(0, number(income))
	if NatalRules.NextAt(config.Natal, now) then
		return { Kind = "Natal", Items = NatalRules.Items(NatalRules.Gift(config.Natal, number(field(field(data, "Natal"), "Count")), money)) }
	end
	local row = config.Missions.Card[MissionRules.Stamps(field(data, "Card")) + 1]
	local prize: any = { Number = 1, Money = MissionRules.Money(row.Seconds or 0, money), Smoke = row.Smoke or 0, Banana = row.Banana or 0, Parts = row.Parts or 0, Decoder = row.Decoder }
	return { Kind = "Carimbo", Items = NatalRules.Items(prize) }
end

-- a mala que abre sozinha: a do amanhã na frente; sem ela, a melhor das que ainda não abriram (empate: a que abre primeiro)
local function waiting(malas: any, now: number): any
	local best: any = nil
	for _, one in field(malas, "List") or {} do
		if one.Ready > now then
			local rank, top = if one.Kind == T.Kind then 99 else RANK[one.Kind] or 0, if best then (if best.Kind == T.Kind then 99 else RANK[best.Kind] or 0) else -1
			if rank > top or (rank == top and one.Ready < best.Ready) then
				best = one
			end
		end
	end
	return best
end

function TomorrowRules.Lines(tomorrow: any, malas: any, now: number): { Line }
	local list: { Line } = {}
	if type(tomorrow) ~= "table" then
		return list
	end
	local gift = tomorrow.Gift
	if type(gift) == "table" and #gift.Items > 0 then
		table.insert(list, { Id = "Gift", Gift = gift })
	end
	local mala = waiting(malas, now)
	if mala then
		table.insert(list, { Id = "Mala", Mala = mala, At = mala.Ready })
	elseif tomorrow.Turn then
		table.insert(list, { Id = "Turn", At = tomorrow.Turn })
	end
	if number(tomorrow.Night) > 0 then
		table.insert(list, { Id = "Night", Money = tomorrow.Night })
	elseif mala and tomorrow.Turn then
		table.insert(list, { Id = "Turn", At = tomorrow.Turn })
	end
	return list
end

function TomorrowRules.When(at: number, now: number, offset: number, language: string): { Key: string, Time: string }
	local minute = math.ceil(number(at) / 60) * 60 -- para cima: nunca promete antes da hora
	local days = (minute + offset) // 86400 - (now + offset) // 86400
	local clock = (minute + offset) % 86400
	local hour, min = clock // 3600, clock // 60 % 60
	local text = if language == "en"
		then string.format("%d:%02d %s", (hour + 11) % 12 + 1, min, if hour < 12 then "AM" else "PM")
		else string.format("%d:%02d", hour, min)
	return { Key = if days <= 0 then "TOMORROW_TODAY" elseif days == 1 then "TOMORROW_NEXT" else "TOMORROW_LATER", Time = text }
end

function TomorrowRules.Show(shown: boolean, played: number, lines: number): boolean
	return not shown and played >= T.Note.After and lines > 0
end

---------------------------------------------------------------------
-- A chegada
---------------------------------------------------------------------

function TomorrowRules.Arrival(wait: { Night: number?, Stamp: number?, Mala: number?, Noel: boolean?, Wanted: boolean? }): { string }
	local night, stamp = number(wait.Night), number(wait.Stamp)
	local list = {}
	-- os dois que pagam num toque, o maior na frente; depois, aonde ele tem de ir: a mala, em casa, e o Noel, na praça; a vingança é a mais longa
	for _, id in if stamp > night then { "Stamp", "Night" } else { "Night", "Stamp" } do
		if (if id == "Night" then night else stamp) > 0 then
			table.insert(list, id)
		end
	end
	if number(wait.Mala) > 0 then
		table.insert(list, "Mala")
	end
	if wait.Noel then
		table.insert(list, "Noel")
	end
	if wait.Wanted then
		table.insert(list, "Wanted")
	end
	return list
end

-- A vez de cada um: só na primeira entrada de um dia novo (On). O primeiro da ordem abre sozinho, com o "VOCÊ VOLTOU!"; o seguinte só Back.Gap segundos
-- depois que o de antes fechou, se a pessoa não foi até ele antes (a linha do próximo prêmio leva). Quem já veio não espera mais: o que acontecer com
-- ele no resto da visita é novidade, e aparece como em qualquer dia
function TomorrowRules.Queue(on: boolean): Queue
	return { On = on, Came = {}, First = nil, Free = 0 }
end

function TomorrowRules.Next(queue: Queue, order: { string }, now: number): string?
	if queue.First ~= nil and now < queue.Free then
		return nil
	end
	for _, id in order do
		if not queue.Came[id] then
			return id
		end
	end
	return nil
end

-- o cofre da noite e o carimbo se abrem com o "VOCÊ VOLTOU!" em cima; sem nenhum dos dois, quem diz isso é um cartão pequeno
function TomorrowRules.Small(id: string?): boolean
	return id ~= "Night" and id ~= "Stamp"
end

-- greeting = o "VOCÊ VOLTOU!" ainda não saiu: a mala e o Noel esperam por ele
function TomorrowRules.May(queue: Queue, order: { string }, id: string, now: number, greeting: boolean?): boolean
	if not queue.On or queue.Came[id] == true or table.find(order, id) == nil then
		return true
	end
	return not (greeting and TomorrowRules.Small(id)) and TomorrowRules.Next(queue, order, now) == id
end

-- todos já vieram: daqui em diante é um dia como os outros. Quem não tinha nada esperando também ouve o "VOCÊ VOLTOU!" antes
function TomorrowRules.Over(queue: Queue, order: { string }, now: number, greeting: boolean?): boolean
	return not greeting and now >= queue.Free and TomorrowRules.Next(queue, order, now) == nil
end

-- não há mais nada para se abrir sozinho, e o último já fechou faz tempo: a hora do bilhete (a vingança espera na linha do próximo prêmio)
function TomorrowRules.Idle(queue: Queue, order: { string }, now: number): boolean
	if queue.On then
		for _, id in order do
			if id ~= "Wanted" and not queue.Came[id] then
				return false
			end
		end
	end
	return not queue.On or now >= queue.Free
end

-- apareceu (de novo ao fechar: a espera do próximo conta dali)
function TomorrowRules.Came(queue: Queue, id: string, now: number)
	queue.Came[id] = true
	queue.First = queue.First or id
	queue.Free = now + T.Back.Gap
end

return TomorrowRules
