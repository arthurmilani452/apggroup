--[[
	HomeLayout (ModuleScript em ReplicatedStorage > Shared): a CASA POR DENTRO de cada base. Puro, só números: é o contrato entre o cenário (Blender,
	art/blender/CasaDentroA.py e CasaDentroB.py), o servidor (Game/Home) e a tela (HomeInside, HomeScene).
	Por fora a casa é pequena; por dentro é um salão grande, Up studs em cima do próprio terreno: ninguém vê da rua, e o X e o Z continuam os do
	terreno (zona, rota, distância até a base). A porta da rua fica sempre fechada: quem entra é levado para o tapete da entrada.
	Frame do salão (o do modelo CasaDentro<n>, com a peça Pivot na origem): a origem no meio do vão da porta de entrada, no piso (y = 0); X = a
	tangente do terreno; a sala vai para -Z (quem entra olha para -Z); Y para cima. No terreno esse frame fica em (0, Up, DoorZ), sem giro.
	Clear: as faixas onde nenhum móvel entra (o caminho da porta até o cofre, a volta do cofre, a frente da estante e dos pedestais, a máquina).
	Solids, Lights e Moves: o que é de cada cenário, medido nos modelos (CasaDentroA.py e CasaDentroB.py). Quem lê: o HomeRules (a colisão, no
	servidor) e o HomeInside (as luzes e o que se mexe, na tela). Mudou o modelo, mude aqui: tests/test_casa_dentro_a.py confere.
]]
local HomeLayout = {
	Up = 260,
	DoorZ = 18,
	Room = { X0 = -26, X1 = 26, Z0 = -44, Z1 = 0, H = 20 }, -- as faces de dentro das paredes; H = o teto
	Door = { W = 6, H = 8.5 }, -- o vão da porta de entrada, na parede z = 0
	Enter = { 0, -5 }, -- { x, z } de quem acabou de entrar, olhando para -Z
	Leave = 1.6, -- encostou a até tanto da parede da porta, dentro do vão: sai
	-- o palco do cofre, no fundo: Top é a altura (sobe andando). O cofre olha para a porta; Scale: vezes o Cofre de hoje (3,2 x 3 x 2,4)
	Stage = { X0 = -9, X1 = 9, Z0 = -43.5, Z1 = -32.5, Top = 0.8 },
	Vault = { X = 0, Z = -39.5, Scale = 2.1 },
	Piles = { { -5.6, -38 }, { 5.6, -38 }, { -6.6, -34.6 }, { 6.6, -34.6 } }, -- { x, z } das pilhas de dinheiro, que crescem com o cofre
	-- a parede dos troféus: a estante (o modelo Estante, 9,7 de largura e 11,9 de altura) encostada em x = X0, olhando para +X
	Shelf = { X = -24.4, Z = -20, Yaw = 90 },
	-- os três troféus que mais valem, em pedestais com redoma e luz: { x, z }, o do meio é o mais caro. Top = a altura do tampo
	Heroes = { Top = 3.2, At = { { -15, -27.5 }, { -13, -20 }, { -15, -12.5 } } },
	-- a oficina do Zé Gazua (as malas trancadas; o modelo MalaBancada), à esquerda de quem entra: a origem no piso, no meio da frente dela, que olha para
	-- o meio do salão, um pouco virada para a porta. Size = { largura, altura, fundo } do que segura o corpo
	Malas = { X = -9.6, Z = -5.6, Yaw = -94, Size = { 8.1, 11.7, 3.5 } }, -- medido nos modelos: livra as quatro casas por 0,4 (na 3 fica o mastro da rede)
	-- o alçapão do túnel (Config.Tunnel; o modelo Alcapao), à direita de quem entra, só da casa de tijolo em diante: a origem no piso, no meio dele. A
	-- dobradiça e a placa em pé ficam atrás, em -Z; a frente, +Z, olha para o meio do salão. Size = o lado do quadro. É baixinho: passa-se por cima.
	-- Map = o meio da tábua do mapa das linhas (o modelo MapaLinhas, vezes Scale), pregada na parede da porta, ao lado dela; Z por nível da casa: a mansão
	-- tem um friso dourado na parede (3,05 de altura, 0,41 para fora), e a tábua fica na frente dele
	Tunnel = { X = 7.6, Z = -6.4, Yaw = -90, Size = 5, Map = { X = 7, Y = 3.3, Z = { -0.28, -0.28, -0.28, -0.53 }, Scale = 1.2 } },
	-- o ELEVADOR dos andares de cima (Shared/FloorBook), só da base de Pedra (nível 4) em diante: encostado na parede da esquerda, entre a estante e a porta, livre nas quatro
	-- casas. X e Z = o meio do vão da porta dele, no piso; Yaw = -90: a porta olha para +X (o meio do salão) e a cabine vai até a parede. As medidas dele: FloorLayout.Lift
	Lift = { X = -22.7, Z = -11.8, Yaw = -90 },
	-- os porquinhos da senha do dia (Config.DailyCode.Marks), em pé no tampo do cofre, de frente para a porta: Y = o tampo; Scale = vezes o tamanho do
	-- modelo Porquinho (1,2 x 1,8 x 1,2); Yaw em graus
	Pigs = {
		Prata = { X = -2.15, Y = 7.84, Z = -39.3, Scale = 1.12, Yaw = 192 },
		Ouro = { X = 0, Y = 7.84, Z = -39.3, Scale = 1.35, Yaw = 180 },
		Bronze = { X = 2.15, Y = 7.84, Z = -39.3, Scale = 1.12, Yaw = 168 },
	},
	-- a máquina de dinheiro (Built.Mint), do lado direito: o frame dela no piso; Yaw em graus (a frente dela, +X, olha para o caminho do meio) e
	-- Scale = vezes o tamanho do modelo
	Machine = { X = 18.2, Z = -23.5, Yaw = 180, Scale = 0.76 },
	-- o canto de morar, do lado direito, perto da entrada (sofá, televisão, o plano do próximo golpe na parede): só enfeite
	Living = { X0 = 10, X1 = 25.5, Z0 = -15.5, Z1 = -2 },
	Clear = {
		{ X0 = -4, X1 = 4, Z0 = -32.5, Z1 = 0 },
		{ X0 = -9, X1 = 9, Z0 = -37, Z1 = -30 },
		{ X0 = -22.5, X1 = -17.5, Z0 = -31, Z1 = -8 },
		{ X0 = 10.5, X1 = 26, Z0 = -31, Z1 = -16 }, -- a máquina de dinheiro
	},
	Levels = 4, -- um cenário por nível da casa: CasaDentro1 a CasaDentro4
	-- os móveis grandes que seguram o corpo, por nível: { x0, x1, y0, y1, z0, z1 }. Até 14 por casa, nenhum nas faixas Clear; piso, paredes, palco,
	-- cofre, estante, pedestais e máquina são do HomeRules, iguais em todas
	Solids = {
		[1] = { -- o barraco do malandro
			{ 21.5, 26, 0, 8.3, -9.4, -2.4 }, -- a tevê em cima da caixa NÃO É ROUBADO
			{ 10.3, 18.9, 0, 2.1, -9.1, -3.5 }, -- a cama de palete (dá para subir)
			{ 21.8, 26, 0, 7.8, -14, -9.4 }, -- a geladeira
			{ -25.1, -23.8, 0, 9, -35.4, -34.2 }, -- o mirante: poste da frente, esquerda
			{ -14.1, -12.9, 0, 9, -35.4, -34.2 }, -- o mirante: poste da frente, direita
			{ -25.1, -24, 0, 9, -43, -41.9 }, -- o mirante: poste de trás, esquerda
			{ -14.1, -12.9, 0, 9, -43, -41.9 }, -- o mirante: poste de trás, direita
			{ -23, -14.5, 2.8, 6, -36.2, -33.6 }, -- a rede com o caramelo
			{ 19.9, 26, 0, 4, -42.3, -38 }, -- a churrasqueira
			{ 11.9, 18.5, 0, 1, -42.8, -36.4 }, -- a piscininha (o pé entra na água)
			{ -26, -23.4, 0, 3.4, -7.8, -1.4 }, -- a penteadeira dos disfarces
			{ -22.7, -15.3, 0, 6.5, -3.1, -1.7 }, -- a arara de fantasias
		},
		[2] = { -- a casinha da vó
			{ -26, -16.5, 0, 20, -32.2, -31.2 }, -- a parede do arco, esquerda
			{ 16.5, 26, 0, 20, -32.2, -31.2 }, -- a parede do arco, direita
			{ 21.3, 26, 0, 2.8, -15.3, -4.7 }, -- o sofá: o assento (dá para subir)
			{ 23.9, 26, 2.8, 5.6, -14.9, -5.1 }, -- o sofá: o encosto
			{ 14, 18.4, 0, 3, -12.1, -7.7 }, -- a mesinha do café
			{ 15.6, 20.4, 0, 3.8, -5.9, -2 }, -- a vitrola
			{ 12, 15.4, 0, 6.5, -38, -34.4 }, -- a cadeira de balanço, no quintal
			{ -26, -22.7, 0, 7.4, -28.7, -25.7 }, -- o filtro de barro no banquinho
			{ -26, -22.7, 0, 12.8, -31.1, -28.8 }, -- o relógio de pêndulo
			{ -19.5, -16.1, 0, 14, -41.1, -37.6 }, -- o tronco da mangueira
			{ 18.3, 26, 0, 8.2, -39.4, -33 }, -- o galinheiro
		},
		[3] = { -- o sobrado do chefe
			{ -22.0, -14.8, 0, 10.6, -39.5, -35.3 }, -- o aquário (redondo: duas caixas em cruz)
			{ -20.6, -16.2, 0, 10.6, -41.3, -33.5 },
			{ 19.2, 22.0, 0, 3.8, -42.8, -33.0 }, -- o balcão do bar
			{ 18.4, 26.0, 10.0, 10.7, -43.4, -31.2 }, -- o piso do mezanino
			{ 18.6, 23.8, 0, 3.1, -14.3, -5.1 }, -- a sinuca
			{ 11.4, 16.4, 0, 3.0, -8.9, -5.5 }, -- a mesa do plano (redonda)
			{ 12.2, 15.6, 0, 3.0, -10.2, -4.2 },
			{ 20.5, 25.5, 0, 6.8, -3.5, -0.7 }, -- a jukebox
			{ -23.6, -20.2, 0, 3.4, -6.6, -3.4 }, -- a rede com o caramelo (na diagonal)
			{ -20.2, -16.8, 0, 3.4, -5.2, -2.0 },
		},
		[4] = { -- a mansão do patrão
			{ -13.2, -10.0, 0, 2.0, -31.7, -29.1 }, -- o caramelo de ouro: o pedestal redondo e a estátua
			{ -12.9, -10.3, 0, 6.4, -32.4, -28.4 },
			{ -14.6, -9.8, 0, 9.0, -35.4, -32.6 }, -- a escada da esquerda, fechada pelo caramelo (embaixo do alto dela se passa)
			{ -16.2, -11.2, 0, 9.0, -39.2, -35.4 },
			{ 9.8, 14.6, 0, 9.0, -35.4, -32.6 }, -- a escada da direita, fechada pela corda
			{ 11.2, 16.2, 0, 9.0, -39.2, -35.4 },
			{ -10.5, -8.7, 0, 18.0, -43.4, -41.6 }, -- as colunas do janelão
			{ 8.7, 10.5, 0, 18.0, -43.4, -41.6 },
			{ -20.2, -16.4, 0, 7.8, -38.0, -34.0 }, -- o orelhão de ouro
			{ 16.0, 20.4, 0, 3.3, -37.6, -33.2 }, -- a mesa do banquete
			{ 16.0, 20.2, 0, 3.4, -13.0, -11.4 }, -- a banheira de dinheiro (na diagonal)
			{ 16.0, 21.2, 0, 3.4, -11.4, -8.2 },
			{ 17.7, 21.4, 0, 3.4, -8.2, -6.4 },
		},
	},
	-- as luzes redondas do modelo que eram bloco fechado: viram globo de vidro com a lâmpada dentro (a tela encolhe a acesa para
	-- Bulb do tamanho e põe o vidro em volta)
	Globes = { Bulb = 0.52, Size = 1.12, Alpha = 0.55, Color = { 214, 236, 255 }, [4] = { "Luz_Escada1", "Luz_Escada2", "Luz_Arandela1", "Luz_Arandela2", "Luz_Maquina" } } :: any,
	-- as lâmpadas de cada cenário, sem sombra: { x, y, z, alcance, brilho, r, g, b }. Até oito; a da entrada e a da máquina são do Config.Home.Inside
	Lights = {
		[1] = { -- o barraco do malandro
			{ 0, 7, -28.5, 20, 1.35, 255, 232, 204 },
			{ 6.5, 10.5, -15.5, 24, 0.8, 255, 228, 190 },
			{ 17, 9.5, -7, 20, 0.6, 255, 222, 176 },
			{ -17, 12, -18, 26, 0.7, 255, 232, 204 },
			{ 0, 14, -8, 32, 0.65, 255, 232, 206 },
			{ -18, 6, -32, 17, 0.55, 255, 214, 158 },
		},
		[2] = { -- a casinha da vó
			{ 0, 8, -28, 22, 1.05, 255, 240, 216 },
			{ 6.5, 10.5, -15.5, 24, 0.7, 255, 240, 216 },
			{ 17, 10, -8, 20, 0.55, 255, 230, 194 },
			{ -17, 12, -20, 26, 0.65, 255, 240, 218 },
			{ 0, 14, -9, 32, 0.6, 255, 240, 218 },
			{ -15, 8, -34, 18, 0.5, 255, 234, 202 },
		},
		[3] = { -- o sobrado do chefe
			{ 0, 14, -14, 38, 0.95, 226, 212, 255 }, -- o alto do meio (sem peça)
			{ 21.2, 7.2, -9.7, 18, 0.85, 255, 218, 140 }, -- Luz_Sinuca
			{ 19.6, 7.4, -37.6, 17, 0.8, 255, 206, 122 }, -- Luz_Bar
			{ -18.4, 10.2, -37.4, 20, 0.9, 100, 210, 255 }, -- Luz_Aquario
			{ -25.4, 9.2, -29.6, 19, 0.85, 255, 186, 116 }, -- Luz_Tijolo
			{ 12.2, 17.8, -14, 28, 0.9, 255, 228, 186 }, -- Luz_Maquina
			{ -10.4, 1.6, -32, 14, 0.85, 255, 228, 186 }, -- Luz_Palco1
			{ 10.4, 1.6, -32, 14, 0.85, 255, 228, 186 }, -- Luz_Palco2
		},
		[4] = { -- a mansão do patrão: noite de verdade, com a luz só em volta do lustre, das arandelas e do cofre (o dono: "tá muito iluminada")
			{ 0, 14.6, -19, 40, 0.85, 255, 226, 184 }, -- Luz_Lustre
			{ -24.6, 10, -6.3, 18, 0.9, 255, 206, 146 }, -- Luz_Arandela1
			{ -24.6, 10, -33, 18, 0.9, 255, 206, 146 }, -- Luz_Arandela2
			{ 12.2, 15.2, -14.6, 25, 0.8, 255, 220, 172 }, -- Luz_Maquina
			{ -11, 4.4, -32, 14, 0.9, 255, 206, 146 }, -- Luz_Escada1
			{ 11, 4.4, -32, 14, 0.9, 255, 206, 146 }, -- Luz_Escada2
			{ 0, 9, -29, 16, 1.1, 255, 226, 180 }, -- a frente do cofre (sem peça): ele continua sendo o que mais aparece
		},
	},
	-- o que se mexe, pelo começo do nome da peça: o ponto e o eixo, { x, y, z, ax, ay, az } (Balanca_: o gancho; Gira_: o meio). As Pisca_ não precisam
	Moves = {
		[1] = { -- o barraco do malandro
			Balanca_Bondinho1 = { -21, 27.49, -68, 0, 0, 1 },
			Balanca_Bondinho2 = { 13.5, 26.63, -68, 0, 0, 1 },
			Balanca_Fumaca = { 22.4, 3.8, -40.2, 0, 0, 1 },
			Balanca_Lustre = { 22.2, 18.6, -6.6, 0, 0, 1 },
			Balanca_Pato = { 16.1, 1.4, -38.9, 0, 0, 1 },
			Balanca_Pipa = { -7.5, 22, -58, 0, 0, 1 },
			Balanca_Rede = { -19, 6.3, -34.8, 1, 0, 0 },
			Balanca_Roupa1 = { 16.31, 17.65, -27.51, 0.99, -0.04, -0.1 },
			Balanca_Roupa2 = { 16.31, 17.65, -27.51, 0.99, -0.04, -0.1 },
			Gira_Ventilador = { 17.4, 14.4, -4.5, 0, 1, 0 },
		},
		[2] = { -- a casinha da vó
			Balanca_Balde = { -12.6, 13.6, -34.6, 1, 0, 0 },
			Balanca_Bandeira = { -11.7, 14.6, -43.1, 0, 1, 0 },
			Balanca_Cadeira = { 13.7, 0.2, -36.3, 0.88, 0, 0.47 },
			Balanca_Cortina1 = { -13.2, 13, -31.62, 1, 0, 0 },
			Balanca_Cortina2 = { 13.2, 13, -31.62, 1, 0, 0 },
			Balanca_Galinha = { 21.71, 3.1, -35.81, 0, 0, 1 },
			Balanca_Lencol1 = { 12.91, 9.03, -42.42, 0.97, 0, 0.23 },
			Balanca_Lencol2 = { 17.08, 8.72, -41.44, 0.97, 0, 0.23 },
			Balanca_Lustre = { 0, 19.4, -13.5, 0, 0, 1 },
			Balanca_Pendulo = { -24.25, 7.22, -28.86, 0, 0, 1 },
			Balanca_Pneu = { -11.6, 14.6, -36.4, 0, 0, 1 },
			Balanca_Quadro = { 25.47, 15.08, -12, 1, 0, 0 },
			Balanca_Rabo = { -14.45, 10.15, -34.85, 0, 0, 1 },
			Balanca_Vapor = { 17.4, 3.55, -9, 0, 0, 1 },
			Gira_Catavento = { 15.5, 18.31, -79.1, 0, 0, 1 },
			Gira_Disco = { 18.29, 3.8, -4.08, 0, 1, 0 },
		},
		[3] = { -- o sobrado do chefe
			Balanca_Papagaio = { 19, 10, -32.6, 0, 0, 1 },
			Balanca_Rede = { -20.2, 6.2, -4.3, 1, 0, 0 },
			Balanca_Sinuca = { 21.2, 17.85, -9.7, 0, 0, 1 },
			Gira_Boia = { 13.6, 0, -51.9, 0, 1, 0 },
			Gira_Chinelo = { 24.5, 0, -86.44, 0, 1, 0 },
			Gira_Globo = { 0, 16.2, -23.4, 0, 1, 0 },
			Gira_Peixe = { -18.4, 0, -37.4, 0, 1, 0 },
			Gira_Rotor = { -23.42, 0, -70.01, 0, 1, 0 },
			Giraz_Disco = { 23, 4.55, -2.1, 0, 0, 1 },
		},
		[4] = { -- a mansão do patrão
			Balanca_Lustre = { 0, 25, -19, 0, 0, 1 },
			Gira_Agua = { 0, 0, -62.5, 0, 1, 0 },
			Giraz_Roda = { -19.73, 8.54, -84.45, 0, 0, 1 },
		},
	},
}

return HomeLayout
