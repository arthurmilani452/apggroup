--[[
	JailLook: a DELEGACIA DA AVENIDA em peças simples (bola, bloco e cilindro), para quando o modelo do Blender ainda não está no jogo (ID 0 no
	Config.Models). Puro: só números. As medidas e os rótulos são os mesmos da arte (art/blender/Cadeia.py), então trocar um pelo outro não muda nada na
	cena; o rótulo diz com que peça cada uma se mexe. Quem monta é o MalaModel (o formato das peças é o do MalaLook); as fotos de estudo
	(tools/preview/cadeia.py) desenham as mesmas peças.
	  Cela            a origem no chão, no meio da cela (12 x 12 por dentro, 9 de altura); a porta de grade do lado -Z e, atrás dela, o corredor
	  SargentoBigode  o buldogue de quepe e bigodão, deitado, de focinho para +Z; E = a esquerda dele (+X). OlhoE e OlhoD são as pálpebras
	  ColherPau, ColherFerro, ColherOuro, ColherDiamante   a origem na mão, o cabo para +Y e a concha para baixo
	  Serrote         a origem no cabo, a lâmina para -Z e os dentes para -Y
	  VaraAnzol       a origem na mão, a vara para -Z e o anzol na ponta (JailLook.Hook)
	  ChaveDelegacia  a origem na argola, os dentes para -Y
	  TampaFlor       o ladrilho de volta no lugar, com a flor: a mesma origem do Ladrilho
	  MuroFora        a parede vista da rua, em volta da janela, no mesmo quadro da cela (só existe em peças simples)
	  • JailLook.Get(name) -> { { Label, Shape, Color, At, Size, Turn, Material? } } ou nil
]]
local JailLook = {}

export type Piece = { Label: string, Shape: string, Color: number, At: { number }, Size: { number }, Turn: { number }, Material: string? }

-- as medidas que o jogo usa (as mesmas constantes da arte)
JailLook.Tile = { 3, 0, 1 } -- o meio do ladrilho solto, no nível do chão
JailLook.Bars = { { -0.86, 6, 5.9 }, { 0, 6, 5.9 }, { 0.86, 6, 5.9 } } -- o meio de cada barra da janela
JailLook.Clock = { 5.8, 6.2, 0 } -- o eixo do ponteiro (gira em X: positivo = a favor do relógio)
JailLook.Board = { 5.6, 2.95, 0, 3.3, 1.2 } -- a face lisa da lousa (olha para -X): o meio, a largura e a altura
JailLook.Marks = { 4.2, 2.5, 5.9, 2.9, 2.5 } -- a pedra lisa dos risquinhos (olha para -Z)
JailLook.Gate = { -6.45, 8.2 } -- o plano da grade e o quanto ela sobe para abrir
JailLook.Lamp = { 0, 6.7, -9.4 } -- a lâmpada do corredor
JailLook.Hook = { 0, -0.32, -4.7 } -- a ponta do anzol, no quadro da vara
JailLook.Dog = { 1.75, 0, -9.0, -152 } -- onde o Sargento dorme e para onde fica virado: de cara para o corredor, com a chave do lado da grade

local METAL, NEON = "Metal", "Neon"
local INK, WHITE, CREAM, GOLD, STEEL = 0x2B2D48, 0xFFFFFF, 0xFFF4E2, 0xFFC634, 0xC9D1E4
local STONES = { 0x8A94C8, 0x9FA9D8, 0x7681B6, 0x8A94C8 }
local MORTAR, IRON, IRON2 = 0x454E82, 0x7E8ABA, 0x5F6A9C

local function hash(n: number): number
	local v = math.sin(n * 127.1 + 11.7) * 43758.5453
	return v - math.floor(v)
end

-- { rótulo } e as formas, cada uma pelo meio dela (o mesmo jeito do MalaLook)
local function maker(): ({ Piece }, any)
	local out: { Piece } = {}
	local label = "Corpo"
	local put = {}
	local function add(shape: string, color: number, at: { number }, size: { number }, turn: { number }?, material: string?)
		table.insert(out, { Label = label, Shape = shape, Color = color, At = at, Size = size, Turn = turn or { 0, 0, 0 }, Material = material })
	end
	function put.On(name: string)
		label = name
	end
	function put.Ball(color: number, at: { number }, size: { number }, turn: { number }?, material: string?)
		add("Ball", color, at, size, turn, material)
	end
	function put.Box(color: number, at: { number }, size: { number }, turn: { number }?, material: string?)
		add("Block", color, at, size, turn, material)
	end
	-- o cilindro: axis = para onde ele aponta ("X", "Y" ou "Z"), length e a grossura (dois números = achatado)
	function put.Rod(color: number, at: { number }, axis: string, length: number, thick: number, material: string?, flat: number?)
		add("Cylinder", color, at, { length, thick, flat or thick }, if axis == "Y" then { 0, 0, 90 } elseif axis == "Z" then { 0, 90, 0 } else nil, material)
	end
	-- uma placa de cantos redondos: axis = para onde ela olha; w, h = o tamanho visto de frente; d = a grossura; r = o raio
	function put.Slab(color: number, at: { number }, axis: string, w: number, h: number, d: number, r: number, material: string?)
		local function spot(u: number, v: number): { number }
			return if axis == "Z" then { at[1] + u, at[2] + v, at[3] } elseif axis == "X" then { at[1], at[2] + v, at[3] + u } else { at[1] + u, at[2], at[3] + v }
		end
		local function size(a: number, b: number): { number }
			return if axis == "Z" then { a, b, d } elseif axis == "X" then { d, b, a } else { a, d, b }
		end
		put.Box(color, at, size(w - 2 * r, h), nil, material)
		put.Box(color, at, size(w, h - 2 * r), nil, material)
		for _, s in { -1, 1 } do
			for _, k in { -1, 1 } do
				put.Rod(color, spot(s * (w / 2 - r), k * (h / 2 - r)), axis, d, 2 * r, material)
			end
		end
	end
	-- um travesseiro: a placa com a borda toda roliça (r = metade da grossura); axis = para onde ela olha
	function put.Pillow(color: number, at: { number }, axis: string, w: number, h: number, d: number, material: string?)
		local function spot(u: number, v: number): { number }
			return if axis == "Z" then { at[1] + u, at[2] + v, at[3] } else { at[1], at[2] + v, at[3] + u }
		end
		local a, b = w / 2 - d / 2, h / 2 - d / 2
		local flat = d * 0.985 -- um fio mais fina que os rolos da borda: senão a quina aparece como um risco
		put.Box(color, at, if axis == "Z" then { 2 * a, 2 * b, flat } else { flat, 2 * b, 2 * a }, nil, material)
		for _, s in { -1, 1 } do
			put.Rod(color, spot(0, s * b), if axis == "Z" then "X" else "Z", 2 * a, d, material)
			put.Rod(color, spot(s * a, 0), "Y", 2 * b, d, material)
			for _, k in { -1, 1 } do
				put.Ball(color, spot(s * a, k * b), { d, d, d }, nil, material)
			end
		end
	end
	return out, put
