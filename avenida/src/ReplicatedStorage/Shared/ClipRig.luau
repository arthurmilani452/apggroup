--!strict
--[[
	ClipRig (ModuleScript em ReplicatedStorage > Shared): as contas de quem anima os bonecos feitos no Blender (o corpo PedCorpo, Config.PedestrianLook.Rig).
	Lógica pura (só números, testada no Lune). Usam os ladrões rivais (RivalClips) e os clipes da polícia e dos seguranças; cada um só escreve o jeito dele.
	Uma pose é uma tabela { [junta] = { rx, ry, rz, x, y, z } } em graus e studs (só o Root anda). Tudo no tamanho da pessoa (Scale): x para a direita dela, y para
	cima, -z para a frente. O pé vai num caminho certo no chão e a perna dobra para chegar nele (por isso não patina nem afunda, mesmo com o quadril rebolando); a
	mão vai num ponto do corpo ou do mundo e o braço dobra para chegar.
	  ClipRig.New(person)                 o corpo dela, com a pose vazia: { tall, wide, toe, palm, tool, grip, pose }. Palm = do punho ao meio da mão; Tool = o que
	                                      ela tem na mão direita: { At = onde fica o cabo no boneco em pé, Turn = o giro, em graus }
	  smooth, during, track, turn, mul, back, on, angles, dot, cross, unit    as contas
	  pelvis, chest                       como estão o quadril e o tronco agora
	  foot, stand                         a perna que chega no pé; os dois pés parados
	  arm, hand, touch, head              o braço solto; a mão num ponto do mundo, do corpo e da cabeça
	  aim, hold                           o punho que deixa o que está na mão virado para onde se quer
	  limbs, between, carry               pernas e braços sem procurar o chão; entre duas poses; o corpo inteiro levado
	  gait(g), beats(g), rate(g, tall, v) o andar e a corrida, os quadros dele e a velocidade para o pé não patinar
	  dizzy, float, blend, upright        sentado e tonto; não afundar; misturar; em pé à toa
	  tumble(sit, spin), getUp(sit, up, hop)   a queda até ficar sentado e tonto (dura ClipRig.Fall + spin s); levantar dali
	  ClipRig.Plain(new, plan, fn, times?, pause?)   o clipe pronto do BodyClips. new = quem faz o corpo; plan = { Length, Count, Priority, In, Out, Looped?, Loops? }
	  ClipRig.Bake(plan, marks, more?)    o mesmo, com os quadros já prontos: { { t, pose }, ... }
	  ClipRig.Lazy(new, plan, fn, times?, more?)     o clipe que deixa as contas para depois (são muitas: um celular fraco sente). Na tela quem as faz é a fila
	                                      do ClipCook, e até lá o BodyAnim é como se não tivesse o clipe (Cook)
	  ClipRig.Warm(clip, pause)           faz já as contas de um Lazy, aos poucos (pause depois de cada pose)
]]

local ClipRig = {}

export type V = { number }
export type Pose = { [string]: V }
-- o corpo de quem se mexe e a pose que está sendo montada (quem usa pode pôr mais coisas nele)
export type Body = { tall: number, wide: number, toe: number, palm: number, grip: V, tool: V, pose: Pose, [string]: any }
export type Fn = (b: Body, u: number) -> ()
export type New = () -> Body
export type Plan = { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean?, Loops: number? }
export type Mark = { t: number, pose: Pose }

local TAU = 2 * math.pi
local ROOT, WAIST, NECK, HIP, SHOULDER, WRIST = 1.95, 2.2, 3.4, { 0.36, 1.85 }, { 0.8, 3.12 }, { 0.97, 1.92 } -- as juntas do boneco (Config.PedestrianLook.Rig)
local THIGH, SHIN, ANKLE, ARM, FORE = 0.75, 0.7, 0.4, 0.6, 0.6
local FAST = 60 -- acima dessa velocidade (studs/s) o passo não acelera mais
ClipRig.FallTime = 0.7 -- a queda até sentar (s)
-- quem ganha quando dois clipes tocam juntos
ClipRig.Idle, ClipRig.Move, ClipRig.Act, ClipRig.Hurt = 0.5, 1, 3, 4

