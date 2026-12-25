--[[
	MalaRules: as contas das malas trancadas (Config.Malas), sem Roblox (o Lune testa). Quem sorteia, guarda, abre e paga é o servidor
	(Game/Malas); a tela só mostra. A mala viaja no registro do malote (o `m` do Game/Carry): m.Mala = "Rara".
	`state` é o campo Malas do save: { List = { { Slot, Kind, Ready, Find? } }, Dry, Given, Found = { [achado] = true } }; Ready = o segundo Unix
	em que ela abre (o relógio do servidor: o tempo corre com a pessoa fora). `rand` devolve um número de 0 a 1 (o teste usa um falso).
	Só a mala do amanhã (Config.Malas.Extra) tem Find, o achado prometido, e só ela espera na mão do Zé (Slot 0) quando a bancada está cheia: desce
	sozinha para o primeiro lugar que vagar.
	  MalaRules.Clean(state)                            - o que veio do save, sem nada torto (sempre uma tabela nova e completa)
	  MalaRules.Once(golpes, m, agora)                  - é o primeiro malote deste golpe? Só ele sorteia. `golpes` = { [lugar] = até quando }, um por
	                                                      pessoa (na memória do servidor). O golpe acaba quando o malote chega em casa (Home) ou
	                                                      quando o lugar reabre para ela (Reopen); antes disso, outro malote de lá é o mesmo golpe
	  MalaRules.Home(golpes, m)                         - o malote deste golpe chegou em casa
	  MalaRules.Roll(state, m, entregas, rand)          - este roubo dá mala? { Kind, Start?, Dry } ou nil. Invasão de casa, bancada cheia e malote que
	                                                      já tem uma: nunca. Start = é uma das duas do começo. A conta (Given e Dry) anda aqui, quando
	                                                      a mala é dada: se outra pessoa a leva para casa, a garantida não se repete
	  MalaRules.Back(state, m)                          - ela sumiu e ninguém ficou com ela: a conta de quem a ganhou volta (m.MalaStart, m.MalaDry)
	  MalaRules.Deliver(state, m, userId, agora)        - o malote chegou em casa: guarda a mala no primeiro lugar livre e devolve
	                                                      { Kind, Slot, Ready, Time } ({ Kind, Full = true } se não coube), ou nil sem mala
	  MalaRules.Give(state, mala, hora, achado?)        - dá uma que não veio de roubo (a do amanhã): { Kind, Slot, Ready, Find? }
	  MalaRules.Open(state, lugar, agora, renda, zona, rand) - abre: { Kind, Slot, Money, Extra, Find?, New, Rich, All } ou (nil, motivo)
	  MalaRules.Free(state) / At(state, lugar)          - o primeiro lugar livre; a mala de um lugar
	  MalaRules.Money(mala, renda, zona) / FindMoney(raridade, renda, zona)   - quanto vale a mala, e o prêmio de um achado novo (dólares inteiros)
	  MalaRules.Zone(armas)                             - a zona da arma dela (a mesma conta das missões do dia)
	  MalaRules.Best(achados, mala, menos?)             - os que ela pode trazer agora: os mais raros que faltam, até a raridade dela (menos = os prometidos)
	  MalaRules.Promised(state)                         - { [achado] = true }: os que uma mala da bancada já prometeu
	  MalaRules.Golden(achados) / Count(achados)        - tem os oito?; quantos tem
	  MalaRules.Encode(state) / Decode(texto)           - o que aparece na bancada, num atributo do terreno (quem visita também vê)
	  MalaRules.Next(state)                             - a que abre primeiro (ou a que já abriu): é dela o número na placa da bancada
	  MalaRules.Clock(segundos)                         - "1:42:10", "29:41": nunca mostra zero antes da hora
]]

local Config = require(script.Parent.Config)
local MissionRules = require(script.Parent.MissionRules)
local ShopBook = require(script.Parent.ShopBook)

local MalaRules = {}

export type Mala = { Slot: number, Kind: string, Ready: number, Find: string? }
export type State = { List: { Mala }, Dry: number, Given: number, Found: { [string]: boolean } }
export type Draw = { Kind: string, Start: number?, Dry: number } -- Dry = quantas entregas sem mala havia antes desta
export type Got = { Kind: string, Slot: number?, Ready: number?, Time: number?, Full: boolean?, Find: string? }
export type Prize = { Kind: string, Slot: number, Money: number, Extra: number, Find: string?, New: boolean, Rich: boolean, All: boolean }

