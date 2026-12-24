--[[
	RobActsBig: as cenas do roubo do caixa das cinco lojas grandes (o formato está no Shared/RobActs). O caixa fica em cima do balcão, mais alto
	que o ladrão: ele sobe e trabalha de pé no balcão, do lado do caixa. Medidas no quadro do caixa (studs):
	  escala 2 (Pastelaria, Posto, Eletronicos, Joalheria): o tampo do balcão em y -0.1, de x -14 a 14 e z -3 a 3; o caixa de x -4 a 4 e z -2.7 a
	  2.5, a frente dele em z -2.4 até y 2.6, depois as teclas subindo até y 3.9, a tela até y 6.5; o chão da loja em y -6.3; a luminária em y 9.4
	  escala 1,5 (Quiosque): o tampo em y -0.07, de x -10.5 a 10.5 e z -2.2 a 2.2; o caixa de x -3 a 3 e z -2 a 1.9, alto 3 (a tela até 4.9)
	  a gaveta na escala 2: a frente dela em z -2.35, de x -3.3 a 3.3 e y 0.4 a 1.62 (a fresta de cima); por dentro x até 3, y 0.7, z de -1.1 a -1.7 (no
  quadro D); as teclas de x -2.4 a 2.4: a fila de baixo em y 3.05, z -0.8, a de cima em y 3.78, z 0.52; a tela no meio, y 5.4, z 1.4
  (na escala 1,5, 3/4 disso tudo)
]]

local GUARD_R, GUARD_L = { "B", 0.75, 0.15, -1.05 }, { "B", -0.75, 0.25, -1.15 }

local Acts: { [string]: any } = {}

-- Pastelaria: sobe no balcão e arrebenta o caixa no chute; a última é uma voadora com os dois pés
Acts.Pastelaria = {
	Style = "Kick",
	Side = 1,
	Slide = 1.6, -- o quanto a gaveta sai (studs)
	Bag = { 6.1, -0.1, -2.1, 100 },
	Mouth = { 0, 1.3, -2.2, 0, 2.2 },
	Money = { Bills = 34, Coins = 18, Up = 1 },
	Enter = {
		Length = 0.55,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.75, 0 }, Waist = { -24, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.5, -0.8, 0.7 }, L = { "B", -1.5, -0.8, 0.7 } },
			{ T = 0.4, Ease = "Linear", Arc = 1.7, Mark = { 6.1, -0.1, -0.5, 90 }, Root = { -6, 0, 0, 0, -0.1, 0 }, Waist = { -14, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "B", 1.7, 1.1, -0.5 }, L = { "B", -1.7, 1.1, -0.5 }, RF = { "M", 0.5, 0, 0.1 }, LF = { "M", -0.5, 0, 0.1 } },
			{ T = 0.47, Ease = "Out", Root = { -8, 0, 0, 0, -0.6, 0 }, Waist = { -20, 0, 0 }, Neck = { 16, 0, 0 }, R = GUARD_R, L = GUARD_L },
			{ T = 0.55, Ease = "InOut", Root = { 0, 0, 0, 0, -0.16, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, RF = { "M", 0.45, 0, 0.35 }, LF = { "M", -0.5, 0, -0.25 } },
		},
		Beats = { { 0.12, "Hop", 1 }, { 0.4, "Step", 0.6 } },
	},
	Work = { -- o pisão: joelho no peito, espera um tiquinho e BAM
		Length = 0.62,
		Keys = {
			{ T = 0.17, Ease = "Out", Root = { 8, 0, 0, 0, -0.05, 0.12 }, Waist = { -14, -10, 0 }, Neck = { 6, 8, 0 }, RF = { "M", 0.4, 1.95, -0.75, 40 },
				R = { "B", 1.35, 0.1, 0.35 }, L = { "B", -0.8, 0.45, -1.2 } },
			{ T = 0.25, Ease = "InOut", Root = { 11, 0, 0, 0, -0.05, 0.2 }, RF = { "M", 0.4, 2.15, -0.65, 45 } },
			{ T = 0.33, Ease = "Slam", Root = { 24, 0, 0, 0, -0.05, -0.12 }, Waist = { -6, 14, 0 }, Neck = { -14, -8, 0 }, RF = { "C", 4.05, 1.75, -0.75, 84 },
				R = { "B", 1.75, 0.35, 0.55 }, L = { "B", -1.45, 0.75, -0.9 } },
			{ T = 0.41, Ease = "Linear", Root = { 26, 0, 0, 0, -0.05, -0.1 }, RF = { "C", 4.05, 1.75, -0.75, 84 } },
			{ T = 0.52, Ease = "InOut", Root = { 6, 0, 0, 0, -0.1, 0.05 }, Waist = { -10, 0, 0 }, Neck = { 4, 0, 0 }, RF = { "M", 0.42, 0.75, -0.55, 20 }, R = GUARD_R, L = GUARD_L },
			{ T = 0.62, Ease = "Out", Root = { 0, 0, 0, 0, -0.16, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, RF = { "M", 0.45, 0, 0.35 }, LF = { "M", -0.5, 0, -0.25 } },
		},
		Beats = { { 0.33, "Hit", 0.7, { 4, 1.8, -0.75 } }, { 0.6, "Step", 0.25 } },
	},
	Last = { -- a voadora: recua, agacha, pula e entra com os dois pés
		Length = 0.85,
		Keys = {
			{ T = 0.2, Ease = "Out", Arc = 0.35, Mark = { 8.6, -0.1, -0.5, 90 }, Root = { -4, 0, 0, 0, -0.2, 0 }, RF = { "M", 0.45, 0, 0.3 }, LF = { "M", -0.45, 0, -0.1 } },
			{ T = 0.42, Ease = "InOut", Root = { -22, 0, 0, 0, -1.0, 0.1 }, Waist = { -30, 0, 0 }, Neck = { 34, 0, 0 }, R = { "B", 1.5, -0.5, 1.0 }, L = { "B", -1.5, -0.5, 1.0 } },
			{ T = 0.64, Ease = "Out", Arc = 0.5, Mark = { 7.2, 0.5, -0.5, 90 }, Root = { 42, 0, 0, 0, -0.2, 0 }, Waist = { -26, 0, 0 }, Neck = { -10, 0, 0 },
				RF = { "M", 0.42, 1.7, -1.05, 60 }, LF = { "M", -0.42, 1.7, -1.05, 60 }, R = { "B", 1.7, 0.9, -0.1 }, L = { "B", -1.7, 0.9, -0.1 } },
			{ T = 0.85, Ease = "Slam", Mark = { 6.4, 0.45, -0.5, 90 }, Root = { 74, 0, 0, 0, -0.45, 0 }, Waist = { -14, 0, 0 }, Neck = { -34, 0, 0 },
				RF = { "C", 4.05, 2.2, -1.0, 90 }, LF = { "C", 4.05, 2.2, 0.05, 90 }, R = { "B", 1.75, 1.2, 0.3 }, L = { "B", -1.75, 1.2, 0.3 } },
		},
		Beats = { { 0.2, "Step", 0.3 }, { 0.46, "Hop", 1 }, { 0.85, "Burst", 1.6, { 4, 2.2, -0.5 } } },
	},
	Grab = { -- a gaveta aberta: cai sentado, levanta de um pulo e puxa o dinheiro com as duas mãos para o saco
		Length = 1.8,
		Keys = {
			{ T = 0.09, Ease = "Fast", Drawer = 1.18 },
			{ T = 0.2, Ease = "InOut", Drawer = 1, Mark = { 6.6, -0.1, -0.6, 90 }, Root = { 40, 0, 0, 0, -1.75, 0 }, Waist = { -26, 0, 0 }, Neck = { -6, 0, 0 },
				RF = { "M", 0.5, 0, -1.7, 25 }, LF = { "M", -0.5, 0, -1.7, 25 }, R = { "B", 1.4, -0.9, 0.9 }, L = { "B", -1.4, -0.9, 0.9 } },
			{ T = 0.24, Ease = "Hold", Bag = 0.01 },
			{ T = 0.36, Ease = "Back", Bag = 0.85 },
			{ T = 0.4, Ease = "Out", Arc = 0.5, Mark = { 5.2, -0.1, -1.1, 62 }, Root = { -20, 0, 0, 0, -0.95, 0 }, Waist = { -24, 16, -4 }, Neck = { 12, -8, 0 },
				RF = { "M", 0.55, 0, -0.15 }, LF = { "M", -0.55, 0, 0.1 }, R = { "D", 2.9, 0.9, -1.4 }, L = { "B", -0.9, -0.3, -1.1 } },
			-- direita, esquerda, direita, esquerda
			{ T = 0.56, Ease = "InOut", Root = { -14, 0, 0, 0, -0.85, 0 }, Waist = { -14, -26, 4 }, Neck = { 8, 16, 0 }, R = { "G", -0.4, 1.8, 0.2, 0.9 }, L = { "D", 3.1, 0.95, -0.9 }, Bag = 0.95 },
			{ T = 0.72, Ease = "InOut", Root = { -20, 0, 0, 0, -0.95, -0.1 }, Waist = { -24, 16, -4 }, Neck = { 12, -10, 0 }, R = { "D", 2.8, 0.9, -1.4 }, L = { "G", -0.4, 1.8, 0.2, 0.9 }, Bag = 1.04 },
			{ T = 0.88, Ease = "InOut", Root = { -14, 0, 0, 0, -0.85, 0 }, Waist = { -14, -26, 4 }, Neck = { 8, 16, 0 }, R = { "G", -0.4, 1.8, 0.2, 0.9 }, L = { "D", 3.1, 0.95, -0.9 }, Bag = 1.12 },
			{ T = 1.02, Ease = "InOut", Root = { -26, 0, 0, 0, -1.05, -0.25 }, Waist = { -32, 8, 0 }, Neck = { 16, 0, 0 }, R = { "D", 2.7, 0.8, -1.5 }, L = { "D", 2.8, 0.8, -0.9 }, Bag = 1.18 },
			-- e a braçada, com as duas juntas
			{ T = 1.26, Ease = "InOut", Root = { -6, 0, 0, 0, -0.6, 0 }, Waist = { -6, -34, 0 }, Neck = { 2, 14, 0 }, R = { "G", 0.1, 2.0, 0.2, 1.3 }, L = { "G", -0.6, 2.0, 0.2, 1.3 } },
			{ T = 1.36, Ease = "Back", Bag = 1.34 },
			-- levanta o saco para a câmera, de punho fechado
			{ T = 1.52, Ease = "Back", Root = { 2, 0, 0, 0, -0.1, 0 }, Waist = { 2, -24, 0 }, Neck = { 4, -30, 0 }, R = { "B", 1.75, 0.55, -0.75 }, L = { "B", -1.15, 1.15, -0.75 }, BagAt = { "R", 0, 0, 0 } },
			{ T = 1.62, Ease = "Linear" , Root = { 2, 0, 0, 0, -0.1, 0 }, R = { "B", 1.75, 0.6, -0.75 } },
			-- e joga nas costas
			{ T = 1.8, Ease = "InOut", Root = { -10, 0, 0, 0, -0.6, 0 }, Waist = { -16, 0, 0 }, Neck = { 14, 0, 0 }, R = { "B", 0.9, 0.95, 0.35 }, L = { "B", -1.4, -0.8, 0.5 }, Bag = 0.9 },
		},
		Beats = {
			{ 0.2, "Step", 0.8 }, { 0.44, "Pull", 1 }, { 0.56, "Drop", 0.5 }, { 0.6, "Pull", 1 }, { 0.72, "Drop", 0.6 }, { 0.76, "Pull", 1 }, { 0.88, "Drop", 0.7 },
			{ 1.06, "Pull", 2 }, { 1.26, "Drop", 1 },
		},
	},
	Leave = {
		Length = 0.4,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.3, Ease = "Linear", Arc = 1.1, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "B", 1.1, 0.6, -0.6 }, L = { "B", -1.7, 0.6, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0 },
		},
		Beats = { { 0, "Hop", 0.7 }, { 0.3, "Step", 0.7 } },
	},
	Shots = {
		-- de baixo, do chão da loja: ele sobe no balcão
		{ Phase = "Enter", A = { Pos = { 12.5, -3.6, -12.5 }, Look = { 5.6, -1.4, -3.5 }, Fov = 66, Roll = -4 }, B = { Pos = { 11.6, -2.2, -12.6 }, Look = { 5.2, 2.6, -0.5 }, Fov = 60, Roll = -2 }, Ease = "Out" },
		-- dá a volta nele a cada chute: das costas até a cara
		{ Phase = "Work", A = { Pos = { 10.6, 3.4, -11 }, Look = { 4.8, 2.7, -0.4 }, Fov = 46, Roll = -2 }, B = { Pos = { 1.8, 2.2, -11 }, Look = { 4.6, 2.7, -0.4 }, Fov = 46, Roll = 2 }, Ease = "Linear" },
		-- baixa, de lado: ele recua, e a voadora atravessa a tela até o caixa
		{ Phase = "Last", A = { Pos = { 11, 1.8, -11.6 }, Look = { 6.8, 2.8, -0.5 }, Fov = 48, Roll = -3 }, B = { Pos = { 6.2, 1.0, -10.8 }, Look = { 5.2, 2.8, -0.5 }, Fov = 50, Roll = 5 }, Ease = "InOut" },
		-- o estouro: mais longe, a chuva de notas na tela
		{ Phase = "Grab", From = 0, To = 0.21, A = { Pos = { -1.0, 2.0, -13 }, Look = { 2.8, 2.7, -1 }, Fov = 56, Roll = 4 }, B = { Pos = { -1.2, 2.8, -15 }, Look = { 2.5, 3.1, -1 }, Fov = 56, Roll = 1 }, Ease = "Out" },
		-- por cima da gaveta: as mãos no dinheiro
		{ Phase = "Grab", From = 0.21, To = 0.74, A = { Pos = { -1.4, 6.2, -11.6 }, Look = { 4.0, 1.7, -2.0 }, Fov = 42 }, B = { Pos = { 2.2, 4.8, -12.2 }, Look = { 4.7, 2.3, -1.6 }, Fov = 40, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.74, To = 1, A = { Pos = { 3.2, 2.2, -12.4 }, Look = { 5.4, 2.9, -1.2 }, Fov = 42 }, B = { Pos = { 3.6, 2.0, -11.8 }, Look = { 5.5, 2.9, -1.4 }, Fov = 40 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 6.5, 3.0, -18 }, Look = { 5.6, 0.6, -2.5 }, Fov = 58 }, B = { Pos = { 7, 1.6, -19 }, Look = { 5.6, -1.2, -4 }, Fov = 60 }, Ease = "Out" },
	},
}

