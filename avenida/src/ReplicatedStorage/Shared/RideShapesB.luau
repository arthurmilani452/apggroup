-- RideShapesB: as juntas, os pontos do corpo e as peças de reserva dos veículos da corrida, tirados do desenho.
-- Escrito pelo art/blender/VeiculosB.py (build_all.py VeiculosB): NÃO MEXER À MÃO.
return {
	Rolima = {
		Joints = {
			{ Label = "Eixo", At = { 0, 0.4, -1.8 } },
			{ Label = "RodaF", At = { 0, 0.4, -1.8 }, Parent = "Eixo" },
			{ Label = "RodaT", At = { 0, 0.52, 1.2 } },
			{ Label = "CordaD", At = { 1.2, 0.56, -1.8 }, Parent = "Eixo" },
			{ Label = "CordaE", At = { -1.2, 0.56, -1.8 }, Parent = "Eixo" },
			{ Label = "Freio", At = { 1.13, 0.72, 0.28 } },
			{ Label = "Haste", At = { -0.74, 0.7, 1.36 } },
			{ Label = "Bandeira", At = { -0.74, 4, 1.71 }, Parent = "Haste" },
			{ Label = "BandeiraP", At = { -0.74, 4, 2.42 }, Parent = "Bandeira" },
			{ Label = "CataVento", At = { -0.74, 4.95, 1.64 }, Parent = "Haste" },
			{ Label = "Porco", At = { 0, 0.78, -2.42 } },
		},
		Points = {
			PeD = { At = { 0.62, 1.24, -1.64 }, On = "Eixo" },
			MaoD = { At = { 1.4, 2.08, -0.02 }, On = "CordaD" },
			PeE = { At = { -0.62, 1.24, -1.64 }, On = "Eixo" },
			MaoE = { At = { -1.4, 2.08, -0.02 }, On = "CordaE" },
			Alavanca = { At = { 1.25, 1.68, -0.16 }, On = "Freio" },
			Assento = { At = { 0, 1.16, 0.1 } },
		},
		Blocks = {
			{ Name = "RodaT_C3CEE2", At = { 0, 0.52, 1.2 }, Size = { 3.1, 1.04, 1.04 }, Color = { 195, 206, 226 } },
			{ Name = "RodaF_C3CEE2", At = { 0, 0.4, -1.8 }, Size = { 3.1, 0.8, 0.8 }, Color = { 195, 206, 226 } },
			{ Name = "Corpo_EE3D3D", At = { 0, 0.7, -0.6 }, Size = { 0.6, 0.3, 4.4 }, Color = { 238, 61, 61 } },
			{ Name = "Corpo_EDB061", At = { 0, 0.7, 0.6 }, Size = { 2, 0.3, 2.1 }, Color = { 237, 176, 97 } },
			{ Name = "Corpo_FF4F8B", At = { 0, 1, 0.14 }, Size = { 2, 0.5, 1.2 }, Color = { 255, 79, 139 } },
			{ Name = "Corpo_EE3D3D", At = { 0, 1.42, 1.18 }, Size = { 1.7, 1.4, 0.7 }, Color = { 238, 61, 61 } },
			{ Name = "Eixo_EDB061", At = { 0, 0.6, -1.8 }, Size = { 2.6, 0.8, 0.4 }, Color = { 237, 176, 97 } },
			{ Name = "Porco_FF9DB0", At = { 0, 1.06, -2.42 }, Size = { 0.6, 0.6, 0.8 }, Color = { 255, 157, 176 } },
			{ Name = "CordaD_FFD23E", At = { 1.28, 1.2, -1.1 }, Size = { 0.14, 0.14, 1.9 }, Color = { 255, 210, 62 } },
			{ Name = "CordaE_FFD23E", At = { -1.28, 1.2, -1.1 }, Size = { 0.14, 0.14, 1.9 }, Color = { 255, 210, 62 } },
			{ Name = "Haste_FFF1D6", At = { -0.74, 2.8, 1.55 }, Size = { 0.12, 4.2, 0.12 }, Color = { 255, 241, 214 } },
			{ Name = "Bandeira_FFD23E", At = { -0.74, 4, 2.3 }, Size = { 0.1, 0.7, 1.3 }, Color = { 255, 210, 62 } },
		},
	},
}
