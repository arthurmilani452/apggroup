--[[
	JunkSceneRules: as contas da cena de entrar no Ferro-Velho e do gambá que vende lá (Config.JunkShop). Puro: só CFrame e Vector3 (o Lune testa com o
	@lune/roblox). Quem desenha é o StarterPlayerScripts/JunkScene. Dois lugares, cada um no quadro dele:
	  • a rua: o quadro do ônibus no mapa (a origem no chão, no meio dele; +Z para a praça, X para a direita de quem olha da praça);
	  • lá dentro: o quadro do modelo LojaSucata (a origem no chão, no meio da sala; X de -8 a 8, o fundo em Z = -5 e a boca aberta em Z = 4).
	O gambá tem o quadro dele (a origem entre os pés, a frente = -Z). A pose é uma lista de números (graus e studs): X, Y, Z, Yaw, Lean (para a frente),
	Tilt (para -X), HX (olha para cima), HY (vira para -X), HZ, RX/RZ (o braço do lado +X: para a frente e para cima; para fora), LX/LZ (o outro), G (os
	óculos: 0 = na testa, 1 = no rosto), Tail e Fist (a joinha: de 0,5 para cima o punho fechado toma o lugar da luva).
	  • Rules.Kind({ Calm, Ready, Still, Seen }) -> "First" | "Next" | "Still" | nil     qual cena passa; nil = a loja abre direto
	  • Rules.Length(cena, tem porta?) -> segundos;  Rules.Times;  Rules.Beats[cena] = { { segundo, som, volume, velocidade } }
	  • Rules.Frame(cena, t, onde) -> Frame              tudo de um instante; depois do fim, o quadro que fica atrás do painel: parado, e o
	    gambá se apoia no balcão em Times.Settle segundos
	  • Rules.Fold(u, lado) -> graus                     a folha da porta (lado -1 = a da esquerda)
	  • Rules.Joints(caixa, pontos?) -> Joints           as juntas, medidas nas caixas dos rótulos; pontos = os do desenho, se houver, mandam
	  • Rules.Frames(pose, juntas) -> { [rótulo] = CFrame }     "Punho" = o lugar da joinha
	  • Rules.Gaze(ponto, cabeça) -> (graus, graus);  Rules.Chase(agora, alvo, dt, pressa) -> número       o olhar, com limite e devagar
	  • Rules.Vendor(relógio, giro, altura, desde?, entra?) -> Pose     no mapa: respira, olha e acena para quem chegou há `desde` segundos; `entra` = os
	    segundos desde que a pessoa foi para a porta: ele abaixa os óculos e se esconde atrás do balcão, para o susto de lá de dentro
	  • Rules.Figure(relógio, jeito, desde, giro, altura, parado?) -> Pose     no canto do painel: "Idle", "Pick", "Bought" (joinha) e "Short" (de ombros)
	  • Rules.Corner(tela, painel, escala) -> { W, H, X, Y }?   o lugar dele no canto do painel; nil = não cabe
	  • Rules.Lens(caixa, juntas, tamanho) -> (câmera, lente)   a câmera desse canto: as mãos cabem inteiras em todos os jeitos
	  • Rules.Cast(tem?) -> nome?        qual modelo faz o gambá de perto; nil = nenhum no jogo: o boneco de peças
	  • Rules.Look.Get(nome) -> peças    o boneco de peças (Rules.Doll) e o punho da joinha (Rules.Fist), no formato do MalaLook
]]
local Config = require(script.Parent.Config)
local MalaPose = require(script.Parent.MalaPose)

local JunkSceneRules = {}

export type Pose = { [string]: number }
export type Body = { [string]: { number } }
export type Where = { Aspect: number, From: Vector3, Door: { X: number, Z: number, Step: number }?, Gate: { X: number, Z: number } }
export type Frame = {
	Phase: string, -- "Out" (a rua) ou "In" (lá dentro)
	Camera: CFrame, Fov: number,
	Flash: number, -- o clarão quente que cobre a tela
	Floor: CFrame, Body: Body, -- o chão embaixo da cópia da pessoa e as juntas dela (graus)
	Door: number, -- 0 fechada, 1 dobrada
	Gate: number, -- graus da catraca
	Lamps: number, -- as luzes do teto
	Strap: number, -- graus do pega-mão
	Seller: Pose,
	Glint: { number }, -- o brilho de cada arma da parede, da esquerda para a direita
}
export type Joints = { Neck: Vector3, Temple: Vector3, Down: number, Tail: Vector3, Arm: { [string]: Vector3 }, Side: { [string]: number }, Hand: Vector3 } -- Hand: a mão do lado +X
export type Spot = { W: number, H: number, X: number, Y: number }
type Box = (label: string) -> (Vector3?, Vector3?)

local ramp, smooth, hump, turn = MalaPose.Ramp, MalaPose.Smooth, MalaPose.Hump, MalaPose.Turn

