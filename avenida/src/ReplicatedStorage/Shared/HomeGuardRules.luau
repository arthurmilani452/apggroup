--[[
	HomeGuardRules: as contas dos guardas da casa (Config.HomeGuards), sem Roblox (o Lune testa). Quem cobra, conta o tempo e bate é o servidor
	(Game/HomeGuards); a tela só mostra. Tudo aqui é no frame do terreno: X = tangente, Z = a frente (para a rua), Yaw em radianos com a frente do
	bicho em -Z (como o CFrame).
	  HomeGuardRules.Clean(save)                 - { Dog, Guard, Name, Out } sem nada torto (sempre uma tabela nova): os níveis (0 = não tem), o nome (0 = o
	                                               de fábrica) e quantos ladrões eles já puseram para correr
	  HomeGuardRules.Def(what, nível)            - a linha do nível ("Dog" ou "Guard"), ou nil
	  HomeGuardRules.Price(what, nível, base?)   - quanto custa CHEGAR nesse nível para quem tem a base nesse outro; nil = não existe
	  HomeGuardRules.DogName(nome)               - o texto do nome escolhido; nil = o de fábrica
	  HomeGuardRules.Kennel() / Rest() / Door()  - onde fica a casinha (x, z, yaw); onde ele deita na frente dela; para onde ela olha
	  HomeGuardRules.InYard(x, z)                - dentro do quintal (onde ele pega gente)
	  HomeGuardRules.Boxes(nível da base)        - o que o cachorro contorna: { x0, x1, z0, z1 }
	  HomeGuardRules.Way(x, z, tx, tz, caixas)   - (x, z, direto): o próximo ponto do caminho até lá, contornando as caixas
	  HomeGuardRules.NewDog(nível)               - o cachorro, deitado em casa
	  HomeGuardRules.Step(dog, ask)              - um passo dele; devolve o que aconteceu (veja EVENTS)
	  HomeGuardRules.Hurt / Slip / Gate / Pet    - levou pancada; escorregou na casca; bateram no portão; o dono fez carinho
]]

local Config = require(script.Parent.Config)
local LevelBook = require(script.Parent.LevelBook)
local LevelRules = require(script.Parent.LevelRules)

local HomeGuardRules = {}

local C = Config.HomeGuards
local D = C.Dog

export type Box = { number }
export type Save = { Dog: number, Guard: number, Name: number, Out: number }
export type Prey = { Id: any, X: number, Z: number, Fx: number?, Fz: number? } -- F = para onde a pessoa olha
-- State: "sleep" dormindo · "home" em casa · "warn" rosnando · "chase" correndo · "hold" pendurado na calça · "look" a pessoa saiu · "bark" latindo no
-- portão · "back" voltando · "down" tonto · "slip" escorregou · "pet" ganhando carinho
export type Dog = {
	Level: number, State: string, Since: number, X: number, Z: number, Yaw: number, Health: number,
	Target: any, Until: number, Next: number, Calm: number, Gate: number, Rest: number, Moving: boolean,
}
export type Ask = { Now: number, Dt: number, House: number, Prey: { Prey } }

-- o que o Step devolve, na ordem: { "warn", id } · { "chase", id } · { "bite", id } · { "release", id } · { "home" } · { "sleep" } · { "up" }
export type Event = { any }

