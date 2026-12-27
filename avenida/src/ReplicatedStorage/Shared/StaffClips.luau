--!strict
--[[
	StaffClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada pessoa que toma conta das lojas perto da praça se mexer (Config.StaffLook.People). As contas
	do corpo são as do ClipRig; aqui fica só o que é de cada um. Lógica pura, testada no Lune (tests/staffclips_spec).
	  StaffClips.Kinds                    os tipos que existem (nem todos têm todos: StaffClips.Has)
	  StaffClips.Has(id, kind)            essa pessoa tem esse clipe?
	  StaffClips.Name(id, kind)           o nome do clipe no BodyClips ("SegPasteleiroPanic")
	  StaffClips.Rate(person, kind, v)    a velocidade do Walk e do Run para o pé acompanhar o chão a v studs/s (1 nos outros)
	  StaffClips.Register(clips, look, pause?)   põe os clipes na tabela do BodyClips. As contas de cada um ficam para a primeira vez em que ele toca; com pause,
	                                      elas são feitas já, aos poucos (pause() depois de cada pose), com todos os clipes já valendo
	  StaffClips.Hat(id, kind, u)         o pulo do chapéu na cabeça, na parte u do clipe (0 a 1): quanto sobe (studs) e quanto inclina (graus). Quem desenha pode
	                                      somar isso na solda das peças do Hat da ficha; sem isso o chapéu só fica quieto
	Os tipos: Idle (no posto, a mania dele), Walk e Run (laços), Alert (viu o ladrão), SwingA e SwingB (os golpes), Hit (levou uma), Fall (cai e fica sentado, tonto),
	Up (levanta e se limpa), Tired (bufando), Gloat (comemora). Só do pasteleiro: Panic (o alarme tocou) e Shout (grita). Só do Plantão: Arrive (sai pela porta).
]]

local Rig = require(script.Parent.ClipRig)

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn

local TAU = 2 * math.pi
local IDLE, MOVE, ACT, HURT = Rig.Idle, Rig.Move, Rig.Act, Rig.Hurt
local sin, cos, smooth, during, track, turn, mul = Rig.sin, Rig.cos, Rig.smooth, Rig.during, Rig.track, Rig.turn, Rig.mul
local foot, stand, arm, hand, touch, head, hold, aim = Rig.foot, Rig.stand, Rig.arm, Rig.hand, Rig.touch, Rig.head, Rig.hold, Rig.aim

local StaffClips = {}

---------------------------------------------------------------------
-- ajudas desta turma
---------------------------------------------------------------------

-- um pulinho de altura 1 no meio `at`, com `half` de cada lado (nos laços, o tempo dá a volta)
local function hop(u: number, at: number, half: number): number
	local d = (u - at + 0.5) % 1 - 0.5
	return if math.abs(d) < half then math.cos(math.pi / 2 * d / half) else 0
end

local function mix(a: number, b: number, k: number): number
	return a + (b - a) * k
end

-- o pé pelo tornozelo: x e z são os dele no chão, `yaw` = para onde o corpo está virado (+ = para a esquerda) e `out` = a ponta para fora
local function step(b: Body, side: string, x: number, y: number, z: number, pitch: number, out: number, yaw: number)
	local k = if side == "Right" then 1 else -1
	local w = yaw - out * k
	foot(b, side, x - b.toe * sin(w), y, z - b.toe * cos(w), pitch, -w * k)
end

-- correr sem sair do lugar: `n` passadas por laço. Devolve quando este pé pousou antes, quando pousa agora, a parte do caminho e o quanto está no ar
local function tread(u: number, n: number, off: number): (number, number, number, number)
	local p = u * n + off
	local k, q = math.floor(p), p % 1
	local before, after = (k - 0.25 - off) / n, (k + 0.75 - off) / n
	if q >= 0.5 then
		return after, after, 1, 0
	end
	return before, after, smooth(2 * q), math.sin(TAU * q)
end

-- 0 nas pontas e 1 no meio de um caminho de 0 a 1 (a mão que faz a curva por fora)
local function bell(k: number): number
	return 4 * k * (1 - k)
end

-- onde está agora um ponto da cabeça (o ponto é o do boneco em pé, x para fora): para levar a mão de um lugar até ele sem parar no meio
local function spot(b: Body, side: string, x: number, y: number, z: number): (number, number, number)
	local k, n = if side == "Right" then 1 else -1, 3.4 * b.tall
	local p = Rig.on(turn(Rig.get(b, "Neck")), { x * k, y - n, z })
	local r, o = Rig.chest(b)
	local q = Rig.on(r, { p[1], p[2] + n, p[3] })
	return (q[1] + o[1]) * k, q[2] + o[2], q[3] + o[3]
end

-- vários números andando juntos entre quadros marcados: { { quando, a, b, c... }, ... }, macio em cada um
local function keys(u: number, rows: { V }): ...number
	local last = rows[1]
	for _, row in rows do
		if u <= row[1] then
			local k = smooth((u - last[1]) / math.max(1e-6, row[1] - last[1]))
			local out = {}
			for i = 2, #row do
				out[i - 1] = last[i] + (row[i] - last[i]) * k
			end
			return table.unpack(out)
		end
		last = row
	end
	return table.unpack(last, 2)
end

-- o giro de uma arma que aponta para um lado: `up` = quanto ela sobe (90 = em pé, 0 = deitada, negativo = para o chão), `yaw` = para que lado (+ = esquerda dele)
-- e `roll` = o giro em volta dela mesma
local function point(up: number, yaw: number, roll: number?): V
	return mul(turn({ 0, yaw, 0 }), turn({ up - 90, roll or 0, 0 }))
end

---------------------------------------------------------------------
-- cada um do seu jeito
---------------------------------------------------------------------

local STYLES: { [string]: { [string]: any } } = {}
StaffClips.Styles = STYLES