function ClipRig.New(person: any): Body
	local tall, wide = person.Scale[1], person.Scale[2]
	local tool = person.Tool or { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }
	return {
		tall = tall, wide = wide, toe = 0.67 * wide, palm = person.Palm or 0.27 * tall, tool = tool.Turn,
		grip = { (tool.At[1] - WRIST[1]) * wide, (tool.At[2] - WRIST[2]) * tall }, pose = {},
	}
end

---------------------------------------------------------------------
-- contas
---------------------------------------------------------------------

local function sin(deg: number): number
	return math.sin(math.rad(deg))
end

local function cos(deg: number): number
	return math.cos(math.rad(deg))
end

local function smooth(k: number): number
	local v = math.clamp(k, 0, 1)
	return v * v * (3 - 2 * v)
end

-- 0 fora de a..b, 1 dentro, com `soft` de cada lado
local function during(u: number, a: number, b: number, soft: number): number
	return smooth(math.min((u - a) / soft, (b - u) / soft))
end

-- o caminho entre pontos marcados: { { quando, valor }, ... }, macio em cada um
local function track(u: number, points: { V }): number
	local last = points[1]
	for _, p in points do
		if u <= p[1] then
			return last[2] + (p[2] - last[2]) * smooth((u - last[1]) / math.max(1e-6, p[1] - last[1]))
		end
		last = p
	end
	return last[2]
end

-- (as contas daqui até o hand são escritas número a número, sem tabelas no meio do caminho: são milhares de poses, e o celular sente)
-- giro x, depois y, depois z (graus), como as juntas do BodyAnim e o CFrame.Angles
local function turn(v: V): V
	local x, y, z = math.rad(v[1]), math.rad(v[2]), math.rad(v[3])
	local cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
	return { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
end

local function mul(a: V, b: V): V
	local a1, a2, a3, a4, a5, a6, a7, a8, a9 = a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9]
	local b1, b2, b3, b4, b5, b6, b7, b8, b9 = b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9]
	return {
		a1 * b1 + a2 * b4 + a3 * b7, a1 * b2 + a2 * b5 + a3 * b8, a1 * b3 + a2 * b6 + a3 * b9,
		a4 * b1 + a5 * b4 + a6 * b7, a4 * b2 + a5 * b5 + a6 * b8, a4 * b3 + a5 * b6 + a6 * b9,
		a7 * b1 + a8 * b4 + a9 * b7, a7 * b2 + a8 * b5 + a9 * b8, a7 * b3 + a8 * b6 + a9 * b9,
	}
end

local function back(m: V): V
	return { m[1], m[4], m[7], m[2], m[5], m[8], m[3], m[6], m[9] }
end

local function on(m: V, v: V): V
	return { m[1] * v[1] + m[2] * v[2] + m[3] * v[3], m[4] * v[1] + m[5] * v[2] + m[6] * v[3], m[7] * v[1] + m[8] * v[2] + m[9] * v[3] }
end

local function angles(m: V): V
	return { math.deg(math.atan2(-m[6], m[9])), math.deg(math.asin(math.clamp(m[3], -1, 1))), math.deg(math.atan2(-m[2], m[1])) }
end

local function dot(a: V, b: V): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end

local function cross(a: V, b: V): V
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end

local function unit(v: V): V
	local n = math.max(1e-6, math.sqrt(dot(v, v)))
	return { v[1] / n, v[2] / n, v[3] / n }
end

local function get(b: Body, joint: string): V
	return b.pose[joint] or { 0, 0, 0 }
end

-- como ficam o quadril (depois do Root) e o tronco (depois da cintura): o giro e para onde vai cada ponto do boneco em pé
local function pelvis(b: Body): (V, V)
	local r = get(b, "Root")
	local m, t = turn(r), b.tall
	return m, { (r[4] or 0) * t - m[2] * ROOT * t, (ROOT + (r[5] or 0)) * t - m[5] * ROOT * t, (r[6] or 0) * t - m[8] * ROOT * t }
end

local function chest(b: Body): (V, V)
	local m, o = pelvis(b)
	local r, y = mul(m, turn(get(b, "Waist"))), WAIST * b.tall
	return r, { o[1] + (m[2] - r[2]) * y, o[2] + (m[5] - r[5]) * y, o[3] + (m[8] - r[8]) * y }
