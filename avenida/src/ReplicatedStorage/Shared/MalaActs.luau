--[[
	MalaActs: as quatro cenas de abrir mala (Config.Malas), em números. Puro: só CFrame e Vector3; o instante inteiro sai de uma conta só, então a cena é
	a mesma no jogo (MalaScene), nas fotos de estudo (tools/preview/mala.py) e nos testes. Quanto mais rara, mais comprida e mais bonita:
	  Comum     a mala treme três vezes, o cadeado estoura e quica, a tampa abre num "ploc" e salta dinheiro
	  Rara      vaza luz azul das frestas, os dois cadeados estouram com a câmera chegando perto, a fumaça, o prêmio sobe girando
	  Epica     o salão escurece, raio roxo, a corrente rebenta elo por elo, a ventania empurra a pessoa, a tampa voa e o prêmio cai na mão
	  Lendaria  o escuro e o canhão de luz, o Zé se esconde embaixo da bancada (só as orelhas), os feixes de ouro, os três cadeados em câmera lenta,
	            a mala abre como flor, o prêmio sobe no clarão e a pessoa ergue ele com a câmera dando a volta; o Zé volta e bate palma
	A cena é sempre no lugar do meio: a mala escolhida pula para lá, e a que estava ali pula para o lugar dela (State.Other).
	Frame da cena: a origem no meio da base da mala, no tampo; -Z = a frente da bancada (o lado da pessoa); o chão fica em y = -2,9.
	  • MalaActs.At(kind, t, opts) -> State      opts = { Slot, Rig?, Home, Aspect, Low?, Prize = o tamanho do prêmio }
	  • MalaActs.Calm(kind, t) -> State          "menos movimento": só a tampa e o prêmio (dura MalaActs.CalmLength)
	  • MalaActs.Length[kind]; MalaActs.Beats[kind] = { { t, nome, força } }; MalaActs.Sounds[nome] = { { som do Config.Sounds, volume, velocidade } }
]]

local BodyClips = require(script.Parent.BodyClips)
local MalaLook = require(script.Parent.MalaLook)
local MalaPose = require(script.Parent.MalaPose)
local RobPose = require(script.Parent.RobPose)

local MalaActs = {}

local ramp, smooth, hump, hash, turn = MalaPose.Ramp, MalaPose.Smooth, MalaPose.Hump, MalaPose.Hash, MalaPose.Turn
local V = Vector3.new
local FLOOR = -MalaPose.Top

export type Draw = { Parts: { any }, Shafts: { any }, Lamps: { any } }
export type State = {
	Case: CFrame, Moves: { [string]: any }, -- a mala, e o quanto cada rótulo dela saiu do lugar (false = sumiu)
	Other: CFrame, -- a mala que estava no lugar do meio
	Ze: MalaPose.Pose, Tool: string?,
	Prize: CFrame?, PrizeScale: number, -- a base do prêmio
	Draw: Draw, Dim: number, Glare: number, Tint: number, -- o escuro do salão e o clarão da tela, de 0 a 1, e a cor deles
	Body: any, Camera: CFrame, Fov: number,
}

MalaActs.Length = { Comum = 2.6, Rara = 3.4, Epica = 4.4, Lendaria = 5.8 }
MalaActs.CalmLength = 1.4
MalaActs.Big = { Comum = 1.4, Rara = 1.6, Epica = 1.8, Lendaria = 2.1 } -- o maior lado do prêmio na cena
MalaActs.Grab = { Comum = 1.95, Rara = 3.0, Epica = 3.82, Lendaria = 4.72 } -- a hora em que ele chega na mão
MalaActs.Light = { Comum = 0xFFE9A8, Rara = 0x6FD2FF, Epica = 0xE06BFF, Lendaria = 0xFFE27A }

-- as batidas: o som e o tranco da câmera de cada hora
MalaActs.Beats = {
	Comum = { { 0.34, "Land", 0.25 }, { 0.5, "Shake", 0.2 }, { 0.78, "Shake", 0.3 }, { 1.04, "Shake", 0.45 }, { 1.25, "Lock", 0.7 }, { 1.45, "Lid", 0.8 }, { 1.95, "Prize", 0.3 } },
	Rara = {
		{ 0.34, "Land", 0.25 }, { 0.35, "Leak", 0 }, { 0.75, "Shake", 0.25 }, { 1.05, "Shake", 0.35 }, { 1.25, "Lock", 0.8 }, { 1.65, "Lock", 0.9 }, { 2.1, "Lid", 0.9 },
		{ 2.12, "Smoke", 0 }, { 2.25, "Rise", 0 }, { 3.0, "Prize", 0.35 },
	},
	Epica = {
		{ 0.05, "Dark", 0 }, { 0.36, "Land", 0.25 }, { 0.6, "Bolt", 0.4 }, { 0.92, "Bolt", 0.5 }, { 1.2, "Link", 0.3 }, { 1.36, "Link", 0.3 }, { 1.52, "Link", 0.35 }, { 1.68, "Link", 0.4 },
		{ 1.84, "Link", 0.45 }, { 2.0, "Link", 0.5 }, { 2.24, "Lock", 0.7 }, { 2.34, "Lock", 0.75 }, { 2.44, "Lock", 0.8 }, { 2.5, "Wind", 0 }, { 3.02, "Blast", 1.3 }, { 3.82, "Prize", 0.5 },
	},
	Lendaria = {
		{ 0.05, "Dark", 0 }, { 0.42, "Spot", 0.35 }, { 0.5, "Land", 0.2 }, { 0.78, "Hide", 0 }, { 0.95, "Thump", 0.25 }, { 1.35, "Thump", 0.35 }, { 1.7, "Thump", 0.45 }, { 1.95, "Thump", 0.5 },
		{ 2.12, "Thump", 0.6 }, { 2.3, "Slow", 0.8 }, { 2.8, "Slow", 0.9 }, { 3.28, "Slow", 1 }, { 3.6, "Bloom", 1.3 }, { 4.72, "Glory", 0.6 }, { 5.02, "Clap", 0 }, { 5.3, "Clap", 0 },
	},
}
MalaActs.Sounds = {
	Land = { { "Throw", 0.35, 1.2 } }, Shake = { { "Gaveta", 0.45, 1.5 } }, Lock = { { "Hit_PeDeCabra", 0.6, 1.35 }, { "Glass_Pop", 0.5, 0.8 } }, Lid = { { "Gaveta", 0.8, 0.9 }, { "Tchaching", 0.6, 1 } },
	Leak = { { "Decoder", 0.35, 0.8 } }, Smoke = { { "Smoke", 0.5, 1.1 } }, Rise = { { "LevelUp", 0.4, 1.15 } }, Prize = { { "Grab_Raro", 0.8, 1 }, { "Notas", 0.5, 1 } },
	Dark = { { "Heist", 0.35, 0.7 } }, Bolt = { { "Tracer", 0.6, 0.6 } }, Link = { { "Pistons", 0.5, 1.6 } }, Wind = { { "Smoke", 0.8, 0.6 } }, Blast = { { "Hit_TacoMadeira", 0.8, 0.7 }, { "Glass_Break", 0.5, 0.8 } },
	Spot = { { "Gaveta", 0.7, 0.6 } }, Hide = { { "Slip", 0.5, 1.2 } }, Thump = { { "Hit_Chinelo", 0.5, 0.5 } }, Slow = { { "Hit_PeDeCabra", 0.7, 0.7 }, { "Glass_Crack", 0.5, 0.6 } },
	Bloom = { { "Legendary", 1, 1 }, { "Glass_Pop", 0.6, 0.6 } }, Glory = { { "Grab_Lendario", 1, 1 }, { "Tchaching", 0.7, 1 } }, Clap = { { "Hit_Chinelo", 0.25, 1.5 } },
}

---------------------------------------------------------------------
-- O corpo de quem abre (no jeito do RobPose: C = a mala, M = o chão embaixo dele, B = o peito, I = o prêmio) e as câmeras
---------------------------------------------------------------------

local NEAR = { 2.75, FLOOR, -1.75, 114 } -- do lado +X da mala, de frente para ela

