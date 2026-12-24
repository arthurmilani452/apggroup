--[[
	RobItemsHack: o roubo do item LENDÁRIO das lojas grandes (o jeito Vault: o Hack já é o do caixa dos Eletrônicos). O formato e o quadro estão no Shared/RobItems e no Shared/RobActs. Puro.
	Ele chega curvado, espia para os lados, agacha, puxa das costas a calculadora com antena (RobActs.Tools.Geringonca), pluga o fio na tomada da
	tranca (o modelo TravaLendario, no pedestal) e digita com cara de concentrado enquanto a pessoa joga o desafio. Cada trava certa estoura (Pop);
	errou, leva choque (Shock). Na última o aparelho vai para o chão, sai fumaça dos cantos, o vidro sobe, a luz dourada bate no rosto dele, o item
	sai girando com os raios atrás, ele pula, agarra, comemora e corre.

	Live = true: a cena é ao vivo, porque quem decide o tempo é a pessoa. O RobStage toca Enter uma vez, repete Work e WorkB até o acerto ou o
	erro (RobStage.Cue toca a Pop ou a Shock e volta para a Work) e, com a vitrine aberta (RobStage.Done), passa a Last, a Grab e a Leave. Quem avisa
	é o servidor (Game/Hacker), pelos atributos Popped e Shock do item. Hold só serve para as fotos de estudo e para os testes, que usam a linha do
	tempo de sempre. O que ela tem a mais:
	  Hair   o susto do choque, de 0 a 1: o chapéu e o cabelo sobem da cabeça
	  Sag    numa Line: quanto o fio cai no meio, em studs
	  Lights o 12º valor true: ela só acende na parte dela (o choque)
	A câmera da Pop e da Shock é a da Work, que chega perto devagar.
]]

local Acts: { [string]: any } = {}

local FLOOR = -4.4
local JACK = { 0, -0.26, -2.8 } -- a tomada da tranca
local HELD = { "L", 0.08, 0.52, -0.02, -38, 180, 0 } -- o aparelho na mão esquerda, com a tela virada para a cara dele
local SPOT = { 1.7, FLOOR, -5.1, 145 } -- do lado da tomada e virado para ela: a câmera vê a cara dele e as travas
local DROP = { "C", 2.7, FLOOR + 0.2, -3.9, 88, 150, 0 } -- o aparelho largado no chão, perto do pedestal

-- o corpo de quem digita: agachado, curvado para o aparelho. Tudo volta para cá depois de cada acerto e de cada choque
local function typing(t: number, key: { number }, more: { [string]: any }?): { [string]: any }
	local out: { [string]: any } = {
		T = t, Ease = "InOut", Mark = SPOT, Root = { -10, 0, 0, 0, -1.3, 0 }, Waist = { -16, 0, 0 }, Neck = { -4, 0, 0 },
		R = { "P", key[1], key[2], -0.34 }, L = { "B", -0.42, -0.2, -1.3 }, RF = { "M", 0.85, 0, -0.3 }, LF = { "M", -0.8, 0.12, 0.55, -32 }, Prop = HELD, Line = 1, Hair = 0,
	}
	for name, v in more or {} do
		out[name] = v
	end
	return out
end

-- os dedos nas teclas: desce, bate e sobe em cada uma
local function taps(rows: { { any } }): { { [string]: any } }
	local keys = {}
	for _, row in rows do
		local t, x, y = row[1], row[2], row[3]
		table.insert(keys, { T = t - 0.07, Ease = "Out", R = { "P", x, y, -0.62 }, Neck = row[4], Root = row[5] })
		table.insert(keys, { T = t, Ease = "Slam", R = { "P", x, y, -0.34 } })
	end
	return keys
end

local function join(...: { any }): { any }
	local out = {}
	for _, list in { ... } do
		for _, v in list do
			table.insert(out, v)
		end
	end
	return out
end

local HOME_KEY = { -0.27, -0.26 }
local WORK = taps({ { 0.16, 0.27, 0.02 }, { 0.36, 0, -0.26 }, { 0.54, 0.27, -0.26, { -8, 6, 4 } }, { 0.8, -0.27, 0.02, { -4, 0, 0 } }, { 0.98, 0, 0.02 }, { 1.18, 0.27, 0.02, { -8, -6, -4 } }, { 1.4, 0, -0.26, { -4, 0, 0 } } })
table.insert(WORK, typing(1.6, HOME_KEY))

