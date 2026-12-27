--[[
	RobGestures: o gesto de quem está com o dedo no botão, em dados: um para cada tipo de lugar (o ActionKey do ProximityPrompt; nas vitrines, a
	raridade) e um de sempre para o lugar que ninguém previu. O formato é o do Shared/RobActs (leia lá: Keys, Beats) e a conta de cada instante é o
	Shared/RobPose; quem toca é o RobHands. Puro.
	A diferença para as cenas do RobActs: o gesto é feito NO LUGAR (Stay). Ninguém fica preso, não há câmera, e andando ele continua só com o tronco
	e os braços. Por isso o quadro C aqui não é o do caixa: é o PONTO DA COISA em que as mãos encostam, na frente da pessoa. -Z = para o lado dela (a
	mão direita fica do lado -X), +Y para cima, em studs. z 0 = encostou; z maior que 0 = a mão entrou nela. Mark não existe: o pé é sempre "Home".
	O que um gesto tem a mais:
	  Reach   a distância do ponto até o meio do corpo; High = a altura (do chão) em que as mãos trabalham bem: coisa mais baixa, ele agacha
	  Face    { x, y, z } em MEIOS LADOS da peça do botão: o ponto fica sempre ali (a roda do cofre), e não no lugar mais perto da pessoa; o maior
	          dos três (o 1 ou o -1) diz de que lado da peça ele fica
	  Fill    { de, até }: o saco cresce com o progresso do segurar
	Partes: Enter (as mãos chegam), Work e WorkB (o serviço, que se repete), Last (a última, que acaba quando o botão completa), Grab (deu certo: um
	soquinho) e Leave. A Enter, a Work e a WorkB acabam todas na mesma pose: é ela que emenda uma na outra.
	  • RobGestures.For(chave?, raridade?) -> gesto (nunca nil)
	  • RobGestures.Touch(gesto, caixa, tamanho, pessoa, olhar) -> (ponto, para que lado fica a pessoa)      no mundo, na horizontal
	  • RobGestures.Layout(gesto, onde) -> (o quadro C no mundo, o corpo nesse quadro, o quanto agacha, o quanto a cintura vira)
	  • RobGestures.Clip   o desenho para o boneco antigo (R6), que não dobra o cotovelo
]]

local RobGestures = {}

local FLAT = Vector3.new(1, 0, 1)
local TWIST = math.rad(70) -- o quanto a cintura vira sozinha, de quem está andando
local LOW = 1.75 -- o quanto dá para agachar (studs do boneco de tamanho 1)

---------------------------------------------------------------------
-- O que se repete
---------------------------------------------------------------------

local REST_R, REST_L = { "B", 1.45, -1.05, -0.3 }, { "B", -1.45, -1.05, -0.3 }

-- deu certo: o braço sobe, o cotovelo desce com força ("é isso!") e volta. left = o que a outra mão faz
local function yes(left: { any }?): any
	return {
		Length = 0.62,
		Keys = {
			{ T = 0.13, Ease = "Out", Waist = { 8, -16, 0 }, Neck = { 12, 10, 0 }, R = { "B", 1.3, 1.7, -0.55 }, L = left or { "B", -1.15, -0.55, -0.75 } },
			{ T = 0.27, Ease = "Slam", Waist = { -10, 14, 0 }, Neck = { -6, -8, 0 }, R = { "B", 0.95, -0.2, -1.05 } },
			{ T = 0.42, Ease = "Back", Waist = { -4, 8, 0 }, Neck = { 6, -4, 0 }, R = { "B", 1.0, 0.0, -1.0 } },
			{ T = 0.62, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = REST_R, L = REST_L },
		},
	}
end

local LEAVE = { Length = 0.02, Keys = {} }

local Acts: { [string]: any } = {}
RobGestures.Acts = Acts

---------------------------------------------------------------------
-- O gesto de sempre: as duas mãos mexendo na coisa, uma de cada vez, e uma olhada para os lados
---------------------------------------------------------------------

