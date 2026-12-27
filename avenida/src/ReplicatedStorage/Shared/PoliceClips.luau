--!strict
--[[
	PoliceClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada policial da avenida se mexer (Config.PoliceLook.People, pelo Id). Lógica pura (só números,
	testada no Lune), no formato do RivalClips e com as contas do ClipRig: escreve os clipes no BodyClips, e quem toca é o BodyAnim. Um ID em Config.Animations com o
	mesmo nome ganha.
	  PoliceClips.Register(clips, look, pause?)  cria em BodyClips.Clips os clipes de todo mundo: Pol<Id><tipo>. As contas de cada um só são feitas na primeira vez em que
	                                         ele toca (ClipRig.Lazy); ClipRig.Warm(clip, pause) faz antes, aos poucos
	  PoliceClips.Name(id, kind)             o nome do clipe
	  PoliceClips.Rate(person, kind, speed)  a velocidade do clipe para o pé não patinar a `speed` studs/s (Walk e Run; os outros, 1)
	  PoliceClips.Kinds                      os tipos: { Idle = true, ... }
	Os tipos: Idle (de plantão, com a mania de cada um), Walk (o passeio), Run (atrás do ladrão), Alert (viu o ladrão: susto e dedo apontado), SwingA e SwingB (os dois
	golpes: a arma já chegou em 0,08 s), Ready (o aviso do bote), Fly (voando de barriga), Down (de cara no chão, espera e levanta), Brace (fechando a rua), Hit (levou
	uma), Fall (cai sentado e fica tonto), Up (levanta e se limpa), Tired e Pant (o mesmo: desistiu, bufando) e Gloat (pegou!).
	Ready, SwingA e SwingB não mexem nas pernas: elas continuam na corrida que está por baixo. O Fly acaba na pose em que o Down começa.
	Uma pose é uma tabela { [junta] = { rx, ry, rz, x, y, z } } em graus e studs (só o Root anda). Os pontos são do corpo já no tamanho dele: x para fora do lado da mão,
	y para cima, -z para a frente.
]]

local Rig = require(script.Parent.ClipRig)

local PoliceClips = {}

type V = { number }
type Body = Rig.Body
type Fn = Rig.Fn
type Pose = Rig.Pose
type Sit = Rig.Sit
type Mark = { any } -- { quando, lista de números, lista... }
type Style = { [string]: any }

local TAU = 2 * math.pi
local IDLE, MOVE, ACT, HURT = Rig.Idle, Rig.Move, Rig.Act, Rig.Hurt
local FALL, SPIN = Rig.FallTime, 1.6 -- a queda e uma volta da cabeça tonta (s)
PoliceClips.FallTime = FALL
local smooth, during, track, turn = Rig.smooth, Rig.during, Rig.track, Rig.turn
local foot, stand, arm, hand, touch, head, aim, hold = Rig.foot, Rig.stand, Rig.arm, Rig.hand, Rig.touch, Rig.head, Rig.aim, Rig.hold
local limbs, dizzy, float, upright, get, mul, on = Rig.limbs, Rig.dizzy, Rig.float, Rig.upright, Rig.get, Rig.mul, Rig.on

---------------------------------------------------------------------
-- contas
---------------------------------------------------------------------

local function wave(turns: number): number
	return math.sin(TAU * turns)
end

-- 0 fora de a..b, um morro no meio
local function hill(u: number, a: number, b: number): number
	return math.sin(math.pi * math.clamp((u - a) / (b - a), 0, 1))
end

-- o mesmo giro escrito do jeito mais perto de outro: no caminho entre os dois, nenhum braço dá a volta
local function near(to: V, v: V): V
	local function close(a: number, b: number): number
		return a + 360 * math.round((b - a) / 360)
	end
	local a = { close(v[1], to[1]), close(v[2], to[2]), close(v[3], to[3]), v[4], v[5], v[6] }
	local c = { close(v[1] + 180, to[1]), close(180 - v[2], to[2]), close(v[3] + 180, to[3]), v[4], v[5], v[6] }
	local function far(q: V): number
		return math.abs(q[1] - to[1]) + math.abs(q[2] - to[2]) + math.abs(q[3] - to[3])
	end
	return if far(c) < far(a) - 1e-6 then c else a
end

