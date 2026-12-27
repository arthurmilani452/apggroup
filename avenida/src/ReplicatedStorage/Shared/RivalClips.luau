--!strict
--[[
	RivalClips (ModuleScript em ReplicatedStorage > Shared): o jeito de cada ladrão rival se mexer (Config.RivalLook.People, pelo Id). Lógica pura (só números,
	testada no Lune), no formato do PedClips: escreve os clipes no BodyClips, e quem toca é o BodyAnim. Um ID em Config.Animations com o mesmo nome ganha.
	  RivalClips.Register(clips, look, pause?)  cria em BodyClips.Clips os clipes de todo mundo: Lad<Id><tipo>. São mais de mil e quinhentas poses: pause() é chamada depois de
	                                        cada uma, para a tela fazer isso aos poucos
	  RivalClips.Name(id, kind)             o nome do clipe
	  RivalClips.Rate(person, kind, speed)  a velocidade do clipe para o pé não patinar a `speed` studs/s (Jog, Sneak, Haul e Run; os outros, 1)
	  RivalClips.Kinds                      os tipos: { Sneak = true, ... }
	Os tipos: Jog (indo roubar, abaixado e aprontando), Sneak (chegando na ponta do pé), Haul (fugindo com o saco no ombro), Run (fugindo sem ele, apavorado),
	Grab (enchendo o saco no balcão), Pry (no portão, com o pé de cabra), Hit (levou uma, sem soltar o saco), Fall (cai sentado e fica tonto), Dizzy (só o tonto,
	em laço), Up (levanta), Angry, Laugh, Bitten (com o cachorro na calça), Thrown (voando pela porta), Rest (no canto dele), Scare (o susto), Rise (sai do
	bueiro) e Dive (mergulha nele).
	No Rise o buraco fica RivalClips.Hole studs atrás de onde ele cai em pé; no Dive, à mesma distância na frente. O que está abaixo do chão, o chão esconde.
	  RivalClips.Lid(id, kind, u)           onde está a tampa do bueiro em cada parte (0 a 1) do Rise e do Dive, a partir do meio do buraco, no quadro dele:
	                                        { x, y, z, giro x, y, z } (studs, graus); no lugar dela, tudo 0
	  RivalClips.Beats(id, kind)            o que se ouve no Rise e no Dive: { { parte (0 a 1), o quê }, ... }, na ordem (Config.Rivals.Show.Sewer.Beats)
	  RivalClips.Calm(kind, u)              o mesmo Rise e Dive sem clipe, para "menos movimento" e para quem está longe: quanto o corpo parado sobe (studs), quanto anda
	                                        no eixo dele (z) e onde está a tampa
	Fall espera no tonto (HoldFrom e HoldAt): BodyAnim.Play(model, nome, { seconds = RivalClips.FallTime + o tempo tonto }); quem não sabe o tempo toca o Fall e
	emenda o Dizzy. O Up começa sentado, como o Fall acaba.
	O que vai com ele está na ficha: o saco na mão (Bag; no Jog, vazio: Bag.Empty) ou em pé no chão, do lado dele (Bag.Floor, no Grab e no Laugh), o pé de cabra
	(Tool) e a que distância do portão ele fica (Gate).
	As contas: o pé vai num caminho certo no chão e a perna dobra para chegar nele (por isso não patina nem afunda, mesmo com o quadril rebolando); a mão vai
	num ponto do corpo ou do mundo e o braço dobra para chegar. Tudo no tamanho de cada um (Scale): x para a direita dele, y para cima, -z para a frente, studs.
]]

local RivalClips = {}

type V = { number }
type Pose = { [string]: V }
-- o corpo de quem se mexe e a pose que está sendo montada
type Body = { tall: number, wide: number, toe: number, palm: number, grip: V, bag: V, mouth: V, tool: V, pose: Pose }
type Fn = (b: Body, u: number) -> ()

local TAU = 2 * math.pi
local ROOT, WAIST, NECK, HIP, SHOULDER, WRIST = 1.95, 2.2, 3.4, { 0.36, 1.85 }, { 0.8, 3.12 }, { 0.97, 1.92 } -- as juntas do boneco (Config.PedestrianLook.Rig)
local THIGH, SHIN, ANKLE, ARM, FORE = 0.75, 0.7, 0.4, 0.6, 0.6
local IDLE, MOVE, ACT, HURT = 0.5, 1, 3, 4 -- quem ganha quando dois tocam juntos

RivalClips.FallTime = 0.7
local FAST = 60 -- acima dessa velocidade (studs/s) o passo não acelera mais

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

-- giro x, depois y, depois z (graus), como as juntas do BodyAnim e o CFrame.Angles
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
	local m = turn(r)
	local at = on(m, { 0, -ROOT * b.tall, 0 })
	return m, { at[1] + (r[4] or 0) * b.tall, at[2] + (ROOT + (r[5] or 0)) * b.tall, at[3] + (r[6] or 0) * b.tall }
end

local function chest(b: Body): (V, V)
	local m, o = pelvis(b)
	local w = turn(get(b, "Waist"))
	local y = WAIST * b.tall
	local a, c = on(m, { 0, y, 0 }), on(mul(m, w), { 0, -y, 0 })
	return mul(m, w), { o[1] + a[1] + c[1], o[2] + a[2] + c[2], o[3] + a[3] + c[3] }
end

---------------------------------------------------------------------
-- a perna que chega no pé e o braço que chega na mão
---------------------------------------------------------------------

-- o pé: a ponta dele em (x, y, z), inclinado `pitch` graus (- = na ponta do pé) e virado `yaw` para fora. Devolve quanto falta para a perna chegar
local function foot(b: Body, side: string, x: number, y: number, z: number, pitch: number?, yaw: number?): number
	local k = if side == "Right" then 1 else -1
	local p, w = pitch or 0, -(yaw or 0) * k
	local m, o = pelvis(b)
	local f = mul(turn({ 0, w, 0 }), turn({ p, 0, 0 }))
	-- da ponta (ou do calcanhar, se ele é que encosta) até o tornozelo
	local tip = on(f, { 0, -ANKLE * b.tall, -b.toe })
	local lift = math.max(-tip[2], ANKLE * b.tall * cos(p) + 0.55 * b.toe * sin(p))
	local a = on(back(m), { x - tip[1] - o[1], y + lift - o[2], z - tip[3] - o[3] })
	local v = { a[1] - HIP[1] * b.wide * k, a[2] - HIP[2] * b.tall, a[3] }
	local l1, l2 = THIGH * b.tall, SHIN * b.tall
	local far = math.sqrt(dot(v, v))
	local d = math.clamp(far, 0.32 * b.tall, l1 + l2 - 0.004)
	local bend = 180 - math.deg(math.acos(math.clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)))
	local down, behind = l1 + l2 * cos(bend), l2 * sin(bend)
	local open = math.deg(math.asin(math.clamp(v[1] * d / math.max(far, 1e-6) / down, -0.8, 0.8)))
	local hip = math.deg(math.atan2(-v[3], -v[2]) + math.atan2(behind, down * cos(open)))
	b.pose[side .. "Hip"], b.pose[side .. "Knee"] = { hip, 0, open }, { -bend, 0, 0 }
	local leg = mul(m, mul(turn({ hip, 0, open }), turn({ -bend, 0, 0 })))
	b.pose[side .. "Ankle"] = angles(mul(back(leg), f))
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
	local p = on(back(m), { x * k - o[1], y - o[2], z - o[3] })
	local s = { p[1] - SHOULDER[1] * b.wide * k, p[2] - SHOULDER[2] * b.tall, p[3] }
	local l1, l2 = ARM * b.tall, FORE * b.tall + b.palm
	local bendTo = if pole then { pole[1] * k, pole[2], pole[3] } else { 0.6 * k, -1, 0.35 }
	local hinge = { 1, 0, 0 }
	local u, w, elbow = { 0, -1, 0 }, { 0, 0, -1 }, 0
	for _ = 1, 5 do -- o braço nasce um pouco de lado: a conta se acerta em poucas voltas
		local off = 0.19 * b.wide * k
		local v = { s[1] - hinge[1] * off, s[2] - hinge[2] * off, s[3] - hinge[3] * off }
		local dir = unit(v)
		local d = math.clamp(math.sqrt(dot(v, v)), math.abs(l1 - l2) + 0.05, l1 + l2 - 0.01)
		local along = dot(bendTo, dir)
		local e = unit({ bendTo[1] - dir[1] * along, bendTo[2] - dir[2] * along, bendTo[3] - dir[3] * along })
		local a = math.acos(math.clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
		u = { dir[1] * math.cos(a) + e[1] * math.sin(a), dir[2] * math.cos(a) + e[2] * math.sin(a), dir[3] * math.cos(a) + e[3] * math.sin(a) }
		local f = unit({ dir[1] * d - u[1] * l1, dir[2] * d - u[2] * l1, dir[3] * d - u[3] * l1 })
		local c = math.clamp(dot(u, f), -1, 1)
		elbow = math.deg(math.acos(c))
		w = unit({ f[1] - u[1] * c, f[2] - u[2] * c, f[3] - u[3] * c })
		hinge = cross(u, w)
	end
	b.pose[side .. "Shoulder"] = angles({ hinge[1], -u[1], -w[1], hinge[2], -u[2], -w[2], hinge[3], -u[3], -w[3] })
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

-- as duas mãos no pé de cabra, com a ponta do gancho parada em `at`, no vão do portão. a = a barra, da mão para a ponta (graus acima do chão); a outra mão
-- fica `spread` studs mais para a ponta
local HOOK = { 0.7, 1.97 } -- do cabo até a ponta do gancho: para o lado dele e ao longo da barra
local function lever(b: Body, at: V, a: number, spread: number, pole: V)
	local y, z = at[2] + HOOK[1] * cos(a) - HOOK[2] * sin(a), at[3] + HOOK[1] * sin(a) + HOOK[2] * cos(a)
	hold(b, "Right", at[1], y, z, pole, turn({ a - 90, 0, 0 }), b.tool)
	hand(b, "Left", -at[1], y + spread * sin(a), z - spread * cos(a), pole)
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

-- a mão direita segura o nó por cima do ombro e o saco pende nas costas. grip = { a mão (o ponto do boneco em pé), o giro do saco, o quanto ele balança }
local function haul(b: Body, grip: { V }, m: number, c: number)
	local at, tilt, swing = grip[1], grip[2], grip[3]
	touch(b, "Right", at[1], at[2], at[3], { 0.55, -0.6, -1 })
	aim(b, "Right", turn({ tilt[1] + swing[1] * m, tilt[2] + swing[2] * c, tilt[3] + swing[2] * 0.6 * m }), b.bag)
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
type Sit = { Root: V, Waist: V, R: V, L: V, Hands: V, Hold: ((b: Body, a: number, c: number) -> ())? }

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

---------------------------------------------------------------------
-- o bueiro (o Rise e o Dive)
---------------------------------------------------------------------

local HOLE = 2.3
RivalClips.Hole = HOLE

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

-- pendurado no buraco, reto e de braços para cima (é como cabe)
local function hang(b: Body)
	b.pose.Root, b.pose.Waist, b.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 0, 0, 0 }, { 0, 0, 0 }
	limbs(b, { 4, 1, 8, -14 }, { 4, 1, 8, -14 }, { 172, 4, 8 }, { 172, 4, 8 })
