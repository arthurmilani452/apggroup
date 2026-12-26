--[[
	GiftActs: a entrega do presente (Config.Gifts). O pombo-correio chega ofegante com o pacote pesado balançando na corda, quase deixa cair, solta; o pacote bate no chão,
	amassa e quica; ele pousa em cima, estufa o peito e bate continência; o pacote treme, a tampa estoura e joga o pombo longe; a piada salta de dentro feito mola, o prêmio
	sobe rodando e voa para a pessoa; o pombo ainda passa torto lá atrás. Na caixa dourada (a 12) ele sobe de carona na tampa.
	Puro: só CFrame e Vector3 (o Lune testa com o @lune/roblox). Quem desenha: GiftScene. As medidas são do GiftLook (escrito pelo desenho).
	O quadro: a origem no chão, onde o pacote cai; a pessoa está em (0, 0, -6), olhando para +Z; as embalagens e o pombo olham para -Z, para ela.
	  • GiftActs.At(n, t, stage?) -> Row   n = a embalagem (1 a 12); stage = de onde o pombo vem e de que lado fica a câmera, uma das GiftActs.Stages (sem ela, a primeira)
	      Bird = { At, Frames } · Rope = { de, até } · Pack = { At, Scale, Frames, Stretch, Loose } · Prize = { At, Scale, Wide, Alpha } · Glow = { At, Size, Alpha }   (nil = não aparece)
	      Frames = { [rótulo] = CFrame no quadro do modelo, ou false para sumir } · Scale = Vector3: o pacote amassa, a partir do chão · Loose = o quanto a Corda aparece (0 a 1)
	      Stretch = { [rótulo] = Vector3 }: a piada estica, a partir da junta dela · Wide = a largura do desenho do prêmio, que roda feito moeda (0 a 1)
	  • GiftActs.Bits(n, t, stage?, low?) -> { { Kind, Shape, At, Size, Color, Alpha } }   os pedacinhos: o suor dele ("Sweat"), as penas ("Feather"), as estrelinhas do tonto
	      ("Star") e o que voa de dentro no estouro ("Burst"); low = gráficos leves: a metade
	  • GiftActs.Rays(n, t, stage?, low?) -> { { de, até, largura, largura no fim, cor, transparência, no fim } }   os feixes de luz, no jeito do Drawer.Shaft do MalaModel
	  • GiftActs.Puffs = a poeira da batida, a do estouro e o brilho do prêmio, no jeito do FX.Puff
	  • GiftActs.Cam(n, t, stage?) -> (olho, alvo, lente)
	  • GiftActs.Beats(n) -> as horas dos sons, da poeira e das penas · GiftActs.Length(n) -> quando a cena acaba
	  • GiftActs.Person, GiftActs.Hand -> onde ela está, e onde o prêmio chega
]]

local GiftLook = require(script.Parent.GiftLook)

local GiftActs = {}

export type Frames = { [string]: any }
export type Row = {
	Bird: { At: CFrame, Frames: Frames }?, Rope: { Vector3 }?, Pack: { At: CFrame, Scale: Vector3, Frames: Frames, Stretch: { [string]: Vector3 }, Loose: number },
	Prize: { At: Vector3, Scale: number, Wide: number, Alpha: number }?, Glow: { At: Vector3, Size: number, Alpha: number }?,
}

local B = { Drop = 1.35, Thud = 1.6, Land = 2.1, Salute = 2.22, Shake = 2.66, Burst = 3.02, Prize = 3.62, Pass = 3.95, Catch = 4.72 }
local LENGTH = 5
local GOLD = 12 -- a caixa dourada: a tampa leva o pombo de carona
local HANG, ROPE = 2.2, 1 -- a altura do pacote na hora em que ele solta, e a corda dos pés até o laço
local FACE = -15 -- em cima do pacote ele se vira um pouco para a câmera
local HAND = Vector3.new(0, 3.1, -5.3) -- onde o prêmio chega: o peito da pessoa
local FLY = 0.92 -- quanto a tampa que voa demora para cair
local HARD = { [3] = 0.6, [9] = 0.6, [11] = 0.45 } -- as de metal amassam menos
local OVER = { [9] = 0.03, [11] = 0 } -- o quanto a tampa de dobradiça passa do ponto (0,12); a porta do cofre bate no chão e quica

-- Way = de onde o pombo vem (e para onde ele é jogado); Side = de que lado da pessoa fica a câmera (1 = X para cima). A cena escolhe a primeira que estiver livre
export type Stage = { Way: Vector3, Side: number }
GiftActs.Stages = {
	{ Way = Vector3.new(-8.5, 12.5, 9), Side = 1 }, { Way = Vector3.new(8.5, 12.5, 9), Side = -1 }, { Way = Vector3.new(8.5, 12.5, 9), Side = 1 }, { Way = Vector3.new(-8.5, 12.5, 9), Side = -1 },
	{ Way = Vector3.new(-2.5, 14.5, 3), Side = 1 }, { Way = Vector3.new(2.5, 14.5, 3), Side = -1 },
} :: { Stage }
GiftActs.Person = Vector3.new(0, 0, -6)
GiftActs.Hand = HAND

local rad = math.rad

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function ease(u: number): number -- sai rápido e chega devagar
	return 1 - (1 - u) ^ 3
end

local function bump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

-- 0 antes da hora; depois chega em 1 passando do ponto e balançando
local function spring(t: number, at: number, speed: number, brake: number): number
	local s = t - at
	return if s <= 0 then 0 else 1 - math.exp(-brake * s) * math.cos(speed * s)
end

-- um número entre 0 e 1 que parece sorteado, sempre o mesmo para o mesmo n
local function dice(n: number): number
	local v = math.sin(n * 127.1 + 11.7) * 43758.5453
	return v - math.floor(v)
end

local function v3(p: { number }): Vector3
	return Vector3.new(p[1], p[2], p[3])
