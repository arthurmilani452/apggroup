--[[
	WeaponKits (ModuleScript em ReplicatedStorage.Shared): o jeito de cada arma ligada, em quadros: sacar (Draw), segurar parado (Hold) e andando (Run),
	bater (os golpes A e B se revezam), a guarda depois do golpe (Guard) e como apanha quem levou (Hurt). Só dados; a conta é do WeaponMoves (o que
	cada coisa do quadro quer dizer está no alto dele). Dano, alcance e intervalo ficam no Config.Weapons.
	  Soco        boxe de rua: soco na palma da mão, guarda pulando, direto e gancho de baixo
	  Chinelo     mãe brava: tira do pé, mão na cintura e o chinelo ameaçando no alto
	  TacoMadeira malandro: sai das costas girando e descansa no ombro; rebatida e volta de mão trocada
	  PeDeCabra   capanga: sai do casaco, bate na palma da mão; finca de cima e arromba de baixo
	  Estilingue  moleque: do bolso de trás, estica a borracha para testar; em pé e deitado
	  TacoAluminio pesado: arrasta no chão, rebatedor; o pião (acerta em volta) e a marretada
	  Pistola     herói de filme: gira no dedo, cano para cima; dois tiros com tranco e o sopro no cano
	Hit = o segundo em que a arma chega (ou em que a coisa sai da mão): o acerto que o servidor manda aparece nessa hora.

	No fim, a cara de cada uma no ar e no alvo (quem desenha é o WeaponFX):
	  Trail  o rastro, só na hora do golpe (o movimento diz quando em Trail = { de, até }; sem isso, em volta do Hit). Color = { começo, fim };
	         Alpha = transparência no começo; Life = quanto dura (s); Strips = { { de, até }, ... } as fitas, em studs da mão para a ponta;
	         Thin = a largura que sobra no fim da fita (1 = não afina)
	  Mark   o adesivo de gibi que aparece no acerto, de frente para a câmera: Size (studs), Life (s), Show (o jeito de aparecer) e Shapes, de
	         baixo para cima: { forma, x, y, largura, altura, giro, cor } na fração do Size, contado do meio (y para baixo)
	  Word   a cor da palavra do acerto (Strings, POW_<arma>), só para quem bateu e para quem apanhou
	  Pause  a paradinha do acerto, só na tela de quem bateu (s)
	  Air    o som de cortar o ar: { volume, velocidade } do Throw que já existe; Bits = as lascas: { quantas, tamanho, cores }
]]

-- quanto cada movimento manda (as Priority do BodyClips): segurar fica por baixo de tudo, até do malote
local HOLD, GUARD, DRAW, HURT, ACTION = 0.5, 0.6, 2.4, 2.6, 3

local STAND_R, STAND_L = { 0.5, 0 }, { -0.5, 0 }

local Moves: { [string]: any } = {}

---------------------------------------------------------------------
-- Soco
---------------------------------------------------------------------

-- a guarda: um ombro na frente, os punhos na altura do queixo, no balanço
local BOX = { Waist = { -6, -16, 0 }, Neck = { 4, 14, 0 }, R = { 0.62, 0.62, -0.98 }, L = { -0.5, 0.78, -1.38 }, Re = { 0.7, -1, 0.1 }, Le = { -0.6, -1, 0 } }

local function mix(base: any, more: any): any
	local out = table.clone(base)
	for k, v in more do
		out[k] = v
	end
	return out
end