end

-- em pé depois do pulo: `low` = agachado (0 a 1), os braços soltos para os lados
local function landed(low: number, wide: number, out: number): (b: Body) -> ()
	return function(b: Body)
		b.pose.Root = { 0, 0, 0, 0, -0.04 - 0.42 * low, 0.04 * low }
		b.pose.Waist, b.pose.Neck = { -3 - 20 * low, 0, 0 }, { 2 + 16 * low, 0, 0 }
		stand(b, { wide * b.wide, -b.toe, 0, out })
		arm(b, "Right", { 8 + 26 * low, 12 + 34 * low, 20 + 14 * low })
		arm(b, "Left", { 8 + 26 * low, 12 + 34 * low, 20 + 14 * low })
	end
end

-- a altura de quem salta de `from` até o chão, puxado para cima por `pull` (a curva passa perto da metade dele)
local function spring(q: number, from: number, pull: number, to: number?): number
	return from * (1 - q) ^ 2 + 2 * pull * (1 - q) * q + (to or 0) * q * q
end

-- a tampa escorrega para o lado (de `a` a `b`) e volta ao lugar (de `c` a `d`), virando um pouco
local SLID = { 2.75, 0.1, 0.2 }
local function slid(u: number, a: number, b: number, c: number, d: number): V
	local k = math.min(smooth((u - a) / (b - a)), 1 - smooth((u - c) / (d - c)))
	return { SLID[1] * k, SLID[2] * math.sin(math.pi * k), SLID[3] * k, 0, 46 * k, 0 }
end

local HAT = { 0.22, 2.86, -9 } -- a tampa em cima do gorro do Pantufa, entalado: o lado, a altura e a inclinação

-- a tampa voa de `from` studs do chão e cai no buraco: gira `turns` voltas e passa por trás dele. w = 0 a 1
local function flung(w: number, from: number, high: number, turns: number, side: number): V
	local arc = math.sin(math.pi * w)
	return { side * arc, from * (1 - w) + 4 * high * w * (1 - w), 2.6 * arc, 360 * turns * w, 0, 14 * arc }
end

---------------------------------------------------------------------
-- cada um do seu jeito
---------------------------------------------------------------------

type Style = { [string]: any }

local STYLES: { [string]: Style } = {}
RivalClips.Styles = STYLES