-- Posto: o pé de cabra na fresta da gaveta; faísca a cada tranco, a gaveta cede aos poucos; na última ele se pendura no ferro com o corpo todo
Acts.Posto = {
	Style = "Pry",
	Side = -1,
	Slide = 1.6,
	Crack = 0.16,
	Model = "PeDeCabra",
	Tip = { 0, 2.75, -0.7 },
	Bag = { -5.75, -0.1, -2.4, -50 },
	Mouth = { 0, 1.3, -2.2, 0, 2.2 },
	Money = { Bills = 26, Coins = 26, Up = 0.7 },
	Sounds = {
		Hit = { { "Hit_PeDeCabra", 0.55, 0.75 } },
		Burst = { { "Hit_PeDeCabra", 1, 0.65 }, { "Gaveta", 1, 0.8 }, { "Notas", 0.9, 1 } },
	},
	Enter = {
		Length = 0.75,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.75, 0 }, Waist = { -24, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.5, -0.8, 0.7 }, L = { "B", -1.5, -0.8, 0.7 }, Tool = false },
			{ T = 0.14, Ease = "Hold", Tool = { "B", 1.5, 1.9, 0.5, 0.1, -1, 0.2, 0 } },
			{ T = 0.42, Ease = "Linear", Arc = 1.6, Mark = { -6.0, -0.1, -2.2, -66 }, Root = { -6, 0, 0, 0, -0.1, 0 }, Waist = { -12, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "T", 0, 0.3, 0 }, L = { "B", -1.7, 1.1, -0.5 }, RF = { "M", 0.6, 0, -0.35 }, LF = { "M", -0.6, 0, 0.35 }, Tool = { "B", 1.3, 3.2, -0.6, 0, -1, 0, 0 } },
			{ T = 0.5, Ease = "Out", Root = { -8, 0, 0, 0, -0.6, 0 }, Waist = { -18, 0, 0 }, Neck = { 16, 0, 0 } },
			-- finca o ferro na fresta
			{ T = 0.66, Ease = "Slam", Root = { -14, 0, 0, 0, -0.45, -0.1 }, Waist = { -18, -6, 0 }, Neck = { 14, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.9, 0.36, -0.16, 0 }, R = { "T", 0, 1.0, 0 }, L = { "T", 0, 0.1, 0 } },
			{ T = 0.75, Ease = "Out", Root = { -8, 0, 0, 0, -0.25, 0.05 }, Waist = { -10, -6, 0 }, Neck = { 6, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.89, 0.42, -0.16, 0 } },
		},
		Beats = { { 0.12, "Hop", 1 }, { 0.42, "Step", 0.6 }, { 0.66, "Spark", 0.8 } },
	},
	Work = { -- empurra o ferro para baixo com o peso do corpo
		Length = 0.86,
		Keys = {
			{ T = 0.3, Ease = "InOut", Root = { -4, 0, 2, 0, -0.05, -0.1 }, Waist = { -1, 12, 0 }, Neck = { -4, -4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.87, 0.49, -0.16, 0 }, R = { "T", 0, 1.0, 0 }, L = { "T", 0, 0.1, 0 } },
			{ T = 0.46, Ease = "Slam", Root = { -30, 0, 0, 0, -0.75, -0.2 }, Waist = { -30, -6, 0 }, Neck = { 30, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.96, 0.0, -0.22, 0 } },
			{ T = 0.53, Ease = "Linear", Root = { -31, 0, 2, 0, -0.78, -0.2 }, Tool = { "C", -2.7, 1.62, -2.5, -0.96, -0.03, -0.22, 0 } },
			{ T = 0.6, Ease = "Linear", Root = { -30, 0, -2, 0, -0.74, -0.2 }, Waist = { -30, -6, 0 }, Neck = { 30, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.96, 0.01, -0.22, 0 } },
			{ T = 0.86, Ease = "InOut", Root = { -8, 0, 0, 0, -0.25, 0.05 }, Waist = { -10, -6, 0 }, Neck = { 6, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.89, 0.42, -0.16, 0 } },
		},
		Beats = { { 0.3, "Sweat", 0.7 }, { 0.46, "Hit", 0.4 }, { 0.46, "Spark", 1.2 }, { 0.5, "Sweat", 1 }, { 0.58, "Spark", 0.7 } },
	},
	WorkB = { -- cansou: limpa a testa, olha para a porta e volta para o ferro
		Length = 0.86,
		Keys = {
			{ T = 0.2, Ease = "InOut", Root = { 4, 0, 0, 0, -0.05, 0.1 }, Waist = { 4, 16, 0 }, Neck = { 2, 26, 0 }, R = { "B", 1.05, 2.35, -0.5 }, Tool = { "C", -2.7, 1.62, -2.5, -0.89, 0.42, -0.16, 0 } },
			{ T = 0.42, Ease = "InOut", Waist = { 4, 20, 0 }, Neck = { 0, 44, 0 }, R = { "B", 0.35, 2.6, -0.55 } },
			{ T = 0.56, Ease = "InOut", Root = { -4, 0, 2, 0, -0.05, -0.1 }, Waist = { -1, 12, 0 }, Neck = { -4, -4, 0 }, R = { "T", 0, 1.0, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.87, 0.49, -0.16, 0 } },
			{ T = 0.68, Ease = "Slam", Root = { -28, 0, 0, 0, -0.7, -0.2 }, Waist = { -28, -6, 0 }, Neck = { 28, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.96, 0.03, -0.22, 0 } },
			{ T = 0.86, Ease = "InOut", Root = { -8, 0, 0, 0, -0.25, 0.05 }, Waist = { -10, -6, 0 }, Neck = { 6, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.89, 0.42, -0.16, 0 } },
		},
		Beats = { { 0.2, "Sweat", 0.8 }, { 0.42, "Sweat", 1 }, { 0.68, "Hit", 0.4 }, { 0.68, "Spark", 1.2 }, { 0.72, "Sweat", 0.7 } },
	},
	Last = { -- pula em cima do ferro: o corpo todo pendurado, as pernas batendo, até a gaveta estourar
		Length = 1.05,
		Keys = {
			{ T = 0.22, Ease = "InOut", Root = { -14, 0, 0, 0, -0.85, 0.1 }, Waist = { -18, -6, 0 }, Neck = { 28, 4, 0 } },
			{ T = 0.4, Ease = "Out", Arc = 0.4, Mark = { -5.9, 1.0, -2.4, -66 }, Root = { -24, 0, 0, 0, 0, 0 }, Waist = { -30, -4, 0 }, Neck = { 24, 4, 0 }, RF = { "M", 0.5, 0.5, 0.9, -30 }, LF = { "M", -0.5, 0.2, 0.5, -20 },
				Tool = { "C", -2.7, 1.62, -2.5, -0.89, 0.4, -0.18, 0 } },
			{ T = 0.56, Ease = "InOut", Mark = { -5.9, 0.75, -2.4, -66 }, RF = { "M", 0.5, 0.2, 0.3, 0 }, LF = { "M", -0.5, 0.8, 1.1, -40 }, Tool = { "C", -2.7, 1.62, -2.5, -0.92, 0.27, -0.2, 0 } },
			{ T = 0.72, Ease = "InOut", Mark = { -5.9, 0.6, -2.4, -66 }, RF = { "M", 0.5, 0.9, 1.1, -40 }, LF = { "M", -0.5, 0.2, 0.3, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.94, 0.17, -0.21, 0 } },
			{ T = 0.88, Ease = "InOut", Mark = { -5.9, 0.45, -2.4, -66 }, RF = { "M", 0.5, 0.2, 0.4, 0 }, LF = { "M", -0.5, 0.8, 1.1, -40 }, Tool = { "C", -2.7, 1.62, -2.5, -0.95, 0.08, -0.22, 0 } },
			{ T = 1.05, Ease = "Slam", Mark = { -5.9, -0.1, -2.4, -66 }, Root = { -34, 0, 0, 0, -0.9, -0.1 }, Waist = { -36, -4, 0 }, Neck = { 34, 4, 0 }, RF = { "M", 0.6, 0, -0.1 }, LF = { "M", -0.6, 0, 0.5 },
				Tool = { "C", -2.7, 1.62, -2.6, -0.95, -0.14, -0.22, 0 } },
		},
		Beats = { { 0.28, "Hop", 1 }, { 0.42, "Spark", 1 }, { 0.5, "Sweat", 0.9 }, { 0.6, "Spark", 1 }, { 0.76, "Spark", 1.3 }, { 0.9, "Spark", 1.3 }, { 1.05, "Burst", 1.4, { -2.7, 1.5, -2.6 } } },
	},
	Grab = { -- o ferro voa longe; duas braçadas grandes, de abraçar o dinheiro
		Length = 1.85,
		Keys = {
			{ T = 0.08, Ease = "Fast", Drawer = 1.2 },
			{ T = 0.18, Ease = "InOut", Drawer = 1 },
			{ T = 0.02, Ease = "Hold", R = { "B", 1.3, 0.9, -0.9 }, L = { "B", -1.3, 0.9, -0.9 } },
			{ T = 0.2, Ease = "Out", Root = { 12, 0, 0, 0, -0.3, 0.3 }, Waist = { 10, 0, 0 }, Neck = { -6, 0, 0 }, R = { "B", 1.7, 1.3, -0.5 }, L = { "B", -1.7, 1.3, -0.5 }, Mark = { -5.9, -0.1, -2.2, -66 } },
			{ T = 0.3, Ease = "Hold", Bag = 0.01 },
			{ T = 0.42, Ease = "Back", Bag = 0.85 },
			{ T = 0.34, Ease = "Out", Arc = 2.2, Tool = { "C", -9.5, 1.4, -6.5, 0.6, -0.6, 0.5, 300 } },
			{ T = 0.36, Ease = "Hold", Tool = false },
			-- a primeira braçada
			{ T = 0.44, Ease = "InOut", Mark = { -5.0, -0.1, -1.7, -64 }, Root = { -30, 0, 0, 0, -1.05, -0.2 }, Waist = { -30, -8, 0 }, Neck = { 34, 4, 0 }, RF = { "M", 0.6, 0, 0.1 }, LF = { "M", -0.6, 0, 0.2 },
				R = { "D", -2.9, 0.9, -0.8 }, L = { "D", -2.95, 0.9, -1.6 } },
			{ T = 0.7, Ease = "InOut", Root = { -8, 0, 2, -0.1, -0.88, 0.3 }, Waist = { -10, 48, 0 }, Neck = { 6, -18, 0 }, R = { "G", 0.3, 1.8, 0, 1.1 }, L = { "G", -0.3, 1.8, 0, 1.1 } },
			{ T = 0.78, Ease = "Back", Bag = 1.08 },
			-- a segunda
			{ T = 0.94, Ease = "InOut", Root = { -32, 0, 0, 0, -1.1, -0.25 }, Waist = { -32, -10, 0 }, Neck = { 36, 4, 0 }, R = { "D", -2.8, 0.85, -0.8 }, L = { "D", -2.85, 0.85, -1.6 } },
			{ T = 1.2, Ease = "InOut", Mark = { -5.0, -0.1, -1.7, -64 }, Root = { -6, 0, 0, 0, -0.7, 0.1 }, Waist = { -8, 44, 0 }, Neck = { 4, -14, 0 }, R = { "G", 0.3, 2.0, 0, 1.2 }, L = { "G", -0.3, 2.0, 0, 1.2 } },
			{ T = 1.3, Ease = "Back", Bag = 1.3, BagAt = "Bag" },
			-- o saco no ombro e a continência para a câmera
			{ T = 1.54, Ease = "Back", Mark = { -6.5, -0.1, -1.8, -6 }, Root = { 2, 0, 0, 0, -0.1, 0 }, Waist = { 2, -4, 0 }, Neck = { 2, -2, 0 }, L = { "B", -1.35, 0.95, -0.55 }, R = { "B", 0.95, 1.72, -0.5 }, BagAt = { "L", 0, 0, 0.35 } },
			{ T = 1.66, Ease = "Linear", Neck = { 2, -2, 0 }, R = { "B", 0.95, 1.72, -0.5 } },
			{ T = 1.75, Ease = "Out", Neck = { -5, -2, 0 }, R = { "B", 1.45, 1.7, -0.95 } },
			{ T = 1.85, Ease = "Linear", Neck = { 0, -2, 0 } },
		},
		Beats = { { 0.05, "Step", 0.7 }, { 0.48, "Pull", 2 }, { 0.7, "Drop", 0.8 }, { 0.98, "Pull", 1.6 }, { 1.2, "Drop", 1 } },
	},
	Leave = {
		Length = 0.42,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.08, Ease = "Out", Root = { -10, 0, 0, 0, -0.6, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 } },
			{ T = 0.32, Ease = "Linear", Arc = 1.1, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "B", 1.7, 0.6, -0.3 }, L = { "B", -1.1, 0.6, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0 },
		},
		Beats = { { 0.08, "Hop", 0.7 }, { 0.32, "Step", 0.7 } },
	},
	Shots = {
		{ Phase = "Enter", A = { Pos = { 0.5, -3.6, -14.5 }, Look = { -4.4, -0.7, -4 }, Fov = 68, Roll = 3 }, B = { Pos = { -0.8, 0.2, -12.4 }, Look = { -4.2, 2.9, -2 }, Fov = 54, Roll = 0 }, Ease = "Out" },
		-- de perto, na ponta do ferro
		{ Phase = "Work", From = 0, To = 0.34, A = { Pos = { 0.4, 1.6, -10.5 }, Look = { -4.3, 2.9, -2.4 }, Fov = 50, Roll = -3 }, B = { Pos = { -0.6, 1.2, -9.8 }, Look = { -4.3, 2.9, -2.4 }, Fov = 48, Roll = -5 }, Ease = "Linear" },
		-- do outro lado do caixa: a cara dele fazendo força, a cada empurrão mais perto
		{ Phase = "Work", From = 0.34, To = 1, A = { Pos = { 0.8, 4.4, -9.8 }, Look = { -4.5, 3.4, -2.0 }, Fov = 48, Roll = 2 }, B = { Pos = { -1.9, 3.7, -9.4 }, Look = { -4.9, 3.5, -2.0 }, Fov = 46, Roll = -1 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { -2.2, 0.8, -11.5 }, Look = { -4.4, 3.0, -2 }, Fov = 52, Roll = 3 }, B = { Pos = { -2.8, 0.6, -10.4 }, Look = { -4.4, 2.8, -2 }, Fov = 50, Roll = -5 }, Ease = "In" },
		{ Phase = "Grab", From = 0, To = 0.2, A = { Pos = { 1.5, 2.0, -13 }, Look = { -2.6, 2.7, -1 }, Fov = 56, Roll = -4 }, B = { Pos = { 1.2, 3.2, -15 }, Look = { -2.5, 3.1, -1 }, Fov = 56, Roll = -1 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.2, To = 0.72, A = { Pos = { -2.4, 5.9, -10.0 }, Look = { -4.3, 2.5, -1.9 }, Fov = 48 }, B = { Pos = { -4.4, 4.7, -10.2 }, Look = { -5.2, 3.0, -1.6 }, Fov = 46, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.72, To = 1, A = { Pos = { -5.9, 3.2, -12.4 }, Look = { -6.3, 3.3, -1.7 }, Fov = 42 }, B = { Pos = { -6.3, 3.3, -10.4 }, Look = { -6.4, 3.5, -1.7 }, Fov = 38 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { -6.5, 3.0, -18 }, Look = { -5.6, 0.6, -2.5 }, Fov = 58 }, B = { Pos = { -7, 1.6, -19 }, Look = { -5.6, -1.2, -4 }, Fov = 60 }, Ease = "Out" },
	},
}

-- Quiosque: a sacudida. Sobe todo atrapalhado, abraça o caixa e chacoalha até as moedas pularem; na última levanta um lado e solta. Depois
-- senta na beira do balcão e tira o dinheiro da gaveta com as duas mãos, como pipoca do balde
Acts.Quiosque = {
	Style = "Hug",
	Side = 1,
	Slide = 1.2,
	Bag = { 5.7, -0.07, -1.5, 20 },
	Mouth = { 0, 1.0, -1.75, 0, 1.6 },
	Money = { Bills = 6, Coins = 56, Up = 0.45 },
	Sounds = {
		Hit = { { "Hit_Soco", 0.5, 0.8 } },
		Pour = { { "Tchaching", 0.35, 1.35 } },
		Burst = { { "Hit_TacoAluminio", 0.9, 0.7 }, { "Gaveta", 1, 0.85 }, { "Tchaching", 0.8, 0.9 } },
		Drop = { { "Tchaching", 0.4, 1.2 } },
	},
	Enter = { -- pula, fica pendurado de barriga na beira do balcão, esperneia e sobe
		Length = 0.85,
		Keys = {
			{ T = 0.1, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.7, 0 }, Waist = { -20, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.5, -0.8, 0.7 }, L = { "B", -1.5, -0.8, 0.7 } },
			{ T = 0.28, Ease = "Out", Arc = 0.3, Mark = { 4.6, -2.7, -3.0, 180 }, Root = { -34, 0, 0, 0, 0, 0 }, Waist = { -34, 0, 0 }, Neck = { 40, 0, 0 },
				R = { "C", 3.8, 0, -1.0 }, L = { "C", 5.4, 0, -1.0 }, RF = { "M", 0.5, 0.3, 0.8, -30 }, LF = { "M", -0.5, 0, 0.3, 0 } },
			{ T = 0.38, Ease = "InOut", RF = { "M", 0.55, 0.1, 0.2, 0 }, LF = { "M", -0.5, 0.7, 1.2, -40 } },
			{ T = 0.48, Ease = "InOut", Mark = { 4.6, -2.0, -2.8, 180 }, RF = { "M", 0.55, 0.9, 1.2, -40 }, LF = { "M", -0.5, 0.2, 0.3, 0 }, R = { "C", 3.8, 0, -0.9 }, L = { "C", 5.4, 0, -0.9 } },
			{ T = 0.64, Ease = "InOut", Arc = 0.5, Mark = { 4.5, -0.07, -0.6, 130 }, Root = { -30, 0, 0, 0, -1.0, 0 }, Waist = { -26, 0, 0 }, Neck = { 30, 0, 0 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 },
				R = { "B", 1.4, -0.2, -1.0 }, L = { "B", -1.4, -0.2, -1.0 } },
			-- o abraço
			{ T = 0.85, Ease = "Back", Mark = { 4.15, -0.07, 0, 90 }, Root = { -16, 0, 0, 0, -0.95, 0 }, Waist = { -24, 0, 0 }, Neck = { 30, 0, 0 }, R = { "C", 2.55, 1.75, -1.9 }, L = { "C", 2.55, 1.75, 1.95 } },
		},
		Beats = { { 0.1, "Hop", 1 }, { 0.28, "Hit", 0.25, { 4.6, -0.6, -2.4 } }, { 0.64, "Step", 0.5 } },
	},
	Work = { -- para lá e para cá
		Length = 0.56,
		Keys = {
			{ T = 0.13, Ease = "InOut", Lift = { 0, 6, 9, 0.2, 0.42, 0 }, Root = { -12, 0, 9, 0, -0.75, 0.35 }, Waist = { -18, 0, 5 }, Neck = { 28, 0, -8 }, R = { "C", 2.55, 1.75, -1.9 }, L = { "C", 2.55, 1.75, 1.95 } },
			{ T = 0.27, Ease = "InOut", Lift = { 0, -6, -8, -0.25, 0.4, 0 }, Root = { -24, 0, -9, 0, -1.0, -0.2 }, Waist = { -26, 0, -5 }, Neck = { 34, 0, 8 } },
			{ T = 0.41, Ease = "InOut", Lift = { 0, 6, 9, 0.2, 0.42, 0 }, Root = { -12, 0, 9, 0, -0.75, 0.35 }, Waist = { -18, 0, 5 }, Neck = { 28, 0, -8 } },
			{ T = 0.56, Ease = "InOut", Lift = { 0, 0, 0 }, Root = { -16, 0, 0, 0, -0.95, 0 }, Waist = { -24, 0, 0 }, Neck = { 30, 0, 0 } },
		},
		Beats = { { 0.13, "Pour", 0.8 }, { 0.2, "Sweat", 0.8 }, { 0.27, "Pour", 0.8 }, { 0.41, "Pour", 0.8 }, { 0.48, "Sweat", 0.8 } },
	},
	WorkB = { -- levanta do balcão e bate com força, duas vezes
		Length = 0.56,
		Keys = {
			{ T = 0.15, Ease = "Out", Lift = { 0, 0, 5, 0.1, 0.85, 0 }, Root = { -4, 0, 0, 0, -0.35, 0.25 }, Waist = { -10, 0, 0 }, Neck = { 16, 0, 0 } },
			{ T = 0.25, Ease = "Slam", Lift = { 0, 0, 0 }, Root = { -20, 0, 0, 0, -1.05, 0 }, Waist = { -28, 0, 0 }, Neck = { 36, 0, 0 } },
			{ T = 0.4, Ease = "Out", Lift = { 0, 0, -5, -0.1, 0.7, 0 }, Root = { -4, 0, 0, 0, -0.4, 0.25 }, Waist = { -10, 0, 0 }, Neck = { 16, 0, 0 } },
			{ T = 0.5, Ease = "Slam", Lift = { 0, 0, 0 }, Root = { -20, 0, 0, 0, -1.05, 0 }, Waist = { -28, 0, 0 }, Neck = { 36, 0, 0 } },
			{ T = 0.56, Ease = "Out", Root = { -16, 0, 0, 0, -0.95, 0 }, Waist = { -24, 0, 0 }, Neck = { 30, 0, 0 } },
		},
		Beats = { { 0.12, "Sweat", 0.9 }, { 0.25, "Hit", 0.4, { 2.6, -0.1, -2.2 } }, { 0.26, "Pour", 1.2 }, { 0.38, "Sweat", 0.9 }, { 0.5, "Hit", 0.4, { 2.6, -0.1, -2.2 } }, { 0.51, "Pour", 1.2 } },
	},
	Last = { -- pega por baixo, levanta um lado tremendo de peso e solta
		Length = 0.95,
		Keys = {
			{ T = 0.18, Ease = "InOut", Root = { -26, 0, 0, 0, -1.5, 0.1 }, Waist = { -30, 0, 0 }, Neck = { 40, 0, 0 }, R = { "C", 3.0, 0.25, -1.0 }, L = { "C", 3.0, 0.25, 1.0 }, RF = { "M", 0.65, 0, 0.1 }, LF = { "M", -0.65, 0, 0.1 } },
			{ T = 0.44, Ease = "Out", Mark = { 3.7, -0.07, 0, 90 }, Lift = { 0, 0, 24, -0.26, 1.22, 0 }, Root = { -8, 0, 0, 0, -0.65, 0.1 }, Waist = { 4, 0, 0 }, Neck = { 4, 0, 0 } },
			{ T = 0.52, Ease = "Linear", Lift = { 0, 2, 26, -0.3, 1.31, 0 }, Root = { -6, 0, 3, 0, -0.6, 0.1 } },
			{ T = 0.6, Ease = "Linear", Lift = { 0, -2, 24, -0.26, 1.22, 0 }, Root = { -8, 0, -3, 0, -0.65, 0.1 } },
			{ T = 0.68, Ease = "Linear", Lift = { 0, 2, 27, -0.33, 1.36, 0 }, Root = { -5, 0, 3, 0, -0.55, 0.1 } },
			{ T = 0.76, Ease = "Linear", Mark = { 3.7, -0.07, 0, 90 }, Lift = { 0, 0, 26, -0.3, 1.31, 0 }, Root = { -6, 0, 0, 0, -0.6, 0.1 }, Waist = { 5, 0, 0 }, R = { "C", 3.0, 0.25, -1.0 }, L = { "C", 3.0, 0.25, 1.0 } },
			{ T = 0.95, Ease = "Slam", Mark = { 4.5, -0.07, 0, 90 }, Lift = { 0, 0, 0 }, Root = { 16, 0, 0, 0, -0.35, 0.5 }, Waist = { 12, 0, 0 }, Neck = { -14, 0, 0 }, R = { "B", 1.7, 1.2, -0.5 }, L = { "B", -1.7, 1.2, -0.5 } },
		},
		Beats = { { 0.44, "Pour", 0.6 }, { 0.46, "Sweat", 1.2 }, { 0.6, "Pour", 0.6 }, { 0.66, "Sweat", 1 }, { 0.95, "Burst", 1, { 0.2, 0.5, -2.1 } } },
	},
	Grab = { -- senta na beira do balcão; a gaveta de um lado, o saco do outro
		Length = 1.9,
		Keys = {
			{ T = 0.07, Ease = "Fast", Drawer = 1.2 },
			{ T = 0.18, Ease = "InOut", Drawer = 1 },
			{ T = 0.14, Ease = "Out", Root = { 14, 0, 0, 0, -0.4, 0.5 }, Waist = { 10, 0, 0 }, R = { "B", 1.7, 1.3, -0.4 }, L = { "B", -1.7, 1.3, -0.4 } },
			{ T = 0.26, Ease = "Hold", Bag = 0.01 },
			{ T = 0.38, Ease = "Back", Bag = 0.8 },
			{ T = 0.4, Ease = "InOut", Arc = 0.7, Mark = { 3.75, -0.07, -2.0, 14 }, Root = { -14, 0, 11, 0, -2.08, 0 }, Waist = { -18, 40, 6 }, Neck = { 12, -34, 0 }, RF = { "M", 0.55, -1.15, -1.35, -10 }, LF = { "M", -0.55, -1.15, -1.35, -10 },
				R = { "D", 2.2, 0.8, -1.25 }, L = { "D", 2.25, 0.8, -0.75 } },
			-- três braçadas com as duas mãos: tira de um lado, joga no saco do outro, olhando para a rua
			{ T = 0.58, Ease = "InOut", Root = { 5, 0, -11, 0, -2.1, 0 }, Waist = { -2, -40, -6 }, Neck = { 2, 26, 4 }, R = { "G", 0.2, 1.6, -0.1, 1.0 }, L = { "G", -0.45, 1.6, -0.1, 1.0 }, RF = { "M", 0.55, -1.0, -1.65, 15 }, LF = { "M", -0.55, -1.2, -1.2, -10 } },
			{ T = 0.66, Ease = "Back", Bag = 0.95 },
			{ T = 0.75, Ease = "InOut", Root = { -14, 0, 11, 0, -2.08, 0 }, Waist = { -18, 40, 6 }, Neck = { 12, -34, 0 }, R = { "D", 2.2, 0.8, -1.25 }, L = { "D", 2.25, 0.8, -0.75 }, RF = { "M", 0.55, -1.2, -1.2, -10 }, LF = { "M", -0.55, -1.0, -1.65, 15 } },
			{ T = 0.92, Ease = "InOut", Root = { 5, 0, -11, 0, -2.1, 0 }, Waist = { -2, -40, -6 }, Neck = { 2, 26, 4 }, R = { "G", 0.2, 1.75, -0.1, 1.0 }, L = { "G", -0.45, 1.75, -0.1, 1.0 }, RF = { "M", 0.55, -1.0, -1.65, 15 }, LF = { "M", -0.55, -1.2, -1.2, -10 } },
			{ T = 1.0, Ease = "Back", Bag = 1.1 },
			{ T = 1.07, Ease = "InOut", Root = { -14, 0, 11, 0, -2.08, 0 }, Waist = { -18, 40, 6 }, Neck = { 12, -34, 0 }, R = { "D", 2.2, 0.75, -1.25 }, L = { "D", 2.25, 0.75, -0.75 }, RF = { "M", 0.55, -1.2, -1.2, -10 }, LF = { "M", -0.55, -1.0, -1.65, 15 } },
			{ T = 1.26, Ease = "InOut", Mark = { 3.75, -0.07, -2.0, 14 }, Root = { 5, 0, -11, 0, -2.1, 0 }, Waist = { -2, -40, -6 }, Neck = { 2, 26, 4 }, R = { "G", 0.2, 1.95, -0.1, 1.1 }, L = { "G", -0.45, 1.95, -0.1, 1.1 } },
			{ T = 1.34, Ease = "Back", Bag = 1.24, BagAt = "Bag" },
			-- abraça o saco e balança as pernas
			{ T = 1.52, Ease = "InOut", Mark = { 3.75, -0.07, -2.0, 0 }, Root = { 0, 0, 0, 0, -2.1, 0 }, Waist = { 2, 0, 5 }, Neck = { 4, 0, 10 }, R = { "B", 0.98, -0.65, -1.35 }, L = { "B", -0.98, -0.65, -1.35 }, BagAt = { "B", 0, -1.7, -1.2 }, RF = { "M", 0.55, -0.95, -1.75, 20 }, LF = { "M", -0.55, -1.2, -1.2, -10 } },
			{ T = 1.7, Ease = "InOut", Waist = { 2, 0, -5 }, Neck = { 4, 0, -10 }, RF = { "M", 0.55, -1.2, -1.2, -10 }, LF = { "M", -0.55, -0.95, -1.75, 20 } },
			{ T = 1.9, Ease = "InOut", Waist = { 2, 0, 4 }, Neck = { 4, 0, 8 }, RF = { "M", 0.55, -0.95, -1.75, 20 }, LF = { "M", -0.55, -1.2, -1.2, -10 } },
		},
		Beats = { { 0.43, "Pull", 1.5 }, { 0.58, "Drop", 0.6 }, { 0.78, "Pull", 1.5 }, { 0.92, "Drop", 0.7 }, { 1.1, "Pull", 1.7 }, { 1.26, "Drop", 1 } },
	},
	Leave = { -- escorrega do balcão
		Length = 0.35,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.24, Ease = "In", Mark = "Home", Root = { -8, 0, 0, 0, -0.4, 0 }, Waist = { -10, 0, 0 }, Neck = { 8, 0, 0 }, R = { "B", 1.4, 0.4, -0.7 }, L = { "B", -1.6, 0.5, -0.4 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.35, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0 },
		},
		Beats = { { 0.02, "Hop", 0.6 }, { 0.24, "Step", 0.8 } },
	},
	Shots = {
		{ Phase = "Enter", A = { Pos = { -1.0, -1.6, -13 }, Look = { 3.4, -0.8, -2.5 }, Fov = 60, Roll = -3 }, B = { Pos = { -2.4, 1.6, -11.5 }, Look = { 2.6, 1.9, -0.5 }, Fov = 50, Roll = 0 }, Ease = "InOut" },
		-- por cima do caixa, de frente para a cara dele
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { -5.2, 5.0, -8.6 }, Look = { 2.0, 2.5, -0.3 }, Fov = 44, Roll = 3 }, B = { Pos = { -5.4, 4.5, -7.4 }, Look = { 2.2, 2.6, -0.2 }, Fov = 42, Roll = -2 }, Ease = "Linear" },
		-- mais perto: a bochecha no caixa, o suor, a força
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { -2.6, 4.7, -5.0 }, Look = { 3.0, 3.0, 0.1 }, Fov = 46, Roll = -3 }, B = { Pos = { -2.0, 4.4, -4.6 }, Look = { 3.1, 3.0, 0.1 }, Fov = 44, Roll = 3 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { -1.5, 1.4, -11 }, Look = { 2.4, 2.4, -0.2 }, Fov = 48, Roll = 3 }, B = { Pos = { 0, 0.9, -10 }, Look = { 2.4, 2.4, -0.2 }, Fov = 50, Roll = -4 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0, To = 0.17, A = { Pos = { -1.0, 1.4, -11 }, Look = { 1.6, 1.9, -1 }, Fov = 54, Roll = 4 }, B = { Pos = { -1.2, 1.9, -12.5 }, Look = { 1.6, 2.2, -1 }, Fov = 54, Roll = 1 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.17, To = 0.68, A = { Pos = { 3.0, 2.6, -11.5 }, Look = { 3.8, 1.8, -1.6 }, Fov = 46 }, B = { Pos = { 4.6, 2.0, -10.5 }, Look = { 4.0, 1.8, -1.6 }, Fov = 42, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.68, To = 1, A = { Pos = { 4.4, 1.7, -10.7 }, Look = { 3.9, 1.7, -1.9 }, Fov = 44 }, B = { Pos = { 4.0, 1.6, -9.9 }, Look = { 3.8, 1.68, -1.9 }, Fov = 43 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 5.0, 1.4, -16 }, Look = { 4.4, -0.6, -2.5 }, Fov = 54 }, B = { Pos = { 5.2, 0.2, -17 }, Look = { 4.4, -1.8, -4 }, Fov = 56 }, Ease = "Out" },
	},
}

