--[[
	DogMoves: como cada cachorro da casa se mexe (Config.HomeGuards; as juntas de cada um no Shared/DogLook). Puro: só CFrame e Vector3 (o Lune testa com o
	@lune/roblox). Uma pose é uma lista de números (graus, studs e partes de 0 a 1), que mistura fácil; Frames diz para onde vai cada rótulo do modelo.
	O nível é a posição no DogLook.Rigs: 1 a 5 são os cinco de sempre, 6 a 10 os visuais raros (com asa, auréola ou anel).
	Quem desenha: HomeDogs. Tudo no quadro do modelo: a origem no chão, no meio das patas, o focinho para -Z, a esquerda dele em -X.
	  • DogMoves.Pose(nível, estado, t, extra?) -> Pose   t = segundos neste estado; os estados são os do HomeGuardRules, mais "box" (pulando da caixa).
	      extra = { Clock = o relógio (respirar, piscar), Phase = o passo (radianos: Stride), Left = quanto falta (s) para acabar o tombo ou o carinho }
	  • DogMoves.Mix(a, b, w) -> Pose                     0 = a, 1 = b
	  • DogMoves.Frames(nível, pose) -> { [rótulo] = CFrame }
	  • DogMoves.Stride(nível, estado, andou, velocidade) -> número   quanto o passo avança com `andou` studs (rápido, ele dá passos maiores)
	  • DogMoves.Barks(t) -> número                       quantos latidos já soaram neste estado (o som e o pulinho andam juntos)
	  • DogMoves.Mouth(nível, frames) -> CFrame           onde os dentes seguram (o pedaço da calça); DogMoves.Crown = o alto da cabeça (as figurinhas)
]]

local DogLook = require(script.Parent.DogLook)

local DogMoves = {}

export type Pose = { [string]: number }
export type Extra = { Clock: number?, Phase: number?, Left: number? }

local PI2 = math.pi * 2

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

-- sobe e desce entre a e b
local function bump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

-- um número entre 0 e 1 que parece sorteado, sempre o mesmo para o mesmo n
local function dice(n: number): number
	local v = math.sin(n * 127.1 + 11.7) * 43758.5453
	return v - math.floor(v)
end

-- em pé, parado: de onde todas as outras partem. Lids = o quanto os olhos estão abertos; Jaw = a boca; Ears = -1 baixas, 1 em pé; Leg* = a pata (graus, +
-- = para a frente); Tail* = o rabo (Up = sobe); Loose = a peça solta (0 a 1: o vento). L e R = as cabeças do lado do Três-Cabeças. Só os raros usam:
-- Wing = as asas (0 dobradas, 1 abertas) e Aro = a auréola que balança ou o anel que gira (graus)
local BASE: Pose = {
	X = 0, Y = 0, Z = 0, Pitch = 0, Yaw = 0, Roll = 0, HeadX = 0, HeadY = 0, HeadZ = 0, Jaw = 0, Lids = 1, Ears = 0, TailUp = 0, TailY = 0, FE = 0, FD = 0, TE = 0, TD = 0, Loose = 0, Wing = 0,
	Aro = 0, LX = -6, LY = 0, LZ = 6, LJaw = 0, LLids = 0.45, RX = 4, RY = 0, RZ = -10, RJaw = 0.5, RLids = 1,
}
DogMoves.Keys = BASE

function DogMoves.Mix(a: Pose, b: Pose, w: number): Pose
	local out: Pose = {}
	for key in BASE do
		out[key] = a[key] + (b[key] - a[key]) * w
	end
	out.Aro = a.Aro + ((b.Aro - a.Aro + 180) % 360 - 180) * w -- o anel vai pelo lado mais curto
	return out
end

local function with(changes: Pose): Pose
	local pose = table.clone(BASE)
	for key, value in changes do
		pose[key] = value
	end
	return pose
end

