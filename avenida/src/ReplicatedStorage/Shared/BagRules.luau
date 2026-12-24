--[[
	BagRules: o malote nas costas de quem foge (Task 108). Puro: só números, CFrame e Vector3 (o Lune testa com o @lune/roblox).
	O saco vai pendurado no ombro direito: a corda que amarra o pescoço dele passa por cima do ombro e a mão puxa a ponta na frente do peito. A
	barriga é um peso numa mola: fica para trás quando a pessoa arranca, bate nas costas quando ela para, abre para fora na curva, flutua na
	queda e afunda quando ela cai no chão. Quanto mais vale, maior e mais pesado (a conta é do valor, que é do servidor). O item de vitrine vai
	amarrado nas costas, com uma corda em cada ombro, virado para quem vem atrás, e dá pulinhos mais curtos.
	Quem usa: o Carry (o servidor põe a junta no lugar de descanso), o BagLife (cada tela mexe nela) e as fotos de estudo (tools/preview/malote).

	Tudo é visto do tronco (UpperTorso): +X a direita da pessoa, +Y para cima, +Z as costas dela. Seat.C0 é a quina de trás do ombro, onde a corda
	dobra, com o -Y dela apontando para a barriga do saco; o Transform da junta é o balanço em volta dessa quina.
	  • BagRules.Weight(valor) -> 0 a 1                       o quanto pesa
	  • BagRules.Scale(peso, corpo?) -> número                o tamanho do saco (1 = o modelo como ele é)
	  • BagRules.Sack(tamanho do tronco, peso) -> Seat        o lugar do saco; BagRules.Item(tamanho do tronco, tamanho do item) -> Seat
	  • BagRules.Read(tronco, "Sack"/"Item", peso, alcance, C0) -> Seat   o mesmo lugar, pelo que o servidor escreveu no modelo
	  • BagRules.New() -> Swing; BagRules.Step(swing, seat, corpo, dt, jeito)    um quadro da mola
	  • BagRules.Transform(seat, swing) -> (CFrame, number)   o Transform da junta e o quanto a corda correu (a mão sobe tantos studs)
	  • BagRules.Cord(seat, lado) -> { pontos }               a corda: da mão, na frente do peito, até a quina de trás do ombro
	  • BagRules.Body(seat, swing, passo) -> Look             o corpo: inclinação, joelhos e braço livre, em radianos
	  • BagRules.Arms(juntas, seat, look, corda) -> (giros, pesos)   os braços: a mão no saco (ou as duas nas alças) e o outro solto
	  • BagRules.Hitch(t) -> (afunda, sobe)                   a ajeitada no ombro, de tempos em tempos
	  • BagRules.Note(semente, t) -> (Vector3, CFrame, alpha) a nota que escapou, desde que saiu da boca do saco
]]

local ArmIK = require(script.Parent.ArmIK)

local BagRules = {}

export type Link = { C0: CFrame, C1: CFrame }
export type Seat = {
	Kind: string, -- "Sack" ou "Item"
	Weight: number,
	Size: number, -- a escala do modelo (saco)
	C0: CFrame, -- a quina do ombro onde a corda dobra (ou o alto das costas, no item), no tronco
	Model: CFrame, -- o modelo parado, visto dali
	Reach: number, -- dali ao meio da barriga
	Tall: number, -- o tamanho do corpo (1 = o boneco padrão)
	Torso: Vector3,
}
export type Swing = {
	u: Vector3, -- o quanto a barriga está fora do lugar de descanso (studs, no mundo)
	v: Vector3, -- a velocidade dela
	at: Vector3?, -- o lugar de descanso no quadro anterior
	turn: CFrame, -- o giro do corpo no quadro anterior
	twist: number, -- a torção do saco em volta dele mesmo (radianos), e a velocidade dela
	spin: number,
	air: number, -- 0 no chão, 1 no ar (chega aos poucos)
	pace: number, -- a velocidade de andar, alisada
	slap: number, -- a força da última batida nas costas ou no chão (zera quando alguém lê)
}
export type Motion = {
	Air: boolean?, -- sem chão embaixo
	Stride: number?, -- a passada: -1 a 1, a diferença das duas pernas
	Still: boolean?, -- "menos movimento": tudo no lugar de descanso
}
export type Look = {
	Waist: { number }, -- x, y, z em radianos (como nos clipes: x - inclina para a frente, z + tomba para a esquerda)
	Neck: { number },
	Sink: number, -- o quadril desce tanto (studs do boneco padrão), com os joelhos dobrados na medida
	Hip: number, -- a dobra do quadril (a do joelho é o dobro, para trás)
	Free: number, -- o quanto o braço esquerdo abre para dar equilíbrio (0 = segue a corrida de sempre)
	Swing: number, -- o balanço dele
}

