--[[
	DanceClips (ModuleScript em ReplicatedStorage > Shared)
	As danças da roda (Config.Store.Wheel), todas nossas: { ["Dance_<id>"] = clipe }, no formato do BodyClips (quem toca é o BodyAnim; o StoreFX
	põe estes lá dentro na entrada). Puro, sem require: a prévia fora do Roblox (tools/preview/poses) e os testes também leem.
	  Ventilador  puxa a cordinha, abre os braços e gira cada vez mais rápido, até ficar tonto
	  Varal       pega a roupa no balde, estica no varal e prende com o pregador, uma vez de cada lado
	  Britadeira  segura o cabo e treme inteiro; de tempos em tempos levanta e fura de novo
	  Sanfona     abre e fecha o fole no peito batendo o pé
	  Pombo       peito estufado, asas para trás, pescoço indo e voltando; no fim bica o chão e bate as asas
	  Posto       o boneco de vento: ondula para todo lado, murcha e enche de novo
	  Dono        (VIP) anda no lugar com pose de dono e joga notas para o alto
	Todas são laços: o último quadro é o primeiro. Nenhum pé entra no chão (danceclips_spec).
]]

local ACTION = 3

type Pose = { [string]: { number } }
type Key = { T: number, Ease: string?, Pose: Pose }

local Dances: { [string]: any } = {}

-- as pernas de quem abaixa o quadril `down` studs com o pé parado embaixo dele: quadril, joelho e tornozelo, em graus
local THIGH, SHIN = 0.9207, 1.0097
local function knees(down: number): (number, number, number)
	local tall = THIGH + SHIN - math.clamp(down, 0, 1.2)
	local hip = math.acos(math.clamp((THIGH * THIGH + tall * tall - SHIN * SHIN) / (2 * THIGH * tall), -1, 1))
	local foot = math.acos(math.clamp((SHIN * SHIN + tall * tall - THIGH * THIGH) / (2 * SHIN * tall), -1, 1))
	return math.deg(hip), -math.deg(hip + foot), math.deg(foot)
end

-- junta à pose as duas pernas dobradas para o quadril descer `down`; `open`: os pés afastados (graus)
local function crouch(pose: Pose, down: number, open: number?): Pose
	local hip, knee, ankle = knees(down)
	local side = open or 4
	pose.RightHip, pose.LeftHip = { hip, 0, side }, { hip, 0, -side }
	pose.RightKnee, pose.LeftKnee = { knee, 0, 0 }, { knee, 0, 0 }
	pose.RightAnkle, pose.LeftAnkle = { ankle, 0, -side }, { ankle, 0, side }
	pose.Root = pose.Root or { 0, 0, 0, 0, 0, 0 }
	return pose
end

-- quanto subir o quadril para o pé mais baixo encostar no chão (medidas do R15 padrão, tools/preview/boneco_r15.json)
local FLOOR = 3.1924
local BONES = { { -0.2, "Hip", 0.4714 }, { -0.4493, "Knee", 0.4132 }, { -0.5965, "Ankle", 0.106 } }
local function turned(m: { number }, a: { number }): { number } -- m * Angles(x, y, z), em graus, por linhas
	local cx, sx, cy, sy, cz, sz = math.cos(math.rad(a[1])), math.sin(math.rad(a[1])), math.cos(math.rad(a[2])), math.sin(math.rad(a[2])), math.cos(math.rad(a[3])), math.sin(math.rad(a[3]))
	local r = { cy * cz, -cy * sz, sy, cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy, sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy }
	local o = {}
	for i = 0, 2 do
		for j = 1, 3 do
			o[i * 3 + j] = m[i * 3 + 1] * r[j] + m[i * 3 + 2] * r[3 + j] + m[i * 3 + 3] * r[6 + j]
		end
	end
	return o
end
local function lowest(pose: Pose): number
	local low = math.huge
	local hips = turned({ 1, 0, 0, 0, 1, 0, 0, 0, 1 }, pose.Root)
	for _, side in { -1, 1 } do
		local m = hips
		local y = -1 + m[5] * 0.2002 + m[4] * side * 0.4979 -- o centro do quadril e, de lá, a junta da perna
		for _, bone in BONES do
			y += m[5] * (bone[1] :: number)
			m = turned(m, pose[(if side < 0 then "Left" else "Right") .. bone[2]])
			y -= m[5] * (bone[3] :: number)
		end
		low = math.min(low, y - (math.abs(m[4]) + math.abs(m[6])) * 0.5 - math.abs(m[5]) * 0.156)
	end
	return low
