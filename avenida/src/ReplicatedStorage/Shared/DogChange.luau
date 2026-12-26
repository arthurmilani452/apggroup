--[[
	DogChange: a transformação do cachorro da casa num visual raro (Config.HomeGuards; os visuais no DogLook.Looks). O biscoito de ouro vem num arco, ele
	pula e abocanha no ar, mastiga de olho arregalado, treme, sobe girando cada vez mais rápido, some num clarão e cai transformado; olha para si mesmo, faz a
	pose dele e abana o rabo. Puro: só CFrame e Vector3 (o Lune testa com o @lune/roblox). Quem desenha: HomeDogs.
	O quadro é o do DogBox: a origem no chão, onde ele mora; a frente (-Z) é para onde ele olha. `de` e `para` são posições do DogLook.Rigs (1 a 10).
	  • DogChange.At(de, para, t) -> { Biscuit = CFrame, Old, New = { At = CFrame, Pose, Scale }, Glow = { At = Vector3, Size, Alpha }, Ring = { Size, Alpha }, Sparks }
	      o que não está na cena agora vem nil. Old e New nunca aparecem juntos: a troca é no meio do clarão. Glow = a bola de luz, da cor do visual novo
	      (Alpha 1 = cheia); Ring = o disco de luz no chão, embaixo dele; Sparks = as faíscas, migalhas e línguas de fogo: { { At = Vector3, Size, Alpha, Color?,
	      Matte?, Extra? } }, bolinhas Neon da cor do visual novo (ou da Color delas; Matte = sem brilho: migalha e fumaça; Extra = pode faltar com os gráficos
	      leves: é sempre a mesma metade, para nada piscar). Sem elas a cena também funciona
	  • DogChange.Cam(de, para, t) -> (olho, alvo, lente)      a câmera do dono, no mesmo quadro
	  • DogChange.Beats                                        as horas dos sons e da poeira; DogChange.Length = quando a cena acaba
	  • DogChange.Get(nome)                                    as peças simples do biscoito, enquanto o modelo não está no jogo
]]

local DogLook = require(script.Parent.DogLook)
local DogMoves = require(script.Parent.DogMoves)

local DogChange = {}

-- Bite = a mordida · Rise = começa a subir girando · Born = o clarão e o visual novo · Land = as patas no chão · Pose = a pose dele, com um latido
DogChange.Beats = { Bite = 0.85, Rise = 1.95, Born = 3, Land = 3.42, Pose = 3.92 }
DogChange.Length = 5.45
DogChange.Sparks = 48 -- quantas faíscas aparecem de uma vez, no máximo (a tela guarda essa quantidade de bolinhas)

local B = DogChange.Beats
local HOP = 1.5 -- o pulo para pegar o biscoito (studs)
local DOWN = 1.08 -- e quando ele volta ao chão
local SHOW, CRUNCH, GULP = 1.32, 1.42, 1.84 -- mostra o biscoito na boca; joga para dentro e mastiga; engole
local CHEW = 0.115 -- de uma mastigada à outra
local HIGH = 2.6 -- até onde ele sobe girando
local TURNS = 4.25 -- as voltas da subida
local SMALL = 0.8 -- o tamanho dele dentro do clarão
local LOBBED = Vector3.new(-3.3, 2.4, -8.6) -- de onde o biscoito é jogado
local CRUMB, ICING = 0xE09A3A, 0xFFF2C4
local HELD = CFrame.Angles(math.rad(48), 0, 0) -- na boca: atravessado, com a estrela para a frente e para cima

export type Dog = { At: CFrame, Pose: DogMoves.Pose, Scale: number }
export type Spark = { At: Vector3, Size: number, Alpha: number, Color: number?, Matte: boolean?, Extra: boolean? }
export type Row = { Biscuit: CFrame?, Old: Dog?, New: Dog?, Glow: Spark?, Ring: { Size: number, Alpha: number }?, Sparks: { Spark } }
type Key = { any } -- { segundo, pose }

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function bump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

-- um número entre 0 e 1 que parece sorteado, sempre o mesmo para o mesmo n
local function dice(n: number): number
	local v = math.sin(n * 91.7 + 4.3) * 43758.5453
	return v - math.floor(v)
end

-- uma faísca jogada de `from` há `s` segundos: voa, cai e se apaga em `life`
local function toss(out: { Spark }, s: number, life: number, from: Vector3, way: Vector3, size: number, extra: boolean, color: number?, matte: boolean?)
	if s > 0 and s < life then
		local at = from + way * s - Vector3.new(0, 6 * s * s, 0)
		if at.Y > 0.1 then
			local alpha = if matte then 1 else (1 - s / life) ^ 0.6
			table.insert(out, { At = at, Size = size * (1 - 0.6 * s / life), Alpha = alpha, Color = color, Matte = matte, Extra = extra })
		end
	end
end

local function with(changes: DogMoves.Pose, from: DogMoves.Pose?): DogMoves.Pose
	local pose = table.clone(from or DogMoves.Keys)
	for key, value in changes do
		pose[key] = value
	end
	return pose
end

local FEET = { PataFE = 1, PataFD = 1, PataTE = 3, PataTD = 3 } -- a sola de cada uma no Soles: a frente dela e, a seguir, o calcanhar