local OUT, IN, NEXT, STILL = 0.85, 2.05, 0.65, 0.3 -- (s) a rua; lá dentro; as outras vezes; menos movimento
local POP = 0.78 -- lá dentro: a hora em que o gambá pula de trás do balcão
local SETTLE = 0.45 -- (s) o painel abriu: ele baixa os braços e se apoia no balcão
local CROUCH = -3.9 -- agachado: do caixote (1,2), o alto da cabeça (4,7) fica bem abaixo do tampo (3,2)
local THIRD, REST = 120, -30 -- a catraca: um terço de volta por pessoa; parada, nenhuma alça fica no caminho da porta nem de quem já passou
local FOLD = 84
local WEAPONS = 6
-- a câmera lá dentro: { olho, para onde olha }: começa recuada, chega ao lugar do cenário e se aproxima devagar
local EYES = {
	{ Vector3.new(-2.9, 5.5, 13.2), Vector3.new(-1.2, 3.3, -1) },
	{ Vector3.new(-1.5, 5.2, 11), Vector3.new(1.4, 3.4, -2) },
	{ Vector3.new(0.2, 4.9, 8.6), Vector3.new(1.9, 3.9, -2.6) },
}
local LENS = 50
local SPOT = Vector3.new(-2.1, 0, 1.4) -- onde a pessoa fica
local SELLER = Vector3.new(2.6, 1.2, -2.6) -- onde ele fica, em cima do caixote dele (como no mapa), virado para +Z
local FACING = -51 -- da pessoa para ele

JunkSceneRules.Times = { Out = OUT, In = IN, Next = NEXT, Still = STILL, Pop = POP, Settle = SETTLE }
JunkSceneRules.Seller = SELLER
-- o escuro em volta da sala: nenhuma tela, larga ou em pé, vê o céu. { meio, tamanho }
JunkSceneRules.Dark = {
	{ Vector3.new(0, 10.4, 4.5), Vector3.new(24, 1, 24) }, { Vector3.new(0, -1.4, 4.5), Vector3.new(24, 1, 24) }, { Vector3.new(0, 4.5, -7), Vector3.new(24, 12, 1) },
	{ Vector3.new(-9.8, 4.5, 4.5), Vector3.new(1, 12, 24) }, { Vector3.new(9.8, 4.5, 4.5), Vector3.new(1, 12, 24) },
}
JunkSceneRules.Beats = {
	First = {
		{ 0.03, "Pistons", 0.3, 1.7 }, { 0.52, "UiPress", 0.4, 0.7 }, { OUT + 0.5, "UiEquip", 0.5, 0.78 }, { OUT + 0.68, "UiPress", 0.5, 1.5 }, { OUT + POP, "Boing", 0.35, 1.15 },
		{ OUT + 1.26, "UiPress", 0.5, 1.2 }, { OUT + 1.44, "LevelUp", 0.2, 1.2 },
	},
	Next = { { 0.02, "UiEquip", 0.4, 0.85 } },
	Still = { { 0.02, "UiEquip", 0.4, 0.85 } },
} :: { [string]: { { any } } }

local function mix(a: number, b: number, w: number): number
	return a + (b - a) * w
end

-- passa um pouco do ponto e volta
local function spring(u: number): number
	return smooth(math.min(1, u * 1.35)) + 0.13 * math.sin(math.pi * math.clamp(u * 1.6 - 0.6, 0, 1))
end

local function blend(a: Body, b: Body, w: number): Body
	if w <= 0 then
		return a
	end
	local out: Body = {}
	for _, list in { a, b } do
		for joint in list do
			if not out[joint] then
				local p, q, v = a[joint] or {}, b[joint] or {}, table.create(6, 0)
				for i = 1, 6 do
					v[i] = mix(p[i] or 0, q[i] or 0, w)
				end
				out[joint] = v
			end
		end
	end
	return out
end

---------------------------------------------------------------------
-- Qual cena, e quanto ela dura
---------------------------------------------------------------------

function JunkSceneRules.Kind(state: { Calm: boolean, Ready: boolean, Still: boolean, Seen: boolean }): string?
	if not (state.Calm and state.Ready) then
		return nil
	end
	return if state.Still then "Still" elseif state.Seen then "Next" else "First"
end

function JunkSceneRules.Length(kind: string, door: boolean): number
	return if kind == "First" then (if door then OUT else 0) + IN elseif kind == "Next" then NEXT else STILL
end

---------------------------------------------------------------------
-- A pessoa (as juntas do R15, em graus)
---------------------------------------------------------------------