end

-- um pé levanta (lift studs), o outro segura o corpo; `side` 1 = o direito levanta
local function step(pose: Pose, lift: number, side: number, out: number?): Pose
	crouch(pose, 0.05)
	local hip, knee, ankle = knees(lift + 0.05)
	local up = if side > 0 then "Right" else "Left"
	pose[up .. "Hip"] = { hip + (out or 0), 0, side * 6 }
	pose[up .. "Knee"] = { knee, 0, 0 }
	pose[up .. "Ankle"] = { ankle, 0, -side * 6 }
	return pose
end

local function dance(id: string, length: number, keys: { Key }, close: boolean?)
	for _, key in keys do
		local root = table.clone(key.Pose.Root)
		root[5] = (root[5] or 0) - FLOOR - lowest(key.Pose) -- pé no chão em todo quadro; o que a pose pede a mais é pulo
		key.Pose.Root = root
	end
	if close ~= false then
		table.insert(keys, { T = length, Ease = "InOut", Pose = keys[1].Pose })
	end
	Dances["Dance_" .. id] = { Length = length, Looped = true, Priority = ACTION, In = 0.18, Out = 0.28, Keys = keys }
end

---------------------------------------------------------------------
-- VENTILADOR
---------------------------------------------------------------------
do
	local T = 78 -- os braços quase retos para os lados
	local keys: { Key } = {
		{ T = 0, Pose = crouch({
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 6, 0 }, Neck = { 22, -6, 0 },
			RightShoulder = { 168, 0, 8 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 0, 0, -12 }, LeftElbow = { 12, 0, 0 },
		}, 0.02) },
		{ T = 0.22, Ease = "In", Pose = crouch({
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -6, 14, 4 }, Neck = { 12, -12, 0 },
			RightShoulder = { 118, 0, 10 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { -14, 0, -20 }, LeftElbow = { 24, 0, 0 },
		}, 0.24) },
		{ T = 0.46, Ease = "Out", Pose = crouch({
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 8, 0, 0 },
			RightShoulder = { 0, 0, T }, RightElbow = { 4, 0, 0 }, LeftShoulder = { 0, 0, -T }, LeftElbow = { 4, 0, 0 },
		}, 0.04) },
	}
	-- quatro voltas: arranca devagar, passa rápido e perde a força
	local turns = { 0.12, 0.45, 1.05, 1.85, 2.65, 3.3, 3.75, 4 }
	for i, turn in turns do
		local lean = if i % 2 == 0 then 3 else -3
		table.insert(keys, { T = 0.46 + i * 0.36, Ease = "Linear", Pose = crouch({
			Root = { 0, -360 * turn, lean, 0, 0, 0 }, Waist = { 0, 0, -lean }, Neck = { 4, 0, 0 },
			RightShoulder = { 0, 0, T + lean * 3 }, RightElbow = { 4, 0, 0 }, LeftShoulder = { 0, 0, -T + lean * 3 }, LeftElbow = { 4, 0, 0 },
		}, if i % 2 == 0 then 0.02 else 0.14) })
	end
	-- tonto
	for i, sway in { 13, -11, 7 } do
		table.insert(keys, { T = 3.34 + i * 0.3, Ease = "InOut", Pose = crouch({
			Root = { 0, -1440, sway * 0.4, 0, 0, 0 }, Waist = { -4, 0, sway }, Neck = { -6, sway, sway },
			RightShoulder = { 0, 0, 46 + sway }, RightElbow = { 26, 0, 0 }, LeftShoulder = { 0, 0, -46 + sway }, LeftElbow = { 26, 0, 0 },
		}, 0.16) })
	end
	local last = table.clone(keys[1].Pose)
	last.Root = { 0, -1440, 0, 0, 0, 0 } -- quatro voltas inteiras: é o mesmo lugar do primeiro quadro
	table.insert(keys, { T = 4.6, Ease = "InOut", Pose = last })
	dance("Ventilador", 4.6, keys, false)
end