end

---------------------------------------------------------------------
-- a perna que chega no pé e o braço que chega na mão
---------------------------------------------------------------------

-- o pé: a ponta dele em (x, y, z), inclinado `pitch` graus (- = na ponta do pé) e virado `yaw` para fora. Devolve quanto falta para a perna chegar
local function foot(b: Body, side: string, x: number, y: number, z: number, pitch: number?, yaw: number?): number
	local k = if side == "Right" then 1 else -1
	local p, w = pitch or 0, -(yaw or 0) * k
	local m, o = pelvis(b)
	local pr, wr = math.rad(p), math.rad(w)
	local cp, sp, cw, sw = math.cos(pr), math.sin(pr), math.cos(wr), math.sin(wr)
	local f = { cw, sw * sp, sw * cp, 0, cp, -sp, -sw, cw * sp, cw * cp } -- o giro w, depois o p
	-- da ponta (ou do calcanhar, se ele é que encosta) até o tornozelo
	local ay, az = -ANKLE * b.tall, -b.toe
	local lift = math.max(-(f[5] * ay + f[6] * az), ANKLE * b.tall * cp + 0.55 * b.toe * sp)
	local dx, dy, dz = x - (f[2] * ay + f[3] * az) - o[1], y + lift - o[2], z - (f[8] * ay + f[9] * az) - o[3]
	local v1 = m[1] * dx + m[4] * dy + m[7] * dz - HIP[1] * b.wide * k
	local v2 = m[2] * dx + m[5] * dy + m[8] * dz - HIP[2] * b.tall
	local v3 = m[3] * dx + m[6] * dy + m[9] * dz
	local l1, l2 = THIGH * b.tall, SHIN * b.tall
	local far = math.sqrt(v1 * v1 + v2 * v2 + v3 * v3)
	local d = math.clamp(far, 0.32 * b.tall, l1 + l2 - 0.004)
	local bend = 180 - math.deg(math.acos(math.clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)))
	local down, behind = l1 + l2 * cos(bend), l2 * sin(bend)
	local open = math.deg(math.asin(math.clamp(v1 * d / math.max(far, 1e-6) / down, -0.8, 0.8)))
	local hip = math.deg(math.atan2(-v3, -v2) + math.atan2(behind, down * cos(open)))
	local thigh, knee = { hip, 0, open }, { -bend, 0, 0 }
	b.pose[side .. "Hip"], b.pose[side .. "Knee"] = thigh, knee
	b.pose[side .. "Ankle"] = angles(mul(back(mul(m, mul(turn(thigh), turn(knee)))), f))
	return math.max(0, far - (l1 + l2 - 0.004))
end

-- os dois pés parados no chão: { x, z, inclinação, para fora } de cada um (a direita e a esquerda, x para fora)
local function stand(b: Body, r: V, l: V?)
	local q = l or r
	foot(b, "Right", r[1], 0, r[2], r[3], r[4])
	foot(b, "Left", -q[1], 0, q[2], q[3], q[4])
end

-- o braço solto: { ombro x, ombro z (para fora), cotovelo, ombro y } e o punho
local function arm(b: Body, side: string, v: V, wrist: V?)
	local k = if side == "Right" then 1 else -1
	b.pose[side .. "Shoulder"], b.pose[side .. "Elbow"] = { v[1], (v[4] or 0) * k, v[2] * k }, { v[3], 0, 0 }
	b.pose[side .. "Wrist"] = if wrist then { wrist[1], (wrist[2] or 0) * k, (wrist[3] or 0) * k } else { 0, 0, 0 }
end

