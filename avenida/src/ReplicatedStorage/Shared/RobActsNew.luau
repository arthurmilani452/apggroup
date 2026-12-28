--[[
	RobActsNew: as cenas do roubo do caixa das lojas de 27/12 (o formato está no Shared/RobActs, as medidas do caixa e do balcão no RobActsSmall: são
	as mesmas lojinhas). Cada loja tem o seu jeito de abrir a gaveta; o fim (as mãos no dinheiro e a saída) é o de uma lojinha de antes.
]]

local RobPose = require(script.Parent.RobPose)
local Small = require(script.Parent.RobActsSmall)

local Acts: { [string]: any } = {}

-- a cena com o fim, o saco e o dinheiro da lojinha `from`, e as câmeras dessas duas partes (as que a cena já tem ficam as dela). other = o fim do
-- outro lado: o saco no balcão à direita do caixa (-X)
local function ending(from: string, act: any, other: boolean?): any
	local old = if other then RobPose.Mirror(Small[from]) else Small[from]
	for _, key in { "Slide", "Bag", "Mouth", "Money", "Grab", "Leave" } do
		act[key] = act[key] or old[key]
	end
	local own = {}
	for _, shot in act.Shots do
		own[shot.Phase] = true
	end
	for _, shot in old.Shots do
		if (shot.Phase == "Grab" or shot.Phase == "Leave") and not own[shot.Phase] then
			table.insert(act.Shots, shot)
		end
	end
	return act
end

