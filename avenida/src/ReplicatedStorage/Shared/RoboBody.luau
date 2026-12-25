--[[
	RoboBody (ModuleScript em ReplicatedStorage > Shared): o DELEGADO ROBÔ em peças redondas, para enquanto o modelo do Blender (DelegadoRobo) não foi
	enviado. Só números, sem serviços do Roblox. Desenhado em pé, no quadro dele: o chão em 0, a frente para -Z, a direita em +X, 24 studs de altura.
	  RoboBody.Joints  - { [junta] = { Of = a junta de cima, At = { x, y, z } o pivô } }. O modelo do Blender tem os mesmos nomes; os pivôs dele vão no
	                     Config.Robo.Look.Joints (vazio = estes)
	  RoboBody.Pieces  - { Joint, Shape, Size, At, Rot (graus), Color, Mat?, Clear?, Tag? }. Shape: "Egg" (bola que estica), "Tube" (cilindro deitado em
	                     X) e "Box". Tag: "Red", "Blue" e "White" (as luzes da sirene), "Cell" (a bateria que pisca), "Eye", "Tail", "Shoe" (os pezinhos da
	                     cabeça, que só aparecem quando ela sai andando) e "Mini" (só no MINI DELEGADO)
	  RoboBody.Donut   - a rosquinha gigante, deitada, com o meio em 0: as mesmas linhas, sem Joint
	  RoboBody.Badge   - o distintivo, uma das peças do MINI DELEGADO
	  RoboBody.Texts   - o que está escrito nele: { Joint, Key ou Text, At, Rot, W, H, Color, Back? }
	  RoboBody.Plinth  - no salão da casa: a base redonda do MINI DELEGADO, no chão, com a frente para -Z (studs, para um mini de 2,6 de altura)
	  RoboBody.Stand   - em cima dela, enquanto faltam peças: o espantalho de delegado (cabo de vassoura, balde, lata de tinta e luvas de borracha)
	  RoboBody.Perch   - onde cada uma das cinco peças fica no espantalho: { x, y, z, rx, ry, rz, o lado maior dela }
]]

local RoboBody = {}

export type Piece = { Joint: string?, Shape: string, Size: { number }, At: { number }, Rot: { number }?, Color: { number }, Mat: string?, Clear: number?, Tag: string? }

RoboBody.Joints = {
	Quadril = { At = { 0, 8.2, 0 } },
	Tronco = { Of = "Quadril", At = { 0, 9.2, 0 } },
	Cabeca = { Of = "Tronco", At = { 0, 16.9, 0 } },
	Bigode = { Of = "Cabeca", At = { 0, 18.5, -4.8 } },
	Sirene = { Of = "Cabeca", At = { 0, 22.2, 0.8 } },
	Portinha = { Of = "Tronco", At = { 1.95, 12.2, 4 } },
	Bateria = { Of = "Tronco", At = { 0, 12.2, 3.3 } },
	PortaSolta = { Of = "Tronco", At = { -3.7, 14.4, -1.5 } },
	OmbroE = { Of = "Tronco", At = { -4.7, 15, 0 } }, AntebracoE = { Of = "OmbroE", At = { -5.5, 11.5, 0 } }, Rosquinheira = { Of = "AntebracoE", At = { -5.6, 8.2, 0 } },
	OmbroD = { Of = "Tronco", At = { 4.7, 15, 0 } }, AntebracoD = { Of = "OmbroD", At = { 5.5, 11.5, 0 } }, Cassetete = { Of = "AntebracoD", At = { 5.6, 8.2, 0 } },
	CoxaE = { Of = "Quadril", At = { -2.5, 7.9, 0 } }, CanelaE = { Of = "CoxaE", At = { -2.75, 5, 0 } }, PeE = { Of = "CanelaE", At = { -3, 2.35, 0.4 } },
	CoxaD = { Of = "Quadril", At = { 2.5, 7.9, 0 } }, CanelaD = { Of = "CoxaD", At = { 2.75, 5, 0 } }, PeD = { Of = "CanelaD", At = { 3, 2.35, 0.4 } },
} :: { [string]: { Of: string?, At: { number } } }

local BLUE, NAVY, SKY, WHITE = { 44, 98, 204 }, { 26, 46, 104 }, { 104, 164, 240 }, { 240, 240, 234 }
local STEEL, DARK, GOLD, RUST = { 178, 188, 204 }, { 46, 50, 64 }, { 255, 198, 58 }, { 176, 98, 56 }
local RED, YELLOW, CREAM, BRUSH = { 230, 52, 50 }, { 255, 194, 40 }, { 255, 242, 208 }, { 92, 58, 34 }
local PINK, DOUGH, GREEN, GREY = { 255, 124, 176 }, { 226, 156, 82 }, { 96, 220, 90 }, { 150, 156, 172 }

