--[[
	BodyClips: as animações do corpo feitas por código (F-7). Puro (sem serviços nem tipos do Roblox; testado no Lune): só números.
	Quem toca é o BodyAnim (StarterPlayerScripts); um ID em Config.Animations[<nome>] ganha do clipe daqui.
	Cada clipe tem quadros-chave (Keys): T é o segundo dentro do clipe, Ease é o jeito de CHEGAR naquele quadro e Pose diz só as juntas
	que mudam. Junta que não aparece em nenhum quadro continua com a animação de andar do Roblox (as pancadas só pegam os braços e o
	tronco: as pernas seguem correndo).
	Pose: { x, y, z } em graus, com o boneco olhando para a frente (-Z) e a direita dele em +X:
	  • ombro: x = para a frente (90) e para cima (180); z = no direito, + abre para fora; no esquerdo, - abre para fora
	  • cotovelo: x + dobra para a frente; joelho: x - leva o calcanhar para trás; quadril: x + leva a perna para a frente
	  • Waist / Neck: x - inclina para a frente; y + vira para a esquerda; z + tomba para a esquerda
	  • Root (o corpo inteiro): { x, y, z, px, py, pz }: x + deita de costas; px, py, pz em studs, no boneco padrão
	HoldAt: o quadro em que o clipe espera quando dura mais que ele mesmo (cair, ficar no chão e levantar na velocidade certa); com
	HoldFrom, a espera vai e volta entre os dois quadros (a cabeça zonza de quem está no chão).
	  • BodyClips.Get(name)                                    - o clipe (ou nil)
	  • BodyClips.Add(clips)                                   - junta os clipes de outro módulo (as armas, Shared/WeaponMoves)
	  • BodyClips.Cursor(clip, elapsed, seconds, speed, looped) - o segundo dentro do clipe, o peso (0 a 1) e se já acabou
	  • BodyClips.Sample(clip, t, out?)                        - { [junta] = { rx, ry, rz, px, py, pz } } em radianos e studs
	  • BodyClips.Pack(clip)                                   - deixa pronto para tocar; o clipe calculado (ClipRig) vai para um bloco só de números e larga os Keys
	  • BodyClips.R6(joint)                                    - o nome da junta no boneco R6 (nil = não existe: cotovelo, joelho...)
	  • BodyClips.ToR6(pose, out?)                             - a pose do Sample nas juntas do R6
	  • BodyClips.ForWeapon(weaponId, kind)                    - o clipe do golpe de cada arma
]]

local BodyClips = {}

export type Key = { T: number, Ease: string?, Pose: { [string]: { number } } }
export type Clip = {
	Length: number, -- segundos na velocidade normal
	Looped: boolean?, -- laço (o último quadro é igual ao primeiro)
	Priority: number, -- quem ganha quando dois clipes querem a mesma junta (o maior)
	In: number, -- segundos para entrar por cima da animação que está tocando
	Out: number, -- e para devolver
	HoldAt: number?,
	HoldFrom: number?,
	Keys: { Key },
	Make: (() -> { Key })?, -- os quadros feitos por conta, na primeira vez que alguém toca (as armas, Shared/WeaponMoves)
	Cook: boolean?, -- a conta é grande: quem a faz é a fila do ClipCook, aos poucos; antes disso ninguém toca o clipe
}
type Point = { t: number, ease: string, v: { number } }

-- quanto cada clipe manda: o boneco parado à toa < levar o malote < andar de skate < golpes < nocaute < escorregão e esconderijo
local IDLE, CARRY, RIDING, ACTION, DIZZY, FALL = 0.5, 1, 2, 3, 4, 5

local Clips: { [string]: Clip } = {}
BodyClips.Clips = Clips

-- os clipes de outro módulo, com os nomes dele (as armas: o WeaponFX dá os do Shared/WeaponMoves)
function BodyClips.Add(more: { [string]: Clip })
	for name, clip in more do
		Clips[name] = clip
	end
end

---------------------------------------------------------------------
-- Pancadas e tiros (só braços e tronco; cabem no menor tempo de recarga de cada arma)
---------------------------------------------------------------------

-- soco: puxa o braço, estica girando o tronco e volta à guarda
Clips.Punch = {
	Length = 0.44,
	Priority = ACTION,
	In = 0.05,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = {
			Waist = { 2, -20, 0 }, Neck = { 0, 16, 0 },
			RightShoulder = { -30, 0, 16 }, RightElbow = { 105, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 48, 0, 8 }, LeftElbow = { 98, 0, 0 },
		} },
		{ T = 0.09, Ease = "Out", Pose = {
			Waist = { 4, -34, 0 }, Neck = { -2, 28, 0 },
			RightShoulder = { -48, 0, 18 }, RightElbow = { 118, 0, 0 },
			LeftShoulder = { 62, 0, 10 }, LeftElbow = { 92, 0, 0 },
		} },
		{ T = 0.17, Ease = "In", Pose = {
			Waist = { -12, 38, 0 }, Neck = { 8, -34, 0 },
			RightShoulder = { 96, 0, -14 }, RightElbow = { 2, 0, 0 }, RightWrist = { -6, 0, 0 },
			LeftShoulder = { -28, 0, -6 }, LeftElbow = { 112, 0, 0 },
		} },
		{ T = 0.23, Ease = "Out", Pose = {
			Waist = { -14, 42, 0 }, Neck = { 8, -36, 0 },
			RightShoulder = { 92, 0, -18 }, RightElbow = { 6, 0, 0 },
		} },
		{ T = 0.44, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 34, 0, 2 }, RightElbow = { 82, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 34, 0, -2 }, LeftElbow = { 82, 0, 0 },
		} },
	},
}

-- taco e pé de cabra: arma por cima do ombro direito e desce na diagonal até a esquerda
Clips.Melee = {
	Length = 0.62,
	Priority = ACTION,
	In = 0.06,
	Out = 0.18,
	Keys = {
		{ T = 0, Pose = {
			Waist = { 4, -18, 0 }, Neck = { 0, 14, 0 },
			RightShoulder = { 130, 0, 18 }, RightElbow = { 55, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 40, 0, 6 }, LeftElbow = { 40, 0, 0 },
		} },
		{ T = 0.16, Ease = "Out", Pose = {
			Waist = { 14, -36, -4 }, Neck = { -6, 30, 0 },
			RightShoulder = { 164, 0, 24 }, RightElbow = { 78, 0, 0 }, RightWrist = { 12, 0, 0 },
			LeftShoulder = { 74, 0, 12 }, LeftElbow = { 30, 0, 0 },
		} },
		{ T = 0.27, Ease = "In", Pose = {
			Waist = { -20, 30, 4 }, Neck = { 12, -26, 0 },
			RightShoulder = { 72, 0, -20 }, RightElbow = { 8, 0, 0 }, RightWrist = { -52, 0, 0 },
			LeftShoulder = { -26, 0, -22 }, LeftElbow = { 46, 0, 0 },
		} },
		{ T = 0.36, Ease = "Out", Pose = {
			Waist = { -26, 44, 6 }, Neck = { 14, -36, 0 },
			RightShoulder = { 34, 0, -34 }, RightElbow = { 12, 0, 0 }, RightWrist = { -48, 0, 0 },
			LeftShoulder = { -40, 0, -26 }, LeftElbow = { 58, 0, 0 },
		} },
		{ T = 0.62, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 84, 0, 0 }, RightElbow = { 6, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 0, 0, -4 }, LeftElbow = { 14, 0, 0 },
		} },
	},
}

-- chinelo: arremesso por cima, com o outro braço apontando para o alvo
Clips.Throw = {
	Length = 0.56,
	Priority = ACTION,
	In = 0.05,
	Out = 0.16,
	Keys = {
		{ T = 0, Pose = {
			Waist = { 4, -16, 0 }, Neck = { 0, 14, 0 },
			RightShoulder = { 110, 0, 20 }, RightElbow = { 70, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 50, 0, 0 }, LeftElbow = { 20, 0, 0 },
		} },
		{ T = 0.13, Ease = "Out", Pose = {
			Waist = { 16, -34, -4 }, Neck = { -10, 30, 0 },
			RightShoulder = { 158, 0, 30 }, RightElbow = { 92, 0, 0 }, RightWrist = { 24, 0, 0 },
			LeftShoulder = { 92, 0, 6 }, LeftElbow = { 8, 0, 0 },
		} },
		{ T = 0.23, Ease = "In", Pose = {
			Waist = { -16, 28, 2 }, Neck = { 10, -24, 0 },
			RightShoulder = { 104, 0, -8 }, RightElbow = { 6, 0, 0 }, RightWrist = { -30, 0, 0 },
			LeftShoulder = { 6, 0, -16 }, LeftElbow = { 50, 0, 0 },
		} },
		{ T = 0.33, Ease = "Out", Pose = {
			Waist = { -28, 42, 4 }, Neck = { 18, -34, 0 },
			RightShoulder = { 38, 0, -34 }, RightElbow = { 14, 0, 0 }, RightWrist = { -20, 0, 0 },
			LeftShoulder = { -34, 0, -24 }, LeftElbow = { 60, 0, 0 },
		} },
		{ T = 0.56, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 60, 0, 0 }, RightElbow = { 14, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 0, 0, -4 }, LeftElbow = { 14, 0, 0 },
		} },
	},
}

-- estilingue e pistolas de brinquedo: aponta, leva o tranco e volta a mirar
Clips.Shoot = {
	Length = 0.36,
	Priority = ACTION,
	In = 0.04,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = {
			Waist = { 0, 14, 0 }, Neck = { 0, -14, 0 },
			RightShoulder = { 90, 0, -8 }, RightElbow = { 2, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 78, 0, 46 }, LeftElbow = { 18, 0, 0 },
		} },
		{ T = 0.05, Ease = "Out", Pose = {
			Waist = { 6, 4, 0 }, Neck = { -4, -6, 0 },
			RightShoulder = { 94, 0, -6 }, RightElbow = { 34, 0, 0 }, RightWrist = { 10, 0, 0 },
			LeftShoulder = { 84, 0, 42 }, LeftElbow = { 36, 0, 0 },
		} },
		{ T = 0.2, Ease = "InOut", Pose = {
			Waist = { -2, 14, 0 }, Neck = { 0, -14, 0 },
			RightShoulder = { 89, 0, -8 }, RightElbow = { 0, 0, 0 }, RightWrist = { -4, 0, 0 },
			LeftShoulder = { 78, 0, 46 }, LeftElbow = { 18, 0, 0 },
		} },
		{ T = 0.36, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 90, 0, 0 }, RightElbow = { 0, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 20, 0, 0 }, LeftElbow = { 20, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- O golpe: pegar o dinheiro, levar o malote e ficar tonto
---------------------------------------------------------------------

-- o malote no ombro direito: a mão puxa a corda na frente do peito e o corpo se inclina com o peso (as pernas e o braço esquerdo seguem
-- correndo). É a reserva: no R15 quem dá a pose, com o balanço e o peso de verdade, é o BagLife (Shared/BagRules)
Clips.Carry = {
	Length = 0.8,
	Looped = true,
	Priority = CARRY,
	In = 0.25,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -11, 8, 5 }, Neck = { 9, -6, -3 },
			RightShoulder = { -6, 55, -3 }, RightElbow = { 127, 0, 0 }, RightWrist = { -14, 0, 0 },
		} },
		{ T = 0.2, Ease = "Spline", Pose = { Waist = { -15, 6, 5 }, Neck = { 12, -4, -3 } } },
		{ T = 0.4, Ease = "Spline", Pose = {
			Waist = { -11, 4, 5 }, Neck = { 9, -2, -3 },
			RightShoulder = { -4, 55, -3 }, RightElbow = { 125, 0, 0 }, RightWrist = { -14, 0, 0 },
		} },
		{ T = 0.6, Ease = "Spline", Pose = { Waist = { -15, 6, 5 }, Neck = { 12, -4, -3 } } },
		{ T = 0.8, Ease = "Spline", Pose = {
			Waist = { -11, 8, 5 }, Neck = { 9, -6, -3 },
			RightShoulder = { -6, 55, -3 }, RightElbow = { 127, 0, 0 }, RightWrist = { -14, 0, 0 },
		} },
	},
}

-- pegar o dinheiro: a mão direita e depois a esquerda (no roubo o RobberyFX guia os ombros e daqui sai só o tronco)
Clips.GrabCash = {
	Length = 0.9,
	Priority = ACTION,
	In = 0.15,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -16, 0, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 24, 0, 4 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 24, 0, -4 }, LeftElbow = { 60, 0, 0 },
		} },
		{ T = 0.22, Ease = "InOut", Pose = {
			Waist = { -30, 20, 0 }, Neck = { 2, -12, 0 },
			RightShoulder = { 88, 0, -8 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 8, 0, -8 }, LeftElbow = { 84, 0, 0 },
		} },
		{ T = 0.45, Ease = "InOut", Pose = {
			Waist = { -16, 0, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 24, 0, 4 }, RightElbow = { 78, 0, 0 }, LeftShoulder = { 24, 0, -4 }, LeftElbow = { 60, 0, 0 },
		} },
		{ T = 0.67, Ease = "InOut", Pose = {
			Waist = { -30, -20, 0 }, Neck = { 2, 12, 0 },
			LeftShoulder = { 88, 0, 8 }, LeftElbow = { 6, 0, 0 }, RightShoulder = { 8, 0, 8 }, RightElbow = { 84, 0, 0 },
		} },
		{ T = 0.9, Ease = "InOut", Pose = {
			Waist = { -16, 0, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 24, 0, 4 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 24, 0, -4 }, LeftElbow = { 60, 0, 0 },
		} },
	},
}

-- tonto: joelhos moles, o tronco e a cabeça rodando e os braços pendurados
Clips.Dizzy = {
	Length = 1.8,
	Looped = true,
	Priority = DIZZY,
	In = 0.2,
	Out = 0.3,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 5, 0.1, -0.16, 0 }, Waist = { -14, 0, 8 }, Neck = { -18, 0, 10 },
			RightShoulder = { 20, 0, 6 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 12, 0, -10 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 30, 0, -3 }, RightKnee = { -57, 0, 0 }, RightAnkle = { 27, 0, 0 },
			LeftHip = { 28, 0, -7 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 26, 0, 0 },
		} },
		{ T = 0.45, Ease = "Spline", Pose = {
			Root = { 0, 0, 0, 0, -0.18, 0 }, Waist = { -24, 0, 0 }, Neck = { -26, 0, -4 },
			RightShoulder = { 30, 0, 10 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 30, 0, -10 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 28, 0, 2 }, LeftHip = { 28, 0, -2 },
		} },
		{ T = 0.9, Ease = "Spline", Pose = {
			Root = { 0, 0, -5, -0.1, -0.16, 0 }, Waist = { -14, 0, -8 }, Neck = { -18, 0, -10 },
			RightShoulder = { 12, 0, 10 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 20, 0, -6 }, LeftElbow = { 24, 0, 0 },
			RightHip = { 28, 0, 7 }, RightKnee = { -54, 0, 0 }, RightAnkle = { 26, 0, 0 },
			LeftHip = { 30, 0, 3 }, LeftKnee = { -57, 0, 0 }, LeftAnkle = { 27, 0, 0 },
		} },
		{ T = 1.35, Ease = "Spline", Pose = {
			Root = { 0, 0, 0, 0, -0.18, 0 }, Waist = { 4, 0, 0 }, Neck = { 10, 0, 4 },
			RightShoulder = { 0, 0, 14 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 0, 0, -14 }, LeftElbow = { 20, 0, 0 },
			RightHip = { 28, 0, 2 }, LeftHip = { 28, 0, -2 },
		} },
		{ T = 1.8, Ease = "Spline", Pose = {
			Root = { 0, 0, 5, 0.1, -0.16, 0 }, Waist = { -14, 0, 8 }, Neck = { -18, 0, 10 },
			RightShoulder = { 20, 0, 6 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 12, 0, -10 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 30, 0, -3 }, RightKnee = { -57, 0, 0 }, RightAnkle = { 27, 0, 0 },
			LeftHip = { 28, 0, -7 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 26, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A fuga: bomba de fumaça, casca de banana e o escorregão
---------------------------------------------------------------------

-- rola a bomba no chão, como uma bola de boliche
Clips.ThrowSmoke = {
	Length = 0.6,
	Priority = ACTION,
	In = 0.06,
	Out = 0.18,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -8, -10, 0 }, Neck = { 4, 8, 0 },
			RightShoulder = { 20, 0, 6 }, RightElbow = { 40, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 30, 0, -10 }, LeftElbow = { 30, 0, 0 },
		} },
		{ T = 0.16, Ease = "Out", Pose = {
			Waist = { -24, -30, 0 }, Neck = { 18, 24, 0 },
			RightShoulder = { -62, 0, 12 }, RightElbow = { 4, 0, 0 }, RightWrist = { -10, 0, 0 },
			LeftShoulder = { 60, 0, -30 }, LeftElbow = { 16, 0, 0 },
		} },
		{ T = 0.3, Ease = "In", Pose = {
			Waist = { -34, 22, 0 }, Neck = { 28, -18, 0 },
			RightShoulder = { 58, 0, -4 }, RightElbow = { 4, 0, 0 }, RightWrist = { 24, 0, 0 },
			LeftShoulder = { -20, 0, -34 }, LeftElbow = { 30, 0, 0 },
		} },
		{ T = 0.42, Ease = "Out", Pose = {
			Waist = { -20, 30, 0 }, Neck = { 16, -24, 0 },
			RightShoulder = { 104, 0, -10 }, RightElbow = { 10, 0, 0 }, RightWrist = { 30, 0, 0 },
			LeftShoulder = { -26, 0, -30 }, LeftElbow = { 34, 0, 0 },
		} },
		{ T = 0.6, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 20, 0, 2 }, RightElbow = { 20, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 0, 0, -4 }, LeftElbow = { 14, 0, 0 },
		} },
	},
}

