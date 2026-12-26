--[[
	TossActs: o segurança da casa pôs o ladrão para fora (Config.HomeGuards.Toss). Puro: só CFrame e Vector3 (o Lune testa com o @lune/roblox); quem
	desenha: HomeToss. Dois tempos:
	  dentro (o golpe foi dado; faltam Toss.At segundos)   a câmera no chão, do lado de quem caiu, olhando para cima: o segurança enche a tela
	  fora (o servidor já pôs a pessoa na calçada)         a porta escancara, a pessoa sai voando por cima do portão, bate, quica e fica tonta
	O quadro de fora é o do terreno (X = tangente, Z = para a rua, Y do chão). Os segundos começam na hora em que ela sai.
	  • TossActs.Inside(t, caiu, guarda, altura) -> (olho, alvo, lente)      pontos no mundo
	  • TossActs.Body(t) -> (CFrame da cintura, { junta = { x, y, z } em graus }, peso)     peso 1 = a cena manda; cai para 0 quando ela fica no chão
	  • TossActs.Cam(t) -> (olho, alvo, lente)
	  • TossActs.Beats = as horas da porta, da pancada no chão, do quique, do segurança limpando as mãos e da porta batendo; TossActs.Length
]]

local Config = require(script.Parent.Config)

local TossActs = {}

local T = Config.HomeGuards.Toss
local HIT = T.Fly * 0.8 -- a primeira batida no chão; daí até T.Fly, o quique

TossActs.Beats = { Out = 0.1, Hit = HIT, Rest = T.Fly, Dust = HIT - 0.05, Slam = T.Fly + 0.75 }
TossActs.Length = T.Fly + 1.05
TossActs.Door = { 0, 4.1, -1.2 } -- de onde ela sai: o meio da porta da rua

local TURNS = 2.25 -- cambalhotas no ar: termina deitada

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function spot(t: number): Vector3
	local door, x, z = TossActs.Door, T.To[1], T.To[2]
	if t < HIT then
		local u = ramp(t, 0, HIT)
		local g = 2 * u * u / (1 + u) -- sai rente ao chão da varanda (o telhadinho dela vai até Z 3,4) e só depois sobe
		return Vector3.new(door[1] + (x - door[1]) * u, door[2] + (1.1 - door[2]) * u + 4 * T.High * g * (1 - g), door[3] + (z - 2.4 - door[3]) * u)
	end
	local u = ramp(t, HIT, T.Fly)
	return Vector3.new(x, 1.1 - 0.35 * u + 4 * 1.9 * u * (1 - u), z - 2.4 + 2.4 * u) -- termina com as costas no chão
end

-- no chão, de barriga para cima: braços e pernas abertos
local FLAT = {
	RightShoulder = { 8, 0, 74 }, LeftShoulder = { 8, 0, -66 }, RightElbow = { 22, 0, 0 }, LeftElbow = { 8, 0, 0 }, RightHip = { 4, 0, 20 }, LeftHip = { 34, 0, -14 }, LeftKnee = { -62, 0, 0 },
	RightKnee = { -4, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 6, 14, 0 },
}

