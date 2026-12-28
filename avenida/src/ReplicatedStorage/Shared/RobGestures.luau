--[[
	RobGestures: o gesto de quem está com o dedo no botão, em dados: um para cada tipo de lugar (o ActionKey do ProximityPrompt; nas vitrines, a
	raridade) e um de sempre para o lugar que ninguém previu. O formato é o do Shared/RobActs (leia lá: Keys, Beats) e a conta de cada instante é o
	Shared/RobPose; quem toca é o RobHands. Puro.
	A diferença para as cenas do RobActs: o gesto é feito NO LUGAR (Stay). Ninguém fica preso, não há câmera, e andando ele continua só com o tronco
	e os braços. Por isso o quadro C aqui não é o do caixa: é o PONTO DA COISA em que as mãos encostam, na frente da pessoa. -Z = para o lado dela (a
	mão direita fica do lado -X), +Y para cima, em studs. z 0 = encostou; z maior que 0 = a mão entrou nela. Mark não existe: o pé é sempre "Home".
	O que um gesto tem a mais:
	  Reach   a distância do ponto até o meio do corpo; High = a altura (do chão) em que as mãos trabalham bem: coisa mais baixa, ele agacha
	  Face    { x, y, z, dentro? } em MEIOS LADOS da peça do botão: o ponto fica sempre ali (o meio da porta do cofre), e não no lugar mais perto da
	          pessoa; o maior dos três (o 1 ou o -1) diz de que lado da peça ele fica. dentro = a pessoa fica do outro lado dele (o botão flutua na frente)
	  Box     { x, y, z }: o tamanho da coisa, quando o botão mora numa pecinha (o vidro da vitrine, a porta do banco)
	  Fill    { de, até }: o saco cresce com o progresso do segurar
	  Spin    { x, y, nome }: uma peça do cofre que gira com a mão direita, em volta deste ponto (a roda)
	  Cheer   false = sem soquinho: quando completa, outra coisa começa daqui (a porta do cofre abre, uma tela entra)
	  Proof   true = só comemora se o malote apareceu mesmo nas costas dele
	A câmera do jogo fica ATRÁS da pessoa: o que as mãos fazem na frente do peito ninguém vê. Por isso os gestos abrem os cotovelos, trabalham do lado do
	corpo ou acima do ombro, e o tronco e a cabeça contam a história (a orelha na porta, a olhada para os dois lados, o tranco para trás).
	Partes: Enter (as mãos chegam), Work e WorkB (o serviço, que se repete), Last (a última, que acaba quando o botão completa), Grab (deu certo: um
	soquinho) e Leave. A Enter, a Work e a WorkB acabam todas na mesma pose: é ela que emenda uma na outra.
	  • RobGestures.For(chave?, raridade?) -> gesto (nunca nil)
	  • RobGestures.Touch(gesto, caixa, tamanho, pessoa, olhar) -> (ponto, para que lado fica a pessoa)      no mundo, na horizontal
	  • RobGestures.Layout(gesto, onde) -> (o quadro C no mundo, o corpo nesse quadro, o quanto agacha, o quanto a cintura vira)
	  • RobGestures.Clip   o desenho para o boneco antigo (R6), que não dobra o cotovelo
]]

local RobGestures = {}

local FLAT = Vector3.new(1, 0, 1)
local TWIST = math.rad(70) -- o quanto a cintura vira sozinha, de quem está andando
local LOW = 1.75 -- o quanto dá para agachar (studs do boneco de tamanho 1)

---------------------------------------------------------------------
-- O que se repete
---------------------------------------------------------------------

local REST_R, REST_L = { "B", 1.45, -1.05, -0.3 }, { "B", -1.45, -1.05, -0.3 }

-- deu certo: o braço sobe, o cotovelo desce com força ("é isso!") e volta. left = o que a outra mão faz
local function yes(left: { any }?): any
	return {
		Length = 0.62,
		Keys = {
			{ T = 0.13, Ease = "Out", Waist = { 8, -16, 0 }, Neck = { 12, 10, 0 }, R = { "B", 1.3, 1.7, -0.55 }, L = left or { "B", -1.15, -0.55, -0.75 } },
			{ T = 0.27, Ease = "Slam", Waist = { -10, 14, 0 }, Neck = { -6, -8, 0 }, R = { "B", 0.95, -0.2, -1.05 } },
			{ T = 0.42, Ease = "Back", Waist = { -4, 8, 0 }, Neck = { 6, -4, 0 }, R = { "B", 1.0, 0.0, -1.0 } },
			{ T = 0.62, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = REST_R, L = REST_L },
		},
	}
end

local LEAVE = { Length = 0.02, Keys = {} }

-- o mesmo ponto, um pouco para lá
local function off(v: { any }, x: number, y: number, z: number): { any }
	local c = table.clone(v)
	c[2] += x
	c[3] += y
	c[4] += z
	return c
end

local function join(...: { any }): { any }
	local out = {}
	for _, list in { ... } do
		for _, key in list do
			table.insert(out, key)
		end
	end
	return out
end

-- QUASE! O corpo treme de `from` a `to`, cada vez mais, sem as mãos largarem a coisa. pose = { Waist, Neck, R, L } de onde ele está
local function shiver(from: number, to: number, pose: any, power: number): { any }
	local keys, n = {}, math.max(2, math.floor((to - from) / 0.055 + 0.5))
	for i = 1, n do
		local k = power * (0.35 + 0.65 * i / n) * (if i % 2 == 0 then 1 else -1)
		keys[i] = {
			T = from + (to - from) * i / n, Ease = "Linear",
			Waist = { pose.Waist[1] + 1.5 * k, pose.Waist[2] + 2 * k, pose.Waist[3] + 5 * k }, Neck = { pose.Neck[1], pose.Neck[2], pose.Neck[3] - 7 * k },
			R = off(pose.R, 0.05 * k, 0.06 * k, 0), L = off(pose.L, -0.05 * k, 0.06 * k, 0),
		}
	end
	return keys
end

local Acts: { [string]: any } = {}
RobGestures.Acts = Acts

---------------------------------------------------------------------
-- O gesto de sempre: as duas mãos mexendo na coisa, uma de cada vez, e uma olhada para os lados
---------------------------------------------------------------------