end

local built: { [string]: (any) -> () } = {}

---------------------------------------------------------------------
-- A cela
---------------------------------------------------------------------

-- uma fiada de pedras de `a` até `b` (n pedras), na parede que olha para "X" (as dos lados) ou "Z" (a do fundo)
local function course(put: any, axis: string, wall: number, a: number, b: number, y0: number, y1: number, n: number, seed: number)
	local pitch = (b - a) / n
	local from = a
	for i = 1, n do
		local wide = if i == n then b - from else pitch * (0.84 + 0.32 * hash(seed + i))
		local u, y = from + wide / 2, (y0 + y1) / 2
		put.Pillow(STONES[1 + math.floor(hash(seed + i * 3.7) * 4) % 4], if axis == "Z" then { u, y, wall } else { wall, y, u }, axis, wide - 0.1, y1 - y0 - 0.1, 0.62)
		from += wide
	end
end

local function walls(put: any)
	put.On("Parede")
	for _, s in { -1, 1 } do
		put.Box(MORTAR, { s * 6.3, 4.4, 0 }, { 0.5, 9.4, 13 })
		for i, row in { { 0, 2.2, 4 }, { 2.2, 4.4, 3 }, { 4.4, 6.7, 4 }, { 6.7, 9, 3 } } do
			course(put, "X", s * 6.12, -6.1, 6.2, row[1], row[2], row[3], s * 40 + i * 13)
		end
	end
	-- a do fundo, com o vão da janela no meio
	put.Box(MORTAR, { 0, 2, 6.3 }, { 13, 4.7, 0.5 })
	put.Box(MORTAR, { 0, 8.7, 6.3 }, { 13, 1.1, 0.5 })
	for _, s in { -1, 1 } do
		put.Box(MORTAR, { s * 4.2, 6.3, 6.3 }, { 4.9, 4.2, 0.5 })
	end
	course(put, "Z", 6.12, -6.1, 2.6, 0, 2.05, 3, 201)
	course(put, "Z", 6.12, -6.1, 2.6, 2.05, 3.95, 4, 223)
	for _, s in { -1, 1 } do
		course(put, "Z", 6.12, if s < 0 then -6.1 else 2.5, if s < 0 then -2.5 else 6.1, 4.0, 6.4, 2, 240 + s * 7)
		course(put, "Z", 6.12, if s < 0 then -6.1 else 2.3, if s < 0 then -2.3 else 6.1, 6.4, 9, 2, 260 + s * 7)
	end
	-- o arco da janela, de pedras claras, e o peitoril
	for i = 0, 4 do
		local a = math.rad(18 + 36 * i)
		put.Ball(if i % 2 == 0 then 0xB4BDE6 else 0x9FA9D8, { 2.2 * math.cos(a), 6.28 + 2.2 * math.sin(a), 5.98 }, { 1.0, 1.42, 1.0 }, { 0, 0, math.deg(a) - 90 })
	end
	for _, s in { -1, 1 } do
		put.Ball(0x9FA9D8, { s * 2.26, 5.2, 5.98 }, { 1.02, 1.9, 0.94 })
		put.Box(0x5D679F, { s * 1.86, 6, 6.5 }, { 0.3, 3.8, 1.4 }) -- a grossura da parede
	end
	put.Rod(0xB4BDE6, { 0, 4.16, 5.9 }, "X", 5.2, 0.5, nil, 1.0)
	for _, s in { -1, 1 } do
		put.Ball(0xB4BDE6, { s * 2.6, 4.16, 5.9 }, { 0.6, 0.5, 1.0 })
	end
	-- os pilares e a verga da porta de grade: pedra dos dois lados
	for _, s in { -1, 1 } do
		put.Box(MORTAR, { s * 5.35, 4.4, -6.45 }, { 1.95, 9.4, 0.7 })
		for i, row in { { 0, 2.1 }, { 2.1, 4.1 }, { 4.1, 6.15 }, { 6.15, 8.2 } } do
			put.Pillow(STONES[1 + (i + (if s > 0 then 1 else 0)) % 4], { s * 5.24, (row[1] + row[2]) / 2, -6.45 }, "Z", 2.1, row[2] - row[1] - 0.08, 1.16)
		end
	end
	put.Box(MORTAR, { 0, 8.75, -6.45 }, { 12.4, 0.9, 0.7 })
	for i = 0, 4 do
		put.Pillow(STONES[1 + (i * 3) % 4], { -4.96 + 2.48 * i, 8.72, -6.45 }, "Z", 2.4, 1.16, 1.14)
	end
	put.On("Riscos") -- a pedra lisa em que a pessoa risca as fugas dela
	put.Slab(0x5A649C, { JailLook.Marks[1], JailLook.Marks[2], 6.02 }, "Z", 3.2, 2.76, 0.24, 0.42)
	put.On("Teto")
	put.Box(0x6A74AC, { 0, 9.15, -0.2 }, { 12.8, 0.3, 13 })
	for _, z in { -2.9, 2.2 } do
		put.Rod(0x9A5F2E, { 0, 8.86, z }, "X", 12.4, 0.62, "Wood", 0.86)
	end
end