-- PetShop: igual cachorro. Fareja o caixa de um lado e do outro, achou; cavuca a gaveta com as duas mãos, sacode o corpo molhado, agarra, puxa
-- sacudindo a cabeça e a gaveta solta
local DIG_UP, DIG_DOWN = { "C", -0.42, 0.78, -1.02, 0.12 }, { "C", -0.42, 0.18, -1.12 }
local DOG_UP, DOG_DOWN = { "C", 0.42, 0.78, -1.02, 0.12 }, { "C", 0.42, 0.18, -1.12 }
Acts.PetShop = ending("Padaria", {
	Style = "Dig",
	Sounds = {
		Hit = { { "Hit_Chinelo", 0.35, 1.6 } },
		Burst = { { "Gaveta", 1, 1.1 }, { "Notas", 0.9, 1 }, { "Tchaching", 0.7, 1.15 } },
	},
	Enter = { -- o nariz passeia pelo caixa... parou: é aqui
		Length = 0.48,
		Keys = {
			{ T = 0.1, Ease = "Out", Mark = { 0, -3.2, -2.35, 180 }, Root = { -12, 0, 4, 0.16, -0.45, 0 }, Waist = { -18, 8, 0 }, Neck = { 8, 10, 14 }, R = { "C", -1.05, 0.12, -1.35 }, L = { "C", 1.05, 0.12, -1.35 },
				RF = { "M", 0.7, 0, 0.25 }, LF = { "M", -0.7, 0, 0.25 } },
			{ T = 0.24, Ease = "InOut", Root = { -12, 0, -4, -0.16, -0.45, 0 }, Waist = { -18, -8, 0 }, Neck = { 14, -10, -14 } },
			{ T = 0.31, Ease = "Fast", Root = { -4, 0, 0, 0, -0.3, -0.05 }, Waist = { -6, 0, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.38, Ease = "Linear", Root = { -4, 0, 0, 0, -0.3, -0.05 }, Waist = { -6, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", -1.05, 0.12, -1.35 }, L = { "C", 1.05, 0.12, -1.35 } },
			{ T = 0.48, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
		},
		Beats = { { 0.1, "Step", 0.3 }, { 0.31, "Bang", 1 } },
	},
	Work = { -- cavuca: uma pata, a outra, depressa
		Length = 0.36,
		Keys = {
			{ T = 0.09, Ease = "InOut", Root = { -12, 0, 4, 0.08, -0.5, 0 }, Waist = { -16, 6, 0 }, Neck = { 20, 0, -6 }, R = DIG_DOWN, L = DOG_UP },
			{ T = 0.18, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
			{ T = 0.27, Ease = "InOut", Root = { -12, 0, 4, 0.08, -0.5, 0 }, Waist = { -16, 6, 0 }, Neck = { 20, 0, -6 }, R = DIG_DOWN, L = DOG_UP },
			{ T = 0.36, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
		},
		Beats = { { 0.09, "Hit", 0.1, { -0.42, 0.3, -0.9 } }, { 0.18, "Hit", 0.1, { 0.42, 0.3, -0.9 } }, { 0.27, "Hit", 0.1, { -0.42, 0.3, -0.9 } }, { 0.36, "Hit", 0.1, { 0.42, 0.3, -0.9 } } },
	},
	WorkB = { -- para, e se sacode inteiro
		Length = 0.4,
		Keys = {
			{ T = 0.06, Ease = "InOut", Root = { -4, 0, 0, 0, -0.35, -0.1 }, Waist = { -6, 0, 0 }, Neck = { 8, 0, 0 }, R = { "B", 1.25, 0.1, -0.7 }, L = { "B", -1.25, 0.1, -0.7 } },
			{ T = 0.13, Ease = "InOut", Root = { -4, 16, 5, 0.06, -0.35, -0.1 }, Waist = { -6, 18, 0 }, Neck = { 8, -30, 12 }, R = { "B", 1.5, 0.45, -0.5 }, L = { "B", -1.3, -0.25, -0.55 } },
			{ T = 0.21, Ease = "InOut", Root = { -4, -16, -5, -0.06, -0.35, -0.1 }, Waist = { -6, -18, 0 }, Neck = { 8, 30, -12 }, R = { "B", 1.3, -0.25, -0.55 }, L = { "B", -1.5, 0.45, -0.5 } },
			{ T = 0.29, Ease = "InOut", Root = { -4, 14, 5, 0.06, -0.35, -0.1 }, Waist = { -6, 16, 0 }, Neck = { 8, -26, 10 }, R = { "B", 1.45, 0.4, -0.5 }, L = { "B", -1.3, -0.25, -0.55 } },
			{ T = 0.4, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
		},
		Beats = { { 0.12, "Sweat", 0.9 }, { 0.2, "Sweat", 1 }, { 0.28, "Sweat", 0.7 } },
	},
	Last = { -- agarra a gaveta e puxa, sacudindo a cabeça como quem disputa um chinelo
		Length = 0.56,
		Keys = {
			{ T = 0.1, Ease = "Out", Mark = { 0, -3.2, -2.2, 180 }, Root = { -10, 0, 0, 0, -0.5, 0.05 }, Waist = { -14, 0, 0 }, Neck = { 16, 0, 0 }, R = { "C", -0.55, 0.36, -0.98 }, L = { "C", 0.55, 0.36, -0.98 } },
			{ T = 0.2, Ease = "InOut", Root = { 2, 0, 6, 0.05, -0.62, 0.1 }, Waist = { 0, 0, 5 }, Neck = { 6, 16, 14 }, RF = { "M", 0.75, 0, 0.45 }, LF = { "M", -0.75, 0, -0.1 } },
			{ T = 0.29, Ease = "InOut", Root = { 0, 0, -6, -0.05, -0.6, 0.06 }, Waist = { -2, 0, -5 }, Neck = { 6, -16, -14 } },
			{ T = 0.38, Ease = "InOut", Root = { 3, 0, 6, 0.05, -0.64, 0.12 }, Waist = { 1, 0, 5 }, Neck = { 6, 16, 14 } },
			{ T = 0.46, Ease = "InOut", Root = { -2, 0, 0, 0, -0.6, 0.02 }, Waist = { -6, 0, 0 }, Neck = { 12, 0, 0 }, R = { "C", -0.55, 0.36, -0.98 }, L = { "C", 0.55, 0.36, -0.98 } },
			{ T = 0.56, Ease = "Slam", Root = { 14, 0, 0, 0, -0.3, 0.3 }, Waist = { 12, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 1.1, 0.7, -1.1 }, L = { "B", -1.1, 0.7, -1.1 } },
		},
		Beats = { { 0.2, "Hit", 0.16, { 0, 0.3, -0.9 } }, { 0.24, "Sweat", 0.8 }, { 0.38, "Hit", 0.2, { 0, 0.3, -0.9 } }, { 0.42, "Sweat", 0.9 }, { 0.56, "Burst", 0.3, { 0, 0.2, -0.6 } } },
	},
	Shots = {
		-- de trás do balcão, por cima do cachorro que mora nele: o nariz passeando na frente do caixa
		{ Phase = "Enter", A = { Pos = { 2.8, 2.7, 1.8 }, Look = { 0, 0.95, -1.7 }, Fov = 53, Roll = 3 }, B = { Pos = { 2.5, 2.6, 1.5 }, Look = { 0, 0.95, -1.7 }, Fov = 51, Roll = 0 }, Ease = "InOut" },
		-- cavucando, visto de cima e de lado; e ele se sacudindo
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { 3.3, 2.3, -0.6 }, Look = { 0, 0.75, -1.5 }, Fov = 52, Roll = -3 }, B = { Pos = { 3.0, 2.2, -0.7 }, Look = { 0, 0.75, -1.5 }, Fov = 50, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { -3.6, 1.3, 1.3 }, Look = { 0, 1.1, -2.0 }, Fov = 50, Roll = 3 }, B = { Pos = { -3.3, 1.3, 1.0 }, Look = { 0, 1.1, -2.0 }, Fov = 48, Roll = -2 }, Ease = "InOut" },
		-- a gaveta que não vem, rente ao balcão
		{ Phase = "Last", A = { Pos = { -3.8, 1.0, -0.9 }, Look = { 0, 0.85, -1.6 }, Fov = 54, Roll = 3 }, B = { Pos = { -3.5, 1.1, -0.5 }, Look = { 0, 1.0, -1.6 }, Fov = 56, Roll = 7 }, Ease = "InOut" },
	},
})

-- Surf: o balcão é o mar. De lado, os joelhos dobrados e os braços abertos, a onda leva ele e ele bate o quadril no caixa; quase cai, roda os
-- braços, se segura; agacha, pula virando no ar e o último encontrão abre a gaveta. Vai embora surfando
local ARM_OUT_R, ARM_OUT_L = { "B", 1.75, 0.75, -0.3 }, { "B", -1.75, 0.75, -0.3 }
Acts.Surf = ending("Arcade", {
	Style = "Surf",
	Sounds = {
		Hit = { { "Hit_Soco", 0.5, 0.8 } },
		Burst = { { "Hit_Soco", 0.8, 0.6 }, { "Gaveta", 1, 1 }, { "Notas", 0.9, 1 } },
	},
	Enter = { -- pula para a "prancha" e acha o equilíbrio
		Length = 0.5,
		Keys = {
			{ T = 0.18, Ease = "Out", Arc = 0.45, Mark = { 0, -3.2, -2.95, 90 }, Root = { -6, 0, 0, 0, -0.55, 0 }, Waist = { -8, 0, 0 }, Neck = { 6, 0, 0 }, R = ARM_OUT_R, L = ARM_OUT_L, RF = { "M", 0.95, 0, 0.15 }, LF = { "M", -0.95, 0, -0.1 } },
			{ T = 0.34, Ease = "InOut", Root = { -6, 0, 9, -0.2, -0.65, 0 }, Waist = { -8, 0, -6 }, Neck = { 6, 8, -4 }, R = { "B", 1.6, 1.25, -0.3 }, L = { "B", -1.7, 0.4, -0.35 } },
			{ T = 0.5, Ease = "InOut", Root = { -6, 0, -11, 0.3, -0.6, 0 }, Waist = { -8, 0, 7 }, Neck = { 6, 8, 5 }, R = { "B", 1.7, 0.4, -0.35 }, L = { "B", -1.6, 1.25, -0.3 } },
		},
		Beats = { { 0.02, "Hop", 0.6 }, { 0.18, "Step", 0.5 } },
	},
	Work = { -- vem a onda: o quadril no caixa, e volta
		Length = 0.55,
		Keys = {
			{ T = 0.2, Ease = "Slam", Mark = { 0, -3.2, -2.5, 90 }, Root = { -4, 0, 13, -0.42, -0.35, 0 }, Waist = { -6, 0, -10 }, Neck = { 4, 8, -6 }, R = { "B", 1.5, 1.45, -0.25 }, L = { "B", -1.5, 1.35, -0.45 } },
			{ T = 0.3, Ease = "Out", Root = { -5, 0, 4, -0.1, -0.5, 0 }, Waist = { -7, 0, -3 }, R = ARM_OUT_R, L = ARM_OUT_L },
			{ T = 0.55, Ease = "InOut", Mark = { 0, -3.2, -2.95, 90 }, Root = { -6, 0, -11, 0.3, -0.6, 0 }, Waist = { -8, 0, 7 }, Neck = { 6, 8, 5 }, R = { "B", 1.7, 0.4, -0.35 }, L = { "B", -1.6, 1.25, -0.3 } },
		},
		Beats = { { 0.2, "Hit", 0.45, { 0, 0.7, -0.9 } } },
	},
	WorkB = { -- escorregou! roda os braços num pé só, e se segura
		Length = 0.6,
		Keys = {
			{ T = 0.12, Ease = "Out", Root = { 8, 0, -20, 0.45, -0.3, 0 }, Waist = { 8, 0, 6 }, Neck = { -6, 8, 10 }, R = { "B", 1.45, 1.8, 0.1 }, L = { "B", -1.6, 0.1, -0.7 }, LF = { "M", -1.25, 0.75, -0.25, 20 } },
			{ T = 0.22, Ease = "Linear", R = { "B", 1.6, 0.1, -0.7 }, L = { "B", -1.45, 1.8, 0.1 }, Root = { 8, 0, -16, 0.45, -0.3, 0 } },
			{ T = 0.32, Ease = "Linear", R = { "B", 1.45, 1.8, 0.1 }, L = { "B", -1.6, 0.1, -0.7 }, Root = { 6, 0, -20, 0.45, -0.3, 0 }, LF = { "M", -1.3, 0.85, -0.2, 24 } },
			{ T = 0.42, Ease = "Linear", R = { "B", 1.6, 0.1, -0.7 }, L = { "B", -1.45, 1.8, 0.1 }, Neck = { 0, 8, 6 } },
			{ T = 0.6, Ease = "InOut", Root = { -6, 0, -11, 0.3, -0.6, 0 }, Waist = { -8, 0, 7 }, Neck = { 6, 8, 5 }, R = { "B", 1.7, 0.4, -0.35 }, L = { "B", -1.6, 1.25, -0.3 }, LF = { "M", -0.95, 0, -0.1 } },
		},
		Beats = { { 0.1, "Bang", 0.8 }, { 0.2, "Sweat", 0.9 }, { 0.36, "Sweat", 0.8 }, { 0.58, "Step", 0.5 } },
	},
	Last = { -- lá vem a grande: agacha, pula virando no ar e o outro lado do quadril acerta em cheio
		Length = 0.8,
		Keys = {
			{ T = 0.3, Ease = "InOut", Mark = { 0, -3.2, -3.15, 90 }, Root = { -14, 0, -4, 0.1, -1.0, 0 }, Waist = { -14, 0, 0 }, Neck = { 16, 10, 0 }, R = { "B", 1.5, 0.1, 0.5 }, L = { "B", -1.5, 0.1, 0.5 }, RF = { "M", 0.95, 0, 0.15 }, LF = { "M", -0.95, 0, -0.1 } },
			{ T = 0.4, Ease = "Linear", Root = { -15, 0, -4, 0.1, -1.05, 0 } },
			{ T = 0.68, Ease = "Linear", Arc = 1.1, Mark = { 0, -3.2, -2.7, 268 }, Root = { 2, 0, -6, 0.2, -0.05, 0 }, Waist = { 4, 0, 4 }, Neck = { 2, -8, 0 }, R = { "B", 1.4, 1.7, -0.2 }, L = { "B", -1.4, 1.7, -0.2 }, RF = { "M", 0.6, 0.3, 0.3, -30 }, LF = { "M", -0.6, 0.3, 0.3, -30 } },
			{ T = 0.8, Ease = "In", Mark = { 0, -3.2, -2.5, 268 }, Root = { -4, 0, -14, 0.42, -0.4, 0 }, Waist = { -6, 0, 10 }, Neck = { 4, -8, 6 }, R = { "B", 1.5, 1.3, -0.45 }, L = { "B", -1.5, 1.45, -0.25 }, RF = { "M", 0.95, 0, 0 }, LF = { "M", -0.95, 0, 0.1 } },
		},
		Beats = { { 0.42, "Hop", 1 }, { 0.8, "Burst", 0.7, { 0, 0.5, -0.7 } } },
	},
	Leave = { -- surfando, de lado
		Length = 0.46,
		Keys = {
			{ T = 0.02, Ease = "Hold", Bag = 0 },
			{ T = 0.12, Ease = "Out", Root = { -6, 70, 0, 0, -0.5, 0 }, Waist = { -8, 0, 0 }, Neck = { 4, -50, 0 }, R = ARM_OUT_R, L = ARM_OUT_L, RF = { "M", 0.3, 0, 0.8 }, LF = { "M", -0.3, 0, -0.8 } },
			{ T = 0.36, Ease = "Linear", Mark = "Home", Root = { -6, 70, 7, 0, -0.45, 0 }, R = { "B", 1.6, 1.2, -0.3 }, L = { "B", -1.7, 0.35, -0.35 } },
			{ T = 0.46, Ease = "Out", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, -1, -0.3 }, L = { "B", -1.5, -1, -0.3 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 }, Drawer = 0 },
		},
		Beats = { { 0, "Hop", 0.4 }, { 0.36, "Step", 0.4 } },
	},
	Shots = {
		-- ele olha para a câmera, os braços abertos, e a câmera balança junto com o mar
		{ Phase = "Enter", A = { Pos = { -5.4, 1.5, -2.2 }, Look = { 0, 0.7, -2.4 }, Fov = 54, Roll = 6 }, B = { Pos = { -5.0, 1.3, -2.1 }, Look = { 0, 0.7, -2.3 }, Fov = 54, Roll = -5 }, Ease = "InOut" },
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { -5.0, 1.0, -1.8 }, Look = { 0, 0.7, -2.1 }, Fov = 54, Roll = -5 }, B = { Pos = { -4.6, 0.9, -1.7 }, Look = { 0, 0.7, -2.1 }, Fov = 54, Roll = 5 }, Ease = "InOut" },
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { -2.3, 2.5, 2.1 }, Look = { 0, 0.9, -2.2 }, Fov = 54, Roll = 5 }, B = { Pos = { -2.1, 2.3, 1.9 }, Look = { 0, 0.9, -2.2 }, Fov = 54, Roll = -6 }, Ease = "InOut" },
		-- rente ao chão: o pulo que vira no ar
		{ Phase = "Last", A = { Pos = { -5.6, -1.6, -3.4 }, Look = { 0, 0.2, -2.7 }, Fov = 58, Roll = -4 }, B = { Pos = { -4.8, -1.2, -3.2 }, Look = { 0, 0.8, -2.2 }, Fov = 60, Roll = 6 }, Ease = "InOut" },
		-- a saída: ele vai embora surfando, e a gaivota do balcão fica olhando
		{ Phase = "Leave", A = { Pos = { 2.6, 2.6, 2.6 }, Look = { -0.8, 0.6, -3 }, Fov = 54 }, B = { Pos = { 2.9, 2.8, 3.0 }, Look = { -0.8, 0.6, -3 }, Fov = 57 }, Ease = "Out" },
	},
})