local C = Config.Malas
local RANK: { [string]: number } = {}
local KINDS: { string } = table.clone(C.Order) -- as do sorteio e, depois delas, as que só o jogo dá
local EXTRA: { [string]: boolean } = {}
for _, kind in C.Extra do
	table.insert(KINDS, kind)
	EXTRA[kind] = true
end
for i, kind in KINDS do
	RANK[kind] = i
end
local FIND: { [string]: number } = {} -- o lugar de cada achado na lista (e o gancho dele no painel)
for i, find in C.Finds do
	FIND[find.Id] = i
end
MalaRules.Rank = RANK
MalaRules.Kinds = KINDS
MalaRules.Hook = FIND

-- um número de verdade; o resto (nil, texto, NaN, infinito) vira `other`
local function number(value: any, other: number): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then value else other
end

---------------------------------------------------------------------
-- O save
---------------------------------------------------------------------

function MalaRules.Free(state: State): number?
	local used = {}
	for _, one in state.List do
		used[one.Slot] = true
	end
	for slot = 1, C.Slots do
		if not used[slot] then
			return slot
		end
	end
	return nil
end

function MalaRules.At(state: State, slot: any): (Mala?, number?)
	for i, one in state.List do
		if one.Slot == slot then
			return one, i
		end
	end
	return nil, nil
end

-- a que esperava na mão do Zé desce para o lugar que vagou
local function seat(state: State)
	local held = MalaRules.At(state, 0)
	local slot = if held then MalaRules.Free(state) else nil
	if held and slot then
		held.Slot = slot
	end
end

