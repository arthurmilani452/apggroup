--[[
	TreadmillToys (ModuleScript em ReplicatedStorage > Shared)
	O que os mini-jogos da esteira desenham com peças: as letras e os números de balão, o boleto bravo, a moeda e a faixa de pedestre. Puro, só
	listas de peças: a tela (TreadmillGames) e a prévia fora do Roblox (tools/preview/esteira) montam as mesmas.
	Uma peça = { Shape = "Ball" | "Block" | "Cylinder" (o cilindro corre no X), Size = { x, y, z }, At = { x, y, z, rx, ry, rz } (graus),
	Color = { r, g, b }, Neon = true? }. Tudo olha para o +Z, com o pé (ou o meio) na origem.
	  Toys.Text(text, look): Glyphs     as letras, uma tabela por letra: { Rows = peças, X = o meio dela }; look = { Tall, Fat, Gap, Color }. Letra que não
	                                    existe vira espaço. Glyphs.Width = a largura inteira
	  Toys.Beside(word, digit, space): (number, number)   o meio de cada um, no placar, com a palavra e o número lado a lado (as larguras deles)
	  Toys.Medal(n): peças              a medalha com a fita: 1 = bronze, 2 = prata, 3 = ouro (1,3 stud de disco, com o meio na origem)
	  Toys.WithMedal(shape, n, tall): Glyphs   um texto (Toys.Text) com a medalha n do lado direito, os dois centrados juntos; tall = a altura das letras
	  Toys.Board(look): (peças, peças)  o placar (Config.FX.TreadmillPlay.Board): a placa com a moldura de cano, e as lâmpadas, em volta e na ordem
	  Toys.Has(text): boolean           dá para escrever isso em balão?
	  Toys.Rows(thing): peças           a coisa em peças: o boleto (1,8 x 2,9 studs, com código de barras, cara feia e pés), a moeda de pé (1,1 stud) e,
	                                    enquanto o modelo do Blender não chega na tela, uma versão simples das outras
	  Toys.Known(thing): boolean        existe um desenho com esse nome (as que não existem viram um cone)?
	  Toys.Bones(limb, size): peças     os ossos de um membro do R15 (o raio-x do LASER!), do tamanho dele, com a frente no -Z como o corpo
	  Toys.Models                       os modelos do Blender que cada coisa usa: { Model, Scale, Lift (sobe ou afunda), Only? (só as peças de quem) }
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
	Pneu = { Model = "ItemPneu", Scale = 0.62, Lift = -1.04 }, -- o pivô vai para o meio dele: ele rola
	Siri = { Model = "Caranguejo", Scale = 1.15, Lift = 0 },
	Pastel = { Model = "ItemPastelQueijo", Scale = 0.62, Lift = -0.64 },
	-- os quatro jogos novos (Shared/TreadmillSets). Os Jogo* são do art/blender/Minijogos.py; o resto o jogo já tinha
	JogoPilar = { Model = "JogoPilar", Scale = 1, Lift = 0 }, JogoLente = { Model = "JogoLente", Scale = 1, Lift = 0 },
	JogoCofre = { Model = "JogoCofre", Scale = 1, Lift = 0 }, JogoPorta = { Model = "JogoPorta", Scale = 1, Lift = 0 }, JogoFocinho = { Model = "JogoFocinho", Scale = 1, Lift = 0 },
	JogoTrava = { Model = "JogoTrava", Scale = 1, Lift = 0 }, JogoPonteiro = { Model = "JogoPonteiro", Scale = 1, Lift = 0 },
	JogoBueiro = { Model = "JogoBueiro", Scale = 1, Lift = 0 }, JogoTampa = { Model = "JogoTampa", Scale = 1, Lift = 0 },
	JogoCaminhao = { Model = "JogoCaminhao", Scale = 1, Lift = 0 }, JogoGuindaste = { Model = "JogoGuindaste", Scale = 1, Lift = 0 },
	-- a sacola verde e a clara, uma em cima da outra na pilha, vêm num modelo só: Only = o começo do rótulo das peças de cada uma
	JogoSacola = { Model = "JogoSacola", Scale = 1, Lift = 0, Only = "Verde" }, JogoSacolaB = { Model = "JogoSacola", Scale = 1, Lift = 0, Only = "Clara" },
	Estrela = { Model = "EstrelaPancada", Scale = 1, Lift = 0 },
	MonteMoeda = { Model = "CofraoPilhaMoeda", Scale = 0.8, Lift = 0 }, MonteNota = { Model = "CofraoPilhaNota", Scale = 0.8, Lift = 0 }, MonteOuro = { Model = "CofraoPilhaOuro", Scale = 0.8, Lift = 0 },
	-- os bustos da CHINELADA! também
	PolBigode = { Model = "JogoCabecas", Scale = 1, Lift = 0, Only = "Bigode" }, PolCoxinha = { Model = "JogoCabecas", Scale = 1, Lift = 0, Only = "Coxinha" },
	PolLurdinha = { Model = "JogoCabecas", Scale = 1, Lift = 0, Only = "Lurdinha" }, PolNovato = { Model = "JogoCabecas", Scale = 1, Lift = 0, Only = "Novato" },
	PolMagrela = { Model = "JogoCabecas", Scale = 1, Lift = 0, Only = "Magrela" }, CaraCaramelo = { Model = "JogoCabecas", Scale = 1, Lift = 0, Only = "Caramelo" },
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
	D = { { { 0, 0 }, { 0, 1 }, { 0.3, 1 }, { 0.51, 0.87 }, { 0.6, 0.64 }, { 0.6, 0.36 }, { 0.51, 0.13 }, { 0.3, 0 }, { 0, 0 } } },
	H = { { { 0, 0 }, { 0, 1 } }, { { 0.6, 0 }, { 0.6, 1 } }, { { 0, 0.5 }, { 0.6, 0.5 } } },
	K = { { { 0, 0 }, { 0, 1 } }, { { 0.56, 1 }, { 0, 0.44 } }, { { 0.21, 0.65 }, { 0.6, 0 } } },
	N = { { { 0, 0 }, { 0, 1 }, { 0.6, 0 }, { 0.6, 1 } } },
	S = { { { 0.57, 0.85 }, { 0.45, 0.96 }, { 0.28, 1 }, { 0.1, 0.93 }, { 0.03, 0.76 }, { 0.12, 0.61 }, { 0.31, 0.53 }, { 0.5, 0.43 }, { 0.6, 0.26 }, { 0.52, 0.08 }, { 0.3, 0 }, { 0.12, 0.04 }, { 0, 0.17 } } },
	V = { { { 0, 1 }, { 0.32, 0 }, { 0.64, 1 } } },
	W = { { { 0, 1 }, { 0.2, 0 }, { 0.42, 0.68 }, { 0.64, 0 }, { 0.84, 1 } } },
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
	Pastel = { row("Block", { 1.8, 1, 0.5 }, { 0, 0, 0 }, { 246, 196, 92 }), row("Block", { 1.4, 0.7, 0.62 }, { 0, 0, 0 }, { 255, 222, 140 }) },
}

---------------------------------------------------------------------
-- As peças dos quatro jogos novos (as de verdade são do art/blender/Minijogos.py): estas aparecem enquanto o modelo não chega. A frente é o -Z, como
-- a dos modelos
---------------------------------------------------------------------
local STEEL, DARK, NIGHT, GOLD, PINK, BRASS, BRICK = { 148, 162, 190 }, { 74, 84, 110 }, { 24, 30, 62 }, { 255, 200, 61 }, { 246, 146, 176 }, { 236, 176, 58 }, { 232, 58, 60 }

local function spun(shape: string, size: { number }, at: { number }, color: { number }): Piece
	return { Shape = shape, Size = size, At = { at[1], at[2], at[3], at[4] or 0, at[5] or 0, at[6] or 0 }, Color = color }
end

-- count peças em volta do Z, a radius do meio: make(ângulo, x, y) devolve cada uma
local function around(out: { Piece }, count: number, radius: number, make: (number, number, number) -> Piece)
	for i = 1, count do
		local a = (i - 1) / count * 2 * math.pi
		table.insert(out, make(math.deg(a), -radius * math.sin(a), radius * math.cos(a)))
	end
end

local function vault(): { Piece }
	local out = { spun("Cylinder", { 0.5, 6.4, 6.4 }, { 0, 0, 2.4, 0, 90, 0 }, NIGHT), spun("Block", { 5.4, 2.2, 2.2 }, { 0, -4.4, 1.2 }, NIGHT), spun("Block", { 6.2, 0.6, 2.8 }, { 0, -5.4, 1.2 }, GOLD) }
	around(out, 14, 3.45, function(a, x, y)
		return spun("Cylinder", { 1.75, 1, 1 }, { x, y, 0.7, 0, 0, a }, DARK)
	end)
	around(out, 14, 3.3, function(a, x, y)
		return spun("Block", { 1.6, 0.4, 2.4 }, { x, y, 1.4, 0, 0, a }, STEEL)
	end)
	return out
end

local function door(): { Piece }
	local out = {
		spun("Cylinder", { 0.5, 6.2, 6.2 }, { 0, 0, 0.1, 0, 90, 0 }, STEEL), spun("Cylinder", { 0.5, 5.4, 5.4 }, { 0, 0, 0, 0, 90, 0 }, NIGHT), spun("Cylinder", { 0.6, 2.9, 2.9 }, { 0, 0, -0.06, 0, 90, 0 }, PINK),
	}
	for _, k in { -1, 1 } do
		table.insert(out, spun("Ball", { 1.5, 1.9, 0.6 }, { k * 1.7, 3.3, 0.2, 0, 0, k * -28 }, PINK))
	end
	around(out, 10, 2.9, function(_, x, y)
		return spun("Ball", { 0.3, 0.3, 0.3 }, { x, y, -0.18 }, GOLD)
	end)
	return out
end

local function snout(): { Piece }
	local out = { spun("Cylinder", { 0.56, 1.2, 1.2 }, { 0, 0, 0, 0, 90, 0 }, PINK) }
	for _, k in { -1, 1 } do
		table.insert(out, spun("Ball", { 0.24, 0.42, 0.2 }, { k * 0.24, 0, -0.24 }, { 150, 52, 84 }))
	end
	around(out, 3, 0.8, function(a, x, y)
		return spun("Cylinder", { 0.5, 0.2, 0.2 }, { x, y, 0, 0, 0, a + 90 }, GOLD)
	end)
	return out
end

local function truck(): { Piece }
	local out = {
		spun("Block", { 6.2, 0.4, 1.7 }, { -1.1, 0.95, 0 }, NIGHT), spun("Block", { 3.9, 0.3, 1.9 }, { 0, 1.38, 0 }, { 255, 150, 40 }), -- o chassi e a carroceria
		spun("Block", { 1.9, 1.5, 1.9 }, { -3.1, 1.75, 0 }, BRICK), spun("Block", { 1.3, 0.8, 1.7 }, { -3, 2.6, 0 }, BRICK), spun("Block", { 0.1, 0.6, 1.4 }, { -3.68, 2.55, 0 }, { 150, 220, 255 }),
		spun("Block", { 0.3, 0.5, 2 }, { -4.1, 1, 0 }, STEEL),
	}
	for _, x in { -3, 0, 1.3 } do
		for _, k in { -1, 1 } do
			table.insert(out, spun("Cylinder", { 0.4, 1.1, 1.1 }, { x, 0.55, k * 0.8, 0, 90, 0 }, { 34, 34, 42 }))
			table.insert(out, spun("Cylinder", { 0.46, 0.5, 0.5 }, { x, 0.55, k * 0.8, 0, 90, 0 }, GOLD))
		end
	end
	return out
end

local function crane(): { Piece } -- a origem é a ponta, de onde sai a corda; o mastro desce até o palco (o resto dele fica embaixo do chão)
	local out = {
		spun("Block", { 10.4, 0.5, 0.6 }, { 3.8, 0.45, 0 }, GOLD), spun("Cylinder", { 0.5, 0.8, 0.8 }, { 0, 0.1, 0, 0, 90, 0 }, DARK), spun("Block", { 1.3, 1.4, 1.3 }, { 8.25, -0.5, 0 }, DARK),
		spun("Ball", { 0.5, 0.5, 0.5 }, { -1.4, 0.45, 0 }, BRICK), spun("Block", { 1.4, 1.5, 1.3 }, { 4.5, -0.9, 0 }, BRICK),
	}
	for _, x in { 5.3, 6.1 } do
		table.insert(out, spun("Cylinder", { 24, 0.3, 0.3 }, { x, -11.6, 0, 0, 0, 90 }, GOLD))
	end
	for i = 0, 11 do
		table.insert(out, spun("Cylinder", { 1.5, 0.2, 0.2 }, { 5.7, -0.8 - i * 1.2, 0, 0, 0, if i % 2 == 0 then 55 else -55 }, GOLD))
	end
	return out
end

-- a cabeça do busto olha para cima (Slap.Chin): roda no pescoço, a pivot de altura; as peças dela são as first primeiras
local function nod(rows: { Piece }, first: number, pivot: number): { Piece }
	local deg = Config.FX.TreadmillSets.Slap.Chin
	local c, s = math.cos(math.rad(deg)), math.sin(math.rad(deg))
	for i = 1, first do
		local at = rows[i].At
		local y, z = at[2] - pivot, at[3]
		rows[i].At = { at[1], pivot + y * c - z * s, y * s + z * c, at[4] + deg, at[5], at[6] }
	end
	return rows
end

local BLUE_CAP = { 36, 122, 246 }
local function guard(skin: { number }, hair: { number }): { Piece } -- o busto: o pé dele é a beirada do bueiro
	return nod({
		row("Ball", { 1.9, 1.8, 1.8 }, { 0, 1.5, 0 }, skin), row("Cylinder", { 0.6, 2, 2 }, { 0, 2.4, 0, 90 }, BLUE_CAP), row("Ball", { 2.3, 0.7, 2.2 }, { 0, 2.7, 0 }, BLUE_CAP), row("Block", { 1.6, 0.14, 0.9 }, { 0, 2.12, -1 }, INK),
		row("Ball", { 0.44, 0.44, 0.2 }, { 0, 2.55, -1 }, GOLD), row("Ball", { 1.3, 0.4, 0.4 }, { 0, 1.1, -0.84 }, hair),
		row("Ball", { 0.44, 0.54, 0.2 }, { -0.4, 1.7, -0.8 }, WHITE), row("Ball", { 0.44, 0.54, 0.2 }, { 0.4, 1.7, -0.8 }, WHITE), row("Ball", { 0.2, 0.26, 0.12 }, { -0.4, 1.68, -0.92 }, INK), row("Ball", { 0.2, 0.26, 0.12 }, { 0.4, 1.68, -0.92 }, INK),
		row("Ball", { 2.3, 1.2, 1.3 }, { 0, 0.3, 0 }, BLUE_CAP), row("Ball", { 0.7, 0.4, 0.6 }, { -0.95, 0.24, -0.75 }, WHITE), row("Ball", { 0.7, 0.4, 0.6 }, { 0.95, 0.24, -0.75 }, WHITE),
	}, 10, 0.95)
end

local function sack(cloth: { number }): { Piece } -- a sacola de dinheiro deitada: as duas tiras e a moeda dos dois lados
	local dark = { 38, 116, 62 }
	return {
		row("Block", { 3, 0.7, 1.4 }, { 0, 0.44, 0 }, cloth), row("Block", { 2.8, 0.88, 1.2 }, { 0, 0.46, 0 }, cloth), row("Block", { 0.3, 0.92, 1.5 }, { -0.8, 0.46, 0 }, dark), row("Block", { 0.3, 0.92, 1.5 }, { 0.8, 0.46, 0 }, dark),
		row("Ball", { 0.66, 0.66, 0.2 }, { 0, 0.46, -0.72 }, GOLD), row("Ball", { 0.66, 0.66, 0.2 }, { 0, 0.46, 0.72 }, GOLD),
	}
end

local MADE: { [string]: () -> { Piece } } = {
	JogoPilar = function()
		return { row("Cylinder", { 0.16, 0.95, 0.95 }, { 0, 0.08, 0, 90 }, BRASS), row("Ball", { 0.6, 0.5, 0.6 }, { 0, 0.2, 0 }, BRASS) }
	end,
	JogoLente = function()
		return { row("Ball", { 0.62, 0.62, 0.62 }, { 0, 0, 0 }, BRASS), { Shape = "Ball", Size = { 0.4, 0.4, 0.3 }, At = { 0, 0, -0.24, 0, 0, 0 }, Color = { 255, 44, 60 }, Neon = true }, row("Ball", { 0.26, 0.26, 0.26 }, { 0, 0.38, 0 }, BRASS) }
	end,
	JogoCofre = vault,
	JogoPorta = door,
	-- o raio do botão do LASER! no quadro dos jogos: dois braços e a dobra
	JogoRaio = function()
		local yellow = Config.FX.TreadmillMenu.Colors.Laser
		return {
			spun("Block", { 0.34, 0.86, 0.26 }, { -0.12, 0.3, 0, 0, 0, -28 }, yellow), spun("Block", { 0.74, 0.24, 0.26 }, { 0, 0, 0, 0, 0, -12 }, yellow),
			spun("Block", { 0.34, 0.86, 0.26 }, { 0.12, -0.3, 0, 0, 0, -28 }, yellow),
		}
	end,
	JogoFocinho = snout,
	JogoTrava = function()
		return { row("Cylinder", { 1.1, 0.62, 0.62 }, { 0, 0, 0.1, 90 }, STEEL), row("Ball", { 0.7, 0.5, 0.7 }, { 0, 0.5, 0.1 }, GOLD) }
	end,
	JogoPonteiro = function()
		return {
			spun("Cylinder", { 0.3, 0.7, 0.7 }, { 0, 1.62, 0, 0, 90, 0 }, WHITE), row("Block", { 0.34, 1, 0.22 }, { 0, 2.1, 0 }, BRICK), spun("Block", { 0.62, 0.62, 0.22 }, { 0, 2.6, 0, 0, 0, 45 }, BRICK),
		}
	end,
	JogoBueiro = function()
		return { row("Cylinder", { 0.14, 2.9, 2.9 }, { 0, 0.07, 0, 90 }, DARK), row("Cylinder", { 0.04, 2.4, 2.4 }, { 0, 0.14, 0, 90 }, { 14, 14, 22 }) }
	end,
	JogoTampa = function() -- a máscara de ouro atravessa a tampa no Z: de um lado ao outro de quem corre
		return {
			row("Cylinder", { 0.16, 2.36, 2.36 }, { 0, 0.08, 0, 90 }, STEEL), row("Cylinder", { 0.1, 1.9, 1.9 }, { 0, 0.14, 0, 90 }, DARK), row("Ball", { 0.62, 0.16, 0.9 }, { 0, 0.2, -0.36 }, GOLD), row("Ball", { 0.62, 0.16, 0.9 }, { 0, 0.2, 0.36 }, GOLD),
			row("Ball", { 0.26, 0.1, 0.32 }, { 0, 0.26, -0.4 }, INK), row("Ball", { 0.26, 0.1, 0.32 }, { 0, 0.26, 0.4 }, INK),
		}
	end,
	JogoCaminhao = truck,
	JogoGuindaste = crane,
	JogoSacola = function()
		return sack({ 72, 178, 92 })
	end,
	JogoSacolaB = function()
		return sack({ 255, 233, 180 })
	end,
	Estrela = function()
		return { row("Ball", { 1.4, 1.4, 0.24 }, { 0, 0, 0 }, GOLD), row("Ball", { 0.8, 0.8, 0.34 }, { 0, 0, 0 }, WHITE) }
	end,
	MonteMoeda = function()
		return { row("Cylinder", { 1.2, 1.5, 1.5 }, { 0, 0.6, 0, 90 }, GOLD), row("Cylinder", { 1.9, 1, 1 }, { 0.8, 0.95, 0.2, 90 }, { 255, 224, 110 }) }
	end,
	MonteNota = function()
		return { row("Block", { 1.9, 1.2, 1.2 }, { 0, 0.6, 0 }, GREEN), row("Block", { 1.4, 0.7, 1 }, { 0.1, 1.5, 0 }, { 128, 206, 136 }) }
	end,
	MonteOuro = function()
		return { row("Block", { 1.6, 0.6, 1.8 }, { 0, 0.3, 0 }, GOLD), row("Block", { 1.1, 0.6, 1.4 }, { 0, 0.9, 0 }, { 255, 224, 120 }), row("Block", { 0.6, 0.5, 1 }, { 0, 1.45, 0 }, GOLD) }
	end,
	Pneu = function()
		return { spun("Cylinder", { 0.9, 2, 2 }, { 0, 0, 0, 0, 90, 0 }, { 44, 44, 52 }), spun("Cylinder", { 0.96, 1.1, 1.1 }, { 0, 0, 0, 0, 90, 0 }, { 222, 226, 234 }) }
	end,
	Siri = function()
		local out = { row("Ball", { 1.8, 0.8, 1.3 }, { 0, 0.6, 0 }, { 240, 84, 54 }) }
		for _, k in { -1, 1 } do
			table.insert(out, row("Ball", { 0.8, 0.7, 0.6 }, { k * 1.15, 0.85, -0.6 }, { 255, 112, 72 }))
			table.insert(out, row("Ball", { 0.34, 0.4, 0.34 }, { k * 0.34, 1.15, -0.4 }, WHITE))
			table.insert(out, row("Ball", { 0.18, 0.22, 0.18 }, { k * 0.34, 1.17, -0.54 }, INK))
		end
		return out
	end,
	PolBigode = function()
		return guard({ 124, 78, 54 }, { 255, 142, 52 })
	end,
	PolCoxinha = function()
		return guard({ 248, 196, 156 }, { 92, 54, 40 })
	end,
	PolLurdinha = function()
		return guard({ 240, 188, 152 }, { 208, 200, 228 })
	end,
	PolNovato = function()
		return guard({ 252, 204, 168 }, { 170, 92, 44 })
	end,
	PolMagrela = function()
		return guard({ 190, 126, 84 }, { 108, 50, 122 })
	end,
	CaraCaramelo = function()
		local coat, cream, ear = { 226, 148, 60 }, { 255, 240, 214 }, { 150, 84, 40 }
		local out = {
			row("Ball", { 1.9, 1.8, 1.7 }, { 0, 1.6, 0 }, coat), row("Ball", { 1, 0.8, 1 }, { 0, 1.25, -0.8 }, cream), row("Ball", { 0.44, 0.34, 0.3 }, { 0, 1.52, -1.26 }, INK), row("Ball", { 0.44, 0.7, 0.2 }, { 0, 0.82, -1 }, { 255, 116, 144 }),
		}
		for _, k in { -1, 1 } do
			table.insert(out, spun("Ball", { 0.6, 1.2, 0.3 }, { k * 0.95, 1.9, 0, 0, 0, k * 24 }, ear))
			table.insert(out, row("Ball", { 0.36, 0.44, 0.2 }, { k * 0.42, 1.95, -0.74 }, INK))
		end
		nod(out, #out, 0.8)
		table.insert(out, row("Ball", { 1.8, 1.4, 1.3 }, { 0, 0.3, 0.1 }, coat))
		for _, k in { -1, 1 } do
			table.insert(out, row("Ball", { 0.6, 0.4, 0.8 }, { k * 0.8, 0.2, -0.85 }, cream))
		end
		return out
	end,
}

-- os ossos do raio-x: cada membro do R15 com o seu, do tamanho dele
local BONE, HOLLOW = { 255, 255, 250 }, { 22, 26, 48 }
function Toys.Bones(limb: string, size: { number }): { Piece }
	local w, h, d = size[1], size[2], size[3]
	if limb == "Head" then
		local out = { row("Ball", { w * 0.95, h * 0.92, d * 1.02 }, { 0, h * 0.1, 0 }, BONE), row("Block", { w * 0.55, h * 0.3, d * 0.62 }, { 0, -h * 0.36, -d * 0.14 }, BONE), row("Ball", { w * 0.14, h * 0.16, 0.12 }, { 0, -h * 0.1, -d * 0.5 }, HOLLOW) }
		for _, k in { -1, 1 } do
			table.insert(out, row("Ball", { w * 0.3, h * 0.32, d * 0.24 }, { k * w * 0.22, h * 0.08, -d * 0.42 }, HOLLOW))
		end
		return out
	elseif limb == "UpperTorso" then
		local out = { row("Cylinder", { h * 1.1, w * 0.13, w * 0.13 }, { 0, 0, 0, 90 }, BONE) }
		for i = 1, 3 do
			table.insert(out, row("Ball", { w * (0.98 - 0.12 * i), h * 0.15, d * 0.95 }, { 0, h * (0.52 - 0.26 * i), 0 }, BONE))
		end
		return out
	elseif limb == "LowerTorso" then
		return { row("Ball", { w * 0.72, h * 1.1, d * 0.6 }, { 0, 0, 0 }, BONE) }
	elseif string.find(limb, "Hand") or string.find(limb, "Foot") then
		return { row("Ball", { w * 0.55, math.max(h, 0.3) * 0.9, d * (if string.find(limb, "Foot") then 0.95 else 0.6) }, { 0, 0, if string.find(limb, "Foot") then -d * 0.12 else 0 }, BONE) }
	end
	local out = { row("Cylinder", { h * 0.8, w * 0.24, w * 0.24 }, { 0, 0, 0, 90 }, BONE) }
	for _, k in { -1, 1 } do
		table.insert(out, row("Ball", { w * 0.42, w * 0.34, w * 0.34 }, { 0, k * h * 0.4, 0 }, BONE))
	end
	return out
end

-- o disco, a borda e o brilho de cada medalha
Toys.Tones = { { { 214, 128, 62 }, { 160, 86, 38 }, { 246, 178, 116 } }, { { 206, 214, 230 }, { 138, 148, 172 }, { 250, 252, 255 } }, { { 255, 200, 48 }, { 214, 140, 24 }, { 255, 238, 150 } } }

function Toys.Medal(n: number): { Piece }
	local tone = Toys.Tones[math.clamp(n, 1, 3)]
	local out = {
		spun("Block", { 0.34, 0.8, 0.1 }, { -0.24, 0.62, -0.08, 0, 0, 22 }, { 226, 58, 70 }), spun("Block", { 0.34, 0.8, 0.1 }, { 0.24, 0.62, -0.08, 0, 0, -22 }, { 60, 130, 246 }),
		spun("Cylinder", { 0.2, 1.3, 1.3 }, { 0, -0.1, 0, 0, 90, 0 }, tone[2]), spun("Cylinder", { 0.28, 1.06, 1.06 }, { 0, -0.1, 0, 0, 90, 0 }, tone[1]),
	}
	for k = 1, n do -- um ponto para o bronze, dois para a prata, três para o ouro
		local a = if n == 3 then (k - 1) / 3 * 2 * math.pi else 0
		local x, y = if n == 2 then (k - 1.5) * 0.44 elseif n == 3 then -0.24 * math.sin(a) else 0, if n == 3 then 0.24 * math.cos(a) else 0
		table.insert(out, row("Ball", { 0.3, 0.3, 0.14 }, { x, y - 0.1, 0.16 }, tone[3]))
	end
	return out
end

function Toys.WithMedal(shape: any, n: number, tall: number): any
	local wide, space = 1.3, 0.3
	local glyphs = {}
	for i, glyph in shape.Glyphs do
		glyphs[i] = { Rows = glyph.Rows, X = glyph.X - (wide + space) / 2 }
	end
	local rows = {}
	for i, piece in Toys.Medal(n) do -- as letras têm o pé na origem: a medalha também
		local at = table.clone(piece.At)
		at[2] += tall / 2
		rows[i] = { Shape = piece.Shape, Size = piece.Size, At = at, Color = piece.Color, Neon = piece.Neon }
	end
	table.insert(glyphs, { Rows = rows, X = (shape.Width + space) / 2 })
	return { Glyphs = glyphs, Width = shape.Width + space + wide }
end

function Toys.Rows(thing: string): { Piece }
	return if thing == "Boleto" then bill() elseif thing == "Moeda" then coin() elseif MADE[thing] then MADE[thing]() else PLAIN[thing] or PLAIN.Cone
end

function Toys.Known(thing: string): boolean
	return thing == "Boleto" or thing == "Moeda" or MADE[thing] ~= nil or PLAIN[thing] ~= nil
end

local V = Config.FX.TreadmillPlay
local LANE = Config.TreadmillPlay.Catch.Lane

local SOLE = 1.8 -- do meio do chinelo até a ponta
local TIRE = 1.04 -- o raio do pneu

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
	elseif thing == "Pneu" then -- rola pela lona, quicando de borracha: o giro é o do caminho que ele andou
		return { x, y * 1.2 + TIRE + 0.12 * math.abs(math.sin(way.S * math.pi * 7)), 0, 0, 0, (V.From - x) / TIRE * 57.3 }
	elseif thing == "Siri" then -- de lado, de garra para cima, um pulinho a cada passo: é o jeito dele de atacar
		return { x, math.max(0, 0.3 - way.S) * 3 + 0.16 * math.abs(math.sin(t * 13 + n)), 0.16 * math.sin(t * 9 + n), 0, 0, 7 * math.sin(t * 13 + n) }
	elseif thing == "Boleto" then -- vem marchando, um pé de cada vez
		return { x, math.abs(math.sin(t * 9 + n)) * 0.32 + math.max(0, 0.3 - way.S) * 3, item.Lane * LANE, 0, 90, 9 * math.sin(t * 9 + n) }
	end
	local up = V.Hover + V.Bob * math.sin(t * 6 + n * 0.9) + math.max(0, 0.32 - way.S) * 2.2
	-- de cara para quem olha do alto (deitada Lean graus), balançando em onda: de lado ela viraria um risco
	return { x, up, item.Lane * LANE, -V.Lean, 90 + V.Sway * math.sin(t * V.Spin - n * 0.8), 0 }
end

return Toys
