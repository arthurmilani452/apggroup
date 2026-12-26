--[[
	RareActs: a arma rara aparece. A pessoa entregou o malote; ele cai na frente dela, treme, alguma coisa forceja lá dentro, a boca abre, sai luz da cor da raridade, a arma sobe girando,
	faz a graça dela e voa para a mão de quem ganhou, que pula para pegar e a ergue. Quanto mais rara, mais tem: mais trancos no malote, mais luz, mais tempo de graça.
	Puro: só CFrame, Vector3 e Color3 (o Lune testa com o @lune/roblox). Quem desenha é a cena (no jeito do GiftScene).
	O quadro é o do GiftActs: a origem no chão, onde está o malote; a pessoa em (0, 0, -6), olhando para +Z.
	n = a arma, na ordem das figurinhas (rara_1 a rara_8; RareActs.Ids[n] é o modelo). side = de que lado da pessoa fica a câmera, 1 (X para cima, o de sempre) ou -1: a cena escolhe o que estiver livre.
	  • RareActs.At(n, t, side?) -> Row
	      Bag = { At, Stretch, Open }   At = o meio da BASE dele, no chão; Stretch = Vector3, a partir da base; Open = a boca (0 a 1). Murcha quando a arma sai, e some antes do fim (nil)
	      Arm = { At, Scale, Glow, Frames, Held, Grip }   (nil = ainda está dentro do malote) At = onde fica a pega (a origem do modelo), que cresce em volta dela; Glow = o brilho em volta (0 a 1)
	        Frames = { [rótulo] = CFrame no quadro do modelo (antes do Scale), ou false para sumir }: o cuco e a mola, as asas da arara, a borracha, a bolsinha e a pedra do estilingue. Rótulo que não está aqui não se mexe
	        Held = já está na mão. A mão de verdade não é a do boneco padrão: daí em diante At vira CFrame.new(palma) * (o giro do quadro) * Grip. O Grip vem em todas as linhas
	      Person = o nome da pose do corpo dela agora, ou nil (parada). GiftStart e GiftBack são do GiftClips; RareCatch é daqui: BodyClips.Add(RareActs.Clips)
	  • RareActs.Bits(n, t, low?, side?) -> { { Kind, Shape, At, Size, Color, Alpha, Neon } }   os pedacinhos, no jeito do GiftActs (Neon = brilha sozinho); low = gráficos leves: a metade
	  • RareActs.Rays(n, t, low?, side?) -> { { de, até, largura, largura no fim, cor, transparência, no fim } }   os feixes de luz (o Drawer.Shaft do MalaModel)
	  • RareActs.Cam(n, t, side?) -> (olho, alvo, lente)
	  • RareActs.Beats(n) -> as horas: Thud (o malote bate no chão), Shake (o som RareShake), Jolt1 a Jolt3 (os trancos dele), Open (RareOpen), Rise, Act (o som RareAct da arma),
	      Hit1, Hit2, Hit3 (as batidas de dentro da graça: o som tem as mesmas), Fly, Catch
	  • RareActs.Dust(n, side?) -> { { T, At, Puff } }   a poeira e o brilho, em ordem: a hora, o lugar e qual das RareActs.Puffs (no jeito do FX.Puff)
	  • RareActs.Length(n) -> quando a cena acaba · RareActs.Rarity = a cor de cada raridade · RareActs.Kind[n] = a raridade · RareActs.Person = onde ela está
]]

local BodyClips = require(script.Parent.BodyClips)

local RareActs = {}

export type Frames = { [string]: any }
export type Row = {
	Bag: { At: CFrame, Stretch: Vector3, Open: number }?,
	Arm: { At: CFrame, Scale: number, Glow: number, Frames: Frames, Held: boolean, Grip: CFrame }?,
	Person: string?,
}

RareActs.Ids = { "RaraPastel", "RaraPicole", "RaraBrasa", "RaraCabra", "RaraGalaxia", "RaraCuco", "RaraArara", "RaraPorco" }
RareActs.Kind = { "Raro", "Raro", "Epico", "Lendario", "Epico", "Epico", "Lendario", "Lendario" }
RareActs.Rarity = { Raro = Color3.fromRGB(70, 140, 255), Epico = Color3.fromRGB(175, 90, 255), Lendario = Color3.fromRGB(255, 200, 50) }
RareActs.Person = Vector3.new(0, 0, -6)

local THUD = 0.16 -- o malote bate no chão
local SHAKE = 0.9 -- quanto dura o som dele tremendo: acaba na hora em que abre
local JOLTS = { 0.05, 0.36, 0.62 } -- os três trancos, contados do começo desse som
-- as horas de cada raridade; Extra = os trancos de antes, fracos; Turns = as voltas subindo; Rays, Pop, Spark = quantos feixes, pedacinhos na abertura e faíscas na mão
local KIND: { [string]: any } = {
	Raro = { Open = 1.05, Rise = 1.1, Act = 1.5, Fly = 2.7, Catch = 3.1, Length = 3.6, Extra = {}, Turns = 0.75, Rays = 8, Pop = 10, Spark = 8, Light = 0x7FB4FF },
	Epico = { Open = 1.3, Rise = 1.35, Act = 1.8, Fly = 3.4, Catch = 3.85, Length = 4.4, Extra = { 0.27 }, Turns = 1, Rays = 12, Pop = 16, Spark = 12, Light = 0xC88BFF },
	Lendario = { Open = 1.65, Rise = 1.7, Act = 2.3, Fly = 4.25, Catch = 4.75, Length = 5.4, Extra = { 0.3, 0.55 }, Turns = 1.5, Rays = 14, Pop = 22, Spark = 16, Light = 0xFFDC78 },
}
-- as batidas de dentro da graça, em segundos depois do Act
local HITS = {
	{ 0.2, 0.5, 0.92 }, -- o pastel cai no óleo três vezes
	{ 0.2, 0.66, 0.92 }, -- o picolé finca; dois pingos caem
	{ 0.26, 0.72, 1.0 }, -- duas pisadas; as pegadas pegam fogo
	{ 0.14, 1.0, 1.42 }, -- bufa; a cabeçada; sacode
	{ 0.25, 0.9, 1.25 }, -- puxa; solta; estoura lá longe
	{ 0.36, 0.95, 1.13 }, -- cu-co, e outro
	{ 0.42, 0.7, 1.0 }, -- duas batidas de asa; o grito
	{ 0.45, 0.8, 1.25 }, -- duas tossidas; a bolada
}
-- o meio de cada modelo (em volta dele ela gira) e onde a mão pega: o mesmo lugar da arma de base (o Slip do WeaponKits: o chinelo mais atrás, o pé de cabra mais em cima)
local MIDDLE = {
	Vector3.new(0.235, -0.189, -0.133), Vector3.new(-0.032, 1.192, -0.086), Vector3.new(0.005, 0.339, -0.137), Vector3.new(-0.002, 1.342, -0.298),
	Vector3.new(0.016, 0.678, 0), Vector3.new(0, 1.401, -0.414), Vector3.new(0, 0.523, -0.353), Vector3.new(0, 1.419, 0.103),
}
local BIG = { 1.35, 1, 1.35, 1, 1.7, 1, 1.2, 1 } -- as pequenas crescem para a câmera na hora da graça, e no caminho da mão voltam ao tamanho delas
local HANDLE = { [1] = Vector3.new(0, 0, 0.55), [3] = Vector3.new(0, 0, 0.55), [4] = Vector3.new(0, 0.3, 0) }

local rad = math.rad

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function ease(u: number): number -- sai rápido e chega devagar
	return 1 - (1 - u) ^ 3
end

local function bump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

local function hop(t: number, a: number, b: number, high: number): number -- um pulo: sobe e cai
	local u = ramp(t, a, b)
	return 4 * high * u * (1 - u)
end

-- 0 antes da hora; depois chega em 1 passando do ponto e balançando
local function spring(t: number, at: number, speed: number, brake: number): number
	local s = t - at
	return if s <= 0 then 0 else 1 - math.exp(-brake * s) * math.cos(speed * s)
end

-- 1 na hora, e vai morrendo
local function kick(t: number, at: number, brake: number): number
	return if t < at then 0 else math.exp(-brake * (t - at))
end

-- um número entre 0 e 1 que parece sorteado, sempre o mesmo para o mesmo n
local function dice(n: number): number
	local v = math.sin(n * 127.1 + 11.7) * 43758.5453
	return v - math.floor(v)
end

local function X(a: number): CFrame
	return CFrame.Angles(rad(a), 0, 0)
end

local function Y(a: number): CFrame
	return CFrame.Angles(0, rad(a), 0)
end

local function Z(a: number): CFrame
	return CFrame.Angles(0, 0, rad(a))
end

-- gira em volta de um ponto do modelo
local function about(point: Vector3, turn: CFrame): CFrame
	return CFrame.new(point) * turn * CFrame.new(-point)
end

-- o espelho do outro lado (X vira -X)
local function flip(cf: CFrame): CFrame
	local x, y, z, a, b, c, d, e, f, g, h, i = cf:GetComponents()
	return CFrame.new(-x, y, z, a, -b, -c, -d, e, f, -g, h, i)
end

local function flipped(p: Vector3): Vector3
	return Vector3.new(-p.X, p.Y, p.Z)
end

---------------------------------------------------------------------
-- A pessoa: olha, leva o susto, dá um passo para trás, pula, pega no ar e ergue
---------------------------------------------------------------------