-- Fósseis: igual quem desenterra osso. A lupa no olho, espana as teclas com os dedos, sopra a poeira e leva a poeira na cara, dá três toquinhos
-- do lado do caixa com o ouvido colado... aqui é oco! E a gaveta vem sozinha
local STEADY = { "C", 1.05, 0.7, -0.6 } -- a esquerda segura a peça, como quem tem medo de quebrar
Acts.Fosseis = ending("Relojoaria", {
	Style = "Brush",
	Sounds = {
		Key = { { "Slip", 0.22, 1.9 } },
		Hop = { { "Slip", 0.5, 0.7 } },
		Hit = { { "Hit_Chinelo", 0.45, 1.25 } },
		Burst = { { "Gaveta", 0.6, 0.75 } },
	},
	Enter = { -- abaixa na altura do caixa e passeia a lupa por ele
		Length = 0.7,
		Keys = {
			{ T = 0.2, Ease = "Out", Mark = { 0.1, -3.2, -2.35, 180 }, Root = { -9, 0, -5, -0.3, -0.3, 0 }, Waist = { -12, -8, 0 }, Neck = { 12, 6, -6 }, R = { "B", 0.42, 1.5, -1.0 }, L = STEADY, RF = { "M", 0.7, 0, 0.2 }, LF = { "M", -0.6, 0, -0.15 } },
			{ T = 0.48, Ease = "InOut", Root = { -10, 0, 5, 0.28, -0.38, 0 }, Waist = { -13, 8, 0 }, Neck = { 14, -6, 8 } },
			{ T = 0.7, Ease = "InOut", Root = { -8, 0, 0, 0, -0.25, 0 }, Waist = { -11, 0, 0 }, Neck = { 26, 0, 0 }, R = { "C", -0.95, 1.24, -0.26, 0.2 }, L = STEADY },
		},
		Beats = { { 0.2, "Step", 0.3 } },
	},
	Work = { -- espana: quatro passadas curtas, a cabeça vai junto
		Length = 0.6,
		Keys = {
			{ T = 0.13, Ease = "InOut", R = { "C", -0.16, 1.3, -0.16, 0.12 }, Neck = { 28, -10, 5 }, Root = { -8, 0, 2, 0.08, -0.27, 0 } },
			{ T = 0.28, Ease = "InOut", R = { "C", -0.95, 1.3, -0.16, 0.12 }, Neck = { 28, 10, -5 }, Root = { -8, 0, -2, -0.08, -0.27, 0 } },
			{ T = 0.42, Ease = "InOut", R = { "C", -0.16, 1.24, -0.28, 0.12 }, Neck = { 28, -10, 5 }, Root = { -8, 0, 2, 0.08, -0.27, 0 } },
			{ T = 0.6, Ease = "InOut", Root = { -8, 0, 0, 0, -0.25, 0 }, Waist = { -11, 0, 0 }, Neck = { 26, 0, 0 }, R = { "C", -0.95, 1.24, -0.26, 0.2 }, L = STEADY },
		},
		Beats = { { 0.1, "Key", 1, { -0.4, 1.3, -0.2 } }, { 0.25, "Key", 1, { -0.7, 1.3, -0.2 } }, { 0.39, "Key", 1, { -0.4, 1.25, -0.3 } } },
	},
	WorkB = { -- enche o peito, sopra... e a poeira volta toda nele: espirro
		Length = 0.9,
		Keys = {
			{ T = 0.22, Ease = "InOut", Root = { 6, 0, 0, 0, -0.1, 0.15 }, Waist = { 8, 0, 0 }, Neck = { -10, 0, 0 }, R = { "B", 1.2, -0.5, -0.4 } },
			{ T = 0.36, Ease = "Slam", Root = { -10, 0, 0, 0, -0.25, -0.05 }, Waist = { -13, 0, 0 }, Neck = { 14, 0, 0 }, R = { "B", 1.25, -0.6, -0.1 } },
			{ T = 0.5, Ease = "Linear", Root = { -10, 0, 0, 0, -0.25, -0.05 }, Waist = { -13, 0, 0 }, Neck = { 12, 0, 0 } },
			{ T = 0.62, Ease = "Out", Root = { 8, 0, 0, 0, -0.1, 0.2 }, Waist = { 10, 0, 0 }, Neck = { -20, 0, 0 }, R = { "B", 0.3, 1.25, -1.05 } },
			{ T = 0.72, Ease = "Slam", Root = { -8, 6, 0, 0, -0.25, 0 }, Waist = { -12, 10, 0 }, Neck = { 26, 6, 0 }, R = { "B", 0.2, 1.3, -1.0 } },
			{ T = 0.9, Ease = "InOut", Root = { -8, 0, 0, 0, -0.25, 0 }, Waist = { -11, 0, 0 }, Neck = { 26, 0, 0 }, R = { "C", -0.95, 1.24, -0.26, 0.2 }, L = STEADY },
		},
		Beats = { { 0.36, "Hop", 1 }, { 0.72, "Sweat", 1 } },
	},
	Last = { -- toc... toc... TOC: o ouvido colado, e a gaveta responde
		Length = 0.95,
		Keys = {
			{ T = 0.16, Ease = "InOut", Mark = { 0.25, -3.2, -2.05, 180 }, Root = { -7, 0, 0, 0, -0.78, 0 }, Waist = { -9, 20, 0 }, Neck = { 2, 64, 0 }, R = { "C", -0.42, 1.24, -0.28 }, L = { "C", 1.48, 0.72, -0.35, 0.2 }, RF = { "M", 0.7, 0, 0.2 }, LF = { "M", -0.6, 0, -0.1 } },
			{ T = 0.24, Ease = "Slam", L = { "C", 1.22, 0.72, -0.35 } },
			{ T = 0.36, Ease = "Out", L = { "C", 1.48, 0.72, -0.35 } },
			{ T = 0.44, Ease = "Slam", L = { "C", 1.22, 0.72, -0.35 }, Neck = { 2, 64, 0 } },
			{ T = 0.6, Ease = "Out", L = { "C", 1.62, 0.8, -0.35 }, Neck = { -3, 66, 0 }, Root = { -7, 0, 0, 0, -0.78, 0 } },
			{ T = 0.7, Ease = "Slam", L = { "C", 1.22, 0.72, -0.35 }, Neck = { 6, 60, 0 }, Mark = { 0.25, -3.2, -2.05, 180 }, Root = { -5, 0, 0, 0, -0.66, 0 }, Waist = { -6, 20, 0 }, R = { "C", -0.42, 1.24, -0.28 } },
			{ T = 0.95, Ease = "InOut", Mark = { 0.3, -3.2, -2.45, 180 }, Root = { -2, 0, 0, 0, -0.3, 0 }, Waist = { -4, 6, 0 }, Neck = { -6, 34, 0 }, R = { "B", 0.75, 1.0, -0.95 }, L = { "B", -1.45, -0.6, 0.3 }, LF = { "M", -0.55, 0, 0 } },
		},
		Beats = { { 0.24, "Hit", 0.08, { 0.6, 0.7, 0.3 } }, { 0.44, "Hit", 0.08, { 0.6, 0.7, 0.3 } }, { 0.7, "Hit", 0.14, { 0.6, 0.7, 0.3 } }, { 0.76, "Click", 1 }, { 0.95, "Burst", 0.15, { -1.2, 0.2, 0.6 } } },
	},
	Shots = {
		-- do lado, na altura do caixa: o olho dele atrás da lupa
		{ Phase = "Enter", A = { Pos = { 4.0, 2.1, 1.0 }, Look = { 0.1, 1.2, -1.7 }, Fov = 46 }, B = { Pos = { 3.6, 2.2, 1.2 }, Look = { 0.05, 1.3, -1.6 }, Fov = 44 }, Ease = "InOut" },
		-- a mão espanando as teclas
		{ Phase = "Work", From = 0, To = 0.42, A = { Pos = { 3.4, 2.7, 1.6 }, Look = { 0, 1.3, -1.4 }, Fov = 46 }, B = { Pos = { 3.1, 2.6, 1.7 }, Look = { 0, 1.3, -1.4 }, Fov = 44 }, Ease = "InOut" },
		-- o sopro e o espirro, de cima
		{ Phase = "Work", From = 0.42, To = 1, A = { Pos = { 1.8, 3.9, 2.1 }, Look = { 0.05, 1.45, -1.8 }, Fov = 50 }, B = { Pos = { 1.5, 3.6, 1.8 }, Look = { 0.05, 1.45, -1.8 }, Fov = 48 }, Ease = "InOut" },
		-- o rosto colado e o dedo batendo do lado; ela continua no fim
		{ Phase = "Last", A = { Pos = { 4.7, 1.8, -0.35 }, Look = { 0.4, 0.88, -1.6 }, Fov = 48 }, B = { Pos = { 4.05, 1.55, -0.8 }, Look = { 0.35, 0.95, -1.7 }, Fov = 47 }, Ease = "Linear" },
	},
})

