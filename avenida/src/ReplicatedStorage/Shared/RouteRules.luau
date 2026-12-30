--[[
	RouteRules (ModuleScript em ReplicatedStorage > Shared)
	O caminho a pé de um ponto a outro do mapa, em pontos no chão ({ X, Z }), sem serviços do Roblox (testado no Lune). O mapa é uma avenida
	reta (ao longo do X) com uma praça redonda na ponta e as bases em volta dela: por isso o caminho sai da loja pela porta, segue a
	calçada, contorna o chafariz e entra na base pela frente. É só um desenho para guiar: ninguém é teleportado nem empurrado.
	  RouteRules.Doors()                - a porta de cada loja e golpe grande, na calçada
	  RouteRules.AllDoors()             - as mesmas e as das lojinhas (com o Reach delas: o prédio é mais estreito)
	  RouteRules.Path(de, para, portas) - os pontos, com as duas pontas
	  RouteRules.Length(caminho)        - o comprimento em studs
	  RouteRules.At(caminho, d)         - o ponto a d studs do começo e a direção ali (x, z, dx, dz), ou nil depois do fim
	  RouteRules.Look(caminho, d)       - para que lado ele vai, visto do começo: a direção (x, z) do ponto a d studs, ou do fim; nil = já chegou
	  RouteRules.Meters(studs)          - a distância para mostrar (nunca 0)
	  RouteRules.Needle(lx, lz, dx, dz) - quantos graus girar a agulha: 0 = para onde a câmera olha, 90 = à direita
	  RouteRules.Goal(x)                - o alvo de agora: x = { Tutorial, Carrying, Mark }; "Base" com o malote na mão
]]
local Config = require(script.Parent.Config)
local HeistBook = require(script.Parent.HeistBook)

export type Point = { X: number, Z: number }
export type Door = { X: number, Z: number, Reach: number?, Gate: HeistBook.Place? } -- Gate: a porta de um prédio de canto (o Banco Cofrão)

local RouteRules = {}

local C = Config.Route
local FAR = C.Base

local function point(x: number, z: number): Point
	return { X = x, Z = z }
end

local function onRing(degrees: number, radius: number?): Point
	local a, r = math.rad(degrees), radius or C.Ring
	return point(r * math.cos(a), r * math.sin(a))
end

local function between(a: Point, b: Point): number
	return math.sqrt((a.X - b.X) ^ 2 + (a.Z - b.Z) ^ 2)
end

local function doorsOf(heists: { HeistBook.Heist }): { Door }
	local doors = {}
	for _, heist in heists do
		table.insert(doors, { X = heist.At.X, Z = math.sign(heist.At.Z) * C.Lane, Reach = if heist.Small then Config.SmallShop.DoorReach else nil, Gate = if heist.At.Out then heist.At else nil })
	end
	return doors
end

function RouteRules.Doors(): { Door }
	return doorsOf(HeistBook.List())
end

function RouteRules.AllDoors(): { Door }
	return doorsOf(HeistBook.All())
end

-- dentro de um prédio de canto? (atrás da porta dele, entre as paredes)
local function within(gate: HeistBook.Place, p: Point): boolean
	local out = gate.Out :: { X: number, Z: number }
	local x, z = p.X - gate.X, p.Z - gate.Z
	local deep, side = -(x * out.X + z * out.Z), math.abs(x * out.Z - z * out.X)
	return deep > 1 and deep <= (gate.Depth or 0) and side <= (gate.Half or 0)
end

-- de um ponto até o caminho principal: na avenida, a calçada em frente à porta; na praça, a volta do chafariz
local function leave(p: Point, doors: { Door }): ({ Point }, number?)
	if p.X > C.AvenueX then
		if math.abs(p.Z) <= C.Inside then
			return {}, nil
		end
		for _, door in doors do
			if door.Gate and within(door.Gate, p) then
				return { point(door.Gate.X, door.Gate.Z), point(door.X, door.Z) }, nil
			end
		end
		local way, near = point(p.X, math.sign(p.Z) * C.Lane), C.DoorReach
		for _, door in doors do
			local off = math.abs(door.X - p.X)
			if door.Z * p.Z > 0 and off < near and off <= (door.Reach or C.DoorReach) then
				way, near = point(door.X, door.Z), off
			end
		end
		return { way }, nil
	end
	local angle = math.deg(math.atan2(p.Z, p.X)) % 360
	if math.sqrt(p.X ^ 2 + p.Z ^ 2) > FAR then
		local bestAngle, off = angle, 361
		for _, plot in Config.Map.PlotAngles do
			local d = math.abs((plot - angle + 180) % 360 - 180)
			if d < off then
				bestAngle, off = plot, d
			end
		end
		angle = bestAngle
	end
	return { onRing(angle) }, angle
