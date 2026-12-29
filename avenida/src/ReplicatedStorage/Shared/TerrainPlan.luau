--[[
	TerrainPlan (ModuleScript em ReplicatedStorage > Shared)
	O plano do chão de terreno do Roblox (Task 21): grama, areia, mar, manchas, pisos embaixo das peças lisas e morros.
	Puro (sem serviços do Roblox): o servidor (TerrainBuilder), os testes (Lune) e a prévia do mapa usam o mesmo plano.

	TerrainPlan.Build(Config) -> lista de blocos, na ordem em que o Terrain recebe (o que vem depois pinta por cima),
	em COORDENADAS DE BLOCO (o que vai para o FillBlock / FillWedge / FillCylinder):
	  { Kind = "Block", Center = {x, y, z}, Size = {sx, sy, sz}, Yaw = graus em Y, Material = "Grass", Tag = "floor" }
	  { Kind = "Wedge", ... igual ao Block } (rampa como a WedgePart: alta no +Z local, baixa no -Z local)
	  { Kind = "Cylinder", Center = {x, y, z}, Radius = r, Height = h, Material = "Grass", Tag = "hill" } (em pé)
	  Material "Air" apaga; "Water" enche de água. Tag diz para que serve (floor, patch, sea, pond, under, hill, mound).
	O Config.Terrain fala em SUPERFÍCIE (o que aparece no jogo). Medido num servidor do Roblox: o sólido aparece
	SurfaceLift (2) studs acima do topo do bloco; a água não sobe; o FillCylinder arredonda a altura para o voxel
	inteiro. Por isso todo topo de bloco sólido aqui é "superfície - SurfaceLift".
	TerrainPlan.Rasterize(plan, cell, lift) -> grade vista de cima, já em superfície:
	  Cols[ix][iz] = { Top = superfície do sólido, Material, Water = superfície da água (só se estiver acima do sólido) }
	TerrainPlan.SurfaceAt(grade, x, z) -> a coluna que contém o ponto (ou nil)
	TerrainPlan.VoxelEstimate(plan) -> soma das caixas em voxels de 4 studs (custo de montar)
]]

local TerrainPlan = {}

export type Item = {
	Kind: string,
	Center: { number },
	Size: { number }?,
	Radius: number?,
	Height: number?,
	Yaw: number?,
	Material: string,
	Tag: string,
}

-- sorteio determinístico (Park-Miller): mesma semente, mesmo plano em qualquer lugar
local function newRng(seed: number)
	local state = (math.floor(seed) % 2147483646) + 1
	return function(a: number, b: number): number
		state = (state * 48271) % 2147483647
		return a + (b - a) * (state - 1) / 2147483646
	end
end

