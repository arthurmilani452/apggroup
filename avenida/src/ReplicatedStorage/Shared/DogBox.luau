--[[
	DogBox: a chegada do cachorro novo (Config.HomeGuards). A caixa de papelão cai do céu no gramado, treme com alguém latindo dentro, as abas abrem, ele
	põe a cabeça para fora, olha em volta e pula; a caixa se desfaz embaixo dele. Puro: só CFrame e Vector3 (o Lune testa com o @lune/roblox).
	Quem desenha: HomeDogs. O quadro: a origem no chão, onde ele vai morar; a frente (-Z) é para onde ele olha, de costas para a casinha.
	  • DogBox.At(nível, t) -> { Caixa, TampaE, TampaD = CFrame (nil = a caixa já se desfez), Scale, Dog = { At, Pose } ou nil (ainda lá dentro) }
	  • DogBox.Cam(nível, t) -> (olho, alvo, lente)      a câmera do dono, no mesmo quadro
	  • DogBox.Beats                                     as horas dos sons e da poeira; DogBox.Length = quando a cena acaba
	  • DogBox.Get(nome)                                 as peças simples (como as do MalaLook) da caixa e do pano, enquanto o modelo não está no jogo
]]

local DogLook = require(script.Parent.DogLook)
local DogMoves = require(script.Parent.DogMoves)

local DogBox = {}

DogBox.Beats = { Thud = 0.5, Knocks = { 1.0, 1.36, 1.7 }, Open = 2.1, Jump = 2.95, Land = 3.57, Barks = { 3.8, 4.08, 4.5 } }
DogBox.Length = 5

local B = DogBox.Beats
local HALF, TALL = 2.2, 4.4 -- a meia largura e a altura da caixa: as abas giram na beirada de cima (art/blender/Caes.py)

export type Row = { Caixa: CFrame?, TampaE: CFrame?, TampaD: CFrame?, Scale: number, Dog: { At: CFrame, Pose: DogMoves.Pose }? }

local function ramp(t: number, a: number, b: number): number
	return math.clamp((t - a) / math.max(1e-4, b - a), 0, 1)
end

local function smooth(u: number): number
	return u * u * (3 - 2 * u)
end

local function bump(t: number, a: number, b: number): number
	return math.sin(math.pi * ramp(t, a, b))
end

-- o Três-Cabeças vem numa caixa maior
local function sizeOf(level: number): number
	local box = DogLook.Rigs[level].Box
	return math.max(1, (math.max(box[1], box[3]) + 0.5) / 4.4)
end

local function flap(box: CFrame, side: number, open: number): CFrame
	local at = CFrame.new(side * HALF, TALL, 0)
	return box * at * CFrame.Angles(0, 0, -side * math.rad(open)) * at:Inverse()
end

function DogBox.At(level: number, t: number): Row
	local rig, size = DogLook.Rigs[level], sizeOf(level)
	local row: Row = { Caixa = nil, TampaE = nil, TampaD = nil, Scale = size, Dog = nil }
	if t < B.Jump + 0.16 then
		-- cai girando de leve, bate, dá um pulinho e assenta
		local fall = ramp(t, 0, B.Thud)
		local y = 34 * (1 - fall * fall) + 0.55 * bump(t, B.Thud, B.Thud + 0.24) + 0.16 * bump(t, B.Thud + 0.24, B.Thud + 0.38)
		local roll, pitch = 16 * (1 - fall) + 5 * bump(t, B.Thud, B.Thud + 0.3), -9 * (1 - fall)
		for i, at in B.Knocks do -- alguém quer sair
			local side = if i % 2 == 0 then -1 else 1
			y += (0.2 + 0.12 * i) * bump(t, at, at + 0.22)
			roll += side * (4 + 2 * i) * bump(t, at, at + 0.26)
			pitch += side * 3 * bump(t, at + 0.05, at + 0.3)
		end
		roll += 1.6 * math.sin(t * 52) * bump(t, B.Open - 0.22, B.Open)
		-- as abas: escancaram, passam do ponto e voltam
		local u = ramp(t, B.Open, B.Open + 0.2)
		local open = 214 * (1 - (1 - u) ^ 2) + 16 * math.sin((t - B.Open) * 24) * math.exp(-7 * math.max(0, t - B.Open)) * u
		local swell = 1 - 0.25 * smooth(ramp(t, B.Jump, B.Jump + 0.16)) -- ele pega impulso no fundo da caixa
		row.Scale = size * swell
		local box = CFrame.new(0, y / row.Scale, 0) * CFrame.Angles(math.rad(pitch), 0, math.rad(roll))
		row.Caixa, row.TampaE, row.TampaD = box, flap(box, -1, open), flap(box, 1, open)
	end
	if t >= B.Open then
		local peek = TALL * size + 1.75 - rig.Crown[2] -- a cabeça toda para fora da beirada
		local up = 1 - (1 - ramp(t, B.Open + 0.04, B.Open + 0.3)) ^ 3
		local wobble = 0.25 * math.sin((t - B.Open) * 15) * math.exp(-5 * (t - B.Open))
		if t < B.Jump then
			local pose = DogMoves.Pose(level, "look", (t - B.Open) * 1.5, { Clock = t })
			pose.Jaw, pose.Ears, pose.HeadX = 0.35 + 0.3 * math.abs(math.sin(t * 9)), 1, 9
			pose.LLids, pose.RY = 1, 26 * math.sin(t * 6)
			row.Dog = { At = CFrame.new(0, (peek + wobble) * up - 0.35 * smooth(ramp(t, B.Jump - 0.18, B.Jump)), 0), Pose = pose }
		else
			local fly = ramp(t, B.Jump, B.Land)
			local y = (peek - 0.35) * (1 - fly) + 4 * 3.4 * fly * (1 - fly)
			row.Dog = { At = CFrame.new(0, y, 0) * CFrame.Angles(0, math.rad(360 * smooth(fly)), 0), Pose = DogMoves.Pose(level, "box", t - B.Jump, { Clock = t }) }
		end
	end
	return row
