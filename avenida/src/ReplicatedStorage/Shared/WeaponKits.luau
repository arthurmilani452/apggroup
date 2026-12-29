--[[
	WeaponKits (ModuleScript em ReplicatedStorage.Shared): o jeito de cada arma ligada (e, em Looks, o que muda nele com um visual raro). Aqui ficam, em quadros, os laços: segurar parado (Hold) e andando
	(Run) e a guarda depois do golpe (Guard, After). Sacar (Draw), bater (os golpes A, B e o C, que é o terceiro seguido), o tranco de quem leva (Hurt) e o
	nocaute (KO) são animados no Blender (avenida/art/blender/Golpes.py) e chegam pelo WeaponClips. Só dados; a conta é do WeaponMoves (o que cada coisa
	do quadro quer dizer está no alto dele). Dano, alcance e intervalo ficam no Config.Weapons.
	  Soco        boxe de rua: soco na palma da mão, guarda pulando; direto, gancho e o gancho pulando. Derruba feito pião
	  Chinelo     mãe brava: tira do pé, mão na cintura e o chinelo ameaçando no alto; roda e joga. Derruba feito tábua, com a sola carimbada na cara
	  TacoMadeira malandro: sai das costas girando e descansa no ombro; HOME RUN com a perna no alto. A pessoa sai voando e quica
	  PeDeCabra   capanga: sai do casaco, bate na palma da mão; finca e puxa, o moinho. Pesca a pessoa e planta de ponta-cabeça
	  Estilingue  moleque: do bolso de trás, estica a borracha para testar; deita para trás numa perna só. A pessoa roda zonza e tomba devagar
	  TacoAluminio pesado: arrasta no chão, rebatedor; o pião (acerta em volta) e a marretada. Prega a pessoa no chão
	  Pistola     herói de filme: gira no dedo, cano para cima; tiros com tranco, o da cintura e o sopro no cano. Choque de esqueletinho
	  LancaRede   pescador: cai das costas nas duas mãos, o cano na barriga; puxa e solta a linha, e a tarrafa. A pessoa vira pacote e sai rolando
	  EscopetaEspuma lavador de carro: gira na mão e para atravessada no peito; o coice o joga para trás e ele puxa a bomba. A pessoa senta e roda na espuma
	  BazucaGrana dono da festa: pesa, vai para o ombro, a mão na cintura; num joelho, e o tranco que o faz rodar. A pessoa vai para o céu e cai nas notas

	No fim, as medidas e o resto de cada uma (as peças do golpe, a estrela e o nocaute são do HitShow; quem desenha é o WeaponFX):
	  Trail  a cauda do que voa (o chinelo e a pedrinha): Color = { começo, fim }; Alpha = transparência no começo; Life = quanto dura (s);
	         Strips = { { de, até }, ... } as fitas, em studs; Thin = a largura que sobra no fim da fita (1 = não afina)
	  Pause  a paradinha do acerto, só na tela de quem bateu (s)
	  Thud   um som por baixo do som do acerto, para a pancada pesar: { nome no Config.Sounds, volume, velocidade }
	  Kick   o tiro joga quem atirou para trás (o servidor empurra): as pernas do golpe continuam nesse pedaço
	  Air    o som de cortar o ar: { volume, velocidade } do Throw que já existe; Bits = as lascas: { quantas, tamanho, cores }
]]

-- quanto cada movimento manda (as Priority do BodyClips): segurar fica por baixo de tudo, até do malote
local HOLD, GUARD = 0.5, 0.6

local Moves: { [string]: any } = {}

---------------------------------------------------------------------
-- Soco
---------------------------------------------------------------------

-- a guarda: um ombro na frente, os punhos na altura do queixo, no balanço
local BOX = { Waist = { -6, -16, 0 }, Neck = { 4, 14, 0 }, R = { 0.84, 0.62, -0.98 }, L = { -0.76, 0.78, -1.38 }, Re = { 0.7, -1, 0.1 }, Le = { -0.6, -1, 0 } }

local function mix(base: any, more: any): any
	local out = table.clone(base)
	for k, v in more do
		out[k] = v
	end
	return out
end

Moves.SocoGuard = {
	Weapon = "Soco", Length = 0.8, Looped = true, Priority = GUARD, In = 0.1, Out = 0.3,
	Keys = {
		mix(BOX, { T = 0 }),
		mix(BOX, { T = 0.2, Ease = "Spline", Waist = { -8, -14, -2 }, R = { 0.84, 0.52, -1.0 }, L = { -0.76, 0.88, -1.36 } }),
		mix(BOX, { T = 0.4, Ease = "Spline", R = { 0.84, 0.66, -0.96 }, L = { -0.76, 0.76, -1.4 } }),
		mix(BOX, { T = 0.6, Ease = "Spline", Waist = { -8, -18, 2 }, R = { 0.84, 0.72, -0.98 }, L = { -0.76, 0.68, -1.36 } }),
		mix(BOX, { T = 0.8, Ease = "Spline" }),
	},
}

---------------------------------------------------------------------
-- Chinelo
---------------------------------------------------------------------

