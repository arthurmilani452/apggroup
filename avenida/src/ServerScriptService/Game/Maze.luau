--[[
	Maze (ModuleScript em ServerScriptService > Game): o Jardim da Madame, o labirinto de cerca viva do Bairro Nobre onde se despista a polícia. As
	contas são do Shared/MazeRules e os números, do Config.Maze; o desenho e o lugar vêm do mapa (Workspace.Map.Labirinto: os atributos Grade, Passo,
	Grossa e Estatua e a peça fantasma Centro). Sem o labirinto no mapa, nada muda para ninguém.
	Lá dentro, o policial só enxerga em linha reta. Perdeu a pessoa de vista: vai até onde a viu, olha para os lados com o "?" em cima da cabeça, anda em
	voltas e desiste na metade do tempo de sempre (Patience). A cerca falsa, que a pessoa atravessa, é cerca para ele em tudo: não anda, não vê, não bate
	e não se joga através dela. Quem está com o malote continua valendo: se ele a vê, corre atrás e bate como na rua; parado no meio das folhas, ele vê.
	Quem chama é a Police (a polícia é dona do alvo, do golpe e da desistência) e os Guards (só o caminho e a vista):
	  Maze.Clear(from, to) -> boolean        nenhuma cerca entre os dois pontos (a falsa também conta)
	  Maze.Way(from, goal) -> Vector3        para onde andar agora para chegar em `goal` sem bater na cerca (longe do labirinto, o próprio `goal`)
	  Maze.Inside(at) -> boolean             entre as cercas
	  Maze.People(o, people) -> people       tira da lista quem as cercas escondem deste policial (o alvo e o agressor de agora ficam)
	  Maze.Hunt(o, id, at, now) -> Order?    um passo da perseguição lá dentro: nil = está vendo; senão { Goal?, Slow?, Ask?, Quit? }
	  Maze.Load(model) -> boolean            lê um labirinto (o Init e as conferências ao vivo)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local MazeRules = require(ReplicatedStorage.Shared.MazeRules)

local Maze = {}

local M = Config.Maze

export type Order = { Goal: Vector3?, Slow: boolean?, Ask: boolean?, Quit: boolean? }

local maze: MazeRules.Maze? = nil
local frame = CFrame.identity -- o frame da peça Centro: X e Z dela são o u e o w das contas
local hunts: { [any]: MazeRules.Hunt } = setmetatable({}, { __mode = "k" }) :: any -- policial -> o que ele sabe de quem persegue

function Maze.Load(model: Instance?): boolean
	maze = nil
	table.clear(hunts)
	local center = model and model:FindFirstChild("Centro")
	if not model or not center or not center:IsA("BasePart") then
		return false
	end
	local grade, pitch, thick, statue = model:GetAttribute("Grade"), model:GetAttribute("Passo"), model:GetAttribute("Grossa"), model:GetAttribute("Estatua")
	if type(grade) ~= "string" or type(pitch) ~= "number" or type(thick) ~= "number" then
		return false
	end
	frame = center.CFrame
	maze = MazeRules.Read(grade, pitch, thick, if type(statue) == "number" then statue else nil)
	return maze ~= nil
end

local function at(point: Vector3): (number, number)
	local p = frame:PointToObjectSpace(point)
	return p.X, p.Z
end

function Maze.Clear(from: Vector3, to: Vector3): boolean
	local m = maze
	if not m then
		return true
	end
	local u1, w1 = at(from)
	local u2, w2 = at(to)
	return MazeRules.Sees(m, u1, w1, u2, w2)
end

function Maze.Way(from: Vector3, goal: Vector3): Vector3
	local m = maze
	if not m then
		return goal
	end
	local u1, w1 = at(from)
	local u2, w2 = at(goal)
	local u, w = MazeRules.Way(m, u1, w1, u2, w2, M.Body)
	if u == u2 and w == w2 then
		return goal
	end
	local p = frame:PointToWorldSpace(Vector3.new(u, 0, w))
	return Vector3.new(p.X, goal.Y, p.Z)
end

function Maze.Inside(point: Vector3): boolean
	local m = maze
	if not m then
		return false
	end
	return MazeRules.Inside(m, at(point))
end

function Maze.People(o: any, people: { any }): { any }
	local m = maze
	if not m then
		return people
	end
	local pos = o.root.Position
	local u1, w1 = at(pos)
	local seen: { any }? = nil
	for i, person in people do
		local hidden = false
		if person.Id ~= o.targetId and person.Id ~= o.attackerId then
			local u2, w2 = at(Vector3.new(person.X, pos.Y, person.Z))
			hidden = not MazeRules.Sees(m, u1, w1, u2, w2)
		end
		if hidden and not seen then -- quase sempre ninguém está escondido: a lista de todos serve
			seen = table.move(people, 1, i - 1, 1, {})
		elseif not hidden and seen then
			table.insert(seen, person)
		end
	end
	return seen or people
end

function Maze.Hunt(o: any, id: number, point: Vector3, now: number): Order?
	local m = maze
	if not m then
		return nil
	end
	local pos = o.root.Position
	local u1, w1 = at(pos)
	local u2, w2 = at(point)
	local state, order = MazeRules.Hunt(m, hunts[o], id, { U = u1, W = w1 }, { U = u2, W = w2 }, now, {
		GiveUp = Config.Police.GiveUpAfter * M.Patience,
		Look = M.Look,
		Ask = M.Ask,
		Body = M.Body,
		Left = o.n % 2 == 0, -- dois policiais perdidos não andam para o mesmo lado
	})
	hunts[o] = state
	if not order then
		return nil
	end
	local goal = order.Goal
	return {
		Goal = if goal then frame:PointToWorldSpace(Vector3.new(goal.U, frame:PointToObjectSpace(pos).Y, goal.W)) else nil,
		Slow = order.Slow,
		Ask = order.Ask,
		Quit = order.Quit,
	}
end

-- largou a pessoa (caiu, perdeu o alvo) ou apanhou: o que sabia dela não vale mais
function Maze.Forget(o: any)
	hunts[o] = nil
end

function Maze.Init()
	local map = Workspace:FindFirstChild("Map")
	local model = map and map:FindFirstChild("Labirinto")
	if model and not Maze.Load(model) then
		warn("[Maze] o labirinto do mapa não tem a grade ou o Centro: a polícia segue como na rua")
	end
end

return Maze
