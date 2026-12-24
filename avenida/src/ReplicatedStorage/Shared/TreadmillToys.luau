--[[
	TreadmillToys (ModuleScript em ReplicatedStorage > Shared)
	O que os mini-jogos da esteira desenham com peças: as letras e os números de balão, o boleto bravo, a moeda e a faixa de pedestre. Puro, só
	listas de peças: a tela (TreadmillGames) e a prévia fora do Roblox (tools/preview/esteira) montam as mesmas.
	Uma peça = { Shape = "Ball" | "Block" | "Cylinder" (o cilindro corre no X), Size = { x, y, z }, At = { x, y, z, rx, ry, rz } (graus),
	Color = { r, g, b }, Neon = true? }. Tudo olha para o +Z, com o pé (ou o meio) na origem.
	  Toys.Text(text, look): Glyphs     as letras, uma tabela por letra: { Rows = peças, X = o meio dela }; look = { Tall, Fat, Gap, Color }. Letra que não
	                                    existe vira espaço. Glyphs.Width = a largura inteira
	  Toys.Beside(word, digit, space): (number, number)   o meio de cada um, no placar, com a palavra e o número lado a lado (as larguras deles)
	  Toys.Board(look): (peças, peças)  o placar (Config.FX.TreadmillPlay.Board): a placa com a moldura de cano, e as lâmpadas, em volta e na ordem
	  Toys.Has(text): boolean           dá para escrever isso em balão?
	  Toys.Rows(thing): peças           a coisa em peças: o boleto (1,8 x 2,9 studs, com código de barras, cara feia e pés), a moeda de pé (1,1 stud) e,
	                                    enquanto o modelo do Blender não chega na tela, uma versão simples das outras
	  Toys.Models                       os modelos do Blender que cada coisa usa: { Model, Scale, Lift (sobe ou afunda) }
	  Toys.Place(item, way, n, t, look): { x, y, z, rx, ry, rz }   onde a coisa de número n está no instante t, no frame da esteira (x para o painel é
	                                    -X, y acima da lona), e o giro em graus: CFrame.new(x, y, z) * Angles(0, ry, 0) * Angles(rx, 0, rz). O modelo entra
	                                    com o -Z dele para a frente, e as peças daqui com o +Z. look = de que lado a câmera está (1 ou -1): o caramelo
	                                    dorme com o focinho para ela. way é o Play.Way
]]

local Config = require(script.Parent.Config)

local Toys = {}

export type Piece = { Shape: string, Size: { number }, At: { number }, Color: { number }, Neon: boolean? }
export type Glyph = { Rows: { Piece }, X: number }

Toys.Models = {
	Cone = { Model = "Cone", Scale = 0.8, Lift = 0 },
	Chinelo = { Model = "Chinelo", Scale = 2.1, Lift = 0.21 },
	Banana = { Model = "CascaBanana", Scale = 0.9, Lift = 0 },
	Caramelo = { Model = "Cachorro", Scale = 1.35, Lift = -0.7 },
	Nota = { Model = "NotaChao", Scale = 0.62, Lift = 0 },
	Coxinha = { Model = "ItemCoxinha", Scale = 0.52, Lift = -0.83 },
}