-- Tênis: pé de vento. Entra rodando num pé só, corre parado de cara para a câmera (os pés somem de tão depressa), para, amarra o cadarço num
-- puxão, toma distância e a gaveta leva uma voadora de lado
local RUN_A_R, RUN_A_L = { "B", 1.05, 0.55, -0.85 }, { "B", -1.15, -0.55, 0.45 }
local RUN_B_R, RUN_B_L = { "B", 1.15, -0.55, 0.45 }, { "B", -1.05, 0.55, -0.85 }
local LACE_R, LACE_L = { "M", 0.5, 0.8, -1.0 }, { "M", -0.05, 0.9, -0.95 }
Acts.Tenis = ending("Arcade", {
	Style = "Sprint",
	Sounds = {
		Step = { { "Hit_Chinelo", 0.22, 1.5 } },
		Burst = { { "Hit_TacoMadeira", 1, 0.8 }, { "Gaveta", 1, 1.05 }, { "Notas", 0.9, 1 } },
	},
	Enter = { -- a pirueta
		Length = 0.55,
		Keys = {
			{ T = 0.14, Ease = "In", Arc = 0.2, Mark = { 0.2, -3.2, -3.0, 300 }, Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 0.7, 0.3, -1.0 }, L = { "B", -0.7, 0.3, -1.0 }, RF = { "M", 0.2, 0, 0 }, LF = { "M", -0.45, 0.7, 0.1, 10 } },
			{ T = 0.26, Ease = "Linear", Mark = { 0.1, -3.2, -2.9, 60 }, R = { "B", 0.45, 0.35, -0.95 }, L = { "B", -0.45, 0.35, -0.95 } },
			{ T = 0.38, Ease = "Out", Mark = { 0, -3.2, -2.8, 180 }, Root = { 4, 0, 6, 0.15, -0.1, 0 }, Neck = { 0, 6, -8 }, R = { "B", 1.55, 1.3, -0.5 }, L = { "B", -1.55, 1.3, -0.5 }, LF = { "M", -0.7, 0, 0.1 }, RF = { "M", 0.6, 0, 0 } },
			{ T = 0.55, Ease = "InOut", Mark = { 0, -3.2, -2.9, 90 }, Root = { -7, 0, 0, 0, -0.15, 0 }, Waist = { -9, 0, 0 }, Neck = { 12, 0, 0 }, R = RUN_A_R, L = RUN_A_L },
		},
		Beats = { { 0.02, "Hop", 0.5 }, { 0.38, "Step", 0.8 } },
	},
	Work = { -- corre parado: seis passadas
		Length = 0.6,
		Keys = {
			{ T = 0.1, Ease = "Linear", R = RUN_B_R, L = RUN_B_L, RF = { "M", 0.45, 1.05, -0.55, -10 }, LF = { "M", -0.45, 0, 0.35, -30 }, Root = { -8, 4, 0, 0, 0.02, 0 } },
			{ T = 0.2, Ease = "Linear", R = RUN_A_R, L = RUN_A_L, RF = { "M", 0.45, 0, 0.35, -30 }, LF = { "M", -0.45, 1.05, -0.55, -10 }, Root = { -8, -4, 0, 0, 0.02, 0 } },
			{ T = 0.3, Ease = "Linear", R = RUN_B_R, L = RUN_B_L, RF = { "M", 0.45, 1.05, -0.55, -10 }, LF = { "M", -0.45, 0, 0.35, -30 }, Root = { -8, 4, 0, 0, 0.02, 0 } },
			{ T = 0.4, Ease = "Linear", R = RUN_A_R, L = RUN_A_L, RF = { "M", 0.45, 0, 0.35, -30 }, LF = { "M", -0.45, 1.05, -0.55, -10 }, Root = { -8, -4, 0, 0, 0.02, 0 } },
			{ T = 0.5, Ease = "Linear", R = RUN_B_R, L = RUN_B_L, RF = { "M", 0.45, 1.05, -0.55, -10 }, LF = { "M", -0.45, 0, 0.35, -30 }, Root = { -8, 4, 0, 0, 0.02, 0 } },
			{ T = 0.6, Ease = "Linear", Mark = { 0, -3.2, -2.9, 90 }, Root = { -7, 0, 0, 0, -0.15, 0 }, Waist = { -9, 0, 0 }, Neck = { 12, 0, 0 }, R = RUN_A_R, L = RUN_A_L, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.7, 0, 0.1 } },
		},
		Beats = { { 0.1, "Step", 0.4 }, { 0.2, "Step", 0.4 }, { 0.3, "Step", 0.4 }, { 0.4, "Step", 0.4 }, { 0.5, "Step", 0.4 }, { 0.6, "Sweat", 0.9 } },
	},
	WorkB = { -- opa: o cadarço. Um joelho dobrado, dois puxões, e de pé
		Length = 0.8,
		Keys = {
			{ T = 0.2, Ease = "Out", Mark = { 0.3, -3.2, -2.9, 90 }, Root = { -16, 0, 0, 0, -1.1, 0 }, Waist = { -36, 0, 0 }, Neck = { 28, 0, 0 }, R = LACE_R, L = LACE_L, RF = { "M", 0.35, 0, -0.75 }, LF = { "M", -0.45, 0.1, 0.75, -40 } },
			{ T = 0.32, Ease = "Fast", R = { "M", 1.0, 1.15, -0.85 }, L = { "M", -0.55, 1.2, -0.85 } },
			{ T = 0.42, Ease = "InOut", R = LACE_R, L = LACE_L },
			{ T = 0.54, Ease = "Fast", Root = { -14, 0, 0, 0, -1.05, 0 }, Waist = { -32, 0, 0 }, Neck = { 24, 0, 0 }, R = { "M", 1.1, 1.25, -0.8 }, L = { "M", -0.65, 1.3, -0.8 } },
			{ T = 0.8, Ease = "InOut", Mark = { 0, -3.2, -2.9, 90 }, Root = { -7, 0, 0, 0, -0.15, 0 }, Waist = { -9, 0, 0 }, Neck = { 12, 0, 0 }, R = RUN_A_R, L = RUN_A_L, RF = { "M", 0.6, 0, 0 }, LF = { "M", -0.7, 0, 0.1 } },
		},
		Beats = { { 0.04, "Bang", 0.8 }, { 0.3, "Hop", 0.3 }, { 0.52, "Hop", 0.3 } },
	},
	Last = { -- toma distância... e a voadora, de lado
		Length = 0.9,
		Keys = {
			{ T = 0.28, Ease = "Out", Arc = 0.3, Mark = { 0.2, -3.2, -4.9, 90 }, Root = { -6, 0, 6, 0, -0.4, 0 }, Waist = { -8, 0, 4 }, Neck = { 8, -30, 0 }, R = { "B", 1.3, 0.5, -0.6 }, L = { "B", -0.9, 0.6, -0.9 }, RF = { "M", 0.7, 0, 0 }, LF = { "M", -0.6, 0, 0 } },
			{ T = 0.48, Ease = "InOut", Root = { -8, 0, 8, 0.1, -0.85, 0 }, Waist = { -12, 0, 6 }, Neck = { 12, -34, 0 }, R = { "B", 1.35, 0.4, -0.5 }, L = { "B", -0.8, 0.7, -0.9 } },
			{ T = 0.68, Ease = "Out", Mark = { 0.1, -2.1, -4.2, 90 }, Root = { 0, 0, -10, 0, 0, 0 }, Waist = { 0, 0, -6 }, Neck = { 2, -40, 0 }, R = { "B", 1.5, 1.0, -0.3 }, L = { "B", -1.1, 0.7, -0.7 }, RF = { "M", 0.3, 0.8, 0.2, -20 }, LF = { "M", -0.55, 1.2, -0.2, 0 } },
			{ T = 0.9, Ease = "In", Mark = { 0, -2.1, -3.45, 90 }, Root = { 0, 0, -24, -0.2, 0.05, 0 }, Waist = { 0, 0, -8 }, Neck = { 2, -40, 14 }, R = { "B", 1.6, 1.2, -0.1 }, L = { "B", -1.3, 0.6, -0.5 }, RF = { "M", 0.35, 0.85, 0.35, -30 }, LF = { "C", 0, 0.3, -1.05, 0 } },
		},
		Beats = { { 0.04, "Step", 0.5 }, { 0.28, "Step", 0.7 }, { 0.5, "Hop", 1 }, { 0.9, "Burst", 0.8, { 0, 0.4, -0.7 } } },
	},
	Shots = {
		-- de frente, a câmera gira junto com a pirueta
		{ Phase = "Enter", A = { Pos = { 3.6, 2.6, 2.2 }, Look = { 0, 1.0, -2.6 }, Fov = 52, Roll = 6 }, B = { Pos = { 3.0, 2.3, 2.5 }, Look = { 0, 1.2, -2.6 }, Fov = 48, Roll = 0 }, Ease = "InOut" },
		-- ele corre na direção da câmera, e ela foge
		{ Phase = "Work", From = 0, To = 0.36, A = { Pos = { -5.8, 0.5, -3.0 }, Look = { 0, -0.05, -2.4 }, Fov = 57, Roll = -3 }, B = { Pos = { -6.4, 0.3, -3.0 }, Look = { 0, -0.1, -2.4 }, Fov = 56, Roll = 3 }, Ease = "InOut" },
		-- rente ao chão: o tênis e o cadarço
		{ Phase = "Work", From = 0.36, To = 1, A = { Pos = { -5.4, -1.5, -4.4 }, Look = { 0, -0.45, -2.4 }, Fov = 60, Roll = 0 }, B = { Pos = { -5.8, -1.1, -4.1 }, Look = { 0, -0.3, -2.4 }, Fov = 59, Roll = 0 }, Ease = "InOut" },
		-- de lado: a corrida, o pulo, o pé na gaveta
		{ Phase = "Last", A = { Pos = { -6.6, -0.6, -3.0 }, Look = { 0, -0.3, -2.9 }, Fov = 58, Roll = 4 }, B = { Pos = { -5.6, -0.3, -2.5 }, Look = { 0, 0.3, -2.2 }, Fov = 58, Roll = -4 }, Ease = "InOut" },
	},
})

