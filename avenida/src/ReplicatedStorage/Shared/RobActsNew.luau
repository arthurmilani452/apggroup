--[[
	RobActsNew: as cenas do roubo do caixa das lojas de 27/12 (o formato está no Shared/RobActs, as medidas do caixa e do balcão no RobActsSmall: são
	as mesmas lojinhas). Cada loja tem o seu jeito de abrir a gaveta; o fim (as mãos no dinheiro e a saída) é o de uma lojinha de antes.
]]

local Small = require(script.Parent.RobActsSmall)

local Acts: { [string]: any } = {}

-- a cena com o fim, o saco e o dinheiro da lojinha `from`, e as câmeras dessas duas partes
local function ending(from: string, act: any): any
	local old = Small[from]
	for _, key in { "Slide", "Bag", "Mouth", "Money", "Grab", "Leave" } do
		act[key] = act[key] or old[key]
	end
	for _, shot in old.Shots do
		if shot.Phase == "Grab" or shot.Phase == "Leave" then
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
		Length = 0.86,
		Keys = {
			{ T = 0.16, Ease = "Out", Mark = { 0, -3.2, -2.35, 180 }, Root = { -12, 0, 4, 0.16, -0.45, 0 }, Waist = { -18, 8, 0 }, Neck = { 8, 10, 14 }, R = { "C", -1.05, 0.12, -1.35 }, L = { "C", 1.05, 0.12, -1.35 },
				RF = { "M", 0.7, 0, 0.25 }, LF = { "M", -0.7, 0, 0.25 } },
			{ T = 0.27, Ease = "InOut", Neck = { 16, 6, 8 } },
			{ T = 0.42, Ease = "InOut", Root = { -12, 0, -4, -0.16, -0.45, 0 }, Waist = { -18, -8, 0 }, Neck = { 8, -10, -14 } },
			{ T = 0.52, Ease = "InOut", Neck = { 16, -6, -8 } },
			{ T = 0.62, Ease = "Fast", Root = { -4, 0, 0, 0, -0.3, -0.05 }, Waist = { -6, 0, 0 }, Neck = { 14, 0, 0 } },
			{ T = 0.72, Ease = "Linear", Root = { -4, 0, 0, 0, -0.3, -0.05 }, Waist = { -6, 0, 0 }, Neck = { 14, 0, 0 }, R = { "C", -1.05, 0.12, -1.35 }, L = { "C", 1.05, 0.12, -1.35 } },
			{ T = 0.86, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
		},
		Beats = { { 0.16, "Step", 0.3 }, { 0.62, "Bang", 1 } },
	},
	Work = { -- cavuca: uma pata, a outra, depressa
		Length = 0.44,
		Keys = {
			{ T = 0.11, Ease = "InOut", Root = { -12, 0, 4, 0.08, -0.5, 0 }, Waist = { -16, 6, 0 }, Neck = { 20, 0, -6 }, R = DIG_DOWN, L = DOG_UP },
			{ T = 0.22, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
			{ T = 0.33, Ease = "InOut", Root = { -12, 0, 4, 0.08, -0.5, 0 }, Waist = { -16, 6, 0 }, Neck = { 20, 0, -6 }, R = DIG_DOWN, L = DOG_UP },
			{ T = 0.44, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
		},
		Beats = { { 0.11, "Hit", 0.1, { -0.42, 0.3, -0.9 } }, { 0.22, "Hit", 0.1, { 0.42, 0.3, -0.9 } }, { 0.33, "Hit", 0.1, { -0.42, 0.3, -0.9 } } },
	},
	WorkB = { -- para, e se sacode inteiro
		Length = 0.62,
		Keys = {
			{ T = 0.12, Ease = "InOut", Root = { -4, 0, 0, 0, -0.35, -0.1 }, Waist = { -6, 0, 0 }, Neck = { 8, 0, 0 }, R = { "B", 1.25, 0.1, -0.7 }, L = { "B", -1.25, 0.1, -0.7 } },
			{ T = 0.2, Ease = "InOut", Root = { -4, 16, 5, 0.06, -0.35, -0.1 }, Waist = { -6, 18, 0 }, Neck = { 8, -30, 12 }, R = { "B", 1.5, 0.45, -0.5 }, L = { "B", -1.3, -0.25, -0.55 } },
			{ T = 0.28, Ease = "InOut", Root = { -4, -16, -5, -0.06, -0.35, -0.1 }, Waist = { -6, -18, 0 }, Neck = { 8, 30, -12 }, R = { "B", 1.3, -0.25, -0.55 }, L = { "B", -1.5, 0.45, -0.5 } },
			{ T = 0.36, Ease = "InOut", Root = { -4, 16, 5, 0.06, -0.35, -0.1 }, Waist = { -6, 18, 0 }, Neck = { 8, -30, 12 }, R = { "B", 1.5, 0.45, -0.5 }, L = { "B", -1.3, -0.25, -0.55 } },
			{ T = 0.44, Ease = "InOut", Root = { -4, -12, -4, -0.05, -0.35, -0.1 }, Waist = { -6, -14, 0 }, Neck = { 8, 24, -10 }, R = { "B", 1.3, -0.2, -0.55 }, L = { "B", -1.45, 0.35, -0.5 } },
			{ T = 0.62, Ease = "InOut", Root = { -12, 0, -4, -0.08, -0.5, 0 }, Waist = { -16, -6, 0 }, Neck = { 20, 0, 6 }, R = DIG_UP, L = DOG_DOWN },
		},
		Beats = { { 0.18, "Sweat", 0.9 }, { 0.3, "Sweat", 1 }, { 0.42, "Sweat", 0.7 } },
	},
	Last = { -- agarra a gaveta e puxa, sacudindo a cabeça como quem disputa um chinelo
		Length = 0.84,
		Keys = {
			{ T = 0.16, Ease = "Out", Mark = { 0, -3.2, -2.2, 180 }, Root = { -10, 0, 0, 0, -0.5, 0.05 }, Waist = { -14, 0, 0 }, Neck = { 16, 0, 0 }, R = { "C", -0.55, 0.36, -0.98 }, L = { "C", 0.55, 0.36, -0.98 } },
			{ T = 0.32, Ease = "InOut", Root = { 2, 0, 6, 0.05, -0.62, 0.1 }, Waist = { 0, 0, 5 }, Neck = { 6, 16, 14 }, RF = { "M", 0.75, 0, 0.45 }, LF = { "M", -0.75, 0, -0.1 } },
			{ T = 0.44, Ease = "InOut", Root = { 0, 0, -6, -0.05, -0.6, 0.06 }, Waist = { -2, 0, -5 }, Neck = { 6, -16, -14 } },
			{ T = 0.56, Ease = "InOut", Root = { 3, 0, 6, 0.05, -0.64, 0.12 }, Waist = { 1, 0, 5 }, Neck = { 6, 16, 14 } },
			{ T = 0.7, Ease = "InOut", Root = { -2, 0, 0, 0, -0.6, 0.02 }, Waist = { -6, 0, 0 }, Neck = { 12, 0, 0 }, R = { "C", -0.55, 0.36, -0.98 }, L = { "C", 0.55, 0.36, -0.98 } },
			{ T = 0.84, Ease = "Slam", Root = { 14, 0, 0, 0, -0.3, 0.3 }, Waist = { 12, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 1.1, 0.7, -1.1 }, L = { "B", -1.1, 0.7, -1.1 } },
		},
		Beats = { { 0.32, "Hit", 0.16, { 0, 0.3, -0.9 } }, { 0.36, "Sweat", 0.8 }, { 0.56, "Hit", 0.2, { 0, 0.3, -0.9 } }, { 0.6, "Sweat", 0.9 }, { 0.84, "Burst", 0.3, { 0, 0.2, -0.6 } } },
	},
	Shots = {
		-- por cima do balcão, do lado do caixa: o nariz dele passeando
		{ Phase = "Enter", A = { Pos = { 2.7, 1.9, 2.3 }, Look = { 0, 0.95, -1.7 }, Fov = 54, Roll = 3 }, B = { Pos = { 2.3, 1.8, 1.9 }, Look = { 0, 1.05, -1.7 }, Fov = 52, Roll = 0 }, Ease = "InOut" },
		-- cavucando: do outro lado, e depois de baixo
		{ Phase = "Work", From = 0, To = 0.5, A = { Pos = { -3.3, 2.0, 1.9 }, Look = { 0, 0.85, -1.5 }, Fov = 52, Roll = -3 }, B = { Pos = { -2.9, 1.8, 1.7 }, Look = { 0, 0.85, -1.5 }, Fov = 50, Roll = 2 }, Ease = "InOut" },
		{ Phase = "Work", From = 0.5, To = 1, A = { Pos = { 4.6, 0.9, 0.3 }, Look = { 0, 0.95, -1.7 }, Fov = 50, Roll = 3 }, B = { Pos = { 4.2, 0.9, 0.5 }, Look = { 0, 0.95, -1.7 }, Fov = 48, Roll = -2 }, Ease = "InOut" },
		{ Phase = "Last", A = { Pos = { -4.6, 0.6, 0.2 }, Look = { 0, 0.9, -1.7 }, Fov = 52, Roll = 3 }, B = { Pos = { -4.2, 0.8, 0.6 }, Look = { 0, 1.0, -1.7 }, Fov = 54, Roll = 7 }, Ease = "InOut" },
	},
})

return Acts
