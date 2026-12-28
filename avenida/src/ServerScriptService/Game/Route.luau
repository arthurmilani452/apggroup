--[[
	Route: o caminho a pé de um boneco do servidor (Police, Guards).
	  Route.Find(from, to, leap, clear?, back?): { PathWaypoint }?  pelo PathfindingService (cede enquanto o Roblox calcula); nil = não há; o primeiro ponto é de onde ele parte
	  Route.Next(way, index, at, clear): number                     o ponto do caminho a seguir agora (além do último = chegou)
	  Route.Fits(clear, a, b): boolean                              um corpo vai reto de a até b?
	  Route.Mark(trail, at)                                         guarda por onde ele entrou num lugar (a cada passo); as voltas que deu lá dentro não ficam
	  Route.Back(trail, from): { PathWaypoint }?                    o caminho de volta por onde veio
	- leap = está atrás de alguém: pode pular por cima dos móveis, como o ladrão pulou. Quem só volta para o lugar dele dá a volta. Não havendo volta (numa
	  passagem estreita, atrás de um balcão, um corpo cabe e o PathfindingService acha que não), vai por onde veio (back), que é mais comprido; sem ele, pula.
	- clear(a, b) = nada na linha de a até b (com a folga de 1,5 stud no fim que o clearLine dos dois tem).
	- Encostado num canto, o Roblox pode não achar de onde partir. Quem precisa chegar (dá o clear) pede então o caminho de lá para cá e o faz ao contrário: em volta
	  de algumas quinas (a da vitrine de cinco lojinhas) a malha do Roblox tem um bolsão de uns 9 studs em que se entra e de onde ele diz que não se sai. Não dando,
	  tenta de um passo para dentro, em volta dele (e depois de dois), e esse passo vira o começo. São muitas contas: quem passeia, ou está atrás de alguém que subiu
	  num telhado, não faz isso a cada vez.
]]

local PathfindingService = game:GetService("PathfindingService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

local Route = {}

type Clear = (Vector3, Vector3) -> boolean
type Way = { PathWaypoint }

local ASIDE = { 3.5, 7 } -- o passo para dentro (studs)
local SLACK = 1.5
local WAYS = 8
local LOW, BODY = 2, 0.8 -- as linhas do Fits: na altura da perna (por cima de um balcão passariam, e ele não), no meio e a BODY de cada lado
local HERE, NEAR = 1.5, 3 -- chegou num ponto; de NEAR já passa ao seguinte, se dá para ir reto até ele (numa quina iria contra a parede)
local STEP, SAME = 4, 2.5 -- as marcas: uma a cada STEP studs; a menos de SAME de outra é o mesmo lugar (com uma parede no meio nunca ficam tão perto)

local function ask(from: Vector3, to: Vector3, leap: boolean): Way?
	local path = PathfindingService:CreatePath({
		AgentRadius = Config.GuardAI.AgentRadius,
		AgentHeight = Config.GuardAI.AgentHeight,
		AgentCanJump = leap,
		WaypointSpacing = 8,
	})
	path:ComputeAsync(from, to)
	return if path.Status == Enum.PathStatus.Success then path:GetWaypoints() else nil
end

function Route.Fits(clear: Clear, a: Vector3, b: Vector3): boolean
	local way = Vector3.new(b.X - a.X, 0, b.Z - a.Z)
	if way.Magnitude < 0.1 then
		return true
	end
	local side = Vector3.new(-way.Z, 0, way.X).Unit * BODY
	local y = a.Y - LOW
	local from, to = Vector3.new(a.X, y, a.Z), Vector3.new(b.X, math.min(b.Y, y), b.Z)
	return clear(from, to) and clear(from + side, to + side) and clear(from - side, to - side)
end

-- o caminho de lá para cá, ao contrário
local function reversed(from: Vector3, to: Vector3): Way?
	local way = ask(to, from, false)
	if way == nil then
		return nil
	end
	local turned = {}
	for k = #way, 1, -1 do
		table.insert(turned, way[k])
	end
	return turned
end

-- de um passo para dentro, em volta dele
local function aside(from: Vector3, to: Vector3, clear: Clear): Way?
	for _, step in ASIDE do
		for k = 1, WAYS do
			local angle = k * math.pi * 2 / WAYS
			local dir = Vector3.new(math.cos(angle), 0, math.sin(angle))
			if Route.Fits(clear, from, from + dir * (step + SLACK)) then
				local way = ask(from + dir * step, to, false)
				if way then
					table.insert(way, 1, way[1]) -- (quem segue o caminho começa pelo segundo ponto: aqui, o próprio passo)
					return way
				end
			end
		end
	end
	return nil
end

function Route.Find(from: Vector3, to: Vector3, leap: boolean, clear: Clear?, back: Way?): Way?
	if leap then
		return ask(from, to, true)
	end
	return ask(from, to, false) or (if clear then reversed(from, to) or aside(from, to, clear) else nil) or back or ask(from, to, true)
end

function Route.Next(way: Way, index: number, at: Vector3, clear: Clear): number
	local here, after = way[index], way[index + 1]
	if here then
		local dist = Vector3.new(here.Position.X - at.X, 0, here.Position.Z - at.Z).Magnitude
		if dist < HERE or (dist < NEAR and (after == nil or Route.Fits(clear, at, after.Position))) then
			return index + 1
		end
	end
	return index
end

function Route.Mark(trail: { Vector3 }, at: Vector3)
	for k = 1, #trail - 1 do
		if (at - trail[k]).Magnitude < SAME then
			for n = #trail, k + 1, -1 do
				trail[n] = nil -- passou aqui de novo: a volta não conta
			end
			return
		end
	end
	local last = trail[#trail]
	if last == nil or (at - last).Magnitude >= STEP then
		table.insert(trail, at)
	end
end

function Route.Back(trail: { Vector3 }, from: Vector3): Way?
	if #trail < 2 then
		return nil
	end
	local way = { PathWaypoint.new(from) }
	for k = #trail, 1, -1 do
		table.insert(way, PathWaypoint.new(trail[k]))
	end
	return way
end

return Route
