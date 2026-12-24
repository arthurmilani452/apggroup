--[[
	HomeRooms (ModuleScript em ReplicatedStorage > Shared): o salão de cada nível da casa em peças simples, para quando o modelo CasaDentro<n> não
	carregou. Puro, só números, no quadro do HomeLayout. Tem de parecer um lugar: chão, paredes com roupa, móveis, luzes e um lado de fora com horizonte
	atrás da abertura grande do fundo. Sem colisão (a do corpo é a do servidor).
	  HomeRooms.Parts(nível) -> { peça, ... }   peça = { Name, Kind = "Block" | "Ball" | "Cylinder" (deitado em X), At = { x, y, z }, Size, Color = 0xRRGGBB,
	                                            Material, Alpha, Turn = { x, y, z } em graus }
	  HomeRooms.Lights(nível) -> { { x, y, z, alcance, brilho, r, g, b }, ... }
	  HomeRooms.Moves(nível)  -> { [nome] = { x, y, z, eixo x, y, z } }   as peças Gira_ e Balanca_: o ponto e o eixo
	Os nomes que se mexem são os dos modelos: Gira_, Balanca_ e Pisca_. Frente_: a parede da porta, que some quando a câmera passa para trás dela.
]]

local HomeLayout = nil :: any
pcall(function()
	HomeLayout = require((script :: any).Parent:WaitForChild("HomeLayout"))
end)

local HomeRooms = {}

export type Piece = {
	Name: string, Kind: string, At: { number }, Size: { number }, Color: number, Material: string, Alpha: number, Turn: { number }?,
}

local R = if HomeLayout then HomeLayout.Room else { X0 = -26, X1 = 26, Z0 = -44, Z1 = 0, H = 20 }
local D = if HomeLayout then HomeLayout.Door else { W = 6, H = 8.5 }

type Pen = {
	box: (string, number, number, number, number, number, number, number, string?, number?) -> (),
	put: (string, string, { number }, { number }, number, string?, number?, { number }?) -> (),
	list: { Piece },
}

