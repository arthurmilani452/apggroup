--[[
	FloorRules (ModuleScript em ReplicatedStorage > Shared): as contas dos ANDARES POR DENTRO (os números: Shared/FloorBook; as medidas: Shared/FloorLayout; o servidor:
	Game/Floors, com o elevador no Game/Home e o roubo no Game/Invasion). Puro: sem serviços do Roblox; o `now` são segundos Unix e vem de fora.
	`andar` é o número do minério (2 = Pedra ... 8 = Diamante); 1 = o salão. As posições são x, y, z no quadro do SALÃO (Shared/HomeLayout).
	O save (data.Floors): { Since = { desde quando o monte de cada andar enche, do 2 em diante } }. Levou ou recolheu: o relógio dele recomeça de agora.
	  FloorRules.On()                          os andares existem? (FloorBook.On e a casa por dentro)
	  FloorRules.Top(nível)                    o andar mais alto da base desse nível (1 = só o salão: não há elevador)
	  FloorRules.Has(nível, andar)             essa base tem esse andar?
	  FloorRules.Ore(andar)                    o minério dele (LevelBook.Ores)
	  FloorRules.Clean(save, nível, now)       o save em ordem: um relógio por andar que a base tem; o que falta (ou veio torto) começa vazio, agora
	  FloorRules.Fill(save, andar, now)        quanto está cheio, de 0 a 1
	  FloorRules.Size(cheio)                   o tamanho do monte: 0 (vazio) a 5
	  FloorRules.Take(save, andar, now)        esvazia; devolve quanto tinha (0 = estava vazio, e nada muda)
	  FloorRules.Back(save, andar, cheio, now) devolve ao monte o que tinha saído, sem passar de um cheio
	  FloorRules.Encode(save, nível) / Decode(texto)   o atributo Floors do terreno: os relógios, para a tela de todos
	  FloorRules.Own(nível, andar, cheio)      quanto o dono recolhe, sem os bônus dele
	  FloorRules.Zone(save)                    a zona mais alta que a pessoa já roubou (o caixa dela é a medida do ladrão)
	  FloorRules.Bag(andar, zona, cheio)       o que vai no malote do ladrão: { Amount = preço de rua, Rate = o teto, em segundos da máquina por dinheiro de rua }.
	                                           Quem converte para quem entrega é o LevelRules.Bag
	  FloorRules.Hold(andar) / Time(de, para)  segurar o botão de roubar, e a viagem do elevador (s)
	  FloorRules.CanRide(s)                    o pedido do elevador vale? (e a chave do aviso)
	  FloorRules.Up(andar)                     a altura do piso dele, a partir do piso do salão
	  FloorRules.Where(x, y, z)                em que andar esse ponto está (nil = em nenhum)
	  FloorRules.NearLift(andar, x, y, z) / NearPile(andar, x, y, z)   perto da porta do elevador daquele andar (1 = o do salão), ou do monte dele
	  FloorRules.Out(andar, lado)              { x, z, giro } de quem sai do elevador naquele andar
	  FloorRules.InLift(x, y, z)               o meio do corpo está dentro do elevador do salão?
	  FloorRules.LiftSolids() / Solids()       as caixas da colisão: do elevador do salão (no quadro dele) e de uma sala (no quadro dela)
]]
local Shared = script.Parent
local Book = require(Shared.FloorBook)
local Config = require(Shared.Config)
local HomeLayout = require(Shared.HomeLayout)
local Layout = require(Shared.FloorLayout)
local LevelBook = require(Shared.LevelBook)
local LevelRules = require(Shared.LevelRules)
local ShopBook = require(Shared.ShopBook)

local FloorRules = {}

export type Save = { Since: { number } }
export type Box = { Name: string, Size: { number }, At: { number } }

local INCOME = Config.Farm.Income
local LAST = #LevelBook.Ores
local ROOM, LIFT, PILE = Layout.Room, Layout.Lift, Layout.Pedestal
local WALL = 2 -- a grossura das caixas das paredes, do piso e do teto (studs)

function FloorRules.On(): boolean
	return Book.On and Config.Home.On
end

function FloorRules.Top(level: number): number
	if not FloorRules.On() then
		return 1
	end
	local _, index = LevelRules.Ore(level)
	return index
end

local function floorOf(floor: any): number?
	return if type(floor) == "number" and floor == math.floor(floor) and floor >= 2 and floor <= LAST then floor else nil
end

function FloorRules.Has(level: number, floor: any): boolean
	local n = floorOf(floor)
	return n ~= nil and n <= FloorRules.Top(level)
end

function FloorRules.Ore(floor: number): any
	return LevelBook.Ores[floor]
end

---------------------------------------------------------------------
-- O monte: o relógio de cada um
---------------------------------------------------------------------

-- um relógio que serve: um número de verdade, depois do começo dos tempos e que não está no futuro (relógio torto entre servidores: começa de agora)
local function clock(since: any, now: number): number
	return if type(since) == "number" and since == since and since > 0 and since <= now then since else now