function TerrainPlan.Build(Config: any): { Item }
	local T = Config.Terrain
	local M = Config.Map
	local V = T.Voxel
	local lift = T.SurfaceLift
	local top = T.Top - lift -- topo de bloco que aparece na superfície T.Top
	local bottom = T.Bottom
	local plan: { Item } = {}
	local rand = newRng(T.Seed)

	local function snap(v: number): number
		return math.floor(v / V + 0.5) * V
	end
	local function add(kind: string, tag: string, mat: string, cx: number, cz: number, su: number, sw: number, yaw: number, y0: number, y1: number)
		table.insert(plan, {
			Kind = kind,
			Center = { cx, (y0 + y1) / 2, cz },
			Size = { su, y1 - y0, sw },
			Yaw = yaw,
			Material = mat,
			Tag = tag,
		})
	end
	-- bloco pelos limites (x0..x1, y0..y1, z0..z1), sem giro
	local function block(tag: string, mat: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number)
		add("Block", tag, mat, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0, y0, y1)
	end
	-- bloco girado em Y pelo centro (cx, cz) e tamanho no chão (su ao longo do X local, sw ao longo do Z local)
	local function turned(tag: string, mat: string, cx: number, cz: number, su: number, sw: number, yaw: number, y0: number, y1: number)
		add("Block", tag, mat, cx, cz, su, sw, yaw, y0, y1)
	end
	-- mancha quase redonda: dois quadrados (um girado 45 graus) com o mesmo topo; só troca o material da superfície
	local function blob(tag: string, mat: string, x: number, z: number, r: number, yaw: number)
		turned(tag, mat, x, z, 2 * r * 0.9, 2 * r * 0.9, yaw, top - V, top)
		turned(tag, mat, x, z, 2 * r * 0.9, 2 * r * 0.9, yaw + 45, top - V, top)
	end
	local function cylinder(tag: string, mat: string, x: number, z: number, r: number, y0: number, y1: number)
		table.insert(plan, { Kind = "Cylinder", Center = { x, (y0 + y1) / 2, z }, Radius = r, Height = y1 - y0, Material = mat, Tag = tag })
	end

	local E, X = T.Extent, T.Edge
	local zoneX = function(n: number): (number, number)
		local x0 = snap(M.AvenueStartX + M.ZoneLength * (n - 1))
		local x1 = if n == M.ZoneCount then E.East else snap(M.AvenueStartX + M.ZoneLength * n)
		return x0, x1
	end

	-- 1. chão: lado oeste (praça e bases) e uma faixa por zona, de muro a muro (e 12 além)
	local westX1 = snap(M.AvenueStartX)
	block("floor", T.West.Floor, E.West, westX1, bottom, top, -E.Side, E.Side)
	local B = T.Beach
	for n, zone in T.Zones do
		local x0, x1 = zoneX(n)
		local side = if n == B.Zone then B.Shore else E.Side
		block("floor", zone.Floor, x0, x1, bottom, top, -side, side)
	end

	-- 2. manchas quase redondas (troca só o material da superfície; o mesmo topo deixa o chão plano)
	local U = T.Under
	local roadClear = U.Road.Half + T.Patch.RoadGap
	local function patches(mat: string, count: number, x0: number, x1: number, avoid: (number, number, number) -> boolean)
		for _ = 1, count do
			local r = rand(T.Patch.Radius[1], T.Patch.Radius[2])
			local x = rand(x0 + r, x1 - r)
			local z = rand(-(X.Side - 4 - r), X.Side - 4 - r)
			local yaw = rand(0, 45)
			if not avoid(x, z, r) then
				blob("patch", mat, x, z, r, yaw)
			end
		end
	end
	if T.West.Patch and (T.West.Patches or 0) > 0 then
		patches(T.West.Patch, T.West.Patches, X.West + 4, M.AvenueStartX - 14, function(x, z, r)
			return math.sqrt(x * x + z * z) < M.PlazaRadius + 6 + r
		end)
	end
	for n, zone in T.Zones do
		if zone.Patch and (zone.Patches or 0) > 0 then
			local x0, x1 = zoneX(n)
			patches(zone.Patch, zone.Patches, x0 + 2, x1 - 2, function(_, z, r)
				return math.abs(z) < roadClear + r
			end)
		end
	end

	-- 3. mar da praia (dos dois lados): fundo de areia, rampa da beira até o fundo, água por cima, areia seca nas pontas.
	-- A água vem depois da areia e só enche o vão (no Roblox a água não apaga o sólido).
	do
		local x0, x1 = zoneX(B.Zone)
		local s0, s1 = x0 + B.Margin, x1 - B.Margin
		local bed = B.SeaBed - lift
		for _, side in { -1, 1 } do
			local function zr(a: number, b: number): (number, number)
				if side > 0 then
					return a, b
				end
				return -b, -a
			end
			local all0, all1 = zr(B.Shore, B.Far)
			block("sea", "Sand", s0, s1, B.SeaBottom, bed, all0, all1)
			-- rampa: alta (topo do chão) na beira da areia, baixa (fundo) depois de Slope studs; começa 8 antes da beira
			local r0, r1 = zr(B.Shore - 2 * V, B.Shore + B.Slope)
			add("Wedge", "sea", "Sand", (s0 + s1) / 2, (r0 + r1) / 2, s1 - s0, r1 - r0, if side > 0 then 180 else 0, bed, top)
			block("sea", "Sand", x0, s0, bottom, top, all0, all1)
			block("sea", "Sand", s1, x1, bottom, top, all0, all1)
			block("sea", "Water", s0, s1, bed, B.WaterTop, all0, all1)
		end
	end

	-- 4. lagos: apaga o chão até o fundo, pinta o fundo de lama e enche de água até o nível do mar
	-- (fundo e água em múltiplos de 4: o sólido e a água não dividem voxel)
	local pondBed = T.PondFloor - lift
	for _, p in T.Ponds do
		local x0, x1 = p.X - p.SizeX / 2, p.X + p.SizeX / 2
		local z0, z1 = p.Z - p.SizeZ / 2, p.Z + p.SizeZ / 2
		block("pond", "Air", x0, x1, pondBed, top + 2 * V, z0, z1)
		block("pond", "Mud", x0, x1, bottom, pondBed, z0, z1)
		block("pond", "Water", x0, x1, pondBed, B.WaterTop, z0, z1)
	end

	-- 5. embaixo das peças lisas (sem grama animada): pista e calçadas nas zonas de Grass, praça, caminhos, pisos das
	-- bases e loja em zona de Grass. O mesmo topo do chão: só troca o material
	for n, zone in T.Zones do
		if zone.Floor == "Grass" then
			local x0, x1 = zoneX(n)
			block("under", U.Material, x0, x1, top - V, top, -U.Road.Half, U.Road.Half)
		end
	end
	for _, street in U.Streets or {} do -- as travessas: uma faixa que atravessa a avenida
		block("under", U.Material, street.X - street.Half, street.X + street.Half, top - V, top, -street.To, street.To)
	end
	for k = 0, 3 do -- praça: 4 quadrados girados (polígono de 16 lados com raio interno Radius)
		turned("under", U.Material, 0, 0, 2 * U.Plaza.Radius, 2 * U.Plaza.Radius, k * 22.5, top - V, top)
	end
	for _, slab in M.ShopBay do -- a vaga do Ferro-Velho, encostada na praça
		turned("under", U.Material, slab.X, slab.Z, slab.W + 2 * U.Bay, slab.D + 2 * U.Bay, slab.Yaw, top - V, top)
	end
	local r0 = M.PlazaRadius - U.Path.Inside
	local r1 = M.PlotRadius - M.PlotDepth / 2 + U.Path.Inside
	for _, ang in M.PlotAngles do
		local th = math.rad(ang)
		local yaw = math.deg(math.atan2(-math.cos(th), -math.sin(th))) -- frente da base virada para a praça
		local mid = (r0 + r1) / 2
		turned("under", U.Material, mid * math.cos(th), mid * math.sin(th), U.Path.Width, r1 - r0, yaw, top - V, top)
		local cx, cz = M.PlotRadius * math.cos(th), M.PlotRadius * math.sin(th)
		local r = math.rad(yaw)
		for _, pad in U.Pads do
			local x = cx + pad.U * math.cos(r) + pad.W * math.sin(r)
			local z = cz - pad.U * math.sin(r) + pad.W * math.cos(r)
			turned("under", U.Material, x, z, pad.SizeU + 2 * U.PadMargin, pad.SizeW + 2 * U.PadMargin, yaw, top - V, top)
		end
	end
	for _, group: any in { { Config.Shops, U.Shop }, { Config.SmallShops, U.SmallShop } } :: { any } do
		local shops, lot = group[1], group[2]
		local shopIds = {}
		for id in shops do
			table.insert(shopIds, id)
		end
		table.sort(shopIds) -- ordem fixa (pairs não tem ordem)
		for _, id in shopIds do
			local shop = shops[id]
			local zone = T.Zones[shop.Zone]
			if shop.Enabled and shop.Side and zone and zone.Floor == "Grass" then
				local x = M.AvenueStartX + shop.Start
				local z0, z1 = lot.From, lot.From + lot.Depth
				if shop.Side < 0 then
					z0, z1 = -z1, -z0
				end
				block("under", U.Material, x - lot.Width / 2, x + lot.Width / 2, top - V, top, z0, z1)
			end
		end
	end

	-- 6. morros baixos fora dos muros: anéis de cilindros (o FillCylinder arredonda para o voxel; o terreno
	-- arredonda os degraus)
	local H = T.Hills
	local function hill(mat: string, x: number, z: number, radius: number, height: number)
		for _, layer in H.Layers do
			cylinder("hill", mat, x, z, radius * layer[1], bottom, top + height * layer[2])
		end
	end
	local function row(mat: string, from: number, to: number, place: (number, number, number) -> (number, number))
		local a = from
		while a <= to do
			local radius = rand(H.Radius[1], H.Radius[2])
			local height = rand(H.Height[1], H.Height[2])
			local x, z = place(a + rand(-H.Jitter, H.Jitter) * 0.5, radius, rand(0, H.Jitter))
			hill(mat, x, z, radius, height)
			a += H.Spacing
		end
	end
	-- atrás das bases (oeste), cantos incluídos
	row(T.West.Floor, -X.Side - H.Spacing, X.Side + H.Spacing, function(along, radius, out)
		return X.West - H.Gap - radius - out, along
	end)
	-- norte e sul: lado oeste da avenida e cada zona que pede morros
	local segments: { { any } } = { { T.West.Floor, X.West, westX1 } }
	for n, zone in T.Zones do
		if zone.Hill then
			local x0, x1 = zoneX(n)
			table.insert(segments, { zone.Hill, x0, math.min(x1, X.East) })
		end
	end
	for _, side in { -1, 1 } do
		for _, seg in segments do
			row(seg[1], seg[2] + H.Spacing / 2, seg[3] - H.Spacing / 4, function(along, radius, out)
				return along, side * (X.Side + H.Gap + radius + out)
			end)
		end
	end

	-- 7. o morro da tirolesa (Task 28): o único DENTRO dos muros; um cilindro por degrau, de fora para dentro (o de dentro
	-- pinta por cima), cada um com o topo na superfície pedida (Tiers: { raio, superfície })
	local mound = T.Mound
	if mound then
		for _, tier in mound.Tiers do
			cylinder("mound", mound.Material, mound.X, mound.Z, tier[1], bottom, tier[2] - lift)
		end
	end

	return plan