local function mix(from: Pose, to: Pose, k: number): Pose
	local out: Pose = {}
	for joint, v in from do
		local q = if to[joint] then near(v, to[joint]) else v
		local o = {}
		for i = 1, math.max(#v, #q) do
			o[i] = (v[i] or 0) + ((q[i] or 0) - (v[i] or 0)) * k
		end
		out[joint] = o
	end
	return out
end

-- um gesto por cima da pose que já está: k = 0 (nada) a 1 (inteiro)
local function over(b: Body, k: number, fn: (b: Body) -> ())
	if k < 0.002 then
		return
	end
	local was = b.pose
	b.pose = table.clone(was)
	fn(b)
	if k < 0.998 then
		b.pose = mix(was, b.pose, k)
	end
end

-- a pose de outra função, sem mexer nesta
local function posed(b: Body, fn: (b: Body) -> ()): Pose
	local was = b.pose
	b.pose = {}
	fn(b)
	local out = b.pose
	b.pose = was
	return out
end

-- as listas marcadas em cada hora ({ quando, lista, lista... }), no instante u
local function marked(u: number, marks: { Mark }): { V }
	local i = 1
	while i < #marks - 1 and u > marks[i + 1][1] do
		i += 1
	end
	local a, c = marks[i], marks[i + 1]
	local k = smooth((u - a[1]) / (c[1] - a[1]))
	local out = {}
	for n = 2, #a do
		local v = {}
		for j = 1, #a[n] do
			v[j] = a[n][j] + (c[n][j] - a[n][j]) * k
		end
		out[n - 1] = v
	end
	return out
end

---------------------------------------------------------------------
-- o corpo
---------------------------------------------------------------------

-- roda a perna em volta da linha do quadril ao tornozelo: o pé não sai do lugar e o joelho vai `deg` graus para dentro
local function knock(b: Body, side: string, deg: number)
	local k = if side == "Right" then 1 else -1
	local h, n, a = turn(get(b, side .. "Hip")), turn(get(b, side .. "Knee")), turn(get(b, side .. "Ankle"))
	local thigh, shin = on(h, { 0, -0.75, 0 }), on(mul(h, n), { 0, -0.7, 0 })
	local x = Rig.unit({ thigh[1] + shin[1], thigh[2] + shin[2], thigh[3] + shin[3] })
	local s, c = Rig.sin(-deg * k), Rig.cos(deg)
	local r = {
		c + x[1] * x[1] * (1 - c), x[1] * x[2] * (1 - c) - x[3] * s, x[1] * x[3] * (1 - c) + x[2] * s,
		x[2] * x[1] * (1 - c) + x[3] * s, c + x[2] * x[2] * (1 - c), x[2] * x[3] * (1 - c) - x[1] * s,
		x[3] * x[1] * (1 - c) - x[2] * s, x[3] * x[2] * (1 - c) + x[1] * s, c + x[3] * x[3] * (1 - c),
	}
	local new = mul(r, h)
	b.pose[side .. "Hip"] = Rig.angles(new)
	b.pose[side .. "Ankle"] = Rig.angles(mul(Rig.back(mul(new, n)), mul(mul(h, n), a)))
end

local function knees(b: Body, deg: number)
	knock(b, "Right", deg)
	knock(b, "Left", deg)
end

-- em pé, com o peso numa perna: s = 1 na direita, -1 na esquerda
local function rest(b: Body, s: number, x: number, out: number)
	b.pose.Root = { 0, 0, 3 * s, 0.07 * s, -0.045 - 0.015 * math.abs(s), 0 }
	b.pose.Waist, b.pose.Neck = { -2, 0, -3.5 * s }, { 2, 0, s }
	stand(b, { x, -b.toe - 0.1 * math.max(0, -s), 0, out + 10 * math.max(0, -s) }, { x, -b.toe - 0.1 * math.max(0, s), 0, out + 10 * math.max(0, s) })
end

-- só as pernas: { quadril para a frente, para fora, joelho, tornozelo }
local function legs(b: Body, right: V, left: V)
	for side, v in { Right = right, Left = left } do
		b.pose[side .. "Hip"], b.pose[side .. "Knee"], b.pose[side .. "Ankle"] = { v[1], 0, if side == "Right" then v[2] else -v[2] }, { -v[3], 0, 0 }, { v[4] or 0, 0, 0 }
	end
end

-- no ar: os pés a `y` studs do chão
local function air(b: Body, x: number, y: number, z: number, pitch: number, out: number)
	foot(b, "Right", x, y, z, pitch, out)
	foot(b, "Left", -x, y, z, pitch, out)
end

local OUT, WING, ELBOW = { 0.8, -0.6, 0.5 }, { 1, 0.1, 0.4 }, { 1, -0.5, 0.2 } -- para onde aponta o cotovelo

-- a arma na mão direita, em (x, y, z): `up` graus acima do chão e virada `left` graus para a esquerda (90 em pé, 0 para a frente); roll = rodada nela mesma
local function arming(b: Body, x: number, y: number, z: number, up: number, left: number, pole: V?, roll: number?)
	local m = turn({ up - 90, 0, left })
	hold(b, "Right", x, y, z, pole or OUT, if roll then mul(m, turn({ 0, roll, 0 })) else m, b.tool)
end

-- os dedos (e o que sai deles) apontando para `d`, no quadro do boneco
local function finger(b: Body, side: string, d: V)
	local y = Rig.unit({ -d[1], -d[2], -d[3] })
	local z = { -y[1] * y[3], -y[2] * y[3], 1 - y[3] * y[3] }
	z = if Rig.dot(z, z) < 0.05 then { 0, 1, 0 } else Rig.unit(z)
	local x = Rig.cross(y, z)
	aim(b, side, { x[1], y[1], z[1], x[2], y[2], z[2], x[3], y[3], z[3] })
end

-- em pé, carregando as coisas do jeito dele (Carry): é daí que ele cai e é aí que ele acaba de levantar
local function standing(style: Style): (b: Body) -> ()
	return function(b: Body)
		upright(b)
		style.Carry(b)
	end
end

---------------------------------------------------------------------
-- os jeitos que todos fazem, cada um com os números dele
---------------------------------------------------------------------

-- o golpe: { quando, { onde a mão está: x, y, z, a arma: acima do chão, para a esquerda }, tronco, cabeça }; other = o outro braço
local function strike(marks: { Mark }, other: (b: Body, u: number) -> ()): Fn
	return function(b: Body, u: number)
		local v = marked(u, marks)
		b.pose.Waist, b.pose.Neck = v[2], v[3]
		arming(b, v[1][1], v[1][2], v[1][3], v[1][4], v[1][5])
		other(b, u)
	end
end

-- o aviso do bote: cresce de braços abertos, espreme feito mola e treme. Tip e Low = o corpo; Puff e Fold = o tronco crescendo e dobrando; Stare = a cabeça
-- continua olhando para o ladrão; Arms(b, crescendo, espremido, tremendo)
local function ready(r: any): Fn
	return function(b: Body, u: number)
		local up, low = track(u, { { 0, 0 }, { 0.22, 1 }, { 0.38, 1 }, { 0.68, 0 }, { 1, 0 } }), smooth((u - 0.38) / 0.3)
		local shake = wave(9 * u) * smooth((u - 0.62) / 0.1)
		b.pose.Root = { 6 * up - r.Tip * low, 0, (r.Roll or 1.5) * shake, 0, 0.07 * up - r.Low * low, 0.06 * low }
		b.pose.Waist = { r.Puff * up - r.Fold * low + shake, 0, 0 }
		b.pose.Neck = { 4 * up + r.Stare * low, 0, -(r.Roll or 1.5) * shake }
		r.Arms(b, up, low, shake)
	end
end

-- a palma da mão não entra no chão: o corpo sobe o que falta
local function palms(b: Body)
	local r, o = Rig.chest(b)
	local low = 0.22
	for _, side in { "Right", "Left" } do
		local k = if side == "Right" then 1 else -1
		local up = mul(r, turn(get(b, side .. "Shoulder")))
		local shoulder, elbow = on(r, { 0.8 * b.wide * k, 3.12 * b.tall, 0 }), on(up, { 0.17 * b.wide * k, -0.6 * b.tall, 0 })
		local fore = mul(up, turn(get(b, side .. "Elbow")))
		local wrist, palm = on(fore, { 0, -0.6 * b.tall, 0 }), on(mul(fore, turn(get(b, side .. "Wrist"))), { b.grip[1] * k, b.grip[2], 0 })
		low = math.min(low, o[2] + shoulder[2] + elbow[2] + wrist[2] + palm[2])
	end
	b.pose.Root[5] += (0.22 - low) / b.tall
end

-- o voo: sai como o aviso acabou, sobe um pouco e cai de barriga. Low = a altura no chão (a barriga de cada um), Pitch, Arch e Stare = o corpo, as costas e a cabeça
-- na chegada; Limbs(b, u) = braços e pernas
local function fly(r: any): Fn
	return function(b: Body, u: number)
		local y = if u < 0.6 then track(u, { { 0, 0 }, { 0.24, 0.5 }, { 0.6, 0.34 } }) else 0.34 + (r.Low - 0.34) * ((u - 0.6) / 0.4) ^ 2
		b.pose.Root = { track(u, { { 0, -34 }, { 0.24, -66 }, { 0.6, -84 }, { 1, r.Pitch } }), 0, (r.Roll or 0) * wave(u), 0, y, 0 }
		b.pose.Waist = { track(u, { { 0, -20 }, { 0.24, 6 }, { 1, r.Arch } }), 0, 0 }
		b.pose.Neck = { track(u, { { 0, 30 }, { 0.3, 38 }, { 1, r.Stare } }), 0, 0 }
		r.Limbs(b, u)
		if u < 0.3 then
			float(b) -- o pé que empurra o chão
		end
	end
end

local DOWN = 1.6
-- de quatro e agachado, no caminho de levantar
local function four(b: Body)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { -52, 0, 0, 0, -0.7, 0.1 }, { -22, 0, 0 }, { 24, 0, 0 }
	limbs(b, { 74, 6, 112, 0 }, { 40, 6, 92, -20 }, { 78, 10, 10 }, { 78, 10, 10 })
end

local function squat(b: Body)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { -14, 0, 0, 0, -0.46, 0.1 }, { -24, 0, 0 }, { 14, 0, 0 }
	limbs(b, { 62, 4, 90, 42 }, { 62, 4, 90, 42 }, { 34, 14, 40 }, { 34, 14, 40 })
end

-- de cara no chão: começa onde o voo acabou, quica, fica deitado (Lie(b, w): w vai e volta enquanto ele espera) e levanta. Bounce e Tilt = o quique; Keep = o que
-- ele não larga nem para levantar
local function down(r: any): Fn
	local flight, stood = fly(r), standing(r)
	return function(b: Body, u: number)
		local t = u * DOWN
		r.Lie(b, wave((t - 0.62) / 0.24) * during(t, 0.36, 1, 0.12))
		if t < 0.4 then
			local from = posed(b, function(o: Body)
				flight(o, 1)
			end)
			b.pose = mix(from, b.pose, smooth(t / 0.36))
			local bump = hill(t, 0, 0.26) + 0.35 * hill(t, 0.26, 0.4)
			b.pose.Root[1] -= r.Tilt * bump
			b.pose.Root[5] += r.Bounce * bump
			b.pose.Neck[1] += 14 * bump
		elseif t > 0.86 then
			b.pose = mix(b.pose, posed(b, four), smooth((t - 0.92) / 0.24))
			b.pose = mix(b.pose, posed(b, squat), smooth((t - 1.12) / 0.24))
			b.pose = mix(b.pose, posed(b, stood), smooth((t - 1.32) / 0.27))
			if t > 1 then
				float(b)
			end
			if r.Keep then
				over(b, smooth((t - 0.86) / 0.1) * (1 - smooth((t - 1.32) / 0.27)), r.Keep)
			end
		end
		palms(b)
	end
end

-- fechando a rua: de pernas abertas, gingando de um pé para o outro
local function brace(r: any): Fn
	return function(b: Body, u: number)
		local s, c = wave(u), math.cos(2 * TAU * u)
		b.pose.Root = { 0, 0, r.Sway * s, r.Side * s, -r.Low - 0.04 * c, 0 }
		b.pose.Waist = { r.Lean, 0, -0.8 * r.Sway * s }
		b.pose.Neck = { r.Stare, 0, -0.4 * r.Sway * s }
		foot(b, "Right", r.Wide, r.Step * math.max(0, -s), -b.toe, -14 * math.max(0, -s), 14)
		foot(b, "Left", -r.Wide, r.Step * math.max(0, s), -b.toe, -14 * math.max(0, s), 14)
		r.Arms(b, s, c)
	end
end

-- a queda: cada um cai do seu jeito (Drop(b, k, no ar, quicando)) e acaba sentado e tonto. Fold = em que parte da queda o corpo dobra para sentar
local function tumble(style: Style): Fn
	local sit: Sit, fold: V, stood = style.Sit, style.Fold, standing(style)
	return function(b: Body, u: number)
		local t = u * (FALL + SPIN)
		local k = math.clamp(t / FALL, 0, 1)
		dizzy(b, sit, math.max(0, t - FALL) / SPIN, smooth((t - FALL * 0.86) / 0.3))
		if k < 1 then
			b.pose = mix(posed(b, stood), b.pose, smooth((k - fold[1]) / (fold[2] - fold[1])))
			style.Drop(b, k, hill(k, 0, 0.62), hill(k, 0.62, 1))
			float(b)
		end
	end
end

-- levanta e se limpa: Clean(b, u) nos últimos tempos
local function rise(style: Style): Fn
	local up = Rig.getUp(style.Sit, style.Up, style.UpHop)
	return function(b: Body, u: number)
		up(b, u)
		over(b, smooth((u - 0.5) / 0.2), style.Carry)
		over(b, during(u, 0.56, 0.99, 0.11), function(o: Body)
			style.Clean(o, u)
		end)
	end
end

-- o andar do ClipRig, com o joelho batendo um no outro (Knock) e o que vem depois dele (After(b, parte da passada, m, c))
local function stride(g: any): Fn
	local walk = Rig.gait(g)
	return function(b: Body, loop: number)
		walk(b, loop)
		if g.Knock then
			knees(b, g.Knock)
		end
		if g.After then
			local u = loop * g.Loops
			g.After(b, u, math.cos(TAU * (u - g.Duty / 2)), math.cos(TAU * u))
		end
	end
end

-- os quadros do passo: os do beats; com Long (perna comprida), mais um logo que o pé pisa e outro antes de sair, senão a sola afunda entre um e outro
local function steps(g: any): V
	local out = Rig.beats(g)
	if g.Long then
		for k = 0, 2 * g.Loops - 1 do
			for _, at in { 0.125, 0.875 } do
				table.insert(out, (k * 0.5 + at * g.Duty) / g.Loops)
			end
		end
		table.sort(out)
	end
	return out
end

---------------------------------------------------------------------
-- cada um do seu jeito
---------------------------------------------------------------------

local STYLES: { [string]: Style } = {}
PoliceClips.Styles = STYLES

-- SOLDADO NOVATO: perna de macarrão. Ombro a 2,81, alcança 1,32; o quepe em cima das orelhas, a 4,2
do
	local function hat(b: Body) -- a mão esquerda na aba, em cima da orelha
		head(b, "Left", 1.02, 4.12, -0.2, { 1, -0.2, 0 })
	end
	local SIDE = -75 -- o macarrão é mole: assim ele pende para fora, e não na frente do rosto
	local function noodle(b: Body, wobble: number) -- largado na frente
		arm(b, "Right", { 14, 13, 38 }, { wobble, 0, 0 })
	end
	local bote = {
		Tip = 18, Low = 0.13, Puff = 12, Fold = 42, Stare = 50, Roll = 4,
		Arms = function(b: Body, up: number, low: number, shake: number)
			arm(b, "Right", { 20 + 130 * up - 96 * low, 12 + 50 * up + 34 * low, 30 - 10 * low + 4 * shake }, { 0, 0, 360 * low * (1 - low) }) -- (a ponta mole passa longe do chão)
			arm(b, "Left", { 20 + 130 * up - 96 * low, 12 + 34 * up + 34 * low, 30 - 10 * low - 4 * shake })
		end,
		-- nadando no ar: o macarrão na frente e as pernas batendo; no fim ele deita para o lado, que o chão está perto
		Pitch = -92, Arch = 12,
		Limbs = function(b: Body, u: number)
			local kick = wave(2.5 * u) * (1 - smooth((u - 0.8) / 0.2))
			local up = smooth(u / 0.24)
			legs(b, { 30 * (1 - up) - 8 + 26 * kick, 5, 24 + 14 * kick, -34 }, { -10 - 26 * kick, 5, 24 - 14 * kick, -34 })
			arm(b, "Right", { -40 + 200 * up, 12 + 12 * up, 12 }, { -84 * up, 0, 90 * math.max(1 - smooth((u - 0.1) / 0.16), smooth((u - 0.6) / 0.4)) })
			arm(b, "Left", { -40 + 204 * up, 12 - 4 * up, 12 })
		end,
	}
	STYLES.Novato = {
		Carry = function(b: Body)
			noodle(b, 0)
			arm(b, "Left", { 6, 9, 16 })
		end,
		Keep = function(b: Body) -- de quatro, o macarrão deitado no chão
			b.pose.RightWrist = { 4, 0, 90 }
		end,
		Sit = {
			Root = { 6, 0, 0, 0, -1.43, 0.2 }, Waist = { -10, 0, 0 }, R = { 0.66, 0.08, -1.2, 34, -14 }, L = { 0.66, 0.08, -1.2, 34, -14 }, Hands = { 0.8, 0.42, 0.45 },
			Hold = function(b: Body, a: number, c: number) -- os joelhos juntos, o macarrão pendurado e a mão no quepe, que não para
				knees(b, 34)
				arming(b, 1.05, 0.86, -0.5, 68 + 6 * a, -18 + 8 * c, nil, SIDE)
				hat(b)
			end,
		},
		-- marcha de quem acabou de aprender: joelho lá em cima, braço duro, o macarrão em pé do lado feito fuzil
		Walk = {
			Loops = 2, Step = 1.7, Duty = 0.26, Lift = 0.55, Land = -10, Off = -40, Air = -34, Track = 0.9, High = 0.01, Bounce = 0.11, Lean = 6, Head = -2, Nod = 6, Look = 30, Sway = 5, Twist = 8, Knock = 12,
			Arms = function(b: Body, _: number, m: number, c: number)
				arm(b, "Left", { 8 + 54 * c, 10, 10 })
				arming(b, 1.1, 1.84 + 0.05 * m, -0.42, 84, -8 + 6 * m, nil, SIDE)
			end,
		},
		-- os joelhos batendo um no outro, os pés para dentro, uma mão no quepe e o macarrão rodando
		Run = {
			Loops = 2, Step = 1.9, Duty = 0.2, Lift = 0.66, Land = -10, Off = -46, Air = -74, Out = -18, Track = 1.1, High = -0.1, Bounce = 0.17, Lean = -13, Head = 2, Nod = 6, Look = 12, Sway = 10, Side = 0.05, Twist = 9, Knock = 38,
			Arms = function(b: Body, u: number)
				b.pose.Neck[3] += 11 -- a cabeça tomba para a mão que segura o quepe
				hat(b)
				arm(b, "Right", { 92 + 34 * wave(u), 34 + 24 * math.cos(TAU * u), 34 - 16 * wave(u) }, { 14 * wave(u), 0, 0 })
			end,
		},
		-- treina a continência: bate, o quepe cai no olho, empurra para cima e confere se alguém viu
		Idle = function(b: Body, u: number)
			local up, push = during(u, 0.13, 0.5, 0.035), during(u, 0.42, 0.64, 0.05)
			local drop = track(u, { { 0.2, 0 }, { 0.235, 1 }, { 0.27, 0.85 }, { 0.5, 1 }, { 0.58, -0.3 }, { 0.66, 0 } })
			local look = track(u, { { 0.66, 0 }, { 0.71, 1 }, { 0.78, 1 }, { 0.83, -1 }, { 0.91, -1 }, { 0.97, 0 } })
			local s = track(u, { { 0, 1 }, { 0.08, 1 }, { 0.14, 0 }, { 0.6, 0 }, { 0.7, -1 }, { 0.92, -1 }, { 1, 1 } })
			local stiff = during(u, 0.12, 0.56, 0.05)
			rest(b, s, 0.36 - 0.1 * stiff, 6 + 22 * stiff)
			b.pose.Root[5] += 0.03 * stiff + 0.02 * hill(u, 0.6, 0.7)
			b.pose.Waist[1] += 10 * stiff
			b.pose.Neck = { 2 + 8 * stiff - 36 * drop, 36 * look, 2 * s + 6 * push - 4 * look }
			noodle(b, 3 * wave(3 * u))
			arm(b, "Left", { 6 - 6 * stiff, 9 + 14 * math.abs(look), 16 - 12 * stiff })
			over(b, up, function(o: Body)
				arming(o, 0.95, 3.86, -0.5, 84 + 14 * wave(14 * u) * (1 - smooth((u - 0.16) / 0.12)), -32, { 1, -0.4, 0.1 })
			end)
			over(b, push, function(o: Body)
				head(o, "Left", 0.72, 4.02, -0.95, { 1, -0.4, 0 })
			end)
		end,
		-- pula de joelho junto, o macarrão para o alto, e aponta tremendo
		Alert = function(b: Body, u: number)
			local up, point = hill(u, 0.08, 0.62), smooth((u - 0.3) / 0.22)
			b.pose.Root = { 4 * up, 0, 3 * wave(7 * u) * point, 0, 0.7 * up - 0.2 * during(u, 0, 0.16, 0.06) - 0.12 * point, 0 }
			b.pose.Waist = { 14 * up - 10 * point, 12 * point, 0 }
			b.pose.Neck = { 12 * up, -10 * point, 6 * wave(6 * u) * point }
			air(b, 0.4 + 0.14 * up, (0.7 * up + 0.4 * up) * b.tall, -b.toe + 0.3 * up, -34 * up, -18 * up)
			knees(b, 34 * up + 16 * point)
			arm(b, "Right", { 30 + 110 * smooth(u / 0.2) - 150 * point, 14 + 46 * smooth(u / 0.2) - 20 * point, 40 - 20 * up }, { 16 * wave(4 * u), 0, 0 })
			arm(b, "Left", { 30 + 110 * up * (1 - point) + 62 * point, 10 + 30 * up * (1 - point), 40 - 36 * point }, { 0, 0, 5 * wave(8 * u) * point })
		end,
		-- fecha os olhos, vira a cara e bate com as duas mãos: o macarrão quica
		SwingA = strike({
			{ 0, { 1.3, 3.85, -0.1, 104, -20 }, { 14, -14, 0 }, { 8, 6, 0 } },
			{ 0.16, { 0.16, 2.5, -1.25, -6, 8 }, { -28, 0, 0 }, { 18, -42, 6 } },
			{ 0.3, { 0.16, 3.1, -1.12, 62, 8 }, { -12, 0, 0 }, { 10, -42, 6 } },
			{ 0.44, { 0.16, 2.5, -1.25, 0, 8 }, { -26, 0, 0 }, { 18, -38, 6 } },
			{ 0.58, { 0.2, 2.75, -1.2, 26, 6 }, { -20, 0, 0 }, { 12, -20, 2 } },
			{ 1, { 0.95, 1.95, -0.7, 44, -8 }, { -4, 0, 0 }, { 2, 0, 0 } },
		}, function(b: Body, u: number)
			local v = b.pose.Waist
			hand(b, "Left", -0.12, 2.4 + 0.045 * (v[1] + 28), -1.16 + 0.02 * (v[1] + 28), { 0.6, -1, 0.2 })
			over(b, smooth((u - 0.56) / 0.36), function(o: Body)
				arm(o, "Left", { 6, 9, 16 })
			end)
		end),
		-- espanador: roda o corpo para um lado e para o outro
		SwingB = strike({
			{ 0, { 1.5, 2.95, -0.2, 14, -80 }, { 0, -40, 0 }, { 4, 30, 0 } },
			{ 0.16, { 0.3, 2.9, -1.25, 4, 4 }, { -10, 6, 0 }, { 6, -6, 0 } },
			{ 0.28, { -0.55, 2.85, -0.95, 0, 74 }, { -4, 46, 0 }, { 4, -34, 0 } },
			{ 0.46, { 0.4, 2.95, -1.25, 6, -6 }, { -10, -4, 0 }, { 6, 2, 0 } },
			{ 0.6, { 1.45, 2.95, -0.35, 14, -78 }, { 0, -38, 0 }, { 4, 28, 0 } },
			{ 1, { 0.95, 1.95, -0.7, 44, -8 }, { -4, 0, 0 }, { 2, 0, 0 } },
		}, function(b: Body, u: number)
			arm(b, "Left", { 30 + 40 * hill(u, 0, 0.9), 70 * hill(u, -0.2, 1), 30 })
		end),
		-- encolhe de joelho junto, as duas mãos segurando o quepe
		Hit = function(b: Body, u: number)
			local k = track(u, { { 0, 0.4 }, { 0.2, 1 }, { 0.6, 0.85 }, { 1, 0 } })
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 0, 7 * k, 0, -0.3 * k, 0.14 * k }, { -22 * k, 6 * k, 6 * k }, { -20 * k, 0, 8 * k }
			stand(b, { 0.42, -0.6, -10 * k, -16 * k })
			knees(b, 36 * k)
			head(b, "Left", 1.0, 3.95, -0.3, { 1, -0.2, 0 })
			arming(b, 1.05 + 0.4 * k, 2.1 + 0.5 * k, -0.7, 50 + 24 * k, -46 * k, nil, SIDE * k)
		end,
		Fold = { 0.02, 0.62 },
		-- desmonta feito macarrão: os joelhos dobram e o corpo balança até sentar
		Drop = function(b: Body, k: number, high: number, bump: number)
			b.pose.Root[1] += 10 * high + 6 * bump
			b.pose.Root[3] += 22 * math.sin(3.4 * math.pi * k) * (1 - k)
			b.pose.Waist[3] -= 30 * math.sin(3.4 * math.pi * k) * (1 - k)
			b.pose.Neck[3] += 34 * math.sin(3.4 * math.pi * k + 0.6) * (1 - k)
			b.pose.Root[5] += 0.12 * bump
			knees(b, 30 * high)
			b.pose.LeftShoulder[1] += 30 * high
			over(b, high, function(o: Body)
				arming(o, 1.75, 2.9 - 1.1 * k, -0.3, 50 + 40 * math.sin(3.4 * math.pi * k), -48, nil, SIDE)
			end)
		end,
		Up = { { 0, 0 }, { 0.18, 0.16 }, { 0.26, 0.08 }, { 0.56, 1 } }, UpHop = 0.18,
		-- empurra o quepe para cima com a mão e estufa o peito, como se nada fosse
		Clean = function(b: Body, u: number)
			b.pose.Waist[1], b.pose.Neck[1] = 6, -14 + 30 * smooth((u - 0.7) / 0.14)
			head(b, "Left", 0.7, 4.0, -0.95, { 1, -0.4, 0 })
		end,
		-- mãos no joelho, os joelhos se segurando um no outro e o quepe pesando
		Tired = function(b: Body, u: number)
			local puff = wave(u)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -6, 0, 0, 0, -0.27 + 0.03 * puff, 0.14 }, { -38 + 6 * puff, 0, 0 }, { 34 + 4 * puff, 0, 6 * puff }
			stand(b, { 0.5, -0.62, 0, -16 })
			knees(b, 30)
			hand(b, "Left", 0.4, 1.32 + 0.02 * puff, -0.66, { 1, 0.4, 0.4 })
			arming(b, 0.42, 1.36 + 0.02 * puff, -0.68, 34 + 5 * puff, -30, { 1, 0.4, 0.4 })
		end,
		-- pula, pula, com o macarrão rodando do lado feito hélice
		Gloat = function(b: Body, u: number)
			local on_ = during(u, 0, 0.98, 0.08)
			local hop = math.abs(wave(1.5 * u)) * on_
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 14 * wave(1.5 * u) * on_, 0, 0, 0.5 * hop - 0.1 * on_, 0 }, { 10 * hop, 0, 0 }, { 8 * hop, 0, 10 * wave(1.5 * u) * on_ }
			air(b, 0.38 + 0.3 * hop, 0.5 * hop * b.tall, -b.toe + 0.2 * hop, -36 * hop, 10)
			knees(b, 24 * hop)
			noodle(b, 0)
			arm(b, "Left", { 6 + 154 * on_, 9 + 20 * hop + 6 * on_, 16 + 8 * on_ })
			over(b, on_, function(o: Body)
				arming(o, 1.52, 3.2 + 0.5 * hop * b.tall, -0.15, 90 + 720 * smooth((u - 0.06) / 0.88), -16)
			end)
		end,
		Brace = {
			Wide = 0.78, Sway = 8, Side = 0.2, Low = 0.3, Step = 0.16, Lean = -10, Stare = 12,
			Arms = function(b: Body, s: number, c: number)
				knees(b, 26 + 6 * c)
				arming(b, 1.9, 2.75 + 0.16 * s, -0.3, 14 + 6 * c, -82)
				arm(b, "Left", { 26, 86 - 8 * s, 14 })
			end,
		},
		Bote = bote,
		Low = -1.24, Stare = 42, Bounce = 0.3, Tilt = 16,
		-- deitado de barriga, birra: bate as pernas e o macarrão
		Lie = function(b: Body, w: number)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -90, 0, 0, 0, -1.24, 0 }, { 6, 0, 0 }, { 40, 0, 10 * w }
			legs(b, { -4, 10, 34 + 34 * w, -20 }, { -4, 10, 34 - 34 * w, -20 })
			arm(b, "Right", { 160 + 6 * w, 24, 12 }, { -84 + 12 * w, 0, 90 })
			arm(b, "Left", { 150 - 8 * w, 40, 24 })
		end,
	}