end

local function X(a: number): CFrame
	return CFrame.Angles(rad(a), 0, 0)
end

local function Z(a: number): CFrame
	return CFrame.Angles(0, 0, rad(a))
end

-- gira em volta de um ponto do modelo
local function about(point: Vector3, turn: CFrame): CFrame
	return CFrame.new(point) * turn * CFrame.new(-point)
end

---------------------------------------------------------------------
-- O pombo
---------------------------------------------------------------------

local BIRD = GiftLook.Bird
local GRIP = v3(BIRD.Grip)
local MIDDLE = Vector3.new(0, 1, 0) -- em volta de onde ele dá cambalhota
local JOINTS: { [string]: Vector3 } = {}
for label, p in BIRD.Joints do
	JOINTS[label] = v3(p)
end

local function turned(list: { any }): CFrame
	local out = CFrame.new()
	for _, g in list do
		out *= CFrame.Angles(if g[1] == "X" then rad(g[2]) else 0, if g[1] == "Y" then rad(g[2]) else 0, if g[1] == "Z" then rad(g[2]) else 0)
	end
	return out
end

local FOLD: { [string]: CFrame }, SALUTE: { [string]: CFrame } = {}, {}
for label, list in BIRD.Fold do
	FOLD[label] = turned(list)
end
for label, list in BIRD.Salute do
	SALUTE[label] = turned(list)
end

-- a pose: graus (Lean = o corpo para trás; Head* = a cabeça, HeadX para cima; E e D = cada asa para cima, TE e TD as pontas; Tail, Feet, Toes, BagX, BagZ) e partes de 0 a 1
-- (Fold = as asas guardadas; Salute = a direita na aba do quepe; Jaw = o bico; LidE, LidD = os olhos abertos)
type Pose = { [string]: number }

local function frames(p: Pose): Frames
	local function n(key: string): number
		return p[key] or 0
	end
	local body = about(JOINTS.Corpo, CFrame.Angles(rad(n("Lean")), 0, rad(n("Roll"))))
	local head = body * about(JOINTS.Cabeca, CFrame.Angles(rad(n("HeadX")), rad(n("HeadY")), rad(n("HeadZ"))))
	local out: Frames = {
		Corpo = body, Cabeca = head, Bico = head * about(JOINTS.Bico, X(BIRD.Jaw * n("Jaw"))),
		OlhoE = head * about(JOINTS.OlhoE, X(BIRD.Lids * n("LidE"))), OlhoD = head * about(JOINTS.OlhoD, X(BIRD.Lids * n("LidD"))),
		Rabo = body * about(JOINTS.Rabo, X(n("Tail"))), Solto = body * about(JOINTS.Solto, CFrame.Angles(rad(n("BagX")), 0, rad(n("BagZ")))),
	}
	for _, s in { "E", "D" } do
		local side = if s == "E" then -1 else 1
		local arm = Z(side * n(s)):Lerp(FOLD["Asa" .. s], n("Fold"))
		local hand = Z(side * n("T" .. s)):Lerp(FOLD["Ponta" .. s], n("Fold"))
		if s == "D" and n("Salute") ~= 0 then -- primeiro a asa abre para o lado, depois a ponta vai à testa
			local wide, brow = ramp(n("Salute"), 0, 0.45), ramp(n("Salute"), 0.35, 1)
			arm = arm:Lerp(Z(14), wide):Lerp(SALUTE.AsaD, brow)
			hand = hand:Lerp(Z(10), wide):Lerp(SALUTE.PontaD, brow)
		end
		out["Asa" .. s] = body * about(JOINTS["Asa" .. s], arm)
		out["Ponta" .. s] = out["Asa" .. s] * about(JOINTS["Ponta" .. s], hand)
		out["Pe" .. s] = body * about(JOINTS["Pe" .. s], CFrame.Angles(rad(n("Feet")), 0, side * rad(n("Toes"))))
	end
	return out
end

-- as asas batendo: a fase, o quanto sobem e descem, e o meio
local function flap(p: Pose, phase: number, reach: number, middle: number): Pose
	p.E = middle + reach * math.sin(phase)
	p.D, p.TE = p.E, 0.52 * reach * math.sin(phase - 1.15)
	p.TD, p.Tail = p.TE, -8 * math.sin(phase - 0.6)
	return p
end

-- a batida das asas: 4,4 por segundo; no susto e na subida, bem mais
local function beat(t: number): number
	return 2 * math.pi * (4.4 * t + 1.5 * smooth(ramp(t, 0.62, 1)) + 1.6 * smooth(ramp(t, B.Drop, B.Drop + 0.4)))
end

local function heading(way: Vector3): number
	return math.atan2(way.X, way.Z)
end

---------------------------------------------------------------------
-- O pacote
---------------------------------------------------------------------

type Look = { [string]: any }

-- quanto subir para o pacote torto não entrar no chão
local function lift(look: Look, turn: CFrame): number
	local low, x, z = 0, look.Box[1] / 2, look.Box[3] / 2
	for _, a in { -1, 1 } do
		for _, b in { -1, 1 } do
			low = math.min(low, (turn * Vector3.new(a * x, 0, b * z)).Y)
		end
	end
	return -low
end