Moves.SocoDraw = {
	Weapon = "Soco", Length = 0.42, Priority = DRAW, In = 0.05, Out = 0.12,
	Keys = {
		mix(BOX, { T = 0, Waist = { -2, -22, 0 }, Neck = { -4, 18, 0 }, R = { 1.5, 0.5, -0.35 }, L = { -0.35, 0.2, -1.2 } }),
		mix(BOX, { T = 0.12, Ease = "In", Waist = { -8, 12, 0 }, Neck = { -6, -8, 0 }, R = { 0.32, 0.3, -1.3 }, L = { -0.42, 0.28, -1.36 } }), -- POC: na palma
		mix(BOX, { T = 0.2, Ease = "Out", Waist = { -8, 14, 0 }, Neck = { -6, -8, 0 }, R = { 0.16, 0.28, -1.32 }, L = { -0.62, 0.26, -1.32 } }),
		mix(BOX, { T = 0.42, Ease = "InOut" }),
	},
}
Moves.SocoGuard = {
	Weapon = "Soco", Length = 0.8, Looped = true, Priority = GUARD, In = 0.1, Out = 0.3,
	Keys = {
		mix(BOX, { T = 0 }),
		mix(BOX, { T = 0.2, Ease = "Spline", Waist = { -8, -14, -2 }, R = { 0.62, 0.52, -1.0 }, L = { -0.5, 0.88, -1.36 } }),
		mix(BOX, { T = 0.4, Ease = "Spline", R = { 0.62, 0.66, -0.96 }, L = { -0.5, 0.76, -1.4 } }),
		mix(BOX, { T = 0.6, Ease = "Spline", Waist = { -8, -18, 2 }, R = { 0.62, 0.72, -0.98 }, L = { -0.5, 0.68, -1.36 } }),
		mix(BOX, { T = 0.8, Ease = "Spline" }),
	},
}
-- o direto: carrega no ombro de trás e estica com o corpo todo
Moves.SocoA = {
	Weapon = "Soco", Length = 0.46, Hit = 0.14, Priority = ACTION, In = 0.04, Out = 0.1,
	Keys = {
		mix(BOX, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		mix(BOX, { T = 0.07, Ease = "Out", Waist = { 4, -40, -3 }, Neck = { -2, 34, 0 }, R = { 1.4, 0.62, 0.5 }, L = { -0.2, 0.95, -1.5 }, Re = { 1, -0.4, 0.8 },
			Root = { 0, 0, 0, 0.04, -0.14, 0.12 }, RF = { 0.62, 0.4 }, LF = { -0.5, -0.1 } }),
		mix(BOX, { T = 0.14, Ease = "In", Waist = { -14, 40, 4 }, Neck = { 8, -34, 0 }, R = { 0.32, 1.02, -2.3 }, L = { -1.3, 0.5, -0.1 }, Re = { 1, -0.4, 0 },
			Root = { -4, 0, 0, 0, -0.24, -0.42 }, RF = { 0.62, 0.5, 0.1, -26 }, LF = { -0.55, -0.85 } }),
		mix(BOX, { T = 0.21, Ease = "Out", Waist = { -16, 46, 4 }, Neck = { 8, -38, 0 }, R = { 0.22, 0.98, -2.36 }, L = { -1.34, 0.46, -0.02 }, Re = { 1, -0.4, 0 },
			Root = { -5, 0, 0, 0, -0.26, -0.46 }, RF = { 0.62, 0.5, 0.12, -30 }, LF = { -0.55, -0.85 } }),
		mix(BOX, { T = 0.46, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- o gancho da esquerda: agacha o tronco e sobe por baixo do queixo
Moves.SocoB = {
	Weapon = "Soco", Length = 0.46, Hit = 0.15, Priority = ACTION, In = 0.04, Out = 0.1, Lead = "L",
	Keys = {
		mix(BOX, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		mix(BOX, { T = 0.08, Ease = "Out", Waist = { -24, 34, 10 }, Neck = { 16, -30, 0 }, L = { -1.4, -0.7, -0.15 }, R = { 0.35, 0.6, -1.75 }, Le = { -1, -0.3, 0.8 },
			Root = { 0, 0, 0, -0.05, -0.42, 0.05 }, RF = { 0.6, 0.2 }, LF = { -0.62, -0.3 } }),
		mix(BOX, { T = 0.15, Ease = "In", Waist = { 6, -30, -6 }, Neck = { -6, 26, 0 }, L = { -0.12, 1.42, -1.85 }, R = { 1.0, 0.5, -0.6 }, Le = { -0.6, -1, -0.2 },
			Root = { 4, 0, 0, 0, 0.04, -0.2 }, RF = { 0.6, 0.35 }, LF = { -0.55, -0.5, 0.16, -30 } }),
		mix(BOX, { T = 0.24, Ease = "Out", Waist = { 14, -38, -8 }, Neck = { -12, 32, 0 }, L = { 0.02, 2.25, -1.35 }, R = { 1.1, 0.42, -0.4 }, Le = { -0.6, -1, -0.2 },
			Root = { 6, 0, 0, 0, 0.02, -0.16 }, RF = { 0.6, 0.3, 0.08, -16 }, LF = { -0.55, -0.45, 0.24, -36 } }),
		mix(BOX, { T = 0.46, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- a cabeça vira com o soco e o corpo vai atrás
Moves.SocoHurt = {
	Length = 0.42, Priority = HURT, In = 0.03, Out = 0.16,
	Keys = {
		{ T = 0, Waist = { 8, 14, 0 }, Neck = { 8, 24, 6 }, R = { 1.45, -0.1, -0.7 }, L = { -1.5, -0.1, -0.5 } },
		{ T = 0.08, Ease = "Out", Waist = { 16, 26, 4 }, Neck = { 12, 34, 10 }, R = { 1.3, 0.4, -1.2 }, L = { -1.75, 0.3, -0.2 } },
		{ T = 0.42, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.4, -0.85, -0.2 }, L = { -1.4, -0.85, -0.2 } },
	},
}

---------------------------------------------------------------------
-- Chinelo
---------------------------------------------------------------------

-- a mãe brava: a mão na cintura e o chinelo no alto, com a sola virada para a vítima
local MOM = { Waist = { -5, -8, 0 }, Neck = { 6, 8, 3 }, R = { 1.62, 1.72, -0.5 }, Re = { 1, -0.6, 0.2 }, Aim = { 0.05, 1, 0.25 }, Face = { 0, 0.1, 1 }, Spin = 0,
	L = { -1.42, -0.5, -0.12 }, Le = { -1, 0, 0.5 } }

Moves.ChineloDraw = {
	Weapon = "Chinelo", Length = 0.44, Show = 0.1, Priority = DRAW, In = 0.06, Out = 0.1,
	Keys = {
		{ T = 0, Waist = { -20, -10, 0 }, Neck = { -4, 6, 0 }, R = { 0.95, -0.9, -0.55 }, Re = { 1, 0, 0.4 }, Aim = { 0, -0.2, -1 }, Face = { 0, 1, 0 }, Spin = 0, Slip = { 0, 0, -0.55 },
			L = { -1.7, 0.1, -0.3 }, Le = { -1, 0, 0.5 }, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L },
		{ T = 0.12, Ease = "Out", Waist = { -36, -14, 0 }, Neck = { -2, 8, 0 }, R = { 0.72, -1.02, -0.98 }, Re = { 1, 0, 0.4 }, Aim = { 0, -0.2, -1 }, Face = { 0, 1, 0 }, Spin = 0, Slip = { 0, 0, -0.55 },
			L = { -1.95, 0.5, 0.1 }, Le = { -1, 0, 0.5 }, Root = { 0, 0, -4, 0.1, -0.1, 0.1 }, RF = { 0.55, -0.85, 1.6, 14 }, LF = STAND_L },
		{ T = 0.18, Ease = "In", Waist = { -20, -14, 0 }, Neck = { 0, 8, 0 }, R = { 1.3, -0.5, -1.15 }, Re = { 1, 0, 0.4 }, Aim = { 0.05, 0, -1 }, Face = { 0, 1, 0 }, Spin = 40, Slip = { 0.85, 0, -0.35 },
			L = { -1.85, 0.2, 0.05 }, Le = { -1, 0, 0.5 }, Root = { 0, 0, -3, 0.06, -0.06, 0.06 }, RF = { 0.52, -0.6, 1.2, 14 }, LF = STAND_L },
		{ T = 0.28, Ease = "Linear", Waist = { 6, -14, 0 }, Neck = { 0, 10, 0 }, R = { 1.62, 0.7, -1.1 }, Re = { 1, -0.6, 0.2 }, Aim = { 0.1, 0.5, -0.85 }, Face = { 0, 0.85, 0.5 }, Spin = 210, Slip = { 0.95, 0, -0.2 },
			L = { -1.6, -0.3, -0.1 }, Le = { -1, 0, 0.5 }, Root = { 0, 0, -1, 0.02, 0, 0 }, RF = { 0.5, -0.2, 0.5, 10 }, LF = STAND_L },
		mix(MOM, { T = 0.44, Ease = "Out", Spin = 360, Slip = { 0, 0, -0.55 }, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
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
-- por cima da cabeça, com a outra mão apontando: solta na frente e espera de mão aberta
Moves.ChineloA = {
	Weapon = "Chinelo", Length = 0.64, Hit = 0.16, Priority = ACTION, In = 0.04, Out = 0.12,
	Keys = {
		mix(MOM, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		mix(MOM, { T = 0.09, Ease = "Out", Waist = { 14, -36, -6 }, Neck = { -8, 30, 0 }, R = { 1.72, 1.55, 0.95 }, Re = { 1, -0.3, -0.2 }, Aim = { 0.1, 0.35, 1 }, Face = { 0, 1, -0.3 },
			L = { -0.45, 1.15, -1.75 }, Le = { -0.7, -1, 0 }, Root = { 4, 0, 0, 0, -0.1, 0.25 }, RF = { 0.6, 0.55 }, LF = { -0.5, -0.45, 0.3, 14 } }),
		mix(MOM, { T = 0.16, Ease = "In", Waist = { -16, 28, 4 }, Neck = { 10, -24, 0 }, R = { 0.72, 1.55, -1.95 }, Re = { 1, -0.6, 0 }, Aim = { 0, 0.2, -1 }, Face = { 0, 1, 0.2 },
			L = { -1.1, 0.35, -0.9 }, Le = { -0.8, -0.6, 0.6 }, Root = { -5, 0, 0, 0, -0.18, -0.35 }, RF = { 0.6, 0.55, 0.12, -28 }, LF = { -0.55, -0.8 } }),
		mix(MOM, { T = 0.26, Ease = "Out", Waist = { -28, 44, 8 }, Neck = { 18, -36, 0 }, R = { -0.35, -0.2, -1.55 }, Re = { 1, -0.2, 0 }, Aim = { -0.4, -0.7, -0.5 }, Face = { 0, 0.6, -0.8 },
			L = { -1.6, -0.1, 0.55 }, Le = { -0.6, 0.2, 1 }, Root = { -6, 0, 0, 0, -0.2, -0.42 }, RF = { 0.6, 0.5, 0.2, -36 }, LF = { -0.55, -0.8 } }),
		mix(MOM, { T = 0.46, Ease = "InOut", Waist = { -4, 4, 0 }, Neck = { 2, -4, 0 }, R = { 0.95, 1.0, -1.55 }, Re = { 1, -1, 0 }, Aim = { 0, 0.5, -0.85 }, Face = { 0, 0.85, 0.5 },
			Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }), -- a mão aberta, esperando ele voltar
		mix(MOM, { T = 0.64, Ease = "InOut", R = { 1.2, 1.15, -1.25 }, Aim = { 0, 0.8, -0.4 }, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- de lado, rente ao chão, como quem joga um disco
Moves.ChineloB = {
	Weapon = "Chinelo", Length = 0.64, Hit = 0.16, Priority = ACTION, In = 0.04, Out = 0.12,
	Keys = {
		mix(MOM, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		mix(MOM, { T = 0.09, Ease = "Out", Waist = { -10, -50, -12 }, Neck = { 6, 42, 8 }, R = { 1.85, 0.25, 1.05 }, Re = { 1, 0.2, 0.2 }, Aim = { 0.5, 0, 0.85 }, Face = { 0, 1, 0 },
			L = { -0.55, 0.3, -1.45 }, Le = { -1, -0.4, 0 }, Root = { 0, 0, 0, 0.1, -0.35, 0.1 }, RF = { 0.75, 0.3 }, LF = { -0.62, -0.35 } }),
		mix(MOM, { T = 0.16, Ease = "In", Waist = { -14, 26, -10 }, Neck = { 8, -20, 6 }, R = { 1.15, 0.25, -2.0 }, Re = { 1, 0, 0.4 }, Aim = { 0.1, 0, -1 }, Face = { 0, 1, 0 },
			L = { -1.5, 0.1, -0.3 }, Le = { -1, 0, 0.6 }, Root = { 0, 0, 0, 0, -0.4, -0.2 }, RF = { 0.75, 0.35, 0.08, -20 }, LF = { -0.62, -0.6 } }),
		mix(MOM, { T = 0.26, Ease = "Out", Waist = { -10, 52, -4 }, Neck = { 8, -44, 0 }, R = { -0.6, 0.62, -1.7 }, Re = { 1, 0, 0 }, Aim = { -0.9, 0.1, -0.4 }, Face = { 0, 1, 0 },
			L = { -1.75, 0.35, 0.5 }, Le = { -0.6, 0.2, 1 }, Root = { 0, 0, 0, 0, -0.36, -0.22 }, RF = { 0.75, 0.35, 0.12, -28 }, LF = { -0.62, -0.6 } }),
		mix(MOM, { T = 0.46, Ease = "InOut", Waist = { -4, 4, 0 }, Neck = { 2, -4, 0 }, R = { 0.95, 1.0, -1.55 }, Re = { 1, -1, 0 }, Aim = { 0, 0.5, -0.85 }, Face = { 0, 0.85, 0.5 },
			Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		mix(MOM, { T = 0.64, Ease = "InOut", R = { 1.2, 1.15, -1.25 }, Aim = { 0, 0.8, -0.4 }, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- PLAFT: a cabeça vira e a mão vai na bochecha
Moves.ChineloHurt = {
	Length = 0.62, Priority = HURT, In = 0.03, Out = 0.18,
	Keys = {
		{ T = 0, Waist = { 0, 14, 6 }, Neck = { 0, 40, 12 }, R = { 1.5, -0.3, -0.6 }, L = { -1.6, -0.2, -0.4 }, Re = { 1, -0.6, 0.4 } },
		{ T = 0.08, Ease = "Out", Waist = { -4, 26, 12 }, Neck = { 0, 56, 18 }, R = { 1.45, 0.4, -0.95 }, L = { -1.75, 0.1, -0.2 }, Re = { 1, -0.6, 0.4 } },
		{ T = 0.22, Ease = "InOut", Waist = { -8, 14, 6 }, Neck = { -8, 24, 10 }, R = { 0.95, 1.5, -0.85 }, L = { -1.5, -0.6, -0.3 }, Re = { 1, -0.3, 0 } }, -- "ai!"
		{ T = 0.42, Ease = "InOut", Waist = { -8, 10, 4 }, Neck = { -10, 16, 8 }, R = { 0.95, 1.46, -0.88 }, L = { -1.5, -0.7, -0.25 }, Re = { 1, -0.3, 0 } },
		{ T = 0.62, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.4, -0.7, -0.35 }, L = { -1.4, -0.85, -0.2 }, Re = { 1, -0.6, 0.4 } },
	},
}

---------------------------------------------------------------------
-- Taco de Madeira
---------------------------------------------------------------------

-- o malandro: o taco deitado no ombro e o polegar no cinto
local SWAG = { Waist = { 3, -10, -3 }, Neck = { -4, 10, 5 }, R = { 0.92, 0.42, -1.22 }, Re = { 1, -1, -0.3 }, Aim = { 0.1, 0.66, 0.75 }, Spin = 0,
	L = { -1.0, -0.62, -0.92 }, Le = { -1, -0.1, 0.3 } }

Moves.TacoMadeiraDraw = {
	Weapon = "TacoMadeira", Length = 0.45, Show = 0.04, Priority = DRAW, In = 0.05, Out = 0.1,
	Keys = {
		{ T = 0, Waist = { -6, 10, 0 }, Neck = { 4, -6, 0 }, R = { 0.95, 1.7, 0.85 }, Re = { 1, 0.4, -0.4 }, Aim = { -0.22, -1, 0.12 }, Spin = 0, Slip = { 0, 0, 0 }, L = { -1.45, -0.4, -0.5 }, Le = { -1, -0.3, 0.4 } },
		{ T = 0.11, Ease = "InOut", Waist = { 4, -4, 0 }, Neck = { 0, 4, 0 }, R = { 1.55, 2.3, 0.1 }, Re = { 1, 0.2, 0 }, Aim = { 0.3, 0.3, 0.9 }, Spin = 0, Slip = { 0.2, 0, 0 }, L = { -1.5, -0.2, -0.7 }, Le = { -1, -0.3, 0.4 } },
		{ T = 0.2, Ease = "Linear", Waist = { -4, 2, 0 }, Neck = { 2, 0, 0 }, R = { 1.8, 1.1, -1.15 }, Re = { 1, -0.8, 0 }, Aim = { 0.15, 0.95, 0.3 }, Spin = -90, Slip = { 0.75, 0, 0 }, L = { -1.4, -0.4, -0.7 }, Le = { -1, -0.3, 0.4 } },
		{ T = 0.35, Ease = "Linear", Waist = { -4, -2, 0 }, Neck = { 0, 4, 2 }, R = { 1.7, 0.7, -1.35 }, Re = { 1, -1, -0.2 }, Aim = { 0.15, 0.98, 0.1 }, Spin = -360, Slip = { 0.6, 0, 0 }, L = { -1.2, -0.55, -0.85 }, Le = { -1, -0.2, 0.3 } },
		mix(SWAG, { T = 0.45, Ease = "In", Spin = -360, Slip = { 0, 0, 0 } }), -- POC, no ombro
	},
}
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
-- a rebatida: as duas mãos, o quadril na frente, o taco varre da direita para a esquerda e dá a volta no ombro
Moves.TacoMadeiraA = {
	Weapon = "TacoMadeira", Length = 0.66, Hit = 0.17, Priority = ACTION, In = 0.04, Out = 0.12,
	Keys = {
		mix(SWAG, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.1, Ease = "Out", Waist = { 2, -46, -4 }, Neck = { 0, 38, 0 }, R = { 1.2, 0.95, -0.3 }, Re = { 1, 0.1, 0.6 }, Aim = { 0.5, 0.72, 0.5 }, Spin = 0, L = { "T", -0.78 }, Le = { -0.6, -1, -0.4 },
			Root = { 0, 0, 0, 0.12, -0.22, 0.12 }, RF = { 0.72, 0.3 }, LF = { -0.55, -0.35, 0.34, 8 } },
		{ T = 0.17, Ease = "In", Waist = { -6, 20, 4 }, Neck = { 4, -18, 0 }, R = { 0.35, 0.2, -1.72 }, Re = { 1, -0.6, 0.4 }, Aim = { 0.3, -0.02, -0.95 }, Spin = 0, L = { "T", -0.78 }, Le = { -1, -0.5, 0.2 },
			Root = { 0, 10, 0, -0.05, -0.36, -0.22 }, RF = { 0.72, 0.4, 0.14, -30 }, LF = { -0.62, -0.7 } },
		{ T = 0.235, Ease = "Linear", Waist = { -4, 46, 4 }, Neck = { 4, -40, 0 }, R = { -0.6, 0.4, -1.62 }, Re = { 1, -0.4, 0 }, Aim = { -0.96, 0.16, -0.22 }, Spin = 0, L = { -0.62, 0.1, -0.85 }, Le = { -1, -0.5, 0.4 },
			Root = { 0, 18, 0, -0.08, -0.36, -0.26 }, RF = { 0.72, 0.4, 0.24, -40 }, LF = { -0.62, -0.7 } },
		{ T = 0.33, Ease = "Out", Waist = { 4, 54, 6 }, Neck = { 0, -46, 0 }, R = { -0.98, 1.06, -1.25 }, Re = { 1, -0.2, 0 }, Aim = { -0.62, 0.62, 0.5 }, Spin = 0, L = { -1.3, 0.05, -0.75 }, Le = { -1, -0.4, 0.6 },
			Root = { 0, 22, 0, -0.06, -0.24, -0.24 }, RF = { 0.72, 0.4, 0.3, -46 }, LF = { -0.62, -0.7 } },
		{ T = 0.5, Ease = "InOut", Waist = { -2, 6, 0 }, Neck = { 2, -4, 0 }, R = { 0.6, 0.55, -1.6 }, Re = { 1, -1, 0 }, Aim = { 0.12, 0.96, -0.2 }, Spin = 0, L = { -0.95, -0.2, -1.05 }, Le = { -1, -0.4, 0.3 },
			Root = { 0, 4, 0, 0, -0.06, -0.06 }, RF = { 0.58, 0.12 }, LF = { -0.55, -0.25 } },
		mix(SWAG, { T = 0.66, Ease = "In", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- a volta: uma mão só, de baixo da esquerda para cima da direita, e o taco cai sozinho no ombro
Moves.TacoMadeiraB = {
	Weapon = "TacoMadeira", Length = 0.66, Hit = 0.18, Priority = ACTION, In = 0.05, Out = 0.12,
	Keys = {
		mix(SWAG, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.045, Ease = "Out", Waist = { -4, 18, 2 }, Neck = { 2, -12, 2 }, R = { 0.55, 0.42, -1.6 }, Re = { 1, -0.6, 0 }, Aim = { -0.1, 0.9, -0.42 }, Spin = 0, L = { -1.45, -0.2, -0.45 }, Le = { -1, 0, 0.6 },
			Root = { 0, 3, 0, -0.04, -0.16, 0 }, RF = { 0.55, 0.12, 0.06, -10 }, LF = { -0.6, -0.08 } },
		{ T = 0.11, Ease = "Linear", Waist = { -16, 50, 8 }, Neck = { 10, -40, 0 }, R = { -0.62, -0.42, -1.5 }, Re = { 1, 0.2, -0.2 }, Aim = { -0.85, -0.42, 0.1 }, Spin = 0, L = { -1.65, 0.1, 0.25 }, Le = { -1, 0, 0.8 },
			Root = { 0, 8, 0, -0.1, -0.42, 0 }, RF = { 0.62, 0.3, 0.16, -26 }, LF = { -0.72, -0.2 } },
		{ T = 0.18, Ease = "In", Waist = { -4, -8, -4 }, Neck = { 4, 8, 0 }, R = { 0.8, 0.42, -1.66 }, Re = { 1, -0.5, 0.2 }, Aim = { -0.16, 0.22, -0.96 }, Spin = 0, L = { -1.72, 0.45, -0.2 }, Le = { -1, 0, 0.5 },
			Root = { 0, -6, 0, 0.05, -0.2, -0.16 }, RF = { 0.66, -0.4 }, LF = { -0.62, 0.35, 0.1, -20 } },
		{ T = 0.255, Ease = "Linear", Waist = { 8, -36, -8 }, Neck = { -4, 32, 0 }, R = { 1.85, 1.25, -0.72 }, Re = { 0.6, -1, 0.3 }, Aim = { 0.86, 0.5, -0.1 }, Spin = 0, L = { -1.6, 0.4, -0.75 }, Le = { -1, 0, 0.3 },
			Root = { 4, -10, 0, 0.08, -0.04, -0.16 }, RF = { 0.66, -0.4 }, LF = { -0.62, 0.35, 0.24, -34 } },
		{ T = 0.36, Ease = "Out", Waist = { 12, -40, -8 }, Neck = { -8, 36, 0 }, R = { 1.64, 1.6, -0.3 }, Re = { 0.8, -1, 0.3 }, Aim = { 0.42, 0.9, 0.2 }, Spin = 0, L = { -1.5, 0.2, -0.85 }, Le = { -1, 0, 0.3 },
			Root = { 4, -10, 0, 0.06, 0, -0.12 }, RF = { 0.66, -0.4 }, LF = { -0.62, 0.35, 0.24, -34 } },
		mix(SWAG, { T = 0.66, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- dobra de lado e os braços vão junto (o servidor empurra o resto)
Moves.TacoMadeiraHurt = {
	Length = 0.5, Priority = HURT, In = 0.03, Out = 0.18,
	Keys = {
		{ T = 0, Waist = { -6, 20, 14 }, Neck = { 4, -10, -10 }, R = { 1.0, 0.0, -1.2 }, L = { -1.6, -0.2, -0.4 } },
		{ T = 0.09, Ease = "Out", Waist = { -14, 34, 28 }, Neck = { 6, -18, -20 }, R = { 0.5, 0.55, -1.55 }, L = { -1.9, 0.85, -0.6 } },
		{ T = 0.24, Ease = "InOut", Waist = { -10, 22, 16 }, Neck = { 4, -10, -10 }, R = { 0.7, 0.1, -1.35 }, L = { -1.85, 0.35, -0.5 } },
		{ T = 0.5, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.4, -0.85, -0.2 }, L = { -1.4, -0.85, -0.2 } },
	},
}

---------------------------------------------------------------------
-- Pé de Cabra
---------------------------------------------------------------------

-- o capanga: curvado, o ferro batendo devagar na palma da outra mão
local THUG = { Waist = { -14, -12, 0 }, Neck = { 12, 10, 0 }, R = { 1.05, -0.5, -1.02 }, Re = { 1, 0.1, 0.6 }, Aim = { -0.93, 0.16, -0.32 }, Face = { 0, 0.4, -1 }, Spin = 0,
	L = { -0.62, -0.5, -1.6 }, Le = { -1, -0.2, 0.3 } }

Moves.PeDeCabraDraw = {
	Weapon = "PeDeCabra", Length = 0.42, Show = 0.06, Priority = DRAW, In = 0.05, Out = 0.1,
	Keys = {
		{ T = 0, Waist = { -10, 14, 0 }, Neck = { 8, -30, 0 }, R = { 1.0, -0.6, 0.95 }, Re = { 1, 0.1, 1 }, Aim = { -0.42, 0.9, 0.1 }, Face = { 0, 0, 1 }, Spin = 0, L = { -1.3, -0.5, -0.7 }, Le = { -1, -0.2, 0.3 } },
		{ T = 0.13, Ease = "In", Waist = { -8, -20, 0 }, Neck = { 6, 24, 0 }, R = { 1.75, -0.35, 0.55 }, Re = { 1, 0.1, 0.6 }, Aim = { 0.5, -0.1, 0.86 }, Face = { 1, 0, -0.3 }, Spin = 0, L = { -1.2, -0.4, -0.95 }, Le = { -1, -0.2, 0.3 } },
		{ T = 0.27, Ease = "Linear", Waist = { -12, -6, 0 }, Neck = { 10, 6, 0 }, R = { 1.45, -0.25, -1.1 }, Re = { 1, 0.1, 0.6 }, Aim = { 0.1, 0.75, -0.7 }, Face = { 0, -0.6, -0.8 }, Spin = 0, L = { -0.85, -0.45, -1.3 }, Le = { -1, -0.2, 0.3 } },
		mix(THUG, { T = 0.42, Ease = "In" }), -- PÁ, na palma
	},
}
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
-- finca: de trás da cabeça até o chão, com o gancho para baixo, e puxa de volta
Moves.PeDeCabraA = { -- o ferro para no ombro, afunda um palmo e fica preso
	Weapon = "PeDeCabra", Length = 0.66, Hit = 0.17, Priority = ACTION, In = 0.05, Out = 0.12,
	Keys = {
		mix(THUG, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.045, Ease = "Out", Waist = { -2, -16, 0 }, Neck = { 4, 14, 0 }, R = { 1.45, 0.75, -1.25 }, Re = { 1, -0.2, 0.2 }, Aim = { 0.05, 0.8, -0.6 }, Face = { 0, -0.6, -0.8 }, Spin = 0, L = { -0.8, 0.2, -1.45 }, Le = { -0.9, -0.7, 0.1 },
			Root = { 1, 0, 0, 0, -0.05, 0.06 }, RF = { 0.52, 0.15 }, LF = { -0.5, -0.15, 0.2, 6 } },
		{ T = 0.1, Ease = "Linear", Waist = { 16, -18, -4 }, Neck = { -6, 14, 0 }, R = { 1.35, 2.2, 0.2 }, Re = { 1, -0.2, -0.6 }, Aim = { 0.05, 0.5, 0.86 }, Face = { 0, 0.86, -0.5 }, Spin = 0, L = { -0.7, 0.95, -1.45 }, Le = { -0.8, -1, 0 },
			Root = { 5, 0, 0, 0, 0.06, 0.15 }, RF = { 0.55, 0.35 }, LF = { -0.5, -0.4, 0.4, 10 } },
		{ T = 0.17, Ease = "In", Waist = { -20, 14, 0 }, Neck = { 12, -12, 0 }, R = { 0.58, 1.08, -1.72 }, Re = { 1, -0.6, 0.2 }, Aim = { -0.04, 0.3, -0.95 }, Face = { 0, -0.95, -0.3 }, Spin = 0, L = { -1.15, 0.15, -0.9 }, Le = { -1, -0.4, 0.6 },
			Root = { -4, 0, 0, 0, -0.28, -0.35 }, RF = { 0.6, 0.45, 0.16, -30 }, LF = { -0.58, -0.8 } },
		{ T = 0.25, Ease = "Out", Waist = { -27, 18, 0 }, Neck = { 16, -14, 0 }, R = { 0.46, 0.84, -1.78 }, Re = { 1, -0.4, 0.3 }, Aim = { -0.06, 0.16, -0.98 }, Face = { 0, -0.98, -0.16 }, Spin = 0, L = { -1.55, -0.2, -0.1 }, Le = { -1, 0, 0.8 },
			Root = { -6, 0, 0, 0, -0.36, -0.34 }, RF = { 0.6, 0.45, 0.22, -34 }, LF = { -0.58, -0.8 } },
		{ T = 0.35, Ease = "InOut", Waist = { -28, 16, 0 }, Neck = { 17, -12, 0 }, R = { 0.48, 0.77, -1.74 }, Re = { 1, -0.4, 0.3 }, Aim = { -0.06, 0.13, -0.98 }, Face = { 0, -0.98, -0.13 }, Spin = 0, L = { -1.45, -0.35, -0.4 }, Le = { -1, 0, 0.8 },
			Root = { -6, 0, 0, 0, -0.36, -0.32 }, RF = { 0.6, 0.45, 0.22, -34 }, LF = { -0.58, -0.8 } }, -- ficou preso
		{ T = 0.48, Ease = "Out", Waist = { -6, -24, 0 }, Neck = { 6, 20, 0 }, R = { 1.35, 0.05, -0.75 }, Re = { 1, 0.1, 0.8 }, Aim = { -0.2, 0.3, -0.93 }, Face = { 0, -0.6, -0.4 }, Spin = 0, L = { -0.75, -0.2, -1.4 }, Le = { -1, -0.2, 0.3 },
			Root = { 0, 0, 0, 0, -0.1, 0.05 }, RF = { 0.6, 0.3 }, LF = { -0.55, -0.4 } }, -- puxa
		mix(THUG, { T = 0.66, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- arromba: as duas mãos no ferro, de baixo para cima, como quem levanta uma porta de aço
Moves.PeDeCabraB = {
	Weapon = "PeDeCabra", Length = 0.66, Hit = 0.18, Priority = ACTION, In = 0.05, Out = 0.12,
	Keys = {
		mix(THUG, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.11, Ease = "Out", Waist = { -42, -26, 0 }, Neck = { 28, 20, 0 }, R = { 0.72, -1.0, -1.0 }, Re = { 1, 0.3, 0.8 }, Aim = { -0.52, -0.42, -0.74 }, Face = { 0, 0.87, -0.5 }, Spin = 0, L = { "T", 0.62 }, Le = { -1, 0.1, 0.2 },
			Root = { -4, 0, 0, 0, -0.62, 0.1 }, RF = { 0.7, 0.3 }, LF = { -0.65, -0.45 } },
		{ T = 0.18, Ease = "In", Waist = { -14, -12, 0 }, Neck = { 8, 10, 0 }, R = { 0.22, -0.25, -1.2 }, Re = { 1, 0, 0.6 }, Aim = { -0.24, 0.36, -0.9 }, Face = { 0, 0.93, 0.36 }, Spin = 0, L = { "T", 0.5 }, Le = { -1, -0.3, 0.1 },
			Root = { 0, 0, 0, 0, -0.24, -0.15 }, RF = { 0.7, 0.3, 0.06, -14 }, LF = { -0.65, -0.55 } },
		{ T = 0.27, Ease = "Out", Waist = { 12, -6, -4 }, Neck = { -8, 6, 0 }, R = { 0.02, 0.34, -1.22 }, Re = { 1, -0.4, 0.4 }, Aim = { 0.32, 0.94, -0.1 }, Face = { 0, 0.1, 1 }, Spin = 0, L = { "T", 0.5 }, Le = { -1, -0.4, 0 },
			Root = { 6, 0, 0, 0, 0.12, -0.05 }, RF = { 0.7, 0.3, 0.2, -30 }, LF = { -0.65, -0.55, 0.12, -14 } },
		{ T = 0.38, Ease = "InOut", Waist = { 14, -8, -5 }, Neck = { -8, 8, 0 }, R = { 0.04, 0.42, -1.18 }, Re = { 1, -0.4, 0.4 }, Aim = { 0.36, 0.93, -0.04 }, Face = { 0, 0.04, 1 }, Spin = 0, L = { "T", 0.5 }, Le = { -1, -0.4, 0 },
			Root = { 6, 0, 0, 0, 0.08, -0.05 }, RF = { 0.7, 0.3, 0.14, -24 }, LF = { -0.65, -0.55, 0.06, -8 } },
		mix(THUG, { T = 0.66, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- encolhe e protege a cabeça
Moves.PeDeCabraHurt = {
	Length = 0.58, Priority = HURT, In = 0.03, Out = 0.18,
	Keys = {
		{ T = 0, Waist = { -12, 0, 0 }, Neck = { -26, 0, 0 }, R = { 1.3, 0.6, -1.0 }, L = { -1.3, 0.6, -1.0 }, Re = { 1, -0.4, 0.2 }, Le = { -1, -0.4, 0.2 } },
		{ T = 0.1, Ease = "Out", Waist = { -18, 0, 0 }, Neck = { -36, 0, 0 }, R = { 0.72, 2.05, -1.0 }, L = { -0.72, 2.05, -1.0 }, Re = { 1, -0.4, 0.2 }, Le = { -1, -0.4, 0.2 } },
		{ T = 0.36, Ease = "InOut", Waist = { -16, 4, 0 }, Neck = { -30, 6, 0 }, R = { 0.72, 2.1, -0.95 }, L = { -0.72, 2.1, -0.95 }, Re = { 1, -0.4, 0.2 }, Le = { -1, -0.4, 0.2 } },
		{ T = 0.47, Ease = "In", Waist = { -9, 2, 0 }, Neck = { -10, 3, 0 }, R = { 1.35, 0.55, -1.15 }, L = { -1.35, 0.55, -1.15 }, Re = { 1, -0.4, 0.2 }, Le = { -1, -0.4, 0.2 } },
		{ T = 0.58, Ease = "Out", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.45, -0.6, -0.5 }, L = { -1.45, -0.6, -0.5 }, Re = { 1, -0.4, 0.2 }, Le = { -1, -0.4, 0.2 } },
	},
}

---------------------------------------------------------------------
-- Estilingue
---------------------------------------------------------------------

-- o moleque: a forquilha na frente da barriga e a borracha meio esticada, pronto para aprontar. Pull = quanto a borracha está na mão esquerda
local BRAT = { Waist = { -8, 18, 0 }, Neck = { 6, -16, 6 }, R = { 0.42, -0.42, -1.42 }, Re = { 1, -0.3, 0.6 }, Aim = { -0.12, 0.96, -0.26 }, Face = { 0, -0.2, -1 }, Spin = 0,
	L = { -0.42, 0.42, -0.98 }, Le = { -1, 0, 0.3 }, Pull = 1 }

Moves.EstilingueDraw = {
	Weapon = "Estilingue", Length = 0.44, Show = 0.06, Priority = DRAW, In = 0.05, Out = 0.1,
	Keys = {
		{ T = 0, Waist = { -4, -14, 0 }, Neck = { 0, 18, 0 }, R = { 1.3, -0.75, 0.6 }, Re = { 1, 0.1, 1 }, Aim = { 0, 0.8, 0.6 }, Face = { 0, 0.6, -0.8 }, Spin = 0, L = { -1.0, 0.0, -1.1 }, Le = { -1, -0.2, 0.3 }, Pull = 0 },
		{ T = 0.07, Ease = "InOut", Waist = { -4, -4, 0 }, Neck = { 0, 8, 2 }, R = { 1.9, -0.35, -0.45 }, Re = { 1, 0.1, 0.8 }, Aim = { 0.25, 0.8, -0.55 }, Face = { 0, 0.5, -0.86 }, Spin = 0, L = { -0.6, 0.5, -1.35 }, Le = { -1, -0.3, 0.3 }, Pull = 0 },
		{ T = 0.14, Ease = "Linear", Waist = { -4, 14, 0 }, Neck = { 2, -12, 4 }, R = { 0.55, -0.05, -1.62 }, Re = { 1, -0.3, 0.6 }, Aim = { -0.05, 1, -0.1 }, Face = { 0, 0, -1 }, Spin = 0, L = { 0.0, 1.05, -1.35 }, Le = { -1, -0.4, 0.2 }, Pull = 1 },
		{ T = 0.22, Ease = "Out", Waist = { -4, 26, 0 }, Neck = { 2, -22, 6 }, R = { 0.6, -0.02, -1.72 }, Re = { 1, -0.3, 0.6 }, Aim = { 0.02, 1, -0.2 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.62, 0.98, -0.62 }, Le = { -1, 0, 0.3 }, Pull = 1 }, -- nhec
		{ T = 0.29, Ease = "InOut", Waist = { -5, 18, 0 }, Neck = { 2, -16, 6 }, R = { 0.55, -0.1, -1.62 }, Re = { 1, -0.3, 0.6 }, Aim = { -0.05, 1, -0.1 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.2, 0.95, -1.05 }, Le = { -1, 0, 0.3 }, Pull = 1 },
		{ T = 0.36, Ease = "Out", Waist = { -5, 28, 0 }, Neck = { 2, -24, 6 }, R = { 0.6, -0.1, -1.7 }, Re = { 1, -0.3, 0.6 }, Aim = { 0.02, 1, -0.2 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.66, 0.85, -0.6 }, Le = { -1, 0, 0.3 }, Pull = 1 }, -- nhec
		mix(BRAT, { T = 0.44, Ease = "InOut" }),
	},
}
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
-- em pé: puxa até a bochecha, solta, e a forquilha cai para a frente
Moves.EstilingueA = {
	Weapon = "Estilingue", Length = 0.62, Hit = 0.17, Priority = ACTION, In = 0.05, Out = 0.12,
	Keys = {
		mix(BRAT, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.12, Ease = "Out", Waist = { 0, 44, 0 }, Neck = { 0, -38, 8 }, R = { 0.42, 0.45, -2.22 }, Re = { 1, -0.6, 0.2 }, Aim = { 0, 1, 0 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.62, 1.55, -0.72 }, Le = { -1, 0.2, 0.5 }, Pull = 1,
			Root = { 0, 0, 0, 0, -0.14, 0.05 }, RF = { 0.55, -0.45 }, LF = { -0.62, 0.45 } },
		{ T = 0.17, Ease = "Linear", Waist = { 0, 46, 0 }, Neck = { 0, -40, 8 }, R = { 0.42, 0.45, -2.24 }, Re = { 1, -0.6, 0.2 }, Aim = { 0, 1, 0.02 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.68, 1.55, -0.62 }, Le = { -1, 0.2, 0.5 }, Pull = 1,
			Root = { 0, 0, 0, 0, -0.16, 0.08 }, RF = { 0.55, -0.45 }, LF = { -0.62, 0.45 } },
		{ T = 0.21, Ease = "Out", Waist = { 4, 52, 0 }, Neck = { 0, -44, 8 }, R = { 0.44, 0.6, -2.12 }, Re = { 1, -0.6, 0.2 }, Aim = { 0, 1, 0.05 }, Face = { 0, 0, -1 }, Spin = -35, L = { -1.35, 1.62, 0.25 }, Le = { -1, 0, 0.6 }, Pull = 0,
			Root = { 0, 0, 0, 0, -0.14, 0.1 }, RF = { 0.55, -0.45 }, LF = { -0.62, 0.45 } },
		{ T = 0.3, Ease = "Out", Waist = { 4, 52, 0 }, Neck = { 0, -44, 6 }, R = { 0.44, 0.5, -2.1 }, Re = { 1, -0.6, 0.2 }, Aim = { 0, 1, 0.05 }, Face = { 0, 0, -1 }, Spin = -75, L = { -1.45, 1.4, 0.3 }, Le = { -1, 0, 0.6 }, Pull = 0,
			Root = { 0, 0, 0, 0, -0.1, 0.08 }, RF = { 0.55, -0.4 }, LF = { -0.62, 0.4 } },
		mix(BRAT, { T = 0.62, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- deitado: a forquilha de lado, na altura do peito, e o corpo agachado
Moves.EstilingueB = {
	Weapon = "Estilingue", Length = 0.62, Hit = 0.17, Priority = ACTION, In = 0.05, Out = 0.12,
	Keys = {
		mix(BRAT, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.12, Ease = "Out", Waist = { -14, 40, 8 }, Neck = { 10, -34, -4 }, R = { 1.1, 0.62, -2.0 }, Re = { 1, 0.4, 0.2 }, Aim = { -1, 0.12, 0 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.55, 0.72, -0.72 }, Le = { -1, 0.2, 0.5 }, Pull = 1,
			Root = { 0, 0, 0, 0, -0.5, 0 }, RF = { 0.75, -0.5 }, LF = { -0.75, 0.5, 0.1, -20 } },
		{ T = 0.17, Ease = "Linear", Waist = { -14, 42, 8 }, Neck = { 10, -36, -4 }, R = { 1.1, 0.62, -2.02 }, Re = { 1, 0.4, 0.2 }, Aim = { -1, 0.12, 0.02 }, Face = { 0, 0, -1 }, Spin = 0, L = { -0.6, 0.72, -0.62 }, Le = { -1, 0.2, 0.5 }, Pull = 1,
			Root = { 0, 0, 0, 0, -0.52, 0.02 }, RF = { 0.75, -0.5 }, LF = { -0.75, 0.5, 0.1, -20 } },
		{ T = 0.21, Ease = "Out", Waist = { -10, 48, 6 }, Neck = { 8, -42, -4 }, R = { 1.12, 0.7, -1.9 }, Re = { 1, 0.4, 0.2 }, Aim = { -1, 0.12, 0.05 }, Face = { 0, 0, -1 }, Spin = -35, L = { -1.4, 0.75, 0.25 }, Le = { -1, 0, 0.6 }, Pull = 0,
			Root = { 0, 0, 0, 0, -0.48, 0.05 }, RF = { 0.75, -0.5 }, LF = { -0.75, 0.5, 0.1, -20 } },
		{ T = 0.3, Ease = "Out", Waist = { -10, 48, 6 }, Neck = { 8, -42, -4 }, R = { 1.12, 0.66, -1.9 }, Re = { 1, 0.4, 0.2 }, Aim = { -1, 0.12, 0.05 }, Face = { 0, 0, -1 }, Spin = -70, L = { -1.5, 0.6, 0.28 }, Le = { -1, 0, 0.6 }, Pull = 0,
			Root = { 0, 0, 0, 0, -0.36, 0.04 }, RF = { 0.72, -0.42 }, LF = { -0.72, 0.42, 0.06, -12 } },
		mix(BRAT, { T = 0.62, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- a pedrada: a mão na testa
Moves.EstilingueHurt = {
	Length = 0.56, Priority = HURT, In = 0.03, Out = 0.18,
	Keys = {
		{ T = 0, Waist = { 8, 0, 0 }, Neck = { 26, -8, -8 }, R = { 1.5, -0.1, -0.7 }, L = { -1.5, -0.1, -0.7 }, Le = { -1, -0.3, 0 } },
		{ T = 0.07, Ease = "Out", Waist = { 14, -6, -4 }, Neck = { 34, -12, -12 }, R = { 1.7, 0.3, -0.5 }, L = { -1.3, 0.8, -0.9 }, Le = { -1, -0.3, 0 } },
		{ T = 0.18, Ease = "InOut", Waist = { -6, 6, 4 }, Neck = { -10, 4, 8 }, R = { 1.5, -0.6, -0.3 }, L = { -0.62, 2.0, -0.98 }, Le = { -1, -0.3, 0 } },
		{ T = 0.38, Ease = "InOut", Waist = { -8, 4, 4 }, Neck = { -12, -4, 8 }, R = { 1.45, -0.75, -0.25 }, L = { -0.62, 1.98, -0.98 }, Le = { -1, -0.3, 0 } },
		{ T = 0.56, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.4, -0.85, -0.2 }, L = { -1.35, -0.6, -0.5 }, Le = { -1, -0.3, 0 } },
	},
}

---------------------------------------------------------------------
-- Taco de Alumínio
---------------------------------------------------------------------

-- o rebatedor: as duas mãos perto da orelha e a ponta do taco rodando
local BATTER = { Waist = { -8, -30, 0 }, Neck = { 6, 28, 0 }, R = { 0.95, 0.9, -0.82 }, Re = { 1, 0, 0.6 }, Aim = { 0.4, 0.9, 0.16 }, Spin = 0, L = { "T", -0.8 }, Le = { -0.5, -1, -0.2 } }

Moves.TacoAluminioDraw = {
	Weapon = "TacoAluminio", Length = 0.45, Show = 0, Priority = DRAW, In = 0.05, Out = 0.1,
	Keys = {
		{ T = 0, Waist = { -20, -34, -10 }, Neck = { 8, 20, 0 }, R = { 1.45, -0.8, 0.3 }, Re = { 1, 0.2, 0.6 }, Aim = { 0.46, -0.63, 0.62 }, Spin = 0, L = { -0.85, 0.05, -1.35 }, Le = { -1, -0.4, 0 } },
		{ T = 0.14, Ease = "Out", Waist = { -22, -40, -12 }, Neck = { 8, 24, 0 }, R = { 1.5, -0.7, 0.42 }, Re = { 1, 0.2, 0.6 }, Aim = { 0.5, -0.65, 0.57 }, Spin = 0, L = { 0.1, -0.1, -1.35 }, Le = { -1, -0.4, 0 } }, -- pesa
		{ T = 0.32, Ease = "InOut", Waist = { 6, -26, 4 }, Neck = { 0, 24, 0 }, R = { 1.35, 0.95, -0.7 }, Re = { 1, 0, 0.6 }, Aim = { 0.72, 0.68, 0.1 }, Spin = 0, L = { "T", -0.8 }, Le = { -0.5, -1, -0.2 } },
		mix(BATTER, { T = 0.45, Ease = "Out" }),
	},
}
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
-- o pião: o corpo inteiro dá a volta com o taco esticado, porque ele acerta todo mundo em volta
Moves.TacoAluminioA = {
	Weapon = "TacoAluminio", Length = 0.86, Hit = 0.19, Priority = ACTION, In = 0.05, Out = 0.12, Trail = { 0.13, 0.5 }, Sweep = { 0.15, 0.45 }, -- Sweep: cada um apanha quando o taco passa por ele
	Keys = {
		mix(BATTER, { T = 0, Turn = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.11, Ease = "Out", Turn = -34, Waist = { -6, -34, -6 }, Neck = { 6, 40, 0 }, R = { 1.3, 0.55, -0.6 }, Re = { 1, 0.1, 0.6 }, Aim = { 0.72, 0.3, 0.6 }, Spin = 0, L = { "T", -0.8 }, Le = { -0.6, -1, 0 },
			Root = { 0, 0, 0, 0, -0.36, 0 }, RF = { 0.7, 0.2 }, LF = { -0.7, -0.2 } },
		{ T = 0.19, Ease = "In", Turn = 24, Waist = { -6, 6, 2 }, Neck = { 4, 10, 0 }, R = { 0.42, 0.22, -1.72 }, Re = { 1, -0.4, 0.4 }, Aim = { 0.24, -0.04, -0.97 }, Spin = 0, L = { "T", -0.8 }, Le = { -1, -0.5, 0.2 },
			Root = { 0, 0, 4, 0, -0.42, 0 }, RF = { 0.75, 0.3, 0.1, -20 }, LF = { -0.75, -0.3 } },
		{ T = 0.42, Ease = "Linear", Turn = 306, Waist = { -6, 22, 2 }, Neck = { 4, -20, 0 }, R = { 0.1, 0.24, -1.78 }, Re = { 1, -0.4, 0.4 }, Aim = { 0.0, -0.02, -1 }, Spin = 0, L = { "T", -0.8 }, Le = { -1, -0.5, 0.2 },
			Root = { 0, 0, 4, 0, -0.36, 0 }, RF = { 0.7, 0.3, 0.16, -26 }, LF = { -0.7, -0.3 } },
		{ T = 0.56, Ease = "Out", Turn = 384, Waist = { 0, 12, 4 }, Neck = { 2, -18, 0 }, R = { -0.3, 0.5, -1.5 }, Re = { 1, -0.4, 0.2 }, Aim = { -0.75, 0.36, -0.55 }, Spin = 0, L = { "T", -0.72 }, Le = { -1, -0.5, 0.3 },
			Root = { 2, 0, 0, 0, -0.22, 0 }, RF = { 0.7, 0.35 }, LF = { -0.7, -0.35 } }, -- tonteia
		{ T = 0.7, Ease = "InOut", Turn = 362, Waist = { -4, 0, 0 }, Neck = { 4, 0, 0 }, R = { 0.55, 0.72, -1.3 }, Re = { 1, -0.4, 0.4 }, Aim = { 0.2, 0.96, -0.2 }, Spin = 0, L = { "T", -0.72 }, Le = { -0.8, -1, 0 },
			Root = { 0, 0, 0, 0, -0.08, 0 }, RF = { 0.6, 0.12 }, LF = { -0.6, -0.12 } },
		mix(BATTER, { T = 0.86, Ease = "InOut", Turn = 360, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- a marretada: sobe nas pontas dos pés, desce no chão e o taco fica zunindo na mão
Moves.TacoAluminioB = {
	Weapon = "TacoAluminio", Length = 0.86, Hit = 0.21, Priority = ACTION, In = 0.05, Out = 0.12,
	Keys = {
		mix(BATTER, { T = 0, Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
		{ T = 0.13, Ease = "Out", Waist = { 18, -6, 0 }, Neck = { -8, 6, 0 }, R = { 0.15, 2.22, -0.22 }, Re = { 1, 0, -0.6 }, Aim = { 0.05, 0.55, 0.83 }, Spin = 0, L = { "T", -0.5 }, Le = { -1, 0, -0.6 },
			Root = { 6, 0, 0, 0, 0.3, 0.1 }, RF = { 0.55, 0.15, 0.34, -40 }, LF = { -0.55, -0.1, 0.34, -40 } },
		{ T = 0.175, Ease = "In", Waist = { -6, -2, 0 }, Neck = { 4, 2, 0 }, R = { 0.26, 1.72, -1.5 }, Re = { 1, 0, 0 }, Aim = { 0.02, 0.86, -0.5 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0 },
			Root = { 0, 0, 0, 0, 0, -0.06 }, RF = { 0.7, 0.18, 0.16, -20 }, LF = { -0.7, -0.15, 0.16, -20 } },
		{ T = 0.21, Ease = "Linear", Waist = { -38, 0, 0 }, Neck = { 26, 0, 0 }, R = { 0.12, -0.78, -1.72 }, Re = { 1, 0, 0.4 }, Aim = { 0, -0.27, -0.96 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -8, 0, 0, 0, -0.75, -0.25 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } },
		{ T = 8 / 30, Ease = "Out", Waist = { -30, 0, 3 }, Neck = { 22, 0, -4 }, R = { 0.14, -0.62, -1.8 }, Re = { 1, 0, 0.4 }, Aim = { 0.08, -0.16, -0.98 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -7, 0, 0, 0, -0.62, -0.25 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } }, -- quica
		{ T = 9 / 30, Ease = "Linear", Waist = { -32, 0, -4 }, Neck = { 22, 0, 6 }, R = { 0.1, -0.78, -1.76 }, Re = { 1, 0, 0.4 }, Aim = { -0.1, -0.3, -0.95 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -7, 0, 0, 0, -0.64, -0.24 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } }, -- TÓIM
		{ T = 10 / 30, Ease = "Linear", Waist = { -31, 0, 4 }, Neck = { 22, 0, -6 }, R = { 0.16, -0.7, -1.78 }, Re = { 1, 0, 0.4 }, Aim = { 0.1, -0.24, -0.96 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -7, 0, 0, 0, -0.62, -0.23 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } },
		{ T = 11 / 30, Ease = "Linear", Waist = { -30, 0, -3 }, Neck = { 21, 0, 5 }, R = { 0.1, -0.76, -1.76 }, Re = { 1, 0, 0.4 }, Aim = { -0.07, -0.28, -0.96 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -6, 0, 0, 0, -0.6, -0.22 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } },
		{ T = 12 / 30, Ease = "Linear", Waist = { -29, 0, 2 }, Neck = { 20, 0, -3 }, R = { 0.15, -0.71, -1.78 }, Re = { 1, 0, 0.4 }, Aim = { 0.05, -0.25, -0.97 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -6, 0, 0, 0, -0.58, -0.21 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } },
		{ T = 14 / 30, Ease = "InOut", Waist = { -28, 0, 0 }, Neck = { 20, 0, 0 }, R = { 0.13, -0.72, -1.78 }, Re = { 1, 0, 0.4 }, Aim = { 0, -0.27, -0.96 }, Spin = 0, L = { "T", -0.62 }, Le = { -1, 0, 0.4 },
			Root = { -5, 0, 0, 0, -0.55, -0.2 }, RF = { 0.85, 0.2 }, LF = { -0.85, -0.2 } },
		{ T = 0.66, Ease = "InOut", Waist = { -6, -16, 0 }, Neck = { 6, 14, 0 }, R = { 0.85, 0.5, -1.35 }, Re = { 1, -0.2, 0.6 }, Aim = { 0.3, 0.9, -0.3 }, Spin = 0, L = { "T", -0.8 }, Le = { -0.7, -1, -0.1 },
			Root = { 0, 0, 0, 0, -0.14, 0 }, RF = { 0.65, 0.1 }, LF = { -0.65, -0.1 } },
		mix(BATTER, { T = 0.86, Ease = "InOut", Root = { 0, 0, 0 }, RF = STAND_R, LF = STAND_L }),
	},
}
-- fica vibrando como um sino
Moves.TacoAluminioHurt = {
	Length = 0.6, Priority = HURT, In = 0.03, Out = 0.16,
	Keys = {
		{ T = 0, Waist = { 0, 0, 16 }, Neck = { 0, 0, -22 }, R = { 1.75, -0.2, -0.3 }, L = { -1.75, -0.2, -0.3 } },
		{ T = 2 / 30, Ease = "InOut", Waist = { 0, 0, -16 }, Neck = { 0, 0, 24 }, R = { 1.85, 0.1, -0.3 }, L = { -1.85, 0.1, -0.3 } },
		{ T = 4 / 30, Ease = "InOut", Waist = { 0, 0, 13 }, Neck = { 0, 0, -20 }, R = { 1.8, 0, -0.3 }, L = { -1.8, 0, -0.3 } },
		{ T = 6 / 30, Ease = "InOut", Waist = { 0, 0, -11 }, Neck = { 0, 0, 16 }, R = { 1.8, 0.05, -0.3 }, L = { -1.8, 0.05, -0.3 } },
		{ T = 8 / 30, Ease = "InOut", Waist = { 0, 0, 8 }, Neck = { 0, 0, -12 }, R = { 1.75, -0.05, -0.3 }, L = { -1.75, -0.05, -0.3 } },
		{ T = 10 / 30, Ease = "InOut", Waist = { 0, 0, -6 }, Neck = { 0, 0, 8 }, R = { 1.7, -0.15, -0.3 }, L = { -1.7, -0.15, -0.3 } },
		{ T = 0.6, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.45, -0.8, -0.2 }, L = { -1.45, -0.8, -0.2 } },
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

Moves.PistolaDraw = {
	Weapon = "Pistola", Length = 0.42, Show = 0, Priority = DRAW, In = 0.04, Out = 0.1,
	Keys = {
		{ T = 0, Waist = { -6, -10, -4 }, Neck = { 2, 8, 0 }, R = { 1.62, -0.62, -0.15 }, Re = { 1, 0, 0.8 }, Aim = { 0.05, -0.75, -0.66 }, Face = { 0, 0.66, -0.75 }, Spin = 0, Slip = { 0, 0, 0 }, L = { -1.35, -0.5, -0.5 }, Le = { -1, 0, 0.4 } },
		{ T = 0.08, Ease = "Out", Waist = { -4, -8, -2 }, Neck = { 0, 6, 0 }, R = { 1.6, -0.1, -1.05 }, Re = { 1, 0, 0.8 }, Aim = { 0, 0, -1 }, Face = { 0, 1, 0 }, Spin = 0, Slip = { 0.8, 0, 0 }, L = { -1.3, -0.3, -0.8 }, Le = { -1, 0, 0.4 } },
		{ T = 0.3, Ease = "Linear", Waist = { 0, 2, 0 }, Neck = { -4, -2, 0 }, R = { 1.5, 0.42, -1.3 }, Re = { 1, -0.4, 0.5 }, Aim = { 0, 0.45, -0.9 }, Face = { 0, 0.9, 0.45 }, Spin = 720, Slip = { 0.85, 0, 0 }, L = { -0.6, 0.0, -1.25 }, Le = { -1, -0.4, 0.2 } }, -- duas voltas no dedo
		mix(HERO, { T = 0.42, Ease = "Out", Spin = 720, Slip = { 0, 0, 0 } }),
	},
}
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
local function shot(turn: number, tilt: number): any
	return {
		Weapon = "Pistola", Length = 0.36, Hit = 0.05, Priority = ACTION, In = 0.03, Out = 0.05,
		Keys = {
			mix(SIGHT, { T = 0, Root = { 0, 0, 0 }, RF = { 0.6, 0.35 }, LF = { -0.55, -0.4 } }),
			mix(SIGHT, { T = 0.05, Ease = "Linear", Root = { 0, 0, 0, 0, -0.1, 0 }, RF = { 0.6, 0.35 }, LF = { -0.55, -0.4 } }),
			mix(SIGHT, { T = 0.1, Ease = "Out", Waist = { 8, turn, 0 }, Neck = { -4, -turn, 5 }, R = { 0.4 + tilt, 1.12, -1.5 }, L = { -0.14 + tilt, 0.92, -1.32 }, Aim = { tilt, 0.62, -0.78 }, Face = { 0, 0.78, 0.62 },
				Root = { 3, 0, 0, 0, -0.08, 0.14 }, RF = { 0.6, 0.35 }, LF = { -0.55, -0.4 } }),
			mix(SIGHT, { T = 0.22, Ease = "InOut", Waist = { -6, 0, 0 }, R = { 0.34, 0.66, -1.8 }, L = { -0.2, 0.53, -1.62 }, Aim = { 0, -0.06, -1 }, Face = { 0, 1, -0.06 },
				Root = { 0, 0, 0, 0, -0.1, 0 }, RF = { 0.6, 0.35 }, LF = { -0.55, -0.4 } }),
			mix(SIGHT, { T = 0.36, Ease = "InOut", Root = { 0, 0, 0 }, RF = { 0.6, 0.35 }, LF = { -0.55, -0.4 } }),
		},
	}
end
Moves.PistolaA = shot(-6, 0.12)
Moves.PistolaB = shot(8, -0.12)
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
-- choque: treme com os braços abertos
Moves.PistolaHurt = {
	Length = 0.46, Priority = HURT, In = 0.02, Out = 0.14,
	Keys = {
		{ T = 0, Waist = { 10, 0, 0 }, Neck = { 16, 0, 0 }, R = { 2.1, 0.7, -0.4 }, L = { -2.1, 0.7, -0.4 } },
		{ T = 2 / 30, Ease = "Linear", Waist = { 4, 8, 5 }, Neck = { 10, -10, -6 }, R = { 2.0, 1.25, -0.5 }, L = { -2.1, 0.4, -0.4 } },
		{ T = 4 / 30, Ease = "Linear", Waist = { 10, -8, -5 }, Neck = { 16, 10, 6 }, R = { 2.1, 0.4, -0.4 }, L = { -2.0, 1.25, -0.5 } },
		{ T = 6 / 30, Ease = "Linear", Waist = { 4, 6, 4 }, Neck = { 10, -8, -5 }, R = { 2.0, 1.1, -0.5 }, L = { -2.1, 0.5, -0.4 } },
		{ T = 0.46, Ease = "InOut", Waist = { 0, 0, 0 }, Neck = { 0, 0, 0 }, R = { 1.45, -0.8, -0.2 }, L = { -1.45, -0.8, -0.2 } },
	},
}

---------------------------------------------------------------------
-- As armas: para que lado cada modelo fica na mão, e os nomes dos movimentos
--   Axis      "Y" = a ponta é o +Y do modelo (tacos, pé de cabra, forquilha); "Z" = o -Z (cano, bico do chinelo)
--   Slip      onde a mão pega (studs, no quadro da arma); Pivot = em volta de onde ela gira no dedo
--   Tip, Base a ponta e o começo do rastro (studs da mão, para o lado da ponta)
--   Body      a grossura dela, para o teste que não deixa a arma entrar no corpo: pedaços { do, até, raio, altura? } em studs da mão
---------------------------------------------------------------------

---------------------------------------------------------------------
-- A cara de cada arma no ar e no alvo
---------------------------------------------------------------------

type Shape = { any }
local INK, WHITE = { 40, 28, 56 }, { 255, 255, 255 }

-- n quadrados girados = uma estrela de briga; os tamanhos diferentes deixam as pontas desiguais
local function star(out: { Shape }, sizes: { number }, turn: number, grow: number, color: { number })
	for i, size in sizes do
		table.insert(out, { "Box", 0, 0, size + grow, size + grow, turn + (i - 1) * 90 / #sizes, color })
	end
end

-- uma linha de (x1, y1) a (x2, y2)
local function line(out: { Shape }, x1: number, y1: number, x2: number, y2: number, thick: number, color: { number })
	local long = math.sqrt((x2 - x1) ^ 2 + (y2 - y1) ^ 2) + thick * 0.6
	table.insert(out, { "Oval", (x1 + x2) / 2, (y1 + y2) / 2, long, thick, math.deg(math.atan2(y2 - y1, x2 - x1)), color })
end

local function shapes(draw: ({ Shape }) -> ()): { Shape }
	local out: { Shape } = {}
	draw(out)
	return out
end

-- a estrela de gibi, torta
local POW = shapes(function(out)
	star(out, { 0.72, 0.6, 0.68 }, 8, 0.1, INK)
	star(out, { 0.72, 0.6, 0.68 }, 8, 0, { 255, 196, 40 })
	star(out, { 0.42, 0.34, 0.4 }, 20, 0, WHITE)
end)
-- a marca da sola: o chinelo inteiro carimbado, com a tira
local SOLE = shapes(function(out)
	for _, layer in { { 0.07, INK }, { 0, { 58, 186, 92 } } } do
		local grow, color = layer[1], layer[2]
		table.insert(out, { "Oval", 0, -0.2, 0.46 + grow, 0.56 + grow, 0, color })
		table.insert(out, { "Oval", 0, 0.24, 0.37 + grow, 0.48 + grow, 0, color })
		table.insert(out, { "Box", 0, 0.02, 0.33 + grow, 0.36, 0, color })
	end
	for i = -1, 2 do
		table.insert(out, { "Oval", 0, 0.12 + i * 0.09, 0.25, 0.035, 0, { 140, 232, 150 } })
	end
	line(out, 0, -0.34, -0.2, -0.04, 0.085, { 255, 210, 62 })
	line(out, 0, -0.34, 0.2, -0.04, 0.085, { 255, 210, 62 })
	for _, side in { -1, 1 } do -- os risquinhos do estalo
		line(out, side * 0.36, -0.3, side * 0.48, -0.4, 0.05, WHITE)
		line(out, side * 0.36, 0.02, side * 0.5, 0.02, 0.05, WHITE)
		line(out, side * 0.32, 0.34, side * 0.44, 0.44, 0.05, WHITE)
	end
end)
-- a madeira estalando: oito lascas soltas, cada uma de um tamanho e meio torta, abrindo em volta da pancada
local BONK = shapes(function(out)
	local WOOD = { { 238, 180, 108 }, { 204, 130, 62 }, { 150, 92, 46 } }
	for i, chip in { { 8, 0.34, 0.28, 0.1, 9 }, { 50, 0.34, 0.17, 0.075, -14 }, { 97, 0.33, 0.27, 0.09, 7 }, { 141, 0.34, 0.15, 0.08, 16 },
		{ 184, 0.33, 0.26, 0.1, -8 }, { 229, 0.33, 0.18, 0.07, 13 }, { 275, 0.33, 0.28, 0.085, -10 }, { 318, 0.34, 0.16, 0.08, -15 } } do
		local a, long, thick, turn = math.rad(chip[1]), chip[3], chip[4], chip[1] + chip[5] -- para onde voa, o tamanho e para onde aponta
		for _, layer in { { 0.05, INK }, { 0, WOOD[(i - 1) % 3 + 1] } } do
			table.insert(out, { "Box", math.cos(a) * chip[2], math.sin(a) * chip[2], long + layer[1], thick + layer[1], turn, layer[2] })
		end
	end
	star(out, { 0.24, 0.22, 0.23 }, 0, 0.05, INK)
	star(out, { 0.24, 0.22, 0.23 }, 0, 0, { 255, 244, 214 })
end)
-- três riscos de ferro
local CLAW = shapes(function(out)
	for i = -1, 1 do
		local x = i * 0.24
		local half = if i == 0 then 0.48 else 0.36
		line(out, x + half * 0.42, -half, x - half * 0.42, half, 0.135, INK)
		line(out, x + half * 0.42, -half, x - half * 0.42, half, 0.09, { 232, 48, 48 })
		line(out, x + half * 0.36, -half * 0.86, x - half * 0.36, half * 0.86, 0.034, { 236, 240, 248 })
	end
end)
-- o alvo de tiro: na mosca
local BULL = shapes(function(out)
	for i, size in { 0.86, 0.78, 0.56, 0.34, 0.14 } do
		table.insert(out, { "Oval", 0, 0, size, size, 0, ({ INK, { 70, 150, 255 }, WHITE, { 70, 150, 255 }, WHITE })[i] })
	end
	for i = 0, 3 do
		local a = math.rad(i * 90 + 45)
		line(out, math.cos(a) * 0.44, math.sin(a) * 0.44, math.cos(a) * 0.5, math.sin(a) * 0.5, 0.06, { 255, 140, 40 })
	end
end)
-- o brilho do metal: comprido e fino, com um menor cruzado
local CLANG = shapes(function(out)
	for _, layer in { { 0.05, INK }, { 0, { 206, 224, 246 } } } do
		local grow, color = layer[1], layer[2]
		table.insert(out, { "Oval", 0, 0, 0.15 + grow, 1 + grow, 0, color })
		table.insert(out, { "Oval", 0, 0, 1 + grow, 0.15 + grow, 0, color })
		table.insert(out, { "Oval", 0, 0, 0.11 + grow, 0.56 + grow, 45, color })
		table.insert(out, { "Oval", 0, 0, 0.11 + grow, 0.56 + grow, -45, color })
	end
	table.insert(out, { "Oval", 0, 0, 0.24, 0.24, 0, WHITE })
end)
-- três raios tortos
local BUZZ = shapes(function(out)
	for _, layer in { { 0.12, INK }, { 0.07, { 46, 230, 214 } }, { 0.028, WHITE } } do
		for i = 0, 2 do
			local a = math.rad(i * 120 - 90)
			local c, s = math.cos(a), math.sin(a)
			local last = { 0.03, 0 }
			for _, p in { { 0.17, 0.09 }, { 0.27, -0.08 }, { 0.48, 0.05 } } do
				line(out, last[1] * c - last[2] * s, last[1] * s + last[2] * c, p[1] * c - p[2] * s, p[1] * s + p[2] * c, layer[1], layer[2])
				last = p
			end
		end
	end
end)

local Kits: { [string]: any } = {
	Soco = { Axis = "Y", Draw = "SocoDraw", Guard = "SocoGuard", GuardTime = 1.6, Strikes = { "SocoA", "SocoB" }, Hurt = "SocoHurt",
		Trail = { Color = { { 255, 255, 255 }, { 255, 226, 130 } }, Alpha = 0.35, Life = 0.12, Thin = 0.3, Strips = { { 0.1, 0.24 }, { -0.24, -0.1 } } },
		Mark = { Size = 2.3, Life = 0.26, Show = "Pop", Shapes = POW }, Word = { 255, 214, 74 }, Pause = 0.05, Air = { 0.3, 1.5 } },
	Chinelo = { Axis = "Z", Slip = { 0, 0, -0.55 }, Tip = 1.35, Base = -0.2, Body = { { 0, 1.35, 0.25 } },
		Draw = "ChineloDraw", Hold = "ChineloHold", Run = "ChineloRun", Strikes = { "ChineloA", "ChineloB" }, Hurt = "ChineloHurt",
		Trail = { Color = { { 120, 222, 80 }, { 255, 210, 62 } }, Alpha = 0.25, Life = 0.2, Thin = 0.35, Strips = { { -0.42, 0.42 } } }, -- vai no chinelo que voa
		Mark = { Size = 2.7, Life = 0.55, Show = "Stamp", Shapes = SOLE }, Word = { 140, 240, 120 }, Pause = 0.06 },
	TacoMadeira = { Axis = "Y", Tip = 2.75, Base = 1.2, Body = { { 0.3, 1, 0.13 }, { 1, 2.7, 0.24 } },
		Draw = "TacoMadeiraDraw", Hold = "TacoMadeiraHold", Run = "TacoMadeiraRun", Strikes = { "TacoMadeiraA", "TacoMadeiraB" }, Hurt = "TacoMadeiraHurt",
		Trail = { Color = { { 255, 236, 196 }, { 226, 138, 62 } }, Alpha = 0.2, Life = 0.14, Thin = 0.1, Strips = { { 2.05, 2.75 }, { 1.62, 1.74 } } }, -- o risco grosso da ponta e um fino por dentro
		Mark = { Size = 2.9, Life = 0.3, Show = "Burst", Shapes = BONK }, Word = { 255, 190, 104 }, Pause = 0.07, Air = { 0.4, 0.95 },
		Bits = { 5, { 0.1, 0.42, 0.14 }, { { 222, 160, 88 }, { 150, 92, 46 } } } },
	PeDeCabra = { Axis = "Y", Slip = { 0, -0.3, 0 }, Tip = 2.5, Base = 1.9, Body = { { 0.3, 2.5, 0.14 } },
		Draw = "PeDeCabraDraw", Hold = "PeDeCabraHold", Run = "PeDeCabraRun", Strikes = { "PeDeCabraA", "PeDeCabraB" }, Hurt = "PeDeCabraHurt",
		Trail = { Color = { { 255, 92, 84 }, { 178, 184, 194 } }, Alpha = 0.1, Life = 0.2, Thin = 0.2, Strips = { { 2.3, 2.5 }, { 1.85, 1.97 } } },
		Mark = { Size = 3, Life = 0.32, Show = "Slash", Shapes = CLAW }, Word = { 255, 116, 104 }, Pause = 0.07, Air = { 0.35, 1.2 }, Sparks = true },
	Estilingue = { Axis = "Y", Tip = 1.5, Base = 1.0, Body = { { 0.3, 0.6, 0.16 }, { 0.6, 1.5, 0.3 } },
		Draw = "EstilingueDraw", Hold = "EstilingueHold", Run = "EstilingueRun", Strikes = { "EstilingueA", "EstilingueB" }, Hurt = "EstilingueHurt",
		Fork = { { 0.5, 1.35, 0.05 }, { -0.5, 1.35, 0.05 } }, Band = { 255, 140, 40 }, -- a borracha até a mão esquerda
		Trail = { Color = { { 255, 255, 255 }, { 70, 150, 255 } }, Alpha = 0.1, Life = 0.16, Thin = 0.1, Strips = { { -0.09, 0.09 } } }, -- vai na pedrinha
		Mark = { Size = 2.4, Life = 0.36, Show = "Aim", Shapes = BULL }, Word = { 120, 184, 255 }, Pause = 0.05 },
	TacoAluminio = { Axis = "Y", Tip = 3.25, Base = 1.4, Body = { { 0.3, 1.1, 0.13 }, { 1.1, 3.2, 0.26 } },
		Draw = "TacoAluminioDraw", Hold = "TacoAluminioHold", Run = "TacoAluminioRun", Strikes = { "TacoAluminioA", "TacoAluminioB" }, Hurt = "TacoAluminioHurt",
		Calm = "TacoAluminioB", -- "menos movimento": sem o pião
		Trail = { Color = { { 255, 255, 255 }, { 150, 186, 236 } }, Alpha = 0.25, Life = 0.24, Thin = 0.1, Strips = { { 2.7, 3.3 }, { 2.2, 2.42 }, { 1.8, 1.88 } } }, -- três riscos, do grosso para o fino
		Mark = { Size = 2.9, Life = 0.42, Show = "Shine", Shapes = CLANG }, Word = { 214, 230, 250 }, Pause = 0.08, Air = { 0.5, 0.7 },
		Wave = { 235, 242, 252 }, Drag = true }, -- a onda no chão e a faísca de quando ele vai arrastado
	Pistola = { Axis = "Z", Pivot = { 0, 0.35, -0.2 }, Tip = 2.2, Base = 1.4, Body = { { -0.3, 1.6, 0.3, 0.78 } },
		Draw = "PistolaDraw", Hold = "PistolaHold", Run = "PistolaRun", Guard = "PistolaGuard", GuardTime = 1.1, After = "PistolaBlow", Strikes = { "PistolaA", "PistolaB" }, Hurt = "PistolaHurt",
		Ray = { 46, 230, 214 },
		Mark = { Size = 2.5, Life = 0.3, Show = "Buzz", Shapes = BUZZ }, Word = { 92, 244, 228 }, Pause = 0.05 },
}

return { Kits = Kits, Moves = Moves }