end

-- CABO MAGRELA: girafa. Ombro a 3,81, alcança 1,78; o pescoço dobra a 4,15 e os olhos ficam a 5,5
do
	local function glasses(b: Body) -- o binóculo de cabo no olho: vai com a cabeça
		local n = get(b, "Neck")
		local w = get(b, "Waist")
		local at = on(turn(n), { 0, 0.6, -1.24 })
		touch(b, "Left", -at[1] + 0.02, at[2] + 4.15, at[3], { 1, -0.5, 0.1 })
		aim(b, "Left", mul(turn(w), mul(turn(n), turn({ 6, 0, 0 }))), b.tool)
	end
	local bote = {
		Tip = 14, Low = 0.12, Puff = 14, Fold = 52, Stare = 52,
		-- abre as asas compridas e encolhe
		Arms = function(b: Body, up: number, low: number, shake: number)
			arm(b, "Right", { 10 + 60 * up - 60 * low, 14 + 86 * up + 62 * low, 30 - 24 * up - 20 * low + 3 * shake })
			arm(b, "Left", { 10 + 60 * up - 60 * low, 14 + 86 * up + 62 * low, 30 - 24 * up - 20 * low - 3 * shake })
		end,
		Pitch = -92, Arch = 8,
		-- reta feito flecha: o cassetete é a ponta, o outro braço vai junto do corpo
		Limbs = function(b: Body, u: number)
			local up = smooth(u / 0.26)
			legs(b, { 40 * (1 - up) - 8, 3, 40 * (1 - up) + 4, -44 }, { -14 + 5 * wave(3 * u) * (1 - u), 3, 6, -44 })
			arm(b, "Right", { -40 + 208 * up, 60 - 50 * up, 6 }, { -86 * up, 0, 0 })
			arm(b, "Left", { -40 + 44 * up, 60 - 40 * up, 8 }, { -86 * up, 0, 0 })
		end,
	}
	local function scope(b: Body) -- o binóculo na altura do umbigo
		touch(b, "Left", 0.28, 2.7, -0.95, ELBOW)
		finger(b, "Left", { 0.5, 0.1, -1 })
	end
	local function club(b: Body) -- o cassetete comprido do lado do corpo, apontando para baixo e para fora: de frente dá para ver ele inteiro
		arming(b, 1.0, 2.36, -0.22, -54, -52)
	end
	local function wings(b: Body, flap: number) -- os braços para trás feito asa, com o cassetete e o binóculo na ponta
		arm(b, "Right", { -50 + 6 * flap, 42 + 17 * flap, 18 }, { -80, 0, 0 })
		arm(b, "Left", { -50 + 6 * flap, 42 + 17 * flap, 18 }, { -80, 0, 0 })
	end
	STYLES.Magrela = {
		Carry = function(b: Body)
			club(b)
			scope(b)
		end,
		Keep = function(b: Body) -- levanta com uma mão só: a outra salva o binóculo
			arm(b, "Left", { 16, 86, 24 }, { -80, 0, 0 })
		end,
		Sit = {
			Root = { 14, 0, 0, 0, -1.5, 0.35 }, Waist = { -8, 0, 0 }, R = { 0.42, 0.1, -2.1, 42, 10 }, L = { 0.62, 0.1, -1.75, 40, 22 }, Hands = { 0.85, 0.46, 0.8 },
			Hold = function(b: Body, a: number, c: number) -- o pescoço roda feito mola
				b.pose.Neck = { -4 + 20 * c, 12 * a, 26 * a }
				arming(b, 0.98, 0.5, 0.55, 14, -40)
			end,
		},
		-- passo comprido sem pressa, a cabeça indo e vindo feito pomba
		Walk = {
			Loops = 2, Step = 1.85, Duty = 0.26, Lift = 0.5, Land = -18, Off = -44, Air = -30, Track = 0.5, High = -0.05, Bounce = 0.1, Lean = -4, Head = 0, Nod = 9, Look = 40, Peer = 8, Sway = 4, Twist = 8,
			Arms = function(b: Body, _: number, m: number, c: number)
				arm(b, "Right", { 6 - 30 * c, 10, 16 }, { -10 * c, 0, 0 })
				touch(b, "Left", 0.3, 2.75 + 0.05 * m, -0.95, ELBOW)
				finger(b, "Left", { 0.5, 0.1, -1 })
			end,
		},
		-- avestruz: pernão para a frente, o corpo deitado, o pescoço esticado que vai e vem e as asas batendo
		Run = {
			Loops = 2, Long = true, Step = 2.12, Duty = 0.19, Lift = 0.9, Land = -12, Off = -50, Air = -78, Track = 0.5, High = -0.1, Bounce = 0.24, Lean = -34, Head = 12, Nod = 11, Look = 10, Sway = 3, Twist = 6,
			Arms = function(b: Body, u: number)
				wings(b, wave(2 * u))
			end,
		},
		-- o binóculo no olho: confere um lado, confere o outro
		Idle = function(b: Body, u: number)
			local spy = during(u, 0.1, 0.86, 0.06)
			local look = track(u, { { 0.16, 0 }, { 0.25, 1 }, { 0.42, 1 }, { 0.55, -1 }, { 0.74, -1 }, { 0.83, 0 } })
			local bob = during(u, 0.28, 0.4, 0.04) + during(u, 0.58, 0.7, 0.04)
			local s = track(u, { { 0, 1 }, { 0.12, 1 }, { 0.26, -1 }, { 0.44, -1 }, { 0.56, 1 }, { 1, 1 } })
			rest(b, s, 0.33, 8)
			b.pose.Waist = { -2 - 5 * spy, 30 * look, -3 * s }
			b.pose.Neck = { 2 - 6 * bob + 5 * during(u, 0.88, 0.99, 0.05), 20 * look, -5 * look }
			club(b)
			scope(b)
			over(b, spy, glasses)
		end,
		-- o pescoço espicha para trás, as pernas abrem no ar, e o cassetete comprido aponta
		Alert = function(b: Body, u: number)
			local up, point = hill(u, 0.06, 0.6), smooth((u - 0.34) / 0.2)
			b.pose.Root = { 0, 0, 0, 0, 0.6 * up - 0.18 * during(u, 0, 0.14, 0.05) - 0.06 * point, 0 }
			b.pose.Waist, b.pose.Neck = { 12 * up - 12 * point, 14 * point, 0 }, { 26 * up - 14 * point, -12 * point, 0 }
			local y = 0.6 * up * b.tall
			foot(b, "Right", 0.33, y + 0.5 * up, -b.toe - 0.9 * up, 24 * up, 6)
			foot(b, "Left", -0.33, y + 0.3 * up, -b.toe + 0.9 * up, -60 * up, 6)
			arm(b, "Left", { 20 + 90 * up - 60 * point, 14 + 60 * up + 20 * point, 60 - 40 * up })
			arm(b, "Right", { 20 + 90 * up * (1 - point) + 78 * point, 14 + 60 * up * (1 - point), 40 - 36 * point }, { -80 * point, 0, 60 * up * (1 - point) })
		end,
		-- chicotada lá do alto, e o pescoço vai junto
		SwingA = strike({
			{ 0, { 0.6, 5.35, 0.3, 124, 0 }, { 18, -8, 0 }, { 14, 0, 0 } },
			{ 0.16, { 0.3, 3.7, -1.6, -14, 6 }, { -34, 6, 0 }, { -6, 0, 0 } },
			{ 0.32, { 0.2, 2.5, -1.35, -52, 10 }, { -48, 8, 0 }, { 12, 0, 0 } },
			{ 0.5, { 0.24, 2.7, -1.35, -40, 8 }, { -42, 6, 0 }, { 20, 0, 0 } },
			{ 1, { 0.75, 2.5, -0.6, 30, 0 }, { -6, 0, 0 }, { 4, 0, 0 } },
		}, function(b: Body, u: number)
			arm(b, "Left", { -30 - 30 * hill(u, 0, 0.8), 34 + 30 * hill(u, 0, 0.8), 20 })
		end),
		-- esgrima: em guarda, uma estocada, duas estocadas
		SwingB = strike({
			{ 0, { 0.75, 3.55, -0.3, 6, 0 }, { 6, -36, 0 }, { 4, 32, 0 } },
			{ 0.16, { 0.2, 3.6, -2.5, 2, 4 }, { -24, 30, 0 }, { 12, -26, 0 } },
			{ 0.32, { 0.6, 3.6, -0.9, 8, 0 }, { 0, -14, 0 }, { 4, 12, 0 } },
			{ 0.46, { 0.2, 3.8, -2.5, 6, 4 }, { -24, 32, 0 }, { 12, -28, 0 } },
			{ 0.62, { 0.5, 3.6, -1.2, 40, 0 }, { -6, 0, 0 }, { 4, 0, 0 } },
			{ 1, { 0.75, 2.5, -0.6, 30, 0 }, { -6, 0, 0 }, { 4, 0, 0 } },
		}, function(b: Body, u: number)
			local up = 1 - smooth((u - 0.6) / 0.4)
			arm(b, "Left", { -34 * up, 14 + 92 * up, 20 + 46 * up }, { -50 * up, 0, 0 })
		end),
		-- o pescoço chicoteia para trás e volta
		Hit = function(b: Body, u: number)
			local k = track(u, { { 0, 0.4 }, { 0.2, 1 }, { 0.55, 0.7 }, { 1, 0 } })
			local whip = track(u, { { 0, 0.3 }, { 0.2, 1 }, { 0.5, -0.7 }, { 0.75, 0.3 }, { 1, 0 } })
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, -14 * k, 0, 0, -0.2 * k, 0.16 * k }, { 8 * k, -10 * k, 8 * k }, { 40 * whip, 0, 20 * whip }
			stand(b, { 0.33, -0.5, -22 * k, 0 }, { 0.36, -0.7, 0, 10 })
			arm(b, "Right", { 20 + 40 * k, 14 + 50 * k, 30 })
			arm(b, "Left", { 20 + 50 * k, 14 + 60 * k, 60 })
		end,
		Fold = { 0.42, 0.7 },
		-- escorrega na casca de banana: reta, de pernas para o alto, e só dobra quando senta
		Drop = function(b: Body, k: number, high: number, bump: number)
			b.pose.Root[1] += 58 * hill(k, 0, 0.72)
			b.pose.Root[5] += 0.34 * high + 0.1 * bump
			b.pose.Neck[1] -= 34 * high - 20 * bump
			b.pose.RightHip[1] += 46 * hill(k, 0.1, 0.8)
			b.pose.LeftHip[1] += 24 * hill(k, 0.1, 0.7)
			b.pose.RightShoulder[1] += 120 * high
			b.pose.LeftShoulder[1] += 90 * high
			b.pose.RightShoulder[3] += 40 * high
			b.pose.LeftShoulder[3] -= 46 * high
		end,
		Up = { { 0, 0 }, { 0.24, 0.3 }, { 0.58, 1 } }, UpHop = 0,
		-- sacode o pescoço e bate a poeira do joelho
		Clean = function(b: Body, u: number)
			b.pose.Neck = { 4, 0, 22 * wave(5 * u) }
			b.pose.Waist[1] = -14
			hand(b, "Left", 0.34, 2.05 + 0.18 * wave(5 * u), -0.55, ELBOW)
		end,
		-- dobrada no meio, só o pescoço ainda olha para a frente
		Tired = function(b: Body, u: number)
			local puff = wave(u)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -8, 0, 0, 0, -0.17 + 0.02 * puff, 0.16 }, { -54 + 8 * puff, 0, 0 }, { 26 + 12 * puff, 0, 9 * wave(u + 0.2) }
			stand(b, { 0.36, -0.6, 0, 8 })
			hand(b, "Left", 0.4, 1.75 + 0.02 * puff, -0.52, WING)
			arming(b, 0.42, 1.78 + 0.02 * puff, -0.55, -20, -36, WING)
		end,
		-- a dança do avestruz: a cabeça vai e vem e as asas batem
		Gloat = function(b: Body, u: number)
			local full = during(u, 0, 0.98, 0.08)
			local s, peck = wave(2 * u) * full, wave(4 * u) * full
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 16 * s, 0, 0, -0.1 * full + 0.05 * peck, 0 }, { -20 * full - 6 * peck, 0, 0 }, { 14 * full + 20 * peck, 0, 6 * s }
			foot(b, "Right", 0.36, 0.7 * math.max(0, s), -b.toe - 0.1, -20 * math.max(0, s), 10)
			foot(b, "Left", -0.36, 0.7 * math.max(0, -s), -b.toe - 0.1, -20 * math.max(0, -s), 10)
			club(b)
			scope(b)
			over(b, full, function(o: Body)
				wings(o, 1.4 * peck)
			end)
		end,
		Brace = {
			Wide = 0.95, Sway = 6, Side = 0.18, Low = 0.26, Step = 0.16, Lean = -8, Stare = 6,
			Arms = function(b: Body, s: number, c: number)
				b.pose.Neck[3] = 20 * s
				arming(b, 2.3, 3.8 + 0.34 * s, -0.3, 6 + 4 * c, -84)
				hold(b, "Left", 2.3, 3.8 - 0.34 * s, -0.3, OUT, turn({ -84 - 4 * c, 0, 84 }), b.tool)
			end,
		},
		Bote = bote,
		Low = -1.36, Stare = 46, Bounce = 0.24, Tilt = 10,
		-- estirada no chão inteiro, a cabeça levanta e cai
		Lie = function(b: Body, w: number)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -91, 0, 0, 0, -1.4, 0 }, { 2, 0, 0 }, { 42 + 8 * w, 0, 7 * w }
			legs(b, { -2, 12, 4 + 8 * math.max(0, w), -50 }, { -2, 12, 30 - 26 * w, -40 })
			arm(b, "Right", { 168, 12, 8 }, { -86, 0, 0 })
			arm(b, "Left", { 4, 22, 10 }, { -86, 0, 0 })
		end,
	}