local STAND: Body = { RightShoulder = { 0, 0, 5 }, LeftShoulder = { 0, 0, -5 }, RightElbow = { 10, 0, 0 }, LeftElbow = { 10, 0, 0 } }
local TUCK: Body = {
	Root = { -4, 0, 0 }, Waist = { -12, 0, 0 }, RightHip = { 74, 0, 4 }, LeftHip = { 46, 0, -4 }, RightKnee = { -84, 0, 0 }, LeftKnee = { -70, 0, 0 },
	RightShoulder = { 60, 0, 46 }, LeftShoulder = { 60, 0, -46 }, RightElbow = { 30, 0, 0 }, LeftElbow = { 30, 0, 0 },
}
local SLIM: Body = { -- de lado no vão da porta, de braços e pernas recolhidos
	Root = { -4, 0, 0 }, Waist = { -6, 0, 0 }, RightHip = { 44, 0, 2 }, LeftHip = { 20, 0, -2 }, RightKnee = { -70, 0, 0 }, LeftKnee = { -46, 0, 0 },
	RightShoulder = { 14, 0, 4 }, LeftShoulder = { 14, 0, -4 }, RightElbow = { 40, 0, 0 }, LeftElbow = { 40, 0, 0 },
}
local PUSH: Body = {
	Waist = { -10, 0, 0 }, RightShoulder = { 74, 0, -8 }, LeftShoulder = { 60, 0, 6 }, RightElbow = { 18, 0, 0 }, LeftElbow = { 30, 0, 0 }, RightHip = { 26, 0, 0 }, LeftHip = { -18, 0, 0 },
	RightKnee = { -20, 0, 0 }, LeftKnee = { -26, 0, 0 },
}
local SCARE: Body = {
	Root = { 7, 0, 0 }, Waist = { 14, 0, 0 }, Neck = { 6, 0, 0 }, RightShoulder = { 96, 0, 52 }, LeftShoulder = { 96, 0, -52 }, RightElbow = { 46, 0, 0 }, LeftElbow = { 46, 0, 0 },
	RightHip = { 30, 0, 12 }, LeftHip = { 6, 0, -12 }, RightKnee = { -44, 0, 0 }, LeftKnee = { -16, 0, 0 },
}

-- a passada: `far` = quanto já andou (studs); `power` = 1 correndo, 0,6 andando
local function stride(far: number, power: number): Body
	local s, c = math.sin(far * 1.35), math.cos(far * 1.35)
	return {
		Root = { 0, 0, 0, 0, 0.11 * math.abs(c) * power, 0 }, Waist = { -8 * power, 7 * s * power, 0 },
		RightHip = { 52 * s * power, 0, 2 }, LeftHip = { -52 * s * power, 0, -2 },
		RightKnee = { -(12 + 62 * math.max(0, c)) * power, 0, 0 }, LeftKnee = { -(12 + 62 * math.max(0, -c)) * power, 0, 0 },
		RightShoulder = { -48 * s * power, 0, 7 }, LeftShoulder = { 48 * s * power, 0, -7 }, RightElbow = { 48 * power, 0, 0 }, LeftElbow = { 48 * power, 0, 0 },
	}
end

-- o caminho em pedaços retos: { segundo, x, z }. Devolve o ponto e o quanto já andou
local function walk(keys: { { number } }, t: number): (number, number, number)
	local far = 0
	for i = 2, #keys do
		local a, b = keys[i - 1], keys[i]
		local step = math.sqrt((b[2] - a[2]) ^ 2 + (b[3] - a[3]) ^ 2)
		if t < b[1] or i == #keys then
			local u = ramp(t, a[1], b[1])
			return mix(a[2], b[2], u), mix(a[3], b[3], u), far + step * u
		end
		far += step
	end
	return keys[1][2], keys[1][3], 0
end

---------------------------------------------------------------------
-- A rua: a câmera desce de lado até a porta, ela dobra, sai luz e a pessoa sobe o degrau num pulinho
---------------------------------------------------------------------

function JunkSceneRules.Fold(u: number, side: number): number
	return side * FOLD * smooth(math.clamp(u, 0, 1))
end

local RUN, REACH = 0.5, 8 -- até quando corre; quem está mais longe que isso da porta começa a REACH dela

local function street(t: number, where: Where): Frame
	local door = where.Door :: any
	local foot = Vector3.new(door.X, 0, door.Z + 2)
	local away = (where.From - foot) * Vector3.new(1, 0, 1)
	local start = foot + (if away.Magnitude > REACH then away.Unit * REACH else away)
	local far = (start - foot).Magnitude
	local u = 1 - (1 - ramp(t, 0, RUN)) ^ 1.25
	local leap = ramp(t, RUN + 0.02, OUT)
	local at = start:Lerp(foot, u):Lerp(Vector3.new(door.X, door.Step, door.Z - 1.4), smooth(leap)) + Vector3.new(0, 1.3 * math.sin(math.pi * leap), 0)
	local aim = if far > 0.6 then math.deg(math.atan2(start.X - foot.X, start.Z - foot.Z)) else 0
	-- de cara para a porta (ela entra andando para -Z) e, no pulo, de lado: o vão é mais estreito que os ombros, e lá dentro ela já segue para a direita
	local yaw = mix(aim, 0, smooth(ramp(t, RUN - 0.16, RUN + 0.06))) - 66 * smooth(ramp(t, RUN - 0.02, RUN + 0.2))
	-- a tela em pé precisa de mais distância para caber a porta inteira
	local back = 1 + 0.5 * (1 - ramp(where.Aspect, 0.7, 1.45))
	local near_ = smooth(ramp(t, 0.05, OUT))
	local eye = Vector3.new(door.X + mix(-4.6, -1.7, near_), mix(4.9, 3.9, near_), door.Z + mix(12, 6.2, near_) * back)
	local look = Vector3.new(door.X + mix(0.7, 0.1, near_), mix(3, 3.5, near_), door.Z - near_)
	local pose = blend(blend(stride(far * u, 1), TUCK, smooth(ramp(t, RUN, RUN + 0.1))), SLIM, smooth(ramp(t, RUN + 0.06, RUN + 0.19)))
	return {
		Phase = "Out", Camera = CFrame.lookAt(eye, look) * turn(0, 0, mix(-5, 0, near_)), Fov = mix(58, LENS, near_), Flash = ramp(t, OUT - 0.16, OUT) ^ 2, Floor = CFrame.new(at) * turn(0, yaw, 0), Body = pose,
		Door = ramp(t, 0.05, 0.43), Gate = REST, Lamps = 0, Strap = 0, Seller = { Y = CROUCH, G = 1 }, Glint = table.create(WEAPONS, 0),
	}