function TossActs.Body(t: number): (CFrame, { [string]: { number } }, number)
	local at = spot(math.clamp(t, 0, T.Fly))
	local fly, hop = ramp(t, 0, HIT), smooth(ramp(t, HIT, T.Fly))
	-- de frente para a rua, dando cambalhotas; no quique, vira de barriga para cima e atravessado na calçada
	local turn = CFrame.Angles(0, math.pi - math.pi / 2 * hop, 0) * CFrame.Angles(-math.rad(30 + (360 * TURNS - 30) * fly), 0, 0) * CFrame.Angles(0, math.pi * hop, 0)
	local s, c = math.sin(t * 24), math.cos(t * 24)
	local loose = 1 - smooth(ramp(t, T.Fly - 0.1, T.Fly + 0.2))
	local pose: { [string]: { number } } = {
		Waist = { 12 * s, 0, 0 }, Neck = { 16 * c, 0, 8 * s },
		RightShoulder = { 118 + 46 * s, 0, 46 }, LeftShoulder = { 118 - 46 * s, 0, -46 }, RightElbow = { 24 + 20 * c, 0, 0 }, LeftElbow = { 24 - 20 * c, 0, 0 },
		RightHip = { 34 + 50 * c, 0, 8 }, LeftHip = { 34 - 50 * c, 0, -8 }, RightKnee = { -(46 + 34 * s), 0, 0 }, LeftKnee = { -(46 - 34 * s), 0, 0 },
	}
	for joint, v in pose do
		for i = 1, 3 do
			v[i] = v[i] * loose + FLAT[joint][i] * (1 - loose)
		end
	end
	-- a perna que ficou no ar cai por último, com um quique; o peito sobe e desce e a cabeça tomba
	local fall, still = ramp(t, T.Fly + 0.3, T.Fly + 0.44) ^ 2, 1 - loose
	local kick = 7 * math.sin(math.pi * ramp(t, T.Fly + 0.44, T.Fly + 0.58))
	pose.LeftHip[1] -= 30 * fall * still - kick
	pose.LeftKnee[1] += 56 * fall * still
	pose.Waist[1] += 2.5 * math.sin((t - T.Fly) * 7) * still
	pose.Neck[2] -= 34 * smooth(ramp(t, T.Fly + 0.2, T.Fly + 0.7))
	return CFrame.new(at) * turn, pose, 1 - smooth(ramp(t, T.Fly + 0.55, TossActs.Length - 0.05))
end

-- tall = a altura do segurança (studs)
function TossActs.Inside(t: number, fallen: Vector3, guard: Vector3, tall: number): (Vector3, Vector3, number)
	local way = Vector3.new(fallen.X - guard.X, 0, fallen.Z - guard.Z)
	way = if way.Magnitude > 0.5 then way.Unit else Vector3.new(0, 0, 1)
	local side = Vector3.new(-way.Z, 0, way.X)
	local u = smooth(ramp(t, 0, T.At))
	local eye = Vector3.new(guard.X, guard.Y, guard.Z) + way * (7.4 - 2 * u) + side * (2.4 - 0.9 * u) + Vector3.new(0, 1.75 + 0.1 * u, 0)
	return eye, guard + Vector3.new(0, tall * (0.6 + 0.12 * u), 0), 62 - 8 * u
end

function TossActs.Cam(t: number): (Vector3, Vector3, number)
	local body = spot(math.clamp(t, 0, T.Fly))
	local follow = smooth(ramp(t, 0.05, 0.3))
	local down = smooth(ramp(t, HIT * 0.62, T.Fly + 0.3))
	local x, z = T.To[1], T.To[2]
	-- da rua, por cima do muro: a porta escancarando; ele vem crescendo na direção da câmera, que desce junto. No fim, ele no chão e a porta lá atrás
	local eye = Vector3.new(x + 8, 15.5, z + 9.5):Lerp(Vector3.new(x + 2.8, 4.6, z + 9), down)
	local look = Vector3.new(0, 4.4, -2):Lerp(body, follow):Lerp(Vector3.new(x + 0.4, 1.9, z - 0.6), smooth(ramp(t, HIT, T.Fly + 0.35)))
	local shake = if t >= HIT then 0.45 * math.exp(-8 * (t - HIT)) else 0
	-- a lente aperta quando ele está longe e abre quando chega perto: ele ocupa sempre o mesmo tanto da tela
	local lens = math.clamp(math.deg(2 * math.atan(6.4 / math.max(1, (body - eye).Magnitude))), 19, 50)
	return eye + Vector3.new(shake * math.sin(t * 83), shake * math.sin(t * 97), 0), look, 25 + (lens - 25) * follow
end

return TossActs
