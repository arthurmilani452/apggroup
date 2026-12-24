--[[
	RobItemsBig: o roubo dos itens das lojas grandes (o item na caixa de vidro), um jeito por raridade: Smash (Comum), Cut (Raro), Swap (Épico) e
	Rope (Lendário). O formato e o quadro estão no Shared/RobItems e no Shared/RobActs. Puro.
]]

local Acts: { [string]: any } = {}

---------------------------------------------------------------------
-- Comum (1,5 s): o soco. A câmera está dentro da vitrine, do lado do item: a cara do ladrão sobe por trás do vidro, ele dá uma batidinha que só
-- trinca, arma o braço lá atrás e na segunda o punho atravessa: o vidro estoura em câmera lenta. Ele agarra o item no meio dos cacos, salta para
-- a rua, cai de joelho com o item na palma da mão e levanta o troféu
---------------------------------------------------------------------

Acts.Smash = {
	Style = "Smash",
	Carry = 2.5,
	Case = { 1.9, 5.2 },
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 5 },
	Break = { -0.4, 3.4, 1, 0.07, 0.5, 0.12 },
	Mouth = { -0.4, 3.4, -1.9, 180, 1.1 }, -- o farelo de vidro cai para dentro
	Kick = 2,
	Lights = {
		{ -1, 7.8, 4, 16, 3.4, 255, 236, 206, false, "Leave" }, -- por cima da câmera: o rosto (longe do vidro, senão ele acende e tapa tudo)
		{ -1.7, 3.4, 1.8, 5.5, 1.5, 255, 232, 196, false, "Leave" }, -- do lado da câmera: o item
		{ 2.2, 0.4, -12, 12, 2.2, 255, 240, 214, "Grab", false }, -- de frente: o troféu
	},
	Money = { Glass = 26 },
	VFX = { Hit = "Vidro_Trinca", Burst = "Vidro_Estouro" },
	Sounds = {
		Burst = { { "Glass_Break", 1, 1 }, { "Hit_Soco", 0.9, 0.7 }, { "Throw", 0.6, 0.5 } },
		Hit = { { "Glass_Crack", 1, 1 }, { "Hit_Soco", 0.8, 0.95 } },
		Click = { { "Tchaching", 0.5, 1.2 } },
	},
	Enter = { -- pula na beirada do pedestal e se segura na coluna: a cara sobe por trás do vidro
		Length = 0.52,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.75, 0 }, Waist = { -20, 0, 0 }, Neck = { 18, 0, 0 }, R = { "B", 1.4, -0.8, 0.7 }, L = { "B", -1.4, -0.8, 0.7 } },
			{ T = 0.36, Ease = "Out", Arc = 0.8, Mark = { 0.1, 0, -3.1, 180 }, Root = { -8, 0, 0, 0, -0.5, 0.1 }, Waist = { -8, -6, 0 }, Neck = { 10, 6, 0 }, L = { "C", 1.95, 3.0, -2.15 }, R = { "B", 1.5, 1.3, 0.1 },
				RF = { "M", 0.72, 0, -0.72 }, LF = { "M", -0.72, 0, -0.72 } },
			{ T = 0.43, Ease = "Out", Root = { -10, 0, 0, 0, -1.1, 0.1 } },
			{ T = 0.52, Ease = "InOut", Root = { -8, -4, 0, 0, -0.8, 0.05 }, Waist = { -8, -10, 0 }, Neck = { 6, 14, 0 }, R = { "B", 1.25, 1.05, -0.35 }, L = { "C", 1.95, 3.0, -2.15 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
		},
		Beats = { { 0.12, "Hop", 0.8 }, { 0.36, "Step", 0.9 } },
	},
	Last = {
		Length = 0.98,
		Keys = {
			-- toc! a batidinha
			{ T = 0.14, Ease = "InOut", Root = { -6, -8, 2, 0, -0.8, 0.1 }, Waist = { -6, -20, 0 }, Neck = { 6, 26, -8 }, R = { "B", 1.3, 1.1, -0.2 } },
			{ T = 0.22, Ease = "Slam", Root = { -11, 6, 0, 0, -0.82, -0.05 }, Waist = { -8, 14, 0 }, Neck = { 8, -18, -4 }, R = { "C", -0.4, 3.4, -2.02 } },
			{ T = 0.23, Ease = "Hold", Web = 0.02 },
			{ T = 0.28, Ease = "Out", Web = 0.27 },
			{ T = 0.33, Ease = "Out", Root = { -8, 4, 0, 0, -0.8, 0 }, Waist = { -6, 8, 0 }, Neck = { 6, -10, 8 }, R = { "B", 1.0, 0.8, -1.0 } },
			-- arma o braço, olhando para o ponto
			{ T = 0.68, Ease = "InOut", Root = { 5, -20, 0, 0, -0.75, 0.3 }, Waist = { 4, -38, 0 }, Neck = { 0, 56, 0 }, R = { "C", -1.2, 4.3, -3.5 }, Web = 0.34 },
			{ T = 0.84, Ease = "Linear", Root = { 7, -23, 1, 0, -0.77, 0.38 }, Waist = { 5, -43, 0 }, Neck = { 0, 64, 0 }, R = { "C", -1.25, 4.4, -3.62 }, Web = 0.4 },
			{ T = 0.98, Ease = "Slam", Root = { -10, 14, 0, 0, -0.75, -0.1 }, Waist = { -8, 32, 0 }, Neck = { 4, -44, 0 }, R = { "C", -0.4, 3.4, -1.95 }, L = { "C", 1.95, 3.0, -2.15 }, Mark = { 0.1, 0, -3.1, 180 },
				RF = { "M", 0.72, 0, -0.72 }, LF = { "M", -0.72, 0, -0.72 }, Web = 0.45 },
		},
		Beats = { { 0.22, "Hit", 0.6, { -0.4, 3.4, -1.9 } }, { 0.98, "Burst", 1.2, { -0.4, 3.4, -1.9 } } },
	},
	Grab = {
		Length = 2.12,
		Keys = {
			-- o punho atravessa e continua, devagar, no meio dos cacos
			{ T = 0.07, Ease = "Out", Root = { -8, 20, 0, 0, -0.7, -0.25 }, Waist = { -6, 40, 0 }, Neck = { 12, -56, 0 }, R = { "C", -0.4, 3.3, -0.9 } },
			{ T = 0.48, Ease = "Linear", Root = { -10, 21, 2, 0, -0.74, -0.33 }, Waist = { -8, 40, 0 }, Neck = { 16, -56, -6 }, R = { "C", -0.42, 3.15, -0.7 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			-- agarra com as duas
			{ T = 0.64, Ease = "InOut", Root = { -34, 0, 0, 0, -1.15, -0.6 }, Waist = { -28, 0, 0 }, Neck = { 54, 0, 8 }, R = { "I", 0.9, 0.5, 0.4 }, L = { "I", -0.9, 0.5, 0.4 } },
			{ T = 0.68, Ease = "Hold", Item = { "C", 0, 0.3, 0, 0, 180, 0 }, Mark = { 0.1, 0, -3.1, 180 } },
			{ T = 0.86, Ease = "InOut", Root = { 4, 0, 0, 0, -0.5, 0.2 }, Waist = { 2, 0, 0 }, Neck = { 0, 6, 8 }, Item = { "B", 0, -1.7, -1.4 }, Fit = 1, R = { "I", 1, 0.45, 0 }, L = { "I", -1, 0.45, 0 }, Mark = { 0, 0, -3.3, 180 } },
			-- (corte) já no ar, de frente para a câmera, com o item na palma da mão
			{ T = 0.865, Ease = "Hold", Mark = { 0, 0.9, -4.2, 0 }, Root = { 10, 0, 8, 0, 0, 0 }, Waist = { 8, 0, 6 }, Neck = { -4, 0, -8 }, Item = { "B", -1.75, 0.95, -0.4 }, L = { "I", 0, -0.02, 0 }, R = { "B", 1.6, 1.4, 0.2 },
				RF = { "M", 0.7, 0.9, 0.5, 30 }, LF = { "M", -0.6, 0.3, -0.3, 10 } },
			{ T = 1.15, Ease = "In", Arc = 0.35, Mark = { 0, -4, -7, 0 }, Root = { -12, 0, 0, 0, -1.1, 0 }, Waist = { -16, -6, 0 }, Neck = { 24, 6, 0 }, Item = { "B", -1.75, 0.95, -0.4, 28, 0, 0 }, R = { "M", 1.0, 0.9, -1.3 },
				RF = { "M", 0.8, 0, -0.9 }, LF = { "M", -0.7, 0.1, 0.7, -20 } },
			{ T = 1.22, Ease = "Out", Root = { -20, 0, 0, 0, -1.7, 0 }, Waist = { -20, -8, 0 }, Neck = { 38, 8, 0 }, Item = { "B", -1.75, 0.95, -0.5, 40, 0, 0 }, R = { "M", 0.95, 0.2, -1.45 }, LF = { "M", -0.7, 0.3, 1.1, -55 } },
			{ T = 1.38, Ease = "Linear", Root = { -19, 0, 0, 0, -1.66, 0 }, Neck = { 38, 8, 6 }, Glory = 0, R = { "M", 0.95, 0.2, -1.45 }, LF = { "M", -0.7, 0.3, 1.1, -55 }, RF = { "M", 0.8, 0, -0.9 } },
			-- o troféu
			{ T = 1.66, Ease = "Back", Mark = { 0, -4, -7, 0 }, Root = { 5, 0, 0, 0, 0, 0 }, Waist = { 8, 0, 0 }, Neck = { 0, 0, 0 }, Item = { "B", 0, 2.1, -0.5 }, R = { "I", 0.95, 0.14, 0 }, L = { "I", -0.95, 0.14, 0 }, Glory = 1,
				RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 } },
			{ T = 1.88, Ease = "InOut", Neck = { 0, 12, 10 }, Item = { "B", 0, 2.32, -0.5, 0, 16, -6 }, Root = { 3, 0, 3, 0, 0, 0 } },
			{ T = 2.12, Ease = "InOut", Mark = { 0, -4, -7, 0 }, Neck = { 0, -10, -8 }, Item = { "B", 0, 2.1, -0.5, 0, -14, 6 }, Root = { 5, 0, -3, 0, 0, 0 }, RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 }, Glory = 1 },
		},
		Beats = { { 0.66, "Click", 0.8, { 0, 2, -0.5 } }, { 1.16, "Step", 1.6 } },
	},
	Leave = { -- joga nas costas
		Length = 0.4,
		Keys = {
			{ T = 0.1, Ease = "In", Glory = 0 },
			{ T = 0.14, Ease = "In", Item = { "B", 0, 1.6, 0.9 }, Fit = 1.5, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 } },
			{ T = 0.16, Ease = "Hold", Item = false },
			{ T = 0.32, Ease = "InOut", Arc = 0.4, Mark = "Home", R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.32, "Step", 0.6 } },
	},
	Shots = {
		-- de dentro da vitrine, no canto de cima, do lado do item (Turn = 0: ali sempre cabe)
		{ Phase = "Enter", A = { Pos = { -1.6, 4.1, 1.65 }, Look = { 0.8, 2.2, -2.3 }, Fov = 60, Roll = -5 }, B = { Pos = { -1.5, 4.2, 1.6 }, Look = { 0.3, 3.15, -2.6 }, Fov = 57, Roll = -1 }, Ease = "Out", Turn = 0 },
		{ Phase = "Last", A = { Pos = { -1.5, 4.2, 1.6 }, Look = { 0.3, 3.15, -2.6 }, Fov = 57, Roll = -1 }, B = { Pos = { -1.35, 4.15, 1.3 }, Look = { 0.2, 3.3, -2.6 }, Fov = 53, Roll = 3 }, Ease = "InOut", Turn = 0 },
		-- o estouro em câmera lenta: os cacos vêm para a câmera, que recua e tomba; ele agarra o item e puxa para fora
		{ Phase = "Grab", From = 0, To = 0.23, A = { Pos = { -1.35, 4.15, 1.3 }, Look = { 0.2, 3.3, -2.6 }, Fov = 58, Roll = 4 }, B = { Pos = { -1.55, 4.15, 1.65 }, Look = { 0.2, 3.1, -2.4 }, Fov = 61, Roll = -5 }, Ease = "Out", Turn = 0 },
		{ Phase = "Grab", From = 0.23, To = 0.406, A = { Pos = { -1.55, 4.15, 1.65 }, Look = { 0.2, 3.1, -2.4 }, Fov = 61, Roll = -5 }, B = { Pos = { -1.4, 4.1, 1.5 }, Look = { 0.1, 3.0, -3.2 }, Fov = 54, Roll = 2 }, Ease = "InOut", Turn = 0 },
		-- ele pula na direção da câmera e cai de joelho
		{ Phase = "Grab", From = 0.406, To = 0.65, A = { Pos = { 2.4, -2.5, -13.4 }, Look = { 0, 3.6, -4.6 }, Fov = 52, Roll = 7 }, B = { Pos = { 2.2, -2.6, -13.2 }, Look = { -0.3, -1.75, -7.1 }, Fov = 57, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.65, To = 0.79, A = { Pos = { 2.2, -2.6, -13.2 }, Look = { -0.3, -1.75, -7.1 }, Fov = 57, Roll = 2 }, B = { Pos = { 1.8, -1.5, -15.4 }, Look = { 0, 1.5, -7 }, Fov = 56, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.79, To = 1, A = { Pos = { 1.8, -1.5, -15.4 }, Look = { 0, 1.5, -7 }, Fov = 56, Roll = 0 }, B = { Pos = { 1.4, -1.2, -15.0 }, Look = { 0, 1.55, -7 }, Fov = 54, Roll = -1 }, Ease = "Linear" },
		{ Phase = "Leave", A = { Pos = { 4.2, 1.2, -14.2 }, Look = { 0.2, 0.2, -6.6 }, Fov = 60 }, B = { Pos = { 5.0, 1.9, -14.6 }, Look = { 0.4, -1.3, -5.6 }, Fov = 60 } },
	},
}

---------------------------------------------------------------------
-- Raro (2,5 s): o vidraceiro. Olha para os lados, sobe na beirada, gruda a ventosa, corta uma rodela no vidro com o dedo de maçarico, puxa...
-- POP! Enfia a cara e o braço pelo buraco, tira o item e serve para a câmera: a rodela de vidro virou bandeja
---------------------------------------------------------------------

Acts.Cut = {
	Style = "Cut",
	Carry = 2.3,
	Case = { 1.9, 5.2 },
	Prop = "Ventosa",
	Cut = { 0, 3.2, -1.94, 1.3 },
	CutGlass = true,
	CutColor = { 120, 236, 255 },
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 5 },
	Mouth = { 0, 3.2, -2, 0, 0.9 },
	Kick = 1.8,
	Lights = {
		{ -2.8, 4.1, -0.5, 12, 2, 255, 238, 210, false, "Leave" }, -- do lado de cá do vidro: o rosto e o item
		{ 4.6, 4.2, -2.6, 11, 1.6, 255, 236, 206, "Last", "Leave" }, -- do lado: a puxada
		{ 1.6, 1.8, -13, 14, 2.1, 255, 240, 214, "Grab", false }, -- de frente: a bandeja
	},
	Money = { Glass = 12 },
	Sounds = {
		Hit = { { "Hit_Chinelo", 1, 0.7 }, { "Slip", 0.3, 1.8 } },
		Spark = { { "Glass_Cut", 0.7, 1 } },
		Burst = { { "Glass_Pop", 1, 1 }, { "Hit_Chinelo", 0.8, 1.5 } },
		Click = { { "Grab_Raro", 0.8, 1 } },
	},
	Enter = { -- espia, pula na beirada do pedestal, segura na coluna e PLAFT: a ventosa no meio do vidro
		Length = 0.82,
		Keys = {
			{ T = 0, Prop = { "R", 0, 0, -0.8, 90, 180, 0, 0.74 } },
			{ T = 0.14, Ease = "Out", Mark = "Home", Root = { -8, 0, 0, 0, -0.9, 0 }, Waist = { -18, -18, 0 }, Neck = { 12, -56, 0 }, R = { "B", 1.3, 0, -1.1 }, L = { "B", -1.2, -0.6, -0.9 } },
			{ T = 0.42, Ease = "Out", Arc = 0.7, Mark = { 0.3, 0, -3.65, 180 }, Root = { -8, 0, 0, 0, -1.25, 0 }, Waist = { -10, -14, 0 }, Neck = { 6, -46, 0 }, R = { "B", 1.45, -0.7, 0.5 }, L = { "C", 1.95, 3.1, -2.15 },
				RF = { "M", 0.75, 0, -1.4 }, LF = { "M", -0.75, 0, -1.4 } },
			{ T = 0.44, Ease = "Hold", Fit = 0.8, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 0.54, Ease = "Out", Root = { 6, -8, 0, -0.2, -0.7, 0.1 }, Waist = { 8, -40, 0 }, Neck = { 0, 42, 0 }, R = { "B", 1.5, 1.1, 0.8 } },
			{ T = 0.64, Ease = "Slam", Root = { -10, 10, 0, -0.3, -0.75, -0.2 }, Waist = { -10, 22, 0 }, Neck = { 10, -26, 6 }, R = { "C", 0, 3.2, -2.75 }, Prop = { "R", 0, 0, -0.8, 90, 180, 0, 0.74 } },
			{ T = 0.645, Ease = "Hold", Prop = { "C", 0, 3.2, -1.95, -90, 0, 0, 0.74 } },
			{ T = 0.7, Ease = "Out", Root = { -6, 8, 0, -0.3, -0.7, 0 }, Waist = { -6, 18, 0 } },
			{ T = 0.82, Ease = "InOut", Root = { -6, 8, 5, -0.4, -0.7, 0 }, Waist = { -6, 10, 3 }, Neck = { 6, -16, -4 }, R = { "O", 0, 0.05, -0.3 }, L = { "C", 1.95, 3.1, -2.15 } },
		},
		Beats = { { 0.14, "Hop", 1 }, { 0.42, "Step", 0.8 }, { 0.64, "Hit", 0.5, { 0, 3.2, -1.95 } } },
	},
	Work = { -- a volta inteira: o corpo todo vai com a mão, a cara dentro do círculo
		Length = 0.96,
		Keys = {
			{ T = 0.24, Ease = "InOut", Root = { -9, -9, -8, 0.21, -0.82, -0.17 }, Waist = { -16, -4, -6 }, Neck = { 8, 8, 10 }, R = { "O", 0, 0, -0.3 } },
			{ T = 0.48, Ease = "InOut", Root = { -12, 8, 0, -0.1, -1.0, 0 }, Waist = { -14, 12, 0 }, Neck = { 18, -18, 4 }, R = { "O", 0, 0, -0.3 } },
			{ T = 0.72, Ease = "InOut", Root = { -8, 26, 4, 0, -0.75, -0.2 }, Waist = { -10, 30, 2 }, Neck = { 8, -44, -6 }, R = { "O", 0, 0, -0.3 } },
			{ T = 0.96, Ease = "InOut", Root = { -6, 8, 5, -0.4, -0.7, 0 }, Waist = { -6, 10, 3 }, Neck = { 6, -16, -4 }, R = { "O", 0, 0.05, -0.3 } },
		},
		Beats = { { 0.05, "Spark", 0.7 }, { 0.28, "Spark", 0.7 }, { 0.5, "Spark", 0.7 }, { 0.74, "Spark", 0.7 }, { 0.93, "Spark", 1 } },
	},
	Last = { -- as duas mãos na alça e o pé no vidro: a primeira puxada não vai; a segunda, com o corpo todo... POP
		Length = 0.72,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = { 0, 0, -3.7, 180 }, Root = { 0, 0, 0, 0, -1.0, 0 }, Waist = { -4, 0, 0 }, Neck = { 2, 40, 0 }, R = { "P", -0.24, 0.8, 0 }, L = { "P", 0.24, 0.8, 0 }, RF = { "C", -0.95, 1.1, -2.05, 85 } },
			{ T = 0.24, Ease = "In", Root = { 14, 0, 0, 0, -1.05, 0.15 }, Waist = { 8, 0, 0 }, Neck = { 0, 46, 0 } },
			{ T = 0.34, Ease = "Out", Root = { -6, 0, 0, 0, -1.1, 0.0 }, Waist = { -8, 0, 0 }, Neck = { 6, 54, 0 } },
			{ T = 0.42, Ease = "InOut", Root = { -8, 0, 0, 0, -1.15, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 58, 6 } },
			{ T = 0.58, Ease = "InOut", Root = { 18, 0, 3, 0, -1.15, 0.15 }, Waist = { 10, 0, 2 }, Neck = { 4, 52, -6 } },
			{ T = 0.62, Ease = "Linear", Root = { 19, 0, -3, 0, -1.15, 0.15 }, Waist = { 10, 0, -2 }, Neck = { 4, 52, 6 } },
			{ T = 0.66, Ease = "Linear", Root = { 20, 0, 3, 0, -1.15, 0.15 }, Waist = { 10, 0, 2 }, Neck = { 4, 52, -6 } },
			{ T = 0.665, Ease = "Hold", Prop = { "C", 0, 3.2, -1.95, -90, 0, 0, 0.74 } },
			{ T = 0.72, Ease = "Slam", Root = { 30, 0, 0, 0, -0.95, 0.1 }, Waist = { 10, 0, 0 }, Neck = { -8, 48, 0 }, Prop = { "C", 0, 3.1, -2.7, -80, 0, -10, 0.74 }, R = { "P", -0.24, 0.8, 0 }, L = { "P", 0.24, 0.8, 0 },
				LF = { "M", -0.75, 0, -1.45 }, RF = { "C", -0.95, 1.1, -2.05, 85 } },
		},
		Beats = { { 0.24, "Hit", 0.2, { 0, 3.2, -1.95 } }, { 0.72, "Burst", 0.6, { 0, 3.2, -1.95 } } },
	},
	Grab = {
		Length = 1.75,
		Keys = {
			-- o tranco: o corpo todo para trás, a rodela na mão, quase cai
			{ T = 0.09, Ease = "Out", Root = { 42, 0, 0, 0, -0.75, 0 }, Waist = { 8, 0, 0 }, Neck = { -24, 48, 0 }, Prop = { "C", 0.1, 2.75, -3.5, -62, 0, -24, 0.74 }, R = { "P", -0.24, 0.8, 0 }, L = { "P", 0.24, 0.8, 0 }, RF = { "C", -0.9, 1.7, -2.9, 40 } },
			{ T = 0.18, Ease = "InOut", Root = { 38, 0, 7, 0, -0.78, 0 }, Waist = { 6, 0, 5 }, Neck = { -20, 48, -12 }, Prop = { "C", 0.15, 2.8, -3.4, -52, 0, -34, 0.74 }, RF = { "C", -1.1, 1.9, -2.7, 50 } },
			{ T = 0.26, Ease = "InOut", Root = { 8, 0, 0, 0, -0.9, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 20, 0 }, Prop = { "C", 1.3, 3.9, -3.7, 0, 0, 0, 0.74 }, R = { "B", 1.2, 0.5, -0.9 }, L = { "B", -1.5, 0.9, -0.4 }, RF = { "M", 0.75, 0, -1.45 } },
			{ T = 0.265, Ease = "Hold", Prop = { "L", 0, 0.8, 0, 180, 0, 0, 0.74 } },
			-- a cara e o braço pelo buraco
			{ T = 0.44, Ease = "InOut", Mark = { 0.3, 0, -3.3, 180 }, Root = { -32, 4, 0, 0, -1.05, -0.25 }, Waist = { -14, 12, 0 }, Neck = { 40, -14, 0 }, R = { "I", 0.3, 0.8, 0.45 }, L = { "B", -1.75, 0.7, 0.5 }, RF = { "M", 0.75, 0, -1.05 }, LF = { "M", -0.75, 0, -1.05 } },
			{ T = 0.6, Ease = "Out", Neck = { 48, -10, 10 }, Root = { -33, 4, 0, 0, -1.05, -0.28 }, Waist = { -14, 12, 0 }, Mark = { 0.3, 0, -3.3, 180 }, L = { "B", -1.75, 0.8, 0.5 } },
			{ T = 0.605, Ease = "InOut", Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 0.8, Ease = "In", Arc = 0.75, Item = { "C", -0.3, 1.9, -3.0, 0, 180, 0 } },
			{ T = 0.8, Ease = "In", Mark = { 0.1, 0, -3.65, 180 }, Root = { 6, 0, 0, 0, -0.6, 0.1 }, Waist = { 0, 0, 0 }, Neck = { 6, 0, 0 }, Fit = 1, R = { "I", 0.5, 0.75, -0.2 }, L = { "B", -1.8, 0.6, -0.2 } },
			-- pula virando para a rua; o item já vai para a bandeja
			{ T = 0.93, Ease = "Linear", Arc = 0.5, Mark = { 0, -1.2, -5.0, 90 }, Item = { "P", 0, -0.3, 0, 180, 60, 0 }, R = { "B", 1.2, 0.4, -0.9 }, RF = { "M", 0.4, 0.5, -0.3, 20 }, LF = { "M", -0.4, 0.5, -0.3, 20 } },
			{ T = 1.07, Ease = "In", Mark = { 0, -4, -6.2, 0 }, Root = { -4, 0, 0, 0, -0.8, 0 }, Waist = { -12, 0, 0 }, Neck = { 14, 0, 0 }, Item = { "P", 0, -0.05, 0, 180, 30, 0 }, L = { "B", -1.9, -0.7, -0.7 }, R = { "B", 1.5, 0.3, -0.4 },
				RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 } },
			-- o item quica na bandeja e ele apara
			{ T = 1.17, Ease = "Out", Item = { "P", 0, -0.7, 0, 180, 10, 6 }, Root = { 0, 0, 2, 0, -0.35, 0 }, Waist = { -4, 8, 0 }, Neck = { 8, 14, 0 }, L = { "B", -1.95, -0.6, -0.75 } },
			{ T = 1.27, Ease = "In", Item = { "P", 0, -0.05, 0, 180, 0, 0 }, Root = { 0, 0, 0, 0, -0.1, 0 }, L = { "B", -1.95, -0.35, -0.7 } },
			{ T = 1.28, Ease = "Hold", Glory = 0 },
			{ T = 1.32, Ease = "Out", L = { "B", -1.95, -0.65, -0.7 }, Root = { 0, 0, 3, 0, -0.25, 0 } },
			-- "está servido"
			{ T = 1.47, Ease = "Back", L = { "B", -1.95, -0.3, -0.7 }, Root = { 2, -8, -4, 0.1, 0, 0 }, Waist = { 4, -8, -2 }, Neck = { 0, 14, 8 }, R = { "B", 0.7, -0.75, -0.95 }, Glory = 1 },
			{ T = 1.75, Ease = "InOut", L = { "B", -1.95, -0.25, -0.7 }, Root = { -5, -8, -4, 0.1, -0.05, 0 }, Waist = { -10, -8, -2 }, Neck = { 8, 14, 12 }, Mark = { 0, -4, -6.2, 0 }, R = { "B", 0.35, -0.65, -0.95 }, RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 }, Glory = 1 },
		},
		Beats = { { 0.5, "Click", 0.8, { 0, 2.4, -0.8 } }, { 1.07, "Step", 1 }, { 1.27, "Hit", 0.12, { -1.9, 0.2, -6.9 } } },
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
		{ Phase = "Enter", From = 0.54, To = 1, A = { Pos = { -1.0, 4.9, 4.8 }, Look = { 0.1, 2.7, -2.2 }, Fov = 49, Roll = 4 }, B = { Pos = { -0.8, 4.8, 4.3 }, Look = { 0.1, 2.95, -2.2 }, Fov = 51, Roll = 0 }, Ease = "Out", Turn = 15 },
		{ Phase = "Work", A = { Pos = { -0.8, 4.8, 4.3 }, Look = { 0.1, 2.95, -2.2 }, Fov = 51, Roll = 0 }, B = { Pos = { -0.3, 4.6, 3.0 }, Look = { 0.05, 3.15, -2.2 }, Fov = 52, Roll = -3 }, Ease = "InOut", Turn = 15 },
		-- do lado: a puxada, com a cara virada para nós
		{ Phase = "Last", A = { Pos = { 5.6, 3.1, -1.9 }, Look = { 0, 3.2, -2.9 }, Fov = 56, Roll = 2 }, B = { Pos = { 5.2, 3.1, -2.2 }, Look = { 0, 3.1, -3.3 }, Fov = 50, Roll = -2 }, Ease = "In" },
		{ Phase = "Grab", From = 0, To = 0.15, A = { Pos = { 5.2, 3.1, -2.2 }, Look = { 0, 3.1, -3.5 }, Fov = 52, Roll = -2 }, B = { Pos = { 6.0, 3.2, -2.5 }, Look = { 0, 3.0, -4.0 }, Fov = 56, Roll = 3 }, Ease = "Out" },
		-- de dentro outra vez: a cara dele entra pelo buraco
		{ Phase = "Grab", From = 0.15, To = 0.451, A = { Pos = { -0.8, 4.6, 3.8 }, Look = { 0.1, 2.9, -2.0 }, Fov = 50, Roll = -3 }, B = { Pos = { -0.6, 4.3, 3.2 }, Look = { 0.1, 2.75, -1.8 }, Fov = 50, Roll = 1 }, Ease = "Out", Turn = 15 },
		-- da rua: pula, cai e serve
		{ Phase = "Grab", From = 0.451, To = 0.617, A = { Pos = { 2.3, -0.8, -13.6 }, Look = { 0.1, 1.5, -4.4 }, Fov = 58, Roll = 5 }, B = { Pos = { 1.6, -1.2, -13.2 }, Look = { -0.5, -0.5, -6.2 }, Fov = 54, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.617, To = 1, A = { Pos = { 1.6, -1.2, -13.2 }, Look = { -0.5, -0.5, -6.2 }, Fov = 54, Roll = 2 }, B = { Pos = { 0.6, -0.5, -12.2 }, Look = { -0.9, 0.5, -6.2 }, Fov = 51, Roll = 0 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 4.5, 1.2, -12.5 }, Look = { 0.3, -1.4, -5 }, Fov = 56 }, B = { Pos = { 5.2, 1.8, -13.5 }, Look = { 0.5, -1.4, -4.6 }, Fov = 60 } },
	},
}

