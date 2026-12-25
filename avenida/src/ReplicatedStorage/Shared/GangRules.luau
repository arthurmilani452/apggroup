--[[
	GangRules (ModuleScript em ReplicatedStorage > Shared): as contas das quadrilhas (Config.Gang). Puro, sem API do Roblox: o Lune testa.
	A ficha do bando (DataStore) é { Id, Look, Boss, Since, Members = { { Id, Name, At } }, Week, By, Last = { Week, By } }.
	By = { ["<UserId>"] = os pontos dessa pessoa na semana }: um número por pessoa, que só cresce. Quem grava manda o TOTAL da pessoa, nunca "mais 3":
	fica o maior dos dois. Assim duas máquinas gravando ao mesmo tempo não apagam a soma uma da outra, e gravar de novo depois de um erro não conta
	duas vezes. O total do bando é a soma do By (quem saiu no meio da semana continua somando com o que já fez).
	A pessoa guarda no save dela { Id, Week, Points, Took, NoInvite }: Points = os pontos dela na semana Week por esse bando; Took = até que baú ela
	já recebeu nessa semana (troca de bando e ele fica: cada baú paga uma vez por pessoa).
	  GangRules.Week(now) / LastWeek(now)     - a chave da semana (RankingRules, Brasília) e a da passada
	  GangRules.WeekStart(now) / WeekLeft(now)- quando ela começou e quantos segundos faltam para virar
	  GangRules.Look(a, b, emblema, cor)      - { A, B, Emblem, Color } se tudo existe nas listas, ou nil: nome nunca é texto livre
	  GangRules.Encode(look) / Decode(texto)  - o mesmo num texto curto (o atributo GangLook de cada pessoa, que todas as telas leem)
	  GangRules.Kind(m)                       - (tipo, zona) de um malote entregue; GangRules.Points(tipo, zona) - quantos pontos vale (0 = nenhum)
	  GangRules.Total(by) / Of(ficha, semana) - a soma; e a daquela semana (a de agora ou a passada)
	  GangRules.Level(pontos)                 - quantos baús já abriram (0 a 5); GangRules.Next(pontos) - (a meta do próximo, quanto falta) ou nil
	  GangRules.Money(nível, renda, zona)     - o prêmio de um baú: minutos da máquina da pessoa, com piso e teto
	  GangRules.New / Clean / Merge / Join / Leave / Kick / Member - a ficha (Merge soma os totais e vira a semana; Clean conserta o que vier torto)
	  GangRules.Ready(mine, ficha, now, lida) - já dá para acertar a semana desta pessoa? lida = a hora em que a ficha foi lida: quem ainda tem baú da
	                                            semana passada espera uma leitura Grace s depois da virada (outra máquina podia estar gravando)
	  GangRules.Heal(mine, userId, ficha)     - o save e a ficha contam os mesmos pontos: vale o maior. true = falta gravar o do save na ficha
	  GangRules.Collect(mine, userId, ficha, now) - os baús a pagar agora (cada nível uma vez), com o save já na semana certa
	  GangRules.Place(rows, id, pontos)       - (o lugar no placar) ou (nil, quantos pontos faltam para entrar)
	  GangRules.Prize(estado, zona, volta)    - o próximo baú como um prêmio da linha do PRÓXIMO PRÊMIO (NextRules), ou nil
]]

local Config = require(script.Parent.Config)
local RankingRules = require(script.Parent.RankingRules)

local GangRules = {}

local C = Config.Gang
local WEEK = 7 * 86400
local OFFSET = Config.Ranking.UtcOffset * 3600

export type Look = { A: string, B: string, Emblem: string, Color: number }
export type Member = { Id: number, Name: string, At: number }
export type By = { [string]: number }
export type Gang = { Id: string, Look: Look, Boss: number, Since: number, Members: { Member }, Week: string, By: By, Last: { Week: string, By: By } }
export type Mine = { Id: string, Week: string, Points: number, Took: number, NoInvite: boolean }

local function whole(n: any): number
	return if type(n) == "number" and n == n and n > 0 and n < 2 ^ 53 then math.floor(n) else 0
end

-- o UserId; 0 = não é um. No teste com vários jogadores do Studio ele é negativo (-1, -2), e vale também
local function idOf(n: any): number
	return if type(n) == "number" and n == n and math.abs(n) < 2 ^ 53 then math.floor(n) else 0
end

---------------------------------------------------------------------
-- A semana
---------------------------------------------------------------------

