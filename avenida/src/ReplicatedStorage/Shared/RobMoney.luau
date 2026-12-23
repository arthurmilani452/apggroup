--[[
	RobMoney: tudo o que voa na cena do roubo (as notas, as moedas, as faíscas, o confete e os números do aparelho), em cada instante. Puro: só
	CFrame e Vector3; o mesmo instante dá sempre o mesmo desenho. Quem desenha: o RobberyFX, no jogo, e as fotos de estudo (tools/preview/roubo).
	Uma cena (Shared/RobActs) diz:
	  Money = { Bills, Coins, Confetti, Up? }     quanto sai no estouro (Up = a força para cima; 1 = quase no teto da loja)
	  Mouth = { x, y, z, giro, meia largura, chuva? }     de onde sai, no quadro do caixa (que pode estar no ar); -Z = para onde voa; chuva = só cai
	E as batidas dela (Beats) fazem voar:
	  Burst = o estouro; Pour = um punhado (a força diz quanto); Pull = as notas que vão da gaveta para o saco; Spark = faíscas da ferramenta (ou
	  do lugar da batida); Key = um número verde que sobe do aparelho
	  • RobMoney.Plan(act, rig, hold, casa) -> batidas com o lugar de onde cada coisa sai (uma vez só, no começo da cena)
	  • RobMoney.Flying(act, batidas, agora) -> { Bills = { CFrame }, Coins = { CFrame }, Confetti = { { CFrame, cor } }, Sparks = { { Vector3, tamanho } }, Keys = { { Vector3, número, idade } } }
	  • RobMoney.Torch(act, instante, hold, casaDoCaixa) -> { { Vector3, tamanho } }       as faíscas do maçarico
	  • RobMoney.Disc(act, idade) -> CFrame                                                a tampa cortada, caindo (no quadro do caixa)
]]

local RobPose = require(script.Parent.RobPose)

local RobMoney = {}

RobMoney.Bill = { 1.15, 0.05, 0.58 } -- studs
RobMoney.Coin = { 0.08, 0.42, 0.42 }
RobMoney.Bit = { 0.3, 0.04, 0.2 } -- o confete
RobMoney.Colors = { { 255, 92, 122 }, { 255, 200, 61 }, { 61, 217, 143 }, { 77, 166, 255 }, { 178, 122, 255 } } -- do confete
RobMoney.StreamTime = 0.42 -- quanto a nota que vai para o saco fica no ar (s)
RobMoney.KeyTime = 0.6

export type Beat = { t: number, kind: string, power: number, at: { number }?, from: CFrame?, to: Vector3? }
export type Flying = {
	Bills: { CFrame },
	Coins: { CFrame },
	Confetti: { { any } },
	Sparks: { { any } },
	Keys: { { any } },
}

local DEFAULT = { Bills = 34, Coins = 18, Confetti = 0, Up = 1 }

local function hash(i: number, k: number): number -- de 0 a 1, sempre o mesmo para o mesmo par
	local v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
	return v - math.floor(v)
end

function RobMoney.Plan(act: any, rig: any, hold: number, home: CFrame): { Beat }
	local beats = RobPose.Beats(act, hold) :: { Beat }
	for _, b in beats do
		if b.kind ~= "Burst" and b.kind ~= "Pour" and b.kind ~= "Pull" and b.kind ~= "Spark" and b.kind ~= "Key" then
			continue
		end
		local after = if b.t >= hold then b.t - hold else nil
		local phase, t = RobPose.At(act, b.t, hold, after)
		local state = RobPose.Solve(act, rig, phase, t, home, { Progress = RobPose.Progress(act, b.t, hold, after) })
		if b.kind == "Pull" then -- da mão que está na gaveta (ou do meio das duas) para a boca do saco, onde ele estiver na hora de cair
			local R, L = state.Palms.R.Position, state.Palms.L.Position
			b.from = CFrame.new(if state.Holding.R and state.Holding.L then R:Lerp(L, 0.5) elseif state.Holding.L then L else R)
			local nextPhase, nextT = RobPose.At(act, b.t, hold, (after or 0) + RobMoney.StreamTime * 0.7)
			local later = RobPose.Solve(act, rig, nextPhase, nextT, home)
			b.to = (later.BagAt * CFrame.new(0, 1.8 * later.Bag, 0)).Position
		elseif b.at then
			b.from = state.Lift * CFrame.new(b.at[1], b.at[2], b.at[3])
		elseif b.kind == "Spark" or b.kind == "Key" then
			b.from = CFrame.new(state.Tip or state.Palms.R.Position)
		else
			b.from = RobPose.Mouth(act, state)
		end
	end
	return beats