end

function RouteRules.Path(from: Point, to: Point, doors: { Door }): { Point }
	local start, finish = point(from.X, from.Z), point(to.X, to.Z)
	local sameSide = if from.X > C.AvenueX and to.X > C.AvenueX then from.Z * to.Z > 0 else from.X <= C.AvenueX and to.X <= C.AvenueX
	if between(start, finish) < C.Direct and sameSide then
		return { start, finish }
	end
	local out, a = leave(start, doors)
	local into, b = leave(finish, doors)
	local path = { start }
	local function add(p: Point)
		if between(path[#path], p) > 1 then
			table.insert(path, p)
		end
	end
	for _, p in out do
		add(p)
	end
	if a or b then
		-- a volta na praça: do ângulo de um até o do outro (a avenida sai no ângulo 0), pelo lado mais curto
		local first, last = a or 0, b or 0
		local turn = (last - first + 180) % 360 - 180
		if not a then
			add(point(C.AvenueX, 0))
		end
		local steps = math.max(1, math.ceil(math.abs(turn) / C.RingStep))
		-- os dois do lado de fora, quase vizinhos: gap = o quanto o mais perto dos dois está longe do meio da praça
		local gap = if a and b and math.abs(turn) <= C.NearTurn then math.min(between(start, onRing(0, 0)), between(finish, onRing(0, 0))) else 0
		-- de uma base para a vizinha: pela frente delas, sem ir até a praça; de uma base ao Ferro-Velho: por fora da praça, sem ir até o chafariz
		local radius = if gap > FAR then C.FrontRing elseif gap > C.Edge then C.Edge else C.Ring
		if radius ~= C.Ring then
			table.remove(path)
			table.clear(into)
		end
		for i = 0, steps do
			add(onRing(first + turn * i / steps, radius))
		end
		if not b then
			add(point(C.AvenueX, 0))
		end
	end
	for i = #into, 1, -1 do
		add(into[i])
	end
	if between(path[#path], finish) <= 1 and #path > 1 then
		table.remove(path)
	end
	table.insert(path, finish)
	return path
end

function RouteRules.Length(path: { Point }): number
	local total = 0
	for i = 2, #path do
		total += between(path[i - 1], path[i])
	end
	return total
end

function RouteRules.At(path: { Point }, d: number): (number?, number?, number?, number?)
	for i = 2, #path do
		local a, b = path[i - 1], path[i]
		local leg = between(a, b)
		if d <= leg and leg > 0 then
			local ux, uz = (b.X - a.X) / leg, (b.Z - a.Z) / leg
			return a.X + ux * d, a.Z + uz * d, ux, uz
		end
		d -= leg
	end
	return nil, nil, nil, nil
end

function RouteRules.Look(path: { Point }, d: number): (number?, number?)
	local from, last = path[1], path[#path]
	local x, z = RouteRules.At(path, d)
	local dx, dz = (x or last.X) - from.X, (z or last.Z) - from.Z
	local far = math.sqrt(dx * dx + dz * dz)
	if RouteRules.Length(path) < C.Eye.Least or far <= 0 then
		return nil, nil
	end
	return dx / far, dz / far
end

function RouteRules.Meters(studs: number): number
	return math.max(1, math.floor(studs * C.Meters + 0.5))
end

function RouteRules.Needle(lookX: number, lookZ: number, dx: number, dz: number): number
	return math.deg(math.atan2(lookX * dz - lookZ * dx, lookX * dx + lookZ * dz))
end

function RouteRules.Goal(x: { [string]: any }): string?
	local step = tonumber(x.Tutorial)
	if not step or step <= Config.Tutorial.Steps then
		return nil -- antes do primeiro State, ou com as setas do tutorial na tela
	end
	if (tonumber(x.Carrying) or 0) > 0 then
		return "Base"
	end
	return x.Mark
end

return RouteRules
