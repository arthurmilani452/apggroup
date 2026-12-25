--[[
	MalaLook: a oficina do Zé Gazua em peças simples (bola, bloco e cilindro), para quando o modelo ainda não está no jogo (ID 0 no Config.Models).
	Puro: só números. O frame e os rótulos são os dos modelos do Blender (art/blender/Malas.py): a origem no chão (ou na base), a frente = -Z, X para a
	direita, Y para cima; o rótulo diz com que peça cada uma se mexe (Corpo, Tampa, Cadeado1, OrelhaE...). Quem monta é o MalaModel; as fotos de estudo
	(tools/preview/mala.py) desenham as mesmas peças.
	  • MalaLook.Get(name) -> { { Label, Shape, Color, At = { x, y, z }, Size = { x, y, z }, Turn = { x, y, z } em graus, Material? } } ou nil
	Shape: "Ball" (esticada pelo Size), "Block" ou "Cylinder" (deitado em X, como o do Roblox).
	As três peças da VINGANÇA (RevengeWorld) moram aqui também: é o mesmo jeito de montar.
]]
local MalaLook = {}

export type Piece = { Label: string, Shape: string, Color: number, At: { number }, Size: { number }, Turn: { number }, Material: string? }

local METAL, NEON, GLASS = "Metal", "Neon", "Glass"
local INK, WHITE, CREAM, GOLD, STEEL = 0x2B2D48, 0xFFFFFF, 0xFFF4E2, 0xFFC634, 0xC9D1E4

-- { rótulo } e as três formas, cada uma pelo meio dela
local function maker(): ({ Piece }, any)
	local out: { Piece } = {}
	local label, lift = "Corpo", 0
	local put = {}
	local function add(shape: string, color: number, at: { number }, size: { number }, turn: { number }?, material: string?)
		table.insert(out, { Label = label, Shape = shape, Color = color, At = { at[1], at[2] + lift, at[3] }, Size = size, Turn = turn or { 0, 0, 0 }, Material = material })
	end
	function put.On(name: string)
		label = name
	end
	function put.Up(y: number) -- daqui em diante, tudo mais alto
		lift = y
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
	-- um caixote de cantos redondos (vistos de frente): r = o raio; up / down = quais cantos
	function put.Pad(color: number, at: { number }, size: { number }, r: number, up: boolean, down: boolean, material: string?)
		local x, y, z, w, h, d = at[1], at[2], at[3], size[1], size[2], size[3]
		local top, bottom = if up then r else 0, if down then r else 0
		put.Box(color, { x, y + (bottom - top) / 2, z }, { w, h - top - bottom, d }, nil, material)
		for _, side in { { up, 1 }, { down, -1 } } do
			if side[1] then
				local cy = y + (side[2] :: number) * (h / 2 - r)
				put.Box(color, { x, y + (side[2] :: number) * (h / 2 - r / 2), z }, { w - 2 * r, r, d }, nil, material)
				for _, s in { -1, 1 } do
					put.Rod(color, { x + s * (w / 2 - r), cy, z }, "Z", d, 2 * r, material)
				end
			end
		end
	end
	return out, put
end
MalaLook.Maker = maker -- o TunnelLook desenha com as mesmas formas

local built: { [string]: (any) -> () } = {}

---------------------------------------------------------------------
-- As quatro malas (em pé, a origem no meio da base; a dobradiça em Config.Malas.Hinge)
---------------------------------------------------------------------

local function lock(put: any, n: number, x: number, z: number, y: number, color: number, face: number)
	put.On("Cadeado" .. n)
	put.Rod(STEEL, { x, y - 0.02, z }, "Z", 0.09, 0.36, METAL)
	put.Rod(color, { x, y - 0.25, z }, "Z", 0.2, 0.44, METAL)
	put.Rod(face, { x, y - 0.25, z - 0.05 }, "Z", 0.16, 0.3)
	put.Ball(INK, { x, y - 0.22, z - 0.13 }, { 0.11, 0.11, 0.06 })
	put.Box(INK, { x, y - 0.31, z - 0.13 }, { 0.05, 0.12, 0.04 })
end

-- skin = { corpo, escuro, claro, ferragem, luz }; w, seam (a altura da fresta), top (a da tampa), d (fundo)
local function case(put: any, skin: { number }, w: number, seam: number, top: number, d: number, material: string?)
	local body, dark, light, trim, glow = skin[1], skin[2], skin[3], skin[4], skin[5]
	put.On("Corpo")
	put.Pad(body, { 0, seam / 2, 0 }, { w, seam, d }, 0.2, false, true, material)
	put.Ball(light, { 0, seam * 0.52, 0 }, { w * 0.9, seam * 0.86, d + 0.14 }, nil, material)
	put.Box(trim, { 0, seam - 0.04, 0 }, { w + 0.05, 0.08, d + 0.05 }, nil, METAL)
	for _, s in { -1, 1 } do
		put.Ball(dark, { s * (w / 2 - 0.12), 0.13, -d / 2 + 0.1 }, { 0.38, 0.38, 0.34 })
		put.Ball(dark, { s * (w / 2 - 0.12), 0.13, d / 2 - 0.1 }, { 0.38, 0.38, 0.34 })
	end
	put.On("Brilho")
	put.Box(glow, { 0, seam + 0.025, 0 }, { w - 0.08, 0.05, d - 0.06 }, nil, NEON)
	put.On("Tampa")
	local high = top - seam - 0.05
	put.Pad(body, { 0, seam + 0.05 + high / 2, 0 }, { w, high, d }, math.min(0.2, high / 2), true, false, material)
	put.Ball(light, { 0, seam + 0.05 + high * 0.46, 0 }, { w * 0.86, high * 0.86, d + 0.1 }, nil, material)
	put.Box(trim, { 0, seam + 0.09, 0 }, { w + 0.05, 0.08, d + 0.05 }, nil, METAL)
	for _, s in { -1, 1 } do
		put.Ball(dark, { s * (w / 2 - 0.12), top - 0.12, -d / 2 + 0.1 }, { 0.36, 0.36, 0.32 })
		put.Ball(dark, { s * (w / 2 - 0.12), top - 0.12, d / 2 - 0.1 }, { 0.36, 0.36, 0.32 })
	end
	put.On("Alca")
	for _, s in { -1, 1 } do
		put.Rod(trim, { s * 0.34, top + 0.08, 0 }, "Y", 0.24, 0.14, METAL)
		put.Ball(dark, { s * 0.3, top + 0.21, 0 }, { 0.24, 0.24, 0.24 })
	end
	put.Rod(dark, { 0, top + 0.22, 0 }, "X", 0.6, 0.2)