local GRAB = 0.2 -- quanto a pose de pegar já andou quando a arma chega na mão
RareActs.Clips = {
	-- agacha, pula com a mão no alto, pega, cai de joelho dobrado e fica de herói: a arma erguida, a outra mão na cintura
	RareCatch = {
		Length = 1.3, Priority = 3, In = 0.08, Out = 0.25, HoldAt = 1.3,
		Keys = {
			{ T = 0, Pose = {
				Root = { -8, 0, 0, 0, -0.42, 0 }, Waist = { -14, 10, 0 }, Neck = { 28, -6, 0 },
				RightShoulder = { -26, 0, 16 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { -30, 0, -14 }, LeftElbow = { 70, 0, 0 },
				RightHip = { 54, 0, 5 }, RightKnee = { -84, 0, 0 }, RightAnkle = { 38, 0, 0 }, LeftHip = { 54, 0, -5 }, LeftKnee = { -84, 0, 0 }, LeftAnkle = { 38, 0, 0 },
			} },
			{ T = 0.2, Ease = "Out", Pose = {
				Root = { 4, -10, 0, 0, 1.05, 0 }, Waist = { 8, -10, 0 }, Neck = { 22, 10, 0 },
				RightShoulder = { 156, 0, 16 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { -20, 0, -46 }, LeftElbow = { 46, 0, 0 },
				RightHip = { -12, 0, 4 }, RightKnee = { -26, 0, 0 }, RightAnkle = { -32, 0, 0 }, LeftHip = { 62, 0, -6 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { -20, 0, 0 },
			} },
			{ T = 0.44, Ease = "In", Pose = {
				Root = { -6, -4, 0, 0, -0.4, 0 }, Waist = { -10, 0, 0 }, Neck = { 16, 2, 0 },
				RightShoulder = { 122, 0, 24 }, RightElbow = { 52, 0, 0 }, LeftShoulder = { 14, 0, -34 }, LeftElbow = { 92, 0, 0 },
				RightHip = { 52, 0, 9 }, RightKnee = { -80, 0, 0 }, RightAnkle = { 36, 0, 0 }, LeftHip = { 52, 0, -9 }, LeftKnee = { -80, 0, 0 }, LeftAnkle = { 36, 0, 0 },
			} },
			{ T = 0.66, Ease = "Out", Pose = {
				Root = { 2, -8, 0, 0, 0, 0 }, Waist = { 6, -6, 0 }, Neck = { 8, 14, -4 },
				RightShoulder = { 138, 0, 34 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { -16, 0, -46 }, LeftElbow = { 98, 0, 0 },
				RightHip = { 0, 0, 9 }, RightKnee = { -4, 0, 0 }, RightAnkle = { 0, 0, -7 }, LeftHip = { 0, 0, -9 }, LeftKnee = { -4, 0, 0 }, LeftAnkle = { 0, 0, 7 },
			} },
			{ T = 1.3, Ease = "InOut", Pose = {
				Root = { 2, -8, 0, 0, 0, 0 }, Waist = { 8, -6, 0 }, Neck = { 6, 14, -6 },
				RightShoulder = { 142, 0, 34 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { -16, 0, -46 }, LeftElbow = { 98, 0, 0 },
				RightHip = { 0, 0, 9 }, RightKnee = { -4, 0, 0 }, RightAnkle = { 0, 0, -7 }, LeftHip = { 0, 0, -9 }, LeftKnee = { -4, 0, 0 }, LeftAnkle = { 0, 0, 7 },
			} },
		},
	},
}
-- do meio do corpo até a mão direita no boneco padrão: a junta, onde ela prende na peça de cima (X, Y) e na de baixo
local HIP = 3.1
local CHAIN = {
	{ "Root", 0, -1, 0, -0.2002 }, { "Waist", 0, 0.2003, 0, -0.849 }, { "RightShoulder", 0.9716, 0.5975, -0.5005, 0.4189 }, { "RightElbow", 0, -0.355, 0, 0.2747 }, { "RightWrist", 0, -0.5322, 0, 0.1316 },
} :: { { any } }

local function palm(t: number): Vector3 -- a palma dela, t segundos depois do começo da RareCatch
	local joints = BodyClips.Sample(RareActs.Clips.RareCatch :: any, math.clamp(t, 0, 1.3))
	local at = CFrame.new(RareActs.Person + Vector3.new(0, HIP, 0)) * Y(180)
	for _, j in CHAIN do
		at *= CFrame.new(j[2], j[3], 0)
		local v = joints[j[1]]
		if v then
			at *= CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
		end
		at *= CFrame.new(-j[4], -j[5], 0)
	end
	return at * Vector3.new(0, -0.15, 0)
end

-- como cada uma fica erguida, de cara para a câmera do fim (que está na frente dela, do lado `side`): a pega na palma e o giro no quadro da cena
local function gripOf(n: number, side: number): CFrame
	local lens = Vector3.new(0.56 * side, 0, 0.83).Unit
	local lean, turn = CFrame.fromAxisAngle(lens, rad(15)), nil -- tomba para fora, longe da cabeça dela
	if n == 1 or n == 3 then -- de pé na mão, com o alto do pastel e do chinelo virado para a câmera
		local up = Vector3.new(0, 1, 0)
		turn = CFrame.fromMatrix(Vector3.zero, up:Cross(lens), lens, -up)
	elseif n == 7 then -- pousada no punho, de três quartos, olhando para fora
		turn, lean = CFrame.lookAt(Vector3.zero, Vector3.new(0.56 * side - 0.95, 0, 0.83)), Z(4)
	else
		turn = CFrame.lookAt(Vector3.zero, lens) * Y(12)
	end
	return lean * turn * CFrame.new(-(HANDLE[n] or Vector3.zero))
end

local GRIPS: { [number]: { CFrame } } = { [1] = {}, [-1] = {} }
for n = 1, #RareActs.Ids do
	GRIPS[1][n], GRIPS[-1][n] = gripOf(n, 1), gripOf(n, -1)
end

-- as poses dela: { nome, começo, quanto dura }
local function personAt(n: number, k: any, t: number): string?
	local act, hits = k.Act, HITS[n]
	if t >= k.Catch - GRAB then
		return "RareCatch"
	elseif t >= k.Open and t < k.Open + 1.35 then
		return "GiftBack" -- a boca abre: um passo para trás
	end
	-- os sustos: no primeiro tranco de verdade e, se já voltou do passo para trás, na batida mais forte da graça
	local first, late = k.Open - SHAKE + JOLTS[1], act + (if n == 4 or n == 7 then 1.0 elseif n == 8 then 1.25 else hits[3])
	for _, at in { first, if late > k.Open + 1.4 then late else -9 } do
		if t >= at and t < at + 0.55 then
			return "GiftStart"
		end
	end
	return nil
end

---------------------------------------------------------------------
-- O malote
---------------------------------------------------------------------

local MOUTH = 1.55 -- a altura da boca dele

local function bagAt(k: any, t: number): any
	if t >= k.Catch - 0.05 then
		return nil
	end
	local fall = 1 - ramp(t, 0, THUD) ^ 2
	local high, roll, pitch, squash, side = 1.1 * fall, 5 * fall, 0, 0.26 * bump(t, THUD - 0.03, THUD + 0.17) - 0.08 * bump(t, THUD + 0.15, THUD + 0.3), 0
	local function jolt(at: number, size: number, way: number)
		local s = t - at
		if s > 0 and s < 0.34 then
			-- incha para um lado, dá um pulinho torto e assenta
			high += 0.55 * size * bump(s, 0.02, 0.24)
			roll += 17 * size * way * math.sin(s * 19) * math.exp(-6 * s)
			pitch += 9 * size * math.cos(way * 2 + at * 9) * math.sin(s * 21) * math.exp(-6 * s)
			squash -= 0.26 * size * bump(s, 0, 0.12) - 0.2 * size * bump(s, 0.2, 0.34)
			side += 0.3 * size * way * bump(s, 0, 0.16)
		end
	end
	for i, at in k.Extra do
		jolt(at, 0.3 + 0.1 * i, if i % 2 == 0 then 1 else -1)
	end
	for i, at in JOLTS do
		jolt(k.Open - SHAKE + at, 0.45 + 0.27 * i, if i % 2 == 0 then -1 else 1)
	end
	-- toma fôlego, estoura para cima, e fica tremelicando enquanto a luz sai; a arma sai e ele murcha
	squash += 0.26 * bump(t, k.Open - 0.17, k.Open + 0.02) - 0.42 * bump(t, k.Open, k.Open + 0.22) + 0.12 * bump(t, k.Open + 0.2, k.Open + 0.4)
	squash += 0.03 * math.sin(t * 60) * bump(t, k.Open + 0.05, k.Act)
	local flat = math.min(1, spring(t, k.Act + 0.02, 11, 7)) * smooth(ramp(t, k.Act, k.Act + 0.12))
	local gone = 1 - ramp(t, k.Catch - 0.34, k.Catch - 0.06) ^ 2
	local tall = (1 - squash) * (1 - 0.62 * flat)
	local wide = (1 + 0.55 * squash) * (1 + 0.24 * flat)
	local turn = CFrame.Angles(rad(pitch), 0, rad(roll))
	local low = 0.62 * (math.abs(math.sin(rad(roll))) + math.abs(math.sin(rad(pitch)))) -- torto, o canto de baixo não entra no chão
	return {
		At = CFrame.new(0.14 * side, high + low, 0) * turn * Y(-36), -- o cifrão virado para a câmera
		Stretch = Vector3.new(wide * (1 + math.abs(side)), math.max(0.05, tall), wide) * math.max(0.03, gone),
		Open = ease(ramp(t, k.Open - 0.02, k.Open + 0.16)),
	}
end

---------------------------------------------------------------------
-- A graça de cada uma: At, tamanho e as peças que se mexem, s segundos depois do Act
---------------------------------------------------------------------

local FLOOR = Vector3.new(0, 0, -2.6) -- onde caem as que descem: entre a pessoa e o malote
local HOVER = Vector3.new(0, 3.15, -0.9)
-- a câmera da graça: o olho, o alvo e a lente. Quem está em HOVER olha para ela girando LENS graus
local VIEW = {
	{ Vector3.new(4.3, 3.9, -5.7), Vector3.new(0, 1.5, -2.4), 54 }, { Vector3.new(4.6, 2.6, -5.9), Vector3.new(0, 1.8, -2.3), 54 },
	{ Vector3.new(4.9, 3.9, -5.4), Vector3.new(0, 1.2, -2.3), 52 }, { Vector3.new(4.4, 3.5, -5), Vector3.new(0, 3.35, -0.9), 54 },
	{ Vector3.new(4.9, 2.7, -5.1), Vector3.new(-0.35, 3.75, -0.2), 58 }, { Vector3.new(4.9, 3.2, -5.4), Vector3.new(0, 3.5, -0.9), 56 },
	{ Vector3.new(6.2, 3.3, -4.4), Vector3.new(0, 3.3, -1.7), 56 }, { Vector3.new(5, 3.4, -5.6), Vector3.new(0, 2.7, -0.9), 58 },
} :: { { any } }

local function facing(from: Vector3, to: Vector3, off: number): CFrame -- a frente (-Z) para lá, no plano do chão, mais `off` graus
	return CFrame.lookAt(Vector3.zero, Vector3.new(to.X - from.X, 0, to.Z - from.Z)) * Y(off)
end

local function round(n: number, middle: Vector3, turn: CFrame, size: number?): CFrame -- o At que põe o meio da arma ali
	return CFrame.new(middle) * turn * CFrame.new(-MIDDLE[n] * (size or BIG[n]))
end

local SKY = Vector3.new(-0.14, 0.5, 0.86).Unit -- para onde o estilingue atira
local STEPS = { CFrame.new(0.62, 0.23, -1.75) * Y(-9), CFrame.new(-0.6, 0.23, -3.2) * Y(9) } -- as duas pegadas do chinelo
local HOT = facing(HOVER, VIEW[4][1], 0) -- a cabra encara a câmera
local TO_LENS = HOT.LookVector
local STILL: Frames = {}

local START = { -- a pose de cada uma quando acaba de subir
	round(1, HOVER, facing(HOVER, VIEW[1][1], 0) * X(-40)), round(2, HOVER, facing(HOVER, VIEW[2][1], 12)), round(3, HOVER, facing(HOVER, VIEW[3][1], 18) * X(56)), round(4, HOVER, HOT * Y(16)),
	round(5, HOVER, CFrame.lookAt(Vector3.zero, SKY)), round(6, HOVER, facing(HOVER, VIEW[6][1], 14)), round(7, HOVER, facing(HOVER, VIEW[7][1], 27)), round(8, HOVER, facing(HOVER, VIEW[8][1], 16)),
}

local function pull(s: number): number -- quanto a borracha está puxada: treme no fim, solta e vibra
	if s < 0.9 then
		return 1.25 * smooth(ramp(s, 0.25, 0.78)) + 0.05 * math.sin(s * 80) * ramp(s, 0.5, 0.8)
	end
	return 1.25 * math.exp(-16 * (s - 0.9)) * math.cos(46 * (s - 0.9))
end

local function out(s: number): number -- o quanto o cuco está para fora: canta duas vezes e fica
	return math.min(1.22, spring(s, 0.36, 21, 7)) * (1 - smooth(ramp(s, 0.68, 0.78))) + math.min(1.22, spring(s, 0.95, 21, 7))
end

local function wings(s: number): number -- as asas da arara: abrem, batem duas vezes, tremem no grito e fecham
	local open = smooth(ramp(s, 0.05, 0.36)) * (1 - smooth(ramp(s, 1.62, 1.9)))
	local beat = 0.62 * bump(s, 0.36, 0.52) + 0.62 * bump(s, 0.64, 0.8)
	return open * (1 - beat + 0.12 * bump(s, 0.94, 1.6) + 0.05 * math.sin(s * 70) * bump(s, 1, 1.55))
end

local HOME = Vector3.new(0, 0, 0.75) -- o cuco inteiro dentro da casinha
local WING = Vector3.new(0.34, 1.02, -0.68)

local ACTS: { (number) -> (CFrame, number, Frames) } = {
	-- o pastel na fritura: cai no óleo, pula, pula alto virando, e fica chiando
	function(s)
		local lie = facing(FLOOR, VIEW[1][1], -90)
		local u = ramp(s, 0, 0.2)
		local in_ = 1 - math.min(1, hop(s, 0.2, 0.5, 9) + hop(s, 0.5, 0.92, 9))
		local at = Vector3.new(0.03 * math.sin(s * 83) * in_, (HOVER.Y + (0.92 - HOVER.Y) * u * u) + hop(s, 0.2, 0.5, 0.8) + hop(s, 0.5, 0.92, 1.6), HOVER.Z + (FLOOR.Z - HOVER.Z) * smooth(u))
		local flat = (START[1].Rotation):Lerp(lie, smooth(u))
		local roll = -360 * smooth(ramp(s, 0.54, 0.88)) + 20 * bump(s, 0.2, 0.5) + 5 * math.sin(s * 31) * in_ * ramp(s, 0.2, 0.25)
		return round(1, at, flat * Z(roll)), BIG[1], STILL
	end,
	-- o picolé finca o palito no chão e congela em volta: treme de frio
	function(s)
		local foot = Vector3.new(FLOOR.X, 0.1, FLOOR.Z)
		local sway = 10 * math.exp(-6 * math.max(0, s - 0.2)) * math.sin(27 * math.max(0, s - 0.2))
		local cold = 2.4 * math.sin(s * 88) * ramp(s, 0.4, 0.55) * (1 - ramp(s, 1.02, 1.12))
		local stuck = CFrame.new(foot) * facing(FLOOR, VIEW[2][1], 10 + 0.8 * cold) * Z(sway + cold) * X(-3) * CFrame.new(0, 0.8, 0)
		local free = CFrame.new(0, 0.3 * ease(ramp(s, 1.06, 1.2)), 0) -- solta do gelo
		return free * START[2]:Lerp(stuck, ramp(s, 0, 0.2) ^ 2), 1, STILL
	end,
	-- o chinelo em brasa pisa duas vezes, na direção dela, e fica em pé, de bico para cima, mostrando a sola em brasa
	function(s)
		if s < 0.42 then
			local u = ramp(s, 0, 0.26)
			return CFrame.new(0, 0.3 * bump(u, 0, 0.6), 0) * START[3]:Lerp(STEPS[1], u ^ 2.4) * Y(5 * math.sin(ramp(s, 0.28, 0.4) * 2 * math.pi)), BIG[3], STILL
		elseif s < 0.9 then
			local u = ramp(s, 0.42, 0.72)
			return CFrame.new(0, hop(s, 0.42, 0.72, 1.7), 0) * STEPS[1]:Lerp(STEPS[2], smooth(u)) * X(34 * bump(u, 0, 0.9)) * Y(5 * math.sin(ramp(s, 0.74, 0.86) * 2 * math.pi)), BIG[3], STILL
		end
		local u = ease(ramp(s, 0.9, 1.3))
		local show = round(3, Vector3.new(0, 2.75, -2.2), facing(HOVER, VIEW[3][1], 16 + 7 * math.sin(s * 5)) * X(66))
		local spin = Y(360 * (1 - ramp(s, 0.9, 1.45)) ^ 2)
		local at = STEPS[2]:Lerp(show, u)
		return CFrame.new(at.Position) * spin * at.Rotation, BIG[3], STILL
	end,
	-- a cabra encara, bufa, recua, vem de cabeça e para na cara da câmera; aí sacode a cabeça, metida
	function(s)
		local back = smooth(ramp(s, 0.3, 0.68)) * (1 - ramp(s, 0.84, 0.86))
		local rush = ramp(s, 0.84, 1) ^ 2 * (1 - ease(ramp(s, 1, 1.34)))
		local off = -0.95 * back + 1.35 * rush - 0.35 * bump(s, 1.12, 1.6)
		if s > 0.84 and s < 1 then
			off -= 0.95 * (1 - ramp(s, 0.84, 1) ^ 2)
		end
		local lean = 20 * back - 56 * rush + 9 * bump(s, 0.08, 0.26) + 10 * bump(s, 1.14, 1.5)
		if s > 0.84 and s < 1 then
			lean += 20 * (1 - ramp(s, 0.84, 1) ^ 2)
		end
		local shake = 15 * math.sin((s - 1.36) * 19) * bump(s, 1.36, 1.86) + 3 * math.sin(s * 60) * ramp(s, 0.6, 0.8) * (1 - ramp(s, 0.84, 0.86))
		local at = START[4].Position + TO_LENS * off + Vector3.new(0, 0.5 * rush, 0)
		return CFrame.new(at) * HOT * Y(16 * (1 - smooth(ramp(s, 0, 0.25))) + shake) * X(lean) * Z(-7 * bump(s, 0.02, 0.3)), 1, STILL
	end,
	-- o estilingue puxa o planetinha, solta, e ele estoura lá em cima; outro cai na bolsinha
	function(s)
		local p = pull(s)
		local gone = s >= 0.9 and s < 1.36
		local fall = 1.2 * (1 - ramp(s, 1.36, 1.54) ^ 2) * (if s >= 1.36 then 1 else 0) + 0.16 * bump(s, 1.54, 1.62)
		local back = CFrame.new(0, 0, p)
		local at = START[5] * CFrame.new(0, 0, 0.22 * p * (if s < 0.9 then 1 else -0.6)) * about(Vector3.new(0, -0.3, 0), X(-6 * p))
		return at, BIG[5], { Band = false, Pouch = back, Stone = if gone then false else back * CFrame.new(0, fall, 0) }
	end,
	-- o taco-cuco: tique-taque, a portinha dá um tranco e o cuco pula para fora cantando
	function(s)
		local tick = 7 * math.sin(2 * math.pi * 3.4 * s) * (1 - ramp(s, 0.24, 0.34)) * ramp(s, 0, 0.06)
		local push = kick(s, 0.36, 9) + kick(s, 0.95, 9)
		local o = out(s)
		local bird = CFrame.new(HOME * (1 - o))
		local nod = about(Vector3.new(0, 2.96, -0.3), X(10 * bump(s, 0.4, 0.52) + 10 * bump(s, 0.54, 0.66) + 10 * bump(s, 0.99, 1.11) + 10 * bump(s, 1.13, 1.27))) -- cu, co
		return START[6] * Z(tick + 3 * math.sin(s * 70) * bump(s, 0.2, 0.36)) * X(8 * push) * CFrame.new(0, 0, 0.2 * push), 1, { Cuco = bird * nod, Mola = bird }
	end,
	-- a arara abre as asas, sobe em duas batidas e grita na cara dela
	function(s)
		local w = wings(s)
		local up = 0.5 * smooth(ramp(s, 0.38, 0.56)) + 0.5 * smooth(ramp(s, 0.66, 0.84)) - 1.0 * smooth(ramp(s, 1.6, 1.95))
		local lean = 16 * smooth(ramp(s, 0.1, 0.8)) * (1 - ramp(s, 0.94, 1.02)) - 13 * smooth(ramp(s, 0.94, 1.03)) * (1 - smooth(ramp(s, 1.5, 1.7)))
		local cry = bump(s, 0.98, 1.58)
		local at = CFrame.new(0, 0.62 * up, -0.35 * smooth(ramp(s, 0.94, 1.03)) * (1 - smooth(ramp(s, 1.5, 1.8)))) * START[7]
		local turn = -24 * smooth(ramp(s, 0.05, 0.34)) + 37 * smooth(ramp(s, 0.84, 0.97)) - 13 * smooth(ramp(s, 1.55, 1.85)) -- abre as asas de frente para a câmera; na hora do grito vira para ela
		return at * about(MIDDLE[7] * BIG[7], Y(turn) * X(lean + 1.6 * cry * math.sin(s * 90)) * Z(1.2 * cry * math.sin(s * 77))), BIG[7], {
			AsaD = about(WING, Y(60 * w) * Z(112 * w)), AsaE = about(flipped(WING), Y(-60 * w) * Z(-112 * w)),
		}
	end,
	-- o porquinho sacode, tosse duas vezes e solta a bolada
	function(s)
		local rattle = ramp(s, 0, 0.12) * (1 - ramp(s, 0.36, 0.44)) + 0.7 * bump(s, 0.92, 1.24)
		local cough = kick(s, 0.45, 10) + kick(s, 0.8, 10)
		local big = kick(s, 1.25, 4)
		local fill = smooth(ramp(s, 0.95, 1.22)) * (1 - ramp(s, 1.25, 1.3))
		local size = 1 + 0.09 * cough + 0.12 * fill + 0.1 * big * math.cos((s - 1.25) * 24)
		local lean = 9 * bump(s, 0.34, 0.45) - 12 * cough * math.cos((s - 0.45) * 9) + 10 * fill - 12 * big
		local at = CFrame.new(0, 0.16 * big + 0.05 * math.sin(s * 5), 0) * START[8]
		return at * about(MIDDLE[8], X(lean) * Z(6.5 * rattle * math.sin(s * 47))) * CFrame.new(MIDDLE[8] * (1 - size)), size, STILL
	end,
}
local AT_END: { CFrame } = {}
for n, act in ACTS do
	AT_END[n] = (act(KIND[RareActs.Kind[n]].Fly - KIND[RareActs.Kind[n]].Act))
end
-- o cuco sobe guardado; a borracha do estilingue é a dos pedacinhos (Bits) da subida ao fim da graça, para a hora de trocar não aparecer
local BEFORE: { [number]: Frames } = { [6] = { Cuco = CFrame.new(HOME), Mola = CFrame.new(HOME) }, [5] = { Band = false, Pouch = CFrame.new(), Stone = CFrame.new() } }

local function armAt(n: number, k: any, t: number, side: number): any
	if t < k.Rise then
		return nil
	end
	local grip = GRIPS[side][n]
	local goal = CFrame.new(palm(t - k.Catch + GRAB)) * grip
	if t >= k.Catch then
		return { At = goal, Scale = 1, Glow = 0.45 + 0.55 * kick(t, k.Catch, 5), Frames = STILL, Held = true, Grip = grip }
	end
	local at, size, frames, glow = nil, 1, STILL, 0.5
	if t < k.Act then -- sobe da boca do malote, girando e crescendo
		local u = ramp(t, k.Rise, k.Act)
		local e = ease(u)
		size = BIG[n] * (0.18 + 0.82 * e + 0.12 * bump(t, k.Rise + 0.1, k.Act))
		local goal_ = START[n] * (MIDDLE[n] * BIG[n])
		local middle = Vector3.new(goal_.X * u * u, MOUTH - 0.35 + (goal_.Y - MOUTH + 0.35) * e, goal_.Z * u * u) -- primeiro para cima, saindo da boca; depois vem para a frente
		at = round(n, middle, Y(-360 * k.Turns * (1 - u) ^ 2) * START[n].Rotation, size)
		frames, glow = BEFORE[n] or STILL, 1 - 0.5 * smooth(ramp(t, k.Act - 0.2, k.Act))
	elseif t < k.Fly then
		at, size, frames = ACTS[n](t - k.Act)
	else -- dá uma volta no ar e chega na mão
		if side < 0 then
			goal = flip(goal)
		end
		local u = ramp(t, k.Fly, k.Catch)
		local e = u ^ 1.5
		local a, b = AT_END[n], goal
		size = BIG[n] + (1 - BIG[n]) * smooth(u)
		local middle = (a * (MIDDLE[n] * BIG[n])):Lerp(b * MIDDLE[n], e) + Vector3.new(0, 1.5 * math.sin(math.pi * u) * (1 - 0.4 * u), 0)
		at = round(n, middle, Y(360 * smooth(u)) * a.Rotation:Lerp(b.Rotation, smooth(u)), size)
		glow = 0.5 + 0.5 * u
	end
	return { At = if side < 0 then flip(at) else at, Scale = size, Glow = glow, Frames = frames, Held = false, Grip = grip }
end

local function kindOf(n: number): any
	return KIND[RareActs.Kind[n]]
end

function RareActs.At(n: number, t: number, side: number?): Row
	local k, s = kindOf(n), if side == -1 then -1 else 1
	local bag = bagAt(k, t)
	if bag and s < 0 then
		bag.At = flip(bag.At)
	end
	return { Bag = bag, Arm = armAt(n, k, t, s), Person = personAt(n, k, t) }
end

function RareActs.Beats(n: number): { [string]: number }
	local k, h = kindOf(n), HITS[n]
	local shake = k.Open - SHAKE
	return {
		Thud = THUD, Shake = shake, Jolt1 = shake + JOLTS[1], Jolt2 = shake + JOLTS[2], Jolt3 = shake + JOLTS[3], Open = k.Open, Rise = k.Rise, Act = k.Act,
		Hit1 = k.Act + h[1], Hit2 = k.Act + h[2], Hit3 = k.Act + h[3], Fly = k.Fly, Catch = k.Catch,
	}
end

function RareActs.Length(n: number): number
	return kindOf(n).Length
end

---------------------------------------------------------------------
-- A luz
---------------------------------------------------------------------

local function handOf(k: any, side: number, t: number): Vector3 -- a palma, já no lado da câmera (o espelho do fim devolve)
	local p = palm(t - k.Catch + GRAB)
	return if side < 0 then flipped(p) else p
end

-- na abertura, uma coluna e um leque saindo da boca do malote; atrás da arma, raios rodando devagar enquanto ela faz a graça, e outra vez na mão de quem ganhou
function RareActs.Rays(n: number, t: number, low: boolean?, side: number?): { any }
	local k, s, rows = kindOf(n), if side == -1 then -1 else 1, {}
	local count = if low then k.Rays // 2 else k.Rays
	local function shaft(a: Vector3, b: Vector3, w0: number, w1: number, power: number)
		if power > 0.02 then
			table.insert(rows, { if s < 0 then flipped(a) else a, if s < 0 then flipped(b) else b, w0, w1, k.Light, 1 - power, 1 })
		end
	end
	local mouth = Vector3.new(0, MOUTH - 0.1, 0)
	local burst = ramp(t, k.Open, k.Open + 0.07) * (1 - smooth(ramp(t, k.Open + 0.2, k.Act + 0.1)))
	if burst > 0 then
		shaft(mouth, mouth + Vector3.new(0, 7.5, 0), 0.8, 2.6, 0.62 * burst)
		local few = count // 2
		for i = 1, few do
			local a = 2 * math.pi * i / few + 0.9 * (t - k.Open)
			local way = Vector3.new(math.cos(a), 1.1 + 0.9 * dice(i + 5), math.sin(a)).Unit
			shaft(mouth + way * 0.2, mouth + way * (2.8 + 1.5 * dice(i)) * burst, 0.16, 1.2, 0.5 * burst)
		end
	end
	local arm = armAt(n, k, t, 1)
	if arm and t > k.Rise + 0.1 then
		local eye = RareActs.Cam(n, t, 1)
		local held = t >= k.Catch
		local middle = if held then handOf(k, s, t) + Vector3.new(0, 0.7, 0) else (arm.At * CFrame.new(MIDDLE[n] * arm.Scale)).Position
		local z = (eye - middle).Unit
		local x = Vector3.new(0, 1, 0):Cross(z).Unit
		local y = z:Cross(x)
		local power = if held then ramp(t, k.Catch, k.Catch + 0.12) * (1 - ramp(t, k.Length - 0.3, k.Length - 0.05)) else smooth(ramp(t, k.Rise + 0.1, k.Act)) * (1 - ramp(t, k.Fly - 0.05, k.Fly + 0.2))
		local reach = (if k.Rays > 12 then 4.4 elseif k.Rays > 8 then 3.8 else 3.1) * (0.7 + 0.3 * power)
		local back = middle - z * 1.6
		for i = 1, count do
			local a = 2 * math.pi * i / count + 0.7 * (t - k.Rise)
			local far = reach * (if i % 2 == 0 then 1 else 0.72)
			local way = x * math.cos(a) + y * math.sin(a)
			local a0, a1 = back + way * reach * 0.12, back + way * far
			if math.min(a0.Y, a1.Y) > 0.1 then
				shaft(a0, a1, 0.1, far * 2.3 / count, 0.42 * power)
			end
		end
	end
	return rows
end

---------------------------------------------------------------------
-- Os pedacinhos
---------------------------------------------------------------------

local WAVE = 2.399 -- o ângulo de ouro: espalha sem repetir
local FLAT = Z(90) -- o cilindro deitado no chão
local SLOT, BEAK, SONG, SNOUT = Vector3.new(0, 3.1, 0.35), Vector3.new(0, 0.9, -2.1), Vector3.new(0, 2.95, -1.5), Vector3.new(0, 2.05, -1.3)
local TIP, CUP = Vector3.new(0.5, 1.35, 0.05), Vector3.new(0.17, 1.2, 0.34) -- a ponta do garfo e a beirada da bolsinha
local FAR = Vector3.new(-0.7, 6.1, 4.3) -- onde o planetinha estoura
local function grown(n: number, p: Vector3): Vector3 -- um ponto do modelo, no tamanho da graça
	return p * BIG[n]
end
local GOLDS = { 0xFFC42E, 0xF5A91C, 0xFFD866 }

type Add = (kind: string, shape: string, at: CFrame, size: Vector3, color: number, alpha: number, neon: boolean?) -> ()

-- o que cai: sobe com `up`, desce com o peso `g`, quica uma vez e para no chão, em `floor`
local function thrown(from: Vector3, way: Vector3, up: number, g: number, s: number, floor: number): (Vector3, boolean)
	local land = (up + math.sqrt(math.max(0, up * up + 2 * g * (from.Y - floor)))) / g
	if s < land then
		return from + way * s + Vector3.new(0, up * s - g * s * s / 2, 0), false
	end
	local again = 0.28 * (g * land - up)
	local q = math.min(s - land, 2 * again / g)
	local flatWay = way * (land + 0.4 * q)
	return Vector3.new(from.X + flatWay.X, floor + math.max(0, again * q - g * q * q / 2), from.Z + flatWay.Z), true
end

local function rod(a: Vector3, b: Vector3): CFrame -- o cilindro (que é deitado no X) de um ponto ao outro
	return CFrame.lookAt((a + b) / 2, b) * Y(90)
end

local BITS: { (s: number, add: Add, step: number, at: (number) -> CFrame) -> () } = {
	-- a poça de óleo, as bolhas e os respingos das três quedas (o vapor é fumaça: Dust)
	function(s, add, step)
		local r = 1.5 * ease(ramp(s, 0.02, 0.26)) * (1 - smooth(ramp(s, 1.3, 1.75)))
		if r > 0.02 then
			add("Oil", "Cylinder", CFrame.new(FLOOR + Vector3.new(0, 0.035, 0)) * FLAT, Vector3.new(0.05, 2 * r, 2 * r), 0xEE9A17, 1)
			add("Oil", "Cylinder", CFrame.new(FLOOR + Vector3.new(0, 0.05, 0)) * FLAT, Vector3.new(0.06, 1.66 * r, 1.66 * r), 0xFFC44A, 1)
			for i = 1, 14, step do
				local u = (s / 0.34 + dice(i)) % 1
				local a, far = i * WAVE + math.floor(s / 0.34 + dice(i)) * 2, r * (0.45 + 0.5 * dice(i + 30))
				local size = (0.14 + 0.2 * dice(i + 60)) * math.sin(math.pi * u)
				add("Bubble", "Ball", CFrame.new(FLOOR + Vector3.new(far * math.cos(a), 0.08 + 0.12 * u, far * math.sin(a))), Vector3.one * math.max(0.02, size), 0xFFE9A8, 0.95)
			end
		end
		for h, hit in HITS[1] do
			local f = s - hit
			if f > 0 and f < 0.55 then
				for i = 1, 9, step do
					local a = i * WAVE + h
					local p = thrown(FLOOR + Vector3.new(0.5 * math.cos(a), 0.1, 0.5 * math.sin(a)), Vector3.new(math.cos(a), 0, math.sin(a)) * (1.8 + 1.8 * dice(i + h * 10)), 3.4 + 2.6 * dice(i + h * 20), 16, f, 0.07)
					add("Drop", "Ball", CFrame.new(p), Vector3.new(0.16, 0.2, 0.16) * (1 - 0.5 * f / 0.55), 0xFFB52E, 1)
				end
			end
		end
	end,
	-- o gelo que se espalha, os cristais, os pingos que congelam onde caem e a nevinha
	function(s, add, step)
		local melt = 1 - smooth(ramp(s, 1.35, 1.8))
		local r = 2.2 * math.min(1, spring(s, 0.2, 9, 9)) * melt
		if r > 0.02 then
			add("Ice", "Cylinder", CFrame.new(FLOOR + Vector3.new(0, 0.035, 0)) * FLAT, Vector3.new(0.05, 2 * r, 2 * r), 0x8FD6FF, 0.92)
			add("Ice", "Cylinder", CFrame.new(FLOOR + Vector3.new(0, 0.05, 0)) * FLAT, Vector3.new(0.06, 1.6 * r, 1.6 * r), 0xD9F4FF, 0.95)
			for i = 1, 16, step do
				local grow = math.max(0, spring(s, 0.2 + 0.014 * i, 17, 8)) * melt
				if grow > 0.05 then
					local a = 2 * math.pi * (i + 0.5 * dice(i)) / 16 + 0.65 -- de frente para a câmera fica a neve; as pedras, dos lados, pegam a luz
					local out_ = Vector3.new(math.cos(a), 0, math.sin(a))
					if i % 4 < 2 then -- neve
						local big = (0.5 + 0.4 * dice(i + 3)) * grow
						add("Snowpile", "Ball", CFrame.new(FLOOR + out_ * 1.92 + Vector3.new(0, 0.08, 0)), Vector3.new(big, 0.62 * big, big), 0xFFFFFF, 1)
					else -- uma pedra de gelo grande com uma menor encostada
						local high = (0.5 + 0.42 * dice(i + 13)) * grow
						local lean = CFrame.new(FLOOR + out_ * 1.8 + Vector3.new(0, 0.1, 0)) * Y(-math.deg(a)) * Z(-14)
						add("Crystal", "Ball", lean * CFrame.new(0, high * 0.34, 0), Vector3.new(0.4, high, 0.4), 0xA9E2FF, 1)
						add("Crystal", "Ball", lean * CFrame.new(-0.12, high * 0.18, 0.27) * X(14), Vector3.new(0.3, high * 0.62, 0.3), 0xE2F7FF, 1)
					end
				end
			end
		end
		for i = 1, 7, step do
			local hit = if i == 1 then HITS[2][2] elseif i == 3 then HITS[2][3] else 0.5 + 0.13 * i
			local f = s - hit + 0.36
			if f > 0 and s < 1.8 then
				local a, tint = i * 2.1, ({ 0x35A7FF, 0xFF4F7E, 0xFFF3DE })[i % 3 + 1]
				local x, z = FLOOR.X + 0.72 * math.cos(a), FLOOR.Z + 0.62 * math.sin(a)
				if f < 0.36 then
					add("Drip", "Ball", CFrame.new(x, 1.75 - 12.7 * f * f, z), Vector3.new(0.18, 0.18 + 0.5 * f, 0.18), tint, 1)
				else
					local w = 0.2 + 0.24 * math.min(1, (f - 0.36) / 0.08)
					add("Drip", "Ball", CFrame.new(x, 0.1, z), Vector3.new(w, 0.09, w) * math.max(0.05, melt), tint, 1)
				end
			end
		end
		for i = 1, 12, step do
			local f = s - 0.2 - 0.05 * i
			if f > 0 and f < 1.1 then
				local a, far = i * WAVE + f, 0.8 + 1.3 * dice(i + 43)
				add("Snow", "Ball", CFrame.new(FLOOR + Vector3.new(far * math.cos(a), math.max(0.1, 3.3 - 2.8 * f), far * math.sin(a))), Vector3.one * 0.12, 0xFFFFFF, math.min(1, (1.1 - f) / 0.3))
			end
		end
	end,
	-- as pegadas de fogo (a sola, o calcanhar e os dedos), as labaredas e as fagulhas
	function(s, add, step)
		for h, print in STEPS do
			local f = s - HITS[3][h]
			local left = 1 - smooth(ramp(s, 1.75, 2.35))
			if f > 0 and left > 0.02 then
				local ground = CFrame.new(print.Position.X, 0, print.Position.Z) * print.Rotation
				local hot = math.min(1, f / 0.05) * left
				local flare = 1 + 0.75 * bump(s, HITS[3][3] - 0.05, HITS[3][3] + 0.5)
				add("Scorch", "Ball", ground * CFrame.new(0, 0.03, -0.16), Vector3.new(1.55, 0.05, 2.9) * hot, 0x3B1E18, 0.85)
				add("Print", "Ball", ground * CFrame.new(0, 0.06, -0.5), Vector3.new(0.96, 0.07, 1.22) * hot, 0xFF7A1E, 1, true)
				add("Print", "Ball", ground * CFrame.new(0, 0.06, 0.68), Vector3.new(0.74, 0.07, 0.76) * hot, 0xFF7A1E, 1, true)
				for i = 1, if step == 1 then 4 else 0 do -- os dedos (nos gráficos leves, sem eles)
					local x = (i - 2.5) * 0.26
					add("Print", "Ball", ground * CFrame.new(x, 0.06, -1.32 + 0.35 * x * x), Vector3.new(0.21, 0.07, 0.25) * hot, 0xFFB02E, 1, true)
				end
				for i = 1, 5, step do
					local beat = 0.74 + 0.26 * math.sin(s * (17 + 5 * dice(i + h)) + i * 2)
					local high = (0.7 + 0.75 * dice(i * 3 + h)) * beat * flare * hot
					local flame = ground * CFrame.new(0.5 * (dice(i + 7 * h) - 0.5), 0.05, -1 + 1.9 * (i - 0.5) / 5) * Z(10 * math.sin(s * 13 + i))
					add("Flame", "Ball", flame * CFrame.new(0, high * 0.4, 0), Vector3.new(0.5, math.max(0.04, high), 0.42), if i % 2 == 0 then 0xFF6A1E else 0xFF8A1E, 1)
					add("Flame", "Ball", flame * CFrame.new(0, high * 0.26, 0) * CFrame.new(0.05, 0, -0.06), Vector3.new(0.36, math.max(0.03, high * 0.6), 0.36), 0xFFD23C, 1, true)
				end
				for i = 1, 6, step do -- o que espirra na pisada
					if f < 0.5 then
						local a = i * WAVE + h
						local p = thrown(ground.Position + Vector3.new(0, 0.1, 0), Vector3.new(math.cos(a), 0, math.sin(a)) * (2.2 + 2 * dice(i + 50)), 2.6 + 3 * dice(i + 70), 15, f, 0.07)
						add("Spark", "Ball", CFrame.new(p), Vector3.one * 0.15 * (1 - f / 0.6), 0xFFC93C, 1, true)
					end
				end
			end
		end
		for i = 1, 8, step do -- fagulhas subindo
			local f = s - 0.4 - 0.12 * i
			if f > 0 and f < 0.8 then
				local from = STEPS[i % 2 + 1].Position
				add("Ember", "Ball", CFrame.new(from.X + 0.8 * (dice(i) - 0.5) + 0.2 * math.sin(f * 9 + i), 0.3 + 3 * f, from.Z + 1.2 * (dice(i + 4) - 0.5)), Vector3.one * 0.11 * (1 - f), 0xFFA02E, 1, true)
			end
		end
	end,
	-- as estrelas da pancada na câmera e o capim que voa (a bufada das ventas é fumaça: Dust)
	function(s, add, step, at)
		local f = s - HITS[4][2]
		if f > 0 and f < 0.75 then
			-- as estrelas abrem para as beiradas do quadro, num plano na frente da lente
			local eye, aim = VIEW[4][1], VIEW[4][2]
			local z = (eye - aim).Unit
			local x = Vector3.new(0, 1, 0):Cross(z).Unit
			local y, u = z:Cross(x), ease(f / 0.75)
			for i = 1, 14, step do
				local a = i * WAVE
				local far = (0.5 + 2.2 * dice(i + 12)) * u + 0.35
				local p = eye - z * (2.5 + 0.9 * dice(i)) + (x * math.cos(a) + y * math.sin(a)) * far - Vector3.new(0, 1.2 * f * f, 0)
				local size = (0.2 + 0.12 * dice(i + 31)) * (1 - 0.7 * u)
				add("Star", if i % 3 == 0 then "Ball" else "Block", CFrame.new(math.max(0.1, p.X) * 1, math.max(0.2, p.Y), p.Z) * CFrame.Angles(f * 9 + i, f * 7, i), Vector3.one * size, if i % 2 == 0 then 0xFFE14A else 0xFFFFFF, 1, true)
			end
			for i = 1, 7, step do
				local from = at(HITS[4][2]) * SNOUT
				local a = i * WAVE + 1
				local p = thrown(from, Vector3.new(math.cos(a), 0, math.sin(a)) * (1 + dice(i)), 2 + 2 * dice(i + 5), 9, f, 0.05)
				add("Hay", "Ball", CFrame.new(p) * CFrame.Angles(f * 8 + i, i, f * 6), Vector3.new(0.28, 0.05, 0.08), if i % 2 == 0 then 0x7CC24A else 0xE8C95A, math.min(1, (0.75 - f) / 0.2))
			end
		end
	end,
	-- a borracha esticando, o brilho que entra na pedra, o planetinha com o rastro, e o estouro de estrelas e planetas
	function(s, add, step, at)
		local here = at(s)
		if s < KIND.Epico.Fly - KIND.Epico.Act then -- (daí em diante é a do modelo)
			for _, way in { -1, 1 } do
				local tip = here * grown(5, Vector3.new(TIP.X * way, TIP.Y, TIP.Z))
				local cup = here * grown(5, Vector3.new(CUP.X * way, CUP.Y, CUP.Z + pull(s)))
				add("Band", "Cylinder", rod(tip, cup), Vector3.new((cup - tip).Magnitude, 0.09, 0.09), 0x6CF5FF, 1, true)
			end
		end
		local stone = here * grown(5, Vector3.new(0, 1.24, 0.27 + pull(s)))
		for i = 1, 12, step do
			local f = ramp(s, 0.26 + 0.035 * i, 0.5 + 0.035 * i)
			if f > 0 and f < 1 then
				local a, b = i * WAVE, dice(i) * 2 - 1
				local way = Vector3.new(math.cos(a) * math.sqrt(1 - b * b), b, math.sin(a) * math.sqrt(1 - b * b))
				add("Charge", "Ball", CFrame.new(stone + way * 1.5 * (1 - f * f)), Vector3.one * (0.07 + 0.09 * f), ({ 0xFFE28A, 0xF07CFF, 0x6CF5FF })[i % 3 + 1], 1, true)
			end
		end
		if s >= 0.9 and s < 1.25 then
			local from = START[5] * grown(5, Vector3.new(0, 1.24, 0.27))
			local function trip(q: number): Vector3
				local u = ease(ramp(q, 0.9, 1.25))
				return from:Lerp(FAR, u) + Vector3.new(0, 0.5 * math.sin(math.pi * u), 0)
			end
			local p, size = trip(s), 0.46 + 0.5 * ramp(s, 0.9, 1.25)
			add("Planet", "Ball", CFrame.new(p), Vector3.one * size, 0x35D6B4, 1)
			add("Planet", "Ball", CFrame.new(p) * CFrame.Angles(0.5, s * 9, 0.4), Vector3.new(1.9 * size, 0.09, 1.9 * size), 0xFFE28A, 1)
			for i = 1, 7, step do
				local q = s - 0.026 * i
				if q > 0.9 then
					add("Trail", "Ball", CFrame.new(trip(q)), Vector3.one * size * (0.8 - 0.09 * i), 0x6CF5FF, 0.8 - 0.1 * i, true)
				end
			end
		end
		local f = s - 1.25
		if f > 0 and f < 0.95 then
			local u = ease(f / 0.95)
			if f < 0.22 then
				add("Flash", "Ball", CFrame.new(FAR), Vector3.one * (0.9 + 9 * f), 0xFFFFFF, 0.8 * (1 - f / 0.22), true)
			end
			for i = 1, 20, step do
				local a, b = i * WAVE, 1 - 2 * (i - 0.5) / 20
				local way = Vector3.new(math.cos(a) * math.sqrt(1 - b * b), b, math.sin(a) * math.sqrt(1 - b * b))
				local size = (0.36 + 0.16 * dice(i)) * (1 - 0.8 * u)
				add("Star", "Ball", CFrame.new(FAR + way * (2 + 1.5 * dice(i + 17)) * u - Vector3.new(0, 1.3 * f * f, 0)), Vector3.one * size, ({ 0xFFE28A, 0xF07CFF, 0x6CF5FF, 0xFFFFFF })[i % 4 + 1], math.min(1, (0.95 - f) / 0.3), true)
			end
			for i = 1, 3 do -- os filhotes do planeta
				local a = i * 2.1 + 0.4
				local p = FAR + Vector3.new(1.7 * math.cos(a), 1.2 * math.sin(a), 1.4 * math.cos(a)) * u - Vector3.new(0, 1.6 * f * f, 0)
				local size = 0.56 * math.min(1, f / 0.1) * (1 - ramp(f, 0.7, 0.95))
				add("Planet", "Ball", CFrame.new(p), Vector3.one * math.max(0.02, size), ({ 0xFF8A5C, 0x35D6B4, 0xB07CFF })[i], 1)
				add("Planet", "Ball", CFrame.new(p) * CFrame.Angles(0.6, f * 6 + i, 0.5), Vector3.new(1.9 * size + 0.02, 0.05, 1.9 * size + 0.02), 0xFFE28A, 1)
			end
		end
	end,
	-- as notas que saem do bico e as folhinhas que caem do telhado a cada tranco
	function(s, add, step, at)
		for i, sung in { 0.4, 0.56, 0.99, 1.15 } do
			local f = s - sung
			if f > 0 and f < 1.15 and (step == 1 or i % 2 == 1) then
				local way = if i % 2 == 0 then 1 else -1
				local from = at(sung) * SONG
				local side = VIEW[6][1]:Cross(Vector3.yAxis).Unit
				local p = from + side * way * (0.6 + 2.3 * ease(f / 1.15)) + Vector3.new(0, (if way > 0 then -0.5 else 0.15) * ease(f / 1.15) + 0.45 * f + 0.14 * math.sin(f * 9), 0)
				local size = 1.25 * math.min(1, spring(f, 0, 18, 9)) * (1 - ramp(f, 0.9, 1.15))
				local turn = facing(HOVER, VIEW[6][1], 180) * Z(12 * math.sin(f * 7 + i))
				local tint = ({ 0xFFC93C, 0xFF6E9C, 0x5CD6FF, 0xC79BFF })[i]
				if size > 0.03 then
					add("Note", "Ball", CFrame.new(p) * turn * Z(-20), Vector3.new(0.36, 0.27, 0.22) * size, tint, 1)
					add("Note", "Block", CFrame.new(p) * turn * CFrame.new(0.15 * size, 0.33 * size, 0), Vector3.new(0.065, 0.62, 0.065) * size, tint, 1)
					add("Note", "Ball", CFrame.new(p) * turn * CFrame.new(0.27 * size, 0.55 * size, 0) * Z(-38), Vector3.new(0.34, 0.12, 0.09) * size, tint, 1)
				end
			end
		end
		for h, hit in { HITS[6][1], HITS[6][2] } do
			local f = s - hit
			if f > 0 and f < 1.05 then
				for i = 1, 6, step do
					local a = i * WAVE + h
					local from = at(hit) * Vector3.new(0.7 * math.cos(a), 3.2, 0.5 * math.sin(a))
					local sway = math.sin(f * 7 + i * 2)
					local p = from + Vector3.new(0.9 * math.cos(a) * f + 0.2 * sway, 0.9 * bump(f, 0, 0.3) - 2.6 * math.max(0, f - 0.14), 0.9 * math.sin(a) * f)
					add("Leaf", "Ball", CFrame.new(p.X, math.max(0.06, p.Y), p.Z) * CFrame.Angles(0.6 * sway, i, 0.8 * math.cos(f * 7 + i)), Vector3.new(0.34, 0.06, 0.18), if i % 2 == 0 then 0x3FA548 else 0x7CC24A, math.min(1, (1.05 - f) / 0.25))
				end
			end
		end
	end,
	-- as penas de cada batida, as rodas do grito e o brilho das pedras
	function(s, add, step, at)
		for h = 1, 2 do
			local f = s - HITS[7][h]
			if f > 0 and f < 1.5 then
				for i = 1, 6, step do
					local a = i * WAVE + 2 * h
					local from = at(HITS[7][h]) * grown(7, Vector3.new(1.1 * math.cos(a), 0.9, 0.6 * math.sin(a)))
					local sway = math.sin(f * 4.6 + i * 1.7)
					local wide = (1 - math.exp(-2.4 * f)) / 1.6 * (1.4 + 1.6 * dice(i + h))
					local p = from + Vector3.new(math.cos(a) * wide + 0.35 * sway, 0.7 * wide - 2.1 * math.max(0, f - 0.2), math.sin(a) * wide)
					add("Feather", "Ball", CFrame.new(p.X, math.max(0.06, p.Y), p.Z) * Y(i * 70) * CFrame.Angles(0.5 * sway, 0, 0.9 * math.cos(f * 4.6 + i * 1.7)), Vector3.new(0.66, 0.07, 0.24), ({ 0x1E62E0, 0x37A4FF, 0xFFC42E, 0x14B886 })[(i + h) % 4 + 1], math.min(1, (1.5 - f) / 0.35))
				end
			end
		end
		local beak = at(1.05)
		for ring = 1, 3, step do -- três rodas de som: cada uma é uma corrente de doze pauzinhos
			local f = (s - 0.84 - 0.17 * ring) / 0.48
			if f > 0 and f < 1 then
				local mid, far = beak * (grown(7, BEAK) + Vector3.new(0, 0, -0.1 - 1.7 * f)), 0.3 + 1.15 * f
				local function spot(i: number): Vector3
					local a = 2 * math.pi * i / 12
					local p = mid + beak:VectorToWorldSpace(Vector3.new(math.cos(a), math.sin(a), 0)) * far
					return Vector3.new(p.X, math.max(0.1, p.Y), p.Z)
				end
				for i = 1, 12 do
					local a, b = spot(i), spot(i + 1)
					add("Cry", "Cylinder", rod(a, b), Vector3.new((b - a).Magnitude * 1.1, 0.11, 0.11), if ring == 2 then 0xFFFFFF else 0xFFDF6A, 1 - f * f, true)
				end
			end
		end
		for i = 1, 8, step do
			local u = (s * 2.3 + dice(i) * 3) % 1
			if s < 1.9 then
				local p = at(s) * Vector3.new(1.3 * (dice(i + 3) - 0.5), 0.6 + 1.1 * dice(i + 6), -1.2 + 2.2 * dice(i + 8))
				add("Glint", "Block", CFrame.new(p) * CFrame.Angles(0.8, s * 3 + i, 0.6), Vector3.one * math.max(0.01, 0.2 * math.sin(math.pi * u)), ({ 0xFFFFFF, 0x8FF0FF, 0xFF7A9C, 0x7CFFC4 })[i % 4 + 1], 1, true)
			end
		end
	end,
	-- as moedas: saltam da fenda das costas, quicam e ficam no chão
	function(s, add, step, at)
		local seed = 0
		for h, many in { 5, 7, 26 } do
			local f = s - HITS[8][h]
			for i = 1, many do
				seed += 1
				local late = if h == 3 then 0.016 * (i - 1) else 0.01 * i
				if f > late and seed % step == 0 then
					local from = at(HITS[8][h] + late) * SLOT
					local a, big = seed * WAVE, h == 3
					local way = Vector3.new(math.cos(a), 0, math.sin(a)) * ((if big then 0.9 else 0.8) + 2.3 * dice(seed))
					local q = f - late
					local p, down = thrown(from, way, (if big then 5.2 else 3.4) + (if big then 4.6 else 2.4) * dice(seed + 40), 19, q, 0.06 + 0.02 * (seed % 4))
					local turn = if down then Y(seed * 50) * FLAT else CFrame.Angles(seed + 9 * q, seed * 2, 13 * q)
					local grow = math.min(1, 0.4 + q / 0.1)
					add("Coin", "Cylinder", CFrame.new(p) * turn, Vector3.new(0.09, 0.46, 0.46) * grow, GOLDS[seed % 3 + 1], 1)
				end
			end
		end
	end,
}

function RareActs.Bits(n: number, t: number, low: boolean?, side: number?): { any }
	local k, s, rows = kindOf(n), if side == -1 then -1 else 1, {}
	local step, last = if low then 2 else 1, 1 - ramp(t, k.Length - 0.32, k.Length - 0.04) -- a cena acaba de uma vez: antes disso tudo já apagou
	local eye = RareActs.Cam(n, t, 1)
	local function add(kind: string, shape: string, at: CFrame, size: Vector3, color: number, alpha: number, neon: boolean?)
		local seen = alpha * last * ramp((at.Position - eye).Magnitude - size.Magnitude / 2, 0.7, 1.4) -- o que passa colado na lente some
		if seen > 0.01 then
			table.insert(rows, { Kind = kind, Shape = shape, At = if s < 0 then flip(at) else at, Size = size, Color = color, Alpha = math.min(1, seen), Neon = neon == true })
		end
	end
	local f = t - k.Open
	if f > 0 and f < 1.15 then -- o que pula da boca do malote quando ela abre
		for i = 1, k.Pop, step do
			local life = 0.75 + 0.4 * dice(i + 40)
			if f < life then
				local a = i * WAVE
				local p, down = thrown(Vector3.new(0, MOUTH, 0), Vector3.new(math.cos(a), 0, math.sin(a)) * (1.3 + 2.6 * dice(i)), 5 + 5 * dice(i + 20), 17, f, 0.06)
				local turn = if down then Y(i * 40) else CFrame.Angles(i + 11 * f, i * 2 + 7 * f, 0)
				add("Pop", if i % 3 == 0 then "Ball" else "Block", CFrame.new(p) * turn, if i % 3 == 0 then Vector3.one * 0.2 else Vector3.new(0.34, 0.04, 0.22), ({ k.Light, 0xFFFFFF, 0xFFD25E })[i % 3 + 1], math.min(1, (life - f) / 0.25))
			end
		end
	end
	if t > k.Act - 0.1 then
		BITS[n](t - k.Act, add, step, function(at: number): CFrame
			return (ACTS[n](math.clamp(at, 0, k.Fly - k.Act)))
		end)
	elseif n == 5 and t > k.Rise then -- subindo, a borracha do estilingue já é esta
		local arm = armAt(n, k, t, 1)
		for _, way in { -1, 1 } do
			local tip, cup = arm.At * (Vector3.new(TIP.X * way, TIP.Y, TIP.Z) * arm.Scale), arm.At * (Vector3.new(CUP.X * way, CUP.Y, CUP.Z) * arm.Scale)
			add("Band", "Cylinder", rod(tip, cup), Vector3.new((cup - tip).Magnitude, 0.09 * arm.Scale, 0.09 * arm.Scale), 0x6CF5FF, 1, true)
		end
	end
	f = t - k.Catch
	if f > 0 and f < 0.5 then -- a mão fechou nela: faíscas da cor da raridade
		local hand = handOf(k, s, k.Catch)
		for i = 1, k.Spark, step do
			local a, b = i * WAVE, 1 - 2 * (i - 0.5) / k.Spark
			local way = Vector3.new(math.cos(a) * math.sqrt(1 - b * b), b, math.sin(a) * math.sqrt(1 - b * b))
			add("Catch", "Ball", CFrame.new(hand + way * (0.5 + 2.1 * ease(f / 0.5))), Vector3.one * 0.24 * (1 - f / 0.5), if i % 2 == 0 then 0xFFFFFF else k.Light, 1, true)
		end
	end
	return rows
end

---------------------------------------------------------------------
-- A poeira e o brilho, no jeito do FX.Puff
---------------------------------------------------------------------

local SMOKE, SPARKLE = "rbxasset://textures/particles/smoke_main.dds", "rbxasset://textures/particles/sparkles_main.dds"

local function smoke(color: { number }, count: number, speed: number, spread: number, big: number, alpha: number, rise: number): any
	return { Texture = SMOKE, Count = count, Life = 0.6, Speed = speed, Spread = spread, Size = { big * 0.3, big }, Alpha = alpha, Color = color, Glow = 0.1, Rise = rise, Drag = 4 }
end

local function shine(color: { number }, count: number, speed: number): any
	return { Texture = SPARKLE, Count = count, Life = 0.7, Speed = speed, Spread = 180, Size = { 0.65, 0 }, Alpha = 0, Color = color, Glow = 1, Rise = -8, Drag = 2 }
end

local TINT = { Raro = { 150, 190, 255 }, Epico = { 205, 160, 255 }, Lendario = { 255, 222, 130 } }
RareActs.Puffs = {
	Thud = smoke({ 244, 232, 210 }, 10, 9, 80, 1.9, 0.35, 3), Steam = smoke({ 255, 255, 255 }, 5, 5, 40, 1.7, 0.5, 6), Cold = smoke({ 205, 240, 255 }, 14, 11, 85, 2.3, 0.35, 1), Mist = smoke({ 225, 247, 255 }, 8, 5, 85, 2.2, 0.5, 1),
	Snort = smoke({ 255, 255, 255 }, 5, 4, 40, 0.9, 0.35, 1),
	Smoke = smoke({ 120, 104, 100 }, 8, 7, 70, 1.6, 0.45, 5), Fire = shine({ 255, 160, 60 }, 16, 11), Dust = smoke({ 226, 196, 150 }, 6, 8, 60, 1.4, 0.45, 2),
	Gold = shine({ 255, 214, 92 }, 10, 9), Jackpot = shine({ 255, 220, 100 }, 30, 15), Star = shine({ 170, 240, 255 }, 12, 9), Nova = shine({ 250, 190, 255 }, 28, 14),
	OpenRaro = smoke(TINT.Raro, 8, 11, 55, 2, 0.4, 3), OpenEpico = smoke(TINT.Epico, 11, 12, 60, 2.2, 0.4, 3), OpenLendario = smoke(TINT.Lendario, 14, 14, 65, 2.5, 0.4, 3),
	CatchRaro = shine(TINT.Raro, 14, 12), CatchEpico = shine(TINT.Epico, 20, 13), CatchLendario = shine(TINT.Lendario, 30, 15),
}
-- a poeira da graça de cada uma: { segundos depois do Act, qual, onde }. Onde = um ponto da cena, um ponto do modelo (com true no fim), ou nada: o meio da arma
local LOW = FLOOR + Vector3.new(0, 0.2, 0)
local IN_ACT: { { { any } } } = {
	{ { 0.2, "Steam", LOW }, { 0.36, "Steam", LOW }, { 0.5, "Steam", LOW }, { 0.7, "Steam" }, { 0.92, "Steam", LOW }, { 1.04, "Steam", LOW } },
	{ { 0.2, "Cold", LOW }, { 0.6, "Mist", LOW }, { 1.08, "Cold", LOW } },
	{ { 0.26, "Smoke", STEPS[1].Position }, { 0.72, "Smoke", STEPS[2].Position }, { 1.0, "Fire", LOW } },
	{ { 0.14, "Snort", SNOUT, true }, { 0.24, "Snort", SNOUT, true }, { 1.0, "Gold" } },
	{ { 0.25, "Star" }, { 0.9, "Star" }, { 1.25, "Nova", FAR } },
	{ { 0.36, "Dust", SONG, true }, { 0.95, "Dust", SONG, true } },
	{ { 0.42, "Dust", Vector3.new(0, 0.2, -0.9) }, { 0.7, "Dust", Vector3.new(0, 0.2, -0.9) }, { 1.0, "Gold" } },
	{ { 0.45, "Gold", SLOT, true }, { 0.8, "Gold", SLOT, true }, { 1.25, "Jackpot", SLOT, true } },
}

function RareActs.Dust(n: number, side: number?): { { T: number, At: Vector3, Puff: string } }
	local k, s, kind = kindOf(n), if side == -1 then -1 else 1, RareActs.Kind[n]
	local rows = { { T = THUD, At = Vector3.new(0, 0.2, 0), Puff = "Thud" }, { T = k.Open, At = Vector3.new(0, MOUTH, 0), Puff = "Open" .. kind } }
	for _, one in IN_ACT[n] do
		local where = if one[3] and not one[4] then one[3] else (ACTS[n](one[1])) * grown(n, one[3] or MIDDLE[n])
		table.insert(rows, { T = k.Act + one[1], At = where, Puff = one[2] })
	end
	table.insert(rows, { T = k.Catch - 0.14, At = Vector3.new(0, 0.5, 0), Puff = "Thud" }) -- o malote some dentro dela
	table.insert(rows, { T = k.Catch, At = handOf(k, s, k.Catch), Puff = "Catch" .. kind })
	for _, row in rows do
		row.At = if s < 0 then flipped(row.At) else row.At
	end
	return rows
end

---------------------------------------------------------------------
-- A câmera
---------------------------------------------------------------------

local TREMBLE = { { 0.07, 0.07, 0.12 }, { 0.2, 0, 0 }, { 0.16, 0.2, 0.05 }, { 0, 0.26, 0.05 }, { 0, 0.09, 0.16 }, { 0.1, 0.1, 0.05 }, { 0.06, 0.08, 0.16 }, { 0.07, 0.09, 0.2 } }
local TALL = { [2] = true, [4] = true, [6] = true, [8] = true } -- as que passam muito da mão erguida

-- os dois de lado; chega perto do malote que treme; sobe com a arma; vê a graça do lugar dela; e dá a volta para a frente da pessoa na hora de erguer
function RareActs.Cam(n: number, t: number, side: number?): (Vector3, Vector3, number)
	local k, s, view = kindOf(n), if side == -1 then -1 else 1, VIEW[n]
	local eye, aim, lens = Vector3.new(8.4, 3.4, -8.6), Vector3.new(-0.1, 2.5, -3.5), 48
	local function go(from: number, to: number, e: Vector3, a: Vector3, l: number)
		local u = smooth(ramp(t, from, to))
		eye, aim, lens = eye:Lerp(e, u), aim:Lerp(a, u), lens + (l - lens) * u
	end
	go(THUD, k.Open - 0.08, Vector3.new(3.3, 1.9, -3.4), Vector3.new(0, 1.05, -0.1), 45)
	if TALL[n] then
		go(k.Open - 0.02, k.Act - 0.05, Vector3.new(5.2, 3, -5.7), Vector3.new(0, 2.8, -0.7), 57)
	else
		go(k.Open - 0.02, k.Act - 0.05, Vector3.new(4.4, 2.8, -4.8), Vector3.new(0, 2.95, -0.7), 56)
	end
	local late = if n == 3 then 0.12 else 0 -- (o chinelo ainda está no alto)
	go(k.Act - 0.1 + late, k.Act + 0.24 + late / 2, view[1], view[2], view[3])
	if n == 3 then -- depois das pisadas ela sobe com ele, sem perder as pegadas
		go(k.Act + 0.86, k.Act + 1.25, Vector3.new(5.3, 3.1, -5.8), Vector3.new(0, 1.75, -2.3), 54)
	elseif n == 8 then -- a bolada: abre para caber tudo
		go(k.Act + 1.15, k.Act + 1.45, Vector3.new(6, 3.5, -6.4), Vector3.new(0, 2.7, -1), 62)
	end
	local back = if s < 0 then 0.8 else 0 -- do lado da mão erguida a arma fica mais perto da lente
	if TALL[n] then
		go(k.Fly - 0.05, k.Catch + 0.02, Vector3.new(3.2, 3.3, 0.6 + back), Vector3.new(-0.7 * s, 5.7, -6), 60)
	else
		go(k.Fly - 0.05, k.Catch + 0.02, Vector3.new(2.7, 3.5, -0.4 + back), Vector3.new(-0.6 * s, 5, -6), 54)
	end
	go(k.Catch, k.Length + 0.3, eye:Lerp(aim, 0.14), aim, lens - 3) -- chega devagar
	local power = 0.13 * kick(t, THUD, 9) + 0.04 * kick(t, k.Open - SHAKE + JOLTS[2], 11) + 0.07 * kick(t, k.Open - SHAKE + JOLTS[3], 11) + 0.15 * kick(t, k.Open, 9) + 0.1 * kick(t, k.Catch, 10)
	for i, size in TREMBLE[n] do
		power += size * kick(t, k.Act + HITS[n][i], 9)
	end
	if n == 7 then
		power += 0.05 * bump(t, k.Act + 1, k.Act + 1.55) -- o grito faz tremer
	elseif n == 4 then -- a cabeçada empurra a lente para trás
		local hit = kick(t, k.Act + HITS[4][2], 5) * ramp(t, k.Act + HITS[4][2], k.Act + HITS[4][2] + 0.05)
		eye += (eye - aim).Unit * 0.7 * hit
		lens += 7 * hit
	end
	eye += Vector3.new(power * math.sin(t * 91), power * math.sin(t * 77), 0)
	return if s < 0 then flipped(eye) else eye, if s < 0 then flipped(aim) else aim, lens
end

return RareActs