end

---------------------------------------------------------------------
-- Lá dentro
---------------------------------------------------------------------

local function shot(kind: string, t: number, person: number, aspect: number): (CFrame, number)
	local a, b = 1, 1
	if kind == "First" then
		a, b = smooth(ramp(t, 0, 0.72)), smooth(ramp(t, 0.72, IN))
	elseif kind == "Next" then
		b = smooth(ramp(t, 0, NEXT))
	end
	local eye, look = EYES[1][1]:Lerp(EYES[2][1], a):Lerp(EYES[3][1], b), EYES[1][2]:Lerp(EYES[2][2], a):Lerp(EYES[3][2], b)
	-- em pé não cabe a sala toda: a câmera acompanha a pessoa e, na hora do susto, vira para ele
	local tall = 1 - smooth(ramp(aspect, 0.7, 1.4))
	local focus = mix(person + 0.7, 2.3, if kind == "First" then smooth(ramp(t, POP - 0.14, POP + 0.18)) elseif kind == "Next" then smooth(ramp(t, 0, 0.3)) else 1)
	eye = eye:Lerp(Vector3.new(focus * 0.86, 5.2, 11.6), tall)
	look = look:Lerp(Vector3.new(focus, 3.6, -1.6), tall)
	return CFrame.lookAt(eye, look), LENS + 18 * tall
end

-- as luzes do teto: pegam no tranco
local function lamps(t: number): number
	if t >= 0.36 then
		return mix(0.8, 1, ramp(t, 0.36, 0.5))
	end
	return if (t > 0.07 and t < 0.13) then 0.85 elseif t > 0.21 and t < 0.27 then 0.95 else 0.2
end

-- apoiado no balcão, com as duas mãos no tampo, olhando para a pessoa: é assim que ele espera atrás do painel
local LEANING: Pose = { Y = 0, Yaw = -10, Lean = 12, HY = -20, HX = 12, HZ = -4, RX = 80, RZ = 12, LX = 78, LZ = 12, G = 0, Tail = 0 }

local function between(a: Pose, b: Pose, w: number): Pose
	local out: Pose = {}
	for _, list in { a, b } do
		for key in list do
			out[key] = mix(a[key] or 0, b[key] or 0, w)
		end
	end
	return out
end

local function seller(kind: string, t: number): Pose
	if kind == "Next" then -- já está no balcão: levanta uma das mãos e acena
		local hi = math.min(1, hump(t, 0, NEXT) * 2)
		return between(LEANING, { Y = 0.06, Yaw = -10, Lean = 3, HY = -20, HX = 5, HZ = -8, RX = 156, RZ = 28 + 14 * math.sin(t * 17), LX = 72, LZ = 14, Tail = 14 }, hi)
	elseif kind ~= "First" then
		return LEANING
	end
	local up = spring(ramp(t, POP, POP + 0.26))
	local hand = smooth(ramp(t, 1.02, 1.18)) * (1 - smooth(ramp(t, 1.36, 1.48))) -- a mão vai aos óculos...
	local lift = smooth(ramp(t, 1.2, 1.36)) -- ...e empurra para a testa
	local open = smooth(ramp(t, 1.37, 1.56)) -- os braços abrem num "Y", como quem recebe um amigo, cada um no seu balanço
	local bounce = hump(t, 1.42, 1.7)
	local sway = open * 6
	return {
		Y = mix(CROUCH, 0, up) + 0.16 * bounce + 0.14 * open, Yaw = -10 * up, Lean = -7 * hump(t, POP, POP + 0.4) - 4 * bounce, HY = -20 * up, HX = mix(-6, 4, open) + 14 * hump(t, 1.18, 1.5),
		HZ = open * (8 + 2 * math.sin(t * 8)), RX = mix(mix(48, 132 + 24 * lift, hand), -14, open), RZ = mix(mix(14, -8, hand), 105, open) + sway * math.sin(t * 9),
		LX = mix(48, -14, open), LZ = mix(14, 105, open) + sway * math.sin(t * 9 + 2.1), G = 1 - lift, Tail = 26 * math.sin((t - POP) * 13) * (1 - ramp(t, POP + 0.2, IN)) * up,
	}
end