-- a mãe brava: a mão na cintura e o chinelo no alto, com a sola virada para a vítima
local MOM = { Waist = { -5, -8, 0 }, Neck = { 6, 8, 3 }, R = { 1.62, 1.72, -0.5 }, Re = { 1, -0.6, 0.2 }, Aim = { 0.05, 1, 0.25 }, Face = { 0, 0.1, 1 }, Spin = 0,
	L = { -1.42, -0.5, -0.12 }, Le = { -1, 0, 0.5 } }

Moves.ChineloHold = {
	Weapon = "Chinelo", Length = 2.4, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(MOM, { T = 0 }),
		mix(MOM, { T = 0.4, Ease = "Spline", Aim = { 0.05, 0.9, 0.6 }, R = { 1.64, 1.78, -0.38 } }),
		mix(MOM, { T = 0.62, Ease = "Spline", Aim = { 0.05, 1, -0.25 }, R = { 1.58, 1.64, -0.72 }, Waist = { -8, -8, 0 }, Neck = { 2, 8, 3 } }), -- "olha, hein!"
		mix(MOM, { T = 0.84, Ease = "Spline", Aim = { 0.05, 0.92, 0.55 }, R = { 1.64, 1.78, -0.4 } }),
		mix(MOM, { T = 1.06, Ease = "Spline", Aim = { 0.05, 1, -0.25 }, R = { 1.58, 1.64, -0.72 }, Waist = { -8, -8, 0 }, Neck = { 2, 8, 3 } }),
		mix(MOM, { T = 1.4, Ease = "Spline", Aim = { 0.05, 1, 0.3 } }),
		mix(MOM, { T = 1.9, Ease = "Spline", Waist = { -4, -8, 2 }, Neck = { 6, 8, -4 }, R = { 1.62, 1.68, -0.5 } }),
		mix(MOM, { T = 2.4, Ease = "Spline" }),
	},
}
Moves.ChineloRun = { -- andando: o braço do chinelo não desce; o outro corre solto
	Weapon = "Chinelo", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		{ T = 0, Waist = { -8, -6, 0 }, Neck = { 6, 6, 0 }, R = { 1.62, 1.6, -0.55 }, Re = { 1, -0.6, 0.2 }, Aim = { 0.05, 0.95, 0.45 }, Face = { 0, 0.1, 1 } },
		{ T = 0.15, Ease = "Spline", Waist = { -9, -7, 0 }, R = { 1.62, 1.72, -0.5 }, Aim = { 0.05, 1, 0.2 }, Face = { 0, 0.1, 1 } },
		{ T = 0.3, Ease = "Spline", Waist = { -8, -8, 0 }, R = { 1.62, 1.6, -0.55 }, Aim = { 0.05, 0.95, 0.45 }, Face = { 0, 0.1, 1 } },
		{ T = 0.45, Ease = "Spline", Waist = { -9, -7, 0 }, R = { 1.62, 1.72, -0.5 }, Aim = { 0.05, 1, 0.2 }, Face = { 0, 0.1, 1 } },
		{ T = 0.6, Ease = "Spline", Waist = { -8, -6, 0 }, Neck = { 6, 6, 0 }, R = { 1.62, 1.6, -0.55 }, Re = { 1, -0.6, 0.2 }, Aim = { 0.05, 0.95, 0.45 }, Face = { 0, 0.1, 1 } },
	},
}

---------------------------------------------------------------------
-- Taco de Madeira
---------------------------------------------------------------------

-- o malandro: o taco deitado no ombro e o polegar no cinto
local SWAG = { Waist = { 3, -10, -3 }, Neck = { -4, 10, 5 }, R = { 0.92, 0.42, -1.22 }, Re = { 1, -1, -0.3 }, Aim = { 0.1, 0.66, 0.75 }, Spin = 0,
	L = { -1.0, -0.62, -0.92 }, Le = { -1, -0.1, 0.3 } }

Moves.TacoMadeiraHold = {
	Weapon = "TacoMadeira", Length = 3, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(SWAG, { T = 0 }),
		mix(SWAG, { T = 0.75, Ease = "Spline", Waist = { 4, -10, -5 }, Neck = { -5, 14, 8 }, R = { 0.92, 0.48, -1.2 } }),
		mix(SWAG, { T = 1.5, Ease = "Spline", Waist = { 2, -8, -2 }, Neck = { -2, 2, 2 } }),
		mix(SWAG, { T = 2.25, Ease = "Spline", Waist = { 4, -8, 1 }, Neck = { -5, -4, -5 }, R = { 0.92, 0.48, -1.2 } }),
		mix(SWAG, { T = 3, Ease = "Spline" }),
	},
}
Moves.TacoMadeiraRun = {
	Weapon = "TacoMadeira", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		{ T = 0, Waist = { -4, -8, 0 }, Neck = { 2, 8, 0 }, R = { 1.02, 0.46, -1.2 }, Re = { 1, -1, -0.3 }, Aim = { 0.12, 0.68, 0.73 } },
		{ T = 0.15, Ease = "Spline", Waist = { -6, -6, 0 }, R = { 1.02, 0.54, -1.18 }, Aim = { 0.12, 0.74, 0.68 } },
		{ T = 0.3, Ease = "Spline", Waist = { -4, -4, 0 }, R = { 1.02, 0.46, -1.2 }, Aim = { 0.12, 0.68, 0.73 } },
		{ T = 0.45, Ease = "Spline", Waist = { -6, -6, 0 }, R = { 1.02, 0.54, -1.18 }, Aim = { 0.12, 0.74, 0.68 } },
		{ T = 0.6, Ease = "Spline", Waist = { -4, -8, 0 }, Neck = { 2, 8, 0 }, R = { 1.02, 0.46, -1.2 }, Re = { 1, -1, -0.3 }, Aim = { 0.12, 0.68, 0.73 } },
	},
}