local function floor(put: any)
	put.On("Piso")
	local tones = { 0x6E79B0, 0x7D88BE, 0x626CA2, 0x6E79B0 }
	put.Box(MORTAR, { -2, -0.32, -0.2 }, { 8.6, 0.5, 13 })
	put.Box(MORTAR, { 5.3, -0.32, -0.2 }, { 2.4, 0.5, 13 })
	put.Box(MORTAR, { 3.2, -0.32, -3.7 }, { 2.4, 0.5, 7 })
	put.Box(MORTAR, { 3.2, -0.32, 4.4 }, { 2.4, 0.5, 4.6 })
	local seed = 0
	for _, row in {
		{ -6.0, -3.6, { -6.1, -3.2, -0.4, 2.8, 6.1 } }, { -3.6, -0.3, { -6.1, -2.9, 0.4, 1.8, 4.3, 6.1 } }, { -0.3, 2.3, { -6.1, -3.8, -0.9, 1.7 } }, { -0.3, 2.3, { 4.3, 6.1 } },
		{ 2.3, 4.3, { -6.1, -2.8, 0.2, 3.3, 6.1 } }, { 4.3, 6.1, { -6.1, -3.7, -1.2, 1.5, 3.9, 6.1 } },
	} :: { any } do
		local edges = row[3]
		for i = 1, #edges - 1 do
			seed += 1
			local w, d = edges[i + 1] - edges[i], row[2] - row[1]
			put.Ball(tones[1 + math.floor(hash(seed * 2.3) * 4) % 4], { (edges[i] + edges[i + 1]) / 2, -0.12, (row[1] + row[2]) / 2 }, { w * 1.06, 0.36, d * 1.08 }, { 0, (hash(seed * 5.1) - 0.5) * 6, 0 })
		end
	end
	put.Rod(0x9FA9D8, { 0, -0.02, -6.45 }, "X", 8.6, 0.26, nil, 1.1) -- a soleira
	for _, bit in { { 1.72, 1.7, 0.3 }, { 1.68, 1.3, 0.18 }, { 3.6, 2.28, 0.26 }, { 4.3, 0.1, 0.22 } } do
		put.Ball(0x8A5636, { bit[1], 0.02, bit[2] }, { bit[3], bit[3] * 0.6, bit[3] }) -- a terra que escapa pela fresta
	end
	-- o buraco embaixo do ladrilho: a beirada de terra e o escuro
	local x, z = JailLook.Tile[1], JailLook.Tile[3]
	put.On("Buraco")
	put.Rod(0x8A5636, { x, -0.07, z }, "Y", 0.2, 2.7)
	put.Rod(0x613A26, { x, -0.06, z }, "Y", 0.21, 2.16)
	put.Rod(0x1C100E, { x, -0.05, z }, "Y", 0.22, 1.84)
end

-- a lajota de barro, com o X de giz (o meio dela no nível do chão)
local function tile(put: any, label: string, x: number, z: number, cross: boolean)
	put.On(label)
	put.Slab(0xE08A56, { x, 0.02, z }, "Y", 2.16, 2.16, 0.28, 0.32)
	put.Ball(0xE9975F, { x, 0.05, z }, { 2.0, 0.36, 2.0 })
	put.Box(0xB86238, { x + 0.72, 0.15, z - 0.62 }, { 0.62, 0.05, 0.09 }, { 0, 38, 0 })
	put.Box(0xB86238, { x + 0.44, 0.17, z - 0.86 }, { 0.36, 0.05, 0.08 }, { 0, 74, 0 })
	if cross then
		put.Box(CREAM, { x, 0.215, z }, { 1.5, 0.05, 0.2 }, { 0, 44, 0 })
		put.Box(CREAM, { x, 0.22, z }, { 1.5, 0.05, 0.2 }, { 0, -47, 0 })
	end
end

local function bunk(put: any)
	put.On("Beliche")
	local x0, x1, z0, z1 = -5.55, -3.02, -3.3, 3.9
	local xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
	for _, x in { x0, x1 } do
		for _, z in { z0, z1 } do
			put.Rod(0xF5B436, { x, 3.8, z }, "Y", 7.5, 0.34)
			put.Ball(GOLD, { x, 7.7, z }, { 0.54, 0.54, 0.54 }, nil, METAL)
		end
	end
	for _, z in { z0, z1 } do
		for _, y in { 3.35, 7.2 } do
			put.Rod(0xF5B436, { xm, y, z }, "X", x1 - x0, 0.24)
		end
	end
	for level, y in { 1.36, 5.36 } do
		for _, x in { x0, x1 } do
			put.Rod(0xF5B436, { x, y + 0.12, zm }, "Z", z1 - z0, 0.44, nil, 0.24)
		end
		put.Box(0x9A5F2E, { xm, y, zm }, { x1 - x0, 0.12, z1 - z0 - 0.2 })
		-- o colchão de listras: um rolinho por listra
		local pitch = (z1 - z0 - 0.4) / 9
		for i = 0, 8 do
			put.Rod(if i % 2 == 0 then 0xF7F3E6 elseif level == 1 then 0x4FA3EE else 0xF0705E, { xm, y + 0.47 - 0.05 * math.sin(math.pi * i / 8), z0 + 0.2 + pitch * (i + 0.5) }, "X", x1 - x0 - 0.05, 0.84, nil, pitch * 1.16)
		end
		put.Ball(WHITE, { xm, y + 1.1, z1 - 0.95 }, { 2.0, 0.72, 1.24 }, { -10, 6, 0 })
	end
	-- os remendos, o cobertor dobrado e a escadinha
	put.Box(0xFFC93D, { x1 + 0.0, 1.9, 1.5 }, { 0.08, 0.5, 0.86 }, { 7, 0, 0 })
	put.Box(0x3DC2A6, { x1 + 0.0, 5.9, -0.9 }, { 0.08, 0.5, 0.9 }, { -8, 0, 0 })
	put.Box(0xF58AB0, { x1 + 0.0, 5.92, 1.6 }, { 0.08, 0.46, 0.7 }, { 9, 0, 0 })
	put.Ball(0xE8553F, { xm + 0.04, 2.3, z0 + 1.05 }, { 2.76, 0.5, 1.6 }, { 0, 3, 0 })
	for _, y in { 2.9, 3.75, 4.6 } do
		put.Rod(0xC8821F, { x1 + 0.24, y, z1 - 0.71 }, "Z", 1.18, 0.18)
	end
	for _, z in { z1 - 1.3, z1 - 0.12 } do
		put.Rod(0xF5B436, { x1 + 0.24, 4.1, z }, "Y", 3.5, 0.2)
		put.Ball(0xF5B436, { x1 + 0.2, 5.88, z }, { 0.26, 0.26, 0.26 })
	end
end

