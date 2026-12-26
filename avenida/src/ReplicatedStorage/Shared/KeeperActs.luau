--[[
	KeeperActs: o corpo dos cinco seguranças da casa (Config.HomeGuards.Guard) quando não estão brigando. Puro: só números (o Lune testa); quem desenha
	é o HomeKeeper (no salão) e o HomeToss (na porta, depois de jogar alguém para fora). Uma pose é { junta = { x, y, z } em graus }, nas juntas do
	BodyClips: ombro x + para a frente, z do direito + abre; cotovelo x + dobra; joelho x - dobra; cintura e pescoço x - para a frente;
	Root = { x, y, z, px, py, pz } (studs do boneco padrão).
	  • KeeperActs.Idle(kind, t) -> pose     no posto, um jeito para cada um; repete a cada KeeperActs.Loop[kind] segundos
	  • KeeperActs.Wake(kind, t) -> (pose, peso)     o susto de quando vê o ladrão: pula, abre os braços e parte para cima; peso 1 -> 0 em KeeperActs.WakeTime
	  • KeeperActs.Dust(t) -> pose           limpa uma mão na outra, dá um tchauzinho e cruza os braços (KeeperActs.DustTime segundos)
	  • KeeperActs.Beats[kind] = { { quando, o que } }     o que o HomeKeeper solta em cada volta: "Z" (o sono), "Slap" (o chinelo na mão), "Clink" (a armadura)
]]

local KeeperActs = {}

export type Pose = { [string]: { number } }

KeeperActs.Loop = { CasaZe = 4.8, CasaNeide = 2.4, CasaTonhao = 6, CasaTrovao = 1.6, CasaCavaleiro = 7.2 }
KeeperActs.WakeTime = 0.6
KeeperActs.DustTime = 1.7
KeeperActs.Beats = {
	CasaZe = { { 1.1, "Z" }, { 1.9, "Z" }, { 2.7, "Z" } },
	CasaNeide = { { 0.42, "Slap" }, { 1.02, "Slap" }, { 1.62, "Slap" } },
	CasaTonhao = {},
	CasaTrovao = {},
	CasaCavaleiro = { { 5.1, "Clink" } },
}

local TAU = math.pi * 2

local function ramp(t: number, a: number, b: number): number
	local u = math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
	return u * u * (3 - 2 * u)
end

-- sobe de a até b, fica, e desce de c até d
local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function hill(t: number, a: number, b: number, c: number, d: number): number
	return ramp(t, a, b) * (1 - ramp(t, c, d))
end

local function wave(t: number, loop: number, times: number, shift: number?): number
	return math.sin((t / loop * times + (shift or 0)) * TAU)
end

-- os giros dos braços saíram de uma conta de alcance (a mão no ponto certo, o cotovelo para fora do tronco), no tamanho de cada um
type Arm = { number } -- ombro x, y, z; cotovelo x

local function mix(a: Arm, b: Arm, u: number): Arm
	local out = {}
	for i = 1, 4 do
		out[i] = a[i] + (b[i] - a[i]) * u
	end
	return out
end

local function arms(pose: Pose, right: Arm, left: Arm): Pose
	pose.RightShoulder, pose.RightElbow = { right[1], right[2], right[3] }, { right[4], 0, 0 }
	pose.LeftShoulder, pose.LeftElbow = { left[1], left[2], left[3] }, { left[4], 0, 0 }
	return pose
end

local idles: { [string]: (number) -> Pose } = {}

-- o porteiro dorminhoco: de pé, o queixo no peito, balança; de vez em quando a cabeça cai e ele quase acorda
idles.CasaZe = function(t)
	local loop = KeeperActs.Loop.CasaZe
	local breath, sway = wave(t, loop, 2), wave(t, loop, 1)
	local nod = hill(t, 3.5, 3.66, 3.72, 4.3) -- o tranco
	return arms({
		Root = { -3 + 1.2 * breath, 0, 2.6 * sway, 0, -0.03, 0 },
		Waist = { -8 - 2 * breath - 5 * nod, 0, 1.6 * sway }, Neck = { -34 + 3 * breath + 26 * nod, 5 * sway, 9 * sway },
		RightHip = { 3, 0, 5 }, LeftHip = { 3, 0, -5 }, RightKnee = { -7, 0, 0 }, LeftKnee = { -7, 0, 0 },
	}, { 10 + 2 * breath, 0, 4, 12 }, { 8 + 2 * breath, 0, -4, 9 })
