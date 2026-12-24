--[[
	RobItemsBig: o roubo dos itens das lojas grandes (o item na caixa de vidro), um jeito por raridade: Smash (Comum), Cut (Raro), Swap (Épico) e
	Rope (Lendário). O formato e o quadro estão no Shared/RobItems e no Shared/RobActs. Puro.
]]

local Acts: { [string]: any } = {}

---------------------------------------------------------------------
-- Comum (1,5 s): o soco. Rápido e bobo, tudo na mesma câmera: ele brota atrás do item e amassa a cara no vidro, bate "toc toc" com educação e o
-- vidro TRINCA; ele olha a trinca, olha para nós com cara de culpado, arma o braço lá atrás e POU: o vidro estoura em câmera lenta em cima da
-- câmera. Agarra o item no meio dos cacos e sai sacudindo a mão que ficou doendo
---------------------------------------------------------------------

Acts.Smash = {
	Style = "Smash",
	Carry = 2.5,
	Eye = 1.85,
	Case = { 1.9, 5.2 },
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 5 },
	Break = { -0.85, 3.7, 1, 0.13, 0.5, 0.12 },
	Mouth = { -0.6, 3.5, -1.9, 180, 1.1 }, -- o farelo de vidro cai para dentro
	Kick = 2,
	Lights = {
		{ -1, 7.8, 4, 16, 3.4, 255, 236, 206, false, false }, -- por cima da câmera: o rosto (longe do vidro, senão ele acende e tapa tudo)
		{ 1.5, 2.6, 2.6, 6.5, 1.4, 255, 232, 196, false, false }, -- do lado da câmera: o item
	},
	Money = { Glass = 26 },
	VFX = { Hit = "Vidro_Trinca", Burst = "Vidro_Estouro" },
	Sounds = {
		Burst = { { "Glass_Break", 1, 1 }, { "Hit_Soco", 0.9, 0.7 }, { "Throw", 0.6, 0.5 } },
		Hit = { { "Glass_Crack", 1, 1 }, { "Hit_Soco", 0.8, 0.95 } },
		Click = { { "Tchaching", 0.5, 1.2 } },
	},
	Enter = { -- brota atrás do item, sobe demais, desce e amassa a cara no vidro, com as duas mãos espalmadas
		Length = 0.5,
		Keys = {
			{ T = 0, Fit = 1, Item = { "C", 0, 0, 0, 0, 180, 0 } },
			{ T = 0.16, Ease = "Out", Item = { "S", 0, 0, 0, 0, 180, 0 } },
			{ T = 0.05, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.75, 0 }, Waist = { -20, 0, 0 }, Neck = { 18, 0, 0 }, R = { "B", 1.4, -0.8, 0.7 }, L = { "B", -1.4, -0.8, 0.7 } },
			{ T = 0.31, Ease = "Out", Arc = 0.4, Mark = { 0, 0, -3.1, 180 }, Root = { 4, 0, 0, 0, -0.25, 0.1 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, L = { "C", 1.25, 4.4, -2.3 }, R = { "C", -1.25, 4.4, -2.3 },
				RF = { "M", 0.72, 0, -0.72 }, LF = { "M", -0.72, 0, -0.72 } },
			{ T = 0.41, Ease = "In", Root = { -12, 0, 0, 0, -0.55, -0.2 }, Waist = { -8, 0, 0 }, Neck = { 14, 0, 12 }, L = { "C", 1.25, 3.7, -2.02 }, R = { "C", -1.25, 3.7, -2.02 } },
			{ T = 0.5, Ease = "InOut", Root = { -12, 0, 0, 0, -0.75, -0.2 }, Waist = { -8, 0, 0 }, Neck = { 14, 0, 18 }, L = { "C", 1.25, 3.5, -2.02 }, R = { "C", -1.25, 3.5, -2.02 }, Item = { "S", 0, 0, 0, 0, 180, 0 } },
		},
		Beats = { { 0.05, "Hop", 0.8 }, { 0.31, "Step", 0.9 } },
	},
	Last = {
		Length = 1,
		Keys = {
			-- toc toc
			{ T = 0.1, Ease = "Out", Root = { -6, -4, 0, 0, -0.7, 0.05 }, Waist = { -4, -8, 0 }, Neck = { 8, 8, 4 }, R = { "C", -0.95, 3.7, -2.75 } },
			{ T = 0.16, Ease = "Slam", R = { "C", -0.85, 3.7, -2.05 } },
			{ T = 0.21, Ease = "Out", R = { "C", -0.95, 3.75, -2.6 } },
			{ T = 0.26, Ease = "Slam", R = { "C", -0.85, 3.7, -2.02 } },
			{ T = 0.265, Ease = "Hold", Web = 0.02 },
			{ T = 0.3, Ease = "Out", Web = 0.2 },
			-- ops... olha a trinca, olha para nós
			{ T = 0.35, Ease = "Out", Root = { -2, -4, 0, 0, -0.62, 0.15 }, Waist = { 0, -6, 0 }, Neck = { 0, -26, 0 }, R = { "B", 1.45, 0.7, -0.8 }, L = { "C", 1.5, 3.4, -2.05 } },
			{ T = 0.42, Ease = "Hold", Web = 0.2 },
			{ T = 0.45, Ease = "Out", Web = 0.31, Neck = { 0, -26, 0 } },
			{ T = 0.54, Ease = "InOut", Neck = { 4, 12, 16 }, Root = { -2, -4, 0, 0, -0.68, 0.15 }, Waist = { 0, -6, 0 }, R = { "B", 1.45, 0.75, -0.8 } },
			-- já que trincou: arma o braço
			{ T = 0.6, Ease = "Hold", Web = 0.31, Neck = { 4, 12, 16 }, R = { "B", 1.45, 0.75, -0.8 } },
			{ T = 0.64, Ease = "Out", Web = 0.4 },
			{ T = 0.8, Ease = "InOut", Root = { 7, -22, 0, 0, -0.7, 0.35 }, Waist = { 5, -40, 0 }, Neck = { 0, 58, 0 }, R = { "C", -1.5, 4.5, -3.75 } },
			{ T = 0.88, Ease = "Linear", Root = { 4, -24, 1, 0, -0.74, 0.36 }, Waist = { 2, -38, 3 }, Neck = { 0, 64, 0 }, R = { "C", -1.55, 4.6, -3.8 }, Web = 0.46 },
			{ T = 1, Ease = "Slam", Root = { -10, 14, 0, 0, -0.75, -0.1 }, Waist = { -8, 32, 0 }, Neck = { 4, -44, 0 }, R = { "C", -0.85, 3.7, -1.95 }, L = { "C", 1.5, 3.4, -2.05 }, Mark = { 0, 0, -3.1, 180 },
				RF = { "M", 0.72, 0, -0.72 }, LF = { "M", -0.72, 0, -0.72 }, Web = 0.5 },
		},
		Beats = { { 0.16, "Step", 0.5 }, { 0.26, "Hit", 0.6, { -0.85, 3.7, -1.9 } }, { 0.46, "Sweat", 0.6 }, { 1, "Burst", 1.2, { -0.85, 3.7, -1.9 } } },
	},
	Grab = {
		Length = 1.3,
		Keys = {
			-- o punho atravessa e continua, devagar, no meio dos cacos
			{ T = 0.06, Ease = "Out", Root = { -8, 20, 0, 0, -0.7, -0.2 }, Waist = { -6, 38, 0 }, Neck = { 10, -54, 0 }, R = { "C", -0.9, 3.6, -1.1 } },
			{ T = 0.4, Ease = "Linear", Root = { -10, 21, 2, 0, -0.72, -0.26 }, Waist = { -8, 38, 0 }, Neck = { 12, -56, -6 }, R = { "C", -0.92, 3.5, -0.95 }, L = { "C", 1.5, 3.4, -2.05 } },
			-- agarra com as duas e puxa para o peito
			{ T = 0.54, Ease = "InOut", Root = { -30, 0, 0, 0, -0.95, -0.4 }, Waist = { -22, 0, 0 }, Neck = { 46, 0, 6 }, R = { "I", 0.9, 0.7, 0.4 }, L = { "I", -0.9, 0.7, 0.4 } },
			{ T = 0.57, Ease = "Hold", Item = { "S", 0, 0, 0, 0, 180, 0 }, Mark = { 0, 0, -3.1, 180 } },
			{ T = 0.72, Ease = "Back", Mark = { 0, 0, -3.2, 180 }, Root = { 5, 0, 0, 0, -0.35, 0.2 }, Waist = { 4, 0, 0 }, Neck = { 0, 0, 0 }, Item = { "B", -0.25, -1.75, -1.35 }, R = { "I", 0.95, 0.45, 0 }, L = { "I", -0.95, 0.35, 0 } },
			-- ai ai ai: sacode a mão que bateu, dando pulinhos
			{ T = 0.8, Ease = "Out", Root = { 8, -4, 5, 0, -0.1, 0.2 }, Neck = { 4, -16, -10 }, R = { "B", 2.0, 1.7, -0.3 }, RF = { "M", 0.8, 0.7, -0.5, -20 } },
			{ T = 0.87, Ease = "InOut", R = { "B", 1.55, 1.35, -0.7 }, Root = { 8, -4, 5, 0, -0.45, 0.2 } },
			{ T = 0.94, Ease = "InOut", R = { "B", 2.1, 1.75, -0.2 }, Neck = { 10, -20, 10 }, Root = { 8, -4, 5, 0, -0.05, 0.2 }, RF = { "M", 0.8, 0.8, -0.5, -20 } },
			{ T = 1.01, Ease = "InOut", R = { "B", 1.55, 1.35, -0.7 }, Root = { 8, -4, 5, 0, -0.45, 0.2 } },
			{ T = 1.08, Ease = "InOut", R = { "B", 2.1, 1.75, -0.2 }, Neck = { 4, -16, -10 }, Root = { 8, -4, 5, 0, -0.1, 0.2 } },
			{ T = 1.15, Ease = "InOut", R = { "B", 1.55, 1.3, -0.7 }, RF = { "M", 0.72, 0, -0.72 }, Root = { 2, 0, 0, 0, -0.4, 0.2 } },
			-- sopra os dedos
			{ T = 1.3, Ease = "Out", R = { "B", 0.55, 1.05, -1.1 }, Neck = { -6, -10, -4 }, Mark = { 0, 0, -3.2, 180 }, Item = { "B", -0.25, -1.75, -1.35 }, L = { "I", -0.95, 0.35, 0 }, Waist = { 4, 0, 0 } },
		},
		Beats = { { 0.57, "Click", 0.8, { 0, 2, -0.5 } }, { 0.76, "Sweat", 1 }, { 0.87, "Step", 0.4 }, { 0.98, "Sweat", 0.8 }, { 1.01, "Step", 0.4 } },
	},
	Leave = { -- joga nas costas e pula de volta
		Length = 0.4,
		Keys = {
			{ T = 0.12, Ease = "In", Item = { "B", 0, 1.6, 0.9 }, Fit = 1.5, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 } },
			{ T = 0.14, Ease = "Hold", Item = false },
			{ T = 0.32, Ease = "InOut", Arc = 0.4, Mark = "Home", R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.32, "Step", 0.6 } },
	},
	Shots = {
		-- uma câmera só, de dentro da loja, baixa: o item na frente e a cara dele logo em cima. Ela só chega perto, leva o tranco e volta
		{ Phase = "Enter", A = { Pos = { 1.3, 2.7, 4.7 }, Look = { 0, 2.6, -2.2 }, Fov = 58, Roll = -4 }, B = { Pos = { 1.0, 2.8, 4.0 }, Look = { 0, 2.95, -2.4 }, Fov = 57, Roll = -1 }, Ease = "Out", Turn = 15 },
		{ Phase = "Last", A = { Pos = { 1.0, 2.8, 4.0 }, Look = { 0, 2.95, -2.4 }, Fov = 57, Roll = -1 }, B = { Pos = { 0.6, 2.9, 3.4 }, Look = { -0.1, 3.05, -2.4 }, Fov = 54, Roll = 3 }, Ease = "InOut", Turn = 15 },
		{ Phase = "Grab", From = 0, To = 0.34, A = { Pos = { 0.6, 2.9, 3.4 }, Look = { -0.1, 3.05, -2.4 }, Fov = 60, Roll = 4 }, B = { Pos = { 0.8, 2.9, 4.0 }, Look = { -0.1, 2.9, -2.2 }, Fov = 62, Roll = -4 }, Ease = "Out", Turn = 15 },
		{ Phase = "Grab", From = 0.34, To = 1, A = { Pos = { 0.8, 2.9, 4.0 }, Look = { -0.1, 2.9, -2.2 }, Fov = 62, Roll = -4 }, B = { Pos = { 0.3, 3.3, 3.3 }, Look = { -0.2, 3.5, -3 }, Fov = 53, Roll = 1 }, Ease = "InOut", Turn = 15 },
		{ Phase = "Leave", A = { Pos = { 0.3, 3.3, 3.3 }, Look = { -0.2, 3.5, -3 }, Fov = 53, Roll = 1 }, B = { Pos = { 1.0, 3.3, 4.4 }, Look = { 0, 2.4, -2.8 }, Fov = 58, Roll = -2 }, Turn = 15 },
	},
}