-- a tremedeira: o corpo duro, balançando depressa, com os braços abertos
local ZAP = {}
for i = 1, 12 do
	local s = if i % 2 == 0 then 1 else -1
	local k = 1 - 0.4 * i / 12
	table.insert(ZAP, {
		T = 0.03 + 0.058 * i, Ease = "Linear", Root = { 6, 7 * s * k, 8 * s * k, 0.12 * s * k, -0.85, 0.12 }, Waist = { 5, -9 * s * k, 5 * s * k }, Neck = { 10, 8 * s * k, -14 * s * k },
		R = { "B", 1.75 + 0.14 * s, 0.95 - 0.16 * s, -0.5 }, L = { "B", -1.55 + 0.12 * s, 0.55 + 0.14 * s, -0.95 },
	})
end

-- o item gira enquanto sai do lugar: um terço de volta por quadro
local RISE = {}
for i = 1, 6 do
	local u = i / 6
	table.insert(RISE, { T = 0.05 + 0.15 * i, Ease = "Linear", Item = { "C", 0, 0.3 + 0.8 * u, -3.1 * u * u, 0, 180 + 120 * i, 0 } })
end

Acts.Vault = {
	Style = "Vault",
	Live = true,
	Hold = 8,
	Carry = 3,
	Case = { 2.2, 5 },
	Prop = "Geringonca",
	Pane = { 0, 0.05, -2.2, 4.2, 4.9, 4.7 },
	Floor = FLOOR,
	Kick = 1.7,
	Drift = 16, -- em quantos segundos a câmera do serviço acaba de chegar perto
	Grade = { Brightness = -0.1, Contrast = 0.22, Saturation = 0.18, Side = 0.5 },
	Lines = {
		{ From = { "P", 0, -0.72, 0 }, To = { "C", JACK[1], JACK[2], JACK[3] }, Thick = 0.11, Color = { 44, 46, 58 }, Sag = 0.75 }, -- o fio, do aparelho até a tomada
	},
	Lights = {
		{ -4.2, 1.6, -7.4, 13, 1.7, 255, 236, 208, false, "Last" }, -- o rosto, do lado da câmera
		{ -1.7, 1.2, -3.7, 7, 1.5, 255, 74, 64, "Work", "Last" }, -- o vermelho das lâmpadas trancadas
		{ 0, -1.4, -3.9, 5, 1.3, 170, 255, 190, "Work", "Last" }, -- a tela do aparelho na cara dele
		{ 0, 1.2, -2.6, 13, 4.5, 130, 200, 255, "Shock", false, 2.4, true }, -- o choque
		{ 0, 1.6, -1.7, 15, 4.2, 255, 202, 92, "Last", "Leave" }, -- o ouro saindo da vitrine
		{ -4.6, 0.6, -7.2, 13, 2.0, 255, 240, 214, "Grab", false }, -- de frente: o troféu
		{ 5, 4.5, -6.5, 15, 1.6, 255, 44, 40, "Grab", false, 1.6 }, -- a sirene, atrás
	},
	VFX = { Plug = "Hack_Plug", Open = "Hack_Abertura", Shock = "Hack_Choque", Glory = "Hack_Trofeu" },
	Sounds = {
		Click = { { "Legendary", 0.9, 1 }, { "Grab_Lendario", 0.9, 1 } },
		Spark = { { "Tracer", 0.3, 1.5 } },
	},
	Enter = { -- chega curvado, freia, espia, puxa o aparelho das costas e pluga
		Length = 1.35,
		Keys = {
			{ T = 0.14, Ease = "Out", Mark = "Home", Root = { -16, 0, 0, 0, -0.7, 0 }, Waist = { -18, 0, 0 }, Neck = { 22, 0, 0 }, R = { "B", 1.4, -0.5, 0.6 }, L = { "B", -1.2, -0.2, -1.0 }, RF = { "M", 0.55, 0.2, 0.5, -25 }, LF = { "M", -0.55, 0, -0.4 } },
			{ T = 0.4, Ease = "Out", Arc = 0.35, Mark = SPOT, Root = { 6, 0, 0, 0, -1.0, 0.1 }, Waist = { -4, 0, 0 }, Neck = { 2, 0, 0 }, R = { "B", 1.7, 0.2, -0.4 }, L = { "B", -1.7, 0.2, -0.4 }, RF = { "M", 0.85, 0, -0.3 }, LF = { "M", -0.8, 0.12, 0.55, -32 } },
			-- "tem alguém olhando?"
			{ T = 0.54, Ease = "InOut", Root = { -8, 10, 0, 0, -1.25, 0 }, Waist = { -10, 14, 0 }, Neck = { 6, 46, 0 }, R = { "B", 1.25, -0.9, 0.75 }, L = { "B", -1.1, 0.4, -1.1 } },
			{ T = 0.72, Ease = "InOut", Root = { -8, -10, 0, 0, -1.25, 0 }, Waist = { -10, -14, 0 }, Neck = { 6, -46, 0 } },
			{ T = 0.73, Ease = "Hold", Prop = { "R", 0, 0.5, 0, -38, 180, 0 } },
			-- o aparelho aparece e troca de mão
			{ T = 0.92, Ease = "Back", Root = { -10, 0, 0, 0, -1.3, 0 }, Waist = { -16, 0, 0 }, Neck = { -2, 0, 0 }, R = { "B", -0.34, -0.2, -1.32 }, L = { "B", -0.42, -0.2, -1.3 }, Prop = { "R", 0, 0.52, -0.02, -38, 180, 0 } },
			{ T = 0.925, Ease = "Hold", Prop = HELD },
			-- PLUGA
			{ T = 1.0, Ease = "Out", R = { "B", 0.6, 0.0, -1.0 }, Neck = { 10, 0, 0 } },
			{ T = 1.12, Ease = "Slam", R = { "C", JACK[1] + 0.05, JACK[2], JACK[3] - 0.25 }, Root = { -18, -8, 0, 0, -1.25, -0.2 }, Neck = { 16, 0, 0 } },
			{ T = 1.125, Ease = "Hold", Line = 1 },
			typing(1.35, HOME_KEY),
		},
		Beats = { { 0.4, "Step", 0.8 }, { 0.92, "Key", 0.6 }, { 1.12, "Plug", 0.8, JACK }, { 1.13, "Spark", 1, JACK } },
	},
	Work = { -- digita, com a língua de fora
		Length = 1.6,
		Keys = WORK,
		Beats = { { 0.16, "Key", 0.6 }, { 0.54, "Key", 0.6 }, { 0.98, "Key", 0.6 }, { 1.4, "Key", 0.6 } },
	},
	WorkB = { -- olha as lâmpadas da tranca, e dois tapas no aparelho: funciona, geringonça!
		Length = 1.7,
		Keys = {
			{ T = 0.22, Ease = "InOut", Neck = { 26, 24, 6 }, Waist = { -10, 6, 0 }, R = { "P", -0.3, -0.1, -0.75 } },
			{ T = 0.5, Ease = "InOut", Neck = { 26, -26, -6 }, Waist = { -10, -6, 0 } },
			{ T = 0.72, Ease = "InOut", Neck = { -6, 0, 8 }, Waist = { -16, 0, 0 }, R = { "P", -1.25, 0.35, -0.2 } },
			{ T = 0.82, Ease = "Slam", R = { "P", -0.62, 0.1, 0 }, Root = { -11, 0, 3, 0, -1.32, 0 } },
			{ T = 0.96, Ease = "Out", R = { "P", -1.25, 0.35, -0.2 }, Root = { -10, 0, 0, 0, -1.3, 0 } },
			{ T = 1.06, Ease = "Slam", R = { "P", -0.62, 0.1, 0 }, Root = { -11, 0, 3, 0, -1.32, 0 } },
			{ T = 1.3, Ease = "InOut", R = { "P", 0, 0.02, -0.62 }, Neck = { -4, 0, 0 } },
			{ T = 1.38, Ease = "Slam", R = { "P", 0, 0.02, -0.34 } },
			typing(1.7, HOME_KEY),
		},
		Beats = { { 0.82, "Key", 0.8 }, { 1.06, "Key", 0.8 }, { 1.38, "Key", 0.6 } },
	},
	Pop = { -- uma trava estourou: o susto, e o "isso!" com o punho
		Length = 0.66,
		Keys = {
			{ T = 0.07, Ease = "Out", Root = { 7, 0, 0, 0, -1.15, 0.2 }, Waist = { 2, 0, 0 }, Neck = { 18, 0, 0 }, R = { "B", 1.2, 0.6, -1.0 } },
			{ T = 0.24, Ease = "Back", Root = { -2, -6, 0, 0, -1.1, 0 }, Waist = { -4, -10, 0 }, Neck = { 12, 14, 8 }, R = { "B", 1.3, 1.35, -0.55 } },
			{ T = 0.36, Ease = "In", Root = { -5, 0, 0, 0, -1.25, 0 }, R = { "B", 1.05, 0.35, -0.95 } },
			typing(0.66, HOME_KEY),
		},
		Beats = { { 0, "Pop", 0.75 }, { 0.34, "Step", 0.3 } },
	},
	Shock = { -- errou: treme inteiro com o cabelo em pé, murcha soltando fumaça e balança a cabeça
		Length = 1.25,
		Keys = join({ { T = 0.02, Ease = "Hold", Hair = 0.2 }, { T = 0.08, Ease = "Out", Hair = 1 } }, ZAP, {
			{ T = 0.75, Ease = "Hold", Hair = 1 },
			{ T = 0.9, Ease = "Out", Hair = 0.35, Root = { -14, 0, 0, 0, -1.5, 0 }, Waist = { -22, 0, 0 }, Neck = { -16, 0, 0 }, R = { "B", 1.4, -0.7, -0.4 }, L = { "B", -0.6, -0.5, -1.15 } },
			{ T = 0.98, Ease = "InOut", Neck = { -8, 22, 0 } },
			{ T = 1.07, Ease = "InOut", Neck = { -8, -22, 0 } },
			typing(1.25, HOME_KEY),
		}),
		Beats = { { 0, "Shock", 1, JACK }, { 0.24, "Spark", 1, JACK }, { 0.5, "Spark", 0.8, JACK } },
	},
	Last = { -- a última trava: larga o aparelho, sai fumaça e o vidro sobe; ele levanta junto, de boca aberta, com o ouro na cara
		Length = 1.55,
		Keys = {
			{ T = 0.08, Ease = "Out", Root = { 8, 0, 0, 0, -1.1, 0.25 }, Waist = { 3, 0, 0 }, Neck = { 20, 0, 0 }, R = { "B", 1.4, 0.7, -0.9 }, L = { "B", -0.9, 0.0, -1.2 } },
			{ T = 0.2, Ease = "Hold", Line = 0 },
			{ T = 0.2, Ease = "Hold", Prop = HELD },
			{ T = 0.3, Ease = "InOut", Root = { -6, 0, 0, 0, -1.25, 0 }, Waist = { -8, 0, 0 }, L = { "B", -1.6, 0.1, -0.7 } },
			{ T = 0.52, Ease = "In", Arc = 0.5, Prop = DROP },
			{ T = 0.42, Ease = "Hold", Pane = 0 },
			{ T = 0.62, Ease = "In", Pane = 0.06 },
			{ T = 1.4, Ease = "InOut", Pane = 1 },
			{ T = 0.7, Ease = "InOut", Neck = { 22, 0, 0 }, R = { "B", 1.5, 0.5, -0.7 }, L = { "B", -1.5, 0.5, -0.7 } },
			{ T = 1.4, Ease = "InOut", Root = { 5, 0, 0, 0, -0.3, 0.05 }, Waist = { 5, 0, 0 }, Neck = { 12, 0, 0 }, R = { "B", 1.45, 1.25, -0.6 }, L = { "B", -1.45, 1.25, -0.6 }, RF = { "M", 0.7, 0, 0 }, LF = { "M", -0.7, 0, 0.1 } },
			{ T = 1.55, Ease = "InOut", Mark = SPOT, Neck = { 14, 0, 6 }, Item = { "C", 0, 0.3, 0, 0, 180, 0 }, Prop = DROP },
		},
		Beats = { { 0, "Pop", 1 }, { 0.42, "Open", 1, { 0, 0.2, -2.3 } }, { 0.95, "Heart", 0.6 } },
	},
	Grab = {
		Length = 2.62,
		Keys = join(RISE, {
			-- o tesouro vem girando na direção dele; as mãos sobem para receber
			{ T = 0.3, Ease = "Out", Glory = 0.8 },
			{ T = 0.4, Ease = "InOut", Root = { 2, 0, 0, 0, -0.35, 0 }, Neck = { 12, 0, -6 }, R = { "B", 1.5, 0.7, -1.0 }, L = { "B", -1.5, 0.7, -1.0 } },
			{ T = 0.86, Ease = "InOut", Root = { -6, 0, 0, 0, -0.9, 0 }, Waist = { -6, 0, 0 }, Neck = { 22, 0, 0 }, R = { "B", 1.3, 0.2, -1.1 }, L = { "B", -1.3, 0.2, -1.1 }, Glory = 0.8 },
			-- pula e abraça
			{ T = 1.02, Ease = "Out", Mark = { 0.2, FLOOR + 1.1, -5.05, 177 }, Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 6, 0, 0 }, R = { "I", 0.95, 0.4, 0.1 }, L = { "I", -0.95, 0.4, 0.1 }, Fit = 1, Glory = 0 },
			{ T = 1.02, Ease = "Hold", Item = { "C", 0, 1.1, -3.1, 0, 180, 0 } },
			{ T = 1.24, Ease = "In", Mark = { 0.4, FLOOR, -5.3, 174 }, Root = { -6, 0, 0, 0, -0.7, 0 }, Neck = { 2, 0, 8 }, Item = { "B", 0, -1.2, -1.75 }, R = { "I", 1, 0.45, 0 }, L = { "I", -1, 0.45, 0 }, RF = { "M", 0.7, 0, 0 }, LF = { "M", -0.7, 0, 0.1 } },
			-- (corte) do lado da vitrine aberta, de cara para a câmera
			{ T = 1.29, Ease = "Hold", Mark = { 1.2, FLOOR, -5.7, 82 }, Root = { -16, 0, 0, 0, -1.2, 0 }, Waist = { -18, 0, 0 }, Neck = { 24, 0, 0 }, Item = { "B", 0, -1.35, -1.7 }, R = { "I", 1, 0.35, 0 }, L = { "I", -1, 0.35, 0 }, RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 } },
			{ T = 1.4, Ease = "InOut", Root = { -20, 0, 0, 0, -1.35, 0 } },
			-- o troféu
			{ T = 1.62, Ease = "Back", Root = { 5, 0, 0, 0, 0, 0 }, Waist = { 8, 0, 0 }, Neck = { 0, 0, 0 }, Item = { "B", 0, 2.05, -0.5 }, R = { "I", 0.95, 0.14, 0 }, L = { "I", -0.95, 0.14, 0 }, Glory = 1 },
			-- e a dancinha: um pulo para cada lado
			{ T = 1.8, Ease = "Out", Arc = 0.7, Mark = { 1.2, FLOOR, -6.2, 68 }, Root = { 3, 0, -8, 0, 0, 0 }, Neck = { 0, 10, -10 }, Item = { "B", 0, 2.05, -0.5, 0, 24, -8 } },
			{ T = 1.94, Ease = "InOut", Root = { 0, 0, -4, 0, -0.35, 0 } },
			{ T = 2.14, Ease = "Out", Arc = 0.7, Mark = { 1.2, FLOOR, -5.2, 98 }, Root = { 3, 0, 8, 0, 0, 0 }, Neck = { 0, -10, 10 }, Item = { "B", 0, 2.05, -0.5, 0, -24, 8 } },
			{ T = 2.28, Ease = "InOut", Root = { 0, 0, 4, 0, -0.35, 0 } },
			{ T = 2.44, Ease = "Out", Mark = { 1.2, FLOOR, -5.7, 82 }, Root = { 5, 0, 0, 0, 0, 0 }, Neck = { 0, 0, 0 }, Item = { "B", 0, 2.25, -0.5 } },
			{ T = 2.62, Ease = "InOut", Mark = { 1.2, FLOOR, -5.7, 82 }, Waist = { 8, 0, 0 }, Item = { "B", 0, 2.05, -0.5 }, R = { "I", 0.95, 0.14, 0 }, L = { "I", -0.95, 0.14, 0 }, RF = { "M", 0.85, 0, 0 }, LF = { "M", -0.85, 0, 0 }, Glory = 1, Pane = 1, Prop = DROP },
		}),
		Beats = { { 0.05, "Heart", 0.6 }, { 0.5, "Heart", 0.6 }, { 1.0, "Hop", 1 }, { 1.24, "Step", 1 }, { 1.52, "Click", 1, { 0.7, 1.6, -5.7 } }, { 1.86, "Step", 0.7 }, { 2.2, "Step", 0.7 } },
	},
	Leave = { -- joga nas costas e corre
		Length = 0.4,
		Keys = {
			{ T = 0.1, Ease = "In", Glory = 0 },
			{ T = 0.14, Ease = "In", Item = { "B", 0, 1.6, 0.9 }, Fit = 1.5, R = { "B", 1.2, 1.6, 0.2 }, L = { "B", -1.2, 1.6, 0.2 } },
			{ T = 0.16, Ease = "Hold", Item = false, Prop = false },
			{ T = 0.32, Ease = "InOut", Arc = 0.4, Mark = "Home", R = { "B", 1.5, -0.2, -0.6 }, L = { "B", -1.5, -0.2, -0.6 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
			{ T = 0.4, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 } },
		},
		Beats = { { 0.32, "Step", 0.6 } },
	},
	-- A loja é estreita: as paredes ficam a uns 8 studs do meio do pedestal. Todas as câmeras cabem num quadrado de 7,5 para cada lado
	Shots = {
		-- de lado, baixa: ele chega curvado; a câmera sobe para a cara dele, com a vitrine na frente
		{ Phase = "Enter", A = { Pos = { -5.4, -3.4, -7.2 }, Look = { 1.2, -1.6, -4.6 }, Fov = 62, Roll = -5 }, B = { Pos = { -6.3, 0.3, -5.6 }, Look = { 0.7, -0.6, -3.7 }, Fov = 58, Roll = 0 }, Ease = "InOut" },
		-- o serviço: a cara dele, o aparelho, o fio, a tomada e as travas, chegando perto devagar
		{ Phase = "Work", A = { Pos = { -6.3, 0.3, -5.6 }, Look = { 0.7, -0.6, -3.7 }, Fov = 58, Roll = 0 }, B = { Pos = { -5.0, 0.2, -5.5 }, Look = { 0.8, -0.8, -3.8 }, Fov = 54, Roll = -2 }, Ease = "Out" },
		{ Phase = "Last", From = 0, To = 0.24, A = { Pos = { -5.4, 0.3, -5.5 }, Look = { 0.7, -0.6, -3.7 }, Fov = 56, Roll = 0 }, B = { Pos = { -5.9, 0.4, -5.4 }, Look = { 0.7, -0.3, -3.5 }, Fov = 58, Roll = 3 }, Ease = "Out" },
		-- de lado, quase de cara para ele: o vidro sobe, a fumaça sai pelos cantos e o ouro bate no rosto
		{ Phase = "Last", From = 0.24, To = 1, A = { Pos = { -6.9, -0.6, -3.7 }, Look = { 0.6, 0.2, -2.9 }, Fov = 56, Roll = 4 }, B = { Pos = { -6.2, 0.4, -3.9 }, Look = { 0.6, 0.9, -2.9 }, Fov = 54, Roll = -1 }, Ease = "InOut" },
		-- por trás do ombro: o tesouro vem girando, com os raios atrás
		{ Phase = "Grab", From = 0, To = 0.34, A = { Pos = { -2.6, 1.2, -7.4 }, Look = { 0.1, 1.6, -1.0 }, Fov = 60, Roll = -4 }, B = { Pos = { -2.4, 1.3, -7.3 }, Look = { 0.0, 1.7, -1.8 }, Fov = 57, Roll = 1 }, Ease = "Linear" },
		{ Phase = "Grab", From = 0.34, To = 0.4924, A = { Pos = { -7.2, -0.4, -5.8 }, Look = { 0.3, 0.4, -4.2 }, Fov = 60, Roll = 5 }, B = { Pos = { -6.6, -0.9, -6.0 }, Look = { 0.3, -0.7, -4.6 }, Fov = 58, Roll = 0 }, Ease = "InOut" },
		-- de baixo: o troféu e a dancinha, com a vitrine aberta do lado
		{ Phase = "Grab", From = 0.4924, To = 0.66, A = { Pos = { -5.8, -3.6, -6.8 }, Look = { 1.2, -2.0, -5.7 }, Fov = 56, Roll = 6 }, B = { Pos = { -7.3, -3.0, -6.9 }, Look = { 1.2, 0.55, -5.7 }, Fov = 67, Roll = 0 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.66, To = 1, A = { Pos = { -7.3, -3.0, -6.9 }, Look = { 1.2, 0.55, -5.7 }, Fov = 67, Roll = 0 }, B = { Pos = { -6.9, -2.7, -6.7 }, Look = { 1.2, 0.6, -5.7 }, Fov = 65, Roll = -1 }, Ease = "Linear" },
		{ Phase = "Leave", A = { Pos = { -7.2, -1.2, -6.8 }, Look = { 1.0, -1.0, -5.6 }, Fov = 62 }, B = { Pos = { -7.2, -0.6, -6.8 }, Look = { 0.8, -1.8, -5.0 }, Fov = 62 } },
	},
}

return Acts