local pieces: { Piece } = {}
RoboBody.Pieces = pieces
-- de onde sai a fumaça (a boca de cada cano, na junta Tronco) e a rosquinha (a boca do lançador, na Rosquinheira). O desenho do Blender tem as dele: Config.Robo.Look.Spots
RoboBody.Spots = { Pipes = { { 2.95, 18.7, 2.85 } }, Mouth = { -5.62, 5.4, 0 } }

local function put(joint: string, shape: string, size: { number }, at: { number }, color: { number }, more: any?)
	local piece: any = { Joint = joint, Shape = shape, Size = size, At = at, Color = color }
	for key, value in more or {} do
		piece[key] = value
	end
	table.insert(pieces, piece)
end
-- um cilindro em pé, com o meio em `at`
local function post(joint: string, wide: number, tall: number, at: { number }, color: { number }, more: any?)
	local all = { Rot = { 0, 0, 90 } }
	for key, value in more or {} do
		all[key] = value
	end
	put(joint, "Tube", { tall, wide, wide }, at, color, all)
end
-- um cilindro apontado para a frente
local function disc(joint: string, wide: number, deep: number, at: { number }, color: { number }, more: any?)
	local all = { Rot = { 0, 90, 0 } }
	for key, value in more or {} do
		all[key] = value
	end
	put(joint, "Tube", { deep, wide, wide }, at, color, all)
end

---------------------------------------------------------------------
-- O tronco: um barril de lataria com a faixa branca da polícia, o relógio de ponto no peito e a multa colada
---------------------------------------------------------------------
post("Tronco", 7.9, 4.3, { 0, 12.7, 0 }, BLUE)
put("Tronco", "Egg", { 7.9, 4.6, 7.9 }, { 0, 14.85, 0 }, BLUE)
put("Tronco", "Egg", { 7.9, 4.4, 7.9 }, { 0, 10.55, 0 }, NAVY)
post("Tronco", 8.1, 1.7, { 0, 11.5, 0 }, WHITE)
post("Tronco", 8.16, 0.28, { 0, 12.5, 0 }, GOLD)
post("Tronco", 8.16, 0.28, { 0, 10.55, 0 }, GOLD)
put("Tronco", "Tube", { 9.6, 2.3, 2.3 }, { 0, 15, 0 }, DARK) -- o eixo dos ombros
post("Tronco", 3.6, 1.1, { 0, 16.7, 0 }, DARK, { Mat = "Metal" }) -- o pescoço, de sanfona
post("Tronco", 4.2, 0.4, { 0, 16.5, 0 }, STEEL, { Mat = "Metal" })
post("Tronco", 4.2, 0.4, { 0, 17, 0 }, STEEL, { Mat = "Metal" })
-- o relógio de ponto
disc("Tronco", 3.7, 0.9, { 0.75, 14.15, -3.75 }, GOLD, { Mat = "Metal" })
disc("Tronco", 3.05, 1.05, { 0.75, 14.15, -3.8 }, CREAM)
put("Tronco", "Box", { 0.26, 1.15, 0.12 }, { 0.75, 14.6, -4.38 }, DARK)
put("Tronco", "Box", { 0.24, 0.9, 0.12 }, { 1.08, 13.93, -4.38 }, RED, { Rot = { 0, 0, 58 } })
put("Tronco", "Egg", { 0.45, 0.45, 0.3 }, { 0.75, 14.15, -4.42 }, DARK)
for i = 0, 3 do
	local a = math.rad(i * 90)
	put("Tronco", "Egg", { 0.26, 0.26, 0.16 }, { 0.75 + math.sin(a) * 1.22, 14.15 + math.cos(a) * 1.22, -4.34 }, DARK)
end
put("Tronco", "Box", { 1.5, 1.1, 0.12 }, { 0.75, 12.15, -4.12 }, CREAM, { Rot = { -6, 0, -4 } }) -- o cartão saindo do relógio
-- a multa, torta, com o durex
put("Tronco", "Box", { 1.5, 1.9, 0.08 }, { -2.05, 14, -3.55 }, { 255, 226, 92 }, { Rot = { 0, 26, 9 } })
put("Tronco", "Box", { 0.9, 0.34, 0.1 }, { -2.2, 14.95, -3.5 }, { 250, 250, 244 }, { Rot = { 0, 26, 9 }, Clear = 0.25 })
-- remendos, parafusos e ferrugem
put("Tronco", "Egg", { 2.1, 1.5, 0.5 }, { 2.7, 10.2, -2.75 }, RUST, { Rot = { 0, -44, 0 } })
put("Tronco", "Egg", { 0.5, 2, 2.3 }, { 3.72, 13.6, 1.5 }, SKY, { Rot = { 0, -20, 12 } })
for _, at in { { -3.1, 11.5, -2.6 }, { 3.1, 11.5, -2.6 }, { -4.05, 11.5, 0.2 }, { 4.05, 11.5, 0.2 }, { -3.1, 11.5, 2.6 }, { 3.1, 11.5, 2.6 } } do
	put("Tronco", "Egg", { 0.62, 0.62, 0.62 }, at, STEEL, { Mat = "Metal" })