---------------------------------------------------------------------
-- VARAL
---------------------------------------------------------------------
do
	local keys: { Key } = {}
	for turn = 0, 1 do
		local s = if turn == 0 then 1 else -1 -- 1: o balde na esquerda e o pregador na mão direita
		local at = turn * 2
		local near, far = if s > 0 then "Right" else "Left", if s > 0 then "Left" else "Right"
		local function arms(pose: Pose, a: { number }, b: { number }): Pose -- a: o braço que prende; b: o que segura (ombro x, abre, cotovelo)
			pose[near .. "Shoulder"], pose[near .. "Elbow"] = { a[1], 0, s * a[2] }, { a[3], 0, 0 }
			pose[far .. "Shoulder"], pose[far .. "Elbow"] = { b[1], 0, -s * b[2] }, { b[3], 0, 0 }
			return pose
		end
		-- pega no balde
		table.insert(keys, { T = at, Ease = "InOut", Pose = crouch(arms({ Root = { -10, s * 16, 0, 0, 0, 0 }, Waist = { -52, s * 14, 0 }, Neck = { 12, 0, 0 } }, { 66, -8, 6 }, { 66, -8, 6 }), 0.42, 8) })
		table.insert(keys, { T = at + 0.16, Ease = "InOut", Pose = crouch(arms({ Root = { -10, s * 16, 0, 0, 0, 0 }, Waist = { -48, s * 14, 0 }, Neck = { 8, 0, 0 } }, { 60, -10, 24 }, { 60, -10, 24 }), 0.36, 8) })
		-- estica no varal, na ponta do pé
		table.insert(keys, { T = at + 0.52, Ease = "Out", Pose = crouch(arms({ Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 6, 0, 0 }, Neck = { 24, 0, 0 } }, { 172, 16, 4 }, { 172, 16, 4 }), 0) })
		-- prende: o braço dobra e estica, o quadril vai junto
		for i = 0, 3 do
			local hip = if i % 2 == 0 then 9 else -9
			table.insert(keys, { T = at + 0.8 + i * 0.27, Ease = "InOut", Pose = crouch(
				arms({ Root = { 0, 0, hip * 0.5, hip * 0.012, 0, 0 }, Waist = { 4, 0, -hip }, Neck = { 20, -s * 10, hip * 0.6 } }, if i % 2 == 0 then { 150, 14, 58 } else { 174, 12, 6 }, { 168, 22, 10 }),
				if i % 2 == 0 then 0.16 else 0.04
			) })
		end
	end
	dance("Varal", 4, keys)
end

---------------------------------------------------------------------
-- BRITADEIRA
---------------------------------------------------------------------
do
	local keys: { Key } = {}
	local length = 2.88
	local n = 48
	for i = 0, n do
		local u = i / n
		local shake = if i % 2 == 0 then 1 else -1
		local swing = math.sin(u * 2 * math.pi) -- vira de um lado para o outro, abrindo o buraco
		-- duas vezes por laço levanta a britadeira e desce com tudo
		local lift = math.max(0, math.sin((u * 2 % 1) * 2 * math.pi - math.pi * 1.1)) ^ 2
		if i == n then
			shake, swing, lift = 1, 0, math.max(0, math.sin(-math.pi * 1.1)) ^ 2
		end
		local calm = 1 - lift * 0.8
		table.insert(keys, { T = u * length, Ease = "Linear", Pose = crouch({
			Root = { -4 * calm, swing * 26, shake * 1.6 * calm, 0, math.max(0, shake) * 0.05 * calm, 0 },
			Waist = { -16 + 20 * lift + shake * 2.4 * calm, 0, -shake * 2 * calm },
			Neck = { 8 + 6 * lift - shake * 6 * calm, 0, shake * 3 * calm },
			RightShoulder = { 46 + 34 * lift + shake * 4 * calm, 0, -16 }, RightElbow = { 62 - 6 * lift - shake * 6 * calm, 0, 0 },
			LeftShoulder = { 46 + 34 * lift - shake * 4 * calm, 0, 16 }, LeftElbow = { 62 - 6 * lift + shake * 6 * calm, 0, 0 },
		}, 0.34 - 0.26 * lift, 13) })
	end
	dance("Britadeira", length, keys, false)
end