end

function FloorRules.Clean(raw: any, level: number, now: number): Save
	local list = if type(raw) == "table" and type(raw.Since) == "table" then raw.Since else {}
	local save: Save = { Since = {} }
	for i = 1, FloorRules.Top(level) - 1 do
		save.Since[i] = clock(list[i], now)
	end
	return save
end

function FloorRules.Fill(save: any, floor: number, now: number): number
	local since = if type(save) == "table" and type(save.Since) == "table" then save.Since[floor - 1] else nil
	return if since == nil then 0 else math.clamp((now - clock(since, now)) / Book.Full, 0, 1)
end

function FloorRules.Size(fill: number): number
	local size = 0
	for i, from in Book.Sizes do
		if fill >= from then
			size = i
		end
	end
	return size
end

function FloorRules.Take(save: Save, floor: number, now: number): number
	local fill = FloorRules.Fill(save, floor, now)
	if fill < Book.Least then
		return 0
	end
	save.Since[floor - 1] = now
	return fill
end

function FloorRules.Back(save: Save, floor: number, fill: number, now: number)
	if save.Since[floor - 1] ~= nil and type(fill) == "number" and fill > 0 then
		save.Since[floor - 1] = now - math.min(1, FloorRules.Fill(save, floor, now) + fill) * Book.Full
	end
end

function FloorRules.Encode(save: any, level: number): string
	local out = {}
	for i = 1, FloorRules.Top(level) - 1 do
		local since = if type(save) == "table" and type(save.Since) == "table" then save.Since[i] else nil
		table.insert(out, string.format("%d", if type(since) == "number" and since == since and since > 0 and since < 1e12 then math.floor(since) else 0))
	end
	return table.concat(out, ",")
end

-- (o 0 é o de quem ainda não tem relógio: vazio)
function FloorRules.Decode(text: any): Save
	local save: Save = { Since = {} }
	for part in string.gmatch(if type(text) == "string" then text else "", "[^,]+") do
		table.insert(save.Since, tonumber(part) or 0)
	end
	return save
end

---------------------------------------------------------------------
-- Quanto vale
---------------------------------------------------------------------

