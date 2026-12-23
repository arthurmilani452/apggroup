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
	Bag = { -6.3, -0.1, -1.9, -70 },
	Mouth = { 0, 1.3, -2.2, 0, 2.2 },
	Money = { Bills = 30, Coins = 26, Up = 0.9 },
	Sounds = {
		Hit = { { "Hit_PeDeCabra", 0.55, 0.75 } },
		Burst = { { "Hit_PeDeCabra", 1, 0.65 }, { "Gaveta", 1, 0.8 }, { "Notas", 0.9, 1 } },
	},
	Enter = {
		Length = 0.75,
		Keys = {
			{ T = 0.12, Ease = "Out", Mark = "Home", Root = { -14, 0, 0, 0, -0.75, 0 }, Waist = { -24, 0, 0 }, Neck = { 24, 0, 0 }, R = { "B", 1.5, -0.8, 0.7 }, L = { "B", -1.5, -0.8, 0.7 }, Tool = false },
			{ T = 0.14, Ease = "Hold", Tool = { "B", 1.5, 1.9, 0.5, 0.1, -1, 0.2, 0 } },
			{ T = 0.42, Ease = "Linear", Arc = 1.6, Mark = { -6.2, -0.1, -1.7, -78 }, Root = { -6, 0, 0, 0, -0.1, 0 }, Waist = { -12, 0, 0 }, Neck = { 6, 0, 0 },
				R = { "T", 0, 0.1, 0 }, L = { "B", -1.7, 1.1, -0.5 }, RF = { "M", 0.55, 0, 0.3 }, LF = { "M", -0.55, 0, -0.35 }, Tool = { "B", 1.3, 3.2, -0.6, 0, -1, 0, 0 } },
			{ T = 0.5, Ease = "Out", Root = { -8, 0, 0, 0, -0.6, 0 }, Waist = { -18, 0, 0 }, Neck = { 16, 0, 0 } },
			-- finca o ferro na fresta
			{ T = 0.66, Ease = "Slam", Root = { -10, 0, 0, 0, -0.35, -0.1 }, Waist = { -16, -8, 0 }, Neck = { 10, 6, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.8, 0.5, -0.3, 0 }, L = { "T", 0, 1.0, 0 } },
			{ T = 0.75, Ease = "Out", Root = { -4, 0, 0, 0, -0.2, 0.1 }, Waist = { -6, -8, 0 }, Neck = { 2, 6, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.78, 0.56, -0.28, 0 } },
		},
		Beats = { { 0.12, "Hop", 1 }, { 0.42, "Step", 0.6 }, { 0.66, "Spark", 0.8 } },
	},
	Work = { -- empurra o ferro para baixo com o peso do corpo
		Length = 0.86,
		Keys = {
			{ T = 0.3, Ease = "InOut", Root = { 2, 0, 0, 0, -0.05, 0.25 }, Waist = { 6, -8, 0 }, Neck = { -8, 6, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.74, 0.62, -0.26, 0 }, R = { "T", 0, 0.1, 0 }, L = { "T", 0, 1.0, 0 } },
			{ T = 0.46, Ease = "Slam", Root = { -26, 0, 0, 0, -0.75, -0.35 }, Waist = { -30, -6, 0 }, Neck = { 26, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.86, 0.12, -0.5, 0 } },
			{ T = 0.53, Ease = "Linear", Root = { -27, 0, 2, 0, -0.78, -0.35 }, Tool = { "C", -2.7, 1.62, -2.5, -0.86, 0.09, -0.5, 0 } },
			{ T = 0.6, Ease = "Linear", Root = { -26, 0, -2, 0, -0.74, -0.35 }, Waist = { -30, -6, 0 }, Neck = { 26, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.86, 0.13, -0.5, 0 } },
			{ T = 0.86, Ease = "InOut", Root = { -4, 0, 0, 0, -0.2, 0.1 }, Waist = { -6, -8, 0 }, Neck = { 2, 6, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.78, 0.56, -0.28, 0 } },
		},
		Beats = { { 0.46, "Hit", 0.4 }, { 0.46, "Spark", 1.2 }, { 0.58, "Spark", 0.7 } },
	},
	WorkB = { -- cansou: limpa a testa, olha para a porta e volta para o ferro
		Length = 0.86,
		Keys = {
			{ T = 0.2, Ease = "InOut", Root = { 4, 0, 0, 0, -0.05, 0.1 }, Waist = { 4, 20, 0 }, Neck = { 4, 48, 0 }, L = { "B", -0.15, 1.75, -0.75 }, Tool = { "C", -2.7, 1.62, -2.5, -0.78, 0.56, -0.28, 0 } },
			{ T = 0.4, Ease = "InOut", Waist = { 4, 22, 0 }, Neck = { 0, 62, 0 }, L = { "B", 0.45, 1.8, -0.75 } },
			{ T = 0.56, Ease = "InOut", Root = { 0, 0, 0, 0, -0.05, 0.2 }, Waist = { 4, -8, 0 }, Neck = { -4, 6, 0 }, L = { "T", 0, 1.0, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.74, 0.62, -0.26, 0 } },
			{ T = 0.68, Ease = "Slam", Root = { -24, 0, 0, 0, -0.7, -0.3 }, Waist = { -28, -6, 0 }, Neck = { 24, 4, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.86, 0.14, -0.5, 0 } },
			{ T = 0.86, Ease = "InOut", Root = { -4, 0, 0, 0, -0.2, 0.1 }, Waist = { -6, -8, 0 }, Neck = { 2, 6, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.78, 0.56, -0.28, 0 } },
		},
		Beats = { { 0.68, "Hit", 0.4 }, { 0.68, "Spark", 1.2 } },
	},
	Last = { -- pula em cima do ferro: o corpo todo pendurado, as pernas batendo, até a gaveta estourar
		Length = 1.05,
		Keys = {
			{ T = 0.22, Ease = "InOut", Root = { -14, 0, 0, 0, -0.95, 0.2 }, Waist = { -22, -6, 0 }, Neck = { 30, 6, 0 } },
			{ T = 0.4, Ease = "Out", Arc = 0.5, Mark = { -5.9, 1.0, -2.2, -78 }, Root = { -20, 0, 0, 0, 0, 0 }, Waist = { -30, -4, 0 }, Neck = { 20, 4, 0 }, RF = { "M", 0.5, 0.5, 0.9, -30 }, LF = { "M", -0.5, 0.2, 0.5, -20 } },
			{ T = 0.56, Ease = "InOut", Mark = { -5.8, 0.75, -2.3, -78 }, RF = { "M", 0.5, 0.2, 0.3, 0 }, LF = { "M", -0.5, 0.8, 1.1, -40 }, Tool = { "C", -2.7, 1.62, -2.5, -0.84, 0.34, -0.42, 0 } },
			{ T = 0.72, Ease = "InOut", Mark = { -5.8, 0.6, -2.35, -78 }, RF = { "M", 0.5, 0.9, 1.1, -40 }, LF = { "M", -0.5, 0.2, 0.3, 0 }, Tool = { "C", -2.7, 1.62, -2.5, -0.86, 0.22, -0.46, 0 } },
			{ T = 0.88, Ease = "InOut", Mark = { -5.8, 0.45, -2.4, -78 }, RF = { "M", 0.5, 0.2, 0.4, 0 }, LF = { "M", -0.5, 0.8, 1.1, -40 }, Tool = { "C", -2.7, 1.62, -2.5, -0.87, 0.12, -0.48, 0 } },
			{ T = 1.05, Ease = "Slam", Mark = { -5.9, -0.1, -2.4, -78 }, Root = { -34, 0, 0, 0, -0.9, -0.1 }, Waist = { -36, -4, 0 }, Neck = { 30, 4, 0 }, RF = { "M", 0.55, 0, 0.5 }, LF = { "M", -0.55, 0, 0.1 },
				Tool = { "C", -2.7, 1.62, -2.6, -0.86, -0.1, -0.5, 0 } },
		},
		Beats = { { 0.28, "Hop", 1 }, { 0.42, "Spark", 1 }, { 0.6, "Spark", 1 }, { 0.76, "Spark", 1.3 }, { 0.9, "Spark", 1.3 }, { 1.05, "Burst", 1.4, { -2.7, 1.5, -2.6 } } },
	},
	Grab = { -- o ferro voa longe; duas braçadas grandes, de abraçar o dinheiro
		Length = 1.75,
		Keys = {
			{ T = 0.08, Ease = "Fast", Drawer = 1.2 },
			{ T = 0.18, Ease = "InOut", Drawer = 1 },
			{ T = 0.02, Ease = "Hold", R = { "B", 1.3, 0.9, -0.9 }, L = { "B", -1.3, 0.9, -0.9 } },
			{ T = 0.2, Ease = "Out", Root = { 12, 0, 0, 0, -0.3, 0.3 }, Waist = { 10, 0, 0 }, Neck = { -6, 0, 0 }, R = { "B", 1.7, 1.3, -0.5 }, L = { "B", -1.7, 1.3, -0.5 }, Mark = { -5.9, -0.1, -2.2, -78 } },
			{ T = 0.3, Ease = "Hold", Bag = 0.01 },
			{ T = 0.42, Ease = "Back", Bag = 0.85 },
			{ T = 0.34, Ease = "Out", Arc = 2.2, Tool = { "C", -9.5, 1.4, -6.5, 0.6, -0.6, 0.5, 300 } },
			{ T = 0.36, Ease = "Hold", Tool = false },
			-- a primeira braçada
			{ T = 0.44, Ease = "InOut", Mark = { -5.1, -0.1, -1.5, -66 }, Root = { -26, 0, 0, 0, -0.95, -0.2 }, Waist = { -30, -10, 0 }, Neck = { 16, 4, 0 }, RF = { "M", 0.55, 0, 0.2 }, LF = { "M", -0.55, 0, -0.1 },
				R = { "D", -2.6, 0.85, -0.8 }, L = { "D", -2.4, 0.85, -1.7 } },
			{ T = 0.7, Ease = "InOut", Root = { -6, 0, 0, 0, -0.55, 0 }, Waist = { -6, 34, 0 }, Neck = { 2, -14, 0 }, R = { "G", 0.35, 1.9, 0, 1.1 }, L = { "G", -0.35, 1.9, 0, 1.1 } },
			{ T = 0.78, Ease = "Back", Bag = 1.08 },
			-- a segunda
			{ T = 0.94, Ease = "InOut", Root = { -28, 0, 0, 0, -1.0, -0.25 }, Waist = { -34, -12, 0 }, Neck = { 18, 4, 0 }, R = { "D", -2.3, 0.8, -0.8 }, L = { "D", -2.1, 0.8, -1.7 } },
			{ T = 1.2, Ease = "InOut", Root = { -6, 0, 0, 0, -0.5, 0 }, Waist = { -6, 34, 0 }, Neck = { 2, -14, 0 }, R = { "G", 0.35, 2.1, 0, 1.2 }, L = { "G", -0.35, 2.1, 0, 1.2 } },
			{ T = 1.3, Ease = "Back", Bag = 1.34 },
			-- o saco no ombro e o dedo na boca: silêncio
			{ T = 1.5, Ease = "Back", Mark = { -5.6, -0.1, -1.7, -20 }, Root = { 2, 0, 0, 0, -0.1, 0 }, Waist = { 2, -8, 0 }, Neck = { 0, -14, 0 }, L = { "B", -1.05, 1.2, -0.35 }, R = { "B", 0.12, 1.3, -1.05 }, BagAt = { "L", 0, 0, 0.6 } },
			{ T = 1.75, Ease = "Linear", Neck = { 0, -30, 0 } },
		},
		Beats = { { 0.05, "Step", 0.7 }, { 0.48, "Pull", 2 }, { 0.7, "Drop", 0.8 }, { 0.98, "Pull", 2 }, { 1.2, "Drop", 1 } },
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
		{ Phase = "Enter", A = { Pos = { -2.5, -2.6, -13.5 }, Look = { -5.4, -0.6, -2.5 }, Fov = 62, Roll = 3 }, B = { Pos = { -1.2, 0.6, -11.5 }, Look = { -4.0, 2.2, -2 }, Fov = 52, Roll = 0 }, Ease = "Out" },
		-- de perto, na ponta do ferro
		{ Phase = "Work", From = 0, To = 0.34, A = { Pos = { 0.2, 2.8, -9 }, Look = { -3.6, 2.0, -2.4 }, Fov = 46, Roll = -3 }, B = { Pos = { -0.4, 2.2, -8 }, Look = { -3.5, 1.9, -2.4 }, Fov = 42, Roll = -5 }, Ease = "Linear" },
		-- sobe e dá a volta
		{ Phase = "Work", From = 0.34, To = 1, A = { Pos = { -10.5, 5.2, -9.5 }, Look = { -3.6, 2.0, -1.8 }, Fov = 48, Roll = 2 }, B = { Pos = { -4.4, 2.2, -11.5 }, Look = { -3.8, 2.4, -1.8 }, Fov = 46, Roll = 0 }, Ease = "Linear" },
		{ Phase = "Last", A = { Pos = { -2.2, 0.8, -11 }, Look = { -4.4, 2.6, -2 }, Fov = 50, Roll = 3 }, B = { Pos = { -2.8, 0.6, -9.6 }, Look = { -4.2, 2.5, -2 }, Fov = 48, Roll = -5 }, Ease = "In" },
		{ Phase = "Grab", From = 0, To = 0.2, A = { Pos = { 1.5, 2.0, -13 }, Look = { -2.6, 2.7, -1 }, Fov = 56, Roll = -4 }, B = { Pos = { 1.2, 3.2, -15 }, Look = { -2.5, 3.1, -1 }, Fov = 56, Roll = -1 }, Ease = "Out" },
		{ Phase = "Grab", From = 0.2, To = 0.76, A = { Pos = { 0.6, 6.0, -11.5 }, Look = { -4.0, 1.7, -1.8 }, Fov = 44 }, B = { Pos = { -2.6, 4.4, -12 }, Look = { -4.8, 2.0, -1.5 }, Fov = 40, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.76, To = 1, A = { Pos = { -6.0, 2.6, -11 }, Look = { -5.6, 3.2, -1.7 }, Fov = 40 }, B = { Pos = { -6.0, 2.8, -9 }, Look = { -5.6, 3.4, -1.7 }, Fov = 36 }, Ease = "Out" },
		{ Phase = "Leave", A = { Pos = { -6.5, 3.0, -18 }, Look = { -5.6, 0.6, -2.5 }, Fov = 58 }, B = { Pos = { -7, 1.6, -19 }, Look = { -5.6, -1.2, -4 }, Fov = 60 }, Ease = "Out" },
	},
}

return Acts