end

-- Fundo e topo (coordenada de bloco) de um bloco do plano
local function itemSpan(item: Item): (number, number)
	local h = if item.Kind == "Cylinder" then item.Height :: number else (item.Size :: { number })[2]
	return item.Center[2] - h / 2, item.Center[2] + h / 2
end

-- Retângulo do chão (x0, x1, z0, z1) que contém o bloco
local function footprint(item: Item): (number, number, number, number)
	local cx, cz = item.Center[1], item.Center[3]
	if item.Kind == "Cylinder" then
		local r = item.Radius :: number
		return cx - r, cx + r, cz - r, cz + r
	end
	local size = item.Size :: { number }
	local yaw = math.rad(item.Yaw or 0)
	local c, s = math.abs(math.cos(yaw)), math.abs(math.sin(yaw))
	local hx = (size[1] * c + size[3] * s) / 2
	local hz = (size[1] * s + size[3] * c) / 2
	return cx - hx, cx + hx, cz - hz, cz + hz
end

-- O ponto (x, z) está dentro do bloco visto de cima? Devolve também o Z local (o mesmo giro do CFrame.Angles(0, yaw, 0))
local function covers(item: Item, x: number, z: number): (boolean, number)
	local dx, dz = x - item.Center[1], z - item.Center[3]
	if item.Kind == "Cylinder" then
		local r = item.Radius :: number
		return dx * dx + dz * dz <= r * r, 0
	end
	local size = item.Size :: { number }
	local yaw = math.rad(item.Yaw or 0)
	local c, s = math.cos(yaw), math.sin(yaw)
	local u = c * dx - s * dz
	local w = s * dx + c * dz
	return math.abs(u) <= size[1] / 2 + 1e-9 and math.abs(w) <= size[3] / 2 + 1e-9, w