end

-- a nota i do estouro: para cima e para a frente, perde força e desce dançando (rain = sai de cabeça para baixo: só cai)
local function bill(i: number, age: number, from: CFrame, wide: number, rain: any, power: number): CFrame
	local side, up, out = (hash(i, 1) - 0.5) * 2, hash(i, 2), hash(i, 3)
	local glide = (1 - math.exp(-2.1 * age)) / 2.1
	local fall = 9 * math.max(0, age - 0.12) ^ 1.6
	local sway = math.sin(age * (5 + 3 * hash(i, 4)) + 6.28 * hash(i, 5)) * math.min(1, age * 1.4) * 0.45
	local at
	if rain then
		at = Vector3.new(side * wide + side * 3 * glide + sway, -(1.5 + 3 * up) * glide - fall * 0.8, (out - 0.5) * (1.4 + 4 * glide) + sway * 0.5)
	else
		at = Vector3.new(side * wide + side * 4.6 * wide * glide + sway, (13 + 15 * up) * power * glide - fall, -(0.5 + 8 * out) * glide + sway * 0.5)
	end
	local spin = age * (4 + 7 * hash(i, 6))
	return from * CFrame.new(at) * CFrame.Angles(spin + 6.28 * hash(i, 7), spin * 0.6 + 6.28 * hash(i, 8), math.sin(spin) * 0.7)
end

local function coin(i: number, age: number, from: CFrame, wide: number, rain: any, power: number): CFrame
	local side, up, out = (hash(i, 11) - 0.5) * 2, hash(i, 12), hash(i, 13)
	local at = Vector3.new(side * wide + side * 2.1 * wide * age, (if rain then -1 else (8 + 9 * up) * power) * age - 21 * age * age, -(2 + 8 * out) * age * (if rain then 0.2 else 1))
	return from * CFrame.new(at) * CFrame.Angles(age * 14 * (0.5 + hash(i, 14)), 6.28 * hash(i, 15), age * 9)
end

-- a nota que voa de um ponto (a gaveta) para outro (a boca do saco)
local function stream(i: number, age: number, from: Vector3, to: Vector3): CFrame
	local u = math.clamp(age / RobMoney.StreamTime, 0, 1)
	local w = u * u * (3 - 2 * u)
	local loose = 4 * u * (1 - u)
	local at = from:Lerp(to, w) + Vector3.new((hash(i, 21) - 0.5) * 1.3 * loose, (0.7 + 1.1 * hash(i, 22)) * loose, (hash(i, 23) - 0.5) * 1.3 * loose)
	return CFrame.new(at) * CFrame.Angles(u * 7 + 6.28 * hash(i, 24), u * 5 + 6.28 * hash(i, 25), u * 4)
end

-- a faísca i: sai do ponto para todo lado e cai
local function spark(i: number, age: number, from: Vector3, power: number): Vector3
	local a, up, far = 6.28 * hash(i, 31), hash(i, 32), 0.4 + hash(i, 33)
	return from + Vector3.new(math.cos(a) * far * 6 * age, (2 + 7 * up) * age - 16 * age * age, math.sin(a) * far * 6 * age) * power
end