local function inside(kind: string, t: number, where: Where): Frame
	local gate = where.Gate
	local x, z, y, yaw, body, spin = SPOT.X, SPOT.Z, 0, FACING, STAND, REST + THIRD
	local strap, light, glint = 0, 1, table.create(WEAPONS, 0)
	if kind == "First" then
		local side = gate.Z + 2 -- passa do lado de cá do pé da catraca, entre a alça que ela empurra e a que vem atrás
		local far
		x, z, far = walk({ { 0, -7.6, 1.9 }, { 0.2, gate.X - 1.8, side }, { 0.62, gate.X + 1.4, side - 0.15 }, { POP + 0.1, -2.35, 1.55 }, { POP + 0.32, -2.6, 1.6 }, { 1.4, -2.6, 1.6 }, { 1.75, SPOT.X, SPOT.Z } }, t)
		yaw = mix(-90, FACING, smooth(ramp(t, 0.68, POP + 0.12)))
		y = 0.6 * (1 - ramp(t, 0, 0.13)) ^ 2 + 0.55 * hump(t, POP + 0.02, POP + 0.3)
		body = blend(stride(far, 0.72), TUCK, 0.5 * (1 - ramp(t, 0, 0.16)))
		body = blend(body, PUSH, 0.9 * smooth(ramp(t, 0.16, 0.28)) * (1 - smooth(ramp(t, 0.56, 0.68))))
		body = blend(body, STAND, smooth(ramp(t, POP - 0.02, POP + 0.06)))
		body = blend(body, SCARE, smooth(ramp(t, POP, POP + 0.08)) * (1 - smooth(ramp(t, POP + 0.3, POP + 0.6))))
		local hi = smooth(ramp(t, 1.5, 1.64)) * (1 - smooth(ramp(t, 1.86, IN))) -- "e aí!"
		body = blend(body, { RightShoulder = { 158, 0, 16 + 18 * math.sin(t * 19) }, RightElbow = { 22, 0, 0 }, LeftShoulder = { 0, 0, -6 }, LeftElbow = { 12, 0, 0 } }, hi)
		spin = REST + THIRD * smooth(ramp(t, 0.2, 0.76)) + 7 * hump(t, 0.74, 0.86) -- passa do ponto e volta: clac-clac
		strap = 15 * math.exp(-1.5 * t) * math.sin(t * 8 + 0.9) * (1 - ramp(t, 1.6, IN))
		light = lamps(t)
		for i = 1, WEAPONS do
			glint[i] = hump(t, 1.24 + 0.09 * (i - 1), 1.52 + 0.09 * (i - 1))
		end
	elseif kind == "Next" then
		local far
		x, z, far = walk({ { 0, SPOT.X - 1.5, SPOT.Z + 0.5 }, { 0.34, SPOT.X, SPOT.Z } }, t)
		yaw = mix(-74, FACING, smooth(ramp(t, 0.1, 0.34)))
		body = blend(stride(far, 0.6), STAND, smooth(ramp(t, 0.24, 0.38)))
	end
	local camera, lens = shot(kind, t, x, where.Aspect)
	local fade = if kind == "Still" then 0.6 * (1 - ramp(t, 0, STILL)) elseif kind == "Next" then 0.92 * (1 - smooth(ramp(t, 0, 0.24))) else 1 - smooth(ramp(t, 0.02, 0.3))
	return {
		Phase = "In", Camera = camera, Fov = lens, Flash = fade, Floor = CFrame.new(x, y, z) * turn(0, yaw, 0), Body = body, Door = 0, Gate = spin, Lamps = light, Strap = strap, Seller = seller(kind, t), Glint = glint,
	}
end

function JunkSceneRules.Frame(kind: string, t: number, where: Where): Frame
	local door = where.Door ~= nil
	local length = JunkSceneRules.Length(kind, door)
	local now = math.clamp(t, 0, length)
	local out = if kind == "First" and door then OUT else 0
	local f = if now < out then street(now, where) else inside(kind, now - out, where)
	if t > length then
		f.Seller = between(f.Seller, LEANING, smooth(ramp(t, length, length + SETTLE)))
	end
	return f
end

---------------------------------------------------------------------
-- As juntas do gambá
---------------------------------------------------------------------

local function told(points: any?, name: string): Vector3?
	local p = points and points[name]
	return if type(p) == "table" then Vector3.new(p[1], p[2], p[3]) else nil
end