-- larga a casca por trás, olhando para quem vem
Clips.DropBanana = {
	Length = 0.55,
	Priority = ACTION,
	In = 0.06,
	Out = 0.18,
	Keys = {
		{ T = 0, Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 46, 0, 10 }, RightElbow = { 86, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 14, 0, -8 }, LeftElbow = { 30, 0, 0 },
		} },
		{ T = 0.18, Ease = "InOut", Pose = {
			Waist = { -8, -34, 0 }, Neck = { 2, -46, 0 },
			RightShoulder = { -52, 0, 22 }, RightElbow = { 6, 0, 0 }, RightWrist = { -30, 0, 0 },
			LeftShoulder = { 44, 0, -8 }, LeftElbow = { 62, 0, 0 },
		} },
		{ T = 0.32, Ease = "Out", Pose = {
			Waist = { -8, -36, 0 }, Neck = { 4, -48, 0 },
			RightShoulder = { -60, 0, 30 }, RightElbow = { 2, 0, 0 }, RightWrist = { 24, 0, 0 },
		} },
		{ T = 0.55, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 6, 0, 4 }, RightElbow = { 16, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 6, 0, -4 }, LeftElbow = { 16, 0, 0 },
		} },
	},
}

-- as pernas presas na rede (Config.Weapons.LancaRede): os dois pés juntos, pulando no lugar feito saci. Só pernas e corpo: os braços continuam livres para bater
Clips.NetHop = {
	Length = 0.56,
	Looped = true,
	Priority = 1.5, -- por cima do malote, por baixo dos golpes
	In = 0.08,
	Out = 0.12,
	Keys = {
		{ T = 0, Pose = {
			Root = { -3, 0, 3, 0, -0.24, 0 }, RightHip = { 28, 0, -7 }, RightKnee = { -54, 0, 0 }, RightAnkle = { 26, 0, 0 }, LeftHip = { 28, 0, 7 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 26, 0, 0 },
		} },
		{ T = 0.14, Ease = "InOut", Pose = {
			Root = { 4, 0, 1, 0, 0.36, 0 }, RightHip = { -4, 0, -8 }, RightKnee = { -14, 0, 0 }, RightAnkle = { -12, 0, 0 }, LeftHip = { -4, 0, 8 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { -12, 0, 0 },
		} },
		{ T = 0.27, Ease = "InOut", Pose = {
			Root = { 6, 0, -4, 0, 0.62, 0 }, RightHip = { 16, 0, -8 }, RightKnee = { -46, 0, 0 }, RightAnkle = { -8, 0, 0 }, LeftHip = { 16, 0, 8 }, LeftKnee = { -46, 0, 0 }, LeftAnkle = { -8, 0, 0 },
		} },
		{ T = 0.42, Ease = "In", Pose = {
			Root = { 0, 0, -3, 0, 0, 0 }, RightHip = { 6, 0, -7 }, RightKnee = { -14, 0, 0 }, RightAnkle = { 6, 0, 0 }, LeftHip = { 6, 0, 7 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { 6, 0, 0 },
		} },
		{ T = 0.56, Ease = "Out", Pose = {
			Root = { -3, 0, 3, 0, -0.24, 0 }, RightHip = { 28, 0, -7 }, RightKnee = { -54, 0, 0 }, RightAnkle = { 26, 0, 0 }, LeftHip = { 28, 0, 7 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 26, 0, 0 },
		} },
	},
}

-- escorrega: os pés voam para a frente, cai de costas, quica, fica no chão (HoldAt) e levanta
Clips.Slip = {
	Length = 1.9,
	Priority = FALL,
	In = 0.05,
	Out = 0.25,
	HoldFrom = 0.72,
	HoldAt = 0.95,
	Keys = {
		{ T = 0, Pose = {
			Root = { 6, 0, 0, 0, 0.08, 0 }, Waist = { 8, 0, 0 }, Neck = { -10, 0, 0 },
			RightShoulder = { 60, 0, 40 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 60, 0, -40 }, LeftElbow = { 20, 0, 0 },
			RightHip = { 40, 0, 2 }, RightKnee = { -14, 0, 0 }, RightAnkle = { 10, 0, 0 },
			LeftHip = { -12, 0, -2 }, LeftKnee = { -16, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.18, Ease = "Out", Pose = {
			Root = { 48, 0, 0, 0, 0.5, -0.5 }, Waist = { -14, 0, 0 }, Neck = { -20, 0, 0 },
			RightShoulder = { 128, 0, 44 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 150, 0, -36 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 84, 0, 8 }, RightKnee = { -12, 0, 0 }, RightAnkle = { 20, 0, 0 },
			LeftHip = { 56, 0, -8 }, LeftKnee = { -30, 0, 0 }, LeftAnkle = { 10, 0, 0 },
		} },
		{ T = 0.42, Ease = "In", Pose = {
			Root = { 88, 0, 0, 0, -1.52, 0.1 }, Waist = { -6, 0, 0 }, Neck = { -16, 0, 0 },
			RightShoulder = { 36, 0, 66 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { 36, 0, -66 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 74, 0, 8 }, RightKnee = { -24, 0, 0 }, LeftHip = { 54, 0, -10 }, LeftKnee = { -40, 0, 0 },
		} },
		{ T = 0.56, Ease = "Out", Pose = {
			Root = { 84, 0, 0, 0, -1.3, 0.1 }, Neck = { -4, 0, 0 },
			RightShoulder = { 24, 0, 78 }, LeftShoulder = { 24, 0, -78 },
			RightHip = { 48, 0, 10 }, RightKnee = { -36, 0, 0 }, LeftHip = { 30, 0, -10 }, LeftKnee = { -30, 0, 0 },
		} },
		{ T = 0.72, Ease = "In", Pose = {
			Root = { 90, 0, 0, 0, -1.62, 0.1 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 10 },
			RightShoulder = { 0, 0, 74 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 0, 0, -74 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 4, 0, 12 }, RightKnee = { -8, 0, 0 }, RightAnkle = { -10, 0, 0 },
			LeftHip = { 6, 0, -12 }, LeftKnee = { -12, 0, 0 }, LeftAnkle = { -10, 0, 0 },
		} },
		{ T = 0.95, Ease = "InOut", Pose = { Neck = { 0, 0, -8 } } },
		{ T = 1.3, Ease = "InOut", Pose = { -- senta, com as mãos no chão atrás
			Root = { 34, 0, 0, 0, -1.55, 0.2 }, Waist = { -16, 0, 0 }, Neck = { -14, 0, 0 },
			RightShoulder = { -52, 0, 20 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { -52, 0, -20 }, LeftElbow = { 6, 0, 0 },
			RightHip = { 96, 0, 8 }, RightKnee = { -94, 0, 0 }, RightAnkle = { -36, 0, 0 },
			LeftHip = { 96, 0, -8 }, LeftKnee = { -94, 0, 0 }, LeftAnkle = { -36, 0, 0 },
		} },
		{ T = 1.62, Ease = "InOut", Pose = { -- agachado, já em cima dos pés
			Root = { -14, 0, 0, 0, -0.46, 0.1 }, Waist = { -24, 0, 0 }, Neck = { 14, 0, 0 },
			RightShoulder = { 34, 0, 10 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 34, 0, -10 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 62, 0, 4 }, RightKnee = { -90, 0, 0 }, RightAnkle = { 42, 0, 0 },
			LeftHip = { 62, 0, -4 }, LeftKnee = { -90, 0, 0 }, LeftAnkle = { 42, 0, 0 },
		} },
		{ T = 1.9, Ease = "Out", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 4, 0, 4 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 4, 0, -4 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A perseguição da polícia (Shared/PoliceMoves): o aviso, o bote, a cara no chão, os braços abertos, o bufar e o tropeço de quem foge
---------------------------------------------------------------------

-- o aviso: abaixa o corpo e joga os braços para trás, como quem vai mergulhar (as pernas seguem correndo)
Clips.DiveReady = {
	Length = 0.45,
	Priority = ACTION,
	In = 0.06,
	Out = 0.08,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 20, 0, 10 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 20, 0, -10 }, LeftElbow = { 40, 0, 0 },
		} },
		{ T = 0.12, Ease = "Out", Pose = { -- "te peguei": braços para cima
			Root = { 6, 0, 0, 0, 0.05, 0 }, Waist = { 10, 0, 0 }, Neck = { 6, 0, 0 },
			RightShoulder = { 140, 0, 30 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 140, 0, -30 }, LeftElbow = { 30, 0, 0 },
		} },
		{ T = 0.36, Ease = "InOut", Pose = {
			Root = { -16, 0, 0, 0, -0.2, 0 }, Waist = { -34, 0, 0 }, Neck = { 40, 0, 0 },
			RightShoulder = { -62, 0, 18 }, RightElbow = { 18, 0, 0 }, LeftShoulder = { -62, 0, -18 }, LeftElbow = { 18, 0, 0 },
		} },
		{ T = 0.45, Ease = "In", Pose = {
			Root = { -22, 0, 0, 0, -0.2, 0 }, Waist = { -38, 0, 0 }, Neck = { 46, 0, 0 },
			RightShoulder = { -70, 0, 20 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { -70, 0, -20 }, LeftElbow = { 10, 0, 0 },
		} },
	},
}

-- o bote: estica os braços para a frente e voa de barriga (o jogo estica ou encolhe para o tempo do voo)
Clips.Dive = {
	Length = 0.6,
	Priority = FALL,
	In = 0.03,
	Out = 0.04,
	Keys = {
		{ T = 0, Pose = {
			Root = { -34, 0, 0, 0, 0, 0 }, Waist = { -20, 0, 0 }, Neck = { 30, 0, 0 },
			RightShoulder = { -40, 0, 16 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { -40, 0, -16 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 50, 0, 2 }, RightKnee = { -70, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { -20, 0, -2 }, LeftKnee = { -10, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 0.14, Ease = "Out", Pose = {
			Root = { -66, 0, 0, 0, 0.5, 0 }, Waist = { 6, 0, 0 }, Neck = { 34, 0, 0 },
			RightShoulder = { 160, 0, 12 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 160, 0, -12 }, LeftElbow = { 6, 0, 0 },
			RightHip = { -6, 0, 6 }, RightKnee = { -26, 0, 0 }, RightAnkle = { -30, 0, 0 },
			LeftHip = { -16, 0, -6 }, LeftKnee = { -8, 0, 0 }, LeftAnkle = { -34, 0, 0 },
		} },
		{ T = 0.36, Ease = "Spline", Pose = {
			Root = { -84, 0, 0, 0, 0.34, 0 }, Waist = { 12, 0, 0 }, Neck = { 36, 0, 0 },
			RightShoulder = { 172, 0, 16 }, RightElbow = { 4, 0, 0 }, LeftShoulder = { 172, 0, -16 }, LeftElbow = { 4, 0, 0 },
			RightHip = { -16, 0, 8 }, RightKnee = { -10, 0, 0 }, LeftHip = { -8, 0, -8 }, LeftKnee = { -28, 0, 0 },
		} },
		{ T = 0.6, Ease = "In", Pose = {
			Root = { -92, 0, 0, 0, -1.3, 0 }, Waist = { 10, 0, 0 }, Neck = { 20, 0, 0 },
			RightShoulder = { 168, 0, 22 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 168, 0, -22 }, LeftElbow = { 8, 0, 0 },
			RightHip = { -14, 0, 10 }, RightKnee = { -22, 0, 0 }, LeftHip = { -14, 0, -10 }, LeftKnee = { -22, 0, 0 },
		} },
	},
}

-- de cara no chão: quica, escorrega com o bumbum para cima, desaba, bate a mão no chão e levanta ajeitando o corpo
Clips.DiveDown = {
	Length = 1.6,
	Priority = FALL,
	In = 0.02,
	Out = 0.22,
	HoldFrom = 0.62,
	HoldAt = 0.86,
	Keys = {
		{ T = 0, Pose = {
			Root = { -92, 0, 0, 0, -1.3, 0 }, Waist = { 10, 0, 0 }, Neck = { 20, 0, 0 },
			RightShoulder = { 168, 0, 22 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 168, 0, -22 }, LeftElbow = { 8, 0, 0 },
			RightHip = { -14, 0, 10 }, RightKnee = { -22, 0, 0 }, RightAnkle = { -30, 0, 0 },
			LeftHip = { -14, 0, -10 }, LeftKnee = { -22, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 0.16, Ease = "Out", Pose = { -- a cara freia e o resto vem atrás
			Root = { -112, 0, 0, 0, -0.95, 0 }, Waist = { 18, 0, 0 }, Neck = { 34, 0, 0 },
			RightShoulder = { 150, 0, 50 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 150, 0, -50 }, LeftElbow = { 20, 0, 0 },
			RightHip = { 20, 0, 12 }, RightKnee = { -80, 0, 0 }, LeftHip = { -10, 0, -12 }, LeftKnee = { -60, 0, 0 },
		} },
		{ T = 0.4, Ease = "In", Pose = {
			Root = { -90, 0, 0, 0, -1.62, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 120, 0, 60 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 120, 0, -60 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 0, 0, 16 }, RightKnee = { -6, 0, 0 }, LeftHip = { 0, 0, -16 }, LeftKnee = { -6, 0, 0 },
		} },
		{ T = 0.62, Ease = "InOut", Pose = { -- bate o pé no chão
			Neck = { 0, 26, 0 }, RightKnee = { -44, 0, 0 }, LeftKnee = { 0, 0, 0 },
		} },
		{ T = 0.86, Ease = "InOut", Pose = {
			Root = { -90, 0, 0, 0, -1.62, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, -26, 0 },
			RightShoulder = { 120, 0, 60 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 120, 0, -60 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 0, 0, 16 }, RightKnee = { 0, 0, 0 }, LeftHip = { 0, 0, -16 }, LeftKnee = { -44, 0, 0 },
		} },
		{ T = 1.14, Ease = "InOut", Pose = { -- de quatro
			Root = { -52, 0, 0, 0, -0.7, 0.1 }, Waist = { -22, 0, 0 }, Neck = { 24, 0, 0 },
			RightShoulder = { 78, 0, 10 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { 78, 0, -10 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 74, 0, 6 }, RightKnee = { -112, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 40, 0, -6 }, LeftKnee = { -92, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 1.36, Ease = "InOut", Pose = {
			Root = { -14, 0, 0, 0, -0.46, 0.1 }, Waist = { -24, 0, 0 }, Neck = { 14, 0, 0 },
			RightShoulder = { 34, 0, 10 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 34, 0, -10 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 62, 0, 4 }, RightKnee = { -90, 0, 0 }, RightAnkle = { 42, 0, 0 },
			LeftHip = { 62, 0, -4 }, LeftKnee = { -90, 0, 0 }, LeftAnkle = { 42, 0, 0 },
		} },
		{ T = 1.6, Ease = "Out", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 4, 0, 4 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 4, 0, -4 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

-- fecha a rua feito goleiro: braços abertos, gingando de um pé para o outro
Clips.Brace = {
	Length = 0.7,
	Looped = true,
	Priority = ACTION,
	In = 0.14,
	Out = 0.12,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 7, 0.22, -0.34, 0 }, Waist = { -16, 0, -5 }, Neck = { 12, 0, -3 },
			RightShoulder = { 34, 0, 84 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 34, 0, -70 }, LeftElbow = { 34, 0, 0 },
			RightHip = { 34, 0, 14 }, RightKnee = { -58, 0, 0 }, RightAnkle = { 24, 0, -14 },
			LeftHip = { 30, 0, -26 }, LeftKnee = { -48, 0, 0 }, LeftAnkle = { 18, 0, 20 },
		} },
		{ T = 0.35, Ease = "Spline", Pose = {
			Root = { 0, 0, -7, -0.22, -0.34, 0 }, Waist = { -16, 0, 5 }, Neck = { 12, 0, 3 },
			RightShoulder = { 34, 0, 70 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { 34, 0, -84 }, LeftElbow = { 24, 0, 0 },
			RightHip = { 30, 0, 26 }, RightKnee = { -48, 0, 0 }, RightAnkle = { 18, 0, -20 },
			LeftHip = { 34, 0, -14 }, LeftKnee = { -58, 0, 0 }, LeftAnkle = { 24, 0, 14 },
		} },
		{ T = 0.7, Ease = "Spline", Pose = {
			Root = { 0, 0, 7, 0.22, -0.34, 0 }, Waist = { -16, 0, -5 }, Neck = { 12, 0, -3 },
			RightShoulder = { 34, 0, 84 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 34, 0, -70 }, LeftElbow = { 34, 0, 0 },
			RightHip = { 34, 0, 14 }, RightKnee = { -58, 0, 0 }, RightAnkle = { 24, 0, -14 },
			LeftHip = { 30, 0, -26 }, LeftKnee = { -48, 0, 0 }, LeftAnkle = { 18, 0, 20 },
		} },
	},
}

-- desistiu: mãos no joelho, bufando
Clips.Pant = {
	Length = 0.9,
	Looped = true,
	Priority = ACTION,
	In = 0.3,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, -0.26, 0.1 }, Waist = { -52, 0, 0 }, Neck = { 6, 0, 0 },
			RightShoulder = { 62, 0, 6 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 62, 0, -6 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 42, 0, 8 }, RightKnee = { -54, 0, 0 }, RightAnkle = { 20, 0, -8 },
			LeftHip = { 42, 0, -8 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 20, 0, 8 },
		} },
		{ T = 0.45, Ease = "Spline", Pose = {
			Root = { -8, 0, 0, 0, -0.2, 0.1 }, Waist = { -38, 0, 0 }, Neck = { 26, 0, 0 },
			RightShoulder = { 50, 0, 10 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 50, 0, -10 }, LeftElbow = { 8, 0, 0 },
			RightHip = { 38, 0, 8 }, RightKnee = { -46, 0, 0 }, RightAnkle = { 16, 0, -8 },
			LeftHip = { 38, 0, -8 }, LeftKnee = { -46, 0, 0 }, LeftAnkle = { 16, 0, 8 },
		} },
		{ T = 0.9, Ease = "Spline", Pose = {
			Root = { -8, 0, 0, 0, -0.26, 0.1 }, Waist = { -52, 0, 0 }, Neck = { 6, 0, 0 },
			RightShoulder = { 62, 0, 6 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 62, 0, -6 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 42, 0, 8 }, RightKnee = { -54, 0, 0 }, RightAnkle = { 20, 0, -8 },
			LeftHip = { 42, 0, -8 }, LeftKnee = { -54, 0, 0 }, LeftAnkle = { 20, 0, 8 },
		} },
	},
}

-- quem levou o bote tropeça e quase cai, com os braços rodando (as pernas seguem correndo)
Clips.Stumble = {
	Length = 0.8,
	Priority = DIZZY,
	In = 0.04,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 30, 0, 20 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 30, 0, -20 }, LeftElbow = { 30, 0, 0 },
		} },
		{ T = 0.14, Ease = "Out", Pose = {
			Root = { -24, 0, 8, 0, -0.12, 0 }, Waist = { -26, 0, 6 }, Neck = { 34, 0, 0 },
			RightShoulder = { 110, 0, 60 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { -40, 0, -56 }, LeftElbow = { 16, 0, 0 },
		} },
		{ T = 0.32, Ease = "InOut", Pose = {
			Root = { -30, 0, -8, 0, -0.18, 0 }, Waist = { -20, 0, -8 }, Neck = { 38, 0, 0 },
			RightShoulder = { -40, 0, 56 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 120, 0, -60 }, LeftElbow = { 16, 0, 0 },
		} },
		{ T = 0.52, Ease = "InOut", Pose = {
			Root = { -14, 0, 4, 0, -0.1, 0 }, Waist = { -8, 0, 4 }, Neck = { 18, 0, 0 },
			RightShoulder = { 80, 0, 50 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 20, 0, -50 }, LeftElbow = { 24, 0, 0 },
		} },
		{ T = 0.8, Ease = "Out", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 20, 0, 6 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 20, 0, -6 }, LeftElbow = { 30, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- O skate: sobe com um impulso, anda de lado e cai sentado
---------------------------------------------------------------------

-- a pose de andar de skate, usada no fim do SkateOn e no laço: de lado para a rua, joelhos dobrados e braços abertos
local RIDE = {
	Root = { -4, -62, 0, 0, -0.16, 0 }, Waist = { -10, 26, 0 }, Neck = { 4, 34, 0 },
	RightShoulder = { 16, 0, 58 }, RightElbow = { 26, 0, 0 }, LeftShoulder = { 26, 0, -62 }, LeftElbow = { 22, 0, 0 },
	RightHip = { 34, 0, 20 }, RightKnee = { -56, 0, 0 }, RightAnkle = { 26, 0, -20 },
	LeftHip = { 34, 0, -20 }, LeftKnee = { -56, 0, 0 }, LeftAnkle = { 26, 0, 20 },
}

Clips.SkateOn = {
	Length = 0.6,
	Priority = ACTION,
	In = 0.08,
	Out = 0.12,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, -0.36, 0 }, Waist = { -16, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { -40, 0, 14 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { -40, 0, -14 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 48, 0, 2 }, RightKnee = { -76, 0, 0 }, RightAnkle = { 36, 0, 0 },
			LeftHip = { 48, 0, -2 }, LeftKnee = { -76, 0, 0 }, LeftAnkle = { 36, 0, 0 },
		} },
		{ T = 0.22, Ease = "Out", Pose = {
			Root = { 0, -34, 0, 0, 0.9, 0 }, Waist = { -4, 12, 0 }, Neck = { 0, 18, 0 },
			RightShoulder = { 96, 0, 40 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 96, 0, -40 }, LeftElbow = { 24, 0, 0 },
			RightHip = { 52, 0, 12 }, RightKnee = { -84, 0, 0 }, RightAnkle = { 14, 0, -8 },
			LeftHip = { 40, 0, -12 }, LeftKnee = { -70, 0, 0 }, LeftAnkle = { 14, 0, 8 },
		} },
		{ T = 0.38, Ease = "In", Pose = {
			Root = { -8, -62, 0, 0, -0.28, 0 }, Waist = { -20, 26, 0 }, Neck = { 12, 34, 0 },
			RightShoulder = { 34, 0, 44 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { 40, 0, -48 }, LeftElbow = { 34, 0, 0 },
			RightHip = { 52, 0, 20 }, RightKnee = { -80, 0, 0 }, RightAnkle = { 36, 0, -20 },
			LeftHip = { 52, 0, -20 }, LeftKnee = { -80, 0, 0 }, LeftAnkle = { 36, 0, 20 },
		} },
		{ T = 0.6, Ease = "Out", Pose = RIDE },
	},
}

Clips.SkateRide = {
	Length = 1.4,
	Looped = true,
	Priority = RIDING,
	In = 0.15,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = RIDE },
		{ T = 0.35, Ease = "Spline", Pose = {
			Root = { -4, -62, 2, 0, -0.17, 0 }, Waist = { -12, 26, -3 },
			RightShoulder = { 20, 0, 64 }, LeftShoulder = { 22, 0, -56 },
			RightHip = { 36, 0, 20 }, RightKnee = { -60, 0, 0 }, RightAnkle = { 28, 0, -20 },
			LeftHip = { 36, 0, -20 }, LeftKnee = { -60, 0, 0 }, LeftAnkle = { 28, 0, 20 },
		} },
		{ T = 0.7, Ease = "Spline", Pose = {
			Root = { -4, -62, 0, 0, -0.2, 0 }, Waist = { -14, 26, 0 },
			RightShoulder = { 16, 0, 58 }, LeftShoulder = { 26, 0, -62 },
			RightHip = { 38, 0, 20 }, RightKnee = { -63, 0, 0 }, RightAnkle = { 29, 0, -20 },
			LeftHip = { 38, 0, -20 }, LeftKnee = { -63, 0, 0 }, LeftAnkle = { 29, 0, 20 },
		} },
		{ T = 1.05, Ease = "Spline", Pose = {
			Root = { -4, -62, -2, 0, -0.2, 0 }, Waist = { -12, 26, 3 },
			RightShoulder = { 12, 0, 52 }, LeftShoulder = { 30, 0, -66 },
			RightHip = { 36, 0, 20 }, RightKnee = { -60, 0, 0 }, RightAnkle = { 28, 0, -20 },
			LeftHip = { 36, 0, -20 }, LeftKnee = { -60, 0, 0 }, LeftAnkle = { 28, 0, 20 },
		} },
		{ T = 1.4, Ease = "Spline", Pose = RIDE },
	},
}

-- o golpe: a prancha trava, ele voa de braços para a frente, cai de barriga e escorrega (o corpo ainda anda), empurra o chão e levanta sacudindo a cabeça
Clips.SkateFall = {
	Length = 1.5,
	Priority = FALL,
	In = 0.05,
	Out = 0.25,
	HoldFrom = 0.6,
	HoldAt = 0.85,
	Keys = {
		{ T = 0, Pose = {
			Root = { -12, -40, 0, 0, 0.3, 0 }, Waist = { -14, 16, 8 }, Neck = { 20, 24, 0 },
			RightShoulder = { 40, 0, 96 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 150, 0, -46 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 6, 0, 14 }, RightKnee = { -50, 0, 0 }, RightAnkle = { 14, 0, 0 },
			LeftHip = { 40, 0, -16 }, LeftKnee = { -46, 0, 0 }, LeftAnkle = { 6, 0, 0 },
		} },
		{ T = 0.13, Ease = "Out", Pose = {
			Root = { -50, -14, 0, 0, 0.55, -0.3 }, Waist = { 8, 4, 0 }, Neck = { 34, 6, 0 },
			RightShoulder = { 168, 0, 22 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 172, 0, -20 }, LeftElbow = { 12, 0, 0 },
			RightHip = { -8, 0, 10 }, RightKnee = { -74, 0, 0 }, RightAnkle = { -20, 0, 0 },
			LeftHip = { -20, 0, -8 }, LeftKnee = { -40, 0, 0 }, LeftAnkle = { -24, 0, 0 },
		} },
		{ T = 0.3, Ease = "In", Pose = {
			Root = { -84, 0, 0, 0, -1.72, -0.5 }, Waist = { 14, 0, 0 }, Neck = { 40, 0, 0 },
			RightShoulder = { 160, 0, 30 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 160, 0, -30 }, LeftElbow = { 24, 0, 0 },
			RightHip = { -14, 0, 10 }, RightKnee = { -30, 0, 0 }, RightAnkle = { -30, 0, 0 },
			LeftHip = { -14, 0, -10 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 0.42, Ease = "Out", Pose = {
			Root = { -78, 0, 6, 0, -1.46, -0.5 }, Waist = { 4, 0, -4 }, RightKnee = { -84, 0, 0 }, LeftKnee = { -96, 0, 0 },
		} },
		{ T = 0.56, Ease = "In", Pose = {
			Root = { -86, 0, 0, 0, -1.74, -0.5 }, Waist = { 10, 0, 0 }, Neck = { 30, 0, -8 },
			RightShoulder = { 168, 0, 26 }, LeftShoulder = { 168, 0, -26 }, RightKnee = { -26, 0, 0 }, LeftKnee = { -30, 0, 0 },
		} },
		{ T = 0.85, Ease = "InOut", Pose = { Neck = { 34, 0, 10 }, RightKnee = { -44, 0, 0 }, LeftKnee = { -20, 0, 0 } } },
		-- as mãos empurram o chão, o quadril sobe e os joelhos entram embaixo dele: o pé não pode riscar embaixo do chão
		{ T = 0.94, Ease = "Out", Pose = {
			Root = { -78, 0, 0, 0, -0.95, -0.45 }, Waist = { 12, 0, 0 }, Neck = { 36, 0, 0 },
			RightShoulder = { 132, 0, 20 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { 132, 0, -20 }, LeftElbow = { 34, 0, 0 },
			RightHip = { 30, 0, 10 }, RightKnee = { -86, 0, 0 }, RightAnkle = { -30, 0, 0 },
			LeftHip = { 18, 0, -10 }, LeftKnee = { -70, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 1.04, Ease = "InOut", Pose = {
			Root = { -50, 0, 0, 0, -0.66, -0.3 }, Waist = { 6, 0, 0 }, Neck = { 30, 0, 0 },
			RightShoulder = { 92, 0, 12 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 92, 0, -12 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 84, 0, 10 }, RightKnee = { -112, 0, 0 }, RightAnkle = { 6, 0, 0 },
			LeftHip = { 48, 0, -10 }, LeftKnee = { -104, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 1.22, Ease = "InOut", Pose = {
			Root = { -18, 0, 0, 0, -0.28, -0.1 }, Waist = { -14, 0, 0 }, Neck = { 12, 26, 0 },
			RightShoulder = { 34, 0, 16 }, RightElbow = { 46, 0, 0 }, LeftShoulder = { 34, 0, -16 }, LeftElbow = { 46, 0, 0 },
			RightHip = { 66, 0, 6 }, RightKnee = { -88, 0, 0 }, RightAnkle = { 40, 0, 0 },
			LeftHip = { 26, 0, -6 }, LeftKnee = { -66, 0, 0 }, LeftAnkle = { 40, 0, 0 },
		} },
		{ T = 1.36, Ease = "InOut", Pose = { Root = { -5, 0, 0, 0, -0.06, 0 }, Neck = { 6, -24, 0 } } },
		{ T = 1.5, Ease = "Out", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 4, 0, 4 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 4, 0, -4 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- Esconderijo e bueiro (o corpo encolhe; quem leva o boneco até lá é o EscapeFX)
---------------------------------------------------------------------

-- agacha, pula e se encolhe em bola
Clips.HideJump = {
	Length = 0.55,
	Priority = FALL,
	In = 0.05,
	Out = 0.1,
	Keys = {
		{ T = 0, Pose = {
			Root = { -10, 0, 0, 0, -0.4, 0 }, Waist = { -20, 0, 0 }, Neck = { 16, 0, 0 },
			RightShoulder = { -50, 0, 12 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { -50, 0, -12 }, LeftElbow = { 20, 0, 0 },
			RightHip = { 55, 0, 2 }, RightKnee = { -85, 0, 0 }, RightAnkle = { 40, 0, 0 },
			LeftHip = { 55, 0, -2 }, LeftKnee = { -85, 0, 0 }, LeftAnkle = { 40, 0, 0 },
		} },
		{ T = 0.2, Ease = "Out", Pose = {
			Root = { -16, 0, 0, 0, 0.5, 0 }, Waist = { -6, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 152, 0, 14 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { 152, 0, -14 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 46, 0, 4 }, RightKnee = { -66, 0, 0 }, RightAnkle = { -16, 0, 0 },
			LeftHip = { 12, 0, -4 }, LeftKnee = { -52, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 0.38, Ease = "InOut", Pose = {
			Root = { -6, 0, 0, 0, 0.3, 0 }, Waist = { -26, 0, 0 }, Neck = { -10, 0, 0 },
			RightShoulder = { 74, 0, -6 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { 74, 0, 6 }, LeftElbow = { 84, 0, 0 },
			RightHip = { 104, 0, 4 }, RightKnee = { -122, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 104, 0, -4 }, LeftKnee = { -122, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.55, Ease = "In", Pose = { Root = { 0, 0, 0, 0, -0.9, 0 }, Waist = { -30, 0, 0 } } },
	},
}

-- salta para fora de braços abertos, cai agachado e fica de pé
Clips.HideOut = {
	Length = 0.75,
	Priority = FALL,
	In = 0.04,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, -0.9, 0 }, Waist = { -30, 0, 0 }, Neck = { -10, 0, 0 },
			RightShoulder = { 74, 0, -6 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { 74, 0, 6 }, LeftElbow = { 84, 0, 0 },
			RightHip = { 104, 0, 4 }, RightKnee = { -122, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 104, 0, -4 }, LeftKnee = { -122, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.2, Ease = "Out", Pose = {
			Root = { 6, 0, 0, 0, 1.1, 0 }, Waist = { 10, 0, 0 }, Neck = { 8, 0, 0 },
			RightShoulder = { 168, 0, 34 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 168, 0, -34 }, LeftElbow = { 6, 0, 0 },
			RightHip = { 18, 0, 16 }, RightKnee = { -46, 0, 0 }, RightAnkle = { -20, 0, 0 },
			LeftHip = { 8, 0, -16 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 0.42, Ease = "In", Pose = {
			Root = { -10, 0, 0, 0, -0.45, 0 }, Waist = { -22, 0, 0 }, Neck = { 16, 0, 0 },
			RightShoulder = { 30, 0, 40 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 30, 0, -40 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 60, 0, 8 }, RightKnee = { -92, 0, 0 }, RightAnkle = { 42, 0, 0 },
			LeftHip = { 60, 0, -8 }, LeftKnee = { -92, 0, 0 }, LeftAnkle = { 42, 0, 0 },
		} },
		{ T = 0.75, Ease = "InOut", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 4, 0, 4 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 4, 0, -4 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

-- pula reto no buraco: tampa o nariz com uma mão e ergue a outra enquanto desce
Clips.SewerDown = {
	Length = 0.7,
	Priority = FALL,
	In = 0.05,
	Out = 0.05,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, -0.39, 0 }, Waist = { -14, 0, 0 }, Neck = { -8, 0, 0 },
			RightShoulder = { -36, 0, 12 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { -36, 0, -12 }, LeftElbow = { 24, 0, 0 },
			RightHip = { 52, 0, 2 }, RightKnee = { -84, 0, 0 }, RightAnkle = { 40, 0, 0 },
			LeftHip = { 52, 0, -2 }, LeftKnee = { -84, 0, 0 }, LeftAnkle = { 40, 0, 0 },
		} },
		{ T = 0.22, Ease = "Out", Pose = {
			Root = { 0, 0, 0, 0, 0.9, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 84, 0, -28 }, RightElbow = { 112, 0, 0 }, LeftShoulder = { 172, 0, -8 }, LeftElbow = { 6, 0, 0 },
			RightHip = { 6, 0, -2 }, RightKnee = { -14, 0, 0 }, RightAnkle = { -30, 0, 0 },
			LeftHip = { 10, 0, 2 }, LeftKnee = { -24, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 0.7, Ease = "In", Pose = {
			Root = { 0, 0, 0, 0, -7.5, 0 },
			RightHip = { 2, 0, -2 }, RightKnee = { -4, 0, 0 }, LeftHip = { 4, 0, 2 }, LeftKnee = { -10, 0, 0 },
		} },
	},
}

-- sobe do buraco de braços para cima, cai agachado e fica de pé
Clips.SewerUp = {
	Length = 0.9,
	Priority = FALL,
	In = 0,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, -7.5, 0 }, Waist = { 0, 0, 0 }, Neck = { 14, 0, 0 },
			RightShoulder = { 172, 0, 8 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 172, 0, -8 }, LeftElbow = { 6, 0, 0 },
			RightHip = { 4, 0, -2 }, RightKnee = { -10, 0, 0 }, RightAnkle = { -30, 0, 0 },
			LeftHip = { 4, 0, 2 }, LeftKnee = { -10, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 0.34, Ease = "Out", Pose = {
			Root = { 4, 0, 0, 0, 1.5, 0 }, Waist = { 8, 0, 0 }, Neck = { 4, 0, 0 },
			RightShoulder = { 150, 0, 36 }, LeftShoulder = { 150, 0, -36 },
			RightHip = { 46, 0, 8 }, RightKnee = { -70, 0, 0 }, RightAnkle = { -10, 0, 0 },
			LeftHip = { 20, 0, -8 }, LeftKnee = { -52, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 0.58, Ease = "In", Pose = {
			Root = { -10, 0, 0, 0, -0.45, 0 }, Waist = { -22, 0, 0 }, Neck = { 16, 0, 0 },
			RightShoulder = { 30, 0, 40 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 30, 0, -40 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 60, 0, 8 }, RightKnee = { -92, 0, 0 }, RightAnkle = { 42, 0, 0 },
			LeftHip = { 60, 0, -8 }, LeftKnee = { -92, 0, 0 }, LeftAnkle = { 42, 0, 0 },
		} },
		{ T = 0.9, Ease = "InOut", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 4, 0, 4 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 4, 0, -4 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 0, 0, 1 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 0, 0, -1 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A cena de abertura (Config.Opening): o salto por cima da câmera e a espiada com a tampa do bueiro na cabeça
---------------------------------------------------------------------

-- salto de barreira com o saco nas costas: pega impulso, abre as pernas no ar com um braço para o céu e cai correndo (a altura é a do Hop)
Clips.Leap = {
	Length = 0.84,
	Priority = FALL,
	In = 0.06,
	Out = 0.12,
	Keys = {
		{ T = 0, Pose = {
			Root = { -14, 0, 0, 0, -0.35, 0 }, Waist = { -16, 0, 0 }, Neck = { 18, 0, 0 },
			RightShoulder = { 34, 0, 6 }, RightElbow = { 126, 0, 0 }, LeftShoulder = { -52, 0, -14 }, LeftElbow = { 46, 0, 0 },
			RightHip = { 62, 0, 4 }, RightKnee = { -84, 0, 0 }, RightAnkle = { 14, 0, 0 },
			LeftHip = { 8, 0, -4 }, LeftKnee = { -46, 0, 0 }, LeftAnkle = { 24, 0, 0 },
		} },
		{ T = 0.2, Ease = "Out", Pose = {
			Root = { 6, 0, 4, 0, 0, 0 }, Waist = { 4, 14, 0 }, Neck = { 6, -8, 0 },
			RightShoulder = { 40, 0, 8 }, RightElbow = { 122, 0, 0 }, LeftShoulder = { 150, 0, -26 }, LeftElbow = { 18, 0, 0 },
			RightHip = { 96, 0, 8 }, RightKnee = { -62, 0, 0 }, RightAnkle = { -8, 0, 0 },
			LeftHip = { -34, 0, -6 }, LeftKnee = { -38, 0, 0 }, LeftAnkle = { -30, 0, 0 },
		} },
		{ T = 0.44, Ease = "InOut", Pose = {
			Root = { -4, 0, 6, 0, 0.1, 0 }, Waist = { -8, 18, 0 }, Neck = { 8, -14, 0 },
			LeftShoulder = { 166, 0, -34 }, LeftElbow = { 8, 0, 0 },
			RightHip = { 88, 0, 10 }, RightKnee = { -16, 0, 0 }, RightAnkle = { 10, 0, 0 },
			LeftHip = { -52, 0, -10 }, LeftKnee = { -44, 0, 0 }, LeftAnkle = { -34, 0, 0 },
		} },
		{ T = 0.7, Ease = "InOut", Pose = {
			Root = { -12, 0, 2, 0, 0, 0 }, Waist = { -14, 6, 0 }, Neck = { 14, -6, 0 },
			LeftShoulder = { 92, 0, -30 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 44, 0, 6 }, RightKnee = { -22, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 12, 0, -6 }, LeftKnee = { -70, 0, 0 }, LeftAnkle = { -10, 0, 0 },
		} },
		{ T = 0.84, Ease = "In", Pose = {
			Root = { -16, 0, 0, 0, -0.4, 0 }, Waist = { -18, 0, 0 }, Neck = { 16, 0, 0 },
			LeftShoulder = { 26, 0, -8 }, LeftElbow = { 90, 0, 0 },
			RightHip = { 34, 0, 4 }, RightKnee = { -58, 0, 0 }, RightAnkle = { 22, 0, 0 },
			LeftHip = { 52, 0, -4 }, LeftKnee = { -92, 0, 0 }, LeftAnkle = { 10, 0, 0 },
		} },
	},
}

-- só os olhos para fora do bueiro, as mãos na beirada: olha para um lado, para o outro, leva um susto e some
Clips.SewerPeek = {
	Length = 1.4,
	Priority = FALL,
	In = 0,
	Out = 0,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, -5.6, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 100, 0, 22 }, RightElbow = { 26, 0, 0 }, RightWrist = { -40, 0, 0 },
			LeftShoulder = { 100, 0, -22 }, LeftElbow = { 26, 0, 0 }, LeftWrist = { -40, 0, 0 },
			RightHip = { 6, 0, 2 }, RightKnee = { -12, 0, 0 }, LeftHip = { 6, 0, -2 }, LeftKnee = { -12, 0, 0 },
		} },
		{ T = 0.18, Ease = "Out", Pose = { Root = { 0, 0, 0, 0, -3.7, 0 } } },
		{ T = 0.36, Ease = "InOut", Pose = { Root = { 0, 0, 0, 0, -3.75, 0 }, Waist = { 0, 14, 0 }, Neck = { 0, 44, -4 } } },
		{ T = 0.52, Ease = "Hold", Pose = { Waist = { 0, 14, 0 }, Neck = { 0, 44, -4 } } },
		{ T = 0.72, Ease = "InOut", Pose = { Root = { 0, 0, 0, 0, -3.65, 0 }, Waist = { 0, -14, 0 }, Neck = { 0, -44, 4 } } },
		{ T = 0.86, Ease = "Hold", Pose = { Root = { 0, 0, 0, 0, -3.65, 0 }, Waist = { 0, -14, 0 }, Neck = { 0, -44, 4 } } },
		{ T = 0.94, Ease = "Out", Pose = { Root = { 0, 0, 0, 0, -3.4, 0 } } },
		{ T = 1.12, Ease = "In", Pose = { Root = { 0, 0, 0, 0, -7.5, 0 }, Waist = { 0, 0, 0 }, Neck = { 14, 0, 0 } } },
		{ T = 1.4, Ease = "Hold", Pose = { Root = { 0, 0, 0, 0, -7.5, 0 } } },
	},
}

---------------------------------------------------------------------
-- A casa (HomeScene, tocados na duração do Config.Home.Scene): a chave e o empurrão do dono, e o passo agachado de quem invade, com a lanterna
---------------------------------------------------------------------

-- enfia a chave, gira o pulso, e empurra a porta pesada com a mão aberta, com o corpo indo junto
Clips.HomeKey = {
	Length = 1,
	Priority = ACTION,
	In = 0.06,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -4, 8, 0 }, Neck = { -4, -6, 0 },
			RightShoulder = { 58, 0, 4 }, RightElbow = { 52, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = { 6, 0, -8 }, LeftElbow = { 24, 0, 0 },
		} },
		{ T = 0.1, Ease = "Out", Pose = { Waist = { -8, 12, 0 }, Neck = { -8, -10, 0 }, RightShoulder = { 72, 0, -2 }, RightElbow = { 34, 0, 0 }, RightWrist = { 0, 0, -52 } } },
		{ T = 0.24, Ease = "InOut", Pose = { Waist = { -8, 6, 0 }, RightShoulder = { 72, 0, 4 }, RightElbow = { 34, 0, 0 }, RightWrist = { 0, 0, 58 } } },
		{ T = 0.36, Ease = "In", Pose = { Waist = { 2, -6, 0 }, Neck = { 0, 4, 0 }, RightShoulder = { 60, 0, 6 }, RightElbow = { 74, 0, 0 }, RightWrist = { 30, 0, 0 } } },
		{ T = 0.52, Ease = "Out", Pose = {
			Waist = { -18, 14, 0 }, Neck = { 10, -8, 0 }, RightShoulder = { 94, 0, -4 }, RightElbow = { 6, 0, 0 }, RightWrist = { 62, 0, 0 }, LeftShoulder = { -18, 0, -14 }, LeftElbow = { 40, 0, 0 },
		} },
		{ T = 0.78, Ease = "InOut", Pose = {
			Waist = { -12, 8, 0 }, Neck = { 6, -4, 0 }, RightShoulder = { 86, 0, 8 }, RightElbow = { 14, 0, 0 }, RightWrist = { 46, 0, 0 }, LeftShoulder = { -4, 0, -10 }, LeftElbow = { 34, 0, 0 },
		} },
		{ T = 1, Ease = "InOut", Pose = {
			Waist = { -4, 0, 0 }, Neck = { 2, 0, 0 }, RightShoulder = { 20, 0, 8 }, RightElbow = { 30, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = { 8, 0, -8 }, LeftElbow = { 28, 0, 0 },
		} },
	},
}

-- pé ante pé, dobrado, com a lanterna na mão direita e a esquerda aberta para se equilibrar (o corpo todo: a corrida do Roblox não aparece)
Clips.HomeSneak = {
	Length = 0.72,
	Looped = true,
	Priority = DIZZY,
	In = 0.1,
	Out = 0.16,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, -0.36, 0 }, Waist = { -30, 6, 0 }, Neck = { 32, -8, 0 },
			RightShoulder = { 74, 0, -6 }, RightElbow = { 44, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = { 34, 0, -40 }, LeftElbow = { 62, 0, 0 },
			RightHip = { 78, 0, 4 }, RightKnee = { -82, 0, 0 }, RightAnkle = { 12, 0, 0 }, LeftHip = { 18, 0, -4 }, LeftKnee = { -72, 0, 0 }, LeftAnkle = { 32, 0, 0 },
		} },
		{ T = 0.18, Ease = "InOut", Pose = {
			Root = { -8, 0, 0, 0, -0.34, 0 }, Waist = { -28, 0, 0 }, Neck = { 30, 10, 0 },
			RightHip = { 52, 0, 4 }, RightKnee = { -74, 0, 0 }, RightAnkle = { 28, 0, 0 }, LeftHip = { 60, 0, -4 }, LeftKnee = { -104, 0, 0 }, LeftAnkle = { 18, 0, 0 },
		} },
		{ T = 0.36, Ease = "InOut", Pose = {
			Root = { -8, 0, 0, 0, -0.36, 0 }, Waist = { -30, -6, 0 }, Neck = { 32, 8, 0 },
			RightShoulder = { 78, 0, -2 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 26, 0, -44 }, LeftElbow = { 66, 0, 0 },
			RightHip = { 18, 0, 4 }, RightKnee = { -72, 0, 0 }, RightAnkle = { 32, 0, 0 }, LeftHip = { 78, 0, -4 }, LeftKnee = { -82, 0, 0 }, LeftAnkle = { 12, 0, 0 },
		} },
		{ T = 0.54, Ease = "InOut", Pose = {
			Root = { -8, 0, 0, 0, -0.34, 0 }, Waist = { -28, 0, 0 }, Neck = { 30, -10, 0 },
			RightHip = { 60, 0, 4 }, RightKnee = { -104, 0, 0 }, RightAnkle = { 18, 0, 0 }, LeftHip = { 52, 0, -4 }, LeftKnee = { -74, 0, 0 }, LeftAnkle = { 28, 0, 0 },
		} },
		{ T = 0.72, Ease = "InOut", Pose = {
			Root = { -8, 0, 0, 0, -0.36, 0 }, Waist = { -30, 6, 0 }, Neck = { 32, -8, 0 },
			RightShoulder = { 74, 0, -6 }, RightElbow = { 44, 0, 0 }, LeftShoulder = { 34, 0, -40 }, LeftElbow = { 62, 0, 0 },
			RightHip = { 78, 0, 4 }, RightKnee = { -82, 0, 0 }, RightAnkle = { 12, 0, 0 }, LeftHip = { 18, 0, -4 }, LeftKnee = { -72, 0, 0 }, LeftAnkle = { 32, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- ESCAPOU!: dois socos no ar (só braços e tronco: quem escapou costuma continuar correndo)
---------------------------------------------------------------------

Clips.Escaped = {
	Length = 1.4,
	Priority = ACTION,
	In = 0.1,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -10, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 40, 0, 14 }, RightElbow = { 110, 0, 0 }, LeftShoulder = { 40, 0, -14 }, LeftElbow = { 110, 0, 0 },
		} },
		{ T = 0.22, Ease = "Out", Pose = {
			Waist = { 10, 0, 0 }, Neck = { 14, 0, 0 },
			RightShoulder = { 172, 0, 22 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 172, 0, -22 }, LeftElbow = { 6, 0, 0 },
		} },
		{ T = 0.5, Ease = "InOut", Pose = {
			Waist = { -4, 0, 6 }, Neck = { 6, 0, 4 },
			RightShoulder = { 140, 0, 26 }, RightElbow = { 74, 0, 0 }, LeftShoulder = { 140, 0, -26 }, LeftElbow = { 74, 0, 0 },
		} },
		{ T = 0.72, Ease = "Out", Pose = {
			Waist = { 10, 0, -6 }, Neck = { 14, 0, -4 },
			RightShoulder = { 174, 0, 20 }, RightElbow = { 4, 0, 0 }, LeftShoulder = { 174, 0, -20 }, LeftElbow = { 4, 0, 0 },
		} },
		{ T = 1, Ease = "InOut", Pose = {
			Waist = { 6, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { 166, 0, 24 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 166, 0, -24 }, LeftElbow = { 12, 0, 0 },
		} },
		{ T = 1.4, Ease = "InOut", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 20, 0, 6 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 20, 0, -6 }, LeftElbow = { 30, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A pose do VIP: agacha, pula girando, cai num joelho com o dedo para o céu e termina de braços cruzados, de queixo erguido
---------------------------------------------------------------------

local BOSS = {
	Root = { 4, -360, 0, 0, 0, 0 }, Waist = { 5, -10, 0 }, Neck = { 9, 10, 4 },
	-- cruzados: o ombro gira o braço para dentro, e o cotovelo dobra na frente do peito (o direito por cima)
	RightShoulder = { 34, 66, 0 }, RightElbow = { 80, 0, 0 }, LeftShoulder = { 20, -70, 0 }, LeftElbow = { 78, 0, 0 },
	RightHip = { 0, 0, 15 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, -13 },
	LeftHip = { 0, 0, -15 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 13 },
}

Clips.VipPose = {
	Length = 3.4,
	Priority = ACTION,
	In = 0.1,
	Out = 0.3,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 0, 0, 8 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 0, 0, -8 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 0, 0, 4 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 },
			LeftHip = { 0, 0, -4 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		-- o embalo
		{ T = 0.24, Ease = "InOut", Pose = {
			Root = { -10, 24, 0, 0, -0.62, 0 }, Waist = { -18, 20, 0 }, Neck = { 14, -18, 0 },
			RightShoulder = { -46, 0, 26 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { -46, 0, -26 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 62, 0, 10 }, RightKnee = { -98, 0, 0 }, RightAnkle = { 38, 0, -8 },
			LeftHip = { 62, 0, -10 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { 38, 0, 8 },
		} },
		-- no ar, a volta inteira
		{ T = 0.52, Ease = "Out", Pose = {
			Root = { 0, -190, 0, 0, 1.9, 0 }, Waist = { 0, -14, 0 }, Neck = { 4, -10, 0 },
			RightShoulder = { 74, 0, -18 }, RightElbow = { 118, 0, 0 }, LeftShoulder = { 74, 0, 18 }, LeftElbow = { 118, 0, 0 },
			RightHip = { 34, 0, 4 }, RightKnee = { -62, 0, 0 }, RightAnkle = { -16, 0, 0 },
			LeftHip = { 12, 0, -4 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { -16, 0, 0 },
		} },
		-- cai num joelho, um braço para o céu
		{ T = 0.82, Ease = "In", Pose = {
			Root = { -4, -360, 0, 0, -0.8, 0 }, Waist = { -8, 12, 0 }, Neck = { 24, -8, 0 },
			RightShoulder = { 176, 0, 10 }, RightElbow = { 0, 0, 0 }, LeftShoulder = { -34, 0, -34 }, LeftElbow = { 22, 0, 0 },
			RightHip = { 4, 0, 8 }, RightKnee = { -96, 0, 0 }, RightAnkle = { -20, 0, 0 },
			LeftHip = { 92, 0, -10 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { 8, 0, 6 },
		} },
		{ T = 1.24, Ease = "Out", Pose = {
			Root = { 0, -360, 0, 0, -0.76, 0 }, Waist = { 2, 8, 0 }, Neck = { 30, -6, 0 },
			RightShoulder = { 180, 0, 6 }, RightElbow = { 0, 0, 0 }, LeftShoulder = { -26, 0, -30 }, LeftElbow = { 18, 0, 0 },
			RightHip = { 0, 0, 8 }, RightKnee = { -92, 0, 0 }, RightAnkle = { -20, 0, 0 },
			LeftHip = { 88, 0, -10 }, LeftKnee = { -94, 0, 0 }, LeftAnkle = { 8, 0, 6 },
		} },
		-- levanta: o joelho do chão vem para a frente antes de o pé descer
		{ T = 1.46, Ease = "InOut", Pose = {
			Root = { -4, -360, 0, 0, -0.28, 0 }, RightHip = { 34, 0, 7 }, RightKnee = { -70, 0, 0 }, RightAnkle = { 20, 0, 0 },
			LeftHip = { 48, 0, -8 }, LeftKnee = { -62, 0, 0 }, LeftAnkle = { 14, 0, 4 },
		} },
		-- e cruza os braços
		{ T = 1.7, Ease = "InOut", Pose = BOSS },
		-- dois "é isso aí" com a cabeça
		{ T = 2.2, Ease = "InOut", Pose = { Neck = { -4, 10, 4 } } },
		{ T = 2.5, Ease = "InOut", Pose = { Neck = { 11, 10, 4 } } },
		{ T = 2.8, Ease = "InOut", Pose = { Neck = { -2, 10, 4 } } },
		{ T = 3.4, Ease = "InOut", Pose = BOSS },
	},
}

-- o carinho no cachorro da casa (HomeDogs): cai num joelho, esfrega a barriga dele com a mão direita e levanta
local function rub(side: number): { [string]: { number } } -- side = -1 e 1: a mão vai e volta
	return {
		Waist = { -26 + 2 * side, 10 + 5 * side, 0 }, Neck = { -10 - 3 * side, -6 - 4 * side, 5 * side },
		RightShoulder = { 58 + 9 * side, 0, -4 - 13 * side }, RightElbow = { 24 - 9 * side, 0, 0 }, RightWrist = { -14 + 8 * side, 0, 0 },
	}
end

Clips.PetDog = {
	Length = 2.8,
	Priority = ACTION,
	In = 0.12,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 0, 0, 6 }, RightElbow = { 10, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = { 0, 0, -6 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.16, Ease = "InOut", Pose = { -- o pé de trás sai do chão antes de o joelho descer
			Root = { -4, 0, 0, 0, -0.26, 0 }, Waist = { -10, 3, 0 }, RightHip = { 20, 0, 5 }, RightKnee = { -70, 0, 0 }, RightAnkle = { 6, 0, 0 },
			LeftHip = { 44, 0, -6 }, LeftKnee = { -50, 0, 0 }, LeftAnkle = { 6, 0, 3 },
		} },
		{ T = 0.34, Ease = "InOut", Pose = {
			Root = { -4, 0, 0, 0, -0.8, 0 }, Waist = { -20, 6, 0 }, Neck = { -8, -4, 0 },
			RightShoulder = { 46, 0, 4 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 34, 0, -4 }, LeftElbow = { 44, 0, 0 },
			RightHip = { 4, 0, 8 }, RightKnee = { -96, 0, 0 }, RightAnkle = { -20, 0, 0 }, LeftHip = { 92, 0, -10 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { 8, 0, 6 },
		} },
		{ T = 0.56, Ease = "InOut", Pose = rub(1) },
		{ T = 0.76, Ease = "InOut", Pose = rub(-1) },
		{ T = 0.96, Ease = "InOut", Pose = rub(1) },
		{ T = 1.16, Ease = "InOut", Pose = rub(-1) },
		{ T = 1.36, Ease = "InOut", Pose = rub(1) },
		{ T = 1.56, Ease = "InOut", Pose = rub(-1) },
		{ T = 1.76, Ease = "InOut", Pose = rub(1) },
		{ T = 1.96, Ease = "InOut", Pose = rub(-1) },
		{ T = 2.16, Ease = "InOut", Pose = {
			Root = { -4, 0, 0, 0, -0.8, 0 }, Waist = { -16, 4, 0 }, Neck = { 4, 0, 6 }, RightShoulder = { 40, 0, 6 }, RightElbow = { 34, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 34, 0, -4 }, LeftElbow = { 44, 0, 0 },
			RightHip = { 4, 0, 8 }, RightKnee = { -96, 0, 0 }, RightAnkle = { -20, 0, 0 }, LeftHip = { 92, 0, -10 }, LeftKnee = { -98, 0, 0 }, LeftAnkle = { 8, 0, 6 },
		} },
		{ T = 2.42, Ease = "InOut", Pose = { -- levanta: o joelho do chão vem para a frente antes de o pé descer
			Root = { -8, 0, 0, 0, -0.32, 0 }, Waist = { -10, 2, 0 }, RightHip = { 38, 0, 7 }, RightKnee = { -86, 0, 0 }, RightAnkle = { 24, 0, 0 },
			LeftHip = { 50, 0, -8 }, LeftKnee = { -64, 0, 0 }, LeftAnkle = { 14, 0, 4 },
		} },
		{ T = 2.8, Ease = "InOut", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 0, 0, 6 }, RightElbow = { 10, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = { 0, 0, -6 }, LeftElbow = { 10, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A conta
---------------------------------------------------------------------

-- como chegar num quadro (u de 0 a 1); "Spline" não está aqui: é a curva que passa pelos quadros sem parar neles (laços)
---------------------------------------------------------------------
-- As cenas curtas (StarterPlayerScripts/Scenes): o povo no alarme (Crowd), o boneco vivo (LiveBody) e as comemorações da entrega (Cheer)
---------------------------------------------------------------------

-- mãos para o alto, tremendo da cabeça aos joelhos: o atendente atrás do balcão
Clips.HandsUp = {
	Length = 0.44,
	Looped = true,
	Priority = ACTION,
	In = 0.16,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0.04, -0.1, 0 }, Waist = { 4, 0, 2 }, Neck = { 8, 0, -4 },
			RightShoulder = { 166, 0, 24 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 160, 0, -18 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 18, 0, -5 }, RightKnee = { -38, 0, 0 }, RightAnkle = { 20, 0, 4 }, LeftHip = { 18, 0, 5 }, LeftKnee = { -38, 0, 0 }, LeftAnkle = { 20, 0, -4 },
		} },
		{ T = 0.11, Ease = "Spline", Pose = {
			Root = { 0, 0, 0, -0.04, -0.12, 0 }, Waist = { 5, 0, -2 }, Neck = { 6, 0, 4 },
			RightShoulder = { 160, 0, 18 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 166, 0, -24 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 20, 0, 2 }, RightKnee = { -42, 0, 0 }, RightAnkle = { 22, 0, -2 }, LeftHip = { 20, 0, -2 }, LeftKnee = { -42, 0, 0 }, LeftAnkle = { 22, 0, 2 },
		} },
		{ T = 0.22, Ease = "Spline", Pose = {
			Root = { 0, 0, 0, 0.04, -0.1, 0 }, Waist = { 4, 0, 2 }, Neck = { 9, 0, -3 },
			RightShoulder = { 167, 0, 25 }, RightElbow = { 28, 0, 0 }, LeftShoulder = { 159, 0, -17 }, LeftElbow = { 42, 0, 0 },
			RightHip = { 18, 0, -5 }, RightKnee = { -38, 0, 0 }, RightAnkle = { 20, 0, 4 }, LeftHip = { 18, 0, 5 }, LeftKnee = { -38, 0, 0 }, LeftAnkle = { 20, 0, -4 },
		} },
		{ T = 0.33, Ease = "Spline", Pose = {
			Root = { 0, 0, 0, -0.04, -0.12, 0 }, Waist = { 5, 0, -2 }, Neck = { 6, 0, 4 },
			RightShoulder = { 160, 0, 18 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 166, 0, -24 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 20, 0, 2 }, RightKnee = { -42, 0, 0 }, RightAnkle = { 22, 0, -2 }, LeftHip = { 20, 0, -2 }, LeftKnee = { -42, 0, 0 }, LeftAnkle = { 22, 0, 2 },
		} },
		{ T = 0.44, Ease = "Spline", Pose = {
			Root = { 0, 0, 0, 0.04, -0.1, 0 }, Waist = { 4, 0, 2 }, Neck = { 8, 0, -4 },
			RightShoulder = { 166, 0, 24 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 160, 0, -18 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 18, 0, -5 }, RightKnee = { -38, 0, 0 }, RightAnkle = { 20, 0, 4 }, LeftHip = { 18, 0, 5 }, LeftKnee = { -38, 0, 0 }, LeftAnkle = { 20, 0, -4 },
		} },
	},
}

-- correndo de braço para cima (só o tronco: as pernas seguem com a corrida)
Clips.Panic = {
	Length = 0.5,
	Looped = true,
	Priority = ACTION,
	In = 0.12,
	Out = 0.3,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -8, 12, 4 }, Neck = { 12, -16, -6 },
			RightShoulder = { 172, 0, 12 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 138, 0, -40 }, LeftElbow = { 58, 0, 0 },
		} },
		{ T = 0.125, Ease = "Spline", Pose = {
			Waist = { -4, 0, 0 }, Neck = { 16, 0, 0 },
			RightShoulder = { 156, 0, 26 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { 156, 0, -26 }, LeftElbow = { 34, 0, 0 },
		} },
		{ T = 0.25, Ease = "Spline", Pose = {
			Waist = { -8, -12, -4 }, Neck = { 12, 16, 6 },
			RightShoulder = { 138, 0, 40 }, RightElbow = { 58, 0, 0 }, LeftShoulder = { 172, 0, -12 }, LeftElbow = { 12, 0, 0 },
		} },
		{ T = 0.375, Ease = "Spline", Pose = {
			Waist = { -4, 0, 0 }, Neck = { 16, 0, 0 },
			RightShoulder = { 156, 0, 26 }, RightElbow = { 34, 0, 0 }, LeftShoulder = { 156, 0, -26 }, LeftElbow = { 34, 0, 0 },
		} },
		{ T = 0.5, Ease = "Spline", Pose = {
			Waist = { -8, 12, 4 }, Neck = { 12, -16, -6 },
			RightShoulder = { 172, 0, 12 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 138, 0, -40 }, LeftElbow = { 58, 0, 0 },
		} },
	},
}

-- parado, contando as notas: o maço na mão esquerda, a direita passa nota por nota
Clips.CountCash = {
	Length = 0.9,
	Looped = true,
	Priority = IDLE,
	In = 0.3,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -5, 4, 0 }, Neck = { -22, 6, 2 },
			RightShoulder = { 58, 0, -34 }, RightElbow = { 34, 0, 0 }, RightWrist = { 10, 0, 0 }, LeftShoulder = { 54, 0, 32 }, LeftElbow = { 26, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 0.22, Ease = "Spline", Pose = {
			Waist = { -5, -2, 0 }, Neck = { -20, 2, 0 },
			RightShoulder = { 60, 0, -2 }, RightElbow = { 40, 0, 0 }, RightWrist = { -30, 0, 0 }, LeftShoulder = { 56, 0, 31 }, LeftElbow = { 24, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 0.45, Ease = "Spline", Pose = {
			Waist = { -5, 4, 0 }, Neck = { -22, 8, 2 },
			RightShoulder = { 58, 0, -34 }, RightElbow = { 34, 0, 0 }, RightWrist = { 10, 0, 0 }, LeftShoulder = { 54, 0, 32 }, LeftElbow = { 26, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 0.67, Ease = "Spline", Pose = {
			Waist = { -5, -2, 0 }, Neck = { -20, 2, 0 },
			RightShoulder = { 60, 0, -2 }, RightElbow = { 40, 0, 0 }, RightWrist = { -30, 0, 0 }, LeftShoulder = { 56, 0, 31 }, LeftElbow = { 24, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 0.9, Ease = "Spline", Pose = {
			Waist = { -5, 4, 0 }, Neck = { -22, 6, 2 },
			RightShoulder = { 58, 0, -34 }, RightElbow = { 34, 0, 0 }, RightWrist = { 10, 0, 0 }, LeftShoulder = { 54, 0, 32 }, LeftElbow = { 26, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
	},
}

-- joga a moeda, acompanha com a cabeça e pega (a moeda sai em 0,34 s e volta em 1,14 s: Config.LiveBody.Coin)
Clips.CoinFlip = {
	Length = 1.8,
	Priority = IDLE,
	In = 0.25,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = { Waist = { -3, -6, 0 }, Neck = { -16, -10, 0 }, RightShoulder = { 30, 0, -4 }, RightElbow = { 78, 0, 0 }, RightWrist = { 20, 0, 0 } } },
		{ T = 0.24, Ease = "InOut", Pose = { Neck = { -20, -10, 0 }, RightShoulder = { 16, 0, 0 }, RightElbow = { 66, 0, 0 }, RightWrist = { 30, 0, 0 } } },
		{ T = 0.36, Ease = "Out", Pose = { Waist = { 3, -6, 0 }, Neck = { 4, -8, 0 }, RightShoulder = { 48, 0, -4 }, RightElbow = { 96, 0, 0 }, RightWrist = { -10, 0, 0 } } },
		{ T = 0.74, Ease = "Out", Pose = { Waist = { 6, -4, 0 }, Neck = { 28, -4, 0 }, RightShoulder = { 40, 0, -4 }, RightElbow = { 84, 0, 0 }, RightWrist = { 20, 0, 0 } } },
		{ T = 1.14, Ease = "In", Pose = { Waist = { -4, -6, 0 }, Neck = { -14, -10, 0 }, RightShoulder = { 24, 0, -2 }, RightElbow = { 72, 0, 0 }, RightWrist = { 26, 0, 0 } } },
		{ T = 1.34, Ease = "Out", Pose = { Waist = { 0, -4, 0 }, Neck = { -8, -6, 6 }, RightShoulder = { 34, 0, -6 }, RightElbow = { 104, 0, 0 }, RightWrist = { 0, 0, 0 } } },
		{ T = 1.8, Ease = "InOut", Pose = { Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, RightShoulder = { 8, 0, 2 }, RightElbow = { 14, 0, 0 } } },
	},
}

-- olha para um lado; para o outro, com a mão esquerda na testa, procurando a polícia (a direita fica livre: pode estar com o taco)
Clips.LookAround = {
	Length = 2.8,
	Priority = IDLE,
	In = 0.25,
	Out = 0.3,
	Keys = {
		{ T = 0, Pose = { Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, LeftShoulder = { 6, 0, -2 }, LeftElbow = { 10, 0, 0 } } },
		{ T = 0.4, Ease = "InOut", Pose = { Waist = { -4, -20, 0 }, Neck = { 2, -50, -4 }, LeftShoulder = { 8, 0, -4 }, LeftElbow = { 16, 0, 0 } } },
		{ T = 0.95, Ease = "Linear", Pose = { Waist = { -4, -22, 0 }, Neck = { 0, -56, -4 }, LeftShoulder = { 8, 0, -4 }, LeftElbow = { 16, 0, 0 } } },
		{ T = 1.4, Ease = "InOut", Pose = { Waist = { -8, 20, 0 }, Neck = { 2, 44, 4 }, LeftShoulder = { 122, 0, -26 }, LeftElbow = { 128, 0, 0 } } },
		{ T = 2.2, Ease = "Linear", Pose = { Waist = { -8, 26, 0 }, Neck = { 4, 54, 4 }, LeftShoulder = { 124, 0, -26 }, LeftElbow = { 130, 0, 0 } } },
		{ T = 2.8, Ease = "InOut", Pose = { Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, LeftShoulder = { 6, 0, -2 }, LeftElbow = { 10, 0, 0 } } },
	},
}

-- "sumiu!": olha para o chão, abre os braços de palma para cima, a cabeça tomba e ele larga os braços
Clips.Shrug = {
	Length = 1.3,
	Priority = ACTION,
	In = 0.12,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -14, 0, 0 }, Neck = { -20, 0, 0 },
			RightShoulder = { 8, 0, 6 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 8, 0, -6 }, LeftElbow = { 14, 0, 0 },
		} },
		{ T = 0.34, Ease = "Out", Pose = {
			Waist = { 4, 0, 0 }, Neck = { 6, 0, 0 },
			RightShoulder = { 34, -46, 34 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { 34, 46, -34 }, LeftElbow = { 92, 0, 0 },
		} },
		{ T = 0.52, Ease = "InOut", Pose = {
			Waist = { 6, 0, 3 }, Neck = { 4, 0, 16 },
			RightShoulder = { 40, -56, 44 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { 40, 56, -44 }, LeftElbow = { 84, 0, 0 },
		} },
		{ T = 0.98, Ease = "Linear", Pose = {
			Waist = { 5, 0, 3 }, Neck = { 2, 14, 16 },
			RightShoulder = { 37, -54, 42 }, RightElbow = { 88, 0, 0 }, LeftShoulder = { 37, 54, -42 }, LeftElbow = { 88, 0, 0 },
		} },
		{ T = 1.3, Ease = "In", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 0, 0, 4 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 0, 0, -4 }, LeftElbow = { 8, 0, 0 },
		} },
	},
}

-- na ponta dos pés, de desenho animado: curvado, mãos penduradas na frente do peito, joelho lá em cima a cada passo
Clips.TipToe = {
	Length = 1,
	Looped = true,
	Priority = IDLE,
	In = 0.2,
	Out = 0.18,
	Keys = {
		{ T = 0, Pose = {
			Root = { -4, 0, -4, 0.08, 0.02, 0 }, Waist = { -24, 6, 2 }, Neck = { 22, -6, 0 },
			RightShoulder = { 62, 0, 4 }, RightElbow = { 112, 0, 0 }, RightWrist = { -62, 0, 0 }, LeftShoulder = { 44, 0, -4 }, LeftElbow = { 100, 0, 0 }, LeftWrist = { -50, 0, 0 },
			RightHip = { 66, 0, 2 }, RightKnee = { -92, 0, 0 }, RightAnkle = { -26, 0, 0 }, LeftHip = { 4, 0, -4 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { -22, 0, 0 },
		} },
		{ T = 0.25, Ease = "Spline", Pose = {
			Root = { -4, 0, 0, 0, -0.1, 0 }, Waist = { -26, 0, 0 }, Neck = { 24, 0, 0 },
			RightShoulder = { 54, 0, 4 }, RightElbow = { 106, 0, 0 }, RightWrist = { -56, 0, 0 }, LeftShoulder = { 54, 0, -4 }, LeftElbow = { 106, 0, 0 }, LeftWrist = { -56, 0, 0 },
			RightHip = { 38, 0, 2 }, RightKnee = { -30, 0, 0 }, RightAnkle = { -20, 0, 0 }, LeftHip = { -12, 0, -2 }, LeftKnee = { -40, 0, 0 }, LeftAnkle = { -26, 0, 0 },
		} },
		{ T = 0.5, Ease = "Spline", Pose = {
			Root = { -4, 0, 4, -0.08, 0.02, 0 }, Waist = { -24, -6, -2 }, Neck = { 22, 6, 0 },
			RightShoulder = { 44, 0, 4 }, RightElbow = { 100, 0, 0 }, RightWrist = { -50, 0, 0 }, LeftShoulder = { 62, 0, -4 }, LeftElbow = { 112, 0, 0 }, LeftWrist = { -62, 0, 0 },
			RightHip = { 4, 0, 4 }, RightKnee = { -14, 0, 0 }, RightAnkle = { -22, 0, 0 }, LeftHip = { 66, 0, -2 }, LeftKnee = { -92, 0, 0 }, LeftAnkle = { -26, 0, 0 },
		} },
		{ T = 0.75, Ease = "Spline", Pose = {
			Root = { -4, 0, 0, 0, -0.1, 0 }, Waist = { -26, 0, 0 }, Neck = { 24, 0, 0 },
			RightShoulder = { 54, 0, 4 }, RightElbow = { 106, 0, 0 }, RightWrist = { -56, 0, 0 }, LeftShoulder = { 54, 0, -4 }, LeftElbow = { 106, 0, 0 }, LeftWrist = { -56, 0, 0 },
			RightHip = { -12, 0, 2 }, RightKnee = { -40, 0, 0 }, RightAnkle = { -26, 0, 0 }, LeftHip = { 38, 0, -2 }, LeftKnee = { -30, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 1, Ease = "Spline", Pose = {
			Root = { -4, 0, -4, 0.08, 0.02, 0 }, Waist = { -24, 6, 2 }, Neck = { 22, -6, 0 },
			RightShoulder = { 62, 0, 4 }, RightElbow = { 112, 0, 0 }, RightWrist = { -62, 0, 0 }, LeftShoulder = { 44, 0, -4 }, LeftElbow = { 100, 0, 0 }, LeftWrist = { -50, 0, 0 },
			RightHip = { 66, 0, 2 }, RightKnee = { -92, 0, 0 }, RightAnkle = { -26, 0, 0 }, LeftHip = { 4, 0, -4 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { -22, 0, 0 },
		} },
	},
}

-- sem fôlego: as mãos no joelho, o corpo todo subindo e descendo
Clips.Winded = {
	Length = 1,
	Looped = true,
	Priority = IDLE,
	In = 0.3,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { -10, 0, 0, 0, -0.3, 0.2 }, Waist = { -44, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 50, 0, -10 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 50, 0, 10 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 42, 0, 13 }, RightKnee = { -62, 0, 0 }, RightAnkle = { 30, 0, -12 }, LeftHip = { 42, 0, -13 }, LeftKnee = { -62, 0, 0 }, LeftAnkle = { 30, 0, 12 },
		} },
		{ T = 0.4, Ease = "Spline", Pose = {
			Root = { -8, 0, 0, 0, -0.24, 0.2 }, Waist = { -32, 0, 0 }, Neck = { 26, 0, 0 },
			RightShoulder = { 42, 0, -10 }, RightElbow = { 2, 0, 0 }, LeftShoulder = { 42, 0, 10 }, LeftElbow = { 2, 0, 0 },
			RightHip = { 37, 0, 13 }, RightKnee = { -56, 0, 0 }, RightAnkle = { 27, 0, -8 }, LeftHip = { 37, 0, -13 }, LeftKnee = { -56, 0, 0 }, LeftAnkle = { 27, 0, 8 },
		} },
		{ T = 1, Ease = "Spline", Pose = {
			Root = { -10, 0, 0, 0, -0.3, 0.2 }, Waist = { -44, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 50, 0, -10 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 50, 0, 10 }, LeftElbow = { 12, 0, 0 },
			RightHip = { 42, 0, 13 }, RightKnee = { -62, 0, 0 }, RightAnkle = { 30, 0, -12 }, LeftHip = { 42, 0, -13 }, LeftKnee = { -62, 0, 0 }, LeftAnkle = { 30, 0, 12 },
		} },
	},
}

-- caiu de muito alto: encolhe, dá uma cambalhota para a frente e sai de pé
Clips.RollLand = {
	Length = 0.74,
	Priority = IDLE, -- um golpe no meio dela manda mais
	In = 0.04,
	Out = 0.14,
	Keys = {
		{ T = 0, Pose = {
			Root = { -16, 0, 0, 0, -0.53, 0 }, Waist = { -26, 0, 0 }, Neck = { -10, 0, 0 },
			RightShoulder = { 80, 0, 8 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 80, 0, -8 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 70, 0, 4 }, RightKnee = { -100, 0, 0 }, RightAnkle = { 40, 0, 0 }, LeftHip = { 70, 0, -4 }, LeftKnee = { -100, 0, 0 }, LeftAnkle = { 40, 0, 0 },
		} },
		{ T = 0.09, Ease = "In", Pose = {
			Root = { -58, 0, 0, 0, -0.55, 0 }, Waist = { -40, 0, 0 }, Neck = { -30, 0, 0 },
			RightShoulder = { 124, 0, 4 }, RightElbow = { 50, 0, 0 }, LeftShoulder = { 124, 0, -4 }, LeftElbow = { 50, 0, 0 },
			RightHip = { 84, 0, 4 }, RightKnee = { -104, 0, 0 }, RightAnkle = { 20, 0, 0 }, LeftHip = { 84, 0, -4 }, LeftKnee = { -104, 0, 0 }, LeftAnkle = { 20, 0, 0 },
		} },
		{ T = 0.16, Ease = "Linear", Pose = {
			Root = { -104, 0, 0, 0, 0.96, 0 }, Waist = { -50, 0, 0 }, Neck = { -42, 0, 0 },
			RightShoulder = { 118, 0, 2 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { 118, 0, -2 }, LeftElbow = { 84, 0, 0 },
			RightHip = { 104, 0, 4 }, RightKnee = { -126, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 104, 0, -4 }, LeftKnee = { -126, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.23, Ease = "Linear", Pose = {
			Root = { -150, 0, 0, 0, 0.7, 0 }, Waist = { -54, 0, 0 }, Neck = { -44, 0, 0 },
			RightShoulder = { 92, 0, 0 }, RightElbow = { 112, 0, 0 }, LeftShoulder = { 92, 0, 0 }, LeftElbow = { 112, 0, 0 },
			RightHip = { 118, 0, 4 }, RightKnee = { -136, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 118, 0, -4 }, LeftKnee = { -136, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.3, Ease = "Linear", Pose = {
			Root = { -196, 0, 0, 0, -0.67, 0 }, Waist = { -54, 0, 0 }, Neck = { -44, 0, 0 },
			RightShoulder = { 84, 0, 0 }, RightElbow = { 112, 0, 0 }, LeftShoulder = { 84, 0, 0 }, LeftElbow = { 112, 0, 0 },
			RightHip = { 120, 0, 4 }, RightKnee = { -138, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 120, 0, -4 }, LeftKnee = { -138, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 0.37, Ease = "Linear", Pose = {
			Root = { -242, 0, 0, 0, -1.53, 0 }, Waist = { -52, 0, 0 }, Neck = { -40, 0, 0 },
			RightShoulder = { 78, 0, 0 }, RightElbow = { 104, 0, 0 }, LeftShoulder = { 78, 0, 0 }, LeftElbow = { 104, 0, 0 },
			RightHip = { 118, 0, 4 }, RightKnee = { -136, 0, 0 }, RightAnkle = { 10, 0, 0 }, LeftHip = { 118, 0, -4 }, LeftKnee = { -136, 0, 0 }, LeftAnkle = { 10, 0, 0 },
		} },
		{ T = 0.44, Ease = "Linear", Pose = {
			Root = { -288, 0, 0, 0, -1.7, 0 }, Waist = { -46, 0, 0 }, Neck = { -28, 0, 0 },
			RightShoulder = { 70, 0, 4 }, RightElbow = { 86, 0, 0 }, LeftShoulder = { 70, 0, -4 }, LeftElbow = { 86, 0, 0 },
			RightHip = { 114, 0, 4 }, RightKnee = { -132, 0, 0 }, RightAnkle = { 26, 0, 0 }, LeftHip = { 114, 0, -4 }, LeftKnee = { -132, 0, 0 }, LeftAnkle = { 26, 0, 0 },
		} },
		{ T = 0.51, Ease = "Linear", Pose = {
			Root = { -334, 0, 0, 0, -1.2, 0 }, Waist = { -40, 0, 0 }, Neck = { -10, 0, 0 },
			RightShoulder = { 58, 0, 8 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 58, 0, -8 }, LeftElbow = { 60, 0, 0 },
			RightHip = { 104, 0, 5 }, RightKnee = { -126, 0, 0 }, RightAnkle = { 40, 0, 0 }, LeftHip = { 104, 0, -5 }, LeftKnee = { -126, 0, 0 }, LeftAnkle = { 40, 0, 0 },
		} },
		{ T = 0.58, Ease = "Out", Pose = {
			Root = { -370, 0, 0, 0, -0.75, 0 }, Waist = { -30, 0, 0 }, Neck = { 14, 0, 0 },
			RightShoulder = { 44, 0, 14 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 44, 0, -14 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 82, 0, 6 }, RightKnee = { -112, 0, 0 }, RightAnkle = { 44, 0, 0 }, LeftHip = { 82, 0, -6 }, LeftKnee = { -112, 0, 0 }, LeftAnkle = { 44, 0, 0 },
		} },
		{ T = 0.74, Ease = "InOut", Pose = {
			Root = { -360, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 10, 0, 6 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 10, 0, -6 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

-- entregou pouco: o soco no ar, pulando
Clips.CheerPunch = {
	Length = 1,
	Priority = ACTION,
	In = 0.08,
	Out = 0.22,
	Keys = {
		{ T = 0, Pose = {
			Root = { -10, 0, 0, 0, -0.46, 0 }, Waist = { -18, 12, 0 }, Neck = { 16, -10, 0 },
			RightShoulder = { -34, 0, 14 }, RightElbow = { 96, 0, 0 }, LeftShoulder = { 40, 0, -12 }, LeftElbow = { 84, 0, 0 },
			RightHip = { 58, 0, 5 }, RightKnee = { -88, 0, 0 }, RightAnkle = { 40, 0, 0 }, LeftHip = { 58, 0, -5 }, LeftKnee = { -88, 0, 0 }, LeftAnkle = { 40, 0, 0 },
		} },
		{ T = 0.2, Ease = "Out", Pose = {
			Root = { 6, -18, 0, 0, 1.35, 0 }, Waist = { 10, -14, 0 }, Neck = { 26, 12, 0 },
			RightShoulder = { 178, 0, 4 }, RightElbow = { 4, 0, 0 }, LeftShoulder = { -34, 0, -16 }, LeftElbow = { 84, 0, 0 },
			RightHip = { -14, 0, 4 }, RightKnee = { -24, 0, 0 }, RightAnkle = { -34, 0, 0 }, LeftHip = { 74, 0, -6 }, LeftKnee = { -104, 0, 0 }, LeftAnkle = { -20, 0, 0 },
		} },
		{ T = 0.36, Ease = "Linear", Pose = {
			Root = { 4, -20, 0, 0, 1.2, 0 }, Waist = { 12, -16, 0 }, Neck = { 28, 14, 0 },
			RightShoulder = { 180, 0, 2 }, RightElbow = { 0, 0, 0 }, LeftShoulder = { -40, 0, -20 }, LeftElbow = { 88, 0, 0 },
			RightHip = { -18, 0, 4 }, RightKnee = { -30, 0, 0 }, LeftHip = { 80, 0, -6 }, LeftKnee = { -110, 0, 0 },
		} },
		{ T = 0.54, Ease = "In", Pose = {
			Root = { -10, 0, 0, 0, -0.42, 0 }, Waist = { -12, 4, 0 }, Neck = { 14, -4, 0 },
			RightShoulder = { 96, 0, 6 }, RightElbow = { 110, 0, 0 }, LeftShoulder = { 34, 0, -12 }, LeftElbow = { 104, 0, 0 },
			RightHip = { 54, 0, 5 }, RightKnee = { -82, 0, 0 }, RightAnkle = { 38, 0, 0 }, LeftHip = { 54, 0, -5 }, LeftKnee = { -82, 0, 0 }, LeftAnkle = { 38, 0, 0 },
		} },
		{ T = 0.72, Ease = "Out", Pose = { -- "é isso!": puxa o cotovelo
			Root = { 0, 0, 0, 0, -0.08, 0 }, Waist = { -6, 10, 0 }, Neck = { 4, -8, 0 },
			RightShoulder = { 16, 0, 10 }, RightElbow = { 124, 0, 0 }, LeftShoulder = { 14, 0, -12 }, LeftElbow = { 70, 0, 0 },
			RightHip = { 18, 0, 6 }, RightKnee = { -34, 0, 0 }, RightAnkle = { 16, 0, 0 }, LeftHip = { 18, 0, -6 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { 16, 0, 0 },
		} },
		{ T = 1, Ease = "InOut", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 8, 0, 4 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 8, 0, -4 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

-- entregou bem: joga as notas para cima e fica embaixo da chuva, de braços abertos
Clips.CheerRain = {
	Length = 1.9,
	Priority = ACTION,
	In = 0.1,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, -0.34, 0 }, Waist = { -26, 0, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 30, 0, -6 }, RightElbow = { 50, 0, 0 }, LeftShoulder = { 30, 0, 6 }, LeftElbow = { 50, 0, 0 },
			RightHip = { 48, 0, 6 }, RightKnee = { -74, 0, 0 }, RightAnkle = { 34, 0, 0 }, LeftHip = { 48, 0, -6 }, LeftKnee = { -74, 0, 0 }, LeftAnkle = { 34, 0, 0 },
		} },
		{ T = 0.24, Ease = "Out", Pose = {
			Root = { 6, 0, 0, 0, 0.1, 0 }, Waist = { 14, 0, 0 }, Neck = { 30, 0, 0 },
			RightShoulder = { 172, 0, 14 }, RightElbow = { 6, 0, 0 }, LeftShoulder = { 172, 0, -14 }, LeftElbow = { 6, 0, 0 },
			RightHip = { 0, 0, 6 }, RightKnee = { -4, 0, 0 }, RightAnkle = { -28, 0, 0 }, LeftHip = { 0, 0, -6 }, LeftKnee = { -4, 0, 0 }, LeftAnkle = { -28, 0, 0 },
		} },
		{ T = 0.6, Ease = "InOut", Pose = {
			Root = { 4, 0, 6, 0.1, -0.05, 0 }, Waist = { 12, 0, 6 }, Neck = { 32, 0, -8 },
			RightShoulder = { 118, 0, 62 }, RightElbow = { 22, 0, 0 }, LeftShoulder = { 118, 0, -62 }, LeftElbow = { 22, 0, 0 },
			RightHip = { 6, 0, 0 }, RightKnee = { -14, 0, 0 }, RightAnkle = { 4, 0, 0 }, LeftHip = { 6, 0, -12 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { 4, 0, 6 },
		} },
		{ T = 1, Ease = "InOut", Pose = {
			Root = { 4, 0, -6, -0.1, -0.05, 0 }, Waist = { 12, 0, -6 }, Neck = { 32, 0, 8 },
			RightShoulder = { 124, 0, 58 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 124, 0, -58 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 6, 0, 12 }, RightKnee = { -14, 0, 0 }, RightAnkle = { 4, 0, -6 }, LeftHip = { 6, 0, 0 }, LeftKnee = { -14, 0, 0 }, LeftAnkle = { 4, 0, 0 },
		} },
		{ T = 1.4, Ease = "InOut", Pose = {
			Root = { 4, 0, 5, 0.08, -0.05, 0 }, Waist = { 10, 0, 5 }, Neck = { 28, 0, -6 },
			RightShoulder = { 118, 0, 62 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 118, 0, -62 }, LeftElbow = { 24, 0, 0 },
			RightHip = { 6, 0, 1 }, LeftHip = { 6, 0, -11 }, LeftAnkle = { 4, 0, 6 }, RightAnkle = { 4, 0, 0 },
		} },
		{ T = 1.9, Ease = "InOut", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 8, 0, 4 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 8, 0, -4 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

-- entregou muito: o escorregão de joelho de quem fez gol, de braços abertos
Clips.KneeSlide = {
	Length = 1.7,
	Priority = ACTION,
	In = 0.08,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { -12, 0, 0, 0, -0.2, 0 }, Waist = { -14, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { -40, 0, 16 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { -40, 0, -16 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 46, 0, 4 }, RightKnee = { -64, 0, 0 }, RightAnkle = { 30, 0, 0 }, LeftHip = { 30, 0, -4 }, LeftKnee = { -56, 0, 0 }, LeftAnkle = { 38, 0, 0 },
		} },
		{ T = 0.2, Ease = "In", Pose = {
			Root = { 14, 0, 0, 0, -0.84, -1 }, Waist = { 6, 0, 0 }, Neck = { 6, 0, 0 },
			RightShoulder = { 40, 0, 40 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 40, 0, -40 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 14, 0, 10 }, RightKnee = { -112, 0, 0 }, RightAnkle = { -34, 0, 0 }, LeftHip = { 14, 0, -10 }, LeftKnee = { -112, 0, 0 }, LeftAnkle = { -34, 0, 0 },
		} },
		{ T = 0.72, Ease = "Out", Pose = {
			Root = { 22, 0, 0, 0, -0.95, -3.4 }, Waist = { 16, 0, 0 }, Neck = { 22, 0, 0 },
			RightShoulder = { 128, 0, 54 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 128, 0, -54 }, LeftElbow = { 8, 0, 0 },
			RightHip = { 6, 0, 12 }, RightKnee = { -112, 0, 0 }, LeftHip = { 6, 0, -12 }, LeftKnee = { -112, 0, 0 },
		} },
		{ T = 1.12, Ease = "InOut", Pose = {
			Root = { 20, 0, 0, 0, -0.95, -3.5 }, Waist = { 14, 0, 0 }, Neck = { 26, 0, 0 },
			RightShoulder = { 140, 0, 46 }, RightElbow = { 30, 0, 0 }, LeftShoulder = { 140, 0, -46 }, LeftElbow = { 30, 0, 0 },
			RightHip = { 8, 0, 12 }, RightKnee = { -112, 0, 0 }, LeftHip = { 8, 0, -12 }, LeftKnee = { -112, 0, 0 },
		} },
		{ T = 1.42, Ease = "InOut", Pose = { -- levanta pulando para trás, para o lugar
			Root = { -6, 0, 0, 0, 0.25, -1.6 }, Waist = { -16, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { 60, 0, 20 }, RightElbow = { 40, 0, 0 }, LeftShoulder = { 60, 0, -20 }, LeftElbow = { 40, 0, 0 },
			RightHip = { 60, 0, 5 }, RightKnee = { -80, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 60, 0, -5 }, LeftKnee = { -80, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
		{ T = 1.7, Ease = "InOut", Pose = {
			Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 8, 0, 4 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 8, 0, -4 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

-- entrega de cinema: a dancinha do chinelo, rodando o chinelo no alto, a outra mão na cintura, trocando o pé
local HIP_HAND = { { -66, -32, -32 }, { 92, 0, 0 } }
Clips.ChineloDance = {
	Length = 2.6,
	Priority = ACTION,
	In = 0.12,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { 0, 0, 0, 0, -0.1, 0 }, Waist = { -6, 0, 0 }, Neck = { 4, 0, 0 },
			RightShoulder = { 60, 0, 16 }, RightElbow = { 70, 0, 0 }, RightWrist = { 0, 0, 0 }, LeftShoulder = HIP_HAND[1], LeftElbow = HIP_HAND[2],
			RightHip = { 20, 0, 6 }, RightKnee = { -38, 0, 0 }, RightAnkle = { 18, 0, 0 }, LeftHip = { 20, 0, -6 }, LeftKnee = { -38, 0, 0 }, LeftAnkle = { 18, 0, 0 },
		} },
		{ T = 0.3, Ease = "InOut", Pose = { -- o pé direito cruza na frente, o quadril vai junto
			Root = { 0, 16, 7, 0.2, -0.06, 0 }, Waist = { 0, -14, -10 }, Neck = { 8, -4, 8 },
			RightShoulder = { 166, 0, 34 }, RightElbow = { 30, 0, 0 }, RightWrist = { 24, 0, 0 },
			RightHip = { 46, 0, -10 }, RightKnee = { -50, 0, 0 }, RightAnkle = { 10, 0, 0 }, LeftHip = { 10, 0, -10 }, LeftKnee = { -22, 0, 0 }, LeftAnkle = { 12, 0, 4 },
		} },
		{ T = 0.6, Ease = "InOut", Pose = {
			Root = { 0, -16, -7, -0.2, -0.06, 0 }, Waist = { 0, 14, 10 }, Neck = { 8, 4, -8 },
			RightShoulder = { 170, 0, -4 }, RightElbow = { 20, 0, 0 }, RightWrist = { -24, 0, 0 },
			RightHip = { 10, 0, 10 }, RightKnee = { -22, 0, 0 }, RightAnkle = { 12, 0, -4 }, LeftHip = { 46, 0, 10 }, LeftKnee = { -50, 0, 0 }, LeftAnkle = { 10, 0, 0 },
		} },
		{ T = 0.9, Ease = "InOut", Pose = {
			Root = { 0, 16, 7, 0.2, -0.06, 0 }, Waist = { 0, -14, -10 }, Neck = { 8, -4, 8 },
			RightShoulder = { 166, 0, 34 }, RightElbow = { 30, 0, 0 }, RightWrist = { 24, 0, 0 },
			RightHip = { 46, 0, -10 }, RightKnee = { -50, 0, 0 }, RightAnkle = { 10, 0, 0 }, LeftHip = { 10, 0, -10 }, LeftKnee = { -22, 0, 0 }, LeftAnkle = { 12, 0, 4 },
		} },
		{ T = 1.2, Ease = "InOut", Pose = {
			Root = { 0, -16, -7, -0.2, -0.06, 0 }, Waist = { 0, 14, 10 }, Neck = { 8, 4, -8 },
			RightShoulder = { 170, 0, -4 }, RightElbow = { 20, 0, 0 }, RightWrist = { -24, 0, 0 }, LeftShoulder = HIP_HAND[1], LeftElbow = HIP_HAND[2],
			RightHip = { 10, 0, 10 }, RightKnee = { -22, 0, 0 }, RightAnkle = { 12, 0, -4 }, LeftHip = { 46, 0, 10 }, LeftKnee = { -50, 0, 0 }, LeftAnkle = { 10, 0, 0 },
		} },
		{ T = 1.44, Ease = "InOut", Pose = { -- agacha para pular
			Root = { -10, 0, 0, 0, -0.52, 0 }, Waist = { -20, 0, 0 }, Neck = { 16, 0, 0 },
			RightShoulder = { 40, 0, 20 }, RightElbow = { 80, 0, 0 }, RightWrist = { 0, 0, 0 },
			RightHip = { 60, 0, 6 }, RightKnee = { -92, 0, 0 }, RightAnkle = { 42, 0, 0 }, LeftHip = { 60, 0, -6 }, LeftKnee = { -92, 0, 0 }, LeftAnkle = { 42, 0, 0 },
		} },
		{ T = 1.7, Ease = "Out", Pose = {
			Root = { 4, -180, 0, 0, 1.5, 0 }, Waist = { 6, 0, 0 }, Neck = { 12, 0, 0 },
			RightShoulder = { 176, 0, 10 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 60, 0, -70 }, LeftElbow = { 20, 0, 0 },
			RightHip = { 36, 0, 22 }, RightKnee = { -76, 0, 0 }, RightAnkle = { -24, 0, 0 }, LeftHip = { 36, 0, -22 }, LeftKnee = { -76, 0, 0 }, LeftAnkle = { -24, 0, 0 },
		} },
		{ T = 1.96, Ease = "In", Pose = { -- cai de pernas abertas, o chinelo apontando para a frente
			Root = { -4, -360, 0, 0, -0.42, 0 }, Waist = { -8, 16, 0 }, Neck = { 8, -12, 0 },
			RightShoulder = { 96, 0, 6 }, RightElbow = { 4, 0, 0 }, LeftShoulder = HIP_HAND[1], LeftElbow = HIP_HAND[2],
			RightHip = { 42, 0, 22 }, RightKnee = { -66, 0, 0 }, RightAnkle = { 28, 0, -18 }, LeftHip = { 42, 0, -22 }, LeftKnee = { -66, 0, 0 }, LeftAnkle = { 28, 0, 18 },
		} },
		{ T = 2.3, Ease = "Out", Pose = {
			Root = { -2, -360, 0, 0, -0.34, 0 }, Waist = { -4, 18, 0 }, Neck = { 10, -14, 4 },
			RightShoulder = { 98, 0, 4 }, RightElbow = { 0, 0, 0 }, RightHip = { 36, 0, 22 }, RightKnee = { -58, 0, 0 }, RightAnkle = { 24, 0, -18 }, LeftHip = { 36, 0, -22 }, LeftKnee = { -58, 0, 0 }, LeftAnkle = { 24, 0, 18 },
		} },
		{ T = 2.6, Ease = "InOut", Pose = {
			Root = { 0, -360, 0, 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 8, 0, 4 }, RightElbow = { 14, 0, 0 }, LeftShoulder = { 8, 0, -4 }, LeftElbow = { 14, 0, 0 },
			RightHip = { 0, 0, 2 }, RightKnee = { 0, 0, 0 }, RightAnkle = { 0, 0, 0 }, LeftHip = { 0, 0, -2 }, LeftKnee = { 0, 0, 0 }, LeftAnkle = { 0, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A Roda das Frutas (StarterPlayerScripts/WheelRide): sentado na cabine e pendurado no guarda-sol
---------------------------------------------------------------------

-- largado na meia fruta: os braços abertos na beirada, os pés para cima remando um de cada vez e a cabeça passeando pela vista
Clips.WheelSit = {
	Length = 4,
	Looped = true,
	Priority = RIDING,
	In = 0.3,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { 12, 0, 0, 0, 0.4, 0.3 }, Waist = { -6, 0, 0 }, Neck = { -4, 26, 2 },
			RightShoulder = { 0, 22, 66 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 0, -22, -66 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 107, 0, 8 }, RightKnee = { -28, 0, 0 }, RightAnkle = { 4, 0, 0 }, LeftHip = { 95, 0, -8 }, LeftKnee = { -6, 0, 0 }, LeftAnkle = { 12, 0, 0 },
		} },
		{ T = 1, Ease = "Spline", Pose = {
			Root = { 12, 0, 1.5, 0, 0.42, 0.3 }, Waist = { -7, 0, 0 }, Neck = { 2, 0, 0 },
			RightHip = { 101, 0, 8 }, RightKnee = { -17, 0, 0 }, RightAnkle = { 8, 0, 0 }, LeftHip = { 101, 0, -8 }, LeftKnee = { -17, 0, 0 }, LeftAnkle = { 8, 0, 0 },
		} },
		{ T = 2, Ease = "Spline", Pose = {
			Root = { 12, 0, 0, 0, 0.4, 0.3 }, Waist = { -6, 0, 0 }, Neck = { -4, -26, -2 },
			RightHip = { 95, 0, 8 }, RightKnee = { -6, 0, 0 }, RightAnkle = { 12, 0, 0 }, LeftHip = { 107, 0, -8 }, LeftKnee = { -28, 0, 0 }, LeftAnkle = { 4, 0, 0 },
		} },
		{ T = 3, Ease = "Spline", Pose = {
			Root = { 12, 0, -1.5, 0, 0.42, 0.3 }, Waist = { -7, 0, 0 }, Neck = { 2, 0, 0 },
			RightHip = { 101, 0, 8 }, RightKnee = { -17, 0, 0 }, RightAnkle = { 8, 0, 0 }, LeftHip = { 101, 0, -8 }, LeftKnee = { -17, 0, 0 }, LeftAnkle = { 8, 0, 0 },
		} },
		{ T = 4, Ease = "Spline", Pose = {
			Root = { 12, 0, 0, 0, 0.4, 0.3 }, Waist = { -6, 0, 0 }, Neck = { -4, 26, 2 },
			RightShoulder = { 0, 22, 66 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 0, -22, -66 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 107, 0, 8 }, RightKnee = { -28, 0, 0 }, RightAnkle = { 4, 0, 0 }, LeftHip = { 95, 0, -8 }, LeftKnee = { -6, 0, 0 }, LeftAnkle = { 12, 0, 0 },
		} },
	},
}

-- as duas mãos no cabo, lá em cima (paradas: o cabo fica no Config.Wheel.Fly.Grip), e as pernas pedalando devagar no vento
Clips.ParasolFly = {
	Length = 1.4,
	Looped = true,
	Priority = RIDING,
	In = 0.2,
	Out = 0.25,
	Keys = {
		{ T = 0, Pose = {
			Root = { -8, 0, 0, 0, 0, 0 }, Waist = { -2, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { 152, 0, -34 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 152, 0, 34 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 40, 0, 5 }, RightKnee = { -34, 0, 0 }, RightAnkle = { -10, 0, 0 }, LeftHip = { -12, 0, -5 }, LeftKnee = { -50, 0, 0 }, LeftAnkle = { -22, 0, 0 },
		} },
		{ T = 0.7, Ease = "Spline", Pose = {
			Neck = { 13, 0, 0 },
			RightHip = { -12, 0, 5 }, RightKnee = { -50, 0, 0 }, RightAnkle = { -22, 0, 0 }, LeftHip = { 40, 0, -5 }, LeftKnee = { -34, 0, 0 }, LeftAnkle = { -10, 0, 0 },
		} },
		{ T = 1.4, Ease = "Spline", Pose = {
			Root = { -8, 0, 0, 0, 0, 0 }, Waist = { -2, 0, 0 }, Neck = { 10, 0, 0 },
			RightShoulder = { 152, 0, -34 }, RightElbow = { 16, 0, 0 }, LeftShoulder = { 152, 0, 34 }, LeftElbow = { 16, 0, 0 },
			RightHip = { 40, 0, 5 }, RightKnee = { -34, 0, 0 }, RightAnkle = { -10, 0, 0 }, LeftHip = { -12, 0, -5 }, LeftKnee = { -50, 0, 0 }, LeftAnkle = { -22, 0, 0 },
		} },
	},
}

---------------------------------------------------------------------
-- A vingança: entrou na casa de quem roubou ele
---------------------------------------------------------------------

-- estala os dedos: as duas mãos juntas no peito, os braços empurram para a frente (o estalo) e a cabeça vai para um lado e para o outro (mais um).
-- No fim ele abre os braços, de peito estufado. Só da cintura para cima: dá para continuar andando
Clips.Estalo = {
	Length = 1.2,
	Priority = ACTION,
	In = 0.12,
	Out = 0.2,
	Keys = {
		{ T = 0, Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 9, 65, 14 }, RightElbow = { 88, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 9, -65, -14 }, LeftElbow = { 88, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 0.28, Ease = "Out", Pose = {
			Waist = { 5, 0, 0 }, Neck = { -9, 0, 0 },
			RightShoulder = { 3, 68, 21 }, RightElbow = { 89, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 3, -68, -21 }, LeftElbow = { 89, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 0.36, Ease = "In", Pose = {
			Waist = { -7, 0, 0 }, Neck = { -4, 0, 17 },
			RightShoulder = { 64, 8, -34 }, RightElbow = { 37, 0, 0 }, RightWrist = { 24, 0, 0 },
			LeftShoulder = { 64, -8, 34 }, LeftElbow = { 37, 0, 0 }, LeftWrist = { 24, 0, 0 },
		} },
		{ T = 0.54, Ease = "InOut", Pose = { Neck = { -4, 0, 17 } } },
		{ T = 0.62, Ease = "In", Pose = {
			Waist = { -4, 0, 0 }, Neck = { -4, 0, -19 },
			RightShoulder = { 64, 5, -35 }, RightElbow = { 35, 0, 0 }, RightWrist = { 24, 0, 0 },
			LeftShoulder = { 64, -5, 35 }, LeftElbow = { 35, 0, 0 }, LeftWrist = { 24, 0, 0 },
		} },
		{ T = 0.86, Ease = "InOut", Pose = {
			Waist = { -10, 0, 0 }, Neck = { 7, 0, 0 },
			RightShoulder = { 14, 0, 20 }, RightElbow = { 44, 0, 0 }, RightWrist = { 0, 0, 0 },
			LeftShoulder = { 14, 0, -20 }, LeftElbow = { 44, 0, 0 }, LeftWrist = { 0, 0, 0 },
		} },
		{ T = 1.2, Ease = "Out", Pose = {
			Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 },
			RightShoulder = { 0, 0, 4 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 0, 0, -4 }, LeftElbow = { 20, 0, 0 },
		} },
	},
}

local EASES: { [string]: (number) -> number } = {
	Linear = function(u)
		return u
	end,
	In = function(u)
		return u * u
	end,
	Out = function(u)
		return 1 - (1 - u) * (1 - u)
	end,
	InOut = function(u)
		return u * u * (3 - 2 * u)
	end,
	Hold = function(u)
		return if u >= 1 then 1 else 0
	end,
}
BodyClips.Eases = EASES

local R6 = {
	Root = "RootJoint",
	Neck = "Neck",
	RightShoulder = "Right Shoulder",
	LeftShoulder = "Left Shoulder",
	RightHip = "Right Hip",
	LeftHip = "Left Hip",
}

function BodyClips.R6(joint: string): string?
	return R6[joint]
end

-- a pose no boneco R6 (nomes das juntas do R6). Ele não dobra cotovelo nem joelho: metade da dobra vai para o ombro e o quadril,
-- senão a mão da guarda ficaria caída e a perna agachada esticada para a frente. Sem cintura, o tronco fica reto
function BodyClips.ToR6(pose: { [string]: { number } }, out: { [string]: { number } }?): { [string]: { number } }
	local result = out or {}
	for joint, name in R6 do
		local v = pose[joint]
		if v then
			local r = result[name]
			if not r then
				r = table.create(6, 0)
				result[name] = r
			end
			for k = 1, 6 do
				r[k] = v[k]
			end
			local bend = pose[(string.gsub(string.gsub(joint, "Shoulder", "Elbow"), "Hip", "Knee"))]
			if bend and bend ~= v then
				r[1] += bend[1] / 2
			end
		end
	end
	return result
end

-- a animação de cada arma (kind = o Kind do Config.Weapons)
function BodyClips.ForWeapon(weaponId: string, kind: string?): string
	if weaponId == "Soco" then
		return "Punch"
	elseif weaponId == "Chinelo" then
		return "Throw" -- o chinelo é jogado com a mão
	end
	return if kind == "Ranged" then "Shoot" else "Melee"
end

-- cada junta vira uma linha do tempo só dela, em radianos: { [junta] = { { t, ease, v = { rx, ry, rz, px, py, pz } } } }
local function build(clip: Clip): { [string]: { Point } }
	local tracks: { [string]: { Point } } = {}
	for _, key in if clip.Make then clip.Make() else clip.Keys do
		for joint, pose in key.Pose do
			local track = tracks[joint] or {}
			tracks[joint] = track
			table.insert(track, {
				t = key.T,
				ease = key.Ease or "Linear",
				v = { math.rad(pose[1]), math.rad(pose[2]), math.rad(pose[3]), pose[4] or 0, pose[5] or 0, pose[6] or 0 },
			})
		end
	end
	-- no quadro da espera ninguém está a caminho do seguinte: junta sem pose nele repete a de antes
	local hold = clip.HoldAt
	if hold then
		for _, track in tracks do
			local at = #track + 1
			while at > 1 and track[at - 1].t > hold do
				at -= 1
			end
			local before = track[at - 1]
			if before and before.t < hold then
				table.insert(track, at, { t = hold, ease = "Linear", v = table.clone(before.v) })
			end
		end
	end
	return tracks
end

local HOLD_TURN = 0.9 -- segundos de cada vaivém da espera
local built: { [any]: { [string]: { Point } } } = {}

function BodyClips.Tracks(clip: Clip): { [string]: { Point } }
	local tracks = built[clip]
	if not tracks then
		tracks = build(clip)
		built[clip] = tracks
	end
	return tracks
end

function BodyClips.Get(name: string): Clip?
	return Clips[name]
end

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function positive(n: any): number?
	return if type(n) == "number" and n == n and n > 0 and n < math.huge then n else nil
end

-- quanto o clipe dura em segundos de relógio (math.huge = laço sem fim)
function BodyClips.Duration(clip: Clip, seconds: number?, speed: number?, looped: boolean?): number
	local want = positive(seconds)
	if want then
		return want
	end
	if if looped == nil then clip.Looped else looped then
		return math.huge
	end
	return clip.Length / (positive(speed) or 1)
end

-- `elapsed` s depois de começar: o segundo dentro do clipe, o peso (entra e sai suave) e se acabou. Com `seconds`: o laço toca na
-- velocidade dele até lá; quem tem HoldAt espera naquele quadro o tempo que sobra; os outros esticam ou encolhem por igual
function BodyClips.Cursor(clip: Clip, elapsed: number, seconds: number?, speed: number?, looped: boolean?): (number, number, boolean)
	local rate = positive(speed) or 1
	local loops = if looped == nil then clip.Looped == true else looped
	local total = BodyClips.Duration(clip, seconds, speed, looped)
	if elapsed >= total then
		return if loops then 0 else clip.Length, 0, true
	end
	elapsed = math.max(0, elapsed)
	local t
	if loops then
		t = (elapsed * rate) % clip.Length
	else
		local natural = clip.Length / rate
		local hold = clip.HoldAt
		if hold and total > natural then
			local before = hold / rate
			local extra = total - natural
			if elapsed <= before then
				t = elapsed * rate
			elseif elapsed <= before + extra then
				local from = clip.HoldFrom
				local turns = math.floor(extra / HOLD_TURN + 0.5)
				t = if from and turns > 0
					then hold - (hold - from) * (0.5 - 0.5 * math.cos(2 * math.pi * turns * (elapsed - before) / extra))
					else hold
			else
				t = (elapsed - extra) * rate
			end
		else
			t = elapsed * clip.Length / total
		end
	end
	-- numa duração bem curta, entrar e sair cabem nela
	local fit = math.min(1, total / math.max(1e-3, clip.In + clip.Out))
	local weight = 1
	if clip.In > 0 then
		weight = math.min(weight, elapsed / (clip.In * fit))
	end
	if clip.Out > 0 and total < math.huge then
		weight = math.min(weight, (total - elapsed) / (clip.Out * fit))
	end
	return math.min(t, clip.Length), smooth(weight), false
end

local function sampleTrack(track: { Point }, t: number, length: number, looped: boolean, out: { number })
	local n = #track
	local i = 1
	while i < n and track[i + 1].t <= t do
		i += 1
	end
	local a = track[i]
	local b = track[i + 1]
	if t <= a.t or not b then
		for k = 1, 6 do
			out[k] = a.v[k]
		end
		return
	end
	local span = b.t - a.t
	local u = (t - a.t) / span
	if b.ease ~= "Spline" then
		local w = (EASES[b.ease] or EASES.Linear)(u)
		for k = 1, 6 do
			out[k] = a.v[k] + (b.v[k] - a.v[k]) * w
		end
		return
	end
	-- curva de Hermite: a velocidade em cada quadro sai dos vizinhos (no laço, os vizinhos dão a volta)
	local before: Point? = track[i - 1]
	local after: Point? = track[i + 2]
	local shiftBefore, shiftAfter = 0, 0
	if looped and n > 2 then
		if not before then
			before, shiftBefore = track[n - 1], -length
		end
		if not after then
			after, shiftAfter = track[2], length
		end
	end
	local u2, u3 = u * u, u * u * u
	for k = 1, 6 do
		local pa, pb = a.v[k], b.v[k]
		local ma = if before then (pb - before.v[k]) / (b.t - (before.t + shiftBefore)) * span else pb - pa
		local mb = if after then (after.v[k] - pa) / (after.t + shiftAfter - a.t) * span else pb - pa
		out[k] = (2 * u3 - 3 * u2 + 1) * pa + (u3 - 2 * u2 + u) * ma + (3 * u2 - 2 * u3) * pb + (u3 - u2) * mb
	end
end

--[[ Os clipes calculados (ClipRig) têm todas as juntas em todos os quadros. Em tabelas, os dos seguranças e da polícia ocupavam 38 MB, e a cada quadro do jogo o
	instante era procurado uma vez por junta. Aqui cada um é um bloco só de números (todos juntos, uns 2 MB) e o instante é procurado uma vez só.
	Em cada quadro, na ordem de `names`: três giros em radianos e, na junta que sai do lugar, mais três números em studs (wide = 6) ]]
type Packed = {
	n: number, times: { number }, line: { boolean }, names: { string }, wide: { number }, row: number, data: buffer, length: number, ring: boolean,
}
local packs: { [any]: Packed } = {}
local read = buffer.readf32

local function pack(clip: Clip): Packed?
	local rows: { { t: number, line: boolean, pose: { [string]: { number } } } } = {}
	for _, key in clip.Keys do
		local ease = key.Ease or "Linear"
		if ease ~= "Spline" and ease ~= "Linear" then
			return nil
		end
		table.insert(rows, { t = key.T, line = ease == "Linear", pose = key.Pose })
	end
	if #rows == 0 then
		return nil
	end
	local hold = clip.HoldAt
	if hold then -- o quadro da espera, como no build
		local at = #rows + 1
		while at > 1 and rows[at - 1].t > hold do
			at -= 1
		end
		local before = rows[at - 1]
		if before and before.t < hold then
			table.insert(rows, at, { t = hold, line = true, pose = before.pose })
		end
	end
	local names: { string } = {}
	for joint in rows[1].pose do
		table.insert(names, joint)
	end
	table.sort(names)
	local wide: { number }, row = table.create(#names, 3), 0
	for _, r in rows do
		local count = 0
		for _ in r.pose do
			count += 1
		end
		if count ~= #names then
			return nil -- junta que só aparece em alguns quadros: continua em tabelas
		end
		for j, joint in names do
			local v = r.pose[joint]
			if not v then
				return nil
			elseif (v[4] or 0) ~= 0 or (v[5] or 0) ~= 0 or (v[6] or 0) ~= 0 then
				wide[j] = 6
			end
		end
	end
	for _, w in wide do
		row += w * 4
	end
	local data, at = buffer.create(row * #rows), 0
	local times: { number }, line: { boolean } = {}, {}
	for i, r in rows do
		times[i], line[i] = r.t, r.line
		for j, joint in names do
			local v = r.pose[joint]
			for k = 1, wide[j] do
				buffer.writef32(data, at, if k <= 3 then math.rad(v[k]) else v[k] or 0)
				at += 4
			end
		end
	end
	return { n = #rows, times = times, line = line, names = names, wide = wide, row = row, data = data, length = clip.Length, ring = clip.Looped == true and #rows > 2 }
end

-- a mesma conta do sampleTrack (Linear e a curva de Hermite), escrita como quanto cada quadro pesa: o de trás (w0), os dois em volta do instante e o da frente (w3)
local function samplePack(p: Packed, t: number, pose: { [string]: { number } })
	local times, n, row, data = p.times, p.n, p.row, p.data
	local i, hi = 1, n
	while i < hi do
		local mid = (i + hi + 1) // 2
		if times[mid] <= t then
			i = mid
		else
			hi = mid - 1
		end
	end
	local a = (i - 1) * row
	local b, before, after = a, a, a
	local wa, wb, w0, w3 = 1, 0, 0, 0
	local ta = times[i]
	if i < n and t > ta then
		local tb = times[i + 1]
		local span = tb - ta
		local u = (t - ta) / span
		b = a + row
		if p.line[i + 1] then
			wa, wb = 1 - u, u
		else
			local u2, u3 = u * u, u * u * u
			local ka, kb = u3 - 2 * u2 + u, u3 - u2 -- quanto pesa a velocidade em cada ponta
			wb = 3 * u2 - 2 * u3
			wa = 1 - wb
			if i > 1 or p.ring then
				ka *= span / (tb - (if i > 1 then times[i - 1] else times[n - 1] - p.length))
				before = (if i > 1 then i - 2 else n - 2) * row
				w0 -= ka
			else
				wa -= ka
			end
			wb += ka
			if i + 2 <= n or p.ring then
				kb *= span / ((if i + 2 <= n then times[i + 2] else times[2] + p.length) - ta)
				after = (if i + 2 <= n then i + 1 else 1) * row
				w3 += kb
			else
				wb += kb
			end
			wa -= kb
		end
	end
	local wide = p.wide
	for j, name in p.names do
		local v = pose[name]
		if not v then
			v = table.create(6, 0)
			pose[name] = v
		end
		v[1] = read(data, a) * wa + read(data, b) * wb + read(data, before) * w0 + read(data, after) * w3
		v[2] = read(data, a + 4) * wa + read(data, b + 4) * wb + read(data, before + 4) * w0 + read(data, after + 4) * w3
		v[3] = read(data, a + 8) * wa + read(data, b + 8) * wb + read(data, before + 8) * w0 + read(data, after + 8) * w3
		a, b, before, after = a + 12, b + 12, before + 12, after + 12
		if wide[j] == 3 then
			v[4], v[5], v[6] = 0, 0, 0
		else
			v[4] = read(data, a) * wa + read(data, b) * wb + read(data, before) * w0 + read(data, after) * w3
			v[5] = read(data, a + 4) * wa + read(data, b + 4) * wb + read(data, before + 4) * w0 + read(data, after + 4) * w3
			v[6] = read(data, a + 8) * wa + read(data, b + 8) * wb + read(data, before + 8) * w0 + read(data, after + 8) * w3
			a, b, before, after = a + 12, b + 12, before + 12, after + 12
		end
	end
end

function BodyClips.Pack(clip: Clip)
	if packs[clip] then
		return
	end
	if clip.Make then
		clip.Keys, clip.Make = clip.Make(), nil
	end
	local p = pack(clip)
	if p then
		packs[clip], built[clip] = p, nil
		(clip :: any).Keys = nil
	else
		BodyClips.Tracks(clip)
	end
end

-- a pose no segundo `t` do clipe. `out` (opcional) é a tabela da última vez, reaproveitada para não criar lixo a cada quadro
function BodyClips.Sample(clip: Clip, t: number, out: { [string]: { number } }?): { [string]: { number } }
	local pose = out or {}
	local packed = packs[clip]
	if packed then
		samplePack(packed, t, pose)
		return pose
	end
	for joint, track in BodyClips.Tracks(clip) do
		local v = pose[joint]
		if not v then
			v = table.create(6, 0)
			pose[joint] = v
		end
		sampleTrack(track, t, clip.Length, clip.Looped == true, v)
	end
	return pose
end

return BodyClips