-- SEU PASTEL: redondo, de tamanco, e apavorado. Ombro a 2,81 e o meio da cabeça a 3,91 do chão; a barriga chega a 1,6 na frente dele
STYLES.Pasteleiro = {
	Sit = {
		Root = { 12, 0, 0, 0, -1.5, 0.3 }, Waist = { 2, 0, 0 }, R = { 0.72, 0.06, -1.5, 34, 22 }, L = { 0.8, 0.06, -1.42, 38, 26 }, Hands = { 1.3, 0.42, 0.42 },
		Hold = function(b: Body, _: number, c: number) -- a mão na careca, onde estava o chapéu
			aim(b, "Right", turn({ -90, 14, 0 }), b.tool)
			head(b, "Left", 0.52, 4.62 + 0.04 * c, -0.25, { 1, 0.1, -0.2 }, { 0, 0, 30 })
		end,
	},
	-- abana o calor da fritura, prova o óleo da escumadeira e manda o beijo de cozinheiro: ficou perfeito
	Idle = function(b: Body, u: number)
		local fan, taste = during(u, 0.02, 0.34, 0.05), during(u, 0.35, 0.57, 0.065)
		local lips, throw = during(u, 0.56, 0.7, 0.05), during(u, 0.67, 0.93, 0.06)
		local w, breath, flap = math.sin(TAU * u), math.sin(4 * TAU * u), math.sin(9 * TAU * u) * fan
		local look = track(u, { { 0, 0 }, { 0.06, 26 }, { 0.16, 26 }, { 0.22, -24 }, { 0.31, -24 }, { 0.37, 0 }, { 0.93, 0 }, { 1, 0 } })
		b.pose.Root = { 0, 0, 3 * w, 0.07 * w, -0.035 + 0.008 * breath + 0.03 * throw, 0 }
		b.pose.Waist = { 4 + 1.5 * breath - 7 * taste - 3 * lips + 12 * throw, -24 * lips + 6 * throw, -2.5 * w }
		b.pose.Neck = { -2 - 8 * taste - 8 * lips + 14 * throw + 3 * flap, look + 10 * lips, 5 * w * fan + 10 * taste - 12 * throw }
		stand(b, { 0.5, -b.toe - 0.06 * w, 0, 20 }, { 0.5, -b.toe + 0.06 * w, 0, 20 })
		-- a escumadeira em pé, feito cetro; na prova, o disco vem até a boca
		local m = mul(turn({ -16 * (1 - taste), 0, -14 + 76 * taste }), turn({ 0, 70 * taste, 0 }))
		hold(b, "Right", mix(1.46, 1.24, taste), mix(2.2, 2.6, taste) + 0.05 * breath * (1 - taste), mix(-0.62, -1.12, taste), { 1, -0.7, 0.4 }, m, b.tool)
		-- a esquerda abana, depois junta os dedos na boca e abre no ar
		local rest = 1 - math.max(fan, lips, throw)
		local x = 1.16 * rest + (0.72 + 0.2 * flap) * fan * (1 - lips) + 0.3 * lips * (1 - throw) + 1.62 * throw
		local y = 1.92 * rest + (3.22 + 0.05 * flap) * fan * (1 - lips) + 3.36 * lips * (1 - throw) + 3.5 * throw
		local z = -0.5 * rest - 1.08 * fan * (1 - lips) - 1.12 * lips * (1 - throw) - 0.62 * throw
		local sum = math.max(1, rest + fan * (1 - lips) + lips * (1 - throw) + throw)
		touch(b, "Left", x / sum, y / sum, z / sum, { 1, -0.6, 0.3 }, { 24 * fan + 30 * throw, 30 * flap, 0 })
	end,
	-- o passeio de pato: a barriga na frente, a ponta do tamanco para fora, toc-toc
	Walk = {
		Loops = 2, Step = 1.15, Duty = 0.46, Lift = 0.24, Land = 16, Off = -28, Air = -8, Out = 24, Track = 1.12, High = -0.04, Bounce = 0.05, Lean = 6, Head = -4, Nod = 3, Look = 26, Sway = 9, Side = 0.08, Twist = 9,
		Arms = function(b: Body, _: number, m: number, c: number)
			hold(b, "Right", 1.42 + 0.06 * m, 2.24 + 0.06 * m, -0.6 - 0.12 * c, { 1, -0.7, 0.4 }, turn({ -14 - 8 * c, 0, -16 - 6 * m }), b.tool)
			arm(b, "Left", { 6 + 26 * c, 34 - 5 * m, 26 }, { 0, 0, -24 })
		end,
	},
	-- a corrida de quem não corre: aos pulinhos, uma mão segurando o chapéu e a escumadeira rodando no alto
	Run = {
		Loops = 2, Step = 1.5, Duty = 0.26, Lift = 0.44, Land = 4, Off = -38, Air = -30, Out = 20, Track = 1.1, High = -0.05, Bounce = 0.15, Lean = 3, Head = 4, Nod = 7, Look = 18, Sway = 12, Side = 0.12, Twist = 12, Pump = -5,
		Arms = function(b: Body, u: number, m: number, c: number)
			local s = math.sin(TAU * u)
			touch(b, "Right", 1.42 + 0.12 * s, 3.88 + 0.06 * m, -0.3, { 1, -0.4, 0.4 })
			aim(b, "Right", turn({ -8 + 26 * c, 0, -34 + 24 * s }), b.tool)
			head(b, "Left", 0.86, 4.12, 0.02, { 1, 0.1, -0.1 }, { 0, 0, 16 })
		end,
	},
	-- viu o ladrão: o pulo com os dois tamancos e a escumadeira apontada para ele
	Alert = function(b: Body, u: number)
		local up, aimed = hop(u, 0.26, 0.24), smooth((u - 0.36) / 0.2)
		local n = math.sin(5 * TAU * u) * aimed
		b.pose.Root = { 0, 0, 0, 0, 0.42 * up - 0.12 * during(u, 0, 0.12, 0.05) - 0.06 * aimed - 0.03, 0 }
		b.pose.Waist, b.pose.Neck = { 12 * up - 6 * aimed, 16 * aimed, 0 }, { 14 * up + 6 * aimed, -14 * aimed, 6 * n }
		for _, side in { "Right", "Left" } do
			local k = if side == "Right" then 1 else -1
			step(b, side, k * (0.5 + 0.34 * up), 0.62 * up * b.tall, -0.06, -30 * up, 16 + 20 * up, 0)
		end
		touch(b, "Right", mix(mix(1.3, 1.66, up), 0.94, aimed), mix(mix(2.2, 3.7, up), 3.1 + 0.05 * n, aimed), mix(-0.5, -1.24, aimed), { 1, -0.7, 0.3 })
		aim(b, "Right", turn({ mix(-20, -58 + 5 * n, aimed), 0, mix(-40 * up, -8, aimed) }), b.tool)
		head(b, "Left", mix(1.3, 0.86, aimed), mix(3.7, 3.8, aimed), -0.28, { 1, 0.1, -0.1 }, { 0, 0, 12 })
	end,
	-- levou uma: a barriga engole, ele encolhe e protege a cara com a escumadeira
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.4 }, { 0.22, 1 }, { 0.55, 0.8 }, { 1, 0 } })
		b.pose.Root = { 6 * k, 14 * k, 7 * k, 0, -0.03 - 0.12 * k, 0.12 * k }
		b.pose.Waist = { -20 * k, 12 * k, 8 * k }
		b.pose.Neck = { 12 * k, 14 * k, 18 * k }
		step(b, "Right", 0.5, 0, -0.1 * k, 0, 16, 0)
		step(b, "Left", -0.5, 0.42 * k, 0.14 * k, -26 * k, 16, 0)
		hold(b, "Right", mix(1.44, 0.9, k), mix(2.2, 2.9, k), mix(-0.62, -1.1, k), { 1, -0.7, 0.4 }, turn({ -16, 0, mix(-14, 34, k) }), b.tool)
		head(b, "Left", mix(1.3, 0.8, k), mix(2.4, 4.0, k), -0.3, { 1, -0.2, -0.1 }, { 0, 0, 14 })
	end,
	-- balança a barriga, uma, duas, e na terceira ela leva ele para a frente; depois dá dois tapas nela e pronto
	Up = { { 0, 0 }, { 0.14, 0.14 }, { 0.27, 0 }, { 0.44, 0.24 }, { 0.54, 0.1 }, { 0.86, 1 } },
	UpHop = 0.1, UpTime = 0.76,
	Dust = function(b: Body, k: number, n: number)
		touch(b, "Left", 1.02 - 0.1 * k + 0.12 * n, 2.0 + 0.3 * k, -0.9 - 0.3 * k, { 1, 0.2, 0.4 })
	end,
	-- o alarme tocou: barata tonta. Corre três passinhos para um lado, gritando, dá um pulo de braços abertos, vira e corre para o outro
	Panic = function(b: Body, u: number)
		local jump = math.max(hop(u, 0.25, 0.105), hop(u, 0.75, 0.105))
		local go = math.clamp(1.9 * math.cos(TAU * u), -1, 1)
		local shake, shiver = math.sin(10 * TAU * u), math.cos(15 * TAU * u)
		local yaw = -42 * go
		local function at(v: number): number
			return 0.44 * math.sin(TAU * v)
		end
		b.pose.Root = { 0, 0.62 * yaw, -7 * go, at(u) / b.tall, -0.09 + 0.05 * math.abs(math.sin(5 * TAU * u)) + 0.5 * jump, 0 }
		b.pose.Waist = { -7 + 20 * jump, 0.24 * yaw + 5 * shake, 5 * go }
		b.pose.Neck = { 15 + 4 * shiver - 4 * jump, 0.4 * yaw - 6 * shake, 5 * shiver }
		for _, side in { "Right", "Left" } do
			local k = if side == "Right" then 1 else -1
			local before, after, q, air = tread(u, 5, if k == 1 then 0 else 0.5)
			local x = mix(at(before), at(after), q) + k * (0.44 + 0.42 * jump)
			step(b, side, x, 0.6 * air * (1 - jump) + 0.86 * jump * b.tall, -0.42 * air * (1 - jump) - 0.05, -34 * air - 8 * jump, 16 + 26 * jump, 0.8 * yaw)
		end
		-- as mãos na cabeça; no pulo, para o céu
		local x, y, z = mix(0.9, 1.6, jump), mix(3.74, 3.98, jump), mix(-0.2, -0.2, jump)
		head(b, "Left", x, y + 0.03 * shake, z, { 1, 0.15, -0.25 }, { 0, 0, 14 })
		head(b, "Right", x, y - 0.03 * shake, z, { 1, 0.15, -0.25 })
		aim(b, "Right", mul(turn({ 0, 0.7 * yaw, 0 }), turn({ 8 + 8 * shake, 0, -54 - 8 * shiver + 20 * jump })), b.tool)
	end,
	-- enche o peito e grita com as mãos em volta da boca, na ponta do tamanco: uma vez para cada lado
	Shout = function(b: Body, u: number)
		local fill = track(u, { { 0, 0 }, { 0.2, 1 }, { 0.28, 0 }, { 0.5, 0 }, { 0.57, 0.6 }, { 0.63, 0 }, { 1, 0 } })
		local yell = track(u, { { 0.2, 0 }, { 0.29, 1.15 }, { 0.48, 0.9 }, { 0.57, 0.1 }, { 0.65, 1.2 }, { 0.86, 0.95 }, { 1, 0 } })
		local side = track(u, { { 0, 0 }, { 0.2, 0 }, { 0.3, 1 }, { 0.5, 1 }, { 0.64, -1 }, { 0.86, -1 }, { 1, 0 } })
		local up, n = smooth(u / 0.18) * (1 - smooth((u - 0.86) / 0.14)), math.sin(13 * TAU * u) * during(u, 0.26, 0.9, 0.05)
		b.pose.Root = { 0, 8 * side, 0, 0, -0.03 + 0.05 * fill + 0.03 * yell, 0 }
		b.pose.Waist = { 15 * fill - 15 * yell, 12 * side + 1.5 * n, 0 }
		b.pose.Neck = { 12 * fill + 14 * yell + 2 * n, 10 * side + 2 * n, 0 }
		stand(b, { 0.5, -b.toe, -14 * math.min(1, yell), 16 })
		local x, y, z = mix(1.3, 0.7, up), mix(2.1, 3.42, up), mix(-0.5, -0.92, up)
		head(b, "Left", x, y, z, { 1, -0.3, 0 }, { 0, 40 * up, 10 })
		head(b, "Right", x, y, z, { 1, -0.3, 0 })
		aim(b, "Right", turn({ mix(-16, 4, up) + 2 * n, 0, mix(-14, -58, up) }), b.tool)
	end,
	-- o pulo do chapéu: sobe quando ele já está descendo, e assenta torto
	Hat = {
		Panic = function(u: number): (number, number)
			local up = math.max(hop(u, 0.31, 0.12), hop(u, 0.81, 0.12))
			return 0.62 * up + 0.05 * math.abs(math.sin(5 * TAU * u)) * (1 - up), 16 * up * (if u < 0.56 then 1 else -1)
		end,
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.36, 0.24)
			return 0.5 * up, 10 * up
		end,
	},
}

