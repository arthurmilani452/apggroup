--[[
	TerrainPlan: o chão de terreno do Roblox (Task 21).
	Confere o plano pela "foto de cima" (TerrainPlan.Rasterize, colunas de 4 studs, o que vem depois pinta por cima),
	em SUPERFÍCIE (o que aparece no jogo: o sólido SurfaceLift acima do topo do bloco, a água no topo dela, o cilindro
	arredondado para o voxel; medido num servidor do Roblox, veja avenida/tools/smoke/terrain_check.py):
	sem buracos dentro dos muros, chão no nível certo, pista sem terreno por cima, praia com mar, nenhuma base na água,
	pisos lisos sem grama animada embaixo (com a faixa de mistura de material), morros só fora dos muros (fora o morro da
	tirolesa, Task 28: zipline_spec.luau) e o plano pequeno o bastante para ligar rápido.
]]
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local TP = t.require("ReplicatedStorage/Shared/TerrainPlan")
	local T = Config.Terrain
	local M = Config.Map
	local EPS = 1e-6
	local BLEND = T.Under.Blend

	local plan = TP.Build(Config)
	t.check(#plan > 50, "plano com blocos: " .. #plan)

	-- determinístico (mesmo plano no servidor, nos testes e na prévia)
	local again = TP.Build(Config)
	t.eq(#again, #plan, "mesmo número de blocos")
	local same = true
	for i, item in plan do
		local b = again[i]
		if not b or b.Kind ~= item.Kind or b.Material ~= item.Material then
			same = false
		else
			for k = 1, 3 do
				if b.Center[k] ~= item.Center[k] then
					same = false
				end
			end
		end
	end
	t.check(same, "Build devolve sempre o mesmo plano")

	-- materiais de terreno, com cor no Config, e formatos que o TerrainBuilder sabe desenhar
	local terrainMaterials = {}
	for _, name in
		{
			"Air", "Water", "Grass", "LeafyGrass", "Sand", "Ground", "Sandstone", "Asphalt", "Concrete", "Snow", "Rock", "Basalt",
			"CrackedLava", "Cobblestone", "Mud", "Slate", "Brick", "Glacier", "Ice", "Salt", "Limestone", "Pavement", "WoodPlanks",
		}
	do
		terrainMaterials[name] = true
	end
	local used: { [string]: boolean } = {}
	for i, item in plan do
		used[item.Material] = true
		t.check(terrainMaterials[item.Material] == true, ("bloco %d: material de terreno (%s)"):format(i, tostring(item.Material)))
		t.check(item.Material == "Air" or item.Material == "Water" or T.Colors[item.Material] ~= nil, "cor no Config para " .. tostring(item.Material))
		if item.Kind == "Block" or item.Kind == "Wedge" then
			t.check(item.Size[1] > 0 and item.Size[2] > 0 and item.Size[3] > 0, ("bloco %d com tamanho"):format(i))
		elseif item.Kind == "Cylinder" then
			t.check(item.Radius > 0 and item.Height > 0, ("cilindro %d com tamanho"):format(i))
			-- o FillCylinder arredonda a altura para o voxel: só os morros (fora dos muros) e o morro da tirolesa usam cilindro
			t.check(item.Tag == "hill" or item.Tag == "mound", "cilindro só nos morros: " .. tostring(item.Tag))
		else
			t.check(false, ("bloco %d de tipo desconhecido: %s"):format(i, tostring(item.Kind)))
		end
		-- água e apagar só com bordas e alturas no voxel (o sólido e a água não dividem voxel nos lagos)
		if item.Material == "Water" and item.Tag == "pond" then
			local y0 = item.Center[2] - item.Size[2] / 2
			t.check(y0 % T.Voxel == 0, "fundo da água do lago no voxel: " .. y0)
		end
	end
	t.check(used.Water == true, "o plano tem água")
	-- materiais medidos num servidor do Roblox: ondulados (até ±1,2 stud) e os que arredondam a altura para 2 studs.
	-- Chão, pisos, mar e lagos só com materiais lisos; os ondulados só nas manchas longe da pista e nos morros.
	local BUMPY = { Rock = true, Basalt = true, Slate = true, CrackedLava = true, Ice = true }
	local SNAPPED = { Concrete = true, Cobblestone = true, Pavement = true, Brick = true, WoodPlanks = true }
	for i, item in plan do
		t.check(not SNAPPED[item.Material], ("bloco %d (%s): %s arredonda a altura"):format(i, item.Tag, item.Material))
		if BUMPY[item.Material] then
			t.check(item.Tag == "patch" or item.Tag == "hill", ("bloco %d (%s): %s é ondulado"):format(i, item.Tag, item.Material))
		end
	end
	for name in T.Colors do
		t.check(used[name] == true, "cor de material sem uso no plano: " .. name)
	end

	-- pequeno o bastante para o servidor montar rápido
	local voxels = TP.VoxelEstimate(plan)
	t.check(voxels <= T.MaxVoxels, ("plano grande demais: %d voxels (teto %d)"):format(voxels, T.MaxVoxels))

	-- o chão de cada zona e do lado oeste em blocos alinhados aos voxels de 4 studs, com o topo descontando o SurfaceLift
	for _, item in plan do
		if item.Tag == "floor" then
			for k = 1, 3, 2 do
				local lo = item.Center[k] - item.Size[k] / 2
				local hi = item.Center[k] + item.Size[k] / 2
				t.check(lo % T.Voxel == 0 and hi % T.Voxel == 0, ("chão alinhado em 4: %s %g..%g"):format(item.Material, lo, hi))
			end
			local y1 = item.Center[2] + item.Size[2] / 2
			t.check(math.abs(y1 + T.SurfaceLift - T.Top) < EPS, "topo do bloco do chão = Top - SurfaceLift")
		end
	end

	local grid = TP.Rasterize(plan, T.Voxel, T.SurfaceLift)
	local function at(x: number, z: number)
		return TP.SurfaceAt(grid, x, z)
	end
	-- o morro da tirolesa (Task 28, Config.Terrain.Mound): o único lugar dentro dos muros acima do piso (zipline_spec.luau)
	local function inMound(x: number, z: number, pad: number): boolean
		local mound = T.Mound
		if not mound then
			return false
		end
		local r = mound.Tiers[1][1] + pad
		return (x - mound.X) ^ 2 + (z - mound.Z) ^ 2 <= r * r
	end

	-- 1. dentro dos muros: chão (ou água) em todo ponto de uma grade de 8 em 8, e nada acima do piso do chão
	local holes, high = 0, 0
	local E = T.Edge
	for x = E.West + 4, E.East - 4, 8 do
		for z = -E.Side + 4, E.Side - 4, 8 do
			local col = at(x, z)
			if not col or (col.Top == nil and col.Water == nil) then
				holes += 1
				if holes <= 5 then
					t.check(false, ("buraco no chão em x=%d z=%d"):format(x, z))
				end
			elseif ((col.Top and col.Top > T.Top + EPS) or (col.Water and col.Water > T.Top + EPS)) and not inMound(x, z, T.Voxel) then
				high += 1
				if high <= 5 then
					t.check(false, ("terreno acima do piso em x=%d z=%d (%s)"):format(x, z, tostring(col.Top)))
				end
			end
		end
	end
	t.eq(holes, 0, "pontos sem chão dentro dos muros")
	t.eq(high, 0, "pontos com terreno acima do piso dentro dos muros")
	-- e o chão seco fica exatamente no topo (fora do mar e dos lagos): bem abaixo do piso das peças (0,05)
	local function inPond(x: number, z: number, pad: number): boolean
		for _, p in T.Ponds do
			if math.abs(x - p.X) <= p.SizeX / 2 + pad and math.abs(z - p.Z) <= p.SizeZ / 2 + pad then
				return true
			end
		end
		return false
	end
	local B = T.Beach
	local zx0 = M.AvenueStartX + M.ZoneLength * (B.Zone - 1)
	local function inSea(x: number, z: number): boolean
		return x > zx0 - T.Voxel and x < zx0 + M.ZoneLength + T.Voxel and math.abs(z) >= B.Shore
	end
	local level = 0
	for x = E.West + 4, E.East - 4, 8 do
		for z = -E.Side + 4, E.Side - 4, 8 do
			local col = at(x, z)
			if col and not inSea(x, z) and not inPond(x, z, T.Voxel) and not inMound(x, z, T.Voxel) and (not col.Top or math.abs(col.Top - T.Top) > EPS) then
				level += 1
			end
		end
	end
	t.eq(level, 0, "pontos do chão seco fora do nível Top")

	-- 2. pista: nenhum terreno acima do asfalto, sem água e sem grama animada (que atravessaria o asfalto),
	-- contando a faixa de mistura de material de cada lado
	local roadTop = 0.12
	local x0, x1 = M.AvenueStartX, M.AvenueStartX + M.AvenueLength
	local roadBad = 0
	for x = x0, x1, 2 do
		for z = -(M.AvenueWidth / 2) - BLEND, M.AvenueWidth / 2 + BLEND, 2 do
			local col = at(x, z)
			if not col or not col.Top or col.Top >= roadTop or col.Water or col.Material == "Grass" then
				roadBad += 1
			end
		end
	end
	t.eq(roadBad, 0, "pontos da pista com terreno por cima, água ou grama")
	-- e nada ondulado perto da pista e das calçadas (o ondulado sobe até 1,2 stud)
	local bumpyNear = 0
	for x = x0, x1, 2 do
		for z = -(24 + BLEND + 2), 24 + BLEND + 2, 2 do
			local col = at(x, z)
			if col and BUMPY[col.Material] then
				bumpyNear += 1
			end
		end
	end
	t.eq(bumpyNear, 0, "material ondulado perto da pista")

	-- 3. praia: mar dos dois lados, no nível da água e acima da areia; areia seca entre a pista e o mar
	local wet, dry = 0, 0
	for x = zx0 + B.Margin + 8, zx0 + M.ZoneLength - B.Margin - 8, 8 do
		for _, side in { -1, 1 } do
			for d = B.Shore + 4, E.Side + 100, 8 do
				local col = at(x, side * d)
				if col and col.Water and math.abs(col.Water - B.WaterTop) < EPS and col.Top and col.Top < col.Water then
					wet += 1
				else
					dry += 1
				end
			end
			for d = M.AvenueWidth / 2 + 8, B.Shore - 4, 8 do
				local col = at(x, side * d)
				t.check(col ~= nil and col.Water == nil and col.Material == "Sand", ("areia seca na praia em x=%d z=%d"):format(x, side * d))
			end
			-- a areia desce em rampa: mais fundo longe da beira, até o fundo do mar
			local near, far = at(x, side * (B.Shore + 2)), at(x, side * (B.Shore + B.Slope + 8))
			t.check(near and far and near.Top > far.Top and math.abs(far.Top - B.SeaBed) < EPS, ("rampa da praia em x=%d"):format(x))
		end
	end
	t.check(wet > 100, "a praia tem mar: " .. wet)
	t.eq(dry, 0, "pontos do mar sem água no nível certo")

	-- água só no mar da praia e nos lagos
	local strayWater = 0
	for ix, row in grid.Cols do
		for iz, col in row do
			if col.Water then
				local x, z = (ix + 0.5) * grid.Cell, (iz + 0.5) * grid.Cell
				if not inSea(x, z) and not inPond(x, z, 0) then
					strayWater += 1
				end
			end
		end
	end
	t.eq(strayWater, 0, "água fora do mar e dos lagos")
	for _, p in T.Ponds do
		local col = at(p.X, p.Z)
		t.check(col ~= nil and col.Water ~= nil and math.abs(col.Water - B.WaterTop) < EPS, ("lago em %d, %d tem água no nível do mar"):format(p.X, p.Z))
		t.check(col ~= nil and col.Top ~= nil and math.abs(col.Top - T.PondFloor) < EPS and col.Material == "Mud", ("fundo do lago em %d, %d"):format(p.X, p.Z))
		for k = 1, 3, 2 do
			local lo = (if k == 1 then p.X - p.SizeX / 2 else p.Z - p.SizeZ / 2)
			t.check(lo % T.Voxel == 0, "borda do lago no voxel")
		end
	end

	-- 4. bases: terreno plano, sem água em nenhum ponto, e sem grama animada embaixo dos pisos (Walk, HousePad, FarmPad)
	local function plotPoint(ang: number, u: number, w: number): (number, number)
		local th = math.rad(ang)
		local cx, cz = M.PlotRadius * math.cos(th), M.PlotRadius * math.sin(th)
		local r = math.atan2(-math.cos(th), -math.sin(th))
		return cx + u * math.cos(r) + w * math.sin(r), cz - u * math.sin(r) + w * math.cos(r)
	end
	for i, ang in M.PlotAngles do
		local flatBad = 0
		for u = -M.PlotWidth / 2, M.PlotWidth / 2, 4 do
			for w = -M.PlotDepth / 2, M.PlotDepth / 2, 4 do
				local x, z = plotPoint(ang, u, w)
				local col = at(x, z)
				if not col or col.Water or not col.Top or math.abs(col.Top - T.Top) > EPS then
					flatBad += 1
				end
			end
		end
		t.eq(flatBad, 0, ("base %d: pontos fora do chão plano ou na água"):format(i))
		for _, pad in T.Under.Pads do
			local hu, hw = pad.SizeU / 2 + BLEND, pad.SizeW / 2 + BLEND
			for u = pad.U - hu, pad.U + hu, 2 do
				for w = pad.W - hw, pad.W + hw, 2 do
					local col = at(plotPoint(ang, u, w))
					t.check(col ~= nil and col.Material ~= "Grass", ("base %d: grama animada embaixo do piso em u=%g w=%g"):format(i, u, w))
				end
			end
		end
	end

	-- 5. praça e caminhos da praça até as bases: sem grama animada embaixo (com a faixa de mistura)
	local plazaR = M.PlazaRadius + BLEND
	for x = -plazaR, plazaR, 3 do
		for z = -plazaR, plazaR, 3 do
			if x * x + z * z <= plazaR * plazaR then
				local col = at(x, z)
				t.check(col ~= nil and col.Material ~= "Grass" and col.Water == nil, ("praça em %d, %d"):format(x, z))
			end
		end
	end
	for _, slab in M.ShopBay do -- e a vaga do Ferro-Velho, do lado de fora dela
		local c, s = math.cos(math.rad(slab.Yaw)), math.sin(math.rad(slab.Yaw))
		for u = -slab.W / 2 - BLEND, slab.W / 2 + BLEND, 2 do
			for w = -slab.D / 2 - BLEND, slab.D / 2 + BLEND, 2 do
				local x, z = slab.X + u * c + w * s, slab.Z - u * s + w * c
				local col = at(x, z)
				t.check(col ~= nil and col.Material ~= "Grass" and col.Water == nil, ("vaga do Ferro-Velho em %d, %d"):format(x, z))
			end
		end
	end
	local pathHalf = 4.65 + BLEND -- caminho de 8 com as bordas de pedra (gerador) e a faixa de mistura
	for _, ang in M.PlotAngles do
		local th = math.rad(ang)
		local c, s = math.cos(th), math.sin(th)
		for r = M.PlazaRadius, M.PlotRadius - M.PlotDepth / 2, 2 do
			for off = -pathHalf, pathHalf, pathHalf / 3 do
				local x, z = r * c - off * s, r * s + off * c
				local col = at(x, z)
				t.check(col ~= nil and col.Material ~= "Grass", ("caminho %d: grama animada em r=%d"):format(ang, r))
			end
		end
	end

	-- 6. o chão de cada zona é o do Config (a maior parte), e as manchas aparecem
	for n, zone in T.Zones do
		local zx = M.AvenueStartX + M.ZoneLength * (n - 1)
		local count: { [string]: number } = {}
		local total = 0
		for x = zx + 6, zx + M.ZoneLength - 6, 4 do
			for d = 30, 250, 4 do
				for _, side in { -1, 1 } do
					local col = at(x, side * d)
					if col and col.Material and not col.Water then
						count[col.Material] = (count[col.Material] or 0) + 1
						total += 1
					end
				end
			end
		end
		t.check((count[zone.Floor] or 0) >= total * 0.5, ("zona %d: chão de %s (%d de %d)"):format(n, zone.Floor, count[zone.Floor] or 0, total))
		if zone.Patch and (zone.Patches or 0) > 0 then
			t.check((count[zone.Patch] or 0) > 0, ("zona %d: manchas de %s"):format(n, zone.Patch))
		end
	end

	-- 7. morros: só fora dos muros, de cada material pedido, e sem passar o pé para dentro
	local hills: { [string]: number } = {}
	for _, item in plan do
		local yTop = item.Center[2] + (if item.Kind == "Cylinder" then item.Height else item.Size[2]) / 2
		if item.Tag == "mound" then
			t.check(inMound(item.Center[1], item.Center[3], 0) and item.Radius <= T.Mound.Tiers[1][1], "o morro da tirolesa é o do Config")
		elseif yTop + T.SurfaceLift > T.Top + EPS and item.Material ~= "Air" and item.Material ~= "Water" then
			t.check(item.Tag == "hill", "só os morros passam do topo do chão: " .. tostring(item.Tag))
			hills[item.Material] = (hills[item.Material] or 0) + 1
			local x, z = item.Center[1], item.Center[3]
			local r = if item.Kind == "Cylinder" then item.Radius else math.max(item.Size[1], item.Size[3]) / 2
			local outside = x + r <= E.West - T.Hills.Gap + EPS
				or x - r >= E.East + T.Hills.Gap - EPS
				or math.abs(z) - r >= E.Side + T.Hills.Gap - EPS
			t.check(outside, ("morro dentro dos muros em x=%g z=%g (raio %g)"):format(x, z, r))
		end
	end
	for _, zone in T.Zones do
		if zone.Hill then
			t.check((hills[zone.Hill] or 0) > 0, "morros de " .. zone.Hill)
		end
	end
	t.check((hills[T.West.Floor] or 0) > 0, "morros atrás das bases")
	local tallest = -math.huge
	for _, rowCols in grid.Cols do
		for _, col in rowCols do
			if col.Top and col.Top > tallest then
				tallest = col.Top
			end
		end
	end
	t.check(tallest > T.Top + T.Hills.Height[1], "os morros aparecem acima do chão: " .. tallest)
end