local function clock(put: any)
	local x, y, z = 6, JailLook.Clock[2], JailLook.Clock[3]
	put.On("Relogio")
	put.Rod(0xE23B3B, { x - 0.16, y, z }, "X", 0.4, 3.2)
	put.Rod(0xFF6A5A, { x - 0.22, y, z }, "X", 0.34, 3.0)
	put.Rod(0xFFF7E4, { x - 0.3, y, z }, "X", 0.24, 2.62)
	for i = 0, 14 do -- um traço por segundo: os cinco últimos são vermelhos
		local a = math.rad(24 * i)
		local big = i % 5 == 0
		local r = if big then 1.04 else 1.12
		put.Box(if i == 0 or i >= 10 then 0xE23B3B else INK, { x - 0.43, y + r * math.cos(a), z + r * math.sin(a) }, { 0.04, if big then 0.32 else 0.18, if big then 0.15 else 0.08 }, { 24 * i, 0, 0 })
	end
	for _, s in { -1, 1 } do
		put.Ball(GOLD, { x - 0.2, y + 1.74, z + s * 0.98 }, { 0.6, 0.7, 0.98 }, { s * 30, 0, 0 }, METAL)
		put.Rod(0xC8821F, { x - 0.2, y - 1.6, z + s * 1.02 }, "Y", 0.5, 0.24, METAL)
	end
	put.Rod(STEEL, { x - 0.2, y + 1.8, z }, "Y", 0.5, 0.12, METAL)
	put.Ball(INK, { x - 0.2, y + 2.04, z }, { 0.26, 0.26, 0.52 })
	put.On("Ponteiro")
	put.Box(INK, { x - 0.47, y + 0.16, z }, { 0.07, 0.96, 0.17 })
	put.Box(INK, { x - 0.47, y + 0.72, z }, { 0.07, 0.32, 0.32 }, { 45, 0, 0 })
	put.Rod(GOLD, { x - 0.5, y, z }, "X", 0.16, 0.36, METAL)
	-- a lousa pendurada embaixo dele: a face é lisa, quem escreve é o jogo
	local b = JailLook.Board
	put.On("Placa")
	put.Slab(0xC98A4B, { b[1] + 0.16, b[2], b[3] }, "X", b[4] + 0.44, b[5] + 0.44, 0.2, 0.2, "Wood")
	put.Box(0x9A5F2E, { b[1] - 0.06, b[2] - b[5] / 2 - 0.14, b[3] + 0.1 }, { 0.3, 0.1, 1.6 }, nil, "Wood")
	put.Rod(WHITE, { b[1] - 0.12, b[2] - b[5] / 2 - 0.05, b[3] - 0.3 }, "Z", 0.4, 0.1)
	put.On("Lousa")
	put.Box(0x1F5A50, { b[1] + 0.09, b[2], b[3] }, { 0.16, b[5], b[4] })
end

-- o pôster da Dona do Pastel: a galinha de lenço de bolinha, piscando, com um pastel do tamanho do mundo
local function poster(put: any)
	local x, y, z = 4.15, 6.35, 5.72
	put.On("Poster")
	put.Box(0xFFE7B8, { x, y, z }, { 2.5, 3.1, 0.08 }, { 0, 0, 2 })
	put.Box(0xF0503C, { x, y - 1.24, z - 0.05 }, { 2.3, 0.4, 0.05 }, { 0, 0, 2 })
	for _, s in { -1, 1 } do
		put.Box(0xBFE3F2, { x + s * 1.1, y + 1.45, z - 0.05 }, { 0.6, 0.24, 0.05 }, { 0, 0, s * -38 })
	end
	put.Ball(0xF0503C, { x + 0.05, y + 0.55, z - 0.06 }, { 1.5, 1.36, 0.14 }) -- o lenço
	for _, d in { { -0.5, 0.86 }, { 0.12, 1.12 }, { 0.6, 0.76 } } do
		put.Ball(WHITE, { x + d[1], y + d[2], z - 0.13 }, { 0.15, 0.15, 0.06 })
	end
	put.Ball(WHITE, { x + 0.05, y + 0.42, z - 0.1 }, { 1.18, 1.06, 0.16 })
	put.Ball(INK, { x + 0.3, y + 0.5, z - 0.2 }, { 0.16, 0.24, 0.06 })
	put.Box(INK, { x - 0.22, y + 0.5, z - 0.2 }, { 0.26, 0.07, 0.05 }, { 0, 0, -12 }) -- a piscada
	put.Ball(0xFFB02E, { x + 0.05, y + 0.28, z - 0.2 }, { 0.34, 0.2, 0.18 })
	for _, s in { -1, 1 } do
		put.Ball(0xFF9FA8, { x + 0.05 + s * 0.42, y + 0.24, z - 0.18 }, { 0.22, 0.14, 0.06 })
	end
	put.Ball(0xE8A33C, { x, y - 0.62, z - 0.12 }, { 1.9, 0.86, 0.2 }, { 0, 0, -6 }) -- o pastel
	put.Ball(0xF7C566, { x, y - 0.56, z - 0.18 }, { 1.5, 0.56, 0.16 }, { 0, 0, -6 })
end

local function sky(put: any)
	put.On("Ceu")
	put.Box(0x2B3A8C, { 0, 6.4, 7.7 }, { 9, 8, 0.2 })
	put.Rod(0x5468C4, { -0.62, 6.72, 7.56 }, "Z", 0.06, 2.7)
	for _, v in { { -2.9, 1.5, 5.0 }, { -1.6, 1.2, 4.7 }, { -0.4, 1.3, 5.05 }, { 0.8, 1.2, 4.75 }, { 2.0, 1.2, 5.15 }, { 3.1, 1.3, 4.8 } } do -- os telhados
		put.Box(0x141C4C, { v[1], v[3] - 1.4, 7.5 }, { v[2], 2.8, 0.08 })
		if v[3] >= 5 then
			put.Box(0x141C4C, { v[1], v[3], 7.5 }, { v[2] * 0.7, v[2] * 0.7, 0.08 }, { 0, 0, 45 })
		end
	end
	put.On("Lua")
	put.Rod(0xFFF3C4, { -0.62, 6.72, 7.52 }, "Z", 0.06, 1.96, NEON)
	for _, v in { { -0.96, 7.02, 0.4 }, { -0.26, 6.6, 0.52 }, { -0.84, 6.3, 0.3 } } do
		put.Rod(0xF2DE9C, { v[1], v[2], 7.49 }, "Z", 0.05, v[3], NEON)
	end
	for _, v in { { 1.1, 7.4, 0.17 }, { 0.95, 5.95, 0.13 }, { 1.7, 6.6, 0.15 }, { -1.6, 7.6, 0.13 } } do
		put.Box(0xFFF3C4, { v[1], v[2], 7.5 }, { v[3], v[3], 0.05 }, { 0, 0, 45 }, NEON)
	end
	for _, v in { { -0.5, 4.74 }, { 1.72, 4.84 }, { -1.7, 4.5 } } do
		put.Box(0xFFC74A, { v[1], v[2], 7.44 }, { 0.2, 0.24, 0.05 }, nil, NEON)
	end