-- a mão em (x, y, z): x para fora do lado dela; pole = para onde o cotovelo aponta (x para fora também)
local function hand(b: Body, side: string, x: number, y: number, z: number, pole: V?, wrist: V?)
	local k = if side == "Right" then 1 else -1
	local m, o = chest(b)
	local dx, dy, dz = x * k - o[1], y - o[2], z - o[3]
	local sx = m[1] * dx + m[4] * dy + m[7] * dz - SHOULDER[1] * b.wide * k
	local sy = m[2] * dx + m[5] * dy + m[8] * dz - SHOULDER[2] * b.tall
	local sz = m[3] * dx + m[6] * dy + m[9] * dz
	local l1, l2 = ARM * b.tall, FORE * b.tall + b.palm
	local bx, by, bz = 0.6 * k, -1, 0.35
	if pole then
		bx, by, bz = pole[1] * k, pole[2], pole[3]
	end
	local off, least, most = 0.19 * b.wide * k, math.abs(l1 - l2) + 0.05, l1 + l2 - 0.01
	local hx, hy, hz = 1, 0, 0 -- a dobradiça do cotovelo
	local ux, uy, uz, wx, wy, wz, c = 0, -1, 0, 0, 0, -1, 1
	for _ = 1, 5 do -- o braço nasce um pouco de lado: a conta se acerta em poucas voltas
		local vx, vy, vz = sx - hx * off, sy - hy * off, sz - hz * off
		local long = math.sqrt(vx * vx + vy * vy + vz * vz)
		local n = math.max(1e-6, long)
		vx, vy, vz = vx / n, vy / n, vz / n
		local d = math.clamp(long, least, most)
		local along = bx * vx + by * vy + bz * vz
		local ex, ey, ez = bx - vx * along, by - vy * along, bz - vz * along
		n = math.max(1e-6, math.sqrt(ex * ex + ey * ey + ez * ez))
		local ca = math.clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
		local sa = math.sqrt(1 - ca * ca) / n
		ux, uy, uz = vx * ca + ex * sa, vy * ca + ey * sa, vz * ca + ez * sa
		local fx, fy, fz = vx * d - ux * l1, vy * d - uy * l1, vz * d - uz * l1
		n = math.max(1e-6, math.sqrt(fx * fx + fy * fy + fz * fz))
		fx, fy, fz = fx / n, fy / n, fz / n
		c = math.clamp(ux * fx + uy * fy + uz * fz, -1, 1)
		wx, wy, wz = fx - ux * c, fy - uy * c, fz - uz * c
		n = math.max(1e-6, math.sqrt(wx * wx + wy * wy + wz * wz))
		wx, wy, wz = wx / n, wy / n, wz / n
		hx, hy, hz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
	end
	local elbow = math.deg(math.acos(c))
	b.pose[side .. "Shoulder"] = angles({ hx, -ux, -wx, hy, -uy, -wy, hz, -uz, -wz })
	b.pose[side .. "Elbow"] = { math.min(elbow, 145), 0, 0 }
	b.pose[side .. "Wrist"] = if wrist then { wrist[1], (wrist[2] or 0) * k, (wrist[3] or 0) * k } else { 0, 0, 0 }
end

-- o punho que deixa o que está na mão com o giro `m` no quadro do boneco (grip = o giro dele na mão)
local function aim(b: Body, side: string, m: V, grip: V?)
	local r = chest(b)
	local up = mul(r, mul(turn(get(b, side .. "Shoulder")), turn(get(b, side .. "Elbow"))))
	local want = if grip then mul(m, back(turn(grip))) else m
	b.pose[side .. "Wrist"] = angles(mul(back(up), want))
end

-- a mão em (x, y, z) já com o que ela segura no giro `m`: quem procura o lugar é o punho, porque o meio da mão sai do lugar quando ele dobra
local function hold(b: Body, side: string, x: number, y: number, z: number, pole: V, m: V, grip: V)
	local k = if side == "Right" then 1 else -1
	local off, palm = on(mul(m, back(turn(grip))), { b.grip[1] * k, b.grip[2], 0 }), b.palm
	b.palm = 0
	hand(b, side, x - off[1] * k, y - off[2], z - off[3], pole)
	b.palm = palm
	aim(b, side, m, grip)
end

-- a mão encostada no próprio corpo, que vai com o tronco (o ponto é do boneco em pé, x para fora)
local function touch(b: Body, side: string, x: number, y: number, z: number, pole: V?, wrist: V?)
	local k = if side == "Right" then 1 else -1
	local r, o = chest(b)
	local p = on(r, { x * k, y, z })
	hand(b, side, (p[1] + o[1]) * k, p[2] + o[2], p[3] + o[3], pole, wrist)
end