local function pen(): Pen
	local list = {}
	local function put(name: string, kind: string, at: { number }, size: { number }, color: number, material: string?, alpha: number?, turn: { number }?)
		table.insert(list, { Name = name, Kind = kind, At = at, Size = size, Color = color, Material = material or "SmoothPlastic", Alpha = alpha or 0, Turn = turn })
	end
	local function box(name: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, color: number, material: string?, alpha: number?)
		put(name, "Block", { (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 }, { x1 - x0, y1 - y0, z1 - z0 }, color, material, alpha)
	end
	return { box = box, put = put, list = list }
end

local UP = { 0, 0, 90 } -- o cilindro em pé

---------------------------------------------------------------------
-- O que as quatro têm: a casca, o palco e o tapete, cada uma com a sua roupa
---------------------------------------------------------------------

local function shell(p: Pen, s: any)
	-- o chão, com as juntas, e o tapete da porta ao palco
	p.box("Piso", R.X0 - 1, R.X1 + 1, -1, 0, R.Z0 - 0.5, R.Z1 + 1, s.Floor, s.FloorMaterial)
	if s.Joint then
		for i = 1, 12 do
			p.box("Junta", R.X0 + i * 4 - 0.06, R.X0 + i * 4 + 0.06, 0, 0.03, R.Z0, R.Z1, s.Joint)
		end
	end
	if s.Tile then
		for i = 0, 6 do
			for k = 0, 5 do
				if (i + k) % 2 == 0 then
					p.box("Ladrilho", R.X0 + i * 7.43, R.X0 + (i + 1) * 7.43, 0, 0.03, R.Z0 + k * 7.33, R.Z0 + (k + 1) * 7.33, s.Tile, s.FloorMaterial)
				end
			end
		end
	end
	p.box("Tapete", -3.3, 3.3, 0.03, 0.12, -32, -1.6, s.Rug, "Fabric")
	for _, x in { -3, 2.7 } do
		p.box("TapeteBarra", x, x + 0.3, 0.12, 0.15, -32, -1.6, s.RugEdge, "Fabric")
	end
	p.put("Capacho", "Block", { 0, 0.16, -3.2 }, { 5, 0.1, 2.4 }, s.Mat or 0x6B4A34, "Fabric")
	-- as paredes: a de baixo de outra cor, a faixa entre elas e o rodapé
	local cut, H = 6, R.H
	for _, side in { -1, 1 } do
		local x0 = if side < 0 then R.X0 - 1 else R.X1
		p.box("Parede", x0, x0 + 1, cut, H, R.Z0, R.Z1 + 1, s.Wall, s.WallMaterial)
		p.box("ParedeBaixa", x0, x0 + 1, 0, cut, R.Z0, R.Z1 + 1, s.Low, s.LowMaterial)
		local face = if side < 0 then R.X0 else R.X1 - 0.35
		p.box("Faixa", face, face + 0.35, cut - 0.25, cut + 0.25, R.Z0, R.Z1, s.Trim)
		p.box("Rodape", face, face + 0.35, 0, 0.8, R.Z0, R.Z1, s.Trim)
		for i = 0, 3 do -- as colunas, para a parede comprida não ficar lisa
			local z = R.Z0 + 1.2 + i * 13.6
			p.box("Coluna", if side < 0 then R.X0 else R.X1 - 0.9, if side < 0 then R.X0 + 0.9 else R.X1, 0, H, z - 0.8, z + 0.8, s.Trim)
		end
	end
	-- a parede da porta, com o vão, o batente e a luz da rua passando
	local half = D.W / 2
	for _, side in { -1, 1 } do
		local a, b = if side < 0 then R.X0 - 1 else half, if side < 0 then -half else R.X1 + 1
		p.box("Frente_Parede", a, b, cut, H, R.Z1, R.Z1 + 1, s.Wall, s.WallMaterial)
		p.box("Frente_Baixa", a, b, 0, cut, R.Z1, R.Z1 + 1, s.Low, s.LowMaterial)
		p.box("Frente_Batente", if side < 0 then -half - 0.7 else half, if side < 0 then -half else half + 0.7, 0, D.H + 0.7, R.Z1 - 0.35, R.Z1 + 1.1, s.Trim)
	end
	p.box("Frente_Verga", -half, half, D.H, H, R.Z1, R.Z1 + 1, s.Wall, s.WallMaterial)
	p.box("Frente_Batente", -half - 0.7, half + 0.7, D.H, D.H + 0.7, R.Z1 - 0.35, R.Z1 + 1.1, s.Trim)
	p.box("Frente_Luz", -half, half, 0, D.H, R.Z1 + 0.9, R.Z1 + 1, s.Street, "Neon", 0.15)
	-- a abertura grande do fundo: dois lados, a viga em cima e a moldura
	for _, side in { -1, 1 } do
		local a = if side < 0 then R.X0 - 1 else R.X1 - 2.4
		p.box("Fundo", a, a + 3.4, 0, H, R.Z0 - 1, R.Z0, s.Wall, s.WallMaterial)
		p.box("FundoMoldura", if side < 0 then R.X0 + 2.4 else R.X1 - 3.1, if side < 0 then R.X0 + 3.1 else R.X1 - 2.4, 0, 16.4, R.Z0 - 1.1, R.Z0 + 0.4, s.Trim)
	end
	p.box("FundoViga", R.X0 - 1, R.X1 + 1, 16.4, H, R.Z0 - 1, R.Z0, s.Wall, s.WallMaterial)
	p.box("FundoMoldura", R.X0 + 2.4, R.X1 - 2.4, 15.7, 16.4, R.Z0 - 1.1, R.Z0 + 0.4, s.Trim)
	-- o teto e as vigas
	p.box("Teto", R.X0 - 1, R.X1 + 1, H, H + 1, R.Z0 - 1, R.Z1 + 1, s.Ceiling, s.CeilingMaterial)
	for i = 0, 3 do
		local z = R.Z0 + 1.2 + i * 13.6
		p.box("Viga", R.X0, R.X1, H - 1.1, H, z - 0.7, z + 0.7, s.Beam or s.Trim, s.BeamMaterial)
	end
	-- o palco do cofre: dois degraus e a borda acesa
	p.box("Palco", -9, 9, 0, 0.8, -43.5, -32.5, s.Stage, s.StageMaterial)
	p.box("Degrau", -5, 5, 0, 0.4, -32.5, -31.3, s.Stage, s.StageMaterial)
	p.box("PalcoBorda", -9.1, 9.1, 0.5, 0.72, -32.52, -32.4, s.Edge, "Neon")
	p.put("PalcoTapete", "Cylinder", { 0, 0.84, -39 }, { 0.1, 10.4, 10.4 }, s.Rug, "Fabric", 0, UP)
end

-- as lâmpadas de fio (gambiarra), de um lado ao outro, com a barriga
local function bulbs(p: Pen, z: number, y: number, x0: number, x1: number, count: number, sag: number, colors: { number })
	for i = 0, count do
		local k = i / count
		local drop = 4 * k * (1 - k) * sag
		p.put("Lampada", "Ball", { x0 + (x1 - x0) * k, y - drop, z }, { 0.62, 0.62, 0.62 }, colors[i % #colors + 1], "Neon")
		if i < count then
			local k2 = (i + 1) / count
			local drop2 = 4 * k2 * (1 - k2) * sag
			local dx, dy = (x1 - x0) / count, drop - drop2
			p.put("Fio", "Block", { x0 + (x1 - x0) * (k + k2) / 2, y + 0.36 - (drop + drop2) / 2, z }, { math.sqrt(dx * dx + dy * dy), 0.09, 0.09 }, 0x2A2430, nil, 0, { 0, 0, math.deg(math.atan2(dy, dx)) })
		end
	end
end

-- o sofá, a mesinha, a televisão e o plano do próximo golpe na parede
local function living(p: Pen, s: any)
	p.box("Tapetinho", 11.5, 23.5, 0.03, 0.12, -25, -11, s.Round, "Fabric")
	p.box("Sofa", 11.4, 14.8, 0.5, 2, -23, -13, s.Sofa, "Fabric")
	p.box("SofaCostas", 10.6, 12, 0.5, 4.2, -23, -13, s.Sofa, "Fabric")
	for _, z in { -23.9, -13.1 } do
		p.box("SofaBraco", 10.8, 14.6, 0.5, 2.9, z, z + 1, s.Sofa, "Fabric")
	end
	for i, z in { -21, -18, -15 } do
		p.put("Almofada", "Block", { 12.5, 2.9, z }, { 0.7, 1.7, 1.7 }, s.Pillow[(i - 1) % #s.Pillow + 1], "Fabric", 0, { 45, 0, 12 })
	end
	p.put("Mesinha", "Cylinder", { 18.2, 1.5, -18 }, { 0.35, 4.4, 4.4 }, s.Table, s.TableMaterial, 0, UP)
	p.put("MesinhaPe", "Cylinder", { 18.2, 0.7, -18 }, { 1.4, 1, 1 }, s.Table, s.TableMaterial, 0, UP)
	for i, at in { { 17.6, -18.6 }, { 18.7, -17.4 }, { 18.4, -18.9 } } do
		p.put("Maco", "Block", { at[1], 1.9, at[2] }, { 1.1, 0.4, 0.6 }, if i == 2 then 0x3FB45F else 0x57C976, nil, 0, { 0, i * 37, 0 })
	end
	p.box("Rack", 23.6, 25.6, 0, 2, -23, -13, s.Table, s.TableMaterial)
	p.box("Televisao", 25, 25.5, 2.6, 8, -22.4, -13.6, 0x14172A)
	p.box("Pisca_Tela", 24.9, 25, 2.9, 7.7, -22.1, -13.9, s.Screen, "Neon", 0.25)
	-- o quadro do plano: a cortiça, a planta azul, as fotos e o barbante
	p.box("Quadro", 25.4, 25.7, 7.4, 13.6, -11, -2.2, 0xB98455, "Wood")
	p.box("Planta", 25.3, 25.42, 8.6, 12.6, -8.2, -3, 0x3C6FB4)
	for i, at in { { 9.2, -9.7 }, { 12.1, -9.4 }, { 10.6, -9.9 } } do
		p.box("Foto", 25.28, 25.4, at[1] - 0.65, at[1] + 0.65, at[2] - 0.6, at[2] + 0.6, if i == 2 then 0xF7E9C8 else 0xFFFFFF)
	end
	p.put("Barbante", "Block", { 25.24, 10.8, -7.4 }, { 0.07, 0.07, 4.8 }, 0xE23B3B, nil, 0, { 24, 0, 0 })
	p.put("Barbante", "Block", { 25.24, 11, -7 }, { 0.07, 0.07, 4.6 }, 0xE23B3B, nil, 0, { -16, 0, 0 })
end

local function plant(p: Pen, x: number, z: number, pot: number, leaf: number, size: number)
	p.put("Vaso", "Cylinder", { x, 0.9 * size, z }, { 1.8 * size, 1.9 * size, 1.9 * size }, pot, nil, 0, UP)
	for i, at in { { 0, 3.2, 0, 2.5 }, { 0.8, 2.6, 0.4, 1.8 }, { -0.8, 2.7, -0.3, 1.9 }, { 0.1, 4.2, 0.3, 1.7 } } do
		p.put("Folha", "Ball", { x + at[1] * size, at[2] * size, z + at[3] * size }, { at[4] * size, at[4] * size, at[4] * size }, if i % 2 == 0 then leaf + 0x0A120A else leaf, "Grass")
	end
end

-- a fila de prédios ou de casas do horizonte: { x, z, largura, altura, cor }, com as janelas acesas
local function town(p: Pen, rows: { { number } }, base: number, light: { number }, material: string?)
	for i, b in rows do
		p.box("Ceu_Casa", b[1] - b[3] / 2, b[1] + b[3] / 2, base, base + b[4], b[2] - b[3] * 0.4, b[2] + b[3] * 0.4, b[5], material)
		local face = b[2] + b[3] * 0.4 + 0.12
		local across, down = math.max(1, math.floor(b[3] / 4)), math.max(1, math.floor(b[4] / 5))
		for a = 1, across do
			for d = 1, math.min(down, 6) do
				if (a * 7 + d * 5 + i * 3) % 4 ~= 0 then
					p.put("Ceu_Janela", "Block", { b[1] + (a - (across + 1) / 2) * b[3] / across, base + b[4] - d * b[4] / (down + 0.6), face }, { b[3] / across * 0.42, math.min(2.4, b[4] / down * 0.42), 0.2 }, light[(a + d + i) % #light + 1], "Neon")
				end
			end
		end
	end
end

---------------------------------------------------------------------
-- 1. BARRACO MALANDRO: tijolo aparente, zinco, gambiarra e a laje no fim da tarde, com o morro inteiro acendendo
---------------------------------------------------------------------
local function shack(p: Pen)
	local s = {
		Floor = 0xA79E92, FloorMaterial = "Concrete", Joint = 0x8C8478, Rug = 0xC93F2E, RugEdge = 0xF2B441, Wall = 0xB4603F, WallMaterial = "Brick", Low = 0x2F8F86, LowMaterial = "SmoothPlastic",
		Trim = 0x7A5236, Ceiling = 0x8E979C, CeilingMaterial = "CorrodedMetal", Beam = 0x6E4A30, BeamMaterial = "Wood", Stage = 0x9A6B43, StageMaterial = "WoodPlanks", Edge = 0xFFB347,
		Street = 0xFFD9A0, Round = 0x2B5D8C, Sofa = 0x8A5A3C, Pillow = { 0xF2B441, 0xD8452F, 0x2F8F86 }, Table = 0x9C6B42, TableMaterial = "Wood", Screen = 0x2C7FB8,
	}
	shell(p, s)
	living(p, s)
	-- os caixotes de feira empilhados, o rádio e o botijão
	for i, at in { { 21, 1.1, -34 }, { 23.6, 1.1, -34.6 }, { 22.2, 3.3, -34.3 } } do
		p.put("Caixote", "Block", at, { 2.4, 2.1, 2.4 }, if i == 2 then 0xC08A55 else 0xB07B49, "WoodPlanks", 0, { 0, i * 9 - 12, 0 })
	end
	p.box("Radio", 21, 23.4, 4.4, 5.9, -34.9, -33.9, 0xD8452F)
	for _, x in { 21.6, 22.8 } do
		p.put("RadioAlto", "Cylinder", { x, 5.1, -33.85 }, { 0.2, 0.9, 0.9 }, 0x2A2430, nil, 0, { 0, 90, 0 })
	end
	p.put("Gira_Ventilador", "Block", { 0, 17.4, -20 }, { 7, 0.16, 1 }, 0xE8E2D4)
	p.put("Gira_Ventilador", "Block", { 0, 17.4, -20 }, { 1, 0.16, 7 }, 0xE8E2D4)
	p.put("VentiladorHaste", "Cylinder", { 0, 18.4, -20 }, { 2, 0.4, 0.4 }, 0x6B6F78, "Metal", 0, UP)
	bulbs(p, -30.5, 16.4, R.X0 + 1, R.X1 - 1, 11, 2.4, { 0xFFD27A, 0xFF8A5C, 0x8CE0C0 })
	-- a laje: o chão, a mureta de tijolo, a caixa d'água azul, a antena, a cadeira de praia e o varal
	p.box("Laje", -40, 40, -1, 0, -68, -44.5, 0xB3AA9E, "Concrete")
	p.box("Mureta", -40, 40, 0, 3, -69, -68, 0xB4603F, "Brick")
	p.box("MuretaCapa", -40, 40, 3, 3.4, -69.2, -67.8, 0xC9C1B4, "Concrete")
	p.box("CaixaBase", -23, -15, 0, 3, -62, -55, 0xB4603F, "Brick")
	p.put("CaixaAgua", "Cylinder", { -19, 5.8, -58.5 }, { 5.6, 7, 7 }, 0x2F7FC4, nil, 0, UP)
	p.put("CaixaTampa", "Cylinder", { -19, 8.9, -58.5 }, { 0.8, 7.4, 7.4 }, 0x3E93DA, nil, 0, UP)
	p.put("Antena", "Cylinder", { 23, 4.4, -61 }, { 0.5, 4.6, 4.6 }, 0xD9DCE2, "Metal", 0, { 0, 60, 35 })
	p.put("AntenaPe", "Cylinder", { 23.4, 2, -61.4 }, { 4, 0.4, 0.4 }, 0x8A8F9A, "Metal", 0, UP)
	for _, x in { 5, 19 } do
		p.put("VaralPau", "Cylinder", { x, 4.2, -56 }, { 8.4, 0.35, 0.35 }, 0x8A6A4A, "Wood", 0, UP)
	end
	p.box("VaralFio", 5, 19, 8, 8.08, -56.05, -55.95, 0xF4F1E6)
	for i, c in { 0xF25C54, 0xFFFFFF, 0xF7C948, 0x4FA3E0 } do
		p.put("Balanca_Roupa" .. i, "Block", { 4.4 + i * 3, 6.6, -56 }, { 2.1, 2.6, 0.14 }, c, "Fabric")
	end
	-- o morro: as casinhas umas em cima das outras, com as janelas acesas, os morros atrás e o sol
	town(p, {
		{ -58, -96, 16, 15, 0xC96B4A }, { -42, -92, 14, 11, 0xE0A458 }, { -27, -98, 15, 14, 0x7FA7A0 }, { -11, -93, 13, 9, 0xD97B5C }, { 5, -99, 15, 12, 0xE8C07A }, { 21, -94, 14, 10, 0xB65A44 },
		{ 37, -99, 16, 15, 0x86A9B8 }, { 54, -94, 15, 12, 0xD98F5A },
		{ -66, -124, 18, 30, 0xA95B49 }, { -48, -122, 16, 25, 0xD08A5A }, { -31, -126, 17, 29, 0xB9705A }, { -14, -122, 15, 20, 0x8FA39B }, { 14, -124, 16, 21, 0xC67E57 }, { 31, -122, 16, 27, 0xA8604E },
		{ 49, -126, 18, 33, 0xD39A66 }, { 68, -122, 17, 28, 0x9C5E54 },
	}, -14, { 0xFFD27A, 0xFFB255, 0xFFE9B0 })
	p.put("Ceu_Morro", "Ball", { -92, -30, -190 }, { 190, 130, 90 }, 0x8C5A66)
	p.put("Ceu_Morro", "Ball", { 96, -34, -196 }, { 210, 142, 90 }, 0x7C5068)
	p.put("Ceu_Morro", "Ball", { 6, -62, -210 }, { 260, 120, 90 }, 0xA86A66)
	p.put("Ceu_Sol", "Cylinder", { -34, 22, -240 }, { 1, 54, 54 }, 0xFFB45E, "Neon", 0, { 0, 90, 0 })
end

---------------------------------------------------------------------
-- 2. CASINHA DA VÓ: madeira cor de mel, papel de parede claro, cristaleira, relógio de pêndulo e o quintal de manhã
---------------------------------------------------------------------
local function granny(p: Pen)
	local s = {
		Floor = 0xC0905A, FloorMaterial = "WoodPlanks", Joint = 0xA6794A, Rug = 0xE27A86, RugEdge = 0xFFF1D8, Wall = 0xFBEFC9, WallMaterial = "SmoothPlastic", Low = 0x8CC2A4, LowMaterial = "WoodPlanks",
		Trim = 0xFFFAF0, Ceiling = 0xF4E6C4, CeilingMaterial = "WoodPlanks", Beam = 0xB98455, BeamMaterial = "Wood", Stage = 0xD2A269, StageMaterial = "WoodPlanks", Edge = 0xFFE3A0,
		Street = 0xE4F4FF, Round = 0xA7C9E8, Sofa = 0xD9687C, Pillow = { 0xFFF1D8, 0x8CC2A4, 0xF6C667 }, Table = 0xB07B49, TableMaterial = "Wood", Screen = 0x4B93C4, Mat = 0x4E9E78,
	}
	shell(p, s)
	living(p, s)
	-- as listras do papel de parede, os pratos pendurados e a cortina de renda da abertura
	for i = 0, 9 do
		p.box("Listra", R.X1 - 0.12, R.X1 - 0.05, 6.3, 18.6, R.Z0 + 3 + i * 4, R.Z0 + 4.4 + i * 4, 0xF6DFA6)
		p.box("Listra", R.X0 + 0.05, R.X0 + 0.12, 6.3, 18.6, R.Z0 + 3 + i * 4, R.Z0 + 4.4 + i * 4, 0xF6DFA6)
	end
	for i, c in { 0x6FA8DC, 0xE27A86, 0x8CC2A4 } do
		p.put("Prato", "Cylinder", { R.X1 - 0.3, 11.6, -36 + i * 3 }, { 0.25, 2.2, 2.2 }, 0xFFFFFF)
		p.put("PratoMeio", "Cylinder", { R.X1 - 0.42, 11.6, -36 + i * 3 }, { 0.1, 1.3, 1.3 }, c)
	end
	for _, side in { -1, 1 } do
		for i = 0, 3 do
			p.box("Balanca_Cortina", side * (22.4 - i * 1.3) - 0.55, side * (22.4 - i * 1.3) + 0.55, 0.4, 15.6, -43.3, -42.9, if i % 2 == 0 then 0xFFFFFF else 0xFBEFE6, "Fabric", 0.12)
		end
	end
	-- o relógio de pêndulo e a cristaleira
	p.box("Relogio", 21.6, 24.4, 0, 9.4, -39.6, -37.6, 0x9C6B42, "Wood")
	p.put("RelogioFace", "Cylinder", { 23, 7.7, -37.5 }, { 0.2, 2.1, 2.1 }, 0xFFF8E6, nil, 0, { 0, 90, 0 })
	p.put("Balanca_Pendulo", "Block", { 23, 4.4, -37.5 }, { 0.18, 3, 0.14 }, 0xE9B949, "Metal")
	p.put("Balanca_Pendulo", "Cylinder", { 23, 3, -37.45 }, { 0.16, 1, 1 }, 0xF7C948, "Metal", 0, { 0, 90, 0 })
	plant(p, 19.2, -40.4, 0xC96B4A, 0x4FA25E, 1.1)
	plant(p, -22.6, -40.4, 0xC96B4A, 0x5BB06A, 1.25)
	bulbs(p, -30.5, 16.6, R.X0 + 1, R.X1 - 1, 9, 1.6, { 0xFFE9B0, 0xFFF6DC })
	-- o quintal: a grama, a cerca branca, as duas árvores redondas, os canteiros, a mesa do café e o varal
	p.box("Grama", -60, 60, -1, 0, -78, -44.5, 0x7CC45E, "Grass")
	for i = 0, 5 do
		p.box("GramaFaixa", -60, 60, 0, 0.04, -78 + i * 6, -75 + i * 6, 0x8DD06C, "Grass")
	end
	p.box("Caminho", -3, 3, 0.02, 0.12, -78, -44.5, 0xE8D8B4, "Pebble")
	for i = 0, 22 do
		local x = -44 + i * 4
		if math.abs(x) > 3 then
			p.box("Cerca", x - 0.55, x + 0.55, 0, 4, -77.4, -77, 0xFFFFFF)
			p.put("CercaPonta", "Block", { x, 4, -77.2 }, { 0.8, 0.8, 0.4 }, 0xFFFFFF, nil, 0, { 0, 0, 45 })
		end
	end
	for _, y in { 1.2, 2.8 } do
		p.box("CercaRipa", -45, -3, y, y + 0.5, -77.7, -77.4, 0xF4F4F0)
		p.box("CercaRipa", 3, 45, y, y + 0.5, -77.7, -77.4, 0xF4F4F0)
	end
	for _, t in { { -20, -64, 1 }, { 22, -68, 1.15 }, { 39, -61, 0.8 } } do
		p.put("Tronco", "Cylinder", { t[1], 4 * t[3], t[2] }, { 8 * t[3], 1.8, 1.8 }, 0x8A5F3E, "Wood", 0, UP)
		for i, at in { { 0, 11, 0, 9 }, { 3.4, 9.4, 1, 6.6 }, { -3.4, 9.6, 0.6, 7 }, { 0.4, 14, 0, 6.4 } } do
			p.put("Copa", "Ball", { t[1] + at[1] * t[3], at[2] * t[3], t[2] + at[3] * t[3] }, { at[4] * t[3], at[4] * t[3], at[4] * t[3] }, if i % 2 == 0 then 0x6DBE5A else 0x57A84E, "Grass")
		end
	end
	for i = 0, 11 do
		local x = if i < 6 then -36 + i * 5 else 8 + (i - 6) * 5
		p.put("Moita", "Ball", { x, 0.6, -75 }, { 3.4, 2.4, 2.4 }, 0x57A84E, "Grass")
		p.put("Flor", "Ball", { x + 0.7, 1.7, -74.2 }, { 0.8, 0.8, 0.8 }, ({ 0xF25C54, 0xF7C948, 0xFFFFFF, 0xE27AC0 })[i % 4 + 1])
		p.put("Flor", "Ball", { x - 0.8, 1.5, -74 }, { 0.7, 0.7, 0.7 }, ({ 0xF7C948, 0xFFFFFF, 0xE27AC0, 0xF25C54 })[i % 4 + 1])
	end
	p.put("MesaCafe", "Cylinder", { 11, 2.6, -55 }, { 0.4, 5.4, 5.4 }, 0xFFFFFF, nil, 0, UP)
	p.put("MesaCafePe", "Cylinder", { 11, 1.3, -55 }, { 2.6, 0.7, 0.7 }, 0xE8E2D4, nil, 0, UP)
	p.put("Bolo", "Cylinder", { 11, 3.4, -55 }, { 1.2, 2.2, 2.2 }, 0x8A5438, nil, 0, UP)
	p.put("BoloCobertura", "Cylinder", { 11, 4.1, -55 }, { 0.3, 2.3, 2.3 }, 0xFFF1D8, nil, 0, UP)
	-- os vizinhos de telhado colorido e os morros verdes
	town(p, {
		{ -54, -112, 20, 13, 0xFFF1D8 }, { -30, -118, 18, 11, 0xBFE0D2 }, { -8, -114, 16, 10, 0xFAD4C0 }, { 14, -118, 18, 12, 0xD9E6F7 }, { 36, -113, 18, 11, 0xFFE7A8 }, { 58, -118, 20, 14, 0xF4F4F0 },
	}, -6, { 0x9CCBEA, 0xBFE4F7 })
	for _, t in { { -54, 7, 20, 0xD9604A }, { -30, 5, 18, 0xE08A4E }, { -8, 4, 16, 0xC9543F }, { 14, 6, 18, 0xD9724A }, { 36, 5, 18, 0xC9543F }, { 58, 8, 20, 0xE08A4E } } do
		p.put("Ceu_Telhado", "Block", { t[1] - t[3] * 0.24, t[2] + 1.7, -114 }, { t[3] * 0.62, 1.2, 18 }, t[4], nil, 0, { 0, 0, 24 })
		p.put("Ceu_Telhado", "Block", { t[1] + t[3] * 0.24, t[2] + 1.7, -114 }, { t[3] * 0.62, 1.2, 18 }, t[4], nil, 0, { 0, 0, -24 })
	end
	p.put("Ceu_Morro", "Ball", { -84, -26, -190 }, { 190, 116, 90 }, 0x8CC77A, "Grass")
	p.put("Ceu_Morro", "Ball", { 88, -30, -196 }, { 210, 126, 90 }, 0x7ABB74, "Grass")
	p.put("Ceu_Morro", "Ball", { 4, -52, -214 }, { 260, 128, 90 }, 0xA2D48C, "Grass")
end

---------------------------------------------------------------------
-- 3. SOBRADO DO CHEFE: escuro, com néon azul e rosa, globo de espelho, mesa de som e o terraço em cima da cidade
---------------------------------------------------------------------
local function boss(p: Pen)
	local s = {
		Floor = 0x3A3E6E, FloorMaterial = "SmoothPlastic", Tile = 0x4A4F8A, Rug = 0x7A2BC4, RugEdge = 0x39E0FF, Wall = 0x4C5190, WallMaterial = "SmoothPlastic", Low = 0x343868, LowMaterial = "SmoothPlastic",
		Trim = 0x4A4F86, Ceiling = 0x1C1F3A, CeilingMaterial = "SmoothPlastic", Beam = 0x2A2D4C, Stage = 0x23264A, StageMaterial = "SmoothPlastic", Edge = 0xFF4FD0,
		Street = 0x8FB4FF, Round = 0xB0307E, Sofa = 0xE24E9E, Pillow = { 0x39E0FF, 0xFFFFFF, 0x9B6BFF }, Table = 0x15182E, TableMaterial = "SmoothPlastic", Screen = 0x8E2E9E, Mat = 0x1C1F3A,
	}
	shell(p, s)
	living(p, s)
	-- os tubos de néon das paredes e do teto
	for _, side in { -1, 1 } do
		local x = side * 25.6
		p.box("Neon_Azul", x - 0.14, x + 0.14, 14.6, 14.95, -42, -2, 0x39E0FF, "Neon")
		p.box("Neon_Rosa", x - 0.14, x + 0.14, 13.7, 14.05, -42, -2, 0xFF4FD0, "Neon")
	end
	for i = 0, 3 do
		p.box("Neon_Teto", R.X0 + 2, R.X1 - 2, 18.66, 18.86, R.Z0 + 1.2 + i * 13.6 - 0.12, R.Z0 + 1.2 + i * 13.6 + 0.12, if i % 2 == 0 then 0xFF4FD0 else 0x39E0FF, "Neon")
	end
	p.put("Gira_Globo", "Ball", { 0, 15.4, -20 }, { 4, 4, 4 }, 0xDCE4FF, "Foil")
	for i = 0, 7 do
		local a = i * math.pi / 4
		p.put("Gira_Globo", "Block", { math.cos(a) * 1.8, 15.4 + (i % 3 - 1) * 0.9, -20 + math.sin(a) * 1.8 }, { 0.6, 0.6, 0.6 }, if i % 2 == 0 then 0xFF9BE4 else 0x9BEFFF, "Neon")
	end
	p.put("GloboFio", "Cylinder", { 0, 18.6, -20 }, { 2.6, 0.2, 0.2 }, 0x9AA0C8, "Metal", 0, UP)
	-- a mesa de som, com os discos, e as caixas altas
	p.box("Mesa", 13, 21.4, 0, 3.6, -40.4, -37, 0x15182E)
	p.box("MesaLuz", 13, 21.4, 1.5, 1.8, -37, -36.92, 0x39E0FF, "Neon")
	for _, x in { 15, 19.4 } do
		p.put("Gira_Disco" .. (if x < 17 then "A" else "B"), "Cylinder", { x, 3.7, -38.7 }, { 0.2, 2.7, 2.7 }, 0x2E3158, nil, 0, UP)
		p.put("DiscoMeio", "Cylinder", { x, 3.84, -38.7 }, { 0.1, 0.9, 0.9 }, 0xFF4FD0, "Neon", 0, UP)
	end
	for _, x in { 11.4, 23.4 } do
		p.box("CaixaSom", x - 1.4, x + 1.4, 0, 8, -41.4, -38.6, 0x101226)
		for _, y in { 2.2, 5.6 } do
			p.put("Alto", "Cylinder", { x, y, -38.5 }, { 0.2, 2.2, 2.2 }, 0x3A3F70, nil, 0, { 0, 90, 0 })
			p.put("Pisca_Alto", "Cylinder", { x, y, -38.4 }, { 0.1, 0.9, 0.9 }, 0x39E0FF, "Neon", 0, { 0, 90, 0 })
		end
	end
	plant(p, -22.6, -40.4, 0x15182E, 0x3FA88A, 1.2)
	-- o terraço: o deque escuro, a grade de vidro com a luz embaixo, a piscina e as espreguiçadeiras
	p.box("Terraco", -46, 46, -1, 0, -72, -44.5, 0x33365C, "WoodPlanks")
	p.box("Grade", -46, 46, 0.2, 3.6, -72.2, -72, 0x9CD8FF, "Glass", 0.6)
	p.box("GradeLuz", -46, 46, 0, 0.24, -72.3, -71.9, 0x39E0FF, "Neon")
	p.box("GradeTopo", -46, 46, 3.6, 3.9, -72.3, -71.9, 0x9AA0C8, "Metal")
	p.box("PiscinaBorda", -20, 20, 0, 0.5, -66, -52, 0xE4E8FF)
	p.box("Piscina", -19, 19, 0.3, 0.6, -65, -53, 0x35C8FF, "Neon", 0.25)
	for _, x in { -30, 27 } do
		p.put("Espreguica", "Block", { x, 1.1, -58 }, { 3, 0.5, 7 }, 0xF4F1FF, "Fabric")
		p.put("Espreguica", "Block", { x, 2.4, -61.6 }, { 3, 0.5, 3.4 }, 0xF4F1FF, "Fabric", 0, { 50, 0, 0 })
	end
	-- a cidade: as torres com as janelas, os letreiros de néon e a lua
	town(p, {
		{ -74, -112, 18, 58, 0x2B2C5C }, { -52, -106, 16, 38, 0x33346B }, { -34, -114, 17, 66, 0x26274F }, { -14, -108, 15, 30, 0x3A3A78 }, { 6, -116, 17, 48, 0x2B2C5C }, { 26, -108, 16, 36, 0x37387A },
		{ 46, -114, 18, 70, 0x26274F }, { 68, -108, 17, 44, 0x33346B },
	}, -22, { 0xFF9BE4, 0x9BEFFF, 0xFFE9B0, 0xC4A6FF })
	p.box("Pisca_Letreiro", -40, -28, 24, 34, -107, -106.6, 0xFF4FD0, "Neon")
	p.box("Pisca_Letreiro", 40, 52, 30, 38, -107, -106.6, 0x39E0FF, "Neon")
	p.put("Ceu_Lua", "Cylinder", { -6, 44, -240 }, { 1, 26, 26 }, 0xE6E0FF, "Neon", 0, { 0, 90, 0 })
end

---------------------------------------------------------------------
-- 4. MANSÃO DO PATRÃO: mármore, vinho e dourado, lustre, colunas e o jardim com a avenida acesa lá embaixo
---------------------------------------------------------------------
local function mansion(p: Pen)
	local s = {
		Floor = 0xF3EBDC, FloorMaterial = "Marble", Tile = 0xD9C9AE, Rug = 0xA3222F, RugEdge = 0xF2C14E, Wall = 0x7E2438, WallMaterial = "SmoothPlastic", Low = 0xF6EEDD, LowMaterial = "Marble",
		Trim = 0xF0C35A, Ceiling = 0xFBF5E6, CeilingMaterial = "SmoothPlastic", Beam = 0xF0C35A, Stage = 0xF6EEDD, StageMaterial = "Marble", Edge = 0xFFD978,
		Street = 0xBFD0FF, Round = 0x2F4A7E, Sofa = 0x274C86, Pillow = { 0xF2C14E, 0xFFFFFF, 0xA3222F }, Table = 0xF0C35A, TableMaterial = "Metal", Screen = 0xB8762E, Mat = 0x7E2438,
	}
	shell(p, s)
	living(p, s)
	-- as colunas brancas do palco, com a base e o topo dourados
	for _, x in { -11.6, 11.6 } do
		for _, z in { -42, -33 } do
			p.put("ColunaBranca", "Cylinder", { x, 8.4, z }, { 15.6, 2, 2 }, 0xFFFFFF, "Marble", 0, UP)
			p.box("ColunaBase", x - 1.4, x + 1.4, 0, 0.9, z - 1.4, z + 1.4, 0xF0C35A, "Metal")
			p.box("ColunaTopo", x - 1.4, x + 1.4, 15.8, 16.8, z - 1.4, z + 1.4, 0xF0C35A, "Metal")
		end
	end
	-- o lustre: três anéis de velas
	p.put("Balanca_Lustre", "Cylinder", { 0, 17.6, -20 }, { 4.6, 0.3, 0.3 }, 0xF0C35A, "Metal", 0, UP)
	for ring, def in { { 5.4, 14.4, 12 }, { 3.4, 15.8, 8 } } do
		p.put("Balanca_Lustre", "Cylinder", { 0, def[2] - 0.5, -20 }, { 0.3, def[1] * 2, def[1] * 2 }, 0xF0C35A, "Metal", 0, UP)
		for i = 1, def[3] do
			local a = i / def[3] * 2 * math.pi + ring
			p.put("Balanca_Lustre", "Ball", { math.cos(a) * def[1], def[2] + 0.3, -20 + math.sin(a) * def[1] }, { 0.75, 1.1, 0.75 }, 0xFFE9B0, "Neon")
		end
	end
	plant(p, 21.6, -40.4, 0xF0C35A, 0x3F9A5A, 1.4)
	plant(p, -22.4, -40.4, 0xF0C35A, 0x3F9A5A, 1.4)
	-- o jardim: o mármore, a balaustrada, a fonte e as bolas de buxo
	p.box("Varanda", -48, 48, -1, 0, -74, -44.5, 0xEDE3CF, "Marble")
	for i = 0, 30 do
		p.put("Balaustre", "Cylinder", { -45 + i * 3, 1.7, -74 }, { 2.8, 1, 1 }, 0xFFFAF0, "Marble", 0, UP)
	end
	p.box("Corrimao", -48, 48, 3.1, 3.9, -74.8, -73.2, 0xFFFAF0, "Marble")
	p.put("FonteBacia", "Cylinder", { -20, 0.8, -58 }, { 1.6, 13, 13 }, 0xFFFAF0, "Marble", 0, UP)
	p.put("FonteAgua", "Cylinder", { -20, 1.6, -58 }, { 0.2, 11.6, 11.6 }, 0x8FD4FF, "Neon", 0.35, UP)
	p.put("FontePe", "Cylinder", { -20, 3.4, -58 }, { 4, 1.6, 1.6 }, 0xF0C35A, "Metal", 0, UP)
	p.put("FontePrato", "Cylinder", { -20, 5.4, -58 }, { 0.8, 6, 6 }, 0xFFFAF0, "Marble", 0, UP)
	for _, x in { 12, 21, 30 } do
		p.box("VasoBuxo", x - 1.5, x + 1.5, 0, 2, -61.5, -58.5, 0xF0C35A, "Metal")
		p.put("Buxo", "Ball", { x, 4.3, -60 }, { 5, 5, 5 }, 0x3F8A52, "Grass")
	end
	-- a cidade lá embaixo: as torres, e a avenida acesa indo embora até o horizonte
	town(p, {
		{ -78, -128, 20, 54, 0x34355C }, { -56, -120, 17, 38, 0x3E3F6C }, { -37, -130, 18, 46, 0x2E2F54 }, { -14, -150, 16, 40, 0x3E3F6C }, { 62, -130, 18, 46, 0x2E2F54 }, { 82, -120, 18, 56, 0x3E3F6C },
	}, -30, { 0xFFD98A, 0xFFE9B0, 0xFFC45E })
	p.box("Ceu_Chao", -140, 140, -34, -33, -330, -84, 0x23264A)
	-- a pista sobe devagar até o horizonte (senão a balaustrada a tapa), de lado, para o cofre não ficar na frente
	local yaw, pitch = 9, 5.4
	local dx, dy, dz = -math.sin(math.rad(yaw)) * math.cos(math.rad(pitch)), math.sin(math.rad(pitch)), -math.cos(math.rad(yaw)) * math.cos(math.rad(pitch))
	p.put("Ceu_Pista", "Block", { 32 + dx * 122, -8 + dy * 122, -88 + dz * 122 }, { 24, 0.6, 244 }, 0x3A3D66, nil, 0, { pitch, yaw, 0 })
	for i = 0, 15 do
		local d = 4 + i * 15.5
		for _, x in { -13, 13 } do
			p.put("Pisca_Poste" .. (i % 3), "Ball", { 32 + dx * d + x, -4.6 + dy * d, -88 + dz * d }, { 1.9, 1.9, 1.9 }, 0xFFD98A, "Neon")
		end
		for lane, x in { -6.5, 6 } do
			p.put("Ceu_Farol", "Block", { 32 + dx * (d + lane * 6) + x, -7.1 + dy * (d + lane * 6), -88 + dz * (d + lane * 6) }, { 2.8, 0.8, 1.6 }, if lane == 1 then 0xFFF6DC else 0xFF5A4E, "Neon")
		end
	end
	p.put("Ceu_Lua", "Cylinder", { -46, 38, -240 }, { 1, 26, 26 }, 0xFFF4D6, "Neon", 0, { 0, 90, 0 })
end

local BUILD = { shack, granny, boss, mansion }

function HomeRooms.Parts(level: number): { Piece }
	local p = pen()
	BUILD[math.clamp(math.floor(level), 1, #BUILD)](p)
	return p.list
end

local LIGHTS = {
	{ { 0, 9.5, -32, 17, 2, 255, 214, 150 }, { 0, 14, -30, 40, 1.4, 255, 190, 110 }, { -16, 12, -20, 34, 1.3, 255, 206, 140 }, { 17, 10, -18, 34, 1.3, 255, 186, 120 }, { 0, 10, -6, 28, 0.9, 255, 206, 150 } },
	{ { 0, 9.5, -32, 17, 1.8, 255, 240, 206 }, { 0, 14, -30, 40, 1.2, 255, 236, 190 }, { -16, 12, -20, 34, 1.1, 255, 238, 200 }, { 17, 10, -18, 34, 1, 255, 232, 186 }, { 0, 10, -6, 28, 0.8, 255, 240, 210 } },
	{ { 0, 9.5, -32, 18, 2.4, 255, 236, 250 }, { -20, 13, -22, 40, 1.6, 80, 190, 255 }, { 20, 13, -22, 40, 1.6, 255, 110, 210 }, { 0, 12, -14, 38, 1.5, 214, 196, 255 }, { 0, 5, -58, 40, 1.4, 60, 200, 255 } },
	{ { 0, 9.5, -32, 17, 2, 255, 226, 170 }, { 0, 13, -20, 48, 1.9, 255, 212, 136 }, { 0, 14, -37, 32, 1.6, 255, 206, 120 }, { -18, 11, -20, 30, 1.2, 255, 214, 150 }, { 18, 11, -16, 30, 1.2, 255, 206, 140 }, { -20, 6, -58, 34, 1, 160, 210, 255 } },
}

function HomeRooms.Lights(level: number): { { number } }
	return LIGHTS[math.clamp(math.floor(level), 1, #LIGHTS)]
end

local MOVES = {
	{ Gira_Ventilador = { 0, 17.4, -20, 0, 1, 0 }, Balanca_Roupa1 = { 7.4, 8, -56, 1, 0, 0 }, Balanca_Roupa2 = { 10.4, 8, -56, 1, 0, 0 }, Balanca_Roupa3 = { 13.4, 8, -56, 1, 0, 0 }, Balanca_Roupa4 = { 16.4, 8, -56, 1, 0, 0 } },
	{ Balanca_Pendulo = { 23, 6, -37.5, 0, 0, 1 }, Balanca_Cortina = { 0, 15.8, -43.1, 1, 0, 0 } },
	{ Gira_Globo = { 0, 15.4, -20, 0, 1, 0 }, Gira_DiscoA = { 15, 3.7, -38.7, 0, 1, 0 }, Gira_DiscoB = { 19.4, 3.7, -38.7, 0, 1, 0 } },
	{ Balanca_Lustre = { 0, 20, -20, 0, 0, 1 } },
}

function HomeRooms.Moves(level: number): { [string]: { number } }
	return MOVES[math.clamp(math.floor(level), 1, #MOVES)]
end

return HomeRooms