local TORSO = Vector3.new(1.943, 1.698, 1.004) -- o tronco do boneco padrão: os números daqui são dele
local LIGHT, HEAVY = 35, 40000 -- do roubo mais barato ao da Joalheria
local SMALL, LARGE = 0.82, 1.68
-- o modelo do saco (art/blender/Malote.py), visto do pivô que o Models põe no meio da caixa: até a corda do pescoço, da corda ao mais gordo da
-- barriga, e a grossura dela ali
local NECK, BELLY, THICK = 0.397, 0.92, 0.45
local CORD = 0.2 -- da quina do ombro ao pescoço do saco
local STEP = 1 / 90 -- o maior passo da conta
local LONG = 0.1 -- um quadro mais longo que isto conta como este
local JUMP = 14 -- mudou de lugar mais que isto num quadro só: foi teleporte, a mola recomeça parada

BagRules.Parts = { Notes = "Bill" } -- as peças que tremem na boca do saco (o começo do nome)
BagRules.Mouth = 0.6 -- do pivô até a boca do saco, de onde saem as notas
BagRules.Tail = 0.85 -- a ponta da corda que sobra embaixo da mão, a contar do meio dela

local function mix(a: number, b: number, w: number): number
	return a + (b - a) * w
end

local function rad(v: number): number
	return math.rad(v)
end

---------------------------------------------------------------------
-- O peso e o lugar
---------------------------------------------------------------------

function BagRules.Weight(amount: any): number
	local n = tonumber(amount)
	if not n or n ~= n or n <= LIGHT then
		return 0
	end
	return math.clamp(math.log(n / LIGHT) / math.log(HEAVY / LIGHT), 0, 1)
end

-- o corpo da pessoa: 1 = o boneco padrão
local function bodyScale(torso: Vector3?): number
	return if torso then math.clamp(torso.Y / TORSO.Y, 0.75, 1.3) else 1
end

function BagRules.Scale(weight: number, torso: Vector3?): number
	return mix(SMALL, LARGE, math.clamp(weight, 0, 1)) * bodyScale(torso)
end

-- o giro com o -Y em `dir` (da mão para a barriga) e o +Z o mais para trás que der: o "$" fica virado para quem vem atrás
local function hang(dir: Vector3): CFrame
	local y = -dir.Unit
	local z = Vector3.zAxis - y * y.Z
	z = if z.Magnitude > 1e-3 then z.Unit else Vector3.yAxis
	return CFrame.fromMatrix(Vector3.zero, y:Cross(z), y, z)
end

-- a corda do saco passa mais para fora quanto maior ele é: a boca dele não encosta na cabeça
local function shoulder(weight: number): number
	return 0.4 + 0.07 * weight
end

function BagRules.Sack(torso: Vector3, weight: number): Seat
	local w = math.clamp(weight, 0, 1)
	local size = BagRules.Scale(w, torso)
	local edge = Vector3.new(shoulder(w) * torso.X, 0.545 * torso.Y, 0.5 * torso.Z)
	local reach = CORD + BELLY * size
	-- encostado: a barriga toca as costas, com o pano amassado um tantinho
	local open = math.asin(math.clamp((THICK * size - 0.07) / reach, 0, 0.9))
	local dir = Vector3.new(-0.25, -math.cos(open), math.sin(open)).Unit
	return {
		Kind = "Sack",
		Weight = w,
		Size = size,
		C0 = CFrame.new(edge) * hang(dir),
		Model = CFrame.new(0, -(CORD + NECK * size), 0),
		Reach = reach,
		Tall = bodyScale(torso),
		Torso = torso,
	}
