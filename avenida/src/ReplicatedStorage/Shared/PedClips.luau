--!strict
--[[
	PedClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada pessoa da rua se mexer (Config.PedestrianLook.People, pelo Id). Lógica pura (só
	números, testada no Lune): escreve os clipes no BodyClips, e quem toca é o BodyAnim, como os outros. Um ID em Config.Animations com o mesmo nome ganha.
	  PedClips.Register(clips, look)        cria os clipes de todo mundo em BodyClips.Clips: Ped<Id>Anda (o andar dela), Ped<Id>Mania (parada),
	                                        Ped<Id>Susto (o pulo quando o alarme toca), Ped<Id>Fuga (correndo) e PedAcenoR / PedAcenoL (o tchau de cada mão;
	                                        Ped<Id>Aceno, o de quem tem o seu)
	  PedClips.Name(id, kind)               o nome do clipe: "Walk", "Idle", "Scare", "Flee" ou "Wave"
	  PedClips.Rate(person, kind, speed)    a velocidade do clipe para o pé não patinar a `speed` studs/s (Walk e Flee; os outros, 1)
	  PedClips.Mouth(id, u)                 quanto a boca abre na fração u da mania: de 0 (como no modelo) a 1, em quatro passos
	  PedClips.Ball(kind, u)                a bola do craque na fração u (0 a 1) do clipe: x, y, z (no quadro do boneco padrão) e o giro dela, em radianos
	O andar sai de uma conta só (gait): as pernas de vaivém, o pé de baixo sempre no chão e, por cima, o balanço, o tronco e os braços de cada um. O que vai
	na mão (sacola, maleta, bolsa, regador) fica sempre em pé: o punho desfaz o giro do braço.
]]

local PedClips = {}

type V = { number }
type Pose = { [string]: V }

local L1, L2 = 0.75, 0.7 -- coxa e canela do boneco (Config.PedestrianLook.Rig)
local IDLE, WAVE, FLEE, SCARE = 0.5, 1, 2, 3 -- quem ganha quando dois tocam juntos
local TAU = 2 * math.pi

---------------------------------------------------------------------
-- contas
---------------------------------------------------------------------

local function sin(deg: number): number
	return math.sin(math.rad(deg))
end

local function cos(deg: number): number
	return math.cos(math.rad(deg))
end

-- giro x, depois y, depois z (graus), como as juntas do BodyAnim
local function turn(v: V): V
	local cx, sx, cy, sy, cz, sz = cos(v[1]), sin(v[1]), cos(v[2]), sin(v[2]), cos(v[3]), sin(v[3])
	return { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
end

local function mul(a: V, b: V): V
	local o = table.create(9, 0)
	for r = 0, 2 do
		for c = 1, 3 do
			o[r * 3 + c] = a[r * 3 + 1] * b[c] + a[r * 3 + 2] * b[3 + c] + a[r * 3 + 3] * b[6 + c]
		end
	end
	return o
end

local function over(m: V, x: number, y: number, z: number): (number, number, number)
	return m[1] * x + m[2] * y + m[3] * z, m[4] * x + m[5] * y + m[6] * z, m[7] * x + m[8] * y + m[9] * z
end

-- o punho que deixa a mão com a inclinação `tilt` (0 = a sacola pendurada reta; três números = o giro inteiro dela), depois dos giros de cima (cintura, ombro,
-- cotovelo)
local function level(tilt: number | V, ...: V): V
	local m = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }
	for _, v in { ... } do
		m = mul(m, turn(v))
	end
	local back = { m[1], m[4], m[7], m[2], m[5], m[8], m[3], m[6], m[9] } -- o inverso
	local r = mul(back, turn(if type(tilt) == "table" then tilt else { tilt, 0, 0 }))
	return { math.deg(math.atan2(-r[6], r[9])), math.deg(math.asin(math.clamp(r[3], -1, 1))), math.deg(math.atan2(-r[2], r[1])) }
end

-- 0 fora de a..b, 1 dentro, com `soft` de cada lado
local function during(u: number, a: number, b: number, soft: number): number
	local k = math.clamp(math.min((u - a) / soft, (b - u) / soft), 0, 1)
	return k * k * (3 - 2 * k)
end

-- 1 em cheio na hora `at` da volta e 0 a mais de `w` dela (o chute, a batida); o fim da volta emenda no começo
local function hit(u: number, at: number, w: number): number
	local d = math.min(1, math.abs((u - at + 0.5) % 1 - 0.5) / w)
	return 0.5 + 0.5 * math.cos(math.pi * d)
end

