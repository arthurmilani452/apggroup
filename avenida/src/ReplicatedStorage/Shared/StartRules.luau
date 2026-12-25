--[[
	StartRules (ModuleScript em ReplicatedStorage > Shared): o começo de quem é novo (Config.Start), sem serviços do Roblox (testado no Lune).
	O servidor (Game/Newcomer) e a tela (StarterPlayerScripts/StartTrail) usam as mesmas contas: as notas ficam no mesmo lugar para os dois.
	`data` é o save; `mask` é o data.Trail, um bit por nota que ele já pegou; pontos são { X, Z } no chão.
	  StartRules.Fresh(data)                 - ainda não fez a primeira entrega?
	  StartRules.Speed(base, data)           - a velocidade: a do começo, se for maior que a dele
	  StartRules.Street(data)                - ainda vai para a loja do tutorial? (nasce virado para a rua)
	  StartRules.Notes(data)                 - as notas estão no chão para ele?
	  StartRules.Trail(de, até)              - onde fica cada nota: em cobra em volta do caminho das setas do tutorial (RouteRules)
	  StartRules.Sweep(notas, mask, a, b, r) - as que faltam a até r studs do trecho de a até b (os índices)
	  StartRules.Near(notas, mask, p)        - a distância até a mais perto das que faltam (nil = nenhuma)
	  StartRules.Has / Add(mask, i)          - já pegou a i? / a marca com a i
	  StartRules.Left(mask) / Full()         - quantas faltam / a marca de quem pegou todas
	  StartRules.Grow(i, t)                  - o tamanho da nota i, t segundos depois de a trilha acender (0 a 1, com um pulinho)
	  StartRules.Pitch(n)                    - o tom do som da n-ésima nota
	  StartRules.Armed(data)                 - já tem alguma arma além do soco? (o último passo do tutorial)
]]
local Config = require(script.Parent.Config)
local RouteRules = require(script.Parent.RouteRules)

export type Point = RouteRules.Point

local StartRules = {}

local C = Config.Start
local doors = RouteRules.AllDoors()
local FULL = 2 ^ C.Notes - 1

function StartRules.Fresh(data: any): boolean
	if type(data) ~= "table" then
		return false
	end
	local delivered = if type(data.Stats) == "table" then tonumber(data.Stats.Delivered) or 0 else 0
	return delivered <= 0 and (tonumber(data.Tutorial) or 0) <= C.Steps
end

-- o último passo (comprar o Chinelo): qualquer arma serve, e da entrega Config.Tutorial.Enough em diante ele se dá por feito. Quem pulava o Chinelo
-- ficava no tutorial para sempre: sem a polícia atrás, e sem as missões, o carro-forte e a corrida
function StartRules.Armed(data: any): boolean
	if type(data) ~= "table" then
		return false
	end
	if type(data.Weapons) == "table" then
		for id in data.Weapons do
			local def = Config.Weapons[id]
			if def and def.Price > 0 then
				return true
			end
		end
	end
	return type(data.Stats) == "table" and (tonumber(data.Stats.Delivered) or 0) >= Config.Tutorial.Enough
end

function StartRules.Speed(base: number, data: any): number
	return if StartRules.Fresh(data) then math.max(base, C.Speed) else base
end

---------------------------------------------------------------------
-- As notas
---------------------------------------------------------------------

function StartRules.Full(): number
	return FULL
end

local function clean(mask: any): number
	local n = math.floor(tonumber(mask) or 0)
	return if n >= 0 and n <= FULL then n else 0
end

function StartRules.Has(mask: any, i: number): boolean
	return bit32.btest(clean(mask), 2 ^ (i - 1))
end

function StartRules.Add(mask: any, i: number): number
	return if i >= 1 and i <= C.Notes then bit32.bor(clean(mask), 2 ^ (i - 1)) else clean(mask)
end

function StartRules.Left(mask: any): number
	local left = 0
	for i = 1, C.Notes do
		if not StartRules.Has(mask, i) then
			left += 1
		end
	end
	return left
end

function StartRules.Street(data: any): boolean
	return StartRules.Fresh(data) and (tonumber(data.Tutorial) or 0) <= C.NoteSteps
end

function StartRules.Notes(data: any): boolean
	return StartRules.Street(data) and clean(data.Trail) ~= FULL
end

function StartRules.Trail(from: Point, to: Point): { Point }
	local path = RouteRules.Path(from, to, doors)
	local gap = (RouteRules.Length(path) - C.First - C.Last) / (C.Notes - 1)
	local out = {}
	for i = 1, C.Notes do
		local d = C.First + (i - 1) * gap
		local x, z, ux, uz = RouteRules.At(path, d)
		if not (x and z and ux and uz) then
			out[i] = { X = to.X, Z = to.Z }
			continue
		end
		-- à direita, no meio, à esquerda, no meio... só onde o caminho é reto: nas curvas e na porta da loja, pelo meio
		local side = if i < C.Notes - 1 then C.Sway * math.sin(i * math.pi / 2) else 0
		for _, near in { d - gap / 2, d + gap / 2 } do
			local _, _, vx, vz = RouteRules.At(path, near)
			if not (vx and vz) or ux * vx + uz * vz < 0.985 then -- mais de 10 graus: é curva (a boca da avenida tem 11)
				side = 0
			end
		end
		out[i] = { X = x - uz * side, Z = z + ux * side }
	end
	return out
end

-- a distância de p até o trecho a-b, no chão
local function apart(p: Point, a: Point, b: Point): number
	local dx, dz = b.X - a.X, b.Z - a.Z
	local long = dx * dx + dz * dz
	local k = if long > 0 then math.clamp(((p.X - a.X) * dx + (p.Z - a.Z) * dz) / long, 0, 1) else 0
	return math.sqrt((p.X - a.X - dx * k) ^ 2 + (p.Z - a.Z - dz * k) ^ 2)
end

function StartRules.Sweep(trail: { Point }, mask: any, a: Point, b: Point, reach: number): { number }
	local out = {}
	for i, p in trail do
		if not StartRules.Has(mask, i) and apart(p, a, b) <= reach then
			table.insert(out, i)
		end
	end
	return out
end

function StartRules.Near(trail: { Point }, mask: any, at: Point): number?
	local best: number? = nil
	for i, p in trail do
		if not StartRules.Has(mask, i) then
			local d = apart(p, at, at)
			best = if best then math.min(best, d) else d
		end
	end
	return best
end

---------------------------------------------------------------------
-- A cara
---------------------------------------------------------------------

function StartRules.Grow(i: number, t: number): number
	local k = math.clamp((t - (i - 1) * C.Look.Wave) / C.Look.Pop, 0, 1)
	-- passa um pouco do tamanho e volta (a mola "Back" do Roblox)
	local back = k - 1
	return if k <= 0 then 0 else 1 + 2.7 * back ^ 3 + 1.7 * back ^ 2
end

function StartRules.Pitch(n: number): number
	local k = if C.Notes > 1 then math.clamp((n - 1) / (C.Notes - 1), 0, 1) else 0
	return C.Pitch.From + (C.Pitch.To - C.Pitch.From) * k
end

return StartRules
