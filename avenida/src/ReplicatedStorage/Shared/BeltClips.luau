--[[
	BeltClips (ModuleScript em ReplicatedStorage > Shared)
	O corpo de quem joga os mini-jogos da esteira: { [nome] = clipe }, no formato do BodyClips (quem toca é o BodyAnim; o TreadmillGames põe estes
	lá dentro na entrada). Puro, sem require: a prévia fora do Roblox (tools/preview/poses) e os testes também leem.
	  BeltHop    pula encolhido, de braços para cima: só o desenho sobe, o personagem continua na lona (a barra não para de encher)
	  BeltTrip   tropeça: o corpo vai para a frente, os braços giram feito cata-vento, e volta a correr
	  BeltLeft, BeltRight   troca de faixa: o corpo tomba para o lado e volta
	  BeltGrab   um braço pega a coisa no ar (só o braço e o tronco: as pernas continuam correndo)
	A comemoração é o Escaped do BodyClips (dois socos no ar).
]]

local ACTION, FALL = 3, 5

type Pose = { [string]: { number } }

local Belt: { [string]: any } = {}

Belt.BeltHop = {
	Length = 0.66,
	Priority = FALL,
	In = 0.03,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, -0.25, 0 }, Waist = { -14, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { -30, 0, 10 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { -30, 0, -10 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 40, 0, 2 }, RightKnee = { -62, 0, 0 }, RightAnkle = { 24, 0, 0 },
			LeftHip = { 40, 0, -2 }, LeftKnee = { -62, 0, 0 }, LeftAnkle = { 24, 0, 0 },
		} },
		{ T = 0.27, Ease = "Out", Pose = {
			Root = { 4, 0, 0, 0, 2.6, 0 }, Waist = { -10, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 158, 0, 34 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { 158, 0, -34 }, LeftElbow = { 18, 0, 0 },
			RightHip = { 92, 0, 10 }, RightKnee = { -112, 0, 0 }, RightAnkle = { -14, 0, 0 },
			LeftHip = { 78, 0, -10 }, LeftKnee = { -104, 0, 0 }, LeftAnkle = { -14, 0, 0 },
		} },
		{ T = 0.42, Ease = "InOut", Pose = {
			Root = { 2, 0, 0, 0, 1.7, 0 }, Neck = { 6, 0, 0 },
			RightShoulder = { 140, 0, 50 }, LeftShoulder = { 140, 0, -50 },
			RightHip = { 70, 0, 8 }, RightKnee = { -88, 0, 0 }, LeftHip = { 54, 0, -8 }, LeftKnee = { -80, 0, 0 },
		} },
		{ T = 0.55, Ease = "In", Pose = {
			Root = { -8, 0, 0, 0, -0.3, 0 }, Waist = { -16, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 40, 0, 34 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 40, 0, -34 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 46, 0, 4 }, RightKnee = { -70, 0, 0 }, RightAnkle = { 28, 0, 0 },
			LeftHip = { 46, 0, -4 }, LeftKnee = { -70, 0, 0 }, LeftAnkle = { 28, 0, 0 },
		} },
		{ T = 0.66, Ease = "Out", Pose = {
			Root = { -4, 0, 0, 0, 0, 0 }, Waist = { -6, 0, 0 }, Neck = { 4, 0, 0 },
			RightShoulder = { 10, 0, 8 }, LeftShoulder = { 10, 0, -8 },
			RightHip = { 20, 0, 0 }, RightKnee = { -30, 0, 0 }, RightAnkle = { 8, 0, 0 },
			LeftHip = { 6, 0, 0 }, LeftKnee = { -24, 0, 0 }, LeftAnkle = { 8, 0, 0 },
		} },
	},
}

