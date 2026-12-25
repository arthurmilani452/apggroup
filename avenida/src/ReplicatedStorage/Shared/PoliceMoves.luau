--[[
	PoliceMoves (ModuleScript em ReplicatedStorage > Shared): as contas da perseguição com emoção: o bote, o cerco, a viatura e a turma.
	Puro (sem serviços do Roblox; testado no Lune: tests/policemoves_spec e a simulação tests/policefuga_spec). Os números são os de
	Config.Police (Dive, Cut, Car, Crew). O servidor decide (Game/Police e Game/PoliceCar); a tela só desenha (PoliceFX).

	O bote (Dive): o policial avisa por Warn s, ainda correndo, e se joga em linha reta para onde a pessoa ESTARIA se tivesse seguido em
	frente desde o aviso (Aim). Quem vira ou pula depois do "!" escapa; quem segue reto é pego.
	  PoliceMoves.Meet(ox, oz, tx, tz, vx, vz, speed)      -> s até quem sai de O a `speed` encontrar quem está em T andando a V (nil = nunca)
	  PoliceMoves.FlyTime(ox, oz, run, aim)                -> quanto duraria o voo de um bote avisado agora (nil = não alcança)
	  PoliceMoves.CanDive(now, since, ownRest, hisRest, fly) -> true = pode avisar agora
	  PoliceMoves.Launch(ox, oz, aim, now)                 -> dx, dz, s: a direção (unitária) e a duração do voo
	  PoliceMoves.Miss(ox, oz, dx, dz, tx, tz)             -> a distância da pessoa ao corpo esticado no ar
	  PoliceMoves.Truce(now, warned, fly)                  -> true = um se jogou nela agora: ninguém mais bate até ela se recompor
	  PoliceMoves.Landed(miss, up)                         -> "caught" | "almost" | nil (up = os pés dela acima dos dele, em studs)
	O cerco (Cut):
	  PoliceMoves.Lead(list, keep)                         -> o Id de quem persegue de perto, entre { Id, Dist } da mesma pessoa
	  PoliceMoves.Cut(ox, oz, t, speed, zone, side)        -> x, z, jeito ("direct" | "front" | "brace" | "side"): para onde o outro corre
	  PoliceMoves.Wait(x, z, zone)                         -> x, z: onde o segundo espera no alarme de uma loja
	A viatura (Car): Yaw em graus; a frente do carro é o +Z dele (yaw 90 = de frente para +X).
	  PoliceMoves.WantsCar(chased, rich)                   -> já é hora de chamar?
	  PoliceMoves.CarSpots(park, t, zone)                  -> os lugares de atravessar, do melhor para o pior: { { X, Z, Yaw } }
	  PoliceMoves.CarPlan(park, spot)                      -> a viagem inteira (plan)
	  PoliceMoves.CarAt(plan, t)                           -> x, z, yaw, fase ("go" | "stay" | "back" | "home"), aceleração (-1 a 1)
	A turma:
	  PoliceMoves.Crew(zone, n)                            -> o jeito do policial n da zona

	aim = t = { X, Z, VX, VZ, At? } (a pessoa: lugar e velocidade no chão, e quando foi medido)
]]

local Config = require(script.Parent.Config)

local PoliceMoves = {}

local P = Config.Police
local D, C, V = P.Dive, P.Cut, P.Car
local MAP = Config.Map

export type Aim = { X: number, Z: number, VX: number, VZ: number, At: number? }
export type Spot = { X: number, Z: number, Yaw: number }
export type Plan = {
	Park: Spot,
	Spot: Spot,
	Dir: number, -- para que lado da rua (+1 = +X) ela sai
	Lane: number, -- a faixa (z) da reta
	Speed: number, -- a velocidade de verdade na reta
	Arrive: number, -- parou atravessada (s)
	Leave: number, -- começa a voltar
	Home: number, -- já está na vaga
}

local function len(x: number, z: number): number
	return math.sqrt(x * x + z * z)
end

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

---------------------------------------------------------------------
-- O bote
---------------------------------------------------------------------

function PoliceMoves.Meet(ox: number, oz: number, tx: number, tz: number, vx: number, vz: number, speed: number): number?
	local rx, rz = tx - ox, tz - oz
	local a = vx * vx + vz * vz - speed * speed
	local b = 2 * (rx * vx + rz * vz)
	local c = rx * rx + rz * rz
	if c < 1e-9 then
		return 0
	end
	if math.abs(a) < 1e-6 then -- a mesma velocidade: só encontra quem vem na direção dele
		return if b < -1e-9 then -c / b else nil
	end
	local root = b * b - 4 * a * c
	if root < 0 then
		return nil
	end
	root = math.sqrt(root)
	local t1, t2 = (-b - root) / (2 * a), (-b + root) / (2 * a)
	local low, high = math.min(t1, t2), math.max(t1, t2)
	return if low > 0 then low elseif high > 0 then high else nil
end

-- onde a pessoa estaria em `dt` s se seguisse em frente
local function ahead(aim: Aim, dt: number): (number, number)
	return aim.X + aim.VX * dt, aim.Z + aim.VZ * dt
