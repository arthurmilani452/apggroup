--[[
	JailActs: a fuga da cadeia em movimento (Config.Jail), em números. Puro: só CFrame e Vector3; o instante inteiro (a cela, o Sargento Bigode, as
	ferramentas, o corpo da pessoa, a câmera, o pó) sai de uma conta só, então a cena é a mesma no jogo (JailScene), nas fotos de estudo
	(tools/preview/cadeia.py) e nos testes.
	  Enter            o apagão passou: a pessoa cai sentada no beliche, a grade desce com um CLANG, o Sargento ronca
	  Dig, Saw, Key    o desafio: tudo o que se vê sai do estado do JailRules (o anel, o serrote, a vara, a orelha, o olho)
	  OutDig           some no buraco, o ladrilho volta com uma flor em cima e o Sargento vem cheirar
	  OutSaw           a barra cai, ela desce pelo lençol e o Sargento continua tomando conta da cela vazia
	  OutKey           a grade sobe, ela passa na ponta dos pés e faz carinho no Sargento
	  Fail             ele abre os olhos, lambe a cara dela, a grade sobe e lá vai ela, empurrada para fora
	Quadro da cena: o da cela (JailLook): a origem no chão, no meio dela; -Z = a porta de grade e o corredor; +Z = a janela.
	  • JailActs.At(cena, t, opts) -> State      t = segundos dentro da cena (no desafio, desde que o relógio andou); opts = { Rig?, Aspect, Less?, Low?,
	                                             Spoon = 1 a 4, Play? = o estado do JailRules, Seconds? = o tempo da rodada, From? = a hora do relógio }
	  • JailActs.Length[cena];  JailActs.Beats[cena] = { { t, nome, força } };  JailActs.Sounds[nome] = { { som do Config.Sounds, volume, velocidade } }
	  • JailActs.Chalk(fugas) -> { { At, Size } }      os risquinhos de giz na pedra (de cinco em cinco), e o que não coube
]]

local ArmIK = require(script.Parent.ArmIK)
local BodyClips = require(script.Parent.BodyClips)
local Config = require(script.Parent.Config)
local JailLook = require(script.Parent.JailLook)
local MalaPose = require(script.Parent.MalaPose)
local RobPose = require(script.Parent.RobPose)

local JailActs = {}

local J = Config.Jail
local ramp, smooth, hump, hash, turn = MalaPose.Ramp, MalaPose.Smooth, MalaPose.Hump, MalaPose.Hash, MalaPose.Turn
local V = Vector3.new
local TAU = 2 * math.pi

export type Draw = { Parts: { any }, Shafts: { any }, Lamps: { any } }
export type State = {
	Cell: { [string]: any }, -- o quanto cada rótulo da cela saiu do lugar (false = sumiu)
	Dog: CFrame, DogMoves: { [string]: any },
	Tools: { { Name: string, At: CFrame } },
	Body: any, Camera: CFrame, Fov: number, Draw: Draw,
}

JailActs.Length = { Enter = J.Enter, OutDig = J.Leave, OutSaw = J.Leave, OutKey = J.Leave, Fail = J.Fail }
JailActs.Tool = { Dig = { "ColherPau", "ColherFerro", "ColherOuro", "ColherDiamante" }, Saw = { "Serrote" }, Key = { "VaraAnzol" } } -- a colher é a da pessoa; as outras têm uma só

-- a luz do lugar: noite do lado de fora, seja que hora for na rua (o JailScene põe no Lighting; a foto de estudo usa a mesma)
JailActs.Light = { Ambient = 0x4A5590, Brightness = 0.55, Clock = 0, Air = 0x26306A, Tint = 0xF2F1FF, Saturation = 0.12, Contrast = 0.1, Bright = 0.02, Bloom = 0.35 }

-- as batidas de cada cena: o som e o tranco da câmera
JailActs.Beats = {
	Enter = { { 0.26, "Flop", 0.35 }, { 0.62, "Clang", 1 }, { 0.98, "Snore", 0 } },
	OutDig = { { 0.02, "Lift", 0.4 }, { 0.62, "Jump", 0 }, { 0.98, "Hole", 0.2 }, { 1.28, "Lid", 0.5 }, { 1.62, "Hop", 0.12 }, { 1.86, "Hop", 0.12 }, { 2.05, "Sniff", 0 }, { 2.35, "Sniff", 0 } },
	OutSaw = { { 0.24, "Bar", 0.7 }, { 0.5, "Jump", 0 }, { 1.26, "Sheet", 0.2 }, { 1.9, "Snore", 0 } },
	OutKey = { { 0.05, "Key", 0.2 }, { 0.5, "Gate", 0.25 }, { 1.3, "Tip", 0 }, { 1.58, "Pat", 0 }, { 1.82, "Pat", 0 }, { 2.05, "Tip", 0 } },
	Fail = { { 0.04, "Growl", 0.3 }, { 0.16, "Gate", 0.25 }, { 0.42, "Lick", 0.15 }, { 0.7, "Lick", 0.15 }, { 1.02, "Cloud", 0.2 }, { 1.2, "Kick", 0.8 } },
}
JailActs.Sounds = {
	Flop = { { "Hit_Chinelo", 0.5, 0.6 } }, Clang = { { "Hit_PeDeCabra", 0.9, 0.62 }, { "ShopClosed", 0.7, 0.9 } }, Snore = { { "Pistons", 0.18, 0.35 } },
	Lift = { { "Hit_TacoMadeira", 0.6, 0.8 } }, Jump = { { "Boing", 0.4, 1.1 } }, Hole = { { "SewerIn", 0.6, 1.2 } }, Lid = { { "Hit_TacoMadeira", 0.5, 1.2 }, { "Tchaching", 0.35, 1.5 } },
	Hop = { { "Hit_Chinelo", 0.3, 0.8 } }, Sniff = { { "Slip", 0.35, 1.9 } }, Bar = { { "Hit_PeDeCabra", 0.8, 1 } }, Sheet = { { "Slip", 0.5, 0.9 } },
	Key = { { "UiEquip", 0.9, 1.4 }, { "Tchaching", 0.4, 1.4 } }, Gate = { { "ShutterUp", 0.8, 1.15 } }, Tip = { { "UiPress", 0.3, 1.5 } }, Pat = { { "Hit_Chinelo", 0.2, 1.6 }, { "Heart", 0.6, 1.2 } },
	Growl = { { "Pistons", 0.7, 0.5 }, { "UiDeny", 0.4, 0.7 } }, Lick = { { "Slip", 0.6, 1.5 } }, Cloud = { { "Smoke", 0.5, 1.2 } }, Kick = { { "Boing", 0.7, 0.9 } },
	-- e as do desafio (os nomes das marcas do JailRules)
	Hit = { { "Hit_TacoMadeira", 0.55, 1.15 } }, Miss = { { "Hit_PeDeCabra", 0.6, 1.5 } }, Pass = {}, Cut = { { "Glass_Cut", 0.4, 1.3 } }, Red = { { "Pistons", 0.8, 0.5 }, { "UiDeny", 0.6, 0.7 } },
	Hold = { { "UiPress", 0.4, 0.8 } }, Free = { { "UiPress", 0.3, 1.2 } }, Caught = { { "Pistons", 0.8, 0.5 }, { "UiDeny", 0.6, 0.7 } }, Ear = { { "Whistle", 0.25, 1.6 } }, Won = { { "LevelUp", 0.8, 1.1 } },
}

---------------------------------------------------------------------
-- O corpo da pessoa (no jeito do RobPose: C = a cela, M = o chão embaixo dela, B = o peito, H = o quadril, P = a ferramenta)
---------------------------------------------------------------------