end

-- size = o tamanho do item já na escala das costas; mid = o meio da caixa dele visto do lugar do modelo. A junta fica no alto, entre as cordas
function BagRules.Item(torso: Vector3, size: Vector3, weight: number, mid: Vector3?): Seat
	local tall = torso.Y / TORSO.Y
	local top = math.min(size.Y / 2, 0.8 * tall)
	return {
		Kind = "Item",
		Weight = math.clamp(weight, 0, 1),
		Size = 1,
		C0 = CFrame.new(0, 0.05 * tall + top, torso.Z / 2 + size.Z / 2 + 0.04) * CFrame.Angles(rad(-4), 0, 0),
		Model = CFrame.new(0, -top, 0) * CFrame.Angles(0, math.pi, 0) * CFrame.new(-(mid or Vector3.zero)),
		Reach = math.max(0.45, top),
		Tall = bodyScale(torso),
		Torso = torso,
	}
end

-- o mesmo lugar, lido do que o servidor pôs na junta e no modelo: a tela não mede nada
function BagRules.Read(torso: Vector3, load: any, weight: any, reach: any, c0: CFrame): Seat
	local w = math.clamp(tonumber(weight) or 0, 0, 1)
	local item = load == "Item"
	local size = if item then 1 else BagRules.Scale(w, torso)
	return {
		Kind = if item then "Item" else "Sack",
		Weight = w,
		Size = size,
		C0 = c0,
		Model = CFrame.identity,
		Reach = math.clamp(tonumber(reach) or CORD + BELLY * size, 0.3, 4),
		Tall = bodyScale(torso),
		Torso = torso,
	}
end

---------------------------------------------------------------------
-- A mola
---------------------------------------------------------------------

function BagRules.New(): Swing
	return { u = Vector3.zero, v = Vector3.zero, at = nil, turn = CFrame.identity, twist = 0, spin = 0, air = 0, pace = 0, slap = 0 }
end

function BagRules.Rest(s: Swing)
	s.u, s.v, s.at, s.twist, s.spin, s.air, s.pace, s.slap = Vector3.zero, Vector3.zero, nil, 0, 0, 0, 0, 0
end

-- até onde a barriga vai, em vezes o alcance: para o lado, para baixo, para cima, contra as costas e para longe delas
local LIMITS: { [string]: { number } } = {
	Sack = { 0.62, 0.34, 0.85, 0.1, 0.9 },
	Item = { 0.2, 0.16, 0.3, 0.04, 0.42 },
}