end

-- TENENTE VASSOURA: peito de pombo e o bigode que bate asa. Ombro a 3,18, alcança 1,49; o bigode a 4, a ponta a 1,4 do meio
do
	local function comb(b: Body, q: number) -- a mão esquerda do nariz até a ponta do bigode
		head(b, "Left", 0.42 + 1.02 * q, 3.86 + 0.34 * q, -1.12 + 0.46 * q, { 1, -0.7, 0.2 }, { 0, 0, 20 * q })
	end
	local bote = {
		Tip = 16, Low = 0.12, Puff = 24, Fold = 46, Stare = 50, Roll = 7,
		-- enche o peito, e os braços vão para trás feito avião
		Arms = function(b: Body, up: number, low: number, shake: number)
			arm(b, "Right", { 14 - 30 * up - 72 * low, 14 + 40 * up + 14 * low, 24 - 18 * low + 2 * shake })
			arm(b, "Left", { 14 - 30 * up - 72 * low, 14 + 40 * up + 14 * low, 24 - 18 * low - 2 * shake })
		end,
		Pitch = -90, Arch = 14,
		-- voa de peito, batendo as asas
		Limbs = function(b: Body, u: number)
			local up, flap = smooth(u / 0.24), wave(4 * u) * (1 - smooth((u - 0.8) / 0.2))
			b.pose.Neck[3] = 10 * flap
			legs(b, { 36 * (1 - up) - 10, 5, 34 * (1 - up) + 10, -40 }, { -14, 5, 14, -40 })
			arm(b, "Right", { -50 + 58 * up, 16 + 66 * up + 26 * flap, 10 }, { -84 * up, 0, 0 })
			arm(b, "Left", { -50 + 58 * up, 16 + 66 * up + 26 * flap, 10 })
		end,
	}
	STYLES.Bigode = {
		Carry = function(b: Body)
			arm(b, "Left", { -4, 18, 34 }, { 0, 0, 20 })
			arming(b, 0.98, 2.35, -0.95, 62, 0)
		end,
		Sit = {
			Root = { 8, 0, 0, 0, -1.44, 0.25 }, Waist = { 2, 0, 0 }, R = { 0.72, 0.1, -1.4, 34, 26 }, L = { 0.72, 0.1, -1.4, 34, 26 }, Hands = { 1.0, 0.44, 0.45 },
			Hold = function(b: Body, a: number, c: number) -- o bigode murcha para um lado e para o outro
				b.pose.Neck = { -8 + 10 * c, 8 * a, 30 * a }
				arming(b, 1.02, 0.5, 0.2, 10, -30)
			end,
		},
		-- desfile: peito na frente, a perna dura e o cassetete de baliza
		Walk = {
			Loops = 2, Step = 1.65, Duty = 0.27, Lift = 0.36, Land = 14, Off = -34, Air = 6, Track = 0.6, High = 0, Bounce = 0.08, Lean = 10, Head = 2, Look = 24, Sway = 5, Side = 0.04, Twist = 10,
			Arms = function(b: Body, _: number, m: number, c: number)
				b.pose.Neck[3] = 5 * m
				arm(b, "Left", { 10 + 38 * c, 12, 14 })
				arming(b, 0.72, 2.75 + 0.42 * m, -1.12, 78 - 22 * m, 12)
			end,
		},
		-- peito estufado, passinho miúdo e rapidíssimo, as mãos de pinguim, e o bigode batendo asa
		Run = {
			Loops = 2, Step = 1.32, Duty = 0.2, Lift = 0.34, Land = -10, Off = -40, Air = -44, Out = 8, Track = 0.75, High = -0.04, Bounce = 0.1, Lean = 17, Head = -8, Look = 0, Sway = 6, Side = 0.05, Twist = 5,
			Arms = function(b: Body, u: number, m: number)
				b.pose.Neck[3] = 17 * m
				arm(b, "Left", { -20 + 8 * m, 36 + 12 * m, 14 }, { 0, 0, 62 })
				arming(b, 1.0, 2.95 + 0.06 * m, -1.3, 26 + 8 * wave(2 * u), -6)
			end,
		},
		-- penteia o bigode duas vezes, admira, e gira o cassetete para lá e para cá
		Idle = function(b: Body, u: number)
			local groom = during(u, 0.08, 0.46, 0.05)
			local q = if u < 0.27 then smooth((u - 0.13) / 0.12) else smooth((u - 0.31) / 0.12)
			q *= 1 - during(u, 0.255, 0.3, 0.02)
			local twirl = track(u, { { 0.52, 0 }, { 0.68, 1 }, { 0.72, 1 }, { 0.88, 0 } })
			local s = track(u, { { 0, -1 }, { 0.1, -1 }, { 0.5, -1 }, { 0.6, 1 }, { 0.9, 1 }, { 1, -1 } })
			local puff = during(u, 0.5, 0.94, 0.08)
			rest(b, s, 0.36, 14)
			b.pose.Waist = { 5 + 7 * puff + 1.5 * wave(3 * u), 0, -3 * s }
			b.pose.Neck = { 3 + 5 * groom, -10 * groom + 14 * puff, 8 * groom * (1 - q) + 5 * wave(4 * u) * puff }
			arm(b, "Left", { -8, 20, 60 }, { 0, 0, 20 }) -- a outra mão nas costas
			arming(b, 0.98, 2.35 + 0.3 * puff, -0.95, 62 + 720 * twirl, 0)
			over(b, groom, function(o: Body)
				comb(o, q)
			end)
		end,
		-- o peito enche, o bigode bate e o cassetete aponta: "alto lá!"
		Alert = function(b: Body, u: number)
			local up, point = hill(u, 0.06, 0.5), smooth((u - 0.3) / 0.16)
			b.pose.Root = { 0, 0, 0, 0, 0.42 * up - 0.14 * during(u, 0, 0.14, 0.05), 0 }
			b.pose.Waist = { 22 * smooth(u / 0.24) - 10 * point, 10 * point, 0 }
			b.pose.Neck = { 8 * up, -8 * point, 26 * wave(4 * u) * (1 - smooth((u - 0.6) / 0.3)) }
			air(b, 0.34 + 0.06 * up, 0.42 * up * b.tall, -b.toe, -36 * up, 10)
			arm(b, "Left", { -14 * smooth(u / 0.2), 14 + 20 * up, 20 }, { 0, 0, 50 * smooth(u / 0.2) })
			arm(b, "Right", { 14 + 120 * up * (1 - point) + 78 * point, 12, 50 - 46 * point }, { -84 * point, 0, 0 })
		end,
		-- de cima para o lado, e a volta girando o cassetete
		SwingA = strike({
			{ 0, { 1.25, 4.1, -0.1, 86, -34 }, { 10, -30, 0 }, { 4, 24, 0 } },
			{ 0.16, { 0.35, 3.3, -1.4, 6, 14 }, { -8, 10, 0 }, { 4, -8, 0 } },
			{ 0.3, { -0.25, 2.5, -1.2, -26, 58 }, { -14, 32, 0 }, { 6, -24, 0 } },
			{ 0.46, { 0.4, 2.9, -1.2, 120, 10 }, { 0, 10, 0 }, { 4, -8, 0 } },
			{ 0.7, { 0.85, 3.0, -1.0, 330, 0 }, { 10, 0, 0 }, { 2, 0, 0 } },
			{ 1, { 0.85, 2.6, -0.95, 420, 0 }, { 8, 0, 0 }, { 2, 0, 0 } },
		}, function(b: Body, u: number)
			arm(b, "Left", { -20, 30 + 20 * hill(u, 0, 0.7), 20 }, { 0, 0, 40 })
		end),
		-- de costas de mão, e termina em posição de sentido, com ele na frente do nariz
		SwingB = strike({
			{ 0, { -0.35, 3.5, -1.05, 24, 104 }, { 4, 36, 0 }, { 2, -28, 0 } },
			{ 0.16, { 0.5, 3.45, -1.4, 10, 0 }, { -4, -4, 0 }, { 4, 4, 0 } },
			{ 0.3, { 1.4, 3.35, -0.6, 6, -84 }, { 6, -36, 0 }, { 2, 28, 0 } },
			{ 0.52, { 0.5, 3.35, -1.35, 88, 0 }, { 14, 0, 0 }, { 0, 0, 0 } },
			{ 0.76, { 0.5, 3.35, -1.35, 90, 0 }, { 15, 0, 0 }, { 0, 0, 0 } },
			{ 1, { 0.85, 2.6, -0.95, 60, 0 }, { 8, 0, 0 }, { 2, 0, 0 } },
		}, function(b: Body, u: number)
			arm(b, "Left", { 20 - 30 * smooth(u / 0.4), 20 + 24 * hill(u, 0, 0.5), 16 }, { 0, 0, 20 })
		end),
		-- o peito murcha e a mão corre para segurar o bigode
		Hit = function(b: Body, u: number)
			local k = track(u, { { 0, 0.4 }, { 0.2, 1 }, { 0.6, 0.85 }, { 1, 0 } })
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 0, -6 * k, 0, -0.18 * k, 0.24 * k }, { -34 * k, 0, 0 }, { 4 * k, 0, 24 * wave(2.4 * u) * k }
			stand(b, { 0.36, -0.62, -14 * k, 12 })
			over(b, 1, function(o: Body)
				arm(o, "Right", { 30 + 30 * k, 16 + 30 * k, 40 })
				comb(o, 0.45)
			end)
		end,
		Fold = { 0.1, 0.64 },
		-- roda feito pião e acaba sentado
		Drop = function(b: Body, k: number, high: number, bump: number)
			b.pose.Root[2] += 360 * (1 - smooth(k / 0.74))
			b.pose.Root[3] += 12 * high
			b.pose.Root[5] += 0.16 * high + 0.12 * bump
			b.pose.Neck[3] += 26 * wave(2.5 * k) * (1 - k)
			b.pose.RightShoulder[3] += 76 * high
			b.pose.LeftShoulder[3] -= 76 * high
			b.pose.RightHip[1] += 26 * high
		end,
		Up = { { 0, 0 }, { 0.2, 0.2 }, { 0.58, 1 } }, UpHop = 0,
		-- desamassa o bigode e estufa o peito de novo
		Clean = function(b: Body, u: number)
			b.pose.Waist[1], b.pose.Neck[3] = 14 * smooth((u - 0.6) / 0.2), 8
			comb(b, smooth((u - 0.66) / 0.24))
		end,
		-- mãos na cintura, o peito enche e murcha, e o bigode acompanha
		Tired = function(b: Body, u: number)
			local puff = wave(u)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -4, 0, 0, 0, -0.2 + 0.05 * puff, 0.1 }, { -28 + 17 * puff, 0, 0 }, { 19 + 9 * puff, 0, 10 * wave(2 * u) }
			stand(b, { 0.46, -0.62, 0, 14 })
			hand(b, "Left", 0.5, 1.46 + 0.02 * puff, -0.55, WING)
			arming(b, 0.52, 1.5 + 0.02 * puff, -0.58, -14, -40, WING)
		end,
		-- gira o cassetete no alto e agradece à plateia
		Gloat = function(b: Body, u: number)
			local spin, bow = during(u, 0, 0.56, 0.08), during(u, 0.56, 0.96, 0.1)
			b.pose.Root = { 0, 0, 0, 0, -0.05 + 0.05 * math.abs(wave(3 * u)) * spin - 0.06 * bow, 0.06 * bow }
			b.pose.Waist, b.pose.Neck = { 16 * spin - 46 * bow, 0, 0 }, { 6 * spin + 16 * bow, 0, 16 * wave(5 * u) * spin }
			stand(b, { 0.34, -b.toe, 0, 14 }, { 0.34, -b.toe - 0.5 * bow, 22 * bow, 14 })
			arm(b, "Left", { -14 + 40 * bow, 30 + 50 * bow, 20 })
			arming(b, 1.95 - 1.55 * bow, 3.7 - 1.25 * bow, -0.3 - 0.9 * bow, 80 - 1080 * smooth(u / 0.56) + 1080 - 74 * bow, -24 + 54 * bow)
		end,
		Brace = {
			Wide = 0.7, Sway = 6, Side = 0.2, Low = 0.22, Step = 0.14, Lean = 12, Stare = -2,
			Arms = function(b: Body, s: number, c: number)
				b.pose.Neck[3] = 16 * s
				arm(b, "Right", { 14, 80 + 8 * s, 20 }, { -80, 0, 0 })
				arm(b, "Left", { 14, 80 - 8 * s, 20 }, { 0, 0, -50 - 10 * c })
			end,
		},
		Bote = bote,
		Low = -0.78, Stare = 24, Bounce = 0.34, Tilt = 14,
		-- em cima do peito feito gangorra: ora a cabeça, ora os pés
		Lie = function(b: Body, w: number)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -88 + 7 * w, 0, 0, 0, -0.78, 0 }, { 6, 0, 0 }, { 22 - 6 * w, 0, 12 * w }
			legs(b, { -10, 14, 18, -30 }, { -10, 14, 18, -30 })
			arm(b, "Right", { 14, 80 + 8 * w, 10 }, { -84, 0, 0 })
			arm(b, "Left", { 14, 80 - 8 * w, 10 })
		end,
	}