---------------------------------------------------------------------
-- SANFONEIRO
---------------------------------------------------------------------
do
	local keys: { Key } = {}
	local BEAT = 0.42
	for i = 0, 7 do
		local side = if i % 2 == 0 then 1 else -1
		local open = i % 4 < 2 -- abre em dois tempos, fecha em dois
		local wide = if open then (if i % 2 == 0 then 20 else 44) else (if i % 2 == 0 then 14 else -10)
		local turn = math.sin(i / 8 * 2 * math.pi) * 22
		-- o pé no alto
		table.insert(keys, { T = i * BEAT, Ease = "Out", Pose = step({
			Root = { 0, turn, side * 5, side * 0.06, 0, 0 }, Waist = { 5, -turn * 0.4, side * 8 }, Neck = { 6, side * 14, -side * 8 },
			RightShoulder = { 24, 0, wide }, RightElbow = { 82, 0, 0 }, LeftShoulder = { 24, 0, -wide }, LeftElbow = { 82, 0, 0 },
		}, 0.36, side, 12) })
		-- e no chão, com o corpo descendo junto
		table.insert(keys, { T = (i + 0.5) * BEAT, Ease = "In", Pose = crouch({
			Root = { 0, turn, side * 2, 0, 0, 0 }, Waist = { -5, -turn * 0.4, side * 3 }, Neck = { -8, side * 6, -side * 3 },
			RightShoulder = { 20, 0, wide * 0.8 + 4 }, RightElbow = { 88, 0, 0 }, LeftShoulder = { 20, 0, -wide * 0.8 - 4 }, LeftElbow = { 88, 0, 0 },
		}, 0.2) })
	end
	dance("Sanfona", 8 * BEAT, keys)
end

---------------------------------------------------------------------
-- POMBO DE PRAÇA
---------------------------------------------------------------------
do
	local keys: { Key } = {}
	local STEP = 0.34
	local STEPS = 10
	local function wings(pose: Pose, back: number, open: number, elbow: number): Pose
		pose.RightShoulder, pose.LeftShoulder = { -back, 0, open }, { -back, 0, -open }
		pose.RightElbow, pose.LeftElbow = { elbow, 0, 0 }, { elbow, 0, 0 }
		return pose
	end
	-- anda em roda, a cabeça para a frente em cada passo
	for i = 0, STEPS - 1 do
		local side = if i % 2 == 0 then 1 else -1
		local face = -360 * i / STEPS
		table.insert(keys, { T = i * STEP, Ease = "Out", Pose = step(wings({
			Root = { -8, face, side * 3, 0, 0, 0 }, Waist = { 14, 0, 0 }, Neck = { 26, 0, 0 },
		}, 34, 30, 96), 0.26, side, 16) })
		table.insert(keys, { T = (i + 0.5) * STEP, Ease = "In", Pose = crouch(wings({
			Root = { -8, face - 180 / STEPS, 0, 0, 0, 0 }, Waist = { 2, 0, 0 }, Neck = { -26, 0, 0 },
		}, 40, 34, 100), 0.12) })
	end
	-- bica o chão duas vezes, levanta e bate as asas
	local at = STEPS * STEP
	for i, peck in { -66, -44, -66 } do
		table.insert(keys, { T = at + i * 0.17, Ease = "InOut", Pose = crouch(wings({ Root = { -22, -360, 0, 0, 0, 0.1 }, Waist = { peck, 0, 0 }, Neck = { 18, 0, 0 } }, 52, 26, 80), 0.4, 6) })
	end
	for i, open in { 84, 34, 88, 38 } do
		table.insert(keys, { T = at + 0.51 + i * 0.14, Ease = "InOut", Pose = crouch(wings({ Root = { 0, -360, 0, 0, 0, 0 }, Waist = { 16, 0, 0 }, Neck = { 14, 0, 0 } }, 14, open, 44), if i % 2 == 1 then 0 else 0.18) })
	end
	local last = table.clone(keys[1].Pose)
	last.Root = { last.Root[1], -360, last.Root[3], 0, 0, 0 }
	table.insert(keys, { T = at + 1.4, Ease = "InOut", Pose = last })
	dance("Pombo", at + 1.4, keys, false)
end