local SEAT = { -2.72, 2.3, 1.7, -22 } -- a beirada do colchão de baixo (o alto dele) e para onde ela fica virada
local SIT = { RF = { "H", 0.5, -1.35, -1.1, 0 }, LF = { "H", -0.5, -1.45, -0.95, 0 } }
local BODY: { [string]: any } = {
	-- cai sentada no beliche, quica, sacode a cabeça e olha para o corredor (Home = a beirada do colchão)
	Enter = {
		Enter = { Length = J.Enter, Keys = {
			{ T = 0, Mark = "Home", Root = { 14, 0, -8, 0, 3.4, 0 }, Waist = { 10, 0, 0 }, Neck = { 10, 0, 0 }, R = { "B", 1.5, 1.3, -0.4 }, L = { "B", -1.5, 1.2, -0.5 }, RF = { "H", 0.6, -1.2, -1.2, 20 }, LF = { "H", -0.6, -1.5, -0.8, 10 } },
			{ T = 0.26, Ease = "In", Root = { 8, 0, 0, 0, -0.12, 0 }, R = { "B", 1.5, 0.9, -0.6 }, L = { "B", -1.5, 0.9, -0.6 }, RF = { "H", 0.6, -0.7, -1.7, 20 }, LF = { "H", -0.6, -0.8, -1.6, 20 } },
			{ T = 0.42, Ease = "Out", Root = { 4, 0, 0, 0, 0.42, 0 }, Waist = { -10, 0, 0 }, R = { "B", 1.4, 0.2, -0.8 }, L = { "B", -1.4, 0.2, -0.8 }, RF = SIT.RF, LF = SIT.LF },
			{ T = 0.56, Ease = "In", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -14, 0, 0 }, Neck = { -14, 0, 6 }, R = { "B", 1.1, -1.0, -0.5 }, L = { "B", -1.1, -1.0, -0.5 } },
			{ T = 0.7, Ease = "Out", Root = { 2, 0, 0, 0, 0.4, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 10, 0 }, R = { "B", 1.75, 0.75, -0.4 }, L = { "B", -1.6, 0.9, -0.5 }, RF = { "H", 0.6, -0.8, -1.6, 20 }, LF = { "H", -0.6, -1.0, -1.4, 10 } }, -- o CLANG: o susto
			{ T = 0.9, Ease = "In", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -14, 0, 0 }, Neck = { -8, -10, 8 }, R = { "B", 1.1, -0.6, -0.8 }, L = { "B", -1.1, -0.6, -0.8 }, RF = SIT.RF, LF = SIT.LF },
			{ T = 1.02, Neck = { -4, 14, -6 }, R = { "H", 0.62, 0.15, -1.3 }, L = { "H", -0.62, 0.15, -1.3 }, Waist = { -16, 4, 0 } },
			{ T = 1.4, Neck = { 2, 12, 2 }, R = { "H", 0.62, 0.15, -1.3 }, L = { "H", -0.62, 0.15, -1.3 }, Waist = { -13, 6, 0 } },
		} },
	},
	-- de joelhos na frente do ladrilho, a colher nas duas mãos e a concha na beirada. Enter = esperando a hora; Work = cavou; WorkB = bateu na pedra
	Dig = {
		Enter = { Length = 1, Keys = {
			{ T = 0, Mark = { 4.45, 0, -0.55, 133 }, Root = { -4, 0, 0, 0, -1.28, 0 }, Waist = { -14, 0, 0 }, Neck = { -8, 0, 0 }, RF = { "M", 0.62, 0, -0.75 }, LF = { "M", -0.5, 0.18, 1.15, -62 },
				Prop = { "C", 3.42, 1.62, 0.62, 16, -47, 0 }, R = { "P", 0.02, 0.4, 0 }, L = { "P", -0.02, 0.04, 0 } },
			{ T = 0.5, Prop = { "C", 3.42, 1.72, 0.62, 19, -47, 0 }, Waist = { -11, 0, 0 }, Neck = { -10, 0, 3 } },
			{ T = 1, Prop = { "C", 3.42, 1.62, 0.62, 16, -47, 0 }, Waist = { -14, 0, 0 }, Neck = { -8, 0, 0 } },
		} },
		Work = { Length = 0.36, Keys = {
			{ T = 0, Prop = { "C", 3.5, 2.0, 0.55, 26, -47, 0 }, Waist = { -8, 0, 0 } },
			{ T = 0.07, Ease = "Slam", Prop = { "C", 3.58, 0.98, 0.42, 6, -47, 0 }, Waist = { -30, 0, 0 }, Neck = { 2, 0, 0 }, Root = { -10, 0, 0, 0, -1.4, 0 } },
			{ T = 0.2, Ease = "Out", Prop = { "C", 3.86, 0.98, 0.1, 40, -47, 0 }, Waist = { -22, 0, 0 } }, -- faz alavanca
			{ T = 0.36, Prop = { "C", 3.42, 1.62, 0.62, 16, -47, 0 }, Waist = { -14, 0, 0 }, Neck = { -8, 0, 0 }, Root = { -4, 0, 0, 0, -1.28, 0 } },
		} },
		WorkB = { Length = 0.7, Keys = {
			{ T = 0, Prop = { "C", 3.5, 2.0, 0.55, 26, -47, 0 }, Waist = { -8, 0, 0 } },
			{ T = 0.06, Ease = "Slam", Prop = { "C", 3.62, 1.3, 0.42, 6, -47, 0 }, Waist = { -26, 0, 0 } },
			{ T = 0.14, Ease = "Out", Prop = { "C", 3.6, 2.1, 0.5, 34, -47, 14 }, Waist = { -2, 0, 4 }, Neck = { 12, 0, 8 }, Root = { 4, 0, 0, 0, -1.2, 0 }, R = { "P", 0.02, 0.4, 0 }, L = { "B", -1.35, 0.8, -0.7 } }, -- a mão formigando
			{ T = 0.26, L = { "B", -1.15, 0.35, -0.95 } }, { T = 0.36, L = { "B", -1.4, 0.75, -0.7 } }, { T = 0.46, L = { "B", -1.15, 0.35, -0.95 } },
			{ T = 0.7, Prop = { "C", 3.42, 1.62, 0.62, 16, -47, 0 }, Waist = { -14, 0, 0 }, Neck = { -8, 0, 0 }, Root = { -4, 0, 0, 0, -1.28, 0 }, L = { "P", -0.02, 0.04, 0 } },
		} },
	},
	-- na ponta dos pés em cima do balde, na janela: o serrote vai e volta. O lugar do serrote é da conta (saw), aqui só o corpo. Shock = congela
	Saw = {
		Enter = { Length = 1, Keys = {
			{ T = 0, Mark = { -0.85, 1.25, 3.7, 180 }, Root = { -3, 0, 0, 0, -0.1, 0 }, Waist = { -4, 0, 0 }, Neck = { 0, -6, 5 }, RF = { "M", 0.42, 0, 0.05 }, LF = { "M", -0.42, 0, 0.05 }, R = { "B", 0.95, 0.85, -1.2 }, L = { "B", -0.95, 0.85, -1.2 } },
			{ T = 1, Neck = { 0, -6, 5 } },
		} },
		Shock = { Length = 1, Keys = {
			{ T = 0.08, Ease = "Out", Root = { -2, 0, 0, 0, -0.75, 0 }, Neck = { 8, -30, -6 }, Waist = { 0, -8, 0 } }, -- se encolhe e espia por cima do ombro
			{ T = 0.75, Root = { -2, 0, 0, 0, -0.75, 0 }, Neck = { 8, -34, -4 } },
			{ T = 1, Root = { -3, 0, 0, 0, -0.1, 0 }, Neck = { 0, -6, 5 }, Waist = { -4, 0, 0 } },
		} },
	},
	-- de joelhos na grade, com a vara entre as barras: a "hora" desta parte é o quanto a vara já andou (0 a 1)
	Key = {
		Enter = { Length = 1, Keys = {
			{ T = 0, Mark = { 0.9, 0, -2.1, 6 }, Root = { -8, 0, 0, 0, -1.35, 0 }, Waist = { -14, 0, 0 }, Neck = { 6, 4, 0 }, RF = { "M", 0.6, 0, -0.7 }, LF = { "M", -0.5, 0.18, 1.1, -62 }, Prop = { "C", 0.46, 2.1, -3.0, -4, 1, 0 }, R = { "P", 0, 0, 0.05 }, L = { "P", 0, 0, -0.95 } },
			{ T = 1, Ease = "Linear", Mark = { 0.85, 0, -3.7, 6 }, Root = { -16, 0, 0, 0, -1.5, 0 }, Waist = { -24, 0, 0 }, Neck = { 14, 4, 0 }, Prop = { "C", 0.46, 1.5, -4.69, 0, 1, 0 } },
		} },
		WorkB = { Length = 0.5, Keys = { -- a bronca: o susto puxa tudo para trás
			{ T = 0.08, Ease = "Out", Neck = { 14, 10, 8 }, Waist = { 4, 0, 0 }, Root = { 6, 0, 0, 0, -1.3, 0 } },
			{ T = 0.5, Neck = { 6, 6, 0 }, Waist = { -14, 0, 0 }, Root = { -8, 0, 0, 0, -1.35, 0 } },
		} },
	},
	OutDig = {
		Enter = { Length = J.Leave, Keys = {
			{ T = 0, Mark = { 4.45, 0, -0.55, 133 }, Root = { -10, 0, 0, 0, -1.35, 0 }, Waist = { -30, 0, 0 }, Neck = { 0, 0, 0 }, RF = { "M", 0.62, 0, -0.75 }, LF = { "M", -0.5, 0.18, 1.15, -62 }, R = { "B", 0.9, -0.5, -1.2 }, L = { "B", -0.9, -0.5, -1.2 } },
			{ T = 0.3, Ease = "Out", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 6, 0, 0 }, Neck = { 6, 0, 0 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 }, R = { "B", 1.4, 1.5, -0.4 }, L = { "B", -1.4, 1.5, -0.4 } }, -- os dois braços para cima
			{ T = 0.52, Root = { 0, 0, 0, 0, -0.5, 0 }, Waist = { -16, 0, 0 }, R = { "B", 1.2, -0.9, 0.3 }, L = { "B", -1.2, -0.9, 0.3 } },
			{ T = 0.72, Ease = "Out", Arc = 0.8, Mark = { 3.0, 0.1, 1.0, 133 }, Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 4, 0, 0 }, R = { "B", 0.12, 1.12, -0.86 }, L = { "B", -0.7, 1.9, 0.1 }, RF = { "H", 0.4, -1.5, -0.6, 10 }, LF = { "H", -0.4, -1.5, -0.6, 10 } }, -- tampa o nariz
			{ T = 1.02, Ease = "In", Mark = { 3.0, -7, 1.0, 133 }, R = { "B", 0.12, 1.12, -0.86 }, L = { "B", -0.35, 2.1, 0.05 }, RF = { "H", 0.35, -1.9, -0.2, 10 }, LF = { "H", -0.35, -1.9, -0.2, 10 } },
			{ T = 1.03, Mark = { 3.0, -60, 1.0, 133 } },
		} },
	},
	OutSaw = {
		Enter = { Length = J.Leave, Keys = {
			{ T = 0, Mark = { -0.85, 1.25, 3.7, 180 }, Root = { -5, 0, 0, 0, -0.1, 0 }, Waist = { -6, 0, 0 }, Neck = { 2, 0, 0 }, RF = { "M", 0.42, 0, 0.05 }, LF = { "M", -0.42, 0, 0.05 }, R = { "B", 0.9, 1.0, -1.1 }, L = { "B", -0.9, 1.0, -1.1 } },
			{ T = 0.34, Ease = "Out", Root = { 2, 0, 0, 0, -0.45, 0 }, R = { "C", -1.2, 4.6, 5.6 }, L = { "C", 1.2, 4.6, 5.6 }, Waist = { -10, 0, 0 } },
			-- pula para o peitoril, agachada, e dá tchau
			{ T = 0.66, Ease = "Out", Arc = 0.5, Mark = { 0, 4.42, 4.9, 180 }, Root = { -14, 0, 0, 0, -2.0, 0 }, Waist = { -26, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", -1.45, 5.4, 5.6 }, L = { "C", 1.45, 5.4, 5.6 }, RF = { "M", 0.5, 0, -0.1 }, LF = { "M", -0.5, 0, -0.1 } },
			{ T = 0.98, Mark = { 0, 4.42, 5.5, 32 }, Root = { -6, 0, 0, 0, -2.0, 0 }, Waist = { -14, 0, 0 }, Neck = { 10, 0, 0 }, R = { "B", 1.15, 1.4, -0.6 }, L = { "B", -0.6, -0.3, -1.1 } },
			{ T = 1.1, R = { "B", 1.55, 1.25, -0.5 }, Neck = { 6, 0, 6 } }, { T = 1.22, R = { "B", 1.1, 1.45, -0.6 } }, { T = 1.32, R = { "B", 0.3, 0.1, -1.1 }, Mark = { 0, 4.42, 5.9, 20 }, Root = { -10, 0, 0, 0, -2.05, 0 }, Waist = { -22, 0, 0 } },
			{ T = 1.44, Ease = "Out", Mark = { 0, 4.0, 7.5, 6 }, R = { "B", 0.15, 1.3, -0.9 }, L = { "B", -0.1, 0.9, -0.95 } }, -- passa para fora e escorrega pelo lençol
			{ T = 1.74, Ease = "In", Mark = { 0, -3.0, 7.6, 0 }, R = { "B", 0.15, 1.3, -0.9 }, L = { "B", -0.1, 0.9, -0.95 }, RF = { "H", 0.4, -1.6, -0.6, 10 }, LF = { "H", -0.4, -1.6, -0.6, 10 } },
			{ T = 1.75, Mark = { 0, -60, 7.6, 0 } },
		} },
	},
	OutKey = {
		Enter = { Length = J.Leave, Keys = {
			{ T = 0, Mark = { 0.85, 0, -3.7, 6 }, Root = { -16, 0, 0, 0, -1.5, 0 }, Waist = { -24, 0, 0 }, Neck = { 14, 4, 0 }, RF = { "M", 0.6, 0, -0.7 }, LF = { "M", -0.5, 0.18, 1.1, -62 }, R = { "B", 0.6, -0.4, -1.4 }, L = { "B", -0.6, -0.4, -1.4 } },
			{ T = 0.34, Ease = "Out", Mark = { 0.1, 0, -4.2, 8 }, Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 4, 0, 0 }, Neck = { 6, 0, 0 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 }, R = { "B", 1.1, 1.7, -0.5 }, L = { "B", -1.2, 0.2, -0.8 } }, -- a chave lá no alto
			{ T = 0.72, R = { "B", 1.1, 1.6, -0.5 }, Neck = { 4, 0, 5 } },
			-- na ponta dos pés: joelho alto, as mãos penduradas na frente
			{ T = 0.9, Mark = { 0.0, 0, -5.6, 8 }, Root = { 6, 0, 0, 0, 0.12, 0 }, Waist = { -14, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 0.5, 0.35, -1.05 }, L = { "B", -0.5, 0.35, -1.05 }, RF = { "M", 0.45, 0.9, -0.55, -30 }, LF = { "M", -0.45, 0.12, 0.2, -30 } },
			{ T = 1.12, Mark = { -0.4, 0, -7.5, 10 }, RF = { "M", 0.45, 0.12, -0.2, -30 }, LF = { "M", -0.45, 0.9, -0.5, -30 } },
			{ T = 1.36, Mark = { -0.8, 0, -9.0, -70 }, LF = { "M", -0.45, 0.02, -0.1, 0 }, RF = { "M", 0.45, 0.02, 0.1, 0 }, R = { "B", 0.7, -0.3, -1.0 }, L = { "B", -0.6, 0.3, -1.0 } },
			-- o carinho: a mão no quepe dele
			{ T = 1.5, Root = { -6, 0, 0, 0, -0.55, 0 }, Waist = { -30, 0, 0 }, Neck = { 6, 0, 6 }, R = { "C", 0.75, 2.85, -9.9 }, L = { "B", -0.5, 0.5, -0.9 } },
			{ T = 1.6, R = { "C", 1.1, 2.8, -9.75 } }, { T = 1.72, R = { "C", 0.7, 2.86, -10.05 } }, { T = 1.84, R = { "C", 1.1, 2.8, -9.75 } },
			{ T = 1.98, Root = { 0, 0, 0, 0, 0.05, 0 }, Waist = { -8, 0, 0 }, R = { "B", 0.7, -0.75, -0.9 }, L = { "B", -0.6, -0.6, -0.95 }, Neck = { 4, 0, 0 } },
			{ T = 2.2, Mark = { -1.8, 0, -9.0, 30 }, Root = { 6, 0, 0, 0, 0.12, 0 }, Waist = { -10, 0, 0 }, R = { "B", 0.65, -0.7, -0.95 }, L = { "B", -0.65, -0.7, -0.95 }, RF = { "M", 0.45, 0.9, -0.55, -30 }, LF = { "M", -0.45, 0.12, 0.2, -30 } },
			{ T = 2.42, Mark = { -2.5, 0, -9.1, 24 }, RF = { "M", 0.45, 0.12, -0.2, -30 }, LF = { "M", -0.45, 0.9, -0.5, -30 } },
			-- o tchauzinho para quem está olhando
			{ T = 2.58, Ease = "Out", Mark = { -2.8, 0, -9.1, 6 }, Root = { 2, 0, 0, 0, 0, 0 }, Waist = { -2, 0, 0 }, Neck = { 4, 0, 7 }, R = { "B", 1.75, 1.15, -0.45 }, L = { "B", -1.0, -0.8, -0.4 }, RF = { "M", 0.45, 0, 0 }, LF = { "M", -0.45, 0, 0.1 } },
			{ T = 2.68, R = { "B", 1.45, 1.35, -0.45 } },
			{ T = 2.8, R = { "B", 1.75, 1.15, -0.45 }, Neck = { 0, 0, 5 } },
		} },
	},
	Fail = {
		Enter = { Length = J.Fail, Keys = {
			{ T = 0, Mark = { 0.4, 0, -4.6, 0 }, Root = { 4, 0, 0, 0, -0.1, 0 }, Waist = { 6, 0, 0 }, Neck = { 6, 0, 0 }, R = { "B", 1.3, 0.8, -0.9 }, L = { "B", -1.3, 0.8, -0.9 }, RF = { "M", 0.55, 0, 0 }, LF = { "M", -0.55, 0, 0.2 } },
			-- cai sentada de susto: o rosto fica na altura do focinho
			{ T = 0.34, Ease = "In", Root = { 14, 0, 0, 0, -1.95, 0.2 }, Waist = { -6, 0, 0 }, Neck = { 10, 0, 0 }, R = { "B", 1.5, 0.3, -0.7 }, L = { "B", -1.5, 0.3, -0.7 }, RF = { "H", 0.7, -0.6, -1.7, 20 }, LF = { "H", -0.7, -0.75, -1.6, 20 } },
			{ T = 0.5, Ease = "Out", Root = { 20, 0, 0, 0, -1.9, 0.2 }, Neck = { 16, 10, 12 }, R = { "B", 1.6, 0.9, -0.4 }, L = { "B", -1.6, 0.7, -0.4 } },
			{ T = 0.64, Root = { 14, 0, 0, 0, -1.95, 0.2 }, Neck = { 8, 0, 0 } },
			{ T = 0.78, Ease = "Out", Root = { 21, 0, 0, 0, -1.9, 0.2 }, Neck = { 18, -10, -12 }, R = { "B", 1.6, 0.6, -0.4 }, L = { "B", -1.6, 1.0, -0.4 } },
			{ T = 1.02, Root = { 8, 0, 0, 0, -1.5, 0.1 }, Neck = { 10, 0, 0 } },
			-- a cabeçada no bumbum: voa para o corredor de braços abertos
			{ T = 1.18, Mark = { 0.4, 0, -5.2, 0 }, Root = { 0, 0, 0, 0, -0.1, 0 }, Waist = { -4, 0, 0 }, R = { "B", 1.2, 0.2, -0.8 }, L = { "B", -1.2, 0.2, -0.8 } },
			{ T = 1.36, Ease = "Out", Arc = 0.25, Mark = { 0.2, 0.2, -7.4, 8 }, Root = { -34, 0, 0, 0, 0.1, 0 }, Waist = { 12, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.4, 1.5, -0.7 }, L = { "B", -1.4, 1.5, -0.7 }, RF = { "H", 0.5, -1.5, 0.9, -40 }, LF = { "H", -0.5, -1.7, 0.6, -30 } },
			{ T = 1.6, Ease = "Linear", Mark = { -0.2, 0.1, -10.2, 8 }, Root = { -50, 0, 0, 0, 0, 0 } },
		} },
	},
}
JailActs.Body = BODY