-- MARESIA: peito para a frente, queixo para cima, e tudo em câmera lenta. Ombro a 3,74 e o meio da cabeça a 4,88 do chão; o peito chega a 1,25 na frente dele
STYLES.SalvaVidas = {
	Times = { Idle = 5.4, Tired = 1.4 },
	Sit = {
		Root = { 16, 0, 0, 0, -1.5, 0.3 }, Waist = { 2, 0, 0 }, R = { 0.74, 0.08, -2.15, 40, 26 }, L = { 0.62, 0.08, -2.0, 34, 20 }, Hands = { 1.3, 0.5, 0.3 },
		Hold = function(b: Body, a: number, c: number) -- as duas mãos escondendo a careca; a boia fica de pé, feito antena
			head(b, "Left", 0.42, 5.62 + 0.05 * c, -0.2, { 1, 0.3, -0.3 }, { 0, 0, 40 })
			head(b, "Right", 0.62, 5.42 - 0.05 * c, -0.3, { 1, 0.3, -0.3 })
			aim(b, "Right", turn({ 10 + 8 * a, 0, -40 + 6 * c }), b.tool)
		end,
	},
	-- faz pose, incha o muque, dá um beijinho nele e joga o topete
	Idle = function(b: Body, u: number)
		local flex, kiss, toss = during(u, 0.24, 0.76, 0.07), during(u, 0.43, 0.66, 0.06), during(u, 0.76, 0.93, 0.07)
		local w, breath = math.sin(TAU * u), math.sin(4 * TAU * u)
		local smack = hop(u, 0.52, 0.035) + hop(u, 0.6, 0.035)
		local pump = math.sin(14 * TAU * u) * during(u, 0.28, 0.42, 0.03)
		local look = track(u, { { 0, 0 }, { 0.06, -22 }, { 0.15, -22 }, { 0.24, 40 }, { 0.42, 46 }, { 0.48, 62 }, { 0.66, 62 }, { 0.75, 8 }, { 1, 0 } })
		b.pose.Root = { 0, -6 * flex, 4 - 8 * flex, 0.05 - 0.1 * flex, -0.03 + 0.008 * breath, 0 }
		b.pose.Waist = { 9 + 2 * breath + 2.5 * pump - 6 * kiss + 5 * toss, 10 * flex - 6 * toss + 1.5 * w, -4 + 9 * flex + 5 * kiss }
		b.pose.Neck = { 9 - 8 * flex - 8 * kiss + 17 * toss - 5 * smack, look, -3 - 8 * kiss - 14 * toss }
		stand(b, { 0.5, -b.toe - 0.02, 0, 22 }, { 0.42 + 0.14 * flex, -b.toe - 0.22 * (1 - flex), -10 * (1 - flex), 26 })
		-- a boia no ombro
		hold(b, "Right", 1.36, 2.86 + 0.03 * breath, -0.86, { 1, -0.8, 0.5 }, turn({ 34, 0, -15 }), b.tool)
		-- a esquerda: na cintura; no muque, o punho no alto
		local x, y, z = mix(0.86, mix(1.36, 1.06, kiss), flex), mix(2.72, mix(4.72, 5.0, kiss) + 0.03 * pump, flex), mix(-0.12, mix(-0.3, -0.7, kiss), flex)
		touch(b, "Left", x, y, z, { 1, mix(0.25, -0.25 + 0.55 * kiss, flex), mix(0.3, -0.12 - 0.4 * kiss, flex) }, { 0, 0, 24 * flex })
	end,
	-- a passarela: um pé na frente do outro, o ombro gingando e o braço aberto de tanto músculo
	Walk = {
		Loops = 2, Step = 1.35, Duty = 0.45, Lift = 0.2, Land = 14, Off = -32, Air = -12, Out = 14, Track = 0.55, High = -0.02, Bounce = 0.05, Lean = 9, Head = 7, Nod = -3, Look = 26, Sway = 8, Side = 0.05, Twist = 17,
		Arms = function(b: Body, _: number, m: number, c: number)
			hold(b, "Right", 1.38 + 0.04 * m, 2.86 + 0.05 * m, -0.86, { 1, -0.8, 0.5 }, turn({ 34 - 3 * m, 0, -15 - 3 * m }), b.tool)
			arm(b, "Left", { 4 + 24 * c, 36, 30 + 8 * c }, { 0, 0, -16 })
		end,
	},
	-- a corrida de seriado: passadas enormes e lentas, o peito na frente, o queixo para cima e a cabeça jogando o topete
	Run = {
		Loops = 2, Step = 2.15, Duty = 0.17, Lift = 0.5, Land = 14, Off = -52, Air = -34, Out = 4, Track = 0.6, High = -0.02, Bounce = 0.27, Lean = 8, Head = 6, Nod = 6, Look = 20, Sway = 5, Side = 0.04, Twist = 20, Pump = 5,
		Arms = function(b: Body, _: number, m: number, c: number)
			-- os braços abertos, um na frente e o outro atrás, com calma
			hold(b, "Right", 1.42, 2.7 - 0.36 * c * c + 0.12 * m, -0.24 + 0.92 * c, { 1, -0.5, 0.6 }, point(24 - 26 * c, -14 - 8 * m), b.tool)
			touch(b, "Left", 1.3 - 0.12 * c, 3.1 + 0.5 * c, -0.42 - 0.95 * c, { 1, -0.7, 0.5 }, { 0, 0, 10 })
		end,
	},
	-- viu o ladrão: dá um pulo de galã e aponta a boia, com a mão na cintura
	Alert = function(b: Body, u: number)
		local up, aimed = hop(u, 0.24, 0.22), smooth((u - 0.34) / 0.2)
		local n = math.sin(4 * TAU * u) * aimed
		b.pose.Root = { 0, -16 * aimed, 0, 0, 0.34 * up - 0.1 * during(u, 0, 0.12, 0.05) - 0.05 * aimed - 0.03, -0.05 * aimed }
		b.pose.Waist, b.pose.Neck = { 16 * up + 6 * aimed, 14 * aimed, 0 }, { 12 * up + 6 * aimed, 4 * aimed, 5 * n }
		step(b, "Right", 0.42 + 0.3 * up, 0.5 * up * b.tall, 0.16 * aimed, -30 * up, 14 + 20 * aimed, 0)
		step(b, "Left", -0.42 - 0.3 * up, 0.5 * up * b.tall, -0.42 * aimed, -30 * up, 14, 0)
		local x, y, z, lift, side = keys(u, { { 0, 1.3, 2.8, -0.6, 70, -10 }, { 0.22, 1.7, 4.4, -0.1, 110, -30 }, { 0.5, 0.86, 3.7, -1.5, 4, 0 }, { 1, 0.86, 3.72, -1.5, 6, 0 } })
		hold(b, "Right", x, y, z, { 1, -0.6, 0.3 }, point(lift + 3 * n, side), b.tool)
		touch(b, "Left", mix(1.5, 0.86, aimed), mix(3.9, 2.72, aimed), -0.12, { 1, 0.2, 0.3 }, { 0, 0, 10 })
	end,
	-- a marretada: a boia desce do alto, reta na cabeça do ladrão
	SwingA = function(b: Body, u: number)
		local hit, off = smooth(u / 0.18), smooth((u - 0.5) / 0.5)
		local k = hit * (1 - off)
		b.pose.Root = { -8 * k, 0, 0, 0, -0.04 - 0.14 * k, -0.18 * k }
		b.pose.Waist = { mix(16, -26, hit) * (1 - off) + 4 * off, 6 * (1 - k), 0 }
		b.pose.Neck = { mix(-4, 14, k), 0, 0 }
		stand(b, { 0.5, -b.toe + 0.42 * k, -14 * k, 14 }, { 0.46, -b.toe - 0.62 * k, 0, 6 })
		local x, y, z, lift = keys(u, { { 0, 0.86, 4.7, -0.3, 118 }, { 0.18, 0.56, 3.3, -1.66, 2 }, { 0.36, 0.6, 2.7, -1.5, -26 }, { 0.5, 0.62, 2.8, -1.4, -20 }, { 1, 1.2, 2.8, -0.9, 60 } })
		hold(b, "Right", x, y, z, { 1, -0.5, 0.3 }, point(lift, 6 - 10 * off), b.tool)
		touch(b, "Left", mix(1.3, 1.5, k), mix(3.4, 3.0, k), mix(-0.8, 0.7, k), { 1, -0.4, 0.5 })
	end,
	-- a varrida: roda o corpo inteiro e a boia passa de um lado para o outro
	SwingB = function(b: Body, u: number)
		local k, off = smooth(u / 0.18), smooth((u - 0.55) / 0.45)
		local far = track(u, { { 0, -1 }, { 0.18, 0.1 }, { 0.42, 1 }, { 0.55, 1 }, { 1, 0 } })
		b.pose.Root = { 0, 34 * far, -4 * far, 0, -0.06 - 0.08 * k * (1 - off), -0.1 * k * (1 - off) }
		b.pose.Waist = { 4, 30 * far, 0 }
		b.pose.Neck = { 4, -48 * far, 0 }
		stand(b, { 0.56, -b.toe + 0.2 * (1 - off), -12 * k * (1 - off), 24 }, { 0.5, -b.toe - 0.36 * k * (1 - off), 0, 10 })
		local x, y, z, side = keys(u, { { 0, 1.7, 3.2, -0.5, -86 }, { 0.18, 0.86, 3.3, -1.58, -8 }, { 0.42, -0.62, 3.3, -1.44, 78 }, { 0.55, -0.6, 3.2, -1.44, 84 }, { 1, 1.2, 2.8, -0.9, -10 } })
		hold(b, "Right", x, y, z, { 1, -0.5, 0.3 }, point(mix(2, 50, off), side), b.tool)
		touch(b, "Left", 1.46, 3.3 - 0.3 * far, 0.2 + 0.6 * far, { 1, -0.4, 0.5 }, { 0, 0, 20 })
	end,
	-- levou uma: a mão vai direto no topete ("no cabelo, não!")
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.4 }, { 0.22, 1 }, { 0.55, 0.8 }, { 1, 0 } })
		b.pose.Root = { 10 * k, -18 * k, -6 * k, 0, -0.03 - 0.1 * k, 0.14 * k }
		b.pose.Waist = { 14 * k, -14 * k, -10 * k }
		b.pose.Neck = { 16 * k, -20 * k, -12 * k }
		step(b, "Right", 0.42, 0, 0.12 * k, 0, 16, 0)
		step(b, "Left", -0.44 - 0.1 * k, 0.5 * k, -0.3 * k, 10 * k, 16, 0)
		hold(b, "Right", mix(1.36, 1.6, k), mix(2.86, 3.4, k), mix(-0.86, -0.5, k), { 1, -0.6, 0.4 }, turn({ mix(34, 0, k), 0, mix(-15, -58, k) }), b.tool)
		head(b, "Left", mix(1.2, 0.7, k), mix(3.4, 5.46, k), mix(-0.6, -0.42, k), { 1, 0.2, -0.3 }, { 0, 0, 24 })
	end,
	-- levanta num pulo, a boia dá a volta por fora do rosto e pousa no ombro, e ele ajeita o topete (ou o lugar dele)
	Up = { { 0, 0 }, { 0.16, 0 }, { 0.66, 1.03 }, { 0.8, 1 } },
	UpHop = 0.34, UpTime = 0.7,
	UpHold = function(b: Body, u: number)
		local k = smooth(u / 0.7)
		aim(b, "Right", turn({ 18 + 16 * k, 0, -44 + 29 * k }), b.tool)
		local from = b.pose
		b.pose = table.clone(from)
		hold(b, "Right", 1.36, 2.86, -0.86, { 1, -0.8, 0.5 }, turn({ 34, 0, -15 }), b.tool)
		local to = b.pose
		b.pose = from
		Rig.blend(b, to, smooth((u - 0.35) / 0.55))
	end,
	Dust = function(b: Body, k: number, n: number)
		b.pose.Neck = { 2 + 8 * k, 14 * k, 8 * k }
		b.pose.Waist = { -3 + 10 * k, 0, 0 }
		head(b, "Left", 0.5 + 0.14 * n, 5.5 + 0.06 * n, -0.56 + 0.62 * n, { 1, 0.3, -0.2 }, { 0, 0, 30 })
	end,
	-- sem fôlego: as mãos no joelho, e uma enxuga a testa sem encostar no topete
	Tired = function(b: Body, u: number)
		local puff, wipe = math.sin(2 * TAU * u), during(u, 0.4, 0.92, 0.18)
		local s = track(u, { { 0.42, 0 }, { 0.56, 0 }, { 0.76, 1 }, { 1, 1 } })
		b.pose.Root = { -10, 0, 0, 0, -0.17 + 0.015 * puff, 0.16 }
		b.pose.Waist = { -34 + 5 * puff + 10 * wipe, -6 * wipe, 0 }
		b.pose.Neck = { 24 - 9 * puff + 6 * wipe, 14 * wipe, 6 * wipe }
		stand(b, { 0.56, -b.toe + 0.12, 0, 22 }, { 0.56, -b.toe - 0.14, 0, 22 })
		hold(b, "Right", 0.84, 1.86 + 0.015 * puff, -0.66, { 1, 0.4, 0.4 }, point(-38, -22), b.tool)
		local x, y, z = spot(b, "Left", mix(0.02, 0.62, s), 5.0, -0.86 + 0.22 * s)
		hand(b, "Left", mix(0.66, x, wipe) + 0.5 * bell(wipe), mix(1.72 + 0.015 * puff, y, wipe), mix(-0.72, z, wipe) - 0.3 * bell(wipe), { 1, mix(0.4, -0.5, wipe), 0.3 }, { 20 * (1 - wipe), 0, 20 * wipe })
	end,
	-- ganhou: o muque dos dois lados, o peito dançando, um beijo em cada braço
	Gloat = function(b: Body, u: number)
		local up = smooth(u / 0.12) * (1 - smooth((u - 0.88) / 0.12))
		local side = track(u, { { 0, 0 }, { 0.14, 0 }, { 0.3, 1 }, { 0.46, 1 }, { 0.62, -1 }, { 0.78, -1 }, { 0.92, 0 }, { 1, 0 } })
		local dance = math.sin(7 * TAU * u) * up
		b.pose.Root = { 0, 10 * side, -5 * side, -0.06 * side, -0.03 + 0.03 * math.abs(dance), 0 }
		b.pose.Waist = { 12 * up + 3 * dance, 12 * side + 5 * dance, 6 * side }
		b.pose.Neck = { 8 * up - 14 * math.abs(side), 46 * side, -4 * side }
		stand(b, { 0.62, -b.toe, -10 * math.max(0, side), 26 }, { 0.62, -b.toe, -10 * math.max(0, -side), 26 })
		local y = mix(2.8, 4.7, up)
		touch(b, "Left", mix(1.2, 1.36, up), y + 0.1 * side, mix(-0.6, -0.34, up), { 1, -0.3, -0.15 }, { 0, 0, 24 * up })
		touch(b, "Right", mix(1.2, 1.42, up), y - 0.1 * side, mix(-0.6, -0.34, up), { 1, -0.3, -0.15 })
		aim(b, "Right", turn({ 12 * up, 0, -26 - 8 * dance }), b.tool)
	end,
	-- a onda balança na corrida e quase sai do lugar no susto
	Hat = {
		Run = function(u: number): (number, number)
			return 0.02 + 0.02 * math.cos(4 * TAU * u), 5 * math.sin(4 * TAU * u)
		end,
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.36, 0.22)
			return 0.34 * up, 8 * up
		end,
	},
}