---------------------------------------------------------------------
-- Pé de Cabra
---------------------------------------------------------------------

-- o capanga: curvado, o ferro batendo devagar na palma da outra mão
local THUG = { Waist = { -14, -12, 0 }, Neck = { 12, 10, 0 }, R = { 1.05, -0.5, -1.02 }, Re = { 1, 0.1, 0.6 }, Aim = { -0.93, 0.16, -0.32 }, Face = { 0, 0.4, -1 }, Spin = 0,
	L = { -0.62, -0.5, -1.6 }, Le = { -1, -0.2, 0.3 } }

Moves.PeDeCabraHold = {
	Weapon = "PeDeCabra", Length = 2.4, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(THUG, { T = 0 }),
		mix(THUG, { T = 0.35, Ease = "InOut", R = { 1.08, -0.42, -1.02 }, Aim = { -0.72, 0.62, -0.35 }, Neck = { 10, 14, 0 }, L = { -0.62, -0.54, -1.58 } }),
		mix(THUG, { T = 0.55, Ease = "In", L = { -0.62, -0.5, -1.6 } }), -- pá
		mix(THUG, { T = 0.62, Ease = "Out", L = { -0.62, -0.58, -1.58 }, R = { 1.05, -0.56, -1.02 } }),
		mix(THUG, { T = 0.95, Ease = "InOut", R = { 1.08, -0.42, -1.02 }, Aim = { -0.72, 0.62, -0.35 }, Neck = { 10, -6, 0 }, L = { -0.62, -0.54, -1.58 } }),
		mix(THUG, { T = 1.15, Ease = "In", Neck = { 12, -8, 0 }, L = { -0.62, -0.5, -1.6 } }), -- pá
		mix(THUG, { T = 1.22, Ease = "Out", Neck = { 12, -10, 0 }, L = { -0.62, -0.58, -1.58 }, R = { 1.05, -0.56, -1.02 } }),
		mix(THUG, { T = 1.7, Ease = "InOut", Waist = { -12, -6, 0 }, Neck = { 10, -30, 0 } }), -- olha para um lado...
		mix(THUG, { T = 2.05, Ease = "InOut", Waist = { -12, -14, 0 }, Neck = { 10, 34, 0 } }), -- ...e para o outro
		mix(THUG, { T = 2.4, Ease = "InOut" }),
	},
}
Moves.PeDeCabraRun = { -- andando: baixo, rente à perna, com o gancho para a frente
	Weapon = "PeDeCabra", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		{ T = 0, Waist = { -14, -6, 0 }, Neck = { 12, 6, 0 }, R = { 1.72, -0.55, -0.1 }, Re = { 1, 0, 0.8 }, Aim = { 0.05, -0.3, -0.95 }, Face = { 0, 0.95, -0.3 } },
		{ T = 0.15, Ease = "Spline", Waist = { -16, -4, 0 }, R = { 1.72, -0.48, -0.15 }, Aim = { 0.05, -0.22, -0.97 }, Face = { 0, 0.95, -0.3 } },
		{ T = 0.3, Ease = "Spline", Waist = { -14, -2, 0 }, R = { 1.72, -0.55, -0.1 }, Aim = { 0.05, -0.3, -0.95 }, Face = { 0, 0.95, -0.3 } },
		{ T = 0.45, Ease = "Spline", Waist = { -16, -4, 0 }, R = { 1.72, -0.48, -0.05 }, Aim = { 0.05, -0.22, -0.97 }, Face = { 0, 0.95, -0.3 } },
		{ T = 0.6, Ease = "Spline", Waist = { -14, -6, 0 }, Neck = { 12, 6, 0 }, R = { 1.72, -0.55, -0.1 }, Re = { 1, 0, 0.8 }, Aim = { 0.05, -0.3, -0.95 }, Face = { 0, 0.95, -0.3 } },
	},
}

---------------------------------------------------------------------
-- Estilingue
---------------------------------------------------------------------

-- o moleque: a forquilha na frente da barriga e a borracha meio esticada, pronto para aprontar. Pull = quanto a borracha está na mão esquerda
local BRAT = { Waist = { -8, 18, 0 }, Neck = { 6, -16, 6 }, R = { 0.42, -0.42, -1.42 }, Re = { 1, -0.3, 0.6 }, Aim = { -0.12, 0.96, -0.26 }, Face = { 0, -0.2, -1 }, Spin = 0,
	L = { -0.42, 0.42, -0.98 }, Le = { -1, 0, 0.3 }, Pull = 1 }