end
-- nas costas: a boca da portinha e, lá no fundo, o escuro
put("Tronco", "Tube", { 4.3, 1, 1 }, { 0, 14.35, 3.55 }, STEEL, { Mat = "Metal" })
put("Tronco", "Tube", { 4.3, 1, 1 }, { 0, 10.05, 3.55 }, STEEL, { Mat = "Metal" })
post("Tronco", 1, 4.3, { -2.15, 12.2, 3.55 }, STEEL, { Mat = "Metal" })
post("Tronco", 1, 4.3, { 2.15, 12.2, 3.55 }, STEEL, { Mat = "Metal" })
for _, at in { { -2.15, 14.35 }, { 2.15, 14.35 }, { -2.15, 10.05 }, { 2.15, 10.05 } } do
	put("Tronco", "Egg", { 1.15, 1.15, 1.15 }, { at[1], at[2], 3.55 }, STEEL, { Mat = "Metal" })
end
put("Tronco", "Box", { 3.6, 3.8, 1.2 }, { 0, 12.2, 3.05 }, { 24, 24, 34 })
-- o escapamento, no ombro direito
post("Tronco", 0.95, 3.2, { 2.6, 17, 2.5 }, STEEL, { Rot = { -14, 0, 76 }, Mat = "Metal" })
post("Tronco", 1.25, 0.5, { 2.95, 18.45, 2.85 }, DARK, { Rot = { -14, 0, 76 }, Mat = "Metal" })
-- o pombo mascarado, dormindo no ombro esquerdo
put("Tronco", "Egg", { 1.5, 1.35, 1.9 }, { -3.75, 17.2, 0.5 }, GREY)
put("Tronco", "Egg", { 1, 0.95, 1 }, { -3.75, 17.95, -0.4 }, { 122, 130, 152 })
put("Tronco", "Egg", { 1.06, 0.36, 1.02 }, { -3.75, 18, -0.44 }, { 28, 28, 38 })
put("Tronco", "Egg", { 0.28, 0.24, 0.5 }, { -3.75, 17.8, -0.95 }, YELLOW)
put("Tronco", "Egg", { 0.62, 0.3, 1.3 }, { -3.75, 17.1, 1.55 }, { 122, 130, 152 }, { Rot = { 18, 0, 0 } })

---------------------------------------------------------------------
-- A portinha, a bateria e a porta de viatura pendurada
---------------------------------------------------------------------
put("Portinha", "Box", { 3.7, 3.9, 0.3 }, { 0, 12.2, 4.02 }, BLUE)
put("Portinha", "Tube", { 3.7, 0.55, 0.55 }, { 0, 14.1, 4.05 }, YELLOW)
put("Portinha", "Tube", { 3.7, 0.55, 0.55 }, { 0, 10.3, 4.05 }, YELLOW)
post("Portinha", 0.55, 3.8, { -1.85, 12.2, 4.05 }, YELLOW)
post("Portinha", 0.55, 3.8, { 1.85, 12.2, 4.05 }, YELLOW)
put("Portinha", "Egg", { 2.3, 2.3, 0.4 }, { 0.1, 12.2, 4.12 }, WHITE)
put("Portinha", "Egg", { 0.5, 1.2, 0.6 }, { -1.3, 12.2, 4.35 }, STEEL, { Mat = "Metal" })
post("Bateria", 1.75, 2.7, { 0, 12.1, 3.75 }, GREEN, { Tag = "Cell" })
post("Bateria", 1.85, 0.75, { 0, 13.2, 3.75 }, DARK)
post("Bateria", 1.85, 0.4, { 0, 10.8, 3.75 }, DARK)
post("Bateria", 0.8, 0.45, { 0, 13.7, 3.75 }, GOLD, { Mat = "Metal" })
put("Bateria", "Box", { 0.95, 0.26, 0.2 }, { 0, 12.1, 4.6 }, WHITE)
put("Bateria", "Box", { 0.26, 0.95, 0.2 }, { 0, 12.1, 4.6 }, WHITE)
put("PortaSolta", "Egg", { 0.7, 3.5, 4.2 }, { -4.15, 12.6, -1.1 }, WHITE, { Rot = { 0, 24, 5 } })
put("PortaSolta", "Egg", { 0.76, 1.5, 3 }, { -4.2, 13.35, -1.1 }, { 58, 84, 128 }, { Rot = { 0, 24, 5 } })
put("PortaSolta", "Egg", { 0.5, 0.3, 0.9 }, { -4.45, 12.2, -0.4 }, STEEL, { Rot = { 0, 24, 5 }, Mat = "Metal" })
put("PortaSolta", "Egg", { 0.4, 0.75, 0.75 }, { -4.5, 11.75, -1.4 }, GOLD, { Rot = { 0, 24, 5 } })

