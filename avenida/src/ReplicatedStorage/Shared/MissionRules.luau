--[[
	MissionRules (ModuleScript em ReplicatedStorage > Shared)
	As missões do dia e o cartão de 7 carimbos: as contas, sem serviços do Roblox (o Lune testa: missions_spec). Quem usa é o Game/Missions
	(conta, paga e vira o dia) e as telas (MissionBoard). cfg = Config.Missions; now = segundos Unix (os.time()); profile = a tabela do save.
	  MissionRules.Day(cfg, now) / NextAt(cfg, now)  -> o número do dia, e quando ele vira (meia-noite de Brasília, como o presente do Natal)
	  MissionRules.Zone(weapons)                     -> a zona mais longe que a pessoa já encara: a da loja mais cara com a arma sugerida na mão
	  MissionRules.Can(cfg, kind, profile, income)   -> dá para esta pessoa fazer? (a que não dá nunca é sorteada)
	  MissionRules.Goal(cfg, kind, profile)          -> quanto precisa fazer
	  MissionRules.Draw(cfg, day, profile, income)   -> as três do dia: { { Kind, Goal, Have = 0, Paid = false } ... }. A ordem dos tipos sai da
	                                                    data (igual para todo mundo); quem ainda não pode fazer uma recebe a seguinte da fila
	  MissionRules.Usable(cfg, state, day)           -> a lista do save serve? (nil, um tipo que saiu do jogo ou um número estranho: não)
	  MissionRules.Next(cfg, day, profile, income)   -> { Day, List, Kit } de hoje. Se a de hoje estragou, o que já foi pago continua pago
	  MissionRules.Open(list, kind)                  -> tem uma missão desse tipo ainda por fazer?
	  MissionRules.Count(list, kind, amount)         -> soma o que o servidor viu; devolve os números das que acabaram de ficar prontas
	  MissionRules.Kit(state)                        -> "wait" | "ready" (as três prontas) | "paid"
	  MissionRules.Owed(cfg, state)                  -> o que ficou pronto e ninguém pegou, num prêmio só, ou nil (a virada do dia)
	  MissionRules.Waiting(state)                    -> tem prêmio esperando? (State.Missions; o "!" do celular e a aba que abre primeiro)
	  MissionRules.News(learning, step, steps, missions) -> (ainda estava no tutorial?, é hora de contar que as missões abriram?) A cada State,
	                                                    com a resposta anterior: a hora vem uma vez, com a lista já na tela, e só para quem
	                                                    saiu do tutorial agora
	  MissionRules.Money(seconds, income)            -> o prêmio em dinheiro: tantos segundos da renda da máquina da pessoa
	  MissionRules.Give(cfg, tools, profile, prize, income) -> soma o prêmio { Seconds, Smoke, Banana, Parts, Decoder } no save de uma vez,
	                                                    sem esperar nada no meio, e devolve o que entrou: { Money, Smoke, Banana, Parts,
	                                                    Decoder }. A ferramenta que não cabe (tools = Config.Escape) vira um pouco de dinheiro
	  MissionRules.Icon(kind, weapons)               -> o desenho do papel, quando depende da pessoa (a loja da zona dela), ou nil
	  MissionRules.CanStamp(cfg, natal, state, now)  -> pode carimbar o cartão? Só depois do Natal, uma vez por dia (relógio que volta não vale)
	  MissionRules.Stamps(state)                     -> quantos carimbos o cartão tem (0 a 6): depois do 7 ele recomeça vazio
	  MissionRules.Stamp(state, day)                 -> o cartão depois do carimbo de hoje: { Day, Stamp }. Faltar não zera; depois do 7 vem o 1
	  MissionRules.Days(cfg, natal, state, now)      -> { Stamp = já carimbados (0 a 7), Open = dá para carimbar hoje? } para a tela, ou nil no Natal
	  MissionRules.Week(cfg, natal, days, noel, income) -> a fila dos dias na tela das missões: { Noel, List = { { Day, State = "taken" | "today" |
	                                                    "next", Lit = é hoje, Tomorrow, Last = o maior prêmio da roda, Gift } } }, ou nil. days = o
	                                                    Days acima; noel = State.Natal (no evento, os presentes dele, e só os que ainda dá tempo de pegar)
	Missão nova (de outra frente): um nome no Order e uma linha em Kinds (Config.Missions, com o desenho em Art), os textos
	MISSION_NAME_<nome> (o apelido) e MISSION_<nome> (o que fazer) e, no servidor, um Registry.Missions.Count(player, "<nome>", quanto).
	O resto já funciona com qualquer nome da tabela.
]]