---------------------------------------------------------------------
-- O Sargento
---------------------------------------------------------------------

local function about(name: string, rot: CFrame): CFrame
	local p = JailLook.Joints[name]
	local at = V(p[1], p[2], p[3])
	return CFrame.new(at) * rot * CFrame.new(-at)
end

-- p = { X, Y, Z, Yaw, Pitch, Roll, HeadUp, HeadOut, Nod (+ = focinho para baixo), Look, Tilt, Eye 0 a 1, EarE, EarD 0 a 1, Tail, Cap, CapTilt, Swing, NoKey }
local function dog(p: { [string]: any }): (CFrame, { [string]: any })
	local body = about("Corpo", turn(p.Pitch, 0, p.Roll))
	local head = body * CFrame.new(0, p.HeadUp or 0, p.HeadOut or 0) * about("Cabeca", turn(p.Nod, p.Look, p.Tilt))
	local eye = -64 * (p.Eye or 0)
	return CFrame.new(p.X or JailLook.Dog[1], p.Y or 0, p.Z or JailLook.Dog[3]) * turn(0, p.Yaw or JailLook.Dog[4], 0), {
		Corpo = body, Cabeca = head, Rabo = body * about("Rabo", turn(0, 0, p.Tail)),
		OlhoE = head * about("OlhoE", turn(eye)), OlhoD = head * about("OlhoD", turn(eye)),
		OrelhaE = head * about("OrelhaE", turn(0, 0, 105 * (p.EarE or 0))), OrelhaD = head * about("OrelhaD", turn(0, 0, -105 * (p.EarD or 0))),
		Quepe = head * CFrame.new(0, p.Cap or 0, 0) * about("Quepe", turn(0, 0, p.CapTilt)),
		Chave = if p.NoKey then false else body * about("Chave", turn(0, 0, p.Swing)),
	}