---------------------------------------------------------------------
-- Raro (2,5 s): o vidraceiro. Olha para os lados, sobe na beirada, gruda a ventosa e corta uma rodela no vidro com o dedo de maçarico: o círculo
-- se fecha em volta da cara dele. Pé no vidro, suando, puxa... POP! Cai para trás com a rodela na mão, some... e a cara volta pelo buraco, bem na
-- nossa frente. Tira o item e serve para a câmera: a rodela de vidro virou bandeja
---------------------------------------------------------------------

Acts.Cut = {
	Style = "Cut",
	Carry = 2.3,
	Eye = 1.95,
	Case = { 1.9, 5.2 },
	Prop = "Ventosa",
	Cut = { 0, 3.72, -1.94, 1.18 }, -- na altura do rosto
	DiscAt = 0.98, -- a ventosa fica embaixo, longe do rosto
	CutGlass = true,
	CutColor = { 120, 236, 255 },
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 5 },
	Mouth = { 0, 3.6, -2, 180, 1 },
	Kick = 1.8,
	Lights = {
		{ -1, 7.8, 4, 16, 3, 255, 238, 210, false, "Leave" }, -- por cima da câmera: o rosto
		{ 1.5, 2.6, 2.6, 6.5, 1.3, 255, 232, 196, false, "Leave" }, -- o item
		{ 1.6, 1.8, -13, 14, 2.1, 255, 240, 214, "Grab", false }, -- de frente: a bandeja
	},
	Money = { Glass = 22 },
	Sounds = {
		Hit = { { "Hit_Chinelo", 1, 0.7 }, { "Slip", 0.3, 1.8 } },
		Spark = { { "Glass_Cut", 0.7, 1 } },
		Burst = { { "Glass_Pop", 1, 1 }, { "Hit_Chinelo", 0.8, 1.5 } },
		Click = { { "Grab_Raro", 0.8, 1 } },
	},
	Enter = { -- espia, pula na beirada do pedestal, segura na coluna e PLAFT: a ventosa no vidro
		Length = 0.82,
		Keys = {
			{ T = 0, Prop = { "R", 0, 0, -0.8, 90, 180, 0, 0.74 } },
			{ T = 0.14, Ease = "Out", Mark = "Home", Root = { -8, 0, 0, 0, -0.9, 0 }, Waist = { -18, -18, 0 }, Neck = { 12, -56, 0 }, R = { "B", 1.3, 0, -1.1 }, L = { "B", -1.2, -0.6, -0.9 } },
			{ T = 0.42, Ease = "Out", Arc = 0.7, Mark = { 0.3, 0, -3.4, 180 }, Root = { -8, 0, 0, 0, -1.0, 0 }, Waist = { -10, -14, 0 }, Neck = { 6, -46, 0 }, R = { "B", 1.45, -0.7, 0.5 }, L = { "C", 1.95, 3.1, -2.15 },
				RF = { "M", 0.75, 0, -1.15 }, LF = { "M", -0.75, 0, -1.15 } },
			{ T = 0.44, Ease = "Hold", Fit = 0.85, Item = { "S", 0, 0, -0.6, 0, 180, 0 } },
			{ T = 0.54, Ease = "Out", Root = { 6, -8, 0, -0.2, -0.7, 0.1 }, Waist = { 8, -40, 0 }, Neck = { 0, 42, 0 }, R = { "B", 1.5, 1.1, 0.8 } },
			{ T = 0.64, Ease = "Slam", Root = { -10, 10, 0, -0.3, -0.9, -0.1 }, Waist = { -10, 22, 0 }, Neck = { 14, -26, 6 }, R = { "C", 0, 2.74, -2.75 }, Prop = { "R", 0, 0, -0.8, 90, 180, 0, 0.74 } },
			{ T = 0.645, Ease = "Hold", Prop = { "C", 0, 2.74, -1.95, -90, 0, 0, 0.74 } },
			{ T = 0.7, Ease = "Out", Root = { -6, 8, 0, -0.3, -0.7, 0 }, Waist = { -6, 18, 0 } },
			{ T = 0.82, Ease = "InOut", Root = { -4, 6, 5, -0.35, -0.25, 0 }, Waist = { -4, 8, 3 }, Neck = { 4, -12, -4 }, R = { "O", 0, 0.05, -0.3 }, L = { "C", 1.5, 3.1, -2.05 } },
		},
		Beats = { { 0.14, "Hop", 1 }, { 0.42, "Step", 0.8 }, { 0.64, "Hit", 0.5, { 0, 2.74, -1.95 } } },
	},
	Work = { -- a volta inteira: o corpo todo vai com a mão, a cara dentro do círculo e a língua de fora
		Length = 0.96,
		Keys = {
			{ T = 0.24, Ease = "InOut", Root = { -8, -8, -4, 0.05, -0.72, -0.17 }, Waist = { -11, -8, -3 }, Neck = { 12, 12, 6 }, R = { "O", 0, 0, -0.3 }, L = { "C", 1.5, 3.0, -2.05 } },
			{ T = 0.45, Ease = "InOut", Root = { -5, 6, 0, 0, -1.02, -0.05 }, Waist = { -14, 8, 0 }, Neck = { 16, -10, 0 }, R = { "O", 0, 0, -0.3 }, L = { "C", 1.4, 2.8, -2.05 } },
			-- embaixo ele troca de mão: com a direita o braço passaria na frente da cara
			{ T = 0.54, Ease = "InOut", L = { "O", 0, 0, -0.3 }, R = { "C", -1.4, 2.8, -2.05 } },
			{ T = 0.72, Ease = "InOut", Root = { -8, 8, 4, 0.12, -0.72, -0.17 }, Waist = { -11, 8, 3 }, Neck = { 12, -12, -6 }, L = { "O", 0, 0, -0.3 }, R = { "C", -1.5, 3.0, -2.05 } },
			{ T = 0.84, Ease = "Linear", Root = { -6, 4, 4, 0.25, -0.35, -0.1 }, Neck = { 8, -8, -8 }, L = { "O", 0, 0, -0.3 }, R = { "C", -1.4, 4.0, -2.3 } },
			{ T = 0.96, Ease = "InOut", Root = { -4, 6, 5, -0.35, -0.25, 0 }, Waist = { -4, 8, 3 }, Neck = { 4, -12, -4 }, R = { "O", 0, 0.05, -0.3 }, L = { "C", 1.5, 3.1, -2.05 } },
		},
		Beats = { { 0.05, "Spark", 0.7 }, { 0.28, "Spark", 0.7 }, { 0.5, "Spark", 0.7 }, { 0.74, "Spark", 0.7 }, { 0.93, "Spark", 1 } },
	},
	Last = { -- as duas mãos na alça e o pé no vidro: a primeira puxada não vai; a segunda, com o corpo todo... POP
		Length = 0.72,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = { 0, 0, -3.55, 180 }, Root = { 0, 0, 0, 0, -0.95, 0 }, Waist = { -4, 0, 0 }, Neck = { 4, 0, 0 }, R = { "P", -0.24, 0.8, 0 }, L = { "P", 0.24, 0.8, 0 }, RF = { "C", -1.1, 0.95, -2.05, 85 }, LF = { "M", -0.75, 0, -1.3 } },
			{ T = 0.24, Ease = "In", Root = { 14, 0, 0, 0, -1.0, 0.15 }, Waist = { 8, 0, 0 }, Neck = { -10, 0, 8 } },
			{ T = 0.34, Ease = "Out", Root = { -6, 0, 0, 0, -1.05, 0.0 }, Waist = { -8, 0, 0 }, Neck = { 16, 0, 0 } },
			{ T = 0.42, Ease = "InOut", Root = { -8, 0, 0, 0, -1.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 14, 0, 10 } },
			{ T = 0.56, Ease = "InOut", Root = { 16, 0, 3, 0, -1.1, 0.15 }, Waist = { 10, 0, 2 }, Neck = { -14, 0, -8 } },
			{ T = 0.6, Ease = "Linear", Root = { 18, 0, -4, 0, -1.1, 0.15 }, Waist = { 10, 0, -3 }, Neck = { -14, 0, 8 } },
			{ T = 0.64, Ease = "Linear", Root = { 19, 0, 4, 0, -1.1, 0.15 }, Waist = { 10, 0, 3 }, Neck = { -14, 0, -8 } },
			{ T = 0.68, Ease = "Linear", Root = { 20, 0, -4, 0, -1.1, 0.15 }, Waist = { 10, 0, -3 }, Neck = { -14, 0, 8 } },
			{ T = 0.685, Ease = "Hold", Prop = { "C", 0, 2.74, -1.95, -90, 0, 0, 0.74 } },
			{ T = 0.72, Ease = "Slam", Root = { 28, 0, 0, 0, -0.95, 0.1 }, Waist = { 10, 0, 0 }, Neck = { -20, 0, 0 }, Prop = { "C", 0, 2.8, -2.6, -84, 0, 0, 0.74 }, R = { "P", -0.24, 0.8, 0 }, L = { "P", 0.24, 0.8, 0 },
				LF = { "M", -0.75, 0, -1.3 }, RF = { "C", -1.1, 0.95, -2.05, 85 } },
		},
		Beats = { { 0.24, "Hit", 0.2, { 0, 2.74, -1.95 } }, { 0.36, "Sweat", 1 }, { 0.58, "Sweat", 1 }, { 0.72, "Burst", 0.8, { 0, 3.72, -1.95 } } },
	},
	Grab = {
		Length = 1.95,
		Keys = {
			-- o tranco: o corpo todo para trás, a rodela na mão, devagar... e some lá embaixo
			{ T = 0.07, Ease = "Out", Root = { 38, 0, 0, 0, -0.75, 0 }, Waist = { 8, 0, 0 }, Neck = { -30, 0, 0 }, Prop = { "C", 0.1, 3.0, -3.5, -72, 0, -10, 0.74 }, R = { "P", -0.24, 0.8, 0 }, L = { "P", 0.24, 0.8, 0 }, RF = { "C", -1.1, 1.5, -2.6, 40 } },
			{ T = 0.27, Ease = "Linear", Root = { 46, 0, 5, 0, -0.75, 0 }, Waist = { 8, 0, 3 }, Neck = { -36, 0, -8 }, Prop = { "C", 0.2, 3.5, -3.9, -56, 0, -22, 0.74 }, RF = { "C", -1.1, 1.9, -2.6, 30 }, LF = { "M", -0.75, 0, -1.3 }, Mark = { 0, 0, -3.55, 180 } },
			{ T = 0.4, Ease = "In", Mark = { 0, -2.4, -4.3, 180 }, Root = { 40, 0, 0, 0, -0.9, 0 }, Prop = { "C", 0.3, 1.2, -5.0, -40, 0, -30, 0.74 }, RF = { "M", 0.8, 0.6, -1.2, 30 }, LF = { "M", -0.8, 0.4, -1.0, 20 } },
			{ T = 0.42, Ease = "Hold", Prop = { "L", 0, 0.8, 0, 180, 0, 0, 0.74 } },
			-- (nada... ) e a cara volta, pelo buraco
			{ T = 0.43, Ease = "Hold", Mark = { 0, -2.4, -4.3, 180 }, Root = { -10, 0, 0, 0, -0.9, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.3, 0.4, -0.9 }, L = { "B", -1.75, 0.2, 0.3 } },
			{ T = 0.7, Ease = "Out", Mark = { 0.15, 0, -3.3, 180 }, Root = { -30, 3, 0, 0, -0.5, -0.2 }, Waist = { -14, 6, 0 }, Neck = { 42, -8, 0 }, R = { "B", 0.9, 0.2, -1.25 }, L = { "B", -1.75, 0.7, 0.5 }, RF = { "M", 0.75, 0, -1.05 }, LF = { "M", -0.75, 0, -1.05 } },
			{ T = 0.8, Ease = "InOut", Neck = { 26, -6, -12 }, R = { "I", 0.3, 0.8, 0.45 } },
			{ T = 0.97, Ease = "InOut", Mark = { 0.15, 0, -3.3, 180 }, Neck = { 46, -6, 12 }, Root = { -32, 3, 0, 0, -0.5, -0.24 }, Waist = { -14, 6, 0 }, L = { "B", -1.75, 0.8, 0.5 } },
			{ T = 0.975, Ease = "InOut", Item = { "S", 0, 0, -0.6, 0, 180, 0 } },
			{ T = 1.14, Ease = "In", Arc = 1, Item = { "C", -0.2, 2.5, -3.0, 0, 180, 0 } },
			{ T = 1.14, Ease = "In", Mark = { 0.1, 0, -3.55, 180 }, Root = { 6, 0, 0, 0, -0.4, 0.1 }, Waist = { 0, 0, 0 }, Neck = { 6, 0, 0 }, Fit = 1, R = { "I", 0.5, 0.75, -0.2 }, L = { "B", -1.8, 0.6, -0.2 } },
			-- (corte) já no ar, virado para a rua, com o item indo para a bandeja
			{ T = 1.15, Ease = "Hold", Mark = { 0, -0.9, -5.0, 0 }, Item = { "P", 0, -1.1, 0.98, 180, 60, 0 }, R = { "B", 1.75, 1.2, -0.4 }, L = { "B", -1.9, 0.2, -0.6 }, RF = { "M", 0.6, 0.9, -0.5, 20 }, LF = { "M", -0.6, 0.6, 0.2, -20 }, Prop = { "L", 0, 0.3, 0.98, 180, 0, 0, 0.74 } },
			{ T = 1.38, Ease = "In", Mark = { 0, -4, -6.2, 0 }, Root = { -4, 0, 0, 0, -0.8, 0 }, Waist = { -12, 0, 0 }, Neck = { 14, 0, 0 }, Item = { "P", 0, -0.05, 0.98, 180, 30, 0 }, L = { "B", -1.9, -0.7, -0.7 }, R = { "B", 1.5, 0.3, -0.4 },
				RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 }, Prop = { "L", 0, 0.3, 0.98, 180, 0, 0, 0.74 } },
			-- o item quica na bandeja e ele apara
			{ T = 1.47, Ease = "Out", Item = { "P", 0, -0.7, 0.98, 180, 10, 6 }, Root = { 0, 0, 2, 0, -0.35, 0 }, Waist = { -4, 8, 0 }, Neck = { 8, 14, 0 }, L = { "B", -1.95, -0.6, -0.75 } },
			{ T = 1.56, Ease = "In", Item = { "P", 0, -0.05, 0.98, 180, 0, 0 }, Root = { 0, 0, 0, 0, -0.1, 0 }, L = { "B", -1.95, -0.35, -0.7 } },
			{ T = 1.57, Ease = "Hold", Glory = 0 },
			{ T = 1.61, Ease = "Out", L = { "B", -1.95, -0.65, -0.7 }, Root = { 0, 0, 3, 0, -0.25, 0 } },
			-- "está servido"
			{ T = 1.74, Ease = "Back", L = { "B", -1.95, -0.3, -0.7 }, Root = { 2, -8, -4, 0.1, 0, 0 }, Waist = { 4, -8, -2 }, Neck = { 0, 14, 8 }, R = { "B", 0.7, -0.75, -0.95 }, Glory = 1 },
			{ T = 1.95, Ease = "InOut", L = { "B", -1.95, -0.25, -0.7 }, Root = { -5, -8, -4, 0.1, -0.05, 0 }, Waist = { -10, -8, -2 }, Neck = { 8, 14, 12 }, Mark = { 0, -4, -6.2, 0 }, R = { "B", 0.35, -0.65, -0.95 }, RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 }, Glory = 1 },
		},
		Beats = { { 0.38, "Step", 0.8 }, { 0.84, "Click", 0.8, { 0, 2.2, -0.8 } }, { 1.38, "Step", 1 }, { 1.56, "Hit", 0.12, { -1.9, 0.2, -6.9 } } },
	},
	Leave = {
		Length = 0.36,
		Keys = {
			{ T = 0.005, Ease = "Hold", Prop = false, Glory = 0, Item = { "B", 0, 2.1, -0.5 }, R = { "B", 1.0, 2.1, -0.4 }, L = { "B", -1.0, 2.1, -0.4 }, Waist = { 0, 0, 0 }, Root = { 0, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.12, Ease = "In", Item = { "B", 0, 1.6, 0.9 }, Fit = 1.5, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 } },
			{ T = 0.14, Ease = "Hold", Item = false },
			{ T = 0.29, Ease = "InOut", Arc = 0.4, Mark = "Home", R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.36, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.29, "Step", 0.6 } },
	},
	Shots = {
		-- do lado, quase de frente: ele espia com a ventosa na mão e pula na beirada
		{ Phase = "Enter", From = 0, To = 0.54, A = { Pos = { -5.6, -1.9, -4.4 }, Look = { 0.4, -1.6, -4.4 }, Fov = 58, Roll = -5 }, B = { Pos = { -5.8, 2.3, -2.5 }, Look = { 0.1, 3.0, -3.4 }, Fov = 60, Roll = -2 }, Ease = "Out" },
		-- de dentro da vitrine: a ventosa bate no vidro e a volta se fecha em torno da cara dele
		{ Phase = "Enter", From = 0.54, To = 1, A = { Pos = { -0.9, 3.5, 4.8 }, Look = { 0, 2.7, -2.2 }, Fov = 54, Roll = 4 }, B = { Pos = { -0.6, 3.45, 4.4 }, Look = { 0, 2.75, -2.2 }, Fov = 54, Roll = 0 }, Ease = "Out", Turn = 15 },
		{ Phase = "Work", A = { Pos = { -0.6, 3.45, 4.4 }, Look = { 0, 2.75, -2.2 }, Fov = 54, Roll = 0 }, B = { Pos = { -0.1, 3.5, 3.8 }, Look = { 0, 2.95, -2.2 }, Fov = 53, Roll = -3 }, Ease = "InOut", Turn = 15 },
		-- a puxada: a câmera vai chegando junto com a força dele, até estourar
		{ Phase = "Last", A = { Pos = { 0.6, 3.3, 3.1 }, Look = { 0, 3.2, -2.3 }, Fov = 52, Roll = 3 }, B = { Pos = { 0.15, 3.5, 2.3 }, Look = { 0, 3.35, -2.4 }, Fov = 47, Roll = -3 }, Ease = "In", Turn = 15 },
		{ Phase = "Grab", From = 0, To = 0.24, A = { Pos = { 0.15, 3.5, 2.3 }, Look = { 0, 3.35, -2.4 }, Fov = 50, Roll = -3 }, B = { Pos = { 0.4, 3.4, 3.5 }, Look = { 0, 3.2, -2.4 }, Fov = 56, Roll = 3 }, Ease = "Out", Turn = 15 },
		{ Phase = "Grab", From = 0.24, To = 0.5897, A = { Pos = { 0.4, 3.4, 3.5 }, Look = { 0, 3.2, -2.4 }, Fov = 56, Roll = 3 }, B = { Pos = { -0.2, 3.45, 2.7 }, Look = { 0.05, 3.2, -2.0 }, Fov = 50, Roll = -1 }, Ease = "InOut", Turn = 15 },
		-- da rua: pula, cai e serve
		{ Phase = "Grab", From = 0.5897, To = 0.71, A = { Pos = { 2.2, -0.6, -13.4 }, Look = { -0.2, 1.7, -5.0 }, Fov = 56, Roll = 5 }, B = { Pos = { 1.6, -1.2, -13.2 }, Look = { -0.5, -0.5, -6.2 }, Fov = 54, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.71, To = 1, A = { Pos = { 1.6, -1.2, -13.2 }, Look = { -0.5, -0.5, -6.2 }, Fov = 54, Roll = 2 }, B = { Pos = { 0.6, -0.5, -12.0 }, Look = { -0.9, 0.5, -6.2 }, Fov = 50, Roll = 0 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 4.5, 1.2, -12.5 }, Look = { 0.3, -1.4, -5 }, Fov = 56 }, B = { Pos = { 5.2, 1.8, -13.5 }, Look = { 0.5, -1.4, -4.6 }, Fov = 60 } },
	},
}

