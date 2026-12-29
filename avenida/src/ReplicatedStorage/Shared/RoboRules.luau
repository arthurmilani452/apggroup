--[[
	RoboRules (ModuleScript em ReplicatedStorage > Shared): o DELEGADO ROBÔ (Config.Robo), o chefão dos sábados, sem serviços do Roblox (testado no
	Lune). O servidor (Game/Robo) anda com o estado; a tela (RoboFight, RoboScene) desenha com as mesmas contas.
	  A hora:  RoboRules.Day(now) / Saturday(now)   - o dia de Brasília / é sábado?
	           RoboRules.Takes(at)                  - esta saída do carro-forte é dele?
	           RoboRules.Next(now)                  - a próxima vinda (math.huge = desligado)
	           RoboRules.Truck(now)                 - a próxima do carro-forte, pulando a do robô
	           RoboRules.Board(now)                 - o que o mural diz: "today" (ainda vem hoje) ou "week" (só no sábado)
	           RoboRules.Long()                     - o máximo que ele fica, da queda do céu até sumir
	  O estado (uma vinda): RoboRules.New(now) -> { Phase, Since, Life, X, Z, Yaw, Act, Hits... }; Phase: "enter" (a entrada), "fight", "down" (caiu) e
	           "leave" (o tempo acabou, vai embora rindo)
	           RoboRules.Tick(run, now, people, roll) - um passo; people = quem está na arena { Id, X, Z, Y } (Y = a altura do pé); roll() = sorte de 0 a 1.
	           Devolve "fight", "act" (começou um golpe: run.Act), "rest" (acabou), "leave" ou "gone" quando muda
	           RoboRules.Place(run, now)            - x, z e para onde olha, no meio do golpe também
	           RoboRules.Mad(life)                  - a braveza: 0, 1 ou 2
	  Os golpes (Act: "Stomp", "Donut" e "Siren"), sempre avisados no chão por Warn segundos antes:
	           RoboRules.Catch(run, before, now, people) - quem levou entre um passo e outro: { { Id, What, X, Z } } (X, Z = de onde veio)
	           RoboRules.Foot(act) / Beam(act, now) / Donut(spot, seconds) - o pé da pisada / o ângulo do facho / onde a rosquinha está
	           RoboRules.Eat(run, now, x, z)        - come a rosquinha parada: o número dela, ou nil
	           RoboRules.Pack(act) / Unpack(text)   - o golpe num texto só (um atributo), para chegar inteiro na tela
	  A pancada: RoboRules.Open(run, now)          - a hora boa: o pé preso e a portinha das costas aberta
	           RoboRules.Behind(x, z, yaw, px, pz) - a pessoa está nas costas dele?
	           RoboRules.Strike(run, id, weapon, damage, now, px, pz) - contou?, foi a que derrubou?, foi na hora boa?
	           RoboRules.Top(run)                  - quem mais bateu, em segundos de pancada
	           RoboRules.Settle(run)               - quem recebe; da segunda vez em diante, nil (o prêmio sai uma vez só)
	  O prêmio: RoboRules.Prize(save, day, won, income, zone) -> { Money, Part?, Left, First, Won } e RoboRules.Keep(save, day, prize), que guarda
	Ângulo (yaw) em radianos, como no Roblox: com 0 ele olha para -Z.
]]
local Config = require(script.Parent.Config)
local LevelRules = require(script.Parent.LevelRules)

local RoboRules = {}

local C = Config.Robo
local S, D, B = C.Stomp, C.Donut, C.Siren
local DAY, HOUR = 86400, 3600
local X0, Z0 = C.At[1], C.At[2]

export type Person = { Id: number, X: number, Z: number, Y: number }
export type Spot = { X: number, Z: number, DX: number, DZ: number, Long: number, At: number } -- cai em (X, Z) aos At segundos do golpe e rola Long studs
export type Act = {
	Kind: string, At: number, Warn: number, Over: number, -- a hora em que o aviso começou, quanto ele dura e a hora em que o golpe acaba
	FromX: number, FromZ: number, FromYaw: number, X: number, Z: number, Yaw: number, -- de onde ele sai e onde ele fica
	SX: number, SZ: number, Side: number, -- a pisada: o meio da sombra e o pé (1 = o direito)
	Angle: number, Dir: number, Sweep: number, -- o facho: de onde sai, para que lado gira e em quanto tempo
	Spots: { Spot },
}
export type Hit = { Seconds: number, Count: number, Last: number, Rate: number }
export type Run = {
	Phase: string, Start: number, Since: number, Life: number, X: number, Z: number, Yaw: number, Rest: number, N: number, Act: Act?,
	Hits: { [number]: Hit }, Free: { [number]: number }, Lying: { any }, Paid: boolean,
}