Acts.Mexe = {
	Reach = 1.45,
	High = 3.35,
	Enter = {
		Length = 0.16,
		Keys = { { T = 0.16, Ease = "Out", Waist = { -16, -10, 0 }, Neck = { 6, 8, 0 }, R = { "C", -0.5, -0.3, -0.5 }, L = { "C", 0.32, 0.35, 0.02 } } },
	},
	Work = {
		Length = 0.6,
		Keys = {
			{ T = 0.3, Ease = "InOut", Waist = { -18, 14, 4 }, Neck = { 8, -10, 0 }, R = { "C", -0.32, 0.35, 0.02 }, L = { "C", 0.5, -0.3, -0.5 } },
			{ T = 0.6, Ease = "InOut", Waist = { -16, -10, 0 }, Neck = { 6, 8, 0 }, R = { "C", -0.5, -0.3, -0.5 }, L = { "C", 0.32, 0.35, 0.02 } },
		},
	},
	WorkB = { -- alguém viu?
		Length = 0.6,
		Keys = {
			{ T = 0.18, Ease = "Out", Waist = { -8, 18, 0 }, Neck = { 0, 52, 0 }, R = { "C", -0.35, 0.1, 0.02 }, L = { "C", 0.5, 0.0, 0.02 } },
			{ T = 0.4, Ease = "InOut", Waist = { -8, -18, 0 }, Neck = { 0, -52, 0 } },
			{ T = 0.6, Ease = "InOut", Waist = { -16, -10, 0 }, Neck = { 6, 8, 0 }, R = { "C", -0.5, -0.3, -0.5 }, L = { "C", 0.32, 0.35, 0.02 } },
		},
		Beats = { { 0.3, "Sweat", 0.5 } },
	},
	Last = { -- agarra com as duas e puxa
		Length = 0.3,
		Keys = {
			{ T = 0.12, Ease = "Out", Waist = { -20, 0, 0 }, Neck = { 8, 0, 0 }, R = { "C", -0.4, 0.05, 0.05 }, L = { "C", 0.4, 0.05, 0.05 } },
			{ T = 0.3, Ease = "Slam", Root = { 8, 0, 0, 0, -0.05, 0.15 }, Waist = { 14, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 0.55, -0.35, -1.1 }, L = { "B", -0.55, -0.35, -1.1 } },
		},
	},
	Grab = yes(),
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- A caixa registradora: a mão esquerda segura o saco aberto e a direita vai e volta da gaveta; o saco vai enchendo
---------------------------------------------------------------------

Acts.Caixa = {
	Reach = 1.6,
	High = 3.5,
	Cash = { -0.15, -0.05, -0.1 },
	Bag = { 0.95, -1.1, -1, 180 },
	Fill = { 0.42, 0.95 },
	Sounds = { Pull = { { "Notas", 0.3, 1.5 } }, Drop = {} }, -- (o tchaching de cada quarto é do RobberyFX)
	Enter = { -- tira o saco e abre
		Length = 0.24,
		Keys = {
			{ T = 0.1, Ease = "Out", Bag = 0.5 },
			{ T = 0.24, Ease = "Back", Waist = { -8, -12, 0 }, Neck = { -6, 12, 0 }, R = { "B", -0.45, -0.45, -1.1 }, L = { "B", -1.0, -0.72, -0.95 }, Bag = 1, BagAt = { "L", 0, 0, 0 } },
		},
	},
	Work = {
		Length = 0.8,
		Keys = {
			{ T = 0.2, Ease = "Out", Root = { -4, 0, 0, 0, 0, -0.15 }, Waist = { -22, 22, 0 }, Neck = { 12, -18, 0 }, R = { "D", -0.1, 0.28, -0.1 } },
			{ T = 0.32, Ease = "In", Waist = { -26, 24, 0 }, Neck = { 16, -20, 0 }, R = { "D", 0, -0.12, 0.25 } },
			{ T = 0.56, Ease = "InOut", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -8, -8, 0 }, Neck = { -8, 14, 0 }, R = { "B", -0.5, -0.2, -1.1, 0.5 } },
			{ T = 0.66, Ease = "In", Waist = { -12, -14, 0 }, R = { "B", -0.62, -0.78, -1.05 }, L = { "B", -1.0, -0.8, -0.95 } },
			{ T = 0.8, Ease = "Back", Waist = { -8, -12, 0 }, Neck = { -6, 12, 0 }, R = { "B", -0.45, -0.45, -1.1 }, L = { "B", -1.0, -0.72, -0.95 } },
		},
		Beats = { { 0.33, "Pull", 1 }, { 0.66, "Drop", 0.5 } },
	},
	WorkB = { -- de olho na porta: a mão trabalha sozinha
		Length = 0.8,
		Keys = {
			{ T = 0.2, Ease = "Out", Root = { -4, 0, 0, 0, 0, -0.15 }, Waist = { -18, 22, 0 }, Neck = { 0, 48, 6 }, R = { "D", 0.15, 0.28, -0.1 } },
			{ T = 0.32, Ease = "In", R = { "D", 0.1, -0.12, 0.25 } },
			{ T = 0.56, Ease = "InOut", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -6, -12, 0 }, Neck = { 0, -56, -6 }, R = { "B", -0.5, -0.2, -1.1, 0.5 } },
			{ T = 0.66, Ease = "In", R = { "B", -0.62, -0.78, -1.05 }, L = { "B", -1.0, -0.8, -0.95 } },
			{ T = 0.8, Ease = "Back", Waist = { -8, -12, 0 }, Neck = { -6, 12, 0 }, R = { "B", -0.45, -0.45, -1.1 }, L = { "B", -1.0, -0.72, -0.95 } },
		},
		Beats = { { 0.33, "Pull", 1 }, { 0.5, "Sweat", 0.5 }, { 0.66, "Drop", 0.5 } },
	},
	Last = { -- a raspada: o braço inteiro na gaveta, e o saco vai para o ombro
		Length = 0.56,
		Keys = {
			{ T = 0.16, Ease = "Out", Root = { -8, 0, 0, 0, -0.05, -0.25 }, Waist = { -28, 26, 0 }, Neck = { 20, -20, 0 }, R = { "D", -0.25, 0.1, 0.3 } },
			{ T = 0.28, Ease = "InOut", R = { "D", 0.4, 0.0, 0.3 } },
			{ T = 0.42, Ease = "InOut", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -8, -14, 0 }, Neck = { -4, 12, 0 }, R = { "B", -0.6, -0.6, -1.05, 0.4 }, L = { "B", -1.0, -0.75, -0.95 } },
			{ T = 0.56, Ease = "Back", Waist = { 6, 16, 0 }, Neck = { 0, -10, 0 }, R = { "B", 1.1, -0.2, -0.9 }, L = { "B", -1.15, 0.95, -0.1 }, BagAt = { "L", 0, 0, 0.55 } },
		},
		Beats = { { 0.28, "Pull", 1.6 }, { 0.43, "Drop", 0.6 } },
	},
	Grab = {
		Length = 0.62,
		Keys = {
			{ T = 0.13, Ease = "Out", Waist = { 8, -16, 0 }, Neck = { 12, 10, 0 }, R = { "B", 1.3, 1.7, -0.55 }, L = { "B", -1.15, 0.95, -0.1 }, BagAt = { "L", 0, 0, 0.55 } },
			{ T = 0.27, Ease = "Slam", Waist = { -10, 14, 0 }, Neck = { -6, -8, 0 }, R = { "B", 0.95, -0.2, -1.05 }, Bag = 1 },
			{ T = 0.42, Ease = "Back", Waist = { -4, 8, 0 }, Neck = { 6, -4, 0 }, R = { "B", 1.0, 0.0, -1.0 }, Bag = 0.05 },
			{ T = 0.62, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = REST_R, L = REST_L, Bag = 0 },
		},
	},
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- A tabela: o ActionKey de cada botão (ou o nome dele, nos que vêm do mapa) -> o gesto
---------------------------------------------------------------------

