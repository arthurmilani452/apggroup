--[[
	RaceCut (ModuleScript em ReplicatedStorage > Shared): as contas das cenas da CORRIDA DO CAMBURÃO (quem desenha é o RaceScene; os números, no
	Config.FX.Race). Puro, sem serviços nem tipos do Roblox (testado no Lune): só números, em segundos da cena e studs.
	  RaceCut.Eye(keys, t)      - a câmera: olho x, y, z, alvo x, y, z e lente. Passa macio por cada chave e começa e acaba parada
	  A chegada (def = Config.FX.Race.Finish):
	  RaceCut.Chest(t, def)     - quanto o peito já passou da linha
	  RaceCut.Tape(t, def)      - uma metade da fita: quanto gira na perna do pórtico (rad), o comprimento dela (1 = inteira) e quanto a ponta caiu (rad;
	                              negativo = está mais alta do que a barriga da fita solta, porque o peito a estica)
	  RaceCut.Bit(i, t, bits)   - um confete, contado do rasgo da fita: x (para a frente), y (a altura), z, dois giros (rad) e o tamanho (0 a 1)
	  O pódio (def = Config.FX.Race.Podium), no quadro do desenho dele, com a frente no -Z:
	  RaceCut.Pop(t, def)       - quanto ele já encheu: 0 a 1, passando um pouco do ponto, como balão
	  RaceCut.Drop(t, place, def) - a medalha daquele lugar: quanto falta para o peito (1 = lá em cima, 0 = no peito), ou nil antes de ela aparecer
	  RaceCut.Judge(t, places, def) - a capivara: x, y, z, a pose e se já chegou no lugar dela. places = { [lugar] = true } de quem está no pódio: ela pula
	                              por trás de cada um, na hora da medalha dele, e depois vai para o lado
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

---------------------------------------------------------------------
-- O pódio
---------------------------------------------------------------------

function RaceCut.Pop(t: number, def: any): number
	local u = math.clamp(t / def.Up, 0, 1) - 1
	return math.max(def.Flat, 1 + (def.Over + 1) * u ^ 3 + def.Over * u ^ 2)
end

function RaceCut.Drop(t: number, place: number, def: any): number?
	local left = (def.Medal[place] - t) / def.Drop
	return if left > 1 then nil else math.max(0, left) ^ 0.7
end

function RaceCut.Judge(t: number, places: { [number]: boolean }, def: any): (number, number, number, string, boolean)
	local J = def.Judge
	local x, y, z, last = nil :: number?, 0, J.Behind, nil :: number?
	for place = #def.Medal, 1, -1 do -- do 3º para o 1º, como as medalhas
		if places[place] then
			local at, step = def.Medal[place], def.Steps[place]
			if x and last then
				x += (step[1] - x) * smooth((t - last - 0.04) / (at - last - 0.08))
			else
				x = step[1]
			end
			y = math.max(y, (step[2] + J.Above) * (1 - ((t - at) / J.Hop) ^ 2))
			last = at
		end
	end
	if not (x and last) then -- ninguém no pódio: ela já está no lugar dela
		return J.Side[1], 0, J.Side[2], "Wait", true
	end
	-- a última já foi: dois pulinhos até o lugar dela
	local go = math.clamp((t - last - J.Hop) / J.Go, 0, 1)
	y += math.abs(math.sin(go * 2 * math.pi)) * 1.1
	local pose = if t < last - def.Drop - 0.1 and y <= 0 then "Wait" else "Cheer"
	-- por fora do último degrau: primeiro para o lado, depois para a frente
	return x + (J.Side[1] - x) * smooth(go / 0.7), y, z + (J.Side[2] - z) * smooth((go - 0.56) / 0.44), pose, go >= 1
end

return RaceCut
