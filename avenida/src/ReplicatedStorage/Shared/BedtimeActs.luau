--[[
	BedtimeActs (ModuleScript em ReplicatedStorage > Shared): a cena do BOA NOITE, LADRÃO em contas: o corpo, a câmera, a luz, o ronco e a nota que ele sopra. Puro, só com
	CFrame e Vector3 (o Lune testa, e o tools/preview/boanoite fotografa). Quem desenha é o StarterPlayerScripts/BedtimeScene.
	Tudo no quadro da cama: a origem no piso, no meio do monte; X para a direita de quem entra no salão, Z para a porta (a câmera), Y para cima. Ele deita atravessado: a
	cabeça para -X, os pés para +X. Tempos em segundos desde que o salão apareceu.
	  BedtimeActs.Total                          quanto dura; daí em diante é o descanso, com o cartão na tela
	  BedtimeActs.Body(t, cama, alto) -> (raiz, pose)     onde fica a HumanoidRootPart, e as juntas em graus (SceneKit.Rad). cama = a escala do monte; alto = a do boneco
	  BedtimeActs.Wear(quem, t) -> CFrame        a touca e o tapa-olho, no quadro da cabeça de tamanho 1,2
	  BedtimeActs.Sack(cama), Cover(t, cama)   o saco que vira travesseiro, e a coberta
	  BedtimeActs.Mouth                          a boca, no quadro da cabeça de tamanho 1,2: em cima dela fica a nota
	  BedtimeActs.Bill(t) -> (altura, tombo)     a nota, que sobe quando ele ronca
	  BedtimeActs.Snores(a, b) -> bool           um ronco começa entre os instantes a e b?
	  BedtimeActs.Dim(t) -> 0 a 1                o quanto o salão já apagou, em partes do Book.Dim
	  BedtimeActs.Camera(t, tela, calma?) -> (CFrame, lente)       tela = largura / altura. O fim é o Rest
	  BedtimeActs.Rest(tela) -> (CFrame, lente)  o enquadramento do descanso: a cama livre do cartão (à esquerda com a tela deitada; em cima, com ela em pé)
]]
local Book = require(script.Parent.BedtimeBook)
local OpeningRules = require(script.Parent.OpeningRules)

local BedtimeActs = {}

local LIE = 1.02 -- a altura da marca do corpo no modelo CamaGrana (art/blender/BoaNoite.py)
local FALL, DOWN = 3.2, 3.72 -- quando ele se joga para trás, e quando bate
BedtimeActs.Pillow = 1.35 -- vezes o modelo Malote
local TURN = 70 -- (graus) o quanto a ponta da touca roda para a frente
local BREATH = 3.4 -- de um ronco ao outro
BedtimeActs.Total = 10.5
BedtimeActs.Mouth = CFrame.new(0, -0.32, -0.68)
BedtimeActs.Lie, BedtimeActs.Fall, BedtimeActs.Down, BedtimeActs.Breath = LIE, FALL, DOWN, BREATH

type Pose = { [string]: { number } }