end

local function hallway(put: any)
	put.On("Corredor")
	put.Box(0xFFE7C2, { 0, -0.24, -9.5 }, { 12.6, 0.44, 5.2 })
	for i = 0, 7 do
		for j = 0, 2 do
			if (i + j) % 2 == 0 then
				put.Box(0xD8604A, { -5.43 + 1.55 * i, -0.01, -7.8 - 1.68 * j }, { 1.55, 0.04, 1.68 })
			end
		end
	end
	for _, s in { -1, 1 } do
		put.Box(0xFFEFD0, { s * 6.4, 6.4, -9.6 }, { 0.4, 5.6, 5.4 })
		put.Box(0x2FA79B, { s * 6.38, 1.8, -9.6 }, { 0.4, 3.8, 5.4 })
		put.Rod(0x1D7A72, { s * 6.18, 3.7, -9.6 }, "Z", 5.2, 0.24)
		put.Rod(0x9A5F2E, { s * 6.18, 0.2, -9.6 }, "Z", 5.2, 0.44)
	end
	put.Box(0xE9D3AC, { 0, 9.15, -9.6 }, { 12.8, 0.3, 5.4 })
	-- a parede do fundo num rótulo só dela: some quando a câmera olha de trás (no modelo do Blender ela só tem o lado de dentro)
	put.On("Fundo")
	put.Box(0xFFEFD0, { 0, 6.4, -12.2 }, { 12.8, 5.6, 0.4 })
	put.Box(0x2FA79B, { 0, 1.8, -12.18 }, { 12.8, 3.8, 0.4 })
	put.Rod(0x1D7A72, { 0, 3.7, -11.98 }, "X", 12.6, 0.24)
	put.Rod(0x9A5F2E, { 0, 0.2, -11.98 }, "X", 12.6, 0.44)
	-- os PROCURA-SE: o guaxinim e a capivara, em cima de quem devia estar procurando
	for i, one in { { -2.75, 5.8, 0x9AA6CC, 0x2B2D48, 4 }, { 2.6, 5.9, 0xB57A48, 0x7A4A2A, -5 } } do
		local x, y = one[1], one[2]
		put.Box(0xFFF7E4, { x, y, -11.96 }, { 1.9, 2.4, 0.08 }, { 0, 0, one[5] })
		put.Ball(one[3], { x, y + 0.1, -11.88 }, { 1.2, 1.1, 0.16 })
		put.Ball(one[4], { x, if i == 1 then y + 0.2 else y - 0.16, -11.8 }, if i == 1 then { 1.1, 0.4, 0.1 } else { 0.62, 0.46, 0.12 })
		for _, s in { -1, 1 } do
			put.Ball(WHITE, { x + s * 0.26, y + 0.22, -11.74 }, { 0.26, 0.28, 0.06 })
			put.Ball(INK, { x + s * 0.24, y + 0.22, -11.7 }, { 0.13, 0.15, 0.05 })
			put.Ball(one[3], { x + s * 0.44, y + 0.62, -11.88 }, { 0.36, 0.42, 0.12 })
		end
		put.Box(0xE23B3B, { x, y - 0.86, -11.9 }, { 1.4, 0.26, 0.06 }, { 0, 0, one[5] })
	end
	-- a tigela com o osso
	put.On("Corredor")
	put.Rod(0x2F7BE8, { -4.3, 0.22, -8.3 }, "Y", 0.44, 1.4)
	put.Rod(0x8A4B2A, { -4.3, 0.42, -8.3 }, "Y", 0.1, 1.06)
	put.Rod(CREAM, { -4.3, 0.6, -8.3 }, "X", 0.64, 0.17)
	for _, s in { -1, 1 } do
		put.Ball(CREAM, { -4.3 + s * 0.34, 0.6, -8.2 }, { 0.24, 0.24, 0.24 })
		put.Ball(CREAM, { -4.3 + s * 0.34, 0.6, -8.4 }, { 0.24, 0.24, 0.24 })
	end
	-- o filtro de barro no banquinho
	put.Slab(0xC98A4B, { 4.75, 1.42, -11.05 }, "Y", 1.4, 1.3, 0.18, 0.2, "Wood")
	for _, sx in { -0.5, 0.5 } do
		for _, sz in { -0.42, 0.42 } do
			put.Rod(0x9A5F2E, { 4.75 + sx, 0.7, -11.05 + sz }, "Y", 1.4, 0.2, "Wood")
		end
	end
	put.Rod(0xD9713D, { 4.75, 2.0, -11.05 }, "Y", 0.96, 1.2)
	put.Rod(0xC25E2E, { 4.75, 2.5, -11.05 }, "Y", 0.16, 1.32)
	put.Rod(0xD9713D, { 4.75, 3.0, -11.05 }, "Y", 0.86, 1.2)
	put.Ball(0xD9713D, { 4.75, 3.46, -11.05 }, { 1.24, 0.5, 1.24 })
	put.Ball(0xC25E2E, { 4.75, 3.76, -11.05 }, { 0.3, 0.3, 0.3 })
	put.Rod(STEEL, { 4.75, 1.8, -10.36 }, "Z", 0.3, 0.14, METAL)
	put.On("Luminaria")
	local l = JailLook.Lamp
	put.Rod(INK, { l[1], (9 + l[2] + 0.6) / 2, l[3] }, "Y", 9 - l[2] - 0.6, 0.09)
	put.Rod(0x1FA06A, { l[1], l[2] + 0.02, l[3] }, "Y", 0.18, 2.56)
	put.Ball(0x1FA06A, { l[1], l[2] + 0.1, l[3] }, { 2.2, 0.9, 2.2 })
	put.Rod(0x17805A, { l[1], l[2] + 0.56, l[3] }, "Y", 0.32, 0.5)
	put.On("Lampada")
	put.Ball(0xFFE08A, { l[1], l[2] - 0.12, l[3] }, { 0.68, 0.72, 0.68 }, nil, NEON)
end

