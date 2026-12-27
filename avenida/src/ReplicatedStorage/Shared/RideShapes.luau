-- RideShapes: as juntas, os pontos do corpo e as peças de reserva dos veículos da corrida, tirados do desenho.
-- Escrito pelo art/blender/Veiculos.py (build_all.py Veiculos): NÃO MEXER À MÃO.
return {
	Bicicleta = {
		Joints = {
			{ Label = "Guidao", At = { 0, 2.1, -1.5336 } },
			{ Label = "RodaF", At = { 0, 0.72, -1.92 }, Parent = "Guidao" },
			{ Label = "RodaT", At = { 0, 0.98, 1.72 } },
			{ Label = "Pedivela", At = { 0, 0.98, 0.15 } },
			{ Label = "PedalD", At = { 0.62, 0.98, -0.27 }, Parent = "Pedivela" },
			{ Label = "PedalE", At = { -0.62, 0.98, 0.57 }, Parent = "Pedivela" },
			{ Label = "FitaA", At = { 0, 3.385, -0.46 }, Parent = "Guidao" },
			{ Label = "FitaB", At = { 0, 3.385, -0.46 }, Parent = "Guidao" },
			{ Label = "FitaC", At = { 0, 3.385, -0.46 }, Parent = "Guidao" },
			{ Label = "Pombo", At = { 0, 2.1, 1.82 } },
		},
		Points = {
			PeD = { At = { 0.62, 1.045, -0.27 }, On = "PedalD" },
			MaoD = { At = { 1.17, 3.4, -0.8 }, On = "Guidao" },
			PeE = { At = { -0.62, 1.045, 0.57 }, On = "PedalE" },
			MaoE = { At = { -1.17, 3.4, -0.8 }, On = "Guidao" },
			Assento = { At = { 0, 2.16, 0.66 } },
		},
		Blocks = {
			{ Name = "RodaT_22253C", At = { 0, 0.98, 1.72 }, Size = { 0.32, 1.96, 1.96 }, Color = { 34, 37, 60 } },
			{ Name = "RodaF_22253C", At = { 0, 0.72, -1.92 }, Size = { 0.32, 1.44, 1.44 }, Color = { 34, 37, 60 } },
			{ Name = "Quadro_12B5B0", At = { 0, 1.45, -0.5 }, Size = { 0.3, 0.9, 2.6 }, Color = { 18, 181, 176 } },
			{ Name = "Quadro_12B5B0", At = { 0, 1.4, 0.9 }, Size = { 0.4, 1, 1.9 }, Color = { 18, 181, 176 } },
			{ Name = "Couro_8E4E27", At = { 0, 2.08, 0.66 }, Size = { 0.8, 0.26, 1 }, Color = { 142, 78, 39 } },
			{ Name = "Guidao_D5DEEE", At = { 0, 3.2, -1.2 }, Size = { 2.4, 0.3, 0.3 }, Color = { 213, 222, 238 } },
			{ Name = "Guidao_D5DEEE", At = { 0, 2, -1.5 }, Size = { 0.26, 2, 0.4 }, Color = { 213, 222, 238 } },
			{ Name = "Cesta_F0C27C", At = { 0, 2.25, -2.42 }, Size = { 2, 1.2, 1.5 }, Color = { 240, 194, 124 } },
			{ Name = "Pao_DF8A34", At = { 0, 2.9, -2.42 }, Size = { 1.5, 0.7, 1.2 }, Color = { 223, 138, 52 } },
			{ Name = "PedalD_22253C", At = { 0.62, 0.98, -0.27 }, Size = { 0.44, 0.14, 0.38 }, Color = { 34, 37, 60 } },
			{ Name = "PedalE_22253C", At = { -0.62, 0.98, 0.57 }, Size = { 0.44, 0.14, 0.38 }, Color = { 34, 37, 60 } },
			{ Name = "Pombo_8FA6DC", At = { 0, 2.6, 1.86 }, Size = { 0.7, 1, 0.9 }, Color = { 143, 166, 220 } },
		},
	},
	Hoverboard = {
		Joints = {
			{ Label = "Corpo", At = { 0, 0.86, 0 } },
			{ Label = "AsaE", At = { -0.74, 0.86, 0 }, Parent = "Corpo" },
			{ Label = "AsaD", At = { 0.74, 0.86, 0 }, Parent = "Corpo" },
			{ Label = "Rabo", At = { 0, 0.88, 1.95 }, Parent = "Corpo" },
			{ Label = "Ponta", At = { 0, 0.92, 2.8 }, Parent = "Rabo" },
		},
		Points = {
			PeE = { At = { -0.04, 1.155, -0.88 }, On = "Corpo" },
			PeD = { At = { -0.04, 1.155, 0.9 }, On = "Corpo" },
		},
		Blocks = {
			{ Name = "Corpo_5B3FE4", At = { 0, 0.86, -0.3 }, Size = { 1.8, 0.42, 4.2 }, Color = { 91, 63, 228 } },
			{ Name = "AsaE_5B3FE4", At = { -1.4, 0.88, -0.1 }, Size = { 1.7, 0.24, 1.9 }, Color = { 91, 63, 228 } },
			{ Name = "AsaD_5B3FE4", At = { 1.4, 0.88, -0.1 }, Size = { 1.7, 0.24, 1.9 }, Color = { 91, 63, 228 } },
			{ Name = "Rabo_5B3FE4", At = { 0, 0.9, 2.4 }, Size = { 0.24, 0.22, 1.1 }, Color = { 91, 63, 228 } },
			{ Name = "Ponta_38F0FF", At = { 0, 1.6, 3.2 }, Size = { 0.42, 0.5, 0.42 }, Color = { 56, 240, 255 } },
			{ Name = "Corpo_FFD23E", At = { 0, 1.1, -0.88 }, Size = { 1.4, 0.16, 1.1 }, Color = { 255, 210, 62 } },
			{ Name = "Corpo_FFD23E", At = { 0, 1.1, 0.9 }, Size = { 1.4, 0.16, 1.1 }, Color = { 255, 210, 62 } },
			{ Name = "Corpo_FFFFFF", At = { -0.48, 1.2, -1.95 }, Size = { 0.42, 0.42, 0.3 }, Color = { 255, 255, 255 } },
			{ Name = "Corpo_FFFFFF", At = { 0.48, 1.2, -1.95 }, Size = { 0.42, 0.42, 0.3 }, Color = { 255, 255, 255 } },
		},
	},
}
