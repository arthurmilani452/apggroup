--[[
	CardRules (ModuleScript em ReplicatedStorage > Shared): o CARTÃO DO LADRÃO (Config.Card), só as contas, sem serviços do Roblox (testado no Lune:
	card_spec). O servidor (Game/Cards) decide com elas e a tela (CardFX, CardPanel) desenha com as mesmas.
	  As portas:  CardRules.Doors()              - todas, na ordem da avenida: { Id, Zone, X, Y, Z = o meio das costas da plaquinha, OutX, OutZ = para
	                                               onde a loja olha, FaceX, FaceZ = para onde a plaquinha olha, Turn = o giro dela (graus, em Y), Scale }
	              CardRules.Door(id)             - uma delas, ou nil
	              CardRules.Zone(n) / Zones()    - as portas da zona n / as zonas que têm porta
	              CardRules.Total(zona?)         - quantas são (na zona, ou ao todo)
	  De quem é:  `owners` = { [porta] = { UserId, Name, Style } }, quem roubou cada uma por último neste servidor
	              CardRules.Put(owners, porta, quem) - cola o cartão: { Before = de quem era (só se era de outro), Zone = a zona que ficou inteira dele,
	                                               Avenue = tem todas?, Marks = quantas ele tem }; nil = essa porta não existe
	              CardRules.Count(owners, userId, zona?) / King(owners, zona?) - quantas são dele / quem tem todas (nil = ninguém)
	              CardRules.Next(owners, userId, mark, dia, armas?, kmh?) - o próximo prêmio mais perto: { Zone? , Avenue, Left, Ids = as portas que faltam }.
	                                               armas = as da pessoa: ele fica entre as zonas que elas encaram
	  Os prêmios: CardRules.Pay(mark, dia, zona | "Avenue", renda) - marca e devolve o dinheiro; nil = já veio hoje
	              CardRules.Paid(mark, dia, zona | "Avenue") / Day(agora) - já veio? / o dia de Brasília
	  Os desenhos: CardRules.Style(id)           - a linha do Config.Card.Styles
	              CardRules.Have(data, id)       - quanto do feito a pessoa já fez (até Goal). data = o save inteiro
	              CardRules.Earned(data)         - os que ficaram prontos agora (entram em Mark.Own)
	              CardRules.Owns(mark, id) / Current(mark) / Pick(mark, id) - tem? / o que está usando / troca: ok, a chave do aviso
	              CardRules.Bump(mark, conta, n) - soma num contador do Mark.Counts; devolve quanto ficou. Counts() = os que existem
	  A saída:    CardRules.When(porta, x, z)    - "throw" (já do lado de fora, perto: o cartão voa), "stick" (saiu longe: só aparece) ou nil (lá dentro)
	  A tela:     CardRules.State(data, dia)     - o que vai no State: { Style, Own, Have, Zones }
	              CardRules.Line(owners, userId, snap, dia, renda, volta) - o papelzinho para a linha do próximo prêmio (NextRules.Prize), com o State
	                                               em snap e volta = os segundos de um roubo: "Falta 1 porta: +$3.6K"; nil = os de hoje já vieram
]]
local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)
local HeistBook = require(script.Parent.HeistBook)
local MissionRules = require(script.Parent.MissionRules)
local ShopBook = require(script.Parent.ShopBook)
local SpeedGate = require(script.Parent.SpeedGate)
local TrophyRules = require(script.Parent.TrophyRules)

local CardRules = {}

local C = Config.Card
local AVENUE = 8 -- o lugar do prêmio da avenida no Mark.Zones: depois das zonas (a zona n é o lugar n - 1)
local FIRST = C.Styles[1].Id -- o que todo mundo já tem
local MOST = 1000000 -- nenhum contador passa disto

export type Door = {
	Id: string, Zone: number, X: number, Y: number, Z: number,
	OutX: number, OutZ: number, FaceX: number, FaceZ: number, Turn: number, Scale: number,
}
export type Who = { UserId: number, Name: string, Style: string }
export type Owners = { [string]: Who }
export type Put = { Before: Who?, Zone: number?, Avenue: boolean, Marks: number }
export type Next = { Zone: number?, Avenue: boolean, Left: number, Ids: { string } }

local function count(value: any): number
	return if type(value) == "number" and value == value and value > 0 then math.min(math.floor(value), MOST) else 0