end

function PoliceMoves.FlyTime(ox: number, oz: number, run: number, aim: Aim): number?
	-- no aviso ele continua correndo atrás dela (o caminho até onde ela vai estar)
	local tx, tz = ahead(aim, D.Warn)
	local dx, dz = tx - ox, tz - oz
	local d = math.max(len(dx, dz), 1e-6)
	local go = math.min(run * D.Warn, d)
	return PoliceMoves.Meet(ox + dx / d * go, oz + dz / d * go, tx, tz, aim.VX, aim.VZ, D.Speed)
end

function PoliceMoves.CanDive(now: number, since: number, ownRest: number, hisRest: number, fly: number?): boolean
	return fly ~= nil and fly >= D.Fly[1] and fly <= D.Fly[2] and now - since >= D.Start and now >= ownRest and now >= hisRest
end

-- um golpe por vez: do momento em que ele sai do chão até Clear s depois de cair, o cassetete dos outros espera. Com todo mundo mais rápido, quem
-- desviava do bote de um era alcançado pelo outro no mesmo segundo, e desviar não valia a pena
function PoliceMoves.Truce(now: number, warned: number?, fly: number?): boolean
	return warned ~= nil and fly ~= nil and now >= warned + D.Warn and now < warned + D.Warn + fly + D.Clear
end

function PoliceMoves.Launch(ox: number, oz: number, aim: Aim, now: number): (number, number, number)
	local tx, tz = ahead(aim, now - (aim.At or now))
	local fly = PoliceMoves.Meet(ox, oz, tx, tz, aim.VX, aim.VZ, D.Speed) or D.Fly[2]
	fly = math.clamp(fly, D.Fly[1] * 0.5, D.Fly[2] + 0.1)
	local gx, gz = tx + aim.VX * fly - ox, tz + aim.VZ * fly - oz
	local d = len(gx, gz)
	if d < 1e-6 then
		return 0, -1, fly + D.Extra
	end
	return gx / d, gz / d, fly + D.Extra
end

function PoliceMoves.Miss(ox: number, oz: number, dx: number, dz: number, tx: number, tz: number): number
	local rx, rz = tx - ox, tz - oz
	local along = math.clamp(rx * dx + rz * dz, -D.Back, D.Front)
	return len(rx - dx * along, rz - dz * along)
end

function PoliceMoves.Landed(miss: number, up: number): string?
	if miss <= D.Reach then
		return if up < D.Jump then "caught" else "almost" -- pulou por cima
	end
	return if miss <= D.Almost then "almost" else nil
end

---------------------------------------------------------------------
-- O cerco
---------------------------------------------------------------------

-- quem fica com a perseguição de perto: o mais perto, mas quem já estava com ela só perde para alguém bem mais perto (4 studs)
function PoliceMoves.Lead(list: { { Id: string, Dist: number } }, keep: string?): string?
	local best: string? = nil
	local bestD = math.huge
	for _, o in list do
		local d = o.Dist - (if o.Id == keep then 4 else 0)
		if d < bestD or (d == bestD and best ~= nil and o.Id < best) then
			best, bestD = o.Id, d
		end
	end
	return best
end

local function inZone(x: number, zone: number): number
	local x0 = MAP.AvenueStartX + MAP.ZoneLength * (zone - 1)
	return math.clamp(x, x0 + 2, x0 + MAP.ZoneLength - 2)
end

local function onStreet(z: number): number
	return math.clamp(z, -C.Street, C.Street)
end

function PoliceMoves.Cut(ox: number, oz: number, t: Aim, speed: number, zone: number, side: number): (number, number, string)
	local rx, rz = ox - t.X, oz - t.Z
	local dist = len(rx, rz)
	local pace = len(t.VX, t.VZ)
	if pace < C.Slow or math.abs(t.Z) > C.Street + 3 then
		return t.X, t.Z, "direct" -- ela não está indo a lugar nenhum, ou saiu da rua
	end
	local dx, dz = t.VX / pace, t.VZ / pace
	local along = rx * dx + rz * dz
	if along > 0 and dist <= C.Brace then
		return ox, oz, "brace" -- ela vem vindo: para no caminho, de braços abertos
	elseif dist <= C.Direct and along > -C.Beside then
		return t.X, t.Z, "direct" -- passou raspando: vai nela
	elseif along > 0 then
		-- ele está na frente dela: vai para onde ela vai passar, um pouco adiante
		local meet = math.min(PoliceMoves.Meet(ox, oz, t.X, t.Z, t.VX, t.VZ, speed) or C.Lead, C.Lead)
		local x, z = ahead(t, meet)
		return inZone(x + dx * C.Ahead, zone), onStreet(z + dz * C.Ahead), "front"
	end
	-- ficou para trás: corre ao lado dela, do lado em que já está (sem lado, o do número dele), fechando a rua
	local cross = rx * -dz + rz * dx
	local s = if math.abs(cross) > 1 then math.sign(cross) else side
	return inZone(t.X + t.VX * 0.6 + -dz * s * C.Side, zone), onStreet(t.Z + t.VZ * 0.6 + dx * s * C.Side), "side"