end

-- SARGENTO COXINHA: a barriga (até 1,6 para a frente) e a coxinha que não pode cair. Ombro a 3,03, 1,0 do meio; alcança 1,42; a boca a 3,66
do
	local function save(b: Body, sway: number) -- a coxinha lá no alto
		arm(b, "Left", { 158 + 4 * sway, 16 + 6 * sway, 14 }, { 0, 0, 4 * sway })
	end
	local function bite(b: Body) -- a ponta da coxinha na boca
		touch(b, "Left", 0.98, 2.98, -1.2, { 1, -0.8, 0.2 })
		finger(b, "Left", { 0.98, 0.56, 0.2 })
	end
	local bote = {
		Tip = 12, Low = 0.1, Puff = 14, Fold = 30, Stare = 36, Roll = 3,
		-- abre os braços feito urso, com a coxinha a salvo
		Arms = function(b: Body, up: number, low: number, shake: number)
			arm(b, "Right", { 20 + 110 * up - 64 * low, 16 + 40 * up + 56 * low, 30 - 14 * low + 3 * shake })
			arm(b, "Left", { 40 + 110 * up + 88 * low, 16 + 30 * up + 34 * low, 50 - 30 * up - 30 * low }, { 0, 0, 4 * shake })
		end,
		Pitch = -90, Arch = 8,
		-- barrigada de piscina: tudo aberto
		Limbs = function(b: Body, u: number)
			local up, n = smooth(u / 0.24), wave(3 * u) * (1 - smooth((u - 0.8) / 0.2))
			limbs(b, { 36 * (1 - up) - 6 + 12 * n, 10 + 16 * up, 30, -24 }, { -6 - 12 * n, 10 + 16 * up, 30, -24 }, { -40 + 130 * up, 20 + 56 * up + 10 * n, 14 }, { 128 + 36 * up, 40 - 12 * up, 16 })
		end,
	}
	local function snack(b: Body) -- a coxinha na altura do peito, com a ponta para cima
		touch(b, "Left", 1.12, 2.62, -1.12, { 1, -0.7, 0.2 })
		finger(b, "Left", { 0.4, 1, -0.2 })
	end
	local function club(b: Body) -- o cassetete grosso em pé do lado da barriga
		arming(b, 1.6, 2.05, -0.45, 58, -54)
	end
	STYLES.Coxinha = {
		Carry = function(b: Body)
			club(b)
			snack(b)
		end,
		Keep = function(b: Body)
			save(b, 0)
		end,
		Sit = {
			Root = { 18, 0, 0, 0, -1.4, 0.3 }, Waist = { -6, 0, 0 }, R = { 0.95, 0.1, -1.55, 32, 26 }, L = { 0.95, 0.1, -1.55, 32, 26 }, Hands = { 1.4, 0.44, 0.45 },
			Hold = function(b: Body, a: number, c: number) -- tonto, mas a coxinha está salva
				save(b, 2 * a)
				arming(b, 1.4, 0.5, 0.2, 12, -30 + 4 * c)
			end,
		},
		-- passeia de barriga, balançando, e a coxinha perto da boca
		Walk = {
			Loops = 2, Step = 1.55, Duty = 0.27, Lift = 0.32, Land = 6, Off = -30, Air = -6, Out = 16, Track = 1.2, High = -0.05, Bounce = 0.08, Lean = 8, Head = -2, Look = 26, Sway = 9, Side = 0.13, Twist = 6, Pump = 3,
			Arms = function(b: Body, _: number, m: number, c: number)
				arm(b, "Right", { 4 - 26 * c, 22, 20 })
				touch(b, "Left", 1.0, 2.75 + 0.05 * m, -1.2, { 1, -0.7, 0.2 })
				finger(b, "Left", { 0.45, 1, -0.1 })
			end,
		},
		-- a barriga sobe quando ele desce; uma mão rema, a outra não deixa a coxinha cair
		Run = {
			Loops = 2, Step = 1.7, Duty = 0.22, Lift = 0.42, Land = 0, Off = -36, Air = -34, Out = 18, Track = 1.2, High = -0.13, Bounce = 0.15, Lean = -3, Head = 6, Nod = -7, Look = 12, Sway = 11, Side = 0.14, Twist = 10, Pump = 11,
			Arms = function(b: Body, _: number, m: number, c: number)
				save(b, m)
				arm(b, "Right", { 14 - 58 * c, 26, 56 })
			end,
		},
		-- uma dentada, mastiga de olho fechado de tão bom, e limpa as migalhas da barriga
		Idle = function(b: Body, u: number)
			local eat, wipe = during(u, 0.1, 0.36, 0.06), during(u, 0.6, 0.86, 0.05)
			local chomp = during(u, 0.18, 0.3, 0.03)
			local chew = wave(12 * u) * during(u, 0.26, 0.66, 0.04)
			local s = track(u, { { 0, 1 }, { 0.12, 1 }, { 0.5, -1 }, { 0.9, -1 }, { 1, 1 } })
			rest(b, s, 0.52, 16)
			b.pose.Waist = { 5 - 7 * wipe + 1.5 * wave(3 * u), 0, -3 * s }
			b.pose.Neck = { 2 - 12 * chomp - 16 * wipe + 3 * chew, 10 * eat + 8 * during(u, 0.88, 0.98, 0.04), 7 * chomp + 3 * chew }
			club(b)
			snack(b)
			over(b, eat, bite)
			over(b, wipe, function(o: Body)
				local q = wave(9 * u)
				arming(o, 0.62 + 0.24 * q, 2.42 - 0.06 * q, -1.62, 50, -52, { 1, 0, 0.4 })
			end)
		end,
		-- quase engasga: a barriga pula, a coxinha sobe e o cassetete aponta
		Alert = function(b: Body, u: number)
			local up, point = hill(u, 0.08, 0.5), smooth((u - 0.32) / 0.18)
			b.pose.Root = { 0, 0, 0, 0, 0.36 * up - 0.2 * during(u, 0, 0.16, 0.06) - 0.08 * hill(u, 0.5, 0.75), 0 }
			b.pose.Waist, b.pose.Neck = { 18 * up - 12 * hill(u, 0.5, 0.75), 12 * point, 0 }, { -10 * smooth(u / 0.2) + 14 * point, -10 * point, 0 }
			air(b, 0.52 + 0.24 * up, 0.36 * up * b.tall, -b.toe, 18 * up, 18 + 16 * up)
			save(b, wave(3 * u) * (1 - u))
			arm(b, "Right", { 20 + 70 * smooth(u / 0.2) - 4 * point, 16 + 60 * up * (1 - point), 60 - 56 * point }, { -84 * point, 0, 0 })
		end,
		-- martelo de bife: três batidas, cada uma mais fraca
		SwingA = strike({
			{ 0, { 1.05, 4.2, -0.2, 104, 0 }, { 14, -10, 0 }, { 6, 8, 0 } },
			{ 0.16, { 0.72, 2.95, -1.28, -6, 10 }, { -20, 8, 0 }, { 6, -6, 0 } },
			{ 0.28, { 0.8, 3.65, -1.15, 52, 8 }, { -8, 2, 0 }, { 6, 0, 0 } },
			{ 0.4, { 0.72, 2.95, -1.28, -4, 10 }, { -18, 8, 0 }, { 6, -6, 0 } },
			{ 0.52, { 0.8, 3.4, -1.2, 34, 8 }, { -8, 2, 0 }, { 6, 0, 0 } },
			{ 0.64, { 0.74, 3.0, -1.28, 0, 10 }, { -14, 6, 0 }, { 6, -4, 0 } },
			{ 1, { 1.15, 2.0, -0.7, 30, 0 }, { 2, 0, 0 }, { 2, 0, 0 } },
		}, function(b: Body, u: number)
			save(b, wave(4 * u))
		end),
		-- a barriga vai na frente e o cassetete vem de baixo
		SwingB = strike({
			{ 0, { 1.25, 1.75, 0.35, -50, 0 }, { -14, -26, 0 }, { 14, 20, 0 } },
			{ 0.16, { 0.8, 2.85, -1.3, 30, 14 }, { 14, 12, 0 }, { -4, -8, 0 } },
			{ 0.32, { 0.55, 3.95, -0.95, 96, 26 }, { 24, 22, 0 }, { -6, -16, 0 } },
			{ 0.55, { 0.7, 3.7, -0.95, 80, 14 }, { 16, 12, 0 }, { 0, -8, 0 } },
			{ 1, { 1.15, 2.0, -0.7, 30, 0 }, { 2, 0, 0 }, { 2, 0, 0 } },
		}, function(b: Body, u: number)
			save(b, wave(2 * u))
		end),
		-- a barriga treme feito gelatina
		Hit = function(b: Body, u: number)
			local k = track(u, { { 0, 0.4 }, { 0.2, 1 }, { 0.6, 0.8 }, { 1, 0 } })
			local jelly = wave(4 * u) * k
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 8 * jelly, 5 * k, 0, -0.14 * k, 0.24 * k }, { -20 * k, 10 * jelly, 0 }, { 8 * k, -6 * jelly, -10 * k }
			stand(b, { 0.55, -0.85, 12 * k, 18 })
			save(b, 2 * k)
			arming(b, 0.95 - 0.1 * k, 2.3, -1.3 - 0.25 * k, 40, -40, WING)
		end,
		Fold = { 0.04, 0.62 },
		-- cai redondo para trás e fica de cadeira de balanço
		Drop = function(b: Body, k: number, high: number, bump: number)
			b.pose.Root[1] += 40 * high - 12 * bump
			b.pose.Root[5] += 0.22 * high + 0.16 * bump
			b.pose.Neck[1] -= 26 * high
			b.pose.RightHip[1] += 34 * high - 6 * bump
			b.pose.LeftHip[1] += 26 * high - 6 * bump
			b.pose.RightShoulder[3] += 60 * high
			over(b, smooth(k / 0.2), function(o: Body)
				save(o, 2 * high)
			end)
		end,
		Up = { { 0, 0 }, { 0.12, 0.14 }, { 0.22, -0.04 }, { 0.34, 0.24 }, { 0.42, 0.12 }, { 0.66, 1 } }, UpHop = 0,
		-- confere se a coxinha está inteira e assopra
		Clean = function(b: Body, u: number)
			b.pose.Neck = { -6, 14, 8 + 3 * wave(5 * u) }
			bite(b)
		end,
		-- uma mão no joelho, a outra ainda segura a coxinha; a barriga sobe e desce
		Tired = function(b: Body, u: number)
			local puff = wave(u)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -4, 0, 0, 0, -0.2 + 0.04 * puff, 0.16 }, { -26 + 12 * puff, 0, 0 }, { 12 + 11 * puff, 0, 6 * puff }
			stand(b, { 0.62, -0.84, 0, 20 })
			arming(b, 0.78, 1.5 + 0.02 * puff, -0.85, 4, -46, WING)
			arm(b, "Left", { 78 + 6 * puff, 34, 96 }, { 0, 0, 6 * puff })
		end,
		-- batuca na barriga e ergue a coxinha feito taça
		Gloat = function(b: Body, u: number)
			local full = during(u, 0, 0.98, 0.09)
			local beat, s = wave(6 * u) * full, wave(1.5 * u) * full
			b.pose.Root = { 0, 0, 8 * s, 0.14 * s, -0.08 * full + 0.03 * beat, 0 }
			b.pose.Waist, b.pose.Neck = { 14 * full + 3 * beat, 0, -8 * s }, { 6 * full, 8 * s, 8 * s }
			foot(b, "Right", 0.55, 0.3 * math.max(0, -s), -b.toe, 0, 18)
			foot(b, "Left", -0.55, 0.3 * math.max(0, s), -b.toe, 0, 18)
			save(b, 2 * s)
			arming(b, 0.7, 2.5 + 0.28 * beat, -1.6 - 0.1 * beat, 34 + 20 * beat, -34, WING)
		end,
		Brace = {
			Wide = 0.95, Sway = 9, Side = 0.3, Low = 0.24, Step = 0.18, Lean = 8, Stare = 0,
			Arms = function(b: Body, s: number)
				arm(b, "Right", { 24, 84 + 10 * s, 14 })
				arm(b, "Left", { 40, 88 - 10 * s, 40 }, { 0, 0, 10 * s })
			end,
		},
		Bote = bote,
		Low = -0.28, Stare = 20, Bounce = 0.3, Tilt = 12,
		-- em cima da barriga, feito cavalinho de balanço, com a coxinha para o alto
		Lie = function(b: Body, w: number)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -90 + 9 * w, 0, 0, 0, -0.28, 0 }, { 6, 0, 0 }, { 26 - 8 * w, 0, 0 }
			limbs(b, { -4, 24, 30 + 14 * w, -20 }, { -4, 24, 30 - 14 * w, -20 }, { 70, 64 + 8 * w, 20 }, { 164, 20, 14 })
		end,
	}