-- as letras num quadrado de altura 1 (o y sobe): cada traço é uma linha que passa pelos pontos
local LETTERS: { [string]: { { { number } } } } = {
	["1"] = { { { 0, 0.76 }, { 0.24, 1 }, { 0.24, 0 } } },
	["2"] = { { { 0, 0.76 }, { 0.09, 0.93 }, { 0.3, 1 }, { 0.51, 0.93 }, { 0.6, 0.75 }, { 0.53, 0.56 }, { 0, 0 }, { 0.62, 0 } } },
	["3"] = {
		{ { 0, 0.88 }, { 0.14, 0.98 }, { 0.32, 1 }, { 0.52, 0.92 }, { 0.58, 0.76 }, { 0.48, 0.6 }, { 0.26, 0.54 } },
		{ { 0.26, 0.54 }, { 0.5, 0.47 }, { 0.62, 0.27 }, { 0.53, 0.08 }, { 0.31, 0 }, { 0.12, 0.03 }, { 0, 0.14 } },
	},
	["0"] = { { { 0.31, 1 }, { 0.1, 0.9 }, { 0, 0.68 }, { 0, 0.32 }, { 0.1, 0.1 }, { 0.31, 0 }, { 0.52, 0.1 }, { 0.62, 0.32 }, { 0.62, 0.68 }, { 0.52, 0.9 }, { 0.31, 1 } } },
	["4"] = { { { 0.46, 0 }, { 0.46, 1 }, { 0, 0.3 }, { 0.64, 0.3 } } },
	["5"] = { { { 0.55, 1 }, { 0.08, 1 }, { 0.04, 0.56 }, { 0.3, 0.63 }, { 0.53, 0.53 }, { 0.62, 0.31 }, { 0.53, 0.08 }, { 0.3, 0 }, { 0.1, 0.03 }, { 0, 0.13 } } },
	["6"] = { { { 0.48, 1 }, { 0.2, 0.8 }, { 0.04, 0.52 }, { 0, 0.3 }, { 0.1, 0.08 }, { 0.31, 0 }, { 0.52, 0.08 }, { 0.62, 0.3 }, { 0.52, 0.51 }, { 0.31, 0.58 }, { 0.08, 0.47 } } },
	["7"] = { { { 0, 1 }, { 0.6, 1 }, { 0.2, 0 } } },
	["8"] = {
		{ { 0.31, 0.55 }, { 0.11, 0.64 }, { 0.06, 0.8 }, { 0.14, 0.95 }, { 0.31, 1 }, { 0.48, 0.95 }, { 0.56, 0.8 }, { 0.51, 0.64 }, { 0.31, 0.55 } },
		{ { 0.31, 0.55 }, { 0.08, 0.43 }, { 0, 0.25 }, { 0.1, 0.06 }, { 0.31, 0 }, { 0.52, 0.06 }, { 0.62, 0.25 }, { 0.54, 0.43 }, { 0.31, 0.55 } },
	},
	["9"] = { { { 0.14, 0 }, { 0.42, 0.2 }, { 0.58, 0.48 }, { 0.62, 0.7 }, { 0.52, 0.92 }, { 0.31, 1 }, { 0.1, 0.92 }, { 0, 0.7 }, { 0.1, 0.49 }, { 0.31, 0.42 }, { 0.54, 0.53 } } },
	["/"] = { { { 0, 0 }, { 0.42, 1 } } },
	["!"] = { { { 0, 1 }, { 0, 0.36 } }, { { 0, 0 } } },
	A = { { { 0, 0 }, { 0.32, 1 }, { 0.64, 0 } }, { { 0.12, 0.33 }, { 0.52, 0.33 } } },
	B = { { { 0, 0 }, { 0, 1 }, { 0.33, 1 }, { 0.51, 0.91 }, { 0.53, 0.73 }, { 0.4, 0.57 }, { 0, 0.54 } }, { { 0.4, 0.55 }, { 0.6, 0.4 }, { 0.6, 0.16 }, { 0.42, 0 }, { 0, 0 } } },
	C = { { { 0.6, 0.8 }, { 0.48, 0.95 }, { 0.3, 1 }, { 0.1, 0.9 }, { 0, 0.68 }, { 0, 0.32 }, { 0.1, 0.1 }, { 0.3, 0 }, { 0.48, 0.05 }, { 0.6, 0.2 } } },
	E = { { { 0.52, 1 }, { 0, 1 }, { 0, 0 }, { 0.52, 0 } }, { { 0, 0.5 }, { 0.44, 0.5 } } },
	F = { { { 0.52, 1 }, { 0, 1 }, { 0, 0 } }, { { 0, 0.5 }, { 0.42, 0.5 } } },
	G = { { { 0.6, 0.8 }, { 0.48, 0.95 }, { 0.3, 1 }, { 0.1, 0.9 }, { 0, 0.68 }, { 0, 0.32 }, { 0.1, 0.1 }, { 0.3, 0 }, { 0.5, 0.06 }, { 0.62, 0.24 }, { 0.62, 0.45 }, { 0.36, 0.45 } } },
	I = { { { 0, 1 }, { 0, 0 } } },
	J = { { { 0.5, 1 }, { 0.5, 0.28 }, { 0.42, 0.08 }, { 0.24, 0 }, { 0.08, 0.06 }, { 0, 0.22 } } },
	L = { { { 0, 1 }, { 0, 0 }, { 0.5, 0 } } },
	M = { { { 0, 0 }, { 0, 1 }, { 0.38, 0.42 }, { 0.76, 1 }, { 0.76, 0 } } },
	O = { { { 0.31, 1 }, { 0.1, 0.9 }, { 0, 0.68 }, { 0, 0.32 }, { 0.1, 0.1 }, { 0.31, 0 }, { 0.52, 0.1 }, { 0.62, 0.32 }, { 0.62, 0.68 }, { 0.52, 0.9 }, { 0.31, 1 } } },
	P = { { { 0, 0 }, { 0, 1 }, { 0.34, 1 }, { 0.53, 0.91 }, { 0.6, 0.74 }, { 0.53, 0.56 }, { 0.34, 0.47 }, { 0, 0.47 } } },
	R = { { { 0, 0 }, { 0, 1 }, { 0.34, 1 }, { 0.53, 0.91 }, { 0.6, 0.74 }, { 0.53, 0.56 }, { 0.34, 0.47 }, { 0, 0.47 } }, { { 0.3, 0.47 }, { 0.6, 0 } } },
	T = { { { 0, 1 }, { 0.62, 1 } }, { { 0.31, 1 }, { 0.31, 0 } } },
	U = { { { 0, 1 }, { 0, 0.3 }, { 0.09, 0.08 }, { 0.31, 0 }, { 0.53, 0.08 }, { 0.62, 0.3 }, { 0.62, 1 } } },
}
local SPACE = 0.36