function JunkSceneRules.Joints(box: Box, points: any?): Joints
	local size, mid = box("Corpo")
	local body, belly = size or Vector3.new(2, 3, 1.4), mid or Vector3.new(0, 1.5, 0)
	size, mid = box("Cabeca")
	local head, face = size or Vector3.new(1.8, 1.7, 1.8), mid or Vector3.new(0, 3.8, 0)
	local _, glass = box("Oculos")
	local temple = told(points, "Temple") or face
	local J: Joints = {
		Neck = told(points, "Neck") or Vector3.new(face.X, (belly.Y + body.Y / 2 + face.Y - head.Y / 2) / 2, belly.Z),
		Temple = temple, Down = 45, Tail = Vector3.new(0, 1.2, 0.6), Arm = {}, Side = {}, Hand = Vector3.new(1, 1.1, 0),
	}
	if glass then -- da testa para o meio do rosto, um pouco abaixo
		J.Down = math.clamp(math.deg(math.atan2(glass.Y - temple.Y, temple.Z - glass.Z)) + 8, 10, 80)
	end
	if points and tonumber(points.Down) then
		J.Down = points.Down
	end
	size, mid = box("Rabo")
	if size and mid then
		J.Tail = Vector3.new(math.clamp(0, mid.X - size.X / 2, mid.X + size.X / 2), mid.Y - size.Y * 0.3, mid.Z - size.Z / 2 + 0.1)
	end
	J.Tail = told(points, "Rabo") or J.Tail
	for _, label in { "BracoE", "BracoD" } do
		size, mid = box(label)
		if size and mid then
			local side = if mid.X >= 0 then 1 else -1
			J.Side[label] = side
			J.Arm[label] = told(points, label) or Vector3.new(mid.X - side * (size.X / 2 - 0.25), mid.Y + size.Y / 2 - 0.28, mid.Z)
			if side > 0 then
				J.Hand = Vector3.new(mid.X + 0.13, mid.Y - size.Y / 2 + 0.38, mid.Z - 0.08)
			end
		end
	end
	return J
end

local function about(at: Vector3, spin: CFrame): CFrame
	return CFrame.new(at) * spin * CFrame.new(-at)
end

function JunkSceneRules.Frames(p: Pose, J: Joints): { [string]: CFrame }
	local body = CFrame.new(p.X or 0, p.Y or 0, p.Z or 0) * turn(0, p.Yaw, 0) * turn(-(p.Lean or 0), 0, p.Tilt)
	local head = body * about(J.Neck, turn(0, p.HY, 0) * turn(p.HX, 0, p.HZ))
	local moves = { Corpo = body, Cabeca = head, Oculos = head * about(J.Temple, turn(-J.Down * (p.G or 0), 0, 0)), Rabo = body * about(J.Tail, turn(0, p.Tail, 0)) }
	for label, at in J.Arm do
		local side = J.Side[label]
		local x, z = if side > 0 then p.RX else p.LX, if side > 0 then p.RZ else p.LZ
		moves[label] = body * about(at, turn(x, 0, side * (z or 0)))
		if side > 0 then
			moves.Punho = CFrame.new(moves[label] * J.Hand) * turn(0, p.Yaw, -7) -- a joinha fica sempre em pé, de frente
		end
	end
	return moves
end

---------------------------------------------------------------------
-- Quem faz o gambá, e as peças que não vêm do desenho
---------------------------------------------------------------------

-- de perto (a cena e o canto do painel): o GambaSucataPerto, mais redondo; sem ele, o do mapa; sem nenhum dos dois, nil = o boneco de peças daqui.
-- `has(nome)` = o modelo está no jogo. No mapa quem manda é a âncora Vendor: sempre o GambaSucata, o leve
function JunkSceneRules.Cast(has: (string) -> boolean): string?
	return if has("GambaSucataPerto") then "GambaSucataPerto" elseif has("GambaSucata") then "GambaSucata" else nil
end

type Piece = { Label: string, Shape: string, Size: { number }, At: { number }, Turn: { number }, Color: number, Material: string? } -- o formato do MalaLook
local FUR, NIGHT, PINK, GLOVE = 0x9A92AC, 0x33293F, 0xF79AA6, 0x2FA9A2

-- a joinha: a luva do desenho é aberta; na hora da compra ela dá lugar a este punho fechado, com o polegar para cima
local function fist(): { Piece }
	local list: { Piece } = {}
	local function put(at: { number }, size: { number }, tilt: number?)
		table.insert(list, { Label = "Punho", Shape = "Ball", Size = size, At = at, Turn = { 0, 0, tilt or 0 }, Color = GLOVE })
	end
	put({ 0, 0, 0 }, { 0.88, 0.8, 0.7 })
	put({ -0.12, 0.5, 0 }, { 0.3, 0.74, 0.32 }, 6)
	put({ -0.14, 0.24, -0.06 }, { 0.42, 0.46, 0.44 })
	for i = 0, 3 do -- os quatro dedos dobrados
		put({ 0.03, 0.27 - 0.17 * i, -0.24 }, { 0.72 - 0.03 * i, 0.2, 0.34 })
	end
	return list
end