Acts.Mexe = {
	Reach = 1.45,
	High = 3.35,
	Enter = {
		Length = 0.16,
		Keys = { { T = 0.16, Ease = "Out", Waist = { -16, -10, 0 }, Neck = { 6, 8, 0 }, R = { "C", -0.5, -0.3, -0.5 }, L = { "C", 0.32, 0.35, 0.02 } } },
	},
	Work = {
		Length = 0.6,
		Keys = {
			{ T = 0.3, Ease = "InOut", Waist = { -18, 14, 4 }, Neck = { 8, -10, 0 }, R = { "C", -0.32, 0.35, 0.02 }, L = { "C", 0.5, -0.3, -0.5 } },
			{ T = 0.6, Ease = "InOut", Waist = { -16, -10, 0 }, Neck = { 6, 8, 0 }, R = { "C", -0.5, -0.3, -0.5 }, L = { "C", 0.32, 0.35, 0.02 } },
		},
	},
	WorkB = { -- alguém viu?
		Length = 0.6,
		Keys = {
			{ T = 0.18, Ease = "Out", Waist = { -8, 18, 0 }, Neck = { 0, 52, 0 }, R = { "C", -0.35, 0.1, 0.02 }, L = { "C", 0.5, 0.0, 0.02 } },
			{ T = 0.4, Ease = "InOut", Waist = { -8, -18, 0 }, Neck = { 0, -52, 0 } },
			{ T = 0.6, Ease = "InOut", Waist = { -16, -10, 0 }, Neck = { 6, 8, 0 }, R = { "C", -0.5, -0.3, -0.5 }, L = { "C", 0.32, 0.35, 0.02 } },
		},
		Beats = { { 0.3, "Sweat", 0.5 } },
	},
	Last = { -- agarra com as duas e puxa
		Length = 0.3,
		Keys = {
			{ T = 0.12, Ease = "Out", Waist = { -20, 0, 0 }, Neck = { 8, 0, 0 }, R = { "C", -0.4, 0.05, 0.05 }, L = { "C", 0.4, 0.05, 0.05 } },
			{ T = 0.3, Ease = "Slam", Root = { 8, 0, 0, 0, -0.05, 0.15 }, Waist = { 14, 0, 0 }, Neck = { -4, 0, 0 }, R = { "B", 0.55, -0.35, -1.1 }, L = { "B", -0.55, -0.35, -1.1 } },
		},
	},
	Grab = yes(),
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- A caixa registradora: a mão esquerda segura o saco aberto e a direita vai e volta da gaveta; o saco vai enchendo
---------------------------------------------------------------------

Acts.Caixa = {
	Reach = 1.6,
	High = 3.5,
	Proof = true,
	Cash = { -0.15, -0.05, -0.1 },
	Bag = { 0.95, -1.1, -1, 180 },
	Fill = { 0.42, 0.95 },
	Sounds = { Pull = { { "Notas", 0.3, 1.5 } }, Drop = {} }, -- (o tchaching de cada quarto é do RobberyFX)
	Enter = { -- tira o saco e abre
		Length = 0.24,
		Keys = {
			{ T = 0.1, Ease = "Out", Bag = 0.5 },
			{ T = 0.24, Ease = "Back", Waist = { -8, -12, 0 }, Neck = { -6, 12, 0 }, R = { "B", -0.45, -0.45, -1.1 }, L = { "B", -1.0, -0.72, -0.95 }, Bag = 1, BagAt = { "L", 0, 0, 0 } },
		},
	},
	Work = {
		Length = 0.8,
		Keys = {
			{ T = 0.2, Ease = "Out", Root = { -4, 0, 0, 0, 0, -0.15 }, Waist = { -22, 22, 0 }, Neck = { 12, -18, 0 }, R = { "D", -0.1, 0.28, -0.1 } },
			{ T = 0.32, Ease = "In", Waist = { -26, 24, 0 }, Neck = { 16, -20, 0 }, R = { "D", 0, -0.12, 0.25 } },
			{ T = 0.56, Ease = "InOut", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -8, -8, 0 }, Neck = { -8, 14, 0 }, R = { "B", -0.5, -0.2, -1.1, 0.5 } },
			{ T = 0.66, Ease = "In", Waist = { -12, -14, 0 }, R = { "B", -0.62, -0.78, -1.05 }, L = { "B", -1.0, -0.8, -0.95 } },
			{ T = 0.8, Ease = "Back", Waist = { -8, -12, 0 }, Neck = { -6, 12, 0 }, R = { "B", -0.45, -0.45, -1.1 }, L = { "B", -1.0, -0.72, -0.95 } },
		},
		Beats = { { 0.33, "Pull", 1 }, { 0.66, "Drop", 0.5 } },
	},
	WorkB = { -- de olho na porta: a mão trabalha sozinha
		Length = 0.8,
		Keys = {
			{ T = 0.2, Ease = "Out", Root = { -4, 0, 0, 0, 0, -0.15 }, Waist = { -18, 22, 0 }, Neck = { 0, 48, 6 }, R = { "D", 0.15, 0.28, -0.1 } },
			{ T = 0.32, Ease = "In", R = { "D", 0.1, -0.12, 0.25 } },
			{ T = 0.56, Ease = "InOut", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -6, -12, 0 }, Neck = { 0, -56, -6 }, R = { "B", -0.5, -0.2, -1.1, 0.5 } },
			{ T = 0.66, Ease = "In", R = { "B", -0.62, -0.78, -1.05 }, L = { "B", -1.0, -0.8, -0.95 } },
			{ T = 0.8, Ease = "Back", Waist = { -8, -12, 0 }, Neck = { -6, 12, 0 }, R = { "B", -0.45, -0.45, -1.1 }, L = { "B", -1.0, -0.72, -0.95 } },
		},
		Beats = { { 0.33, "Pull", 1 }, { 0.5, "Sweat", 0.5 }, { 0.66, "Drop", 0.5 } },
	},
	Last = { -- a raspada: o braço inteiro na gaveta, e o saco vai para o ombro
		Length = 0.56,
		Keys = {
			{ T = 0.16, Ease = "Out", Root = { -8, 0, 0, 0, -0.05, -0.25 }, Waist = { -28, 26, 0 }, Neck = { 20, -20, 0 }, R = { "D", -0.25, 0.1, 0.3 } },
			{ T = 0.28, Ease = "InOut", R = { "D", 0.4, 0.0, 0.3 } },
			{ T = 0.42, Ease = "InOut", Root = { 0, 0, 0, 0, 0, 0 }, Waist = { -8, -14, 0 }, Neck = { -4, 12, 0 }, R = { "B", -0.6, -0.6, -1.05, 0.4 }, L = { "B", -1.0, -0.75, -0.95 } },
			{ T = 0.56, Ease = "Back", Waist = { 6, 16, 0 }, Neck = { 0, -10, 0 }, R = { "B", 1.1, -0.2, -0.9 }, L = { "B", -1.15, 0.95, -0.1 }, BagAt = { "L", 0, 0, 0.55 } },
		},
		Beats = { { 0.28, "Pull", 1.6 }, { 0.43, "Drop", 0.6 } },
	},
	Grab = {
		Length = 0.62,
		Keys = {
			{ T = 0.13, Ease = "Out", Waist = { 8, -16, 0 }, Neck = { 12, 10, 0 }, R = { "B", 1.3, 1.7, -0.55 }, L = { "B", -1.15, 0.95, -0.1 }, BagAt = { "L", 0, 0, 0.55 } },
			{ T = 0.27, Ease = "Slam", Waist = { -10, 14, 0 }, Neck = { -6, -8, 0 }, R = { "B", 0.95, -0.2, -1.05 }, Bag = 1 },
			{ T = 0.42, Ease = "Back", Waist = { -4, 8, 0 }, Neck = { 6, -4, 0 }, R = { "B", 1.0, 0.0, -1.0 }, Bag = 0.05 },
			{ T = 0.62, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = REST_R, L = REST_L, Bag = 0 },
		},
	},
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- O cofre da casa dos outros (3 s): o estetoscópio na porta e a mão na roda; os números vão aparecendo; alguém viu?; e a puxada com o corpo inteiro
---------------------------------------------------------------------

local WHEEL = { -1.37, 0.1 } -- o meio da roda do cofre grande, contado do meio da porta
-- a mão na roda: 0 = em cima; as voltas vão para o lado da mão direita
local function rim(turns: number, z: number?): { any }
	local a = 2 * math.pi * turns
	return { "C", WHEEL[1] - 0.62 * math.sin(a), WHEEL[2] + 0.62 * math.cos(a), z or -0.3 }
end