-- o pombo com o pacote pendurado: onde estão os pés, para onde ele aponta, o balanço da corda e o pacote
local function carry(look: Look, t: number, stage: Stage): (CFrame, Vector3, Vector3, CFrame)
	local hook = v3(look.Hook)
	local top = Vector3.new(0, HANG + hook.Y + ROPE, 0)
	local u = ramp(t, 0, 1.22)
	local phase = beat(t)
	local at = stage.Way:Lerp(top, 1 - (1 - u) ^ 2.1) + Vector3.new(0, -1.25 * bump(t, 0.5, 1.12) - 0.17 * math.sin(phase) * smooth(ramp(t, 0, 0.2)), 0)
	local toward = smooth(ramp(t, 0.6, 1.28))
	local yaw = CFrame.Angles(0, heading(stage.Way) * (1 - toward) + rad(FACE * stage.Side) * 0.6 * toward, 0)
	local along = -24 * math.cos(2 * math.pi * t / 1.05) * math.exp(-0.95 * t)
	local across = 14 * math.sin(2 * math.pi * t / 0.82 + 0.6) * math.exp(-0.75 * t)
	local hang = yaw * CFrame.Angles(rad(along), 0, rad(across))
	local tied = at + hang * Vector3.new(0, -ROPE, 0)
	local pack = CFrame.new(tied) * yaw * CFrame.Angles(rad(along * 1.3), 0, rad(across * 1.3)) * CFrame.new(-hook)
	local lean = 11 + 14 * smooth(ramp(t, 0.25, 1.1)) + 9 * bump(t, 0.55, 1.02)
	local bird = CFrame.new(at) * yaw * CFrame.Angles(rad(lean), 0, rad(5 * math.sin(t * 7.3) - 0.5 * across)) * CFrame.new(-GRIP)
	return bird, at, tied, pack
end

local TILT = CFrame.Angles(rad(3), 0, rad(6)) -- bate primeiro numa quina

-- no fim a embalagem incha um tiquinho e encolhe até sumir (e a cena solta a nuvem em cima)
local function going(t: number): number
	return (1 + 0.12 * bump(t, LENGTH - 0.3, LENGTH - 0.14)) * math.max(0.02, 1 - ramp(t, LENGTH - 0.2, LENGTH - 0.03) ^ 2)
end

local function packAt(look: Look, n: number, t: number, stage: Stage): (CFrame, Vector3)
	if t <= B.Drop then
		local _, _, _, pack = carry(look, t, stage)
		return pack, Vector3.one
	end
	local soft = HARD[n] or 1
	if t < B.Thud then
		local _, _, _, from = carry(look, B.Drop, stage)
		local u = ramp(t, B.Drop, B.Thud)
		local p = from.Position
		local turn = from.Rotation:Lerp(TILT, u)
		return CFrame.new(p.X * (1 - u), p.Y + (lift(look, TILT) - p.Y) * u * u, p.Z * (1 - u)) * turn, Vector3.new(1 - 0.05 * u, 1 + 0.08 * u, 1 - 0.05 * u)
	end
	-- bate, amassa, quica duas vezes; o pombo pousa; treme cada vez mais; toma fôlego e estoura
	local squash = 0.3 * bump(t, B.Thud - 0.05, B.Thud + 0.13) - 0.12 * bump(t, B.Thud + 0.1, B.Thud + 0.3) + 0.13 * bump(t, B.Thud + 0.28, B.Thud + 0.42)
	squash += 0.12 * bump(t, B.Land - 0.02, B.Land + 0.16)
	local wild = smooth(ramp(t, B.Shake, B.Burst)) * (1 - ramp(t, B.Burst, B.Burst + 0.12))
	squash += 0.07 * wild * math.sin(t * 34) + 0.22 * bump(t, B.Burst - 0.17, B.Burst) - 0.24 * bump(t, B.Burst, B.Burst + 0.17) + 0.1 * bump(t, B.Burst + 0.15, B.Burst + 0.34)
	local hop = 0.5 * bump(t, B.Thud + 0.05, B.Thud + 0.3) + 0.14 * bump(t, B.Thud + 0.3, B.Thud + 0.44) + 0.15 * wild * math.abs(math.sin(t * 23)) + 0.3 * bump(t, B.Burst, B.Burst + 0.2)
	local flat = smooth(ramp(t, B.Thud + 0.06, B.Thud + 0.34))
	local turn = TILT:Lerp(Z(-3), flat):Lerp(CFrame.new(), smooth(ramp(t, B.Thud + 0.3, B.Thud + 0.46))) * CFrame.Angles(rad(4 * wild * math.sin(t * 41 + 1)), 0, rad(5.5 * wild * math.sin(t * 48)))
	squash *= soft
	return CFrame.new(0, hop + lift(look, turn), 0) * turn, Vector3.new(1 + 0.7 * squash, 1 - squash, 1 + 0.7 * squash) * going(t)
end

-- a tampa: a da dobradiça escancara e passa do ponto; a que voa sobe rodando e cai de lado, encostada no chão
local function hinge(n: number, open: { number }, at: { number }, t: number): CFrame
	local s, turn = t - B.Burst, 0
	if s > 0 then
		local over = OVER[n] or 0.12
		if over == 0 then
			local u = ramp(s, 0, 0.24)
			turn = u * u - 0.16 * bump(s, 0.24, 0.42) - 0.05 * bump(s, 0.42, 0.54)
		else
			turn = ease(ramp(s, 0, 0.15)) * (1 + over * math.exp(-6 * s) * math.sin(22 * s) * 2)
		end
	end
	return about(v3(at), CFrame.fromAxisAngle(v3(open), rad(open[4]) * turn))
end

-- (o giro começa quando o pombo já pulou fora: spinAt)
local function flying(look: Look, t: number, spinAt: number): CFrame
	local s = t - B.Burst
	local joint, r = v3(look.Joints.Tampa), look.Rest
	if s <= 0 then
		return CFrame.new()
	end
	local rest = CFrame.new(r[1], r[2], r[3]) * Z(r[6]) * CFrame.Angles(0, rad(r[5]), 0) * X(r[4]) -- a ordem do desenho
	local u, pull = ramp(s, 0, FLY), 46
	local up = (rest.Y - joint.Y + pull * FLY * FLY / 2) / FLY
	local side = smooth(ramp(s, spinAt, FLY))
	local y = joint.Y + up * u * FLY - pull * (u * FLY) ^ 2 / 2
	local roll = smooth(ramp(s, spinAt, FLY * 0.9))
	local turn = CFrame.new():Lerp(rest.Rotation, roll) * CFrame.Angles(rad(-360 * roll), 0, 0)
	local low = 0 -- o canto que bate primeiro segura ela em cima do chão
	for _, p in look.Rim do
		low = math.min(low, (turn * v3(p)).Y)
	end
	y = math.max(y, 0.02 - low) + 0.22 * bump(s, FLY, FLY + 0.2) -- quica uma vez
	return CFrame.new(joint.X + (rest.X - joint.X) * side, y, joint.Z + (rest.Z - joint.Z) * side) * turn * CFrame.new(-joint)