end

function DogBox.Cam(level: number, t: number): (Vector3, Vector3, number)
	local k = math.clamp(DogLook.Rigs[level].Box[2] / 2.7, 1, 1.5) ^ 0.7
	local near = smooth(ramp(t, 0.6, 2.2))
	local jump = smooth(ramp(t, B.Jump - 0.1, B.Jump + 0.35))
	local close = smooth(ramp(t, B.Land, B.Land + 0.8))
	local eye = Vector3.new(6.2, 2.1, -12.4):Lerp(Vector3.new(4.6, 2.9, -9.6), near):Lerp(Vector3.new(4.2, 1.5, -10.4), jump):Lerp(Vector3.new(3, 1.9, -7), close) * k
	local fall = ramp(t, 0, B.Thud)
	local look = Vector3.new(0, 20, 0):Lerp(Vector3.new(0, 2.6, 0), fall * fall):Lerp(Vector3.new(0, 3.9, 0), smooth(ramp(t, B.Open - 0.1, B.Open + 0.3)))
	look = look:Lerp(Vector3.new(0, 4.4, 0), jump):Lerp(Vector3.new(0, 1.7 * k, 0), smooth(ramp(t, B.Jump + 0.3, B.Land + 0.25)))
	local shake = 0.34 * math.exp(-9 * math.max(0, t - B.Thud)) * (if t >= B.Thud then 1 else 0)
	return eye + Vector3.new(shake * math.sin(t * 91), shake * math.sin(t * 77), 0), look, 52 - 6 * close
end

local function plain(label: string, shape: string, color: number, at: { number }, size: { number }): any
	return { Label = label, Shape = shape, Color = color, At = at, Size = size, Turn = { 0, 0, 0 } }
end

local LOOKS: { [string]: { any } } = {
	CaixaPet = {
		plain("Caixa", "Block", 0xD6A462, { 0, 2.2, 0 }, { 4.4, 4.4, 4.4 }), plain("Caixa", "Block", 0xE23C42, { 0, 2.2, 0 }, { 0.5, 4.42, 4.46 }), plain("Caixa", "Ball", 0xE23C42, { 0, 3.6, -2.3 }, { 1, 0.8, 0.5 }),
		plain("TampaE", "Block", 0xE2B679, { -1.1, 4.45, 0 }, { 2.2, 0.1, 4.4 }), plain("TampaD", "Block", 0xE2B679, { 1.1, 4.45, 0 }, { 2.2, 0.1, 4.4 }),
	},
	PanoCalca = { plain("Pano", "Block", 0xF4F1E6, { 0, -0.55, 0 }, { 0.95, 1.1, 0.08 }), plain("Pano", "Ball", 0xE23C42, { 0, -0.6, 0 }, { 0.36, 0.36, 0.14 }) },
}

function DogBox.Get(name: string): { any }?
	return LOOKS[name]
end

return DogBox
