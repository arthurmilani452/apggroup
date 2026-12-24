--[[
	ArmIK: dobra o braço para a mão chegar num ponto (a gaveta do caixa, o pé de cabra), seja qual for o tamanho do boneco. Puro: só
	CFrame e Vector3 (o Lune testa com o @lune/roblox). Quem usa: o BodyAnim, nas mãos que o RobberyFX pede.
	  • ArmIK.Solve(upper, lower, target, side, lean?) -> (CFrame do ombro, CFrame do cotovelo)     os Transform das duas juntas
	        upper   do ombro ao cotovelo com o braço solto, visto da junta do ombro
	        lower   do cotovelo à palma com o braço solto, visto da junta do cotovelo
	        target  onde a palma tem de chegar, visto da junta do ombro; longe demais: o braço estica na direção dele
	        side    1 = o braço direito, -1 = o esquerdo (o cotovelo aponta para fora e para baixo)
	        lean    para que lado o cotovelo aponta, no lugar disso (as armas, Shared/WeaponMoves)
	  • ArmIK.Leg(upper, lower, target, side) -> (CFrame do quadril, CFrame do joelho)       a mesma conta para a perna: do quadril ao
	        joelho, do joelho ao tornozelo; o joelho aponta para a frente, um pouco para fora
	  • ArmIK.Point(arm, target) -> CFrame do ombro     o braço de uma peça só (boneco R6), apontado para o ponto
	  • ArmIK.Reach(upper, lower) -> number             até onde o braço chega (studs)
]]

local ArmIK = {}

local STRETCH = 0.995 -- nunca estica de todo: o cotovelo travado parece quebrado

local function unit(v: Vector3, other: Vector3): Vector3
	return if v.Magnitude > 1e-4 then v.Unit else other
end

-- a base com X em `x` e Y o mais perto de `lean` que der
local function basis(x: Vector3, lean: Vector3): CFrame
	local y = lean - x * lean:Dot(x)
	if y.Magnitude < 1e-3 then -- `lean` caiu em cima do X: qualquer outro lado serve
		local other = if math.abs(x.Y) < 0.9 then Vector3.new(0, 1, 0) else Vector3.new(0, 0, 1)
		y = other - x * other:Dot(x)
	end
	y = y.Unit
	return CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y))
end

function ArmIK.Reach(upper: Vector3, lower: Vector3): number
	-- o antebraço gira só em volta do X do cotovelo: o mais longe é com os dois alinhados nos outros dois eixos
	local x = upper.X + lower.X
	local flat = math.sqrt(upper.Y ^ 2 + upper.Z ^ 2) + math.sqrt(lower.Y ^ 2 + lower.Z ^ 2)
	return math.sqrt(x * x + flat * flat)
end

-- lean = para que lado a junta do meio aponta; way = 1 dobra para a frente (cotovelo), -1 para trás (joelho)
local function solve(upper: Vector3, lower: Vector3, target: Vector3, lean: Vector3, way: number): (CFrame, CFrame)
	local far = ArmIK.Reach(upper, lower) * STRETCH
	local want = math.min(math.max(target.Magnitude, 0.05), far)
	-- |upper + Rx(bend) * lower| = want
	local p = upper.Y * lower.Y + upper.Z * lower.Z
	local q = upper.Z * lower.Y - upper.Y * lower.Z
	local m = (want * want - upper:Dot(upper) - lower:Dot(lower)) / 2 - upper.X * lower.X
	local length = math.max(1e-6, math.sqrt(p * p + q * q))
	local bend = math.atan2(q, p) + way * math.acos(math.clamp(m / length, -1, 1))
	local middle = CFrame.Angles(bend, 0, 0)
	local tip = upper + middle * lower
	local aim = unit(target, Vector3.new(0, -1, 0))
	-- (o STRETCH deixa sempre uma dobra: a junta do meio aponta para algum lado e a base não some)
	local top = basis(aim, lean) * basis(unit(tip, Vector3.new(0, -1, 0)), upper):Inverse()
	return top, middle
end

function ArmIK.Solve(upper: Vector3, lower: Vector3, target: Vector3, side: number, lean: Vector3?): (CFrame, CFrame)
	return solve(upper, lower, target, lean or Vector3.new(side * 0.55, -0.8, 0.35), 1)
end

function ArmIK.Leg(upper: Vector3, lower: Vector3, target: Vector3, side: number): (CFrame, CFrame)
	return solve(upper, lower, target, Vector3.new(side * 0.22, 0, -1), -1)
end

function ArmIK.Point(arm: Vector3, target: Vector3): CFrame
	local from, to = unit(arm, Vector3.new(0, -1, 0)), unit(target, Vector3.new(0, -1, 0))
	local dot = math.clamp(from:Dot(to), -1, 1)
	if dot > 0.99999 then
		return CFrame.identity
	end
	local axis = from:Cross(to)
	if axis.Magnitude < 1e-4 then -- bem para trás: gira por qualquer eixo de lado
		axis = if math.abs(from.X) < 0.9 then from:Cross(Vector3.new(1, 0, 0)) else from:Cross(Vector3.new(0, 1, 0))
	end
	return CFrame.fromAxisAngle(axis.Unit, math.acos(dot))
end

return ArmIK