---------------------------------------------------------------------
-- A cabeça: a frente de uma viatura amassada. Os faróis são os olhos, o para-choque é o queixo
---------------------------------------------------------------------
put("Cabeca", "Egg", { 8.3, 3.9, 10.4 }, { 0, 18.6, 0.5 }, BLUE)
put("Cabeca", "Egg", { 7.7, 2.5, 5.2 }, { 0, 19.55, -1.9 }, BLUE) -- o capô
put("Cabeca", "Egg", { 8.5, 2.2, 5 }, { 0, 18.7, 1.1 }, WHITE) -- as portas brancas
put("Cabeca", "Egg", { 6.7, 4.3, 6.2 }, { 0, 20.35, 1 }, { 58, 92, 146 }) -- os vidros
put("Cabeca", "Egg", { 6.5, 1.9, 5.5 }, { 0.1, 21.55, 1 }, WHITE, { Rot = { 0, 0, -3 } })
put("Cabeca", "Tube", { 6.55, 0.5, 0.5 }, { 0, 20.6, 1.1 }, WHITE, { Rot = { 0, 0, 0 } }) -- a coluna entre os vidros
put("Cabeca", "Egg", { 2.1, 0.7, 1.9 }, { 2, 22, 1.9 }, SKY, { Rot = { 8, 0, -22 } }) -- o amassado do teto
put("Cabeca", "Egg", { 1.7, 1.2, 0.5 }, { -1.5, 20.1, -3.6 }, SKY, { Rot = { -38, 8, 14 } }) -- e o do capô
for side = -1, 1, 2 do
	-- os faróis são os olhos
	put("Cabeca", "Egg", { 2.75, 2.75, 1.5 }, { side * 2.2, 19.5, -4.05 }, STEEL, { Rot = { 0, side * -16, 0 }, Mat = "Metal" })
	put("Cabeca", "Egg", { 2.35, 2.35, 1.5 }, { side * 2.24, 19.5, -4.3 }, CREAM, { Rot = { 0, side * -16, 0 }, Tag = "Eye" })
	put("Cabeca", "Egg", { 1.05, 1.2, 0.5 }, { side * 1.95, 19.35, -5.02 }, { 30, 30, 42 }, { Rot = { 0, side * -16, 0 } })
	put("Cabeca", "Egg", { 0.36, 0.36, 0.3 }, { side * 1.95 + 0.22, 19.68, -5.2 }, { 255, 255, 255 })
	put("Cabeca", "Egg", { 3.2, 0.95, 1.3 }, { side * 2.15, 20.72, -4.35 }, NAVY, { Rot = { 0, side * -14, side * 20 } }) -- a sobrancelha brava
	-- as quatro rodas, dos lados: as da frente parecem orelhas
	for _, z in { -2.2, 3.4 } do
		put("Cabeca", "Tube", { 1.1, 2.7, 2.7 }, { side * 3.95, 17.5, z }, { 36, 36, 46 })
		put("Cabeca", "Tube", { 1.2, 1.5, 1.5 }, { side * 3.98, 17.5, z }, STEEL, { Mat = "Metal" })
		put("Cabeca", "Egg", { 0.5, 0.7, 0.7 }, { side * 4.6, 17.5, z }, GOLD)
		put("Cabeca", "Egg", { 1.5, 2.4, 3.5 }, { side * 3.45, 18.35, z }, BLUE) -- o para-lama
	end
	put("Cabeca", "Tube", { 1.1, 0.3, 0.3 }, { side * 3.6, 20.1, -1 }, DARK)
	put("Cabeca", "Egg", { 0.8, 1.2, 1.3 }, { side * 4.3, 20.2, -1 }, BLUE) -- os retrovisores
	put("Cabeca", "Egg", { 0.8, 0.8, 0.5 }, { side * 2.6, 18.9, 5.1 }, RED, { Tag = "Tail" }) -- a lanterna de trás