end

-- dormindo: o peito sobe e desce, o quepe balança; loud = o ronco alto
local function asleep(t: number, loud: number?): { [string]: any }
	local k = 1 + (loud or 0)
	local b = math.sin(t * TAU / 2.5)
	local up = math.max(0, b)
	return { HeadUp = 0.05 * k * up, Nod = 2 - 4 * k * up, Pitch = -0.7 * k * up, CapTilt = 3 * b * k, Swing = 4 * math.sin(t * TAU / 2.5 - 0.7), Tail = 6 * math.sin(t * 1.3), EarE = 0.03, EarD = 0.03, Eye = 0 }
end

---------------------------------------------------------------------
-- Os desenhos: peças soltas, feixes e luzes, tudo por conta do tempo
---------------------------------------------------------------------

local function part(d: Draw, shape: string, at: CFrame, size: Vector3, color: number, material: string?, alpha: number?)
	if (alpha or 0) < 0.985 and size.X > 0.004 and size.Y > 0.004 and size.Z > 0.004 then
		table.insert(d.Parts, { Shape = shape, At = at, Size = size, Color = color, Material = material, Alpha = alpha or 0 })
	end
end

local function ball(d: Draw, at: Vector3, size: number, color: number, material: string?, alpha: number?)
	part(d, "Ball", CFrame.new(at), Vector3.one * size, color, material, alpha)
end

local function shaft(d: Draw, a: Vector3, b: Vector3, w0: number, w1: number, color: number, a0: number, a1: number)
	if a0 < 0.985 or a1 < 0.985 then
		table.insert(d.Shafts, { a, b, w0, w1, color, a0, a1 })
	end
end

local function lamp(d: Draw, at: Vector3, color: number, range: number, power: number)
	table.insert(d.Lamps, { at, color, range, math.max(0, power) })
end

-- um pano, uma corda: cilindros de ponto em ponto
local function rope(d: Draw, points: { Vector3 }, thick: number, color: number)
	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		local far = (b - a).Magnitude
		if far > 0.01 then
			part(d, "Cylinder", CFrame.lookAt((a + b) / 2, b) * CFrame.Angles(0, math.pi / 2, 0), V(far + thick * 0.4, thick, thick), color)
		end
	end
end

-- a bolota que cai e quica
local function fall(from: Vector3, v: Vector3, age: number, floor: number, g: number, bounce: number): Vector3
	local p, vx, vy, vz, left = from, v.X, v.Y, v.Z, math.max(0, age)
	for _ = 1, 4 do
		local drop = (vy + math.sqrt(math.max(0, vy * vy + 2 * g * (p.Y - floor)))) / g
		if left <= drop then
			return V(p.X + vx * left, p.Y + vy * left - g * left * left / 2, p.Z + vz * left)
		end
		p = V(p.X + vx * drop, floor, p.Z + vz * drop)
		vy, vx, vz, left = (g * drop - vy) * bounce, vx * 0.5, vz * 0.5, left - drop
		if vy < 0.6 then
			break
		end
	end
	return p
end

-- a nuvem de pó de desenho: as bolotas incham e murcham
local function dust(d: Draw, at: Vector3, age: number, n: number, wide: number, high: number, color: number, life: number, seed: number)
	if age < 0 or age > life then
		return
	end
	local go = 1 - math.exp(-4 * age)
	for i = 1, n do
		local a = TAU * (i / n) + hash(seed + i) * 1.4
		local r = wide * go * (0.55 + 0.6 * hash(seed + i * 2.3))
		local last = life * (0.6 + 0.4 * hash(seed + i * 8.3))
		local size = wide * 0.42 * (0.6 + 0.6 * hash(seed + i * 1.7)) * (0.35 + 0.65 * go) * (1 - ramp(age, last * 0.4, last) ^ 2)
		ball(d, at + V(math.cos(a) * r, high * go * (0.25 + 0.75 * hash(seed + i * 4.1)), math.sin(a) * r), size, color, nil, 0.12)
	end
end

-- os torrões de terra que voam quando a colher cava
local function clods(d: Draw, at: Vector3, age: number, n: number, power: number, seed: number)
	if age < 0 or age > 0.9 then
		return
	end
	for i = 1, n do
		local a = TAU * hash(seed + i * 1.3)
		local v = V(math.cos(a) * (1 + 2.4 * hash(seed + i * 2.9)), power * (3.4 + 3 * hash(seed + i * 4.7)), math.sin(a) * (1 + 2.4 * hash(seed + i * 5.3)))
		local size = (0.1 + 0.16 * hash(seed + i * 6.1)) * (1 - ramp(age, 0.6, 0.9))
		ball(d, fall(at, v, age, 0.06, 15, 0.3), size, if i % 3 == 0 then 0xA9693F elseif i % 3 == 1 then 0x8A5636 else 0x6B4128)
	end
end

local function sparks(d: Draw, at: Vector3, age: number, n: number, reach: number, seed: number, life: number)
	if age < 0 or age > life then
		return
	end
	local open, fade, speed = 1 - math.exp(-7 * age), ramp(age, life * 0.35, life), math.exp(-7 * age)
	for i = 1, n do
		local a, up = TAU * hash(seed + i), -0.2 + 1.2 * hash(seed + i * 3.1)
		local far = reach * (0.35 + 0.65 * hash(seed + i * 7.7))
		local out = V(math.cos(a), up, math.sin(a) * 0.8)
		local p = at + out * far * open - V(0, 3 * age * age, 0)
		local go = out * far * 7 * speed - V(0, 6 * age, 0)
		local thick = (0.025 + 0.03 * hash(seed + i * 5.3)) * (1 - fade)
		part(d, "Block", CFrame.lookAt(p, p + go), V(thick, thick, 0.08 + 0.045 * go.Magnitude), if i % 2 == 0 then 0xFFD25A else 0xFFF3C4, "Neon")
	end
end

-- o ronco desenhado: os "z" sobem da cabeça dele, crescem e somem (de frente para a câmera)
local function snore(d: Draw, at: Vector3, face: CFrame, t: number, n: number, gain: number)
	if gain <= 0.02 then
		return
	end
	for i = 1, n do
		local u = (t / 2.5 + i / n) % 1
		local size = (0.3 + 0.5 * u) * gain
		local spot = at + face.RightVector * (0.3 + 0.8 * u + 0.12 * math.sin(6 * u + i)) + V(0, 0.15 + 2.4 * u, 0)
		local z = CFrame.new(spot) * face.Rotation * turn(0, 0, 10 * math.sin(5 * u + i))
		local alpha = math.max(1 - ramp(u, 0, 0.12), ramp(u, 0.7, 1))
		for _, s in { -1, 1 } do
			part(d, "Block", z * CFrame.new(0, s * size * 0.42, 0), V(size * 0.88, size * 0.2, size * 0.16), 0xFFFFFF, nil, alpha)
		end
		part(d, "Block", z * turn(0, 0, 47), V(size * 1.0, size * 0.2, size * 0.15), 0xFFFFFF, nil, alpha)
	end