Moves.EstilingueHold = {
	Weapon = "Estilingue", Length = 2.2, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(BRAT, { T = 0 }),
		mix(BRAT, { T = 0.4, Ease = "Spline", L = { -0.62, 0.34, -0.82 }, Waist = { -8, 22, 0 } }),
		mix(BRAT, { T = 0.7, Ease = "Spline", L = { -0.36, 0.44, -1.02 }, Waist = { -8, 17, 0 }, Neck = { 6, -10, -6 } }),
		mix(BRAT, { T = 1.1, Ease = "Spline", L = { -0.62, 0.34, -0.82 }, Waist = { -8, 22, 0 }, Neck = { 6, -14, -8 } }),
		mix(BRAT, { T = 1.5, Ease = "Spline", L = { -0.4, 0.42, -1.0 }, Neck = { 8, -20, 0 } }),
		mix(BRAT, { T = 2.2, Ease = "Spline" }),
	},
}
Moves.EstilingueRun = {
	Weapon = "Estilingue", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(BRAT, { T = 0, Waist = { -12, 12, 0 }, Neck = { 10, -12, 0 } }),
		mix(BRAT, { T = 0.15, Ease = "Spline", Waist = { -13, 14, 0 }, Neck = { 10, -12, 0 }, R = { 0.42, -0.34, -1.42 }, L = { -0.42, 0.5, -0.98 } }),
		mix(BRAT, { T = 0.3, Ease = "Spline", Waist = { -12, 16, 0 }, Neck = { 10, -12, 0 } }),
		mix(BRAT, { T = 0.45, Ease = "Spline", Waist = { -13, 14, 0 }, Neck = { 10, -12, 0 }, R = { 0.42, -0.34, -1.42 }, L = { -0.42, 0.5, -0.98 } }),
		mix(BRAT, { T = 0.6, Ease = "Spline", Waist = { -12, 12, 0 }, Neck = { 10, -12, 0 } }),
	},
}

---------------------------------------------------------------------
-- Taco de Alumínio
---------------------------------------------------------------------

-- o rebatedor: as duas mãos perto da orelha e a ponta do taco rodando
local BATTER = { Waist = { -8, -30, 0 }, Neck = { 6, 28, 0 }, R = { 0.95, 0.9, -0.82 }, Re = { 1, 0, 0.6 }, Aim = { 0.4, 0.9, 0.16 }, Spin = 0, L = { "T", -0.8 }, Le = { -0.5, -1, -0.2 } }

Moves.TacoAluminioHold = {
	Weapon = "TacoAluminio", Length = 1.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(BATTER, { T = 0 }),
		mix(BATTER, { T = 0.4, Ease = "Spline", Aim = { 0.22, 0.95, 0.42 }, Waist = { -9, -32, 0 }, R = { 0.97, 0.94, -0.8 } }),
		mix(BATTER, { T = 0.8, Ease = "Spline", Aim = { 0.1, 1, 0.1 }, Waist = { -8, -29, 0 } }),
		mix(BATTER, { T = 1.2, Ease = "Spline", Aim = { 0.26, 0.96, -0.18 }, Waist = { -7, -27, 0 }, R = { 0.93, 0.86, -0.84 } }),
		mix(BATTER, { T = 1.6, Ease = "Spline" }),
	},
}
Moves.TacoAluminioRun = { -- andando: pesa, então vai arrastado atrás, tirando faísca do chão
	Weapon = "TacoAluminio", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		{ T = 0, Waist = { -10, -14, -6 }, Neck = { 8, 14, 4 }, R = { 1.72, -0.72, 0.42 }, Re = { 1, 0.1, 0.8 }, Aim = { 0.16, -0.68, 0.72 } },
		{ T = 0.15, Ease = "Spline", Waist = { -11, -13, -6 }, R = { 1.72, -0.66, 0.42 }, Aim = { 0.16, -0.69, 0.71 } },
		{ T = 0.3, Ease = "Spline", Waist = { -10, -12, -6 }, R = { 1.72, -0.72, 0.42 }, Aim = { 0.16, -0.68, 0.72 } },
		{ T = 0.45, Ease = "Spline", Waist = { -11, -13, -6 }, R = { 1.72, -0.66, 0.42 }, Aim = { 0.16, -0.69, 0.71 } },
		{ T = 0.6, Ease = "Spline", Waist = { -10, -14, -6 }, Neck = { 8, 14, 4 }, R = { 1.72, -0.72, 0.42 }, Re = { 1, 0.1, 0.8 }, Aim = { 0.16, -0.68, 0.72 } },
	},
}

---------------------------------------------------------------------
-- Pistola
---------------------------------------------------------------------

-- o herói do cartaz: o cano para cima do lado do rosto e a outra mão no punho
local HERO = { Waist = { 2, -14, 0 }, Neck = { -4, 14, 0 }, R = { 1.3, 0.62, -1.48 }, Re = { 1, -1, 0 }, Aim = { 0.04, 1, -0.06 }, Face = { -0.62, 0.06, 0.78 }, Spin = 0,
	L = { 0.24, 0.14, -1.42 }, Le = { -1, -0.6, 0.1 } }
-- a mira: os dois braços esticados
local SIGHT = { Waist = { -5, 0, 0 }, Neck = { 2, 0, 5 }, R = { 0.34, 0.72, -1.8 }, Re = { 1, -0.8, 0.2 }, Aim = { 0, 0, -1 }, Face = { 0, 1, 0 }, Spin = 0,
	L = { -0.2, 0.58, -1.62 }, Le = { -1, -0.8, 0.2 } }