end
-- a grade e o para-choque
for i = 0, 2 do
	put("Cabeca", "Tube", { 3.4 - i * 0.3, 0.34, 0.34 }, { 0, 18 - i * 0.42, -4.62 + i * 0.16 }, STEEL, { Mat = "Metal" })
end
put("Cabeca", "Tube", { 5.4, 1.2, 1.2 }, { 0.1, 16.95, -3.7 }, STEEL, { Rot = { 0, 0, -3 }, Mat = "Metal" })
put("Cabeca", "Egg", { 2, 1.25, 1.6 }, { -2.8, 17.1, -3.4 }, STEEL, { Rot = { 0, 24, 0 }, Mat = "Metal" })
put("Cabeca", "Egg", { 2, 1.25, 1.6 }, { 2.95, 16.8, -3.4 }, STEEL, { Rot = { 0, -24, 0 }, Mat = "Metal" })
put("Cabeca", "Tube", { 5.4, 1, 1 }, { 0, 17.3, 5 }, STEEL, { Mat = "Metal" }) -- o de trás
put("Cabeca", "Box", { 2, 0.76, 0.12 }, { 0.15, 16.9, -4.33 }, WHITE, { Rot = { 0, 0, -5 } })
put("Cabeca", "Tube", { 2.4, 0.14, 0.14 }, { 2.9, 22.4, 3.1 }, DARK, { Rot = { 0, 0, 74 } }) -- a antena
put("Cabeca", "Egg", { 0.5, 0.5, 0.5 }, { 3.24, 23.55, 3.1 }, RED)
-- o bigodão de escova de rua
put("Bigode", "Tube", { 1.5, 0.8, 0.8 }, { 0, 18.55, -5.05 }, YELLOW)
for side = -1, 1, 2 do
	put("Bigode", "Egg", { 2.5, 1.55, 1.3 }, { side * 1.3, 18.3, -5.1 }, BRUSH, { Rot = { 0, side * -8, side * -14 } })
	put("Bigode", "Egg", { 2.2, 1.2, 1.1 }, { side * 2.8, 18.05, -4.85 }, BRUSH, { Rot = { 0, side * -18, side * 8 } })
	put("Bigode", "Egg", { 1.7, 0.8, 0.8 }, { side * 3.95, 18.4, -4.4 }, BRUSH, { Rot = { 0, side * -26, side * 42 } })
	put("Bigode", "Egg", { 2, 0.5, 0.6 }, { side * 1.55, 18.66, -5.45 }, { 132, 88, 52 }, { Rot = { 0, side * -8, side * -12 } })
end
-- a sirene
put("Sirene", "Tube", { 5, 0.75, 0.9 }, { 0, 22.45, 0.8 }, DARK)
put("Sirene", "Egg", { 2.1, 1.9, 1.9 }, { -1.5, 23.05, 0.8 }, RED, { Tag = "Red" })
put("Sirene", "Egg", { 2.1, 1.9, 1.9 }, { 1.5, 23.05, 0.8 }, { 52, 120, 255 }, { Tag = "Blue" })
put("Sirene", "Egg", { 1.1, 1.4, 1.3 }, { 0, 22.95, 0.8 }, CREAM, { Tag = "White" })

---------------------------------------------------------------------
-- Os braços: a rosquinheira na esquerda, o cassetete de poste na direita
---------------------------------------------------------------------
for side = -1, 1, 2 do
	local up, low = if side < 0 then "OmbroE" else "OmbroD", if side < 0 then "AntebracoE" else "AntebracoD"
	put(up, "Egg", { 3.7, 3.4, 3.7 }, { side * 5.1, 15.15, 0 }, BLUE)
	put(up, "Egg", { 3.8, 0.75, 3.8 }, { side * 5.1, 15.5, 0 }, WHITE)
	put(up, "Egg", { 0.7, 0.7, 0.7 }, { side * 6.85, 15.2, 0 }, GOLD, { Mat = "Metal" })
	post(up, 1.6, 2.8, { side * 5.3, 13, 0 }, DARK)
	for i = 0, 2 do
		post(up, 1.95, 0.42, { side * 5.3, 13.7 - i * 0.75, 0 }, STEEL, { Mat = "Metal" }) -- a mola do braço
	end
	put(low, "Egg", { 2.3, 2.3, 2.3 }, { side * 5.5, 11.5, 0 }, STEEL, { Mat = "Metal" })
	post(low, 2.6, 2.2, { side * 5.55, 9.9, 0 }, WHITE)
	put(low, "Egg", { 2.6, 1.2, 2.6 }, { side * 5.55, 11, 0 }, WHITE)
	post(low, 2.95, 0.6, { side * 5.58, 8.95, 0 }, BLUE)