do
	local wide = { RF = { "M", 0.72, 0, 0.4 }, LF = { "M", -0.68, 0, -0.35 } }
	local ear, disc = { "C", 1.75, 0.75, -0.62 }, { "C", 1.75, 0.75, -0.4, 0, 180, 0, 1.6 }
	local hung = { "B", 0.05, -0.35, -0.95, 60, 180, 0, 1.6 } -- pendurado no pescoço
	local base = { Root = { -6, 6, 0, -0.2, 0, -0.1 }, Waist = { -12, 12, 8 }, Neck = { 2, 12, 18 } }
	local pull = { Waist = { -2, -20, 0 }, Neck = { -4, 10, 0 }, R = rim(0.1), L = rim(0.64) }
	Acts.Cofre = {
		Reach = 1.6,
		High = 3.6,
		Face = { 0, 0, 1 },
		Spin = { WHEEL[1], WHEEL[2], "Wheel" },
		Cheer = false,
		Prop = "GazuaEstetoscopio",
		Lines = { -- as borrachas do aparelho: de cada orelha até a rodela na porta
			{ From = { "N", -0.64, 0, 0 }, To = { "P", 0, 0, 0.4 }, Thick = 0.17, Color = { 55, 198, 168 }, Sag = 0.3 },
			{ From = { "N", 0.64, 0, 0 }, To = { "P", 0, 0, 0.4 }, Thick = 0.17, Color = { 55, 198, 168 }, Sag = 0.45 },
		},
		Sounds = { Heart = { { "Gaveta", 0.22, 1.9 } }, Key = { { "Decoder", 0.4, 1.5 } } },
		Enter = {
			Length = 0.42,
			Keys = {
				{ T = 0.02, Ease = "Hold", Prop = { "B", -0.3, 0, -1.3, 0, 180, 0, 1.6 }, Line = 1 },
				{ T = 0.15, Ease = "Out", Root = { -4, 0, 0, 0, -0.15, 0 }, Waist = { -6, -10, 0 }, Neck = { 4, 0, 0 }, R = { "B", 1.35, 0.2, -0.9 }, L = { "B", -1.1, 0.5, -1.0 }, Prop = { "B", -1.1, 0.55, -1.3, 0, 180, 0, 1.6 }, RF = wide.RF, LF = wide.LF },
				{ T = 0.28, Ease = "Slam", Root = base.Root, Waist = base.Waist, Neck = { 2, 8, 6 }, L = ear, Prop = disc },
				{ T = 0.42, Ease = "Back", Neck = base.Neck, R = rim(0) },
			},
			Beats = { { 0.28, "Heart" } },
		},
		Work = { -- uma volta inteira da roda, com o ombro junto; o ouvido acha o número
			Length = 0.72,
			Keys = {
				{ T = 0.15, Ease = "Linear", Root = { -7, 0, -4, -0.1, -0.05, -0.1 }, Waist = { -12, 2, -2 }, R = rim(0.25) },
				{ T = 0.3, Ease = "Linear", Root = { -9, -4, -7, 0.05, -0.2, -0.1 }, Waist = { -14, -4, -8 }, Neck = { 4, 14, 14 }, R = rim(0.5) },
				{ T = 0.45, Ease = "Linear", Root = { -7, 2, 0, -0.1, -0.1, -0.1 }, Waist = { -13, 4, 2 }, R = rim(0.75) },
				{ T = 0.58, Ease = "Linear", Root = base.Root, Waist = base.Waist, Neck = { 2, 12, 26 }, R = rim(1) },
				{ T = 0.64, Ease = "Out", Neck = { -8, 14, 20 } }, -- achou!
				{ T = 0.72, Ease = "InOut", Neck = base.Neck, R = rim(1), L = ear, Prop = disc },
			},
			Beats = { { 0.14, "Heart" }, { 0.29, "Heart" }, { 0.44, "Heart" }, { 0.6, "Key", 1, { 0.75, 1.3, -0.5 } } },
		},
		WorkB = { -- congela: alguém vem vindo?
			Length = 0.72,
			Keys = {
				{ T = 0.14, Ease = "Out", Root = { 0, -6, 0, -0.1, -0.35, 0 }, Waist = { -2, -22, 0 }, Neck = { 0, -68, 0 }, R = rim(1.06) },
				{ T = 0.3, Ease = "InOut", Neck = { 0, -72, 0 }, Waist = { -2, -24, 0 } },
				{ T = 0.46, Ease = "InOut", Root = { 0, 8, 0, -0.1, -0.35, 0 }, Waist = { -2, 20, 0 }, Neck = { 0, 66, 0 } },
				{ T = 0.58, Ease = "InOut", Neck = { 0, 70, 0 } },
				{ T = 0.72, Ease = "InOut", Root = base.Root, Waist = base.Waist, Neck = base.Neck, R = rim(1), L = ear, Prop = disc },
			},
			Beats = { { 0.12, "Sweat", 0.8 }, { 0.42, "Sweat", 0.8 } },
		},
		Last = { -- larga o estetoscópio, as duas mãos na roda, treme... e puxa
			Length = 0.76,
			Keys = join({
				{ T = 0.16, Ease = "Out", Root = { 4, -12, 0, 0.35, -0.2, -0.05 }, Waist = pull.Waist, Neck = pull.Neck, R = pull.R, L = pull.L, Prop = hung, Line = 1 },
			}, shiver(0.16, 0.56, pull, 1.1), {
				{ T = 0.3, Ease = "InOut", LF = { "M", -0.45, 0, -0.2 }, RF = { "M", 0.75, 1.75, -1.3, 65 } }, -- o pé na porta, para fazer força
				{ T = 0.57, Ease = "Linear", Root = { 8, -12, 0, 0.35, -0.3, -0.15 } },
				{ T = 0.76, Ease = "Slam", Root = { 24, -8, 0, 0.35, -0.35, -0.7 }, Waist = { 6, -12, 0 }, Neck = { -20, 6, 0 }, R = pull.R, L = pull.L },
			}),
			Beats = { { 0.2, "Sweat", 0.8 }, { 0.3, "Heart" }, { 0.42, "Sweat", 1 }, { 0.5, "Heart" } },
		},
		Grab = LEAVE,
		Leave = LEAVE,
	}

	-- o meu cofre (0,5 s): esse eu sei abrir. As duas mãos na roda, meia volta com gosto e a porta vem
	Acts.MeuCofre = {
		Reach = 1.6,
		High = 3.6,
		Face = { 0, 0, 1 },
		Spin = { WHEEL[1], WHEEL[2], "Wheel" },
		Cheer = false,
		Sounds = { Heart = { { "Gaveta", 0.25, 1.7 } } },
		Enter = {
			Length = 0.18,
			Keys = { { T = 0.18, Ease = "Out", Root = { -6, -8, 4, 0.6, 0, -0.25 }, Waist = { -10, -10, 8 }, Neck = { 2, 8, 0 }, R = rim(-0.08), L = rim(0.5), RF = wide.RF, LF = wide.LF } },
		},
		Last = {
			Length = 0.32,
			Keys = {
				{ T = 0.08, Ease = "In", Root = { -8, -8, -3, 0.65, -0.1, -0.25 }, Waist = { -12, -14, -2 }, R = rim(0.14), L = rim(0.72) },
				{ T = 0.16, Ease = "Linear", Root = { -8, -8, -8, 0.7, -0.25, -0.25 }, Waist = { -14, -18, -10 }, R = rim(0.34), L = rim(0.92) },
				{ T = 0.22, Ease = "Out", R = rim(0.46), L = rim(1.04) },
				{ T = 0.32, Ease = "Slam", Root = { 16, -6, 0, 0.6, -0.2, -0.5 }, Waist = { 4, -4, 0 }, Neck = { -10, 6, 0 }, R = rim(0.46), L = rim(1.04) },
			},
			Beats = { { 0.04, "Heart" }, { 0.16, "Heart" } },
		},
		Grab = LEAVE,
		Leave = LEAVE,
	}
end

---------------------------------------------------------------------
-- O portão com decodificador (1 s): tira o aparelho das costas, gruda na porta, digita que nem doido e dá um tapa no botão grande
---------------------------------------------------------------------