function MalaRules.Clean(raw: any): State
	local box = if type(raw) == "table" then raw else {}
	local state: State = {
		List = {},
		Dry = math.max(0, math.floor(number(box.Dry, 0))),
		Given = math.clamp(math.floor(number(box.Given, 0)), 0, #C.Start),
		Found = {},
	}
	for _, find in C.Finds do
		if type(box.Found) == "table" and box.Found[find.Id] == true then
			state.Found[find.Id] = true
		end
	end
	local held = {}
	local function add(one: any)
		-- sem lugar, ou com o de outra: vai para o primeiro livre (a do amanhã, com a bancada cheia, para a mão do Zé). Hora estragada: já pode abrir
		local extra = EXTRA[one.Kind]
		local slot: number? = number(one.Slot, 0)
		if slot < 1 or slot > C.Slots or slot % 1 ~= 0 or MalaRules.At(state, slot) then
			slot = MalaRules.Free(state) or (if extra and not MalaRules.At(state, 0) then 0 else nil)
		end
		if slot then
			table.insert(state.List, { Slot = slot, Kind = one.Kind, Ready = number(one.Ready, 0), Find = if extra and FIND[one.Find] then one.Find else nil })
		end
	end
	for _, one in if type(box.List) == "table" then box.List else {} do
		if type(one) == "table" and C.Kinds[one.Kind] then
			if EXTRA[one.Kind] and one.Slot == 0 then
				table.insert(held, one) -- as outras escolhem primeiro
			else
				add(one)
			end
		end
	end
	for _, one in held do
		add(one)
	end
	return state
end

---------------------------------------------------------------------
-- O sorteio e a entrega
---------------------------------------------------------------------

-- os pesos das quatro malas neste roubo, e se ele sempre dá (os golpes grandes); nil: não é roubo de dar mala
local function odds(m: any): ({ number }?, boolean)
	if type(m) ~= "table" or m.Kind == "invasion" then
		return nil, false
	end
	local big = C.Big[m.ShopId] or C.Big[m.Kind]
	if big then
		return big, true
	end
	local shop = ShopBook.Any(m.ShopId)
	return if shop then C.Zones[math.clamp(shop.Zone, 1, #C.Zones)] else nil, false
end

local function pick(weights: { number }, rand: () -> number): string
	local total = 0
	for _, w in weights do
		total += w
	end
	local at = rand() * total
	local last = C.Order[1]
	for i, w in weights do
		if w > 0 then
			last = C.Order[i]
			at -= w
			if at < 0 then
				break
			end
		end
	end
	return last
end

function MalaRules.Once(heists: { [string]: number }, m: any, now: number): boolean
	if not odds(m) then
		return false
	end
	local place = m.ShopId or m.Kind
	if now < (heists[place] or 0) then
		return false
	end
	local def = ShopBook.Any(place)
	heists[place] = now + (def and def.Reopen or 0)
	return true
end

function MalaRules.Home(heists: { [string]: number }, m: any)
	heists[m.ShopId or m.Kind] = nil
end

function MalaRules.Roll(state: State, m: any, delivered: number, rand: () -> number): Draw?
	local weights, always = odds(m)
	if not weights or m.Mala ~= nil or not MalaRules.Free(state) then
		return nil
	end
	local dry, start = state.Dry, nil :: number?
	if not always then
		local step = C.Start[state.Given + 1]
		if step and delivered + 1 >= step.At then
			start = state.Given + 1
		elseif state.Given == 0 then
			return nil -- a primeira da vida é sempre a do começo
		elseif dry < C.Pity and rand() >= C.Chance then
			return nil
		end
	end
	local kind = if start then C.Start[start].Kind else pick(weights, rand)
	state.Given = start or state.Given
	state.Dry = 0
	return { Kind = kind, Start = start, Dry = dry }
end

function MalaRules.Back(state: State, m: any)
	if m.MalaStart then
		state.Given = math.max(0, state.Given - 1)
	end
	state.Dry = math.max(state.Dry, math.floor(number(m.MalaDry, 0)))
end

function MalaRules.Deliver(state: State, m: any, userId: number, now: number): Got?
	local weights = odds(m)
	if not weights then
		return nil
	end
	local slot = MalaRules.Free(state)
	local def = C.Kinds[m.Mala]
	if not def then
		if slot then -- com a bancada cheia ninguém sorteou: não conta
			state.Dry += 1
		end
		return nil
	end
	if not slot then
		return { Kind = m.Mala, Full = true }
	end
	-- a pressa das do começo é só de quem a ganhou: pega do chão por outro, é uma mala como as outras
	local start = if m.MalaFor == userId then C.Start[m.MalaStart] else nil
	local time = start and start.Time or def.Time
	table.insert(state.List, { Slot = slot, Kind = m.Mala, Ready = now + time })
	state.Dry = 0
	return { Kind = m.Mala, Slot = slot, Ready = now + time, Time = time }
end

function MalaRules.Give(state: State, kind: string, ready: number, find: string?): Got
	local slot = MalaRules.Free(state) or 0
	table.insert(state.List, { Slot = slot, Kind = kind, Ready = ready, Find = find })
	return { Kind = kind, Slot = slot, Ready = ready, Find = find }
end

---------------------------------------------------------------------
-- Quanto vale e o que sai
---------------------------------------------------------------------

function MalaRules.Zone(weapons: any): number
	return MissionRules.Zone(weapons)
end

-- o caixa da loja grande da zona
local CASH: { number } = {}
for _, shop in Config.Shops do
	if shop.Enabled then
		CASH[shop.Zone] = shop.Money
	end
end

local function worth(minutes: number, floor: number, income: number, zone: number): number
	return math.floor(math.max(minutes * 60 * math.max(0, number(income, 0)), floor * (CASH[zone] or CASH[1])) + 0.5)
end

function MalaRules.Money(kind: string, income: number, zone: number): number
	local def = C.Kinds[kind]
	return worth(def.Minutes, def.Floor, income, zone)
end

function MalaRules.FindMoney(kind: string, income: number, zone: number): number
	local def = C.Kinds[kind]
	return worth(def.FindMinutes, def.FindFloor, income, zone)
end

function MalaRules.Promised(state: State): { [string]: boolean }
	local set = {}
	for _, one in state.List do
		if one.Find then
			set[one.Find] = true
		end
	end
	return set
end

function MalaRules.Best(found: any, kind: string, but: { [string]: boolean }?): { { Id: string, Kind: string } }
	local list = {}
	for rank = RANK[kind] or 0, 1, -1 do
		for _, find in C.Finds do
			if find.Kind == C.Order[rank] and not (type(found) == "table" and found[find.Id]) and not (but and but[find.Id]) then
				table.insert(list, find)
			end
		end
		if #list > 0 then
			break
		end
	end
	return list
end

function MalaRules.Count(found: any): number
	local n = 0
	for id in FIND do
		if type(found) == "table" and found[id] then
			n += 1
		end
	end
	return n
end

function MalaRules.Golden(found: any): boolean
	return MalaRules.Count(found) == #C.Finds
end

function MalaRules.Open(state: State, slot: any, now: number, income: number, zone: number, rand: () -> number): (Prize?, string?)
	local one, index = MalaRules.At(state, slot)
	if not (one and index) then
		return nil, "MALA_NONE"
	elseif one.Ready > now then
		return nil, "MALA_WAIT"
	end
	table.remove(state.List, index)
	seat(state)
	local prize: Prize = { Kind = one.Kind, Slot = one.Slot, Money = MalaRules.Money(one.Kind, income, zone), Extra = 0, Find = nil, New = false, Rich = false, All = false }
	if rand() < C.Kinds[one.Kind].Find then
		local promised = if one.Find and not state.Found[one.Find] then C.Finds[FIND[one.Find]] else nil
		local best = if promised then { promised } else MalaRules.Best(state.Found, one.Kind, MalaRules.Promised(state))
		if #best > 0 then
			local find = best[math.min(#best, 1 + math.floor(rand() * #best))]
			state.Found[find.Id] = true
			prize.Find, prize.New, prize.Extra = find.Id, true, MalaRules.FindMoney(find.Kind, income, zone)
			prize.All = MalaRules.Golden(state.Found)
		else -- já tem todos os que ela traria
			prize.Rich, prize.Money = true, math.floor(prize.Money * (1 + C.Twice) + 0.5)
		end
	end
	return prize, nil
end

---------------------------------------------------------------------
-- O texto do terreno e o relógio
---------------------------------------------------------------------

-- "1:2:1798100000;3:5:1798143200:4|01000010": lugar (0 = na mão do Zé), mala (na ordem do Kinds), a hora e, na do amanhã, o número do achado
-- prometido; depois, um algarismo por achado
function MalaRules.Encode(state: any): string
	local clean = MalaRules.Clean(state)
	local malas, finds = {}, {}
	for _, one in clean.List do
		local promise = if one.Find then ":" .. FIND[one.Find] else ""
		table.insert(malas, one.Slot .. ":" .. RANK[one.Kind] .. ":" .. string.format("%d", math.max(0, math.floor(one.Ready))) .. promise)
	end
	for i, find in C.Finds do
		finds[i] = if clean.Found[find.Id] then "1" else "0"
	end
	return table.concat(malas, ";") .. "|" .. table.concat(finds)
end

function MalaRules.Decode(text: any): State
	local state: State = { List = {}, Dry = 0, Given = 0, Found = {} }
	local malas, finds = string.match(if type(text) == "string" then text else "", "^([%d:;]*)|(%d*)$")
	for slot, rank, ready, promise in string.gmatch(malas or "", "(%d+):(%d+):(%d+):?(%d*)") do
		local kind, place = KINDS[tonumber(rank) :: number], tonumber(slot) :: number
		if kind and place >= (if EXTRA[kind] then 0 else 1) and place <= C.Slots and not MalaRules.At(state, place) then
			local find = if EXTRA[kind] then C.Finds[tonumber(promise) or 0] else nil
			table.insert(state.List, { Slot = place, Kind = kind, Ready = tonumber(ready) :: number, Find = if find then find.Id else nil })
		end
	end
	table.sort(state.List, function(a, b)
		return a.Slot < b.Slot
	end)
	for i, find in C.Finds do
		if string.sub(finds or "", i, i) == "1" then
			state.Found[find.Id] = true
		end
	end
	return state
end

function MalaRules.Next(state: State): Mala?
	local first: Mala? = nil
	for _, one in state.List do
		if not first or one.Ready < first.Ready or (one.Ready == first.Ready and one.Slot < first.Slot) then
			first = one
		end
	end
	return first
end

function MalaRules.Clock(seconds: any): string
	local left = math.ceil(math.max(0, number(seconds, 0)))
	local hours, minutes = left // 3600, left // 60 % 60
	return if hours > 0 then string.format("%d:%02d:%02d", hours, minutes, left % 60) else string.format("%d:%02d", minutes, left % 60)
end

return MalaRules