end
-- a caixa de rosquinha virada canhão, com uma rosquinha na boca
post("Rosquinheira", 3.3, 2.3, { -5.62, 7.3, 0 }, PINK)
post("Rosquinheira", 3.45, 0.5, { -5.62, 7.9, 0 }, WHITE)
post("Rosquinheira", 3.45, 0.5, { -5.62, 6.9, 0 }, WHITE)
for i = 0, 7 do
	local a = i / 8 * math.pi * 2
	local x, z = math.cos(a) * 1.3, math.sin(a) * 1.3
	put("Rosquinheira", "Egg", { 1.35, 1.25, 1.35 }, { -5.62 + x, 6.05, z }, DOUGH)
	put("Rosquinheira", "Egg", { 1.25, 0.7, 1.25 }, { -5.62 + x, 5.6, z }, { 122, 66, 40 })
end
-- a mão e o poste de luz, apontado para a frente
put("Cassetete", "Egg", { 2.5, 2.3, 2.5 }, { 5.6, 7.7, 0 }, STEEL, { Mat = "Metal" })
for i = 0, 2 do
	put("Cassetete", "Egg", { 2.3, 0.75, 0.85 }, { 5.6, 7.3, -1 + i * 0.85 }, DARK)
end
disc("Cassetete", 0.95, 9.4, { 5.6, 7.6, -4.2 }, { 58, 74, 84 })
disc("Cassetete", 1.35, 0.6, { 5.6, 7.6, -2 }, GOLD)
disc("Cassetete", 1.3, 0.6, { 5.6, 7.6, -6.6 }, { 58, 74, 84 })
disc("Cassetete", 1.45, 0.7, { 5.6, 7.6, 0.8 }, DARK)
disc("Cassetete", 1.9, 0.5, { 5.6, 7.6, -8.9 }, { 58, 74, 84 })
put("Cassetete", "Egg", { 2.3, 2.3, 2.5 }, { 5.6, 7.6, -9.9 }, { 255, 232, 160 }, { Tag = "White" })
disc("Cassetete", 1.2, 0.5, { 5.6, 7.6, -11.05 }, { 58, 74, 84 })

---------------------------------------------------------------------
-- O quadril e as pernas; os pés são dois fuscas de brinquedo
---------------------------------------------------------------------
put("Quadril", "Egg", { 6.9, 3.5, 5.6 }, { 0, 8.35, 0 }, NAVY)
post("Quadril", 7, 0.95, { 0, 9.25, 0 }, DARK)
disc("Quadril", 1.9, 0.6, { 0, 9.25, -3.4 }, GOLD, { Mat = "Metal" })
put("Quadril", "Egg", { 0.95, 0.95, 0.5 }, { 0, 9.25, -3.7 }, RED)
for side = -1, 1, 2 do
	local thigh, shin, foot = if side < 0 then "CoxaE" else "CoxaD", if side < 0 then "CanelaE" else "CanelaD", if side < 0 then "PeE" else "PeD"
	put(thigh, "Egg", { 2.7, 2.7, 2.7 }, { side * 2.5, 7.9, 0 }, STEEL, { Mat = "Metal" })
	post(thigh, 2, 2.5, { side * 2.62, 6.5, 0 }, BLUE)
	put(shin, "Egg", { 2.5, 2.5, 2.5 }, { side * 2.75, 5, 0 }, STEEL, { Mat = "Metal" })
	put(shin, "Egg", { 1.7, 1.7, 0.9 }, { side * 2.75, 5.05, -1 }, GOLD) -- a joelheira
	post(shin, 1.5, 2.3, { side * 2.87, 3.7, 0.2 }, DARK)
	for i = 0, 2 do
		post(shin, 1.95, 0.4, { side * 2.87, 4.2 - i * 0.6, 0.2 }, STEEL, { Mat = "Metal" })
	end
	local paint = if side < 0 then YELLOW else RED
	local x = side * 3
	put(foot, "Egg", { 3.5, 2.1, 6.6 }, { x, 1.35, -0.5 }, paint)
	put(foot, "Egg", { 3, 2.3, 3.9 }, { x, 2.05, 0 }, paint)
	put(foot, "Egg", { 2.75, 1.35, 4.05 }, { x, 2.35, -0.05 }, { 52, 82, 130 }) -- os vidros
	put(foot, "Egg", { 2.5, 1.2, 3 }, { x, 2.75, 0.1 }, paint)
	for _, z in { -2.3, 1.5 } do
		for out = -1, 1, 2 do
			put(foot, "Egg", { 1.15, 1.7, 2.1 }, { x + out * 1.5, 1.15, z }, paint)
			put(foot, "Tube", { 0.7, 1.45, 1.45 }, { x + out * 1.65, 0.73, z }, { 34, 34, 44 })
			put(foot, "Egg", { 0.3, 0.72, 0.72 }, { x + out * 2, 0.73, z }, CREAM)
		end
	end
	for out = -1, 1, 2 do
		put(foot, "Egg", { 0.78, 0.78, 0.6 }, { x + out * 1.02, 1.6, -3.42 }, CREAM)
	end
	put(foot, "Tube", { 3.1, 0.4, 0.4 }, { x, 0.8, -3.75 }, STEEL, { Mat = "Metal" })
	put(foot, "Tube", { 3.1, 0.4, 0.4 }, { x, 0.8, 2.75 }, STEEL, { Mat = "Metal" })
	-- os pezinhos que a cabeça ganha quando vai embora
	put("Cabeca", "Egg", { 1.9, 1.2, 2.8 }, { side * 1.8, 16, -0.6 }, paint, { Tag = "Shoe" })
	post("Cabeca", 0.7, 1.1, { side * 1.8, 16.7, 0 }, STEEL, { Tag = "Shoe", Mat = "Metal" })