-- body = onde o tronco está (posição e giro, no mundo), sem os trancos que a própria mola dá nele
function BagRules.Step(s: Swing, seat: Seat, body: CFrame, dt: number, m: Motion)
	if m.Still or dt ~= dt or dt <= 0 then
		if m.Still then
			BagRules.Rest(s)
		end
		return
	end
	local item, w = seat.Kind == "Item", seat.Weight
	local reach = seat.Reach
	local turn = body.Rotation
	local stride = math.clamp(m.Stride or 0, -1, 1)
	-- cada passada sobe e desce o corpo (duas vezes por ciclo) e joga o peso para o pé que pisa
	local step = Vector3.new((if item then 0.05 else 0.13) * stride, (if item then 0.16 else mix(0.2, 0.3, w)) * (stride * stride - 0.5), 0) * seat.Tall
	local rest = body * (seat.C0 * Vector3.new(0, -reach, 0) + step)
	local before = s.at
	if not before or (rest - before).Magnitude > JUMP then
		BagRules.Rest(s)
		s.at, s.turn = rest, turn
		return
	end
	local anchor = (rest - before) / dt
	s.at = rest
	-- o quanto o corpo girou em volta dele mesmo
	local back = s.turn:Inverse() * turn
	local yaw = math.atan2(-back.LookVector.X, -back.LookVector.Z) / dt
	s.turn = turn
	local flat = Vector3.new(anchor.X, 0, anchor.Z).Magnitude
	local time = math.min(dt, LONG)
	s.pace += (math.min(flat, 40) - s.pace) * (1 - math.exp(-6 * time))
	s.air += ((if m.Air then 1 else 0) - s.air) * (1 - math.exp(-10 * time))

	local omega = 2 * math.pi * (if item then 3.1 else mix(2.5, 1.45, w)) -- o saco grande balança mais devagar
	local damp = 2 * (if item then 0.3 else mix(0.27, 0.22, w)) * omega
	local limit = LIMITS[seat.Kind] or LIMITS.Sack
	local high = if item then limit[3] else mix(limit[3], 0.5, w) -- no pulo, o pesado flutua menos
	-- correndo, o vento e o embalo abrem o saco das costas; no ar ele fica sem peso e sobe
	local lift = math.min(1, s.pace / 16) * (if item then 0.05 else 0.2) * reach
	local goal = turn * Vector3.new(0, lift * 0.35 + s.air * reach * (if item then 0.12 else 0.34), lift + s.air * reach * (if item then 0.06 else 0.2))
	local n = math.max(1, math.ceil(time / STEP))
	local h = time / n
	local u, v = s.u, s.v
	for _ = 1, n do
		v += ((goal - u) * (omega * omega) - (v - anchor) * damp) * h
		u += (v - anchor) * h
		-- as costas de um lado só: ele encosta, não atravessa; e nos outros lados o pano segura
		local l, lv = turn:VectorToObjectSpace(u), turn:VectorToObjectSpace(v - anchor)
		local x, y, z = math.clamp(l.X, -limit[1] * reach, limit[1] * reach), math.clamp(l.Y, -limit[2] * reach, high * reach), math.clamp(l.Z, -limit[4] * reach, limit[5] * reach)
		if x ~= l.X or y ~= l.Y or z ~= l.Z then
			local hit = 0
			local function bounce(was: number, now: number, speed: number): number
				if was == now or (was - now) * speed <= 0 then
					return speed
				end
				hit = math.max(hit, math.abs(speed))
				return -0.28 * speed
			end
			lv = Vector3.new(bounce(l.X, x, lv.X), bounce(l.Y, y, lv.Y), bounce(l.Z, z, lv.Z))
			s.slap = math.max(s.slap, hit)
			u, v = turn:VectorToWorldSpace(Vector3.new(x, y, z)), turn:VectorToWorldSpace(lv) + anchor
		end
	end
	s.u, s.v = u, v

	-- a torção: o corpo vira e o saco chega depois
	local top = rad(if item then 9 else 34)
	local w2 = omega * 0.9
	for _ = 1, n do
		s.spin += (-s.twist * w2 * w2 - (s.spin - yaw) * 0.5 * w2) * h
		s.twist += (s.spin - yaw) * h
		if math.abs(s.twist) > top then
			s.twist = math.clamp(s.twist, -top, top)
			s.spin = yaw
		end
	end
end

-- o giro mais curto de a até b (os dois de tamanho 1), com um teto
local function between(a: Vector3, b: Vector3, most: number): CFrame
	local axis = a:Cross(b)
	local angle = math.atan2(axis.Magnitude, a:Dot(b))
	if axis.Magnitude < 1e-5 then
		return CFrame.identity
	end
	return CFrame.fromAxisAngle(axis.Unit, math.min(angle, most))
end

-- a barriga fora do lugar, vista do tronco, em vezes o alcance
function BagRules.Offset(seat: Seat, s: Swing): Vector3
	return s.turn:VectorToObjectSpace(s.u) / seat.Reach
end

function BagRules.Transform(seat: Seat, s: Swing): (CFrame, number)
	local l = s.turn:VectorToObjectSpace(s.u)
	local dir = seat.C0:VectorToWorldSpace(Vector3.new(0, -1, 0))
	local arm = dir * seat.Reach + l
	local item = seat.Kind == "Item"
	local swing = if arm.Magnitude > 1e-3 then between(dir, arm.Unit, rad(if item then 26 else 62)) else CFrame.identity
	local stretch = math.clamp(arm.Magnitude - seat.Reach, -0.3 * seat.Reach, 0.35 * seat.Reach)
	-- a corda corre no ombro com o puxão; o item sobe e desce inteiro nas cordas
	local slide = if item then Vector3.new(l.X * 0.25, l.Y * 0.9, math.max(0, l.Z) * 0.2) else arm.Unit * (stretch * 0.45)
	local most = 0.24 * seat.Tall
	if slide.Magnitude > most then
		slide = slide.Unit * most
	end
	local frame = CFrame.new(seat.C0.Position + slide) * swing * seat.C0.Rotation * CFrame.Angles(0, s.twist, 0)
	-- o que o saco puxa para trás, a mão sobe na frente (e o contrário)
	local tug = if item then slide.Y * 0.4 else -slide:Dot(dir) * 0.5 - l.Z * 0.06
	return seat.C0:Inverse() * frame, math.clamp(tug, -0.14, 0.14) * -1
