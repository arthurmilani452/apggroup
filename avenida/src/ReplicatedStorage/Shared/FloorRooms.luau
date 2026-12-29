--[[
	FloorRooms (ModuleScript em ReplicatedStorage > Shared): o que se vê dos ANDARES POR DENTRO em peças simples (as medidas e o contrato: Shared/FloorLayout). Puro, só
	números, no mesmo formato do Shared/HomeRooms: { Name, Kind = "Block" | "Ball" | "Cylinder" (deitado em X), At, Size, Color = 0xRRGGBB, Material, Alpha, Turn (graus) }.
	Sem colisão (a do corpo é a do servidor).
	  FloorRooms.Room(andar)          a sala, no quadro dela, para quando o modelo AndarDentro<n> não carregou: nas cores do minério, redonda e sem nada estourado
	  FloorRooms.Lift()               o elevador, no quadro dele, igual no salão e em todos os andares. Slide = quanto a peça anda para o lado com a porta toda aberta
	  FloorRooms.Dot(i, quantas)      onde fica a luzinha de cada andar no alto do elevador: { x, y, z }
	  FloorRooms.Pile(andar, tamanho) o monte (1 a 5), a partir do tampo do pedestal. Model = a pedra do jogo que entra no lugar da peça, quando carregou
	  FloorRooms.Lights(andar)        { { x, y, z, alcance, brilho, r, g, b } }
	  FloorRooms.Kind(andar)          "Stone" (Pedra), "Bar" (Ferro, Aço e Ouro) ou "Gem": o jeito do monte e do desenho na janela
]]
local Shared = script.Parent
local Layout = require(Shared:WaitForChild("FloorLayout"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))

local FloorRooms = {}

export type Piece = {
	Name: string, Kind: string, At: { number }, Size: { number }, Color: number, Material: string, Alpha: number, Turn: { number }?, Slide: number?, Model: string?, Scale: number?,
}

local R, P, LIFT = Layout.Room, Layout.Pedestal, Layout.Lift
local NIGHT, CREAM, WARM = { 43, 45, 62 }, { 236, 226, 206 }, { 255, 226, 180 }
local STEEL, SEAM, FRAME, BRASS, DEEP = { 150, 158, 176 }, { 112, 119, 138 }, { 74, 79, 100 }, { 190, 152, 78 }, { 30, 32, 46 }

local function mix(a: { number }, b: { number }, k: number): { number }
	return { a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, a[3] + (b[3] - a[3]) * k }
end

local function hex(c: { number }): number
	return math.floor(c[1] + 0.5) * 65536 + math.floor(c[2] + 0.5) * 256 + math.floor(c[3] + 0.5)
end

type Pen = {
	box: (string, number, number, number, number, number, number, { number }, string?, number?) -> Piece,
	put: (string, string, { number }, { number }, { number }, string?, number?, { number }?) -> Piece,
	disc: (string, number, number, number, number, number, { number }, string?) -> Piece,
	list: { Piece },
}