-- SEU GASOSA: comprido e solene, o cavaleiro do Posto. O rodo em pé vai até o chão com a mão a 2,32. Ombro a 3,74 e o meio da cabeça a 4,86 do chão
local STAFF = 2.32
STYLES.Posto1 = {
	Times = { Idle = 5.8, Tired = 1.4 },
	Sit = {
		Root = { 14, 0, 0, 0, -1.5, 0.3 }, Waist = { 2, 0, 0 }, R = { 0.8, 0.08, -2.05, 40, 24 }, L = { 0.74, 0.08, -2.12, 34, 20 }, Hands = { 1.3, 0.5, 0.3 },
		Hold = function(b: Body, a: number, c: number) -- abraçado no rodo, que ficou em pé
			local m = point(86 + 4 * c, 0)
			hold(b, "Right", 0.12 - 0.12 * a, STAFF, -0.98 + 0.1 * c, { 1, -0.5, 0.2 }, m, b.tool)
			hand(b, "Left", -0.06 + 0.08 * a, STAFF - 0.52, -1.0 + 0.08 * c, { 1, -0.6, 0.2 })
		end,
	},
	-- cai escorregando pelo rodo, que fica em pé
	FallHold = function(b: Body, k: number)
		local m, grab = smooth(k / 0.62), smooth((k - 0.3) / 0.35)
		hold(b, "Right", mix(1.12, 0.12, m), STAFF, mix(-0.62, -0.98, m), { 1, -0.5, 0.2 }, point(mix(89, 86, m), 0), b.tool)
		if grab > 0 then
			local from = b.pose
			b.pose = table.clone(from)
			hand(b, "Left", -0.06, STAFF - 0.52, -1.0, { 1, -0.6, 0.2 })
			local to = b.pose
			b.pose = from
			Rig.blend(b, to, grab)
		end
	end,
	-- limpa um vidro que não existe: roda a mão, bafeja, esfrega o cantinho, confere de longe e enrola o bigode
	Idle = function(b: Body, u: number)
		local wipe, blow, rub, check = during(u, 0.12, 0.44, 0.05), during(u, 0.43, 0.56, 0.045), during(u, 0.55, 0.74, 0.045), during(u, 0.73, 0.96, 0.055)
		local w, breath = math.sin(TAU * u), math.sin(4 * TAU * u)
		local big, small, twirl = 3 * TAU * track(u, { { 0.12, 0 }, { 0.44, 1 } }), 5 * TAU * smooth((u - 0.54) / 0.21), 3 * TAU * smooth((u - 0.78) / 0.17)
		local puff = during(u, 0.47, 0.54, 0.025)
		local gx, gy = 0.46 - 0.62 * math.cos(big), 4.2 + 0.6 * math.sin(big)
		b.pose.Root = { -3 * (blow + rub), 0, 2.5 * w, 0.04 * w, -0.03 + 0.006 * breath, -0.1 * (blow + rub) + 0.06 * check }
		b.pose.Waist = { 3 + breath - 5 * wipe - 17 * blow - 11 * rub + 9 * check, -12 * wipe + 6 * wipe * (gx - 0.46) + 5 * check, -2 * w - 5 * check }
		b.pose.Neck = { 4 + 14 * wipe * (gy - 4.2) - 5 * blow - 9 * puff - 6 * rub - 3 * check, 22 * wipe * gx + 10 * (blow + rub) - 8 * check + 14 * during(u, 0.02, 0.12, 0.05), 6 * rub * math.sin(small) + 13 * check }
		stand(b, { 0.42, -b.toe + 0.02, 0, 16 }, { 0.42, -b.toe - 0.16, 0, 14 })
		hold(b, "Right", 1.12, STAFF, -0.62, { 1, -0.5, 0.5 }, point(89 + w, 0), b.tool)
		-- a mão no vidro; no bafo ela espera no peito, e no fim vai ao bigode
		local rest = 1 - math.max(wipe, blow, rub, check)
		local sum = rest + wipe + blow + rub + check
		local mx, my, mz = spot(b, "Left", 0.64 + 0.05 * math.cos(twirl), 4.72 + 0.06 * math.sin(twirl), -0.86)
		local x = (0.98 * rest + gx * wipe + 0.6 * blow + (0.3 + 0.13 * math.cos(small)) * rub + mx * check) / sum
		local y = (2.3 * rest + gy * wipe + 3.1 * blow + (4.12 + 0.13 * math.sin(small)) * rub + my * check) / sum
		local z = (-0.3 * rest - 1.5 * wipe - 0.86 * blow - 1.46 * rub + mz * check) / sum
		hand(b, "Left", x, y, z, { 1, -0.7, 0.3 }, { 58 * (wipe + rub), 0, 0 })
	end,
	-- o passeio de fidalgo: a mão nas costas, o queixo alto e o rodo marcando o passo
	Walk = {
		Loops = 2, Step = 1.7, Duty = 0.44, Lift = 0.26, Land = 20, Off = -36, Air = -4, Out = 12, Track = 0.8, High = -0.01, Bounce = 0.06, Lean = 6, Head = 5, Nod = -4, Look = 30, Sway = 3, Side = 0.03, Twist = 5,
		Arms = function(b: Body, _: number, m: number, c: number)
			hold(b, "Right", 1.1, STAFF + 0.24 + 0.16 * m, -0.62 + 0.42 * c, { 1, -0.4, 0.6 }, point(88 + 13 * c, 0), b.tool)
			touch(b, "Left", 0.06, 2.56, 0.66, { 1, 0.1, 0.7 }, { -20, 0, 60 })
		end,
	},
	-- a carga: o rodo deitado debaixo do braço, a outra mão na rédea que não existe e o joelho alto do galope
	Run = {
		Loops = 2, Step = 1.95, Duty = 0.23, Lift = 0.62, Land = 6, Off = -50, Air = -58, Out = 4, Track = 0.75, High = 0.0, Bounce = 0.3, Lean = -20, Head = 17, Nod = 10, Look = 8, Sway = 3, Side = 0.03, Twist = 5, Pump = 7,
		Arms = function(b: Body, u: number)
			local m2 = math.cos(2 * TAU * (u - 0.115))
			hold(b, "Right", 0.98, 2.74 - 0.05 * m2, -0.42, { 1, 0.1, 1 }, point(5 + 5 * m2, 5), b.tool)
			hand(b, "Left", 0.1, 3.02 - 0.26 * m2, -1.2 - 0.12 * m2, { 1, -0.7, 0.2 }, { 24, 0, 0 })
		end,
	},
	-- em guarda: o pulo, e o rodo desce apontado para o ladrão, com a outra mão no alto atrás, de esgrimista
	Alert = function(b: Body, u: number)
		local up, aimed = hop(u, 0.22, 0.2), smooth((u - 0.32) / 0.22)
		local n = math.sin(4 * TAU * u) * aimed
		b.pose.Root = { 0, 30 * aimed, 0, 0, 0.36 * up - 0.08 * during(u, 0, 0.12, 0.05) - 0.18 * aimed - 0.03, 0.05 * aimed }
		b.pose.Waist, b.pose.Neck = { 8 * up - 4 * aimed, 10 * aimed, 0 }, { 16 * up + 4 * aimed, -36 * aimed, 5 * n }
		step(b, "Right", 0.3 + 0.1 * up, 0.42 * up * b.tall, -0.62 * aimed, -30 * up, 6, 0)
		step(b, "Left", -0.36 - 0.1 * up, 0.42 * up * b.tall, 0.5 * aimed, -30 * up, 50 * aimed + 8, 0)
		local x, y, z, lift = keys(u, { { 0, 1.1, STAFF + 0.1, -0.6, 89 }, { 0.24, 1.0, STAFF + 0.9, -0.5, 96 }, { 0.54, 0.62, 3.0, -1.3, 3 }, { 1, 0.62, 3.0, -1.3, 4 } })
		hold(b, "Right", x, y, z, { 1, -0.6, 0.3 }, point(lift + 2 * n, 0), b.tool)
		touch(b, "Left", mix(1.3, 1.36, aimed), mix(3.4, 4.6, up + aimed * (1 - up)), mix(-0.3, 0.42, aimed), { 1, 0.1, 0.5 }, { -40 * aimed, 0, 0 })
	end,
	-- a estocada: o pé da frente avança e o rodo vai junto, reto
	SwingA = function(b: Body, u: number)
		local hit, off = smooth(u / 0.18), smooth((u - 0.46) / 0.54)
		local k = hit * (1 - off)
		b.pose.Root = { -6 * k, 34 - 8 * off, 0, 0, -0.1 - 0.26 * k, 0.1 - 0.42 * k }
		b.pose.Waist, b.pose.Neck = { -10 * k, 14 * k, 0 }, { 8 * k, -34 - 14 * k, 0 }
		step(b, "Right", 0.3, 0, -0.5 - 0.7 * k, 0, 6, 0)
		step(b, "Left", -0.36, 0, 0.5 + 0.16 * k, -22 * k, 46, 0)
		local x, y, z, lift = keys(u, { { 0, 0.98, 2.96, 0.0, 10 }, { 0.18, 0.4, 3.1, -1.86, 1 }, { 0.46, 0.42, 3.04, -1.8, -2 }, { 1, 0.7, 2.96, -1.0, 6 } })
		hold(b, "Right", x, y, z, { 1, -0.5, 0.3 }, point(lift, 0), b.tool)
		touch(b, "Left", mix(1.36, 1.6, k), mix(4.5, 3.7, k), mix(0.42, 0.7, k), { 1, 0.1, 0.5 }, { -40, 0, 0 })
	end,
	-- a vassourada: com as duas mãos, de um lado ao outro, na altura do joelho para cima
	SwingB = function(b: Body, u: number)
		local off = smooth((u - 0.55) / 0.45)
		local far = track(u, { { 0, -1 }, { 0.18, 0.12 }, { 0.42, 1 }, { 0.55, 1 }, { 1, 0 } })
		b.pose.Root = { 0, 30 * far, 3 * far, 0, -0.12 * (1 - off) - 0.03, 0 }
		b.pose.Waist, b.pose.Neck = { -12 * (1 - off), 34 * far, 0 }, { 12, -50 * far, 0 }
		stand(b, { 0.58, -b.toe - 0.1 * far, -12 * math.max(0, far), 24 }, { 0.58, -b.toe + 0.1 * far, -12 * math.max(0, -far), 24 })
		local x, y, z, side = keys(u, { { 0, 1.3, 2.9, -0.7, -78 }, { 0.18, 0.46, 2.72, -1.4, -6 }, { 0.42, -0.5, 2.9, -1.22, 66 }, { 0.55, -0.5, 2.96, -1.2, 72 }, { 1, 0.9, 2.7, -0.9, 4 } })
		local lift = mix(-9, 16, math.abs(far))
		hold(b, "Right", x, y, z, { 1, -0.7, 0.4 }, point(lift, side), b.tool)
		-- a esquerda no mesmo cabo, um palmo para a frente
		local reach = 0.62
		hand(b, "Left", -(x - reach * sin(side) * cos(lift)), y + reach * sin(lift), z - reach * cos(side) * cos(lift), { 1, -0.7, 0.3 })
	end,
	-- levou uma: verga para trás feito bambu e volta
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.4 }, { 0.2, 1 }, { 0.5, 0.62 }, { 0.72, -0.16 }, { 1, 0 } })
		b.pose.Root = { 13 * k, 8 * k, 4 * k, 0, -0.03 - 0.04 * math.abs(k), 0.1 * k }
		b.pose.Waist, b.pose.Neck = { 26 * k, 6 * k, 6 * k }, { 22 * k, -10 * k, 10 * k }
		step(b, "Right", 0.4, 0, 0.1 * math.max(0, k), 0, 12, 0)
		step(b, "Left", -0.44, 0.46 * math.max(0, k), -0.62 * math.max(0, k), 30 * math.max(0, k), 12, 0)
		hold(b, "Right", mix(1.0, 1.26, k), mix(2.5, 3.5, k), mix(-0.6, -1.0, k), { 1, -0.5, 0.3 }, point(mix(60, 104, k), mix(0, -20, k)), b.tool)
		touch(b, "Left", mix(1.0, 1.5, k), mix(2.4, 3.7, k), mix(-0.3, -1.0, k), { 1, -0.5, 0.3 }, { 30 * k, 0, 0 })
	end,
	-- sobe pelo próprio rodo, mão sobre mão, e bate a poeira do peito com pose
	Up = { { 0, 0 }, { 0.14, 0 }, { 0.76, 1.02 }, { 0.9, 1 } },
	UpHop = 0, UpTime = 0.68,
	UpHold = function(b: Body, u: number)
		local k = smooth((u - 0.3) / 0.6)
		hold(b, "Right", mix(0.12, 1.12, k), STAFF, mix(-0.98, -0.62, k), { 1, -0.5, 0.4 }, point(mix(86, 89, k), 0), b.tool)
		local free = smooth((u - 0.55) / 0.35)
		local x, y, z = mix(-0.06, 0.5, free), mix(STAFF - 0.5, 2.3, free) + 0.5 * bell(smooth(u / 0.55)), mix(-1.0, -0.7, free)
		hand(b, "Left", x, y, z, { 1, -0.6, 0.3 })
	end,
	Dust = function(b: Body, k: number, n: number)
		b.pose.Waist, b.pose.Neck = { 6 * k, 0, 0 }, { 6 * k, -10 * k, -6 * k }
		hold(b, "Right", 1.12, STAFF, -0.62, { 1, -0.5, 0.5 }, point(89, 0), b.tool)
		touch(b, "Left", 0.1 + 0.34 * n, 3.3 - 0.2 * n, -0.62 - 0.22 * n, { 1, -0.5, 0.2 }, { 0, 0, 20 })
	end,
	-- pendurado no rodo com as duas mãos, a testa quase encostada nele; uma larga para enxugar o suor
	Tired = function(b: Body, u: number)
		local puff, wipe = math.sin(2 * TAU * u), during(u, 0.4, 0.92, 0.18)
		local s = track(u, { { 0.42, 0 }, { 0.56, 0 }, { 0.76, 1 }, { 1, 1 } })
		b.pose.Root = { -8, 0, 0, 0, -0.12 + 0.012 * puff, 0.24 }
		b.pose.Waist = { -26 + 5 * puff + 6 * wipe, 4 * wipe, 0 }
		b.pose.Neck = { 2 - 9 * puff + 8 * wipe, 10 * wipe, 5 * wipe }
		stand(b, { 0.4, -b.toe + 0.3, 0, 14 }, { 0.44, -b.toe + 0.02, 0, 16 })
		hold(b, "Right", 0.06, STAFF, -1.36, { 1, -0.8, 0.3 }, point(89, 0), b.tool)
		local x, y, z = spot(b, "Left", mix(0.0, 0.6, s), 5.0, -0.86 + 0.24 * s)
		hand(b, "Left", mix(0.0, x, wipe) + 0.36 * bell(wipe), mix(2.84, y, wipe), mix(-1.36, z, wipe) - 0.1 * bell(wipe), { 1, mix(-0.8, -0.4, wipe), 0.3 }, { 0, 0, 20 * wipe })
	end,
	-- vitória: o rodo duas vezes para o céu e a reverência
	Gloat = function(b: Body, u: number)
		local up, bow = during(u, 0, 0.5, 0.12), during(u, 0.5, 0.97, 0.13)
		local pump = math.abs(math.sin(TAU * smooth(u / 0.5))) * up
		b.pose.Root = { -8 * bow, 0, 0, 0, -0.03 + 0.06 * pump - 0.05 * bow, 0.2 * bow }
		b.pose.Waist, b.pose.Neck = { 14 * up - 46 * bow, -6 * bow, 0 }, { 16 * up - 6 * bow, 6 * bow, 0 }
		stand(b, { 0.42, -b.toe, -26 * pump, 12 }, { 0.42, -b.toe - 0.5 * bow, 14 * bow, 10 })
		local x, y, z = mix(1.12, 1.0, up), STAFF + (1.5 + 1.15 * pump) * up, mix(mix(-0.62, -0.3, up), -0.9, bow)
		hold(b, "Right", x + 0.4 * bow, y, z, { 1, -0.3, 0.3 }, point(89, 0), b.tool)
		touch(b, "Left", mix(mix(1.1, 1.0, up), 0.0, bow), mix(mix(2.3, 2.7, up), 2.62, bow), mix(-0.3, -0.72, bow), { 1, mix(-0.2, 0.2, up), 0.3 }, { 0, 0, 20 })
	end,
	-- o boné pula no susto e no galope
	Hat = {
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.34, 0.22)
			return 0.42 * up, -12 * up
		end,
		Run = function(u: number): (number, number)
			return 0.05 * math.max(0, math.cos(4 * TAU * u)), 0
		end,
	},
}