local BODY: { [string]: any } = {
	Comum = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.34, Arc = 1.0, Mark = NEAR, Waist = { -10, 0, 0 }, R = { "B", 1.0, -0.5, -1.0 }, L = { "B", -0.9, -0.5, -1.1 }, Neck = { -8, 14, 0 } },
			{ T = 0.7, Waist = { -24, 6, 0 }, Neck = { -4, 14, 8 }, Root = { 0, 0, 0, 0, -0.12, 0 }, R = { "M", 0.62, 2.05, -0.85 }, L = { "M", -0.5, 2.05, -0.9 } },
			{ T = 1.22, Waist = { -28, 6, 0 }, Neck = { -2, 14, -8 } },
			{ T = 1.36, Ease = "Out", Waist = { 12, -4, 0 }, Neck = { 10, 8, 0 }, R = { "B", 1.5, 0.9, -0.8 }, L = { "B", -1.5, 0.8, -0.8 }, Root = { 0, 0, 0, 0, 0, 0 } },
			{ T = 1.45, Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 1.68, Ease = "Out", Item = { "C", 0.55, 2.3, -0.7, 0, 160, 0 }, Fit = 0.2, Waist = { 6, 0, 0 }, Neck = { 22, 8, 0 }, R = { "B", 0.9, 1.7, -0.9 }, L = { "B", -1.0, 1.1, -0.9 } },
			{ T = 1.95, Ease = "In", Item = { "B", 0.75, 1.75, -0.45, 0, 340, 0 }, Fit = 0, R = { "I", 0.1, 0.02, 0 }, Mark = { 2.5, FLOOR, -2.0, 76 }, Waist = { 4, 0, -4 }, Neck = { 12, 0, 0 } },
			{ T = 2.12, Ease = "Out", Arc = 0.55, Item = { "B", 0.8, 2.1, -0.2, 0, 360, 0 }, R = { "I", 0.1, 0.02, 0 }, L = { "B", -1.35, 0.9, -0.5 }, Mark = { 2.3, FLOOR, -2.4, 52 }, Root = { 4, 0, 0, 0, 0, 0 } },
			{ T = 2.6, Item = { "B", 0.8, 2.1, -0.2, 0, 372, 0 }, L = { "B", -1.1, -0.95, -0.35 }, Waist = { 3, 4, 3 }, Neck = { 6, -6, 0 }, Mark = { 2.3, FLOOR, -2.4, 44 } },
		},
		Shots = {
			{ 0, 1.2, { -3.3, 1.8, -6.9 }, { 0.75, 0.2, -0.8 }, 50, { -2.5, 1.35, -5.6 }, { 0.6, 0.35, -0.7 }, 47 },
			{ 1.2, 2.6, { -2.9, 1.2, -6.6 }, { 0.75, 0.75, -0.9 }, 52, { -2.1, 0.1, -8.2 }, { 1.3, 1.3, -1.7 }, 54 },
		},
	},
	Rara = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.34, Arc = 1.0, Mark = NEAR, Waist = { -8, 0, 0 }, R = { "B", 1.0, -0.5, -1.0 }, L = { "B", -0.9, -0.5, -1.1 }, Neck = { -6, 14, 0 } },
			{ T = 0.75, Waist = { -14, 4, 0 }, Neck = { -4, 14, 6 }, R = { "B", 0.75, 0.6, -1.2 }, L = { "B", -0.75, 0.2, -1.2 } }, -- a mão protegendo a vista da luz azul
			{ T = 1.24, Waist = { -10, 4, 0 }, R = { "B", 0.45, 1.05, -1.1 } },
			{ T = 1.34, Ease = "Out", Waist = { 8, -4, 0 }, Neck = { 8, 10, 0 }, L = { "B", -1.4, 0.4, -0.8 } },
			{ T = 1.62, Waist = { -4, 2, 0 }, L = { "B", -0.8, 0.3, -1.1 } },
			{ T = 1.74, Ease = "Out", Waist = { 10, -6, 0 }, L = { "B", -1.45, 0.7, -0.7 }, R = { "B", 1.3, 0.9, -0.9 } },
			{ T = 2.1, Waist = { 0, 0, 0 }, Neck = { 4, 12, 0 }, Item = { "C", 0, 0.1, 0 }, Fit = 1, R = { "B", 0.9, 0.3, -1.1 }, L = { "B", -0.9, 0.3, -1.1 } },
			{ T = 2.75, Ease = "Out", Item = { "C", 0.2, 1.75, -0.6, 0, 400, 0 }, Fit = 0, Waist = { 5, 0, 0 }, Neck = { 18, 12, 0 }, R = { "B", 0.85, 0.75, -1.2 }, L = { "B", -0.85, 0.75, -1.2 } },
			{ T = 3.0, Ease = "In", Arc = 0.5, Item = { "B", 0, 0.1, -1.4, 0, 720, 0 }, R = { "I", 1.02, 0.3, 0 }, L = { "I", -1.02, 0.3, 0 }, Mark = { 2.4, FLOOR, -2.1, 76 }, Waist = { -4, 0, 0 }, Neck = { -6, 0, 0 } },
			{ T = 3.18, Ease = "Out", Item = { "B", 0, -0.62, -1.4, 0, 720, 0 }, R = { "I", 1.02, 0.3, 0 }, L = { "I", -1.02, 0.3, 0 }, Mark = { 2.2, FLOOR, -2.5, 42 }, Waist = { 6, 0, 0 }, Neck = { 6, 0, 0 } },
			{ T = 3.4, Item = { "B", 0, -0.55, -1.4, 0, 714, 0 }, Neck = { 4, 6, 6 } },
		},
		Shots = {
			{ 0, 1.14, { -3.4, 1.7, -7.0 }, { 0.75, 0.25, -0.8 }, 50, { -1.9, 1.1, -4.7 }, { 0.15, 0.5, -0.4 }, 42 },
			{ 1.14, 2.02, { -1.3, 0.95, -3.7 }, { 0.25, 0.45, -0.4 }, 42, { -1.0, 0.8, -3.2 }, { -0.15, 0.45, -0.4 }, 38 },
			{ 2.02, 3.4, { -3.0, 0.8, -6.4 }, { 0.55, 0.95, -0.8 }, 52, { -2.2, 0.1, -7.2 }, { 1.2, 0.95, -1.5 }, 50 },
		},
	},
	Epica = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.36, Arc = 1.0, Mark = NEAR, Waist = { -8, 0, 0 }, R = { "B", 1.0, -0.4, -1.0 }, L = { "B", -0.9, -0.4, -1.1 }, Neck = { -6, 14, 0 } },
			{ T = 0.6, Waist = { -4, 4, 0 } },
			{ T = 0.7, Ease = "Out", Waist = { 10, -4, 0 }, Neck = { 8, 12, 0 }, R = { "B", 1.3, 0.7, -0.9 }, L = { "B", -1.3, 0.6, -0.9 } },
			{ T = 1.15, Mark = { 3.4, FLOOR, -1.9, 113 }, Waist = { -4, 2, 0 }, Neck = { 0, 12, 0 }, R = { "B", 0.7, 0.5, -0.95 }, L = { "B", -0.7, 0.5, -0.95 } },
			{ T = 2.4, Mark = { 3.4, FLOOR, -1.9, 113 }, Waist = { 2, 0, 0 }, R = { "B", 0.5, 0.85, -0.9 }, L = { "B", -0.5, 0.85, -0.9 } },
			-- a ventania: o braço na frente do rosto, o corpo jogado para a frente e o pé escorregando para trás
			{ T = 2.62, Ease = "Out", Root = { -20, 0, 0, 0, -0.35, 0 }, Waist = { -14, 0, 0 }, Neck = { 10, 6, 0 }, R = { "B", 0.1, 1.35, -1.05 }, L = { "B", -1.1, -0.2, 0.9 }, RF = { "M", 0.6, 0, -0.7 }, LF = { "M", -0.6, 0, 1.2, -18 } },
			{ T = 3.0, Ease = "Linear", Mark = { 3.1, FLOOR, -2.4, 118 }, Root = { -24, 0, 0, 0, -0.4, 0 }, R = { "B", 0.0, 1.4, -1.0 }, L = { "B", -1.3, 0.2, 1.1 }, Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 3.2, Ease = "Out", Mark = { 3.3, FLOOR, -2.9, 104 }, Root = { 12, 0, 0, 0, -0.1, 0 }, Waist = { 10, 0, 0 }, Neck = { 14, 0, 0 }, R = { "B", 1.4, 0.7, -0.7 }, L = { "B", -1.4, 0.7, -0.6 }, RF = { "M", 0.6, 0, 0.2 }, LF = { "M", -0.6, 0, 0.5 }, Item = { "C", 1.0, 5.2, -1.5, 90, 260, 0 }, Fit = 0 },
			{ T = 3.5, Ease = "Out", Item = { "C", 1.7, 6.0, -2.4, 180, 420, 0 }, Root = { 0, 0, 0, 0, -0.15, 0 }, Mark = { 2.9, FLOOR, -2.9, 76 }, Waist = { 8, 0, 0 }, Neck = { 30, 0, 0 }, R = { "B", 0.9, 1.8, -0.6 }, L = { "B", -1.0, 1.4, -0.7 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 } },
			{ T = 3.82, Ease = "In", Item = { "B", 0.75, 1.9, -0.35, 360, 540, 0 }, R = { "I", 0.1, 0.02, 0 }, Mark = { 2.6, FLOOR, -2.9, 58 }, Waist = { 5, 0, -4 }, Neck = { 22, 0, 0 } },
			{ T = 3.92, Ease = "Out", Root = { 0, 0, 0, 0, -0.55, 0 }, Item = { "B", 0.75, 1.7, -0.4, 360, 540, 0 }, R = { "I", 0.1, 0.02, 0 }, L = { "B", -1.4, 0.2, -0.6 }, RF = { "M", 0.8, 0, 0 }, LF = { "M", -0.8, 0, 0 } },
			{ T = 4.12, Ease = "Back", Root = { 0, 0, 0, 0, 0, 0 }, Item = { "B", 0.8, 2.15, -0.15, 360, 540, 0 }, L = { "B", -1.1, -0.9, -0.35 }, Waist = { 4, 6, 4 }, Neck = { 8, -6, 0 }, Mark = { 2.5, FLOOR, -2.9, 42 } },
			{ T = 4.4, Item = { "B", 0.8, 2.15, -0.15, 360, 556, 0 } },
		},
		Shots = {
			{ 0, 1.14, { -4.2, 2.2, -7.7 }, { 0.75, 0.3, -0.8 }, 50, { -2.4, 1.4, -5.2 }, { 0.25, 0.5, -0.5 }, 44 },
			{ 1.14, 2.5, { -1.9, 1.2, -4.1 }, { 0.2, 0.5, -0.4 }, 43, { -1.2, 0.9, -3.6 }, { -0.05, 0.5, -0.4 }, 39 },
			{ 2.5, 3.14, { -3.6, 0.8, -6.2 }, { 1.4, -0.1, -1.6 }, 54, { -4.2, 1.0, -6.8 }, { 1.6, 0, -1.8 }, 56 },
			{ 3.14, 4.4, { -2.9, -0.9, -8.6 }, { 1.5, 1.6, -2.2 }, 60, { -1.9, -0.8, -9.2 }, { 2.0, 0.9, -2.7 }, 50 },
		},
	},
	Lendaria = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.5, Arc = 1.0, Mark = NEAR, Waist = { -6, 0, 0 }, R = { "B", 1.1, -0.5, -0.9 }, L = { "B", -1.0, -0.5, -1.0 }, Neck = { 2, 14, 0 } },
			{ T = 1.35, Waist = { -14, 4, 0 }, Neck = { -2, 14, 5 }, R = { "B", 0.8, 0.0, -1.2 }, L = { "B", -0.8, 0.0, -1.2 } },
			{ T = 2.15, Mark = { 3.3, FLOOR, -1.9, 112 }, Waist = { -8, 4, 0 }, Neck = { 2, 12, -4 }, R = { "B", 0.32, 0.95, -0.9 }, L = { "B", -0.32, 0.9, -0.95 } }, -- roendo as unhas
			{ T = 3.3, Mark = { 3.3, FLOOR, -1.9, 112 }, Waist = { -10, 2, 0 }, Root = { 0, 0, 0, 0, -0.2, 0 } },
			{ T = 3.58, Mark = { 2.9, FLOOR, -1.8, 113 }, Item = { "C", 0, 0.1, 0 }, Fit = 1, Waist = { -6, 0, 0 } },
			{ T = 3.72, Ease = "Out", Waist = { 14, -4, 0 }, Neck = { 10, 6, 0 }, R = { "B", 0.45, 1.4, -1.05 }, L = { "B", -0.35, 1.25, -1.1 }, Root = { 6, 0, 0, 0, 0, 0 } }, -- o clarão
			{ T = 4.1, Waist = { 8, 0, 0 }, Neck = { 20, 10, 0 }, R = { "B", 1.35, 0.6, -0.9 }, L = { "B", -1.35, 0.6, -0.9 }, Root = { 0, 0, 0, 0, 0, 0 } }, -- de queixo caído
			{ T = 4.45, Ease = "Out", Item = { "C", 0.35, 2.2, -0.9, 0, 300, 0 }, Fit = 0, Root = { 0, 0, 0, 0, -0.5, 0 }, Waist = { -8, 0, 0 }, Neck = { 24, 8, 0 }, R = { "B", 0.9, -0.5, 0.3 }, L = { "B", -0.9, -0.5, 0.3 } },
			{ T = 4.72, Ease = "Out", Mark = { 1.5, FLOOR + 1.5, -2.4, 66 }, Item = { "B", 0, 1.5, -0.9, 0, 360, 0 }, R = { "I", 1.02, 0.35, 0 }, L = { "I", -1.02, 0.35, 0 }, Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 6, 0, 0 }, RF = { "H", 0.5, -1.7, 0.7, -40 }, LF = { "H", -0.5, -1.6, 0.3, -20 } },
			{ T = 5.0, Ease = "In", Mark = { 1.1, FLOOR, -3.0, 28 }, Item = { "B", 0, 2.12, -0.12, 0, 360, 0 }, R = { "I", 0.98, 0.3, 0 }, L = { "I", -0.98, 0.3, 0 }, Waist = { 4, 0, 0 }, Neck = { 10, 0, 0 }, RF = { "M", 0.75, 0, 0 }, LF = { "M", -0.75, 0, 0 } },
			{ T = 5.1, Root = { 0, 0, 0, 0, -0.35, 0 } },
			{ T = 5.3, Ease = "Back", Root = { 0, 0, 0, 0, 0, 0 }, Item = { "B", 0, 2.2, -0.05, 0, 372, 0 }, Neck = { 14, 0, 0 } },
			{ T = 5.8, Item = { "B", 0, 2.2, -0.05, 0, 392, 0 }, Mark = { 1.1, FLOOR, -3.0, -10 }, Neck = { 6, 0, 0 } },
		},
		Shots = {
			{ 0, 2.2, { -4.6, 2.6, -8.4 }, { 0.75, 0.3, -0.6 }, 50, { -1.9, 1.15, -5.0 }, { 0.1, 0.6, -0.3 }, 42 },
			{ 2.2, 2.72, { -0.3, 0.8, -3.2 }, { 0.5, 0.42, -0.5 }, 41, { -0.1, 0.7, -2.9 }, { 0.55, 0.44, -0.5 }, 38 },
			{ 2.72, 3.2, { -1.3, 0.55, -3.1 }, { 0.0, 0.42, -0.5 }, 41, { -1.0, 0.6, -2.8 }, { 0.0, 0.45, -0.5 }, 37 },
			{ 3.2, 3.55, { -2.2, 1.0, -3.0 }, { -0.5, 0.42, -0.5 }, 42, { -2.0, 0.85, -2.8 }, { -0.5, 0.46, -0.5 }, 38 },
			{ 3.55, 4.45, { -2.7, 0.9, -6.6 }, { 0.35, 0.9, -0.5 }, 52, { -2.4, -0.3, -7.6 }, { 0.6, 1.75, -0.8 }, 54 },
		},
		-- no fim, a volta em torno de quem ergue o prêmio (graus: 0 = na frente dele, -90 = do lado -X)
		Orbit = { From = 4.45, Centre = { 0.95, 1.9, -3.0 }, Radius = 8.2, Rise = -1.7, A = -78, B = -10, Fov = { 56, 51 } },
	},
}
MalaActs.Body = BODY
for kind, act in BODY do -- no formato do RobPose: uma parte só
	act.Enter = { Length = MalaActs.Length[kind], Keys = act.Keys }