local function pen(): Pen
	local list: { Piece } = {}
	local function put(name: string, kind: string, at: { number }, size: { number }, color: { number }, material: string?, alpha: number?, turn: { number }?): Piece
		local one: Piece = { Name = name, Kind = kind, At = at, Size = size, Color = hex(color), Material = material or "SmoothPlastic", Alpha = alpha or 0, Turn = turn }
		table.insert(list, one)
		return one
	end
	return {
		list = list, put = put,
		box = function(name, x0, x1, y0, y1, z0, z1, color, material, alpha)
			return put(name, "Block", { (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 }, { x1 - x0, y1 - y0, z1 - z0 }, color, material, alpha)
		end,
		-- um disco em pé (o eixo para cima): x, z = o meio; de y0 a y1; r = o raio
		disc = function(name, x, z, y0, y1, r, color, material)
			return put(name, "Cylinder", { x, (y0 + y1) / 2, z }, { y1 - y0, r * 2, r * 2 }, color, material, 0, { 0, 0, 90 })
		end,
	}
end

function FloorRooms.Kind(floor: number): string
	return if floor == 2 then "Stone" elseif floor <= 5 then "Bar" else "Gem"
end

---------------------------------------------------------------------
-- O monte
---------------------------------------------------------------------

-- as barras: cada camada tem fileiras x barras, e a de cima atravessa a de baixo, como num cofre
local BARS = {
	{ { 1, 3 } },
	{ { 2, 3 }, { 1, 3 } },
	{ { 2, 4 }, { 2, 3 }, { 1, 2 } },
	{ { 2, 4 }, { 2, 4 }, { 2, 3 }, { 1, 2 } },
	{ { 2, 5 }, { 2, 4 }, { 2, 4 }, { 2, 3 }, { 1, 2 } },
}
-- as pedras: { altura da camada, raio do anel, quantas }
local HEAP = {
	{ { 0, 0.85, 3 } },
	{ { 0, 1.35, 5 }, { 0.6, 0, 1 } },
	{ { 0, 1.75, 7 }, { 0, 0, 1 }, { 1.15, 0.8, 3 } },
	{ { 0, 2.05, 8 }, { 0, 0.6, 2 }, { 1, 1.2, 5 }, { 2, 0, 1 } },
	{ { 0, 2.3, 9 }, { 0, 0.8, 3 }, { 1, 1.55, 6 }, { 1, 0, 1 }, { 2, 0.75, 3 }, { 3, 0, 1 } },
}

local function heap(size: number, tall: number, each: (number, { number }, number) -> ())
	local n = 0
	for k, ring in HEAP[size] do
		for i = 1, ring[3] do
			n += 1
			local a = (i / ring[3] + k * 0.13) * math.pi * 2
			each(n, { math.cos(a) * ring[2], ring[1] * tall, math.sin(a) * ring[2] }, math.deg(a))
		end
	end
end

function FloorRooms.Pile(floor: number, size: number): { Piece }
	local tone, kind, draw = LevelBook.Ores[floor].Tone, FloorRooms.Kind(floor), pen()
	if size < 1 then
		return draw.list
	elseif kind == "Bar" then
		local long, wide, tall = 1.9, 0.96, 0.58
		for layer, grid in BARS[size] do
			local cross = layer % 2 == 0
			for row = 1, grid[1] do
				for col = 1, grid[2] do
					local u, v = (row - (grid[1] + 1) / 2) * (long + 0.08), (col - (grid[2] + 1) / 2) * (wide + 0.06)
					local x, z, y = if cross then v else u, if cross then u else v, (layer - 1) * tall
					local sway = ((row * 3 + col * 5 + layer) % 5 - 2) * 0.9 -- nenhuma fica bem certinha
					local turn = { 0, (if cross then 90 else 0) + sway, 0 }
					draw.put("Barra", "Block", { x, y + 0.21, z }, { long, 0.42, wide }, if (row + col + layer) % 3 == 0 then mix(tone[1], tone[3], 0.35) else tone[1], nil, 0, turn)
					draw.put("Barra", "Block", { x, y + 0.49, z }, { long - 0.24, 0.16, wide - 0.22 }, mix(tone[1], tone[2], 0.6), nil, 0, turn)
				end
			end
		end
	elseif kind == "Stone" then
		heap(size, 0.95, function(n, at, deg)
			local big = 1.5 + (n * 0.37) % 0.5
			local one = draw.put("Pedra", "Ball", { at[1], at[2] + 0.55, at[3] }, { big, big, big }, tone[(n % 3) + 1], "Slate", 0, { 0, deg + n * 40, 0 })
			one.Model, one.Scale = "Pedra" .. (n % 3 + 1), big * 1.02
		end)
	else
		heap(size, 0.98, function(n, at, deg)
			local side = 0.92 + (n * 0.29) % 0.3
			-- um cubo em pé na quina parece lapidado; o de dentro, mais claro, é a faceta que pega a luz
			local turn = { 45, deg + n * 25, 35.26 }
			draw.put("Gema", "Block", { at[1], at[2] + side * 0.72, at[3] }, { side, side, side }, if n % 3 == 0 then mix(tone[1], tone[3], 0.4) else tone[1], nil, 0, turn).Material = "SmoothPlastic"
			draw.put("Faceta", "Block", { at[1], at[2] + side * 0.78, at[3] }, { side * 0.8, side * 0.8, side * 0.8 }, mix(tone[1], tone[2], 0.55), nil, 0, { 45, deg + n * 25 + 45, 35.26 })
		end)
	end
	return draw.list
end

---------------------------------------------------------------------
-- O elevador
---------------------------------------------------------------------

function FloorRooms.Dot(i: number, count: number): { number }
	return { (i - (count + 1) / 2) * 0.43, 9.18, -0.42 }
end

function FloorRooms.Lift(): { Piece }
	local draw = pen()
	local w, wide, h, deep = LIFT.W / 2, LIFT.Door.W / 2, LIFT.Door.H, LIFT.D
	for _, side in { -1, 1 } do
		local x0, x1 = math.min(side * wide, side * w), math.max(side * wide, side * w)
		draw.box("Moldura", x0, x1, 0, 10, 0, deep, FRAME)
		draw.box("Rodape", x0 - 0.04, x1 + 0.04, 0, 0.7, -0.1, deep, DEEP)
		-- a quina redonda da frente e o friso de latão em volta do vão
		draw.disc("Quina", side * (w - 0.28), 0, 0.02, 10, 0.28, mix(FRAME, CREAM, 0.18))
		draw.disc("Friso", side * (wide + 0.12), 0, 0.7, h + 0.12, 0.12, BRASS, "Metal")
	end
	draw.box("Moldura", -wide, wide, h, 10, 0, deep, FRAME)
	draw.put("Friso", "Cylinder", { 0, h + 0.12, 0 }, { LIFT.Door.W + 0.48, 0.24, 0.24 }, BRASS, "Metal")
	draw.put("Topo", "Cylinder", { 0, 10, 0.42 }, { LIFT.W + 0.06, 1.2, 1.2 }, mix(FRAME, CREAM, 0.18)) -- o alto é redondo
	draw.box("Topo", -w, w, 10, 10.55, 0.42, deep, mix(FRAME, CREAM, 0.1))
	-- a plaquinha das luzes, de pontas redondas: qual andar é
	draw.box("Placa", -1.72, 1.72, 8.72, 9.64, -0.36, 0, DEEP)
	for _, side in { -1, 1 } do
		draw.put("Placa", "Cylinder", { side * 1.72, 9.18, -0.18 }, { 0.36, 0.92, 0.92 }, DEEP, nil, 0, { 0, 90, 0 })
	end
	-- a cabine: madeira quente, um corrimão, um tapete e uma luz mansa
	local rear = deep - 0.85 -- (o fundo fica antes da parede: na mansão há uma coluna chata bem atrás dele)
	draw.box("Fundo", -wide, wide, 0, h, rear, rear + 0.12, { 146, 108, 74 })
	draw.box("Fundo", -wide, wide, 0, 2.7, rear - 0.08, rear, { 112, 79, 54 })
	draw.put("Corrimao", "Cylinder", { 0, 3.1, rear - 0.2 }, { LIFT.Door.W - 0.5, 0.18, 0.18 }, BRASS, "Metal")
	draw.box("Tapete", -wide, wide, 0, 0.06, 0, deep, { 126, 46, 54 })
	draw.box("Soleira", -wide, wide, 0, 0.09, -0.12, 0.3, BRASS, "Metal")
	draw.put("Luz_Cabine", "Cylinder", { 0, h - 0.08, 1.55 }, { 0.16, 1.4, 1.4 }, mix(WARM, NIGHT, 0.2), "Neon", 0, { 0, 0, 90 })
	-- a porta dupla: duas folhas de cada lado, que se recolhem uma atrás da outra para dentro da moldura
	local z, thick = LIFT.Leaf[1], LIFT.Leaf[2]
	for _, side in { -1, 1 } do
		for leaf = 1, 2 do
			local x, away, back = side * (leaf - 0.5), side * (3 - leaf), if leaf == 1 then 0 else 0.13
			draw.box("Porta", x - 0.5, x + 0.5, 0.05, h, z + back, z + back + thick / 2, STEEL).Slide = away
			draw.box("Porta", x - 0.3, x + 0.3, 0.8, h - 0.7, z + back - 0.05, z + back, mix(STEEL, CREAM, 0.28)).Slide = away
			if leaf == 1 then
				draw.box("Porta", side * 0.02 - 0.02, side * 0.02 + 0.02, 0.05, h, z - 0.06, z, SEAM).Slide = away
			end
		end
	end
	return draw.list
end

---------------------------------------------------------------------
-- A sala
---------------------------------------------------------------------

function FloorRooms.Room(floor: number): { Piece }
	local tone, draw = LevelBook.Ores[floor].Tone, pen()
	local body, light, dark = tone[1], tone[2], tone[3]
	local low, high = mix(dark, NIGHT, 0.22), mix(mix(body, { 184, 178, 186 }, 0.66), NIGHT, 0.14)
	local band, crown, post = mix(body, NIGHT, 0.12), mix(dark, NIGHT, 0.3), mix(mix(light, CREAM, 0.4), NIGHT, 0.3)
	local x0, x1, z0, h = R.X0, R.X1, R.Z0, R.H
	-- o chão, com o caminho do elevador até o monte e o círculo em volta dele
	draw.box("Piso", x0 - 0.6, x1 + 0.6, -0.4, 0, z0 - 0.6, 0.05, mix(mix(dark, { 158, 153, 160 }, 0.78), NIGHT, 0.12))
	draw.box("Tapete", -2.5, 2.5, 0, 0.03, P.Z, 0, mix(light, NIGHT, 0.3))
	draw.box("Tapete", -2.1, 2.1, 0, 0.05, P.Z, 0, mix(dark, NIGHT, 0.1))
	for i, ring in { { 7.6, mix(light, NIGHT, 0.3) }, { 7.1, mix(dark, NIGHT, 0.1) }, { 5.6, mix(body, NIGHT, 0.2) }, { 5.2, mix(dark, NIGHT, 0.25) } } do
		draw.disc("Tapete", P.X, P.Z, 0, 0.05 + i * 0.02, ring[1] :: number, ring[2] :: any)
	end
	-- as paredes, em faixas: o lambri escuro, o friso, a parede calma e a cimalha
	local function wall(name: string, a: number, b: number, across: boolean, at: number, out: number)
		for _, row in { { 0, 3.4, low, 0.12 }, { 3.4, 3.8, band, 0.2 }, { 3.8, h - 1.3, high, 0 }, { h - 1.3, h, crown, 0.3 } } do
			local inner, outer = at - out * (row[4] :: number), at + out * 0.6
			local p0, p1 = math.min(inner, outer), math.max(inner, outer)
			if across then
				draw.box(name, a, b, row[1] :: number, row[2] :: number, p0, p1, row[3] :: any)
			else
				draw.box(name, p0, p1, row[1] :: number, row[2] :: number, a, b, row[3] :: any)
			end
		end
	end
	wall("Parede", z0, 0, false, x0, -1)
	wall("Parede", z0, 0, false, x1, 1)
	wall("Parede", x0, x1, true, z0, -1)
	wall("Frente_Parede", x0, -LIFT.W / 2, true, 0, 1)
	wall("Frente_Parede", LIFT.W / 2, x1, true, 0, 1)
	draw.box("Frente_Parede", -LIFT.W / 2, LIFT.W / 2, LIFT.H - 0.1, h, 0, 0.6, high)
	-- as colunas redondas: nas quinas, que somem nelas, e no meio dos lados
	local function column(name: string, x: number, z: number, r: number)
		draw.disc(name, x, z, 0, h, r, post)
		draw.disc(name, x, z, 0, 0.8, r + 0.3, crown)
		draw.disc(name, x, z, h - 1.6, h, r + 0.3, band)
	end
	column("Coluna", x0 + 0.3, z0 + 0.3, 1.7)
	column("Coluna", x1 - 0.3, z0 + 0.3, 1.7)
	column("Frente_Coluna", x0 + 0.3, -0.3, 1.7)
	column("Frente_Coluna", x1 - 0.3, -0.3, 1.7)
	column("Coluna", x0 + 0.1, P.Z, 1)
	column("Coluna", x1 - 0.1, P.Z, 1)
	-- as prateleiras dos lados, com amostras do minério, e a luzinha em cima de cada uma
	for _, side in { -1, 1 } do
		for _, z in { -8, -22 } do
			local x = side * (x1 - 0.8)
			draw.box("Prateleira", x - 0.8, x + 0.8, 4.4, 4.75, z - 3, z + 3, mix(post, NIGHT, 0.25))
			draw.put("Prateleira", "Cylinder", { x - side * 0.8, 4.575, z }, { 6, 0.35, 0.35 }, band, nil, 0, { 0, 90, 0 })
			for i, one in FloorRooms.Pile(floor, 1) do
				if i <= 6 then -- espalhadas ao longo da tábua, em pares de peças
					local slot = if FloorRooms.Kind(floor) == "Stone" then i else math.ceil(i / 2)
					if slot <= 3 then
						local lone = table.clone(one)
						lone.Name = "Amostra"
						lone.At = { x, 4.75 + one.At[2], z + (slot - 2) * 1.9 }
						table.insert(draw.list, lone)
					end
				end
			end
			draw.put("Arandela", "Ball", { side * (x1 - 0.2), 9.2, z }, { 1, 1, 1 }, BRASS, "Metal")
			draw.put("Luz_Arandela", "Ball", { side * (x1 - 0.75), 9.45, z }, { 0.85, 0.85, 0.85 }, mix(mix(light, WARM, 0.6), NIGHT, 0.18), "Neon")
		end
	end
	-- no fundo, o medalhão do minério
	draw.put("Medalhao", "Cylinder", { 0, 7.8, z0 + 0.15 }, { 0.5, 6.6, 6.6 }, band, nil, 0, { 0, 90, 0 })
	draw.put("Medalhao", "Cylinder", { 0, 7.8, z0 + 0.35 }, { 0.3, 5.8, 5.8 }, low, nil, 0, { 0, 90, 0 })
	local kind = FloorRooms.Kind(floor)
	if kind == "Bar" then
		for _, at in { { -1.05, 7 }, { 1.05, 7 }, { 0, 8.1 } } do
			draw.box("Medalhao", at[1] - 0.95, at[1] + 0.95, at[2] - 0.45, at[2] + 0.45, z0 + 0.4, z0 + 0.8, body)
			draw.box("Medalhao", at[1] - 0.72, at[1] + 0.72, at[2] - 0.25, at[2] + 0.25, z0 + 0.8, z0 + 0.95, mix(body, light, 0.6))
		end
	elseif kind == "Gem" then
		draw.put("Medalhao", "Block", { 0, 7.8, z0 + 0.6 }, { 2.7, 2.7, 0.5 }, body, nil, 0, { 0, 0, 45 })
		draw.put("Medalhao", "Block", { 0, 7.8, z0 + 0.85 }, { 1.7, 1.7, 0.3 }, mix(body, light, 0.55), nil, 0, { 0, 0, 45 })
	else
		for i, ball in { { -0.9, 7.2, 1.9 }, { 0.95, 7.1, 1.6 }, { 0.1, 8.5, 1.7 } } do
			draw.put("Medalhao", "Ball", { ball[1], ball[2], z0 + 0.6 }, { ball[3], ball[3], ball[3] }, tone[i], "Slate")
		end
	end
	-- o teto, com a roda de lâmpadas em cima do monte
	draw.box("Teto", x0 - 0.6, x1 + 0.6, h, h + 0.6, z0 - 0.6, 0.6, mix(crown, NIGHT, 0.4))
	draw.disc("Teto", P.X, P.Z, h - 0.35, h, 7.4, band)
	draw.disc("Teto", P.X, P.Z, h - 0.45, h, 6.7, low)
	for i = 1, 8 do
		local a = (i - 0.5) / 8 * math.pi * 2
		draw.put("Luz_Teto", "Ball", { P.X + math.cos(a) * 6.05, h - 0.5, P.Z + math.sin(a) * 6.05 }, { 0.75, 0.75, 0.75 }, mix(mix(light, WARM, 0.7), NIGHT, 0.12), "Neon")
	end
	-- o pedestal
	draw.disc("Pedestal", P.X, P.Z, 0, 0.5, P.R, mix(dark, NIGHT, 0.3))
	draw.disc("Pedestal", P.X, P.Z, 0.5, P.Top - 0.35, P.R - 0.45, mix(body, NIGHT, 0.25))
	draw.disc("Pedestal", P.X, P.Z, P.Top - 0.35, P.Top - 0.06, P.R - 0.1, post)
	draw.disc("Pedestal", P.X, P.Z, P.Top - 0.12, P.Top, P.R - 0.35, mix(dark, NIGHT, 0.35))
	return draw.list
end

function FloorRooms.Lights(floor: number): { { number } }
	local color, list = mix(LevelBook.Ores[floor].Tone[2], { 255, 240, 220 }, 0.85), {}
	for _, row in Layout.Lights do
		table.insert(list, { row[1], row[2], row[3], row[4], row[5], math.floor(color[1]), math.floor(color[2]), math.floor(color[3]) })
	end
	return list
end

return FloorRooms