-- MÃO LEVE: pernas de pau e mãos nervosas. Ombro a 3,74 e cabeça a 4,86 do chão
STYLES.MaoLeve = {
	Sit = { Root = { 14, 0, 0, 0, -1.52, 0.35 }, Waist = { -6, 0, 0 }, R = { 0.5, 0.1, -1.95, 38, 16 }, L = { 0.72, 0.1, -1.7, 40, 24 }, Hands = { 0.85, 0.5, 0.85 } },
	Grip = { { 1.14, 4.3, 0.16 }, { 4, -18, 0 }, { 7, 5 } },
	-- corrida de ninja: o corpo lá na frente, os braços esticados para trás com as luvonas voando, o saco vazio junto e o olho procurando dinheiro
	Jog = {
		Loops = 4, Step = 2.1, Duty = 0.2, Lift = 0.62, Land = -16, Off = -50, Air = -58, Track = 0.6, High = -0.24, Bounce = 0.13, Lean = -42, Head = 36, Look = 40, Peer = 8, Sway = 2, Twist = 4,
		Arms = function(b: Body, u: number, m: number, c: number)
			local flap = math.sin(2 * TAU * u)
			arm(b, "Right", { -58 + 5 * c, 20 + 3 * m, 6 }, { -14 + 12 * flap, 0, 8 })
			arm(b, "Left", { -58 - 5 * c, 20 - 3 * m, 6 }, { -14 - 12 * flap, 0, 8 })
		end,
	},
	-- o clássico da ponta do pé, aos saltinhos: encurvado, as luvas penduradas na frente do peito, olho para um lado e para o outro
	Sneak = {
		Loops = 3, Step = 1.8, Duty = 0.27, Lift = 0.62, Land = -50, Off = -60, Air = -26, Track = 0.75, High = 0.04, Bounce = 0.16, Lean = -27, Head = 22, Look = 48, Sway = 3, Twist = 6,
		Arms = function(b: Body, _: number, m: number, c: number)
			touch(b, "Right", 0.4, 3.95 + 0.14 * m, -1.05 - 0.1 * c, { 1, -0.7, 0.3 }, { -74 - 18 * m, 0, 0 })
			touch(b, "Left", 0.4, 3.95 - 0.14 * m, -1.05 + 0.1 * c, { 1, -0.7, 0.3 }, { -74 + 18 * m, 0, 0 })
		end,
	},
	-- passadas de girafa, a cabeça virada para ver quem vem atrás e a luva da frente abanando
	Haul = {
		Loops = 4, Step = 2.1, Duty = 0.22, Lift = 0.6, Land = -20, Off = -52, Air = -66, Track = 0.7, High = -0.08, Bounce = 0.15, Lean = -17, Head = 8, Turned = 22, Look = 26, Sway = 3, Twist = 9,
		Arms = function(b: Body, u: number, m: number, c: number)
			haul(b, STYLES.MaoLeve.Grip, m, c)
			arm(b, "Left", { 62 + 46 * c, 28, 34 + 20 * math.sin(2 * TAU * u) }, { 24 * math.sin(2 * TAU * u), 0, 0 })
		end,
	},
	-- apavorado: os dois braços para cima, balançando que nem boneco de posto
	Run = {
		Loops = 2, Step = 2.15, Duty = 0.2, Lift = 0.72, Land = -18, Off = -52, Air = -70, Track = 0.6, High = -0.04, Bounce = 0.18, Lean = -6, Head = 6, Turned = -14, Look = 22, Sway = 4, Twist = 8,
		Arms = function(b: Body, u: number)
			local a = math.sin(TAU * u)
			arm(b, "Right", { 168, 16 + 30 * a, 24 - 18 * a }, { 0, 0, 30 * a })
			arm(b, "Left", { 168, 16 - 30 * a, 24 + 18 * a }, { 0, 0, -30 * a })
		end,
	},
	-- dedos de pianista: seis punhados rapidinhos, uma mão de cada vez, espiando para os lados
	Grab = function(b: Body, u: number)
		local look = track(u, { { 0, 0 }, { 0.26, 0 }, { 0.34, 46 }, { 0.5, 46 }, { 0.58, 0 }, { 0.76, 0 }, { 0.83, -58 }, { 0.94, -58 }, { 1, 0 } })
		local beat = math.sin(6 * TAU * u)
		b.pose.Root = { 0, -12 + 4 * beat, 0, 0.12, -0.16 - 0.03 * math.cos(12 * TAU * u), 0 }
		b.pose.Waist = { -20, -24 + 10 * beat, -6 }
		b.pose.Neck = { 6, 26 + look, 4 }
		stand(b, { 0.5, -0.5, 0, 14 }, { 0.42, -0.66, 0, 12 })
		for side, k in { Right = 1, Left = -1 } do
			local q = 0.5 + 0.5 * beat * k -- 0 = no balcão, 1 = na boca do saco
			local x, y, z = 0.32 * k + (b.mouth[1] - 0.12 + 0.12 * k - 0.32 * k) * q, 3.05 + (b.mouth[2] + 0.42 - 3.05) * q + 0.5 * math.sin(math.pi * q), -1.4 + (b.mouth[3] + 1.35) * q
			hand(b, side, x * k, y, z, { 1, 0.1, 0.5 }, { -36 * q, 0, 0 })
		end
	end,
	-- pendurado no pé de cabra, com um pé no portão, tremendo de força; no fim ele cede um tanto e volta
	Pry = function(b: Body, u: number)
		local pull, jerk = track(u, { { 0, 0 }, { 0.12, 0 }, { 0.68, 1 }, { 0.78, 1 }, { 0.9, 1.45 }, { 1, 0 } }), during(u, 0.78, 1, 0.08)
		local shake = math.sin(9 * TAU * u) * during(u, 0.2, 0.8, 0.12)
		b.pose.Root = { 9 + 15 * pull, 0, 0.8 * shake, 0, -0.2 - 0.12 * pull, 0.12 + 0.1 * pull }
		b.pose.Waist = { -6 + 6 * pull, 1.6 * shake, 0 }
		b.pose.Neck = { -6 + 10 * jerk, 2 * shake, 6 * pull }
		foot(b, "Right", 0.4, 0, -0.34, 0, 14)
		foot(b, "Left", -0.3, 1.02, -1.5, 66, 0)
		lever(b, { 0.1, 4.4, -1.95 }, 66 - 17 * pull, 0.56, { 1, -0.5, 0.4 })
	end,
	-- encolhe as pernas compridas e esconde a cara atrás da luva (a outra não larga o saco)
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.35 }, { 0.22, 1 }, { 0.6, 0.85 }, { 1, 0 } })
		b.pose.Root = { 0, 10 * k, 6 * k, 0, -0.32 * k, 0.1 * k }
		b.pose.Waist = { -24 * k, 8 * k, 8 * k }
		b.pose.Neck = { -14 * k, 6 * k, 14 * k }
		stand(b, { 0.2, -0.56, -26 * k, -10 * k }, { 0.2, -0.5, -26 * k, -10 * k })
		haul(b, STYLES.MaoLeve.Grip, k, 0)
		head(b, "Left", 0.6 - 0.32 * k, 3.9 + 0.95 * k, -0.95 - 0.2 * k, { 1, -0.6, -0.2 }, { 0, 0, 20 })
	end,
	-- dá o pulo de quem levou choque: as pernas de rã e as luvas para o céu
	Scare = function(b: Body, u: number)
		local up = math.sin(math.pi * math.clamp((u - 0.12) / 0.76, 0, 1))
		b.pose.Root = { 0, 0, 0, 0, 0.95 * up - 0.24 * during(u, 0, 0.3, 0.12), 0 }
		b.pose.Waist, b.pose.Neck = { 8 * up, 0, 0 }, { 14 * up, 0, 0 }
		local y = (0.95 * up + 0.62 * up) * b.tall
		foot(b, "Right", 0.36 + 0.55 * up, y, -0.56, -40 * up, 40 * up)
		foot(b, "Left", -0.36 - 0.55 * up, y, -0.56, -40 * up, 40 * up)
		local a = smooth(u / 0.24)
		arm(b, "Right", { 40 + 126 * a, 10 + 26 * up, 60 - 44 * a })
		arm(b, "Left", { 40 + 126 * a, 10 + 26 * up, 60 - 44 * a })
	end,
	-- birra: pula com os dois pés e soca o ar
	Angry = function(b: Body, u: number)
		local hop = math.abs(math.sin(3 * math.pi * math.min(1, u / 0.86))) * (if u < 0.86 then 1 else 0)
		local n = math.sin(3 * TAU * u) * during(u, 0, 0.94, 0.08)
		b.pose.Root = { 0, 0, 0, 0, 0.34 * hop - 0.07, 0 }
		b.pose.Waist, b.pose.Neck = { -12 + 6 * hop, 8 * n, 0 }, { 10, -8 * n, 8 * n }
		foot(b, "Right", 0.32, 0.3 * hop * b.tall, -0.54, -34 * hop, 6)
		foot(b, "Left", -0.32, 0.3 * hop * b.tall, -0.54, -34 * hop, 6)
		touch(b, "Right", 1.2, 4.5 + 0.7 * hop, -0.75, { 1, -0.8, 0.1 }, { 0, 0, -12 })
		touch(b, "Left", 1.2, 4.5 + 0.7 * hop, -0.75, { 1, -0.8, 0.1 }, { 0, 0, -12 })
	end,
	-- aponta para a pessoa e dá tapa no joelho de tanto rir
	Laugh = function(b: Body, u: number)
		local ha = math.sin(7 * TAU * u) * during(u, 0.08, 0.96, 0.08)
		local low = track(u, { { 0, 0 }, { 0.12, 0.25 }, { 0.42, 0.25 }, { 0.54, 1 }, { 0.88, 1 }, { 1, 0 } })
		b.pose.Root = { 0, -10 * low, 0, 0, -0.05 - 0.2 * low + 0.02 * ha, 0.06 * low }
		b.pose.Waist = { 8 - 50 * low + 4 * ha, -8, 0 }
		b.pose.Neck = { 10 + 16 * low + 7 * ha, 8, 6 * ha }
		stand(b, { 0.36, -0.54, 0, 14 }, { 0.42, -0.6, 0, 14 })
		arm(b, "Left", { 84 - 6 * low + 5 * ha, 6, 6 })
		local slap = math.abs(math.sin(5 * math.pi * u)) * during(u, 0.5, 0.94, 0.08)
		hand(b, "Right", 0.6 + 0.1 * slap, 3.1 - 1.15 * low + 0.7 * slap, -0.5 - 0.55 * low, { 1, 0.2, 0.7 })
	end,
	-- pula num pé só, a outra perna esticada para trás com o cachorro, as mãos na calça
	Bitten = function(b: Body, u: number)
		local hop = math.abs(math.sin(TAU * u))
		local n = math.sin(TAU * u)
		b.pose.Root = { -4, 12 * n, 6 * n, 0.03, 0.3 * hop - 0.14, 0 }
		b.pose.Waist, b.pose.Neck = { -16 + 5 * hop, -26 + 8 * n, 0 }, { 8, -40, 8 * n }
		foot(b, "Left", -0.1, 0.27 * hop * b.tall, -0.6, -30 * hop - 6, 6)
		foot(b, "Right", 0.52, 1.0 + 0.25 * hop, 0.55 + 0.12 * n, -72, 10)
		hand(b, "Right", 0.62, 2.1 + 0.1 * hop, 0.42, { 1, 0.3, 0.6 })
		hand(b, "Left", 0.52, 2.25 + 0.1 * hop, 0.3, { 1, 0.3, 0.4 })
	end,
	-- voando de barriga para baixo: nada no ar, braço de um lado e perna do outro
	Thrown = function(b: Body, u: number)
		local s, c = math.sin(TAU * u), math.cos(TAU * u)
		b.pose.Root = { -34, 10 * s, 14 * c, 0, 0, 0 }
		b.pose.Waist, b.pose.Neck = { 14, 12 * s, 10 * c }, { 26, 0, 12 * s }
		arm(b, "Right", { 110 + 70 * s, 34 + 40 * c, 16 })
		arm(b, "Left", { 110 - 70 * s, 34 - 40 * c, 16 })
		b.pose.RightHip, b.pose.RightKnee, b.pose.RightAnkle = { 10 + 58 * c, 0, 14 }, { -52 - 40 * s, 0, 0 }, { -24, 0, 0 }
		b.pose.LeftHip, b.pose.LeftKnee, b.pose.LeftAnkle = { 10 - 58 * c, 0, -14 }, { -52 + 40 * s, 0, 0 }, { -24, 0, 0 }
	end,
	-- em pé, contando nota: a mão direita passa uma por uma para a esquerda, e de vez em quando ele confere se tem alguém olhando
	Rest = function(b: Body, u: number)
		local peek = during(u, 0.72, 0.97, 0.06)
		local n = (12 * u) % 1
		local go = if peek > 0.02 then 0 else math.sin(math.pi * n)
		b.pose.Root = { 0, 6, 3, 0.07, -0.05 + 0.012 * math.sin(2 * TAU * u), 0 }
		b.pose.Waist = { -9 - 3 * peek, 4 * math.sin(TAU * u), -3 }
		b.pose.Neck = { -22 + 26 * peek, 52 * peek * (if u < 0.845 then 1 else 1 - 2 * smooth((u - 0.845) / 0.05)), 3 }
		stand(b, { 0.3, -0.54, 0, 10 }, { 0.5, -0.66, 0, 22 })
		touch(b, "Left", 0.18 + 0.1 * peek, 3.2 - 0.05 * peek, -1.02 + 0.25 * peek, { 1, -0.7, 0.2 }, { 34, 0, 0 })
		touch(b, "Right", 0.12 + 0.4 * go + 0.1 * peek, 3.42 + 0.1 * go - 0.2 * peek, -1.12 + 0.1 * go + 0.3 * peek, { 1, -0.7, 0.2 }, { 20, 0, -20 * go })
	end,
	-- só os olhos na beirada, as luvas segurando e a tampa de chapéu; confere os dois lados e salta que nem mola
	Rise = function(b: Body, u: number)
		local q = math.clamp((u - 0.68) / 0.24, 0, 1)
		local deep = track(u, { { 0, -7.6 }, { 0.14, -7.6 }, { 0.26, -4.1 }, { 0.57, -4.1 }, { 0.66, -5 }, { 1, -5 } })
		local look = track(u, { { 0.28, 0 }, { 0.33, 50 }, { 0.41, 50 }, { 0.46, -50 }, { 0.55, -50 }, { 0.6, 0 } })
		if q < 0.55 then
			between(b, hang, function(o: Body)
				o.pose.Root, o.pose.Waist, o.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 10, 0, 0 }, { 16, 0, 0 }
				limbs(o, { 46, 32, 96, -26 }, { 46, 32, 96, -26 }, { 160, 34, 16 }, { 160, 34, 16 })
			end, smooth(q / 0.4))
		else
			between(b, function(o: Body)
				o.pose.Root, o.pose.Waist, o.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 10, 0, 0 }, { 16, 0, 0 }
				limbs(o, { 46, 32, 96, -26 }, { 46, 32, 96, -26 }, { 160, 34, 16 }, { 160, 34, 16 })
			end, landed(track(u, { { 0.88, 0.2 }, { 0.93, 1 }, { 1, 0.1 } }), 0.42, 12), smooth((q - 0.62) / 0.34))
		end
		carry(b, if q <= 0 then deep else spring(q, -5, 7.4), HOLE * (1 - smooth((q - 0.26) / 0.7)), 0.24 * look)
		b.pose.Neck[2] += 0.76 * look
		if q < 0.3 then -- as luvas na beirada
			local free = b.pose
			b.pose = table.clone(free)
			hand(b, "Right", 1.22, 0.34, HOLE - 0.42, { 1, 0.6, 0.6 }, { -50, 0, 0 })
			hand(b, "Left", 1.22, 0.34, HOLE - 0.42, { 1, 0.6, 0.6 }, { -50, 0, 0 })
			blend(b, free, smooth(q / 0.28))
		end
	end,
	-- de cabeça, com as pernas de pau esperneando para fora antes de sumir
	Dive = function(b: Body, u: number)
		local p, slip = math.clamp((u - 0.18) / 0.44, 0, 1), smooth((u - 0.78) / 0.12)
		local kick = math.sin(5 * TAU * u) * during(u, 0.6, 0.86, 0.06)
		between(b, landed(track(u, { { 0, 0 }, { 0.13, 1 }, { 0.22, 0.2 } }), 0.42, 12), function(o: Body)
			o.pose.Root, o.pose.Waist, o.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 0, 0, 0 }, { 8, 0, 0 }
			limbs(o, { 6 + 44 * kick, 4, 14 + 22 * math.abs(kick), -40 }, { 6 - 44 * kick, 4, 14 + 22 * math.abs(kick), -40 }, { 174, 4, 6 }, { 174, 4, 6 })
		end, smooth(p / 0.4))
		b.pose.Root[1] -= 180 * smooth((p - 0.06) / 0.86)
		carry(b, spring(p, 0, 6.2, -2.6) - 4.6 * slip, -HOLE * smooth(p / 0.72))
	end,
	Beats = {
		Rise = { { 0.02, "rattle" }, { 0.07, "rattle" }, { 0.68, "spring" }, { 0.925, "land" }, { 0.98, "clang" } },
		Dive = { { 0.02, "slide" }, { 0.18, "hop" }, { 0.8, "gulp" }, { 0.985, "clang" } },
	},
	Lid = {
		-- treme, sobe na cabeça dele, e voa quando ele salta
		Rise = function(u: number): V
			local deep = track(u, { { 0, -7.6 }, { 0.14, -7.6 }, { 0.26, -4.1 }, { 0.57, -4.1 }, { 0.66, -5 }, { 1, -5 } })
			local look = track(u, { { 0.28, 0 }, { 0.33, 50 }, { 0.41, 50 }, { 0.46, -50 }, { 0.55, -50 }, { 0.6, 0 } })
			if u < 0.68 then
				local rest = math.max(0, 6.8 + deep) -- pousada no pompom do gorro
				local shake = math.sin(26 * TAU * u) * during(u, 0.02, 0.12, 0.02)
				return { 0, rest + 0.07 * math.abs(shake), 0, 0, look * math.min(1, rest), 5 * shake + 7 * math.min(1, rest) }
			end
			return flung(math.clamp((u - 0.68) / 0.3, 0, 1), 1.8, 5.4, 2, 1.2)
		end,
		Dive = function(u: number): V
			return slid(u, 0.02, 0.16, 0.88, 0.99)
		end,
	},
	-- um salto de mola: recolhe as pernas e já está de pé, conferindo se está inteiro
	Up = { { 0, 0 }, { 0.3, 0.34 }, { 0.62, 1 } },
	UpHop = 0.5,
}