Moves.PistolaHold = {
	Weapon = "Pistola", Length = 2.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(HERO, { T = 0 }),
		mix(HERO, { T = 0.65, Ease = "Spline", R = { 1.3, 0.69, -1.46 }, L = { 0.24, 0.21, -1.4 }, Neck = { -4, 26, 0 } }),
		mix(HERO, { T = 1.3, Ease = "Spline", Waist = { 2, -10, 0 }, Neck = { -4, -8, 0 } }),
		mix(HERO, { T = 1.95, Ease = "Spline", R = { 1.3, 0.69, -1.46 }, L = { 0.24, 0.21, -1.4 }, Neck = { -4, 4, 0 } }),
		mix(HERO, { T = 2.6, Ease = "Spline" }),
	},
}
Moves.PistolaRun = {
	Weapon = "Pistola", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		{ T = 0, Waist = { -8, 4, 0 }, Neck = { 6, -4, 0 }, R = { 1.55, 0.5, -1.5 }, Re = { 1, -0.7, 0.4 }, Aim = { 0.06, 0.9, -0.42 }, Face = { -0.75, 0.3, 0.6 } },
		{ T = 0.15, Ease = "Spline", Waist = { -9, 2, 0 }, R = { 1.55, 0.6, -1.48 }, Aim = { 0.06, 0.94, -0.34 }, Face = { -0.75, 0.24, 0.6 } },
		{ T = 0.3, Ease = "Spline", Waist = { -8, 0, 0 }, R = { 1.55, 0.5, -1.5 }, Aim = { 0.06, 0.9, -0.42 }, Face = { -0.75, 0.3, 0.6 } },
		{ T = 0.45, Ease = "Spline", Waist = { -9, 2, 0 }, R = { 1.55, 0.6, -1.48 }, Aim = { 0.06, 0.94, -0.34 }, Face = { -0.75, 0.24, 0.6 } },
		{ T = 0.6, Ease = "Spline", Waist = { -8, 4, 0 }, Neck = { 6, -4, 0 }, R = { 1.55, 0.5, -1.5 }, Re = { 1, -0.7, 0.4 }, Aim = { 0.06, 0.9, -0.42 }, Face = { -0.75, 0.3, 0.6 } },
	},
}
Moves.PistolaGuard = { -- entre um tiro e outro continua mirando
	Weapon = "Pistola", Length = 1.2, Looped = true, Priority = GUARD, In = 0.06, Out = 0.12,
	Keys = {
		mix(SIGHT, { T = 0 }),
		mix(SIGHT, { T = 0.6, Ease = "Spline", R = { 0.34, 0.76, -1.78 }, L = { -0.2, 0.62, -1.6 } }),
		mix(SIGHT, { T = 1.2, Ease = "Spline" }),
	},
}
-- acabou o tiroteio: sopra o cano, gira no dedo e volta para o cartaz
Moves.PistolaBlow = {
	Weapon = "Pistola", Length = 0.95, Priority = GUARD, In = 0.12, Out = 0.12, Smoke = 0.46, -- a fumacinha sai do cano
	Keys = {
		mix(SIGHT, { T = 0, Slip = { 0, 0, 0 } }),
		{ T = 0.22, Ease = "InOut", Waist = { -4, 10, 0 }, Neck = { -8, -8, 0 }, R = { 0.95, -0.53, -1.42 }, Re = { 1, -0.4, 0.5 }, Aim = { -0.06, 1, 0.06 }, Face = { -1, -0.06, 0 }, Spin = 0, Slip = { 0, 0, 0 }, L = { -1.2, -0.3, -0.9 }, Le = { -1, 0, 0.4 } },
		{ T = 0.5, Ease = "InOut", Waist = { -7, 10, 0 }, Neck = { -14, -8, 0 }, R = { 0.95, -0.5, -1.42 }, Re = { 1, -0.4, 0.5 }, Aim = { -0.06, 1, 0.08 }, Face = { -1, -0.06, 0 }, Spin = 0, Slip = { 0, 0, 0 }, L = { -1.2, -0.3, -0.9 }, Le = { -1, 0, 0.4 } }, -- fuuu
		{ T = 0.62, Ease = "InOut", Waist = { -2, 0, 0 }, Neck = { -4, 0, 0 }, R = { 1.45, 0.1, -1.4 }, Re = { 1, -0.4, 0.5 }, Aim = { 0, 0.2, -1 }, Face = { 0, 1, 0.2 }, Spin = 0, Slip = { 0.6, 0, 0 }, L = { -1.0, -0.2, -1.1 }, Le = { -1, 0, 0.4 } },
		{ T = 0.82, Ease = "Linear", Waist = { 0, -8, 0 }, Neck = { -4, 8, 0 }, R = { 1.5, 0.45, -1.35 }, Re = { 1, -0.7, 0.3 }, Aim = { 0, 0.6, -0.8 }, Face = { 0, 0.8, 0.6 }, Spin = 360, Slip = { 0.8, 0, 0 }, L = { -0.4, 0, -1.3 }, Le = { -1, -0.4, 0.2 } },
		mix(HERO, { T = 0.95, Ease = "Out", Spin = 360, Slip = { 0, 0, 0 } }),
	},
}

---------------------------------------------------------------------
-- Lança-Rede
---------------------------------------------------------------------