-- o boneco de peças: os mesmos rótulos, juntas e tamanho do desenho
local function doll(): { Piece }
	local list: { Piece } = {}
	local function put(label: string, color: number, size: { number }, at: { number }, tilt: { number }?, shape: string?, material: string?)
		table.insert(list, { Label = label, Shape = shape or "Ball", Size = size, At = at, Turn = tilt or { 0, 0, 0 }, Color = color, Material = material })
	end
	put("Corpo", FUR, { 1.7, 2.3, 1.45 }, { 0, 1.85, 0 })
	put("Corpo", 0xFFC531, { 1.45, 1.8, 0.6 }, { 0, 1.72, -0.5 }) -- o avental e o bolso
	put("Corpo", 0xE0901E, { 0.95, 0.5, 0.22 }, { 0, 1.5, -0.76 })
	put("Cabeca", 0x6B627F, { 1.55, 1.5, 1.5 }, { 0, 3.65, 0 })
	put("Cabeca", 0xFFF3E2, { 1.15, 0.95, 1.5 }, { 0, 3.4, -0.72 })
	put("Cabeca", PINK, { 0.34, 0.3, 0.3 }, { 0, 3.55, -1.46 })
	put("Cabeca", 0xFFCB3A, { 0.18, 0.22, 0.16 }, { 0.2, 3.1, -1.24 }) -- o dente de ouro
	for _, s in { 1, -1 } do
		local arm = if s > 0 then "BracoE" else "BracoD"
		put("Corpo", 0x7A4526, { 0.62, 0.5, 0.95 }, { 0.4 * s, 0.25, -0.16 })
		put("Corpo", 0x3D5DA8, { 0.9, 0.72, 0.72 }, { 0.38 * s, 0.75, 0.04 }, { 0, 0, 90 }, "Cylinder")
		put("Cabeca", NIGHT, { 0.6, 0.5, 0.5 }, { 0.4 * s, 3.8, -0.56 })
		put("Cabeca", 0xFFFFFF, { 0.3, 0.32, 0.2 }, { 0.34 * s, 3.82, -0.76 })
		put("Cabeca", NIGHT, { 0.14, 0.17, 0.1 }, { 0.31 * s, 3.82, -0.85 })
		put("Cabeca", NIGHT, { 0.75, 0.8, 0.25 }, { 0.85 * s, 4.3, 0.15 })
		put("Cabeca", PINK, { 0.5, 0.55, 0.2 }, { 0.85 * s, 4.3, 0.06 })
		put("Oculos", 0xE2A334, { 0.36, 0.8, 0.8 }, { 0.42 * s, 4.28, -0.42 }, { 55, 90, 0 }, "Cylinder", "Metal")
		put("Oculos", 0x2E9C74, { 0.42, 0.56, 0.56 }, { 0.42 * s, 4.28, -0.42 }, { 55, 90, 0 }, "Cylinder")
		put(arm, FUR, { 0.56, 1.3, 0.56 }, { 0.82 * s, 2.02, -0.02 }, { 8, 0, 10 * s })
		put(arm, 0xFFEFD0, { 0.66, 0.42, 0.66 }, { 0.95 * s, 1.36, -0.12 })
		put(arm, GLOVE, { 0.66, 0.72, 0.6 }, { s, 1.04, -0.18 })
	end
	put("Rabo", PINK, { 0.34, 0.95, 0.34 }, { -0.5, 0.95, 0.75 }, { 0, 0, 80 })
	put("Rabo", PINK, { 0.32, 0.9, 0.32 }, { -1.2, 1.15, 0.75 }, { 0, 0, 55 })
	put("Rabo", PINK, { 0.3, 0.95, 0.3 }, { -1.62, 1.85, 0.68 }, { 0, 0, 18 })
	put("Rabo", PINK, { 0.28, 0.95, 0.28 }, { -1.8, 2.65, 0.62 }, { 0, 0, 6 })
	return list
end

JunkSceneRules.Doll, JunkSceneRules.Fist = "GambaPecas", "GambaJoinha"
JunkSceneRules.Look = { Get = function(name: string): { Piece }?
	return if name == "GambaJoinha" then fist() elseif name == "GambaPecas" then doll() else nil
end }

---------------------------------------------------------------------
-- Vivo no mapa e no painel
---------------------------------------------------------------------

local V = Config.JunkShop.Vendor

function JunkSceneRules.Gaze(point: Vector3, head: Vector3): (number, number)
	local d = point - head
	local flat = math.sqrt(d.X * d.X + d.Z * d.Z)
	if flat < 0.05 then
		return 0, 0
	end
	local yaw = math.deg(math.atan2(-d.X, -d.Z))
	local behind = 1 - ramp(math.abs(yaw), 105, 150) -- quem passa por trás dele: volta a olhar para a frente
	return math.clamp(yaw, -V.Turn, V.Turn) * behind, math.clamp(math.deg(math.atan2(d.Y, flat)), -V.Down, V.Up) * behind
end

function JunkSceneRules.Chase(now: number, target: number, dt: number, rate: number): number
	return target + (now - target) * math.exp(-rate * dt)
end

function JunkSceneRules.Vendor(clock: number, yaw: number, pitch: number, since: number?, coming: number?): Pose
	local breath = math.sin(clock * 1.9)
	local p: Pose = {
		Y = 0.04 * breath, Yaw = yaw * 0.24, HY = yaw * 0.76, HX = pitch + 1.6 * math.sin(clock * 1.9 + 0.7), HZ = 2 * math.sin(clock * 0.7), RX = 10 + 2 * breath, RZ = 8 + 2 * breath, LX = 10 - 2 * breath,
		LZ = 8 + 2 * breath, G = 0, Tail = 9 * math.sin(clock * 1.2),
	}
	if since then
		local w = smooth(ramp(since, 0.05, 0.28)) * (1 - smooth(ramp(since, 1.45, 1.8)))
		p.RX, p.RZ, p.HZ = mix(p.RX, 156, w), mix(p.RZ, 27 + 14 * math.sin(since * 14), w), mix(p.HZ, -6, w)
		p.Y += 0.06 * hump(since, 0.05, 0.4)
	end
	if coming then
		local down = smooth(ramp(coming, 0.16, 0.42))
		p.G, p.Y = smooth(ramp(coming, 0.02, 0.16)), p.Y + 0.14 * hump(coming, 0.04, 0.2) + CROUCH * down
		p.RX, p.RZ, p.LX, p.LZ = mix(p.RX, 40, down), mix(p.RZ, 12, down), mix(p.LX, 40, down), mix(p.LZ, 12, down)
	end
	return p