do
	local stuck = { "C", -0.62, 0.95, -0.27, 0, 0, 6, 1.2 }
	local side = { "C", 0.12, 0.75, -0.42 } -- a esquerda segura o aparelho pela beirada
	Acts.Decodificador = {
		Reach = 1.6,
		High = 3.5,
		Face = { 0, 0, 1 },
		Cheer = false,
		Prop = "DecodComum",
		Sounds = { Key = { { "Decoder", 0.3, 1.7 } } },
		Enter = {
			Length = 0.28,
			Keys = {
				{ T = 0.02, Ease = "Hold", Prop = { "B", 1.1, -0.4, 0.5, 0, 0, 90, 0.7 } },
				{ T = 0.12, Ease = "Out", Root = { 0, -6, 0 }, Waist = { 2, -26, 0 }, Neck = { 0, 20, 0 }, R = { "B", 1.5, 0.5, -0.4 }, L = { "B", -1.1, -0.2, -0.9 }, Prop = { "B", 1.5, 0.9, -0.5, 0, 0, 20, 1.1 } },
				{ T = 0.24, Ease = "Slam", Root = { -8, 4, 0, 0, -0.1, -0.15 }, Waist = { -14, 6, 0 }, Neck = { 6, -6, 0 }, R = { "C", -0.6, 0.6, -0.5 }, L = side, Prop = stuck },
				{ T = 0.28, Ease = "Out", Root = { -5, 2, 0, 0, 0, -0.1 }, Waist = { -10, -4, 0 }, Neck = { 2, -8, 0 }, R = { "C", -0.95, 0.75, -0.85 } },
			},
			Beats = { { 0.24, "Plug", 1, { -0.62, 0.95, -0.5 } } },
		},
		Work = {
			Length = 0.44,
			Keys = {
				{ T = 0.05, Ease = "Slam", Waist = { -11, -2, 3 }, R = { "C", -0.95, 0.7, -0.53 } },
				{ T = 0.11, Ease = "Out", R = { "C", -0.6, 0.75, -0.8 } },
				{ T = 0.16, Ease = "Slam", Waist = { -11, -6, -3 }, Neck = { 6, -10, -5 }, R = { "C", -0.5, 0.45, -0.53 } },
				{ T = 0.22, Ease = "Out", R = { "C", -0.8, 0.9, -0.8 } },
				{ T = 0.27, Ease = "Slam", Waist = { -11, -2, 3 }, Neck = { 6, -6, 5 }, R = { "C", -0.8, 0.95, -0.53 } },
				{ T = 0.33, Ease = "Out", R = { "C", -0.6, 0.6, -0.8 } },
				{ T = 0.38, Ease = "Slam", Waist = { -11, -6, -3 }, R = { "C", -0.6, 0.4, -0.53 } },
				{ T = 0.44, Ease = "Out", Waist = { -10, -4, 0 }, Neck = { 2, -8, 0 }, R = { "C", -0.95, 0.75, -0.85 }, L = side, Prop = stuck },
			},
			Beats = { { 0.05, "Key", 1, { -1.3, 1.6, -0.6 } }, { 0.16, "Key", 1, { -0.3, 1.8, -0.6 } }, { 0.27, "Key", 1, { -1.0, 1.7, -0.6 } }, { 0.38, "Key", 1, { -0.5, 1.6, -0.6 } } },
		},
		Last = {
			Length = 0.28,
			Keys = {
				{ T = 0.12, Ease = "Out", Root = { 5, -6, -4, 0, 0.2, 0.1 }, Waist = { 8, -16, -6 }, Neck = { 0, 10, 0 }, R = { "B", 1.3, 2.35, -0.25 } },
				{ T = 0.21, Ease = "Slam", Root = { -10, 2, 0, 0, -0.2, -0.15 }, Waist = { -16, 2, 0 }, Neck = { 8, -4, 0 }, R = { "C", -0.7, 0.8, -0.55 }, Prop = { "C", -0.62, 0.88, -0.27, 0, 0, -5, 1.2 } },
				{ T = 0.28, Ease = "Back", Root = { -4, 0, 0 }, Waist = { -8, 0, 0 }, R = { "C", -0.7, 0.8, -0.6 }, Prop = stuck },
			},
			Beats = { { 0.21, "Click", 1, { -0.62, 1.2, -0.7 } }, { 0.21, "Spark", 1.1, { -0.62, 1.2, -0.6 } } },
		},
		Grab = LEAVE,
		Leave = LEAVE,
	}
end

---------------------------------------------------------------------
-- O malote no chão (0,5 s): agacha, agarra pelos lados, dá um tranco; e, se veio mesmo, joga nas costas com um pulinho
---------------------------------------------------------------------