end

local function lids(look: Look, n: number, t: number): Frames
	local out: Frames = {}
	if look.Open then
		out.Tampa = hinge(n, look.Open, look.Joints.Tampa, t)
	end
	if look.Open2 then
		out.Tampa2 = hinge(n, look.Open2, look.Joints.Tampa2, t)
	end
	if look.Fly then
		out.Tampa = flying(look, t, if n == GOLD then 0.3 else 0.02)
	end
	if look.Swap and t >= B.Burst then
		out.Tampa = false
	end
	-- a piada: escondida até o estouro; aí salta do fundo, feito mola
	local s, deep = t - B.Burst, if look.Swap then 0 else math.clamp(look.Joints.Dentro[2] - 0.1, 0, 0.5)
	out.Dentro = if s <= 0 then false else CFrame.new(0, -deep * (1 - math.min(1, spring(t, B.Burst, 15, 6))), 0)
	-- a corda arrebenta na batida: pula para trás e some
	local cut = t - B.Thud
	if cut >= 0.34 then
		out.Corda = false
	elseif cut > 0 then
		out.Corda = CFrame.new(-0.6 * cut, 5.2 * cut - 6 * cut * cut, 1.6 * cut) * about(v3(look.Hook), X(150 * cut))
	end
	return out
end

local function stretch(look: Look, t: number): { [string]: Vector3 }
	if t <= B.Burst then
		return {}
	elseif look.Swap then -- o pano se abre no chão
		local k = 0.35 + 0.65 * spring(t, B.Burst, 17, 9)
		return { Dentro = Vector3.new(k, 1, k) }
	end
	local k = 0.3 + 0.7 * spring(t, B.Burst, 21, 6.5)
	local w = if k < 1 then 0.8 + 0.2 * k else 1 / math.sqrt(k) -- espremida ela não alarga: ia furar a caixa
	return { Dentro = Vector3.new(w, k, w) }
end

---------------------------------------------------------------------
-- Onde o pombo está, e a cara dele
---------------------------------------------------------------------

-- em cima do pacote
local function onTop(look: Look, pack: CFrame, scale: Vector3, side: number): CFrame
	return pack * CFrame.new(0, look.Top * scale.Y, 0) * CFrame.Angles(0, rad(FACE * side), 0) * CFrame.new(-GRIP)
end

local function thrown(from: CFrame, s: number, way: Vector3, spins: number): CFrame
	local u = ramp(s, 0, 0.85)
	local e = 1 - (1 - u) ^ 1.5
	local far = Vector3.new(way.X * 1.5, way.Y * 1.05, way.Z * 1.6)
	local at = from.Position:Lerp(far, e) + Vector3.new(0, 4.5 * math.sin(math.pi * e) , 0)
	local side = if way.X > 0 then -1 else 1
	return CFrame.new(at) * from.Rotation * about(MIDDLE, CFrame.Angles(rad(360 * spins * e), 0, rad(side * 150 * e)))
end

local function passOf(n: number): number -- quando ele volta, torto, lá atrás (na dourada ele foi embora mais tarde)
	return if n == GOLD then B.Pass + 0.1 else B.Pass
end