-- a mão encostada na cabeça, que vai com ela também (o ponto é do boneco em pé, x para fora)
local function head(b: Body, side: string, x: number, y: number, z: number, pole: V?, wrist: V?)
	local k = if side == "Right" then 1 else -1
	local n = NECK * b.tall
	local p = on(turn(get(b, "Neck")), { x * k, y - n, z })
	touch(b, side, p[1] * k, p[2] + n, p[3], pole, wrist)
end

---------------------------------------------------------------------
-- o andar e a corrida
---------------------------------------------------------------------

--[[ Os números de um passo (studs do boneco padrão, graus):
	Loops = as passadas de um laço (nele, olha uma vez para cada lado); Step = quanto o pé anda para trás no chão; Duty = a parte da passada com ele no chão;
	Lift = quanto sobe no ar; Land, Off e Air = a inclinação do pé quando pisa, quando sai e no ar (- = ponta do pé); Out = para fora; Track = o pé longe do meio
	(partes do lugar dele: 0 = os dois no mesmo risco); High = o corpo mais alto ou mais agachado; Bounce = sobe e desce; Lean = o tronco (- para a frente);
	Head, Nod, Look, Turned = a cabeça: inclina, balança, olha para os lados, fica virada; Peer = o tronco vai junto no olhar; Sway = o requebro;
	Side = o corpo passa de um pé para o outro; Twist = os ombros giram; Pump = o tronco bufa;
	Arms(b, u, m, c, look) = os braços (m = 1 no meio do passo da direita, c = 1 com a perna direita na frente, look = para onde olha, de -1 a 1) ]]
local GLANCE = { { 0, 0 }, { 0.08, 1 }, { 0.36, 1 }, { 0.5, 0 }, { 0.58, -1 }, { 0.86, -1 }, { 1, 0 } }

local function gait(g: any): Fn
	return function(b: Body, loop: number)
		local t, w = b.tall, b.wide
		local u = (loop * g.Loops) % 1
		local m, c = math.cos(TAU * (u - g.Duty / 2)), math.cos(TAU * u)
		local m2 = math.cos(2 * TAU * (u - g.Duty / 2))
		local sway, twist, look = g.Sway or 0, g.Twist or 0, track(loop, GLANCE)
		local high, pump, peer = (g.High or 0) - (g.Bounce or 0) * m2, g.Pump or 0, (g.Peer or 0) * look
		b.pose.Waist = { (g.Lean or 0) + pump * m2, peer - twist * c, -1.5 * sway * m }
		b.pose.Neck = { (g.Head or 0) + (g.Nod or 0) * m2, (g.Turned or 0) + twist * 0.7 * c + (g.Look or 0) * look, 0.7 * sway * m }
		for try = 1, 4 do -- se a perna não chega no chão, o corpo desce o que falta
			b.pose.Root = { 0, twist * 0.35 * c, sway * m, (g.Side or 0) * m, high, 0 }
			local short = 0
			for _, side in { "Right", "Left" } do
				local k = if side == "Right" then 1 else -1
				local p = (u + (if k == 1 then 0 else 0.5)) % 1
				local front = -b.toe * 0.92 - g.Step * t / 2
				local x, y, z, pitch = 0.39 * w * (g.Track or 1) * k, 0, 0, 0
				if p <= g.Duty + 1e-6 then
					local q = p / g.Duty
					z = front + g.Step * t * q
					pitch = g.Land + (g.Off - g.Land) * smooth((q - 0.45) / 0.55)
				else
					local q = (p - g.Duty) / (1 - g.Duty)
					z = front + g.Step * t * (1 - smooth(q))
					y = g.Lift * t * math.sin(math.pi * q)
					pitch = if q < 0.4 then g.Off + (g.Air - g.Off) * smooth(q / 0.4) else g.Air + (g.Land - g.Air) * smooth((q - 0.4) / 0.6)
				end
				local miss = foot(b, side, x, y, z, pitch, g.Out)
				if p <= g.Duty + 1e-6 then
					short = math.max(short, miss)
				end
			end
			if short < 0.003 or try == 4 then
				break
			end
			high -= short / t * 1.25
		end
		g.Arms(b, u, m, c, look)
	end
end

