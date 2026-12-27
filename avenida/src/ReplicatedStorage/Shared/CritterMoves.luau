--[[
	CritterMoves: como cada bicho da rua e do mar se mexe (os rótulos e os pontos das juntas de cada um no Config.CritterLook). Puro: só CFrame e
	Vector3 (o Lune testa com o @lune/roblox). Tudo no quadro do modelo: a cara para -Z, a esquerda dele em -X.
	  • CritterMoves.Pose(bicho, estado, t, speed, out)
	      escreve em out[rótulo] o quanto a junta gira (e anda) em volta do ponto dela. out é do chamador e se usa de novo todo quadro: aqui não nasce
	      tabela nenhuma. Rótulo que o estado não mexe fica como estava
	  • CritterMoves.Stride(bicho, estado, speed) -> studs
	      o chão que cabe num passo inteiro (as duas pernas, ou as quatro patas). Nos estados de andar, t é o PASSO, não o relógio: quem chama soma
	      studs andados / Stride, e aí o pé fica parado no chão enquanto o corpo passa por cima, em qualquer velocidade
	Pombo (as pernas são do Walk; parado, ele fica com os pés onde estavam, e Peck e Look vão POR CIMA de um Walk no mesmo quadro):
	  Walk  t = o passo                         a cabeça fica parada no ar e vai para a frente de uma vez, a cada pé que pisa; speed = quanto ele VIRA num
	                                            passo inteiro (radianos, + para a esquerda dele): o pé que pisou não roda com o corpo
	  Peck  t = de 0 a 1, a parada inteira      três bicadas: quem desce é o pescoço, o corpo só acompanha
	  Look  t = de 0 a 1, a parada inteira      olha para um lado, para o outro, e entorta a cabeça
	  Fly   t = as batidas de asa; speed = de 0 (asa fechada) a 1 (aberta)
	  Glide t = de 0 a 1, o voo parado          speed como no Fly
	Caranguejo (Spin, Stop e Threat vão POR CIMA de um Walk no mesmo quadro):
	  Walk   t = o passo, e anda de lado: para a direita dele t cresce, para a esquerda diminui; speed = de 0 (parado: a pata que estava no ar desce onde
	         está) a 1. As seis patas em onda, da frente para trás, e um lado sempre no contratempo do outro
	  Spin   t = o quanto ele já virou / Stride (aqui, em RADIANOS; para a esquerda dele t cresce); speed = o quanto está virando (0 a 1): dá passinhos em
	         volta de si, e a pata que está no chão fica onde pisou enquanto o corpo roda
	  Stop   t = o relógio (s); speed = o quanto já parou (de 0 a 1): belisca o ar, ora com uma garra, ora com a outra, e olha em volta
	  Threat t = o relógio (s); speed = o quanto as garras já subiram (de 0 a 1)
	  • CritterMoves.Tread(c, x, z, giro, dt, out)      (só ele, uma vez por quadro, depois do Walk e do Spin; c = o do CritterRules, no lugar x, z)
	      segura no mundo a pata que pisou: ela não sai do lugar quando ele arranca, para, vira, raspa na beira da areia ou o quadro demora (guarda isso em
	      c.Feet; quem para de chamar põe nil lá)
	Cachorro (de pé, andando, trotando e correndo é uma coisa só, sem pulo de um para o outro; o Scratch vai POR CIMA do Sit):
	  Walk    t = o passo; speed = de 0 (parado de pé) a 1
	  Trot    t = o passo; speed = de 0 (o Walk inteiro) a 1 (trota: as patas em X) e a 2 (corre aos saltos, de orelha para trás)
	  Sit     t = o relógio (s); speed = o quanto já sentou (de 0, de pé, a 1): abana o rabo e entorta a cabeça
	  Scratch t = de 0 a 1, a coçada inteira: a pata de trás sobe na orelha; speed = o quanto ela aparece (chamado no meio, ele larga: de 1 a 0)
	Gato (Walk, Trot e Sit como no cachorro; ele anda de nariz em pé, rebolando, e o rabo faz um S):
	  Lick    como o Scratch: lambe a pata da frente e passa ela na cara
	  • CritterMoves.Stroll(bicho, m, mania, relógio, dt, out)      (só o Cachorro e o Gato, uma vez por quadro, depois do CritterRules.PetStep)
	      a pose de agora de quem passeia com o dono (m = o do PetStep; mania = o estado dela: Scratch ou Lick): sentado, com a mania, ou no passo em que ele
	      estiver. Aqui a pata que está no chão fica onde pisou, no mundo, mesmo quando ele arranca, para, muda de passo ou vira (guarda isso em m.Feet)
	Gaivota (desenhada de asa aberta e reta; quem voa em círculo é o WorldLifeRules.Gull):
	  Flap  t = as batidas de asa; speed = o quanto ela bate (0 = plana): a mão da asa vem atrasada, dobra na subida e estica na descida
	  Glide t = o relógio (s); speed = o quanto dele aparece, com o sinal do lado da curva (de -1 a 1; + = a direita dela): POR CIMA do Flap: olha para
	        baixo de um lado e do outro, as asas tremem no vento e o rabo torce para a curva. Com os dois em 0 ela plana parada (a pose de longe)
	Golfinho (desenhado reto, o nariz para a frente; quem o leva no arco é o WorldLifeRules.Leap, com o nariz na direção do voo):
	  Leap  t = de 0 a 1 do salto; speed = o quanto ele se arqueia (1): sai da água batendo a cauda, dobra o corpo no alto, dá tchau com a nadadeira e
	        estica para furar a água
	  Flip  igual, mas dá uma cambalhota inteira para a frente, encolhido
	Peixe (igual, no mesmo arco):
	  Leap  t = de 0 a 1 do salto; speed = o quanto ele se debate (1): o corpo dobra para um lado e para o outro, a cauda atrás, as nadadeiras do peito
	        batem de susto e a crista levanta fora da água
	  • CritterMoves.Gaze(bicho, giro, quanto, out)
	      olha para o lado: giro em radianos (positivo = para a esquerda dele); quanto = de 0 (olha para onde estava olhando) a 1. O caranguejo só mexe as
	      pupilas; o cachorro vira a cabeça e olha para cima, para a cara de gente
	Quem fica parado no lugar (o porco do telhado do Banco, no CofraoWorld):
	  • CritterMoves.Blink(t, every, shut) -> está de olho fechado?      a cada `every` s, por `shut` s; uma vez em cada três, duas piscadas seguidas
	  • CritterMoves.EarFlap(t, every, time, flaps, angle) -> graus?     a cada `every` s, `flaps` abanadas em `time` s, cada vez menores; nil = parada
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

local PIGEON = { Hip = 0.32, Side = 0.145, Duty = 0.62, Toe = 0.17, Bob = 0.085, Beat = 55 }
STRIDE.Pombo = { Walk = 0.36 }
ACTS.Pombo = {}

-- x = o lado do pé; turn = o quanto o corpo vira num passo inteiro. Quem está no chão fica parado enquanto o corpo faz a curva por cima: visto do corpo, o pé
-- anda num círculo em volta do meio da curva (que fica Walk / turn para a esquerda) e roda ao contrário
local function pigeonFoot(p: number, x: number, turn: number): CFrame
	local at, ground, air = pace(p, PIGEON.Duty)
	local gone = at * PIGEON.Duty / 2 -- passos, desde o meio da pisada
	local path = CFrame.new(0, 0, gone * STRIDE.Pombo.Walk)
	if math.abs(turn) > 1e-3 then
		local a, r = gone * turn, x + STRIDE.Pombo.Walk / turn
		path = CFrame.new((math.cos(a) - 1) * r, 0, math.sin(a) * r) * CFrame.Angles(0, -a, 0)
	end
	if ground >= 0 then
		return path * leg(PIGEON.Hip, 0, 0, -24 * smooth(ramp(ground, 0.68, 1)), PIGEON.Toe)
	end
	return path * leg(PIGEON.Hip, 0, 0.09 * math.sin(math.pi * air), -24 - 26 * math.sin(math.pi * air) + 24 * air, PIGEON.Toe)
end

function ACTS.Pombo.Walk(t, turn, out)
	out.PeE, out.PeD = pigeonFoot(t, -PIGEON.Side, turn), pigeonFoot(t + 0.5, PIGEON.Side, turn)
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
-- Whirl = o quanto o corpo roda para cada lado da pata que está no chão, quando ele vira no lugar (radianos)
local CRAB = { Duty = 0.58, Swing = 0.155, Lift = 0.17, HipX = 0.56, HipY = 0.42, ToeX = 1.12, Hold = 20, Eye = 0.07, Whirl = 0.2 }
-- a onda: cada pata sai um terço de passo depois da outra, e um lado fica no contratempo do outro. Hip e Toe = o ombro e a ponta dela, desenhados; Rest =
-- de um até a outra, Long = o tamanho disso, Rise e Back = o quanto ela já sobe e já está virada no desenho (uma vez só: não mudam)
local function crabRow(label: string, side: number, phase: number, hipZ: number, toeZ: number): any
	local hip, toe = Vector3.new(side * CRAB.HipX, CRAB.HipY, hipZ), Vector3.new(side * CRAB.ToeX, 0, toeZ)
	local rest = toe - hip
	return {
		Label = label, Side = side, Phase = phase, Hip = hip, Toe = toe, Rest = rest, Long = rest.Magnitude,
		Rise = math.atan2(rest.Y, math.sqrt(rest.X ^ 2 + rest.Z ^ 2)), Back = CFrame.Angles(0, -math.atan2(-rest.Z, rest.X), 0),
	}
end
local LEGS = {
	crabRow("Pata1D", 1, 0, -0.1, -0.23), crabRow("Pata2D", 1, 0.33, 0.12, 0.17), crabRow("Pata3D", 1, 0.67, 0.31, 0.55),
	crabRow("Pata1E", -1, 0.5, -0.1, -0.23), crabRow("Pata2E", -1, 0.83, 0.12, 0.17), crabRow("Pata3E", -1, 0.17, 0.31, 0.55),
}
STRIDE.Caranguejo = { Walk = 2 * CRAB.Swing / CRAB.Duty, Spin = 2 * CRAB.Whirl / CRAB.Duty }
ACTS.Caranguejo = {}

-- a pata é uma peça só: gira no ombro e desliza um pouco para dentro ou para fora do casco, para a ponta ficar certinha onde tem de estar (x, y, z)
local function crabLeg(leg_: any, x: number, y: number, z: number): CFrame
	local want = Vector3.new(x, y, z) - leg_.Hip
	local rise = math.atan2(want.Y, math.sqrt(want.X ^ 2 + want.Z ^ 2)) - leg_.Rise
	local turn = CFrame.Angles(0, math.atan2(-want.Z, want.X), 0) * CFrame.Angles(0, 0, rise) * leg_.Back
	return CFrame.new(want - turn * leg_.Rest) * turn
end

-- onde a ponta dela está agora
local function crabToe(leg_: any, out: { [string]: CFrame }): Vector3
	return leg_.Hip + out[leg_.Label] * leg_.Rest
end

function ACTS.Caranguejo.Walk(t, speed, out)
	for _, leg_ in LEGS do
		local at, _, air = pace(t + leg_.Phase, CRAB.Duty)
		local up = if air >= 0 then CRAB.Lift * math.sin(math.pi * air) * speed else 0
		out[leg_.Label] = crabLeg(leg_, leg_.Toe.X - at * CRAB.Swing, up, leg_.Toe.Z)
	end
	local rock = math.sin(PI2 * t) * speed
	out.Corpo = CFrame.new(0, 0.03 * math.abs(rock), 0) * CFrame.Angles(math.rad(3), 0, math.rad(3.5) * rock)
	out.GarraD = CFrame.Angles(math.rad(CRAB.Hold + 7 * rock), 0, 0)
	out.GarraE = CFrame.Angles(math.rad(CRAB.Hold - 7 * rock), 0, 0)
	out.DedoD, out.DedoE = CFrame.Angles(math.rad(6), 0, 0), CFrame.Angles(math.rad(6), 0, 0)
	out.Olhos = REST
end

function ACTS.Caranguejo.Spin(t, speed, out)
	for _, leg_ in LEGS do
		local at, _, air = pace(t + leg_.Phase, CRAB.Duty)
		local up = if air >= 0 then CRAB.Lift * math.sin(math.pi * air) * speed else 0
		-- o corpo roda para um lado e a pata que está no chão, para o outro, em volta do meio dele. O tanto que o Walk já tinha posto nela (de lado) só roda
		-- junto enquanto ele vira: andando, é para o lado mesmo
		local walked = crabToe(leg_, out) - leg_.Toe
		local toe = CFrame.Angles(0, -at * CRAB.Whirl, 0) * leg_.Toe + CFrame.Angles(0, -at * CRAB.Whirl * speed, 0) * Vector3.new(walked.X, 0, 0)
		out[leg_.Label] = crabLeg(leg_, toe.X, math.max(walked.Y, up), toe.Z)
	end
end

-- A pata que pisou fica lá (X, Z, no mundo). DX, DZ = o quanto ela está longe de onde o passo a quer: some enquanto ela está no ar. Quem ficou mais de Far
-- para trás, ou esticada mais de Out para fora do casco, dá um passinho (Hop, de 0 a 1, em Time s)
type CrabFoot = { X: number, Z: number, DX: number, DZ: number, Down: boolean, Hop: number? }
local TREAD = { Low = 0.004, Far = 0.2, Out = 0.2, Time = 0.1, Up = 0.1, Soft = 20 }

function CritterMoves.Tread(c: any, x: number, z: number, yaw: number, dt: number, out: { [string]: CFrame })
	local feet: { [string]: CrabFoot } = c.Feet or {}
	c.Feet = feet
	local cos, sin = math.cos(yaw), math.sin(yaw)
	for _, leg_ in LEGS do
		local toe = crabToe(leg_, out)
		local up = toe.Y
		local f = feet[leg_.Label]
		if not f then
			f = { X = 0, Z = 0, DX = 0, DZ = 0, Down = false }
			feet[leg_.Label] = f
		end
		if f.Down then
			local wx, wz = f.X - x, f.Z - z
			f.DX, f.DZ = wx * cos - wz * sin - toe.X, wx * sin + wz * cos - toe.Z
			local long = (Vector3.new(toe.X + f.DX, 0, toe.Z + f.DZ) - leg_.Hip).Magnitude - leg_.Long
			local late = long > TREAD.Out or f.DX ^ 2 + f.DZ ^ 2 > TREAD.Far ^ 2
			if late or up > TREAD.Low then
				f.Down, f.Hop = false, if late then 0 else nil
			end
		end
		if not f.Down then
			local soft = math.max(1 - TREAD.Soft * dt, 0)
			f.DX, f.DZ = f.DX * soft, f.DZ * soft
			if f.Hop then
				f.Hop = math.min(f.Hop + dt / TREAD.Time, 1)
				up = math.max(up, TREAD.Up * math.sin(math.pi * f.Hop :: number))
			end
			if up <= TREAD.Low then
				local px, pz = toe.X + f.DX, toe.Z + f.DZ
				f.X, f.Z, f.Down, f.Hop = x + px * cos + pz * sin, z - px * sin + pz * cos, true, nil
			end
		end
		out[leg_.Label] = crabLeg(leg_, toe.X + f.DX, if f.Down then 0 else up, toe.Z + f.DZ)
	end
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
-- cachorro
---------------------------------------------------------------------

local function mix(a: number, b: number, u: number): number
	return a + (b - a) * u
end

-- Uma pata de duas peças, vista de lado: H = o ombro ou o quadril, K = o joelho, S = a ponta do dedo no chão (y, z do desenho)
type Limb = { HY: number, HZ: number, KY: number, KZ: number, SZ: number }

-- O pé manda: ele fica fz para trás do lugar do desenho e fy acima do chão, com a canela inclinada tilt graus em volta da ponta do dedo (negativo = o
-- calcanhar levanta e o joelho vai para a frente). A coxa liga o joelho ao quadril, que o corpo levou hy para cima e hz para trás, e corre um pouco para
-- dentro ou para fora do corpo no lugar de esticar. Devolve a coxa e a canela
local function limb(l: Limb, hy: number, hz: number, fy: number, fz: number, tilt: number): (CFrame, CFrame)
	local a = math.rad(tilt)
	local c, s = math.cos(a), math.sin(a)
	local uy, uz = l.KY, l.KZ - l.SZ
	local ky, kz = fy + c * uy - s * uz - l.HY, l.SZ + fz + s * uy + c * uz - l.HZ
	local vy, vz = l.KY - l.HY, l.KZ - l.HZ
	local turn = math.atan2(kz - hz, ky - hy) - math.atan2(vz, vy)
	turn -= PI2 * math.floor(turn / PI2 + 0.5)
	local ct, st = math.cos(turn), math.sin(turn)
	return CFrame.new(0, ky - (ct * vy - st * vz), kz - (st * vy + ct * vz)) * CFrame.Angles(turn, 0, 0), CFrame.Angles(a - turn, 0, 0)
end

-- o quanto um ponto (y, z) anda quando o corpo gira pitch radianos em volta de (py, pz) e anda (by, bz)
local function carried(y: number, z: number, py: number, pz: number, pitch: number, by: number, bz: number): (number, number)
	local c, s = math.cos(pitch), math.sin(pitch)
	local dy, dz = y - py, z - pz
	return by + c * dy - s * dz - dy, bz + s * dy + c * dz - dz
end

-- Um jeito de andar: Reach = o quanto o pé vai para a frente e para trás; Duty = a parte do passo em que ele está no chão; Push = o calcanhar que levanta
-- no fim (graus); Fold = o quanto a pata dobra no ar; Bob = o sobe e desce; Rear = o galope do corpo (graus); as fases (quando cada pata pisa)
type Gait = { Reach: number, Duty: number, Lift: number, Push: number, Fold: number, Bob: number, Rear: number, FE: number, FD: number, TE: number, TD: number }
local DOG_BODY = { Y = 0.93, Z = 0.36 }
local DOG_FRONT: Limb = { HY = 0.95, HZ = -0.36, KY = 0.5, KZ = -0.4, SZ = -0.53 }
local DOG_BACK: Limb = { HY = 0.93, HZ = 0.36, KY = 0.54, KZ = 0.255, SZ = 0.27 }
local DOG: { Gait } = {
	{ Reach = 0.2, Duty = 0.62, Lift = 0.09, Push = 16, Fold = 22, Bob = 0.012, Rear = 0, TE = 0, FE = 0.66, TD = 0.5, FD = 0.16 },
	{ Reach = 0.28, Duty = 0.42, Lift = 0.13, Push = 26, Fold = 26, Bob = 0.04, Rear = 0, TE = 0, FE = 0.5, TD = 0.5, FD = 0 },
	{ Reach = 0.4, Duty = 0.3, Lift = 0.17, Push = 32, Fold = 30, Bob = 0.07, Rear = 8, TE = 0, FE = 0.52, TD = 0.9, FD = 0.4 },
}
-- as patas: a fase dela no Gait (Leg), as juntas dela, onde ela pisa parada (X, Z), o quanto pisa para trás (Back) e para o meio (In) disso andando, e com
-- qual ela anda em par
type Paw = { Leg: string, Top: string, Low: string?, X: number, Z: number, Back: number, In: number?, Pair: number }
local DOG_PAWS: { Paw } = {
	{ Leg = "FE", Top = "CoxaFE", Low = "CanelaFE", X = -0.2, Z = -0.53, Back = 0.02, Pair = 1 },
	{ Leg = "FD", Top = "CoxaFD", Low = "CanelaFD", X = 0.2, Z = -0.53, Back = 0.02, Pair = 2 },
	{ Leg = "TE", Top = "CoxaTE", Low = "CanelaTE", X = -0.21, Z = 0.27, Back = 0.09, Pair = 2 },
	{ Leg = "TD", Top = "CoxaTD", Low = "CanelaTD", X = 0.21, Z = 0.27, Back = 0.09, Pair = 1 },
}
STRIDE.Cachorro = { Walk = 2 * DOG[1].Reach / DOG[1].Duty }
ACTS.Cachorro = {}

-- entre que dois jeitos ele está (run: 0 = anda, 1 = trota, 2 = corre) e quanto já foi para o segundo
local function between(list: { Gait }, run: number): (Gait, Gait, number)
	local k = math.floor(math.clamp(run, 0, 1.999))
	return list[1 + k], list[2 + k], run - k
end

local function strideOf(list: { Gait }, run: number): number
	local a, b, u = between(list, run)
	return 2 * mix(a.Reach, b.Reach, u) / mix(a.Duty, b.Duty, u)
end

-- para onde o passo leva a pata (o quanto para o lado e para trás) e em que parte dele ela está (a do chão e a do ar, como no pace)
local function stepOf(list: { Gait }, paw: Paw, t: number, run: number, amp: number): (number, number, number, number)
	local a, b, u = between(list, run)
	local at, ground, air = pace(t + mix((a :: any)[paw.Leg], (b :: any)[paw.Leg], u), mix(a.Duty, b.Duty, u))
	local dx = -math.sign(paw.X) * (paw.In or 0) * (1 - 0.6 * math.max(run - 1, 0)) * amp
	return dx, (at * mix(a.Reach, b.Reach, u) + paw.Back) * amp, ground, air
end

-- Uma pisada: a pata que está no chão (Down) fica onde pisou, no mundo (X, Z), com o bicho arrancando, parando, mudando de passo ou virando. DX e DZ = o
-- quanto ela está fora do lugar que o passo pede; no ar ela acerta isso (Air = em que parte do ar ela estava). Longe demais, ou ele parou, ela dá um passinho
-- só dela até o lugar (Fix, de 0 a 1), e Up é a altura dele
type Foot = { X: number, Z: number, Down: boolean, DX: number, DZ: number, Air: number, Fix: number?, Up: number }
type Feet = { [string]: Foot }

-- a pata que pisou mais para o lado (dx) do que o ombro está: a perna inclina no ombro (a h do chão), e a ponta dela continua no chão
local function leaned(h: number, dx: number): CFrame
	return CFrame.new(0, math.sqrt(h * h - dx * dx) - h, 0) * CFrame.Angles(0, 0, math.asin(math.clamp(dx / h, -0.5, 0.5)))
end

-- run: 0 = anda, 1 = trota, 2 = corre; amp: de 0 (parado de pé) a 1; feet = as pisadas dele (nil: só o passo, sem corrigir nada)
local function dogGait(t: number, run: number, amp: number, out: { [string]: CFrame }, feet: Feet?)
	local a, b, u = between(DOG, run)
	local duty = mix(a.Duty, b.Duty, u)
	local lift, push, fold = mix(a.Lift, b.Lift, u) * amp, mix(a.Push, b.Push, u) * amp, mix(a.Fold, b.Fold, u) * amp
	local fast = math.max(run - 1, 0)
	-- o corpo: mais baixo no meio do apoio; correndo, ele empina e mergulha
	local beat = PI2 * (t - duty / 2)
	local rear = math.rad(mix(a.Rear, b.Rear, u) * amp) * math.sin(beat - 0.6)
	local by = -mix(a.Bob, b.Bob, u) * amp * math.cos(2 * beat) * (1 - 0.7 * fast) - 0.05 * fast * amp + 0.05 * fast * amp * math.cos(beat)
	local roll = math.sin(PI2 * t) * amp * (1 - fast)
	out.Corpo = CFrame.new(0, by, 0) * CFrame.Angles(rear, math.rad(2.5) * roll, math.rad(2) * roll)
	local fy, fz = carried(DOG_FRONT.HY, DOG_FRONT.HZ, DOG_BODY.Y, DOG_BODY.Z, rear, by, 0)

	for i, paw in DOG_PAWS do
		local front = i <= 2
		local l = if front then DOG_FRONT else DOG_BACK
		local _, dz, ground, air = stepOf(DOG, paw, t, run, amp)
		local up = if ground >= 0 then 0 else lift * math.sin(math.pi * air)
		local tilt = if ground >= 0 then -push * smooth(ramp(ground, 0.45, 1)) else -push * (1 - air) - fold * math.sin(math.pi * air)
		local f = if feet then feet[paw.Leg] else nil
		if f then
			dz, up, tilt = dz + f.DZ, up + f.Up, tilt - 220 * f.Up
		end
		local thigh, shin = limb(l, if front then fy else by, if front then fz else 0, up, dz, tilt)
		out[paw.Top] = if f then leaned(l.HY - up, f.DX) * thigh else thigh
		out[paw.Low :: string] = shin
	end

	-- a cabeça fica no lugar enquanto o corpo balança; a orelha e a língua chegam atrasadas
	local late = math.sin(2 * beat - 0.9) * amp
	out.Cabeca = CFrame.Angles(-0.8 * rear + math.rad(2.5) * math.sin(2 * beat) * amp - math.rad(6) * fast * amp, math.rad(-2.5) * roll, math.rad(-3) * roll)
	out.Orelhas = CFrame.Angles(math.rad(-6 * amp - 34 * fast * amp + (5 + 6 * math.min(run, 1)) * late), 0, 0)
	out.Lingua = CFrame.Angles(math.rad((4 + 8 * math.min(run, 1)) * late), 0, math.rad(9) * math.sin(PI2 * t - 0.5) * amp)
	out.Rabo = CFrame.Angles(math.rad(8 + 34 * fast * amp + 4 * late), 0, 0) * CFrame.Angles(0, 0, math.rad(16 - 6 * fast) * math.sin(PI2 * t) * amp)
end

function ACTS.Cachorro.Walk(t, speed, out)
	dogGait(t, 0, speed, out)
end

function ACTS.Cachorro.Trot(t, speed, out)
	dogGait(t, speed, 1, out)
end

-- sentado: o bumbum desce e vem para a frente, o peito fica em cima das patas da frente (que não saem do lugar) e a de trás dobra do lado da barriga
local DOG_SIT = { Down = -0.62, Ahead = -0.22, Pitch = 49, Knee = -12, Step = -0.32 }

local function dogSeat(u: number, out: { [string]: CFrame }): (number, number, number)
	local pitch, by, bz = math.rad(DOG_SIT.Pitch) * u, DOG_SIT.Down * u, DOG_SIT.Ahead * u
	local fy, fz = carried(DOG_FRONT.HY, DOG_FRONT.HZ, DOG_BODY.Y, DOG_BODY.Z, pitch, by, bz)
	out.CoxaFE, out.CanelaFE = limb(DOG_FRONT, fy, fz, 0, 0, 0)
	out.CoxaFD, out.CanelaFD = out.CoxaFE, out.CanelaFE
	out.CoxaTE, out.CanelaTE = limb(DOG_BACK, by, bz, 0.08 * math.sin(math.pi * u), DOG_SIT.Step * u, DOG_SIT.Knee * u)
	out.CoxaTD, out.CanelaTD = out.CoxaTE, out.CanelaTE
	return pitch, by, bz
end

function ACTS.Cachorro.Sit(t, speed, out)
	local u = smooth(math.clamp(speed, 0, 1))
	local pitch, by, bz = dogSeat(u, out)
	local pant = math.sin(PI2 * 2.6 * t) * u
	out.Corpo = CFrame.new(0, by + 0.006 * pant, bz) * CFrame.Angles(pitch, 0, 0)
	-- "hã?": de vez em quando ele entorta a cabeça, ora para um lado, ora para o outro
	local cycle = t / 6.5
	local huh = hold(cycle % 1, 0.62, 0.66, 0.86, 0.9) * (if math.floor(cycle) % 2 == 0 then 1 else -1) * u
	out.Cabeca = CFrame.Angles(-pitch + math.rad(2) * pant, 0, math.rad(20) * huh)
	out.Orelhas = CFrame.Angles(math.rad(3) * pant, 0, 0)
	out.Lingua = CFrame.Angles(math.rad(9) * pant, 0, 0)
	-- o rabo abana rente ao chão (o giro é em volta do que está em pé no mundo, não no corpo)
	local wag = math.rad(34) * math.sin(PI2 * 2.1 * t) * u * (0.35 + 0.65 * math.clamp(2 * math.sin(0.8 * t) + 1, 0, 1))
	out.Rabo = CFrame.Angles(math.rad(8), 0, 0):Lerp(CFrame.Angles(-pitch, 0, 0) * CFrame.Angles(0, wag, 0) * CFrame.Angles(pitch + math.rad(6), 0, 0), u)
end

-- o giro que leva a direção a na direção b
local function aim(a: Vector3, b: Vector3): CFrame
	local axis = a:Cross(b)
	return if axis.Magnitude < 1e-5 then REST else CFrame.fromAxisAngle(axis.Unit, math.atan2(axis.Magnitude, a:Dot(b)))
end

-- a pata esquerda de trás na orelha: para onde vão a coxa e a canela (as direções do desenho e as da coçada)
local THIGH, SHIN = Vector3.new(0, DOG_BACK.KY - DOG_BACK.HY, DOG_BACK.KZ - DOG_BACK.HZ), Vector3.new(0, -DOG_BACK.KY, 0.1)
local SCRATCH_THIGH, SCRATCH_SHIN = Vector3.new(-0.75, 0.6, -0.42), Vector3.new(0.05, 0.95, -0.3)

function ACTS.Cachorro.Scratch(t, speed, out)
	local on = hold(t, 0, 0.2, 0.8, 1) * smooth(speed)
	local quick = if t > 0.15 and t < 0.85 then math.sin(PI2 * 7 * (t - 0.15) / 0.7) else 0
	local hip = CFrame.new(0, DOG_SIT.Down, DOG_SIT.Ahead)
	local up = aim(THIGH, SCRATCH_THIGH)
	local rub = CFrame.Angles(math.rad(13) * quick, 0, 0)
	out.CoxaTE = out.CoxaTE:Lerp(hip * rub * up, on)
	out.CanelaTE = out.CanelaTE:Lerp(up:Inverse() * CFrame.Angles(math.rad(12) * quick, 0, 0) * aim(SHIN, SCRATCH_SHIN), on)
	-- ele se inclina para a pata e entorta a cabeça em cima dela, tremendo junto
	out.Corpo = out.Corpo:Lerp(out.Corpo * CFrame.Angles(0, math.rad(6), math.rad(7)), on)
	out.Cabeca = out.Cabeca:Lerp(CFrame.Angles(math.rad(-DOG_SIT.Pitch + 4), math.rad(22), math.rad(30 + 4 * quick)), on)
	out.Orelhas = out.Orelhas:Lerp(CFrame.Angles(math.rad(-10 + 9 * quick), 0, 0), on)
end

---------------------------------------------------------------------
-- gato
---------------------------------------------------------------------

-- Cada pata é uma peça só, de ponta de cima escondida no corpo: X do meio, o quadril (HY, HZ), a ponta do dedo (SZ) e o calcanhar (EZ)
type Post = { HY: number, HZ: number, SZ: number, EZ: number }
local CAT_BODY = { Y = 0.74, Z = 0.32 }
local CAT_FRONT: Post = { HY = 0.74, HZ = -0.33, SZ = -0.4665, EZ = -0.278 }
local CAT_BACK: Post = { HY = 0.6, HZ = 0.31, SZ = 0.2395, EZ = 0.4345 }
local CAT: { Gait } = {
	{ Reach = 0.19, Duty = 0.62, Lift = 0.075, Push = 0, Fold = 7, Bob = 0.01, Rear = 0, TE = 0, FE = 0.68, TD = 0.5, FD = 0.18 },
	{ Reach = 0.28, Duty = 0.43, Lift = 0.1, Push = 0, Fold = 9, Bob = 0.025, Rear = 0, TE = 0, FE = 0.5, TD = 0.5, FD = 0 },
	{ Reach = 0.35, Duty = 0.3, Lift = 0.12, Push = 0, Fold = 10, Bob = 0.05, Rear = 9, TE = 0, FE = 0.52, TD = 0.92, FD = 0.42 },
}
-- (passarela: um pé na frente do outro)
local CAT_PAWS: { Paw } = {
	{ Leg = "FE", Top = "PataFE", X = -0.115, Z = -0.372, Back = 0.02, In = 0.045, Pair = 1 },
	{ Leg = "FD", Top = "PataFD", X = 0.115, Z = -0.372, Back = 0.02, In = 0.045, Pair = 2 },
	{ Leg = "TE", Top = "PataTE", X = -0.135, Z = 0.337, Back = 0.05, In = 0.045, Pair = 2 },
	{ Leg = "TD", Top = "PataTD", X = 0.135, Z = 0.337, Back = 0.05, In = 0.045, Pair = 1 },
}
STRIDE.Gato = { Walk = 2 * CAT[1].Reach / CAT[1].Duty }
ACTS.Gato = {}

-- a pata girada (turn) em volta do ponto da sola em z = pivot, que vai para dx, fy acima do chão e fz para trás
local function stood(l: Post, dx: number, fy: number, fz: number, turn: CFrame, pivot: number): CFrame
	return CFrame.new(dx, fy - l.HY, pivot + fz - l.HZ) * turn * CFrame.new(0, l.HY, l.HZ - pivot)
end

-- A pata que sai do quadril (o corpo levou ele hy e hz) e vai até o pé: corre por dentro do corpo quando os dois chegam perto, e por isso nunca se solta dele.
-- Com o pé atrás, quem fica no chão é a ponta do dedo; com ele na frente, o calcanhar
local function post(l: Post, dx: number, fy: number, fz: number, hy: number, hz: number, fold: number, lean: number?): CFrame
	local mid = (l.SZ + l.EZ) / 2
	local tilt = math.atan2(l.HZ + hz - mid - fz, l.HY + hy - fy) - math.atan2(l.HZ - mid, l.HY) - math.rad(fold)
	return stood(l, dx, fy, fz, CFrame.Angles(0, 0, lean or 0) * CFrame.Angles(tilt, 0, 0), if tilt > 0 then l.EZ else l.SZ)
end

local function catGait(t: number, run: number, amp: number, out: { [string]: CFrame }, feet: Feet?)
	local a, b, u = between(CAT, run)
	local duty = mix(a.Duty, b.Duty, u)
	local lift, fold = mix(a.Lift, b.Lift, u) * amp, mix(a.Fold, b.Fold, u) * amp
	local fast = math.max(run - 1, 0)
	local beat = PI2 * (t - duty / 2)
	-- correndo, a frente sobe com o empurrão de trás e já desceu quando as patas dela pisam
	local rear = math.rad(mix(a.Rear, b.Rear, u) * amp) * math.sin(PI2 * (t - 0.04))
	local by = (-mix(a.Bob, b.Bob, u) * math.cos(2 * beat) * (1 - 0.7 * fast) - 0.02 * fast) * amp
	-- ele rebola: o quadril cai para o lado da pata que está no ar
	local sway = math.sin(PI2 * t) * amp * (1 - 0.8 * fast)
	out.Corpo = CFrame.new(0, by, 0) * CFrame.Angles(rear, math.rad(4) * sway, math.rad(4) * sway)
	local fy, fz = carried(CAT_FRONT.HY, CAT_FRONT.HZ, CAT_BODY.Y, CAT_BODY.Z, rear, by, 0)
	local ry, rz = carried(CAT_BACK.HY, CAT_BACK.HZ, CAT_BODY.Y, CAT_BODY.Z, rear, by, 0)

	for i, paw in CAT_PAWS do
		local l, hy, hz = if i <= 2 then CAT_FRONT else CAT_BACK, if i <= 2 then fy else ry, if i <= 2 then fz else rz
		local dx, dz, ground, air = stepOf(CAT, paw, t, run, amp)
		local up = if ground < 0 then math.sin(math.pi * air) else 0
		local high, lean = (lift + math.max(hy, 0)) * up, 0
		local f = if feet then feet[paw.Leg] else nil
		if f then
			dx, dz, high, lean = dx + f.DX, dz + f.DZ, high + f.Up, math.atan2(f.DX, l.HY)
		end
		out[paw.Top] = post(l, dx, high, dz, hy, hz, fold * up, lean)
	end

	-- o nariz em pé, que não balança com o corpo
	out.Cabeca = CFrame.Angles(-0.85 * rear + math.rad(9 - 7 * fast) * amp + math.rad(1.5) * math.sin(2 * beat) * amp, math.rad(-4) * sway, math.rad(-4) * sway)
	-- de vez em quando uma orelha vira para trás, para ouvir quem vem; correndo, as duas deitam
	local ear = hold((0.05 * t) % 1, 0.6, 0.66, 0.77, 0.83) * amp * (1 - fast)
	local flat = 42 * fast * amp
	out.OrelhaE = CFrame.Angles(math.rad(flat), math.rad(62) * ear, math.rad(10) * fast * amp)
	out.OrelhaD = CFrame.Angles(math.rad(flat), 0, math.rad(-10) * fast * amp)
	-- o S: a base vai para um lado e a ponta chega depois, do outro (uma vez a cada cinco passos)
	local wave = PI2 * t * 0.2
	out.Rabo = CFrame.Angles(math.rad(-6 * amp + 52 * fast * amp), 0, math.rad(9) * math.sin(wave) * amp)
	out.Ponta = CFrame.Angles(math.rad(5 * math.sin(wave * 2) * amp - 20 * fast * amp), 0, math.rad(20) * math.sin(wave - 1.3) * amp)
end

function ACTS.Gato.Walk(t, speed, out)
	catGait(t, 0, speed, out)
end

function ACTS.Gato.Trot(t, speed, out)
	catGait(t, speed, 1, out)
end

-- sentado, a pata de trás vai para a frente (Step), deita para trás no calcanhar (Heel) e para dentro (Lean) e some na coxa: só os dedos aparecem
local CAT_SIT = { Down = -0.45, Ahead = -0.24, Pitch = 52, Step = -0.5, Heel = 24, Lean = 12 }

function ACTS.Gato.Sit(t, speed, out)
	local u = smooth(math.clamp(speed, 0, 1))
	local pitch, by, bz = math.rad(CAT_SIT.Pitch) * u, CAT_SIT.Down * u, CAT_SIT.Ahead * u
	local breath = math.sin(1.7 * t) * u
	out.Corpo = CFrame.new(0, by, bz) * CFrame.Angles(pitch + math.rad(1) * breath, 0, 0)
	local fy, fz = carried(CAT_FRONT.HY, CAT_FRONT.HZ, CAT_BODY.Y, CAT_BODY.Z, pitch, by, bz)
	out.PataFE = post(CAT_FRONT, 0, 0, 0, fy, fz, 0)
	out.PataFD = out.PataFE
	local hop, heel, side = 0.05 * math.sin(math.pi * u), CFrame.Angles(math.rad(CAT_SIT.Heel) * u, 0, 0), math.rad(CAT_SIT.Lean) * u
	out.PataTE = stood(CAT_BACK, -0.02 * u, hop, CAT_SIT.Step * u, CFrame.Angles(0, 0, -side) * heel, CAT_BACK.EZ)
	out.PataTD = stood(CAT_BACK, 0.02 * u, hop, CAT_SIT.Step * u, CFrame.Angles(0, 0, side) * heel, CAT_BACK.EZ)
	-- ele olha para longe, por cima de todo mundo: ora para um lado, ora para o outro
	local look = math.clamp(2.2 * math.sin(0.55 * t), -1, 1) * u
	out.Cabeca = CFrame.Angles(-pitch + math.rad(8) * u, 0, 0) * CFrame.Angles(0, math.rad(26) * look, 0)
	-- uma orelha de cada vez gira para trás
	local e, d = hold((t / 3.1) % 1, 0.5, 0.54, 0.7, 0.74) * u, hold((t / 4.3) % 1, 0.2, 0.24, 0.36, 0.4) * u
	out.OrelhaE = CFrame.Angles(0, math.rad(68) * e, 0)
	out.OrelhaD = CFrame.Angles(0, math.rad(-68) * d, 0)
	-- o rabo em pé atrás dele, com o S passando devagar da base para a ponta
	local wave = 1.6 * t
	out.Rabo = CFrame.Angles(-pitch, 0, math.rad(13) * math.sin(wave) * u)
	out.Ponta = CFrame.Angles(math.rad(8) * math.sin(wave + 1) * u, 0, math.rad(30) * math.sin(wave - 1.2) * u)
end

-- a pata direita da frente vai da boca (os quatro primeiros lambidos) para a cara (duas passadas atrás do olho): o quanto ela sai para o lado e onde fica a
-- ponta do dedo
local MOUTH, CHEEK = Vector3.new(-0.075, 1.05, -0.6), Vector3.new(0.1, 1.16, -0.61)

function ACTS.Gato.Lick(t, speed, out)
	local on = hold(t, 0, 0.17, 0.85, 1) * smooth(speed)
	local wash = hold(t, 0.5, 0.58, 0.8, 0.88)
	local lap = if t > 0.17 and t < 0.54 then math.sin(PI2 * 4 * (t - 0.17) / 0.37) else 0
	local rub = if t > 0.55 and t < 0.83 then math.sin(PI2 * 2 * (t - 0.55) / 0.28) else 0
	local paw = MOUTH:Lerp(CHEEK, wash)
	local lifted = stood(CAT_FRONT, paw.X, paw.Y + 0.03 * lap + 0.06 * rub, paw.Z - CAT_FRONT.SZ, CFrame.Angles(0, 0, math.rad(-20) * wash) * CFrame.Angles(math.rad(mix(123, 126, wash)), 0, 0), CAT_FRONT.SZ)
	-- (primeiro ela sai do chão, encolhendo no ombro; depois vai)
	out.PataFD = CFrame.new(0, 0.07 * hold(on, 0, 0.1, 0.5, 1), 0) * out.PataFD:Lerp(lifted, on)
	local pitch = -CAT_SIT.Pitch
	local down = CFrame.Angles(math.rad(pitch - 20 + 7 * lap), math.rad(-6), 0)
	local side = CFrame.Angles(math.rad(pitch - 22 + 5 * rub), math.rad(6), math.rad(-24 - 5 * rub))
	out.Cabeca = out.Cabeca:Lerp(down:Lerp(side, wash), on)
	-- a orelha do lado da pata deita quando ela passa
	out.OrelhaD = out.OrelhaD:Lerp(CFrame.Angles(math.rad(26), math.rad(-20), math.rad(-22)), wash * on)
end

---------------------------------------------------------------------
-- gaivota
---------------------------------------------------------------------

-- em graus. Rise e Tip: a asa planando (o braço para cima, a mão para baixo: o M dela); Beat: o quanto o braço bate; Bend: o quanto a mão atrasa; Fold: o
-- quanto a mão vai para trás na subida; Twist: a beirada da frente para baixo na descida
local GULL = { Rise = 13, Tip = -17, Beat = 34, Bend = 27, Fold = 20, Twist = 12 }
ACTS.Gaivota = {}

function ACTS.Gaivota.Flap(t, speed, out)
	local up, going = math.sin(PI2 * t), math.cos(PI2 * t)
	local arm = math.rad(GULL.Rise + GULL.Beat * up * speed)
	local hand = math.rad(GULL.Tip - GULL.Bend * going * speed)
	local fold = math.rad(GULL.Fold) * math.max(going, 0) * speed
	local twist = math.rad(GULL.Twist) * going * speed
	out.AsaD = CFrame.Angles(0, 0, arm) * CFrame.Angles(twist, 0, 0)
	out.AsaE = CFrame.Angles(0, 0, -arm) * CFrame.Angles(twist, 0, 0)
	out.PontaD = CFrame.Angles(0, 0, hand) * CFrame.Angles(0, -fold, 0)
	out.PontaE = CFrame.Angles(0, 0, -hand) * CFrame.Angles(0, fold, 0)
	-- a asa desce, o corpo sobe; a cabeça fica parada no ar
	local bob = -0.11 * up * speed
	out.Corpo = CFrame.new(0, bob, 0) * CFrame.Angles(math.rad(3) * going * speed, 0, 0)
	out.Cabeca = CFrame.new(0, -0.8 * bob, 0) * CFrame.Angles(math.rad(-3) * going * speed, 0, 0)
	out.Cauda = CFrame.Angles(math.rad(-6 - 7 * going * speed), 0, 0)
	out.Chinelo = CFrame.Angles(math.rad(14 + 9 * going * speed), 0, 0)
end

function ACTS.Gaivota.Glide(t, speed, out)
	-- olha para baixo, de um lado e do outro, procurando o que roubar
	local cycle = t / 5.3
	local side = if math.floor(cycle) % 2 == 0 then 1 else -1
	local much = math.abs(speed)
	local look = hold(cycle % 1, 0.3, 0.38, 0.72, 0.8) * side * much
	out.Cabeca = out.Cabeca * CFrame.Angles(0, math.rad(38) * look, 0) * CFrame.Angles(math.rad(-16) * math.abs(look), 0, math.rad(10) * look)
	-- as asas tremem no vento, uma de cada vez; o rabo torce para o lado da curva
	local gust = math.rad(2.5) * much
	out.AsaD = out.AsaD * CFrame.Angles(0, 0, gust * math.sin(1.9 * t))
	out.AsaE = out.AsaE * CFrame.Angles(0, 0, gust * math.sin(2.3 * t + 1))
	out.Cauda = out.Cauda * CFrame.Angles(0, math.rad(8) * speed, math.rad(-20) * speed)
	out.Chinelo = CFrame.Angles(0, 0, math.rad(9) * math.sin(2.7 * t) * much) * out.Chinelo
end

---------------------------------------------------------------------
-- golfinho
---------------------------------------------------------------------

-- em graus. Arch: o quanto o corpo dobra no alto (a cabeça para um lado, o rabo e a ponta dele para o outro); Swim: a batida da cauda, com Beats batidas
-- no salto, mais forte ao sair da água e ao entrar; Tuck: o quanto a cambalhota encolhe a mais; Lean: o tombo para mostrar a barriga
local DOLPHIN = { Head = 24, Tail = 22, Tip = 20, Fluke = 14, Swim = 15, Beats = 3.5, Tuck = 1.35, Lean = 14 }
ACTS.Golfinho = {}

local function dolphin(t: number, much: number, out: { [string]: CFrame })
	-- o arco: nada ao sair, tudo no alto, e quase nada ao furar a água
	local arch = smooth(ramp(t, 0.08, 0.42)) * (1 - 0.85 * smooth(ramp(t, 0.62, 0.95))) * much
	-- a batida desce do meio para a cauda, cada pedaço um pouco depois; no ar ela quase para
	local push = math.rad(DOLPHIN.Swim) * (1 - 0.75 * smooth(ramp(t, 0.1, 0.35)) * (1 - smooth(ramp(t, 0.65, 0.9))))
	local beat = PI2 * DOLPHIN.Beats * t
	out.Cabeca = CFrame.Angles(math.rad(-DOLPHIN.Head) * arch - 0.35 * push * math.sin(beat), 0, 0)
	out.Rabo = CFrame.Angles(math.rad(DOLPHIN.Tail) * arch + 0.6 * push * math.sin(beat - 0.5), 0, 0)
	out.Ponta = CFrame.Angles(math.rad(DOLPHIN.Tip) * arch + push * math.sin(beat - 1.2), 0, 0)
	out.Cauda = CFrame.Angles(math.rad(DOLPHIN.Fluke) * arch + 1.5 * push * math.sin(beat - 2), 0, 0)
	-- as nadadeiras: coladas no corpo na água, abertas no ar
	local open = smooth(ramp(t, 0.12, 0.35)) * (1 - smooth(ramp(t, 0.7, 0.92)))
	local wave = math.rad(26) * math.sin(PI2 * 4 * (t - 0.36)) * hold(t, 0.36, 0.44, 0.6, 0.68)
	local flap = math.rad(-22 + 48 * open)
	out.NadadeiraD = CFrame.Angles(0, 0, flap + wave) * CFrame.Angles(0, math.rad(-30) * (1 - open), 0)
	out.NadadeiraE = CFrame.Angles(0, 0, -flap) * CFrame.Angles(0, math.rad(30) * (1 - open), 0)
end

function ACTS.Golfinho.Leap(t, speed, out)
	dolphin(t, speed, out)
	out.Corpo = CFrame.Angles(0, 0, math.rad(DOLPHIN.Lean) * hold(t, 0.15, 0.45, 0.6, 0.9))
end

function ACTS.Golfinho.Flip(t, speed, out)
	dolphin(t, speed * DOLPHIN.Tuck, out)
	-- uma volta inteira para a frente, no ar
	out.Corpo = CFrame.Angles(-PI2 * smooth(ramp(t, 0.16, 0.84)), 0, 0)
end

---------------------------------------------------------------------
-- peixe
---------------------------------------------------------------------

-- em graus. Beats: quantas vezes ele se debate no salto; Head, Tail e Fin: o quanto a frente, a metade de trás e o rabo vão para cada lado; Roll: o tombo
-- de lado no alto (mostra o lado do corpo de cima e de longe); Paddle: as nadadeiras do peito, Flaps vezes; Crest: a crista deitada na água
local FISH = { Beats = 4, Head = 13, Tail = 30, Fin = 34, Roll = 28, Paddle = 40, Flaps = 6, Crest = 48 }
ACTS.Peixe = {}

function ACTS.Peixe.Leap(t, speed, out)
	local air = smooth(ramp(t, 0.1, 0.3)) * (1 - smooth(ramp(t, 0.75, 0.95)))
	local much = (0.45 + 0.55 * air) * speed
	local beat = PI2 * FISH.Beats * t
	out.Corpo = CFrame.Angles(0, math.rad(FISH.Head) * much * math.sin(beat), 0) * CFrame.Angles(0, 0, math.rad(FISH.Roll) * air * math.sin(PI2 * (t - 0.2)) * speed)
	out.Cauda = CFrame.Angles(0, math.rad(-FISH.Tail) * much * math.sin(beat - 0.7), 0)
	out.Rabo = CFrame.Angles(0, math.rad(-FISH.Fin) * much * math.sin(beat - 1.7), 0)
	local paddle = math.rad(FISH.Paddle) * air * math.sin(PI2 * FISH.Flaps * t) * speed
	out.NadadeiraD = CFrame.Angles(0, 0, paddle)
	out.NadadeiraE = CFrame.Angles(0, 0, -paddle)
	out.Crista = CFrame.Angles(math.rad(FISH.Crest) * (1 - air) * speed, 0, 0)
end

---------------------------------------------------------------------
-- as pisadas do cão e do gato
---------------------------------------------------------------------

-- o passinho de acerto: quanto dura (s) e sobe; Far e Side = o quanto a pata pode ficar para trás (partes do Reach) e para o lado (studs) do lugar dela
-- andando, e Near = parado; Low = mais baixo que isto ela já encosta no chão para quem olha, e então já pisou (ou ainda não saiu)
local FIX = { Time = 0.12, Up = 0.07, Far = 0.6, Side = 0.14, Near = 0.03, Late = 0.3, Low = 0.005 } -- Late: já passou dessa parte do ar? então é um passinho

local function plant(kind: string, m: any, dt: number): Feet
	local cat = kind == "Gato"
	local list, paws = if cat then CAT else DOG, if cat then CAT_PAWS else DOG_PAWS
	local feet: Feet = m.Feet or {}
	m.Feet = feet
	local run, amp = math.max(m.Go - 1, 0), m.Amp
	local lastRun, lastAmp = m.LastRun or run, m.LastAmp or amp
	m.LastRun, m.LastAmp = run, amp
	local far = FIX.Far * mix(list[1].Reach, list[3].Reach, run / 2)
	local slow, fast, share = between(list, run)
	local lift = mix(slow.Lift, fast.Lift, share) * amp
	local c, s = math.cos(m.Yaw), math.sin(m.Yaw)
	local busy = 0 -- parando, um par acerta as patas e depois o outro
	for _, paw in paws do
		local f = feet[paw.Leg]
		busy = if f and f.Fix then paw.Pair else busy
	end
	for _, paw in paws do
		local f = feet[paw.Leg]
		if not f then
			f = { X = 0, Z = 0, Down = false, DX = 0, DZ = 0, Air = 0, Up = 0 }
			feet[paw.Leg] = f
		end
		local gx, gz, ground, air = stepOf(list, paw, m.Step, run, amp)
		local px, pz = paw.X + gx, paw.Z + gz
		local lands = ground >= 0 or lift * math.sin(math.pi * air) <= FIX.Low -- nesta hora, o lugar dela é o chão (parado, sempre)
		local fix = f.Fix
		local held = f.Down
		if held then
			local wx, wz = f.X - m.X, f.Z - m.Z
			local dx, dz = wx * c - wz * s - px, wx * s + wz * c - pz
			local side, off = math.abs(dx), math.sqrt(dx * dx + dz * dz)
			if off > 1 then
				f.DX, f.DZ, f.Down, held = 0, 0, false, false -- o dono renasceu em outra pista, e ele junto
			elseif not lands and not (lastAmp <= 0 and air > FIX.Late) then
				f.Down, f.Air, held = false, 0, false -- sai do chão com o passo, a partir da pisada
			else
				f.DX, f.DZ = dx, dz
				if not lands or if m.Halt then off > FIX.Near and (busy == 0 or busy == paw.Pair) else dz > far or dz < -1.5 * far or side > FIX.Side then
					f.Down, fix, busy = false, 0, paw.Pair
				end
			end
		end
		if not held and (lastRun ~= run or lastAmp ~= amp) then
			-- o passo mudou com a pata no ar: ela continua de onde estava, e só o lugar aonde vai é que muda
			local x, z = stepOf(list, paw, m.Step, lastRun, lastAmp)
			f.DX, f.DZ = f.DX + x - gx, f.DZ + z - gz
		end
		if not f.Down then
			if fix or (m.Halt and amp > 0) then
				-- (parou com ela no ar: ela desce no lugar dela)
				local from = fix or 0
				local now = from + dt / FIX.Time
				now = if now > 0.5 and FIX.Up * math.sin(math.pi * math.min(now, 1)) <= FIX.Low then 1 else now
				local left = (1 - now) / (1 - from)
				f.DX, f.DZ, f.Up = f.DX * left, f.DZ * left, FIX.Up * math.sin(math.pi * now)
				f.Fix, f.Air = if now < 1 then now else nil, math.max(air, 0)
				lands = lands and now >= 1
			elseif lands then
				f.DX, f.DZ = 0, 0 -- pisou: chegou no lugar dela
			else
				local left = (1 - air) / (1 - if air < f.Air then 0 else f.Air)
				f.DX, f.DZ, f.Air = f.DX * left, f.DZ * left, air
			end
			if lands then
				local x, z = px + f.DX, pz + f.DZ
				f.X, f.Z, f.Down, f.Air = m.X + x * c + z * s, m.Z - x * s + z * c, true, 0
			end
		end
	end
	return feet
end

function CritterMoves.Stroll(kind: string, m: any, habit: string, clock: number, dt: number, out: { [string]: CFrame })
	if m.Sit > 0 then
		m.Feet = nil
		CritterMoves.Pose(kind, "Sit", clock, m.Sit, out)
		CritterMoves.Gaze(kind, m.Gaze, m.Sit, out)
		if m.Habit then
			CritterMoves.Pose(kind, habit, m.Habit, m.Keen, out)
		end
		return
	end
	local gait = if kind == "Gato" then catGait else dogGait
	gait(m.Step, math.max(m.Go - 1, 0), m.Amp, out, plant(kind, m, dt))
end

---------------------------------------------------------------------

function CritterMoves.Gaze(kind: string, yaw: number, amount: number, out: { [string]: CFrame })
	if kind == "Caranguejo" then
		-- as pupilas não giram: andam para o lado dentro do branco (uns 50 graus já é o canto do olho)
		local side = -math.clamp(yaw / 0.9, -1, 1)
		out.Olhos = out.Olhos:Lerp(CFrame.new(CRAB.Eye * side, 0, 0.012 * math.abs(side)), amount)
	elseif kind == "Cachorro" then
		out.Cabeca = out.Cabeca * CFrame.Angles(0, math.clamp(yaw, -1.1, 1.1) * amount, 0) * CFrame.Angles(math.rad(16) * amount * math.min(1, 3 * math.abs(yaw)), 0, 0)
	end
end

function CritterMoves.Blink(t: number, every: number, shut: number): boolean
	local n = math.floor(t / every)
	local u = t - n * every
	return u < shut or (n % 3 == 0 and u >= 2 * shut and u < 3 * shut)
end

function CritterMoves.EarFlap(t: number, every: number, time: number, flaps: number, angle: number): number?
	local u = t % every / time
	return if u < 1 then angle * math.sin(PI2 * flaps * u) * (1 - u) else nil
end

function CritterMoves.Stride(kind: string, state: string, speed: number?): number
	if state == "Trot" then
		return strideOf(if kind == "Gato" then CAT else DOG, speed or 1)
	end
	return STRIDE[kind][state]
end

function CritterMoves.Has(kind: string, state: string): boolean
	return ACTS[kind] ~= nil and ACTS[kind][state] ~= nil
end

function CritterMoves.Pose(kind: string, state: string, t: number, speed: number, out: { [string]: CFrame })
	ACTS[kind][state](t, speed, out)
end

return CritterMoves