-- desce (ou sobe) o corpo até a pata mais baixa encostar na grama
local function plant(level: number, pose: DogMoves.Pose, weight: number)
	if weight <= 0 then
		return
	end
	local rig, frames, low = DogLook.Rigs[level], DogMoves.Frames(level, pose), math.huge
	for label, i in FEET do
		local at = rig.Joints[label]
		for _, z in { -rig.Soles[i], rig.Soles[i + 1] } do
			low = math.min(low, (frames[label] * Vector3.new(at[1], 0, at[3] + z)).Y)
		end
	end
	pose.Y -= low * weight
end

-- o quanto a pata vira para a frente (graus) quando o corpo desce `drop` em cima dela
local function bend(level: number, label: string, drop: number): number
	local rig = DogLook.Rigs[level]
	local long, heel = rig.Joints[label][2], rig.Soles[FEET[label] + 1]
	return math.deg(math.atan2(heel, long) + math.acos(math.clamp((long - drop) / math.sqrt(long * long + heel * heel), -1, 1)))
end

local function span(level: number, degrees: number): number
	local j = DogLook.Rigs[level].Joints
	return (j.PataTE[3] - j.PataFE[3]) * math.sin(math.rad(degrees))
end

-- o peito no chão e a anca para cima, chamando para brincar (o comprido se inclina menos)
local function bow(level: number, most: number, changes: DogMoves.Pose): DogMoves.Pose
	local degrees = math.min(most, math.deg(math.asin(math.min(1, 0.38 * DogLook.Rigs[level].Joints.PataFE[2] / span(level, 90)))))
	local front = bend(level, "PataFE", span(level, degrees)) + degrees
	return with(changes, with({ Pitch = -degrees, FE = front, FD = front, TE = degrees, TD = degrees }))
end

-- de uma pose à outra, macio
local function along(keys: { Key }, t: number): DogMoves.Pose
	for i = #keys - 1, 1, -1 do
		if t >= keys[i][1] then
			return DogMoves.Mix(keys[i][2], keys[i + 1][2], smooth(ramp(t, keys[i][1], keys[i + 1][1])))
		end
	end
	return table.clone(keys[1][2])
end

local function middle(level: number): number
	return DogLook.Rigs[level].Middle[2]
end

---------------------------------------------------------------------
-- O velho: come o biscoito e sobe
---------------------------------------------------------------------

local EATS: { [number]: { Key } } = {} -- as poses de passagem de cada um, feitas uma vez só

local function eats(level: number): { Key }
	if not EATS[level] then
		local lying = with({ HeadY = 0, TailY = 0, LLids = 1, RLids = 1 }, DogMoves.Pose(level, "home", 0, { Clock = 0 }))
		local jealous = { LLids = 1, RLids = 1, LY = -26, RY = 26, LJaw = 0.5, RJaw = 0.8, LX = 2, RX = 2 } -- as outras duas cabeças, de olho no biscoito dela
		EATS[level] = {
			{ 0, lying },
			{ 0.13, with({ HeadX = 18, Ears = 1, Lids = 1, TailUp = 20 }, lying) }, -- opa!
			{ 0.32, with({ HeadX = 22, Ears = 1, TailUp = 34, Jaw = 0.12, LLids = 1, RLids = 1 }) },
			{ 0.52, bow(level, 17, { HeadX = 34, Ears = 0.5, TailUp = 40, Jaw = 0.35, LLids = 1, RLids = 1 }) }, -- pega impulso
			{ 0.68, with({ Pitch = 24, HeadX = 14, Jaw = 1, Ears = -0.5, TailUp = 6, FE = 34, FD = 52, TE = -48, TD = -38, Loose = 0.6, Wing = 0.6, LJaw = 0.7, RJaw = 1, LLids = 1 }) },
			{ B.Bite, with({ Pitch = 12, HeadX = 14, Jaw = 0.5, Lids = 0, Ears = 1, TailUp = 22, FE = 26, FD = 44, TE = -34, TD = -22, Loose = 0.9, Wing = 1, LJaw = 0.2, LLids = 1 }) },
			{ DOWN, bow(level, 13, with({ HeadX = 4, Jaw = 0.5, Lids = 0.3, Ears = -0.8, TailUp = 26, Loose = 0.2, Wing = 0.3 }, jealous)) },
			{ 1.2, with(with({ HeadX = 12, HeadY = -14, HeadZ = -9, Jaw = 0.5, Ears = 0.6, TailUp = 34 }, jealous)) }, -- olha só o que eu peguei
			{ SHOW, with(with({ HeadX = 14, HeadY = -14, HeadZ = -9, Jaw = 0.5, Ears = 0.6, TailUp = 34 }, jealous)) },
			{ CRUNCH - 0.03, with(with({ HeadX = 30, Jaw = 0.95, Ears = -0.6, TailUp = 30 }, jealous)) }, -- para dentro
			{ CRUNCH + 0.05, with(with({ HeadX = 3, Jaw = 0, Ears = 0.4, TailUp = 26 }, jealous)) },
			{ GULP - 0.06, with(with({ HeadX = 3, Jaw = 0, Ears = 0.4, TailUp = 26 }, jealous)) },
			{ GULP, with(with({ HeadX = 22, Jaw = 0, Ears = -0.2, TailUp = 20 }, jealous)) }, -- glup
			{ B.Rise, with({ HeadX = 2, Ears = 1, TailUp = 62, LLids = 1, RLids = 1, LX = 0, RX = 0, RJaw = 0.2 }) }, -- arrepiou
			{ B.Rise + 0.35, with({ HeadX = -8, Ears = 1, TailUp = 40, Jaw = 0.35, FE = 26, FD = 34, TE = -30, TD = -22, Loose = 0.5, Wing = 0.7, LLids = 1, LJaw = 0.4 }) },
			{ B.Born - 0.12, with({ HeadX = 14, Ears = 1, TailUp = 50, Jaw = 0.9, FE = 48, FD = 54, TE = -50, TD = -44, Loose = 1, Wing = 0.5, LLids = 1, LJaw = 0.9, RJaw = 1 }) },
			{ B.Born, with({ HeadX = 14, Ears = 1, TailUp = 50, Jaw = 0.9, FE = 48, FD = 54, TE = -50, TD = -44, Loose = 1, Wing = 0, LLids = 1, LJaw = 0.9, RJaw = 1 }) },
		}
	end
	return EATS[level]