function GangRules.Week(now: number): string
	return RankingRules.WeekKey(now, Config.Ranking.UtcOffset)
end

function GangRules.LastWeek(now: number): string
	return RankingRules.WeekKey(now - WEEK, Config.Ranking.UtcOffset)
end

-- 1/1/1970 foi uma quinta: a segunda anterior é o dia -3
function GangRules.WeekStart(now: number): number
	local first = -3 * 86400
	return first + (now + OFFSET - first) // WEEK * WEEK - OFFSET
end

function GangRules.WeekLeft(now: number): number
	return GangRules.WeekStart(now) + WEEK - now
end

---------------------------------------------------------------------
-- O nome, o emblema e a cor
---------------------------------------------------------------------

function GangRules.Look(a: any, b: any, emblem: any, color: any): Look?
	if table.find(C.First, a) and table.find(C.Second, b) and table.find(C.Emblems, emblem) and type(color) == "number" and C.Colors[color] then
		return { A = a, B = b, Emblem = emblem, Color = color }
	end
	return nil
end

function GangRules.Encode(look: Look): string
	return table.concat({ look.A, look.B, look.Emblem, tostring(look.Color) }, ",")
end

function GangRules.Decode(text: any): Look?
	local a, b, emblem, color = string.match(if type(text) == "string" then text else "", "^(%w+),(%w+),(%w+),(%d+)$")
	return GangRules.Look(a, b, emblem, tonumber(color))
end

---------------------------------------------------------------------
-- Os pontos e os baús
---------------------------------------------------------------------

-- a vingança leva o extra dela no m.Revenge: { For, Extra, Done }, e o Done só aparece quando ela pagou a quem entregou (ou o extra direto, em número)
local function avenged(extra: any): boolean
	if type(extra) == "table" then
		return extra.Done == true
	end
	return extra == true or whole(extra) > 0
end

-- `m` = o registro do malote (Carry)
function GangRules.Kind(m: any, zoneOf: (any) -> any): (string?, number?)
	if type(m) ~= "table" then
		return nil, nil
	elseif m.Kind == "invasion" then
		return if avenged(m.Revenge) then "Revenge" else "Invasion", nil
	end
	local big = C.Big[m.ShopId] or C.Big[m.Kind]
	if big then
		return big, nil
	end
	return "Shop", tonumber(zoneOf(m.ShopId))
end

function GangRules.Points(kind: any, zone: any): number
	if kind == "Shop" then
		return if type(zone) == "number" and zone == zone then math.clamp(math.floor(zone), 0, C.Zones) else 0
	end
	return C.Points[kind] or 0
end

function GangRules.Total(by: any): number
	local sum = 0
	for _, n in if type(by) == "table" then by else {} do
		sum += whole(n)
	end
	return sum
end

function GangRules.By(gang: Gang?, week: string): By
	if gang and gang.Week == week then
		return gang.By
	elseif gang and gang.Last.Week == week then
		return gang.Last.By
	end
	return {}
end

function GangRules.Of(gang: Gang?, week: string): number
	return GangRules.Total(GangRules.By(gang, week))
end

function GangRules.Level(points: number): number
	local level = 0
	for i, chest in C.Chest do
		if points >= chest.Points then
			level = i
		end
	end
	return level
end

function GangRules.Next(points: number): (number?, number)
	local chest = C.Chest[GangRules.Level(points) + 1]
	if not chest then
		return nil, 0
	end
	return chest.Points, chest.Points - points
end

-- O próximo baú para a linha do PRÓXIMO PRÊMIO. `state` = o Gangs.State; `zone` = a loja mais longe que a arma dela encara; `trip` = os segundos de uma
-- volta dela. Conta só com ela: os amigos fazem o baú chegar antes, nunca depois. O baú se abre sozinho: aqui nunca tem Ready
function GangRules.Prize(state: any, zone: number, trip: number): any?
	local points = if type(state) == "table" then tonumber(state.Points) else nil
	if not points then
		return nil -- sem bando, ou a ficha ainda não chegou
	end
	local open, took = GangRules.Level(points), whole(state.Took)
	local mine = C.MinPoints - whole(state.Mine) -- os pontos que ainda faltam dela mesma: antes deles, nenhum baú é dela
	local level, need, left
	if mine > 0 and open > took then -- já abriu para o bando e só espera por ela
		level, need, left = took + 1, C.MinPoints, mine
	elseif C.Chest[open + 1] then
		local from = if open > 0 then C.Chest[open].Points else 0
		level, need = open + 1, C.Chest[open + 1].Points - from
		left = math.max(from + need - points, mine)
	else
		return nil -- os cinco já são dela
	end
	return {
		Id = "BauQuadrilha" .. level, Icon = "BauQuadrilha", Color = "Action", Key = if left == 1 then "GANG_LEFT_ONE" else "GANG_LEFT", N = left,
		Have = math.max(0, need - left), Need = need, Seconds = math.ceil(left / math.max(1, GangRules.Points("Shop", zone))) * trip,
	}