end

---------------------------------------------------------------------
-- A rosquinha gigante (deitada; o buraco para cima)
---------------------------------------------------------------------
local donut: { Piece } = {}
RoboBody.Donut = donut
local CANDY = { { 255, 255, 255 }, { 90, 200, 255 }, { 255, 214, 64 }, { 120, 230, 120 } }
for i = 0, 9 do
	local a = i / 10 * math.pi * 2
	local x, z = math.cos(a) * 1.5, math.sin(a) * 1.5
	local turn = { 0, -math.deg(a), 0 }
	table.insert(donut, { Shape = "Egg", Size = { 1.75, 1.6, 1.75 }, At = { x, 0, z }, Rot = turn, Color = DOUGH })
	table.insert(donut, { Shape = "Egg", Size = { 1.72, 1.1, 1.8 }, At = { x, 0.42, z }, Rot = turn, Color = PINK })
	local b = a + 0.3
	local r = 1.5 + (if i % 2 == 0 then 0.36 else -0.3)
	table.insert(donut, { Shape = "Egg", Size = { 0.5, 0.2, 0.2 }, At = { math.cos(b) * r, 0.95, math.sin(b) * r }, Rot = { 0, i * 67, 0 }, Color = CANDY[i % #CANDY + 1] })
end

-- o distintivo: uma das cinco peças do MINI DELEGADO (as outras quatro são pedaços do corpo). Virado para -Z
local badge: { Piece } = {}
RoboBody.Badge = badge
table.insert(badge, { Shape = "Tube", Size = { 0.3, 1.7, 1.7 }, At = { 0, 0, 0 }, Rot = { 0, 90, 0 }, Color = GOLD, Mat = "Metal" })
for i = 0, 4 do -- as cinco pontas, com uma bolinha em cada
	local a = math.rad(i * 72)
	table.insert(badge, { Shape = "Egg", Size = { 0.62, 1.3, 0.3 }, At = { math.sin(a) * 0.72, math.cos(a) * 0.72, 0 }, Rot = { 0, 0, -i * 72 }, Color = GOLD, Mat = "Metal" })
	table.insert(badge, { Shape = "Egg", Size = { 0.36, 0.36, 0.36 }, At = { math.sin(a) * 1.36, math.cos(a) * 1.36, 0 }, Color = CREAM })
end
table.insert(badge, { Shape = "Tube", Size = { 0.4, 1.15, 1.15 }, At = { 0, 0, -0.04 }, Rot = { 0, 90, 0 }, Color = BLUE })
table.insert(badge, { Shape = "Egg", Size = { 0.95, 0.34, 0.24 }, At = { 0, -0.06, -0.22 }, Color = BRUSH })

-- o canto do MINI DELEGADO no salão da casa: a base, o espantalho que espera as peças e o lugar de cada uma (studs, para um mini de 2,6 de altura)
local UP = { 0, 0, 90 }
RoboBody.Plinth = {
	{ Shape = "Tube", Size = { 0.1, 2.3, 2.3 }, At = { 0, 0.05, 0 }, Rot = UP, Color = GOLD },
	{ Shape = "Tube", Size = { 0.24, 2.1, 2.1 }, At = { 0, 0.12, 0 }, Rot = UP, Color = NAVY },
} :: { Piece }
local WOOD = { 206, 150, 92 }
local stand: { Piece } = {
	{ Shape = "Tube", Size = { 2.4, 0.16, 0.16 }, At = { 0, 1.3, 0 }, Rot = UP, Color = WOOD }, -- o cabo de vassoura
	{ Shape = "Tube", Size = { 0.96, 1.1, 1.1 }, At = { 0, 1.36, 0 }, Rot = UP, Color = BLUE }, -- a lata de tinta
	{ Shape = "Tube", Size = { 0.1, 1.2, 1.2 }, At = { 0, 0.9, 0 }, Rot = UP, Color = STEEL, Mat = "Metal" },
	{ Shape = "Tube", Size = { 0.1, 1.2, 1.2 }, At = { 0, 1.84, 0 }, Rot = UP, Color = STEEL, Mat = "Metal" },
	{ Shape = "Tube", Size = { 2.5, 0.14, 0.14 }, At = { 0, 1.66, 0.05 }, Color = WOOD }, -- os braços
	{ Shape = "Tube", Size = { 0.74, 0.96, 0.96 }, At = { 0, 2.32, 0 }, Rot = UP, Color = STEEL, Mat = "Metal" }, -- o balde na cabeça
	{ Shape = "Tube", Size = { 0.12, 1.08, 1.08 }, At = { 0, 1.99, 0 }, Rot = UP, Color = GREY, Mat = "Metal" },
	{ Shape = "Egg", Size = { 0.92, 0.2, 0.92 }, At = { 0, 2.68, 0 }, Color = STEEL, Mat = "Metal" },
}
RoboBody.Stand = stand
for side = -1, 1, 2 do
	table.insert(stand, { Shape = "Egg", Size = { 0.34, 0.38, 0.16 }, At = { side * 0.2, 2.44, -0.43 }, Color = WHITE }) -- os olhos pintados no balde
	table.insert(stand, { Shape = "Egg", Size = { 0.15, 0.19, 0.08 }, At = { side * 0.15, 2.42, -0.51 }, Color = { 26, 26, 36 } })
	table.insert(stand, { Shape = "Egg", Size = { 0.4, 0.13, 0.14 }, At = { side * 0.21, 2.62, -0.44 }, Rot = { 0, 0, side * 16 }, Color = NAVY })
	table.insert(stand, { Shape = "Tube", Size = { 0.2, 0.3, 0.3 }, At = { side * 1.1, 1.66, 0.05 }, Color = YELLOW }) -- as luvas de borracha
	table.insert(stand, { Shape = "Egg", Size = { 0.32, 0.4, 0.2 }, At = { side * 1.24, 1.5, 0.05 }, Color = YELLOW })
	for finger = -1, 1 do
		table.insert(stand, { Shape = "Egg", Size = { 0.11, 0.32, 0.11 }, At = { side * 1.24 + finger * 0.1, 1.28, 0.05 }, Rot = { 0, 0, finger * 12 }, Color = YELLOW })
	end
end
RoboBody.Perch = {
	{ 0, 2.9, 0, 0, 0, 0, 1 }, -- a sirene, em cima do balde
	{ 0, 1.52, -0.6, 0, 0, 0, 0.56 }, -- o distintivo, no peito
	{ 0, 2.14, -0.52, 0, 0, 0, 1.1 }, -- o bigode, embaixo dos olhos
	{ 0, 1.06, -0.62, 0, 180, 0, 0.5 }, -- a bateria, na barriga
	{ -0.62, 0.5, -0.4, 0, 24, 0, 1.05 }, -- o pezinho, no chão
}

-- o que está escrito: a chapa aponta para -Z antes do giro
RoboBody.Texts = {
	{ Joint = "Tronco", Key = "ROBO_CHEST", At = { 0, 11.5, -4.1 }, W = 5.2, H = 1.25, Color = { 26, 46, 104 } },
	{ Joint = "Tronco", Key = "ROBO_FINE", At = { -2.09, 14, -3.62 }, Rot = { 0, 26, 9 }, W = 1.36, H = 0.6, Color = { 196, 40, 40 } },
	{ Joint = "Cabeca", Text = "R0B0-24", At = { 0.15, 16.9, -4.41 }, Rot = { 0, 0, -5 }, W = 1.75, H = 0.6, Color = { 40, 46, 78 } },
	{ Joint = "Portinha", Key = "ROBO_DOOR", At = { 0.1, 12.2, 4.34 }, Rot = { 0, 180, 0 }, W = 2, H = 0.9, Color = { 214, 40, 52 } },
} :: { any }

return RoboBody