local function widthOf(letter: { { { number } } }?): number
	local w = 0
	for _, stroke in letter or {} do
		for _, p in stroke do
			w = math.max(w, p[1])
		end
	end
	return if letter then w else SPACE
end

-- um traço vira um cano por pedaço e uma bola em cada ponta
local function tubes(out: { Piece }, stroke: { { number } }, tall: number, fat: number, x0: number, color: { number })
	for n, p in stroke do
		local x, y = x0 + p[1] * tall, p[2] * tall
		table.insert(out, { Shape = "Ball", Size = { fat, fat, fat }, At = { x, y, 0, 0, 0, 0 }, Color = color })
		local q = stroke[n + 1]
		if q then
			local dx, dy = (q[1] - p[1]) * tall, (q[2] - p[2]) * tall
			table.insert(out, { Shape = "Cylinder", Size = { math.sqrt(dx * dx + dy * dy), fat, fat }, At = { x + dx / 2, y + dy / 2, 0, 0, 0, math.deg(math.atan2(dy, dx)) }, Color = color })
		end
	end
end

function Toys.Has(text: string): boolean
	for letter in string.gmatch(text, ".") do
		if letter ~= " " and not LETTERS[letter] then
			return false
		end
	end
	return #text > 0
end

function Toys.Text(text: string, look: any): { Width: number, Glyphs: { Glyph } }
	local tall, fat = look.Tall, look.Fat
	local gap = look.Gap or fat
	local width = -gap
	for letter in string.gmatch(text, ".") do
		width += widthOf(LETTERS[letter]) * tall + fat + gap
	end
	local x = -width / 2 + fat / 2
	local glyphs = {}
	for letter in string.gmatch(text, ".") do
		local shape = LETTERS[letter]
		local w = widthOf(shape) * tall
		local glyph: Glyph = { Rows = {}, X = x + w / 2 }
		for _, stroke in shape or {} do
			tubes(glyph.Rows, stroke, tall, fat, -w / 2, look.Color or { 255, 255, 255 })
		end
		table.insert(glyphs, glyph)
		x += w + fat + gap
	end
	return { Width = width, Glyphs = glyphs }
