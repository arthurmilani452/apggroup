--[[
	BeltClips (ModuleScript em ReplicatedStorage > Shared)
	O corpo de quem joga os mini-jogos da esteira: { [nome] = clipe }, no formato do BodyClips (quem toca é o BodyAnim; o TreadmillGames põe estes
	lá dentro na entrada). Puro, sem require: a prévia fora do Roblox (tools/preview/poses) e os testes também leem.
	  BeltHop    pula encolhido, de braços para cima: só o desenho sobe, o personagem continua na lona (a barra não para de encher)
	  BeltTrip   tropeça: o corpo vai para a frente, os braços giram feito cata-vento, e volta a correr
	  BeltLeft, BeltRight   troca de faixa: o corpo tomba para o lado e volta
	  BeltGrab   um braço pega a coisa no ar (só o braço e o tronco: as pernas continuam correndo)
	  BeltDuck   LASER!: dobra o corpo todo para trás, de braços abertos, e o feixe passa por cima do nariz
	  BeltZap    LASER!: levou o choque: vira uma estrela tremendo (o raio-x é da tela)
	  BeltThrowLeft, BeltThrowRight   CHINELADA!: tira a chinela de trás da cabeça e joga para esse lado (as pernas continuam correndo)
	  BeltCall   PILHA!: braço no alto e "solta!", como quem manda no guindaste
	  BeltYes    deu certo: um soco curto no ar
	  BeltShrug  não deu: os dois ombros sobem e as mãos viram para cima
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

Belt.BeltDuck = {
	Length = 0.74,
	Priority = FALL,
	In = 0.03,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = {
			Root = { 8, 0, 0, 0, -0.3, 0 }, Waist = { 8, 0, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 40, 0, 40 }, LeftShoulder = { 40, 0, -40 }, RightHip = { 20, 0, 6 }, RightKnee = { -40, 0, 0 }, LeftHip = { 20, 0, -6 }, LeftKnee = { -40, 0, 0 },
		} },
		{ T = 0.11, Ease = "Out", Pose = {
			Root = { 58, 0, 0, 0, -1.5, 0.5 }, Waist = { 20, 0, 0 }, Neck = { -34, 0, 0 },
			RightShoulder = { -38, 0, 74 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { -38, 0, -74 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 34, 0, 16 }, RightKnee = { -98, 0, 0 }, RightAnkle = { 8, 0, 0 }, LeftHip = { 34, 0, -16 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { 8, 0, 0 },
		} },
		{ T = 0.34, Ease = "Linear", Pose = {
			Root = { 63, 0, 3, 0, -1.55, 0.55 }, Waist = { 24, 0, 2 }, Neck = { -38, 0, 0 },
			RightShoulder = { -60, 0, 80 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { -20, 0, -80 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 36, 0, 18 }, RightKnee = { -102, 0, 0 }, RightAnkle = { 8, 0, 0 }, LeftHip = { 36, 0, -18 }, LeftKnee = { -102, 0, 0 }, LeftAnkle = { 8, 0, 0 },
		} },
		{ T = 0.54, Ease = "Linear", Pose = {
			Root = { 58, 0, -3, 0, -1.5, 0.5 }, Waist = { 22, 0, -2 }, Neck = { -34, 0, 0 },
			RightShoulder = { -20, 0, 80 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { -60, 0, -80 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 34, 0, 16 }, RightKnee = { -98, 0, 0 }, RightAnkle = { 8, 0, 0 }, LeftHip = { 34, 0, -16 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { 8, 0, 0 },
		} },
		{ T = 0.74, Ease = "InOut", Pose = {
			Root = { -8, 0, 0, 0, 0, 0 }, Waist = { -8, 0, 0 }, Neck = { 4, 0, 0 },
			RightShoulder = { 20, 0, 12 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 20, 0, -12 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 24, 0, 0 }, RightKnee = { -36, 0, 0 }, LeftHip = { 4, 0, 0 }, LeftKnee = { -24, 0, 0 },
		} },
	},
}

-- a estrela do choque: k = para que lado cada membro treme
local function star(at: number, k: number): any
	return {
		T = at, Ease = "Linear", Pose = {
			Root = { 4, 0, 5 * k, 0, 0.7, 0 }, Waist = { 8, 0, -4 * k }, Neck = { 14, 10 * k, 0 },
			RightShoulder = { 20, 0, 118 + 12 * k }, RightElbow = { 14 + 10 * k, 0, 0 }, LeftShoulder = { 20, 0, -118 + 12 * k }, LeftElbow = { 14 - 10 * k, 0, 0 },
			RightHip = { 6, 0, 38 + 7 * k }, RightKnee = { -16 - 8 * k, 0, 0 }, LeftHip = { 6, 0, -38 + 7 * k }, LeftKnee = { -16 + 8 * k, 0, 0 },
		},
	}
end

Belt.BeltZap = {
	Length = 0.8,
	Priority = FALL,
	In = 0.02,
	Out = 0.16,
	Keys = {
		star(0, 1), star(0.08, -1), star(0.16, 1), star(0.24, -1), star(0.32, 1), star(0.4, -1), star(0.48, 1), star(0.56, -1), star(0.62, 0),
		{ T = 0.8, Ease = "In", Pose = {
			Root = { -10, 0, 0, 0, -0.2, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 30, 0, 16 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 30, 0, -16 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 30, 0, 0 }, RightKnee = { -44, 0, 0 }, LeftHip = { 6, 0, 0 }, LeftKnee = { -26, 0, 0 },
		} },
	},
}

-- k = 1: joga para a esquerda dele
local function throw(k: number): any
	return {
		Length = 0.4,
		Priority = ACTION,
		In = 0.02,
		Out = 0.14,
		Keys = {
			{ T = 0, Pose = { Waist = { 6, -20 * k, 0 }, Neck = { 0, 30 * k, 0 }, RightShoulder = { 196, 0, 20 }, RightElbow = { 74, 0, 0 }, LeftShoulder = { 60, 0, -40 } } },
			{ T = 0.09, Ease = "In", Pose = { Waist = { -14, 52 * k, 0 }, Neck = { 0, 24 * k, 0 }, RightShoulder = { 88, 0, 12 }, RightElbow = { 4, 0, 0 }, LeftShoulder = { -30, 0, -46 } } },
			{ T = 0.2, Ease = "Out", Pose = { Waist = { -18, 60 * k, 0 }, Neck = { 0, 20 * k, 0 }, RightShoulder = { 52, 0, 10 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { -36, 0, -40 } } },
			{ T = 0.4, Ease = "InOut", Pose = { Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 30, 0, 8 }, RightElbow = { 70, 0, 0 }, LeftShoulder = { 20, 0, -8 } } },
		},
	}
end

Belt.BeltThrowLeft, Belt.BeltThrowRight = throw(1), throw(-1)

Belt.BeltCall = {
	Length = 0.42,
	Priority = ACTION,
	In = 0.03,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = { Waist = { 4, 30, 0 }, Neck = { 8, 24, 0 }, LeftShoulder = { 176, 0, -10 }, LeftElbow = { 4, 0, 0 } } },
		{ T = 0.12, Ease = "In", Pose = { Waist = { -12, 34, 0 }, Neck = { -4, 24, 0 }, LeftShoulder = { 62, 0, -10 }, LeftElbow = { 0, 0, 0 } } },
		{ T = 0.42, Ease = "InOut", Pose = { Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, LeftShoulder = { 26, 0, -8 }, LeftElbow = { 60, 0, 0 } } },
	},
}

Belt.BeltYes = {
	Length = 0.46,
	Priority = ACTION,
	In = 0.03,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = { Waist = { -10, -8, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 30, 0, 14 }, RightElbow = { 118, 0, 0 } } },
		{ T = 0.1, Ease = "Out", Pose = { Waist = { 8, 10, 0 }, Neck = { 12, 0, 0 }, RightShoulder = { 176, 0, 10 }, RightElbow = { 22, 0, 0 } } },
		{ T = 0.22, Ease = "InOut", Pose = { Waist = { 0, 4, 0 }, Neck = { 6, 0, 0 }, RightShoulder = { 120, 0, 12 }, RightElbow = { 96, 0, 0 } } },
		{ T = 0.46, Ease = "InOut", Pose = { Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 28, 0, 8 }, RightElbow = { 70, 0, 0 } } },
	},
}

Belt.BeltShrug = {
	Length = 0.7,
	Priority = ACTION,
	In = 0.05,
	Out = 0.18,
	Keys = {
		{ T = 0, Pose = { Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 20, 0, 20 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 20, 0, -20 }, LeftElbow = { 60, 0, 0 } } },
		{ T = 0.14, Ease = "Out", Pose = {
			Waist = { 6, 0, 0 }, Neck = { -6, 0, 14 }, RightShoulder = { 34, -40, 62 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { 34, 40, -62 }, LeftElbow = { 92, 0, 0 },
		} },
		{ T = 0.46, Ease = "Linear", Pose = {
			Waist = { 6, 0, 0 }, Neck = { -6, 0, -12 }, RightShoulder = { 34, -40, 58 }, RightElbow = { 88, 0, 0 }, LeftShoulder = { 34, 40, -58 }, LeftElbow = { 88, 0, 0 },
		} },
		{ T = 0.7, Ease = "InOut", Pose = { Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 26, 0, 8 }, RightElbow = { 70, 0, 0 }, LeftShoulder = { 26, 0, -8 }, LeftElbow = { 70, 0, 0 } } },
	},
}

return Belt
