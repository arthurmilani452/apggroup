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
local foot, stand, arm, touch, head, hold, aim = Rig.foot, Rig.stand, Rig.arm, Rig.touch, Rig.head, Rig.hold, Rig.aim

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
		local up, point = hop(u, 0.26, 0.24), smooth((u - 0.36) / 0.2)
		local n = math.sin(5 * TAU * u) * point
		b.pose.Root = { 0, 0, 0, 0, 0.42 * up - 0.12 * during(u, 0, 0.12, 0.05) - 0.06 * point - 0.03, 0 }
		b.pose.Waist, b.pose.Neck = { 12 * up - 6 * point, 16 * point, 0 }, { 14 * up + 6 * point, -14 * point, 6 * n }
		for _, side in { "Right", "Left" } do
			local k = if side == "Right" then 1 else -1
			step(b, side, k * (0.5 + 0.34 * up), 0.62 * up * b.tall, -0.06, -30 * up, 16 + 20 * up, 0)
		end
		touch(b, "Right", mix(mix(1.3, 1.66, up), 0.94, point), mix(mix(2.2, 3.7, up), 3.1 + 0.05 * n, point), mix(-0.5, -1.24, point), { 1, -0.7, 0.3 })
		aim(b, "Right", turn({ mix(-20, -58 + 5 * n, point), 0, mix(-40 * up, -8, point) }), b.tool)
		head(b, "Left", mix(1.3, 0.86, point), mix(3.7, 3.8, point), -0.28, { 1, 0.1, -0.1 }, { 0, 0, 12 })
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

-- MARESIA (rascunho)
STYLES.SalvaVidas = {
	Sit = { Root = { 14, 0, 0, 0, -1.52, 0.35 }, Waist = { -6, 0, 0 }, R = { 0.5, 0.1, -1.95, 38, 16 }, L = { 0.72, 0.1, -1.7, 40, 24 }, Hands = { 0.85, 0.5, 0.85 } },
	Idle = function(b: Body, _: number)
		Rig.upright(b)
	end,
}

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local GAITS = { Walk = true, Run = true }
-- o tempo (s; nos andares, o de uma passada), quantos quadros (nos andares, os do beats), quem ganha, a entrada e a saída (s) e se é laço. O tempo do Idle, do
-- Tired e do que mais a pessoa quiser pode ser só dela (Times)
local PLAN: { [string]: { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean? } } = {
	Idle = { Length = 5, Count = 70, Priority = IDLE, In = 0.3, Out = 0.25, Looped = true },
	Walk = { Length = 1, Count = 0, Priority = MOVE, In = 0.2, Out = 0.2, Looped = true },
	Run = { Length = 1, Count = 0, Priority = MOVE, In = 0.12, Out = 0.2, Looped = true },
	Alert = { Length = 0.55, Count = 16, Priority = ACT, In = 0.05, Out = 0.15 },
	SwingA = { Length = 0.5, Count = 20, Priority = ACT, In = 0.03, Out = 0.15 },
	SwingB = { Length = 0.5, Count = 20, Priority = ACT, In = 0.03, Out = 0.15 },
	Hit = { Length = 0.35, Count = 9, Priority = HURT, In = 0.04, Out = 0.14 },
	Up = { Length = 0.9, Count = 20, Priority = HURT, In = 0.08, Out = 0.2 },
	Tired = { Length = 1.2, Count = 18, Priority = ACT, In = 0.2, Out = 0.2, Looped = true },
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
			if GAITS[kind] then
				fn, times, plan.Loops = Rig.gait(it), Rig.beats(it), it.Loops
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
		add(person.Id, "Fall", Rig.Lazy(new, { Length = whole, Count = 26, Priority = HURT, In = 0.05, Out = 0.2 }, Rig.tumble(style.Sit, SPIN), times, { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = whole }))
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