-- DONA FUMAÇA: baixinha, rebola em tudo e não perde a pose. Ombro a 2,37 e cabeça a 3,38
STYLES.Fumaca = {
	Sit = { Root = { 6, 0, 0, 0, -1.42, 0.2 }, Waist = { 2, 0, 0 }, R = { 0.34, 0.06, -1.3, 30, 4 }, L = { 0.44, 0.06, -1.24, 34, 10 }, Hands = { 1.12, 0.36, 0.3 },
		Hold = function(b: Body, _: number, c: number) -- a madame desmaiada: as costas da mão na testa
			head(b, "Right", 0.2, 4.34 + 0.03 * c, -0.72, { 0.8, -1, -0.5 }, { -30, 0, 0 })
		end,
	},
	Grip = { { 1.3, 2.62, 0.02 }, { 4, 16, 0 }, { 6, 8 } },
	-- vai saltitando para o serviço, girando o saco vazio que nem bolsinha
	Jog = {
		Loops = 4, Step = 2, Duty = 0.2, Lift = 0.56, Land = -26, Off = -46, Air = -36, Track = 0.45, High = -0.06, Bounce = 0.24, Lean = -13, Head = 12, Look = 24, Peer = 12, Sway = 9, Side = 0.05, Twist = 14,
		Arms = function(b: Body, u: number, m: number, c: number)
			arm(b, "Right", { 54 + 8 * m, 46, 52 }, { 66 * math.sin(TAU * u), 0, 0 })
			arm(b, "Left", { 10 + 34 * c, 58, 40 }, { 40, 0, 14 * m })
		end,
	},
	-- desfila até na hora de roubar: um pé na frente do outro, a mão na cintura e a outra no ar, o nariz empinado
	Sneak = {
		Loops = 3, Step = 1.75, Duty = 0.27, Lift = 0.36, Land = -36, Off = -48, Air = -30, Track = 0.22, High = 0.02, Bounce = 0.1, Lean = 7, Head = 12, Look = 34, Sway = 11, Side = 0.1, Twist = 15,
		Arms = function(b: Body, _: number, m: number, c: number)
			touch(b, "Right", 0.84, 1.82, -0.12, { 1, 0.1, 0.7 }, { 30, 0, 30 })
			arm(b, "Left", { 36 + 12 * c, 34, 92 + 8 * m }, { 46 + 16 * m, 0, 26 })
		end,
	},
	-- passinho ligeiro, o quadril de um lado para o outro e a mão solta abanando, sem olhar para trás
	Haul = {
		Loops = 2, Step = 1.9, Duty = 0.22, Lift = 0.36, Land = -16, Off = -46, Air = -56, Track = 0.55, High = -0.06, Bounce = 0.1, Lean = -5, Head = 14, Look = 8, Sway = 11, Side = 0.08, Twist = 17,
		Arms = function(b: Body, u: number, m: number, c: number)
			haul(b, STYLES.Fumaca.Grip, m, c)
			arm(b, "Left", { 34 + 30 * c, 46, 74 }, { 0, 0, 34 * math.sin(TAU * u) })
		end,
	},
	-- o saco que se dane, o cabelo não: corre segurando a nuvem com as duas mãos
	Run = {
		Loops = 2, Step = 1.95, Duty = 0.2, Lift = 0.4, Land = -16, Off = -46, Air = -56, Track = 0.6, High = -0.06, Bounce = 0.13, Lean = -15, Head = 14, Nod = 4, Look = 14, Sway = 7, Side = 0.06, Twist = 9,
		Arms = function(b: Body, _: number, m: number)
			head(b, "Right", 1.02, 3.2 + 0.05 * m, -0.42, { 1, -0.2, -0.2 })
			head(b, "Left", 1.02, 3.2 - 0.05 * m, -0.42, { 1, -0.2, -0.2 })
		end,
	},
	-- pega o maço com as duas mãos na ponta do pé, dá uma giradinha e joga no saco com uma quadrilada
	Grab = function(b: Body, u: number)
		local v = (2 * u) % 1
		local q = track(v, { { 0, 0 }, { 0.16, 0 }, { 0.44, 1 }, { 0.68, 1 }, { 1, 0 } })
		local bump, dip = during(v, 0.44, 0.76, 0.1), during(v, 0.04, 0.3, 0.1)
		b.pose.Root = { 0, -36 * q, -9 * bump, 0.16 * bump - 0.02, 0.1 - 0.05 * dip - 0.14 * bump, 0 }
		b.pose.Waist = { -8 - 8 * dip - 8 * q, -30 * q, 10 * bump }
		b.pose.Neck = { 8 - 6 * dip, 14 * q, -8 * bump }
		foot(b, "Right", 0.42, 0, -0.76, -24 + 20 * bump, 8)
		foot(b, "Left", -0.36, 0, -0.76, -24 - 16 * bump, 8)
		local lift = 0.36 * math.sin(math.pi * q)
		for side, k in { Right = 1, Left = -1 } do
			local x, y, z = 0.3 * k + (b.mouth[1] - 0.1 - 0.08 * k) * q, 2.86 + (b.mouth[2] + 0.36 - 2.86) * q + lift, -0.98 + (b.mouth[3] + 0.8 - 0.1 * k) * q
			hand(b, side, x * k, y, z, { 1, 0, 0.3 }, { -20 - 20 * bump, 0, 0 })
		end
	end,
	-- balança o corpo inteiro na barra: senta, senta, e dá a quadrilada
	Pry = function(b: Body, u: number)
		local jerk = track(u, { { 0, 0 }, { 0.7, 0 }, { 0.85, 1 }, { 1, 0 } })
		local rock = math.sin(2 * TAU * u) * during(u, 0, 0.72, 0.1)
		b.pose.Root = { 2 + 6 * rock + 10 * jerk, 8 * rock - 12 * jerk, 5 * rock - 12 * jerk, 0.06 * rock + 0.14 * jerk, -0.16 - 0.06 * rock - 0.12 * jerk, -0.12 + 0.06 * rock + 0.1 * jerk }
		b.pose.Waist = { -9 - 4 * rock - 2 * jerk, -6 * rock + 8 * jerk, -4 * rock + 12 * jerk }
		b.pose.Neck = { 8 + 8 * jerk, 4, 0 }
		stand(b, { 0.62, -0.95, 0, 16 }, { 0.52, -0.55, 0, 16 })
		lever(b, { 0.06, 3.28, -2.3 }, 58 - 5 * rock - 15 * jerk, 0.3, { 1, -0.6, 0.2 })
	end,
	-- a ofendida: a mão na bochecha, o corpo virado de lado (o saco continua no ombro)
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.35 }, { 0.22, 1 }, { 0.62, 0.8 }, { 1, 0 } })
		b.pose.Root = { 4 * k, 20 * k, -8 * k, -0.06 * k, -0.18 * k, 0.12 * k }
		b.pose.Waist = { -8 * k, 12 * k, -10 * k }
		b.pose.Neck = { -4 * k, 8 * k, -16 * k }
		stand(b, { 0.44, -0.8, -20 * k, 6 }, { 0.44, -0.62, 0, 6 })
		haul(b, STYLES.Fumaca.Grip, k, 0)
		head(b, "Left", 0.74 + 0.1 * (1 - k), 2.2 + 0.95 * k, -0.66, { 1, -0.6, 0 })
	end,
	-- salta para trás com as mãos no rosto, os pezinhos batendo
	Scare = function(b: Body, u: number)
		local up = math.sin(math.pi * math.clamp((u - 0.1) / 0.8, 0, 1))
		local n = math.sin(3 * TAU * u) * up
		b.pose.Root = { 12 * up, 0, 0, 0, 0.62 * up - 0.12 * during(u, 0, 0.26, 0.1), 0.24 * up }
		b.pose.Waist, b.pose.Neck = { 8 * up, 0, 0 }, { 8 * up, 0, 0 }
		local y = 0.62 * up * b.tall
		foot(b, "Right", 0.42, y + 0.2 * up + 0.1 * n, -0.8 + 0.2 * n, -20 * up, 4)
		foot(b, "Left", -0.42, y + 0.2 * up - 0.1 * n, -0.8 - 0.2 * n, -20 * up, 4)
		local a = smooth(u / 0.22)
		touch(b, "Right", 0.95 - 0.16 * a, 2.0 + 1.05 * a, -0.62, { 1, -0.4, 0.1 })
		touch(b, "Left", 0.95 - 0.16 * a, 2.0 + 1.05 * a, -0.62, { 1, -0.4, 0.1 })
	end,
	-- mão na cintura, o pezinho batendo e o dedo na cara
	Angry = function(b: Body, u: number)
		local tap, wag = math.max(0, math.sin(5 * TAU * u)) * during(u, 0, 0.96, 0.05), math.sin(4 * TAU * u) * during(u, 0.06, 0.94, 0.08)
		b.pose.Root = { 0, 0, -7, -0.12, -0.03, 0 }
		b.pose.Waist, b.pose.Neck = { 4, 3 * wag, 11 }, { 10, -4 * wag, -9 + 6 * wag }
		foot(b, "Left", -0.4, 0, -0.74, 0, 6)
		foot(b, "Right", 0.52, 0, -0.98, 26 * tap, 18)
		touch(b, "Left", 0.84, 1.84, -0.1, { 1, 0.1, 0.7 }, { 30, 0, 30 })
		arm(b, "Right", { 74, 8 + 7 * wag, 62 + 10 * wag }, { 0, 0, 26 * wag })
	end,
	-- ohohô: o corpo para trás, a mão na frente da boca e a outra abanando a pessoa embora
	Laugh = function(b: Body, u: number)
		local up = during(u, 0.02, 0.98, 0.14)
		local ha = math.sin(5 * TAU * u) * up
		b.pose.Root = { 7 * up, 14 * up, 4 * ha, 0.05 * ha, -0.04 + 0.03 * ha, 0 }
		b.pose.Waist = { 14 * up + 3 * ha, 8 * up, -5 * ha }
		b.pose.Neck = { 16 * up + 5 * ha, -16 * up, 4 * ha }
		stand(b, { 0.38, -0.8, 0, 8 }, { 0.5, -0.66, 0, 14 })
		touch(b, "Right", 0.9 - 0.62 * up, 2.0 + 0.82 * up, -0.55 - 0.42 * up, { 1, -0.2, -0.2 }, { 0, 0, 0 })
		arm(b, "Left", { 30 + 26 * up, 40 * up + 10, 60 - 20 * up }, { 30 * math.sin(3 * TAU * u) * up, 0, 0 })
	end,
	-- roda o quadril para sacudir o bicho, as mãos na roupa e o nariz para cima
	Bitten = function(b: Body, u: number)
		local hop, n = math.abs(math.sin(TAU * u)), math.sin(TAU * u)
		b.pose.Root = { 4, 26 * n, 12 * n, 0.05 * n, 0.26 * hop - 0.12, 0 }
		b.pose.Waist, b.pose.Neck = { 6, -30 * n, -14 * n }, { 14, 30 * n, 8 * n }
		foot(b, "Right", 0.2, 0.26 * hop * b.tall, -0.78, -24 * hop, 0)
		foot(b, "Left", -0.42, 0.62 + 0.2 * hop, -0.1 + 0.14 * n, -58, 8)
		hand(b, "Right", 0.86, 1.42 + 0.1 * hop, 0.34, { 1, 0.4, 0.7 })
		hand(b, "Left", 0.86, 1.42 + 0.1 * hop, 0.34, { 1, 0.4, 0.7 })
	end,
	-- voando sentada, encolhida, esperneando e segurando o cabelo com uma mão
	Thrown = function(b: Body, u: number)
		local s, c = math.sin(TAU * u), math.cos(TAU * u)
		b.pose.Root = { 34, 14 * c, 16 * s, 0, 0, 0 }
		b.pose.Waist, b.pose.Neck = { -26, 6 * s, 0 }, { -6, 0, 10 * c }
		head(b, "Right", 1.02, 3.2, -0.4, { 1, -0.2, -0.2 })
		arm(b, "Left", { 90 + 60 * s, 60 + 40 * c, 20 })
		b.pose.RightHip, b.pose.RightKnee, b.pose.RightAnkle = { 84 + 30 * s, 0, 8 }, { -48 + 40 * c, 0, 0 }, { -10, 0, 0 }
		b.pose.LeftHip, b.pose.LeftKnee, b.pose.LeftAnkle = { 84 - 30 * s, 0, -8 }, { -48 - 40 * c, 0, 0 }, { -10, 0, 0 }
	end,
	-- sentada na poltrona (o assento a RivalClips.Seat do chão), a perna cruzada balançando, o leque de notas na mão direita e a esquerda no gato
	Rest = function(b: Body, u: number)
		local fan, slow = math.sin(8 * TAU * u) * (1 - 0.8 * during(u, 0.62, 0.82, 0.05)), math.sin(TAU * u)
		b.pose.Root = { 7, 0, 0, 0, (RivalClips.Seat.Fumaca - 1.2) / b.tall, 0 }
		b.pose.Waist = { 3 + 1.5 * math.sin(2 * TAU * u), 5 * slow, 2 * slow }
		b.pose.Neck = { 10 + 4 * during(u, 0.62, 0.82, 0.05), -8 * slow + 22 * during(u, 0.62, 0.82, 0.05), 5 * slow }
		b.pose.LeftHip, b.pose.LeftKnee, b.pose.LeftAnkle = { 84, 0, 4 }, { -78, 0, 0 }, { -10, 0, 0 }
		b.pose.RightHip, b.pose.RightKnee, b.pose.RightAnkle = { 104, 0, -20 }, { -58 + 9 * math.sin(3 * TAU * u), 0, 0 }, { -8, 0, 0 }
		touch(b, "Right", 1.16, 2.32, -0.72, { 1, -0.9, 0.1 }, { 20, 26 + 30 * fan, 0 })
		touch(b, "Left", 1.52, 2.46, 0.14 + 0.26 * math.sin(2 * TAU * u), { 1, 0.3, 0.6 }, { 60, 0, 0 })
	end,
	-- sobe na coluna de fumaça de braços cruzados, que nem vampira; abre os braços, dá uma volta no ar e pousa
	Rise = function(b: Body, u: number)
		local open, q = smooth((u - 0.5) / 0.12), math.clamp((u - 0.68) / 0.22, 0, 1)
		local function up(o: Body)
			o.pose.Root, o.pose.Waist, o.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 2 + 8 * open, 0, 0 }, { 2 + 10 * open, 0, 0 }
			limbs(o, { 10 * open, 1, 4 + 30 * open, -34 }, { 0, 1, 4, -34 }, { 118, 62, 26 }, { 118, 62, 26 })
			local free = o.pose
			o.pose = table.clone(free)
			touch(o, "Right", -0.34, 2.42, -0.66, { 1, -0.7, -0.1 })
			touch(o, "Left", -0.34, 2.26, -0.6, { 1, -0.7, -0.1 })
			blend(o, free, open)
		end
		between(b, up, function(o: Body)
			landed(track(u, { { 0.84, 0.1 }, { 0.92, 0.7 }, { 1, 0 } }), 0.38, 8)(o)
			o.pose.Root[3], o.pose.Waist[3], o.pose.Neck[1] = -7, 9, 12
			local free = o.pose
			o.pose = table.clone(free)
			touch(o, "Left", 0.84, 1.84, -0.1, { 1, 0.1, 0.7 }, { 30, 0, 30 })
			blend(o, free, 0)
		end, smooth((q - 0.55) / 0.45))
		local sway = math.sin(3 * TAU * u) * during(u, 0.24, 0.7, 0.1)
		carry(b, track(u, { { 0, -6 }, { 0.2, -6 }, { 0.6, 0.5 }, { 0.68, 0.6 } }) * (1 - q) + 1.7 * math.sin(math.pi * q) * (1 - 0.3 * q), HOLE * (1 - smooth(q / 0.92)), -360 * smooth(q / 0.95), 3 * sway)
	end,
	-- um pulinho com meia-volta, fica em cima da fumaça, dá tchauzinho e afunda
	Dive = function(b: Body, u: number)
		local q, sink = math.clamp((u - 0.1) / 0.28, 0, 1), smooth((u - 0.56) / 0.36)
		local wave, tuck = math.sin(4.5 * TAU * u) * during(u, 0.36, 0.95, 0.06), smooth((u - 0.62) / 0.12) -- e o braço recolhe para caber no buraco
		between(b, landed(track(u, { { 0, 0 }, { 0.07, 0.8 }, { 0.14, 0 } }), 0.38, 8), function(o: Body)
			o.pose.Root, o.pose.Waist, o.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 5, 0, -4 }, { 10, 0, 8 }
			limbs(o, { 0, 1, 4, -30 }, { 8, 1, 26, -34 }, { 34 + 138 * tuck, (92 + 16 * wave) * (1 - tuck) + 4, 58 - 48 * tuck }, { 10, 8, 10 }) -- (a mão passa do cabelo: senão ninguém vê o tchau)
			o.pose.RightWrist = { 0, 0, 30 * wave }
		end, smooth(q / 0.6))
		carry(b, 1.5 * math.sin(math.pi * q) + 0.25 * smooth((q - 0.8) / 0.2) - 6.4 * sink, -HOLE * smooth(q), 180 * smooth(q))
	end,
	Beats = {
		Rise = { { 0.02, "smoke" }, { 0.1, "slide" }, { 0.52, "laugh" }, { 0.915, "land" }, { 0.98, "clang" } },
		Dive = { { 0.02, "slide" }, { 0.5, "smoke" }, { 0.99, "clang" } },
	},
	Lid = {
		-- a fumaça empurra a tampa: ela sobe tremendo, escorrega de lado e volta sozinha
		Rise = function(u: number): V
			local v = slid(u, 0.08, 0.22, 0.88, 0.98)
			local boil = math.sin(20 * TAU * u) * during(u, 0.01, 0.2, 0.03)
			v[2] += 0.5 * during(u, 0.03, 0.2, 0.06) + 0.08 * math.abs(boil)
			v[6] += 5 * boil
			return v
		end,
		Dive = function(u: number): V
			return slid(u, 0, 0.12, 0.9, 1)
		end,
	},
	-- levanta sem pressa, bate a poeira do quadril e ajeita o cabelo
	Up = { { 0, 0 }, { 0.16, 0.06 }, { 0.6, 0.92 }, { 0.74, 1 } },
	UpHop = 0,
}