end

-- o caixa da loja grande de cada zona: o piso de quem ainda tem a máquina pequena (a mesma conta das malas)
local CASH: { number } = {}
for _, shop in Config.Shops do
	if shop.Enabled then
		CASH[shop.Zone] = shop.Money
	end
end
local RICHEST = Config.Farm.Income[#Config.Farm.Income]

function GangRules.Money(level: number, income: number, zone: number): number
	local chest = C.Chest[level]
	if not chest then
		return 0
	end
	local rate = if type(income) == "number" and income == income then math.clamp(income, 0, RICHEST) else 0
	return math.floor(math.max(chest.Minutes * 60 * rate, chest.Floor * (CASH[zone] or CASH[1])) + 0.5)
end

---------------------------------------------------------------------
-- A ficha do bando
---------------------------------------------------------------------

function GangRules.Member(gang: Gang?, userId: number): (Member?, number?)
	for i, member in if gang then gang.Members else {} do
		if member.Id == userId then
			return member, i
		end
	end
	return nil, nil
end

function GangRules.New(id: string, look: Look, boss: number, name: string, now: number): Gang
	return {
		Id = id, Look = look, Boss = boss, Since = now,
		Members = { { Id = boss, Name = name, At = now } },
		Week = GangRules.Week(now), By = {},
		Last = { Week = "", By = {} },
	}
end

local function cleanBy(raw: any): By
	local by: By = {}
	for id, n in if type(raw) == "table" then raw else {} do
		if tonumber(id) and whole(n) > 0 then
			by[tostring(id)] = whole(n)
		end
	end
	return by
end

-- uma ficha nova com o que dá para aproveitar da guardada, ou nil (não é uma ficha). Nunca mexe na de fora: o UpdateAsync pode chamar de novo. O nome não
-- é conferido nas listas: um servidor velho lendo um bando com uma palavra nova não pode achar que o bando acabou
function GangRules.Clean(raw: any): Gang?
	local l = if type(raw) == "table" then raw.Look else nil
	if type(l) ~= "table" or type(l.A) ~= "string" or type(l.B) ~= "string" or type(l.Emblem) ~= "string" or type(raw.Id) ~= "string" or raw.Id == "" then
		return nil
	end
	local look: Look = { A = l.A, B = l.B, Emblem = l.Emblem, Color = math.max(1, whole(l.Color)) }
	local gang: Gang = {
		Id = raw.Id, Look = look, Boss = idOf(raw.Boss), Since = whole(raw.Since), Members = {},
		Week = if type(raw.Week) == "string" then raw.Week else "", By = cleanBy(raw.By),
		Last = { Week = "", By = {} },
	}
	if type(raw.Last) == "table" and type(raw.Last.Week) == "string" then
		gang.Last = { Week = raw.Last.Week, By = cleanBy(raw.Last.By) }
	end
	for _, m in if type(raw.Members) == "table" then raw.Members else {} do
		if type(m) == "table" and idOf(m.Id) ~= 0 and not GangRules.Member(gang, m.Id) and #gang.Members < C.Size then
			table.insert(gang.Members, { Id = idOf(m.Id), Name = if type(m.Name) == "string" then m.Name else "", At = whole(m.At) })
		end
	end
	table.sort(gang.Members, function(a, b) -- do mais antigo para o mais novo
		return if a.At ~= b.At then a.At < b.At else a.Id < b.Id
	end)
	if not GangRules.Member(gang, gang.Boss) then
		gang.Boss = if gang.Members[1] then gang.Members[1].Id else 0
	end
	return gang
end

-- vira a semana da ficha: a que acabou fica no Last
local function roll(gang: Gang, week: string)
	if week > gang.Week then
		gang.Last = { Week = gang.Week, By = gang.By }
		gang.Week, gang.By = week, {}
	end
end

-- totals = { [semana] = { ["<UserId>"] = o total da pessoa nela } }. Semana mais velha que a passada: tarde demais, ninguém mais recebe por ela
function GangRules.Merge(gang: Gang, totals: { [string]: By }, now: number)
	local weeks = {}
	for week in totals do
		table.insert(weeks, week)
	end
	table.sort(weeks)
	for _, week in weeks do
		if week <= GangRules.Week(now) then
			roll(gang, week)
			local by = if week == gang.Week then gang.By elseif week == gang.Last.Week then gang.Last.By else nil
			for id, n in if by then totals[week] else {} do
				(by :: By)[id] = math.max((by :: By)[id] or 0, whole(n))
			end
		end
	end
	roll(gang, GangRules.Week(now))
end

function GangRules.Join(gang: Gang, userId: number, name: string, now: number): (boolean, string?)
	if GangRules.Member(gang, userId) then
		return true, nil -- já entrou (a gravação deu erro depois de gravar)
	elseif #gang.Members == 0 then
		return false, "GANG_GONE" -- acabou: todo mundo saiu
	elseif #gang.Members >= C.Size then
		return false, "GANG_FULL"
	end
	table.insert(gang.Members, { Id = userId, Name = name, At = now })
	return true, nil
end

-- saiu: se era o dono, passa para o mais antigo
function GangRules.Leave(gang: Gang, userId: number)
	local _, i = GangRules.Member(gang, userId)
	if not i then
		return
	end
	table.remove(gang.Members, i)
	if gang.Boss == userId then
		local oldest: Member? = nil
		for _, member in gang.Members do
			if not oldest or member.At < oldest.At then
				oldest = member
			end
		end
		gang.Boss = if oldest then oldest.Id else 0
	end
end

function GangRules.Kick(gang: Gang, boss: number, userId: number): (boolean, string?)
	if gang.Boss ~= boss then
		return false, "GANG_NOT_BOSS"
	elseif userId == boss then
		return false, nil
	end
	GangRules.Leave(gang, userId)
	return true, nil
end

---------------------------------------------------------------------
-- A semana de cada pessoa
---------------------------------------------------------------------

-- ainda há baú da semana passada que esta pessoa pode receber?
local function pending(mine: Mine, now: number): boolean
	return mine.Id ~= "" and mine.Week == GangRules.LastWeek(now) and mine.Points >= C.MinPoints and mine.Took < #C.Chest
end

function GangRules.Ready(mine: Mine, gang: Gang?, now: number, readAt: number): boolean
	if not gang then
		return mine.Id == "" -- sem a ficha nada se acerta: o save fica como está e o baú espera
	end
	return not pending(mine, now) or readAt - GangRules.WeekStart(now) >= C.Grace
end

-- a máquina pode ter caído depois de gravar um lado e antes do outro
function GangRules.Heal(mine: Mine, userId: number, gang: Gang): boolean
	local by, uid = GangRules.By(gang, mine.Week), tostring(userId)
	local theirs = by[uid] or 0
	if mine.Points <= theirs then
		mine.Points = theirs
		return false
	end
	by[uid] = mine.Points
	return true
end

function GangRules.Collect(mine: Mine, userId: number, gang: Gang?, now: number): { number }
	local week, levels = GangRules.Week(now), {}
	local function open()
		if gang and mine.Points >= C.MinPoints then
			for level = mine.Took + 1, GangRules.Level(GangRules.Of(gang, mine.Week)) do
				table.insert(levels, level)
				mine.Took = level
			end
		end
	end
	if mine.Week ~= week then
		if pending(mine, now) then
			open()
		end
		mine.Week, mine.Points, mine.Took = week, 0, 0
		if gang and mine.Id ~= "" then
			GangRules.Heal(mine, userId, gang) -- o que ela já fez na semana nova enquanto o baú da outra esperava
		end
	end
	if mine.Id ~= "" then
		open()
	end
	return levels
end

---------------------------------------------------------------------
-- O placar
---------------------------------------------------------------------

-- rows = { { Id, Value } }, o placar lido. Empate com quem já está lá: quem chegou depois fica embaixo
function GangRules.Place(rows: { any }, id: string, points: number): (number?, number)
	local others, listed = {}, false
	for _, row in rows do
		if row.Id == id then
			listed = true
		else
			table.insert(others, row.Value)
		end
	end
	local above = 0
	for _, value in others do
		if value > points or (value == points and not listed) then
			above += 1
		end
	end
	if points > 0 and above < C.Top then
		return above + 1, 0
	end
	return nil, math.max(1, (others[C.Top] or 0) + 1 - points)
end

return GangRules