local function gate(put: any)
	put.On("Grade")
	local z = JailLook.Gate[1]
	for i = 0, 5 do
		local x = -3.64 + 1.456 * i
		put.Rod(IRON, { x, 4.06, z }, "Y", 7.96, 0.38)
		put.Ball(IRON2, { x, 0.12, z }, { 0.54, 0.36, 0.54 })
		for _, y in { 0.72, 3.55, 7.25 } do
			put.Ball(0xA9B3D0, { x, y, z }, { 0.3, 0.3, 0.52 }, nil, METAL)
		end
	end
	for _, y in { 0.72, 3.55, 7.25 } do
		put.Rod(IRON2, { 0, y, z }, "X", 8.2, 0.42, nil, 0.34)
	end
	-- a fechadura de olho fechado: também está com sono
	put.Slab(GOLD, { 2.95, 3.55, z }, "Z", 1.2, 1.36, 0.56, 0.24)
	for _, k in { -1, 1 } do
		put.Ball(INK, { 2.95, 3.42, z + k * 0.28 }, { 0.3, 0.3, 0.08 })
		put.Box(INK, { 2.95, 3.2, z + k * 0.28 }, { 0.14, 0.34, 0.06 })
		for _, s in { -1, 1 } do
			put.Box(INK, { 2.95 + s * 0.3, 3.84, z + k * 0.28 }, { 0.26, 0.07, 0.06 }, { 0, 0, s * 14 })
		end
	end
end

built.Cela = function(put)
	walls(put)
	floor(put)
	tile(put, "Ladrilho", JailLook.Tile[1], JailLook.Tile[3], true)
	bunk(put)
	clock(put)
	poster(put)
	sky(put)
	hallway(put)
	gate(put)
	for i, p in JailLook.Bars do
		put.On("Barra" .. i)
		local half = if i == 2 then 1.98 else 1.8
		put.Rod(IRON, p, "Y", 2 * half, 0.32)
		for _, y in { -1.6, half - 0.14 } do
			put.Rod(IRON2, { p[1], p[2] + y, p[3] }, "Y", 0.24, 0.52)
		end
	end
end

-- a parede vista da rua, em volta da janela (o serrote é filmado de fora). Só peças simples: a Cela da arte tem só o lado de dentro
built.MuroFora = function(put)
	put.Box(MORTAR, { -4.4, 6, 6.85 }, { 5.2, 9, 0.4 })
	put.Box(MORTAR, { 4.4, 6, 6.85 }, { 5.2, 9, 0.4 })
	put.Box(MORTAR, { 0, 2.4, 6.85 }, { 3.7, 3.3, 0.4 })
	put.Box(MORTAR, { 0, 9.7, 6.85 }, { 3.7, 2, 0.4 })
	for i, row in { { 2.35, 4.0, 3.7 }, { 4.0, 5.55, 3.35 }, { 5.55, 7.15, 3.9 }, { 7.15, 8.8, 3.4 } } do -- cada fiada quebra num lugar
		for _, k in { -1, 1 } do
			local cut = row[3] + (if k > 0 then 0.28 else 0)
			for j, span in { { 2.25, cut }, { cut, 5.4 } } do
				local tone = STONES[1 + math.floor(hash(i * 5.3 + j * 2.9 + k * 7.1) * 4) % 4]
				put.Pillow(tone, { k * (span[1] + span[2]) / 2, (row[1] + row[2]) / 2, 7.05 }, "Z", span[2] - span[1] - 0.1, row[2] - row[1] - 0.1, 0.62)
			end
		end
	end
	for i, x in { -1.3, 0.05, 1.35 } do
		put.Pillow(STONES[1 + i], { x, 3.05, 7.05 }, "Z", 1.26, 1.35, 0.62)
	end
	-- a moldura clara: três pedras de cada lado, o arco e o peitoril gordo
	for _, k in { -1, 1 } do
		for i = 0, 2 do
			put.Pillow(if i % 2 == 0 then 0xB4BDE6 else 0xA3ADDC, { k * (2.02 + 0.1 * (i % 2)), 4.92 + 0.98 * i, 7.06 }, "Z", 0.86 + 0.2 * (i % 2), 0.95, 0.56)
		end
		put.Ball(0xB4BDE6, { k * 2.3, 4.12, 7.08 }, { 0.62, 0.62, 1.2 })
	end
	for i = 0, 4 do
		local a = math.rad(20 + 35 * i)
		put.Ball(if i % 2 == 0 then 0xB4BDE6 else 0xA3ADDC, { 2.05 * math.cos(a), 7.3 + 1.55 * math.sin(a), 7.04 }, { 1.05, 1.0, 0.66 }, { 0, 0, math.deg(a) - 90 })
	end
	put.Rod(0xB4BDE6, { 0, 4.12, 7.08 }, "X", 4.6, 0.62, nil, 1.2)
end

---------------------------------------------------------------------
-- O Sargento Bigode (de focinho para +Z; E = a esquerda dele, +X)
---------------------------------------------------------------------

local FUR, FUR2, PALE = 0xE39A48, 0xC2752C, 0xFFE9C9
local BLUE, NAVY, STACHE = 0x2F62E0, 0x1C2C6B, 0x4A2718
local HEAD = -0.14 -- a cabeça dorme um dedo para o lado: sobra lugar para a chave aparecer