-- pisca de vez em quando (0 = fechado agora)
local function blink(clock: number, seed: number): number
	local n = math.floor(clock / 2.7 + seed)
	local at = (clock / 2.7 + seed - n) * 2.7
	return 1 - bump(at, 0.4 + dice(n) * 1.6, 0.56 + dice(n) * 1.6)
end

-- deitado: a barriga no chão e as quatro patas para a frente
local function lying(level: number): Pose
	local rig = DogLook.Rigs[level]
	local front, hind = rig.Fold[1], rig.Fold[2]
	return with({ Y = -rig.Lie, FE = front, FD = front, TE = hind, TD = hind })
end

-- de barriga para cima, com o corpo rolado k (0 em pé, 1 virado) e um pulinho no meio do giro (quem tem asa ou anel pula mais alto, para não raspar)
local function belly(level: number, k: number): Pose
	local rig = DogLook.Rigs[level]
	local hop = if rig.Wing or rig.Aro then 1.8 else 0.7
	return with({ Roll = 180 * k, Pitch = rig.Tip * k, Y = rig.Flip * k + hop * math.sin(math.pi * k) })
end

-- quem tem anel de planeta não deita no chão: flutua, subindo e descendo devagar
local function float(level: number, clock: number): number
	local aro = DogLook.Rigs[level].Aro
	return if aro and aro.Spin then 0.08 * math.sin(clock * 1.4) else 0
end

---------------------------------------------------------------------
-- Os latidos: duas, uma pausa, três...
---------------------------------------------------------------------

local BURST = { 0.05, 0.36, 1.15, 1.42, 1.69 } -- as horas de cada latido dentro de uma volta
local LOOP = 2.5

function DogMoves.Barks(t: number): number
	if t < 0 then
		return 0
	end
	local loops = math.floor(t / LOOP)
	local count = loops * #BURST
	for _, at in BURST do
		if t - loops * LOOP >= at then
			count += 1
		end
	end
	return count
end

-- 0 a 1: o quanto ele está no meio de um latido
local function barking(t: number): number
	local u, k = t % LOOP, 0
	for _, at in BURST do
		k = math.max(k, bump(u, at, at + 0.22))
	end
	return k
end

---------------------------------------------------------------------
-- O que ele faz
---------------------------------------------------------------------

local ACTS: { [string]: (level: number, t: number, e: { Clock: number, Phase: number, Left: number }) -> Pose } = {}

-- deitado na porta de casa, acordado: respira, olha a rua, abana o rabo de vez em quando
function ACTS.home(level, _t, e)
	local pose, c = lying(level), e.Clock
	local n = math.floor(c / 3.1)
	local from, to = (dice(n) - 0.5) * 70, (dice(n + 1) - 0.5) * 70
	pose.HeadY = from + (to - from) * smooth(ramp(c / 3.1 - n, 0.62, 0.8))
	pose.HeadX = 6 + 3 * math.sin(c * 1.7)
	pose.Y += 0.03 * math.sin(c * 2.2) + float(level, c)
	pose.Lids = blink(c, 0.3) * 0.92
	pose.Ears = 0.35 * bump(c / 3.1 - n, 0.62, 0.9)
	pose.TailY = if dice(n + 40) > 0.5 then 26 * math.sin(c * 9) * bump(c / 3.1 - n, 0.1, 0.55) else 0
	pose.TailUp = -20
	pose.Wing = if dice(n + 17) > 0.6 then 0.2 * bump(c / 3.1 - n, 0.1, 0.4) * math.abs(math.sin(c * 13)) else 0 -- ajeita as asas
	pose.LX, pose.LLids, pose.LZ = -14 + 3 * math.sin(c * 1.1), 0.25, 12
	pose.RY, pose.RJaw, pose.RLids = 24 * math.sin(c * 0.9), 0.5 + 0.2 * math.sin(c * 4), blink(c, 0.8)
	return pose
end