end

-- DONA LURDINHA: a menor e a mais brava. Ombro a 2,5, alcança 1,18; os óculos a 3,6; o chinelo tem 1,8
do
	local function bag(b: Body, swing: number) -- o braço dobrado, com a bolsa pendurada nele
		arm(b, "Left", { 14 + swing, 12, 94 })
	end
	local function lenses(b: Body) -- empurra os óculos (a cabeça tomba, que o braço é curto)
		head(b, "Left", 0.84, 3.5, -0.78, { 1, -0.6, 0 })
	end
	local function slipper(b: Body) -- o chinelo na mão, em pé e virado para fora: não passa na frente do rosto
		arming(b, 1.12, 1.78, -0.7, 50, -38)
	end
	local bote = {
		Tip = 20, Low = 0.1, Puff = 16, Fold = 40, Stare = 56, Roll = 5,
		-- arma o chinelo lá atrás, feito arremessadora
		Arms = function(b: Body, up: number, low: number, shake: number)
			slipper(b)
			over(b, up, function(o: Body)
				arm(o, "Right", { 160, 30, 24 })
			end)
			over(b, low, function(o: Body)
				arm(o, "Right", { 20, 66, 30 }, { 20 + 6 * shake, 0, 0 })
			end)
			arm(b, "Left", { 20 + 60 * up - 60 * low, 14 + 40 * up + 50 * low, 90 - 40 * up - 60 * low })
		end,
		Pitch = -91, Arch = 10,
		-- não para de correr nem no ar, com o chinelo na frente
		Limbs = function(b: Body, u: number)
			local up, run = smooth(u / 0.24), 1 - smooth((u - 0.82) / 0.18)
			local n = wave(4 * u) * run
			legs(b, { -6 + 30 * n + 10 * run, 4, 30 + 26 * n, -26 }, { -6 - 30 * n + 10 * run, 4, 30 - 26 * n, -26 })
			arm(b, "Right", { 20 + 128 * up + 20 * smooth((u - 0.66) / 0.34), 66 - 36 * up, 8 }, { 20 - 98 * up, 0, 0 })
			arm(b, "Left", { -30 + 8 * up, 24, 40 })
		end,
	}
	STYLES.Lurdinha = {
		Carry = function(b: Body)
			bag(b, 0)
			slipper(b)
		end,
		Keep = function(b: Body) -- levanta com uma mão só, que a bolsa não arrasta no chão
			arm(b, "Left", { 20, 80, 30 })
		end,
		Sit = {
			Root = { 2, 0, 0, 0, -1.4, 0.15 }, Waist = { -4, 0, 0 }, R = { 0.42, 0.08, -1.3, 26, 8 }, L = { 0.42, 0.08, -1.3, 26, 8 }, Hands = { 1.0, 0.42, 0.25 },
			Hold = function(b: Body, a: number, c: number) -- tonta, e ainda ameaça com o chinelo
				b.pose.Neck = { 2 + 14 * c, 8 * a, 20 * a }
				arm(b, "Right", { 112 + 14 * a, 26, 44 + 12 * c })
				arm(b, "Left", { 8 + 4 * a, 42, 18 }) -- a bolsa no chão, do lado
			end,
		},
		-- passinho apressado, o chinelo escondido nas costas e o olho em todo mundo
		Walk = {
			Loops = 3, Step = 1.4, Duty = 0.26, Lift = 0.18, Land = -4, Off = -34, Air = -14, Track = 0.8, High = -0.02, Bounce = 0.08, Lean = -14, Head = 8, Look = 44, Peer = 8, Sway = 6, Twist = 6,
			Arms = function(b: Body, _: number, m: number, c: number)
				bag(b, 10 * c)
				arm(b, "Right", { -30 + 3 * m, 10, 40 }, { 30, 0, 40 })
			end,
		},
		-- máquina de costura: o corpo lá na frente, a perna que não se vê e o chinelo no alto, sacudindo
		Run = {
			Loops = 2, Step = 1.45, Duty = 0.2, Lift = 0.2, Land = -10, Off = -40, Air = -26, Track = 0.75, High = -0.03, Bounce = 0.11, Lean = -29, Head = 25, Nod = 4, Look = 0, Sway = 5, Twist = 7,
			Arms = function(b: Body, u: number, _: number, c: number)
				arm(b, "Right", { 158 + 16 * wave(u), 16, 22 - 14 * wave(u) }, { -40 + 16 * wave(u), 0, 0 })
				bag(b, 26 * c)
			end,
		},
		-- ajeita os óculos, encara, e bate o chinelo na palma da mão: uma, duas, três
		Idle = function(b: Body, u: number)
			local fix, slap = during(u, 0.08, 0.32, 0.05), during(u, 0.42, 0.9, 0.06)
			local hit = math.abs(math.cos(math.pi * (u - 0.5) / 0.12)) * during(u, 0.44, 0.88, 0.05)
			local tap = math.max(0, wave((u - 0.44) / 0.12)) * slap
			local s = track(u, { { 0, -1 }, { 0.1, -1 }, { 0.36, 1 }, { 0.4, 1 }, { 0.5, -1 }, { 1, -1 } })
			rest(b, s, 0.36, 8)
			foot(b, "Right", 0.42, 0, -b.toe - 0.1, 20 * tap, 14)
			b.pose.Waist = { -6 - 3 * slap, 0, -3 * s }
			b.pose.Neck = { 2 - 8 * fix - 5 * slap + 3 * hit, 8 * fix, 17 * fix - 6 * slap }
			bag(b, 0)
			slipper(b)
			over(b, fix, lenses)
			over(b, slap, function(o: Body)
				touch(o, "Left", 0.12, 1.66, -0.94, { 1, -0.6, 0.3 })
				finger(o, "Left", { 0.8, 0.1, -0.6 })
				hold(o, "Right", 0.95, 1.98, -0.98, { 1, -0.2, 0.4 }, turn({ -62, 0, 84 - 42 * hit }), o.tool)
			end)
		end,
		-- os dois pés saem do chão, o chinelo sobe e o dedo aponta: "VEM CÁ!"
		Alert = function(b: Body, u: number)
			local up, point = hill(u, 0.06, 0.46), smooth((u - 0.26) / 0.18)
			b.pose.Root = { 0, 0, 0, 0, 0.5 * up - 0.14 * during(u, 0, 0.12, 0.05) - 0.05 * point, 0 }
			b.pose.Waist, b.pose.Neck = { 10 * up - 18 * point, -12 * point, 0 }, { 6 * up + 12 * point, 10 * point, 5 * wave(5 * u) * point }
			air(b, 0.36, (0.5 * up + 0.12 * up) * b.tall, -b.toe, -30 * up, 6)
			local arise = smooth(u / 0.22)
			arm(b, "Right", { 40 + 112 * arise + 10 * wave(5 * u) * point, 14 + 14 * arise, 50 - 34 * arise }, { -64 * arise, 0, 0 }) -- o chinelo em pé, lá no alto
			arm(b, "Left", { 20 + 66 * point, 12 * (1 - point), 90 - 84 * point })
		end,
		-- a chinelada clássica, de cima
		SwingA = strike({
			{ 0, { 0.78, 3.55, 0.2, 128, 0 }, { 16, -8, 0 }, { 6, 6, 0 } },
			{ 0.16, { 0.5, 2.5, -1.08, -4, 10 }, { -32, 8, 0 }, { 22, -6, 0 } },
			{ 0.3, { 0.4, 1.75, -1.0, -50, 14 }, { -44, 10, 0 }, { 32, -8, 0 } },
			{ 0.5, { 0.5, 2.0, -1.0, -20, 10 }, { -32, 6, 0 }, { 26, -4, 0 } },
			{ 1, { 1.12, 1.78, -0.7, 50, -38 }, { -10, 0, 0 }, { 8, 0, 0 } },
		}, function(b: Body, u: number)
			bag(b, -40 * hill(u, 0, 0.7))
		end),
		-- a de ida e a de volta
		SwingB = strike({
			{ 0, { 1.6, 2.65, -0.15, 20, -84 }, { 0, -40, 0 }, { 8, 34, 0 } },
			{ 0.16, { 0.5, 2.6, -1.08, 10, 6 }, { -10, 8, 0 }, { 10, -6, 0 } },
			{ 0.28, { -0.3, 2.5, -0.85, 6, 76 }, { -6, 42, 0 }, { 8, -34, 0 } },
			{ 0.46, { 0.5, 2.65, -1.08, 12, 0 }, { -10, -4, 0 }, { 10, 4, 0 } },
			{ 0.58, { 1.5, 2.75, -0.3, 22, -80 }, { 0, -38, 0 }, { 8, 32, 0 } },
			{ 1, { 1.12, 1.78, -0.7, 50, -38 }, { -10, 0, 0 }, { 8, 0, 0 } },
		}, function(b: Body, u: number)
			bag(b, 24 * wave(1.6 * u) * (1 - u))
		end),
		-- segura os óculos e não recua: só bate o pé
		Hit = function(b: Body, u: number)
			local k = track(u, { { 0, 0.4 }, { 0.2, 1 }, { 0.55, 0.8 }, { 1, 0 } })
			b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 12 * k, 6 * k, 0, -0.1 * k, 0.12 * k }, { -14 * k, 10 * k, 6 * k }, { -6 * k, 0, 18 * k }
			foot(b, "Right", 0.42, 0.3 * hill(u, 0, 0.5), -b.toe, 0, 10)
			foot(b, "Left", -0.36, 0, -b.toe - 0.05, 0, 8)
			lenses(b)
			slipper(b)
			over(b, k, function(o: Body)
				arm(o, "Right", { 4, 66, 26 })
			end)
		end,
		Fold = { 0.12, 0.58 },
		-- puxaram a cadeira: cai sentada, dura, e quica
		Drop = function(b: Body, _: number, high: number, bump: number)
			b.pose.Root[5] += 0.36 * high + 0.24 * bump
			b.pose.Root[1] += 10 * high
			b.pose.RightHip[1] += 40 * high + 10 * bump
			b.pose.LeftHip[1] += 40 * high + 10 * bump
			b.pose.RightKnee[1] += 20 * high
			b.pose.LeftKnee[1] += 20 * high
			b.pose.LeftShoulder[1] += 90 * high
			b.pose.RightShoulder[1] += 40 * high
		end,
		Up = { { 0, 0 }, { 0.12, 0.1 }, { 0.44, 1 } }, UpHop = 0.3,
		-- já em pé, ajeita os óculos e aponta o chinelo
		Clean = function(b: Body, u: number)
			b.pose.Waist[1], b.pose.Neck = -8, { -4, 6, 17 }
			lenses(b)
			arm(b, "Right", { 74 + 10 * wave(5 * u), 10, 40 })
		end,
		-- a mão nas costas doídas, e o chinelo de leque
		Tired = function(b: Body, u: number)
			local puff = wave(u)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -4, 0, 0, 0, -0.13 + 0.02 * puff, 0.1 }, { -27 + 8 * puff, 0, 0 }, { 14 + 9 * puff, 0, 8 }
			stand(b, { 0.42, -0.72, 0, 12 })
			touch(b, "Left", 0.62, 1.9, 0.5, { 1, 0.2, 0.7 })
			arm(b, "Right", { 74 + 4 * wave(2 * u), 4, 92 }, { 0, 0, 26 * wave(2 * u) })
		end,
		-- "eu avisei": o pé batendo, a mão na cintura e o chinelo de dedo-duro
		Gloat = function(b: Body, u: number)
			local full = during(u, 0, 0.98, 0.09)
			local wag, tap = wave(3.5 * u) * full, math.max(0, wave(5 * u)) * full
			b.pose.Root = { 0, 0, -5 * full, -0.08 * full, -0.04, 0 }
			b.pose.Waist, b.pose.Neck = { 2 * full, 5 * wag, 6 * full }, { 10 * full, 6 * wag, -8 * full + 6 * wag }
			foot(b, "Left", -0.38, 0, -b.toe, 0, 6)
			foot(b, "Right", 0.44, 0, -b.toe - 0.2, 26 * tap, 18)
			touch(b, "Left", 0.86, 1.72, -0.1, { 1, 0.1, 0.7 })
			slipper(b)
			over(b, full, function(o: Body)
				arm(o, "Right", { 128, 34 + 14 * wag, 30 }, { -56, 0, 26 * wag })
			end)
		end,
		Brace = {
			Wide = 0.5, Sway = 8, Side = 0.16, Low = 0.1, Step = 0.1, Lean = -12, Stare = 14,
			Arms = function(b: Body, s: number, c: number)
				arming(b, 1.75, 2.7 + 0.14 * s, -0.3, 60 + 12 * c, -58)
				arm(b, "Left", { 20, 84 - 8 * s, 40 })
			end,
		},
		Bote = bote,
		Low = -0.95, Stare = 34, Bounce = 0.26, Tilt = 14,
		-- de bruços, batendo o chinelo no chão de raiva
		Lie = function(b: Body, w: number)
			b.pose.Root, b.pose.Waist, b.pose.Neck = { -94, 0, 0, 0, -0.98, 0 }, { 2, 0, 0 }, { 38, 0, 8 * w }
			legs(b, { -2, 8, 40 + 30 * w, -20 }, { -2, 8, 40 - 30 * w, -20 })
			arm(b, "Right", { 168 + 6 * w, 34, 8 }, { -64 + 22 * w, 0, 0 })
			arm(b, "Left", { -20, 30, 40 })
		end,
	}