---------------------------------------------------------------------
-- Épico (4 s): a troca do explorador, cena de cinema. Mostra o saco de areia do tamanho do item, sobe na beirada e levanta o vidro. O coração
-- batendo, as mãos tremendo... a cara dele de perto: olha para um lado, olha para o outro, suando. Troca em câmera lenta. Silêncio. Enxuga a
-- testa, ufa... CLANC: o saco afunda, "!", tudo pisca vermelho e o vidro cai como uma guilhotina. Ele mergulha para a rua com o item debaixo do
-- braço e o vidro explode atrás dele, em câmera lenta. Barrigada, cacos quicando, levanta a cara... inteiro! E o pulinho com o troféu
---------------------------------------------------------------------

Acts.Swap = {
	Style = "Swap",
	Carry = 2.2,
	Eye = 1.4,
	Far = 8, -- o mergulho é para a rua: o quadro procura o lado do pedestal com este tanto de espaço livre
	Case = { 1.9, 5.2 },
	Prop = "SacoAreia",
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 4.9 },
	Break = { 0.3, 2.4, -1, 0.16, 0.56, 0.12 }, -- só no fim: ele cai e estoura para o lado da rua
	Mouth = { 0, 2.4, -1.9, 0, 1.2 },
	Kick = 1.6,
	Grade = { Brightness = -0.12, Contrast = 0.2, Saturation = 0.16, Side = 0.55 }, -- mais escura que as outras: a luz fica no item e na cara dele
	Lights = {
		{ -1, 7.8, 4, 16, 2.3, 255, 226, 188, "Enter", "Grab" }, -- por cima da câmera: o rosto
		{ 5.6, 1.6, -8, 11, 1.8, 255, 238, 210, "Enter", "Work" }, -- mostrando o saco
		{ 0, 1.6, -0.9, 6.5, 1.8, 255, 204, 104, "Work", "Grab" }, -- o brilho do tesouro na cara dele
		{ 1.4, 1.9, 3.2, 5.5, 1.3, 255, 238, 214, "Enter", "Grab" }, -- a frente do item, do lado da câmera
		{ -2.6, 4.4, 1.2, 20, 4.2, 255, 30, 26, "Grab", false, 3 }, -- o alarme
		{ 4.4, 3.8, -4.6, 18, 3.6, 255, 30, 26, "Grab", false, 3 },
		{ -1.6, 1.8, -11.6, 15, 2.6, 255, 240, 214, "Grab", false }, -- de frente: a fuga
	},
	Money = { Glass = 26 },
	VFX = { Burst = "Vidro_Estouro" },
	Sounds = {
		Hop = { { "Pistons", 0.5, 1.6 }, { "Throw", 0.6, 0.9 } }, -- o vidro sobe
		Click = { { "Throw", 0.8, 1.4 }, { "Grab_Epico", 0.8, 1 } }, -- a troca
		Hit = { { "Gaveta", 1, 0.6 }, { "Hit_PeDeCabra", 0.6, 0.6 } }, -- CLANC
		Burst = { { "Glass_Break", 1, 0.9 }, { "Hit_PeDeCabra", 0.5, 0.5 } },
	},
	Enter = {
		Length = 1.15,
		Keys = {
			{ T = 0, Mark = { 1.5, -4, -5.2, 236 }, Prop = { "R", 0, -1.1, 0, 0, 0, 0, 0.8 } },
			-- mostra o saco para nós: joga para cima e pega, do tamanho do item que está ali do lado
			{ T = 0.1, Ease = "Out", Mark = { 1, -4, -4.9, 252 }, Root = { -2, 0, 0, 0, -0.35, 0 }, Waist = { -4, 12, 0 }, Neck = { 2, 18, 6 }, R = { "B", 1.25, 0.7, -0.95 }, L = { "B", -1.55, -0.75, -0.25 }, RF = { "M", 0.6, 0, 0.1 }, LF = { "M", -0.6, 0, -0.1 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.8 } },
			{ T = 0.2, Ease = "Out", Root = { 0, 0, 0, 0, -0.15, 0 }, Neck = { 10, 24, 10 }, R = { "B", 1.25, 0.8, -0.95 }, Prop = { "R", 0, 0.85, 0, 0, 90, 20, 0.8 } },
			{ T = 0.31, Ease = "In", Mark = { 1, -4, -4.9, 252 }, Root = { -6, 0, 0, 0, -0.55, 0 }, Waist = { -4, 12, 0 }, Neck = { -4, 18, -4 }, R = { "B", 1.25, 0.5, -0.95 }, L = { "B", -1.55, -0.75, -0.25 }, Prop = { "R", 0, 0.12, 0, 0, 180, 0, 0.8 } },
			{ T = 0.48, Ease = "In", Mark = { 0.6, -4, -4.3, 184 }, Root = { -14, 0, 0, 0, -0.9, 0 }, Waist = { -14, 0, 0 }, Neck = { 14, 0, 0 }, L = { "B", -1.3, -0.4, -0.9 }, R = { "B", 1.4, -0.3, -0.5 } },
			{ T = 0.48, Ease = "Hold", Fit = 0.85, Item = { "S", 0, 0, 0, 0, 180, 0 } },
			-- na beirada, colado no vidro
			{ T = 0.68, Ease = "Out", Arc = 0.7, Mark = { 0.1, 0, -2.75, 180 }, Root = { -4, 0, 0, 0, -0.75, 0 }, Waist = { -2, 0, 0 }, Neck = { 6, 0, 0 }, L = { "C", 1.05, 2.0, -2.2 }, R = { "B", 1.65, -0.1, -0.2 }, RF = { "M", 0.85, 0, -0.6 }, LF = { "M", -0.85, 0, -0.6 } },
			{ T = 0.78, Ease = "InOut", Root = { -8, 0, 0, 0, -1.05, 0 }, Neck = { 12, 0, 0 }, L = { "C", 1.05, 1.5, -2.2 }, Pane = 0 },
			{ T = 0.92, Ease = "In", Root = { -2, 4, -4, 0, -0.75, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, 0 }, L = { "C", 1.05, 3.8, -2.2 }, Pane = 0.52 },
			{ T = 1.04, Ease = "Out", Pane = 1, L = { "C", 1.25, 3.6, -1.9 } },
			{ T = 1.15, Ease = "InOut", Mark = { 0, 0, -2.6, 180 }, Root = { -14, 0, 0, 0, -1.2, 0 }, Waist = { -12, 0, 0 }, Neck = { 22, 0, 0 }, R = { "C", -1.5, 2.3, -1.3 }, L = { "C", 1.5, 2.5, -1.2 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
		},
		Beats = { { 0.31, "Step", 0.2 }, { 0.68, "Step", 0.7 }, { 0.8, "Hop", 1 } },
	},
	Work = { -- sente o peso do saco, compara com o item, e os dedos coçando
		Length = 0.8,
		Keys = {
			{ T = 0.12, Ease = "In", Root = { -12, -6, -3, 0, -1.3, 0 }, Waist = { -12, -8, -3 }, Neck = { 16, -20, 0 }, R = { "C", -1.55, 2.0, -1.3 } },
			{ T = 0.24, Ease = "Out", Root = { -12, -6, -3, 0, -1.1, 0 }, R = { "C", -1.55, 2.6, -1.3 }, Prop = { "R", 0, 0.7, 0, 0, 40, 0, 0.75 } },
			{ T = 0.36, Ease = "In", Root = { -12, -6, -6, 0, -1.35, 0 }, Neck = { 20, -24, -6 }, R = { "C", -1.55, 1.95, -1.3 }, Prop = { "R", 0, 0.12, 0, 0, 80, 0, 0.75 } },
			{ T = 0.5, Ease = "InOut", Root = { -16, 4, 2, 0, -1.25, 0 }, Waist = { -14, 6, 2 }, Neck = { 26, 6, 6 }, L = { "C", 1.45, 2.2, -1.0 } },
			{ T = 0.57, Ease = "InOut", L = { "C", 1.35, 2.55, -1.05 } },
			{ T = 0.64, Ease = "InOut", L = { "C", 1.5, 2.25, -0.9 } },
			{ T = 0.71, Ease = "InOut", L = { "C", 1.35, 2.55, -1.05 } },
			{ T = 0.8, Ease = "InOut", Root = { -14, 0, 0, 0, -1.2, 0 }, Waist = { -12, 0, 0 }, Neck = { 22, 0, 0 }, R = { "C", -1.5, 2.3, -1.3 }, L = { "C", 1.5, 2.5, -1.2 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
		},
		Beats = { { 0.1, "Heart", 0.5 }, { 0.36, "Step", 0.2 }, { 0.5, "Sweat", 0.5 }, { 0.6, "Heart", 0.5 } },
	},
	WorkB = { -- a cara de perto: um lado... o outro... e engole em seco
		Length = 0.8,
		Keys = {
			{ T = 0.1, Ease = "Out", Root = { -10, 0, 0, 0, -1.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 12, 0, 0 }, R = { "C", -1.5, 2.1, -1.3 }, L = { "C", 1.5, 2.2, -1.2 } },
			{ T = 0.22, Ease = "Out", Neck = { 8, 48, 6 }, Waist = { -8, 10, 0 } },
			{ T = 0.36, Ease = "Linear", Neck = { 8, 52, 7 }, Waist = { -8, 10, 0 } },
			{ T = 0.48, Ease = "Out", Neck = { 8, -48, -6 }, Waist = { -8, -10, 0 }, Root = { -10, 0, 0, 0, -1.1, 0 } },
			{ T = 0.62, Ease = "Linear", Neck = { 8, -52, -7 }, Waist = { -8, -10, 0 } },
			{ T = 0.7, Ease = "InOut", Neck = { 4, 0, 0 }, Root = { -8, 0, 0, 0, -1.0, 0 } },
			{ T = 0.8, Ease = "InOut", Root = { -14, 0, 0, 0, -1.2, 0 }, Waist = { -12, 0, 0 }, Neck = { 22, 0, 0 }, R = { "C", -1.5, 2.3, -1.3 }, L = { "C", 1.5, 2.5, -1.2 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
		},
		Beats = { { 0.08, "Heart", 0.6 }, { 0.2, "Sweat", 0.8 }, { 0.38, "Heart", 0.6 }, { 0.47, "Sweat", 1 }, { 0.66, "Heart", 0.6 } },
	},
	Last = { -- respira... troca em câmera lenta... congela... e "ufa"
		Length = 1.3,
		Keys = {
			{ T = 0.1, Ease = "Out", Root = { -4, 0, 0, 0, -1.1, 0.1 }, Waist = { -2, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", -1.7, 2.6, -1.8 }, L = { "C", 1.7, 2.7, -1.7 } },
			{ T = 0.16, Ease = "InOut", Mark = { 0, 0, -2.6, 180 }, Fit = 0.85, R = { "C", -1.7, 2.65, -1.8 }, L = { "C", 1.7, 2.75, -1.7 }, Item = { "S", 0, 0, 0, 0, 180, 0 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
			-- (câmera lenta) as mãos se cruzam: o saco por baixo, o item por cima
			{ T = 0.26, Ease = "In", Root = { -18, 0, 0, 0, -1.2, 0 }, Waist = { -14, 0, 0 }, Neck = { 28, 0, 0 }, R = { "C", -0.95, 1.6, -1.1 }, Prop = { "C", -0.95, 1.5, -0.85, 0, 10, 0, 0.8 }, Item = { "S", 0.15, 0.3, -0.1, 0, 180, -6 }, L = { "I", -0.4, 0.55, 0.3 } },
			{ T = 0.56, Ease = "Linear", Root = { -14, 6, 0, 0, -1.15, 0 }, Waist = { -12, 6, 0 }, Neck = { 24, -8, 0 }, R = { "C", -0.6, 1.3, -1.0 }, Prop = { "C", -0.25, 0.9, -0.5, 0, 40, 0, 0.85 }, Item = { "S", 0.65, 0.95, -0.8, 0, 186, -14 }, L = { "I", -0.3, 0.2, 0.45 } },
			{ T = 0.64, Ease = "In", Mark = { -0.35, 0, -2.6, 180 }, Fit = 1, Prop = { "C", 0, 0.02, -0.4, 0, 45, 0, 0.9 }, R = { "C", -0.7, 1.0, -1.0 }, Item = { "C", 0.8, 1.5, -2.0, 0, 192, 0 }, L = { "I", -0.2, 0.1, 0.5 } },
			-- congelado: só os olhos e a cabeça
			{ T = 0.72, Ease = "Out", Root = { -10, 6, 0, 0, -1.1, 0 }, Waist = { -8, 6, 0 }, R = { "C", -1.35, 2.2, -1.3 } },
			{ T = 0.82, Ease = "InOut", Neck = { 18, 16, 8 } },
			{ T = 0.93, Ease = "InOut", Neck = { 18, -24, -8 }, R = { "C", -1.35, 2.25, -1.3 }, Root = { -10, 6, 0, 0, -1.1, 0 }, Waist = { -8, 6, 0 } },
			-- "ufa": olha para nós e enxuga a testa
			{ T = 1.05, Ease = "InOut", Root = { -2, 4, 0, 0, -1.0, 0 }, Waist = { 0, 4, 0 }, Neck = { 2, -8, 0 }, R = { "B", 1.15, 1.75, -0.6 } },
			{ T = 1.2, Ease = "InOut", Root = { 0, 4, 2, 0, -1.15, 0 }, Neck = { 0, -8, 12 }, R = { "B", 1.5, 1.85, -0.4 }, Prop = { "C", 0, 0.02, -0.4, 0, 45, 0, 0.9 } },
			{ T = 1.3, Ease = "Slam", Mark = { -0.35, 0, -2.6, 180 }, Prop = { "C", 0, -0.6, -0.4, 0, 45, 0, 0.9 }, Item = { "C", 0.8, 1.5, -2.0, 0, 192, 0 }, L = { "I", -0.2, 0.1, 0.5 }, Root = { 0, 4, 2, 0, -1.15, 0 }, Waist = { 0, 4, 0 }, Neck = { 0, -8, 12 }, R = { "B", 1.65, 1.6, -0.4 } },
		},
		Beats = { { 0.08, "Heart", 0.6 }, { 0.24, "Click", 1, { 0.3, 2.0, -0.6 } }, { 0.8, "Heart", 0.7 }, { 1.08, "Sweat", 1 }, { 1.3, "Hit", 0.5, { 0, 0.2, -1.6 } } },
	},
	Grab = {
		Length = 2.49,
		Keys = {
			-- o susto: "!"
			{ T = 0.06, Ease = "Out", Root = { 6, 4, 0, 0, -0.55, 0.1 }, Waist = { 4, 4, 0 }, Neck = { 2, -4, 0 }, R = { "B", 1.8, 1.3, -0.4 } },
			{ T = 0.2, Ease = "InOut", Root = { 2, 4, 0, 0, -0.8, 0.1 }, Neck = { 24, -4, 0 } },
			{ T = 0.32, Ease = "InOut", Neck = { -26, 0, 6 }, Root = { 2, 4, 0, 0, -0.75, 0.1 } }, -- olha para cima: o vidro vem vindo
			{ T = 0.36, Ease = "Hold", Pane = 1 },
			{ T = 0.44, Ease = "InOut", Mark = { -0.35, 0, -2.6, 180 }, Root = { -8, 4, 0, 0, -1.3, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, Item = { "C", 0.8, 1.5, -2.0, 0, 192, 0 }, L = { "I", -0.2, 0.1, 0.5 }, R = { "B", 1.6, 0.6, -0.8 }, Prop = { "C", 0, -0.6, -0.4, 0, 45, 0, 0.9 }, Pane = 0.93 },
			-- (corte) da rua: o mergulho. Ele já vem voando com o item debaixo do braço; atrás dele o vidro cai e explode
			{ T = 0.445, Ease = "Hold", Mark = { -0.7, -0.7, -3.0, 0 }, Root = { -35, 0, 0, 0, -0.2, 0 }, Waist = { -8, 0, 0 }, Neck = { 34, 0, 0 }, Fit = 1, Item = { "B", 1.3, -0.6, -0.95, 0, 20, -14 }, R = { "I", 0.95, 0.45, -0.1 }, L = { "B", -0.85, 1.9, -0.8 },
				RF = { "M", 0.5, 1.4, 1.6, -60 }, LF = { "M", -0.5, 1.0, 1.9, -60 }, Glory = 0 },
			{ T = 0.54, Ease = "Slam", Pane = 0 },
			{ T = 0.6, Ease = "Out", Mark = { -0.8, -0.3, -3.4, 0 }, Root = { -66, 0, 0, 0, 0, 0 }, Waist = { -4, 0, 0 }, Neck = { 52, 0, 0 }, L = { "B", -0.8, 2.15, -0.6 }, RF = { "M", 0.5, 2.5, 2.0, -80 }, LF = { "M", -0.5, 2.3, 2.3, -80 } },
			{ T = 1.04, Ease = "Linear", Mark = { -0.8, -0.6, -4.2, 0 }, Root = { -76, 0, 7, 0, 0, 0 }, Neck = { 60, 0, -8 }, L = { "B", -0.8, 2.15, -0.5 }, RF = { "M", 0.5, 2.7, 2.1, -80 }, LF = { "M", -0.5, 2.4, 2.3, -80 } },
			-- cai de barriga e escorrega, com o vidro quicando em volta
			{ T = 1.24, Ease = "In", Mark = { -0.7, -4, -4.7, 0 }, Root = { -84, 0, 0, 0, -2.3, 0 }, Neck = { 40, 0, 0 }, RF = { "M", 0.6, 0.4, 2.3, -80 }, LF = { "M", -0.6, 0.4, 2.4, -80 }, L = { "B", -1.1, 1.8, -0.5 } },
			{ T = 1.44, Ease = "Out", Mark = { -0.5, -4, -5.4, 0 }, Neck = { 30, 0, 10 }, L = { "B", -0.5, 1.75, 0.3 } },
			-- levanta a cara: olha para um lado, para o outro... inteiro!
			{ T = 1.56, Ease = "Out", Root = { -80, 0, 0, 0, -2.25, 0 }, Waist = { 44, 0, 0 }, Neck = { 40, 30, 0 }, L = { "M", -1.25, 0.25, -2.1 } },
			{ T = 1.72, Ease = "InOut", Neck = { 40, -30, 0 } },
			{ T = 1.84, Ease = "InOut", Neck = { 48, 0, 10 }, Root = { -80, 0, 0, 0, -2.25, 0 }, Waist = { 44, 0, 0 }, L = { "M", -1.25, 0.25, -2.1 }, Mark = { -0.5, -4, -5.4, 0 }, Item = { "B", 1.3, -0.6, -0.95, 0, 20, -14 }, R = { "I", 0.95, 0.45, -0.1 }, RF = { "M", 0.6, 0.4, 2.3, -80 }, LF = { "M", -0.6, 0.4, 2.4, -80 } },
			-- (corte) de pé: o pulinho com o troféu lá em cima
			{ T = 1.85, Ease = "Hold", Mark = { 0, -4, -5.0, 0 }, Root = { -8, 0, 0, 0, -1.1, 0 }, Waist = { -6, 0, 0 }, Neck = { 12, 0, 0 }, Item = { "B", 0, 2.1, -0.1 }, R = { "I", 0.85, 0.04, 0 }, L = { "I", -0.85, 0.04, 0 }, RF = { "M", 0.8, 0, 0 }, LF = { "M", -0.8, 0, 0 }, Glory = 0 },
			{ T = 2, Ease = "Out", Mark = { 0, -2.9, -5.0, 0 }, Root = { 2, 0, 6, 0, 0, 0 }, Waist = { 4, 0, 0 }, Neck = { 4, 0, 8 }, Item = { "B", 0, 2.25, 0 }, RF = { "M", 0.85, 0.2, 0.3, -20 }, LF = { "M", -0.85, 0.6, 0.3, -35 }, Glory = 1 },
			{ T = 2.14, Ease = "In", Mark = { 0, -4, -5.0, 0 }, Root = { 0, 0, 0, 0, -0.6, 0 }, Neck = { 4, 0, 0 }, RF = { "M", 0.8, 0, 0 }, LF = { "M", -0.8, 0, 0 } },
			{ T = 2.24, Ease = "Out", Root = { 0, 0, 0, 0, 0, 0 } },
			{ T = 2.49, Ease = "InOut", Mark = { 0, -4, -5.0, 0 }, Root = { 0, 0, -4, 0, -0.05, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, -6 }, Item = { "B", 0, 2.25, 0 }, R = { "I", 0.85, 0.04, 0 }, L = { "I", -0.85, 0.04, 0 }, RF = { "M", 0.8, 0, 0 }, LF = { "M", -0.8, 0, 0 }, Glory = 1 },
		},
		Beats = { { 0.02, "Bang", 1.25, { 1.7, 3.0, -2.3 } }, { 0.1, "Sweat", 1 }, { 0.54, "Burst", 1.3, { 0.2, 2.2, -1.9 } }, { 1.24, "Step", 1.3 }, { 1.62, "Sweat", 0.6 }, { 1.86, "Hop", 0.4 }, { 2.14, "Step", 0.8 } },
	},
	Leave = { -- o troféu nas costas; a volta é num corte, porque a pessoa pode estar do outro lado do pedestal
		Length = 0.42,
		Keys = {
			{ T = 0.005, Ease = "Hold", Prop = false, Glory = 0 },
			{ T = 0.13, Ease = "In", Item = { "B", 0, 1.6, 0.9 }, Fit = 1.5, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.14, Ease = "Hold", Item = false },
			{ T = 0.17, Ease = "Hold", Mark = "Home", Root = { -8, 0, 0, 0, -0.6, 0 }, Waist = { -8, 0, 0 }, Neck = { 10, 0, 0 }, R = { "B", 1.5, 0, -0.6 }, L = { "B", -1.5, 0, -0.6 }, RF = { "M", 0.7, 0, -0.2 }, LF = { "M", -0.7, 0, 0.2 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
		},
		Beats = { { 0.17, "Step", 0.7 } },
	},
	Shots = {
		-- de frente para a cara dele, com a vitrine ao lado: o saco e o item na mesma foto
		{ Phase = "Enter", From = 0, To = 0.4174, A = { Pos = { 6.8, 0.2, -6.6 }, Look = { 0.8, 0.5, -4.4 }, Fov = 46, Roll = 4 }, B = { Pos = { 6.2, 0.3, -6.3 }, Look = { 0.8, 0.5, -4.4 }, Fov = 44, Roll = 1 }, Ease = "Out" },
		-- de dentro: o vidro sobe na frente da cara dele, o tesouro embaixo
		{ Phase = "Enter", From = 0.4174, To = 1, A = { Pos = { 1.1, 2.6, 5.2 }, Look = { 0, 2.5, -2.0 }, Fov = 58, Roll = -4 }, B = { Pos = { 0.8, 2.6, 4.7 }, Look = { 0, 2.45, -2.0 }, Fov = 57, Roll = 0 }, Ease = "Out", Turn = 15 },
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { 0.8, 2.6, 4.7 }, Look = { 0, 2.45, -2.0 }, Fov = 57, Roll = 0 }, B = { Pos = { 0.3, 2.5, 4.0 }, Look = { 0, 2.5, -2.0 }, Fov = 56, Roll = 3 }, Ease = "InOut", Turn = 15 },
		-- a cara dele, bem de perto
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { 0.5, 3.35, 1.7 }, Look = { 0, 3.6, -2.0 }, Fov = 45, Roll = -4 }, B = { Pos = { -0.2, 3.35, 1.2 }, Look = { 0, 3.6, -2.0 }, Fov = 42, Roll = 3 }, Ease = "Linear", Turn = 15 },
		-- a troca, devagar: as mãos, o saco e o item no meio da tela
		{ Phase = "Last", From = 0, To = 0.5, A = { Pos = { -1.2, 2.2, 4.3 }, Look = { 0, 2.3, -1.8 }, Fov = 58, Roll = -3 }, B = { Pos = { -0.6, 2.2, 3.6 }, Look = { 0.1, 2.4, -1.8 }, Fov = 54, Roll = 0 }, Ease = "InOut", Turn = 15 },
		{ Phase = "Last", From = 0.5, To = 1, A = { Pos = { -0.6, 2.2, 3.6 }, Look = { 0.1, 2.4, -1.8 }, Fov = 54, Roll = 0 }, B = { Pos = { -0.2, 2.5, 3.4 }, Look = { 0, 2.7, -1.9 }, Fov = 52, Roll = -2 }, Ease = "InOut", Turn = 15 },
		{ Phase = "Grab", From = 0, To = 0.1786, A = { Pos = { -0.2, 2.5, 3.4 }, Look = { 0, 2.8, -1.9 }, Fov = 54, Roll = -6 }, B = { Pos = { 0.3, 2.4, 4.0 }, Look = { 0, 3.0, -2.0 }, Fov = 60, Roll = 5 }, Ease = "Out", Turn = 15 },
		-- da rua: o mergulho na nossa direção e o vidro explodindo atrás
		{ Phase = "Grab", From = 0.1786, To = 0.449, A = { Pos = { 1.7, 1.8, -11.8 }, Look = { -0.1, 2.3, -3.6 }, Fov = 53, Roll = 6 }, B = { Pos = { 1.2, 1.5, -11.4 }, Look = { -0.2, 2.1, -4.0 }, Fov = 50, Roll = -4 }, Ease = "Linear" },
		-- olhando para o chão: a barrigada, os cacos quicando, e ele levanta a cara
		{ Phase = "Grab", From = 0.449, To = 0.7427, A = { Pos = { 1.8, -0.6, -12.4 }, Look = { -0.3, -1.7, -5.6 }, Fov = 54, Roll = -4 }, B = { Pos = { 0.6, -1.9, -12.2 }, Look = { -0.4, -2.0, -6.6 }, Fov = 44, Roll = 1 }, Ease = "Out" },
		-- o troféu
		{ Phase = "Grab", From = 0.7427, To = 1, A = { Pos = { -1.8, -1.0, -12.4 }, Look = { 0, 1.3, -5.0 }, Fov = 54, Roll = -4 }, B = { Pos = { -0.7, -0.6, -11.9 }, Look = { 0, 1.45, -5.0 }, Fov = 53, Roll = 0 }, Ease = "Out" },
		{ Phase = "Leave", From = 0, To = 0.4048, A = { Pos = { -0.7, -0.6, -11.9 }, Look = { 0, 1.45, -5.0 }, Fov = 53 }, B = { Pos = { -0.4, -0.4, -12.2 }, Look = { 0, 1.4, -5.0 }, Fov = 56 } },
		{ Phase = "Leave", From = 0.4048, To = 1, A = { Pos = { 4.4, 1.8, -11 }, Look = { 0.3, -0.4, -4.2 }, Fov = 58 }, B = { Pos = { 4.9, 2.2, -11.4 }, Look = { 0.3, -0.6, -3.8 }, Fov = 60 }, Ease = "Out" },
	},
}

---------------------------------------------------------------------
-- Épico das lojas de longe, Eletrônicos e Joalheria (4 s): a corda. Ele espia pelo alçapão do teto, de cabeça para baixo, desce de uma vez e para a um palmo dos lasers. Uma gota de suor
-- incha na boina, cai... e ele mergulha e pega a gota pela ponta, em cima do laser. Ufa. Gira na corda, levanta o vidro, agarra o tesouro com as
-- duas mãos, é puxado para cima com ele, posa pendurado no meio dos raios dourados e some pelo alçapão. (Sem Work: num segurar mais curto a
-- história toda corre mais depressa, em vez de perder um pedaço)
---------------------------------------------------------------------

Acts.Rope = {
	Style = "Rope",
	Carry = 3, -- do corte em diante nenhum item passa de 3 studs, e as fotos servem para todos
	Case = { 1.9, 5.2 },
	Prop = "Gota",
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 4.9 },
	Floor = -4,
	Kick = 1.6,
	Grade = { Brightness = -0.15, Contrast = 0.24, Saturation = 0.16, Side = 0.6 }, -- a loja mais escura que nas outras: aqui quem brilha é o tesouro
	Lines = {
		{ From = { "H", 0, -2.2, 0 }, To = { "C", 0, 13.6, -3.7 }, Thick = 0.17, Color = { 238, 206, 132 } }, -- a corda
		{ From = { "C", 0, 13.3, -3.7 }, To = { "C", 0, 13.5, -3.7 }, Thick = 4.3, Color = { 120, 128, 146 } }, -- o alçapão: o aro e o buraco
		{ From = { "C", 0, 13.24, -3.7 }, To = { "C", 0, 13.34, -3.7 }, Thick = 3.6, Color = { 26, 38, 78 } },
		{ From = { "C", 0, -4, -6.3 }, To = { "C", 0, 0.8, -6.3 }, Thick = 0.36, Color = { 44, 50, 66 } }, -- de onde sai e onde bate o laser que passa embaixo dele
		{ From = { "C", 0, 0, -2.12 }, To = { "C", 0, 0.75, -2.12 }, Thick = 0.2, Color = { 44, 50, 66 } },
	},
	Beams = {
		{ { 0, 0.55, -6.2 }, { 0, 0.55, -2.15 } }, -- o que quase leva a gota
		{ { 3.5, -0.6, -6.4 }, { 3.5, -3.4, 3.2 }, 0.1 },
		{ { 3.5, -3.4, -6.4 }, { 3.5, -0.9, 3.2 }, 0.1 },
		{ { -3.4, 13.4, -7 }, { -3.8, -4, 2 } },
		{ { -3.6, 13.4, 1.4 }, { -3.4, -4, -6.6 } },
		{ { -3.5, 1.6, -6.6 }, { -3.5, 4.4, 3.4 }, 0.15 },
		{ { -3.4, -1.2, -6.2 }, { 3.4, -3, -6.2 } },
		{ { -3.4, -1.2, 3.3 }, { 3.4, -1.2, 3.3 } },
	},
	Lights = {
		{ 5.4, 7.6, -5.6, 11, 2, 255, 238, 212, false, "Grab" }, -- o rosto, do lado da câmera (de cima, para não lavar a cor do tesouro)
		{ 0, 4.3, 0.8, 6.5, 1.8, 255, 214, 120, false, "Grab" }, -- o tesouro aceso dentro da caixa
		{ 3.4, 9.2, -5.2, 6, 1, 255, 238, 212, false, "Last" }, -- a cara dele no alçapão
		{ -2.9, 4.7, -0.2, 12, 1.9, 255, 236, 204, "Last", "Grab" }, -- de trás da caixa
		{ 5, 12, -5.6, 11, 1.9, 255, 240, 214, "Grab", false }, -- o troféu
	},
	Sounds = {
		Hop = { { "Slip", 0.9, 0.7 }, { "Throw", 0.7, 0.6 } }, -- a corda correndo
		Hit = { { "Pistons", 0.8, 1.3 }, { "Hit_TacoMadeira", 0.4, 0.6 } }, -- o tranco da corda
		Spark = { { "Grab_Lendario", 1, 1 }, { "Throw", 0.7, 1.3 } }, -- agarrou o tesouro
		Click = { { "Legendary", 0.9, 1 } }, -- o troféu
	},
	Enter = {
		Length = 1.86,
		Keys = {
			-- espia pelo buraco, olha para os lados, some no escuro (só os olhos)
			{ T = 0, Mark = { 0, 16, -3.7, 100 }, Root = { 180, 0, 0 }, Neck = { 30, 0, 0 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 }, RF = { "H", 0.3, -2.12, 0, 30 }, LF = { "H", -0.22, -1.62, -0.55, 20 }, Line = 1, Beam = 0, Item = { "C", 0, 0.3, 0, 0, 180, 0 }, Prop = false },
			{ T = 0.063, Ease = "Hold", Beam = 0.7 },
			{ T = 0.088, Mark = { 0, 15, -3.7, 100 }, Ease = "Linear" },
			{ T = 0.1, Ease = "Hold", Beam = 0.1 },
			{ T = 0.158, Ease = "Out", Mark = { 0, 12.8, -3.7, 100 }, Neck = { 40, 0, 0 }, Beam = 0.7 },
			{ T = 0.245, Ease = "InOut", Neck = { 40, 34, 0 } },
			{ T = 0.347, Ease = "InOut", Neck = { 40, -34, 0 }, Mark = { 0, 12.8, -3.7, 100 } },
			{ T = 0.38, Ease = "Out", Mark = { 0, 13.5, -3.7, 100 }, Neck = { 0, 0, 0 } },
			-- desce de uma vez; no tranco os braços despencam
			{ T = 0.7, Ease = "Linear", Mark = { 0, 3.1, -3.7, 96 }, Root = { 180, 0, 0 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 } },
			{ T = 0.772, Ease = "Out", Mark = { 0, 4.4, -3.7, 90 }, Root = { 180, 0, 6 }, R = { "B", 1.15, 1.7, -0.5 }, L = { "B", -1.15, 1.6, -0.5 }, Neck = { 12, 0, 0 } },
			{ T = 0.88, Ease = "InOut", Mark = { 0, 3.6, -3.7, 90 }, Root = { 180, 0, -5 }, R = { "B", 1.3, 0.6, -0.8 }, L = { "B", -1.3, 0.6, -0.8 } },
			{ T = 0.88, Ease = "Hold", Fit = 1 },
			{ T = 0.95, Ease = "InOut", Neck = { 10, 30, 0 }, Root = { 180, 0, 3 }, Mark = { 0, 3.9, -3.7, 90 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 } },
			{ T = 1.04, Ease = "InOut", Neck = { 10, -30, 0 }, Root = { 180, 0, -2 } },
			-- a gota incha na boina
			{ T = 1.04, Ease = "Hold", Prop = { "C", 0.2, 2.5, -4.55, 0, -90, 0, 0.15 } },
			{ T = 1.187, Ease = "InOut", Mark = { 0, 3.81, -3.7, 90 }, Root = { 180, 0, 0 }, Neck = { 8, -26, 0 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 } },
			{ T = 1.3, Ease = "InOut", Prop = { "C", 0.2, 1.95, -4.6, 0, -90, 0, 1 }, Neck = { 8, -30, 0 } },
			-- cai... e ele mergulha
			{ T = 1.42, Ease = "Linear", Mark = { 0, 3.95, -3.7, 90 }, R = { "B", 0.9, 0.3, -0.9 }, L = { "B", 0.32, 0.32, -0.9 }, Prop = { "C", 0.2, 1.75, -4.6, 0, -90, 0, 1 } },
			{ T = 1.586, Ease = "In", Prop = { "C", 0.2, 0.78, -4.7, 0, -90, 0, 1 } },
			{ T = 1.6, Ease = "Slam", Mark = { 0, 3.05, -3.3, 90 }, R = { "C", 0.2, 1.75, -4.7 }, L = { "B", -1.6, 0.9, 0.2 }, Neck = { 20, -30, 0 } },
			{ T = 1.6, Ease = "Hold", Prop = { "R", 0, -0.97, 0, 0, -90, 0, 1 } },
			{ T = 1.86, Ease = "Linear", Mark = { 0, 3.05, -3.3, 90 }, Root = { 180, 0, 0 }, Neck = { 20, -26, 0 }, R = { "C", 0.2, 1.75, -4.7 }, L = { "B", -1.6, 0.9, 0.2 }, Prop = { "R", 0, -0.97, 0, 0, -90, 0, 1 } },
		},
		Beats = { { 0.434, "Hop", 1 }, { 0.68, "Hit", 0.5, { 0, 12.6, -3.7 } }, { 1.221, "Heart", 0.6 }, { 1.38, "Heart", 0.6 }, { 1.6, "Hit", 0.3, { 0, 12.6, -3.7 } }, { 1.747, "Heart", 0.6 } },
	},
	Last = { -- ufa: joga a gota fora, gira na corda, levanta o vidro, pega o item com as duas
		Length = 2.14,
		Keys = {
			{ T = 0.12, Ease = "InOut", Mark = { 0, 3.85, -3.7, 90 }, Neck = { 6, 0, 10 }, R = { "B", 1.3, 1.1, -0.9 } },
			{ T = 0.204, Ease = "InOut", Neck = { 6, 0, -10 }, R = { "B", 1.1, 0.8, -1 } },
			{ T = 0.276, Ease = "Out", R = { "B", 1.75, 0.6, -0.3 }, Prop = { "C", 3.4, 3, -7.4, 0, -90, 60, 0.4 } },
			{ T = 0.282, Ease = "Hold", Prop = false },
			{ T = 0.3, Ease = "Linear", Mark = { 0, 3.85, -3.7, 90 }, L = { "B", -1.6, 0.9, 0.2 } },
			-- (corte) virado para a caixa: empurra o vidro para cima
			{ T = 0.34, Ease = "Hold", Mark = { 0, 3.7, -3.2, 0 }, Neck = { 0, 0, 0 }, R = { "C", 1.25, 2.9, -2.02 }, L = { "C", -1.25, 2.9, -2.02 }, Pane = 0 },
			{ T = 0.43, Ease = "InOut", Mark = { 0, 3.55, -3.2, 0 }, R = { "C", 1.25, 2.7, -2.02 }, L = { "C", -1.25, 2.7, -2.02 }, Pane = 0 },
			{ T = 0.57, Ease = "In", Mark = { 0, 3.8, -3.2, 0 }, R = { "C", 1.25, 4.6, -2.02 }, L = { "C", -1.25, 4.6, -2.02 }, Pane = 0.38 },
			{ T = 0.66, Ease = "Out", Pane = 1 },
			-- abre os braços em volta do tesouro... e agarra
			{ T = 0.86, Ease = "InOut", Mark = { 0, 3.4, -3.05, 0 }, Root = { 145, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", 1.95, 3.2, -1.3 }, L = { "C", -1.95, 3.2, -1.3 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 0.95, Ease = "Slam", Mark = { 0, 3.2, -2.97, 0 }, Root = { 140, 0, 0 }, R = { "I", -0.72, 0.72, 0.8 }, L = { "I", 0.72, 0.72, 0.8 }, Glory = 0 },
			{ T = 1.016, Ease = "Out", Glory = 0.9 },
			{ T = 1.135, Ease = "InOut", Mark = { 0, 3.25, -2.97, 0 }, Neck = { 20, 0, 12 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 1.3, Ease = "In", Glory = 0 },
			{ T = 1.42, Ease = "InOut", Mark = { 0, 4.1, -3.2, 0 }, Root = { 146, 0, 0 }, Neck = { 20, 0, -6 }, Item = { "C", 0, 1.1, -0.5, 0, 180, 0 }, R = { "I", -0.72, 0.72, 0.8 }, L = { "I", 0.72, 0.72, 0.8 } },
			-- (corte) já do lado de fora, virado para nós: a ponta do tesouro passa rente ao laser
			{ T = 1.42, Ease = "Hold", Mark = { 0, 4.95, -3.7, 94 }, Root = { 180, 0, 0 }, Neck = { 16, 0, 0 }, Item = { "U", 0, 2.15, -0.1, 0, 0, 180 }, R = { "I", -0.75, 0.93, 0 }, L = { "I", 0.75, 0.93, 0 } },
			{ T = 1.92, Ease = "InOut", Mark = { 0, 6, -3.7, 94 }, Neck = { 6, 0, 12 } },
			{ T = 2.14, Ease = "InOut", Mark = { 0, 5.75, -3.7, 94 }, Root = { 180, 0, 0 }, Neck = { 4, 0, 0 }, Item = { "U", 0, 2.15, -0.1, 0, 0, 180 }, R = { "I", -0.75, 0.93, 0 }, L = { "I", 0.75, 0.93, 0 }, Pane = 1 },
		},
		Beats = { { 0.24, "Hop", 0.4 }, { 0.542, "Hop", 0.6 }, { 0.74, "Heart", 0.6 }, { 0.95, "Spark", 1.2, { 0, 2.9, -1 } }, { 1.552, "Heart", 0.6 }, { 1.787, "Heart", 0.6 } },
	},
	Grab = {
		Length = 1.75,
		Keys = {
			{ T = 0.32, Ease = "In", Mark = { 0, 8.9, -3.7, 96 } },
			{ T = 0.46, Ease = "Out", Mark = { 0, 8, -3.7, 104 }, Glory = 0, Neck = { 14, 0, 0 } },
			{ T = 0.62, Ease = "Back", Mark = { 0, 8.4, -3.7, 104 }, Glory = 1, Neck = { 18, 0, 8 } },
			{ T = 0.96, Ease = "InOut", Mark = { 0, 8.35, -3.7, 92 }, Neck = { 18, 16, -8 } },
			{ T = 1.28, Ease = "InOut", Mark = { 0, 8.4, -3.7, 104 }, Neck = { 18, -16, 8 } },
			{ T = 1.44, Ease = "InOut", Mark = { 0, 7.95, -3.7, 98 }, Neck = { 4, 0, 0 } },
			{ T = 1.75, Ease = "In", Mark = { 0, 18, -3.7, 98 }, Glory = 1, Root = { 180, 0, 0 }, Item = { "U", 0, 2.15, -0.1, 0, 0, 180 }, R = { "I", -0.75, 0.93, 0 }, L = { "I", 0.75, 0.93, 0 } },
		},
		Beats = { { 0.04, "Hop", 1 }, { 0.32, "Hit", 0.3, { 0, 12.6, -3.7 } }, { 0.5, "Click", 0.6, { 0, 5, -3.7 } }, { 1.46, "Hop", 1 } },
	},
	Leave = {
		Length = 0.6,
		Keys = {
			{ T = 0.005, Ease = "Hold", Item = false, Prop = false, Line = 0, Beam = 0, Glory = 0, Pane = 0, Mark = { 0.7, -1.2, -4.3, 172 }, Root = { 4, 0, 0, 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.6, 1.2, -0.2 }, L = { "B", -1.6, 1.2, -0.2 }, RF = { "M", 0.55, 0.2, -0.3, 15 }, LF = { "M", -0.55, 0, 0.2, -10 } },
			{ T = 0.18, Ease = "In", Mark = "Home" },
			{ T = 0.28, Ease = "Out", Root = { -10, 0, 0, 0, -1, 0 }, R = { "B", 1.5, -0.4, -0.7 }, L = { "B", -1.5, -0.4, -0.7 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 } },
			{ T = 0.6, Ease = "InOut", Root = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
		},
		Beats = { { 0.18, "Step", 1 } },
	},
	Shots = {
		-- do tesouro, por baixo, num pulo até a cara dele no alçapão
		{ Phase = "Enter", From = 0, To = 0.0773, A = { Pos = { 8.4, -1.2, -2.7 }, Look = { 0, 1.9, -0.4 }, Fov = 48, Roll = 0 }, B = { Pos = { 9.2, -2.6, -4.6 }, Look = { 0, 11.7, -3.6 }, Fov = 30, Roll = 6 }, Ease = "InOut" },
		{ Phase = "Enter", From = 0.0773, To = 0.2336, A = { Pos = { 9.2, -2.6, -4.6 }, Look = { 0, 11.7, -3.6 }, Fov = 30, Roll = 6 }, B = { Pos = { 9.2, -2.6, -4.6 }, Look = { 0, 11.9, -3.6 }, Fov = 25, Roll = 3 }, Ease = "Out" },
		-- a descida inteira numa foto só: o alçapão, a corda, os lasers e a vitrine
		{ Phase = "Enter", From = 0.2336, To = 0.4731, A = { Pos = { 9.2, -3, -5 }, Look = { 0, 5, -2.6 }, Fov = 60, Roll = -4 }, B = { Pos = { 9.2, -3, -5 }, Look = { 0, 4.4, -2.5 }, Fov = 58, Roll = 0 }, Ease = "InOut" },
		-- de lado: o tesouro inteiro entre as duas colunas, ele do lado de fora, o laser embaixo
		{ Phase = "Enter", From = 0.4731, To = 1, A = { Pos = { 7.2, 1, -2.7 }, Look = { 0, 2.2, -1.9 }, Fov = 50, Roll = -2 }, B = { Pos = { 6.8, 0.9, -2.7 }, Look = { 0, 2, -2 }, Fov = 48, Roll = 1 }, Ease = "InOut" },
		{ Phase = "Last", From = 0, To = 0.1589, A = { Pos = { 6.8, 0.9, -2.7 }, Look = { 0, 2, -2 }, Fov = 48, Roll = 1 }, B = { Pos = { 6.8, 1.1, -2.8 }, Look = { 0, 2.2, -2 }, Fov = 48, Roll = 3 }, Ease = "InOut" },
		-- de trás da caixa: o vidro sobe, a cara dele entre os braços, o tesouro inteiro embaixo
		{ Phase = "Last", From = 0.1589, To = 0.5303, A = { Pos = { 0.8, 4.8, 6 }, Look = { 0, 1.9, -1.3 }, Fov = 54, Roll = -3 }, B = { Pos = { 0.3, 4.8, 5.8 }, Look = { 0, 1.85, -1.3 }, Fov = 53, Roll = 1 }, Ease = "InOut" },
		{ Phase = "Last", From = 0.5303, To = 0.6636, A = { Pos = { 0.3, 4.8, 5.8 }, Look = { 0, 1.85, -1.3 }, Fov = 53, Roll = 1 }, B = { Pos = { 0.3, 4.8, 5.6 }, Look = { 0, 2.2, -1.3 }, Fov = 46, Roll = -2 }, Ease = "InOut" },
		-- de perto: ele e o tesouro
		{ Phase = "Last", From = 0.6636, To = 1, A = { Pos = { 6.6, 1.6, -4.6 }, Look = { 0, 2.9, -3.4 }, Fov = 54, Roll = -3 }, B = { Pos = { 6, 2.6, -4.6 }, Look = { 0, 3.75, -3.5 }, Fov = 55, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0, To = 0.2, A = { Pos = { 6, 2.6, -4.6 }, Look = { 0, 3.75, -3.5 }, Fov = 55, Roll = 0 }, B = { Pos = { 6.4, 2.2, -4.6 }, Look = { 0, 7.2, -3.6 }, Fov = 60, Roll = -4 }, Ease = "InOut" },
		-- o troféu pendurado: de longe (a corda, o alçapão, a vitrine vazia) até bem perto
		{ Phase = "Grab", From = 0.2, To = 0.8229, A = { Pos = { 8.4, 1, -5.4 }, Look = { 0, 6.4, -3.3 }, Fov = 58, Roll = 5 }, B = { Pos = { 7.2, 3, -5.4 }, Look = { 0, 6, -3.6 }, Fov = 46, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.8229, To = 1, A = { Pos = { 7.2, 3, -5.4 }, Look = { 0, 6, -3.6 }, Fov = 46, Roll = 0 }, B = { Pos = { 7.4, 1.6, -5.4 }, Look = { 0, 11.6, -3.6 }, Fov = 58, Roll = -5 }, Ease = "In" },
		{ Phase = "Leave", A = { Pos = { 7.8, -1.4, -2.2 }, Look = { 0.6, -1.5, -4.4 }, Fov = 56, Roll = 2 }, B = { Pos = { 7.4, -1.2, -2.2 }, Look = { 0.6, -1.6, -4.4 }, Fov = 54, Roll = 0 }, Ease = "Out" },
	},
}

return Acts