end

local function tableOf(value: any): { [any]: any }
	return if type(value) == "table" then value else {}
end

---------------------------------------------------------------------
-- As portas
---------------------------------------------------------------------
local doors: { Door } = {}
local byId: { [string]: Door } = {}
local zones: { [number]: { string } } = {}

-- `from` = a linha da frente; o eixo do lado (a esquerda de quem olha da rua) sai da direção para onde a porta olha
local function build(heist: HeistBook.Heist, spot: { number }): Door
	local at = heist.At
	local x, z, outX, outZ = at.X, at.Z, 0, 0
	if at.Out then
		outX, outZ = at.Out.X, at.Out.Z
	else
		local side = if at.Z > 0 then 1 else -1
		outZ, z = -side, side * C.Front[heist.Folder]
	end
	local leftX, leftZ = -outZ, outX
	local turn = math.rad(spot[4] or 0) * (if spot[1] < 0 then -1 else 1)
	local faceX, faceZ = math.cos(turn) * outX - math.sin(turn) * leftX, math.cos(turn) * outZ - math.sin(turn) * leftZ
	return {
		Id = heist.Id, Zone = ShopBook.Any(heist.Id).Zone,
		X = x + leftX * spot[1] + outX * spot[3], Y = spot[2], Z = z + leftZ * spot[1] + outZ * spot[3],
		OutX = outX, OutZ = outZ, FaceX = faceX, FaceZ = faceZ,
		Turn = math.deg(math.atan2(-faceX, -faceZ)) % 360, Scale = spot[5] or 1,
	}
end

for _, heist in HeistBook.All() do
	local spot = C.Doors[heist.Id]
	if spot then
		table.insert(doors, build(heist, spot))
	end
end
local ORDER = { Shops = 1, SmallShops = 2, BigHeists = 3 }
table.sort(doors, function(a, b)
	if a.Zone ~= b.Zone then
		return a.Zone < b.Zone
	end
	local first, second = ORDER[ShopBook.Folder(a.Id)], ORDER[ShopBook.Folder(b.Id)]
	return if first ~= second then first < second else a.X < b.X -- as duas lojinhas da zona: a mais perto da praça primeiro
end)
for _, door in doors do
	byId[door.Id] = door
	zones[door.Zone] = zones[door.Zone] or {}
	table.insert(zones[door.Zone], door.Id)
end
local zoneList: { number } = {}
for zone in zones do
	table.insert(zoneList, zone)
end
table.sort(zoneList)

function CardRules.Doors(): { Door }
	return doors
end

function CardRules.Door(id: any): Door?
	return byId[id]
end

function CardRules.Zone(zone: number): { string }
	return zones[zone] or {}
end

function CardRules.Zones(): { number }
	return zoneList
end

function CardRules.Total(zone: number?): number
	return if zone then #CardRules.Zone(zone) else #doors
end

---------------------------------------------------------------------
-- De quem é
---------------------------------------------------------------------
function CardRules.Count(owners: Owners, userId: number, zone: number?): number
	local n = 0
	for id, who in owners do
		if who.UserId == userId and byId[id] and (zone == nil or byId[id].Zone == zone) then
			n += 1
		end
	end
	return n
end

function CardRules.King(owners: Owners, zone: number?): number?
	local king: number? = nil
	for _, door in doors do
		if zone == nil or door.Zone == zone then
			local who = owners[door.Id]
			if not who or (king and who.UserId ~= king) then
				return nil
			end
			king = who.UserId
		end
	end
	return king
end

function CardRules.Put(owners: Owners, id: string, who: Who): Put?
	local door = byId[id]
	if not door then
		return nil
	end
	local before = owners[id]
	owners[id] = who
	return {
		Before = if before and before.UserId ~= who.UserId then before else nil,
		Zone = if CardRules.King(owners, door.Zone) == who.UserId then door.Zone else nil,
		Avenue = CardRules.King(owners) == who.UserId,
		Marks = CardRules.Count(owners, who.UserId),
	}
end

---------------------------------------------------------------------
-- Os prêmios: uma vez por dia cada um, anotados num número só (um lugar por zona e um para a avenida)
---------------------------------------------------------------------
function CardRules.Day(now: number): number
	return MissionRules.Day(Config.Missions, now)
