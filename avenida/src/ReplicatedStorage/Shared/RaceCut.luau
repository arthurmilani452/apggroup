--[[
	RaceCut (ModuleScript em ReplicatedStorage > Shared): as contas das cenas da CORRIDA DO CAMBURÃO (quem desenha é o RaceScene; os números, no
	Config.FX.Race). Puro, sem serviços nem tipos do Roblox (testado no Lune): só números, em segundos da cena e studs.
	  RaceCut.Eye(keys, t)      - a câmera: olho x, y, z, alvo x, y, z e lente. Passa macio por cada chave e começa e acaba parada
	  A chegada (def = Config.FX.Race.Finish):
	  RaceCut.Chest(t, def)     - quanto o peito já passou da linha
	  RaceCut.Tape(t, def)      - uma metade da fita: quanto gira na perna do pórtico (rad), o comprimento dela (1 = inteira) e quanto a ponta caiu (rad;
	                              negativo = está mais alta do que a barriga da fita solta, porque o peito a estica)
	  RaceCut.Bit(i, t, bits)   - um confete, contado do rasgo da fita: x (para a frente), y (a altura), z, dois giros (rad) e o tamanho (0 a 1)
]]

local OpeningRules = require(script.Parent:WaitForChild("OpeningRules"))

local RaceCut = {}

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

function RaceCut.Eye(keys: { { number } }, t: number): (number, number, number, number, number, number, number)
	local v = OpeningRules.Curve(keys, t, 7, true)
	return v[1], v[2], v[3], v[4], v[5], v[6], v[7]
end

---------------------------------------------------------------------
-- A chegada
---------------------------------------------------------------------

function RaceCut.Chest(t: number, def: any): number
	return math.min(t, def.Snap) * def.Push + math.max(0, t - def.Snap) * def.Free
end

function RaceCut.Tape(t: number, def: any): (number, number, number)
	local pushed = RaceCut.Chest(math.min(t, def.Snap), def)
	local turn, taut = math.atan(pushed / def.Half), -def.Lift / def.Half
	local u = t - def.Snap
	if u <= 0 then
		return turn, math.sqrt(def.Half ^ 2 + pushed ^ 2) / def.Half, taut
	end
	-- arrebentou: cada metade encolhe para a perna dela, chicoteia e cai, sem entrar no chão
	local long = 1 - def.Shrink * (1 - math.exp(-7 * u))
	local fall = math.asin(math.min(1, (def.Post - 0.35) / (def.Half * long)))
	return turn + def.Whip * math.sin(9 * u) * math.exp(-1.6 * u), long, taut + (fall - taut) * smooth(u / 0.75)
end

-- a sorte de cada confete é sempre a mesma: a cena sai igual todas as vezes
local function luck(i: number, k: number): number
	return (i * 0.618034 + k * 0.414214 + i * k * 0.236068) % 1
end

function RaceCut.Bit(i: number, t: number, bits: any): (number, number, number, number, number, number)
	local s = math.max(0, t) * bits.Slow
	local way = (0.22 + 0.78 * luck(i, 1)) * (if i % 2 == 0 then 1 else -1) -- para os lados: no meio fica o rosto de quem chegou
	local up = bits.Up[1] + (bits.Up[2] - bits.Up[1]) * luck(i, 2)
	local x = bits.Side * (0.25 + 0.75 * luck(i, 3)) * s
	local y = up * s - bits.Fall / 2 * s * s
	local spin = 5 + 9 * luck(i, 4)
	return x, y, way * bits.Side * s, luck(i, 5) * 6.28 + spin * s, luck(i, 6) * 6.28 + spin * 0.7 * s, math.min(1, t * 12)
end

return RaceCut
