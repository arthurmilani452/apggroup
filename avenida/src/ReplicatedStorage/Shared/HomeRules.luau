--[[
	HomeRules (ModuleScript em ReplicatedStorage > Shared): as contas da CASA POR DENTRO (o servidor é o Game/Home; os números, Config.Home).
	Puro: sem serviços do Roblox. As posições são x, y, z no frame do salão (Shared/HomeLayout): a origem no meio da porta, no piso, a sala para -Z.
	  HomeRules.Where(x, y, z)      "in" (na sala), "door" (dentro do vão da porta: vai sair) ou "out"
	  HomeRules.CanEnter(s)         o pedido de entrar vale? (e a chave do aviso, quando há o que dizer)
	  HomeRules.CanLeave(s)
	  HomeRules.WalkTime(first)     quanto o servidor espera antes de levar (a porta abrindo na tela)
	  HomeRules.Side(n)             a n-ésima pessoa a chegar: quantos studs para o lado
	  HomeRules.Level(house)        nível da casa no save -> o cenário (1 a HomeLayout.Levels)
	  HomeRules.Vault()             o cofre grande: { tamanho }, { centro }
	  HomeRules.Solids(level)       as caixas que seguram o corpo: { Name, Size, At, Yaw?, Wedge? }
	  HomeRules.InFurniture(level, x, y, z)  o meio do corpo está dentro de um móvel grande daquele nível?
	  HomeRules.Machine(bodies)     as caixas do corpo da máquina de dinheiro (Config.PlotLook.Mint) no salão: { x0, x1, y0, y1, z0, z1 }
	  HomeRules.InMachine(bodies, x, y, z)  o meio do corpo está dentro da máquina?
	  HomeRules.MachineFront(z)     { x, z } no caminho do meio, na frente dela: para onde vai quem estava no lugar dela
	  HomeRules.InHouse(level, x, y, z)  dentro da casinha da rua? (x, y, z no frame dela, Shared/HouseLayout: a porta em z = 0, a casa para -Z)
]]
local Shared = script.Parent
local Config = require(Shared.Config)
local HomeLayout = require(Shared.HomeLayout)

local HomeRules = {}

local C = Config.Home
local ROOM = HomeLayout.Room
local WALL = 2 -- espessura das caixas das paredes, do piso e do teto (studs)

export type Box = { Name: string, Size: { number }, At: { number }, Yaw: number?, Wedge: boolean? }

function HomeRules.InRoom(x: number, y: number, z: number): boolean
	local side, tall = C.Margin[1], C.Margin[2]
	return x >= ROOM.X0 - side and x <= ROOM.X1 + side and z >= ROOM.Z0 - side and z <= ROOM.Z1 + side and y >= -tall and y <= ROOM.H + tall
end

function HomeRules.Where(x: number, y: number, z: number): string
	if not HomeRules.InRoom(x, y, z) then
		return "out"
	end
	local door = HomeLayout.Door
	if math.abs(x) <= door.W / 2 and z >= ROOM.Z1 - HomeLayout.Leave and y <= door.H then
		return "door"
	end
	return "in"
end

-- s = { Owner (é o dono?), Free (a porta vale para os de fora?), Ready (vivo, em pé e solto), Busy (já dentro, entrando ou saindo),
--       Since (s desde a última passagem), Far (studs até a porta da rua) }
function HomeRules.CanEnter(s: { [string]: any }): (boolean, string?)
	if not s.Ready or s.Busy or s.Since < C.EnterEvery or s.Far > C.Prompt + C.Slack then
		return false, nil
	end
	if not s.Owner and not s.Free then
		return false, "DOOR_LOCKED"
	end
	return true, nil
end

function HomeRules.CanLeave(s: { [string]: any }): boolean
	return s.Ready == true and not s.Busy and s.Since >= C.EnterEvery
end

function HomeRules.WalkTime(first: boolean?): number
	return if first then C.WalkFirst else C.WalkTime
end

function HomeRules.Side(n: number): number
	return ({ 0, -C.Side, C.Side })[(n - 1) % 3 + 1]
end

function HomeRules.Level(house: any): number
	return math.clamp(math.floor(tonumber(house) or 1), 1, HomeLayout.Levels)
end

function HomeRules.Vault(): ({ number }, { number })
	local vault, scale = Config.PlotLook.Vault, HomeLayout.Vault.Scale
	local size = { vault.Size[1] * scale, vault.Size[2] * scale, vault.Size[3] * scale }
	return size, { HomeLayout.Vault.X, HomeLayout.Stage.Top + vault.Feet * scale + size[2] / 2, HomeLayout.Vault.Z }
end

-- os móveis grandes do cenário daquele nível (HomeLayout.Solids, se houver): { x0, x1, y0, y1, z0, z1 }
local function furniture(level: number): { { number } }
	local all: any = (HomeLayout :: any).Solids
	return if all then all[level] or {} else {}
end

