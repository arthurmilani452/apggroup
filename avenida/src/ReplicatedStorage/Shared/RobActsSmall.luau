--[[
	RobActsSmall: as cenas do roubo do caixa das cinco lojinhas (o formato está no Shared/RobActs). O caixa é pequeno (escala 0,7) e fica no balcão
	na altura do peito: o ladrão trabalha no chão, na frente dele. Medidas no quadro do caixa (studs):
	  o tampo do balcão em y 0, de x -4.3 a 4.3 e z -1.6 a 1.6; o chão da loja em y -3.2 (o ladrão fica em pé perto de z -2.4, virado para +Z: giro
	  180, a mão direita dele do lado -X); o caixa de x -1.4 a 1.4 e z -0.95 a 0.9; a gaveta na frente, de x -1.15 a 1.15 e y 0.13 a 0.57, em z -0.83;
	  as teclas de x -0.84 a 0.84 (a fila de baixo em y 1.07, z -0.28; a do meio em y 1.2, z -0.05; a de cima em y 1.32, z 0.18; a verde e a vermelha em
	  x 0.84); a parte de cima em y 1.37; a tela até y 2.27
	  dentro da gaveta: x até 0.9, y 0.3, z de -0.15 a -0.6 (no quadro D); a loja: x de -18 a 18, z de -19 a 13, o teto em y 8.8
	Ele fica de costas para a rua: para o rosto aparecer, a câmera fica atrás do balcão (z positivo) ou do lado. A vitrine do meio tapa de x -1.7 a 1.7
	e z de 3.8 a 7.2, até y 3.
]]

local Acts: { [string]: any } = {}