---------------------------------------------------------------------
-- Épico (4 s): a troca do explorador. Mostra o saco de areia, sobe na beirada, levanta o vidro, sente o peso, os dedos coçando... e troca num
-- piscar. Congela. Nada. Enxuga a testa... CLANC: o saco afunda, tudo fica vermelho e ele foge correndo com o item na cabeça
---------------------------------------------------------------------

Acts.Swap = {
	Style = "Swap",
	Carry = 2.2,
	Case = { 1.9, 5.2 },
	Prop = "SacoAreia",
	Pane = { 0, 0.05, -1.9, 3.56, 5.1, 4.9 },
	Kick = 1.6,
	Lights = {
		{ -2.8, 4.1, -0.5, 12, 1.9, 255, 236, 204, false, "Grab" }, -- o rosto e o item, do lado de cá do vidro
		{ 5.6, 1.6, -8, 11, 1.8, 255, 238, 210, "Enter", "Work" }, -- mostrando o saco
		{ 4.6, 4.2, -2.6, 10, 1.4, 255, 236, 206, "Work", "Last" }, -- de lado
		{ 0, 1.6, -0.5, 6, 1.1, 255, 206, 110, "Work", "Grab" }, -- o brilho do tesouro na cara dele
		{ 1.4, 1.9, 3.2, 5.5, 1.3, 255, 238, 214, "Enter", "Grab" }, -- a frente do item, do lado da câmera
		{ -2.6, 4.4, 1.2, 14, 1.5, 255, 44, 40, "Grab", false, 3 }, -- o alarme
		{ 5.4, 3.4, -5.6, 11, 1, 255, 44, 40, "Grab", false, 3 },
		{ -1.6, 1.8, -13.6, 15, 3, 255, 240, 214, "Grab", false }, -- de frente: a fuga
	},
	Sounds = {
		Hop = { { "Pistons", 0.5, 1.6 }, { "Throw", 0.6, 0.9 } }, -- o vidro sobe
		Click = { { "Throw", 0.8, 1.4 }, { "Grab_Epico", 0.8, 1 } }, -- a troca
		Hit = { { "Gaveta", 1, 0.6 }, { "Hit_PeDeCabra", 0.6, 0.6 } }, -- CLANC
	},
	Enter = {
		Length = 1.15,
		Keys = {
			{ T = 0, Prop = { "R", 0, -1.1, 0, 0, 0, 0, 0.8 } },
			-- mostra o saco para nós: joga para cima e pega, do tamanho do item que está ali do lado
			{ T = 0.1, Ease = "Out", Mark = { 1, -4, -4.9, 252 }, Root = { -2, 0, 0, 0, -0.35, 0 }, Waist = { -4, 12, 0 }, Neck = { 2, 18, 6 }, R = { "B", 1.25, 0.7, -0.95 }, L = { "B", -1.55, -0.75, -0.25 }, RF = { "M", 0.6, 0, 0.1 }, LF = { "M", -0.6, 0, -0.1 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.8 } },
			{ T = 0.2, Ease = "Out", Root = { 0, 0, 0, 0, -0.15, 0 }, Neck = { 10, 24, 10 }, R = { "B", 1.25, 0.8, -0.95 }, Prop = { "R", 0, 0.85, 0, 0, 90, 20, 0.8 } },
			{ T = 0.31, Ease = "In", Mark = { 1, -4, -4.9, 252 }, Root = { -6, 0, 0, 0, -0.55, 0 }, Waist = { -4, 12, 0 }, Neck = { -4, 18, -4 }, R = { "B", 1.25, 0.5, -0.95 }, L = { "B", -1.55, -0.75, -0.25 }, Prop = { "R", 0, 0.12, 0, 0, 180, 0, 0.8 } },
			{ T = 0.48, Ease = "In", Mark = { 0.6, -4, -4.3, 184 }, Root = { -14, 0, 0, 0, -0.9, 0 }, Waist = { -14, 0, 0 }, Neck = { 14, 0, 0 }, L = { "B", -1.3, -0.4, -0.9 }, R = { "B", 1.4, -0.3, -0.5 } },
			{ T = 0.48, Ease = "Hold", Fit = 0.8, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			-- na beirada, colado no vidro
			{ T = 0.68, Ease = "Out", Arc = 0.7, Mark = { 0.1, 0, -2.75, 180 }, Root = { -4, 0, 0, 0, -0.75, 0 }, Waist = { -2, 0, 0 }, Neck = { 6, 0, 0 }, L = { "C", 1.05, 2.0, -2.2 }, R = { "B", 1.65, -0.1, -0.2 }, RF = { "M", 0.85, 0, -0.6 }, LF = { "M", -0.85, 0, -0.6 } },
			{ T = 0.78, Ease = "InOut", Root = { -8, 0, 0, 0, -1.05, 0 }, Neck = { 12, 0, 0 }, L = { "C", 1.05, 1.5, -2.2 }, Pane = 0 },
			{ T = 0.92, Ease = "In", Root = { -2, 4, -4, 0, -0.75, 0 }, Waist = { 0, 0, 0 }, Neck = { 2, 0, 0 }, L = { "C", 1.05, 3.8, -2.2 }, Pane = 0.52 },
			{ T = 1.04, Ease = "Out", Pane = 1, L = { "C", 1.25, 3.6, -1.9 } },
			{ T = 1.15, Ease = "InOut", Mark = { 0, 0, -2.6, 180 }, Root = { -16, 0, 0, 0, -1.3, 0 }, Waist = { -12, 0, 0 }, Neck = { 20, 0, 0 }, R = { "C", -1.5, 2.35, -1.3 }, L = { "C", 1.5, 2.55, -1.2 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
		},
		Beats = { { 0.31, "Step", 0.2 }, { 0.68, "Step", 0.7 }, { 0.8, "Hop", 1 } },
	},
	Work = { -- sente o peso do saco e compara com o item
		Length = 0.8,
		Keys = {
			{ T = 0.12, Ease = "In", Root = { -14, -6, -3, 0, -1.4, 0 }, Waist = { -12, -8, -3 }, Neck = { 16, -30, 0 }, R = { "C", -1.55, 2.1, -1.3 } },
			{ T = 0.24, Ease = "Out", Root = { -14, -6, -3, 0, -1.2, 0 }, R = { "C", -1.55, 2.7, -1.3 }, Prop = { "R", 0, 0.7, 0, 0, 40, 0, 0.75 } },
			{ T = 0.36, Ease = "In", Root = { -14, -6, -6, 0, -1.45, 0 }, Neck = { 20, -34, -6 }, R = { "C", -1.55, 2.05, -1.3 }, Prop = { "R", 0, 0.12, 0, 0, 80, 0, 0.75 } },
			{ T = 0.5, Ease = "InOut", Root = { -18, 4, 2, 0, -1.35, 0 }, Waist = { -14, 6, 2 }, Neck = { 30, 6, 6 }, L = { "C", 1.45, 2.25, -1.0 } },
			{ T = 0.57, Ease = "InOut", L = { "C", 1.35, 2.6, -1.05 } },
			{ T = 0.64, Ease = "InOut", L = { "C", 1.5, 2.3, -0.9 } },
			{ T = 0.71, Ease = "InOut", L = { "C", 1.35, 2.6, -1.05 } },
			{ T = 0.8, Ease = "InOut", Root = { -16, 0, 0, 0, -1.3, 0 }, Waist = { -12, 0, 0 }, Neck = { 20, 0, 0 }, R = { "C", -1.5, 2.35, -1.3 }, L = { "C", 1.5, 2.55, -1.2 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
		},
		Beats = { { 0.1, "Heart", 0.5 }, { 0.36, "Step", 0.2 }, { 0.6, "Heart", 0.5 } },
	},
	WorkB = { -- as mãos chegam perto, tremem, e ele engole em seco
		Length = 0.8,
		Keys = {
			{ T = 0.18, Ease = "InOut", Root = { -20, 0, 0, 0, -1.3, 0 }, Waist = { -14, 0, 0 }, Neck = { 28, 0, 0 }, R = { "C", -1.15, 2.35, -1.2 }, L = { "C", 1.15, 2.45, -1.0 } },
			{ T = 0.25, Ease = "Linear", R = { "C", -1.05, 2.5, -1.2 }, L = { "C", 1.2, 2.3, -1.0 } },
			{ T = 0.32, Ease = "Linear", R = { "C", -1.2, 2.3, -1.2 }, L = { "C", 1.05, 2.5, -1.0 } },
			{ T = 0.39, Ease = "Linear", R = { "C", -1.05, 2.5, -1.2 }, L = { "C", 1.2, 2.3, -1.0 } },
			{ T = 0.46, Ease = "Linear", R = { "C", -1.15, 2.35, -1.2 }, L = { "C", 1.1, 2.45, -1.0 }, Root = { -20, 0, 0, 0, -1.3, 0 } },
			{ T = 0.58, Ease = "Out", Root = { -12, 0, 0, 0, -1.2, 0 }, Waist = { -8, 8, 0 }, Neck = { 8, 42, 6 }, R = { "C", -1.4, 2.6, -1.6 }, L = { "C", 1.4, 2.5, -1.5 } },
			{ T = 0.7, Ease = "InOut", Neck = { 4, 42, 10 }, Root = { -12, 0, 0, 0, -1.3, 0 }, Waist = { -8, 8, 0 } },
			{ T = 0.8, Ease = "InOut", Root = { -16, 0, 0, 0, -1.3, 0 }, Waist = { -12, 0, 0 }, Neck = { 20, 0, 0 }, R = { "C", -1.5, 2.35, -1.3 }, L = { "C", 1.5, 2.55, -1.2 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
		},
		Beats = { { 0.08, "Heart", 0.5 }, { 0.38, "Heart", 0.5 }, { 0.66, "Heart", 0.5 } },
	},
	Last = { -- arma o bote... troca num piscar... congela... e respira
		Length = 1.3,
		Keys = {
			{ T = 0.16, Ease = "Out", Root = { 2, 0, 0, 0, -1.25, 0.15 }, Waist = { 0, 0, 0 }, Neck = { 4, 0, 0 }, R = { "C", -1.7, 2.75, -2.1 }, L = { "C", 1.7, 2.85, -2.0 } },
			{ T = 0.3, Ease = "InOut", Mark = { 0, 0, -2.6, 180 }, Fit = 0.8, Root = { 4, 0, 0, 0, -1.35, 0.2 }, R = { "C", -1.75, 2.8, -2.2 }, L = { "C", 1.75, 2.9, -2.1 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 }, Prop = { "R", 0, 0.12, 0, 0, 0, 0, 0.75 } },
			{ T = 0.4, Ease = "Slam", Mark = { -0.65, 0, -2.6, 180 }, Fit = 1, Root = { -18, 8, 0, 0, -1.3, 0 }, Waist = { -8, 8, 0 }, Neck = { 20, -10, 0 }, R = { "C", -0.85, 1.55, -1.0 }, Prop = { "C", -0.25, 0.02, -0.6, 0, 20, 0, 0.85 }, Item = { "C", 0.85, 1.3, -2.1, 0, 192, 0 }, L = { "I", -0.2, 0.1, 0.5 } },
			-- congelado: só a cabeça mexe
			{ T = 0.5, Ease = "Out", Root = { -16, 6, 0, 0, -1.25, 0 }, R = { "C", -1.35, 2.2, -1.2 } },
			{ T = 0.64, Ease = "InOut", Neck = { 22, 6, 10 } },
			{ T = 0.78, Ease = "InOut", Neck = { 22, -14, -10 }, R = { "C", -1.35, 2.25, -1.2 }, Root = { -16, 6, 0, 0, -1.25, 0 }, Waist = { -8, 8, 0 } },
			-- "ufa": olha para nós e enxuga a testa
			{ T = 0.93, Ease = "InOut", Root = { -4, 6, 0, 0, -1.3, 0 }, Waist = { -2, 6, 0 }, Neck = { 4, -10, 0 }, R = { "B", 0.95, 1.75, -0.55 } },
			{ T = 1.07, Ease = "InOut", Root = { -2, 6, 2, 0, -1.4, 0 }, Neck = { 0, -10, 10 }, R = { "B", 0.72, 1.9, -0.5 } },
			{ T = 1.2, Ease = "Out", R = { "B", 1.6, 1.1, -0.5 }, Neck = { 2, -10, 6 }, Prop = { "C", -0.25, 0.02, -0.6, 0, 20, 0, 0.85 } },
			{ T = 1.3, Ease = "Slam", Mark = { -0.65, 0, -2.6, 180 }, Prop = { "C", -0.25, -0.5, -0.6, 0, 20, 0, 0.85 }, Item = { "C", 0.85, 1.3, -2.1, 0, 192, 0 }, L = { "I", -0.2, 0.1, 0.5 }, Root = { -2, 6, 2, 0, -1.4, 0 }, Waist = { -2, 6, 0 } },
		},
		Beats = { { 0.16, "Heart", 0.6 }, { 0.4, "Click", 1, { 0.85, 1.9, -1.6 } }, { 0.64, "Heart", 0.6 }, { 1.05, "Tune", 1 }, { 1.3, "Hit", 0.35, { 0, -0.2, -2.4 } } },
	},
	Grab = {
		Length = 1.45,
		Keys = {
			-- o susto: olha o saco, olha para nós
			{ T = 0.08, Ease = "Out", Root = { 6, 6, 0, 0, -1.0, 0.15 }, Waist = { 4, 6, 0 }, Neck = { 14, -8, 0 }, R = { "B", 1.5, 1.45, -0.5 } },
			{ T = 0.22, Ease = "InOut", Root = { 0, 6, 0, 0, -1.15, 0.15 }, Neck = { 24, -8, 0 }, R = { "B", 1.45, 1.3, -0.6 } },
			{ T = 0.33, Ease = "InOut", Neck = { 0, -6, 12 }, R = { "B", 1.45, 0.6, -0.9 } },
			{ T = 0.42, Ease = "InOut", Root = { 0, 6, 0, 0, -1.2, 0.15 }, Waist = { 4, 6, 0 }, Neck = { 0, -6, 14 } },
			{ T = 0.5, Ease = "InOut", Mark = { -0.65, 0, -2.6, 180 }, Root = { -10, 4, 0, 0, -1.35, 0 }, Waist = { 0, 0, 0 }, Neck = { 10, 0, 0 }, Item = { "C", 0.85, 1.3, -2.1, 0, 192, 0 }, L = { "I", -0.2, 0.1, 0.5 } },
			-- salta de costas, com o item indo para cima da cabeça
			{ T = 0.66, Ease = "Linear", Arc = 0.5, Mark = { -0.3, -1.8, -4.8, 180 }, Root = { 8, 0, 0, 0, -0.2, 0 }, Neck = { 4, 0, 0 }, Item = { "B", 0, 2.25, 0 }, R = { "I", 0.85, 0.04, 0 }, L = { "I", -0.85, 0.04, 0 }, RF = { "M", 0.55, 0.7, -0.6, 20 }, LF = { "M", -0.55, 0.5, 0.3, -20 } },
			-- (corte) já no chão, virado para a rua
			{ T = 0.66, Ease = "Hold", Mark = { 0, -4, -4.5, 0 }, Root = { -8, 0, 0, 0, -0.95, 0 }, Neck = { 8, 0, 0 }, RF = { "M", 0.65, 0, -0.2 }, LF = { "M", -0.65, 0, 0.2 }, Glory = 0 },
			-- corre com os joelhos lá em cima, olhando para os dois lados
			{ T = 0.78, Ease = "Out", Root = { -12, 8, 5, 0, 0, 0 }, Neck = { 6, 24, -4 }, RF = { "M", 0.5, 1.15, -0.85, 35 }, LF = { "M", -0.5, 0, 0.45, -15 }, Glory = 1 },
			{ T = 0.9, Ease = "InOut", Root = { -12, -8, -5, 0, 0, 0 }, Neck = { 6, 24, 4 }, RF = { "M", 0.5, 0, 0.45, -15 }, LF = { "M", -0.5, 1.15, -0.85, 35 } },
			{ T = 1.02, Ease = "InOut", Root = { -12, 8, 5, 0, 0, 0 }, Neck = { 6, -24, -4 }, RF = { "M", 0.5, 1.15, -0.85, 35 }, LF = { "M", -0.5, 0, 0.45, -15 } },
			{ T = 1.14, Ease = "InOut", Root = { -12, -8, -5, 0, 0, 0 }, Neck = { 6, -24, 4 }, RF = { "M", 0.5, 0, 0.45, -15 }, LF = { "M", -0.5, 1.15, -0.85, 35 } },
			{ T = 1.26, Ease = "InOut", Root = { -12, 8, 5, 0, 0, 0 }, Neck = { 2, 0, -4 }, RF = { "M", 0.5, 1.15, -0.85, 35 }, LF = { "M", -0.5, 0, 0.45, -15 } },
			{ T = 1.38, Ease = "InOut", Root = { -12, -8, -5, 0, 0, 0 }, Neck = { 2, 0, 4 }, RF = { "M", 0.5, 0, 0.45, -15 }, LF = { "M", -0.5, 1.15, -0.85, 35 } },
			{ T = 1.44, Ease = "Linear", Mark = { 0, -4, -5.3, 0 } },
			{ T = 1.45, Ease = "InOut", Root = { -10, 0, 0, 0, -0.2, 0 }, Neck = { 2, 0, 0 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, -0.1 }, Item = { "B", 0, 2.25, 0 }, R = { "I", 0.85, 0.04, 0 }, L = { "I", -0.85, 0.04, 0 }, Glory = 1 },
		},
		Beats = { { 0.67, "Step", 1 }, { 0.84, "Step", 0.6 }, { 1.08, "Step", 0.6 }, { 1.32, "Step", 0.6 } },
	},
	Leave = {
		Length = 0.38,
		Keys = {
			{ T = 0.005, Ease = "Hold", Prop = false, Glory = 0 },
			{ T = 0.13, Ease = "In", Item = { "B", 0, 1.6, 0.9 }, Fit = 1.5, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.14, Ease = "Hold", Item = false },
			{ T = 0.3, Ease = "InOut", Arc = 0.4, Mark = "Home", Pane = 0, R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.38, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.3, "Step", 0.6 } },
	},
	Shots = {
		-- de frente para a cara dele, com a vitrine ao lado: o saco e o item na mesma foto
		{ Phase = "Enter", From = 0, To = 0.4174, A = { Pos = { 6.8, 0.2, -6.6 }, Look = { 0.8, 0.5, -4.4 }, Fov = 46, Roll = 4 }, B = { Pos = { 6.2, 0.3, -6.3 }, Look = { 0.8, 0.5, -4.4 }, Fov = 44, Roll = 1 }, Ease = "Out" },
		-- de dentro: o vidro sobe na frente da cara dele
		{ Phase = "Enter", From = 0.4174, To = 1, A = { Pos = { 0.9, 3.2, 5.3 }, Look = { 0, 2.2, -2.0 }, Fov = 62, Roll = -3 }, B = { Pos = { 0.6, 3.2, 4.9 }, Look = { 0, 1.8, -2.0 }, Fov = 60, Roll = 0 }, Ease = "Out", Turn = 15 },
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { 0.6, 3.2, 4.9 }, Look = { 0, 1.8, -2.0 }, Fov = 60, Roll = 0 }, B = { Pos = { 0.3, 3.2, 4.5 }, Look = { 0, 1.75, -1.9 }, Fov = 60, Roll = 2 }, Ease = "InOut", Turn = 15 },
		-- de lado: a mão tremendo perto do item, e ele olha para nós
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { 5.0, 3.2, 2.4 }, Look = { 0, 1.9, -0.9 }, Fov = 55, Roll = 4 }, B = { Pos = { 4.6, 3.2, 2.0 }, Look = { 0, 1.95, -1.0 }, Fov = 57, Roll = 0 }, Ease = "InOut", Turn = 15 },
		-- a troca e o silêncio, tudo na mesma foto: o saco embaixo, o item do lado
		{ Phase = "Last", From = 0, To = 0.34, A = { Pos = { 0.2, 3.2, 4.7 }, Look = { 0, 1.8, -1.8 }, Fov = 60, Roll = 0 }, B = { Pos = { 0.15, 3.2, 4.8 }, Look = { 0, 1.8, -1.7 }, Fov = 60, Roll = 0 }, Ease = "InOut", Turn = 15 },
		{ Phase = "Last", From = 0.34, To = 1, A = { Pos = { 0.15, 3.2, 4.8 }, Look = { 0, 1.8, -1.7 }, Fov = 60, Roll = 0 }, B = { Pos = { 0.1, 3.1, 4.3 }, Look = { 0, 1.95, -1.7 }, Fov = 60, Roll = -2 }, Ease = "InOut", Turn = 15 },
		{ Phase = "Grab", From = 0, To = 0.4552, A = { Pos = { 0.1, 3.0, 4.3 }, Look = { 0, 1.9, -1.7 }, Fov = 60, Roll = -4 }, B = { Pos = { -0.3, 3.3, 3.6 }, Look = { -0.3, 2.7, -2.1 }, Fov = 52, Roll = 6 }, Ease = "Out", Turn = 15 },
		-- da rua: vem correndo na nossa direção
		{ Phase = "Grab", From = 0.4552, To = 1, A = { Pos = { -2.3, 1.5, -11.5 }, Look = { 0, 1.05, -4.4 }, Fov = 63, Roll = -6 }, B = { Pos = { 1.5, 1.6, -11.8 }, Look = { 0, 1.2, -5.2 }, Fov = 64, Roll = 4 }, Ease = "InOut" },
		{ Phase = "Leave", A = { Pos = { 4.2, 1.6, -10.9 }, Look = { 0.3, 0.1, -4.8 }, Fov = 58 }, B = { Pos = { 4.9, 2, -11.4 }, Look = { 0.5, -0.2, -4.4 }, Fov = 62 } },
	},
}

---------------------------------------------------------------------
-- Lendário (6 s): a corda. Ele espia pelo alçapão do teto, de cabeça para baixo, desce de uma vez e para a um palmo dos lasers. Uma gota de suor
-- incha na boina, cai... e ele mergulha e pega a gota pela ponta, em cima do laser. Ufa. Gira na corda, levanta o vidro, agarra o tesouro com as
-- duas mãos, é puxado para cima com ele, posa pendurado no meio dos raios dourados e some pelo alçapão. (Sem Work: num segurar mais curto a
-- história toda corre mais depressa, em vez de perder um pedaço)
---------------------------------------------------------------------

Acts.Rope = {
	Style = "Rope",
	Carry = 3, -- os cinco tesouros têm quase a mesma altura: do corte em diante todos ficam com 3 studs, e as fotos servem para todos
	Case = { 2.2, 5 },
	Prop = "Gota",
	Pane = { 0, 0.05, -2.2, 4.2, 4.9, 4.7 },
	Floor = -4.4,
	Kick = 1.6,
	Grade = { Brightness = -0.15, Contrast = 0.24, Saturation = 0.16, Side = 0.6 }, -- a loja mais escura que nas outras: aqui quem brilha é o tesouro
	Lines = {
		{ From = { "H", 0, -2.2, 0 }, To = { "C", 0, 13.6, -3.7 }, Thick = 0.17, Color = { 238, 206, 132 } }, -- a corda
		{ From = { "C", 0, 13.3, -3.7 }, To = { "C", 0, 13.5, -3.7 }, Thick = 4.3, Color = { 120, 128, 146 } }, -- o alçapão: o aro e o buraco
		{ From = { "C", 0, 13.24, -3.7 }, To = { "C", 0, 13.34, -3.7 }, Thick = 3.6, Color = { 26, 38, 78 } },
		{ From = { "C", 0, -4.4, -6.3 }, To = { "C", 0, 0.8, -6.3 }, Thick = 0.36, Color = { 44, 50, 66 } }, -- de onde sai e onde bate o laser que passa embaixo dele
		{ From = { "C", 0, 0, -2.42 }, To = { "C", 0, 0.75, -2.42 }, Thick = 0.2, Color = { 44, 50, 66 } },
	},
	Beams = {
		{ { 0, 0.55, -6.2 }, { 0, 0.55, -2.45 } }, -- o que quase leva a gota
		{ { 3.5, -0.6, -6.4 }, { 3.5, -3.4, 3.2 }, 0.1 },
		{ { 3.5, -3.4, -6.4 }, { 3.5, -0.9, 3.2 }, 0.1 },
		{ { -3.4, 13.4, -7 }, { -3.8, -4.4, 2 } },
		{ { -3.6, 13.4, 1.4 }, { -3.4, -4.4, -6.6 } },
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
		Length = 2.9,
		Keys = {
			-- espia pelo buraco, olha para os lados, some no escuro (só os olhos)
			{ T = 0, Mark = { 0, 16, -3.7, 100 }, Root = { 180, 0, 0 }, Neck = { 30, 0, 0 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 }, RF = { "H", 0.3, -2.12, 0, 30 }, LF = { "H", -0.22, -1.62, -0.55, 20 }, Line = 1, Beam = 0, Item = { "C", 0, 0.3, 0, 0, 180, 0 }, Prop = false },
			{ T = 0.1, Ease = "Hold", Beam = 0.7 },
			{ T = 0.14, Mark = { 0, 15, -3.7, 100 }, Ease = "Linear" },
			{ T = 0.16, Ease = "Hold", Beam = 0.1 },
			{ T = 0.24, Ease = "Out", Mark = { 0, 12.8, -3.7, 100 }, Neck = { 40, 0, 0 }, Beam = 0.7 },
			{ T = 0.36, Ease = "InOut", Neck = { 40, 34, 0 } },
			{ T = 0.5, Ease = "InOut", Neck = { 40, -34, 0 }, Mark = { 0, 12.8, -3.7, 100 } },
			{ T = 0.6, Ease = "Out", Mark = { 0, 13.5, -3.7, 100 }, Neck = { 0, 0, 0 } },
			-- desce de uma vez; no tranco os braços despencam
			{ T = 0.96, Ease = "Linear", Mark = { 0, 3.1, -3.7, 96 }, Root = { 180, 0, 0 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 } },
			{ T = 1.08, Ease = "Out", Mark = { 0, 4.4, -3.7, 90 }, Root = { 180, 0, 6 }, R = { "B", 1.15, 1.7, -0.5 }, L = { "B", -1.15, 1.6, -0.5 }, Neck = { 12, 0, 0 } },
			{ T = 1.22, Ease = "InOut", Mark = { 0, 3.6, -3.7, 90 }, Root = { 180, 0, -5 }, R = { "B", 1.3, 0.6, -0.8 }, L = { "B", -1.3, 0.6, -0.8 } },
			{ T = 1.22, Ease = "Hold", Fit = 1 },
			{ T = 1.36, Ease = "InOut", Neck = { 10, 30, 0 }, Root = { 180, 0, 3 }, Mark = { 0, 3.9, -3.7, 90 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 } },
			{ T = 1.54, Ease = "InOut", Neck = { 10, -30, 0 }, Root = { 180, 0, -2 } },
			-- a gota incha na boina
			{ T = 1.54, Ease = "Hold", Prop = { "C", 0.2, 2.5, -4.55, 0, -90, 0, 0.15 } },
			{ T = 1.8, Ease = "InOut", Mark = { 0, 3.81, -3.7, 90 }, Root = { 180, 0, 0 }, Neck = { 8, -26, 0 }, R = { "B", -0.3, 0.05, -0.85 }, L = { "B", 0.32, 0.32, -0.9 } },
			{ T = 2, Ease = "InOut", Prop = { "C", 0.2, 1.95, -4.6, 0, -90, 0, 1 }, Neck = { 8, -30, 0 } },
			-- cai... e ele mergulha
			{ T = 2.18, Ease = "Linear", Mark = { 0, 3.95, -3.7, 90 }, R = { "B", 0.9, 0.3, -0.9 }, L = { "B", 0.32, 0.32, -0.9 }, Prop = { "C", 0.2, 1.75, -4.6, 0, -90, 0, 1 } },
			{ T = 2.42, Ease = "In", Prop = { "C", 0.2, 0.78, -4.7, 0, -90, 0, 1 } },
			{ T = 2.44, Ease = "Slam", Mark = { 0, 3.05, -3.3, 90 }, R = { "C", 0.2, 1.75, -4.7 }, L = { "B", -1.6, 0.9, 0.2 }, Neck = { 20, -30, 0 } },
			{ T = 2.44, Ease = "Hold", Prop = { "R", 0, -0.97, 0, 0, -90, 0, 1 } },
			{ T = 2.9, Ease = "Linear", Mark = { 0, 3.05, -3.3, 90 }, Root = { 180, 0, 0 }, Neck = { 20, -26, 0 }, R = { "C", 0.2, 1.75, -4.7 }, L = { "B", -1.6, 0.9, 0.2 }, Prop = { "R", 0, -0.97, 0, 0, -90, 0, 1 } },
		},
		Beats = { { 0.62, "Hop", 1 }, { 0.96, "Hit", 0.5, { 0, 12.6, -3.7 } }, { 1.86, "Heart", 0.6 }, { 2.12, "Heart", 0.6 }, { 2.44, "Hit", 0.3, { 0, 12.6, -3.7 } }, { 2.7, "Heart", 0.6 } },
	},
	Last = { -- ufa: joga a gota fora, gira na corda, levanta o vidro, pega o item com as duas
		Length = 3.1,
		Keys = {
			{ T = 0.2, Ease = "InOut", Mark = { 0, 3.85, -3.7, 90 }, Neck = { 6, 0, 10 }, R = { "B", 1.3, 1.1, -0.9 } },
			{ T = 0.34, Ease = "InOut", Neck = { 6, 0, -10 }, R = { "B", 1.1, 0.8, -1 } },
			{ T = 0.46, Ease = "Out", R = { "B", 1.75, 0.6, -0.3 }, Prop = { "C", 3.4, 3, -7.4, 0, -90, 60, 0.4 } },
			{ T = 0.47, Ease = "Hold", Prop = false },
			{ T = 0.5, Ease = "Linear", Mark = { 0, 3.85, -3.7, 90 }, L = { "B", -1.6, 0.9, 0.2 } },
			-- (corte) virado para a caixa: empurra o vidro para cima
			{ T = 0.55, Ease = "Hold", Mark = { 0, 3.7, -3.2, 0 }, Neck = { 0, 0, 0 }, R = { "C", 1.25, 2.9, -2.32 }, L = { "C", -1.25, 2.9, -2.32 }, Pane = 0 },
			{ T = 0.68, Ease = "InOut", Mark = { 0, 3.55, -3.2, 0 }, R = { "C", 1.25, 2.7, -2.32 }, L = { "C", -1.25, 2.7, -2.32 }, Pane = 0 },
			{ T = 0.88, Ease = "In", Mark = { 0, 3.8, -3.2, 0 }, R = { "C", 1.25, 4.6, -2.32 }, L = { "C", -1.25, 4.6, -2.32 }, Pane = 0.38 },
			{ T = 1, Ease = "Out", Pane = 1 },
			-- abre os braços em volta do tesouro... e agarra
			{ T = 1.3, Ease = "InOut", Mark = { 0, 3.4, -3.05, 0 }, Root = { 145, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", 1.95, 3.2, -1.3 }, L = { "C", -1.95, 3.2, -1.3 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 1.42, Ease = "Slam", Mark = { 0, 3.2, -2.97, 0 }, Root = { 140, 0, 0 }, R = { "I", -0.72, 0.72, 0.8 }, L = { "I", 0.72, 0.72, 0.8 }, Glory = 0 },
			{ T = 1.52, Ease = "Out", Glory = 0.9 },
			{ T = 1.7, Ease = "InOut", Mark = { 0, 3.25, -2.97, 0 }, Neck = { 20, 0, 12 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 } },
			{ T = 1.95, Ease = "In", Glory = 0 },
			{ T = 2.12, Ease = "InOut", Mark = { 0, 4.1, -3.2, 0 }, Root = { 146, 0, 0 }, Neck = { 20, 0, -6 }, Item = { "C", 0, 1.1, -0.5, 0, 180, 0 }, R = { "I", -0.72, 0.72, 0.8 }, L = { "I", 0.72, 0.72, 0.8 } },
			-- (corte) já do lado de fora, virado para nós: a ponta do tesouro passa rente ao laser
			{ T = 2.12, Ease = "Hold", Mark = { 0, 4.95, -3.7, 94 }, Root = { 180, 0, 0 }, Neck = { 16, 0, 0 }, Item = { "B", 0, 5.15, -0.1, 0, 0, 180 }, R = { "I", -0.75, 0.93, 0 }, L = { "I", 0.75, 0.93, 0 } },
			{ T = 2.8, Ease = "InOut", Mark = { 0, 6, -3.7, 94 }, Neck = { 6, 0, 12 } },
			{ T = 3.1, Ease = "InOut", Mark = { 0, 5.75, -3.7, 94 }, Root = { 180, 0, 0 }, Neck = { 4, 0, 0 }, Item = { "B", 0, 5.15, -0.1, 0, 0, 180 }, R = { "I", -0.75, 0.93, 0 }, L = { "I", 0.75, 0.93, 0 }, Pane = 1 },
		},
		Beats = { { 0.4, "Hop", 0.4 }, { 0.84, "Hop", 0.6 }, { 1.12, "Heart", 0.6 }, { 1.42, "Spark", 1.2, { 0, 2.9, -1 } }, { 2.3, "Heart", 0.6 }, { 2.62, "Heart", 0.6 } },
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
			{ T = 1.75, Ease = "In", Mark = { 0, 18, -3.7, 98 }, Glory = 1, Root = { 180, 0, 0 }, Item = { "B", 0, 5.15, -0.1, 0, 0, 180 }, R = { "I", -0.75, 0.93, 0 }, L = { "I", 0.75, 0.93, 0 } },
		},
		Beats = { { 0.04, "Hop", 1 }, { 0.32, "Hit", 0.3, { 0, 12.6, -3.7 } }, { 0.5, "Click", 0.6, { 0, 5, -3.7 } }, { 1.46, "Hop", 1 } },
	},
	Leave = {
		Length = 0.6,
		Keys = {
			{ T = 0.005, Ease = "Hold", Item = false, Prop = false, Line = 0, Beam = 0, Glory = 0, Pane = 0, Mark = { 0.7, -1.6, -4.3, 172 }, Root = { 4, 0, 0, 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.6, 1.2, -0.2 }, L = { "B", -1.6, 1.2, -0.2 }, RF = { "M", 0.55, 0.2, -0.3, 15 }, LF = { "M", -0.55, 0, 0.2, -10 } },
			{ T = 0.18, Ease = "In", Mark = "Home" },
			{ T = 0.28, Ease = "Out", Root = { -10, 0, 0, 0, -1, 0 }, R = { "B", 1.5, -0.4, -0.7 }, L = { "B", -1.5, -0.4, -0.7 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 } },
			{ T = 0.6, Ease = "InOut", Root = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
		},
		Beats = { { 0.18, "Step", 1 } },
	},
	Shots = {
		-- do tesouro, por baixo, num pulo até a cara dele no alçapão
		{ Phase = "Enter", From = 0, To = 0.0759, A = { Pos = { 8.4, -1.2, -2.7 }, Look = { 0, 1.9, -0.4 }, Fov = 48, Roll = 0 }, B = { Pos = { 9.2, -2.6, -4.6 }, Look = { 0, 11.7, -3.6 }, Fov = 30, Roll = 6 }, Ease = "InOut" },
		{ Phase = "Enter", From = 0.0759, To = 0.2138, A = { Pos = { 9.2, -2.6, -4.6 }, Look = { 0, 11.7, -3.6 }, Fov = 30, Roll = 6 }, B = { Pos = { 9.2, -2.6, -4.6 }, Look = { 0, 11.9, -3.6 }, Fov = 25, Roll = 3 }, Ease = "Out" },
		-- a descida inteira numa foto só: o alçapão, a corda, os lasers e a vitrine
		{ Phase = "Enter", From = 0.2138, To = 0.4207, A = { Pos = { 9.2, -3, -5 }, Look = { 0, 5, -2.6 }, Fov = 60, Roll = -4 }, B = { Pos = { 9.2, -3, -5 }, Look = { 0, 4.4, -2.5 }, Fov = 58, Roll = 0 }, Ease = "InOut" },
		-- de lado: o tesouro inteiro entre as duas colunas, ele do lado de fora, o laser embaixo
		{ Phase = "Enter", From = 0.4207, To = 1, A = { Pos = { 7.2, 1, -2.7 }, Look = { 0, 2.2, -1.9 }, Fov = 50, Roll = -2 }, B = { Pos = { 6.8, 0.9, -2.7 }, Look = { 0, 2, -2 }, Fov = 48, Roll = 1 }, Ease = "InOut" },
		{ Phase = "Last", From = 0, To = 0.1774, A = { Pos = { 6.8, 0.9, -2.7 }, Look = { 0, 2, -2 }, Fov = 48, Roll = 1 }, B = { Pos = { 6.8, 1.1, -2.8 }, Look = { 0, 2.2, -2 }, Fov = 48, Roll = 3 }, Ease = "InOut" },
		-- de trás da caixa: o vidro sobe, a cara dele entre os braços, o tesouro inteiro embaixo
		{ Phase = "Last", From = 0.1774, To = 0.5484, A = { Pos = { 0.8, 4.8, 6 }, Look = { 0, 1.9, -1.3 }, Fov = 54, Roll = -3 }, B = { Pos = { 0.3, 4.8, 5.8 }, Look = { 0, 1.85, -1.3 }, Fov = 53, Roll = 1 }, Ease = "InOut" },
		{ Phase = "Last", From = 0.5484, To = 0.6839, A = { Pos = { 0.3, 4.8, 5.8 }, Look = { 0, 1.85, -1.3 }, Fov = 53, Roll = 1 }, B = { Pos = { 0.3, 4.8, 5.6 }, Look = { 0, 2.2, -1.3 }, Fov = 46, Roll = -2 }, Ease = "InOut" },
		-- de perto: ele e o tesouro
		{ Phase = "Last", From = 0.6839, To = 1, A = { Pos = { 6.6, 1.6, -4.6 }, Look = { 0, 2.9, -3.4 }, Fov = 54, Roll = -3 }, B = { Pos = { 6, 2.6, -4.6 }, Look = { 0, 3.75, -3.5 }, Fov = 55, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0, To = 0.2, A = { Pos = { 6, 2.6, -4.6 }, Look = { 0, 3.75, -3.5 }, Fov = 55, Roll = 0 }, B = { Pos = { 6.4, 2.2, -4.6 }, Look = { 0, 7.2, -3.6 }, Fov = 60, Roll = -4 }, Ease = "InOut" },
		-- o troféu pendurado: de longe (a corda, o alçapão, a vitrine vazia) até bem perto
		{ Phase = "Grab", From = 0.2, To = 0.8229, A = { Pos = { 8.4, 1, -5.4 }, Look = { 0, 6.4, -3.3 }, Fov = 58, Roll = 5 }, B = { Pos = { 7.2, 3, -5.4 }, Look = { 0, 6, -3.6 }, Fov = 46, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.8229, To = 1, A = { Pos = { 7.2, 3, -5.4 }, Look = { 0, 6, -3.6 }, Fov = 46, Roll = 0 }, B = { Pos = { 7.4, 1.6, -5.4 }, Look = { 0, 11.6, -3.6 }, Fov = 58, Roll = -5 }, Ease = "In" },
		{ Phase = "Leave", A = { Pos = { 7.8, -1.4, -2.2 }, Look = { 0.6, -1.5, -4.4 }, Fov = 56, Roll = 2 }, B = { Pos = { 7.4, -1.2, -2.2 }, Look = { 0.6, -1.6, -4.4 }, Fov = 54, Roll = 0 }, Ease = "Out" },
	},
}

return Acts