end

function PoliceMoves.Wait(x: number, z: number, zone: number): (number, number)
	return inZone(x - C.Wait, zone), math.clamp(z * 0.35, -V.Lane, V.Lane)
end

---------------------------------------------------------------------
-- A viatura
---------------------------------------------------------------------

function PoliceMoves.WantsCar(chased: number, rich: boolean): boolean
	return chased >= (if rich then V.Rich else V.After)
end

local function wrap(a: number): number
	return (a + 180) % 360 - 180
end

-- a duração de ir de x0 a x1 e a velocidade na reta (menor num caminho curto)
local function trip(x0: number, x1: number): (number, number)
	local s = math.abs(x1 - x0)
	local ramp = (V.Out + V.In) / 2
	local speed = math.min(V.Speed, s / ramp)
	return (if speed > 1e-6 then s / speed else 0) + ramp, speed
end

-- os lugares na frente da pessoa em que a viatura chega antes dela com Gap studs de sobra, na zona; do mais perto para o mais longe
function PoliceMoves.CarSpots(park: Spot, t: Aim, zone: number): { Spot }
	local x0 = MAP.AvenueStartX + MAP.ZoneLength * (zone - 1)
	local low, high = x0 + V.Edge, x0 + MAP.ZoneLength - V.Edge
	-- quem está quase parado vai, cedo ou tarde, para casa: a praça fica do lado do -X
	local dir = if math.abs(t.VX) >= C.Slow then math.sign(t.VX) else -1
	local list = {}
	local z = math.clamp(t.Z, -V.Mid, V.Mid)
	for off = V.Ahead[1], V.Ahead[2], 6 do
		local x = t.X + dir * off
		if x >= low and x <= high then
			local arrive = trip(park.X, x)
			local left = off - math.abs(t.VX) * arrive
			if left >= V.Gap then
				for _, side in { z, -z, 0 } do
					-- de frente para o lado mais longo da rua: quem vem vê a porta escrita POLÍCIA
					table.insert(list, { X = x, Z = side, Yaw = if side > 0 then 180 else 0 })
				end
			end
		end
	end
	return list
end

function PoliceMoves.CarPlan(park: Spot, spot: Spot): Plan
	local dir = if spot.X >= park.X then 1 else -1
	local go, speed = trip(park.X, spot.X)
	return {
		Park = park,
		Spot = spot,
		Dir = dir,
		Lane = if park.Z >= 0 then V.Lane else -V.Lane,
		Speed = speed,
		Arrive = go,
		Leave = go + V.Stay,
		Home = go * 2 + V.Stay,
	}
end

-- uma ida: de `a` a `b` em `total` s, saindo em Out s e chegando em In s (o yaw da reta é o de quem anda para `dir`)
local function leg(a: Spot, b: Spot, lane: number, speed: number, total: number, t: number): (number, number, number, number)
	local dir = if b.X >= a.X then 1 else -1
	t = math.clamp(t, 0, total)
	-- a distância: acelera em Out, segue reto e freia em In
	local s
	if t < V.Out then
		s = speed * t * t / (2 * V.Out)
	elseif t <= total - V.In then
		s = speed * (t - V.Out / 2)
	else
		local left = total - t
		s = math.abs(b.X - a.X) - speed * left * left / (2 * V.In)
	end
	local out, inn = smooth(t / V.Out), smooth((t - (total - V.In)) / V.In)
	local z = a.Z + (lane - a.Z) * out
	z += (b.Z - z) * inn
	local drive = 90 * dir
	local yaw = a.Yaw + wrap(drive - a.Yaw) * out
	yaw += wrap(b.Yaw - yaw) * inn
	local push = if t < V.Out then 1 - out elseif t > total - V.In then -math.sin(math.pi * math.clamp((t - (total - V.In)) / V.In, 0, 1)) else 0
	return a.X + dir * s, z, yaw, push
end

function PoliceMoves.CarAt(plan: Plan, t: number): (number, number, number, string, number)
	if t <= 0 or t >= plan.Home then
		return plan.Park.X, plan.Park.Z, plan.Park.Yaw, "home", 0
	elseif t < plan.Arrive then
		local x, z, yaw, push = leg(plan.Park, plan.Spot, plan.Lane, plan.Speed, plan.Arrive, t)
		return x, z, yaw, "go", push
	elseif t <= plan.Leave then
		return plan.Spot.X, plan.Spot.Z, plan.Spot.Yaw, "stay", 0
	end
	local x, z, yaw, push = leg(plan.Spot, plan.Park, plan.Lane, plan.Speed, plan.Arrive, t - plan.Leave)
	return x, z, yaw, "back", push
end

---------------------------------------------------------------------
-- A turma
---------------------------------------------------------------------

function PoliceMoves.Crew(zone: number, n: number): string
	local list = P.Crew[zone]
	return if list then list[(n - 1) % #list + 1] else "Novato"
end

return PoliceMoves