end

local function v3(p: { number }): Vector3
	return V(p[1], p[2], p[3])
end

-- a câmera daquele instante, com o tranco das batidas; tela mais estreita que 16:9: a lente abre
local function camera(kind: string, t: number, aspect: number): (CFrame, number)
	local orbit = BODY[kind].Orbit
	local pos, look, fov
	if orbit and t >= orbit.From then
		local u = ramp(t, orbit.From, MalaActs.Length[kind])
		local a = math.rad(orbit.A + (orbit.B - orbit.A) * (1 - (1 - u) ^ 1.7))
		look = v3(orbit.Centre)
		pos = look + V(math.sin(a) * orbit.Radius, orbit.Rise, -math.cos(a) * orbit.Radius)
		fov = orbit.Fov[1] + (orbit.Fov[2] - orbit.Fov[1]) * u
	else
		local shot = BODY[kind].Shots[1]
		for _, one in BODY[kind].Shots do
			if t >= one[1] - 1e-6 then
				shot = one
			end
		end
		local w = BodyClips.Eases.InOut(ramp(t, shot[1], shot[2]))
		pos, look = v3(shot[3]):Lerp(v3(shot[6]), w), v3(shot[4]):Lerp(v3(shot[7]), w)
		fov = shot[5] + (shot[8] - shot[5]) * w
	end
	local kick, swing, punch = 0, 0, 0
	for _, b in MalaActs.Beats[kind] do
		local age = t - b[1]
		if b[3] > 0 and age >= 0 and age < 0.6 then
			local k = b[3] * math.exp(-8 * age)
			kick += k * math.cos(44 * age)
			swing += k * math.sin(37 * age)
			punch += k * math.exp(-4 * age)
		end
	end
	fov -= 4 * punch
	if aspect < 16 / 9 then
		fov = math.min(100, math.deg(2 * math.atan(math.tan(math.rad(fov / 2)) * (16 / 9) / aspect)))
	end
	return CFrame.lookAt(pos, look) * CFrame.new(swing * 0.08, kick * 0.1, -math.abs(kick) * 0.2) * turn(0, 0, swing * 1.4), fov