Acts.Malote = {
	Reach = 1.35,
	High = 3.1,
	Proof = true,
	Bag = { 0, 0, 0, 0 },
	Sounds = { Drop = { { "Hit_Chinelo", 0.7, 0.7 } }, Hop = { { "Throw", 0.5, 1.1 } } },
	Enter = {
		Length = 0.18,
		Keys = {
			{ T = 0.18, Ease = "Out", Root = { -12, 0, 0, 0, -0.1, -0.05 }, Waist = { -24, 0, 0 }, Neck = { 16, 0, 0 }, R = { "C", -0.78, -0.35, 0.3 }, L = { "C", 0.78, -0.35, 0.3 }, RF = { "M", 0.75, 0, 0.15 }, LF = { "M", -0.75, 0, 0.15 } },
		},
	},
	Last = {
		Length = 0.32,
		Keys = {
			{ T = 0.07, Ease = "Out", Root = { -4, 0, 5, 0, 0.15, 0.05 }, Waist = { -16, 0, 5 }, Neck = { 6, 0, 10 } },
			{ T = 0.14, Ease = "In", Root = { -13, 0, -4, 0, -0.15, -0.05 }, Waist = { -26, 0, -5 }, Neck = { 16, 0, -10 } },
			{ T = 0.32, Ease = "Slam", Root = { 4, 0, 0, 0, 0.3, 0.1 }, Waist = { -8, 0, 0 }, Neck = { 2, 0, 0 }, R = { "C", -0.78, -0.1, 0.25 }, L = { "C", 0.78, -0.1, 0.25 } },
		},
		Beats = { { 0.05, "Sweat", 0.5 } },
	},
	Grab = {
		Length = 0.66,
		Keys = {
			{ T = 0, Bag = 1, BagAt = { "C", 0, -1.6, 0.3 } },
			{ T = 0.14, Ease = "Out", Root = { 0, -10, 0, 0, 0.35, 0 }, Waist = { 4, -22, 0 }, Neck = { 0, 14, 0 }, R = { "B", 1.55, 0.2, -1.0 }, L = { "B", 0.35, 0.35, -1.35 }, BagAt = { "B", 1.0, -0.6, -1.35, 0, 0, -10 } },
			{ T = 0.3, Ease = "InOut", Root = { 0, 8, 0, 0, 0.75, 0 }, Waist = { -6, 14, 0 }, Neck = { 6, -10, 0 }, R = { "B", 1.25, 1.75, -0.3 }, L = { "B", -1.1, 0.3, -0.8 }, BagAt = { "B", 0.95, 1.2, 0.1, 40, 0, -30 }, RF = { "M", 0.5, 0.5, 0 }, LF = { "M", -0.5, 0.5, 0 } },
			{ T = 0.42, Ease = "In", Root = { -10, 0, 0, 0, -0.35, 0 }, Waist = { -14, 0, 0 }, Neck = { 12, 0, 0 }, R = { "B", 0.75, 0.5, -0.75 }, L = { "B", -0.75, 0.5, -0.75 }, BagAt = { "B", 0, -0.95, 1.0 }, RF = { "M", 0.55, 0, 0 }, LF = { "M", -0.55, 0, 0 } },
			{ T = 0.52, Ease = "Out", Root = { 2, 0, 0, 0, 0.1, 0 }, Waist = { 2, 0, 0 }, Neck = { 6, 0, 0 }, Bag = 1 },
			{ T = 0.53, Ease = "Hold", Bag = 0 },
			{ T = 0.66, Ease = "InOut", Root = { 0, 0, 0 }, Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = REST_R, L = REST_L },
		},
		Beats = { { 0.14, "Hop", 0.7 }, { 0.42, "Drop", 0.8 } },
	},
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- O Museu (1 s): na ponta dos pés, as mãos em volta da relíquia, os dedos coçando... pegou
---------------------------------------------------------------------

Acts.Reliquia = {
	Reach = 1.75,
	High = 5.2,
	Cheer = false,
	Enter = {
		Length = 0.3,
		Keys = {
			{ T = 0.14, Ease = "Out", Root = { -6, 0, 0, 0, -0.4, 0 }, Waist = { -10, 0, 0 }, Neck = { 0, -30, 0 }, R = { "B", 1.5, 0.7, -0.7 }, L = { "B", -1.5, 0.7, -0.7 } },
			{ T = 0.3, Ease = "Back", Root = { -4, 0, 0, 0, 0.3, -0.15 }, Waist = { -6, 0, 0 }, Neck = { 12, 0, 0 }, R = { "C", -1.05, 0.15, 0.1 }, L = { "C", 1.05, 0.15, 0.1 }, RF = { "M", 0.45, 0.3, 0.1, -32 }, LF = { "M", -0.45, 0.3, 0.1, -32 } },
		},
	},
	Work = {
		Length = 0.42,
		Keys = {
			{ T = 0.07, Ease = "InOut", R = { "C", -0.85, 0.4, 0.1 }, L = { "C", 1.1, -0.05, 0.1 }, Waist = { -6, 5, 4 }, Neck = { 12, 0, 10 } },
			{ T = 0.14, Ease = "InOut", R = { "C", -1.1, -0.05, 0.1 }, L = { "C", 0.85, 0.4, 0.1 }, Waist = { -6, -5, -4 }, Neck = { 12, 0, -10 } },
			{ T = 0.21, Ease = "InOut", R = { "C", -0.85, 0.4, 0.1 }, L = { "C", 1.1, -0.05, 0.1 }, Waist = { -6, 5, 4 }, Neck = { 12, 0, 10 } },
			{ T = 0.28, Ease = "InOut", R = { "C", -1.1, -0.05, 0.1 }, L = { "C", 0.85, 0.4, 0.1 }, Waist = { -6, -5, -4 }, Neck = { 12, 0, -10 } },
			{ T = 0.42, Ease = "InOut", Waist = { -6, 0, 0 }, Neck = { 12, 0, 0 }, R = { "C", -1.05, 0.15, 0.1 }, L = { "C", 1.05, 0.15, 0.1 } },
		},
		Beats = { { 0.1, "Sweat", 0.9 } },
	},
	Last = {
		Length = 0.28,
		Keys = {
			{ T = 0.14, Ease = "Slam", Root = { -8, 0, 0, 0, 0.35, -0.3 }, R = { "C", -0.5, 0.1, 0.3 }, L = { "C", 0.5, 0.1, 0.3 } },
			{ T = 0.28, Ease = "Back", Root = { 6, 0, 0, 0, -0.1, 0.1 }, Waist = { 6, 0, 0 }, Neck = { 4, 0, 0 }, R = { "B", 0.45, 0.35, -1.15 }, L = { "B", -0.45, 0.35, -1.15 }, RF = { "M", 0.5, 0, 0 }, LF = { "M", -0.5, 0, 0 } },
		},
	},
	Grab = LEAVE,
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- A porta do Banco (1,2 s): o maçarico na porta redonda, faísca para todo lado e a cara virada para não queimar a sobrancelha
---------------------------------------------------------------------

do
	-- a boca do bico fica encostada na porta (com Tip, o ponto é o dela e a direção vai dela para a mão)
	local function burn(x: number, y: number): { any }
		return { "C", -0.95 + x, 0.4 + y, -0.1, -0.2, -0.16, -0.97, 90 }
	end
	local lit = burn(0, 0)
	Acts.Macarico = {
		Reach = 3,
		High = 3.6,
		Box = { 1, 1, 4.8 },
		Face = { 0, 0, 1, true },
		Cheer = false,
		Model = "Macarico",
		Tip = { 0, 2.0, -0.53 },
		Sounds = { Spark = { { "Smoke", 0.35, 1.5 } }, Burst = { { "Hit_TacoAluminio", 0.8, 0.55 } } },
		Enter = {
			Length = 0.32,
			Keys = {
				{ T = 0.02, Ease = "Hold", Tool = { "B", 1.4, 1.2, -1.1, 0, -0.8, 0.6, 90 } },
				{ T = 0.14, Ease = "Out", Root = { 0, -6, 0 }, Waist = { 4, -20, 0 }, Neck = { 0, 18, 0 }, Tool = { "B", 1.4, 2.3, -1.2, 0, -0.8, 0.6, 90 }, R = { "T", 0, 0, 0 }, L = { "B", -1.1, 0, -0.9 }, RF = { "M", 0.8, 0, 0.5 }, LF = { "M", -0.6, 0, -0.5 } },
				{ T = 0.32, Ease = "Slam", Root = { -8, 0, 0, 0, -0.3, -0.1 }, Waist = { -8, -8, 0 }, Neck = { 0, 38, 10 }, Tool = lit, R = { "T", 0, 0, 0 }, L = { "B", -0.75, 1.9, -0.75 } },
			},
			Beats = { { 0.31, "Spark", 1.2, { -0.95, 0.35, -0.2 } } },
		},
		Work = {
			Length = 0.48,
			Keys = {
				{ T = 0.12, Ease = "InOut", Waist = { -9, -4, 3 }, Neck = { 0, 44, 6 }, Tool = burn(0.25, 0.3) },
				{ T = 0.24, Ease = "InOut", Waist = { -8, 0, 0 }, Neck = { 0, 34, 14 }, Tool = burn(0.5, 0), L = { "B", -0.85, 2.0, -0.7 } },
				{ T = 0.36, Ease = "InOut", Waist = { -10, -4, -3 }, Neck = { 0, 42, 6 }, Tool = burn(0.25, -0.3) },
				{ T = 0.48, Ease = "InOut", Waist = { -8, -8, 0 }, Neck = { 0, 38, 10 }, Tool = lit, R = { "T", 0, 0, 0 }, L = { "B", -0.75, 1.9, -0.75 } },
			},
			Beats = { { 0.02, "Spark", 1, { -0.9, 0.45, -0.2 } }, { 0.12, "Spark", 1, { -0.7, 0.65, -0.2 } }, { 0.2, "Sweat", 0.8 }, { 0.24, "Spark", 1, { -0.45, 0.35, -0.2 } }, { 0.36, "Spark", 1, { -0.7, 0.05, -0.2 } }, { 0.46, "Spark", 1, { -0.95, 0.3, -0.2 } } },
		},
		Last = { -- levanta o maçarico... e pé na porta
			Length = 0.4,
			Keys = {
				{ T = 0.17, Ease = "Out", Root = { 6, -8, 0, 0, -0.1, 0.2 }, Waist = { 4, -14, 0 }, Neck = { 0, 16, 0 }, Tool = { "B", 1.45, 2.2, -1.2, 0, -0.75, 0.66, 90 }, R = { "T", 0, 0, 0 }, L = { "B", -1.5, 0.2, -0.6 }, RF = { "M", 0.45, 1.3, -0.5, 20 }, LF = { "M", -0.4, 0, 0 } },
				{ T = 0.29, Ease = "Slam", Root = { 22, 0, 0, 0, -0.15, -0.75 }, Waist = { 2, 0, 0 }, Neck = { -12, 0, 0 }, Tool = { "B", 1.45, 2.0, -1.4, 0, -0.62, 0.78, 90 }, L = { "B", -1.75, 0.5, 0.1 }, RF = { "M", 0.35, 2.3, -2.75, 70 } },
				{ T = 0.4, Ease = "Back", Root = { 14, 0, 0, 0, -0.1, -0.6 }, RF = { "M", 0.4, 2.0, -2.5, 65 } },
			},
			Beats = { { 0.29, "Hit", 0.6, { 0.2, -1.1, -0.2 } } },
		},
		Grab = LEAVE,
		Leave = LEAVE,
	}
end

---------------------------------------------------------------------
-- Os rápidos: o presente (abraça), a senha do dia (cutuca) e a roda-gigante (chama a cabine)
---------------------------------------------------------------------

Acts.Presente = {
	Reach = 1.4,
	High = 3.2,
	Cheer = false,
	Enter = {
		Length = 0.2,
		Keys = { { T = 0.2, Ease = "Out", Root = { -8, 0, 0, 0, -0.15, -0.1 }, Waist = { -14, 0, 0 }, Neck = { 8, 0, 0 }, R = { "C", -1.05, 0.2, -0.1 }, L = { "C", 1.05, 0.2, -0.1 } } },
	},
	Last = {
		Length = 0.3,
		Keys = {
			{ T = 0.1, Ease = "In", Root = { -8, 0, 0, 0, -0.15, -0.4 }, R = { "C", -0.5, 0, 0.1 }, L = { "C", 0.5, 0, 0.1 } },
			{ T = 0.3, Ease = "Back", Root = { 6, 0, 8, 0, 0.25, 0.05 }, Waist = { 8, 0, 8 }, Neck = { 0, 0, -20 }, R = { "B", -0.25, 0.1, -1.1 }, L = { "B", 0.25, -0.2, -1.05 } },
		},
	},
	Grab = LEAVE,
	Leave = LEAVE,
}

Acts.Senha = {
	Reach = 1.5,
	High = 3.6,
	Cheer = false,
	Sounds = { Key = { { "Decoder", 0.3, 1.7 } } },
	Enter = {
		Length = 0.1,
		Keys = { { T = 0.1, Ease = "Out", Root = { -6, 0, 0 }, Waist = { -10, 16, 0 }, Neck = { 6, -14, 8 }, R = { "C", -0.35, 0.3, -0.45 }, L = { "B", -1.35, -0.75, 0.25 } } },
	},
	Last = {
		Length = 0.2,
		Keys = {
			{ T = 0.05, Ease = "Slam", R = { "C", -0.35, 0.2, 0 } },
			{ T = 0.11, Ease = "Out", R = { "C", -0.1, 0.35, -0.4 }, Neck = { 6, -14, -4 } },
			{ T = 0.16, Ease = "Slam", R = { "C", -0.05, 0.1, 0 } },
			{ T = 0.2, Ease = "Out", R = { "C", -0.1, 0.2, -0.2 } },
		},
		Beats = { { 0.05, "Key", 1, { -0.4, 0.5, -0.3 } }, { 0.16, "Key", 1, { 0, 0.5, -0.3 } } },
	},
	Grab = LEAVE,
	Leave = LEAVE,
}

Acts.Chama = {
	Reach = 1.6,
	High = 3.3,
	Cheer = false,
	Enter = {
		Length = 0.13,
		Keys = { { T = 0.13, Ease = "Out", Root = { 2, 0, 4, 0, 0.15, 0 }, Waist = { 4, 0, 6 }, Neck = { 12, 0, -6 }, R = { "B", 1.05, 2.25, -0.2 }, L = { "B", -1.55, 0.6, -0.3 } } },
	},
	Work = {
		Length = 0.3,
		Keys = {
			{ T = 0.15, Ease = "InOut", Waist = { 4, 0, -10 }, R = { "B", 1.95, 1.9, -0.2 } },
			{ T = 0.3, Ease = "InOut", Waist = { 4, 0, 6 }, R = { "B", 1.05, 2.25, -0.2 } },
		},
	},
	Last = {
		Length = 0.22,
		Keys = {
			{ T = 0.11, Ease = "InOut", Root = { 0, 0, -4, 0, 0.35, 0 }, Waist = { 4, 0, -12 }, R = { "B", 1.95, 1.9, -0.2 } },
			{ T = 0.22, Ease = "InOut", Root = { 0, 0, 2, 0, 0, 0 }, Waist = { 4, 0, 8 }, R = { "B", 1.05, 2.25, -0.2 } },
		},
	},
	Grab = LEAVE,
	Leave = LEAVE,
}

---------------------------------------------------------------------
-- A vitrine de quem não está vendo a cena dela (andando, no ar, ou enquanto ela não abre): um jeito por raridade
---------------------------------------------------------------------

local GLASS = { 3.8, 3, 3.8 } -- a peça do botão é um pontinho no tampo: este é o tamanho do vidro

do -- Comum: as duas mãos espalmadas no vidro, empurrando para cima
	local flat = { Root = { -5, 0, 0, 0, -0.25, -0.05 }, Waist = { -10, 0, 0 }, Neck = { 6, 0, 0 }, R = { "C", -0.95, 0.1, 0 }, L = { "C", 0.95, 0.1, 0 } }
	Acts.VidroComum = {
		Reach = 1.6, High = 4.3, Box = GLASS, Proof = true,
		Enter = { Length = 0.16, Keys = { { T = 0.16, Ease = "Out", Root = flat.Root, Waist = flat.Waist, Neck = flat.Neck, R = flat.R, L = flat.L } } },
		Work = {
			Length = 0.62,
			Keys = {
				{ T = 0.24, Ease = "InOut", Root = { -2, 0, 5, 0, 0.2, -0.1 }, Waist = { -4, 0, 5 }, Neck = { 12, 0, 8 }, R = { "C", -0.95, 0.75, 0 }, L = { "C", 0.95, 0.65, 0 } },
				{ T = 0.36, Ease = "InOut", Root = { -2, 0, -5, 0, 0.2, -0.1 }, Waist = { -4, 0, -5 }, Neck = { 12, 0, -8 }, R = { "C", -0.95, 0.65, 0 }, L = { "C", 0.95, 0.75, 0 } },
				{ T = 0.62, Ease = "In", Root = flat.Root, Waist = flat.Waist, Neck = flat.Neck, R = flat.R, L = flat.L },
			},
			Beats = { { 0.24, "Sweat", 0.6 } },
		},
		WorkB = {
			Length = 0.62,
			Keys = {
				{ T = 0.16, Ease = "Out", Waist = { -6, 18, 0 }, Neck = { 0, 56, 0 } },
				{ T = 0.42, Ease = "InOut", Waist = { -6, -18, 0 }, Neck = { 0, -56, 0 } },
				{ T = 0.62, Ease = "InOut", Root = flat.Root, Waist = flat.Waist, Neck = flat.Neck, R = flat.R, L = flat.L },
			},
			Beats = { { 0.3, "Sweat", 0.5 } },
		},
		Last = {
			Length = 0.4,
			Keys = join(shiver(0, 0.26, flat, 1), { { T = 0.4, Ease = "Slam", Root = { 6, 0, 0, 0, 0.1, 0.2 }, Waist = { 8, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 0.55, 0.2, -1.15 }, L = { "B", -0.55, 0.2, -1.15 } } }),
		},
		Grab = yes(), Leave = LEAVE,
	}
end

do -- Raro: a gazua na beirada do vidro, a orelha colada e a outra mão pedindo silêncio ao mundo
	local pick = { "C", -0.6, -0.1, -0.05, -0.3, -0.25, -0.9, 0 } -- (com Tip, o ponto é a ponta dela e a direção vai da ponta para a mão)
	local base = { Root = { -7, 0, 0, 0, -0.35, -0.1 }, Waist = { -12, -10, 6 }, Neck = { 2, 24, 22 }, L = { "C", 1.05, 0.55, 0 } }
	Acts.VidroRaro = {
		Reach = 1.6, High = 4.2, Box = GLASS, Proof = true,
		Model = "GazuaFerro",
		Tip = { 0, 0.95, -0.05 },
		Sounds = { Spark = { { "Hit_PeDeCabra", 0.25, 2 } } },
		Enter = { Length = 0.2, Keys = {
			{ T = 0.02, Ease = "Hold", Tool = { "B", 1.2, 0.9, -1.3, 0, -0.9, 0.4, 0 } },
			{ T = 0.2, Ease = "Out", Root = base.Root, Waist = base.Waist, Neck = base.Neck, Tool = pick, R = { "T", 0, 0, 0 }, L = base.L },
		} },
		Work = {
			Length = 0.6,
			Keys = {
				{ T = 0.12, Ease = "InOut", Tool = { "C", -0.6, -0.1, -0.05, -0.55, 0.05, -0.85, 40 }, Waist = { -12, -6, 8 } },
				{ T = 0.24, Ease = "InOut", Tool = { "C", -0.6, -0.1, -0.05, -0.1, -0.55, -0.85, -40 }, Waist = { -12, -14, 4 } },
				{ T = 0.36, Ease = "InOut", Tool = { "C", -0.6, -0.1, -0.05, -0.55, 0.05, -0.85, 40 }, Waist = { -12, -6, 8 } },
				{ T = 0.48, Ease = "InOut", Tool = { "C", -0.6, -0.1, -0.05, -0.1, -0.55, -0.85, -40 }, Waist = { -12, -14, 4 } },
				{ T = 0.6, Ease = "InOut", Root = base.Root, Waist = base.Waist, Neck = base.Neck, Tool = pick, R = { "T", 0, 0, 0 }, L = base.L },
			},
			Beats = { { 0.24, "Spark", 0.5, { -0.6, -0.1, -0.15 } }, { 0.48, "Spark", 0.6, { -0.6, -0.1, -0.15 } } },
		},
		WorkB = {
			Length = 0.6,
			Keys = {
				{ T = 0.16, Ease = "Out", Waist = { -6, 14, 0 }, Neck = { 0, 60, 0 } },
				{ T = 0.4, Ease = "InOut", Waist = { -6, -18, 0 }, Neck = { 0, -58, 0 } },
				{ T = 0.6, Ease = "InOut", Root = base.Root, Waist = base.Waist, Neck = base.Neck, Tool = pick, R = { "T", 0, 0, 0 }, L = base.L },
			},
			Beats = { { 0.3, "Sweat", 0.6 } },
		},
		Last = {
			Length = 0.36,
			Keys = {
				{ T = 0.16, Ease = "In", Tool = { "C", -0.6, -0.1, -0.05, -0.75, 0.3, -0.7, 80 }, Waist = { -12, 4, 10 }, Neck = { 8, 10, 10 } },
				{ T = 0.17, Ease = "Hold", Tool = false },
				{ T = 0.36, Ease = "Back", Root = { 4, 0, 0, 0, 0.1, 0.1 }, Waist = { 6, 0, 0 }, Neck = { 0, 0, 0 }, R = { "B", 0.55, 0.2, -1.15 }, L = { "B", -0.55, 0.2, -1.15 } },
			},
			Beats = { { 0.16, "Spark", 1, { -0.6, -0.1, -0.15 } } },
		},
		Grab = yes(), Leave = LEAVE,
	}
end

do -- Épico: a ventosa no vidro e força, força, FORÇA
	local cup = { "C", 0, 0.1, 0, -90, 0, 0, 0.9 }
	local hold = { Waist = { -4, 0, 0 }, Neck = { 0, 0, 0 }, R = { "C", -0.42, 0.1, -0.85 }, L = { "C", 0.42, 0.1, -0.85 } }
	Acts.VidroEpico = {
		Reach = 2.1, High = 4.1, Box = GLASS, Proof = true,
		Prop = "Ventosa",
		Sounds = { Hit = { { "Hit_Chinelo", 0.8, 0.7 } } },
		Enter = { Length = 0.24, Keys = {
			{ T = 0.02, Ease = "Hold", Prop = { "B", 0.9, 0.2, -1.3, -90, 0, 0, 0.9 } },
			{ T = 0.1, Ease = "Out", Waist = { 6, -20, 0 }, R = { "B", 0.9, 0.6, -0.9 }, L = { "B", 0, 0.5, -1.2 }, Prop = { "B", 0.6, 0.7, -1.5, -90, 0, 0, 0.9 } },
			{ T = 0.18, Ease = "Slam", Root = { -10, 0, 0, 0, -0.2, -0.3 }, Waist = { -14, 0, 0 }, R = hold.R, L = hold.L, Prop = cup },
			{ T = 0.24, Ease = "Out", Root = { 4, 0, 0, 0, -0.3, 0.1 }, Waist = hold.Waist, Neck = hold.Neck, RF = { "M", 0.8, 0, 0.3 }, LF = { "M", -0.8, 0, -0.3 } },
		}, Beats = { { 0.18, "Hit", 0.3, { 0, 0.1, -0.1 } } } },
		Work = { -- puxa para trás com o corpo, solta, puxa de novo
			Length = 0.64,
			Keys = {
				{ T = 0.3, Ease = "InOut", Root = { 20, 0, 5, 0, -0.45, -0.25 }, Waist = { 4, 0, 5 }, Neck = { -14, 0, 12 } },
				{ T = 0.44, Ease = "InOut", Root = { 20, 0, -5, 0, -0.45, -0.25 }, Waist = { 4, 0, -5 }, Neck = { -14, 0, -12 } },
				{ T = 0.64, Ease = "InOut", Root = { 4, 0, 0, 0, -0.3, 0.1 }, Waist = hold.Waist, Neck = hold.Neck, R = hold.R, L = hold.L, Prop = cup },
			},
			Beats = { { 0.25, "Sweat", 0.9 } },
		},
		WorkB = {
			Length = 0.64,
			Keys = {
				{ T = 0.16, Ease = "Out", Neck = { 0, 60, 0 }, Waist = { 0, 16, 0 } },
				{ T = 0.42, Ease = "InOut", Neck = { 0, -60, 0 }, Waist = { 0, -16, 0 } },
				{ T = 0.64, Ease = "InOut", Root = { 4, 0, 0, 0, -0.3, 0.1 }, Waist = hold.Waist, Neck = hold.Neck, R = hold.R, L = hold.L, Prop = cup },
			},
			Beats = { { 0.3, "Sweat", 0.6 } },
		},
		Last = {
			Length = 0.5,
			Keys = join({ { T = 0.12, Ease = "Out", Root = { 20, 0, 0, 0, -0.45, -0.25 } } }, shiver(0.02, 0.36, hold, 1.2), {
				{ T = 0.5, Ease = "Slam", Root = { 26, 0, 0, 0, -0.3, 0.8 }, Waist = { 14, 0, 0 }, Neck = { -8, 0, 0 }, R = { "B", 0.45, 0.3, -1.3 }, L = { "B", -0.45, 0.3, -1.3 }, Prop = { "B", 0, 0.3, -1.6, -90, 0, 0, 0.9 } },
			}),
			Beats = { { 0.1, "Sweat", 1 }, { 0.3, "Sweat", 1 } },
		},
		Grab = {
			Length = 0.62,
			Keys = join({ { T = 0.05, Ease = "Hold", Prop = false } }, yes().Keys),
		},
		Leave = LEAVE,
	}
end

do -- Lendário (o desafio dura até a pessoa desistir): a calculadora com antena numa mão, a outra digitando
	local gadget = { "L", 0.08, 0.52, -0.02, -38, 180, 0 }
	local palm = { "B", -0.55, -0.1, -1.25 }
	local up, down = -0.62, -0.34
	local base = { Root = { -4, 0, 0, 0, -0.15, 0 }, Waist = { -8, 8, 0 }, Neck = { -10, 8, 0 }, R = { "P", 0, -0.1, up } }
	Acts.VidroLendario = {
		Reach = 1.7, High = 3.9, Box = GLASS, Proof = true,
		Prop = "Geringonca",
		Enter = { Length = 0.24, Keys = {
			{ T = 0.02, Ease = "Hold", Prop = gadget },
			{ T = 0.24, Ease = "Out", Root = base.Root, Waist = base.Waist, Neck = base.Neck, R = base.R, L = palm, Prop = gadget },
		} },
		Work = {
			Length = 0.64,
			Keys = {
				{ T = 0.06, Ease = "Slam", R = { "P", -0.27, 0.02, down } }, { T = 0.13, Ease = "Out", R = { "P", 0, 0.1, up } },
				{ T = 0.2, Ease = "Slam", R = { "P", 0.27, -0.26, down }, Neck = { -10, 8, 8 } }, { T = 0.27, Ease = "Out", R = { "P", 0, 0, up } },
				{ T = 0.34, Ease = "Slam", R = { "P", 0, 0.02, down }, Neck = { -10, 8, -8 } }, { T = 0.41, Ease = "Out", R = { "P", -0.2, 0, up } },
				{ T = 0.48, Ease = "Slam", R = { "P", -0.27, -0.26, down } },
				{ T = 0.64, Ease = "InOut", Root = base.Root, Waist = base.Waist, Neck = base.Neck, R = base.R, L = palm, Prop = gadget },
			},
			Beats = { { 0.06, "Key" }, { 0.2, "Key" }, { 0.34, "Key" }, { 0.48, "Key" } },
		},
		WorkB = {
			Length = 0.64,
			Keys = {
				{ T = 0.16, Ease = "Out", Waist = { -2, 18, 0 }, Neck = { 0, 58, 0 } },
				{ T = 0.42, Ease = "InOut", Waist = { -2, -18, 0 }, Neck = { 0, -58, 0 } },
				{ T = 0.64, Ease = "InOut", Root = base.Root, Waist = base.Waist, Neck = base.Neck, R = base.R, L = palm, Prop = gadget },
			},
			Beats = { { 0.3, "Sweat", 0.8 } },
		},
		Last = { Length = 0.3, Keys = {
			{ T = 0.12, Ease = "Out", R = { "B", 1.4, 1.4, -0.2 }, Waist = { 2, -18, 0 } },
			{ T = 0.22, Ease = "Slam", R = { "P", 0, -0.1, down }, Waist = { -12, 10, 0 } },
			{ T = 0.3, Ease = "Out", R = { "P", 0, -0.1, up } },
		}, Beats = { { 0.22, "Click", 0.8 } } },
		Grab = { Length = 0.62, Keys = join({ { T = 0.05, Ease = "Hold", Prop = false } }, yes().Keys) },
		Leave = LEAVE,
	}
end

---------------------------------------------------------------------
-- A tabela: o ActionKey de cada botão (ou o nome dele, nos que vêm do mapa) -> o gesto
---------------------------------------------------------------------

local KEYS: { [string]: string } = {
	PROMPT_ROB = "Caixa",
	PROMPT_STEAL = "Cofre", PROMPT_COLLECT = "MeuCofre",
	PROMPT_DECODER = "Decodificador",
	PROMPT_PICKUP = "Malote",
	PROMPT_MUSEUM = "Reliquia",
	PROMPT_COFRAO = "Macarico",
	NATAL_PROMPT = "Presente", PLAZA_PROMPT = "Presente",
	PROMPT_CODE = "Senha",
	PROMPT_WHEEL = "Chama",
}
local RARITY: { [string]: string } = { Comum = "VidroComum", Raro = "VidroRaro", Epico = "VidroEpico", Lendario = "VidroLendario" }
RobGestures.Keys, RobGestures.Rarity = KEYS, RARITY

for name, act in Acts do
	act.Stay, act.Name, act.Shots = true, name, {}
end

function RobGestures.For(key: any, rarity: any): any
	local name = if key == "PROMPT_GRAB" or key == "PROMPT_HACK" then RARITY[tostring(rarity)] else KEYS[tostring(key)]
	return Acts[name or "Mexe"] or Acts.Mexe
end

---------------------------------------------------------------------
-- Onde
---------------------------------------------------------------------

local function flat(v: Vector3): Vector3?
	local f = v * FLAT
	return if f.Magnitude > 1e-3 then f.Unit else nil
end

-- o ponto da peça que fica na frente da pessoa (`from` = onde ela está, look = para onde olha) e o lado em que ela fica. A altura não conta: é do Layout
function RobGestures.Touch(act: any, box: CFrame, size: Vector3, from: Vector3, look: Vector3): (Vector3, Vector3)
	local half = size / 2
	local face = act.Face
	if face then
		local at = box * Vector3.new(face[1] * half.X, face[2] * half.Y, face[3] * half.Z)
		local way = if math.abs(face[1]) >= 1 then box.RightVector * face[1] else box.LookVector * -face[3]
		return at, flat(if face[4] then -way else way) or -look
	end
	local rel = box:PointToObjectSpace(from)
	local near = box * Vector3.new(math.clamp(rel.X, -half.X, half.X), math.clamp(rel.Y, -half.Y, half.Y), math.clamp(rel.Z, -half.Z, half.Z))
	local out = flat(from - near)
	if not out then -- a pessoa está em cima dela (ou dentro): o ponto é logo à frente do peito
		return from + look * 1.5, -look
	end
	return near, out
end

export type Where = {
	Feet: Vector3, -- o chão embaixo do corpo desenhado
	Look: Vector3, -- para onde a pessoa olha de verdade (na horizontal)
	Spot: Vector3, -- o ponto da coisa
	Bottom: number, Top: number, -- de que altura a que altura dá para encostar nela (no mundo)
	Scale: number,
	Turn: number, -- 0 a 1: o quanto ele já virou para ela
	Walk: number, -- 0 parado, 1 andando (só o tronco vira e as pernas ficam livres)
	Extra: number?, -- o quanto falta para encostar (um balcão no meio): os braços esticam isso
}

function RobGestures.Layout(act: any, w: Where): (CFrame, CFrame, number, number)
	local s, still = w.Scale, 1 - w.Walk
	local to = flat(w.Spot - w.Feet) or w.Look
	local full = math.atan2(w.Look:Cross(to).Y, w.Look:Dot(to))
	local body = full * w.Turn * still
	local twist = math.clamp(full - body, -TWIST, TWIST) * w.Turn
	local face = CFrame.Angles(0, body + twist, 0) * w.Look
	-- a altura: no lugar bom das mãos, se a coisa for até lá; mais baixa, ele agacha; o que ainda faltar é do braço
	local high = act.High * s
	local want = math.clamp(high, w.Bottom - w.Feet.Y, math.max(w.Bottom, w.Top) - w.Feet.Y)
	local low = math.clamp(high - want, -0.15 * s, LOW * s) * w.Turn * still
	local level = high - low
	local y = level + math.clamp(want - level, -0.9 * s, 0.6 * s)
	local point = w.Feet + face * (act.Reach * s + (w.Extra or 0) * still) + Vector3.new(0, y, 0)
	local frame = CFrame.lookAt(point, point - face)
	return frame, frame:ToObjectSpace(CFrame.new(w.Feet) * CFrame.Angles(0, math.atan2(-w.Look.X, -w.Look.Z) + body, 0)), low, twist
end

---------------------------------------------------------------------
-- O boneco antigo (R6)
---------------------------------------------------------------------

RobGestures.Clip = {
	Length = 0.7,
	Looped = true,
	Priority = 3.5, -- manda mais que os golpes e o skate; o tonto e a queda mandam mais que ele
	In = 0.1,
	Out = 0.12,
	Keys = {
		{ T = 0, Pose = {
			Waist = { -14, -10, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 34, 0, 4 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 88, 0, 6 }, LeftElbow = { 10, 0, 0 },
		} },
		{ T = 0.35, Ease = "InOut", Pose = {
			Waist = { -14, 10, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 88, 0, -6 }, RightElbow = { 10, 0, 0 }, LeftShoulder = { 34, 0, -4 }, LeftElbow = { 60, 0, 0 },
		} },
		{ T = 0.7, Ease = "InOut", Pose = {
			Waist = { -14, -10, 0 }, Neck = { -4, 0, 0 },
			RightShoulder = { 34, 0, 4 }, RightElbow = { 60, 0, 0 }, LeftShoulder = { 88, 0, 6 }, LeftElbow = { 10, 0, 0 },
		} },
	},
}

return RobGestures