local function bird(look: Look, n: number, t: number, stage: Stage, pack: CFrame, scale: Vector3): any
	local way, face = stage.Way, rad(FACE * stage.Side)
	local p: Pose = {}
	if t <= B.Drop then
		-- com o peso: a língua de fora, os olhos caindo; no susto eles se arregalam
		local at = carry(look, t, stage)
		flap(p, beat(t), 44 + 8 * bump(t, 0.6, 1.1), 10)
		local scare = bump(t, 0.52, 1.12)
		p.HeadX, p.HeadZ = -14 * scare - 8 * smooth(ramp(t, 1.05, B.Drop)), 6 * math.sin(t * 5)
		p.Jaw = 0.45 + 0.4 * math.sin(t * 19) + 0.3 * scare
		p.LidE = math.clamp(0.42 + 0.75 * scare + 0.08 * math.sin(t * 6), 0, 1)
		p.LidD, p.Feet, p.BagZ, p.BagX = p.LidE, -8, 10 * math.sin(t * 8), 8 * math.sin(t * 6)
		return { At = at, Frames = frames(p) }
	elseif t < B.Land then
		-- sem o peso ele sobe feito rolha; acha o prumo e desce no pacote
		local from = carry(look, B.Drop, stage)
		local to = onTop(look, pack, scale, stage.Side)
		local u = smooth(ramp(t, B.Drop + 0.12, B.Land))
		local pop = bump(t, B.Drop, B.Drop + 0.62)
		local yaw = from.Rotation:Lerp(CFrame.Angles(rad(9 * (1 - u)), face, 0), smooth(ramp(t, B.Drop + 0.2, B.Land)))
		local at = (from * GRIP):Lerp(to * GRIP, u) + Vector3.new(0, 1.5 * pop, 0.5 * pop)
		local fold = smooth(ramp(t, B.Land - 0.08, B.Land + 0.12))
		flap(p, beat(t), 50 - 18 * u, 14)
		p.Fold, p.Lean, p.HeadX = fold, 12 * pop - 8 * bump(t, B.Land - 0.16, B.Land + 0.1), 8 * pop - 12 * u
		p.Jaw, p.LidE, p.LidD = 0.9 * pop, 0.5 + 0.5 * pop, 0.5 + 0.5 * pop
		p.Toes, p.Feet = 16 * bump(t, B.Drop, B.Drop + 0.4), -16 * bump(t, B.Drop, B.Land)
		p.BagZ, p.BagX = 18 * pop, -14 * pop
		return { At = CFrame.new(at) * yaw * CFrame.new(-GRIP), Frames = frames(p) }
	elseif t < B.Burst then
		-- orgulhoso: peito estufado, pálpebra caída, a asa na aba do quepe; aí o pacote treme embaixo dele
		local wild = smooth(ramp(t, B.Shake, B.Burst))
		local up = smooth(ramp(t, B.Salute, B.Salute + 0.16)) * (1 - smooth(ramp(t, B.Shake + 0.04, B.Shake + 0.16)))
		p.Fold = smooth(ramp(t, B.Land - 0.08, B.Land + 0.12)) * (1 - 0.55 * smooth(ramp(t, B.Shake + 0.1, B.Burst)))
		p.Lean = -8 * bump(t, B.Land - 0.16, B.Land + 0.1) + 10 * smooth(ramp(t, B.Land + 0.08, B.Salute + 0.1)) * (1 - wild)
		p.Feet, p.Salute = -p.Lean, up
		p.HeadX = 4 * up - 26 * smooth(ramp(t, B.Shake + 0.08, B.Shake + 0.24)) + 3 * bump(t, B.Salute + 0.14, B.Salute + 0.3)
		p.HeadZ, p.HeadY = -5 * up + 6 * wild * math.sin(t * 30), 14 * wild * math.sin(t * 13)
		local alarm = smooth(ramp(t, B.Shake + 0.05, B.Shake + 0.14))
		p.LidE = 0.55 + 0.45 * alarm - 0.4 * bump(t, B.Salute + 0.05, B.Salute + 0.22)
		p.LidD, p.Jaw = p.LidE, 0.35 * up + 0.7 * alarm * math.abs(math.sin(t * 16))
		flap(p, t * 62, 26 * wild, 20 * wild)
		p.BagZ = 10 * wild * math.sin(t * 37)
		return { At = onTop(look, pack, scale, stage.Side), Frames = frames(p) }
	end
	local s = t - B.Burst
	if n == GOLD and s < 0.98 then
		-- de carona na tampa; ela vai embora, ele fica parado no ar, olha para baixo, e aí a caixa cospe ele longe
		local lid = pack * flying(look, math.min(t, B.Burst + 0.3), 0.3)
		local ride = lid * CFrame.new(0, look.Top, 0) * CFrame.Angles(0, face, 0) * CFrame.new(-GRIP)
		local float = smooth(ramp(s, 0.3, 0.5))
		local stay = CFrame.new(0, 0.55 * float - 0.12 * math.sin(s * 26) * float, 0) * ride
		flap(p, s * 2 * math.pi * 7, 14 + 34 * float, 30)
		p.HeadX, p.Jaw, p.LidE, p.LidD = 16 - 48 * smooth(ramp(s, 0.42, 0.55)), 0.8, 1, 1
		p.Toes, p.Tail, p.BagZ = 14 * float, 20 * float, 26 * float
		if s < 0.66 then
			return { At = stay, Frames = frames(p) }
		end
		p.HeadX = 22
		return { At = thrown(stay, (s - 0.66) * 1.4, way, 1), Frames = frames(p) }
	elseif s < 0.62 then
		flap(p, s * 2 * math.pi * 8, 40, 20)
		p.D, p.TD = -p.D, -p.TD -- cada asa para um lado
		p.HeadX, p.HeadZ, p.Jaw, p.LidE, p.LidD, p.Feet, p.Toes, p.BagX = 20, 18, 1, 1, 1, 40, 18, -50
		return { At = thrown(onTop(look, pack, scale, stage.Side), s, way, 2), Frames = frames(p) }
	elseif t >= passOf(n) and t < passOf(n) + 1.02 then
		-- lá atrás, tonto, com uma asa só fazendo força: entra pela beirada do quadro, do lado da câmera, e no fim arremete e some pelo alto
		local u, side = t - passOf(n), stage.Side
		local climb = math.max(0, u - 0.5)
		local at = Vector3.new(side * (4.8 - 14 * u), 5 + 1.1 * math.sin(u * 7.5) + 1.5 * u + 44 * climb ^ 1.5, 8.4 + 4 * u)
		flap(p, u * 2 * math.pi * 6, 46, 6)
		p.E, p.TE = 0.35 * p.E - 14, 0.4 * p.TE
		p.HeadZ, p.HeadX, p.Jaw, p.LidE, p.LidD = 24 * math.sin(u * 9), 8, 0.7, 1, 0.4
		p.Feet, p.BagZ, p.BagX = 30, 30 * math.sin(u * 11), -30
		local turn = CFrame.Angles(0, math.atan2(side * 14, -4), 0) * CFrame.Angles(rad(14 + 40 * smooth(ramp(climb, 0, 0.3))), 0, rad(34 * math.sin(u * 8.5)))
		return { At = CFrame.new(at) * turn, Frames = frames(p) }
	end
	return nil
end

---------------------------------------------------------------------
-- O prêmio, a luz e a câmera
---------------------------------------------------------------------

local function peakOf(look: Look): Vector3
	return Vector3.new(look.Mouth[1] * 0.3, math.max(look.Joke, 1.9) + 1.35, math.min(-0.5, look.Mouth[3] - 0.3))
end