-- dormindo: a cabeça nas patas, o corpo sobe e desce, e a pata corre no sonho
function ACTS.sleep(level, t, e)
	local pose, c = lying(level), e.Clock
	local k, breath = smooth(ramp(t, 0, 1.4)), math.sin(c * 1.5)
	pose.HeadX, pose.HeadZ, pose.Lids = -24 * k + 2 * breath, 9 * k, 1 - k
	pose.Y += 0.05 * breath + float(level, c)
	pose.Pitch = 0.8 * breath
	pose.TailUp = -34 * k
	pose.Wing = 0.03 * (1 + breath) * k
	pose.Ears = -0.5 * k + 0.5 * bump(c % 6.5, 5.6, 5.9)
	local dream = bump(c % 9, 6, 8) * math.sin(c * 17)
	pose.FE, pose.TD = pose.FE + 7 * dream, pose.TD + 9 * dream
	pose.LX, pose.LLids, pose.LZ, pose.LJaw = -26 * k, 0.45 * (1 - k), 14 * k, 0.12 * (1 + breath) * k
	pose.RX, pose.RLids, pose.RZ, pose.RJaw = -22 * k, 1 - k, -14 * k, 0.5 - 0.3 * k
	return pose
end

-- rosnando: abaixa a frente, mostra os dentes e treme
function ACTS.warn(_level, t, e)
	local k = smooth(ramp(t, 0, 0.18))
	local shake = math.sin(e.Clock * 58) * k
	return with({
		Y = -0.16 * k, Pitch = -8 * k, X = 0.015 * shake, HeadX = -5 * k + shake, HeadZ = 1.4 * shake, Jaw = 0.36 * k + 0.05 * shake, Lids = 1 - 0.42 * k,
		Ears = -0.9 * k, TailUp = 26 * k, TailY = 3 * shake, FE = 13 * k, FD = 20 * k, TE = -10 * k, TD = -16 * k, Wing = 0.5 * k + 0.03 * shake,
		LX = 2 * k, LZ = 6 - 6 * k, LJaw = 0.4 * k, LLids = 0.45 + 0.55 * k, RX = 2, RZ = -10 + 10 * k, RJaw = 0.5 - 0.1 * k,
	})
end

-- correndo de verdade: as da frente juntas, as de trás juntas, e o corpo de gangorra
function ACTS.chase(_level, _t, e)
	local p = e.Phase
	local a, b = math.sin(p), math.sin(p + 2.5)
	return with({
		Y = 0.22 * math.max(0, math.sin(p + 0.8)) + 0.04, Pitch = 9 * math.cos(p + 0.4), HeadX = 4 - 7 * math.cos(p + 0.4), Jaw = 0.5 + 0.2 * a, Ears = -0.35 + 0.65 * math.sin(p + 1), TailUp = 24,
		TailY = 10 * math.sin(p * 0.5), FE = 50 * a + 6, FD = 50 * math.sin(p - 0.45) + 6, TE = 50 * b, TD = 50 * math.sin(p + 2.05), Loose = 0.85 + 0.15 * a,
		Wing = 0.58 + 0.42 * a,
		LX = 3 * a, LZ = 2, LJaw = 0.3 + 0.2 * b, LLids = 0.85, RX = 6 + 5 * b, RZ = -6 + 6 * a, RJaw = 0.8,
	})
end

-- voltando para casa todo prosa: trote de patas cruzadas, cabeça alta
function ACTS.back(_level, _t, e)
	local p = e.Phase
	local a = math.sin(p)
	return with({
		Y = 0.07 * math.abs(math.cos(p)), Pitch = 1.5, Roll = 2 * a, HeadX = 9 + 3 * math.cos(p * 2), Jaw = 0.28, Ears = 0.25 * math.cos(p * 2), TailUp = 34, TailY = 24 * a, FE = 27 * a, TD = 27 * a,
		FD = -27 * a, TE = -27 * a, Loose = 0.3 + 0.1 * a, Lids = blink(e.Clock, 0.3), LX = -4 + 4 * a, LLids = 0.4, RY = 16 * math.sin(p * 0.5), RJaw = 0.7,
		Wing = 0.1 + 0.08 * math.cos(p * 2),
	})
