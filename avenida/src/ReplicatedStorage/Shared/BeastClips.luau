--!strict
--[[
	BeastClips (ModuleScript em ReplicatedStorage > Shared): o jeito da onça da tropa (Config.BeastLook) se mexer, nos mesmos tipos de clipe dos policiais
	(PoliceClips): o GuardLife a toca como toca qualquer um deles. Lógica pura, testada no Lune. As patas têm lugar certo no chão e as pernas dobram para chegar
	nele (BeastRig.Solve): parada ela não patina, e correndo a pata fica onde pisou.
	  Idle    respira, olha para os dois lados, risca o chão com a pata e dá um bocejo de olho fechado       Walk   o trote       Run   o galope: a espinha encolhe e estica
	  Alert   viu o ladrão: abaixa e solta o rugido       SwingA, SwingB   a patada de cada lado (correndo, é a bocada)       Ready   abaixa e rebola antes do bote
	  Fly     o bote, esticada       Down   errou: de barriga e queixo no chão, escorregando       Brace   fecha a rua, de um lado para o outro
	  Hit     a pancada       Fall   cai sentada, tonta       Up   levanta e se sacode       Tired, Pant   deita e cochila (perdeu o ladrão na fumaça)       Gloat   senta e ruge
	  BeastClips.Register(clips, look, pause?), Name(id, kind), Rate(person, kind, speed), Eyes(id, kind, u): como no PoliceClips
	  BeastClips.Gaits = o trote e o galope (os testes leem)
]]

local BeastRig = require(script.Parent.BeastRig)
local ClipRig = require(script.Parent.ClipRig)

local sin, cos, smooth, during, track = ClipRig.sin, ClipRig.cos, ClipRig.smooth, ClipRig.during, ClipRig.track

local BeastClips = {}

type V = { number }
type Beast = BeastRig.Beast
type Fn = (b: Beast, u: number) -> ()

local FALL = ClipRig.FallTime
local SPIN = 1.1 -- uma volta da cabeça tonta (s)

---------------------------------------------------------------------
-- as contas de uma pose
---------------------------------------------------------------------

local PARTS = { "Spine", "Nape", "Jaw", "TailA", "TailB" }

-- o corpo: quanto sobe e anda (studs) e como inclina (graus: + = o focinho para cima; para a esquerda; o lado direito para cima)
local function body(b: Beast, y: number, z: number, pitch: number, yaw: number?, roll: number?, x: number?)
	b.pose.RootJoint = { pitch, yaw or 0, roll or 0, x or 0, y, z }
end

local function put(b: Beast, joint: string, x: number, y: number?, z: number?)
	b.pose[joint] = { x, y or 0, z or 0 }
end

local function add(b: Beast, joint: string, x: number, y: number?, z: number?)
	local v = b.pose[joint]
	v[1] += x
	v[2] += y or 0
	v[3] += z or 0
end

