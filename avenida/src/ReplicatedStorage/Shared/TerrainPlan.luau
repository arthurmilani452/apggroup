--[[
	TerrainPlan (ModuleScript em ReplicatedStorage > Shared)
	O plano do chão de terreno do Roblox (Task 21): grama, areia, mar, manchas, pisos embaixo das peças lisas e morros.
	Puro (sem serviços do Roblox): o servidor (TerrainBuilder), os testes (Lune) e a prévia do mapa usam o mesmo plano.

	TerrainPlan.Build(Config) -> lista de blocos, na ordem em que o Terrain recebe (o que vem depois pinta por cima):
	  { Kind = "Block", Center = {x, y, z}, Size = {sx, sy, sz}, Yaw = graus em Y, Material = "Grass", Tag = "floor" }
	  { Kind = "Cylinder", Center = {x, y, z}, Radius = r, Height = h, Material = "Water", Tag = "pond" } (em pé)
	  Material "Air" apaga; "Water" enche de água. Tag diz para que serve (floor, patch, sea, pond, under, hill).
	TerrainPlan.Rasterize(plan, cell) -> grade vista de cima: Cols[ix][iz] = { Top, Bottom, Material, Water }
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
	local top, bottom = T.Top, T.Bottom
	local plan: { Item } = {}
	local rand = newRng(T.Seed)

	local function snap(v: number): number
		return math.floor(v / V + 0.5) * V
	end
	-- bloco pelos limites (x0..x1, y0..y1, z0..z1), sem giro
	local function block(tag: string, mat: string, x0: number, x1: number, y0: number, y1: number, z0: number, z1: number)
		table.insert(plan, {
			Kind = "Block",
			Center = { (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 },
			Size = { x1 - x0, y1 - y0, z1 - z0 },
			Yaw = 0,
			Material = mat,
			Tag = tag,
		})
	end
	-- bloco girado em Y pelo centro (cx, cz) e tamanho no chão (su ao longo do X local, sw ao longo do Z local)
	local function turned(tag: string, mat: string, cx: number, cz: number, su: number, sw: number, yaw: number, y0: number, y1: number)
		table.insert(plan, {
			Kind = "Block",
			Center = { cx, (y0 + y1) / 2, cz },
			Size = { su, y1 - y0, sw },
			Yaw = yaw,
			Material = mat,
			Tag = tag,
		})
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

	-- 2. manchas redondas (troca só o material da superfície)
	local roadClear = T.Under.Road.Half + T.Patch.RoadGap
	local function patches(mat: string, count: number, x0: number, x1: number, avoid: (number, number, number) -> boolean)
		for _ = 1, count do
			local r = rand(T.Patch.Radius[1], T.Patch.Radius[2])
			local x = rand(x0 + r, x1 - r)
			local z = rand(-(X.Side - 4 - r), X.Side - 4 - r)
			if not avoid(x, z, r) then
				cylinder("patch", mat, x, z, r, top - V, top)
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

	-- 3. mar da praia (dos dois lados): degrau raso e fundo de areia, água por cima, areia seca nas pontas
	do
		local x0, x1 = zoneX(B.Zone)
		local s0, s1 = x0 + B.Margin, x1 - B.Margin
		for _, side in { -1, 1 } do
			local function zr(a: number, b: number): (number, number)
				if side > 0 then
					return a, b
				end
				return -b, -a
			end
			local shelf0, shelf1 = zr(B.Shore, B.Shore + B.Shelf)
			local deep0, deep1 = zr(B.Shore + B.Shelf, B.Far)
			local all0, all1 = zr(B.Shore, B.Far)
			block("sea", "Sand", s0, s1, bottom, B.ShelfTop, shelf0, shelf1)
			block("sea", "Sand", s0, s1, B.SeaBottom, B.SeaBed, deep0, deep1)
			block("sea", "Sand", x0, s0, bottom, top, all0, all1)
			block("sea", "Sand", s1, x1, bottom, top, all0, all1)
			block("sea", "Water", s0, s1, B.ShelfTop, B.WaterTop, shelf0, shelf1)
			block("sea", "Water", s0, s1, B.SeaBed, B.WaterTop, deep0, deep1)
		end
	end

	-- 4. lagos: apaga o chão, põe fundo de lama e enche de água até o nível do mar
	for _, p in T.Ponds do
		cylinder("pond", "Air", p.X, p.Z, p.Radius, T.PondFloor, top + V)
		cylinder("pond", "Mud", p.X, p.Z, p.Radius, bottom, T.PondFloor)
		cylinder("pond", "Water", p.X, p.Z, p.Radius, T.PondFloor, B.WaterTop)
	end

	-- 5. embaixo das peças lisas: pista com calçadas, praça, caminhos e pisos das bases (sem grama animada)
	local U = T.Under
	block("under", U.Road.Material, U.Road.From, U.Road.To, bottom, top, -U.Road.Half, U.Road.Half)
	cylinder("under", U.Plaza.Material, 0, 0, U.Plaza.Radius, bottom, top)
	local r0 = M.PlazaRadius - U.Path.Inside
	local r1 = M.PlotRadius - M.PlotDepth / 2 + U.Path.Inside
	for _, ang in M.PlotAngles do
		local th = math.rad(ang)
		local yaw = math.deg(math.atan2(-math.cos(th), -math.sin(th))) -- frente da base virada para a praça
		local mid = (r0 + r1) / 2
		turned("under", U.Path.Material, mid * math.cos(th), mid * math.sin(th), U.Path.Width, r1 - r0, yaw, bottom, top)
		local cx, cz = M.PlotRadius * math.cos(th), M.PlotRadius * math.sin(th)
		local r = math.rad(yaw)
		for _, pad in U.Pads do
			local x = cx + pad.U * math.cos(r) + pad.W * math.sin(r)
			local z = cz - pad.U * math.sin(r) + pad.W * math.cos(r)
			turned("under", U.PadMaterial, x, z, pad.SizeU + 2 * U.PadMargin, pad.SizeW + 2 * U.PadMargin, yaw, bottom, top)
		end
	end

	-- lojas em zona de grama animada: o piso da loja é fino, a grama atravessaria
	local shopIds = {}
	for id in Config.Shops do
		table.insert(shopIds, id)
	end
	table.sort(shopIds) -- ordem fixa (pairs não tem ordem)
	for _, id in shopIds do
		local shop = Config.Shops[id]
		local zone = T.Zones[shop.Zone]
		if shop.Enabled and shop.Side and zone and zone.Floor == "Grass" then
			local x = M.AvenueStartX + shop.Start
			local z0, z1 = U.Shop.From, U.Shop.From + U.Shop.Depth
			if shop.Side < 0 then
				z0, z1 = -z1, -z0
			end
			block("under", U.PadMaterial, x - U.Shop.Width / 2, x + U.Shop.Width / 2, bottom, top, z0, z1)
		end
	end

	-- 6. morros baixos fora dos muros: anéis de cilindros (o terreno arredonda os degraus)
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

	return plan
end

-- Fundo e topo de um bloco do plano
local function itemSpan(item: Item): (number, number)
	local h = if item.Kind == "Block" then (item.Size :: { number })[2] else item.Height :: number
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

-- O ponto (x, z) está dentro do bloco visto de cima? (o mesmo giro do CFrame.Angles(0, yaw, 0))
local function covers(item: Item, x: number, z: number): boolean
	local dx, dz = x - item.Center[1], z - item.Center[3]
	if item.Kind == "Cylinder" then
		local r = item.Radius :: number
		return dx * dx + dz * dz <= r * r
	end
	local size = item.Size :: { number }
	local yaw = math.rad(item.Yaw or 0)
	local c, s = math.cos(yaw), math.sin(yaw)
	local u = c * dx - s * dz
	local w = s * dx + c * dz
	return math.abs(u) <= size[1] / 2 + 1e-9 and math.abs(w) <= size[3] / 2 + 1e-9
end

-- Pinta um bloco numa coluna (o centro da coluna está dentro dele), como o voxel do Roblox: o último ganha
local function paint(col: any, mat: string, y0: number, y1: number)
	local eps = 1e-6
	if mat == "Air" then
		if col.Top and col.Top > y0 + eps and col.Top <= y1 + eps then
			if col.Bottom and col.Bottom >= y0 - eps then
				col.Top, col.Bottom, col.Material = nil, nil, nil
			else
				col.Top = y0
			end
		end
		if col.Water and col.Water > y0 + eps then
			col.Water = nil
		end
	elseif mat == "Water" then
		if not col.Top or col.Top < y1 - eps then
			col.Water = math.max(col.Water or y1, y1)
		end
	else
		if not col.Top or y1 >= col.Top - eps then
			col.Top = y1
			col.Material = mat
			col.Bottom = math.min(col.Bottom or y0, y0)
			if col.Water and col.Water <= y1 + eps then
				col.Water = nil
			end
		end
	end
end

function TerrainPlan.Rasterize(plan: { Item }, cell: number): { Cell: number, Cols: { [number]: { [number]: any } } }
	local cols: { [number]: { [number]: any } } = {}
	for _, item in plan do
		local x0, x1, z0, z1 = footprint(item)
		local y0, y1 = itemSpan(item)
		for ix = math.floor(x0 / cell), math.ceil(x1 / cell) - 1 do
			local x = (ix + 0.5) * cell
			for iz = math.floor(z0 / cell), math.ceil(z1 / cell) - 1 do
				local z = (iz + 0.5) * cell
				if covers(item, x, z) then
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
					paint(col, item.Material, y0, y1)
				end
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
