--[[
	NoteRules (ModuleScript em ReplicatedStorage > Shared): a chuva de notas no chão (Config.NoteRain), sem serviços do Roblox (testado no Lune).
	O servidor (Game/NoteRain) paga e a tela (StarterPlayerScripts/NoteRain) desenha com as mesmas contas. Pontos são { X, Z } no chão; `mask` é
	um bit por nota já paga; `age` são os segundos desde o começo da chuva.
	  NoteRules.Spread(spec)                 - onde cai cada nota, em volta de um ponto, sem uma encostar na outra. spec = { X, Z, Count, Inner,
	                                           Outer, Seed, Gap?, Free? }: entre Inner e Outer studs; Seed muda o desenho; Free(x, z) = pode ali?
	  NoteRules.Split(total, count)          - quanto vale cada uma, em dinheiro inteiro, somando exatamente total
	  NoteRules.Has / Add(mask, i)           - já pegou a i? / a marca com a i
	  NoteRules.Left(mask, count)            - quantas faltam
	  NoteRules.Lands(i, sky)                - a idade da chuva em que a i-ésima encosta no chão: daí em diante ela vale
	  NoteRules.Sweep(points, mask, a, b, reach, age, sky) - as que faltam e já caíram, a até reach studs do trecho andado de a até b
	  NoteRules.Size(age, i, seconds, sky)   - o tamanho dela (0 a 1): nasce, pisca quando está acabando e some
	  NoteRules.Pitch(n, count)              - o tom do som da n-ésima
]]
local Config = require(script.Parent.Config)

export type Point = { X: number, Z: number }

local NoteRules = {}

local C = Config.NoteRain
local GOLDEN = math.pi * (3 - math.sqrt(5))

local function clean(mask: any): number
	local n = math.floor(tonumber(mask) or 0)
	return if n >= 0 and n < 2 ^ C.Most then n else 0
end

function NoteRules.Has(mask: any, i: number): boolean
	return bit32.btest(clean(mask), 2 ^ (i - 1))
end

function NoteRules.Add(mask: any, i: number): number
	return if i >= 1 and i <= C.Most then bit32.bor(clean(mask), 2 ^ (i - 1)) else clean(mask)
end

function NoteRules.Left(mask: any, count: number): number
	local left = 0
	for i = 1, count do
		if not NoteRules.Has(mask, i) then
			left += 1
		end
	end
	return left
end

function NoteRules.Split(total: number, count: number): { number }
	local whole = math.max(math.floor(total), 0)
	local each, extra = whole // count, whole % count
	local out = table.create(count, each)
	for i = 1, extra do
		out[i] += 1
	end
	return out
end

function NoteRules.Spread(spec: any): { Point }
	local out: { Point } = {}
	local gap = spec.Gap or C.Gap
	local turn = (spec.Seed or 0) * 2.3999
	local count = math.min(spec.Count, C.Most)
	-- pontos espalhados por igual no anel, sempre os mesmos para a mesma Seed; se não couberem com a folga pedida, a folga encolhe um pouco
	for _ = 1, 8 do
		for k = 1, 240 do
			if #out >= count then
				return out
			end
			local angle = turn + k * GOLDEN
			local share = ((k + (spec.Seed or 0)) * 0.7548777) % 1
			local r = math.sqrt(spec.Inner ^ 2 + (spec.Outer ^ 2 - spec.Inner ^ 2) * share)
			local x, z = spec.X + r * math.cos(angle), spec.Z + r * math.sin(angle)
			local ok = spec.Free == nil or spec.Free(x, z)
			for _, p in out do
				ok = ok and (p.X - x) ^ 2 + (p.Z - z) ^ 2 >= gap * gap
			end
			if ok then
				table.insert(out, { X = x, Z = z })
			end
		end
		gap *= 0.8
	end
	return out
end

function NoteRules.Lands(i: number, sky: boolean?): number
	return (i - 1) * C.Wave + (if sky then C.Fall else C.Flight)
end

-- a distância de p até o trecho a-b, no chão
local function apart(p: Point, a: Point, b: Point): number
	local dx, dz = b.X - a.X, b.Z - a.Z
	local long = dx * dx + dz * dz
	local k = if long > 0 then math.clamp(((p.X - a.X) * dx + (p.Z - a.Z) * dz) / long, 0, 1) else 0
	return math.sqrt((p.X - a.X - dx * k) ^ 2 + (p.Z - a.Z - dz * k) ^ 2)
end

function NoteRules.Sweep(points: { Point }, mask: any, a: Point, b: Point, reach: number, age: number, sky: boolean?): { number }
	local out = {}
	for i, p in points do
		if age >= NoteRules.Lands(i, sky) and not NoteRules.Has(mask, i) and apart(p, a, b) <= reach then
			table.insert(out, i)
		end
	end
	return out
end

function NoteRules.Size(age: number, i: number, seconds: number, sky: boolean?): number
	local born = age - (i - 1) * C.Wave
	local left = seconds - age
	if born <= 0 or left <= 0 then
		return 0
	end
	local size = math.min(born / (if sky then 0.3 else C.Flight * 0.6), 1)
	if left < C.Hurry then
		-- pisca cada vez mais depressa e encolhe no último terço de segundo
		size *= (0.86 + 0.14 * math.cos((C.Hurry - left) ^ 1.6 * 5)) * math.min(left / 0.35, 1)
	end
	return size
end

function NoteRules.Pitch(n: number, count: number): number
	local P = Config.Start.Pitch
	return P.From + (P.To - P.From) * (if count > 1 then math.clamp((n - 1) / (count - 1), 0, 1) else 0)
end

return NoteRules
