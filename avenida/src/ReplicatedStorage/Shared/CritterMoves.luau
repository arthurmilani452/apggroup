--[[
	CritterMoves: como cada bicho da rua e do mar se mexe (os rótulos e os pontos das juntas de cada um no Config.CritterLook). Puro: só CFrame e
	Vector3 (o Lune testa com o @lune/roblox). Tudo no quadro do modelo: a cara para -Z, a esquerda dele em -X.
	  • CritterMoves.Pose(bicho, estado, t, speed, out)
	      escreve em out[rótulo] o quanto a junta gira (e anda) em volta do ponto dela. out é do chamador e se usa de novo todo quadro: aqui não nasce
	      tabela nenhuma. Rótulo que o estado não mexe fica como estava
	  • CritterMoves.Stride(bicho, estado) -> studs
	      o chão que cabe num passo inteiro (as duas pernas, ou as quatro patas). Nos estados de andar, t é o PASSO, não o relógio: quem chama soma
	      studs andados / Stride, e aí o pé fica parado no chão enquanto o corpo passa por cima, em qualquer velocidade
	Pombo (as pernas são do Walk; parado, ele fica com os pés onde estavam, e Peck e Look vão POR CIMA de um Walk no mesmo quadro):
	  Walk  t = o passo                         a cabeça fica parada no ar e vai para a frente de uma vez, a cada pé que pisa
	  Peck  t = de 0 a 1, a parada inteira      três bicadas: quem desce é o pescoço, o corpo só acompanha
	  Look  t = de 0 a 1, a parada inteira      olha para um lado, para o outro, e entorta a cabeça
	  Fly   t = as batidas de asa; speed = de 0 (asa fechada) a 1 (aberta)
	  Glide t = de 0 a 1, o voo parado          speed como no Fly
	Caranguejo (Stop e Threat vão POR CIMA de um Walk no mesmo quadro):
	  Walk   t = o passo, e anda de lado: para a direita dele t cresce, para a esquerda diminui; speed = de 0 (parado: a pata que estava no ar desce onde
	         está) a 1. As seis patas em onda, da frente para trás, e um lado sempre no contratempo do outro
	  Stop   t = o relógio (s); speed = o quanto já parou (de 0 a 1): belisca o ar, ora com uma garra, ora com a outra, e olha em volta
	  Threat t = o relógio (s); speed = o quanto as garras já subiram (de 0 a 1)
	  • CritterMoves.Gaze(bicho, giro, quanto, out)
	      quem tem Olhos olha para o lado: giro em radianos (positivo = para a esquerda dele); quanto = de 0 (olha para onde estava olhando) a 1
]]

local CritterMoves = {}