end

-- pendurado na calça: o corpo arrastado para trás, sacudindo a cabeça de um lado para o outro
function ACTS.hold(_level, t, e)
	local k = smooth(ramp(t, 0, 0.12))
	local s = math.sin(t * 25)
	return with({
		Pitch = 17 * k, Y = 0.28 * k, Z = 0.3 * k, Yaw = 13 * s * k, Roll = 5 * s * k, HeadX = 9 * k, HeadY = 11 * math.sin(t * 25 + 0.9) * k, HeadZ = 9 * s * k, Jaw = 0.1, Lids = 0.55 + 0.45 * (1 - k),
		Ears = 0.8 * math.sin(t * 25 + 1.6) * k, TailUp = 30, TailY = 30 * math.sin(e.Clock * 21), FE = 34 * k + 6 * s, FD = 34 * k - 6 * s, TE = 24 * k, TD = 17 * k, Loose = 0.5 + 0.4 * s,
		LX = 10 * k, LY = -14 * k, LJaw = 0.6 * k, LLids = 1, RX = 12 * k, RY = 14 * s, RJaw = 0.9, Wing = (0.6 + 0.4 * s) * k,
	})
end

-- a pessoa saiu: em pé, atento, procurando para os lados
function ACTS.look(_level, t, e)
	return with({
		HeadY = 38 * math.sin(t * 2.1), HeadX = 5, Ears = 0.8, TailUp = 22, TailY = 5 * math.sin(t * 3), Lids = blink(e.Clock, 0.3), Jaw = 0.12 + 0.1 * math.sin(t * 9), Y = 0.02 * math.sin(t * 5),
		LX = 0, LY = 24 * math.sin(t * 1.7 + 1), LLids = 0.8, RY = 30 * math.sin(t * 2.6 + 2), RJaw = 0.6, Wing = 0.12 + 0.05 * math.sin(t * 3),
	})
end

-- latindo no portão: cada latido levanta a frente do chão
function ACTS.bark(level, t, e)
	local moving = e.Phase
	if e.Left < 0 then -- ainda correndo até o portão
		return ACTS.chase(level, t, e)
	end
	local k = barking(t)
	return with({
		Pitch = 9 * k, Y = 0.2 * k, HeadX = 4 + 13 * k, Jaw = 0.08 + 0.92 * k, Ears = 0.3 + 0.7 * k, TailUp = 26, TailY = 15 * math.sin(e.Clock * 12),
		FE = 5 + 17 * k, FD = 5 + 12 * k, TE = -6 * k, TD = -6 * k, Loose = 0.3 * k, Wing = 0.2 + 0.8 * k, Yaw = 2 * math.sin(moving + t * 3),
		LX = -4 + 8 * k, LJaw = 0.6 * k, LLids = 0.55 + 0.4 * k, RX = 4 + 16 * barking(t - 0.12), RJaw = 0.3 + 0.7 * barking(t - 0.12),
	})
end

-- tomou pancada demais: dá a cambalhota e fica de patas para o ar, tonto; no fim desvira e se sacode
function ACTS.down(level, t, e)
	local up = 1 - smooth(ramp(e.Left, 0.35, 0.95)) -- desvirando
	local k = smooth(ramp(t, 0, 0.42)) * (1 - up)
	local pose, c = belly(level, k), e.Clock
	local loll = k * math.sin(c * 2.6)
	pose.HeadX, pose.HeadY, pose.HeadZ = -(DogLook.Rigs[level].Belly or DogLook.Belly) * k, 9 * loll, 10 * loll
	pose.Jaw, pose.Lids, pose.Ears = 0.75 * k, 1 - 0.62 * k, -0.4 * k
	pose.FE, pose.FD = 14 * k + 9 * loll, -16 * k + 6 * k * math.sin(c * 7)
	pose.TE, pose.TD = -14 * k - 8 * loll, 15 * k + 9 * bump(c % 1.7, 0, 0.4) * k
	pose.TailUp = DogLook.Rigs[level].Flat * k
	pose.Wing = (0.95 + 0.05 * math.sin(c * 7)) * smooth(ramp(k, 0.7, 1)) -- só abre depois de rolar: no meio do giro ela entraria na grama
	pose.LX, pose.LJaw, pose.LLids, pose.LZ = -DogLook.Belly * k, 0.5 * k, 0.45 - 0.4 * k, 6 + 14 * loll
	pose.RX, pose.RJaw, pose.RLids, pose.RZ = 4 - (DogLook.Belly + 4) * k, 0.5 + 0.4 * k, 1 - 0.5 * k, -10 - 12 * loll
	local wet = bump(e.Left, 0, 0.36) -- a sacudida
	pose.Roll += 13 * wet * math.sin(c * 42)
	pose.HeadZ += 16 * wet * math.sin(c * 42 + 0.8)
	return pose
