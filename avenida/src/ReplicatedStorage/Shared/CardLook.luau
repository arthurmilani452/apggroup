--[[
	CardLook (ModuleScript, puro): os 12 cartões do ladrão desenhados com peças de tela (quadros e bolas), para quando a imagem Marca<Id> não
	existe ou não chegou. Quem monta é o CardArt (StarterPlayerScripts); aqui só tem número. O tamanho é o da imagem: W x H (512 x 352).
	  CardLook.Cards[Id] = { Back = { cor de cima, cor de baixo }, Shapes = { forma, ... }, Dot? = a cor da pessoa nas bolinhas do mapa e no risco de luz
	                         (sem Dot, é a cor de baixo) }. As cores são as da imagem de cada um
	  forma = { "O", x, y, d, cor }                       uma bola (o centro e o diâmetro)
	          { "B", x, y, w, h, cor, canto?, giro? }      um quadro de cantos redondos (o centro, os lados, o raio do canto e o giro em graus)
	  CardLook.Rim     a beirada branca da cartinha          CardLook.Corner   o canto redondo dela
	  CardLook.Name    o lugar liso do nome: { x, y, w, h }, a partir do canto de cima (a imagem deixa o mesmo lugar livre)
	  CardLook.Close   o pedaço da imagem que se vê de perto, na grade dos 12: o bicho, acima do lugar do nome (a mesma proporção do cartão)
	Os bichos são os da rua, todos de máscara: é a marca da avenida.
]]

local CardLook = { W = 512, H = 352, Rim = 16, Corner = 44, Name = { 56, 268, 400, 58 }, Close = { 71, 9, 368, 253 } }

local INK, WHITE = "#2B2236", "#FFFFFF"

type Shape = { any }

-- a máscara de ladrão: a faixa com as pontas do nó, e os olhos. `gap` = de um olho ao outro; `r` = o tamanho do olho; `iris` = a cor dele
local function mask(x: number, y: number, w: number, h: number, gap: number, d: number, iris: string?): { Shape }
	local list: { Shape } = {
		{ "B", x + w / 2 + 6, y - 8, 34, 14, INK, 7, -24 },
		{ "B", x + w / 2 + 6, y + 8, 34, 14, INK, 7, 24 },
		{ "B", x, y, w, h, INK, h / 2 },
	}
	for _, s in { -1, 1 } do
		local at = x + s * gap / 2
		table.insert(list, { "O", at, y, d, WHITE })
		if iris then
			table.insert(list, { "O", at, y, d * 0.68, iris })
		end
		table.insert(list, { "O", at + d * 0.06, y + d * 0.04, d * (if iris then 0.36 else 0.46), INK })
		table.insert(list, { "O", at + d * 0.16, y - d * 0.12, d * 0.17, WHITE })
	end
	return list
end

local function join(...: { Shape }): { Shape }
	local all = {}
	for _, list in { ... } do
		for _, shape in list do
			table.insert(all, shape)
		end
	end
	return all
end

-- os raios em volta (o sol)
local function rays(x: number, y: number, far: number, w: number, h: number, count: number, color: string): { Shape }
	local list = {}
	for i = 1, count do
		local a = i / count * math.pi * 2
		table.insert(list, { "B", x + math.sin(a) * far, y - math.cos(a) * far, w, h, color, w / 2, math.deg(a) })
	end
	return list
end