local PI2 = math.pi * 2
local REST = CFrame.new()

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / (b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

-- sobe, fica e desce: 0 fora de (a, d), 1 entre b e c
local function hold(t: number, a: number, b: number, c: number, d: number): number
	return smooth(ramp(t, a, b)) * (1 - smooth(ramp(t, c, d)))
end

-- Uma perna que é uma peça só, com o ponto do quadril a h do chão: o pé vai para dz (positivo = para trás) e sobe lift, girado pitch graus em volta de um
-- ponto toe na frente dele (negativo = o calcanhar levanta e a ponta do dedo fica)
local function leg(h: number, dz: number, lift: number, pitch: number, toe: number): CFrame
	return CFrame.new(0, lift - h, dz - toe) * CFrame.Angles(math.rad(pitch), 0, 0) * CFrame.new(0, h, toe)
end

-- O passo de um pé: p de 0 a 1 (0 = pisou lá na frente). Na parte duty ele está no chão e vai para trás na conta certa (o corpo anda o mesmo tanto para a
-- frente); no resto volta pelo ar. Devolve onde ele está (de -1, na frente, a 1, atrás), a parte do chão e a parte do ar (cada uma de 0 a 1; -1 = na outra)
local function pace(p: number, duty: number): (number, number, number)
	p %= 1
	if p < duty then
		return 2 * p / duty - 1, p / duty, -1
	end
	local q = (p - duty) / (1 - duty)
	return 1 - 2 * smooth(q), -1, q
end

type Act = (t: number, speed: number, out: { [string]: CFrame }) -> ()
local ACTS: { [string]: { [string]: Act } } = {}
local STRIDE: { [string]: { [string]: number } } = {}

---------------------------------------------------------------------
-- pombo
---------------------------------------------------------------------

local PIGEON = { Hip = 0.32, Duty = 0.62, Toe = 0.17, Bob = 0.085, Beat = 55 }
STRIDE.Pombo = { Walk = 0.36 }
ACTS.Pombo = {}

local function pigeonFoot(p: number): CFrame
	local at, ground, air = pace(p, PIGEON.Duty)
	local dz = at * STRIDE.Pombo.Walk * PIGEON.Duty / 2
	if ground >= 0 then
		return leg(PIGEON.Hip, dz, 0, -24 * smooth(ramp(ground, 0.68, 1)), PIGEON.Toe)
	end
	return leg(PIGEON.Hip, dz, 0.09 * math.sin(math.pi * air), -24 - 26 * math.sin(math.pi * air) + 24 * air, PIGEON.Toe)
end

function ACTS.Pombo.Walk(t, _speed, out)
	out.PeE, out.PeD = pigeonFoot(t), pigeonFoot(t + 0.5)
	-- a cada pé que pisa (duas vezes por passo) a cabeça dá a estocada e depois fica parada no ar, com o corpo alcançando
	local u = (2 * t + 0.055) % 1
	local z = if u < 0.35 then 2 * smooth(u / 0.35) - 1 else 1 - 2 * (u - 0.35) / 0.65
	local rock = math.sin(PI2 * t)
	out.Corpo = CFrame.new(0, 0.012 * math.cos(2 * PI2 * t), 0) * CFrame.Angles(0, math.rad(2.5) * rock, math.rad(3) * rock)
	out.Cabeca = CFrame.new(0, 0.012 * z, -PIGEON.Bob * z) * CFrame.Angles(math.rad(-7) * z, 0, math.rad(-3) * rock)
	out.AsaE, out.AsaD = REST, REST
end

function ACTS.Pombo.Peck(t, _speed, out)
	local down = hold(t, 0, 0.16, 0.86, 1)
	local dip = 0
	if t > 0.13 and t < 0.88 then
		dip = math.abs(math.sin(math.pi * 3 * (t - 0.13) / 0.75)) ^ 0.8
	end
	local body = CFrame.Angles(math.rad(-30), 0, 0)
	local reach = 0.62 + 0.38 * dip
	local neck = CFrame.Angles(math.rad(-80) * reach, 0, 0) * CFrame.new(0, 0.17 * reach, -0.043 * reach)
	out.Corpo = out.Corpo:Lerp(body, down)
	out.Cabeca = out.Cabeca:Lerp(neck, down)
end

function ACTS.Pombo.Look(t, _speed, out)
	local on = hold(t, 0, 0.08, 0.92, 1)
	local yaw = 62 * hold(t, 0.03, 0.09, 0.32, 0.38) - 74 * hold(t, 0.32, 0.38, 0.62, 0.68) + 20 * hold(t, 0.62, 0.68, 0.92, 1)
	local tilt = 24 * hold(t, 0.66, 0.72, 0.9, 0.97)
	out.Corpo = out.Corpo:Lerp(CFrame.Angles(math.rad(5), 0, 0), on)
	out.Cabeca = out.Cabeca:Lerp(CFrame.new(0, 0.05, 0) * CFrame.Angles(0, math.rad(yaw), math.rad(tilt)), on)
end

-- a asa fechada aponta para trás com as costas dela para fora: 120 graus em volta de (1, 1, 1) põem a ponta para o lado e as costas para cima. Na esquerda é
-- o espelho. beat = o quanto ela está levantada (graus); twist = a beirada da frente para baixo na descida
local OPEN_D, OPEN_E = Vector3.new(1, 1, 1).Unit, Vector3.new(1, -1, -1).Unit
local function wings(out: { [string]: CFrame }, open: number, beat: number, twist: number)
	local turn = math.rad(120) * open
	out.AsaD = CFrame.Angles(0, 0, math.rad(beat * open)) * CFrame.Angles(math.rad(-twist * open), 0, 0) * CFrame.fromAxisAngle(OPEN_D, turn)
	out.AsaE = CFrame.Angles(0, 0, math.rad(-beat * open)) * CFrame.Angles(math.rad(-twist * open), 0, 0) * CFrame.fromAxisAngle(OPEN_E, turn)
end

local function airborne(out: { [string]: CFrame }, open: number, lift: number)
	out.Corpo = CFrame.new(0, lift * open, 0) * CFrame.Angles(math.rad(7 * open), 0, 0)
	out.Cabeca = CFrame.new(0, -0.05 * open, -0.1 * open) * CFrame.Angles(math.rad(-24 * open), 0, 0)
	local feet = CFrame.new(0, 0.1 * open, 0.1 * open) * CFrame.Angles(math.rad(-98 * open), 0, 0)
	out.PeE, out.PeD = feet, feet
end

function ACTS.Pombo.Fly(t, speed, out)
	local up = math.sin(PI2 * t)
	airborne(out, speed, -0.05 * up)
	wings(out, speed, PIGEON.Beat * up + 6, 18 * math.cos(PI2 * t))
end

function ACTS.Pombo.Glide(t, speed, out)
	airborne(out, speed, 0)
	wings(out, speed, 6 + 12 * math.sin(math.pi * math.clamp(t, 0, 1)), 0)
end

---------------------------------------------------------------------
-- caranguejo
---------------------------------------------------------------------

-- HipX, HipY = o ombro da pata; ToeX = onde a ponta dela pega no chão; Swing = o quanto a ponta vai para cada lado; Hold = as garras de guarda, em graus
local CRAB = { Duty = 0.58, Swing = 0.155, Lift = 0.17, HipX = 0.56, HipY = 0.42, ToeX = 1.12, Hold = 20, Eye = 0.07 }
-- a onda: cada pata sai um terço de passo depois da outra, e um lado fica no contratempo do outro
local LEGS = {
	{ Label = "Pata1D", Side = 1, Phase = 0 }, { Label = "Pata2D", Side = 1, Phase = 0.33 }, { Label = "Pata3D", Side = 1, Phase = 0.67 },
	{ Label = "Pata1E", Side = -1, Phase = 0.5 }, { Label = "Pata2E", Side = -1, Phase = 0.83 }, { Label = "Pata3E", Side = -1, Phase = 0.17 },
}
STRIDE.Caranguejo = { Walk = 2 * CRAB.Swing / CRAB.Duty }
ACTS.Caranguejo = {}

-- a pata é uma peça só: gira no ombro e desliza um pouco para dentro ou para fora do casco, para a ponta ficar certinha onde tem de estar
local function crabLeg(side: number, dx: number, lift: number): CFrame
	local vx, vy = side * (CRAB.ToeX - CRAB.HipX), -CRAB.HipY
	local wx, wy = vx + dx, vy + lift
	local turn = math.atan2(wy, wx) - math.atan2(vy, vx)
	local c, s = math.cos(turn), math.sin(turn)
	return CFrame.new(wx - (c * vx - s * vy), wy - (s * vx + c * vy), 0) * CFrame.Angles(0, 0, turn)
end

function ACTS.Caranguejo.Walk(t, speed, out)
	for _, leg_ in LEGS do
		local at, _, air = pace(t + leg_.Phase, CRAB.Duty)
		local up = if air >= 0 then CRAB.Lift * math.sin(math.pi * air) * speed else 0
		out[leg_.Label] = crabLeg(leg_.Side, -at * CRAB.Swing, up)
	end
	local rock = math.sin(PI2 * t) * speed
	out.Corpo = CFrame.new(0, 0.03 * math.abs(rock), 0) * CFrame.Angles(math.rad(3), 0, math.rad(3.5) * rock)
	out.GarraD = CFrame.Angles(math.rad(CRAB.Hold + 7 * rock), 0, 0)
	out.GarraE = CFrame.Angles(math.rad(CRAB.Hold - 7 * rock), 0, 0)
	out.DedoD, out.DedoE = CFrame.Angles(math.rad(6), 0, 0), CFrame.Angles(math.rad(6), 0, 0)
	out.Olhos = REST
end

-- clac, clac: duas beliscadas rápidas, uma vez a cada `every` s (de 0 a 1)
local function clack(t: number, every: number): number
	local u = (t % every) / 0.62
	return if u < 1 then math.abs(math.sin(PI2 * u)) else 0
end

function ACTS.Caranguejo.Stop(t, speed, out)
	local right, left = clack(t, 2.9), clack(t + 1.3, 3.7)
	local breath = math.sin(1.9 * t)
	out.Corpo = out.Corpo:Lerp(CFrame.new(0, 0.012 * breath, 0) * CFrame.Angles(math.rad(3 + 1.2 * breath), 0, 0), speed)
	out.GarraD = out.GarraD:Lerp(CFrame.Angles(math.rad(CRAB.Hold + 14 * right + 2 * breath), 0, 0), speed)
	out.GarraE = out.GarraE:Lerp(CFrame.Angles(math.rad(CRAB.Hold + 14 * left - 2 * breath), 0, 0), speed)
	out.DedoD = out.DedoD:Lerp(CFrame.Angles(math.rad(6 + 34 * right), 0, 0), speed)
	out.DedoE = out.DedoE:Lerp(CFrame.Angles(math.rad(6 + 34 * left), 0, 0), speed)
	-- olha para um lado, para a frente e para o outro
	local side = math.clamp(2.4 * math.sin(0.9 * t), -1, 1) * math.clamp(3 * math.sin(0.37 * t), 0, 1)
	out.Olhos = CFrame.new(CRAB.Eye * side * speed, 0, 0.012 * math.abs(side) * speed)
end

function ACTS.Caranguejo.Threat(t, speed, out)
	local shake = math.sin(17 * t)
	local snap = math.abs(math.sin(8.5 * t))
	out.Corpo = out.Corpo:Lerp(CFrame.new(0, 0.05, 0.03) * CFrame.Angles(math.rad(15), 0, math.rad(2) * shake), speed)
	out.GarraD = out.GarraD:Lerp(CFrame.Angles(0, 0, math.rad(-20)) * CFrame.Angles(math.rad(74 + 5 * shake), 0, 0), speed)
	out.GarraE = out.GarraE:Lerp(CFrame.Angles(0, 0, math.rad(20)) * CFrame.Angles(math.rad(74 - 5 * shake), 0, 0), speed)
	out.DedoD = out.DedoD:Lerp(CFrame.Angles(math.rad(8 + 38 * snap), 0, 0), speed)
	out.DedoE = out.DedoE:Lerp(CFrame.Angles(math.rad(46 - 38 * snap), 0, 0), speed)
end

---------------------------------------------------------------------

function CritterMoves.Gaze(kind: string, yaw: number, amount: number, out: { [string]: CFrame })
	if kind == "Caranguejo" then
		-- as pupilas não giram: andam para o lado dentro do branco (uns 50 graus já é o canto do olho)
		local side = -math.clamp(yaw / 0.9, -1, 1)
		out.Olhos = out.Olhos:Lerp(CFrame.new(CRAB.Eye * side, 0, 0.012 * math.abs(side)), amount)
	end
end

function CritterMoves.Stride(kind: string, state: string): number
	return STRIDE[kind][state]
end

function CritterMoves.Has(kind: string, state: string): boolean
	return ACTS[kind] ~= nil and ACTS[kind][state] ~= nil
end

function CritterMoves.Pose(kind: string, state: string, t: number, speed: number, out: { [string]: CFrame })
	ACTS[kind][state](t, speed, out)
end

return CritterMoves