end

-- pisou na casca de banana: gira de barriga no chão, com as patas abertas (quem tem a perna mais comprida abre mais, para ela não entrar na grama)
function ACTS.slip(level, t, e)
	local rig = DogLook.Rigs[level]
	local k = smooth(ramp(t, 0, 0.16))
	local spin = 1 - (1 - ramp(t, 0, 0.9)) ^ 2
	return with({
		Y = -rig.Lie * k + 0.5 * bump(t, 0, 0.3), Yaw = 540 * spin, Pitch = -6 * bump(t, 0, 0.3), HeadX = 10 * k, Jaw = 0.7 * k, Lids = 1, Ears = bump(t, 0, 0.8),
		FE = math.max(84, rig.Fold[1]) * k, FD = math.max(74, rig.Fold[1] - 10) * k, TE = -math.max(78, rig.Fold[2] - 7) * k, TD = -math.max(72, rig.Fold[2] - 13) * k,
		TailUp = 30 * k, TailY = 20 * math.sin(e.Clock * 14) * (1 - spin), Wing = k, LJaw = 0.6 * k, LLids = 1, RJaw = 1,
	})
end

-- o carinho do dono: rola de barriga para cima, se contorce e a perna bate sozinha
function ACTS.pet(level, t, e)
	local up = 1 - smooth(ramp(e.Left, 0, 0.45))
	local k = smooth(ramp(t, 0.1, 0.55)) * (1 - up)
	local pose, c = belly(level, k), e.Clock
	local wave = math.sin(c * 6.2)
	pose.Yaw = 8 * wave * k
	pose.HeadX, pose.HeadY = -(DogLook.Rigs[level].Belly or DogLook.Belly) * k, 12 * wave * k
	pose.Jaw, pose.Lids, pose.Ears = 0.7 * k, 1 - 0.92 * k, 0.3 * wave * k
	pose.TailY, pose.TailUp = 38 * math.sin(c * 17), 12 * (1 - k) + DogLook.Rigs[level].Flat * k
	pose.Wing = (0.92 + 0.08 * wave) * smooth(ramp(k, 0.7, 1))
	pose.FE, pose.FD = (-22 + 8 * wave) * k, (-22 - 8 * wave) * k
	pose.TE, pose.TD = -12 * k, (6 + 24 * math.sin(c * 31)) * k
	pose.LX, pose.LLids, pose.LJaw, pose.LZ = -DogLook.Belly * k, 0.45 - 0.4 * k, 0.4 * k, 6 + 8 * wave * k
	pose.RX, pose.RLids, pose.RJaw, pose.RZ = 4 - (DogLook.Belly + 4) * k, 1 - 0.9 * k, 0.9, -10 + 10 * wave * k
	return pose
end

