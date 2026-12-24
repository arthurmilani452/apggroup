--[[
	RobItemsSmall: o roubo dos itens das lojinhas (o pedestal aberto), um jeito por raridade: Sneak (Comum), Magic (Raro) e Fishing (Épico). O
	formato e o quadro estão no Shared/RobItems e no Shared/RobActs. Puro.
]]

local Acts: { [string]: any } = {}

---------------------------------------------------------------------
-- Comum (1,5 s): o distraído. De costas para o item, assobiando, espia para um lado e para o outro, pega sem olhar e usa de chapéu
---------------------------------------------------------------------

Acts.Sneak = {
	Style = "Sneak",
	Carry = 2.4,
	Mouth = { 0, 1.4, 0, 0, 0.6 },
	Money = { Confetti = 0 },
	Light = { 2.8, 3.4, -7, 11.5, 1.9, 255, 238, 212 },
	Lights = {
		{ 1.2, 5, -1.8, 9, 1.7, 255, 228, 176 }, -- em cima do item e do rosto (curtas: a parede fica mais escura do que ele)
		{ -1.9, 4, -0.9, 7, 1.7, 130, 196, 255 }, -- o contorno, por trás: solta ele da parede
		{ 2.4, 2.4, -6.8, 9, 1.2, 255, 218, 150, "Last" }, -- de frente, da espiada ao chapéu
	},
	Sounds = {
		Hop = { { "Hit_Chinelo", 0.7, 1.35 } }, -- o item caindo na cabeça
		Click = { { "Throw", 0.8, 1.2 }, { "Tchaching", 0.45, 1.3 } },
	},
	Enter = { -- vem de costas, passeando, com as mãos para trás e o nariz para cima
		Length = 0.6,
		Keys = {
			{ T = 0.1, Ease = "Out", Root = { 7, 0, 0, 0, 0.05, 0 }, Waist = { 5, 0, 0 }, Neck = { 12, -14, 6 }, R = { "B", 0.55, -0.8, 0.8 }, L = { "B", -0.55, -0.8, 0.8 }, RF = { "M", 0.5, 0.4, -0.6, 24 } },
			{ T = 0.3, Ease = "InOut", Arc = 0.2, Mark = { 0.45, -3.2, -3.3, 80 }, Root = { 7, 6, -8, 0.1, 0.05, 0 }, Neck = { 12, 10, -8 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0.45, -0.6, 24 } },
			{ T = 0.52, Ease = "InOut", Arc = 0.2, Mark = { 0, -3.2, -2.3, 0 }, Root = { 7, -4, 8, -0.1, 0.05, 0 }, Neck = { 14, 0, 8 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.6, Ease = "Out", Root = { 7, 0, 0, 0, 0, 0 }, Waist = { 5, 0, 0 }, Neck = { 14, 6, 4 }, Item = { "C", 0, 0.3, 0 } },
		},
		Beats = { { 0.04, "Tune", 0.42, { -1.2, 2.6, -6.6 } }, { 0.26, "Tune", 0.42, { -1.2, 1.9, -4.8 } }, { 0.3, "Step", 0.5 }, { 0.52, "Step", 0.5 } },
	},
	Last = { -- espia para um lado, espia para o outro (o corpo vai junto), e as mãos vão sozinhas para trás: fecham no item quando o segurar completa
		Length = 0.9,
		Keys = {
			{ T = 0.16, Ease = "Back", Root = { 5, 16, 9, -0.3, 0, 0 }, Waist = { 2, 8, 5 }, Neck = { 0, 40, 5 }, R = { "B", 0.55, -0.8, 0.8 }, L = { "B", -0.55, -0.8, 0.8 } },
			{ T = 0.29, Ease = "Linear", Neck = { 0, 45, 5 } },
			{ T = 0.43, Ease = "Back", Root = { 5, -16, -9, 0.3, 0, 0 }, Waist = { 2, -8, -5 }, Neck = { 0, -42, -5 } },
			{ T = 0.56, Ease = "Linear", Neck = { 0, -47, -5 } },
			{ T = 0.66, Ease = "InOut", Root = { 8, 0, 0, 0, -0.05, 0.1 }, Waist = { 5, 0, 0 }, Neck = { 2, -24, 0 }, R = { "I", 1.6, 0.4, -0.8 }, L = { "I", -1.6, 0.4, -0.8 } },
			{ T = 0.81, Ease = "InOut", Root = { 15, -4, 0, 0, -0.15, 0.3 }, Waist = { 8, 0, 0 }, R = { "I", 1.65, 0.62, 0 }, L = { "I", -1.65, 0.62, 0 } },
			{ T = 0.9, Ease = "Slam", R = { "I", 1, 0.5, 0 }, L = { "I", -1, 0.5, 0 }, Neck = { 4, -28, 0 }, Mark = { 0, -3.2, -2.3, 0 } },
		},
		Beats = { { 0.62, "Tune", 0.42, { -1.6, 2.4, -5.8 } }, { 0.9, "Click", 0.7, { 0, 1.5, -0.6 } } },
	},
	Grab = { -- joga por cima do ombro, o item cai na cabeça dele, e ele cumprimenta como se fosse um chapéu (com a mão do lado de lá da câmera)
		Length = 1.55,
		Keys = {
			{ T = 0.14, Ease = "In", Item = { "B", 0, -1, 1.7 }, Fit = 0.7, Mark = { 0, -3.2, -2.6, 0 }, Root = { -8, 0, 0, 0, -0.5, 0 }, Waist = { -6, 0, 0 }, Neck = { 10, 0, 0 }, R = { "I", 0.95, 0.35, 0 }, L = { "I", -0.95, 0.35, 0 } },
			{ T = 0.24, Ease = "Linear", Item = { "B", 0, 1.3, 1.5, 0, 40, 0 }, Fit = 1, Root = { 8, 0, 0, 0, 0.15, 0 }, Waist = { 6, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.15, 1.2, 0.9 }, L = { "B", -1.15, 1.2, 0.9 } },
			{ T = 0.34, Ease = "Out", Item = { "B", 0, 3.5, 0.9, 0, 150, 0 } },
			{ T = 0.42, Ease = "Linear", Mark = { 0, -3.2, -3.1, 0 }, Item = { "B", 0, 3.6, 0.4, 0, 260, 0 }, Neck = { 30, 0, 0 }, R = { "B", 1.5, 0.2, 0.3 }, L = { "B", -1.5, 0.2, 0.3 } },
			{ T = 0.52, Ease = "In", Item = { "B", 0, 2.05, 0, 0, 360, 0 }, Root = { 3, 0, 0, 0, 0, 0 }, Waist = { 3, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.6, Ease = "Out", Root = { 3, 0, 0, 0, -0.45, 0 }, R = { "B", 1.7, 0.3, -0.5 }, L = { "B", -1.7, 0.3, -0.5 } },
			{ T = 0.7, Ease = "Hold", Glory = 0 },
			{ T = 0.76, Ease = "Back", Root = { 5, -4, 0, 0, 0.05, 0 }, L = { "B", -1.5, 1.7, 0.35 }, R = { "B", 1.45, -0.5, -0.2 } },
			{ T = 0.88, Ease = "Out", Glory = 0.75 },
			{ T = 1, Ease = "InOut", Root = { 5, -6, 4, 0.1, 0, 0 }, Waist = { 3, 0, 3 }, Neck = { 2, -8, -8 }, Item = { "B", 0.18, 2.03, 0, 0, -8, -13 }, L = { "I", -1, 0.1, 0.3 } },
			{ T = 1.28, Ease = "InOut", Root = { 5, -6, -4, -0.1, 0, 0 }, Waist = { 3, 0, -3 }, Neck = { 4, -8, 9 }, Item = { "B", -0.18, 2.02, 0, 0, -8, 13 } },
			{ T = 1.55, Ease = "InOut", Root = { 5, -6, 0, 0, 0, 0 }, Waist = { 3, 0, 0 }, Neck = { 2, -8, 3 }, Item = { "B", -0.06, 2.04, 0, 0, -8, 4 }, Mark = { 0, -3.2, -3.1, 0 }, Glory = 0.75 },
		},
		Beats = { { 0.52, "Hop", 1 }, { 0.72, "Tune", 0.42, { -4.4, 3, -4 } }, { 0.96, "Tune", 0.42, { -5.2, 1.5, -4.2 } }, { 1.2, "Tune", 0.42, { -4.4, 3.4, -4 } } },
	},
	Leave = { -- abaixa a cabeça, o item escorrega para as costas, e ele volta
		Length = 0.42,
		Keys = {
			{ T = 0.1, Ease = "In", Glory = 0 },
			{ T = 0.12, Ease = "In", Item = { "B", 0, 1.5, 0.9 }, Root = { -14, 0, 0, 0, -0.2, 0 }, Neck = { -16, 0, 0 }, R = { "B", 1.2, 1.4, 0.3 }, L = { "B", -1.2, 1.4, 0.3 } },
			{ T = 0.14, Ease = "Hold", Item = false },
			{ T = 0.32, Ease = "InOut", Arc = 0.4, Mark = "Home", R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.32, "Step", 0.6 } },
	},
	Shots = {
		{ Phase = "Enter", A = { Pos = { 7.4, 0.4, -7.8 }, Look = { 0.2, 0.7, -2.4 }, Fov = 54, Roll = 3 }, B = { Pos = { 6.4, 1, -6.4 }, Look = { 0, 1, -1.6 }, Fov = 51 }, Ease = "Out" },
		{ Phase = "Last", From = 0, To = 0.7, A = { Pos = { 1.5, 1.95, -7.8 }, Look = { 0.1, 1.5, -2 }, Fov = 50 }, B = { Pos = { 1.1, 1.95, -7.1 }, Look = { 0.1, 1.5, -2 }, Fov = 48 }, Ease = "Linear" },
		{ Phase = "Last", From = 0.7, To = 1, A = { Pos = { 5.6, 1.6, -5 }, Look = { 0, 1.35, -1.2 }, Fov = 52 }, B = { Pos = { 5.2, 1.6, -4.7 }, Look = { 0, 1.4, -1.1 }, Fov = 50, Roll = -2 }, Ease = "Out" },
		{ Phase = "Grab", From = 0, To = 0.3, A = { Pos = { 1.5, -1.4, -8 }, Look = { 0, 1.2, -2.3 }, Fov = 54, Roll = 4 }, B = { Pos = { 1.2, -1.2, -8.3 }, Look = { 0, 2, -2.8 }, Fov = 62 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.3, To = 1, A = { Pos = { 2.6, 1.5, -8.4 }, Look = { 0, 2.1, -3 }, Fov = 64 }, B = { Pos = { 1.8, 1.9, -7.7 }, Look = { -0.2, 2.42, -3.1 }, Fov = 61 }, Ease = "Out", Turn = 30 },
		{ Phase = "Leave", A = { Pos = { 4.4, 1.4, -8.4 }, Look = { 0.1, 1.5, -3.3 }, Fov = 65 }, B = { Pos = { 5.2, 1.8, -8.3 }, Look = { 0.4, -0.5, -3.6 }, Fov = 64 } },
	},
}

---------------------------------------------------------------------
-- Raro (2,5 s): o mágico. Cobre o item com o pano roxo, faz os passes, dá duas batidinhas e puxa: o item sumiu! O pano cai em cima dele, que
-- vira um fantasminha, dá meia volta e tira o pano de uma vez, com o item na palma da mão
---------------------------------------------------------------------

Acts.Magic = {
	Style = "Magic",
	Prop = "PanoMagico",
	Carry = 2.2,
	Kick = 1.3,
	Mouth = { 0, 0.4, 0, 0, 1.2 },
	Money = { Confetti = 44, Up = 1.05 },
	Light = { 3.5, 4, -7, 16, 0.9, 255, 240, 226 },
	Grade = { Brightness = -0.1, Contrast = 0.18, Saturation = 0.16, Side = 0.5 }, -- a loja escurece como num palco
	Lights = {
		{ 0, 4.5, 3.2, 13, 1.5, 160, 96, 255 },
		{ 3.6, 4.6, -0.4, 10, 2.2, 255, 232, 196, false, "Grab" }, -- o holofote: o rosto e as mãos
		{ 2.4, 4.2, -6.4, 13, 2.2, 255, 222, 150, "Grab" },
	},
	Sounds = {
		Hop = { { "Throw", 0.6, 0.95 } }, -- o pano no ar
		Hit = { { "Hit_Chinelo", 0.3, 0.7 } }, -- o pano caindo
		Spark = { { "Grab_Comum", 0.3, 1.7 } }, -- o brilhinho dos passes
		Burst = { { "Smoke", 0.8, 1.35 }, { "Throw", 0.8, 1.1 } },
		Click = { { "Grab_Raro", 0.9, 1 }, { "Tchaching", 0.4, 1.3 } },
	},
	Enter = { -- tira o pano do bolso de trás, abre no alto e joga por cima do item
		Length = 0.8,
		Keys = {
			{ T = 0.1, Ease = "Out", Root = { -5, 0, 0, 0, -0.25, 0 }, Waist = { -8, -26, 0 }, Neck = { 12, 20, 0 }, R = { "B", 0.6, -0.9, 0.95 }, L = { "B", -1.5, -0.5, -0.7 } },
			{ T = 0.12, Ease = "Hold", Prop = { "R", 0, -0.6, 0, 0, 0, 0, 0.18 } },
			{ T = 0.34, Ease = "Out", Arc = 0.3, Mark = { 0.2, -3.2, -3.4, 180 }, RF = { "M", 0.6, 0, 0.1 }, LF = { "M", -0.6, 0, -0.1 } },
			{ T = 0.34, Ease = "Out", Root = { 8, 0, 0, 0, 0.1, 0 }, Waist = { 8, 0, 0 }, Neck = { 10, 0, 0 }, R = { "B", 2.1, 1.5, -0.2 }, L = { "B", -1.6, 0.7, -0.6 }, Prop = { "R", 0.1, -1.6, 0, 8, 40, -10, 0.9 } },
			{ T = 0.44, Ease = "InOut", Root = { 10, 0, 0, 0, 0.15, 0.2 }, Waist = { 14, 0, 0 }, R = { "B", 1.7, 1.95, -0.2 }, L = { "B", -1.3, 1.2, -0.9 }, Prop = { "B", 0.9, 1.9, -0.9, 40, 12, -14, 1 } },
			{ T = 0.6, Ease = "In", Arc = 1.5, Prop = { "C", 0, -0.2, 0, 0, 180, 0, 1.12 } },
			{ T = 0.6, Ease = "In", Mark = { 0, -3.2, -2.7, 180 }, Root = { -8, 0, 0, 0, -0.15, -0.1 }, Waist = { -14, 0, 0 }, Neck = { 8, 16, 0 }, R = { "C", -1.8, 1.4, -1.7 }, L = { "C", 1.9, 0.9, -1.8 } },
			{ T = 0.601, Ease = "Hold", Item = { "C", 0, 0.05, 0, 0, 180, 0 }, Fit = 1 }, -- embaixo do pano, um pouco menor, para não aparecer
			{ T = 0.7, Ease = "Out", Prop = { "C", 0, -0.2, 0, 0, 180, 0, 1.2 } },
			{ T = 0.8, Ease = "InOut", Prop = { "C", 0, -0.15, 0, 0, 180, 0, 1.12 }, Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 4, 4, 0 }, Neck = { 4, 14, 0 }, R = { "C", -1.9, 1.6, -1.6 }, L = { "C", 1.9, 0.8, -1.8 } },
		},
		Beats = { { 0.24, "Hop", 1 }, { 0.5, "Hop", 1 }, { 0.6, "Hit", 0.12, { 0, 0, -1.7 } } },
	},
	Work = { -- os passes: uma mão passa por cima, a outra por baixo, e o pano balança
		Length = 0.45,
		Keys = {
			{ T = 0.22, Ease = "InOut", Root = { -1, 0, -6, -0.15, 0.2, 0 }, Waist = { 2, 9, 0 }, Neck = { 6, 2, 8 }, R = { "C", -0.85, 2.5, -1.55 }, L = { "C", 1.5, 0.3, -1.9 }, Prop = { "C", 0, 0.15, 0, 0, 164, -6, 1.12 }, Item = { "C", 0, 0.35, 0, 0, 180, 0 } },
			{ T = 0.45, Ease = "InOut", Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 4, 4, 0 }, Neck = { 4, 14, 0 }, R = { "C", -1.9, 1.6, -1.6 }, L = { "C", 1.9, 0.8, -1.8 }, Prop = { "C", 0, -0.15, 0, 0, 180, 0, 1.12 }, Item = { "C", 0, 0.05, 0, 0, 180, 0 } },
		},
		Beats = { { 0.04, "Spark", 1, { -1.4, 2.6, -1.4 } }, { 0.22, "Spark", 1, { 0, 3.1, -1.1 } } },
	},
	WorkB = { -- e as duas mãos mandam subir: o pano flutua, e ele olha para a câmera
		Length = 0.45,
		Keys = {
			{ T = 0.24, Ease = "InOut", Root = { 8, 0, 4, 0, 0.3, -0.1 }, Waist = { 8, 10, 0 }, Neck = { 4, 50, -8 }, R = { "C", -1.8, 2.2, -1.7 }, L = { "C", 2.3, 0.7, -2 }, Prop = { "C", 0, 0.75, 0, 0, 196, 5, 1.12 }, Item = { "C", 0, 0.95, 0, 0, 180, 0 } },
			{ T = 0.45, Ease = "InOut", Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 4, 4, 0 }, Neck = { 4, 14, 0 }, R = { "C", -1.9, 1.6, -1.6 }, L = { "C", 1.9, 0.8, -1.8 }, Prop = { "C", 0, -0.15, 0, 0, 180, 0, 1.12 }, Item = { "C", 0, 0.05, 0, 0, 180, 0 } },
		},
		Beats = { { 0.06, "Spark", 0.8, { 1.7, 0.2, -1 } }, { 0.22, "Spark", 0.8, { -0.4, 0.7, -1.7 } } },
	},
	Last = { -- duas batidinhas, segura o pano e puxa: o item já não está ali quando o segurar completa
		Length = 0.8,
		Keys = {
			{ T = 0.14, Ease = "InOut", Root = { 6, 0, 0, 0, 0.1, 0.1 }, Waist = { 8, 10, 0 }, Neck = { 4, 30, 6 }, L = { "B", -2, 0.5, -0.5 }, R = { "C", -1.7, 1.4, -1.7 } },
			{ T = 0.24, Ease = "Slam", Root = { -4, 0, 0, 0, -0.1, -0.05 }, Waist = { -4, -6, 0 }, Neck = { 6, 26, 4 }, L = { "C", 1.65, 0.95, -1.3 }, Prop = { "C", 0, -0.35, 0, 0, 180, 0, 1.14 } },
			{ T = 0.33, Ease = "Out", Waist = { 4, 4, 0 }, L = { "B", -1.9, 0.4, -0.9 }, Prop = { "C", 0, -0.1, 0, 0, 180, 0, 1.12 } },
			{ T = 0.41, Ease = "Slam", Root = { -4, 0, 0, 0, -0.1, -0.05 }, Waist = { -4, -6, 0 }, L = { "C", 1.65, 0.95, -1.3 }, Prop = { "C", 0, -0.35, 0, 0, 180, 0, 1.14 } },
			{ T = 0.42, Ease = "Hold", Fit = 2 }, -- sumiu, e ninguém viu
			{ T = 0.56, Ease = "InOut", Root = { -2, 0, 0, 0, -0.35, 0.1 }, Waist = { -8, 0, 0 }, Neck = { 8, 22, 0 }, R = { "P", 1.45, 0.75, 1.15 }, L = { "P", -1.45, 0.75, 1.15 }, Prop = { "C", 0, -0.2, 0, 0, 180, 0, 1.12 } },
			{ T = 0.66, Ease = "Linear", Root = { -2, 0, 0, 0, -0.5, 0.15 }, Waist = { -10, 0, 0 }, Neck = { 6, 26, 0 } },
			{ T = 0.8, Ease = "Slam", Mark = { 0, -3.2, -2.7, 180 }, Root = { 10, 0, 0, 0, 0.25, -0.2 }, Waist = { 14, 0, 0 }, Neck = { 14, 0, 0 }, R = { "P", 1.45, 0.75, 1.15 }, L = { "P", -1.45, 0.75, 1.15 }, Prop = { "C", 0, 1, -1.7, 35, 180, 0, 1.12 } },
		},
		Beats = { { 0.24, "Spark", 0.5, { 1.6, 0.5, -0.5 } }, { 0.41, "Spark", 0.8, { 1.6, 0.5, -0.5 } }, { 0.8, "Burst", 0.9, { 0, 0.8, 0 } } },
	},
	Grab = { -- o pano cai em cima dele: um fantasminha que dá meia volta, e de uma vez, com o item na mão: tcharam!
		Length = 1.4,
		Keys = {
			{ T = 0.08, Ease = "Linear", Prop = { "B", 0, 0.1, -1.1, -28, 0, 0, 1.22 }, R = { "B", 1.5, 1.6, -0.6 }, L = { "B", -1.5, 1.6, -0.6 } },
			{ T = 0.18, Ease = "In", Prop = { "B", 0, -1.05, 0, 0, 0, 0, 1.34 }, R = { "B", 0.75, -1.1, -0.1 }, L = { "B", -0.75, -1.1, -0.1 }, Root = { 0, 0, 0, 0, -0.35, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.26, Ease = "Out", Prop = { "B", 0, -1.2, 0, 0, 0, 0, 1.4 }, Root = { 0, 0, 0, 0, -0.45, 0 } },
			{ T = 0.42, Ease = "InOut", Arc = 0.35, Mark = { 0, -3.2, -3, 90 }, Root = { 0, 0, 9, 0, -0.05, 0 }, Prop = { "B", 0, -1.05, 0, 0, 0, 0, 1.34 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.58, Ease = "InOut", Arc = 0.35, Mark = { 0, -3.2, -3, 0 }, Root = { 0, 0, -9, 0, -0.05, 0 } },
			{ T = 0.6, Ease = "Linear", R = { "B", 0.75, -1.1, -0.1 }, L = { "B", -0.75, -1.1, -0.1 } },
			{ T = 0.68, Ease = "InOut", Root = { -4, 0, 0, 0, -0.5, 0 }, L = { "B", -0.6, 1.7, -0.45 }, R = { "B", 0.9, -0.5, -0.6 }, Prop = { "B", 0, -1.1, 0, 0, 0, 0, 1.4 } },
			{ T = 0.69, Ease = "Hold", Item = { "R", 0, 0.05, 0 }, Fit = 2 },
			{ T = 0.84, Ease = "Back", L = { "B", -2.1, 1.5, -0.3 }, R = { "B", 2.2, 1, -0.2 }, Root = { 6, 0, 4, 0, 0.1, 0 }, Waist = { 8, 0, 4 }, Neck = { 2, -6, -6 }, Fit = 1 },
			{ T = 0.85, Ease = "Hold", Glory = 0 },
			{ T = 0.84, Ease = "Out", Prop = { "L", -0.65, -2.45, 0, 0, 0, -15, 0.85 } },
			{ T = 1.02, Ease = "InOut", Prop = { "L", 0.53, -2.48, 0, 0, 0, 12, 0.85 }, Glory = 1 },
			{ T = 1.12, Ease = "InOut", Root = { -6, 0, 2, 0, -0.35, 0 }, Waist = { -14, 0, 2 }, Neck = { 14, -2, 0 }, LF = { "M", -0.05, 0, 0.75, -30 }, R = { "B", 2.2, 1.15, -0.2 }, L = { "B", -2.1, 0.9, -0.2 } },
			{ T = 1.22, Ease = "InOut", Prop = { "L", -0.35, -2.5, 0, 0, 0, -8, 0.85 } },
			{ T = 1.4, Ease = "InOut", R = { "B", 2.2, 1.1, -0.2 }, Mark = { 0, -3.2, -3, 0 }, Root = { 4, 0, 2, 0, 0, 0 }, Waist = { 4, 0, 2 }, Neck = { 2, -6, -6 }, LF = { "M", -0.5, 0, 0 }, Prop = { "L", 0, -2.55, 0, 0, 0, 0, 0.85 }, Glory = 1 },
		},
		Beats = { { 0.02, "Hop", 1 }, { 0.42, "Step", 0.5 }, { 0.58, "Step", 0.5 }, { 0.72, "Hop", 1.2 }, { 0.84, "Click", 0.8, { 2.1, 1.9, -2.4 } }, { 0.86, "Burst", 1, { 2, 1.4, -3.2 } }, { 0.88, "Spark", 1.2, { 2.4, 3.2, -2.2 } } },
	},
	Leave = { -- o pano volta para o bolso, o item vai para as costas
		Length = 0.42,
		Keys = {
			{ T = 0.1, Ease = "In", Glory = 0 },
			{ T = 0.13, Ease = "In", Item = { "B", 0, 1.4, 0.95 }, R = { "B", 1.1, 1.5, 0.3 }, L = { "B", -0.7, -0.8, 0.8 }, Prop = { "B", -0.5, -1.1, 0.75, 0, 0, 0, 0.15 }, Root = { -8, 0, 0, 0, -0.2, 0 } },
			{ T = 0.15, Ease = "Hold", Item = false, Prop = false },
			{ T = 0.32, Ease = "InOut", Arc = 0.4, Mark = "Home", R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.32, "Step", 0.6 } },
	},
	Shots = {
		{ Phase = "Enter", A = { Pos = { 5.6, 0.5, -0.8 }, Look = { 0, 0.8, -2.9 }, Fov = 60, Roll = -3 }, B = { Pos = { 6, 2.6, 1.4 }, Look = { 0, 1.3, -1.4 }, Fov = 56, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Work", A = { Pos = { 6, 2.6, 1.4 }, Look = { 0, 1.3, -1.4 }, Fov = 56, Roll = -2 }, B = { Pos = { 5, 1.9, 0.9 }, Look = { 0, 1.5, -1.5 }, Fov = 52, Roll = 3 } },
		-- tudo numa tomada só até o puxão, como em mágica de verdade: chega perto na hora de segurar o pano, e abre para mostrar o pedestal vazio
		{ Phase = "Last", From = 0, To = 0.5, A = { Pos = { 5, 1.9, 0.9 }, Look = { 0, 1.5, -1.5 }, Fov = 52, Roll = 3 }, B = { Pos = { 4.7, 1.8, 0.7 }, Look = { 0, 1.5, -1.6 }, Fov = 50, Roll = -1 } },
		{ Phase = "Last", From = 0.5, To = 1, A = { Pos = { 4.7, 1.8, 0.7 }, Look = { 0, 1.5, -1.6 }, Fov = 50, Roll = -1 }, B = { Pos = { 5, 2.4, 0.2 }, Look = { 0, 1.5, -1.8 }, Fov = 55, Roll = -2 } },
		{ Phase = "Grab", From = 0, To = 0.2, A = { Pos = { 5, 2.4, 0.2 }, Look = { 0, 1.5, -1.8 }, Fov = 57, Roll = -2 }, B = { Pos = { 5.9, 2.4, 0.7 }, Look = { 0, 1.3, -1.8 }, Fov = 62 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.2, To = 1, A = { Pos = { 3, 0.1, -8.2 }, Look = { 0, 0.7, -3 }, Fov = 66, Roll = 4 }, B = { Pos = { 0.6, 0.5, -7.6 }, Look = { 0.4, 1.8, -3 }, Fov = 64, Roll = -2 }, Ease = "Out", Turn = 45 },
		{ Phase = "Leave", A = { Pos = { 4.6, 1.2, -8.4 }, Look = { 0.2, 0.2, -3.4 }, Fov = 64 }, B = { Pos = { 5.2, 1.8, -8.3 }, Look = { 0.4, -0.3, -3.6 }, Fov = 66 } },
	},
}

---------------------------------------------------------------------
-- Épico (4 s): o pescador. Pula para longe, lança o anzol no item e briga com ele como se fosse um peixão: puxa, é arrastado, puxa de novo, e o
-- item vem voando por cima, em câmera lenta, até os braços dele. No fim, o pulinho e a foto de pescador: o troféu esticado para perto da câmera
---------------------------------------------------------------------

-- a vara: a mão em { M, x, y, z } e a ponta levantada tantos graus. side = para o lado (é por ali que ela passa por cima da cabeça sem o molinete
-- pular de lado); back = apontada para trás
local function rod(x: number, y: number, z: number, up: number, side: number?, back: boolean?): { any }
	local s, c = math.sin(math.rad(up)), math.cos(math.rad(up))
	local a = math.rad(side or 0)
	local ux, uz = c * math.sin(a), (if back then 1 else -1) * c * math.cos(a)
	-- o lado do molinete e da curva: o -Z do modelo, em pé com a vara
	local n = math.sqrt(ux * ux + uz * uz)
	local mx, my, mz = -ux * s / n, n, -uz * s / n
	return { "M", x + 4 * ux - 1.14 * mx, y + 4 * s - 1.14 * my, z + 4 * uz - 1.14 * mz, -ux, -s, -uz }
end

Acts.Fishing = {
	Style = "Fishing",
	Far = 9, -- ele pesca de longe: o quadro procura o lado do pedestal com este tanto de espaço livre
	Model = "VaraPesca",
	Tip = { 0, 4, -1.14 },
	Carry = 2.5,
	Kick = 1.3,
	Mouth = { 0, 0.6, 0, 180, 1 },
	Money = { Confetti = 30, Up = 0.9 },
	Light = { 4.6, 3.6, -8.6, 16, 1.5, 255, 240, 224 },
	Grade = { Brightness = -0.1, Contrast = 0.2, Saturation = 0.18, Side = 0.55 }, -- mais escuro em volta: a luz fica no item e na cara dele
	Lights = {
		{ 1.5, 4.5, -1.6, 12, 1.1, 255, 226, 170 },
		{ -2.6, 4.6, -9.4, 11, 1, 150, 210, 255 }, -- o contorno dele, por trás
		{ 2.6, 3, -3.4, 10, 1.7, 255, 230, 190 }, -- o rosto dele, do lado do pedestal
		{ 4.5, 2.4, -6.4, 11, 1.4, 255, 220, 150, "Grab" },
	},
	Lines = { -- a linha, e a boia vermelha e branca no anzol
		{ From = { "X", 0, 0, 0 }, To = { "P", 0, 0.1, 0 }, Thick = 0.06, Color = { 236, 250, 255 } },
		{ From = { "P", 0, 0.34, 0 }, To = { "P", 0, 0.12, 0 }, Thick = 0.26, Color = { 255, 255, 255 } },
		{ From = { "P", 0, 0.12, 0 }, To = { "P", 0, -0.12, 0 }, Thick = 0.26, Color = { 236, 54, 60 } },
	},
	Sounds = {
		Hop = { { "Throw", 0.8, 1 } }, -- a vara cortando o ar
		Hit = { { "Hit_Soco", 0.5, 0.8 } },
		Spark = { { "Pistons", 0.3, 1.9 } }, -- a linha esticando
		Drop = { { "Decoder", 0.7, 2 } }, -- o anzol pegou
		Burst = { { "Throw", 1, 0.7 }, { "Slip", 0.7, 1.4 } },
		Click = { { "Grab_Epico", 0.9, 1 }, { "Tchaching", 0.4, 1.2 } },
	},
	Enter = { -- chega com a vara no ombro, pula para trás, arma e lança: o anzol voa e pega no item
		Length = 1.1,
		Keys = {
			{ T = 0, Mark = { 0.4, -3.2, -4.4, 180 }, Tool = rod(0.9, 3.9, 0.5, 50, 12, true), R = { "T", 0, 0.1, 0 }, Line = 1, Prop = { "X", 0, -0.8, 0 } },
			{ T = 0.08, Ease = "Out", Root = { -4, 0, 0, 0, -0.35, 0 }, Waist = { -6, 0, 0 }, Neck = { 6, 24, 0 }, L = { "B", -1.3, 0.2, -0.9 } },
			{ T = 0.36, Ease = "InOut", Tool = rod(0.9, 3.9, 0.5, 50, 12, true), L = { "B", -1.4, 0.3, -0.8 } },
			{ T = 0.36, Ease = "Out", Arc = 0.7, Mark = { 0, -3.2, -7.6, 180 }, RF = { "M", 0.7, 0, -0.6 }, LF = { "M", -0.6, 0, 0.7 } },
			{ T = 0.36, Ease = "Out", Root = { 4, 0, 0, 0, -0.3, 0 }, Waist = { 4, -14, 0 }, Neck = { 0, 14, 0 } },
			{ T = 0.52, Ease = "InOut", Tool = rod(0.45, 4.5, 0.6, 40, 12, true), L = { "T", 0, -0.45, 0 }, Root = { 10, 0, 0, 0, -0.1, 0.25 }, Waist = { 14, -20, 0 }, Neck = { -6, 16, 0 }, Prop = { "X", 0, -0.8, 0 } },
			{ T = 0.62, Ease = "In", Tool = rod(0.2, 4.4, -0.3, 66, 80) },
			{ T = 0.7, Ease = "Out", Tool = rod(0, 3.1, -1.1, 26) },
			{ T = 0.68, Ease = "In", Root = { -14, 0, 0, 0, -0.3, -0.3 }, Waist = { -16, 6, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.66, Ease = "Linear", Prop = { "X", 0, -0.6, 0 } },
			{ T = 0.92, Ease = "Linear", Arc = 1.3, Prop = { "I", 0, 1, 0 } },
			{ T = 0.92, Ease = "InOut", Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 0.97, Ease = "Out", Item = { "C", 0, 0.12, 0, 0, 180, 7 } },
			{ T = 1.1, Ease = "InOut", Item = { "C", 0, 0.35, -0.05, -5, 180, 0 }, Tool = rod(0, 2.95, -0.7, 48), Root = { 14, 0, 0, 0, -0.35, 0.3 }, Waist = { 6, 0, 0 }, Neck = { -8, 0, 0 } },
		},
		Beats = { { 0.36, "Step", 0.9 }, { 0.6, "Hop", 1 }, { 0.92, "Drop", 0.4, { 0, 2.9, 0 } } },
	},
	Work = { -- ele puxa: a vara sobe, o item treme e escapa; puxa mais forte
		Length = 1,
		Keys = {
			{ T = 0.16, Ease = "Out", Root = { 25, 0, 0, 0, -0.55, 0.55 }, Waist = { 8, 0, 0 }, Neck = { -16, 0, 0 }, Tool = rod(0, 2.8, -0.15, 68), Item = { "C", 0, 0.6, -0.25, -16, 180, 4 }, RF = { "M", 0.7, 0, -0.9, 12 } },
			{ T = 0.23, Ease = "Linear", Item = { "C", 0.08, 0.5, -0.25, -18, 174, -5 } },
			{ T = 0.3, Ease = "Linear", Item = { "C", -0.08, 0.65, -0.3, -20, 186, 5 } },
			{ T = 0.42, Ease = "In", Root = { -6, 0, 0, 0, -0.25, -0.3 }, Waist = { -12, 0, 0 }, Neck = { 12, 0, 0 }, Tool = rod(0, 3.1, -1.2, 26), Item = { "C", 0, 0.3, 0.2, 9, 180, 0 }, LF = { "M", -0.6, 0.5, 0.9, -30 } },
			{ T = 0.6, Ease = "Out", Root = { 30, 0, 0, 0, -0.65, 0.7 }, Waist = { 10, 0, 0 }, Neck = { -20, 0, 0 }, Tool = rod(0, 2.7, 0.05, 70), Item = { "C", 0, 0.9, -0.4, -22, 180, -7 }, LF = { "M", -0.6, 0, 0.7 }, RF = { "M", 0.7, 0, -1, 16 } },
			{ T = 0.67, Ease = "Linear", Item = { "C", 0.1, 0.78, -0.4, -20, 172, 8 } },
			{ T = 0.74, Ease = "Linear", Item = { "C", -0.1, 0.95, -0.42, -24, 188, -8 } },
			{ T = 0.81, Ease = "Linear", Item = { "C", 0.06, 0.8, -0.35, -18, 176, 6 } },
			{ T = 1, Ease = "InOut", Root = { 14, 0, 0, 0, -0.35, 0.3 }, Waist = { 6, 0, 0 }, Neck = { -8, 0, 0 }, Tool = rod(0, 2.95, -0.7, 48), Item = { "C", 0, 0.35, -0.05, -5, 180, 0 }, RF = { "M", 0.7, 0, -0.6 }, LF = { "M", -0.6, 0, 0.7 } },
		},
		Beats = { { 0.1, "Spark", 0.01 }, { 0.2, "Sweat", 0.7 }, { 0.42, "Step", 0.8 }, { 0.56, "Spark", 0.01 }, { 0.64, "Sweat", 1 } },
	},
	WorkB = { -- agora o item é que puxa: ele vai arrastado de calcanhar, pede socorro para a câmera, finca o pé e volta
		Length = 1,
		Keys = {
			{ T = 0.12, Ease = "Out", Item = { "C", 0.3, 1.2, 0.5, 14, 202, 14 }, Tool = rod(0, 3, -1.1, 28) },
			{ T = 0.3, Ease = "Out", Mark = { 0, -3.2, -6.1, 180 }, Root = { 24, 0, 0, 0, -0.75, 0.75 }, Waist = { -4, 0, 0 }, Neck = { 4, -20, 0 }, RF = { "M", 0.55, 0, -1, 24 }, LF = { "M", -0.55, 0, -0.8, 24 } },
			{ T = 0.27, Ease = "InOut", Item = { "C", -0.4, 0.7, 0.4, 10, 156, -16 } },
			{ T = 0.42, Ease = "InOut", Item = { "C", 0.35, 1.1, 0.45, 12, 200, 14 }, Neck = { 8, 24, 10 } },
			{ T = 0.54, Ease = "Linear", Neck = { 8, 28, -10 }, Mark = { 0, -3.2, -5.7, 180 } },
			{ T = 0.57, Ease = "InOut", Item = { "C", -0.25, 0.6, 0.3, 6, 166, -10 } },
			{ T = 0.68, Ease = "InOut", Neck = { 0, 0, 0 }, Item = { "C", 0, 0.35, -0.05, -5, 180, 0 }, Root = { 20, 0, 0, 0, -0.5, 0.4 }, Tool = rod(0, 2.9, -0.5, 56), RF = { "M", 0.7, 0, -0.9, 14 }, LF = { "M", -0.6, 0.3, 0.3 } },
			{ T = 0.9, Ease = "InOut", Arc = 0.25, Mark = { 0, -3.2, -7.6, 180 }, RF = { "M", 0.7, 0, -0.6 }, LF = { "M", -0.6, 0, 0.7 } },
			{ T = 1, Ease = "InOut", Root = { 14, 0, 0, 0, -0.35, 0.3 }, Waist = { 6, 0, 0 }, Neck = { -8, 0, 0 }, Tool = rod(0, 2.95, -0.7, 48), Item = { "C", 0, 0.35, -0.05, -5, 180, 0 } },
		},
		Beats = { { 0.04, "Spark", 0.01 }, { 0.08, "Bang", 1 }, { 0.12, "Step", 1 }, { 0.26, "Sweat", 1.2 }, { 0.3, "Step", 1 }, { 0.48, "Step", 0.8 }, { 0.9, "Step", 0.9 } },
	},
	Last = { -- dobra o corpo, puxa com tudo, o item quase sai... e sai voando no instante em que o segurar completa
		Length = 0.9,
		Keys = {
			{ T = 0.2, Ease = "InOut", Root = { -10, 0, 0, 0, -0.55, -0.1 }, Waist = { -18, 0, 0 }, Neck = { 16, 0, 0 }, Tool = rod(0, 3, -1.2, 24), Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 26, 0, 0, 0, -0.6, 0.55 }, Waist = { 8, 0, 0 }, Neck = { -14, 0, 0 }, Tool = rod(0, 2.8, -0.1, 66), Item = { "C", 0, 0.8, -0.3, -18, 180, 5 }, RF = { "M", 0.7, 0, -1, 16 } },
			{ T = 0.46, Ease = "Linear", Item = { "C", 0.1, 0.9, -0.33, -20, 173, -7 } },
			{ T = 0.52, Ease = "Linear", Item = { "C", -0.1, 0.95, -0.35, -22, 187, 8 }, Neck = { -14, 6, 4 } },
			{ T = 0.58, Ease = "Linear", Item = { "C", 0.12, 1.05, -0.38, -23, 171, -9 } },
			{ T = 0.64, Ease = "Linear", Item = { "C", -0.12, 1.1, -0.4, -25, 189, 10 }, Neck = { -14, -6, -4 } },
			{ T = 0.7, Ease = "Linear", Item = { "C", 0.12, 1.2, -0.42, -26, 171, -10 }, Root = { 28, 0, 0, 0, -0.7, 0.65 } },
			{ T = 0.76, Ease = "Linear", Item = { "C", -0.1, 1.25, -0.45, -28, 188, 9 } },
			{ T = 0.9, Ease = "In", Mark = { 0, -3.2, -7.6, 180 }, Root = { 36, 0, 0, 0, -0.75, 0.9 }, Waist = { 14, 0, 0 }, Neck = { -20, 0, 0 }, Tool = rod(0, 3.1, 0.35, 72), Item = { "C", 0, 2.3, -1.3, -70, 180, 0 } },
		},
		Beats = { { 0.3, "Spark", 0.01 }, { 0.42, "Sweat", 1 }, { 0.5, "Spark", 0.01 }, { 0.68, "Spark", 0.01 }, { 0.9, "Burst", 0.7, { 0, 0.8, -0.3 } } },
	},
	Grab = { -- câmera lenta: o peixão passa por cima, girando, e ele de boca aberta; larga a vara, agarra no ar, vira, dá um pulinho e posa para a foto
		Length = 2.3,
		Keys = {
			{ T = 0.12, Ease = "Hold", R = { "B", 1.1, 0.7, -1.2 }, L = { "B", -1.1, 0.7, -1.2 } },
			{ T = 0.14, Ease = "Linear", Tool = { "C", -1.4, 1.4, -4.4, 0.1, -0.5, -0.86 } },
			{ T = 0.18, Ease = "Out", Item = { "C", 0, 4.1, -3.7, -140, 180, 0 }, Root = { 6, 0, 0, 0, -0.2, 0.2 }, Waist = { 4, 0, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.28, Ease = "Hold", Line = 0 },
			{ T = 0.36, Ease = "In", Tool = { "C", -2.7, -2.75, -4.6, 0.1, 0.02, -1 } },
			-- devagar...
			{ T = 0.66, Ease = "Linear", Item = { "C", 0, 4.4, -5.4, -262, 180, 0 }, Neck = { 20, 0, 8 }, Root = { 4, 0, 0, 0, -0.1, 0.1 }, R = { "B", 1.75, 1.0, -0.9 }, L = { "B", -1.75, 1.0, -0.9 } },
			{ T = 0.86, Ease = "In", Item = { "B", 0, -1.3, -1.55, -360, 0, 0 }, Fit = 1, Mark = { 0, -3.2, -7.9, 180 }, Root = { 2, 0, 0, 0, -0.1, 0 }, Waist = { 4, 0, 0 }, Neck = { 10, 0, 0 }, R = { "I", 0.98, 0.4, 0 }, L = { "I", -0.98, 0.4, 0 } },
			{ T = 0.97, Ease = "Out", Mark = { 0, -3.2, -8.2, 180 }, Root = { 10, 0, 0, 0, -0.7, 0.2 }, Waist = { -8, 0, 0 }, Neck = { -2, 0, 0 }, Item = { "B", 0, -1.75, -1.4, -360, 0, 0 } },
			{ T = 1.12, Ease = "InOut", Neck = { 12, 14, 8 } },
			{ T = 1.34, Ease = "InOut", Arc = 0.3, Mark = { 0, -3.2, -7.9, 270 }, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 1.34, Ease = "InOut", Root = { 6, 0, 0, 0, -0.5, 0 }, Waist = { 4, 0, 0 }, Neck = { 0, 0, 0 }, Item = { "B", -0.6, -1.6, -1.4, -360, 0, 0 } },
			-- o pulinho
			{ T = 1.4, Ease = "Hold", Glory = 0 },
			{ T = 1.52, Ease = "Out", Mark = { 0, -2.4, -7.9, 270 }, Root = { -2, 0, -4, 0, 0, 0 }, Item = { "B", -1.2, -0.9, -1.65, -360, 0, 0 }, RF = { "M", 0.65, 0.25, 0.3, -20 }, LF = { "M", -0.65, 0.5, 0.4, -40 }, R = { "I", 0.9, 0.2, 0.3 }, L = { "I", -0.6, 0.16, 0.6 }, Glory = 0.8 },
			{ T = 1.66, Ease = "In", Mark = { 0, -3.2, -7.9, 270 }, Root = { 2, 0, 0, 0.1, -0.5, 0 }, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 1.78, Ease = "Back", Root = { -4, 0, -5, 0.1, -0.2, 0 }, Waist = { -4, 14, -5 }, Neck = { 6, -14, -6 }, Item = { "B", -1.1, -0.5, -1.75, -360, 0, 0 }, R = { "I", 0.9, 0.2, 0.3 }, L = { "I", -0.6, 0.16, 0.6 } },
			{ T = 2.02, Ease = "InOut", Neck = { 2, -12, 10 }, Root = { -2, 0, -2, 0.1, -0.1, 0 }, Item = { "B", -1.1, -0.35, -1.75, -360, 8, 5 } },
			{ T = 2.3, Ease = "InOut", Mark = { 0, -3.2, -7.9, 270 }, Neck = { 6, -12, -10 }, Root = { -4, 0, -5, 0.1, -0.2, 0 }, Item = { "B", -1.1, -0.5, -1.75, -360, -8, -5 }, Glory = 0.8 },
		},
		Beats = { { 0.86, "Hit", 0.4, { 0, -2.6, -7 } }, { 0.97, "Step", 1 }, { 1.0, "Sweat", 0.6 }, { 1.34, "Step", 0.7 }, { 1.52, "Burst", 0.8, { 2.2, 1.2, -8.6 } }, { 1.54, "Click", 0.8, { 0.4, 0.2, -9.7 } }, { 1.66, "Step", 0.8 } },
	},
	Leave = { -- o troféu nas costas; a volta é num corte, porque a pessoa pode estar do outro lado do pedestal
		Length = 0.45,
		Keys = {
			{ T = 0.1, Ease = "In", Glory = 0 },
			{ T = 0.15, Ease = "InOut", Item = { "B", 0, 1.5, 0.7, -360, 0, 0 }, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 }, Root = { 4, 0, 0, 0, -0.2, 0 }, Waist = { 0, 0, 0 } },
			{ T = 0.17, Ease = "Hold", Item = false, Prop = false, Tool = false },
			{ T = 0.19, Ease = "Hold", Mark = "Home", Root = { -8, 0, 0, 0, -0.6, 0 }, Waist = { -8, 0, 0 }, Neck = { 10, 0, 0 }, R = { "B", 1.5, 0, -0.6 }, L = { "B", -1.5, 0, -0.6 }, RF = { "M", 0.7, 0, -0.2 }, LF = { "M", -0.7, 0, 0.2 } },
			{ T = 0.45, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
		},
		Beats = { { 0.19, "Step", 0.8 } },
	},
	Shots = {
		-- de lado: o lançamento inteiro
		{ Phase = "Enter", A = { Pos = { 8.4, 0.6, -6.6 }, Look = { 0, 0.6, -5.2 }, Fov = 56, Roll = -3 }, B = { Pos = { 7.8, 1.4, -3.9 }, Look = { 0, 1, -4 }, Fov = 56 }, Ease = "InOut" },
		-- de trás do pedestal: o item na frente, tremendo, e ele lá no fundo puxando
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { 4.6, 2.6, 4.4 }, Look = { -0.5, 1.1, -3.6 }, Fov = 52, Roll = -3 }, B = { Pos = { 4.1, 2.2, 3.8 }, Look = { -0.4, 1.2, -3.9 }, Fov = 49, Roll = 2 } },
		-- de perto: a cara dele vindo arrastada para cima da câmera
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { 1.9, 1.3, -2.1 }, Look = { 0, 1.35, -6.8 }, Fov = 52, Roll = 4 }, B = { Pos = { 1.7, 0.9, -1.7 }, Look = { 0, 1.2, -6.6 }, Fov = 47, Roll = -4 } },
		-- de lado e baixo: os dois, a linha esticada no meio
		{ Phase = "Last", A = { Pos = { 8, 0.2, -5 }, Look = { 0, 0.7, -4.7 }, Fov = 57, Roll = 2 }, B = { Pos = { 7.2, -0.6, -5.3 }, Look = { 0, 1.1, -5.2 }, Fov = 62, Roll = -5 }, Ease = "In" },
		-- de baixo, em câmera lenta: o item passando por cima e a cara dele
		{ Phase = "Grab", From = 0, To = 0.33, A = { Pos = { 3.2, 0.1, -1.5 }, Look = { 0, 2.7, -6.2 }, Fov = 66, Roll = -5 }, B = { Pos = { 2.8, 0, -1.9 }, Look = { 0, 2.8, -6.6 }, Fov = 63, Roll = 3 }, Ease = "Linear" },
		{ Phase = "Grab", From = 0.33, To = 0.53, A = { Pos = { 2.8, 0.2, -2.6 }, Look = { 0, 0.6, -7.4 }, Fov = 52, Roll = 3 }, B = { Pos = { 3.4, 0.5, -3 }, Look = { 0, 0.4, -7.6 }, Fov = 48 }, Ease = "Out" },
		-- a foto do pescador
		{ Phase = "Grab", From = 0.53, To = 1, A = { Pos = { 6.8, -0.8, -8.4 }, Look = { 0, 1.1, -8.2 }, Fov = 60, Roll = -4 }, B = { Pos = { 6, 0.4, -7.1 }, Look = { 0, 0.8, -8.7 }, Fov = 54 }, Ease = "Out" },
		{ Phase = "Leave", From = 0, To = 0.4222, A = { Pos = { 6, 0.4, -7.1 }, Look = { 0, 0.8, -8.7 }, Fov = 54 }, B = { Pos = { 6.2, 0.7, -6.9 }, Look = { 0, 1, -8.6 }, Fov = 57 } },
		{ Phase = "Leave", From = 0.4222, To = 1, A = { Pos = { 6.4, 2, -11.4 }, Look = { 0.2, -0.6, -4 }, Fov = 54 }, B = { Pos = { 6.8, 2.6, -12 }, Look = { 0.2, -0.6, -3.6 }, Fov = 56 }, Ease = "Out" },
	},
}

return Acts