-- Antiquário: trem velho só pega no tranco. Uma mesura para a freguesia, gira a manivela do caixa como quem liga carro antigo, para, enxuga a
-- testa e faz um carinho nele ("vai, meu velho"); no fim, o tapa em cima resolve
local PET = { "C", 0.66, 1.16, -0.5, 0.1 } -- a mão esquerda em cima das teclas, fazendo carinho
local HOLD = { "C", 1.08, 0.75, -0.6 }
Acts.Antiquario = ending("Padaria", {
	Style = "Crank",
	Sounds = {
		Key = { { "Hit_PeDeCabra", 0.14, 2.3 } },
		Hop = { { "Throw", 0.3, 0.7 } },
		Burst = { { "Hit_Soco", 1, 0.9 }, { "Gaveta", 1, 0.85 }, { "Notas", 0.9, 1 } },
	},
	Enter = { -- a mesura
		Length = 0.7,
		Keys = {
			{ T = 0.16, Ease = "Out", Mark = { 0, -3.2, -2.9, 180 }, Root = { 2, 0, 0, 0, 0, 0 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 1.5, 0.9, -0.7 }, L = { "B", -0.5, -0.4, 0.75 }, RF = { "M", 0.45, 0, -0.35 }, LF = { "M", -0.4, 0, 0.25 } },
			{ T = 0.38, Ease = "InOut", Root = { -16, 0, 0, 0, -0.12, 0 }, Waist = { -22, 0, 0 }, Neck = { 6, 0, 0 }, R = { "B", 0.1, 0.1, -0.95 }, L = { "B", -0.5, -0.4, 0.75 } },
			{ T = 0.7, Ease = "InOut", Mark = { -0.15, -3.2, -2.3, 180 }, Root = { -6, 0, -3, -0.1, -0.1, 0 }, Waist = { -8, -6, 0 }, Neck = { 14, 10, 0 }, R = { "C", -1.5, 1.2, -0.2 }, L = HOLD, RF = { "M", 0.75, 0, 0.1 }, LF = { "M", -0.65, 0, 0 } },
		},
		Beats = { { 0.16, "Step", 0.4 }, { 0.6, "Step", 0.3 } },
	},
	Work = { -- duas voltas de manivela
		Length = 0.64,
		Keys = {
			{ T = 0.08, Ease = "Linear", R = { "C", -1.5, 0.78, -0.66 }, Root = { -8, 0, -4, -0.12, -0.22, 0 } },
			{ T = 0.16, Ease = "Linear", R = { "C", -1.5, 0.36, -0.2 }, Root = { -9, 0, -5, -0.14, -0.3, 0 }, Neck = { 16, 10, -4 } },
			{ T = 0.24, Ease = "Linear", R = { "C", -1.5, 0.78, 0.18 }, Root = { -8, 0, -4, -0.12, -0.2, 0 } },
			{ T = 0.32, Ease = "Linear", R = { "C", -1.5, 1.2, -0.2 }, Root = { -6, 0, -3, -0.1, -0.1, 0 }, Neck = { 14, 10, 4 } },
			{ T = 0.4, Ease = "Linear", R = { "C", -1.5, 0.78, -0.66 }, Root = { -8, 0, -4, -0.12, -0.22, 0 } },
			{ T = 0.48, Ease = "Linear", R = { "C", -1.5, 0.36, -0.2 }, Root = { -9, 0, -5, -0.14, -0.3, 0 }, Neck = { 16, 10, -4 } },
			{ T = 0.56, Ease = "Linear", R = { "C", -1.5, 0.78, 0.18 }, Root = { -8, 0, -4, -0.12, -0.2, 0 } },
			{ T = 0.64, Ease = "Linear", R = { "C", -1.5, 1.2, -0.2 }, Root = { -6, 0, -3, -0.1, -0.1, 0 }, Waist = { -8, -6, 0 }, Neck = { 14, 10, 0 }, L = HOLD },
		},
		Beats = { { 0.08, "Key", 1, { -1.3, 1.1, 0 } }, { 0.24, "Key", 1, { -1.3, 1.1, 0 } }, { 0.4, "Key", 1, { -1.3, 1.1, 0 } }, { 0.56, "Key", 1, { -1.3, 1.1, 0 } } },
	},
	WorkB = { -- nada... enxuga a testa e faz um carinho no velhinho
		Length = 0.86,
		Keys = {
			{ T = 0.18, Ease = "InOut", Root = { 4, 0, 2, 0.05, -0.05, 0.05 }, Waist = { 4, 0, 0 }, Neck = { -4, -6, 6 }, R = { "B", 0.62, 1.95, -0.75 } },
			{ T = 0.34, Ease = "InOut", R = { "B", -0.1, 1.95, -0.85 }, Neck = { -4, 6, -6 }, L = PET },
			{ T = 0.46, Ease = "InOut", Root = { -4, 0, -3, 0.05, -0.08, 0 }, Waist = { -6, 6, 0 }, Neck = { 16, -6, -10 }, R = { "B", 1.3, -0.5, -0.4 }, L = { "C", 0.2, 1.2, -0.42, 0.1 } },
			{ T = 0.6, Ease = "InOut", L = PET },
			{ T = 0.86, Ease = "InOut", Root = { -6, 0, -3, -0.1, -0.1, 0 }, Waist = { -8, -6, 0 }, Neck = { 14, 10, 0 }, R = { "C", -1.5, 1.2, -0.2 }, L = HOLD },
		},
		Beats = { { 0.2, "Sweat", 0.9 } },
	},
	Last = { -- então tá: a mão sobe devagar, ele mira... e o tapa
		Length = 0.86,
		Keys = {
			{ T = 0.3, Ease = "InOut", Mark = { 0.1, -3.2, -2.35, 180 }, Root = { 8, 0, 5, 0.1, 0.05, 0.1 }, Waist = { 10, -14, 0 }, Neck = { 2, 12, 6 }, R = { "B", 1.2, 2.3, 0.1 }, L = { "C", 1.05, 0.6, -0.6 }, RF = { "M", 0.7, 0, 0.1 }, LF = { "M", -0.65, 0, 0 } },
			{ T = 0.5, Ease = "Linear", Root = { 10, 0, 6, 0.12, 0.08, 0.12 }, R = { "B", 1.25, 2.4, 0.15 } },
			{ T = 0.62, Ease = "Slam", Root = { -12, 0, -4, -0.1, -0.25, 0 }, Waist = { -16, 8, 0 }, Neck = { 22, -8, 0 }, R = { "C", -0.62, 1.34, -0.2 }, L = { "C", 1.05, 0.6, -0.6 } },
			{ T = 0.72, Ease = "Out", Root = { -8, 0, -2, -0.05, -0.18, 0 }, R = { "C", -0.62, 1.5, -0.24 } },
			{ T = 0.86, Ease = "Linear", Mark = { 0.1, -3.2, -2.35, 180 }, Root = { -6, 0, 0, 0, -0.12, 0 }, Waist = { -10, 4, 0 }, Neck = { 26, -4, 8 }, R = { "B", 1.0, 0.9, -0.9 }, L = { "C", 1.05, 0.6, -0.6 } },
		},
		Beats = { { 0.3, "Hop", 0.4 }, { 0.62, "Hit", 0.5, { -0.6, 1.3, -0.1 } }, { 0.86, "Burst", 0.6, { -0.4, 0.4, -0.7 } } },
	},
	Shots = {
		-- de frente, por cima do caixa: o cumprimento
		{ Phase = "Enter", A = { Pos = { 3.5, 2.6, 1.9 }, Look = { 0.1, 1.2, -2.4 }, Fov = 50 }, B = { Pos = { 3.2, 2.3, 1.6 }, Look = { 0.1, 1.0, -2.3 }, Fov = 48 }, Ease = "InOut" },
		-- do lado da manivela
		{ Phase = "Work", From = 0, To = 0.34, A = { Pos = { -4.4, 2.0, 1.7 }, Look = { -0.35, 1.0, -1.5 }, Fov = 46, Roll = -2 }, B = { Pos = { -4.1, 1.8, 1.5 }, Look = { -0.35, 1.0, -1.5 }, Fov = 44, Roll = 2 }, Ease = "InOut" },
		-- do outro lado: o carinho
		{ Phase = "Work", From = 0.34, To = 0.67, A = { Pos = { 3.6, 2.7, 1.5 }, Look = { 0.05, 1.35, -1.5 }, Fov = 46 }, B = { Pos = { 3.3, 2.6, 1.7 }, Look = { 0.05, 1.35, -1.5 }, Fov = 44 }, Ease = "InOut" },
		{ Phase = "Work", From = 0.67, To = 1, A = { Pos = { -3.9, 2.8, 1.9 }, Look = { -0.2, 1.2, -1.6 }, Fov = 46 }, B = { Pos = { -3.5, 3.0, 2.1 }, Look = { -0.1, 1.3, -1.6 }, Fov = 44 }, Ease = "InOut" },
		{ Phase = "Last", A = { Pos = { 3.4, 2.4, 2.6 }, Look = { 0, 1.7, -1.8 }, Fov = 50, Roll = 0 }, B = { Pos = { 2.9, 2.2, 2.2 }, Look = { 0, 1.5, -1.6 }, Fov = 48, Roll = 3 }, Ease = "InOut" },
	},
})