local KEYS: { [string]: string } = {
	PROMPT_ROB = "Caixa",
}
local RARITY: { [string]: string } = {}
RobGestures.Keys, RobGestures.Rarity = KEYS, RARITY

for name, act in Acts do
	act.Stay, act.Name, act.Shots = true, name, {}
end

function RobGestures.For(key: any, rarity: any): any
	local name = if key == "PROMPT_GRAB" or key == "PROMPT_HACK" then RARITY[tostring(rarity)] else KEYS[tostring(key)]
	return Acts[name or "Mexe"] or Acts.Mexe
end

---------------------------------------------------------------------
-- Onde
---------------------------------------------------------------------

local function flat(v: Vector3): Vector3?
	local f = v * FLAT
	return if f.Magnitude > 1e-3 then f.Unit else nil
end

-- o ponto da peça que fica na frente da pessoa (`from` = onde ela está, look = para onde olha) e o lado em que ela fica. A altura não conta: é do Layout
function RobGestures.Touch(act: any, box: CFrame, size: Vector3, from: Vector3, look: Vector3): (Vector3, Vector3)
	local half = size / 2
	local face = act.Face
	if face then
		local at = box * Vector3.new(face[1] * half.X, face[2] * half.Y, face[3] * half.Z)
		local way = if math.abs(face[1]) >= 1 then box.RightVector * face[1] else box.LookVector * -face[3]
		return at, flat(way) or -look
	end
	local rel = box:PointToObjectSpace(from)
	local near = box * Vector3.new(math.clamp(rel.X, -half.X, half.X), math.clamp(rel.Y, -half.Y, half.Y), math.clamp(rel.Z, -half.Z, half.Z))
	local out = flat(from - near)
	if not out then -- a pessoa está em cima dela (ou dentro): o ponto é logo à frente do peito
		return from + look * 1.5, -look
	end
	return near, out