built.SargentoBigode = function(put)
	put.On("Corpo")
	put.Ball(FUR, { 0, 0.88, -1.14 }, { 2.2, 1.8, 1.9 })
	put.Rod(WHITE, { 0, 0.92, -0.76 }, "Z", 0.32, 1.98, nil, 2.3)
	put.Ball(BLUE, { 0, 1.0, 0.04 }, { 2.3, 2.06, 2.3 })
	put.Rod(BLUE, { 0, 0.96, -0.3 }, "Z", 0.9, 1.94, nil, 2.24)
	put.Rod(0xE23B3B, { 0, 1.14, 0.8 }, "Z", 0.3, 1.84, nil, 1.9)
	for _, s in { -1, 1 } do
		put.Ball(FUR, { s * 0.84, 0.56, -1.16 }, { 0.76, 1.12, 1.36 })
		put.Ball(PALE, { s * 0.95, 0.18, -0.6 }, { 0.48, 0.38, 0.9 })
		put.Ball(BLUE, { s * 0.86, 0.7, 0.42 }, { 0.72, 1.04, 1.04 })
		put.Rod(FUR, { s * 0.84, 0.27, 1.1 }, "Z", 1.1, 0.48)
		for _, d in { -0.17, 0, 0.17 } do
			put.Ball(PALE, { s * 0.78 + d, 0.15, 1.72 + (if d == 0 then 0.07 else 0) }, { 0.27, 0.36, 0.58 })
		end
		for j = 0, 2 do -- as três divisas de sargento
			for _, k in { -1, 1 } do
				put.Box(GOLD, { s * 1.21, 0.66 + 0.17 * j, 0.42 + k * 0.11 }, { 0.07, 0.09, 0.27 }, { k * 30, 0, 0 }, METAL)
			end
		end
	end
	put.On("Rabo")
	put.Ball(FUR, { 0, 1.2, -2.0 }, { 0.36, 0.6, 0.36 }, { -14, 0, 0 })
	put.Ball(FUR2, { -0.08, 1.46, -1.96 }, { 0.26, 0.28, 0.26 })

	put.On("Cabeca")
	local x = HEAD
	put.Ball(FUR, { x, 1.42, 0.96 }, { 1.94, 1.46, 1.52 })
	put.Ball(FUR, { x, 1.7, 0.94 }, { 1.6, 0.9, 1.3 })
	put.Ball(FUR2, { x - 0.45, 1.56, 1.36 }, { 0.92, 0.9, 0.5 }) -- a mancha em volta de um olho só
	for _, s in { -1, 1 } do
		put.Ball(PALE, { x + s * 0.44, 0.8, 1.52 }, { 1.14, 1.02, 1.02 }, { 0, 0, s * 10 })
		put.Rod(WHITE, { x + s * 0.26, 0.58, 2.02 }, "Y", 0.3, 0.17)
		put.Ball(WHITE, { x + s * 0.26, 0.74, 2.03 }, { 0.17, 0.2, 0.17 })
		-- o olho bravo, que só aparece quando a pálpebra sobe
		put.Ball(WHITE, { x + s * 0.43, 1.53, 1.46 }, { 0.54, 0.54, 0.44 })
		put.Ball(INK, { x + s * 0.35, 1.52, 1.68 }, { 0.32, 0.34, 0.12 })
		put.Ball(WHITE, { x + s * 0.35 + 0.07, 1.6, 1.74 }, { 0.12, 0.12, 0.05 })
		put.Ball(STACHE, { x + s * 0.45, 1.9, 1.56 }, { 0.68, 0.22, 0.26 }, { 0, s * 22, s * 14 }) -- a sobrancelha, brava até dormindo
		-- o bigodão: engorda, deita em cima da papada e enrola na ponta
		for _, b in { { 0.12, 0.97, 2.02, 0.34 }, { 0.32, 0.89, 2.08, 0.42 }, { 0.54, 0.84, 2.04, 0.44 }, { 0.76, 0.85, 1.93, 0.38 }, { 0.94, 0.93, 1.82, 0.3 }, { 1.06, 1.06, 1.74, 0.24 }, { 1.08, 1.21, 1.7, 0.18 }, { 1.0, 1.32, 1.7, 0.13 } } do
			put.Ball(STACHE, { x + s * b[1], b[2], b[3] }, { b[4], b[4] * 0.94, b[4] * 0.9 })
		end
	end
	put.Ball(FUR2, { x, 0.44, 1.58 }, { 0.98, 0.46, 0.84 })
	put.Ball(0xFF7F92, { x - 0.54, 0.4, 1.98 }, { 0.26, 0.5, 0.2 }, { -8, 0, 0 }) -- a língua que escapou
	put.Ball(FUR2, { x, 1.34, 1.72 }, { 0.92, 0.28, 0.34 })
	put.Ball(INK, { x, 1.14, 1.93 }, { 0.6, 0.4, 0.38 })
	put.Ball(WHITE, { x + 0.12, 1.24, 2.09 }, { 0.18, 0.1, 0.06 })
	for _, s in { 1, -1 } do
		put.On(if s > 0 then "OlhoE" else "OlhoD") -- a pálpebra fechada, com a linha dos cílios
		put.Ball(if s > 0 then 0xF6BE74 else 0xDE9544, { x + s * 0.43, 1.52, 1.75 }, { 0.7, 0.66, 0.24 })
		for k = -2, 2 do
			put.Ball(STACHE, { x + s * 0.43 + k * 0.125, 1.35 + 0.028 * k * k, 1.85 - 0.018 * k * k }, { 0.15, 0.08, 0.08 }, { 0, 0, k * 13 })
		end
		put.On(if s > 0 then "OrelhaE" else "OrelhaD")
		put.Ball(FUR2, { x + s * 0.99, 1.62, 0.92 }, { 0.26, 0.86, 0.62 }, { 0, 0, s * 26 })
		put.Ball(0xF59A8E, { x + s * 0.93, 1.6, 0.94 }, { 0.2, 0.6, 0.42 }, { 0, 0, s * 26 })
	end
	put.On("Quepe") -- caído para um lado
	put.Rod(NAVY, { x, 2.06, 0.9 }, "Y", 0.36, 1.4, nil, 1.4)
	put.Rod(GOLD, { x, 2.2, 0.9 }, "Y", 0.09, 1.46, METAL)
	put.Ball(BLUE, { x + 0.03, 2.42, 0.88 }, { 1.96, 0.62, 1.88 }, { 6, 0, 6 })
	put.Rod(BLUE, { x + 0.02, 2.32, 0.89 }, "Y", 0.22, 1.7)
	put.Ball(INK, { x, 1.95, 1.52 }, { 1.24, 0.13, 0.66 }, { 14, 0, 0 }, METAL)
	put.Rod(GOLD, { x, 2.42, 1.76 }, "Z", 0.12, 0.42, METAL)
	for i = 0, 2 do
		put.Box(GOLD, { x, 2.42, 1.78 }, { 0.36, 0.36, 0.1 }, { 0, 0, 30 * i }, METAL)
	end
	put.Ball(0xE23B3B, { x, 2.42, 1.86 }, { 0.18, 0.18, 0.1 })
	put.On("Chave")
	local kx, ky, kz = 1.02, 1.34, 0.98
	for i = 0, 7 do
		local a = math.rad(45 * i)
		put.Ball(GOLD, { kx + 0.2 * math.cos(a), ky - 0.22 + 0.2 * math.sin(a), kz }, { 0.16, 0.16, 0.12 }, nil, METAL)
	end
	put.Rod(GOLD, { kx, ky - 0.64, kz }, "Y", 0.5, 0.11, METAL)
	put.Box(GOLD, { kx + 0.13, ky - 0.84, kz }, { 0.2, 0.09, 0.09 }, nil, METAL)
	put.Box(GOLD, { kx + 0.11, ky - 0.68, kz }, { 0.15, 0.08, 0.09 }, nil, METAL)