Belt.BeltTrip = {
	Length = 0.95,
	Priority = FALL,
	In = 0.04,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Root = { -6, 0, 0, 0, 0, 0 }, Waist = { -8, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { 60, 0, 20 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { -60, 0, -20 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 20, 0, 0 }, RightKnee = { -30, 0, 0 }, LeftHip = { -10, 0, 0 }, LeftKnee = { -20, 0, 0 },
		} },
		{ T = 0.18, Ease = "Out", Pose = {
			Root = { -34, 0, 10, 0, -0.1, -0.5 }, Waist = { -16, 0, 8 }, Neck = { 34, 0, 0 },
			RightShoulder = { 210, 0, 30 }, LeftShoulder = { 90, 0, -30 },
			RightHip = { 74, 0, 6 }, RightKnee = { -58, 0, 0 }, LeftHip = { -34, 0, -6 }, LeftKnee = { -62, 0, 0 },
		} },
		{ T = 0.38, Ease = "Linear", Pose = {
			Root = { -28, 0, -12, 0, -0.25, -0.4 }, Waist = { -12, 0, -10 }, Neck = { 28, 0, 0 },
			RightShoulder = { 390, 0, 30 }, LeftShoulder = { 270, 0, -30 },
			RightHip = { -22, 0, 4 }, RightKnee = { -66, 0, 0 }, LeftHip = { 70, 0, -4 }, LeftKnee = { -70, 0, 0 },
		} },
		{ T = 0.58, Ease = "Linear", Pose = {
			Root = { 14, 0, 8, 0, -0.15, 0.2 }, Waist = { 10, 0, 6 }, Neck = { -8, 0, 0 },
			RightShoulder = { 560, 0, 34 }, LeftShoulder = { 440, 0, -34 },
			RightHip = { 58, 0, 6 }, RightKnee = { -48, 0, 0 }, LeftHip = { 10, 0, -6 }, LeftKnee = { -40, 0, 0 },
		} },
		{ T = 0.95, Ease = "Out", Pose = {
			Root = { -4, 0, 0, 0, 0, 0 }, Waist = { -6, 0, 0 }, Neck = { 4, 0, 0 },
			RightShoulder = { 730, 0, 8 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 710, 0, -8 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 16, 0, 0 }, RightKnee = { -26, 0, 0 }, LeftHip = { 0, 0, 0 }, LeftKnee = { -20, 0, 0 },
		} },
	},
}

-- k = 1: para a esquerda dele
local function side(k: number): any
	return {
		Length = 0.3,
		Priority = ACTION,
		In = 0.04,
		Out = 0.12,
		Keys = {
			{ T = 0, Pose = { Root = { -4, 0, 0, 0, 0, 0 }, Neck = { 4, 0, 0 }, RightShoulder = { 20, 0, 20 }, LeftShoulder = { 20, 0, -20 } } },
			{ T = 0.1, Ease = "Out", Pose = {
				Root = { -6, 0, 20 * k, 0, 0, 0 }, Neck = { 4, 0, -12 * k },
				RightShoulder = { 24, 0, if k > 0 then 78 else 34 }, LeftShoulder = { 24, 0, if k > 0 then -34 else -78 },
			} },
			{ T = 0.3, Ease = "InOut", Pose = { Root = { -4, 0, 0, 0, 0, 0 }, Neck = { 4, 0, 0 }, RightShoulder = { 20, 0, 14 }, LeftShoulder = { 20, 0, -14 } } },
		},
	}
end

Belt.BeltLeft, Belt.BeltRight = side(1), side(-1)

Belt.BeltGrab = {
	Length = 0.36,
	Priority = ACTION,
	In = 0.04,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = { Waist = { -4, 10, 0 }, RightShoulder = { 60, 0, 6 }, RightElbow = { 70, 0, 0 } } },
		{ T = 0.1, Ease = "Out", Pose = { Waist = { -2, 18, 0 }, RightShoulder = { 132, 0, -6 }, RightElbow = { 6, 0, 0 } } },
		{ T = 0.36, Ease = "InOut", Pose = { Waist = { -4, 0, 0 }, RightShoulder = { 30, 0, 6 }, RightElbow = { 80, 0, 0 } } },
	},
}

return Belt