local function number(v: any, fallback: number): number
	return if type(v) == "number" and v == v and math.abs(v) < math.huge then v else fallback
end

local function smooth(k: number): number
	local t = math.clamp(k, 0, 1)
	return t * t * (3 - 2 * t)
end

local function far(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- a volta mais curta de um ângulo a outro
local function turn(from: number, to: number): number
	return (to - from + math.pi) % (math.pi * 2) - math.pi
end

-- para onde olhar para ver o ponto
local function facing(x: number, z: number, px: number, pz: number): number
	return math.atan2(-(px - x), -(pz - z))
end

-- o ponto a `side` para a direita e `front` para a frente de quem está em (x, z) olhando para yaw
local function ahead(x: number, z: number, yaw: number, side: number, front: number): (number, number)
	local sin, cos = math.sin(yaw), math.cos(yaw)
	return x + cos * side - sin * front, z - sin * side - cos * front
end
RoboRules.Ahead = ahead
RoboRules.Turn = turn

---------------------------------------------------------------------
-- A hora
---------------------------------------------------------------------

local function here(now: number): number -- a hora do relógio de Brasília
	return now + Config.Missions.UtcOffset * HOUR
end

function RoboRules.Day(now: number): number
	return here(now) // DAY
end

function RoboRules.Saturday(now: number): boolean
	return RoboRules.Day(now) % 7 == C.Weekday
end

function RoboRules.Takes(at: number): boolean
	if not C.Enabled or math.floor((at - C.Offset) / C.Every + 0.5) % C.Turn ~= 0 then
		return false
	end
	local hour = here(at) % DAY / HOUR
	return C.Test or (RoboRules.Saturday(at) and hour >= C.From and hour < C.To)
end

-- a primeira das vezes dele depois de `now`, sem olhar o dia
local function turnAfter(now: number): number
	local round = C.Every * C.Turn
	return (math.floor((now - C.Offset) / round) + 1) * round + C.Offset
end

function RoboRules.Next(now: number): number
	if not C.Enabled then
		return math.huge
	end
	local at = turnAfter(now)
	if RoboRules.Takes(at) then
		return at
	end
	-- a hora de abrir do sábado que vem (hoje mesmo, se ainda não abriu)
	local day = RoboRules.Day(at)
	local wait = (C.Weekday - day) % 7
	local open = (day + wait) * DAY - Config.Missions.UtcOffset * HOUR + C.From * HOUR
	if open <= at then
		open += 7 * DAY
	end
	return turnAfter(open - 1)
end

function RoboRules.Truck(now: number): number
	local at = (math.floor((now - C.Offset) / C.Every) + 1) * C.Every + C.Offset
	return if RoboRules.Takes(at) then at + C.Every else at
end

function RoboRules.Board(now: number): string
	local at = RoboRules.Next(now)
	return if at < math.huge and RoboRules.Day(at) == RoboRules.Day(now) then "today" else "week"
end

function RoboRules.Long(): number
	local act = math.max(S.Warn[1] + S.Stuck + S.Free, D.Warn[1] + D.Next * (D.Count - 1) + D.Roll + 0.3, B.Warn[1] + B.Sweep[1] + 0.3)
	return C.Enter + C.Long + act + math.max(C.Down, C.Leave)
end

---------------------------------------------------------------------
-- O estado
---------------------------------------------------------------------

function RoboRules.Inside(x: number, z: number): boolean
	return far(x, z, X0, Z0) <= C.Radius and math.sqrt(x * x + z * z) > Config.Map.PlazaRadius
end

function RoboRules.Mad(life: number): number
	return if life < C.Mad[2] then 2 elseif life < C.Mad[1] then 1 else 0
end

function RoboRules.New(now: number): Run
	-- cai olhando para a praça: é de lá que vem a turma
	return { Phase = "enter", Start = now, Since = now, Life = 1, X = X0, Z = Z0, Yaw = math.pi / 2, Rest = 0, N = 0, Act = nil, Hits = {}, Free = {}, Lying = {}, Paid = false }
end

local function enter(run: Run, phase: string, now: number)
	run.Phase, run.Since = phase, now
end

-- onde ele está no meio do golpe: na pisada, o corpo vai junto com o pé (a primeira parte do aviso é só ele levantando a perna)
function RoboRules.At(act: Act, now: number): (number, number, number)
	local k = (now - act.At) / act.Warn
	local yaw = act.FromYaw + turn(act.FromYaw, act.Yaw) * smooth(k / 0.6)
	local go = if act.Kind == "Stomp" then smooth((k - 0.35) / 0.65) else 1
	return act.FromX + (act.X - act.FromX) * go, act.FromZ + (act.Z - act.FromZ) * go, yaw
end

function RoboRules.Place(run: Run, now: number): (number, number, number)
	local act = run.Act
	if act then
		return RoboRules.At(act, now)
	end
	return run.X, run.Z, run.Yaw
end

---------------------------------------------------------------------
-- Os golpes
---------------------------------------------------------------------

-- as rosquinhas: uma para cada pessoa que der, as outras em volta dele; longe umas das outras e sem cair em cima dele
local function spots(x: number, z: number, warn: number, people: { Person }, roll: () -> number): { Spot }
	local list: { Spot } = {}
	local first = if #people > 0 then math.floor(roll() * #people) else 0
	for i = 1, D.Count do
		local best, bx, bz = -math.huge, x, z
		for try = 0, 11 do
			local who = if try == 0 then people[(first + i - 1) % math.max(#people, 1) + 1] else nil
			if i > #people then
				who = nil
			end
			local px, pz
			if who then
				px, pz = who.X, who.Z
			else
				local angle, reach = roll() * math.pi * 2, D.Off + 3 + roll() * 13
				px, pz = x + math.cos(angle) * reach, z + math.sin(angle) * reach
			end
			-- para dentro da arena (com lugar para rolar) e para fora dos pés dele
			local out = far(px, pz, X0, Z0)
			local most = C.Radius - D.Radius - 1
			if out > most then
				px, pz = X0 + (px - X0) * most / out, Z0 + (pz - Z0) * most / out
			end
			local off = far(px, pz, x, z)
			if off < D.Off then
				local angle = if off > 0.1 then math.atan2(pz - z, px - x) else roll() * math.pi * 2
				px, pz = x + math.cos(angle) * D.Off, z + math.sin(angle) * D.Off
			end
			local gap = math.huge
			for _, other in list do
				gap = math.min(gap, far(px, pz, other.X, other.Z))
			end
			if gap > best then
				best, bx, bz = gap, px, pz
			end
			if gap >= D.Gap then
				break
			end
		end
		-- rola para longe dele, um pouco torto, e para antes da beira da arena
		local angle = math.atan2(bz - z, bx - x) + (roll() - 0.5) * 1.2
		local dx, dz = math.cos(angle), math.sin(angle)
		local ox, oz = bx - X0, bz - Z0
		local along = ox * dx + oz * dz
		local edge = C.Radius - 2
		local room = -along + math.sqrt(math.max(0, along * along + edge * edge - ox * ox - oz * oz))
		table.insert(list, { X = bx, Z = bz, DX = dx, DZ = dz, Long = math.clamp(room, 0, D.Run), At = warn + (i - 1) * D.Next })
	end
	return list
end

local function begin(run: Run, now: number, people: { Person }, roll: () -> number)
	run.N += 1
	local kind = C.Order[(run.N - 1) % #C.Order + 1]
	local mad = RoboRules.Mad(run.Life) + 1
	local who = if #people > 0 then people[math.min(#people, 1 + math.floor(roll() * #people))] else nil
	local x, z = run.X, run.Z
	local yaw = if who then facing(x, z, who.X, who.Z) else run.Yaw + (roll() - 0.5) * 2
	local act: Act = {
		Kind = kind, At = now, Warn = 0, Over = 0, FromX = x, FromZ = z, FromYaw = run.Yaw, X = x, Z = z, Yaw = yaw, SX = 0, SZ = 0, Side = 0, Angle = 0, Dir = 0, Sweep = 0, Spots = {},
	}
	if kind == "Stomp" then
		act.Warn = S.Warn[mad]
		act.Over = now + act.Warn + S.Stuck + S.Free
		act.Side = if run.N % 4 == 1 then 1 else -1 -- um pé de cada vez
		local side = act.Side * S.Foot[1]
		local tx, tz = ahead(x, z, yaw, side, S.Foot[2] + 4)
		if who then
			tx, tz = who.X, who.Z
		end
		-- vai até onde o pé cai em cima da pessoa, com um passo que ele consegue dar, sem sair do meio
		local fx, fz = ahead(0, 0, yaw, side, S.Foot[2])
		local gx, gz = tx - fx - x, tz - fz - z
		local step = math.sqrt(gx * gx + gz * gz)
		local k = if step > S.Step then S.Step / step else 1
		local nx, nz = x + gx * k, z + gz * k
		local out = far(nx, nz, X0, Z0)
		if out > S.Roam then
			nx, nz = X0 + (nx - X0) * S.Roam / out, Z0 + (nz - Z0) * S.Roam / out
		end
		act.X, act.Z = nx, nz
		act.SX, act.SZ = nx + fx, nz + fz
	elseif kind == "Donut" then
		act.Warn = D.Warn[mad]
		act.Spots = spots(x, z, act.Warn, people, roll)
		act.Over = now + act.Warn + D.Next * (#act.Spots - 1) + D.Roll + 0.3
	else
		act.Warn, act.Sweep = B.Warn[mad], B.Sweep[mad]
		act.Dir = if roll() < 0.5 then 1 else -1
		act.Angle = yaw - act.Dir * math.rad(B.Arc) / 2
		act.Over = now + act.Warn + act.Sweep + 0.3
	end
	run.Act = act
end

function RoboRules.Tick(run: Run, now: number, people: { Person }, roll: () -> number): string?
	local age = now - run.Since
	if run.Phase == "enter" then
		if age >= C.Enter then
			enter(run, "fight", now)
			run.Rest = now + C.First
			return "fight"
		end
	elseif run.Phase == "fight" then
		local act = run.Act
		if act then
			if now >= act.Over then
				run.X, run.Z, run.Yaw = act.X, act.Z, act.Yaw
				run.Act = nil
				run.Rest = math.max(now, act.Over + C.Rest[RoboRules.Mad(run.Life) + 1])
				if act.Kind == "Donut" then
					for i, spot in act.Spots do -- as que pararam ficam no chão para quem quiser
						local x, z = RoboRules.Donut(spot, math.huge)
						table.insert(run.Lying, { Id = run.N * 10 + i, X = x, Z = z, Till = act.Over + D.Lie })
					end
				end
				return "rest"
			end
		elseif age >= C.Long then
			enter(run, "leave", now)
			return "leave"
		elseif now >= run.Rest then
			begin(run, now, people, roll)
			return "act"
		end
	elseif age >= (if run.Phase == "down" then C.Down else C.Leave) then
		return "gone"
	end
	return nil
end

-- onde o pé cai, com ele já no lugar
function RoboRules.Foot(act: Act): (number, number)
	return ahead(act.X, act.Z, act.Yaw, act.Side * S.Foot[1], S.Foot[2])
end

-- o ângulo do facho (nil = apagado, ou ainda só avisando)
function RoboRules.Beam(act: Act, now: number): number?
	local t = now - act.At - act.Warn
	if act.Kind ~= "Siren" or t < 0 or t > act.Sweep then
		return nil
	end
	return act.Angle + act.Dir * math.rad(B.Arc) * t / act.Sweep
end

-- a rosquinha aos `seconds` do golpe: x, z e se ainda rola (nil = no ar)
function RoboRules.Donut(spot: Spot, seconds: number): (number?, number?, boolean)
	local t = seconds - spot.At
	if t < 0 then
		return nil, nil, false
	end
	local k = 1 - (1 - math.min(t / D.Roll, 1)) ^ 2 -- sai depressa e vai parando
	return spot.X + spot.DX * spot.Long * k, spot.Z + spot.DZ * spot.Long * k, t < D.Roll
end

local function caught(act: Act, before: number, now: number, who: Person): (string?, number, number)
	if act.Kind == "Stomp" then
		local land = act.At + act.Warn
		if before < land and now >= land and far(who.X, who.Z, act.SX, act.SZ) <= S.Radius - C.Grace then
			return "Stomp", act.SX, act.SZ
		end
	elseif act.Kind == "Donut" then
		for _, spot in act.Spots do
			local land = act.At + spot.At
			if before < land and now >= land and far(who.X, who.Z, spot.X, spot.Z) <= D.Radius - C.Grace then
				return "Donut", spot.X, spot.Z
			end
			local x, z, rolling = RoboRules.Donut(spot, now - act.At)
			if x and z and rolling and now >= land + 0.15 and who.Y < D.High and far(who.X, who.Z, x, z) <= D.Touch then
				return "Donut", x, z
			end
		end
	elseif act.Kind == "Siren" and who.Y < B.High then
		local from, to = RoboRules.Beam(act, math.max(before, act.At + act.Warn)), RoboRules.Beam(act, math.min(now, act.At + act.Warn + act.Sweep))
		if from and to and far(who.X, who.Z, act.X, act.Z) > B.Near then
			-- quanto o facho já passou da pessoa, no sentido em que ele gira, no passo de agora
			local mine = facing(act.X, act.Z, who.X, who.Z)
			local half = math.rad(B.Half)
			local a, b = turn(from, mine) * act.Dir, turn(to, mine) * act.Dir
			if a >= -half and b <= half and a < math.pi / 2 then
				return "Siren", act.X, act.Z
			end
		end
	end
	return nil, 0, 0
end

function RoboRules.Catch(run: Run, before: number, now: number, people: { Person }): { { Id: number, What: string, X: number, Z: number } }
	local list = {}
	local act = run.Act
	if run.Phase ~= "fight" or not act then
		return list
	end
	for _, who in people do
		if now >= (run.Free[who.Id] or 0) and RoboRules.Inside(who.X, who.Z) then
			local what, x, z = caught(act, before, now, who)
			if what then
				run.Free[who.Id] = now + C.Caught[what] + C.Calm
				table.insert(list, { Id = who.Id, What = what, X = x, Z = z })
			end
		end
	end
	return list
end

function RoboRules.Eat(run: Run, now: number, x: number, z: number): number?
	for i = #run.Lying, 1, -1 do
		local one = run.Lying[i]
		if now > one.Till then
			table.remove(run.Lying, i)
		elseif far(x, z, one.X, one.Z) <= D.Eat then
			table.remove(run.Lying, i)
			return one.Id
		end
	end
	return nil
end

---------------------------------------------------------------------
-- O golpe num texto só
---------------------------------------------------------------------

local NUMBERS = { "At", "Warn", "Over", "FromX", "FromZ", "FromYaw", "X", "Z", "Yaw", "SX", "SZ", "Side", "Angle", "Dir", "Sweep" }
local OF_SPOT = { "X", "Z", "DX", "DZ", "Long", "At" }

function RoboRules.Pack(act: Act): string
	local out = { act.Kind }
	for _, key in NUMBERS do
		table.insert(out, string.format("%.3f", (act :: any)[key]))
	end
	for _, spot in act.Spots do
		for _, key in OF_SPOT do
			table.insert(out, string.format("%.3f", (spot :: any)[key]))
		end
	end
	return table.concat(out, ";")
end

function RoboRules.Unpack(text: any): Act?
	if type(text) ~= "string" then
		return nil
	end
	local list = string.split(text, ";")
	if #list < 1 + #NUMBERS or not table.find(C.Order, list[1]) then
		return nil
	end
	local act: any = { Kind = list[1], Spots = {} }
	for i, key in NUMBERS do
		act[key] = number(tonumber(list[1 + i]), 0)
	end
	for at = 2 + #NUMBERS, #list - #OF_SPOT + 1, #OF_SPOT do
		local spot: any = {}
		for i, key in OF_SPOT do
			spot[key] = number(tonumber(list[at + i - 1]), 0)
		end
		table.insert(act.Spots, spot)
	end
	return act
end

---------------------------------------------------------------------
-- A pancada
---------------------------------------------------------------------

function RoboRules.Open(run: Run, now: number): boolean
	local act = run.Act
	if run.Phase ~= "fight" or not act or act.Kind ~= "Stomp" then
		return false
	end
	local t = now - act.At - act.Warn
	return t >= S.Open and t < S.Stuck
end

function RoboRules.Behind(x: number, z: number, yaw: number, px: number, pz: number): boolean
	return math.abs(turn(yaw + math.pi, facing(x, z, px, pz))) <= math.rad(S.Back)
end

-- o ponto a `reach` studs nas costas dele
function RoboRules.Back(x: number, z: number, yaw: number, reach: number): (number, number)
	return ahead(x, z, yaw, 0, -reach)
end

-- o ritmo de uma arma batendo sem parar: segundos por pancada e dano por segundo (como no carro-forte)
local function pace(weapon: string): (number, number)
	local def = (Config.Weapons :: any)[weapon]
	local seconds = def.Cooldown + (if def.Magazine then def.Reload / def.Magazine else 0)
	return seconds, def.Damage / seconds
end

-- quanto da pancada conta: quem troca de arma para bater com uma enquanto a outra descansa não bate mais rápido por isso. last = a pancada de antes dele, com qualquer
-- arma; a primeira vale até um segundo de briga (a arma lenta não começa ganhando)
local function share(weapon: string, last: number?, now: number): number
	local wait = (Config.Weapons :: any)[weapon].Cooldown
	return math.min(1, if last then (now - last) / (wait * Config.Combat.CooldownSlack) else 1 / wait)
end

-- part = quanto da espera a arma desta pessoa tem (Formulas.StarWait): a que bate mais vezes por segundo vale menos em cada pancada
function RoboRules.Strike(run: Run, id: number, weapon: string, damage: number, now: number, px: number, pz: number, part: number?): (boolean, boolean, boolean)
	if run.Phase ~= "fight" or run.Life <= 0 or not (damage > 0) then
		return false, false, false
	end
	local x, z, yaw = RoboRules.Place(run, now)
	local good = RoboRules.Open(run, now) and RoboRules.Behind(x, z, yaw, px, pz)
	local times = if good then S.Times else 1
	local seconds, rate = pace(weapon)
	local worth = share(weapon, if run.Hits[id] then run.Hits[id].Last else nil, now) * (part or 1)
	local mine = run.Hits[id] or { Seconds = 0, Count = 0, Last = now, Rate = rate }
	run.Hits[id] = mine
	mine.Seconds += seconds * times * worth
	mine.Count += 1
	mine.Last, mine.Rate = now, rate
	local people, together = 0, 0
	for _, hit in run.Hits do
		if now - hit.Last <= C.Fight.Active then
			people += 1
			together += hit.Rate
		end
	end
	local long = C.Fight.Base + (people - 1) * C.Fight.PerPlayer
	run.Life = math.max(0, run.Life - damage * times * worth / (together * long))
	if run.Life <= 0 then
		run.X, run.Z, run.Yaw, run.Act = x, z, yaw, nil
		enter(run, "down", now)
		return true, true, good
	end
	return true, false, good
end

function RoboRules.Top(run: Run): number?
	local best: number?, most, first = nil, 0, math.huge
	for id, hit in run.Hits do
		if hit.Seconds > most or (hit.Seconds == most and id < first) then
			best, most, first = id, hit.Seconds, id
		end
	end
	return best
end

function RoboRules.Settle(run: Run): { number }?
	if run.Paid then
		return nil
	end
	run.Paid = true
	local list = {}
	for id, hit in run.Hits do
		if hit.Seconds >= C.Prize.Part then
			table.insert(list, id)
		end
	end
	table.sort(list)
	return list
end

---------------------------------------------------------------------
-- O prêmio
---------------------------------------------------------------------

local CASH: { number } = {} -- o caixa da loja grande de cada zona
for _, shop in Config.Shops do
	if shop.Enabled then
		CASH[shop.Zone] = math.max(CASH[shop.Zone] or 0, shop.Money)
	end
end

function RoboRules.Parts(save: any): number
	return math.clamp(math.floor(number(type(save) == "table" and save.Parts or nil, 0)), 0, #C.Parts)
end

function RoboRules.Prize(save: any, day: number, won: boolean, income: number, zone: number): { Money: number, Part: number?, Left: number, First: boolean, Won: boolean }
	local P = C.Prize
	local parts = RoboRules.Parts(save)
	local first = type(save) ~= "table" or save.Day ~= day
	local minutes = if first then P.First else P.Again
	local cash = (CASH[zone] or CASH[1]) * minutes / P.First * LevelRules.Income(number(income, 0)) -- o piso e o teto são em preço de loja: crescem com a base
	local money = math.clamp(minutes * 60 * math.max(0, number(income, 0)), P.Floor * cash, P.Most * cash) * (if won then 1 else P.Lost)
	local part = if won and first and parts < #C.Parts then parts + 1 else nil
	return { Money = math.floor(money + 0.5), Part = part, Left = #C.Parts - (part or parts), First = first, Won = won }
end

-- guarda a vitória do dia: a peça sai uma vez só por sábado (perder não gasta o dia)
function RoboRules.Keep(save: any, day: number, prize: any)
	if not prize.Won or not prize.First then
		return
	end
	save.Day = day
	save.Parts = prize.Part or RoboRules.Parts(save)
end

return RoboRules
