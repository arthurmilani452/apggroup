--[[
	TreadmillLives (ModuleScript em ReplicatedStorage > Shared): o JEITO DE MEXER de cada esteira, a refeita (New) e a do tema (Theme), pelo número dela.
	Saiu do Config.FX.Treadmill, com os mesmos números, porque o Config está perto do tamanho máximo. Quem lê é o TreadmillLook.Life; as partículas (Kinds) e o
	resto da esteira continuam no Config.FX.Treadmill.
]]

local TreadmillLives = {}

-- As esteiras refeitas (EsteiraNova<n>, art/blender/EsteirasNovas*.py), cada uma viva do seu jeito (TreadmillFX; as contas são do TreadmillLook).
-- Movers = as peças que mexem, pelo rótulo do Blender: At e Axis são os do models.json; o jeito: Spin (radianos por segundo), Swing (graus para
-- cada lado), Slide (studs para cada lado, no Axis), Hop (pulinho, no Axis), Rate (vezes por segundo), Phase (radianos), Snap (treme aos trancos,
-- tantos por segundo), Flicker (some e aparece), Calm (quanto do balanço sobra com ela parada). Correndo, o relógio delas anda Move.Fast vezes.
-- Puffs = partículas: { jeito (Kinds), onde, quantas por segundo parada, e correndo }. Loose = peças soltas em 3D: N na tela (Calm delas
-- com ela parada), que saem de At (Mix = espalha), voam por Life segundos (Fly = para onde, Fall = a queda) e somem; são bolinhas
-- (Size, Color, Alpha) ou uma peça do próprio modelo (Piece, do tamanho Scale). Effect = o efeito do dono em ReplicatedStorage/VFX: se
-- existir, entra no lugar das Puffs e das Loose
TreadmillLives.New = {
	-- velha: o ventilador e a roda de bicicleta giram, a luva dá tchau, a antena treme e o chuvisco corre na TV; faísca na tomada e na antena, fumaça no
	-- motor de máquina de lavar e porca pulando fora
	[1] = {
		Effect = "Esteira_Velha",
		Movers = {
			Helice = { At = { -5, 5.75, 4.75 }, Axis = { 1, 0, 0 }, Spin = 5 },
			Roda = { At = { -1.7, 1.85, -3.7 }, Axis = { 0, 0, 1 }, Spin = 2.4 },
			Luva = { At = { -6.9, 5.4, -3.6 }, Axis = { 1, 0, 0 }, Swing = 17, Rate = 0.8, Calm = 0.75 },
			Antena = { At = { -6.7, 8.2, -0.2 }, Axis = { 1, 0, 0 }, Swing = 4, Snap = 8, Calm = 0.25 },
			Chuvisco = { At = { -9, 5.8, -0.75 }, Axis = { 1, 0, 0 }, Swing = 9, Snap = 10, Flicker = 10, Calm = 1 },
		},
		Puffs = { { "Faisca", { 0.7, 0.8, 4.35 }, 1.5, 12 }, { "Faisca", { -6.7, 10.7, -2.3 }, 0.8, 7 }, { "Fumaca", { 1.3, 1.9, -3.9 }, 1, 9 }, { "Poeira", { 5, 0.5, 0 }, 0, 12 } },
		Loose = { { N = 4, Calm = 0, At = { 1.3, 1.8, -3.9 }, Mix = { 0.4, 0, 0.3 }, Fly = { 1.2, 9, -1.6 }, Fall = -24, Life = 0.85, Size = 0.26, Color = { 178, 186, 204 }, Alpha = 0 } },
	},
	-- academia: o halterofilista ergue a barra, a ponta da faixa balança e os halteres pulam na estante; suor voando e vapor na testa
	[2] = {
		Effect = "Esteira_Academia",
		Movers = {
			Sobe = { At = { 0, 0, 0 }, Axis = { 0, 1, 0 }, Hop = 0.55, Rate = 0.32, Calm = 0.55 },
			Faixa = { At = { -6.6, 6.17, 2.15 }, Axis = { 0, 1, 0 }, Swing = 16, Rate = 0.9, Calm = 0.6 },
			PulaA = { At = { 0, 1.25, -4.35 }, Axis = { 0, 1, 0 }, Hop = 0.42, Rate = 0.6, Calm = 0.12 },
			PulaB = { At = { 0, 1.25, -4.35 }, Axis = { 0, 1, 0 }, Hop = 0.42, Rate = 0.6, Phase = 1.6, Calm = 0.12 },
		},
		Puffs = { { "Fumaca", { -7.7, 7.6, 0 }, 0.6, 8 }, { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = { { N = 8, Calm = 2, At = { -8.6, 6.6, 0 }, Mix = { 0.6, 0.2, 2.2 }, Fly = { -3.2, 6.5, 0 }, Fall = -20, Life = 0.95, Size = 0.34, Color = { 128, 214, 255 }, Alpha = 0.12 } },
	},
	-- turbo: as quatro rodas giram, o cachecol e a bandeira voam, o semáforo troca; fumaça de pneu e de escapamento, faísca embaixo do carro
	[3] = {
		Effect = "Esteira_Turbo",
		Movers = {
			Roda = { At = { -8.5, 1.42, 0 }, Axis = { 0, 0, 1 }, Spin = 3.2 },
			RodaT = { At = { 3.5, 1.5, 0 }, Axis = { 0, 0, 1 }, Spin = 3.2 },
			Cachecol = { At = { -5.9, 6.05, -0.7 }, Axis = { 1, 0, 0 }, Swing = 13, Rate = 0.9, Calm = 0.4 },
			Bandeira = { At = { -3.4, 6.2, 4.75 }, Axis = { 0, 1, 0 }, Swing = 24, Rate = 0.55, Calm = 0.45 },
		},
		Puffs = {
			{ "Fumaca", { 4.4, 2.96, 3.34 }, 2, 6 }, { "Fumaca", { 4.4, 2.96, -3.34 }, 2, 6 }, { "Poeira", { 4.6, 0.3, 4.2 }, 0, 16 }, { "Poeira", { 4.6, 0.3, -4.2 }, 0, 16 },
			{ "Faisca", { -7, 0.4, 0 }, 0, 12 },
		},
		Loose = {},
	},
	-- tubarão: morde o ar, abana o rabo e as nadadeiras, o patinho boia; bolhas subindo da poça e água espirrando
	[4] = {
		Effect = "Esteira_Tubarao",
		Movers = {
			Queixo = { At = { -5.6, 2.9, 0 }, Axis = { 0, 0, 1 }, Swing = 7, Rate = 0.45, Calm = 0.6 },
			Cauda = { At = { 1.7, 1.6, -3.55 }, Axis = { 0, 1, 0 }, Swing = 15, Rate = 0.5, Calm = 0.5 },
			NadaE = { At = { -2.6, 1.9, -3.9 }, Axis = { 1, 0, 0 }, Swing = 13, Rate = 0.6, Calm = 0.5 },
			NadaD = { At = { -2.6, 1.9, 3.9 }, Axis = { 1, 0, 0 }, Swing = 13, Rate = 0.6, Phase = 3.14, Calm = 0.5 },
			Boia = { At = { 1.6, 0.4, 5.2 }, Axis = { 0, 1, 0 }, Slide = 0.16, Swing = 9, Rate = 0.4, Calm = 0.8 },
		},
		Puffs = { { "Brilho", { -7.8, 0.4, 0 }, 0.5, 2 } },
		Loose = {
			{ N = 7, Calm = 4, At = { -3, 0.2, 0 }, Mix = { 6.6, 0, 5.4 }, Fly = { 0, 2.3, 0 }, Fall = 0, Life = 1.9, Size = 0.55, Color = { 206, 246, 255 }, Alpha = 0.35 },
			{ N = 8, Calm = 0, At = { -1, 0.4, 0 }, Mix = { 3, 0, 5.2 }, Fly = { 0, 11, 0 }, Fall = -26, Life = 0.9, Size = 0.4, Color = { 96, 214, 246 }, Alpha = 0.1 },
		},
	},
	-- neon: os olhos pulsam com a batida, os carretéis da fita e o globo giram, o equalizador sobe e desce; notas de música saindo
	[5] = {
		Effect = "Esteira_Neon",
		Movers = {
			Gira = { At = { -7, 11.6, 0 }, Axis = { 0, 1, 0 }, Spin = 1.2 },
			FitaA = { At = { -9, 4.97, -0.72 }, Axis = { 1, 0, 0 }, Spin = -2.6 },
			FitaB = { At = { -9, 4.97, 0.72 }, Axis = { 1, 0, 0 }, Spin = -2.6 },
			OlhoE = { At = { -9, 6.1, -3 }, Axis = { 1, 0, 0 }, Hop = -0.26, Rate = 0.55, Calm = 0.55 },
			OlhoD = { At = { -9, 6.1, 3 }, Axis = { 1, 0, 0 }, Hop = -0.26, Rate = 0.55, Phase = 1.57, Calm = 0.55 },
			BarraA = { At = { 0, 0.8, 0 }, Axis = { 0, 1, 0 }, Slide = 0.5, Rate = 0.7, Calm = 0.6 },
			BarraB = { At = { 0, 0.8, 0 }, Axis = { 0, 1, 0 }, Slide = 0.5, Rate = 0.9, Phase = 2.1, Calm = 0.6 },
			BarraC = { At = { 0, 0.8, 0 }, Axis = { 0, 1, 0 }, Slide = 0.5, Rate = 0.8, Phase = 4.2, Calm = 0.6 },
			Sobe = { At = { 0, 0, 0 }, Axis = { 0, 1, 0 }, Hop = 0.6, Rate = 0.4, Calm = 0.6 },
		},
		Puffs = { { "Brilho", { -7, 11.7, 0 }, 1.5, 6 } },
		Loose = { { N = 6, Calm = 3, At = { -7, 8.6, 0 }, Mix = { 1.4, 0.3, 5 }, Fly = { 0, 2.4, 0 }, Fall = 0, Life = 2.4, Size = 0.5, Color = { 255, 255, 255 }, Alpha = 0, Piece = "Sobe", Scale = 0.42 } },
	},
	-- viatura: as luzes do teto e as rodas giram, os olhos procuram ladrão de um lado para o outro, o bigode mexe e a antena balança; luzinha vermelha e
	-- azul saindo da sirene, fumaça de pneu e de escapamento
	[6] = {
		Effect = "Esteira_Viatura",
		Movers = {
			Roda = { At = { -8.5, 1.38, 0 }, Axis = { 0, 0, 1 }, Spin = 3.2 },
			RodaT = { At = { 3.1, 1.38, 0 }, Axis = { 0, 0, 1 }, Spin = 3.2 },
			GiraE = { At = { -6.7, 8, -2.15 }, Axis = { 0, 1, 0 }, Spin = 3.4 },
			GiraD = { At = { -6.7, 8, 2.15 }, Axis = { 0, 1, 0 }, Spin = -3.4 },
			Olhar = { At = { -8.7, 5.3, 0 }, Axis = { 0, 0, 1 }, Slide = 0.3, Rate = 0.22, Calm = 0.85 },
			Bigode = { At = { -10.9, 3.1, 0 }, Axis = { 1, 0, 0 }, Swing = 5, Rate = 1.1, Calm = 0.35 },
			Antena = { At = { -5.5, 6.7, -2.5 }, Axis = { 1, 0, 0 }, Swing = 9, Rate = 1.2, Calm = 0.3 },
			Volante = { At = { -4.45, 3.35, 0 }, Axis = { 1, 0, 0 }, Swing = 28, Rate = 0.4, Calm = 0.3 },
			Insignia = { At = { -9.2, 3.62, 0 }, Axis = { 0, 1, 0 }, Spin = 1.1 },
		},
		Puffs = { { "Fumaca", { 5.9, 0.4, 3.55 }, 1.5, 8 }, { "Poeira", { 4, 0.3, 4.4 }, 0, 14 }, { "Poeira", { 4, 0.3, -4.4 }, 0, 14 } },
		Loose = {
			{ N = 4, Calm = 1, At = { -6.7, 8.4, -2.15 }, Mix = { 0.4, 0.2, 0.4 }, Fly = { 0, 3.6, -1.6 }, Fall = 0, Life = 1.1, Size = 0.42, Color = { 255, 70, 74 }, Alpha = 0.1 },
			{ N = 4, Calm = 1, At = { -6.7, 8.4, 2.15 }, Mix = { 0.4, 0.2, 0.4 }, Fly = { 0, 3.6, 1.6 }, Fall = 0, Life = 1.1, Size = 0.42, Color = { 70, 140, 255 }, Alpha = 0.1 },
		},
	},
	-- pirata: o bigode mexe, a vela enche, a bandeira voa, a arara e a pluma balançam, o leme vira, o polvo sacode a espada, o baú abre a boca, os
	-- canhões recuam e as marolas vão e voltam; água espirrando na proa, fumaça nos canhões e brilho no ouro
	[7] = {
		Effect = "Esteira_Pirata",
		Movers = {
			Bigode = { At = { -10.6, 2.1, 0 }, Axis = { 1, 0, 0 }, Swing = 5, Rate = 1.1, Calm = 0.4 },
			Vela = { At = { -7.6, 8.8, 0 }, Axis = { 0, 1, 0 }, Swing = 6, Rate = 0.4, Calm = 0.6 },
			Bandeira = { At = { -7.6, 13, 0 }, Axis = { 0, 1, 0 }, Swing = 20, Rate = 0.6, Calm = 0.5 },
			Arara = { At = { -8.3, 6.75, 3.75 }, Axis = { 1, 0, 0 }, Swing = 11, Rate = 0.7, Calm = 0.5 },
			Pluma = { At = { -8.7, 6.3, -3 }, Axis = { 1, 0, 0 }, Swing = 8, Rate = 0.7, Calm = 0.5 },
			Leme = { At = { -4.4, 3.2, 0 }, Axis = { 1, 0, 0 }, Swing = 55, Rate = 0.3, Calm = 0.4 },
			Tentaculo = { At = { -1.6, 0.2, -5.6 }, Axis = { 1, 0, 0 }, Swing = 11, Rate = 0.4, Calm = 0.6 },
			Tampa = { At = { -0.7, 1.45, 5.15 }, Axis = { 0.500011, 0, 0.866019 }, Swing = 9, Rate = 0.6, Calm = 0.3 },
			CanhaoE = { At = { 0, 1.3, -3.9 }, Axis = { 0, 0, 1 }, Slide = 0.26, Rate = 1.2, Calm = 0.1 },
			CanhaoD = { At = { 0, 1.3, 3.9 }, Axis = { 0, 0, 1 }, Slide = 0.26, Rate = 1.2, Phase = 1.6, Calm = 0.1 },
			OndaA = { At = { 0, 0.4, 0 }, Axis = { 1, 0, 0 }, Slide = 0.5, Rate = 0.35, Calm = 0.8 },
			OndaB = { At = { 0, 0.4, 0 }, Axis = { 1, 0, 0 }, Slide = 0.5, Rate = 0.35, Phase = 3.14, Calm = 0.8 },
		},
		Puffs = {
			{ "Fumaca", { -1.9, 1.2, 5 }, 0, 6 }, { "Fumaca", { 2.4, 1.2, 5 }, 0, 6 }, { "Fumaca", { -1.9, 1.2, -5 }, 0, 6 }, { "Fumaca", { 2.4, 1.2, -5 }, 0, 6 },
			{ "Brilho", { -1.4, 2, 5.7 }, 1, 4 },
		},
		Loose = {
			{ N = 8, Calm = 2, At = { -10.4, 0.5, 0 }, Mix = { 0.3, 0.1, 2.8 }, Fly = { -2, 7, 0 }, Fall = -22, Life = 0.75, Size = 0.38, Color = { 190, 232, 255 }, Alpha = 0.08 },
		},
	},
	-- robô: dá tchau com a garra, sacode a chave de boca, as engrenagens do peito rodam uma para cada lado, o ponteiro da força sobe, o raio pisca entre
	-- as antenas, os olhos procuram e o queixo fala; a borboleta da corda gira com quem corre, as rodas também, e a torrada pula na torradeira
	[8] = {
		Effect = "Esteira_Robo",
		Movers = {
			BracoE = { At = { -7.4, 5.75, -3.9 }, Axis = { 1, 0, 0 }, Swing = 11, Rate = 0.8, Calm = 0.75 },
			BracoD = { At = { -7.4, 5.75, 3.9 }, Axis = { 0, 0, 1 }, Swing = 8, Rate = 0.6, Calm = 0.35 },
			Chave = { At = { -5.2, 8.95, 0 }, Axis = { 1, 0, 0 }, Spin = 1.5 },
			EngrenaA = { At = { -10.15, 4.95, -1.5 }, Axis = { 1, 0, 0 }, Spin = 1.2 },
			EngrenaB = { At = { -10.15, 3.93, -0.72 }, Axis = { 1, 0, 0 }, Spin = -1.4 },
			Ponteiro = { At = { -10.25, 4.95, 1.3 }, Axis = { 1, 0, 0 }, Swing = 42, Rate = 0.5, Calm = 0.4 },
			Raio = { At = { -7.55, 12.05, 0 }, Axis = { 0, 1, 0 }, Swing = 6, Snap = 12, Flicker = 9, Calm = 1 },
			Orelha = { At = { -7.55, 9.4, 0 }, Axis = { 0, 0, 1 }, Spin = 0.9 },
			Olhar = { At = { -9.5, 9.7, 0 }, Axis = { 0, 0, 1 }, Slide = 0.2, Rate = 0.25, Calm = 0.9 },
			Queixo = { At = { -9.2, 7.9, 0 }, Axis = { 0, 1, 0 }, Slide = 0.1, Rate = 1.4, Calm = 0.5 },
			Roda = { At = { -2.7, 0.98, 0 }, Axis = { 0, 0, 1 }, Spin = 2.6 },
			RodaT = { At = { 3.3, 0.98, 0 }, Axis = { 0, 0, 1 }, Spin = 2.6 },
			Torrada = { At = { -1.8, 2.4, 5.6 }, Axis = { 0, 1, 0 }, Hop = 1.1, Rate = 0.5, Calm = 0.5 },
		},
		Puffs = {
			{ "Faisca", { -7.55, 12.1, 0 }, 1.5, 12 }, { "Fumaca", { -1.8, 2.7, 5.6 }, 0.8, 4 }, { "Poeira", { 5.2, 0.3, 3.4 }, 0, 9 }, { "Poeira", { 5.2, 0.3, -3.4 }, 0, 9 },
		},
		Loose = {
			{ N = 5, Calm = 1, At = { -7.55, 12.1, 0 }, Mix = { 0.2, 0.2, 0.9 }, Fly = { -2.4, 6, 0 }, Fall = -20, Life = 0.7, Size = 0.24, Color = { 190, 244, 255 }, Alpha = 0 },
		},
	},
	-- cofre: os olhos são os mostradores do segredo e rodam, a roda da porta é o nariz, a língua de notas abana, a luva dá tchau, a moeda gira no topo e
	-- o porquinho pula com a moeda na fenda; moedas voando da boca
	[9] = {
		Effect = "Esteira_Cofre",
		Movers = {
			Gira = { At = { -7.35, 10.6, 0 }, Axis = { 0, 1, 0 }, Spin = 1.6 },
			Volante = { At = { -9.9, 4.55, 0 }, Axis = { 1, 0, 0 }, Swing = 70, Rate = 0.35, Calm = 0.6 },
			MostraE = { At = { -9.8, 6.35, -2.05 }, Axis = { 1, 0, 0 }, Spin = 1.5 },
			MostraD = { At = { -9.8, 6.35, 2.05 }, Axis = { 1, 0, 0 }, Spin = -1.5 },
			Lingua = { At = { -9.7, 2.2, 0.5 }, Axis = { 0, 0, 1 }, Swing = 9, Rate = 0.9, Calm = 0.5 },
			Luva = { At = { -7.65, 5.25, 5.45 }, Axis = { 1, 0, 0 }, Swing = 17, Rate = 0.8, Calm = 0.75 },
			Porco = { At = { -0.4, 0, 5.5 }, Axis = { 0, 1, 0 }, Hop = 0.3, Swing = 9, Rate = 0.8, Calm = 0.35 },
			Moeda = { At = { -0.4, 2.6, 5.5 }, Axis = { 0, 1, 0 }, Hop = 1.2, Rate = 0.8, Calm = 0.55 },
		},
		Puffs = { { "Brilho", { -7.35, 10.7, 0 }, 1.5, 6 }, { "Brilho", { 0.3, 2.2, 3.25 }, 0.8, 4 }, { "Brilho", { 0.3, 2.2, -3.25 }, 0.8, 4 } },
		Loose = { { N = 8, Calm = 2, At = { -10.1, 2.7, 0 }, Mix = { 0.1, 0.2, 1.7 }, Fly = { -2.6, 7.5, 0 }, Fall = -24, Life = 0.85, Size = 0.5, Color = { 255, 214, 92 }, Alpha = 0, Piece = "Moeda", Scale = 0.75 } },
	},
	-- disco voador: o ET dá tchau da cabine e espia, o aro de luzes do disco gira, a vaca balança no raio subindo e descendo, os anéis verdes sobem e a
	-- alavanca mexe sozinha; brilho verde subindo no raio e estrelinhas
	[10] = {
		Effect = "Esteira_Disco",
		Movers = {
			Aro = { At = { -7, 8.7, 0 }, Axis = { -0.190333, 0.98172, 0 }, Spin = 0.9 },
			Et = { At = { -7.6, 10.4, 0 }, Axis = { 1, 0, 0 }, Swing = 5, Rate = 0.5, Calm = 0.6 },
			Tchau = { At = { -7.3, 10.1, -1 }, Axis = { 1, 0, 0 }, Swing = 20, Rate = 1.1, Calm = 0.75 },
			Vaca = { At = { -8.5, 3.4, 0 }, Axis = { 0, 1, 0 }, Swing = 26, Slide = 0.45, Rate = 0.35, Calm = 0.6 },
			AnelA = { At = { -8.2, 1.9, 0 }, Axis = { 0, 1, 0 }, Slide = 0.9, Rate = 0.55, Calm = 0.7 },
			AnelB = { At = { -8.2, 5.4, 0 }, Axis = { 0, 1, 0 }, Slide = 0.9, Rate = 0.55, Phase = 0.5, Calm = 0.7 },
			Alavanca = { At = { -4.5, 3.6, 1.4 }, Axis = { 0, 0, 1 }, Swing = 22, Rate = 0.7, Snap = 8, Calm = 0.3 },
		},
		Puffs = { { "Brilho", { -8.2, 1, 0 }, 3, 14 }, { "Brilho", { -8.2, 6.6, 0 }, 1, 6 }, { "Poeira", { 5.2, 0.3, 3.4 }, 0, 9 }, { "Poeira", { 5.2, 0.3, -3.4 }, 0, 9 } },
		Loose = { { N = 7, Calm = 3, At = { -8.2, 0.6, 0 }, Mix = { 1.5, 0.2, 1.5 }, Fly = { 0, 5.5, 0 }, Fall = 0, Life = 1.1, Size = 0.26, Color = { 150, 255, 130 }, Alpha = 0.15 } },
	},
	-- ouro: o rei sapo olha de lado com preguiça, o papo enche, a coroa pula, a moeda na boca vira e o cetro bate no degrau; o ovo de ouro da gansa
	-- balança; brilho no ouro e moedas voando
	[11] = {
		Effect = "Esteira_Ouro",
		Movers = {
			Coroa = { At = { -7.3, 8.3, 0 }, Axis = { 0, 1, 0 }, Hop = 0.45, Swing = 5, Rate = 0.6, Calm = 0.35 },
			Olhar = { At = { -9.4, 8.1, 0 }, Axis = { 0, 0, 1 }, Slide = 0.16, Rate = 0.22, Calm = 0.9 },
			Papo = { At = { -9, 4.9, 0 }, Axis = { 1, 0, 0 }, Slide = 0.22, Rate = 0.45, Calm = 0.7 },
			Moeda = { At = { -10.6, 5.5, 0 }, Axis = { 1, 0, 0 }, Swing = 26, Rate = 0.5, Calm = 0.45 },
			Cetro = { At = { -9.8, 0.4, -4.5 }, Axis = { 1, 0, 0 }, Swing = 5, Rate = 0.5, Calm = 0.6 },
			Ovo = { At = { 0.7, 0.75, -5.5 }, Axis = { 0, 1, 0 }, Hop = 0.35, Swing = 10, Rate = 0.9, Calm = 0.45 },
		},
		Puffs = { { "Brilho", { -7.3, 9.6, 0 }, 1.5, 7 }, { "Brilho", { -9.8, 8, -4.5 }, 0.8, 4 }, { "Brilho", { 0.7, 1.6, -5.5 }, 0.8, 3 }, { "Brilho", { -0.9, 1.6, 5.7 }, 0.8, 4 } },
		Loose = { { N = 8, Calm = 2, At = { -7.4, 9, 0 }, Mix = { 0.4, 0.2, 2.2 }, Fly = { -1.6, 7.5, 0 }, Fall = -24, Life = 0.9, Size = 0.5, Color = { 255, 214, 92 }, Alpha = 0, Piece = "Moeda", Scale = 0.75 } },
	},
	-- diamante: a rainha do Carnaval pisca para a praça e olha de lado, o cocar de penas balança, a mão do espelho vai e vem e o salto bate o pé;
	-- o chihuahua treme na bolsa e as estrelas de brilho piscam; beijinhos cor-de-rosa voando
	[12] = {
		Effect = "Esteira_Diamante",
		Movers = {
			Penas = { At = { -7.9, 9.7, 0 }, Axis = { 1, 0, 0 }, Swing = 4, Rate = 0.5, Calm = 0.65 },
			Espelho = { At = { -8.2, 7.4, 3.1 }, Axis = { 1, 0, 0 }, Swing = 9, Rate = 0.45, Calm = 0.6 },
			Olhar = { At = { -10.4, 7.35, -1.25 }, Axis = { 0, 0, 1 }, Slide = 0.13, Rate = 0.28, Calm = 0.9 },
			Perna = { At = { -8.1, 4.9, -0.8 }, Axis = { 1, 0, 0 }, Swing = 9, Rate = 1.1, Calm = 0.25 },
			Cao = { At = { -0.7, 1.6, -5.6 }, Axis = { 0, 1, 0 }, Swing = 6, Snap = 15, Calm = 0.3 },
			BrilhoA = { At = { -10.2, 9.55, -2.9 }, Axis = { 1, 0, 0 }, Spin = 1.4, Flicker = 3 },
			BrilhoB = { At = { -9.7, 5.35, 2.9 }, Axis = { 1, 0, 0 }, Spin = -1.1, Flicker = 2.4 },
		},
		Puffs = { { "Brilho", { -8, 9.6, 0 }, 2, 10 }, { "Brilho", { -2.9, 1.8, 5.8 }, 0.8, 4 }, { "Brilho", { 1.7, 2.6, 5.6 }, 0.5, 3 } },
		Loose = { { N = 7, Calm = 2, At = { -10.4, 6, 0.2 }, Mix = { 0.2, 0.3, 1.2 }, Fly = { -2.4, 4.5, 0 }, Fall = -6, Life = 1, Size = 0.34, Color = { 255, 120, 184 }, Alpha = 0.1 } },
	},
	-- vulcão: resmunga com o queixo e as sobrancelhas, bate os braços de pedra um de cada vez, as labaredas sobem e descem na cratera, a lava anda
	-- nas canaletas e a gotinha pula; fumaça e bolas de lava voando
	[13] = {
		Effect = "Esteira_Vulcao",
		Movers = {
			Queixo = { At = { -8.7, 2.3, 0 }, Axis = { 0, 0, 1 }, Swing = 6, Rate = 0.5, Calm = 0.55 },
			Testa = { At = { -9.5, 6.6, 0 }, Axis = { 0, 1, 0 }, Slide = 0.16, Rate = 0.5, Calm = 0.7 },
			BracoE = { At = { -7.2, 3.9, -4 }, Axis = { 0, 0, 1 }, Swing = 8, Rate = 0.6, Calm = 0.35 },
			BracoD = { At = { -7.2, 3.9, 4 }, Axis = { 0, 0, 1 }, Swing = 8, Rate = 0.6, Phase = 3.14, Calm = 0.35 },
			BolhaA = { At = { -7.75, 8, 0 }, Axis = { 0, 1, 0 }, Slide = 0.38, Swing = 7, Rate = 0.7, Calm = 0.65 },
			BolhaB = { At = { -7.75, 8, 0 }, Axis = { 0, 1, 0 }, Slide = 0.38, Swing = 7, Rate = 0.7, Phase = 3.14, Calm = 0.65 },
			OndaA = { At = { 0, 1.1, 0 }, Axis = { 1, 0, 0 }, Slide = 0.6, Rate = 0.35, Calm = 0.6 },
			OndaB = { At = { 0, 1.1, 0 }, Axis = { 1, 0, 0 }, Slide = 0.6, Rate = 0.35, Phase = 1.57, Calm = 0.6 },
			Filho = { At = { 0.6, 0.55, 5.5 }, Axis = { 0, 1, 0 }, Hop = 0.9, Swing = 12, Rate = 0.7, Calm = 0.4 },
			Placa = { At = { 0, 0.1, 0 }, Axis = { 0, 1, 0 }, Slide = 0.05, Swing = 1.4, Rate = 0.3, Calm = 0.8 },
		},
		Puffs = { { "Fumaca", { -7.75, 10.2, 0 }, 2.5, 9 }, { "Faisca", { -7.75, 9, 0 }, 1, 14 } },
		Loose = {
			{ N = 4, Calm = 1, At = { -7.75, 8.8, 0 }, Mix = { 0.6, 0.2, 0.6 }, Fly = { -4.2, 11, 2.8 }, Fall = -24, Life = 1.15, Size = 0.55, Color = { 255, 122, 34 }, Alpha = 0 },
			{ N = 4, Calm = 1, At = { -7.75, 8.8, 0 }, Mix = { 0.6, 0.2, 0.6 }, Fly = { -3, 12, -4.2 }, Fall = -24, Life = 1.05, Size = 0.46, Color = { 255, 186, 60 }, Alpha = 0 },
			{ N = 3, Calm = 1, At = { -7.75, 8.8, 0 }, Mix = { 0.6, 0.2, 0.6 }, Fly = { 1, 10.5, 5.2 }, Fall = -24, Life = 1.1, Size = 0.5, Color = { 255, 122, 34 }, Alpha = 0 },
		},
	},
	-- foguete: o caramelo balança a cabeça na escotilha com a língua batendo, o planetinha dá a volta no bico, a ponte da torre recolhe e volta, a
	-- bandeira da pata abana, a antena procura sinal e o botão vermelho afunda; fumaça da decolagem e fogo nos bocais
	[14] = {
		Effect = "Esteira_Foguete",
		Movers = {
			Cao = { At = { -9.4, 6.9, 0 }, Axis = { 1, 0, 0 }, Swing = 6, Rate = 0.6, Calm = 0.6 },
			Lingua = { At = { -11.2, 7.25, 0.12 }, Axis = { 1, 0, 0 }, Swing = 12, Rate = 1.6, Calm = 0.4 },
			Orbita = { At = { -7.9, 12, 0 }, Axis = { 0.17006, 0.980343, 0.100035 }, Spin = 0.8 },
			Ponte = { At = { -6, 8.6, -4.9 }, Axis = { 0, 1, 0 }, Swing = 22, Rate = 0.14, Calm = 0.6 },
			Botao = { At = { -4.3, 3.3, 0 }, Axis = { 0, 1, 0 }, Slide = 0.14, Rate = 0.8, Calm = 0.6 },
			Bandeira = { At = { -2.9, 3.6, 5.8 }, Axis = { 0, 1, 0 }, Swing = 14, Rate = 0.7, Calm = 0.5 },
			Prato = { At = { -1.2, 2, -5.7 }, Axis = { 0, 1, 0 }, Swing = 38, Rate = 0.16, Calm = 0.8 },
		},
		Puffs = {
			{ "Fumaca", { -9.6, 0.9, 0 }, 1.5, 10 }, { "Fumaca", { -8.3, 0.9, 4.3 }, 0.8, 6 }, { "Fumaca", { -8.3, 0.9, -4.3 }, 0.8, 6 }, { "Faisca", { 5.9, 0.6, 3.2 }, 0, 8 }, { "Faisca", { 5.9, 0.6, -3.2 }, 0, 8 },
		},
		Loose = { { N = 8, Calm = 2, At = { -7.9, 2.2, 0 }, Mix = { 0.9, 0.2, 0.9 }, Fly = { -1.2, -2.4, 0 }, Fall = 0, Life = 0.6, Size = 0.3, Color = { 255, 170, 60 }, Alpha = 0.1 } },
	},
	-- dragão: a boca abre e fecha, as asas batem juntas, o rabo abana, o ovo treme com o filhote e a pedra do tesouro gira; fumaça nas ventas e, com alguém
	-- correndo, fogo
	[15] = {
		Effect = "Esteira_Dragao",
		Movers = {
			Queixo = { At = { -7.5, 9, 0 }, Axis = { 0, 0, 1 }, Swing = 7, Rate = 0.45, Calm = 0.5 },
			AsaE = { At = { -6.4, 5.4, -2.7 }, Axis = { 1, 0, 0 }, Swing = 13, Rate = 0.6, Calm = 0.5 },
			AsaD = { At = { -6.4, 5.4, 2.7 }, Axis = { 1, 0, 0 }, Swing = 13, Rate = 0.6, Phase = 3.14, Calm = 0.5 },
			Cauda = { At = { 2.4, 0.9, -4.9 }, Axis = { 0, 1, 0 }, Swing = 7, Rate = 0.5, Calm = 0.6 },
			Ovo = { At = { -0.9, 0.7, 5.6 }, Axis = { 1, 0, 0 }, Swing = 7, Rate = 1.1, Calm = 0.45 },
			Gema = { At = { 1.5, 1.7, 5.3 }, Axis = { 0, 1, 0 }, Spin = 1.4, Slide = 0.12, Rate = 0.5 },
		},
		Puffs = {
			{ "Fumaca", { -10.4, 10.4, 0.46 }, 1.2, 4 }, { "Fumaca", { -10.4, 10.4, -0.46 }, 1.2, 4 }, { "Faisca", { -10.6, 9, 0 }, 0, 14 },
			{ "Brilho", { 0.2, 1.4, 5.6 }, 1, 4 },
		},
		Loose = { { N = 7, Calm = 0, At = { -10.2, 9, 0 }, Mix = { 0.2, 0.2, 0.4 }, Fly = { -4, 0.6, 0 }, Fall = -7, Life = 0.75, Size = 0.75, Color = { 255, 132, 40 }, Alpha = 0.05 } },
	},
}

-- As esteiras com tema (EsteiraTema<n>, art/blender/EsteirasTema*.py), no mesmo formato das de cima. Poucas peças, e com calma: uma ou duas por esteira,
-- e nada treme sem parar. Nenhuma tem som
TreadmillLives.Theme = {
	-- ferro-velho: a luminária torta balança em cima do arco e, atrás, a roda de bicicleta gira
	[1] = {
		Effect = "Esteira_TemaFerroVelho",
		Movers = {
			Roda = { At = { -7.55, 3.3, 0 }, Axis = { 1, 0, 0 }, Spin = 2.4 },
			Lampada = { At = { -5.35, 11.55, 0.15 }, Axis = { 1, 0, 0 }, Swing = 9, Rate = 0.45, Calm = 0.6 },
		},
		Puffs = { { "Fumaca", { -5.3, 11, -2.85 }, 0.5, 3 }, { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- academia: o ventilador do motor gira, a barra balança em cima do arco e as luzes do painel piscam
	[2] = {
		Effect = "Esteira_TemaAcademia",
		Movers = {
			Helice = { At = { -7.1, 3.35, 0 }, Axis = { 1, 0, 0 }, Spin = 4 },
			Barra = { At = { -5.35, 9.3, 0 }, Axis = { 1, 0, 0 }, Swing = 1.7, Rate = 0.8, Calm = 0.4 },
		},
		Puffs = { { "Poeira", { 5, 0.5, 0 }, 0, 10 }, { "Brilho", { -4.6, 8.5, 0 }, 0.3, 1.5 } },
		Loose = {},
	},
	-- turbo: a turbina gira, as luzes da troca de marcha piscam e, com alguém correndo, sai a chama azul do escapamento (Fogo)
	[3] = {
		Effect = "Esteira_TemaTurbo",
		Movers = {
			Turbina = { At = { -8.55, 3.15, 0 }, Axis = { 1, 0, 0 }, Spin = 4 },
		},
		Puffs = { { "Fumaca", { 1.6, 2.2, 4.9 }, 0, 5 }, { "Fumaca", { 1.6, 2.2, -4.9 }, 0, 5 }, { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- fliperama: a alavanca gigante balança, os dois botões afundam um de cada vez e as luzinhas piscam
	[4] = {
		Effect = "Esteira_TemaFliperama",
		Movers = {
			Alavanca = { At = { -5.35, 10.92, 0 }, Axis = { 1, 0, 0 }, Swing = 13, Rate = 0.6, Calm = 0.4 },
			BotaoA = { At = { -5.35, 10.62, 3 }, Axis = { 0, 1, 0 }, Slide = 0.14, Rate = 1.2, Calm = 0.3 },
			BotaoB = { At = { -5.35, 10.62, -3 }, Axis = { 0, 1, 0 }, Slide = 0.14, Rate = 1.2, Phase = 3.14, Calm = 0.3 },
		},
		Puffs = { { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- neon DJ: os dois discos giram e as barras do som sobem e descem
	[5] = {
		Effect = "Esteira_TemaNeon",
		Movers = {
			DiscoE = { At = { -4.72, 8.86, 1.42 }, Axis = { 0.810679, 0.585491, 0 }, Spin = 2 },
			DiscoD = { At = { -4.72, 8.86, -1.42 }, Axis = { 0.810679, 0.585491, 0 }, Spin = 2 },
			EqA = { At = { -5.75, 9, 0 }, Axis = { 0, 1, 0 }, Slide = 0.3, Rate = 0.9, Calm = 0.5 },
			EqB = { At = { -5.75, 9, 0 }, Axis = { 0, 1, 0 }, Slide = 0.3, Rate = 0.9, Phase = 3.14, Calm = 0.5 },
		},
		Puffs = { { "Brilho", { -4.2, 9, 1.4 }, 0.5, 3 }, { "Brilho", { -4.2, 9, -1.4 }, 0.5, 3 } },
		Loose = {},
	},
	-- viatura roubada: as duas luzes do giroflex giram
	[6] = {
		Effect = "Esteira_TemaViatura",
		Movers = {
			GiroE = { At = { -5.3, 11.5, 3.9 }, Axis = { 0, 1, 0 }, Spin = 3.2 },
			GiroD = { At = { -5.3, 11.5, -3.9 }, Axis = { 0, 1, 0 }, Spin = 3.2 },
		},
		Puffs = { { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- pirata: o timão vai e volta, como quem segura o rumo, e a bandeira balança no alto do mastro
	[7] = {
		Effect = "Esteira_TemaPirata",
		Movers = {
			Timao = { At = { -3.85, 9.72, 0 }, Axis = { 1, 0, 0 }, Swing = 70, Rate = 0.16, Calm = 0.35 },
			Bandeira = { At = { -5.75, 17.75, 0 }, Axis = { 0, 1, 0 }, Swing = 16, Rate = 0.55, Calm = 0.5 },
		},
		Puffs = { { "Fumaca", { 4, 1.9, 5 }, 0, 1.2 }, { "Fumaca", { 4, 1.9, -5 }, 0, 1.2 }, { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- tóxica: as bolhas sobem e descem no líquido e o ponteiro do manômetro fica louco com alguém correndo
	[8] = {
		Effect = "Esteira_TemaToxica",
		Movers = {
			Bolhas = { At = { -5.35, 6, 0 }, Axis = { 0, 1, 0 }, Slide = 0.22, Rate = 0.5, Calm = 0.5 },
			Ponteiro = { At = { -4.24, 8.2, 0 }, Axis = { 1, 0, 0 }, Swing = 22, Rate = 0.8, Calm = 0.3 },
		},
		Puffs = { { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = { { N = 7, Calm = 3, At = { -5.3, 16.4, 0 }, Mix = { 0.5, 0.2, 0.5 }, Fly = { 0, 0.9, 0 }, Fall = 0, Life = 2.6, Size = 0.34, Color = { 150, 240, 80 }, Alpha = 0.2 } },
	},
	-- cofre-forte: o volante gira para um lado e o segredo para o outro
	[9] = {
		Effect = "Esteira_TemaCofre",
		Movers = {
			Volante = { At = { -4.3, 10.35, 0 }, Axis = { 1, 0, 0 }, Spin = 0.9 },
			Segredo = { At = { -4.75, 10.35, 0 }, Axis = { 1, 0, 0 }, Spin = -0.5 },
		},
		Puffs = { { "Brilho", { -9.2, 4.5, 0 }, 1, 3 }, { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- mecha: o reator do peito e a turbina das costas giram
	[10] = {
		Effect = "Esteira_TemaMecha",
		Movers = {
			Reator = { At = { -4.35, 9.95, 0 }, Axis = { 1, 0, 0 }, Spin = 2.2 },
			Turbina = { At = { -8.95, 8, 0 }, Axis = { 1, 0, 0 }, Spin = -3 },
		},
		Puffs = { { "Faisca", { -4, 5.75, 4.9 }, 0, 2 }, { "Faisca", { -4, 5.75, -4.9 }, 0, 2 }, { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = {},
	},
	-- samurai: as duas lanternas balançam e as pétalas de cerejeira voam em volta
	[11] = {
		Effect = "Esteira_TemaSamurai",
		Movers = {
			LanternaE = { At = { -5.35, 12.15, 6.75 }, Axis = { 1, 0, 0 }, Swing = 7, Rate = 0.35, Calm = 0.6 },
			LanternaD = { At = { -5.35, 12.15, -6.75 }, Axis = { 1, 0, 0 }, Swing = 7, Rate = 0.35, Phase = 1.4, Calm = 0.6 },
		},
		Puffs = { { "Poeira", { 5, 0.5, 0 }, 0, 10 } },
		Loose = { { N = 8, Calm = 4, At = { -3, 13, 0 }, Mix = { 3, 1.4, 2.5 }, Fly = { 0.6, -0.7, 0.4 }, Fall = 0, Life = 5, Size = 0.3, Color = { 255, 170, 200 }, Alpha = 0.05 } },
	},
	-- gelo eterno: o floco de neve gira de frente para quem corre e a neve cai em volta
	[12] = {
		Effect = "Esteira_TemaGelo",
		Movers = {
			Floco = { At = { -3.95, 12, 0 }, Axis = { 1, 0, 0 }, Spin = 0.5 },
		},
		Puffs = { { "Nevoa", { -3.4, 0.4, 4.6 }, 1.5, 5 }, { "Nevoa", { -3.4, 0.4, -4.6 }, 1.5, 5 } },
		Loose = { { N = 8, Calm = 5, At = { -3, 14, 0 }, Mix = { 3, 1.4, 4.6 }, Fly = { 0.2, -0.75, 0.05 }, Fall = 0, Life = 6, Size = 0.2, Color = { 240, 250, 255 }, Alpha = 0 } },
	},
	-- lava: as pedras giram em volta da cratera e a erupção sobe e desce
	[13] = {
		Effect = "Esteira_TemaLava",
		Movers = {
			Pedras = { At = { -6.5, 13.4, 0 }, Axis = { 0, 1, 0 }, Spin = 0.5 },
			Chama = { At = { -6.5, 15, 0 }, Axis = { 0, 1, 0 }, Slide = 0.3, Rate = 1.1, Calm = 0.4 },
		},
		Puffs = { { "Brasa", { -6.5, 15.2, 0 }, 4, 11 }, { "Brasa", { -5.75, 12.3, 4.95 }, 2, 5 }, { "Brasa", { -5.75, 12.3, -4.95 }, 2, 5 } },
		Loose = {},
	},
	-- galáxia: o anel do planeta gira devagar, o aro com as três luas gira ao contrário e, com alguém correndo, sai o fogo dos dois foguetes (Fogo)
	[14] = {
		Effect = "Esteira_TemaGalaxia",
		Movers = {
			Anel = { At = { -5.35, 14.35, 0 }, Axis = { 0.5, 0.828184, 0.253201 }, Spin = 0.45 },
			Orbita = { At = { -5.35, 14.35, 0 }, Axis = { -0.34202, 0.858452, -0.382207 }, Spin = 0.7 },
		},
		Puffs = { { "Fumaca", { -5.25, 0.3, 3.98 }, 0, 8 }, { "Fumaca", { -5.25, 0.3, -3.98 }, 0, 8 } },
		Loose = { { N = 8, Calm = 5, At = { -5.3, 13, 0 }, Mix = { 3, 3, 5.4 }, Fly = { 0, 0.1, 0 }, Fall = 0, Life = 4, Size = 0.2, Color = { 255, 240, 190 }, Alpha = 0 } },
	},
	-- trovão supremo: os dois anéis giram, um para cada lado, o redemoinho roda dentro deles, a coroa flutua no meio e, com alguém correndo, a faísca salta para o anel (Fogo)
	[15] = {
		Effect = "Esteira_TemaTrovao",
		Movers = {
			AnelFora = { At = { -6.95, 12.2, 0 }, Axis = { 1, 0, 0 }, Spin = 0.5 },
			AnelDentro = { At = { -6.95, 12.2, 0 }, Axis = { -1, 0, 0 }, Spin = 0.7 },
			Portal = { At = { -6.95, 12.2, 0 }, Axis = { 1, 0, 0 }, Spin = 0.9 },
			Coroa = { At = { -6.95, 11.2, 0 }, Axis = { 0, 1, 0 }, Slide = 0.18, Rate = 0.3, Calm = 0.7 },
		},
		Puffs = { { "Brilho", { -6.4, 13.4, 0 }, 1, 5 }, { "Faisca", { -5.4, 10, 4.1 }, 0, 5 }, { "Faisca", { -5.4, 10, -4.1 }, 0, 5 } },
		Loose = {},
	},
}

return TreadmillLives