end

-- o biscoito no ar, até a boca dele na hora da mordida
local function lob(target: CFrame, t: number): CFrame
	local u = ramp(t, 0, B.Bite)
	local from = CFrame.new(LOBBED)
	local at = from.Position:Lerp(target.Position, u) + Vector3.new(0, 4 * 1.9 * u * (1 - u), 0)
	local spin = 1 - u
	return CFrame.new(at) * target.Rotation * CFrame.Angles(math.rad(-560 * spin), math.rad(50 * spin), math.rad(35 * spin))
end

local MOUTHS: { [number]: CFrame } = {} -- onde a boca está na hora da mordida

local function old(level: number, t: number): Dog
	local pose = along(eats(level), t)
	local c = pose.Lids
	-- acompanha o biscoito com a cabeça
	local watch = smooth(ramp(t, 0.04, 0.2)) * (1 - smooth(ramp(t, 0.56, B.Bite - 0.08)))
	local goal = MOUTHS[level]
	if watch > 0 and goal then
		local neck = DogLook.Rigs[level].Joints.Cabeca
		local d = lob(goal, t).Position - Vector3.new(0, neck[2] + pose.Y, neck[3])
		pose.HeadY += (math.clamp(math.deg(math.atan2(-d.X, -d.Z)), -40, 40) - pose.HeadY) * watch
		pose.HeadX += (math.clamp(math.deg(math.atan2(d.Y, math.sqrt(d.X * d.X + d.Z * d.Z))) - pose.Pitch, -10, 36) - pose.HeadX) * watch
	end
	-- mastiga: a boca trabalha rápido, a cabeça vai de um lado para o outro, a orelha pula, e o olho não pisca
	local chew = ramp(t, CRUNCH + 0.02, CRUNCH + 0.08) * (1 - ramp(t, GULP - 0.08, GULP - 0.02))
	if chew > 0 then
		local s = math.sin((t - CRUNCH) / CHEW * math.pi)
		pose.Jaw += 0.42 * math.abs(s) * chew
		pose.HeadX += 5 * math.abs(s) * chew
		pose.HeadZ += 9 * math.sin((t - CRUNCH) / CHEW * math.pi / 2) * chew
		pose.Ears += 0.5 * math.abs(s) * chew
		c = 1
	end
	pose.Lids = c
	pose.TailY = 34 * math.sin(t * 24) * (bump(t, 0.2, 0.75) + ramp(t, DOWN, 1.2) * (1 - ramp(t, GULP - 0.1, GULP)))
	pose.Yaw = 5 * math.sin(t * 24) * bump(t, 0.3, 0.66) -- a anca vai junto
	-- treme, sobe e gira
	local shake = ramp(t, GULP + 0.02, B.Rise) * (1 - 0.7 * ramp(t, B.Rise + 0.1, B.Rise + 0.5))
	pose.X += 0.05 * shake * math.sin(t * 95)
	pose.HeadZ += 4 * shake * math.sin(t * 95 + 1)
	pose.TailY += 9 * shake * math.sin(t * 88)
	plant(level, pose, ramp(t, 0.06, 0.16) * (1 - ramp(t, 0.56, 0.62)) + ramp(t, DOWN - 0.05, DOWN) * (1 - ramp(t, B.Rise, B.Rise + 0.1)))
	pose.Aro = DogMoves.Aro(level, pose, t) * (if DogLook.Rigs[level].Aro and DogLook.Rigs[level].Aro.Spin then 1 + 5 * ramp(t, B.Rise, B.Born) else 1)
	local jump = ramp(t, 0.58, DOWN)
	local u = ramp(t, B.Rise + 0.02, B.Born)
	local scale = 1 - (1 - SMALL) * smooth(ramp(t, B.Born - 0.2, B.Born))
	local mid = middle(level)
	local y = 4 * HOP * jump * (1 - jump) + HIGH * smooth(u)
	local tilt = 9 * smooth(u) * (1 - ramp(t, B.Born - 0.3, B.Born)) -- como um pião
	local at = CFrame.new(0, y + mid, 0) * CFrame.Angles(0, math.rad(360 * TURNS * u ^ 2.4), 0) * CFrame.Angles(math.rad(tilt), 0, 0) * CFrame.new(0, -mid * scale, 0)
	return { At = at, Pose = pose, Scale = scale }
end

for level in DogLook.Rigs do
	local dog = old(level, B.Bite)
	MOUTHS[level] = dog.At * DogMoves.Mouth(level, DogMoves.Frames(level, dog.Pose)) * HELD
end

---------------------------------------------------------------------
-- O novo: cai, se olha, faz a pose dele e abana o rabo
---------------------------------------------------------------------

local LANDS: { [number]: { Key } } = {}

