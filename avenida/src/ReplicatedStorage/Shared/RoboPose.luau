--[[
	RoboPose (ModuleScript em ReplicatedStorage > Shared): as poses do DELEGADO ROBÔ, junta por junta, em conta pura (testado no Lune; só usa o CFrame).
	A tela (RoboModel) desenha com isto; o servidor não precisa. Tudo no quadro do robô: o chão em 0, a frente para -Z, a direita dele em +X.
	Uma pose diz só as juntas que mudam: { rx, ry, rz, px, py, pz } em graus e studs. O sinal é o do BodyClips:
	  • ombro: x = para a frente (90) e para cima (180); z = no direito, + abre para fora; no esquerdo, - abre
	  • cotovelo: x + dobra; tronco e cabeça: x + deita para trás, y + vira para a esquerda, z + tomba para a esquerda
	  • Quadril e Root (o corpo inteiro, girando em volta do calcanhar): o giro e quanto saiu do lugar
	  • PeE e PeD: onde o pé está, contado do lugar dele em pé. Coxa e canela não aparecem: saem da conta do joelho (o pé fica onde a pose manda)
	  • Solta: a cabeça fora do corpo (o pescoço dela em px, py, pz)
	  RoboPose.At(state) -> pose, extra    a pose do instante. state = { Phase, T (segundos na fase), Act, Now, Mad, Look (graus), Hop (segundos desde a
	                                       última pancada na portinha), Clock, Exit (na queda: onde está o bueiro, { x, z } no quadro dele), Post (o giro
	                                       do poste na continência, quando o desenho dele nasce noutra direção) }. extra = { Door (graus da portinha), Lit (0 a 1, a sirene acesa), Loose }
	  RoboPose.Solve(pose, joints) -> { [junta] = CFrame }   leva cada peça de onde ela foi desenhada (em pé) para onde ela está
	  RoboPose.Mix(a, b, k)                do jeito da pose `a` ao da `b`
	  RoboPose.Mini(t, clock, look, hold)  o MINI DELEGADO de guarda: t = segundos desde que a pessoa chegou (ele dá um pulinho e bate continência por
	                                       `hold` segundos); no resto do tempo fica em pé, seguindo a pessoa com a cabeça (look, em graus). own = as
	                                       poses do desenho próprio dele, que não tem pernas (Config.Robo.Look.MiniPoses, com as juntas MiniJoints)
	  RoboPose.Poses                       as poses paradas (em pé, a pisada, preso, a continência...), para fotos e para quem desenha o modelo
]]
local Config = require(script.Parent.Config)
local RoboRules = require(script.Parent.RoboRules)

local RoboPose = {}

local C = Config.Robo
local S, D = C.Stomp, C.Donut

export type Pose = { [string]: { number } }
export type State = { Phase: string, T: number, Act: any?, Now: number?, Mad: number?, Look: number?, Hop: number?, Clock: number?, Exit: { number }?, Post: { number }? }
export type Extra = { Door: number, Lit: number, Loose: boolean }

---------------------------------------------------------------------
-- Contas
---------------------------------------------------------------------

local function smooth(k: number): number
	local t = math.clamp(k, 0, 1)
	return t * t * (3 - 2 * t)
end

local EASES: { [string]: (number) -> number } = {
	In = function(k)
		return k * k * k
	end,
	Out = function(k)
		return 1 - (1 - k) ^ 3
	end,
	Back = function(k) -- passa um pouco do ponto e volta
		local a = k - 1
		return 1 + 2.4 * a * a * a + 1.4 * a * a
	end,
	Line = function(k)
		return k
	end,
}

function RoboPose.Mix(a: Pose, b: Pose, k: number): Pose
	local out: Pose = {}
	for joint, v in a do
		local w = b[joint]
		local new = {}
		for i = 1, 6 do
			local from = v[i] or 0
			new[i] = from + ((w and w[i] or 0) - from) * k
		end
		out[joint] = new
	end
	for joint, w in b do
		if not out[joint] then
			local new = {}
			for i = 1, 6 do
				new[i] = (w[i] or 0) * k
			end
			out[joint] = new
		end
	end
	return out
end