CardLook.Cards = {
	Pombo = { Back = { "#9BD3FF", "#3F86F0" }, Shapes = join({
		{ "O", 256, 226, 168, "#7F8CA8" }, { "B", 256, 196, 126, 34, "#52C2A6", 17 }, { "B", 256, 218, 134, 30, "#9A78D6", 15 },
		{ "O", 256, 128, 142, "#9FADC9" }, { "B", 256, 62, 16, 34, "#9FADC9", 8, 18 }, { "B", 270, 66, 14, 30, "#8593B2", 7, 34 },
	}, mask(256, 118, 152, 50, 62, 42, "#FF9A2E"), { { "B", 256, 164, 40, 40, "#FFB52E", 8, 45 }, { "O", 256, 148, 24, WHITE } }) },
	Coxinha = { Back = { "#FF9C8A", "#D92B3A" }, Shapes = join({
		{ "B", 256, 102, 104, 104, "#D98A34", 26, 45 }, { "O", 256, 172, 164, "#D98A34" }, { "B", 252, 106, 80, 80, "#F0AC50", 22, 45 }, { "O", 250, 168, 136, "#F0AC50" },
		{ "O", 214, 214, 12, "#FFD68A" }, { "O", 236, 88, 11, "#FFD68A" }, { "O", 296, 210, 13, "#D98A34" }, { "O", 262, 70, 9, "#D98A34" },
	}, mask(256, 150, 158, 48, 60, 40), { { "B", 256, 196, 44, 18, INK, 9 }, { "B", 256, 190, 44, 10, "#F0AC50", 4 }, { "B", 256, 240, 148, 30, WHITE, 8 }, { "B", 256, 240, 148, 8, "#FF4B4B", 0 } }) },
	Capivara = { Back = { "#86ECD2", "#17998F" }, Shapes = join({
		{ "O", 190, 90, 46, "#8A5A34" }, { "O", 322, 90, 46, "#8A5A34" }, { "O", 190, 92, 24, "#D9A070" }, { "O", 322, 92, 24, "#D9A070" },
		{ "B", 256, 154, 176, 160, "#B0744A", 58 }, { "B", 256, 196, 132, 86, "#C99365", 38 },
		{ "B", 230, 178, 15, 22, INK, 7 }, { "B", 282, 178, 15, 22, INK, 7 }, { "B", 256, 214, 46, 8, INK, 4 },
	}, mask(256, 126, 182, 48, 78, 40), { { "O", 256, 58, 48, "#FF9A2E" }, { "B", 268, 36, 28, 14, "#2FA84F", 7, -24 } }) },
	Raio = { Back = { "#A77BFF", "#4A22C4" }, Shapes = join({
		{ "B", 292, 82, 100, 112, "#FFA51F", 12, 26 }, { "B", 256, 146, 214, 90, "#FFA51F", 16, -9 }, { "B", 238, 196, 88, 60, "#FFA51F", 12, 26 }, { "B", 222, 222, 62, 60, "#FFA51F", 10, 26 }, { "B", 206, 246, 36, 52, "#FFA51F", 9, 26 },
		{ "B", 291, 85, 78, 98, "#FFE04A", 8, 26 }, { "B", 256, 146, 192, 68, "#FFE04A", 12, -9 }, { "B", 239, 192, 66, 54, "#FFE04A", 8, 26 }, { "B", 224, 218, 40, 54, "#FFE04A", 7, 26 }, { "B", 210, 240, 17, 44, "#FFE04A", 6, 26 },
	}, mask(256, 142, 164, 48, 62, 40)) },
	Coroa = { Back = { "#EE6A9B", "#A0175A" }, Shapes = join({
		{ "B", 178, 138, 70, 70, "#F2A81C", 8, 45 }, { "B", 256, 116, 92, 92, "#F2A81C", 10, 45 }, { "B", 334, 138, 70, 70, "#F2A81C", 8, 45 },
		{ "B", 256, 176, 206, 76, "#FFD23D", 12 }, { "B", 182, 146, 52, 52, "#FFD23D", 8, 45 }, { "B", 256, 126, 72, 72, "#FFD23D", 8, 45 }, { "B", 330, 146, 52, 52, "#FFD23D", 8, 45 },
		{ "B", 256, 226, 216, 40, "#F2A81C", 14 }, { "O", 256, 226, 24, "#FF4B6A" }, { "O", 206, 226, 18, "#4BC8FF" }, { "O", 306, 226, 18, "#4BC8FF" },
		{ "O", 178, 86, 26, "#4BC8FF" }, { "O", 256, 50, 32, "#FF4B6A" }, { "O", 334, 86, 26, "#4BC8FF" },
	}, mask(256, 172, 164, 48, 64, 40)) },
	Fantasma = { Back = { "#C9B8FF", "#7A5FD8" }, Shapes = join({
		{ "O", 256, 122, 164, "#D8DFF7" }, { "B", 256, 174, 164, 108, "#D8DFF7", 6 }, { "O", 201, 230, 54, "#D8DFF7" }, { "O", 256, 230, 54, "#D8DFF7" }, { "O", 311, 230, 54, "#D8DFF7" },
		{ "O", 250, 122, 146, WHITE }, { "B", 250, 172, 146, 100, WHITE, 6 }, { "O", 201, 224, 46, WHITE }, { "O", 252, 224, 48, WHITE }, { "O", 302, 224, 40, WHITE },
		{ "B", 168, 170, 30, 62, WHITE, 15, 40 }, { "B", 344, 170, 30, 62, "#D8DFF7", 15, -40 },
	}, mask(256, 122, 160, 48, 64, 40), { { "B", 256, 180, 30, 36, INK, 15 } }) },
	Porco = { Back = { "#9BE68A", "#1F9A4B" }, Shapes = join({
		{ "B", 188, 88, 62, 62, "#E85F93", 16, 24 }, { "B", 324, 88, 62, 62, "#E85F93", 16, 66 }, { "B", 256, 154, 188, 164, "#FFA9C8", 78 },
		{ "B", 256, 196, 96, 62, "#F27BA8", 30 }, { "B", 236, 196, 15, 28, INK, 7 }, { "B", 276, 196, 15, 28, INK, 7 },
	}, mask(256, 136, 188, 48, 80, 40), { { "B", 256, 90, 64, 11, INK, 5 }, { "O", 256, 62, 50, "#F2A81C" }, { "O", 256, 60, 38, "#FFD84A" }, { "B", 256, 88, 70, 10, "#FFA9C8", 0 }, { "B", 256, 92, 64, 10, INK, 5 } }) },
	Sol = { Back = { "#FF9A3D", "#D9481C" }, Dot = "#F0781E", Shapes = join(rays(256, 146, 102, 24, 44, 12, "#FFB51F"), {
		{ "O", 256, 146, 170, "#FFB51F" }, { "O", 256, 144, 154, "#FFDD45" }, { "O", 204, 176, 26, "#FF9A4A" }, { "O", 308, 176, 26, "#FF9A4A" },
		{ "B", 256, 188, 66, 28, INK, 14 }, { "B", 256, 181, 70, 18, "#FFDD45", 6 },
	}, mask(256, 132, 166, 50, 66, 42)) },
	Tatu = { Back = { "#F2CFA0", "#A8683A" }, Dot = "#8A5633", Shapes = join({
		{ "O", 256, 138, 202, "#6B4F3E" }, { "O", 256, 142, 176, "#A88468" }, { "O", 256, 148, 150, "#6B4F3E" }, { "O", 256, 154, 126, "#A88468" },
		{ "B", 206, 92, 34, 74, "#DDB692", 17, -18 }, { "B", 306, 92, 34, 74, "#DDB692", 17, 18 }, { "B", 207, 96, 16, 48, "#F29FA8", 8, -18 }, { "B", 305, 96, 16, 48, "#F29FA8", 8, 18 },
		{ "B", 256, 172, 124, 112, "#DDB692", 50 }, { "B", 256, 214, 58, 58, "#DDB692", 26 }, { "B", 256, 236, 30, 20, INK, 10 },
	}, mask(256, 156, 140, 46, 58, 38)) },
	Gato = { Back = { "#5566D0", "#141B4E" }, Dot = "#2B3A9C", Shapes = join({
		{ "O", 418, 78, 62, "#FFE9A8" }, { "O", 406, 70, 16, "#F0CF7E" }, { "O", 430, 90, 11, "#F0CF7E" }, { "O", 96, 74, 9, WHITE }, { "O", 128, 108, 6, WHITE }, { "O", 88, 130, 6, WHITE },
		{ "B", 196, 92, 70, 70, "#4A3B6B", 12, 28 }, { "B", 316, 92, 70, 70, "#4A3B6B", 12, 62 }, { "B", 199, 96, 40, 40, "#FF9EC0", 8, 28 }, { "B", 313, 96, 40, 40, "#FF9EC0", 8, 62 },
		{ "B", 256, 158, 190, 154, "#5D4C85", 72 }, { "B", 256, 202, 84, 48, "#8674B4", 24 }, { "B", 256, 186, 20, 20, "#FF8FB0", 5, 45 },
		{ "B", 146, 192, 66, 7, WHITE, 3, 8 }, { "B", 148, 210, 66, 7, WHITE, 3, -8 }, { "B", 366, 192, 66, 7, WHITE, 3, -8 }, { "B", 364, 210, 66, 7, WHITE, 3, 8 },
	}, mask(256, 142, 192, 50, 80, 42, "#FFE04A")) },
	Fogo = { Back = { "#8A2B4E", "#2A0F2E" }, Dot = "#7A1430", Shapes = join({
		{ "B", 256, 98, 108, 108, "#FF4B2B", 22, 45 }, { "B", 192, 148, 62, 62, "#FF4B2B", 14, 38 }, { "B", 322, 142, 66, 66, "#FF4B2B", 14, 52 }, { "O", 256, 172, 176, "#FF4B2B" },
		{ "B", 256, 134, 82, 82, "#FF9A1F", 18, 45 }, { "O", 256, 186, 138, "#FF9A1F" }, { "B", 256, 174, 58, 58, "#FFE04A", 14, 45 }, { "O", 256, 210, 92, "#FFE04A" },
	}, mask(256, 172, 168, 48, 64, 40), { { "B", 256, 216, 44, 22, INK, 11 }, { "B", 256, 210, 46, 12, "#FFE04A", 4 } }) },
	Diamante = { Back = { "#5B4AA8", "#150D3D" }, Dot = "#35C4E8", Shapes = join({
		{ "B", 256, 150, 158, 158, "#2FB7E0", 18, 45 }, { "B", 256, 150, 134, 134, "#6FE3F7", 14, 45 }, { "B", 256, 150, 92, 92, "#B5F6FF", 10, 45 },
		{ "B", 178, 74, 12, 46, WHITE, 6, 45 }, { "B", 178, 74, 12, 46, WHITE, 6, -45 }, { "B", 344, 226, 10, 38, WHITE, 5, 0 }, { "B", 344, 226, 10, 38, WHITE, 5, 90 },
	}, mask(256, 150, 166, 50, 66, 42, "#7A3BE0"), { { "B", 256, 196, 40, 16, INK, 8 }, { "B", 256, 191, 42, 10, "#B5F6FF", 4 } }) },
} :: { [string]: { Back: { string }, Dot: string?, Shapes: { Shape } } }

return CardLook