local function mix(a: V, c: V, k: number): V
	local out = {}
	for i = 1, math.max(#a, #c) do
		out[i] = (a[i] or 0) + ((c[i] or 0) - (a[i] or 0)) * k
	end
	return out
end

-- entre a pose de agora e a de `to`, na parte k: as juntas e as patas
local function toward(b: Beast, to: (b: Beast) -> (), k: number)
	local pose, feet = b.pose, b.feet
	b.pose, b.feet = table.clone(pose), table.clone(feet)
	to(b)
	for joint, v in b.pose do
		b.pose[joint] = mix(pose[joint] or {}, v, k)
	end
	for key, v in b.feet do
		b.feet[key] = mix(feet[key], v, k)
	end
end

local function paws(b: Beast, front: V, hind: V)
	b.feet.FR, b.feet.FL, b.feet.HR, b.feet.HL = front, table.clone(front), hind, table.clone(hind)
end

-- de um ponto ao outro da pata, macio: { { quando, { x, y, z, calcanhar } } }
local function way(u: number, points: { any }): V
	local last = points[1]
	for _, p in points do
		if u <= p[1] then
			return mix(last[2], p[2], smooth((u - last[1]) / math.max(1e-6, p[1] - last[1])))
		end
		last = p
	end
	return last[2]
end

---------------------------------------------------------------------
-- o trote e o galope
---------------------------------------------------------------------

-- At = quando cada pata pisa; Duty = a parte do ciclo no chão; Step = quanto o chão anda debaixo dela; From = de onde ela começa (a da frente, a de trás); Lift = quanto
-- sobe na volta; Toe e Curl = o calcanhar ao sair do chão e no meio do ar (graus)
local GAITS: { [string]: any } = {
	Walk = { Duty = 0.5, Step = 2.6, Loops = 1, At = { FR = 0, HL = 0.03, FL = 0.5, HR = 0.53 }, From = { -1.25, -1.35 }, Lift = { 0.55, 0.45 }, Toe = { 34, 30 }, Curl = { 62, 48 } },
	Run = { Duty = 0.27, Step = 3.5, Loops = 1, At = { HL = 0, HR = 0.09, FR = 0.47, FL = 0.57 }, From = { -1.75, -2.2 }, Lift = { 0.95, 0.75 }, Toe = { 52, 46 }, Curl = { 96, 84 } },
}
BeastClips.Gaits = GAITS

local function stride(g: any, key: string, u: number): V
	local n = if string.sub(key, 1, 1) == "F" then 1 else 2
	local from, step = g.From[n], g.Step
	local p = (u - g.At[key]) % 1
	if p < g.Duty then
		local k = p / g.Duty
		return { 0, 0, from + step * k, g.Toe[n] * smooth((k - 0.5) / 0.5) }
	end
	local k = (p - g.Duty) / (1 - g.Duty)
	local k2, k3 = k * k, k * k * k
	local push = 0.3 * step / g.Duty * (1 - g.Duty) -- sai e chega acompanhando o chão
	local z = from + step - step * (3 * k2 - 2 * k3) + push * (k3 - 2 * k2 + k) + push * (k3 - k2)
	return { 0, g.Lift[n] * math.sin(math.pi * k ^ 0.85), z, track(k, { { 0, g.Toe[n] }, { 0.36, g.Curl[n] }, { 0.86, -10 }, { 1, 0 } }) }
end

local function trot(b: Beast, u: number)
	for key in b.feet do
		b.feet[key] = stride(GAITS.Walk, key, u)
	end
	body(b, -0.3 + 0.07 * cos(720 * (u - 0.44)), 0, 1.2 * sin(720 * u), 2.5 * sin(360 * u), 2 * cos(360 * u))
	put(b, "Spine", 2, -6 * sin(360 * u), -2 * cos(360 * u))
	put(b, "Nape", 2 + 2.5 * cos(720 * (u - 0.3)), 2.5 * sin(360 * u + 180), -1.5 * cos(360 * u))
	put(b, "Jaw", -7 - 3 * cos(720 * u))
	put(b, "TailA", -8 + 4 * sin(720 * u), 16 * sin(360 * u - 40))
	put(b, "TailB", -6, 26 * sin(360 * u - 100))
end

local function gallop(b: Beast, u: number)
	for key in b.feet do
		b.feet[key] = stride(GAITS.Run, key, u)
	end
	local pitch = 7.5 * sin(360 * (u - 0.05)) - 1.5
	local curl = cos(360 * (u - 0.94)) -- 1 = encolhida, as quatro patas embaixo da barriga; -1 = esticada
	body(b, -0.54 + 0.14 * cos(720 * (u - 0.41)), -0.12 * curl, pitch, 0, 2 * sin(360 * u))
	put(b, "Spine", 9 + 17 * curl, 0, -2 * sin(360 * u))
	put(b, "Nape", 2 - 0.75 * pitch + 3 * cos(720 * (u - 0.35)), 0, -1.5 * sin(360 * u))
	put(b, "Jaw", -17 - 7 * cos(360 * (u - 0.4)))
	put(b, "TailA", -20 - 15 * sin(360 * (u - 0.3)), 5 * sin(360 * u))
	put(b, "TailB", -14 - 22 * sin(360 * (u - 0.48)), 9 * sin(360 * u - 60))
end

---------------------------------------------------------------------
-- parada
---------------------------------------------------------------------

local function idle(b: Beast, u: number)
	local breath = sin(360 * 3 * u)
	local yawn, dig = during(u, 0.66, 0.92, 0.07), during(u, 0.44, 0.64, 0.04)
	local turned = track(u, { { 0, 0 }, { 0.07, 26 }, { 0.17, 26 }, { 0.25, -28 }, { 0.36, -28 }, { 0.44, 0 }, { 1, 0 } })
	body(b, -0.05 + 0.03 * breath - 0.1 * dig, 0, 0.6 * breath - 3 * dig + 2.5 * yawn, 0.12 * turned, 2 * dig)
	put(b, "Spine", -0.8 * breath, -0.15 * turned)
	put(b, "Nape", 1.5 * breath - 12 * dig + 17 * yawn, turned, 4 * during(u, 0.05, 0.38, 0.05) * (if turned > 0 then 1 else -1) * math.abs(turned) / 28)
	put(b, "Jaw", -3 - 1.5 * breath - 40 * yawn)
	put(b, "TailA", -4 + 5 * sin(360 * 2 * u + 60), 20 * sin(360 * 2 * u))
	put(b, "TailB", -10 + 8 * sin(360 * 2 * u), 32 * sin(360 * 2 * u - 80))
	if dig > 0 then -- risca o chão duas vezes
		local k = (u - 0.44) / 0.2 * 2 % 1
		b.feet.FR = { 0, 0.42 * math.max(0, sin(360 * k)) * dig, (-0.75 + 1.1 * smooth(k * 2 - 1) - 1.1 * smooth(k * 2) + 1.1) * dig * 0.75, 26 * smooth(k * 2 - 1) * (1 - smooth(k * 6 - 5)) * dig }
	end
end

-- deitada, o queixo em cima das patas: o cochilo
local function loaf(b: Beast)
	body(b, -1.36, 0.1, -2)
	put(b, "Spine", 3)
	put(b, "Nape", -36, 0, 3)
	put(b, "Jaw", -4)
	put(b, "TailA", 4, 34)
	put(b, "TailB", -4, 62)
	b.feet = { FR = { 0.05, 0, -1.95, 0, -4 }, FL = { 0.05, 0, -1.7, 0, -4 }, HR = { 0.35, 0, -0.95, 0, 8 }, HL = { 0.35, 0, -0.95, 0, 8 } }
end

local function nap(b: Beast, u: number)
	loaf(b)
	local breath = sin(360 * u - 90) -- uma respiração funda por volta
	b.pose.RootJoint[5] += 0.05 * breath
	add(b, "Spine", -2 * breath)
	add(b, "Nape", 2.2 * breath)
	add(b, "Jaw", -5 - 5 * breath)
	add(b, "TailB", 0, 8 * sin(360 * u))
end

-- sentada feito gato
local function sit(b: Beast)
	body(b, -0.48, 0, 30)
	put(b, "Spine", 9)
	put(b, "Nape", -24)
	put(b, "Jaw", -4)
	put(b, "TailA", -52, 26)
	put(b, "TailB", -14, 40)
	paws(b, { 0, 0, 0.5, 0 }, { 0.22, 0, -0.75, 0, 10 })
end

---------------------------------------------------------------------
-- a briga
---------------------------------------------------------------------

local function alert(b: Beast, u: number)
	local down, up = during(u, 0, 0.34, 0.14), smooth((u - 0.2) / 0.16) * (1 - smooth((u - 0.82) / 0.18))
	local shake = 2.5 * sin(360 * 9 * u) * up
	body(b, -0.42 * down + 0.05 * up, 0.12 * down - 0.2 * up, -7 * down + 6 * up)
	put(b, "Spine", 8 * down - 4 * up)
	put(b, "Nape", -10 * down + 14 * up, shake, shake)
	put(b, "Jaw", -4 - 42 * up)
	put(b, "TailA", -46 * up, 10 * sin(360 * 4 * u) * up)
	put(b, "TailB", -30 * up, 20 * sin(360 * 4 * u - 60) * up)
	b.feet.FR = { 0.12 * up, 0.5 * during(u, 0.12, 0.34, 0.08), -0.35 * up, 0 }
	b.feet.FL = { 0.12 * up, 0, -0.1 * up, 0 }
end

-- a patada: a pata sobe por fora, cruza na frente e volta para o chão. Correndo, as pernas são do galope: fica a bocada
local function swing(side: number): Fn
	local paw = if side > 0 then "FR" else "FL"
	return function(b, u)
		local hit, bite = during(u, 0, 0.62, 0.16), during(u, 0, 0.5, 0.14)
		body(b, -0.12 * hit, -0.35 * hit, 7 * hit, 9 * side * track(u, { { 0, 0 }, { 0.09, -0.6 }, { 0.2, 1 }, { 0.42, 1 }, { 0.8, 0 }, { 1, 0 } }), -5 * side * hit)
		put(b, "Spine", -5 * hit, -6 * side * hit)
		put(b, "Nape", 6 * hit - 14 * during(u, 0.12, 0.5, 0.1), 14 * side * track(u, { { 0, 0 }, { 0.08, -1 }, { 0.2, 1 }, { 0.5, 0.6 }, { 0.9, 0 }, { 1, 0 } }), 8 * side * bite)
		put(b, "Jaw", -5 - 38 * bite * (1 - 0.7 * during(u, 0.2, 0.34, 0.06)))
		put(b, "TailA", -26 * hit, -22 * side * hit)
		put(b, "TailB", -14 * hit, -34 * side * hit)
		b.feet[paw] = way(u, {
			{ 0, { 0, 0, 0, 0 } }, { 0.09, { 0.75, 1.7, -0.6, -16 } }, { 0.18, { 0.1, 1.95, -2.2, -34 } }, { 0.3, { -0.85, 1.1, -2, -4 } }, { 0.46, { -0.6, 0.4, -1.1, 24 } }, { 0.68, { 0, 0, 0, 0 } }, { 1, { 0, 0, 0, 0 } },
		})
	end
end

local function crouch(b: Beast)
	body(b, -0.85, 0.15, -5)
	put(b, "Spine", 10)
	put(b, "Nape", 6)
	put(b, "Jaw", -9)
	put(b, "TailA", -14)
	put(b, "TailB", -8)
	paws(b, { 0.08, 0, -0.45, 0 }, { 0.1, 0, -0.2, 0 })
end

local function ready(b: Beast, u: number)
	toward(b, crouch, smooth(u / 0.32))
	local wag = sin(360 * 4 * u) * during(u, 0.12, 1.08, 0.16) -- o rebolado de gato
	add(b, "Spine", 0, 8 * wag, 5 * wag)
	add(b, "Nape", 0, -2 * wag)
	add(b, "TailA", 0, -24 * wag)
	add(b, "TailB", 0, -34 * wag)
end

local function stretch(b: Beast)
	body(b, -0.35, -0.3, 9)
	put(b, "Spine", -13)
	put(b, "Nape", 5)
	put(b, "Jaw", -42)
	put(b, "TailA", -14)
	put(b, "TailB", -6)
	b.feet = { FR = { -0.15, 1.5, -2.35, -30 }, FL = { -0.1, 1.75, -2.1, -30 }, HR = { 0, 0.9, 1.75, 74 }, HL = { 0, 1.1, 1.5, 74 } }
end

local function fly(b: Beast, u: number)
	crouch(b)
	toward(b, stretch, smooth(u / 0.22))
	b.pose.RootJoint[5] += 0.5 * math.sin(math.pi * u)
	b.pose.RootJoint[1] -= 17 * smooth((u - 0.35) / 0.65)
	add(b, "Nape", 8 * smooth((u - 0.35) / 0.65))
	for _, key in { "FR", "FL" } do
		b.feet[key][2] -= 0.7 * smooth((u - 0.4) / 0.6)
	end
end

-- errou: o queixo e a barriga no chão, as patas da frente esticadas, o traseiro no ar
local function splat(b: Beast)
	body(b, -1.14, -0.2, -13)
	put(b, "Spine", -17)
	put(b, "Nape", -24)
	put(b, "Jaw", -20)
	put(b, "TailA", -50)
	put(b, "TailB", -26)
	b.feet = { FR = { 0.42, 0, -2.3, 0, 14 }, FL = { 0.42, 0, -2.1, 0, 14 }, HR = { 0.5, 0, 0.35, 12, 16 }, HL = { 0.5, 0, 0.2, 12, 16 } }
end

local DOWN = 1.7
local function down(b: Beast, u: number)
	local t = u * DOWN
	stretch(b)
	b.pose.RootJoint[1] -= 17
	toward(b, splat, smooth(t / 0.14))
	local slide = math.exp(-3.2 * t) * smooth(t / 0.1)
	add(b, "TailA", 0, 26 * sin(360 * 2.4 * t) * slide)
	b.pose.RootJoint[2] += 7 * sin(360 * 2.4 * t) * slide
	local daze = during(t, 0.45, 1.3, 0.12)
	add(b, "Nape", 4 * daze * sin(360 * 1.6 * t), 9 * daze * sin(360 * 1.6 * t + 90), 7 * daze * sin(360 * 1.6 * t))
	toward(b, function(c) -- e se levanta
		body(c, -0.1, 0, 1)
		for _, joint in PARTS do
			put(c, joint, 0)
		end
		paws(c, { 0, 0, 0, 0 }, { 0, 0, 0, 0 })
	end, smooth((t - 1.32) / 0.36))
end

local function brace(b: Beast, u: number)
	local s = sin(360 * u)
	body(b, -0.72 + 0.06 * sin(720 * u), -0.1, -4, 3 * s, 3 * s, 0.32 * s)
	put(b, "Spine", 7, -7 * s)
	put(b, "Nape", 4, 9 * s, -4 * s)
	put(b, "Jaw", -26 - 8 * sin(720 * u))
	put(b, "TailA", -34, 26 * sin(360 * u - 50))
	put(b, "TailB", -18, 40 * sin(360 * u - 100))
	paws(b, { 0.42, 0, -0.55, 0, 8 }, { 0.3, 0, -0.05, 0, 8 })
end

local function hit(b: Beast, u: number)
	local k = during(u, 0, 0.7, 0.12)
	body(b, -0.22 * k, 0.32 * k, -4 * k, 0, 5 * k)
	put(b, "Spine", 6 * k, 6 * k)
	put(b, "Nape", -10 * k, -24 * k, 12 * k)
	put(b, "Jaw", -4 - 22 * k)
	put(b, "TailA", -30 * k)
	put(b, "TailB", -20 * k)
end

---------------------------------------------------------------------
-- o tombo, o tonto e o levantar
---------------------------------------------------------------------

local function dizzy(b: Beast, w: number) -- w = a volta da cabeça (0 a 1)
	sit(b)
	local x, y = sin(360 * w), cos(360 * w)
	b.pose.RootJoint[3] += 4 * x
	add(b, "Nape", 6 + 8 * y, 9 * x, 13 * x)
	add(b, "Jaw", -24 - 4 * y)
	add(b, "TailA", 6, -10 + 8 * x)
	paws(b, { 0.3, 0, 0.35, 0, 12 }, { 0.5, 0, -0.95, -16, 22 })
end

local function fall(b: Beast, u: number)
	local t = u * (FALL + SPIN)
	local w = math.max(0, t - FALL) / SPIN
	-- as patas fogem, ela gira no ar e cai de traseiro
	body(b, -0.1, 0, 0)
	toward(b, function(c)
		dizzy(c, w)
	end, smooth((t - 0.16) / 0.4))
	local air = math.sin(math.pi * math.clamp(t / (0.8 * FALL), 0, 1))
	b.pose.RootJoint[5] += 0.75 * air
	b.pose.RootJoint[3] += 24 * air
	b.pose.RootJoint[2] += 16 * air
	b.pose.RootJoint[5] -= 0.08 * math.sin(math.pi * math.clamp((t - 0.52) / 0.2, 0, 1)) -- amassa quando senta
	add(b, "Nape", 18 * air, -20 * air)
	add(b, "Jaw", -26 * air)
	add(b, "TailA", -40 * air)
	for key, sway in { FR = 1, FL = -0.6, HR = 0.7, HL = -1 } do
		local f = b.feet[key]
		b.feet[key] = { f[1] + 0.7 * air, f[2] + (0.9 + 0.35 * sway) * air, f[3] + 0.8 * sway * air, f[4] + 30 * air, f[5] or 0 }
	end
end

local function up(b: Beast, u: number)
	dizzy(b, 0)
	toward(b, function(c)
		body(c, -0.05, 0, 0)
		for _, joint in PARTS do
			put(c, joint, 0)
		end
		paws(c, { 0, 0, 0, 0 }, { 0, 0, 0, 0 })
	end, smooth(u / 0.45))
	local shake = during(u, 0.4, 0.98, 0.12) * sin(360 * 5 * u) -- se sacode feito cachorro molhado
	b.pose.RootJoint[3] += 6 * shake
	add(b, "Spine", 0, 0, -9 * shake)
	add(b, "Nape", 0, 0, -20 * shake)
	add(b, "TailA", -10 * math.abs(shake), 20 * shake)
	add(b, "TailB", 0, 30 * shake)
end

local function gloat(b: Beast, u: number)
	local k = smooth(u / 0.2) * (1 - smooth((u - 0.86) / 0.14))
	toward(b, sit, k)
	local roar = during(u, 0.24, 0.84, 0.1)
	local shake = 2.4 * sin(360 * 15 * u) * roar
	b.pose.RootJoint[5] += 0.05 * roar
	add(b, "Nape", 44 * roar, shake, shake)
	add(b, "Jaw", -42 * roar)
	add(b, "TailA", -30 * roar, 20 * sin(360 * 2 * u))
	add(b, "TailB", -20 * roar, 26 * sin(360 * 2 * u - 60))
end

---------------------------------------------------------------------
-- para fora
---------------------------------------------------------------------

local MOVE, ACT, HURT = ClipRig.Move, ClipRig.Act, ClipRig.Hurt
local PLAN: { [string]: any } = {
	Idle = { Fn = idle, Length = 7, Count = 72, Priority = ClipRig.Idle, In = 0.3, Out = 0.25, Looped = true },
	Walk = { Fn = trot, Length = 1, Count = 20, Priority = MOVE, In = 0.25, Out = 0.2, Looped = true },
	Run = { Fn = gallop, Length = 1, Count = 28, Priority = MOVE, In = 0.14, Out = 0.2, Looped = true },
	Alert = { Fn = alert, Length = 0.7, Count = 24, Priority = ACT, In = 0.04, Out = 0.12 },
	SwingA = { Fn = swing(1), Length = 0.5, Count = 22, Priority = ACT, In = 0.03, Out = 0.14 },
	SwingB = { Fn = swing(-1), Length = 0.5, Count = 22, Priority = ACT, In = 0.03, Out = 0.14 },
	Ready = { Fn = ready, Length = 0.45, Count = 20, Priority = ACT, In = 0.05, Out = 0.08 },
	Fly = { Fn = fly, Length = 0.6, Count = 15, Priority = HURT, In = 0.03, Out = 0.04 },
	Down = { Fn = down, Length = DOWN, Count = 44, Priority = HURT, In = 0.02, Out = 0.22, More = { HoldFrom = 0.62, HoldAt = 0.86 } },
	Brace = { Fn = brace, Length = 0.8, Count = 16, Priority = ACT, In = 0.14, Out = 0.12, Looped = true },
	Hit = { Fn = hit, Length = 0.35, Count = 9, Priority = HURT, In = 0.04, Out = 0.12 },
	Fall = { Fn = fall, Length = FALL + SPIN, Count = 36, Priority = HURT, In = 0.05, Out = 0.2, More = { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = FALL + SPIN } },
	Up = { Fn = up, Length = 0.9, Count = 30, Priority = HURT, In = 0.08, Out = 0.2 },
	Tired = { Fn = nap, Length = 2.2, Count = 14, Priority = ACT, In = 0.35, Out = 0.25, Looped = true },
	Gloat = { Fn = gloat, Length = 1.6, Count = 48, Priority = ACT, In = 0.12, Out = 0.25 },
}

BeastClips.Kinds = { Pant = true } :: { [string]: boolean }
for kind in PLAN do
	BeastClips.Kinds[kind] = true
end

function BeastClips.Name(id: string, kind: string): string
	return "Fera" .. id .. kind
end

function BeastClips.Register(clips: { [string]: any }, look: any, pause: (() -> ())?)
	local function new(): any
		local b = BeastRig.New(look.Rig)
		body(b, 0, 0, 0)
		for _, joint in PARTS do
			put(b, joint, 0)
		end
		return b
	end
	for _, person in look.People do
		for kind, row in PLAN do
			local name = BeastClips.Name(person.Id, kind)
			if clips[name] then
				continue
			end
			local fn = row.Fn
			clips[name] = ClipRig.Lazy(new, row, function(b: any, u: number)
				fn(b, u)
				BeastRig.Solve(b)
			end, nil, row.More)
		end
		clips[BeastClips.Name(person.Id, "Pant")] = clips[BeastClips.Name(person.Id, "Tired")]
		if pause then
			pause()
		end
	end
end

function BeastClips.Rate(_: any, kind: string, speed: number): number
	local g = GAITS[kind]
	return if g then ClipRig.rate(g, 1, speed) else 1
end

-- quanto o olho abre: fechado no bocejo
function BeastClips.Eyes(_: string, kind: string, u: number): number
	return if kind == "Idle" then 1 - during(u, 0.7, 0.9, 0.04) else 1
end

return BeastClips
