--[[
	HomeLayout (ModuleScript em ReplicatedStorage > Shared): a CASA POR DENTRO de cada base. Puro, só números: é o contrato entre o cenário (Blender,
	art/blender/CasaDentro.py), o servidor (Game/Home) e a tela (HomeInside, HomeScene).
	Por fora a casa é pequena; por dentro é um salão grande, Up studs em cima do próprio terreno: ninguém vê da rua, e o X e o Z continuam os do
	terreno (zona, rota, distância até a base). A porta da rua fica sempre fechada: quem entra é levado para o tapete da entrada.
	Frame do salão (o do modelo CasaDentro<n>, com a peça Pivot na origem): a origem no meio do vão da porta de entrada, no piso (y = 0); X = a
	tangente do terreno; a sala vai para -Z (quem entra olha para -Z); Y para cima. No terreno esse frame fica em (0, Up, DoorZ), sem giro.
	Clear: as faixas onde nenhum móvel entra (o caminho da porta até o cofre, a volta do cofre, a frente da estante e dos pedestais, a máquina).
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
}

return HomeLayout
