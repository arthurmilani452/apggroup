--[[
	Config (ModuleScript em ReplicatedStorage > Shared)
	TODOS os números do Roube a Avenida ficam aqui. Pra ajustar o jogo, mexa só neste arquivo.
]]

local Config = {}

Config.GameName = "ROUBE A AVENIDA"
Config.Feedback = { StoreName = "Feedback_v1", Interval = 600, MaxChars = 300, CallsPerSecond = 1 } -- botão de opinião (nunca mude o nome: tools/feedback/ler.py lê esse DataStore)
Config.DataStoreName = "AvenidaDoAssalto_v1" -- nunca mude depois de lançar (apaga o progresso de todo mundo)

---------------------------------------------------------------------
-- JOGADOR
---------------------------------------------------------------------
Config.Player = {
	WalkSpeed = 24, -- a da esteira no nível 0 (Config.Treadmill.Base)
	JumpPower = 50,
	MaxHealth = 100, -- o Humanoid nunca morre por dano do jogo (Violência Leve)
}

---------------------------------------------------------------------
-- MAPA (GDD 4)
---------------------------------------------------------------------
Config.Map = {
	PlazaRadius = 45,
	ShopBay = { 11.65, 37.2, -57.9, -31.8 }, -- a vaga do Ferro-Velho, encostada na praça do lado de fora (x0, x1, z0, z1; builder/plaza.py VAGA): quem compra ali está na praça (CombatRules.InPlaza)
	PlotRadius = 160, -- GDD diz 140, mas terrenos de 60 a 30 graus se sobrepõem nos cantos de dentro
	PlotWidth = 60, -- tangente (a frente olha a praça)
	PlotDepth = 70,
	PlotAngles = { 90, 120, 150, 180, 210, 240, 270 },
	PlotCount = 7,
	AvenueStartX = 45,
	AvenueLength = 1920,
	AvenueWidth = 48, -- de meio-fio a meio-fio (a calçada, de 10, vem depois: builder/travessas.py)
	ZoneLength = 240,
	ZoneWidth = 262,
	ZoneCount = 8,
	ActiveZones = 6, -- as zonas abertas: a Montanha Nevada e o Vulcão ainda estão em obra
}

---------------------------------------------------------------------
-- TERRENO (GDD 5)
---------------------------------------------------------------------
-- Casa: Slots = vagas de pistão, Minutes = minutos de renda que o cofre guarda, Cost = preço de chegar no nível
Config.House = {
	[1] = { Name = "Barraco", Slots = 1, Minutes = 5, Cost = 0, Enabled = true },
	[2] = { Name = "Casa de Madeira", Slots = 2, Minutes = 10, Cost = 2000, Enabled = true },
	[3] = { Name = "Casa de Tijolo", Slots = 3, Minutes = 15, Cost = 60000, Enabled = true },
	[4] = { Name = "Sobrado", Slots = 4, Minutes = 20, Cost = 2000000, Enabled = true },
	[5] = { Name = "Mansao", Slots = 5, Minutes = 30, Cost = 20000000, Enabled = false },
	[6] = { Name = "Bunker de Luxo", Slots = 6, Minutes = 45, Cost = 200000000, Enabled = false },
}

-- Cercado: Gate = vida do portão, Height = altura em studs
Config.Fence = { -- um por minério (Shared/LevelBook.Ores): ninguém compra o muro, ele sobe com a base
	[0] = { Name = "Sem cerca", Gate = 0, Height = 0, Cost = 0, Enabled = true },
	[1] = { Name = "Madeira", Gate = 100, Height = 4, Cost = 0, Enabled = true },
	[2] = { Name = "Pedra", Gate = 250, Height = 9, Cost = 0, Enabled = true },
	[3] = { Name = "Ferro", Gate = 600, Height = 10, Cost = 0, Enabled = true },
	[4] = { Name = "Aco", Gate = 1000, Height = 11, Cost = 0, Enabled = true },
	[5] = { Name = "Ouro", Gate = 1500, Height = 12, Cost = 0, Enabled = true },
	[6] = { Name = "Esmeralda", Gate = 2200, Height = 12, Cost = 0, Enabled = true },
	[7] = { Name = "Rubi", Gate = 3000, Height = 12, Cost = 0, Enabled = true },
	[8] = { Name = "Diamante", Gate = 4000, Height = 12, Cost = 0, Enabled = true },
}
Config.Gate = {
	OpenFor = 30, -- com a vida zerada, abre por 30 s
	RegenIdle = 10, -- sem golpes por 10 s, começa a recuperar
	RegenPercent = 0.05, -- 5% da vida por segundo
	AlarmEvery = 20, -- no máximo um aviso a cada 20 s
	AlarmFor = 20, -- depois de um golpe, o alarme da base fica ligado por mais 20 s
}

Config.Farm = {
	-- "mais difícil de upar e ganhar mais dinheiro" (o dono, 24/12): Income = o que cada nível rende por segundo, quase o dobro do anterior;
	-- Costs = o preço para chegar nele: os primeiros quase de graça (a máquina muda logo no começo), os últimos para muitas horas de jogo.
	-- São os 30 níveis da base (Shared/LevelBook: um botão só sobe a casa, o prédio, o muro, a máquina e a esteira juntos). Do 11 em diante o que se rouba cresce junto.
	Income = {
		2, 4, 8, 15, 30, 55, 100, 190, 350, 650, 6900, 34000, 170000, 810000, 4000000, 19000000, 93000000, 460000000, 2300000000, 11000000000, 53000000000, 260000000000,
		1300000000000, 6300000000000, 32000000000000, 150000000000000, 740000000000000, 3.5e15, 1.8e16, 8.8e16,
	},
	Costs = {
		0, 100, 500, 2500, 12000, 50000, 250000, 950000, 2860000, 8600000, 10000000, 60000000, 330000000, 1800000000, 9600000000, 52000000000, 280000000000, 1500000000000,
		8300000000000, 45000000000000, 240000000000000, 1.3e15, 7.2e15, 3.9e16, 2.1e17, 1.2e18, 6.3e18, 3.4e19, 1.8e20, 1e21,
	},
	MaxLevel = 30, -- os que existem; até onde dá para comprar hoje é o LevelBook.Open
	CollectHold = 0.5, -- segurar E no cofre
}

-- Pistões (5.4)
Config.Pistons = {
	Ferro = { Points = 1, Price = 3000, Enabled = true },
	Aco = { Points = 2, Price = 40000, Enabled = true },
	Blindado = { Points = 3, Price = 1500000, Enabled = true },
	Titanio = { Points = 4, Price = 15000000, Enabled = false },
	Quantico = { Points = 6, Price = nil, Enabled = false }, -- só cai no Cofre do Vulcão
}

---------------------------------------------------------------------
-- SERVIDOR DOS TERRENOS (GDD 5, 10)
---------------------------------------------------------------------
Config.Plots = {
	TitleTimeout = 24, -- espera pelo TitleDone antes de criar o personagem (s): passa da hora em que a abertura chega na base
	TitleDoneRate = 2, -- pedidos TitleDone por segundo por jogador
	SpawnLift = 3, -- o personagem nasce tantos studs acima do ponto Spawn
	ReloadDelay = 2, -- se o Humanoid morrer, recria o personagem depois disso (s). O "Redefinir" do menu não passa por aqui (Config.Reset)
	FallY = -50, -- abaixo disso o jogador volta para a própria base
	FallCheck = 0.5, -- de quanto em quanto tempo confere a queda (s)
	GroupCheck = 0.2, -- de quanto em quanto tempo confere quem está dentro de qual terreno (s)
	SignTick = 1, -- de quanto em quanto tempo atualiza os atributos da placa (s)
	PieceGap = 0.05, -- afastamento entre peças que se tocam (sem cintilação)
	-- "dentro do cercado" (atravessar o portão por dentro, rateio do dono que fugiu): a raiz tem de passar da face
	-- de dentro do cercado por tantos studs nos 4 lados; encostado no portão por fora não conta (>= 1,5)
	FenceInside = 1.5,
	-- Grupos de colisão (um de cada por terreno): nome + índice do terreno
	-- People = quem não tem terreno. As pessoas não batem umas nas outras: em cima da cabeça de um amigo dava para pular o muro
	Groups = { Gate = "GatePlot", Owner = "OwnerPlot", Exit = "ExitPlot", Door = "DoorPlot", People = "People" },
	Sky = 40, -- a parede invisível em cima do muro e do portão vai até esta altura: para entrar, só arrombando o portão
}

-- >>> RESETAR (Game/Reset): o "Redefinir" do menu do Roblox leva a pessoa para a base dela
Config.Reset = {
	Rest = 10, -- o respiro entre um e outro (s)
	Hold = 1, -- por quanto tempo depois de nascer quem aparecer no ponto da praça é levado para casa (s)
	Check = 0.1, -- de quanto em quanto tempo olha (s)
	Near = 25, -- até onde vale "no ponto de nascer da praça" (studs)
	Rate = 2, -- pedidos por segundo que o servidor escuta de cada um
}
-- <<< RESETAR

-- Visual do terreno: peças montadas pelo PlotBuilder (um modelo em ReplicatedStorage/Models3D com o nome certo troca a peça)
-- Cores em {r, g, b}. W = largura, D = fundo (a partir da porta para dentro), H = altura da parede (os dois andares no 4).
-- Tudo em studs, no espaço do terreno (X: tangente, Z: frente, Y: para cima a partir do chão do terreno).
Config.PlotLook = {
	Wall = 1, -- espessura das paredes da casa e do cercado
	Jitter = 0.06, -- variação de brilho de cada peça (±6%, sorteio fixo por terreno: GDD 13.1)
	Sink = 0.3, -- paredes, pilares, postes e degraus entram tanto no chão (sem fresta em cima do terreno)
	FloorTop = 0.35, -- piso de dentro da casa e da varanda (o pátio de concreto fica em 0,1)
	Door = {
		Width = 4, Height = 6, Thick = 0.4, Trim = 0.45, -- batente
		Material = "WoodPlanks", Knob = { 255, 200, 61 },
	},
	Vault = {
		Size = { 3.2, 3, 2.4 }, Color = { 58, 66, 84 }, Material = "Metal", Feet = 0.35,
		Front = { 150, 158, 172 }, Dial = { 255, 200, 61 }, Dark = { 34, 38, 48 }, Gold = { 255, 200, 61 },
		Rug = { 170, 46, 52 }, -- tapete embaixo do cofre
	},
	Window = { Frame = 0.35, Glass = { 170, 215, 240 }, GlassAlpha = 0.35, Room = { 255, 222, 160 }, Sill = { 236, 232, 222 } },
	-- lâmpada da varanda e do teto (sobre o cofre); Glass: o globo de vidro em volta da lâmpada da porta
	Lamp = { Color = { 255, 214, 150 }, Range = 16, Brightness = 1.2, Glass = { Size = 1.25, Color = { 214, 236, 255 }, Alpha = 0.55 } },
	Roof = { Thick = 0.5, Eave = 1.1, Gable = 0.7, Ridge = 0.9 }, -- beiral na frente/fundo e nas laterais, cumeeira
	House = {
		-- Barraco: tábuas gastas, remendo de zinco, telhado de zinco, toldo na porta e cano de fogão
		[1] = {
			W = 14, D = 18, H = 8, Floors = 1, Rise = 3.4,
			Wall = { 150, 124, 96 }, Material = "WoodPlanks", Trim = { 112, 86, 62 }, TrimMaterial = "Wood",
			Roof = { 150, 156, 160 }, RoofMaterial = "CorrodedMetal", Door = { 120, 92, 66 },
			Patch = { 176, 104, 62 }, Window = { 2.4, 2.2 }, Front = { 5.2 }, Side = 1,
			Porch = "Awning", Chimney = "Pipe",
		},
		-- Casa de Madeira: tábuas cor de mel, cantos e molduras brancos, varanda com telhadinho, chaminé de tijolo
		[2] = {
			W = 16, D = 20, H = 9, Floors = 1, Rise = 4.2,
			Wall = { 206, 152, 98 }, Material = "WoodPlanks", Trim = { 244, 240, 230 }, TrimMaterial = "SmoothPlastic",
			Roof = { 120, 70, 52 }, RoofMaterial = "Slate", Door = { 66, 120, 92 },
			Window = { 2.6, 2.8 }, Front = { 5.8 }, Side = 1, Flowers = true,
			Porch = "Gable", Chimney = "Brick", Corners = "Boards",
		},
		-- Casa de Tijolo (como no rascunho): tijolo, cantoneiras de pedra, telhado vermelho, rodapé de pedra
		[3] = {
			W = 20, D = 22, H = 10, Floors = 1, Rise = 5.2,
			Wall = { 182, 84, 64 }, Material = "Brick", Trim = { 200, 200, 196 }, TrimMaterial = "Concrete",
			Roof = { 190, 56, 46 }, RoofMaterial = "Slate", Door = { 70, 74, 84 },
			Window = { 2.6, 3 }, Front = { 6.2 }, Side = 2, Flowers = true, -- à esquerda da porta ficam as travas
			Porch = "Gable", Chimney = "Brick", Corners = "Quoins", Plinth = { 140, 140, 136 },
		},
		-- Sobrado: dois andares de verdade (laje, faixa entre os andares), sacada com balaústres sobre a varanda
		[4] = {
			W = 24, D = 24, H = 16, Floors = 2, Rise = 6.2,
			Wall = { 238, 228, 208 }, Material = "Concrete", Trim = { 252, 250, 246 }, TrimMaterial = "SmoothPlastic",
			Roof = { 64, 80, 122 }, RoofMaterial = "Slate", Door = { 44, 66, 112 },
			Window = { 2.8, 3.2 }, Front = { -9.2, 7.4 }, Upper = { -8, 8 }, Side = 1,
			Porch = "Balcony", Chimney = "Brick", Corners = "Pilasters", Plinth = { 150, 146, 140 },
		},
	},
	Brick = { 160, 74, 58 }, -- chaminé de tijolo
	FloorSlab = 0.5, -- laje do segundo andar
	Floor = { 176, 134, 92 }, -- assoalho de dentro
	Fence = {
		-- Cerca de Madeira: estacas e ripas
		[1] = { Color = { 182, 132, 86 }, Material = "WoodPlanks", Gate = { 150, 102, 62 }, Spacing = 4.8 },
		-- Alambrado: postes de cano, tela (chapa fina translúcida) e canos em cima, no meio e embaixo
		[2] = {
			Color = { 170, 178, 188 }, Material = "Metal", Gate = { 150, 160, 172 }, Spacing = 5,
			Mesh = { 160, 168, 178 }, MeshMaterial = "DiamondPlate", MeshAlpha = 0.45,
		},
		-- Muro de Tijolo: muro com rodapé e capa de concreto, pilares e portão de grade com lanças douradas
		[3] = {
			Color = { 176, 92, 72 }, Material = "Brick", Gate = { 48, 50, 58 }, Spacing = 12.5,
			Pillar = { 150, 70, 56 }, Cap = { 214, 210, 202 }, Gold = { 255, 200, 61 },
		},
	},
	GateWidth = 8,
	-- as folhas do portão (o frame dele: no chão, no meio do vão, +Z = a rua): a dobradiça a Hinge studs do meio e até quantos graus cada
	-- cercado abre sem encostar no poste (o pilar do muro é mais largo)
	GateLeaf = { Hinge = 3.8, Stop = { 98, 98, 88 } },
	Padlock = { 255, 196, 48 },
	-- Pistões: travas grossas que atravessam a porta saindo de cilindros na parede (como no rascunho).
	-- Size = a haste (diâmetro, comprimento, diâmetro); ao abrir, a haste entra no cilindro (Invasion: PistonSink).
	Piston = {
		Size = { 0.5, 4.6, 0.5 },
		Barrel = 1.05, -- diâmetro do cilindro
		First = 1, -- altura da primeira trava acima do piso
		Spacing = 1.25, -- distância entre uma trava e a seguinte
		Colors = { Ferro = { 140, 140, 146 }, Aco = { 104, 138, 184 }, Blindado = { 196, 150, 40 } },
		Rod = { 214, 220, 228 }, Stripe = { 255, 200, 61 }, Dark = { 42, 44, 52 },
		On = { 60, 255, 110 }, Off = { 255, 70, 60 }, -- luz da vaga ocupada / vazia
		Pull = 4.35, -- quanto a haste dos modelos Trava<Id> recolhe na tela (DoorFX): a ponta fica rente à boca do tambor
		-- onde fica o volante (a peça Valvula) de cada modelo Trava<Id>, no frame da trava: o eixo é o Z
		Wheels = { Ferro = { -4.34, 0, 0.7 }, Aco = { -4.97, 0, 0.66 }, Blindado = { -4.42, 0, 0.68 } },
	},
	-- Máquinas da farm: a partir do nível From, Count máquinas (a maior linha que couber vale)
	FarmMachines = { { From = 10, Count = 3 }, { From = 5, Count = 2 }, { From = 1, Count = 1 } },
	FarmSpacing = 5, -- distância entre máquinas no sentido da frente do terreno
	-- Máquina de grana (impressora): corpo, tambor com luz verde, bandeja com maços de notas; a frente olha o caminho
	Machine = {
		Size = { 3, 2.6, 4 }, -- fundo (para o caminho), altura do corpo, largura
		BodyColor = { 58, 62, 74 }, TrimColor = { 255, 200, 61 }, Light = { 40, 230, 100 },
		Bills = { 96, 170, 86 }, Band = { 246, 240, 214 }, Base = { 92, 96, 106 },
		-- Task 27: as peças que se mexem da Farm do Blender (no frame da máquina: no chão, a frente +X), como as âncoras do
		-- mapa (Pivot_/Axis_): o Rolo gira no eixo dele (Spin = "<rótulo>:<rpm>") e a Nota sai da fenda ao longo do eixo dela
		-- até a bandeja (Print = "<rótulo>:<studs>"); quem mexe é a Vida no mapa (Task 24)
		Moving = {
			Rolo = { Point = { 1.62, 2.55, 0 }, Axis = { 0, 0, 1 } },
			Nota = { Point = { 1.55, 2.12, 0 }, Axis = { 0.8, -0.6, 0 } },
		},
		Spin = "Rolo:40",
		Print = "Nota:1.2",
	},
	-- A máquina de dinheiro grande (Maquina1 a Maquina15 do Blender, regras no Shared/MintLook): uma por base, na âncora Farm, no chão, a frente
	-- +X (o caminho do meio). Da 1 à 10, uma por nível; as outras são visuais extras, que abrem com Delivered entregas feitas. Tudo no frame dela:
	-- Slot = a boca por onde a nota sai, Out = para onde, Pile = (x, z) do monte onde ela cai, Spin = { ponto, eixo } da peça Gira (os três
	-- iguais ao models.json) e Bodies = o corpo que não deixa passar, em caixas { X0, X1, Z0, Z1, Top }
	Mint = {
		Stages = {
			{ Color = { 255, 176, 92 }, Slot = { 1.247, 2.881, 0 }, Out = { 0.944, -0.33, 0 }, Pile = { 4.816, 0 }, Spin = { { -1.548, 7.138, 3.956 }, { 0, 0, 1 } },
				Bodies = { { -3.8, 2.9, -4.3, 3, 7.9 }, { 3.6, 5.9, -2, 2, 1.1 } } }, -- carimbo
			{ Color = { 60, 190, 255 }, Slot = { 1.575, 2.7, 0 }, Out = { 0.958, -0.287, 0 }, Pile = { 6.57, 0 }, Spin = { { -1.62, 2.43, 4.365 }, { 0, 0, 1 } },
				Bodies = { { -4.5, 4.9, -5.2, 3.8, 9.2 }, { 5.4, 7.7, -2, 2, 1.1 } } }, -- impressora
			{ Color = { 110, 232, 255 }, Slot = { 1.564, 6.762, 0 }, Out = { 0.989, 0.148, 0 }, Pile = { 5.52, 0 }, Spin = { { 1.61, 3.404, 0 }, { 1, 0, 0 } },
				Bodies = { { -4.4, 2.1, -3.6, 3.6, 11.3 }, { 4.3, 6.6, -2, 2, 1.1 } } }, -- lava-dinheiro
			{ Color = { 255, 140, 180 }, Slot = { 3.283, 3.283, 0 }, Out = { 0.912, -0.41, 0 }, Pile = { 6.272, 0 },
				Bodies = { { -4.5, 3.9, -4.5, 4.2, 10.6 }, { 5.1, 7.4, -2, 2, 1.1 } } }, -- porquinho ladrão
			{ Color = { 255, 92, 80 }, Slot = { 2.75, 2.75, 0 }, Out = { 0.928, -0.371, 0 }, Pile = { 6.3, 0 }, Spin = { { 2.62, 5.25, 0 }, { 1, 0, 0 } },
				Bodies = { { -3.2, 3.1, -5.4, 5.2, 12 }, { 5.1, 7.4, -2, 2, 1.1 } } }, -- chiclete de moeda
			{ Color = { 110, 230, 90 }, Slot = { 3.498, 6.413, 0 }, Out = { 0.981, 0.196, 0 }, Pile = { 8.056, 3.392 },
				Bodies = { { -6.4, 6.9, -4.8, 4.8, 11.6 }, { 6.9, 9.2, 1.4, 5.4, 1.1 } } }, -- sapo real
			{ Color = { 255, 170, 60 }, Slot = { 3.416, 8.344, 0 }, Out = { 0.898, 0.439, 0 }, Pile = { 7.056, 0 },
				Bodies = { { -6.6, 4.1, -5.5, 5.4, 10.1 }, { 5.9, 8.2, -2, 2, 1.1 } } }, -- canhão de notas
			{ Color = { 255, 110, 70 }, Slot = { 1.82, 2.86, 0 }, Out = { 0.995, 0.1, 0 }, Pile = { 8.32, -3.12 }, Spin = { { 1.56, 6.344, -2.86 }, { 1, 0, 0 } },
				Bodies = { { -5.8, 7.1, -6.1, 5, 12 }, { 7.1, 9.4, -5.1, -1.1, 1.1 } } }, -- fábrica
			{ Color = { 90, 236, 120 }, Slot = { 1.045, 5.225, 0 }, Out = { 0.995, -0.1, 0 }, Pile = { 5.5, 0 },
				Bodies = { { -5.8, 4.3, -4.6, 5.6, 12 }, { 4.3, 6.6, -2, 2, 1.1 } } }, -- árvore do dinheiro
			{ Color = { 255, 214, 80 }, Slot = { 3.538, 5.742, 0 }, Out = { 0.989, -0.148, 0 }, Pile = { 7.83, 0 }, Spin = { { -4.756, 8.816, 0 }, { 1, 0, 0 } },
				Bodies = { { -5.8, 6.6, -7.6, 7.6, 12 }, { 6.6, 8.9, -2, 2, 1.1 } } }, -- leão de ouro
			{ Color = { 255, 90, 70 }, Slot = { 0.2, 8.2, 0 }, Out = { 0.482, 0.876, 0 }, Pile = { 6, 0 }, Spin = { { 0.9, 2.5, 4.72 }, { 0, 0, 1 } }, Delivered = 10,
				Bodies = { { -5, 4.4, -6.2, 5.5, 9.5 }, { 4.8, 7.1, -2, 2, 1.1 } } }, -- torradeira
			{ Color = { 80, 170, 255 }, Slot = { -1.3, 9.2, 0 }, Out = { 0.41, 0.912, 0 }, Pile = { 6.2, 0 }, Delivered = 25,
				Bodies = { { -4.8, 4.3, -4.8, 4.9, 12 }, { 5, 7.3, -2, 2, 1.1 } } }, -- baleia
			{ Color = { 60, 232, 220 }, Slot = { 2.009, 3.626, 0 }, Out = { 0.944, -0.33, 0 }, Pile = { 5.488, 0 }, Spin = { { -1.372, 13.72, 0 }, { 0, 1, 0 } }, Delivered = 50,
				Bodies = { { -5.6, 2.3, -5.7, 5.7, 12 }, { 4.3, 6.6, -2, 2, 1.1 } } }, -- robô do caixa
			{ Color = { 180, 120, 255 }, Slot = { 4.465, 5.415, 0 }, Out = { 0.912, 0.41, 0 }, Pile = { 6.555, 0 }, Delivered = 100,
				Bodies = { { -5.1, 4.9, -4.5, 4.2, 12 }, { 5.4, 7.7, -2, 2, 1.1 } } }, -- gênio
			{ Color = { 255, 120, 200 }, Slot = { 3.75, 1.35, 0 }, Out = { 0.995, -0.1, 0 }, Pile = { 6.2, 0 }, Spin = { { -1.2, 5, 0 }, { 0, 1, 0 } }, Delivered = 200,
				Bodies = { { -6.2, 5, -5.1, 5.1, 12 }, { 5, 7.3, -2, 2, 1.1 } } }, -- carrossel
		},
	},
	-- O canto do quintal em que a máquina ficava, agora que ela mora dentro de casa (Config.Home): um jardinzinho com modelos que o mapa já usa, em
	-- cima do mesmo piso, um para cada casa. No frame da âncora Farm (o +X é o caminho do meio, o +Z é a rua): Items = { modelo, x, z, giro em
	-- graus, tamanho }; Bodies = o que não deixa passar, em caixas { X0, X1, Z0, Z1, Top }; o lado do caminho fica livre para entrar
	Corner = {
		Clear = { Agua = 0.3, Jato = 0.35 }, -- a transparência das peças de água (como nas fontes do mapa)
		Houses = {
			{ -- barraco: a boia de pato gigante que ele chama de piscina, e a cadeira de praia
				Items = { { "BoiaPato", -2.6, -3.4, 45, 1.15 }, { "CadeiraPraia", 1.4, 4.4, 235, 1.1 }, { "Vaso", 5.4, -7.8, 0, 1 }, { "TufoFlores", -6.6, 7.2, 20, 1.1 }, { "TufoFlores", 6.8, 7.4, 80, 0.9 } },
				Bodies = {},
			},
			{ -- a casinha: guarda-sol e duas espreguiçadeiras olhando a rua
				Items = { { "GuardaSol", -0.6, -2.2, 0, 1 }, { "CadeiraPraia", -3.7, 0.4, 188, 1.1 }, { "CadeiraPraia", 2.5, 0.4, 172, 1.1 }, { "Vaso", -6.2, -7.8, 0, 1 }, { "Vaso", 5.4, -7.8, 0, 1 }, { "TufoFlores", -6.6, 7.2, 40, 1.1 } },
				Bodies = {},
			},
			{ -- o sobrado: a árvore florida com o banco embaixo
				Items = { { "ArvoreFlorida", -3.2, -3.6, 0, 1 }, { "Banco", -2.6, 1.8, 0, 1 }, { "Flores", -6.6, 3, 0, 1.15 }, { "Flores", 1.6, 2.6, 70, 1.15 }, { "Vaso", 5.4, -7.8, 0, 1 }, { "TufoFlores", -6.6, 7.4, 20, 1.1 }, { "TufoFlores", 6.8, 7.4, 100, 1.1 } },
				Bodies = { { -3.9, -2.5, -4.3, -2.9, 5 }, { -5.1, -0.1, 0.9, 2.6, 1.6 } },
			},
			{ -- a mansão: a fonte, com as topiarias nos cantos
				Items = { { "FonteNobre", 0, 0, 0, 1 }, { "TopiariaBola", -7, -7.6, 0, 1 }, { "TopiariaBola", -7, 7.6, 0, 1 }, { "TopiariaBola", 7.6, -7.6, 0, 1 }, { "TopiariaBola", 7.6, 7.6, 0, 1 } },
				Bodies = { { -6, 6, -6, 6, 1.4 }, { -0.8, 0.8, -0.8, 0.8, 6.8 } },
			},
		},
	},
	Bush = { 74, 150, 66 },
	Flowers = { { 255, 111, 181 }, { 255, 200, 61 }, { 255, 90, 80 }, { 170, 120, 255 } },
	-- Task 27: a cor de cada terreno, na ordem dos terrenos (as estacas dos cantos e as linhas pintadas do gerador, que tem a
	-- mesma lista em builder/bases.py)
	Colors = {
		{ 255, 90, 80 }, { 255, 160, 60 }, { 255, 220, 70 }, { 90, 200, 110 }, { 60, 190, 230 }, { 110, 120, 250 },
		{ 230, 110, 220 },
	},
	-- Esteira de velocidade (o Esteira do Blender; a parte D faz funcionar): na âncora Treadmill do terreno, no chão; a lona
	-- corre no eixo X e o painel fica no -X (quem corre olha para o caminho do meio). Colidem a lona (Belt, onde se pisa) e o
	-- painel (Console, com o Attachment SignPoint da placa da esteira); o resto é enfeite.
	Treadmill = {
		-- o lugar da esteira no terreno, do lado de fora do muro, em cima do palco (os mesmos números do builder/bases.py, STAGE e
		-- TREADMILL): (x, z) no frame do terreno e a altura do palco. Vale quando o mapa não tem a âncora Treadmill
		At = { 17.4, 53.53 },
		Up = 0.7,
		Yaw = 0, -- o giro (graus) sai do lugar, logo abaixo da tabela: quem corre olha reto para o centro da praça
		Belt = { X0 = -4.2, X1 = 5, Half = 2.4, Top = 0.8 }, -- a lona: de X0 a X1, meia largura em z, topo
		Console = { X0 = -5, Top = 4.4 }, -- o painel: de X0 até a lona, até Top
		-- ela fica do lado de fora do muro, mas perto dela a pessoa também está em casa: o painel da base abre e as melhorias são vendidas (a
		-- placa de melhorar o treino fica no palco). Contado do meio da lona (studs): o raio vai do portão até a outra beira do palco, sem buraco
		-- no caminho (tests/test_bases.py), quanto para baixo e quanto para cima
		Near = { Radius = 30, Down = 4, Up = 20 },
		SignPoint = { -4.6, 5.8 }, -- a placa da esteira (parte D): x e y, no meio (z = 0)
		Colors = { Belt = { 40, 42, 52 }, Frame = { 200, 206, 216 }, Screen = { 60, 190, 255 } },
		-- o corpo de cada esteira do nível que não deixa passar, no frame dela, em caixas { X0, X1, Top, Half } (o desenho é o do Blender)
		Bodies = {
			{ { -7.4, -5, 7.2, 2.9 } }, -- velha
			{ { -8.6, -5, 5.8, 5.4 }, { -5.8, -5, 7.2, 2.5 } }, -- academia
			{ { -7.2, -5, 7, 2.8 }, { -11.6, -7.2, 1.8, 1.7 } }, -- turbo
			{ { -9.4, -5, 8.2, 3.8 }, { -13, -9.4, 6, 1.6 } }, -- tubarão
			{ { -7.2, -5, 7.1, 5.5 } }, -- neon
			{ { -7.4, -5, 7.4, 3.3 }, { -11.9, -7.4, 3.5, 3.6 } }, -- viatura
			{ { -7.3, -5, 7.7, 3.3 }, { -11.4, -5, 3.6, 2.9 } }, -- pirata
			{ { -9.8, -5, 8, 3.8 } }, -- robô
			{ { -9.6, -5, 8.4, 4.3 } }, -- cofre
			{ { -6, -5, 6.9, 3 } }, -- OVNI
			{ { -6.6, -5, 9.6, 4.5 } }, -- ouro
			{ { -6.4, -5, 9.2, 4.4 } }, -- diamante
			{ { -12.6, -5, 4, 4 }, { -11, -5, 10, 2.3 } }, -- vulcão
			{ { -10.6, -5, 10, 2.8 }, { -8.8, -7, 7.4, 5.1 } }, -- foguete
			{ { -11.6, -5, 8.4, 3.9 } }, -- dragão
		},
		-- o das esteiras refeitas (EsteiraNova<n>), que têm outro desenho: vale quando a nova é a que está na base
		NewBodies = {
			[1] = { { -8.9, -5, 8.2, 3.7 } }, -- velha
			[2] = { { -10.4, -5, 7.2, 2.75 } }, -- academia
			[3] = { { -8.8, -5, 7.5, 2.9 }, { -11, -8.8, 2.2, 3.8 } }, -- turbo
			[4] = { { -11, -5, 7.2, 4 } }, -- tubarão
			[5] = { { -8.8, -5, 8.2, 5.6 } }, -- neon
			[6] = { { -8.2, -5, 7, 3.1 }, { -11, -8.2, 3.6, 3.2 } }, -- viatura
			[7] = { { -9.9, -5, 8.2, 3.9 } }, -- pirata
			[8] = { { -10.2, -5, 11, 3.4 } }, -- robô
			[9] = { { -9.7, -5, 8.2, 4.1 } }, -- cofre
			[10] = { { -5.9, -5, 7.4, 2.7 } }, -- disco voador
			[11] = { { -10.3, -5, 7.6, 3.9 } }, -- ouro
			[12] = { { -10.3, -5, 9, 3.7 } }, -- diamante
			[13] = { { -10.6, -5, 8, 3.6 } }, -- vulcão
			[14] = { { -10.6, -5, 11, 2.9 }, { -8.8, -7, 8.8, 4.6 } }, -- foguete: o casco, e os propulsores do lado
			[15] = { { -10.4, -5, 6.5, 3.4 }, { -9, -5.6, 11, 1.5 } }, -- dragão: o peito, e o pescoço com a cabeça
		},
		-- o das esteiras tradicionais com tema (EsteiraTema<n>): o arco e o que cada uma tem atrás dele. GlassAlpha = o vidro delas
		GlassAlpha = 0.4,
		ThemeBodies = {
			[1] = { { -7.4, -5, 8.2, 3 } }, -- ferro-velho
			[2] = { { -7.4, -5, 8.2, 2.9 } }, -- academia
			[3] = { { -8.6, -5, 8.1, 3.3 }, { -9.5, -5.6, 3.6, 5.1 } }, -- turbo
			[4] = { { -7.8, -5, 8.6, 4.2 }, { -6.7, -5, 10.7, 4.8 } }, -- fliperama
			[5] = { { -7.3, -5, 7, 2.9 }, { -6.5, -5, 9.7, 5.4 } }, -- neon DJ
			[6] = { { -10.8, -5, 5.5, 4.6 }, { -9.4, -5, 9, 4.6 } }, -- viatura roubada
			[7] = { { -9, -5, 9.8, 4.2 }, { -6.1, -5, 10, 4.6 } }, -- pirata
			[8] = { { -7.2, -5, 9, 4.7 }, { -7.4, -5, 12, 2.4 } }, -- tóxica
			[9] = { { -8.9, -5, 7, 4.2 }, { -8.9, -5, 15.5, 4.8 } }, -- cofre-forte
			[10] = { { -8.2, -5, 11.8, 3.7 }, { -6.1, -5, 12, 4.6 } }, -- mecha
			[11] = { { -6.9, -5, 7.5, 3.3 }, { -6.2, -5, 12, 4.2 } }, -- samurai
			[12] = { { -8.6, -5, 6.5, 2.9 }, { -6.5, -5, 9, 4.6 } }, -- gelo eterno
			[13] = { { -9.8, -5, 9, 4.4 }, { -6.2, -5, 8.5, 4.6 } }, -- lava
			[14] = { { -7.4, -5, 7, 2.8 }, { -6.4, -5, 12, 5.1 } }, -- galáxia
			[15] = { { -7.7, -5, 7.7, 4.9 }, { -7.4, -6.4, 17, 4.8 } }, -- trovão supremo
		},
		-- a tela do painel (parte D, Task 6): o SurfaceGui TreadmillScreen da Console, na placa ScreenBoard em cima do painel,
		-- no SignPoint (o lugar que o Esteira do Blender deixou livre), virada para quem corre (+X): W de largura (z), H de
		-- altura e Thick de grossura. A placa é invisível e não colide (o quadro do SurfaceGui faz o visual); na face do painel
		-- a tela ficaria entre a capota e a cabeça do modelo, pequena demais para ler no celular. O texto e a barra são da tela
		-- de cada jogador (WorldSigns), no idioma dele
		Screen = {
			W = 4.4, H = 1.9, Thick = 0.1, PixelsPerStud = 50,
			Back = { 16, 22, 44 }, Edge = { 60, 190, 255 }, BarBack = { 34, 44, 80 }, Fill = { 60, 190, 255 },
		},
	},
}
do -- a esteira de velocidade: do lugar dela até o centro da praça (0, 0), onde ficam a fonte e a árvore de Natal (o painel é o -X dela)
	local T = Config.PlotLook.Treadmill
	T.Yaw = math.deg(math.atan2(Config.Map.PlotRadius - T.At[2], T.At[1]))
end

---------------------------------------------------------------------
-- ECONOMIA (GDD 5.3)
---------------------------------------------------------------------
-- o dinheiro a mais (Game/Bonus): o renascer, o passe e os eventos se multiplicam, no máximo até aqui
Config.Bonus = { Max = 10 }

Config.Economy = {
	FarmTick = 1, -- de quanto em quanto tempo a farm soma no cofre (s)
	PushRate = 4, -- máximo de State por segundo por jogador
	BuyRate = 5, -- máximo de pedidos Buy por segundo por jogador
	ShopRadius = 20, -- distância máxima do balcão do Ferro-Velho para comprar pistão, decodificador, arma e estrela (studs)
	CollectHold = 0.5, -- segurar E no cofre para recolher (s)
	PromptDistance = 8, -- alcance do ProximityPrompt do cofre (studs)
	DistanceSlack = 4, -- folga de lag ao conferir a distância do cofre no Triggered (studs)
	CollectRate = 4, -- pedidos de recolher o cofre por segundo por jogador
	ShopPromptDistance = 10, -- alcance do ProximityPrompt do balcão (studs)
}

---------------------------------------------------------------------
-- INVASÃO (GDD 6)
---------------------------------------------------------------------
-- Price = nil: não se compra, só cai
Config.Decoders = {
	Comum = { Points = 1, Price = 5000, Enabled = true },
	Raro = { Points = 2, Price = nil, Enabled = true },
	Epico = { Points = 4, Price = nil, Enabled = true },
	Lendario = { Points = 7, Price = nil, Enabled = false },
}

Config.Invasion = {
	HoldDoor = 1, -- segurar E na porta para encaixar
	SecondsPerPoint = 1.5,
	StayRadius = 10,
	ResetAfter = 45,
	OpenFor = 25,
	StealHold = 3,
	StealCut = 0.4,
	MinVault = 10,
	ProtectAfterSteal = 180,
	NewbieShield = 600,
	NewbieWarnAt = 540,
	StudioShield = false, -- no Studio o escudo de novato fica desligado (para testar a invasão); true = igual ao jogo
	Tick = 0.25, -- laço dos decodificadores, da porta, do portão e do escudo (s)
	PromptDistance = 8, -- alcance dos prompts da porta e do cofre para invasores (studs)
	DistanceSlack = 4, -- folga de lag ao conferir a distância do cofre no Triggered (studs)
	HoldTolerance = 0.8, -- o servidor exige ao menos 80% do tempo segurado antes do Triggered
	HoldMargin = 3, -- e no máximo o tempo + 3 s (um segurar antigo não vale)
	RateLimit = 4, -- pedidos por segundo (porta e cofre)
	NotifyEvery = 2, -- o mesmo aviso para o mesmo jogador no máximo a cada 2 s
	DoorSwing = 85, -- graus que a porta gira para dentro ao abrir
	MoveTween = 0.4, -- tempo da porta girando e dos pistões recuando (s)
	PistonSink = 0.85, -- fração da altura que o pistão desce ao recuar
	LocksLead = 0.3, -- pontos: na tela, a trava solta esse tanto antes de o decodificador terminar (a haste recolhe a tempo)
	EjectOut = 4, -- a porta fechou com invasor dentro da casa: ele sai tantos studs à frente da porta
	UnlockedGrace = 1, -- casa sem segurança: segurar o cofre tranca o cofre por StealHold + isto (s); só um roubo estende para OpenFor
}

-- O LEMBRETE de que dá para roubar a base dos outros (dono, 29/12; contas no Shared/RaidRules, tela no RaidTip). First = quanto depois de a pessoa estar
-- jogando vem o primeiro, e Every, os seguintes (s). Minutes = o cofre tem de dar pelo menos tantos minutos da máquina dela. Again = quanto vale, na escolha,
-- quem foi apontado da última vez. Tick = de quanto em quanto tempo se olha (s)
Config.RaidTip = { First = 240, Every = 420, Minutes = 1.5, Again = 0.4, Tick = 5 }

---------------------------------------------------------------------
-- ESTABELECIMENTOS (GDD 7)
---------------------------------------------------------------------
-- Start = distância da borda da praça; Weapon = arma recomendada da zona (placa)
-- Drops: { Kind = "Decoder" | "Piston" | "Parts" | "Blueprint", Id, Chance 0..1, Count }
Config.Shops = {
	Pastelaria = {
		Zone = 1, Start = 150, Side = 1, Hold = 3, Money = 60, Reopen = 20, Weapon = "Soco", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.05, Count = 1 } },
	},
	Quiosque = {
		Zone = 2, Start = 430, Side = -1, Hold = 4, Money = 300, Reopen = 40, Weapon = "Chinelo", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 1 },
		},
	},
	Posto = {
		Zone = 3, Start = 670, Side = 1, Hold = 6, Money = 1500, Reopen = 60, Weapon = "TacoMadeira", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.25, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 2 },
			{ Kind = "Blueprint", Id = "PeDeCabra", Chance = 0.10, Count = 1 },
		},
	},
	Eletronicos = {
		Zone = 4, Start = 910, Side = -1, Hold = 8, Money = 8000, Reopen = 90, Weapon = "PeDeCabra", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Raro", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 3 },
			{ Kind = "Piston", Id = "Aco", Chance = 0.05, Count = 1 },
		},
	},
	Joalheria = {
		Zone = 5, Start = 1150, Side = 1, Hold = 10, Money = 40000, Reopen = 120, Weapon = "Estilingue", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Raro", Chance = 0.25, Count = 1 },
			{ Kind = "Decoder", Id = "Epico", Chance = 0.03, Count = 1 },
			{ Kind = "Blueprint", Id = "Pistola", Chance = 0.08, Count = 1 },
		},
	},
	Banco = {
		Zone = 6, Start = 1390, Hold = 12, Money = 200000, Reopen = 180, Weapon = "Pistola", Enabled = false,
		Drops = {
			{ Kind = "Decoder", Id = "Epico", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 8 },
			{ Kind = "Piston", Id = "Blindado", Chance = 0.05, Count = 1 },
		},
	},
	Museu = {
		Zone = 7, Start = 1630, Hold = 12, Money = 1000000, Reopen = 240, Weapon = "LancaRede", Enabled = false,
		Drops = {
			{ Kind = "Decoder", Id = "Epico", Chance = 0.25, Count = 1 },
			{ Kind = "Decoder", Id = "Lendario", Chance = 0.03, Count = 1 },
			{ Kind = "Blueprint", Id = "BazucaGrana", Chance = 0.05, Count = 1 },
		},
	},
	CofreVulcao = {
		Zone = 8, Start = 1920, Hold = 12, Money = 5000000, Reopen = 360, Weapon = "BazucaGrana", Enabled = false,
		Drops = {
			{ Kind = "Decoder", Id = "Lendario", Chance = 0.12, Count = 1 },
			{ Kind = "Piston", Id = "Quantico", Chance = 0.04, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 25 },
		},
	},
}

-- Golpes grandes: prédios fora de Workspace.Shops (Workspace.BigHeists.<id>), sem estoque, porta nem seguranças de loja. O servidor
-- (Game/Museum) sorteia Keys símbolos, um por vez, e conta Seconds para acertar todos; Hold = segurar E no pedestal (s). Vencer fecha o
-- golpe para aquele jogador por Reopen s; falhar, por Retry s, e toca o alarme. PromptDistance e Leave = até onde o pedestal é alcançado e a
-- que distância dele o golpe se perde (studs); AnswerRate = respostas por segundo aceitas de cada jogador; BackModel = o modelo do
-- Models3D que vai nas costas no lugar do malote. Money, Zone e Drops: como em Config.Shops.
Config.BigHeists = {
	MuseuSol = {
		Zone = 3, Start = 635, Side = -1, Weapon = "TacoMadeira", -- lugar e arma sugerida, para a lista de golpes (Shared/HeistBook)
		Money = 1100, Hold = 1, Keys = 4, Seconds = 16, Reopen = 125, Retry = 6, PromptDistance = 8, Leave = 12,
		AnswerRate = 8, BackModel = "MuseuReliquia",
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.35, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 5 },
			{ Kind = "Blueprint", Id = "PeDeCabra", Chance = 0.25, Count = 1 },
		},
	},
}

-- A tela do desafio (StarterPlayerScripts/MuseumScreen e MuseumGame), em pixels da tela de referência (1280 x 720). Accept = um símbolo
-- novo só aceita resposta depois disto: o segundo toque de um toque duplo não responde o símbolo seguinte; Resend = sem notícia do
-- servidor, os botões voltam a valer; Close = quanto a tela fica depois de falhar; Grace = sem notícia do fim, fecha sozinha (s)
Config.MuseumUI = {
	DisplayOrder = 12, W = 560, H = 336, Bottom = 20, ButtonSize = 112, Gap = 14, TargetSize = 104,
	Accept = 0.15, Resend = 1, Close = 0.6, Grace = 2,
}

-- A cena em quadrinhos do primeiro golpe grande (StarterPlayerScripts/Comic): três quadros e uma frase. Seconds = a cena inteira; Step =
-- de quanto em quanto tempo entra um quadro; In e Out = entrar e sair (s); PoliceDistance = com policial a menos disto, não tem cena
-- (studs); W, H e Gap = cada quadro e o espaço entre eles, em pixels da tela de referência
Config.Comic = {
	DisplayOrder = 23, Seconds = 3.4, Step = 0.5, In = 0.25, Out = 0.2, PoliceDistance = 90, W = 340, H = 300, Gap = 16,
	Models = { Place = "MuseuPredio", Prize = "MuseuReliquia", Police = "Viatura" },
}

-- Lojinhas (plano 2026-12-23): uma por zona, em Workspace.SmallShops.<id> (avenida/builder/small_shops.py), mais rápidas e que pagam menos
-- que a loja grande da mesma zona. Os campos são os de Config.Shops; quem acha uma loja pelo id é o Shared/ShopBook. A conta de partida:
-- 55% do dinheiro (arredondado), 60% do segurar, a mesma arma e a mesma espera; só caem Peças e Decodificador Comum, nunca mais do que na
-- grande (smallshops_spec trava as contas por minuto). Start e Side: o meio do prédio (o test_smallshops_map.py confere com o gerador).
-- Em 27/12 cada zona ganhou a segunda (PetShop, Surf, Fosseis, Tenis, Antiquario e Cambio), com a mesma conta da primeira dali.
Config.SmallShops = {
	Padaria = {
		Zone = 1, Start = 68.5, Side = -1, Hold = 1.8, Money = 35, Reopen = 20, Weapon = "Soco", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.03, Count = 1 } },
	},
	Sorveteria = {
		Zone = 2, Start = 263.5, Side = -1, Hold = 2.4, Money = 165, Reopen = 40, Weapon = "Chinelo", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.10, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 0.5, Count = 1 },
		},
	},
	Brinquedos = {
		Zone = 3, Start = 575.5, Side = -1, Hold = 3.6, Money = 800, Reopen = 60, Weapon = "TacoMadeira", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 0.6, Count = 1 },
		},
	},
	Arcade = {
		Zone = 4, Start = 789.8, Side = 1, Hold = 4.8, Money = 4400, Reopen = 90, Weapon = "PeDeCabra", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 0.6, Count = 2 },
		},
	},
	Relojoaria = {
		Zone = 5, Start = 1060, Side = -1, Hold = 6, Money = 22000, Reopen = 120, Weapon = "Estilingue", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.20, Count = 1 } },
	},
	-- as seis de 27/12: a segunda lojinha de cada zona, com a mesma conta da primeira, e a Câmbio, a primeira do Centro Financeiro (a escada vai até
	-- ela). Cada uma entrou no lugar de um prédio ou enfeite que era só cenário: a rua não ficou mais cheia
	PetShop = {
		Zone = 1, Start = 175, Side = -1, Hold = 1.8, Money = 35, Reopen = 20, Weapon = "Soco", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.03, Count = 1 } },
	},
	Surf = {
		Zone = 2, Start = 450, Side = 1, Hold = 2.4, Money = 165, Reopen = 40, Weapon = "Chinelo", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.10, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 0.5, Count = 1 },
		},
	},
	Fosseis = {
		Zone = 3, Start = 696, Side = -1, Hold = 3.6, Money = 800, Reopen = 60, Weapon = "TacoMadeira", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 0.6, Count = 1 },
		},
	},
	Tenis = {
		Zone = 4, Start = 930, Side = 1, Hold = 4.8, Money = 4400, Reopen = 90, Weapon = "PeDeCabra", Enabled = true,
		Drops = {
			{ Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 },
			{ Kind = "Parts", Id = "Parts", Chance = 0.6, Count = 2 },
		},
	},
	Antiquario = {
		Zone = 5, Start = 1082, Side = 1, Hold = 6, Money = 22000, Reopen = 120, Weapon = "Estilingue", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.20, Count = 1 } },
	},
	Cambio = {
		-- (a grande desta zona é o Cofrão: a conta é sobre a loja do papel, Config.Shops.Banco; a arma é a do Cofrão)
		Zone = 6, Start = 1288, Side = 1, Hold = 7.2, Money = 80000, Reopen = 180, Weapon = "TacoAluminio", Enabled = true,
		Drops = { { Kind = "Decoder", Id = "Comum", Chance = 0.15, Count = 1 } },
	},
}
-- O que é igual em todas: PerRound = roubos de caixa por rodada (o relógio é o de Config.ShopStock); PromptDistance = alcance do E no caixa e
-- nos itens (studs: o prédio tem 36 x 28, ninguém pega nada pela parede); RegisterZ = o caixa, a tantos studs do meio da rua; DoorReach = quem
-- está a até tantos studs da porta (em X) está dentro da lojinha (a rota); HudRow = a altura da linha dela no chip do estoque (a da loja
-- grande fica como sempre foi)
Config.SmallShop = { PerRound = 2, PromptDistance = 7, RegisterZ = 54, DoorReach = 18, HudRow = 26 }

-- O hacker da vitrine (pedido do dono, 2026-12-24): nas lojas grandes, a vitrine do item Lendário tem travas. O toque em HACKEAR pluga o aparelho
-- e a pessoa joga um desafio por trava (servidor: Game/Hacker; as contas: Shared/HackRules; a cena: Shared/RobItemsHack; o aparelho:
-- StarterPlayerScripts/HackGame e HackScreen; as travas que se veem: VaultLock). O que o Lendário paga não muda (Config.Loot.Value).
-- Locks = as travas da loja; Level = a linha das listas abaixo em que a primeira trava começa (cada trava seguinte anda uma linha)
Config.Hacker = {
	Shops = {
		Pastelaria = { Locks = 2, Level = 1 },
		Quiosque = { Locks = 2, Level = 1 },
		Posto = { Locks = 3, Level = 2 },
		Eletronicos = { Locks = 3, Level = 2 },
		Joalheria = { Locks = 4, Level = 1 },
	},
	-- os tempos, em segundos: Plug = plugar o aparelho, antes da primeira trava valer (a Enter da cena); Lead = nas outras; Pause = ver a trava
	-- estourar; Retry = depois do choque; First = a mais na primeira vez de cada desafio (com a dica na tela); Session = o máximo com a vitrine
	-- presa a uma pessoa; ResetAfter = ninguém mexendo, as travas fecham de novo (mais que o alarme: dá para despistar o segurança e voltar)
	Plug = 1.4, Lead = 0.3, Pause = 0.6, Retry = 3, First = 6, Session = 75, ResetAfter = 45,
	-- a vitrine abriu: o alarme toca Ring s depois, quando o item sai de lá na mão dele, ou na hora em que a pessoa se afasta Near studs. Na
	-- Joalheria o segurança fica a 14 studs: com o alarme antes, ninguém veria a abertura
	Ring = 3.2, Near = 3,
	AnswerRate = 12, Tick = 0.2, -- respostas por segundo; o laço do servidor
	Slack = 0.6, -- folga da rede para a resposta que chega no fim do tempo (s)
	-- Dial: o ponteiro vai e volta (Sweep s de ponta a ponta) e a pessoa bate Hits vezes na faixa (Band = o tamanho dela, de 0 a 1). Slop = folga
	-- na borda; Gap = entre duas batidas; Early = quanto a hora do toque pode ser velha quando chega ao servidor (s)
	Dial = { Seconds = 8, Hits = { 2, 2, 2, 2 }, Sweep = { 1.2, 1.1, 1, 0.92 }, Band = { 0.26, 0.23, 0.21, 0.19 }, Slop = 0.025, Gap = 0.12, Early = 1 },
	-- Lights: Length luzes piscam (Flash s acesa, Rest s apagada) e a pessoa repete em Seconds
	Lights = { Seconds = 7, Pads = 4, Length = { 3, 3, 3, 4 }, Flash = 0.3, Rest = 0.12 },
	-- Wires: Count fios de cores e desenhos diferentes, cada um no par dele
	Wires = { Seconds = 8, Kinds = 5, Count = { 3, 3, 3, 4 } },
	-- a tela: o aparelho embaixo, no meio, por cima das faixas pretas da cena (o cinema é 25, o título é 30). Tamanhos na referência de 1280 x 720; o
	-- UIKit.autoScale ajusta ao celular. Lift e LiftBig = com a tela em pé (celular e tablet), a distância da beirada de baixo (pixels de verdade): fica
	-- acima do botão de pulo e do direcional. Win = quanto ele fica depois da última trava: some logo, a vitrine está abrindo lá em cima. Look = de quanto em quanto tempo
	-- olha se tem segurança chegando (s)
	UI = { DisplayOrder = 26, W = 620, H = 296, Bottom = 16, Lift = 128, LiftBig = 226, Win = 0.7, Close = 0.25, Grace = 3, Look = 0.2 },
	-- as travas que se veem na vitrine (VaultLock): as cores da lâmpada
	-- Blink = quanto tempo piscam depois do choque (s)
	Look = { Locked = { 255, 62, 56 }, Open = { 70, 255, 120 }, Off = { 96, 84, 92 }, Blink = 2 },
}

Config.Alarm = { Duration = 30 } -- alarme da loja (sirene, seguranças correm, câmeras chamam reforço) (s)

-- Assalto ao caixa (7.2): o prompt do Register e as conferências do servidor
Config.Robbery = {
	PromptDistance = 10, -- alcance do prompt do caixa (studs)
	DistanceSlack = 4, -- folga de lag ao conferir a distância no Triggered
	HoldTolerance = 0.8, -- o servidor exige ao menos 80% do tempo segurado (Hold) antes do Triggered
	HoldGrace = 0.6, -- se soltar o botão ao fim do Hold, o caixa espera o Triggered por este tempo
	HoldMargin = 3, -- guarda: o caixa se libera sozinho Hold + 3 s depois de ocupado
	RateLimit = 4, -- pedidos por segundo
}

-- Estoque das lojas (parte D, Task 1): a cada Round s (o relógio do servidor, um só para todos) todas as lojas reabastecem;
-- cada loja aguenta PerRound roubos de caixa por rodada, somando todos os jogadores, e depois fica FECHADA até a rodada
-- seguinte (placa e luz vermelha na porta, o prompt do caixa some). O "Reabre" de cada jogador continua por cima. O tutorial
-- nunca fica sem loja: a Pastelaria (Tutorial.TargetShop) não tem limite para quem está nele. As contas: Shared/StockRules.
Config.ShopStock = { Round = 300, PerRound = 3 }

-- Itens das vitrines (parte D, Task 4): cada item sai uma vez por rodada, com estoque próprio (não gasta os roubos de caixa).
-- Hold: segurar E (s; o Lendário não se segura: Config.Hacker); Value: multiplicador do dinheiro do caixa da loja (valor = floor(Config.Shops[id].Money x Value));
-- LegendaryChance: a chance, por rodada e loja, de o Lendário aparecer; Glow: a cor da luz da vitrine. As contas: Shared/LootRules.
Config.Loot = {
	Hold = { Comum = 1.5, Raro = 2.5, Epico = 4 },
	Value = { Comum = 0.5, Raro = 1.5, Epico = 4, Lendario = 12 },
	LegendaryChance = 0.2,
	Glow = { Comum = { 80, 220, 100 }, Raro = { 70, 140, 255 }, Epico = { 175, 90, 255 }, Lendario = { 255, 200, 50 } },
}

-- Itens dourados e arco-íris (Shared/ShineRules sorteia, Game/Loot põe na vitrine, StarterPlayerScripts/ShineFX e ShineStreet desenham). Na virada
-- do estoque cada item de vitrine tem Chance de nascer com acabamento especial: vale Times vezes mais, e nunca mais que Cap vezes o caixa da loja
-- dele (só segura o Lendário arco-íris). Na média as vitrines rendem uns 10% a mais e quem só pega o melhor da zona, até uns 14%: o
-- tests/dourados_spec barra acima de 15%. Nada de sorteio pago: nasce igual para todo mundo e leva quem chegar primeiro.
Config.Loot.Shine = {
	Cap = 36,
	Ouro = { Chance = 1 / 20, Times = 2.5, Glow = { 255, 196, 48 } },
	ArcoIris = { Chance = 1 / 150, Times = 6, Glow = { 255, 110, 214 } },
	Solid = { TachoOuro = true, CocoDourado = true, GalaoDourado = true, RoboOuro = true, RelogioOuro = true, SonhoOuro = true, OssoOuro = true, BarraOuro = true }, -- já são de ouro no nome: viram "maciço"
	Names = { AnelPrata = "SHINE_ITEM_Anel" }, -- o nome que não combina com ouro ("Anel de prata de ouro") troca por este
	Back = 1.4, -- nas costas ele vai maior que os outros
	-- a cara. Ramp = as cores do ouro, do escuro ao claro da peça; Mirror = o quanto espelha o céu; Turn = voltas de cor por segundo; Bands = quantas
	-- voltas de cor cabem na altura do item; Sat = a força da cor; Fps = quantas vezes por segundo ela anda; Near = até onde da câmera (studs)
	Look = {
		Ramp = { { 140, 60, 4 }, { 238, 132, 12 }, { 255, 184, 30 }, { 255, 224, 104 } }, Mirror = { Ouro = 0.2, ArcoIris = 0.06 },
		Turn = 0.16, Bands = 0.7, Sat = 0.78, Fps = 15, Near = 130, Calm = 0.03, -- Calm = o Turn de quem pediu menos movimento
		Light = { Range = 15, Brightness = 3.2, Own = 1.8 }, Glints = 7, -- Light: a da vitrine muda para isto; Own = a que ele leva nas costas
	},
	-- na rua (StarterPlayerScripts/ShineStreet): no telhado enche um boneco inflável gigante do próprio item e na calçada aparece um cavalete com
	-- o cartaz "HOJE TEM!"; quando alguém leva, o boneco sai voando feito bexiga solta e o cartaz ganha o carimbo "JÁ ERA!". Um de cada por loja (o
	-- melhor item dela). Big = o lado maior do boneco nas lojas grandes e nas lojinhas; Fill e Empty = quanto demora para encher e para murchar;
	-- Sway = o balanço (graus); Near = até onde da câmera ele mexe; Gone = quanto o "JÁ ERA!" fica; Turn = virado para quem chega (graus); Floor =
	-- a altura da calçada; Stand = o tamanho do cavalete nas lojas grandes (a calçada delas é mais estreita) e nas lojinhas; Arch = o
	-- tamanho do arco-íris e quanto ele fica atrás do boneco (studs)
	Street = {
		Big = { 15, 10 }, Fill = 1.15, Empty = 1.5, Sway = 2.6, Near = 450, Gone = 9, Turn = 42, Floor = 0.2, Stand = { 0.86, 1 },
		Arch = { Size = 1.3, Behind = 5.6 },
		Light = { Range = 28, Brightness = 2.4 }, -- cada um dos dois refletores no pé dele: de noite é o que se vê de longe
		-- Roof = o ponto livre do telhado (X, Y, Z), atrás do letreiro, e Board = o da calçada (X, Z), do lado de quem chega da base. O tests/test_dourados.py confere
		-- no mapa pronto que não há nada neles
		Spots = {
			Pastelaria = { Roof = { 156.5, 20.25, 56 }, Board = { 170, 33.2 } },
			Quiosque = { Roof = { 438.5, 21.8, -52.5 }, Board = { 474.5, -33.2 } },
			Posto = { Roof = { 676.5, 20.25, 55.5 }, Board = { 701.6, 33.2 } },
			Eletronicos = { Roof = { 916.5, 20.25, -51 }, Board = { 949, -33.2 } },
			Joalheria = { Roof = { 1156.5, 20.25, 51.5 }, Board = { 1170, 33.2 } },
			Padaria = { Roof = { 101.1, 13.2, -49.5 }, Board = { 103.5, -36 } },
			Sorveteria = { Roof = { 296.1, 13.2, -49.5 }, Board = { 299, -36 } },
			Brinquedos = { Roof = { 608.1, 13.2, -49.5 }, Board = { 609, -36 } },
			Arcade = { Roof = { 822.4, 13.2, 45 }, Board = { 821.8, 36 } },
			Relojoaria = { Roof = { 1092.6, 13.2, -49.5 }, Board = { 1093, -36 } },
			PetShop = { Roof = { 208, 13.2, -57.6 }, Board = { 210.5, -36 } },
			Surf = { Roof = { 483, 13.2, 57.6 }, Board = { 485.5, 36 } },
			Fosseis = { Roof = { 729, 13.2, -57.6 }, Board = { 731.5, -36 } },
			Tenis = { Roof = { 963, 13.2, 57.6 }, Board = { 965.5, 36 } },
			Antiquario = { Roof = { 1115, 13.2, 57.6 }, Board = { 1117.5, 36 } },
			Cambio = { Roof = { 1321, 13.2, 57.6 }, Board = { 1323.5, 36 } },
		},
	},
}

-- Segurando E com cara de filme (parte D, Task 8): o que a tela de quem está perto mostra enquanto alguém segura E num caixa ou
-- num item (StarterPlayerScripts/RobberyFX; as contas no Shared/RobberyRules). Reach: o ângulo dos ombros no fundo da pegada
-- (rad; os braços vão e voltam, uma pegada por quarto do segurar). DrawerOut: quanto a gaveta do caixa sai (studs do modelo do
-- Blender, a "distance" do slide_axes da Caixa; a tela multiplica pela escala do clone). Bills: as notas que voam da gaveta para a
-- mão a cada quarto (gráficos baixos: metade). RingRadius: o raio do anel que gira em volta do caixa/item com o progresso (studs
-- do modelo, como o DrawerOut: no caixa, vezes a escala do clone; os itens vêm na escala 1).
Config.RobberyFX = { Reach = 0.9, DrawerOut = 0.8, Bills = 8, RingRadius = 2.6 }
-- A cena do roubo (cada loja tem a dela no Shared/RobActs; quem desenha é o StarterPlayerScripts/RobStage, a câmera é do RobberyScene). O que
-- está ali em cima vale para quem não tem cena: item sem ela, boneco R6, ou andando. Tempos em s, distâncias em studs.
-- Wait: andando ou no ar, depois disto o jeito simples faz as vezes até a pessoa parar; Short: com menos segurar que isto pela frente, não
-- começa. Nudge: andar menos que isto (um toque no direcional) não corta a cena. Danger: segurança ou polícia vindo atrás a menos disto, a
-- câmera volta para a pessoa se defender (a cena no corpo continua). Slack: o caixa solto a
-- menos disto do fim = roubo feito; Proof: até aqui o malote tem de estar com a pessoa, senão a cena acaba. Walk: andou isto, acaba também.
-- In e Back: o corpo entrando na pose, e voltando para o lugar quando a cena é cortada. Loose: o malote a mais disto das costas ficou torto.
-- LowShare e OtherShare: a parte do dinheiro que voa com gráficos baixos e na cena dos outros. Shake: a tremida sem a câmera da cena.
-- A câmera: 1 em cada Every roubos (Register = os caixas; as vitrines pela raridade); pulou, não volta naquela loja (Skips pulos: em nenhuma). Blend e Out: a
-- câmera indo para a cena e voltando. Nas vitrines (Shared/RobItems): Float = o quanto o item flutua acima do tampo (o ITEM_FLOAT do
-- builder/interiors.py); Lens = a folga em volta da câmera; Near = com menos desta parte da distância livre dos dois lados, a câmera não entra.
Config.RobberyFX.Scene = {
	Wait = 0.4, Short = 1, Nudge = 0.3, Danger = 16, Slack = 0.35, Proof = 0.5, Walk = 1.5, In = 0.12, Back = 0.28, Loose = 2, LowShare = 0.35, OtherShare = 0.6, Shake = 0.35,
	Every = { Register = 1, Comum = 3, Raro = 2, Epico = 1, Lendario = 1 }, Skips = 3, Blend = 0.25, Out = 0.35, Float = 0.3, Lens = 0.35, Near = 0.55,
	Glass = "Vidro_B0E2F8", -- o começo do nome da malha que junta o vidro de todas as vitrines da loja: some na cena de um item, que desenha o dela
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.6, Speed = 11, Spread = 70, Size = { 0.6, 2.2 }, Alpha = 0.4, Color = { 255, 246, 228 }, Glow = 0.1, Rise = 2, Drag = 4 },
	Shine = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 22, Life = 0.7, Speed = 20, Spread = 60, Size = { 0.6, 0 }, Alpha = 0, Color = { 255, 210, 74 }, Glow = 1, Rise = -14, Drag = 2 },
	Glint = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 26, Life = 0.6, Speed = 22, Spread = 70, Size = { 0.55, 0 }, Alpha = 0, Color = { 214, 242, 255 }, Glow = 1, Rise = -16, Drag = 2 }, -- o vidro
	Cash = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 8, Life = 0.4, Speed = 7, Spread = 45, Size = { 0.45, 0 }, Alpha = 0, Color = { 150, 255, 170 }, Glow = 1, Rise = 0, Drag = 2 },
	-- a vitrine do Lendário: o choque e a fumaça dos cantos
	Zap = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 26, Life = 0.45, Speed = 17, Spread = 85, Size = { 0.7, 0 }, Alpha = 0, Color = { 120, 200, 255 }, Glow = 1, Rise = 0, Drag = 5 },
	Steam = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.9, Speed = 12, Spread = 18, Size = { 0.6, 2.4 }, Alpha = 0.3, Color = { 244, 246, 252 }, Glow = 0.2, Rise = 4, Drag = 3 },
	Flash = { Color = { 255, 222, 130 }, Range = 18, Brightness = 5, Time = 0.35 },
	-- as vitrines: a loja escurece um pouco e o ladrão, o item e o vidro acendem (só na tela de quem rouba). Side = o quanto os lados da tela escurecem
	Grade = { Brightness = -0.07, Contrast = 0.14, Saturation = 0.14, Side = 0.45 },
	Torch = { Color = { 150, 205, 255 }, Range = 14, Brightness = 4 },
}

-- Portas da frente das lojas (Task 19, spec A.7): apertar E gira as duas folhas Angle graus pela dobradiça em Swing s, para
-- longe de quem abriu; aberta sem jogador a AutoCloseRadius studs, fecha sozinha em AutoClose s; o segurança que empurra a
-- porta fechada fica parado PushDelay s; a da loja do tutorial abre sozinha quando quem está começando chega a TutorialReach
-- (mais longe que o E: ele vem correndo a Start.Speed e bateria no vidro)
Config.ShopDoors = { Swing = 0.4, Angle = 95, AutoClose = 20, AutoCloseRadius = 10, PushDelay = 0.8, TutorialReach = 30 }

-- Seguranças (7.3). Damage 0 = só grita (pasteleiro)
Config.Guards = {
	Pasteleiro = { Health = 52, Damage = 0, Cooldown = 1, Speed = 12 },
	SalvaVidas = { Health = 60, Damage = 15, Cooldown = 1.4, Speed = 19.5 },
	Posto = { Health = 68, Damage = 20, Cooldown = 1.2, Speed = 27 },
	Eletronicos = { Health = 76, Damage = 25, Cooldown = 1.1, Speed = 31.5 },
	Joalheria = { Health = 140, Damage = 34, Cooldown = 1.0, Speed = 34.5 },
	-- os da casa do jogador (Config.HomeGuards.Guard), um por nível. By = quem derruba (a pessoa voa para a rua: Game/HomeGuards); Down = quanto fica
	-- tonto (s); Sight = de quão longe ele repara em quem entrou (o Seu Zé cochila); Wake = o susto antes de correr (s); Still = não passeia: fica no posto;
	-- Gloat = quanto ele fica por cima de quem derrubou, olhando, antes de voltar (s)
	CasaZe = { Health = 66, Damage = 20, Cooldown = 1.2, Speed = 17, By = "house", Down = 28, Sight = 15, Wake = 1.1, Still = true, Gloat = 1.2 },
	CasaNeide = { Health = 106, Damage = 25, Cooldown = 1.2, Speed = 20, By = "house", Down = 28, Sight = 24, Wake = 0.8, Still = true, Gloat = 1.2 },
	CasaTonhao = { Health = 128, Damage = 30, Cooldown = 1.2, Speed = 23, By = "house", Down = 28, Sight = 30, Wake = 0.7, Still = true, Gloat = 1.2 },
	CasaTrovao = { Health = 194, Damage = 34, Cooldown = 1.2, Speed = 27, By = "house", Down = 28, Sight = 36, Wake = 0.6, Still = true, Gloat = 1.2 },
	CasaCavaleiro = { Health = 250, Damage = 40, Cooldown = 1.2, Speed = 31, By = "house", Down = 28, Sight = 44, Wake = 0.5, Still = true, Gloat = 1.2 },
}
Config.GuardAI = {
	ChaseRadius = 40,
	LeashRadius = 60,
	DownTime = 20, -- nocauteado, fica fora 20 s
	Tick = 0.2, -- de quanto em quanto tempo a IA pensa (um laço só para todos)
	AttackReach = 4.5, -- distância (studs) para bater no alvo
	PatrolRadius = 8, -- passeio em volta do posto (studs)
	PatrolPause = { 1.5, 4 }, -- espera entre um passeio e outro (s)
	AttackerMemory = 10, -- depois de apanhar, persegue o agressor por 10 s
	ExtraDownDelay = 2, -- reforço nocauteado fica tonto por este tempo (s) e vai embora
	PatrolSpeed = 5, -- passeando em volta do posto ele anda (studs/s; o Patrol do tipo ganha); correr é só atrás de alguém
	ReturnSpeed = 11, -- desistiu e volta para o posto: um trote
	-- Back, o nocaute que se vê até o fim, no mesmo DownTime: fica sentado Sit dele, levanta (Up s) e volta a pé, ainda tonto e sem bater em ninguém, a Speed
	-- studs/s (até Fast, para chegar Spare s antes). Far = mais longe que isto do posto, foi parar onde não devia: volta de uma vez
	Back = { Sit = 0.45, Up = 0.9, Speed = 6, Fast = 16, Spare = 1, Far = 90 },
	-- Extra, o reforço da câmera: nasce em frente à porta dos fundos, a Step studs dela, e leva Arrive s empurrando a porta e tropeçando; na hora de ir embora volta
	-- até ela (em até Leave s; Near = já chegou) e some lá dentro. Quem o faz sair de dentro e entrar de volta é a tela (GuardLife, e o StaffDoor na folha da porta):
	-- Deep = quantos studs para trás do lugar dele, já dentro da parede; In = em quantos segundos sai; Turn = em quantos se vira para ela quando vai embora;
	-- Reach = de mais longe que isto não vai até ela: some
	Extra = { Step = 4.6, Arrive = 0.9, Leave = 14, Near = 2.4, Deep = 3.7, In = 0.42, Turn = 0.25, Reach = 14 },
	Gloat = 1.6, -- (s) derrubou alguém: comemora parado, do jeito dele (os da casa têm o deles no Config.Guards)
	Tired = { After = 2.5, For = 1.6 }, -- correu mais de After s e perdeu a pessoa: bufa For s, com as mãos no joelho, antes de voltar
	StuckTime = 1.5, -- sem sair do lugar por este tempo (s): tenta o caminho com PathfindingService
	PathCooldown = 2, -- mínimo entre dois cálculos de caminho do mesmo segurança (s)
	Detour = 8, -- quem travou segue o caminho até o fim, ou por este tempo (s), mesmo vendo em linha reta aonde vai
	Astray = 30, -- voltando para o posto há mais que isto (s) está num canto sem saída: vai direto para lá
	AgentRadius = 2, -- tamanho do segurança para o PathfindingService (studs)
	AgentHeight = 6, -- o corpo R15 tem até ~5,7 de altura (o da Joalheria, maior); o chapéu não colide
}
-- Polícia (parte C; plano 2026-12-18-avenida-fase3-parteC-policia): policiais a pé nas calçadas das zonas 2 a 6, que
-- perseguem quem carrega malote ou item. PerZone = quantos por zona (nenhum na 1, a do tutorial); Max = teto no servidor;
-- Speed = WalkSpeed por zona (C-1: quem foge precisa de esteira alta, ver PoliceRules.LevelToEscape); Health, Damage e
-- Cooldown do cassetete e Reach = até onde ele alcança (studs; o dos seguranças das lojas é o GuardAI.AttackReach); ChaseRadius = até onde
-- enxerga quem carrega; Near = a que distância "está perto" (zera a desistência); GiveUpAfter = desiste depois de tanto tempo sem chegar perto (s); DownTime = nocauteado, fica fora (s);
-- Reinforce = quantos policiais livres de uma zona vizinha vêm quando o alarme toca; WakeCheck = de quanto em quanto tempo
-- confere se há jogador na zona ou nas vizinhas (C-5, patrulha parada) (s); Astray = sem nada a fazer dentro de uma loja, sai a pé; se em tanto tempo (s) não
-- conseguiu (um canto sem saída), vai direto para o posto
Config.Police = {
	PerZone = { [2] = 1, [3] = 2, [4] = 2, [5] = 2, [6] = 2 },
	Max = 9,
	Speed = { [2] = 21, [3] = 27, [4] = 33, [5] = 39, [6] = 45 },
	Patrol = 12, -- o passo da ronda, no máximo (studs/s; até ela, metade da Speed): ele anda; correr é só atrás de alguém
	-- a briga, por zona: poucas pancadas dos dois lados. Health = a vida do policial (na Praia caem com 4 chinelos, no Deserto com 3 tacos, na
	-- Neon com 3 pés de cabra e no Centro Financeiro com 3 tacos de alumínio; subiu junto com as armas em 29/12); Damage = quanto cada cassetada tira do fôlego (100 sem melhoria:
	-- 5 na Praia, 4 no Deserto e na Neon, 3 no Bairro Nobre e no Centro Financeiro). A fuga com estes números está no tests/policefuga_spec
	Health = { [2] = 60, [3] = 68, [4] = 76, [5] = 100, [6] = 110 },
	Damage = { [2] = 20, [3] = 25, [4] = 25, [5] = 34, [6] = 40 },
	Cooldown = 1.2,
	Reach = 8.5,
	ChaseRadius = 90,
	Near = 15,
	GiveUpAfter = 15,
	DownTime = 20,
	Reinforce = 1,
	WakeCheck = 2,
	Astray = 45, -- (do fundo do mapa até a rua, a pé, são uns 30)
	-- A perseguição com emoção (Shared/PoliceMoves faz as contas; o Game/Police e o Game/PoliceCar decidem; o PoliceFX desenha). Nada
	-- daqui muda a velocidade, o dano nem quantos policiais há.
	-- Dive, o bote: Warn = o aviso (apito, "!" e o corpo abaixando; ele segue correndo); Speed = o voo (studs/s), em linha reta para onde a
	--   pessoa estaria se seguisse em frente; só sai se o voo daqui a Warn s for de Fly[1] a Fly[2] s (dá tempo de reagir no celular);
	--   Extra = passa um pouco do ponto; Front e Back = o corpo esticado na frente e atrás da raiz, Reach = o quanto alcança dos lados e
	--   Jump = com os pés mais altos que isto passa por cima (studs); Almost = passou a menos disto sem pegar: QUASE!; Down = cara no chão
	--   quando erra e Up = quando pega (s); Start = só depois de tanto tempo de perseguição; Rest = o descanso de cada policial (de, até) e
	--   Breath = o respiro de cada jogador entre um bote e outro (s); Clear = com um no ar, o cassetete dos outros espera até tantos s depois
	--   de ele cair (um golpe por vez); Trip e Boost = a velocidade de quem tropeçou e de quem escapou por pouco
	Dive = { Warn = 0.45, Speed = 75, Fly = { 0.36, 0.66 }, Extra = 0.06, Front = 2.8, Back = 2, Reach = 2.5, Jump = 2, Almost = 13,
		Down = 2, Up = 0.7, Start = 0.4, Rest = { 5, 8 }, Breath = 4.5, Clear = 0.4, Trip = { Mult = 0.3, Time = 0.9 }, Boost = { Mult = 1.25, Time = 1 } },
	-- Cut, o cerco: com dois atrás da mesma pessoa, o mais perto persegue e o outro vai para onde ela vai passar (até Lead s na frente, mais
	--   Ahead studs); com ela a Brace studs, para de braços abertos no caminho, feito goleiro (dá para passar do lado). Se já ficou para
	--   trás, corre ao lado dela (Side studs), fechando a rua. Direct = a esta distância parte direto, se ela não passou dele mais que Beside
	--   studs; Slow = pessoa mais devagar que isto não tem para onde cortar; Keep = não troca de papel antes disso (s); Street = até que |z|
	--   ele vai; Wait = no alarme, o segundo espera na rua, tantos studs antes da porta, do lado da praça
	Cut = { Lead = 2.6, Ahead = 7.5, Brace = 33, Side = 15, Direct = 16.5, Beside = 6, Slow = 7.5, Keep = 2.5, Street = 33.5, Wait = 69 },
	-- Car, a viatura do posto (a que já fica parada na rua): vem de sirene depois de After s de perseguição, ou de Rich s com malote de valor
	--   (raridade em Rarity ou um golpe grande), e atravessa parte da pista na frente da pessoa. Speed = na reta (studs/s); Out e In = sair da
	--   vaga e a derrapada de atravessar (s); Stay = parada na rua (s); Rest = o descanso dela (s); Ahead = a que distância da pessoa
	--   (mais perto, mais longe) e Gap = quanto ela ainda tem de faltar quando a viatura para (studs); Lane = a faixa em que anda e Mid = o
	--   mais longe do meio que ela para (|z|); Edge = longe do começo e do fim da zona; Clear = a folga em volta dela
	Car = { After = 7, Rich = 3, Rarity = { Epico = true, Lendario = true }, Speed = 150, Out = 0.6, In = 0.8, Stay = 10, Rest = 90,
		Ahead = { 70, 192 }, Gap = 54, Lane = 6, Mid = 10.2, Edge = 4, Clear = 1.2 },
	-- quem desiste para com as mãos no joelho, bufando (s); Mark = até onde se vê o "!" do bote (studs) e a altura dele em cima da cabeça. Moods =
	-- o desenhinho (Config.Mood) de cada momento, e MoodGap = o respiro de cada policial entre um e outro (s): ninguém da rua fala com texto
	Pant = 3.2,
	Mark = { Far = 105, Up = 2.6 },
	Moods = { Start = "Susto", Chase = "Bravo", Cut = "Bravo", Miss = "Suor", Caught = "Algema", Quit = "Suor" },
	MoodGap = 5,
	-- o jeito de cada um (o corpo, no GuardLook.Kinds): quem fica em cada zona, na ordem do número dele
	Crew = { [2] = { "Novato" }, [3] = { "Coxinha", "Magrela" }, [4] = { "Lurdinha", "Bigode" }, [5] = { "Bigode", "Coxinha" }, [6] = { "Lurdinha", "Magrela" } },
	-- a tela de quem é perseguido (StarterPlayerScripts/ChaseScreen; contas no Shared/ChaseLook): Far e Close = longe disso não há tensão e
	--   mais perto que isso ela é toda (studs); Ease = segundos para subir ou descer inteira; a beirada, azul de um lado e vermelha do outro:
	--   Width = a grossura (fração do lado menor), Bright e Dim = a transparência no pico e no vale (LowBright com "gráficos leves"), Still =
	--   parada, no "menos movimento"; Beat = o coração (s entre batidas, longe e perto) e LowBeat com "gráficos leves"; Fov = quanto a
	--   câmera abre (graus); Step = quanto o passo acelera; Heart = o volume do coração. Arrow, o aviso de que lado ele vem: Size (px de
	--   referência), Rx e Ry = a distância do meio da tela (fração), Hints = quantas vezes escreve DESVIE!;
	--   ele não tapa o cartão da rota (Card, px) nem o que mora na tela (HudLayout): se bater, sai pelo lado mais curto; Tip = quanto a
	--   setinha de fora passa do prato (vezes a metade dele)
	Screen = { Far = 78, Close = 16, Ease = 0.5, Width = 0.3, Bright = 0.12, Dim = 0.88, LowBright = 0.5, Still = 0.62, Beat = { 1.05, 0.42 }, LowBeat = 1.4, Fov = 6, Step = 0.16,
		Heart = 0.35, DisplayOrder = -1, Arrow = { Size = 84, Rx = 0.3, Ry = 0.3, Tip = 1.5, Hints = 3, Card = 86 } },
	-- o que se vê e se ouve do bote (StarterPlayerScripts/PoliceFX): Bubble = o tamanho do "!" na escala da tela; Bang = o lado dele (px); Whistle =
	--   o volume do apito; Slow, SlowTime, SlowFov = a câmera lenta do "QUASE!" (quanto da velocidade das animações fica, por quantos s, e
	--   quanto a câmera fecha); os tamanhos das palavras (px), a altura delas (fração da tela) e quanto tempo ficam; as poeiras são do FX.Puff
	FX = { Bubble = 1.1, Bang = 74, Whistle = 0.55, Slow = 0.12, SlowTime = 0.36, SlowFov = 7, AlmostSize = 62, TripSize = 46, WordY = 0.27, WordHold = 0.6, Shake = 0.35, DisplayOrder = 21,
		BreathEvery = 0.9, CarTilt = 5, -- CarTilt: quanto a viatura afunda o focinho na freada e levanta na arrancada (graus)
		Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 16, Life = 0.7, Speed = 10, Spread = 80, Size = { 0.8, 2.6 }, Alpha = 0.35, Color = { 232, 222, 204 }, Glow = 0, Rise = 1, Drag = 4 },
		Dash = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.55, Speed = 16, Spread = 18, Size = { 0.7, 2 }, Alpha = 0.3, Color = { 255, 255, 255 }, Glow = 0.2, Rise = 1, Drag = 3 },
		Breath = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 4, Life = 0.6, Speed = 4, Spread = 16, Size = { 0.3, 1.1 }, Alpha = 0.35, Color = { 255, 255, 255 }, Glow = 0.2, Rise = 1, Drag = 3 },
		Sweat = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 5, Life = 0.55, Speed = 9, Spread = 60, Size = { 0.35, 0.1 }, Alpha = 0, Color = { 120, 205, 255 }, Glow = 0.4, Rise = -30, Drag = 1 },
	},
	-- Posto policial e viatura parada (Task 3; WorldLife, atributo Siren): o giroflex pisca a cada Flash s, vermelho e azul
	-- (Colors, na ordem do atributo Color 1 e 2); Light = alcance (studs) da luz da cor acesa, só com "gráficos bons"; Scale = quantas vezes o
	-- modelo do Blender (o teto na altura da cabeça do boneco): a mesma do builder/police.py e das viaturas do Config.Opening
	Post = { Flash = 0.5, Colors = { { 255, 40, 40 }, { 40, 90, 255 } }, Light = 9, Scale = 1.45 },
}

-- A chuva de notas (Shared/NoteRules, Game/NoteRain, StarterPlayerScripts/NoteRain): notas no chão que só o dono vê e pega. Quem chama diz onde
-- caem e quanto vale cada uma; o servidor paga pela posição, uma vez cada, como nas notas do começo (de onde vem a cara delas: Config.Start.Look)
Config.NoteRain = {
	Seconds = 20, -- quanto tempo ficam no chão, se quem chama não disser
	Most = 20, Drops = 6, -- notas por chuva; e chuvas abertas ao mesmo tempo para a mesma pessoa
	Reach = 5.5, Slack = 3.5, High = 14, -- a tela pega a até tanto do corpo; o servidor aceita mais Slack (a rede atrasa); acima de High do chão, não
	Check = 0.15, Jump = 40, Wait = 1.5, -- de quanto em quanto tempo o servidor confere; mais longe que Jump é pulo de lugar; sem a confirmação, a nota volta
	Wave = 0.045, Flight = 0.8, Arc = 9, Fall = 1.7, Height = 34, Sway = 2.2, -- saem uma a cada Wave: do lugar que estourou, num arco; ou caem do céu balançando
	Bounce = { Time = 0.45, High = 1.3 }, -- o pulinho ao bater no chão
	Hurry = 4, -- nos últimos segundos elas piscam de tamanho: está acabando
	Gap = 3.2, -- distância de uma nota à outra
	Scale = 0.8, Lift = 2.2, Disc = { Size = 2.5, Alpha = 0.84 }, -- são muitas juntas: menores que as da trilha do começo, com a luz do chão mais fraca
	Gold = { Bill = { 255, 196, 40 }, Glow = { 255, 170, 30 }, Scale = 1.25 }, -- as douradas (prêmio a mais)
	Sum = { Hold = 1.3, Fade = 0.3, W = 190, H = 48, Up = 5.2 }, -- o "+$" que soma em cima da cabeça (e da coroa de quem mais bateu no carro-forte)
}

-- O carro-forte (Shared/ArmoredRules, Game/Armored, StarterPlayerScripts/ArmoredTruck): a cada Every segundos ele sai do portão das NOVAS ZONAS,
-- desce a avenida, para na praça "pro pastel" e o servidor inteiro bate junto. Quem bateu ganha uma viagem de roubo da zona dele, em notas no
-- chão que só ele vê (Game/NoteRain). Medidas em studs, tempos em segundos
Config.Armored = {
	Every = 600, Offset = 150, -- pelo relógio do servidor, longe da hora em que as lojas enchem (de 300 em 300)
	Warn = 30, Counter = 60, -- o aviso curto, tanto antes de ele sair; o contador do canto, só no último minuto até ele parar
	Size = { Long = 13.5, Wide = 6.6, High = 7.8 }, -- a caixa dele: é onde se bate
	-- o caminho: sai pelo meio do portão, vem pela mão dele (Z = -Lane), encosta na baia da praça e volta pela outra mão, dando a volta com raio Turn
	Path = { Gate = 1494, Clear = 1470, Merge = 1430, Lane = 5, Mouth = 75, Bay = 50, BayZ = 8, Park = 35.5, Turn = 6.5 },
	Speed = { Gate = 7, GateLong = 40, Road = 28, Turn = 10, Home = 38, Up = 10, Down = 14, Crawl = 2.5, Push = 8 },
	-- gente na frente (Half para cada lado): ele freia a tempo, anda quase parado a Long dela e buzina; depois de Patience, segue devagar e a tela de cada um
	-- põe o próprio boneco de lado (Slide studs/s). Nunca derruba nem machuca
	Ahead = { Long = 8, Half = 4.4, Patience = 3, Slide = 26 },
	Stay = 70, Cash = 9, -- a pausa do pastel; e, estourado, quanto ainda fica antes de ir embora mancando
	-- o teto: aconteça o que acontecer, Out segundos depois de sair ele já sumiu (430 do relógio: a corrida, no 450, precisa da rua). Quando o tempo
	-- que sobra é só o da viagem e da pausa, com a folga Spare, ele não freia mais para quem fica na frente
	Out = 280, Spare = 5,
	-- a vida: batendo sem parar, um sozinho leva Base segundos e cada pessoa a mais soma PerPlayer (com 7, 27; na prática, 30 a 45). Conta quem
	-- bateu nos últimos Active. Na rua ela não passa de RoadFloor: quem quebra é sempre a turma da praça
	Fight = { Base = 19, PerPlayer = 1.35, Active = 10, RoadFloor = 0.5 },
	Stages = { 0.75, 0.5, 0.2 }, -- amassa quando a vida cai abaixo de cada um
	-- o prêmio: Trips viagens de roubo (o caixa da loja grande da zona da pessoa, a da arma dela), nunca menos que Least; em Notes notas. Quem mais
	-- bateu leva Top a mais, em TopNotes douradas, e a coroa por Crown segundos
	Prize = { Trips = 1, Least = 120, Notes = 14, Top = 0.2, TopNotes = 3, Crown = 20 },
	Rain = { X = 45.5, Z = -3.5, Inner = 2, Outer = 17, MinX = 26, MaxX = 66, MaxZ = 11.5, Off = 2.6 }, -- onde as notas caem: em volta das portas, fora da caixa dele
	Event = "carro_forte", -- no Analytics: quantos bateram e se quebrou
}
-- Ele na tela (StarterPlayerScripts/ArmoredTruck). As medidas do modelo são as do art/blender/CarroForte.py (frente para -Z, chão em 0): o teste
-- compara com o models.json. Tempos em segundos, distâncias em studs
Config.Armored.Look = {
	Model = "CarroForte", Ground = 0.1,
	Wheel = 1.35, Axles = { RodaF = -4.45, RodaT = 3.7 }, -- o raio da roda e onde fica cada eixo
	Hinge = { 2.36, 3.95, 6.3 }, -- a dobradiça das portas de trás (a da esquerda, com X negativo)
	Head = { -1.05, 4.5, -3.2 }, Saint = { 1.25, 3.95, -4.15 }, Horn = { -1.75, 7.3, -3.6 }, Hang = { 0, 5.72, -0.4 }, Pole = { -2.5, 4.2, -4.1 },
	-- os letreiros pintados: de que peça fazem parte, o lugar, o tamanho e o lado
	Board = { X = 3.42, Y = 4.89, Z = 2.25, W = 5.1, H = 1.4 },
	Bumper = { Y = 1.25, Z = 6.85, W = 5.4, H = 0.96 }, Sticker = { X = -1.32, Y = 4.95, Z = 6.62, W = 1.75, H = 1.15, Tilt = 5 },
	Plate = { Y = 1.2, Z = -7.46, W = 1.7, H = 0.62, Text = "GR4N4" },
	Paint = { Red = { 214, 40, 52 }, Navy = { 40, 46, 78 }, Yellow = { 255, 214, 74 }, Cream = { 255, 246, 220 }, White = { 255, 255, 255 } },
	Snack = { Model = "ItemPastelGigante", Scale = 0.74, Y = 1.98, Z = -8.1, Eat = 2.5, Bites = 6, Crumb = { 232, 160, 60 } }, -- o pastel entra na boca aos poucos
	-- o tranco de cada pancada (uma mola): Stiff e Damp; Tap = quanto a lata tomba; Hop = o pulo de quando estoura
	Kick = { Stiff = 170, Damp = 11, Tap = 1.5, Lift = 2.2, Max = 5, Hop = 17 },
	Bob = 0.05, Tremble = 0.014, Chew = 0.13, Duck = 0.3,
	Bar = { W = 250, H = 34, Caption = 26, Pad = 10, Up = 9.1, Max = 210 },
	Face = { -1.05, 8.1, -5 }, HornGap = 3, -- onde aparece a cara do cachorro (o desenhinho do Config.Mood), em cima da cabine
	Far = 230, FarStep = 0.12, Near = 120, -- além de Far, um passo a cada FarStep e sem os detalhes; os enfeites soltos, só até Near
	Leak = { Gap = 0.14, Bill = { 1, 0.06, 0.55 }, Color = { 74, 200, 96 }, Life = 1.3, Bills = 16 }, -- a nota que escapa a cada pancada, e as Bills da explosão
	Smoke = { Gap = 0.35, Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 4, Life = 1.1, Speed = 5, Spread = 24, Size = { 0.7, 2.6 }, Alpha = 0.35, Color = { 90, 94, 110 }, Glow = 0, Rise = 7, Drag = 2 },
	Crumbs = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 8, Life = 0.6, Speed = 8, Spread = 60, Size = { 0.35, 0.1 }, Alpha = 0, Color = { 240, 178, 84 }, Glow = 0.1, Rise = -30, Drag = 1 },
	-- o portão: o tapume enrola para cima como porta de garagem (só na tela), os cones saem da frente
	Gate = { X = 1483, W = 11.6, H = 9.6, Post = 0.55, Time = 1.1, Shut = 1470, Back = 1415, Cones = 6, ConeStep = 4.2, Hop = 2.4, Far = 340, Dark = { 16, 16, 26 }, Frame = { 255, 200, 61 }, Band = { 40, 40, 48 } },
	Crown = { Size = 1.9, Up = 1.35, TagW = 200, TagH = 50, TagUp = 2.2 },
}

-- Visual dos seguranças (Task 23): personagem R15 do Roblox (Players:CreateHumanoidModelFromDescription) com as
-- cores do corpo do HumanoidDescription e peças de uniforme soldadas (sem colisão, sem massa). Cores em { R, G, B }.
-- Um modelo ReplicatedStorage > Models3D > <Kind> (com HumanoidRootPart) ainda troca o corpo inteiro.
-- Farda nova (parte C, Task 8; spec C.1): Posto = Policial, Eletronicos = tropa de choque, Joalheria = agente do FBI, e o
-- Policial da patrulha (Task 4) com a farda do Posto. Cada tipo veste as peças do Blender da lista Gear (Config.Models, que o
-- Models carrega em Models3D); a peça que não chegou fica feita por código, como era.
-- Fuga (plano 2026-12-22-avenida-fuga; as contas no Shared/EscapeRules, o servidor no Game/Escape). Smoke: Cloud = a nuvem (s), After =
-- quanto ainda fica sumido depois dela, Radius = quem está perto também esquece. Banana: Slip = tempo caído, Life = some sozinha,
-- OnGround = cascas de um jogador no chão ao mesmo tempo, Trigger = a que distância o policial pisa (studs). Skate: Bonus = o que soma
-- na velocidade base, FallTime = sem o bônus depois de levar um golpe. Hide: Max = o máximo escondido, Grace = a folga ao sair,
-- Cooldown = espera para o MESMO esconderijo, Seen = policial a até aqui vê a pessoa entrar, Step = o passo até o esconderijo (o
-- antitrapaça do malote não pode cair), PerZone = quantos o mapa marca. Sewer: Travel = a viagem, Cooldown = espera por jogador. Cold =
-- o rastro frio: por Time s a polícia só escolhe quem está a até Radius studs.
Config.Escape = {
	Smoke = { Price = 2500, Max = 3, Cloud = 6, Radius = 25, After = 4 },
	Banana = { Price = 800, Max = 3, Slip = 2, Life = 20, OnGround = 2, Trigger = 1.5 },
	Skate = { Price = 60000, Bonus = 9, FallTime = 3 },
	Hide = { Max = 20, Grace = 1.5, Cooldown = 30, Seen = 12, Step = 4, PerZone = { 4, 6 }, Zones = { 2, 3, 4, 5, 6 } },
	Sewer = { Travel = 2, Cooldown = 30, MinPerZone = 2 },
	Cold = { Time = 10, Radius = 22.5 },
	EscapedAfter = 15,
	UseRate = 4, -- pedidos ao remoto Escape por segundo por jogador
	Keys = { Smoke = "F", Banana = "G", Skate = "B" },
	Pad = { Smoke = "DPadRight", Banana = "DPadLeft", Skate = "ButtonL3" }, -- no controle (baixo é o celular; cima, os gestos do Roblox; o MENU é o UI.Menu.Keys)
	Order = { "Smoke", "Banana", "Skate" }, -- a ordem na barrinha e na aba do ferro-velho
}

Config.GuardLook = {
	Crafted = true, -- os bonecos feitos no Blender (Config.PoliceLook, StaffLook, EliteLook e KeeperLook); false = o R15 do Roblox com uniforme
	ModelWait = 20, -- (s) quanto esperar, no começo do servidor, por um modelo deles que tem ID e ainda não chegou
	-- a prova deles (Shared/Crew): o primeiro que anda Go studs em pé (Up = quanto) resolve; se Fail deles querem andar por For s e não saem do lugar, este
	-- servidor volta sozinho ao corpo de antes
	Trial = { For = 6, Go = 3, Up = 0.7, Fail = 2 },
	-- Life, eles na tela (StarterPlayerScripts/GuardLife), em segundos: Smooth alisa a velocidade medida; Legs = de tantos a tantos studs/s o susto, o golpe e a
	-- pancada soltam as pernas de quem corre; Yell = a boca aberta no susto; Again = o susto não se repete antes disto; Wince = o olho fechado da pancada;
	-- Late = passou isto e a queda não tocou (quem chegou depois): já sentado; Slip = o tombo sem tempo dito, e Up = quanto antes do fim dele levanta;
	-- Jump = mais que tantos studs num quadro não é andar; First = os clipes de cada um, na ordem em que as contas são feitas (ClipCook)
	Life = {
		Smooth = 0.12, Legs = { 2, 7 }, Yell = 0.7, Again = 4, Wince = 0.35, Late = 0.35, Slip = 2.5, Up = 0.7, Jump = 12,
		First = { "Idle", "Walk", "Run", "Alert", "SwingA", "Hit", "Fall", "Up", "SwingB", "Tired", "Gloat", "Ready", "Fly", "Down", "Brace", "Pant", "Panic", "Shout", "Arrive", "Dust" },
	},
	BuildTimeout = 5, -- (s) se o Roblox não montar o R15 nesse tempo (ou der erro), usa o corpo de blocos antigo
	SlowRetryAfter = 60, -- (s) depois de uma demora, os próximos saem de blocos por este tempo; depois tenta o R15 de novo
	-- tons de pele: cada segurança pega um pela ordem em que nasce (sempre a mesma, sem sorteio)
	Skins = { { 255, 214, 180 }, { 198, 140, 100 }, { 234, 184, 146 }, { 140, 92, 60 }, { 110, 72, 48 } },
	Shoes = { 38, 38, 44 },
	Gold = { 255, 200, 61 }, -- distintivos e fivelas
	Dark = { 34, 36, 44 }, -- rádio, botões, ponto eletrônico
	-- o tamanho de cada membro no R15 padrão, em que as peças do Blender foram desenhadas (o "attach" do models.json): a peça
	-- escala pelo membro de verdade / este (cada eixo), então o segurança mais gordo ou mais alto veste do tamanho dele
	R15 = { Head = { 1.2, 1.2, 1.2 }, UpperTorso = { 2, 1.6, 1 }, RightHand = { 1, 0.3, 1 } },
	-- as peças do Blender (parte C, Task 7: avenida/art/blender/Fardas.py): soldadas no membro Part, com a Pivot do modelo no
	-- ponto Offset do membro (studs no R15 padrão, frente = -Z, direita = +X; o attach do models.json) e girada Rot graus
	-- (X, Y, Z) em volta dela
	Gear = {
		Quepe = { Part = "Head", Offset = { 0, 0.6, 0 }, Rot = { 0, 0, 0 } }, -- no topo da cabeça
		Capacete = { Part = "Head", Offset = { 0, 0.6, 0 }, Rot = { 0, 0, 0 } },
		ChapeuChef = { Part = "Head", Offset = { 0, 0.6, 0 }, Rot = { 0, 0, 0 } },
		Oculos = { Part = "Head", Offset = { 0, 0.12, -0.6 }, Rot = { 0, 0, 0 } }, -- no rosto, na altura dos olhos
		Ponto = { Part = "Head", Offset = { 0.6, 0, 0 }, Rot = { 0, 0, 0 } }, -- na orelha direita
		ColetePolicia = { Part = "UpperTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } }, -- veste o tronco
		ColeteFBI = { Part = "UpperTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
		Distintivo = { Part = "UpperTorso", Offset = { -0.5, 0.36, -0.5 }, Rot = { 0, 0, 0 } }, -- peito esquerdo
		Radio = { Part = "UpperTorso", Offset = { 0.5, 0.26, -0.5 }, Rot = { 0, 0, 0 } }, -- peito direito
		Avental = { Part = "UpperTorso", Offset = { 0, 0, -0.5 }, Rot = { 0, 0, 0 } }, -- na frente
		Apito = { Part = "UpperTorso", Offset = { 0, 0.8, 0 }, Rot = { 0, 0, 0 } }, -- no pescoço
		Boia = { Part = "UpperTorso", Offset = { 0, 0, 0.5 }, Rot = { 0, 0, 0 } }, -- nas costas
		-- a pega na mão direita; o Blender desenhou a ponta para a frente: -60 graus em X a abaixa, ao lado da perna
		Cassetete = { Part = "RightHand", Offset = { 0, 0, 0 }, Rot = { -60, 0, 0 } },
	},
	-- as letras do colete (POLÍCIA, FBI: Kinds.*.Letters, texto do jogo, não do modelo): uma placa invisível colada na frente
	-- lisa do colete, com um SurfaceGui e um TextLabel com o atributo TextKey (o WorldSigns da tela troca pelo idioma).
	-- Y e Front: o centro da placa no tronco do R15 padrão (Front = a frente do colete do Blender, Fardas.VEST_FRONT), escalados
	-- pelo tronco de verdade; Distance = até onde a tela desenha as letras (studs)
	VestLetters = { Y = 0.06, Front = -0.59, Distance = 100, PixelsPerStud = 60 },
	Kinds = {
		-- Pasteleiro: dólmã branco de cozinheiro, chapéu alto, lenço vermelho e avental cor de pastel (só grita)
		Pasteleiro = {
			Outfit = "Chef", Shirt = { 250, 250, 250 }, Pants = { 64, 64, 74 },
			Hat = { 255, 255, 255 }, Apron = { 255, 214, 120 }, Scarf = { 220, 50, 50 },
			Scale = { 1, 1.08, 1.12 }, -- altura, largura, profundidade (mais gordinho)
			Gear = { "ChapeuChef", "Avental" },
		},
		-- Salva-vidas: camiseta vermelha de manga curta, bermuda amarela, descalço, apito e boia nas costas
		SalvaVidas = {
			Outfit = "Lifeguard", Shirt = { 225, 50, 50 }, Pants = { 255, 205, 40 }, ShortSleeves = true, Shorts = true,
			Barefoot = true, Hat = { 225, 50, 50 }, Whistle = { 255, 205, 40 }, Tube = { 255, 120, 40 },
			Gear = { "Apito", "Boia" },
		},
		-- Policial do Posto: farda azul-escura de manga comprida, quepe com distintivo, distintivo no peito, rádio, cinto e
		-- cassetete (sem as peças do Blender: o boné, o distintivo e o rádio feitos por código, em azul-escuro)
		Posto = {
			Outfit = "Police", Shirt = { 44, 64, 124 }, Pants = { 30, 38, 70 }, Hat = { 30, 44, 92 },
			Gear = { "Quepe", "Distintivo", "Radio", "Cassetete" },
		},
		-- Tropa de choque dos Eletrônicos: colete preto escrito POLÍCIA, capacete com viseira, luva preta (sem as peças do
		-- Blender: o colete preto feito por código, com a faixa roxa acesa da Cidade Neon, e o boné preto)
		Eletronicos = {
			Outfit = "Riot", Shirt = { 56, 56, 68 }, Pants = { 30, 30, 38 }, Gloves = { 26, 26, 32 },
			Vest = { 22, 22, 28 }, Band = { 163, 91, 255 }, BandNeon = true, Hat = { 22, 22, 28 },
			Gear = { "Capacete", "ColetePolicia" },
			Letters = { Key = "GUARD_VEST_POLICIA", Color = { 255, 255, 255 }, Size = { 1.5, 0.34 } }, -- largura, altura (studs)
		},
		-- Agente do FBI da Joalheria: terno preto, camisa branca, gravata escura, colete azul com FBI em amarelo, óculos escuros
		-- e ponto no ouvido (sem as peças do Blender: o terno de código, com óculos e ponto feitos por código)
		Joalheria = {
			Outfit = "FBI", Shirt = { 26, 26, 32 }, Pants = { 22, 22, 28 },
			Collar = { 245, 245, 245 }, Tie = { 20, 20, 26 }, Hat = { 26, 26, 32 },
			Scale = { 1.05, 1.12, 1.06 }, -- grandão
			Gear = { "ColeteFBI", "Oculos", "Ponto" },
			Letters = { Key = "GUARD_VEST_FBI", Color = { 255, 214, 40 }, Size = { 1.2, 0.5 } },
		},
		-- Policial da patrulha (parte C, Task 4: Police monta com GuardBody.Build(nome, "Policial", n)): a farda do Posto
		Policial = {
			Outfit = "Police", Shirt = { 44, 64, 124 }, Pants = { 30, 38, 70 }, Hat = { 30, 44, 92 },
			Gear = { "Quepe", "Distintivo", "Radio", "Cassetete" },
		},
		-- a turma da patrulha (Config.Police.Crew): a mesma farda, cada um com o seu corpo e o seu detalhe (Extra, feito por código no GuardBody:
		-- Placa de aprendiz nas costas, Barriga com a coxinha na mão, Vovo com coque, óculos e chinelo no lugar do cassetete, Bigode)
		Novato = {
			Outfit = "Police", Shirt = { 62, 92, 168 }, Pants = { 30, 38, 70 }, Hat = { 30, 44, 92 }, Scale = { 0.93, 0.9, 0.92 },
			Gear = { "Quepe", "Distintivo", "Radio", "Cassetete" }, Extra = "Placa",
		},
		Coxinha = {
			Outfit = "Police", Shirt = { 44, 64, 124 }, Pants = { 30, 38, 70 }, Hat = { 30, 44, 92 }, Scale = { 0.98, 1.2, 1.22 },
			Gear = { "Quepe", "Radio", "Cassetete" }, Extra = "Barriga",
		},
		Magrela = {
			Outfit = "Police", Shirt = { 44, 64, 124 }, Pants = { 30, 38, 70 }, Hat = { 30, 44, 92 }, Scale = { 1.1, 0.8, 0.84 }, ShortSleeves = true,
			Gear = { "Quepe", "Distintivo", "Apito", "Cassetete" },
		},
		Lurdinha = {
			Outfit = "Police", Shirt = { 44, 64, 124 }, Pants = { 30, 38, 70 }, Hat = { 30, 44, 92 }, Scale = { 0.87, 1.02, 1.04 },
			Gear = { "Quepe", "Distintivo", "Radio" }, Extra = "Vovo",
		},
		Bigode = {
			Outfit = "Police", Shirt = { 34, 48, 98 }, Pants = { 24, 30, 58 }, Hat = { 24, 34, 74 }, Scale = { 1.03, 1.05, 1.06 },
			Gear = { "Quepe", "Distintivo", "Radio", "Cassetete" }, Extra = "Bigode",
		},
	},
}
-- OS CINCO SEGURANÇAS DA CASA (os níveis 1 a 5; quem os põe no salão e os faz trabalhar é o servidor): o corpo e a roupa de cada um, para o
-- GuardBody.Build(nome, "CasaZe", n). As peças são do avenida/art/blender/GuardasCasa.py; enquanto o ID de uma é 0 no Config.Models, o GuardBody põe no
-- lugar dela a versão simples, de bolas e cilindros, e o boneco continua sendo ele.
-- Os membros que faltavam no R15 (o tamanho em que as peças foram desenhadas):
Config.GuardLook.R15.LowerTorso = { 2, 0.4, 1 }
Config.GuardLook.R15.RightUpperArm, Config.GuardLook.R15.LeftUpperArm = { 1, 1.24, 1 }, { 1, 1.24, 1 }
Config.GuardLook.R15.RightLowerArm, Config.GuardLook.R15.LeftLowerArm = { 1, 1.12, 1 }, { 1, 1.12, 1 }
Config.GuardLook.R15.LeftHand = { 1, 0.3, 1 }
Config.GuardLook.R15.RightFoot, Config.GuardLook.R15.LeftFoot = { 1, 0.3, 1 }, { 1, 0.3, 1 }
-- As peças. Both = a mesma peça serve no braço ou no pé esquerdo: "Turn" entra lá com meia volta (o lado de fora continua para fora), "Same" entra igual.
-- Face = traz a cara desenhada: a cara lisa do Roblox some por baixo dela
for name, row in {
	-- Seu Zé, o porteiro dorminhoco
	QuepeZe = { Part = "Head", Offset = { 0, 0.6, 0 }, Rot = { 0, 0, 0 } },
	BigodeZe = { Part = "Head", Offset = { 0, 0, -0.6 }, Rot = { 0, 0, 0 }, Face = true },
	BarrigaZe = { Part = "UpperTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } }, -- a barriga, com a camisa, a gravata e o radinho de pilha
	ChavesZe = { Part = "LowerTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	LanternaZe = { Part = "RightHand", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	-- Dona Neide, a vovó do chinelo
	CabeloNeide = { Part = "Head", Offset = { 0, 0.6, 0 }, Rot = { 0, 0, 0 }, Face = true },
	VestidoNeide = { Part = "UpperTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	MangaNeide = { Part = "RightUpperArm", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Both = "Turn" },
	SaiaNeide = { Part = "LowerTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	PantufaNeide = { Part = "RightFoot", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Both = "Same" },
	ChineloNeide = { Part = "RightHand", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	-- Tonhão, o da porta da balada (os óculos e o ponto são os do agente da Joalheria)
	TernoTonhao = { Part = "UpperTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	MangaTonhao = { Part = "RightUpperArm", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Both = "Turn" },
	BarbaTonhao = { Part = "Head", Offset = { 0, 0, -0.6 }, Rot = { 0, 0, 0 }, Face = true },
	-- El Trovão, o lutador mascarado
	MascaraTrovao = { Part = "Head", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Face = true },
	CapaTrovao = { Part = "UpperTorso", Offset = { 0, 0.8, 0 }, Rot = { 0, 0, 0 } },
	CinturaoTrovao = { Part = "LowerTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	MunhequeiraTrovao = { Part = "RightLowerArm", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Both = "Turn" },
	-- Cavaleiro Dourado
	ElmoOuro = { Part = "Head", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Face = true },
	PeitoralOuro = { Part = "UpperTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	OmbreiraOuro = { Part = "RightUpperArm", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 }, Both = "Turn" },
	SaioteOuro = { Part = "LowerTorso", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	MartelaoOuro = { Part = "RightHand", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
	EscudoOuro = { Part = "LeftLowerArm", Offset = { 0, 0, 0 }, Rot = { 0, 0, 0 } },
} do
	Config.GuardLook.Gear[name] = row
end
-- Os corpos. Cada um é sempre a mesma pessoa: Skin = o tom de pele dele (o mesmo da peça que faz a cara), em vez do sorteado pelo número. Scale = altura, largura e
-- profundidade; Head = o tamanho da cabeça; Shoes = a cor do pé; Hips = a do quadril; Boots = a da canela; BareArms = braço inteiro de fora
Config.GuardLook.Kinds.CasaZe = { -- baixinho e barrigudo
	Outfit = "House", Skin = { 217, 160, 116 }, Shirt = { 140, 196, 242 }, Pants = { 51, 68, 127 }, Shoes = { 58, 42, 34 }, ShortSleeves = true,
	Scale = { 0.86, 1.08, 1.12 }, Head = 1.06,
	Gear = { "QuepeZe", "BigodeZe", "BarrigaZe", "ChavesZe", "LanternaZe" },
}
Config.GuardLook.Kinds.CasaNeide = { -- pequenina; o short por baixo da saia é o Pants
	Outfit = "House", Skin = { 255, 214, 180 }, Shirt = { 240, 82, 126 }, Pants = { 201, 53, 98 }, Hips = { 240, 82, 126 }, Shoes = { 182, 156, 255 }, BareArms = true, Shorts = true,
	Scale = { 0.76, 0.84, 0.92 }, Head = 1.04,
	Gear = { "CabeloNeide", "VestidoNeide", "MangaNeide", "SaiaNeide", "PantufaNeide", "ChineloNeide" },
}
Config.GuardLook.Kinds.CasaTonhao = { -- um armário
	Outfit = "House", Skin = { 201, 138, 94 }, Shirt = { 46, 45, 66 }, Pants = { 46, 45, 66 }, Shoes = { 23, 22, 31 },
	Scale = { 1.28, 1.34, 1.26 }, Head = 0.94,
	Gear = { "TernoTonhao", "MangaTonhao", "BarbaTonhao", "Oculos", "Ponto" },
}
Config.GuardLook.Kinds.CasaTrovao = { -- largo
	Outfit = "House", Skin = { 169, 104, 63 }, Shirt = { 169, 104, 63 }, Pants = { 37, 99, 255 }, Shoes = { 255, 217, 31 }, Boots = { 255, 217, 31 }, BareArms = true,
	Scale = { 1.04, 1.26, 1.18 }, Head = 1.02,
	Gear = { "MascaraTrovao", "CapaTrovao", "CinturaoTrovao", "MunhequeiraTrovao" },
}
Config.GuardLook.Kinds.CasaCavaleiro = { -- alto
	Outfit = "House", Skin = { 234, 184, 146 }, Shirt = { 78, 31, 163 }, Pants = { 78, 31, 163 }, Shoes = { 214, 138, 28 }, Boots = { 255, 197, 61 }, Gloves = { 214, 138, 28 },
	Scale = { 1.2, 1.1, 1.12 }, Head = 1.06,
	Gear = { "ElmoOuro", "PeitoralOuro", "OmbreiraOuro", "SaioteOuro", "MartelaoOuro", "EscudoOuro" },
}
-- (fim dos seguranças da casa)

Config.Cameras = {
	SeeTime = 2, -- 2 s na mira chama reforço
	MaxExtra = 2, -- máx. 2 extras vivos por loja
	Range = 40, -- alcance da câmera (studs)
	Cone = 70, -- cone total em graus
	Tick = 0.2,
}
Config.Lasers = {
	Period = 2, -- liga/desliga a cada 2 s
	Damage = 15, -- tira 15 de fôlego
	Height = 6, -- altura acima da faixa em que ainda queima (studs)
	Margin = 0.5, -- folga lateral da pegada da faixa (raio do corpo)
	OffTransparency = 0.85,
}

---------------------------------------------------------------------
-- MALOTE (GDD 8)
---------------------------------------------------------------------
Config.Carry = {
	SpeedMult = 0.75,
	DropTime = 20, -- malote caído some/volta em 20 s
	PickHold = 0.5,
	MaxCarry = 180, -- 3 min carregando e cai sozinho
	CheckEvery = 0.15, -- anti-teleporte
	TeleportSpeedMult = 2, -- salto > (vel * 2 + 30) * dt + 8 duas vezes seguidas = cai
	TeleportBase = 30,
	TeleportExtra = 8,
	TeleportStrikes = 2,
	DeliverySlack = 1.3, -- folga de 30% de lag no tempo mínimo de entrega
	PromptDistance = 10, -- alcance do prompt de pegar o malote caído
	DistanceSlack = 4, -- folga de lag ao conferir a distância do malote no Triggered (studs)
	PickRate = 4, -- pedidos de pegar malote por segundo por jogador
	DropRayUp = 3, -- o raio para achar o chão começa tantos studs acima da raiz
	DropRayDown = 60, -- e desce até tantos studs
	DropFallback = 3, -- sem chão achado: tantos studs abaixo da raiz
	DropLift = 0.8, -- altura do centro do malote acima do chão
	DropBlock = 3, -- quem derrubou por teleporte/tempo não repega o malote nestes segundos
	BagSize = { 1.4, 1.7, 0.9 }, -- tamanho do malote (largura, altura, espessura)
	ItemBackSize = 1.7, -- lado mais comprido do item roubado nas costas (studs; igual à altura do malote)
	BagBackOffset = 1.0, -- distância do malote às costas (studs, para trás do tronco)
	LightRange = 14,
	LightBrightness = 2,
}

---------------------------------------------------------------------
-- ARMAS (GDD 9)
---------------------------------------------------------------------
-- Damage = o fôlego que tira de gente, de policial e de segurança (na estrela 1; 29/12: o dono pediu armas mais fortes, "principalmente a primeira": o soco era 5, 20
-- acertos para derrubar um novato, e agora são 8); quando ele muda, a vida do outro lado muda junto (Config.Police.Health, Config.Guards, os cachorros do HomeGuards e o
-- Heavy dos rivais). Gate = o que tira do portão da base, que não mudou: o portão e os chefões (o carro-forte e o DELEGADO ROBÔ) não ficam mais fáceis com arma forte
Config.Weapons = {
	Soco = { Index = 1, Kind = "Melee", Damage = 13, Gate = 5, Range = 5, Cooldown = 0.5, Price = 0, Knockback = 2.5, Lift = 7, Enabled = true },
	Chinelo = { Index = 2, Kind = "Ranged", Damage = 19, Gate = 8, Range = 15, Cooldown = 0.7, Price = 500, Returns = true, Enabled = true },
	TacoMadeira = { Index = 3, Kind = "Melee", Damage = 27, Gate = 15, Range = 6, Cooldown = 0.8, Price = 5000, Knockback = 10, Enabled = true },
	PeDeCabra = { Index = 4, Kind = "Melee", Damage = 34, Gate = 66, Range = 6, Cooldown = 0.8, Price = 25000, Blueprint = true, Enabled = true },
	Estilingue = { Index = 5, Kind = "Ranged", Damage = 30, Gate = 18, Range = 60, Cooldown = 0.9, Price = 80000, Enabled = true },
	TacoAluminio = { Index = 6, Kind = "Melee", Damage = 50, Gate = 40, Range = 7, Cooldown = 1.0, Price = 1200000, Radius = 7, Enabled = true },
	Pistola = { Index = 7, Kind = "Ranged", Damage = 38, Gate = 35, Range = 100, Cooldown = 0.4, Price = 4000000, Magazine = 8, Reload = 1.5, Blueprint = true, Enabled = true },
	-- a rede prende as pernas por Root s (dá para bater e pular no lugar) e quem saiu dela fica Free s sem poder ser preso de novo; no policial, no segurança e no
	-- ladrão rival é o mesmo tempo parado da casca de banana
	LancaRede = { Index = 8, Kind = "Ranged", Damage = 16, Gate = 10, Range = 50, Cooldown = 6, Price = 15000000, Root = 2, Free = 8, Enabled = true },
	-- a espuma abre em leque: pega até Most pessoas a até Range, dentro de Spread graus; Kick = o coice em quem atirou (studs/s)
	EscopetaEspuma = { Index = 9, Kind = "Ranged", Damage = 55, Gate = 45, Range = 20, Cooldown = 1.2, Price = 60000000, Knockback = 18, Spread = 34, Most = 3, Kick = 26, Enabled = true },
	-- o maço estoura onde bate: quem está a até Radius dali também leva. (Sem Planta: ela só caía na loja da Zona 7, que ainda não abriu; é só dinheiro)
	BazucaGrana = { Index = 10, Kind = "Ranged", Damage = 62, Gate = 60, Range = 120, Cooldown = 3.0, Price = 250000000, Radius = 12, Knockback = 8, Enabled = true },
}
-- A estrela do save (Weapons[id]) é o DEGRAU da arma, de 1 a 8, um minério cada (Shared/LevelBook.Ores: Madeira, Pedra, Ferro, Aço, Ouro, Esmeralda, Rubi, Diamante).
-- Até a Old é a conta de sempre: DamagePerStar a mais por estrela, e o preço = MoneyPct do preço da arma vezes os degraus já subidos. Daí em diante a força sobe
-- DamagePerOre por degrau (pouco: o novato ainda briga com o rico) e o preço acompanha a economia: de Minutes[1] (o punho) a Minutes[2] (a bazuca) minutos da máquina
-- no primeiro nível daquele minério. Até que degrau está à venda é o Formulas.TopStar, que segue o LevelBook.Open. Max = as estrelinhas de perigo dos golpes (HeistBook)
Config.Stars = { Old = 3, Max = 5, DamagePerStar = 0.15, DamagePerOre = 0.06, PunchPrice = 200, MoneyPct = 0.2, PartsPerStar = 2, Minutes = { 4, 15 } }

---------------------------------------------------------------------
-- COMBATE (GDD 10) E PERSONAGEM (GDD 11)
---------------------------------------------------------------------
Config.Combat = {
	Regen = 10, -- fôlego por segundo
	RegenDelay = 4,
	KnockTime = 3,
	GetUpProtect = 2,
	MeleeCone = 70,
	OwnerHomeMult = 0.5,
	RegenTick = 0.25, -- de quanto em quanto tempo o servidor devolve fôlego (s)
	CooldownSlack = 0.85, -- o servidor aceita o golpe com 85% do intervalo (jitter de rede)
	AttackRate = 8, -- pedidos de ataque por segundo por jogador (o intervalo da arma é conferido depois)
	RangeSlack = 1.5, -- folga no alcance corpo a corpo (studs; latência)
	-- golpe e tiro atravessam peça com Transparency a partir disto (zonas, gatilhos e as caixas invisíveis da
	-- cerca de madeira e do alambrado: de propósito, veja CombatRules.SeeThrough)
	SeeThrough = 0.99,
	WallModelAlpha = 0.98, -- caixas do muro de tijolo quando um modelo 3D (Cerca3) faz o visual: quase invisíveis, mas abaixo do SeeThrough (golpe e tiro não passam)
	KnockSpeedPerStud = 6, -- empurrão: velocidade horizontal = studs do Config.Weapons x isto
	KnockLift = 18, -- e um pulinho na vertical (studs/s)
	MinAim = 0.5, -- tiro com a mira a menos disto da cabeça (studs) é ignorado (sem gastar bala nem o intervalo)
	KnockGroundRay = 60, -- nocaute no ar: procura o chão até tantos studs abaixo da raiz
	KnockGroundSlack = 0.5, -- e desce o personagem até ele se estiver mais alto que isto (studs)
}

-- a Velocidade saiu (parte D, D-1): quem dá velocidade agora é a esteira (Config.Treadmill); o save antigo migra
Config.Upgrades = {
	Stamina = { Base = 100, Per = 20, Max = 5, CostBase = 800, CostGrowth = 2.4 },
}

-- A VELOCIDADE MÍNIMA para roubar (dono, 29/12: "para roubar os lugares a pessoa tinha que estar em tal velocidade"; contas no Shared/SpeedGate). Min =
-- os km/h que cada zona pede, no número que a tela mostra (0 = livre: a primeira zona é de quem está começando). A cada Step km/h acima do mínimo, o
-- tempo de segurar cai Cut, até Least do normal. E a polícia acompanha: cada stud/s que a pessoa tem acima do mínimo dá Chase stud/s ao policial (a
-- metade: quem treina ainda foge, mas nunca fica fácil). Open e Shut = a cor do aro da placa da porta, para quem já corre o bastante e para quem não
Config.SpeedGate = { Min = { 0, 90, 120, 145, 170, 200 }, Step = 10, Cut = 0.05, Least = 0.5, Chase = 0.5, Open = { 58, 190, 92 }, Shut = { 226, 54, 47 } }

-- Esteira de velocidade de cada base (parte D, D-2; regras no Shared/TreadmillRules): WalkSpeed = Base + Per por nível, até
-- MaxLevel; Kmh = quantos km/h a tela mostra para cada stud/s (80 no nível 0, +2 por nível, 240 no 80: TreadmillRules.Shown);
-- o nível n pede NeedBase × NeedGrowth^n de barra; correndo na esteira a barra enche FillPerSecond por segundo vezes
-- a Rate do tier; Tiers = as esteiras 1 a 5, compradas no painel da base (Price; a 1 vem com a base). O servidor (Game/Treadmill)
-- olha a cada CheckEvery quem está na própria esteira; andando = Humanoid.MoveDirection de pelo menos MinMove (Task 6)
Config.Treadmill = {
	Base = 24, -- era 16 (até 24/12) e a avenida cresceu: o dono pediu mais velocidade
	Per = 0.6, -- era 0.4 (16 a 48) e, antes, 0.2: a diferença quase não se sentia
	Kmh = 10 / 3,
	MaxLevel = 80,
	NeedBase = 30,
	NeedGrowth = 1.08,
	FillPerSecond = 1,
	CheckEvery = 0.25,
	MinMove = 0.5,
	Tiers = {
		{ Price = 0, Rate = 1 },
		{ Price = 25000, Rate = 1.5 },
		{ Price = 250000, Rate = 2 },
		{ Price = 2500000, Rate = 3 },
		{ Price = 25000000, Rate = 4 },
	},
	-- a cara da esteira muda com o nível (Shared/TreadmillLook): uma das 15 do Blender (EsteiraTema1 a EsteiraTema15), uma nova a cada 5
	-- ou 6 níveis, e uma luz a mais na beirada da lona a cada nível. Color = as luzes e os efeitos, Belt = as setas que rolam na lona. O nome
	-- é o texto TREAD_NAME_<n>. Old = as cores da esteira de antes: enquanto o modelo do tema não entrou de verdade, valem elas e o TREAD_OLD_<n>
	Stages = {
		{ Level = 0, Color = { 255, 176, 92 }, Belt = { 214, 168, 120 } }, -- ferro-velho
		{ Level = 6, Color = { 60, 190, 255 }, Belt = { 120, 200, 255 } }, -- academia
		{ Level = 11, Color = { 255, 72, 56 }, Belt = { 255, 210, 60 }, Old = { Color = { 255, 92, 60 }, Belt = { 255, 214, 50 } } }, -- turbo
		{ Level = 17, Color = { 255, 206, 60 }, Belt = { 70, 226, 236 }, Old = { Color = { 60, 232, 220 }, Belt = { 255, 170, 190 } } }, -- fliperama
		{ Level = 23, Color = { 255, 60, 190 }, Belt = { 50, 236, 250 } }, -- neon DJ
		{ Level = 29, Color = { 90, 140, 255 }, Belt = { 255, 214, 90 }, Old = { Color = { 70, 130, 255 }, Belt = { 255, 200, 61 } } }, -- viatura roubada
		{ Level = 34, Color = { 255, 176, 60 }, Belt = { 255, 206, 90 }, Old = { Color = { 255, 196, 60 }, Belt = { 255, 240, 214 } } }, -- pirata
		{ Level = 40, Color = { 255, 206, 50 }, Belt = { 140, 240, 60 }, Old = { Color = { 40, 236, 206 }, Belt = { 255, 140, 36 } } }, -- tóxica
		{ Level = 46, Color = { 255, 190, 60 }, Belt = { 110, 220, 130 }, Old = { Color = { 90, 236, 120 }, Belt = { 110, 230, 130 } } }, -- cofre-forte
		{ Level = 51, Color = { 60, 200, 235 }, Belt = { 255, 150, 60 }, Old = { Color = { 140, 255, 90 }, Belt = { 120, 255, 70 } } }, -- mecha
		{ Level = 57, Color = { 255, 92, 70 }, Belt = { 255, 196, 96 }, Old = { Color = { 255, 214, 80 }, Belt = { 255, 214, 80 } } }, -- samurai
		{ Level = 63, Color = { 90, 190, 255 }, Belt = { 170, 226, 255 }, Old = { Color = { 110, 232, 255 }, Belt = { 200, 150, 255 } } }, -- gelo eterno
		{ Level = 69, Color = { 232, 72, 10 }, Belt = { 244, 150, 30 }, Old = { Color = { 255, 110, 30 }, Belt = { 255, 130, 40 } } }, -- lava
		{ Level = 74, Color = { 190, 110, 255 }, Belt = { 110, 200, 255 }, Old = { Color = { 170, 120, 255 }, Belt = { 80, 210, 255 } } }, -- galáxia
		{ Level = 80, Color = { 178, 96, 255 }, Belt = { 255, 204, 60 }, Old = { Color = { 255, 200, 50 }, Belt = { 110, 255, 150 } } }, -- trovão supremo
	},
	RunRate = 6, -- avisos "estou correndo" por segundo por jogador (o remoto TreadmillRun)
	RunFresh = 2.5, -- s: sem aviso novo por este tempo, o servidor entende que ele parou
	GuestGap = 15, -- s: o aviso de quem sobe na esteira dos outros (de quem ela é, onde fica a dele) não se repete antes disto
}

---------------------------------------------------------------------
-- COFRE DA NOITE (Shared/NightRules, Game/NightVault, StarterPlayerScripts/NightCard)
---------------------------------------------------------------------
-- Com a pessoa fora, o cofre da base enche até o limite da casa e para. O tempo que sobra junta à parte por até Hours horas, a Share da renda
-- da máquina: 8 h × 0,05 = 24 minutos da máquina por noite inteira. Abaixo de MinMinutes contados, nada (não vale um cartão). Vai para a
-- carteira, com o botão do cartão; quem invade a casa não o alcança. Não se compra com Robux
Config.NightVault = {
	Hours = 8,
	Share = 0.05,
	MinMinutes = 20,
	Rate = 2, -- pedidos de pegar por segundo por jogador
	Event = "cofre_da_noite", -- Analytics: valor = quanto pegou; horas = quantas contaram
	Breath = 1, -- s: a tela livre por este tempo antes de o cartão abrir. Menos que o cartão de carimbos (Missions, 1,5 s): com os dois na fila, a noite vem antes
	Show = 2.6, -- s: a noite passando no cartão, até o botão
}

---------------------------------------------------------------------
-- ESTANTE DE TROFÉUS (Shared/TrophyRules, Game/Trophies, StarterPlayerScripts/TrophyShelf e ShelfPanel)
---------------------------------------------------------------------
-- Cada item de vitrine entregue pela primeira vez fica em miniatura na estante da base, uma prateleira por zona. A prateleira completa vira
-- chique, ganha o enfeite dela e paga Prize uma vez na vida: o caixa da loja grande da zona, fora do bônus. Tudo completo: a estante de ouro
Config.Trophies = {
	At = { 9.7, -0.15 }, -- com a casa por dentro desligada (Config.Home.On): no terreno (de lado, para a rua), à direita da porta. Ligada, no salão
	Tops = { 0.62, 2.22, 3.82, 5.42, 7.02 }, Step = 0.36, -- o tampo de cada prateleira e o degrau da fila de trás (art/blender/Estante.py)
	Front = 0.5, Back = -0.48, Mini = { 0.92, 1.06, 0.9 }, -- as duas filas (z) e o tamanho máximo da miniatura (cabem doze por prateleira)
	-- a prateleira do Centro Financeiro: três moedas deitadas, pregadas no pé do lado esquerdo: o meio delas, a altura do tampo de cada uma (a do mais raro
	-- em cima), o diâmetro e a grossura. Later = as lojas que vieram depois da folha de desenhos (toy_trofeus): os troféus delas entram no fim da lista
	Side = { X = -4.1, Z = 0.1, Tops = { 5.3, 3.5, 1.7 }, Coin = { 1.36, 0.16 } },
	Later = { "PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio" } :: { string },
	Body = { -3.45, 3.45, -1.1, 0.95, 8.6 }, -- a caixa que não deixa atravessar: { X0, X1, Z0, Z1, Top }
	Board = { 0, 9.17, 1.02, 4.3, 1 }, -- a placa pintada à mão: o meio (x, y, z), a largura e a altura
	Prize = { 60, 300, 1500, 8000, 40000, 200000 },
	Event = "trofeu", EventZone = "estante_zona", -- Analytics: item e zona; valor da zona = o prêmio
	Gold = { 255, 197, 61 }, Shade = { 58, 48, 92 }, -- os pés da estante completa e a sombra dos que faltam (só o dono vê); o ouro dos troféus é o das vitrines (ShineRules)
	-- a tela (TrophyShelf): as miniaturas só nas estantes perto da câmera (as Max mais próximas), PerFrame por quadro; com gráficos leves só na própria
	-- base e sem as sombras. MineFar: a própria, que se vê do portão na hora da entrega; ShadeFar: as sombras do que falta
	Far = 46, MineFar = 74, LowFar = 40, ShadeFar = 30, Keep = 8, Max = 3, Scan = 0.35, PerFrame = 5, Hue = 0.16,
	Fly = 1.05, FlyHigh = 5, Land = 0.42, Wait = 25, Next = 0.22, -- s: o troféu novo voa do dono até a estante e quica no tampo; Wait: espera a volta de câmera da primeira
	-- entrega; Next: entre um e outro, quando chegam vários
	Wall = 3, -- studs: quem está até tanto para fora da parede do salão (a câmera) ainda vê a estante dele
	Light = { At = { 0, 6.2, 4.2 }, Color = { 255, 208, 140 }, Range = 16, Brightness = 1.4 }, -- uma só, na frente da estante: as cinco fileiras aparecem de noite
	Burst = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 40, Life = 0.8, Speed = 13, Spread = 70, Size = { 0.6, 0 }, Alpha = 0, Color = { 255, 214, 90 }, Glow = 1, Rise = -14, Drag = 2 },
}

---------------------------------------------------------------------
-- ÁLBUM DE FIGURINHAS (Shared/AlbumRules, Game/Album, StarterPlayerScripts/ShelfPanel e AlbumFX)
---------------------------------------------------------------------
-- A estante vira também um álbum: uma página por loja, tirada das vitrines (loja nova vira página sozinha), e cada item entregue cola a figurinha
-- dele. Página fechada paga a mais, para sempre, em cada item de vitrine entregue (nunca no caixa): Page por cento a de loja grande e a de lojinha
-- (três figurinhas e nenhum Lendário), mais Gold com todas douradas ou arco-íris, até Cap no álbum todo. É por fora do bônus de dinheiro. Os
-- números são da conta do caminho até a base completa, que não pode encurtar mais de 2% nem para quem joga bem e escolhe as figurinhas
-- (tests/album_spec). Prize = o decodificador que cada página dá uma vez, pela zona (zona sem número aqui usa o último)
Config.Album = {
	Page = { Big = 2, Small = 1 }, Gold = 1, Cap = 25,
	Prize = { Big = { "Comum", "Comum", "Raro", "Raro", "Epico" }, Small = { "Comum", "Comum", "Comum", "Raro", "Raro" } },
	Rate = 3, -- pedidos de pegar por segundo por jogador
	Event = "album_pagina", EventPrize = "album_premio", -- Analytics: a página que fechou (valor = quantas ele já tem) e o prêmio pego
}

---------------------------------------------------------------------
-- FICHA LIMPA, o renascer (Shared/RebirthRules, Game/Rebirth, StarterPlayerScripts/RebirthPanel e GoldLook)
---------------------------------------------------------------------
-- Quem já comprou tudo que a base vende (Need) e juntou Price[vez] pode limpar a ficha: dinheiro, casa, cercado, máquina, travas e armas voltam
-- ao começo. Em troca, a cada vez, +Bonus para sempre no que rouba e no que a máquina rende, e mais uma peça de ouro no corpo, que todos veem.
-- DESLIGADA até o dono aprovar as regras: com Enabled = false nada disto aparece e ninguém ganha bônus
Config.Rebirth = {
	Enabled = false,
	Max = 5,
	Price = { 1000000, 4000000, 12000000, 25000000, 50000000 },
	Need = { Farm = 30 }, -- a base no último nível (Shared/LevelBook)
	Bonus = 0.25,
	Hold = 2, Slack = 0.7, Ask = 12, -- s segurando o carimbo; o servidor aceita a partir de Hold x Slack (a rede atrasa o começo) e até Ask
	Rate = 3, -- pedidos por segundo por jogador
	Event = "ficha_limpa", -- Analytics: valor = quantas vezes já limpou
	-- as peças de ouro, uma por vez, por cima do personagem: o modelo (art/blender/Ouros.py), o membro do R15 em que encosta, o ponto da Pivot no
	-- frame dele e o tamanho do membro no R15 padrão (a peça acompanha o tamanho do boneco de cada um)
	Pieces = {
		{ { Model = "OuroCordao", Part = "UpperTorso", At = { 0, 0.8, 0 }, Size = { 2, 1.6, 1 } } },
		{ { Model = "OuroPochete", Part = "LowerTorso", At = { 0, 0, -0.5 }, Size = { 2, 0.4, 1 } } },
		{ { Model = "OuroOculos", Part = "Head", At = { 0, 0.12, -0.6 }, Size = { 1.2, 1.2, 1.2 } } },
		{ { Model = "OuroChinelo", Part = "LeftFoot", At = { 0, -0.15, 0 }, Size = { 1, 0.3, 1 } }, { Model = "OuroChinelo", Part = "RightFoot", At = { 0, -0.15, 0 }, Size = { 1, 0.3, 1 } } },
		{ { Model = "OuroCaramelo", Part = "UpperTorso", At = { -1, 0.8, 0 }, Size = { 2, 1.6, 1 } } },
	},
	-- a tela (GoldLook): só nos Max jogadores mais perto da câmera (LowMax com gráficos leves), a até Far studs
	Look = {
		Far = 90, Keep = 10, Max = 8, LowMax = 3, Scan = 0.6, Gold = { 255, 197, 61 }, Shine = { Every = 2.6, Count = 5 },
		-- o carimbo gigante que cai do céu em cima de quem limpou: studs e segundos. Settle: espera o servidor levar a pessoa para a frente da base;
		-- Wait: na própria tela, espera a festa do painel; Print: o FICHA LIMPA no chão
		Stamp = {
			Scale = 3.4, High = 70, Fall = 0.34, Stay = 0.55, Rise = 0.5, Settle = 0.4, Wait = 8, Print = 5,
			Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.8, Speed = 16, Spread = 24, Size = { 1.2, 3.6 }, Alpha = 0.35, Color = { 246, 234, 208 }, Glow = 0.1, Rise = 2, Drag = 4 },
		},
	},
}

-- Os mini-jogos da esteira (Shared/TreadmillPlay: as regras; Game/TreadmillReferee: o juiz, no servidor; StarterPlayerScripts/TreadmillGames: a
-- tela). Só para quem está correndo na própria esteira, um de cada vez; errar ou não jogar não tira nada. Tempos em segundos.
-- Vêm sozinhos (First: correu tanto sem parar, vem o primeiro; Every: de um começo ao outro) ou a pessoa escolhe no quadro do lado da esteira, na hora
-- que quiser. O prêmio é tempo de corrida a mais na barra: Hit = se acertar tudo, repartido pelos acertos, e mais Perfect no "PERFEITO!" (3,5 s a cada
-- 37,5: no máximo uns 9% a mais para quem joga todos). O escolhido só paga se já passou Every do último que pagou; antes disso vale a diversão e a medalha
Config.TreadmillPlay = {
	First = 12, Every = { 35, 40 }, Hit = 3, Perfect = 0.5,
	Lead = 0.5, Beat = 0.7, Ready = 1, -- o aviso chega antes do "3"; quanto dura cada número; do fim do "1" até a primeira coisa chegar nele
	Fly = 1.3, Tail = 2.1, -- cada coisa leva Fly do painel até ele; depois da última, o tempo da festa
	Idle = 9, -- ninguém tocou em nada até aqui: o jogo vai embora
	Medals = { 0.6, 0.8, 1 }, -- que parte dos acertos dá o bronze, a prata e o ouro (o ouro é o PERFEITO!)
	-- o quadro: Rate escolhas por segundo; quem está fora da lona tem Wait segundos para subir (a tela dele sobe por ele), a até Near studs dela
	Pick = { Rate = 2, Wait = 5, Near = 22 },
	-- o ouro paga uma vez na vida: o primeiro de cada jogo e, com os seis, o grande (e a coroa no quadro)
	Prize = { Gold = { Decoder = "Raro", Text = "TREAD_GOLD_PRIZE" }, All = { Decoder = "Epico", Text = "TREAD_CROWN_PRIZE" } },
	-- o juiz: espera Wait depois de cada coisa (a rede), aceita o toque de até Lag atrás (Ahead: o relógio da tela adiantado), Rate toques por
	-- segundo; fora da esteira por mais que Grace o jogo acaba
	Wait = 0.8, Lag = 1.2, Ahead = 0.15, Rate = 10, Most = 60, Grace = 0.8,
	-- PULA!: Count coisas, de Pace[1] a Pace[2] segundos entre uma e outra (acelera; Sway = o quanto varia). O toque vale de Early antes de a coisa
	-- chegar no pé até Late depois; Cooldown = o pulo inteiro (segurar o botão não adianta); Naps = quantas vezes é o caramelo dormindo.
	-- Pulou no vazio, o próximo só sai em Lost (martelar não adianta); até Near depois de a coisa passar ainda foi tentativa, só atrasada
	Hop = { Count = 14, Pace = { 1.42, 1.02 }, Sway = 0.06, Early = 0.46, Late = 0.04, Cooldown = 0.72, Lost = 1.1, Near = 0.3, Naps = 2, Things = { "Cone", "Chinelo", "Banana", "Pneu", "Siri" } },
	-- PEGA!: Rows levas em três faixas (Lane studs do meio), de Pace[1] a Pace[2] entre uma e outra; a leva é uma coisa ou, em Lines delas, uma fila de
	-- Line moedas (uma a cada LineGap); em Bills delas um boleto vem na faixa em que ele estava. Step = quanto a troca de faixa leva para valer
	Catch = {
		Rows = 16, Pace = { 0.96, 0.72 }, Line = 3, LineGap = 0.2, Lines = 6, Bills = 6, Lane = 1.55, Step = 0.08, Quick = 0.06,
		Things = { "Nota", "Coxinha", "Pastel" },
	},
	-- LASER!: Count feixes; o de baixo pula (1), o de cima abaixa (-1). Flips deles, no fim, trocam de altura no caminho (a FlipAt do voo)
	Laser = { Count = 14, Pace = { 1.42, 1.02 }, Sway = 0.05, Early = 0.46, Late = 0.05, Cooldown = 0.66, Lost = 1.1, Near = 0.3, Same = 3, Flips = 2, FlipAt = 0.42 },
	-- COFRE!: Locks travas, um toque em cada: o ponteiro sai do alto a Speed graus/s (às vezes ao contrário) e vale se ele está a menos de Half graus do
	-- meio do verde, que fica a Aim graus de onde ele sai. Slack = o perdão de quem toca um tiquinho depois; Gap = até a próxima; Time = o tempo do cofre
	Safe = {
		Locks = 5, Speed = { 128, 158, 192, 232, 278 }, Half = { 33, 28, 24, 21, 18 }, Aim = { 262, 322 }, Slack = 0.03, Gap = 1.15, Time = 26, Tail = 5,
	},
	-- CHINELADA!: Count guardas e Dogs caramelos saem de Holes bueiros, de Pace[1] a Pace[2] entre um e outro, e ficam de Stay[1] a Stay[2]. A
	-- chinela que acertou volta em Quick; a que se perdeu, em Lost (martelar não adianta). Rest = o bueiro descansa
	Slap = {
		Holes = 6, Count = 12, Dogs = 4, Pace = { 1.24, 0.8 }, Stay = { 1.5, 0.98 }, Rest = 0.45, Quick = 0.2, Lost = 0.6,
		Things = { "PolBigode", "PolCoxinha", "PolLurdinha", "PolNovato", "PolMagrela" },
	},
	-- PILHA!: Count sacolas; cada uma vai e volta Reach studs para cada lado em Period segundos (cada vez mais rápido). Wide = a largura da primeira, Bed =
	-- a da carroceria; o que fica para fora do andar de baixo cai; a menos de Perfect do meio encaixa inteira, e a partir de Streak seguidas ela
	-- engorda Grow. Sobrou menos que Least, cai toda
	Stack = {
		Count = 12, Wide = 3.2, Bed = 3.8, Reach = 3.6, Period = { 3.1, 1.9 }, Perfect = 0.2, Least = 0.3, Streak = 3, Grow = 0.35, Gap = 0.8, Time = 28, Tail = 3,
	},
}

---------------------------------------------------------------------
-- ZONAS E VISUAL (GDD 13.1, 13.2)
---------------------------------------------------------------------
-- Cores em {r, g, b} (0-255). Light = luz da zona (transição de 1,5 s na tela do jogador)
Config.Zones = {
	{ Name = "Bairro", Biome = "Bairro", Colors = { { 96, 170, 80 }, { 245, 232, 200 }, { 200, 60, 50 } }, Light = { ClockTime = 14.5, Tint = { 248, 244, 255 }, Saturation = 0.25, Bloom = 0.8, Fog = 1 } },
	{ Name = "Praia", Biome = "Praia", Colors = { { 240, 220, 160 }, { 46, 214, 200 }, { 255, 255, 255 } }, Light = { ClockTime = 13, Tint = { 255, 246, 235 }, Saturation = 0.35, Bloom = 0.8, Fog = 1 } },
	{ Name = "Deserto", Biome = "Deserto", Colors = { { 235, 150, 70 }, { 190, 100, 70 }, { 90, 150, 80 } }, Light = { ClockTime = 12, Tint = { 255, 235, 215 }, Saturation = 0.3, Bloom = 0.8, Fog = 0.6 } }, -- sol e ar limpo: dá para ver até o fim da rua
	{ Name = "Cidade Neon", Biome = "Cidade Neon", Colors = { { 22, 22, 32 }, { 163, 91, 255 }, { 46, 230, 214 }, { 255, 111, 181 } }, Light = { ClockTime = 18.5, FixedClock = true, Tint = { 235, 225, 255 }, Saturation = 0.3, Bloom = 0.6, Fog = 1 } }, -- Bloom: o clarão em volta do neon; era 1,4 (dono, 27/12: "tirar um pouco o brilho da cidade neon"; as cores: builder/swap.NEON_DIM)
	{ Name = "Bairro Nobre", Biome = "Bairro Nobre", Colors = { { 40, 90, 50 }, { 255, 255, 255 }, { 255, 200, 61 } }, Light = { ClockTime = 16.3, Tint = { 255, 236, 205 }, Saturation = 0.3, Bloom = 0.9, Fog = 1, SunRays = 0.2 } },
	{ Name = "Centro Financeiro", Biome = "Centro Financeiro", Colors = { { 120, 130, 150 }, { 60, 70, 90 } }, Light = { ClockTime = 14, Tint = { 248, 244, 255 }, Saturation = 0.2, Bloom = 0.8, Fog = 1 } },
	{ Name = "Montanha Nevada", Biome = "Montanha Nevada", Colors = { { 240, 245, 255 }, { 140, 170, 210 } }, Light = { ClockTime = 12, Tint = { 235, 245, 255 }, Saturation = 0.1, Bloom = 0.8, Fog = 1.4 } },
	{ Name = "Vulcao", Biome = "Vulcao", Colors = { { 50, 30, 30 }, { 255, 90, 30 } }, Light = { ClockTime = 19, Tint = { 255, 225, 210 }, Saturation = 0.35, Bloom = 1.2, Fog = 1.4 } },
}

-- Dia e noite (Task 22, Shared/DayCycle): o ciclo roda no relógio do servidor. Length = o ciclo inteiro (s), Day = quanto dele é dia
-- (do Sunrise ao Sunset, em horas do jogo; o resto é a noite). À noite (NightLights) acendem as luzes dos postes e as janelas.
-- A zona com Light.FixedClock (a Cidade Neon) fica na ClockTime dela (fim de tarde) em vez de seguir o ciclo.
-- SkyDusk (Task 29, o céu de desenho): a face de céu da "tarde" (quente, lilás) vale de SkyDusk h antes a SkyDusk h depois do nascer e
-- do pôr do sol; entre as tardes do dia é o céu "dia" (azul) e fora delas o da "noite" (azul-marinho), pelo DayCycle.SkyPhase.
Config.DayCycle = { Length = 720, Day = 480, Sunrise = 6.5, Sunset = 18.5, NightLights = true, SkyDusk = 1 }

Config.Lighting = {
	Technology = "Future",
	Brightness = 3,
	ClockTime = 14.5,
	Ambient = { 110, 120, 145 },
	OutdoorAmbient = { 150, 160, 190 },
	ShadowSoftness = 0.5,
	Atmosphere = { Density = 0.32, Offset = 0, Glare = 0.3, Haze = 1 },
	Bloom = { Intensity = 0.8, Size = 40, Threshold = 1.6 },
	SunRays = { Intensity = 0.05, Spread = 0.6 },
	ColorCorrection = { Contrast = 0.2, Saturation = 0.25, Brightness = 0.02, TintColor = { 248, 244, 255 } },
	ZoneFade = 1.5,
	ZoneCheck = 0.25, -- de quanto em quanto tempo a tela olha em que zona o jogador está (s)
}

-- Chão de terreno do Roblox (Task 21): o servidor monta quando liga (TerrainBuilder, plano em Shared/TerrainPlan).
-- O voxel do terreno tem 4 studs: as bordas dos blocos ficam em múltiplos de 4 sempre que dá.
-- A cor vale para o material no mapa inteiro (SetMaterialColor é global), então cada material tem um uso só:
-- Grass (com grama animada) no Bairro e em volta das bases, LeafyGrass (sem grama animada) no Bairro Nobre e embaixo
-- das peças lisas da parte verde, Sand na Praia, Ground laranja no Deserto, e assim por diante.
-- ALTURAS: todas as alturas daqui são da SUPERFÍCIE que aparece no jogo. Medido num servidor do Roblox: o terreno
-- sólido aparece SurfaceLift studs acima do topo do bloco pedido no FillBlock (bloco até 0 => chão em 2,0); a água
-- não sobe; o FillCylinder arredonda a altura para o voxel inteiro. O plano desconta o SurfaceLift dos sólidos.
-- No gerador, os props em pé no chão começam 0,1 ABAIXO do topo do chão (FLOOR = -0,15: enterrados, nada flutua) e
-- as camadas finas por cima dele (campinho, toalha, entrada de garagem) começam 0,1 acima (OVERLAY = 0,05): nada de
-- faces coincidindo com o terreno.
-- Também medido: Rock, Basalt, Slate, CrackedLava e Ice têm superfície ondulada (até ±1,2 stud) e Concrete,
-- Cobblestone, Pavement, Brick e WoodPlanks arredondam a altura para 2 studs; por isso o chão e os pisos usam só
-- materiais lisos, e os ondulados ficam nas manchas longe da pista e nos morros.
Config.Terrain = {
	Enabled = true,
	Voxel = 4,
	SurfaceLift = 2, -- o sólido aparece 2 studs acima do topo do bloco (medido no motor)
	Top = -0.05, -- superfície do chão
	Bottom = -8, -- fundo dos blocos (coordenada do bloco, embaixo de tudo)
	Extent = { West = -272, East = 2032, Side = 284 }, -- até onde vai o chão (12 studs além dos muros invisíveis)
	Edge = { West = -260, East = 2020, Side = 271 }, -- muros invisíveis: dentro deles o chão é plano
	Decoration = false, -- grama animada (só no material Grass): desligada, furava a camada do chão em xadrez (builder/ground.py)
	GrassLength = 0.6, -- altura da grama animada (0,1 a 1); baixe se a grama atravessar degraus e canteiros
	MaxVoxels = 600000, -- teto do plano (soma das caixas / 64): liga em bem menos de 1 s
	Water = { Color = { 40, 190, 205 }, WaveSize = 0.2, WaveSpeed = 12, Reflectance = 0.5, Transparency = 0.45 },
	Colors = {
		Grass = { 104, 176, 84 },
		LeafyGrass = { 72, 140, 68 },
		Sand = { 240, 220, 160 },
		Ground = { 226, 146, 72 },
		Sandstone = { 196, 112, 76 },
		Asphalt = { 38, 38, 50 },
		Snow = { 240, 245, 255 },
		Rock = { 140, 152, 172 },
		Basalt = { 58, 40, 40 },
		CrackedLava = { 255, 96, 36 },
		Mud = { 62, 44, 42 },
	},
	West = { Floor = "Grass", Patch = "LeafyGrass", Patches = 46 }, -- praça, bases e em volta (x < 45)
	-- chão de cada zona (Config.Zones na mesma ordem); Patch = manchas de outro material; Hill = morros fora dos muros
	Zones = {
		{ Floor = "Grass", Patch = "LeafyGrass", Patches = 16, Hill = "Grass" },
		{ Floor = "Sand" }, -- a Praia tem o mar (Beach)
		{ Floor = "Ground", Patch = "Sandstone", Patches = 14, Hill = "Sandstone" },
		{ Floor = "Asphalt" },
		{ Floor = "LeafyGrass", Hill = "LeafyGrass" }, -- gramado aparado (sem grama animada)
		{ Floor = "LeafyGrass" }, -- gramado aparado, como o do Bairro Nobre
		{ Floor = "Snow", Patch = "Rock", Patches = 8, Hill = "Snow" },
		{ Floor = "Mud", Patch = "CrackedLava", Patches = 8, Hill = "Basalt" }, -- chão escuro liso (Basalt é ondulado)
	},
	Patch = { Radius = { 6, 14 }, RoadGap = 4 }, -- manchas (dois quadrados girados, quase redondas), longe da calçada
	-- mar da Praia: areia seca até Shore; depois a areia desce em rampa (Slope) até o fundo SeaBed, embaixo da água
	-- (WaterTop); Margin de areia seca nas pontas da zona; o mar vai até Far (depois do muro, o mar é de peça)
	Beach = { Zone = 2, Shore = 92, Slope = 24, SeaBed = -6, SeaBottom = -14, WaterTop = -0.8, Margin = 8, Far = 600 },
	-- lagos retangulares { X, Z, SizeX, SizeZ } (bordas em múltiplos de 4). Os dois do lado da praça (x = 22, z = +-80)
	-- saíram na fase 3 (Task 19b, pedido do dono); o gramado deles fica livre (world.PLAZA_LAWNS)
	Ponds = {},
	PondFloor = -2, -- superfície do fundo de lama dos lagos (múltiplo de 4 menos o SurfaceLift: fundo e água não dividem voxel)
	-- chão sem grama animada embaixo das peças lisas (pista, praça, caminhos, pisos das bases e loja em zona de grama).
	-- O Roblox mistura o material da borda numa faixa de ~2 studs (Blend, medido): as folgas abaixo já contam com ela.
	Under = {
		Material = "LeafyGrass",
		Blend = 2,
		Road = { Half = 39 }, -- pista, guias e calçadas (|z| até 35) nas zonas de Grass, com folga
		-- a travessa da zona de Grass (a Rua do Fiado, builder/travessas.py): X do meio, meia largura e até que |z| vai, com folga
		Streets = { { X = 261.5, Half = 20, To = 172 } },
		Plaza = { Radius = 50 }, -- 16 lados em volta da praça (raio da praça 45)
		Bay = 4, -- a vaga do Ferro-Velho (Map.ShopBay), com esta folga em volta
		Path = { Width = 20, Inside = 4 }, -- caminho de 8 + bordas de pedra (9,3) + folga de voxel e de mistura
		Pads = { -- no referencial da base (U: tangente, W: frente); são o Walk, o HousePad, o FarmPad, a mesa do plano e o palco da esteira
			{ U = 0, W = 17, SizeU = 8, SizeW = 36 },
			{ U = 0, W = -14, SizeU = 30, SizeW = 24 },
			{ U = -18.1, W = 8, SizeU = 17.8, SizeW = 18.6 },
			{ U = 17.4, W = 9, SizeU = 10.4, SizeW = 10.4 },
			{ U = 17, W = 56, SizeU = 20, SizeW = 20 },
		},
		PadMargin = 5,
		-- lojas em chão de Grass: piso da loja (88 x 72 a partir de |z| = 35, lado em Config.Shops[id].Side) com folga
		Shop = { Width = 100, From = 31, Depth = 84 },
		SmallShop = { Width = 44, From = 31, Depth = 40 }, -- lojinhas (Config.SmallShops): 36 x 32 a partir de |z| = 35
	},
	-- morros baixos fora dos muros (anéis de cilindros: Layers = {raio, altura} em fração do morro)
	Hills = {
		Gap = 6, -- distância mínima do muro até o pé do morro
		Spacing = 40,
		Radius = { 22, 34 },
		Height = { 5, 12 },
		Jitter = 16,
		Layers = { { 1, 0.35 }, { 0.8, 0.65 }, { 0.58, 0.88 }, { 0.34, 1 } },
	},
	-- o morro da tirolesa (Task 28): o único morro DENTRO dos muros (os de cima ficam fora), no fundo do Bairro de frente para o
	-- mar; degraus de cilindro { raio, superfície do topo } de fora para dentro, de 4 em 4 (o FillCylinder arredonda para o
	-- voxel: superfície 4k + SurfaceLift) com 8 de largura cada: o terreno arredonda numa rampa e sobe-se andando.
	-- O builder/zipline.py tem os mesmos números (o pytest confere)
	Mound = { X = 240, Z = 224, Material = "Grass", Tiers = { { 36, 2 }, { 28, 6 }, { 20, 10 }, { 12, 14 } } },
	Seed = 20261216,
	Fallback = "FallbackGround", -- chão reserva do gerador (Workspace.Map): some quando o terreno fica pronto sem erro
}

-- Paleta do Figma "Avenida do Assalto: UI" (hex)
Config.UI = {
	Colors = {
		Painel = "#16213E", PainelClaro = "#1F2D52", Borda = "#0B1226",
		Texto = "#FFFFFF", TextoSuave = "#B8C4E0",
		Dinheiro = "#FFC83D", Verde = "#3DDC6B", Vermelho = "#FF4757", Azul = "#3D8BFF",
		Ciano = "#2EE6D6", Cinza = "#6B7591", Roxo = "#A35BFF", Laranja = "#FF9F43", Rosa = "#FF6FB5",
		Preto = "#000000", Sombra = "#070B18", Branco = "#FFFFFF",
		-- telas novas (Ferro-Velho, entrega e o topo dos painéis): tinta, noite, papel, e uma cor para cada recado
		Tinta = "#0A0D1E", Noite = "#171B39", NoiteClara = "#242C54", Escolhido = "#3B4785", Papel = "#FFF5DA",
		Acao = "#FFCE22", Ganho = "#50F994", Compra = "#4FE266", Perigo = "#FF3455", Desligado = "#8D95B2", Apagado = "#A9B4DE", Trilho = "#05060F", Hoje = "#56609A",
	},
	-- O KIT "CALÇADÃO": a cara de toda janela, cartão, botão, barra e selo (Skin, Toy, PanelKit e UIKit desenham com isto). Medidas no desenho de 1280 x 720
	Kit = {
		Ink = "#0A0D1E", Body = { "#232B57", "#151A3A" }, Line = "#3A4580", -- o contorno; o corpo da janela, de cima para baixo; a linha de luz por dentro
		Edge = 5, LineIn = 8, Side = 22, Up = 76, Down = 22, -- o contorno da janela, a folga até a linha de luz e as margens do miolo (Up conta a faixa)
		-- a faixa do cabeçalho: a altura, quanto ela passa da janela dos lados e em cima, a beirada escura do pé, as ondas do calçadão e a luz inclinada
		Band = { H = 66, Over = 8, Rise = 6, Foot = 5, Radius = 18, Wave = 128, OldWave = 176, WaveFade = 0.88, OldFade = 0.86, Shine = 0.84 },
		Icon = { Size = 92, Out = 20, Tilt = -8, Delay = 0.06, Spin = 34 }, -- o desenho que sai da faixa, torto; entra depois da janela, girando
		Title = { Size = 44, Text = { "#FFF6D8", "#FFD23E" }, Stroke = 4 }, -- creme em cima, dourado embaixo; Size: a altura da linha
		Close = { Text = 0.8, Radius = 14 }, -- o X, no tom Perigo
		-- o cartão e o botão: o canto, o contorno, o brilho do alto (quanto da altura, até Gloss px) e a beirada de baixo, que some quando o botão desce
		Card = { Radius = 14, Edge = 4, Shine = 0.84, ShineH = 0.4, Gloss = 56, Lip = 0.1, LipMin = 3, LipMax = 6 },
		Tones = { -- de cima para baixo
			Comum = { "#8FA3C8", "#5C6E98" }, Raro = { "#4FB4FF", "#1F6FE0" }, Epico = { "#C27BFF", "#7B34E0" }, Lendario = { "#FFD84A", "#FF9A1F" },
			Dinheiro = { "#6BF08B", "#1FB457" }, Evento = { "#FF7BB8", "#E03682" }, Noite = { "#3B4785", "#272F5E" }, Perigo = { "#FF5A6E", "#E11D3C" },
		},
		Bar = { Track = "#0A0D1E", Stripe = 0.86, Slant = 26, Text = 0.72 }, -- a barra: o trilho, as listras inclinadas (a largura de cada uma) e a letra do meio
		Badge = { Size = 26, Color = "#FF2F4B", Text = 0.86 }, -- a bolinha com número, no que espera a pessoa
		Ask = { W = 480, H = 268, Button = 66, Gap = 16 }, -- a janelinha do "tem certeza?"
		Coins = { Count = 7, Size = 34, Time = 0.55, Step = 0.045, Spread = 60 }, -- as moedas que voam até o dinheiro
		Open = { From = 0.86, Over = 1.03, Up = 0.14, Down = 0.08, Scrim = 0.12, Step = 0.03, Row = 8 }, -- a janela abre crescendo; os cartões entram em fila
		-- a cor e o desenho de cada janela (o primeiro desenho que tiver ID); quem abre pode mandar outra cor (Color) e outro desenho (Icon)
		Windows = {
			BasePanel = { "#FF7A2F", "mi_base", "casa" }, Store = { "#FF3F8E", "mi_loja", "loja" }, GiftPanel = { "#2F8DF0", "mi_presentes", "presente" }, Settings = { "#2FA8FF", "mi_ajustes", "ajustes" },
			Feedback = { "#A35BFF", "opiniao" }, NightCard = { "#5B49E6", "calma" }, Phone = { "#FF8A1F", "mi_golpes", "celular" }, JunkShop = { "#FF4351", "mi_ferro_velho", "pecas" },
			GuardPanel = { "#FF8A1F", "mi_guardas", "cao_1" }, MintPanel = { "#A35BFF", "mi_dinheiro", "farm" }, MalaPanel = { "#2FA84F", "mi_mala", "mala_comum" }, RebirthPanel = { "#E8323C", "mi_renascer", "MeuCartao" },
			Friends = { "#2FA8FF", "mi_amigos", "amigos" }, ShelfPanel = { "#8A4BFF", "mi_album", "vitrine" }, DayCard = { "#FF8A1F", "mi_missoes", "medalha_1" }, NatalGift = { "#E8323C", "noel" }, TunnelMap = { "#2FA84F", "tunel" },
		} :: { [string]: { string } },
	},
	-- o toque dos botões e o abrir e fechar (as contas ficam em Shared/MotionRules)
	Motion = {
		Hover = 1.02, -- mouse em cima
		Press = 0.96, -- apertado
		Sink = 2, -- quantos px o que está dentro do botão desce ao apertar (o botão vestido desce a beirada dele: Kit.Card.Lip)
		Lip = 0.1, -- a beirada escura de baixo do botão, em partes da altura; some ao apertar
		PressTime = 0.07,
		ReleaseTime = 0.12,
		CloseTime = 0.14, -- o painel some neste tempo
		SoundGap = 0.05, -- o mesmo som no máximo uma vez a cada tantos segundos
		BuyQuiet = 0.5, -- depois da resposta do servidor, outro toque em comprar espera isto (toque repetido não compra duas vezes)
	},
	-- cartão da entrega: o número conta (Count), os prêmios pulam um a um (Step) e ele some em Life s (ou no toque). Settle: espera o
	-- aviso de primeira entrega; OrbitGrace: e a volta de câmera dela começar. HeadH: a cédula; Drop: a folga da bandeja dos prêmios; Coins: as moedas que voam. Friend: a foto do amigo que está junto, na ponta, e a altura do "+10%" dele
	Delivery = { W = 620, HeadH = 138, Drop = 9, PlankH = 50, Tile = 92, NameH = 32, Gap = 14, Pad = 14, BurstW = 322, Coins = 7, PartsColor = "#56609A", Face = 66, ArmH = 62, ArmBuyH = 24, Friend = 66, FriendH = 26, Count = 0.5, Step = 0.14, Life = 4.4, Settle = 0.1, OrbitGrace = 0.7 },
	TopInset = 58, -- a barra do Roblox ocupa ~58 px no topo
	Scale = { Min = 0.55, Max = 1.25, RefW = 1280, RefH = 720, SkipMul = 1.8 }, -- UIScale automático (celular/PC); SkipMul: o botão Pular (46 de altura) fica com 46 x 0,55 x 1,8 = 45 pt no celular 844 x 390
	-- a tela do jogo, sem caixas (as contas de cada lugar no Shared/HudLayout). O meio é do jogo: do lado esquerdo ficam só os botões do MENU e da LOJA,
	-- com a velocidade e o dinheiro embaixo; no pé, as armas e os decodificadores; no alto, um recado por vez. O fôlego só aparece machucado; as peças,
	-- quando mudam
	Hud = {
		Margin = 10, Gap = 6,
		W = 250, StatsH = 74, Bag = 48, MoneyH = 42, Shoe = 36, SpeedH = 30, UnitH = 19, -- o dinheiro no canto de baixo à esquerda e a velocidade em cima dele (UnitH = o "km/h")
		Touch = { W = 190, StatsH = 73, Bag = 44, MoneyH = 41, Shoe = 34, SpeedH = 31, UnitH = 23 }, -- no toque: no celular, com os dois botões em cima, menos de 110 x 105 px
		Stick = { Small = 94, Big = 190, SmallW = 109, BigW = 230 }, -- (px) do pé da tela até o alto do direcional do Roblox (no toque, o dinheiro fica em cima dele) e quanto da largura ele e o pulo tomam
		AboveThumbs = 102, -- (px) com o celular em pé, a pilha de baixo passa por cima do direcional e do pulo do Roblox
		BreathW = 230, TubeH = 38, Heart = 46, BreathStay = 1.2, -- o fôlego: cheio de novo, some depois deste tempo (s)
		CounterH = 46, TokensW = 96, TokenStay = 4, -- as peças, do lado dos dois botões: quando mudam, ficam TokenStay s
		Near = 20, -- no aperto, até quanto do meio da tela chega um cartãozinho que mora do lado esquerdo do boneco (HudLayout.Beside)
	},
	-- o MENU (a tela no MenuPanel, as contas no Shared/MenuRules): um botão só, com tudo dentro; do lado dele, a LOJA
	Menu = {
		-- os dois botões, em pixels da tela: Small = o lado no celular; nas outras telas é Size, e cresce com a escala. Gap = o vão entre eles (a beirada, Edge,
		-- come um pouco de cada lado); Word = a letra do nome, embaixo de cada um (nunca menor que WordPx); Over = quanto o nome pisa no botão; Lift = a
		-- folga até a velocidade. Em partes do lado: Round = o canto, Art = o desenho, Badge = a bolinha vermelha
		Button = { Small = 45, Size = 54, Gap = 9, Edge = 3.5, Word = 16, WordPx = 12.4, Over = 3, Lift = 1, Round = 0.28, Art = 0.94, Badge = 0.36, Tone = "Raro", StoreTone = "Dinheiro" },
		-- a janela: no toque quase a tela toda; no computador (Pc) menor. Mais estreita que NarrowW (celular em pé), três ladrilhos por linha
		Color = "#17C3B2", W = 1160, H = 640, PcW = 1060, PcH = 600, TallH = 1240, NarrowW = 800,
		Cols = 6, NarrowCols = 3, Gap = 14, RowGap = 24, Radius = 18,
		First = 0.54, -- quanto da altura dos ladrilhos é da primeira fila (a de baixo é mais calma)
		Art = 0.94, Out = 14, Name = 30, NameLow = 27, Badge = 38, Tag = 30, TagW = 72, -- o desenho (em partes da largura) e até quanto ele passa do alto; as letras; a bolinha; a plaquinha
		Lock = 0.46, -- o cadeado do que espera o fim da lição, em partes do desenho
		-- embaixo: a mochila (Deep = o fundo dos bolsos; Zip = o zíper; Big = o bolso de um decodificador, perto dos outros; Count = o número) e o bilhete do próximo prêmio
		BagH = 138, Deep = "#4A2614", Zip = 16, Big = 1.3, Count = 31, TicketW = 392, TicketH = 130,
		Look = 0.25, Fight = 3, -- (s) de quanto em quanto tempo ela confere se ainda pode ficar aberta; e por quanto tempo uma pancada levada vale como briga
		Owner = { W = 158, H = 50, Gap = 24, Art = 60, Word = 32 }, -- a plaquinha do PAINEL DO DONO na faixa, do lado do X (só na tela dele)
		Keys = { "M", "ButtonL2" }, -- abre e fecha: a tecla e, no controle, o gatilho da esquerda (as setas dele já são da fuga e dos golpes)
		-- a cara de cada ladrilho: o tom do kit (ou a cor) e o desenho (o primeiro que tiver ID)
		Looks = {
			Base = { Tone = "Raro", Icons = { "mi_base", "casa" } }, Heists = { Color = "#FF9B1F", Icons = { "mi_golpes", "celular" } }, Dispute = { Tone = "Dinheiro", Icons = { "mi_disputa", "DonoDaRua" } },
			Gifts = { Tone = "Evento", Icons = { "mi_presentes", "presente_voador", "presente" } }, Missions = { Tone = "Lendario", Icons = { "mi_missoes", "medalha_1" } }, Album = { Tone = "Epico", Icons = { "mi_album", "vitrine" } },
			Gang = { Tone = "Noite", Icons = { "mi_quadrilha", "Quadrilha" } }, Friends = { Tone = "Noite", Icons = { "mi_amigos", "amigo_mais" } }, Card = { Tone = "Noite", Icons = { "mi_cartao", "MeuCartao" } },
			Garage = { Tone = "Noite", Icons = { "mi_garagem", "skate" } }, Dance = { Tone = "Noite", Icons = { "mi_dancas", "danca" } }, Settings = { Tone = "Noite", Icons = { "mi_ajustes", "ajustes" } },
		} :: { [string]: { Tone: string?, Color: string?, Icons: { string } } },
	},
	-- a barra das armas (WeaponBar): o cinto do ladrão, só com as que a pessoa tem, cada uma enfiada na alça dela. A escolhida pula do cinto e ganha a
	-- cor dela. TouchPx: o menor tamanho no toque. Belt: a tira, as alças e a costura, em medidas de um lugar de Slot (crescem com ele no toque).
	-- Hang: { giro em graus, lugar X, lugar Y } do desenho da arma guardada, para o cabo dela entrar na alça
	Weapons = {
		Slot = 62, Gap = 6, TouchPx = 45, Radius = 17, FrameScale = 0.0036, Rise = 9, Grow = 1.12, Icon = 1, PickIcon = 1.06,
		KeyH = 24, NameH = 28, NameStay = 1.1, Time = 0.16,
		-- a bolsinha dos decodificadores, no fim do cinto. Wide: a largura com um, dois e três tipos, em lugares de arma. O resto em partes da altura: Art = o
		-- desenho, Out = quanto ele passa do alto, Back e Front = onde começam o couro de trás e o da frente, Num = o número; Hop = o pulinho
		Pouch = { Wide = { 1, 1.6, 2.2 }, Out = 0.12, Back = 0.22, Front = 0.58, Art = 0.88, Num = 0.42, Hop = 0.2 },
		Belt = { H = 20, Foot = 2, Side = 8, Radius = 8, LoopW = 24, LoopH = 25, LoopRadius = 7, StitchW = 10, StitchH = 2.6, Line = 3, Color = "#8B4F2C", Loop = "#B46A38", Stitch = "#FFD98A" },
		Hang = {
			Soco = { -46, 0.5, 0.4 }, Chinelo = { -20, 0.47, 0.4 }, TacoMadeira = { -36, 0.5, 0.4 }, PeDeCabra = { -28, 0.53, 0.4 },
			Estilingue = { -2, 0.54, 0.4 }, TacoAluminio = { -34, 0.5, 0.4 }, Pistola = { -10, 0.68, 0.36 },
			LancaRede = { -10, 0.56, 0.36 }, EscopetaEspuma = { -10, 0.56, 0.36 }, BazucaGrana = { -10, 0.56, 0.36 },
		} :: { [string]: { number } },
		Gem = 13, -- a fivela da alça: a pedra do minério da arma, em medidas de um lugar de Slot
	},
	-- o recado do canto de cima à direita, sem placa: uma linha só (o evento que chega ou, dentro de uma zona, o que ainda tem nas lojas dela)
	Stock = { W = 344, LineH = 34, TextH = 26, TimeW = 62, IconGap = 5, Dot = 14, DotGap = 6, ShutW = 84, Gap = 14, Margin = 10 },
	-- o botão redondo de atacar do celular, com a arma da mão: em cima do pulo do Roblox, que é pequeno na tela de até Escape.SmallScreen px no lado
	-- menor (Small) e grande no tablet (Big). Px, Right e Bottom em pixels da tela; Size é a medida do desenho dele
	Attack = { Size = 92, Icon = 0.8, NameH = 24, Small = { Px = 86, Right = 28, Bottom = 200 }, Big = { Px = 116, Right = 52, Bottom = 224 }, Tall = 4 }, -- Tall: com o celular em pé ele sobe isto (px), para não encostar na bolsinha
	-- os botões da fuga (EscapeBar): no PC, no canto de baixo à direita. No toque, o recuo da direita e o de baixo, em pixels: TouchSmall entre o pulo
	-- e o de atacar; TouchTall (celular em pé) em cima do de atacar, um em cima do outro; TouchBig (tablet) do lado esquerdo do de atacar
	Escape = { Size = 76, Gap = 6, Right = 20, Bottom = 24, TouchMul = 1.3, SmallScreen = 500, TouchSmall = { 28, 130 }, TouchTall = { 28, 296 }, TouchBig = { 184, 236 }, CountW = 44, CountH = 28, KeySize = 26 },
	-- o botão dos lugares (Assaltar, Pegar, Esconder...; PromptUI): redondo e solto, com o verbo e o nome do lugar do lado
	Prompt = {
		DisplayOrder = 4, DockOrder = 27, -- em cima da tela do jogo (0); preso embaixo, em cima das faixas da cena (25)
		Size = 62, TouchPx = 48, -- o botão; no toque ele cresce até ter TouchPx na tela (no celular a escala é 0,55)
		Verb = 30, Place = 22, MaxText = 330, Gap = 9, Margin = 10,
		DockGap = 12, Stiff = 190, Damp = 22, -- preso embaixo: a folga até a faixa preta e a mola que leva e traz
		After = 0.7, -- encheu a volta: o botão estoura e some; se o lugar ainda valer, volta depois deste tempo
		Burst = 0.32,
		Words = 2, Keep = 0.85, -- no toque o Roblox mostra vários de uma vez: só os Words mais perto têm texto (Keep: a folga de quem já tem)
		-- a cor por ação (o ActionKey do prompt); o que não está aqui é azul
		Colors = {
			PROMPT_ROB = "Red", PROMPT_STEAL = "Red", PROMPT_MUSEUM = "Red", PROMPT_GRAB = "Orange", PROMPT_PICKUP = "Orange", PROMPT_COLLECT = "Green",
			PROMPT_SHOP = "Purple", PROMPT_DECODER = "Purple", PROMPT_HACK = "Purple", HIDE_PROMPT = "Teal", SEWER_PROMPT = "Teal", NATAL_PROMPT = "Pink", PLAZA_PROMPT = "Pink",
			PROMPT_ENTER = "Green", PROMPT_RAID = "Red", PROMPT_LEAVE = "Teal",
		},
	},
	-- o aviso curto do alto (o ClientMain; a conta é o HudLayout.Toast). Quem cabe na caixa de sempre (Width x Height) com a letra em Letter fica nela; o comprido
	-- ganha uma segunda linha (Tall) e 1 s a mais a cada Slow letras. Só uma lista de prêmios, que não tem tamanho certo, alarga a caixa, até Wide. Pad = as duas
	-- beiradas de lado. Letters = o máximo de letras de um texto dele (o toast_spec cobra)
	Toast = { Duration = 2.5, Max = 4, Width = 440, Height = 44, Gap = 6, Fade = 0.4, Margin = 8, Wide = 640, Tall = 70, Pad = 36, Letter = 22, Slow = 20, Letters = 60 },
	-- Painéis: tamanhos em pixels de referência (1280 x 720). A janela usa até MaxHeightFrac da altura e MaxWidthFrac da largura, e desce Low do meio da tela,
	-- porque o desenho sai por cima da faixa: no celular deitado sobram 8 pontos de tela em cima e embaixo, contando o desenho
	Panel = {
		DisplayOrder = 10, -- ScreenGui dos painéis (acima do HUD, que é 0)
		ToastDisplayOrder = 20, -- avisos ficam acima dos painéis
		PendingOpenWindow = 5, -- pedido de abrir antes do primeiro State vale por tantos segundos
		ScrimOpacity = 0.35, -- quanto a tela escurece atrás do painel
		MaxHeightFrac = 0.91, MaxWidthFrac = 0.96, Low = 7,
		Radius = 20,
		CloseSize = 50,
		ScrollBar = 6,
		CheckEvery = 0.3, -- de quanto em quanto tempo confere se o jogador saiu do terreno / se afastou do balcão (s)
		-- MINHA BASE: a janela é a casa. Embaixo da faixa, as telhas (toy_telhado) e a chaminé; no pé, o muro de tijolo com o cofre e a grama (toy_grama), que
		-- passam um pouco da janela. Top: onde começa o miolo, embaixo das telhas; Foot: quanto o muro ocupa dele; Low: desce mais que as outras, para a chaminé.
		-- Chimney: Show = quantas linhas do desenho aparecem em cima da faixa; Clear = os pontos de tela que sobram em cima dela
		Base = {
			W = 1040, H = 596, TallH = 1104, Low = 11, NarrowW = 800, Gap = 12, Top = 38, Foot = 108, StatsH = 58,
			-- o cartão grande (o que sobra da escada e da coluna da direita): a base de hoje (Now) e, maior, a do próximo nível (Next), cada uma em cima da placa
			-- dela; do lado (Side), as novidades (ChipH) e o preço (ButtonH). Em pé (mais estreita que NarrowW), as duas crescem Grow e o resto vai para baixo
			Now = { W = 168, Pic = 130, PlateH = 60 }, Next = { W = 268, Pic = 188, PlateH = 46 }, Arrow = 56, Side = 372, ChipH = 58, ButtonH = 82, Grow = 1.28,
			-- a escada dos 30 níveis: StairsH = a altura da faixa; Step = a altura do primeiro degrau e a do último; Split = de um minério para o outro
			StairsH = 94, Step = { 14, 53 }, Split = 8, Marker = 42, Lock = 30,
			Rail = 102, RailTall = 92, -- a coluna da direita (o fôlego e os álbuns); em pé vira uma fileira desta altura
			-- a folha com os retratos dos 30 níveis (AssetIds.toy_niveis): Cell = o lado de cada quadro; Cols = quantos por linha. Do 1 ao 30, da esquerda para a direita
			Levels = { Cell = 170, Cols = 6 },
			Tiles = { Y = 2, H = 100, Cut = 92, Over = 5 }, Chimney = { X = 0.74, Rect = { 780, 0, 110, 88 }, Show = 64, Min = 0.3, Max = 0.62, Clear = 8 }, Stamp = { X = 150, Y = 40 }, Lawn = { H = 138, Over = 14, Drop = 14 },
		},
		-- FERRO-VELHO (JunkShop): a parede de peças, o balcão da escolhida e as quatro abas no pé. No celular a escala é 0,55: texto com 22 ou mais aqui
		-- dá 12 px na tela
		Shop = {
			W = 1040, H = 590, TallH = 1190, NarrowW = 800, -- H: com as rodas embaixo, sobram 8 pontos de tela no celular; TallH: em pé; mais estreito que NarrowW, o balcão vai para cima da parede
			TabH = 58, TabTall = 84, TabIcon = 54, TabGap = 12, TabAir = 26, Gap = 18, Sink = 8, CellGap = 14, -- Sink: quanto as abas descem na margem do pé; TabAir: a folga da etiqueta
			CardW = 316, CardTall = 356, BuyH = 62, BarStep = 30, TubeH = 25, -- o balcão
			ChipH = 44, -- a carteira e as Peças, na faixa
			Magnet = { W = 118, H = 30, Y = 34 }, -- o ímã do guindaste: o meio dele fica em Y
			Wheel = 54, WheelX = 142, WheelUp = 10, -- as rodas do ônibus, no pé da janela
			-- cada desenho por dentro, em partes da altura dele: onde começa, onde acaba, onde a corda pega e onde o ímã pega (sem o quarto número: no começo)
			Fit = {
				Soco = { 0.16, 0.84, 0.24, 0.22 }, Chinelo = { 0.09, 0.91, 0.25 }, Estilingue = { 0.04, 0.96, 0.22 }, Pistola = { 0.09, 0.91, 0.18 }, LancaRede = { 0.14, 0.86, 0.3 }, EscopetaEspuma = { 0.14, 0.86, 0.3 }, BazucaGrana = { 0.14, 0.86, 0.3 }, Ferro = { 0.25, 0.75, 0.31 }, Aco = { 0.25, 0.75, 0.3 },
				Blindado = { 0.26, 0.74, 0.35, 0.3 }, Comum = { 0.04, 0.96, 0.19 }, Raro = { 0.04, 0.96, 0.27 }, Epico = { 0.04, 0.96, 0.08 }, Smoke = { 0.03, 0.97, 0.23 }, Banana = { 0.2, 0.81, 0.22 },
				Skate = { 0.24, 0.76, 0.38, 0.32 }, Other = { 0.04, 0.96, 0.33 },
			},
			TagW = 112, TagH = 42, TagText = 25, Sway = 13, -- a etiqueta do preço; Sway: quantos graus a peça balança
			CardColors = { -- a cor de cada peça (o cartão da entrega usa)
				Soco = "#FF9A2E", Chinelo = "#19C7EA", TacoMadeira = "#C5DF1E", PeDeCabra = "#2F8DF0", Estilingue = "#A06BE8", TacoAluminio = "#F04A92", Pistola = "#FF6A5A",
				LancaRede = "#1CC2A0", EscopetaEspuma = "#6FB4FF", BazucaGrana = "#35B957",
				Ferro = "#8FA3C8", Aco = "#3A78FF", Blindado = "#FFB020", Comum = "#35D97C", Raro = "#3A78FF", Epico = "#A06BE8",
				Smoke = "#8E7BFF", Banana = "#19C7EA", Skate = "#FF6A5A",
			},
			DoorFirst = 0.9, DoorNext = 0.2, -- a porta de aço: na primeira vez da sessão bate e sobe; depois sobe direto
			Drop = 0.3, Bars = 0.35, Stamp = 1.3, -- a arma cai no cartão; as barras correm; o carimbo fica
			Spin = 0.7, -- a arma gira sozinha (radianos por segundo)
			LookSize = 62, LookGap = 8, LookTop = 14, -- as bolinhas dos visuais raros, do lado da arma
			Gem = { Big = 54, Small = 26, Peep = 1.8 }, -- a escada dos minérios: o próximo e os outros; Peep = quanto dura a espiada num deles (s)
		},
		TabTween = 0.25,
	},
	-- a LOJA de Robux: a barraca com toldo. Com uma página só, as cartelas ficam lado a lado (em pé, duas por linha). Com duas (Big*), as abas na faixa, a
	-- cartela grande atravessada (Banner) e as outras embaixo dela, na mesma linha. A escolha: o palco com o boneco e a lista
	Store = {
		W = 900, H = 600, TallH = 900, BigW = 1040, BigH = 650, BigTallH = 1130, NarrowW = 800, Gap = 14, Spin = 0.9,
		-- o toldo pendurado na faixa (a imagem toy_toldo, só as listras: Cut = quantas linhas do pé dela): Y e H na janela; Top: onde começa o miolo, embaixo dele
		Awning = { Y = 2, H = 104, Cut = 96, Over = 5, Shade = 30 }, Top = 37, NoteH = 24, NoteLow = 10, -- NoteLow: quanto o aviso do pé desce na margem
		TabW = 196, TabH = 48, TabX = 46, TabTall = 54, -- as duas abas ficam na faixa, até TabX da ponta do miolo; com o celular em pé, embaixo do toldo
		-- a cartela grande atravessa a janela: a figura, o que é e o preço do lado (BuyW x BuyH). Em pé (BannerTall) o preço desce
		Banner = { H = 160, Tall = 262, Pic = 250, PicTall = 226, Title = 46, BuyW = 262, BuyH = 76, BuyTall = 66 },
		CardH = 318, SmallH = 262, SmallTallH = 300, ButtonH = 56, Words = 52, WordsThin = 76, ThinW = 214, Pill = 30, -- Words: a altura do que ela dá (ThinW: mais estreita que isto, três linhas); Pill: por quanto tempo
		StageW = 330, StageTall = 330, TileH = 128, RowH = 128, TagW = 108, TagH = 40, -- a lista: a altura de cada uma (duas por linha; uma por linha) e a plaquinha do preço
		SwapEvery = 1.6, LookEvery = 3.2, -- no cartão, o skate troca de estilo a cada tantos s; o boneco, de roupa, dança ou rastro
		Tones = { -- o tom de cada cartela (Kit.Tones): nenhum repete na mesma página
			Kit = "Lendario", Money = "Dinheiro", Train = "Raro", Turbo = "Epico", Party = "Evento", Vip = "Epico", Skate = "Lendario", Outfits = "Evento", Dances = "Raro", Trails = "Dinheiro", Private = "Comum",
		},
		Plates = { -- a cor de cada coisa fora da loja (a oferta e a roda de danças)
			Vip = "#8A4BFF", Skate = "#2FA8FF", Party = "#FF8A1F", Private = "#35B862", Kit = "#FF4F7B", Money = "#1FA85A", Train = "#2F7BFF", Turbo = "#FF7A1F",
			Outfits = "#E0457B", Dances = "#8A4BFF", Trails = "#13A7A0",
		},
	},
	-- a roda de danças: o tamanho dela com o cabeçalho (HeadW x HeadH, que entra Tuck no guarda-sol), a borda (Rim) com as lampadinhas, cada rodinha (Side;
	-- com sete ou mais, Small), a do meio (Mid) e a que distância do meio elas ficam (Radius; Wide, com sete ou mais). Doll: o quanto o boneco enche o quadro
	Dance = { Color = "#E0457B", Size = 628, HeadW = 430, HeadH = 66, Tuck = 34, Rim = 22, Bulbs = 28, Side = 150, Small = 136, Mid = 190, Radius = 200, Wide = 212, Lip = 7, NameW = 196, NameH = 30, Doll = 1.12 },
	-- o cartão pequeno do lado: a oferta na hora certa e o "Provando" (StoreOffer; o lugar, OfferRules.Spot). Y: a altura do meio dele na tela; no
	-- celular deitado, Body é a metade do boneco (o meio da tela é dele) e Gap a folga até os botões do alto
	Offer = { W = 340, H = 236, TryH = 190, Y = 0.43, Margin = 26, Body = 62, Gap = 5, Pic = 118, CallH = 36, ButtonH = 56, Close = 84, Cross = 46, HideW = 250, HideH = 40, HideY = 16 },
	-- painel de Ajustes (5 linhas: gráficos, som, setas, movimento e convites; embaixo, o botão da opinião). Sem os convites a janela encolhe uma linha.
	-- Com o celular em pé (mais estreito que NarrowW) cada linha tem RowTall: a explicação cabe em duas. Turn: quantos graus a engrenagem da faixa gira a
	-- cada chave (ela tem oito dentes)
	Settings = { W = 860, H = 616, NarrowW = 760, RowTall = 118, RowH = 80, RowGap = 11, Icon = 86, SwitchW = 132, SwitchH = 56, ButtonH = 63, Turn = 45 },
	-- os GOLPES (PhonePanel): o mapa da avenida no alto e, embaixo, os cartões da zona escolhida. Zones: a praça e cada zona: a cor do alto e a do pé do
	-- bloco do mapa e a dos cartões dela. Map: H = a altura (TallH, em pé), Road = a pista, Icon = o desenho de cada loja, Face = a cara
	-- da pessoa, NameH = a faixa do nome (só com bloco de NameFrom para cima), PlazaFrom = o X do mundo em que a praça começa. WideFrom: cartão desta
	-- largura para cima tem a foto do lado; CardLow: em pé, mais baixo que isto e eles ficam dois por linha; WantH: a faixa da arma que falta
	Phone = {
		W = 1120, H = 640, TallH = 1180, Gap = 14, Tick = 0.5, LineH = 38, CardMax = 640, CardTallH = 420, CardLow = 220, WideFrom = 440, NameH = 31, PrizeH = 42, ActH = 54, WantH = 54,
		Map = { H = 184, TallH = 184, Road = 30, Icon = 58, Face = 44, NameH = 30, NameFrom = 110, PlazaFrom = -200 },
		Zones = {
			{ "#93A6CC", "#5C6E98", "#7F94C2" }, { "#8BD96A", "#3F9A48", "#5DC24F" }, { "#4BDCD4", "#1690A8", "#25BCC6" }, { "#FFB765", "#D8692B", "#FF8F33" }, { "#BD7BFF", "#6B31D1", "#9A52F7" },
			{ "#FFD75E", "#D6922A", "#FFBE33" }, { "#86A0DA", "#3F5494", "#5F7ED0" }, { "#D6E6FF", "#7FA0D0", "#8FB6EA" }, { "#FF8A5C", "#9C2F2F", "#E8573C" },
		} :: { { string } },
	},
	-- o visual da máquina de dinheiro (MintPanel): a escolhida grande (StageW; em pé, StageTall de altura) em cima da esteira (BeltH) com as notas (NoteW; uma volta em
	-- BeltTime s), as que abrem pelo nível e a prateleira das entregas, com a barra (CountH). Cell: o quadrado de cada uma na toy_maquinas
	Mint = { W = 980, H = 602, TallH = 1120, NarrowW = 800, Cell = 256, Cols = 5, StageW = 322, StageTall = 440, StageMost = 660, Gap = 10, ButtonH = 66, BeltH = 58, NoteW = 74, BeltTime = 2.6, CountH = 34 },
	-- a coleção (ShelfPanel): uma prateleira por loja, com o retrato da loja na ponta. Cell e Cols: os quadros da toy_trofeus; Board: a faixa de cada zona nas toy_prateleira_*
	Shelf = { W = 900, H = 580, TallH = 1140, NarrowW = 800, Cell = 146, Cols = 7, Board = { 1024, 202 }, BoardEdge = 20, Top = 18, TabH = 58, Gap = 8, FootH = 46, FootTall = 84, Tag = 30, TagTall = 50, LetterW = 13, CardStep = 0.035 },
	-- a ficha limpa (RebirthPanel): deitada, a pasta (File de largura) de um lado e, do outro, o que ganha (o que sobra), as duas turmas (List: o que vai e o
	-- que fica, em Cols colunas) e o pé (Foot); em pé, tudo em fila. Photo: a foto; Stamp e Tool: o carimbo na folha e no botão; Chip: o
	-- cartãozinho do que falta; Grow: quanto cresce cada peça de ouro (as duas largas e baixas pareciam pequenas)
	Rebirth = {
		W = 1120, H = 640, TallH = 1050, NarrowW = 800, Cell = 256, Gap = 12, File = 366, FileTall = 312, Photo = { 262, 291 }, PhotoTall = { 254, 282 }, Lines = 9, Flap = 40,
		Slot = 58, Stamp = 112, Mark = 300, Tool = 132, Slip = { 600, 260 }, List = 220, Head = 30, Icon = 58, Cols = 3, Foot = 98, FootTall = 164, Chip = 56, Grow = { 1, 1.32, 1.32, 1, 1 }, Step = 0.05,
	},
	-- GUARDAS DA CASA (GuardPanel): um cartão para o cachorro e outro para o segurança; em pé, um em cima do outro. HeadH: a faixa do lugar e das bolinhas;
	-- FootH e FootShort: do nome até o pé, com o próximo e sem ele; ArtFrac: quanto da largura o desenho pega; Colors: a cor do cartão com cada um; NameColors: os botões da lista de nomes
	Guards = {
		W = 980, H = 640, TallH = 1180, NarrowW = 800, Gap = 14, Pad = 8, Steps = 4, PickTop = 6,
		-- o cartão: em cima, a cena (o que sobra de FootH, ou de FootShort quando não há próximo): a casa, com o telhado RoofUp acima dela e passando RoofOut
		-- da largura; quem mora nela (Art: quantas vezes a largura da casa); e a coluna das estrelas e da força (Column: o menos que ela tem). Pickets: as tábuas da cerca, na janela mais larga
		FootH = 154, FootShort = 118, RoofUp = 26, RoofOut = 0.12, Art = 0.96, Column = 152, Pickets = 20, RopeW = 118, TagW = 156, TagH = 36, Star = 30, TubeW = 160, TubeH = 23, BarStep = 58,
		Next = 98, ButtonH = 62, PenW = 170, PenH = 46,
		-- os visuais raros: o botão no pé dos cartões (com o celular em pé, embaixo do placar) e a galeria: Bar, a faixa do voltar e dos biscoitos; o
		-- primeiro cartão é o de sempre. LookOver: quanto o bicho desce por trás do nome (ele é que tem de ser grande). LookColors: a cor de cada cartão
		LooksW = 346, LooksH = 56, ScoreH = 50, Bar = 66, BackW = 178, JarW = 158, LookCols = 3, LookTall = 2, LookButton = 50, LookName = 28, LookOver = 32,
		LookColors = { "#8E9BFF", "#4CC8F0", "#FFC24A", "#FF6A4D", "#C27BFF", "#4B3BB8" },
		Colors = {
			Dog = { "#4CC8F0", "#FF7A5C", "#FFB52E", "#5B7CFF", "#9A4DFF" },
			Guard = { "#8E9BFF", "#FF7FB8", "#38BFA7", "#FF8F3F", "#E2485A" },
		},
		NameColors = { "#4CC8F0", "#FF7A5C", "#35C27A", "#9A6BFF", "#FF7FB8" },
	},
	-- PRESENTES (GiftPanel): o balcão do pombo-correio, com um cartão por presente: seis por fileira, três com o celular em pé. Tones: a cor de cada um, que
	-- esquenta com o tempo (o último é dourado). Foot: quanto o tempo, a barra ou o PEGAR ocupam no pé (no cartão de 150 de largura); Drop: quanto eles passam
	-- do cartão; Art: a embalagem, em partes da largura; Hop e HopTime: o pulinho da que está pronta; Bird: o pombo pousado na faixa
	Gifts = {
		W = 1040, H = 600, TallH = 1210, NarrowW = 800, Cols = 6, TallCols = 3, Gap = 12, FootH = 84, FootGap = 12, Art = 0.9, Foot = 42, Drop = 12, Mark = 27, Chip = 34, ChipText = 27,
		Hop = 11, HopTime = 0.36, GoW = 128, GoH = 56, Face = 84, Bird = { Size = 92, X = 176, Y = 64, Drop = 46 },
		Tones = { "Comum", "Comum", "Dinheiro", "Dinheiro", "Raro", "Raro", "Epico", "Epico", "Evento", "Evento", "Lendario", "Lendario" },
	},
	-- painel de Opinião: o ladrãozinho que pergunta, a prateleira das estrelas, o bilhete pautado (Line: a distância das linhas, a da letra) e o Enviar
	Feedback = { W = 780, H = 616, Face = 164, BalloonH = 112, StarSize = 112, StarGap = 12, StarZoom = 1.6, ShelfH = 124, BoxH = 156, Line = 32, Text = 26, Tape = 168, ButtonW = 330, ButtonH = 66 },
	-- celular: todo botão (painéis, abas, X, Base, Ajustes) pega o toque numa área de pelo menos MinPx px na tela,
	-- já com o UIScale (a área invisível cresce em volta do botão; o desenho não muda)
	Touch = { MinPx = 45 }, -- 44 e 1 de folga para o arredondamento do UIScale
}

-- O ÁLBUM DE FIGURINHAS na tela (ShelfPanel) e a cena de colar (AlbumFX). Medidas no desenho de 1280 x 720; no celular em pé (janela mais
-- estreita que NarrowW) a coluna da loja vai para cima das figurinhas
Config.UI.Album = {
	W = 1080, H = 624, TallH = 1240, NarrowW = 800, Gap = 10, Between = 14, -- Between = o espaço entre as figurinhas (e entre as páginas, na capa)
	Side = 284, SideTall = 250, Spine = 28, Rings = 7, -- a coluna da loja (ou da capa) e as argolas que seguram as páginas
	Photo = 150, PhotoMin = 104, WaitH = 338, Tube = 38, Nav = 66, Take = 68, Foot = 84, FootTall = 148, GoW = 196, -- a foto da loja (PhotoMin e WaitH: o menor que ela fica, e o que a coluna precisa embaixo dela com o PEGAR), a barra, os botões de virar a página, o PEGAR, o "onde achar" e o botão da rota
	Cols = 4, ColsTall = 3, -- as páginas na capa
	Sticker = { Max = { 236, 300 }, Edge = 7, NameH = 38, NameFrom = 150, Letter = 28, Tilt = 0.7 }, -- a figurinha: a borda branca e a faixa do nome (só de NameFrom de altura para cima)
	Tag = 36, Fan = { 122, 150 }, -- "TEM AGORA"; as três melhores da pessoa, abertas em leque na capa
	Paper = { "#33407C", "#222B5B" }, Card = "#FFFCF2", Hole = "#4F5D9E", Shade = "#0B1030", -- a folha da página; o papel da figurinha; o lugar vazio e a sombra do que falta
	Cover = "#8A4BFF", CoverLine = "#FFD23E", -- a capa e o fio dourado dela
	Zones = { "#52B85A", "#1FBFC4", "#F2873A", "#9A5BFF", "#E9A92B", "#4F8FD6" }, -- a cor da coluna da loja, por zona
	Tick = 0.5, -- de quanto em quanto tempo a tela olha a vitrine da loja (s)
	-- a cena de colar (AlbumFX): a folha W x H que entra pela beirada da tela com a figurinha (Card). Wait = depois da entrega; Time = até estar
	-- colada; Hold = parada; Out = saindo; Late = com a tela ocupada, espera até isto e deixa para lá (s). Edge = longe da quina, em px, no celular deitado
	Paste = { W = 280, H = 136, Card = { 88, 106 }, Edge = 6, Margin = 14, Gap = 12, Wait = 0.35, Time = 0.6, Hold = 1.7, Out = 0.2, Late = 12, DisplayOrder = 8 },
	-- a festa da página fechada: o cartão na coluna dos avisos. Life = sai sozinho (o prêmio continua no álbum); Late = quanto espera a vez (s)
	Party = { W = 640, H = 244, Card = { 88, 106 }, Life = 9, Late = 120, Confetti = 60 },
}

-- Sons (rbxassetid://...; vazio = mudo). A chave é o nome do efeito (Remotes.Effect) ou do aviso.
Config.Sounds = {
	Siren = "rbxassetid://140694062151992", Pistons = "rbxassetid://103117453857262", Decoder = "rbxassetid://96225184237614", Dizzy = "rbxassetid://111057490981056", Shout = "", Throw = "rbxassetid://71119541246910", Tracer = "rbxassetid://106223342647364", CameraSpot = "", Laser = "", CashRain = "", BagGlow = "",
	Alarm = "", -- faixa vermelha de invasão
	HomeHorn = "rbxassetid://90245103123541", HomeLow = "rbxassetid://94132502738456", -- estão roubando a casa (Config.HomeAlarm): a buzina em dois tons com o sino e o latido, e o toque baixo de depois (art/sons/alarme; o alarme.py --ligar põe os IDs). Vazias até subirem
	Boing = "rbxassetid://128157788139289", -- o trampolim (Task 23: o som_boing do Shared/AssetIds, art/sons/boing.ogg)
	Hit_Soco = "rbxassetid://116969760560313", Hit_Chinelo = "rbxassetid://119943431379144", Hit_TacoMadeira = "rbxassetid://97566013570401", Hit_PeDeCabra = "rbxassetid://97242291361451", Hit_Estilingue = "rbxassetid://96236470669787", Hit_TacoAluminio = "rbxassetid://84974162668290", Hit_Pistola = "rbxassetid://121982664104108",
	-- as três de zoeira usam sons que já existem: o tapa do chinelo, a nuvem de fumaça e as notas (o Config.FX.Guns diz como toca cada tiro)
	Hit_LancaRede = "rbxassetid://119943431379144", Hit_EscopetaEspuma = "rbxassetid://75625815989293", Hit_BazucaGrana = "rbxassetid://126496325592583", Hit_Guard = "rbxassetid://129295823190915",
	-- os da fuga (F-7). Estes, os Hit_*, Throw, Tracer, Dizzy, Decoder e Pistons têm o .ogg em art/sons/golpes: depois de enviar, o
	-- golpes.py --ligar põe aqui os som_golpe_<nome> do Shared/AssetIds
	Whistle = "rbxassetid://121851081977979", Heart = "rbxassetid://107852325422895", -- a polícia: o apito do bote e o coração de quem é perseguido (golpes/apito.ogg e golpes/coracao.ogg)
	Smoke = "rbxassetid://75625815989293", Slip = "rbxassetid://126886877050168", Skate = "rbxassetid://82720858566083", HideIn = "rbxassetid://119808900733963", SewerIn = "rbxassetid://85499368946093", Escaped = "rbxassetid://138707115717794",
	-- os guardas da casa (latido, rosnado, mordida... de art/sons/golpes): vazias até os sons subirem
	DogBark = "rbxassetid://83452706595427", DogGrowl = "rbxassetid://122021958023005", DogBite = "rbxassetid://72109559322944", DogWhine = "rbxassetid://117665646821958", DogPant = "rbxassetid://84426295634038", DogBox = "rbxassetid://71548356857363", DogKnock = "rbxassetid://75333774324173", DogOpen = "rbxassetid://136109956165292", TossFly = "rbxassetid://94531071630150", TossDust = "rbxassetid://109587127027883",
	-- o visual raro do cachorro (Shared/DogChange): abocanha o biscoito de ouro, sobe girando e nasce o novo (fera_*.ogg de art/sons/golpes). Vazias até subirem
	FeraCroc = "rbxassetid://95128224611576", FeraSobe = "rbxassetid://74750073274883", FeraNasce = "rbxassetid://104107436485279",
	-- a entrega dos presentes (GiftScene): as asas do pombo, o "pru" dele, a tampa e o prêmio (art/sons/entrega; o entrega.py --ligar põe os IDs): vazias até subirem
	GiftAsas = "rbxassetid://73968904418843", GiftPru = "rbxassetid://112097884485398", GiftPum = "rbxassetid://93807580075733", GiftPremio = "rbxassetid://73705588562007",
	-- a arma rara aparecendo (Shared/RareActs): o malote tremendo, a boca abrindo e a graça de cada uma, na ordem das figurinhas (art/sons/raras; o raras.py --ligar põe os IDs): vazias até subirem
	RareShake = "rbxassetid://99663685535606", RareOpen = "rbxassetid://118909966558913", RareAct1 = "rbxassetid://127797252584507", RareAct2 = "rbxassetid://131948339531417", RareAct3 = "rbxassetid://70879527071761", RareAct4 = "rbxassetid://91624176294896", RareAct5 = "rbxassetid://134701524508426", RareAct6 = "rbxassetid://106564413511900", RareAct7 = "rbxassetid://113764699633868", RareAct8 = "rbxassetid://120519341411106",
	-- o vidro das vitrines (RobItemsBig; os vidro_*.ogg de art/sons/golpes, que o golpes.py --ligar põe aqui depois de enviar)
	Letter = "rbxassetid://90883554771419", Flight = "rbxassetid://78638503329204", -- a entrada: uma letra do letreiro acendendo (a tela de carregamento) e o voo da câmera pela avenida (letra.ogg e voo.ogg)
	Glass_Crack = "rbxassetid://103039693414827", Glass_Break = "rbxassetid://78174410858757", Glass_Cut = "rbxassetid://85035037193188", Glass_Pop = "rbxassetid://83142717892418",
	-- sons do roubo, do saque, do alarme e do nível (parte D, Task 10: os som_fx_<nome> do Shared/AssetIds, art/sons/fx; a Siren acima
	-- é a sirene, e a Siren e a Treadmill são laços de 5 s, o resto toca uma vez). A Treadmill é o motor da FURADEIRA do Banco (CofraoWorld):
	-- a esteira não faz barulho (pedido do dono, 27/12)
	Tchaching = "rbxassetid://89718743243782", Gaveta = "rbxassetid://84692818040006", Notas = "rbxassetid://126496325592583", Heist = "rbxassetid://105192173994003",
	Grab_Comum = "rbxassetid://135391064115357", Grab_Raro = "rbxassetid://88212677437495", Grab_Epico = "rbxassetid://92942381597645", Grab_Lendario = "rbxassetid://93428287221913",
	Legendary = "rbxassetid://91720051514286", Treadmill = "rbxassetid://97207150156859", LevelUp = "rbxassetid://95098642950056", ShopClosed = "rbxassetid://127208850853914",
	-- sons das telas (UISound; os som_ui_<nome> do Shared/AssetIds, art/sons/ui); "" = mudo. UiBuy usa o tchaching que já existe
	UiPress = "rbxassetid://83752206706472", UiOpen = "rbxassetid://112234513704092", UiClose = "rbxassetid://123706945403753", UiTab = "rbxassetid://76076599610551",
	UiEquip = "rbxassetid://103782078864931", UiBuy = "rbxassetid://89718743243782", UiDeny = "rbxassetid://99662041784334", ShutterUp = "rbxassetid://74861613838818",
	UiVolume = 0.35, -- som de botão é baixo: toca o tempo todo
	Volume = 0.8,
	LoopVolume = 0.35, -- os laços longos (sirene, furadeira do Banco) tocam mais baixo que os sons de uma vez: duram minutos
	LegendaryGap = 2, -- o som do Lendário toca no máximo uma vez a cada tantos segundos (várias lojas na mesma rodada)
	MaxDistance = 90, -- o som some com a distância (studs)
	-- os três ladrões rivais (art/sons/rivais; o rivais.py --ligar põe os IDs): a risada de cada um, na ordem do Config.RivalLook.People, o "úi!" de quem levou uma, o
	-- tombo (o PUM cai em 0,42 s do Fall), a nuvem da Dona Fumaça e os dois pés na ponta (plim... plim, 0,24 s entre um e o outro). Vazias até os sons subirem
	RivalRi1 = "rbxassetid://82181104305606", RivalRi2 = "rbxassetid://112609625059386", RivalRi3 = "rbxassetid://84443584434137", RivalUi = "rbxassetid://71562016411727", RivalCai = "rbxassetid://76111976925809", RivalFumaca = "rbxassetid://128172327519347", RivalPassos = "rbxassetid://130545508358614", RivalTampa = "rbxassetid://103157359012915", RivalRolha = "rbxassetid://103903466118979",
	CrownFly = "rbxassetid://75829330864585", CrownLand = "rbxassetid://121273768442566", -- a disputa (art/sons/disputa.py), vazios até subirem: a coroa voa de um telhado ao outro, e pousa
	-- o gatinho da máquina: morde, mia, a mola estica (segurando o ARRANCAR), pula da caixinha, corre até o bueiro, e a primeira nota que chega
	TapBite = "rbxassetid://93155197660082", TapMeow = "rbxassetid://110285495619918", TapWind = "rbxassetid://95992485762103", TapCut = "rbxassetid://124259109646193", TapRun = "rbxassetid://114130313124045", TapArrive = "rbxassetid://126129957935012",
	ShoeFly = "rbxassetid://84770402806887", ShoeLand = "rbxassetid://102339942019288", -- o tênis de ouro voa de uma esteira à outra, e pousa
}

-- Som de fundo de cada lugar (StarterPlayerScripts/Ambience, Task 23): um laço por zona, só na tela de cada jogador. Zones é pelo
-- NÚMERO da zona (o do ZoneLight.Current(): 0 = praça, depois a ordem do Config.Zones: 1 Bairro, 2 Praia, 3 Deserto, 4 Cidade Neon,
-- 5 Bairro Nobre, 6 Centro Financeiro, com a rua e a buzina de longe do Bairro) e dá a chave som_<nome> do Shared/AssetIds (os arquivos de
-- avenida/art/sons, feitos pelo make.py de lá). Zona
-- sem entrada (as que estão em obra) ou som ainda sem ID = silêncio. Volume (0 a 1) baixo de propósito, embaixo dos efeitos
-- (Config.Sounds.Volume); Fade = a troca de um som para o outro (s), e o botão "Som de fundo" dos Ajustes (atributo AmbienceOff do
-- jogador) desce a 0 e volta no mesmo tempo. Os números ficam escritos ([1] = ...) para a tabela não misturar lista e dicionário.
Config.Ambience = { Volume = 0.35, Fade = 2, Zones = { [0] = "som_praca", [1] = "som_bairro", [2] = "som_praia", [3] = "som_deserto", [4] = "som_neon", [5] = "som_nobre", [6] = "som_bairro" } }

-- Efeitos na tela (Remotes.Effect). Cores em {r, g, b}.
Config.FX = {
	ShakeRange = 30, -- tremida pequena só se o efeito for tão perto do jogador (studs)
	ShakeTime = 0.25,
	Shake = { Default = 0.25, BackDoor = 0, Laser = 0, CameraSpot = 0, BagGlow = 0, Shout = 0, Throw = 0, Decoder = 0.12, Siren = 0.15, Pistons = 0.4, Heist = 0, Home = 0, Hit_Soco = 0.32, Hit_TacoAluminio = 0.5, Hit_Pistola = 0.35, Hit_LancaRede = 0.2, Hit_EscopetaEspuma = 0.35, Hit_BazucaGrana = 0.55, Bounce = 0, Flip = 0,
		Tchaching = 0, Gaveta = 0, Notas = 0, -- os do segurar E (RobberyFX, Task 8) tocam 4 vezes por segurar: sem tremer
		Swing = 0 }, -- o golpe de cada ataque (só a animação do corpo)
	Folder = "AvenidaFX", -- pasta local (só na tela) das partes dos efeitos
	VFXEmitCount = 20, -- EmitCount padrão dos emissores de ReplicatedStorage/VFX
	LowPuff = 0.35, -- gráficos baixos: a parte das partículas de cada punhado (FX.Puff) que sai
	VFXMinLife = 1, -- tempo mínimo até apagar o modelo clonado (s)
	-- impacto por arma: cor, tamanho das faíscas, quantidade, velocidade
	Hit = {
		Soco = { Color = { 255, 255, 255 }, Size = 0.6, Count = 8, Speed = 14 },
		Chinelo = { Color = { 255, 170, 70 }, Size = 0.7, Count = 10, Speed = 14 },
		TacoMadeira = { Color = { 190, 140, 80 }, Size = 0.9, Count = 14, Speed = 18 },
		PeDeCabra = { Color = { 190, 200, 215 }, Size = 0.9, Count = 16, Speed = 20 },
		Estilingue = { Color = { 90, 170, 255 }, Size = 0.8, Count = 12, Speed = 22 },
		TacoAluminio = { Color = { 235, 240, 250 }, Size = 1.3, Count = 24, Speed = 26 },
		Pistola = { Color = { 255, 220, 90 }, Size = 0.9, Count = 18, Speed = 30 },
		LancaRede = { Color = { 255, 170, 90 }, Size = 0.7, Count = 10, Speed = 14 },
		EscopetaEspuma = { Color = { 241, 238, 250 }, Size = 1.1, Count = 20, Speed = 16 },
		BazucaGrana = { Color = { 99, 185, 106 }, Size = 1.1, Count = 24, Speed = 20 },
		Guard = { Color = { 255, 90, 90 }, Size = 0.8, Count = 10, Speed = 14 },
	},
	-- o tiro das três de zoeira: a que velocidade a coisa voa (studs/s), o tempo mínimo e o máximo no ar (s) e os sons, dos
	-- que já existem: Shot sai do cano; Land, onde ela chega; Pop, quando a rede solta a pessoa. { nome no Config.Sounds, volume, velocidade }
	Guns = {
		LancaRede = { Speed = 74, Min = 0.12, Max = 0.7, Shot = { { "Throw", 0.7, 0.72 }, { "Boing", 0.22, 1.5 } }, Land = {}, Pop = { { "Boing", 0.3, 1.35 } } },
		EscopetaEspuma = { Speed = 78, Min = 0.09, Max = 0.26, Shot = { { "Smoke", 0.75, 1.5 }, { "Slip", 0.25, 1.4 } }, Land = {} },
		BazucaGrana = { Speed = 92, Min = 0.16, Max = 1.1, Shot = { { "Boing", 0.35, 0.6 }, { "Throw", 0.8, 0.6 } }, Land = { { "Notas", 0.8, 1.1 }, { "Hit_TacoAluminio", 0.22, 0.7 } } },
	},
	HitLife = 0.5,
	GuardReach = 9, -- o soco do segurança: o aviso Hit_Guard só diz onde acertou; bate o mais perto dali, até tantos studs
	-- sirene da loja (o alarme com cara de filme, parte D, Task 9): o farol que gira em cima da peça Alarm (Color, SpinSpeed em
	-- rad/s, a SpotLight com Range/Angle/Brightness e os dois fachos, Beam, de Shaft studs e ShaftWidth de largura na ponta) e
	-- Tint, a cor das luzes da loja enquanto o alarme toca (voltam à cor delas no fim)
	Siren = { Color = { 255, 40, 40 }, SpinSpeed = 6, Range = 45, Angle = 50, Brightness = 5, Shaft = 14, ShaftWidth = 5, Tint = { 255, 45, 45 } },
	-- borda vermelha da tela de quem está dentro de uma loja com alarme (StarterPlayerScripts/ShopAlarmEdge, Task 9): Width = a
	-- grossura (fração do lado menor da tela); Bright e Dim = a transparência no pico e no vale do pulso; Period = um pulso inteiro
	-- (s); com gráficos baixos, LowPeriod (um pulso calmo) e LowBright (mais fraca); Fade = aparecer e sumir (s); Check = de
	-- quanto em quanto tempo a tela confere se o jogador está dentro (s); DisplayOrder abaixo do HUD (0): o HUD fica por cima
	ScreenEdge = { Color = { 255, 30, 30 }, Width = 0.14, Bright = 0.25, Dim = 0.8, Period = 0.9, LowPeriod = 2.4, LowBright = 0.55,
		Fade = 0.35, Check = 0.25, DisplayOrder = -1 },
	Pistons = { Smoke = 14, Sparks = 10 },
	Decoder = { RingSize = 84, RingThickness = 8, Offset = 4.5, Spread = 2.6, SparkRate = 14, Grace = 1 },
	Dizzy = { Stars = 3, Radius = 1.4, Height = 2.6, Speed = 3.2, Size = 26, Color = { 255, 214, 61 }, MaxTime = 60 }, -- MaxTime: teto do extra.seconds (s)
	Throw = { Speed = 60, MinTime = 0.12, Size = { 0.9, 0.2, 1.6 }, Color = { 255, 130, 60 } },
	Tracer = { Time = 0.14, Width = 0.22, Colors = { Estilingue = { 90, 170, 255 }, Pistola = { 120, 255, 140 } }, FlashSize = 0.9 },
	CameraSpot = { Reach = 28, Width = 12, Angle = 60, Range = 40, Color = { 255, 50, 50 }, Recheck = 1 }, -- Recheck: confere o atributo Spotting a cada tantos s
	Laser = { Range = 12, Brightness = 3, Pulse = 0.35, Color = { 255, 40, 40 } },
	Heist = { Bills = 24, LowBills = 12, Confetti = 20, Height = 7, Spread = 9, Fall = 1.6, Color = { 70, 200, 100 }, Colors = { { 255, 200, 61 }, { 255, 90, 160 }, { 90, 200, 255 } } },
	CashRain = { Bills = 14, LowBills = 5, Height = 9, Spread = 6, Fall = 1.3, Color = { 70, 200, 100 } },
	-- segurando E com cara de filme (parte D, Task 8; o RobberyFX pede, os números de desenho estão no Config.RobberyFX): Notas, as
	-- notas que voam da gaveta para a mão (Flight s de voo, uma a cada Stagger s, num arco que sobe Arc studs no meio, do tamanho
	-- Size, na cor das do CashRain); Holding, o anel em volta do caixa/item (Segments pedaços de Thick x Tall, girando Spin rad/s,
	-- Lift studs acima da base; os pedaços ainda apagados na cor DimColor com a transparência Dim) e a gaveta abrindo em DrawerTime s
	Notas = { Flight = 0.45, Stagger = 0.05, Arc = 1.4, Size = { 0.7, 0.04, 0.35 } },
	Holding = { Segments = 24, Thick = 0.22, Tall = 0.12, Spin = 1.5, Lift = 0.15, DimColor = { 40, 44, 56 }, Dim = 0.55, DrawerTime = 0.25 },
	BagGlow = { Color = { 255, 200, 61 }, Range = 8, Brightness = 1.5, Rate = 10, WaitBag = 1.5, MaxTime = 240 },
	Highlights = { Max = 24, MaxLow = 8, Tick = 0.25, Gold = { 255, 200, 61 }, Red = { 255, 60, 60 }, Black = { 0, 0, 0 } },
}

-- A fuga (F-7): os efeitos que o StarterPlayerScripts/EscapeFX pede (o FX faz; as contas estão no Shared/EscapeFxRules)
-- Smoke: a nuvem de bolas grandes e fofas, de Radius studs (só o desenho; quem some e até onde é o Config.Escape); Balls com
--   gráficos bons, LowBalls com baixos; cada bola nasce em Pop s, uma a cada Stagger s, e a nuvem some nos últimos Fade s; Alpha =
--   a transparência vista de fora e Inside a de quem está dentro dela (dá para enxergar a rua); Colors = de baixo para cima
-- Slip: as estrelinhas e a casca voando; HideShake: a lixeira ou o arbusto treme Time s até Angle graus, com folhas ou poeira; Lid = a
--   tampa da lixeira, que gira na dobradiça de trás (Hinge no frame do modelo, na escala 1: a do art/blender/Fuga.py): abre Open graus em
--   Up s, espera (Pop s, ou o pulo inteiro de quem entra) e bate em Down s com um pulinho de Bounce
-- SewerBurst: a tampa de Lid studs salta (Up studs/s) ou, com extra.slide, desliza para o lado; Drops respingos
-- SkateTrail: o risco colorido atrás do skate; Far: longe disso (studs) a fuga dos outros não é desenhada
Config.FX.Escape = {
	Far = 160,
	Smoke = { Radius = 11, Balls = 16, LowBalls = 7, Pop = 0.35, Stagger = 0.025, Fade = 1, Alpha = 0.04, Inside = 0.62,
		Colors = { { 196, 190, 222 }, { 232, 230, 246 }, { 255, 255, 255 } } },
	Slip = { Stars = 12, Color = { 255, 214, 61 }, Up = 26, Life = 1.1 },
	HideShake = { Time = 0.55, Angle = 7, Leaves = 12, Leaf = { { 84, 176, 66 }, { 120, 204, 84 } }, Dust = { 206, 198, 186 }, Reach = 3,
		Lid = { Hinge = { 0, 1.15, 0.6 }, Open = 74, Up = 0.13, Pop = 0.28, Down = 0.14, Bounce = 0.12 } },
	SewerBurst = { Lid = 2.8, Thick = 0.22, Up = 30, Life = 1.3, Drops = 12, Water = { 92, 190, 236 }, Rim = { 160, 162, 170 }, Bar = { 128, 132, 144 }, Hole = { 24, 24, 30 } },
	SkateTrail = {}, -- o rastro vem do estilo do skate (Config.Store.Skates)
	-- andar de skate (Shared/SkateRules faz as contas, SkateFX desenha; só na tela). Tomba até Lean rad; LeanRate = rad de tombo por rad/s de curva;
	-- Ease = pressa. Anda acima de Go studs/s e para abaixo de Move; a Pace studs/s a remada tem a cadência normal, e ela acompanha a velocidade de
	-- Rate[1] a Rate[2] vezes; sai do lugar com Kicks remadas seguidas e, em cruzeiro, dá uma a cada Rest s de deslize; parando de repente de mais de
	-- BrakeFrom studs/s, freia; subindo a mais de Jump studs/s é pulo, com uma volta da manobra a cada TrickTime s no ar.
	-- Até Near studs da câmera se anima todo quadro; até Mid, um a cada MidEvery; daí até o Config.BodyAnim.Far (FarLow), a cada FarTime s; depois, nada
	Skate = { Lean = 0.34, LeanRate = 0.12, Ease = 7, Move = 1.2, Go = 2.5, Pace = 24, Rate = { 0.85, 1.35 }, Kicks = 3, Rest = 1.45, BrakeFrom = 12,
		Jump = 14, TrickTime = 0.45, Near = 45, Mid = 90, MidEvery = 3, FarTime = 0.25,
		-- a poeirinha de cada remada, a do pouso e a faísca do rabo riscando o chão na freada (FX.Puff)
		Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 5, Life = 0.45, Speed = 7, Spread = 24, Size = { 0.5, 1.5 }, Alpha = 0.55,
			Color = { 222, 214, 200 }, Glow = 0, Rise = 1.5, Drag = 4 },
		Slam = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.55, Speed = 11, Spread = 88, Size = { 0.7, 2.1 }, Alpha = 0.5,
			Color = { 222, 214, 200 }, Glow = 0, Rise = 1, Drag = 5 },
		Scrape = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 7, Life = 0.35, Speed = 16, Spread = 28, Size = { 0.35, 0.05 }, Alpha = 0,
			Color = { 255, 200, 90 }, Glow = 1, Rise = -30, Drag = 1 } },
	Bomb = { Release = 0.22, Roll = 0.2, Ahead = 2.6 }, -- a bomba sai da mão, rola e estoura (s, s, studs)
	-- o pulo para dentro: começa a From studs do esconderijo e sobe Arc studs no meio; na lixeira, que é da altura do peito, passa por cima da
	-- borda e desce mais Sink studs, para a pessoa sumir lá dentro
	Hide = { From = 3.4, Arc = 2.6, Lixeira = { From = 4.4, Arc = 3.6, Sink = 2.4 } },
}
-- Sentir a corrida (StarterPlayerScripts/SpeedFeel e Lens; contas no Shared/SpeedLook), só na tela de quem corre. From e Full são a velocidade de
-- verdade do corpo em studs/s (× Config.Treadmill.Kmh = km/h): em From começa, em Full está inteiro. Up e Down = quanto demora para chegar e sair (s)
--   Lens: a câmera abre até Open graus correndo; Max = o teto da soma de tudo (corrida, perseguição e o empurrão do nível)
--   Wind: os riscos de vento, só na beirada. Count (Touch no celular) = quantos; Near (vento fraco, forte) e Far = de onde até onde cada um anda, em parte do
--     caminho do meio até a borda; Long = o comprimento, em parte do lado menor da tela; Thick = a grossura (px); Life = quanto dura cada um, fraco e forte (s);
--     Least = o fiozinho com que ele já começa (nível 5 da esteira, 90 km/h); Alpha = o quanto aparece no máximo; White = quanto a cor da esteira clareia, do mais fino ao mais grosso; Tip = a parte do risco que é a ponta,
--     sumindo; Middle = no alto e no pé da tela, esta parte do meio fica livre; Pad = a folga em volta dos botões (px)
--   Push: subiu de nível, por Time s a câmera abre mais Open graus e venta (só efeito: a velocidade de verdade não muda); New = na esteira nova
--   Lean: o corpo inclina para a frente até Angle graus; Waist = a parte dele que é da cintura
--   Dust: a poeirinha do pé: na arrancada (de menos de Slow a mais de Go da velocidade dele em até Time s) e na freada; Rest = no máximo uma a cada tantos s
Config.FX.Speed = {
	Lens = { From = 20, Full = 72, Open = 14, Max = 20, Up = 0.35, Down = 0.5 },
	Wind = { From = 26.7, Full = 72, Least = 0.12, Up = 0.4, Down = 0.25, Count = 26, Touch = 16, Near = { 0.8, 0.64 }, Far = 0.96, Long = { 0.2, 0.42 }, Thick = { 2, 6 }, Life = { 0.55, 0.26 },
		Alpha = 0.9, White = { 0.8, 0.3 }, Tip = 0.3, Middle = 0.42, Pad = 12, DisplayOrder = -2, Check = 0.25 },
	Push = { Time = 2, Rise = 0.18, Open = 5, Wind = 0.7, New = { Open = 8, Wind = 1 } },
	Lean = { From = 27, Full = 72, Angle = 12, Waist = 0.4, Up = 0.25, Down = 0.2 },
	Dust = { Slow = 0.25, Go = 0.6, Time = 0.45, Rest = 0.9, Min = 18,
		Start = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 7, Life = 0.5, Speed = 8, Spread = 26, Size = { 0.5, 1.6 }, Alpha = 0.5,
			Color = { 222, 214, 200 }, Glow = 0, Rise = 1.5, Drag = 4 },
		Brake = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 10, Life = 0.6, Speed = 10, Spread = 34, Size = { 0.6, 2 }, Alpha = 0.45,
			Color = { 222, 214, 200 }, Glow = 0, Rise = 1.2, Drag = 5 } },
}
-- A esteira na tela (TreadmillFX e TreadmillRun; contas no Shared/TreadmillLook): as luzes dos trilhos (Lamps de cada lado, a LampEdge
-- da ponta e LampUp acima da lona), as setas que rolam (somem a ArrowFade studs da ponta), a corrida (Toward = o cosseno do ângulo
-- até o painel que ainda conta como correr; Pull traz para o meio), a barra da tela e a festa de cada nível. LeaveTip = nas Times
-- primeiras corridas a barra diz, nos primeiros Time segundos, que pular sai dela
Config.FX.Treadmill = {
	Far = 110, LowFar = 50, Scan = 0.2, Lamps = 6, LampEdge = 0.75, LampUp = 0.05, LampIn = 0.24, LampSize = { 0.8, 0.14, 0.3 }, LampOff = { 58, 62, 78 },
	Arrows = 5, ArrowEdge = 0.35, ArrowFade = 1.2, ArrowAlpha = 0.1, ArrowSize = { 2.2, 0.05, 0.46 }, ArrowAngle = 32,
	-- a lona e as pernas NA TELA: do que passa da corrida sem treino, só a parte Share, até Max studs/s (mais que isso, as setas e os pés viram borrão)
	Roll = { Share = 0.34, Max = 44 },
	-- as peças que se mexem: Spin = radianos por segundo, Fast = vezes isso correndo, Axis = em que x gira o enfeite de cada esteira (o
	-- mesmo spin_axes do models.json), Bob = quanto sobe; Glint = brilhos por segundo a mais em cada esteira, no corpo, até GlintTop studs do chão
	Move = { Spin = 1.1, Fast = 2.6, Bob = 0.45, BobRate = 2.4, Blink = 2, BlinkAlpha = 0.35, Flame = 22, Axis = { [5] = -5.95, [9] = -7.1, [10] = -6.8, [11] = -5.8, [12] = -5.7, [14] = -7.9 }, Glint = 0.45, GlintTop = 13 },
	Toward = 0.35, Pull = 2.5, PullMax = 5, Refresh = 1, SparkRate = { 4, 30 },
	-- subiu, já corre: Rest = até quanto de direcional conta como solto; Feet = a que altura da lona (studs) ainda é "com o pé nela"; Turn = vira
	-- sozinho para o painel (Rate por segundo, até Dead graus); Hop = pular fora: a velocidade para o lado, por quanto tempo, e o que é "no meio"
	Rest = 0.2, Feet = 0.7, Turn = { Rate = 12, Dead = 1.5 }, Hop = { Speed = 13, Time = 0.45, Middle = 0.35 }, LeaveTip = { Time = 6, Times = 3 },
	Ring = { Size = 15, Time = 0.6 }, Burst = 26, NewBurst = 60, UpTime = 1.5, NewTime = 2.6,
	-- o passo, na conta do "+10/passo" da etiqueta: o que a barra enche em Every s, vezes Points (só para o número ser bonito)
	Step = { Every = 0.4, Points = 25 },
	-- a placa de melhorar o treino, em cima do palco, do lado do caminho do portão e virada para quem sai dele (no frame da esteira, que olha
	-- para o centro da praça): só o dono vê. Longe de todas as esteiras, dos holofotes e das pedras por onde se chega (tests/test_bases.py). Num
	-- mini-jogo ela desce Sink, para dentro do palco
	Sign = { X = 0.25, Z = -8, Turn = 160, W = 5, H = 3.1, Up = 3.1, Far = 70, Sink = 7.4 },
	Tag = { W = 260, H = 74, Up = 1.4, Far = 90 }, -- o nome e o "+10/passo" em cima de cada esteira
	-- a barra de baixo, só para quem está em cima da esteira (fica no lugar das armas): a medalha do nível, o nome, o tubo (Tube de altura) e, embaixo, a velocidade e a meta
	Bar = { W = 520, H = 112, Medal = 88, Tube = 54, Belt = 3.2 },
}
-- As esteiras refeitas (EsteiraNova<n>, art/blender/EsteirasNovas*.py), cada uma viva do seu jeito (TreadmillFX; as contas são do TreadmillLook).
-- Movers = as peças que mexem, pelo rótulo do Blender: At e Axis são os do models.json; o jeito: Spin (radianos por segundo), Swing (graus para
-- cada lado), Slide (studs para cada lado, no Axis), Hop (pulinho, no Axis), Rate (vezes por segundo), Phase (radianos), Snap (treme aos trancos,
-- tantos por segundo), Flicker (some e aparece), Calm (quanto do balanço sobra com ela parada). Correndo, o relógio delas anda Move.Fast vezes.
-- Puffs = partículas: { jeito (Kinds), onde, quantas por segundo parada, e correndo }. Loose = peças soltas em 3D: N na tela (Calm delas
-- com ela parada), que saem de At (Mix = espalha), voam por Life segundos (Fly = para onde, Fall = a queda) e somem; são bolinhas
-- (Size, Color, Alpha) ou uma peça do próprio modelo (Piece, do tamanho Scale). Effect = o efeito do dono em ReplicatedStorage/VFX: se
-- existir, entra no lugar das Puffs e das Loose
Config.FX.Treadmill.Kinds = {
	Faisca = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Life = { 0.2, 0.45 }, Speed = { 5, 12 }, Spread = 75, Size = { 0.55, 0 }, Alpha = 0, Rise = -24, Glow = 1, Color = { 255, 226, 120 } },
	Fumaca = { Texture = "rbxasset://textures/particles/smoke_main.dds", Life = { 0.7, 1.2 }, Speed = { 1.5, 3 }, Spread = 18, Size = { 0.5, 1.7 }, Alpha = 0.5, Rise = 2.4, Glow = 0, Color = { 214, 214, 224 } },
	-- Brasa = a fagulha da esteira de lava: sobe devagar e apaga no alto
	Brasa = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Life = { 0.8, 1.7 }, Speed = { 2.2, 4.6 }, Spread = 26, Size = { 0.26, 0.05 }, Alpha = 0, Rise = 1.4, Glow = 1, Color = { 255, 150, 40 } },
	-- Nevoa = o frio que escorre da esteira de gelo: rente ao chão, quase sem subir
	Nevoa = { Texture = "rbxasset://textures/particles/smoke_main.dds", Life = { 1, 1.8 }, Speed = { 0.4, 1.2 }, Spread = 80, Size = { 0.8, 2.2 }, Alpha = 0.6, Rise = 0.1, Glow = 0, Color = { 214, 240, 255 } },
	Poeira = { Texture = "rbxasset://textures/particles/smoke_main.dds", Life = { 0.35, 0.7 }, Speed = { 2, 5 }, Spread = 55, Size = { 0.5, 1.5 }, Alpha = 0.55, Rise = 0.6, Glow = 0, Color = { 226, 206, 176 } },
	Brilho = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Life = { 0.5, 0.9 }, Speed = { 1, 3 }, Spread = 180, Size = { 0.8, 0 }, Alpha = 0, Rise = 1, Glow = 1, Color = { 255, 255, 255 } },
}
Config.FX.Treadmill.New = {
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
Config.FX.Treadmill.Theme = {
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
-- a festa de subir de nível em volta dela (além do anel e das faíscas): Kick = por quanto tempo a esteira inteira se agita; Star e Dust = o punhado
-- que voa e a poeira que abre no chão (contas do FX.Puff); New = vezes isso quando chega uma esteira nova. O efeito do dono, se existir, é
-- o VFX/EsteiraNivel e o VFX/EsteiraTroca
Config.FX.Treadmill.Party = {
	Kick = 1.1, New = 2,
	Star = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 26, Life = 0.9, Speed = 24, Spread = 60, Size = { 1.3, 0 }, Alpha = 0, Glow = 1, Rise = -20, Drag = 1.5 },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 14, Life = 0.7, Speed = 13, Spread = 180, Size = { 0.9, 2.6 }, Alpha = 0.45, Color = { 246, 238, 224 }, Glow = 0, Rise = 1, Drag = 3 },
}
-- Os mini-jogos da esteira na tela (StarterPlayerScripts/TreadmillGames). Medidas em studs no frame da esteira (o painel fica no -X), tempos em
-- segundos. RunX = onde ele corre durante o jogo (mais para trás, para ver o que vem); From, Out = de onde a coisa sai (dentro do painel) e até
-- onde a lona leva; Late = os outros veem o jogo com esse atraso (o toque de quem joga chega antes)
Config.FX.TreadmillPlay = {
	RunX = { Hop = 2.5, Catch = 3.4, Laser = 2.5, Safe = 3.9, Slap = 0.4, Stack = 1.6 }, From = -5.4, -- onde ele corre em cada jogo e de onde as coisas saem, no frame da esteira (o -X é o painel)
	Out = 5.2, Late = 0.35, Far = 70, LowFar = 35, Pull = 9, PullMax = 17,
	-- as quicadas no caminho: { até que parte dele, altura }; a primeira é o arco que sai do painel, da altura High
	High = 2.4, Bounce = { { 0.3, 1 }, { 0.62, 0.85 }, { 0.9, 0.45 } }, Hover = 1.75, Bob = 0.16, Lean = 36, Sway = 42, Spin = 7,
	-- a faixa de pedestre na frente dele, no PULA!: pisou nela, pula. É do tamanho do tempo que vale
	Cross = { Bars = 5, Width = 0.52, Step = 0.94, High = 0.05, Color = { 246, 246, 250 }, Now = { 96, 240, 140 }, Fade = 0.25 },
	Strip = { Width = 1.36, X0 = -3.9, X1 = 4.6, Color = { 120, 220, 255 }, Off = 0.93, On = 0.74 }, -- as três faixas do PEGA!
	-- o placar da esteira: a única coisa escrita em volta de quem corre. Quando vem um mini-jogo ele sobe num poste (Post: o x e o z do pé, na beirada do
	-- palco, do lado de lá da câmera, e a grossura; PostUp = o pé dele com o celular em pé, mais para trás: a placa toma a tela de lado a lado, e o braço
	-- entra deitado, pela beirada), vira de frente para quem olha e, no fim, desce. Numa tela mais quadrada que Wide ele encolhe e chega para o meio na
	-- mesma conta. Mostra a palavra com o 3, 2, 1 do lado, depois quantos já foram (3/6) e, no fim, PERFEITO!. O lugar dele é o Board da câmera de cada
	-- jogo, embaixo. W x H = a placa, Rim = o cano da moldura, Room = a largura para as letras, Rise = o tempo de subir, Edge = até onde da tela ela vai (o
	-- celular em pé). As lâmpadas (Bulbs em cima e dos lados) correm em volta, Pace por segundo, e piscam Flash s: verde acertou, vermelho errou
	Board = {
		Post = { -1.2, -9.05, 0.46 }, PostUp = { 3.2, -8.1 }, Wide = 1.78,
		W = 8.3, H = 2.5, Thick = 0.4, Rim = 0.42, Room = 7.3, Rise = 0.35, Edge = 0.92, Bulbs = { 7, 2 }, Bulb = 0.36, Pace = 4, Flash = 0.4,
		Color = { 36, 24, 74 }, Frame = { 255, 150, 40 }, On = { 255, 246, 200 }, Off = { 196, 96, 24 }, Good = { 104, 236, 128 }, Bad = { 255, 72, 72 },
	},
	-- as letras: Tall = a altura, Fat = a grossura do tubo, Gap = entre uma e outra, Space = entre a palavra e o número, Each = uma depois da outra, Pop = o pulo
	Word = { Tall = 1.25, Fat = 0.34, Gap = 0.18, Color = { 255, 214, 60 }, Each = 0.05, Pop = 0.24 },
	Digit = { Tall = 1.25, Fat = 0.38, Space = 0.55, Colors = { { 255, 92, 92 }, { 255, 214, 60 }, { 104, 236, 128 } } },
	Score = { Tall = 1.3, Fat = 0.36, Gap = 0.26, Color = { 255, 255, 255 } },
	-- a luz do jogo, em cima da lona (no frame da esteira, do lado da câmera): de noite dá para ver o que vem
	Lamp = {
		Color = { 255, 244, 220 }, Range = 14, Bright = 1.2,
		Over = { Hop = { 2, 7.4, 3 }, Catch = { 3, 9, 0 }, Laser = { 3, 7.6, 2 }, Safe = { 3.4, 9, 0 }, Slap = { 2.6, 9, 0 }, Stack = { -2.5, 7, 11 } },
	},
	-- a câmera vira macio (Turn s) para um lugar de onde se vê a lona inteira e no fim volta para onde a pessoa estava olhando; mexeu na câmera no
	-- meio, ela é da pessoa na hora (Let s). Com "menos movimento", nada disso. X e Y (acima da lona) = o centro da tela; graus: Yaw 0 = bem atrás
	-- dele, Pitch para baixo; a distância é a dela, entre Near e Most (mais longe que Far, ou em primeira pessoa, fica como está), ou a do jogo (Far).
	-- O PULA! e o LASER! são de lado e do alto (do lado em que a pessoa já está), para o corrimão e o arco da esteira não taparem o que vem; os outros,
	-- por trás; com o celular em pé (a lente Tall) muda o que está no Up. A esteira não conta com nada em volta dela: se tem muro, casa ou poste no
	-- caminho, a câmera vai para o outro lado, ou para a Skin studs dele; sobrando menos que Least, ela fica com a pessoa. Gente passando não conta
	-- (Crowd). No celular deitado a barra e o dinheiro cobrem o quarto de baixo da tela: a lente abre (até Wide) e a câmera desce o que faltar para a
	-- faixa e os pés (ou o ponto Foot: x, y acima da lona, z) ficarem em cima deles. Z = o centro da tela para o lado; Fixed = sempre do mesmo lado (o
	-- caminhão da PILHA! fica na esquerda dele). Tall = o alto da cabeça dele. Board = o meio do placar (x, altura, z do lado de lá da câmera) e o
	-- tamanho: deitado, na beirada do palco, do lado direito da tela; em pé, no alto, na frente do que a esteira tem em cima do arco; Post = o pé do poste, quando não é o de todos
	Tall = 5.4,
	Camera = {
		Turn = 0.8, Let = 0.3, Near = 12.5, Most = 16, Far = 26, Skin = 0.8, Least = 8.5, Tall = 66,
		Hop = { Yaw = 53.5, Pitch = -49, Fov = 40.5, Far = 15.3, X = 3, Y = 2.1, Z = -1.1, Board = { 3.35, 3.25, -7.6, 0.83 }, Post = { 0, -9.27 }, Up = { Fov = 42, Yaw = 30, Pitch = -50, Far = 14, X = 0.4, Y = 3, Z = 0, Board = { 4.25, 10, 2.2, 1 }, Post = { 5, -6.4 } } },
		Catch = { Yaw = 0, Pitch = -56, Fov = 54, Wide = 62, X = 1.2, Y = 3.6, Board = { 0.2, 6.1, -5.45, 0.76 }, Up = { Board = { 3.4, 10, 0, 1 } } },
		Laser = { Yaw = 30.5, Pitch = -17, Fov = 45.6, Far = 15.9, X = 3.4, Y = 2.5, Z = -4.35, Foot = { 2.5, 0, 2.2 }, Board = { 1.65, 4.9, -8.65, 0.78 }, Post = { 0.3, -9.18 }, Up = { Fov = 47.6, Yaw = 20, Pitch = -32, Far = 17, X = 0, Y = 3.6, Z = 0, Board = { 5, 9.9, 1.9, 1 }, Post = { 3.2, -8.1 } } },
		Safe = { Yaw = 24.5, Pitch = -40, Fov = 42.3, Far = 15.2, X = 0.75, Y = 3.05, Z = -2.9, Foot = { 1, 0, 0 }, Board = { -1.3, 4.2, -9.75, 0.81 }, Post = { -4.4, -9.4 }, Up = { Yaw = 0, Pitch = -31, Far = 16.5, X = 0.8, Y = 5.4, Z = 0, Board = { 3.4, 11.1, 0, 1 }, Post = { 3.2, -8.1 } } },
		Slap = { Yaw = 0, Pitch = -49, Fov = 37.4, Far = 20.3, X = -1.4, Y = -0.65, Z = -0.9, Foot = { 3, -0.8, 6.2 }, Board = { -4.75, 2.1, -9.6, 0.6 }, Post = { -5.4, -9.15 }, Up = { Z = 0, Pitch = -46, Far = 30, X = -2.6, Y = 0.6, Board = { 3, 14.4, 0, 1 }, Post = { 2.6, -8.4 } } },
		Stack = { Yaw = 90, Fixed = true, Pitch = -9, Fov = 56, Far = 15.5, X = -1.6, Y = 4.4, Z = 6.6, Foot = { -2.5, -0.8, 7.6 }, Up = { X = -2.5, Far = 18.5, Y = 5.4 } },
	},
	-- a esteira mora do lado de fora, com gente em volta: quem para em cima da lona, ou até Side studs dela do lado da câmera (Back, atrás), fica quase
	-- transparente só na tela de quem está jogando, para não tapar a faixa
	Crowd = { Side = 5, Back = 2.5, Alpha = 0.75, Slap = { -9.5, 5.5, -9, 9 }, Stack = { -9, 5, 3, 24 } }, -- nos dois que usam o palco, quem está dentro desta caixa: x de, até; z de, até
	-- o dedo: quanto espera para virar toque, quantos pixels viram arrasto, o toque rápido na alavanca; Reach = até quantos pixels do bueiro ainda é nele
	Tap = { Hold = 0.14, Swipe = 26, Quick = 0.3, Reach = 56 },
	-- a alavanca: vira faixa, solta, repete; Back = puxada para trás tanto tempo, sai (Long: onde "para baixo" também é do jogo)
	Stick = { On = 0.55, Off = 0.3, Again = 0.32, Back = 0.45, Long = 1.2 },
	Aim = { 255, 206, 64 }, Head = 2.6, -- CHINELADA!: o anel de quem joga no controle; até que altura do bueiro o dedo ainda acerta a cabeça
	Tips = 3, TipTime = 4.6, After = 0.6, -- a plaquinha de como joga, nas primeiras vezes; depois do jogo o pulo não tira da esteira por After
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 12, Life = 0.45, Speed = 14, Spread = 80, Size = { 0.65, 0 }, Alpha = 0, Color = { 255, 226, 120 }, Glow = 1, Rise = -8, Drag = 2 },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 7, Life = 0.45, Speed = 6, Spread = 70, Size = { 0.5, 1.5 }, Alpha = 0.45, Color = { 236, 232, 240 }, Glow = 0.1, Rise = 2, Drag = 4 },
}
-- O QUADRO DOS JOGOS, do lado da esteira (contas no Shared/TreadmillMenu; quem desenha e ouve o clique é o TreadmillPicker; modelo QuadroJogos): a placa
-- com os seis botões, 2 fileiras de 3, e a medalha de cada um. Studs na escala 1: W x H = a placa, Frame = quanto a moldura passa dela, Ears = as orelhas em
-- cima, Cols e Rows = de um botão ao outro, Lift = quanto o botão fica acima do meio da fileira, R = o raio, Front = quanto ele sai da placa, Medal = quanto o
-- meio da medalha fica embaixo do meio dele. As fileiras são juntas de propósito: a medalha de uma chega na outra, e sobra tela para o dedo
Config.FX.TreadmillMenu = {
	Model = "QuadroJogos",
	W = 6, H = 4.3, Frame = 0.16, Ears = 1, Cols = 1.92, Rows = 1.9, Lift = 0.12, R = 0.86, Front = 0.34, Medal = 0.82,
	-- o tamanho na tela de quem corre com a câmera de sempre (Eye: atrás dele, sem mexer): Want = que parte da altura da tela o botão quer ter (no toque, no
	-- mouse, no celular em pé), de Px[1] pixels a Px[2] no toque deitado ou Px[3] no resto; Gap = a folga até os botões da tela
	Eye = { X = 0.4, Y = 5.3, Far = 12.5, Pitch = 17, Fov = 70 }, Want = { Touch = 0.125, Mouse = 0.1, Tall = 0.065 }, Px = { 45, 64, 112 }, Gap = 2,
	-- o lugar: na grama, logo depois do palco (o poste a Ring studs do meio dele, que fica em Middle), a mais de Inner da linha de quem corre (os braços do
	-- arco da esteira vão até 5,6) e o meio dele a até Side; Deep = de que distância do olho ele é medido entre os botões da tela e o arco, e nunca
	-- menor que a escala Least. Ground = o chão; Foot = até onde a placa desce
	Middle = -2.5, Ring = 10.35, Side = 13.6, Inner = 5.7, Deep = 14, Least = 1.1, Ground = -0.7, Foot = 1.5,
	-- a placa é deitada para trás Tilt graus, em cima de um poste em pé que passa Back studs atrás do meio dela e desce Pole (o que sobra fica na terra)
	Tilt = 17, Back = 0.8, Pole = 9,
	-- onde ele fica para quem passa (e para o dono fora da esteira, com o celular em pé)
	Stand = { X = 0.5, Y = 4.9, Z = 10.4, K = 1, Yaw = -44 },
	-- com o celular em pé não cabe nada do lado: enquanto ele corre, o quadro dele fica por cima da cabeça (Head = até onde ela vai), mais perto da câmera
	-- que o enfeite do arco da esteira, na ponta de um braço de Mast (na escala da placa) que passa por fora de tudo
	High = { X = 3.2, Head = 6.6, Mast = 13.2, Wide = 0.92 },
	-- o botão: afunda Dip em Down s, espera Hold e volta em Back passando um pouquinho; o aro fica aceso Glow s
	Press = { Dip = 0.3, Down = 0.06, Hold = 0.1, Back = 0.22, Over = 0.18, Glow = 0.32 },
	Hover = { Up = 0.1, Quick = 14 }, -- o mouse (ou o controle) em cima: ele sai um pouco
	Deny = { Time = 0.32, Side = 0.14, Turns = 3 }, -- o quadro de outra pessoa: o botão balança e não afunda
	-- o convite: enquanto o dono corre e ainda não escolheu nada nele nesta visita, a cada Every s os botões pulam um depois do outro
	Wave = { Every = 8, Each = 0.09, Time = 0.34, Up = 0.2 },
	Rise = 0.45, Sink = 0.3, Hoist = 7, -- aparecer e sumir: sobe da grama (do lado) ou desce do céu, de Hoist studs (no alto)
	Turn = { Far = 48, Quick = 7 }, -- o quadro do dono olha para a câmera dele, até esta distância
	Reach = 21, Tap = { Move = 14, Time = 0.45 }, Pad = 4, -- de onde ainda dá para apertar (studs da lona: menos que o Pick.Near do servidor); o que ainda é um toque; o controle escolhe por Pad s
	Leap = { Base = 0.34, Each = 0.014, High = 3.4 }, -- o pulo dele para a lona: tempo = Base + Each por stud; High = a altura do arco
	Colors = {
		Board = { 24, 30, 62 }, Rim = { 255, 200, 60 }, Light = { 255, 244, 220 }, Ring = { 132, 150, 214 },
		Hop = { 255, 122, 32 }, Catch = { 226, 146, 58 }, Laser = { 255, 216, 48 }, Safe = { 108, 178, 236 }, Slap = { 255, 78, 96 }, Stack = { 58, 168, 84 },
	},
}
-- O cenário dos quatro mini-jogos novos da esteira (contas no Shared/TreadmillSets; peças no TreadmillToys). Studs no frame da esteira, com y = 0 no tampo do
-- palco; graus; segundos. O que não é da lona sobe do palco em Rise e desce em Sink
Config.FX.TreadmillSets = {
	Rise = 0.75, Sink = 0.5,
	-- LASER!: a altura do feixe de baixo (vermelho: pula) e do de cima (azul: abaixa), acima da lona; Slide = em que parte do voo ele troca de altura (e
	-- de cor); Half = a distância dos pilares ao meio da lona; Thick = a grossura do miolo, do clarão e da bola de luz na lente; Zap = quanto ele fica de
	-- raio-x
	Laser = {
		Low = 0.85, High = 4.15, Slide = 0.22, Half = 2.1, Pole = 0.24, Brass = { 236, 176, 58 }, Thick = { 0.2, 0.8, 0.46 }, Core = { 255, 246, 240 }, Red = { 255, 22, 46 }, Blue = { 24, 140, 255 },
		Good = { 104, 236, 128 }, Glow = 0.14, Zap = 0.65,
		Spill = { Wide = 0.5, Low = 0.1, High = 0.6 }, -- a luz do feixe na lona: a largura e quanto ela é transparente, com o feixe embaixo e em cima
	},
	-- COFRE!: X e Y (acima da lona) = o meio da porta, na frente do arco da esteira; Size = o tamanho (os outros números são do desenho, em tamanho 1);
	-- Deep = de quão fundo ele vem; Ring = onde ficam as travas e quanto recolhem; Bolts = o ângulo de cada uma; Lamp = a luz delas (raio, frente,
	-- tamanho); Track, Wide, Paint = a trilha do verde (raio, largura, frente) e Step = os graus de cada pedaço dele; Hand = a frente do ponteiro. Errou ou acertou,
	-- ele para (Hold), volta ao alto (Back) e dá um passinho para trás (Wind) antes de sair. No fim: o volante gira (Whirl), a porta incha (Swell) e
	-- salta (OpenAt depois da última trava), voa Fly s até Land (x, y, z e como fica virada) por cima (Arc: para a frente, para o alto e a quicada, que
	-- dura Hop), com Turns voltas. Piles = quantas travas pedem cada monte, qual é, e o x e o z dele
	Safe = {
		X = 0.85, Y = 5.4, Size = 0.9, Deep = 12, From = 0.15, Ring = { 3.6, 0.55 }, Bolts = { -120, -60, 0, 60, 120 }, Lamp = { 3.02, 0.36, 0.5 },
		Track = 2.2, Wide = 0.78, Paint = 0.3, Hand = 0.46, Nose = { -0.52, 0.4 }, Eye = { 0.62, 0.5, 0.36 },
		Hold = 0.35, Back = 0.35, Wind = 14, WindTime = 0.3, Show = 0.55, Flash = 0.4, OpenAt = 1.15, Whirl = 0.8, Swell = 0.4, Floor = -2.1,
		Fly = 0.8, Hop = 0.3, Turns = 1, Arc = { 0.9, 5.6, 0.9 }, Land = { 0.6, 1.7, 11.6, 58, -150, 24 },
		Piles = { { 1, "MonteMoeda", -1.25, 0 }, { 3, "MonteNota", -1.35, 1.5 }, { 5, "MonteOuro", -1.35, -1.45 } }, Step = 6,
		Dark = { 70, 78, 102 }, Green = { 70, 214, 104 }, Now = { 186, 255, 150 }, Gold = { 255, 206, 70 }, Red = { 255, 66, 72 },
	},
	-- CHINELADA!: Holes = os três bueiros da esquerda dele, da frente para trás (os outros três são o espelho); R = o raio da tampa. Warn = quanto antes ela
	-- treme; Out, Down = sair e descer; Lid = quanto a tampa abre; High = a altura do busto do guarda e do caramelo, da beirada para cima; Chin = quantos graus a cabeça olha
	-- para cima, para quem corre e para a câmera (a aba do quepe tapava o olho). Fly = o voo da
	-- chinela; Stun, Bite = quanto fica tonto (e o cachorro, com a chinela na boca); Bounce = a que se perdeu quica
	Slap = {
		Many = 6, Holes = { { -4.55, 7 }, { -1.55, 6.75 }, { 1.4, 6.1 } }, R = 1.2, Rim = 0.14, From = 0.1, Warn = 0.34, Out = 0.24, Down = 0.2, Lid = 104,
		High = { 3, 2.7 }, Chin = 30,
		Fly = 0.18, Hand = 3.9, Arc = 1.3, Slipper = 1.3, Stun = 0.34, Bite = 0.75, Stars = 0.42, Bounce = 0.5,
	},
	-- PILHA!: At = o meio da carroceria; Bed = o pé da primeira sacola; High, Thick, Wide = o tamanho dela; Rope = o comprimento da corda; Clear = a folga da
	-- sacola pendurada até o topo da pilha; Fall = a queda; Deep = de quão fundo tudo vem; Show = a sacola nova aparece antes de sair; Gone = o que caiu some;
	-- Sign = o placar pregado no guindaste, na frente dele (deitado, no mastro; com o celular em pé, na lança), contado do meio da carroceria e da ponta dele
	Stack = {
		At = { -2.5, 6.6 }, Bed = 1.55, High = 0.95, Thick = 1.7, Wide = 3.2, Rope = 5.4, Clear = 1.5, Fall = 0.26, Deep = 15, From = 0.1, Show = 0.4, Shine = 0.45, Gone = 1,
		Gold = { 255, 214, 90 }, Cable = { 52, 50, 66 }, Hook = { 255, 196, 48 }, Sign = { { 7.1, -3.2, 2.8, 0.9 }, { 0, 1.8, 0.95 } },
	},
	-- o que cada acontecimento faz (os nomes são os do Sets.Cues): Clip = o corpo dele; Sound = o som, o volume e o tom (só quem joga ouve: toque curto e
	-- baixo, em resposta a ele; nada fica tocando); Rise = quanto o tom sobe a cada acerto seguido; Puff = "Spark" ou "Dust" e quanto dela; Flash = o placar
	-- pisca "Good" (verde) ou "Bad" (vermelho); Tally = a conta muda
	Cues = {
		Laser = {
			Jump = { Clip = "BeltHop" }, Duck = { Clip = "BeltDuck" },
			Hit = { Sound = { "Grab_Comum", 0.26, 1 }, Rise = 0.05, Puff = { "Spark", 0.6 }, Flash = "Good", Tally = true },
			Zap = { Clip = "BeltZap", Sound = { "Hit_PeDeCabra", 0.26, 1.7 }, Puff = { "Spark", 1.2 }, Flash = "Bad", Tally = true },
		},
		Safe = {
			Hit = { Clip = "BeltYes", Sound = { "Hit_PeDeCabra", 0.3, 1.25 }, Rise = 0.08, Puff = { "Spark", 0.9 }, Flash = "Good", Tally = true },
			Miss = { Clip = "BeltShrug", Sound = { "Hit_TacoMadeira", 0.28, 0.8 }, Puff = { "Dust", 0.8 }, Flash = "Bad", Tally = true },
			Bolt = { Sound = { "Boing", 0.12, 1.5 } },
			Burst = { Sound = { "Tchaching", 0.4, 1 }, Puff = { "Spark", 2 } },
			Moth = { Clip = "BeltShrug", Sound = { "Slip", 0.28, 0.8 }, Puff = { "Dust", 2 } },
			Clang = { Sound = { "Hit_PeDeCabra", 0.22, 0.7 }, Puff = { "Dust", 1.6 } },
		},
		Slap = {
			Throw = { Clip = { "BeltThrowRight", "BeltThrowLeft" } },
			Hit = { Sound = { "Hit_Chinelo", 0.4, 1 }, Rise = 0.04, Puff = { "Spark", 0.8 }, Flash = "Good", Tally = true },
			Lost = { Sound = { "Hit_PeDeCabra", 0.12, 1.5 }, Puff = { "Dust", 0.6 } },
			Dog = { Clip = "BeltShrug", Sound = { "DogBark", 0.24, 1.2 }, Flash = "Bad", Tally = true },
		},
		Stack = {
			Drop = { Clip = "BeltCall" },
			Hit = { Sound = { "Hit_TacoMadeira", 0.3, 0.75 }, Puff = { "Dust", 1 }, Flash = "Good", Tally = true },
			Perfect = { Clip = "BeltYes", Sound = { "Grab_Comum", 0.36, 1 }, Rise = 0.07, Puff = { "Spark", 1.2 }, Flash = "Good", Tally = true },
			Miss = { Clip = "BeltShrug", Sound = { "RivalUi", 0.24, 1 }, Flash = "Bad", Tally = true },
		},
	},
	Late = 0.6, -- o que aconteceu há mais tempo que isso já não toca (o toque do vizinho que chegou atrasado)
	Loot = { Count = 16, Low = 6, Speed = { 6, 20 }, Rise = { 14, 26 }, Life = 1.6 }, -- o que voa do cofre com as cinco (menos travas, menos coisa)
}
-- A máquina de dinheiro na tela (MintFX; contas no Shared/MintLook): uma nota a cada Every s (do nível 1 ao 10), que sai Push studs pela boca (na
-- parte PushPart do voo), sobe Rise e cai no monte (PileTop de altura) em Fly s, descansa Rest e some em Fade
Config.FX.Mint = {
	Far = 110, LowFar = 50, Scan = 0.2, Every = { 1.7, 0.7 }, Push = 1, PushPart = 0.16, Rise = 1.6, PileTop = 1.35, Fly = 1.05, Rest = 1.1, Fade = 0.3,
	Pool = 4, LowPool = 1, Flips = 2, Yaw = 40, Spread = 0.9, -- Pool: quantas notas no ar e no monte de uma vez; Flips: cambalhotas; Spread: onde cai (studs)
	Spin = 1.5, Bob = 0.4, BobRate = 2.2, Blink = 1.6, BlinkAlpha = 0.35, Glint = 0.6, -- as peças Gira, Sobe, PiscaA/B e os brilhos por segundo a mais em cada nível
	Grow = 0.5, GrowFrom = 0.55, -- a máquina nova chega crescendo (s, de que tamanho)
	Ring = { Size = 24, Time = 0.7 }, Burst = 60,
	Pop = { Life = 0.8, Rise = 2.4, W = 150, H = 40, Far = 55 }, -- o "+$" em cima do monte, só na própria base
	Tag = { W = 300, H = 74, Up = 1.6, Far = 90 },
	-- a placa de melhorar, na frente da máquina, do lado do caminho (no frame dela): só o dono vê
	Sign = { X = 9.2, Z = 13.2, Turn = 35, W = 6, H = 3.4, Up = 3.1, Far = 80 },
	-- com a casa por dentro ela fica no salão (HomeLayout.Machine), menor: o que muda lá. Studs = as placas do tamanho das coisas do mundo; a de
	-- melhorar fica do lado do cofre, dentro da faixa dela, virada para quem chega: da porta e do caminho não tapa a cara da máquina
	Home = {
		Ring = { Size = 13, Time = 0.6 }, Burst = 36,
		Pop = { Life = 0.8, Rise = 1.7, Studs = { 4.4, 1.15 }, Far = 45 },
		Tag = { Studs = { 7.2, 1.7 }, Up = 0.7, Far = 60 },
		Sign = { X = 5.4, Z = 6.6, Turn = 170, W = 4.2, H = 2.4, Up = 2, Far = 45 },
	},
}
-- O miúdo das esteiras, das máquinas e do portão (as peças Perto do modelo) some da tela nas bases a mais de Far studs da câmera (CullRules.Near).
-- Whole = os modelos da base que somem inteiros de longe, pelo começo do nome (o cofre e as travas, de 3 studs)
Config.FX.Near = { Far = 130, LowFar = 70, Margin = 12, Scan = 0.3, Whole = { "Cofre", "Trava" } }
-- A porta da casa e as travas (DoorFX); quando cada uma solta é o Invasion que diz (Config.Invasion.LocksLead)
Config.FX.Door = {
	Far = 150, LowFar = 80, Scan = 0.3,
	Slide = 0.6, Slam = 0.2, Gap = 0.16, -- s: a haste recolhe, volta, e o espaço entre uma trava e a seguinte
	Kick = 0.035, KickFor = 0.22, -- o tranco para a frente antes de recolher (parte do curso, parte do tempo)
	Clear = 0.7, -- a porta começa a abrir com a última haste nesse ponto do caminho
	Swing = 0.6, Shut = 0.28, Over = 1.4, -- a porta abrindo (passa do ponto e volta) e batendo
	Shake = 0.05, Spin = 260, Release = 0.6, Blink = 7, SparkEvery = 0.4, -- a trava que o decodificador está forçando
	Pitch = 0.07,
	Locked = { 60, 255, 110 }, Busy = { 255, 206, 54 }, Free = { 255, 70, 60 },
	Steam = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 16, Life = 0.9, Speed = 12, Spread = 24, Size = { 0.7, 2.6 }, Alpha = 0.25, Color = { 244, 246, 252 }, Glow = 0.2, Rise = 5, Drag = 3 },
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 14, Life = 0.45, Speed = 18, Spread = 55, Size = { 0.35, 0 }, Alpha = 0, Color = { 255, 196, 84 }, Glow = 1, Rise = -30, Drag = 1 },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 14, Life = 0.8, Speed = 9, Spread = 60, Size = { 0.9, 2.8 }, Alpha = 0.45, Color = { 222, 208, 184 }, Glow = 0, Rise = 1, Drag = 4 },
	-- os sons são os que já existem: o dos pistões, a pancada de metal e a de madeira
	Out = { Name = "Pistons", Volume = 0.75, Speed = 1.05 }, In = { Name = "Hit_PeDeCabra", Volume = 0.5, Speed = 1.15 },
	Open = { Name = "Hit_TacoMadeira", Volume = 0.9, Speed = 0.7 }, Close = { Name = "Hit_TacoMadeira", Volume = 0.8, Speed = 0.85 },
}
-- O portão da base (GateFX; as contas no Shared/GateRules): as duas folhas giram na dobradiça, na tela de cada um. A vida, o Open e a
-- colisão são do servidor (Config.Gate, Invasion). Studs e graus no frame do portão (Config.PlotLook.GateLeaf)
Config.FX.Gate = {
	Hinge = Config.PlotLook.GateLeaf.Hinge,
	Far = 160, LowFar = 90, Scan = 0.3, Check = 0.05, -- s entre olhar quem está perto
	-- quem tem passe: abre a Reach studs (ou Lead s de corrida, até ReachMax) de quem vem vindo (Coming studs/s) e fecha Slack mais longe
	Reach = 9.5, Lead = 0.5, ReachMax = 17, Coming = 1, Slack = 1.5,
	-- um estranho a Stranger studs, na rua: abre em cima da hora (Late, ou LateLead s), fecha Shut studs depois de a pessoa passar e, com ela
	-- parada, só espera aberto se ela está no vão (a menos de Door studs)
	Stranger = 14, Late = 6, LateLead = 0.3, Shut = 5.2, Door = 4,
	Clear = 4.2, ClearTime = 0.15, -- quem vem de dentro mais perto que isso: abre para a rua, para não passar nele
	-- a mola: Open/OpenMax = a pressa (rad/s) para quem anda (até Walk studs/s) e para quem corre, Close = a de fechar, Second = a outra folha
	-- sai atrás (s); Bounce/CloseBounce = o tranquinho no batente
	Walk = 16, Open = 8, OpenLead = 0.32, OpenMax = 17, Close = 5.4, Damp = 0.5, Push = 4, Second = 0.05,
	Bounce = 0.5, CloseBounce = 0.35, Rest = 22, Sub = 1 / 240, MaxStep = 0.1, Loud = 120, -- Loud: batida (graus/s) que faz som
	-- a pancada: Hit graus (fraca, forte; HitFull = a parte da vida da mais forte) e quanto o portão cede para dentro até arrombar
	Hit = { 1.6, 5 }, HitFull = 0.2, RattleTime = 0.6, RattleFade = 5, RattleRate = 42, Sag = 5,
	-- arrombado: as folhas saem a Burst graus/s; a E para em Crooked graus e tomba Tilt (um por cercado), apoiada no chão
	Burst = 1100, BurstBounce = 0.38, BurstPull = 9, Crooked = 66, Tilt = { 13, 6.5, 6 }, FallFade = 5, FallRate = 13, Foot = 0.8, Mend = 0.3,
	-- o cadeado: solta e voa para a rua (Speed), quica Hops vezes, fica deitado a Floor do chão e, na volta, pula para o lugar em Home s
	Lock = { Speed = { 1.7, 15, 3.9 }, Gravity = 62, Bounce = 0.42, Keep = 0.62, Hops = 2, Floor = 0.3, Turns = 2, Yaw = 24, Home = 0.42, Arc = 2.2 },
	Dangle = { Rate = 13, Damp = 0.24, Max = 48, Push = 0.055 }, Pop = 0.16, PopAt = 12, -- pendurado na folha; a argola destrava Pop studs
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 16, Life = 0.5, Speed = 20, Spread = 60, Size = { 0.4, 0 }, Alpha = 0, Color = { 255, 196, 84 }, Glow = 1, Rise = -30, Drag = 1 },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.8, Speed = 8, Spread = 70, Size = { 0.8, 2.6 }, Alpha = 0.5, Color = { 222, 208, 184 }, Glow = 0, Rise = 1, Drag = 4 },
	Click = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 6, Life = 0.35, Speed = 7, Spread = 80, Size = { 0.3, 0 }, Alpha = 0, Color = { 255, 226, 120 }, Glow = 1, Rise = 0, Drag = 2 },
	-- os sons são os que já existem; um por cercado: madeira, cano e ferro
	Sounds = {
		Unlock = { Name = "UiEquip", Volume = 0.35, Speed = 1.25 }, Lock = { Name = "UiEquip", Volume = 0.45, Speed = 0.9 },
		Burst = { Name = "Hit_PeDeCabra", Volume = 0.9, Speed = 0.7 }, Drop = { Name = "Hit_PeDeCabra", Volume = 0.35, Speed = 1.7 },
		Stop = { { Name = "Hit_TacoMadeira", Volume = 0.3, Speed = 1.25 }, { Name = "Hit_TacoAluminio", Volume = 0.2, Speed = 1.2 }, { Name = "Hit_PeDeCabra", Volume = 0.25, Speed = 0.85 } },
		Shut = { { Name = "Hit_TacoMadeira", Volume = 0.45, Speed = 1.05 }, { Name = "Hit_TacoAluminio", Volume = 0.3, Speed = 0.95 }, { Name = "Hit_PeDeCabra", Volume = 0.4, Speed = 0.7 } },
	},
}
Config.FX.Shake.Smoke = 0.2
Config.FX.Shake.Slip = 0
Config.FX.Shake.HideShake = 0
Config.FX.Shake.SewerBurst = 0.15
Config.FX.Shake.SkateTrail = 0

-- Trampolins (fase 3, Task 14): a peça Bounce (atributo Trampoline) em cima da lona lança quem encosta nela.
-- Height/CarryHeight: a altura do pulo (studs); com malote só o pulinho (não dá para fugir por cima do muro). Cooldown: o
-- intervalo entre dois lançamentos do mesmo jogador (s). Reach: até que altura acima do centro da peça Bounce o jogador
-- conta como "em cima" (studs). Dip/DipTime/DownTime: a lona afunda Dip (studs), leva DownTime (s) para chegar no fundo e
-- volta com mola até DipTime. FlipTime: a cambalhota (s). Stars: as estrelinhas de poeira. Cores em {r, g, b}.
Config.Trampoline = { Height = 30, CarryHeight = 8, Cooldown = 0.5, Reach = 7, Dip = 0.6, DipTime = 0.35, DownTime = 0.08,
	FlipTime = 0.6, Stars = 10, StarColor = { 255, 226, 120 }, StarSize = 0.9, StarSpeed = 16 }

-- Tirolesa (Task 28, Game/Zipline): a descida do morro do Bairro até a areia da Praia leva Time s (desliza Time - Drop s pelo
-- cabo, na curva Ease: 0 = velocidade igual, 1 = sai e chega devagar, e cai na areia em Drop s); Cooldown s entre uma descida
-- e outra; a raiz fica Hang studs abaixo do cabo (o builder/zipline.py tem o mesmo); Rate toques no prompt por segundo
Config.Zipline = { Time = 6, Cooldown = 2, Drop = 0.4, Ease = 0.6, Hang = 4.5, Rate = 2 }

-- A Roda das Frutas (a roda-gigante da Praia): Shared/WheelRides faz as contas; no servidor, o Game/Wheel; na tela, o StarterPlayerScripts/WheelRide.
-- O tamanho dela vem do mapa (builder/fruit_wheel.py: os atributos do modelo FruitWheel). Graus, studs e segundos
Config.Wheel = {
	Idle = 3, -- vazia, o ritmo de sempre: uma volta em 2 minutos (graus/s)
	Cruise = 16.5, Ramp = 15, -- com gente: a subida até o alto leva uns 12 s; a arrancada e a freada (graus/s²)
	Lead = 0.25, -- o servidor avisa cada mudança do giro este tanto antes de ela valer: dá tempo de chegar em todas as telas
	Load = 1.2, Unload = 0.9, HopTime = 0.55, -- a cabine espera embaixo enquanto a pessoa senta, e enquanto sai; o pulinho entre o deck e o banco
	Top = 7, -- parada lá em cima: a cena da avenida e o tempo de apertar o PULA!
	Past = 50, -- o PULA! ainda vale até tantos graus depois do alto
	Cooldown = 2, Rate = 2, Slack = 4, -- entre uma volta e outra; toques no prompt por segundo; a folga na distância do prompt
	PlaceEvery = 0.25, CheckEvery = 0.1, GhostUp = 3, -- o servidor diz onde cada um está sentado; confere quem voa; a altura do Leave e do Board no deck
	Swing = { Push = 2.8, Spring = 14, Drag = 1.1, Max = 1.8 }, -- o balanço da cabine: até Max graus (elas quase se encostam)
	-- o voo de guarda-sol: Speed para a frente, caindo Fall por segundo, depois de um pulinho (Hop, com Gravity até o guarda-sol segurar); vira Turn
	-- graus/s. O servidor confere com folga: Slack studs de distância, High de altura e Late segundos; pousou = chão a até Skin do pé.
	-- Grip = o guarda-sol, a partir do HumanoidRootPart: o cabo fica nas mãos da pose ParasolFly
	Fly = { Speed = 34, Fall = 9, Hop = 14, Gravity = 40, Turn = 90, Slack = 24, High = 9, Late = 2.5, Skin = 1.2, Grip = { 0, 2.85, -1.08 } },
	-- a cena lá de cima (WheelRides.Scene): a câmera (From -> To), para onde ela olha e a lente, em studs do mundo a partir de quem está sentado. Sai
	-- da cara da pessoa e mostra a avenida até a Cidade Neon; depois, por trás da roda, o mar, o arco e o caminho da praça. Blend e Out: a ida e a volta
	Scene = {
		Blend = 0.5, Out = 0.5,
		Shots = {
			{ Time = 2.6, From = { -7.4, 1.4, -0.2 }, To = { -17, 9.5, -7 }, Look = { { 0, 0.5, -0.5 }, { 0, 0, -8.5 } }, Lens = { 46, 62 } },
			{ Time = 2, From = { 15, 13, 22 }, To = { 24, 21, 35 }, Look = { { -34, -12, -46 }, { -34, -16, -46 } }, Lens = { 60, 62 } },
		},
	},
	-- na tela (WheelRide): até Near a roda se mexe em todo quadro; daí até Far, 20 vezes por segundo; mais longe, a cada Slow s. Lever = quanto o siri
	-- empurra a alavanca (graus); Hop = a altura do pulinho; Open = o guarda-sol abrindo (s); Aim = para onde sai quem pula, do eixo (x, z em
	-- studs): o lado de fora da prancha do arco da Praia, no caminho da avenida; Behind = a câmera dando a volta para trás de quem pulou (s; o
	-- direcional vale daí em diante); Bank = o corpo deita na curva (graus); Run = a corridinha de quem pousa (studs/s); Push = a força que leva o
	-- corpo no voo (por unidade de massa); Wall = parede a tantos studs na frente: desce reto; Button = o PULA!
	Look = { Near = 150, Far = 420, Slow = 0.25, Lever = 32, Hop = 2.2, Open = 0.3, Aim = { -11, -65 }, Behind = 0.8, Bank = 14, Run = 12, Push = 1200, Wall = 3, Button = { Y = 0.68, W = 300, H = 96 } },
}

-- Placas no mundo (BillboardGui local)
Config.Signs = {
	Tick = 0.5, -- de quanto em quanto tempo os textos mudam (s)
	DetailMax = 90, RegisterMax = 60, -- MaxDistance (studs)
	-- o nome em cima da base, em studs (largura, altura): encolhe junto com ela, e Least (px de altura do nome, numa tela de 720) nunca deixa ele
	-- sumir de longe. Far e Near: até onde se vê o nome e o cofre; Stroke: o contorno (px a 1 stud)
	Plot = { Name = { 12, 2.2 }, Detail = { 10, 2.7 }, Least = 12, Far = 220, Near = 55, Stroke = 200 },
	Register = { W = 190, H = 40, Height = 4, HeistHeight = 8.4 }, -- HeistHeight = no pedestal do golpe grande, acima da máscara
	Radius = 12,
}

-- Tutorial (GDD 12): 5 passos; o passo 6 quer dizer "terminou". Cores em {r, g, b}.
Config.Tutorial = {
	Steps = 5,
	ZoneCheck = 0.5, -- de quanto em quanto tempo o servidor confere se o jogador entrou na zona 1 (passo 1) (s)
	Zone1 = "Zone1", -- peça de Workspace.Zones que conta como "chegou na Pastelaria"
	TargetShop = "Pastelaria", -- passos 1 e 2: o caixa dessa loja
	WeaponId = "Chinelo", -- passo 5: a arma a comprar (qualquer outra também serve: StartRules.Armed)
	Enough = 5, -- a partir desta entrega o passo 5 vale como feito
	FarmLevel = 2, -- passo 4 vale como feito a partir deste nível de Farm
	-- pílula no topo
	PillW = 400, PillH = 46, PillWProgress = 540, ProgressW = 150, PrizeSize = 62, Gap = 6, -- PrizeSize: o desenho do que se compra, na ponta da pílula
	-- as setas no chão e o marco são os da rota (Config.Route)
	Arrive = 7, -- perto assim do alvo a seta some (studs)
	TargetTick = 0.5, -- de quanto em quanto tempo procura o alvo de novo se ele ainda não existe (s)
	GuideTick = 0.15, Turn = 0.45, -- de quanto em quanto tempo o guia (StartRules.Guide) pensa, e quanto a resposta nova dura antes de trocar a pílula (s)
	-- seta de tela (passo 4, aponta o botão Base)
	UiArrow = { Size = 72, Gap = 8, Bounce = 12, BounceTime = 0.4 },
}

-- O começo de quem é novo (Shared/StartRules; no servidor, o Game/Newcomer; na tela, o StarterPlayerScripts/StartTrail). Até a primeira entrega ele
-- corre mais, e as notas que caíram do saco na fuga marcam o caminho até a loja do tutorial: ele já nasce virado para elas. O servidor decide a
-- velocidade e paga cada nota, uma vez por save. Depois da primeira entrega tudo é como sempre foi. Medidas em studs, tempos em segundos
Config.Start = {
	Speed = 44, -- a velocidade até a primeira entrega (147 km/h, a da esteira no nível 33, de 80); com o malote, menos 25% como sempre
	Steps = 3, -- até este passo do tutorial (o 3 acaba na primeira entrega)
	NoteSteps = 2, -- as notas ficam no chão até este passo: do 3 em diante ele volta para casa
	Notes = 20, Value = 2, -- quantas, e quanto vale cada uma: 40 no total, menos que o primeiro roubo (60)
	First = 12, Last = 13, -- pelo caminho: a primeira a tanto de onde ele nasce, a última a tanto do caixa
	Sway = 4, -- em cobra onde o caminho é reto: a até tanto do meio, de um lado e do outro, para nem ele nem a de trás esconderem a da frente
	Reach = 5.5, Slack = 3.5, -- a tela pega a nota a até tanto do corpo; o servidor aceita mais Slack (a rede atrasa)
	Check = 0.15, Jump = 40, -- o servidor confere a cada tanto; de uma conferência à outra, mais longe que Jump é pulo de lugar e não varre o caminho
	Wait = 1.5, -- a nota que a tela pegou e o servidor não confirmou volta para o chão
	Lost = 45, -- mais longe que isto da nota mais perto, as setas do tutorial aparecem de novo
	EndDelay = 5.5, -- o aviso de que o turbo acabou espera o cartão da primeira entrega e a volta de câmera
	EndWait = 60, -- e só vem na rua: quem saiu de casa sem comprar a máquina recebe isto depois da entrega
	-- a nota: Scale = o tamanho dela (1 = 3,3 x 1,9 studs); Lift = a altura do meio; Bob, BobTime = sobe e desce; Spin = graus por segundo;
	-- Tilt = deitada para trás; nascem em onda, uma a cada Wave, crescendo em Pop; ao pegar, voam para o corpo em Fly; Near = mais longe que isto
	-- da câmera ficam paradas (gráficos leves: a metade); Above = o chão é procurado de tanto acima dele (abaixo do teto da loja); Glow = a luz
	-- no chão. Bill, Pale e Gold são as cores da nota de peças, enquanto a do Blender (NotaChao) não foi enviada
	Look = { Scale = 1.35, Lift = 2.7, Bob = 0.3, BobTime = 1.7, Spin = 130, Tilt = 16, Pop = 0.3, Wave = 0.05, Fly = 0.2, Near = 130, Above = 8,
		Glow = { Size = 3.4, Alpha = 0.75, Color = { 255, 214, 96 } }, Bill = { 74, 200, 96 }, Pale = { 206, 248, 190 }, Gold = { 255, 206, 50 } },
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 7, Life = 0.4, Speed = 11, Spread = 70, Size = { 0.6, 0 }, Alpha = 0, Color = { 255, 226, 120 }, Glow = 1, Rise = 0, Drag = 3 },
	Pitch = { From = 0.9, To = 1.6 }, Volume = 0.55, -- o som de cada nota, mais alto (no tom) que o da nota de antes
	-- o "+$12" em cima da cabeça, que soma as notas; e o risco dourado de cada pé de quem está com o turbo (Side, Up = o lugar; Width = a grossura)
	Sum = { Hold = 1.1, Fade = 0.3, W = 150, H = 44, Up = 4.2 },
	Streak = { Color = { 255, 214, 84 }, Tip = { 255, 146, 40 }, Life = 0.24, Side = 0.5, Up = 0.35, Width = 0.24, Alpha = 0.3, Least = 6 },
}

-- A rota até o golpe e até a base (Shared/RouteRules, StarterPlayerScripts/Wayfinder e RouteGuide): as setas seguem a calçada, contornam
-- o chafariz e entram na base pela frente, em vez de atravessar os prédios. Medidas em studs, tempos em segundos
Config.Route = {
	AvenueX = 45, -- a boca da avenida (Config.Map.AvenueStartX)
	Lane = 30, Inside = 37, -- |Z| da calçada, por onde se entra e sai das lojas; dali para dentro é prédio
	Ring = 20, -- a volta em torno do chafariz (raio 11), por dentro do Ferro-Velho (a 32)
	RingStep = 35, -- graus de um ponto ao outro na volta
	FrontRing = 112, NearTurn = 60, -- entre bases a até tantos graus uma da outra: pela frente delas
	ShopX = 45, ShopZ = 63, -- o caixa: a tantos studs do Start da loja, a tantos do meio da rua
	DoorReach = 47, -- quem está dentro da loja (a até tantos studs da porta, em X) sai pela porta
	Direct = 40, -- mais perto que isto, do mesmo lado: em linha reta
	Meters = 0.28, -- 1 stud em metros
	Arrive = 12, -- chegou: a marca some
	Ahead = 14, -- a agulha do cartão aponta para o ponto do caminho tantos studs à frente
	PinLift = 5, PinSize = 76, -- o marco flutua tantos studs acima do alvo; tamanho em pixels
	Tick = 0.1, -- de quanto em quanto tempo o caminho e a distância são refeitos
	ArrivedHold = 1.4, -- "Chegou!" fica tanto tempo
	Color = { 255, 200, 61 }, CarryColor = { 80, 249, 148 }, -- as setas no chão: até o golpe, e até a base com o malote
	-- setas que andam no chão até o alvo
	Chevron = { Count = 11, Spacing = 5, Speed = 7, Range = 54, Size = { 0.5, 0.3, 2.2 }, Arm = 1.6, FootDrop = 2.6, Lift = 0.3 },
	Fly = 0.26, -- o desenho do golpe voa do celular até o cartão
	-- o cartão do topo, em pixels da tela de referência
	Card = { W = 420, H = 54, Icon = 76, Needle = 46, Clear = 40, Gap = 14, Meters = 80 },
}

-- Cutscenes (GDD 13.5): tudo em segundos, studs e graus. Pos/Look em coordenadas do mundo (a avenida corre no +X).
Config.Cutscenes = {
	BarFrac = 0.11, BarTime = 0.35, -- faixas pretas: fração da altura e tempo de entrada
	DisplayOrder = 25, -- cutscenes curtas: acima dos avisos (20); o título fica em Title.DisplayOrder
	Blend = 0.35, -- a câmera vai da posição do jogador até a cutscene curta nesse tempo (s)
	Title = {
		DisplayOrder = 30,
		LoadWait = 3, -- espera pelo atributo Loaded do jogador (s)
		Timeout = 20, -- sem clique até aqui: o título se fecha sozinho e libera o jogador (s)
		Fade = 0.5, -- sumir da tela (s)
		CharWait = 10, -- espera o personagem existir para devolver a câmera (s)
		Watchdog = 1, -- se a câmera ficar Scriptable sem cutscene, devolve a cada tanto (s)
		OwnGuiPrefix = "Avenida", -- o título esconde só as telas do jogo com este começo de nome (as do Roblox, não)
		-- a vista é o primeiro quadro da abertura (a mesma da tela de carregamento): o letreiro aceso. Ela vai até Drift e volta a cada Every s; no
		-- JOGAR segue o voo daquele quadro, do segundo Dive.From em diante, entrando nele em Dive.Blend s; o corte para o jogo espera pelo menos
		-- Dive.Least s (ela já passou por baixo do letreiro)
		Drift = { Pos = { 13, 4.1, -2.2 }, Look = { 46.2, 18.9, 0.5 }, Every = 14 },
		Dive = { From = 0.75, Blend = 0.25, Least = 0.7 },
		Play = { Y = 0.87, W = 300, H = 84 }, PulseEvery = 1.4, PulseAmount = 0.05,
		-- quem pula a abertura no meio vê a base de cima (recuado e acima dela) até o boneco nascer; sem terreno ainda, a praça
		Land = { Back = 70, Up = 34 }, NoPlot = { Pos = { -20, 50, 80 }, Look = { 0, 4, 0 } },
	},
	-- primeira entrega: gira em volta da casa (Seconds) enquanto o dinheiro cai
	Orbit = { Seconds = 2, Radius = 36, Height = 24, Turn = 150, LookUp = 3 },
	-- primeiro roubo de cada loja: a volta rápida em volta do jogador (raio e altura em studs, giro em graus)
	Heist = { Seconds = 1.5, Radius = 12, Height = 5, Turn = 200 },
	-- estabelecimento novo: mostra o lugar, devagar para perto
	-- A câmera mira o Register (o balcão fica no fundo, na mesma linha da porta). Offset = { x, altura, recuo }: o recuo
	-- (sempre positivo) é aplicado para o lado da pista, qualquer que seja o lado da loja; com 88 de recuo, 6 de altura
	-- e -16 de lado (a loja da Task 16c, 4/3 da Task 6) a linha câmera-caixa passa pela porta, por baixo do toldo
	-- (conferido em test_builder.py).
	-- Near = quanto do Offset vale na loja que tem um prédio do outro lado da rua (a mesma linha, mais perto): com 0,75 a câmera do Posto
	-- começa em cima da pista, e não dentro do Museu do Sol
	Show = { Seconds = 2, Offset = { -16, 6, 88 }, Near = { Posto = 0.75 }, LookUp = 1, Push = 0.25, Caption = true },
	-- a viagem pelo bueiro (dura a viagem do servidor): até Dive da cena a câmera mergulha no buraco e a tela escurece, até Gate é o
	-- túnel (Rings anéis passando), e dali abre na saída; se o servidor demora a pôr o jogador lá, espera até Hold s no escuro
	-- o mergulho: a câmera fica Back studs atrás e Eye acima do buraco, mirando Aim acima dele, até Plunge (parte do Dive), e aí entra
	-- atrás do boneco; Near = a esta distância da saída o jogador já chegou
	Sewer = { Dive = 0.3, Gate = 0.64, Hold = 1.2, Back = 7, Eye = 7.5, Aim = 2.5, Plunge = 0.55, Near = 14, Rings = 7, Ring = { 74, 104, 120 }, Water = { 92, 190, 236 }, Drops = 6 },
	-- despistou a polícia: o letreiro e a câmera se afastando (Pull = quantas vezes mais longe, Up = studs mais alto) e voltando
	Escaped = { Seconds = 1.5, Pull = 0.75, Up = 2.5, Size = 84, Y = 0.28, Fade = 0.3 },
}

-- As cenas curtas que reagem ao jogo (StarterPlayerScripts/Scenes): tudo aparece e some, só na tela de quem vê, e nada mexe em prêmio, preço,
-- tempo ou dificuldade. Tempos em s, distâncias em studs, telas em pixels da referência (1280 x 720). Os lugares para o dono trocar por animação
-- e efeito dele estão em docs/animacoes-do-dono.md.
-- 1. Melhorou a base (BaseUp; contas no Shared/BaseUpRules): a peça antiga treme (Shake), some num puf (Puff), a nova cai do alto (Fall), quica
-- como borracha (Bounce) e solta notas e luz; a câmera olha mais Stay. Kinds = o que cada compra troca: Names = o começo do nome dos filhos do
-- Built; Film = os níveis em que a câmera vai até lá (a primeira vez e os grandes); Height = de que altura cai; Hop = o pulo; Spread = quanto
-- alarga ao amassar; Eye = a câmera (Far = distância, em partes do tamanho da peça, mais Add; Up = graus para baixo). Wait = a base nova tem
-- tanto tempo para chegar do servidor; Panel = com um painel aberto, a festa espera ele fechar no máximo isto; Near = as luzes da esteira a até
-- isto dela somem junto.
Config.BaseUp = {
	Shake = 0.42, Puff = 0.14, Fall = 0.42, Bounce = 0.62, Stay = 0.5, Wait = 2, Panel = 6, Near = 14,
	Tilt = 3.2, Jolt = 0.16, -- a antiga tremendo: graus e studs
	Blend = 0.3, Out = 0.45, Fov = 58, Drift = 12, Push = 0.14, Quake = 0.55, -- a câmera: entra, volta, lente, gira (graus), chega perto (parte) e treme na batida
	Kinds = {
		-- a base inteira sobe de nível: caem do céu só as peças que chegam agora (BaseUpRules.Pick); View = o tamanho do que a câmera enquadra (a altura é a do prédio)
		Level = {
			Names = { "Tower", "House", "Casa", "Door", "Porta", "Locks", "Trava", "Fence", "Gate" }, Film = { 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30 },
			Height = 60, Hop = 2.2, Spread = 0.12, Eye = { Far = 0.95, Add = 14, Up = 15 }, Notes = 30, Puffs = 10, View = { 52, 62 },
		},
		House = { Names = { "House", "Casa", "Door", "Porta", "Locks", "Trava" }, Film = { 2, 3, 4 }, Height = 52, Hop = 2.2, Spread = 0.45, Eye = { Far = 1.05, Add = 10, Up = 17 }, Notes = 26, Puffs = 7 },
		Fence = { Names = { "Fence", "Gate" }, Film = { 1, 3 }, Height = 30, Hop = 1.6, Spread = 0.03, Eye = { Far = 0.72, Add = 12, Up = 36 }, Notes = 24, Puffs = 8 },
		Farm = { Names = { "Mint", "FarmMachine" }, Film = { 2, 5, 10 }, Height = 34, Hop = 1.8, Spread = 0.6, Eye = { Far = 1.1, Add = 11, Up = 18 }, Notes = 22, Puffs = 3 },
		Treadmill = { Names = { "Treadmill" }, Film = { 2, 5 }, Height = 30, Hop = 1.6, Spread = 0.6, Eye = { Far = 1.1, Add = 11, Up = 18 }, Notes = 16, Puffs = 3 },
	},
	-- a casa inteira de um ladrão rival, ou de quem está fora do jogo (Config.Neighbors), que cai do céu e some; mais longe que Far, só aparece. Dust = a poeirona da
	-- batida, em volta do terreno todo; Cloud = a nuvem dos gráficos leves, que não têm a queda (largura, altura e fundo); With = o que outras telas põem no
	-- terreno (até Lot studs do meio) e chega junto com ela
	Guest = { Height = 70, Hop = 2.4, Spread = 0.04, Puffs = 17, Far = 330, Cloud = { 50, 14, 62 }, With = { TreadmillView = true, RevengePoster = true }, Lot = 62,
		Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 5, Life = 1.1, Speed = 21, Spread = 34, Size = { 3.2, 9.5 }, Alpha = 0.22, Color = { 238, 222, 196 }, Glow = 0.05, Rise = 3, Drag = 3.4 } },
	-- a máquina de dinheiro dentro de casa: a tela pisca em Cut s (na ida e na volta), a câmera olha a antiga Look s antes do tremor; quem entra em
	-- casa com uma festa esperando a vê Wait s depois de a cena da porta acabar. A nova brota com Small do tamanho e termina de crescer em Sprout
	-- da queda. Part = quanto do anel e das notas; Out e Up = as notas, sem passar da parede nem do teto
	Room = { Cut = 0.16, Look = 0.22, Wait = 0.6, Small = 0.25, Sprout = 0.55, Part = 0.7, Out = { 4, 9 }, Up = { 16, 25 } },
	LowNotes = 0.4, -- a parte das notas com gráficos baixos
	Note = { Size = { 1.5, 0.06, 0.76 }, Color = { 70, 201, 107 }, Face = { 216, 247, 200 }, Life = 1.7, Up = { 20, 34 }, Out = { 6, 17 }, Fall = 40, Drag = 1.4 },
	Light = { Color = { 255, 226, 140 }, Brightness = 5, Time = 0.55 },
	Ring = { Time = 0.5, Grow = 1.7, Color = { 255, 236, 170 } },
	Smoke = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 9, Life = 0.7, Speed = 10, Spread = 180, Size = { 2.4, 5.6 }, Alpha = 0.15, Color = { 255, 250, 240 }, Glow = 0.15, Rise = 5, Drag = 4 },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 5, Life = 0.6, Speed = 20, Spread = 16, Size = { 1.4, 4 }, Alpha = 0.3, Color = { 238, 222, 196 }, Glow = 0.05, Rise = 2, Drag = 5 },
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 34, Life = 0.9, Speed = 30, Spread = 180, Size = { 1, 0 }, Alpha = 0, Color = { 255, 214, 84 }, Glow = 1, Rise = -18, Drag = 2 },
}

-- A foto da delegacia (StarterPlayerScripts/MugShot; a escolha do crime no Shared/MugRules): derrubado com o malote pela polícia ou pelo segurança, a
-- pessoa vê a própria ficha enquanto está no chão (Combat.KnockTime): Wait s depois da queda o clarão, a foto cai na tela, o carimbo bate em
-- Stamp e ela sai em Life (ou num toque, depois de Grace). Every = no máximo uma a cada tantos segundos. W e H são da foto inteira e Window o
-- buraco dela (os dois na medida de 1280 x 720); Pose = os braços que seguram o papelão (as convenções do BodyClips, em graus).
Config.MugShot = {
	Every = 240, Wait = 0.4, Life = 2.1, Stamp = 0.62, Out = 0.2, Grace = 0.25, Flash = 0.34, DisplayOrder = 24,
	W = 430, H = 468, Window = { 40, 40, 350, 245 }, Y = 0.48, Tilt = -4,
	Pose = {
		Root = { 0, 0, 0, 0, 0, 0 }, Waist = { 3, 0, 3 }, Neck = { -7, 0, -9 },
		RightShoulder = { 34, 0, -4 }, RightElbow = { 66, 0, 0 }, RightWrist = { 0, 0, 0 },
		LeftShoulder = { 34, 0, 4 }, LeftElbow = { 66, 0, 0 }, LeftWrist = { 0, 0, 0 },
	},
	Plate = { Wide = 0.36, Tall = 0.54, Lean = 2.5, Grip = 0.4, In = 0.36 }, -- o papelão pendurado nas mãos: sobra dos lados (studs), a altura em partes da largura, torto
	-- (graus), quanto abaixo delas fica o meio dele (em partes da altura) e quanto a mão passa na frente dele
	Lens = 24, Top = 0.3, Foot = 0.14, -- a lente da foto; a folga acima da cabeça e embaixo do papelão (studs)
	Coxinha = 0.5, -- a régua da parede é uma pilha de coxinhas: a altura de cada uma (studs)
	Card = { 214, 164, 104 }, Tape = { 246, 238, 206 }, Ink = { 44, 34, 52 }, Loss = { 214, 40, 57 }, Pen = { 38, 74, 160 },
	Wall = { { 176, 196, 206 }, { 128, 152, 170 } },
}

-- A câmera de segurança (StarterPlayerScripts/VaultCam; as contas no Shared/VaultCamRules). Abriram o cofre da pessoa: uma TV velha com palha de aço na
-- antena aparece no canto direito por Life s e mostra o ladrão (o boneco de verdade dele) enchendo os braços, reparando na câmera e dando
-- tchauzinho. Near = a pessoa já está a menos de tantos studs do cofre: ela vê ao vivo, sem TV; Every = segundos entre duas vezes.
-- On = quanto o chuvisco leva para virar imagem; Off = a imagem encolhendo até o pontinho; Speck = os riscos do chuvisco (quantos e a cada quanto
-- tempo mudam); W, H, Screen e Y na medida de 1280 x 720 (Y = abaixo da linha do relógio das lojas); Eye e Look = onde a câmera fica, com o cofre
-- no zero e a frente dele em +Z; Stand = onde o ladrão fica; Clip = o que ele faz (as convenções do BodyClips), e Still = o quadro do "menos movimento".
-- Open = para quem rouba: a porta do cofre abre Turn graus em Time s, a luz bate no rosto e ela fecha sozinha em Life s.
Config.VaultCam = {
	Life = 3.2, Near = 20, Every = 6, On = 0.4, Off = 0.22, DisplayOrder = 18, W = 306, H = 206, Y = 104, Margin = 14, Screen = { 14, 14, 226, 158 },
	Speck = { Count = 26, Every = 0.07 }, Lens = 50, Eye = { -3.7, 6.9, -4.6 }, Look = { 0.1, 4, 3.1 }, Stand = { 0.1, 3.1 }, Still = 2.35, Date = "01/01/2000 00:0", -- o relógio que ninguém nunca acertou
	Case = { 122, 74, 46 }, CaseDark = { 84, 48, 32 }, Panel = { 206, 198, 180 }, Tape = { 246, 238, 206 }, Ink = { 44, 34, 52 }, Rec = { 255, 59, 48 }, Tint = { 196, 236, 208 },
	Wall = { 196, 184, 162 }, Floor = { 120, 96, 78 }, Rug = { 176, 58, 52 }, Glow = { 255, 214, 110 }, Cash = { 74, 200, 96 },
	Clip = {
		Length = 3.2, Priority = 3, In = 0, Out = 0,
		Keys = {
			{ T = 0, Pose = {
				Waist = { -22, 0, 0 }, Neck = { -6, 0, 0 }, RightShoulder = { 78, 0, -6 }, RightElbow = { 12, 0, 0 }, LeftShoulder = { 30, 0, -4 }, LeftElbow = { 74, 0, 0 },
				RightHip = { 4, 0, 6 }, LeftHip = { 4, 0, -6 }, Root = { 0, 0, 0, 0, 0, 0 },
			} },
			{ T = 0.32, Ease = "InOut", Pose = { Waist = { -26, -16, 0 }, Neck = { -4, 10, 0 }, RightShoulder = { 30, 0, 4 }, RightElbow = { 86, 0, 0 }, LeftShoulder = { 82, 0, 6 }, LeftElbow = { 8, 0, 0 } } },
			{ T = 0.64, Ease = "InOut", Pose = { Waist = { -28, 16, 0 }, Neck = { -4, -10, 0 }, RightShoulder = { 84, 0, -6 }, RightElbow = { 8, 0, 0 }, LeftShoulder = { 30, 0, -4 }, LeftElbow = { 86, 0, 0 } } },
			{ T = 0.96, Ease = "InOut", Pose = { Waist = { -26, -16, 0 }, Neck = { -4, 10, 0 }, RightShoulder = { 30, 0, 4 }, RightElbow = { 92, 0, 0 }, LeftShoulder = { 82, 0, 6 }, LeftElbow = { 8, 0, 0 } } },
			{ T = 1.28, Ease = "InOut", Pose = { Waist = { -14, 0, 0 }, Neck = { -2, 0, 0 }, RightShoulder = { 44, 0, -8 }, RightElbow = { 96, 0, 0 }, LeftShoulder = { 44, 0, 8 }, LeftElbow = { 96, 0, 0 } } },
			-- reparou: para, levanta a cabeça para a lente
			{ T = 1.5, Ease = "Out", Pose = { Waist = { 4, 6, 0 }, Neck = { 12, 26, 0 }, RightShoulder = { 40, 0, -8 }, RightElbow = { 100, 0, 0 }, LeftShoulder = { 44, 0, 8 }, LeftElbow = { 98, 0, 0 } } },
			{ T = 1.9, Ease = "Linear", Pose = { Waist = { 5, 7, 0 }, Neck = { 13, 27, 0 }, RightShoulder = { 40, 0, -8 }, RightElbow = { 100, 0, 0 }, LeftShoulder = { 44, 0, 8 }, LeftElbow = { 98, 0, 0 } } },
			-- e dá tchauzinho
			{ T = 2.1, Ease = "Out", Pose = { Waist = { 4, 14, 4 }, Neck = { 12, 22, -10 }, RightShoulder = { 158, 0, 34 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 46, 0, 8 }, LeftElbow = { 100, 0, 0 } } },
			{ T = 2.32, Ease = "InOut", Pose = { Waist = { 4, 14, 4 }, Neck = { 12, 22, -10 }, RightShoulder = { 160, 0, 4 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 46, 0, 8 }, LeftElbow = { 100, 0, 0 } } },
			{ T = 2.54, Ease = "InOut", Pose = { Waist = { 4, 14, 4 }, Neck = { 12, 22, -10 }, RightShoulder = { 158, 0, 36 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 46, 0, 8 }, LeftElbow = { 100, 0, 0 } } },
			{ T = 2.76, Ease = "InOut", Pose = { Waist = { 4, 14, 4 }, Neck = { 12, 22, -10 }, RightShoulder = { 160, 0, 4 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 46, 0, 8 }, LeftElbow = { 100, 0, 0 } } },
			{ T = 2.98, Ease = "InOut", Pose = { Waist = { 4, 14, 4 }, Neck = { 12, 22, -10 }, RightShoulder = { 158, 0, 34 }, RightElbow = { 24, 0, 0 }, LeftShoulder = { 46, 0, 8 }, LeftElbow = { 100, 0, 0 } } },
			{ T = 3.2, Ease = "InOut", Pose = {
				Waist = { 4, 14, 4 }, Neck = { 12, 22, -10 }, RightShoulder = { 160, 0, 6 }, RightElbow = { 20, 0, 0 }, LeftShoulder = { 46, 0, 8 }, LeftElbow = { 100, 0, 0 },
				RightHip = { 4, 0, 6 }, LeftHip = { 4, 0, -6 }, Root = { 0, 0, 0, 0, 0, 0 },
			} },
		},
	},
	Open = { Turn = 112, Time = 0.3, Life = 1.7, Grab = 1.1, Light = { Color = { 255, 212, 110 }, Brightness = 7, Range = 18, Angle = 110 }, Notes = 7 },
}

-- A porta da sala das câmeras (StarterPlayerScripts/StaffDoor), por onde o reforço entra e sai. Tudo em segundos: escancara em Fast, fica até Hold, fecha em Close e
-- assenta em Settle; na volta dele abre em Slow e fica até HoldOut. Turn = quantos graus; Half = a meia largura da folha; Light = quanto a luz de cima pisca, Blink vezes por
-- segundo; Far = studs da câmera; Bang = a pancada (volume e rapidez do som quando abre e quando fecha)
Config.StaffDoor = {
	Turn = 108, Half = 2.3, Fast = 0.16, Hold = 1.15, Slow = 0.3, HoldOut = 1.3, Close = 0.3, Settle = 0.5, Light = 3, Blink = 2.6, Far = 140, Shake = 0.25,
	Bang = { Sound = "Hit_PeDeCabra", Open = { 0.45, 0.7 }, Shut = { 0.35, 0.55 } },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 9, Life = 0.6, Speed = 9, Spread = 45, Size = { 0.6, 2 }, Alpha = 0.45, Color = { 210, 214, 240 }, Glow = 0.1, Rise = 1, Drag = 4 },
	-- a da rua, por dentro da casa: Size = a folha (largura, altura); Street = a luz lá de fora; Reach = de que salão é o aviso (studs até o meio da porta); e, por
	-- nível da casa, quanto a folha fica para fora da parede (Out) e as cores dela, iguais às da porta do cenário
	Home = {
		Size = { 5.9, 8.45 }, Street = { 50, 70, 96 }, Reach = 9,
		Looks = {
			{ Out = 0.34, Leaf = { 226, 56, 50 }, Panel = { 255, 142, 50 }, Knob = { 255, 204, 58 } },
			{ Out = 0.34, Leaf = { 44, 112, 206 }, Panel = { 160, 214, 236 }, Knob = { 255, 204, 58 } },
			{ Out = 0.1, Leaf = { 70, 176, 116 }, Panel = { 56, 150, 98 }, Knob = { 196, 196, 214 } },
			{ Out = 0.1, Leaf = { 142, 14, 44 }, Panel = { 118, 10, 36 }, Knob = { 255, 200, 62 } },
		},
	},
}

-- Os atendentes dos balcões (StarterPlayerScripts/Clerks; as contas no Shared/CounterRules): um por loja, com a cara e a mania dele (as fichas são o Config.ClerkLook,
-- das lojinhas, e o Config.VendorLook, das lojas grandes). Só a tela de quem está perto os desenha; nos gráficos leves, nunca. Nada do roubo muda por causa deles.
--   Far     studs da câmera ao balcão até onde ele aparece; à vista, só some Slack studs depois, para não piscar na beira        Near   alguém a tantos studs dele: cumprimenta
--   Again   (s) quem foi embora e voltou depois disto é cumprimentado de novo        Grudge   (s) quem acabou de roubar e fica por perto o deixa escondido
--   Peek    escondido, espia a cada tantos segundos              Calm   (s) sem roubo, sem alarme e sem o ladrão por perto: levanta
--   Alarm   (s) quanto o alarme (que dura mais) o segura escondido            Rival  um ladrão rival enchendo o saco a tantos studs dele: é assalto
--   Time    (s) a duração de cada clipe, se ele não disser       Think  (s) de quanto em quanto tempo ele olha em volta
--   Gaze    a cabeça acompanha quem está a Far studs: até Turn graus para o lado e Tilt para cima ou para baixo, Share do caminho, na rapidez Speed
--   Puff    a poeirinha (a farinha do padeiro): a cor vem da ficha
Config.Counter = {
	On = true, Far = 85, Slack = 8, Near = 14, Again = 25, Grudge = 40, Peek = { 2.5, 5 }, Calm = 3, Alarm = 14, Rival = 40, Think = 0.1,
	Time = { Greet = 1.4, Scare = 0.5, Peek = 2.2, Rise = 0.9 },
	Gaze = { Far = 26, Turn = 50, Tilt = 14, Share = 0.6, Speed = 5 },
	Puff = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 7, Life = 0.7, Speed = 2.2, Spread = 60, Size = { 0.35, 1.1 }, Alpha = 0.35, Glow = 0.1, Rise = 0.6, Drag = 3 },
}

-- O povo reage ao alarme (StarterPlayerScripts/Crowd, contas no Shared/CrowdRules): só na tela de quem está a até Near studs da porta da loja, com os
-- bonecos que já existem, e tudo some. Nada disto cobra, paga ou segura ninguém.
--   Clerk   o atendente pula atrás do balcão de mãos para o alto, tremendo (clipe HandsUp), fica Time segundos e se abaixa. O balcão das lojas grandes é
--           alto: ele sobe em engradados (Crate) até aparecer Show studs dele. Fica a Beside studs do caixa, Gap studs atrás do balcão. Espera a cena de
--           quem está roubando acabar (no máximo Wait segundos). Na Pastelaria não aparece ninguém novo: o pasteleiro de sempre é que corre de braço
--           para cima, depois da cena
--   Walker  o pedestre que foge corre do jeito dele (sem jeito próprio, de braço para cima: clipe Panic por cima da corrida)
--   Dog     o cachorro de quem passeia pula latindo
--   Mood    ninguém fala com texto na tela (dono, 24/12): só um desenhinho em cima da cabeça, do módulo Mood (o tamanho e os limites são do
--           Config.Mood). Até Scare segundos do alarme é o susto, depois o grito; se for o item da raridade Rarity que estão levando, quem passa filma
--           com o celular. Up = studs acima do meio da cabeça; Dog = acima do chão, no cachorro; Front = só quem está na frente da câmera, para não
--           gastar a vez fora da tela
Config.Crowd = {
	Near = 110,
	Every = 9, -- a mesma loja não faz tudo de novo antes disto
	Wait = 9,
	Clerk = { Time = 5.2, Rise = 0.3, Drop = 0.28, Over = 0.16, Show = 3, Gap = 1.5, Beside = 1.6, Edge = 0.9, Box = { 2.2, 4.6, 1.8 } },
	Crate = { H = 1.7, W = 2.6, D = 2.1, Colors = { { 214, 58, 48 }, { 250, 190, 50 } }, Bottle = { 92, 60, 40 } },
	Walker = { Time = 9, Tick = 0.12 },
	Dog = { Time = 5, Near = 90, Jump = 1.1, Rate = 2.6 },
	Mood = { Scare = 1.2, Up = 2, Dog = 3.6, Front = 0.75, Rarity = "Lendario" },
}

-- O desenhinho em cima da cabeça de quem é da cidade (StarterPlayerScripts/Mood; as contas no Shared/MoodRules). Pedido do dono (24/12/2026): ninguém da
-- rua fala com texto, que enche a tela; só um desenho pequeno, sem balão, quando acontece alguma coisa.
--   Size, Least, Most  o lado dele (px na referência de 1280x720) e os limites na tela de verdade (px)
--   Time, In, Fade     quanto fica, quanto leva para entrar e para sumir (s); Gap = o respiro entre dois, na tela inteira (s)
--   Far                até onde aparece (studs); High = a altura em cima da peça e Rise = quanto sobe enquanto fica (studs)
--   Icons              o nome do desenho no Shared/AssetIds; sem ID, nada aparece
Config.Mood = {
	Size = 44, Least = 30, Most = 56, Time = 1.1, In = 0.18, Fade = 0.22, Gap = 6, Far = 45, High = 2.4, Rise = 0.7,
	Icons = { Susto = "mood_susto", Grito = "mood_grito", Celular = "mood_celular", Bravo = "mood_bravo", Suor = "mood_suor", Algema = "mood_algema",
		Bronca = "cao_bronca" } :: { [string]: string }, -- o cachorro da casa, rosnando
}

-- O boneco vivo (StarterPlayerScripts/LiveBody; quem decide o que ele faz é o Shared/LiveRules): parado After segundos, conta notas, joga moeda ou olha para os
-- lados (Acts = quanto dura cada uma; 0 = o clipe inteiro), e de novo a cada Gap segundos. Dentro da loja, antes do alarme, anda na ponta dos pés. Com
-- o fôlego abaixo de Winded.Low (parte do total), mãos no joelho até passar de Winded.High. Caiu Roll.Fall studs ou mais: cambalhota. Para na hora
-- com malote, golpe, skate, esteira, esconderijo ou nocaute, e nada disto roda com "menos movimento". Near = até onde vale para os outros
-- jogadores (gráficos baixos: só o da própria pessoa); Move = acima desta velocidade (studs/s) ele está andando; Treadmill = perto assim da
-- esteira ele está treinando. Com arma na mão ele só olha para os lados.
Config.LiveBody = {
	Tick = 0.1, Near = 70, Move = 1.5, Treadmill = 8,
	After = 7, ShopAfter = 1.8, Gap = { 6, 12 },
	Acts = { CountCash = 4.5, CoinFlip = 1.8, LookAround = 2.8 },
	TipToe = { Stride = 9, Slowest = 0.9, Fastest = 2.4, Step = 0.3 }, -- studs por volta do clipe; a velocidade dele anda de Step em Step
	Winded = { Low = 0.3, High = 0.55 },
	Roll = { Fall = 22, Falling = 12, Landed = 4, Warp = 260, Time = 0.74 }, -- Warp = mais rápido que isto não é queda, é o jogo levando a pessoa a outro lugar
	Wad = { Size = { 0.95, 0.36, 0.5 }, Bill = { 0.95, 0.05, 0.5 }, Color = { 70, 201, 107 }, Band = { 250, 236, 190 } },
	Coin = { Size = 0.62, Thick = 0.12, Color = { 255, 200, 61 }, Out = 0.34, Back = 1.14, High = 3.4, Spin = 5 },
}

-- A comemoração da entrega (StarterPlayerScripts/Cheer; a escolha no Shared/CheerRules): quanto mais dinheiro, maior a festa; item raro sobe junto (Rarity).
-- From = a partir de quanto dinheiro; Stand = só com a pessoa parada (espera Settle segundos; se ela não para, vai a festa número Else); Notes = notas voando.
-- Quem anda corta a que é parada. Não tira a câmera nem o controle, e não toca com menos movimento, nocaute, skate ou alguém atrás.
Config.Cheer = {
	Settle = 1.4, Leave = 0.35,
	Tiers = {
		{ Clip = "CheerPunch", From = 0, Notes = 5, At = 0.2 },
		{ Clip = "CheerRain", From = 250, Notes = 26, At = 0.18, Stand = true, Else = 1 },
		{ Clip = "KneeSlide", From = 2500, Notes = 16, At = 0.24 },
		{ Clip = "ChineloDance", From = 20000, Notes = 30, At = 1.6, Stand = true, Else = 3, Prop = "Chinelo" },
	},
	Rarity = { Raro = 2, Epico = 3, Lendario = 4 },
	Sandal = { Size = { 0.5, 0.16, 1.2 }, Color = { 52, 120, 230 }, Strap = { 250, 250, 250 }, Speed = { 0, 30, 9 }, Spin = { 9, 3, 0 }, Life = 1.6 },
	Others = 7, -- a comemoração dos outros: o soco no ar de quem está a até tantos studs do dinheiro caindo
}

-- O nome da zona na primeira vez que a pessoa entra nela (StarterPlayerScripts/ZoneTitle): In + Hold + Out segundos, sem travar nada. Só com a pessoa em paz
-- (senão espera a próxima vez); Tip = a linha da planta que as lojas de lá dão.
Config.ZoneTitle = {
	Check = 0.4, In = 0.22, Hold = 1.5, Out = 0.3, Y = 0.36, W = 760, DisplayOrder = 21,
	Name = 92, Joke = 30, Tip = 24, Tilt = -3, Paper = { 246, 238, 206 }, Ink = { 44, 34, 52 },
	Colors = { { 120, 214, 98 }, { 74, 208, 236 }, { 255, 176, 70 }, { 238, 96, 214 }, { 255, 214, 84 }, { 116, 186, 255 } },
}

-- A cena de abertura (StarterPlayerScripts/Opening; as contas no Shared/OpeningRules): a fuga da polícia que passa uma vez, para quem entra
-- pela primeira vez (Tutorial = 0). Começa na imagem da tela de carregamento (o letreiro aceso), passa por baixo dele, atravessa a avenida,
-- rouba a joalheria, foge, some no bueiro, sai na frente da própria base e a câmera dá a volta até virar a do jogo, sem corte e sem JOGAR.
-- Tudo só na tela dele, no mapa de verdade. O nome do jogo é o próprio letreiro: nada de logo por cima, nem palavra grande, nem clarão.
-- Prepare = o máximo que espera montar os bonecos (s; ainda debaixo da tela de carregamento); TitleStay = se a cena falhar no meio, o título
--   de sempre fecha sozinho depois de tanto (s); Late = depois do fim, quanto a última imagem ainda espera o boneco nascer (s);
-- Clock = a hora do dia da cena inteira (e do título), e Ease = em quanto tempo a luz volta à hora do jogo depois do fim (s); Bar = as faixas
--   pretas (parte da altura); Caption = a legenda: o tamanho da letra e quanto leva para entrar e sair (s);
-- Siren = de quanto em quanto tempo o giroflex troca de lado, e Glow = a luz dele; Fill = a luz que anda com ele na avenida;
-- Cops = os policiais; Bag = o saco nas costas (tamanho, e o lugar do fundo dele no tronco); Cover = a nuvem da troca cobre o boneco em tanto (s);
-- Eye = a câmera do Roblox atrás de quem acabou de nascer (Back studs, Up acima do meio do boneco, Tilt graus para baixo): a cena acaba nela.
-- Shots = os quadros, na ordem:
--   Time (s); Still = o segundo mostrado com "menos movimento" (tudo parado); Caption = { de, até }: a hora da legenda ("Essa é a sua base");
--   Shake = a tremida (studs); Light = em quem a luz da avenida fica (sem ele: no ladrão); Shop = a loja com a porta aberta desde o começo
--   Base = as posições são do terreno da pessoa (x = direita e -z = a casa, para quem chega pela praça), e não do mundo
--   Join = emenda no quadro anterior sem corte (a mesma câmera segue andando)
--   Camera = { { segundo, posição, alvo, lente, tombo }, ... }, uma curva só; Star = quem não pode sair da tela em pé ({ x, z })
--   Actors: Path = { segundo, x, y, z, giro? }; Hop = { de, até, altura } no ar; Clips = Shared/BodyClips
--   Props = os modelos do Blender que entram só na cena: Path com o giro no fim (90 = anda para -X), Turn = o giro que deixa a frente do modelo
--     para onde ele vai, Tilt = { bico, asa }, Spin = { peça, ponto, eixo, voltas por segundo } (o spin_axes do models.json); Optional = a cena
--     passa sem ele
--   Smoke, Sparks e Cash = a fumaça dos pneus, as faíscas e as notas que caem do saco: Who = de quem saem (as contas no OpeningRules)
--   Lid = a tampa do bueiro; Beam = o farol do helicóptero: Who e At = de onde sai, Path = por onde o círculo de luz passa, Wide = o raio dele
--   Wail = o volume da sirene (vezes o de sempre), ou { { segundo, volume, tom }, ... }; Alarm = desde que segundo a borda vermelha pulsa, e
--     Lamps = as luzes vermelhas dele; Land = nos últimos segundos a câmera vai virando a do jogo;
--   Swap = a nuvem que troca o ator pelo boneco de verdade (o From da fumaça dela é o mesmo)
Config.Opening = {
	Prepare = 4, TitleStay = 6, Late = 5, Clock = 19.4, Ease = 2.5, DisplayOrder = 29, Bar = 0.06, Caption = { Size = 30, Fade = 0.25 },
	Theme = { Volume = 0.6, Fade = 0.6, Ring = 4 }, -- a música (art/sons/entrada.py): Fade = some em tanto tempo (s) para quem pula; Ring = até quando o último acorde pode soar
	Siren = 0.3, Glow = { Range = 24, Brightness = 3 }, Fill = { Color = { 255, 233, 207 }, Range = 28, Brightness = 1.2 },
	Flood = { Color = { 255, 222, 190 }, Range = 38, Brightness = 2.2, At = { { 29, 15, -12 }, { 29, 15, 12 } } }, -- os refletores do letreiro: o sol se põe atrás dele
	Cops = 3, Bag = { Scale = 1.45, At = { 0, -1.18, 1.45 } }, Cover = 0.07, Eye = { Back = 12.5, Up = 1.5, Tilt = 15 },
	Scale = { Viatura = 1.45 }, -- quantas vezes o modelo do Blender (a viatura, no tamanho do mapa: Police.Post.Scale); o resto fica como veio
	Pool = { Puffs = 66, Sparks = 22, Cash = 32 }, -- quantas nuvens, faíscas e notas a cena tem guardadas ("gráficos leves": metade)
	Note = { 1.5, 0.09, 0.8 },
	Shots = {
		{ -- o letreiro: a imagem da tela de carregamento, agora viva; a câmera passa por baixo dele e atravessa a avenida inteira num fôlego
			Id = "letreiro", Time = 3.1, Still = 0, Wail = { { 0, 0, 1 }, { 1.9, 0, 1 }, { 3.1, 0.8, 1 } }, Shake = 0.03, Sounds = { { 0.5, "Flight" } },
			Camera = {
				{ 0, { 10, 3.4, -3.5 }, { 46, 19.5, 0.6 }, 70, 0 },
				{ 0.5, { 10.6, 3.45, -3.4 }, { 46.4, 19.3, 0.6 }, 70, 0 },
				{ 1.05, { 34, 5.4, -1.4 }, { 92, 13, 0.2 }, 76, 0 },
				{ 1.35, { 72, 6.6, -0.4 }, { 160, 9, 0 }, 84, 0 },
				{ 2.7, { 860, 7.6, 0 }, { 960, 8, 0.4 }, 94, 0 },
				{ 3.1, { 1112, 8, 3 }, { 1196, 8.4, 10 }, 90, 0 },
			},
			Actors = {},
		},
		{ -- a saída: a câmera freia na porta com o alarme tocando, e ele pula por cima dela com o saco, as notas voando
			Id = "saida", Time = 1.85, Still = 1.66, Join = true, Shop = "Joalheria", Alarm = 0, Wail = { { 0, 0.8, 1 }, { 0.3, 1, 1 } }, Shake = 0.05,
			Lamps = { { 1185, 13, 31 }, { 1205, 13, 31 }, { 1195, 12, 47 } },
			Sounds = { { 0.3, "Heist" }, { 1.35, "Boing" } },
			Camera = {
				{ 0, { 1112, 8, 3 }, { 1196, 8.4, 10 }, 90, 0 },
				{ 0.38, { 1190, 3, 18 }, { 1195.6, 6.2, 35 }, 72, 5 },
				{ 0.62, { 1197, 1.5, 22.2 }, { 1195, 5.4, 37 }, 62, 5 },
				{ 1.2, { 1197.2, 1.2, 22.8 }, { 1195, 6.4, 33 }, 64, 3 },
				{ 1.66, { 1196.8, 1, 22.8 }, { 1194.9, 11.2, 28.8 }, 74, -2 },
				{ 1.85, { 1196.7, 1, 22.8 }, { 1194.9, 12.6, 26.8 }, 78, -4 },
			},
			Actors = { { Who = "Robber", Path = { { 0, 1196, 0.3, 50 }, { 1.2, 1195.3, 0.3, 33.4 }, { 2.25, 1194.8, 0.12, 15 } }, Hop = { { 1.33, 2.27, 5.2 } },
				Clips = { { Name = "Leap", T = 1.29, Seconds = 0.92 } } } },
			Cash = { { Who = "Robber", From = 0.2, To = 1.85, Every = 0.055, Life = 1.6, At = { { 0, 4.2, 1.4 } }, Up = 13, Back = 9, Wide = 9, Fall = 5.5, Floor = 0.36 } },
		},
		{ -- a perseguição: a câmera corre ao lado, e duas viaturas entram derrapando
			Id = "fuga", Time = 1.7, Still = 1.45, Wail = 1, Shake = 0.07,
			Camera = {
				{ 0, { 1155, 2.4, -9.4 }, { 1166, 4.6, 2.4 }, 56, 4 },
				{ 1.1, { 1134.5, 2.75, -9.4 }, { 1145.6, 4.4, 1.9 }, 54, 0 },
				{ 1.7, { 1122.5, 3, -9.5 }, { 1133.9, 4.25, 1.9 }, 52, -2 },
			},
			Actors = {
				{ Who = "Robber", Path = { { 0, 1162, 0.12, 1 }, { 1.25, 1138, 0.12, -1.2 }, { 2.5, 1114, 0.12, 0.6 } } },
				{ Who = "Cop1", Path = { { 0, 1174, 0.12, 4.2 }, { 2.5, 1124.5, 0.12, 4.2 } } },
				{ Who = "Cop2", Path = { { 0, 1177.5, 0.12, -1 }, { 2.5, 1128, 0.12, -1.4 } } },
				{ Who = "Cop3", Path = { { 0, 1178.6, 0.12, 2.9 }, { 2.5, 1129.6, 0.12, 2.5 } } },
			},
			Props = {
				{ Id = "Viatura1", Model = "Viatura", Turn = 180, Siren = true, Path = { { 0, 1197, 0.12, 6.5, 62 }, { 0.7, 1175, 0.12, 12, 58 }, { 1.4, 1154, 0.12, 11.4, 80 }, { 2.5, 1130.5, 0.12, 10.4, 92 } } },
				{ Id = "Viatura2", Model = "Viatura", Turn = 180, Siren = true, Path = { { 0, 1216, 0.12, -2, 98 }, { 0.8, 1191, 0.12, -7, 128 }, { 1.6, 1165, 0.12, -6.2, 104 }, { 2.5, 1141, 0.12, -6, 90 } } },
			},
			Smoke = {
				{ Who = "Viatura1", From = 0, To = 1.8, Every = 0.045, Life = 0.7, At = { { -2.7, 0.2, 4.3 }, { 2.7, 0.2, 4.3 } }, Size = { 1, 3.2 }, Wide = 1.8, Rise = 1.1 },
				{ Who = "Viatura2", From = 0, To = 1.9, Every = 0.045, Life = 0.7, At = { { -2.7, 0.2, 4.3 }, { 2.7, 0.2, 4.3 } }, Size = { 1, 3.2 }, Wide = 1.8, Rise = 1.1 },
			},
			Cash = { { Who = "Robber", From = 0, To = 1.9, Every = 0.14, Life = 1.4, At = { { 0, 4.2, 1.4 } }, Up = 9, Back = 6, Wide = 5, Fall = 5.5, Floor = 0.2 } },
		},
		{ -- a casca de banana: ele joga, a viatura da frente roda e para na cara da câmera
			Id = "casca", Time = 1.9, Still = 0.62, Light = "Viatura1", Wail = 1, Shake = 0.06, Sounds = { { 0.5, "Slip" }, { 1.5, "Hit_PeDeCabra" } },
			Camera = {
				{ 0, { 1119.5, 1.15, -11.5 }, { 1130.5, 4, 1.5 }, 52, -3 },
				{ 0.8, { 1118.8, 1.2, -12 }, { 1128.5, 3.6, 0 }, 52, 2 },
				{ 1.9, { 1118, 1.6, -12.6 }, { 1124.6, 3, -4 }, 54, 5 },
			},
			Actors = {
				{ Who = "Robber", Path = { { 0, 1135, 0.12, 1.6 }, { 1.9, 1099, 0.12, 4 } } },
				{ Who = "Cop1", Path = { { 0, 1153, 0.12, 7.8 }, { 1.9, 1133, 0.12, 8.6 } } },
				{ Who = "Cop2", Path = { { 0, 1158, 0.12, 9 }, { 1.9, 1138, 0.12, 5 } } },
			},
			Props = {
				{ Model = "CascaBanana", Path = { { 0, 1135.4, 4.6, 1.6, 0 }, { 0.2, 1135.6, 3.2, 1.1, 90 }, { 0.36, 1134.4, 0.12, 0.8, 160 }, { 0.52, 1134.4, 0.12, 0.8, 160 }, { 0.86, 1127, 5.4, -5, 600 }, { 1.25, 1119, 0.12, -15, 900 } } },
				{ Id = "Viatura1", Model = "Viatura", Turn = 180, Siren = true, Path = { { 0, 1158, 0.12, 2.2, 90 }, { 0.5, 1137, 0.12, 1.2, 90 }, { 0.95, 1131.6, 0.12, -0.4, 340 }, { 1.35, 1129.4, 0.12, -2.2, 640 }, { 1.65, 1128.8, 0.12, -2.8, 742 }, { 1.9, 1128.8, 0.12, -2.8, 745 } } },
				{ Id = "Viatura2", Model = "Viatura", Turn = 180, Siren = true, Path = { { 0, 1182, 0.12, -3, 92 }, { 0.8, 1163, 0.12, -3.8, 104 }, { 1.4, 1153, 0.12, -1.8, 140 }, { 1.9, 1151, 0.12, -1.2, 150 } } },
			},
			Smoke = {
				{ Who = "Viatura1", From = 0.48, To = 1.42, Every = 0.03, Life = 0.42, At = { { -3, 0.1, 4.9 }, { 3, 0.1, -4.9 } }, Size = { 0.8, 2.1 }, Wide = 1.6, Rise = 0.4 },
				{ Who = "Viatura1", From = 1.3, To = 1.8, Every = 0.035, Life = 0.55, At = { { -3.7, 0.1, 4.9 }, { 3.7, 0.1, 4.9 } }, Size = { 0.8, 1.9 }, Wide = 1.6, Rise = 0.5 },
				{ Who = "Viatura2", From = 0.5, To = 1.5, Every = 0.06, Life = 0.6, At = { { -2.7, 0.2, 4.3 }, { 2.7, 0.2, 4.3 } }, Size = { 1, 2.9 }, Wide = 1.6, Rise = 1 },
			},
			Sparks = { { Who = "Viatura1", From = 0.5, To = 1.5, Every = 0.02, Life = 0.4, At = { { -2.9, 0.3, -5.8 } }, Speed = 15, Up = 13, Size = 0.9 } },
		},
		{ -- o helicóptero: a câmera desce com ele, o círculo de luz caça, o ladrão some no bueiro da avenida, e os policiais chegam tarde
			Id = "helicoptero", Time = 2.8, Still = 0.75, Wail = 0.5, Shake = 0.04, Star = { 1116, 6 },
			Sounds = { { 1.52, "SewerIn" }, { 2.45, "Whistle" } },
			Camera = {
				{ 0, { 1164, 46, -30 }, { 1136, 20, -5 }, 52, -6 },
				{ 1.1, { 1148, 36, -24 }, { 1122, 12, 1 }, 50, -3 },
				{ 1.9, { 1127, 9.5, -4 }, { 1113.4, 2.4, 8.6 }, 42, 2 },
				{ 2.8, { 1124.5, 5.4, -1.6 }, { 1113.6, 2.9, 9 }, 44, 3 },
			},
			Actors = {
				{ Who = "Robber", Path = { { 0, 1138, 0.12, -6 }, { 0.65, 1125.5, 0.12, 0.5 }, { 1.1, 1119.5, 0.12, 7 }, { 1.5, 1113.4, 0.12, 9 }, { 2.22, 1113.3, 0.12, 9 }, { 2.23, 1113.3, -40, 9 } },
					Clips = { { Name = "SewerDown", T = 1.5, Seconds = 0.72 } } },
				{ Who = "Cop1", Path = { { 0, 1153, 0.12, -9, 128 }, { 1.2, 1134, 0.12, 6, 127 }, { 1.95, 1122, 0.12, 14.5, 100 }, { 2.3, 1116, 0.12, 13.2, 33 }, { 3, 1116, 0.12, 13.2, 33 } },
					Clips = { { Name = "Shrug", T = 2.2, Seconds = 0.6 } } },
				{ Who = "Cop2", Path = { { 0, 1158, 0.12, -5, 127 }, { 1.2, 1136, 0.12, 12, 118 }, { 1.95, 1119.5, 0.12, 19, 96 }, { 2.25, 1112.6, 0.12, 18.2, 50 }, { 2.56, 1110, 0.12, 12.6, -20 }, { 2.7, 1110, 0.12, 12.6, -38 }, { 3, 1110, 0.12, 12.6, -84 } } },
			},
			Props = { { Id = "Helicoptero", Model = "Helicoptero", Optional = true, Siren = true, Turn = 180, Tilt = { -9, -6 }, Path = { { 0, 1144, 26, -10, 74 }, { 1.2, 1131, 25, -2, 60 }, { 3, 1117, 26, 3, 40 } },
				Spin = { { "Rotor", { 0, 6.35, 0.2 }, "y", 3.1 }, { "RotorCauda", { 0, 5.05, -9.7 }, "x", 4.3 } } } },
			Beam = { Who = "Helicoptero", At = { 0, 0.6, 2.9 }, Wide = 5, Path = { { 0, 1131, 0.2, -11 }, { 0.6, 1126, 0.2, 0 }, { 1.05, 1115, 0.2, 1 }, { 1.6, 1108, 0.2, 12 }, { 2.2, 1117, 0.2, 15 }, { 3, 1113, 0.2, 11 } } },
			Lid = { At = { 1113.27, 0.24, 9 }, Keys = { { 0, 0, 0, 0, 0, 0, 0 }, { 1.26, 0, 0, 0, 0, 0, 0 }, { 1.46, -1.7, 1.5, 0.6, 0, 0, 82 }, { 2.05, -1.7, 1.5, 0.6, 0, 0, 82 }, { 2.28, 0, 0, 0, 0, 0, 0 } } },
		},
		{ -- o bueiro da base: ele espia de tampa na cabeça, a viatura passa reto na cara da câmera, e ele pula para fora
			Id = "bueiro", Time = 2.4, Still = 0.5, Base = true, Wail = { { 0, 0.3, 1.04 }, { 0.8, 0.7, 1.05 }, { 1.2, 1, 1 }, { 1.45, 0.6, 0.94 }, { 2.4, 0.2, 0.93 } }, Star = { 0, 46 }, Sounds = { { 1.42, "HideIn" } },
			Camera = {
				{ 0, { 1.6, 2, 57.6 }, { 0, 2.5, 46 }, 32, 2 },
				{ 1.15, { 1.4, 2.1, 57.4 }, { 0, 2.6, 46 }, 31, 0 },
				{ 1.6, { 1.5, 2.4, 58.4 }, { 0, 4.4, 45 }, 48, -1 },
				{ 2.4, { 0.6, 3.6, 60 }, { 0, 5.6, 42 }, 52, 0 },
			},
			Actors = { { Who = "Robber", Path = { { 0, 0, 0, 46, 180 }, { 1.72, 0, 0, 46, 180 }, { 2.05, 0, 0, 45.4, 340 }, { 2.4, 0, 0, 40.5, 360 } },
				Clips = { { Name = "SewerPeek", T = 0, Seconds = 1.4 }, { Name = "SewerUp", T = 1.4, Seconds = 0.86 } } } },
			Props = { { Id = "Viatura1", Model = "Viatura", Turn = 180, Siren = true, Path = { { 0.7, -52, 0, 52.4, -90 }, { 1.7, 40, 0, 52.1, -90 } } } },
			Smoke = { { Who = "Viatura1", From = 0.7, To = 1.7, Every = 0.022, Life = 0.42, At = { { 2.7, 0, 4.9 }, { 2.7, 0, 7.2 } }, Size = { 0.5, 1.5 }, Wide = 1.1, Rise = 0.5, Color = { 236, 224, 194 } } },
			Lid = { At = { 0, 0.14, 46 }, Keys = { { 0, 0, 0.1, 0, 0, 0, 0 }, { 0.2, 0, 1.5, 0, 0, 0, 5 }, { 0.5, 0, 1.5, 0, 0, 0, -6 }, { 0.82, 0, 1.5, 0, 0, 0, 5 }, { 1.02, 0, 0, 0, 0, 0, 0 },
				{ 1.38, 0, 0, 0, 0, 0, 0 }, { 1.75, 3.4, 6, 2, 170, 0, 120 }, { 2.2, 2.6, 0.1, 2.9, 360, 0, 360 } } },
		},
		{ -- a base: a câmera entra atrás dele, bem perto do chão; ele se vira e comemora com a casa acesa atrás, ela sobe dando a volta, ele gira e, no meio
		  -- do giro, já é a pessoa. A volta acaba nas costas dele: já é o jogo, com a praça e o letreiro aceso lá na frente
			Id = "base", Time = 3.1, Still = 1.35, Base = true, Join = true, Land = 0.5, Swap = 2.08, Caption = { 0.6, 2.7 }, Wail = { { 0, 0.2, 0.93 }, { 0.8, 0, 0.93 } }, Sounds = { { 0.95, "LevelUp" }, { 1.92, "Throw" }, { 2.08, "Tchaching" } },
			Camera = {
				{ 0, { 0.6, 3.6, 60 }, { 0, 5.6, 42 }, 52, 0 },
				{ 0.7, { 2.2, 3.2, 40.6 }, { 0, 5, 24 }, 54, 0 },
				{ 1.35, { 5.4, 3.4, 35.4 }, { 0, 4.4, 24 }, 52, 0 },
				{ 1.85, { 10.4, 7.6, 30 }, { 0, 4.2, 24 }, 54, 0 },
				{ 2.4, { 10.6, 10.4, 18 }, { 0, 4.2, 24 }, 60, 0 },
				{ 3.1, { 0, 7.9, 11.9 }, { 0, 4.7, 24 }, 70, 0 },
			},
			Actors = { { Who = "Robber", Path = { { 0, 0, 0, 40.5, 360 }, { 0.8, 0, 0.1, 24, 360 }, { 1.08, 0, 0.1, 24, 180 }, { 1.86, 0, 0.1, 24, 180 }, { 2.3, 0, 0.1, 24, -180 } }, Clips = { { Name = "Escaped", T = 0.98, Seconds = 0.9 } } } },
			Smoke = { { Who = "Robber", From = 2.08, To = 2.12, Every = 0.03, Life = 0.42, At = { { -1, 0.3, 0 }, { 1, 0.3, 0 }, { 0, 0.3, 1 }, { 0, 0.3, -1 }, { 0, 1.8, 0 }, { 0, 3.4, 0 } }, Size = { 1.4, 2.9 }, Wide = 2.6, Rise = 0.5, Color = { 255, 240, 226 } } },
			Cash = { { Who = "Robber", From = 2.04, To = 2.22, Every = 0.012, Life = 1.5, At = { { 0, 3.4, 0 } }, Up = 17, Back = 0, Wide = 15, Fall = 5, Floor = 0.2 } },
			Lid = { At = { 0, 0.14, 46 }, Keys = { { 0, 2.6, 0.1, 2.9, 360, 0, 360 } } },
		},
	},
}
-- quem são os policiais da cena, na ordem dos papéis (Cop1, Cop2, Cop3): Ids do Config.PoliceLook de silhuetas bem diferentes ("gráficos leves": só os primeiros).
-- O servidor deixa os corpos deles prontos (PedestrianBodies: ReplicatedStorage.PoliceBodies), para a cena não depender de quem está na rua
Config.Opening.Crew = { "Coxinha", "Lurdinha", "Magrela" }

-- "ASSALTO!" na tela quando o malote vai para a mão (parte D, Task 7): texto grande entra, segura e some; soco de FOV e tremida
Config.HeistTitle = { Size = 84, Pop = 0.2, Hold = 0.8, Fade = 0.35, Fov = 10, FovTime = 0.12, Shake = 0.7, ShakeTime = 0.4, DisplayOrder = 22, Y = 0.3 }

-- Faixa de alarme da invasão (só para o dono)
Config.AlarmBanner = {
	BannerW = 520, BannerH = 56, Gap = 8, -- Gap: espaço entre a faixa e os avisos que descem
	Pulse = 0.45, -- meia volta da pulsação (s)
	FovPunch = 8, FovTime = 0.125, -- graus a mais e tempo de ida (volta leva o mesmo)
	Shake = 0.5, ShakeTime = 0.4,
	Timeout = 60, -- some sozinha se o servidor não mandar o fim (s)
	RespawnWait = 0.5, -- espera o corpo novo antes de refazer a seta (s)
	Repunch = 10, -- novo soco de FOV/tremida só depois de tantos s
	BeamWidth = 0.7, BeamColor = { 255, 60, 60 },
}
-- O alarme da casa que está sendo roubada: tocou, a rua inteira sabe. Quem decide é o Game/Invasion (as contas, Shared/HomeAlarmRules); a tela do dono é o
-- Alarm; a sirene no telhado e o som de quem está perto, o HomeSiren. Toca quando alguém de fora entra e há o que roubar, e de novo quando pega a mala; no
-- meio de uma cena do dono espera a cena acabar. Tempos em segundos.
--   Horn        quanto dura a buzina (o alarme_buzina.ogg tem isto)      Stay  depois dela, o toque baixo enquanto a pessoa está lá, no máximo isto
--   PerMinute   buzinas por minuto em cada casa: entrar gasta até uma a menos, e pegar a mala sempre tem a dela
--   Gap         entre a buzina de uma entrada e a de outra                Again  quem saiu e voltou antes disto não toca de novo
--   After       a sirene e a faixa ficam isto depois da última buzina     Edge   quanto a beirada vermelha da tela do dono pulsa, no máximo
--   Volume      da buzina, vezes o dos efeitos: Owner = o dono, de qualquer lugar da avenida; Near = quem está perto (o som vem da casa); Inside = quem está lá
--               dentro (é o susto do ladrão)                               Low    o do toque baixo                    Fade  para ele aparecer e sumir
--   Quiet       com o "Som de fundo" desligado nos Ajustes, a buzina toca a isto e o toque baixo não toca
--   Recheck     de quanto em quanto tempo olha se a cena do dono acabou   Banner e Face   { largura, altura } da faixa do dono e o tamanho da foto de quem é
--   Sounds      { o nosso, o que toca enquanto o nosso não tem ID, volume, tom } (art/sons/alarme.py)
--   Siren       a sirene que pula do telhado: Scale = o tamanho; Rise = para subir e descer; Spin = voltas por segundo do espelho; Blink = piscadas por segundo (nunca passe de 3);
--               Light e Door = { alcance, brilho } da luz dela e da que pisca na frente da casa; Shaft e Wide = os dois fachos; Jump = o pulo das cornetas
Config.HomeAlarm = {
	Horn = 3.5, Stay = 22, PerMinute = 3, Gap = 6, Again = 20, After = 8, Edge = 12, Fade = 0.5, Quiet = 0.5, Recheck = 0.4, Banner = { 560, 70 }, Face = 92,
	Volume = { Owner = 1.15, Near = 1.15, Inside = 0.9 },
	Low = { Owner = 0.2, Near = 0.4, Inside = 0.28 },
	Sounds = { Horn = { "HomeHorn", "Siren", 1, 1.12 }, Low = { "HomeLow", "Siren", 0.8, 1 } },
	Siren = {
		Scale = 1.2, Rise = 0.4, Spin = 0.8, Blink = 1.4, Light = { 38, 3.4 }, Door = { 26, 2.6 }, Shaft = 18, Wide = 6, Jump = 0.28,
		Red = { 255, 40, 40 }, Glass = { 222, 14, 28 }, Dark = { 58, 62, 78 }, Trim = { 238, 242, 250 }, Glow = { 255, 236, 214 }, Gold = { 255, 200, 61 }, Lip = { 255, 226, 120 }, Rubber = { 206, 42, 52 },
	},
}

-- IDs de animação (do dono; vazio = usa as padrão do Roblox)
Config.Animations = {
	GrabCash = "", Carry = "", Dizzy = "", Punch = "", Melee = "", Throw = "", Shoot = "",
	-- a fuga (F-7). "" = toca a feita por código (Shared/BodyClips); com um ID do dono do jogo ("rbxassetid://..."), toca a dele
	-- (docs/animacoes-do-dono.md diz como fazer)
	ThrowSmoke = "", DropBanana = "", Slip = "", SkateOn = "", SkateRide = "", SkateFall = "",
	HideJump = "", HideOut = "", SewerDown = "", SewerUp = "", Escaped = "",
	-- a cena de abertura: o salto por cima da câmera, a espiada com a tampa do bueiro na cabeça e o policial de braços abertos ("sumiu!")
	Leap = "", SewerPeek = "", Shrug = "",
	VipPose = "", -- a pose de quem tem o passe VIP
	HomeKey = "", HomeSneak = "", -- entrando em casa: a chave e o empurrão na porta; de quem invade, pé ante pé com a lanterna (laço)
	-- a perseguição da polícia: o aviso do bote, o voo, a cara no chão, os braços abertos, o bufar de quem desiste e o tropeço de quem foge
	DiveReady = "", Dive = "", DiveDown = "", Brace = "", Pant = "", Stumble = "",
	-- as cenas curtas: o povo no alarme, o boneco parado (e na ponta dos pés, sem fôlego, caindo de alto) e as comemorações da entrega
	HandsUp = "", Panic = "", CountCash = "", CoinFlip = "", LookAround = "", TipToe = "", Winded = "", RollLand = "",
	CheerPunch = "", CheerRain = "", KneeSlide = "", ChineloDance = "",
	WheelSit = "", ParasolFly = "", -- a Roda das Frutas: sentado na cabine e pendurado no guarda-sol (laços)
	Estalo = "", -- a vingança: estalando os dedos na casa de quem roubou ele
	PetDog = "", -- o carinho no cachorro da casa: num joelho, esfregando a barriga dele
	-- Seguranças (Task 23): as animações R15 padrão do próprio Roblox (do Roblox, públicas: tocam em qualquer jogo).
	-- São as do script Animate que o Players:CreateHumanoidModelFromDescription põe no boneco R15 (idle.Animation1,
	-- walk.WalkAnim, run.RunAnim), conferidas num servidor de verdade pelo avenida/tools/smoke/guards_check.py.
	-- O servidor toca pelo Animator do segurança; quem escolhe é o GuardPose, pela velocidade no chão.
	Guard = {
		Idle = "rbxassetid://507766388", -- parado (respirando)
		Walk = "rbxassetid://913402848", -- andando
		Run = "rbxassetid://913376220", -- correndo
		MoveAbove = 0.75, -- abaixo desta velocidade (studs/s) fica parado (Idle)
		RunAbove = 10, -- desta velocidade para cima corre (Run); entre as duas anda (Walk)
		WalkRef = 7, -- velocidade em que o Walk toca em 1x (o passo casa com o chão, como no Animate do Roblox)
		RunRef = 14, -- velocidade em que o Run toca em 1x
		MinRate = 0.6, MaxRate = 2.2, -- limites da velocidade da animação: até uns 31 studs/s o passo casa com o chão; dali em diante (a polícia corre até 45) a perna fica neste ritmo, senão vira ventilador
		Hysteresis = 0.5, -- folga (studs/s) para trocar de pose: perto de um limite não fica piscando entre duas
		Fade = 0.2, -- troca de uma para outra (s)
	},
}

-- As armas (Shared/WeaponMoves): um lugar de ID para cada gesto. "" = o feito por código; um ID aqui ganha dele (docs/animacoes-do-dono.md)
for name, id in {
	SocoDraw = "", SocoGuard = "", SocoA = "", SocoB = "", SocoC = "", SocoHurt = "", SocoKO = "",
	ChineloDraw = "", ChineloHold = "", ChineloRun = "", ChineloA = "", ChineloB = "", ChineloC = "", ChineloHurt = "", ChineloKO = "",
	TacoMadeiraDraw = "", TacoMadeiraHold = "", TacoMadeiraRun = "", TacoMadeiraA = "", TacoMadeiraB = "", TacoMadeiraC = "", TacoMadeiraHurt = "", TacoMadeiraKO = "",
	PeDeCabraDraw = "", PeDeCabraHold = "", PeDeCabraRun = "", PeDeCabraA = "", PeDeCabraB = "", PeDeCabraC = "", PeDeCabraHurt = "", PeDeCabraKO = "",
	EstilingueDraw = "", EstilingueHold = "", EstilingueRun = "", EstilingueA = "", EstilingueB = "", EstilingueC = "", EstilingueHurt = "", EstilingueKO = "",
	TacoAluminioDraw = "", TacoAluminioHold = "", TacoAluminioRun = "", TacoAluminioA = "", TacoAluminioB = "", TacoAluminioC = "", TacoAluminioHurt = "", TacoAluminioKO = "",
	PistolaDraw = "", PistolaHold = "", PistolaRun = "", PistolaGuard = "", PistolaA = "", PistolaB = "", PistolaC = "", PistolaBlow = "", PistolaHurt = "", PistolaKO = "",
	LancaRedeDraw = "", LancaRedeHold = "", LancaRedeRun = "", LancaRedeA = "", LancaRedeB = "", LancaRedeC = "", LancaRedeHurt = "", LancaRedeKO = "",
	EscopetaEspumaDraw = "", EscopetaEspumaHold = "", EscopetaEspumaRun = "", EscopetaEspumaA = "", EscopetaEspumaB = "", EscopetaEspumaC = "", EscopetaEspumaHurt = "", EscopetaEspumaKO = "",
	BazucaGranaDraw = "", BazucaGranaHold = "", BazucaGranaRun = "", BazucaGranaA = "", BazucaGranaB = "", BazucaGranaC = "", BazucaGranaHurt = "", BazucaGranaKO = "",
	NetHop = "", -- as pernas presas na rede: pulando no lugar (laço)
} do
	(Config.Animations :: any)[name] = id
end

-- O BodyAnim (animações do corpo): só mexe em boneco até Far studs da câmera (FarLow com gráficos baixos); PreloadTime = segundos
-- que um ID do dono tem para carregar antes de a versão por código ficar no lugar dele. Rest = de longe ninguém vê todos os quadros: a partir de tantos studs, um
-- desenho a cada tantos segundos (RestLow com gráficos baixos)
-- O ClipCook (as contas dos corpos novos): Cook = quanto trabalha por quadro (s); Rank = cada clipe mais raro de alguém espera como se ele estivesse tantos studs
-- mais longe; Gone = e quem ainda não está no mapa, como se estivesse a tantos
-- Arrive = quanto a tela espera, no máximo, as peças de um boneco que acaba de chegar (s): ele vem do servidor em pedaços
Config.BodyAnim = {
	Far = 130, FarLow = 70, PreloadTime = 6, Rest = { { 90, 1 / 18 }, { 50, 1 / 32 } }, RestLow = { { 50, 1 / 18 }, { 25, 1 / 32 } },
	Cook = 0.002, Rank = 40, Gone = 900, Arrive = 10,
}

-- Modelos 3D do Blender (avenida/art/blender) enviados pela Open Cloud: nome -> ID do Model (0 = não enviado).
-- Com ID, o servidor carrega o modelo (InsertService) em ReplicatedStorage > Models3D com esse nome e o jogo
-- troca as peças por ele. Preenchido por tools/roblox_assets.py --kind model; o ID tem de ser do dono do jogo (o grupo).
Config.Models = {
	AchadoCanecaDoChefe = 109804468111129,
	AchadoChuleEngarrafado = 85308305081501,
	AchadoCoxinhaDeDiamante = 73179750929833,
	AchadoDentaduraDeOuro = 128647189293187,
	AchadoMeiaDaSorte = 72918650003396,
	AchadoOvoFritoDeCristal = 86440700649687,
	AchadoPatoReal = 81401517960915,
	AchadoPerucaDoPrefeito = 111728132573213,
	Alcapao = 131900565608736,
	Andaime2 = 101984181022125,
	Andaime3 = 134313944598019,
	AnelChao = 126239065416864,
	Apito = 121317512967696,
	AquarioBravo = 115421742715008,
	ArCondicionado = 126564460922774,
	AraraBoias = 87666809672428,
	Arbusto1 = 92839245603935,
	Arbusto2 = 100776506616883,
	Arbusto3 = 129733376462582,
	ArbustoEsconde = 130641578184060,
	ArcoBairro = 85739819602436,
	ArcoCercaViva = 133417181534416,
	ArcoDeserto = 91184983977789,
	ArcoFinanceiro = 117513003302754,
	ArcoIris = 89565547732131,
	ArcoNeon = 90059739485809,
	ArcoNobre = 74521309344997,
	ArcoObra = 114015737249935,
	ArcoPraia = 73373481054806,
	ArvoreAlta = 91444337343906,
	ArvoreFlorida = 137332001741209,
	ArvoreNatal = 120720664441859,
	ArvoreRedonda = 91273719945955,
	AtdAntiquario = 120158152858472,
	AtdArcade = 80128168680800,
	AtdBrinquedos = 135512751395916,
	AtdCambio = 81624993424889,
	AtdFosseis = 102285524031513,
	AtdPadaria = 131597045451807,
	AtdPetShop = 104940266562052,
	AtdRelojoaria = 107419596621182,
	AtdSorveteria = 76703125649130,
	AtdSurf = 96415707147229,
	AtdTenis = 122642084928920,
	Avental = 102854892950354,
	Balanco = 98555808759576,
	Balaustrada = 113487400152508,
	BalcaoEletronicos = 117043077870721,
	BalcaoJoalheria = 74017854647695,
	BalcaoPastelaria = 82789673961128,
	BalcaoPosto = 70467943857293,
	BalcaoQuiosque = 112598053256798,
	BalcaoRelojoeiro = 98919181743909,
	Banca = 93802380321724,
	Banco = 108211065874825,
	BancoPraca = 80183521926271,
	BandeiraQuadrilha = 131451646552168,
	Bandeirinhas = 126340941588130,
	BanheiraPet = 118176359525375,
	BaraoToucinho = 104856836750114,
	BarbaTonhao = 129098849631852,
	BarcoPesca = 95426671586273,
	BarraOuro = 81417561994199,
	BarracaLanche = 89294591631849,
	BarrigaZe = 129301338540300,
	BaseInflavel = 115296101652677,
	BecoArcade = 109245334909411,
	BengalaDoce = 92414920065004,
	BicCao = 127121326863978,
	BicCaranguejo = 122685348621260,
	BicGaivota = 140260283652711,
	BicGato = 131458249058128,
	BicGolfinho = 104488051797367,
	BicPeixe = 110108216294977,
	BicPombo = 129647084310986,
	BigodeZe = 126364391767469,
	BiscoitoOuro = 131120768603226,
	Boia = 119226248298340,
	BoiaPato = 117066891808581,
	BolaMato = 89300045348985,
	BoloMorango = 87631792158720,
	BombaFumaca = 84138354911833,
	BonecoNeve = 103414555252265,
	BuracoPe = 77886700133029,
	CabeloNeide = 127114583187918,
	CabineAbacaxi = 82060375094038,
	CabineCaju = 132950355541599,
	CabineCoco = 137084332799532,
	CabineLimao = 74516565637016,
	CabineManga = 139994569596182,
	CabineMelancia = 115603059709405,
	Cachorro = 100005246990168,
	Cacto = 138211133684625,
	CactoChapeu = 127720645470811,
	CadarcoNeon = 139885392636158,
	CadeiraPraia = 95996382100190,
	Caiaque = 81297232992584,
	Caixa = 76162033033326,
	CaixaCorreio = 136589091398052,
	CaixaDagua = 122551255073772,
	CaixaGato = 107660359874430,
	CaixaLuz = 82354459723503,
	CaixaPet = 71450813079782,
	Calha = 104637869173594,
	CaminhoNobre = 76588422816587,
	CaminhoPraca = 129264267274363,
	Canteiro = 72455317926832,
	CanteiroNobre = 100373547205858,
	CanteiroPraca = 88928332047704,
	CantoFumaca = 70919635089283,
	CantoMaoLeve = 88070607776157,
	CantoPantufa = 137954889699884,
	CaoAgente = 73164610900926,
	CaoAnjo = 103571584461944,
	CaoCaramelo = 79924554279212,
	CaoCarneiro = 135238003851403,
	CaoCristal = 80256824761492,
	CaoDragao = 86713230587045,
	CaoGalaxia = 112826327070170,
	CaoMarombeiro = 79164738087038,
	CaoSalsicha = 80996015824738,
	CaoTresCabecas = 107049249963179,
	CapaTrovao = 89895893824656,
	Capacete = 110788501964999,
	CapivaraJuiza = 116381669170201,
	CarameloCapuz = 109937988741428,
	CarameloColeira = 118719598983697,
	CarameloOuro = 81101456844228,
	CarameloPata = 123444119086759,
	CarameloRabo = 75065571701622,
	Caranguejo = 108188531677871,
	CarimboGigante = 78930011048749,
	Carrinho = 120800735047450,
	CarrinhoOuro = 76832104736052,
	CarroForte = 78249103190144,
	CarroHatch = 113927635450494,
	CarroPicape = 125937435099647,
	CarroSeda = 93297391459787,
	CarroVelho = 96152031607158,
	CarroVoador = 86392364717475,
	Carrossel = 114606294565927,
	Cartaz = 103995202042663,
	CartazProcurado = 138839683739255,
	CartuchoRaro = 101734841518379,
	CasCavaleiro = 133495531456180,
	CasNeide = 79228632501361,
	CasTonhao = 97261906328237,
	CasTrovao = 92613797227952,
	CasZe = 94320730069986,
	Casa1 = 87849829099867,
	Casa2 = 87914692071629,
	Casa3 = 105775094121281,
	Casa4 = 105785918534766,
	CasaDentro1 = 128838603214212,
	CasaDentro1En = 121351207932563,
	CasaDentro2 = 131724506739934,
	CasaDentro2En = 101650314234138,
	CasaDentro3 = 88682269780546,
	CasaDentro3En = 115707405818359,
	CasaDentro4 = 96468211706444,
	CasaVila1 = 102653528818335,
	CasaVila2 = 90416974413549,
	CascaBanana = 72548011945115,
	CasinhaBairro1 = 79579013191146,
	CasinhaBairro2 = 116756912714367,
	CasinhaBairro3 = 106001447284729,
	CasinhaCao0 = 70794136008711,
	CasinhaCao1 = 89172411579446,
	CasinhaCao2 = 127278659747574,
	CasinhaCao3 = 84547381635471,
	CasinhaCao4 = 75711944861662,
	CasinhaCao5 = 132086272684040,
	CasinhasPet = 110346339375605,
	Cassetete = 125506289070411,
	CasteloAreia = 74551089417493,
	Cavalete = 100046149108516,
	CavaleteOferta = 135109382728705,
	Cela = 82672143190099,
	Cerca1 = 96204251605229,
	Cerca2 = 108766847518748,
	Cerca3 = 140146646664755,
	CercaBranca = 109532585341679,
	CercaViva = 119987509384855,
	Chafariz = 71742809602963,
	ChapeuChef = 80614387704395,
	ChaveDelegacia = 127924166054813,
	ChavesZe = 80184679263728,
	Chinelo = 105293706890504,
	ChineloNeide = 104767119773781,
	ChineloPerdido = 132528007929520,
	CinturaoTrovao = 101895911435390,
	CoberturaPosto = 89349889825753,
	CofraoFuradeira = 113472100597386,
	CofraoMontanha = 93334093588111,
	CofraoNome = 118098615730230,
	CofraoParede = 130131446626548,
	CofraoPilhaMoeda = 102090161466106,
	CofraoPilhaNota = 119373659814087,
	CofraoPilhaOuro = 116234933577772,
	CofraoPorco = 133376359736158,
	CofraoPorta = 74093488758194,
	CofraoPraca = 102101257211788,
	CofraoPredio = 118898122940690,
	CofraoRelogio = 103878151559838,
	CofraoRoboBase = 114605338270985,
	CofraoRoboBraco = 105984003345379,
	CofraoRoboCorpo = 115366568035655,
	CofraoRoboMao = 75790186295686,
	CofraoRoboPe = 78439865360193,
	CofraoRoboPerna = 79016386171976,
	CofraoSaguao = 120083783983826,
	CofraoSala = 83797360383019,
	CofraoTubo = 120732239239620,
	Cofre = 106528985791173,
	CofreMoedas = 74350798565540,
	Cofrinho = 85236364963490,
	Coleira = 82300532020608,
	ColeteFBI = 113513466322845,
	ColetePolicia = 109002263793712,
	ColherDiamante = 136720937888055,
	ColherFerro = 81360610183553,
	ColherOuro = 87120460408916,
	ColherPau = 119055870333979,
	ConchaPerola = 134807333872185,
	Cone = 128025120667946,
	Coqueiro = 124554006443349,
	Coroa = 77664084348668,
	CoroaAvenida = 129447397140726,
	CoroaCabeca = 115892431236051,
	CoroaRei = 117720627095063,
	CranioCristal = 102378573023427,
	CristaleiraVelha = 92456848976681,
	CronometroPlaca = 81493789781263,
	DecodComum = 71382025447570,
	DecodEpico = 106020176464774,
	DecodRaro = 118703709393379,
	DelegadoRobo = 92766283047708,
	DenteDino = 74445095576499,
	DentroEletronicos = 109715595025650,
	DentroJoalheria = 83070094853143,
	DentroPastelaria = 130411013223996,
	DentroPosto = 104673991243971,
	DentroQuiosque = 132608914094282,
	Despertador = 95107325734788,
	DiscoNascer = 97695206098201,
	Distintivo = 88950260781278,
	DoutorTatu = 127215292144508,
	EliGamer = 127330312179575,
	EliMordomo = 118328717959819,
	ElmoOuro = 123579411899175,
	Escada = 81925181507601,
	EscudoOuro = 71666053397278,
	EstandarteTesouro1 = 136363092865627,
	EstandarteTesouro2 = 76716684597587,
	EstandarteTesouro3 = 101256371503547,
	Estante = 71689420373786,
	EstanteBrinquedos = 81011224543869,
	EstanteFosseis = 81638864802372,
	EstatuaMascote = 112094876459089,
	Esteira = 106987007715027,
	Esteira1 = 118914884139697,
	Esteira10 = 119888850800226,
	Esteira11 = 114480719125349,
	Esteira12 = 105733180682342,
	Esteira13 = 90613435074026,
	Esteira14 = 124298694601751,
	Esteira15 = 96188305942698,
	Esteira2 = 132632529696613,
	Esteira3 = 124969320522398,
	Esteira4 = 129960027138814,
	Esteira5 = 108540826620863,
	Esteira6 = 118759155829575,
	Esteira7 = 114744130878852,
	Esteira8 = 95369022739742,
	Esteira9 = 111834166809512,
	EsteiraNova1 = 140274521379606,
	EsteiraNova10 = 115607765788464,
	EsteiraNova11 = 126846490103770,
	EsteiraNova12 = 109069615348661,
	EsteiraNova13 = 127301745351468,
	EsteiraNova14 = 101554263312528,
	EsteiraNova15 = 71012285654292,
	EsteiraNova2 = 74887780717944,
	EsteiraNova3 = 91259443754402,
	EsteiraNova4 = 72954321842394,
	EsteiraNova5 = 102055224339338,
	EsteiraNova6 = 86293221075661,
	EsteiraNova7 = 91565155659364,
	EsteiraNova8 = 134077354112334,
	EsteiraNova9 = 80584211192942,
	EsteiraTema1 = 104407252520005,
	EsteiraTema10 = 75048977193092,
	EsteiraTema11 = 74776252849099,
	EsteiraTema12 = 87849842097732,
	EsteiraTema13 = 115045476989877,
	EsteiraTema14 = 93619713847650,
	EsteiraTema15 = 134880070364695,
	EsteiraTema2 = 86842890488532,
	EsteiraTema3 = 94152083167501,
	EsteiraTema4 = 135097572953983,
	EsteiraTema5 = 74246418512513,
	EsteiraTema6 = 78080305684583,
	EsteiraTema7 = 94338093880901,
	EsteiraTema8 = 72415006637547,
	EsteiraTema9 = 135790614371121,
	Estilingue = 107668064787151,
	EstrelaPancada = 132241778385293,
	FachadaAntiquario = 75942366411310,
	FachadaArcade = 92730288736636,
	FachadaBrinquedos = 103552276959370,
	FachadaCambio = 134577811577273,
	FachadaEletronicos = 133830429905692,
	FachadaFosseis = 134675984726889,
	FachadaJoalheria = 74626252686679,
	FachadaPadaria = 128385103655095,
	FachadaPastelaria = 84233016362773,
	FachadaPetShop = 108921551565272,
	FachadaPosto = 121196283703482,
	FachadaQuiosque = 87193667680333,
	FachadaRelojoaria = 114881021579936,
	FachadaSorveteria = 123205422636206,
	FachadaSurf = 127005193799995,
	FachadaTenis = 89246933746739,
	Farm = 128556910146425,
	Farol = 138448425172597,
	FerroVelho = 134310921006361,
	FichasArcade = 75201525715442,
	FitaChegada = 96695533980419,
	Fliperama = 123206608986823,
	Flores = 103314003924812,
	FonteNobre = 139456656734431,
	FornoPadaria = 122423440786975,
	FreezerSorvete = 97380946959605,
	Fumacinha = 92621867581790,
	GambaSucata = 130089079126708,
	GambaSucataPerto = 99512220081942,
	Garrafinha = 125437665503974,
	Gato = 133641704114857,
	GatoBandido = 121696749250952,
	GatoMaquina = 91849211905151,
	GazuaEstetoscopio = 107802252933656,
	GazuaFerro = 110654717626280,
	GazuaMartelo = 90227193530855,
	Geringonca = 94953730455320,
	GiganteLadrao = 78832090608463,
	GigantePolicial = 123977596873513,
	Golfinho = 77034306272927,
	GorroNatal = 137448512464907,
	Gota = 134773736340047,
	GuardaSol = 122546593138175,
	GuardaSolVoo = 135284939011329,
	Guindaste = 72759249670583,
	Helicoptero = 82566296409234,
	Hidrante = 121998121678853,
	Holofote = 124966108798122,
	Holograma1 = 102541950196873,
	Holograma2 = 127893222519355,
	Holograma3 = 96634440020441,
	ItemAnelPrata = 101246812726574,
	ItemBoiaFlamingo = 116151778759536,
	ItemCaldoCana = 130971227022442,
	ItemCelular = 83291702266285,
	ItemCetro = 132577822300946,
	ItemChinelo = 115386766066172,
	ItemCoco = 100868077380430,
	ItemCocoDourado = 139165290121863,
	ItemColarPerolas = 91995063925575,
	ItemCoroa = 125428617413706,
	ItemCoxinha = 110790794840108,
	ItemDiamanteGigante = 120625431637578,
	ItemFone = 93713536151330,
	ItemGalao = 105561212677007,
	ItemGalaoDourado = 104198012275953,
	ItemMotorTurbo = 110886954560333,
	ItemNotebookGamer = 133575079653850,
	ItemPastelGigante = 86352910960693,
	ItemPastelQueijo = 91074559899666,
	ItemPneu = 89525088436202,
	ItemPneuCromado = 131349948209867,
	ItemPrancha = 76997888675034,
	ItemRelogioOuro = 77139276777124,
	ItemRoboOuro = 111328619596080,
	ItemTachoOuro = 95014601515924,
	ItemVideogame = 76462258712967,
	JanelaLateral = 115291857152022,
	JogoBueiro = 104107339047906,
	JogoCabecas = 95787774327943,
	JogoCaminhao = 95290132221263,
	JogoCofre = 126442378728350,
	JogoFocinho = 76410854451328,
	JogoGuindaste = 85441521332397,
	JogoLente = 138138097674360,
	JogoPilar = 76456662245421,
	JogoPonteiro = 133242987743389,
	JogoPorta = 76270782379571,
	JogoSacola = 85030401844716,
	JogoTampa = 121897825863347,
	JogoTrava = 86349444766114,
	LadFumaca = 117505563252427,
	LadMaoLeve = 96148861574074,
	LadPantufa = 100172629523955,
	LadraoNoel = 75330069942424,
	Lancha = 84428653413556,
	LanternaZe = 94759126265179,
	LequeFumaca = 140242079705936,
	LetreiroEletronicos = 118049882447814,
	LetreiroJoalheria = 107807709868615,
	LetreiroNeon = 109376867981614,
	LetreiroPastelaria = 118741860812536,
	LetreiroPosto = 74752703974891,
	LetreiroQuiosque = 131113215743305,
	LinhasBase = 98659707675263,
	Lixeira = 91196379322679,
	LixeiraEsconde = 83223598166733,
	LojaSucata = 123856918489621,
	LuaAcordada = 76318848118042,
	LuaAluminio = 111039465777334,
	LuaAmanha = 92950972017130,
	LuaChinelo = 98487250457295,
	LuaPeDeCabra = 115805686844988,
	LuaSoco = 85456537239588,
	LuaTaco = 120171137614296,
	Macarico = 116346323727201,
	MadameEstatua = 137895025363307,
	MalaAmanha = 88957767559051,
	MalaBancada = 114994971935575,
	MalaComum = 121500952642311,
	MalaEpica = 97380663190485,
	MalaEtiqueta = 73470114306631,
	MalaLendaria = 82319131986209,
	MalaRara = 117949662304718,
	Malote = 106617581517663,
	MangaNeide = 89849590726967,
	MangaTonhao = 95565936818934,
	Mansao = 104052089547672,
	MapaLinhas = 134628143164677,
	Maquina1 = 86325634004076,
	Maquina10 = 103382277597248,
	Maquina11 = 140071142268450,
	Maquina12 = 75520889962407,
	Maquina13 = 118065754069939,
	Maquina14 = 138932434840982,
	Maquina15 = 71368013816189,
	Maquina2 = 97627165117104,
	Maquina3 = 117300825180610,
	Maquina4 = 128004356178699,
	Maquina5 = 123820858326698,
	Maquina6 = 95633017562301,
	Maquina7 = 82219686039613,
	Maquina8 = 99087438332134,
	Maquina9 = 133851399412389,
	MaquinaGarra = 131027379545929,
	MaquinaMoedas = 137574930613985,
	MarcaCarimbo = 117015745679656,
	MartelaoOuro = 83578274793202,
	MascaraPenas = 123815706342345,
	MascaraTrovao = 80742089968669,
	MedalhaBronze = 102799880627093,
	MedalhaOuro = 89745448343192,
	MedalhaPrata = 87265423603372,
	Mesa = 130844633209182,
	MesaEscavacao = 107004923689555,
	MesaSorvete = 100138244071620,
	MesaoAntiquario = 116996973817451,
	MesaoArcade = 131102694935626,
	MesaoBrinquedos = 80804581522231,
	MesaoCambio = 126358954162597,
	MesaoFosseis = 139230667007819,
	MesaoPadaria = 110006633464356,
	MesaoPetShop = 93493985026665,
	MesaoRelojoaria = 76211868109117,
	MesaoSorveteria = 79059356696000,
	MesaoSurf = 88147300427897,
	MesaoTenis = 85220959004893,
	MilkShake = 96676647815127,
	MiniDelegado = 134601622295901,
	MoedaGigante = 139341246385910,
	Moinho = 71735188651348,
	MontanhaNeve1 = 133986696625613,
	MontanhaNeve2 = 139920447070355,
	MontanhaNeve3 = 96930264395808,
	MontanhaPedra1 = 137706819329859,
	MontanhaPedra2 = 104472064668300,
	MontanhaPedra3 = 121158039539163,
	MonteSacos = 126348656027827,
	MonteTerra = 95095132654935,
	Morro = 113660558595709,
	MunhequeiraTrovao = 89219186603919,
	MuroDeserto = 128434683468965,
	MuseuPredio = 125734409253572,
	MuseuReliquia = 98741350572712,
	NinjaCamiseta = 95987914654445,
	NinjaChinelo = 112622695669833,
	NinjaCinto = 107686468614463,
	NoeLadrao = 82794516151857,
	NomeBrinquedosEn = 135261071443109,
	NomeMuseuEn = 88235412437016,
	NomePadariaEn = 95720455022116,
	NomeRelojoariaEn = 81623657028879,
	NomeSorveteriaEn = 101139263065734,
	NotaChao = 72657330909988,
	NotaFio = 127241936436702,
	NotasMaoLeve = 91313381370163,
	Obelisco = 108188894877586,
	ObrPedreiro = 71357209021497,
	Oculos = 79206441906222,
	OmbreiraOuro = 78532053860630,
	OnibusSucata = 96231443600349,
	Operario = 111638520973929,
	Orelhao = 75159246386032,
	Ossada = 115154440067911,
	OssoCao = 98600634921500,
	OssoOuro = 98821291493403,
	OuroCaramelo = 115314564885279,
	OuroCarimbo = 134059247100178,
	OuroChinelo = 140585700418587,
	OuroCordao = 113528059591327,
	OuroOculos = 109073259694713,
	OuroPochete = 86224295369716,
	Outdoor = 84183645641064,
	OvoRachado = 80861624568502,
	PacBau = 134996706598268,
	PacBiscoito = 85227311661159,
	PacCofre = 114418068587376,
	PacDourado = 82098053468970,
	PacFerramenta = 79117558563565,
	PacFragil = 94967537198265,
	PacIsopor = 140005072798096,
	PacMarmita = 91330477309362,
	PacPao = 125329899879506,
	PacPizza = 111302271049253,
	PacSapato = 79141663053093,
	PacSorvete = 105236378788613,
	PainelRanking = 127986210553781,
	PalcoEsteira = 97037344275230,
	PalmeiraImperial = 117403570490872,
	PanoCalca = 135307668977015,
	PanoMagico = 108242193565275,
	PantufaNeide = 70404972888908,
	PaoFrances = 71578783345851,
	ParedeTenis = 111452827240092,
	Parquinho = 133179554550299,
	Passarela = 94394060856505,
	PassarinhoTonto = 80890176707627,
	PataGato = 73953745451587,
	PeDeCabra = 81268903754360,
	PeDePato = 87003738979441,
	PecaBateria = 99512874192634,
	PecaBigode = 105755311051935,
	PecaDistintivo = 111838140536942,
	PecaPezinho = 112347874760383,
	PecaSirene = 104353718937925,
	PedCorpo = 76860160134319,
	PedCraque = 82465943661183,
	PedDJ = 115893440301187,
	PedEntregador = 127118247200704,
	PedEstudante = 131763834463489,
	PedExecutivo = 76424932920618,
	PedJardineiro = 91423943551456,
	PedMadame = 130325509305401,
	PedRoqueiro = 101573967054210,
	PedSurfista = 102085755865150,
	PedTurista = 99706061943166,
	PedVendedor = 87419857374590,
	PedVo = 99430874261817,
	PedestalTrofeu = 109892688548225,
	Pedra1 = 126958012800352,
	Pedra2 = 111283687150090,
	Pedra3 = 136713721353190,
	PedraDeserto1 = 135240798986095,
	PedraDeserto2 = 73634666815732,
	PegadaOuro = 115054434249142,
	PeitoralOuro = 132093186119606,
	Peixe = 77561295045102,
	PeluciaGarra = 123436595599641,
	PeruaCorrida = 116435297527552,
	PianoVelho = 125135509932064,
	Piao = 103850258396232,
	Picole = 89465240949276,
	Pier = 84309983321281,
	PilhaGrana1 = 118324104482693,
	PilhaGrana2 = 80602822243667,
	PilhaGrana3 = 73297693074472,
	Pinheiro = 138213117433106,
	PisoEletronicos = 82772811988996,
	PisoJoalheria = 98591544548912,
	PisoPastelaria = 88738555296002,
	PisoPosto = 120049569612509,
	PisoPraca = 99801135454379,
	PisoQuiosque = 99339159958062,
	Pistola = 118461033566476,
	PizzaPantufa = 110955757034634,
	PlacaCartao = 116266304694650,
	PlacaMadame = 110200438412431,
	PlacaMolhado = 123604142729436,
	PlacaRua = 89770152939494,
	PlacaVelha = 139167619450365,
	PlantaPraia = 93831900787256,
	PocaLava = 81326099650329,
	PodaCapivara = 130705076433770,
	PodaGato = 112345930946451,
	PodaPombo = 85712605786156,
	Podio = 120787243604591,
	PoeiraRedonda = 99826243376453,
	Pol2Bigode = 105395451323245,
	Pol2Corpo = 78294209042595,
	Pol2Coxinha = 73088681869700,
	Pol2Lurdinha = 84636375039565,
	Pol2Magrela = 95845463448058,
	Pol2Novato = 83244376096117,
	PolBigode = 112514438318045,
	PolCoxinha = 73168111129616,
	PolLurdinha = 96065240321048,
	PolMagrela = 117716341771645,
	PolNovato = 119101289409101,
	PolOnca = 75970964182473,
	Pombo = 130665807344654,
	PomboCorreio = 72126408243596,
	PomboFotografo = 77737512105131,
	Ponto = 138782712175206,
	PontoOnibus = 122077278571383,
	Porquinho = 70380942142006,
	Porta = 100965809361962,
	PortaLojaFolha = 99076207205089,
	PortaReforco = 127069990348314,
	Portao1 = 103239310715155,
	Portao2 = 100937678142816,
	Portao3 = 132053813289475,
	PortaoMansao = 91760554258666,
	PorticoChegada = 102383849419498,
	PorticoLargada = 74952068318382,
	PorticoMurcho = 136596071117092,
	PorticoMurchoChegada = 132978792676864,
	PosteBairro = 72841696753769,
	PosteBairroVidro = 126014279440287,
	PosteDeserto = 98114833103451,
	PosteDesertoVidro = 100878820926220,
	PosteFinanceiro = 124775347579180,
	PosteFinanceiroVidro = 102916027563042,
	PosteJardim = 129378541762513,
	PosteJardimVidro = 132416004198263,
	PosteNobre = 117649715485800,
	PosteNobreVidro = 118419876016526,
	PostePraia = 82434995650282,
	PostePraiaVidro = 112667123474884,
	PosteRua = 111104278027175,
	PosteRuaVidro = 99805144985774,
	PosteTorto = 85347194462367,
	PovCraque = 138397200248179,
	PovDJ = 109159375810060,
	PovEntregador = 136635667912196,
	PovEstudante = 113872228715542,
	PovExecutivo = 81507390705977,
	PovJardineiro = 120324335424354,
	PovMadame = 133099033517079,
	PovRoqueiro = 102994428599227,
	PovSurfista = 109058867358454,
	PovTurista = 103326535785069,
	PovVendedor = 73731773442351,
	PovVo = 139965199268004,
	PranchaTubarao = 83387688665137,
	PredioFinanceiro1 = 121942802253383,
	PredioFinanceiro2 = 140522079735787,
	PredioNeon1 = 114762964478651,
	PredioNeon2 = 127020312958099,
	PredioObra3 = 129204366299068,
	PredioObra4 = 127109130822246,
	PredioObra5 = 131440487530346,
	ProvadorTenis = 78646089354162,
	QuadroCapivara = 88091763141620,
	QuadroJogos = 103481858270616,
	Quepe = 79380880224621,
	QuepePerdido = 84452391203576,
	QuepeZe = 117863066108283,
	Quintal = 132622799209487,
	Quintal2 = 133988518107815,
	Quintal3 = 100265400520944,
	QuiosquePraia = 103834246216121,
	Rachadura = 83292976706499,
	RackPranchas = 75435434285692,
	Radio = 76702728893221,
	RaioChoque = 110173678964182,
	RaraArara = 96864755884009,
	RaraBrasa = 90100350080528,
	RaraCabra = 104304953251805,
	RaraCuco = 73678353365188,
	RaraGalaxia = 82401505531151,
	RaraPastel = 104288606188818,
	RaraPicole = 136377054669168,
	RaraPorco = 91810407833595,
	RedeVolei = 78915168197018,
	RelogioBolso = 70870713010149,
	RelogioCuco = 99664764756786,
	RelogioPendulo = 110937647290185,
	RoboCorda = 109796312351853,
	RodaBase = 134724178690670,
	RodaFrutas = 109871467108772,
	Rosquinha = 125813052908731,
	RuaAgua = 74152595406872,
	RuaBocaLobo = 115101816425918,
	RuaBueiro = 95750412686185,
	RuaDevagar = 131621019433835,
	RuaFaixa = 111117381214672,
	RuaFaixaGasta = 131101872065775,
	RuaFaixaRua = 137050907131172,
	RuaFaixaRuaGasta = 91367487239701,
	RuaLombada = 110253475379341,
	RuaMeioFio = 131166359058656,
	RuaMeioFioCurto = 89414973247464,
	RuaMeioFioCurtoNeon = 88174519575351,
	RuaMeioFioCurtoNobre = 84072278374425,
	RuaMeioFioNeon = 121892657326691,
	RuaMeioFioNobre = 90380532455546,
	RuaMeioFioQuina = 111711073941071,
	RuaMeioFioQuinaNeon = 101299765919174,
	RuaMeioFioQuinaNobre = 87270582063260,
	RuaRampa = 71725207510351,
	RuaRemendo1 = 88823102149117,
	RuaRemendo2 = 101896348541483,
	RuaRemendo3 = 71511073499567,
	RuaSeta = 129902454455985,
	RuaTachao = 88119100081054,
	RuaTrinca1 = 128016034943729,
	RuaTrinca2 = 104978427555165,
	RuaTrinca3 = 117291179921804,
	SacoAreia = 123652645904783,
	SacoFumaca = 72398310568111,
	SacoMaoLeve = 116027656110079,
	SacoPantufa = 70619709010069,
	SacoRasgado = 88045745315889,
	SaiaNeide = 114866338875174,
	SaioteOuro = 129742894439180,
	SalaAntiquario = 94776661127116,
	SalaArcade = 122119719277509,
	SalaBrinquedos = 90736049896712,
	SalaCambio = 113477999254723,
	SalaFosseis = 92318903510642,
	SalaPadaria = 79467577942271,
	SalaPetShop = 111416320967843,
	SalaRelojoaria = 87973911581644,
	SalaSorveteria = 139216677167726,
	SalaSurf = 128069141431383,
	SalaTenis = 118256813311382,
	SalaoEletronicos = 133142705717094,
	SalaoJoalheria = 76671747540840,
	SalaoPastelaria = 111363905948866,
	SalaoPosto = 134116298107152,
	SalaoQuiosque = 85717511322042,
	SargentoBigode = 125137908301837,
	SebeArco = 106443301100261,
	SebeFalsa = 86835773656757,
	SebeLonga = 112667716841799,
	SebeQuina = 75093141417199,
	SebeReta = 127032121958640,
	SegPasteleiro = 116507589521666,
	SegPlantao = 122020913820953,
	SegPosto = 139067995455657,
	SegSalvaVidas = 129406683568233,
	Semaforo = 136669977910617,
	Serpentina = 127248246606630,
	Serrote = 118271570589540,
	SiriRoda = 124176181177410,
	Skate = 80115282675239,
	SolaCarimbo = 120804962394163,
	SonhoOuro = 126513022115787,
	SorveteDiamante = 90131862104573,
	TacoAluminio = 117483605779338,
	TacoMadeira = 137233444502994,
	TampaFlor = 124917420819999,
	Tapume = 71115569027416,
	TelaoNeon = 74182620942862,
	TelhadoAntiquario = 106096649471840,
	TelhadoArcade = 72664557860423,
	TelhadoBrinquedos = 129973801735712,
	TelhadoCambio = 102442914111122,
	TelhadoFosseis = 120811020884704,
	TelhadoPadaria = 101610318293401,
	TelhadoPetShop = 98201797198482,
	TelhadoRelojoaria = 109834760863202,
	TelhadoSorveteria = 101626841535531,
	TelhadoSurf = 101123179575315,
	TelhadoTenis = 104111677777034,
	TenisAsa = 119572013292295,
	TenisDiamante = 108318622971206,
	TenisFoguete = 75340060649821,
	TenisOuro = 89096815433148,
	TernoTonhao = 83508688505124,
	ToalhaPraia = 115396891446261,
	Toco = 85383058833785,
	TopiariaBola = 71783475626387,
	TopiariaTorre = 133635467961060,
	TorreFinanceira1 = 116050019418696,
	TorreFinanceira2 = 119589286212695,
	TorreFinanceira3 = 123203458436630,
	TorreFinanceira4 = 129535761183008,
	TorreHorizonte = 83967742775828,
	TorreNeon = 81747956819796,
	TorreRelogio = 77014898984753,
	TorreSalvaVidas = 122150318771495,
	TorreTirolesa = 140723558841205,
	TorreTirolesaBaixa = 79580792977045,
	TotemPosto = 101952682585155,
	Trampolim = 127497004568887,
	TravaAco = 97012457316999,
	TravaBlindado = 97466351711710,
	TravaFerro = 112648709532627,
	TravaLendario = 132193287190485,
	TravaVazia = 129952656753608,
	Trave = 124665154223167,
	TremBrinquedo = 140103307276508,
	TremCarga = 133971209214818,
	TremCorreio = 103037989026726,
	TremCorreioDentro = 88658898874932,
	TremDuna = 132377654694739,
	TremLeito = 93338810201338,
	TremLeitoDentro = 95552844691423,
	TremLoco = 131706585154718,
	TremPalpebra = 86059846540892,
	TremPassagem = 122622551197790,
	TremPorta = 89531505232975,
	TremRestaurante = 121518586861270,
	TremRestauranteDentro = 91829131757452,
	TremTatu = 111686644140581,
	TremTouca = 125406971865230,
	TremTrilho = 85383799759726,
	TremZ = 99942215953414,
	TrioEletrico = 113633900464818,
	TufoFlores = 134317653790218,
	TunelTrecho = 127257630437041,
	UrsoGigante = 127985395629115,
	VaraAnzol = 116230154980312,
	VaraPesca = 106078648964488,
	VaralLuz = 100227863187986,
	VaralNatal = 97371542315182,
	VaralRoupa = 100182867410490,
	Vaso = 136233491867641,
	VasoFinanceiro = 125740839573031,
	VasoRachado = 103419599881220,
	VeicBicicleta = 80820908245339,
	VeicCaixa = 84485639117145,
	VeicCapivara = 104638052338898,
	VeicCarrinho = 116567683740978,
	VeicHoverboard = 135812880044501,
	VeicPatinete = 104248920527091,
	VeicRolima = 70387523765505,
	VelaGarrafa = 92865915353068,
	Veleiro = 137654462642565,
	VenEletronicos = 99279466316445,
	VenJoalheria = 70430101533728,
	VenPosto = 84452354014230,
	VenQuiosque = 73979139786392,
	Ventosa = 135736112844143,
	VestidoNeide = 114659569080237,
	Viatura = 108796154512369,
	VitrinePaes = 105055779953515,
	VitrineTesouro1 = 125433269264845,
	VitrineTesouro2 = 89060459816632,
	VitrineTesouro3 = 92673398717019,
	VitrineTesouro4 = 129485034165791,
	VivoAntiquario = 96279503969319,
	VivoArcade = 108272705350591,
	VivoBrinquedos = 95310546729924,
	VivoCambio = 130361619258921,
	VivoFosseis = 129174336095860,
	VivoJoalheria = 84080350578032,
	VivoPadaria = 74980644842391,
	VivoPastelaria = 109384402118154,
	VivoPetShop = 136741531196692,
	VivoPosto = 72576602469921,
	VivoQuiosque = 94547613572730,
	VivoRelojoaria = 127426067948338,
	VivoRelojoaria2 = 98875374690033,
	VivoSorveteria = 114860494492276,
	VivoSurf = 137267139887833,
	VivoTenis = 72300146941858,
	VovoCabelo = 91580235419411,
	VovoPantufa = 99698895610503,
	VovoSaia = 106848206601916,
	VovoXale = 121612663392114,
	Vulcao = 79549723127454,
	ZeGazua = 73943633002515,
}

-- Carga dos Config.Models na partida (todos juntos): o Models.Init espera no máximo Wait s antes de seguir. Um LoadAsset que
-- falha (limite de pedidos, erro de rede) tenta de novo até Retries vezes, esperando RetryDelay s, depois o dobro (revisão
-- final, M3): uma falha passageira não deixa uma família em blocos o servidor inteiro. O que chega depois do Wait ainda troca
-- (o Swaps e o Plots refazem quando o modelo entra em Models3D)
Config.ModelsLoad = { Wait = 8, Retries = 2, RetryDelay = 1 }

-- Vida no mapa (StarterPlayerScripts/WorldLife, Tasks 21 e 24): o que se mexe só na tela de cada jogador. Nada roda a mais
-- de Range studs da câmera; com "gráficos baixos" (LowGfx) sai o vapor e fica metade dos carros voadores, dos feixes, das
-- gaivotas, dos jatos do chafariz, dos balanços e dos letreiros piscando.
Config.WorldLife = {
	Range = 450,
	ScreenEvery = 3, -- s entre as imagens de um telão (atributo Screens)
	Hover = { Period = 4 }, -- s de um sobe e desce do holograma (a altura vem do atributo Hover)
	-- holofotes (atributo Sky): vão e voltam Swing graus em volta do ângulo de saída em Period s, o feixe Tilt graus da
	-- vertical (como o canhão do modelo Holofote, neon.SPOT), Length studs, da largura Width[1] na boca até Width[2] lá em
	-- cima, com o brilho Day de dia e Night de noite
	Sky = { Swing = 55, Period = 14, Tilt = 20, Length = 320, Width = { 3, 24 }, Day = 0.6, Night = 2.2, Color = { 225, 235, 255 } },
	-- vapor dos bueiros (atributo Steam): partículas por segundo, vida, velocidade e tamanho (de, até), a cor (iluminada pelo neon)
	Steam = { Rate = 7, Life = { 2.5, 4 }, Speed = { 3, 5.5 }, Size = { 1.2, 5.5 }, Color = { 214, 200, 255 } },
	SkyRoutes = { Range = 700 }, -- os carros voadores andam quando a câmera está a até isto do meio da rota
	-- "gráficos baixos": metade dos carros voadores e dos feixes; e (Task 24) fica 1 em cada Every das gaivotas, dos jatos do
	-- chafariz, dos balanços (bandeirinhas, varais e barcos), dos letreiros piscando e das máquinas de dinheiro
	LowGfx = { CarsEvery = 2, BeamsEvery = 2, Every = 2 },
	-- Task 24. Peça que se mexe que ainda não chegou (o modelo do Blender carrega devagar): procura de novo a cada Retry s
	Retry = 1,
	-- relógio (atributo Clock, a torre do Bairro): os ponteiros andam com a hora do DayCycle, olhando a hora a cada Every s
	Clock = { Every = 0.25 },
	-- barcos (atributo Bob): sobem e descem Amp studs (spec A.6c: ±0,15) a cada Period s e inclinam Roll e Pitch graus
	Bob = { Amp = 0.15, Period = 4.2, Roll = 1.6, Pitch = 0.9 },
	-- bandeirinhas e varais (atributo Sway, os graus): vão e voltam em Period s; a onda do vento anda Wave radianos por stud
	-- (vizinhos balançam quase juntos)
	Sway = { Period = 3.2, Wave = 0.012 },
	-- letreiros (atributo Blink, os rótulos das peças de neon): cada um sorteia (pela posição) o jeito (Chase dos letreiros
	-- correm, Flicker falham, os outros piscam), o período (s) e a parte acesa do período (Duty); a falha tem FlickerEvery
	-- vezes o período; apagado, o neon vira plástico com Dim da cor
	Blink = { Period = { 0.9, 2.4 }, Duty = { 0.55, 0.85 }, Chase = 0.3, Flicker = 0.3, FlickerEvery = 3, Dim = 0.3 },
	-- chafariz (atributo Fountain; os jatos são os Attachments Jato da Anchor, plaza.JETS no gerador): a gravidade da água
	-- (studs/s²), a cor e, por estilo, as gotas por segundo (Rate), o tamanho delas (Size) e a largura do fio d'água (Beam, 0
	-- = sem fio)
	Fountain = {
		Gravity = 30,
		Color = { 205, 240, 255 },
		Styles = {
			Esguicho = { Rate = 14, Size = 0.35, Beam = 0.32 },
			Taca = { Rate = 10, Size = 0.28, Beam = 0.22 },
			Cortina = { Rate = 9, Size = 0.4, Beam = 0 },
			Bacia = { Rate = 10, Size = 0.3, Beam = 0.24 },
		},
	},
	-- gaivotas (atributo Gulls numa peça fantasma em cima do mar: quantas voam dali): cada uma voa em círculo (raio Radius,
	-- Speed studs/s, o centro a até Spread do ponto, a altura a até Height dele), sobe e desce Bob studs em BobPeriod s,
	-- inclina Bank graus para dentro da volta e, a cada Cycle s, bate as asas (Flap graus, FlapRate vezes por s) na parte
	-- FlapShare do ciclo e plana no resto (as asas Glide graus acima, a ponta Tip graus); Size = a escala (envergadura 6,6 x Size)
	Gulls = {
		Radius = { 12, 26 },
		Speed = { 7, 11 },
		Spread = 14,
		Height = 5,
		Bob = 2.5,
		BobPeriod = { 5, 9 },
		Bank = 16,
		Cycle = { 3.5, 6 },
		Flap = 32,
		FlapRate = 3,
		FlapShare = 0.45,
		Glide = 8,
		Tip = -14,
		Size = 1.1,
	},
	-- máquina de dinheiro das bases (atributo Print = "<rótulo>:<s>", Task 27: "Nota:1.2"): a peça <rótulo> (Label sem
	-- rótulo) sai Slide studs pelo eixo dela na parte Out do ciclo de Every s (sem número) e, a cada ciclo, Burst brilhos
	-- verdes voam dela
	Print = { Label = "Nota", Every = 1.2, Out = 0.5, Slide = 0.8, Burst = 3 },
	-- Task 31 (mar mais vivo, spec A.9 item 7). A água do terreno não muda: tudo isto fica em cima dela.
	-- Espuma (atributo Foam numa faixa fina na linha da água da Praia; o número é quantos studs ela vai para a areia e volta).
	-- A peça é a faixa de espuma (branca, meio transparente) e a Texture de espuma por cima põe a renda, que o motor pode ou
	-- não apagar junto com a peça. Vai e volta a cada Period s; lá na areia fica mais branca: a peça com a Transparency
	-- Part[1] até Part[2] de volta no mar, a Texture com Alpha[1] até Alpha[2]; os desenhos correm Drift studs/s ao longo
	-- da praia; com "gráficos baixos" fica parada (a peça como o gerador pôs)
	Foam = { Period = 5.5, Alpha = { 0.05, 0.6 }, Part = { 0.55, 0.7 }, Drift = 0.4 },
	-- peixes (atributo Fish numa peça fantasma em cima do mar; os pontos são os Attachments Salto dela, o meio do arco): a cada
	-- Every s (sorteado) de 1 até School peixes saltam juntos num ponto sorteado, lado a lado (Spread studs entre vizinhos), um
	-- Stagger s depois do outro, no rumo ao longo da praia girado até Turn graus. O salto: Time s, Length studs no chão, sobe
	-- até Height acima da água e começa e acaba Depth abaixo dela; Splash gotas ao furar a água. Cada peixe da tela tem uma
	-- das Colors (o Corpo; a Barbatana um pouco mais escura). Os clones do Peixe (Models3D) são feitos uma vez e reaproveitados
	Fish = {
		Every = { 5, 10 },
		School = 3,
		Spread = 2.2,
		Stagger = 0.22,
		Turn = 35,
		Time = 1.1,
		Length = 7,
		Height = 3.2,
		Depth = 1.2,
		Splash = 8,
		Colors = { { 255, 150, 40 }, { 255, 210, 50 }, { 70, 170, 255 }, { 255, 105, 160 }, { 120, 220, 110 } },
	},
	-- golfinho (atributo Dolphin numa peça fantasma longe da areia, os pontos nos Attachments Salto): um salto a cada Every s
	-- (sorteado), os números do salto como os dos peixes
	Dolphin = { Every = { 30, 60 }, Turn = 30, Time = 1.9, Length = 16, Height = 6, Depth = 3, Splash = 18 },
	-- Task 32 (rua com mais detalhe, spec A.9 item 8). Semáforos (atributo Traffic na âncora do Semaforo: 0 ou 1, a fase): as
	-- lâmpadas Vermelho, Amarelo e Verde do modelo (as peças _Neon que o Swaps junta nos Models de mesmo nome) acendem uma de
	-- cada vez pelo relógio do servidor (todo mundo vê a mesma cor). Cada fase (o "anda" e o "para") dura Phase s e os últimos
	-- Yellow s do "anda" são o amarelo: verde 4 s, amarelo 2 s, vermelho 6 s (a fase 1 é a 0 meio ciclo depois). Os dois da
	-- faixa ficam na mesma fase (os carros dos dois sentidos param juntos para o pedestre atravessar); apagada, a lâmpada vira
	-- plástico com Dim da cor. Com "gráficos baixos" continuam trocando (como o relógio: só escreve na troca)
	Traffic = { Phase = 6, Yellow = 2, Dim = 0.25 },
}

-- Clima de cada zona (StarterPlayerScripts/Weather, Task 30): partículas que seguem a câmera, só na tela de cada jogador.
-- Zones é pelo NOME da zona (Config.Zones[i].Name; sem entrada = sem clima: praça, Praia, Deserto, Cidade Neon e Centro Financeiro).
-- Cada efeito: Kind (o nome), Rate (partículas por segundo na caixa inteira), Color {r,g,b}, Size {de, até} (studs), Life {de, até}
-- (s), Speed {de, até} (studs/s, para baixo; negativo sobe), Wind (studs/s², vento no X), Drop (a altura da caixa acima da câmera) e
-- Spin (giro, graus/s). Box = a caixa de emissão {x, y, z} (studs) em volta da câmera. LowGfx = a parte da taxa com "gráficos baixos".
-- Night = o efeito que toma o lugar do da zona de noite: os vagalumes do Bairro, poucos e perto do chão (Box = a caixa só deles e Floor
-- = a altura do meio dela no mundo, em vez de Drop acima da câmera; Blink = piscam e brilham no escuro; Spread = para todo lado).
local LEAVES = { Kind = "Folhas", Rate = 24, Color = { 214, 150, 40 }, Size = { 0.45, 0.8 }, Life = { 5, 8 }, Speed = { 2, 4 }, Wind = 1.2, Drop = 24, Spin = 120 }
Config.Weather = {
	Box = { 90, 40, 90 },
	LowGfx = 0.5,
	Zones = {
		Bairro = LEAVES,
		["Bairro Nobre"] = LEAVES,
		["Montanha Nevada"] = { Kind = "Neve", Rate = 60, Color = { 245, 250, 255 }, Size = { 0.25, 0.5 }, Life = { 6, 9 }, Speed = { 3, 5 }, Wind = 0.8, Drop = 30, Spin = 40 },
		Vulcao = { Kind = "Cinzas", Rate = 36, Color = { 110, 100, 100 }, Size = { 0.3, 0.7 }, Life = { 5, 8 }, Speed = { 1.5, 3 }, Wind = 1.5, Drop = 30, Spin = 60 },
	},
	Night = {
		Bairro = { Kind = "Vagalumes", Rate = 5, Color = { 214, 255, 116 }, Size = { 0.22, 0.34 }, Life = { 4, 7 }, Speed = { 0.3, 0.9 }, Wind = 0, Drop = 0, Spin = 0,
			Box = { 80, 6, 80 }, Floor = 4, Blink = true, Spread = 180 },
	},
}

-- Clima maluco (as contas no Shared/ClimaRules; Game/Clima manda; StarterPlayerScripts/ClimaFX desenha): a cada Every segundos, entre a corrida e o
-- carro-forte seguinte, o mapa muda por Long segundos. Era no 450, a hora que agora é da corrida (Config.Race): ele entra quando ela já acabou e
-- sai antes do aviso do carro-forte (race_spec confere que os três não se encostam). Order = a fila, sempre a mesma
-- em todos os servidores (trocar de servidor não adianta) e nunca com dois iguais seguidos, nem na emenda. Warn = o aviso engraçado, tanto antes;
-- Counter = o contador junto do relógio das lojas, só no último minuto; Fade = a luz entra e sai devagar. Quem ainda está na lição não vê nada disto.
Config.Clima = {
	Every = 600, Offset = 570, Long = 120, Warn = 12, Counter = 60, Fade = 4,
	Order = { "Apagao", "Dinheiro" },
	-- APAGÃO: "não pagaram a conta de luz". Escurece como noite sem lua, a rua apaga quarteirão por quarteirão, de longe para perto (Wave s, em Steps
	-- vezes), e a câmera e o laser das lojas não funcionam. Light = o alvo do ZoneLight (Clock = a hora; Ambient e Outdoor = o claro da sombra; Moon =
	-- o Brightness). Candles = onde fica cada vela na calçada ({ X, Z }, junto da porta: uma por loja do mapa); Torch = a lanterna do celular na mão de cada um
	-- (as People pessoas mais perto; gráficos leves: só a sua)
	Apagao = {
		Light = { Clock = 23.5, Tint = { 214, 222, 255 }, Saturation = 0.12, Bloom = 0.9, Ambient = { 52, 60, 98 }, Outdoor = { 70, 80, 130 }, Moon = 1.4 },
		Wave = 1.7, Steps = 7, Dead = 0.62, -- Dead = quanto o neon apagado escurece
		Folders = { "Map", "Shops", "SmallShops" }, -- o Museu tem gerador: fica aceso no meio do escuro
		Keep = { Lasers = true, LootItems = true, CashRegister = true, Doors = true, Alarm = true, FechadoSign = true }, -- quem mexe nestes é outro módulo
		Candle = { Model = "VelaGarrafa", Near = 170, Flame = 3.62, Range = 20, Brightness = 2.1, Color = { 255, 164, 70 }, Pop = 0.45, Floor = 0.2 },
		Candles = {
			{ 215.2, 32.4 }, { 485.5, -32.6 }, { 727.6, 32.6 }, { 967.6, -32.6 }, { 1174.3, 32.4 },
			{ 108.6, -36 }, { 304.1, -36 }, { 614.1, -36 }, { 816.7, 36.2 }, { 1096.8, -36.2 },
			{ 215, -36 }, { 490, 36 }, { 736, -36 }, { 970, 36 }, { 1122, 36 }, { 1328, 36 }, -- as seis novas (Pata Suja a Moeda Forte)
		},
		Torch = { Model = "ItemCelular", Scale = 0.36, People = 6, Near = 130, Range = 50, Angle = 66, Brightness = 3.4, Color = { 255, 244, 214 }, Own = 11, Shaft = { Long = 16, Wide = 9, Alpha = 0.84 } },
	},
	-- CHUVA DE DINHEIRO: o helicóptero da polícia ia devolver o dinheiro e o saco rasgou. Cada um vê e pega as suas notas (Game/NoteRain): Waves vezes,
	-- uma a cada Gap s, caem Notes na avenida, perto de onde a pessoa está, e ficam Stay s. Todas juntas valem Trips viagem de roubo da zona dela (o
	-- caixa da loja grande que a arma dela já encara), nunca menos que Least. Desde que a neblina saiu da fila são três chuvas por hora, e não duas: cada
	-- uma vale dois terços, e a hora paga o mesmo (clima_spec). Street = até onde podem cair
	Dinheiro = {
		Light = { Tint = { 247, 255, 234 }, Saturation = 0.34 },
		Trips = 2 / 3, Least = 40, Waves = 6, Notes = 5, Gap = 18, First = 3, Stay = 21,
		Inner = 5, Outer = 28, Apart = 9, Street = { From = 52, To = 1476, Half = 13 },
		Chopper = {
			Model = "Helicoptero", Scale = 0.9, High = 33, Rope = 5, Bag = "SacoRasgado", BagScale = 0.9, Speed = 30, Ahead = 24, Sway = 7, Rotor = 900,
			-- o caminho (ClimaRules.Height): por cima do arco de cada zona (High na distância Flat dele, descendo em Ramp studs) e, na zona Under.Zone, por
			-- baixo dos carros voadores. Ele só para longe dos arcos
			Arch = { High = 68.5, Flat = 12, Ramp = 61 }, Under = { Zone = 4, High = 26.5 },
		},
		-- as notas de enfeite que caem do saco (Low = quantas nos gráficos leves): somem antes de encostar no chão, para ninguém confundir com as de
		-- pegar, e encolhem perto da câmera (de Clear[2] a Clear[1] studs), para nenhuma passar na frente da tela
		Fall = { Bills = 26, Low = 9, Time = 3.4, Wide = 15, Size = { 1.5, 0.07, 0.72 }, Color = { 84, 206, 104 }, Pale = { 206, 255, 210 }, Stop = 3.2, Clear = { 12, 20 } },
	},
}

---------------------------------------------------------------------
-- A CORRIDA DO CAMBURÃO (as contas no Shared/RaceRules; Game/Race manda; RaceScreen, RaceScene e RaceFX desenham): a cada Every segundos uma perua
-- velha leva quem quiser até o fim da avenida, e todo mundo corre de volta para a praça só com as pernas (a velocidade da esteira). Tempos em
-- segundos, pelo relógio do servidor; distâncias em studs.
---------------------------------------------------------------------
Config.Race = {
	-- de meia em meia hora (pedido do dono, 27/12): aos 17min30 e aos 47min30 de cada hora. É o meio do caminho entre dois carros-fortes (150 + 600n), com o
	-- clima maluco logo depois (570 + 600n), e longe da vez do robô gigante do sábado (150 + 1800n), que deixa todo mundo na arena
	Every = 1800, Offset = 1050,
	Card = 60, -- o cartãozinho com o CORRER só aparece no último minuto
	Tick = 10, -- e nos últimos segundos o número pula e faz tique
	-- a largada: a câmera passa pelos corredores (Line) e vem o 3, 2, 1 (Count). O JÁ! é Line + Count depois da hora
	Line = 4, Count = 3,
	Limit = 90, Red = 15, -- do JÁ! até acabar para todo mundo; nos últimos Red o cronômetro fica vermelho e conta para trás
	Stall = 10, -- quem não sai do lugar por tanto tempo não segura mais o pódio dos outros
	Podium = { Wait = 1.5, Time = 5, Near = 90 }, -- quanto depois da última chegada, quanto dura, e até onde a pessoa ainda está "ali" para ver a cena
	Fold = 2, -- os pórticos murcham
	-- o percurso, pelo X do mundo: do fim da zona 5 até a boca da praça, pelo meio da pista. A linha é onde o pórtico inflável pisa: nestes dois
	-- lugares os pés dele cabem na calçada sem nenhum poste, placa ou banco atravessando a perna (test_corrida.py confere)
	From = 1219.5, To = 82,
	Grid = { Behind = 4, Gap = 4.6, PerRow = 9, Back = 5 }, -- os lugares atrás da linha: um do lado do outro
	-- LARGADA POR VEZ: quem corre mais espera Share da diferença para o mais lento, nunca mais que Most
	Handicap = { Share = 0.6, Most = 9.3 },
	-- ARRANCADA: um toque só, em volta do JÁ! de cada um (Early antes, Late depois: 0,35 s ao todo). Lag = quanto a rede pode atrasar o aviso; num
	-- celular lento vale o ping que o servidor mede, até Most
	Dash = { Early = 0.1, Late = 0.25, Times = 1.25, Seconds = 3, Lag = 0.25, Most = 0.7 },
	-- GARRAFINHAS: três fileiras por zona (Rows = em que parte da zona), cada uma em PerRow das faixas (Lanes, no Z; longe das viaturas paradas). Cada
	-- um pega as suas. Reach é menos que meia faixa: correr reto pelo meio não pega nenhuma, tem de mirar
	Bottle = { Rows = { 0.25, 0.5, 0.75 }, Lanes = { -12.5, -7.5, -2.5, 2.5, 7.5, 12.5 }, PerRow = 3, Reach = 2.4, Times = 1.2, Seconds = 2.5 },
	-- a conferência do servidor: olha a cada Check; Slack = quanto alguém pode aparecer à frente do que as pernas dele dão (mais que isso, a corrida
	-- dele não vale); Loose = a folga na linha de chegada; Settle = só confere o lugar da pessoa a partir de tanto antes da vez dela: a posição antiga
	-- que ainda chega da tela logo depois da perua não conta
	Check = 0.1, Slack = 45, Loose = 2, Settle = 1,
	-- o prêmio, em minutos da máquina de dinheiro da pessoa. Join = participou (correu pelo menos JoinPart do caminho) e não chegou a tempo; Own =
	-- bateu o próprio tempo. As primeiras Full do dia pagam cheio; as outras, Rest disso. Eram 3 quando ela vinha de 10 em 10 minutos (a primeira meia
	-- hora de jogo); de meia em meia hora, 6 são as três primeiras horas, e ninguém ganha mais do que ganhava (race_spec faz a conta de 1 a 24 horas)
	Prize = { Places = { 2.5, 1.8, 1.4 }, Finish = 0.9, Join = 0.4, JoinPart = 0.4, Own = 0.5, Full = 6, Rest = 0.25 },
	Memory = "CorridaRecorde", -- o recorde do dia de todos os servidores mora no MemoryStore com este nome e some sozinho
	Rate = 4, -- pedidos ao remoto Race por segundo por jogador
	Event = "corrida", -- no Analytics: em que lugar chegou
	-- os pórticos infláveis: enchem em Time segundos, passando um pouco do ponto (Over); Flat = quanto sobra em pé quando estão vazios. Os pés ficam na
	-- calçada (|Z| de Inside a Outside): os pedestres dão a volta por fora em Curve studs, enquanto eles estão de pé
	Arch = { Time = 1.8, Over = 1.3, Flat = 0.04, Foot = 6.8, Curve = 12, Inside = 24, Outside = 31.6 },
}
-- A corrida na tela (StarterPlayerScripts/RaceScreen), em unidades da interface (a escala da tela cuida do resto)
Config.UI.Race = {
	-- o cartão do último minuto (o lugar é o HudLayout.Race): Drop = a folga na faixa da barra do Roblox (px) e Free = o que os botões dele ocupam nela;
	-- Gap = longe dos botões da fuga; Icon, Nose e Clear = o tênis, quanto a ponta dele sai do cartão e o X; Go = o botão CORRER; Lock = o toque duplo
	-- não desfaz o que acabou de fazer (s)
	W = 326, H = 84, Drop = 4, Free = 190, Gap = 10, Icon = 104, Nose = 16, Clear = 46, Go = { 112, 58 }, Lock = 0.6, Keys = { "R", "ButtonY" }, Order = 6,
	-- o cronômetro, no alto: na tela larga, na faixa da barra do Roblox (o meio dela é livre); na estreita, embaixo dela. Digit e Dot = a largura de cada
	-- algarismo e da vírgula (fixas: o número não treme); Goal = a barra do tempo a bater; Hold = quanto o resultado fica depois da chegada (s).
	-- Board = a placa do resultado: Left = onde começa o que está escrito, depois da medalha (Medal); Tag = a tarja do recorde
	Watch = { H = 60, Digit = 41, Dot = 22, Line = 24, Goal = { 300, 20 }, Top = 5, Wide = 640, Hold = 6, Board = { W = 520, H = 112, Y = 6, Left = 112, Medal = 132, Tag = { 186, 58 } } },
	-- o 3, 2, 1, JÁ! e o VOCÊ SAI EM n: Y = altura na tela; o JÁ! some em Gone segundos; Line = a linha pequena embaixo; Word = o quanto o resultado da
	-- arrancada fica (s)
	Count = { Size = 170, Go = 190, Out = 110, Line = 34, Y = 0.36, Pop = 0.5, Gone = 0.75, Word = 1, Order = 23 },
	-- o botão da arrancada (toque): no lugar do de atacar, de Early segundos antes da vez da pessoa até o fim da janela; nas teclas, a mesma hora
	Dash = { Early = 3, Size = 104, NameH = 26, Icon = 0.84, Keys = { "Space", "ButtonA" } },
	Hide = { "AvenidaHud", "AvenidaClock", "AvenidaRoute", "AvenidaTutorial" }, -- as telas que somem durante a corrida
	PhoneH = 38, -- a linha da corrida em cima dos golpes, no celular do jogo
	Back = 0.35, -- a corrida da pessoa acabou: quanto o resto da tela ainda espera para voltar (s). A cena da chegada começa antes disso
}
-- A corrida no mundo (StarterPlayerScripts/RaceFX): tudo montado na tela de cada um, só enquanto a corrida vale
Config.FX.Race = {
	Road = 0.12, -- o alto da pista
	Near = 240, -- studs: mais longe que isto da câmera, a hélice, as asas da placa e a capivara ficam paradas
	Board = { W = 13.4, H = 3.8, Y = 20.27, Z = 3.34, PPS = 40, Far = 900 }, -- o painel liso do pórtico, onde se escreve (dos dois lados)
	Fan = { At = { 27.3, 2.07, 6.1 }, Turns = 2.4 }, -- a hélice do ventiladorzinho: o eixo, no quadro do pórtico, e voltas por segundo
	Sway = 0.07, -- o balanço enquanto enche (rad)
	Sign = { Tap = 5, Flap = 19, Wing = 0.5, Foot = 0.3, Button = 0.3 }, -- a placa da praça: o pé bate no último minuto; as asas, nos 10 s finais
	-- a capivara juíza: do lado da pista (Side), Start studs na frente de quem larga e, Stay segundos depois do começo, na chegada; Cheer = a festa por quem chega
	Judge = { Side = 20.6, Start = 7, Finish = 3, Stay = 23, Cheer = 2.4, Down = 0.8, Quick = 15, Hop = 0.9 },
	Bottle = { Ring = 3, Drops = 7, Blue = { 74, 168, 255 }, Glow = { 80, 249, 148 } }, -- a garrafinha: a rodela no chão e as gotas quando se pega
	-- o pombo fotógrafo: do outro lado da chegada, Ahead studs depois da linha. Click = quanto dura o clique; Cheer = até quando ele pula depois da foto
	Pigeon = { Ahead = 9, Side = 17.5, Click = 0.25, Cheer = 1.9, Hop = 0.6, Range = 30, Flash = { Color = { 255, 250, 232 }, Brightness = 9, Time = 0.3 } },
	-- A CENA DA CHEGADA (RaceScene; as contas no Shared/RaceCut), em segundos e studs. A fita arrebenta no Snap, e a foto do pombo sai junto.
	-- Push e Free = quanto o peito anda por segundo empurrando a fita e depois dela; Chest = do meio do corpo até o peito; Half e Post = o tamanho de
	-- cada metade da fita e a altura dela na perna do pórtico, e Lift = quanto o peito levanta o meio dela; Shrink e Whip = quanto cada metade encolhe e
	-- chicoteia; Hide = quem está parado nesta faixa da rua some só durante a cena; White = o clarão branco na tela { quanto cobre, quanto dura };
	-- Slow = até quando o corpo de verdade ainda anda para a frente, freando (quem vem atrás não bate nele)
	Finish = {
		Time = 1.4, Snap = 0.5, Push = 5.2, Free = 7.5, Chest = 0.85, Half = 25.25, Post = 3, Lift = 0.7, Slow = 0.45, Shrink = 0.62, Whip = 0.5, Hide = 9, White = { 0.45, 0.3 },
		-- a câmera: { segundo, olho x y z, alvo x y z, lente }; o x é contado da linha, para o lado de onde se vem. De perto do peito para longe, até
		-- caberem o painel com o tempo, a capivara e o pombo
		Eye = {
			{ 0, -9.2, 2.5, 4.6, -0.4, 3.5, 0, 50 },
			{ 0.5, -10.6, 2.3, 4.2, -2.6, 3.5, 0, 48 },
			{ 1.05, -29.5, 3.2, 5, -2.6, 10.9, -1.4, 60 },
			{ 1.4, -31, 3.4, 5.2, -2.4, 11.5, -1.6, 60 },
		},
		-- o confete que sai do rasgo: quantos (gráficos baixos: Low), o tamanho, a velocidade para os lados, a de subir, a queda, o quanto o tempo corre
		-- devagar (Slow) e as cores
		Bits = { Count = 34, Low = 12, Size = { 0.34, 0.5, 0.06 }, Side = 17, Up = { 9, 20 }, Fall = 26, Slow = 0.75, Colors = { { 236, 58, 62 }, { 255, 252, 244 }, { 255, 214, 40 }, { 34, 178, 88 }, { 36, 104, 232 } } },
	},
	-- A LARGADA (RaceScene; as contas no Shared/RaceCut), em segundos desde a hora da corrida no servidor: o aviso que chega atrasado entra no meio, e
	-- depois do Late não entra. Acaba antes do "3" (Config.Race.Line). O x é contado da linha para trás, o z do meio da rua. Van = a perua: vem de From
	-- studs atrás e freia de lado no Stop { x, z }, com a porta para a fila (Skid = em que parte do caminho ela começa a virar; Rock = quanto pende no
	-- tranco, em graus); Door = { quando abre, em quanto tempo, quando fecha } e Slide = quanto a porta corre; no Out ela sai numa curva de Radius studs,
	-- com Push de aceleração. Hop = cada um pula da porta (Gate, no quadro da perua) para o lugar dele: At = o primeiro, Each = quanto o último espera por
	-- ele, Time = o voo, High = a altura. Eye = a câmera baixa na frente da fila: de Near (vendo a perua) para Far, em Back { quando, quanto demora },
	-- olhando para o Row, onde a fila fica (o Behind do Config.Race.Grid); a partir do Go ela desliza de uma ponta à outra (com um só, Span para cada lado),
	-- Look = a altura do alvo e Lens = a lente { na perua, na fila }. Cut = o corte para trás da pessoa: a câmera sai do Shoulder (contado da câmera do
	-- jogo) e chega nela. Most e Low = quantas cópias, no máximo. Tag = o nome e a velocidade em cima da cabeça, numa plaquinha escura (Plate = quanto ela
	-- deixa ver através)
	Start = {
		Time = 3.6, Late = 1.4, Cut = 2.8, Most = 8, Low = 3,
		Van = { From = 74, In = 0.95, Stop = { 20, -2 }, Skid = 0.45, Rock = 5, Door = { 0.92, 0.14, 1.9 }, Slide = 3, Out = 2.05, Radius = 10, Push = 110 },
		Hop = { At = 1, Each = 0.45, Time = 0.42, High = 2.4, Gate = { 3.4, 1.3, -1.1 } },
		Eye = { Near = 3, Far = -7.2, Row = 4, Back = { 0.9, 0.5 }, Go = 1.3, Span = 2.4, Y = 2.2, Look = { 3.6, 3.75 }, Lens = { 56, 52 } },
		Shoulder = { 4.5, -2.6, -7 }, Tag = { W = 3.9, H = 1.7, Up = 2.2, Far = 90, Plate = 0.12 },
	},
	-- O PÓDIO (RaceScene; as contas no Shared/RaceCut): em segundos desde o aviso do servidor e em studs, no quadro do desenho dele (a frente é o -Z).
	-- At = o meio dele no chão da calçada da praça, de frente para a rua; Time = a cena de quem assiste (acaba antes de ele murchar) e Late = até quando
	-- ela ainda pode começar; Steps = o tampo do degrau do 1º, do 2º e do 3º { para o lado, altura }; Up = em quanto tempo ele enche e Over = quanto passa
	-- do ponto; Medal = a hora da medalha de cada lugar (a do 1º por último), Drop = em quanto tempo ela desce de High studs até o peito, e Mix = quanto
	-- a pessoa leva para começar a dançar; Judge = a capivara: Hop (metade do pulo, s), Behind e Above (atrás do degrau e acima do tampo) e, depois da última
	-- medalha, Go segundos até o lugar dela em Side; Pigeon = onde o pombo fica, e a hora da foto; Hide = quem passa nesta caixa some só durante a cena
	-- { para cada lado, para trás, para a frente }; Tag = o nome e o tempo em cima da cabeça
	Podium = {
		At = { 65.5, 0.12, -37.4 }, Time = 4.8, Late = 1.4, Steps = { { 0, 3.84 }, { 4.68, 2.56 }, { -4.68, 1.28 } }, Up = 0.8, Over = 1.5, Flat = 0.04,
		Medal = { 2.25, 1.6, 0.95 }, Drop = 0.26, High = 3, Mix = 0.22,
		Judge = { Hop = 0.32, Behind = 3.9, Above = 2.3, Go = 0.8, Side = { 9.4, -1.2 } },
		Pigeon = { Side = { -7.6, -6.4 }, Photo = 3.5 },
		Hide = { 15, 7, 22 }, Tag = { W = 5.2, H = 1.7, Up = 1.9, Far = 130 }, Ring = { Color = { 255, 222, 96 }, Time = 0.5, Grow = 2 },
		-- a câmera: { segundo, olho x y z, alvo x y z, lente }, contada do At, com o x e o z da rua: começa embaixo, sobe com ele e dá a volta pela frente
		Eye = {
			{ 0, 6.4, 2.4, 15.2, 0.6, 3.6, 0, 56 },
			{ 0.9, 5.8, 4.4, 15.4, 0.8, 5, 0, 54 },
			{ 2.25, 0.4, 5.6, 15, 0, 6, 0, 54 },
			{ 3.5, -3.6, 5.2, 16.6, -0.2, 5.9, 0, 54 },
			{ 4.8, -4.6, 4.9, 17.4, 0, 5.9, 0, 55 },
		},
		Bits = { Count = 40, Low = 14, Size = { 0.34, 0.5, 0.06 }, Side = 9, Up = { 9, 19 }, Fall = 17, Slow = 0.8, Colors = { { 255, 214, 40 }, { 255, 252, 244 }, { 34, 178, 88 }, { 36, 104, 232 }, { 236, 58, 62 } } },
	},
}

-- Pedestres nas calçadas (Task 34, spec A.5): gente andando nas calçadas e na praça, só na tela de cada jogador
-- (StarterPlayerScripts/Pedestrians; as contas no Shared/WalkPlan; as pistas são as peças Lane da pasta Map.Walkways). Puro
-- enfeite: sem colisão, toque nem consulta; não mexem no jogo, nos seguranças nem na polícia. PerPlayer pedestres por jogador
-- (LowGfx com "gráficos leves", LowMore no segundo degrau deles) nas pistas da zona dele, das vizinhas e da praça, com Outfits roupas; andam de Speed[1] a
-- Speed[2] studs/s, param de Pause[1] a Pause[2] s na ponta da pista e, com o alarme de uma loja (Remotes.Effect "Siren") a
-- até FleeRadius studs (da porta da frente da loja), correm para longe a FleeSpeed studs/s por FleeTime s.
Config.Pedestrians = { PerPlayer = 12, LowGfx = 6, LowMore = 3, Outfits = 12, Speed = { 4, 6.5 }, Pause = { 2.4, 5 }, FleeRadius = 60, FleeTime = 6, FleeSpeed = 14 }
-- O povo da rua (quem monta os corpos: ServerScriptService/Game/PedestrianBodies; quem anda com eles: StarterPlayerScripts/Pedestrians; as contas:
-- Shared/PedRig; o jeito de cada um se mexer: Shared/PedClips). Cada pessoa é um boneco com as juntas do R15 (Rig: o boneco em pé, o chão em 0 e a frente
-- para -Z) feito das peças do modelo Body, que todos dividem, pintadas com as cores dela, mais o modelo só dela (Model: cabelo, roupa de volume e a
-- tralha). Sem os modelos (ID 0, ou depois de ModelWait s), a pessoa é o R15 do Roblox com a mesma roupa pintada e as peças do Extras. Uma pessoa por
-- número: Config.Pedestrians.Outfits é quantas são.
--   Wear    o que se veste em cada parte: { peça do Body, cor da pessoa, peça soldada por cima, cor dela... }; a pessoa troca o que for diferente
--   Turn    as peças que dão meia-volta no lado esquerdo
--   Often   quem aparece mais numa zona, e quantas vezes mais que os outros: { [zona] = { Id = vezes } }
--   People  Id, Name (só para as fotos), Model, Zones (as zonas dela; sem Zones anda em todas), Scale = { altura, largura }, Head = tamanho da cabeça, Colors,
--           Wear, Scream = a boca do modelo dela (as outras trocam pela Susto do Body), Ball = a bola é uma peça solta, Clerk = também atende em loja
--           (o Crowd) e Extras = a reserva em peças: { rótulo que começa pelo membro, forma, tamanho, onde (no quadro do membro), cor, giro, material };
--           Cylinder fica em pé ({ altura, largura, fundo }) e Roll, deitado de lado
-- Na tela: a pasta dos corpos é esperada BodyWait s (sem ela, nenhum pedestre, sem aviso; ela aparece com o primeiro corpo pronto) e mais BodyWait s pelos
-- outros corpos; só se mexe quem está a até Range studs da câmera. O andar próprio, a mania, a cara e o tchau vão até Near studs (NearLow com gráficos baixos)
-- e não tocam com "menos movimento": aí vale o andar do Roblox. TurnRate = o giro na meia-volta (rad/s).
--   Scare   quem ouve o alarme pula de susto Time s antes de correr, cada um um pouco depois (o susto corre a Speed studs/s); Eyes e Mouth = quanto os
--           olhos e a boca crescem
--   Talk    quanto a boca cresce, no máximo, em quem fala sozinho na mania (PedClips.Mouth)
--   Wave    o tchau para o jogador que passa a até Range studs: no máximo um a cada Every s em toda a rua, e o mesmo pedestre só depois de Again s
--   Blink   de quanto em quanto tempo pisca (s) e quanto dura
-- Cores em { R, G, B }.
Config.PedestrianLook = {
	BodyWait = 15,
	ModelWait = 10,
	Range = 300,
	Near = 90,
	NearLow = 45,
	TurnRate = 9,
	Scare = { Time = 0.45, Speed = 130, Eyes = 1.22, Mouth = 2.2 },
	Talk = 1.8,
	Wave = { Range = 13, Every = 12, Again = 40 },
	Blink = { Every = { 2.2, 6 }, Time = 0.11 },
	Body = "PedCorpo",
	Rig = {
		Root = 3, -- a altura do meio da HumanoidRootPart
		Joints = {
			{ "Root", "HumanoidRootPart", "LowerTorso", { 0, 1.95, 0 } },
			{ "Waist", "LowerTorso", "UpperTorso", { 0, 2.2, 0 } },
			{ "Neck", "UpperTorso", "Head", { 0, 3.4, 0 } },
			{ "RightShoulder", "UpperTorso", "RightUpperArm", { 0.8, 3.12, 0 } },
			{ "RightElbow", "RightUpperArm", "RightLowerArm", { 0.93, 2.52, 0 } },
			{ "RightWrist", "RightLowerArm", "RightHand", { 0.97, 1.92, 0 } },
			{ "RightHip", "LowerTorso", "RightUpperLeg", { 0.36, 1.85, 0 } },
			{ "RightKnee", "RightUpperLeg", "RightLowerLeg", { 0.38, 1.1, 0 } },
			{ "RightAnkle", "RightLowerLeg", "RightFoot", { 0.39, 0.4, 0.03 } },
		},
	},
	Turn = { "Braco", "Manga", "Antebraco", "Coxa", "Bermuda", "Canela" },
	Wear = {
		Mouth = { "BocaRiso", "Dentes" },
		Torso = { "Tronco", "Shirt" },
		Hip = { "Quadril", "Pants" },
		Arm = { "Manga", "Shirt" },
		Fore = { "Antebraco", "Skin" },
		Hand = { "Mao", "Skin" },
		Leg = { "Coxa", "Pants" },
		Shin = { "Canela", "Pants" },
		Foot = { "Tenis", "Shoes", "Sola", "Sole" },
	},
	Often = { [6] = { Executivo = 3 } }, -- o Centro Financeiro é de quem anda de terno
	People = {
		{ -- anda em todas
			Id = "Vo", Name = "Vó Cida", Model = "PovVo", Scale = { 0.84, 0.94 }, Head = 0.98, Clerk = true, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 206, 150, 112 }, Shirt = { 112, 84, 190 }, Pants = { 112, 84, 190 }, Shoes = { 255, 122, 172 }, Sole = { 255, 236, 222 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Shin = { "Canela", "Skin" }, Mouth = {} },
			Extras = {
				{ "HeadCabelo", "Ball", { 1.5, 1.1, 1.5 }, { 0, 0.35, 0.1 }, { 200, 198, 210 } }, { "HeadBobes", "Roll", { 0.8, 0.42, 0.42 }, { 0, 0.92, 0 }, { 255, 112, 168 } },
				{ "HeadBobes", "Roll", { 0.7, 0.4, 0.4 }, { 0, 0.68, -0.52 }, { 255, 112, 168 } }, { "TorsoXale", "Block", { 2.1, 0.7, 1.2 }, { 0, 0.5, 0 }, { 255, 196, 92 } },
				{ "HandRCesta", "Block", { 0.6, 0.55, 0.95 }, { 0, -0.75, 0 }, { 232, 176, 104 } }, { "HandLColher", "Block", { 0.14, 0.14, 1.1 }, { 0, 0, -0.45 }, { 232, 176, 104 } },
			},
		},
		{ -- anda em todas
			Id = "Entregador", Name = "Jeferson", Model = "PovEntregador", Scale = { 1, 1 }, Head = 1, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 150, 98, 64 }, Shirt = { 232, 60, 52 }, Pants = { 46, 54, 84 }, Shoes = { 40, 42, 54 }, Sole = { 250, 250, 246 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Shoes" }, Mouth = {} },
			Extras = {
				{ "HeadCapacete", "Ball", { 1.6, 1.2, 1.5 }, { 0, 0.42, 0.16 }, { 255, 122, 28 } }, { "TorsoCaixa", "Block", { 2, 1.8, 1.4 }, { 0, 0.3, 1.25 }, { 255, 122, 28 } },
				{ "TorsoTampa", "Block", { 2.1, 0.25, 1.5 }, { 0, 1.3, 1.25 }, { 38, 44, 66 } }, { "HandRPastel", "Block", { 0.25, 0.45, 1 }, { 0, -0.35, 0 }, { 246, 180, 74 } },
			},
		},
		{ -- anda em todas
			Id = "Executivo", Name = "Norberto", Model = "PovExecutivo", Scale = { 1.09, 0.92 }, Head = 0.94, Clerk = true, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 244, 200, 166 }, Shirt = { 250, 250, 248 }, Pants = { 52, 62, 104 }, Shoes = { 66, 40, 34 }, Sole = { 34, 28, 32 } },
			Wear = { Arm = { "Manga", "Pants" }, Fore = { "Antebraco", "Pants" }, Mouth = {} },
			Extras = {
				{ "HeadCabelo", "Block", { 1.3, 0.5, 1.3 }, { 0, 0.5, 0.06 }, { 74, 50, 38 } }, { "TorsoGravata", "Block", { 0.36, 1.1, 0.06 }, { 0, 0.1, -0.54 }, { 236, 56, 64 } },
				{ "HandLMaleta", "Block", { 0.35, 0.9, 1.3 }, { 0, -0.65, 0 }, { 150, 88, 48 } },
			},
		},
		{ -- anda em todas
			Id = "Estudante", Name = "Bia", Model = "PovEstudante", Scale = { 0.86, 0.9 }, Head = 1.04, Clerk = true, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 142, 92, 62 }, Shirt = { 250, 250, 248 }, Pants = { 38, 84, 196 }, Shoes = { 255, 98, 140 }, Sole = { 250, 250, 246 } },
			Wear = { Leg = { "Coxa", "Skin" }, Shin = { "Canela", "Skin" }, Mouth = {} },
			Extras = {
				{ "HeadCabelo", "Ball", { 1.45, 1, 1.45 }, { 0, 0.4, 0.1 }, { 74, 40, 44 } }, { "HeadCabelo", "Ball", { 1, 1, 1 }, { -0.9, 0.85, 0.1 }, { 74, 40, 44 } },
				{ "HeadCabelo", "Ball", { 1, 1, 1 }, { 0.9, 0.85, 0.1 }, { 74, 40, 44 } }, { "HeadFone", "Block", { 2, 0.6, 0.6 }, { 0, -0.05, 0 }, { 255, 92, 158 } },
				{ "TorsoMochila", "Block", { 1.6, 2, 0.8 }, { 0, -0.3, 0.9 }, { 36, 196, 178 } },
			},
		},
		{
			Id = "Craque", Name = "Juninho", Model = "PovCraque", Zones = { 0, 1 }, Scale = { 0.97, 0.95 }, Head = 1.02, Ball = "Bola", Clerk = true, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 112, 74, 50 }, Shirt = { 250, 250, 246 }, Pants = { 24, 96, 214 }, Shoes = { 255, 98, 40 }, Sole = { 250, 250, 246 } },
			Wear = { Arm = { "Braco", "Skin" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Mouth = {} },
			Extras = {
				{ "HeadLoiro", "Ball", { 1.8, 0.9, 1.8 }, { 0, 0.68, 0 }, { 255, 226, 134 } }, { "TorsoCamisa", "Block", { 1.6, 1.9, 1.1 }, { 0, -0.35, 0 }, { 250, 250, 246 } },
				{ "TorsoListra", "Block", { 0.5, 1.92, 1.12 }, { 0, -0.35, 0 }, { 24, 96, 214 } }, { "RootBola", "Ball", { 0.84, 0.84, 0.84 }, { 0.36, -2.58, -1 }, { 250, 250, 246 } },
			},
		},
		{
			Id = "Surfista", Name = "Kauã", Model = "PovSurfista", Zones = { 2 }, Scale = { 1.05, 1 }, Head = 0.97, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 208, 138, 86 }, Pants = { 255, 98, 84 }, Shoes = { 24, 186, 196 } },
			Wear = {
				Torso = { "Tronco", "Skin" }, Arm = { "Braco", "Skin" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Skin", "Chinelo", "Shoes" }, Mouth = {},
			},
			Extras = {
				{ "HeadCabelo", "Ball", { 1.5, 1.1, 1.5 }, { 0, 0.38, 0.12 }, { 232, 184, 96 } }, { "HeadCabelo", "Block", { 1.2, 1.1, 0.4 }, { 0, -0.35, 0.62 }, { 232, 184, 96 } },
				{ "HandRPrancha", "Block", { 0.22, 1.15, 4.7 }, { -0.35, 0.4, 0 }, { 255, 246, 224 }, { -9, -2, 15 } },
				{ "HandRFaixa", "Block", { 0.25, 0.35, 4.72 }, { -0.35, 0.4, 0 }, { 255, 98, 84 }, { -9, -2, 15 } },
			},
		},
		{
			Id = "Vendedor", Name = "Seu Tião", Model = "PovVendedor", Zones = { 1, 2 }, Scale = { 0.98, 1 }, Head = 0.98, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 104, 68, 48 }, Shirt = { 255, 236, 120 }, Pants = { 246, 246, 240 }, Shoes = { 40, 150, 90 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Skin", "Chinelo", "Shoes" }, Mouth = {} },
			Extras = {
				{ "HeadBone", "Cylinder", { 0.4, 1.3, 1.3 }, { 0, 0.6, 0.03 }, { 248, 250, 252 } }, { "HeadAba", "Block", { 1.1, 0.1, 0.5 }, { 0, 0.45, -0.8 }, { 255, 128, 30 } },
				{ "TorsoIsopor", "Block", { 2.1, 1, 1.1 }, { 0, -0.5, -1.1 }, { 248, 250, 252 } }, { "TorsoTampa", "Block", { 2.2, 0.18, 1.2 }, { 0, 0.1, -1.1 }, { 255, 128, 30 } },
			},
		},
		{
			Id = "Turista", Name = "Walter", Model = "PovTurista", Zones = { 2, 3 }, Scale = { 1.03, 1.08 }, Head = 0.98, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 242, 140, 114 }, Shirt = { 250, 248, 240 }, Floral = { 20, 168, 176 }, Pants = { 226, 200, 146 }, Shoes = { 122, 74, 44 } },
			Wear = {
				Torso = { "Barriga", "Skin" }, Arm = { "Manga", "Floral" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Shirt", "Chinelo", "Shoes" }, Mouth = {},
			},
			Extras = {
				{ "HeadPalha", "Cylinder", { 0.12, 2.9, 2.8 }, { 0, 0.5, 0 }, { 246, 210, 128 } }, { "HeadPalha", "Cylinder", { 0.5, 1.4, 1.35 }, { 0, 0.78, 0 }, { 246, 210, 128 } },
				{ "HeadFita", "Cylinder", { 0.16, 1.5, 1.45 }, { 0, 0.62, 0 }, { 236, 74, 82 } }, { "TorsoBoia", "Cylinder", { 0.46, 2.4, 2.1 }, { 0, -0.5, -0.08 }, { 255, 214, 66 } },
				{ "TorsoBoia", "Ball", { 0.56, 0.58, 0.56 }, { 0.58, 0, -0.76 }, { 255, 214, 66 } }, { "HandLMapa", "Block", { 1.35, 0.05, 1 }, { 0, 0, -0.5 }, { 255, 246, 222 } },
			},
		},
		{
			Id = "Roqueiro", Name = "Zeca", Model = "PovRoqueiro", Zones = { 3, 4 }, Scale = { 1.04, 0.92 }, Head = 0.97, Clerk = true, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 240, 198, 172 }, Shirt = { 236, 234, 230 }, Pants = { 62, 78, 128 }, Shoes = { 40, 34, 44 }, Sole = { 86, 80, 92 } },
			Wear = { Arm = { "Braco", "Skin" }, Fore = { "Antebraco", "Skin" }, Mouth = {} },
			Extras = {
				{ "HeadMoicano", "Block", { 1.1, 0.9, 1 }, { 0, 0.9, 0.05 }, { 60, 226, 98 } }, { "HeadPonta", "Block", { 0.6, 0.4, 0.6 }, { 0, 1.5, 0.05 }, { 236, 255, 92 } },
				{ "TorsoColete", "Block", { 1.56, 1.5, 0.9 }, { 0, -0.05, 0.12 }, { 52, 46, 62 } }, { "HipUrso", "Ball", { 0.36, 0.6, 0.36 }, { -0.88, -0.6, -0.15 }, { 255, 146, 190 } },
				{ "HandLGuitarra", "Block", { 1.35, 0.25, 1.8 }, { 0, 0, 1.7 }, { 230, 40, 58 }, { 0, 0, -22 } }, { "HandLBraco", "Block", { 0.2, 0.16, 2.2 }, { 0, 0, -0.3 }, { 84, 50, 46 }, { 0, 0, -22 } },
			},
		},
		{
			Id = "DJ", Name = "DJ Nati", Model = "PovDJ", Zones = { 4 }, Scale = { 0.97, 0.92 }, Head = 1.02, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 98, 62, 46 }, Shirt = { 36, 34, 48 }, Jacket = { 92, 44, 168 }, Pants = { 36, 34, 48 }, Shoes = { 255, 60, 172 }, Sole = { 50, 240, 255 } },
			Wear = { Arm = { "Manga", "Jacket" }, Mouth = {} },
			Extras = {
				{ "HeadCabelo", "Ball", { 1.5, 1.1, 1.5 }, { 0, 0.35, 0.1 }, { 48, 34, 52 } }, { "HeadOculos", "Block", { 1.1, 0.32, 0.16 }, { 0, 0.1, -0.6 }, { 255, 60, 172 }, nil, "Neon" },
				{ "TorsoSom", "Roll", { 1.5, 0.9, 0.9 }, { 1.3, 1.35, 0 }, { 36, 34, 48 }, { 0, 90, 0 } }, { "TorsoAlto", "Roll", { 0.08, 0.76, 0.76 }, { 1.3, 1.35, -0.75 }, { 255, 60, 172 }, { 0, 90, 0 }, "Neon" },
			},
		},
		{
			Id = "Madame", Name = "Dona Vivi", Model = "PovMadame", Zones = { 5, 6 }, Scale = { 1.02, 0.92 }, Head = 0.96, Clerk = true, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 232, 182, 148 }, Shirt = { 18, 140, 110 }, Pants = { 18, 140, 110 }, Gloves = { 252, 246, 238 }, Shoes = { 240, 66, 74 }, Sole = { 244, 206, 142 } },
			Wear = { Fore = { "Antebraco", "Gloves" }, Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Shoes", "Sola", "Sole" }, Mouth = {} },
			Extras = {
				{ "HeadLenco", "Ball", { 1.55, 1.2, 1.5 }, { 0, 0.34, 0.14 }, { 255, 84, 118 } }, { "HeadOculos", "Block", { 1.1, 0.34, 0.14 }, { 0, 0.1, -0.6 }, { 28, 26, 36 } },
				{ "TorsoPele", "Cylinder", { 0.35, 1.7, 1.3 }, { 0, 0.75, 0 }, { 252, 246, 238 } }, { "HandLBolsa", "Block", { 0.4, 0.7, 1 }, { 0, -0.6, 0 }, { 240, 66, 74 } },
			},
		},
		{
			Id = "Jardineiro", Name = "Seu Chico", Model = "PovJardineiro", Zones = { 1, 5 }, Scale = { 0.97, 1.06 }, Head = 1, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 198, 144, 102 }, Shirt = { 244, 120, 84 }, Pants = { 54, 100, 176 }, Gloves = { 246, 214, 142 }, Shoes = { 84, 150, 80 }, Sole = { 60, 110, 62 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Shoes" }, Mouth = {} },
			Extras = {
				{ "HeadChapeu", "Cylinder", { 0.12, 2.1, 2.1 }, { 0, 0.45, 0.15 }, { 240, 200, 104 }, { 25, 0, 0 } }, { "HeadChapeu", "Cylinder", { 0.5, 1.3, 1.3 }, { 0, 0.72, 0.26 }, { 240, 200, 104 }, { 25, 0, 0 } },
				{ "HandRRegador", "Cylinder", { 0.7, 0.7, 0.7 }, { 0, -0.55, 0 }, { 255, 190, 40 } }, { "TorsoVaso", "Cylinder", { 0.7, 0.9, 0.9 }, { -1.3, -0.2, -0.85 }, { 204, 96, 56 } },
				{ "TorsoFolha", "Block", { 0.4, 1.9, 0.15 }, { -1.3, 1, -0.85 }, { 46, 148, 78 } },
			},
		},
	},
}

-- Bichinhos (Task 35, spec A.9 item 3): pombos na praça, caranguejos na areia da Praia e um cachorro ou um gato com 1 em cada 4
-- pedestres, só na tela de cada jogador (StarterPlayerScripts/Critters; as contas no Shared/CritterRules; os lugares são as peças
-- fantasmas da pasta Map.Critters, do gerador). Puro enfeite: sem colisão, toque nem consulta. Os modelos são o Pombo, o
-- Caranguejo, o Cachorro e o Gato do Config.Models (sem eles, um bichinho de blocos, trocado pelo modelo quando ele chega: a tela
-- procura de novo a cada Retry s). A mais de Range studs da câmera o bicho fica parado, sem conta nenhuma; com "gráficos baixos"
-- (LowGfx) fica 1 em cada LowGfx pombos e caranguejos (os bichos dos pedestres caem pela metade junto com os pedestres).
Config.Critters = {
	Range = 200,
	LowGfx = 2,
	Retry = 1,
	-- pombos (peças Pombos: o chão de um bando): PerFlock por bando, cada um andando numa volta de Wander studs (WanderSpeed rad/s)
	-- em volta do lugar dele, com o corpo (Body) dentro do lugar, e bicando o chão (abaixa a cabeça Peck.Angle graus na parte
	-- Share de cada Peck.Period s). Um jogador a até FleeRadius studs de um pombo (no chão, e até isso de altura): o bando voa
	-- Distance studs para o outro lado e Height (±Lift) para cima em TakeOff s, espalhado Scatter vezes como no chão, e dá voltas
	-- de raio Circle (CircleSpeed rad/s) lá longe; depois de ReturnAfter s, sem ninguém a até ReturnRadius do lugar, pousa em
	-- Landing s. No voo as asas (AsaE e AsaD do modelo, em volta do eixo Z na dobradiça Hinge, a da direita; a da esquerda é o
	-- espelho em X) batem Flap graus FlapRate vezes por segundo.
	Pigeons = {
		PerFlock = 6,
		Body = 1,
		Wander = 0.5,
		WanderSpeed = { 0.35, 0.7 },
		Peck = { Period = { 1.4, 2.6 }, Share = 0.3, Angle = 40 },
		FleeRadius = 8,
		ReturnRadius = 16,
		ReturnAfter = 8,
		TakeOff = 1.5,
		Landing = 3,
		Distance = 36,
		Height = 22,
		Lift = 2,
		Scatter = 1.5,
		Circle = 7,
		CircleSpeed = 1.1,
		Flap = 55,
		FlapRate = 6,
		Hinge = { 0.3, 0.86, 0.05 },
	},
	-- caranguejos (peças Areia: um trecho de areia da Praia): PerArea por trecho, andando de lado a Speed studs/s por Walk s,
	-- parando Pause s e virando até Turn graus; o corpo (Radius: as patas e as garras) nunca sai do trecho. Revisão final da parte E: 2
	-- por trecho (eram 3; cada caranguejo tem 1.460 triângulos e o fim oeste da zona 1 vê 4 trechos: a vista de lá passava do teto)
	Crabs = { PerArea = 2, Radius = 1.2, Speed = { 1.5, 3 }, Walk = { 1, 3 }, Pause = { 0.5, 2.5 }, Turn = 70 },
	-- cachorros e gatos: 1 em cada Every pedestres (os Kinds em roda, pelo número do pedestre) anda com um AO LADO dele, como na
	-- guia: Side studs de lado da linha da pista (o corpo do dono, 1, a meia largura do cachorro, 0,59, e uma folga), no lado da
	-- pista com mais espaço (o atributo PetSide da peça Lane, do gerador; o mesmo a pista inteira) e Ahead na frente. Onde ao
	-- lado bateria em alguma coisa (PetBlocks): perto das pontas da pista espera no lado, na beira do trecho livre, e o dono passa;
	-- no meio da pista para no lado, deixa o dono passar e entra atrás dele, na linha da pista, a Heel dele (e sai de novo para o
	-- lado depois). O lugar muda aos poucos enquanto o dono anda (CritterRules.PetSpot) e nunca passa pelo corpo dele.
	-- Corre atrás desse lugar a até Follow studs/s (a mais de Snap, pula para lá: o pedestre renasceu em outra pista) e, andando,
	-- quica Hop studs StepRate vezes por segundo
	Pets = { Every = 4, Kinds = { "Cachorro", "Gato" }, Side = 1.7, Ahead = 0.5, Heel = 2.6, Follow = 16, Snap = 12, Hop = 0.12, StepRate = 4 },
}

-- "Gráficos baixos" (atributo LowGfx do jogador; revisão final da parte A, I3): o celular desenha menos modelo 3D. Com ele ligado,
-- a tela (StarterPlayerScripts/ModelCull, as contas no Shared/CullRules) tira do mapa, só nela, o clone Model3D de cada âncora
-- mais longe da câmera (no chão) que ModelCullRange studs, ou SizeFactor vezes o tamanho do modelo, o que for maior: o grande
-- (montanha, vulcão, prédio, guindaste) só some quando fica pequeno na tela. Volta a até essa distância e some só CullMargin
-- studs depois dela (não pisca na borda). ModelCullRange = 300 é o raio da conta "por vista" do celular (VIEW_RADIUS do
-- test_swap_triangle_budget, decisão R32): com gráficos baixos a tela desenha perto do que essa conta mede (no pior centro de
-- zona, uns 520.000 triângulos de âncoras em vez dos 1.056.000 de todas). A tela olha pelo menos CullPerFrame âncoras por quadro
-- (a volta inteira e o jeito de sumir e voltar são do Config.CullSmooth, mais abaixo). A colisão nunca
-- muda (a Hitbox e as peças em blocos ficam); as âncoras com peça que se mexe (Pivot_<Rótulo>) não somem; a casca quase
-- invisível das lojas e das portas (Config.Combat.WallModelAlpha, que colide e segura tiro no servidor) some só da tela.
-- More = o segundo degrau, só do automático (Config.AutoGfx): o mesmo corte, mais perto. Ease = quando ele liga sozinho, a distância vai fechando de
-- From studs até a dela em Time segundos: o mais longe some primeiro, em vez de tudo de uma vez.
Config.LowGfx = {
	ModelCullRange = 300, SizeFactor = 6, CullMargin = 40, CullPerFrame = 40,
	More = { ModelCullRange = 200, SizeFactor = 5, CullMargin = 30 },
	Ease = { From = 1200, Time = 6 },
}

-- Os GRÁFICOS LEVES QUE LIGAM SOZINHOS (as contas no Shared/GfxRules, a medida na StarterPlayerScripts/AutoGfx, a lembrança no Game/Gfx). O Roblox já baixa
-- a qualidade sozinho, mas nunca desenha a menos de 500 studs: num aparelho que mesmo assim engasga, o jogo liga o LowGfx por conta própria.
--   Quadro lento = mais de Slow segundos (menos de 25 por segundo; quem trava em 30 para poupar a bateria não conta). A cada Window segundos de jogo a janela
--   é ruim se Share do tempo foi em quadro lento (vale 2 se a média passou de Awful), e boa se não (desconta 1). Com Need pontos, sobe um degrau: o LowGfx e,
--   se continuar, o LowGfxMore. Um quadro de Gone segundos ou mais é o app que foi para trás, ou o mapa chegando: a janela recomeça.
--   Settle = os primeiros segundos com o boneco na mão não contam; Rest = nem os de depois de um degrau; Back = nem os de quem voltou para o app.
--   Desk = o que muda no computador: só abaixo de 20 por segundo. Entre 20 e 25 ainda dá para jogar, e só gravar a tela já derruba até aí.
--   Sure = em quantas visitas o mesmo aparelho precisa engasgar para já entrar leve; a escolha à mão nos Ajustes vale na hora, vale sempre e fica guardada.
--   Rate = recados por segundo que o servidor aceita; Event = o nome no analytics (valor: o degrau; campos: como ligou e se é tela de toque).
Config.AutoGfx = {
	Enabled = true, Slow = 0.04, Window = 2, Share = 0.5, Awful = 0.08, Need = 5, Gone = 1, Settle = 8, Rest = 8, Back = 3, Top = 2, Sure = 2,
	Rate = 0.5, Event = "grafico_leve",
	Desk = { Slow = 0.05 },
}

-- O miúdo de longe (o mesmo ModelCull, com qualquer gráfico): flor, arbusto, cone, pedra e banco, com o maior lado de até Size studs, somem da
-- tela a ModelCullRange studs da câmera (com a folga CullMargin). A essa distância um banco tem uns 7 pixels num celular: ninguém sente falta, e
-- a vista mais cheia do mapa perde uns 30.000 triângulos. Scan = quantas peças do mapa a primeira varredura olha por quadro (não trava a entrada).
-- Crowd = a distância enquanto um grandão está na rua (o carro-forte, o Delegado Robô): o miúdo de longe dá o lugar dele no peso da vista.
Config.Details = { Size = 5, ModelCullRange = 170, SizeFactor = 0, CullMargin = 25, Scan = 1500, Crowd = 110 }

-- Os gráficos leves no COMPUTADOR (sem tela de toque): o mesmo corte do Config.LowGfx, mais longe, e o prédio só some bem pequeno. A tela é grande, e o que
-- aparece de repente se vê muito mais. Correndo pela avenida, o primeiro degrau tem uns 65% das peças do jogo normal e o segundo, uns 55% (no celular, 50% e
-- 45%: conta do tools/preview/telacorre).
Config.LowGfxDesk = {
	ModelCullRange = 400, SizeFactor = 15, CullMargin = 40,
	More = { ModelCullRange = 240, SizeFactor = 10, CullMargin = 30 },
}

-- COMO um modelo some e volta (o ModelCull, com qualquer gráfico): nada pula na frente de quem corre (dono, 28/12: "indo pra frente o mapa está bugando").
--   Round = a volta em todas as âncoras leva isto (s), um pouco por quadro. Jump = a câmera que anda mais que isto num quadro só (studs) pulou: nasceu, voltou
--   para a base, a cena de uma loja. Aí vale na hora, o mais perto primeiro. Show = quantas peças entram no mapa ou saem dele por quadro; Cut = no pulo.
--   In e Out = quanto demora para acender e para apagar (s), em Steps passos; Room e OutRoom = quantas peças fazem isso ao mesmo tempo (o resto espera a vez).
--   Near = mais perto que isto (studs) não acende aos poucos: já entra inteiro. Só o que está na vista se apaga aos poucos; atrás da câmera sai na hora.
--   Lead = no computador, quem corre vê o que estaria à vista daqui a Lead segundos (no máximo LeadMax studs a mais): quando chega na distância de sempre, o
--   modelo já está inteiro. O celular não adianta nada: acende a partir da distância de sempre e não desenha nem uma peça a mais que antes.
Config.CullSmooth = {
	Round = 0.5, Jump = 60, Show = 60, Cut = 600,
	In = 0.5, Out = 0.35, Steps = 10, Room = 300, OutRoom = 500, Near = 60,
	Lead = 1, LeadMax = 60,
}

-- Eventos de analytics (GDD 14)
Config.Analytics = {
	FirstHeist = "primeiro_assalto",
	FirstInvasion = "primeira_invasao",
	InvasionEnd = "invasao_fim",
	Heist = "assalto",
	Loot = "roubo_item", -- item de vitrine entregue (campos: shop, rarity, item)
	PoliceRecovered = "policia_recuperou", -- a polícia recuperou o que o nocauteado levava (valor: dinheiro; campos: kind, shop)
	Level = "base_nivel", -- subiu a base (valor: o nível)
	EscapeBuy = "fuga_compra", EscapeUse = "fuga_uso", Hide = "esconderijo", Escaped = "fugiu", -- a fuga (campos: item)
	SessionEnd = "sessao_fim",
	LogInStudio = false, -- true: envia de verdade também no Studio (senão só imprime uma vez por evento)
	MaxFields = 3, -- o Roblox aceita até 3 campos extras por evento
	SecondsStep = 1, -- arredondamento dos segundos (primeiro assalto)
	MinutesStep = 0.1, -- arredondamento dos minutos (sessão, primeira invasão)
	TopNow = "top10_geral", -- ranking: entrou no Top 10 dos mais ricos
	TopWeek = "top10_semana", -- ranking: entrou no Top 10 de quem mais ganhou na semana
	NatalGift = "natal_presente", -- Natal: abriu o presente do dia (valor: o número do presente)
	PlazaGift = "praca_presente", -- Praça do mês: pegou o presente do dia (valor: quantos dias diferentes neste tema; campo: theme)
	MissionDone = "missao_cumprida", MissionKit = "missao_kit", -- missões do dia (campos: kind, zone) e o prêmio de quem faz as três
	DayCard = "cartao_dia", -- pegou o prêmio por voltar (valor: o número do carimbo)
	Toy = "minijogo", -- jogou um mini-jogo da esteira até o fim (valor: os acertos; campos: jogo, medalha e veio = do quadro ou sozinho)
	-- o funil do começo (Shared/FunnelRules, Game/Analytics): os passos de quem nunca jogou, na ordem, um por vez, para o painel Funil do Roblox. A ORDEM não muda depois de
	-- publicada (o save guarda o número do último). Stay = segundos jogados do último passo; Fresh = com menos tempo de jogo que isto, e sem nada feito, é gente nova (s)
	Funnel = {
		Check = 2, Stay = 600, Fresh = 90,
		Steps = {
			{ Id = "Entrou", Name = "1 Entrou no jogo" }, { Id = "Jogou", Name = "2 Saiu da abertura" }, { Id = "Chegou", Name = "3 Chegou na Pastelaria" },
			{ Id = "Roubou", Name = "4 Roubou o caixa" }, { Id = "Entregou", Name = "5 Levou para casa" }, { Id = "Melhorou", Name = "6 Melhorou a maquina" },
			{ Id = "Aprendeu", Name = "7 Terminou a licao" }, { Id = "Outra", Name = "8 Roubou outra loja" }, { Id = "Ficou", Name = "9 Jogou 10 minutos" },
		},
	},
}

-- Ranking dos mais ricos (Game/Ranking, as contas no Shared/RankingRules, os painéis em StarterPlayerScripts/RankingBoards).
-- Dinheiro de agora = carteira + cofre. Ganho da semana = só dinheiro ganho (entrega, parte da invasão, renda da base).
Config.Ranking = {
	NowStore = "RicosAgora_v1", -- OrderedDataStore do dinheiro de agora: nunca mude o nome depois de publicar
	WeekPrefix = "RicosSemana_v1_", -- mais a chave da semana (ex.: "2026-52"): um OrderedDataStore por semana
	WriteEvery = 120, -- de quanto em quanto tempo cada servidor grava quem mudou (s)
	ReadEvery = 180, -- de quanto em quanto tempo cada servidor lê os dois Top 10 (s)
	Top = 10,
	UtcOffset = -3, -- a semana vira na segunda 00:00 de Brasília
	Exclude = {} :: { number }, -- UserIds das contas de teste do dono: nunca aparecem nos painéis nem nos avisos
	Statue = { Height = 5.2, Timeout = 12, CrownScale = 1.15 }, -- o boneco do primeiro lugar: a altura (studs), o prazo para o Roblox mandar a roupa (s; passou, boneco dourado simples) e a coroa um pouco maior que a cabeça (o cabelo)
	StatName = "$", -- o nome da coluna na lista de jogadores do Roblox (leaderstats): é um só para todos, então um sinal que se lê em todo idioma
}

---------------------------------------------------------------------
-- NATAL (docs/superpowers/plans/2026-12-23-avenida-natal.md): o evento liga e desliga pela data, no servidor que LIGA dentro do
-- período (Game/Natal; as contas no Shared/NatalRules). Fora dele o jogo é o de sempre: nada daqui roda.
---------------------------------------------------------------------
Config.Natal = {
	From = 1797994800, -- 23/12/2026 00:00 de Brasília
	Until = 1799290800, -- 07/01/2027 00:00 de Brasília (o último dia é 6 de janeiro)
	Test = nil :: boolean?, -- true liga fora do período (só testes e fotos); nunca publicar com true
	UtcOffset = -3, -- o dia do presente vira à meia-noite de Brasília
	Tick = 5, -- de quanto em quanto tempo o servidor confere se o dia virou (s)
	FarmSeconds = 180, -- o dinheiro do presente: tantos segundos da renda da farm do jogador
	Gifts = { -- o presente número n (na roda, de 5 em 5); Money = vezes o dinheiro acima
		{ Money = 1, Smoke = 1, Banana = 1 },
		{ Money = 1, Decoder = "Comum" },
		{ Money = 1, Parts = 10 },
		{ Money = 1, Smoke = 2 },
		{ Money = 3, Decoder = "Raro" },
	} :: { { Money: number, Smoke: number?, Banana: number?, Parts: number?, Decoder: string? } },
	Hold = 0.5, PromptDistance = 12, Rate = 2, -- segurar E (s), alcance do prompt (studs) e pedidos por segundo por jogador
	GiverAt = { 0, 1.3, 9.1 }, -- o pé do Ladrão Noel: na beira da base da árvore (em 8,2 uma lâmpada dela entrava no gorro), de frente para o disco de nascer
	GiverTurn = 180, -- graus: a frente dos modelos é o -Z, o disco está no +Z
	GiverHit = { 2.4, 5 }, -- a colisão dele, a única do Natal: um cilindro invisível em pé (diâmetro, altura)
	PromptUp = 2.6, -- o prompt fica no peito dele (studs acima do pé)
	-- os enfeites da praça: modelo, x, y, z, giro em graus, escala. Ângulo na praça: x = r cos(a), z = r sin(a); a avenida está em 0
	-- (+X), o disco de nascer em 90 (+Z) e os caminhos das bases de 90 a 270. Só os bonecos de neve, no gramado (raio 52): um a 62
	-- graus, ao lado do painel TOP DA SEMANA, e o outro a 255, entre os dois últimos caminhos (em 298 agora é o Ferro-Velho), de frente
	-- para a árvore. O pé fica em -0,15, como as árvores e os postes do gerador. Dono, 27/12: "tirar essas bengalas na base" e "tirar
	-- aquelas luz que estao nos postes que estao feias": as bengalas na boca dos caminhos e os varais da árvore aos postes saíram
	Scene = {
		{ "BonecoNeve", 24.41, -0.15, 45.91, 28, 1 }, { "BonecoNeve", -13.46, -0.15, -50.23, 195, 1 },
	} :: { { any } },
	-- a árvore de noite: luzes quentes em volta dela (as lâmpadas de Neon brilham, mas não iluminam). Acendem e apagam com os postes
	-- (o atributo NightLight; StarterPlayerScripts/NightLights), e com gráficos baixos ficam apagadas. Cada uma: x, y, z
	TreeLights = {
		Color = { 255, 226, 170 }, Range = 30, Brightness = 1.4,
		At = { { 10, 9, 10 }, { -10, 9, 10 }, { -10, 9, -10 }, { 10, 9, -10 }, { 0, 24, 11 }, { 0, 24, -11 } },
	},
	PlazaSound = "som_bairro", -- o som de fundo da praça no evento: a árvore está no lugar do chafariz (a caixinha de música toca por cima)
	NeedsTree = {} :: { [string]: boolean }, -- modelo = true: sem a árvore (o modelo não chegou), ele não entra (ficaria pendurado no nada)
	-- a neve do chão: as regiões do xadrez (Workspace.Map.Checker, builder/ground.py) que passam a usar a imagem e o tom claro da
	-- montanha; a areia da Praia e do Deserto, o Vulcão e a Cidade Neon ficam (a neve das folhas e dos telhados: NatalRules.SnowColor)
	Snow = {
		Ground = { "bairro", "nobre", "financeiro" }, Image = "xadrez_montanha",
		-- Tint = o tom por cima da imagem do chão, e Color = a do telhado em bloco: mais escuro que a neve de verdade, porque o sol do meio-dia clareia
		-- muito (sem isso metade da tela saía em branco puro e o xadrez sumia; a conta está no test_natal.py)
		Tint = { 216, 224, 240 }, Color = { 214, 222, 238 },
		Roofs = { "Pastelaria", "Joalheria", "Padaria", "Relojoaria", "PetShop", "Antiquario" }, -- as lojas dos bairros nevados: o telhado em bloco (Roof) fica na Color
		Terrain = { Grass = { 226, 234, 246 }, LeafyGrass = { 206, 220, 232 } }, -- o capim do terreno: os morros e o que aparece atrás dos muros
	},
	-- a neve que cai (na tela, StarterPlayerScripts/Weather): em todas as zonas e na praça, menos no Vulcão; os campos são os do
	-- Config.Weather (a da Montanha Nevada, mais leve)
	Weather = { Kind = "Neve", Rate = 45, Color = { 245, 250, 255 }, Size = { 0.25, 0.5 }, Life = { 6, 9 }, Speed = { 3, 5 }, Wind = 0.8, Drop = 30, Spin = 40 },
}

---------------------------------------------------------------------
-- PRAÇA DO MÊS: depois do Natal, o lugar da árvore ganha um tema por mês e um presentinho por dia (Game/PlazaMonth; as contas no
-- Shared/PlazaMonthRules; na tela, StarterPlayerScripts/PlazaMonth). Sem tema valendo, a praça é a de sempre, com o chafariz. O cenário é
-- o do tema que vale quando o servidor LIGA e fica até ele fechar; o presente segue a data certa.
---------------------------------------------------------------------
Config.PlazaMonth = {
	Test = nil :: string?, -- o Id de um tema: vale fora da data (só testes e fotos; no Natal, nem assim). Nunca publicar ligado
	UtcOffset = -3, -- o tema e o dia do presente viram à meia-noite de Brasília
	Tick = 5, -- de quanto em quanto tempo o servidor confere se o dia (ou o tema) virou (s)
	FarmSeconds = 180, -- o dinheiro do presente, pela regra do Natal: tantos segundos da renda da máquina do jogador
	Days = 3, -- no 3º dia diferente do mesmo tema, o prêmio dele (Prize) fica para sempre
	Hold = 0.5, PromptDistance = 12, Rate = 2, -- segurar E (s), alcance do prompt (studs) e pedidos por segundo por jogador
	GiverAt = { 0, 1.3, 8.2 }, -- o ponto do presente, um passo atrás do lugar do Ladrão Noel: quem dá está ali no modelo do palco, de frente para o disco de nascer
	PromptUp = 2.6, -- o prompt fica no peito dele (studs acima do pé)
	-- os temas, na ordem do calendário. From e To: { ano, mês, dia } de Brasília, os dois dias valem inteiros. O Id leva o ano: ano que vem é
	-- outro Id, e a conta dos 3 dias recomeça (o prêmio já ganho fica). Um tema nunca encosta em outro nem no Natal: o praca_mes_spec confere.
	--   Stage  o modelo que entra no lugar do chafariz, com o bicho que dá o presente em GiverAt (as Hitboxes do chafariz ficam embaixo dele)
	--   Hits   a colisão do palco: { x, y, z, sx, sy, sz } no frame do modelo (y = 0 no pé do chafariz); com um 7º número = 1, cilindro em pé
	--   Beat   as batidas por minuto; Movers: as peças que se mexem no ritmo, rótulo = { Pivot, Axis (iguais ao models.json), Turn (graus) ou
	--          Slide (studs), Move (o jeito: PlazaMonthRules.Motion), Beats (batidas de cada vaivém), Phase (0 a 1) }
	--   Lights as luzes de noite, como as da árvore; Scene: os enfeites em volta, no máximo 8: { modelo, x, y, z, giro em graus, escala[,
	--          largura e altura da colisão, um cilindro em pé] }
	--   Gifts  o presente do dia n (na roda): Money = vezes o dinheiro acima, e uma ferramenta da fuga; Prize: o enfeite do 3º dia (Config.Store)
	--   PlazaSound  o som de fundo da praça (sem a água do chafariz); Music: a música no palco, a chave no AssetIds ("" = nenhuma ainda)
	Themes = {
		{
			Id = "Carnaval2027", From = { 2027, 2, 9 }, To = { 2027, 2, 28 },
			Name = "PLAZA_CARNAVAL", Giver = "PLAZA_CARNAVAL_GIVER",
			Stage = "TrioEletrico",
			-- a carroceria (dá para subir no palco e dançar com a banda), a frente, a cabine, a caixa em cima dela e a torre; de pé: a capivara,
			-- o surdo dela, o pombo, o gato e o mastro
			Hits = {
				{ -2.75, 3.4, 0, 13.4, 4.8, 7.7 }, { 7.05, 3.3, 0, 6.4, 4.6, 7 }, { 6.5, 7.3, 0, 5.4, 3.4, 6.5 }, { 6.5, 10.25, 0, 3.8, 2.6, 5 }, { -7.35, 9.75, 0, 3.5, 7.8, 5.9 },
				{ 0, 3.2, 7.3, 3, 4.4, 3, 1 }, { 0, 2.35, 9.35, 2.5, 2.7, 2.5, 1 }, { -3.45, 8, 1.5, 2.5, 4.4, 2.5, 1 }, { 2.5, 7.9, 1.75, 2.4, 4.2, 2.4, 1 }, { 0, 7.8, 0, 0.9, 4, 0.9, 1 },
			} :: { { number } },
			Beat = 104,
			Movers = {
				Globo = { Pivot = { 0, 6.15, 0 }, Axis = { 0, 0, 1 }, Turn = 2.5, Move = "Sway", Beats = 8 },
				CaixaF = { Pivot = { 0, 5.75, 0 }, Axis = { 0, 0, 1 }, Slide = 0.16, Move = "Kick", Beats = 1 },
				CaixaT = { Pivot = { 0, 5.75, 0 }, Axis = { 0, 0, 1 }, Slide = -0.16, Move = "Kick", Beats = 1 },
				Pombo = { Pivot = { -3.45, 5.75, 1.5 }, Axis = { 0, 0, 1 }, Turn = 6, Move = "Sway", Beats = 4 },
				GatoBraco = { Pivot = { 3.2004, 7.92, 1.9243 }, Axis = { 0, 1, 0 }, Turn = 18, Move = "Up", Beats = 1 },
				CapivaraBraco = { Pivot = { 1.1, 3.75, 7.55 }, Axis = { 0.528, -0.737, 0.423 }, Turn = 58, Move = "Down", Beats = 2 },
				CapivaraCabeca = { Pivot = { 0, 4.3, 7.45 }, Axis = { 1, 0, 0 }, Turn = 5, Move = "Sway", Beats = 4, Phase = 0.25 },
			} :: { [string]: any },
			Lights = { Color = { 255, 214, 150 }, Range = 26, Brightness = 1.3, At = { { 0, 8, 15 }, { 15, 7, 2 }, { -14, 9, 0 }, { 0, 8, -14 } } :: { { number } } },
			-- seis postes de jardim com serpentina (os da borda da praça, world.py: raio 41,6, pé em 0,2 e 7,5 de altura) e os dois bonecos
			-- gigantes de Olinda embaixo do arco, um de cada lado, de frente para quem vem da avenida e com os painéis do ranking nas costas
			Scene = {
				{ "Serpentina", 36.027, 0.2, 20.8, 0, 1.071 }, { "Serpentina", 10.767, 0.2, 40.183, 95, 1.071 }, { "Serpentina", -10.767, 0.2, 40.183, 200, 1.071 },
				{ "Serpentina", -29.416, 0.2, 29.416, 320, 1.071 }, { "Serpentina", 10.767, 0.2, -40.183, 60, 1.071 }, { "Serpentina", -29.416, 0.2, -29.416, 160, 1.071 },
				{ "GiganteLadrao", 41.5, 0, 30.5, -90, 1, 4, 9 }, { "GigantePolicial", 41.5, 0, -30.5, -90, 1, 4, 9 },
			} :: { { any } },
			Gifts = { { Money = 1, Banana = 1 }, { Money = 1, Smoke = 1 } },
			Prize = "Penas",
			PlazaSound = "som_bairro", Music = "",
		},
		-- RASCUNHO dos próximos (só a ideia: sem modelo, nada disto existe no jogo). Cada um entra aqui em cima, na ordem, quando a arte ficar pronta:
		-- PÁSCOA, 8 de março a 4 de abril (a Páscoa é dia 28): um ovo gigante com porta de cofre, e o tatu de orelhas de pano escondendo os ovos
		-- FESTA JUNINA, 1 a 30 de junho: a fogueira com o caldeirão de quentão de mentira, bandeirinhas de nota e o gato na sanfona
		-- FÉRIAS, 1 a 31 de julho: a piscina de plástico roubada, a capivara na boia e o pombo de salva-vidas
		-- FOLCLORE, 1 a 31 de agosto: o redemoinho do Saci levando os malotes, com o Boitatá de lanterna
		-- DIA DAS BRUXAS com cara de Brasil, 10 a 31 de outubro (31 é também o Dia do Saci): a moranga gigante mascarada e o morcego que vende pipoca
		-- NATAL, de 1º de dezembro a 6 de janeiro: não é um tema daqui; é só pôr as datas novas no Config.Natal
	} :: { any },
}

---------------------------------------------------------------------
-- A CASA POR DENTRO (Shared/HomeLayout tem as medidas; Game/Home é o servidor; HomeInside e HomeScene, a tela). On = false: tudo como era,
-- com o cofre na casinha de fora e a porta aberta para o dono.
---------------------------------------------------------------------
Config.Home = {
	On = true, -- false = a casa de antes: a porta abre girando e o cofre fica na casinha da rua
	EnterEvery = 1, -- (s) entre uma entrada ou saída e outra da mesma pessoa
	Prompt = 9, -- de quantos studs a porta da rua oferece ENTRAR
	Slack = 4, -- folga de lag ao conferir a distância no servidor (studs)
	Rate = 4, -- pedidos de entrar ou sair por segundo, por jogador
	-- entre o servidor aceitar e levar a pessoa (s): a tela mostra a porta abrindo. Na primeira entrada de cada um na partida, mais devagar
	WalkTime = 0.55, WalkFirst = 1.1,
	LeavePrompt = 6, -- de quantos studs a porta de dentro oferece SAIR (andar para dentro do vão também sai)
	Tick = 0.1, -- de quanto em quanto tempo o servidor confere quem está dentro (s)
	Settle = 1, -- acabou de levar alguém: por este tempo a posição antiga que ainda chega da tela dele não conta (s)
	Margin = { 3, 4 }, -- quem passou disto das paredes, ou do piso e do teto, já não está no salão (studs)
	Side = 2.4, -- quem chega junto não nasce um em cima do outro: um no meio, um de cada lado (studs)
	Body = { 1, 2.5 }, -- meio corpo: para o lado e para cima (studs)
	Hero = { 2.6, 6.4 }, -- o corpo invisível de cada pedestal: o lado e a altura (com a redoma)
	Shelf = { 9.7, 11.9, 3.1 }, -- o da estante: a largura, a altura e a fundura a partir da parede
	Ramp = 1.6, -- a rampinha que sobe para o palco do cofre (studs)
}
-- A CENA DE ENTRAR E SAIR (StarterPlayerScripts/HomeScene; as contas no Shared/HomeSceneRules, que explica os quadros da porta e do salão).
-- Os pares { começa, acaba } são partes do tempo de andar que o servidor manda (1 = o teleporte).
Config.Home.Scene = {
	Order = 27, -- a camada da passagem: acima das faixas de cinema e dos avisos
	Far = 130, LowFar = 60, -- de até quantos studs a porta dos outros abre na tela
	Wait = 1.6, -- o teleporte não veio até tanto depois da hora: a passagem abre onde a pessoa está (s)
	Shut = 0.22, -- depois que a pessoa passou, a porta bate (s)
	Open = { First = 0.42, Short = 0.28, Raid = 0.62, Leave = 0.28, Still = 0.3 }, -- quanto a passagem leva para abrir do outro lado (s)
	Own = { -- o dono: a chave, os pistões, a porta e a luz
		Key = { 0, 0.24 }, Locks = { 0.1, 0.52 }, LockFor = 0.6, Door = { 0.36, 0.88 }, Glow = { 0.36, 0.74 }, Walk = { 0.42, 1 }, Plate = { 0.8, 1 },
		Open = 1, Step = { -0.6, 3 }, Past = { 0, -2.6 }, Lead = 0.32, -- Lead: a câmera do jogador vira a da cena nesta parte do tempo
		-- de lado e baixa, para ver a chave, as travas e a luz saindo; depois vai atrás dele e atravessa a porta
		Eye = {
			{ 0, { 4.6, 5, 12.4 }, { 0.3, 3.4, 1.4 }, 62 }, { 0.42, { 3.5, 2.7, 8.4 }, { 0, 3.4, 0 }, 56 },
			{ 0.76, { 1.7, 2.9, 6 }, { 0, 3.5, -1.5 }, 54 }, { 1, { 0.1, 3.5, 1.6 }, { 0, 3.6, -6 }, 62 },
		},
		Color = { 255, 196, 96 }, Core = { 255, 250, 230 }, Rim = { 255, 244, 206 }, Dust = { 255, 252, 232 },
	},
	Raid = { -- quem invade: a porta range até a metade, ele passa agachado, com a lanterna, e o alarme pisca
		Glow = { 0.1, 0.5 }, Door = { 0.06, 0.92 }, Creak = 3, Walk = { 0.3, 1 }, Plate = { 0.78, 1 },
		Open = 0.6, Step = { -0.3, 2.8 }, Past = { 0.5, -2.4 }, Lead = 0.3,
		Eye = {
			{ 0, { 5.2, 4.2, 12 }, { 0.4, 3, 1.4 }, 62, 0 }, { 0.4, { 3.9, 1.3, 8 }, { 0.1, 2.9, 0 }, 56, -5 },
			{ 0.76, { 2, 1.8, 5.6 }, { 0.3, 2.8, -2 }, 52, -7 }, { 1, { 0.6, 2.9, 1.8 }, { 0.4, 2.9, -6 }, 58, -3 },
		},
		Color = { 9, 11, 24 }, Core = { 128, 20, 34 }, Rim = { 255, 52, 48 }, -- (sem poeirinha: no escuro ela parece estrela)
	},
	Leave = { -- a volta para a rua, no quadro da porta do salão (o do HomeLayout virado: +Z para dentro dele)
		Locks = { 0, 0.5 }, LockFor = 0.7, Door = { 0.4, 1 }, Open = 1, -- a porta da rua, por dentro
		Walk = { 0.3, 1 }, Plate = { 0.45, 1 }, Step = { 0, 2.4 }, Past = { 0, 0.9 }, Lead = 0.5,
		Eye = { { 0, { 1.4, 6, 11.5 }, { 0, 3.8, 0 }, 66 }, { 1, { 0.2, 4, 4 }, { 0, 3.8, -5 }, 60 } },
		Day = { 150, 206, 255 }, Night = { 34, 40, 92 }, Core = { 240, 250, 255 }, NightCore = { 132, 146, 226 }, Rim = { 255, 255, 255 }, Dust = { 255, 255, 255 },
	},
	Flash = { 255, 238, 204 }, -- "menos movimento": um clarão só
	Dust = 14, LowDust = 5, -- as poeirinhas da passagem
	-- o corredor de portas dentro da passagem: quantas, de que tamanho saem do fundo e quantas voltas por segundo; Steps = as três portas em volta da
	-- que se abre (tamanho e a mistura do miolo para a cor cheia)
	Ring = { Count = 5, From = 0.07, Speed = 0.9 }, Steps = { { 1, 0.22 }, { 1.34, 0.6 }, { 1.8, 1 } },
	-- a luz que sai pela porta e a poeira dela, no lugar de verdade
	Light = { Color = { 255, 196, 112 }, Range = 26, Brightness = 5, Alpha = 0.05, At = { 0, 4.2, -3.4 }, Glow = { 255, 206, 122 }, Plane = { -1, 4, -4.8, 15, 8.2 } },
	Motes = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 20, Life = 1.1, Speed = 5, Spread = 40, Size = { 0.3, 0 }, Alpha = 0, Color = { 255, 236, 176 }, Glow = 1, Rise = 1.5, Drag = 1.5 },
	-- os sons: { quando (parte do tempo de andar), o som, volume, velocidade }. As travas e a porta pesada tocam pelo DoorFX; o rangido é daqui
	Beats = {
		Own = { { 0.06, "Hit_PeDeCabra", 0.22, 1.8 }, { 0.8, "Throw", 0.35, 0.75 } },
		Raid = { { 0.05, "Hit_PeDeCabra", 0.35, 0.45 }, { 0.36, "Hit_PeDeCabra", 0.3, 0.55 }, { 0.66, "Hit_TacoMadeira", 0.3, 0.5 }, { 0.8, "Throw", 0.3, 0.6 } },
		Leave = { { 0.45, "Throw", 0.35, 0.85 } },
	},
	Red = { Color = { 255, 44, 40 }, Range = 30, Brightness = 5, Every = 0.42 }, -- o alarme: aceso, apagado, a cada tanto (s)
	-- a lanterna: a luz sai de At (no quadro do corpo em pé: agachado ele olha para o chão, e a luz não), Tilt graus para baixo; Body e Glass são
	-- a peça na mão direita (largura e comprimento) e Beam o facho que se vê: { começa, acaba, comprimento, transparência }
	Torch = { Color = { 255, 244, 214 }, Range = 60, Brightness = 4, Angle = 42, At = { 0.9, 0.2, -1 }, Tilt = 5, Body = { 0.36, 1.1 }, Glass = { 0.46, 0.22 }, Beam = { 0.4, 9, 22, 0.86 } },
	-- a primeira visita da sessão, no quadro do salão: sai do cofre no palco, passa pelos troféus e pela máquina de dinheiro e para atrás da
	-- pessoa. A última chave é a câmera de sempre
	Fly = {
		{ 0, { 5.6, 4.6, -27.6 }, { -0.8, 4.2, -39.5 }, 52 },
		{ 0.75, { 2.6, 5.6, -23.8 }, { -4.4, 3.9, -36 }, 57 },
		{ 1.45, { 0.8, 5.8, -14.5 }, { -13, 4.7, -21.5 }, 56 }, -- os troféus, à esquerda
		{ 2.35, { 2.6, 8.8, -5.2 }, { 5.2, 4, -26 }, 62 }, -- a máquina de dinheiro, à direita (HomeLayout.Machine), por cima do ombro da pessoa
		{ 2.95 },
	},
	Behind = { Min = 9, Max = 15, Tilt = 13, Lens = 70 }, -- a câmera de sempre, na distância que a pessoa já usava
	-- na rua, a câmera não entra na casa (as paredes que seguram gente são quase invisíveis, e dessas a do Roblox passa): Gap = a folga até a parede;
	-- Least = o mais perto da cabeça que ela chega; Reach = só com a pessoa a menos disto da porta (studs);
	-- Speed = a que velocidade ela volta para trás quando a casa sai do caminho (studs/s)
	Eye = { Gap = 0.6, Least = 2, Reach = 60, Speed = 28 },
	-- o nome do lugar, na primeira vez da sessão: dois segundos ao todo. Fica no alto (Y), acima do cofre; no voo, embaixo,
	-- logo acima da faixa preta (FlyY), para não tapar o cofre nem os troféus
	Name = { Y = 0.2, FlyY = 0.76, W = 780, Size = 88, Joke = 30, Tilt = -2, In = 0.25, Hold = 1.5, Out = 0.25 },
	NameColors = { { 255, 176, 70 }, { 150, 224, 120 }, { 238, 104, 222 }, { 255, 214, 84 } }, RaidColor = { 255, 92, 78 },
}
-- O SALÃO NA TELA (StarterPlayerScripts/HomeInside): o que se mexe lá dentro, o cofre e as pilhas, os troféus, a luz da invasão
Config.Home.Inside = {
	Tick = 0.1, -- de quanto em quanto tempo confere o cofre, a câmera atrás da parede e as pilhas (s)
	Turn = 40, -- graus por segundo do que gira (Gira_)
	Swing = { 6, 0.35 }, -- o que balança (Balanca_): graus e voltas por segundo
	Blink = { 0.9, 0.28 }, -- o que pisca (Pisca_): de quanto em quanto tempo e quanto fica apagado (s)
	Lamps = 10, LowLamps = 3, -- no máximo tantas luzes do cenário acesas ao mesmo tempo (a entrada, a máquina e as oito do HomeLayout.Lights)
	Door = { At = { 0, 9.5, 2.5 }, Range = 26, Brightness = 0.75 }, -- a luz da entrada: quem chega não fica só uma sombra de costas
	Machine = { Out = 6, Up = 9, Range = 22, Brightness = 0.95, Color = { 255, 240, 214 } }, -- a do canto da máquina de dinheiro (HomeLayout.Machine), na frente dela
	Borrow = 15, -- o salão que outra cena pediu (HomeInside.Show) e ninguém devolveu sai sozinho depois de tanto (s)
	Piles = { Steps = { 0.0001, 0.25, 0.55, 0.85 }, Sets = { { 1, 1, 0, 0 }, { 2, 2, 1, 1 }, { 3, 3, 2, 2 }, { 3, 3, 3, 3 } }, Hop = { Time = 0.42, High = 0.7, Squash = 0.22 } },
	Hero = {
		Turn = 24, Fit = { 2.5, 2.7, 2.5 }, Middle = 1.18, Lift = 0.35, Bob = 0.12, Plate = 30, Far = 34, Glass = 0.82,
		Light = { Out = 1.5, Up = 5, Range = 11, Brightness = 0.65, Color = { 255, 226, 168 } },
	}, -- o troféu na redoma: graus por segundo, a caixa em que cabe, e a luzinha de cada um
	Shade = { 38, 44, 74 }, -- a sombra do pedestal vazio
	-- invadindo é sempre de madrugada, em qualquer casa: as luzes caem para tanto (Dim) e sobram a lanterna, a lua e o vermelho do alarme
	-- Night: o céu pintado do cenário vai para entre Low e High (Keep = o que sobra da cor dele), e o neon da casa cai para Glow
	Raid = { Night = { Low = { 10, 12, 34 }, High = { 150, 164, 214 }, Curve = 1.5, Keep = 0.15, Glow = 0.55 }, Clock = 1.2, Dim = 0.3, Brightness = 0.9, Ambient = { 66, 70, 116 }, Outdoor = { 80, 86, 144 }, Shift = { 96, 112, 210 }, Tint = { 220, 226, 255 },
		Air = { Density = 0.3, Haze = 1, Glare = 0, Offset = 0, Color = { 60, 68, 128 }, Decay = { 24, 26, 60 } } },
	Zoom = 26, -- lá dentro a câmera não passa de tantos studs
	Near = 26, -- a até tantos studs da porta de casa o salão já vai sendo montado
	Roof = 6, -- a laje que faz sombra, tantos studs acima do teto (a cúpula da mansão sobe 5)
	Hop = 1.2, Chime = 0.25, -- entrou dinheiro: as pilhas pulam no máximo a cada tantos segundos, e o volume das notas
	Wall = 1.2, -- a peça a até tanto da parede some quando a câmera passa para trás dela
	Edge = { 46, 38, 58 }, -- a moldura do corte: com a câmera atrás da porta, o que cerca o salão (senão aparecia a rua lá embaixo)
}
-- O MUNDO DE CADA CASA: a hora parada, a luz, o ar, a cor e o som só de quem está dentro (na saída volta tudo). Um por nível da casa.
-- A luz é baixa de propósito, em todas (o dono: "tem que diminuir o brilho dentro das casas"; tests/homescene_spec mede o que chega no chão): Bloom = o clarão em
-- volta do que brilha, Glow = quanto sobra da cor do neon do cenário. Air = Atmosphere; Grade = ColorCorrection; Sound = o nome no AssetIds, Muffle = os agudos e os médios que a parede come (dB)
Config.Home.Worlds = {
	{ -- BARRACO MALANDRO: fim de tarde laranja no alto do morro
		Clock = 17.6, Brightness = 1.4, Ambient = { 104, 77, 72 }, Outdoor = { 140, 100, 84 }, Shift = { 255, 158, 84 },
		Air = { Density = 0.3, Haze = 1.2, Glare = 0.1, Offset = 0.1, Color = { 255, 190, 138 }, Decay = { 206, 110, 88 } },
		Grade = { Tint = { 255, 238, 218 }, Saturation = 0.26, Contrast = 0.16, Brightness = 0 }, Bloom = 0.3, Glow = 0.7,
		Lamp = { 255, 196, 118 }, Sound = "som_bairro", Volume = 0.55, Speed = 0.92, Muffle = { -16, -5 },
	},
	{ -- CASINHA DA VÓ: manhã clara de quintal
		Clock = 8.7, Brightness = 1.6, Ambient = { 112, 117, 108 }, Outdoor = { 138, 149, 138 }, Shift = { 255, 242, 208 },
		Air = { Density = 0.24, Haze = 0.6, Glare = 0.05, Offset = 0, Color = { 210, 234, 255 }, Decay = { 154, 200, 232 } },
		Grade = { Tint = { 254, 255, 244 }, Saturation = 0.24, Contrast = 0.12, Brightness = 0 }, Bloom = 0.25, Glow = 0.75,
		Lamp = { 255, 226, 170 }, Sound = "som_nobre", Volume = 0.8, Speed = 1, Muffle = { -6, -2 },
	},
	{ -- SOBRADO DO CHEFE: noite azul e rosa de neon
		Clock = 21.6, Brightness = 0.9, Ambient = { 74, 63, 118 }, Outdoor = { 58, 51, 104 }, Shift = { 170, 104, 255 },
		Air = { Density = 0.34, Haze = 1.5, Glare = 0, Offset = 0, Color = { 122, 92, 208 }, Decay = { 62, 32, 118 } },
		Grade = { Tint = { 240, 230, 255 }, Saturation = 0.28, Contrast = 0.18, Brightness = 0 }, Bloom = 0.28, Glow = 0.6,
		Lamp = { 255, 116, 220 }, Sound = "som_neon", Volume = 0.6, Speed = 1, Muffle = { -14, -4 },
	},
	{ -- MANSÃO DO PATRÃO: noite dourada, com a avenida acesa lá embaixo
		Clock = 22.8, Brightness = 0.85, Ambient = { 70, 61, 72 }, Outdoor = { 60, 55, 72 }, Shift = { 255, 204, 124 },
		Air = { Density = 0.26, Haze = 1, Glare = 0, Offset = 0.05, Color = { 78, 80, 132 }, Decay = { 38, 34, 72 } },
		Grade = { Tint = { 255, 247, 228 }, Saturation = 0.24, Contrast = 0.16, Brightness = 0 }, Bloom = 0.28, Glow = 0.7,
		Lamp = { 255, 214, 140 }, Sound = "som_praca", Volume = 0.55, Speed = 0.95, Muffle = { -10, -3 },
	},
}

---------------------------------------------------------------------
-- MISSÕES DO DIA e cartão de 7 carimbos (as contas no Shared/MissionRules, o servidor em Game/Missions, as telas em MissionBoard). O dinheiro é
-- sempre em segundos da renda da máquina de quem recebe, como o presente do Natal: cresce com a pessoa e nunca passa na frente do jogo.
---------------------------------------------------------------------
Config.Missions = {
	UtcOffset = -3, -- o dia vira à meia-noite de Brasília
	PerDay = 3,
	MaxHeists = 2, -- das três, no máximo duas são de roubar
	PaySeconds = 120, -- cada missão: 2 minutos da renda
	Kit = { Smoke = 1, Banana = 1 }, -- quem faz as três
	FullSeconds = 30, -- a ferramenta que não cabe na mochila vira isto da renda (não o preço da loja: ninguém junta para vender)
	UpgradeSeconds = 600, -- "melhore algo na base" só sai se a melhoria mais barata cabe no que a pessoa tem mais isto de renda
	Escape = { Chase = 3, Clear = 2 }, -- despistou a polícia: perseguido por este tempo (s) e livre dela por este outro, sem cair
	Tick = 5, -- de quanto em quanto tempo o servidor olha se o dia virou (s)
	Rate = 4, -- pedidos de prêmio por segundo
	Order = { "Caixas", "Vitrine", "Dinheiro", "Fuga", "Esteira", "Melhorar" },
	Kinds = { -- Heist: é de roubar; Zone: a partir de que zona sai; Shops: a meta é tantas vezes o caixa da loja da pessoa; Art: o desenho dela
		-- (art/icones_base.py); enquanto ele não tem ID, aparece o Icon
		Caixas = { Goal = 3, Heist = true, Icon = "pastelaria", Color = "#FF5A4E" },
		Vitrine = { Goal = 2, Heist = true, Icon = "joalheria", Art = "vitrine", Color = "#B05CFF" },
		Dinheiro = { Shops = 4, Heist = true, Icon = "malote", Art = "colchao", Color = "#2FC46B" },
		Fuga = { Goal = 1, Zone = 2, Icon = "sirene", Art = "caramelo", Color = "#2F8DF0" },
		Esteira = { Goal = 60, Icon = "esteira", Art = "coxinha", Color = "#19C7B0" }, -- segundos correndo
		Melhorar = { Goal = 1, Icon = "casa", Color = "#FF9A2E" },
	} :: { [string]: any },
	-- o prêmio por voltar: um carimbo por dia em que a pessoa entra; começa quando o Natal acaba (Config.Natal.Until). Seconds = da renda
	Card = {
		{ Seconds = 120 },
		{ Banana = 2 },
		{ Seconds = 180 },
		{ Smoke = 2 },
		{ Seconds = 300 },
		{ Parts = 10 },
		{ Seconds = 600, Decoder = "Raro" },
	} :: { { Seconds: number?, Banana: number?, Smoke: number?, Parts: number?, Decoder: string? } },
}
-- as medidas das telas delas (MissionBoard), em pixels de referência
Config.UI.Missions = {
	-- as abas na faixa do cabeçalho: a altura (a da faixa), onde começam (depois do desenho da janela), a folga do lado do X, a largura máxima e a de
	-- caber o desenho junto do nome
	TabH = 66, TabFrom = 100, TabSide = 78, TabGap = 8, TabMax = 250, TabRoomy = 170,
	-- a página: a folga entre os cartões, a largura do cartão do kit (KitTall: a altura dele com o celular em pé) e, dentro deles, a linha do nome, a do
	-- que fazer (duas linhas), a barra, o prêmio, o botão PEGAR e as bolinhas do kit
	Gap = 14, Kit = 204, KitTall = 118, Name = 30, What = 50, Bar = 36, Prize = 46, Take = 58, Dot = 44,
	-- a fila dos dias: a altura, a folga, e quantas folhinhas comuns valem a de hoje (com o botão) e a última (o prêmio maior)
	Days = 122, DayGap = 10, DayOpen = 1.6, DayLast = 1.3,
	Notice = { W = 424, H = 86, Pad = 9, Life = 7 },
	Card = { W = 900, H = 560, TallH = 880, Gap = 12, Foot = 78, FootTall = 150, Take = 260, Stay = 1.4 }, -- Stay: quanto o cartão fica na tela depois do carimbo (s)
}

---------------------------------------------------------------------
-- A LOJA de Robux (Shared/StoreRules, Game/Store, StorePanel, StoreOffer, DanceWheel, Shared/Costume, PartyFX). Vende tempo (dinheiro e treino
-- em dobro, correr em dobro sem o malote) e estilo (roupa, dança, rastro). Nunca arma, escudo da base nem caixa com prêmio no sorteio.
-- Id = 0 e On = false: não está à venda e NÃO aparece em lugar nenhum. Os números são os que o dono criou na experiência 10768216418
-- (lugar 72045209584971), a do jogo no ar: nunca inventar um. Os de Id 0 esperam o dono criar o item no Roblox: é só pôr o número aqui.
-- Price é só o preço escrito enquanto o Roblox não responde: quem manda é o preço do item lá.
-- Kind: "Pass" (uma vez, para sempre), "Product" (cada compra), "Free" (de todo mundo), "Gift" (só vem dentro de outro) e "Page" (na página do jogo).
-- "Prize": ninguém compra; é de quem ganhou no jogo (a Praça do mês: data.Plaza.Own) e só aparece para essa pessoa.
-- Type: "Dance" | "Outfit" | "Trail" (o que a pessoa escolhe usar). Gives: o que vem junto. Rob / Farm: quantas vezes o roubo e a máquina rendem.
---------------------------------------------------------------------
Config.Store = {
	-- as páginas da loja: a primeira cartela é a grande. Uma cartela com nada à venda some, e a página vazia também
	Pages = {
		{ Id = "Forte", Items = { "Kit", "Money", "Train", "Turbo", "Party" } },
		{ Id = "Estilo", Items = { "Vip", "Skate", "Outfits", "Dances", "Trails", "Private" } },
	},
	-- as cartelas que abrem uma escolha: tudo do Type, na ordem
	Groups = {
		Outfits = { "Vovo", "Ninja", "Caramelo", "Penas" },
		Dances = { "Britadeira", "Sanfona", "Pombo", "Posto" },
		Trails = { "Rabiola", "Troco" },
	} :: { [string]: { string } },
	Items = {
		Vip = { Kind = "Pass", Id = 2132713781, Price = 149, Rob = 1.25, Farm = 1.25, Gives = { "Dono" } },
		Skate = { Kind = "Pass", Id = 2128976122, Price = 99 }, -- os estilos e o próprio skate do jogo (o de $ 60.000), enquanto tiver o passe
		-- Seconds: quanto a festa dura; Gap: o respiro entre duas; Keep: quantos recibos ficam no save de cada jogador; Fireworks: os foguetes
		Party = { Kind = "Product", Id = 3750728327, Price = 49, Seconds = 300, Gap = 4, Keep = 40, Rob = 2, Farm = 2, Fireworks = 25 },
		Private = { Kind = "Page", On = false, Price = 49 }, -- compra-se na página do jogo: aqui é só o aviso
		-- criados em 24/12/2026 com os preços que o dono aprovou
		Money = { Kind = "Pass", Id = 2132890949, Price = 199, Rob = 2, Farm = 2 },
		Train = { Kind = "Pass", Id = 2133362500, Price = 149, Train = 2 },
		Turbo = { Kind = "Product", Id = 3751589919, Price = 29, Seconds = 600, Speed = 2, Max = 36000 }, -- Max: quanto tempo cabe guardado
		Kit = { Kind = "Pass", Id = 2133056766, Price = 79, Gives = { "Ninja", "Rabiola", "Pombo" }, Turbos = 1 },
		DancePack = { Kind = "Pass", Id = 2133244566, Price = 129, Gives = { "Britadeira", "Sanfona", "Pombo", "Posto" } },
		Ventilador = { Kind = "Free", Type = "Dance" },
		Varal = { Kind = "Free", Type = "Dance" },
		Britadeira = { Kind = "Pass", Id = 2133023056, Price = 49, Type = "Dance" },
		Sanfona = { Kind = "Pass", Id = 2132976978, Price = 49, Type = "Dance" },
		Pombo = { Kind = "Pass", Id = 2133520512, Price = 49, Type = "Dance" },
		Posto = { Kind = "Pass", Id = 2133178721, Price = 49, Type = "Dance" },
		Dono = { Kind = "Gift", Type = "Dance" }, -- a dança de quem tem o VIP
		Vovo = { Kind = "Pass", Id = 2133298453, Price = 69, Type = "Outfit" },
		Ninja = { Kind = "Pass", Id = 2133244567, Price = 69, Type = "Outfit" },
		Caramelo = { Kind = "Pass", Id = 2133172509, Price = 69, Type = "Outfit" },
		Rabiola = { Kind = "Pass", Id = 2132804177, Price = 39, Type = "Trail" },
		Troco = { Kind = "Pass", Id = 2133332564, Price = 39, Type = "Trail" },
		Penas = { Kind = "Prize", Type = "Outfit" }, -- a máscara de penas: três dias diferentes no Carnaval da praça
	} :: { [string]: any },
	-- a roda de danças (DanceWheel): a ordem em volta; no meio, a do VIP. Every: o respiro entre duas (s)
	Wheel = { Order = { "Ventilador", "Britadeira", "Sanfona", "Varal", "Pombo", "Posto" }, Vip = "Dono", Every = 1.2, Button = "H" },
	Try = 12, -- experimentar uma roupa, uma dança ou um rastro: tantos segundos, só na tela de quem experimenta
	-- a oferta na hora certa (Shared/OfferRules, StoreOffer): um cartão pequeno do lado. First: nunca antes de tantos s de jogo (o tutorial, que segurava
	-- a oferta até quase o minuto 5, agora acaba aos 2 e meio: a primeira continua vindo na mesma hora); Every: o respiro entre
	-- duas; Stay: some sozinha; PerItem: no máximo tantas do mesmo item por entrada; Rich: a entrega "boa" (vezes a média das outras dele);
	-- Tread: tantos s correndo na esteira; Home: tantos s parado na base. Moments: o que oferecer em cada hora, o primeiro que servir
	Offer = {
		First = 330, Every = 300, Stay = 14, PerItem = 2, Rich = 1.2, Deliveries = 3, Tread = 150, Home = 12,
		Moments = {
			Delivery = { "Money", "Vip" },
			Tread = { "Train" },
			Home = { "Kit", "Turbo", "Outfits", "Party" },
		} :: { [string]: { string } },
	},
	UseRate = 4, -- pedidos ao remoto Store por segundo por jogador
	CheckTries = 4, -- quantas vezes o servidor pergunta ao Roblox se o jogador tem o passe, e de quanto em quanto tempo (s)
	CheckWait = 5,
	Vip = { Gold = "#FFC21F", Light = "#FFF1A8", PoseEvery = 8 }, -- as duas cores do nome dourado; o respiro entre duas poses (s)
	-- os estilos do skate. Colors: a cor de cada peça do modelo do Blender (Prancha, Raio, Roda, Lixa, Miolo, Eixo; sem a cor, fica a do
	-- modelo). Trail: o rastro deitado no chão, atrás da prancha (Width em studs, Life em s; Clear = a transparência onde ele é mais forte: colado na
	-- prancha ele é invisível) e, em alguns, faíscas soltas (Spark; somem com gráficos baixos)
	Skates = {
		Order = { "Classico", "Neon", "Fogo", "Gelo", "Ouro", "ArcoIris" },
		Styles = {
			Classico = { Colors = {}, Trail = { Colors = { "#FF5AA0", "#FFCE3D" }, Width = 0.9, Life = 0.45, Clear = 0.35 } },
			Neon = {
				Colors = { Prancha = "#6A2BFF", Raio = "#2BFFE0", Roda = "#FF3DE0", Lixa = "#1B1238", Miolo = "#2BFFE0" },
				Trail = { Colors = { "#2BFFE0", "#8A4BFF", "#FF3DE0" }, Width = 1.7, Life = 0.8, Clear = 0.2 },
			},
			Fogo = {
				Colors = { Prancha = "#2B2230", Raio = "#FFE45C", Roda = "#FF3B1A", Lixa = "#E0451A", Miolo = "#FFD23D" },
				Trail = { Colors = { "#FFE45C", "#FF8A1A", "#E0261A" }, Width = 1.9, Life = 0.7, Clear = 0.2 },
				Spark = { Color = "#FFB02E", Size = 0.8, Rate = 26, Life = 0.6, Rise = 7 },
			},
			Gelo = {
				Colors = { Prancha = "#F4FBFF", Raio = "#2F6BFF", Roda = "#5FB8FF", Lixa = "#BDEBFF", Miolo = "#FFFFFF" },
				Trail = { Colors = { "#FFFFFF", "#9BE4FF", "#3E9BFF" }, Width = 1.7, Life = 0.8, Clear = 0.2 },
				Spark = { Color = "#E8FAFF", Size = 0.6, Rate = 20, Life = 0.9, Rise = 1.5 },
			},
			Ouro = {
				Colors = { Prancha = "#C98A12", Raio = "#FFF6D0", Roda = "#2B2230", Lixa = "#FFC21F", Miolo = "#FFC21F" },
				Trail = { Colors = { "#FFF1A8", "#FFC21F", "#C98A12" }, Width = 1.7, Life = 0.75, Clear = 0.2 },
				Spark = { Color = "#FFF1A8", Size = 0.6, Rate = 24, Life = 0.7, Rise = 3 },
			},
			ArcoIris = {
				Colors = { Prancha = "#35D07F", Raio = "#FFE45C", Roda = "#3E9BFF", Lixa = "#FF5AA0", Miolo = "#FFFFFF" },
				Trail = { Colors = { "#FF3B4E", "#FF9A2E", "#FFE45C", "#35D07F", "#3E9BFF", "#A06BE8" }, Width = 2.3, Life = 0.95, Clear = 0.2 },
			},
		} :: { [string]: any },
	},
	-- a festa na tela de cada um: foguetes em volta de quem olha (Near studs, sobem até Height: de 8 a 27 graus acima da câmera, que olha um
	-- pouco para baixo, então cabem na tela sem erguer a vista), um a cada Every s; cada um estoura em
	-- Sparks faíscas de uma cor com o miolo de outra. Low: com gráficos baixos ou menos movimento, um foguete só a cada tantos s
	Party = {
		Near = { 70, 130 }, Height = { 30, 48 }, Every = { 0.4, 0.95 }, Low = 2.6, Rise = 0.75, Sparks = 96, Speed = 46, Life = 1.7, Size = 2.4,
		Colors = { "#FF5AA0", "#FFCE3D", "#2BFFE0", "#8A4BFF", "#35D07F", "#FF7A3D" },
		Confetti = 110, ConfettiAgain = 60, -- papel picado no começo e na metade
		Volume = 0.45, -- o estouro dos foguetes (o som já é baixo e toca uma vez por foguete)
		Banner = 5, -- o cartaz com o nome de quem deu a festa fica tantos segundos
	},
}

---------------------------------------------------------------------
-- O BANCO COFRÃO, na zona 6 (Shared/CofraoRules, Game/Cofrao, builder/cofrao.py, StarterPlayerScripts/CofraoScreen e CofraoWorld): um golpe
-- do servidor inteiro. Só existe com a zona 6 aberta (Config.Map.ActiveZones): sem ela não há prédio, golpe nem linha no celular.
-- A conta do dinheiro, na escada das zonas 1 a 5 (o tests/cofrao_spec refaz):
--   o caixa da loja grande de cada zona: 60, 300, 1.500, 8.000 e 40.000, umas 5 vezes a de antes   -> o caixa da zona 6 seria Register = 200.000
--   por minuto de roubo (ida, segurar e volta, na velocidade de quem está naquela zona): 59, 213, 890, 4.260 e 19.500, umas 4,3 vezes a de
--   antes -> a zona 6 pede uns 83.000 por minuto. O Banco abre a cada 5,6 minutos (Reopen e mais o golpe): com as 14 pilhas (Full, três
--   caixas) dá 107.000 por minuto; quem pega o de sempre, três de cada quatro, 80.000. Metade das pilhas é o básico (Money, o do celular)
-- Reopen = depois que a porta fecha (s): no simulador de horas (conta nossa, não medida com gente) o jogo inteiro segue no tamanho de hoje
-- O lugar: o canto do fim da zona, com a rua passando reta do lado. Side = o lado da rua (-1: o esquerdo de quem sai da praça central); Back = da
-- porta da frente até o fim da zona (studs, pela avenida); Deep = a porta fica tantos studs mais longe do meio da rua que o caixa das lojas
-- (Route.ShopZ); Turn = quantos graus a frente vira para quem chega da praça (0 seria de frente para a rua). Half e Depth = a meia largura e o
-- fundo do prédio. É a mesma conta do builder/cofrao.py (door_place), que o tests/test_cofrao.py confere
---------------------------------------------------------------------
Config.BigHeists.Cofrao = {
	Zone = 6, Side = -1, Back = 93, Deep = 16, Turn = 45, Half = 42, Depth = 66, Weapon = "TacoAluminio",
	Register = 200000, Full = 600000, Money = 300000, Reopen = 300, Hold = 1.2, PromptDistance = 9,
	Drops = { -- como na loja da zona 6 que estava no papel
		{ Kind = "Decoder", Id = "Epico", Chance = 0.15, Count = 1 },
		{ Kind = "Parts", Id = "Parts", Chance = 1, Count = 8 },
		{ Kind = "Piston", Id = "Blindado", Chance = 0.05, Count = 1 },
	},
}

-- O golpe. Lugares no quadro do prédio, { X, Y, Z } em studs: a origem é a soleira da porta da frente, X para a direita, a frente é -Z; o
-- piso do saguão é Y = 0 e o da praça, Plaza. Tempos em segundos
Config.Cofrao = {
	Id = "Cofrao", Tick = 0.1, Resync = 1, -- o laço do servidor; e de quanto em quanto tempo ele repete os números para a tela
	-- a furadeira: Seconds com uma pessoa; cada uma a mais soma Helper, até Most vezes. Ajuda quem está de pé a até Near studs da porta; sem
	-- ninguém ali ela espera Alone e vai embora
	Drill = { Seconds = 20, Helper = 0.5, Most = 2.5, Near = 10, Alone = 20 },
	-- o calor: ferve em Boil; o ESFRIAR vale do amarelo (Yellow) em diante; fervendo, engasga Stall. Slack = a rede atrasa: a tela já mostrou
	-- tudo vermelho e o toque ainda vale por esse tempo
	Heat = { Boil = 7, Yellow = 0.5, Red = 0.8, Stall = 3, Slack = 0.25 },
	Scene = 3.2, Open = 12, Closing = 2.4, -- a porta abrindo, o relógio do cofre e a porta fechando
	-- a porta redonda: o meio dela, a dobradiça e quanto abre (graus). Swing = em que parte da cena ela gira
	Door = { At = { 0, 8, 32 }, Foot = { 0, 0, 30 }, Radius = 7.8, Hinge = { 8.6, 0, 30 }, Angle = 110, Swing = { 0.5, 1 }, Pins = 12, Slide = 0.95 },
	DrillAt = { 0, 0, 27 }, ClockAt = { 0, 13, 63 },
	-- as pilhas: cada pessoa vê e pega as suas, passando por cima (a Reach studs do meio). Bag = em quantos tamanhos o malote cresce
	Reach = 3, High = 12, Bag = 5,
	Values = { Nota = 30000, Moeda = 42000, Ouro = 70000 },
	Models = { Nota = "CofraoPilhaNota", Moeda = "CofraoPilhaMoeda", Ouro = "CofraoPilhaOuro" },
	-- o miolo no Blender, que o servidor só empresta às telas enquanto o golpe corre (ModelNames.ServerOnly; as peças dos robôs ficam com ele)
	Inside = { "CofraoSala", "CofraoRelogio", "CofraoMontanha", "CofraoFuradeira", "CofraoPilhaNota", "CofraoPilhaMoeda", "CofraoPilhaOuro" },
	Piles = {
		{ "Nota", -7, 38.5 }, { "Moeda", -14.5, 41 }, { "Nota", -7, 45 }, { "Moeda", -15, 48.5 }, { "Nota", -7.5, 52 }, { "Moeda", -14.5, 56 }, { "Ouro", -7, 59.5 },
		{ "Nota", 7, 38.5 }, { "Moeda", 14.5, 39.5 }, { "Nota", 7.5, 45 }, { "Moeda", 15.5, 46 }, { "Nota", 7.5, 51.5 }, { "Ouro", 14, 52.3 }, { "Ouro", 8, 59 },
	},
	-- as salas, { X menor, X maior, Z menor, Z maior }: o cofre (com o vão da porta), o saguão e a salinha do bueiro
	Vault = { -20.5, 20.5, 31, 64.5 }, Lobby = { -26, 26, 0, 31 }, Room = { -40.5, -26.5, 7.5, 30.5 }, Plaza = -1.2,
	-- o tubo: engole em In (Pipe = a altura em que a pessoa espera, dentro do cano), cospe em Out, na fachada (Clear studs para fora), com Up studs/s
	-- para cima, e ela cai em Land, na praça, cada uma num lugar (Spread studs para o lado). Seconds = a viagem; Gap = o respiro entre duas pessoas
	Tube = { In = { 16, 0, 58 }, Pipe = 9, Out = { 33, 8, -1 }, Clear = 1.8, Up = 30, Land = { 33, -1.2, -17 }, Spread = 4, Seconds = 1.6, Gap = 0.35 },
	-- o bueiro: o da rua pede a arma Weapon comprada; o de dentro é livre. Wait = o respiro entre duas viagens
	Sewer = { Weapon = "PeDeCabra", Street = { -38.5, -1.2, -8 }, Room = { -34, 0, 14 }, Wait = 4 },
	-- os dois robôs: percebem quem fura depois de Notice; quem veio pelo bueiro (da salinha sem passar na frente deles, Front = o Z do balcão),
	-- só depois de Sneak
	Robots = {
		Kind = "RoboCofrao", Notice = 0.8, Sneak = 9, Front = 21,
		-- a tela que é a cara dele, no tronco do R15 de 2 x 1,6 x 1 (o TELA do art/blender/CofraoDentro.py): o meio, o tamanho e quanto deita
		-- (graus). Faces = a imagem de cada humor (Shared/AssetIds, os .png de art/cofrao); sem o ID, uma cara de peças
		Screen = { At = { 0, 1.4, -1.15 }, Size = { 1.9, 1.14 }, Tilt = 4, PixelsPerStud = 90, Distance = 120 },
		Faces = { Calm = "cofrao_calmo", Angry = "cofrao_bravo", Denied = "cofrao_negado" },
		-- as peças do Blender que ele veste (o "attach" do models.json): Part = o membro (Sides: um de cada lado, o ponto é o do direito e o
		-- esquerdo é o espelho dele); Size = o tamanho do membro em que a peça foi desenhada; Yaw = o giro (graus)
		Wear = {
			{ Model = "CofraoRoboCorpo", Part = "UpperTorso", Size = { 2, 1.6, 1 }, Offset = { 0, 0, 0 } },
			{ Model = "CofraoRoboBase", Part = "LowerTorso", Size = { 2, 0.4, 1 }, Offset = { 0, 0, 0 } },
			{ Model = "CofraoRoboBraco", Part = "UpperArm", Size = { 1, 1.24, 1 }, Offset = { 0.42, 0, 0 }, Sides = true },
			{ Model = "CofraoRoboBraco", Part = "LowerArm", Size = { 1, 1.12, 1 }, Offset = { 0.42, 0, 0 }, Sides = true },
			{ Model = "CofraoRoboMao", Part = "Hand", Size = { 1, 0.3, 1 }, Offset = { 0.42, 0, 0 }, Sides = true },
			{ Model = "CofraoRoboPerna", Part = "UpperLeg", Size = { 1, 1.36, 1 }, Offset = { 0.24, 0, 0 }, Sides = true },
			{ Model = "CofraoRoboPerna", Part = "LowerLeg", Size = { 1, 1.3, 1 }, Offset = { 0.24, 0, 0 }, Sides = true },
			{ Model = "CofraoRoboPe", Part = "Foot", Size = { 1, 0.3, 1 }, Offset = { 0.24, 0, 0 }, Yaw = -10, Sides = true },
		},
	},
	AskRate = 12, -- pedidos ao remoto Cofrao por segundo por jogador (o ESFRIAR e as pilhas)
	Event = "banco_cofrao", -- no Analytics: quantas pilhas cada um levou
}
-- três tacadas de alumínio e ele reinicia em Down segundos (o segurança de carne e osso fica 20): dois juntos, é melhor não ficar parado
Config.Guards.RoboCofrao = { Health = 145, Damage = 20, Cooldown = 1.6, Speed = 22.5, Down = 12, Patrol = 22.5 } -- (Patrol: a ronda do golpe não muda)
-- o corpo (GuardBody, Outfit Robot): o caixa eletrônico que ganhou pernas, com a máscara de aba e o chinelo
Config.GuardLook.Kinds.RoboCofrao = {
	Outfit = "Robot", Shirt = { 46, 104, 226 }, Pants = { 26, 40, 82 }, Gloves = { 255, 206, 34 }, Hat = { 26, 40, 82 },
	Panel = { 242, 235, 220 }, Screen = { 16, 24, 54 }, Steel = { 176, 186, 200 }, Bill = { 88, 176, 104 }, Sock = { 250, 250, 250 }, Slipper = { 34, 160, 92 },
}
Config.UI.Prompt.Colors.PROMPT_COFRAO = "Red"

-- MALAS TRANCADAS (Shared/MalaRules, Game/Malas, StarterPlayerScripts/MalaBench, MalaPanel, MalaScene e MalaHand)
---------------------------------------------------------------------
-- Às vezes o roubo dá uma mala fechada: ela vem com o malote e fica na oficina do Zé Gazua, dentro da casa, até abrir. O tempo corre com a
-- pessoa no jogo ou fora dele. Só se consegue roubando: nem mala, nem tempo, nem chance estão à venda.
-- Chance = de um roubo dar mala; Pity = entregas sem mala até a próxima ser certa; Slots = lugares na bancada (sem lugar, ninguém sorteia).
-- Zones = o peso de cada mala (na ordem do Order) pela zona do roubo; Big = os golpes grandes, que sempre dão (o ShopId ou o Kind do malote).
-- Start = as do começo: a entrega número At dá essa mala, que na primeira vez abre em Time (s).
-- Kinds: Time = quanto leva (s); Minutes = o prêmio, em minutos da máquina de dinheiro da pessoa; Floor = o piso, em caixas da loja grande da
-- zona da arma dela; Find = a chance de um achado. Find em Finds = os oito, dois por raridade; FindMinutes e FindFloor = o prêmio do achado
-- novo, uma vez na vida; Twice = sem achado para dar, tanto do dinheiro a mais.
-- A CONTA (24/12, simulador de horas, não medida com gente): com estes minutos zerar o jogo fica de 0,2 a 1,9% mais curto, no pior jeito de
-- jogar (uma hora por dia, enchendo a bancada no Museu do Sol). Com 2/6/15/40 passava de 5%. Mudou um número? Refaça a conta
Config.Malas = {
	Order = { "Comum", "Rara", "Epica", "Lendaria" },
	Slots = 3, Chance = 1 / 8, Pity = 12,
	Zones = { { 75, 24, 1, 0 }, { 62, 32, 5, 1 }, { 50, 38, 10, 2 }, { 40, 40, 16, 4 }, { 30, 42, 21, 7 }, { 30, 42, 21, 7 } }, -- (na 6 só há o Banco, que é dos Big)
	Big = { MuseuSol = { 0, 40, 45, 15 }, Cofrao = { 0, 0, 60, 40 } } :: { [string]: { number } },
	Start = { { At = 2, Kind = "Comum", Time = 180 }, { At = 5, Kind = "Rara" } } :: { { At: number, Kind: string, Time: number? } },
	Kinds = {
		Comum = { Locks = 1, Time = 1800, Minutes = 1, Floor = 0.5, Find = 0.15, FindMinutes = 0.5, FindFloor = 0.25 },
		Rara = { Locks = 2, Time = 7200, Minutes = 3, Floor = 1, Find = 0.35, FindMinutes = 1, FindFloor = 0.5 },
		Epica = { Locks = 3, Time = 21600, Minutes = 8, Floor = 2, Find = 0.7, FindMinutes = 2, FindFloor = 1 },
		Lendaria = { Locks = 3, Time = 43200, Minutes = 20, Floor = 4, Find = 1, FindMinutes = 3, FindFloor = 1.5 },
	} :: { [string]: any },
	Finds = {
		{ Id = "MeiaDaSorte", Kind = "Comum" }, { Id = "CanecaDoChefe", Kind = "Comum" },
		{ Id = "DentaduraDeOuro", Kind = "Rara" }, { Id = "PatoReal", Kind = "Rara" },
		{ Id = "PerucaDoPrefeito", Kind = "Epica" }, { Id = "ChuleEngarrafado", Kind = "Epica" },
		{ Id = "OvoFritoDeCristal", Kind = "Lendaria" }, { Id = "CoxinhaDeDiamante", Kind = "Lendaria" },
	},
	Twice = 0.5,
	Reach = 13, -- até tantos studs da bancada o servidor deixa abrir (a tela oferece a menos: Prompt)
	Prompt = 9,
	PromptAt = { 3.4, -0.6 }, -- o ponto do botão no frame da bancada: a altura e o quanto na frente
	Rate = 3, -- pedidos por segundo por jogador
	Event = "mala_aberta", EventGot = "mala_guardada", -- Analytics (campos: mala e, na aberta, o achado)
}

---------------------------------------------------------------------
-- O TÚNEL DA CASA (Shared/TunnelRules, Game/Tunnel, StarterPlayerScripts/TunnelHole, TunnelMap e TunnelRide)
---------------------------------------------------------------------
-- O Doutor Tatu, um tatu-bola empreiteiro, cava debaixo da casa de tijolo: do alçapão do salão até um bueiro de cada zona, uma parada por vez e
-- nesta ordem. É obra cara de fim de jogo, só com dinheiro do jogo, e SÓ DE IDA: para casa volta-se a pé, com o malote nas costas.
-- House = o nível da casa que ela pede. Stops: Price = quanto custa cavar até lá; Time = quanto a obra leva (s), com a pessoa no jogo ou fora dele.
-- Rest = a espera entre duas viagens (s); Safe = quanto tempo ninguém bate em quem acabou de sair do bueiro (s).
-- A CONTA (25/12, simulador de horas, não medida com gente): o túnel não encurta o jogo. As seis paradas custam 44,75 milhões e poupam menos de duas
-- horas de caminhada ao todo; quem compra chega ao fim depois de quem não compra, e mesmo de graça ele pouparia menos de 4%. É conforto e troféu, não
-- atalho. Mudou um preço ou um tempo? Refaça.
Config.Tunnel = {
	House = 3,
	Stops = {
		{ Zone = 1, Price = 150000, Time = 300 }, -- Bairro: 5 min
		{ Zone = 2, Price = 600000, Time = 1200 }, -- Praia: 20 min
		{ Zone = 3, Price = 2000000, Time = 3600 }, -- Deserto: 1 h
		{ Zone = 4, Price = 5000000, Time = 10800 }, -- Cidade Neon: 3 h
		{ Zone = 5, Price = 12000000, Time = 21600 }, -- Bairro Nobre: 6 h
		{ Zone = 6, Price = 25000000, Time = 36000 }, -- Centro Financeiro: 10 h
	},
	Rest = 20, Safe = 3,
	Ride = 2.6, -- (s) a viagem: some no alçapão, aparece no bueiro
	Jump = 2.1, -- (s) a hora da viagem em que o corpo muda de lugar; nesse instante o servidor confere tudo outra vez, e a tela, no fim do túnel, troca a luz
	Mouth = { 45, 0 }, -- onde a rua das casas encontra a avenida: a conta do "CHEGA X s ANTES" vai a pé por ali
	Reach = 11, -- até tantos studs do alçapão o servidor deixa cavar e viajar (a tela oferece a menos: Prompt)
	Prompt = 7.5,
	PromptAt = { 2.6, 0 }, -- o ponto do botão no quadro do alçapão: a altura e o quanto na frente
	Rate = 3, -- pedidos por segundo por jogador
	Event = "tunel_obra", EventRide = "tunel_viagem", -- Analytics (campo: parada)
}

-- As poças da Cidade Neon (builder/neon_chao.py; as contas no Shared/PuddleRules, o servidor no Game/Puddles, a tela no PuddleFX): o policial
-- que corre atrás de alguém e pisa na água cai pelo tempo da casca de banana (Slip). Rest = a poça espirra tudo e só derruba de novo depois
-- de tantos s; PerChase = tombos na mesma perseguição, somando os policiais; Forget = quanto tempo sem ninguém atrás dela acaba a perseguição
-- (s); Grip = a parte da água que escorrega (a beira só molha a sola); Height = até que altura da água a raiz dele conta (studs).
-- Quem corre por dentro só espirra: Run = a velocidade mínima (studs/s), Every = o tempo entre dois espirros da mesma pessoa (s), Far = até onde
-- da câmera se desenha, Step e Fall = a força do passo e a do tombo. Empty = o tamanho da poça vazia (cheia = 1).
Config.Puddles = {
	Slip = Config.Escape.Banana.Slip, Rest = 25, PerChase = 2, Forget = 10, Grip = 0.85, Height = 5,
	Run = 6, Every = 0.3, Far = 110, Step = 0.3, Fall = 1, Empty = 0.42,
	-- o espirro (FX, handlers.PuddleSplash; o passo tem a parte Step dele). Drops = as gotas: Size = a grossura, de, até (studs), Long = quantas
	-- vezes mais compridas; saem de From studs do meio com a velocidade Out para fora e Up para cima (studs/s) e duram Life s. Ring = o anel que
	-- abre na água (studs) em RingTime s. Spray = os jatos de borrifo em volta de quem caiu, cada um com Mist, virados Tilt graus para cima
	Splash = {
		Drops = 32, Size = { 0.14, 0.44 }, Long = 1.5, From = 2, Out = { 4, 12 }, Up = { 9, 25 }, Life = 0.8, Color = { 228, 218, 255 }, Light = { 255, 242, 251 }, Alpha = 0.05,
		Ring = 9.5, RingTime = 0.8, RingAlpha = 0.9, Spray = 9, Tilt = 42,
		Mist = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 4, Life = 0.5, Speed = 13, Spread = 16, Size = { 0.7, 1.9 }, Alpha = 0.45, Color = { 239, 228, 255 }, Glow = 0.1, Rise = -6, Drag = 3 },
	},
}
Config.FX.Shake.PuddleStep = 0
Config.FX.Shake.PuddleSplash = 0
-- A TELA E A CENA do Banco (StarterPlayerScripts: CofraoScreen desenha a placa, CofraoGame decide o que ela mostra, CofraoWorld mexe o prédio). Só
-- o que se vê: nada daqui muda prêmio, tempo ou distância. Studs no quadro do prédio; tempos em segundos desde o começo da cena da porta
Config.CofraoLook = {
	-- a placa, num lugar só: no pé da tela, Gap em cima das armas (o HudLayout.Plate acha o lugar). Na tela de referência, 1280 x 720: W = com o
	-- botão; Slim = sem ele; Dial = o mostrador redondo, que passa um pouco da placa
	Plate = {
		W = 504, Slim = 372, H = 100, Gap = 13, Dial = 126, Button = { W = 152, H = 80 },
		Cool = { 40, 164, 255 }, Zones = { Green = { 72, 200, 92 }, Yellow = { 255, 200, 40 }, Red = { 240, 58, 52 } },
		Pips = 13, Hurry = 3, -- as pastilhas do mostrador; e os últimos segundos do relógio, em que o número pula
	},
	DisplayOrder = 8, -- em cima do jogo (0) e dos prompts (4), embaixo dos painéis (10) e dos avisos (20)
	Rest = { W = 396, H = 52, Far = 58 }, -- a contagem de reabrir: só para quem está dentro ou a até Far da porta da rua
	Watch = 58, -- com o cofre aberto, a contagem da porta fechando também aparece para quem está a até tanto da porta da rua
	Stay = 2.5, -- quem está furando e dá um passo para trás não perde a placa: só a tantos studs além do que o servidor aceita
	Wait = 0.7, -- o toque do ESFRIAR aparece na hora; sem a resposta do servidor nesse tempo, o ponteiro volta a dizer a verdade

	-- a porta: as trancas recolhem em roda (uma a cada Step, em Time), o volante gira Turn graus, e a porta (Config.Cofrao.Door.Swing) vem depois.
	-- Shut = fechando: as trancas batem nos últimos Shut segundos
	Pins = { From = 0.25, Step = 0.07, Time = 0.22 }, Wheel = { From = 0.55, To = 1.55, Turn = 420 }, Shut = { From = 0.8, Step = 0.035, Time = 0.13 },
	Sweep = 18.4, -- o raio da porta aberta em volta da dobradiça, com folga para o boneco: quem está no caminho é posto para fora dele
	Slide = 15, -- studs por segundo em que a tela leva o próprio boneco

	-- a furadeira (o tatuzão): Aside = onde ela espera com a porta aberta e para onde olha (graus); Leave = quando ela sai da frente
	Drill = {
		Model = "CofraoFuradeira", Aside = { -14.2, 0, 26.6 }, Turn = -78, Leave = { 0.15, 1.35 }, Hop = 0.55, Hops = 5,
		Bit = { 0, 4.2, 0.4 }, Dial = { 0, 5.7, -3.62 }, DialTilt = 28, Sweep = 240, Spin = 900, Tremble = 0.035, Tip = { 0, 4.2, 1.2 },
		Pitch = { 0.95, 1.7 }, -- o motor canta mais fino conforme esquenta
		Dig = 0.5, Hot = { From = 0.8, To = 2.5, Color = { 255, 122, 40 } }, -- quanto ela entra na chapa até o fim; e a brasa em volta da ponta
		Solid = { At = { 0, 3.5, 24.9 }, Size = { 3.4, 7, 5.6 } }, -- a parede invisível dela, só para quem já saiu de dentro
		Smoke = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 2, Life = 0.9, Speed = 3, Spread = 24, Size = { 0.6, 2 }, Alpha = 0.5, Color = { 250, 250, 255 }, Glow = 0, Rise = 5, Drag = 1.5 },
		Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 4, Life = 0.35, Speed = 15, Spread = 55, Size = { 0.7, 0 }, Alpha = 0, Color = { 255, 196, 80 }, Glow = 1, Rise = -20, Drag = 2 },
		Steam = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 16, Life = 0.8, Speed = 9, Spread = 70, Size = { 1.2, 3.6 }, Alpha = 0.25, Color = { 235, 248, 255 }, Glow = 0, Rise = 6, Drag = 2 },
		Rate = { Smoke = 7, Spark = 25 }, -- por segundo, soltando
	},
	-- a luz dourada que sai do cofre e as moedas que rolam (sem elas nos gráficos leves e no menos movimento)
	Gold = { Color = { 255, 212, 120 }, At = { 0, 8, 37 }, Range = 44, Bright = 3, Rest = 1.3 },
	Coins = { Count = 12, Size = { 0.24, 1.7 }, Color = { 255, 200, 61 }, From = 34, Wide = 4.5, Speed = { 13, 24 }, Slow = 1.25, Spread = { -30, 14 }, Fall = 0.35 },

	-- a cena da porta, só para quem está nela. Cada tomada: At -> To = a câmera; Look -> Then = para onde olha; Lens = a lente (graus)
	Scene = {
		Blend = 0.3, Out = 0.45, Skips = 2, -- pulou Skips vezes: não passa mais nesta visita
		Shots = {
			{ For = 1.35, At = { -4.6, 9.4, 14.5 }, To = { -3.4, 8.8, 16.6 }, Look = { 0.6, 8, 29 }, Then = { 0.2, 8, 29 }, Lens = 46 },
			{ For = 1.85, At = { -10.5, 5.6, 10.5 }, To = { -8.8, 4.6, 12.4 }, Look = { 1.6, 7.4, 33 }, Then = { 0.8, 7, 33 }, Lens = 60 },
		},
	},
	-- a cena do tubo: o caminho no meio do vidro ("L" = reto até ali; "Q" = curva, puxada pelo primeiro ponto, até o segundo)
	Tube = {
		Path = {
			{ "L", 16, 3.2, 58 }, { "L", 16, 8.6, 58 }, { "Q", 16, 12.4, 58, 20, 12.4, 58 }, { "L", 28, 12.4, 58 }, { "Q", 33, 12.4, 58, 33, 12.2, 52.5 },
			{ "L", 33, 8.4, 20 }, { "L", 33, 8, 14 }, { "L", 33, 8, -1 },
		},
		-- Suck = o tempo em que o ralo puxa do lugar onde a pessoa estava; Behind e Ahead = a câmera, em fração do caminho; Lens = de, até
		Suck = 0.42, From = { 7.5, 7, 48.5 }, Behind = 0.13, Ahead = 0.05, Lens = { 62, 92 }, Roll = 2.5,
		-- cuspido: a câmera parada na praça, por After
		Out = { At = { 42.5, 3.6, -29 }, Look = { 32.6, 6.4, -9 }, Lens = 58, After = 0.95 }, Fade = 0.16,
		Hold = 0.35, -- a tela dele dá o voo por até tanto, até o corpo voltar a ser dela
	},

	-- o que sai da boca do tubo junto com a pessoa, na tela de todo mundo (o efeito CofraoSpit do FX): as moedas (Low, nos gráficos leves)
	Spit = { Coins = 9, Low = 3, Size = { 0.24, 1.4 }, Speed = { 12, 26 }, Up = { 8, 22 }, Side = 7, Life = 1.8 },

	-- as pilhas de cada um: Out = de quanto em quanto sai cada camada; Fly = o voo até o malote (Back = onde ele fica no corpo); Wait = sem a
	-- confirmação do servidor, volta. Com a porta aberta elas dão um pulinho em onda: uma a cada Wave, Hop studs, em Pop. Far = de mais longe não se vê
	Pile = { Out = 0.05, Fly = 0.22, Back = { 0, 0.6, 0.9 }, Wait = 1.5, Pop = 0.35, Wave = 0.05, Hop = 0.8, Far = 120 },
	Mountain = 4, -- as camadas da montanha do fundo
	Pig = { Every = 13, Drop = 9.4, Time = 1.1, Back = 1.6 }, -- o porco do telhado engole uma moeda de vez em quando
	-- a placa pendurada na porta da rua, com o banco descansando (o tamanho, os dois textos e até onde se lê)
	Sign = { At = { 0, 11.9, -0.4 }, Size = { 9.4, 3.3, 0.4 }, Rim = 0.34, Color = { 26, 40, 82 }, Gold = { 255, 196, 64 }, Chain = 3.2, Distance = 170, PixelsPerStud = 40 },
	Near = 230, Tick = 0.25, -- mais longe que Near da câmera, só um passo a cada Tick
}

-- o som da furadeira é um laço (ainda sem arquivo: fica o motor que era da esteira, mais fino); o cuspe do tubo usa o do trampolim
Config.Sounds.CofraoFura = ""
Config.Sounds.CofraoSpit = Config.Sounds.Boing
Config.FX.Shake.CofraoSpit = 0.2
-- O EXPRESSO COCHILO, o trem abandonado do Deserto (builder/trem.py, Shared/TrainRules, Game/Train, TrainFX). Os lugares são lidos do mapa
-- (Workspace.Trem); aqui só as contas. Medidas no frame de cada porta: a origem no meio do vão, Z ao longo do trem.
Config.Train = {
	-- a PORTA NA CARA: quem é perseguido atravessa uma porta entre vagões e ela fecha atrás dele
	Slam = {
		PerChase = 2, -- no máximo tantas por perseguição
		Rest = 20, -- (s) cada porta descansa
		Fall = 2, -- (s) o policial no chão, vendo estrelinhas (o mesmo tombo da casca de banana)
		Hold = 2.4, -- (s) fechada; depois abre sozinha
		Close = 0.14, Open = 0.7, -- (s) o tempo de bater e o de abrir
		Forget = 8, -- (s) sem ninguém atrás: a perseguição acabou e a próxima começa do zero
		Reach = 60, -- (studs) só bate se tem policial ou segurança vindo atrás a até isto
		Past = 2.4, -- (studs) a pessoa já saiu do vão
		Wait = 1.5, -- (s) para sair do vão e ele ficar livre; passou disso, a porta esquece
		Doorway = 1.8, -- (studs) o vão: com gente aqui a porta não fecha
		Bump = 3.6, -- (studs) o policial a até isto da porta fechada deu de cara nela
		Back = 3.2, Shove = 0.16, -- (studs, s) o baque o joga até isto da porta: no tombo o pé vai 2,73 studs à frente dele, e não a atravessa
		Lane = 1.2, -- (studs) quanto ele pode cair fora do meio do corredor (mais que isto tem móvel)
		Half = 3.3, High = 7, -- (studs) a meia largura e a meia altura do vão, com folga
		Jump = 24, -- (studs) um passo maior que isto é teleporte
	},
	-- o trem ACORDA quando alguém perseguido entra: a pálpebra abre, o farol acende, apito, fumaça, balanço, e o tatu pula
	Wake = {
		Time = 10, Rest = 15, -- (s) acordado, e o descanso até poder acordar de novo
		Lift = 0.5, Drop = 3, Blink = 4.6, -- (s) a pálpebra: abre de susto, cai devagar no fim, e a piscada no meio
		Rock = 1.1, Beat = 0.8, -- (graus, vezes por segundo) o balanço dos vagões
		Flicker = 1.6, Dim = 0.25, -- (vezes por segundo, parte da luz) as lâmpadas de dentro
		Hop = 2.4, Air = 0.7, -- (studs, s) o pulo do condutor
		Beam = { Range = 60, Brightness = 5, Angle = 46 }, -- o farol aceso
		Puffs = 9, -- as baforadas da chaminé enquanto está acordado
	},
	Snore = { Every = { 7, 11 }, Far = 170 }, -- (s) dormindo, um "Z" de vapor de vez em quando, para quem está a até tantos studs
	Show = { Far = 260, Swing = 110 }, -- (studs) até onde a tela mexe no trem, e até onde os vagões balançam
}
-- os sons do trem: sem ID, mudos (o apito, a porta batendo e o tombo de quem deu de cara nela)
for _, name in { "TremApito", "TremPorta", "TremTombo" } do
	(Config.Sounds :: any)[name] = ""
end

-- O JARDIM DA MADAME, o labirinto de cerca viva do Bairro Nobre onde se despista a polícia (builder/labirinto.py, Shared/MazeRules, Game/Maze e
-- MazeFX). O desenho e o lugar são lidos do mapa (Workspace.Map.Labirinto); aqui só as contas.
Config.Maze = {
	Patience = 0.5, -- sem ver a pessoa, o policial desiste nesta parte do Config.Police.GiveUpAfter (15 s: aqui, 7,5 s desde que a viu pela última vez)
	Look = 0.8, -- (s) chegou onde a viu e ela não está à vista: para e olha para os lados
	Pace = 0.7, -- perdido, anda nesta parte da velocidade dele
	-- as cercas não cresceram com a corrida nova. Sem estes dois o labirinto quase não despistava mais
	Run = 0.9, -- lá dentro, vendo a pessoa, ele corre nesta parte da velocidade dele: freia nas esquinas
	Reach = 6, -- (studs) e o cassetete alcança lá dentro o que sempre alcançou
	Ask = 2.4, -- (s) entre dois "?" do mesmo policial
	Body = 1.2, -- (studs) a folga do corpo dele até a cerca
}
Config.Police.Moods.Lost = "Pergunta" -- perdeu a pessoa de vista: o desenhinho de "?"
Config.Mood.Icons.Pergunta = "mood_pergunta"
-- na tela (StarterPlayerScripts/MazeFX)
Config.MazeLook = {
	Fade = 0.85, -- a transparência da peça que fica entre a câmera e a pessoa
	Rate = 9, -- a pressa com que ela some e volta (por segundo)
	Near = 40, -- (studs) com a câmera até esta distância das cercas de fora o laço roda
	Rest = 0.5, -- (s) mais longe que isso, uma olhada a cada tanto
	Leaves = 0.3, -- (studs) quanto a folhagem passa da medida da cerca
	Brush = { 0.4, 1.2 }, -- (studs) encostou assim perto das folhas da cerca falsa, ela já sacode; só sacode de novo para quem se afastou mais que o segundo
	-- as peças altas, pelo nome do modelo: Long = o comprimento, em passos da grade; Posts = onde ficam os pilares (em passos, do meio); Extra e Wide =
	-- a sobra na ponta e a meia largura; Low e Top = de que altura a que altura ela tapa (sem elas, do chão ao alto da cerca); Bow = o mesmo para a
	-- volta do arco, de um pilar ao outro
	Tall = {
		SebeReta = { Long = 1 }, SebeLonga = { Long = 2 }, SebeFalsa = { Long = 1 },
		SebeQuina = { Extra = 1.5, Wide = 1.5 },
		SebeArco = { Posts = { -0.5, 0.5 }, Extra = 1.6, Wide = 1.6, Top = 9, Bow = { 8.6, 12.4 } },
		PodaPombo = { Extra = 1.6, Wide = 1.6, Low = 5.9, Top = 10.5 }, PodaGato = { Extra = 1.6, Wide = 1.6, Low = 5.9, Top = 10.5 },
		PodaCapivara = { Extra = 1.6, Wide = 1.6, Low = 5.9, Top = 10.5 }, QuepePerdido = { Extra = 1.5, Wide = 1.4, Low = 6.3, Top = 8.6 },
		MadameEstatua = { Extra = 2, Wide = 2, Top = 10 },
	},
}

---------------------------------------------------------------------
-- O bilhete do PRÓXIMO PRÊMIO, dentro do MENU (as contas no Shared/NextRules, a tela em StarterPlayerScripts/NextPrize)
---------------------------------------------------------------------
Config.NextPrize = {
	Trip = 45, TripZone = 20, -- (s) uma volta: ir, roubar e levar para casa. A primeira zona e o que cada zona mais longe soma; depois de duas entregas vale a média dela
	TripMin = 20, TripMax = 150, Trips = 5, -- (s) o que conta como volta, e quantas das últimas entram na média
	Home = 25, -- (s) ir para casa: esvaziar o cofre, subir na esteira
	Escape = 1.5, Locked = 5, -- em voltas: despistar a polícia e trazer um item trancado (Lendário)
	Code = 75, -- (s) ir até a praça e abrir o porco-cofre da senha do dia
	Hold = 12, Nearer = 0.8, Less = 5, -- segura o mesmo prêmio pelo menos Hold s; depois só troca por um que saia em menos de Nearer do tempo dele e Less s antes
	Stay = 14, Rest = 90, -- (s) pronto e ninguém foi buscar: fica Stay, dá a vez e só volta depois de Rest
	Tick = 0.5, -- (s) de quanto em quanto tempo a conta é refeita
	Letters = 32, -- o maior texto que cabe no bilhete, em duas linhas
}
-- o bilhete dele, dentro do MENU (a largura e a altura são do Config.UI.Menu), em pixels de referência: Stub = o canhoto, e Icon = o desenho nele; Bite = o
-- furo do picote; Title, Text = o tamanho das letras (o texto cabe em duas linhas); Bar = a barra, e Take = o botão que entra no lugar dela quando está
-- pronto. Fill = a barra andando; Look = de quanto em quanto tempo ele se olha (s)
Config.UI.NextPrize = {
	Stub = 112, Icon = 108, Radius = 14, Bite = 22, Title = 23, Text = 27, Bar = 28, Take = 44, Paper = { "#FFFBEE", "#FFE9BC" }, Color = "#C2571A",
	Fill = 0.45, Look = 0.15,
}

---------------------------------------------------------------------
-- A VINGANÇA (as contas no Shared/RevengeRules; Game/Revenge manda; StarterPlayerScripts/RevengeFX desenha)
---------------------------------------------------------------------
-- Levaram dinheiro do cofre da pessoa? O ladrão fica marcado por Hours horas, e invadir ele de volta paga o normal mais Share, criado pelo jogo.
-- O extra viaja no malote (m.Revenge) e só entra na entrega em casa. Contra combinação de amigos: ele nunca passa do que o ladrão levou nem de
-- Minutes minutos da máquina de dinheiro dela; cada marcado paga uma vez a cada Hours horas, e são PerDay por dia (o dia de Brasília). Max =
-- quantos marcados ao mesmo tempo. Ninguém paga nada, e nada disto está à venda.
-- A CONTA (25/12, simulada, não medida com gente): contra alguém do mesmo tamanho (leva 40% do cofre dele, e metade a mais), uma vingança por hora de
-- jogo encurta o caminho até o fim em 0,6%, e as cinco do dia em duas horas, 1,4%; o pior caso, as cinco no teto dos 8 minutos, 2,9%. Mudou um
-- número? Refaça a conta (o teto da casa é 3%, somando tudo)
-- Stamps = o carimbo que fica no portão do ladrão, pela conta de vinganças da vida: a partir de At
Config.Revenge = {
	Hours = 24, Share = 0.5, Minutes = 8, PerDay = 5, Max = 5,
	Stamps = {
		{ Id = "Madeira", At = 1, Color = { 176, 112, 58 } },
		{ Id = "Ferro", At = 5, Color = { 150, 166, 188 } },
		{ Id = "Ouro", At = 15, Color = { 255, 200, 61 } },
		{ Id = "Fogo", At = 40, Color = { 255, 98, 28 } },
	},
	GateStay = 600, -- quanto o carimbo "DEVOLVIDO COM JUROS" fica no portão do ladrão, para todo mundo ver (s)
	Warn = 3, -- quem invadiu fica sabendo tantos segundos depois do roubo: o aviso do próprio roubo passa antes
	Event = "vinganca", -- Analytics: valor = o extra; campo: o carimbo
}
-- a cara dela (StarterPlayerScripts/RevengeFX, na tela; RevengeWorld, no portão e no malote). Só o que se vê: nada daqui muda prêmio nem regra.
-- Cores em {r, g, b} de 0 a 255
Config.RevengeLook = {
	Every = 0.25, -- (s) de quanto em quanto se olha quem é o marcado, o portão dele e os malotes
	-- o cartaz na tela, em px da tela de referência (1280 x 720): a madeira W x H, o papel (Paper: x, y, largura e altura nela) e o botão embaixo
	-- dele (Button: a altura). Depois da TV velha ele espera a tela ficar livre até Wait s; cai em Fall s, os pregos entram em Nails, fica Stay s
	-- parado e sai em Out s (com o dedo no botão, espera soltar até Hold s). Grace = um toque só fecha depois disto
	Card = {
		W = 500, H = 646, Paper = { 24, 20, 452, 512 }, Button = 88, DisplayOrder = 24, Tilt = -1.6,
		Tv = 0.35, Wait = 45, Fall = 0.26, Nails = { 0.3, 0.48 }, Stay = 2.4, Out = 0.24, Hold = 1.5, Grace = 0.45,
		Wood = { { 190, 132, 76 }, { 174, 117, 64 }, { 197, 141, 84 }, { 181, 124, 70 } }, Grain = { 122, 76, 40 },
		Sheet = { { 250, 236, 202 }, { 232, 206, 152 } }, Ink = { 84, 44, 26 }, Red = { 206, 42, 52 }, Pay = { 36, 134, 66 },
		Photo = { { 226, 194, 146 }, { 182, 138, 90 } },
	},
	-- o retrato: a cabeça e os ombros do boneco de verdade. Pose em graus; Top e Chest = a folga acima da cabeça e quanto de peito entra (em cabeças)
	Face = { Lens = 24, Top = 0.42, Chest = 1.15, Pose = { Neck = { -4, 9, 5 }, RightShoulder = { 8, 0, 10 }, LeftShoulder = { 8, 0, -10 } }, Tint = { 255, 236, 206 } },
	-- no portão do ladrão, no quadro da âncora dele (+Z = a rua): de qual lado e em que altura fica cada peça, pelo nível da cerca. O cartaz à
	-- direita de quem chega... e o carimbo à esquerda, os dois longe das folhas do portão, que abrem até 4,35 studs do meio. Nível 0 = sem cerca:
	-- uma estaca de madeira segura os dois
	Gate = {
		Far = 110, Near = 45, -- (studs) mais longe que Far não há peça; o retrato só existe a até Near
		Spots = {
			[0] = { X = 5.6, Y = 2.7, Z = 0.12 },
			[1] = { X = 5.6, Y = 2.15, Z = 0.42 },
			[2] = { X = 5.6, Y = 4.7, Z = 0.4 },
			[3] = { X = 5.5, Y = 4.9, Z = 0.97 },
		},
		Tilt = 3, Pane = { 2, 2.6, 0.27 }, -- a folha escrita: largura, altura e a que distância das costas da madeira
		SealTilt = -7, SealPane = { 1.72, 1.72, 0.16 }, SealY = 0.15, Stake = { 0.34, 4.6 },
	},
	-- o carimbo gigante batendo no malote: vem de From studs atrás em In s, para Hold s e vai embora em Out s. Card = o recado que fica colado
	-- (Cover = a largura dele, em parte da caixa do malote, que o saco inclinado não enche; Drop = studs abaixo do meio, na barriga do saco); Dark = quanto a tinta escurece para se ler
	Slam = { Far = 110, From = 4.6, In = 0.17, Hold = 0.15, Out = 0.3, Size = 1.15, Lift = 0.22, Wait = 2, Card = { 2.1, 1.1 }, CardTilt = 7, Cover = 0.6, Drop = 0.45, Dark = 0.7 },
	-- entrou na casa do marcado: estala os dedos (o clipe Estalo), com a pancada da música
	Enter = { Wait = 5, Cracks = { 0.36, 0.62 }, Hit = 0.86, Lens = 4, LensTime = 0.3 },
}
Config.Sounds.Juros = Config.Sounds.Hit_TacoMadeira -- a batida do carimbo no malote
Config.FX.Shake.Juros = 0.3
Config.UI.Delivery.RevengeH = 92 -- a tábua "VINGANÇA +$X" no pé do cartão da entrega

---------------------------------------------------------------------
-- A NOTA RÁPIDA (o cartãozinho de 5 estrelas: Shared/RateRules, Game/Feedback e StarterPlayerScripts/RateCard)
---------------------------------------------------------------------
-- Aparece uma vez na vida, depois de After segundos de jogo (somando as visitas) e logo depois de uma entrega boa; se a pessoa não ligar, volta só mais
-- uma, na próxima visita. A nota vai para o mesmo lugar da opinião. Sem prêmio por nota: a opinião tem de ser sincera.
-- Wait = a tela está ocupada: ele tenta por tantos segundos e deixa para a próxima entrega; Stay = some sozinho; Arm = o dedo que já estava ali não vota;
-- Lit = a nota acesa antes do "VALEU!"; Bye = quanto o "VALEU!" fica; Low = até esta nota ele pergunta o que falta, por More s; Hold = quanto o servidor
-- espera o texto antes de guardar só a nota.
-- Medidas em px da tela de referência: Star = o lado de cada estrela (no toque cresce até o tamanho do dedo), Head = a linha do título, Peek = quanto a
-- cabeça do ladrãozinho passa do papel, Face = o tamanho dela, Body = a folga do meio da tela (o boneco), no celular deitado
Config.UI.Rate = {
	After = 360, Wait = 25, Settle = 0.6, Tick = 0.25, Stay = 12, Arm = 0.5, Lit = 0.55, Bye = 1.3, Low = 3, More = 6, Hold = 300, UseRate = 4,
	Star = 58, Pad = 8, Head = 44, Peek = 22, Foot = 10, Face = 84, Gap = 8, Margin = 20, Body = 62,
	In = 0.42, Out = 0.24, Pop = 0.05,
}

-- A DELEGACIA DA AVENIDA (Shared/JailRules, Game/Jail e JailScene): derrubado pela POLÍCIA com o malote, a pessoa acorda numa cela e tem Seconds
-- para escapar num desafio de um botão só. Escapou: sai do bueiro com Share do malote (Clean a mais se não errou nenhuma vez); o resto tem o destino
-- de sempre. Falhou, desistiu ou saiu do jogo: o malote todo tem o destino de sempre. Tudo em segundos e studs; o servidor decide.
Config.Jail = {
	Seconds = 15,
	Share = 0.5, Clean = 0.1,
	Dark = 0.7, Enter = 1.4, -- o apagão na rua (o corpo caído ainda aparece); e a entrada na cela, com a grade descendo, antes de o relógio andar
	Leave = 2.8, Fail = 1.6, -- a cena da fuga e a de quem não conseguiu
	Fold = 5, -- a cela se desmonta tanto depois que a pessoa saiu
	Vanish = 6, -- saiu do bueiro: tanto tempo sem a polícia ver
	Out = 0.9, -- brotando do bueiro: parada, enquanto a tampa pula
	-- o lugar: longe da rua e do salão das casas, uma cela por pessoa, uma do lado da outra
	At = { 60, 640, -900 }, Apart = 80, Most = 7,
	-- as colheres, pelo número de fugas da vida: cada uma dá More segundos a mais
	Spoons = {
		{ Id = "Pau", Name = "JAIL_SPOON_PAU", Need = 0, More = 0 }, { Id = "Ferro", Name = "JAIL_SPOON_FERRO", Need = 5, More = 1 }, { Id = "Ouro", Name = "JAIL_SPOON_OURO", Need = 15, More = 2 }, { Id = "Diamante", Name = "JAIL_SPOON_DIAMANTE", Need = 40, More = 3 },
	},
	Kinds = { "Dig", "Saw", "Key" },
	-- os toques: Gap = o menor intervalo entre dois (12 por segundo); Ahead = a folga do relógio de quem joga; Behind = o quanto a rede pode atrasar
	Tap = { Gap = 1 / 12, Ahead = 0.2, Behind = 1.2 },
	Late = 0.7, -- acabou o tempo: espera tanto pelos toques que ainda estão no caminho
	-- COLHER: o anel fecha em volta do ladrilho em Close (de, até) segundos; vale tocar a até Window da hora em que ele encosta. Hits acertos.
	-- Rest = a folga depois do acerto (ou do anel que passou); Bend = quanto custa errar (a colher entorta)
	Dig = { Hits = 6, Close = { 1.1, 1.65 }, Window = 0.12, Rest = 0.28, Bend = 0.7 },
	-- SERROTE: cada toque serra 1/Cuts da barra e soma Up no barulho (vezes a sorte daquele dente, Grain), que desce Fall por segundo. Passou de 1:
	-- o Sargento resmunga e trava Lock segundos; o barulho volta de Back. Enquanto ele ronca alto (Snore: cada quanto, quanto dura), o toque soma só
	-- Muffle disso. Green = até onde o medidor é verde
	Saw = { Bars = 3, Cuts = 9, Up = 0.18, Grain = { 0.85, 1.2 }, Fall = 0.4, Lock = 1, Back = 0.95, Green = 0.68, Snore = { 2.6, 3.8 }, Loud = 1, Muffle = 0.5 },
	-- CHAVE: segurar enche a vara em Reach segundos. A orelha levanta Warn antes de o olho abrir; ele fica aberto Open (de, até) e volta a dormir por
	-- Sleep (de, até); First = o primeiro cochilo. Segurando com o olho aberto: perde Loss e tem de soltar e segurar de novo
	Key = { Reach = 7, Warn = 0.5, Open = { 0.7, 1 }, Sleep = { 1.35, 2.4 }, First = { 1.4, 2.2 }, Loss = 0.25, Grace = 0.06 },
	-- a PRIMEIRA prisão da vida: o que muda em cada desafio
	Easy = {
		Dig = { Window = 0.21, Close = { 1.2, 1.5 } },
		Saw = { Up = 0.115, Fall = 0.5, Back = 0.7 },
		Key = { Reach = 5, Warn = 0.9, Sleep = { 2.2, 3.2 }, Loss = 0.15 },
	},
	Rate = 40, -- recados do remoto Jail por segundo por jogador
	Event = "cadeia", -- no Analytics: o desafio e como acabou
}

---------------------------------------------------------------------
-- O DELEGADO ROBÔ (Shared/RoboRules e RoboPose; Game/Robo no servidor; RoboFight e RoboScene na tela): o chefão dos sábados. De meia em meia hora
-- ele toma o lugar de um carro-forte (uma em cada Turn saídas dele), cai do céu no meio da avenida, na boca da praça, e o servidor inteiro bate.
-- Tempos em segundos, distâncias em studs, ângulos em graus.
---------------------------------------------------------------------
Config.Robo = {
	Enabled = true, -- false = ele não existe e o carro-forte vem em todas as horas dele
	Test = false, -- true = vem em qualquer dia e hora (uma em cada Turn saídas). Só para teste e foto: NUNCA vai ligado
	Every = 600, Offset = 150, Turn = 3, -- o relógio é o do carro-forte (Config.Armored)
	Weekday = 2, From = 9, To = 23, -- só no sábado de Brasília (o resto de dias desde 1970 por 7: 2 é sábado), das 9h às 23h
	Counter = 60, Tremor = 10, -- no último minuto: o relógio do canto, e o chão treme de leve de tantos em tantos segundos
	At = { 118, 0 }, Radius = 34, Height = 24, Box = { 9.5, 7.5 }, -- o meio da arena (a pista, na boca da praça), o raio dela, a altura dele e a caixa onde se bate (largura e fundo)
	Lend = { "DelegadoRobo", "Rosquinha", "BuracoPe", "Rachadura" }, -- os modelos do Blender que só vão para as telas enquanto ele está para chegar ou na rua
	-- a entrada (a cena), o máximo de briga, a queda (até a cabeça ir embora) e a saída dele rindo. Tudo junto cabe em Out: no 430 do relógio a rua
	-- já está livre para a corrida (450)
	Enter = 4.5, Long = 215, Down = 16, Leave = 9, Out = 280,
	-- a vida: sozinho, batendo do jeito que gente de verdade bate (metade do tempo, e correndo para as costas na hora boa), uns 75 s; cada pessoa a
	-- mais soma PerPlayer. Conta quem bateu nos últimos Active
	Fight = { Base = 61, PerPlayer = 0.6, Active = 10 },
	Mad = { 0.6, 0.25 }, -- fica mais bravo abaixo de cada um: perde peça, a fumaça muda e os golpes vêm mais rápido
	Order = { "Stomp", "Donut", "Stomp", "Siren" }, -- os golpes, um de cada vez; First = o fôlego antes do primeiro, Rest = entre um e outro
	First = 1.2, Rest = { 1.6, 1.1, 0.7 },
	Calm = 2.5, -- quem acabou de levar um golpe fica este tempo sem levar outro
	Caught = { Stomp = 1.2, Donut = 1.2, Siren = 1 }, -- quanto tempo cada um segura a pessoa
	Grace = 0.7, -- a rede atrasa: quem está saindo da sombra, a até tanto da beira, já saiu
	-- PISADA: a sombra cresce em Warn (por braveza), pega Radius em volta do pé e joga a pessoa para trás (Push para fora, Lift para cima, studs/s). O pé
	-- fica preso Stuck: Open depois a portinha das costas está aberta e cada pancada ali vale Times; Free = puxa o pé e volta. Step = o passo que ele dá,
	-- sem sair de Roam do meio; Foot = onde o pé cai, no quadro dele { para o lado, para a frente }; Back = o ângulo das costas (para cada lado)
	Stomp = { Warn = { 1.7, 1.45, 1.25 }, Radius = 8.5, Push = 46, Lift = 34, Stuck = 3.5, Open = 0.35, Times = 3, Free = 0.8, Step = 11, Roam = 11, Foot = { 3.1, 4.6 }, Back = 80 },
	-- ROSQUINHA: três círculos (Radius), com Gap entre um e outro; elas caem uma a cada Next, rolam Run studs em Roll e deitam. Encostou (Touch),
	-- escorregou; pulou (o pé acima de High), passou. Parada, fica Lie s no chão e quem chega a Eat come: volta o fôlego
	Donut = { Warn = { 1.5, 1.35, 1.2 }, Count = 3, Radius = 4.6, Gap = 10, Next = 0.25, Roll = 2.6, Run = 17, Touch = 2.7, High = 2.2, Lie = 9, Eat = 3.8, Off = 8, Push = 26, Lift = 22 },
	-- SIRENE: o facho varre Arc graus em Sweep, com Half graus para cada lado; quem pulou (o pé acima de High) passa; colado nele (Near) não pega
	Siren = { Warn = { 1.5, 1.35, 1.2 }, Arc = 180, Sweep = { 4.4, 3.9, 3.4 }, Half = 4, High = 1.2, Near = 4 },
	-- as peças do MINI DELEGADO, na ordem em que vêm: uma por sábado vencido
	Parts = { "Sirene", "Distintivo", "Bigode", "Bateria", "Pezinho" },
	-- o prêmio, em minutos da máquina de dinheiro da pessoa: First na primeira vitória do sábado (com a peça), Again nas outras; se ele foi embora, a
	-- parte Lost. Nunca menos que Floor nem mais que Most vezes o caixa da loja grande da zona dela (por 8 minutos; os 4 minutos, metade). Part = quantos
	-- segundos de pancada fazem a pessoa receber; Crown = a coroa de quem mais bateu
	Prize = { First = 8, Again = 4, Lost = 0.5, Floor = 2, Most = 14, Part = 2.5, Crown = 60 },
	Event = "delegado_robo", EventPart = "delegado_peca", -- no Analytics: quantos bateram e se venceram; e a peça que saiu
}
-- Ele na tela (RoboModel, RoboFight e RoboScene). Sem o modelo enviado, aparece o de peças redondas (Shared/RoboBody), com as mesmas juntas
Config.Robo.Look = {
	Model = "DelegadoRobo", Donut = "Rosquinha", Hole = "BuracoPe", Crack = "Rachadura", Mini = "MiniDelegado", -- os nomes no Config.Models
	-- as juntas do MINI DELEGADO do Blender (JUNTAS_MINI do art/blender/Robo.py), no desenho dele, de 2,6 de altura; e as poses, em graus somados ao desenho
	MiniJoints = {
		Tronco = { At = { 0, 0.55, 0 } }, Cabeca = { Of = "Tronco", At = { 0, 1.2, 0 } }, Bigode = { Of = "Cabeca", At = { 0, 1.58, -0.78 } }, Sirene = { Of = "Cabeca", At = { 0, 2.34, 0.04 } },
		Distintivo = { Of = "Tronco", At = { 0, 0.88, -0.42 } }, Bateria = { Of = "Tronco", At = { 0, 0.88, 0.38 } }, Pezinho = { Of = "Tronco", At = { -0.3, 0.3, 0 } },
		OmbroE = { Of = "Tronco", At = { -0.44, 1.08, 0 } }, AntebracoE = { Of = "OmbroE", At = { -0.66, 0.74, 0 } }, OmbroD = { Of = "Tronco", At = { 0.44, 1.08, 0 } }, AntebracoD = { Of = "OmbroD", At = { 0.68, 0.74, 0 } },
	},
	MiniPoses = {
		Guard = { Cabeca = { 0, 6, 3 }, Bigode = { 0, 0, 3 }, OmbroE = { 10, 0, -6 }, OmbroD = { 6, 0, 4 }, AntebracoD = { -14, 0, 0 } },
		Salute = { Cabeca = { 3, 0, -9 }, Bigode = { 0, 0, 6 }, OmbroE = { 4, 0, -4 }, OmbroD = { 4.8, 11.2, 63.1 }, AntebracoD = { 59.7, -14, 69.3 } },
	},
	-- as juntas do modelo do Blender (art/blender/Robo.py, JUNTAS); só valem quando ele chega. O de peças redondas usa as do RoboBody
	Joints = {
		Quadril = { At = { 0, 8.3, 0.2 } }, Tronco = { Of = "Quadril", At = { 0, 10, 0.3 } }, Cabeca = { Of = "Tronco", At = { 0, 16.2, 0.1 } },
		Bigode = { Of = "Cabeca", At = { 0, 18.6, -6.2 } }, Sirene = { Of = "Cabeca", At = { 0, 22.7, 0.2 } },
		Portinha = { Of = "Tronco", At = { -2.05, 12.8, 4.3 } }, Bateria = { Of = "Tronco", At = { 0, 12.8, 2.9 } }, PortaSolta = { Of = "Quadril", At = { -3.6, 9.2, 0.3 } },
		OmbroE = { Of = "Tronco", At = { -7.1, 14.3, 0.2 } }, AntebracoE = { Of = "OmbroE", At = { -8.5, 10.5, 0.6 } }, Rosquinheira = { Of = "AntebracoE", At = { -8.9, 7.3, -0.9 } },
		OmbroD = { Of = "Tronco", At = { 7.1, 14.3, 0.2 } }, AntebracoD = { Of = "OmbroD", At = { 8.5, 10.5, 0.6 } }, Cassetete = { Of = "AntebracoD", At = { 8.8, 7.6, -1.4 } },
		CoxaE = { Of = "Quadril", At = { -2.7, 7.9, 0.2 } }, CanelaE = { Of = "CoxaE", At = { -3.1, 5.6, 0 } }, PeE = { Of = "CanelaE", At = { -3.4, 3.1, 0.3 } },
		CoxaD = { Of = "Quadril", At = { 2.7, 7.9, 0.2 } }, CanelaD = { Of = "CoxaD", At = { 3.1, 5.6, 0 } }, PeD = { Of = "CanelaD", At = { 3.4, 3.1, 0.3 } },
	},
	-- de onde saem a fumaça e a rosquinha no desenho do Blender (ESCAPE e BOCA do Robo.py; os da versão em blocos estão no RoboBody.Spots)
	Spots = { Pipes = { { -4.08, 18.24, 4.76 }, { 4.6, 18.12, 4.73 } }, Mouth = { -9.17, 5.7, -1.95 } },
	Siren = { Bright = 2.4, Range = 40 }, -- a luz que a sirene joga em volta: uma só, sem sombra, da cor da lâmpada acesa (com os gráficos leves não acende)
	-- e o braço dele na continência, em graus (POSES do Robo.py): o cotovelo e o poste nasceram noutra direção
	Salute = { OmbroD = { 9.3, 36.8, 88.3 }, AntebracoD = { 65.5, 4.4, 29.1 }, Cassetete = { -50, -30, -128.1 } },
	Road = 0.12, Mark = 0.21, High = 0.6, Curb = 23.1, -- o alto da pista; os avisos ficam em Mark, e em High quando passam da guia (|z| > Curb)
	Bump = { Name = "SpeedBump", X = 119.5, Reach = 12 }, -- a lombada do meio da arena: ele cai em cima e amassa (some enquanto ele está ali, só na tela)
	Manhole = { 144.3, -9 }, -- o bueiro por onde a cabeça vai embora
	Far = 280, FarStep = 0.12, Near = 170, -- além de Far, um passo a cada FarStep; os enfeites soltos, só até Near
	-- os avisos do chão: a beirada acesa e a sombra que cresce até enchê-la. Rim = a grossura da beirada
	Marks = {
		Rim = 0.55, Plate = { 66, 68, 82 }, Shade = { 18, 14, 34 },
		Stomp = { 255, 96, 40 }, Donut = { 255, 120, 184 }, Siren = { { 255, 60, 60 }, { 70, 130, 255 } },
		Fall = { From = 4, To = 10.5, Dark = 0.6, Rings = { 1, 0.8, 0.58 } }, -- a sombra de quem vem do céu: do raio From ao To, uma dentro da outra
	},
	Beam = { From = 5, Ghosts = 3, Step = 17, Beat = 3, Clear = 0.3, Ray = { 1.4, 5.5 } }, -- o facho no chão: sai a From dele; no aviso, Ghosts fantasmas mostram para onde ele vai
	Throw = { Up = 17, Spin = 9 }, -- a rosquinha no ar: a altura do arco e os giros
	Kick = { Tap = 1.6, Max = 5, Stiff = 150, Damp = 10 }, -- a mola do corpo a cada pancada (graus)
	Bar = { W = 330, H = 30, Caption = 26, Gap = 6, Order = 4, Reach = 95 }, -- a vida, pequena, no alto da tela: só até Reach do meio da arena
	Tremor = { Reach = 230, Power = 0.16, Time = 0.5, Pigeons = 110 }, -- até onde se sente, a força e até onde os pombos voam
	-- a fumaça do escapamento por braveza: Gap = de quanto em quanto tempo
	Smoke = {
		{ Gap = 0.9, Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 2, Life = 1.2, Speed = 4, Spread = 14, Size = { 0.7, 2.4 }, Alpha = 0.45, Color = { 214, 216, 226 }, Glow = 0, Rise = 6, Drag = 2 },
		{ Gap = 0.4, Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 3, Life = 1.3, Speed = 6, Spread = 20, Size = { 1, 3.4 }, Alpha = 0.35, Color = { 130, 130, 146 }, Glow = 0, Rise = 8, Drag = 2 },
		{ Gap = 0.22, Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 4, Life = 1.4, Speed = 8, Spread = 26, Size = { 1.2, 4.6 }, Alpha = 0.25, Color = { 60, 54, 70 }, Glow = 0, Rise = 10, Drag = 2 },
	},
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 26, Life = 1.1, Speed = 34, Spread = 180, Size = { 2.4, 7 }, Alpha = 0.3, Color = { 214, 202, 184 }, Glow = 0, Rise = 3, Drag = 4 },
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 14, Life = 0.5, Speed = 26, Spread = 60, Size = { 1.1, 0.2 }, Alpha = 0, Color = { 255, 224, 110 }, Glow = 1, Rise = -20, Drag = 1 },
	Crumbs = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 10, Life = 0.6, Speed = 10, Spread = 70, Size = { 0.5, 0.15 }, Alpha = 0, Color = { 255, 150, 196 }, Glow = 0.1, Rise = -30, Drag = 1 },
	-- cada som: o nome dele no Config.Sounds e, enquanto não tem ID, um que já existe em outro tom { nome, o que já existe, volume, tom }
	Sounds = {
		Rumble = { "RoboTremor", "Pistons", 0.5, 0.45 }, Fall = { "RoboCaindo", "Throw", 1, 0.45 }, Land = { "RoboPouso", "Pistons", 1, 0.5 }, Crash = { "RoboLata", "Glass_Break", 0.8, 0.6 },
		Warn = { "RoboPerna", "Throw", 0.8, 0.55 }, Stomp = { "RoboPisada", "Pistons", 1, 0.62 }, Open = { "RoboPortinha", "Gaveta", 0.9, 0.7 }, Pull = { "RoboPuxa", "Boing", 0.5, 0.55 },
		Shot = { "RoboCanhao", "Boing", 0.8, 1.25 }, Drop = { "RoboRosquinha", "Boing", 0.6, 0.7 }, Sweep = { "RoboSirene", "Whistle", 0.8, 0.7 }, Good = { "RoboChoque", "Hit_TacoAluminio", 0.8, 1.35 },
		Tap = { "RoboTapa", "Hit_TacoAluminio", 0.35, 0.8 }, Mad = { "RoboBravo", "Glass_Crack", 0.9, 0.7 }, Laugh = { "RoboRisada", "Whistle", 0.6, 0.5 }, Springs = { "RoboMolas", "Boing", 0.9, 0.5 },
		Down = { "RoboTombo", "Heist", 0.9, 0.7 }, Walk = { "RoboPezinhos", "Boing", 0.25, 1.9 }, Eat = { "RoboNhac", "Grab_Comum", 0.7, 1.2 }, Salute = { "RoboContinencia", "Hit_Chinelo", 0.8, 1.1 },
	},
	Warm = { Bright = 0.12, Beat = 11 }, -- a luz da rua piscando na entrada: quanto escurece e quantas vezes por segundo
	Lamps = { Reach = 44, Angle = 5, Time = 1.5, Beat = 9 }, -- os postes balançam quando ele cai (graus)
	-- as cenas, no quadro da arena (o meio da pista; +X é para longe da praça, de onde a câmera olha): { segundo, câmera x, y, z, olha x, y, z, lente }
	Scenes = {
		Enter = {
			{ 0, -31, 10.5, 15, 0, 0, 0, 48 }, { 0.42, -30.6, 9.4, 14.6, 0, 1, 0, 47 }, { 0.95, -29, 3.4, 12.6, 0, 48, 0, 66 }, { 1.45, -29, 3, 12.4, 0, 30, 0, 66 }, { 1.72, -29.5, 3.2, 12.6, 0, 9.5, 0, 66 }, { 2.3, -29, 3.4, 12, 0, 10.5, 0, 60 },
			{ 3.2, -25, 4.4, 9.4, 0, 14.2, 0, 56 }, { 3.7, -21.5, 6.6, 7.6, 0, 16.6, 0, 52 }, { 4.5, -20.6, 7, 7, 0, 16.8, 0, 52 },
		},
		Down = {
			{ 0, -30, 7, 15, 0, 12, 0, 60 }, { 0.8, -25, 9, 15, 0, 15, 0, 54 }, { 1.6, -20, 11, 18, 2, 15, 0, 54 }, { 2.75, -14, 9, 25, 10, 5, 0, 60 }, { 3.3, -9, 9, 25, 14, 5, -1, 58 },
		},
		-- depois do corte (em Cut): a cabeça vem andando de frente para a câmera; a mira é a própria cabeça, HeadUp acima
		Head = { { 3.3, 47, 4.6, -15.5, 0, 0, 0, 48 }, { 5.4, 45.5, 4, -17, 0, 0, 0, 44 } },
		Cut = 3.3, HeadUp = 1.4, Chase = 0.72, -- Chase: na entrada, quanto da subida até ele a câmera olha (1 = bem no meio dele)
		EnterTime = 4.5, DownTime = 5.4, Late = 1.4, -- quem chega mais que Late depois do começo vê da rua mesmo
		Title = { From = 2.5, To = 4.35, Y = 0.74 }, -- o letreiro da entrada; Y = a altura na tela (embaixo, para não tapar a cara dele na continência)
		Reach = 120, -- só para quem está a até Reach dele
	},
	Card = { W = 520, H = 250, Hold = 7, Order = 12, Slot = 76, Gap = 12 },
	-- no salão da casa, à direita de quem entra: o MINI DELEGADO (ou, enquanto faltam peças, o espantalho com as que já vieram). Turn = para onde olha
	-- (graus); High = a altura dele (o desenho tem Drawn: a base e o espantalho crescem junto); quem chega a até Near ganha a continência, por Salute
	-- segundos, e outra só depois de Again
	Home = { X = 6.6, Z = -3.6, Turn = 128, Drawn = 2.6, High = 3.2, Salute = 2.4, Near = 13, Again = 10, Sign = { 0, 0.34, -1.3, 1.9, 0.5 } },
}
Config.FX.Shake.RoboCaught, Config.FX.Shake.RoboAte = 0, 0 -- a tremida destes é a da briga (RoboFight)
for _, sound in Config.Robo.Look.Sounds do
	Config.Sounds[sound[1]] = "" -- ainda sem ID: toca o que já existe, em outro tom
end

---------------------------------------------------------------------
-- A SENHA DO DIA: o BARÃO TOUCINHO, o porco-cofre da praça (as contas no Shared/CodeRules; Game/DailyCode manda; na tela, CodeGame decide, CodeScreen
-- desenha e CodePig mexe o porco). A mesma senha para o mundo inteiro, seis tentativas por dia, e quem abre vários dias ganha mais.
---------------------------------------------------------------------
Config.DailyCode = {
	-- os oito desenhos, na ordem das teclas. O save guarda os palpites de hoje pelo número daqui: nunca troque a ordem nem passe de nove
	Signs = { "Coxinha", "Pastel", "Pombo", "Diamante", "Chave", "Colher", "Mascara", "Nota" },
	Slots = 4, Tries = 6, -- quatro janelas na barriga, sem desenho repetido
	-- From = desde que dia (CodeRules.Day; 20815 = 28/12/2026) a senha sai de uma conta da data (CodeRules.OfDay): a mesma em todo servidor, até sem
	-- DataStore, e a que o robô do Discord oficial calcula (dono, 27/12). Outra gravada por engano no DataStore não vale. O código do jogo é público, então
	-- quem souber ler descobre as dos dias que vêm; nil = o sorteio secreto de antes. Formula = { vezes, mais, primo }: com o robô do Discord usando, nunca mude
	From = 20815 :: number?, Formula = { 7919, 5413, 1000003 },
	-- a senha que vale mora num DataStore só dela, uma chave por dia: o primeiro servidor grava, os outros leem. Nunca mude o nome.
	-- Again = os intervalos entre as tentativas de ler (s); acabaram, este servidor segue sozinho e o dia só conta para o mundo quando a rede voltar.
	-- Flush = de quanto em quanto tempo ele soma no placar do mundo quantos abriram aqui (s)
	Store = "SenhaDoDia_v1", Again = { 2, 5, 10 }, Flush = 180,
	-- o prêmio de quem abre na 1ª, 2ª ... 6ª, em minutos da máquina de dinheiro da pessoa; Lose = o consolo de quem não abriu; Floor = o piso de cada
	-- minuto, em caixas da loja grande da zona da arma dela (vale para quem já tem a arma e ainda não tem a máquina)
	Minutes = { 12, 12, 10, 8, 6, 5 }, Lose = 1, Floor = 0.25,
	-- os COFRES ABERTOS somam para sempre (faltar um dia não zera nada): em cada marco, estes minutos a mais, e em três deles um porquinho no salão da casa
	Marks = {
		{ At = 3, Minutes = 5 }, { At = 7, Minutes = 10, Pig = "Bronze" }, { At = 15, Minutes = 20 }, { At = 30, Minutes = 40, Pig = "Prata" },
		{ At = 60, Minutes = 60, Pig = "Ouro" },
	} :: { { At: number, Minutes: number, Pig: string? } },
	Fast = 3, -- quem abre em até tantas aparece num aviso curto para o servidor
	Hold = 0.3, PromptDistance = 9, PromptUp = 1.5, PromptAhead = 3.4, Rate = 4, -- segurar o botão (s), de quantos studs ele aparece, onde (altura e à frente), e pedidos por segundo por jogador
	Tick = 5, -- de quanto em quanto tempo o servidor olha se o dia virou (s)
	Event = "senha_do_dia", -- no Analytics: em qual tentativa abriu (0 = não abriu)
	-- a cena, em segundos: Flip = cada janela vira; Read = a pausa para ler as cores; Laugh = ele ri de quem errou; Gulp = engole seco (foi quase);
	-- Sneeze = o espirro inteiro, Atchim = em que ponto dele as moedas saem, e Hat = quanto a cartola fica no ar. O servidor já respondeu: é só mostrar
	Scene = { Flip = 0.18, Read = 0.3, Laugh = 0.9, Gulp = 0.9, Sneeze = 3, Atchim = 1.55, Hat = 1.1 },
	-- a câmera na barriga dele, em studs no quadro do porco: de que altura até que altura ele tem de aparecer (Low, High), meia largura (Side), de onde
	-- se mede a distância (Front = o plano das janelas) e a lente. Que parte da altura da tela é dele, do alto (Roof) até onde começam as teclas
	-- (Floor): Wide deitada, Tall em pé; e no cartão do dia, Card (no pedaço livre da esquerda) e TallCard. Side = a metade da largura dele, com folga;
	-- Least = o mais baixo que a câmera desce; Far = o mais longe que ela vai (depois disso é o meio da praça). Tempos em segundos.
	-- Push = o tranco do espirro: a câmera recua, sobe e olha para baixo (graus), e aparece a chuva de moedas. Behind = o que mora atrás dele e
	-- nasceria do chapéu (o poste do jardim): some só na tela de quem está jogando; meia largura e de onde até onde, para trás. Close = com o cartão
	-- aberto, a moeda a menos disto da câmera também some
	View = {
		Low = 1.7, High = 6.95, Side = 2.7, Front = -1.95, Lens = 46, Least = 2.2, Far = 20, Blend = 0.5, Out = 0.45, Turn = 0.6,
		Wide = { Roof = 0.02, Floor = 0.635 }, Tall = { Roof = 0.33, Floor = 0.66 }, Card = { Roof = 0.06, Floor = 0.86 }, TallCard = { Roof = 0.07, Floor = 0.4 },
		Push = { Back = 7.5, Up = 3.4, Tilt = 11, Time = 0.45 }, Behind = { Wide = 2.5, From = 2.7, To = 9 }, Close = 7,
	},
	-- a tela (CodeScreen), na referência de 1280 x 720: a tecla, a vaga, o vão, o quadradinho dos palpites, a coluna da direita, os botões, a folga da
	-- beirada e o cartão do dia. Note = quanto o recado fica (s); Wait = quanto espera a resposta do servidor (s); Word = a letra do ATCHIM; Robbed = estão
	-- roubando a casa da pessoa: quanto o cartão que acabou de abrir fica antes de a tela sair da frente do alarme (s)
	UI = {
		DisplayOrder = 26, Key = 106, Slot = 98, Gap = 12, Small = 46, Side = 256, Erase = 158, Try = 206, Edge = 14, Card = { 780, 590 }, Note = 2.4, Wait = 8, Word = 74,
		Robbed = 2,
	},
	-- o sopro do espirro (FX.Puff)
	Puff = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 26, Life = 0.7, Speed = 26, Spread = 34, Size = { 0.5, 2.6 }, Alpha = 0.25, Color = { 240, 246, 255 }, Glow = 0.2, Rise = 1, Drag = 4 },
	-- onde ele mora: o ângulo na praça (0 = a avenida, 90 = o disco de nascer; os caminhos das bases vão de 90 a 270, de 30 em 30) e o raio, de frente para o
	-- meio. É o lugar de um banco da roda (os bancos: 45, 105, 135, 165, 195, 225 e 255, raio 36,2), e o daquele ângulo sai. Quem lê é o montador do mapa
	-- (builder/porco.py): mudou aqui, monte o lugar de novo. Em 45 e 105 ele tampa os painéis do ranking de quem vem das bases
	Place = { Angle = 135, Radius = 36.2 },
	-- as janelas na barriga dele: o meio de cada uma, da esquerda para a direita de quem olha (o builder/porco.py, WINDOWS)
	Windows = { 1.5375, 0.5125, -0.5125, -1.5375 },
	-- o porco parado na praça (CodePig): de quanto em quanto tempo pisca (s), de que distância da câmera, e as medidas das janelas. Foot = o que é
	-- "Corpo" e fica abaixo disto é o pedestal: não balança com ele. A janela é redonda no porco de peças e quase quadrada no do Blender (Model)
	Life = { Every = { 2.2, 4.6 }, Near = 90, Window = 0.88, Round = 0.5, Model = { Window = 0.9, Round = 0.16 }, WindowY = 3, Foot = 1 },
	-- as cores: a plaquinha sem resposta, a cinza, a amarela e a verde, o vidro da janela e o "?"; e as bochechas e a gota de suor, no quadro do porco
	Look = {
		Tile = { 255, 248, 230 }, Marks = { { 150, 158, 184 }, { 255, 200, 46 }, { 74, 204, 98 } }, Glass = { 39, 52, 107 }, Ask = { 255, 214, 92 },
		Cheek = { At = { 1.3, 4.36, -1.5 }, Size = { 1.7, 1.55, 1.5 }, Color = { 255, 176, 194 } },
		Sweat = { At = { 1.24, 5.6, -1.42 }, Fall = 0.75, Size = { 0.34, 0.52, 0.28 }, Color = { 120, 205, 255 } },
	},
	-- as moedas no chão (Game/NoteRain): Coins = quantas quem abriu ganha; Gold = as douradas, só quando ganhou um marco (o dinheiro dele); Lost = as de
	-- quem não abriu; Seconds = quanto ficam no chão (o que ela não pegar vai para a carteira do mesmo jeito). Onde caem, em studs: em volta de um
	-- ponto Ahead à frente do porco, de Inner a Outer, a Gap uma da outra, nunca a menos de Clear dele nem em cima de nada mais alto que Flat. From = o focinho
	Rain = {
		Coins = 18, Gold = 5, Lost = 4, Seconds = 25, From = { 0, 4.6, -2.9 }, Delay = 0, LostDelay = 0,
		Ahead = 9, Inner = 1, Outer = 10.5, Gap = 2.5, Clear = 4.4, Flat = 0.9,
	},
	-- a cor de cada porquinho do salão (HomeLayout.Pigs), e a da sombra dos que ainda faltam
	Pigs = { Bronze = { 190, 112, 52 }, Prata = { 205, 215, 232 }, Ouro = { 255, 198, 52 }, Shadow = { 38, 44, 74 } },
	-- a moeda do porquinho, que cai no chão (a cara dela: um disco gordo com o focinho em relevo); a dos marcos é cor-de-rosa
	Coin = {
		Size = 1.9,
		Gold = { Rim = { 255, 186, 40 }, Face = { 255, 222, 96 }, Dark = { 196, 118, 20 } },
		Pink = { Rim = { 255, 120, 168 }, Face = { 255, 190, 214 }, Dark = { 176, 52, 104 } },
	},
}
-- O DISCORD OFICIAL (Game/DiscordInfo): a cada virada do dia, o recado que o robô de lá lê pela Open Cloud (a senha do dia e a próxima vinda do Delegado
-- Robô). O jogo só grava: nunca decide nada com o que está lá.
Config.Discord = {
	Enabled = true,
	Store = "DiscordInfo", Key = "hoje", -- o DataStore e a chave que o robô lê: nunca mude os nomes
	Names = { "Coxinha", "Pastel", "Pombo", "Diamante", "Chave", "Colher", "Máscara", "Nota" }, -- como se escreve cada desenho da senha, na ordem do Config.DailyCode.Signs
	Again = 120, -- de quanto em quanto tempo confere se falta gravar (a rede falhou, ou o Delegado já veio e a próxima vinda é outra), em segundos
}
do -- quando as moedas saem do focinho, contando da resposta do servidor: as quatro janelas viram, ela lê, e ele espirra (ou ri)
	local S, R = Config.DailyCode.Scene, Config.DailyCode.Rain
	R.Delay = Config.DailyCode.Slots * S.Flip + S.Read + S.Atchim
	R.LostDelay = Config.DailyCode.Slots * S.Flip + S.Read + S.Laugh
end

-- O CARTÃO DO LADRÃO (Shared/CardRules, Game/Cards, CardFX, CardPanel e CardArt; a plaquinha é do builder/cartao.py): quem roubou por último deixa a
-- marca na plaquinha da porta, para todo mundo ver. Todas as portas de uma zona = DONO DA ZONA; todas as da rua = DONO DA AVENIDA. Os prêmios são em minutos
-- da máquina de dinheiro da pessoa, uma vez por dia (o de Brasília, o mesmo das missões).
Config.Card = {
	-- os 12 desenhos grátis, na ordem da tela. Goal = o feito; e de onde sai a conta: Count = um contador pequeno (Mark.Counts no save); Shop = já
	-- roubou este golpe; From = o que o save já guarda: "Race" (acabou uma corrida), "Legend" (um item lendário na estante), "Robs" (todos os roubos)
	Styles = {
		{ Id = "Pombo", Goal = 0 },
		{ Id = "Coxinha", Goal = 10, Count = "Pastelaria" },
		{ Id = "Capivara", Goal = 1, From = "Race" },
		{ Id = "Raio", Goal = 1, Count = "Hacker" },
		{ Id = "Coroa", Goal = 1, From = "Legend" },
		{ Id = "Fantasma", Goal = 10, Count = "Fuga" },
		{ Id = "Porco", Goal = 1, Shop = "Cofrao" },
		{ Id = "Sol", Goal = 1, Shop = "MuseuSol" },
		{ Id = "Tatu", Goal = 5, Count = "Bueiro" },
		{ Id = "Gato", Goal = 25, Count = "Noite" },
		{ Id = "Fogo", Goal = 100, From = "Robs" },
		{ Id = "Diamante", Goal = 1, Count = "Avenida" },
	} :: { { Id: string, Goal: number, Count: string?, Shop: string?, From: string? } },
	Paid = {}, -- desenho pago: VAZIA de propósito. A venda não existe e nenhum botão a mostra; só o dono do jogo decide
	-- Minutes = os minutos da máquina; Floor = o piso, em caixas da loja grande da zona (a avenida e a zona do Banco usam a mais cara); Cap = o teto, em
	-- dinheiro (acima do que a máquina de hoje paga no nível mais alto: só segura uma máquina futura)
	Prize = { Zone = { Minutes = 2, Floor = 0.5, Cap = 100000 }, Avenue = { Minutes = 15, Floor = 1, Cap = 600000 } },
	-- o arremesso, junto da saída: Time = o voo (s); Out = quanto para fora da plaquinha a pessoa já tem de estar; Reach = de até onde o cartão voa
	-- (studs), mais longe ele só aparece; Far = longe assim, por qualquer lado, já saiu; Wait = o cartão espera a saída por até tantos s
	Throw = { Time = 0.7, Out = 1, Reach = 32, Far = 110, Wait = 300, Tick = 0.15 },
	Covered = 60, -- "cobriram a sua marca": no máximo um aviso a cada tantos s
	Check = 2, -- (s) de quanto em quanto tempo o servidor confere se um desenho ficou pronto
	Rate = 3, -- trocas de desenho por segundo por jogador
	Events = { Zone = "dono_da_zona", Avenue = "dono_da_avenida", Style = "cartao_novo" }, -- Analytics
	-- a plaquinha (a peça PlacaCartao): a madeira, W x H x D, e a face lisa do cartão (Face; a mesma proporção do desenho, 512 x 352)
	Board = { W = 2.6, H = 1.9, D = 0.3, Face = { 2.06, 1.416 } },
	-- a mesma plaquinha em blocos redondos, que cada tela monta enquanto o modelo não vem: { forma, meio, tamanho, giro em Z, cor }, no quadro dela (o
	-- meio das costas é o zero e a frente é o -Z). Disc = um cilindro deitado, de frente para a rua. A tábua de cima, a de baixo e o prego torto
	Blocks = {
		{ "Block", { 0, 0.475, -0.14 }, { 1.7, 0.93, 0.28 }, 0, { 178, 118, 66 } },
		{ "Disc", { -0.85, 0.475, -0.14 }, { 0.93, 0.93, 0.28 }, 0, { 178, 118, 66 } },
		{ "Disc", { 0.85, 0.475, -0.14 }, { 0.93, 0.93, 0.28 }, 0, { 178, 118, 66 } },
		{ "Block", { 0.02, -0.475, -0.12 }, { 1.74, 0.93, 0.24 }, 0, { 154, 98, 54 } },
		{ "Disc", { -0.85, -0.475, -0.12 }, { 0.93, 0.93, 0.24 }, 0, { 154, 98, 54 } },
		{ "Disc", { 0.89, -0.475, -0.12 }, { 0.93, 0.93, 0.24 }, 0, { 154, 98, 54 } },
		{ "Block", { 0.05, 0.98, -0.34 }, { 0.09, 0.34, 0.09 }, 24, { 120, 124, 134 } },
		{ "Disc", { -0.03, 1.15, -0.34 }, { 0.3, 0.3, 0.1 }, 24, { 168, 172, 182 } },
	} :: { any },
	Nail = { 0, 0.98 }, -- o prego (x, y): é nele que a plaquinha balança
	-- na tela de cada um (StarterPlayerScripts/CardFX): Near e Low = a plaquinha existe a até tantos studs da câmera (Low nos gráficos leves), e Read =
	-- até onde o cartão dela se lê; Tick = de quanto em quanto tempo olha (s); Light = quanto a luz da rua manda no cartão (0 = sempre claro);
	-- Prompt = a que distância sai o botão. No arremesso: Hand = o tempo na mão (s), Arc = a altura do voo (de, até), Spin = as voltas, Trail = o
	-- risco de luz (s), Swing = o balanço no prego (graus, vezes por segundo, s). Life e NoticeMax = os avisos (s e a largura, em px da referência)
	Look = { Near = 160, Low = 90, Read = 110, Tick = 0.5, Light = 0.3, Prompt = 6, Hand = 0.14, Arc = { 0.6, 2.4 }, Spin = 2.5, Trail = 0.16, Swing = { 8, 1.9, 1.2 }, Life = 4.5, NoticeMax = 640 },
	Sounds = { Throw = { "Throw", 0.5, 1.4 }, Stick = { "Hit_TacoMadeira", 0.55, 1.7 } } :: { [string]: { any } }, -- som, volume e velocidade: os que o jogo já tem
	Puff = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 7, Life = 0.4, Speed = 5, Spread = 80, Size = { 0.3, 1.1 }, Alpha = 0.35, Color = { 238, 222, 196 }, Glow = 0.1, Rise = 1, Drag = 4 }, -- a poeirinha do "tac"
	-- a tela MEU CARTÃO (StarterPlayerScripts/CardPanel), em pixels da referência: a mesa com o cartão grande (Big), o feito, a conta com as bolinhas (Dot;
	-- em pé, DotTall; com mais lojas elas diminuem, até DotMin, para caber em Rows fileiras) e o botão do próximo prêmio (Strip); e os 12, em Cols
	-- colunas. Com o aparelho deitado a mesa é a coluna da esquerda, de Left de largura; em pé ela fica em cima, com TallTop de altura e o cartão do
	-- tamanho BigTall. Coins = as moedas largadas do lado do cartão (-1 = à esquerda; quanto da folga dali; a altura, de -0,5 a 0,5 dele; o tamanho).
	-- Flip = a virada do cartão grande (s); Tick = de quanto em quanto tempo olha as portas (s)
	Panel = {
		Left = 408, Big = { 298, 205 }, BigTall = { 336, 231 }, Dot = 40, DotTall = 44, DotMin = 28, Rows = 2, Strip = 98, Cols = 4, Gap = 10, TallTop = 586, Name = 26, Bar = 34, Flip = 0.5, Tick = 0.5, CardStep = 0.025,
		Coins = { { -1, 0.6, 0.4, 40 }, { -1, 0.46, 0.24, 32 }, { 1, 0.5, -0.4, 38 } },
	},
	-- o lugar de cada uma, visto da rua: quanto para a ESQUERDA do meio da porta, a altura do meio dela, quanto as costas saem da linha da frente
	-- (Front, a distância até o meio da rua; no Banco, a soleira) e, se precisar, o giro para o lado da porta (graus) e o tamanho (1 = inteiro).
	-- Medido com raios na fachada de verdade, uma a uma: nenhuma tapa vitrine, letreiro, alarme ou a placa FECHADA (tests/test_cartao.py)
	Front = { Shops = 35, SmallShops = 39, BigHeists = 43 } :: { [string]: number },
	Doors = {
		Pastelaria = { 12.3, 6.7, 0.05 },
		Quiosque = { 9.55, 4.4, 0.8 },
		Posto = { 12.4, 4.6, 0.05 },
		Eletronicos = { 12, 4.6, 0.05 },
		Joalheria = { 10.8, 5, 4.05 },
		Padaria = { 6.1, 4.8, 0.95, 0, 0.86 },
		Sorveteria = { 6.1, 4.8, 0.95, 0, 0.86 },
		Brinquedos = { 6.1, 4.8, 0.95, 0, 0.86 },
		Arcade = { -6.1, 4.8, 1.06, 0, 0.86 },
		Relojoaria = { 6.1, 4.8, 1.06, 0, 0.86 },
		MuseuSol = { 6.6, 4.7, 1.72 },
		Cofrao = { 12.95, 4.9, 7, 28 },
		PetShop = { 6.1, 4.8, 1.06, 0, 0.86 },
		Surf = { -6.1, 4.8, 1.06, 0, 0.86 },
		Fosseis = { 6.1, 4.8, 1.06, 0, 0.86 },
		Tenis = { -6.1, 4.8, 1.06, 0, 0.86 },
		Antiquario = { -6.1, 4.8, 1.06, 0, 0.86 },
		Cambio = { -6.1, 4.8, 1.06, 0, 0.86 },
	} :: { [string]: { number } },
}

---------------------------------------------------------------------
-- QUADRILHAS (Shared/GangRules, Game/Gangs, StarterPlayerScripts/GangPanel, GangBadge, GangMarks e GangFX)
---------------------------------------------------------------------
-- Até Size amigos somam pontos a semana inteira para abrir o baú da quadrilha, e as melhores aparecem no painel da praça. O nome é a junção de duas
-- palavras prontas (nunca texto livre: é jogo de criança): First[i] .. Second[i], os textos em GANG_A_<id> e GANG_B_<id>. Os ids destas listas ficam
-- gravados na ficha de cada bando: acrescente à vontade, nunca tire nem troque um.
-- PONTOS por entrega, iguais para rico e pobre: a zona da loja (1 a Zones), ou o número do golpe (Points; Big = o ShopId ou o Kind do malote).
-- BAÚ: Points = os pontos do bando na semana; Minutes = o prêmio de cada pessoa, em minutos da máquina de dinheiro dela; Floor = o piso, em caixas
-- da loja grande da zona da arma dela (a mesma conta das malas). O teto é a máquina no último nível. MinPoints = os pontos da própria pessoa na
-- semana para ganhar do baú; Near = faltando até tantos pontos, o avisinho.
-- A CONTA (25/12, simulador de horas, não medida com gente) está no relatório da frente: mudou um número, refaça
Config.Gang = {
	Store = "Quadrilhas_v1", -- DataStore, uma chave por bando: nunca mude o nome depois de publicar
	WeekPrefix = "QuadrilhasSemana_v1_", -- mais a chave da semana: um OrderedDataStore por semana
	Size = 6,
	MinDelivered = 3, -- monta um bando quem já fez tantas entregas na vida
	First = { "Bonde", "Turma", "Primos", "Sindicato", "Firma", "Galera", "Clube", "Liga", "Confraria", "Time", "Trupe", "Esquadrao", "Irmandade", "Cla" },
	Second = {
		"Pastel", "Capivara", "Bueiro", "Madrugada", "Caramelo", "Coxinha", "Chinelo", "Pombo", "Gambiarra", "Fundao", "Boleto", "Pantufa", "Bigode", "Pacoca",
		"Tatu", "Troco", "Soneca", "Carnaval",
	},
	Emblems = { "Pombo", "Capivara", "Tatu", "Gato", "Coxinha", "Mascara", "Chave", "Raio", "Colher", "Porco", "Coroa", "Caveira" },
	Colors = { "#FF4B3E", "#FF8A1F", "#FFC21A", "#35B85A", "#1FA2FF", "#7A5CFF", "#FF5FA8", "#39415F" },
	Points = { Museum = 6, Bank = 10, Armored = 5, Invasion = 3, Revenge = 4, Jail = 2, Robot = 10 } :: { [string]: number },
	Zones = 5,
	Big = { MuseuSol = "Museum", Cofrao = "Bank" } :: { [string]: string },
	Chest = {
		{ Points = 25, Minutes = 3, Floor = 1 }, { Points = 70, Minutes = 5, Floor = 1.4 }, { Points = 150, Minutes = 8, Floor = 2 },
		{ Points = 280, Minutes = 12, Floor = 2.6 }, { Points = 450, Minutes = 20, Floor = 4 },
	},
	MinPoints = 5, Near = 5,
	InviteEvery = 30, InviteLife = 60, -- (s) um convite por pessoa a cada tanto; e até quando ele vale
	Tick = 5, WriteEvery = 60, ReadEvery = 150, -- (s) o laço; gravar os pontos (e reler o bando); reler o placar da semana
	Grace = 75, -- (s) depois da virada, até a última máquina ter gravado a semana que acabou
	Top = 10,
	Flip = 12, -- s de cada página do painel da semana, na praça (RankingBoards)
	-- a bandeira no pilar do portão da base (GangMarks), em studs: Gate = o vão do portão; Top = o alto do pano; Wave = { altura, aperto, pressa } da
	-- onda; Move = até onde o pano se mexe; Far e PatchFar = até onde se vê o emblema dela e o do malote
	Flag = { Gate = 8, Pole = 10.4, Top = 10, Cloth = { 4.6, 3.1 }, Strips = 10, Badge = 2.5, Wave = { 0.2, 1.25, 3 }, Move = 120, Far = 260, PatchFar = 110 },
	-- as duas cenas (GangFX, contas no Shared/GangActs): quantas moedas voam do baú e quantos bonecos no toque, e com gráficos baixos; Wait = até quando a
	-- cena espera a tela ficar livre (s; depois vira aviso); Card, a altura do quadrinho e a largura dele por quantidade de gente; Stage = o palco do baú
	Fx = { Coins = 16, LowCoins = 6, Bodies = 6, LowBodies = 3, Wait = 25, Still = 2.4, DisplayOrder = 19, Card = { H = 330, W = { 380, 460, 520, 580, 640, 680 } }, Stage = { 640, 560 } },
	Rate = 4, -- pedidos por segundo por jogador
	Event = { New = "quadrilha_criada", Join = "quadrilha_entrou", Chest = "quadrilha_bau" }, -- Analytics (o valor do baú é o nível)
}
-- as medidas da tela dela (GangPanel), em pixels de referência (Tall = com o celular em pé). A mesa redonda: Den = a largura do cartão dela; Ring = a
-- distância dos lugares até o meio, para o lado e para cima; Seat = { largura, altura } de um lugar, com a foto Face. Montar: Left = a cena da bandeira;
-- Row = cada palavra do nome; Dots = as cores; os emblemas ficam com o que sobra. Foot = o botão do pé
Config.UI.Gang = {
	Den = 604, DenTall = 536, Table = 336, Emblem = 174, Ring = { 206, 196 }, RingTall = { 220, 194 }, Seat = { 186, 144 }, Face = 88, Name = 50, Place = 42,
	Left = 320, LeftTall = 306, Row = 72, RowTall = 88, Dots = 64, DotsTall = 74, Gap = 10, Foot = 86,
	Card = { W = 440, H = 176, Button = 66, Life = 30 }, -- o cartãozinho de convite (Life: quanto fica na tela, em s)
}

-- Entrar no Ferro-Velho (StarterPlayerScripts/JunkScene; as contas no Shared/JunkSceneRules) e o gambá que vende lá. É só enfeite, na tela de quem apertou:
-- quem decide a compra continua sendo o servidor. Os tempos da cena e os sons estão no JunkSceneRules (Times e Beats).
Config.JunkShop = {
	Near = 36, Far = 70, -- (studs do balcão) perto, a loja por dentro já fica montada, fora do mundo; longe, desmonta
	Up = 380, -- ela é montada bem acima do próprio ônibus: a câmera vai e volta sem tirar nem pôr nada do mapa
	Walk = 6, -- saiu andando mais que isto (studs) durante a cena: ela acaba na hora
	-- no mapa: até Range studs ele olha e respira; a até Hello do balcão, acena. Os limites do pescoço, em graus, e a pressa
	Vendor = { Range = 30, Hello = 11, Turn = 62, Up = 26, Down = 22, Rate = 5 },
	-- no canto do painel, em pixels de referência: Free = o vão que precisa ter do lado; Lap = quanto encosta na borda; Share = da altura do painel;
	-- Ratio = largura / altura; Foot = o pé dele, acima do pé do painel; MinPx = menor que isto na tela não vale a pena
	Corner = { Free = 96, Lap = 12, Share = 0.56, Ratio = 0.8, Foot = 4, MinPx = 110, LowFps = 12 },
	-- a luz lá dentro: o escuro e o aceso das lâmpadas, o ar e as duas lâmpadas de verdade (com gráficos leves, nenhuma)
	Light = { Dark = 0x2B2333, Warm = 0x9C8878, Air = 0x2A1E1C, Tint = 0xFFF4E6, Lamp = 0xFFD9A0, Power = 1.5, Range = 21, Glare = 0xFFE9C4 },
	-- a fumacinha da porta e a poeira de quando ele pula (FX.Puff)
	Puff = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 6, Life = 0.55, Speed = 6, Spread = 26, Size = { 0.4, 1.5 }, Alpha = 0.5, Color = { 244, 236, 222 }, Glow = 0.1, Rise = 1, Drag = 4 },
	Gate = { -4.4, 1.5 }, -- o eixo da catraca na loja por dentro (x, z)
	-- os pontos de giro do desenho (os do GAMBA do builder/plaza.py; o Down = quantos graus os óculos descem da testa até os olhos); nil = medidos nas caixas
	Joints = { Neck = { 0, 2.84, -0.02 }, Temple = { 0, 3.79, -0.04 }, Rabo = { -0.12, 1.05, 0.52 }, BracoE = { 0.68, 2.46, 0.02 }, BracoD = { -0.68, 2.46, 0.02 }, Down = 55 } :: any,
	Hinges = { PortaA = { -6.85, 0.95, 0.42 }, PortaB = { -4.25, 0.95, 0.42 } } :: any, -- as dobradiças da porta, no quadro do ônibus (as do DOOR); nil = a borda de fora de cada folha
}
Config.FX.Shake.LojaEntrar = 0 -- a cena tem a câmera dela: o efeito não treme a de quem está jogando

---------------------------------------------------------------------
-- O AMANHÃ (Shared/TomorrowRules, Game/Tomorrow, StarterPlayerScripts/Tomorrow e TomorrowCard): sair do jogo já sabendo o que se ganha voltando
---------------------------------------------------------------------
-- A MALA DO AMANHÃ: quem faz a entrega número At da vida (ou a próxima, se já passou dela) ganha uma mala certa na oficina do Zé Gazua, uma vez
-- por pessoa. Ela abre 12 h depois, com a pessoa fora, e nunca no mesmo dia: quem joga de manhã espera a virada de Brasília; antes das Dawn horas
-- ainda é "a noite de ontem". O achado de dentro é escolhido na hora em que ela é dada (o primeiro que falta em Finds: os mais engraçados na
-- frente, os de cristal por último, para não gastar o melhor da coleção) e aparece desde já na tela: não há sorteio, é uma promessa.
-- A CONTA (25/12, simulador de horas, não medida com gente): ter tudo fica no máximo 0,4% mais curto (docs/decisoes-e-pendencias.md)
Config.Malas.Extra = { "Amanha" } -- as que não saem do sorteio (o número delas no atributo do terreno vem depois das quatro)
Config.Malas.Kinds.Amanha = { Locks = 1, Time = 43200, Minutes = 8, Floor = 2, Find = 1, FindMinutes = 1, FindFloor = 0.5 }
Config.Tomorrow = {
	At = 3, Kind = "Amanha", Dawn = 5,
	Finds = { "PatoReal", "DentaduraDeOuro", "CanecaDoChefe", "MeiaDaSorte", "PerucaDoPrefeito", "ChuleEngarrafado", "CoxinhaDeDiamante", "OvoFritoDeCristal" },
	-- o bilhete: aparece sozinho uma vez por entrada, depois de uma entrega, com After segundos de jogo (a partida comum tem de 4 a 5 minutos). Settle = a
	-- tela tem de estar livre por tanto tempo; Wait = até quando ele espera por isso (s; depois fica para a próxima entrega); Stay = quanto fica. Apart = o
	-- respiro (s) entre um cartãozinho daquele canto e outro: a mala do amanhã, o bilhete, a nota rápida (UI.Rate) e a oferta da loja (Store.Offer)
	Note = { After = 240, Apart = 60, Stay = 5, Settle = 0.8, Wait = 25, Tick = 0.25 },
	-- o cartão da mala do amanhã, na hora em que ela é dada: Stay = quanto fica (dá para fechar antes); Wait = até quando espera a tela livre; Read = se
	-- teve de sair antes disto (começou uma perseguição), ele volta
	Gift = { Stay = 9, Wait = 600, Read = 3 },
	-- a volta: Gap = depois que um cartão fecha, quanto o próximo espera se a pessoa não for até ele pela linha do próximo prêmio; Hello = quanto fica o
	-- cartão pequeno; Wait = quem está na vez e não abre em tanto tempo de tela livre dá a vez; Late = passou disto, ninguém mais diz "VOCÊ VOLTOU!"
	Back = { Gap = 75, Hello = 5, Wait = 40, Late = 120 },
	Walk = { Time = 90, Arrive = 12, Lift = -2.6 }, -- as setas até o Noel: por quanto tempo (s), a quantos studs dele elas somem, e o marco no peito dele
	Event = "mala_do_amanha", EventBack = "voltou", -- Analytics (o valor de "voltou" é o dia da pessoa)
}
-- as medidas dos cartões dela (TomorrowCard), em pixels de referência. Peek = quanto a lua passa do papel; Strip.Over = quanto a faixa encosta na
-- moldura do quadro de missões, de onde ela pende (não tira espaço de nada que já estava lá)
Config.UI.Tomorrow = {
	Peek = 24, In = 0.42, Out = 0.24, Cross = 40, Town = 46, -- o X do canto; a altura das casas no pé do céu
	Note = { W = 404, Head = 58, Row = 66, Slot = 58, Foot = 14, Pad = 14, Eye = 56, Moon = 100 },
	-- os três cartões têm a mesma largura: num celular pequeno, o canto livre encolhe o que for largo, e a letra vai junto
	Case = { W = 404, H = 206, Left = 152, Picture = 178, Halo = 156, Eye = 66, Bar = 54 },
	Hello = { W = 404, H = 104, Line = 70, Moon = 118, Leaf = 84 },
	Day = { X = 118, Y = 32, Size = 88 }, -- a folhinha na faixa da janela, a X da ponta (do lado do X de fechar)
	Strip = { H = 64, HTall = 132, Side = 34, Over = 16, Head = 252 },
}

-- OS PRESENTES POR TEMPO DE JOGO (Shared/GiftRules; no servidor, Game/Gifts; na tela, Gifts, GiftPanel e GiftScene): doze por dia, que o POMBO-CORREIO traz.
-- At = quantos segundos de jogo HOJE abrem o presente (o dia vira à meia-noite de Brasília, como nas missões; o tempo fica guardado se a pessoa cair).
-- Dentro, tudo à vista, sem sorteio: Seconds = segundos da renda da máquina dela; Cookies = biscoitos de ouro, que compram os visuais raros do cachorro
-- (Config.HomeGuards.Dog.Looks); ferramentas, peças e decodificador. Os doze pagam 360 s da renda numa hora: um décimo do que a máquina rende sozinha
Config.Gifts = {
	List = {
		{ At = 120, Seconds = 30 }, -- saco de pão
		{ At = 240, Smoke = 1, Banana = 1 }, -- caixa de sapato
		{ At = 360, Cookies = 1 }, -- lata de biscoito (e não é que tinha biscoito?)
		{ At = 540, Seconds = 40 }, -- pote de sorvete (é feijão)
		{ At = 720, Seconds = 50 }, -- caixa de pizza
		{ At = 960, Banana = 2 }, -- marmita
		{ At = 1200, Cookies = 1 }, -- encomenda frágil
		{ At = 1500, Seconds = 60 }, -- isopor
		{ At = 1800, Parts = 10, Decoder = "Comum" }, -- caixa de ferramentas
		{ At = 2280, Seconds = 80 }, -- baú
		{ At = 2880, Seconds = 100 }, -- cofre
		{ At = 3600, Cookies = 2, Decoder = "Raro" }, -- a caixa dourada
	} :: { { At: number, Seconds: number?, Smoke: number?, Banana: number?, Parts: number?, Decoder: string?, Cookies: number? } },
	Tick = 5, -- de quanto em quanto tempo o servidor olha se o dia virou (s)
	Rate = 4, -- pedidos por segundo
	Grace = 1, -- (s) a folga do pedido: o relógio da tela pode estar um tiquinho na frente, e quem toca bem na hora não ouve um "ainda não"
	Event = "presente", EventLook = "visual_cachorro", -- Analytics (valor: o número do presente; campo do visual: qual)
}

-- DENTRO DAS LOJAS, DO MUSEU, DO BANCO E DA CASA (Shared/IndoorRules; no servidor, Game/Indoors): na rua a corrida chega a 72 studs/s, e da porta ao
-- balcão são de 13 a 27 studs. Lá dentro vale um teto, e o corpo freia sozinho até ele (uns 0,2 s, conta nossa): ninguém para na frente do caixa a 72.
-- Top = sem o malote (133 km/h, a do nível 27 da esteira: dali até parar são uns 6 studs); Bag = com o malote ou com alguém atrás (o mais rápido
-- que já se andou numa loja: a fuga lá dentro não fica pior que antes); Look = quem vai para a porta começa a frear este tanto antes (s), se o
-- caminho dele passa a até Door studs do meio dela; Tick = de quanto em quanto tempo o servidor olha (s)
Config.Indoors = { Top = 40, Bag = 48, Look = 0.3, Door = 9, Tick = 0.1 }

-- O PASSO DE QUEM CORRE (StarterPlayerScripts/Stride; contas no Shared/SpeedLook)
--   Legs: o Roblox toca a corrida a Rate vezes por cada stud/s; a 72 as pernas viravam ventilador. Até Full vale a conta dele; do que passa disso, só a
--     parte Share; e nunca mais de Max
--   Steps: a cada Every níveis da esteira o pé ganha um efeito novo, na ordem da List (o do 80 é o último). Uma emissão por pessoa, só correndo no chão a mais de Min studs/s,
--     até Far studs da câmera; Tick = de quanto em quanto tempo se olha (s); Burst = quantos saem de uma vez no nível em que ele chega. Cada um: Name = o
--     nome em ReplicatedStorage/VFX com que o dono troca (docs/animacoes-do-dono.md; vale até Most emissores dele), Rate por segundo, Life (s), Speed e
--     Spread (para trás do pé), Size (nasce, some), Alpha, Color (nasce, some), Glow, Rise (sobe ou cai), Drag e Turn (graus que cada um pode vir girado). Pequenos e rente ao chão de propósito: os
--     rastros da loja são maiores e feitos de peças, e quem usa um deles mostra só ele
Config.FX.Speed.Legs = { Rate = 1.25 / 16, Full = 2, Share = 0.28, Max = 3.1 }
Config.FX.Speed.Steps = {
	Every = 10, Min = 16, Far = 130, Tick = 0.1, Burst = 14, Most = 3,
	List = {
		{ Name = "Passo10", Texture = "rbxasset://textures/particles/smoke_main.dds", Rate = 12, Life = 0.42, Speed = 3, Spread = 30, Size = { 0.5, 1.4 }, Alpha = 0.55,
			Color = { { 230, 218, 194 }, { 196, 182, 158 } }, Glow = 0, Rise = 2, Drag = 3 }, -- poeira
		{ Name = "Passo20", Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 16, Life = 0.34, Speed = 9, Spread = 38, Size = { 0.42, 0.06 }, Alpha = 0,
			Color = { { 255, 236, 140 }, { 255, 140, 30 } }, Glow = 0.8, Rise = -24, Drag = 1 }, -- faísca
		{ Name = "Passo30", Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 20, Life = 0.36, Speed = 10, Spread = 46, Size = { 0.5, 0.06 }, Alpha = 0,
			Color = { { 200, 240, 255 }, { 30, 130, 255 } }, Glow = 1, Rise = -16, Drag = 1 }, -- fagulha azul
		{ Name = "Passo40", Texture = "rbxasset://textures/particles/fire_main.dds", Rate = 20, Life = 0.34, Speed = 3, Spread = 16, Size = { 0.95, 0.2 }, Alpha = 0.2,
			Color = { { 255, 214, 110 }, { 255, 84, 28 } }, Glow = 0.7, Rise = 9, Drag = 2, Turn = 25 }, -- fogo
		{ Name = "Passo50", Texture = "rbxasset://textures/particles/fire_main.dds", Rate = 22, Life = 0.35, Speed = 3, Spread = 16, Size = { 1.05, 0.2 }, Alpha = 0.2,
			Color = { { 190, 236, 255 }, { 36, 104, 255 } }, Glow = 0.8, Rise = 10, Drag = 2, Turn = 25 }, -- fogo azul
		{ Name = "Passo60", Texture = "rbxasset://textures/particles/sparkles_main.dds", Rate = 26, Life = 0.38, Speed = 13, Spread = 64, Size = { 0.7, 0.06 }, Alpha = 0,
			Color = { { 255, 214, 255 }, { 168, 60, 255 } }, Glow = 1, Rise = -10, Drag = 1.5 }, -- raio roxo
		{ Name = "Passo70", Texture = "rbxasset://textures/particles/fire_main.dds", Rate = 26, Life = 0.38, Speed = 4, Spread = 20, Size = { 1.15, 0.2 }, Alpha = 0.15,
			Color = { { 222, 255, 160 }, { 30, 214, 96 } }, Glow = 0.8, Rise = 11, Drag = 2, Turn = 25 }, -- fogo verde
		{ Name = "Passo80", Texture = "rbxasset://textures/particles/fire_main.dds", Rate = 28, Life = 0.42, Speed = 4, Spread = 22, Size = { 1.3, 0.2 }, Alpha = 0.1,
			Color = { { 255, 250, 214 }, { 255, 164, 24 } }, Glow = 1, Rise = 12, Drag = 2, Turn = 25 }, -- cometa dourado
	},
}

---------------------------------------------------------------------
-- OS GUARDAS DA CASA (Shared/HomeGuardRules, Game/HomeGuards; na tela, HomeDogs, HomeToss e GuardPanel)
---------------------------------------------------------------------
-- O cachorro cuida do quintal e o segurança do salão. São comprados com o dinheiro do jogo, um nível por vez, e a força é a mesma para todo mundo.
-- Poucas pancadas dos dois lados: com a arma da mesma fase do jogo o cachorro cai com 3 e o segurança com 4 (tests/homeguard_spec). O dono, e quem é do
-- bando dele, eles nem olham.
-- Frame de tudo aqui: o do terreno (X = tangente, Z = a frente, para a rua). Yaw em graus; o que é do Blender olha para -Z.
Config.HomeGuards = {
	On = true,
	Dog = {
		-- a casinha no gramado livre entre a mesa do plano e o canteiro, com a porta virada para o portão; Rest = a quantos studs do meio dela ele deita;
		-- Half = meia casinha, que ele contorna
		Kennel = {
			X = 21, Z = 21, Yaw = 113, Rest = 5.2, Half = 3.1,
			Body = { 4.9, 4.2, 4.6 }, -- a caixa que segura quem anda (largura, altura, fundo)
			Plate = { 2.5, 0.72 }, PlateOut = 0.14, Ink = { 74, 44, 26 }, -- o nome na tábua: o tamanho, a que distância do meio dela e a cor da letra
			PlateTilt = { -2, 2.5 }, -- quantos graus a tábua está torta, da casinha vazia em diante (o `giro` do art/blender/Casinhas.py)
		},
		-- Kind = o modelo (Cao<Kind>); Speed em studs/s (a pessoa anda a 24 no começo e a 72 no fim da esteira)
		Levels = {
			{ Kind = "Caramelo", Price = 2500, Health = 52, Damage = 10, Speed = 26 },
			{ Kind = "Salsicha", Price = 30000, Health = 74, Damage = 14, Speed = 32 },
			{ Kind = "Marombeiro", Price = 300000, Health = 98, Damage = 18, Speed = 36 },
			{ Kind = "Agente", Price = 1500000, Health = 146, Damage = 22, Speed = 44 },
			{ Kind = "TresCabecas", Price = 7000000, Health = 190, Damage = 26, Speed = 52 },
		},
		-- os visuais raros (Shared/LookRules): só o jeito dele muda, a força é a do nível. Cookies = quantos biscoitos de ouro custa (vêm nos presentes por
		-- tempo de jogo, Config.Gifts). A ordem é a do Shared/DogLook, depois dos cinco níveis: nunca mude nem os nomes, estão no save
		Looks = {
			{ Kind = "Cristal", Cookies = 3 },
			{ Kind = "Anjo", Cookies = 8 },
			{ Kind = "Dragao", Cookies = 15 },
			{ Kind = "Carneiro", Cookies = 24 },
			{ Kind = "Galaxia", Cookies = 36 },
		},
		Warn = 0.9, -- rosna antes de correr: dá tempo de voltar para a rua (s)
		Reach = 3.4, -- morde de quão perto (studs)
		Hold = 1.2, -- fica pendurado na calça (s)
		Back = 2.3, -- atrás da pessoa, enquanto está pendurado (studs)
		Cooldown = 1.1, -- soltou: até morder de novo (s). É a hora de bater nele
		Slow = 0.6, -- a velocidade de quem está com ele pendurado (vezes)
		Down = 28, -- caiu: tonto por tanto tempo (s)
		Calm = 3, -- a pessoa saiu do quintal: ele ainda fica olhando (s) antes de voltar
		Trot = 0.55, -- volta para casa a esta parte da velocidade
		Gate = 6, -- cada pancada no portão o deixa latindo ali por tanto tempo (s)
		GateAt = { 0, 29.5 }, -- onde ele late, do lado de dentro
		Sleep = 25, -- sem nada acontecendo por tanto tempo (s), dorme
		Yard = { X = 27.4, Z0 = -32.4, Z1 = 32 }, -- ele nunca passa daqui; do muro para fora ninguém é mordido
		Body = 1.3, -- meio corpo dele, para contornar as coisas (studs)
		Hit = { 2.6, 3, 3.6 }, -- a caixa invisível em que se bate (largura, altura, comprimento)
		Jump = 7, -- quem está mais alto que isto (em cima do muro, no telhado) ele não alcança (studs)
		Tick = 0.1, -- de quanto em quanto tempo ele pensa (s)
		Pet = { Seconds = 2.8, Reach = 9, Rest = 0.8 }, -- o carinho do dono: quanto dura, de quão perto, e a espera até o próximo (s)
		-- a tela (HomeDogs): Near e Far = de quão perto ele aparece e de quão longe some; Full = até onde se mexe a cada quadro, e Slow = de quanto em quanto
		-- tempo dali para lá (s); Late = anda um pouco atrás do servidor, para passar liso de um lugar ao outro (s); Sink = o quanto a pata entra na grama;
		-- Blend = quanto cada jeito demora para entrar (s); Voice = o tom do latido de cada um: os cinco níveis e os cinco visuais raros
		Show = {
			Near = 215, Far = 250, Full = 80, Slow = 0.09, Late = 0.13, Sink = 0.08,
			Blend = { home = 0.5, sleep = 0.9, down = 0.3, pet = 0.25, hold = 0.1, Else = 0.17 } :: { [string]: number },
			Voice = { 1.12, 1.34, 0.84, 0.95, 0.68, 0.92, 1.42, 0.8, 0.63, 1.08 },
			Grip = { 1.85, 2.3, 2.15, 2.3, 2.2, 2.35, 2, 2.3, 2.45, 2.2 }, -- pendurado, a que distância da pessoa cada um fica na tela, para a boca encostar na calça (studs)
			-- o pedaço da calça: Mouth = quanto fica na boca dele e Patch = quanto a cueca aparece na pessoa (s); Bite e Scale = o tamanho de cada um; At = onde,
			-- atrás do quadril (partes da altura e studs), e Tilt = o quanto ele cai para fora
			Cloth = { Mouth = 12, Patch = 25, Bite = 1, Scale = 0.6, At = { 0, 0.35, 0.02 }, Tilt = -7 },
			-- a poeira das patas (acima de PawsFrom studs/s, uma a cada PawsGap s) e a da caixa que bate no chão e se desfaz em Bits
			Paws = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 3, Life = 0.45, Speed = 5, Spread = 40, Size = { 0.5, 1.6 }, Alpha = 0.55, Color = { 246, 240, 226 }, Glow = 0, Rise = 2, Drag = 4 },
			PawsFrom = 15, PawsGap = 0.2,
			Crash = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 14, Life = 0.7, Speed = 13, Spread = 180, Size = { 0.9, 2.8 }, Alpha = 0.45, Color = { 240, 230, 210 }, Glow = 0, Rise = 1, Drag = 4 },
			Bits = { Count = 12, Size = { 1.5, 0.12, 1.1 }, Colors = { { 214, 164, 98 }, { 196, 142, 80 }, { 226, 60, 66 } }, Out = 15, Up = 19, Life = 1.7 },
			Heart = { Size = 0.9, Gap = 0.38 }, Zzz = { Size = 0.9, Gap = 1.9 }, -- os corações do carinho e o sono: o tamanho (studs) e de quanto em quanto tempo (s)
			FilmOut = 0.6, -- a câmera da chegada volta deslizando (s)
			-- o carinho: a pessoa vai para o lado dele (Side e Front, em até Walk s); a câmera olha de frente, do outro lado, chegando perto (Push)
			Pet = { Side = 2.6, Front = -0.5, Walk = 0.9, Eye = { 3.4, 2.7, -6.4 }, Look = { 0.9, 1.7, 0 }, Lens = 48, Push = 0.14 },
		},
	},
	Guard = {
		-- no frame do salão (HomeLayout): do lado do cofre, fora do tapete, olhando a porta
		Post = { X = 6.4, Z = -29.2, Yaw = 180 },
		-- em frente à porta da rua, por dentro, olhando para a sala: contratado com gente no salão há After segundos ou mais, ele chega por ela; o de antes vai
		-- embora primeiro, e o novo entra Swap segundos depois
		Door = { X = 0, Z = -3, Yaw = 0, After = 1.2, Swap = 2.8 },
		Levels = {
			{ Kind = "CasaZe", Price = 8000, Swing = "TacoMadeira" },
			{ Kind = "CasaNeide", Price = 80000, Swing = "Chinelo" },
			{ Kind = "CasaTonhao", Price = 600000, Swing = "Soco" },
			{ Kind = "CasaTrovao", Price = 3000000, Swing = "Soco" },
			{ Kind = "CasaCavaleiro", Price = 12000000, Swing = "TacoAluminio" },
		},
		Linger = 4, -- o último saiu do salão: ele some depois de tanto tempo (s)
		Zzz = 0.95, Still = 1.2, -- na tela: o tamanho do Z de quem dorme (studs) e até que velocidade ele está parado no posto (studs/s)
	},
	-- derrubado pelo segurança, a pessoa sai voando pela porta da rua: At = quanto depois do último golpe (s); Fly = o voo (s); To = onde cai, do lado de fora do
	-- portão (frame do terreno); High = a altura do voo (studs)
	-- na tela (HomeToss): See = até onde se vê; Late = quanto a cena de dentro espera o servidor (s); Floor = o chão da porta; Door = a porta que escancara (no
	-- jeito do DoorFX); Shake = o tranco da câmera de quem caiu
	Toss = {
		At = 0.9, Fly = 1.25, To = { 0, 43.5 }, High = 19,
		See = 190, Late = 0.8, Floor = 0.35, Door = { Locks = { 0, 0.04 }, LockFor = 0.5, Door = { 0, 0.07 }, Open = 1 }, Shake = { 0.6, 0.3 },
		Puffs = {
			Out = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.6, Speed = 12, Spread = 70, Size = { 1, 3.4 }, Alpha = 0.5, Color = { 244, 238, 224 }, Glow = 0, Rise = 1, Drag = 4 },
			Hit = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 16, Life = 0.75, Speed = 14, Spread = 180, Size = { 0.9, 3.2 }, Alpha = 0.4, Color = { 236, 226, 206 }, Glow = 0, Rise = 1, Drag = 4 },
			Rest = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 7, Life = 0.5, Speed = 8, Spread = 180, Size = { 0.6, 1.8 }, Alpha = 0.5, Color = { 236, 226, 206 }, Glow = 0, Rise = 0.6, Drag = 4 },
		},
	},
	-- os nomes que dá para escolher (iguais nas duas línguas; escolhidos à mão, sem marca e sem nome de gente conhecida). 0 = o nome de fábrica do nível
	Names = {
		"Paçoca", "Pipoca", "Farofa", "Feijão", "Bolinha", "Churros", "Pudim", "Biscoito", "Tapioca", "Brigadeiro", "Coxinha", "Pastel",
		"Rex", "Thor", "Mel", "Amora", "Xerife", "Bandido", "Trovão", "Pingado", "Fiapo", "Tião", "Farelo", "Canela",
	},
	Rate = 4, -- pedidos por segundo por jogador
	Event = "guardas", EventToss = "guarda_expulsou", EventBite = "cachorro_mordeu", -- Analytics
}

-- >>> LADRÕES RIVAIS (o corpo de cada um) ------------------------------------------------------------------------------------------------
-- Os três ladrões do jogo, que moram nas casas vagas quando o servidor está vazio. O corpo é o do povo da rua (mesmo formato do Config.PedestrianLook: as
-- peças do Body pintadas, mais o modelo só de cada um, art/blender/Ladroes.py); o jeito de cada um se mexer é o Shared/RivalClips.
--   Eyes   os olhos são do modelo dele (HeadOlho, HeadPupila): a Olho e a Pupila do Body ficam escondidas por baixo, ou nem são montadas
--   Wink   o olho fechado dele: peças que ficam escondidas e só aparecem quando ele leva uma (o Hit e a queda)
--   Bag    o saco dele, soldado na mão direita (Haul e Hit): Model, At (onde fica o nó, no boneco em pé, como as peças do modelo dele) e Turn (o giro, em
--          graus). Empty = o mesmo saco vazio, indo roubar (Jog): em que peça vai (Limb), At, Turn e o tamanho (Scale). Floor = o saco em pé no chão, do lado
--          dele (Grab e Laugh): onde fica o nó, em studs a partir do pé dele, sem giro
--   Tool   o pé de cabra (Pry), na mão direita: Model, At e Turn. Gate = a quantos studs da face do portão fica o meio dele
--   Corner o canto dele no palco redondo da casa: Model, At e Yaw = onde fica o boneco (o pé, no chão do palco; 0 = de frente para a praça, -Z). Hold = o que
--          ele tem na mão enquanto descansa (Rest): Model, Limb, At e Turn, soldado como o saco. No quadro do palco (-Z = a praça): Solid = as caixas
--          invisíveis dos móveis, { x0, x1, z0, z1, altura } (roupa do varal, garrafa e franja ficam de fora); Out = { x, z } de cada ponto por onde ele sai
--          andando do At até passar da beirada do palco, sem encostar em móvel, e por onde volta
Config.RivalLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- comprido e fininho: a camisa listrada, a touca de pompom e as luvas enormes
			Id = "MaoLeve", Name = "Mão Leve", Model = "LadMaoLeve", Scale = { 1.2, 0.8 }, Head = 0.98, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 238, 186, 146 }, Shirt = { 250, 242, 220 }, Pants = { 38, 62, 58 }, Socks = { 250, 242, 220 }, Gloves = { 255, 255, 252 }, Shoes = { 96, 56, 38 }, Sole = { 236, 214, 172 } },
			Wear = { Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Socks" }, Mouth = {} },
			Bag = {
				Model = "SacoMaoLeve", At = { 1.03, 1.5, 0 }, Turn = { 173, 31, 14 }, Floor = { 1.3, 1.87, -0.35 },
				Empty = { Limb = "HandR", At = { 1.03, 1.42, 0 }, Turn = { 25, 0, 0 }, Scale = 0.72 },
			},
			Tool = { Model = "PeDeCabra", At = { 1.03, 1.5, 0 }, Turn = { -90, 0, 0 } }, Gate = 1.8,
			Corner = {
				Model = "CantoMaoLeve", At = { -0.35, 0, -1.6 }, Yaw = 0,
				Hold = { Model = "NotasMaoLeve", Limb = "HandL", At = { -1.03, 1.36, -0.1 }, Turn = { -130, 49, 27 } },
				Solid = { { -5.8, -1.6, -3.2, 0.2, 5 }, { 1.4, 3.7, -2.8, -1, 1.8 }, { 3.9, 6.35, -0.6, 3.6, 8.2 }, { -6.35, -4.65, 1.9, 3.6, 8.2 } }, -- o carrinho, o caixote, a escada com o pau do varal e o outro pau
				Out = { { -0.35, -10.5 } },
			},
			Extras = {
				{ "HeadTouca", "Ball", { 1.45, 1.3, 1.4 }, { 0, 0.5, 0.05 }, { 34, 168, 96 } }, { "HeadPompom", "Ball", { 0.6, 0.6, 0.6 }, { 0.1, 1.3, 0.1 }, { 250, 242, 220 } },
				{ "HeadMascara", "Block", { 1.3, 0.36, 1.25 }, { 0, 0.1, 0 }, { 30, 26, 34 } }, { "TorsoListra", "Block", { 2.04, 0.3, 1.04 }, { 0, 0.3, 0 }, { 34, 168, 96 } },
				{ "HandRLuva", "Ball", { 1.2, 1.2, 1.3 }, { 0, -0.25, 0 }, { 255, 255, 252 } }, { "HandLLuva", "Ball", { 1.2, 1.2, 1.3 }, { 0, -0.25, 0 }, { 255, 255, 252 } },
			},
		},
		{ -- baixinha e larga: o cabelão de nuvem, a máscara de gatinho e o cinto de bombinhas
			Id = "Fumaca", Name = "Dona Fumaça", Model = "LadFumaca", Scale = { 0.76, 1.08 }, Head = 1, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 142, 90, 62 }, Shirt = { 246, 232, 255 }, Pants = { 62, 34, 98 }, Boots = { 40, 26, 58 }, Sole = { 255, 92, 190 } },
			Wear = { Shin = { "Canela", "Boots" }, Foot = { "Tenis", "Boots", "Sola", "Sole" }, Mouth = {} },
			Bag = {
				Model = "SacoFumaca", At = { 1, 1.65, 0 }, Turn = { 145, 55, 39 }, Floor = { 1.25, 1.57, -0.3 },
				Empty = { Limb = "HandR", At = { 1, 1.65, 0 }, Turn = { 0, 0, 0 }, Scale = 0.6 },
			},
			Tool = { Model = "PeDeCabra", At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Gate = 2.2,
			Corner = {
				Model = "CantoFumaca", At = { 0, 0, -0.05 }, Yaw = 0,
				Hold = { Model = "LequeFumaca", Limb = "HandR", At = { 1, 1.5, 0 }, Turn = { -130, 21, -98 } },
				Solid = { { -5.3, 3.6, 1.4, 3.3, 6.4 }, { 1.3, 2.25, -0.55, 1.4, 1.5 }, { -2.55, -1.3, -0.95, 1.4, 2.6 }, { 2.6, 5.5, -2.7, -0.3, 4.4 }, { -5.6, -3.4, -3.1, -1.1, 2.3 } }, -- o encosto até o abajur, os dois braços (num deles, o gato), a chaleira e o caixote de bombinhas
				Out = { { 0, -10.5 } },
			},
			Extras = {
				{ "HeadCabelo", "Ball", { 3, 2.6, 2.3 }, { 0, 0.75, 0.45 }, { 124, 58, 226 } }, { "HeadMascara", "Block", { 1.3, 0.36, 1.25 }, { 0, 0.1, 0 }, { 30, 20, 40 } },
				{ "TorsoListra", "Block", { 2.04, 0.3, 1.04 }, { 0, 0.3, 0 }, { 124, 58, 226 } }, { "HipCinto", "Block", { 2.1, 0.3, 1.1 }, { 0, 0.05, 0 }, { 255, 200, 66 } },
				{ "HipBomba", "Ball", { 0.55, 0.55, 0.55 }, { -0.8, -0.2, -0.6 }, { 70, 76, 128 } }, { "HipBomba", "Ball", { 0.55, 0.55, 0.55 }, { 0.8, -0.2, -0.6 }, { 70, 76, 128 } },
			},
		},
		{ -- o barrigão: roupão aberto, samba-canção de coração, gorro de dormir e as pantufas de coelho
			Id = "Pantufa", Name = "Beto Pantufa", Model = "LadPantufa", Scale = { 0.97, 1.2 }, Head = 1.02, Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 246, 188, 158 }, Shirt = { 250, 248, 240 }, Robe = { 255, 122, 28 }, Pants = { 250, 250, 255 }, Shoes = { 255, 170, 200 }, Sole = { 255, 246, 250 } },
			Wear = {
				Torso = { "Barriga", "Skin" }, Arm = { "Manga", "Robe" }, Fore = { "Antebraco", "Robe" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Mouth = {},
			},
			Bag = {
				Model = "SacoPantufa", At = { 1, 1.65, 0 }, Turn = { 163, 14, 5 }, Floor = { 1.5, 2.52, -0.35 },
				Empty = { Limb = "Hip", At = { 0.96, 2.06, 0.16 }, Turn = { 0, 76, 0 }, Scale = 0.44 },
			},
			Tool = { Model = "PeDeCabra", At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Gate = 3.25,
			Corner = {
				Model = "CantoPantufa", At = { 1.75, 0, 1.45 }, Yaw = 8,
				Hold = { Model = "PizzaPantufa", Limb = "HandR", At = { 1, 1.5, 0 }, Turn = { -13, 29, -110 } },
				Solid = { { -2.3, 5.8, 2.85, 4.05, 4 }, { -2.3, 0.35, 0.05, 2.85, 2.6 }, { 3.15, 5.8, 0.05, 2.85, 2.6 }, { -6.1, -2.8, -1.85, 1.45, 4.2 }, { 3.4, 6.4, -3.9, -0.55, 4 } }, -- o encosto do sofá, os dois lados dele, a televisão e as pizzas
				Out = { { 1.75, -0.45 }, { 0, -3 }, { 0, -10.5 } }, -- levanta para a frente e desvia da garrafa
			},
			Extras = {
				{ "HeadGorro", "Ball", { 1.4, 1, 1.4 }, { 0, 0.5, 0.05 }, { 255, 122, 28 } }, { "HeadPonta", "Block", { 0.9, 0.4, 0.4 }, { 0.8, 0.6, 0.1 }, { 255, 122, 28 }, { 0, 0, -35 } },
				{ "TorsoBarriga", "Ball", { 1.9, 1.7, 1.7 }, { 0, -0.35, -0.45 }, { 250, 248, 240 } }, { "HeadBigode", "Block", { 0.9, 0.2, 0.25 }, { 0, -0.2, -0.62 }, { 96, 56, 36 } },
				{ "FootRCoelho", "Ball", { 1, 0.7, 1.5 }, { 0, 0.05, -0.2 }, { 255, 170, 200 } }, { "FootLCoelho", "Ball", { 1, 0.7, 1.5 }, { 0, 0.05, -0.2 }, { 255, 170, 200 } },
			},
		},
	},
}
-- <<< LADRÕES RIVAIS ----------------------------------------------------------------------------------------------------------------------

-- LADRÕES RIVAIS (Shared/RivalRules, Game/Rivals; na tela, Rivals): com o servidor vazio, até três ladrões NOSSOS moram nas casas vagas da praça. Roubam lojas,
-- fogem com o saco (dá para alcançar, derrubar e ficar com ele) e, de vez em quando, tentam a casa de alguém. Chegou gente de verdade: vão embora.
--   Count   quantos, por pessoas no servidor (passou da lista: nenhum). Só com alguém que já terminou a lição
--   People  quem é quem. A ORDEM e os Ids não mudam: são os da arte (Config.RivalLook). User = o número deles no lugar do UserId (o dos jogadores é sempre positivo);
--           Health = pancadas para cair (arma forte vale por duas: Heavy); Out = o passo de quem vai roubar (studs/s); Flee = quanto da velocidade da pessoa mais perto ele
--           corre com o saco; Color = a cor dele nos cartões; Grab = o tempo no balcão; Bag = quanto o saco vale do que a loja paga; Smokes = nuvens por fuga; House e Fence = a casa dele;
--           Onde ele descansa, por onde sai e os móveis que seguram quem passa: o Corner da ficha dele, em Config.RivalLook
--   Speed   os limites da fuga (studs/s), e Alone, a de quando não há ninguém a Watch studs; Trip = quantos segundos ele quer levar para ir (ou voltar sem saco), por
--           mais longe que seja; Tiptoe = nos últimos tantos studs ele vai na ponta dos pés, na velocidade dele
--   Stage   o palco de fora do muro (os números do builder/bases.py, STAGE; tests/test_trilhas.py confere): At e Up no quadro do terreno, Yaw em graus
--   Way     no quadro do terreno, a linha do meio: Front = na frente do portão, From e To = de onde ele salta e onde cai por cima do portão, High = a altura do salto
--           por cercado (sem cerca, 1, 2, 3; passa de Config.Fence.Height), Door = a face da porta da casa (ele para a Gate studs dela: Config.RivalLook) e Side = quanto
--           para o lado, na fresta da fechadura; Locks = quanto as travas saem da porta (com elas, ele para no meio e na frente delas), Porch = até onde vai o degrau ou a varanda de cada nível de casa e Floor = a altura dele;
--           Sway = o vaivém de quem corre na avenida (studs, a cada Wave studs)
--   Near    escolhe uma loja a até tanto da pessoa (studs, na avenida); Indoors = nos últimos tantos studs da rota ele abre a porta que estiver a Push studs; Pile = quantos
--           sacos cabem no monte do quintal dele
--   Raid    a tentativa de roubar uma casa: After = minutos de jogo antes da primeira, Every = o intervalo (min), Vault e Income = o que leva: a menor parte entre isto do
--           cofre e tantos segundos da renda; Least = com menos segundos de renda que isto no cofre, não vale a pena; Pry = segundos na porta (o começo e quanto cada ponto de
--           segurança soma, até Max); In = lá dentro; Extra = quanto a mais recebe quem recupera; Dog e Guard = a chance de o bicho e o segurança pegarem ele { no nível 1,
--           a mais por nível }; Bite = a mordida (s) e Drag, a velocidade com o cachorro na calça
--   Tell    no máximo um aviso por pessoa a cada tanto (s), e só a quem está a até Hear studs
--   Show    na tela (Rivals): Far = até onde o corpo dele se mexe (studs; gráficos baixos: Low); Turn = o giro (rad/s); Slide = em quanto tempo acerta o lugar quando o
--           servidor muda de ideia, se for a menos de Leap studs; Land = quando bate no chão, na queda (s); Flight = a altura do voo de quem o segurança jogou; Glare = bravo,
--           encara quem está a até tanto; Mark = a figurinha do saco (pixels na referência, High = studs acima da cabeça, Far = até onde aparece); Cloud = a nuvem roxa;
--           Notes = as notas que voam quando o saco cai; Door = a porta da casa abrindo para ele (o jeito do DoorFX); Heap = o monte de sacos, no quadro do palco: x, y, z e
--           o giro; Peek = no salão, com o dono dentro: de From até To (z do salão) em Walk s, o susto (Stand) e de volta (Back)
Config.Rivals = {
	On = false, -- DESLIGADOS: ninguém nasce, no servidor nem na tela. O código, a ordem e os Ids ficam; ligar de novo é só isto
	Count = { 3, 2, 1 },
	Tick = 0.1,
	Settle = { 3, 8 }, -- quem acabou de se mudar espera isto para sair pela primeira vez (s)
	Rest = { 14, 26 }, -- descanso entre um roubo e outro (s)
	Won = { 24, 40 }, -- o de quem conseguiu levar o saco para casa
	Heavy = 34, -- dano de arma que vale por duas pancadas
	Stagger = { Time = 0.45, Keep = 0.3 }, -- levou uma: perde o passo
	Down = 3.6, Up = 0.8, Angry = 1.6, Laugh = 2.2, -- no chão, levantando, bravo e rindo de quem não o alcançou (s)
	Smoke = { Time = 0.9, Jump = 46, Range = 13, Safe = 1.2 }, -- a nuvem: some, reaparece Jump studs à frente e ninguém acerta por Safe s
	People = {
		{ Id = "MaoLeve", User = -101, Color = { 46, 190, 112 }, Health = 2, Out = 20, Flee = 0.82, Grab = 4.4, Bag = 0.5, Smokes = 0, House = 2, Fence = 1 },
		{ Id = "Fumaca", User = -102, Color = { 150, 84, 240 }, Health = 3, Out = 18, Flee = 0.76, Grab = 5, Bag = 0.5, Smokes = 1, House = 3, Fence = 2 },
		{ Id = "Pantufa", User = -103, Color = { 255, 140, 40 }, Health = 4, Out = 16, Flee = 0.66, Grab = 5.8, Bag = 0.75, Smokes = 0, House = 2, Fence = 2 },
	},
	Speed = { Min = 16.5, Max = 54, Alone = 24, Watch = 95, Trip = 15, Tiptoe = 42 },
	Stage = { At = { 17, 56 }, Up = 0.7, Yaw = 80.72, Radius = 10 },
	Way = { Front = 45, From = 42, To = 26, High = { 2.6, 5.4, 15.4, 15.4 }, Door = -2, Side = 1.75, Locks = 1.8, Porch = { -0.3, 0.5, 0.5, 1.35 }, Floor = 0.37, Sway = 0.8, Wave = 21, Hole = 2.3 },
	-- chega e vai embora pelo bueiro da primeira quadra: o primeiro First s depois de a pessoa estar pronta, e os outros um de cada vez, a cada Gap s; Rise e Dive = saindo
	-- e entrando nele (s). A casa levanta quando ele está a Near studs da calçada dela, e some quando ele já se afastou Away
	Arrive = { First = 8, Gap = 7, Rise = 3, Dive = 1.4, Near = 26, Away = 12 },
	Near = 330, Indoors = 80, Push = 14, Pile = 3,
	Hit = { 3, 5.4, 3 }, -- a caixa invisível em que se bate (studs)
	Raid = {
		On = true, After = 8, Every = { 9, 13 }, Vault = 0.05, Income = 60, Least = 25, Pry = { 4, 0.08, 14 }, In = 3.4, Extra = 0.2,
		Dog = { 0.6, 0.08 }, Guard = { 0.5, 0.1 }, Bite = 1.7, Drag = 0.3, Thrown = 1.25,
	},
	Tell = 45, Hear = 120,
	Event = "rival_saco", EventRaid = "rival_invasao", -- Analytics
	Show = {
		Wait = 90, Hurry = 60, Far = 260, Low = 130, Turn = 10, Slide = 0.1, Leap = 9, Land = 0.41, Flight = 6.5, Glare = 45, Notes = 12,
		Mark = { Size = 42, Least = 28, Most = 50, High = 0.9, Far = 170, Pulse = 0.07 },
		Cloud = { Radius = 6.5, Seconds = 1.7, Colors = { { 118, 74, 190 }, { 168, 120, 236 }, { 214, 186, 255 } } },
		Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.6, Speed = 11, Spread = 180, Size = { 0.8, 2.8 }, Alpha = 0.45, Color = { 236, 226, 206 }, Glow = 0, Rise = 1, Drag = 4 },
		Door = { Way = { Locks = { 0, 0.1 }, LockFor = 0.5, Door = { 0.05, 0.3 }, Open = 1 }, Seconds = 1.1 },
		Heap = { -12.4, -0.78, -3.6, -20 },
		Peek = { From = -0.4, To = -5.4, Walk = 1.15, Stand = 0.5, Back = 0.75 },
		-- Hurry = com alguém na praça, as contas dos clipes deles passam na frente das de quem está a mais de tantos studs (ClipCook)
		-- o bueiro (Shared/RivalClips, o Lid e os Beats): Pit = os discos do buraco { largura, altura do asfalto, cor }; Moved = tampa fora do lugar mais que isto: aparece o
		-- buraco; Calm = os sons de "menos movimento"; Beats = o que se ouve: { som, volume, afinação, onde ("hole" ou "foot"), quanta poeira }
		Sewer = {
			Pit = { { 2.96, 0.02, { 74, 82, 104 } }, { 2.5, 0.035, { 36, 40, 54 } }, { 2.28, 0.05, { 9, 10, 17 } } }, Moved = 0.04,
			Cloud = { Radius = 3.6, Seconds = 1.9 }, Late = 0.15,
			Calm = { Rise = { { 0.02, "slide" }, { 0.97, "clang" } }, Dive = { { 0.02, "slide" }, { 0.97, "clang" } } },
			Beats = {
				rattle = { "RivalTampa", 0.3, 1.5, "hole", 0 }, slide = { "SewerIn", 0.6, 1.15, "hole", 0 }, clang = { "RivalTampa", 0.75, 1, "hole", 0.5 }, bonk = { "RivalTampa", 0.5, 1.3, "hole", 0 },
				spring = { "Boing", 0.6, 1.1, "hole", 1 }, cork = { "RivalRolha", 0.9, 0.9, "hole", 0.8 }, hop = { "Boing", 0.4, 1.3, "foot", 0.5 }, gulp = { "RivalRolha", 0.6, 0.6, "hole", 0.6 },
				land = { "Hit_Guard", 0.35, 1.15, "foot", 0.7 }, thud = { "Hit_Guard", 0.75, 0.7, "foot", 1.4 }, push = { "RivalUi", 0.55, 0.85, "hole", 0 },
			},
		},
	},
}

-- AS ARMAS RARAS (Shared/ArmRules, Game/RareArms; na tela, RareScene e a galeria do ferro-velho): só a cara da arma muda; a força é a de sempre. Cada uma sai na
-- entrega dos malotes de UM lugar. Nunca se vendem por Robux nem em sorteio pago.
--   Odds  por raridade: Chance = a de cada entrega; Sure = na n-ésima seguida sem ela, é certeza. A chance fica igual até Flat do caminho e dali sobe
--   List  a ORDEM e os Ids não mudam depois de publicados (o save guarda o Id; a figurinha é a rara_<número>). Model = o do WeaponBuilder; Weapon = a arma que
--         ela veste; Shop = de onde sai (o Id da loja)
Config.RareArms = {
	On = true,
	Flat = 0.5,
	Odds = { Raro = { Chance = 0.06, Sure = 15 }, Epico = { Chance = 0.03, Sure = 30 }, Lendario = { Chance = 0.015, Sure = 60 } },
	List = {
		{ Id = "Pastel", Model = "RaraPastel", Weapon = "Chinelo", Rarity = "Raro", Shop = "Pastelaria" },
		{ Id = "Picole", Model = "RaraPicole", Weapon = "TacoMadeira", Rarity = "Raro", Shop = "Sorveteria" },
		{ Id = "Brasa", Model = "RaraBrasa", Weapon = "Chinelo", Rarity = "Epico", Shop = "Posto" },
		{ Id = "Cabra", Model = "RaraCabra", Weapon = "PeDeCabra", Rarity = "Lendario", Shop = "MuseuSol" },
		{ Id = "Galaxia", Model = "RaraGalaxia", Weapon = "Estilingue", Rarity = "Epico", Shop = "Arcade" },
		{ Id = "Cuco", Model = "RaraCuco", Weapon = "TacoAluminio", Rarity = "Epico", Shop = "Relojoaria" },
		{ Id = "Arara", Model = "RaraArara", Weapon = "Pistola", Rarity = "Lendario", Shop = "Joalheria" },
		{ Id = "Porco", Model = "RaraPorco", Weapon = "TacoAluminio", Rarity = "Lendario", Shop = "Cofrao" },
	},
	Rate = 4, -- pedidos ao remoto Arms por segundo por jogador
	Event = "arma_rara", -- Analytics: saiu uma (valor: em quantas entregas; campo: arma)
}

-- CHAMAR AMIGO (Shared/FriendRules, Game/Friends; na tela, FriendSeat e FriendPanel). Amigo do Roblox no mesmo servidor: os dois ganham Each a mais no que
-- entregam roubado das lojas, até Max amigos (o servidor confere a amizade). O dinheiro tirado do cofre de outro jogador fica de fora, como nos outros bônus.
-- Amigo NOVO, que veio pelo convite: quando ele termina a lição, Cookies biscoitos de ouro para cada um, por até PerDay amigos por dia. Só na lição
-- terminada, para uma conta aberta e fechada na hora não valer nada. Mudou um número? O texto do FRIEND_* conta com ele.
Config.Friends = {
	On = true,
	Each = 0.1, Max = 3,
	Cookies = 2, PerDay = 3,
	Retry = 20, Tries = 4, -- o Roblox não respondeu se são amigos: pergunta de novo daqui a tanto (s), tantas vezes
	Tick = 3, -- (s) de quanto em quanto tempo olha se um amigo novo terminou a lição
	Hello = { Size = 104, From = { 1.06, 0.3 }, Rise = 0.16, Time = 0.75, End = 0.42 }, -- na tela: a foto do amigo que chega voando até o MENU (o tamanho, de onde ela sai em partes da tela, quanto a curva sobe, em quanto tempo (s) e com quanto do tamanho ela chega)
	Event = "amigo_junto", -- Analytics: um amigo no mesmo servidor (valor: com quantos ele está agora)
	EventNew = "amigo_novo", -- Analytics: alguém que veio por convite terminou a lição
}
-- a janela do convite: a praia com as quatro cadeiras (a pessoa e até três amigos; Face = a foto de quem senta), a regra, a barra do bônus com a placa de
-- cada amigo (MarkW), o cartão do biscoito e o botão; mais estreita que NarrowW (celular em pé), o botão fica embaixo do cartão
Config.UI.Friends = { W = 790, H = 590, TallH = 716, NarrowW = 700, BeachH = 254, SeatW = 158, SeatH = 194, Face = 92, FaceY = 22, Rim = 9, NameH = 28, RuleH = 30, BarH = 42, MarkW = 96, Cookie = 92, ButtonW = 322, Icon = 92 }

-- A COMUNIDADE (o grupo do Roblox do estúdio) E O LIKE (Shared/ClubRules, Game/Club; na tela, Club, ClubCard e a faixa da janela PRESENTES, com as medidas
-- do Shared/ClubLook). Quem é do grupo ganha Cookies biscoitos de ouro, UMA vez na vida, e Each a mais no que entrega roubado das lojas enquanto for (o
-- servidor confere; o dinheiro tirado do cofre de outro jogador fica de fora, como nos outros bônus). O like não dá nada: o jogo não vê quem curtiu, e a
-- regra do Roblox não deixa dar prêmio por ele. Os dois cartõezinhos vêm depois de uma entrega boa, um por visita, contando a nota rápida
-- (UI.Rate): só o primeiro convite da vida passa na frente dela. Mudou um número? Os textos CLUB_* contam com ele.
Config.Club = {
	On = true,
	Group = 869887016, -- Critter Club Studios
	Cookies = 3, Each = 0.05,
	Invite = { Good = 2, Most = 3 }, -- o convite: a partir de tantas entregas boas na visita, e tantas vezes na vida (cada uma numa visita)
	Like = { After = 900, Most = 2 }, -- o de curtir: a partir de tantos segundos de jogo, somando as visitas, e tantas vezes na vida
	Retry = 3, Tries = 4, -- o Roblox não respondeu se a pessoa é do grupo: pergunta de novo daqui a tanto (s), tantas vezes
	Again = 60, -- (s) ele respondeu que não, ou desistiu: só depois disto o servidor pergunta de novo
	UseRate = 4, -- pedidos ao remoto Club por segundo por jogador
	Event = "comunidade_entrou", -- Analytics: alguém entrou no grupo pela janela do jogo
	EventCard = "comunidade_cartao", -- Analytics: um dos cartõezinhos apareceu (valor: quantas vezes ela já viu; campo cartao: comunidade ou curtir)
}

Config.UI.Kit.Windows.Admin = { "#FFB31A", "dis_coroa", "EmblemaCoroa" } -- o PAINEL DO DONO: a cor da faixa e o desenho (os números dele moram no Shared/AdminRules)

-- >>> VIZINHOS (Shared/NeighborRules, Game/Neighbors e Game/NeighborStore): com pouca gente no servidor, algumas vagas da praça viram a casa de jogadores de
-- verdade que estão fora do jogo, com o nome no portão. Dá para invadir e para se vingar. Quem está fora não perde nada: o dinheiro da invasão é do jogo.
--   Store, Notes   os dois DataStores (o nome é para sempre): a ficha do que se vê da rua, guardada quando a pessoa sai; e o recado de quem invadiu
--   Count          quantas casas com 1, 2, 3... pessoas no servidor; acabou a lista, nenhuma. Sempre sobra pelo menos um terreno livre
--   Roles          quem aparece, na ordem: Aim = quanto a base dele passa (ou não) da sua, em pontos de Weight. Um degrau da máquina vale Weight.Farm
Config.Neighbors = {
	On = false, -- DESLIGADO (dono, 28/12: "Tirar essas casas"): vaga sem jogador fica vazia, e só se invade quem está jogando. true = as casas voltam
	Store = "Vizinhos_v1", Notes = "VizinhosRecados_v1",
	Count = { 3, 3, 2, 2, 1 },
	Roles = { { Id = "Melhor", Aim = 9 }, { Id = "Parecido", Aim = 0 }, { Id = "Fraco", Aim = -12 } } :: { { Id: string, Aim: number } },
	Weight = { Farm = 10, House = 6, Fence = 4, Tier = 3, Dog = 2, Guard = 2 } :: { [string]: number },
	Among = 4, -- sorteia um entre os tantos mais certos para a vaga: nem todo servidor tem os mesmos vizinhos
	Keep = 30, Days = 21, -- cada nível de máquina guarda as últimas tantas casas, por tantos dias
	Every = 600, -- (s) quem está jogando também é guardado de tanto em tanto, caso o servidor caia
	Reads = 3, Cache = 300, -- leituras do DataStore por busca, e por quanto tempo (s) o que foi lido vale
	Tick = 2, First = 1, Gap = 1.4, -- (s) o passo do servidor; a espera depois que alguém entra ou sai; e de uma casa à outra
	Again = 45, -- (s) não achou vizinho: procura de novo
	PerDay = 6, -- vizinhos por dia para cada pessoa, e cada um uma vez só
	Swap = 300, -- (s) a casa que todo mundo daqui já invadiu hoje fica mais isto e troca de dono, com ninguém por perto
	Near = 34, -- (studs) "por perto": da beira do terreno
	Pile = 0.6, -- a pilha de dinheiro que se vê no cofre dele: esta parte do que caberia. É só enfeite: ninguém sabe (nem leva) o que ele tem
	Recados = 5, -- quantos recados esperam por quem está fora
	-- a placa do portão (PlotBuilder), do lado esquerdo do caminho e virada para ele: At = do meio do portão, em studs (x para a direita de quem chega, z para a
	-- praça); W, H, Y = a tábua e a altura do meio dela; Tag = a plaquinha "saiu pro rolê" (x, y, largura, altura); Body = a caixa que não deixa atravessar
	Plate = {
		At = { -11, 2.7 }, Yaw = 9, W = 7.6, H = 3.1, Y = 4.4,
		Tag = { 0.5, 2.1, 3.7, 0.8 }, Tilt = -4, Body = { 7.8, 7, 0.7 },
		Ink = { 28, 82, 168 }, Paper = { 252, 249, 240 }, TagInk = { 96, 54, 22 },
		Far = 120, -- (studs) de mais longe que isto, a escrita some
	},
	Event = "vizinho", -- Analytics: invadiu um vizinho (valor: quanto levou; campo: a zona que pagou)
	EventRevenge = "vizinho_vinganca", -- Analytics: a vingança num vizinho pagou (valor: o extra)
}
-- <<< VIZINHOS

-- Os seis seguranças das lojas ricas: o trio do fliperama (Eletrônicos) e o trio de mordomos (Joalheria). Os modelos são do art/blender/SegurancasElite.py e
-- o jeito de cada um se mexer é do Shared/EliteClips. É uma ficha como a dos ladrões (Config.RivalLook), e mais:
--   Kind    de que loja é (Config.Guards)
--   Calm, Angry   a sobrancelha de sempre e a de bravo (que começa escondida)
--   Hat     o que voa da cabeça de quem cai
--   Tool    onde fica o cabo da arma no boneco em pé, e o giro dela: a arma já vem no modelo, presa na mão direita
--   Swing   o som do golpe (Config.Sounds)
--   Skip    os três de uma loja dividem um modelo: os rótulos dos outros dois, que este não veste (feito logo abaixo da ficha)
Config.EliteLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- PIXEL: comprido e curvado, o headset gigante, os óculos de realidade virtual na testa e o teclado feito taco
			Id = "Eletronicos1", Kind = "Eletronicos", Name = "Pixel", Model = "EliGamer", Scale = { 1.2, 0.82 }, Head = 0.98,
			Eyes = true, Wink = { "HeadPisca1", "HeadPiscaRisco1" }, Scream = "HeadBoca1", Calm = { "HeadSobra1" }, Angry = { "HeadBrava1" }, Hat = { "HeadFone1", "HeadLuz1" },
			Colors = { Skin = { 250, 214, 184 }, Shirt = { 84, 52, 150 }, Cuff = { 44, 188, 194 }, Pants = { 44, 38, 74 }, Shoes = { 255, 255, 255 }, Sole = { 168, 224, 60 } },
			Wear = { Fore = { "Antebraco", "Cuff" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 135, 0 } }, Swing = { Sound = "Hit_TacoMadeira", Volume = 0.5, Speed = 1.25 }, Skip = {} :: { string },
		},
		{ -- BATERIA: largo e bochechudo, o gorro com antena, a pilha gigante nas costas e o joystick no fio
			Id = "Eletronicos2", Kind = "Eletronicos", Name = "Bateria", Model = "EliGamer", Scale = { 0.98, 1.26 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca2", "HeadPiscaRisco2" }, Scream = "HeadBoca2", Calm = { "HeadSobra2" }, Angry = { "HeadBrava2" }, Hat = { "HeadGorro2", "HeadLuz2" },
			Colors = { Skin = { 166, 108, 74 }, Shirt = { 84, 52, 150 }, Cuff = { 44, 188, 194 }, Pants = { 44, 38, 74 }, Shoes = { 255, 255, 255 }, Sole = { 168, 224, 60 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Fore = { "Antebraco", "Cuff" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { 180, 0, 0 } }, Swing = { Sound = "Hit_Soco", Volume = 0.55, Speed = 0.9 }, Skip = {} :: { string },
		},
		{ -- BUGADA: pequena, os dois coques de orelha de robô, os óculos redondos, a jaqueta arrastando e o pau de selfie
			Id = "Eletronicos3", Kind = "Eletronicos", Name = "Bugada", Model = "EliGamer", Scale = { 0.8, 0.92 }, Head = 1.1,
			Eyes = true, Wink = { "HeadPisca3", "HeadPiscaRisco3" }, Scream = "HeadBoca3", Calm = { "HeadSobra3" }, Angry = { "HeadBrava3" }, Hat = { "HeadCoque3", "HeadElastico3", "HeadOculos3" },
			Colors = { Skin = { 238, 182, 142 }, Shirt = { 84, 52, 150 }, Cuff = { 44, 188, 194 }, Pants = { 44, 38, 74 }, Shoes = { 255, 255, 255 }, Sole = { 168, 224, 60 } },
			Wear = { Fore = { "Antebraco", "Cuff" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, -45, 0 } }, Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 1.2 }, Skip = {} :: { string },
		},
		{ -- JARBAS: comprido e de nariz em pé, o monóculo, o bigodinho e a bandeja com a taça que nunca cai
			Id = "Joalheria1", Kind = "Joalheria", Name = "Jarbas", Model = "EliMordomo", Scale = { 1.22, 0.8 }, Head = 0.96,
			Eyes = true, Wink = { "HeadPisca1", "HeadPiscaRisco1" }, Scream = "HeadBoca1", Calm = { "HeadSobra1" }, Angry = { "HeadBrava1" }, Hat = { "HeadPeruca1", "HeadOuro1" },
			Colors = { Skin = { 248, 210, 184 }, Shirt = { 150, 26, 62 }, Pants = { 88, 18, 44 }, Socks = { 250, 248, 244 }, Gloves = { 255, 255, 252 }, Shoes = { 48, 36, 42 }, Sole = { 104, 62, 48 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Socks" }, Mouth = {} },
			Tool = { At = { 1, 1.42, 0 }, Turn = { 180, 0, 0 } }, Swing = { Sound = "Hit_TacoAluminio", Volume = 0.5, Speed = 1.2 }, Skip = {} :: { string },
		},
		{ -- ARMÁRIO: o ombro de dois metros, a cabecinha com o queixo de tijolo, a peruca que não cabe e o castiçal de três velas
			Id = "Joalheria2", Kind = "Joalheria", Name = "Armário", Model = "EliMordomo", Scale = { 1.12, 1.3 }, Head = 0.8,
			Eyes = true, Wink = { "HeadPisca2", "HeadPiscaRisco2" }, Scream = "HeadBoca2", Calm = { "HeadSobra2" }, Angry = { "HeadBrava2" }, Hat = { "HeadPeruca2", "HeadLaco2" },
			Colors = { Skin = { 122, 80, 58 }, Shirt = { 150, 26, 62 }, Pants = { 88, 18, 44 }, Socks = { 250, 248, 244 }, Gloves = { 255, 255, 252 }, Shoes = { 48, 36, 42 }, Sole = { 104, 62, 48 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Socks" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_PeDeCabra", Volume = 0.55, Speed = 0.85 }, Skip = {} :: { string },
		},
		{ -- DUQUESA: pequena e pomposa, a saia-balão, a peruca mais alta que ela com a joia espetada e a sombrinha feita espada
			Id = "Joalheria3", Kind = "Joalheria", Name = "Duquesa", Model = "EliMordomo", Scale = { 0.82, 0.94 }, Head = 1.04,
			Eyes = true, Wink = { "HeadPisca3", "HeadPiscaRisco3" }, Scream = "HeadBoca3", Calm = { "HeadSobra3" }, Angry = { "HeadBrava3" }, Hat = { "HeadPeruca3", "HeadJoia3", "HeadOuro3" },
			Colors = { Skin = { 244, 200, 172 }, Shirt = { 150, 26, 62 }, Pants = { 255, 240, 208 }, Socks = { 250, 248, 244 }, Gloves = { 255, 255, 252 }, Shoes = { 48, 36, 42 }, Sole = { 104, 62, 48 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Socks" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 1.1 }, Skip = {} :: { string },
		},
	},
}
for model, labels in { -- o que há em cada modelo: o número no fim do rótulo é o de quem veste (o do fim do Id)
	EliGamer = {
		"FootLSola1", "FootLTenis1", "FootRSola1", "FootRTenis1", "HandRLuz1", "HandRTecla1", "HandRTeclado1", "HeadAparelho1", "HeadBoca1", "HeadBrava1", "HeadCabelo1", "HeadDente1", "HeadFone1", "HeadLuz1", "HeadOlheira1", "HeadPisca1", "HeadPiscaRisco1", "HeadSobra1", "TorsoGola1", "TorsoLimao1",
		"FootLSola2", "FootLTenis2", "FootRSola2", "FootRTenis2", "HandRControle2", "HandRLuz2", "HeadBoca2", "HeadBochecha2", "HeadBrava2", "HeadCabelo2", "HeadGorro2", "HeadLuz2", "HeadPisca2", "HeadPiscaRisco2", "HeadSobra2", "HipBatata2", "HipPacote2", "TorsoGola2", "TorsoLimao2", "TorsoTampa2",
		"FootLSola3", "FootLTenis3", "FootRSola3", "FootRTenis3", "HandRPau3", "HandRTela3", "HeadBoca3", "HeadBochecha3", "HeadBrava3", "HeadCabelo3", "HeadCoque3", "HeadElastico3", "HeadOculos3", "HeadPisca3", "HeadPiscaRisco3", "HeadSobra3", "HipJaqueta3", "HipLimao3", "TorsoGola3", "TorsoLimao3",
	},
	EliMordomo = {
		"FootLFivela1", "FootRFivela1", "HandRBandeja1", "HandRTaca1", "HandRVinho1", "HeadBigode1", "HeadBoca1", "HeadBrava1", "HeadNariz1", "HeadOuro1", "HeadPeruca1", "HeadPisca1", "HeadPiscaRisco1", "HeadSobra1", "HipCasaca1", "HipGalao1", "TorsoColete1", "TorsoGalao1",
		"FootLFivela2", "FootRFivela2", "HandRCastical2", "HandRChama2", "HandRVela2", "HeadBoca2", "HeadBrava2", "HeadDente2", "HeadLaco2", "HeadPeruca2", "HeadPisca2", "HeadPiscaRisco2", "HeadQueixo2", "HeadSobra2", "HipCasaca2", "HipGalao2", "TorsoCasaca2", "TorsoColete2", "TorsoGalao2",
		"FootLFivela3", "FootRFivela3", "HandRCabo3", "HandRSombrinha3", "HeadBoca3", "HeadBrava3", "HeadJoia3", "HeadOuro3", "HeadPeruca3", "HeadPinta3", "HeadPisca3", "HeadPiscaRisco3", "HeadRuge3", "HeadSobra3", "HipAnagua3", "HipGalao3", "HipSaia3", "TorsoColar3", "TorsoGalao3", "TorsoRenda3",
	},
} :: { [string]: { string } } do
	for _, person in Config.EliteLook.People do
		for _, label in if person.Model == model then labels else {} do
			if string.sub(label, -1) ~= string.sub(person.Id, -1) then
				table.insert(person.Skip, label)
			end
		end
	end
end

-- Os quatro atendentes das lojas grandes (Quiosque, Posto, Eletrônicos e Joalheria), um em cada balcão: a tela é o StarterPlayerScripts/Clerks. Os modelos são do
-- art/blender/AtendentesBarraca.py e o jeito de cada um se mexer é do Shared/VendorClips. É uma ficha como a dos seguranças (sem arma), e mais:
--   Kind    a loja dele
--   Spot    onde ele fica, a partir do meio do balcão: U = para a direita de quem sai da loja, Back = quanto atrás do balcão, Up = quanto o estrado sobe
--   Face    para onde a pessoa fica virada, quando não é direto para a rua (graus, + = para a esquerda dela). O Monsieur Quilate, ao lado do balcão, recebe quem
--           vem pelo tapete do meio da loja; de frente para a rua, o diamante ficaria entre a cara dele e o freguês
--   Props   as peças que só aparecem num trecho de um clipe (segundos do clipe)
--   Beats   o som (baixinho) e a poeirinha de cada momento
Config.VendorLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- DONA NALVA: grandona e feliz, a fruteira no chapéu de palha, o vestido de folha de bananeira, o coco e o abano
			Id = "Quiosque", Kind = "Quiosque", Name = "Dona Nalva", Model = "VenQuiosque", Scale = { 1.36, 1.5 }, Head = 1.4,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" },
			Colors = { Skin = { 150, 94, 62 }, Pants = { 40, 146, 66 }, Shoes = { 255, 112, 44 } },
			Wear = { Torso = { "Barriga", "Skin" }, Arm = { "Braco", "Skin" }, Leg = { "Coxa", "Skin" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Skin", "Chinelo", "Shoes" }, Mouth = {} },
			Spot = { U = 7.4, Back = 1.6, Up = 1.8 },
			Beats = { -- sacode o coco no ouvido (duas vezes), vira de cabeça para baixo e, no susto, o pulo
				{ Kind = "Idle", At = 1.2, Sound = "UiPress", Volume = 0.1, Speed = 0.7 }, { Kind = "Idle", At = 1.7, Sound = "UiPress", Volume = 0.1, Speed = 0.7 },
				{ Kind = "Idle", At = 4.45, Sound = "UiPress", Volume = 0.1, Speed = 0.7 }, { Kind = "Idle", At = 5.15, Sound = "Slip", Volume = 0.08, Speed = 1.5 },
				{ Kind = "Scare", At = 0.05, Sound = "Boing", Volume = 0.18, Speed = 1.3 },
			},
		},
		{ -- ROSINHA: o balcão é um jipe e ela dirige. O Spot põe as mãos no volante dele: mudou o Spot, elas vão junto (VendorClips)
			Id = "Posto", Kind = "Posto", Name = "Rosinha", Model = "VenPosto", Scale = { 1.5, 1.4 }, Head = 1.4,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" },
			Colors = { Skin = { 255, 208, 172 }, Shirt = { 66, 116, 196 }, Pants = { 52, 74, 132 }, Glove = { 255, 204, 48 }, Shoes = { 255, 74, 146 }, Sole = { 255, 252, 244 } },
			Wear = { Torso = { "Tronco", "Shirt" }, Arm = { "Braco", "Shirt" }, Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Glove" }, Leg = { "Coxa", "Pants" }, Shin = { "Canela", "Pants" }, Mouth = {} },
			Spot = { U = -7.6, Back = 2.15, Up = 3.4 },
			Beats = { -- o pneu cantando na freada, a buzina (o queixo, duas vezes), a buzina da cordinha no cumprimento e, no susto, o pulo
				{ Kind = "Idle", At = 3.88, Sound = "Slip", Volume = 0.07, Speed = 1.3 }, { Kind = "Idle", At = 4.88, Sound = "UiDeny", Volume = 0.16, Speed = 0.9 },
				{ Kind = "Idle", At = 5.3, Sound = "UiDeny", Volume = 0.16, Speed = 0.9 }, { Kind = "Greet", At = 0.38, Sound = "UiDeny", Volume = 0.16, Speed = 1.15 },
				{ Kind = "Greet", At = 0.78, Sound = "UiDeny", Volume = 0.16, Speed = 1.15 }, { Kind = "Scare", At = 0.05, Sound = "Boing", Volume = 0.18, Speed = 1.45 },
			},
		},
		{ -- WELLINGTON: vendedor de topete descolorido, um celular em cada mão e outro colado no ombro. Fala em todos ao mesmo tempo e se enrola
			Id = "Eletronicos", Kind = "Eletronicos", Name = "Wellington", Model = "VenEletronicos", Scale = { 1.5, 1.32 }, Head = 1.4,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" },
			Colors = { Skin = { 222, 160, 112 }, Shirt = { 250, 248, 255 }, Pants = { 60, 50, 110 }, Shoes = { 255, 200, 50 }, Sole = { 255, 255, 255 } },
			Wear = { Mouth = {} },
			Spot = { U = 8.0, Back = 1.7, Up = 2.8 },
			Props = { { Label = "HeadToque", Kind = "Idle", From = 6.85, To = 7.42, Grow = true } }, -- os riscos do celular do ombro tocando
			Beats = { -- o do ombro toca (duas vezes), as pistolinhas do cumprimento, o pulo do susto e a foto que ele tira de si mesmo quando levanta
				{ Kind = "Idle", At = 6.87, Sound = "UiEquip", Volume = 0.1, Speed = 1.4 }, { Kind = "Idle", At = 7.14, Sound = "UiEquip", Volume = 0.1, Speed = 1.4 },
				{ Kind = "Greet", At = 0.42, Sound = "UiPress", Volume = 0.12, Speed = 1.2 }, { Kind = "Greet", At = 0.68, Sound = "UiPress", Volume = 0.12, Speed = 1.2 },
				{ Kind = "Greet", At = 0.94, Sound = "UiPress", Volume = 0.14, Speed = 1.35 }, { Kind = "Scare", At = 0.05, Sound = "Boing", Volume = 0.18, Speed = 1.4 },
				{ Kind = "Rise", At = 0.52, Sound = "UiPress", Volume = 0.12, Speed = 1.7 },
			},
		},
		{ -- MONSIEUR QUILATE: magrelo e metido, a cabeça servida na gola de tufos, o monóculo, o bigode de arame e um diamante do tamanho da cabeça na bandeja
			Id = "Joalheria", Kind = "Joalheria", Name = "Monsieur Quilate", Model = "VenJoalheria", Scale = { 1.44, 1.16 }, Head = 1.3, Face = 24,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 255, 222, 196 }, Shirt = { 152, 112, 236 }, Pants = { 84, 54, 156 }, Socks = { 255, 253, 248 }, Gloves = { 255, 253, 248 }, Shoes = { 62, 40, 84 }, Sole = { 255, 196, 60 } },
			Wear = { Arm = { "Braco", "Shirt" }, Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Gloves" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Socks" }, Mouth = {} },
			Spot = { U = 15.8, Back = -9.6, Up = 0 },
			Props = {
				{ Label = "HeadTopete", Kind = "Idle", From = 0, To = 9 }, { Label = "HeadTopete", Kind = "Greet", From = 0, To = 9 }, { Label = "HeadTopete", Kind = "Scare", From = 0, To = 0.35 },
				{ Label = "HeadTopete", Kind = "Rise", From = 0.3, To = 0.48, Grow = true }, { Label = "HeadTopete", Kind = "Rise", From = 0.48, To = 9 },
				{ Label = "HandLBandeja", Kind = "Idle", From = 0, To = 9 }, { Label = "HandLBandeja", Kind = "Greet", From = 0, To = 9 }, { Label = "HandLBandeja", Kind = "Scare", From = 0, To = 0.35 },
				{ Label = "HandLBandeja", Kind = "Rise", From = 0.27, To = 9 },
				{ Label = "HandLTampa", Kind = "Scare", From = 0.35, To = 9 }, { Label = "HandLTampa", Kind = "Hide", From = 0, To = 9 }, { Label = "HandLTampa", Kind = "Peek", From = 0, To = 9 }, { Label = "HandLTampa", Kind = "Rise", From = 0, To = 0.27 },
				{ Label = "HandLDiamante", Kind = "Idle", From = 0, To = 9 }, { Label = "HandLDiamante", Kind = "Greet", From = 0, To = 9 }, { Label = "HandLDiamante", Kind = "Scare", From = 0, To = 0.2 },
				{ Label = "HandLDiamante", Kind = "Rise", From = 0.48, To = 0.6, Grow = true }, { Label = "HandLDiamante", Kind = "Rise", From = 0.6, To = 9 },
				{ Label = "HeadBochecha", Kind = "Scare", From = 0.18, To = 0.28, Grow = true }, { Label = "HeadBochecha", Kind = "Scare", From = 0.28, To = 9 }, { Label = "HeadBochecha", Kind = "Hide", From = 0, To = 9 },
				{ Label = "HeadBochecha", Kind = "Peek", From = 0, To = 9 }, { Label = "HeadBochecha", Kind = "Rise", From = 0, To = 0.5 },
				{ Label = "HandRFlanela", Kind = "Idle", From = 0, To = 4.0 }, { Label = "HandRFlanela", Kind = "Idle", From = 7.35, To = 9 }, { Label = "HandRFlanela", Kind = "Greet", From = 0, To = 9 }, { Label = "HandRFlanela", Kind = "Rise", From = 0.52, To = 9 },
				{ Label = "HandLBrilho", Kind = "Idle", From = 4.2, To = 4.4, Grow = true }, { Label = "HandLBrilho", Kind = "Idle", From = 4.4, To = 4.75 },
			},
			Beats = { -- o bafo na pedra (a nuvenzinha sai da mão que espera ao lado dela: a outra está embaixo da bandeja) e o tlim do brilho; o glup do
				-- diamante e a bandeja batendo na cabeça; e, na volta, o croassã que pula e o diamante cuspido
				{ Kind = "Idle", At = 1.14, Sound = "Throw", Volume = 0.1, Speed = 0.6 }, { Kind = "Idle", At = 1.3, Puff = "RightHand", Color = { 235, 248, 255 } },
				{ Kind = "Idle", At = 4.22, Sound = "UiTab", Volume = 0.16, Speed = 1.9 }, { Kind = "Scare", At = 0.19, Sound = "Hit_Pistola", Volume = 0.22, Speed = 0.55 },
				{ Kind = "Scare", At = 0.35, Sound = "Hit_TacoAluminio", Volume = 0.14, Speed = 0.9 }, { Kind = "Rise", At = 0.3, Sound = "Boing", Volume = 0.1, Speed = 1.7 },
				{ Kind = "Rise", At = 0.48, Sound = "Hit_Pistola", Volume = 0.2, Speed = 1.25 },
			},
		},
	},
}

-- >>> POLÍCIA NOVA (o corpo de cada um) -------------------------------------------------------------------------------------------------------
-- Os cinco policiais da avenida. O corpo é o do povo da rua (mesmo formato do Config.PedestrianLook e do Config.RivalLook: as peças do Body pintadas, mais o
-- modelo só de cada um, art/blender/Policiais.py); o jeito de cada um se mexer é o Shared/PoliceClips. A reserva, sem modelo, é o uniforme de hoje.
--   Kind   quem ele é no Config.Police (Crew e Kinds): igual ao Id
--   Eyes, Wink e Scream   como nos ladrões: o olho é do modelo; Wink = o olho fechado (só aparece na pancada e na queda); Scream = a boca que abre no grito
--   Calm e Angry   as sobrancelhas de sempre e as de quem viu o ladrão: aparece um par de cada vez (o Angry começa invisível)
--   Hat    o que voa da cabeça quando ele cai nocauteado (por baixo tem cabeça: a piada)
--   Tool   a arma já vem no modelo, na mão direita: At = onde fica o cabo no boneco em pé e Turn = o giro dela, em graus (apontada para a frente)
--   Swing  o som do golpe que acerta: um que já existe no Config.Sounds
Config.PoliceLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- o moleque de orelhão: o quepe três números maior, a camisa sobrando, a placa do pintinho e o macarrão de piscina
			Id = "Novato", Kind = "Novato", Name = "Soldado Novato", Model = "PolNovato", Scale = { 0.9, 0.86 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepe", "HeadAba", "HeadBrasao" },
			Colors = { Skin = { 252, 204, 168 }, Shirt = { 36, 122, 246 }, Pants = { 24, 70, 178 }, Socks = { 255, 250, 238 }, Shoes = { 46, 42, 66 }, Sole = { 255, 200, 66 } },
			Wear = { Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Socks" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_Soco", Volume = 0.4, Speed = 1.35 },
		},
		{ -- a girafa: perna e pescoço compridos, o quepinho em cima do rabo de cavalo, o nariz pontudo e o binóculo
			Id = "Magrela", Kind = "Magrela", Name = "Cabo Magrela", Model = "PolMagrela", Scale = { 1.22, 0.8 }, Head = 0.24, -- (a cabeça de verdade, em cima do pescoço comprido, vem no modelo dela)
			Skull = { Up = 1.15, Size = 1.25 }, -- onde ela está, para o "!", as estrelas de tonta e o bafo de quem bufa saírem dali
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepe", "HeadAba", "HeadBrasao" },
			Colors = { Skin = { 190, 126, 84 }, Shirt = { 36, 122, 246 }, Pants = { 24, 70, 178 }, Shoes = { 46, 42, 66 }, Sole = { 255, 200, 66 } },
			Wear = { Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_TacoMadeira", Volume = 0.4, Speed = 1.3 },
		},
		{ -- peito de pombo e perninha fina: o bigode de vassoura, medalhas demais e as dragonas de franja
			Id = "Bigode", Kind = "Bigode", Name = "Tenente Vassoura", Model = "PolBigode", Scale = { 1.02, 0.9 }, Head = 1,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepe", "HeadAba", "HeadBrasao" },
			Colors = { Skin = { 124, 78, 54 }, Shirt = { 36, 122, 246 }, Pants = { 24, 70, 178 }, Gloves = { 255, 250, 238 }, Boots = { 28, 30, 54 }, Sole = { 255, 200, 66 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Gloves" }, Shin = { "Canela", "Boots" }, Foot = { "Tenis", "Boots", "Sola", "Sole" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_TacoAluminio", Volume = 0.35, Speed = 1.25 },
		},
		{ -- a barriga que estourou o botão: o guardanapo no colarinho, o donut de distintivo e a coxinha mordida na mão esquerda
			Id = "Coxinha", Kind = "Coxinha", Name = "Sargento Coxinha", Model = "PolCoxinha", Scale = { 0.97, 1.25 }, Head = 0.98,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepe", "HeadAba", "HeadBrasao" },
			Colors = { Skin = { 248, 196, 156 }, Shirt = { 36, 122, 246 }, Pants = { 24, 70, 178 }, Shoes = { 46, 42, 66 }, Sole = { 255, 200, 66 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_PeDeCabra", Volume = 0.35, Speed = 0.9 },
		},
		{ -- a menor e a mais brava: o coque que furou o quepe, os óculos fundo de garrafa, a bolsa com a algema e o chinelo
			Id = "Lurdinha", Kind = "Lurdinha", Name = "Dona Lurdinha", Model = "PolLurdinha", Scale = { 0.8, 1 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadAba", "HeadBrasao", "HeadCoque", "HeadCaneta", "HeadLente" },
			Colors = { Skin = { 240, 188, 152 }, Shirt = { 206, 226, 255 }, Pants = { 24, 70, 178 }, Socks = { 232, 150, 160 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Fore = { "Antebraco", "Shirt" }, Shin = { "Canela", "Socks" }, Foot = { "Pe", "Socks" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 1 },
		},
	},
}
-- <<< POLÍCIA NOVA ------------------------------------------------------------------------------------------------------------------------

-- >>> A TROPA NOVA (os mesmos cinco, redesenhados) ----------------------------------------------------------------------------------------
-- O corpo liso (Pol2Corpo), a farda azul-noite, azul vivo e ouro, e as três patentes do MESMO boneco: quanto mais longe na avenida, mais brava a farda. Vida,
-- velocidade e dano não mudam. Os Ids são os do PoliceLook: os clipes são os mesmos. Enquanto o modelo novo não chega, fica o de lá (Shared/PoliceDress).
--   Ranks    Zones = a patente de cada zona; Shown = o fim do rótulo do modelo -> as patentes em que a peça aparece (o que não acaba assim está em todas)
--   Dress    por patente, as cores que mudam: Body = as do corpo (as chaves do Colors) e Gear = as das peças, pelo rótulo ou pela cor que ele tem no nome (o rótulo
--            ganha). Assim a mesma malha é azul na rua, preta e aço na tropa e ouro na elite
--   Glow     o que acende quando ele vê o ladrão (CopLights): o olho, a íris, a viseira e a sirene (Red e Blue, uma de cada vez, Flash s cada: menos de três piscadas
--            por segundo). All = todas as patentes; a elite tem o olho de ouro
--   On       false = todo mundo volta ao corpo do PoliceLook
Config.TroopLook = {
	On = true,
	Glow = {
		Flash = 0.3,
		All = { Eye = { 96, 226, 255 }, Iris = { 255, 255, 255 }, Glass = { 96, 226, 255 }, Red = { 255, 36, 48 }, Blue = { 36, 110, 255 } },
		Elite = { Eye = { 255, 190, 30 }, Iris = { 255, 246, 200 } },
	},
	Body = "Pol2Corpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = {},
	Wear = {
		Torso = { "Tronco", "Shirt" }, Hip = { "Quadril", "Pants" }, Arm = { "Manga", "Shirt" }, Fore = { "Antebraco", "Pants", "Punho", "Gold" }, Hand = { "Luva", "Gloves" },
		Leg = { "Coxa", "Pants" }, Shin = { "Canela", "Boots", "Cano", "Gold" }, Foot = { "Bota", "Boots", "Solado", "Gold" }, Mouth = {},
	},
	Ranks = {
		Zones = { "Rua", "Rua", "Rua", "Tropa", "Elite", "Elite" },
		Opening = "Elite", -- a cena de abertura passa no Centro Financeiro
		Shown = { Rua = { "Rua" }, Tropa = { "Tropa" }, Elite = { "Elite" }, Gala = { "Rua", "Elite" }, Farda = { "Rua", "Tropa" } },
	},
	Dress = {
		Tropa = {
			-- bem mais claro que a farda parece: a luz da Cidade Neon escurece tudo e o chão lá é quase preto. A calça de aço e o capacete destacam o corpo; o colete é o escuro
			Body = { Shirt = { 112, 168, 255 }, Pants = { 196, 208, 240 }, Boots = { 140, 158, 220 }, Gold = { 206, 220, 246 } },
			Gear = {
				["2C74FF"] = { 112, 168, 255 }, FFC42E = { 206, 220, 246 }, E28A14 = { 132, 150, 196 },
				["1C203A"] = { 56, 68, 124 }, ["141A42"] = { 74, 90, 158 }, HeadCapaceteTropa = { 128, 146, 212 },
			},
		},
		Elite = {
			Body = { Shirt = { 24, 30, 78 }, Gloves = { 255, 196, 46 } },
			Gear = { ["2C74FF"] = { 24, 30, 78 }, HeadQuepeGala = { 255, 196, 46 }, HeadBrasaoGala = { 92, 214, 255 }, HandRDedos = { 255, 196, 46 }, TorsoGola = { 44, 116, 255 } },
		},
	},
	People = {
		{ -- o cogumelo: o quepe três números maior com a barra de luz, os orelhões, o distintivo do pintinho e o macarrão de piscina
			Id = "Novato", Kind = "Novato", Name = "Soldado Novato", Model = "Pol2Novato", Scale = { 0.9, 0.86 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala", "HeadSireneGala", "HeadGiroGala" },
			Colors = { Skin = { 255, 210, 172 }, Shirt = { 44, 116, 255 }, Pants = { 20, 26, 66 }, Gloves = { 255, 210, 172 }, Boots = { 24, 26, 52 }, Gold = { 255, 196, 46 } },
			Wear = { Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_Soco", Volume = 0.4, Speed = 1.35 },
		},
		{ -- a torre: a gola-luneta, o farol em cima do quepinho, o rabo de cavalo gigante, a meia capa e o binóculo
			Id = "Magrela", Kind = "Magrela", Name = "Cabo Magrela", Model = "Pol2Magrela", Scale = { 1.22, 0.8 }, Head = 0.24, -- (a cabeça de verdade, em cima do pescoço comprido, vem no modelo dela)
			Skull = { Up = 1.3, Size = 1.3 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala", "HeadSireneGala", "HeadGiroGala" },
			Colors = { Skin = { 206, 138, 92 }, Shirt = { 44, 116, 255 }, Pants = { 20, 26, 66 }, Gloves = { 255, 252, 244 }, Boots = { 24, 26, 52 }, Gold = { 255, 196, 46 } },
			Wear = { Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_TacoMadeira", Volume = 0.4, Speed = 1.3 },
		},
		{ -- peito de pombo e perninha fina: o bigode de vassoura, a capa curta e o quepe de asas
			Id = "Bigode", Kind = "Bigode", Name = "Tenente Vassoura", Model = "Pol2Bigode", Scale = { 1.02, 0.9 }, Head = 1,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala" },
			Colors = { Skin = { 150, 94, 62 }, Shirt = { 44, 116, 255 }, Pants = { 20, 26, 66 }, Gloves = { 255, 252, 244 }, Boots = { 24, 26, 52 }, Gold = { 255, 196, 46 } },
			Wear = { Torso = { "Miolo", "Shirt" }, Hip = { "QuadrilFino", "Pants" }, Leg = { "CoxaFina", "Pants" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_TacoAluminio", Volume = 0.35, Speed = 1.25 },
		},
		{ -- a bola: a barriga que abriu a farda, o cinturão de campeão de rodízio, o donut de distintivo e a coxinha gigante na mão esquerda
			Id = "Coxinha", Kind = "Coxinha", Name = "Sargento Coxinha", Model = "Pol2Coxinha", Scale = { 0.97, 1.25 }, Head = 0.98,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala" },
			Colors = { Skin = { 252, 200, 160 }, Shirt = { 44, 116, 255 }, Pants = { 20, 26, 66 }, Gloves = { 252, 200, 160 }, Boots = { 24, 26, 52 }, Gold = { 255, 196, 46 } },
			Wear = { Torso = { "Miolo", "Shirt" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_PeDeCabra", Volume = 0.35, Speed = 0.9 },
		},
		{ -- o sino: o coque de dois andares com o giroflex, os óculos de ouro, o xale de franja, a bolsa com a algema e o chinelo gigante
			Id = "Lurdinha", Kind = "Lurdinha", Name = "Dona Lurdinha", Model = "Pol2Lurdinha", Scale = { 0.8, 1 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" },
			Hat = { "HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala", "HeadBrasao", "HeadCoque", "HeadSirene", "HeadGiro" },
			Colors = { Skin = { 246, 194, 158 }, Shirt = { 44, 116, 255 }, Pants = { 20, 26, 66 }, Gloves = { 246, 194, 158 }, Socks = { 255, 142, 176 }, Gold = { 255, 196, 46 } },
			Wear = { Torso = { "Miolo", "Shirt" }, Shin = { "Canela", "Socks" }, Foot = { "Bota", "Socks" }, Mouth = {} },
			Tool = { At = { 0.99, 1.66, 0 }, Turn = { -90, 0, 0 } },
			Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 1 },
		},
	},
}
-- <<< A TROPA NOVA ------------------------------------------------------------------------------------------------------------------------

-- >>> A FERA DA POLÍCIA (a onça-pintada da tropa) --------------------------------------------------------------------------------------------
-- Uma onça de armadura azul-noite e ouro no lugar de UM dos dois policiais que correm no Bairro Nobre e no Centro Financeiro. Para o servidor ela é esse policial: a
-- mesma vida, velocidade, dano, volta, bote, banana e fumaça. Muda o corpo (BeastBody) e o jeito de se mexer (BeastClips). Enquanto o modelo não chega, fica o policial.
--   Zones    a zona -> qual dos dois policiais dela é a onça
--   Rig      o esqueleto (BeastRig), em studs, com o bicho em pé e o focinho para -Z: { a junta, a mãe, o osso, onde gira }; a que acaba em R tem a do outro lado no
--            espelho. Root = o lugar do HumanoidRootPart, no meio do corpo. Toe e Heel = onde a pata da frente e a de trás encostam no chão, na ponta e no calcanhar. Os mesmos lugares do
--            art/blender/Onca.py: o que muda aqui muda lá
--   On       false = volta o policial
Config.BeastLook = {
	On = true,
	Zones = { [5] = 2, [6] = 2 },
	Rig = {
		Root = { 0, 3, 0.5 },
		Joints = {
			{ "RootJoint", "HumanoidRootPart", "UpperTorso", { 0, 2.5, 1.6 } },
			{ "Spine", "UpperTorso", "LowerTorso", { 0, 2.55, 1.85 } },
			{ "Nape", "UpperTorso", "Head", { 0, 3.5, -0.95 } },
			{ "Jaw", "Head", "Jaw", { 0, 3.66, -1.85 } },
			{ "TailA", "LowerTorso", "TailA", { 0, 2.84, 4.2 } },
			{ "TailB", "TailA", "TailB", { 0, 2.18, 5.88 } },
			{ "FrontR", "UpperTorso", "RightUpperArm", { 0.98, 2.85, 0.02 } },
			{ "ForeR", "RightUpperArm", "RightLowerArm", { 1.08, 1.68, 0.4 } },
			{ "PawR", "RightLowerArm", "RightHand", { 1.1, 0.62, 0.02 } },
			{ "HindR", "LowerTorso", "RightUpperLeg", { 0.9, 2.65, 3.28 } },
			{ "ShankR", "RightUpperLeg", "RightLowerLeg", { 1.07, 1.58, 2.82 } },
			{ "HockR", "RightLowerLeg", "RightFoot", { 1.07, 0.72, 3.58 } },
		},
		Toe = { -1.5, 2.06 }, Heel = { -0.05, 3.1 },
	},
	People = {
		{
			Id = "Onca", Kind = "Onca", Name = "Onça da Tropa", Model = "PolOnca", Scale = { 1, 1 }, Eyes = true, Hat = {}, Wear = { Mouth = {} },
			Swing = { Sound = "DogBite", Volume = 0.5, Speed = 0.7 },
			Voice = { Ready = { Sound = "DogGrowl", Volume = 0.9, Speed = 0.62 }, Down = { Sound = "DogWhine", Volume = 0.6, Speed = 0.7 } }, -- (no lugar do apito)
		},
	},
}
-- <<< A FERA DA POLÍCIA ----------------------------------------------------------------------------------------------------------------------

-- >>> SEGURANÇAS DAS LOJAS PERTO DA PRAÇA (o corpo de cada um) ----------------------------------------------------------------------------
-- As pessoas que tomam conta da Pastelaria, do Quiosque e do Posto, e o reforço que sai pela porta dos fundos: gente que trabalha ali e defende a loja com o
-- que tem na mão. O corpo é o do povo da rua (mesmo formato do Config.PedestrianLook), com o modelo só de cada um (art/blender/SegurancasLoja.py); o jeito de
-- cada um se mexer é o Shared/StaffClips. Vida, dano e velocidade continuam no Config.Guards.
--   Kind   o tipo no Config.Guards (no Posto são dois do mesmo tipo, um de cada jeito)
--   Eyes, Wink, Scream   como nos ladrões rivais: os olhos do modelo, o olho fechado da pancada e a boca que abre no grito
--   Calm, Angry   a sobrancelha de sempre e a de bravo: aparece uma ou a outra
--   Hat    o que voa da cabeça no nocaute (tem cabeça por baixo)
--   Tool   onde fica o cabo do que ele tem na mão direita (no boneco em pé) e o giro, em graus. Swing = o som do golpe
--   Skip   em quem divide o modelo: os rótulos que são só do outro
Config.StaffLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- Pastelaria: redondo, o chapéu inchado e torto, o bigode de farinha e o avental de óleo. Não bate em ninguém: só grita
			Id = "Pasteleiro", Kind = "Pasteleiro", Name = "Seu Pastel", Model = "SegPasteleiro", Scale = { 0.9, 1.22 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadChapeu", "HeadFaixa" },
			Colors = { Skin = { 248, 194, 160 }, Shirt = { 222, 54, 44 }, Pants = { 112, 66, 52 }, Shoes = { 226, 160, 88 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Foot = { "Tenis", "Shoes" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } },
		},
		{ -- Quiosque: o salva-vidas galã, de peito e topete enormes (a onda é peruca), perna fina, a marca da regata no bronzeado e a boia de resgate
			Id = "SalvaVidas", Kind = "SalvaVidas", Name = "Maresia", Model = "SegSalvaVidas", Scale = { 1.2, 0.94 }, Head = 1,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadTopete", "HeadOculos", "HeadOculosLente" },
			Colors = { Skin = { 196, 116, 68 }, Shirt = { 252, 218, 188 }, Pants = { 228, 48, 42 } },
			Wear = { Torso = { "Tronco", "Shirt" }, Arm = { "Braco", "Skin" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Skin" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 0.8 },
		},
		{ -- Posto: o frentista comprido, de boné virado e bigodinho de cavaleiro, com o rodo de limpar vidro feito lança
			Id = "Posto1", Kind = "Posto", Name = "Seu Gasosa", Model = "SegPosto", Scale = { 1.2, 0.84 }, Head = 0.98,
			Eyes = true, Wink = { "HeadPiscaA", "HeadPiscaRisco" }, Scream = "HeadBocaA", Calm = { "HeadSobraA" }, Angry = { "HeadBravaA" }, Hat = { "HeadBoneA", "HeadAbaA" },
			Skip = {
				"HeadPiscaB", "HeadBocaB", "HeadSobraB", "HeadBravaB", "HeadBandanaB", "HeadBolinhaB", "HeadBobeB", "HeadCabeloB", "HeadLacoB", "HeadNarizB",
				"HandRLuvaB", "HandLLuvaB", "HandRBombaB", "HandRBicoB", "HandRMangueiraB",
			},
			Colors = { Skin = { 158, 104, 72 }, Shirt = { 46, 150, 84 }, Pants = { 46, 150, 84 }, Shoes = { 138, 88, 54 }, Sole = { 74, 54, 50 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_TacoMadeira", Volume = 0.5, Speed = 1.25 },
		},
		{ -- Posto: a frentista baixinha e forte, de bandana, trança e luvona, com a pistola da bomba e um pedaço da mangueira
			Id = "Posto2", Kind = "Posto", Name = "Calibra", Model = "SegPosto", Scale = { 0.82, 1.18 }, Head = 1.04,
			Eyes = true, Wink = { "HeadPiscaB", "HeadPiscaRisco" }, Scream = "HeadBocaB", Calm = { "HeadSobraB" }, Angry = { "HeadBravaB" }, Hat = { "HeadBandanaB", "HeadBolinhaB" },
			Skip = {
				"HeadPiscaA", "HeadBocaA", "HeadSobraA", "HeadBravaA", "HeadBoneA", "HeadAbaA", "HeadBigodeA", "HeadNarizA", "HipEstopaA", "HandRRodoA", "HandRBorrachaA",
				"HandREsponjaA", "HandREspumaA",
			},
			Colors = { Skin = { 240, 184, 146 }, Shirt = { 46, 150, 84 }, Pants = { 46, 150, 84 }, Shoes = { 78, 56, 58 }, Sole = { 48, 40, 46 } },
			Wear = { Arm = { "Braco", "Skin" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_PeDeCabra", Volume = 0.45, Speed = 1.2 },
		},
		{ -- o reforço, que estava vendo as câmeras lá atrás e cochilou: o fone torto, a olheira, o cobertor xadrez de capa, uma pantufa de pato e uma bota, a caneca
			-- de café na esquerda e o controle remoto gigante na direita. (Kind "Extra": quem sai pela porta dos fundos, seja qual for a loja)
			Id = "Plantao", Kind = "Extra", Name = "Seu Plantão", Model = "SegPlantao", Scale = { 1.02, 1 }, Head = 1.04,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadFone" },
			Colors = { Skin = { 244, 204, 172 }, Shirt = { 255, 240, 212 }, Pants = { 112, 208, 192 }, Shoes = { 92, 62, 54 }, Sole = { 62, 46, 50 } },
			Wear = { Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_Chinelo", Volume = 0.5, Speed = 1.1 },
		},
	},
}
-- <<< SEGURANÇAS DAS LOJAS PERTO DA PRAÇA -------------------------------------------------------------------------------------------------

-- >>> ATENDENTES DAS LOJAS PEQUENAS --------------------------------------------------------------------------------------------------------
-- Um atrás de cada balcão pequeno, com a cara da loja: fica na mania dele, cumprimenta quem chega e, no assalto, leva um susto, se esconde e espia. O corpo é o do povo
-- da rua (mesmo formato do Config.PedestrianLook), com o modelo só de cada um (art/blender/AtendentesBalcao.py e AtendentesNovos*.py); o jeito de cada um se mexer é o
-- Shared/ClerkClips (o dos seis das lojas novas, o ClerkClipsNew); quem põe na loja e toca é o Clerks (StarterPlayerScripts), com os números do Config.Counter.
--   Kind    a loja (o Id dela)
--   Spot    onde fica: U = para a direita de quem sai da loja, Back = quanto atrás do balcão, Up = quanto sobe do chão (studs)
--   Eyes, Scream   como nos outros: os olhos do modelo e a boca que abre no susto
--   Props   a peça que só aparece num trecho de um clipe (segundos); Grow = ela cresce até o tamanho dela. A hora é a mesma do ClerkClips
--   Beats   o som (um nome do Config.Sounds, baixinho) e a poeirinha de cada momento
-- as Props escritas curto: { "as peças", o clipe, de, até, de, até, ... } vira uma linha por peça e por trecho; growing = as que crescem (Grow)
local function moments(rows: { any }, growing: { any }?): { any }
	local out = {}
	for i, list in { rows, growing or {} } do
		for _, row in list do
			for label in string.gmatch(row[1], "%S+") do
				for k = 3, #row, 2 do
					table.insert(out, { Label = label, Kind = row[2], From = row[k], To = row[k + 1], Grow = i == 2 or nil })
				end
			end
		end
	end
	return out
end
Config.ClerkLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- Padaria: o barrigão, a boina, o lápis na orelha e o bigodão de ponta enfarinhada; bate a farinha das mãos, joga o pãozinho e pega com a boina
			Id = "Padaria", Kind = "Padaria", Name = "Seu Manuel", Model = "AtdPadaria", Scale = { 1.28, 1.34 }, Head = 1.5, Spot = { U = 2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 248, 192, 152 }, Shirt = { 255, 250, 240 }, Pants = { 74, 84, 116 }, Shoes = { 96, 62, 48 }, Sole = { 62, 44, 42 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Mouth = {} },
			Props = moments({
				{ "HandRPao", "Idle", 1.76, 3.2, 5.44, 6.2 }, { "RootPao", "Idle", 3.56, 3.68 },
				{ "RootPaoB", "Idle", 3.68, 3.74 }, { "RootPaoC", "Idle", 3.74, 3.8 }, { "HeadPao", "Idle", 3.8, 5.44 }, { "HeadPisca HeadPiscaRisco", "Idle", 4.3, 5.06 },
			}, { { "RootPao", "Idle", 3.2, 3.56 } }),
			Beats = {
				{ Kind = "Idle", At = 0.42, Puff = "RightHand" }, { Kind = "Idle", At = 0.72, Puff = "RightHand" }, { Kind = "Idle", At = 1.02, Puff = "RightHand" },
				{ Kind = "Greet", At = 0.3, Puff = "RightHand" },
			},
		},
		{ -- Sorveteria: três bolas na cabeça (dois coques e o chapéu de sorvete derretendo), a casquinha numa mão e a colherona na outra; lambe e congela o cérebro
			Id = "Sorveteria", Kind = "Sorveteria", Name = "Sandrinha", Model = "AtdSorveteria", Scale = { 1.24, 1.14 }, Head = 1.5, Spot = { U = -2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 206, 138, 96 }, Shirt = { 255, 132, 172 }, Pants = { 128, 226, 188 }, Shoes = { 255, 250, 244 }, Sole = { 255, 132, 172 } },
			Wear = { Arm = { "Manga", "Pants" }, Leg = { "Coxa", "Skin" }, Shin = { "Canela", "Skin" }, Mouth = {} },
			Props = moments({
				{ "HeadLingua", "Idle", 1.08, 1.8 }, { "HeadPisca HeadPiscaRisco", "Idle", 1.88, 2.42 }, { "HeadGelo HeadDentes", "Idle", 2.74, 4.46 },
				{ "HeadPisca HeadAperto", "Idle", 2.8, 4.42 },
			}, { { "HeadGelo", "Idle", 2.5, 2.74 } }),
			Beats = { -- o frio sai da casquinha; quando passa, das duas mãos na testa (da cabeça, a nuvem nasceria dentro dela e ninguém veria)
				{ Kind = "Idle", At = 2.5, Puff = "LeftHand", Color = { 190, 232, 255 } },
				{ Kind = "Idle", At = 4.38, Puff = "LeftHand", Color = { 190, 232, 255 } }, { Kind = "Idle", At = 4.38, Puff = "RightHand", Color = { 190, 232, 255 } },
			},
		},
		{ -- Brinquedos: o boné de hélice, a gravata enorme e, na mão esquerda, o fantoche de meia que é a cara dele; os dois discutem e o fantoche morde o narigão
			Id = "Brinquedos", Kind = "Brinquedos", Name = "Tio Pipo", Model = "AtdBrinquedos", Scale = { 1.34, 1.2 }, Head = 1.46, Spot = { U = -2.2, Back = 1.6, Up = 0.9 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 252, 204, 170 }, Shirt = { 255, 244, 222 }, Pants = { 58, 74, 132 }, Shoes = { 142, 86, 54 }, Sole = { 84, 54, 44 } },
			Wear = { Mouth = {} },
			Props = moments({ -- a boca do fantoche é a mão que abre (HandLFala e HandLQueixo); a dele é a HeadFala
				{ "HandLFala HandLQueixo", "Idle", 0.22, 0.36, 0.5, 0.62, 0.78, 1, 2.24, 2.36, 2.5, 2.62, 2.76, 2.88, 3.04, 3.3, 3.52, 3.7, 6.74, 6.9 },
				{ "HandLFala HandLQueixo", "Greet", 0.3, 0.44, 0.58, 0.7, 0.84, 1.02 }, { "HandLFala HandLQueixo", "Scare", 0.05, 0.5 },
				{ "HandLFala HandLQueixo", "Peek", 0.62, 0.8, 1.5, 1.7 },
				{ "HeadFala", "Idle", 1.2, 1.34, 1.48, 1.6, 1.76, 1.96, 2.37, 2.49, 2.63, 2.75, 2.89, 3.03, 3.2, 3.5, 3.72, 4.94 },
				{ "HeadPisca HeadPiscaRisco", "Idle", 5.5, 6.5 },
			}),
		},
		{ -- Arcade: o cabelão descolorido com um olho só de fora, o moletom e o fone no pescoço; não larga o videogame, e a bola de chiclete cresce até estourar na cara
			Id = "Arcade", Kind = "Arcade", Name = "Cabelo", Model = "AtdArcade", Scale = { 1.26, 1.1 }, Head = 1.5, Spot = { U = -2.9, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 240, 178, 136 }, Shirt = { 255, 120, 46 }, Pants = { 62, 56, 96 }, Shoes = { 255, 250, 244 }, Sole = { 40, 206, 214 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Mouth = {} },
			Props = moments({
				{ "HeadTedio", "Idle", 0, 3.2, 6.75, 8 }, { "HeadTedio", "Greet", 0, 1.3 }, { "HeadChiclete", "Idle", 3.7, 4.08 },
				{ "HeadGrude", "Idle", 4.08, 5.62 }, { "HandLGrude", "Idle", 5.62, 6.42 }, { "HeadPisca HeadPiscaRisco", "Idle", 4.74, 4.94, 5.36, 5.9 },
			}, { { "HeadChiclete", "Idle", 1.9, 3.7 } }),
			Beats = {
				{ Kind = "Idle", At = 4.08, Sound = "GiftPum", Volume = 0.25, Speed = 1.6 },
				{ Kind = "Idle", At = 4.08, Puff = "LeftHand", Color = { 255, 150, 204 } }, { Kind = "Idle", At = 4.08, Puff = "RightHand", Color = { 255, 150, 204 } },
			},
		},
		{ -- Relojoaria: as duas nuvens de cabelo, a lupa com o olho enorme, o colete com a corrente e o relógio de bolso; cochila em pé e o cuco que mora no bolso acorda ele
			Id = "Relojoaria", Kind = "Relojoaria", Name = "Seu Tique", Model = "AtdRelojoaria", Scale = { 1.18, 1.16 }, Head = 1.56, Spot = { U = -3.1, Back = 1.6, Up = 0.5 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 252, 206, 178 }, Shirt = { 255, 250, 238 }, Pants = { 104, 74, 66 }, Shoes = { 74, 48, 44 }, Sole = { 48, 34, 36 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Mouth = {} },
			Props = moments({
				{ "HeadPisca HeadPiscaRisco", "Idle", 3.7, 5.36 },
				{ "TorsoMola TorsoCuco TorsoCucoBico TorsoCucoOlho", "Idle", 5.4, 5.62, 5.83, 6.02, 6.23, 6.42 },
			}, { { "TorsoMola TorsoCuco TorsoCucoBico TorsoCucoOlho", "Idle", 5.3, 5.4, 5.74, 5.83, 6.14, 6.23 } }),
			Beats = { { Kind = "Idle", At = 5.3, Sound = "GiftPru", Volume = 0.25, Speed = 1.7 }, { Kind = "Idle", At = 5.74, Sound = "GiftPru", Volume = 0.25, Speed = 1.5 } },
		},
		-- os das seis lojas que vieram depois (art/blender/AtendentesNovos*.py; o jeito é o Shared/ClerkClipsNew)
		{ -- Pata Suja: o capacete e a barba de espuma, o avental com a pata e o pato mascarado que mora na cabeça; lava o sovaco com a escova dos cachorros, se sacode e fom!
			Id = "PetShop", Kind = "PetShop", Name = "Zeca Espuma", Model = "AtdPetShop", Scale = { 1.28, 1.16 }, Head = 1.5, Spot = { U = -2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 226, 158, 112 }, Shirt = { 58, 146, 168 }, Pants = { 74, 84, 116 }, Glove = { 252, 122, 156 }, Shoes = { 255, 208, 60 }, Sole = { 255, 138, 44 } },
			Wear = { Fore = { "Antebraco", "Skin" }, Hand = { "Mao", "Glove" }, Mouth = {} },
			Props = moments({
				{ "HeadLingua", "Idle", 2.64, 4.06 }, { "HeadLingua", "Greet", 0.24, 1.3 }, { "HeadPisca HeadPiscaRisco", "Idle", 2.64, 4.06 }, { "RootGotas", "Idle", 3.1, 4.06 },
				{ "HeadBicoFom", "Idle", 5.98, 6.16, 6.42, 6.6 },
			}, { { "RootGotas", "Idle", 2.66, 3.1 } }),
			Beats = {
				{ Kind = "Idle", At = 1.0, Puff = "RightHand", Color = { 236, 248, 255 } }, { Kind = "Idle", At = 1.84, Puff = "RightHand", Color = { 236, 248, 255 } },
				{ Kind = "Idle", At = 5.98, Sound = "Boing", Volume = 0.2, Speed = 2.2 }, { Kind = "Idle", At = 6.42, Sound = "Boing", Volume = 0.2, Speed = 2.4 },
			},
		},
		{ -- Onda Braba: o cabelão queimado de sol, a marca dos óculos e o hang loose; passa parafina no balcão, surfa na onda que só ele vê, quase cai e ajeita o cabelo
			Id = "Surf", Kind = "Surf", Name = "Parafina", Model = "AtdSurf", Scale = { 1.32, 1.12 }, Head = 1.5, Spot = { U = 2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 204, 114, 74 }, Shirt = { 34, 138, 200 }, Pants = { 255, 108, 80 }, Shoes = { 204, 114, 74 }, Sole = { 96, 204, 206 } },
			Wear = { Arm = { "Braco", "Skin" }, Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Skin" }, Mouth = {} },
			Props = moments({ -- a pálpebra pesada só levanta no quase tombo e no assalto
				{ "HeadPreguica", "Idle", 0, 4.12, 5.26, 8 }, { "HeadPreguica", "Greet", 0, 1.4 }, { "HeadPreguica", "Rise", 0.46, 0.9 },
				{ "RootRespingo", "Idle", 4.96, 5.3 }, { "HeadPisca HeadPiscaRisco", "Idle", 6.1, 7.1 },
			}, { { "RootRespingo", "Idle", 4.56, 4.96 } }),
			Beats = { { Kind = "Idle", At = 4.12, Sound = "Slip", Volume = 0.2, Speed = 1.2 } },
		},
		{ -- Osso Duro: a arqueóloga coberta de pó, com os óculos no capacete; espana o ossinho, o pó sobe no nariz, ela espirra e some na nuvem
			Id = "Fosseis", Kind = "Fosseis", Name = "Dra. Poeira", Model = "AtdFosseis", Scale = { 1.2, 1.12 }, Head = 1.54, Spot = { U = -2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 226, 186, 136 }, Shirt = { 240, 214, 166 }, Pants = { 122, 86, 62 }, Glove = { 176, 104, 56 }, Shoes = { 96, 62, 48 }, Sole = { 62, 44, 42 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Glove" }, Mouth = {} },
			Props = moments({
				{ "HeadPisca HeadPiscaRisco", "Idle", 3.0, 3.86 }, { "HeadEspirro", "Idle", 3.3, 3.86 }, { "RootPo", "Idle", 3.7, 4.86 },
			}, { { "RootPo", "Idle", 3.4, 3.7 } }),
			Beats = {
				{ Kind = "Idle", At = 1.12, Puff = "RightHand", Color = { 248, 230, 196 } }, { Kind = "Idle", At = 1.6, Puff = "RightHand", Color = { 248, 230, 196 } },
				{ Kind = "Idle", At = 2.08, Puff = "RightHand", Color = { 248, 230, 196 } }, { Kind = "Idle", At = 3.36, Sound = "TossDust", Volume = 0.25, Speed = 1.3 },
			},
		},
		{ -- Pé de Vento: o patinador do cabelão redondo, com o tênis de asinha preso no cadarço como um balão; dança, o tênis quer ir embora, ele puxa de volta e dá um laço no ar
			Id = "Tenis", Kind = "Tenis", Name = "Rolimã", Model = "AtdTenis", Scale = { 1.32, 1.06 }, Head = 1.46, Spot = { U = 2.6, Back = 1.6, Up = 0.4 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 206, 144, 102 }, Shirt = { 246, 222, 184 }, Pants = { 72, 64, 132 }, Shoes = { 226, 90, 68 }, Sole = { 246, 222, 184 } },
			Wear = { Leg = { "Bermuda", "Pants" }, Shin = { "Canela", "Sole" }, Mouth = {} },
			Props = moments({ { "RootLaco", "Idle", 5.5, 7.1 }, { "HeadPisca HeadPiscaRisco", "Idle", 5.96, 6.5 } }, { { "RootLaco", "Idle", 4.9, 5.5 } }),
			Beats = { { Kind = "Idle", At = 2.42, Sound = "GiftAsas", Volume = 0.2, Speed = 1.4 }, { Kind = "Idle", At = 7.1, Puff = "RightHand", Color = { 180, 236, 214 } } },
		},
		{ -- Trem Velho: a cartola que virou casa de rato, o bigodão e o roupão de veludo; espana o monóculo, o olho enorme dá de cara com você, e ele dorme em pé espanando
			Id = "Antiquario", Kind = "Antiquario", Name = "Seu Ferrugem", Model = "AtdAntiquario", Scale = { 1.2, 1.24 }, Head = 1.56, Spot = { U = -2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 250, 200, 164 }, Shirt = { 244, 230, 204 }, Pants = { 96, 68, 58 }, Shoes = { 146, 38, 58 }, Sole = { 226, 168, 62 }, Manto = { 146, 38, 58 } },
			Wear = { Arm = { "Braco", "Manto" }, Fore = { "Antebraco", "Manto" }, Mouth = {} },
			Props = moments({ { "HeadOlhao HeadPupilao", "Idle", 1.52, 3.5 }, { "HeadPisca HeadPiscaRisco", "Idle", 0.5, 1.52, 3.5, 3.62, 5.0, 6.74 } }),
			Beats = {
				{ Kind = "Idle", At = 0.72, Puff = "RightHand" }, { Kind = "Idle", At = 1.2, Puff = "RightHand" },
				{ Kind = "Idle", At = 6.74, Puff = "RightHand" }, { Kind = "Idle", At = 6.74, Sound = "Boing", Volume = 0.2, Speed = 1.5 },
			},
		},
		{ -- Moeda Forte: a viseira de caixa, os óculos de fundo de garrafa e os quatro fios de cabelo; molha o dedo, conta as notas atrás do vidro, se perde e começa de novo
			Id = "Cambio", Kind = "Cambio", Name = "Seu Troco", Model = "AtdCambio", Scale = { 1.3, 1.08 }, Head = 1.5, Spot = { U = 2.6, Back = 1.6, Up = 0 },
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca",
			Colors = { Skin = { 244, 196, 160 }, Shirt = { 236, 240, 236 }, Pants = { 52, 60, 66 }, Shoes = { 44, 40, 46 }, Sole = { 30, 28, 34 } },
			Wear = { Fore = { "Antebraco", "Shirt" }, Mouth = {} },
			Props = moments({ -- a nota levantada, uma por uma
				{ "HandLNota", "Idle", 0.8, 0.98, 1.06, 1.24, 1.32, 1.5, 1.58, 1.76, 1.84, 2.02, 2.76, 2.94, 3.08, 3.26, 3.44, 3.66 }, { "HeadPisca HeadPiscaRisco", "Idle", 5.56, 6.3 },
			}),
		},
	},
}
-- <<< ATENDENTES DAS LOJAS PEQUENAS --------------------------------------------------------------------------------------------------------

-- >>> O PEDREIRO DO CAFÉ --------------------------------------------------------------------------------------------------------------------
-- A placa do fim da avenida diz "NOVAS ZONAS, em breve (se o pedreiro vier)", e o papel nela, "Fui tomar café. Volto já!". Ele está ali embaixo, tomando o café. É um
-- atendente sem loja: a mesma ficha do Config.ClerkLook, com Place = { x, chão, z, para onde olha (graus) } no lugar do Spot. O modelo é o art/blender/Pedreiro.py (o que
-- começa por Stand é o canto dele, e fica no chão), o jeito é o Shared/WorksClips e quem põe na calçada e toca é o Clerks.
Config.WorksLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- baixinho, barrigudo e bigodudo, no balde virado: enche a caneca, assopra, toma, olha a hora e derrama tudo no pé do chinelo. Chegou alguém: esconde a caneca
			-- nas costas (o vapor entrega) e trabalha no ar
			Id = "Pedreiro", Kind = "Obra", Name = "Seu Pedro", Model = "ObrPedreiro", Scale = { 0.9, 1.1 }, Head = 1.2, Place = { 1477.3, 0.3, 26.6, 90 },
			Eyes = true, Wink = { "HeadPisca" }, Scream = "HeadFala",
			Colors = { Skin = { 200, 130, 86 }, Shirt = { 246, 242, 230 }, Pants = { 58, 104, 170 }, Glove = { 240, 206, 148 }, Shoes = { 60, 190, 90 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Arm = { "Braco", "Skin" }, Hand = { "Mao", "Glove" }, Foot = { "Pe", "Skin", "Chinelo", "Shoes" }, Mouth = {} },
			Props = moments({
				{ "HandRTermica HandRTampa RootColher", "Idle", 0, 9 }, { "HandRFio", "Idle", 0.6, 1.24 }, { "HandLVapor", "Idle", 1.1, 1.98 }, { "HeadPisca", "Idle", 2.46, 3.86 },
				{ "HandLJorro", "Idle", 4.6, 5 }, { "HandRTermica HandRTampa", "Greet", 0, 0.3, 1.96, 9 }, { "HandLVapor", "Greet", 0.3, 1.9 }, { "HandRColher", "Greet", 0.62, 1.67 },
				{ "RootColher", "Greet", 0, 0.62, 1.67, 9 }, { "HandRTermica HandRTampa RootColher", "Scare", 0, 9 }, { "HandRTermica HandRTampa RootColher", "Hide", 0, 9 },
				{ "HandRTermica HandRTampa RootColher", "Peek", 0, 9 }, { "HandRTermica HandRTampa RootColher", "Rise", 0, 9 },
			}, { { "HandRFio", "Idle", 0.48, 0.6 }, { "HandLJorro", "Idle", 4.42, 4.6 } }),
			Beats = { { Kind = "Idle", At = 1.98, Puff = "LeftHand" }, { Kind = "Greet", At = 0.06, Sound = "Boing", Volume = 0.2, Speed = 1.6 } },
		},
	},
}
-- <<< O PEDREIRO DO CAFÉ --------------------------------------------------------------------------------------------------------------------

-- >>> SEGURANÇAS DA CASA (o corpo de cada um) --------------------------------------------------------------------------------------------
-- Os cinco que a pessoa compra para tomar conta da casa dela (Config.Guards, de CasaZe a CasaCavaleiro): as mesmas pessoas de sempre, agora no corpo redondo do
-- povo da rua (mesmo formato do Config.PedestrianLook), com o modelo só de cada um (art/blender/SegurancasCasa.py); o jeito de cada um se mexer é o
-- Shared/KeeperClips. Vida, dano e velocidade continuam no Config.Guards, e a mania de cada um tem os tempos do Shared/KeeperActs.
--   Eyes, Wink, Scream   como nos ladrões rivais: os olhos do modelo, o olho fechado da pancada e a boca que abre no grito
--   Calm, Angry   a sobrancelha de sempre e a de bravo: aparece uma ou a outra
--   Hat    o que voa da cabeça no nocaute (tem cabeça por baixo)
--   Tool   onde fica o cabo do que ele tem na mão direita (no boneco em pé) e o giro, em graus. Swing = o som do golpe
Config.KeeperLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{ -- o porteiro dorminhoco: o quepe torto, o bigodão branco, a pança que abriu a camisa, o molho de chaves e a lanternona (que ele usa de porrete)
			Id = "Ze", Kind = "CasaZe", Name = "Seu Zé", Model = "CasZe", Scale = { 0.88, 1.15 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadQuepe", "HeadPala", "HeadCordao" },
			Colors = { Skin = { 217, 160, 116 }, Shirt = { 140, 196, 242 }, Pants = { 51, 68, 127 }, Shoes = { 112, 66, 48 }, Sole = { 62, 42, 40 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_TacoMadeira", Volume = 0.5, Speed = 1.1 },
		},
		{ -- a vovó do chinelo: o coque de grampos cruzados, os óculos de gatinho, o avental de coração, a saia rodada e a pantufa de coelho
			Id = "Neide", Kind = "CasaNeide", Name = "Dona Neide", Model = "CasNeide", Scale = { 0.8, 0.94 }, Head = 1.06,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadCoque", "HeadGrampo" },
			Colors = { Skin = { 255, 214, 180 }, Shirt = { 240, 82, 126 }, Pants = { 201, 53, 98 } },
			Wear = { Torso = { "Barriga", "Shirt" }, Arm = { "Braco", "Skin" }, Leg = { "Coxa", "Skin" }, Shin = { "Canela", "Skin" }, Foot = { "Pe", "Skin" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_Chinelo", Volume = 0.55, Speed = 1 },
		},
		{ -- o segurança de balada: o ombro de armário, o terno que não cabe, os óculos na ponta do nariz, o cordão com cadeado e a perna que ele esqueceu de treinar. O
			-- branco é o punho da camisa e a meia; bate com a mão aberta e com a barriga (por isso não tem arma)
			Id = "Tonhao", Kind = "CasaTonhao", Name = "Tonhão", Model = "CasTonhao", Scale = { 1.22, 1.1 }, Head = 0.92,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadOculos", "HeadBrilho" },
			Colors = { Skin = { 201, 138, 94 }, Shirt = { 46, 45, 66 }, Pants = { 46, 45, 66 }, Shoes = { 23, 22, 31 }, White = { 250, 250, 252 } },
			Wear = { Arm = { "Braco", "Shirt" }, Fore = { "Antebraco", "White" }, Shin = { "Canela", "White" }, Foot = { "Pe", "Shoes" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_Soco", Volume = 0.6, Speed = 0.9 },
		},
		{ -- o lutador mascarado: a capa de gola alta, a crista de raio, o cinturão de campeão, o punho enfaixado e a bota de cadarço. Skin é a máscara (a cabeça do corpo
			-- pintada de azul) e a munhequeira; a pele dele é a Shirt, porque ele luta sem camisa. A máscara nunca sai: nada voa quando ele cai
			Id = "Trovao", Kind = "CasaTrovao", Name = "El Trovão", Model = "CasTrovao", Scale = { 1.04, 1.24 }, Head = 1.02,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = {},
			Colors = { Skin = { 37, 99, 255 }, Shirt = { 169, 104, 63 }, Pants = { 37, 99, 255 }, Shoes = { 255, 217, 31 }, Sole = { 246, 243, 236 } },
			Wear = { Arm = { "Braco", "Shirt" }, Hand = { "Mao", "Shirt" }, Shin = { "Canela", "Shoes" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_Soco", Volume = 0.65, Speed = 1.05 },
		},
		{ -- a armadura inteira e, dentro dela, um ruivo dentuço de cabelo amassado: o elmo de penacho voa quando ele cai. O coxote e a canela são do corpo, em ouro; o escudo vai
			-- no antebraço esquerdo e o martelão (um batedor de bife gigante) na mão direita
			Id = "Cavaleiro", Kind = "CasaCavaleiro", Name = "Cavaleiro Dourado", Model = "CasCavaleiro", Scale = { 1.2, 1.16 }, Head = 1,
			Eyes = true, Wink = { "HeadPisca", "HeadPiscaRisco" }, Scream = "HeadBoca", Calm = { "HeadSobra" }, Angry = { "HeadBrava" }, Hat = { "HeadElmo", "HeadBeirada", "HeadFresta", "HeadPena" },
			Colors = { Skin = { 234, 184, 146 }, Shirt = { 78, 31, 163 }, Pants = { 78, 31, 163 }, Shoes = { 208, 128, 30 }, Boots = { 247, 183, 48 }, Gloves = { 208, 128, 30 } },
			Wear = { Arm = { "Manga", "Shirt" }, Fore = { "Antebraco", "Gloves" }, Hand = { "Mao", "Gloves" }, Leg = { "Bermuda", "Boots" }, Shin = { "Canela", "Boots" }, Foot = { "Pe", "Shoes" }, Mouth = {} },
			Tool = { At = { 1, 1.65, 0 }, Turn = { -90, 0, 0 } }, Swing = { Sound = "Hit_TacoAluminio", Volume = 0.7, Speed = 0.8 },
		},
	},
}
-- <<< SEGURANÇAS DA CASA -------------------------------------------------------------------------------------------------------------------

-- >>> O LADRÃO NOEL VIVO --------------------------------------------------------------------------------------------------------------------
-- O primeiro boneco que a pessoa vê: de perto, ele entra no lugar da estátua dele no pé da árvore da praça (Twin: ela some desta tela enquanto ele aparece). A mesma
-- pessoa, o mesmo tamanho e a mesma pose, com juntas. Mesma ficha do Config.ClerkLook, sem lugar: o dele é o da estátua (Config.Natal.GiverAt). O modelo é o
-- art/blender/LadraoNoel.py, o jeito é o Shared/NoelClips e quem o põe na praça e toca é o Clerks. Hand = o segundo do Give em que o presente do dia chega na mão da
-- pessoa: o de mentira some da mão dele e o cartão abre.
Config.NoelLook = {
	Body = "PedCorpo",
	Rig = Config.PedestrianLook.Rig,
	Turn = Config.PedestrianLook.Turn,
	Wear = Config.PedestrianLook.Wear,
	People = {
		{
			Id = "Noel", Kind = "Noel", Name = "Ladrão Noel", Model = "NoeLadrao", Scale = { 0.665, 1.16 }, Head = 1.32, Twin = { "Natal", "LadraoNoel" }, Hand = 1.05,
			Eyes = true, Wink = { "HeadPisca" }, Scream = "HeadBoca",
			Colors = { Skin = { 246, 192, 142 }, Shirt = { 232, 48, 62 }, Fur = { 244, 249, 255 }, Shoes = { 35, 37, 47 } },
			Wear = {
				Torso = { "Quadril", "Shirt" }, Hip = { "Quadril", "Shirt" }, Arm = { "Braco", "Shirt" }, Fore = { "Antebraco", "Shirt" }, Hand = { "Mao", "Shoes" }, Leg = { "Coxa", "Fur" },
				Shin = { "Canela", "Shoes" }, Foot = { "Canela", "Shoes" }, Mouth = {},
			},
			Props = moments({
				{ "HeadBarba", "Idle", 0, 3.1, 4.84, 99 }, { "HeadBarbaCaida", "Idle", 3.1, 4.84 }, { "HandRPresente HandRFita", "Idle", 0, 99 }, { "HeadPisca", "Idle", 2.05, 3.1 },
				{ "HipCalombo", "Idle", 6.58, 6.74, 6.88, 7.02 }, { "HipBicho", "Idle", 6.7, 7.5 }, { "HeadBarba HandRPresente HandRFita", "Greet", 0, 99 }, { "HeadPisca", "Greet", 0.9, 1.7 },
				{ "HeadBarba", "Give", 0, 99 }, { "HandRPresente HandRFita", "Give", 0, 0.24, 0.8, 1.05, 1.58, 99 }, { "HipBicho", "Give", 0.3, 0.72 }, { "HipCalombo", "Give", 0.44, 0.6 },
				{ "HeadPisca", "Give", 1.05, 1.42 },
			}, {
				{ "HipCalombo", "Idle", 6.5, 6.58, 6.82, 6.88 }, { "HipCalombo", "Give", 0.36, 0.44 }, { "HandRPresente HandRFita", "Give", 0.62, 0.8, 1.4, 1.58 },
			}),
			Beats = { -- tudo baixinho, e a risada uma vez por volta: ele fica na praça o tempo todo
				{ Kind = "Idle", At = 2.05, Sound = "RivalRi3", Volume = 0.16, Speed = 0.8 }, { Kind = "Idle", At = 6.5, Sound = "Boing", Volume = 0.1, Speed = 0.75 },
				{ Kind = "Greet", At = 0.68, Sound = "Boing", Volume = 0.1, Speed = 0.9 }, { Kind = "Greet", At = 0.9, Sound = "RivalRi3", Volume = 0.18, Speed = 0.8 },
				{ Kind = "Give", At = 0.34, Sound = "UiPress", Volume = 0.1, Speed = 0.7 }, { Kind = "Give", At = 0.78, Sound = "GiftPum", Volume = 0.16, Speed = 1.5 },
				{ Kind = "Give", At = 1.05, Puff = "RightHand", Color = { 255, 224, 102 } },
			},
		},
	},
}
-- <<< O LADRÃO NOEL VIVO --------------------------------------------------------------------------------------------------------------------

-- >>> BICHOS COM JUNTAS ---------------------------------------------------------------------------------------------------------------------
-- Os bichos da rua e do mar que andam de verdade (art/blender/Bichos.py; as contas do movimento no Shared/CritterMoves). A tela que já existe (Critters e
-- WorldLife) usa o Model quando ele tem número no Config.Models; sem ele, vale o Old, duro como sempre.
--   Joints   as juntas, o pai antes do filho: Label = o começo do nome das peças; At = o ponto de giro no modelo (o mesmo do Bichos.py). Sem Parent, vai com
--            o bicho inteiro. Peça sem junta também
--   Hat      o gorro de Natal na cabeça nova (como em NatalScreenRules.Hats: a largura, onde e o tombo em graus), que vai junto com a junta On (Cabeca)
Config.CritterLook = {
	Near = 90, -- a mais de tantos studs da câmera o corpo anda duro, sem as contas das juntas (a ficha pode ter o seu)
	Pombo = {
		Model = "BicPombo", Old = "Pombo",
		Joints = {
			{ Label = "Corpo", At = { 0, 0.34, 0 } },
			{ Label = "PeE", At = { -0.145, 0.32, 0 } },
			{ Label = "PeD", At = { 0.145, 0.32, 0 } },
			{ Label = "AsaE", Parent = "Corpo", At = { -0.31, 0.66, -0.14 } },
			{ Label = "AsaD", Parent = "Corpo", At = { 0.31, 0.66, -0.14 } },
			{ Label = "Cabeca", Parent = "Corpo", At = { 0, 0.88, -0.33 } },
		},
		Hat = { Scale = 0.48, At = { 0, 1.42, -0.39 }, Tilt = 20 },
		-- o passeio: anda Go vezes o Peck.Period dele e para Stop vezes (na parte Peck das paradas bica; nas outras olha em volta), saindo e parando em Ramp
		-- s. Stride = o chão de um passo inteiro (o do CritterMoves); Rest = o passo com os dois pés no chão; Open = em quantos s a asa abre
		Gait = { Go = 2, Stop = 1, Ramp = 0.25, Stride = 0.36, Rest = 0.06, Peck = 0.66, Open = 0.15 },
		-- um de cada bando come todas: o corpo e as asas esticados assim (largura, altura, comprimento), com a cabeça pequena de sempre
		Fat = { Labels = { "Corpo", "AsaE", "AsaD" }, Size = { 1.34, 1.06, 1.1 } },
	},
	Caranguejo = {
		Model = "BicCaranguejo", Old = "Caranguejo",
		Joints = {
			{ Label = "Corpo", At = { 0, 0.42, 0.05 } },
			{ Label = "Olhos", Parent = "Corpo", At = { 0, 1.04, -0.36 } },
			{ Label = "Pata1E", At = { -0.56, 0.42, -0.1 } },
			{ Label = "Pata1D", At = { 0.56, 0.42, -0.1 } },
			{ Label = "Pata2E", At = { -0.56, 0.42, 0.12 } },
			{ Label = "Pata2D", At = { 0.56, 0.42, 0.12 } },
			{ Label = "Pata3E", At = { -0.56, 0.42, 0.31 } },
			{ Label = "Pata3D", At = { 0.56, 0.42, 0.31 } },
			{ Label = "GarraE", Parent = "Corpo", At = { -0.56, 0.47, -0.26 } },
			{ Label = "DedoE", Parent = "GarraE", At = { -0.7808, 0.7736, -0.72 } },
			{ Label = "GarraD", Parent = "Corpo", At = { 0.56, 0.47, -0.26 } },
			{ Label = "DedoD", Parent = "GarraD", At = { 0.872, 0.899, -0.91 } },
		},
		Hat = { On = "Corpo", Scale = 0.4, At = { -0.225, 1.182, -0.33 }, Tilt = 12 }, -- num olho só: o casco é largo demais para um gorro
		-- quem chega: a See studs ele olha; a Near levanta as garras (em Rise s) e corre de lado Run vezes mais rápido, de cara para a pessoa (torto Off
		-- graus, virando até Turn graus por segundo), até ela ficar a Far; aí bufa parado Huff s e baixa as garras. Encurralado na beira da areia, para
		-- e encara a pessoa por Bay s antes de tentar o outro lado
		Shy = { See = 16, Near = 5, Far = 8, Rise = 0.22, Run = 1.3, Off = 35, Turn = 260, Huff = 1.1, Bay = 0.9 },
		Turn = 170, -- parou calmo: vira no lugar, com passinhos, tantos graus por segundo (os 70 do Config.Critters.Crabs cabem na parada mais curta)
	},
	Cachorro = {
		Model = "BicCao", Old = "Cachorro",
		Joints = {
			{ Label = "Corpo", At = { 0, 0.93, 0.36 } },
			{ Label = "Cabeca", Parent = "Corpo", At = { 0, 1.22, -0.58 } },
			{ Label = "Lingua", Parent = "Cabeca", At = { -0.05, 1.245, -1.1 } },
			{ Label = "Orelhas", Parent = "Cabeca", At = { 0, 1.76, -0.62 } },
			{ Label = "Rabo", Parent = "Corpo", At = { 0, 1.08, 0.56 } },
			-- as coxas não são filhas do corpo: quem manda é o pé, e a conta já sabe para onde o corpo levou o quadril
			{ Label = "CoxaFE", At = { -0.2, 0.95, -0.36 } },
			{ Label = "CanelaFE", Parent = "CoxaFE", At = { -0.2, 0.5, -0.4 } },
			{ Label = "CoxaTE", At = { -0.2, 0.93, 0.36 } },
			{ Label = "CanelaTE", Parent = "CoxaTE", At = { -0.21, 0.54, 0.255 } },
			{ Label = "CoxaFD", At = { 0.2, 0.95, -0.36 } },
			{ Label = "CanelaFD", Parent = "CoxaFD", At = { 0.2, 0.5, -0.4 } },
			{ Label = "CoxaTD", At = { 0.2, 0.93, 0.36 } },
			{ Label = "CanelaTD", Parent = "CoxaTD", At = { 0.21, 0.54, 0.255 } },
		},
		Hat = { Scale = 0.7, At = { 0, 1.8, -0.66 }, Tilt = 10 },
		-- o passeio: abaixo de Still studs/s está parado; de Slow a Full vai do passo ao trote e de Run a Top, do trote à corrida, mudando no máximo Shift
		-- desses degraus por segundo. Change = quantas vezes por segundo o passo aparece inteiro (arrancando) e some (parando). Turn = quantos graus vira por segundo (virando no lugar, as patas andam Girth studs por radiano);
		-- Burst = o quanto acelera, e Catch = quantos studs/s a mais que o lugar dele, quando ficou para trás
		Gait = { Still = 0.25, Slow = 2, Full = 4, Run = 9, Top = 13, Shift = 6, Change = { 14, 8 }, Turn = 420, Girth = 0.5, Burst = 26, Catch = 3 },
		-- o dono parou: After s depois ele senta (em Down s; levanta em Up) e, com Owner, olha para a cara do dono; Habit = a mania dele, que dura For s e vem
		-- de Every[1] a Every[2] s depois de sentar (chamado no meio dela, larga em Drop s)
		Rest = { After = 0.4, Down = 0.4, Up = 0.17, Owner = true, Habit = "Scratch", For = 1.8, Drop = 0.3, Every = { 0.9, 5 } },
	},
	Gato = {
		Model = "BicGato", Old = "Gato",
		Joints = {
			{ Label = "Corpo", At = { 0, 0.74, 0.32 } },
			{ Label = "Cabeca", Parent = "Corpo", At = { 0, 1.03, -0.55 } },
			{ Label = "OrelhaE", Parent = "Cabeca", At = { -0.21, 1.45, -0.56 } },
			{ Label = "OrelhaD", Parent = "Cabeca", At = { 0.21, 1.45, -0.56 } },
			{ Label = "Rabo", Parent = "Corpo", At = { 0, 0.86, 0.47 } },
			{ Label = "Ponta", Parent = "Rabo", At = { 0, 1.39, 0.715 } },
			{ Label = "PataFE", At = { -0.115, 0.74, -0.33 } },
			{ Label = "PataTE", At = { -0.135, 0.6, 0.31 } },
			{ Label = "PataFD", At = { 0.115, 0.74, -0.33 } },
			{ Label = "PataTD", At = { 0.135, 0.6, 0.31 } },
		},
		Hat = { Scale = 0.6, At = { 0, 1.478, -0.575 }, Tilt = 10 },
		Gait = { Still = 0.25, Slow = 2, Full = 4, Run = 9, Top = 13, Shift = 6, Change = { 14, 8 }, Turn = 420, Girth = 0.4, Burst = 26, Catch = 3 },
		-- sem Owner: ele não olha para o dono, olha para longe
		Rest = { After = 0.5, Down = 0.45, Up = 0.15, Habit = "Lick", For = 2.8, Drop = 0.3, Every = { 0.5, 3 } },
	},
	-- a gaivota (na tela WorldLife): desenhada com 6,6 studs de asa a asa, como a de peças (o Config.WorldLife.Gulls.Size estica). Near = o dela: voa alto,
	-- longe da areia, e a asa batendo é o que se vê da rua. Extra = a peça que só uma em cada OneIn delas leva no bico (o chinelo)
	Gaivota = {
		Model = "BicGaivota", Near = 200,
		Joints = {
			{ Label = "Corpo", At = { 0, 0, 0 } },
			{ Label = "Cabeca", Parent = "Corpo", At = { 0, 0.26, -0.98 } },
			{ Label = "AsaE", Parent = "Corpo", At = { -0.3, 0.14, -0.1 } },
			{ Label = "PontaE", Parent = "AsaE", At = { -1.5, 0.14, -0.5 } },
			{ Label = "AsaD", Parent = "Corpo", At = { 0.3, 0.14, -0.1 } },
			{ Label = "PontaD", Parent = "AsaD", At = { 1.5, 0.14, -0.5 } },
			{ Label = "Cauda", Parent = "Corpo", At = { 0, 0.04, 0.95 } },
			{ Label = "Chinelo", Parent = "Cabeca", At = { 0, 0.27, -1.9 } },
		},
		Extra = "Chinelo", OneIn = 3,
	},
	-- o golfinho (na tela WorldLife): do tamanho do de hoje. Near = o dele: salta longe da areia. Flip = de quantos saltos em cada 1 ele dá a cambalhota
	Golfinho = {
		Model = "BicGolfinho", Old = "Golfinho", Near = 260,
		Joints = {
			{ Label = "Corpo", At = { 0, 0, 0 } },
			{ Label = "Cabeca", Parent = "Corpo", At = { 0, 0, -1.75 } },
			{ Label = "NadadeiraE", Parent = "Corpo", At = { -0.84, -0.46, -1.15 } },
			{ Label = "NadadeiraD", Parent = "Corpo", At = { 0.84, -0.46, -1.15 } },
			{ Label = "Rabo", Parent = "Corpo", At = { 0, 0, 1.12 } },
			{ Label = "Ponta", Parent = "Rabo", At = { 0, 0, 2.6 } },
			{ Label = "Cauda", Parent = "Ponta", At = { 0, 0, 3.7 } },
		},
		Flip = 0.3,
	},
	-- o peixe (na tela WorldLife): Paint = o que a tela pinta em cada um do cardume (Config.WorldLife.Fish.Colors), pela cor que está no nome da peça, e o
	-- quanto escurece: as escamas na cor, as nadadeiras mais escuras
	Peixe = {
		Model = "BicPeixe", Old = "Peixe",
		Joints = {
			{ Label = "Corpo", At = { 0, 0, 0.05 } },
			{ Label = "Cauda", Parent = "Corpo", At = { 0, 0, 0.05 } },
			{ Label = "Crista", Parent = "Corpo", At = { 0, 0.66, -0.42 } },
			{ Label = "Rabo", Parent = "Cauda", At = { 0, 0, 0.98 } },
			{ Label = "NadadeiraE", Parent = "Corpo", At = { -0.44, -0.16, -0.46 } },
			{ Label = "NadadeiraD", Parent = "Corpo", At = { 0.44, -0.16, -0.46 } },
		},
		Paint = { FF8E1E = 0, E2591C = 0.28 },
	},
}

-- O porco do telhado do Banco Cofrão (CofraoWorld), de perto: a cada Every s fecha os olhos por Time s (o branco deles fica da cor da máscara, Shut), e por
-- Gulp s quando engole a moeda (Config.CofraoLook.Pig); aí, e no meio do caminho até a próxima, abana as orelhas (graus)
Config.CofraoPig = {
	Every = 3.7, Time = 0.13, Gulp = 0.45, Shut = { 26, 40, 82 },
	Ears = { Time = 0.8, Flaps = 2, Angle = 14 },
}
-- <<< BICHOS COM JUNTAS ---------------------------------------------------------------------------------------------------------------------

-- >>> AS MAOS DE QUEM SEGURA ----------------------------------------------------------------------------------------------------------------
-- O gesto de quem está com o dedo num botão (os desenhos: Shared/RobGestures; a tela: StarterPlayerScripts/RobHands; o aviso para a tela dos outros:
-- Game/Hands). Distâncias em studs, tempos em segundos.
-- Near: parado, o corpo desenhado chega perto da coisa até isto (a pessoa continua onde está); Step: em quanto tempo; Extra: o que ainda falta e o braço
-- estica (um balcão no meio); Floor: um degrau maior que isto no caminho, ele não vai. Turn: vira para a coisa; Walk: solta as pernas quando a pessoa anda, e
-- as pega de volta quando para; Out: soltou o botão, o corpo volta ao lugar; Back: deu certo, ele volta para o lugar enquanto comemora
-- Proof: completou, espera até isto o malote aparecer para comemorar (sem ele, só para); Linger: o que não tem soquinho (o cofre, as portas) segura a última
-- pose por isto, até o que vem depois começar; Far: de mais longe que isto da câmera ninguém vê (FarLow: nos gráficos leves); Pin: a guarda da peça presa.
-- RateLimit, Slack e Margin: os avisos por segundo, a folga de distância e a guarda do Game/Hands
-- Again e For: o servidor recusou o começo por um instante só (ainda via a pessoa longe, ou ela apertou rápido demais): confere de novo a cada Again s, por
-- até For s, enquanto o dedo não sair do botão (Shops e Loot). O tempo de segurar não muda
-- Resume: o botão apareceu com a tecla (ou o dedo) já apertada: espera isto para ver se o Roblox começa sozinho, e começa por ele (PromptUI)
-- Shove: um golpe que empurra solta quem está preso no lugar, e por isto nada o prende de novo (o voo do Taco de Madeira cabe aí)
Config.RobHands = {
	Near = 5, Step = 0.2, Extra = 0.6, Floor = 0.7, Turn = 0.1, Walk = 0.12, Out = 0.12, Back = 0.3,
	Proof = 0.4, Linger = 0.22, Far = 90, FarLow = 55, Pin = 3,
	RateLimit = 12, Slack = 8, Margin = 3,
	Again = 0.06, For = 1,
	Resume = 0.05,
	Shove = 0.5,
}
-- <<< AS MAOS DE QUEM SEGURA ----------------------------------------------------------------------------------------------------------------
-- >>> VEÍCULOS DA CORRIDA (ramo pacote28-veiculos) -----------------------------------------------------------------------------------------------
-- Cada corrida dá TAÇAS (Cups: chegou, pódio, primeiro) e as taças abrem veículos (List: quantas pede, quanto soma na velocidade base e o modelo do
-- art/blender/Veiculos.py). As contas no Shared/RideRules; Game/Rides manda; RideFX (o andar), RideScene (a cena de quem abriu) e RidePanel (a garagem)
-- são a tela. Só andam sem o malote, na rua, e todos somam menos que o skate (Config.Escape.Skate.Bonus), que continua valendo com ele nas costas.
-- FallTime = depois de um golpe, quanto até poder subir de novo (s); Scene = a cena do veículo novo, depois do pódio: quanto dura e em que hora dela o servidor o
-- põe embaixo da pessoa (s; o PULAR adianta); Rate = pedidos ao remoto por segundo
Config.Rides = {
	On = true, -- false: nem taça nem veículo (o skate continua como sempre)
	Cups = { Finish = 1, Podium = 2, First = 3 },
	Order = { "Bicicleta", "Patinete", "Rolima", "Hoverboard", "Carrinho", "Capivara" }, -- do primeiro ao sonho
	List = {
		Bicicleta = { Cups = 1, Bonus = 4, Model = "VeicBicicleta" },
		Patinete = { Cups = 3, Bonus = 4.8, Model = "VeicPatinete" },
		Rolima = { Cups = 7, Bonus = 5.6, Model = "VeicRolima" },
		Hoverboard = { Cups = 12, Bonus = 6.4, Model = "VeicHoverboard" },
		Carrinho = { Cups = 20, Bonus = 7.2, Model = "VeicCarrinho" },
		Capivara = { Cups = 30, Bonus = 8, Model = "VeicCapivara" },
	} :: { [string]: { Cups: number, Bonus: number, Model: string } },
	FallTime = 3,
	-- os veículos são desenhados para o boneco padrão, com a raiz a Feet studs do chão; para os outros, do tamanho deles (de Fit[1] a Fit[2] vezes)
	Feet = 3.1924, Fit = { 0.8, 1.35 },
	Scene = { Time = 3, Mount = 1.95 },
	Rate = 4,
	Event = "veiculo", -- no Analytics, quando abre (campo: ride)
}
-- O jeito de andar, só na tela (Shared/RideMoves faz as contas, StarterPlayerScripts/RideFX toca). Lean = o tombo na curva (rad), LeanRate = quanto dele por rad/s de
-- curva, Ease = quão depressa ele chega; Go e Move = andando mais que Go começou, menos que Move parou (studs/s); Full = dali em diante a perna e a roda já vão no
-- máximo; Spin = o máximo que a roda gira (rad/s: mais que isso parece girar para trás); Jump = subindo mais que isto é pulo; TrickTime = a cada tanto tempo no ar
-- cabe uma manobra (s); BrakeFrom e BrakeTime = parou de repente vindo dessa velocidade: a freada, e quanto ela dura (s); Mount = subir nele (s); Spring = a mola:
-- dureza, freio, a pancada do pouso e o esticão do pulo; Near, Mid = até onde é liso e até onde ainda se mexe bem (studs), MidEvery = um quadro a cada tantos,
-- FarTime = de tanto em tanto tempo lá longe (s)
Config.FX.Rides = {
	Lean = 0.42, LeanRate = 0.14, Ease = 7, Go = 2.5, Move = 1.2, Full = 62, Spin = 15, Jump = 14, TrickTime = 0.45, BrakeFrom = 12, BrakeTime = 0.75, Mount = 0.62,
	Spring = { 230, 15, 17, 8 }, Near = 45, Mid = 90, MidEvery = 3, FarTime = 0.25,
	-- na tela (RideFX): Far = quem está mais longe não vê subir nem descer; Leave = o pulo de quem desce (s); Fold = o veículo se dobrando (s) e Drift = quanto do
	-- embalo ele ainda leva; Throw = o tombo: para a frente e para cima (studs/s), as voltas (rad/s) e quanto dura (s)
	Far = 140, Leave = 0.62, Fold = 0.52, Drift = 0.45, Throw = { 15, 25, { 5, 3, 6 }, 1.4 },
	-- a poeira: Dust = a arrancada e a remada, Slam = o pouso, Skid = a freada (a cada SkidEvery s), Smoke = a fumacinha de quem some
	SkidEvery = 0.09,
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 5, Life = 0.45, Speed = 7, Spread = 24, Size = { 0.5, 1.6 }, Alpha = 0.5, Color = { 222, 214, 204 }, Glow = 0, Rise = 1.5, Drag = 4 },
	Slam = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 12, Life = 0.55, Speed = 11, Spread = 88, Size = { 0.7, 2.1 }, Alpha = 0.45, Color = { 222, 214, 204 }, Glow = 0, Rise = 1, Drag = 5 },
	Skid = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 4, Life = 0.5, Speed = 9, Spread = 30, Size = { 0.6, 2 }, Alpha = 0.45, Color = { 226, 220, 212 }, Glow = 0, Rise = 2, Drag = 4 },
	Smoke = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 14, Life = 0.6, Speed = 8, Spread = 180, Size = { 1, 3 }, Alpha = 0.15, Color = { 255, 250, 244 }, Glow = 0.1, Rise = 3, Drag = 4 },
	-- a fumaça do jato (o ponto Jato do desenho: o extintor do carrinho), sem parar: Burst = o estouro da saída, Rate = quantas por segundo na força toda
	Jet = { Texture = "rbxasset://textures/particles/smoke_main.dds", Burst = 16, Rate = 60, Life = 0.5, Speed = 16, Spread = 16, Size = { 1.1, 3.4 }, Alpha = 0.35, Color = { 240, 242, 248 }, Glow = 0, Rise = 4, Drag = 2 },
	-- a luz que cai no chão (só nos gráficos altos, só de perto): em que peça, onde, cor, alcance e força
	Glow = { Hoverboard = { Part = "Corpo", Color = { 70, 235, 255 }, Range = 7, Brightness = 1.1 } } :: { [string]: { Part: string, Color: { number }, Range: number, Brightness: number } },
	-- os sons, pelo nome no Config.Sounds (vazio = mudo): os avisos do jeito de andar (RideMoves: Horn, Twirl...) e o laço de cada um enquanto anda; Hush = o
	-- aviso que não toca naquele veículo (as patadas da capivara já são o laço dela)
	Sounds = { Horn = "VeicBuzina", Twirl = "VeicGira", Spin = "VeicGira", Pop = "VeicPula", Land = "VeicCai", Brake = "VeicFreia", Push = "VeicPasso", Step = "VeicPasso", Jet = "VeicDispara" } :: { [string]: string },
	Loops = { Bicicleta = "VeicCorrente", Patinete = "VeicRodinha", Rolima = "VeicRolima", Hoverboard = "VeicZumbido", Carrinho = "VeicJato", Capivara = "VeicGalope" } :: { [string]: string },
	Hush = { Capivara = "Step" } :: { [string]: string },
}
-- A CENA DE QUEM ABRIU (RideScene; as contas no Shared/RideCut), em segundos desde o aviso do servidor e em studs do boneco padrão, no quadro da pessoa (a frente
-- dela é o -Z). A caixa cai Back studs atrás: vem a Fast studs/s com o guarda-sol fechado (Shut = o quanto dele se vê) e, no Open, a High studs do chão, ele abre;
-- Swing = o balanço e Spin = o giro da queda (graus). Pousa no Land, leva os trancos do Knock e abre no Burst (Fall = quanto cada parede demora para deitar e
-- Flat = até onde, em graus: a ponta encosta no chão). O veículo pula Jump studs para fora e pousa no Out, a Slide studs dela e Ramp do chão, na parede que virou rampa: é
-- de lá que o de verdade sai no Config.Rides.Scene.Mount. Eye = a câmera: { segundo, olho x y z, alvo x y z, lente }; Jolt = o quanto ela treme com o pouso (studs);
-- Blend e Glide = quanto ela leva para sair da câmera do jogo e para voltar. Room = o espaço livre de que a caixa precisa { largura, altura }.
-- Bits = a palha e o confete; Card = quanto o cartãozinho das taças fica na tela
Config.FX.Rides.Scene = {
	Back = 10.4, Fast = 92, High = 10.5, Shut = 0.2, Swing = 15, Spin = -50, Open = 0.3, Land = 0.78, Knock = { 0.9, 1.0 }, Burst = 1.12, Fall = 0.24, Flat = 94, Jump = 5.4, Out = 1.6,
	Slide = 6, Ramp = 0.24, Jolt = 0.3, Blend = 0.22, Glide = 0.4, Room = { 5, 11 }, Card = 5,
	Eye = {
		{ 0, 7.6, 2.4, -7.2, -0.2, 8.2, 5, 60 },
		{ 0.34, 7.9, 2.3, -6.8, -0.2, 7.8, 5.6, 60 },
		{ 0.8, 8.6, 2.4, -5.8, 0, 4.4, 4.6, 58 },
		{ 1.12, 8.9, 2.5, -5.4, 0, 4.6, 4.6, 57 },
		{ 1.6, 9, 2.7, -5.2, 0, 3.8, 3, 57 },
		{ 2.1, 8.2, 2.6, -6, 0.1, 3.2, 1, 55 },
		{ 3, 6.4, 2.3, -7.4, 0, 3.3, 0, 50 },
	},
	Ring = { Color = { 255, 236, 190 }, Time = 0.4, Grow = 2.4 }, Flash = { Color = { 255, 226, 140 }, Brightness = 7, Time = 0.35 },
	Bits = { Count = 46, Low = 14, Size = { 0.16, 0.7, 0.16 }, Side = 13, Up = { 12, 26 }, Fall = 34, Slow = 1, Colors = { { 255, 224, 122 }, { 255, 224, 122 }, { 238, 61, 61 }, { 255, 224, 122 }, { 34, 178, 88 }, { 255, 252, 244 }, { 255, 198, 52 } } },
}
-- os sons (art/sons/veiculos.py; o --ligar dele põe aqui os som_veiculos_<nome> do Shared/AssetIds). Vazias até subirem: subir e descer, a buzina, a voltinha, o
-- pulo, o pouso, a freada, o pé no chão, o extintor, os laços de andar e, na cena, a caixa caindo e abrindo e as taças
for name, id in {
	VeicSobe = "rbxassetid://119958132458894", VeicDobra = "rbxassetid://115274125031630", VeicBuzina = "rbxassetid://136633837491597", VeicGira = "rbxassetid://137091471530980", VeicPula = "rbxassetid://125985258283294", VeicCai = "rbxassetid://126152701900476", VeicFreia = "rbxassetid://122013105469067", VeicPasso = "rbxassetid://138392553342841", VeicDispara = "rbxassetid://115075491233454", VeicCorrente = "rbxassetid://72608416310443", VeicRodinha = "rbxassetid://115592410675867", VeicRolima = "rbxassetid://97096658954965",
	VeicZumbido = "rbxassetid://138565394578506", VeicJato = "rbxassetid://109134399544575", VeicGalope = "rbxassetid://127964526331191", VeicCaixaCai = "rbxassetid://110134510047740", VeicCaixaAbre = "rbxassetid://78281904428265", VeicTaca = "rbxassetid://112843009899901",
} do
	Config.Sounds[name] = id
end
Config.UI.Kit.Windows.RidePanel = { "#E8323C", "mi_garagem", "skate" } -- a janela da garagem
-- <<< VEÍCULOS DA CORRIDA ------------------------------------------------------------------------------------------------------------------------
-- >>> COROA, GATO E SAPATO DE OURO (frente coroa) ---------------------------------------------------------------------------------------------
-- A disputa de cada servidor, em cima do que só este jogo tem: a base, a máquina de dinheiro e a esteira. Quem decide é o servidor (Game/Crown e
-- Game/Tap); as contas estão em Shared/CrownRules, TapRules e DisputeRules. Nada disto se vende.
-- A COROA: uma por servidor, em cima do telhado de quem está com ela. Sem dono, vai para a máquina que mais imprime; com dono, só sai se alguém
-- roubar o cofre dali e entregar o saco em casa.
--   Bonus, Gold, GoldEvery   enquanto está com ela, a máquina solta NOTA DE OURO (vezes Bonus) por Gold segundos a cada GoldEvery. Não é o tempo todo
--                            de propósito: sempre, a base completa sairia 3,4% mais cedo (o limite da disputa inteira é 2%). E só vale para o que a
--                            máquina imprime: os prêmios contados em minutos dela (cofre da noite, malas, senha do dia...) pagam o de sempre
--   Rest                     depois de trocar de casa, tanto tempo sem poder ser tomada de novo (s). No telhado de um vizinho ela não descansa
--   Settle                   quanto o servidor que abriu espera para dar a primeira (s): todo mundo carrega antes
--   Fly, Arc                 o voo de um telhado ao outro: quanto dura (s), e a altura do meio dele ({ o mínimo, mais tanto por stud de distância })
--   Scene                    a cena de quem ganhou (s)
Config.Crown = {
	On = true,
	Bonus = 1.1, Gold = 15 * 60, GoldEvery = 3600,
	Rest = 120, Settle = 15, Tick = 1,
	Fly = 3, Arc = { 12, 0.05 }, Scene = 3,
	-- onde ela paira em cada casa, no frame da casa (studs): { a altura do pé dela, o Z (a cumeeira), o tamanho }. O pé fica acima da boca da
	-- chaminé, que é o mais alto de cada telhado (13,15 / 14,95 / 16,95 / 23,95)
	Seat = { { 13.6, -9.05, 1 }, { 15.4, -10.05, 1.05 }, { 17.4, -11.05, 1.1 }, { 24.5, -12.05, 1.3 } },
	Event = "coroa_tomada", -- Analytics (valor: quantas a pessoa já tomou; campo: de = jogador ou vizinho)
}
-- Como a coroa aparece (StarterPlayerScripts/CrownFX). O tempo do voo é o Config.Crown.Fly
--   Spin, Bob       parada no telhado: gira devagar (rad/s) e sobe e desce um pouco { studs, segundos de uma volta }
--   Crouch, Settle  no voo: antes de pular ela se agacha, e depois de pousar ela assenta (s, dentro do Fly); Squash = quanto achata
--   Turns, Lean     quantas voltas ela dá no ar, e quanto tomba para a frente (graus)
--   Spark, Trail    o brilho de vez em quando (um a cada Every s; de Color a Deep) e o rastro do voo (Rate = faíscas por s, Low = nos gráficos leves,
--                   Size = maiores que as de parada); Land = a poeira de ouro do pouso
--   Chase           a câmera de quem ganhou, atrás dela: { para trás, para cima } no começo; End = no fim, na frente da casa { para o lado, para
--                   cima, para a frente }; Look = quanto olha para baixo no fim; Lens = a lente { começo, meio, fim }; Out = a volta para a pessoa (s)
--   Head            a coroinha: Scale = o tamanho numa cabeça padrão (Base studs); Sink = quanto entra no cabelo; Tilt = tombada de lado (graus);
--                   Tall = o mais alto que um gorro conta (studs acima da cabeça); Check = de quanto em quanto confere (s)
--   Gold            a nota de ouro: a cor (matiz, o mínimo de cor e o mínimo de claro, de 0 a 1)
Config.CrownLook = {
	Spin = 0.4, Bob = { 0.35, 4.6 },
	Crouch = 0.24, Settle = 0.42, Squash = 0.3, Turns = 2, Lean = 16,
	Spark = { Every = 1.8, Texture = "rbxasset://textures/particles/sparkles_main.dds", Life = { 0.6, 1.1 }, Speed = { 1, 3 }, Size = 1.7, Color = { 255, 232, 150 }, Deep = { 255, 178, 30 } },
	Trail = { Rate = 60, Low = 16, Size = 3 },
	Land = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 30, Life = 0.8, Speed = 20, Spread = 75, Size = { 1.5, 0 }, Alpha = 0, Color = { 255, 214, 96 }, Glow = 0.9, Rise = -14, Drag = 2 },
	Chase = { 24, 7 }, End = { 7, 1, 40 }, Look = 5, Lens = { 58, 70, 58 }, Out = 0.6,
	Head = { Scale = 1, Base = 1.2, Sink = 0.14, Tilt = 7, Tall = 1.1, Check = 0.25 },
	Gold = { 0.125, 0.5, 0.82 },
	Card = { W = 560, H = 330, Stay = 3 }, -- "menos movimento": o cartão parado no lugar da cena
}
-- O GATO: puxar luz do vizinho. O gatinho mecânico mascarado morde a máquina de quem foi invadido e manda uma parte do que ela imprime para o cofre
-- de quem o pôs, até acabar o tempo ou o dono arrancar o fio.
--   Share, Cap      a parte da máquina da vítima; e o teto, em partes da máquina do PRÓPRIO ladrão (senão um novato rouba uma mansão e pula o começo)
--   Last            quanto ele trabalha (s)
--   Hold, CutHold   segurar para pôr, e para arrancar (s)
--   Wind, MinWind   ele é de corda: depois de voltar, descansa Wind segundos por segundo da própria máquina que trouxe (cheio no teto, 80 minutos;
--                   arrancado logo, quase nada), no mínimo MinWind. É o que segura a conta do jogo inteiro
--   Near, CutNear   a que distância do botão da máquina, e da caixinha, ele ainda vale (studs), fora a folga do Config.Invasion.DistanceSlack
--   Point           o botão, no frame da máquina: na frente dela (+X), na altura da mão
--   Box, BoxSize    a caixinha de luz na parede da frente da casa de quem tem um gato, por nível: { X, a altura do meio }, no frame da casa (a porta
--                   da rua, no chão); e o tamanho dela. É por ela que o fio sai, e é nela que o dono o arranca
Config.Tap = {
	On = true,
	Share = 0.2, Cap = 0.4, Last = 300,
	Hold = 2, CutHold = 1, Near = 9, CutNear = 10,
	Wind = 40, MinWind = 120, Tick = 1,
	Point = { 4.2, 3, 0 },
	Box = { { -5.2, 4.9 }, { -5.6, 5 }, { -5.9, 6.2 }, { -5.9, 7.2 } }, BoxSize = { 2.3, 2.4, 0.9 },
	Event = "gato_fim", -- Analytics (valor: quanto trouxe; campo: como = cortado, tempo ou saiu)
	-- o fio (TapRules.Route), da caixinha à casa do ladrão, rente ao chão. No terreno: x = para o lado, z = para a praça (studs)
	Wire = {
		Radius = 0.23, Step = 0.75, -- meia grossura, e a distância entre um ponto dele e o outro
		Knee = 7, -- dois pedaços retos que se emendam dobrando mais que isto (graus) ganham uma bolinha na emenda: o fio dobra, não quebra
		Drop = { -7.3, 1.6 }, -- por onde ele desce a parede (x), por fora das travas, e onde larga dela para o caminho (z)
		Side = 3.4, Join = 7.7, -- anda rente à beirada do caminho: sai de casa por -Side e entra por +Side; Join = onde pega o caminho (z)
		In = { 4.75, 1.3 }, -- onde entra na parede do ladrão, entre a porta e a janela (x, altura)
		-- a volta da praça, por dentro dos bancos: o raio; o desvio do Barão Toucinho { ângulo, quanto, largura }; e a faixa de cada casa
		Ring = 34.62, Dip = { 135, 2.9, 11 }, Lane = 0.44,
		Bend = 5, Sway = { 0.13, 0.34 }, -- o raio das curvas, e o balanço de fio largado no chão (quanto, por stud)
		Loose = { 0.06, 0.16 }, Piece = 12, -- quanto um pedaço reto pode fugir do caminho (e nos gráficos leves), e o maior deles (studs)
	},
}
-- Como o gato aparece (StarterPlayerScripts/TapFX; as poses e o tempo de cada coisa moram no Shared/TapActs)
--   Cat              as juntas do gatinho, o pai antes do filho: Label = o começo do nome das peças; At = o ponto de giro no modelo (o do Disputa.py)
--   Color            a cor do fio (o rabo dele é o mesmo fio)
--   HeadScale, HoleUp   a cabeça dele no buraco da caixinha: o tamanho, e o meio do buraco acima do meio da caixa (studs)
--   Peek             feito cuco: de quanto em quanto tempo ele põe a cara para fora, e por quanto { a volta inteira, fora } (s)
--   Fear             quem pode arrancar o fio chegou a tantos studs da caixinha: ele se esconde e treme. Pull = quanto a caixa sacode enquanto puxam (studs)
--   Grow, Back       o fio corre até a casa do ladrão, e recolhe para lá quando acaba (s)
--   Notes            as notinhas dentro do fio: { uma a cada tantos studs, quantos studs andam por segundo }
--   See, Near        até onde, da câmera, o fio e as notinhas se mexem; e o gatinho da caixa e o da máquina (studs)
--   Bite             onde as presas pegam em cada máquina (Maquina1 a Maquina15), no quadro dela e em studs do salão: { x, altura, z, para onde ele olha }
--                    (graus: 0 = o +Z da máquina, abrindo para o +X). Medido no modelo de cada uma: ele fica em pé no chão e nada dele entra nela
--   Size             o tamanho dele dentro de casa
--   Cord             o rabo-fio no salão: por onde entra na parede { x, altura, z } (no quadro da máquina) e a meia grossura
--   Escape           a fuga. No terreno (x = para o lado, z = para a praça): Land = onde ele cai do pulo; Hole = o bueiro, e o tamanho dele; Lap = a volta
--                    que ele dá em redor, esperando a tampa abrir (raio); Run = studs por segundo; Stride = o chão de um galope
Config.TapLook = {
	Cat = {
		{ Label = "Corpo" },
		{ Label = "Cabeca", Parent = "Corpo", At = { 0, 1.06, -0.5 } },
		{ Label = "Queixo", Parent = "Cabeca", At = { 0, 1.2, -0.96 } },
		{ Label = "Pisca", Parent = "Cabeca", At = { 0, 1.5, -1.2 } }, -- o olho fechado
		{ Label = "Astuto", Parent = "Cabeca", At = { 0, 1.62, -1.2 } }, -- a pálpebra caída de quem está aprontando
		{ Label = "PataFE", Parent = "Corpo", At = { -0.315, 0.56, -0.31 } },
		{ Label = "PataFD", Parent = "Corpo", At = { 0.315, 0.56, -0.31 } },
		{ Label = "PataTE", Parent = "Corpo", At = { -0.315, 0.56, 0.36 } },
		{ Label = "PataTD", Parent = "Corpo", At = { 0.315, 0.56, 0.36 } },
		{ Label = "Rabo", Parent = "Corpo", At = { 0, 0.84, 0.56 } },
		{ Label = "Chave", Parent = "Corpo", At = { 0, 1.25, 0.085 } },
	},
	Color = { 255, 122, 26 },
	HeadScale = 0.96, HoleUp = 0.17,
	Peek = { 8, 3.4 }, Fear = 14, Pull = 0.06,
	Grow = 1.8, Back = 1,
	Notes = { 40, 30 },
	See = 170, Near = 90,
	Bite = {
		{ 1.57, 1.33, -3.69, 25 }, { 3.28, 1.33, -2.04, 25 }, { 0.97, 1.33, -2.54, 20 }, { 1.02, 1.33, -2.16, 15 }, { 0.5, 1.33, -4.26, 25 },
		{ 5.24, 1.33, -1.21, 25 }, { 3.13, 1.33, -4.9, 25 }, { 5.84, 1.33, -1.33, 25 }, { 4.07, 1.33, -1, 15 }, { 5.58, 1.33, -0.89, 35 },
		{ 2.78, 1.13, -4.92, 25 }, { -2.6, 1.13, -3.43, 20 }, { 1.51, 1.33, -2.92, 25 }, { 3.38, 0.93, -3.62, 25 }, { 1.2, 1.13, -3.51, 15 },
	},
	Size = 1.15,
	Cord = { At = { -7.75, 1.3, -4.8 }, Radius = 0.11 },
	Escape = { Land = { -3.3, 3.4 }, Hole = { 1, 9.2, 1.25 }, Lap = 2.6, Run = 17, Stride = 4.6 },
	-- as fumacinhas e faíscas (FX.Puff): Spark = o choque (quem pôs, a mordida, quem arrancou); Bit = a faisquinha de cada puxão; Dust = a poeira das patas;
	-- Poof = a caixinha que some; Arrive = o dinheiro chegando na casa do ladrão
	Spark = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 24, Life = 0.5, Speed = 17, Spread = 80, Size = { 0.8, 0 }, Alpha = 0, Color = { 255, 226, 120 }, Glow = 1, Rise = -18, Drag = 2 },
	Bit = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 5, Life = 0.35, Speed = 8, Spread = 70, Size = { 0.45, 0 }, Alpha = 0, Color = { 255, 236, 150 }, Glow = 1, Rise = -14, Drag = 2 },
	Dust = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 8, Life = 0.55, Speed = 6, Spread = 80, Size = { 0.7, 1.7 }, Alpha = 0.45, Color = { 232, 222, 206 }, Glow = 0.1, Rise = 2, Drag = 4 },
	Poof = { Texture = "rbxasset://textures/particles/smoke_main.dds", Count = 14, Life = 0.7, Speed = 7, Spread = 180, Size = { 1, 2.6 }, Alpha = 0.35, Color = { 255, 240, 214 }, Glow = 0.2, Rise = 3, Drag = 4 },
	Arrive = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 16, Life = 0.6, Speed = 12, Spread = 70, Size = { 0.7, 0 }, Alpha = 0, Color = { 150, 255, 170 }, Glow = 1, Rise = -10, Drag = 2 },
}
-- O TÊNIS DE OURO: fica em cima da esteira de quem corre mais no servidor (Shared/DisputeRules.Shoe diz quem; ReplicatedStorage.Dispute, onde). Não dá
-- velocidade nenhuma: dá pegadas douradas. Os movimentos moram no Shared/ShoeActs, e quem os mostra é o StarterPlayerScripts/ShoeFX
--   Fly              o voo de uma esteira à outra (s)
--   Perch            onde ele paira, por modelo de esteira e por número (1 a 15), no frame dela: { x, a altura da sola }. Medido no desenho de cada uma:
--                    logo acima do ponto mais alto, sem encostar em nada. Plain = na esteira em blocos
--   Turn             quanto ele vira o lado para a praça (graus); Size = o tamanho, perto do modelo
--   Bob              parado, sobe e desce um tico { studs, segundos de uma volta }
--   Wing             as asas: o rótulo e a junta de cada uma no modelo; Fold = quase fechadas, e quanto respiram { graus, mais ou menos, segundos }
--   Flutter          de vez em quando ele bate as asas e sobe { a cada tantos s, dura, batidas por s, graus, studs }
--   Tag              quanto o nome da esteira sobe, para não ficar em cima dele (studs)
--   Spark            um brilho a cada tantos segundos; Trail = o rastro do voo (partículas por s, e nos gráficos leves); Land = o pouso
--   Print            as pegadas: Every = uma a cada tantos studs; Side = para o lado do meio; Stay, Fade = quanto ficam, e quanto levam para sumir (s);
--                    Most, Low = quantas ao mesmo tempo (e nos gráficos leves); See = até onde, da câmera; Jump = andou mais que isto de uma vez não é
--                    passo (studs); Size
Config.ShoeLook = {
	Fly = 2.8,
	Perch = {
		EsteiraTema = {
			{ -5.35, 12.5 }, { -5.4, 9.95 }, { -5.6, 14.1 }, { -5.35, 16.4 }, { -5.4, 16.9 }, { -5.3, 16.8 }, { -5.75, 18.6 }, { -5.3, 16.7 },
			{ -5.65, 17.4 }, { -5.9, 16 }, { -5.4, 15.25 }, { -5.4, 16.9 }, { -6.5, 18.3 }, { -5.3, 17.7 }, { -6.95, 19 },
		},
		EsteiraNova = {
			{ -6.7, 11.25 }, { -7.7, 10 }, { -4.7, 10.6 }, { -5.9, 11.3 }, { -7, 13.1 }, { -7.1, 8.8 }, { -7.6, 14.25 }, { -7.6, 12.8 },
			{ -7.4, 12.65 }, { -8.3, 14.15 }, { -7.6, 10.5 }, { -8.1, 14.1 }, { -7.7, 11.35 }, { -7.9, 14.45 }, { -7.2, 12.7 },
		},
		Esteira = {
			{ -5.9, 11.25 }, { -5.3, 12.5 }, { -5.6, 10.4 }, { -9, 12.5 }, { -6, 12.7 }, { -6, 9.7 }, { -7.6, 16.55 }, { -6.4, 13.65 },
			{ -7.1, 13.5 }, { -6.8, 16.2 }, { -5.8, 14.05 }, { -5.7, 13.05 }, { -9.7, 13.65 }, { -7.9, 16 }, { -5.4, 15.1 },
		},
	},
	Plain = { -4.6, 7.3 },
	Turn = -14, Size = 1.25, Bob = { 0.13, 3.4 },
	Wing = { AsaE = { -0.62, 1.62, 0.62 }, AsaD = { 0.62, 1.62, 0.62 } }, Fold = { 4, 5, 3.4 },
	Flutter = { 7, 1.2, 4.5, 34, 0.7 },
	Tag = 4.4,
	Spark = { Every = 2.4, Texture = "rbxasset://textures/particles/sparkles_main.dds", Life = { 0.6, 1.1 }, Speed = { 0.5, 2 }, Size = 0.9, Color = { 255, 236, 160 } },
	Trail = { Rate = 30, Low = 9 },
	Land = { Texture = "rbxasset://textures/particles/sparkles_main.dds", Count = 20, Life = 0.7, Speed = 13, Spread = 75, Size = { 0.9, 0 }, Alpha = 0, Color = { 255, 214, 96 }, Glow = 0.9, Rise = -12, Drag = 2 },
	Print = { Every = 3.2, Side = 0.42, Stay = 2.6, Fade = 0.9, Most = 12, Low = 6, See = 110, Jump = 14, Size = 1 },
}
-- A janela DISPUTA (StarterPlayerScripts/DisputePanel): três cartões, a COROA, a MÁQUINA e a ESTEIRA, lado a lado (no celular em pé, um em cima do outro).
--   W, H, TallH      a janela, em pixels de referência (TallH = com o celular em pé); Gap = o vão entre os cartões; Narrow = mais estreito que isto, empilha
--   Cards            na ordem: o cartão, o nome dele, o tom (Kit.Tones) e os desenhos, o primeiro que tiver ID; Side = o tamanho do desenho;
--                    Bar = a cor da barra enquanto falta passar alguém (na frente, ela fica de ouro)
Config.DisputePanel = {
	W = 1120, H = 620, TallH = 1120, Gap = 16, Narrow = 760,
	Cards = {
		{ Id = "Crown", Title = "DISPUTE_CROWN", Tone = "Lendario", Pics = { "dis_coroa", "EmblemaCoroa" }, Side = 196 },
		{ Id = "Farm", Title = "DISPUTE_FARM", Tone = "Dinheiro", Pics = { "farm" }, Side = 184, Bar = "#2FBF62" },
		{ Id = "Speed", Title = "DISPUTE_SPEED", Tone = "Epico", Pics = { "dis_tenis", "esteira" }, Side = 196, Bar = "#4F9BFF" },
	},
}
Config.UI.Kit.Windows.DisputePanel = { "#2F6BFF", "mi_disputa", "medalha_1" } -- a cor da faixa e o desenho dela
-- <<< COROA, GATO E SAPATO DE OURO --------------------------------------------------------------------------------------------------------------

return Config