-- os quadros de um laço: em cada passo, cinco com o pé no chão (com menos, a sola afunda entre um e outro) e dois no ar
local function beats(g: any): V
	local out = {}
	for k = 0, 2 * g.Loops - 1 do
		local free = (0.5 - g.Duty) / 3
		for _, at in { 0, g.Duty / 4, g.Duty / 2, 0.75 * g.Duty, g.Duty, g.Duty + free, g.Duty + 2 * free } do
			table.insert(out, (k * 0.5 + at) / g.Loops)
		end
	end
	table.insert(out, 1)
	return out
end

---------------------------------------------------------------------
-- sentado no chão, tonto (o fim do Fall, o Dizzy e o começo do Up)
---------------------------------------------------------------------

-- Hands = onde as mãos apoiam (x, y, z); Hold = o que elas fazem em vez disso
export type Sit = { Root: V, Waist: V, R: V, L: V, Hands: V, Hold: ((b: Body, a: number, c: number) -> ())? }

local function dizzy(b: Body, s: Sit, w: number, k: number)
	local a, c = math.sin(TAU * w) * k, math.cos(TAU * w) * k
	b.pose.Root = { s.Root[1] + 3 * a, 0, 3 * c, 0, s.Root[5], s.Root[6] }
	b.pose.Waist = { s.Waist[1] + 7 * c, 8 * a, 8 * a }
	b.pose.Neck = { 6 + 20 * c, 10 * a, 24 * a }
	foot(b, "Right", s.R[1], s.R[2], s.R[3], s.R[4], s.R[5])
	foot(b, "Left", -s.L[1], s.L[2], s.L[3], s.L[4], s.L[5])
	hand(b, "Right", s.Hands[1], s.Hands[2], s.Hands[3], { 0.5, 0.4, 1 })
	hand(b, "Left", s.Hands[1], s.Hands[2], s.Hands[3], { 0.5, 0.4, 1 })
	if s.Hold then
		s.Hold(b, a, c)
	end
end

-- no caminho entre duas poses as juntas não sabem do chão: se a sola passou dele, o corpo sobe o que falta
local function float(b: Body)
	local m, o = pelvis(b)
	local low = 0
	for _, side in { "Right", "Left" } do
		local k = if side == "Right" then 1 else -1
		local hip, knee = turn(get(b, side .. "Hip")), turn(get(b, side .. "Knee"))
		local leg = mul(m, hip)
		local p = on(m, { HIP[1] * b.wide * k, HIP[2] * b.tall, 0 })
		local a, c = on(leg, { 0, -THIGH * b.tall, 0 }), on(mul(leg, knee), { 0, -SHIN * b.tall, 0 })
		local sole = mul(mul(leg, knee), turn(get(b, side .. "Ankle")))
		for _, z in { -b.toe, 0.4 * b.wide } do
			low = math.min(low, o[2] + p[2] + a[2] + c[2] + on(sole, { 0, -ANKLE * b.tall, z })[2])
		end
	end
	b.pose.Root[5] = (b.pose.Root[5] or 0) - low / b.tall
end