end

-- Topo (coordenada de bloco) do bloco nesta coluna: rampa sobe ao longo do Z local; cilindro arredonda para o voxel
local function columnTop(item: Item, w: number, y0: number, y1: number, cell: number): number
	if item.Kind == "Wedge" then
		local sz = (item.Size :: { number })[3]
		local t = math.clamp((w + sz / 2) / sz, 0, 1)
		return y0 + (y1 - y0) * t
	elseif item.Kind == "Cylinder" then
		local k = math.floor(y1 / cell)
		return if y1 / cell - k >= 0.5 then (k + 1) * cell else k * cell
	end
	return y1
end

-- Pinta um bloco numa coluna (o centro da coluna está dentro dele), como o voxel do Roblox: o último sólido ganha;
-- a água só enche o vão (não apaga o sólido). Tudo em coordenada de bloco; a superfície sai no fim.
local function paint(col: any, mat: string, y0: number, y1: number)
	local eps = 1e-6
	if mat == "Air" then
		if col.Nom and col.Nom > y0 + eps and col.Nom <= y1 + eps then
			if col.Bottom and col.Bottom >= y0 - eps then
				col.Nom, col.Bottom, col.Material = nil, nil, nil
			else
				col.Nom = y0
			end
		end
		if col.Water and col.Water > y0 + eps then
			col.Water = nil
		end
	elseif mat == "Water" then
		if y1 > y0 + eps then
			col.Water = math.max(col.Water or y1, y1)
		end
	elseif y1 > y0 + eps then
		if not col.Nom or y1 >= col.Nom - eps then
			col.Nom = y1
			col.Material = mat
			col.Bottom = math.min(col.Bottom or y0, y0)
		end
	end