end

---------------------------------------------------------------------
-- O corpo de quem leva
---------------------------------------------------------------------

local THIGH_AND_SHIN = 1.9 -- a perna do boneco padrão, do quadril ao tornozelo

function BagRules.Body(seat: Seat, s: Swing, stride: number, sink: number?): Look
	local w, item = seat.Weight, seat.Kind == "Item"
	local l = BagRules.Offset(seat, s)
	local run = math.min(1, s.pace / 14)
	-- inclinado para a frente segurando o peso; o saco que fica para trás puxa o tronco, o que bate nas costas empurra
	local lean = if item then mix(7, 11, run) else mix(5, 13, w) + run * mix(4, 7, w)
	local pull = (if item then 6 else mix(9, 26, w)) * l.Z - (if item then 4 else mix(4, 13, w)) * math.max(0, -l.Y)
	local pitch = math.clamp(-lean + pull, -34, 10)
	local side = if item then -8 * l.X else mix(2.5, 9, w) - mix(8, 16, w) * l.X
	local yaw = (if item then 0 else mix(4, 9, w)) - run * mix(7, 4, w) * stride
	local dip = 0
	if not item then
		dip = 0.05 * w + run * mix(0.03, 0.1, w) * (1 - stride * stride)
	end
	dip = math.clamp(dip + mix(0.1, 0.42, w) * math.max(0, -l.Y) + (sink or 0), 0, 0.42)
	return {
		Waist = { rad(pitch), rad(yaw), rad(math.clamp(side, -16, 18)) },
		Neck = { rad(-pitch * 0.72), rad(-yaw * 0.8), rad(-side * 0.6) },
		Sink = dip,
		Hip = math.acos(math.clamp(1 - dip / THIGH_AND_SHIN, -1, 1)),
		Free = if item then 0 else math.clamp((w - 0.3) / 0.45, 0, 1),
		Swing = -stride * run,
	}
end

-- a corda por cima do ombro, no tronco: a mão que puxa, a quina da frente e a quina de trás (de onde o saco pende)
function BagRules.Cord(seat: Seat, side: number): { Vector3 }
	local t = seat.Torso
	local x = if seat.Kind == "Item" then side * 0.3 * t.X else shoulder(seat.Weight) * t.X
	local up = 0.545 * t.Y
	return {
		Vector3.new(if seat.Kind == "Item" then side * 0.29 * t.X else 0.33 * t.X, 0.16 * t.Y, -(0.5 * t.Z + 0.3 * seat.Tall)),
		Vector3.new(x, up, -0.47 * t.Z),
		Vector3.new(x, up, 0.5 * t.Z),
	}
end

-- a corda do item, vista da junta dele: da quina de trás do ombro até onde está amarrada, no meio, entre o item e as costas
function BagRules.Tie(seat: Seat, side: number): (Vector3, Vector3)
	local top = seat.C0:PointToObjectSpace(BagRules.Cord(seat, side)[3])
	return top, Vector3.new(side * 0.1 * seat.Tall, -1.1 * seat.Reach, top.Z + CORD / 2)
end

local NAMES = { [1] = { "RightShoulder", "RightElbow", "RightWrist" }, [-1] = { "LeftShoulder", "LeftElbow", "LeftWrist" } }

