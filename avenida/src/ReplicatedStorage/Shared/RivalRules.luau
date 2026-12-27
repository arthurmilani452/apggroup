--!strict
--[[
	RivalRules (ModuleScript em ReplicatedStorage > Shared): as contas dos ladrões rivais (Config.Rivals). Puro: só números, testado no Lune. O servidor (Game/Rivals)
	diz em que rota, em que ponto dela e a que velocidade cada um está; cada tela (Rivals) faz a mesma conta e desenha o corpo ali.
	  RivalRules.Read(texto)                  as trilhas do Map.Trilhas (builder/trilhas.py): { [nome] = { { x, y, z } } }
	  RivalRules.Route(livro, rota)           a rota pronta: rota = "loja:<casa dele>:<loja>", "bueiro:<casa dele>:rua" (por onde ele chega e vai embora) ou o que o Raid escreve; livro = { Lines, Plots, People }, com Plots[i] = { X, Y, Z, Rx, Rz, Bx, Bz } (o meio do terreno e os eixos dele: a direita e a frente) e
	                                          People[i] = quem mora ali -> { Points, S, Length, Street, Hop, High } (S = quanto andou até cada ponto; Street = onde ele
	                                          chega na rua; Hop = de onde até onde vai o salto e High = a altura dele)
	  RivalRules.Raid(casa dele, casa)        a rota de quem vai roubar uma casa: "casa:<casa dele>:<casa da pessoa>:<cercado>:<nível da casa>:<1 se tem trava>"; casa =
	                                          { Plot, Fence, Level?, Security? }
	  RivalRules.Arrival(casa dele)           a rota do bueiro da primeira quadra até o canto dele (o começo dela, S = 0, é o canto)
	  RivalRules.Hole(rota)                   o meio do buraco, na rota do bueiro: x, y, z
	  RivalRules.Say(perna) / Leg(texto)      a perna de agora escrita no atributo Leg, e lida de volta: { Key, S, T, V, Kind, Bag } ("rota|ponto|hora|velocidade|
	                                          jeito|saco"; saco = "", "loja" ou "casa"; o dono da casa vem na rota)
	  RivalRules.Act(jeito, tem saco?, antes)   o que a tela mostra: o clipe do corpo e o que toca por cima dele (os do RivalClips; nil = ele não aparece)
	  RivalRules.Plot(CFrame)                 o terreno para o livro, pelo CFrame das âncoras dele
	  RivalRules.Find(id)                     quem é, pelo Id ou pelo User
	  RivalRules.Corner(id)                   o canto dele (Corner, na ficha do corpo): o modelo, o lugar, os móveis que seguram e a saída
	  RivalRules.Stage() / Spot(quem)         o palco dele e o lugar em que descansa, no quadro do terreno: x, y, z, giro
	  RivalRules.At(rota, s)                  -> x, y, z, dx, dz (para onde a rota vai ali)
	  RivalRules.Where(rota, s, v, dt)        o ponto depois de dt segundos a v studs/s (v negativo = voltando), sem passar das pontas
	  RivalRules.Count(pessoas)               quantos rivais cabem com tanta gente
	  RivalRules.Flee(quem, dela?)            a velocidade dele com o saco; dela = a da pessoa mais perto (nil = ninguém por perto)
	  RivalRules.Trip(quem, tamanho)          a velocidade de quem vai (ou volta) sem saco: a dele, ou mais, para o caminho comprido não durar demais
	  RivalRules.Worth(quem, loja)            quanto vale o saco daquela loja
	  RivalRules.Weight(dano)                 quantas pancadas vale o golpe
	  RivalRules.Loot(cofre, renda)           quanto ele leva de uma casa (0 = não vale a pena)
	  RivalRules.Pry(segurança)               quantos segundos ele fica forçando a porta
	  RivalRules.Catches(chance, nível, sorte)  o cachorro ou o segurança daquele nível pega ele?
	  RivalRules.Shop(perto de x, zona, vez, última)  a loja que ele escolhe
]]

local Config = require(script.Parent.Config)
local ShopBook = require(script.Parent.ShopBook)

local C = Config.Rivals

local RivalRules = {}

export type Point = { number }
export type Plot = { X: number, Y: number, Z: number, Rx: number, Rz: number, Bx: number, Bz: number }
export type Book = { Lines: { [string]: { Point } }, Plots: { [number]: Plot }, People: { [number]: any } }
export type Route = { Points: { Point }, S: { number }, Length: number, Street: number, Hop: { number }?, High: number, Wide: { { number } } }

export type Leg = { Key: string, S: number, T: number, V: number, Kind: string, Bag: string }

function RivalRules.Say(leg: Leg): string
	return string.format("%s|%.2f|%.3f|%.2f|%s|%s", leg.Key, leg.S, leg.T, leg.V, leg.Kind, leg.Bag)
end

function RivalRules.Leg(text: any): Leg?
	local key, s, t, v, kind, bag = string.match(if type(text) == "string" then text else "", "^([%w:_]+)|([%d.]+)|([%d.]+)|(-?[%d.]+)|(%a+)|(%a*)$")
	if not key then
		return nil
	end
	return { Key = key, S = tonumber(s) or 0, T = tonumber(t) or 0, V = tonumber(v) or 0, Kind = kind, Bag = bag }
end

local ACTS: { [string]: { string } } = {
	rest = { "Rest" }, jog = { "Jog" }, sneak = { "Sneak" }, grab = { "Grab" }, haul = { "Haul" }, down = { "Fall" }, up = { "Up" }, angry = { "Angry" }, won = { "Laugh" },
	rise = { "Rise" }, come = { "Jog" }, gone = { "Jog" }, dive = { "Dive" }, -- sai do bueiro, vem para casa, vai embora e mergulha nele
	pry = { "Pry" }, scare = { "Run", "Scare" }, thrown = { "Thrown" }, bitten = { "Bitten" }, run = { "Run" },
}

function RivalRules.Act(kind: string, bag: boolean, was: string?): (string?, string?)
	if kind == "hit" then
		return if bag then "Haul" elseif was == "jog" or was == "sneak" then "Jog" else "Run", "Hit"
	elseif kind == "down" and was == "thrown" then
		return "Dizzy", nil -- já caiu voando
	end
	local act = ACTS[kind]
	return act and act[1], act and act[2]
end

function RivalRules.Read(text: any): { [string]: { Point } }
	local out = {}
	for name, body in string.gmatch(if type(text) == "string" then text else "", "([%w_]+)=([^\n]+)") do
		local list = {}
		for x, y, z in string.gmatch(body, "(-?[%d.]+),(-?[%d.]+),(-?[%d.]+)") do
			table.insert(list, { tonumber(x) :: number, tonumber(y) :: number, tonumber(z) :: number })
		end
		if #list >= 2 then
			out[name] = list
		end
	end
	return out
end

---------------------------------------------------------------------
-- A rota
---------------------------------------------------------------------

local function world(plot: Plot, x: number, y: number, z: number): Point
	return { plot.X + plot.Rx * x + plot.Bx * z, plot.Y + y, plot.Z + plot.Rz * x + plot.Bz * z }
end

-- o terreno, pelo CFrame das âncoras dele (o meio, no chão, com a frente para +Z)
function RivalRules.Plot(at: any): Plot
	local right, look = at.RightVector, at.LookVector
	return { X = at.Position.X, Y = at.Position.Y, Z = at.Position.Z, Rx = right.X, Rz = right.Z, Bx = -look.X, Bz = -look.Z }
end

-- o palco dele no quadro do terreno: x, y, z e o giro (em radianos). A frente dele, -Z, aponta para o centro da praça
function RivalRules.Stage(): (number, number, number, number)
	local S = C.Stage
	return S.At[1], S.Up, S.At[2], math.rad(90 + S.Yaw)
end

-- a ficha do corpo de quem é (Config.RivalLook, na mesma ordem)
local function lookOf(who: any): any
	return Config.RivalLook.People[table.find(C.People, who) or 1]
end

-- um ponto do palco (x, z do quadro dele), no quadro do terreno
local function onStage(px: number, pz: number): (number, number, number, number)
	local x, y, z, yaw = RivalRules.Stage()
	local cos, sin = math.cos(yaw), math.sin(yaw)
	return x + cos * px + sin * pz, y, z - sin * px + cos * pz, yaw
end

-- o lugar em que ele descansa no canto dele (Corner.At, na ficha do corpo), no quadro do terreno
function RivalRules.Spot(who: any): (number, number, number, number)
	local corner = lookOf(who).Corner
	local x, y, z, yaw = onStage(corner.At[1], corner.At[3])
	return x, y + corner.At[2], z, yaw + math.rad(corner.Yaw)
end

-- quem é, pelo Id (ou pelo User, o número negativo dele)
function RivalRules.Find(id: any): any
	for _, who in C.People do
		if who.Id == id or who.User == id then
			return who
		end
	end
	return nil
end

function RivalRules.Corner(id: any): any
	local who = RivalRules.Find(id)
	return who and lookOf(who).Corner
end

function RivalRules.Raid(home: number, house: { Plot: number, Fence: number, Level: number?, Security: number? }): string
	return string.format("casa:%d:%d:%d:%d:%d", home, house.Plot, house.Fence, house.Level or 1, if (house.Security or 0) > 0 then 1 else 0)
end

function RivalRules.Arrival(home: number): string
	return "bueiro:" .. home .. ":rua"
end

function RivalRules.Route(book: Book, key: any): Route?
	local kind, home, target, fence, level, locks = string.match(if type(key) == "string" then key else "", "^(%a+):(%d+):(%w+):?(%d*):?(%d*):?(%d*)$")
	local index = tonumber(home) or 0
	local plot, who = book.Plots[index], book.People[index]
	if not plot or not who then
		return nil
	end
	local W = C.Way
	local points: { Point } = {}
	local function add(p: Point)
		local last = points[#points]
		if not last or math.abs(last[1] - p[1]) + math.abs(last[3] - p[3]) > 0.05 then
			table.insert(points, p)
		end
	end
	local x, y, z = RivalRules.Spot(who)
	add(world(plot, x, y, z))
	for _, p in lookOf(who).Corner.Out do -- levanta e sai do palco pela frente, desviando dos móveis
		x, y, z = onStage(p[1], p[2])
		add(world(plot, x, y, z))
	end
	local street = #points + 1
	local hop: { number }? = nil
	if kind == "loja" or kind == "bueiro" then
		local out, shop = book.Lines["Casa" .. index], book.Lines[if kind == "loja" then "Loja_" .. target else "Bueiro"]
		if not out or not shop then
			return nil
		end
		for _, line in { out, shop } do
			for _, p in line do
				add(p)
			end
		end
	elseif kind == "casa" then
		local to = tonumber(target) or 0
		local line, theirs = book.Lines["Casa" .. index .. "_" .. to], book.Plots[to]
		if not line or not theirs or to == index then
			return nil
		end
		for _, p in line do
			add(p)
		end
		add(world(theirs, 0, 0, W.From))
		hop = { #points, #points + 1 }
		add(world(theirs, 0, 0, W.To))
		-- cada um fica à distância certa para forçar a porta (ou as travas dela), com o pé no degrau se couber nele
		local reach, side = W.Door + lookOf(who).Gate, W.Side
		if locks == "1" then
			reach, side = reach + W.Locks, 0
		end
		local edge = W.Porch[tonumber(level) or 1] or W.Porch[#W.Porch]
		add(world(theirs, side, 0.1, reach + 1.2)) -- o último passo é de frente para a porta
		add(world(theirs, side, if reach - 0.35 < edge then W.Floor else 0.1, reach))
	else
		return nil
	end
	local S, length, wide = { 0 }, 0, {}
	for i = 2, #points do
		local a, b = points[i - 1], points[i]
		local run = math.sqrt((b[1] - a[1]) ^ 2 + (b[3] - a[3]) ^ 2)
		if run > 60 then
			table.insert(wide, { length, length + run })
		end
		length += run
		S[i] = length
	end
	return {
		Points = points, S = S, Length = length, Street = S[street], Wide = wide,
		Hop = if hop then { S[hop[1]], S[hop[2]] } else nil,
		High = W.High[(tonumber(fence) or 0) + 1] or W.High[#W.High],
	}
end

function RivalRules.Hole(route: Route): (number, number, number)
	local a, b = route.Points[#route.Points - 1], route.Points[#route.Points]
	local run = math.max(math.sqrt((b[1] - a[1]) ^ 2 + (b[3] - a[3]) ^ 2), 1e-6)
	return b[1] + (b[1] - a[1]) / run * C.Way.Hole, b[2], b[3] + (b[3] - a[3]) / run * C.Way.Hole
end

function RivalRules.At(route: Route, s: number): (number, number, number, number, number)
	s = math.clamp(s, 0, route.Length)
	local low, high = 1, #route.S - 1
	while low < high do
		local mid = (low + high + 1) // 2
		if route.S[mid] <= s then
			low = mid
		else
			high = mid - 1
		end
	end
	local a, b = route.Points[low], route.Points[low + 1]
	local run = route.S[low + 1] - route.S[low]
	local t = if run > 0 then (s - route.S[low]) / run else 0
	local dx, dz = (b[1] - a[1]) / math.max(run, 1e-6), (b[3] - a[3]) / math.max(run, 1e-6)
	local x, y, z = a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t
	local hop = route.Hop
	if hop and s > hop[1] and s < hop[2] then
		local u = (s - hop[1]) / (hop[2] - hop[1])
		y += 4 * route.High * u * (1 - u)
	end
	for _, part in route.Wide do -- o vaivém de quem corre, só no meio dos trechos compridos (a trilha guarda a folga: builder/trilhas.py, WIDE)
		if s > part[1] and s < part[2] then
			local k = math.clamp(math.min(s - part[1], part[2] - s) / 14, 0, 1)
			local side = math.sin(s * 2 * math.pi / C.Way.Wave) * C.Way.Sway * k
			x, z = x - dz * side, z + dx * side
		end
	end
	return x, y, z, dx, dz
end

function RivalRules.Where(route: Route, s: number, v: number, dt: number): number
	return math.clamp(s + v * dt, 0, route.Length)
end

---------------------------------------------------------------------
-- As contas
---------------------------------------------------------------------

function RivalRules.Count(people: number): number
	return if C.On and people >= 1 then C.Count[people] or 0 else 0
end

function RivalRules.Flee(who: any, theirs: number?): number
	return math.clamp(if theirs then theirs * who.Flee else C.Speed.Alone, C.Speed.Min, C.Speed.Max)
end

function RivalRules.Trip(who: any, length: number): number
	return math.clamp(length / C.Speed.Trip, who.Out, C.Speed.Max)
end

function RivalRules.Worth(who: any, shopId: any): number
	local shop = ShopBook.Find(shopId)
	return if shop then math.floor((tonumber(shop.Money) or 0) * who.Bag) else 0
end

function RivalRules.Weight(damage: number): number
	return if damage >= C.Heavy then 2 else 1
end

function RivalRules.Loot(vault: number, income: number): number
	local R = C.Raid
	if not (vault > 0 and income > 0) or vault < income * R.Least then
		return 0
	end
	return math.floor(math.min(vault * R.Vault, income * R.Income))
end

function RivalRules.Pry(security: number): number
	local P = C.Raid.Pry
	return math.min(P[1] + math.max(0, security) * P[2], P[3])
end

function RivalRules.Catches(chance: { number }, level: number, roll: number): boolean
	return level >= 1 and roll < chance[1] + chance[2] * (level - 1)
end

-- as lojas abertas até a zona dela, das mais perto da pessoa; nunca a mesma duas vezes seguidas
function RivalRules.Shop(x: number, zone: number, roll: number, last: string?, busy: ((string) -> boolean)?): string?
	local list: { { Id: string, Far: number } } = {}
	for _, id in ShopBook.Ids() do
		local def = ShopBook.Find(id)
		if def.Zone <= zone and id ~= last and not (busy and busy(id)) then
			table.insert(list, { Id = id, Far = math.abs(Config.Map.AvenueStartX + def.Start - x) })
		end
	end
	table.sort(list, function(a, b)
		return if a.Far == b.Far then a.Id < b.Id else a.Far < b.Far
	end)
	local near = 0
	for i, one in list do
		if i <= 2 or one.Far <= C.Near then
			near = i
		end
	end
	local one = list[math.clamp(math.floor(roll * near) + 1, 1, math.max(near, 1))]
	return if one then one.Id else nil
end

return RivalRules