end

JunkSceneRules.Moods = { Idle = math.huge, Pick = 0.45, Bought = 1.5, Short = 1.25 } :: { [string]: number } -- quanto dura cada jeito (s)

local LEAN, SHRUG = 60, 23 -- quanto o braço encostado abre; quanto o outro abre quando ele dá de ombros
function JunkSceneRules.Figure(clock: number, mood: string, since: number, yaw: number, pitch: number, still: boolean?): Pose
	if still then -- menos movimento: só muda de pose
		clock, since = 0, if mood == "Idle" then 0 elseif mood == "Pick" then 9 else 0.62
	end
	local breath = if still then 0 else math.sin(clock * 1.9)
	-- encostado: o painel fica do lado -X, com a mão na borda dele
	local p: Pose = {
		X = 0, Y = 0.02 + 0.02 * breath, Yaw = 14, Tilt = 4, HY = yaw - 14, HX = pitch + 1.4 * breath, HZ = 0, RX = 8 + 2 * breath, RZ = 14 + 2 * breath, LX = 24, LZ = LEAN + breath, G = 0,
		Tail = if still then 0 else 10 * math.sin(clock * 1.2),
	}
	if mood == "Pick" then
		p.HX -= 13 * hump(since, 0, 0.42)
	elseif mood == "Bought" then -- joinha e um pulinho
		local w = smooth(ramp(since, 0, 0.14)) * (1 - smooth(ramp(since, 1.2, 1.5)))
		p.Y += if still then 0 else 0.6 * hump(since, 0.1, 0.44) + 0.25 * hump(since, 0.5, 0.76)
		p.RX, p.RZ, p.Fist, p.HY, p.HX, p.Tilt, p.Yaw = mix(p.RX, 100, w), mix(p.RZ, 6, w), w, mix(p.HY, 0, w), mix(p.HX, 7, w), mix(p.Tilt, -3, w), mix(p.Yaw, 4, w)
	elseif mood == "Short" then -- de ombros: "sem dinheiro não dá"
		local w = smooth(ramp(since, 0, 0.16)) * (1 - smooth(ramp(since, 0.95, 1.25)))
		p.RX, p.RZ, p.LX, p.LZ = mix(p.RX, 56, w), mix(p.RZ, SHRUG, w), mix(p.LX, 52, w), mix(p.LZ, 40, w)
		p.HY, p.HX, p.HZ, p.Yaw, p.Y = mix(p.HY, if still then 0 else 9 * math.sin(since * 13), w), mix(p.HX, -5, w), 13 * w, mix(p.Yaw, 2, w), p.Y + 0.1 * w
	end
	return p
end

-- a câmera do canto do painel: dos óculos ao pé, com folga para o pulinho; de cada lado, até a quina da luva no jeito em que aquele braço mais abre
-- (o do lado -X fica com a mão na borda do painel)
function JunkSceneRules.Lens(box: Box, J: Joints, size: Vector3): (CFrame, number)
	local far = { [-1] = size.X / 2, [1] = 1 }
	for label, at in J.Arm do
		local long, mid = box(label)
		local side = J.Side[label]
		if long and mid then
			local a = math.rad(if side < 0 then LEAN + 1 else SHRUG)
			local out, down = math.abs(mid.X) + long.X / 2 - math.abs(at.X), at.Y - mid.Y + long.Y / 2
			far[side] = math.max(far[side], math.abs(at.X) + out * math.cos(a) + down * math.sin(a))
		end
	end
	local tall = math.max(size.Y * 1.17, (far[-1] + far[1] + 0.1) / Config.JunkShop.Corner.Ratio)
	local x, lens = (far[1] - far[-1]) / 2, 20
	return CFrame.lookAt(Vector3.new(x, tall / 2 + 0.5, -tall / 2 / math.tan(math.rad(lens / 2))), Vector3.new(x, tall / 2 - 0.12, 0)), lens
end

function JunkSceneRules.Corner(viewW: number, viewH: number, panelW: number, panelH: number, scale: number): Spot?
	local K = Config.JunkShop.Corner
	local free = (viewW - panelW) / 2
	local wide = math.min(free + K.Lap - 2, panelH * K.Share * K.Ratio)
	local tall = wide / K.Ratio
	if free < K.Free or tall * scale < K.MinPx or (viewH - panelH) / 2 < -1 then
		return nil
	end
	return { W = math.floor(wide), H = math.floor(tall), X = K.Lap, Y = K.Foot }
end

return JunkSceneRules