-- quadros-chave: { segundo, pose, jeito de chegar }
local function play(keys: { { any } }, t: number): Pose
	if t <= keys[1][1] then
		return keys[1][2]
	end
	for i = 2, #keys do
		local to = keys[i]
		if t <= to[1] then
			local from = keys[i - 1]
			local k = (t - from[1]) / math.max(1e-6, to[1] - from[1])
			return RoboPose.Mix(from[2], to[2], if to[3] then EASES[to[3]](k) else smooth(k))
		end
	end
	return keys[#keys][2]
end

local function add(pose: Pose, joint: string, ...: number)
	local v = table.clone(pose[joint] or {})
	for i, more in { ... } do
		v[i] = (v[i] or 0) + more
	end
	for i = 1, 6 do
		v[i] = v[i] or 0
	end
	pose[joint] = v
end

-- a mesma pose com o outro lado
local SIDES = { PeE = "PeD", PeD = "PeE", OmbroE = "OmbroD", OmbroD = "OmbroE", AntebracoE = "AntebracoD", AntebracoD = "AntebracoE", Rosquinheira = "Cassetete", Cassetete = "Rosquinheira" }
local function mirror(pose: Pose): Pose
	local out: Pose = {}
	for joint, v in pose do
		out[SIDES[joint] or joint] = { v[1] or 0, -(v[2] or 0), -(v[3] or 0), -(v[4] or 0), v[5] or 0, v[6] or 0 }
	end
	return out
end

---------------------------------------------------------------------
-- As poses paradas
---------------------------------------------------------------------

local function pose(over: Pose, base: Pose?): Pose
	local out = table.clone(base or {})
	for joint, v in over do
		out[joint] = v
	end
	return out
end

local STAND: Pose = {
	Quadril = { 0, 0, 0, 0, -0.55, 0 }, Tronco = { -3, 0, 0 }, Cabeca = { 3, 0, 0 },
	PeE = { 0, 9, 0, -0.35, 0, 0 }, PeD = { 0, -9, 0, 0.35, 0, 0 },
	OmbroE = { 16, 0, -20 }, AntebracoE = { 42, 0, 0 }, OmbroD = { 10, 0, 20 }, AntebracoD = { 56, 0, 0 },
}
-- a perna no alto, para pisar com o pé direito (o esquerdo é o espelho)
local LIFT = pose({
	Quadril = { 0, 0, 7, -1.5, 0.3, 0.4 }, Tronco = { 12, -8, 9 }, Cabeca = { -22, 4, -6 },
	PeD = { 24, -4, 0, 0.6, 5.6, -3.4 }, PeE = { 0, 12, 0, -0.2, 0, 0.4 },
	OmbroE = { 96, 0, -52 }, AntebracoE = { 28, 0, 0 }, OmbroD = { 118, 0, 48 }, AntebracoD = { 40, 0, 0 },
}, STAND)
local TOP = pose({ Quadril = { 0, 0, 5, -1, 0.9, -0.6 }, Tronco = { 16, -6, 7 }, PeD = { 16, -4, 0, 0.3, 7.4, -4.4 } }, LIFT)
local SLAM = pose({
	Quadril = { 0, 0, -3, 0.5, -2.5, -2 }, Tronco = { -30, 6, -4 }, Cabeca = { 16, 0, 0 },
	PeD = { 0, 0, 0, 0, -1.1, -4.8 }, PeE = { -14, 12, 0, -0.4, 0.6, 1.2 },
	OmbroE = { -34, 0, -46 }, AntebracoE = { 20, 0, 0 }, OmbroD = { -30, 0, 46 }, AntebracoD = { 26, 0, 0 },
}, STAND)
-- preso: agachado, deitado para trás, as duas mãos na perna, puxando. A portinha das costas desce até a turma
local STUCK = pose({
	Quadril = { 4, 0, -2, 0.2, -3.7, -0.7 }, Tronco = { 10, 0, -3 }, Cabeca = { -30, 0, 4 },
	PeD = { 0, 0, 0, 0, -1.1, -4.8 }, PeE = { 0, 22, 0, -1.1, 0, 1.4 },
	OmbroE = { 52, 0, 24 }, AntebracoE = { 26, 0, 0 }, OmbroD = { 46, 0, 4 }, AntebracoD = { 30, 0, 0 },
}, STAND)
local PULL = pose({
	Quadril = { 12, 0, -4, 0.3, -3.5, -0.6 }, Tronco = { 24, 0, -6 }, Cabeca = { -8, 0, 8 },
	OmbroE = { 66, 0, 24 }, AntebracoE = { 8, 0, 0 }, OmbroD = { 62, 0, 2 }, AntebracoD = { 8, 0, 0 },
}, STUCK)
local FREE = pose({
	Root = { 0, 0, 0, 0, 1.6, 0 }, Quadril = { 6, 0, 0, 0, 0.6, 1.2 }, Tronco = { 20, 0, 0 }, Cabeca = { 10, 0, 0 },
	PeD = { 26, -9, 0, 0.3, 3.4, -2.6 }, PeE = { -8, 9, 0, -0.35, 0.3, 0 },
	OmbroE = { 150, 0, -46 }, AntebracoE = { 20, 0, 0 }, OmbroD = { 150, 0, 46 }, AntebracoD = { 20, 0, 0 },
}, STAND)
local AIM = pose({
	Quadril = { 0, 0, -3, 0.4, -0.9, 0.3 }, Tronco = { 14, -14, -3 }, Cabeca = { 10, 16, 4 }, PeE = { 0, 12, 0, -0.6, 0, -0.8 }, PeD = { 0, -14, 0, 0.7, 0, 1 },
	OmbroE = { 128, 0, -16 }, AntebracoE = { 6, 0, 0 }, OmbroD = { -22, 0, 34 }, AntebracoD = { 88, 0, 0 },
}, STAND)
local BEAM = pose({
	Quadril = { 0, 0, 0, 0, -1.7, 0 }, Tronco = { -10, 0, 0 }, Cabeca = { 2, 0, 0 }, PeE = { 0, 18, 0, -1.2, 0, 0 }, PeD = { 0, -18, 0, 1.2, 0, 0 },
	OmbroE = { -8, 0, -62 }, AntebracoE = { 24, 0, 0 }, OmbroD = { -8, 0, 62 }, AntebracoD = { 24, 0, 0 },
}, STAND)
-- encolhido feito bala de canhão, caindo do céu
local BALL = pose({
	Quadril = { 0, 0, 0, 0, 0, 0 }, Tronco = { -38, 0, 0 }, Cabeca = { -24, 0, 0 }, PeE = { 24, 6, 0, 0.3, 4.4, -3.2 }, PeD = { 24, -6, 0, -0.3, 4.8, -3 },
	OmbroE = { 76, 0, 18 }, AntebracoE = { 60, 0, 0 }, OmbroD = { 70, 0, -14 }, AntebracoD = { 66, 0, 0 },
}, STAND)
local CROUCH = pose({
	Quadril = { -4, 0, 0, 0, -4.3, 0.6 }, Tronco = { -36, 0, 0 }, Cabeca = { 4, 0, 0 }, PeE = { 0, 20, 0, -1.5, 0, 0.6 }, PeD = { 0, -20, 0, 1.5, 0, -0.8 },
	OmbroE = { 40, 0, -34 }, AntebracoE = { 10, 0, 0 }, OmbroD = { -52, 0, 44 }, AntebracoD = { 18, 0, 0 },
}, STAND)
local OPEN = pose({
	Quadril = { 0, 0, 0, 0, 0.1, 0 }, Tronco = { 12, 0, 0 }, Cabeca = { 8, 0, 0 },
	OmbroE = { 62, 0, -78 }, AntebracoE = { 12, 0, 0 }, OmbroD = { 62, 0, 78 }, AntebracoD = { 12, 0, 0 },
}, STAND)
-- continência com o poste na mão: ele mesmo se acerta na testa
local POST = { 125, 62, 18 } -- o poste do RoboBody atravessado na testa
local SALUTE = pose({
	Quadril = { 0, 0, 3, -0.4, 0, 0 }, Tronco = { 5, 4, 5 }, Cabeca = { 0, -6, -12 }, PeE = { 0, 14, 0, 0.5, 0, 0 }, PeD = { 0, -14, 0, -0.5, 0, 0 },
	OmbroE = { 0, 0, -8 }, AntebracoE = { 8, 0, 0 }, OmbroD = { 104, 0, 34 }, AntebracoD = { 112, 0, 26 }, Cassetete = POST,
}, STAND)
local ZAP = pose({
	Root = { 0, 0, 0, 0, 0.9, 0 }, Quadril = { 0, 0, 0, 0, 0.2, 0 }, Tronco = { 8, 0, 0 }, Cabeca = { 14, 0, 0 },
	OmbroE = { 158, 0, -34 }, AntebracoE = { 6, 0, 0 }, OmbroD = { 158, 0, 34 }, AntebracoD = { 6, 0, 0 },
}, STAND)
local LIMP = pose({
	Quadril = { 0, 0, 0, 0, -1.6, 0.3 }, Tronco = { -10, 0, 0 }, Cabeca = { -8, 0, 0 },
	OmbroE = { 4, 0, -5 }, AntebracoE = { 4, 0, 0 }, OmbroD = { 4, 0, 5 }, AntebracoD = { 4, 0, 0 },
}, STAND)
local FALLEN = pose({
	Root = { 90, 0, 0, 0, 1.75, 0 }, Quadril = { 0, 0, 0, 0, -0.3, 0 }, Tronco = { 2, 0, 0 }, Cabeca = { 4, 0, 0 },
	PeE = { 12, 26, 0, -0.9, 0.2, 0 }, PeD = { 6, -26, 0, 0.9, 0.2, -0.4 },
	OmbroE = { 6, 0, -74 }, AntebracoE = { 6, 0, 0 }, OmbroD = { 4, 0, 82 }, AntebracoD = { 4, 0, 0 },
}, STAND)
local LAUGH = pose({
	Quadril = { 0, 0, 0, 0, -0.9, 0.3 }, Tronco = { 14, 0, 0 }, Cabeca = { 16, 0, 0 },
	OmbroE = { 34, 0, 26 }, AntebracoE = { 72, 0, 0 }, OmbroD = { 86, 0, 30 }, AntebracoD = { 26, 0, 0 },
}, STAND)
RoboPose.Poses = {
	Parado = STAND, Perna = LIFT, Pisada = SLAM, Preso = PULL, Mira = AIM, Facho = BEAM, Queda = BALL, Chegou = CROUCH, Continencia = SALUTE, Choque = ZAP, Caido = FALLEN, Risada = LAUGH,
}

---------------------------------------------------------------------
-- No tempo
---------------------------------------------------------------------

local function stomp(act: any, t: number): (Pose, Extra)
	local warn = act.Warn
	local after = t - warn
	local extra: Extra = { Door = 0, Lit = 0.35, Loose = false }
	local out: Pose
	if after < 0 then
		out = play({ { 0, STAND }, { warn * 0.36, LIFT }, { warn * 0.82, TOP }, { warn, SLAM, "In" } }, t)
		local hop = math.clamp((t / warn - 0.35) / 0.65, 0, 1) -- o pulinho que leva o corpo até lá
		out = table.clone(out)
		add(out, "Root", 0, 0, 0, 0, math.sin(hop * math.pi) * 2.2, 0)
	elseif after < S.Stuck then
		-- afunda, olha para baixo ("ué?") e puxa: três puxões, cada um mais forte
		local first = 0.55
		if after < first then
			out = play({ { 0, SLAM }, { 0.14, pose({ Quadril = { 0, 0, -3, 0.5, -3.5, -1.6 } }, SLAM), "Out" }, { first, STUCK } }, after)
		else
			local beat = (S.Stuck - first) / 3
			local k = (after - first) % beat / beat
			out = RoboPose.Mix(STUCK, PULL, if k < 0.62 then smooth(k / 0.62) else 1 - smooth((k - 0.62) / 0.38))
			local shake = math.sin(after * 46) * (if k < 0.62 then smooth(k / 0.62) else 0)
			out = table.clone(out)
			add(out, "Tronco", 0, 0, shake * 1.4)
			add(out, "Cabeca", 0, shake * 5, 0)
		end
		extra.Door = 118 * EASES.Back(math.clamp(after / S.Open, 0, 1)) - 118 * smooth((after - S.Stuck + 0.18) / 0.18)
		extra.Lit = 0.15
	else
		out = play({ { 0, PULL }, { S.Free * 0.36, FREE, "Out" }, { S.Free * 0.7, pose({ Quadril = { 0, 0, 0, 0, -1.5, 0 } }, STAND), "In" }, { S.Free, STAND } }, after - S.Stuck)
	end
	return if act.Side < 0 then mirror(out) else out, extra
end

RoboPose.Fly = 0.8 -- (s) quanto cada rosquinha voa da mão dele até o círculo
local function donut(act: any, t: number): (Pose, Extra)
	local last = act.Warn + D.Next * (D.Count - 1)
	local out = play({ { 0, STAND }, { act.Warn * 0.32, AIM, "Back" }, { last - RoboPose.Fly + 0.3, AIM }, { last + 0.35, LAUGH }, { last + D.Roll - 0.3, LAUGH }, { last + D.Roll + 0.3, STAND } }, t)
	out = table.clone(out)
	for _, spot in act.Spots do -- o coice de cada uma
		local since = t - (spot.At - RoboPose.Fly)
		if since > 0 and since < 0.24 then
			local k = math.sin(since / 0.24 * math.pi)
			add(out, "AntebracoE", 26 * k)
			add(out, "Tronco", 7 * k)
		end
	end
	local laugh = smooth((t - last) / 0.4) * (1 - smooth((t - last - D.Roll + 0.5) / 0.4))
	add(out, "Tronco", math.abs(math.sin(t * 9)) * 5 * laugh)
	add(out, "Quadril", 0, 0, 0, 0, math.abs(math.sin(t * 9)) * 0.35 * laugh, 0)
	return out, { Door = 0, Lit = 0.35, Loose = false }
end

local function siren(act: any, t: number): (Pose, Extra)
	local start = math.deg(RoboRules.Turn(act.Yaw, act.Angle))
	local aim = RoboRules.Beam(act, act.At + math.clamp(t, act.Warn, act.Warn + act.Sweep)) or act.Angle
	local turned = start + math.deg(aim - act.Angle)
	local tail = smooth((t - act.Warn - act.Sweep) / 0.3)
	local k = smooth(t / (act.Warn * 0.6)) * (1 - tail)
	local out = table.clone(play({ { 0, STAND }, { act.Warn * 0.5, BEAM, "Back" }, { act.Warn + act.Sweep, BEAM }, { act.Warn + act.Sweep + 0.3, STAND } }, t))
	add(out, "Cabeca", 0, turned * 0.7 * k, 0)
	add(out, "Tronco", 0, turned * 0.3 * k, 0)
	return out, { Door = 0, Lit = if t < act.Warn then 0.4 + 0.6 * (if t * 5 % 1 < 0.5 then 1 else 0) else 1, Loose = false }
end

-- a entrada: some no céu, cai feito bala, amassa o chão, abre os braços, acende a sirene e bate uma continência torta
RoboPose.Enter = { Drop = 0.95, Land = 1.7, Rise = 2.25, Lit = 2.75, Salute = 3.35, Bonk = 3.62, High = 130 }
local E = RoboPose.Enter
-- o bigode torto: solta de um lado e fica pendurado pela outra ponta (HANG studs do meio), sem tapar os olhos
local HANG = 3.5
local function crooked(out: Pose, turn: number)
	local a = math.rad(turn)
	add(out, "Bigode", 0, 0, turn, -HANG * (1 - math.cos(a)), HANG * math.sin(a), 0)
end

local function enter(t: number, post: { number }?): (Pose, Extra)
	local out = play({ { E.Land - 0.12, BALL }, { E.Land, CROUCH, "In" }, { E.Land + 0.16, pose({ Quadril = { -4, 0, 0, 0, -5.1, 0.6 } }, CROUCH), "Out" }, { E.Rise, CROUCH }, { E.Rise + 0.5, OPEN, "Back" }, { E.Salute - 0.25, OPEN }, { E.Salute + 0.1, SALUTE, "Back" }, { C.Enter - 0.45, SALUTE }, { C.Enter, STAND } }, t)
	out = table.clone(out)
	local k = math.clamp((t - E.Drop) / (E.Land - E.Drop), 0, 1)
	add(out, "Root", 0, 0, 0, 0, E.High * (1 - k * k), 0)
	if t >= E.Bonk then -- a pancada na própria testa: a cabeça balança e o bigode cai de um lado
		local since = t - E.Bonk
		local wobble = math.exp(-since * 5) * math.cos(since * 24)
		add(out, "Cabeca", 0, 0, 9 * wobble)
		crooked(out, -30 * smooth(since / 0.16) - 8 * wobble * smooth(since / 0.1))
	end
	local held = out.Cassetete
	if held and post then
		local much = held[1] / POST[1]
		out.Cassetete = { post[1] * much, post[2] * much, post[3] * much }
	end
	return out, { Door = 0, Lit = if t < E.Lit then 0 else 0.6 + 0.4 * math.cos((t - E.Lit) * 12), Loose = false }
end

-- a queda: o choque (aos pulinhos, ele volta para o meio da arena), os braços caem, a cabeça dá três voltas, ele tomba de costas em câmera
-- lenta, e a cabeça vai embora a pé (Pace = studs por segundo dela; Dive = o pulo no bueiro). No fim da fase, o que sobrou do corpo afunda no asfalto
RoboPose.Down = { Hops = 1.05, Hop = 3.4, Limp = 0.75, Spin = 1.8, Tip = 1.5, Land = 2.75, Pop = 2.9, Ground = 3.55, Walk = 3.85, Pace = 5, Side = 6.5, Back = 21, Most = 3.4, Dive = 0.6, Sink = 1.4 }
local Q = RoboPose.Down

-- de onde ele estava até o meio da arena, de frente para a praça, em três pulinhos de choque: é lá que a turma e a câmera olham
-- -> x, z, giro (radianos) e a altura do pulo
function RoboPose.Stagger(t: number, x: number, z: number, yaw: number): (number, number, number, number)
	local k = math.clamp(t / Q.Hops, 0, 1)
	local much = smooth(k)
	local turn = (math.pi / 2 - yaw + math.pi) % (math.pi * 2) - math.pi
	return x + (C.At[1] - x) * much, z + (C.At[2] - z) * much, yaw + turn * much, Q.Hop * math.abs(math.sin(k * math.pi * 3)) * (1 - 0.5 * k)
end

-- quanto tempo a cabeça anda até o bueiro (exit = onde ele fica, no quadro do robô), a distância e o giro dela (graus)
function RoboPose.Trip(exit: { number }?): (number, number, number)
	local goal = exit or { Q.Side + 9, Q.Back + 3 }
	local x, z = goal[1] - Q.Side, goal[2] - Q.Back
	local long = math.sqrt(x * x + z * z)
	return math.clamp(long / Q.Pace, 0.6, Q.Most), long, math.deg(math.atan2(-x, -z))
end

local function down(t: number, exit: { number }?): (Pose, Extra)
	local out = table.clone(play({ { 0, STAND }, { 0.16, ZAP, "Out" }, { 0.5, ZAP }, { Q.Limp + 0.2, LIMP, "Back" }, { Q.Tip, LIMP }, { Q.Land, FALLEN, "In" } }, t))
	if t < 0.55 then
		add(out, "Tronco", 0, 0, math.sin(t * 60) * 4)
		add(out, "Cabeca", 0, math.sin(t * 52) * 10, 0)
	end
	local spin = math.clamp((t - Q.Limp) / (Q.Spin - Q.Limp), 0, 1)
	add(out, "Cabeca", 0, 1080 * (1 - (1 - spin) ^ 2), 0)
	local bump = t - Q.Land
	if bump > 0 then
		add(out, "Root", -7 * math.exp(-bump * 5) * math.abs(math.sin(bump * 9)))
	end
	crooked(out, -26 * smooth(t / 0.4))
	local loose = t >= Q.Pop
	if loose then
		-- sai do pescoço (deitado, a uns 18 studs do calcanhar), faz um arco, cai em pé do lado e vai embora rebolando
		local fly = math.clamp((t - Q.Pop) / (Q.Ground - Q.Pop), 0, 1)
		local z0, y0 = 19.2, 2
		local seconds, long, turn = RoboPose.Trip(exit)
		local walk = math.clamp((t - Q.Walk) / seconds, 0, 1)
		local on = if walk > 0 and walk < 1 then 1 else 0
		local step = walk * long * 1.7
		local hop = math.clamp((t - Q.Walk - seconds) / Q.Dive, 0, 1) -- chegou no bueiro: um pulinho e some lá dentro
		local way = math.rad(turn)
		local y = y0 * (1 - fly) + 1.15 * fly + 11 * fly * (1 - fly) * 1.6
		out.Solta = {
			90 * (1 - smooth(fly * 1.3)) - 40 * smooth(hop * 1.4), 720 * smooth(fly) + turn * smooth((t - Q.Ground) / 0.5), math.sin(step) * 9 * on,
			Q.Side * smooth(fly) - math.sin(way) * long * walk, y + math.abs(math.sin(step)) * 0.7 * on + 9 * hop - 19 * hop * hop, z0 + (Q.Back - z0) * fly - math.cos(way) * long * walk,
		}
	end
	add(out, "Root", 0, 0, 0, 0, -14 * smooth((t - C.Down + Q.Sink) / Q.Sink), 0)
	return out, { Door = 70 * smooth(t / 0.3), Lit = if t < 0.5 then (if t * 9 % 1 < 0.5 then 1 else 0) elseif loose and t > Q.Ground then 0.5 + 0.5 * math.sin(t * 9) else 0, Loose = loose }
end

RoboPose.Leave = { Crouch = 3.6, Jump = 4.1, Gone = 5.6, High = 220 }
local G = RoboPose.Leave
local function leave(t: number): (Pose, Extra)
	local out = table.clone(play({ { 0, STAND }, { 0.4, LAUGH, "Back" }, { G.Crouch, LAUGH }, { G.Jump, CROUCH }, { G.Jump + 0.16, ZAP, "Out" } }, t))
	local laugh = smooth(t / 0.4) * (1 - smooth((t - G.Crouch) / 0.2))
	add(out, "Tronco", math.abs(math.sin(t * 9)) * 8 * laugh)
	add(out, "Cabeca", math.abs(math.sin(t * 9 + 0.6)) * 9 * laugh)
	add(out, "Quadril", 0, 0, 0, 0, math.abs(math.sin(t * 9)) * 0.5 * laugh, 0)
	local up = math.clamp((t - G.Jump) / (G.Gone - G.Jump), 0, 1)
	add(out, "Root", 0, 0, 0, 0, G.High * up * up, 0)
	return out, { Door = 0, Lit = 0.5 + 0.5 * math.sin(t * 8), Loose = false }
end

function RoboPose.At(state: State): (Pose, Extra)
	local t = state.T
	if state.Phase == "enter" then
		return enter(t, state.Post)
	elseif state.Phase == "down" then
		return down(t, state.Exit)
	end
	local out: Pose, extra: Extra
	local act = state.Act
	local mad = state.Mad or 0
	local clock = state.Clock or t
	if state.Phase == "leave" then
		out, extra = leave(t)
		if t > G.Jump then
			return out, extra
		end
	elseif act and state.Now then
		local since = state.Now - act.At
		if act.Kind == "Stomp" then
			out, extra = stomp(act, since)
		elseif act.Kind == "Donut" then
			out, extra = donut(act, since)
		else
			out, extra = siren(act, since)
		end
		out = table.clone(out)
	else
		out, extra = table.clone(STAND), { Door = 0, Lit = 0.35, Loose = false }
		add(out, "Cabeca", 0, math.clamp(state.Look or 0, -70, 70) * 0.75, 0)
		add(out, "Tronco", 0, math.clamp(state.Look or 0, -70, 70) * 0.25, 0)
	end
	-- a respiração de máquina velha; bravo, treme e bufa mais depressa
	local pace = 2.2 + mad * 1.3
	add(out, "Tronco", math.sin(clock * pace) * (1.3 + mad * 0.5))
	add(out, "Quadril", 0, 0, math.sin(clock * pace * 0.5) * 0.7, 0, math.sin(clock * pace) * 0.09, 0)
	if mad > 0 then
		add(out, "Cabeca", 0, 0, math.sin(clock * 27) * 0.5 * mad)
	end
	if mad > 1 then
		crooked(out, -20)
	end
	local hop = state.Hop
	if hop and hop >= 0 and hop < 0.34 then -- levou na portinha: um pulinho
		local k = math.sin(hop / 0.34 * math.pi)
		add(out, "Root", 0, 0, 0, 0, 0.9 * k, 0)
		add(out, "Tronco", -8 * k)
		add(out, "Cabeca", 12 * k)
	end
	return out, extra
end

function RoboPose.Mini(t: number, clock: number, look: number, hold: number, own: { Guard: Pose, Salute: Pose }?): (Pose, Extra)
	local on = t >= 0 and t < hold
	local rest, up = if own then own.Guard else STAND, if own then own.Salute else SALUTE
	local out = table.clone(if on then play({ { 0.2, rest }, { 0.5, up, "Back" }, { hold - 0.4, up }, { hold, rest } }, t) else rest)
	local turn = math.clamp(look, -70, 70)
	add(out, "Cabeca", 0, turn * 0.8, 0)
	add(out, "Tronco", math.sin(clock * 2.6) * 1.6, turn * 0.15, 0)
	add(out, "Root", 0, 0, 0, 0, if on and t < 0.28 then (if own then 0.33 else 3) * math.sin(t / 0.28 * math.pi) else 0, 0)
	if on and t > 0.52 then -- ele também se acerta na testa
		local since = t - 0.52
		add(out, "Cabeca", 0, 0, 8 * math.exp(-since * 5) * math.cos(since * 24))
	end
	return out, { Door = 0, Lit = if on then 1 else 0.3, Loose = false }
end

---------------------------------------------------------------------
-- Da pose às peças
---------------------------------------------------------------------

local function v3(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function turned(v: { number }?): CFrame
	return if v then CFrame.Angles(math.rad(v[1] or 0), math.rad(v[2] or 0), math.rad(v[3] or 0)) else CFrame.identity
end

local function moved(v: { number }?): Vector3
	return if v then Vector3.new(v[4] or 0, v[5] or 0, v[6] or 0) else Vector3.zero
end

-- um osso de `top` a `bottom`, com as costas para `back`
local function bone(top: Vector3, bottom: Vector3, back: Vector3): CFrame
	local up = (top - bottom).Unit
	local z = back - up * back:Dot(up)
	z = if z.Magnitude > 1e-4 then z.Unit else Vector3.zAxis
	return CFrame.fromMatrix(top, up:Cross(z), up, z)
end

local HEEL = Vector3.new(0, 0, 2.6) -- o corpo inteiro tomba em volta daqui
local ORDER = { "Tronco", "Cabeca", "Bigode", "Sirene", "Portinha", "Bateria", "PortaSolta", "OmbroE", "AntebracoE", "Rosquinheira", "OmbroD", "AntebracoD", "Cassetete" }
local LEGS = { { "CoxaE", "CanelaE", "PeE" }, { "CoxaD", "CanelaD", "PeD" } }
local SMALL = { "Tronco", "Cabeca", "Bigode", "Sirene", "Distintivo", "Bateria", "Pezinho", "OmbroE", "AntebracoE", "OmbroD", "AntebracoD" } -- as do desenho próprio do mini
local HEAD = { Cabeca = true, Bigode = true, Sirene = true }

function RoboPose.Solve(at: Pose, joints: any): { [string]: CFrame }
	local out: { [string]: CFrame } = {}
	local root = CFrame.new(HEEL + moved(at.Root)) * turned(at.Root) * CFrame.new(-HEEL)
	out.Root = root
	if not joints.Quadril then
		for _, name in SMALL do
			local joint = joints[name]
			local pivot = v3(joint.At)
			out[name] = (if joint.Of then out[joint.Of] else root) * CFrame.new(pivot + moved(at[name])) * turned(at[name]) * CFrame.new(-pivot)
		end
		return out
	end
	local mid = v3(joints.Quadril.At)
	local hips = root * CFrame.new(mid + moved(at.Quadril)) * turned(at.Quadril) * CFrame.new(-mid)
	out.Quadril = hips
	for _, name in ORDER do
		local joint = joints[name]
		local pivot = v3(joint.At)
		if name == "Cabeca" and at.Solta then
			out[name] = CFrame.new(moved(at.Solta)) * CFrame.Angles(0, math.rad(at.Solta[2] or 0), 0) * CFrame.Angles(math.rad(at.Solta[1] or 0), 0, math.rad(at.Solta[3] or 0)) * CFrame.new(-pivot)
		else
			out[name] = out[joint.Of] * CFrame.new(pivot + moved(at[name])) * turned(at[name]) * CFrame.new(-pivot)
		end
	end
	for _, leg in LEGS do
		local hip0, knee0, ankle0 = v3(joints[leg[1]].At), v3(joints[leg[2]].At), v3(joints[leg[3]].At)
		local foot = root * CFrame.new(ankle0 + moved(at[leg[3]])) * turned(at[leg[3]]) * CFrame.new(-ankle0)
		local hip, ankle = hips * hip0, foot * ankle0
		local a, b = (knee0 - hip0).Magnitude, (ankle0 - knee0).Magnitude
		local way = ankle - hip
		local far = math.clamp(way.Magnitude, math.abs(a - b) + 0.05, a + b - 0.02)
		local u = if way.Magnitude > 1e-3 then way.Unit else -Vector3.yAxis
		local reach = hip + u * far
		foot = CFrame.new(reach - ankle) * foot -- a perna não estica: se o pé pedir longe demais, ele vem junto
		local front = -hips.ZVector
		front = front - u * front:Dot(u)
		front = if front.Magnitude > 1e-3 then front.Unit else hips.YVector
		local along = (a * a - b * b + far * far) / (2 * far)
		local knee = hip + u * along + front * math.sqrt(math.max(0, a * a - along * along))
		local back0, back = Vector3.zAxis, hips.ZVector
		out[leg[1]] = bone(hip, knee, back) * bone(hip0, knee0, back0):Inverse()
		out[leg[2]] = bone(knee, reach, back) * bone(knee0, ankle0, back0):Inverse()
		out[leg[3]] = foot
	end
	return out
end
RoboPose.Head = HEAD

return RoboPose
