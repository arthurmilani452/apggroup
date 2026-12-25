--[[
	RaceClips (ModuleScript em ReplicatedStorage > Shared): os movimentos da CORRIDA DO CAMBURÃO, no formato do BodyClips (as juntas e os sinais estão
	explicados lá). Puro, sem require: a prévia fora do Roblox (tools/preview/poses) e os testes também leem.
	  RaceTape   a chegada em câmera lenta: a passada larga, o peito na fita com os braços jogados para trás e, quando ela arrebenta, os braços para o alto
	  RaceLeap   a largada: o pulo para fora da perua, com os braços abertos, até amassar no chão
	  RaceStretch, RaceJog e RaceSquat   o aquecimento na fila: os braços lá no alto, de um lado para o outro; a corrida parada, com o joelho no peito; o
	             agachamento com os braços na frente
	  RaceReady  em posição: um pé na frente, o corpo baixo e o braço pronto, balançando de ansiedade
]]

local ACTION = 3

return {
	-- os segundos são os da cena (Config.FX.Race.Finish): a fita arrebenta no 0,5
	RaceTape = {
		Length = 1.4,
		Priority = ACTION,
		In = 0,
		Out = 0,
		Keys = {
			{ T = 0, Pose = {
				Root = { -10, 0, 0, 0, -0.12, 0 }, Waist = { 2, 14, 0 }, Neck = { 8, -12, 0 },
				LeftHip = { 62, 0, 0 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 8, 0, 0 }, RightHip = { -26, 0, 0 }, RightKnee = { -42, 0, 0 }, RightAnkle = { -20, 0, 0 },
				RightShoulder = { 52, 0, 10 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { -54, 0, -14 }, LeftElbow = { 78, 0, 0 },
			} },
			{ T = 0.24, Ease = "InOut", Pose = {
				Root = { -8, 0, 0, 0, 0.16, 0 }, Waist = { 8, 4, 0 }, Neck = { 8, -4, 0 },
				LeftHip = { 14, 0, 0 }, LeftKnee = { -26, 0, 0 }, LeftAnkle = { 0, 0, 0 }, RightHip = { 24, 0, 0 }, RightKnee = { -92, 0, 0 }, RightAnkle = { -10, 0, 0 },
				RightShoulder = { 6, 0, 26 }, RightElbow = { 70, 0, 0 }, LeftShoulder = { -34, 0, -30 }, LeftElbow = { 60, 0, 0 },
			} },
			{ T = 0.5, Ease = "Out", Pose = { -- o peito lá na frente
				Root = { -13, 0, 0, 0, 0.02, 0 }, Waist = { 17, 0, 0 }, Neck = { 14, 0, 0 },
				LeftHip = { -30, 0, 0 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { -22, 0, 0 }, RightHip = { 58, 0, 0 }, RightKnee = { -52, 0, 0 }, RightAnkle = { 8, 0, 0 },
				RightShoulder = { -48, 0, 42 }, RightElbow = { 26, 0, 0 }, LeftShoulder = { -48, 0, -42 }, LeftElbow = { 26, 0, 0 },
			} },
			{ T = 0.78, Ease = "Out", Pose = { -- arrebentou: os braços sobem com o corpo
				Root = { 4, 0, 0, 0, 0.85, 0 }, Waist = { 10, 0, 0 }, Neck = { 12, 0, 0 },
				LeftHip = { -26, 0, 0 }, LeftKnee = { -62, 0, 0 }, LeftAnkle = { -26, 0, 0 }, RightHip = { 62, 0, 0 }, RightKnee = { -78, 0, 0 }, RightAnkle = { -6, 0, 0 },
				RightShoulder = { 166, 0, 30 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 166, 0, -30 }, LeftElbow = { 8, 0, 0 },
			} },
			{ T = 1.12, Ease = "In", Pose = {
				Root = { 2, 0, 0, 0, -0.08, 0 }, Waist = { 4, 0, 0 }, Neck = { 6, 0, 0 },
				LeftHip = { 40, 0, 0 }, LeftKnee = { -56, 0, 0 }, LeftAnkle = { 8, 0, 0 }, RightHip = { -6, 0, 0 }, RightKnee = { -28, 0, 0 }, RightAnkle = { -6, 0, 0 },
				RightShoulder = { 158, 0, 36 }, RightElbow = { 44, 0, 0 }, LeftShoulder = { 158, 0, -36 }, LeftElbow = { 44, 0, 0 },
			} },
			{ T = 1.4, Ease = "Out", Pose = {
				Root = { 4, 0, 0, 0, 0.3, 0 }, Waist = { 8, 0, 0 }, Neck = { 10, 0, 0 },
				LeftHip = { -12, 0, 0 }, LeftKnee = { -30, 0, 0 }, LeftAnkle = { -16, 0, 0 }, RightHip = { 46, 0, 0 }, RightKnee = { -70, 0, 0 }, RightAnkle = { 0, 0, 0 },
				RightShoulder = { 170, 0, 24 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 170, 0, -24 }, LeftElbow = { 6, 0, 0 },
			} },
		},
	},

	-- os segundos são os do voo (Config.FX.Race.Start.Hop.Time)
	RaceLeap = {
		Length = 0.42,
		Priority = ACTION,
		In = 0,
		Out = 0,
		Keys = {
			{ T = 0, Pose = { -- agachado na porta
				Root = { -10, 0, 0, 0, -0.5, 0 }, Waist = { 16, 0, 0 }, Neck = { -10, 0, 0 },
				LeftHip = { 78, 0, 0 }, LeftKnee = { -96, 0, 0 }, LeftAnkle = { 10, 0, 0 }, RightHip = { 60, 0, 0 }, RightKnee = { -90, 0, 0 }, RightAnkle = { 14, 0, 0 },
				RightShoulder = { -30, 0, 24 }, RightElbow = { 50, 0, 0 }, LeftShoulder = { -30, 0, -24 }, LeftElbow = { 50, 0, 0 },
			} },
			{ T = 0.2, Ease = "Out", Pose = { -- estrelado, no alto
				Root = { 6, 0, 0, 0, 0.1, 0 }, Waist = { -6, 0, 0 }, Neck = { 6, 0, 0 },
				LeftHip = { 52, 0, -16 }, LeftKnee = { -70, 0, 0 }, LeftAnkle = { -14, 0, 0 }, RightHip = { -14, 0, 20 }, RightKnee = { -58, 0, 0 }, RightAnkle = { -20, 0, 0 },
				RightShoulder = { 150, 0, 44 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 150, 0, -44 }, LeftElbow = { 14, 0, 0 },
			} },
			{ T = 0.42, Ease = "In", Pose = { -- amassou no chão
				Root = { -8, 0, 0, 0, -0.62, 0 }, Waist = { 22, 0, 0 }, Neck = { -12, 0, 0 },
				LeftHip = { 70, 0, -8 }, LeftKnee = { -94, 0, 0 }, LeftAnkle = { 26, 0, 0 }, RightHip = { 70, 0, 8 }, RightKnee = { -94, 0, 0 }, RightAnkle = { 26, 0, 0 },
				RightShoulder = { 40, 0, 62 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 40, 0, -62 }, LeftElbow = { 30, 0, 0 },
			} },
		},
	},

	RaceStretch = {
		Length = 1.1,
		Looped = true,
		Priority = ACTION,
		In = 0.15,
		Out = 0.15,
		Keys = {
			{ T = 0, Pose = {
				Root = { 0, 0, 7 }, Waist = { 0, 0, 20 }, Neck = { 0, 0, 10 }, LeftHip = { 0, 0, -12 }, RightHip = { 0, 0, 6 },
				RightShoulder = { 172, 0, 6 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { 172, 0, -6 }, LeftElbow = { 18, 0, 0 },
			} },
			{ T = 0.55, Ease = "InOut", Pose = {
				Root = { 0, 0, -7 }, Waist = { 0, 0, -20 }, Neck = { 0, 0, -10 }, LeftHip = { 0, 0, -6 }, RightHip = { 0, 0, 12 },
				RightShoulder = { 172, 0, 6 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { 172, 0, -6 }, LeftElbow = { 18, 0, 0 },
			} },
			{ T = 1.1, Ease = "InOut", Pose = {
				Root = { 0, 0, 7 }, Waist = { 0, 0, 20 }, Neck = { 0, 0, 10 }, LeftHip = { 0, 0, -12 }, RightHip = { 0, 0, 6 },
				RightShoulder = { 172, 0, 6 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { 172, 0, -6 }, LeftElbow = { 18, 0, 0 },
			} },
		},
	},

	RaceJog = {
		Length = 0.5,
		Looped = true,
		Priority = ACTION,
		In = 0.12,
		Out = 0.12,
		Keys = {
			{ T = 0, Pose = {
				Root = { -4, 0, 0, 0, 0.16, 0 }, Waist = { 6, 10, 0 }, Neck = { 0, -8, 0 },
				LeftHip = { 88, 0, 0 }, LeftKnee = { -96, 0, 0 }, LeftAnkle = { 6, 0, 0 }, RightHip = { -4, 0, 0 }, RightKnee = { -6, 0, 0 }, RightAnkle = { -16, 0, 0 },
				RightShoulder = { 46, 0, 8 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { -34, 0, -8 }, LeftElbow = { 84, 0, 0 },
			} },
			{ T = 0.25, Ease = "InOut", Pose = {
				Root = { -4, 0, 0, 0, 0.16, 0 }, Waist = { 6, -10, 0 }, Neck = { 0, 8, 0 },
				LeftHip = { -4, 0, 0 }, LeftKnee = { -6, 0, 0 }, LeftAnkle = { -16, 0, 0 }, RightHip = { 88, 0, 0 }, RightKnee = { -96, 0, 0 }, RightAnkle = { 6, 0, 0 },
				RightShoulder = { -34, 0, 8 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { 46, 0, -8 }, LeftElbow = { 92, 0, 0 },
			} },
			{ T = 0.5, Ease = "InOut", Pose = {
				Root = { -4, 0, 0, 0, 0.16, 0 }, Waist = { 6, 10, 0 }, Neck = { 0, -8, 0 },
				LeftHip = { 88, 0, 0 }, LeftKnee = { -96, 0, 0 }, LeftAnkle = { 6, 0, 0 }, RightHip = { -4, 0, 0 }, RightKnee = { -6, 0, 0 }, RightAnkle = { -16, 0, 0 },
				RightShoulder = { 46, 0, 8 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { -34, 0, -8 }, LeftElbow = { 84, 0, 0 },
			} },
		},
	},

	RaceSquat = {
		Length = 0.8,
		Looped = true,
		Priority = ACTION,
		In = 0.15,
		Out = 0.15,
		Keys = {
			{ T = 0, Pose = {
				Root = { 0, 0, 0 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, LeftHip = { 0, 0, -10 }, RightHip = { 0, 0, 10 }, LeftKnee = { 0, 0, 0 }, RightKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
				RightShoulder = { 82, 0, 4 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 82, 0, -4 }, LeftElbow = { 6, 0, 0 },
			} },
			{ T = 0.4, Ease = "InOut", Pose = {
				Root = { 0, 0, 0, 0, -0.84, 0.35 }, Waist = { 18, 0, 0 }, Neck = { -10, 0, 0 }, LeftHip = { 86, 0, -12 }, RightHip = { 86, 0, 12 }, LeftKnee = { -110, 0, 0 }, RightKnee = { -110, 0, 0 }, LeftAnkle = { 24, 0, 0 }, RightAnkle = { 24, 0, 0 },
				RightShoulder = { 104, 0, 4 }, RightElbow = { 2, 0, 0 }, LeftShoulder = { 104, 0, -4 }, LeftElbow = { 2, 0, 0 },
			} },
			{ T = 0.8, Ease = "InOut", Pose = {
				Root = { 0, 0, 0 }, Waist = { 2, 0, 0 }, Neck = { 0, 0, 0 }, LeftHip = { 0, 0, -10 }, RightHip = { 0, 0, 10 }, LeftKnee = { 0, 0, 0 }, RightKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
				RightShoulder = { 82, 0, 4 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 82, 0, -4 }, LeftElbow = { 6, 0, 0 },
			} },
		},
	},

	RaceReady = {
		Length = 0.9,
		Looped = true,
		Priority = ACTION,
		In = 0.15,
		Out = 0.15,
		Keys = {
			{ T = 0, Pose = {
				Root = { -14, 0, 0, 0, -0.3, 0 }, Waist = { 20, 0, 0 }, Neck = { -18, 0, 0 },
				LeftHip = { 62, 0, 0 }, LeftKnee = { -58, 0, 0 }, LeftAnkle = { 10, 0, 0 }, RightHip = { -6, 0, 0 }, RightKnee = { -38, 0, 0 }, RightAnkle = { -18, 0, 0 },
				RightShoulder = { 58, 0, 10 }, RightElbow = { 88, 0, 0 }, LeftShoulder = { -46, 0, -10 }, LeftElbow = { 74, 0, 0 },
			} },
			{ T = 0.45, Ease = "InOut", Pose = {
				Root = { -17, 0, 0, 0, -0.4, 0 }, Waist = { 24, 0, 0 }, Neck = { -18, 0, 0 },
				LeftHip = { 70, 0, 0 }, LeftKnee = { -68, 0, 0 }, LeftAnkle = { 14, 0, 0 }, RightHip = { -2, 0, 0 }, RightKnee = { -48, 0, 0 }, RightAnkle = { -14, 0, 0 },
				RightShoulder = { 62, 0, 10 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { -50, 0, -10 }, LeftElbow = { 78, 0, 0 },
			} },
			{ T = 0.9, Ease = "InOut", Pose = {
				Root = { -14, 0, 0, 0, -0.3, 0 }, Waist = { 20, 0, 0 }, Neck = { -18, 0, 0 },
				LeftHip = { 62, 0, 0 }, LeftKnee = { -58, 0, 0 }, LeftAnkle = { 10, 0, 0 }, RightHip = { -6, 0, 0 }, RightKnee = { -38, 0, 0 }, RightAnkle = { -18, 0, 0 },
				RightShoulder = { 58, 0, 10 }, RightElbow = { 88, 0, 0 }, LeftShoulder = { -46, 0, -10 }, LeftElbow = { 74, 0, 0 },
			} },
		},
	},
}