-- BETO PANTUFA: a barriga chega primeiro e ele vem depois. Ombro a 3,03 e cabeça a 4,11
STYLES.Pantufa = {
	Sit = { Root = { 22, 0, 0, 0, -1.42, 0.3 }, Waist = { -8, 0, 0 }, R = { 0.86, 0.1, -1.5, 34, 26 }, L = { 0.86, 0.1, -1.5, 34, 26 }, Hands = { 1.36, 0.42, 0.5 },
		Hold = function(b: Body, a: number, c: number) -- as duas mãos na barriga, que mexe
			touch(b, "Right", 0.66, 2.36 + 0.05 * c, -1.24, { 1, 0, 0.3 })
			touch(b, "Left", 0.66, 2.36 - 0.05 * a, -1.24, { 1, 0, 0.3 })
		end,
	},
	Grip = { { 1.34, 3.5, 0.12 }, { -14, -26, 0 }, { 5, 4 } },
	-- trota abaixado, esfregando as mãos; o saco vazio vai pendurado na faixa do roupão
	Jog = {
		Loops = 4, Step = 1.75, Duty = 0.22, Lift = 0.42, Land = -4, Off = -36, Air = -18, Out = 14, Track = 1.2, High = -0.18, Bounce = 0.13, Lean = -22, Head = 18, Nod = 4, Look = 30, Peer = 8, Sway = 9, Side = 0.1, Twist = 4,
		Arms = function(b: Body, u: number)
			local r = math.sin(2 * TAU * u)
			touch(b, "Right", 0.13, 2.86 + 0.12 * r, -1.46 - 0.05 * r, { 1, 0.1, 0.3 }, { 0, 0, 24 })
			touch(b, "Left", 0.13, 2.86 - 0.12 * r, -1.46 + 0.05 * r, { 1, 0.1, 0.3 }, { 0, 0, 24 })
		end,
	},
	-- tenta não fazer barulho: o dedo na boca, a outra mão equilibrando, e a barriga indo de um lado para o outro
	Sneak = {
		Loops = 3, Step = 1.5, Duty = 0.3, Lift = 0.42, Land = -34, Off = -42, Air = -12, Out = 12, Track = 1.25, High = 0, Bounce = 0.1, Lean = -4, Head = 4, Look = 34, Sway = 8, Side = 0.15, Twist = 5,
		Arms = function(b: Body, _: number, m: number, c: number)
			head(b, "Right", 0.16, 3.6, -1.04, { 1, -0.7, 0 }, { 24, 0, 0 })
			arm(b, "Left", { 22 + 10 * c, 66 + 12 * m, 22 }, { 0, 0, -20 })
		end,
	},
	-- dobrado debaixo do sacão, bufando a cada passo, a pantufa batendo chapada no chão
	Haul = {
		Loops = 2, Step = 1.7, Duty = 0.24, Lift = 0.3, Land = 4, Off = -30, Air = -18, Out = 14, Track = 1.25, High = -0.18, Bounce = 0.09, Lean = -32, Head = 28, Nod = 7, Pump = 4, Look = 10, Sway = 9, Side = 0.14, Twist = 6,
		Arms = function(b: Body, _: number, m: number, c: number)
			haul(b, STYLES.Pantufa.Grip, m, c)
			arm(b, "Left", { 6 + 44 * c, 40, 62 }, { 0, 0, 0 })
		end,
	},
	-- corre com o corpo para trás: uma mão no gorro, a outra segurando a barriga
	Run = {
		Loops = 2, Step = 1.75, Duty = 0.22, Lift = 0.4, Land = 2, Off = -34, Air = -30, Out = 16, Track = 1.2, High = -0.12, Bounce = 0.12, Lean = 9, Head = -2, Nod = 6, Pump = -5, Look = 16, Sway = 10, Side = 0.13, Twist = 10,
		Arms = function(b: Body, _: number, m: number)
			head(b, "Left", 0.86, 4.4, -0.24, { 1, -0.1, 0 })
			touch(b, "Right", 0.62, 2.3 + 0.07 * m, -1.3, { 1, 0, 0.3 })
		end,
	},
	-- abraça tudo o que está no balcão com os antebraços, despeja no saco e soca para caber
	Grab = function(b: Body, u: number)
		local side = track(u, { { 0, 0 }, { 0.3, 0 }, { 0.46, 1 }, { 0.88, 1 }, { 1, 0 } }) -- 0 = no balcão, 1 = no saco
		local wide = track(u, { { 0, 0.5 }, { 0.09, 1 }, { 0.3, 0 }, { 0.9, 0 }, { 1, 0.5 } }) -- os braços abertos no balcão, e fecham puxando tudo
		local punch = math.abs(math.sin(6 * math.pi * u)) * during(u, 0.5, 0.86, 0.06)
		b.pose.Root = { 0, -34 * side, 3 * side, 0.1 * side, -0.05 + 0.08 * side - 0.12 * punch, 0 }
		b.pose.Waist = { -14 - 8 * wide * (1 - side) + 4 * side - 8 * punch, -22 * side, 0 }
		b.pose.Neck = { 2 - 8 * side, 4 * side, 0 }
		stand(b, { 0.62, -0.8, -12 * side, 16 }, { 0.62, -0.84, -12 * side, 16 })
		for name, k in { Right = 1, Left = -1 } do
			local x, y, z = (0.34 + 0.6 * wide) * k, 3.1 + 0.3 * math.sin(math.pi * side), -1.68 + 0.34 * (1 - wide)
			local mx, my, mz = b.mouth[1] - 0.14 + 0.14 * k, b.mouth[2] + 0.42 - 0.34 * (if k == 1 then punch else 1 - punch) * during(u, 0.5, 0.88, 0.06), b.mouth[3] - 0.1
			hand(b, name, (x + (mx - x) * side) * k, y + (my - y) * side, z + (mz - z) * side, { 1, 0.3, 0.4 })
		end
	end,
	-- joga a barriga em cima da barra: sobe na ponta da pantufa e cai com tudo
	Pry = function(b: Body, u: number)
		local up = track(u, { { 0, 0 }, { 0.12, 0 }, { 0.58, 1 }, { 0.74, 1 }, { 0.87, -0.6 }, { 1, 0 } })
		local shake = math.sin(8 * TAU * u) * during(u, 0.3, 0.76, 0.1)
		b.pose.Root = { -4 - 4 * up, 0, 1.2 * shake, 0, -0.14 + 0.22 * up, -0.02 - 0.03 * up }
		b.pose.Waist = { -12 + 10 * up, 2 * shake, 0 }
		b.pose.Neck = { 6 + 6 * up, 0, 3 * shake }
		local tip = -34 * math.max(0, up)
		stand(b, { 0.66, -0.84, tip, 14 }, { 0.66, -0.84, tip, 14 })
		lever(b, { 0.12, 2.85, -3.4 }, 25 - 14 * up, 0.5, { 1, 0.3, 0.3 })
	end,
	-- a pancada dobra a barriga: uma mão nela, a cabeça para a frente e um pulinho para trás (o saco fica)
	Hit = function(b: Body, u: number)
		local k = track(u, { { 0, 0.35 }, { 0.2, 1 }, { 0.6, 0.85 }, { 1, 0 } })
		local hop = math.sin(math.pi * math.clamp(u / 0.5, 0, 1))
		b.pose.Root = { 0, 0, 5 * k, 0, 0.12 * hop - 0.14 * k, 0.3 * k }
		b.pose.Waist = { -32 * k, 0, -6 * k }
		b.pose.Neck = { 6 * k, 0, -14 * k }
		foot(b, "Right", 0.56, 0.12 * hop, -0.84, -16 * hop, 14)
		foot(b, "Left", -0.56, 0.12 * hop, -0.84, -16 * hop, 14)
		haul(b, STYLES.Pantufa.Grip, k, 0)
		touch(b, "Left", 1.1 - 0.6 * k, 2.1 + 0.1 * k, -0.7 - 0.7 * k, { 1, 0, 0.3 })
	end,
	-- o pulo é baixo, mas ele puxa o gorro até a orelha
	Scare = function(b: Body, u: number)
		local up = math.sin(math.pi * math.clamp((u - 0.14) / 0.7, 0, 1))
		b.pose.Root = { -3 * up, 0, 0, 0, 0.46 * up - 0.22 * during(u, 0, 0.3, 0.12), 0 }
		b.pose.Waist, b.pose.Neck = { 6 * up, 0, 0 }, { -10 * smooth(u / 0.3), 0, 0 }
		local y = 0.46 * up * b.tall
		foot(b, "Right", 0.5 + 0.3 * up, y + 0.16 * up, -0.84, 24 * up, 16 + 20 * up)
		foot(b, "Left", -0.5 - 0.3 * up, y + 0.16 * up, -0.84, 24 * up, 16 + 20 * up)
		local a = smooth(u / 0.24)
		head(b, "Right", 0.86, 2.6 + 1.8 * a, -0.6 + 0.3 * a, { 1, -0.1, 0 })
		head(b, "Left", 0.86, 2.6 + 1.8 * a, -0.6 + 0.3 * a, { 1, -0.1, 0 })
	end,
	-- pisa forte, um pé de cada vez, e roda o punho em cima da cabeça
	Angry = function(b: Body, u: number)
		local f = during(u, 0, 0.98, 0.06)
		local s = math.sin(2 * TAU * u) * f
		local r, l = math.max(0, s), math.max(0, -s)
		b.pose.Root = { 0, 0, 7 * s, -0.16 * s, -0.08, 0 }
		b.pose.Waist, b.pose.Neck = { -4 - 6 * math.abs(s), 0, -8 * s }, { 6, 0, 6 * s }
		foot(b, "Right", 0.62, 0.72 * r, -0.84, -14 * r, 16)
		foot(b, "Left", -0.62, 0.72 * l, -0.84, -14 * l, 16)
		local a = 3 * TAU * u
		arm(b, "Right", { 128 + 20 * math.cos(a) * f, 22 + 18 * math.sin(a) * f, 44 })
		touch(b, "Left", 1.02, 2.0, -0.55, { 1, 0.2, 0.7 }, { 24, 0, 20 })
	end,
	-- gargalhada de barriga: as mãos nela, o corpo para trás, tudo sacode
	Laugh = function(b: Body, u: number)
		local up = during(u, 0.02, 0.98, 0.12)
		local ha = math.sin(8 * TAU * u) * up
		b.pose.Root = { 6 * up, 0, 3 * math.sin(2 * TAU * u) * up, 0, -0.1 * up + 0.035 * ha, 0 }
		b.pose.Waist = { 12 * up + 4 * ha, 0, 0 }
		b.pose.Neck = { 18 * up - 7 * ha, 10 * math.sin(2 * TAU * u) * up, 0 }
		stand(b, { 0.68, -0.84, 0, 20 }, { 0.68, -0.84, 0, 20 })
		touch(b, "Right", 0.62, 2.12 + 0.06 * ha, -1.32, { 1, 0.1, 0.4 })
		touch(b, "Left", 0.62, 2.12 + 0.06 * ha, -1.32, { 1, 0.1, 0.4 })
	end,
	-- a samba-canção vai embora com o cachorro: ele segura com as duas mãos na frente e pula pesado
	Bitten = function(b: Body, u: number)
		local hop, n = math.abs(math.sin(TAU * u)), math.sin(TAU * u)
		b.pose.Root = { 8, 8 * n, 8 * n, 0.02, 0.2 * hop - 0.16, 0 }
		b.pose.Waist, b.pose.Neck = { 4 + 5 * hop, 0, -10 * n }, { 4, 24 * n, 0 }
		foot(b, "Left", -0.34, 0.2 * hop * b.tall, -0.86, -16 * hop, 12)
		foot(b, "Right", 0.72, 0.62 + 0.18 * hop, -1.95 + 0.2 * n, 22, 14)
		hand(b, "Right", 0.62, 1.98 + 0.08 * hop, -1.12, { 1, 0.2, 0.5 })
		hand(b, "Left", 0.62, 1.98 + 0.08 * hop, -1.12, { 1, 0.2, 0.5 })
	end,
	-- voando de costas que nem tartaruga virada: os quatro membros curtos rodando
	Thrown = function(b: Body, u: number)
		local s, c = math.sin(TAU * u), math.cos(TAU * u)
		b.pose.Root = { 62, 0, 12 * s, 0, 0, 0 }
		b.pose.Waist, b.pose.Neck = { -6 + 4 * c, 0, 6 * c }, { -20, 14 * s, 0 }
		arm(b, "Right", { 96 + 34 * s, 40 + 34 * c, 22 })
		arm(b, "Left", { 96 + 34 * c, 40 + 34 * s, 22 })
		b.pose.RightHip, b.pose.RightKnee, b.pose.RightAnkle = { 70 + 26 * c, 0, 22 + 14 * s }, { -40 + 24 * s, 0, 0 }, { 10, 0, 0 }
		b.pose.LeftHip, b.pose.LeftKnee, b.pose.LeftAnkle = { 70 - 26 * c, 0, -22 + 14 * s }, { -40 - 24 * s, 0, 0 }, { 10, 0, 0 }
	end,
	-- esparramado no sofá: morde a pizza, mastiga de boca cheia e coça a barriga
	Rest = function(b: Body, u: number)
		local bite = track(u, { { 0, 0 }, { 0.1, 0 }, { 0.24, 1 }, { 0.38, 1 }, { 0.52, 0 }, { 1, 0 } })
		local chew = math.sin(9 * TAU * u) * during(u, 0.3, 0.84, 0.06)
		local breath = math.sin(2 * TAU * u)
		b.pose.Root = { 26, 0, 0, 0, (RivalClips.Seat.Pantufa - 1.45) / b.tall, 0 }
		b.pose.Waist = { 2 + 2 * breath - 4 * bite, 0, 0 }
		b.pose.Neck = { -14 - 8 * bite + 4 * chew, 12 * (1 - bite) * during(u, 0.5, 1, 0.1), 3 * chew }
		b.pose.RightHip, b.pose.RightKnee, b.pose.RightAnkle = { 58, 0, 20 }, { -46, 0, 0 }, { 8 + 10 * breath, 0, 0 }
		b.pose.LeftHip, b.pose.LeftKnee, b.pose.LeftAnkle = { 66, 0, -24 }, { -30, 0, 0 }, { 14 - 10 * breath, 0, 0 }
		touch(b, "Right", 1.3 - 0.72 * bite, 2.35 + 0.78 * bite, -0.95 - 0.4 * bite, { 1, -0.7, 0.1 }, { 20 * bite, 0, 0 })
		local scratch = math.sin(14 * TAU * u) * during(u, 0.56, 0.92, 0.05)
		touch(b, "Left", 0.6 + 0.09 * scratch, 2.2, -1.34, { 1, 0.1, 0.4 })
	end,
	-- entala na barriga, com a tampa na cabeça: empurra uma, duas, três vezes, e sai que nem rolha
	Rise = function(b: Body, u: number)
		local q = math.clamp((u - 0.7) / 0.21, 0, 1)
		local push = track(u, { { 0.3, 0 }, { 0.38, 1 }, { 0.43, 0.1 }, { 0.51, 1.15 }, { 0.56, 0.1 }, { 0.65, 1.5 }, { 0.7, 0 } })
		local twist = math.sin(4.2 * TAU * (u - 0.3)) * during(u, 0.3, 0.7, 0.05)
		local function star(o: Body)
			o.pose.Root, o.pose.Waist, o.pose.Neck = { 0, 0, 0, 0, 0, 0 }, { 12, 0, 0 }, { 10, 0, 0 }
			limbs(o, { 34, 40, 36, 10 }, { 34, 40, 36, 10 }, { 128, 62, 20 }, { 128, 62, 20 })
		end
		if q < 0.55 then
			between(b, hang, star, smooth(q / 0.42))
		else
			between(b, star, landed(track(u, { { 0.86, 0.2 }, { 0.92, 1.1 }, { 0.96, 0.4 }, { 1, 0.1 } }), 0.6, 16), smooth((q - 0.6) / 0.38))
		end
		local deep = track(u, { { 0, -6.6 }, { 0.15, -6.6 }, { 0.26, -2.7 }, { 1, -2.7 } }) + 0.32 * push
		carry(b, if q <= 0 then deep else spring(q, -2.7, 6.2), HOLE * (1 - smooth((q - 0.2) / 0.76)), 15 * twist, 6 * twist)
		b.pose.Neck[1] += 10 * push * (1 - math.min(1, 3 * q))
		if q < 0.3 then -- as mãos empurrando o chão, dos dois lados
			local free = b.pose
			b.pose = table.clone(free)
			local out = 1.05 + 0.57 * smooth((u - 0.21) / 0.05)
			hand(b, "Right", out, 0.3, HOLE - 0.3, { 1, 0.8, 0.5 }, { -60, 0, 0 })
			hand(b, "Left", out, 0.3, HOLE - 0.3, { 1, 0.8, 0.5 }, { -60, 0, 0 })
			blend(b, free, smooth(q / 0.26))
		end
	end,
	-- bola de canhão: abraça os joelhos, entala de braços para cima, rebola e escorrega
	Dive = function(b: Body, u: number)
		local p, slip = math.clamp((u - 0.15) / 0.38, 0, 1), smooth((u - 0.76) / 0.12)
		local wriggle = math.sin(6 * TAU * (u - 0.53)) * during(u, 0.53, 0.8, 0.04)
		local function ball(o: Body)
			o.pose.Root, o.pose.Waist, o.pose.Neck = { 8, 0, 0, 0, 0, 0 }, { -18, 0, 0 }, { -10, 0, 0 }
			limbs(o, { 112, 14, 118, 0 }, { 112, 14, 118, 0 }, { 62, 10, 44 }, { 62, 10, 44 })
		end
		if p < 0.5 then
			between(b, landed(track(u, { { 0, 0 }, { 0.12, 1.1 }, { 0.2, 0.2 } }), 0.6, 16), ball, smooth(p / 0.42))
		else
			between(b, ball, hang, smooth((p - 0.56) / 0.38))
		end
		carry(b, spring(p, 0, 7.6, -2.5) - 0.18 * math.abs(wriggle) - 4.2 * slip, -HOLE * smooth(p / 0.74), 16 * wriggle, 6 * wriggle)
	end,
	Beats = {
		Rise = { { 0.03, "rattle" }, { 0.09, "rattle" }, { 0.12, "cork" }, { 0.3, "bonk" }, { 0.36, "push" }, { 0.49, "push" }, { 0.62, "push" }, { 0.7, "cork" }, { 0.915, "thud" }, { 0.98, "clang" } },
		Dive = { { 0.02, "slide" }, { 0.15, "hop" }, { 0.53, "push" }, { 0.78, "gulp" }, { 0.99, "clang" } },
	},
	Lid = {
		-- duas cabeçadas por baixo, salta, cai na cabeça dele e fica de chapéu; na saída voa de novo
		Rise = function(u: number): V
			if u < 0.12 then
				local knock = math.abs(math.sin(2 * math.pi * u / 0.12))
				return { 0, 0.34 * knock, 0, 0, 0, 7 * knock * (if u < 0.06 then 1 else -1) }
			elseif u < 0.3 then
				local w = (u - 0.12) / 0.18
				return { HAT[1] * w, HAT[2] * w + 4 * 1.6 * w * (1 - w), 0, 360 * w, 0, HAT[3] * w }
			elseif u < 0.7 then
				local push = track(u, { { 0.3, 0 }, { 0.38, 1 }, { 0.43, 0.1 }, { 0.51, 1.15 }, { 0.56, 0.1 }, { 0.65, 1.5 }, { 0.7, 0 } })
				local twist = math.sin(4.2 * TAU * (u - 0.3)) * during(u, 0.3, 0.7, 0.05)
				return { HAT[1] - 0.35 * twist, HAT[2] + 0.32 * push, 0, 0, 15 * twist, HAT[3] + 6 * twist }
			end
			return flung(math.clamp((u - 0.7) / 0.28, 0, 1), HAT[2], 4.6, 2, -1.3)
		end,
		Dive = function(u: number): V
			return slid(u, 0.02, 0.14, 0.9, 1)
		end,
	},
	-- balança para pegar embalo, uma, duas, e na terceira a barriga leva ele para a frente
	Up = { { 0, 0 }, { 0.14, 0.12 }, { 0.26, -0.06 }, { 0.42, 0.22 }, { 0.52, 0.1 }, { 0.84, 1 } },
	UpHop = 0,
}