end

-- o aviso em cima da cabeça dele: um "!" gordo que salta
local function alert(d: Draw, at: Vector3, face: CFrame, age: number, color: number, size: number)
	local k = size * (1 + 0.5 * math.exp(-9 * age) * math.cos(24 * age))
	local at_ = CFrame.new(at) * face.Rotation
	part(d, "Ball", at_ * CFrame.new(0, 0.5 * k, 0), V(0.42, 1.06, 0.34) * k, color, "Neon")
	part(d, "Ball", at_ * CFrame.new(0, -0.36 * k, 0), V(0.38, 0.38, 0.34) * k, color, "Neon")
	part(d, "Ball", at_ * CFrame.new(0, 0.5 * k, -0.14 * k), V(0.6, 1.26, 0.3) * k, 0x2B2D48) -- o contorno, atrás
	part(d, "Ball", at_ * CFrame.new(0, -0.36 * k, -0.14 * k), V(0.56, 0.56, 0.3) * k, 0x2B2D48)
end

local function heart(d: Draw, at: Vector3, face: CFrame, size: number, alpha: number)
	local h = CFrame.new(at) * face.Rotation
	for _, s in { -1, 1 } do
		part(d, "Ball", h * CFrame.new(s * 0.21 * size, 0.1 * size, 0) * turn(0, 0, -s * 40), V(0.56, 0.98, 0.3) * size, 0xFF5A78, nil, alpha)
	end
	part(d, "Ball", h * CFrame.new(0, -0.14 * size, 0), V(0.4, 0.62, 0.27) * size, 0xFF5A78, nil, alpha)
end

-- o anel no chão em volta de um ponto: n pedacinhos
local function ring(d: Draw, at: Vector3, r: number, wide: number, color: number, n: number, alpha: number?)
	local long = TAU * r / n * 1.12
	for i = 1, n do
		local a = TAU * i / n
		part(d, "Block", CFrame.new(at + V(math.cos(a) * r, 0, math.sin(a) * r)) * CFrame.Angles(0, -a, 0), V(wide, 0.06, long), color, "Neon", alpha)
	end
end

---------------------------------------------------------------------
-- As câmeras: { pos, olhar, lente } no começo e no fim do plano
---------------------------------------------------------------------

local HALL = { { 1.5, 4.6, -19.7 }, { -0.1, 2.3, -6 }, 38 } -- do corredor: o Sargento na frente, a grade, a pessoa no beliche e a lua
local SHOTS: { [string]: { any } } = {
	Enter = { { 0, 1.4, { 1.2, 4.7, -19.9 }, { -0.1, 2.35, -6 }, 38, HALL[1], HALL[2], HALL[3] } },
	Dig = { { 0, 1, { -1.2, 2.55, 5.0 }, { 2.75, 1.85, -1.2 }, 58, { -1.2, 2.55, 5.0 }, { 2.75, 1.85, -1.2 }, 58 } },
	Saw = { { 0, 1, { 0.95, 6.75, 11.8 }, { 0.12, 5.75, 5.2 }, 41, { 0.95, 6.75, 11.8 }, { 0.12, 5.75, 5.2 }, 41 } }, -- de fora, pela janela: ela serra e ele dorme lá atrás
	Key = { { 0, 1, { -2.35, 2.35, -13.1 }, { 0.55, 2.0, -7.4 }, 55, { -2.35, 2.35, -13.1 }, { 0.55, 2.0, -7.4 }, 55 } },
	OutDig = {
		{ 0, 0.3, { -1.2, 2.55, 5.0 }, { 2.75, 1.85, -1.2 }, 58, { -2.9, 3.3, 5.2 }, { 3.0, 2.75, -0.4 }, 64 }, -- recua: ela cabe de pé
		{ 0.3, 1.42, { -2.9, 3.3, 5.2 }, { 3.0, 2.75, -0.4 }, 64, { -2.3, 2.9, 5.0 }, { 3.0, 1.9, 0.2 }, 56 },
		{ 1.42, 2.8, { -1.1, 2.15, 5.65 }, { 2.35, 1.35, 0.0 }, 44, { -0.8, 2.05, 5.45 }, { 2.35, 1.4, 0.0 }, 42 },
	},
	OutSaw = {
		{ 0, 1.86, { -2.2, 3.5, -3.6 }, { 0.15, 5.1, 6 }, 52, { -1.9, 3.7, -3.0 }, { 0.1, 5.2, 6 }, 48 },
		{ 1.86, 2.8, HALL[1], HALL[2], HALL[3], { 1.3, 4.5, -19.1 }, { -0.1, 2.3, -6 }, 38 },
	},
	OutKey = {
		{ 0, 0.34, { -2.35, 2.35, -13.1 }, { 0.55, 2.0, -7.4 }, 55, { -2.35, 2.4, -13.3 }, { 0.5, 2.1, -7.4 }, 54 },
		{ 0.34, 2.8, { -1.5, 3.9, -18.6 }, { 0.15, 2.6, -6.5 }, 40, { -1.0, 3.7, -18.6 }, { -0.6, 2.7, -8.4 }, 41 },
	},
	Fail = { { 0, 1.6, { -2.6, 3.9, -16.2 }, { 0.5, 2.6, -5.8 }, 41, { -2.4, 3.8, -16.6 }, { 0.4, 2.9, -6.2 }, 42 } },
}
JailActs.Shots = SHOTS

local function v3(p: { number }): Vector3
	return V(p[1], p[2], p[3])
end

-- kicks = { { idade, força } }: o tranco de cada batida
local function camera(scene: string, t: number, opts: any, kicks: { { number } }): (CFrame, number)
	local shot = SHOTS[scene][1]
	for _, one in SHOTS[scene] do
		if t >= one[1] - 1e-6 then
			shot = one
		end
	end
	local w = if #SHOTS[scene] == 1 and not JailActs.Length[scene] then 0 else BodyClips.Eases.InOut(ramp(t, shot[1], shot[2]))
	local pos, look = v3(shot[3]):Lerp(v3(shot[6]), w), v3(shot[4]):Lerp(v3(shot[7]), w)
	local fov = shot[5] + (shot[8] - shot[5]) * w
	local kick, swing = 0, 0
	if not opts.Less then
		for _, b in kicks do
			local age = b[1]
			if age >= 0 and age < 0.6 then
				local k = b[2] * math.exp(-8 * age)
				kick += k * math.cos(44 * age)
				swing += k * math.sin(37 * age)
			end
		end
	end
	local aspect = opts.Aspect or 16 / 9
	if aspect < 16 / 9 then -- tela mais estreita: a lente abre
		fov = math.min(100, math.deg(2 * math.atan(math.tan(math.rad(fov / 2)) * (16 / 9) / aspect)))
	end
	return CFrame.lookAt(pos, look) * CFrame.new(swing * 0.07, kick * 0.1, 0) * turn(0, 0, swing * 1.1), fov
end

---------------------------------------------------------------------
-- O instante
---------------------------------------------------------------------

local function gateAt(u: number): CFrame
	return CFrame.new(0, JailLook.Gate[2] * u, 0)
end

local function hand(t: number, seconds: number): CFrame -- o ponteiro: uma volta inteira é o tempo todo que ela tem
	local c = JailLook.Clock
	local at = V(c[1], c[2], c[3])
	return CFrame.new(at) * CFrame.Angles(math.rad(360 * math.clamp(t / seconds, 0, 1)), 0, 0) * CFrame.new(-at)
end

-- quanto tempo faz desde a última marca com um desses nomes (e o número dela)
local function since(play: any, t: number, names: { [string]: boolean }): (number, any)
	for i = #play.Marks, 1, -1 do
		local m = play.Marks[i]
		if names[m.Name] then
			return t - m.At, m
		end
	end
	return 999, nil
end

-- as barras da janela: a serrada cai, quica no peitoril e fica no chão. ages[n] = há quanto tempo ela caiu
local function bars(cell: { [string]: any }, ages: { [number]: number })
	for n, age in ages do
		if age >= 0 then
			local p = JailLook.Bars[n]
			local lie = V(p[1] * 1.6 + 0.3 * (n - 2), 0.22, 3.3 - 0.45 * n)
			local at = V(p[1], p[2], p[3])
			local u = math.min(1, age / 0.5)
			local spot = at:Lerp(lie, smooth(u)) + V(0, 1.1 * math.sin(math.pi * u) * (1 - u), 0)
			local hop = 0.35 * hump(age, 0.5, 0.72)
			cell["Barra" .. n] = CFrame.new(spot + V(0, hop, 0)) * turn(0, 12 * n * u, 0) * turn(-90 * u, 0, 0) * turn(0, 0, 60 * u) * CFrame.new(-at)
		end
	end
end

-- o balde virado em que ela sobe para alcançar a janela
local STEP_X = -0.85
local function bucket(d: Draw)
	for _, b in { { 0.58, 1.16, 1.8, 0x8FA3C8 }, { 0.1, 0.2, 2.1, 0x6F84AC }, { 1.2, 0.08, 1.66, 0xA9BBDA } } do
		part(d, "Cylinder", CFrame.new(STEP_X, b[1], 3.7) * turn(0, 0, 90), V(b[2], b[3], b[3]), b[4], "Metal")
	end