end

built.MalaComum = function(put)
	case(put, { 0xB06A35, 0x6E3D20, 0xC98046, 0xE8B04A, 0xFFE9A8 }, 2.0, 0.62, 1.04, 0.86)
	-- as duas cintas de couro com a fivela, e o remendo costurado
	for _, s in { -1, 1 } do
		put.On("Corpo")
		put.Box(0x6E3D20, { s * 0.62, 0.3, 0 }, { 0.2, 0.56, 1.02 })
		put.Rod(0xE8B04A, { s * 0.62, 0.36, -0.52 }, "Z", 0.08, 0.3, METAL)
		put.On("Tampa")
		put.Box(0x6E3D20, { s * 0.62, 0.86, 0 }, { 0.2, 0.34, 0.98 })
	end
	put.On("Corpo")
	put.Box(0xF0503C, { 0.02, 0.2, -0.5 }, { 0.42, 0.26, 0.06 }, { 0, 0, 9 })
	lock(put, 1, 0, -0.52, 0.685, 0xE8B04A, 0xFFD77A)
end

built.MalaRara = function(put)
	case(put, { 0x2F86E8, 0x1B4FA8, 0x4FA0F4, 0xDCE4F2, 0x6FD2FF }, 2.0, 0.66, 1.08, 0.82, nil)
	put.On("Corpo")
	for _, y in { 0.2, 0.42 } do
		put.Rod(0xDCE4F2, { 0, y, -0.47 }, "X", 1.66, 0.09, METAL)
	end
	put.On("Tampa")
	put.Rod(0xDCE4F2, { 0, 0.9, -0.44 }, "X", 1.6, 0.09, METAL)
	lock(put, 1, 0.6, -0.5, 0.73, 0xDCE4F2, 0x8CC4FF)
	lock(put, 2, -0.6, -0.5, 0.73, 0xDCE4F2, 0x8CC4FF)
end

-- os elos das duas correntes da Épica: { x, y, z, de frente? }, de cima para baixo, os mesmos lugares que a cena arrebenta um por um
MalaLook.Links = {}
for _, x in { 0.5, -0.5 } do
	for i, v in { { 1.14, -0.12 }, { 1.02, -0.36 }, { 0.79, -0.5 }, { 0.52, -0.52 }, { 0.24, -0.48 } } do
		table.insert(MalaLook.Links, { x, v[1], v[2], if i % 2 == 1 then 1 else 0 })
	end
end

built.MalaEpica = function(put)
	case(put, { 0x8A45E8, 0x4B1F96, 0xA264F5, 0xFF4FC3, 0xE06BFF }, 2.0, 0.66, 1.14, 0.88)
	-- a mala bicho: os olhos amarelos e os dentes na fresta
	put.On("Tampa")
	for _, s in { -1, 1 } do
		put.Ball(0xFFE14D, { s * 0.36, 0.98, -0.44 }, { 0.34, 0.26, 0.16 }, { 0, 0, s * 14 })
		put.Ball(INK, { s * 0.33, 0.97, -0.52 }, { 0.1, 0.2, 0.06 })
	end
	for i = -2, 2 do
		put.Box(WHITE, { i * 0.24, 0.72, -0.47 }, { 0.13, 0.13, 0.05 }, { 0, 0, 45 })
	end
	put.On("Corrente")
	for _, v in MalaLook.Links do
		put.Rod(STEEL, { v[1], v[2], v[3] - 0.03 }, "Z", 0.1, if v[4] == 1 then 0.3 else 0.16, METAL, 0.32)
		put.Rod(0x4B1F96, { v[1], v[2], v[3] - 0.045 }, "Z", 0.1, if v[4] == 1 then 0.14 else 0.05, nil, 0.16)
	end
	lock(put, 1, 0.8, -0.54, 0.725, 0xFFC634, 0xFF4FC3)
	lock(put, 2, 0, -0.54, 0.725, 0xFFC634, 0xFF4FC3)
	lock(put, 3, -0.8, -0.54, 0.725, 0xFFC634, 0xFF4FC3)
end

built.MalaLendaria = function(put)
	case(put, { 0xFFC634, 0xE08E1E, 0xFFDA66, 0xFFF0A0, 0xFFF0A0 }, 2.06, 0.6, 1.18, 0.92, nil)
	put.On("Tampa")
	-- o olho mágico, com a pálpebra de ouro, e os rubis
	put.Ball(WHITE, { 0, 0.95, -0.42 }, { 0.5, 0.36, 0.26 })
	put.Ball(0x37C6A8, { 0, 0.95, -0.52 }, { 0.24, 0.26, 0.12 })
	put.Ball(INK, { 0, 0.95, -0.57 }, { 0.12, 0.14, 0.07 })
	put.Rod(0xE08E1E, { 0, 1.1, -0.45 }, "X", 0.5, 0.12, METAL)
	for _, s in { -1, 1 } do
		put.Ball(0xE8264F, { s * 0.62, 0.95, -0.46 }, { 0.2, 0.2, 0.12 })
	end
	put.On("Corpo")
	put.Box(0x8A1238, { 0, 0.28, -0.48 }, { 1.2, 0.2, 0.05 })
	put.Ball(0xE8264F, { 0, 0.16, -0.5 }, { 0.2, 0.2, 0.14 })
	for _, x in { -0.35, 0.35 } do
		put.Ball(0xFFF0A0, { x, 0.16, -0.5 }, { 0.14, 0.14, 0.1 }, nil, METAL)
	end
	lock(put, 1, 0.72, -0.54, 0.66, 0xFFC634, 0xE8264F)
	lock(put, 2, 0, -0.54, 0.66, 0xFFC634, 0xE8264F)
	lock(put, 3, -0.72, -0.54, 0.66, 0xFFC634, 0xE8264F)