-- Câmbio: conta igual caixa de banco. Ajeita a gravata, molha o dedo na língua e conta nas teclas: um, dois, três... se perde, coça a cabeça, molha
-- o dedo de novo e começa outra vez; no fim desiste da conta e leva tudo. O guichê de vidro fica no balcão do lado +X: o saco vai para o outro, e as
-- câmeras passam entre ele e o caixa
local LICK = { "B", 0.2, 1.2, -1.02 } -- o dedo na língua
local ONE, TWO, THREE = { "C", -0.95, 1.12, -0.28 }, { "C", -0.56, 1.12, -0.28 }, { "C", -0.18, 1.12, -0.28 }
local ONE_UP, TWO_UP, THREE_UP = { "C", -0.95, 1.5, -0.5 }, { "C", -0.56, 1.5, -0.5 }, { "C", -0.18, 1.5, -0.5 }
local LEAN = { "C", 1.05, 0.12, -1.35 } -- a mão esquerda apoiada no balcão
Acts.Cambio = ending("Relojoaria", {
	Style = "Count",
	Money = { Bills = 12, Coins = 22, Up = 0.42, Scale = 0.72 },
	Sounds = {
		Key = { { "Tchaching", 0.16, 1.9 } },
		Hop = { { "Slip", 0.35, 1.7 } },
		Burst = { { "Gaveta", 0.9, 0.9 }, { "Tchaching", 0.7, 0.95 } },
	},
	Enter = { -- a gravata no lugar, o queixo para cima; e o dedo na língua
		Length = 0.78,
		Keys = {
			{ T = 0.16, Ease = "Out", Mark = { 0, -3.2, -2.35, 180 }, Root = { 4, 0, 0, 0, 0, 0 }, Waist = { 6, 0, 0 }, Neck = { -6, 0, 0 }, R = { "B", 0.22, 0.35, -1.05 }, L = { "B", -0.22, 0.35, -1.05 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.27, Ease = "InOut", Neck = { -8, 16, 7 }, R = { "B", 0.3, 0.42, -1.02 }, L = { "B", -0.14, 0.3, -1.06 } },
			{ T = 0.38, Ease = "InOut", Neck = { -8, -16, -7 }, R = { "B", 0.14, 0.3, -1.06 }, L = { "B", -0.3, 0.42, -1.02 } },
			{ T = 0.52, Ease = "InOut", Root = { -2, 0, 0, 0, -0.05, 0 }, Waist = { -4, 0, 0 }, Neck = { 6, 0, 0 }, R = LICK, L = LEAN },
			{ T = 0.6, Ease = "Linear", Neck = { 0, 0, 0 }, R = { "B", 0.2, 1.32, -1.02 } },
			{ T = 0.78, Ease = "InOut", Root = { -6, 0, 0, 0, -0.12, 0 }, Waist = { -10, 6, 0 }, Neck = { 20, 8, 0 }, R = ONE_UP, L = LEAN },
		},
		Beats = { { 0.16, "Step", 0.3 }, { 0.6, "Hop", 1 } },
	},
	Work = { -- um... dois... três... a cabeça conta junto
		Length = 0.66,
		Keys = {
			{ T = 0.08, Ease = "In", R = ONE, Neck = { 26, 8, 0 } },
			{ T = 0.2, Ease = "InOut", R = TWO_UP, Neck = { 18, 2, 0 }, Waist = { -10, 2, 0 } },
			{ T = 0.28, Ease = "In", R = TWO, Neck = { 26, 0, 0 } },
			{ T = 0.4, Ease = "InOut", R = THREE_UP, Neck = { 18, -8, 0 }, Waist = { -10, -4, 0 } },
			{ T = 0.48, Ease = "In", R = THREE, Neck = { 26, -8, 0 } },
			{ T = 0.66, Ease = "InOut", Root = { -6, 0, 0, 0, -0.12, 0 }, Waist = { -10, 6, 0 }, Neck = { 20, 8, 0 }, R = ONE_UP, L = LEAN },
		},
		Beats = { { 0.08, "Key", 1, { -0.95, 1.15, -0.25 } }, { 0.28, "Key", 1, { -0.56, 1.15, -0.25 } }, { 0.48, "Key", 1, { -0.18, 1.15, -0.25 } } },
	},
	WorkB = { -- era três ou quatro? olha para o teto, coça a cabeça... molha o dedo e volta para o um
		Length = 1.06,
		Keys = {
			{ T = 0.18, Ease = "Out", Root = { 4, 0, 3, 0.04, 0, 0.08 }, Waist = { 6, 0, 0 }, Neck = { -20, -10, 8 }, R = { "B", 0.85, 1.85, -0.2 } },
			{ T = 0.28, Ease = "InOut", R = { "B", 0.62, 2.02, -0.1 }, Neck = { -20, -10, 5 } },
			{ T = 0.38, Ease = "InOut", R = { "B", 0.85, 1.85, -0.2 }, Neck = { -20, 6, -6 } },
			{ T = 0.48, Ease = "InOut", R = { "B", 0.62, 2.02, -0.1 }, Neck = { -18, 8, -8 } },
			{ T = 0.7, Ease = "InOut", Root = { -2, 0, 0, 0, -0.05, 0 }, Waist = { -4, 0, 0 }, Neck = { 6, 0, 0 }, R = LICK },
			{ T = 0.8, Ease = "Linear", Neck = { 0, 0, 0 }, R = { "B", 0.2, 1.32, -1.02 } },
			{ T = 1.06, Ease = "InOut", Root = { -6, 0, 0, 0, -0.12, 0 }, Waist = { -10, 6, 0 }, Neck = { 20, 8, 0 }, R = ONE_UP, L = LEAN },
		},
		Beats = { { 0.22, "Sweat", 0.8 }, { 0.8, "Hop", 1 } },
	},
	Last = { -- ah, quer saber? dá de ombros, um tapa nas teclas... e a gaveta vem
		Length = 0.95,
		Keys = {
			{ T = 0.2, Ease = "Out", Root = { 8, 0, 0, 0, 0, 0.1 }, Waist = { 8, 0, 0 }, Neck = { -8, -26, -8 }, R = { "B", 1.45, 0.3, -0.75 }, L = { "B", -1.45, 0.3, -0.75 } },
			{ T = 0.4, Ease = "Linear", Neck = { -4, -14, 8 }, R = { "B", 1.55, 0.5, -0.65 }, L = { "B", -1.55, 0.5, -0.65 } },
			{ T = 0.56, Ease = "Slam", Root = { -8, 0, 0, 0, -0.2, 0 }, Waist = { -12, 0, 0 }, Neck = { 22, 0, 0 }, R = { "C", -0.6, 1.16, -0.26 }, L = { "C", 0.66, 1.16, -0.5 } },
			{ T = 0.7, Ease = "Linear", Mark = { 0, -3.2, -2.35, 180 }, Root = { -8, 0, 0, 0, -0.2, 0 }, Waist = { -11, 0, 0 }, Neck = { 18, -10, 0 }, R = { "C", -0.6, 1.2, -0.28 }, L = { "C", 0.66, 1.2, -0.5 }, RF = { "M", 0.55, 0, 0.1 }, LF = { "M", -0.55, 0, 0.1 } },
			{ T = 0.95, Ease = "InOut", Mark = { -0.3, -3.2, -2.45, 180 }, Root = { -2, 0, 0, 0, -0.3, 0 }, Waist = { -4, -6, 0 }, Neck = { -6, -34, 0 }, R = { "B", 1.45, -0.6, 0.3 }, L = { "B", -0.75, 1.0, -0.95 }, RF = { "M", 0.55, 0, 0 }, LF = { "M", -0.6, 0, 0.15 } },
		},
		Beats = { { 0.56, "Hit", 0.12, { 0.3, 1.2, 0.2 } }, { 0.95, "Burst", 0.2, { 1.2, 0.2, 0.6 } } },
	},
	Shots = {
		-- por cima do balcão, entre o caixa e o vidro: a gravata e o dedo na língua
		{ Phase = "Enter", A = { Pos = { 1.5, 2.1, 1.1 }, Look = { 0, 1.35, -2.1 }, Fov = 54 }, B = { Pos = { 1.45, 2.1, 0.8 }, Look = { 0, 1.45, -2.0 }, Fov = 52 }, Ease = "InOut" },
		-- as teclas e a cabeça que conta junto
		{ Phase = "Work", From = 0, To = 0.36, A = { Pos = { 1.45, 2.5, 1.0 }, Look = { -0.15, 1.3, -1.5 }, Fov = 56 }, B = { Pos = { 1.4, 2.4, 0.9 }, Look = { -0.15, 1.35, -1.5 }, Fov = 53 }, Ease = "InOut" },
		-- a cabeça coçada, de cima
		{ Phase = "Work", From = 0.36, To = 0.7, A = { Pos = { 1.2, 3.7, 1.7 }, Look = { 0, 1.45, -1.8 }, Fov = 52 }, B = { Pos = { 1.1, 3.4, 1.5 }, Look = { 0, 1.5, -1.8 }, Fov = 50 }, Ease = "InOut" },
		{ Phase = "Work", From = 0.7, To = 1, A = { Pos = { 1.5, 1.7, 0.7 }, Look = { -0.05, 1.45, -1.9 }, Fov = 54, Roll = 2 }, B = { Pos = { 1.45, 1.7, 0.5 }, Look = { -0.05, 1.5, -1.9 }, Fov = 52, Roll = 0 }, Ease = "InOut" },
		-- desistiu: do outro lado, na frente do balcão; ela continua até a gaveta vir
		{ Phase = "Last", A = { Pos = { -4.3, 1.9, -1.7 }, Look = { -0.2, 1.2, -1.9 }, Fov = 52 }, B = { Pos = { -3.8, 1.6, -1.9 }, Look = { -0.35, 0.95, -1.8 }, Fov = 48 }, Ease = "Linear" },
		{ Phase = "Grab", From = 0, To = 0.21, A = { Pos = { -3.8, 1.6, -1.9 }, Look = { -0.35, 0.95, -1.8 }, Fov = 48 }, B = { Pos = { -3.7, 1.75, -1.9 }, Look = { -0.3, 0.75, -1.7 }, Fov = 54 }, Ease = "InOut" },
		{ Phase = "Grab", From = 0.21, To = 0.725, A = { Pos = { -2.4, 3.2, 3.1 }, Look = { -0.8, 1.2, -1.8 }, Fov = 48 }, B = { Pos = { -2.1, 2.7, 3.1 }, Look = { -1.05, 1.3, -1.8 }, Fov = 45 }, Ease = "Linear" },
		-- do lado, rente ao chão: ele vem para a câmera, o caixa aberto lá atrás
		{ Phase = "Grab", From = 0.725, To = 1, A = { Pos = { -7.5, -1.1, -4.4 }, Look = { 2.1, 0.0, -3.5 }, Fov = 45 }, B = { Pos = { -8.1, -1.0, -4.2 }, Look = { 0.6, 0.1, -3.4 }, Fov = 53 }, Ease = "Linear" },
	},
}, true)

return Acts