local function blend(b: Body, to: Pose, k: number)
	for joint, v in b.pose do
		local q = to[joint] or { 0, 0, 0 }
		local n = math.max(#v, #q)
		local o = {}
		for i = 1, n do
			o[i] = (v[i] or 0) + ((q[i] or 0) - (v[i] or 0)) * k
		end
		b.pose[joint] = o
	end
end

-- põe as pernas e os braços sem procurar o chão: { quadril, para fora, joelho, pé } (graus) e os do arm
local function limbs(b: Body, right: V, left: V, r: V, l: V)
	for side, k in { Right = 1, Left = -1 } do
		local v = if k == 1 then right else left
		b.pose[side .. "Hip"], b.pose[side .. "Knee"], b.pose[side .. "Ankle"] = { v[1], 0, v[2] * k }, { -v[3], 0, 0 }, { v[4], 0, 0 }
	end
	arm(b, "Right", r)
	arm(b, "Left", l)
end

-- a forma do corpo entre duas, sem sair do lugar
local function between(b: Body, from: (b: Body) -> (), to: (b: Body) -> (), k: number)
	b.pose = {}
	to(b)
	local last = b.pose
	b.pose = {}
	from(b)
	blend(b, last, k)
end

-- leva o corpo inteiro: y e z em studs (y negativo = dentro do buraco) e o giro dele
local function carry(b: Body, y: number, z: number, yaw: number?, roll: number?)
	local r = b.pose.Root
	b.pose.Root = { r[1], r[2] + (yaw or 0), r[3] + (roll or 0), r[4] or 0, (r[5] or 0) + y / b.tall, (r[6] or 0) + z / b.tall }
end

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

-- o mesmo giro escrito do jeito mais perto do quadro de antes: assim nenhum braço dá a volta inteira entre dois quadros
local function near(before: V?, v: V): V
	if not before then
		return v
	end
	local x, y, z, bx, by, bz = v[1], v[2], v[3], before[1], before[2], before[3]
	local ax, ay, az = x + 360 * math.round((bx - x) / 360), y + 360 * math.round((by - y) / 360), z + 360 * math.round((bz - z) / 360)
	x, y, z = x + 180, 180 - y, z + 180 -- o outro jeito de escrever o mesmo giro
	local cx, cy, cz = x + 360 * math.round((bx - x) / 360), y + 360 * math.round((by - y) / 360), z + 360 * math.round((bz - z) / 360)
	if math.abs(cx - bx) + math.abs(cy - by) + math.abs(cz - bz) < math.abs(ax - bx) + math.abs(ay - by) + math.abs(az - bz) - 1e-6 then
		ax, ay, az = cx, cy, cz
	end
	return if v[4] then { ax, ay, az, v[4], v[5], v[6] } else { ax, ay, az }
end

local function pose(new: New, fn: Fn, u: number): Pose
	local b = new()
	fn(b, u)
	return b.pose
end

local function bake(p: any, marks: { Mark }, more: any?): any
	local keys, before = {}, {} :: Pose
	for i, mark in marks do
		local out: Pose = {}
		for joint, v in mark.pose do
			-- o laço fecha no mesmo número em que começou
			out[joint] = if p.Looped and i == #marks then (keys[1].Pose :: Pose)[joint] else near(before[joint], v)
		end
		before = out
		table.insert(keys, { T = mark.t, Ease = "Spline", Pose = out })
	end
	local clip: any = { Length = marks[#marks].t, Looped = p.Looped or false, Priority = p.Priority, In = p.In, Out = p.Out, Keys = keys }
	for k, v in more or {} do
		clip[k] = v
	end
	return clip
end

local function plain(new: New, p: any, fn: Fn, times: V?, pause: (() -> ())?): any
	local marks = {}
	local at: V = times or {}
	if not times then
		for k = 0, p.Count do
			at[k + 1] = k / p.Count
		end
	end
	local length = p.Length * (p.Loops or 1)
	for k, u in at do
		table.insert(marks, { t = length * u, pose = pose(new, fn, if p.Looped and k == #at then 0 else u) })
		if pause then
			pause()
		end
	end
	return bake(p, marks)
end

-- em pé, à toa: de onde o tombo sai e onde o Up chega
local function upright(b: Body)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 0, 0, 0, -0.04, 0 }, { -3, 0, 0 }, { 2, 0, 0 }
	stand(b, { 0.39 * b.wide, -b.toe, 0, 6 })
	arm(b, "Right", { 8, 12, 20 })
	arm(b, "Left", { 8, 12, 20 })
end

-- o tombo: escorrega para trás, as pernas para cima, bate sentado, quica e fica tonto
local function tumble(s: Sit, spin: number): Fn
	local FALL = ClipRig.FallTime
	return function(b: Body, u: number)
		local t = u * (FALL + spin)
		local k = math.clamp(t / FALL, 0, 1)
		dizzy(b, s, math.max(0, t - FALL) / spin, smooth((t - FALL * 0.86) / 0.3))
		if k >= 1 then
			return
		end
		local sit = b.pose
		b.pose = {}
		upright(b)
		-- o corpo cai em curva: primeiro para trás, depois para baixo; quica uma vez
		local drop = smooth(k / 0.62)
		blend(b, sit, drop)
		local air, bump = math.sin(math.pi * math.clamp(k / 0.62, 0, 1)), math.sin(math.pi * math.clamp((k - 0.62) / 0.38, 0, 1))
		local r = b.pose.Root
		b.pose.Root = { r[1] + 30 * air + 8 * bump, r[2], r[3] + 8 * air, r[4] or 0, (r[5] or 0) + 0.34 * air + 0.13 * bump, (r[6] or 0) + 0.1 * air }
		b.pose.Neck[1] -= 26 * air - 10 * bump
		for _, side in { "Right", "Left" } do
			local n = if side == "Right" then 1 else 0.6
			b.pose[side .. "Hip"][1] += 34 * air * n + 10 * bump
			b.pose[side .. "Knee"][1] -= 26 * air * (1.4 - n)
			b.pose[side .. "Shoulder"][1] += 86 * air * n
			b.pose[side .. "Shoulder"][3] += (if side == "Right" then 1 else -1) * 40 * air
		end
		float(b)
	end
end

-- levanta: do sentado para em pé no ritmo dele (up = { { quando, quanto } }); hop = o pulinho do fim
local function getUp(s: Sit, up: { V }, hop: number): Fn
	return function(b: Body, u: number)
		local k = track(u, up)
		dizzy(b, s, 0, 0)
		local sit = b.pose
		b.pose = {}
		upright(b)
		-- no caminho os pés vêm para baixo dele e o corpo passa agachado
		local low = math.sin(math.pi * math.clamp(k, 0, 1))
		b.pose.Root = { -14 * low, 0, 0, 0, -0.04 - 0.62 * low, 0.05 * low }
		b.pose.Waist = { -3 - 22 * low, 0, 0 }
		b.pose.Neck = { 2 + 20 * low, 0, 0 }
		local x = (0.39 + 0.14 * low) * b.wide
		stand(b, { x, -b.toe, -16 * low, 10 })
		arm(b, "Right", { 8 + 52 * low, 12 + 20 * low, 20 + 30 * low })
		arm(b, "Left", { 8 + 52 * low, 12 + 20 * low, 20 + 30 * low })
		local to = b.pose
		b.pose = sit
		blend(b, to, math.clamp(k * 1.6, -0.2, 1))
		float(b)
		local jump = hop * math.sin(math.pi * math.clamp((u - 0.4) / 0.4, 0, 1))
		if jump > 0 then
			b.pose.Root[5] = (b.pose.Root[5] or 0) + jump
		end
	end
end

---------------------------------------------------------------------
-- para fora
---------------------------------------------------------------------

function ClipRig.Lazy(new: New, p: any, fn: Fn, times: V?, more: any?): any
	local clip: any = { Length = p.Length * (p.Loops or 1), Looped = p.Looped or false, Priority = p.Priority, In = p.In, Out = p.Out, Cook = true }
	for k, v in more or {} do
		clip[k] = v
	end
	clip.Make = function(pause: (() -> ())?)
		return plain(new, p, fn, times, pause).Keys
	end
	return clip
end

function ClipRig.Warm(clip: any, pause: (() -> ())?)
	if clip.Make then
		clip.Keys = clip.Make(pause)
		clip.Make = nil
	end
end

-- quantas passadas por segundo o clipe dá para o pé acompanhar o chão
function ClipRig.rate(g: any, tall: number, speed: number): number
	return math.max(0.4, math.min(speed, FAST) * g.Duty / (g.Step * tall))
end

ClipRig.Bake, ClipRig.Plain, ClipRig.pose = bake, plain, pose
ClipRig.sin, ClipRig.cos, ClipRig.smooth, ClipRig.during, ClipRig.track = sin, cos, smooth, during, track
ClipRig.turn, ClipRig.mul, ClipRig.back, ClipRig.on, ClipRig.angles, ClipRig.dot, ClipRig.cross, ClipRig.unit = turn, mul, back, on, angles, dot, cross, unit
ClipRig.get, ClipRig.pelvis, ClipRig.chest, ClipRig.foot, ClipRig.stand = get, pelvis, chest, foot, stand
ClipRig.arm, ClipRig.hand, ClipRig.touch, ClipRig.head, ClipRig.aim, ClipRig.hold = arm, hand, touch, head, aim, hold
ClipRig.limbs, ClipRig.between, ClipRig.carry = limbs, between, carry
ClipRig.gait, ClipRig.beats = gait, beats
ClipRig.dizzy, ClipRig.float, ClipRig.blend, ClipRig.upright, ClipRig.tumble, ClipRig.getUp = dizzy, float, blend, upright, tumble, getUp

return ClipRig