-- Padaria: um golpe só. Espia de um lado do caixa, espia do outro, ergue o punho lá em cima e BAM: a gaveta salta na barriga dele
Acts.Padaria = {
	Style = "Punch",
	Slide = 0.56,
	Bag = { 2.05, 0, -0.95, 165 },
	Mouth = { 0, 0.45, -0.85, 0, 0.75 },
	Money = { Bills = 26, Coins = 14, Up = 0.72, Scale = 0.72 },
	Sounds = {
		Hit = { { "Hit_Soco", 1, 0.75 } },
		Burst = { { "Gaveta", 1, 1.05 }, { "Notas", 0.9, 1 }, { "Tchaching", 0.7, 1.1 } },
	},
	Enter = { -- escondido atrás do caixa: a cabeça sai de um lado, some, sai do outro
		Length = 0.94,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = { 0.3, -3.2, -2.5, 180 }, Root = { -10, 0, 0, 0, -1.42, 0 }, Waist = { -14, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", -1.0, 0.12, -1.35 }, L = { "C", 1.6, 0.12, -1.35 },
				RF = { "M", 0.6, 0, 0.2 }, LF = { "M", -0.6, 0, 0.2 } },
			{ T = 0.28, Ease = "Back", Mark = { 1.75, -3.2, -2.5, 180 }, Root = { -6, 0, 12, 0, -0.2, 0 }, Waist = { -4, 0, 10 }, Neck = { 4, 18, -6 }, R = { "C", 1.0, 0.12, -1.35 }, L = { "C", 2.9, 0.12, -1.35 } },
			{ T = 0.44, Ease = "InOut", Waist = { -4, 10, 8 }, Neck = { 4, -34, -6 } },
			{ T = 0.55, Ease = "InOut", Mark = { 0, -3.2, -2.5, 180 }, Root = { -10, 0, 0, 0, -1.42, 0 }, Waist = { -14, 0, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.68, Ease = "Back", Mark = { -1.75, -3.2, -2.5, 180 }, Root = { -6, 0, -12, 0, -0.2, 0 }, Waist = { -4, 0, -10 }, Neck = { 4, -18, 6 }, R = { "C", -2.9, 0.12, -1.35 }, L = { "C", -1.0, 0.12, -1.35 } },
			{ T = 0.8, Ease = "InOut", Waist = { -4, -10, -8 }, Neck = { 4, 34, 6 } },
			{ T = 0.94, Ease = "InOut", Mark = { 0.1, -3.2, -2.35, 184 }, Root = { 4, 0, 0, 0, -0.05, 0.1 }, Waist = { 6, -16, 0 }, Neck = { -4, 14, 0 }, R = { "B", 1.45, 1.95, 0.2 }, L = { "C", 1.2, 0.5, -1.0 },
				RF = { "M", 0.55, 0, 0.35 }, LF = { "M", -0.5, 0, -0.25 } },
		},
		Beats = { { 0.28, "Step", 0.25 }, { 0.68, "Step", 0.25 } },
	},
	Work = { -- o punho lá em cima, tremendo
		Length = 0.2,
		Keys = {
			{ T = 0.05, Ease = "Linear", Root = { 6, 0, 2, 0, 0, 0.12 }, R = { "B", 1.43, 2.05, 0.25 } },
			{ T = 0.12, Ease = "Linear", Root = { 6, 0, -2, 0, 0, 0.12 }, R = { "B", 1.5, 2.0, 0.15 } },
			{ T = 0.2, Ease = "Linear", Root = { 4, 0, 0, 0, -0.05, 0.1 }, Waist = { 6, -16, 0 }, Neck = { -4, 14, 0 }, R = { "B", 1.45, 1.95, 0.2 } },
		},
	},
	Last = { -- na ponta dos pés, prende a respiração... BAM
		Length = 0.66,
		Keys = {
			{ T = 0.24, Ease = "Out", Root = { 12, 0, 4, 0, 0.12, 0.2 }, Waist = { 12, -20, 4 }, Neck = { -14, 16, 0 }, R = { "B", 1.45, 2.25, 0.35 }, RF = { "M", 0.55, 0.12, 0.35, -28 }, LF = { "M", -0.5, 0.12, -0.25, -28 } },
			{ T = 0.48, Ease = "Linear", Root = { 14, 0, 4, 0, 0.14, 0.22 }, Waist = { 13, -22, 4 }, R = { "B", 1.45, 2.27, 0.4 } },
			{ T = 0.66, Ease = "Slam", Root = { -24, 0, 0, 0, -0.35, -0.3 }, Waist = { -26, 12, 0 }, Neck = { 22, -8, 0 }, R = { "C", -0.35, 1.4, -0.1 }, L = { "B", -1.4, 0.2, 0.5 }, RF = { "M", 0.55, 0, 0.35 }, LF = { "M", -0.5, 0, -0.25 } },
		},
		Beats = { { 0.1, "Sweat", 0.7 }, { 0.4, "Sweat", 0.9 }, { 0.655, "Hit", 0.2, { -1.1, 1.0, 0.5 } }, { 0.66, "Burst", 0.25, { 0, 0.2, -0.6 } } },
	},
	Grab = { -- a gaveta bate na barriga, a nota na cara; e as duas mãos no dinheiro
		Length = 1.66,
		Keys = {
			{ T = 0.07, Ease = "Fast", Drawer = 1.25 },
			{ T = 0.18, Ease = "InOut", Drawer = 1 },
			{ T = 0.16, Ease = "Out", Mark = { 0.2, -3.2, -2.75, 178 }, Root = { 14, 0, 0, 0, -0.1, 0.3 }, Waist = { 12, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 1.55, 1.5, -0.6 }, L = { "B", -1.55, 1.5, -0.6 } },
			{ T = 0.22, Ease = "Hold", Bag = 0.01 },
			{ T = 0.34, Ease = "Back", Bag = 0.6 },
			{ T = 0.4, Ease = "InOut", Mark = { 0.5, -3.2, -2.35, 176 }, Root = { -4, 0, 0, 0, -0.12, 0 }, Waist = { -10, -8, 0 }, Neck = { 16, 10, 0 }, R = { "D", -0.35, 0.42, -0.4 }, L = { "D", 0.6, 0.42, -0.4 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.58, Ease = "InOut", Root = { -8, 0, 0, 0, 0, 0 }, Waist = { -12, 30, 8 }, Neck = { 14, -24, 0 }, R = { "G", 0.3, 1.15, 0.1, 0.5 }, L = { "G", -0.3, 1.15, 0, 0.5 } },
			{ T = 0.64, Ease = "Back", Bag = 0.72 },
			{ T = 0.76, Ease = "InOut", Root = { -5, 0, 0, 0, -0.18, 0 }, Waist = { -11, -8, 0 }, Neck = { 17, 12, 0 }, R = { "D", -0.3, 0.4, -0.35 }, L = { "D", 0.65, 0.4, -0.35 } },
			{ T = 0.94, Ease = "InOut", Root = { -8, 0, 0, 0, 0.08, -0.15 }, Waist = { -12, 34, 8 }, Neck = { 14, -26, 0 }, R = { "G", 0.3, 1.35, 0.1, 0.5 }, L = { "G", -0.3, 1.35, 0, 0.5 } },
			{ T = 1.0, Ease = "Back", Bag = 0.84 },
			{ T = 1.12, Ease = "InOut", Root = { -6, 0, 0, 0, -0.24, 0 }, Waist = { -12, -6, 0 }, Neck = { 17, 12, 0 }, R = { "D", -0.25, 0.36, -0.3 }, L = { "D", 0.65, 0.36, -0.3 } },
			{ T = 1.3, Ease = "InOut", Root = { -6, 0, 0, 0, 0.05, -0.2 }, Waist = { -10, 32, 4 }, Neck = { 12, -24, 0 }, R = { "G", 0.3, 1.5, 0.1, 0.7 }, L = { "G", -0.3, 1.5, 0, 0.7 } },
			{ T = 1.36, Ease = "Back", Bag = 1 },
			-- o saco no ombro e um sopro no punho: serviço feito
			{ T = 1.5, Ease = "Back", Mark = { 1.0, -3.2, -2.5, 200 }, Root = { 4, 0, 0, 0, 0, 0 }, Waist = { 2, 0, 0 }, Neck = { 0, -4, 0 }, R = { "B", 0.3, 0.85, -1.2 }, L = { "B", -1.35, 1.0, -0.4 }, BagAt = { "L", 0, 0, 0.3 } },
			{ T = 1.66, Ease = "Linear", Neck = { -6, -8, 0 } },
		},
		Beats = { { 0.1, "Step", 0.5 }, { 0.44, "Pull", 1.4 }, { 0.58, "Drop", 0.6 }, { 0.8, "Pull", 1.4 }, { 0.94, "Drop", 0.7 }, { 1.16, "Pull", 1.6 }, { 1.3, "Drop", 1 } },
	},
	Leave = {
		Length = 0.36,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.26, Ease = "Linear", Arc = 0.7, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, R = { "B", 1.7, 0.6, -0.3 }, L = { "B", -1.1, 0.6, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.36, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0 },
		},
		Beats = { { 0, "Hop", 0.6 }, { 0.26, "Step", 0.5 } },
	},
	Shots = {
		-- de trás do balcão, reto: o caixa no meio, a cabeça sai de um lado e do outro
		{ Phase = "Enter", From = 0, To = 0.86, A = { Pos = { 0, 1.45, 3.5 }, Look = { 0, 1.05, -1.6 }, Fov = 58 }, B = { Pos = { 0, 1.4, 3.2 }, Look = { 0, 1.1, -1.6 }, Fov = 56 }, Ease = "Linear" },
		-- de lado e de baixo: o punho lá em cima
		{ Phase = "Enter", From = 0.86, To = 1, A = { Pos = { -5.6, 0.3, -0.6 }, Look = { 0, 1.7, -1.5 }, Fov = 54, Roll = 3 }, B = { Pos = { -5.5, 0.3, -0.5 }, Look = { 0, 1.7, -1.5 }, Fov = 54, Roll = 3 }, Ease = "Linear" },
		{ Phase = "Work", A = { Pos = { -5.5, 0.3, -0.5 }, Look = { 0, 1.7, -1.5 }, Fov = 54, Roll = 3 }, B = { Pos = { -5.4, 0.3, -0.4 }, Look = { 0, 1.7, -1.5 }, Fov = 54, Roll = 4 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { -5.4, 0.3, -0.4 }, Look = { 0, 1.7, -1.5 }, Fov = 54, Roll = 4 }, B = { Pos = { -4.6, 0.6, 0.4 }, Look = { 0, 1.5, -1.4 }, Fov = 54, Roll = 7 }, Ease = "InOut" },
		-- o estouro, por cima do caixa: tudo na cara dele
		{ Phase = "Grab", From = 0, To = 0.21, A = { Pos = { 2.3, 2.0, 1.9 }, Look = { 0, 1.4, -1.8 }, Fov = 62, Roll = 5 }, B = { Pos = { 2.7, 2.2, 2.4 }, Look = { 0.1, 1.5, -1.8 }, Fov = 62, Roll = 2 }, Ease = "Out" },
		-- por cima do balcão: as mãos dentro da gaveta, o rosto dele para a câmera
		{ Phase = "Grab", From = 0.21, To = 0.84, A = { Pos = { 2.3, 3.2, 3.1 }, Look = { 0.8, 1.2, -1.8 }, Fov = 48, Roll = -3 }, B = { Pos = { 2.1, 2.7, 3.1 }, Look = { 1.05, 1.3, -1.8 }, Fov = 45, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.84, To = 1, A = { Pos = { 3.3, 1.5, 2.6 }, Look = { 1.05, 1.0, -2.5 }, Fov = 46 }, B = { Pos = { 3.1, 1.5, 2.1 }, Look = { 1.05, 1.05, -2.5 }, Fov = 43 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { -4.8, 2.2, 3.4 }, Look = { 0.4, 0.3, -2.8 }, Fov = 58 }, B = { Pos = { -5.2, 2.5, 3.8 }, Look = { 0.8, 0, -3 }, Fov = 60 }, Ease = "Out" },
	},
}

-- Sorveteria: agarra o caixa, vira de cabeça para baixo por cima da cabeça e chacoalha: chove dinheiro no saco e na cara dele
Acts.Sorveteria = {
	Style = "Shake",
	Slide = 0.56,
	Bag = { 0.95, 0, -1.0, 180 }, -- bem embaixo da chuva
	Mouth = { 0.95, 0.4, -0.9, 0, 0.55, true },
	Money = { Bills = 30, Coins = 26, Scale = 0.72 },
	Sounds = {
		Hit = { { "Gaveta", 0.4, 1.35 } },
		Burst = { { "Gaveta", 1, 0.85 }, { "Notas", 1, 1 }, { "Tchaching", 0.6, 0.9 } },
		Pour = { { "Notas", 0.55, 1.2 }, { "Tchaching", 0.25, 1.4 } },
	},
	Enter = { -- abraça dos lados, faz força e vira: a parte de cima vai para longe dele
		Length = 0.74,
		Keys = {
			{ T = 0.16, Ease = "Out", Mark = { 0, -3.2, -2.2, 180 }, Root = { -8, 0, 0, 0, -0.15, 0 }, Waist = { -14, 0, 0 }, Neck = { 8, 0, 0 }, R = { "C", -1.5, 0.75, -0.35 }, L = { "C", 1.5, 0.75, -0.35 },
				RF = { "M", 0.7, 0, 0.1 }, LF = { "M", -0.7, 0, 0.1 } },
			{ T = 0.3, Ease = "InOut", Root = { -6, 0, 0, 0, -0.5, 0.15 }, Waist = { -16, 0, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.3, Ease = "Hold", Lift = { 0, 0, 0, 0, 0, 0 } },
			{ T = 0.5, Ease = "In", Lift = { 100, 0, 0, 0, 1.75, -1.72 }, Root = { 4, 0, 0, 0, -0.1, 0.1 }, Waist = { 4, 0, 0 }, Neck = { 4, 0, 0 } },
			{ T = 0.52, Ease = "Hold", Bag = 0.01 },
			{ T = 0.66, Ease = "Back", Bag = 0.6 },
			{ T = 0.74, Ease = "Out", Lift = { 205, 0, 0, 0, 3.3, -2.0 }, Root = { 4, 0, 0, 0, 0, 0.1 }, Waist = { 6, 0, 0 }, Neck = { 14, 0, 0 } },
		},
		Beats = { { 0.16, "Step", 0.4 }, { 0.32, "Hop", 0.6 } },
	},
	Work = { -- chocalho: a gaveta ainda fechada, só cai moeda
		Length = 0.44,
		Keys = {
			{ T = 0.11, Ease = "InOut", Lift = { 197, 0, 9, -0.2, 3.02, -1.95 }, Root = { 2, 0, 7, 0.12, -0.25, 0.1 }, Waist = { 4, 0, 6 }, Neck = { 14, 0, -8 } },
			{ T = 0.22, Ease = "InOut", Lift = { 210, 0, -9, 0.2, 3.42, -2.0 }, Root = { 5, 0, -5, -0.1, 0.05, 0.1 }, Waist = { 7, 0, -5 }, Neck = { 16, 0, 8 } },
			{ T = 0.33, Ease = "InOut", Lift = { 197, 0, 8, -0.15, 3.02, -1.95 }, Root = { 2, 0, 7, 0.12, -0.25, 0.1 }, Waist = { 4, 0, 6 }, Neck = { 14, 0, -8 } },
			{ T = 0.44, Ease = "InOut", Lift = { 205, 0, 0, 0, 3.3, -2.0 }, Root = { 4, 0, 0, 0, 0, 0.1 }, Waist = { 6, 0, 0 }, Neck = { 14, 0, 0 } },
		},
		Beats = { { 0.11, "Hit", 0.2 }, { 0.12, "Pour", 0.4 }, { 0.2, "Sweat", 0.8 }, { 0.33, "Hit", 0.2 }, { 0.34, "Pour", 0.4 } },
	},
	Last = { -- agacha com ele, pula e dá o tranco lá em cima
		Length = 0.78,
		Keys = {
			{ T = 0.28, Ease = "InOut", Lift = { 196, 0, 0, 0, 2.35, -1.9 }, Root = { -4, 0, 0, 0, -0.95, 0.1 }, Waist = { -6, 0, 0 }, Neck = { 22, 0, 0 } },
			{ T = 0.52, Ease = "Out", Arc = 0, Mark = { 0, -2.3, -2.25, 180 }, Lift = { 214, 0, 0, 0, 4.25, -2.1 }, Root = { 8, 0, 0, 0, 0.1, 0.1 }, Waist = { 8, 0, 0 }, Neck = { 10, 0, 0 }, RF = { "M", 0.6, 0.15, 0.55, -30 }, LF = { "M", -0.6, 0.15, 0.55, -30 } },
			{ T = 0.78, Ease = "In", Mark = { 0, -3.2, -2.2, 180 }, Lift = { 202, 0, 0, 0, 2.95, -1.95 }, Root = { 2, 0, 0, 0, -0.35, 0.1 }, Waist = { 2, 0, 0 }, Neck = { 18, 0, 0 }, RF = { "M", 0.85, 0, 0.1 }, LF = { "M", -0.85, 0, 0.1 } },
		},
		Beats = { { 0.32, "Hop", 1 }, { 0.78, "Burst", 0.7 } },
	},
	Grab = { -- a chuva: chacoalha para um lado e para o outro; devolve o caixa torto e raspa o que sobrou com as duas mãos
		Length = 1.95,
		Keys = {
			{ T = 0.05, Ease = "Fast", Drawer = 1.35 },
			{ T = 0.14, Ease = "InOut", Drawer = 1 },
			{ T = 0.14, Ease = "InOut", Lift = { 208, 0, -11, 0.28, 3.4, -2.0 }, Root = { 5, 0, -8, -0.16, 0, 0.1 }, Waist = { 6, 0, -7 }, Neck = { 18, 0, 10 }, Bag = 0.65 },
			{ T = 0.27, Ease = "InOut", Lift = { 200, 0, 11, -0.28, 3.05, -1.95 }, Root = { 2, 0, 8, 0.16, -0.2, 0.1 }, Waist = { 4, 0, 7 }, Neck = { 18, 0, -10 }, Bag = 0.7 },
			{ T = 0.4, Ease = "InOut", Lift = { 208, 0, -11, 0.28, 3.4, -2.0 }, Root = { 5, 0, -8, -0.16, 0, 0.1 }, Waist = { 6, 0, -7 }, Neck = { 18, 0, 10 }, Bag = 0.75 },
			{ T = 0.53, Ease = "InOut", Lift = { 200, 0, 11, -0.28, 3.05, -1.95 }, Root = { 2, 0, 8, 0.16, -0.2, 0.1 }, Waist = { 4, 0, 7 }, Neck = { 18, 0, -10 }, Bag = 0.8 },
			{ T = 0.66, Ease = "InOut", Lift = { 205, 0, 0, 0, 3.3, -2.0 }, Root = { 4, 0, 0, 0, 0, 0.1 }, Waist = { 6, 0, 0 }, Neck = { 12, 0, 0 } },
			-- o caixa volta para o balcão e empurra o saco para o lado
			{ T = 0.66, Ease = "Hold", BagAt = "Bag", Mark = { 0, -3.2, -2.2, 180 } },
			{ T = 0.82, Ease = "In", Lift = { 100, 0, 0, 0, 1.75, -1.72 }, Root = { 2, 0, 0, 0, -0.1, 0.1 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.86, Ease = "Out", BagAt = { "M", -2.05, 3.2, -1.3, 0, 10, 0 } },
			{ T = 0.96, Ease = "In", Lift = { 0, -12, 3, 0, 0.04, 0.05 }, Mark = { 0.55, -3.2, -2.3, 180 }, BagAt = { "M", -1.6, 3.2, -1.5, 0, 10, 0 }, Root = { -8, 0, 0, 0, -0.2, 0 }, Waist = { -14, 0, 0 }, Neck = { 6, 0, 0 } },
			-- e as duas mãos na gaveta
			{ T = 1.12, Ease = "InOut", Root = { -5, 0, 0, 0, -0.15, 0 }, Waist = { -10, 0, 0 }, Neck = { 16, 10, 0 }, R = { "D", -0.35, 0.4, -0.35 }, L = { "D", 0.6, 0.4, -0.35 } },
			{ T = 1.36, Ease = "InOut", Root = { -6, 2, 3, -0.1, 0.2, -0.2 }, Waist = { -10, 34, 12 }, Neck = { 14, -26, -4 }, R = { "M", -1.2, 4.65, -1.4, 0.3 }, L = { "M", -1.8, 4.65, -1.4, 0.3 } },
			{ T = 1.42, Ease = "Back", Bag = 0.9, Mark = { 0.55, -3.2, -2.3, 180 }, BagAt = { "M", -1.6, 3.2, -1.5, 0, 10, 0 } },
			-- (corta) abraça o saco e nina, de olho na câmera
			{ T = 1.45, Ease = "Hold", Mark = { 1.75, -3.2, -2.5, 188 }, Root = { -6, 0, 0, 0, -0.25, 0 }, Waist = { -10, 0, 0 }, Neck = { 10, 0, 0 }, BagAt = { "B", 0, -1.3, -1.05, 0, 0, 0 }, R = { "B", 0.75, -0.75, -1.15 }, L = { "B", -0.75, -0.75, -1.15 } },
			{ T = 1.62, Ease = "Back", Root = { 5, 0, 6, 0, 0, 0 }, Waist = { 4, 0, 5 }, Neck = { 2, 0, 14 }, BagAt = { "B", 0, -0.9, -1.0, 0, 0, 0 }, R = { "B", 0.72, -0.3, -1.2 }, L = { "B", -0.72, -0.3, -1.2 } },
			{ T = 1.79, Ease = "InOut", Root = { 5, 0, -6, 0, 0, 0 }, Waist = { 4, 0, -5 }, Neck = { 2, 0, -14 } },
			{ T = 1.95, Ease = "InOut", Root = { 5, 0, 5, 0, 0, 0 }, Waist = { 4, 0, 4 }, Neck = { 2, 0, 12 } },
		},
		Beats = { { 0.02, "Step", 0.8 }, { 0.14, "Pour", 1.4 }, { 0.27, "Pour", 1.4 }, { 0.4, "Pour", 1.4 }, { 0.53, "Pour", 1.2 }, { 0.96, "Hit", 0.5 }, { 1.16, "Pull", 2 }, { 1.36, "Drop", 1 } },
	},
	Leave = {
		Length = 0.36,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.26, Ease = "Linear", Arc = 0.7, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, R = { "B", 1.1, 0.6, -0.6 }, L = { "B", -1.7, 0.6, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.36, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0, Lift = { 0, 0, 0, 0, 0, 0 } },
		},
		Beats = { { 0, "Hop", 0.6 }, { 0.26, "Step", 0.5 } },
	},
	Shots = {
		-- rente ao balcão: o caixa sobe e a câmera vai junto
		{ Phase = "Enter", A = { Pos = { -4.4, 1.0, 1.8 }, Look = { 0, 0.8, -0.8 }, Fov = 54, Roll = 2 }, B = { Pos = { -3.2, 0.7, 3.4 }, Look = { 0, 2.0, -1.8 }, Fov = 58, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Work", A = { Pos = { -3.2, 0.7, 3.4 }, Look = { 0, 2.0, -1.8 }, Fov = 58, Roll = 0 }, B = { Pos = { -1.6, 0.7, 3.5 }, Look = { 0, 2.05, -1.8 }, Fov = 58, Roll = -2 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { -1.6, 0.7, 3.5 }, Look = { 0, 2.05, -1.8 }, Fov = 58, Roll = -2 }, B = { Pos = { -1.1, 0.8, 3.4 }, Look = { 0.2, 2.1, -1.8 }, Fov = 60, Roll = 0 }, Ease = "InOut" },
		-- a chuva, de frente
		{ Phase = "Grab", From = 0, To = 0.34, A = { Pos = { -1.2, 0.9, 3.4 }, Look = { 0.3, 2.0, -1.8 }, Fov = 60, Roll = -3 }, B = { Pos = { -1.9, 1.3, 2.9 }, Look = { 0.35, 1.8, -1.8 }, Fov = 55, Roll = 3 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.34, To = 0.7436, A = { Pos = { 2.6, 3.5, 3.0 }, Look = { 0.4, 1.4, -1.7 }, Fov = 54, Roll = 2 }, B = { Pos = { 2.2, 2.8, 3.1 }, Look = { 1.0, 1.25, -1.8 }, Fov = 46, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.7436, To = 1, A = { Pos = { 3.0, 1.9, 2.4 }, Look = { 1.75, 1.0, -2.5 }, Fov = 54 }, B = { Pos = { 2.8, 1.8, 1.9 }, Look = { 1.75, 1.05, -2.5 }, Fov = 54 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 4.8, 2.2, 3.4 }, Look = { 0.4, 0.3, -2.8 }, Fov = 58 }, B = { Pos = { 5.2, 2.5, 3.8 }, Look = { 0.8, 0, -3 }, Fov = 60 }, Ease = "Out" },
	},
}

-- Brinquedos: o caixa vira pinhata. Aponta o taco, rebate de um lado e do outro; na última gira o corpo inteiro e acerta em cheio: confete e nota
local BAT_R = { "T", 0, 0.2, 0 } -- a mão de cima no cabo
local BAT_L = { "T", 0, -0.4, 0 }
local BAT_READY = { "M", 1.35, 6.35, 0.9, -0.12, -0.86, -0.5, 0 } -- o taco em pé atrás do ombro direito
Acts.Brinquedos = {
	Style = "Bat",
	Slide = 0.56,
	Model = "TacoMadeira",
	Tip = { 0, 2.6, 0 },
	Bag = { -2.05, 0, -0.95, 195 },
	Mouth = { 0, 0.45, -0.85, 0, 0.8 },
	Money = { Bills = 26, Coins = 16, Confetti = 44, Up = 0.8, Scale = 0.72 },
	Sounds = {
		Hit = { { "Hit_TacoMadeira", 0.8, 1.05 }, { "Gaveta", 0.25, 1.4 } },
		Burst = { { "Hit_TacoMadeira", 1, 0.8 }, { "Gaveta", 1, 0.9 }, { "LevelUp", 0.5, 1.15 }, { "Notas", 0.8, 1 } },
	},
	Enter = { -- um pulo para trás, aponta o taco para o caixa (é você) e arma a rebatida
		Length = 0.95,
		Keys = {
			{ T = 0.02, Ease = "Hold", Tool = { "B", 0.9, 2.9, 0.4, 0, -1, 0.1, 0 }, R = BAT_R },
			{ T = 0.2, Ease = "Out", Arc = 0.7, Mark = { 0.3, -3.2, -5.2, 180 }, Root = { -6, 0, 0, 0, -0.35, 0 }, Waist = { -8, 0, 0 }, Neck = { 4, 0, 0 }, L = { "B", -1.45, 0.3, -0.5 }, RF = { "M", 0.7, 0, 0.35 }, LF = { "M", -0.7, 0, -0.35 } },
			{ T = 0.38, Ease = "Back", Root = { -2, -14, 0, 0, -0.1, 0 }, Waist = { -2, -14, 0 }, Neck = { 4, 26, 0 }, Tool = { "M", 0.35, 4.55, -3.9, 0.06, -0.12, 1, 0 }, L = { "B", -1.15, -0.65, 0.15 } },
			{ T = 0.5, Ease = "InOut", Tool = { "M", 0.35, 4.85, -3.9, 0.06, -0.22, 1, 0 } },
			{ T = 0.6, Ease = "InOut", Root = { -2, -14, 0, 0, -0.1, 0 }, Waist = { -2, -14, 0 }, Neck = { 4, 26, 0 }, Tool = { "M", 0.35, 4.5, -3.9, 0.06, -0.12, 1, 0 }, Mark = { 0.3, -3.2, -5.2, 180 }, L = { "B", -1.15, -0.65, 0.15 } },
			{ T = 0.95, Ease = "InOut", Arc = 0.25, Mark = { 0, -3.2, -4.3, 180 }, Root = { -8, -16, 0, 0, -0.35, 0.1 }, Waist = { -6, -34, 0 }, Neck = { 6, 46, 0 }, Tool = BAT_READY, L = BAT_L, RF = { "M", 0.95, 0, 0.35 }, LF = { "M", -0.95, 0, -0.25 } },
		},
		Beats = { { 0.02, "Hop", 0.7 }, { 0.2, "Step", 0.5 }, { 0.95, "Step", 0.5 } },
	},
	Work = { -- a rebatida: da direita para a esquerda, e o taco volta por cima
		Length = 0.62,
		Keys = {
			{ T = 0.08, Ease = "Out", Root = { -8, -22, 0, 0, -0.42, 0.18 }, Waist = { -6, -42, 0 }, Neck = { 6, 58, 0 }, Tool = { "M", 1.5, 6.2, 1.2, -0.12, -0.8, -0.6, 0 }, R = BAT_R, L = BAT_L },
			{ T = 0.21, Ease = "Slam", Root = { -10, 6, 0, 0, -0.4, -0.15 }, Waist = { -8, 6, 0 }, Neck = { 6, -8, 0 }, Tool = { "C", -1.15, 0.8, -0.85, 0.5, 0.04, -0.86, 0 }, LF = { "M", -0.95, 0, -0.55 } },
			{ T = 0.33, Ease = "Out", Root = { -6, 20, 0, 0, -0.35, -0.1 }, Waist = { -4, 40, 0 }, Neck = { 4, -46, 0 }, Tool = { "C", 2.55, 1.5, -2.3, -0.84, -0.22, -0.5, 0 } },
			{ T = 0.47, Ease = "InOut", Root = { -4, 0, 0, 0, -0.25, 0.05 }, Waist = { 0, 0, 0 }, Neck = { 4, 0, 0 }, Tool = { "M", 0.1, 6.6, -0.9, 0, -0.98, -0.1, 0 }, LF = { "M", -0.95, 0, -0.55 } },
			{ T = 0.62, Ease = "InOut", Root = { -8, -16, 0, 0, -0.35, 0.1 }, Waist = { -6, -34, 0 }, Neck = { 6, 46, 0 }, Tool = BAT_READY, LF = { "M", -0.95, 0, -0.25 } },
		},
		Beats = { { 0.21, "Hit", 0.25, { -1.2, 0.5, 0.2 } } },
	},
	WorkB = { -- a de esquerda: o taco passa por cima e volta do outro lado
		Length = 0.62,
		Keys = {
			{ T = 0.13, Ease = "InOut", Root = { -6, 14, 0, 0, -0.35, 0.1 }, Waist = { -4, 34, 0 }, Neck = { 6, -42, 0 }, Tool = { "M", -1.4, 6.2, 0.6, 0.12, -0.84, -0.5, 0 }, R = BAT_R, L = BAT_L },
			{ T = 0.27, Ease = "Slam", Root = { -10, -6, 0, 0, -0.4, -0.15 }, Waist = { -8, -6, 0 }, Neck = { 6, 8, 0 }, Tool = { "C", 1.15, 0.8, -0.85, -0.5, 0.04, -0.86, 0 }, RF = { "M", 0.95, 0, -0.35 } },
			{ T = 0.4, Ease = "Out", Root = { -6, -20, 0, 0, -0.35, -0.1 }, Waist = { -4, -40, 0 }, Neck = { 4, 46, 0 }, Tool = { "C", -2.55, 1.6, -2.4, 0.84, -0.22, -0.5, 0 } },
			{ T = 0.62, Ease = "InOut", Root = { -8, -16, 0, 0, -0.35, 0.1 }, Waist = { -6, -34, 0 }, Neck = { 6, 46, 0 }, Tool = BAT_READY, RF = { "M", 0.95, 0, 0.35 } },
		},
		Beats = { { 0.27, "Hit", 0.2, { 1.2, 0.5, 0.2 } } },
	},
	Last = { -- agacha, gira o corpo inteiro com o taco esticado e acerta em cheio
		Length = 1.05,
		Keys = {
			{ T = 0.26, Ease = "InOut", Mark = { 0, -3.2, -4.6, 158 }, Root = { -10, -20, 0, 0, -0.7, 0.2 }, Waist = { -8, -36, 0 }, Neck = { 8, 58, 0 }, Tool = { "M", 2.7, 4.6, 1.7, -0.75, -0.22, -0.6, 0 }, R = BAT_R, L = BAT_L },
			{ T = 0.36, Ease = "Linear", Root = { -10, -20, 0, 0, -0.76, 0.2 } },
			{ T = 0.56, Ease = "In", Mark = { 0, -3.2, -4.7, 270 }, Root = { -2, 0, 0, 0, -0.2, 0 }, Waist = { -2, 0, 0 }, Neck = { 4, 20, 0 }, Tool = { "M", 0.5, 4.1, -3.9, -0.12, 0, 1, 0 }, RF = { "M", 0.35, 0.9, 0.9, -40 }, LF = { "M", -0.15, 0, 0 } },
			{ T = 0.71, Ease = "Linear", Mark = { 0, -3.2, -4.7, 390 } },
			{ T = 0.86, Ease = "Linear", Mark = { 0, -3.2, -4.6, 490 }, Root = { -4, 0, 0, 0, -0.25, 0 }, Waist = { -2, -10, 0 }, Neck = { 4, 30, 0 }, Tool = { "M", 0.7, 4.2, -3.8, -0.2, 0, 1, 0 }, RF = { "M", 0.6, 0.5, 0.6, -20 }, LF = { "M", -0.3, 0, -0.1 } },
			{ T = 1.05, Ease = "Fast", Mark = { 0, -3.2, -4.2, 540 }, Root = { -14, 4, 0, 0, -0.55, -0.2 }, Waist = { -10, 4, 0 }, Neck = { 12, -6, 0 }, Tool = { "C", -0.7, 0.75, -0.8, 0.3, 0.06, -0.95, 0 }, RF = { "M", 1.0, 0, 0.5 }, LF = { "M", -1.0, 0, -0.6 } },
		},
		Beats = { { 0.2, "Sweat", 0.9 }, { 0.38, "Hop", 1 }, { 1.05, "Hit", 0.35, { -1.1, 0.5, 0.3 } }, { 1.05, "Burst", 0.3, { 0, 0.4, -0.7 } } },
	},
	Grab = { -- o taco voa por cima do ombro, os braços para o alto; corre para o dinheiro; e o troféu
		Length = 1.95,
		Keys = {
			{ T = 0.06, Ease = "Fast", Drawer = 1.3 },
			{ T = 0.16, Ease = "InOut", Drawer = 1 },
			{ T = 0.14, Ease = "Out", Mark = { 0, -3.2, -4.2, 190 }, Root = { -4, 24, 0, 0, -0.3, 0 }, Waist = { 0, 44, 0 }, Neck = { 2, -40, 0 }, Tool = { "C", 2.7, 2.0, -2.9, -0.86, -0.3, -0.4, 0 }, R = BAT_R, L = BAT_L },
			{ T = 0.3, Ease = "InOut", Root = { 8, 0, 0, 0, 0, 0.1 }, Waist = { 10, 0, 0 }, Neck = { 0, 0, 0 }, Tool = { "M", 0.4, 6.7, 0.7, -0.1, -0.8, -0.6, 0 } },
			{ T = 0.31, Ease = "Hold", R = { "B", 0.95, 2.1, -0.3 }, L = { "B", -0.95, 2.1, -0.3 } },
			{ T = 0.46, Ease = "Out", R = { "B", 1.35, 2.05, -0.2 }, L = { "B", -1.35, 2.05, -0.2 } },
			{ T = 0.62, Ease = "Linear", Arc = 1.4, Tool = { "M", 0.6, 3.2, 7.5, 0.2, 0.7, 0.6, 400 } },
			{ T = 0.63, Ease = "Hold", Tool = false },
			{ T = 0.4, Ease = "Hold", Bag = 0.01 },
			{ T = 0.52, Ease = "Back", Bag = 0.6 },
			{ T = 0.44, Ease = "Linear", Mark = { 0, -3.2, -4.2, 180 }, Root = { 6, 0, 0, 0, 0.1, 0 }, Waist = { 6, 0, 0 }, Neck = { 0, 0, 0 } },
			{ T = 0.64, Ease = "InOut", Arc = 0.5, Mark = { -0.5, -3.2, -2.35, 184 }, Root = { -4, 0, 0, 0, -0.12, 0 }, Waist = { -10, 8, 0 }, Neck = { 16, -10, 0 }, R = { "D", -0.6, 0.42, -0.4 }, L = { "D", 0.35, 0.42, -0.4 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.86, Ease = "InOut", Root = { -8, 0, -2, 0.08, 0.03, 0 }, Waist = { -11, -33, -8 }, Neck = { 14, 24, 0 }, R = { "G", 0.3, 1.15, 0.1, 0.4 }, L = { "G", -0.3, 1.15, 0, 0.4 } },
			{ T = 0.92, Ease = "Back", Bag = 0.78 },
			{ T = 1.06, Ease = "InOut", Root = { -5, 0, 0, 0, -0.18, 0 }, Waist = { -11, 8, 0 }, Neck = { 17, -12, 0 }, R = { "D", -0.65, 0.4, -0.35 }, L = { "D", 0.3, 0.4, -0.35 } },
			{ T = 1.28, Ease = "InOut", Root = { -9, 0, -2, 0.16, 0.06, -0.12 }, Waist = { -11, -36, -7 }, Neck = { 14, 26, 0 }, R = { "G", 0.3, 1.35, 0.1, 0.4 }, L = { "G", -0.3, 1.35, 0, 0.4 } },
			{ T = 1.36, Ease = "Back", Bag = 0.95, Mark = { -0.5, -3.2, -2.35, 184 }, BagAt = "Bag" },
			-- (corta) em cima do balcão, o saco no alto: o troféu
			{ T = 1.4, Ease = "Hold", Mark = { -2.75, 0, -0.5, 176 }, Root = { -12, 0, 0, 0, -0.9, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 }, BagAt = { "B", 0, -0.6, -1.1, 0, 0, 0 }, R = { "B", 0.7, -0.3, -1.2 }, L = { "B", -0.7, -0.3, -1.2 }, RF = { "M", 0.75, 0, 0 }, LF = { "M", -0.75, 0, 0 } },
			{ T = 1.6, Ease = "Back", Root = { 6, 0, 0, 0, 0, 0 }, Waist = { 6, 0, 0 }, Neck = { -8, 0, 0 }, BagAt = { "B", 0, 2.1, -0.15, 0, 0, 0 }, R = { "B", 0.78, 2.35, -0.2 }, L = { "B", -0.78, 2.35, -0.2 } },
			{ T = 1.78, Ease = "InOut", Root = { 6, 0, 4, 0, -0.12, 0 }, Neck = { -8, 0, -6 } },
			{ T = 1.95, Ease = "InOut", Root = { 6, 0, -4, 0, 0, 0 }, Neck = { -8, 0, 6 } },
		},
		Beats = { { 0.44, "Hop", 0.6 }, { 0.64, "Step", 0.5 }, { 0.68, "Pull", 1.6 }, { 0.86, "Drop", 0.7 }, { 1.1, "Pull", 1.6 }, { 1.28, "Drop", 1 }, { 1.44, "Pour", 2.2 } },
	},
	Leave = {
		Length = 0.4,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.3, Ease = "Linear", Arc = 1.2, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, R = { "B", 1.7, 0.6, -0.3 }, L = { "B", -1.7, 0.6, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0 },
		},
		Beats = { { 0, "Hop", 0.8 }, { 0.3, "Step", 0.7 } },
	},
	Shots = {
		-- de trás do balcão: a ponta do taco apontada para a câmera
		{ Phase = "Enter", From = 0, To = 0.64, A = { Pos = { 2.4, 1.7, 3.3 }, Look = { 0.2, 1.3, -4.6 }, Fov = 46, Roll = 0 }, B = { Pos = { 2.2, 1.6, 2.8 }, Look = { 0.2, 1.3, -4.8 }, Fov = 42, Roll = 0 }, Ease = "InOut" },
		-- a câmera de jogo: uma para cada rebatida, sempre do lado em que o peito dele abre
		{ Phase = "Enter", From = 0.64, To = 1, A = { Pos = { -6.2, 1.0, 0.4 }, Look = { 0, 1.5, -2.8 }, Fov = 55, Roll = 3 }, B = { Pos = { -6.0, 1.0, 0.5 }, Look = { 0, 1.5, -2.8 }, Fov = 54, Roll = 3 }, Ease = "Linear" },
		{ Phase = "Work", From = 0, To = 0.34, A = { Pos = { -6.0, 1.0, 0.5 }, Look = { 0, 1.5, -2.8 }, Fov = 54, Roll = 3 }, B = { Pos = { -5.6, 1.1, 0.9 }, Look = { 0, 1.5, -2.7 }, Fov = 53, Roll = 2 }, Ease = "Linear" },
		{ Phase = "Work", From = 0.34, To = 0.68, A = { Pos = { 5.8, 1.0, 0.7 }, Look = { 0, 1.5, -2.8 }, Fov = 54, Roll = -3 }, B = { Pos = { 5.4, 1.1, 1.1 }, Look = { 0, 1.5, -2.7 }, Fov = 53, Roll = -2 }, Ease = "Linear" },
		{ Phase = "Work", From = 0.68, To = 1, A = { Pos = { -4.2, 1.6, 2.4 }, Look = { 0, 1.4, -2.9 }, Fov = 54, Roll = 2 }, B = { Pos = { -3.9, 1.8, 2.7 }, Look = { 0, 1.4, -2.9 }, Fov = 54, Roll = 0 }, Ease = "Linear" },
		-- o giro, um pouco de cima: o taco faz a volta toda
		{ Phase = "Last", A = { Pos = { -3.9, 2.4, 2.6 }, Look = { 0, 1.1, -3.4 }, Fov = 56, Roll = 0 }, B = { Pos = { -3.1, 2.7, 3.2 }, Look = { 0, 1.2, -3.0 }, Fov = 58, Roll = 5 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0, To = 0.29, A = { Pos = { -3.1, 2.7, 3.2 }, Look = { 0, 1.3, -3.0 }, Fov = 60, Roll = 5 }, B = { Pos = { -3.4, 2.4, 3.6 }, Look = { 0, 1.8, -3.0 }, Fov = 60, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.29, To = 0.718, A = { Pos = { -2.3, 3.2, 3.1 }, Look = { -0.8, 1.2, -1.8 }, Fov = 48, Roll = 2 }, B = { Pos = { -2.1, 2.7, 3.1 }, Look = { -1.05, 1.3, -1.8 }, Fov = 45, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.718, To = 1, A = { Pos = { -4.7, 2.7, 4.9 }, Look = { -2.6, 5.0, -0.5 }, Fov = 60, Roll = -3 }, B = { Pos = { -4.4, 2.9, 4.4 }, Look = { -2.6, 5.15, -0.5 }, Fov = 60, Roll = 2 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 4.8, 2.2, 3.6 }, Look = { -1.9, 3.3, -1.0 }, Fov = 64 }, B = { Pos = { 5.2, 2.6, 4.0 }, Look = { 0.6, 0.2, -2.8 }, Fov = 60 }, Ease = "InOut" },
	},
}

-- Arcade: o código secreto. Os dedos voam nas teclas no ritmo, o corpo dança, o braço puxa a torcida; as duas mãos juntas no último botão e a
-- gaveta abre: passinho de discoteca antes de pegar
local HANDS_R = { "C", -0.45, 1.24, -0.25, 0.2 }
local HANDS_L = { "C", 0.45, 1.24, -0.25, 0.2 }
Acts.Arcade = {
	Style = "Combo",
	Slide = 0.56,
	Bag = { 2.05, 0, -0.95, 165 },
	Mouth = { 0, 0.45, -0.85, 55, 0.75 }, -- as notas saem para o lado de lá: ele dança na frente delas
	Money = { Bills = 20, Coins = 18, Up = 0.62, Scale = 0.72 },
	Sounds = {
		Key = { { "Decoder", 0.22, 1.9 } },
		Click = { { "Pistons", 0.5, 1.6 } },
		Burst = { { "LevelUp", 0.7, 1.1 }, { "Gaveta", 0.9, 1.05 }, { "Notas", 0.8, 1 } },
	},
	Enter = { -- estala os dedos esticando os braços e cai nas teclas
		Length = 0.62,
		Keys = {
			{ T = 0.18, Ease = "Out", Arc = 0.3, Mark = { 0, -3.2, -2.45, 180 }, Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 4, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 0.35, 0.75, -1.25 }, L = { "B", -0.35, 0.75, -1.25 }, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 0.36, Ease = "InOut", Root = { 6, 0, 0, 0, 0, 0.05 }, Waist = { 8, 0, 0 }, Neck = { -2, 0, 14 }, R = { "B", 0.3, 0.6, -1.65 }, L = { "B", -0.3, 0.6, -1.65 } },
			{ T = 0.62, Ease = "InOut", Mark = { 0, -3.2, -2.25, 180 }, Root = { -8, 0, -6, -0.14, 0.0, 0 }, Waist = { -10, -6, 0 }, Neck = { 38, 4, 8 }, R = HANDS_R, L = HANDS_L },
		},
		Beats = { { 0.18, "Step", 0.4 }, { 0.62, "Key", 1, { -0.45, 1.2, -0.25 } } },
	},
	Work = { -- quatro tempos: uma mão, a outra, uma mão, a outra; o quadril e a cabeça vão junto
		Length = 0.8,
		Keys = {
			{ T = 0.1, Ease = "InOut", R = { "C", -0.84, 1.21, -0.28, 0.3 } },
			{ T = 0.2, Ease = "InOut", Root = { -8, 0, 6, 0.16, -0.18, 0 }, Waist = { -10, 7, 0 }, Neck = { 26, -4, -10 }, L = { "C", 0.84, 1.33, -0.1, 0.3 }, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0, 24 } },
			{ T = 0.3, Ease = "InOut", R = { "C", -0.3, 1.33, -0.1, 0.3 } },
			{ T = 0.4, Ease = "InOut", Root = { -8, 0, -6, -0.16, 0.02, 0 }, Waist = { -10, -7, 0 }, Neck = { 40, 4, 10 }, L = { "C", 0.25, 1.21, -0.28, 0.3 }, RF = { "M", 0.65, 0, 0, 24 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 0.5, Ease = "InOut", R = { "C", -0.7, 1.33, -0.1, 0.3 } },
			{ T = 0.6, Ease = "InOut", Root = { -8, 0, 6, 0.16, -0.18, 0 }, Waist = { -10, 7, 0 }, Neck = { 26, -4, -10 }, L = { "C", 0.7, 1.21, -0.28, 0.3 }, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0, 24 } },
			{ T = 0.7, Ease = "InOut", R = HANDS_R },
			{ T = 0.8, Ease = "InOut", Root = { -8, 0, -6, -0.14, 0.0, 0 }, Waist = { -10, -6, 0 }, Neck = { 38, 4, 8 }, L = HANDS_L, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0 } },
		},
		Beats = { { 0.1, "Key", 1, { -0.84, 1.2, -0.28 } }, { 0.2, "Key", 1, { 0.84, 1.3, -0.05 } }, { 0.3, "Key", 1, { -0.3, 1.3, -0.05 } }, { 0.4, "Key", 1, { 0.25, 1.2, -0.28 } }, { 0.5, "Key", 1, { -0.7, 1.3, -0.05 } }, { 0.6, "Key", 1, { 0.7, 1.2, -0.28 } }, { 0.7, "Key", 1, { -0.45, 1.2, -0.28 } }, { 0.8, "Key", 1, { 0.45, 1.2, -0.28 } } },
	},
	WorkB = { -- só a direita nas teclas; a esquerda lá em cima, puxando a torcida
		Length = 0.8,
		Keys = {
			{ T = 0.1, Ease = "InOut", R = { "C", -0.2, 1.33, -0.1, 0.25 } },
			{ T = 0.18, Ease = "Out", Root = { -4, 0, -7, -0.16, -0.02, 0 }, Waist = { -8, 14, -6 }, Neck = { 24, -12, 10 }, L = { "B", -1.15, 2.3, 0.05 }, LF = { "M", -0.65, 0, 0, 24 } },
			{ T = 0.25, Ease = "InOut", R = { "C", -0.65, 1.21, -0.28, 0.25 } },
			{ T = 0.3, Ease = "InOut", Root = { -5, 0, -2, -0.02, -0.2, 0 }, Neck = { 14, -12, 0 }, L = { "B", -1.6, 1.6, 0.0 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 0.4, Ease = "InOut", Root = { -4, 0, -7, -0.16, 0.02, 0 }, Waist = { -8, 14, -6 }, Neck = { 26, -12, 10 }, L = { "B", -1.15, 2.3, 0.05 }, R = { "C", -0.3, 1.21, -0.28, 0.25 }, LF = { "M", -0.65, 0, 0, 24 } },
			{ T = 0.5, Ease = "InOut", Root = { -5, 0, -2, -0.02, -0.2, 0 }, Neck = { 14, -12, 0 }, L = { "B", -1.6, 1.6, 0.0 }, R = { "C", -0.7, 1.33, -0.1, 0.25 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 0.6, Ease = "InOut", Root = { -4, 0, -7, -0.16, 0.02, 0 }, Waist = { -8, 14, -6 }, Neck = { 26, -12, 10 }, L = { "B", -1.15, 2.3, 0.05 }, R = { "C", -0.25, 1.21, -0.28, 0.25 }, LF = { "M", -0.65, 0, 0, 24 } },
			{ T = 0.8, Ease = "InOut", Root = { -8, 0, -6, -0.14, 0.0, 0 }, Waist = { -10, -6, 0 }, Neck = { 38, 4, 8 }, R = HANDS_R, L = HANDS_L, LF = { "M", -0.65, 0, 0 } },
		},
		Beats = { { 0.1, "Key", 1, { -0.2, 1.3, -0.05 } }, { 0.25, "Key", 1, { -0.65, 1.2, -0.28 } }, { 0.4, "Key", 1, { -0.3, 1.2, -0.28 } }, { 0.5, "Key", 1, { -0.7, 1.3, -0.05 } }, { 0.6, "Key", 1, { -0.25, 1.2, -0.28 } }, { 0.8, "Key", 1, { 0, 1.2, -0.28 } } },
	},
	Last = { -- as duas mãos lá em cima, o rosto no meio... e o último botão; espera... e a gaveta abre
		Length = 1.0,
		Keys = {
			{ T = 0.3, Ease = "Out", Root = { 10, 0, 0, 0, 0.1, 0.1 }, Waist = { 12, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 1.05, 2.45, -0.1 }, L = { "B", -1.05, 2.45, -0.1 }, RF = { "M", 0.65, 0.1, 0, -22 }, LF = { "M", -0.65, 0.1, 0, -22 } },
			{ T = 0.46, Ease = "Linear", Root = { 11, 0, 3, 0, 0.12, 0.1 }, R = { "B", 1.1, 2.5, -0.05 }, L = { "B", -1.1, 2.5, -0.05 } },
			{ T = 0.6, Ease = "Slam", Root = { -9, 0, 0, 0, -0.2, -0.05 }, Waist = { -13, 0, 0 }, Neck = { 22, 0, 0 }, R = { "C", -0.27, 1.26, -0.22 }, L = { "C", 0.27, 1.26, -0.22 }, RF = { "M", 0.75, 0, 0.1 }, LF = { "M", -0.75, 0, 0.1 } },
			{ T = 0.72, Ease = "Out", Neck = { 44, 0, 0 } },
			{ T = 0.86, Ease = "InOut", Root = { -9, 0, 0, 0, -0.2, 0 }, Neck = { 38, 0, 16 } },
			{ T = 1.0, Ease = "Linear", Root = { -9, 0, 0, 0, -0.18, 0 }, Waist = { -13, 0, 0 }, Neck = { 38, 0, 16 }, R = { "C", -0.27, 1.26, -0.22 }, L = { "C", 0.27, 1.26, -0.22 } },
		},
		Beats = { { 0.6, "Hit", 0.2, { 0, 0.05, 1 } }, { 0.61, "Key", 1, { 0, 1.25, -0.22 } }, { 0.88, "Click", 1 }, { 1.0, "Burst", 0.35, { -1.5, 0.2, 0.6 } } },
	},
	Grab = { -- o passinho: aponta para o alto, aponta para o chão, para o alto; e as duas mãos no dinheiro
		Length = 1.95,
		Keys = {
			{ T = 0.09, Ease = "Fast", Drawer = 1.15 },
			{ T = 0.2, Ease = "InOut", Drawer = 1 },
			{ T = 0.18, Ease = "Out", Arc = 0.35, Mark = { 0.1, -3.2, -2.85, 186 }, Root = { 4, 0, 9, 0.25, -0.05, 0 }, Waist = { 2, -10, 6 }, Neck = { 0, 8, -12 }, R = { "B", 1.3, 2.3, -0.2 }, L = { "B", -0.95, -0.7, -0.25 }, RF = { "M", 0.8, 0, 0 }, LF = { "M", -0.6, 0, -0.2, 20 } },
			{ T = 0.36, Ease = "InOut", Root = { 0, 0, -9, -0.25, -0.2, 0 }, Waist = { -4, 22, -6 }, Neck = { 2, -16, 10 }, R = { "B", -0.75, -0.35, -1.1 }, L = { "B", -0.95, -0.7, -0.25 } },
			{ T = 0.54, Ease = "Back", Mark = { 0.1, -3.2, -2.85, 186 }, Root = { 4, 0, 9, 0.25, -0.02, 0 }, Waist = { 2, -10, 6 }, Neck = { 0, 8, -12 }, R = { "B", 1.3, 2.3, -0.2 }, L = { "B", -0.95, -0.7, -0.25 } },
			{ T = 0.44, Ease = "Hold", Bag = 0.01 },
			{ T = 0.58, Ease = "Back", Bag = 0.6 },
			{ T = 0.74, Ease = "InOut", Arc = 0.35, Mark = { 0.5, -3.2, -2.35, 176 }, Root = { -4, 0, 0, 0, -0.12, 0 }, Waist = { -10, -8, 0 }, Neck = { 16, 10, 0 }, R = { "D", -0.35, 0.42, -0.4 }, L = { "D", 0.6, 0.42, -0.4 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.94, Ease = "InOut", Root = { -8, 0, 2, -0.08, 0.03, 0 }, Waist = { -11, 33, 8 }, Neck = { 14, -24, 0 }, R = { "G", 0.3, 1.15, 0.1, 0.3 }, L = { "G", -0.3, 1.15, 0, 0.3 } },
			{ T = 1.0, Ease = "Back", Bag = 0.76 },
			{ T = 1.12, Ease = "InOut", Root = { -5, 0, 0, 0, -0.18, 0 }, Waist = { -11, -8, 0 }, Neck = { 17, 12, 0 }, R = { "D", -0.3, 0.4, -0.35 }, L = { "D", 0.65, 0.4, -0.35 } },
			{ T = 1.32, Ease = "InOut", Root = { -9, 0, 2, -0.16, 0.06, -0.12 }, Waist = { -11, 36, 7 }, Neck = { 14, -26, 0 }, R = { "G", 0.3, 1.35, 0.1, 0.3 }, L = { "G", -0.3, 1.35, 0, 0.3 } },
			{ T = 1.4, Ease = "Back", Bag = 0.95, Mark = { 0.5, -3.2, -2.35, 176 }, BagAt = "Bag" },
			-- (corta) a pose da pista: um braço para o teto, o saco erguido no outro
			{ T = 1.45, Ease = "Hold", Mark = { 2.3, -3.2, -2.5, 188 }, Root = { 0, 0, -9, -0.25, -0.2, 0 }, Waist = { -4, 22, -6 }, Neck = { 2, -16, 10 }, R = { "B", -0.5, -0.3, -1.2 }, L = { "B", -1.9, 0.9, -0.7 }, BagAt = { "L", 0, 0, -0.15 }, RF = { "M", 0.8, 0, 0 }, LF = { "M", -0.6, 0, -0.2, 20 } },
			{ T = 1.64, Ease = "Back", Root = { 4, 0, 9, 0.25, -0.05, 0 }, Waist = { 2, -12, 6 }, Neck = { 0, 10, -12 }, R = { "B", 1.25, 2.3, -0.2 }, L = { "B", -2.15, 1.4, -0.55 } },
			{ T = 1.8, Ease = "InOut", Root = { 4, 0, 6, 0.2, -0.12, 0 }, Neck = { -6, 10, -6 } },
			{ T = 1.95, Ease = "InOut", Root = { 4, 0, 9, 0.25, -0.05, 0 }, Neck = { 0, 10, -12 } },
		},
		Beats = { { 0.18, "Step", 0.3 }, { 0.36, "Step", 0.3 }, { 0.54, "Step", 0.3 }, { 0.78, "Pull", 1.6 }, { 0.94, "Drop", 0.7 }, { 1.16, "Pull", 1.6 }, { 1.32, "Drop", 1 }, { 1.64, "Step", 0.3 } },
	},
	Leave = { -- sai deslizando de costas
		Length = 0.42,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.16, Ease = "Linear", Root = { -6, 0, 0, 0, -0.12, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, R = { "B", 1.4, -0.7, -0.6 }, L = { "B", -1.4, -0.7, 0.3 }, RF = { "M", 0.45, 0.1, -0.5, -30 }, LF = { "M", -0.45, 0, 0.4 } },
			{ T = 0.32, Ease = "Linear", Mark = "Home", R = { "B", 1.4, -0.7, 0.3 }, L = { "B", -1.4, -0.7, -0.6 }, RF = { "M", 0.45, 0, 0.4 }, LF = { "M", -0.45, 0.1, -0.5, -30 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 }, Drawer = 0 },
		},
		Beats = { { 0, "Hop", 0.4 }, { 0.32, "Step", 0.4 } },
	},
	Shots = { -- um corte a cada quatro tempos, como um clipe
		{ Phase = "Enter", A = { Pos = { 1.9, 3.2, 3.0 }, Look = { 0, 1.35, -2.2 }, Fov = 44, Roll = 0 }, B = { Pos = { 1.7, 3.6, 2.5 }, Look = { 0, 1.35, -1.6 }, Fov = 44, Roll = 0 }, Ease = "InOut" },
		-- do lado: as teclas, os dedos e o rosto na luz da tela
		{ Phase = "Work", From = 0, To = 0.25, A = { Pos = { 3.4, 2.6, 1.8 }, Look = { 0.05, 1.35, -1.3 }, Fov = 46, Roll = -4 }, B = { Pos = { 3.2, 2.8, 2.0 }, Look = { 0.05, 1.35, -1.3 }, Fov = 43, Roll = 4 }, Ease = "InOut" },
		-- de baixo: o braço no alto
		{ Phase = "Work", From = 0.25, To = 0.5, A = { Pos = { 3.0, 1.7, 2.8 }, Look = { 0.35, 1.8, -1.9 }, Fov = 48, Roll = 4 }, B = { Pos = { 2.7, 1.6, 2.5 }, Look = { 0.35, 1.8, -1.9 }, Fov = 48, Roll = -4 }, Ease = "InOut" },
		-- de cima: as duas mãos voando e os números subindo
		{ Phase = "Work", From = 0.5, To = 0.75, A = { Pos = { 1.3, 4.4, 2.0 }, Look = { 0, 1.35, -1.25 }, Fov = 46, Roll = -6 }, B = { Pos = { 0.7, 4.4, 2.1 }, Look = { 0, 1.35, -1.25 }, Fov = 43, Roll = 6 }, Ease = "InOut" },
		{ Phase = "Work", From = 0.75, To = 1, A = { Pos = { -3.2, 2.4, 2.4 }, Look = { 0.25, 1.65, -1.7 }, Fov = 46, Roll = -4 }, B = { Pos = { -2.9, 2.2, 2.6 }, Look = { 0.25, 1.65, -1.7 }, Fov = 44, Roll = 4 }, Ease = "InOut" },
		{ Phase = "Last", A = { Pos = { 2.4, 2.4, 3.0 }, Look = { 0, 1.7, -2.0 }, Fov = 52, Roll = 0 }, B = { Pos = { 3.3, 2.6, 1.9 }, Look = { 0.05, 1.4, -1.3 }, Fov = 42, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0, To = 0.33, A = { Pos = { 2.9, 2.2, 2.2 }, Look = { 0.1, 1.45, -2.4 }, Fov = 52, Roll = 4 }, B = { Pos = { 3.0, 2.0, 1.9 }, Look = { 0.1, 1.5, -2.8 }, Fov = 50, Roll = -4 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.33, To = 0.7436, A = { Pos = { 2.4, 3.2, 3.1 }, Look = { 0.8, 1.2, -1.8 }, Fov = 48, Roll = 3 }, B = { Pos = { 2.1, 2.7, 3.1 }, Look = { 1.05, 1.3, -1.8 }, Fov = 45, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.7436, To = 1, A = { Pos = { 3.6, 1.3, 2.8 }, Look = { 2.4, 1.15, -2.5 }, Fov = 60, Roll = 4 }, B = { Pos = { 3.4, 1.3, 2.4 }, Look = { 2.4, 1.2, -2.5 }, Fov = 59, Roll = -3 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { -5.4, 1.7, -0.2 }, Look = { 2.0, 0.0, -2.7 }, Fov = 58, Roll = -3 }, B = { Pos = { -5.6, 1.9, 0.2 }, Look = { 1.5, -0.3, -2.8 }, Fov = 58, Roll = 0 }, Ease = "Out" },
	},
}

-- Relojoaria: silêncio. O ouvido colado no caixa, uma tecla de cada vez, o dedo na boca; olha para trás uma vez; clique... a gaveta desliza
-- sozinha, sem barulho; e ele sai na ponta dos pés. Uma câmera só, devagar, chegando perto
Acts.Relojoaria = {
	Style = "Listen",
	Slide = 0.56,
	Bag = { 2.05, 0, -0.95, 165 },
	Mouth = { 0, 0.45, -0.85, 0, 0.7 },
	Money = { Bills = 9, Coins = 0, Up = 0.34, Scale = 0.72 },
	Light = { 5.4, 2.0, -5.4, 18, 2.4, 255, 236, 208 }, -- uma luz quente do lado da câmera: o rosto dele aparece na loja escura
	Sounds = {
		Step = { { "Hit_Chinelo", 0.1, 0.7 } },
		Key = { { "Decoder", 0.12, 0.75 } },
		Click = { { "Decoder", 0.5, 0.6 } },
		Burst = { { "Gaveta", 0.35, 0.6 } },
		Pull = { { "Notas", 0.25, 1.2 } },
		Drop = { { "Notas", 0.2, 0.8 } },
	},
	Enter = { -- chega na ponta dos pés, estala os dedos no ar e encosta o ouvido
		Length = 1.0,
		Keys = {
			{ T = 0.22, Ease = "InOut", Arc = 0.15, Mark = { 0.7, -3.2, -2.5, 172 }, Root = { -8, 0, 0, 0, -0.3, 0 }, Waist = { -8, 0, 0 }, Neck = { 8, 0, 0 }, R = { "B", 0.7, 0.75, -1.1 }, L = { "B", -0.7, 0.75, -1.1 }, RF = { "M", 0.5, 0.35, -0.2, -30 }, LF = { "M", -0.45, 0.05, 0.1, -30 } },
			{ T = 0.44, Ease = "InOut", Arc = 0.15, Mark = { 0.3, -3.2, -2.1, 178 }, RF = { "M", 0.55, 0.05, 0.1, -30 }, LF = { "M", -0.5, 0, 0, 0 }, R = { "B", 0.6, 1.0, -1.15 }, L = { "B", -0.6, 1.0, -1.15 } },
			{ T = 0.6, Ease = "InOut", R = { "B", 0.75, 1.15, -1.1 }, L = { "B", -0.75, 1.15, -1.1 }, RF = { "M", 0.6, 0, 0.15 } },
			{ T = 1.0, Ease = "InOut", Mark = { 0.25, -3.2, -2.05, 180 }, Root = { -7, 0, 0, 0, -0.78, 0 }, Waist = { -9, 20, 0 }, Neck = { 2, 64, 0 }, R = { "C", -0.42, 1.24, -0.28 }, L = { "B", -0.96, 0.94, -0.54 }, LF = { "M", -0.6, 0, -0.1 } },
		},
		Beats = { { 0.22, "Step", 0.2 }, { 0.44, "Step", 0.2 } },
	},
	Work = { -- uma tecla... escuta... outra tecla... escuta
		Length = 1.3,
		Keys = {
			{ T = 0.22, Ease = "InOut", R = { "C", -0.42, 1.42, -0.3 } },
			{ T = 0.4, Ease = "In", R = { "C", -0.42, 1.2, -0.28 }, Neck = { 2, 64, 0 } },
			{ T = 0.52, Ease = "Out", Neck = { -3, 66, 0 }, L = { "B", -0.96, 1.0, -0.54 } },
			{ T = 0.78, Ease = "InOut", R = { "C", 0.0, 1.4, -0.3 } },
			{ T = 0.96, Ease = "In", R = { "C", 0.0, 1.2, -0.28 }, Neck = { 2, 64, 0 }, L = { "B", -0.96, 0.94, -0.54 }, Root = { -7, 0, 0, 0, -0.8, 0.03 } },
			{ T = 1.08, Ease = "Out", Neck = { -3, 66, 0 } },
			{ T = 1.3, Ease = "InOut", Root = { -7, 0, 0, 0, -0.78, 0 }, Waist = { -9, 20, 0 }, Neck = { 2, 64, 0 }, R = { "C", -0.42, 1.24, -0.28 } },
		},
		Beats = { { 0.4, "Key", 1, { -0.42, 1.2, -0.28 } }, { 0.62, "Sweat", 0.7 }, { 0.96, "Key", 1, { 0, 1.2, -0.28 } } },
	},
	WorkB = { -- um barulho lá fora? congela, olha para trás... nada
		Length = 1.3,
		Keys = {
			{ T = 0.2, Ease = "Linear", Neck = { 2, 64, 0 }, Waist = { -9, 20, 0 }, Root = { -7, 0, 0, 0, -0.78, 0 }, L = { "B", -0.96, 0.94, -0.54 } },
			{ T = 0.36, Ease = "Fast", Root = { -3, 14, 0, 0.05, -0.66, -0.1 }, Waist = { -3, 34, 0 }, Neck = { 4, 86, 0 }, L = { "B", -1.3, 0.5, -0.7 } },
			{ T = 0.72, Ease = "Linear", Neck = { 4, 90, 0 } },
			{ T = 0.86, Ease = "InOut", Root = { -3, 14, 0, 0.05, -0.66, -0.1 }, Waist = { -3, 34, 0 }, Neck = { 6, 58, 0 }, L = { "B", -1.3, 0.5, -0.7 } },
			{ T = 1.3, Ease = "InOut", Root = { -7, 0, 0, 0, -0.78, 0 }, Waist = { -9, 20, 0 }, Neck = { 2, 64, 0 }, R = { "C", -0.42, 1.24, -0.28 }, L = { "B", -0.96, 0.94, -0.54 } },
		},
		Beats = { { 0.3, "Sweat", 0.8 }, { 0.9, "Sweat", 0.6 } },
	},
	Last = { -- a última tecla: clique. Ele arregala, levanta o polegar e dá um passinho para a gaveta passar
		Length = 0.95,
		Keys = {
			{ T = 0.14, Ease = "InOut", R = { "C", -0.2, 1.42, -0.3 } },
			{ T = 0.3, Ease = "In", R = { "C", -0.2, 1.2, -0.28 }, Neck = { 2, 64, 0 }, Root = { -7, 0, 0, 0, -0.78, 0 } },
			{ T = 0.38, Ease = "Fast", Neck = { 8, 60, 0 }, Root = { -5, 0, 0, 0, -0.66, -0.05 }, Waist = { -6, 20, 0 }, L = { "B", -1.0, 1.0, -0.6 } },
			{ T = 0.62, Ease = "Back", L = { "B", -1.35, 0.95, -0.95 }, R = { "C", -0.2, 1.2, -0.28 }, Neck = { 6, 62, 6 } },
			{ T = 0.7, Ease = "Linear", Mark = { 0.25, -3.2, -2.05, 180 }, Root = { -5, 0, 0, 0, -0.66, -0.05 }, Waist = { -6, 20, 0 } },
			{ T = 0.95, Ease = "InOut", Mark = { 0.3, -3.2, -2.45, 180 }, Root = { -2, 0, 0, 0, -0.3, 0 }, Waist = { -4, 6, 0 }, Neck = { -6, 34, 0 }, R = { "B", 0.75, 1.0, -0.95 }, L = { "B", -1.45, -0.6, 0.3 }, LF = { "M", -0.55, 0, 0 } },
		},
		Beats = { { 0.3, "Key", 1, { -0.2, 1.2, -0.28 } }, { 0.36, "Click", 1 }, { 0.95, "Burst", 0.12, { -1.2, 0.2, 0.6 } } },
	},
	Grab = { -- a gaveta vem sozinha, macia; duas pegadas com a ponta dos dedos; e lá vai ele, na ponta dos pés
		Length = 2.0,
		Keys = {
			{ T = 0.42, Ease = "InOut", Drawer = 1 },
			{ T = 0.18, Ease = "InOut", Neck = { -20, 34, 0 }, R = { "B", 0.7, 1.2, -0.95 }, L = { "B", -1.45, -0.75, 0.35 } }, -- a mão no queixo: a gaveta vem sozinha
			{ T = 0.38, Ease = "InOut", R = { "B", 0.7, 1.25, -0.95 }, L = { "B", -1.45, -0.75, 0.35 }, Mark = { 0.3, -3.2, -2.45, 180 }, Root = { -2, 0, 0, 0, -0.2, 0 }, Waist = { -4, 0, 0 }, Neck = { -20, 34, 0 } },
			{ T = 0.4, Ease = "Hold", Bag = 0.01 },
			{ T = 0.55, Ease = "Out", Bag = 0.6 },
			{ T = 0.6, Ease = "InOut", Mark = { 0.5, -3.2, -2.35, 176 }, Root = { -4, 0, 0, 0, -0.12, 0 }, Waist = { -10, -8, 0 }, Neck = { 16, 10, 0 }, R = { "D", -0.35, 0.42, -0.4 }, L = { "D", 0.6, 0.42, -0.4 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.88, Ease = "InOut", Root = { -8, 0, 2, -0.08, 0.03, 0 }, Waist = { -11, 33, 8 }, Neck = { 14, -24, 0 }, R = { "G", 0.3, 1.15, 0.1, 0.35 }, L = { "G", -0.3, 1.15, 0, 0.35 } },
			{ T = 0.96, Ease = "Out", Bag = 0.74 },
			{ T = 1.08, Ease = "InOut", Root = { -5, 0, 0, 0, -0.18, 0 }, Waist = { -11, -8, 0 }, Neck = { 17, 12, 0 }, R = { "D", -0.3, 0.4, -0.35 }, L = { "D", 0.65, 0.4, -0.35 } },
			{ T = 1.32, Ease = "InOut", Root = { -9, 0, 2, -0.16, 0.06, -0.12 }, Waist = { -11, 36, 7 }, Neck = { 14, -26, 0 }, R = { "G", 0.3, 1.35, 0.1, 0.35 }, L = { "G", -0.3, 1.35, 0, 0.35 } },
			{ T = 1.4, Ease = "Out", Bag = 0.95, Mark = { 0.5, -3.2, -2.35, 176 }, BagAt = "Bag" },
			-- (corta) da rua: na ponta dos pés, o dedo na boca, o saco nas costas
			{ T = 1.45, Ease = "Hold", Mark = { -2.3, -3.2, -3.6, 292 }, Root = { -10, 0, 0, 0, 0.0, 0 }, Waist = { -8, 0, 0 }, Neck = { 14, -20, 0 }, R = { "B", 0.95, 0.95, -0.35 }, L = { "B", -0.35, 1.05, -1.0 }, BagAt = { "R", 0, 0, 0.35 }, RF = { "M", 0.4, 0.1, 0.35, -34 }, LF = { "M", -0.4, 0.9, -0.55, -24 } },
			{ T = 1.62, Ease = "InOut", Mark = { -1.7, -3.2, -3.55, 292 }, Root = { -10, 0, 4, 0, 0.05, 0 }, RF = { "M", 0.4, 0.1, 0.5, -34 }, LF = { "M", -0.4, 0.1, -0.5, -34 } },
			{ T = 1.72, Ease = "InOut", Mark = { -1.4, -3.2, -3.5, 292 }, RF = { "M", 0.4, 0.9, -0.3, -24 }, LF = { "M", -0.4, 0.1, 0.0, -34 } },
			{ T = 1.86, Ease = "InOut", Mark = { -0.9, -3.2, -3.45, 292 }, Root = { -10, 0, -4, 0, 0.05, 0 }, RF = { "M", 0.4, 0.1, -0.5, -34 }, LF = { "M", -0.4, 0.1, 0.5, -34 } },
			{ T = 2.0, Ease = "InOut", Mark = { -0.5, -3.2, -3.4, 292 }, RF = { "M", 0.4, 0.1, 0.0, -34 }, LF = { "M", -0.4, 0.9, -0.3, -24 }, Root = { -10, 0, 0, 0, 0.05, 0 } },
		},
		Beats = { { 0.64, "Pull", 1.3 }, { 0.88, "Drop", 0.5 }, { 1.12, "Pull", 1.3 }, { 1.32, "Drop", 0.6 }, { 1.62, "Step", 0.15 }, { 1.86, "Step", 0.15 } },
	},
	Leave = {
		Length = 0.4,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.14, Ease = "InOut", RF = { "M", 0.4, 0.1, 0.4, -34 }, LF = { "M", -0.4, 0.1, -0.4, -34 }, R = { "B", 0.7, 0.75, -1.1 }, L = { "B", -0.7, 0.75, -1.1 } },
			{ T = 0.28, Ease = "InOut", Mark = "Home", RF = { "M", 0.45, 0.2, 0, -20 }, LF = { "M", -0.45, 0, 0 }, Root = { -6, 0, 0, 0, 0, 0 }, Waist = { -4, 0, 0 }, Neck = { 6, 0, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 }, Drawer = 0 },
		},
		Beats = { { 0.14, "Step", 0.15 }, { 0.28, "Step", 0.15 } },
	},
	Shots = {
		-- uma câmera só, o tempo todo de segurar: reta, na mesma velocidade, até o rosto dele
		{ Phase = "Enter", A = { Pos = { 8.2, 2.7, 2.0 }, Look = { 0.2, 0.25, -1.5 }, Fov = 44 }, B = { Pos = { 7.51, 2.51, 1.53 }, Look = { 0.23, 0.37, -1.53 }, Fov = 44.5 }, Ease = "Linear" },
		{ Phase = "Work", A = { Pos = { 7.51, 2.51, 1.53 }, Look = { 0.23, 0.37, -1.53 }, Fov = 44.5 }, B = { Pos = { 4.71, 1.73, -0.36 }, Look = { 0.33, 0.84, -1.67 }, Fov = 46.5 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { 4.71, 1.73, -0.36 }, Look = { 0.33, 0.84, -1.67 }, Fov = 46.5 }, B = { Pos = { 4.05, 1.55, -0.8 }, Look = { 0.35, 0.95, -1.7 }, Fov = 47 }, Ease = "Linear" },
		-- ela continua: a gaveta vem sozinha
		{ Phase = "Grab", From = 0, To = 0.21, A = { Pos = { 4.05, 1.55, -0.8 }, Look = { 0.35, 0.95, -1.7 }, Fov = 47 }, B = { Pos = { 4.0, 1.7, -0.95 }, Look = { 0.3, 0.75, -1.65 }, Fov = 53 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.21, To = 0.725, A = { Pos = { 2.4, 3.2, 3.1 }, Look = { 0.8, 1.2, -1.8 }, Fov = 48, Roll = 0 }, B = { Pos = { 2.1, 2.7, 3.1 }, Look = { 1.05, 1.3, -1.8 }, Fov = 45, Roll = 0 }, Ease = "Linear" },
		-- do lado, rente ao chão: ele vem para a câmera, o caixa aberto lá atrás
		{ Phase = "Grab", From = 0.725, To = 1, A = { Pos = { 7.5, -1.1, -4.4 }, Look = { -2.1, 0.0, -3.5 }, Fov = 45 }, B = { Pos = { 8.1, -1.0, -4.2 }, Look = { -0.6, 0.1, -3.4 }, Fov = 53 }, Ease = "Linear" },
		{ Phase = "Leave", A = { Pos = { 8.1, -1.0, -4.2 }, Look = { -0.6, 0.1, -3.4 }, Fov = 53 }, B = { Pos = { 8.2, -0.9, -4.0 }, Look = { 0.8, 0.1, -3.1 }, Fov = 60 }, Ease = "Linear" },
	},
}

return Acts