end

export type Where = {
	Feet: Vector3, -- o chão embaixo do corpo desenhado
	Look: Vector3, -- para onde a pessoa olha de verdade (na horizontal)
	Spot: Vector3, -- o ponto da coisa
	Bottom: number, Top: number, -- de que altura a que altura dá para encostar nela (no mundo)
	Scale: number,
	Turn: number, -- 0 a 1: o quanto ele já virou para ela
	Walk: number, -- 0 parado, 1 andando (só o tronco vira e as pernas ficam livres)
	Extra: number?, -- o quanto falta para encostar (um balcão no meio): os braços esticam isso
}

function RobGestures.Layout(act: any, w: Where): (CFrame, CFrame, number, number)
	local s, still = w.Scale, 1 - w.Walk
	local to = flat(w.Spot - w.Feet) or w.Look
	local full = math.atan2(w.Look:Cross(to).Y, w.Look:Dot(to))
	local body = full * w.Turn * still
	local twist = math.clamp(full - body, -TWIST, TWIST) * w.Turn
	local face = CFrame.Angles(0, body + twist, 0) * w.Look
	-- a altura: no lugar bom das mãos, se a coisa for até lá; mais baixa, ele agacha; o que ainda faltar é do braço
	local high = act.High * s
	local want = math.clamp(high, w.Bottom - w.Feet.Y, math.max(w.Bottom, w.Top) - w.Feet.Y)
	local low = math.clamp(high - want, -0.15 * s, LOW * s) * w.Turn * still
	local level = high - low
	local y = level + math.clamp(want - level, -0.9 * s, 0.6 * s)
	local point = w.Feet + face * (act.Reach * s + (w.Extra or 0) * still) + Vector3.new(0, y, 0)
	local frame = CFrame.lookAt(point, point - face)
	return frame, frame:ToObjectSpace(CFrame.new(w.Feet) * CFrame.Angles(0, math.atan2(-w.Look.X, -w.Look.Z) + body, 0)), low, twist
end

---------------------------------------------------------------------
-- O boneco antigo (R6)
---------------------------------------------------------------------

RobGestures.Clip = {
	Length = 0.7,
	Looped = true,
	Priority = 3.5, -- manda mais que os golpes e o skate; o tonto e a queda mandam mais que ele
	In = 0.1,
	Out = 0.12,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -14, -10, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 34, 0, 4 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 88, 0, 6 }, LeftElbow = { 10, 0, 0 },
		} },
		{ T = 0.35, Ease = "InOut", Pose = {
			Waist = { -14, 10, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 88, 0, -6 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { 34, 0, -4 }, LeftElbow = { 60, 0, 0 },
		} },
		{ T = 0.7, Ease = "InOut", Pose = {
			Waist = { -14, -10, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 34, 0, 4 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 88, 0, 6 }, LeftElbow = { 10, 0, 0 },
		} },
	},
}

return RobGestures