---------------------------------------------------------------------
-- BONECO DE POSTO
---------------------------------------------------------------------
do
	local keys: { Key } = {}
	local WAVE = 3.2
	local n = 12
	for i = 0, n do
		local a = i / n * 2 * math.pi
		local side, front = math.sin(a * 2), math.cos(a * 3)
		table.insert(keys, { T = i / n * WAVE, Ease = "Spline", Pose = crouch({
			Root = { front * 7, side * 24, side * 9, 0, 0, 0 },
			Waist = { front * 26 - 4, side * 16, -side * 24 },
			Neck = { -front * 30, 0, side * 28 },
			RightShoulder = { 158 + front * 26, 0, 26 + side * 34 }, RightElbow = { 34 - front * 34, 0, 0 }, RightWrist = { side * 30, 0, 0 },
			LeftShoulder = { 158 - front * 26, 0, -26 + side * 34 }, LeftElbow = { 34 + front * 34, 0, 0 }, LeftWrist = { -side * 30, 0, 0 },
		}, 0.14 + 0.1 * math.abs(side), 6) })
	end
	-- acabou o vento: murcha até dobrar no meio, e enche de uma vez
	table.insert(keys, { T = WAVE + 0.42, Ease = "In", Pose = crouch({
		Root = { -26, 0, 0, 0, 0, 0.15 }, Waist = { -76, 0, 0 }, Neck = { -34, 0, 10 },
		RightShoulder = { 52, 0, 8 }, RightElbow = { 6, 0, 0 }, RightWrist = { -20, 0, 0 }, LeftShoulder = { 46, 0, -8 }, LeftElbow = { 6, 0, 0 }, LeftWrist = { -20, 0, 0 },
	}, 0.72, 10) })
	table.insert(keys, { T = WAVE + 0.62, Ease = "InOut", Pose = crouch({
		Root = { -28, 0, 0, 0, 0, 0.15 }, Waist = { -80, 0, 4 }, Neck = { -30, 0, -8 },
		RightShoulder = { 58, 0, 6 }, RightElbow = { 4, 0, 0 }, RightWrist = { -14, 0, 0 }, LeftShoulder = { 58, 0, -6 }, LeftElbow = { 4, 0, 0 }, LeftWrist = { -14, 0, 0 },
	}, 0.76, 10) })
	table.insert(keys, { T = WAVE + 0.86, Ease = "Out", Pose = crouch({
		Root = { 5, 0, 0, 0, 0, 0 }, Waist = { 20, 0, 0 }, Neck = { 24, 0, 0 },
		RightShoulder = { 186, 0, 14 }, RightElbow = { 0, 0, 0 }, RightWrist = { 20, 0, 0 }, LeftShoulder = { 186, 0, -14 }, LeftElbow = { 0, 0, 0 }, LeftWrist = { 20, 0, 0 },
	}, 0) })
	dance("Posto", WAVE + 1.12, keys)
end

---------------------------------------------------------------------
-- DONO DA RUA (VIP)
---------------------------------------------------------------------
do
	local keys: { Key } = {}
	local BEAT = 0.5
	for i = 0, 7 do
		local side = if i % 2 == 0 then 1 else -1
		local turn = if i < 4 then 16 else -16
		-- o ombro cai e o joelho dobra no tempo; a mão direita joga uma nota em cada um
		table.insert(keys, { T = i * BEAT, Ease = "InOut", Pose = step({
			Root = { 5, turn, side * 7, side * 0.08, 0, 0 }, Waist = { 8, -turn * 0.6, -side * 13 }, Neck = { 6, turn * 0.5, side * 9 },
			RightShoulder = { 58, 0, -14 }, RightElbow = { 104, 0, 0 }, RightWrist = { 26, 0, 0 },
			LeftShoulder = { 46, 0, -4 }, LeftElbow = { 78, 0, 0 }, LeftWrist = { 24, 0, 0 },
		}, 0.16, side) })
		table.insert(keys, { T = (i + 0.36) * BEAT, Ease = "Out", Pose = crouch({
			Root = { 5, turn, side * 2, 0, 0, 0 }, Waist = { 10, -turn * 0.6, -side * 4 }, Neck = { 12, turn * 0.5, side * 3 },
			RightShoulder = { 96, 0, 16 }, RightElbow = { 34, 0, 0 }, RightWrist = { -24, 0, 0 },
			LeftShoulder = { 46, 0, -4 }, LeftElbow = { 78, 0, 0 }, LeftWrist = { 24, 0, 0 },
		}, 0.12) })
	end
	dance("Dono", 8 * BEAT, keys)
end

-- o segundo que melhor mostra cada uma: a foto parada dela na roda e na loja
for id, at in { Ventilador = 1.6, Varal = 0.8, Britadeira = 0.4, Sanfona = 0.42, Pombo = 0.17, Posto = 0.9, Dono = 0.5 } do
	Dances["Dance_" .. id].Still = at
end

return Dances