-- sentado, espreguiçando (os braços para o alto, a cabeça para trás) e deitado, com uma mão na barriga e a outra atrás da cabeça
local SIT: Pose = {
	Waist = { -6, 0, 0 }, Neck = { 4, 0, 0 }, RightHip = { 76, 0, 5 }, LeftHip = { 78, 0, -5 }, RightKnee = { -4, 0, 0 }, LeftKnee = { -8, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
	RightShoulder = { 34, 0, 12 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { 30, 0, -12 }, LeftElbow = { 40, 0, 0 },
}
local YAWN: Pose = {
	Waist = { 10, 0, 6 }, Neck = { 24, 0, -8 }, RightHip = { 74, 0, 5 }, LeftHip = { 76, 0, -5 }, RightKnee = { -4, 0, 0 }, LeftKnee = { -8, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
	RightShoulder = { 168, 0, 26 }, RightElbow = { 26, 0, 0 }, LeftShoulder = { 160, 0, -30 }, LeftElbow = { 48, 0, 0 },
}
local SLEEP: Pose = {
	Waist = { -2, 0, 0 }, Neck = { -4, -40, 4 }, RightHip = { 6, 0, 8 }, LeftHip = { 10, 0, -8 }, RightKnee = { -6, 0, 0 }, LeftKnee = { -10, 0, 0 }, RightAnkle = { 6, 0, 0 }, LeftAnkle = { 6, 0, 0 },
	RightShoulder = { 33, 54, -40 }, RightElbow = { 55, 0, 0 }, LeftShoulder = { 137, -53, -38 }, LeftElbow = { 101, 0, 0 },
}

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function mix(a: Pose, b: Pose, k: number): Pose
	local out = {}
	for joint, v in a do
		local w = b[joint]
		out[joint] = { v[1] + (w[1] - v[1]) * k, v[2] + (w[2] - v[2]) * k, v[3] + (w[3] - v[3]) * k }
	end
	return out
end

-- o peito: 0 = vazio, 1 = cheio. Enche devagar, e sai no ronco
local function chest(t: number): number
	local u = ((t - DOWN) % BREATH) / BREATH
	return if u < 0.55 then smooth(u / 0.55) else 1 - smooth((u - 0.55) / 0.45)
end

function BedtimeActs.Body(t: number, bed: number, tall: number): (CFrame, Pose)
	local yawn = smooth((t - 0.5) / 0.8) * (1 - smooth((t - 2.6) / 0.6))
	local back = math.clamp((t - FALL) / (DOWN - FALL), 0, 1) ^ 2 -- cai cada vez mais depressa
	local hit = math.max(0, t - DOWN)
	local bounce = if t > DOWN then math.sin(math.min(hit / 0.5, 1) * math.pi) * 0.16 * math.exp(-hit * 1.6) else 0
	local pose = mix(mix(SIT, YAWN, yawn), SLEEP, smooth((t - FALL + 0.1) / (DOWN - FALL + 0.25)))
	local air = if t > DOWN then chest(t) else 0
	pose.Waist[1] += 2.5 * air
	pose.Neck[1] += 3 * air
	-- em pé ele olharia para os pés (+X); `lean` graus para trás, e um tiquinho virado para a câmera
	local lean, roll = 6 + 4 * yawn + (70 - 6 - 4 * yawn) * back, 17 * back
	local hips = CFrame.new(0.55, LIE * bed + (0.42 + 0.06 * back) * tall + bounce + 0.03 * air, 0.05)
	return hips * CFrame.Angles(math.rad(roll), 0, 0) * CFrame.Angles(0, math.rad(-90), 0) * CFrame.Angles(math.rad(lean), 0, 0) * CFrame.new(0, tall, 0), pose
end

-- no quadro da cabeça do R15 padrão (1,2 de lado, a frente é -Z)
-- a ponta da touca cai do lado e, quando ele se joga para trás, voa para a frente e fica em cima da testa: é onde a câmera vê o pompom
function BedtimeActs.Wear(what: string, t: number): CFrame
	if what ~= "ToucaDormir" then
		return CFrame.new(0, 0.12, -0.63)
	end
	local swing = smooth((t - FALL - 0.1) / 0.7)
	return CFrame.new(0, 0.42, 0.02) * CFrame.Angles(math.rad(10), math.rad(TURN * swing), 0)
end

function BedtimeActs.Sack(bed: number): CFrame
	return CFrame.new(-2.5, LIE * bed + 0.46, 0.28) * CFrame.Angles(math.rad(82), 0, 0) * CFrame.Angles(0, math.rad(-14), 0)
end

function BedtimeActs.Cover(t: number, bed: number): CFrame
	local hit = math.max(0, t - DOWN)
	local bounce = if t > DOWN then math.sin(math.min(hit / 0.55, 1) * math.pi) * 0.12 * math.exp(-hit * 1.6) else 0
	return CFrame.new(0.35, LIE * bed - 0.04 + bounce + (if t > DOWN then 0.02 * chest(t) else 0), 0.05)
end

function BedtimeActs.Bill(t: number): (number, number)
	if t < DOWN + 0.6 then
		return 0, 0
	end
	local u = ((t - DOWN) % BREATH) / BREATH
	local up = if u < 0.55 then 0 else math.sin((u - 0.55) / 0.45 * math.pi) ^ 0.8
	return 0.75 * up, 16 * math.sin(t * 5.2) * up
end

function BedtimeActs.Snores(a: number, b: number): boolean
	local from, to = (a - DOWN) / BREATH - 0.55, (b - DOWN) / BREATH - 0.55
	return b > DOWN + BREATH * 0.5 and math.floor(to) > math.floor(from)
end

function BedtimeActs.Dim(t: number): number
	return smooth(t / Book.Dark)
end

-- { segundo, olho x, y, z, alvo x, y, z, lente, tombo }: do salão inteiro, com o cofre atrás, até o rosto dele, e de volta
local KEYS = {
	{ 0, { 9.5, 8.2, 14.5 }, { 0.2, 3.4, -4 }, 56, 0 },
	{ 3.0, { 5.2, 5.4, 11.2 }, { -0.4, 2.7, -1 }, 50, 0 },
	{ 4.2, { 3.0, 4.6, 9.4 }, { -0.9, 2.0, 0 }, 47, 0 },
	{ 7.4, { -1.2, 4.3, 6.6 }, { -1.9, 2.0, 0 }, 41, 0 },
	{ 8.3, { -1.35, 4.35, 6.5 }, { -1.9, 2.0, 0 }, 41, 0 },
}

function BedtimeActs.Rest(aspect: number): (CFrame, number)
	local wide = aspect > 1
	local lens = if wide then 42 else 58
	local tall = math.tan(math.rad(lens / 2))
	-- a cama (uns 9 studs) cabe na parte livre da tela
	local share = if wide then 0.5 else 0.98
	local far = math.clamp(9.4 / (share * 2 * tall * aspect), 10, 17)
	local middle = Vector3.new(-0.1, 1.75, 0)
	local eye = middle + Vector3.new(0.12, 0.33, 0.93).Unit * far
	local at = CFrame.lookAt(eye, middle)
	local side = if wide then math.atan((0.5 - 0.285) * 2 * tall * aspect) else 0
	local down = if wide then math.atan(-0.1 * tall) else math.atan((0.5 - 0.235) * 2 * tall)
	return at * CFrame.Angles(0, -side, 0) * CFrame.Angles(-down, 0, 0), lens
end

function BedtimeActs.Camera(t: number, aspect: number, still: boolean?): (CFrame, number)
	local rest, lens = BedtimeActs.Rest(aspect)
	if still then
		return rest, lens
	end
	local last = KEYS[#KEYS][1]
	-- parada, ela respira junto
	local sway = smooth((t - BedtimeActs.Total) / 2)
	local quiet = rest * CFrame.new(math.sin((t - BedtimeActs.Total) * 0.35) * 0.18 * sway, math.sin((t - BedtimeActs.Total) * 0.27) * 0.1 * sway, 0)
	if t >= BedtimeActs.Total then
		return quiet, lens
	end
	local from, to, fov = OpeningRules.Camera({ Camera = KEYS }, math.min(t, last))
	local film = CFrame.lookAt(Vector3.new(from[1], from[2], from[3]), Vector3.new(to[1], to[2], to[3]))
	fov = OpeningRules.Fov(fov, aspect)
	local k = smooth((t - last) / (BedtimeActs.Total - last))
	return film:Lerp(rest, k), fov + (lens - fov) * k
end

return BedtimeActs