end
MalaActs.Camera = camera

---------------------------------------------------------------------
-- Os desenhos: peças soltas, feixes e luzes, tudo por conta do tempo
---------------------------------------------------------------------

local function blank(): Draw
	return { Parts = {}, Shafts = {}, Lamps = {} }
end

local function part(d: Draw, shape: string, at: CFrame, size: Vector3, color: number, material: string?, alpha: number?)
	if (alpha or 0) < 0.985 and size.X > 0.004 and size.Y > 0.004 and size.Z > 0.004 then
		table.insert(d.Parts, { Shape = shape, At = at, Size = size, Color = color, Material = material, Alpha = alpha or 0 })
	end
end

local function ball(d: Draw, at: Vector3, size: number, color: number, material: string?, alpha: number?)
	part(d, "Ball", CFrame.new(at), Vector3.one * size, color, material, alpha)
end

-- um feixe de a até b: a largura, a cor e a transparência em cada ponta
local function shaft(d: Draw, a: Vector3, b: Vector3, w0: number, w1: number, color: number, a0: number, a1: number)
	if a0 < 0.985 or a1 < 0.985 then
		table.insert(d.Shafts, { a, b, w0, w1, color, a0, a1 })
	end
end

local function lamp(d: Draw, at: Vector3, color: number, range: number, power: number)
	table.insert(d.Lamps, { at, color, range, math.max(0, power) })
end

-- solto no ar: onde está `age` segundos depois de sair de `from` a `v` (cai e quica no `floor`)
local function fly(from: Vector3, v: Vector3, age: number, floor: number, g: number, bounce: number): Vector3
	local p, vx, vy, vz, left = from, v.X, v.Y, v.Z, math.max(0, age)
	for _ = 1, 5 do
		local drop = (vy + math.sqrt(math.max(0, vy * vy + 2 * g * (p.Y - floor)))) / g
		if left <= drop then
			return V(p.X + vx * left, p.Y + vy * left - g * left * left / 2, p.Z + vz * left)
		end
		p = V(p.X + vx * drop, floor, p.Z + vz * drop)
		vy, vx, vz, left = (g * drop - vy) * bounce, vx * 0.55, vz * 0.55, left - drop
		if vy < 0.7 then
			break
		end
	end
	return p
end