-- CALIBRA: baixinha, pesada e invocada. Ombro a 2,56, o meio da cabeça a 3,62 do chão, o braço alcança 1,2; a mangueira pende 1,4 atrás da mão
STYLES.Posto2 = {
	Times = { Idle = 5.2, Tired = 1.1 }, Counts = { Idle = 104 },
	Sit = {
		Root = { 12, 0, 0, 0, -1.5, 0.3 }, Waist = { 2, 0, 0 }, R = { 0.92, 0.06, -1.42, 40, 28 }, L = { 0.98, 0.06, -1.36, 36, 30 }, Hands = { 1.4, 0.42, 0.3 },
		Hold = function(b: Body, a: number, c: number) -- a pistola largada no colo e a luva nos bobes
			hold(b, "Right", 1.24, 0.86, -0.6, { 1, 0, 0.6 }, point(12 + 4 * c, -34 + 5 * a), b.tool)
			head(b, "Left", 0.66, 4.2 + 0.04 * c, -0.12, { 1, 0.1, -0.2 }, { 0, 0, 34 })
		end,
	},
	-- a pistoleira do Posto: roda a bomba no dedo, para a frente e para trás, assopra a ponta e guarda na cintura
	Idle = function(b: Body, u: number)
		local out, blow = during(u, 0.08, 0.86, 0.07), during(u, 0.5, 0.76, 0.055)
		local spin = 720 * (smooth((u - 0.15) / 0.16) - smooth((u - 0.33) / 0.16))
		local w, breath = math.sin(TAU * u), math.sin(4 * TAU * u)
		local puff = during(u, 0.58, 0.63, 0.02) + during(u, 0.66, 0.71, 0.02)
		local swing = math.sin(TAU * 2 * math.clamp((u - 0.15) / 0.34, 0, 1)) * out * (1 - blow)
		b.pose.Root = { 0, -8 * out + 26 * blow, 3 * w, 0.07 * w, -0.03 + 0.008 * breath - 0.03 * math.abs(swing), 0 }
		b.pose.Waist = { 3 + 1.5 * breath + 3 * blow - 6 * puff, -6 * out + 14 * blow, -3 * w }
		b.pose.Neck = { 1 - 7 * out * (1 - blow) + 12 * blow - 12 * puff, -14 * out - 20 * blow + track(u, { { 0, 0 }, { 0.03, 24 }, { 0.08, 24 }, { 0.14, 0 }, { 0.86, 0 }, { 0.92, 26 }, { 0.97, 26 }, { 1, 0 } }), 8 * out * (1 - blow) + 3 * swing }
		stand(b, { 0.58, -b.toe, 0, 22 }, { 0.58, -b.toe - 0.06, 0, 24 })
		-- na cintura; na frente, rodando; em pé, com o bico na boca
		local x, y, z = mix(mix(1.36, 1.02, out), 0.24, blow), mix(mix(1.5, 1.86, out), 1.5, blow), mix(mix(-0.24, -0.92, out), -0.96, blow)
		hold(b, "Right", x, y, z, { mix(1, 0.5, blow), -0.8, 0.5 }, point(mix(mix(-20, 12, out), 88, blow) + spin, mix(-6, 8, out) * (1 - blow)), b.tool)
		touch(b, "Left", 1.0, 1.7 + 0.02 * breath, -0.16, { 1, 0.3, 0.4 }, { 0, 0, 20 })
	end,
	-- o passo de caminhão: aberto, pesado, os ombros balançando e os punhos fechados
	Walk = {
		Loops = 2, Step = 1.05, Duty = 0.46, Lift = 0.24, Land = 8, Off = -20, Air = 8, Out = 20, Track = 1.22, High = -0.05, Bounce = 0.07, Lean = -3, Head = 3, Nod = -6, Look = 26, Sway = 12, Side = 0.13, Twist = 17,
		Arms = function(b: Body, _: number, m: number, c: number)
			hold(b, "Right", 1.5, 1.62 + 0.05 * m, -0.26 + 0.44 * c, { 1, -0.1, 0.4 }, point(-4 + 12 * c, -8 - 6 * m), b.tool)
			arm(b, "Left", { 6 + 34 * c, 34, 44 }, { 0, 0, 0 })
		end,
	},
	-- a corrida de trator: joelho aberto, sola inteira batendo no chão e a mangueira rodando em cima da cabeça, feito laço
	Run = {
		Loops = 2, Step = 1.75, Duty = 0.18, Lift = 0.8, Land = 20, Off = -22, Air = 16, Out = 20, Track = 1.36, High = -0.06, Bounce = 0.24, Lean = -13, Head = 9, Nod = -12, Look = 10, Sway = 15, Side = 0.17, Twist = 12, Pump = -8,
		Arms = function(b: Body, _: number, m: number, c: number)
			-- a bomba gira em volta do braço, tombada para fora: passa por cima da cabeça e não encosta nela. (O eixo dá a volta; a mão não se torce)
			local lap = 360 * b.lap
			local cone = mul(turn({ 0, lap, 0 }), mul(turn({ 80, 0, 0 }), turn({ 0, -lap, 0 })))
			hold(b, "Right", 1.66 + 0.07 * cos(lap), 3.34 + 0.07 * cos(lap), -0.06 + 0.1 * sin(lap), { 1, -0.5, 0.3 }, mul(turn({ -8, 0, -62 }), cone), b.tool)
			arm(b, "Left", { 20 + 46 * c, 30, 82 - 10 * m }, { 0, 0, 0 })
		end,
	},
	-- bate os dois pés no chão e aponta a bomba de braço esticado
	Alert = function(b: Body, u: number)
		local up, aimed = hop(u, 0.24, 0.2), smooth((u - 0.4) / 0.16)
		local thud = hop(u, 0.5, 0.1)
		local n = math.sin(4 * TAU * u) * aimed
		b.pose.Root = { 0, 22 * aimed, 0, 0, 0.42 * up - 0.12 * during(u, 0, 0.12, 0.05) - 0.16 * thud - 0.06 * aimed - 0.03, 0 }
		b.pose.Waist, b.pose.Neck = { 10 * up - 10 * thud - 3 * aimed, 10 * aimed, 0 }, { 10 * up - 4 * aimed, -30 * aimed, 6 * n }
		step(b, "Right", 0.5 + 0.26 * up + 0.12 * aimed, 0.6 * up * b.tall, -0.14 * aimed, 10 * up, 18 + 10 * up, 0)
		step(b, "Left", -0.5 - 0.26 * up - 0.12 * aimed, 0.6 * up * b.tall, 0.14 * aimed, 10 * up, 18 + 10 * up, 0)
		local x, y, z, lift = keys(u, { { 0, 1.36, 1.6, -0.3, -20 }, { 0.26, 1.7, 3.1, -0.1, 80 }, { 0.54, 0.74, 2.62, -1.1, -4 }, { 0.62, 0.74, 2.72, -1.04, 12 }, { 0.8, 0.74, 2.62, -1.1, 0 }, { 1, 0.74, 2.62, -1.1, 0 } })
		hold(b, "Right", x, y, z, { 1, -0.5, 0.3 }, point(lift + 2 * n, 0), b.tool)
		touch(b, "Left", mix(1.7, 1.02, aimed), mix(1.7, 2.9, up) * (1 - aimed) + 1.72 * aimed, -0.16, { 1, 0.3, 0.4 }, { 0, 0, 20 })
	end,
	-- a chicotada: do alto das costas para o chão, com o corpo inteiro
	SwingA = function(b: Body, u: number)
		local hit, off = smooth(u / 0.18), smooth((u - 0.5) / 0.5)
		local k = hit * (1 - off)
		b.pose.Root = { -12 * k, 10 * (1 - k), 0, 0, -0.05 - 0.2 * k, -0.12 * k }
		b.pose.Waist, b.pose.Neck = { mix(18, -30, hit) * (1 - off), -8 * (1 - k), 0 }, { mix(-6, 20, k), 0, 0 }
		step(b, "Right", 0.56, 0, 0.1 - 0.5 * k, 0, 18, 0)
		step(b, "Left", -0.56, 0, -0.1 + 0.4 * k, -20 * k, 22, 0)
		local x, y, z, lift = keys(u, { { 0, 0.98, 3.4, 0.1, 140 }, { 0.18, 0.5, 2.36, -1.34, 0 }, { 0.36, 0.54, 1.84, -1.2, -28 }, { 0.5, 0.56, 1.9, -1.16, -22 }, { 1, 1.3, 1.7, -0.4, -10 } })
		hold(b, "Right", x, y, z, { 1, -0.3, 0.3 }, point(lift, 4), b.tool)
		touch(b, "Left", mix(1.3, 1.5, k), mix(2.4, 2.0, k), mix(-0.6, 0.5, k), { 1, -0.3, 0.5 })
	end,
	-- a costas de mão: sai do outro ombro e varre para fora, com a mangueira indo atrás
	SwingB = function(b: Body, u: number)
		local off = smooth((u - 0.55) / 0.45)
		local far = track(u, { { 0, 1 }, { 0.18, -0.06 }, { 0.42, -1 }, { 0.55, -1 }, { 1, 0 } })
		b.pose.Root = { 0, 26 * far, -4 * far, 0, -0.1 * (1 - off) - 0.03, -0.1 * (1 - off) }
		b.pose.Waist, b.pose.Neck = { -4 * (1 - off), 30 * far, 0 }, { 5, -40 * far, 0 }
		stand(b, { 0.66, -b.toe - 0.2 * (1 - off), 0, 22 }, { 0.62, -b.toe + 0.24 * (1 - off), -14 * (1 - off), 26 })
		local x, y, z, side, lift = keys(u, { { 0, -0.36, 2.76, -0.98, 96, 20 }, { 0.18, 0.62, 2.5, -1.3, 4, 0 }, { 0.42, 1.66, 2.5, -0.62, -82, 6 }, { 0.55, 1.68, 2.46, -0.56, -88, 6 }, { 1, 1.36, 1.6, -0.3, -8, -18 } })
		hold(b, "Right", x, y, z, { 1, -0.6, 0.3 }, point(lift, side), b.tool)
		touch(b, "Left", mix(1.0, 1.5, 1 - off), mix(1.72, 2.1, 1 - off), mix(-0.16, 0.3, 1 - off), { 1, 0, 0.5 }, { 0, 0, 20 })
	end,
	-- levou uma: encolhe feito mola, sacode a cabeça e não sai do lugar
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.5 }, { 0.2, 1 }, { 0.7, 0.4 }, { 1, 0 } })
		local shake = math.sin(3 * TAU * u) * k
		b.pose.Root = { 4 * k, 12 * k, 0, 0, -0.03 - 0.26 * k, 0.08 * k }
		b.pose.Waist, b.pose.Neck = { -14 * k, 10 * k, 5 * shake }, { 18 * k, -10 * k + 26 * shake, 12 * shake }
		stand(b, { 0.7, -b.toe + 0.06, 0, 30 }, { 0.7, -b.toe + 0.06, 0, 30 })
		hold(b, "Right", mix(1.36, 1.2, k), mix(1.6, 2.7, k), mix(-0.3, -0.72, k), { 1, -0.2, 0.3 }, point(mix(-16, 70, k), -30 * k), b.tool)
		touch(b, "Left", mix(1.3, 0.9, k), mix(1.7, 2.84, k), mix(-0.2, -0.74, k), { 1, -0.2, 0.2 })
	end,
	-- levanta num tranco e bate uma luva na outra
	Up = { { 0, 0 }, { 0.12, 0 }, { 0.6, 1.05 }, { 0.8, 1 } },
	UpHop = 0.3, UpTime = 0.6,
	UpHold = function(b: Body, u: number)
		local k = smooth((u - 0.1) / 0.7)
		hold(b, "Right", mix(1.24, 1.3, k), mix(0.86, 1.6, k), mix(-0.6, -0.4, k), { 1, -0.1, 0.5 }, point(12, -34 * (1 - k)), b.tool)
	end,
	Dust = function(b: Body, k: number, n: number)
		b.pose.Waist, b.pose.Neck = { -4 * k, 0, 4 * n * k }, { -8 * k, 0, -6 * n * k }
		hold(b, "Right", 0.4 + 0.3 * n, 1.9 + 0.1 * n, -1.02, { 1, -0.4, 0.3 }, point(56, 24), b.tool)
		touch(b, "Left", 0.34 + 0.34 * n, 1.9 - 0.1 * n, -1.0, { 1, -0.4, 0.3 }, { 0, 0, 24 })
	end,
	-- bufando feito touro: as luvas nos joelhos, a cabeça baixa; passa o braço na testa
	Tired = function(b: Body, u: number)
		local puff, wipe = math.sin(2 * TAU * u), during(u, 0.4, 0.92, 0.18)
		local s = track(u, { { 0.42, 0 }, { 0.56, 0 }, { 0.76, 1 }, { 1, 1 } })
		b.pose.Root = { -12, 0, 0, 0, -0.2 + 0.03 * puff, 0.2 }
		b.pose.Waist = { -30 + 9 * puff + 12 * wipe, 6 * wipe, 0 }
		b.pose.Neck = { 26 - 14 * puff + 2 * wipe, 12 * wipe, 0 }
		stand(b, { 0.74, -b.toe + 0.1, 0, 30 }, { 0.74, -b.toe + 0.1, 0, 30 })
		hold(b, "Right", 1.0, 1.22 + 0.02 * puff, -0.62, { 1, 0.5, 0.5 }, point(-10, -26), b.tool)
		local x, y, z = spot(b, "Left", mix(0.02, 0.66, s), 3.92, -0.98 + 0.26 * s)
		hand(b, "Left", mix(1.02, x, wipe) + 0.3 * bell(wipe), mix(1.18 + 0.02 * puff, y, wipe), mix(-0.6, z, wipe) - 0.3 * bell(wipe), { 1, mix(0.2, -0.5, wipe), mix(1, 0.3, wipe) }, { 20 * (1 - wipe), 0, 20 * wipe })
	end,
	-- a dança do sumô: uma pisada de cada lado, com os punhos no alto, e um soco no ar para fechar
	Gloat = function(b: Body, u: number)
		local on = during(u, 0, 0.99, 0.1)
		local beat = math.sin(2 * TAU * math.clamp(u / 0.8, 0, 1)) * on -- + = a direita no ar
		local r, l, punch = math.max(0, beat), math.max(0, -beat), during(u, 0.8, 0.98, 0.07)
		b.pose.Root = { 0, 0, 13 * (r - l), -0.16 * (r - l), -0.03 - 0.1 * on + 0.08 * (r + l) + 0.12 * punch, 0 }
		b.pose.Waist, b.pose.Neck = { 6 * punch - 4, 0, -10 * (r - l) }, { 8 * punch, 0, 9 * (r - l) }
		step(b, "Right", 0.66 + 0.24 * r, 0.62 * r * b.tall, -0.1, 0, 26, 0)
		step(b, "Left", -0.66 - 0.24 * l, 0.62 * l * b.tall, -0.1, 0, 26, 0)
		hold(b, "Right", mix(1.36, 1.5, on), mix(1.6, 3.0 + 0.3 * l, on) + 0.3 * punch, mix(-0.3, -0.34, on), { 1, -0.4, 0.2 }, point(mix(-16, 84, on), -24 * on), b.tool)
		touch(b, "Left", mix(1.3, 1.5, on), mix(1.7, 3.0 + 0.3 * r, on), -0.3, { 1, -0.4, 0.2 }, { 0, 0, 0 })
	end,
}