local function prize(look: Look, t: number): any
	if t < B.Prize or t >= B.Catch then
		return nil
	end
	local mouth, peak = v3(look.Mouth), peakOf(look)
	local rise = ease(ramp(t, B.Prize, B.Prize + 0.36))
	local go = ramp(t, B.Catch - 0.36, B.Catch) ^ 1.6
	local at = Vector3.new(mouth.X + (peak.X - mouth.X) * rise, mouth.Y + (peak.Y - mouth.Y) * rise, mouth.Z + (peak.Z - mouth.Z) * smooth(ramp(t, B.Prize, B.Prize + 0.3)))
	at += Vector3.new(0, 0.1 * math.sin((t - B.Prize) * 8) * rise, 0)
	at = at:Lerp(HAND, go) + Vector3.new(0, 1.1 * math.sin(math.pi * go), 0)
	local size = spring(t, B.Prize, 13, 9) * (1 - 0.45 * go)
	local spin = 2 * math.pi * 1.5 * ease(ramp(t, B.Prize, B.Prize + 0.6)) -- três meias voltas e para de frente
	return { At = at, Scale = math.max(0, size), Wide = math.max(0.08, math.abs(math.cos(spin))), Alpha = 1 }
end

local function glow(look: Look, n: number, t: number, thing: any): any
	local mouth = v3(look.Mouth)
	if t < B.Burst then
		if n ~= GOLD or t < B.Shake then
			return nil
		end
		return { At = mouth, Size = 4.4 * ramp(t, B.Shake, B.Burst), Alpha = 0.45 * ramp(t, B.Shake, B.Burst) } -- a luz vazando pela beirada da caixa dourada
	elseif t < B.Prize then
		return { At = mouth, Size = 2.5 + 4 * ease(ramp(t, B.Burst, B.Burst + 0.2)), Alpha = 0.12 + 0.78 * math.exp(-8 * (t - B.Burst)) } -- um clarão só, e logo dá para ver a piada
	elseif thing then
		local go = ramp(t, B.Catch - 0.36, B.Catch)
		return { At = thing.At, Size = (8 - 2.6 * smooth(ramp(t, B.Prize, B.Prize + 0.3))) * (1 - 0.4 * go), Alpha = 0.4 + 0.2 * ramp(t, B.Prize, B.Prize + 0.2) }
	end
	local s = ramp(t, B.Catch, B.Catch + 0.26)
	return if s < 1 then { At = HAND, Size = 3 + 3.4 * ease(s), Alpha = 0.8 * (1 - s) } else nil
end

function GiftActs.At(n: number, t: number, stage: Stage?): Row
	local look: Look, from = GiftLook.Packs[n], stage or GiftActs.Stages[1]
	local at, scale = packAt(look, n, t, from)
	local row: Row = {
		Bird = bird(look, n, t, from, at, scale), Rope = nil, Prize = nil, Glow = nil,
		Pack = { At = at, Scale = scale, Frames = lids(look, n, t), Stretch = stretch(look, t), Loose = 1 - ramp(t, B.Thud + 0.12, B.Thud + 0.34) },
	}
	if t <= B.Drop then
		local _, hand, tied = carry(look, t, from)
		row.Rope = { hand, tied }
	elseif t < B.Drop + 0.22 and row.Bird then -- a ponta que sobrou se encolhe feito elástico
		local hand = row.Bird.At * GRIP
		row.Rope = { hand, hand + Vector3.new(0.3 * math.sin(t * 40), -ROPE * (1 - ramp(t, B.Drop, B.Drop + 0.22)), 0) }
	end
	row.Prize = prize(look, t)
	row.Glow = glow(look, n, t, row.Prize)
	return row
end

-- a luz: na dourada ela vaza pela beirada da tampa enquanto a caixa treme e sai numa coluna no estouro; atrás do prêmio, um leque de raios rodando devagar
function GiftActs.Rays(n: number, t: number, stage: Stage?, low: boolean?): { any }
	local look: Look, from, out = GiftLook.Packs[n], stage or GiftActs.Stages[1], {}
	local gold = n == GOLD
	local pale = if gold then 0xFFE48C else 0xFFF1C2
	local function shaft(a: Vector3, b: Vector3, w0: number, w1: number, power: number)
		if power > 0.02 then
			table.insert(out, { a, b, w0, w1, pale, 1 - power, 1 })
		end
	end
	local mouth = v3(look.Mouth)
	if gold and t > B.Shake and t < B.Burst + 0.5 then
		local pack = packAt(look, n, math.min(t, B.Burst), from)
		local power = smooth(ramp(t, B.Shake, B.Burst)) * (1 - ramp(t, B.Burst, B.Burst + 0.16))
		local count = if low then 6 else 12
		for i = 1, count do
			local a = 2 * math.pi * i / count + 0.5 * t
			local out3 = Vector3.new(math.cos(a), 0.16 + 0.22 * math.sin(i * 2.4 + t * 9), math.sin(a))
			local seam = pack * Vector3.new(1.02 * out3.X, look.Joints.Tampa[2], 1.02 * out3.Z)
			shaft(seam, seam + out3 * (1.2 + 1.5 * dice(i)) * power, 0.1, 0.85 * power, 0.62 * power)
		end
		local burst = ramp(t, B.Burst, B.Burst + 0.08) * (1 - ramp(t, B.Burst + 0.12, B.Burst + 0.5))
		shaft(mouth, mouth + Vector3.new(0, 8, 0), 1.3, 3.6, 0.6 * burst)
	end
	local thing = prize(look, t)
	if thing then
		local eye = GiftActs.Cam(n, t, from)
		local z = (eye - thing.At).Unit
		local x = Vector3.new(0, 1, 0):Cross(z).Unit
		local y = z:Cross(x)
		local mid = thing.At - z * 0.5
		local count = (if gold then 14 else 10) - (if low then 4 else 0)
		local reach = (if gold then 3.3 else 2.6) * thing.Scale * smooth(ramp(t, B.Prize + 0.04, B.Prize + 0.4))
		for i = 1, count do
			local a = 2 * math.pi * i / count + 0.8 * (t - B.Prize)
			local far = reach * (if i % 2 == 0 then 1 else 0.7)
			local dir = x * math.cos(a) + y * math.sin(a)
			shaft(mid + dir * reach * 0.16, mid + dir * far, 0.1, far * 2.2 / count, 0.55)
		end
	end
	return out