end

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local GAITS = { Walk = true, Run = true }
-- o tempo (s; nos andares, o de uma passada), quantos quadros (nos andares, os do beats), quem ganha, a entrada e a saída (s) e se é laço
type Row = { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean? }
local PLAN: { [string]: Row } = {
	Idle = { Length = 5.5, Count = 88, Priority = IDLE, In = 0.35, Out = 0.25, Looped = true },
	Walk = { Length = 1, Count = 0, Priority = MOVE, In = 0.25, Out = 0.2, Looped = true },
	Run = { Length = 1, Count = 0, Priority = MOVE, In = 0.14, Out = 0.2, Looped = true },
	Alert = { Length = 0.55, Count = 18, Priority = ACT, In = 0.04, Out = 0.12 },
	SwingA = { Length = 0.5, Count = 0, Priority = ACT, In = 0.03, Out = 0.14 },
	SwingB = { Length = 0.5, Count = 0, Priority = ACT, In = 0.03, Out = 0.14 },
	Ready = { Length = 0.45, Count = 15, Priority = ACT, In = 0.05, Out = 0.08 },
	Fly = { Length = 0.6, Count = 15, Priority = HURT, In = 0.03, Out = 0.04 },
	Down = { Length = DOWN, Count = 53, Priority = HURT, In = 0.02, Out = 0.22 },
	Brace = { Length = 0.7, Count = 14, Priority = ACT, In = 0.14, Out = 0.12, Looped = true },
	Hit = { Length = 0.35, Count = 9, Priority = HURT, In = 0.04, Out = 0.12 },
	Fall = { Length = FALL + SPIN, Count = 0, Priority = HURT, In = 0.05, Out = 0.2 },
	Up = { Length = 0.9, Count = 18, Priority = HURT, In = 0.08, Out = 0.2 },
	Tired = { Length = 0.9, Count = 12, Priority = ACT, In = 0.3, Out = 0.25, Looped = true },
	Gloat = { Length = 1.6, Count = 40, Priority = ACT, In = 0.12, Out = 0.25 },
}
-- os quadros do golpe: juntos na pancada, folgados na volta
local SWING = { 0, 0.05, 0.1, 0.16, 0.22, 0.28, 0.34, 0.4, 0.46, 0.52, 0.58, 0.64, 0.7, 0.8, 0.9, 1 }
-- os da queda (13) e os de uma volta do tonto (14)
local TUMBLE = {}
for k = 0, 12 do
	table.insert(TUMBLE, FALL * k / 12 / (FALL + SPIN))