-- links = o encaixe das seis juntas dos braços (nomes do R15). Devolve o Transform de cada uma e o peso (sem ele, 1)
function BagRules.Arms(links: { [string]: Link }, seat: Seat, look: Look, tug: number, out: { [string]: CFrame }?, weights: { [string]: number }?): ({ [string]: CFrame }, { [string]: number })
	local pose, share = out or {}, weights or {}
	local item = seat.Kind == "Item"
	for side, names in NAMES do
		local top, middle, ending = links[names[1]], links[names[2]], links[names[3]]
		if not (top and middle and ending) then
			continue
		end
		if side == 1 or item then
			local upper = (top.C1:Inverse() * middle.C0).Position
			local lower = (middle.C1:Inverse() * ending.C0).Position + ending.C1:Inverse().Position -- até o meio da mão
			local cord = BagRules.Cord(seat, side)
			local target = cord[1] + (cord[2] - cord[1]).Unit * tug
			local lean = Vector3.new(side * 0.62, -0.8, 0.3)
			pose[names[1]], pose[names[2]] = ArmIK.Solve(upper, lower, top.C0:PointToObjectSpace(target), side, lean)
			pose[names[3]] = CFrame.Angles(rad(if item then -6 else -14), 0, 0)
			share[names[1]], share[names[2]], share[names[3]] = 1, 1, 1
		else -- o braço livre: abre para equilibrar o saco pesado e balança pouco; no leve, corre como sempre
			local open = look.Free
			pose[names[1]] = CFrame.Angles(rad(6 + 24 * look.Swing), 0, rad(-(16 + 26 * open)))
			pose[names[2]] = CFrame.Angles(rad(34 + 10 * look.Swing), 0, 0)
			pose[names[3]] = CFrame.identity
			share[names[1]], share[names[2]], share[names[3]] = 0.85 * open, 0.85 * open, 0.5 * open
		end
	end
	return pose, share
end

-- a ajeitada no ombro: dobra os joelhos, dá um tranco para cima e o saco pula. t em segundos desde o começo; acaba em Hitching
BagRules.Hitching = 0.62
BagRules.HitchAt = 0.2 -- o instante do tranco
BagRules.HitchKick = { Sack = 6.5, Item = 3.2 } -- a força dele: quantas vezes o alcance por segundo, para cima
function BagRules.Hitch(t: number): (number, number)
	if t <= 0 or t >= BagRules.Hitching then
		return 0, 0
	end
	local a = BagRules.HitchAt
	local sink = if t < a then math.sin(t / a * math.pi / 2) else math.max(0, math.cos((t - a) / 0.16 * math.pi / 2)) * (if t - a < 0.16 then 1 else 0)
	local up = if t > a then math.sin((t - a) / (BagRules.Hitching - a) * math.pi) else 0
	return sink, up
end

---------------------------------------------------------------------
-- As notas que escapam
---------------------------------------------------------------------

BagRules.NoteLife = 1.9
-- { segundos correndo sem parar até a primeira, o tempo entre uma e outra no saco leve e no pesado }
BagRules.NoteEvery = { 2.6, 1.7, 0.75 }

local function noise(seed: number, k: number): number
	local v = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453
	return (v - math.floor(v)) * 2 - 1
end

-- no quadro da boca do saco parada no lugar de onde ela saiu (+Y para cima, +Z para trás de quem corre)
function BagRules.Note(seed: number, t: number): (Vector3, CFrame, number)
	local a, b, c = noise(seed, 1), noise(seed, 2), noise(seed, 3)
	local fade = math.clamp((t - BagRules.NoteLife * 0.72) / (BagRules.NoteLife * 0.28), 0, 1)
	-- sai voando para cima e desce planando de um lado para o outro
	local rise = 1.9 * (1 - math.exp(-3.2 * t)) * (1 + 0.25 * a) - 1.25 * t - 0.55 * t * t
	local sway = math.sin(t * (4.6 + b) + c * 3)
	local at = Vector3.new(a * 0.9 * t + sway * 0.34, rise, (1.1 + 0.5 * b) * (1 - math.exp(-2.4 * t)))
	return at, CFrame.Angles(sway * 0.75 + 0.3, c * 3 + t * 1.6 * (if b > 0 then 1 else -1), math.cos(t * (4.6 + b) + c * 3) * 0.6), fade
end

return BagRules