end

-- a vovó: o chinelo no alto e, de repente, na outra mão; olha para a porta de cara feia
idles.CasaNeide = function(t)
	local slap = 0
	for _, beat in KeeperActs.Beats.CasaNeide do
		slap = math.max(slap, hill(t, beat[1] - 0.1, beat[1], beat[1] + 0.06, beat[1] + 0.32))
	end
	local shake = wave(t, 2.4, 6) * hill(t, 1.8, 1.9, 2.1, 2.3) -- não, não e não
	return arms({
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -6 - 2 * slap, 0, 0 }, Neck = { -4 - 3 * slap, 14 * shake, 0 }, RightHip = { 0, 0, 6 }, LeftHip = { 0, 0, -6 },
	}, mix({ 39, 42, -1, 101 }, { 53, 38, -38, 54 }, slap), { 41 - 3 * slap, -18, 45, 34 })
end

-- o segurança de balada: mão sobre mão na frente do corpo; olha para um lado, para o outro, e estala o pescoço
idles.CasaTonhao = function(t)
	local breath = wave(t, 6, 2)
	local look = hill(t, 0.6, 1, 1.9, 2.3) - hill(t, 2.5, 2.9, 3.7, 4.1)
	local crack = hill(t, 4.6, 4.75, 5, 5.15) - hill(t, 5.15, 5.3, 5.5, 5.75)
	return arms({
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 3 + 1.4 * breath, 6 * look, 0 }, Neck = { 0, 34 * look, 20 * crack }, RightHip = { 0, 0, 9 }, LeftHip = { 0, 0, -9 },
	}, { 26 + breath, 39, -30, 45 }, { 22 + breath, -46, 27, 56 })
end

local JAB: Arm = { 132, 50, -55, 0 } -- o soco esticado

-- o lutador: guarda fechada, pulinhos de um pé para o outro, um soco no ar por volta
idles.CasaTrovao = function(t)
	local hop, side = math.abs(wave(t, 1.6, 1)), wave(t, 1.6, 1)
	local jab = hill(t, 0.9, 1.09, 1.12, 1.36)
	return arms({
		Root = { -5, 9 * side, 0, 0.1 * side, -0.16 + 0.24 * hop, 0 }, Waist = { -9, -7 * side + 10 * jab, 0 }, Neck = { 7, -3 * side - 8 * jab, 0 },
		RightHip = { 22 - 8 * hop, 0, 8 }, RightKnee = { -34 + 14 * hop, 0, 0 }, LeftHip = { 22 - 8 * hop, 0, -8 }, LeftKnee = { -34 + 14 * hop, 0, 0 },
	}, mix({ 42, 59, -25, 118 }, JAB, jab), { 54, -49, 28, 106 })
end

-- o cavaleiro: de guarda, o escudo na frente; uma vez por volta leva a mão ao peito e volta (a armadura range)
idles.CasaCavaleiro = function(t)
	local breath = wave(t, 7.2, 2)
	local salute = hill(t, 4, 4.7, 5.2, 6)
	return arms({
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 2 + breath - 3 * salute, 0, 0 }, Neck = { 2 - 10 * salute, 0, 0 }, RightHip = { 0, 0, 7 }, LeftHip = { 0, 0, -7 },
	}, mix({ -10, 17, 7, 49 }, { 25, 58, -16, 90 }, salute), { -6 + breath, -35, -5, 78 })
end

function KeeperActs.Idle(kind: string, t: number): Pose
	local idle = idles[kind] or idles.CasaTonhao
	return idle(t % (KeeperActs.Loop[kind] or KeeperActs.Loop.CasaTonhao))
end