function RobMoney.Flying(act: any, beats: { Beat }, now: number): Flying
	local out: Flying = { Bills = {}, Coins = {}, Confetti = {}, Sparks = {}, Keys = {} }
	local money = act.Money or DEFAULT
	local mouth = act.Mouth
	local wide, rain, up = mouth[5] or 1, mouth[6], money.Up or 1
	for k, b in beats do
		local age = now - b.t
		if age < 0 or age > 1.6 or not b.from then
			continue
		end
		local base = k * 50 -- cada batida com o seu sorteio
		if b.kind == "Burst" or b.kind == "Pour" then
			local share = if b.kind == "Burst" then 1 else b.power * 0.2
			for i = 1, math.ceil((money.Bills or 0) * share) do
				if age < 0.95 + (i % 5) * 0.1 then
					table.insert(out.Bills, bill(base + i, age, b.from, wide, rain, up))
				end
			end
			for i = 1, math.ceil((money.Coins or 0) * share) do
				if age < 0.95 then
					table.insert(out.Coins, coin(base + i, age, b.from, wide, rain, up))
				end
			end
			for i = 1, math.ceil((money.Confetti or 0) * share) do
				if age < 1.2 + (i % 4) * 0.1 then
					table.insert(out.Confetti, { bill(base + 100 + i, age, b.from, wide * 1.3, rain, up * 1.1), (i % #RobMoney.Colors) + 1 })
				end
			end
		elseif b.kind == "Pull" then
			for i = 1, math.ceil(4 * b.power) do
				local late = age - (i - 1) * 0.035
				if late >= 0 and late < RobMoney.StreamTime then
					table.insert(out.Bills, stream(base + i, late, b.from.Position, b.to :: Vector3))
				end
			end
		elseif b.kind == "Spark" then
			for i = 1, math.ceil(9 * b.power) do
				local life = 0.28 + 0.22 * hash(base + i, 34)
				if age < life then
					table.insert(out.Sparks, { spark(base + i, age, b.from.Position, 0.7 + 0.3 * b.power), 0.2 * (1 - age / life) + 0.05 })
				end
			end
		elseif b.kind == "Key" and age < RobMoney.KeyTime then
			table.insert(out.Keys, { b.from.Position + Vector3.new((hash(base, 41) - 0.5) * 1.6, 0.4 + 2.2 * age, (hash(base, 42) - 0.5) * 0.6), math.floor(hash(base, 43) * 10), age })
		end
	end
	return out
end

local SLICE = 0.045 -- uma faísca nova do maçarico a cada tanto

function RobMoney.Torch(act: any, now: number, hold: number, C: CFrame): { { any } }
	local out = {}
	local last = math.floor(now / SLICE)
	for s = math.max(0, last - 9), last do
		local born = s * SLICE
		local phase = RobPose.At(act, born, hold)
		if phase ~= "Work" and phase ~= "WorkB" then
			continue
		end
		local from = (C * RobPose.CutAt(act, RobPose.Progress(act, born, hold))).Position
		for j = 1, 2 do
			local age, life = now - born, 0.22 + 0.18 * hash(s * 2 + j, 51)
			if age < life then
				table.insert(out, { spark(s * 2 + j, age, from, 0.9), 0.16 * (1 - age / life) + 0.05 })
			end
		end
	end
	return out
end

-- a tampa cortada: salta da parede, cai no balcão de pé, roda e deita
function RobMoney.Disc(act: any, age: number): CFrame
	local cut = act.Cut
	local side = if cut[1] > 0 then 1 else -1
	local u = math.clamp(age / 0.55, 0, 1)
	local floor = -0.1 + 0.12
	local fall = if u < 1 then cut[2] + 2.2 * age - (cut[2] - floor + 2.2 * 0.55) * u * u else floor
	return CFrame.new(cut[1] + side * (0.15 + 2.6 * u), math.max(floor, fall), cut[3]) * CFrame.Angles(0, 0, side * math.rad(-90 * u - 360 * u * (1 - u)))
end

return RobMoney
