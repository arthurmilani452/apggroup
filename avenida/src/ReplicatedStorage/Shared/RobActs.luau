--[[
	RobActs: o roubo do caixa de cada loja, em dados: o que o corpo faz, onde as mãos encostam, as batidas e as câmeras. Quem faz a conta de
	cada instante é o Shared/RobPose (lá está o que é cada parte: Enter, Work, Last, Grab e Leave). Puro. As cenas estão em três módulos: o
	RobActsBig (as cinco lojas grandes: ele sobe no balcão), o RobActsSmall (as cinco lojinhas: ele fica no chão, na frente do caixa) e o
	RobActsNew (as lojinhas de 27/12).

	Tudo no quadro do caixa: a origem no meio da base dele, -Z a frente (a rua), +X e -X os lados, +Y para cima, em studs. Cada quadro (Keys):
	  T, Ease        o segundo e a curva até ele (Linear, In, Out, InOut, Hold, Back = passa e volta, Fast = quase tudo no começo, Slam = no fim)
	  Mark           onde ele pisa: { x, y, z, giro em graus } (90 = virado para -X) ou "Home" = onde o ladrão está de verdade; Arc = o pulo
	  Root, Waist, Neck   giros em graus { x, y, z, dx, dy, dz }: x negativo inclina para a frente, y vira para a esquerda
	  R, L           a palma de cada mão: { quadro, x, y, z, arco? }; RF, LF: a sola de cada pé: { quadro, x, y, z, ponta para cima em graus }
	        quadros: C o caixa, D a gaveta (anda com ela), G a boca do saco, T a ferramenta, M o chão embaixo dele (-Z = a frente dele), B o peito, N a cabeça
	  Tool           a ferramenta (Act.Model diz qual; Act.Tip = { x, y, z }, onde é a ponta no desenho dela): { quadro, x, y, z, dx, dy, dz,
	        giro } = a ponta naquele lugar e o cabo saindo dela na direção dx, dy, dz, rodado `giro` graus; false = some (com Ease = "Hold")
	  Drawer         a gaveta: 0 fechada, 1 aberta; Lift: o caixa fora do lugar (quem o ladrão levanta)
	  Bag, BagAt     o tamanho do saco (0 some) e onde ele está: "Bag" = no lugar dele (Act.Bag), { "R" ou "L", x, y, z, giros } = pendurado na
	        mão, ou outro quadro (C, M)
	Beats = { segundo, tipo, força, onde? }: Step (pisou), Hop (pulou), Hit (pancada: o caixa treme), Burst (a gaveta estoura), Pour (sai um
	  punhado de dinheiro), Pull (a mão sai da gaveta), Drop (cai no saco), Spark (faísca), Key (tecla), Click (destrancou),
	  Sweat (suor saltando da cabeça), Bang (o "!" do susto)
	Do ato inteiro: Side = de que lado do caixa ele está (1 = +X; sem ele, na frente), Slide = o quanto a gaveta sai, Bag = { x, y, z, giro } do
	  saco, Mouth e Money (Shared/RobMoney), Crack = o quanto a gaveta já cedeu no fim da Work, Cash = { x, y, z, fica? } de onde as mãos tiram o
	  dinheiro quando não é da gaveta, Cut = { x, y, z, raio } o corte do maçarico, Light = { x, y, z, alcance, brilho, r, g, b } a luz de
	  cinema de uma loja escura
	Shots = as câmeras: Phase, From e To (de 0 a 1 dentro da parte), A e B = { Pos, Look, Fov, Roll } do começo e do fim
	  • RobActs.For(shopId) -> cena? ; RobActs.Acts
]]

local RobActs = {}

-- o som de cada batida: { nome no Config.Sounds, volume, velocidade }; a cena troca os dela em Sounds
RobActs.Sounds = {
	Step = { { "Hit_Chinelo", 0.35, 0.8 } },
	Hop = { { "Throw", 0.6, 0.85 } },
	Hit = { { "Hit_TacoMadeira", 0.9, 0.9 } },
	Burst = { { "Hit_PeDeCabra", 1, 0.8 }, { "Gaveta", 1, 0.9 }, { "Notas", 0.9, 1 } },
	Pull = { { "Notas", 0.45, 1.5 } },
	Drop = { { "Tchaching", 0.6, 1 } },
	Pour = { { "Notas", 0.6, 1.15 } },
	Spark = { { "Hit_PeDeCabra", 0.35, 1.5 } },
	Key = { { "Decoder", 0.3, 1.6 } },
	Click = { { "Decoder", 0.8, 0.8 } },
	Tune = { { "Tracer", 0.25, 1.9 } },
	Sweat = {}, -- o suor e o susto (Shared/RobMoney) são só desenho
	Bang = {},
	Heart = { { "Hit_Soco", 0.3, 0.5 } }, -- só o som (o coração batendo no suspense): não desenha nada
	-- a vitrine do Lendário (Shared/RobItemsHack): plugou, uma trava estourou (o som e a trava são do VaultLock), a vitrine abriu, levou choque
	Plug = { { "Decoder", 0.8, 1.3 }, { "Hit_Chinelo", 0.5, 1.6 } },
	Pop = {},
	Open = { { "Pistons", 0.9, 1.15 }, { "Slip", 0.6, 0.6 } },
	Shock = { { "Tracer", 0.9, 0.6 }, { "Dizzy", 0.5, 1.4 } },
}