end

---------------------------------------------------------------------
-- Os pedacinhos
---------------------------------------------------------------------

local SMOKE, SPARKLE = "rbxasset://textures/particles/smoke_main.dds", "rbxasset://textures/particles/sparkles_main.dds"
GiftActs.Puffs = {
	-- cada uma das oito nuvens em roda do pacote; sobe para o chão não cortar a fumaça numa linha reta
	Thud = { Texture = SMOKE, Count = 4, Life = 0.7, Speed = 15, Spread = 14, Size = { 0.9, 2.6 }, Alpha = 0.3, Color = { 244, 232, 210 }, Glow = 0, Rise = 8, Drag = 4 },
	Burst = { Texture = SMOKE, Count = 12, Life = 0.6, Speed = 13, Spread = 60, Size = { 0.7, 2.4 }, Alpha = 0.35, Color = { 255, 240, 210 }, Glow = 0.2, Rise = 3, Drag = 4 },
	Shine = { Texture = SPARKLE, Count = 26, Life = 0.8, Speed = 15, Spread = 180, Size = { 0.7, 0 }, Alpha = 0, Color = { 255, 214, 92 }, Glow = 1, Rise = -10, Drag = 2 },
}

-- o que voa de dentro de cada uma: as cores, quantos e o feitio (farelo, papel picado, moeda, bolinha de isopor)
local CONFETTI: { [number]: { Shape: string, Size: { number }, Count: number, Colors: { number } } } = {
	{ Shape = "Ball", Size = { 0.2, 0.16, 0.2 }, Count = 16, Colors = { 0xDD8F35, 0xFFDF9E, 0xB56E3B } },
	{ Shape = "Block", Size = { 0.34, 0.03, 0.24 }, Count = 18, Colors = { 0xFFE9BF, 0xFF7A2F, 0x12A79E } },
	{ Shape = "Ball", Size = { 0.2, 0.14, 0.2 }, Count = 18, Colors = { 0xEDBE80, 0xE0303F, 0x9A4FB0 } },
	{ Shape = "Ball", Size = { 0.2, 0.15, 0.15 }, Count = 18, Colors = { 0x93472A, 0x55281A, 0x4F9A40 } },
	{ Shape = "Ball", Size = { 0.24, 0.08, 0.24 }, Count = 16, Colors = { 0xD8432F, 0xFFC93C, 0x2F2A3A } },
	{ Shape = "Ball", Size = { 0.16, 0.12, 0.12 }, Count = 18, Colors = { 0xFFF6E4, 0x5E2C1C, 0x3FA548 } },
	{ Shape = "Ball", Size = { 0.26, 0.2, 0.2 }, Count = 20, Colors = { 0xFFF1DC, 0xF7E7C6, 0xE986B4 } },
	{ Shape = "Ball", Size = { 0.2, 0.2, 0.2 }, Count = 20, Colors = { 0xE4F1FB, 0x9BDCF7, 0xB9D2E8 } },
	{ Shape = "Cylinder", Size = { 0.1, 0.26, 0.26 }, Count = 16, Colors = { 0xB9C3D2, 0xFFC02E, 0x8E9BB0 } },
	{ Shape = "Cylinder", Size = { 0.08, 0.34, 0.34 }, Count = 18, Colors = { 0xFFC42E, 0xF09A1A, 0xFFD873 } },
	{ Shape = "Cylinder", Size = { 0.08, 0.32, 0.32 }, Count = 16, Colors = { 0xF4B63A, 0xFFDF8A, 0x8C97D2 } },
	{ Shape = "Block", Size = { 0.4, 0.03, 0.26 }, Count = 40, Colors = { 0xFFD25E, 0xA8163F, 0xFFE48C, 0xF9B729 } },
}
local FEATHERS = { 0x7F97C6, 0x9DB3DC, 0x46568A, 0xE3E9F6 }
local WAVE = 2.399 -- o ângulo de ouro: espalha sem repetir