end

local function place(what: any): number?
	if what == "Avenue" then
		return AVENUE
	end
	return if type(what) == "number" and zones[what] then what - 1 else nil
end

local function marked(mark: any, day: number): number
	return if type(mark) == "table" and mark.Day == day then count(mark.Zones) else 0
end

function CardRules.Paid(mark: any, day: number, what: number | string): boolean
	local spot = place(what)
	return spot ~= nil and bit32.btest(marked(mark, day), bit32.lshift(1, spot))
end

-- o caixa da loja grande da zona; a do Banco, e a avenida, usam a mais cara
local cash: { [number]: number } = {}
local dearest = 0
for id, shop in Config.Shops :: { [string]: any } do
	if HeistBook.Find(id) then
		cash[shop.Zone], dearest = shop.Money, math.max(dearest, shop.Money)
	end
end

function CardRules.Worth(what: number | string, income: number): number
	local prize = if what == "Avenue" then C.Prize.Avenue else C.Prize.Zone
	local times = LevelRules.Income(income) -- o piso e o teto são em preço de loja: crescem com a base
	local floor = prize.Floor * (cash[what :: number] or dearest) * times
	local money = if income == income then prize.Minutes * 60 * math.max(0, income) else 0
	return math.floor(math.clamp(math.max(money, floor), 0, prize.Cap * times) + 0.5)
end

function CardRules.Pay(mark: any, day: number, what: number | string, income: number): number?
	local spot = place(what)
	if not spot or CardRules.Paid(mark, day, what) then
		return nil
	end
	local before = marked(mark, day) -- outro dia: a conta começa do zero
	mark.Day, mark.Zones = day, bit32.bor(before, bit32.lshift(1, spot))
	return CardRules.Worth(what, income)
end

-- a arma dela encara todas as portas da zona? (sem saber as armas: sim)
local function ready(zone: number, weapons: any?, kmh: number?): boolean
	for _, id in CardRules.Zone(zone) do
		if weapons and not HeistBook.Ready(HeistBook.Find(id) :: HeistBook.Heist, weapons, kmh) then
			return false
		end
	end
	return true
end