local HeistBook = require(script.Parent.HeistBook)
local LevelRules = require(script.Parent.LevelRules)
local NatalRules = require(script.Parent.NatalRules)
local PurchaseRules = require(script.Parent.PurchaseRules)
local Rng = require(script.Parent.Rng)
local SpeedGate = require(script.Parent.SpeedGate)

local MissionRules = {}

export type Mission = { Kind: string, Goal: number, Have: number, Paid: boolean }
export type List = { Day: number, List: { Mission }, Kit: boolean }
export type Card = { Day: number, Stamp: number }
export type Prize = { Seconds: number?, Smoke: number?, Banana: number?, Parts: number?, Decoder: string? }
export type Gift = { Money: number, Smoke: number, Banana: number, Parts: number, Decoder: string? }
export type WeekDay = { Day: number, State: string, Lit: boolean, Tomorrow: boolean, Last: boolean, Gift: Gift }
export type Week = { Noel: boolean, List: { WeekDay } }

local DAY = 86400
local RICH = { Wallet = math.huge, Parts = math.huge } -- para perguntar só o preço ao PurchaseRules
local TOOLS = { "Smoke", "Banana" }

local function finite(n: any): boolean
	return type(n) == "number" and n == n and math.abs(n) ~= math.huge
end

local function field(state: any, key: string): number
	local value = type(state) == "table" and state[key]
	return if finite(value) then value :: number else 0
end

function MissionRules.Day(cfg: any, now: number): number
	return (now + cfg.UtcOffset * 3600) // DAY
end

function MissionRules.NextAt(cfg: any, now: number): number
	return (MissionRules.Day(cfg, now) + 1) * DAY - cfg.UtcOffset * 3600
end

function MissionRules.Zone(weapons: any, kmh: number?): number
	local best = 1
	for _, heist in HeistBook.List() do
		if HeistBook.Ready(heist, weapons, kmh) then
			best = math.max(best, heist.Danger)
		end
	end
	return best
end

-- a loja grande dessa zona (a do caixa mais cheio)
local function shopOf(zone: number): any
	local best: any = nil
	for _, heist in HeistBook.List() do
		if heist.Danger == zone and not heist.Big and (best == nil or heist.Money > best.Money) then
			best = heist
		end
	end
	return best
end

-- o preço da melhoria mais barata que ainda falta na base, ou nil com tudo no máximo
function MissionRules.Cheapest(profile: any): number?
	local rich = setmetatable({}, { __index = function(_, key: any)
		local infinite = (RICH :: any)[key]
		return if infinite ~= nil then infinite else profile[key]
	end })
	local best: number? = nil
	for _, kind in { "Level", "Stamina" } do
		local ok, cost = PurchaseRules.Validate(rich, kind, nil)
		if ok and cost and (best == nil or cost.Money < best) then
			best = cost.Money
		end
	end
	return best
end

function MissionRules.Can(cfg: any, kind: string, profile: any, income: number): boolean
	local def = cfg.Kinds[kind]
	if def.Zone and MissionRules.Zone(profile.Weapons, SpeedGate.Kmh(profile)) < def.Zone then
		return false
	end
	if kind == "Melhorar" then
		-- só quando o dinheiro de hoje dá: o que a pessoa tem mais uns minutos de renda
		local cost = MissionRules.Cheapest(profile)
		return cost ~= nil and cost <= (profile.Wallet or 0) + (profile.Vault or 0) + cfg.UpgradeSeconds * income
	end
	return true
end

function MissionRules.Goal(cfg: any, kind: string, profile: any): number
	local def = cfg.Kinds[kind]
	return if def.Shops then def.Shops * shopOf(MissionRules.Zone(profile.Weapons, SpeedGate.Kmh(profile))).Money else def.Goal