-- o pescador: o corpo de lado, o cano na barriga e as duas mãos nele, procurando peixe
local FISHER = { Waist = { -6, -50, 0 }, Neck = { 4, 48, 0 }, R = { 0.94, -0.24, -0.42 }, Re = { 1, -0.6, 0.4 }, Aim = { -0.07, -0.1, -1 }, Face = { 0, 1, 0 }, Spin = 0, L = { "T", 1, 0, 0.42, 0 }, Le = { -0.4, -1, 0 } }

Moves.LancaRedeHold = {
	Weapon = "LancaRede", Length = 3, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(FISHER, { T = 0 }),
		mix(FISHER, { T = 0.7, Ease = "Spline", Waist = { -6, -58, 0 }, Neck = { 2, 36, 0 }, Aim = { 0.08, -0.06, -1 }, R = { 0.96, -0.18, -0.36 } }), -- vai com o cano para um lado...
		mix(FISHER, { T = 1.5, Ease = "Spline", Waist = { -7, -50, 0 }, Neck = { 6, 54, 0 }, R = { 0.94, -0.28, -0.42 } }),
		mix(FISHER, { T = 2.2, Ease = "Spline", Waist = { -6, -42, 0 }, Neck = { 2, 62, 0 }, Aim = { -0.26, -0.06, -1 }, R = { 0.98, -0.18, -0.5 } }), -- ...e para o outro
		mix(FISHER, { T = 3, Ease = "Spline" }),
	},
}
Moves.LancaRedeRun = { -- correndo: abraçada do lado do peito, com o cano mais alto, no balanço
	Weapon = "LancaRede", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(FISHER, { T = 0, Waist = { -12, -46, 0 }, Neck = { 8, 44, 0 }, Aim = { -0.16, 0.34, -0.92 }, R = { 1.08, -0.38, -0.44 } }),
		mix(FISHER, { T = 0.15, Ease = "Spline", Waist = { -13, -49, 0 }, Neck = { 8, 45, 0 }, Aim = { -0.2, 0.42, -0.88 }, R = { 1.08, -0.28, -0.44 } }),
		mix(FISHER, { T = 0.3, Ease = "Spline", Waist = { -12, -52, 0 }, Neck = { 8, 46, 0 }, Aim = { -0.16, 0.34, -0.92 }, R = { 1.08, -0.38, -0.44 } }),
		mix(FISHER, { T = 0.45, Ease = "Spline", Waist = { -13, -49, 0 }, Neck = { 8, 45, 0 }, Aim = { -0.2, 0.42, -0.88 }, R = { 1.08, -0.28, -0.44 } }),
		mix(FISHER, { T = 0.6, Ease = "Spline", Waist = { -12, -46, 0 }, Neck = { 8, 44, 0 }, Aim = { -0.16, 0.34, -0.92 }, R = { 1.08, -0.38, -0.44 } }),
	},
}

---------------------------------------------------------------------
-- Escopeta de Espuma
---------------------------------------------------------------------

-- o lavador de carro: o cano atravessado na frente do peito, a mão na bomba e o queixo erguido
local WASHER = { Waist = { -4, -24, 0 }, Neck = { 2, 22, 4 }, R = { 0.52, -0.5, -0.74 }, Re = { 1, -0.3, 0.5 }, Aim = { -0.516, 0.719, -0.465 }, Face = { 0.856, 0.447, -0.26 }, Spin = 0, L = { "T", 1.2, 0.394, 0.206, -0.12 }, Le = { -1, -0.6, 0.1 } }

Moves.EscopetaEspumaHold = {
	Weapon = "EscopetaEspuma", Length = 2.8, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(WASHER, { T = 0 }),
		mix(WASHER, { T = 0.7, Ease = "Spline", Waist = { -2, -24, 0 }, Neck = { 0, 30, 6 }, R = { 0.52, -0.43, -0.73 } }),
		mix(WASHER, { T = 1.4, Ease = "Spline", Waist = { -4, -20, 2 }, Neck = { 2, 8, -2 }, R = { 0.52, -0.51, -0.74 } }),
		mix(WASHER, { T = 2.1, Ease = "Spline", Waist = { -2, -22, 0 }, Neck = { 0, 16, 4 }, R = { 0.52, -0.43, -0.73 } }),
		mix(WASHER, { T = 2.8, Ease = "Spline" }),
	},
}
Moves.EscopetaEspumaRun = {
	Weapon = "EscopetaEspuma", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(WASHER, { T = 0, Waist = { -12, -18, 0 }, Neck = { 8, 18, 0 }, R = { 0.54, -0.52, -0.82 } }),
		mix(WASHER, { T = 0.15, Ease = "Spline", Waist = { -13, -21, 0 }, Neck = { 8, 19, 0 }, R = { 0.56, -0.4, -0.82 }, Aim = { -0.6, 0.62, -0.5 } }),
		mix(WASHER, { T = 0.3, Ease = "Spline", Waist = { -12, -24, 0 }, Neck = { 8, 20, 0 }, R = { 0.54, -0.52, -0.82 } }),
		mix(WASHER, { T = 0.45, Ease = "Spline", Waist = { -13, -21, 0 }, Neck = { 8, 19, 0 }, R = { 0.56, -0.4, -0.82 }, Aim = { -0.6, 0.62, -0.5 } }),
		mix(WASHER, { T = 0.6, Ease = "Spline", Waist = { -12, -18, 0 }, Neck = { 8, 18, 0 }, R = { 0.54, -0.52, -0.82 } }),
	},
}

