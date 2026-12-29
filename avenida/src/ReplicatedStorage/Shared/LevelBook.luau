--[[
	LevelBook (ModuleScript em ReplicatedStorage > Shared): os 30 NÍVEIS DA BASE, num lugar só (Shared/LevelRules faz as contas).
	O nível da base é o Farm do save. Um botão só, MELHORAR A BASE, sobe tudo junto: a casa da frente, o prédio atrás dela, o muro e o portão, a máquina de
	dinheiro, a esteira e o que a pessoa ganha roubando. Cada minério são três ou quatro níveis: o primeiro traz o andar novo, e os outros enfeitam.
	Num módulo próprio porque o Config está perto do tamanho máximo; os preços e as rendas dos 30 estão no Config.Farm (Costs e Income).
	Nunca mude depois de publicar: a ordem dos minérios e o nível em que cada um começa.
]]

return {
	Open = 30, -- até que nível dá para comprar hoje: todos, desde que os oito minérios ganharam prédio, muro, portaria e sala (29/12/2026)
	-- os minérios, de baixo para cima. From = o nível em que começa; House = a casa da frente (1 a 4) e as vagas e minutos dela (Config.House); Gate = a vida do
	-- portão; High = a altura do muro; Tone = a cor do corpo, a clara e a escura (as telas e o que se pinta por cima usam estas)
	Glass = 0.5, -- a transparência do vidro dos lampiões do portão, a mesma dos postes (builder/decor.py GLASS)
	-- Top = o ponto mais alto do modelo do andar (Predio<n>), acima do chão dele, com o enfeite do telhado
	-- Lamp = a lâmpada dos lampiões do portão no modelo Muralha<n> (uma de cada lado; art/blender/Muralhas.py LAMPS), do segundo nível do minério em diante
	Ores = {
		{ Id = "Madeira", From = 1, House = 1, Gate = 100, High = 4, Tone = { { 186, 126, 72 }, { 226, 176, 116 }, { 122, 76, 42 } }, Lamp = { 6.5, 4.35, 34.42 }, Top = 21.7 },
		{ Id = "Pedra", From = 4, House = 2, Gate = 250, High = 9, Tone = { { 142, 148, 160 }, { 200, 205, 214 }, { 98, 104, 118 } }, Lamp = { 5.45, 10.18, 33.98 }, Top = 25.2 },
		{ Id = "Ferro", From = 7, House = 3, Gate = 600, High = 10, Tone = { { 86, 91, 105 }, { 199, 123, 69 }, { 58, 62, 74 } }, Lamp = { 7.75, 7.09, 34.46 }, Top = 18.2 },
		{ Id = "Aco", From = 11, House = 4, Gate = 1000, High = 11, Tone = { { 157, 180, 204 }, { 238, 243, 248 }, { 108, 134, 162 } }, Lamp = { 5.16, 11.36, 34 }, Top = 22.6 },
		{ Id = "Ouro", From = 15, House = 4, Gate = 1500, High = 12, Tone = { { 242, 178, 51 }, { 255, 217, 120 }, { 190, 128, 24 } }, Lamp = { 5.2, 13.26, 34 }, Top = 20.4 },
		{ Id = "Esmeralda", From = 19, House = 4, Gate = 2200, High = 12, Tone = { { 30, 154, 102 }, { 143, 224, 184 }, { 18, 104, 70 } }, Lamp = { 5.2, 13.04, 33.9 }, Top = 22.7 },
		{ Id = "Rubi", From = 23, House = 4, Gate = 3000, High = 12, Tone = { { 185, 35, 63 }, { 245, 138, 156 }, { 124, 20, 42 } }, Lamp = { 5.2, 13.12, 33.95 }, Top = 26.6 },
		{ Id = "Diamante", From = 27, House = 4, Gate = 4000, High = 12, Tone = { { 159, 221, 242 }, { 255, 255, 255 }, { 96, 170, 204 } }, Lamp = { 5.2, 12.82, 33.95 }, Top = 31.1 },
	},
	-- o prédio, no frame do terreno (a âncora Anchors; +Z = a praça): Z = o meio dele, atrás da casa; W e D = a largura e o fundo do miolo; Floor = a altura de cada
	-- andar; Wing = a largura do anexo de trás. A Madeira é o puxadinho (Lean: a largura e até onde vem a frente); da Pedra em diante, cada minério é um andar a mais (a Pedra são dois: o de baixo fica atrás da casa). Back = o anexo de trás
	Tower = { Z = -20.65, W = 30, D = 26, Floor = 8, Extra = 5.6, Low = 2, Back = 12, Wing = 22, Lean = { Z = -38, W = 20, Front = 18.5 } },
	-- a portaria (Portaria<n>, da Pedra em diante), no frame da porta (a âncora Door; +Z = a praça): o volume que sai da parede do prédio com a porta da base.
	-- Room = o hall de dentro (x0, x1, fundo), por onde a porta gira; Perch = onde a sirene do alarme pousa, em cima dela
	-- (x, z), entre o emblema e a torrinha: ali só cabe a cúpula, sem as cornetas, com Siren do tamanho. Lamps = a lâmpada da lanterna da direita de cada minério, e Hall = a luz de dentro (LAMPS e HALL do art/blender/Portarias.py). Sides = as colunas,
	-- torres ou cristais dos dois lados, que seguram o corpo: { x, z, meia largura, altura }; a outra é o espelho. Side = até onde tudo isso vai (x, z para a frente)
	Porch = { W = 15, H = 10.5, Front = -0.05, Back = -5.65, Room = { -2.5, 2.4, -5.25 }, Perch = { -5.6, -1.6 }, Siren = 0.7, Hall = { 0.6, 6.6, -2.9 }, Side = { 10.2, 1.5 },
		Lamps = { [2] = { 6.2, 9.3, 0.62 }, [3] = { 6.2, 9.2, 0.78 }, [4] = { 6.25, 9.4, 0.66 }, [5] = { 6.2, 9.24, 0.66 }, [6] = { 6.2, 9.32, 0.7 }, [7] = { 6.2, 9.3, 0.7 }, [8] = { 6.2, 9.35, 0.72 } },
		Sides = {
			[2] = { 8.66, -0.6, 0.92, 12 }, [3] = { 8.55, 0, 0.8, 11.3 }, [4] = { 8.5, 0.1, 0.78, 11.4 }, [5] = { 8.44, 0.35, 0.72, 10.7 },
			[6] = { 8.95, 0, 1, 8 }, [7] = { 8.52, 0.1, 0.8, 10.4 }, [8] = { 8.6, 0, 0.86, 10.8 },
		} :: { [number]: { number } },
	},
	Belts = { 1, 6, 8, 10, 13 }, -- em que nível a base ganha cada esteira (o Rate de cada uma está no Config.Treadmill.Tiers)
	-- o que se rouba acompanha a base: quem está num nível alto ganha RobHour vezes mais pelo mesmo roubo. É quanto um bom ladrão junta por hora pelos preços de
	-- tabela; daí em diante roubar uma hora vale o mesmo que a máquina rende nela. O valor é sempre o de quem ENTREGA: um novato com o malote de um rico ganha como novato
	RobHour = 4500000,
	-- a esteira: o número da tela cresce SpeedTimes por nível depois do Tier mais alto dos níveis de hoje (o 10); as pernas ganham só SpeedLegs studs/s por nível
	SpeedTimes = 1.5, SpeedLegs = 0.15,
}