end

function MissionRules.Icon(kind: string, weapons: any, kmh: number?): string?
	return if kind == "Caixas" then shopOf(MissionRules.Zone(weapons, kmh)).Icon else nil
end

function MissionRules.Draw(cfg: any, day: number, profile: any, income: number): { Mission }
	local queue = Rng.new(Rng.Hash("missoes#" .. day), 11):Shuffle(table.clone(cfg.Order))
	local list: { Mission } = {}
	local heists = 0
	for _, kind in queue do
		local heist = cfg.Kinds[kind].Heist == true
		if #list < cfg.PerDay and MissionRules.Can(cfg, kind, profile, income) and not (heist and heists >= cfg.MaxHeists) then
			heists += if heist then 1 else 0
			table.insert(list, { Kind = kind, Goal = MissionRules.Goal(cfg, kind, profile), Have = 0, Paid = false })
		end
	end
	return list
end

function MissionRules.Usable(cfg: any, state: any, day: number): boolean
	if type(state) ~= "table" or not finite(state.Day) or state.Day > day + 1 or type(state.List) ~= "table" then
		return false -- (o relógio de outro servidor pode estar um pouco adiantado: amanhã ainda vale)
	end
	local count = 0
	for i, m in state.List do
		count += 1
		if i ~= count or type(m) ~= "table" or cfg.Kinds[m.Kind] == nil or type(m.Paid) ~= "boolean" then
			return false
		elseif not finite(m.Goal) or m.Goal <= 0 or not finite(m.Have) or m.Have < 0 then
			return false
		end
	end
	return count >= 1 and count <= cfg.PerDay
end

function MissionRules.Next(cfg: any, day: number, profile: any, income: number): List
	local list = MissionRules.Draw(cfg, day, profile, income)
	local old = profile.Missions
	local again = type(old) == "table" and old.Day == day -- a de hoje estragou (um tipo que saiu do jogo): ninguém ganha duas vezes por isso
	for i, m in list do
		local was = if again and type(old.List) == "table" then old.List[i] else nil
		if type(was) == "table" and was.Paid == true then
			m.Have, m.Paid = m.Goal, true
		end
	end
	return { Day = day, List = list, Kit = again and old.Kit == true }
end

function MissionRules.Open(list: { Mission }, kind: string): boolean
	for _, m in list do
		if m.Kind == kind and m.Have < m.Goal then
			return true
		end
	end
	return false
end

function MissionRules.Count(list: { Mission }, kind: string, amount: number): { number }
	local done = {}
	for i, m in list do
		if m.Kind == kind and m.Have < m.Goal and finite(amount) and amount > 0 then
			m.Have = math.min(m.Goal, m.Have + amount)
			if m.Have >= m.Goal then
				table.insert(done, i)
			end
		end
	end
	return done
end

function MissionRules.Kit(state: any): string
	if state.Kit == true then
		return "paid"
	end
	for _, m in state.List do
		if m.Have < m.Goal then
			return "wait"
		end
	end
	return "ready"
end

function MissionRules.Owed(cfg: any, state: any): Prize?
	local prize: Prize = { Seconds = 0 }
	for _, m in state.List do
		if m.Have >= m.Goal and not m.Paid then
			prize.Seconds = (prize.Seconds :: number) + cfg.PaySeconds
		end
	end
	if MissionRules.Kit(state) == "ready" then
		prize.Smoke, prize.Banana = cfg.Kit.Smoke, cfg.Kit.Banana
	elseif prize.Seconds == 0 then
		return nil
	end
	return prize
end

function MissionRules.Waiting(state: any): boolean
	if type(state) ~= "table" or type(state.List) ~= "table" then
		return false
	end
	for _, m in state.List do
		if m.Have >= m.Goal and not m.Paid then
			return true
		end
	end
	return state.Kit == "ready"
end

function MissionRules.News(learning: boolean, step: number?, steps: number, missions: any): (boolean, boolean)
	if step and step <= steps then
		return true, false
	end
	local now = learning and step ~= nil and missions ~= nil
	return learning and not now, now
end

function MissionRules.Money(seconds: number, income: number): number
	return math.floor(seconds * income + 0.5)
end