-- as ferramentas (Act.Model): o tamanho e o meio da caixa de cada modelo do Blender, no desenho dele (o test_roubo.py confere com o models.json);
-- Color = a do cabo liso que entra no lugar se o modelo não foi enviado
RobActs.Tools = {
	PeDeCabra = { Size = { 0.3, 3.212, 1.131 }, Center = { 0, 1.286, -0.343 }, Color = { 190, 200, 215 } },
	TacoMadeira = { Size = { 0.65, 3.6, 0.634 }, Center = { 0, 1, 0 }, Color = { 196, 140, 78 } },
	DecodEpico = { Size = { 1.164, 1.931, 0.42 }, Center = { 0.132, 0.175, -0.03 }, Color = { 120, 80, 200 } },
	Macarico = { Size = { 0.89, 3.183, 1.026 }, Center = { 0, 0.531, -0.114 }, Color = { 255, 122, 60 } },
	Ventosa = { Size = { 1.36, 1.18, 1.326 }, Center = { 0, 0.59, 0 }, Color = { 255, 196, 46 } },
	SacoAreia = { Size = { 1.411, 1.38, 1.446 }, Center = { 0.015, 0.69, 0 }, Color = { 240, 228, 200 } },
	Gota = { Size = { 0.55, 0.82, 0.55 }, Center = { 0, 0.41, 0 }, Color = { 70, 178, 255 } },
	PanoMagico = { Size = { 3.72, 3.12, 3.72 }, Center = { 0, 1.52, 0 }, Color = { 128, 58, 214 } },
	VaraPesca = { Size = { 0.631, 5.01, 1.327 }, Center = { 0.135, 1.525, -0.508 }, Color = { 38, 140, 240 } },
	DecodComum = { Size = { 1.164, 1.931, 0.42 }, Center = { 0.132, 0.175, -0.03 }, Color = { 150, 156, 168 } }, -- esta e as duas de baixo são dos gestos no lugar (Shared/RobGestures)
	GazuaEstetoscopio = { Size = { 0.54, 0.526, 0.733 }, Center = { 0, 0, -0.001 }, Color = { 55, 198, 168 } },
	GazuaFerro = { Size = { 0.237, 1.46, 0.347 }, Center = { 0.004, 0.22, -0.053 }, Color = { 220, 228, 242 } },
	Geringonca = { Size = { 1.292, 2.77, 0.423 }, Center = { 0.072, 0.628, 0.004 }, Color = { 238, 222, 184 },
		-- a versão em peças, enquanto o modelo não foi enviado: { nome, tamanho, lugar, cor, giro em Z?, forma? }, no desenho dele
		Blocks = {
			{ "Corpo", { 1.05, 1.45, 0.24 }, { 0, 0, 0 }, { 238, 222, 184 } },
			{ "Tela", { 0.8, 0.34, 0.05 }, { 0, 0.42, -0.13 }, { 203, 206, 176 } },
			{ "Tecla", { 0.2, 0.2, 0.1 }, { -0.27, 0.02, -0.14 }, { 70, 74, 92 } },
			{ "Tecla", { 0.2, 0.2, 0.1 }, { 0, 0.02, -0.14 }, { 70, 74, 92 } },
			{ "Tecla", { 0.2, 0.2, 0.1 }, { 0.27, 0.02, -0.14 }, { 70, 74, 92 } },
			{ "Tecla", { 0.2, 0.2, 0.1 }, { -0.27, -0.26, -0.14 }, { 70, 74, 92 } },
			{ "Tecla", { 0.2, 0.2, 0.1 }, { 0, -0.26, -0.14 }, { 70, 74, 92 } },
			{ "Tecla", { 0.2, 0.2, 0.1 }, { 0.27, -0.26, -0.14 }, { 240, 66, 58 } },
			{ "Fita", { 1.13, 0.2, 0.3 }, { 0, -0.57, 0 }, { 38, 38, 46 }, 9 },
			{ "Antena", { 0.09, 1.15, 0.09 }, { 0.42, 1.2, 0.04 }, { 150, 156, 170 }, -8 },
			{ "Palha", { 0.46, 0.46, 0.46 }, { 0.5, 1.8, 0.04 }, { 128, 134, 150 }, 0, "Ball" },
		} },
}

RobActs.Acts = {} :: { [string]: any }
for _, group in { "RobActsBig", "RobActsSmall", "RobActsNew" } do
	for shopId, act in require((script.Parent :: any)[group]) :: any do
		RobActs.Acts[shopId] = act
	end
end

function RobActs.For(shopId: any): any
	return if type(shopId) == "string" then RobActs.Acts[shopId] else nil
end

return RobActs