function HomeRules.Solids(level: number): { Box }
	local list: { Box } = {}
	local function box(name: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number)
		table.insert(list, { Name = name, Size = { x1 - x0, y1 - y0, z1 - z0 }, At = { (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 } })
	end
	local x0, x1, z0, z1, h = ROOM.X0, ROOM.X1, ROOM.Z0, ROOM.Z1, ROOM.H
	box("Floor", x0 - WALL, x1 + WALL, -WALL, 0, z0 - WALL, z1 + WALL)
	box("Ceiling", x0 - WALL, x1 + WALL, h, h + WALL, z0 - WALL, z1 + WALL)
	box("WallL", x0 - WALL, x0, 0, h, z0 - WALL, z1 + WALL)
	box("WallR", x1, x1 + WALL, 0, h, z0 - WALL, z1 + WALL)
	box("WallBack", x0, x1, 0, h, z0 - WALL, z0)
	box("WallFront", x0, x1, 0, h, z1, z1 + WALL) -- inteira: a porta também é fechada por dentro (quem encosta nela sai)
	-- o palco do cofre, com uma rampa na frente e uma de cada lado
	local s = HomeLayout.Stage
	box("Stage", s.X0, s.X1, 0, s.Top, s.Z0, s.Z1)
	local ramp = C.Ramp
	local function slope(x: number, z: number, wide: number, yaw: number)
		table.insert(list, { Name = "Ramp", Size = { wide, s.Top, ramp }, At = { x, s.Top / 2, z }, Yaw = yaw, Wedge = true })
	end
	slope((s.X0 + s.X1) / 2, s.Z1 + ramp / 2, s.X1 - s.X0, 180)
	slope(s.X0 - ramp / 2, (s.Z0 + s.Z1) / 2, s.Z1 - s.Z0, 90)
	slope(s.X1 + ramp / 2, (s.Z0 + s.Z1) / 2, s.Z1 - s.Z0, -90)
	-- a estante, encostada na parede da esquerda, e os três pedestais
	local shelf = HomeLayout.Shelf
	box("Shelf", x0, x0 + C.Shelf[3], 0, C.Shelf[2], shelf.Z - C.Shelf[1] / 2, shelf.Z + C.Shelf[1] / 2)
	local half = C.Hero[1] / 2
	for _, at in HomeLayout.Heroes.At do
		box("Hero", at[1] - half, at[1] + half, 0, C.Hero[2], at[2] - half, at[2] + half)
	end
	-- a bancada das malas: inteira até em cima, para ninguém subir no lugar do Zé Gazua
	local bench = HomeLayout.Malas
	local turn, deep = math.rad(bench.Yaw), bench.Size[3] / 2
	table.insert(list, {
		Name = "Bench", Size = bench.Size, Yaw = bench.Yaw,
		At = { bench.X + math.sin(turn) * deep, bench.Size[2] / 2, bench.Z + math.cos(turn) * deep },
	})
	for _, b in furniture(level) do
		box("Solid", b[1], b[2], b[3], b[4], b[5], b[6])
	end
	return list
end

function HomeRules.InFurniture(level: number, x: number, y: number, z: number): boolean
	local wide, tall = C.Body[1], C.Body[2]
	for _, b in furniture(level) do
		if x > b[1] - wide and x < b[2] + wide and z > b[5] - wide and z < b[6] + wide and y - tall < b[4] and y + tall > b[3] then
			return true
		end
	end
	return false
end

-- bodies = { X0, X1, Z0, Z1, Top } de cada caixa, no frame do modelo (o Bodies do visual dela)
function HomeRules.Machine(bodies: { { number } }): { { number } }
	local M = HomeLayout.Machine
	local turn = math.rad(M.Yaw)
	local cos, sin, k = math.cos(turn), math.sin(turn), M.Scale
	local list = {}
	for _, b in bodies do
		local x0, x1, z0, z1 = math.huge, -math.huge, math.huge, -math.huge
		for _, corner in { { b[1], b[3] }, { b[1], b[4] }, { b[2], b[3] }, { b[2], b[4] } } do
			local x, z = M.X + (corner[1] * cos + corner[2] * sin) * k, M.Z + (corner[2] * cos - corner[1] * sin) * k
			x0, x1, z0, z1 = math.min(x0, x), math.max(x1, x), math.min(z0, z), math.max(z1, z)
		end
		table.insert(list, { x0, x1, 0, b[5] * k, z0, z1 })
	end
	return list
end

function HomeRules.InMachine(bodies: { { number } }, x: number, y: number, z: number): boolean
	local slack = 0.2 -- encostado nela não conta: de lado, a colisão mesma empurra para fora
	for _, b in HomeRules.Machine(bodies) do
		if x > b[1] + slack and x < b[2] - slack and z > b[5] + slack and z < b[6] - slack and y - C.Body[2] < b[4] - slack then
			return true
		end
	end
	return false
end

function HomeRules.MachineFront(z: number): { number }
	return { 3, math.clamp(z, -30, -8) }
end

function HomeRules.InHouse(level: number, x: number, y: number, z: number): boolean
	local look = Config.PlotLook.House[HomeRules.Level(level)]
	local slack = 0.2 -- encostado na parede pelo lado de fora não conta
	return math.abs(x) < look.W / 2 - slack and z < -slack and z > -(look.D - slack) and y > 0 and y < look.H
end

return HomeRules
