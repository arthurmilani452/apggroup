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
local function hill(t: number, a: number, b: number, c: number, d: number): number
	return ramp(t, a, b) * (1 - ramp(t, c, d))
end

local function wave(t: number, loop: number, times: number, shift: number?): number
	return math.sin((t / loop * times + (shift or 0)) * TAU)
end

local idles: { [string]: (number) -> Pose } = {}

-- o porteiro dorminhoco: de pé, o queixo no peito, balança; de vez em quando a cabeça cai e ele quase acorda
idles.CasaZe = function(t)
	local loop = KeeperActs.Loop.CasaZe
	local breath, sway = wave(t, loop, 2), wave(t, loop, 1)
	local nod = hill(t, 3.5, 3.66, 3.72, 4.3) -- o tranco
	return {
		Root = { -3 + 1.2 * breath, 0, 2.6 * sway, 0, -0.03, 0 },
		Waist = { -8 - 2 * breath - 5 * nod, 0, 1.6 * sway }, Neck = { -34 + 3 * breath + 26 * nod, 5 * sway, 9 * sway },
		RightShoulder = { 10 + 2 * breath, 0, 5 }, LeftShoulder = { 8 + 2 * breath, 0, -5 }, RightElbow = { 12, 0, 0 }, LeftElbow = { 9, 0, 0 },
		RightHip = { 3, 0, 5 }, LeftHip = { 3, 0, -5 }, RightKnee = { -7, 0, 0 }, LeftKnee = { -7, 0, 0 },
	}
end

-- a vovó: o chinelo batendo na outra mão, olhando para a porta de cara feia
idles.CasaNeide = function(t)
	local slap = 0
	for _, beat in KeeperActs.Beats.CasaNeide do
		slap = math.max(slap, hill(t, beat[1] - 0.3, beat[1] - 0.12, beat[1] - 0.1, beat[1]))
	end
	local shake = wave(t, 2.4, 2) * hill(t, 1.7, 1.85, 2.1, 2.35) -- não, não e não
	return {
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -6, 0, 0 }, Neck = { -4, 15 * shake, 0 },
		RightShoulder = { 34 + 30 * slap, 0, 14 - 6 * slap }, RightElbow = { 78 + 22 * slap, 0, 0 }, RightWrist = { -10 + 22 * slap, 0, 0 },
		LeftShoulder = { 36, 0, 14 }, LeftElbow = { 74, 0, 0 }, LeftWrist = { 8, 0, 0 },
		RightHip = { 0, 0, 6 }, LeftHip = { 0, 0, -6 },
	}
end

-- o segurança de balada: mão sobre mão na frente do corpo; olha para um lado, para o outro, e estala o pescoço
idles.CasaTonhao = function(t)
	local breath = wave(t, 6, 2)
	local look = hill(t, 0.6, 1, 1.9, 2.3) - hill(t, 2.5, 2.9, 3.7, 4.1)
	local crack = hill(t, 4.6, 4.75, 5, 5.15) - hill(t, 5.15, 5.3, 5.5, 5.75)
	return {
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 3 + 1.4 * breath, 6 * look, 0 }, Neck = { 0, 34 * look, 20 * crack },
		RightShoulder = { 32, 0, 13 }, RightElbow = { 52 + 2 * breath, 0, 0 }, LeftShoulder = { 32, 0, -13 }, LeftElbow = { 52 + 2 * breath, 0, 0 },
		RightHip = { 0, 0, 9 }, LeftHip = { 0, 0, -9 },
	}
end

-- o lutador: guarda fechada, pulinhos de um pé para o outro
idles.CasaTrovao = function(t)
	local hop = math.abs(wave(t, 1.6, 1))
	local side = wave(t, 1.6, 1)
	local jab = hill(t, 0.95, 1.09, 1.11, 1.29)
	return {
		Root = { -5, 9 * side, 0, 0.1 * side, -0.16 + 0.24 * hop, 0 }, Waist = { -9, -7 * side, 0 }, Neck = { 7, -3 * side, 0 },
		RightShoulder = { 46 + 34 * jab, 0, 10 }, RightElbow = { 104 - 78 * jab, 0, 0 }, LeftShoulder = { 58, 0, -12 }, LeftElbow = { 98, 0, 0 },
		RightHip = { 22 - 8 * hop, 0, 8 }, RightKnee = { -34 + 14 * hop, 0, 0 }, LeftHip = { 22 - 8 * hop, 0, -8 }, LeftKnee = { -34 + 14 * hop, 0, 0 },
	}
end

-- o cavaleiro: de guarda, imóvel; uma vez por volta ergue a arma, encosta no peito e volta (a armadura range)
idles.CasaCavaleiro = function(t)
	local breath = wave(t, 7.2, 2)
	local salute = hill(t, 4, 4.7, 5.2, 6)
	return {
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 2 + breath - 3 * salute, 0, 0 }, Neck = { 2 - 8 * salute, 0, 0 },
		RightShoulder = { 20 + 34 * salute, 0, 12 - 22 * salute }, RightElbow = { 34 + 62 * salute, 0, 0 },
		LeftShoulder = { 4 + 2 * breath, 0, -10 }, LeftElbow = { 10, 0, 0 }, RightHip = { 0, 0, 7 }, LeftHip = { 0, 0, -7 },
	}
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

function KeeperActs.Dust(t: number): Pose
	local rub = hill(t, 0, 0.12, 0.78, 0.92)
	local s = math.sin(t * 26) * rub
	local bye = hill(t, 0.86, 1, 1.34, 1.5)
	local flap = math.sin(t * 22) * bye
	local cross = ramp(t, 1.42, 1.65)
	return {
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 4 - 7 * rub, 0, 0 }, Neck = { 2 - 9 * rub + 6 * bye, 0, 5 * bye },
		RightShoulder = { 48 * rub + 12 * s + 118 * bye + 36 * cross, 0, 8 * (1 - rub) - 10 * rub + 30 * bye - 16 * cross },
		RightElbow = { 8 + 74 * rub + 34 * bye + 88 * cross, 0, 0 }, RightWrist = { 24 * flap, 0, 0 },
		LeftShoulder = { 48 * rub - 12 * s + 34 * cross, 0, -8 * (1 - rub) + 10 * rub + 16 * cross }, LeftElbow = { 8 + 74 * rub + 92 * cross, 0, 0 },
		RightHip = { 0, 0, 8 }, LeftHip = { 0, 0, -8 },
	}
end

return KeeperActs