local function lands(level: number): { Key }
	if not LANDS[level] then
		local quiet = with({ HeadX = 8, Ears = 0.5, TailUp = 30, Jaw = 0.2, LLids = 1 })
		LANDS[level] = {
			{ B.Born, with({ HeadX = 14, Lids = 0, Ears = 1, Jaw = 0.2, TailUp = 40, FE = 44, FD = 50, TE = -46, TD = -42, Loose = 1 }) },
			{ B.Born + 0.2, with({ Pitch = 14, HeadX = 14, Lids = 0, Ears = 1, Jaw = 0.5, TailUp = 40, FE = 60, FD = 60, TE = -58, TD = -58, Loose = 1, Wing = 1 }) }, -- tchã!
			{ B.Land - 0.04, with({ Pitch = 3, HeadX = 4, Lids = 0.5, Ears = 1, Jaw = 0.3, TailUp = 20, FE = 16, FD = 10, TE = -14, TD = -8, Loose = 0.8, Wing = 1 }) },
			{ B.Land + 0.07, bow(level, 19, { HeadX = -6, Lids = 0.1, Ears = -1, TailUp = 40, Wing = 0.4 }) },
			{ B.Land + 0.19, with({ HeadX = 6, Ears = 1, TailUp = 24, Wing = 0.05, LLids = 1, RJaw = 0.2 }) },
			{ B.Land + 0.3, with({ HeadX = -6, HeadY = -44, HeadZ = 8, Ears = 1, Jaw = 0.3, TailUp = 24, LLids = 1, LY = 30, RY = -30, LJaw = 0.4 }) }, -- ué, sou eu?
			{ B.Land + 0.41, with({ HeadX = -4, HeadY = -40, HeadZ = 8, Ears = 1, Jaw = 0.36, TailUp = 24, LLids = 1, LY = 30, RY = -30, LJaw = 0.4 }) },
			{ B.Pose, quiet },
			{ DogChange.Length + 1, quiet },
		}
	end
	return LANDS[level]
end

type Extra = { Up: number?, Glow: Spark?, Ring: { Size: number, Alpha: number }? }
local STAMPS = { 0.27, 0.62 } -- as patadas do Carneiro
local FLAMES = { { 0.34, 0xFFDC4A }, { 0.56, 0xFFA31F }, { 0.75, 0xFF6A14 }, { 0.92, 0xD93A16 }, { 9, 0x6B5A62 } } -- { até este calor, cor }: a última é a fuligem
local SMOKE = 0xD2C7CC
local STAR, DROP, MOON, CRATER = 0xFFDC6B, 0xC4F3FF, 0xF6E7BE, 0xD9C48E

-- as poses de cada um: u = segundos desde Pose. Mudam a pose no lugar, jogam as faíscas em `out` e dizem o que mais aparece: Up = o quanto ele sai do chão,
-- a luz e o disco
local POSES: { [string]: (pose: DogMoves.Pose, u: number, level: number, out: { Spark }) -> Extra } = {}

-- os de sempre: dois latidos, e pronto
local function twice(pose: DogMoves.Pose, u: number): Extra
	local k = math.max(bump(u, 0, 0.24), bump(u, 0.36, 0.6))
	pose.Pitch, pose.HeadX, pose.Jaw, pose.Ears = 9 * k, 5 + 13 * k, math.max(pose.Jaw, 0.1 + 0.9 * k), 0.3 + 0.7 * k
	pose.FE, pose.FD, pose.TE, pose.TD = 5 + 17 * k, 5 + 12 * k, -6 * k, -6 * k
	pose.LJaw, pose.RJaw = 0.7 * bump(u, 0.12, 0.36), 0.2 + 0.8 * bump(u, 0.5, 0.74)
	return {}
end

-- o Cristal se sacode, como quem saiu do banho: voam gotas de luz
function POSES.Cristal(pose, u, level, out)
	local k = smooth(ramp(u, 0.12, 0.26)) * (1 - smooth(ramp(u, 0.74, 0.92)))
	local bark = bump(u, 0, 0.2)
	pose.Jaw, pose.HeadX = math.max(0.1 + 0.9 * bark, 0.25 * k), 6 + 12 * bark - 8 * k
	pose.Roll, pose.HeadZ, pose.HeadY = 13 * k * math.sin(u * 44), -24 * k * math.sin(u * 44 - 0.9), 9 * k * math.sin(u * 44 - 0.5)
	pose.Ears, pose.TailY, pose.Loose = 0.6 - 0.4 * k + k * math.sin(u * 44 - 1.6), 30 * k * math.sin(u * 44 - 2.2), 0.5 * k * math.sin(u * 44)
	pose.Lids = 1 - k
	for i = 1, 16 do
		local side = if i % 2 == 0 then 1 else -1
		local from = Vector3.new(0.7 * side, middle(level) + 0.5 + 0.7 * dice(i), 1.2 - 2.6 * dice(i + 20))
		local way = Vector3.new(side * (2.4 + 2.4 * dice(i + 40)), 1.2 + 2 * dice(i + 60), 1.6 * (dice(i + 80) - 0.6))
		toss(out, u - 0.2 - 0.033 * i, 0.5, from, way, 0.3, i % 4 > 1, if i % 3 == 0 then DROP else nil)
	end
	local wave = ramp(u, 0.78, 1.2)
	return { Glow = if wave > 0 and wave < 1 then { At = Vector3.new(0, middle(level), 0), Size = 3 + 3 * (1 - (1 - wave) ^ 2), Alpha = 0.26 * (1 - wave) } else nil }
end