---------------------------------------------------------------------
-- Bazuca de Grana
---------------------------------------------------------------------

-- o dono da festa: o tubo no ombro, a cabeça tombada para o outro lado e a mão na cintura
local BOSS = { Waist = { 2, -8, -2 }, Neck = { -2, 6, 9 }, R = { 1.16, 0.5, -0.78 }, Re = { 1, -1, 0.1 }, Aim = { 0, 0.07, -1 }, Face = { 0, 1, 0.07 }, Spin = 0, L = { -1.18, -0.45, -0.22 }, Le = { -1, 0.1, 0.5 } }

Moves.BazucaGranaHold = {
	Weapon = "BazucaGrana", Length = 3.2, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(BOSS, { T = 0 }),
		mix(BOSS, { T = 0.8, Ease = "Spline", Waist = { 3, -8, -4 }, Neck = { -4, 14, 11 }, R = { 1.17, 0.56, -0.77 } }),
		mix(BOSS, { T = 1.6, Ease = "Spline", Waist = { 1, -5, -1 }, Neck = { -2, -8, 9 }, R = { 1.16, 0.49, -0.78 } }),
		mix(BOSS, { T = 2.4, Ease = "Spline", Waist = { 3, -6, -3 }, Neck = { -4, 0, 10 }, R = { 1.17, 0.56, -0.77 } }),
		mix(BOSS, { T = 3.2, Ease = "Spline" }),
	},
}
Moves.BazucaGranaRun = { -- correndo: a outra mão sobe para o tubo não pular do ombro
	Weapon = "BazucaGrana", Length = 0.6, Looped = true, Priority = HOLD, In = 0.15, Out = 0.15,
	Keys = {
		mix(BOSS, { T = 0, Waist = { -6, -50, 0 }, Neck = { 4, 48, 8 }, R = { 1.16, 0.52, -0.58 }, L = { "T", 0.95, 0, 0.1, 0 }, Le = { -0.8, -1, 0 } }),
		mix(BOSS, { T = 0.15, Ease = "Spline", Waist = { -8, -52, 0 }, Neck = { 6, 50, 8 }, R = { 1.16, 0.64, -0.58 }, L = { "T", 0.95, 0, 0.1, 0 }, Le = { -0.8, -1, 0 } }),
		mix(BOSS, { T = 0.3, Ease = "Spline", Waist = { -6, -54, 0 }, Neck = { 4, 51, 8 }, R = { 1.16, 0.52, -0.58 }, L = { "T", 0.95, 0, 0.1, 0 }, Le = { -0.8, -1, 0 } }),
		mix(BOSS, { T = 0.45, Ease = "Spline", Waist = { -8, -52, 0 }, Neck = { 6, 50, 8 }, R = { 1.16, 0.64, -0.58 }, L = { "T", 0.95, 0, 0.1, 0 }, Le = { -0.8, -1, 0 } }),
		mix(BOSS, { T = 0.6, Ease = "Spline", Waist = { -6, -50, 0 }, Neck = { 4, 48, 8 }, R = { 1.16, 0.52, -0.58 }, L = { "T", 0.95, 0, 0.1, 0 }, Le = { -0.8, -1, 0 } }),
	},
}

---------------------------------------------------------------------
-- As armas: para que lado cada modelo fica na mão, e os nomes dos movimentos
--   Axis      "Y" = a ponta é o +Y do modelo (tacos, pé de cabra, forquilha); "Z" = o -Z (cano, bico do chinelo)
--   Slip      onde a mão pega (studs, no quadro da arma); Pivot = em volta de onde ela gira no dedo
--   Tip       a ponta (studs da mão): é ela que a lua do golpe segue
--   Body      a grossura dela, para o teste que não deixa a arma entrar no corpo: pedaços { do, até, raio, altura? } em studs da mão
---------------------------------------------------------------------