-- SEU PLANTÃO: acorda, cochila e protege o café. Ombro a 3,18, a boca a 3,82 e o meio da cabeça a 4,3 do chão; a caneca fica meio stud para dentro da mão
local CUP = { -90, 0, 0 } -- o quadro da caneca na mão esquerda (como o Tool, na direita)
-- a mão da caneca em (x, y, z), com ela em pé (`tip` = quanto vira para a boca dele, `side` = para dentro)
local function mug(b: Body, x: number, y: number, z: number, tip: number, side: number, pole: V?)
	hold(b, "Left", x, y, z, pole or { 1, -0.6, 0.4 }, turn({ tip, 0, side }), CUP)
end
local SAVED = { 2.1, 3.05, 0.05 } -- sentado no chão, a caneca salva: de braço aberto, longe do rosto
STYLES.Plantao = {
	Times = { Idle = 6, Tired = 1.3 }, Counts = { Idle = 110 },
	Sit = {
		Root = { 14, 0, 0, 0, -1.5, 0.3 }, Waist = { 2, 0, 0 }, R = { 0.72, 0.06, -1.84, 42, 26 }, L = { 0.66, 0.06, -1.92, 34, 16 }, Hands = { 1.2, 0.5, 0.3 },
		Hold = function(b: Body, a: number, c: number) -- caiu, mas salvou o café
			b.pose.Neck[3] -= 18 * math.max(0, a) -- a cabeça tonta balança pouco para o lado da caneca: quase encosta e volta
			mug(b, SAVED[1], SAVED[2] + 0.05 * c, SAVED[3] - 0.08 * a, 6 * c, -8 * a)
			hold(b, "Right", 1.34, 0.42, -0.3, { 1, 0.2, 0.7 }, point(3, -24), b.tool)
		end,
	},
	FallHold = function(b: Body, k: number)
		local x, y, z = keys(k, { { 0, 1.0, 2.4, -0.86 }, { 0.36, 1.95, 3.3, -0.5 }, { 0.72, 2.1, 2.7, -0.1 }, { 1, SAVED[1], SAVED[2] + 0.05, SAVED[3] } })
		mug(b, x, y, z, 26 * bell(math.min(1, k * 1.2)), 0)
	end,
	-- espreguiça, dá um gole e cochila em pé: a cabeça cai, cai, cai... e ele acorda num tranco
	Idle = function(b: Body, u: number)
		local yawn, sip = during(u, 0.03, 0.27, 0.07), during(u, 0.29, 0.49, 0.06)
		local doze = smooth((u - 0.52) / 0.34) * (1 - smooth((u - 0.872) / 0.026))
		local drop = track(u, { { 0.52, 0 }, { 0.6, 0.42 }, { 0.65, 0.24 }, { 0.73, 0.72 }, { 0.77, 0.56 }, { 0.862, 1.1 }, { 0.872, 1.1 }, { 0.9, -0.34 }, { 0.95, 0.06 }, { 1, 0 } })
		local jolt, shake = hop(u, 0.905, 0.045), math.sin(TAU * (u - 0.9) / 0.034) * during(u, 0.9, 0.985, 0.03)
		local w, breath, snore = math.sin(TAU * u), math.sin(5 * TAU * u), math.sin(TAU * (u - 0.52) / 0.115) * doze
		b.pose.Root = { -7 * doze, 4 * yawn, 2 * w + 5 * doze, 0.04 * w + 0.05 * doze, -0.03 + 0.03 * yawn - 0.13 * doze + 0.1 * jolt, 0.02 * doze }
		b.pose.Waist = { 3 + 1.5 * breath + 11 * yawn + 3 * sip - 13 * doze + 10 * jolt, 6 * yawn, -4 * yawn - 4 * doze }
		b.pose.Neck = { -3 + 17 * yawn + 14 * sip - 40 * drop + 2 * snore, -8 * yawn + 30 * shake, 3 * w + 9 * yawn + 15 * doze }
		stand(b, { 0.42, -b.toe, -8 * yawn, 14 }, { 0.42, -b.toe - 0.08, -8 * yawn, 16 })
		-- o controle espreguiça lá no alto; depois vai escorregando da mão
		local x, y, z = mix(1.22, 1.5, yawn), 2.02 + 1.92 * yawn - 0.3 * doze + 0.5 * jolt, mix(-0.42, 0.06, yawn) - 0.06 * doze
		hold(b, "Right", x, y, z, { 1, mix(-0.3, 0.2, yawn), 0.6 }, point(mix(-22 - 22 * doze + 60 * jolt, 104, yawn), mix(-6, -20, yawn)), b.tool)
		-- a caneca: até a boca no gole; no cochilo ela vai virando
		mug(b, mix(1.02, 0.5, sip) - 0.02 * doze, 2.36 + 1.24 * sip + 0.05 * breath * (1 - sip) - 0.16 * doze + 0.62 * jolt - 0.1 * yawn, mix(-0.88, -1.1, sip) + 0.1 * yawn, 52 * sip - 30 * doze - 8 * jolt, 8 * snore)
	end,
	-- sonâmbulo: a pantufa arrasta, a bota bate, a cabeça pende e o controle vai pendurado
	Walk = {
		Loops = 2, Step = 1.05, Duty = 0.47, Lift = 0.2, Land = 4, Off = -14, Air = 4, Out = 15, Track = 1.02, High = -0.07, Bounce = 0.035, Lean = -7, Head = -12, Nod = 9, Look = 7, Sway = 8, Side = 0.11, Twist = 7,
		Vary = function(g: any, u: number)
			g.Lift = if u < 0.5 then 0.27 else 0.1
		end,
		Arms = function(b: Body, _: number, m: number, c: number)
			hold(b, "Right", 1.24, 1.8, -0.14 + 0.26 * c, { 1, -0.1, 0.4 }, point(-26 + 13 * c, -10 - 6 * m), b.tool)
			mug(b, 1.02, 2.3 + 0.06 * m, -0.9, 5 * c, 7 * m)
		end,
	},
	-- acordando no meio da corrida: um passo leve, um pesado, e a cada dois ele tropeça, vai de cara e se salva; o café, sempre em pé
	Run = {
		Loops = 2, Step = 2.0, Duty = 0.22, Lift = 0.6, Land = 10, Off = -38, Air = -26, Out = 12, Track = 0.95, High = -0.04, Bounce = 0.2, Lean = -14, Head = 8, Nod = 9, Look = 0, Sway = 9, Side = 0.12, Twist = 13, Pump = -4,
		Vary = function(g: any, u: number, lap: number)
			local trip = during(lap, 0.44, 0.9, 0.17)
			g.Lift = if u < 0.5 then 0.42 else 0.82
			g.Lean, g.Head, g.High, g.Sway = -14 - 24 * trip, 8 + 20 * trip, -0.04 - 0.12 * trip, 9 + 7 * trip
		end,
		Arms = function(b: Body, _: number, m: number, c: number)
			local trip = during(b.lap, 0.44, 0.9, 0.17)
			hold(b, "Right", 1.5 - 0.1 * trip, 3.5 + 0.1 * m - 0.5 * trip, -0.1 + 0.2 * c - 0.62 * trip, { 1, -0.3, 0.4 }, point(76 + 16 * c - 42 * trip, -16 + 10 * m, 180), b.tool)
			mug(b, 1.36 + 0.12 * trip, 2.72 - 0.14 * m + 0.5 * trip, -0.86 - 0.12 * c - 0.1 * trip, 10 * c - 12 * trip, 9 * m)
		end,
	},
	-- acordou! O pulo com o fone voando, e ele aperta o controle na direção do ladrão: clique, clique, não desliga
	Alert = function(b: Body, u: number)
		local up, aimed = hop(u, 0.23, 0.21), smooth((u - 0.4) / 0.18)
		local click = hop(u, 0.68, 0.07) + hop(u, 0.86, 0.07)
		b.pose.Root = { 0, 20 * aimed, 0, 0, 0.44 * up - 0.12 * during(u, 0, 0.12, 0.05) - 0.12 * aimed - 0.03, 0 }
		b.pose.Waist, b.pose.Neck = { 14 * up - 6 * aimed, 12 * aimed, 0 }, { 16 * up + 2 * aimed - 4 * click, -30 * aimed, 9 * aimed * (1 - click) }
		step(b, "Right", 0.42 + 0.34 * up, 0.62 * up * b.tall, -0.3 * aimed, 14 * up, 16 + 14 * up, 0)
		step(b, "Left", -0.44 - 0.34 * up, 0.62 * up * b.tall, 0.3 * aimed, 14 * up, 18 + 14 * up, 0)
		local x, y, z, lift = keys(u, { { 0, 1.22, 2.0, -0.4, -30 }, { 0.24, 1.6, 3.7, -0.1, 84 }, { 0.58, 0.62, 3.0, -1.3, 2 }, { 1, 0.62, 3.0, -1.3, 2 } })
		hold(b, "Right", x, y + 0.08 * click, z - 0.12 * click, { 1, -0.6, 0.3 }, point(lift - 7 * click, 0), b.tool)
		mug(b, mix(1.04, 1.4, up), 2.4 + 1.1 * up, mix(-0.88, -0.5, up), -14 * up, 0)
	end,
	-- a controlada: de cima para baixo, feito chinelo em barata
	SwingA = function(b: Body, u: number)
		local hit, off = smooth(u / 0.18), smooth((u - 0.48) / 0.52)
		local k = hit * (1 - off)
		b.pose.Root = { -10 * k, 14 * (1 - off), 0, 0, -0.05 - 0.14 * k, -0.24 * k }
		b.pose.Waist, b.pose.Neck = { mix(16, -24, hit) * (1 - off), mix(-14, 14, hit) * (1 - off), 0 }, { mix(-6, 16, k), -14 * (1 - off), 0 }
		step(b, "Right", 0.4, 0, 0.1 - 0.62 * k, 0, 10, 0)
		step(b, "Left", -0.44, 0, -0.06 + 0.4 * k, -24 * k, 20, 0)
		local x, y, z, lift = keys(u, { { 0, 1.02, 4.0, 0.16, 138 }, { 0.18, 0.5, 3.0, -1.56, 2 }, { 0.34, 0.5, 2.5, -1.5, -22 }, { 0.48, 0.52, 2.56, -1.44, -16 }, { 1, 1.22, 2.05, -0.44, -20 } })
		hold(b, "Right", x, y, z, { 1, -0.4, 0.3 }, point(lift, 2), b.tool)
		mug(b, mix(1.1, 1.5, k), mix(2.4, 2.8, k), mix(-0.86, 0.1, k), 0, -10 * k)
	end,
	-- a de lado: roda o corpo todo no pé da pantufa, com a caneca indo do outro lado para não derramar
	SwingB = function(b: Body, u: number)
		local off = smooth((u - 0.56) / 0.44)
		local far = track(u, { { 0, -1 }, { 0.18, 0.14 }, { 0.42, 1 }, { 0.56, 1 }, { 1, 0 } })
		b.pose.Root = { 0, 40 * far, 3 * far, 0, -0.08 * (1 - off) - 0.03, -0.06 * (1 - off) }
		b.pose.Waist, b.pose.Neck = { -6 * (1 - off), 34 * far, 0 }, { 6, -58 * far, 8 * (1 - off) }
		step(b, "Right", 0.42, 0, -0.16 * (1 - off), -16 * math.max(0, far), 12, 20 * far)
		step(b, "Left", -0.46, 0, 0.16 * (1 - off), -16 * math.max(0, -far), 16, 14 * far)
		local x, y, z, side = keys(u, { { 0, 1.5, 3.3, 0.1, -104 }, { 0.18, 0.56, 3.0, -1.4, -4 }, { 0.42, -0.42, 2.8, -1.12, 76 }, { 0.56, -0.44, 2.8, -1.08, 82 }, { 1, 1.22, 2.05, -0.44, -6 } })
		hold(b, "Right", x, y, z, { 1, -0.6, 0.3 }, point(mix(8, -20, off), side), b.tool)
		mug(b, mix(1.04, 1.44, 1 - off), mix(2.4, 2.86, 1 - off), mix(-0.86, 0.36 * far - 0.3, 1 - off), 0, -12 * (1 - off))
	end,
	-- levou uma: roda, a caneca vai lá no alto e ele olha para ela, não para quem bateu
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.42 }, { 0.2, 1 }, { 0.6, 0.6 }, { 1, 0 } })
		b.pose.Root = { 6 * k, -14 * k, -9 * k, 0.06 * k, -0.03 - 0.1 * k, 0.12 * k }
		b.pose.Waist, b.pose.Neck = { 12 * k, -12 * k, -12 * k }, { 16 * k, 34 * k, -8 * k }
		step(b, "Right", 0.42, 0, 0.12 * k, 0, 14, 0)
		step(b, "Left", -0.44 - 0.14 * k, 0.44 * k, -0.2 * k, 14 * k, 18, 0)
		hold(b, "Right", mix(1.22, 1.62, k), mix(2.05, 2.5, k), mix(-0.44, -0.3, k), { 1, -0.3, 0.4 }, point(mix(-20, 40, k), mix(-6, -50, k)), b.tool)
		mug(b, mix(1.04, 1.36, k), mix(2.4, 3.72, k), mix(-0.86, -0.66, k), -24 * k, 16 * k)
	end,
	-- levanta com a caneca na frente, reta, e confere se sobrou café
	Up = { { 0, 0 }, { 0.16, 0 }, { 0.4, 0.34 }, { 0.5, 0.28 }, { 0.84, 1 } },
	UpHop = 0, UpTime = 0.72,
	UpHold = function(b: Body, u: number)
		local k = smooth((u - 0.08) / 0.8)
		mug(b, mix(SAVED[1], 1.04, k), mix(SAVED[2] + 0.05, 2.4, k) + 0.25 * bell(k), mix(SAVED[3], -0.86, k), 0, 0)
		hold(b, "Right", mix(1.34, 1.22, k), mix(0.42, 2.02, k), mix(-0.3, -0.42, k), { 1, mix(0.2, -0.3, k), 0.7 }, point(mix(3, -20, k), mix(-24, -6, k)), b.tool)
	end,
	Dust = function(b: Body, k: number, n: number)
		b.pose.Waist, b.pose.Neck = { -6 * k, 8 * k, 0 }, { -16 * k, 16 * k, -6 * k }
		mug(b, 1.0, 2.96 + 0.05 * n, -1.02, 14, 0)
		hold(b, "Right", 1.22, 2.02, -0.42, { 1, -0.3, 0.6 }, point(-20, -6), b.tool)
	end,
	-- bufando, com a mão do controle no joelho, e vira o resto do café para aguentar
	Tired = function(b: Body, u: number)
		local puff, gulp = math.sin(2 * TAU * u), during(u, 0.4, 0.94, 0.2)
		b.pose.Root = { -9, 0, 3, 0.05, -0.18 + 0.02 * puff, 0.22 }
		b.pose.Waist = { -24 + 7 * puff + 13 * gulp, 5 * gulp, -3 }
		b.pose.Neck = { 12 - 11 * puff * (1 - gulp) + 14 * gulp, 5 * gulp, 4 }
		stand(b, { 0.5, -b.toe + 0.12, 0, 18 }, { 0.52, -b.toe - 0.02, 0, 22 })
		hold(b, "Right", 0.98, 1.62 + 0.02 * puff, -0.72, { 1, 0.4, 0.5 }, point(-8, -16), b.tool)
		mug(b, mix(1.12, 0.52, gulp) + 0.22 * bell(gulp), mix(1.96 + 0.04 * puff, 3.34, gulp), mix(-0.86, -1.48, gulp), 48 * gulp - 6 * (1 - gulp), 0)
	end,
	-- aponta para o caído, clique: desligou. Brinda com o café e bebe
	Gloat = function(b: Body, u: number)
		local off, cheer, sip = during(u, 0, 0.42, 0.1), during(u, 0.4, 0.74, 0.09), during(u, 0.72, 0.99, 0.09)
		local click = hop(u, 0.22, 0.06) + hop(u, 0.36, 0.05)
		local bob = math.abs(math.sin(TAU * (u - 0.4) / 0.2)) * cheer
		b.pose.Root = { 0, 10 * off, -4 * cheer, 0, -0.03 + 0.07 * bob, 0 }
		b.pose.Waist, b.pose.Neck = { -12 * off + 10 * cheer + 5 * sip, 10 * off - 8 * cheer, 0 }, { -10 * off + 12 * cheer + 12 * sip - 4 * click, -16 * off + 12 * cheer, 10 * off - 8 * cheer }
		stand(b, { 0.44, -b.toe - 0.2 * off, -22 * bob, 14 }, { 0.44, -b.toe, -22 * bob, 16 })
		local x, y, z, lift = 1.22 - 0.56 * off + 0.1 * cheer, 2.02 + 0.66 * off + 0.1 * cheer, -0.42 - 0.84 * off + 0.1 * cheer, -20 - 14 * off
		hold(b, "Right", x, y + 0.08 * click, z - 0.12 * click, { 1, -0.4, 0.5 }, point(lift - 8 * click, -6 + 6 * off), b.tool)
		mug(b, 1.04 + 0.3 * cheer - 0.54 * sip, 2.4 + (1.62 + 0.12 * bob) * cheer + 1.2 * sip, -0.86 + 0.2 * cheer - 0.24 * sip, 50 * sip - 6 * cheer, -6 * cheer)
	end,
	-- sai pela porta dos fundos: empurra com o ombro, a porta cede, ele vai de cara, o café pula e aí ele acorda
	Arrive = function(b: Body, u: number)
		local push, trip = 1 - smooth((u - 0.2) / 0.16), during(u, 0.2, 0.74, 0.17)
		local bang, wake = hop(u, 0.17, 0.06), smooth((u - 0.7) / 0.18)
		local yaw = -58 * push
		local shake = math.sin(TAU * (u - 0.74) / 0.13) * during(u, 0.72, 1.02, 0.08)
		b.pose.Root = { -8 * push - 22 * trip, yaw, 9 * push, 0, -0.05 - 0.1 * push - 0.2 * trip, -0.18 * push - 0.16 * trip + 0.1 * bang }
		b.pose.Waist = { -8 * push - 26 * trip + 6 * bang, -8 * push + 10 * math.sin(TAU * u) * trip, 12 * push }
		b.pose.Neck = { -14 * push + 26 * trip + 4 * wake, 50 * push + 26 * shake, 10 * push }
		-- os pés: finca um atrás para empurrar; depois dois passinhos catando cavaco
		local r, l = during(u, 0.24, 0.48, 0.1), during(u, 0.44, 0.7, 0.1)
		step(b, "Right", mix(0.36, 0.42, smooth(u / 0.5)), 0.42 * r, keys(u, { { 0, 0.52 }, { 0.22, 0.56 }, { 0.48, -0.62 }, { 0.7, -0.5 }, { 0.9, -0.08 }, { 1, 0 } }), -30 * push - 20 * r, 12, yaw * 0.7)
		step(b, "Left", -0.42, 0.42 * l, keys(u, { { 0, -0.5 }, { 0.3, -0.4 }, { 0.46, 0.66 }, { 0.72, -0.1 }, { 1, 0 } }), -26 * during(u, 0.36, 0.6, 0.08), 16, yaw * 0.7)
		local x, y, z, lift, side = keys(u, { { 0, 1.0, 2.5, -0.5, 60, 20 }, { 0.2, 1.0, 2.6, -0.5, 66, 20 }, { 0.42, 1.56, 3.3, -0.3, 60, -40 }, { 0.62, 1.5, 2.9, -0.9, 20, -20 }, { 1, 1.22, 2.05, -0.44, -20, -6 } })
		hold(b, "Right", x, y, z, { 1, -0.4, 0.5 }, point(lift, side), b.tool)
		local mx, my, mz, tip = keys(u, { { 0, 0.94, 2.5, -0.9, 0 }, { 0.18, 0.9, 2.5, -0.9, -6 }, { 0.44, 1.14, 3.1, -1.5, -46 }, { 0.62, 1.1, 3.3, -1.3, -20 }, { 0.84, 1.02, 2.5, -0.94, 6 }, { 1, 1.04, 2.4, -0.86, 0 } })
		mug(b, mx, my, mz, tip, 0)
	end,
	-- o fone pula no susto e no tropeço
	Hat = {
		Alert = function(u: number): (number, number)
			local up = hop(u, 0.34, 0.22)
			return 0.36 * up, 16 * up
		end,
		Run = function(u: number): (number, number)
			local up = hop(u, 0.66, 0.16)
			return 0.12 * up, -8 * up
		end,
		Arrive = function(u: number): (number, number)
			local up = hop(u, 0.34, 0.16)
			return 0.2 * up, -14 * up
		end,
	},
}

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local GAITS = { Walk = true, Run = true }
-- o tempo (s; nos andares, o de uma passada), quantos quadros (nos andares, os do beats), quem ganha, a entrada e a saída (s) e se é laço. O tempo e os quadros
-- de um clipe podem ser só da pessoa (Times e Counts)
local PLAN: { [string]: { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean? } } = {
	Idle = { Length = 5, Count = 72, Priority = IDLE, In = 0.3, Out = 0.25, Looped = true },
	Walk = { Length = 1, Count = 0, Priority = MOVE, In = 0.2, Out = 0.2, Looped = true },
	Run = { Length = 1, Count = 0, Priority = MOVE, In = 0.12, Out = 0.2, Looped = true },
	Alert = { Length = 0.55, Count = 16, Priority = ACT, In = 0.05, Out = 0.15 },
	SwingA = { Length = 0.5, Count = 20, Priority = ACT, In = 0.03, Out = 0.15 },
	SwingB = { Length = 0.5, Count = 20, Priority = ACT, In = 0.03, Out = 0.15 },
	Hit = { Length = 0.35, Count = 9, Priority = HURT, In = 0.04, Out = 0.14 },
	Up = { Length = 0.9, Count = 20, Priority = HURT, In = 0.08, Out = 0.2 },
	Tired = { Length = 1.2, Count = 24, Priority = ACT, In = 0.2, Out = 0.2, Looped = true },
	Gloat = { Length = 1.6, Count = 30, Priority = ACT, In = 0.12, Out = 0.25 },
	Panic = { Length = 1.6, Count = 80, Priority = ACT, In = 0.08, Out = 0.25, Looped = true },
	Shout = { Length = 1.1, Count = 30, Priority = ACT, In = 0.08, Out = 0.2 },
	Arrive = { Length = 0.9, Count = 28, Priority = ACT, In = 0.03, Out = 0.12 },
}
local FALL, SPIN = Rig.FallTime, 1.6 -- a queda e uma volta da cabeça tonta (s)
StaffClips.Kinds = { Fall = true } :: { [string]: boolean }
for kind in PLAN do
	StaffClips.Kinds[kind] = true
