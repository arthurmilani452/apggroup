--[[
	MalaActs: as quatro cenas de abrir mala (Config.Malas), em números. Puro: só CFrame e Vector3; o instante inteiro sai de uma conta só, então a cena é
	a mesma no jogo (MalaScene), nas fotos de estudo (tools/preview/mala.py) e nos testes. Quanto mais rara, mais comprida e mais bonita:
	  Comum     a mala treme três vezes, o cadeado estoura e quica, a tampa abre num "ploc" e salta dinheiro
	  Rara      vaza luz azul das frestas, os dois cadeados estouram com a câmera chegando perto, a fumaça, o prêmio sobe girando
	  Epica     o salão escurece, raio roxo, a corrente rebenta elo por elo, a ventania empurra a pessoa, a tampa voa e o prêmio cai na mão
	  Lendaria  o escuro e o canhão de luz, os feixes de ouro; o Zé dá o último toque com a gazua e tapa os ouvidos, os três cadeados estouram em
	            câmera lenta e jogam a pessoa para trás, a mala abre como flor, o prêmio sobe no clarão e ela ergue ele com a câmera dando a volta
	  Amanha    (a do amanhã, Config.Tomorrow) a da comum, de noite: a martelada acorda a lua que dorme na tranca, ela sobe e vai embora, e amanhece
	Em todas a pessoa trabalha junto (a mão no cadeado, o susto), o Zé Gazua aparece do começo ao fim, e o último segundo é do prêmio: erguido,
	parado e de frente para a câmera.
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

MalaActs.Length = { Comum = 2.6, Rara = 3.4, Epica = 4.4, Lendaria = 5.8, Amanha = 3 }
MalaActs.CalmLength = 1.4
MalaActs.Big = { Comum = 1.4, Rara = 1.6, Epica = 1.8, Lendaria = 2.1, Amanha = 1.6 } -- o maior lado do prêmio na cena
MalaActs.Grab = { Comum = 1.5, Rara = 2.3, Epica = 3.25, Lendaria = 4.28, Amanha = 1.5 } -- a hora em que ele chega na mão
MalaActs.Light = { Comum = 0xFFE9A8, Rara = 0x6FD2FF, Epica = 0xE06BFF, Lendaria = 0xFFE27A, Amanha = 0xFFE08A }

-- as batidas: o som e o tranco da câmera de cada hora
MalaActs.Beats = {
	Comum = { { 0.3, "Land", 0.2 }, { 0.46, "Tap", 0.2 }, { 0.68, "Tap", 0.3 }, { 1.0, "Lock", 0.8 }, { 1.16, "Lid", 0.7 }, { 1.5, "Prize", 0.3 } },
	Rara = {
		{ 0.3, "Land", 0.2 }, { 0.31, "Leak", 0 }, { 0.6, "Shake", 0.25 }, { 0.82, "Shake", 0.3 }, { 0.94, "Click", 0.1 }, { 1.0, "Lock", 0.8 }, { 1.35, "Lock", 0.9 },
		{ 1.72, "Lid", 0.9 }, { 1.74, "Smoke", 0 }, { 1.8, "Rise", 0 }, { 2.3, "Prize", 0.35 },
	},
	Epica = {
		{ 0.05, "Dark", 0 }, { 0.32, "Land", 0.2 }, { 0.5, "Bolt", 0.4 }, { 0.8, "Bolt", 0.5 }, { 1.0, "Link", 0.3 }, { 1.17, "Link", 0.3 }, { 1.34, "Link", 0.35 }, { 1.51, "Link", 0.4 },
		{ 1.68, "Link", 0.6 }, { 1.86, "Lock", 0.7 }, { 1.95, "Lock", 0.75 }, { 2.04, "Lock", 0.8 }, { 2.1, "Wind", 0 }, { 2.6, "Blast", 1.3 }, { 3.25, "Prize", 0.5 },
	},
	Lendaria = {
		{ 0.05, "Dark", 0 }, { 0.42, "Spot", 0.35 }, { 0.44, "Land", 0.2 }, { 0.95, "Thump", 0.3 }, { 1.3, "Thump", 0.4 }, { 1.62, "Thump", 0.5 }, { 1.9, "Click", 0.12 },
		{ 2.05, "Slow", 0.7 }, { 2.45, "Slow", 0.9 }, { 2.85, "Slow", 0.8 }, { 3.2, "Bloom", 1.3 }, { 3.36, "Fall", 0.5 }, { 4.28, "Glory", 0.5 }, { 4.9, "Clap", 0 }, { 5.25, "Clap", 0 },
	},
	Amanha = { { 0.3, "Land", 0.2 }, { 0.46, "Tap", 0.2 }, { 0.68, "Tap", 0.3 }, { 1.0, "Wake", 0.6 }, { 1.16, "Lid", 0.7 }, { 1.5, "Prize", 0.3 } },
}
MalaActs.Sounds = {
	Land = { { "Throw", 0.35, 1.2 } }, Tap = { { "Hit_TacoMadeira", 0.35, 1.8 } }, Shake = { { "Gaveta", 0.45, 1.5 } }, Lock = { { "Hit_PeDeCabra", 0.6, 1.35 }, { "Glass_Pop", 0.5, 0.8 } }, Lid = { { "Gaveta", 0.8, 0.9 }, { "Tchaching", 0.6, 1 } },
	Leak = { { "Decoder", 0.35, 0.8 } }, Smoke = { { "Smoke", 0.5, 1.1 } }, Rise = { { "LevelUp", 0.4, 1.15 } }, Prize = { { "Grab_Raro", 0.8, 1 }, { "Notas", 0.5, 1 } },
	Dark = { { "Heist", 0.35, 0.7 } }, Bolt = { { "Tracer", 0.6, 0.6 } }, Link = { { "Pistons", 0.5, 1.6 } }, Wind = { { "Smoke", 0.8, 0.6 } }, Blast = { { "Hit_TacoMadeira", 0.8, 0.7 }, { "Glass_Break", 0.5, 0.8 } },
	Spot = { { "Gaveta", 0.7, 0.6 } }, Hide = { { "Slip", 0.5, 1.2 } }, Thump = { { "Hit_Chinelo", 0.5, 0.5 } }, Slow = { { "Hit_PeDeCabra", 0.7, 0.7 }, { "Glass_Crack", 0.5, 0.6 } },
	Click = { { "UiEquip", 0.9, 1.3 }, { "Glass_Cut", 0.4, 1.4 } }, Fall = { { "Hit_Chinelo", 0.6, 0.6 } },
	Bloom = { { "Legendary", 1, 1 }, { "Glass_Pop", 0.6, 0.6 } }, Glory = { { "Grab_Lendario", 1, 1 }, { "Tchaching", 0.7, 1 } }, Clap = { { "Hit_Chinelo", 0.25, 1.5 } },
	Wake = { { "Glass_Pop", 0.6, 1.25 }, { "LevelUp", 0.45, 1.35 } },
}

---------------------------------------------------------------------
-- O corpo de quem abre (no jeito do RobPose: C = a mala, M = o chão embaixo dele, B = o peito, I = o prêmio) e as câmeras
---------------------------------------------------------------------

local BODY: { [string]: any } = {
	Comum = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			-- segura a mala com uma mão e, com medo do martelo, tapa o rosto com a outra
			{ T = 0.3, Arc = 1.0, Mark = { 2.05, FLOOR, -2.25, 118 }, Waist = { -6, 0, 0 }, R = { "B", 1.0, -0.2, -1.0 }, L = { "B", -0.9, -0.2, -1.1 } },
			{ T = 0.42, Mark = { 1.95, FLOOR, -2.1, 116 }, Waist = { -18, -10, 0 }, Neck = { 6, -4, 0 }, L = { "C", 0.78, 0.82, -0.5 }, R = { "B", 0.5, 0.95, -1.1 }, RF = { "M", 0.55, 0, 0.35 }, LF = { "M", -0.5, 0, -0.35 } },
			{ T = 0.5, Ease = "Out", Root = { 0, 0, 0, 0, 0.1, 0 }, Neck = { 10, -4, 6 } },
			{ T = 0.68, Root = { 0, 0, 0, 0, 0, 0 }, Neck = { 6, -4, -4 } },
			{ T = 0.9, Waist = { -10, -4, 6 }, Neck = { 16, -14, 0 }, L = { "C", 0.8, 0.82, -0.5 }, R = { "B", 0.25, 1.2, -1.05 }, Root = { 0, 0, 0, 0, -0.15, 0 } }, -- olha o martelo lá no alto
			{ T = 1.0, Waist = { -12, 6, 10 }, Neck = { -8, 16, 12 }, L = { "C", 0.8, 0.82, -0.5 }, R = { "B", 0.1, 1.25, -1.0 }, Root = { 0, 0, 0, 0, -0.25, 0 } }, -- vira o rosto
			{ T = 1.14, Ease = "Out", Mark = { 2.2, FLOOR + 0.55, -2.35, 74 }, Waist = { 10, 0, 0 }, Neck = { 6, 14, 0 }, L = { "B", -1.5, 1.2, -0.6 }, R = { "B", 1.55, 1.1, -0.4 }, Root = { 8, 0, 0, 0, 0, 0 }, RF = { "H", 0.55, -1.75, -0.2, 0 }, LF = { "H", -0.55, -1.6, -0.5, 10 } }, -- o pulo do susto
			{ T = 1.28, Ease = "In", Mark = { 2.15, FLOOR, -2.4, 80 }, Root = { 0, 0, 0, 0, -0.2, 0 }, Waist = { -4, 0, 0 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 }, Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			-- o prêmio salta e ela pega no ar, com as duas mãos
			{ T = 1.42, Ease = "Out", Item = { "C", 0.55, 2.0, -0.95, 0, 200, 0 }, Fit = 0.15, Neck = { 20, -6, 0 }, R = { "B", 0.9, 0.9, -1.2 }, L = { "B", -0.8, 0.9, -1.2 }, Root = { 0, 0, 0, 0, 0, 0 } },
			{ T = 1.5, Item = { "B", 0.1, 0.75, -1.15, 0, 340, 0 }, Fit = 0, R = { "I", 0.62, 0.0, 0 }, L = { "I", -0.62, 0.0, 0 }, Mark = { 1.95, FLOOR, -2.5, 62 }, Neck = { 6, 0, 0 } },
			-- mostra do lado do rosto, parado, e comemora com o outro punho
			{ T = 1.68, Ease = "Back", Mark = { 1.55, FLOOR, -2.75, 36 }, Item = { "B", 1.12, 1.0, -0.78, 0, 360, 0 }, R = { "I", 0.0, -0.08, 0.05 }, L = { "B", -1.45, 1.05, -0.45 }, Waist = { 4, 0, -3 }, Neck = { 6, -6, 4 } },
			{ T = 1.86, L = { "B", -1.15, -0.15, -0.9 } },
			{ T = 2.04, L = { "B", -1.4, 1.0, -0.5 } },
			{ T = 2.6, Item = { "B", 1.12, 1.0, -0.78, 0, 360, 0 }, R = { "I", 0.0, -0.08, 0.05 }, L = { "B", -1.35, 0.9, -0.55 }, Waist = { 3, 0, 2 }, Neck = { 4, 6, -5 }, Mark = { 1.55, FLOOR, -2.75, 31 } },
		},
		Shots = {
			{ 0, 1.08, { -4.9, 1.95, -6.9 }, { 0.15, 1.45, -1.05 }, 50, { -4.4, 1.65, -6.0 }, { 0.1, 1.5, -1.05 }, 50 },
			{ 1.08, 2.6, { -3.3, 1.0, -7.2 }, { 0.6, 1.35, -1.8 }, 53, { -2.4, 1.05, -7.7 }, { 0.62, 1.5, -2.1 }, 46 },
		},
	},
	Rara = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.3, Arc = 1.0, Mark = { 2.1, FLOOR, -2.3, 118 }, Waist = { -6, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.0, -0.2, -1.0 }, L = { "B", -0.9, -0.2, -1.1 } },
			-- puxa o cadeado do lado dela, com a outra mão na frente da luz azul
			{ T = 0.56, Mark = { 1.98, FLOOR, -2.1, 116 }, Waist = { -20, -10, 0 }, Neck = { 8, -10, 4 }, L = { "C", 0.7, 0.34, -0.8 }, R = { "B", 0.55, 0.9, -1.1 }, RF = { "M", 0.55, 0, 0.35 }, LF = { "M", -0.5, 0, -0.35 } },
			{ T = 0.7, Waist = { -10, -14, 3 }, L = { "C", 0.82, 0.42, -0.98 }, Neck = { 6, -10, -5 }, Root = { 4, 0, 0, 0, -0.08, 0 } },
			{ T = 0.86, Waist = { -20, -8, -2 }, L = { "C", 0.7, 0.34, -0.82 }, Neck = { 10, -14, 4 }, Root = { 0, 0, 0, 0, -0.08, 0 } },
			{ T = 1.1, Ease = "Out", Waist = { -4, -14, 4 }, L = { "C", 0.8, 0.42, -0.94 }, Neck = { 12, -18, -4 }, Root = { 7, 0, 0, 0, -0.05, 0 }, R = { "B", 0.9, 0.55, -1.0 } }, -- o do Zé foi: agora é o dela
			{ T = 1.33, Waist = { 2, -14, 5 }, L = { "C", 0.84, 0.44, -0.96 }, Neck = { 8, -12, -8 }, Root = { 13, 0, 0, 0, -0.12, 0 }, Mark = { 2.05, FLOOR, -2.15, 116 } },
			-- solta de repente: dois passos para trás, rodando os braços
			{ T = 1.5, Ease = "Out", Mark = { 2.7, FLOOR, -2.5, 108 }, Root = { 20, 0, 4, 0, -0.1, 0 }, Waist = { 10, 0, 0 }, L = { "B", -1.5, 1.1, -0.7 }, R = { "B", 1.5, 0.4, -0.9 }, RF = { "M", 0.6, 0.45, -0.9, 20 }, LF = { "M", -0.5, 0, 0.35 }, Neck = { 0, -6, 0 } },
			{ T = 1.7, Mark = { 2.6, FLOOR, -2.5, 104 }, Root = { 2, 0, 0, 0, -0.15, 0 }, Waist = { -2, 0, 0 }, L = { "B", -1.2, 0.2, -0.9 }, R = { "B", 1.2, 0.9, -0.8 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 1.74, Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			-- o prêmio sobe girando e ela vai buscar
			{ T = 2.1, Ease = "Out", Item = { "C", 0.5, 2.0, -0.9, 0, 560, 0 }, Fit = 0, Mark = { 2.2, FLOOR, -2.5, 92 }, Root = { 0, 0, 0, 0, 0, 0 }, Neck = { 22, -8, 0 }, R = { "B", 0.75, 0.7, -1.25 }, L = { "B", -0.75, 0.7, -1.25 } },
			{ T = 2.3, Item = { "B", 0, 0.45, -1.3, 0, 700, 0 }, R = { "I", 0.75, 0.05, 0 }, L = { "I", -0.75, 0.05, 0 }, Mark = { 1.75, FLOOR, -2.75, 56 }, Neck = { 2, 0, 0 } },
			-- estende para a câmera, na altura do peito, e fica
			{ T = 2.46, Ease = "Back", Mark = { 1.5, FLOOR, -3.0, 32 }, Item = { "B", 0, -0.66, -1.42, 0, 720, 0 }, R = { "I", 0.6, 0.02, 0.1 }, L = { "I", -0.6, 0.02, 0.1 }, Waist = { 5, 0, 0 }, Neck = { 5, 0, 5 }, RF = { "M", 0.7, 0, -0.1 }, LF = { "M", -0.7, 0, 0.1 } },
			{ T = 3.4, Item = { "B", 0, -0.66, -1.42, 0, 720, 0 }, R = { "I", 0.6, 0.02, 0.1 }, L = { "I", -0.6, 0.02, 0.1 }, Waist = { 4, 0, 2 }, Neck = { 4, 0, -5 }, Mark = { 1.5, FLOOR, -3.0, 27 } },
		},
		Shots = {
			{ 0, 0.94, { -5.0, 2.1, -7.2 }, { 0.2, 1.4, -1.05 }, 50, { -4.5, 1.6, -6.1 }, { 0.1, 1.45, -1.05 }, 49 },
			{ 0.94, 1.36, { -3.7, 1.1, -5.7 }, { 0.15, 1.35, -0.8 }, 53, { -3.5, 1.0, -5.5 }, { 0.3, 1.3, -0.9 }, 51 },
			{ 1.36, 2.2, { -4.5, 0.7, -6.4 }, { 0.55, 1.05, -1.5 }, 52, { -4.0, 0.35, -7.0 }, { 0.55, 1.35, -1.55 }, 53 },
			{ 2.2, 3.4, { -3.2, 0.85, -7.6 }, { 0.55, 1.1, -2.0 }, 53, { -2.4, 0.95, -8.1 }, { 0.62, 1.05, -2.3 }, 45 },
		},
	},
	Epica = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.32, Arc = 1.0, Mark = { 2.2, FLOOR, -2.35, 118 }, Waist = { -6, 0, 0 }, R = { "B", 1.0, -0.2, -1.0 }, L = { "B", -0.9, -0.2, -1.1 }, Neck = { 0, 0, 0 } },
			{ T = 0.5, Waist = { -10, 0, 0 } },
			{ T = 0.6, Ease = "Out", Waist = { 8, -4, 0 }, Neck = { 8, -4, 0 }, R = { "B", 1.3, 0.9, -0.8 }, L = { "B", -1.3, 0.8, -0.8 }, Mark = { 2.35, FLOOR, -2.4, 116 } },
			-- o cabo de guerra: agarra a corrente e puxa, elo por elo
			{ T = 0.84, Mark = { 2.75, FLOOR, -2.5, 116 }, Waist = { -18, -8, 0 }, Neck = { 6, -8, 0 }, L = { "C", 1.5, 0.75, -1.2 }, R = { "C", 1.85, 0.68, -1.55 }, RF = { "M", 0.55, 0, 0.45 }, LF = { "M", -0.5, 0, -0.6 }, Root = { 0, 0, 0, 0, -0.1, 0 } },
			{ T = 1.0, Ease = "Out", Mark = { 2.95, FLOOR, -2.6, 116 }, Root = { 12, 0, 0, 0, -0.28, 0 }, Waist = { -2, -8, 0 }, L = { "C", 1.6, 0.78, -1.25 }, R = { "C", 1.95, 0.7, -1.62 }, Neck = { -4, -8, 6 } },
			{ T = 1.17, Mark = { 3.05, FLOOR, -2.65, 116 }, Root = { 15, 0, 0, 0, -0.32, 0 }, L = { "C", 1.68, 0.8, -1.28 }, R = { "C", 2.03, 0.72, -1.66 }, Neck = { -2, -8, -6 } },
			{ T = 1.34, Mark = { 3.15, FLOOR, -2.7, 116 }, Root = { 18, 0, 0, 0, -0.36, 0 }, L = { "C", 1.76, 0.82, -1.32 }, R = { "C", 2.11, 0.74, -1.7 }, Neck = { -4, -8, 6 } },
			{ T = 1.51, Mark = { 3.25, FLOOR, -2.75, 116 }, Root = { 21, 0, 0, 0, -0.4, 0 }, L = { "C", 1.84, 0.84, -1.36 }, R = { "C", 2.19, 0.76, -1.74 }, Neck = { -6, -8, -6 } },
			{ T = 1.67, Mark = { 3.35, FLOOR, -2.8, 116 }, Root = { 24, 0, 0, 0, -0.44, 0 }, Waist = { 2, -8, 0 }, L = { "C", 1.92, 0.86, -1.4 }, R = { "C", 2.27, 0.78, -1.78 }, RF = { "M", 0.55, 0, 0.45 }, LF = { "M", -0.5, 0, -0.6 }, Neck = { -2, -8, 0 } },
			-- a corrente rebenta: tropeça para trás com os braços rodando
			{ T = 1.84, Ease = "Out", Mark = { 3.75, FLOOR, -3.0, 110 }, Root = { 26, 0, 5, 0, -0.2, 0 }, Waist = { 10, 0, 0 }, L = { "B", -1.55, 1.1, -0.6 }, R = { "B", 1.6, 0.9, -0.7 }, RF = { "M", 0.6, 0.55, -1.0, 24 }, LF = { "M", -0.5, 0, 0.45 }, Neck = { 4, -6, 0 } },
			{ T = 2.08, Mark = { 3.3, FLOOR, -2.8, 114 }, Root = { 0, 0, 0, 0, -0.15, 0 }, Waist = { -4, 0, 0 }, R = { "B", 0.5, 0.85, -0.95 }, L = { "B", -0.6, 0.7, -0.95 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.55, 0, 0.1 }, Neck = { 0, 0, 0 } },
			-- a ventania: o braço na frente do rosto, o corpo jogado para a frente e o pé escorregando
			{ T = 2.24, Ease = "Out", Root = { -20, 0, 0, 0, -0.35, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 }, R = { "B", 0.15, 0.95, -1.1 }, L = { "B", -1.1, -0.2, 0.9 }, RF = { "M", 0.6, 0, -0.7 }, LF = { "M", -0.6, 0, 1.2, -18 } },
			{ T = 2.58, Ease = "Linear", Mark = { 3.45, FLOOR, -2.85, 114 }, Root = { -25, 0, 0, 0, -0.42, 0 }, R = { "B", 0.05, 1.0, -1.05 }, L = { "B", -1.35, 0.3, 1.1 }, Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 2.76, Ease = "Out", Mark = { 3.4, FLOOR, -3.0, 98 }, Root = { 14, 0, 0, 0, -0.1, 0 }, Waist = { 10, 0, 0 }, Neck = { 14, 0, 0 }, R = { "B", 1.5, 0.9, -0.7 }, L = { "B", -1.5, 0.9, -0.6 }, RF = { "M", 0.6, 0, 0.2 }, LF = { "M", -0.6, 0, 0.5 }, Item = { "C", 0.9, 4.9, -1.6, 90, 260, 0 }, Fit = 0 },
			{ T = 3.0, Ease = "Out", Item = { "C", 1.5, 5.6, -2.5, 180, 420, 0 }, Root = { 0, 0, 0, 0, -0.15, 0 }, Mark = { 2.7, FLOOR, -3.0, 66 }, Waist = { 8, 0, 0 }, Neck = { 28, 0, 0 }, R = { "B", 0.9, 1.8, -0.6 }, L = { "B", -1.0, 1.4, -0.7 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 } },
			{ T = 3.25, Ease = "In", Item = { "B", 0.75, 1.9, -0.35, 360, 540, 0 }, R = { "I", 0.0, -0.05, 0 }, Mark = { 2.05, FLOOR, -3.0, 44 }, Waist = { 5, 0, -4 }, Neck = { 18, 0, 0 } },
			-- cai na mão, afunda com o peso e levanta
			{ T = 3.34, Ease = "Out", Root = { 0, 0, 0, 0, -0.6, 0 }, Item = { "B", 0.75, 1.55, -0.5, 360, 540, 0 }, R = { "I", 0.0, -0.05, 0 }, L = { "B", -1.4, 0.2, -0.6 }, RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 } },
			{ T = 3.5, Ease = "Back", Root = { 0, 0, 0, 0, 0, 0 }, Item = { "B", 0.72, 1.95, -0.3, 360, 720, 0 }, R = { "I", 0.0, -0.05, 0 }, L = { "B", -1.1, -0.9, -0.35 }, Waist = { 4, 4, 4 }, Neck = { 10, -6, 0 }, Mark = { 1.75, FLOOR, -3.0, 30 } },
			{ T = 4.4, Item = { "B", 0.72, 1.95, -0.3, 360, 720, 0 }, R = { "I", 0.0, -0.05, 0 }, Neck = { 6, 4, 4 }, Waist = { 3, 4, 1 }, Mark = { 1.75, FLOOR, -3.0, 24 } },
		},
		Shots = {
			{ 0, 0.9, { -5.1, 2.6, -8.1 }, { 0.3, 1.35, -1.1 }, 50, { -4.7, 1.8, -6.9 }, { 0.25, 1.4, -1.2 }, 50 },
			{ 0.9, 1.82, { -4.2, 1.35, -6.6 }, { 0.75, 1.3, -1.5 }, 51, { -3.9, 1.1, -6.5 }, { 0.95, 1.2, -1.6 }, 51 },
			{ 1.82, 2.12, { -3.6, 0.95, -5.9 }, { 0.5, 1.15, -1.1 }, 52, { -3.5, 0.9, -5.8 }, { 0.5, 1.15, -1.1 }, 51 },
			{ 2.12, 2.7, { -4.9, 0.9, -6.2 }, { 0.95, 0.85, -1.7 }, 55, { -5.3, 1.0, -6.5 }, { 1.05, 0.95, -1.8 }, 57 },
			{ 2.7, 3.65, { -3.2, -0.6, -8.7 }, { 0.75, 1.95, -2.2 }, 60, { -2.4, 0.15, -8.8 }, { 0.8, 2.2, -2.7 }, 47 }, { 3.65, 4.6, { -2.4, 0.15, -8.8 }, { 0.8, 2.2, -2.7 }, 47, { -2.1, 0.25, -8.6 }, { 0.8, 2.25, -2.7 }, 45 },
		},
	},
	Lendaria = {
		Carry = 0.5,
		Keys = {
			{ T = 0, Mark = "Home", Item = { "C", 0, 0.1, 0 }, Fit = 1 },
			{ T = 0.42, Arc = 1.0, Mark = { 2.15, FLOOR, -2.35, 118 }, Waist = { -6, 0, 0 }, Neck = { 2, 0, 0 }, R = { "B", 1.1, -0.4, -0.9 }, L = { "B", -1.0, -0.4, -1.0 } },
			{ T = 0.6, Ease = "Out", Neck = { 20, -10, 0 }, Waist = { 6, 0, 0 } }, -- olha para o canhão de luz
			-- a mão no cadeado do meio, a outra firme na bancada, o corpo inclinado, puxando
			{ T = 0.95, Mark = { 1.95, FLOOR, -2.1, 116 }, Waist = { -24, -10, 0 }, Neck = { 10, -14, 4 }, L = { "C", 0.12, 0.32, -0.84 }, R = { "C", 0.75, 0.02, -1.75 }, RF = { "M", 0.55, 0, 0.35 }, LF = { "M", -0.5, 0, -0.35 } },
			{ T = 1.3, Waist = { -14, -16, 3 }, Neck = { 6, -16, -6 }, L = { "C", 0.2, 0.44, -1.0 }, Root = { 4, 0, 0, 0, -0.1, 0.12 } },
			{ T = 1.62, Waist = { -26, -8, -2 }, Neck = { 10, -14, 6 }, L = { "C", 0.1, 0.3, -0.84 }, Root = { -2, 0, 0, 0, -0.12, 0 } },
			{ T = 1.9, Waist = { -29, -6, -3 }, Neck = { 12, -10, 9 }, L = { "C", 0.08, 0.32, -0.82 }, R = { "C", 0.75, 0.02, -1.75 } }, -- o ouvido colado: "clic"
			{ T = 2.14, Ease = "Out", Waist = { -23, -10, 2 }, Neck = { 16, -14, 0 }, L = { "C", 0.12, 0.34, -0.9 }, R = { "B", 1.2, 0.5, -0.8 }, Root = { 4, 0, 0, 0, 0, 0 } },
			{ T = 2.45, Waist = { -26, -10, 2 }, Neck = { 14, -14, 0 }, L = { "C", 0.12, 0.34, -0.9 }, Mark = { 1.95, FLOOR, -2.1, 116 }, RF = { "M", 0.55, 0, 0.35 }, LF = { "M", -0.5, 0, -0.35 } },
			-- o cadeado dele estoura: voa para trás em câmera lenta, de braços abertos
			{ T = 2.62, Ease = "Out", Mark = { 2.45, FLOOR + 0.55, -2.6, 108 }, Root = { 20, 0, 6, 0, 0, 0 }, Waist = { 12, 0, 0 }, Neck = { 4, -8, 0 }, R = { "B", 1.65, 1.15, -0.85 }, L = { "B", -1.6, 1.2, -0.8 }, RF = { "H", 0.65, -1.7, -1.05, 24 }, LF = { "H", -0.65, -1.6, -0.7, 10 } },
			{ T = 3.16, Ease = "Linear", Mark = { 3.0, FLOOR + 0.6, -3.1, 104 }, Root = { 36, 0, 13, 0, 0, 0 }, R = { "B", 1.85, 0.85, -0.55 }, L = { "B", -1.8, 1.05, -0.5 }, RF = { "H", 0.7, -1.4, -1.4, 42 }, LF = { "H", -0.7, -1.65, -1.05, 24 } },
			-- cai sentado, com o braço na frente do clarão
			{ T = 3.36, Ease = "In", Mark = { 3.15, FLOOR, -3.2, 104 }, Root = { 16, 0, 0, 0, -1.72, 0 }, Waist = { 4, 0, 0 }, RF = { "M", 0.6, 0.12, -1.75, 34 }, LF = { "M", -0.6, 0.12, -1.6, 26 }, L = { "B", -0.55, 1.2, -1.1 }, R = { "B", 1.2, -1.2, 0.9 }, Neck = { 8, 0, 0 } },
			{ T = 3.46, Ease = "Out", Root = { 13, 0, 0, 0, -1.62, 0 } },
			{ T = 3.75, Root = { 12, 0, 0, 0, -1.72, 0 }, Neck = { 16, -10, 0 }, L = { "B", -1.0, 0.3, -1.2 }, R = { "B", 1.2, -1.2, 0.9 }, Item = { "C", 0, 0.1, 0 }, Fit = 1 }, -- de queixo caído
			-- levanta num pulo e agarra o prêmio no ar
			{ T = 4.0, Ease = "Out", Mark = { 2.5, FLOOR, -3.2, 100 }, Root = { -8, 0, 0, 0, -0.45, 0 }, Waist = { -10, 0, 0 }, Neck = { 24, -6, 0 }, R = { "B", 1.0, -0.6, 0.5 }, L = { "B", -1.0, -0.6, 0.5 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 }, Item = { "C", 0.45, 2.1, -0.95, 0, 300, 0 }, Fit = 0 },
			{ T = 4.28, Ease = "Out", Mark = { 1.35, FLOOR + 1.35, -2.75, 60 }, Item = { "B", 0, 1.6, -0.8, 0, 360, 0 }, R = { "I", 0.98, 0.34, 0 }, L = { "I", -0.98, 0.34, 0 }, Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 6, 0, 0 }, RF = { "H", 0.5, -1.7, 0.7, -40 }, LF = { "H", -0.5, -1.6, 0.3, -20 } },
			-- por baixo dele, com as duas mãos: a cara do prêmio fica limpa
			{ T = 4.52, Ease = "In", Mark = { 1.05, FLOOR, -3.1, 26 }, Item = { "B", 0, 2.3, -0.12, 0, 360, 0 }, R = { "I", 0.55, -0.05, 0 }, L = { "I", -0.55, -0.05, 0 }, Waist = { 3, 0, 0 }, Neck = { 12, 0, 0 }, RF = { "M", 0.78, 0, 0 }, LF = { "M", -0.78, 0, 0 } },
			{ T = 4.6, Root = { 0, 0, 0, 0, -0.32, 0 } },
			{ T = 4.76, Ease = "Back", Root = { 0, 0, 0, 0, 0, 0 }, Neck = { 12, 0, 0 } },
			{ T = 5.8, Item = { "B", 0, 2.3, -0.12, 0, 360, 0 }, Mark = { 1.05, FLOOR, -3.1, 19 }, Neck = { 6, -4, 5 }, Waist = { 3, 0, -2 } },
		},
		Shots = {
			{ 0, 0.98, { -5.0, 2.7, -8.3 }, { 0.4, 0.7, -1.0 }, 50, { -4.8, 2.0, -7.1 }, { 0.2, 1.25, -1.1 }, 49 },
			{ 0.98, 2.0, { -4.6, 1.5, -6.1 }, { 0.15, 1.45, -1.1 }, 51, { -4.1, 1.3, -5.5 }, { 0.05, 1.45, -1.0 }, 49 },
			{ 2.0, 2.42, { -3.5, 1.0, -5.3 }, { -0.3, 1.3, -0.7 }, 50, { -3.2, 0.95, -5.1 }, { -0.25, 1.3, -0.8 }, 48 },
			{ 2.42, 3.17, { -5.2, 1.3, -5.0 }, { 0.7, 0.85, -1.8 }, 51, { -5.5, 1.0, -5.2 }, { 0.9, 0.7, -1.9 }, 53 },
			{ 3.17, 4.12, { -3.6, 0.3, -7.9 }, { 0.85, 0.45, -1.4 }, 55, { -3.2, -0.5, -8.4 }, { 0.8, 1.35, -1.6 }, 56 },
		},
		-- no fim, a volta em torno de quem ergue o prêmio (graus: 0 = na frente dele, -90 = do lado -X), e para
		Orbit = { From = 4.12, Till = 4.8, Centre = { 0.55, 2.65, -2.9 }, Radius = 7.6, Rise = -1.3, A = -64, B = -25, Fov = { 54, 47 } },
	},
}
-- a do amanhã: o corpo e a câmera da comum, com o último instante mais comprido
do
	local keys, shots = table.clone(BODY.Comum.Keys), table.clone(BODY.Comum.Shots)
	keys[#keys], shots[#shots] = table.clone(keys[#keys]), table.clone(shots[#shots])
	keys[#keys].T, shots[#shots][2] = MalaActs.Length.Amanha, MalaActs.Length.Amanha
	BODY.Amanha = { Carry = BODY.Comum.Carry, Keys = keys, Shots = shots }
end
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
		local u = ramp(t, orbit.From, orbit.Till)
		local a = math.rad(orbit.A + (orbit.B - orbit.A) * (1 - (1 - u) ^ 2.2) + 5 * ramp(t, orbit.Till - 0.4, MalaActs.Length[kind]))
		look = v3(orbit.Centre)
		pos = look + V(math.sin(a) * orbit.Radius, orbit.Rise, -math.cos(a) * orbit.Radius)
		fov = orbit.Fov[1] + (orbit.Fov[2] - orbit.Fov[1]) * ramp(t, orbit.From, MalaActs.Length[kind]) ^ 0.6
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

-- notas e moedas pulando da mala; somem em `life` segundos, para o último segundo ser só do prêmio
local function money(d: Draw, age: number, bills: number, coins: number, power: number, seed: number, life: number)
	if age < 0 or age > life then
		return
	end
	local fade = ramp(age, life - 0.3, life)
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

local STAGE = -MalaPose.Station -- no vão do lado -X da mala: à direita na tela, a pessoa à esquerda
local mix = MalaPose.Mix
local function clap(t: number): MalaPose.Pose
	local w = 0.5 + 0.5 * math.sin(t * 19)
	return { ADx = 26, ADy = 16 + 40 * w, AEx = 26, AEy = -16 - 40 * w, Lean = 4, HX = 8, HZ = 7 * math.sin(t * 5), Y = 0.24 * math.abs(math.sin(t * 7)), EE = 8, ED = -8, Tail = 16 * math.sin(t * 9) }
end

local function startled(t: number): MalaPose.Pose -- os braços para cima, as orelhas em pé
	return { ADx = 104, ADy = -10, AEx = 104, AEy = 10, Lean = 11, HX = 10, EE = -14, ED = 14, Y = 0.3 * hump(t, 0, 0.3), Tail = 18, HZ = 3 * math.sin(t * 40) }
end

-- uma pose depois da outra: { { hora, pose, em quantos segundos chega } }
local function acted(t: number, list: { { any } }): MalaPose.Pose
	local pose = list[1][2]
	for i = 2, #list do
		pose = mix(pose, list[i][2], smooth(ramp(t, list[i][1], list[i][1] + list[i][3])))
	end
	return pose
end

-- festejando: pula de braços para o alto e bate palma
local function party(t: number): MalaPose.Pose
	local jump = math.abs(math.sin(t * 7.2))
	local up = smooth(ramp(math.sin(t * 3.6), -0.5, 0.5))
	return mix(clap(t), { Y = 0.12 + 0.5 * jump, ADx = 118, ADy = -22, ADz = 12 * math.sin(t * 15), AEx = 118, AEy = 22, AEz = 12 * math.sin(t * 15 + 1), Lean = 3, HX = 12, HZ = 9 * math.sin(t * 7.2), EE = 12 * jump, ED = -12 * jump, Tail = 22 * math.sin(t * 11) }, up)
end

-- as orelhas puxadas para baixo e as patas tapando, a cabeça encolhida e o olho apertado; hit = o susto de cada estouro
local function deaf(t: number, hit: number): MalaPose.Pose
	return {
		ADx = 90 + 2 * math.sin(t * 55), ADy = -26, AEx = 90 - 2 * math.sin(t * 55), AEy = 26, Sink = 0.45 + 0.12 * hit, HX = -4 - 5 * hit, HZ = 2.2 * math.sin(t * 48),
		EE = 112, ED = -112, Lean = 5 + 7 * hit, Lids = 1, Tail = 24 + 6 * math.sin(t * 30), Y = -0.85 + 0.16 * hit, -- agachado atrás da mala
	}
end

local WATCH: MalaPose.Pose = { HY = -26, HX = 0, Lean = -4, EE = 4, ED = -4 }
-- debruçado por cima da mala, com a ponta da gazua no cadeado do lado dele (as contas: a ponta fica a menos de 0,05 do buraco)
local PICK: MalaPose.Pose = { X = -0.19, Y = -0.05, Z = -0.64, Lean = -32.8, Turn = -5.1, Tilt = 5.1, ADx = -17.9, ADy = -7, ADz = 1.8, AEx = -14, AEy = -26, HX = 20, HY = -20, HZ = -6, EE = 6, ED = -6 }

-- a gazua girando no cadeado n daquela mala, com a língua de fora
local function picking(t: number, work: number, kind: string, n: number): MalaPose.Pose
	local w = math.sin(t * 19) * work
	local here, there = MalaPose.Locks[kind][n], MalaPose.Locks.Lendaria[3]
	local x, y, z = here[1] - there[1], here[2] - there[2], here[3] - there[3]
	local pose = mix(PICK, { X = -0.19, Y = -0.02, Z = -0.64, Lean = -32, Turn = -5, Tilt = 7, ADx = -16, ADy = -3, ADz = 9, AEx = -12, AEy = -30, HX = 19, HY = -18, HZ = -13, EE = 12, ED = -10, Tail = 24 }, 0.5 + 0.5 * w)
	pose.X += x
	pose.Y += y
	pose.Z -= z
	return pose
end

-- a martelada na tampa: 0 = encostado, 1 = o braço lá atrás
local function hammer(up: number): MalaPose.Pose
	return { X = 0.16, Y = 0.18 * up, Lean = -8 + 15 * up, Turn = -9 + 6 * up, Tilt = 4, HX = -6 + 14 * up, HY = -18, HZ = -8 + 6 * up, EE = 8 + 10 * up, ED = -8 - 10 * up, ADx = -43 + 150 * up, ADy = 3 - 14 * up, ADz = 11 - 6 * up, AEx = -10 + 40 * up, AEy = -24, Tail = 10 * up }
end

---------------------------------------------------------------------
-- As cenas: cada uma preenche o State daquele instante
---------------------------------------------------------------------

local SCENES: { [string]: (number, State, any) -> () } = {}

-- a martelada: a cena da comum, que a do amanhã repete do jeito dela. glow = a luz de dentro da mala
local function knock(kind: string, glow: number, t: number, s: State, o: any)
	local d = s.Draw
	s.Case = shake(t, { { 0.46, 0.8, 0.2 }, { 0.68, 1.1, 0.22 }, { 1.0, 1.7, 0.2 }, { 1.16, 0.7, 0.3 } })
	s.Moves.Cadeado1 = lock(kind, 1, t - 1.0, s.Case)
	sparks(d, V(0, 0.45, -0.75), t - 1.0, 14, 1.6, { 0xFFD77A, 0xFFFFFF }, 3, 0.45)
	flash(s, V(0, 0.45, -0.7), t - 1.0, 0.2, 0.7, 0xFFF3C4, 1.6, 0.16)
	for i, hour in { 0.46, 0.68, 1.0 } do -- a estrelinha de cada martelada
		if t >= hour then
			local age = t - hour
			glint(d, V(-0.55, 1.2, -0.15), (0.45 + 0.3 * i) * (1 - ramp(age, 0, 0.2)), 0xFFF3C4, 0.1 + 0.9 * ramp(age, 0.06, 0.2), 45 + 40 * i)
		end
	end
	local open = ramp(t, 1.16, 1.42)
	s.Moves.Tampa = lid(kind, 80 * back(open) * (if open > 0 then 1 else 0) + 3 * math.sin((t - 1.4) * 26) * math.exp(-5 * math.max(0, t - 1.4)) * (if t > 1.4 then 1 else 0))
	s.Moves.Brilho = if t < 1.16 then false else nil
	flash(s, V(0, 0.9, -0.1), t - 1.17, 0.3, 1.2, glow, 2, 0.3)
	money(d, t - 1.17, if o.Low then 4 else 7, if o.Low then 6 else 11, 1, 11, 0.95)
	smoke(d, t - 1.17, 7, 0xF7EBD6, 0.6, 5)
	if s.Prize and t > 1.5 then
		halo(d, (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0), s.Camera.Position, 8, 1.7, glow, 1 - 0.38 * smooth(ramp(t, 1.55, 1.85)), t * 0.4)
	end
	-- o Zé: duas batidinhas para sentir, a martelada de verdade, e comemora com o martelo no alto
	local up = if t < 0.46 then smooth(ramp(t, 0.24, 0.38)) * (1 - ramp(t, 0.39, 0.46) ^ 2) * 0.45
		elseif t < 0.68 then smooth(ramp(t, 0.5, 0.6)) * (1 - ramp(t, 0.61, 0.68) ^ 2) * 0.5
		else smooth(ramp(t, 0.72, 0.9)) * (1 - ramp(t, 0.92, 1.0) ^ 2)
	local joy = math.abs(math.sin((t - 1.5) * 8))
	s.Ze = acted(t, {
		{ 0, { ADx = 20, ADy = 8, HX = 2 } }, { 0.1, hammer(up), 0.2 }, { 1.1, startled(t - 1.1), 0.1 },
		{ 1.42, { Y = 0.35 * joy, Lean = 4, HX = 8, HY = -14, HZ = 7 * math.sin(t * 8), ADx = 150 + 14 * math.sin(t * 16), ADy = -12, AEx = 60 + 30 * joy, AEy = 30, EE = 10 * joy, ED = -10 * joy, Tail = 18 * math.sin(t * 10) }, 0.18 },
	})
	s.Ze.X = (s.Ze.X or 0) + STAGE
	s.Tool = "GazuaMartelo"
	s.Tint = glow
end

function SCENES.Comum(t, s, o)
	knock("Comum", 0xFFE9A8, t, s, o)
end

-- a do amanhã: é noite no salão, com umas estrelas na parede; a martelada acorda a lua da tranca, que arregala o olho, sobe balançando e vai embora
function SCENES.Amanha(t, s, o)
	local d, sun, moon = s.Draw, 0xFFD36A, 0xFFE27A
	local night = smooth(ramp(t, 0.02, 0.3)) * (1 - smooth(ramp(t, 1.1, 1.7)))
	s.Dim = 0.5 * night
	knock("Amanha", 0xFFE08A, t, s, o)
	for i = 1, if o.Low then 5 else 11 do
		local blink = 0.75 + 0.25 * math.sin(t * 5 + i * 1.9)
		ball(d, V(-3.5 + 7 * hash(40 + i), 2.3 + 3.4 * hash(60 + i * 2.1), 1.85), 0.16 * night * blink, 0xFFF3C4, "Neon")
	end
	local p, age = v3(MalaPose.Locks.Amanha[1]), t - 1
	if age >= 0 then
		local at = p + V(0.16 * math.sin(age * 8) - 0.5 * age, 0.9 * age + 4.6 * age * age, -0.35 * age)
		s.Moves.Cadeado1 = if age > 1.25 then false else s.Case:Inverse() * CFrame.new(at) * turn(0, 0, 13 * math.sin(age * 9)) * CFrame.new(-p)
		if age <= 1.25 then
			lamp(d, at + V(0, -0.2, -1.2), moon, 8, 0.8)
			for i = 1, if o.Low then 2 else 4 do -- o rastro
				local late = age - 0.09 * i
				if late > 0 then
					glint(d, p + V(0.16 * math.sin(late * 8) - 0.5 * late, 0.9 * late + 4.6 * late * late - 0.3, -0.35 * late + 0.1), 0.5 - 0.08 * i, moon, 0.2 + 0.16 * i, 45 + 30 * i)
				end
			end
		end
	end
	s.Moves.Sono, s.Moves.Acordada = if age >= 0 then false else nil, if age >= 0 then s.Moves.Cadeado1 else false
	s.Moves.Janela = s.Moves.Tampa -- a janela é da tampa
	-- o sol nasce dentro da mala
	local dawn = smooth(ramp(t, 1.16, 1.5)) * (1 - 0.75 * ramp(t, 1.7, 2.2))
	shaft(d, V(0, 0.5, 0), V(0, 5.2, 0), 1.3, 2.9, sun, 1 - 0.5 * dawn, 1)
	lamp(d, V(0, 2.0, -2.0), sun, 12, 0.9 * dawn)
end

function SCENES.Rara(t, s, o)
	local d, blue = s.Draw, 0x6FD2FF
	s.Dim = 0.42 * smooth(ramp(t, 0.05, 0.6)) * (1 - 0.5 * ramp(t, 1.72, 2.2))
	s.Case = shake(t, { { 0.6, 0.8, 0.2 }, { 0.82, 1, 0.2 }, { 1.0, 0.7, 0.2 }, { 1.35, 0.9, 0.25 }, { 1.72, 0.8, 0.3 } })
	local power = smooth(ramp(t, 0.25, 0.95)) * (1 - ramp(t, 1.72, 1.9))
	leak(d, t, power, if o.Low then 5 else 9, 3.2, blue, 9)
	for i, n in { 2, 1 } do -- primeiro o do Zé, depois o da pessoa
		local hour = if i == 1 then 1.0 else 1.35
		s.Moves["Cadeado" .. n] = lock("Rara", n, t - hour, s.Case)
		local p = v3(MalaPose.Locks.Rara[n]) + V(0, -0.2, -0.2)
		sparks(d, p, t - hour, 16, 1.5, { 0x8CC4FF, 0xFFFFFF, blue }, 20 * n, 0.5)
		flash(s, p, t - hour, 0.2, 0.42, 0xDDF4FF, 1, 0.18)
		if t >= hour then
			glint(d, p + V(0, 0, -0.3), 1.3 * (1 - ramp(t - hour, 0, 0.3)), 0xFFFFFF, 0.1 + 0.9 * ramp(t - hour, 0.1, 0.3), 45 + t * 60)
		end
	end
	local open = ramp(t, 1.72, 2.02)
	s.Moves.Tampa = lid("Rara", 80 * (if open > 0 then back(open) else 0))
	flash(s, V(0, 0.9, -0.1), t - 1.72, 0.4, 1.3, 0xBFEBFF, 2.2, 0.45)
	smoke(d, t - 1.74, if o.Low then 7 else 12, 0xE6F6FF, 0.95, 9)
	-- a coluna de luz e os raios atrás do prêmio que sobe
	local glow = smooth(ramp(t, 1.74, 2.0)) * (1 - 0.7 * ramp(t, 2.3, 2.6))
	shaft(d, V(0, 0.55, 0), V(0, 5.2, 0), 1.3, 2.7, blue, 1 - 0.45 * glow, 1)
	if s.Prize then
		halo(d, (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0), s.Camera.Position, if o.Low then 8 else 12, 2.6, 0x9FE0FF, 1 - 0.55 * smooth(ramp(t, 1.85, 2.3)), t * 0.6)
	end
	lamp(d, V(0, 2.2, -2.0), blue, 12, 0.9 * glow)
	money(d, t - 1.76, if o.Low then 3 else 6, if o.Low then 4 else 8, 0.9, 31, 1.1)
	s.Ze = acted(t, {
		{ 0, WATCH }, { 0.3, picking(t, smooth(ramp(t, 0.5, 0.65)) * (1 - ramp(t, 0.86, 0.92)), "Rara", 2), 0.24 }, { 0.98, startled(t - 0.98), 0.1 },
		{ 1.3, { HY = -28, HX = -4, Lean = -9, ADx = 38, ADy = 30, AEx = 38, AEy = -30, EE = 10, ED = -10, Tail = 10 * math.sin(t * 9) }, 0.14 }, -- torcendo pela pessoa, de patas juntas
		{ 1.72, startled(t - 1.72), 0.1 }, { 2.2, clap(t), 0.2 },
	})
	s.Ze.ADz = (s.Ze.ADz or 0) + 22 * hump(t, 0.88, 1.0)
	s.Ze.X = (s.Ze.X or 0) + STAGE
	s.Tool = if t > 0.26 and t < 1.72 then "GazuaFerro" else nil
	s.Tint = blue
end

function SCENES.Epica(t, s, o)
	local d, violet = s.Draw, 0xE06BFF
	s.Dim = 0.72 * smooth(ramp(t, 0.02, 0.45)) * (1 - 0.5 * ramp(t, 2.6, 3.0))
	local rumble = 0.35 * ramp(t, 0.4, 2.0) * (if t < 2.6 then 1 else 0)
	s.Case = shake(t, { { 0.5, 0.8, 0.24 }, { 0.8, 1, 0.24 }, { 1.86, 0.7, 0.3 }, { 2.04, 1, 0.3 }, { 2.6, 1.2, 0.35 } })
		* CFrame.new(math.sin(t * 61) * 0.03 * rumble, math.abs(math.sin(t * 43)) * 0.06 * rumble, 0) * turn(0, 0, math.sin(t * 53) * 2.4 * rumble)
	local power = smooth(ramp(t, 0.35, 1.3)) * (1 - ramp(t, 2.58, 2.68))
	leak(d, t, power * 0.8, if o.Low then 5 else 8, 3.2, violet, 14)
	-- o raio dentro da mala, escapando pela fresta
	for i, hour in { 0.5, 0.8, 1.12, 1.45, 1.86, 2.18, 2.42 } do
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
	-- a corrente: os elos soltos no lugar dos do modelo, e cada par rebenta numa batida, de baixo para cima
	local tug = smooth(ramp(t, 0.84, 1.0))
	if t >= 0.84 then
		s.Moves.Corrente = false
		for i, v in MalaLook.Links do
			local pair = 6 - ((i - 1) % 5 + 1)
			local hour = 1.0 + (pair - 1) * 0.17
			local rest = CFrame.new(v[1], v[2], v[3] - 0.03)
			local age = t - hour
			if age < 0 then
				local pull = 0.05 * tug * math.sin(t * 47 + i)
				part(d, "Cylinder", s.Case * rest * CFrame.new(pull, 0, -0.05 * tug) * turn(0, if v[4] == 1 then 90 else 40, 0), V(0.12, 0.34, 0.26), 0xDCE4F2, "Metal")
			elseif age < 1.1 then
				local at = fly(V(v[1], v[2], v[3]), V(v[1] * 2.6 + (hash(i) - 0.5) * 3, 4.6 + 3 * hash(i * 2), -4.5 - 3 * hash(i * 5)), age, FLOOR + 0.1, 24, 0.4)
				part(d, "Cylinder", CFrame.new(at) * turn(age * 900, age * 500, 40 * i), V(0.12, 0.34, 0.26), 0xDCE4F2, "Metal", ramp(age, 0.85, 1.1))
			end
			sparks(d, V(v[1], v[2], v[3] - 0.1), age, 5, 0.9, { 0xFFFFFF, violet }, 40 + i * 6, 0.32)
		end
		-- a ponta esticada até as mãos da pessoa: elo em pé, elo deitado
		local body = s.Body
		if body and t < 1.68 then
			local from = s.Case * V(0.5, 0.95, -0.5)
			local to: Vector3 = body.Palms.L.Position
			local far: Vector3 = body.Palms.R.Position
			local n = math.max(4, math.floor((to - from).Magnitude / 0.3))
			for i = 1, n do
				local p = from:Lerp(to, (i - 0.5) / n) + V(0, 0.03 * math.sin(t * 70 + i * 2), 0)
				part(d, "Cylinder", CFrame.lookAt(p, to) * turn(0, 0, if i % 2 == 0 then 90 else 0), V(0.13, 0.3, 0.46), if i % 2 == 0 then 0xF4F7FF else 0x9FB0D0, "Metal", 1 - tug)
			end
			for i = 1, 3 do -- o que sobra pendurado depois da outra mão
				local p = far + V(0.05 * math.sin(t * 20 + i), -0.32 * i, 0)
				part(d, "Cylinder", CFrame.new(p) * turn(0, if i % 2 == 0 then 90 else 0, 0), V(0.13, 0.42, 0.28), if i % 2 == 0 then 0xF4F7FF else 0x9FB0D0, "Metal", 1 - tug)
			end
		end
	end
	for n, hour in { 1.86, 1.95, 2.04 } do
		s.Moves["Cadeado" .. n] = lock("Epica", n, t - hour, s.Case)
		local p = v3(MalaPose.Locks.Epica[n]) + V(0, -0.2, -0.2)
		sparks(d, p, t - hour, 10, 1.4, { 0xFFB3E6, 0xFFFFFF, 0xFF4FC3 }, 100 + 20 * n, 0.45)
		flash(s, p, t - hour, 0.18, 0.42, 0xFFD6F5, 1, 0.07) -- (o clarão da tela é só o da tampa: menos pisca-pisca)
		if t >= hour then
			glint(d, p + V(0, 0, -0.3), 1.2 * (1 - ramp(t - hour, 0, 0.28)), 0xFFFFFF, 0.1 + 0.9 * ramp(t - hour, 0.1, 0.28), 30 * n + t * 60)
		end
	end
	-- a tampa bate, bate, e voa
	local rattle = ramp(t, 2.1, 2.58)
	if t < 2.6 then
		s.Moves.Tampa = lid("Epica", rattle * (11 + 9 * math.sin(t * 47)))
	else
		local age, h = t - 2.6, MalaPose.Hinge.Epica
		local at = V(0, h[1], h[2]) + V(-0.3 * age, 15 * age - 9 * age * age, 0.9 * age)
		s.Moves.Tampa = if age > 1.2 then false else s.Case:Inverse() * CFrame.new(at) * turn(880 * age, 120 * age, 300 * age) * CFrame.new(0, -h[1], -h[2])
	end
	-- a ventania: riscos compridos que saem da mala para cima da pessoa
	local wind = smooth(ramp(t, 2.06, 2.28)) * (1 - ramp(t, 2.7, 3.0))
	if wind > 0.01 then
		for i = 1, if o.Low then 7 else 15 do
			local u = (t * (1.9 + hash(i)) + hash(i * 3.3)) % 1
			local a = (hash(i * 7.1) - 0.5) * 1.5
			local dir = V(0.85 + a * 0.5, 0.16 + 0.5 * (hash(i * 2.2) - 0.35), -1).Unit
			local from = V((hash(i * 4.4) - 0.5) * 1.6, 0.75, -0.4) + dir * (u * 5.2)
			shaft(d, from, from + dir * 1.7, 0.03, 0.12, if i % 3 == 0 then violet else 0xFFFFFF, 1 - 0.75 * wind * math.sin(math.pi * u), 1 - 0.2 * wind)
		end
	end
	flash(s, V(0, 1.0, -0.2), t - 2.6, 0.45, 1.8, 0xF3C2FF, 3.4, 0.7)
	sparks(d, V(0, 0.9, -0.4), t - 2.6, if o.Low then 12 else 26, 3.4, { 0xFF4FC3, 0xFFFFFF, violet }, 300, 0.75)
	smoke(d, t - 2.62, if o.Low then 6 else 10, 0xD9B3F5, 0.8, 77)
	local glow = smooth(ramp(t, 2.6, 2.78)) * (1 - 0.7 * ramp(t, 3.3, 3.8))
	shaft(d, V(0, 0.55, 0), V(0.4, 7.5, -0.6), 1.4, 3.6, violet, 1 - 0.5 * glow, 1)
	lamp(d, V(0, 2.4, -2.2), violet, 14, 1.1 * glow)
	if s.Prize and t > 2.68 then
		local mid = (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0)
		halo(d, mid, s.Camera.Position, if o.Low then 9 else 14, 3.3, 0xF0A6FF, 1 - 0.62 * smooth(ramp(t, 3.0, 3.5)), t * 0.6)
		lamp(d, mid + V(-0.8, 0.3, -2.2), 0xFFE3FF, 9, 0.5 * smooth(ramp(t, 3.2, 3.6)))
		for i = 1, 2 do -- os brilhos que piscam em volta dele
			local u = (t * 1.5 + i / 2) % 1
			local a = i * 2.6 + math.floor(t * 1.5 + i / 2) * 1.9
			glint(d, mid + V(math.cos(a) * (o.Prize.X / 2 + 0.4), math.sin(a) * (o.Prize.Y / 2 + 0.3), -0.4), 0.7 * math.sin(math.pi * u) * smooth(ramp(t, 3.4, 3.7)), 0xFFFFFF, 0.1, 45 * u)
		end
	end
	money(d, t - 2.62, if o.Low then 4 else 8, if o.Low then 5 else 10, 1.15, 51, 1.2)
	-- o Zé: treme de patas juntas, se encolhe a cada elo, e a ventania gruda ele no painel, de braço aberto
	local pops = 0
	for i = 0, 4 do
		pops += hump(t, 0.98 + 0.17 * i, 1.15 + 0.17 * i)
	end
	local glued: MalaPose.Pose = {
		Z = -0.42, Y = 0.1 + 0.05 * math.sin(t * 33), Lean = 9, HX = 12, HY = -10, HZ = 7 * math.sin(t * 31), EE = 34 + 6 * math.sin(t * 38), ED = -34 + 6 * math.sin(t * 41), EX = 34,
		ADx = 44 + 5 * math.sin(t * 37), ADy = -74, AEx = 44 + 5 * math.sin(t * 35), AEy = 74, Tail = 34 + 8 * math.sin(t * 29), Lids = 1,
	}
	s.Ze = acted(t, {
		{ 0, WATCH }, { 0.48, startled(t - 0.48), 0.08 },
		{ 0.78, { HY = -26, HX = 2 - 8 * pops, Y = -0.12 - 0.3 * pops, Lean = 5 + 5 * pops, ADx = 60, ADy = 34, AEx = 60, AEy = -34, HZ = 2.5 * math.sin(t * 44), EE = 20 + 30 * pops, ED = -20 - 30 * pops, Sink = 0.2 * pops, Tail = 14 }, 0.16 },
		{ 1.84, startled(t - 1.84), 0.08 }, { 2.1, glued, 0.14 }, { 2.78, startled(t - 2.78), 0.14 }, { 3.2, party(t - 3.2), 0.2 },
	})
	s.Ze.X = (s.Ze.X or 0) + STAGE
	s.Tint = 0xB04DFF
end

-- a câmera lenta dos três cadeados: o tempo dos estilhaços anda devagar e depois volta ao normal
local function flow(t: number): number
	return if t < 2.05 then t elseif t < 3.14 then 2.05 + (t - 2.05) * 0.26 else 2.3334 + (t - 3.14)
end
MalaActs.Flow = flow

function SCENES.Lendaria(t, s, o)
	local d, gold = s.Draw, 0xFFD24A
	s.Dim = 0.9 * smooth(ramp(t, 0.02, 0.42)) * (1 - 0.45 * smooth(ramp(t, 3.2, 3.7)))
	local rumble = 0.3 * ramp(t, 0.8, 2.0) * (if t < 3.2 then 1 else 0)
	s.Case = shake(t, { { 0.95, 0.6, 0.2 }, { 1.3, 0.8, 0.22 }, { 1.62, 1, 0.22 }, { 2.05, 0.7, 0.3 }, { 2.45, 0.9, 0.3 }, { 2.85, 0.8, 0.3 }, { 3.2, 0.9, 0.3 } }) * turn(0, 0, math.sin(t * 57) * 1.6 * rumble)
	-- o canhão de luz: acende num estalo, em cima da mala; depois acompanha quem ergue o prêmio
	local on = if t < 0.42 then 0 elseif t < 0.5 then 0.5 else 1
	local follow = smooth(ramp(t, 4.05, 4.5))
	local aim = V(0, 0, -0.1):Lerp(V(1.0, FLOOR + 0.05, -3.1), follow)
	local near = 0.7 * smooth(ramp(t, 0.9, 1.3)) * (1 - ramp(t, 3.1, 3.6)) -- de perto o facho lavaria a mala
	shaft(d, V(0.3, 10.5, -2.2), aim + V(0, 0.1, 0), 0.7, 3.9, 0xFFF3CF, 1 - 0.5 * on * (1 - 0.8 * near), 1 - 0.13 * on * (1 - 0.9 * near))
	part(d, "Cylinder", CFrame.new(aim + V(0, 0.045, 0)) * turn(0, 0, 90), V(0.02, 3.5 + follow, 2.0 + 2.4 * follow), 0xFFF3CF, "Neon", 1 - 0.32 * on * (1 - 0.6 * near))
	lamp(d, V(0.2, 3.2, -3.0):Lerp(V(0.6, 2.6, -6.6), follow), 0xFFF1CC, 11, 0.85 * on * (1 - 0.35 * near))
	-- os feixes de ouro girando pelas frestas
	local power = smooth(ramp(t, 0.7, 1.9)) * (1 - ramp(t, 3.2, 3.35))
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
		lamp(d, V(0, 1.0, -2.0), gold, 9, 0.5 * power * (1 - 0.6 * near))
	end
	-- o último toque da gazua: um brilho na ponta dela
	if t > 1.88 and t < 2.1 then
		glint(d, V(-0.7, 0.52, -0.9), 1.1 * hump(t, 1.88, 2.1), 0xFFFFFF, 0.08, 45 * t)
	end
	-- os três cadeados, em câmera lenta: o do Zé, o da mão da pessoa e o último
	for i, n in { 3, 2, 1 } do
		local hour = 1.65 + 0.4 * i
		s.Moves["Cadeado" .. n] = if t >= hour then lock("Lendaria", n, flow(t) - flow(hour), s.Case) else nil
		if t >= hour then
			local age = flow(t) - flow(hour)
			local p = v3(MalaPose.Locks.Lendaria[n]) + V(0, -0.22, -0.2)
			sparks(d, p, age * 1.6, if o.Low then 10 else 20, 1.6, { 0xFFE27A, 0xFFFFFF, 0xFFB01F, 0xE8264F }, 200 + 40 * n, 0.55)
			flash(s, p, t - hour, 0.2, 0.42, 0xFFF3C4, 0.7, 0.18)
			glint(d, p + V(0, 0, -0.35), 1.7 * (1 - ramp(t - hour, 0, 0.34)), 0xFFFFFF, 0.1 + 0.9 * ramp(t - hour, 0.1, 0.34), 20 * n + t * 60)
		end
	end
	-- abre como uma flor: a tampa cai para trás e as pétalas de luz se desdobram
	local open = ramp(t, 3.2, 3.62)
	s.Moves.Tampa = lid("Lendaria", 80 * (if open > 0 then back(open) else 0))
	local bloom, gone = ramp(t, 3.18, 3.75), ramp(t, 4.25, 4.7)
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
	flash(s, V(0, 1.1, -0.2), t - 3.2, 0.55, 1.8, 0xFFF6D2, 3.4, 0.8)
	local glow = smooth(ramp(t, 3.2, 3.5)) * (1 - 0.8 * ramp(t, 4.3, 4.7))
	shaft(d, V(0, 0.55, 0), V(0, 9, 0), 1.5, 4.4, 0xFFE79A, 1 - 0.6 * glow, 1)
	lamp(d, V(0, 2.8, -2.4), gold, 17, 1.1 * glow)
	if s.Prize and t > 3.3 then
		local mid = (s.Prize :: CFrame).Position + V(0, o.Prize.Y / 2, 0)
		local show = smooth(ramp(t, 3.4, 3.9))
		local held = smooth(ramp(t, 4.5, 4.9)) -- no fim os raios ficam atrás e o rosto dele, limpo
		halo(d, mid, s.Camera.Position, if o.Low then 10 else 16, 4.4 + 0.8 * held, gold, 1 - 0.72 * show, t * 0.55)
		halo(d, mid, s.Camera.Position, if o.Low then 0 else 8, 2.6 + 0.9 * held, 0xFFFFFF, 1 - (0.55 - 0.3 * held) * show, -t * 0.8)
		lamp(d, mid + V(0, 0.4, -2.2), 0xFFF1D0, 11, 0.6 * show)
		for i = 1, 3 do -- os brilhos que piscam em volta dele
			local u = (t * 1.6 + i / 3) % 1
			local a = i * 2.1 + math.floor(t * 1.6 + i / 3) * 1.9
			local far = 0.55 + 0.4 * held
			glint(d, mid + V(math.cos(a) * (o.Prize.X / 2 + far * 0.6), math.sin(a) * (o.Prize.Y / 2 + far * 0.4), -0.5), 0.8 * math.sin(math.pi * u) * show, 0xFFFFFF, 0.1, 45 * u)
		end
	end
	confetti(d, t - 3.32, if o.Low then 18 else 40, 5, 2.3)
	confetti(d, t - 4.45, if o.Low then 12 else 30, 61, 1.6)
	money(d, t - 3.26, 0, if o.Low then 10 else 24, 1.25, 71, 1.5) -- só moeda de ouro: a nota verde esconderia o prêmio
	-- o Zé: olha para cima no canhão de luz, sobe na bancada e trabalha no cadeado dele; o último toque, as patas nos ouvidos, e a festa
	local hits = hump(t, 2.03, 2.4) + hump(t, 2.43, 2.8) + hump(t, 2.83, 3.12)
	local duck: MalaPose.Pose = { Y = -1.9, HX = 14, EE = 112, ED = -112, ADx = 90, ADy = -26, AEx = 90, AEy = 26, Sink = 0.4, Lean = 6, Lids = 1 }
	local awe: MalaPose.Pose = { Y = -0.5, HX = 20, HY = -8, Lean = 7, ADx = 58, ADy = 34, AEx = 58, AEy = -34, EE = -8, ED = 8, HZ = 3 * math.sin(t * 5), Tail = 8 * math.sin(t * 6) } -- as patas juntas, encantado
	s.Ze = acted(t, {
		{ 0, WATCH }, { 0.42, mix(startled(t - 0.42), { HX = 24, Lean = 10 }, 0.4), 0.08 }, { 0.68, picking(t, smooth(ramp(t, 0.95, 1.15)) * (1 - ramp(t, 1.72, 1.8)), "Lendaria", 3), 0.26 },
		{ 1.94, deaf(t, hits), 0.11 }, { 3.18, duck, 0.09 }, { 3.5, awe, 0.22 }, { 4.2, party(t - 4.2), 0.2 },
	})
	-- o último toque: respira fundo e dá só uma viradinha
	local turnkey = hump(t, 1.84, 1.98)
	s.Ze.ADz = (s.Ze.ADz or 0) + 22 * turnkey
	s.Ze.X = (s.Ze.X or 0) + STAGE
	s.Tool = if t > 0.6 and t < 1.95 then "GazuaFerro" else nil
	if t >= 1.95 and t < 3.3 then -- a gazua voa da pata dele
		local age = flow(t) - 1.95
		table.insert(d.Parts, { Tool = "GazuaFerro", At = CFrame.new(fly(V(-0.75, 1.5, -0.5), V(-1.6, 6.5, -1.2), age, FLOOR + 0.2, 21, 0.3)) * turn(620 * age, 0, 400 * age) })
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
	local moves: { [string]: any } = { Tampa = lid(kind, 80 * u), Alca = lid(kind, 80 * u), Corrente = if t > 0.1 then false else nil }
	for n in MalaPose.Locks[kind] do
		moves["Cadeado" .. n] = if t > 0.1 then false else nil
	end
	if kind == "Amanha" then -- a janela é da tampa, e a lua já foi embora
		moves.Janela, moves.Sono, moves.Acordada = moves.Tampa, moves.Cadeado1, false
	end
	return { Case = CFrame.new(0, 0, 0), Moves = moves, Prize = CFrame.new(0, 0.1 + 1.5 * rise, -0.3 * rise), PrizeScale = 0.35 + 0.65 * rise }
end

return MalaActs