function GiftActs.Bits(n: number, t: number, stage: Stage?, low: boolean?): { any }
	local look: Look, from = GiftLook.Packs[n], stage or GiftActs.Stages[1]
	local out = {}
	local step = if low then 2 else 1
	local function add(kind: string, shape: string, at: CFrame, size: Vector3, color: number, alpha: number)
		table.insert(out, { Kind = kind, Shape = shape, At = at, Size = size, Color = color, Alpha = alpha })
	end
	if t < B.Land then -- o suor espirra da testa enquanto ele carrega
		for i = 1, 7, step do
			local s = t - (0.12 + 0.17 * i)
			if s > 0 and s < 0.5 then
				local at = carry(look, 0.12 + 0.17 * i, from) * Vector3.new(0, 1.9, -0.4)
				local side = if i % 2 == 0 then 1 else -1
				local fall = Vector3.new(side * (2.4 + dice(i)) * s, 3.4 * s - 11 * s * s, (dice(i + 9) - 0.2) * 2 * s)
				local size = 0.24 * (1 - 0.6 * s / 0.5)
				add("Sweat", "Ball", CFrame.new(at + fall), Vector3.new(size * 0.8, size * 1.25, size * 0.8), 0x9BDCF7, 0.9)
			end
		end
		return out
	end
	local s = t - B.Burst
	if s <= 0 then
		return out
	end
	local bag, mouth = CONFETTI[n], v3(look.Mouth)
	for i = 1, bag.Count, step do
		local life = 0.95 + 0.6 * dice(i + 40)
		if s < life then
			local a, wide = i * WAVE, 2.2 + 5.2 * dice(i)
			local rise = (if n == GOLD then 12 else 8) + 8 * dice(i + 20)
			local spread = (1 - math.exp(-1.8 * s)) / 1.8
			local y = math.max(0.06, mouth.Y + rise * s - 14 * s * s)
			local at = Vector3.new(mouth.X + math.cos(a) * wide * spread, y, mouth.Z + math.sin(a) * wide * spread)
			local turn = if y > 0.07 then CFrame.Angles(i + 11 * s, i * 2 + 7 * s, 0) else CFrame.Angles(0, i, if bag.Shape == "Cylinder" then math.pi / 2 else 0)
			add("Burst", bag.Shape, CFrame.new(at) * turn, v3(bag.Size) * (0.75 + 0.5 * dice(i + 60)), bag.Colors[(i - 1) % #bag.Colors + 1], math.min(1, (life - s) / 0.3))
		end
	end
	-- as penas: sobem de uma vez e descem devagar, dançando (na dourada, só quando a caixa cospe ele)
	local late = if n == GOLD then 0.66 else 0.03
	local f, start = s - late, Vector3.new(0, if n == GOLD then look.Top + 4.6 else look.Top + 1, 0)
	if f > 0 and f < 2 then
		local last = 1 - ramp(t, LENGTH - 0.35, LENGTH - 0.05) -- a cena acaba com elas ainda no ar: vão apagando
		for i = 1, 11, step do
			local a, wide = i * WAVE + 1, 1.6 + 3.6 * dice(i + 80)
			local spread = (1 - math.exp(-2.6 * f)) / 1.5
			local y = math.max(0.05, start.Y + (1.4 + 3 * dice(i + 90)) * spread * 2 - 2.4 * math.max(0, f - 0.25))
			local sway = math.sin(f * 4.4 + i * 1.7)
			local at = Vector3.new(math.cos(a) * wide * spread + 0.45 * sway, y, start.Z + math.sin(a) * wide * spread)
			local turn = CFrame.Angles(0, i * 1.9, 0) * CFrame.Angles(0.5 * sway, 0, 0.9 * math.cos(f * 4.4 + i * 1.7))
			add("Feather", "Ball", CFrame.new(at) * turn, Vector3.new(0.62, 0.07, 0.24) * (0.8 + 0.5 * dice(i + 70)), FEATHERS[(i - 1) % 4 + 1], math.min(last, (2 - f) / 0.4))
		end
	end
	-- as estrelinhas em volta da cabeça de quem passa torto
	if t >= passOf(n) and t < passOf(n) + 1.02 then
		local tonto = bird(look, n, t, from, CFrame.new(), Vector3.one)
		local crown = (tonto.At * tonto.Frames.Cabeca) * Vector3.new(0, 2.5, -0.45)
		for i = 1, 4 do
			local a = t * 9 + i * math.pi / 2
			add("Star", "Ball", CFrame.new(crown + Vector3.new(0.75 * math.cos(a), 0.1 * math.sin(a * 2), 0.75 * math.sin(a))), Vector3.one * 0.26, 0xFFD63D, 1)
		end
	end
	return out
end

function GiftActs.Beats(_: number): { [string]: number }
	return B
end

function GiftActs.Length(_: number): number
	return LENGTH
end

-- de lado: a pessoa de um lado do quadro, o pacote do outro, e a câmera segue o pombo; chega perto na continência; olha dentro na hora da piada; e abre para a pessoa receber
function GiftActs.Cam(n: number, t: number, stage: Stage?): (Vector3, Vector3, number)
	local look: Look, from = GiftLook.Packs[n], stage or GiftActs.Stages[1]
	local side, gold = from.Side, n == GOLD
	local high, peak = math.max(look.Top, look.Joke), peakOf(look).Y
	local _, feet = carry(look, math.min(t, B.Drop), from)
	local middle = Vector3.new(feet.X * side, feet.Y + 0.6 - look.Hook[2] / 2, feet.Z) -- o meio do pombo com o pacote
	local eye, aim, lens = Vector3.new(8.2, 2.7, -9.4), middle:Lerp(Vector3.new(0, 4, -6), 0.24), 47
	local function go(from_: number, to: number, e: Vector3, a: Vector3, l: number)
		local u = smooth(ramp(t, from_, to))
		eye, aim, lens = eye:Lerp(e, u), aim:Lerp(a, u), lens + (l - lens) * u
	end
	go(B.Drop, B.Thud + 0.05, Vector3.new(8.2, 2.7, -9.4), Vector3.new(-0.2, look.Hook[2] * 0.4 + 2.2, -1.6), 52)
	go(B.Thud + 0.12, B.Land + 0.1, Vector3.new(4.5, look.Top + 1.5, -5.3), Vector3.new(0, look.Top + 0.8, 0), 45)
	if gold then
		go(B.Burst - 0.14, B.Burst + 0.12, Vector3.new(8, 4.4, -7.6), Vector3.new(0, 4.1, 0.9), 55) -- a caixa no meio, a pessoa só na beirada
	else
		go(B.Burst + 0.03, B.Burst + 0.34, Vector3.new(4.3, high + 2.3, -4.3), Vector3.new(0, high * 0.5 + 0.35, 0), 47)
	end
	go(B.Prize - 0.02, B.Prize + 0.36, Vector3.new(7, peak * 0.4 + 2.1, -7.9), Vector3.new(0, peak * 0.55 + 0.5, -2.1), 48)
	go(B.Catch - 0.42, B.Catch + 0.12, Vector3.new(9, 3.5, -10.2), Vector3.new(-0.1, 3.5, -3.6), 53)
	local function kick(at: number, size: number): number
		return if t < at then 0 else size * math.exp(-9 * (t - at))
	end
	local shake = kick(B.Thud, 0.3 / (HARD[n] or 1) ^ 0.5) + kick(B.Burst, 0.24)
	return Vector3.new(eye.X * side + shake * math.sin(t * 91), eye.Y + shake * math.sin(t * 77), eye.Z), Vector3.new(aim.X * side, aim.Y, aim.Z), lens
end

return GiftActs