end

-- a luz do lugar: o corredor quente e a lua fria
local function lights(d: Draw, swing: number, low: boolean?)
	local l = JailLook.Lamp
	lamp(d, V(l[1] + swing * 0.04, l[2] - 0.6, l[3] - 0.6), 0xFFD79A, 16, 1.2)
	lamp(d, V(2.5, 6, -15.5), 0xFFE2BC, 18, 1.15) -- a do resto do corredor, que ilumina de frente
	lamp(d, V(0, 6.2, 4.2), 0x9DB8FF, 15, 1.5)
	lamp(d, V(-0.8, 5.4, -1.8), 0xA9B6F2, 15, 0.95)
	if not low then
		for i = -1, 1 do
			shaft(d, V(i * 0.86, 6.3, 5.6), V(i * 1.25 - 0.5, 0.1, -1.6 + 0.3 * i), 0.62, 1.15, 0xAFC4FF, 0.72, 1)
		end
	end
end

local HIT, MISS = { Hit = true, Won = true }, { Miss = true }

-- a mão num ponto que não é de uma linha do tempo (a mesma conta do RobPose, por cima do corpo já pronto)
local function reach(body: any, rig: any, side: string, target: Vector3)
	local a, b, c = rig.Joints[side .. "Shoulder"], rig.Joints[side .. "Elbow"], rig.Joints[side .. "Wrist"]
	if not (a and b and c) then
		return
	end
	local up = (a.C1:Inverse() * b.C0).Position
	local low = (b.C1:Inverse() * c.C0).Position + c.C1:Inverse().Position
	local shoulder = body.Torso * a.C0
	local st, et = ArmIK.Solve(up, low, shoulder:PointToObjectSpace(target), if side == "Right" then 1 else -1)
	body.Joints[side .. "Shoulder"], body.Joints[side .. "Elbow"] = st, et
	body.Palms[string.sub(side, 1, 1)] = shoulder * st * CFrame.new(up) * et * CFrame.new(low)
end