-- a chegada: pula da caixa (quem leva o corpo no ar é o HomeDogs), cai, late feliz e abana o rabo
function ACTS.box(_level, t, e)
	local fly = bump(t, 0, 0.62)
	local land = bump(t, 0.6, 0.86)
	local glad = ramp(t, 0.86, 1)
	return with({
		Pitch = 16 * bump(t, 0, 0.3) - 14 * bump(t, 0.3, 0.62), Y = -0.22 * land + 0.16 * glad * math.abs(math.sin(e.Clock * 9)), HeadX = 10, Jaw = 0.45 + 0.45 * glad * math.abs(math.sin(e.Clock * 9)),
		Ears = fly - 0.5 * land, TailUp = 30, TailY = 36 * math.sin(e.Clock * 16), FE = 42 * fly - 8 * land, FD = 46 * fly - 8 * land, TE = -44 * fly + 8 * land, TD = -40 * fly + 8 * land,
		Loose = 0.7 * fly, Wing = math.max(fly, 0.6 * glad * math.abs(math.sin(e.Clock * 9))), LLids = 0.8, LJaw = 0.4, RJaw = 0.9,
	})
end

function DogMoves.Pose(level: number, state: string, t: number, extra: Extra?): Pose
	local e = extra or {}
	local act = ACTS[state] or ACTS.home
	local clock = e.Clock or t
	local pose = act(level, math.max(0, t), { Clock = clock, Phase = e.Phase or 0, Left = if e.Left then e.Left else math.huge })
	pose.Aro = DogMoves.Aro(level, pose, clock)
	return pose
end

-- o anel gira devagar, sempre; a auréola balança, atrasada da cabeça, e deita para trás no vento da corrida
function DogMoves.Aro(level: number, pose: Pose, clock: number): number
	local aro = DogLook.Rigs[level].Aro
	if not aro then
		return 0
	end
	return if aro.Spin then clock * 40 % 360 else 6 * math.sin(clock * 2.1) - math.clamp(0.3 * pose.HeadX, -10, 10) + 12 * pose.Loose
end

local STEP = { chase = 1.75, bark = 1.75, back = 1.15 } -- o passo, em comprimentos do corpo
local STEPS = 4.6 -- voltas da perna por segundo, no máximo: mais que isto a tela não mostra
local HALO = 1.5 -- de barriga para cima, a auréola fica a esta altura do focinho (studs)
local LIDS = { DogLook.Lids, 0 } -- a pálpebra de quem não diz outra coisa: abre para cima (graus), sem virar para o nariz

function DogMoves.Stride(level: number, state: string, run: number, speed: number): number
	return run / math.max(DogLook.Rigs[level].Long * (STEP[state] or 1.15), speed / STEPS) * PI2
end

---------------------------------------------------------------------
-- Para onde vai cada peça
---------------------------------------------------------------------

local function turn(at: { number }, x: number, y: number, z: number): CFrame
	local p = CFrame.new(at[1], at[2], at[3])
	return p * CFrame.fromEulerAnglesYXZ(math.rad(x), math.rad(y), math.rad(z)) * p:Inverse()
end

-- a asa de um lado (1 = a direita, -1 = a esquerda, que é o espelho): do lugar em que foi desenhada, dobrada, até aberta; de costas para o chão ela deita
-- na grama em vez de entrar nela
local function wing(rig: any, side: number, pose: Pose): CFrame
	local at = rig.Joints[if side > 0 then "AsaD" else "AsaE"]
	local open, floor = rig.Wing.Open, rig.Wing.Floor
	local p, down = CFrame.new(at[1], at[2], at[3]), math.clamp(math.abs(pose.Roll) / 180, 0, 1)
	return p
		* CFrame.fromAxisAngle(Vector3.new(open[1], side * open[2], side * open[3]), math.rad(open[4] * pose.Wing * (1 - down)))
		* CFrame.fromAxisAngle(Vector3.new(floor[1], side * floor[2], side * floor[3]), math.rad(floor[4] * pose.Wing * down))
		* p:Inverse()
end