-- o ponto f (0 a 1) de uma fila de poses de braço
local function along(rows: { V }, f: number): V
	local k = math.clamp(f, 0, 1) * (#rows - 1)
	local i = math.min(math.floor(k), #rows - 2)
	local out = table.clone(rows[i + 1])
	for j, n in rows[i + 2] do
		out[j] += (n - out[j]) * (k - i)
	end
	return out
end

-- as pernas dobradas no lugar (agachar de leve): b graus na direita e c na esquerda; open = os pés abertos
local function legs(pose: Pose, b: number, c: number?, open: number?): number
	local l, o = c or b, open or 0
	pose.RightHip, pose.RightKnee, pose.RightAnkle = { b, 0, o }, { -2 * b, 0, 0 }, { b, 0, -o }
	pose.LeftHip, pose.LeftKnee, pose.LeftAnkle = { l, 0, -o }, { -2 * l, 0, 0 }, { l, 0, o }
	return (math.max(cos(b), cos(l)) - 1) * (L1 + L2) * cos(o)
end

-- de joelhos (k = 1) ou em pé com o joelho dobrado b graus (k = 0): quanto o quadril desce para o que estiver mais baixo, o joelho ou o pé, ficar no chão
local function kneel(pose: Pose, b: number, k: number, open: number): number
	local hip, knee, ankle = b + (18 - b) * k, -2 * b + (2 * b - 132) * k, b + (13 - b) * k
	pose.RightHip, pose.RightKnee, pose.RightAnkle = { hip, 0, open }, { knee, 0, 0 }, { ankle, 0, -open * (1 - k) }
	pose.LeftHip, pose.LeftKnee, pose.LeftAnkle = { hip, 0, -open }, { knee, 0, 0 }, { ankle, 0, open * (1 - k) }
	local at, foot = -L1 * cos(hip), hip + knee + ankle
	local heel = at - L2 * cos(hip + knee) - 0.4 * cos(foot)
	return -(L1 + L2 + 0.4) - math.min(at - 0.24, heel + 0.63 * sin(foot), heel - 0.32 * sin(foot)) * cos(open)
end

-- um braço: { ombro x, y, z, cotovelo } e, se leva alguma coisa na mão, a inclinação dela (hang)
local function arm(pose: Pose, side: string, v: V, hang: (number | V)?)
	local shoulder, elbow = { v[1], v[2], v[3] }, { v[4], 0, 0 }
	pose[side .. "Shoulder"], pose[side .. "Elbow"] = shoulder, elbow
	pose[side .. "Wrist"] = if hang then level(hang, pose.Waist or { 0, 0, 0 }, shoulder, elbow) else { 0, 0, 0 }
end

---------------------------------------------------------------------
-- o andar e a corrida
---------------------------------------------------------------------

--[[ Os números de um passo (graus e studs do boneco padrão):
	Stride = até onde a coxa vai para a frente e para trás; Knee = o joelho sempre dobrado; Lift = quanto dobra no ar; Bounce = o pulinho no meio do passo;
	Fly = o voo da corrida; Lean = o tronco (- para a frente); Head = a cabeça; Nod = ela balança; Sway = o requebro; Side = o corpo passa de um pé para o
	outro; Twist = os ombros giram; Cross = os pés no mesmo risco; Out = pés de pato; Slide = quanto pode patinar; Max = o passo mais ligeiro (voltas por s)
	R e L = os braços: { ombro x, y, z, cotovelo, vaivém, roda no ar, treme, só o cotovelo na batida }; HangR e HangL = o que vai naquela mão fica em pé (a inclinação, em graus, ou o
	giro inteiro: a prancha); GripR e GripL = o punho parado: o que vai na mão acompanha o tronco (a guitarra) ]]
local function gait(g: any): (number) -> Pose
	return function(u: number): Pose
		local c, s = math.cos(TAU * u), math.sin(TAU * u)
		local c2 = math.cos(2 * TAU * u)
		local pose: Pose = {}
		local reach = -math.huge
		for _, side in { "Right", "Left" } do
			local k = if side == "Right" then 1 else -1
			local hip = g.Stride * c * k + (g.Sit or 0)
			local knee = -(g.Knee + g.Lift * math.max(0, -s * k))
			local open = (g.Cross or 0) * -k
			pose[side .. "Hip"] = { hip, (g.Out or 0) * -k, open }
			pose[side .. "Knee"] = { knee, 0, 0 }
			pose[side .. "Ankle"] = { math.clamp(-(hip + knee) * 0.85, -34, 40), 0, -open }
			reach = math.max(reach, L1 * cos(hip) + L2 * cos(hip + knee))
		end
		local up = reach - (L1 + L2) + (g.Bounce or 0) * (0.5 - 0.5 * c2) + (g.Fly or 0) * (0.5 + 0.5 * c2)
		local sway, twist = g.Sway or 0, g.Twist or 0
		pose.Root = { 0, twist * 0.35 * c, -sway * s, (g.Side or 0) * s, up, 0 }
		pose.Waist = { (g.Lean or 0) + (g.Pump or 0) * c2, -twist * c, sway * 1.5 * s }
		pose.Neck = { (g.Head or 0) + (g.Nod or 0) * c2, twist * 0.7 * c + (g.Look or 0) * s, -sway * 0.7 * s }
		for side, k in { Right = -1, Left = 1 } do
			local a = if side == "Right" then g.R else g.L
			local hang: any = if side == "Right" then g.HangR else g.HangL
			local swing, spin, shake = a[5] or 0, a[6] or 0, a[7] or 0
			local go = swing * c * k
			if type(hang) == "table" then
				hang = { hang[1] + go * 0.3, hang[2], hang[3] }
			elseif hang then
				hang += go * 0.3
			end
			arm(pose, side, {
				a[1] + go + spin * c2 + shake * c2,
				a[2],
				a[3] + spin * math.sin(2 * TAU * u),
				a[4] + math.max(0, go) * 0.5 + shake * c2 * k + (a[8] or 0) * c2,
			}, hang)
			local grip = if side == "Right" then g.GripR else g.GripL
			if grip then
				pose[side .. "Wrist"] = grip
			end
		end
		return pose
	end
end

---------------------------------------------------------------------
-- cada um do seu jeito
---------------------------------------------------------------------

-- Scare: os braços no pulo (HangR e HangL como no passo); Idle: quanto dura, a pose na fração u e, se 16 quadros não chegam, quantos; Skirt: no pulo, a coxa
-- não passa do pano; Wave: a mão que dá tchau; Hello: o tchau só dela (w = o vaivém, de -1 a 1), quando o de todo mundo viraria o que está na mão ou
-- passaria por dentro do cabelo; Mouth: quanto a boca abre na fração u da mania (0 a 1)
type Style = {
	Walk: any, Flee: any, Scare: { R: V, L: V, HangR: (number | V)?, HangL: (number | V)? }, Idle: { any }, Wave: string, Hello: ((number) -> Pose)?, Skirt: boolean?,
	Mouth: ((number) -> number)?,
}

-- a embaixadinha do craque: quanto dura a volta (s), o peso da bola (studs/s²) e, em cada toque, a fração da volta e o meio da bola (no boneco padrão):
-- o peito do pé direito, o do esquerdo, a coxa direita e a testa
local JUGGLE = { Time = 2.2, Fall = 40, Touch = { { 0, 0.38, 1.18, -0.95 }, { 0.2, -0.38, 1.18, -0.95 }, { 0.43, 0.36, 2.42, -0.86 }, { 0.71, 0, 5.36, -1.3 }, { 1, 0.38, 1.18, -0.95 } } }

-- o braço esquerdo que segura a guitarra do roqueiro na frente da barriga ({ ombro x, y, z, cotovelo }) e o punho que atravessa o braço dela na mão
local RIFF: V, NECK: V = { 33, -6, -17.5, 82 }, { -87, 70, 97 }

-- o braço esquerdo do turista virando o mapa de cabeça para baixo na frente do peito: a mão sai da beirada de baixo, passa pela esquerda e acaba na de cima
local UPSIDE: { V } = { { 50, -48, 18, 57 }, { 26, -40, -13, 76 }, { 32, -32, -25, 85 }, { 52, -45, -28, 79 }, { 95, -65, 4, 58 } }

local STYLES: { [string]: Style } = {
	-- passinho miúdo, curvada, a cesta no braço e a colher de pau escondida nas costas; para, puxa a colher, ralha com todo mundo e depois bate com ela no bobe,
	-- toda prosa; foge de colher para o alto
	Vo = {
		Wave = "L",
		Hello = function(w: number): Pose -- com a colher em pé (o tronco dela vai uns 16 graus para a frente)
			local pose: Pose = { Neck = { 14, 0, -4 - 3 * w } }
			arm(pose, "Left", { 117, -14, -62 - 5 * w, 72 }, { 107, 9 + 15 * w, 0 }) -- por fora dos bobes
			return pose
		end,
		Skirt = true,
		Walk = { Stride = 15, Knee = 16, Lift = 22, Lean = -16, Head = 14, Sway = 5, Side = 0.07, Twist = 5, Slide = 0.75, Max = 2.5, R = { 26, 0, 14, 60, 3 }, HangR = { 0, 38, 0 }, L = { -84, -68, -38, 34, 3 }, HangL = { 111, 30, 99 } },
		Flee = { Stride = 32, Knee = 18, Lift = 46, Fly = 0.12, Lean = -12, Head = 10, Sway = 6, Side = 0.06, Twist = 8, Slide = 0.7, Max = 3.2, R = { 66, 0, 18, 18, 24 }, HangR = { 4, 38, 0 }, L = { 146, 0, -30, 26, 0, 0, 9 }, HangL = { 92, 14, 0 } },
		Scare = { R = { 84, 0, 46, 14 }, HangR = { 26, 38, 0 }, L = { 150, 0, -30, 20 }, HangL = { 100, 10, 0 } },
		Idle = { 3.4, function(u: number): Pose
			local scold, tap = during(u, 0, 0.52, 0.07), during(u, 0.56, 0.98, 0.09)
			local wag = math.sin(7 * TAU * u) * scold -- a colher vai de um lado para o outro
			local toc = tap * math.max(0, math.sin(9 * TAU * u))
			local pose: Pose = { Waist = { -12 - 6 * scold + 10 * tap, 10 * scold - 4 * tap, 0 }, Neck = { 12 + 2 * scold, 4 * scold - 6 * tap + 5 * wag, 12 * tap - 3 * wag } }
			pose.Root = { 0, 0, 0, 0, legs(pose, 9 - 5 * tap), 0 }
			arm(pose, "Right", { 26, 0, 14, 60 + 3 * wag }, { 0, 38, 0 })
			arm(pose, "Left", { 6 + 44 * scold + 102 * tap, 8 * scold + 14 * wag - 5 * tap, -12 - 15 * scold - 63 * tap, 26 + 76 * scold + 41 * tap }, { 20 + 68 * scold + 73 * tap, 8 * scold + 22 * wag - 14 * tap - 16 * toc, 5 * tap })
			return pose
		end, 48 },
		Mouth = function(u: number): number -- a bronca
			return during(u, 0.02, 0.5, 0.05) * (0.5 - 0.5 * math.cos(14 * TAU * u))
		end,
	},
	-- apressado, com o pastel do cliente perto da boca; para, olha para um lado e para o outro, morde, mastiga e o celular do braço treme: susto;
	-- dá tchau com o pastel escondido atrás, embaixo da caixa; foge segurando o capacete
	Entregador = {
		Wave = "L",
		Hello = function(w: number): Pose -- a cara de quem não fez nada
			local pose: Pose = { Neck = { 10, -6, -7 + 2 * w } }
			arm(pose, "Right", { 54, 96, -87, 23 }, { 180, 72, 178 })
			arm(pose, "Left", { 150, 0, -26 - 9 * w, 26 })
			return pose
		end,
		Walk = { Stride = 28, Knee = 8, Lift = 48, Bounce = 0.03, Lean = -7, Head = 2, Sway = 2, Twist = 7, Slide = 0.9, Max = 2.4, R = { 37, 68, 6, 52, 2 }, HangR = { 180, 84, 6 }, L = { 0, 0, -12, 36, 32 } },
		Flee = { Stride = 46, Knee = 16, Lift = 80, Fly = 0.3, Lean = -15, Head = 14, Twist = 12, Slide = 0.8, Max = 2.8, R = { 30, 0, 10, 84, 34 }, L = { 158, 0, -4, 66, 0, 0, 4 } },
		Scare = { R = { 130, 0, 34, 30 }, L = { 158, 0, -6, 66 } },
		Idle = { 3.4, function(u: number): Pose
			local spy, bite, buzz = during(u, 0, 0.3, 0.05), during(u, 0.3, 0.46, 0.05), during(u, 0.7, 0.98, 0.035)
			local chew = during(u, 0.42, 0.72, 0.05) * math.sin(TAU * (u - 0.42) / 0.075)
			local side = math.sin(TAU * u / 0.3) * spy -- um lado, o outro
			local shake = buzz * during(u, 0.7, 0.86, 0.03) * math.sin(40 * TAU * u)
			local pose: Pose = { Waist = { -5 - 5 * spy - 5 * bite + 5 * buzz, 12 * side + 6 * buzz, 0 }, Neck = { 2 - 4 * bite + 3 * chew - 12 * buzz, 30 * side - 6 * bite + 14 * buzz, 4 * chew } }
			pose.Root = { 0, 0, 0, 0, legs(pose, 3 + 9 * spy) + 0.05 * math.abs(shake), 0 }
			arm(pose, "Right", { 37 - 13 * spy + 65 * bite - 27 * buzz, 68 + 11 * bite - 17 * buzz, 6 + 8 * spy - 36 * bite + 5 * buzz, 52 - 6 * spy - 28 * buzz }, { 180, 84, 6 })
			arm(pose, "Left", { 2 + 16 * buzz, -69 * buzz, -12 - 10 * buzz, 26 + 62 * buzz + 5 * shake })
			return pose
		end, 48 },
		Mouth = function(u: number): number -- abre para morder e depois mastiga
			return math.max(during(u, 0.27, 0.42, 0.04), during(u, 0.44, 0.7, 0.03) * math.max(0, math.sin(TAU * (u - 0.44) / 0.075)))
		end,
	},
	-- passadas compridas com o café em pé; para, olha o relógio batendo o pé e dá um gole; dá tchau levantando o copo; foge abraçado na maleta
	Executivo = {
		Wave = "R",
		Hello = function(w: number): Pose
			local pose: Pose = { Neck = { 8, 0, 5 + 2 * w } }
			arm(pose, "Right", { 112, 0, 30 + 5 * w, 46 }, { 98, 0, 12 * w }) -- o tronco dele vai uns 8 graus para a frente
			return pose
		end,
		Walk = { Stride = 34, Knee = 5, Lift = 46, Bounce = 0.02, Lean = -11, Head = 8, Sway = 1.5, Twist = 8, Slide = 0.9, Max = 2.4, R = { 14, 0, -4, 74, 4 }, HangR = 90, L = { 4, 0, -8, 12, 24 }, HangL = 0 },
		Flee = { Stride = 50, Knee = 14, Lift = 86, Fly = 0.34, Lean = -16, Head = 12, Twist = 8, Slide = 0.8, Max = 2.8, R = { 20, 0, 30, 60, 40 }, L = { 36, -26, 12, 104, 3, 0, 3 }, HangL = { 4, -64, 0 } },
		Scare = { R = { 96, 0, 50, 20 }, L = { 142, 0, -20, 40 } },
		Idle = { 3.2, function(u: number): Pose
			local up, sip = during(u, 0.04, 0.5, 0.09), during(u, 0.56, 0.94, 0.1)
			local tap = math.max(0, math.sin(9 * TAU * u)) * during(u, 0.02, 0.6, 0.06)
			local pose: Pose = { Waist = { -5 + 8 * sip, 6 * up, 0 }, Neck = { 4 - 22 * up + 8 * sip, 14 * up + 12 * (1 - up) * (1 - sip) * math.sin(4 * TAU * u), 0 } }
			pose.Root = { 0, 0, 0, 0.03, legs(pose, 0), 0 }
			pose.RightAnkle = { 22 * tap, 0, 0 }
			arm(pose, "Right", { 14 + 54 * sip, 34 * sip, -4 - 3 * sip, 74 - 10 * sip }, { 90 + 35 * sip, 17 * sip, -33 * sip })
			arm(pose, "Left", { 6 + 68 * up, -36 * up, -8 + 28 * up, 12 + 21 * up }, 0)
			return pose
		end, 32 },
		Mouth = function(u: number): number -- vê a hora e a boca cai
			return during(u, 0.12, 0.5, 0.05)
		end,
	},
	-- saltitando no ritmo com a mão no fone; para e, a cada batida, a bola de chiclete cresce... até estourar na cara dela; foge de braços para trás, igual desenho
	Estudante = {
		Wave = "R",
		Hello = function(w: number): Pose -- por fora do fone, sem perder o ritmo
			local pose: Pose = { Neck = { 5, 0, -9 * w } }
			arm(pose, "Right", { 142, 0, 45 + 9 * w, 36 - 12 * w })
			pose.RightWrist = { 0, 0, 20 * w }
			return pose
		end,
		Skirt = true,
		Walk = { Stride = 27, Knee = 8, Lift = 62, Bounce = 0.2, Lean = -3, Head = 2, Nod = 7, Sway = 4, Side = 0.04, Twist = 12, Slide = 0.85, Max = 2.3, R = { 14, 0, 18, 52, 44 }, L = { 118, -7, -37, 78 }, HangL = { 180, 0, 14 } },
		Flee = { Stride = 50, Knee = 18, Lift = 92, Fly = 0.26, Lean = -38, Head = 34, Twist = 3, Slide = 0.75, Max = 3, R = { -46, 0, 16, 4, 0, 0, 3 }, L = { -46, 0, -16, 4, 0, 0, 3 } },
		Scare = { R = { 164, 0, 30, 14 }, L = { 164, 0, -30, 14 } },
		Idle = { 2.4, function(u: number): Pose
			local pop = during(u, 0.745, 0.97, 0.035) -- a quarta batida é o estouro
			local on = 1 - pop
			local s, beat = math.sin(2 * TAU * u) * on, math.abs(math.sin(2 * TAU * u))
			local hop = math.max(0, math.sin(TAU * (u - 0.745) / 0.24)) * (if u > 0.745 and u < 0.865 then 1 else 0)
			local pose: Pose = { Waist = { -4 + 12 * pop, 16 * s, 21 * s }, Neck = { 3 - 7 * beat * on + 13 * pop, -10 * s, -13 * s } }
			local bend = (15 - 11 * beat) * on + 16 * pop * (1 - hop)
			local down = legs(pose, bend - 12 * math.min(0, s), bend + 12 * math.max(0, s), 5 * pop)
			pose.Root = { 0, 0, -6 * s, 0.15 * s, down + 0.16 * hop, 0.05 * pop }
			arm(pose, "Right", { 118 - 28 * pop, 7 * on, 37 + 31 * pop + 5 * beat * on, 78 - 50 * pop }, if pop > 0.5 then nil else { 180, 0, -14 })
			arm(pose, "Left", { 118 - 28 * pop, -7 * on, -37 - 31 * pop - 5 * beat * on, 78 - 50 * pop }, if pop > 0.5 then nil else { 180, 0, 14 })
			return pose
		end, 48 },
		Mouth = function(u: number): number -- um sopro por batida, e pá
			return if u < 0.03 or u > 0.75 then 0 else math.min(3, math.floor(u * 4 + 0.88)) / 3
		end,
	},
	-- conduz a bola; para e faz embaixadinha de verdade (pé direito, pé esquerdo, coxa e cabeça); foge com a bola debaixo do braço
	Craque = {
		Wave = "R",
		Walk = { Stride = 27, Knee = 12, Lift = 46, Bounce = 0.05, Lean = -8, Head = -9, Sway = 3, Side = 0.04, Twist = 11, Slide = 0.9, Max = 2.4, R = { 2, 0, 20, 34, 26 }, L = { 2, 0, -20, 34, 26 } },
		Flee = { Stride = 52, Knee = 16, Lift = 92, Fly = 0.34, Lean = -17, Head = 14, Twist = 14, Slide = 0.8, Max = 2.8, R = { 10, 0, 14, 82, 58 }, L = { 6, -34, -4, 74, 0 } },
		Scare = { R = { 160, 0, 36, 16 }, L = { 20, -30, -8, 74 } },
		Idle = { JUGGLE.Time, function(u: number): Pose
			local r, l, k, h = hit(u, JUGGLE.Touch[1][1], 0.12), hit(u, JUGGLE.Touch[2][1], 0.12), hit(u, JUGGLE.Touch[3][1], 0.13), hit(u, JUGGLE.Touch[4][1], 0.085)
			local back, up = during(u, 0.27, 0.7, 0.1) + 0.6 * during(u, 0.76, 0.98, 0.07), during(u, 0.3, 0.985, 0.13) -- tira a cara da frente dela
			local pose: Pose = { Waist = { -6 + 5 * (r + l) + 17 * back - 12 * h, 8 * (l - r) - 10 * k, 5 * (r - l) + 6 * k }, Neck = { -16 + 36 * up - 10 * h, 0, 0 } }
			local down = legs(pose, 7 - 5 * h)
			pose.Root = { 0, 0, 0, 0.05 * (l - r - k), down + 0.1 * h, 0.04 * k }
			pose.RightHip, pose.RightKnee, pose.RightAnkle = { 7 + 38 * r + 73 * k, 0, 3 * k }, { -14 - 22 * r - 76 * k, 0, 0 }, { 7 + 4 * r + 8 * k, 0, 0 }
			pose.LeftHip, pose.LeftKnee, pose.LeftAnkle = { 7 + 38 * l, 0, 0 }, { -14 - 22 * l, 0, 0 }, { 7 + 4 * l, 0, 0 }
			arm(pose, "Right", { 6 - 20 * r + 14 * l + 8 * k - 34 * h, 0, 34 + 10 * (r + l) + 22 * k + 8 * h, 38 - 10 * h })
			arm(pose, "Left", { 6 - 20 * l + 14 * r + 14 * k - 34 * h, 0, -34 - 10 * (r + l) - 16 * k - 8 * h, 38 - 10 * h })
			return pose
		end, 48 },
		Mouth = function(u: number): number -- quando ela sobe para a cabeça: ooolha!
			return during(u, 0.5, 0.9, 0.08)
		end,
	},
	-- gingado mole, o peito para trás, a prancha debaixo do braço; para, finca a prancha do lado, faz o sinal de boa onda e joga o cabelo; foge com ela sacudindo
	Surfista = {
		Wave = "L",
		Hello = function(w: number): Pose -- a boa onda no alto, de costas da mão para quem olha
			local pose: Pose = { Neck = { 6, 0, -5 - 3 * w } }
			arm(pose, "Left", { 146, 0, -34 - 5 * w, 22 })
			pose.LeftWrist = { 0, -84 + 36 * w, 0 }
			return pose
		end,
		Walk = { Stride = 25, Knee = 8, Lift = 36, Bounce = 0.02, Lean = 6, Head = -3, Nod = 4, Sway = 5, Side = 0.07, Twist = 9, Out = 8, Slide = 0.9, Max = 2.2, R = { 2, 0, 13, 12, 2 }, HangR = { 14, 1, -3 }, L = { 0, 0, -12, 18, 24 } },
		Flee = { Stride = 46, Knee = 16, Lift = 78, Fly = 0.28, Lean = -8, Head = 8, Twist = 7, Slide = 0.8, Max = 2.8, R = { 6, 0, 13, 14, 16, 0, 2 }, HangR = { 21, 1, -5 }, L = { 100, 0, -40, 50, 40 } },
		Scare = { R = { 6, 0, 16, 16 }, HangR = { 33, 2, -1 }, L = { 164, 0, -34, 12 } },
		Idle = { 3.2, function(u: number): Pose
			local flip = during(u, 0.56, 0.96, 0.12)
			local w = math.sin(9 * TAU * u) * (1 - flip)
			local pose: Pose = { Waist = { 4, 0, 0 }, Neck = { 5 * math.cos(4 * TAU * u) * (1 - flip) + 14 * flip, 12 - 22 * flip, 8 - 14 * flip } }
			local down = legs(pose, 5, 15, 4)
			pose.Root = { 0, 0, 0, 0.05, down, 0 }
			arm(pose, "Right", { 47, -59, 42.5, 50 }, { 90.5, 6, 75 }) -- a prancha em pé no chão, de frente (a conta: o meio dela a 1,4 do lado e 0,42 na frente)
			arm(pose, "Left", { 54 + 92 * flip, 0, -40 + 26 * flip, 92 - 4 * flip })
			pose.LeftWrist = { 0, -84 * (1 - flip) + 24 * w, 12 * w } -- as costas da mão para quem olha
			return pose
		end, 32 },
	},
	-- barriga para a frente segurando o isopor; para, grita o pregão para um lado e para o outro com a mão na boca e ajeita o peso num pulinho; foge abraçado nele
	Vendedor = {
		Wave = "R",
		Walk = { Stride = 23, Knee = 10, Lift = 34, Lean = 6, Head = -2, Sway = 4, Side = 0.08, Twist = 4, Out = 10, Slide = 0.9, Max = 2.3, R = { 42, 0, 6, 34, 3 }, L = { 42, 0, -6, 34, 3 } },
		Flee = { Stride = 42, Knee = 18, Lift = 66, Fly = 0.24, Lean = 3, Head = 4, Sway = 4, Twist = 4, Slide = 0.75, Max = 3, R = { 60, 6, -4, 26, 0, 0, 5 }, L = { 60, -6, 4, 26, 0, 0, 5 } },
		Scare = { R = { 70, 0, 6, 20 }, L = { 70, 0, -6, 20 } },
		Idle = { 3, function(u: number): Pose
			local one, two, hop = during(u, 0.02, 0.36, 0.08), during(u, 0.36, 0.72, 0.08), during(u, 0.8, 0.98, 0.08)
			local shout, side = math.max(one, two), one - two
			local call = shout * (0.5 - 0.5 * math.cos(6 * TAU * u)) -- o peito enche a cada palavra
			local dip = during(u, 0.72, 0.88, 0.07) -- dobra o joelho, sobe com o isopor e assenta
			local pose: Pose = { Waist = { 6 + 4 * call - 8 * dip + 5 * hop, 15 * side, 0 }, Neck = { 3 + 9 * call - 6 * dip, 16 * side, 4 * side } }
			pose.Root = { 0, 0, 0, 0, legs(pose, 5 + 17 * dip * (1 - hop), nil, 4), 0 }
			arm(pose, "Right", { 42 + 26 * shout + 8 * dip, 0, 6 - 20 * shout, 34 + 88 * shout + 6 * call })
			arm(pose, "Left", { 42 + 8 * dip, 0, -6, 34 })
			return pose
		end, 30 },
		Mouth = function(u: number): number -- o pregão: a boca abre quando o peito enche
			return math.max(during(u, 0.02, 0.36, 0.06), during(u, 0.36, 0.72, 0.06)) * (0.5 - 0.5 * math.cos(6 * TAU * u))
		end,
	},
	-- pé de pato, olhando para todo lado, o mapa aberto numa mão e a outra na cabeça do pato da boia; para, lê o mapa, vira ele de cabeça para baixo, entorta a
	-- cabeça junto, coça o queixo e... ué?; foge segurando o chapéu, com o mapa batendo no vento
	Turista = {
		Wave = "R",
		Hello = function(w: number): Pose -- por fora da aba do chapéu
			local pose: Pose = { Neck = { 4, -4, -6 - 2 * w } }
			arm(pose, "Right", { 84, 0, 60 + 6 * w, 50 - 12 * w })
			return pose
		end,
		Walk = { Stride = 23, Knee = 8, Lift = 34, Lean = 4, Head = 2, Look = 22, Sway = 7, Side = 0.09, Twist = 5, Out = 14, Slide = 0.9, Max = 2.3, R = { 9, 37, 36, 103 }, L = { 4.5, 1.6, -25, 88, 2 }, HangL = { 96, 3, -17 } },
		Flee = { Stride = 42, Knee = 16, Lift = 70, Fly = 0.24, Lean = -6, Head = 8, Sway = 5, Twist = 8, Out = 10, Slide = 0.8, Max = 2.9, R = { 98, 47, 56, 42, 0, 0, 2 }, L = { -10, 0, -44, 30, 26, 0, 8 } },
		Scare = { R = { 150, 0, 58, 16 }, L = { 150, 0, -58, 16 }, HangL = { 90, 0, -10 } },
		Idle = { 3.6, function(u: number): Pose
			local read, flip = during(u, 0, 0.98, 0.09), during(u, 0.2, 0.88, 0.11)
			local tilt, lost, think = during(u, 0.24, 0.62, 0.09), during(u, 0.5, 0.8, 0.05), during(u, 0.27, 0.88, 0.08)
			local point = read * (1 - think)
			local pose: Pose = { Waist = { 4 - 5 * read + 1 * lost, 7 * read, -3 * tilt }, Neck = { 2 - 3 * read + 9 * lost, 5 * read + 25 * lost * math.sin(TAU * (u - 0.5) / 0.3), -25 * tilt } }
			pose.Root = { 0, 0, 0, 0.04 * tilt, legs(pose, 4 + 3 * tilt, nil, 6), 0 }
			local tapping = point * math.max(0, math.sin(11 * TAU * u))
			arm(pose, "Right", { 9 + 45 * point + 71 * think, 37 + 16 * point + 12 * think, 36 - 41 * point - 51 * think, 103 - 37 * point - 31 * think - 6 * tapping })
			local at = along(UPSIDE, flip)
			local rest = 1 - read
			arm(pose, "Left", { 4.5 * rest + at[1] * read, 1.6 * rest + at[2] * read, -25 * rest + at[3] * read, 88 * rest + at[4] * read }, { 96 - 6 * read, 3 * rest - 180 * flip, -17 * rest })
			return pose
		end, 54 },
		Mouth = function(u: number): number -- ué?
			return math.max(0.34 * during(u, 0.26, 0.5, 0.04), during(u, 0.5, 0.82, 0.04))
		end,
	},
	-- marrento, anda tocando e batendo cabeça; para, cai de joelhos no solo, joga a mão para o céu e levanta num pulo; dá tchau socando o ar; foge com a
	-- guitarra pelo braço
	Roqueiro = {
		Wave = "R",
		Hello = function(w: number): Pose -- o punho no alto, na batida
			local pose: Pose = { Neck = { 2 - 14 * w, 0, 3 } }
			arm(pose, "Right", { 146 + 8 * w, 0, 24, 44 - 34 * w })
			return pose
		end,
		Walk = { Stride = 30, Knee = 8, Lift = 44, Bounce = 0.05, Lean = 5, Head = -4, Nod = 11, Sway = 5, Side = 0.05, Twist = 7, Out = 6, Slide = 0.9, Max = 2.3, R = { 4, 45, 24, 63, 0, 0, 0, 15 }, L = RIFF, GripL = NECK },
		Flee = { Stride = 48, Knee = 16, Lift = 84, Fly = 0.3, Lean = -14, Head = 12, Twist = 6, Slide = 0.8, Max = 2.8, R = { 150, 0, 30, 34, 0, 0, 12 }, L = { -8, 0, -26, 16, 6 }, HangL = { 6, 0, -25 } },
		Scare = { R = { 156, 0, 34, 16 }, L = { 124, 0, -48, 20 }, HangL = { 90, 0, 0 } },
		Idle = { 2.8, function(u: number): Pose
			local solo, sky = during(u, 0.2, 0.82, 0.1), during(u, 0.62, 0.86, 0.07)
			local bang, pick = math.cos(8 * TAU * u) * (1 - solo), math.sin(16 * TAU * u)
			local hop, strum = during(u, 0.78, 0.92, 0.06), 1.4 * bang -- a mão desce e sobe rente às cordas
			local pose: Pose = { Waist = { 3 - 9 * bang + 25 * solo, 6 * solo * math.sin(3 * TAU * u), 0 }, Neck = { -3 - 17 * bang - 4 * solo, 0, 7 * solo * math.sin(6 * TAU * u) } }
			pose.Root = { 0, 0, 0, 0, kneel(pose, 13 + 4 * bang, solo, 10) + 0.14 * hop, -0.3 * solo * (u - 0.3) }
			local rest = 1 - sky
			arm(pose, "Right", {
				(4 + 45 * solo + 5 * strum) * rest + 160 * sky,
				(45 + 3 * solo + 6 * strum) * rest,
				(24 - 37 * solo - 3 * strum) * rest + 20 * sky,
				(63 - 31 * solo - 12 * strum + 8 * pick * solo) * rest + 14 * sky,
			})
			arm(pose, "Left", { RIFF[1] + 31 * solo, RIFF[2] - 28 * solo, RIFF[3] + 4 * solo, RIFF[4] - 34 * solo + 2 * pick * solo })
			pose.LeftWrist = NECK
			return pose
		end, 60 },
		Mouth = function(u: number): number -- a nota comprida
			return during(u, 0.26, 0.84, 0.05) * (0.84 + 0.16 * math.sin(14 * TAU * u))
		end,
	},
	-- anda dançando com a caixa de tubo no ombro; para e mixa: a mão no fone e depois o disco no ar; foge sem largar a caixa
	DJ = {
		Wave = "L",
		Hello = function(w: number): Pose -- "joga a mão para cima", no ritmo, por fora das tranças
			local pose: Pose = { Neck = { 6 + 6 * w, 8, -4 } }
			arm(pose, "Left", { 100, -20, -82, 30 + 20 * w })
			pose.LeftWrist = { 14 * w, 0, 0 }
			return pose
		end,
		Walk = { Stride = 26, Knee = 12, Lift = 48, Bounce = 0.09, Lean = -2, Head = 0, Nod = 9, Sway = 7, Side = 0.08, Twist = 8, Slide = 0.9, Max = 2.2, R = { 88, -13, 60, 72, 2 }, L = { 10, 0, -14, 50, 28 } },
		Flee = { Stride = 44, Knee = 16, Lift = 78, Fly = 0.26, Lean = -10, Head = 8, Twist = 8, Slide = 0.8, Max = 2.9, R = { 88, -13, 60, 72, 0, 0, 3 }, L = { 14, 0, -20, 76, 50 } },
		Scare = { R = { 88, -13, 60, 72 }, L = { 166, 0, -36, 10 } },
		Idle = { 4, function(u: number): Pose
			local s, beat, scratch = math.sin(4 * TAU * u), math.cos(8 * TAU * u), math.sin(8 * TAU * u)
			local ear, mix = during(u, 0.02, 0.5, 0.06), during(u, 0.52, 0.98, 0.06)
			local rest = 1 - ear - mix
			local pose: Pose = { Waist = { -3 + 4 * beat, 6 * s - 8 * mix, 9 * s }, Neck = { 2 + 10 * beat - 6 * mix, 12 * ear + 8 * mix, -6 * s + 8 * ear } }
			local down = legs(pose, 10 + 8 * beat, nil, 5)
			pose.Root = { 0, 0, -6 * s, 0.1 * s, down, 0 }
			arm(pose, "Right", { 88, -13, 60, 72 })
			arm(pose, "Left", { 10 * rest + 64 * ear + 58 * mix, (-22 + 24 * scratch) * mix, -14 * rest - 58 * ear - 8 * mix, 50 * rest + (128 + 6 * beat) * ear + 46 * mix })
			return pose
		end, 48 },
		Mouth = function(u: number): number -- canta junto enquanto ouve
			return during(u, 0.04, 0.5, 0.05) * math.max(0, math.cos(8 * TAU * u))
		end,
	},
	-- desfila de salto, um pé na frente do outro; para e se abana; foge de passo miúdo com a bolsa no alto
	Madame = {
		Wave = "R",
		Skirt = true,
		Walk = { Stride = 18, Knee = 4, Lift = 30, Lean = 3, Head = 5, Sway = 8, Side = 0.05, Twist = 9, Cross = 6, Slide = 0.9, Max = 2.9, R = { 14, 0, 26, 62, 10 }, L = { 26, 0, -10, 62, 4 }, HangL = 0 },
		Flee = { Stride = 21, Knee = 14, Lift = 60, Fly = 0.1, Lean = -8, Head = 12, Sway = 6, Twist = 8, Cross = 4, Slide = 0.65, Max = 3.8, R = { 150, 0, 34, 24, 0, 0, 12 }, L = { 70, 0, -16, 70, 0, 0, 5 }, HangL = 0 },
		Scare = { R = { 96, 40, 0, 104 }, L = { 60, 0, -20, 70 }, HangL = 24 },
		Idle = { 3.4, function(u: number): Pose
			local pet = during(u, 0.4, 0.97, 0.1) -- a bolsa sobe para o peito, virada para a frente, e a outra mão faz carinho na cabeça do caramelo
			local bark = pet * math.max(0, math.sin(9 * TAU * u)) -- ele late: a bolsa pula
			local pat = pet * math.max(0, math.sin(5 * TAU * u))
			local fan = 1 - pet
			local pose: Pose = { Waist = { 4 * fan, 4 - 8 * pet, -5 * fan }, Neck = { 9 - 23 * pet, 12 * fan * math.sin(2 * TAU * u) + 10 * pet, 6 + 5 * pet } }
			pose.Root = { 0, 0, 5 * fan, 0.1 * fan, legs(pose, 1, 12), 0 }
			arm(pose, "Right", { 50 + 37 * pet - 9 * pat, 16 + 13 * pet, -4 - 41 * pet, 116 - 86 * pet })
			pose.RightWrist = { 0, 34 * fan * math.sin(8 * TAU * u), 0 }
			arm(pose, "Left", { 26 + 34 * pet + 4 * bark, -21 * pet, -10 + 23 * pet, 62 + 24 * pet }, { 7 * bark, -60 * pet, 0 })
			return pose
		end, 40 },
		Mouth = function(u: number): number -- a conversa de bebê com o caramelo
			return during(u, 0.44, 0.94, 0.06) * math.max(0, math.sin(10 * TAU * u))
		end,
	},
	-- calmo, o vaso numa mão e o regador na outra; para, rega o canteiro e conversa com a planta; dá tchau balançando o regador; foge abraçado na planta
	Jardineiro = {
		Wave = "R",
		Hello = function(w: number): Pose
			local pose: Pose = { Neck = { 6, 0, 5 + 2 * w } }
			arm(pose, "Right", { 104, 0, 52 + 7 * w, 24 }, { 5, 0, 16 * w })
			return pose
		end,
		Walk = { Stride = 23, Knee = 9, Lift = 34, Lean = -4, Head = 4, Sway = 4, Side = 0.07, Twist = 5, Out = 7, Slide = 0.9, Max = 2.2, R = { 2, 0, 10, 8, 12 }, HangR = 0, L = { 8, 0, -2, 62, 1 }, HangL = 80 },
		Flee = { Stride = 42, Knee = 18, Lift = 70, Fly = 0.22, Lean = -10, Head = 10, Sway = 4, Twist = 6, Slide = 0.8, Max = 2.9, R = { 70, 0, 50, 24, 30 }, HangR = 20, L = { 10, 0, -3, 64, 0, 0, 3 }, HangL = 80 },
		Scare = { R = { 120, 0, 46, 14 }, L = { 8, 0, -2, 62 } },
		Idle = { 3.6, function(u: number): Pose
			local pour, talk = during(u, 0.03, 0.54, 0.09), during(u, 0.58, 0.97, 0.08)
			local yes = talk * math.sin(7 * TAU * u) -- balança a cabeça para a planta
			local pose: Pose = { Waist = { -3 - 9 * pour, -12 * pour + 8 * talk, -3 * talk }, Neck = { 2 - 14 * pour - 10 * talk + 7 * yes, -10 * pour + 26 * talk, 6 * talk } }
			pose.Root = { 0, 0, 0, 0, legs(pose, 4 + 5 * pour), 0 }
			arm(pose, "Right", { 4 + 46 * pour, 0, 10, 8 + 24 * pour }, -42 * pour + 5 * pour * math.sin(5 * TAU * u))
			arm(pose, "Left", { 8, 0, -2, 62 }, 80)
			return pose
		end, 36 },
		Mouth = function(u: number): number -- a conversa com a planta
			return during(u, 0.6, 0.95, 0.05) * math.max(0, math.sin(14 * TAU * u))
		end,
	},
}
PedClips.Styles = STYLES

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local KINDS = { Walk = "Anda", Idle = "Mania", Scare = "Susto", Flee = "Fuga" }

function PedClips.Name(id: string, kind: string): string
	if kind == "Wave" then
		local style = STYLES[id]
		return if style and style.Hello then "Ped" .. id .. "Aceno" else "PedAceno" .. (if style then style.Wave else "R")
	end
	return "Ped" .. id .. KINDS[kind]
end

-- os quadros só são feitos na primeira vez que alguém toca o clipe (BodyClips.Tracks), como os das armas: quem nunca passa por uma zona não paga por ela.
-- Sem o Cook do ClipRig.Lazy: ninguém põe o povo da rua na fila do ClipCook, e a pessoa ficaria muda
local function bake(length: number, count: number, priority: number, fade: V, looped: boolean, fn: (number) -> Pose): any
	return {
		Length = length,
		Looped = looped,
		Priority = priority,
		In = fade[1],
		Out = fade[2],
		Make = function(): any
			local keys = {}
			for k = 0, count do
				local u = k / count
				table.insert(keys, { T = length * u, Ease = "Spline", Pose = fn(if looped and k == count then 0 else u) })
			end
			return keys
		end,
	}
end

-- o pulo do susto: encolhe, voa de braços e pernas abertos e cai correndo
local function scare(style: Style): (number) -> Pose
	return function(u: number): Pose
		local up = math.sin(math.pi * math.clamp((u - 0.08) / 0.8, 0, 1))
		local pose: Pose = { Waist = { 9 * up, 0, 0 }, Neck = { 16 * up, 0, 0 } }
		local down = legs(pose, 12 * (1 - up))
		local a, b, c, d = 26, 46, 22, 34
		if style.Skirt then
			a, b, c, d = 5, 26, 9, 20
		end
		pose.RightHip, pose.RightKnee = { 12 + a * up, 0, 12 * up }, { -24 - b * up, 0, 0 }
		pose.LeftHip, pose.LeftKnee = { 12 - c * up, 0, -14 * up }, { -24 - d * up, 0, 0 }
		pose.Root = { 0, 0, 0, 0, down + 0.95 * up, 0 }
		arm(pose, "Right", style.Scare.R, style.Scare.HangR)
		arm(pose, "Left", style.Scare.L, style.Scare.HangL)
		return pose
	end
end

-- o tchau: a mão vai e volta três vezes
local function hello(fn: (number) -> Pose): any
	return bake(1.4, 12, WAVE, { 0.16, 0.25 }, false, function(u: number): Pose
		return fn(math.sin(3 * TAU * u))
	end)
end

function PedClips.Register(clips: { [string]: any }, look: any)
	for _, person in look.People do
		local id, style = person.Id, STYLES[person.Id]
		if style then
			clips[PedClips.Name(id, "Walk")] = bake(1, 8, IDLE, { 0.2, 0.2 }, true, gait(style.Walk))
			clips[PedClips.Name(id, "Flee")] = bake(1, 8, FLEE, { 0.12, 0.3 }, true, gait(style.Flee))
			clips[PedClips.Name(id, "Idle")] = bake(style.Idle[1], style.Idle[3] or 16, IDLE, { 0.22, 0.2 }, true, style.Idle[2])
			clips[PedClips.Name(id, "Scare")] = bake(0.5, 6, SCARE, { 0.05, 0.14 }, false, scare(style))
			if style.Hello then
				clips[PedClips.Name(id, "Wave")] = hello(style.Hello)
			end
		end
	end
	for side, name in { Right = "PedAcenoR", Left = "PedAcenoL" } do
		local k = if side == "Right" then 1 else -1
		clips[name] = hello(function(w: number): Pose
			return { [side .. "Shoulder"] = { 148, 0, (22 + 8 * w) * k }, [side .. "Elbow"] = { 26, 0, 0 }, [side .. "Wrist"] = { 0, 0, 22 * w * k }, Neck = { 8, 0, 5 * k } }
		end)
	end
end

-- quantas voltas por segundo o clipe dá para o pé acompanhar o chão
function PedClips.Rate(person: any, kind: string, speed: number): number
	local style = STYLES[person.Id]
	local g = if style and (kind == "Walk" or kind == "Flee") then (style :: any)[kind] else nil
	if not g then
		return 1
	end
	local tall = if person.Scale then person.Scale[1] else 1
	return math.clamp(speed * g.Slide / (4 * (L1 + L2) * sin(g.Stride) * tall), 0.5, g.Max)
end

-- em quatro passos, para a tela só mexer na boca quando muda; quem não fala sozinho fica sempre em 0
function PedClips.Mouth(id: string, u: number): number
	local style = STYLES[id]
	local mouth = style and style.Mouth
	return if mouth then math.floor(math.clamp(mouth(u), 0, 1) * 3 + 0.5) / 3 else 0
end

---------------------------------------------------------------------
-- a bola do craque
---------------------------------------------------------------------

function PedClips.Ball(kind: string, u: number): (number, number, number, number)
	if kind == "Walk" then -- um toque a cada passo: vai para a frente e ele alcança
		local v = (2 * u) % 1
		return 0.24 * math.cos(TAU * u), 0.42, -0.95 - 0.5 * math.sin(math.pi * v), -TAU * 2 * u
	elseif kind == "Idle" then -- de um toque ao outro, caindo com o mesmo peso
		for i = #JUGGLE.Touch - 1, 1, -1 do
			local a, b = JUGGLE.Touch[i], JUGGLE.Touch[i + 1]
			if u >= a[1] then
				local v, t = (u - a[1]) / (b[1] - a[1]), (b[1] - a[1]) * JUGGLE.Time
				return a[2] + (b[2] - a[2]) * v, a[3] + (b[3] - a[3]) * v + 0.5 * JUGGLE.Fall * t * t * v * (1 - v), a[4] + (b[4] - a[4]) * v, TAU * 3 * u
			end
		end
	end
	-- debaixo do braço, presa no tronco: vai para onde ele vai no pulo e na corrida
	local pose = if kind == "Scare" then scare(STYLES.Craque)(u) else gait(STYLES.Craque.Flee)(u)
	local x, y, z = over(turn(pose.Waist), -1.14, 0.1, -0.16)
	x, y, z = over(turn(pose.Root), x, y + 0.25, z)
	return x + pose.Root[4], y + 1.95 + pose.Root[5], z + pose.Root[6], 0
end

return PedClips