-- o Anjo abre as asas e flutua um palmo, de olho fechado
function POSES.Anjo(pose, u, level, out)
	local k = smooth(ramp(u, 0, 0.26)) * (1 - smooth(ramp(u, 0.94, 1.16)))
	local flap = math.sin(u * 15 + 1)
	pose.Jaw, pose.HeadX = math.max(0.12 + 0.88 * bump(u, 0, 0.22), 0.1), 8 - 9 * k
	pose.Pitch, pose.Wing, pose.Lids = 17 * k, k * (0.8 + 0.2 * flap), 1 - k * smooth(ramp(u, 0.2, 0.34))
	pose.FE, pose.FD, pose.TE, pose.TD = 26 * k, 14 * k, -30 * k, -20 * k
	pose.Ears, pose.TailY = 0.4 + 0.4 * k * flap, 14 * math.sin(u * 7)
	for i = 1, 10 do -- um pó de luz cai das asas, balançando
		local s = u - 0.1 - 0.05 * i
		if s > 0 and s < 0.75 then
			local side = if i % 2 == 0 then 1 else -1
			local at = Vector3.new(side * (1 + 1.5 * dice(i)) + 0.16 * math.sin(s * 9 + i), middle(level) + 1.5 + 0.7 * dice(i + 10) - 1.7 * s, 0.5 * dice(i + 30))
			table.insert(out, { At = at, Size = 0.17, Alpha = math.min(1, s * 8) * (1 - s / 0.75), Extra = i % 4 > 1 })
		end
	end
	local lit = k * ramp(u, 0.25, 0.45)
	return { Up = k * (0.62 - 0.12 * flap), Ring = if lit > 0 then { Size = 4.2, Alpha = 0.3 * lit } else nil }
end

-- o Bafo de Fogo solta o bafo, leva um susto com o próprio fogo, tosse uma fumacinha e fica de língua de fora
local MUZZLES: { [number]: CFrame } = {}