end

function Toys.Beside(word: number, digit: number, space: number): (number, number)
	return -(space + digit) / 2, (word + space) / 2
end

function Toys.Board(look: any): ({ Piece }, { Piece })
	local rim, w, h, z = look.Rim, look.W - look.Rim, look.H - look.Rim, -0.12
	local plate: { Piece } = { { Shape = "Block", Size = { w, h, look.Thick }, At = { 0, 0, z - look.Thick / 2, 0, 0, 0 }, Color = look.Color } }
	local bulbs: { Piece } = {}
	for _, k in { -1, 1 } do
		table.insert(plate, { Shape = "Cylinder", Size = { w, rim, rim }, At = { 0, k * h / 2, z, 0, 0, 0 }, Color = look.Frame })
		table.insert(plate, { Shape = "Cylinder", Size = { h, rim, rim }, At = { k * w / 2, 0, z, 0, 0, 90 }, Color = look.Frame })
		for _, j in { -1, 1 } do
			table.insert(plate, { Shape = "Ball", Size = { rim, rim, rim }, At = { k * w / 2, j * h / 2, z, 0, 0, 0 }, Color = look.Frame })
		end
	end
	for side = 1, 4 do -- em cima, à direita, embaixo, à esquerda
		local flat = side % 2 == 1
		local count, turn = look.Bulbs[if flat then 1 else 2], if side <= 2 then 1 else -1
		for i = 1, count do
			local along = ((i - 0.5) / count - 0.5) * turn
			local x, y = if flat then along * w else turn * w / 2, if flat then turn * h / 2 else -along * h
			table.insert(bulbs, { Shape = "Ball", Size = { look.Bulb, look.Bulb, look.Bulb }, At = { x, y, z + rim * 0.45, 0, 0, 0 }, Color = look.On, Neon = true })
		end
	end
	return plate, bulbs
end

local PAPER, INK, RED, BLUE, GREY = { 250, 250, 246 }, { 32, 30, 46 }, { 232, 50, 52 }, { 44, 110, 226 }, { 178, 184, 200 }
local BILL = 0.86
local BARS = { 0.1, 0.05, 0.16, 0.05, 0.1, 0.05, 0.05, 0.16, 0.1, 0.05, 0.13, 0.05 } -- a grossura de cada risco do código de barras