RivalClips.Seat = { Fumaca = 1.05, Pantufa = 1.1 } :: { [string]: number } -- a que altura do chão do palco fica o assento de quem descansa sentado (studs)

---------------------------------------------------------------------
-- os clipes
---------------------------------------------------------------------

local PALM = { MaoLeve = 0.5 } -- do punho até o meio da mão (a luvona é maior)
local GAITS = { Jog = true, Sneak = true, Haul = true, Run = true }
RivalClips.Kinds = {
	Jog = true, Sneak = true, Haul = true, Run = true, Grab = true, Pry = true, Hit = true, Fall = true, Dizzy = true, Up = true, Angry = true, Laugh = true, Bitten = true, Thrown = true, Rest = true, Scare = true,
	Rise = true, Dive = true,
} :: { [string]: boolean }

-- o tempo (s; nos andares, o de uma passada), quantos quadros (nos andares, os do beats), quem ganha, a entrada e a saída (s) e se é laço
local PLAN: { [string]: { Length: number, Count: number, Priority: number, In: number, Out: number, Looped: boolean? } } = {
	Jog = { Length = 1, Count = 0, Priority = MOVE, In = 0.25, Out = 0.2, Looped = true },
	Sneak = { Length = 1, Count = 0, Priority = MOVE, In = 0.2, Out = 0.2, Looped = true },
	Haul = { Length = 1, Count = 0, Priority = MOVE, In = 0.12, Out = 0.2, Looped = true },
	Run = { Length = 1, Count = 0, Priority = MOVE, In = 0.12, Out = 0.2, Looped = true },
	Grab = { Length = 2.4, Count = 36, Priority = ACT, In = 0.15, Out = 0.2, Looped = true },
	Pry = { Length = 1.2, Count = 40, Priority = ACT, In = 0.15, Out = 0.2, Looped = true },
	Hit = { Length = 0.4, Count = 8, Priority = HURT, In = 0.04, Out = 0.14 },
	Up = { Length = 0.8, Count = 14, Priority = HURT, In = 0.08, Out = 0.2 },
	Dizzy = { Length = 1.6, Count = 14, Priority = HURT, In = 0.15, Out = 0.2, Looped = true },
	Angry = { Length = 1.6, Count = 26, Priority = ACT, In = 0.12, Out = 0.25 },
	Laugh = { Length = 2.2, Count = 34, Priority = ACT, In = 0.15, Out = 0.25 },
	Bitten = { Length = 0.8, Count = 14, Priority = ACT, In = 0.08, Out = 0.2, Looped = true },
	Thrown = { Length = 0.6, Count = 12, Priority = HURT, In = 0.06, Out = 0.12, Looped = true },
	Rest = { Length = 5, Count = 60, Priority = IDLE, In = 0.4, Out = 0.3, Looped = true },
	Scare = { Length = 0.45, Count = 15, Priority = HURT, In = 0.04, Out = 0.14 },
	Rise = { Length = 3, Count = 72, Priority = ACT, In = 0, Out = 0.2 }, -- (já começa lá embaixo)
	Dive = { Length = 1.4, Count = 42, Priority = ACT, In = 0.08, Out = 0 }, -- (acaba lá embaixo, e fica: o HoldAt)
}
local FALL, SPIN = RivalClips.FallTime, 1.6 -- a queda e uma volta da cabeça tonta (s)