local Kits: { [string]: any } = {
	Soco = { Axis = "Y", Draw = "SocoDraw", Guard = "SocoGuard", GuardTime = 1.6, Strikes = { "SocoA", "SocoB", "SocoC" }, Hurt = "SocoHurt", KO = "SocoKO",
		Pause = 0.06, Air = { 0.3, 1.5 }, Thud = { "Hit_TacoMadeira", 0.3, 0.72 },
		Bits = { 4, { 0.14, 0.26, 0.1 }, { { 255, 236, 150 }, { 255, 252, 240 } } } },
	Chinelo = { Axis = "Z", Slip = { 0, 0, -0.55 }, Tip = 1.35, Body = { { 0, 1.35, 0.25 } },
		Draw = "ChineloDraw", Hold = "ChineloHold", Run = "ChineloRun", Strikes = { "ChineloA", "ChineloB", "ChineloC" }, Hurt = "ChineloHurt", KO = "ChineloKO",
		Trail = { Color = { { 120, 222, 80 }, { 255, 210, 62 } }, Alpha = 0.25, Life = 0.2, Thin = 0.35, Strips = { { -0.42, 0.42 } } }, -- vai no chinelo que voa
		Pause = 0.06 },
	TacoMadeira = { Axis = "Y", Tip = 2.75, Body = { { 0.3, 1, 0.13 }, { 1, 2.7, 0.24 } },
		Draw = "TacoMadeiraDraw", Hold = "TacoMadeiraHold", Run = "TacoMadeiraRun", Strikes = { "TacoMadeiraA", "TacoMadeiraB", "TacoMadeiraC" }, Hurt = "TacoMadeiraHurt", KO = "TacoMadeiraKO",
		Pause = 0.07, Air = { 0.4, 0.95 },
		Bits = { 5, { 0.1, 0.42, 0.14 }, { { 222, 160, 88 }, { 150, 92, 46 } } } },
	PeDeCabra = { Axis = "Y", Slip = { 0, -0.3, 0 }, Tip = 2.5, Body = { { 0.3, 2.5, 0.14 } },
		Draw = "PeDeCabraDraw", Hold = "PeDeCabraHold", Run = "PeDeCabraRun", Strikes = { "PeDeCabraA", "PeDeCabraB", "PeDeCabraC" }, Hurt = "PeDeCabraHurt", KO = "PeDeCabraKO",
		Pause = 0.07, Air = { 0.35, 1.2 }, Sparks = true },
	Estilingue = { Axis = "Y", Tip = 1.5, Body = { { 0.3, 0.6, 0.16 }, { 0.6, 1.5, 0.3 } },
		Draw = "EstilingueDraw", Hold = "EstilingueHold", Run = "EstilingueRun", Strikes = { "EstilingueA", "EstilingueB", "EstilingueC" }, Hurt = "EstilingueHurt", KO = "EstilingueKO",
		Fork = { { 0.5, 1.35, 0.05 }, { -0.5, 1.35, 0.05 } }, Band = { 255, 140, 40 }, -- a borracha até a mão esquerda
		Trail = { Color = { { 255, 255, 255 }, { 70, 150, 255 } }, Alpha = 0.1, Life = 0.16, Thin = 0.1, Strips = { { -0.09, 0.09 } } }, -- vai na pedrinha
		Pause = 0.05 },
	TacoAluminio = { Axis = "Y", Tip = 3.25, Body = { { 0.3, 1.1, 0.13 }, { 1.1, 3.2, 0.26 } },
		Draw = "TacoAluminioDraw", Hold = "TacoAluminioHold", Run = "TacoAluminioRun", Strikes = { "TacoAluminioA", "TacoAluminioB", "TacoAluminioC" }, Hurt = "TacoAluminioHurt", KO = "TacoAluminioKO",
		Calm = "TacoAluminioB", -- "menos movimento": sem o pião
		Pause = 0.08, Air = { 0.5, 0.7 },
		Drag = true }, -- a faísca de quando ele vai arrastado
	Pistola = { Axis = "Z", Pivot = { 0, 0.35, -0.2 }, Tip = 2.2, Body = { { -0.3, 1.6, 0.3, 0.78 } },
		Draw = "PistolaDraw", Hold = "PistolaHold", Run = "PistolaRun", Guard = "PistolaGuard", GuardTime = 1.1, After = "PistolaBlow", Strikes = { "PistolaA", "PistolaB", "PistolaC" }, Hurt = "PistolaHurt", KO = "PistolaKO",
		Ray = { 46, 230, 214 },
		Pause = 0.05 },
	LancaRede = { Axis = "Z", Tip = 2.05, Body = { { -0.6, 1.1, 0.24, 0.86 }, { 1.1, 2.0, 0.46, 0.86 } },
		Draw = "LancaRedeDraw", Hold = "LancaRedeHold", Run = "LancaRedeRun", Strikes = { "LancaRedeA", "LancaRedeB", "LancaRedeC" }, Hurt = "LancaRedeHurt", KO = "LancaRedeKO",
		Pause = 0.05 },
	EscopetaEspuma = { Axis = "Z", Tip = 2.2, Body = { { -0.95, 0, 0.22, 0.72 }, { 0, 2.15, 0.27, 0.8 } },
		Draw = "EscopetaEspumaDraw", Hold = "EscopetaEspumaHold", Run = "EscopetaEspumaRun", Strikes = { "EscopetaEspumaA", "EscopetaEspumaB", "EscopetaEspumaC" }, Hurt = "EscopetaEspumaHurt", KO = "EscopetaEspumaKO",
		Kick = true, Pause = 0.06 },
	BazucaGrana = { Axis = "Z", Tip = 2.25, Body = { { -1.25, 2.2, 0.44, 1.0 } },
		Draw = "BazucaGranaDraw", Hold = "BazucaGranaHold", Run = "BazucaGranaRun", Strikes = { "BazucaGranaA", "BazucaGranaB", "BazucaGranaC" }, Hurt = "BazucaGranaHurt", KO = "BazucaGranaKO",
		Calm = "BazucaGranaB", -- "menos movimento": sem a volta
		Pause = 0.08 },
}

-- com um visual raro na mão (Config.RareArms), o que muda no jeito dela; o resto é o da arma de sempre
local Looks: { [string]: { [string]: any } } = {
	Galaxia = { Band = { 108, 245, 255 } }, -- a borracha é de luz
	-- os cabeçudos: arrastados como o taco, iriam por dentro do chão. Correndo, vão rente à perna, como o pé de cabra, sem a faísca
	Cuco = { Run = "PeDeCabraRun", Drag = false },
	Porco = { Run = "PeDeCabraRun", Drag = false },
}

return { Kits = Kits, Moves = Moves, Looks = Looks }