local function bill(): { Piece }
	local out: { Piece } = {}
	local function add(shape: string, x: number, y: number, z: number, sx: number, sy: number, sz: number, color: { number }, rz: number?)
		table.insert(out, { Shape = shape, Size = { sx, sy, sz }, At = { x, y, z, 0, 0, rz or 0 }, Color = color })
	end
	-- os pés, a folha com a faixa azul do banco e os cantos da folha de trás (é um carnê)
	for _, k in { -1, 1 } do
		add("Ball", k * 0.5, 0.2, 0.12, 0.62, 0.42, 0.8, INK)
	end
	add("Block", 0.1, 1.86, -0.12, 2.1, 3.1, 0.1, GREY, -3)
	add("Block", 0, 1.86, 0, 2.1, 3.1, 0.12, PAPER)
	add("Block", 0, 3.17, 0.02, 2.1, 0.48, 0.12, BLUE)
	add("Block", -0.62, 3.17, 0.05, 0.5, 0.2, 0.12, PAPER)
	-- a cara: olhos, sobrancelhas de bravo e a boca torta
	for _, k in { -1, 1 } do
		add("Ball", k * 0.42, 2.42, 0.08, 0.62, 0.68, 0.2, { 255, 255, 255 })
		add("Ball", k * 0.34, 2.36, 0.16, 0.28, 0.34, 0.14, INK)
		add("Block", k * 0.44, 2.82, 0.14, 0.78, 0.17, 0.12, INK, k * 24)
	end
	add("Block", 0, 1.86, 0.08, 0.86, 0.15, 0.1, INK)
	for _, k in { -1, 1 } do
		add("Block", k * 0.47, 1.79, 0.08, 0.28, 0.14, 0.1, INK, k * -38)
	end
	-- o carimbo de vencido e o código de barras
	add("Block", 0, 1.32, 0.07, 1.5, 0.36, 0.06, RED, 5)
	add("Block", 0, 1.32, 0.09, 1.34, 0.22, 0.06, PAPER, 5)
	add("Block", 0, 1.32, 0.11, 1.16, 0.1, 0.06, RED, 5)
	local x = -0.78
	for n, w in BARS do
		add("Block", x + w / 2, 0.76, 0.07, w, 0.56, 0.06, INK)
		x += w + (if n % 3 == 0 then 0.07 else 0.045)
	end
	for _, piece in out do -- desenhado em 2,1 x 3,4; do tamanho de uma faixa
		for i = 1, 3 do
			piece.Size[i] *= BILL
			piece.At[i] *= BILL
		end
	end
	return out
end

local function coin(): { Piece }
	local gold, light, dark = { 255, 190, 34 }, { 255, 224, 110 }, { 196, 122, 12 }
	return {
		{ Shape = "Cylinder", Size = { 0.24, 1.14, 1.14 }, At = { 0, 0, 0, 0, 90, 0 }, Color = gold },
		{ Shape = "Cylinder", Size = { 0.3, 0.84, 0.84 }, At = { 0, 0, 0, 0, 90, 0 }, Color = light },
		{ Shape = "Block", Size = { 0.15, 0.52, 0.36 }, At = { 0, 0, 0, 0, 0, 0 }, Color = dark },
		{ Shape = "Block", Size = { 0.34, 0.12, 0.345 }, At = { 0, 0.12, 0, 0, 0, 0 }, Color = dark },
		{ Shape = "Block", Size = { 0.34, 0.12, 0.345 }, At = { 0, -0.12, 0, 0, 0, 0 }, Color = dark },
	}
end

-- as outras, bem simples, para quando o modelo ainda não chegou
local function row(shape: string, size: { number }, at: { number }, color: { number }): Piece
	return { Shape = shape, Size = size, At = { at[1], at[2], at[3], 0, 0, at[4] or 0 }, Color = color }