function FloorRules.Own(level: number, floor: number, fill: number): number
	local income = INCOME[math.clamp(math.floor(level), 1, #INCOME)]
	return math.floor(income * Book.Own * Book.Times[floor - 1] * math.clamp(fill, 0, 1) + 0.5)
end

function FloorRules.Zone(data: any): number
	local stats = if type(data) == "table" then data.Stats else nil
	local reach = 1
	for id, done in if type(stats) == "table" and type(stats.ShopsRobbed) == "table" then stats.ShopsRobbed else {} do
		local shop = if done == true then ShopBook.Find(id) else nil
		if shop and shop.Enabled then
			reach = math.max(reach, shop.Zone)
		end
	end
	return reach
end

-- o caixa mais cheio entre as lojas abertas de uma zona
local function till(zone: number): number
	local best = 0
	for _, id in ShopBook.Ids() do
		local shop = ShopBook.Find(id)
		if shop.Zone == zone then
			best = math.max(best, shop.Money)
		end
	end
	return best
end

function FloorRules.Bag(floor: number, zone: number, fill: number): { Amount: number, Rate: number }
	local times = Book.Times[floor - 1]
	local full = till(zone) * Book.Good * times
	return { Amount = math.max(1, math.floor(full * math.clamp(fill, 0, 1) + 0.5)), Rate = Book.Most * times / Book.Times[#Book.Times] / full }
end

function FloorRules.Hold(floor: number): number
	return Book.Hold.Steal + (floor - 2) * Book.Hold.Each
end

function FloorRules.Time(from: number, to: number): number
	return Book.Ride.Time + (math.max(from, to) - 2) * Book.Ride.Each
end

---------------------------------------------------------------------
-- O elevador
---------------------------------------------------------------------

-- s = { Inside (está dentro dessa casa), Top (o andar mais alto dela), From (onde está; 1 = o salão), To, Ready (vivo, em pé e solto), Busy (já entrando, saindo ou
--       viajando), Since (s desde a última passagem), Near (perto da porta) }
function FloorRules.CanRide(s: { [string]: any }): (boolean, string?)
	if not s.Inside or not s.Ready or s.Busy or not s.Near or s.Since < Book.Ride.Every then
		return false, nil
	elseif s.To ~= 1 and (floorOf(s.To) == nil or s.To > s.Top) then
		return false, "LIFT_NONE"
	end
	return s.To ~= s.From, nil
end

---------------------------------------------------------------------
-- Onde fica cada coisa
---------------------------------------------------------------------

function FloorRules.Up(floor: number): number
	return if floor <= 1 then 0 else Layout.First + (floor - 2) * Layout.Step
end

function FloorRules.Where(x: number, y: number, z: number): number?
	local side, tall = Config.Home.Margin[1], Config.Home.Margin[2]
	local floor = floorOf(math.floor((y - Layout.First + tall) / Layout.Step) + 2)
	if not floor then
		return nil
	end
	local up, deep = y - FloorRules.Up(floor), z - Layout.Z
	local inside = up <= ROOM.H + tall and x >= ROOM.X0 - side and x <= ROOM.X1 + side and deep >= ROOM.Z0 - side and deep <= ROOM.Z1 + LIFT.D + side
	return if inside then floor else nil
end

-- a porta do elevador do salão, girada, ou a de um andar: o ponto no quadro dela (-Z = para fora) vira x e z do salão
local function door(floor: number, x: number, z: number): (number, number)
	if floor > 1 then
		return x, Layout.Z + z
	end
	local at = HomeLayout.Lift
	local turn = math.rad(at.Yaw)
	return at.X + x * math.cos(turn) + z * math.sin(turn), at.Z + z * math.cos(turn) - x * math.sin(turn)
end

function FloorRules.NearLift(floor: number, x: number, y: number, z: number): boolean
	local px, pz = door(floor, 0, 0)
	return math.abs(y - FloorRules.Up(floor)) < LIFT.H and math.sqrt((x - px) ^ 2 + (z - pz) ^ 2) <= Book.Ride.Prompt + Book.Ride.Slack
end

function FloorRules.NearPile(floor: number, x: number, y: number, z: number): boolean
	return math.abs(y - FloorRules.Up(floor)) < ROOM.H and math.sqrt((x - PILE.X) ^ 2 + (z - Layout.Z - PILE.Z) ^ 2) <= Book.Prompt + Config.Invasion.DistanceSlack
end

function FloorRules.Out(floor: number, side: number): { number }
	local x, z = door(floor, side, Layout.Enter[2])
	return { x, z, if floor > 1 then 0 else HomeLayout.Lift.Yaw }
end

function FloorRules.InLift(x: number, y: number, z: number): boolean
	local x0, z0 = door(1, -LIFT.W / 2, 0)
	local x1, z1 = door(1, LIFT.W / 2, LIFT.D)
	local wide = Config.Home.Body[1]
	return y < LIFT.H and y > -1 and x > math.min(x0, x1) - wide and x < math.max(x0, x1) + wide and z > math.min(z0, z1) - wide and z < math.max(z0, z1) + wide
end

local function box(list: { Box }, name: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number)
	table.insert(list, { Name = name, Size = { x1 - x0, y1 - y0, z1 - z0 }, At = { (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 } })
end

-- a folha da porta (LiftDoor) é sólida para todo mundo; só a tela de quem viaja a atravessa, no próprio boneco
local function leaf(list: { Box })
	local wide, z = LIFT.Door.W / 2, LIFT.Leaf[1]
	box(list, "LiftDoor", -wide, wide, 0, LIFT.Door.H, z, z + LIFT.Leaf[2])
end

function FloorRules.LiftSolids(): { Box }
	local list: { Box } = {}
	local w, wide, h = LIFT.W / 2, LIFT.Door.W / 2, LIFT.Door.H
	box(list, "LiftWall", -w, -wide, 0, LIFT.H, 0, LIFT.D)
	box(list, "LiftWall", wide, w, 0, LIFT.H, 0, LIFT.D)
	box(list, "LiftWall", -wide, wide, h, LIFT.H, 0, LIFT.D)
	leaf(list)
	return list
end

function FloorRules.Solids(): { Box }
	local list: { Box } = {}
	local x0, x1, z0, z1, h = ROOM.X0, ROOM.X1, ROOM.Z0, ROOM.Z1, ROOM.H
	local wide, deep = LIFT.Door.W / 2, LIFT.D
	box(list, "Floor", x0 - WALL, x1 + WALL, -WALL, 0, z0 - WALL, z1 + deep + WALL)
	box(list, "Ceiling", x0 - WALL, x1 + WALL, h, h + WALL, z0 - WALL, z1 + deep + WALL)
	box(list, "WallL", x0 - WALL, x0, 0, h, z0 - WALL, z1)
	box(list, "WallR", x1, x1 + WALL, 0, h, z0 - WALL, z1)
	box(list, "WallBack", x0, x1, 0, h, z0 - WALL, z0)
	-- a parede da frente tem a grossura da cabine: os lados do vão são os da cabine também
	box(list, "WallFront", x0 - WALL, -wide, 0, h, z1, z1 + deep)
	box(list, "WallFront", wide, x1 + WALL, 0, h, z1, z1 + deep)
	box(list, "WallFront", -wide, wide, LIFT.Door.H, h, z1, z1 + deep)
	box(list, "WallCabin", -wide, wide, 0, LIFT.Door.H, z1 + deep, z1 + deep + WALL)
	leaf(list)
	for _, body in PILE.Body do
		box(list, "Pedestal", PILE.X - body[1] / 2, PILE.X + body[1] / 2, 0, PILE.Tall, PILE.Z - body[2] / 2, PILE.Z + body[2] / 2)
	end
	return list
end

return FloorRules
