--[[
	GiftClips (ModuleScript em ReplicatedStorage > Shared): o corpo da pessoa na ENTREGA DO PRESENTE (GiftScene), no formato do BodyClips (as juntas e os
	sinais estão explicados lá). Puro, sem require: a prévia fora do Roblox (tools/preview/poses) e os testes também leem.
	  GiftSee    o pombo vem chegando: ela olha para cima, encolhe quando ele quase deixa cair, e acompanha o pacote até o chão
	  GiftStart  o pacote bate no chão e ela dá um pulinho de susto
	  GiftBack   a tampa estoura: um passo para trás, os braços do lado do corpo, e a cabeça sobe atrás do pombo
	(a festa de receber é o CheerPunch, que já existe)
]]

local ACTION = 3

return {
	-- só o tronco, a cabeça e os braços: as pernas são as de quem está parado
	GiftSee = {
		Length = 1.5,
		Priority = ACTION,
		In = 0.25,
		Out = 0.12,
		Keys = {
			{ T = 0, Pose = {
				Waist = { 0, 0, 0 }, Neck = { 8, 0, 0 }, RightShoulder = { 2, 0, 6 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 2, 0, -6 }, LeftElbow = { 12, 0, 0 },
			} },
			{ T = 0.38, Ease = "InOut", Pose = {
				Waist = { 5, 0, 0 }, Neck = { 22, 0, 0 }, RightShoulder = { -4, 0, 8 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { -4, 0, -8 }, LeftElbow = { 14, 0, 0 },
			} },
			{ T = 0.66, Ease = "Out", Pose = { -- vai cair! os cotovelos abrem para os lados
				Waist = { 9, 0, 0 }, Neck = { 16, 0, 0 }, RightShoulder = { -8, 0, 30 }, RightElbow = { 58, 0, 0 }, LeftShoulder = { -8, 0, -30 }, LeftElbow = { 58, 0, 0 },
			} },
			{ T = 1.02, Ease = "InOut", Pose = {
				Waist = { 3, 0, 0 }, Neck = { 14, 0, 0 }, RightShoulder = { -2, 0, 14 }, RightElbow = { 26, 0, 0 }, LeftShoulder = { -2, 0, -14 }, LeftElbow = { 26, 0, 0 },
			} },
			{ T = 1.5, Ease = "InOut", Pose = { -- segue o pacote para baixo
				Waist = { -3, 0, 0 }, Neck = { -8, 0, 0 }, RightShoulder = { 2, 0, 10 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { 2, 0, -10 }, LeftElbow = { 18, 0, 0 },
			} },
		},
	},

	GiftStart = {
		Length = 0.55,
		Priority = ACTION,
		In = 0.04,
		Out = 0.16,
		Keys = {
			{ T = 0, Pose = {
				Root = { -2, 0, 0, 0, -0.12, 0 }, Waist = { -4, 0, 0 }, Neck = { -4, 0, 0 },
				RightShoulder = { 8, 0, 10 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 8, 0, -10 }, LeftElbow = { 20, 0, 0 },
				RightHip = { 14, 0, 2 }, RightKnee = { -26, 0, 0 }, RightAnkle = { 12, 0, 0 }, LeftHip = { 14, 0, -2 }, LeftKnee = { -26, 0, 0 }, LeftAnkle = { 12, 0, 0 },
			} },
			{ T = 0.11, Ease = "Out", Pose = { -- no ar, encolhida, os cotovelos abertos
				Root = { 5, 0, 0, 0, 0.55, 0.1 }, Waist = { 8, 0, 0 }, Neck = { -14, 0, 0 },
				RightShoulder = { 16, 0, 46 }, RightElbow = { 74, 0, 0 }, LeftShoulder = { 16, 0, -46 }, LeftElbow = { 74, 0, 0 },
				RightHip = { 30, 0, 6 }, RightKnee = { -62, 0, 0 }, RightAnkle = { -16, 0, 0 }, LeftHip = { 20, 0, -6 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { -20, 0, 0 },
			} },
			{ T = 0.28, Ease = "In", Pose = { -- cai de joelho dobrado
				Root = { 2, 0, 0, 0, -0.3, 0.12 }, Waist = { -8, 0, 0 }, Neck = { 4, 0, 0 },
				RightShoulder = { 4, 0, 32 }, RightElbow = { 46, 0, 0 }, LeftShoulder = { 4, 0, -32 }, LeftElbow = { 46, 0, 0 },
				RightHip = { 34, 0, 8 }, RightKnee = { -60, 0, 0 }, RightAnkle = { 24, 0, -8 }, LeftHip = { 34, 0, -8 }, LeftKnee = { -60, 0, 0 }, LeftAnkle = { 24, 0, 8 },
			} },
			{ T = 0.55, Ease = "InOut", Pose = {
				Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
				RightShoulder = { 2, 0, 6 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 2, 0, -6 }, LeftElbow = { 12, 0, 0 },
				RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
			} },
		},
	},

	GiftBack = {
		Length = 1.35,
		Priority = ACTION,
		In = 0.04,
		Out = 0.25,
		Keys = {
			{ T = 0, Pose = {
				Root = { 2, 0, 0, 0, -0.06, 0.08 }, Waist = { 4, 0, 0 }, Neck = { -6, 0, 0 },
				RightShoulder = { -4, 0, 12 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { -4, 0, -12 }, LeftElbow = { 18, 0, 0 },
				RightHip = { -8, 0, 2 }, RightKnee = { -10, 0, 0 }, RightAnkle = { 6, 0, 0 }, LeftHip = { 10, 0, -2 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { 4, 0, 0 },
			} },
			{ T = 0.13, Ease = "Out", Pose = { -- o tranco: o tronco vai para trás e um pé segura
				Root = { 10, 0, 0, 0, -0.3, 0.42 }, Waist = { 15, 0, 0 }, Neck = { -16, 0, 0 },
				RightShoulder = { -34, 0, 26 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { -30, 0, -28 }, LeftElbow = { 38, 0, 0 },
				RightHip = { -36, 0, 3 }, RightKnee = { -30, 0, 0 }, RightAnkle = { 26, 0, 0 }, LeftHip = { 34, 0, -3 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { -8, 0, 0 },
			} },
			{ T = 0.42, Ease = "InOut", Pose = { -- olha para cima
				Root = { 8, 0, 0, 0, -0.24, 0.38 }, Waist = { 12, 0, 0 }, Neck = { 24, 0, 0 },
				RightShoulder = { -24, 0, 20 }, RightElbow = { 28, 0, 0 }, LeftShoulder = { -22, 0, -20 }, LeftElbow = { 30, 0, 0 },
				RightHip = { -32, 0, 3 }, RightKnee = { -26, 0, 0 }, RightAnkle = { 24, 0, 0 }, LeftHip = { 30, 0, -3 }, LeftKnee = { -32, 0, 0 }, LeftAnkle = { -6, 0, 0 },
			} },
			{ T = 0.85, Ease = "InOut", Pose = {
				Root = { 4, 0, 0, 0, -0.14, 0.2 }, Waist = { 8, 0, 0 }, Neck = { 20, 0, 0 },
				RightShoulder = { -10, 0, 12 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { -10, 0, -12 }, LeftElbow = { 20, 0, 0 },
				RightHip = { -20, 0, 2 }, RightKnee = { -18, 0, 0 }, RightAnkle = { 16, 0, 0 }, LeftHip = { 20, 0, -2 }, LeftKnee = { -26, 0, 0 }, LeftAnkle = { 2, 0, 0 },
			} },
			{ T = 1.35, Ease = "InOut", Pose = {
				Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 6, 0, 0 },
				RightShoulder = { 2, 0, 6 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 2, 0, -6 }, LeftElbow = { 12, 0, 0 },
				RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
			} },
		},
	},
}