end
-- as juntas dele (as mesmas da arte): o ponto em que cada rótulo gira
JailLook.Joints = {
	Corpo = { 0, 0, -0.3 }, Cabeca = { HEAD, 1.05, 0.5 }, OlhoE = { HEAD + 0.43, 1.53, 1.44 }, OlhoD = { HEAD - 0.43, 1.53, 1.44 },
	OrelhaE = { HEAD + 0.76, 1.86, 0.92 }, OrelhaD = { HEAD - 0.76, 1.86, 0.92 }, Rabo = { 0, 1, -1.8 }, Quepe = { HEAD, 2.02, 0.92 }, Chave = { 0.97, 1.34, 0.93 },
}

---------------------------------------------------------------------
-- As ferramentas
---------------------------------------------------------------------

local function spoon(put: any, handle: number, bowl: number, inside: number, material: string?, extra: ((any) -> ())?)
	put.On("Corpo")
	put.Rod(handle, { 0, 0.02, 0 }, "Y", 1.14, 0.17, material)
	put.Ball(handle, { 0, 0.58, 0 }, { 0.27, 0.27, 0.22 }, nil, material)
	put.Ball(bowl, { 0, -0.88, 0 }, { 0.62, 0.82, 0.24 }, nil, material)
	put.Ball(inside, { 0, -0.86, -0.08 }, { 0.46, 0.62, 0.14 }, nil, material)
	if extra then
		extra(put)
	end
end

built.ColherPau = function(put)
	spoon(put, 0xC98A4B, 0xD79A58, 0xA86A34, "Wood", function(p)
		p.Rod(0xF0503C, { 0, 0.42, 0 }, "Y", 0.14, 0.2)
	end)
end
built.ColherFerro = function(put)
	spoon(put, 0x9AA6BE, 0xB9C4D8, 0x7D889F, METAL, function(p)
		p.Rod(0x2F7BE8, { 0, 0.36, 0 }, "Y", 0.34, 0.21)
	end)
end
built.ColherOuro = function(put)
	spoon(put, 0xFFC634, 0xFFD65A, 0xE59A1C, METAL, function(p)
		p.Ball(0xE23B3B, { 0, 0.6, -0.08 }, { 0.16, 0.16, 0.12 })
	end)
end
built.ColherDiamante = function(put)
	spoon(put, 0x7FE3F7, 0xB6F2FF, 0x58C4E6, METAL, function(p)
		p.Box(0xE8FCFF, { 0, 0.68, 0 }, { 0.26, 0.26, 0.26 }, { 45, 0, 45 }, METAL)
		p.Rod(0xFFC634, { 0, 0.44, 0 }, "Y", 0.1, 0.22, METAL)
	end)
end

built.Serrote = function(put)
	put.On("Corpo")
	put.Box(0xC98A4B, { 0, 0, 0.02 }, { 0.2, 0.64, 0.3 }, { -14, 0, 0 }, "Wood")
	put.Rod(0xC98A4B, { 0, 0.34, -0.02 }, "X", 0.2, 0.34, "Wood")
	put.Rod(0xC98A4B, { 0, -0.33, 0.08 }, "X", 0.2, 0.34, "Wood")
	put.Rod(0xF0503C, { 0, 0, 0.02 }, "X", 0.22, 0.2)
	put.Box(0xD3DAE8, { 0, 0.1, -1.16 }, { 0.06, 0.44, 2.1 }, { 3, 0, 0 }, METAL)
	put.Rod(0xAEB8CC, { 0, 0.34, -1.12 }, "Z", 2.0, 0.12, METAL)
	for i = 0, 9 do
		put.Box(0xD3DAE8, { 0, -0.13 + 0.011 * i, -0.28 - 0.2 * i }, { 0.06, 0.15, 0.15 }, { 45, 0, 0 }, METAL)
	end
end

built.VaraAnzol = function(put)
	put.On("Corpo")
	put.Rod(0xD9A25A, { 0, 0, -1.0 }, "Z", 3.0, 0.16, "Wood")
	put.Rod(0xC2873F, { 0, 0.02, -3.4 }, "Z", 2.4, 0.11, "Wood")
	for _, z in { 0.1, -0.9, -2.3 } do
		put.Rod(0xF0503C, { 0, 0, z }, "Z", 0.16, 0.2)
	end
	put.Rod(STEEL, { 0, -0.08, -4.6 }, "Y", 0.24, 0.05, METAL)
	for i = 0, 4 do -- o anzol
		local a = math.rad(180 + 50 * i)
		put.Ball(STEEL, { 0, -0.24 + 0.13 * math.sin(a), -4.73 - 0.13 * math.cos(a) }, { 0.08, 0.1, 0.1 }, nil, METAL)
	end
end

built.ChaveDelegacia = function(put)
	put.On("Corpo")
	for i = 0, 11 do
		local a = math.rad(30 * i)
		put.Ball(GOLD, { 0.3 * math.cos(a), -0.3 + 0.3 * math.sin(a), 0 }, { 0.2, 0.2, 0.17 }, nil, METAL)
	end
	put.Rod(GOLD, { 0, -0.98, 0 }, "Y", 0.84, 0.16, METAL)
	put.Rod(GOLD, { 0, -0.66, 0 }, "Y", 0.12, 0.28, METAL)
	put.Box(GOLD, { 0.2, -1.3, 0 }, { 0.32, 0.14, 0.14 }, nil, METAL)
	put.Box(GOLD, { 0.17, -1.06, 0 }, { 0.24, 0.12, 0.14 }, nil, METAL)
end

built.TampaFlor = function(put)
	tile(put, "Corpo", 0, 0, false)
	put.Rod(0x3FAE5A, { 0, 0.62, 0 }, "Y", 0.9, 0.12)
	for _, s in { -1, 1 } do
		put.Ball(0x56C46E, { s * 0.24, 0.46, 0 }, { 0.46, 0.14, 0.24 }, { 0, 0, s * 26 })
	end
	for i = 0, 5 do
		local a = math.rad(60 * i)
		put.Ball(if i % 2 == 0 then 0xFF7FB0 else 0xFF9CC4, { 0.27 * math.cos(a), 1.16 + 0.27 * math.sin(a), 0.02 }, { 0.36, 0.36, 0.14 })
	end
	put.Ball(0xFFD23F, { 0, 1.16, 0 }, { 0.32, 0.32, 0.26 })
end

local ready: { [string]: { Piece } } = {}

function JailLook.Get(name: string): { Piece }?
	if not ready[name] and built[name] then
		local out, put = maker()
		built[name](put)
		ready[name] = out
	end
	return ready[name]
end

return JailLook