function MissionRules.Give(cfg: any, tools: any, profile: any, prize: Prize, income: number): Gift
	local gift: any = { Money = MissionRules.Money(prize.Seconds or 0, income), Smoke = 0, Banana = 0, Parts = prize.Parts or 0, Decoder = prize.Decoder }
	-- primeiro as contas; o save só muda depois, de uma vez
	local count = {}
	for _, id in TOOLS do
		local have, want = PurchaseRules.EscapeCount(profile, id), (prize :: any)[id] or 0
		local fits = math.clamp(want, 0, math.max(0, tools[id].Max - have))
		gift[id] = fits
		-- não cabe: o preço da loja daria ao novato mais que as três missões juntas. Vira o que for menor
		gift.Money += (want - fits) * math.min(LevelRules.Price(tools[id].Price, LevelRules.Level(profile)), MissionRules.Money(cfg.FullSeconds, income))
		count[id] = have + fits
	end
	profile.Wallet = math.max(0, field(profile, "Wallet") + gift.Money)
	profile.Parts = field(profile, "Parts") + gift.Parts
	if type(profile.Escape) ~= "table" then
		profile.Escape = { Smoke = 0, Banana = 0, Skate = false }
	end
	for id, n in count do
		profile.Escape[id] = n
	end
	if gift.Decoder then
		if type(profile.Decoders) ~= "table" then
			profile.Decoders = {}
		end
		profile.Decoders[gift.Decoder] = field(profile.Decoders, gift.Decoder) + 1
	end
	return gift
end

---------------------------------------------------------------------
-- O cartão de 7 carimbos
---------------------------------------------------------------------

function MissionRules.CanStamp(cfg: any, natal: any, state: any, now: number): boolean
	if NatalRules.Active(natal, now) then
		return false -- no Natal o presente do dia é o do Ladrão Noel: nunca dois na tela
	end
	return MissionRules.Day(cfg, now) > field(state, "Day")
end

function MissionRules.Stamps(state: any): number
	return math.clamp(math.floor(field(state, "Stamp")), 0, 7) % 7
end

function MissionRules.Stamp(state: any, day: number): Card
	return { Day = day, Stamp = MissionRules.Stamps(state) + 1 }
end

function MissionRules.Days(cfg: any, natal: any, state: any, now: number): { Stamp: number, Open: boolean }?
	if NatalRules.Active(natal, now) then
		return nil
	end
	local open = MissionRules.CanStamp(cfg, natal, state, now)
	return { Stamp = if open then MissionRules.Stamps(state) else math.clamp(math.floor(field(state, "Stamp")), 0, 7), Open = open }
end

function MissionRules.Week(cfg: any, natal: any, days: any, noel: any, income: number): Week?
	local list: { WeekDay } = {}
	local function fill(first: number, last: number, top: number, today: number, open: boolean, gift: (number) -> Gift)
		for day = first, last do
			table.insert(list, {
				Day = day, State = if day < today or (day == today and not open) then "taken" elseif day == today then "today" else "next", Lit = day == today, Tomorrow = day == today + 1, Last = day == top, Gift = gift(day),
			})
		end
	end
	if type(noel) == "table" then
		local wheel, open = #natal.Gifts, noel.Ready == true
		local today = math.max(1, field(noel, "Count") + (if open then 1 else 0))
		local left = if natal.Test then wheel elseif noel.NextAt then math.max(0, (natal.Until - noel.NextAt) // DAY) else 0
		local first = (today - 1) // wheel * wheel
		fill(first + 1, math.min(first + wheel, today + left), first + wheel, today, open, function(day)
			return NatalRules.Gift(natal, day - 1, income)
		end)
	elseif type(days) == "table" then
		local open = days.Open == true
		fill(1, #cfg.Card, #cfg.Card, field(days, "Stamp") + (if open then 1 else 0), open, function(day)
			local row = cfg.Card[day]
			return { Money = MissionRules.Money(row.Seconds or 0, income), Smoke = row.Smoke or 0, Banana = row.Banana or 0, Parts = row.Parts or 0, Decoder = row.Decoder }
		end)
	else
		return nil
	end
	return { Noel = type(noel) == "table", List = list }
end

return MissionRules