function RivalClips.Name(id: string, kind: string): string
	return "Lad" .. id .. kind
end

local function bodyOf(person: any): Body
	local wide, tool = person.Scale[2], person.Tool or { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }
	return {
		tall = person.Scale[1], wide = wide, toe = 0.67 * wide, palm = PALM[person.Id] or 0.27 * person.Scale[1],
		bag = if person.Bag then person.Bag.Turn else { 0, 0, 0 }, mouth = if person.Bag and person.Bag.Floor then person.Bag.Floor else { 1.3, 1.8, -0.35 },
		tool = tool.Turn, grip = { (tool.At[1] - WRIST[1]) * wide, (tool.At[2] - WRIST[2]) * person.Scale[1] }, pose = {},
	}
end

-- o mesmo giro escrito do jeito mais perto do quadro de antes: assim nenhum braço dá a volta inteira entre dois quadros
local function near(before: V?, v: V): V
	if not before then
		return v
	end
	local function close(a: number, to: number): number
		return a + 360 * math.round((to - a) / 360)
	end
	local a = { close(v[1], before[1]), close(v[2], before[2]), close(v[3], before[3]) }
	local c = { close(v[1] + 180, before[1]), close(180 - v[2], before[2]), close(v[3] + 180, before[3]) }
	local function far(q: V): number
		return math.abs(q[1] - before[1]) + math.abs(q[2] - before[2]) + math.abs(q[3] - before[3])
	end
	local best = if far(c) < far(a) - 1e-6 then c else a
	return if v[4] then { best[1], best[2], best[3], v[4], v[5], v[6] } else best