function POSES.Dragao(pose, u, level, out)
	local function act(blow: number, scare: number, cough: number)
		pose.Pitch, pose.HeadX, pose.HeadY = -5 * blow + 9 * scare - 6 * cough, 8 - 12 * blow - 3 * scare - 20 * cough, -16 * math.max(scare, 0.6 * cough)
		pose.Jaw, pose.Lids = math.max(0.12, blow, 0.2 * scare, 0.8 * cough), 1 - 0.5 * blow * (1 - scare) - 0.95 * cough
		pose.Ears, pose.TailUp, pose.Wing = 0.4 - 1.3 * blow + 1.5 * scare, 30 + 16 * blow - 60 * scare, math.max(0.95 * blow, 0.8 * scare)
		pose.FE, pose.FD = 12 * blow + 24 * scare - 8 * cough, 18 * blow + 30 * scare - 8 * cough
		pose.TE, pose.TD = -12 * blow + 14 * scare, -16 * blow + 10 * scare
	end
	if not MUZZLES[level] then -- a boca de quem está soprando: o fogo que já saiu não anda com a cabeça
		act(1, 0, 0)
		MUZZLES[level] = DogMoves.Mouth(level, DogMoves.Frames(level, pose))
	end
	local scare = smooth(ramp(u, 0.4, 0.46)) * (1 - smooth(ramp(u, 0.62, 0.7)))
	local blow = smooth(ramp(u, 0, 0.06)) * (1 - smooth(ramp(u, 0.37, 0.43)))
	act(blow, scare, math.max(bump(u, 0.7, 0.84), 0.75 * bump(u, 0.84, 0.98)))
	pose.HeadZ = 2.4 * math.sin(u * 70) * blow
	local mouth = MUZZLES[level]
	for i = 1, 52 do -- em leque: miolo amarelo, em volta laranja, a ponta vermelha que escurece até virar fumaça
		local s = (u - 0.02 - 0.0067 * i) / (0.24 + 0.12 * dice(i))
		if s > 0 and s < 1 then
			local side, lift = 2 * dice(i + 60) - 1, 2 * dice(i + 9) - 1
			local heat = s + 0.34 * math.max(math.abs(side), math.abs(lift)) - 0.14
			local far = (1.5 + 1.4 * dice(i + 3)) * (1 - (1 - s) ^ 1.7)
			local at = mouth * CFrame.Angles(math.rad(6 + 15 * lift), math.rad(19 * side), 0) * CFrame.new(0, 0.05 + 0.5 * s * s, -far)
			local n = 1
			while heat > FLAMES[n][1] do
				n += 1
			end
			local size = 0.09 + (0.23 + 0.17 * dice(i + 5)) * math.sin(math.pi * s ^ 0.6)
			table.insert(out, { At = at.Position, Size = size, Alpha = 1, Color = FLAMES[n][2], Matte = n == #FLAMES, Extra = i % 2 == 0 })
		end
	end
	for i = 1, 7 do -- a tosse: umas bolotas de fumaça sobem e murcham
		local s = (u - 0.71 - 0.035 * i) / (0.33 + 0.1 * dice(i))
		if s > 0 and s < 1 then
			local at = mouth * CFrame.new(1.3 * (dice(i) - 0.5) * s, -0.1, -0.25 - (0.7 + 0.8 * dice(i + 7)) * (1 - (1 - s) ^ 2))
			local up, size = (1.1 + 0.6 * dice(i + 21)) * s ^ 1.3, 0.08 + (0.17 + 0.17 * dice(i + 5)) * math.sin(math.pi * s ^ 0.7)
			table.insert(out, { At = at.Position + Vector3.new(0, up, 0), Size = size, Alpha = 1, Color = SMOKE, Matte = true, Extra = i % 2 == 0 })
		end
	end
	return {
		Up = 0.3 * bump(u, 0.41, 0.62), -- o pulo do susto
		Glow = if blow > 0 then { At = (mouth * CFrame.new(0, 0.1, -0.9)).Position, Size = 0.3, Alpha = 0.1 * blow } else nil,
	}
end

-- o Carneiro bate a pata duas vezes, e o chão acende
function POSES.Carneiro(pose, u, level, out)
	local paw = DogLook.Rigs[level].Joints.PataFD
	local lift, hit, ring = 0, 0, nil
	for i, at in STAMPS do
		lift = math.max(lift, smooth(ramp(u, at - 0.27, at - 0.09)) * (1 - ramp(u, at - 0.06, at)))
		hit = math.max(hit, bump(u, at, at + 0.16))
		local wide = ramp(u, at, at + 0.42)
		if wide > 0 and wide < 1 then
			ring = { Size = 2.5 + (4 + 2 * i) * (1 - (1 - wide) ^ 2), Alpha = 0.6 * (1 - wide) }
		end
		for n = 1, 7 do
			local a = math.pi * 2 * (n + dice(i)) / 7
			toss(out, u - at, 0.42, Vector3.new(paw[1], 0.15, paw[3] - 0.2), Vector3.new(2.6 * math.cos(a), 2.6 + dice(n) * 1.4, 2.6 * math.sin(a)), 0.22, n % 2 == 0)
		end
	end
	local proud = smooth(ramp(u, 0.74, 0.95))
	pose.FD, pose.Pitch, pose.Roll = 66 * lift, 5 * lift - 2 * hit, 3 * lift
	pose.TE, pose.TD, pose.FE = -5 * lift, -5 * lift, -5 * lift
	pose.HeadX, pose.HeadZ = 4 + 8 * lift - 12 * hit + 12 * proud, 4 * hit
	pose.Jaw, pose.Lids, pose.Ears = math.max(0.06, 0.9 * bump(u, 0, 0.22), 0.5 * hit), 0.6 - 0.45 * hit + 0.4 * proud, 0.4 * lift - 0.8 * hit
	return { Up = 0.1 * hit, Ring = ring } -- a pancada levanta ele do chão
end

-- o Galáxia senta e uiva para a lua; a lua sai da boca dele, com umas estrelas em volta
function POSES.Galaxia(pose, u, level, out)
	local k = smooth(ramp(u, 0, 0.16)) * (1 - smooth(ramp(u, 0.98, 1.16)))
	pose.Pitch, pose.HeadX, pose.HeadZ = 22 * k, 8 + 26 * k, 3 * k * math.sin(u * 9)
	pose.Jaw, pose.Lids, pose.Ears = math.max(0.12, k * (0.55 + 0.06 * math.sin(u * 40))), 1 - k, 0.5 - 1.2 * k
	local hind = (bend(level, "PataTE", span(level, 22)) - 22) * k -- sentado: as de trás debaixo dele, as da frente retas
	pose.TailUp, pose.TE, pose.TD, pose.FE, pose.FD = 30 + 12 * k, hind, hind, -22 * k, -22 * k
	local grow, gone = 1 - (1 - ramp(u, 0.1, 0.55)) ^ 3, ramp(u, 0.94, 1.08)
	if grow <= 0 or gone >= 1 then
		return {}
	end
	local mouth = DogMoves.Mouth(level, DogMoves.Frames(level, pose))
	local moon = (mouth * CFrame.new(0, 0.2, -0.3 - 0.8 * grow)).Position + Vector3.new(0, 0.3 * grow, 0)
	local size = 0.95 * grow * (1 - smooth(gone))
	table.insert(out, { At = moon, Size = size, Alpha = 1, Color = MOON, Matte = true })
	for i, hole in { { 0.24, 0.2, -0.36, 0.3 }, { -0.12, -0.02, -0.44, 0.22 }, { 0.3, -0.2, -0.3, 0.16 }, { 0.02, 0.32, -0.33, 0.14 } } do -- as crateras
		table.insert(out, { At = moon + Vector3.new(hole[1], hole[2], hole[3]) * size, Size = hole[4] * size, Alpha = 1, Color = CRATER, Matte = true, Extra = i > 2 })
	end
	for i = 1, 7 do
		local a, far = math.pi * 2 * i / 7 + u * 2.6, (0.62 + 0.4 * dice(i)) * grow * (1 + 1.6 * gone)
		local twinkle = 0.6 + 0.4 * math.sin(u * 17 + i * 2)
		local at = moon + Vector3.new(far * math.cos(a), far * math.sin(a), 0.3 * math.sin(a * 2))
		table.insert(out, { At = at, Size = 0.16 * grow * twinkle, Alpha = 1 - gone, Color = STAR, Extra = i % 2 == 0 })
	end
	return { Glow = { At = moon, Size = size * 1.5, Alpha = 0.2 * grow * (1 - gone) } }
end

local function new(level: number, t: number, out: { Spark }): (Dog, Extra)
	local rig = DogLook.Rigs[level]
	local u = t - B.Pose
	local pose = along(lands(level), t)
	local more: Extra = {}
	if u >= 0 then
		-- abanando o rabo, a anca vai junto e a língua não para
		local glad, s = smooth(ramp(u, 0, 0.3)), math.sin(t * 19)
		pose.TailY, pose.Yaw = 36 * s * glad, 4 * s * glad
		pose.Jaw, pose.HeadZ, pose.HeadY = 0.34 + 0.16 * math.abs(math.sin(t * 11)), 6 * math.sin(t * 6), -17 * glad -- olhando para a câmera
		local own = with({}, pose)
		more = (POSES[rig.Kind] or twice)(own, u, level, out)
		pose = DogMoves.Mix(own, pose, smooth(ramp(u, 1.02, 1.22)))
	end
	plant(level, pose, ramp(t, B.Land - 0.04, B.Land))
	pose.Y += 0.05 * math.abs(math.sin(t * 19)) * ramp(u, 1.22, 1.3)
	pose.Aro = DogMoves.Aro(level, pose, t)
	if rig.Aro then
		if rig.Aro.Spin then
			pose.Aro = (pose.Aro + 620 * (1 - math.exp(-1.9 * (t - B.Born)))) % 360 -- o anel nasce girando rápido e vai acalmando
		else
			pose.Aro += 24 * math.sin((t - B.Land) * 19) * math.exp(-4.5 * math.max(0, t - B.Land)) * ramp(t, B.Land, B.Land + 0.05) -- a auréola quica
		end
	end
	local v = ramp(t, B.Born + 0.08, B.Land)
	local puff = ramp(t, B.Born, B.Born + 0.34)
	local scale = if puff < 1 then SMALL + (1 - SMALL) * smooth(math.min(1, puff * 1.8)) + 0.1 * bump(puff, 0.3, 1) else 1
	local mid = middle(level)
	local y = HIGH * (1 - v * v) + (more.Up or 0)
	local at = CFrame.new(0, y + mid, 0) * CFrame.Angles(0, math.rad(-540 * (1 - ramp(t, B.Born, B.Land)) ^ 1.7), 0) * CFrame.new(0, -mid * (if v < 1 then scale else 1), 0)
	return { At = at, Pose = pose, Scale = scale }, more
end

---------------------------------------------------------------------
-- A cena
---------------------------------------------------------------------

-- o clarão cobre os dois, encolhidos
local function cover(from: number, to: number): number
	local size = 0
	for _, level in { from, to } do
		local box = DogLook.Rigs[level].Box
		size = math.max(size, 0.88 * math.sqrt(box[1] ^ 2 + box[2] ^ 2 + box[3] ^ 2))
	end
	return size
end

function DogChange.At(from: number, to: number, t: number): Row
	local sparks: { Spark } = {}
	local row: Row = { Sparks = sparks }
	if t < B.Born then
		local dog = old(from, t)
		row.Old = dog
		if t < B.Bite then
			row.Biscuit = lob(MOUTHS[from], t)
		elseif t < CRUNCH then
			local inside = smooth(ramp(t, CRUNCH - 0.09, CRUNCH)) -- escorrega para dentro da boca
			row.Biscuit = dog.At * DogMoves.Mouth(from, DogMoves.Frames(from, dog.Pose)) * CFrame.new(0, 0, 0.75 * inside) * CFrame.Angles(0, math.rad(80 * inside), 0) * HELD
		end
		for i = 1, 8 do -- as migalhas da mordida
			local way = Vector3.new(3.6 * (dice(i) - 0.5), 1 + 2.2 * dice(i + 10), -0.6 - 1.6 * dice(i + 20))
			toss(sparks, t - B.Bite, 0.55, MOUTHS[from].Position, way, 0.17, i % 2 == 0, if i % 3 == 0 then ICING else CRUMB, true)
		end
		if t > CRUNCH and t < GULP + 0.4 then -- e as de quem mastiga de boca cheia
			local mouth = (dog.At * DogMoves.Mouth(from, DogMoves.Frames(from, dog.Pose))).Position
			for i = 1, 8 do
				local way = Vector3.new(3 * (dice(i + 30) - 0.5), 0.6 + 1.4 * dice(i + 40), -0.4 - dice(i + 50))
				toss(sparks, t - CRUNCH - 0.05 * i, 0.4, mouth, way, 0.13, i % 2 == 0, CRUMB, true)
			end
		end
		-- a luz nasce na barriga dele e cresce até cobrir tudo
		local grow, last = ramp(t, GULP, B.Born - 0.16), smooth(ramp(t, B.Born - 0.16, B.Born - 0.02))
		if grow > 0 then
			local full = cover(from, to)
			local size = 0.6 + (full * 0.78 - 0.6) * smooth(grow)
			row.Glow = { At = Vector3.new(0, dog.At.Position.Y + middle(from) * dog.Scale, 0), Size = size + (full - size) * last, Alpha = (0.08 + 0.18 * grow + 0.04 * math.sin(t * 40)) * (1 - last) + last }
		end
		local lit = smooth(ramp(t, B.Rise, B.Rise + 0.4))
		if lit > 0 then
			row.Ring = { Size = 1.5 + 2.7 * lit, Alpha = 0.4 * lit }
			local u, close = ramp(t, B.Rise, B.Born), smooth(ramp(t, B.Born - 0.24, B.Born))
			for i = 1, 12 do -- as faíscas sobem em caracol em volta dele e, no fim, correm para dentro da luz
				local h = (i / 12 + 1.1 * u) % 1
				local a = i * 2.4 + math.pi * 2 * (u + 2.2 * u * u)
				local far, high = (1.6 + 0.9 * dice(i)) * (1 - close), h * (HIGH * smooth(u) + 2.6) + 0.15
				high += (dog.At.Position.Y + middle(from) - high) * close
				local shine = math.sin(math.pi * h)
				table.insert(sparks, { At = Vector3.new(far * math.cos(a), high, far * math.sin(a)), Size = 0.1 + 0.16 * shine, Alpha = lit * shine, Extra = i % 2 == 0 })
			end
		end
		return row
	end
	local dog, more = new(to, t, sparks)
	row.New, row.Glow, row.Ring = dog, more.Glow, more.Ring
	local fade, wide = ramp(t, B.Born + 0.09, B.Born + 0.46), 1 - (1 - ramp(t, B.Land, B.Land + 0.75)) ^ 3
	if fade < 1 then
		local at, size = Vector3.new(0, HIGH + middle(to), 0), cover(from, to) * (1 + 0.5 * smooth(ramp(t, B.Born, B.Born + 0.46)))
		row.Glow = { At = at, Size = size, Alpha = (1 - fade) ^ 1.4 }
		for i, halo in { { 1.28, 0.3 }, { 1.62, 0.16 } } do -- a luz em volta do clarão
			table.insert(sparks, { At = at, Size = size * halo[1], Alpha = halo[2] * (1 - fade) ^ 1.4, Extra = i > 1 })
		end
	end
	for i = 1, 18 do -- o clarão estoura para todos os lados
		local y = 1 - 2 * (i - 0.5) / 18
		local flat, a = math.sqrt(1 - y * y), i * 2.4
		local way = Vector3.new(flat * math.cos(a), y + 0.35, flat * math.sin(a)) * (6 + 3.5 * dice(i))
		toss(sparks, t - B.Born, 0.85, Vector3.new(0, HIGH + middle(to), 0), way, 0.34, i % 2 == 0)
	end
	if t < B.Land then
		row.Ring = { Size = 4.2, Alpha = 0.4 }
	elseif wide < 1 then
		row.Ring = { Size = 4.2 + 7.3 * wide, Alpha = 0.62 * (1 - ramp(t, B.Land, B.Land + 0.75)) ^ 1.6 }
	end
	return row
end

-- a câmera: { segundo, olho, alvo, lente }, para um cachorro do tamanho do Caramelo; ela anda e olha de uma linha à outra
local CAM: { { any } } = {
	{ 0, Vector3.new(4.3, 2, -7.8), Vector3.new(-0.7, 1.75, -1.5), 48 },
	{ B.Bite, Vector3.new(3.6, 1.5, -6.9), Vector3.new(0, 2.2, -0.6), 46 },
	{ DOWN + 0.1, Vector3.new(2.7, 1.6, -5.7), Vector3.new(0, 1.45, -0.8), 42 },
	{ GULP, Vector3.new(2.1, 1.6, -5), Vector3.new(0, 1.45, -0.9), 40 }, -- de perto, mastigando
	{ B.Rise + 0.45, Vector3.new(3.2, 1, -7.8), Vector3.new(0, 2, 0), 50 },
	{ B.Born, Vector3.new(3.6, 1, -8.6), Vector3.new(0, 3.3, 0), 52 },
	{ B.Land, Vector3.new(3.2, 1.1, -7.8), Vector3.new(0, 1.6, 0), 50 },
	{ B.Pose, Vector3.new(2.7, 1.2, -6.7), Vector3.new(0, 1.55, -0.3), 47 },
	{ DogChange.Length, Vector3.new(2.3, 1.35, -6.1), Vector3.new(0, 1.5, -0.3), 45 },
}

function DogChange.Cam(from: number, to: number, t: number): (Vector3, Vector3, number)
	local k = math.clamp(math.max(DogLook.Rigs[from].Box[2], DogLook.Rigs[to].Box[2]) / 2.7, 1, 1.5) ^ 0.7
	local eye, look, lens = CAM[1][2], CAM[1][3], CAM[1][4]
	for i = #CAM - 1, 1, -1 do
		local a, b = CAM[i], CAM[i + 1]
		if t >= a[1] then
			local u = smooth(ramp(t, a[1], b[1]))
			eye, look, lens = a[2]:Lerp(b[2], u), a[3]:Lerp(b[3], u), a[4] + (b[4] - a[4]) * u
			break
		end
	end
	local shake = 0
	for _, hit in { { B.Born, 0.16 }, { B.Land, 0.22 } } do
		shake += if t >= hit[1] then hit[2] * math.exp(-9 * (t - hit[1])) else 0
	end
	return eye * k + Vector3.new(shake * math.sin(t * 91), shake * math.sin(t * 77), 0), look * k, lens
end

local GOLD, BAKED = 0xFFC634, 0xD9821C

local function ball(color: number, at: { number }, size: { number }): any
	return { Label = "Biscoito", Shape = "Ball", Color = color, At = at, Size = size, Turn = { 0, 0, 0 } }
end

local LOOKS: { [string]: { any } } = {
	BiscoitoOuro = {
		ball(GOLD, { -0.43, 0.2, 0 }, { 0.5, 0.5, 0.42 }), ball(GOLD, { -0.43, -0.2, 0 }, { 0.5, 0.5, 0.42 }),
		ball(GOLD, { 0.43, 0.2, 0 }, { 0.5, 0.5, 0.42 }), ball(GOLD, { 0.43, -0.2, 0 }, { 0.5, 0.5, 0.42 }),
		ball(BAKED, { 0, 0, 0 }, { 1.1, 0.54, 0.38 }), ball(ICING, { 0, 0, 0 }, { 0.4, 0.4, 0.54 }),
	},
}

function DogChange.Get(name: string): { any }?
	return LOOKS[name]
end

return DogChange