end

function StaffClips.Has(id: string, kind: string): boolean
	local style = STYLES[id]
	return style ~= nil and StaffClips.Kinds[kind] == true and (kind == "Fall" or style[kind] ~= nil)
end

function StaffClips.Name(id: string, kind: string): string
	return "Seg" .. id .. kind
end

-- levanta (até UpTime) e se limpa: k = a mão na roupa, n = o tapa
local function rise(style: any): Fn
	local up, last = Rig.getUp(style.Sit, style.Up, style.UpHop), style.UpTime
	return function(b: Body, u: number)
		up(b, math.min(1, u / last))
		if style.UpHold then -- a arma no lugar enquanto ele sobe
			style.UpHold(b, math.min(1, u / last))
		end
		local k = during(u, last - 0.1, 1.06, 0.1)
		if k > 0 then
			local from = b.pose
			b.pose = table.clone(from)
			style.Dust(b, k, math.abs(math.sin(TAU * (u - last) / (1 - last))))
			local to = b.pose
			b.pose = from
			Rig.blend(b, to, k)
		end
	end
end

function StaffClips.Register(clips: { [string]: any }, look: any, pause: (() -> ())?)
	local made: { any } = {}
	local function add(id: string, kind: string, clip: any)
		clips[StaffClips.Name(id, kind)] = clip
		table.insert(made, clip)
	end
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		local function new(): Body
			return Rig.New(person)
		end
		for kind, p in PLAN do
			local it = style[kind]
			if not it then
				continue
			end
			local fn: Fn, times: V?, plan: any = it, nil, table.clone(p)
			plan.Length = if style.Times and style.Times[kind] then style.Times[kind] else p.Length
			plan.Count = if style.Counts and style.Counts[kind] then style.Counts[kind] else p.Count
			if GAITS[kind] then
				fn = function(b: Body, loop: number)
					b.lap = loop -- para o que dá uma volta no laço inteiro, e não a cada passada
					local g = it
					if it.Vary then -- quem manca ou tropeça: os números mudam no caminho (menos os do chão: Loops, Step e Duty)
						g = table.clone(it)
						it.Vary(g, loop * it.Loops % 1, loop)
					end
					Rig.gait(g)(b, loop)
				end
				times, plan.Loops = Rig.beats(it), it.Loops
			elseif kind == "Up" then
				fn = rise(style)
			end
			add(person.Id, kind, Rig.Lazy(new, plan, fn, times))
		end
		-- a queda e uma volta do tonto, onde ele espera
		local whole, times = FALL + SPIN, {}
		for k = 0, 12 do
			table.insert(times, FALL * k / 12 / whole)
		end
		for k = 1, 14 do
			table.insert(times, (FALL + SPIN * k / 14) / whole)
		end
		local tumble = Rig.tumble(style.Sit, SPIN)
		local function fall(b: Body, u: number)
			tumble(b, u)
			if style.FallHold and u * whole < FALL then -- a arma no lugar enquanto ele cai
				style.FallHold(b, u * whole / FALL)
			end
		end
		add(person.Id, "Fall", Rig.Lazy(new, { Length = whole, Count = 26, Priority = HURT, In = 0.05, Out = 0.2 }, fall, times, { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = whole }))
	end
	if pause then
		for _, clip in made do
			Rig.Warm(clip, pause)
		end
	end
end

function StaffClips.Rate(person: any, kind: string, speed: number): number
	local style = STYLES[person.Id]
	local g = if style and GAITS[kind] then style[kind] else nil
	return if g then Rig.rate(g, person.Scale[1], speed) else 1
end

function StaffClips.Hat(id: string, kind: string, u: number): (number, number)
	local style = STYLES[id]
	local fn = if style and style.Hat then style.Hat[kind] else nil
	if not fn then
		return 0, 0
	end
	return fn(u % 1)
end

return StaffClips