function KeeperActs.Wake(kind: string, t: number): (Pose, number)
	local up = hill(t, 0, 0.12, 0.2, 0.36)
	local wide = hill(t, 0, 0.1, 0.3, 0.55)
	local lean = ramp(t, 0.3, 0.55)
	local start = idles[kind] or idles.CasaTonhao
	local pose: Pose = {
		Root = { 0, 0, 0, 0, 0.62 * up, 0 }, Waist = { 12 * wide - 14 * lean, 0, 0 }, Neck = { 14 * wide, 0, 0 },
		RightShoulder = { 40 * wide + 30 * lean, 0, 58 * wide + 8 }, LeftShoulder = { 40 * wide - 20 * lean, 0, -58 * wide - 8 },
		RightElbow = { 40 * wide + 60 * lean, 0, 0 }, LeftElbow = { 40 * wide + 50 * lean, 0, 0 },
		RightHip = { 16 * wide, 0, 10 * wide }, LeftHip = { 16 * wide, 0, -10 * wide }, RightKnee = { -34 * wide, 0, 0 }, LeftKnee = { -34 * wide, 0, 0 },
	}
	-- sai de onde estava: nos primeiros instantes ainda é a pose do posto
	local out, k = start(0), ramp(t, 0, 0.1)
	for joint, v in pose do
		local from = out[joint]
		for i = 1, #v do
			v[i] = (if from then from[i] or 0 else 0) * (1 - k) + v[i] * k
		end
	end
	return pose, 1 - ramp(t, 0.4, KeeperActs.WakeTime)
end

-- Derrubou alguém: fica por cima, olhando para quem caiu, até a hora de jogar para fora (os primeiros instantes são do golpe). Cada um do seu jeito:
-- o Seu Zé acorda de vez e joga a lanterna na cara, a Dona Neide bate o chinelo na mão, o Tonhão estala o pescoço
local LOOM: { [string]: { number } } = { -- { de que instante do Idle, quanto a cabeça abaixa, quanto o corpo abaixa }
	CasaZe = { 0, 16, -8 }, CasaNeide = { 0.42, -16, -10 }, CasaTonhao = { 4.3, -16, -6 }, CasaTrovao = { 0, -16, -4 }, CasaCavaleiro = { 0, -18, -6 },
}

function KeeperActs.Loom(kind: string, t: number): (Pose, number)
	local row = LOOM[kind] or LOOM.CasaTonhao
	local pose = (idles[kind] or idles.CasaTonhao)(row[1] + math.min(t, 1.3) * (if kind == "CasaTrovao" then 0.55 else 1)) -- sem o soco no ar
	pose.Neck[1] += row[2]
	pose.Waist[1] += row[3]
	if kind == "CasaZe" then
		local up = smooth(ramp(t, 0.3, 0.55))
		pose.RightShoulder = { 10 + 34 * up, 0, 4 + 8 * up }
		pose.RightElbow = { 12 + 26 * up, 0, 0 }
		pose.RightWrist = { -34 * up, 0, 0 }
	end
	return pose, smooth(ramp(t, 0.28, 0.5))
end

function KeeperActs.Dust(t: number): Pose
	local rub, bye, cross = hill(t, 0, 0.1, 0.42, 0.56), hill(t, 0.44, 0.62, 1.2, 1.4), ramp(t, 1.26, 1.56)
	local s, flap = math.sin(t * 24) * rub, math.sin(t * 21) * bye
	local down: Arm = { 4, 0, 6, 10 }
	local right = mix(mix(mix(down, { 19 + 11 * s, 57, -18, 88 }, rub), { 81, 30, 27 + 13 * flap, 94 }, bye), { 61, 27, -62, 31 }, cross)
	local left = mix(mix({ 4, 0, -6, 10 }, { 19 - 11 * s, -58, 17, 88 }, rub), { 40, 15, 58, 0 }, cross)
	return arms({
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 4 - 7 * rub, 0, 0 }, Neck = { 2 - 12 * rub + 6 * bye, 0, 5 * bye }, RightHip = { 0, 0, 8 }, LeftHip = { 0, 0, -8 },
	}, right, left)
end

return KeeperActs