end

-- uma curva gorda: bolas esticadas ao longo dela, bem encavaladas, para as emendas sumirem. path(u) = x, y e a grossura, com u de 0 a 1
local function curve(put: any, colors: { number }, count: number, stretch: number, path: (u: number) -> (number, number, number))
	for i = 0, count do
		local u = i / count
		local x, y, thick = path(u)
		local ax, ay = path(math.max(0, u - 0.02))
		local bx, by = path(math.min(1, u + 0.02))
		put.Ball(colors[i % #colors + 1], { x, y, -0.58 }, { thick * stretch, thick, thick * 0.8 }, { 0, 0, math.deg(math.atan2(by - ay, bx - ax)) })
	end
end

-- a lua gorda de touca listrada (a tranca da mala do amanhã). asleep e awake = as caras dela; com as duas, cada uma no seu rótulo (Sono e Acordada),
-- para aparecer uma de cada vez
local function moon(put: any, label: string, asleep: boolean, awake: boolean)
	local MOON, CAP = 0xFFE27A, 0xF0503C
	put.On(label)
	curve(put, { MOON }, 14, 1.5, function(u)
		local a = math.rad(50 + 260 * u)
		return 0.1 + 0.2 * math.cos(a), 0.29 + 0.2 * math.sin(a), 0.06 + 0.28 * math.sin(math.pi * u)
	end)
	-- a touca caída para o lado, com a barra gorda e o pompom
	curve(put, { CAP, CAP, WHITE }, 8, 1.1, function(u)
		return -0.05 + 0.13 * u + 0.27 * u * u, 0.51 + 0.36 * u - 0.38 * u * u, 0.3 - 0.19 * u
	end)
	put.Ball(WHITE, { -0.06, 0.45, -0.58 }, { 0.38, 0.12, 0.33 }, { 0, 0, 14 })
	put.Ball(WHITE, { 0.37, 0.46, -0.58 }, { 0.14, 0.14, 0.14 })
	for _, s in { -1, 1 } do -- a bochecha
		put.Ball(0xFF9D8A, { -0.09 + s * 0.095, 0.23, -0.69 }, { 0.075, 0.055, 0.04 })
	end
	if asleep then
		put.On(if awake then "Sono" else label)
		for _, s in { -1, 1 } do -- a pálpebra: o risco escuro que sobra embaixo de uma bola da cor dela
			put.Ball(INK, { -0.09 + s * 0.076, 0.3, -0.7 }, { 0.1, 0.075, 0.05 })
			put.Ball(MOON, { -0.09 + s * 0.076, 0.318, -0.705 }, { 0.12, 0.08, 0.06 })
		end
		put.Ball(INK, { -0.085, 0.19, -0.7 }, { 0.05, 0.055, 0.04 })
	end
	if awake then
		put.On(if asleep then "Acordada" else label)
		for _, s in { -1, 1 } do
			put.Ball(WHITE, { -0.09 + s * 0.072, 0.31, -0.69 }, { 0.12, 0.14, 0.06 })
			put.Ball(INK, { -0.09 + s * 0.066, 0.31, -0.725 }, { 0.06, 0.08, 0.03 })
		end
		put.Ball(0x8A2A3A, { -0.08, 0.19, -0.7 }, { 0.11, 0.08, 0.05 })
	end
end

-- a do AMANHÃ (Config.Tomorrow): a noite por fora, a janela redonda acesa (o vulto do achado quem põe lá é o MalaBench) e, na tranca, uma lua gorda
-- dormindo de touca. Sono = a cara dormindo, Acordada = a de olho aberto: uma de cada vez
built.MalaAmanha = function(put)
	local GLOW = 0xFFF0B0
	case(put, { 0x35459F, 0x1E2766, 0x4A5DC4, GOLD, GLOW }, 2.0, 0.52, 1.36, 0.86)
	local function star(x: number, y: number, z: number, r: number, color: number)
		put.Ball(color, { x, y, z }, { r * 2, r * 0.6, 0.07 })
		put.Ball(color, { x, y, z }, { r * 0.6, r * 2, 0.07 })
	end
	put.On("Corpo")
	star(-0.74, 0.36, -0.5, 0.11, GOLD)
	star(-0.5, 0.17, -0.51, 0.07, WHITE)
	star(0.7, 0.2, -0.5, 0.09, WHITE)
	star(0.6, 0.4, -0.51, 0.06, GOLD)
	put.On("Tampa")
	star(-0.68, 1.14, -0.48, 0.12, WHITE)
	star(-0.76, 0.82, -0.47, 0.07, GOLD)
	star(0.7, 1.02, -0.48, 0.13, GOLD)
	star(0.6, 0.76, -0.48, 0.06, WHITE)
	put.On("Janela")
	put.Rod(GOLD, { 0, 0.95, -0.42 }, "Z", 0.14, 0.8, METAL)
	put.Rod(0xFFC94F, { 0, 0.95, -0.43 }, "Z", 0.14, 0.66, NEON)
	-- a argola e a lua
	put.On("Cadeado1")
	put.Rod(STEEL, { 0, 0.58, -0.48 }, "Z", 0.08, 0.26, METAL)
	moon(put, "Cadeado1", true, true)
end

-- a lua sozinha: a do bilhete do amanhã (dormindo) e a de quem volta (acordada), na tela
built.LuaAmanha = function(put)
	moon(put, "Corpo", true, false)
end
built.LuaAcordada = function(put)
	moon(put, "Corpo", false, true)
end

-- a plaquinha com o nome do achado que vem na mala do amanhã, pendurada na beirada do tampo (MalaPose.Tag; a origem no meio da face)
built.MalaEtiqueta = function(put)
	put.On("Corpo")
	put.Pad(GOLD, { 0, 0, 0.03 }, { 2.34, 0.56, 0.06 }, 0.2, true, true, METAL)
	put.Pad(CREAM, { 0, 0, 0 }, { 2.24, 0.46, 0.06 }, 0.17, true, true)
	for _, s in { -1, 1 } do
		put.Ball(GOLD, { s * 0.96, 0.3, 0.03 }, { 0.14, 0.14, 0.14 }, nil, METAL)
	end
end

---------------------------------------------------------------------
-- O Zé Gazua (as juntas em Config.Malas.Ze)
---------------------------------------------------------------------

built.ZeGazua = function(put)
	local FUR, APRON, STRAP = 0x9AA6CC, 0xF0503C, 0xC93628
	put.On("Banquinho")
	put.Box(0xC98A4B, { 0, 0.42, 0.06 }, { 1.7, 0.16, 1.0 }, nil, "Wood")
	put.Box(0xD98A46, { 0, 1.12, 0.06 }, { 1.46, 1.25, 0.94 }, { 0, -3, 0 }, "Wood")
	put.Pad(0xFFC93D, { 0, 2.28, 0.06 }, { 1.4, 1.1, 0.86 }, 0.14, true, true)
	for _, x in { -0.58, 0.58 } do
		for _, z in { -0.4, 0.52 } do
			put.Rod(STEEL, { x, 0.2, z }, "Z", 0.24, 0.38, METAL)
		end
	end
	put.Up(1.6) -- em cima dos caixotes
	put.On("Corpo")
	for _, s in { -1, 1 } do
		put.Ball(INK, { s * 0.36, 1.38, -0.12 }, { 0.56, 0.38, 0.78 })
		put.Ball(FUR, { s * 0.34, 1.72, 0.06 }, { 0.58, 0.7, 0.6 })
	end
	put.Ball(FUR, { 0, 2.15, 0.05 }, { 1.52, 1.4, 1.1 })
	-- a camisa listrada e o avental com o bolsão das ferramentas
	for i, y in { 2.42, 2.66, 2.9, 3.12 } do
		put.Rod(if i % 2 == 0 then WHITE else INK, { 0, y, 0.05 }, "Y", 0.25, 1.46 - i * 0.14, nil, 1.08 - i * 0.1)
	end
	put.Ball(APRON, { 0, 2.1, -0.1 }, { 1.4, 1.36, 1.02 })
	put.Pad(APRON, { 0, 2.8, -0.44 }, { 0.72, 0.62, 0.14 }, 0.12, true, false)
	for _, s in { -1, 1 } do
		put.Rod(STRAP, { s * 0.4, 3.12, -0.1 }, "Z", 0.7, 0.13)
	end
	put.Pad(0xB9773A, { 0, 2.06, -0.62 }, { 0.98, 0.42, 0.12 }, 0.1, false, true)
	put.Rod(0x8A5426, { 0, 2.27, -0.63 }, "X", 1.02, 0.11)
	put.Rod(STEEL, { -0.3, 2.4, -0.62 }, "Y", 0.36, 0.1, METAL)
	put.Ball(STEEL, { -0.3, 2.62, -0.62 }, { 0.22, 0.22, 0.12 }, nil, METAL)
	put.Rod(0x37C6A8, { 0.02, 2.4, -0.64 }, "Y", 0.34, 0.15)
	put.Rod(0x2F7BE8, { 0.32, 2.38, -0.6 }, "Y", 0.32, 0.12)
	-- o rabo listrado, gordo, dando a volta por cima
	put.On("Rabo")
	for i, v in { { -0.55, 1.78, 0.5, 0.6 }, { -1.0, 1.86, 0.52, 0.74 }, { -1.3, 2.26, 0.5, 0.82 }, { -1.4, 2.74, 0.48, 0.84 }, { -1.36, 3.22, 0.48, 0.8 }, { -1.3, 3.66, 0.48, 0.7 }, { -1.34, 4.06, 0.5, 0.52 } } do
		put.Ball(if i % 2 == 0 then INK else FUR, { v[1], v[2], v[3] }, { v[4], v[4] * 0.86, v[4] * 0.9 })
	end
	for _, s in { -1, 1 } do
		put.On(if s < 0 then "BracoE" else "BracoD")
		put.Ball(INK, { s * 0.62, 3.06, 0.05 }, { 0.44, 0.42, 0.42 })
		put.Ball(WHITE, { s * 0.78, 2.98, 0.03 }, { 0.42, 0.42, 0.42 })
		put.Ball(INK, { s * 0.93, 2.89, 0 }, { 0.4, 0.4, 0.4 })
		put.Rod(FUR, { s * 0.92, 2.98, -0.2 }, "Z", 0.5, 0.28)
		put.Ball(INK, { s * 0.82, 3.1, -0.54 }, { 0.42, 0.44, 0.44 })
	end
	put.On("Cabeca")
	put.Ball(FUR, { 0, 4.02, 0.14 }, { 2.0, 1.56, 1.36 })
	for _, s in { -1, 1 } do
		put.Ball(CREAM, { s * 0.84, 3.62, 0.06 }, { 0.66, 0.5, 0.5 }, { 0, 0, s * 24 })
		put.Ball(CREAM, { s * 0.98, 3.92, 0.16 }, { 0.44, 0.36, 0.36 })
		put.Ball(INK, { s * 0.44, 4.06, -0.3 }, { 1.02, 0.78, 0.62 }, { 0, s * -14, s * -14 })
		put.Ball(CREAM, { s * 0.46, 4.49, -0.36 }, { 0.58, 0.17, 0.2 }, { 0, s * -20, s * -4 })
		put.Ball(FUR, { s * 0.18, 4.84, 0.04 }, { 0.26, 0.4, 0.26 }, { 0, 0, s * -22 })
	end
	put.Ball(FUR, { 0.02, 4.9, 0.08 }, { 0.28, 0.46, 0.28 })
	put.Ball(CREAM, { 0, 3.68, -0.36 }, { 0.96, 0.62, 0.78 })
	put.Ball(INK, { 0, 3.88, -0.68 }, { 0.36, 0.26, 0.24 })
	put.Ball(0x7A1F33, { 0, 3.55, -0.62 }, { 0.46, 0.24, 0.24 })
	put.Box(GOLD, { 0.12, 3.62, -0.735 }, { 0.1, 0.1, 0.05 }, nil, METAL)
	put.Box(WHITE, { -0.12, 3.62, -0.735 }, { 0.09, 0.09, 0.05 })
	for _, s in { -1, 1 } do
		put.On(if s < 0 then "OlhoE" else "OlhoD")
		put.Ball(WHITE, { s * 0.41, 4.14, -0.5 }, { 0.58, 0.64, 0.4 })
		put.Ball(INK, { s * 0.38, 4.12, -0.66 }, { 0.32, 0.36, 0.14 })
		put.Ball(WHITE, { s * 0.38 - 0.06, 4.19, -0.72 }, { 0.12, 0.13, 0.06 })
		put.On(if s < 0 then "OrelhaE" else "OrelhaD")
		put.Ball(FUR, { s * 0.76, 4.78, 0.14 }, { 0.62, 0.84, 0.32 }, { 0, 0, s * -26 })
		put.Ball(INK, { s * 0.76, 4.76, 0.0 }, { 0.4, 0.56, 0.16 }, { 0, 0, s * -26 })
	end
	put.On("Lanterna")
	put.Rod(0xFF8A2A, { 0, 4.44, 0.14 }, "Y", 0.18, 1.9, nil, 1.3)
	put.Rod(INK, { 0, 4.62, -0.5 }, "Z", 0.24, 0.46)
	put.Rod(STEEL, { 0, 4.62, -0.6 }, "Z", 0.12, 0.5, METAL)
	put.Ball(0xFFEB8A, { 0, 4.62, -0.64 }, { 0.36, 0.36, 0.16 }, nil, NEON)
end

---------------------------------------------------------------------
-- A bancada (largura 8, fundo 3,5, altura 11,7, o tampo em 2,9) e as ferramentas (a origem na pega, o cabo em Y, a ponta para cima)
---------------------------------------------------------------------

built.MalaBancada = function(put)
	local WOOD, DARK, RED = 0xC98A4B, 0x8A5426, 0xD8432F
	put.On("Corpo")
	put.Box(WOOD, { 0, 1.35, 0.98 }, { 7.3, 2.6, 1.6 }, nil, "Wood")
	put.Box(DARK, { 0, 0.14, 0.98 }, { 7.5, 0.28, 1.66 })
	put.Box(DARK, { 0, 2.75, 1.0 }, { 7.8, 0.3, 1.74 }, nil, "Wood")
	put.Rod(DARK, { 0, 2.75, 0.14 }, "X", 7.8, 0.3)
	for _, s in { -1, 1 } do
		put.Rod(DARK, { s * 3.66, 1.35, 0.24 }, "Y", 2.6, 0.42)
		put.Ball(GOLD, { s * 3.66, 2.52, 0.2 }, { 0.5, 0.34, 0.5 }, nil, METAL)
	end
	for _, x in { -2.7, 0, 2.7 } do -- a almofada de cada lugar
		put.Box(RED, { x, 2.9, 0.92 }, { 2.3, 0.06, 1.1 }, nil, "Fabric")
		put.Rod(GOLD, { x, 2.91, 0.36 }, "X", 2.36, 0.08, METAL)
	end
	-- dos lados, a porta do cofre e as gavetas; no meio, a placa com a moldura dourada
	put.Pad(0x1FA79A, { 3.0, 1.38, 0.17 }, { 1.36, 2.0, 0.16 }, 0.2, true, true)
	put.Rod(STEEL, { 3.0, 1.72, 0.05 }, "Z", 0.14, 0.56, METAL)
	put.Ball(GOLD, { 3.0, 0.98, 0.04 }, { 0.34, 0.34, 0.2 }, nil, METAL)
	put.On("Gaveta")
	for _, y in { 0.72, 1.38, 2.04 } do
		put.Pad(0xE5413B, { -3.0, y, 0.17 }, { 1.36, 0.58, 0.16 }, 0.12, true, true)
		put.Rod(STEEL, { -3.0, y + 0.04, 0.02 }, "X", 0.7, 0.1, METAL)
	end
	put.On("Moldura")
	put.Pad(GOLD, { 0, 1.52, 0.02 }, { 4.4, 1.46, 0.2 }, 0.26, true, true, METAL)
	put.On("Placa")
	put.Pad(0x232B52, { 0, 1.52, -0.08 }, { 4.14, 1.2, 0.12 }, 0.2, true, true)
	put.On("Painel")
	put.Box(0x2C5F78, { 0, 6.3, 3.14 }, { 7.5, 7.3, 0.12 })
	put.On("Moldura")
	for _, s in { -1, 1 } do
		put.Rod(WOOD, { s * 3.83, 5.1, 3.08 }, "Y", 10.2, 0.36)
	end
	put.Rod(WOOD, { 0, 2.68, 3.08 }, "X", 7.5, 0.3)
	put.Rod(DARK, { 0, 6.26, 3.04 }, "X", 6.9, 0.16)
	for _, y in { 7.4, 9.0 } do -- os oito pratos com o gancho
		for _, x in { -3, -1, 1, 3 } do
			put.Rod(0xE08E1E, { x, y, 3.05 }, "Z", 0.06, 1.54, METAL)
			put.Rod(0x1B3A52, { x, y, 3.03 }, "Z", 0.08, 1.36)
			put.Ball(GOLD, { x, y + 0.05, 2.9 }, { 0.17, 0.17, 0.24 }, nil, METAL)
		end
	end
	-- o letreiro: a testa do Zé, de orelha em pé, com o nome da oficina no meio
	put.On("Testa")
	put.Pad(0x9AA6CC, { 0, 10.4, 3.05 }, { 8.1, 1.2, 0.3 }, 0.42, true, true)
	for _, s in { -1, 1 } do
		put.Ball(0x9AA6CC, { s * 3.2, 11.25, 3.05 }, { 1.05, 0.95, 0.28 }, { 0, 0, s * -14 })
		put.Ball(INK, { s * 3.2, 11.2, 2.95 }, { 0.62, 0.6, 0.16 }, { 0, 0, s * -14 })
		put.Ball(INK, { s * 3.2, 10.42, 2.9 }, { 1.3, 0.96, 0.18 }, { 0, 0, s * -12 })
		put.Ball(WHITE, { s * 3.12, 10.42, 2.84 }, { 0.62, 0.62, 0.22 })
		put.Ball(INK, { s * 3.04, 10.36, 2.75 }, { 0.36, 0.36, 0.12 })
	end
	put.On("Letreiro")
	put.Pad(CREAM, { 0, 10.4, 2.9 }, { 4.8, 0.9, 0.12 }, 0.2, true, true)
end

built.GazuaFerro = function(put)
	put.Rod(0xF0503C, { 0, 0, 0 }, "Y", 0.5, 0.17)
	put.Ball(GOLD, { 0, -0.27, 0 }, { 0.22, 0.22, 0.22 }, nil, METAL)
	put.Rod(STEEL, { 0, 0.62, 0 }, "Y", 0.8, 0.075, METAL)
	put.Rod(STEEL, { 0, 1.02, -0.07 }, "Z", 0.2, 0.075, METAL)
end

built.GazuaMartelo = function(put)
	put.Rod(0xC98A4B, { 0, 0.2, 0 }, "Y", 1.0, 0.16)
	put.Rod(0xF0503C, { 0, -0.12, 0 }, "Y", 0.36, 0.2)
	put.Rod(STEEL, { 0, 0.76, 0 }, "Z", 0.66, 0.36, METAL)
	put.Ball(STEEL, { 0, 0.76, 0.32 }, { 0.32, 0.32, 0.3 }, nil, METAL)
	put.Rod(0xF0503C, { 0, 0.76, -0.33 }, "Z", 0.1, 0.42)
end

built.GazuaEstetoscopio = function(put) -- o disco que encosta na mala (a borracha até a orelha é da cena)
	put.Rod(STEEL, { 0, 0.02, -0.1 }, "Z", 0.14, 0.5, METAL)
	put.Rod(0x37C6A8, { 0, 0.02, -0.19 }, "Z", 0.06, 0.38)
	put.Ball(STEEL, { 0, 0.02, 0.02 }, { 0.22, 0.22, 0.2 }, nil, METAL)
end

---------------------------------------------------------------------
-- Os oito achados (a origem no meio da base; até 1,3 de lado) e a bolada (o prêmio de quando só sai dinheiro)
---------------------------------------------------------------------

built.AchadoMeiaDaSorte = function(put)
	local colors = { 0xFF5F8F, CREAM, 0x37C6A8, CREAM, 0xFF5F8F }
	for i, color in colors do
		put.Rod(color, { 0.2, 1.24 - i * 0.15, 0 }, "Y", 0.17, 0.5 + 0.02 * i, "Fabric", 0.4)
	end
	put.Ball(0xFF5F8F, { 0.18, 0.36, 0 }, { 0.62, 0.62, 0.46 }, nil, "Fabric")
	put.Ball(CREAM, { -0.16, 0.26, 0 }, { 0.78, 0.46, 0.44 }, nil, "Fabric")
	put.Ball(0xF2B78A, { -0.5, 0.29, -0.05 }, { 0.3, 0.28, 0.28 }) -- o dedão pelo furo
	put.Ball(0xFFE3CE, { -0.6, 0.35, -0.08 }, { 0.1, 0.12, 0.16 })
end

built.AchadoCanecaDoChefe = function(put)
	put.Rod(0xFFFFFF, { 0, 0.52, 0 }, "Y", 1.0, 0.9)
	put.Rod(0xF0503C, { 0, 0.52, 0 }, "Y", 0.34, 0.92)
	put.Rod(0x5B3222, { 0, 1.0, 0 }, "Y", 0.06, 0.78)
	put.Rod(0xFFFFFF, { 0.55, 0.54, 0 }, "Z", 0.17, 0.66)
	put.Rod(0xFFE9C9, { 0.57, 0.54, 0 }, "Z", 0.18, 0.4)
	for _, s in { -1, 1 } do -- a cara do chefe: os óculos e o bigode
		put.Ball(INK, { s * 0.17, 0.62, -0.42 }, { 0.26, 0.2, 0.12 })
		put.Ball(INK, { s * 0.12, 0.42, -0.45 }, { 0.26, 0.12, 0.1 }, { 0, 0, s * 12 })
	end
end

built.AchadoDentaduraDeOuro = function(put)
	for _, y in { 0.2, 0.86 } do
		local up = if y > 0.5 then 1 else -1
		put.Ball(0xFF7A95, { 0, y + up * 0.04, 0.06 }, { 1.24, 0.42, 0.96 })
		for i = -2, 2 do
			put.Ball(GOLD, { i * 0.21, y - up * 0.18, -0.36 + math.abs(i) * 0.06 }, { 0.22, 0.32, 0.22 }, nil, METAL)
		end
	end
	put.Ball(0x9B2A4A, { 0, 0.53, 0.3 }, { 0.9, 0.7, 0.4 })
end

built.AchadoPatoReal = function(put)
	put.Ball(0xFFD42E, { 0, 0.34, 0.08 }, { 0.94, 0.68, 1.1 })
	put.Ball(0xFFD42E, { 0, 0.52, 0.58 }, { 0.34, 0.3, 0.4 }, { -35, 0, 0 })
	put.Ball(0xFFD42E, { 0, 0.82, -0.2 }, { 0.64, 0.62, 0.62 })
	put.Ball(0xFF7A1F, { 0, 0.76, -0.54 }, { 0.36, 0.15, 0.34 })
	for _, s in { -1, 1 } do
		put.Ball(INK, { s * 0.17, 0.92, -0.45 }, { 0.12, 0.16, 0.09 })
		put.Ball(0xFFBE1A, { s * 0.42, 0.38, 0.14 }, { 0.2, 0.4, 0.64 }, { 0, 0, s * 12 })
	end
	put.Rod(GOLD, { 0, 1.13, -0.18 }, "Y", 0.14, 0.42, METAL)
	for i = 0, 3 do
		local a = math.rad(45 + i * 90)
		put.Ball(if i % 2 == 0 then 0xE8264F else 0x37C6A8, { 0.17 * math.sin(a), 1.23, -0.18 + 0.17 * math.cos(a) }, { 0.13, 0.17, 0.13 })
	end
end

built.AchadoPerucaDoPrefeito = function(put)
	local HAIR, SHADE = 0x8A4B22, 0x6E3816
	put.Ball(HAIR, { 0, 0.52, 0.05 }, { 1.16, 0.86, 1.04 })
	put.Ball(SHADE, { 0, 0.26, 0.1 }, { 1.2, 0.5, 1.02 })
	-- o topete penteado para o lado, com a onda na testa
	put.Ball(0xA8622F, { -0.2, 0.9, -0.24 }, { 0.92, 0.4, 0.7 }, { 0, 14, 16 })
	put.Ball(HAIR, { 0.3, 0.76, -0.34 }, { 0.56, 0.42, 0.5 }, { 0, 0, -24 })
	put.Ball(0xA8622F, { -0.5, 0.64, -0.3 }, { 0.34, 0.5, 0.42 })
	for _, s in { -1, 1 } do
		put.Ball(SHADE, { s * 0.52, 0.22, -0.08 }, { 0.26, 0.5, 0.36 })
	end
	put.Rod(0xFF5F8F, { 0.46, 0.72, -0.5 }, "X", 0.3, 0.09) -- a etiqueta do preço esquecida
end

built.AchadoChuleEngarrafado = function(put)
	put.Rod(0xCDF0FF, { 0, 0.5, 0 }, "Y", 0.94, 0.98, GLASS)
	put.Ball(0x7BE04A, { 0.02, 0.3, 0 }, { 0.82, 0.5, 0.82 })
	put.Ball(0x9BF06A, { -0.14, 0.58, 0.04 }, { 0.5, 0.44, 0.5 })
	put.Ball(0xB6FF8A, { 0.16, 0.76, -0.04 }, { 0.34, 0.3, 0.34 })
	put.Rod(0xC98A4B, { 0, 1.08, 0 }, "Y", 0.24, 0.74)
	put.Rod(0xF0503C, { 0, 0.99, 0 }, "Y", 0.1, 1.0)
	put.Pad(CREAM, { 0, 0.46, -0.48 }, { 0.6, 0.42, 0.06 }, 0.1, true, true)
	for _, s in { -1, 1 } do -- a cara de nojo do rótulo
		put.Ball(INK, { s * 0.13, 0.52, -0.52 }, { 0.1, 0.05, 0.04 }, { 0, 0, s * 20 })
	end
	put.Ball(0x7BE04A, { 0.03, 0.37, -0.52 }, { 0.16, 0.13, 0.05 })
end

built.AchadoOvoFritoDeCristal = function(put)
	for _, v in { { 0, 0, 1.14, 0.9 }, { -0.34, 0.14, 0.7, 0.62 }, { 0.36, -0.12, 0.66, 0.66 }, { 0.12, 0.3, 0.66, 0.56 } } do
		put.Ball(0xE4FBFF, { v[1], 0.62 + v[2], 0.02 }, { v[3], v[4], 0.26 }, nil, GLASS)
	end
	put.Ball(0xFFB400, { 0.02, 0.62, -0.12 }, { 0.54, 0.54, 0.4 })
	put.Ball(0xFFE27A, { -0.08, 0.73, -0.3 }, { 0.18, 0.14, 0.08 }, nil, NEON)
	put.Ball(WHITE, { 0.4, 0.86, -0.12 }, { 0.12, 0.12, 0.08 }, nil, NEON)
end

built.AchadoCoxinhaDeDiamante = function(put)
	local ICE, PALE = 0x7FE3FF, 0xC8F6FF
	put.Ball(ICE, { 0, 0.42, 0 }, { 0.98, 0.84, 0.98 }, nil, GLASS)
	put.Ball(PALE, { 0, 0.7, 0 }, { 0.72, 0.64, 0.72 }, nil, GLASS)
	put.Ball(ICE, { 0, 0.94, 0 }, { 0.44, 0.52, 0.44 }, nil, GLASS)
	put.Ball(PALE, { 0, 1.16, 0 }, { 0.2, 0.34, 0.2 }, nil, GLASS)
	for i = 0, 4 do -- as facetas que brilham
		local a = math.rad(i * 72 + 20)
		put.Box(WHITE, { 0.38 * math.sin(a), 0.44 + 0.12 * (i % 2), 0.38 * math.cos(a) }, { 0.16, 0.16, 0.16 }, { 45, i * 72, 45 }, GLASS)
	end
	put.Pad(GOLD, { 0, 0.06, 0 }, { 0.8, 0.12, 0.8 }, 0.05, true, true, METAL)
end

built.MalaBolada = function(put)
	for i, v in { { 0, 0.17, 0, 0 }, { 0.04, 0.5, 0.02, 6 }, { -0.03, 0.83, 0, -5 } } do
		put.Box(if i % 2 == 0 then 0x5AD67D else 0x46C96B, { v[1], v[2], v[3] }, { 1.24, 0.3, 0.7 }, { 0, v[4], 0 })
		put.Box(0xD8F7C8, { v[1], v[2] + 0.155, v[3] }, { 0.5, 0.02, 0.42 }, { 0, v[4], 0 })
		put.Box(0xFFF1C9, { v[1], v[2], v[3] }, { 0.26, 0.32, 0.73 }, { 0, v[4], 0 })
	end
	put.Rod(GOLD, { 0.1, 1.02, -0.05 }, "Y", 0.1, 0.44, METAL)
end

---------------------------------------------------------------------
-- As três peças da VINGANÇA (art/blender/Vinganca.py; quem usa é o RevengeWorld). A origem do cartaz e da marca é o meio das costas, e a do
-- carimbo o meio da borracha, com o cabo para cima
---------------------------------------------------------------------

built.CartazProcurado = function(put)
	put.On("Madeira")
	for i, v in { { -0.78, 0.02, 0.78, 2.94, 0xB07A44 }, { 0, -0.03, 0.76, 3.02, 0xC08A52 }, { 0.78, 0.04, 0.78, 2.9, 0xA8713C } } do
		put.Pad(v[5], { v[1], v[2], -0.09 }, { v[3], v[4], if i == 2 then 0.18 else 0.16 }, 0.1, true, true)
	end
	put.On("Papel")
	put.Pad(0xD9BC82, { 0.06, -0.04, -0.195 }, { 2.02, 2.62, 0.04 }, 0.1, true, true) -- a folha de baixo, torta
	put.Pad(0xF6E6C0, { 0, 0.05, -0.23 }, { 2, 2.5, 0.04 }, 0.1, true, false)
	for i = 0, 5 do -- a beirada rasgada
		put.Box(0xF6E6C0, { -0.83 + i * 0.332, -1.2 - 0.03 * (i % 2), -0.23 }, { 0.235, 0.235, 0.038 }, { 0, 0, 45 })
	end
	put.On("Foto")
	put.Box(0xCFA672, { 0, 0.26, -0.254 }, { 1.12, 1.12, 0.02 })
	put.On("Prego")
	for _, s in { -1, 1 } do
		put.Rod(0x6E7688, { s * 0.84, 1.16, -0.27 }, "Z", 0.08, 0.2, METAL)
		put.Ball(0xC9D1E4, { s * 0.84, 1.16, -0.31 }, { 0.19, 0.19, 0.09 }, nil, METAL)
	end
end

built.CarimboGigante = function(put)
	put.On("Sola") -- a borracha
	put.Pad(0x2B2D48, { 0, 0.09, 0 }, { 2.1, 0.18, 1.24 }, 0.05, true, true)
	put.On("Base") -- a cor do carimbo da pessoa
	put.Pad(0xB0703A, { 0, 0.42, 0 }, { 2.3, 0.5, 1.4 }, 0.16, true, true)
	put.Pad(0xB0703A, { 0, 0.78, 0 }, { 1.5, 0.3, 1 }, 0.14, true, false)
	put.On("Cabo")
	put.Rod(0xFFC634, { 0, 0.98, 0 }, "Y", 0.14, 0.66, METAL)
	put.Rod(0x8A5230, { 0, 1.28, 0 }, "Y", 0.6, 0.42)
	put.Ball(0x9C6038, { 0, 1.62, 0 }, { 0.62, 0.34, 0.62 })
	put.Ball(0xA9683C, { 0, 2.1, 0 }, { 0.98, 1, 0.98 })
	put.Ball(0xD79A68, { -0.2, 2.34, -0.26 }, { 0.3, 0.22, 0.2 })
end

built.MarcaCarimbo = function(put)
	put.On("Papel")
	put.Rod(0xF6E6C0, { 0, 0, -0.04 }, "Z", 0.08, 2.3)
	put.On("Tinta") -- o anel, na cor do carimbo da pessoa
	put.Rod(0xB0703A, { 0, 0, -0.055 }, "Z", 0.1, 2.14)
	put.On("Papel")
	put.Rod(0xF6E6C0, { 0, 0, -0.075 }, "Z", 0.1, 1.86)
	put.On("Prego")
	put.Ball(0xC9D1E4, { 0, 1.0, -0.13 }, { 0.2, 0.2, 0.1 }, nil, METAL)
end

local done: { [string]: { Piece } } = {}
function MalaLook.Get(name: string): { Piece }?
	if not done[name] and built[name] then
		local list, put = maker()
		built[name](put)
		done[name] = list
	end
	return done[name]
end

function MalaLook.Names(): { string }
	local out = {}
	for name in built do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

return MalaLook