end
for k = 1, 14 do
	table.insert(TUMBLE, (FALL + SPIN * k / 14) / (FALL + SPIN))
end
local WAIT = { -- onde quem caiu espera, no laço
	Fall = { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = FALL + SPIN },
	Down = { HoldFrom = 0.62, HoldAt = 0.86 },
}

PoliceClips.Kinds = { Pant = true } :: { [string]: boolean }
for kind in PLAN do
	PoliceClips.Kinds[kind] = true
end

function PoliceClips.Name(id: string, kind: string): string
	return "Pol" .. id .. kind
end

-- quem faz cada tipo
local function makerOf(style: Style, kind: string): (Fn, V?)
	if GAITS[kind] then
		return stride(style[kind]), steps(style[kind])
	elseif kind == "SwingA" or kind == "SwingB" then
		return style[kind], SWING
	elseif kind == "Fall" then
		return tumble(style), TUMBLE
	elseif kind == "Up" then
		return rise(style), nil
	elseif kind == "Ready" then
		return ready(style.Bote), nil
	elseif kind == "Brace" then
		return brace(style.Brace), nil
	elseif kind == "Fly" or kind == "Down" then
		local r = { Carry = style.Carry, Keep = style.Keep, Low = style.Low, Stare = style.Stare, Pitch = style.Bote.Pitch, Arch = style.Bote.Arch, Limbs = style.Bote.Limbs, Lie = style.Lie, Bounce = style.Bounce, Tilt = style.Tilt }
		return if kind == "Fly" then fly(r) else down(r), nil
	end
	return style[kind], nil
end

function PoliceClips.Register(clips: { [string]: any }, look: any, pause: (() -> ())?)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		local function new(): Body
			return Rig.New(person)
		end
		for kind, row in PLAN do
			if clips[PoliceClips.Name(person.Id, kind)] then
				continue -- a cena de abertura (Opening) já registrou, e pode ter feito as contas
			end
			local fn, times = makerOf(style, kind)
			local plan: any = table.clone(row)
			if GAITS[kind] then
				plan.Loops = style[kind].Loops
			end
			clips[PoliceClips.Name(person.Id, kind)] = Rig.Lazy(new, plan, fn, times, WAIT[kind])
		end
		clips[PoliceClips.Name(person.Id, "Pant")] = clips[PoliceClips.Name(person.Id, "Tired")]
		if pause then
			pause()
		end
	end
end

function PoliceClips.Rate(person: any, kind: string, speed: number): number
	local style = STYLES[person.Id]
	local g = if style and GAITS[kind] then style[kind] else nil
	if not g then
		return 1
	end
	return Rig.rate(g, person.Scale[1], speed)
end

return PoliceClips