end
local ORANGE, WHITE, FUR, GREEN = { 255, 122, 30 }, { 250, 250, 250 }, { 214, 140, 66 }, { 70, 200, 96 }
local PLAIN: { [string]: { Piece } } = {
	Cone = {
		row("Block", { 1.4, 0.16, 1.4 }, { 0, 0.08, 0 }, ORANGE), row("Cylinder", { 0.7, 1, 1 }, { 0, 0.5, 0, 90 }, ORANGE), row("Cylinder", { 0.4, 0.76, 0.76 }, { 0, 1.05, 0, 90 }, WHITE),
		row("Cylinder", { 0.7, 0.5, 0.5 }, { 0, 1.6, 0, 90 }, ORANGE),
	},
	Chinelo = { row("Block", { 1.7, 0.3, 3.5 }, { 0, 0.15, 0 }, { 60, 150, 255 }), row("Block", { 1.3, 0.5, 0.4 }, { 0, 0.5, -0.4 }, WHITE) },
	Banana = { row("Ball", { 1.9, 0.5, 0.7 }, { 0, 0.25, 0 }, { 255, 214, 52 }), row("Ball", { 0.7, 0.5, 1.9 }, { 0, 0.25, 0 }, { 255, 224, 92 }), row("Cylinder", { 1, 0.34, 0.34 }, { 0, 0.8, 0, 90 }, { 255, 214, 52 }) },
	Caramelo = { row("Ball", { 1.1, 1, 2 }, { 0, 0.95, 0 }, FUR), row("Ball", { 0.9, 0.85, 0.95 }, { 0, 1.35, -1 }, FUR), row("Ball", { 0.3, 0.26, 0.3 }, { 0, 1.3, -1.48 }, INK) },
	Nota = { row("Block", { 2, 1.1, 0.5 }, { 0, 0, 0 }, GREEN), row("Block", { 0.4, 1.16, 0.56 }, { 0, 0, 0 }, WHITE) },
	Coxinha = { row("Ball", { 1.2, 1.15, 1.2 }, { 0, 0.58, 0 }, { 226, 148, 60 }), row("Ball", { 0.55, 0.9, 0.55 }, { 0, 1.2, 0 }, { 226, 148, 60 }) },
}

function Toys.Rows(thing: string): { Piece }
	return if thing == "Boleto" then bill() elseif thing == "Moeda" then coin() else PLAIN[thing] or PLAIN.Cone
end

local V = Config.FX.TreadmillPlay
local LANE = Config.TreadmillPlay.Catch.Lane

local SOLE = 1.8 -- do meio do chinelo até a ponta

-- a parte da quicada de agora (0 a 1): o giro acaba junto com ela
local function airOf(way: any): number
	local from = if way.Landed > 0 then V.Bounce[way.Landed][1] else 0
	local to = V.Bounce[way.Landed + 1]
	return if to then math.clamp((way.S - from) / (to[1] - from), 0, 1) else 0
end

function Toys.Place(item: any, way: any, n: number, t: number, look: number): { number }
	local thing, x, y = item.Thing, way.X, way.Y
	local wave = math.sin(way.S * math.pi * 6)
	if thing == "Caramelo" then -- dorme na lona: não quica, só respira
		return { x, math.max(0, (0.24 - way.S) / 0.24) ^ 2 * 1.1 + 0.05 * math.sin(t * 5), 0, 0, if look > 0 then 180 + 38 else -38, 2.5 * math.sin(t * 5) }
	elseif thing == "Chinelo" then -- uma cambalhota inteira nas duas quicadas altas, e cai de sola; na baixinha, só empina. A ponta não entra na lona
		local tilt = if way.Landed < #V.Bounce - 1 then -360 * airOf(way) elseif way.Landed < #V.Bounce then 22 * math.sin(airOf(way) * 2 * math.pi) else 0
		return { x, math.max(y * 1.15, SOLE * math.abs(math.sin(math.rad(tilt)))), 0, tilt, 90, 0 }
	elseif thing == "Banana" then
		return { x, y, 0, 14 * wave * (1 - math.min(1, way.S)), t * 420, 0 }
	elseif thing == "Cone" then
		return { x, y, 0, 0, 0, 16 * wave * math.max(0, 1 - way.S) }
	elseif thing == "Boleto" then -- vem marchando, um pé de cada vez
		return { x, math.abs(math.sin(t * 9 + n)) * 0.32 + math.max(0, 0.3 - way.S) * 3, item.Lane * LANE, 0, 90, 9 * math.sin(t * 9 + n) }
	end
	local up = V.Hover + V.Bob * math.sin(t * 6 + n * 0.9) + math.max(0, 0.32 - way.S) * 2.2
	-- de cara para quem olha do alto (deitada Lean graus), balançando em onda: de lado ela viraria um risco
	return { x, up, item.Lane * LANE, -V.Lean, 90 + V.Sway * math.sin(t * V.Spin - n * 0.8), 0 }
end

return Toys