local LAST = { Dog = #D.Levels, Guard = #C.Guard.Levels }
HomeGuardRules.Last = LAST

-- um número de verdade, inteiro e nunca negativo; o resto (nil, texto, NaN, infinito) vira 0
local function whole(value: any): number
	return if type(value) == "number" and value == value and math.abs(value) < math.huge then math.max(0, math.floor(value)) else 0
end

---------------------------------------------------------------------
-- O save e a loja
---------------------------------------------------------------------

function HomeGuardRules.Clean(raw: any): Save
	local box = if type(raw) == "table" then raw else {}
	local name = whole(box.Name)
	return { Dog = math.min(whole(box.Dog), LAST.Dog), Guard = math.min(whole(box.Guard), LAST.Guard), Name = if name <= #C.Names then name else 0, Out = whole(box.Out) }
end

function HomeGuardRules.Def(what: string, level: any): any?
	local list = if what == "Dog" then D.Levels elseif what == "Guard" then C.Guard.Levels else nil
	return if list and type(level) == "number" then list[level] else nil
end

function HomeGuardRules.Price(what: string, level: number, base: number?): number?
	local def = HomeGuardRules.Def(what, level)
	return if def then LevelRules.Price(def.Price, base or 1) else nil
end

function HomeGuardRules.DogName(name: any): string?
	return if type(name) == "number" then C.Names[name] else nil
end

---------------------------------------------------------------------
-- O quintal
---------------------------------------------------------------------

function HomeGuardRules.Door(): (number, number)
	local yaw = math.rad(D.Kennel.Yaw)
	return -math.sin(yaw), -math.cos(yaw)
end

function HomeGuardRules.Kennel(): (number, number, number)
	return D.Kennel.X, D.Kennel.Z, math.rad(D.Kennel.Yaw)
end

function HomeGuardRules.Rest(): (number, number)
	local dx, dz = HomeGuardRules.Door()
	return D.Kennel.X + dx * D.Kennel.Rest, D.Kennel.Z + dz * D.Kennel.Rest
end

function HomeGuardRules.InYard(x: number, z: number): boolean
	return math.abs(x) <= D.Yard.X and z >= D.Yard.Z0 and z <= D.Yard.Z1
end

-- a mesa do plano, os dois canteiros da frente e o canto do jardim (os números do builder/bases.py; tests/test_guardas.py confere)
local FIXED: { Box } = {
	{ 13.2, 21.6, 4.8, 13.2 },
	{ 6.8, 26.4, 28.45, 31.35 },
	{ -23.7, -9.1, 18.45, 27.15 }, -- o mostruário dos tesouros (Shared/TreasureBook.At)
	{ -24.1, -12.1, 2, 14 },
}

local DOOR = -2 -- a âncora Door no terreno (builder/world.py)
function HomeGuardRules.Boxes(level: any): { Box }
	local half = D.Kennel.Half
	local list = table.clone(FIXED)
	table.insert(list, { D.Kennel.X - half, D.Kennel.X + half, D.Kennel.Z - half, D.Kennel.Z + half })
	for _, m in LevelRules.Masses(math.max(1, whole(level)), DOOR) do -- o barraco, ou o prédio e a portaria
		table.insert(list, { m[1], m[2], DOOR + m[4], DOOR + m[5] })
	end
	for _, m in LevelRules.Backs(math.max(1, whole(level)), DOOR) do -- e o que cresce atrás: o puxadinho, ou o anexo
		table.insert(list, { m[1], m[2], DOOR + m[4], DOOR + m[5] })
	end
	if LevelRules.IsTower(math.max(1, whole(level))) then -- as colunas da portaria
		local side = LevelBook.Porch.Side
		table.insert(list, { -side[1], side[1], DOOR - side[2], DOOR + side[2] })
	end
	return list
end

local EDGE = 0.05 -- a quina por onde ele passa fica este tanto fora da caixa engordada

-- a caixa engordada pelo corpo dele
local function fat(box: Box): (number, number, number, number)
	local r = D.Body
	return box[1] - r, box[2] + r, box[3] - r, box[4] + r
end

local function within(box: Box, x: number, z: number): boolean
	local x0, x1, z0, z1 = fat(box)
	return x > x0 and x < x1 and z > z0 and z < z1
end

-- o caminho reto de um ponto ao outro atravessa a caixa engordada? (encostar na beira não conta)
local function crosses(box: Box, ax: number, az: number, bx: number, bz: number): boolean
	local x0, x1, z0, z1 = fat(box)
	local t0, t1 = 0, 1
	for _, side in { { ax, bx - ax, x0, x1 }, { az, bz - az, z0, z1 } } do
		local from, run, low, high = side[1], side[2], side[3], side[4]
		if math.abs(run) < 1e-9 then
			if from <= low or from >= high then
				return false
			end
		else
			local a, b = (low - from) / run, (high - from) / run
			t0, t1 = math.max(t0, math.min(a, b)), math.min(t1, math.max(a, b))
		end
	end
	return t1 - t0 > 1e-6
end

local function clear(boxes: { Box }, ax: number, az: number, bx: number, bz: number): boolean
	for _, box in boxes do
		if crosses(box, ax, az, bx, bz) then
			return false
		end
	end
	return true
end

local function hold(x: number, z: number): (number, number)
	return math.clamp(x, -D.Yard.X, D.Yard.X), math.clamp(z, D.Yard.Z0, D.Yard.Z1)
end

-- dentro de uma caixa (a pessoa em cima da mesa, atrás da fonte): o ponto livre mais perto, do lado de fora dela
local function free(boxes: { Box }, x: number, z: number): (number, number)
	x, z = hold(x, z)
	local bx, bz, near = x, z, math.huge
	local blocked = false
	for _, box in boxes do
		if within(box, x, z) then
			blocked = true
			local x0, x1, z0, z1 = fat(box)
			for _, p in { { x0 - EDGE, z }, { x1 + EDGE, z }, { x, z0 - EDGE }, { x, z1 + EDGE } } do
				local px, pz = hold(p[1], p[2])
				local d = math.sqrt((px - x) ^ 2 + (pz - z) ^ 2)
				local good = d < near
				for _, other in if good then boxes else {} do
					good = good and not within(other, px, pz)
				end
				if good then
					bx, bz, near = px, pz, d
				end
			end
		end
	end
	return if blocked then bx else x, if blocked then bz else z
end

function HomeGuardRules.Way(x: number, z: number, tx: number, tz: number, boxes: { Box }): (number, number, boolean)
	tx, tz = free(boxes, tx, tz)
	local sx, sz = free(boxes, x, z)
	if (sx - x) ^ 2 + (sz - z) ^ 2 > 0.01 then
		return sx, sz, false -- estava dentro de uma caixa: sai dela primeiro
	end
	if clear(boxes, x, z, tx, tz) then
		return tx, tz, true
	end
	-- as quinas de todas as caixas, e o caminho mais curto por elas (são poucas: seis caixas)
	local nodes = { { x, z }, { tx, tz } }
	for _, box in boxes do
		local x0, x1, z0, z1 = fat(box)
		for _, p in { { x0 - EDGE, z0 - EDGE }, { x0 - EDGE, z1 + EDGE }, { x1 + EDGE, z0 - EDGE }, { x1 + EDGE, z1 + EDGE } } do
			local good = HomeGuardRules.InYard(p[1], p[2])
			for _, other in if good then boxes else {} do
				good = good and not within(other, p[1], p[2])
			end
			if good then
				table.insert(nodes, p)
			end
		end
	end
	local cost, from, done = { [1] = 0 } :: { [number]: number }, {} :: { [number]: number }, {}
	while true do
		local at, best = nil :: number?, math.huge
		for i, c in cost do
			if not done[i] and c < best then
				at, best = i, c
			end
		end
		if at == nil or at == 2 then
			break
		end
		done[at] = true
		local a = nodes[at]
		for i, b in nodes do
			if not done[i] then
				local c = best + math.sqrt((a[1] - b[1]) ^ 2 + (a[2] - b[2]) ^ 2)
				if c < (cost[i] or math.huge) and clear(boxes, a[1], a[2], b[1], b[2]) then
					cost[i], from[i] = c, at
				end
			end
		end
	end
	if not from[2] then
		return tx, tz, true -- sem caminho (não acontece com estas caixas): vai reto
	end
	local step = 2
	while from[step] and from[step] ~= 1 do
		step = from[step]
	end
	return nodes[step][1], nodes[step][2], false
end

---------------------------------------------------------------------
-- O cachorro
---------------------------------------------------------------------

local function healthOf(level: number): number
	local def = HomeGuardRules.Def("Dog", level)
	return if def then def.Health else 1
end

function HomeGuardRules.NewDog(level: number, now: number): Dog
	local x, z = HomeGuardRules.Rest()
	return {
		Level = level, State = "home", Since = now, X = x, Z = z, Yaw = math.rad(D.Kennel.Yaw), Health = healthOf(level),
		Target = nil, Until = 0, Next = 0, Calm = -math.huge, Gate = 0, Rest = 0, Moving = false,
	}
end

local function set(dog: Dog, state: string, now: number, until_: number?)
	if dog.State ~= state then
		dog.State, dog.Since = state, now
	end
	dog.Until = until_ or 0
	dog.Moving = false
end

local function face(dog: Dog, x: number, z: number)
	local dx, dz = x - dog.X, z - dog.Z
	if dx * dx + dz * dz > 0.01 then
		dog.Yaw = math.atan2(-dx, -dz)
	end
end

-- anda `run` studs na direção de lá, pelas quinas; devolve o que faltou andar em linha reta
local function walk(dog: Dog, tx: number, tz: number, run: number, boxes: { Box }): number
	for _ = 1, 4 do
		local wx, wz, last = HomeGuardRules.Way(dog.X, dog.Z, tx, tz, boxes)
		local dx, dz = wx - dog.X, wz - dog.Z
		local d = math.sqrt(dx * dx + dz * dz)
		if d > 0.05 then
			dog.Yaw = math.atan2(-dx, -dz)
			dog.Moving = true
		end
		if d > run then
			dog.X, dog.Z = dog.X + dx / d * run, dog.Z + dz / d * run
			break
		end
		dog.X, dog.Z = wx, wz
		run -= d
		if last then
			break
		end
	end
	return math.sqrt((tx - dog.X) ^ 2 + (tz - dog.Z) ^ 2)
end

local function far(dog: Dog, prey: Prey): number
	return math.sqrt((prey.X - dog.X) ^ 2 + (prey.Z - dog.Z) ^ 2)
end

-- quem ele vai pegar: o de antes enquanto estiver por perto; senão o mais perto dele
local function pick(dog: Dog, list: { Prey }): Prey?
	local best, near = nil :: Prey?, math.huge
	for _, prey in list do
		local d = far(dog, prey) - (if prey.Id == dog.Target then 6 else 0)
		if d < near then
			best, near = prey, d
		end
	end
	return best
end

local AWAKE = { warn = true, chase = true, hold = true } -- já está atrás de alguém

function HomeGuardRules.Step(dog: Dog, ask: Ask): { Event }
	local now, events = ask.Now, {} :: { Event }
	local def = HomeGuardRules.Def("Dog", dog.Level)
	if not def then
		return events
	end
	dog.Moving = false
	if dog.State == "down" then
		if now < dog.Until then
			return events
		end
		dog.Health = def.Health
		set(dog, "back", now)
		table.insert(events, { "up" })
	elseif dog.State == "slip" then
		if now < dog.Until then
			return events
		end
		set(dog, "look", now)
	elseif dog.State == "hold" then
		local held: Prey? = nil
		for _, prey in ask.Prey do
			held = if prey.Id == dog.Target then prey else held
		end
		if held and now < dog.Until then
			-- vai junto, atrás da pessoa (nem o muro o segura: quem sai pelo portão com ele pendurado o leva até ele soltar)
			local fx, fz = held.Fx or 0, held.Fz or 0
			dog.X, dog.Z = held.X - fx * D.Back, held.Z - fz * D.Back
			face(dog, held.X, held.Z)
			return events
		end
		table.insert(events, { "release", dog.Target })
		dog.Next = now + D.Cooldown
		set(dog, "chase", now)
	end

	local boxes = HomeGuardRules.Boxes(ask.House)
	local prey = pick(dog, ask.Prey)
	if prey then
		dog.Calm = now
		if not AWAKE[dog.State] then
			set(dog, "warn", now, now + D.Warn)
			table.insert(events, { "warn", prey.Id })
		end
		dog.Target = prey.Id
		if dog.State == "warn" then
			face(dog, prey.X, prey.Z)
			if now < dog.Until then
				return events
			end
			set(dog, "chase", now)
			table.insert(events, { "chase", prey.Id })
		end
		local d = far(dog, prey)
		if d <= D.Reach and now >= dog.Next then
			set(dog, "hold", now, now + D.Hold)
			table.insert(events, { "bite", prey.Id })
		elseif d > D.Reach * 0.8 then
			walk(dog, prey.X, prey.Z, math.min(def.Speed * ask.Dt, math.max(0, d - D.Reach * 0.6)), boxes)
		else
			face(dog, prey.X, prey.Z) -- perto, esperando a hora de morder outra vez: rosna
		end
		return events
	end

	dog.Target = nil
	if dog.State == "pet" and now < dog.Until then
		return events
	end
	if now < dog.Gate then
		-- estão batendo no portão: corre até ele e late, do lado de dentro
		if dog.State ~= "bark" then
			set(dog, "bark", now)
		end
		dog.Calm = now
		if walk(dog, D.GateAt[1], D.GateAt[2], def.Speed * ask.Dt, boxes) < 0.5 then
			dog.Yaw = math.pi -- a frente dele (-Z) para a rua
		end
		return events
	end
	if AWAKE[dog.State] or dog.State == "bark" then
		set(dog, "look", now)
	end
	if dog.State == "look" and now - dog.Calm < D.Calm then
		return events
	end
	local rx, rz = HomeGuardRules.Rest()
	if dog.State ~= "home" and dog.State ~= "sleep" then
		if dog.State ~= "back" then
			set(dog, "back", now)
		end
		if walk(dog, rx, rz, def.Speed * D.Trot * ask.Dt, boxes) < 0.05 then
			dog.Yaw = math.rad(D.Kennel.Yaw)
			dog.Health = def.Health
			set(dog, "home", now)
			table.insert(events, { "home" })
		end
	elseif dog.State == "home" and now - dog.Since >= D.Sleep then
		set(dog, "sleep", now)
		table.insert(events, { "sleep" })
	end
	return events
end

-- levou pancada: devolve true se caiu com ela
function HomeGuardRules.Hurt(dog: Dog, amount: number, now: number): boolean
	if dog.State == "down" or not (amount > 0) then
		return false
	end
	dog.Health = math.max(0, dog.Health - amount)
	if dog.Health > 0 then
		return false
	end
	dog.Target = nil
	dog.Next = 0
	set(dog, "down", now, now + D.Down)
	return true
end

function HomeGuardRules.Slip(dog: Dog, seconds: number, now: number): boolean
	if dog.State == "down" or dog.State == "slip" or dog.State == "hold" then
		return false
	end
	dog.Calm = now
	set(dog, "slip", now, now + seconds)
	return true
end

-- bateram no portão: ele late lá por um tempo (caído ou atrás de alguém, não)
function HomeGuardRules.Gate(dog: Dog, now: number)
	dog.Gate = now + D.Gate
end

-- o carinho do dono: só parado, em casa (acordado ou dormindo), e com um descanso entre um e outro
function HomeGuardRules.Pet(dog: Dog, now: number): boolean
	if (dog.State ~= "home" and dog.State ~= "sleep") or now < dog.Rest then
		return false
	end
	dog.Rest = now + D.Pet.Seconds + D.Pet.Rest
	set(dog, "pet", now, now + D.Pet.Seconds)
	return true
end

return HomeGuardRules