end

type Mark = { t: number, pose: Pose }

local function pose(person: any, fn: Fn, u: number): Pose
	local b = bodyOf(person)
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

local function plain(person: any, p: any, fn: Fn, times: V?, pause: (() -> ())?): any
	local marks = {}
	local at: V = times or {}
	if not times then
		for k = 0, p.Count do
			at[k + 1] = k / p.Count
		end
	end
	local length = p.Length * (p.Loops or 1)
	for k, u in at do
		table.insert(marks, { t = length * u, pose = pose(person, fn, if p.Looped and k == #at then 0 else u) })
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
local function tumble(style: Style): Fn
	local s: Sit = style.Sit
	return function(b: Body, u: number)
		local t = u * (FALL + SPIN)
		local k = math.clamp(t / FALL, 0, 1)
		dizzy(b, s, math.max(0, t - FALL) / SPIN, smooth((t - FALL * 0.86) / 0.3))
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

-- levanta: do sentado para em pé no ritmo dele (style.Up = { { quando, quanto } })
local function rise(style: Style): Fn
	local s: Sit = style.Sit
	return function(b: Body, u: number)
		local k = track(u, style.Up)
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
		local hop = style.UpHop * math.sin(math.pi * math.clamp((u - 0.4) / 0.4, 0, 1))
		if hop > 0 then
			b.pose.Root[5] = (b.pose.Root[5] or 0) + hop
		end
	end
end

function RivalClips.Register(clips: { [string]: any }, look: any, pause: (() -> ())?)
	for _, person in look.People do
		local style = STYLES[person.Id]
		if not style then
			continue
		end
		for kind, p in PLAN do
			local fn: Fn, times: V? = nil :: any, nil
			local plan: any = p
			if GAITS[kind] then
				local g = style[kind]
				fn, times = gait(g), beats(g)
				plan = table.clone(p) :: any
				plan.Loops = g.Loops
			elseif kind == "Dizzy" then
				fn = function(b: Body, u: number)
					dizzy(b, style.Sit, u, 1)
				end
			elseif kind == "Up" then
				fn = rise(style)
			else
				fn = style[kind]
			end
			local clip = plain(person, plan, fn, times, pause)
			if kind == "Dive" then
				clip.HoldAt = clip.Length
			end
			clips[RivalClips.Name(person.Id, kind)] = clip
		end
		-- a queda e uma volta do tonto, onde ele espera
		local fall, marks = tumble(style), {}
		for k = 0, 12 do
			table.insert(marks, { t = FALL * k / 12, pose = pose(person, fall, FALL * k / 12 / (FALL + SPIN)) })
			if pause then
				pause()
			end
		end
		for k = 1, 14 do
			table.insert(marks, { t = FALL + SPIN * k / 14, pose = pose(person, fall, (FALL + SPIN * k / 14) / (FALL + SPIN)) })
			if pause then
				pause()
			end
		end
		clips[RivalClips.Name(person.Id, "Fall")] = bake({ Priority = HURT, In = 0.05, Out = 0.2 }, marks, { HoldFrom = FALL + SPIN * 2 / 14, HoldAt = FALL + SPIN })
	end
end

function RivalClips.Lid(id: string, kind: string, u: number): V
	local style = STYLES[id]
	local fn = if style then style.Lid[kind] else nil
	return if fn then fn(math.clamp(u, 0, 1)) else { 0, 0, 0, 0, 0, 0 }
end

function RivalClips.Beats(id: string, kind: string): { { any } }
	local style = STYLES[id]
	return if style and style.Beats[kind] then style.Beats[kind] else {}
end

function RivalClips.Calm(kind: string, u: number): (number, number, V)
	if kind == "Rise" then
		return -8 * (1 - smooth((u - 0.16) / 0.44)), HOLE * (1 - smooth((u - 0.58) / 0.28)), slid(u, 0, 0.14, 0.88, 0.99)
	end
	return -8 * smooth((u - 0.34) / 0.5), -HOLE * smooth(u / 0.34), slid(u, 0, 0.2, 0.86, 0.99)
end

-- quantas passadas por segundo o clipe dá para o pé acompanhar o chão
function RivalClips.Rate(person: any, kind: string, speed: number): number
	local style = STYLES[person.Id]
	local g = if style and GAITS[kind] then style[kind] else nil
	if not g then
		return 1
	end
	return math.max(0.4, math.min(speed, FAST) * g.Duty / (g.Step * person.Scale[1]))
end

return RivalClips