-- o que falta menos entre os prêmios que ainda não vieram hoje e que a arma da pessoa encara. Empate: onde ela já tem marca, e depois a zona mais perto
-- da praça. Nenhum assim: a primeira zona adiante. Se o que falta para a zona é o mesmo que falta para todas, é o da avenida, que é maior. Com tudo
-- pago, a rua inteira continua sendo o alvo
function CardRules.Next(owners: Owners, userId: number, mark: any, day: number, weapons: any?, kmh: number?): Next?
	local function missing(zone: number?): { string }
		local ids = {}
		for _, door in doors do
			if (zone == nil or door.Zone == zone) and (owners[door.Id] == nil or owners[door.Id].UserId ~= userId) then
				table.insert(ids, door.Id)
			end
		end
		return ids
	end
	local all = missing(nil)
	if #all == 0 then
		return nil
	end
	local best: Next?, most, near = nil, -1, false
	for _, zone in zoneList do
		local ids = missing(zone)
		if #ids > 0 and not CardRules.Paid(mark, day, zone) then
			local mine, can = CardRules.Total(zone) - #ids, ready(zone, weapons, kmh)
			if not best or (can and (not near or #ids < best.Left or (#ids == best.Left and mine > most))) then
				best, most, near = { Zone = zone, Avenue = false, Left = #ids, Ids = ids }, mine, can
			end
		end
	end
	if best and (best.Left < #all or CardRules.Paid(mark, day, "Avenue")) then
		return best
	end
	return { Zone = nil, Avenue = true, Left = #all, Ids = all }
end

---------------------------------------------------------------------
-- Os desenhos
---------------------------------------------------------------------
local styles: { [string]: any } = {}
local counters: { [string]: boolean } = {}
for _, style in C.Styles do
	styles[style.Id] = style
	if style.Count then
		counters[style.Count] = true
	end
end

function CardRules.Style(id: any): any
	return styles[id]
end

function CardRules.Counts(): { [string]: boolean }
	return counters
end

local function legends(items: any): number
	local n = 0
	for item, finish in tableOf(items) do
		local trophy = TrophyRules.Of(item)
		if trophy and trophy.Rarity == "Lendario" and count(finish) > 0 then
			n += 1
		end
	end
	return n
end

function CardRules.Have(data: any, id: string): number
	local style = styles[id]
	if not style then
		return 0
	end
	local save, n = tableOf(data), 0
	local stats = tableOf(save.Stats)
	if style.Count then
		n = count(tableOf(tableOf(save.Mark).Counts)[style.Count])
	elseif style.Shop then
		n = if tableOf(stats.ShopsRobbed)[style.Shop] == true then 1 else 0
	elseif style.From == "Race" then
		n = if (tonumber(tableOf(save.Race).Best) or 0) > 0 then 1 else 0
	elseif style.From == "Legend" then
		n = legends(tableOf(save.Trophies).Items)
	elseif style.From == "Robs" then
		n = count(stats.Robberies) + count(stats.Loot)
	end
	return math.min(n, style.Goal)
end

function CardRules.Owns(mark: any, id: any): boolean
	return styles[id] ~= nil and (id == FIRST or tableOf(tableOf(mark).Own)[id] == true)
end

function CardRules.Current(mark: any): string
	local id = tableOf(mark).Style
	return if CardRules.Owns(mark, id) then id else FIRST
end

function CardRules.Pick(mark: any, id: any): (boolean, string?)
	if type(mark) ~= "table" or not CardRules.Owns(mark, id) then
		return false, "MARK_LOCKED"
	end
	mark.Style = id
	return true
end

function CardRules.Earned(data: any): { string }
	local mark = data.Mark
	local new = {}
	if type(mark) ~= "table" then
		return new
	end
	if type(mark.Own) ~= "table" then
		mark.Own = {}
	end
	for _, style in C.Styles do
		if not CardRules.Owns(mark, style.Id) and CardRules.Have(data, style.Id) >= style.Goal then
			mark.Own[style.Id] = true
			table.insert(new, style.Id)
		end
	end
	return new
end

function CardRules.Bump(mark: any, key: string, n: number): number
	if type(mark) ~= "table" or not counters[key] then
		return 0
	end
	if type(mark.Counts) ~= "table" then
		mark.Counts = {}
	end
	mark.Counts[key] = math.min(count(mark.Counts[key]) + n, MOST)
	return mark.Counts[key]
end

---------------------------------------------------------------------
-- A saída e a tela
---------------------------------------------------------------------
function CardRules.When(door: Door, x: number, z: number): string?
	local dx, dz = x - door.X, z - door.Z
	local far = math.sqrt(dx * dx + dz * dz)
	if far > C.Throw.Far then
		return "stick"
	elseif dx * door.OutX + dz * door.OutZ < C.Throw.Out then
		return nil
	end
	return if far <= C.Throw.Reach then "throw" else "stick"
end

function CardRules.State(data: any, day: number): { Style: string, Own: { [string]: boolean }, Have: { [string]: number }, Zones: number }
	local mark = tableOf(tableOf(data).Mark)
	local own, have = {}, {}
	for _, style in C.Styles do
		if style.Id ~= FIRST and CardRules.Owns(mark, style.Id) then
			own[style.Id] = true
		end
		local n = CardRules.Have(data, style.Id)
		if n > 0 then
			have[style.Id] = n
		end
	end
	return { Style = CardRules.Current(mark), Own = own, Have = have, Zones = marked(mark, day) }
end

function CardRules.Line(owners: Owners, userId: number, snap: any, day: number, income: number, trip: number): any
	if type(tableOf(snap).Mark) ~= "table" then
		return nil
	end
	local mark = { Day = day, Zones = snap.Mark.Zones }
	local nxt = CardRules.Next(owners, userId, mark, day, snap.Weapons, SpeedGate.Kmh(snap))
	local what: number | string = if nxt then nxt.Zone or "Avenue" else "Avenue"
	if not nxt or CardRules.Paid(mark, day, what) then
		return nil
	end
	local total = CardRules.Total(nxt.Zone)
	return {
		Id = "Mark" .. what, Color = "Blue", Key = if nxt.Left == 1 then "MARK_LINE_ONE" else "MARK_LINE_MANY", N = nxt.Left, Money = CardRules.Worth(what, income),
		Have = total - nxt.Left, Need = total, Seconds = nxt.Left * trip, Ids = nxt.Ids,
	}
end

return CardRules