-- Eletronicos: o hacker. Salto mortal, gruda o aparelho no caixa e digita; na última, um toque só, vira de costas de braços cruzados e a gaveta
-- estoura atrás dele. Depois puxa as notas uma mão depois da outra, como uma corda, e larga o aparelho no chão sem olhar
Acts.Eletronicos = {
	Style = "Hack",
	Side = -1,
	Slide = 1.6,
	Model = "DecodEpico",
	Tip = { 0, 0, 0.2 },
	Bag = { -7.4, -0.1, -2.1, -30 },
	Mouth = { 0, 1.3, -2.2, 0, 2.2 },
	Money = { Bills = 34, Coins = 12, Up = 0.8 },
	Light = { -5.5, 5.6, -7.5, 20, 2.6, 215, 225, 255 }, -- a loja é escura: uma luz de cinema na frente dele { x, y, z, alcance, brilho, r, g, b }
	Sounds = {
		Hit = { { "Hit_Chinelo", 0.5, 1.2 } },
		Key = { { "Decoder", 0.16, 2.2 } },
		Click = { { "Decoder", 0.9, 0.7 } },
		Burst = { { "Gaveta", 1, 1.05 }, { "Hit_TacoAluminio", 0.6, 0.7 }, { "Notas", 0.9, 1 }, { "Tchaching", 0.8, 0.8 } },
		Pull = { { "Notas", 0.3, 1.8 } },
	},
	Enter = { -- salto mortal para cima do balcão, e o aparelho colado do lado das teclas
		Length = 0.8,
		Keys = {
			{ T = 0.1, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.8, 0 }, Waist = { -26, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.4, -0.9, 0.8 }, L = { "B", -1.4, -0.9, 0.8 } },
			{ T = 0.28, Ease = "Linear", Waist = { -46, 0, 0 }, Neck = { -20, 0, 0 }, R = { "B", 0.7, -0.6, -1.1 }, L = { "B", -0.7, -0.6, -1.1 }, RF = { "M", 0.4, 1.6, -0.5, 0 }, LF = { "M", -0.4, 1.6, -0.5, 0 } },
			{ T = 0.44, Ease = "Linear", Arc = 2.0, Mark = { -5.2, -0.1, -0.9, -80 }, Root = { -368, 0, 0, 0, -0.4, 0 }, Waist = { -20, 0, 0 }, Neck = { 14, 0, 0 }, R = { "B", 1.6, 0.6, -0.4 }, L = { "B", -1.6, 0.6, -0.4 },
				RF = { "M", 0.55, 0, 0 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.445, Ease = "Hold", Root = { -8, 0, 0, 0, -0.4, 0 } },
			{ T = 0.52, Ease = "Out", Root = { -8, 0, 0, 0, -0.7, 0 }, Waist = { -18, 0, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.49, Ease = "Hold", Tool = false },
			{ T = 0.5, Ease = "Hold", Tool = { "B", 1.1, 1.5, -0.4, 0, -1, 0, 180 } },
			{ T = 0.66, Ease = "Slam", Mark = { -4.75, -0.1, -0.7, -82 }, Root = { -14, 0, 0, 0, -0.2, 0 }, Waist = { -14, 10, 0 }, Neck = { 6, 10, 0 }, Tool = { "C", -2.85, 3.42, -0.45, 0, -0.48, -0.876, 180 }, R = { "C", -3.0, 4.05, -0.1 }, L = { "B", -1.1, 0.4, -0.9 } },
			{ T = 0.8, Ease = "Out", Root = { -10, 0, 0, 0, -0.1, 0 }, Waist = { -12, 0, 0 }, Neck = { 4, 26, 0 }, R = { "C", -3.0, 4.45, 0.15 }, L = { "C", -3.65, 3.75, -1.05 } },
		},
		Beats = { { 0.1, "Hop", 1 }, { 0.44, "Step", 0.8 }, { 0.66, "Hit", 0.25, { -2.9, 3.6, -0.6 } }, { 0.67, "Click", 0.6, { -2.9, 3.7, -0.7 } } },
	},
	Work = { -- os dedos voando: a mão de trás no visor, a da frente nos botões da beirada
		Length = 0.84,
		Keys = {
			{ T = 0.07, Ease = "Slam", R = { "C", -2.9, 4.15, 0.1 }, L = { "C", -3.6, 3.95, -1.05 } },
			{ T = 0.14, Ease = "InOut", R = { "C", -2.7, 4.5, 0.2 }, L = { "C", -3.6, 3.55, -1.2 } },
			{ T = 0.21, Ease = "InOut", R = { "C", -2.7, 4.15, 0.15 }, L = { "C", -3.7, 3.9, -0.85 }, Root = { -11, 0, 2, 0, -0.13, 0 } },
			{ T = 0.28, Ease = "InOut", R = { "C", -3.0, 4.45, 0.1 }, L = { "C", -3.7, 3.6, -0.95 } },
			{ T = 0.35, Ease = "InOut", R = { "C", -3.05, 4.1, 0.05 }, L = { "C", -3.55, 3.95, -1.15 } },
			{ T = 0.42, Ease = "InOut", R = { "C", -2.8, 4.5, 0.2 }, L = { "C", -3.55, 3.5, -1.25 }, Root = { -11, 0, -2, 0, -0.13, 0 } },
			{ T = 0.49, Ease = "InOut", R = { "C", -2.8, 4.15, 0.15 }, L = { "C", -3.65, 3.9, -0.95 } },
			{ T = 0.56, Ease = "InOut", R = { "C", -3.0, 4.45, 0.15 }, L = { "C", -3.65, 3.6, -1.0 } },
			{ T = 0.63, Ease = "InOut", R = { "C", -2.9, 4.1, 0.05 }, L = { "C", -3.6, 3.95, -1.05 }, Root = { -11, 0, 2, 0, -0.13, 0 } },
			{ T = 0.7, Ease = "InOut", R = { "C", -2.7, 4.5, 0.2 }, L = { "C", -3.6, 3.55, -1.2 } },
			{ T = 0.84, Ease = "Out", Root = { -10, 0, 0, 0, -0.1, 0 }, Waist = { -12, 0, 0 }, Neck = { 4, 26, 0 }, R = { "C", -3.0, 4.45, 0.15 }, L = { "C", -3.65, 3.75, -1.05 } },
		},
		Beats = { { 0.07, "Key", 1 }, { 0.14, "Key", 1 }, { 0.21, "Key", 1 }, { 0.28, "Key", 1 }, { 0.35, "Key", 1 }, { 0.42, "Key", 1 }, { 0.49, "Key", 1 }, { 0.56, "Key", 1 }, { 0.63, "Key", 1 }, { 0.7, "Key", 1 }, { 0.2, "Sweat", 0.7 }, { 0.55, "Sweat", 0.9 } },
	},
	WorkB = { -- uma mão só digita; a outra faz sombra nos olhos, espiando a porta
		Length = 0.84,
		Keys = {
			{ T = 0.18, Ease = "InOut", Root = { -2, 0, 0, 0, -0.05, 0.1 }, Waist = { -4, 22, 0 }, Neck = { 2, 44, 0 }, L = { "B", -1.1, 2.4, -0.45 }, R = { "C", -3.0, 4.1, 0.1 } },
			{ T = 0.26, Ease = "InOut", R = { "C", -3.0, 4.45, 0.15 } },
			{ T = 0.34, Ease = "InOut", R = { "C", -3.0, 4.1, 0.1 } },
			{ T = 0.42, Ease = "InOut", Neck = { 2, 26, 0 }, R = { "C", -3.0, 4.45, 0.15 } },
			{ T = 0.5, Ease = "InOut", R = { "C", -3.0, 4.1, 0.1 } },
			{ T = 0.6, Ease = "InOut", Root = { -2, 0, 0, 0, -0.05, 0.1 }, Waist = { -4, 22, 0 }, Neck = { 2, 48, 0 }, L = { "B", -1.1, 2.4, -0.45 }, R = { "C", -3.0, 4.45, 0.15 } },
			{ T = 0.68, Ease = "InOut", R = { "C", -3.0, 4.1, 0.1 } },
			{ T = 0.84, Ease = "InOut", Root = { -10, 0, 0, 0, -0.1, 0 }, Waist = { -12, 0, 0 }, Neck = { 4, 26, 0 }, R = { "C", -3.0, 4.45, 0.15 }, L = { "C", -3.65, 3.75, -1.05 } },
		},
		Beats = { { 0.18, "Key", 1 }, { 0.22, "Bang", 1 }, { 0.34, "Key", 1 }, { 0.4, "Sweat", 1 }, { 0.5, "Key", 1 }, { 0.68, "Key", 1 } },
	},
	Last = { -- levanta o dedo, olha para a câmera, um toque só, vira de costas e cruza os braços
		Length = 1.35,
		Keys = {
			{ T = 0.22, Ease = "InOut", Root = { 2, 0, 0, 0, -0.05, 0.05 }, Waist = { 4, 14, 0 }, Neck = { 0, 44, 0 }, R = { "B", 1.15, 2.3, -0.5 }, L = { "B", -1.35, -0.45, -0.5 } },
			{ T = 0.52, Ease = "Linear", Waist = { 5, 16, 0 }, Neck = { 2, 50, 6 }, R = { "B", 1.15, 2.45, -0.45 } },
			{ T = 0.62, Ease = "Slam", Root = { -6, 0, 0, 0, -0.1, -0.05 }, Waist = { -8, -6, 0 }, Neck = { 6, 48, 6 }, R = { "C", -3.0, 4.1, 0.0 } },
			{ T = 0.72, Ease = "Linear", R = { "C", -3.0, 4.1, 0.0 }, Mark = { -4.75, -0.1, -0.7, -82 } },
			{ T = 0.98, Ease = "InOut", Mark = { -6.1, -0.1, -1.6, 2 }, Root = { 3, 0, 0, 0, -0.05, 0 }, Waist = { 4, 0, 0 }, Neck = { 2, 0, 0 }, R = { "B", -0.45, -0.3, -0.95 }, L = { "B", 0.45, 0.0, -1.1 }, RF = { "M", 0.65, 0, 0 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 1.18, Ease = "InOut", Neck = { -6, 0, 0 } },
			{ T = 1.35, Ease = "InOut", Neck = { 4, 0, 0 } },
		},
		Beats = { { 0.62, "Key", 1 }, { 0.63, "Click", 1, { -2.9, 3.8, -0.7 } }, { 0.98, "Step", 0.3 }, { 1.35, "Burst", 1.3, { -1.5, 1.4, -2.5 } } },
	},
	Grab = { -- nem pisca; apanha o aparelho no ar sem olhar e puxa a fileira de notas, mão por mão
		Length = 1.95,
		Keys = {
			{ T = 0.09, Ease = "Fast", Drawer = 1.18 },
			{ T = 0.2, Ease = "InOut", Drawer = 1 },
			{ T = 0.1, Ease = "Linear", Neck = { 4, 0, 0 }, L = { "B", 0.45, 0.0, -1.1 } },
			{ T = 0.34, Ease = "Linear", Arc = 2.6, Tool = { "B", -1.55, 1.75, -0.35, 0, -1, 0, 540 } },
			{ T = 0.34, Ease = "InOut", L = { "B", -1.45, 1.55, -0.35 }, R = { "B", -0.45, -0.3, -0.95 }, Neck = { 0, 0, 8 }, Root = { 3, 0, 0, 0, -0.05, 0 }, Waist = { 4, 0, 0 }, Mark = { -6.1, -0.1, -1.6, 2 } },
			{ T = 0.46, Ease = "InOut", Tool = { "B", -1.3, -0.6, 0.3, 0, -1, 0, 540 }, L = { "B", -1.3, -0.7, 0.3 } },
			{ T = 0.47, Ease = "Hold", Tool = false },
			{ T = 0.4, Ease = "Hold", Bag = 0.01 },
			{ T = 0.52, Ease = "Back", Bag = 0.8 },
			-- mão por mão, de joelho no balcão, olhando para a câmera
			{ T = 0.58, Ease = "InOut", Mark = { -4.7, -0.1, -2.2, -70 }, Root = { -18, 0, 0, 0, -1.15, 0 }, Waist = { -16, -16, 0 }, Neck = { 20, 50, 0 }, RF = { "M", 0.55, 0, -0.75 }, LF = { "M", -0.5, 0.1, 1.05, -60 },
				R = { "D", -2.9, 1.3, -0.95 }, L = { "B", -0.5, 0.1, -0.9 } },
			{ T = 0.71, Ease = "InOut", Root = { -18, 0, 1, 0, -1.17, 0.03 }, Waist = { -15, 10, 0 }, Neck = { 16, 38, 0 }, L = { "D", -2.95, 1.35, -1.4 }, R = { "B", 0.9, 0.5, -0.6 } },
			{ T = 0.84, Ease = "InOut", Root = { -18, 0, 0, 0, -1.15, 0 }, Waist = { -16, -16, 0 }, Neck = { 20, 50, 0 }, R = { "D", -2.9, 1.3, -0.95 }, L = { "B", -0.9, 0.5, -0.6 }, Bag = 0.95 },
			{ T = 0.97, Ease = "InOut", Root = { -18, 0, 1, 0, -1.17, 0.03 }, Waist = { -15, 10, 0 }, Neck = { 16, 38, 0 }, L = { "D", -2.95, 1.3, -1.4 }, R = { "B", 0.9, 0.5, -0.6 } },
			{ T = 1.1, Ease = "InOut", Root = { -18, 0, 0, 0, -1.15, 0 }, Waist = { -16, -16, 0 }, Neck = { 20, 50, 0 }, R = { "D", -2.9, 1.3, -0.95 }, L = { "B", -0.9, 0.5, -0.6 }, Bag = 1.1 },
			{ T = 1.23, Ease = "InOut", Mark = { -4.7, -0.1, -2.2, -70 }, Root = { -6, 0, 0, 0, -0.8, 0.2 }, Waist = { -8, 16, 0 }, Neck = { 8, 34, 0 }, L = { "B", -1.0, 0.8, -0.5 }, R = { "B", 0.9, 0.5, -0.6 } },
			{ T = 1.32, Ease = "Back", Bag = 1.3, BagAt = "Bag" },
			-- o saco numa mão, o aparelho na outra: solta e nem olha
			{ T = 1.35, Ease = "Hold", Tool = false },
			{ T = 1.36, Ease = "Hold", Tool = { "B", 1.0, -0.6, 0.2, 0, -1, 0, 180 } },
			{ T = 1.54, Ease = "Back", Mark = { -7.1, -0.1, -1.9, 0 }, Root = { 3, 0, 0, 0, -0.05, 0 }, Waist = { 4, 0, 0 }, Neck = { 2, 0, -8 }, L = { "B", -1.75, 0.35, -0.6 }, BagAt = { "L", 0, 0, 0 }, R = { "B", 1.75, 0.95, -0.85 }, Tool = { "B", 1.75, 0.3, -0.95, 0, -1, 0, 180 }, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.6, 0, 0 } },
			{ T = 1.66, Ease = "Linear", R = { "B", 1.75, 0.95, -0.85 }, Tool = { "B", 1.75, 0.3, -0.95, 0, -1, 0, 180 } },
			{ T = 1.72, Ease = "Out", R = { "B", 1.8, 1.1, -0.85 } },
			{ T = 1.82, Ease = "In", Tool = { "C", -5.4, 0.15, -2.85, 0.2, -0.3, 1, 200 } },
			{ T = 1.95, Ease = "Linear", Arc = 0.5, Tool = { "C", -5.2, 0.1, -2.9, 0.9, -0.1, 0.4, 260 }, Neck = { 6, 0, -8 } },
		},
		Beats = { { 0.34, "Click", 0.4 }, { 0.6, "Pull", 1.6 }, { 0.73, "Pull", 1.6 }, { 0.86, "Pull", 1.6 }, { 0.9, "Drop", 0.6 }, { 0.99, "Pull", 1.6 }, { 1.12, "Pull", 1.6 }, { 1.3, "Drop", 1 }, { 1.82, "Step", 0.3 } },
	},
	Leave = {
		Length = 0.42,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0, Tool = false },
			{ T = 0.08, Ease = "Out", Root = { -10, 0, 0, 0, -0.6, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 } },
			{ T = 0.32, Ease = "Linear", Arc = 1.1, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "B", 1.7, 0.6, -0.3 }, L = { "B", -1.1, 0.6, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, Drawer = 0 },
		},
		Beats = { { 0.08, "Hop", 0.7 }, { 0.32, "Step", 0.7 } },
	},
	Shots = {
		{ Phase = "Enter", A = { Pos = { -1.5, -3.0, -15 }, Look = { -4.0, -1.2, -4 }, Fov = 64, Roll = -4 }, B = { Pos = { 0.6, 3.6, -11 }, Look = { -3.6, 3.2, -1 }, Fov = 50, Roll = 0 }, Ease = "InOut" },
		-- de cima, o visor e os dedos
		{ Phase = "Work", From = 0, To = 0.3, A = { Pos = { 0.6, 6.4, -7.8 }, Look = { -3.7, 3.7, -0.8 }, Fov = 42, Roll = 3 }, B = { Pos = { -0.8, 6.0, -7.6 }, Look = { -3.8, 3.8, -0.8 }, Fov = 38, Roll = 0 }, Ease = "Linear" },
		-- de lado, devagar, até a cara dele
		{ Phase = "Work", From = 0.3, To = 1, A = { Pos = { 2.2, 3.6, -12 }, Look = { -3.0, 3.5, -1 }, Fov = 44, Roll = -1 }, B = { Pos = { 0.2, 4.0, -9.4 }, Look = { -3.8, 3.9, -0.9 }, Fov = 40, Roll = 1 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { -1.6, 3.6, -11 }, Look = { -4.0, 3.9, -1 }, Fov = 46, Roll = 0 }, B = { Pos = { -5.2, 2.2, -12 }, Look = { -4.7, 3.1, -1.4 }, Fov = 46, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0, To = 0.24, A = { Pos = { -5.2, 2.2, -12 }, Look = { -4.7, 3.1, -1.4 }, Fov = 46, Roll = 0 }, B = { Pos = { -5.4, 2.2, -13.5 }, Look = { -4.6, 3.3, -1.4 }, Fov = 48, Roll = 0 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.24, To = 0.64, A = { Pos = { -2.2, 5.4, -10.4 }, Look = { -4.6, 2.3, -2.2 }, Fov = 46 }, B = { Pos = { -3.6, 4.4, -10.2 }, Look = { -5.0, 2.5, -2.2 }, Fov = 44, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.64, To = 1, A = { Pos = { -6.2, 2.4, -12.8 }, Look = { -6.7, 2.95, -1.8 }, Fov = 46 }, B = { Pos = { -6.6, 2.4, -11.8 }, Look = { -6.7, 2.95, -1.8 }, Fov = 45 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { -6.5, 3.0, -18 }, Look = { -5.6, 0.6, -2.5 }, Fov = 58 }, B = { Pos = { -7, 1.6, -19 }, Look = { -5.6, -1.2, -4 }, Fov = 60 }, Ease = "Out" },
	},
}

-- Joalheria: o mestre do maçarico. Escorrega de joelhos pelo balcão, corta uma rodela na parede do caixa, sopra o bico, dá um toquinho e a
-- rodela cai. O braço some no buraco até o ombro, depois vão as duas mãos; no fim, uma reverência
Acts.Joalheria = {
	Style = "Torch",
	Side = 1,
	Slide = 0,
	Model = "Macarico",
	Tip = { 0, 2.0, -0.53 }, -- a boca do bico no desenho dele (art/blender/Macarico.py)
	Cut = { 4.02, 1.9, -0.35, 0.72 },
	Cash = { 3.75, 1.85, -0.35 },
	Bag = { 6.7, -0.1, -1.35, 20 },
	Mouth = { 4.2, 1.7, -0.45, -52, 0.5 },
	Money = { Bills = 30, Coins = 22, Up = 0.1 }, -- um jorro que não para, baixo e para a frente: o rosto dele fica livre
	Sounds = {
		Hit = { { "Smoke", 0.4, 2.2 } },
		Click = { { "Hit_TacoAluminio", 0.35, 1.7 } },
		Spark = { { "Smoke", 0.35, 1.5 } },
		Pour = { { "Notas", 0.45, 1.3 } },
		Burst = { { "Hit_TacoAluminio", 0.8, 0.55 }, { "Notas", 1, 0.9 }, { "Tchaching", 0.8, 0.8 }, { "LevelUp", 0.35, 1.2 } },
		Pull = { { "Notas", 0.4, 1.4 } },
	},
	Enter = { -- pula e escorrega de joelhos pelo balcão, de braços abertos; saca o maçarico e acende
		Length = 0.95,
		Keys = {
			{ T = 0.1, Ease = "Out", Mark = "Home", Root = { -12, 0, 0, 0, -0.75, 0 }, Waist = { -20, 0, 0 }, Neck = { 20, 0, 0 }, R = { "B", 1.5, -0.8, 0.7 }, L = { "B", -1.5, -0.8, 0.7 } },
			{ T = 0.36, Ease = "Linear", Arc = 1.6, Mark = { 9.6, -0.1, 0.2, 80 }, Root = { 6, 0, 0, 0, -1.15, 0 }, Waist = { 8, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 1.7, 0.7, -0.2 }, L = { "B", -1.7, 0.7, -0.2 },
				RF = { "M", 0.5, 0.05, 1.1, -70 }, LF = { "M", -0.5, 0.05, 1.1, -70 } },
			{ T = 0.68, Ease = "Out", Mark = { 6.7, -0.1, 1.5, 62 }, Root = { 14, 0, 0, 0, -1.15, 0.1 }, Waist = { 10, 0, 0 }, Neck = { -6, -30, 0 }, R = { "B", 1.75, 0.9, -0.3 }, L = { "B", -1.75, 0.9, -0.3 },
				RF = { "M", 0.5, 0.05, 1.1, -70 }, LF = { "M", -0.5, 0.05, 1.1, -70 } },
			{ T = 0.69, Ease = "Hold", Tool = false },
			{ T = 0.7, Ease = "Hold", Tool = { "B", 1.5, 0.4, -0.9, 0, -1, 0, 90 } },
			{ T = 0.95, Ease = "Out", Mark = { 6.5, -0.1, 1.45, 58 }, Root = { -6, 0, 0, 0, -1.15, 0 }, Waist = { -10, 4, 0 }, Neck = { 4, -34, 0 }, Tool = { "O", 0.14, 0, 0, 0.57, 0, 0.82, 90 }, R = { "T", 0, 0, 0 }, L = { "B", -1.05, 2.35, -0.6 },
				RF = { "M", 0.5, 0.1, 1.05, -60 }, LF = { "M", -0.55, 0, -0.75 } },
		},
		Beats = { { 0.1, "Hop", 1 }, { 0.36, "Step", 1 }, { 0.93, "Spark", 1.2 } },
	},
	Work = { -- a mão do maçarico anda com a chama; a outra faz aba acima dos olhos e o suor pinga
		Length = 0.9,
		Keys = {
			{ T = 0.3, Ease = "InOut", Root = { -7, 0, 2, 0, -1.15, 0 }, Waist = { -12, 6, 2 }, Neck = { 2, -40, -6 }, L = { "B", -0.95, 2.4, -0.68 } },
			{ T = 0.6, Ease = "InOut", Root = { -5, 0, -2, 0, -1.15, 0 }, Waist = { -8, 2, -2 }, Neck = { 6, -28, 5 }, L = { "B", -1.1, 2.3, -0.6 } },
			{ T = 0.9, Ease = "InOut", Root = { -6, 0, 0, 0, -1.15, 0 }, Waist = { -10, 4, 0 }, Neck = { 4, -34, 0 }, L = { "B", -1.05, 2.35, -0.6 }, Tool = { "O", 0.14, 0, 0, 0.57, 0, 0.82, 90 }, R = { "T", 0, 0, 0 } },
		},
		Beats = { { 0.12, "Sweat", 0.8 }, { 0.3, "Spark", 0.7 }, { 0.5, "Sweat", 1 }, { 0.66, "Spark", 0.7 }, { 0.82, "Sweat", 0.7 } },
	},
	WorkB = { -- enxuga a testa e espia a porta, sem desgrudar a chama
		Length = 0.9,
		Keys = {
			{ T = 0.2, Ease = "InOut", Root = { -3, 0, 0, 0, -1.12, 0.05 }, Waist = { -5, 4, 0 }, Neck = { 6, -50, 4 }, L = { "B", -0.95, 2.3, -0.65 } },
			{ T = 0.45, Ease = "InOut", Neck = { 6, -62, -4 }, L = { "B", -0.35, 2.6, -0.55 } },
			{ T = 0.62, Ease = "InOut", Neck = { 6, -56, 0 }, L = { "B", -1.45, 1.6, -0.6 } },
			{ T = 0.9, Ease = "InOut", Root = { -6, 0, 0, 0, -1.15, 0 }, Waist = { -10, 4, 0 }, Neck = { 4, -34, 0 }, L = { "B", -1.05, 2.35, -0.6 }, Tool = { "O", 0.14, 0, 0, 0.57, 0, 0.82, 90 }, R = { "T", 0, 0, 0 } },
		},
		Beats = { { 0.15, "Sweat", 1 }, { 0.3, "Spark", 0.6 }, { 0.5, "Bang", 0.9, { 8.0, 4.0, 1.2 } }, { 0.62, "Sweat", 0.8 }, { 0.74, "Spark", 0.7 } },
	},
	Last = { -- apaga, sopra o bico feito pistoleiro e dá um toquinho na rodela
		Length = 1.45,
		Keys = {
			{ T = 0.3, Ease = "InOut", Root = { 2, 0, 0, 0, -1.1, 0.1 }, Waist = { 2, -18, 0 }, Neck = { 0, -14, 0 }, Tool = { "B", 0.3, 1.12, -1.3, 0.15, -1, 0.1, 0 }, R = { "T", 0, 0, 0 }, L = { "B", -1.2, -0.3, -0.7 } },
			{ T = 0.42, Ease = "InOut", Neck = { 8, -14, 6 }, Waist = { 5, -18, 0 } },
			{ T = 0.52, Ease = "Slam", Neck = { -8, -14, 0 }, Waist = { -2, -18, 0 } },
			{ T = 0.74, Ease = "Linear", Neck = { -6, -14, 0 }, Tool = { "B", 0.3, 1.12, -1.3, 0.15, -1, 0.1, 0 } },
			{ T = 1.02, Ease = "InOut", Mark = { 5.4, -0.1, 0.75, 48 }, Root = { -10, 0, 0, 0, -1.15, 0 }, Waist = { -10, 2, 0 }, Neck = { 4, -26, 4 }, Tool = { "B", 1.5, 1.9, -0.4, 0.2, -1, 0.1, 40 }, L = { "C", 4.9, 2.3, 0.1 } },
			{ T = 1.16, Ease = "InOut", L = { "C", 5.0, 2.35, 0.1 } },
			{ T = 1.3, Ease = "Slam", L = { "C", 4.3, 1.95, -0.25 }, Mark = { 5.4, -0.1, 0.75, 48 } },
			{ T = 1.45, Ease = "Out", Root = { 2, 0, 0, 0, -1.1, 0.1 }, Waist = { 2, -4, 0 }, Neck = { 0, -34, 8 }, L = { "B", -1.0, 0.7, -0.9 } },
		},
		Beats = { { 0.54, "Hit", 0.14, { 5.0, 3.15, -0.5 } }, { 1.3, "Click", 1, { 4.2, 1.9, -0.35 } }, { 1.45, "Burst", 0.2, { 4.2, 1.9, -0.35 } } },
	},
	Grab = {
		Length = 1.95,
		Keys = {
			-- joga o maçarico por cima do ombro e ele cai em pé, sem ninguém olhar
			{ T = 0.06, Ease = "In", Tool = { "B", 1.5, 1.9, -0.4, 0.2, -1, 0.1, 40 }, R = { "T", 0, 0, 0 } },
			{ T = 0.14, Ease = "Linear", Tool = { "C", 7.6, 5.0, 0.9, 1, -0.2, 0, 40 }, R = { "B", 1.6, 1.7, 0.2 } },
			{ T = 0.21, Ease = "Linear", Tool = { "C", 8.3, 5.2, 1.0, 0.2, 1, 0, 40 } },
			{ T = 0.28, Ease = "Linear", Tool = { "C", 8.9, 4.4, 1.0, -1, 0.2, 0, 40 } },
			{ T = 0.35, Ease = "Linear", Tool = { "C", 9.2, 2.96, 1.0, 0, -1, 0, 40 } },
			{ T = 0.16, Ease = "Out", Root = { 8, 0, 0, 0, -1.0, 0.2 }, Waist = { 6, -10, 0 }, Neck = { -4, -24, 0 }, L = { "B", -1.6, 1.2, -0.4 } },
			{ T = 0.24, Ease = "Hold", Bag = 0.01 },
			{ T = 0.36, Ease = "Back", Bag = 0.8 },
			-- o braço some no buraco até o ombro, o rosto colado no caixa
			{ T = 0.4, Ease = "InOut", Mark = { 5.5, -0.1, 0.45, 42 }, Root = { -10, 0, 8, 0, -1.2, 0 }, Waist = { -12, 22, 6 }, Neck = { 8, -34, 6 }, L = { "D", -0.35, -0.05, 0 }, R = { "B", 1.5, 0.3, -0.7 } },
			{ T = 0.52, Ease = "InOut", Mark = { 5.5, -0.1, 0.45, 42 }, L = { "D", -0.5, -0.2, 0.1 }, Neck = { 8, -38, 14 } },
			{ T = 0.61, Ease = "InOut", L = { "B", -0.6, -0.4, -1.2 } },
			-- vira para a câmera e joga no saco
			{ T = 0.7, Ease = "InOut", Mark = { 5.6, -0.1, 0.35, 2 }, Root = { -8, 0, -6, 0, -1.1, 0 }, Waist = { -10, -34, -4 }, Neck = { 6, 22, 0 }, L = { "G", -0.4, 1.7, 0.1, 0.9 }, R = { "B", 1.5, 0.3, -0.7 } },
			{ T = 0.78, Ease = "Back", Bag = 0.95 },
			-- agora com as duas
			{ T = 0.9, Ease = "InOut", Mark = { 5.5, -0.1, 0.45, 42 }, Root = { -14, 0, 6, 0, -1.2, 0 }, Waist = { -16, 34, 4 }, Neck = { 10, -38, 0 }, R = { "D", 0.0, -0.15, -0.3 }, L = { "D", -0.1, 0.0, 0.3 } },
			{ T = 1.02, Ease = "InOut", R = { "B", 0.4, -0.45, -1.25 }, L = { "B", -0.4, -0.45, -1.25 } },
			{ T = 1.14, Ease = "InOut", Mark = { 5.6, -0.1, 0.35, 2 }, Root = { -6, 0, -6, 0, -1.0, 0 }, Waist = { -10, -34, -4 }, Neck = { 6, 22, 0 }, R = { "G", 0.3, 1.9, 0.2, 1.1 }, L = { "G", -0.45, 1.8, 0.15, 1.1 } },
			{ T = 1.18, Ease = "Hold", Mark = { 5.6, -0.1, 0.35, 2 } },
			{ T = 1.22, Ease = "Back", Bag = 1.3, BagAt = "Bag" },
			-- a reverência
			{ T = 1.46, Ease = "InOut", Mark = { 7.0, -0.1, -1.6, -24 }, Root = { 2, 0, 0, 0, -0.05, 0 }, Waist = { 4, 0, 0 }, Neck = { 0, 10, 0 }, L = { "B", -1.75, 0.6, -0.5 }, BagAt = { "L", 0, 0, 0 }, R = { "B", 0.2, 0.5, -1.05 }, RF = { "M", 0.45, 0, 0.3 }, LF = { "M", -0.5, 0, -0.1 } },
			{ T = 1.66, Ease = "InOut", Root = { -20, 0, 0, 0, -0.25, 0.35 }, Waist = { -42, 0, 0 }, Neck = { -6, 14, 0 }, R = { "B", 1.75, 0.6, -0.1 }, RF = { "M", 0.5, 0, 0.75, 0 } },
			{ T = 1.8, Ease = "InOut", Root = { -14, 0, 0, 0, -0.2, 0.3 }, Waist = { -30, 0, 0 }, Neck = { 36, 18, 8 }, R = { "B", 1.8, 0.8, -0.1 } },
			{ T = 1.95, Ease = "InOut", Root = { -8, 0, 0, 0, -0.15, 0.2 }, Waist = { -18, 0, 0 }, Neck = { 22, 20, 8 }, R = { "B", 1.8, 0.9, -0.1 } },
		},
		Beats = { { 0.1, "Pour", 1 }, { 0.2, "Pour", 1 }, { 0.3, "Pour", 0.9 }, { 0.35, "Click", 0.3, { 9.2, 0.2, 1.0 } }, { 0.5, "Pull", 1.2 }, { 0.7, "Drop", 0.7 }, { 0.94, "Pull", 2 }, { 1.14, "Drop", 1 }, { 1.46, "Step", 0.4 } },
	},
	Leave = {
		Length = 0.42,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0, Tool = false },
			{ T = 0.08, Ease = "Out", Root = { -10, 0, 0, 0, -0.6, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 } },
			{ T = 0.32, Ease = "Linear", Arc = 1.1, Mark = "Home", Root = { -8, 0, 0, 0, -0.1, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "B", 1.7, 0.6, -0.3 }, L = { "B", -1.1, 0.6, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.42, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.08, "Hop", 0.7 }, { 0.32, "Step", 0.7 } },
	},
	Shots = {
		{ Phase = "Enter", A = { Pos = { 12.5, -2.4, -13.4 }, Look = { 6.5, 0.7, -3 }, Fov = 66, Roll = 4 }, B = { Pos = { 10.5, 2.8, -8 }, Look = { 5.2, 2.7, 0 }, Fov = 50, Roll = 0 }, Ease = "InOut" },
		-- a rodela acesa bem de perto, os respingos voando, e a câmera abre até a cara dele
		{ Phase = "Work", From = 0, To = 0.42, A = { Pos = { 8.6, 1.7, -4.9 }, Look = { 4.7, 2.3, 0.0 }, Fov = 48, Roll = -4 }, B = { Pos = { 8.0, 2.3, -7.2 }, Look = { 5.2, 3.0, 0.5 }, Fov = 46, Roll = 1 }, Ease = "Linear" },
		-- colada no rosto: o brilho da chama, o suor, o olho na porta
		{ Phase = "Work", From = 0.42, To = 1, A = { Pos = { 6.6, 4.0, -6.4 }, Look = { 5.7, 3.3, 0.6 }, Fov = 48, Roll = 2 }, B = { Pos = { 7.6, 3.5, -6.0 }, Look = { 5.6, 3.3, 0.6 }, Fov = 46, Roll = -2 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { 9.4, 3.0, -7.8 }, Look = { 5.2, 2.8, 0.3 }, Fov = 44, Roll = 0 }, B = { Pos = { 8.4, 2.4, -8.4 }, Look = { 4.9, 2.6, 0.2 }, Fov = 43, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0, To = 0.17, A = { Pos = { 9.0, 1.8, -9 }, Look = { 5.8, 2.4, 0 }, Fov = 50, Roll = 3 }, B = { Pos = { 9.4, 2.2, -10 }, Look = { 6.2, 2.7, 0 }, Fov = 52, Roll = 1 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.17, To = 0.65, A = { Pos = { 9.4, 3.2, -8.6 }, Look = { 5.8, 2.2, -0.2 }, Fov = 46 }, B = { Pos = { 8.2, 3.0, -9.0 }, Look = { 6.0, 2.3, -0.4 }, Fov = 46, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.65, To = 1, A = { Pos = { 7.6, 2.2, -12.5 }, Look = { 6.7, 2.7, -1.6 }, Fov = 46 }, B = { Pos = { 7.2, 2.0, -11.8 }, Look = { 6.8, 2.85, -1.6 }, Fov = 45 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { 7.5, 3.0, -18 }, Look = { 5.6, 0.6, -2.5 }, Fov = 58 }, B = { Pos = { 8, 1.6, -19 }, Look = { 5.6, -1.2, -4 }, Fov = 60 }, Ease = "Out" },
	},
}

return Acts