-- as faíscas de um estouro: riscos finos que abrem rápido, freiam e caem
local function sparks(d: Draw, at: Vector3, age: number, n: number, reach: number, colors: { number }, seed: number, life: number)
	if age < 0 or age > life then
		return
	end
	local open, fade, speed = 1 - math.exp(-7 * age), ramp(age, life * 0.35, life), math.exp(-7 * age)
	for i = 1, n do
		local a, up = 2 * math.pi * hash(seed + i), -0.25 + 1.25 * hash(seed + i * 3.1)
		local far = reach * (0.35 + 0.65 * hash(seed + i * 7.7))
		local out = V(math.cos(a), up, -math.abs(math.sin(a)) * 0.9)
		local p = at + out * far * open - V(0, 2.6 * age * age, 0)
		local go = out * far * 7 * speed - V(0, 5.2 * age, 0)
		local thick = (0.022 + 0.03 * hash(seed + i * 5.3)) * (1 - fade)
		part(d, "Block", CFrame.lookAt(p, p + go), V(thick, thick, 0.08 + 0.045 * go.Magnitude), colors[i % #colors + 1], "Neon")
	end
end

-- o brilho em estrela: quatro feixes finos que nascem e somem
local function glint(d: Draw, at: Vector3, size: number, color: number, alpha: number, spin: number)
	for i = 0, 3 do
		local a = math.rad(spin + i * 90)
		local dir = V(math.cos(a), math.sin(a), 0) * size * (if i % 2 == 0 then 1 else 0.62)
		shaft(d, at, at + dir, 0.34 * size, 0.02, color, alpha, 1)
	end
end

-- o estalo de luz: um miolo aceso pequeno, a luz em volta, e o clarão da tela (glare), que some depressa
local function flash(s: State, at: Vector3, age: number, life: number, size: number, color: number, power: number, glare: number)
	if age < 0 or age > life then
		return
	end
	local u = age / life
	ball(s.Draw, at, size * (0.5 + 0.5 * (1 - (1 - u) ^ 3)) * (1 - u), color, "Neon", 0.1 + 0.5 * u)
	lamp(s.Draw, at + V(0, 0.5, -0.8), color, 16, power * (1 - u) ^ 2)
	s.Glare = math.max(s.Glare, glare * (1 - u) ^ 2)
end

-- a fumaça gorda de desenho: as bolotas saem da boca da mala, incham e murcham
local function smoke(d: Draw, age: number, n: number, color: number, life: number, seed: number)
	if age < 0 or age > life then
		return
	end
	local go = 1 - math.exp(-3.4 * age)
	for i = 1, n do
		local a = 2 * math.pi * (i / n) + hash(seed + i)
		local r = go * (1.3 + 0.9 * hash(seed + i * 2.3))
		local p = V(math.cos(a) * r * 1.25, 0.62 + go * (0.2 + 0.9 * hash(seed + i * 4.1)) + 0.7 * age * age, math.sin(a) * r * 0.5 - 0.1 * go)
		local last = life * (0.6 + 0.4 * hash(seed + i * 8.3)) -- cada bolota murcha na sua hora
		local size = (0.3 + 0.85 * go) * (0.7 + 0.5 * hash(seed + i * 1.7)) * (1 - ramp(age, last * 0.45, last) ^ 2)
		ball(d, p, size, color, nil, 0.08)
	end
end

-- notas e moedas pulando da mala
local function money(d: Draw, age: number, bills: number, coins: number, power: number, seed: number)
	if age < 0 or age > 1.7 then
		return
	end
	local fade = ramp(age, 1.35, 1.7)
	for i = 1, bills + coins do
		local a, s = 2 * math.pi * hash(seed + i * 1.3), hash(seed + i * 2.9)
		local late = age - 0.12 * hash(seed + i * 6.1)
		if late > 0 then
			local v = V(math.cos(a) * (1.4 + 2.2 * s), power * (5.4 + 3.6 * hash(seed + i * 4.7)), -1.2 - 2.2 * math.abs(math.sin(a)) * s)
			local bill = i <= bills
			local p = fly(V(math.cos(a) * 0.5, 0.75, -0.1), v, if bill then late * 0.86 else late, FLOOR + 0.06, if bill then 11 else 17, if bill then 0 else 0.42)
			local landed = p.Y < FLOOR + 0.1
			local spin = CFrame.Angles(if landed then 0 else late * (3 + 5 * s), a + late * 2, if landed then 0 else math.sin(late * 6 + i) * 0.9)
			if bill then
				part(d, "Block", CFrame.new(p) * spin, V(0.86, 0.04, 0.44), if i % 2 == 0 then 0x5AD67D else 0x46C96B, nil, fade)
				part(d, "Block", CFrame.new(p) * spin, V(0.34, 0.055, 0.25), 0xD8F7C8, nil, fade)
			else
				part(d, "Cylinder", CFrame.new(p) * spin * turn(0, 0, 90), V(0.07, 0.34, 0.34), 0xFFC83D, "Metal", fade)
			end
		end
	end
end

local PARTY = { 0xFF4FC3, 0x37C6A8, 0xFFD42E, 0x2F86E8, 0xF0503C, 0xFFFFFF }
-- o confete: dois canhões, um de cada lado, e a chuva devagar
local function confetti(d: Draw, age: number, n: number, seed: number, life: number)
	if age < 0 or age > life then
		return
	end
	local fade = ramp(age, life - 0.5, life)
	for i = 1, n do
		local side = if i % 2 == 0 then 1 else -1
		local h1, h2, h3 = hash(seed + i * 1.9), hash(seed + i * 3.7), hash(seed + i * 5.9)
		local go = (1 - math.exp(-3.4 * age)) / 3.4
		local v = V(-side * (2 + 11 * h1), 11 + 11 * h2, -7 * h3 - 1)
		local p = V(side * 3.4, -0.6, 0.3) + v * go + V(math.sin(age * 3 + i) * 0.35, -1.5 * age * age * 0.9, 0)
		part(d, "Block", CFrame.new(p) * CFrame.Angles(age * (4 + 6 * h1) + i, age * 3 * h2, age * (5 + 5 * h3)), V(0.24, 0.035, 0.15), PARTY[i % #PARTY + 1], nil, fade)
	end
end

-- os raios atrás do prêmio: um leque de luz de frente para a câmera
local function halo(d: Draw, at: Vector3, eye: Vector3, n: number, reach: number, color: number, alpha: number, spin: number)
	if alpha >= 0.985 then
		return
	end
	local z = (eye - at).Unit
	local x = V(0, 1, 0):Cross(z).Unit
	local y = z:Cross(x)
	local mid = at - z * 0.75
	for i = 1, n do
		local a = 2 * math.pi * i / n + spin
		local far = reach * (if i % 2 == 0 then 1 else 0.66)
		local dir = x * math.cos(a) + y * math.sin(a)
		shaft(d, mid + dir * reach * 0.24, mid + dir * far, 0.12, far * (2.1 / n), color, alpha, 1)
	end
end

-- a luz vazando da fresta: feixes que saem da boca da mala, abanando
local function leak(d: Draw, t: number, power: number, n: number, reach: number, color: number, sweep: number)
	if power <= 0.01 then
		return
	end
	for i = 1, n do
		local s = (i - 0.5) / n * 2 - 1
		local flick = 0.75 + 0.25 * math.sin(t * 21 + i * 2.4)
		local a = math.rad(90 - s * 74 + sweep * math.sin(t * 1.7 + i))
		local from = V(s * 0.92, 0.67, -0.44)
		local out = V(math.cos(a) * 1.15, math.sin(a) * 0.62 + (if i % 2 == 0 then 0.35 else -0.12), -0.85).Unit
		shaft(d, from, from + out * reach * power * (0.7 + 0.5 * hash(i)), 0.07, 0.75 * power, color, 1 - 0.62 * power * flick, 1)
	end
	lamp(d, V(0, 1.0, -1.9), color, 9, 0.75 * power)
end

-- o raio em zigue-zague, que muda de desenho a cada instante
local function bolt(d: Draw, from: Vector3, to: Vector3, t: number, seed: number, alpha: number)
	local frame = math.floor(t * 22)
	local last = from
	local side = (to - from):Cross(V(0, 0, 1))
	side = if side.Magnitude > 0.01 then side.Unit else V(1, 0, 0)
	for i = 1, 6 do
		local u = i / 6
		local w = (hash(seed + i * 3.3 + frame * 1.7) - 0.5) * 0.9 * (1 - math.abs(2 * u - 1) * 0.6)
		local at = if i == 6 then to else from:Lerp(to, u) + side * w + V(0, 0, (hash(seed + i + frame) - 0.5) * 0.4)
		local outer = MalaPose.Rod(last, at, 0.17, 0xB04DFF)
		part(d, "Cylinder", outer.At, outer.Size, 0xB04DFF, "Neon", 0.45 + 0.55 * alpha)
		local core = MalaPose.Rod(last, at, 0.07, 0xFFFFFF)
		part(d, "Cylinder", core.At, core.Size, 0xFFE3FF, "Neon", alpha)
		last = at
	end
end

---------------------------------------------------------------------
-- A mala: a tremida, os cadeados e a tampa
---------------------------------------------------------------------

local function shake(t: number, list: { { number } }): CFrame
	local x, y, r = 0, 0, 0
	for _, j in list do -- { hora, força, duração }
		local age = t - j[1]
		if age >= 0 and age < j[3] then
			local k = j[2] * (1 - age / j[3])
			x += math.sin(age * 68) * 0.055 * k
			y += math.abs(math.sin(age * 34)) * 0.16 * k
			r += math.sin(age * 58) * 5.5 * k
		end
	end
	return CFrame.new(x, y, 0) * turn(0, 0, r)
end

-- a tampa aberta em `deg` graus, em volta da dobradiça de trás
local function lid(kind: string, deg: number): CFrame
	local h = MalaPose.Hinge[kind]
	return CFrame.new(0, h[1], h[2]) * turn(deg, 0, 0) * CFrame.new(0, -h[1], -h[2])
end

local function back(u: number): number
	local v = u - 1
	return 1 + 2.6 * v * v * v + 1.6 * v * v
end

-- o cadeado n estourou há `age`: voa para a frente e quica no chão (no quadro da mala; case = onde ela está)
local function lock(kind: string, n: number, age: number, case: CFrame): any
	if age < 0 then
		return nil
	end
	local p = v3(MalaPose.Locks[kind][n])
	local side = if p.X == 0 then (if kind == "Comum" then -0.6 else 0.25) else math.sign(p.X)
	local at = fly(p, V(side * 2.1, 5.2 + n * 0.5, -5.2 - 0.7 * n), age, FLOOR + 0.2, 26, 0.42)
	local still = 1 - math.exp(-1.7 * age)
	local free = CFrame.new(at) * turn(760 * still, 210 * side * still, 300 * still) * CFrame.new(-p)
	return case:Inverse() * free
end

---------------------------------------------------------------------
-- O Zé em cada cena
---------------------------------------------------------------------

local BESIDE = -1.95 -- ele rola para o lado da mala e deixa a pessoa abrir

local function clap(t: number): MalaPose.Pose
	local w = 0.5 + 0.5 * math.sin(t * 19)
	return { ADx = 26, ADy = 16 + 40 * w, AEx = 26, AEy = -16 - 40 * w, Lean = 4, HX = 8, HZ = 7 * math.sin(t * 5), Y = 0.24 * math.abs(math.sin(t * 7)), EE = 8, ED = -8, Tail = 16 * math.sin(t * 9) }
end

local function startled(t: number): MalaPose.Pose -- os braços para cima, as orelhas em pé
	return { ADx = 104, ADy = -10, AEx = 104, AEy = 10, Lean = 11, HX = 10, EE = -14, ED = 14, Y = 0.3 * hump(t, 0, 0.3), Tail = 18, HZ = 3 * math.sin(t * 40) }
end

local mix = MalaPose.Mix
-- uma pose depois da outra: { { hora, pose, em quantos segundos chega } }
local function acted(t: number, list: { { any } }): MalaPose.Pose
	local pose = list[1][2]
	for i = 2, #list do
		pose = mix(pose, list[i][2], smooth(ramp(t, list[i][1], list[i][1] + list[i][3])))
	end
	return pose
end

local WATCH: MalaPose.Pose = { HY = -26, HX = 0, Lean = -4, EE = 4, ED = -4 }
local SHIELD: MalaPose.Pose = { ADx = 78, ADy = 34, AEx = 6, AEy = -14, HY = -14, HX = 4, Lean = 5, EE = 14, ED = -14 }

---------------------------------------------------------------------
-- As quatro cenas: cada uma preenche o State daquele instante
---------------------------------------------------------------------

local SCENES: { [string]: (number, State, any) -> () } = {}

function SCENES.Comum(t, s, o)
	local d = s.Draw
	s.Case = shake(t, { { 0.5, 0.7, 0.2 }, { 0.78, 1, 0.22 }, { 1.04, 1.5, 0.24 }, { 1.45, 0.8, 0.3 } })
	s.Moves.Cadeado1 = lock("Comum", 1, t - 1.25, s.Case)
	sparks(d, V(0, 0.55, -0.7), t - 1.25, 12, 1.5, { 0xFFD77A, 0xFFFFFF }, 3, 0.45)
	flash(s, V(0, 0.5, -0.6), t - 1.25, 0.2, 0.9, 0xFFF3C4, 1.6, 0.16)
	local open = ramp(t, 1.45, 1.75)
	s.Moves.Tampa = lid("Comum", 112 * back(open) * (if open > 0 then 1 else 0) + 3 * math.sin((t - 1.7) * 26) * math.exp(-5 * math.max(0, t - 1.7)) * (if t > 1.7 then 1 else 0))
	s.Moves.Brilho = if t < 1.45 then false else nil
	flash(s, V(0, 0.9, -0.1), t - 1.46, 0.3, 1.2, 0xFFE9A8, 2, 0.3)
	money(d, t - 1.46, if o.Low then 7 else 12, if o.Low then 5 else 9, 1, 11)
	smoke(d, t - 1.46, 7, 0xF7EBD6, 0.7, 5)
	s.Ze = acted(t, {
		{ 0, { ADx = 20, ADy = 8, HX = 2 } }, { 0.05, { HY = -24, ADx = 50, Tilt = -4, EE = 5, ED = -5 }, 0.4 },
		{ 1.24, startled(t - 1.24), 0.1 }, { 1.62, { HY = -18, HX = 8, ADx = 72, ADy = -20, AEx = 72, AEy = 20, Y = 0.3 * math.abs(math.sin(t * 9)), EE = 6, ED = -6, Tail = 16 * math.sin(t * 10) }, 0.2 },
	})
	s.Ze.X = 0.4 + (BESIDE - 0.4) * smooth(ramp(t, 0.05, 0.42))
	s.Tool = if t < 1.24 then "GazuaMartelo" else nil
	s.Tint = 0xFFE9A8
end

function SCENES.Rara(t, s, o)
	local d, blue = s.Draw, 0x6FD2FF
	s.Dim = 0.3 * smooth(ramp(t, 0.1, 0.8)) * (1 - 0.6 * ramp(t, 2.1, 2.6))
	s.Case = shake(t, { { 0.75, 0.8, 0.22 }, { 1.05, 1, 0.24 }, { 1.25, 0.6, 0.2 }, { 1.65, 0.8, 0.25 }, { 2.1, 0.8, 0.3 } })
	local power = smooth(ramp(t, 0.3, 1.2)) * (1 - ramp(t, 2.1, 2.3))
	leak(d, t, power, if o.Low then 5 else 9, 3.4, blue, 9)
	for n, hour in { 1.25, 1.65 } do
		s.Moves["Cadeado" .. n] = lock("Rara", n, t - hour, s.Case)
		local p = v3(MalaPose.Locks.Rara[n]) + V(0, -0.2, -0.2)
		sparks(d, p, t - hour, 14, 1.4, { 0x8CC4FF, 0xFFFFFF, blue }, 20 * n, 0.5)
		flash(s, p, t - hour, 0.2, 0.42, 0xDDF4FF, 1, 0.18)
		if t >= hour then
			glint(d, p + V(0, 0, -0.3), 1.3 * (1 - ramp(t - hour, 0, 0.3)), 0xFFFFFF, 0.1 + 0.9 * ramp(t - hour, 0.1, 0.3), 45 + t * 60)
		end
	end
	local open = ramp(t, 2.1, 2.45)
	s.Moves.Tampa = lid("Rara", 114 * (if open > 0 then back(open) else 0))
	flash(s, V(0, 0.9, -0.1), t - 2.1, 0.4, 1.3, 0xBFEBFF, 2.2, 0.45)
	smoke(d, t - 2.12, if o.Low then 7 else 12, 0xE6F6FF, 1.1, 9)
	-- a coluna de luz e os raios atrás do prêmio que sobe
	local glow = smooth(ramp(t, 2.12, 2.5)) * (1 - 0.75 * ramp(t, 3.0, 3.3))
	shaft(d, V(0, 0.55, 0), V(0, 5.2, 0), 1.3, 2.7, blue, 1 - 0.42 * glow, 1)
	if s.Prize then
		halo(d, (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0), s.Camera.Position, 10, 2.5, 0x9FE0FF, 1 - 0.5 * smooth(ramp(t, 2.3, 2.7)), t * 0.7)
	end
	lamp(d, V(0, 2.2, -2.0), blue, 12, 0.9 * glow)
	money(d, t - 2.14, if o.Low then 4 else 7, if o.Low then 4 else 8, 0.9, 31)
	s.Ze = acted(t, {
		{ 0, WATCH }, { 0.5, SHIELD, 0.35 }, { 2.1, startled(t - 2.1), 0.12 }, { 2.7, clap(t), 0.25 },
	})
	s.Ze.X = 0.4 + (BESIDE - 0.4) * smooth(ramp(t, 0.05, 0.42))
	s.Tint = blue
end

function SCENES.Epica(t, s, o)
	local d, violet = s.Draw, 0xE06BFF
	s.Dim = 0.72 * smooth(ramp(t, 0.02, 0.5)) * (1 - 0.55 * ramp(t, 3.02, 3.5))
	local rumble = 0.35 * ramp(t, 0.5, 2.4) * (if t < 3.02 then 1 else 0)
	s.Case = shake(t, { { 0.6, 0.8, 0.24 }, { 0.92, 1, 0.26 }, { 2.24, 0.7, 0.3 }, { 2.44, 1, 0.3 }, { 3.02, 1.2, 0.35 } })
		* CFrame.new(math.sin(t * 61) * 0.03 * rumble, math.abs(math.sin(t * 43)) * 0.06 * rumble, 0) * turn(0, 0, math.sin(t * 53) * 2.4 * rumble)
	local power = smooth(ramp(t, 0.45, 1.6)) * (1 - ramp(t, 3.0, 3.1))
	leak(d, t, power * 0.8, if o.Low then 5 else 8, 3.2, violet, 14)
	-- o raio dentro da mala, escapando pela fresta
	for i, hour in { 0.6, 0.92, 1.3, 1.75, 2.15, 2.62, 2.84 } do
		local age = t - hour
		if age >= 0 and age < 0.2 then
			local fade = ramp(age, 0.08, 0.2)
			for k = 1, if o.Low then 1 else 3 do
				local a = math.rad(20 + 140 * hash(i * 3 + k))
				bolt(d, V((hash(i + k * 5) - 0.5) * 1.5, 0.68, -0.46), V(math.cos(a) * 2.7, 0.75 + math.sin(a) * 2.0, -1.1 - hash(i * k) * 0.9), t, i * 10 + k, fade)
			end
			lamp(d, V(0, 1.6, -1.9), 0xC873FF, 15, 1.7 * (1 - fade))
		end
	end
	-- a corrente: os elos soltos no lugar dos do modelo, e cada par rebenta numa batida
	if t >= 1.2 then
		s.Moves.Corrente = false
		for i, v in MalaLook.Links do
			local pair = if i <= 7 then i else i - 7
			local hour = 1.2 + (pair - 1) * 0.135
			local rest = CFrame.new(v[1], v[2], -0.52) * turn(0, 0, v[3])
			local age = t - hour
			if age < 0 then
				local pull = 0.05 * math.sin(t * 47 + i)
				part(d, "Cylinder", s.Case * rest * CFrame.new(pull, 0, 0) * turn(0, 90, 0), V(0.12, 0.3, 0.24), 0xDCE4F2, "Metal")
			elseif age < 1.1 then
				local at = fly(V(v[1], v[2], -0.55), V(v[1] * 2.6 + (hash(i) - 0.5) * 3, 4.6 + 3 * hash(i * 2), -4.5 - 3 * hash(i * 5)), age, FLOOR + 0.1, 24, 0.4)
				part(d, "Cylinder", CFrame.new(at) * turn(age * 900, age * 500, v[3]), V(0.12, 0.3, 0.24), 0xDCE4F2, "Metal", ramp(age, 0.85, 1.1))
			end
			sparks(d, V(v[1], v[2], -0.6), age, 5, 0.9, { 0xFFFFFF, violet }, 40 + i * 6, 0.32)
		end
	end
	for n, hour in { 2.24, 2.34, 2.44 } do
		s.Moves["Cadeado" .. n] = lock("Epica", n, t - hour, s.Case)
		local p = v3(MalaPose.Locks.Epica[n]) + V(0, -0.2, -0.2)
		sparks(d, p, t - hour, 10, 1.4, { 0xFFB3E6, 0xFFFFFF, 0xFF4FC3 }, 100 + 20 * n, 0.45)
		flash(s, p, t - hour, 0.18, 0.42, 0xFFD6F5, 1, 0.16)
		if t >= hour then
			glint(d, p + V(0, 0, -0.3), 1.2 * (1 - ramp(t - hour, 0, 0.28)), 0xFFFFFF, 0.1 + 0.9 * ramp(t - hour, 0.1, 0.28), 30 * n + t * 60)
		end
	end
	-- a tampa bate, bate, e voa
	local rattle = ramp(t, 2.5, 3.0)
	if t < 3.02 then
		s.Moves.Tampa = lid("Epica", rattle * (11 + 9 * math.sin(t * 47)))
	else
		local age, h = t - 3.02, MalaPose.Hinge.Epica
		local at = V(0, h[1], h[2]) + V(-1.6 * age, 15 * age - 9 * age * age, 1.1 * age)
		s.Moves.Tampa = if age > 1.2 then false else s.Case:Inverse() * CFrame.new(at) * turn(880 * age, 120 * age, 300 * age) * CFrame.new(0, -h[1], -h[2])
	end
	-- a ventania: riscos compridos que saem da mala para cima da pessoa
	local wind = smooth(ramp(t, 2.45, 2.7)) * (1 - ramp(t, 3.1, 3.45))
	if wind > 0.01 then
		for i = 1, if o.Low then 7 else 15 do
			local u = (t * (1.9 + hash(i)) + hash(i * 3.3)) % 1
			local a = (hash(i * 7.1) - 0.5) * 1.5
			local dir = V(0.85 + a * 0.5, 0.16 + 0.5 * (hash(i * 2.2) - 0.35), -1).Unit
			local from = V((hash(i * 4.4) - 0.5) * 1.6, 0.75, -0.4) + dir * (u * 5.2)
			shaft(d, from, from + dir * 1.7, 0.03, 0.12, if i % 3 == 0 then violet else 0xFFFFFF, 1 - 0.75 * wind * math.sin(math.pi * u), 1 - 0.2 * wind)
		end
	end
	flash(s, V(0, 1.0, -0.2), t - 3.02, 0.5, 1.8, 0xF3C2FF, 3.4, 0.75)
	sparks(d, V(0, 0.9, -0.4), t - 3.02, if o.Low then 12 else 26, 3.4, { 0xFF4FC3, 0xFFFFFF, violet }, 300, 0.75)
	smoke(d, t - 3.04, if o.Low then 6 else 10, 0xD9B3F5, 0.9, 77)
	local glow = smooth(ramp(t, 3.02, 3.2)) * (1 - 0.8 * ramp(t, 3.9, 4.4))
	shaft(d, V(0, 0.55, 0), V(0.4, 7.5, -0.6), 1.4, 3.6, violet, 1 - 0.5 * glow, 1)
	lamp(d, V(0, 2.4, -2.2), violet, 14, 1.1 * glow)
	if s.Prize and t > 3.1 then
		halo(d, (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0), s.Camera.Position, 12, 2.9, 0xF0A6FF, 1 - 0.6 * smooth(ramp(t, 3.7, 4.0)), t * 0.6)
	end
	money(d, t - 3.04, if o.Low then 5 else 10, if o.Low then 5 else 10, 1.15, 51)
	local gale = { Lean = 24, HX = 14, HY = -16, HZ = 6 * math.sin(t * 31), EE = 34 + 5 * math.sin(t * 38), ED = -34 + 5 * math.sin(t * 41), EX = 30, ADx = -14, ADy = 6, AEx = -14, AEy = -6, Tail = 26 + 6 * math.sin(t * 29), Z = 0.12 }
	s.Ze = acted(t, {
		{ 0, WATCH }, { 0.58, startled(t - 0.58), 0.08 }, { 0.95, { HY = -22, HX = 2, Lean = 7, ADx = 48, ADy = 40, AEx = 48, AEy = -40, HZ = 2.5 * math.sin(t * 44), EE = 20, ED = -20 }, 0.2 }, -- tremendo, de patas juntas
		{ 2.5, gale, 0.15 }, { 3.2, startled(t - 3.2), 0.15 }, { 3.75, clap(t), 0.2 },
	})
	s.Ze.X = 0.4 + (BESIDE - 0.4) * smooth(ramp(t, 0.05, 0.42))
	s.Tint = 0xB04DFF
end

-- a câmera lenta dos três cadeados: o tempo dos estilhaços anda devagar e depois volta ao normal
local function flow(t: number): number
	return if t < 2.3 then t elseif t < 3.52 then 2.3 + (t - 2.3) * 0.2 else 2.544 + (t - 3.52)
end
MalaActs.Flow = flow

function SCENES.Lendaria(t, s, o)
	local d, gold = s.Draw, 0xFFD24A
	s.Dim = 0.9 * smooth(ramp(t, 0.02, 0.42)) * (1 - 0.5 * smooth(ramp(t, 3.6, 4.1)))
	local rumble = 0.3 * ramp(t, 0.8, 2.3) * (if t < 3.6 then 1 else 0)
	s.Case = shake(t, { { 0.95, 0.6, 0.2 }, { 1.35, 0.8, 0.22 }, { 1.7, 1, 0.22 }, { 1.95, 1.1, 0.2 }, { 2.12, 1.2, 0.18 }, { 3.6, 0.9, 0.3 } }) * turn(0, 0, math.sin(t * 57) * 2 * rumble)
	-- o canhão de luz: acende num estalo, em cima da mala; depois acompanha quem ergue o prêmio
	local on = if t < 0.42 then 0 elseif t < 0.5 then 0.5 else 1
	local follow = smooth(ramp(t, 4.5, 5.0))
	local aim = V(0, 0, -0.1):Lerp(V(0.9, FLOOR + 0.05, -3.1), follow)
	local near = hump(t, 1.7, 5.4) ^ 0.35 * (if t > 3.5 then 1 - ramp(t, 3.5, 4.2) else 1) -- de perto o facho lavaria a mala
	shaft(d, V(0.3, 10.5, -2.2), aim + V(0, 0.1, 0), 0.7, 3.9, 0xFFF3CF, 1 - 0.5 * on * (1 - 0.8 * near), 1 - 0.13 * on * (1 - 0.9 * near))
	part(d, "Cylinder", CFrame.new(aim + V(0, 0.045, 0)) * turn(0, 0, 90), V(0.02, 3.5 + follow, 2.0 + 2.4 * follow), 0xFFF3CF, "Neon", 1 - 0.32 * on * (1 - 0.6 * near))
	lamp(d, V(0.2, 3.2, -3.0):Lerp(V(0.6, 2.6, -6.6), follow), 0xFFF1CC, 11, 0.85 * on * (1 - 0.45 * near))
	-- os feixes de ouro girando pelas frestas
	local power = smooth(ramp(t, 0.75, 2.2)) * (1 - ramp(t, 3.6, 3.75))
	if power > 0.01 then
		local n = if o.Low then 7 else 12
		for i = 1, n do
			local a = 2 * math.pi * i / n + t * 0.9
			local up = math.sin(a)
			local dir = V(math.cos(a), if up > 0 then up else up * 0.34, -0.42).Unit
			local from = V(math.cos(a) * 0.95, 0.64, -0.44)
			local far = (2.2 + 2.6 * power) * (if i % 2 == 0 then 1 else 0.68) * (1 - 0.3 * near)
			shaft(d, from, from + dir * far, 0.09, 0.62 + 0.4 * power, if i % 3 == 0 then 0xFFF3C4 else gold, 1 - 0.66 * power * (0.8 + 0.2 * math.sin(t * 17 + i)) * (1 - 0.45 * near), 1)
		end
		lamp(d, V(0, 1.0, -2.0), gold, 9, 0.5 * power * (1 - 0.75 * near))
	end
	-- os três cadeados, em câmera lenta
	for n, hour in { 2.3, 2.8, 3.28 } do
		local age = flow(t) - flow(hour)
		s.Moves["Cadeado" .. n] = if t >= hour then lock("Lendaria", n, age, s.Case) else nil
		if t >= hour then
			local p = v3(MalaPose.Locks.Lendaria[n]) + V(0, -0.22, -0.2)
			sparks(d, p, age * 1.6, if o.Low then 10 else 22, 1.5, { 0xFFE27A, 0xFFFFFF, 0xFFB01F, 0xE8264F }, 200 + 40 * n, 0.55)
			flash(s, p, t - hour, 0.2, 0.42, 0xFFF3C4, 0.7, 0.18)
			glint(d, p + V(0, 0, -0.35), 1.7 * (1 - ramp(t - hour, 0, 0.34)), 0xFFFFFF, 0.1 + 0.9 * ramp(t - hour, 0.1, 0.34), 20 * n + t * 60)
		end
	end
	-- abre como uma flor: a tampa cai para trás e as pétalas de luz se desdobram
	local open = ramp(t, 3.6, 4.05)
	s.Moves.Tampa = lid("Lendaria", 118 * (if open > 0 then back(open) else 0))
	local bloom, gone = ramp(t, 3.58, 4.15), ramp(t, 4.6, 5.0)
	if bloom > 0 and gone < 1 then
		for ring = 0, 1 do
			for i = 0, 7 do
				local a = 45 * i + 22.5 * ring
				local w = back(math.clamp(bloom * 1.25 - 0.12 * ring, 0, 1))
				local long = (1.75 - 0.35 * ring) * (0.2 + 0.8 * math.min(1, w))
				local root = V(math.sin(math.rad(a)) * 0.72, 0.6, math.cos(math.rad(a)) * 0.3)
				part(d, "Ball", CFrame.new(root) * turn(0, a, 0) * turn((26 + 46 * (1 - ring * 0.45)) * w, 0, 0) * CFrame.new(0, long / 2, 0),
					V(0.95 - 0.2 * ring, long, 0.12), if ring == 0 then 0xFFB400 else 0xFFDF5E, nil, 0.06 + 0.12 * ring + 0.9 * gone)
			end
		end
	end
	flash(s, V(0, 1.1, -0.2), t - 3.6, 0.6, 1.8, 0xFFF6D2, 3.4, 0.85)
	local glow = smooth(ramp(t, 3.6, 3.9)) * (1 - 0.7 * ramp(t, 4.8, 5.3))
	shaft(d, V(0, 0.55, 0), V(0, 9, 0), 1.5, 4.4, 0xFFE79A, 1 - 0.6 * glow, 1)
	lamp(d, V(0, 2.8, -2.4), gold, 17, 1.1 * glow)
	if s.Prize and t > 3.6 then
		local mid = (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0)
		local show = smooth(ramp(t, 3.7, 4.2))
		halo(d, mid, s.Camera.Position, if o.Low then 10 else 16, 4.4, gold, 1 - 0.72 * show, t * 0.55)
		halo(d, mid, s.Camera.Position, if o.Low then 0 else 8, 2.6, 0xFFFFFF, 1 - 0.55 * show, -t * 0.8)
		lamp(d, mid + V(0, 0.4, -2.2), 0xFFE9A8, 11, 0.6 * show)
		for i = 1, 3 do -- os brilhos que piscam em volta dele
			local u = (t * 1.6 + i / 3) % 1
			local a = i * 2.1 + math.floor(t * 1.6 + i / 3) * 1.9
			glint(d, mid + V(math.cos(a) * 0.95, math.sin(a) * 0.8, -0.7), 0.85 * math.sin(math.pi * u) * show, 0xFFFFFF, 0.1, 45 * u)
		end
	end
	confetti(d, t - 3.72, if o.Low then 18 else 40, 5, 2.4)
	confetti(d, t - 4.78, if o.Low then 12 else 30, 61, 2)
	money(d, t - 3.66, 0, if o.Low then 10 else 24, 1.25, 71) -- só moeda de ouro: a nota verde esconderia o prêmio
	-- o Zé: leva um susto, joga as ferramentas para o alto e some embaixo da bancada, só com as orelhas de fora
	local peek = hump(t, 2.36, 2.75) * 0.24 + hump(t, 2.86, 3.24) * 0.24
	local tremble = 0.02 * math.sin(t * 60)
	local hidden: MalaPose.Pose = { Y = -MalaPose.Lift - 1.86 + peek + tremble, HX = -4, EE = 10 + 5 * math.sin(t * 47), ED = -10 + 5 * math.sin(t * 43), ADx = 88, ADy = 26, AEx = 88, AEy = -26 }
	s.Ze = acted(t, {
		{ 0, WATCH }, { 0.44, startled(t - 0.44), 0.08 }, { 0.8, hidden, 0.24 }, { 4.5, { Y = -1.1, HX = 12, HY = -10, EE = -8, ED = 8, ADx = -10, AEx = -10 }, 0.25 }, { 4.95, clap(t), 0.2 },
	})
	s.Ze.X = 0.4 + (BESIDE - 0.4) * smooth(ramp(t, 0.05, 0.42))
	if t > 0.5 and t < 1.6 then
		for i, name in { "GazuaMartelo", "GazuaFerro" } do
			local age = t - 0.5
			local from = V(BESIDE + (if i == 1 then 0.8 else -0.8), 1.6, 0.7)
			local at = fly(from, V(if i == 1 then 0.9 else -1.3, 8.4 - i, 0.25), age, FLOOR + 0.2, 21, 0.3)
			table.insert(d.Parts, { Tool = name, At = CFrame.new(at) * turn(620 * age, 0, (if i == 1 then 400 else -300) * age) })
		end
	end
	s.Tint = gold
end

---------------------------------------------------------------------
-- O instante inteiro
---------------------------------------------------------------------

function MalaActs.At(kind: string, t: number, opts: any): State
	local act = BODY[kind]
	t = math.clamp(t, 0, MalaActs.Length[kind])
	local body = if opts.Rig then RobPose.Solve(act, opts.Rig, "Enter", t, opts.Home) else nil
	local cam, fov = camera(kind, t, opts.Aspect or 16 / 9)
	local rise = smooth(ramp(t, MalaActs.Grab[kind] - 0.8, MalaActs.Grab[kind]))
	local prize = if body then body.Item else CFrame.new(0.2, 0.1 + 1.8 * rise, -0.6 * rise) * turn(0, 360 * rise, 0)
	local state: State = {
		Case = CFrame.new(0, 0, 0), Other = CFrame.new(0, 0, 0), Moves = {}, Ze = {}, Tool = nil, Prize = prize, PrizeScale = if body then body.ItemScale else 0.35 + 0.65 * rise,
		Draw = blank(), Dim = 0, Glare = 0, Tint = 0, Body = body, Camera = cam, Fov = fov,
	}
	SCENES[kind](t, state, opts)
	state.Moves.Alca = state.Moves.Alca or state.Moves.Tampa -- a alça anda com a tampa
	-- as duas malas trocam de lugar num pulinho
	local from, w = MalaPose.Slots[opts.Slot], smooth(ramp(t, 0.02, 0.32))
	state.Case = CFrame.new(from * (1 - w), if from == 0 then 0 else 0.7 * hump(t, 0.02, 0.32), 0) * state.Case
	state.Other = CFrame.new(from * w, 0.35 * hump(t, 0.02, 0.32), 0)
	return state
end

-- sem cinema (menos movimento): a tampa abre devagar, o prêmio sobe e para no ar
function MalaActs.Calm(kind: string, t: number): any
	local u, rise = smooth(ramp(t, 0.1, 0.55)), smooth(ramp(t, 0.4, 1.0))
	local moves: { [string]: any } = { Tampa = lid(kind, 108 * u), Alca = lid(kind, 108 * u), Corrente = if t > 0.1 then false else nil }
	for n in MalaPose.Locks[kind] do
		moves["Cadeado" .. n] = if t > 0.1 then false else nil
	end
	return { Case = CFrame.new(0, 0, 0), Moves = moves, Prize = CFrame.new(0, 0.1 + 1.5 * rise, -0.3 * rise), PrizeScale = 0.35 + 0.65 * rise }
end

return MalaActs