end

function TerrainPlan.Rasterize(plan: { Item }, cell: number, lift: number): { Cell: number, Cols: { [number]: { [number]: any } } }
	local cols: { [number]: { [number]: any } } = {}
	for _, item in plan do
		local x0, x1, z0, z1 = footprint(item)
		local y0, y1 = itemSpan(item)
		for ix = math.floor(x0 / cell), math.ceil(x1 / cell) - 1 do
			local x = (ix + 0.5) * cell
			for iz = math.floor(z0 / cell), math.ceil(z1 / cell) - 1 do
				local z = (iz + 0.5) * cell
				local inside, w = covers(item, x, z)
				if inside then
					local rowCols = cols[ix]
					if not rowCols then
						rowCols = {}
						cols[ix] = rowCols
					end
					local col = rowCols[iz]
					if not col then
						col = {}
						rowCols[iz] = col
					end
					paint(col, item.Material, y0, columnTop(item, w, y0, y1, cell))
				end
			end
		end
	end
	-- superfície: o sólido aparece `lift` acima do topo do bloco; a água só aparece se ficar acima do sólido
	for _, rowCols in cols do
		for _, col in rowCols do
			col.Top = if col.Nom then col.Nom + lift else nil
			if col.Water and col.Top and col.Water <= col.Top + 1e-6 then
				col.Water = nil
			end
		end
	end
	return { Cell = cell, Cols = cols }
end

function TerrainPlan.SurfaceAt(grid: { Cell: number, Cols: { [number]: { [number]: any } } }, x: number, z: number): any
	local rowCols = grid.Cols[math.floor(x / grid.Cell)]
	return rowCols and rowCols[math.floor(z / grid.Cell)]
end

function TerrainPlan.VoxelEstimate(plan: { Item }): number
	local total = 0
	for _, item in plan do
		local x0, x1, z0, z1 = footprint(item)
		local y0, y1 = itemSpan(item)
		total += (x1 - x0) * (y1 - y0) * (z1 - z0) / 64
	end
	return math.floor(total)
end

return TerrainPlan
