--[[
	TossActs: o segurança da casa pôs o ladrão para fora (Config.HomeGuards.Toss). Puro: só CFrame e Vector3 (o Lune testa com o @lune/roblox); quem
	desenha: HomeToss. Dois tempos:
	  dentro (o golpe foi dado; faltam Toss.At segundos)   a câmera no chão, do lado de quem caiu, olhando para cima: o segurança enche a tela
	  fora (o servidor já pôs a pessoa na calçada)         a porta escancara, a pessoa sai voando por cima do portão, bate, quica e fica tonta
	O quadro de fora é o do terreno (X = tangente, Z = para a rua, Y do chão). Os segundos começam na hora em que ela sai.
	  • TossActs.Inside(t, caiu, guarda, altura) -> (olho, alvo, lente)      pontos no mundo
	  • TossActs.Body(t) -> (CFrame da cintura, { junta = { x, y, z } em graus }, peso)     peso 1 = a cena manda; cai para 0 quando ela fica no chão
	  • TossActs.Cam(t) -> (olho, alvo, lente)
	  • TossActs.Beats = as horas da porta, da pancada no chão, do quique e da porta batendo; TossActs.Length
]]

local Config = require(script.Parent.Config)

local TossActs = {}

local T = Config.HomeGuards.Toss
local HIT = T.Fly * 0.8 -- a primeira batida no chão; daí até T.Fly, o quique

TossActs.Beats = { Out = 0.1, Hit = HIT, Rest = T.Fly, Dust = T.Fly + 0.15, Slam = T.Fly + 0.75 }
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
		return Vector3.new(door[1] + (x - door[1]) * u, door[2] + (1.1 - door[2]) * u + 4 * T.High * u * (1 - u), door[3] + (z - 2.4 - door[3]) * u)
	end
	local u = ramp(t, HIT, T.Fly)
	return Vector3.new(x, 1.1 + 4 * 1.9 * u * (1 - u), z - 2.4 + 2.4 * u)
end

function TossActs.Body(t: number): (CFrame, { [string]: { number } }, number)
	local at = spot(math.clamp(t, 0, T.Fly))
	local fly, hop = ramp(t, 0, HIT), smooth(ramp(t, HIT, T.Fly))
	-- de frente para a rua, dando cambalhotas; no quique, vira de barriga para cima
	local turn = CFrame.Angles(0, math.pi, 0) * CFrame.Angles(-math.rad(30 + (360 * TURNS - 30) * fly), 0, 0) * CFrame.Angles(0, math.pi * hop, 0)
	local s, c = math.sin(t * 24), math.cos(t * 24)
	local loose = 1 - smooth(ramp(t, T.Fly - 0.1, T.Fly + 0.2))
	local pose = {
		Waist = { 12 * s * loose, 0, 0 }, Neck = { 16 * c * loose, 0, 8 * s * loose },
		RightShoulder = { (118 + 46 * s) * loose, 0, 20 + 26 * loose }, LeftShoulder = { (118 - 46 * s) * loose, 0, -20 - 26 * loose },
		RightElbow = { (24 + 20 * c) * loose, 0, 0 }, LeftElbow = { (24 - 20 * c) * loose, 0, 0 },
		RightHip = { (34 + 50 * c) * loose, 0, 8 }, LeftHip = { (34 - 50 * c) * loose, 0, -8 }, RightKnee = { -(46 + 34 * s) * loose, 0, 0 }, LeftKnee = { -(46 - 34 * s) * loose, 0, 0 },
	}
	return CFrame.new(at) * turn, pose, 1 - smooth(ramp(t, T.Fly + 0.35, TossActs.Length - 0.1))
end

-- tall = a altura do segurança (studs)
function TossActs.Inside(t: number, fallen: Vector3, guard: Vector3, tall: number): (Vector3, Vector3, number)
	local way = Vector3.new(fallen.X - guard.X, 0, fallen.Z - guard.Z)
	way = if way.Magnitude > 0.5 then way.Unit else Vector3.new(0, 0, 1)
	local side = Vector3.new(-way.Z, 0, way.X)
	local u = smooth(ramp(t, 0, T.At))
	local eye = Vector3.new(guard.X, guard.Y, guard.Z) + way * (7.4 - 2 * u) + side * (2.4 - 0.9 * u) + Vector3.new(0, 1 + 0.2 * u, 0)
	return eye, guard + Vector3.new(0, tall * (0.66 + 0.1 * u), 0), 62 - 8 * u
end

function TossActs.Cam(t: number): (Vector3, Vector3, number)
	local body = spot(math.clamp(t, 0, T.Fly))
	local follow = smooth(ramp(t, 0.08, 0.45))
	local down = smooth(ramp(t, HIT - 0.12, T.Fly + 0.3))
	local x, z = T.To[1], T.To[2]
	local eye = Vector3.new(x + 9, 15.5, z + 9.5):Lerp(Vector3.new(x + 5.4, 3, z + 7.4), down)
	local look = Vector3.new(0, 4.4, -2):Lerp(body, follow):Lerp(Vector3.new(x, 1.5, z), down)
	local shake = if t >= HIT then 0.5 * math.exp(-8 * (t - HIT)) else 0
	return eye + Vector3.new(shake * math.sin(t * 83), shake * math.sin(t * 97), 0), look, 25 + 33 * follow - 6 * down
end

return TossActs