-- a auréola ou o anel. De barriga para cima, a auréola não vai para dentro da grama com a cabeça: fica no ar, em cima do focinho
local function halo(rig: any, on: CFrame, pose: Pose): CFrame
	local at, aro = rig.Joints.Aro, rig.Aro
	local p = CFrame.new(at[1], at[2], at[3])
	local turned = CFrame.fromAxisAngle(Vector3.new(aro.Axis[1], aro.Axis[2], aro.Axis[3]), math.rad(pose.Aro))
	local now, down = on * p * turned, math.clamp(math.abs(pose.Roll) / 180, 0, 1)
	if down > 0 and not aro.Spin then
		local neck, teeth = rig.Joints.Cabeca, rig.Teeth
		local over = (on * CFrame.new(0, teeth[2], (neck[3] + teeth[3]) / 2)).Position
		now = now:Lerp(CFrame.new(over.X, over.Y + HALO, over.Z) * turned, down)
	end
	return now * p:Inverse()
end

function DogMoves.Frames(level: number, pose: Pose): { [string]: CFrame }
	local rig = DogLook.Rigs[level]
	local j = rig.Joints
	local out: { [string]: CFrame } = {}
	local body = CFrame.new(pose.X, pose.Y, pose.Z) * turn(j.Corpo, pose.Pitch, pose.Yaw, pose.Roll)
	out.Corpo = body
	local head = body * turn(j.Cabeca, pose.HeadX, pose.HeadY, pose.HeadZ)
	out.Cabeca = head
	out.Boca = head * turn(j.Boca, -DogLook.Jaw * pose.Jaw, 0, 0)
	local lids, open = rig.Lids or LIDS, math.clamp(pose.Lids, 0, 1)
	out.OlhoE, out.OlhoD = head * turn(j.OlhoE, lids[1] * open, -lids[2] * open, 0), head * turn(j.OlhoD, lids[1] * open, lids[2] * open, 0)
	for _, side in { "OrelhaE", "OrelhaD" } do
		local ear = rig.Ears[side]
		local a = ear[4] * pose.Ears
		out[side] = head * turn(j[side], ear[1] * a, ear[2] * a, ear[3] * a)
	end
	out.Rabo = body * turn(j.Rabo, -pose.TailUp, pose.TailY, 0)
	out.PataFE, out.PataFD = body * turn(j.PataFE, pose.FE, 0, 0), body * turn(j.PataFD, pose.FD, 0, 0)
	out.PataTE, out.PataTD = body * turn(j.PataTE, pose.TE, 0, 0), body * turn(j.PataTD, pose.TD, 0, 0)
	if j.CabecaE then
		local left, right = body * turn(j.CabecaE, pose.LX, pose.LY, pose.LZ), body * turn(j.CabecaD, pose.RX, pose.RY, pose.RZ)
		out.CabecaE, out.CabecaD = left, right
		out.BocaE, out.BocaD = left * turn(j.BocaE, -DogLook.Jaw * pose.LJaw, 0, 0), right * turn(j.BocaD, -DogLook.Jaw * pose.RJaw, 0, 0)
		out.OlhosE, out.OlhosD = left * turn(j.OlhosE, DogLook.Lids * pose.LLids, 0, 0), right * turn(j.OlhosD, DogLook.Lids * pose.RLids, 0, 0)
	end
	if rig.Wing then
		out.AsaE, out.AsaD = body * wing(rig, -1, pose), body * wing(rig, 1, pose)
	end
	if rig.Aro then
		out.Aro = halo(rig, out[rig.Aro.On], pose)
	end
	local loose = rig.Loose
	out.Solto = out[loose.On] * turn(j.Solto, loose.X * pose.Loose, loose.Y * pose.Loose, loose.Z * pose.Loose)
	return out
end

function DogMoves.Mouth(level: number, frames: { [string]: CFrame }): CFrame
	local at = DogLook.Rigs[level].Teeth
	return frames.Cabeca * CFrame.new(at[1], at[2], at[3])
end

function DogMoves.Crown(level: number, frames: { [string]: CFrame }): Vector3
	local at = DogLook.Rigs[level].Crown
	return (frames.Cabeca * CFrame.new(at[1], at[2], at[3])).Position
end

return DogMoves