function JailActs.At(scene: string, t: number, opts: any): State
	local d: Draw = { Parts = {}, Shafts = {}, Lamps = {} }
	local cell: { [string]: any } = {}
	local tools = {}
	local rig = opts.Rig
	local kicks = {}
	local play = opts.Play
	local seconds = opts.Seconds or J.Seconds
	local spoon = JailActs.Tool.Dig[opts.Spoon or 1]
	local solo = nil :: any -- a parte do corpo, a hora dela e o que muda
	local dogs = asleep(t)
	local zzz, warn, warnColor = 1, nil :: number?, 0xFFC634
	local clockAt = if play then t else opts.From or 0
	local tileAt, x, z = V(JailLook.Tile[1], 0, JailLook.Tile[3]), JailLook.Tile[1], JailLook.Tile[3]
	local swing = 0
	if JailActs.Beats[scene] then
		for _, b in JailActs.Beats[scene] do
			table.insert(kicks, { t - b[1], b[3] })
		end
	end

	if scene == "Enter" then
		clockAt = 0
		local down = ramp(t, 0.44, 0.62)
		local jump = 0.05 * hump(t, 0.62, 0.74)
		cell.Grade = gateAt(1 - down * down + jump)
		dust(d, V(0, 0.1, JailLook.Gate[1]), t - 0.62, 12, 3.4, 0.9, 0xD8D2C8, 0.6, 3)
		for i = 0, 5 do
			sparks(d, V(-3.64 + 1.456 * i, 0.1, JailLook.Gate[1] - 0.2), t - 0.62, if opts.Low then 2 else 4, 0.8, 30 + i, 0.35)
		end
		swing = 14 * math.exp(-2.2 * math.max(0, t - 0.62)) * math.sin(9 * math.max(0, t - 0.62))
		-- o susto dele: abre um olho só um pouquinho, resmunga e volta a dormir
		local wake = hump(t, 0.62, 1.0)
		dogs.Eye, dogs.EarE, dogs.EarD = 0.5 * wake, 0.8 * wake, 0.8 * wake
		dogs.Cap, dogs.HeadUp = 0.5 * hump(t, 0.62, 0.84), dogs.HeadUp + 0.16 * hump(t, 0.62, 0.8)
		zzz = smooth(ramp(t, 1.0, 1.25))
		dust(d, V(SEAT[1], SEAT[2], SEAT[3]), t - 0.26, 8, 1.5, 0.5, 0xF2EBDD, 0.5, 9)
		solo = { "Enter", "Enter", t }
	elseif scene == "Dig" then
		local hit, mark = since(play, t, HIT)
		local miss = since(play, t, MISS)
		table.insert(kicks, { hit, 0.3 })
		table.insert(kicks, { miss, 0.45 })
		-- o ladrilho: cada cavada solta ele mais um pouco
		local lift = 0.035 * play.Count + 0.22 * hump(hit, 0.05, 0.26)
		local side = if play.Count % 2 == 0 then 1 else -1
		cell.Ladrilho = CFrame.new(x, lift, z) * turn(side * (1.2 * play.Count * 0.5 + 5 * hump(hit, 0.05, 0.26)), 0, 2.4 * play.Count * 0.5) * CFrame.new(-x, 0, -z)
		local edge = V(3.72, 0.1, 0.18)
		clods(d, edge, hit - 0.05, if opts.Low then 7 else 14, 1, 17 * play.Count)
		dust(d, edge, hit - 0.05, 7, 1.1, 0.7, 0xD9B48C, 0.5, 5 * play.Count)
		sparks(d, edge, miss - 0.05, 9, 1.0, 71, 0.35)
		if play.Count > 0 then -- o montinho de terra que cresce do lado
			local k = (play.Count / J.Dig.Hits) ^ 0.5
			part(d, "Ball", CFrame.new(5.0, 0.02, 2.2), V(1.7, 0.95, 1.5) * k, 0x8A5636)
			part(d, "Ball", CFrame.new(4.5, 0.0, 2.6), V(1.0, 0.5, 0.9) * k, 0xA9693F)
			part(d, "Ball", CFrame.new(5.35, 0.0, 2.75), V(0.8, 0.4, 0.8) * k, 0x6B4128)
		end
		-- os anéis: o verde é a hora certa; o outro vem fechando em cima dele
		local set = opts.Set or J.Dig
		if play.Ring and t >= play.Ring.From and not play.Won then
			local r0, r1 = 4.3, 1.86
			local u = (t - play.Ring.From) / (play.Ring.To - play.Ring.From)
			local r = math.max(0.9, r0 + (r1 - r0) * u)
			local wide = (r0 - r1) / (play.Ring.To - play.Ring.From) * set.Window * 2
			local near = math.abs(t - play.Ring.To) <= set.Window
			ring(d, tileAt + V(0, 0.2, 0), r1, wide, if near then 0x8CFF7A else 0x4FD06A, 30, if near then 0.05 else 0.35)
			ring(d, tileAt + V(0, 0.3, 0), r, 0.17, if near then 0xFFFFFF else 0xFFE27A, 34, 1 - ramp(u, 0, 0.12))
		end
		solo = if hit < 0.36 then { "Dig", "Work", hit } elseif miss < 0.7 then { "Dig", "WorkB", miss } else { "Dig", "Enter", t % 1 }
		dogs.EarD = math.max(dogs.EarD, 0.35 * hump(miss, 0, 0.5))
		if mark and mark.Name == "Won" then
			cell.Ladrilho = CFrame.new(0, 0.3, 0)
		end
	elseif scene == "Saw" then
		local cut = since(play, t, { Cut = true, Bar = true, Won = true })
		local red = since(play, t, { Red = true })
		local fallen = {}
		for _, m in play.Marks do
			if m.Name == "Bar" then
				fallen[m.N] = t - m.At
				table.insert(kicks, { t - m.At - 0.42, 0.4 })
			end
		end
		bars(cell, fallen)
		table.insert(kicks, { red, 0.5 })
		local set = opts.Set or J.Saw
		local bar = math.min(set.Bars, play.Count // set.Cuts + 1)
		local deep = (play.Count % set.Cuts) / set.Cuts
		local fresh = fallen[bar - 1] or 999
		local p = JailLook.Bars[bar]
		local from = JailLook.Bars[math.max(1, bar - 1)][1]
		local bx = from + (p[1] - from) * smooth(ramp(fresh, 0.15, 0.5))
		-- o serrote: a cada toque a lâmina vai de um lado para o outro
		local way = if play.Count % 2 == 0 then 1 else -1
		local stroke = 0.42 * way * (1 - 2 * (1 - smooth(ramp(cut, 0, 0.11))))
		if red < 1 then
			stroke = 0
		end
		local y = 5.35
		local buzz = if red < 0.4 then 0.03 * math.sin(90 * red) else 0
		local at = CFrame.new(bx - 1.15 + stroke + buzz, y, 5.54 + 0.3 * deep) * turn(0, -90, 90)
		table.insert(tools, { Name = "Serrote", At = at })
		solo = if red < 1 then { "Saw", "Shock", red } else { "Saw", "Enter", 0 }
		solo.Prop, solo.Grip = at, V(math.min(bx + 0.95, JailLook.Bars[3][1]), y - 0.72, 5.62)
		if not play.Won then
			-- o corte: a fresta clara na barra, as faíscas e o pó de ferro
			part(d, "Block", CFrame.new(p[1], y, 5.75 + 0.15 * deep), V(0.34, 0.07, 0.06 + 0.3 * deep), 0x141A38)
			if cut < 0.1 then
				part(d, "Ball", CFrame.new(p[1], y, 5.8), V(0.3, 0.2, 0.2), 0xFFE9A0, "Neon", 0.2)
			end
		end
		sparks(d, V(p[1], y, 5.95), cut, if opts.Low then 5 else 9, 0.8, 7 * play.Count, 0.3)
		table.insert(tools, { Name = "MuroFora", At = CFrame.identity }) -- a câmera está do lado de fora
		bucket(d)
		-- ele: quanto mais barulho, mais a orelha sobe; no vermelho resmunga de olho aberto
		local noise = play.Noise
		dogs = asleep(t, if play.Snore then 1.2 else 0)
		local ear = smooth(ramp(noise, set.Green * 0.7, 1))
		dogs.EarE, dogs.EarD = ear, ear
		if red < 1 then
			local up = 1 - smooth(ramp(red, 0.7, 1))
			dogs.Eye, dogs.HeadUp, dogs.Nod, dogs.Look = 0.8 * up, 0.25 * up, -12 * up + 2 * math.sin(40 * red) * up, 4 * math.sin(24 * red) * up
			dogs.Cap = 0.4 * hump(red, 0, 0.25)
			warn, warnColor = red, 0xFF5A4A
			zzz = 0
		else
			zzz = if play.Snore then 1.5 else 1 - ear
		end
	elseif scene == "Key" then
		local caught = since(play, t, { Caught = true })
		local far = play.Reach
		if caught < 0.35 then -- a vara volta num puxão
			far += J.Key.Loss * (1 - smooth(ramp(caught, 0, 0.25)))
		end
		table.insert(kicks, { caught, 0.6 })
		solo = { "Key", "Enter", math.clamp(far, 0, 1) }
		if play.Holding then -- a força: a vara treme um tiquinho
			solo.Shake = 0.012 * math.sin(t * 31)
		end
		dogs = asleep(t)
		if play.Eye == "Ear" then
			local age = opts.EarAge or 0.2
			local up = BodyClips.Eases.Out(ramp(age, 0, 0.12))
			dogs.EarE, dogs.EarD = up, up
			dogs.HeadUp = 0.1 * up
			dogs.Nod = 0
			warn, zzz = age, 0
		elseif play.Eye == "Open" then
			local age = opts.OpenAge or 0.3
			local up = BodyClips.Eases.Out(ramp(age, 0, 0.1))
			dogs.EarE, dogs.EarD, dogs.Eye = 1, 1, up
			dogs.HeadUp, dogs.Nod, dogs.Look = 0.22, -10, 0
			zzz = 0
			if play.Caught then
				dogs.Look, dogs.Nod, dogs.Cap = 5 * math.sin(38 * t), -12 + 3 * math.sin(47 * t), 0.08 + 0.05 * math.sin(50 * t)
				warn, warnColor = caught, 0xFF5A4A
			end
		end
		dogs.Swing = (dogs.Swing or 0) + (if play.Reach > 0.9 then 10 * math.sin(20 * t) else 0)
	elseif scene == "OutDig" then
		-- o ladrilho voa, abre o buraco, e volta com a flor
		if t < 1.12 then
			local u = ramp(t, 0, 0.42)
			cell.Ladrilho = CFrame.new(x - 2.6 * u, 0.25 + 2.4 * math.sin(math.pi * u) * 0.8 + 0.1 * u, z + 2.0 * u) * turn(0, 40 * u, 0) * turn(0, 0, 200 * u - 20 * u) * CFrame.new(-x, 0, -z)
		else
			cell.Ladrilho = false
			local u = ramp(t, 1.12, 1.28)
			local y = 3.2 * (1 - u * u) + 0.32 * hump(t, 1.28, 1.44)
			table.insert(tools, { Name = "TampaFlor", At = CFrame.new(x, y, z) * turn(0, 60 * (1 - u), 6 * math.sin(26 * (t - 1.28)) * math.exp(-5 * math.max(0, t - 1.28))) })
		end
		clods(d, tileAt + V(0, 0.2, 0), t - 0.02, if opts.Low then 10 else 20, 1.4, 5)
		dust(d, tileAt, t - 0.02, 10, 1.8, 1.0, 0xD9B48C, 0.6, 7)
		dust(d, tileAt, t - 0.98, 10, 1.7, 1.2, 0xD9B48C, 0.6, 11)
		dust(d, tileAt, t - 1.28, 8, 1.8, 0.4, 0xD9B48C, 0.45, 13)
		part(d, "Ball", CFrame.new(5.0, 0.02, 2.2), V(1.7, 0.95, 1.5), 0x8A5636)
		part(d, "Ball", CFrame.new(4.5, 0.0, 2.6), V(1.0, 0.5, 0.9), 0xA9693F)
		part(d, "Ball", CFrame.new(5.35, 0.0, 2.75), V(0.8, 0.4, 0.8), 0x6B4128)
		if t < 0.52 then
			table.insert(tools, { Name = spoon, At = CFrame.new(fall(V(3.7, 1.6, 0.3), V(1.2, 6, 1.6), t, 0.2, 16, 0.3)) * turn(400 * t, 60, 90) })
		end
		if t >= 1.42 then -- ele chega aos pulinhos e cheira a flor
			local u = ramp(t, 1.42, 2.0)
			local hops = math.abs(math.sin(u * math.pi * 3))
			local at = V(-3.6, 0, -3.4):Lerp(V(1.0, 0, -1.55), u)
			local yaw = math.deg(math.atan2(x - 1.0, z + 1.55))
			local smell = ramp(t, 2.0, 2.15)
			local sniff = math.sin((t - 2.0) * 21) * smell
			dogs = { X = at.X, Y = 0.55 * hops * (1 - u * 0.3), Z = at.Z, Yaw = yaw + 14 * (1 - u), Pitch = -8 * hops * (1 - smell), Eye = 0.75 * (1 - 0.9 * ramp(t, 2.25, 2.4)), EarE = 0.3 + 0.5 * hops, EarD = 0.3 + 0.5 * hops,
				Nod = 8 * smell + 2.5 * sniff, HeadOut = 0.16 * smell + 0.05 * sniff, HeadUp = -0.05 * smell, Tail = 34 * math.sin(t * 26), Cap = 0.3 * hops * (1 - smell), CapTilt = 4 * sniff }
			cell.Grade = gateAt(1)
			zzz = 0
			lamp(d, V(0.2, 4.2, 3.6), 0xFFE6C4, 13, 1.1) -- a luz do corredor entra junto e clareia o rosto dele
			for i = 1, 2 do
				local age = t - 2.18 - 0.22 * (i - 1)
				if age > 0 then
					heart(d, V(1.7 + 0.42 * i, 2.15 + 0.9 * age, 0.1 + 0.3 * i), opts.Face or CFrame.identity, 0.46 * BodyClips.Eases.Out(ramp(age, 0, 0.15)), ramp(age, 0.4, 0.6))
				end
			end
		end
		solo = { "OutDig", "Enter", t }
	elseif scene == "OutSaw" then
		bars(cell, { [1] = 9, [2] = 9, [3] = math.max(0, t) })
		bucket(d)
		table.insert(tools, { Name = "Serrote", At = CFrame.new(fall(V(0.9, 4.2, 5.2), V(1.2, 2, -2.6), t, 0.2, 18, 0.3)) * turn(0, 40 + 200 * math.min(t, 0.6), 90) })
		-- a corda de lençol: do beliche ao peitoril e lá fora. Estica quando ela desce
		local tight = ramp(t, 1.3, 1.45)
		local shiver = 0.07 * math.sin(38 * t) * tight * (1 - ramp(t, 1.8, 2.4)) + 0.04 * math.sin(3 * t) * ramp(t, 1.9, 2.2)
		local a, b = V(-3.02, 6.4, 3.9), V(-0.75, 4.5, 5.7)
		local sag = 0.9 * (1 - tight) + 0.12
		local grown = smooth(ramp(t, 0.3, 0.6))
		if grown > 0 then
			local points = {}
			for i = 0, 6 do
				local u = i / 6 * grown
				points[i + 1] = a:Lerp(b, u) + V(shiver * math.sin(math.pi * u), -sag * math.sin(math.pi * u), 0)
			end
			for i = 1, 6 do
				rope(d, { points[i], points[i + 1] }, 0.3, if i % 2 == 0 then 0xF7F3E6 else 0xF0705E)
			end
			ball(d, a, 0.5, 0xF7F3E6)
			if grown >= 1 then
				rope(d, { b, V(-0.75, 4.42, 6.4), V(-0.72 + shiver, 1.5, 6.95) }, 0.3, 0xF7F3E6)
				ball(d, V(-0.9, 5.42, 5.05), 0.42, 0xF7F3E6)
			end
		end
		dust(d, V(0.8, 0.2, 2.0), t - 0.42, 7, 1.0, 0.4, 0xC9CEE4, 0.45, 21)
		zzz = 1.2
		solo = { "OutSaw", "Enter", t }
	elseif scene == "OutKey" then
		local up = smooth(ramp(t, 0.5, 0.95))
		cell.Grade = gateAt(up)
		dogs.NoKey = t > 0.05
		-- a chave: vem na ponta da vara e fica na mão
		solo = { "OutKey", "Enter", t }
		solo.Hand = if t < 1.4 then "ChaveDelegacia" else nil
		if t < 0.3 then
			local u = smooth(ramp(t, 0, 0.3))
			table.insert(tools, { Name = "VaraAnzol", At = CFrame.new(0.46 + 1.74 * u, 1.5 - 1.2 * u, -4.69 + 2.39 * u) * turn(20 * u, 1 - 49 * u, 70 * u) })
		else
			table.insert(tools, { Name = "VaraAnzol", At = CFrame.new(2.2, 0.18, -2.3) * turn(2, -48, 80) })
		end
		-- o carinho: ele sorri dormindo, o rabo abana e sobe um coração
		local pat = ramp(t, 1.5, 1.6) * (1 - ramp(t, 2.1, 2.4))
		dogs.Tail = (dogs.Tail or 0) + 40 * pat * math.sin(30 * t)
		dogs.Nod = dogs.Nod + 4 * pat * math.sin(26 * t)
		dogs.CapTilt = 6 * pat * math.sin(26 * t)
		dogs.EarE, dogs.EarD = 0.12 * pat, 0.12 * pat
		zzz = 1
		for i = 1, 2 do
			local age = t - 1.62 - 0.26 * (i - 1)
			if age > 0 then
				heart(d, V(0.9 + 1.0 * i, 3.05 + 1.3 * age, -10), opts.Face or CFrame.identity, 0.72 * BodyClips.Eases.Out(ramp(age, 0, 0.15)), ramp(age, 0.7, 0.95))
			end
		end
	elseif scene == "Fail" then
		cell.Grade = gateAt(BodyClips.Eases.Out(ramp(t, 0.12, 0.4)))
		zzz = 0
		-- acorda num pulo, vem de frente e lambe duas vezes; a nuvem esconde a volta; e a cabeçada
		if t < 1.1 then
			local hop = ramp(t, 0.06, 0.36)
			local lick = math.max(hump(t, 0.4, 0.62), hump(t, 0.68, 0.92))
			-- de lado: a lambida aparece inteira
			dogs = { X = JailLook.Dog[1] + (2.0 - JailLook.Dog[1]) * hop, Y = 1.1 * math.sin(math.pi * hop), Z = JailLook.Dog[3] + (-6.7 - JailLook.Dog[3]) * hop, Yaw = JailLook.Dog[4] + (-38 - JailLook.Dog[4]) * smooth(hop), Pitch = -14 * hump(t, 0.06, 0.36) - 16 * smooth(ramp(t, 0.3, 0.42)), Eye = 1, EarE = 0.7, EarD = 0.7,
				HeadUp = 0.2 * smooth(ramp(t, 0.3, 0.42)) + 0.3 * lick, HeadOut = 0.25 * lick, Nod = 10 - 34 * lick, Tail = 40 * math.sin(28 * t), Cap = 0.7 * math.sin(math.pi * hop) + 0.12 * lick }
			if lick > 0.02 then -- a língua: do queixo à testa
				local mouth, bend, tip = V(1.0, 1.95 + 0.3 * lick, -5.5), V(0.62, 1.95 + 0.4 * lick, -5.85), V(0.5, 2.2 + 1.2 * lick, -5.3)
				for i = 0, 4 do -- chata e larga, com o risco no meio
					local u = i / 4
					local way = (bend - mouth):Lerp(tip - bend, u).Unit
					local at = CFrame.fromMatrix(mouth:Lerp(bend, u):Lerp(bend:Lerp(tip, u), u), way:Cross(V(0, 0, 1)).Unit, way)
					part(d, "Ball", at, V(0.84 + 0.2 * u, 0.4 + 0.42 * lick, 0.24), 0xFF8A9C)
					part(d, "Ball", at * CFrame.new(0, -0.04, -0.09), V(0.13, 0.36 + 0.34 * lick, 0.12), 0xE25F7A)
				end
				for i = 1, 5 do
					local a = i * 1.3
					ball(d, tip + V(math.cos(a) * 0.9 * lick, 0.3 + 0.5 * math.sin(a) * lick, 0.1), 0.16 * lick, 0xBFE9FF, nil, 0.2)
				end
			end
		else
			local push = hump(t, 1.12, 1.42)
			dogs = { X = 0.4, Z = -2.4 - 1.5 * push, Y = 0.3 * push, Yaw = 180, Pitch = 6 * push, Nod = 14 * push, Eye = 1, EarE = 0.5, EarD = 0.5, Tail = 40 * math.sin(28 * t), Cap = 0.35 * push }
		end
		dust(d, V(0.4, 0.9, -5.6), t - 0.98, 16, 2.6, 2.6, 0xF2EBDD, 0.42, 41)
		dust(d, V(0.4, 1.4, -4.8), t - 1.2, 8, 1.4, 1.0, 0xF2EBDD, 0.35, 47)
		solo = { "Fail", "Enter", t }
	end

	local cam, fov = camera(scene, t, opts, kicks)
	local dogAt, moves = dog(dogs)
	local crown = dogAt * (moves.Cabeca * V(JailLook.Joints.Quepe[1], JailLook.Joints.Quepe[2] + 0.75, JailLook.Joints.Quepe[3]))
	lights(d, swing, opts.Low)
	snore(d, crown + V(0, 0.1, 0), cam, t, if opts.Low or opts.Less then 2 else 3, zzz)
	if warn then
		local size = if scene == "Key" then 0.66 else 1 -- de perto, menor: ele cabe inteiro na tela
		-- na chave ele fica do lado do quepe: em cima, no celular, a faixa do relógio tapa
		alert(d, crown + (if scene == "Key" then V(2.7, -0.85, -0.3) else V(0, 0.95 * size + 0.06, 0)), cam, warn, warnColor, size)
	end
	cell.Ponteiro = hand(clockAt, seconds)
	if cam.Z < -12 then
		cell.Fundo = false -- a câmera olha por trás da parede do corredor
	elseif cam.Z > 7 then
		cell.Ceu, cell.Lua = false, false -- a câmera está do lado de fora: é a lua que ilumina ela
		lamp(d, V(1.5, 8, 10.5), 0xC9D6FF, 13, 1.5)
	end
	if swing ~= 0 then
		local at = V(JailLook.Lamp[1], 9, JailLook.Lamp[3])
		cell.Luminaria = CFrame.new(at) * turn(0, 0, swing) * CFrame.new(-at)
		cell.Lampada = cell.Luminaria
	end

	local body = nil
	if rig and solo then
		local act = BODY[solo[1]]
		local home = CFrame.new(SEAT[1], SEAT[2] - (rig.Stand - rig.Scale), SEAT[3]) * turn(0, SEAT[4], 0)
		body = RobPose.Solve(act, rig, solo[2], solo[3], home)
		if solo.Prop then -- o serrote manda na mão: a direita vai com ele, a outra segura na barra do lado
			reach(body, rig, "Right", solo.Prop.Position)
			reach(body, rig, "Left", solo.Grip)
		elseif body.Prop and (scene == "Dig" or scene == "Key") then
			local at = body.Prop
			if solo.Shake then
				at *= CFrame.new(0, solo.Shake, 0)
			end
			local name = if scene == "Dig" then spoon else "VaraAnzol"
			if scene == "Dig" then
				local miss = since(play, t, MISS)
				at *= turn(0, 0, 10 * math.sin(60 * miss) * math.exp(-6 * miss)) -- a colher vibrando
			end
			table.insert(tools, { Name = name, At = at })
		end
		if solo.Hand then
			table.insert(tools, { Name = solo.Hand, At = CFrame.new(body.Palms.R.Position) * turn(0, 20, 8 * math.sin(14 * t)) })
		end
	end
	return { Cell = cell, Dog = dogAt, DogMoves = moves, Tools = tools, Body = body, Camera = cam, Fov = fov, Draw = d }
end

---------------------------------------------------------------------
-- Os risquinhos de giz: quatro em pé e um atravessado, de cinco em cinco
---------------------------------------------------------------------

function JailActs.Chalk(escapes: number): ({ { At: CFrame, Size: Vector3 } }, number)
	local m = JailLook.Marks
	local out = {}
	local fit = 30
	local n = math.min(escapes, fit)
	for i = 0, n - 1 do
		local group, k = i // 5, i % 5
		local gx = m[1] + 0.92 - 0.92 * (group % 3) -- de quem olha, da esquerda para a direita (a parede é vista de dentro: +X fica à esquerda)
		local gy = m[2] + 0.62 - 1.2 * (group // 3)
		local wob = (hash(i * 3.1) - 0.5) * 9
		if k < 4 then
			table.insert(out, { At = CFrame.new(gx + 0.24 - 0.16 * k, gy, m[3] - 0.02) * turn(0, 0, wob), Size = V(0.07, 0.72 + 0.1 * hash(i), 0.05) })
		else
			table.insert(out, { At = CFrame.new(gx, gy, m[3] - 0.05) * turn(0, 0, 62 + wob), Size = V(0.07, 0.92, 0.05) })
		end
	end
	return out, escapes - n
end

return JailActs
