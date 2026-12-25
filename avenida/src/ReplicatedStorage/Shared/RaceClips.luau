--[[
	RaceClips (ModuleScript em ReplicatedStorage > Shared): os movimentos da CORRIDA DO CAMBURÃO, no formato do BodyClips (as juntas e os sinais estão
	explicados lá). Puro, sem require: a prévia fora do Roblox (tools/preview/poses) e os testes também leem.
	  RaceTape   a chegada em câmera lenta: a passada larga, o peito na fita com os braços jogados para trás e, quando ela arrebenta, os braços para o alto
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
}
