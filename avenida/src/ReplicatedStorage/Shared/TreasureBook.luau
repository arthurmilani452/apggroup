--[[
	TreasureBook (ModuleScript em ReplicatedStorage > Shared): os números dos TESOUROS (Shared/TreasureRules faz as contas; Game/Treasures manda; a tela é
	o StarterPlayerScripts/TreasureStand). Num módulo próprio porque o Config está perto do tamanho máximo.
	O item de vitrine que a pessoa entrega vai sozinho para o mostruário do quintal dela, à vista de quem passa pela grade, e rende dinheiro por segundo no
	mesmo cofre da máquina. Outro jogador pode levar um; no caminho dá para tomar de volta.
	Nunca mude depois de publicar: o campo Treasures do save e o nome do primeiro item.
]]

return {
	On = true,
	Slots = { 3, 4, 5, 6 }, -- lugares no mostruário, pelo nível da casa
	-- quanto cada um rende por segundo, pela zona da loja e pela raridade. As contas (a simulação do caminho): a renda dos primeiros 10 minutos sobe uns 60%, e a
	-- base completa leva o mesmo tempo de antes (de -3,3% a -2,5%) com os quatro últimos níveis da máquina mais caros (Config.Farm.Costs)
	Rates = {
		{ Comum = 1, Raro = 2, Epico = 3, Lendario = 5 },
		{ Comum = 2, Raro = 3, Epico = 4, Lendario = 7 },
		{ Comum = 3, Raro = 5, Epico = 6, Lendario = 10 },
		{ Comum = 4, Raro = 6, Epico = 8, Lendario = 13 },
		{ Comum = 6, Raro = 9, Epico = 12, Lendario = 20 },
		{ Comum = 8, Raro = 12, Epico = 16, Lendario = 26 },
	},
	Shine = { 1, 1.5, 2.5 }, -- vezes a renda, pelo acabamento (TrophyRules.Finish): normal, dourado e arco-íris
	First = "Coxinha", -- vem na primeira entrega da vida, mesmo sendo o dinheiro do caixa
	-- onde ele fica, no frame do terreno (a âncora Anchors; +Z = a praça): DENTRO do muro, logo depois do
	-- portão, à esquerda, em cima do piso dele (builder/bases.py YARD.treasure): para levar um, a pessoa passa pelo portão
	At = { X = -16.4, Z = 22.8 },
	Models = { "VitrineTesouro1", "VitrineTesouro2", "VitrineTesouro3", "VitrineTesouro4" },
	-- por nível da casa, no frame do modelo (studs, +Z = a praça): Spots = o meio do tampo de cada lugar, na ordem do valor (o 1 no meio, atrás); Body = as
	-- caixas que seguram o corpo { x0, x1, altura, z0, z1 }; Sign = a plaquinha. Medidos nos modelos (art/tesouros.json; tests/test_tesouros.py confere)
	Stand = {
		{ Spots = { { 0, 2.7, -1.8 }, { -4.4, 2.36, -1.8 }, { 4.4, 2.36, -1.8 } },
			Body = { { -7.2, 7.2, 0.33, -4.2, 4.2 }, { -6.4, 6.4, 2, -3.4, -0.25 } },
			Sign = { X = 0, Y = 0.76, Z = 3.74, W = 3.2, H = 0.8, Tilt = 38 } },
		{ Spots = { { 0, 2.72, -1.8 }, { -4.4, 2.36, -1.8 }, { 4.4, 2.36, -1.8 }, { 0, 1.24, 1.9 } },
			Body = { { -6.1, 6.1, 2.1, -3.6, -0.2 }, { -1.45, 1.45, 1.05, 0.45, 3.35 } },
			Sign = { X = 0, Y = 0.68, Z = 3.78, W = 3.2, H = 0.8, Tilt = 42 } },
		{ Spots = { { 0, 2.74, -1.8 }, { -4.4, 2.38, -1.8 }, { 4.4, 2.38, -1.8 }, { -2.4, 1.32, 1.9 }, { 2.4, 1.32, 1.9 } },
			Body = { { -7.2, 7.2, 0.46, -4.3, 4.3 }, { -5.9, 5.9, 2.05, -3.3, -0.4 }, { -3.9, 3.9, 1, 0.5, 3.3 } },
			Sign = { X = 0, Y = 0.84, Z = 3.84, W = 3.2, H = 0.8, Tilt = 42 } },
		{ Spots = { { 0, 2.8, -1.8 }, { -4.4, 2.42, -1.8 }, { 4.4, 2.42, -1.8 }, { -4.4, 1.38, 1.9 }, { 0, 1.38, 1.9 }, { 4.4, 1.38, 1.9 } },
			Body = { { -7.3, 7.3, 0.52, -4.35, 4.35 }, { -5.9, 5.9, 2.1, -3.3, -0.4 }, { -5.9, 5.9, 1.05, 0.5, 3.3 } },
			Sign = { X = 0, Y = 0.9, Z = 3.96, W = 3.2, H = 0.8, Tilt = 42 } },
	},
	-- a tela (StarterPlayerScripts/TreasureStand)
	Look = {
		Low = 1.9, -- a altura do item do meio da fileira da frente: mais que isso ele tapa o melhor de todos, que fica atrás
		Item = { 2.6, 3.7, 2.4 }, Turn = 3.2, Shade = 0.45, -- o tamanho máximo do item, quanto os de fora viram para o meio (graus por stud) e a transparência da sombra
		Scan = 0.35, Far = 130, MineFar = 230, LowFar = 60, Keep = 12, Max = 5, LowMax = 2, SignFar = 48,
		Pop = 2.6, PopFar = 75, -- de quanto em quanto tempo um deles mostra quanto rende (s), e de quantos studs se vê
		Fly = 1, Wait = 12, Ink = { 74, 44, 30 },
		Tag = { Near = 15, Far = 30, W = 2.7, H = 0.92, Up = 0.75 }, -- quem para na frente lê quanto cada um rende: de quantos studs, o tamanho (studs) e a altura
		First = { Time = 2.8, From = { 11.5, 6.6, 8.6 }, To = { 4.6, 5, 9.6 }, Fov = 62 }, -- a câmera da primeira vez, no frame do mostruário (do lado de dentro do muro)
	},
	-- a disputa da praça: o estandarte de quem tem os melhores tesouros (ouro, prata e bronze), na beira do caminho e grande, para se ler da praça (At no frame
	-- do mostruário), e o aviso de quem passou quem
	Rank = { Models = { "EstandarteTesouro1", "EstandarteTesouro2", "EstandarteTesouro3" }, At = { 2.9, 0, 45.2 }, Scale = 1.5, Far = 330, LowFar = 150, Rest = 25, Wait = 2.6 },
	-- levar o tesouro dos outros
	Steal = {
		Hold = 2.2, Prompt = 7, Slack = 5, -- segurar o botão (s), de quantos studs, e a folga do servidor
		Every = 600, -- depois que levaram um desta pessoa, ninguém leva outro dela por tanto (s)
		Least = 2, -- quem só tem um não perde: precisa ter pelo menos tantos no mostruário
		Load = 0.55, -- o peso nas costas (0 a 1)
		Cash = 120, -- quem levou já tem todos melhores: vira dinheiro, tantos segundos da renda dele
	},
	Rate = 3, -- pedidos por segundo, por jogador
	Event = "tesouro_novo", EventStolen = "tesouro_roubado", -- Analytics
}
