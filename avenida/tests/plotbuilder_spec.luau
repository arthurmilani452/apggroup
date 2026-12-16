--[[
	PlotBuilder (Task 22): roda o PlotBuilder DE VERDADE no Lune (@lune/roblox, pelo shim da prévia:
	avenida/tools/preview/plotshim.luau) nos terrenos do lugar gerado (avenida/place, para pegar as âncoras e os
	pisos de cada terreno), para as casas 1 a 4 com os cercados 0 a 3, e confere:
	- nomes e atributos que o resto do jogo lê: Built, Door (PlotIndex, DoorPlot<i>), Piston1..N (uma por vaga,
	  os melhores primeiro, PistonId), Vault (PlotIndex), Gate (GatePlot, GatePlot<i>) só com cercado, as peças
	  do cercado no grupo do portão e FarmMachine1..N pela faixa da farm;
	- toda peça dentro do terreno de 60 x 70 (no espaço do terreno) e no máximo 400 peças por base;
	- enfeite não colide nem entra em consulta (só paredes, pisos, telhado, cercado, portão e porta colidem);
	- solda: o que gira com a porta e corre com a haste está soldado nela (WeldConstraint), o resto ancorado;
	- porta e travas abrindo como o Invasion faz (ClosedPivot): a haste recolhida sai do vão da porta e fica
	  dentro do cilindro; fechada, atravessa a porta;
	- nenhuma peça visível com face coplanar virada para o mesmo lado e área em comum (cintilação), contando os
	  pisos do próprio terreno (caminho, pátio, terra da farm, estacas);
	- o mesmo terreno com os mesmos níveis sai igual (cores e posições).
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local SHARED = "avenida/src/ReplicatedStorage/Shared"
local BUILDER = "avenida/src/ServerScriptService/Game/PlotBuilder.luau"
local MAX_PARTS = 400
local EPS = 1e-3

-- só estas peças colidem (o resto é enfeite)
local STRUCTURE = {
	WallL = true, WallR = true, WallBack = true, WallFrontL = true, WallFrontR = true, Lintel = true, Floor = true,
	Floor2 = true, Threshold = true, Gable = true, Roof = true, Landing = true, Balcony = true, Door = true, Gate = true,
	FenceL = true, FenceR = true, FenceBack = true, FenceFrontL = true, FenceFrontR = true, Base = true, Body = true,
	Vault = true,
}

local function round(v: number): number
	return math.floor(v * 1000 + 0.5) / 1000
end

-- rotação de uma peça no espaço do terreno: matriz 3x3 (linhas) e se é alinhada aos eixos (só 0 e ±1)
local function localFrame(base: any, cf: any): ({ { number } }, any, boolean)
	local rel = base:ToObjectSpace(cf)
	local c = { rel:GetComponents() }
	local R = { { c[4], c[5], c[6] }, { c[7], c[8], c[9] }, { c[10], c[11], c[12] } }
	local aligned = true
	for i = 1, 3 do
		for j = 1, 3 do
			local a = math.abs(R[i][j])
			if a > 1e-4 and math.abs(a - 1) > 1e-4 then
				aligned = false
			end
		end
	end
	return R, rel.Position, aligned
end

-- meia-caixa no espaço do terreno (para qualquer giro)
local function halfExtents(R: { { number } }, size: any): { number }
	local s = { size.X / 2, size.Y / 2, size.Z / 2 }
	local h = {}
	for i = 1, 3 do
		h[i] = math.abs(R[i][1]) * s[1] + math.abs(R[i][2]) * s[2] + math.abs(R[i][3]) * s[3]
	end
	return h
end

local function fullName(part: any): string
	local names = { part.Name }
	local p = part.Parent
	while p and p.Name ~= "Built" and not (p.Parent and p.Parent.Name == "Plots") do
		table.insert(names, 1, p.Name)
		p = p.Parent
	end
	return table.concat(names, ".")
end

-- faces de uma peça alinhada: { eixo (1..3), sinal, plano, {lo, hi} nos outros dois eixos }
-- cunha: só as faces de verdade (fundo -Y, costas +Z e os dois lados ±X); bloco: as 6
local function faces(part: any, R: { { number } }, pos: any, size: any): { any }
	local h = halfExtents(R, size)
	local c = { pos.X, pos.Y, pos.Z }
	local real: { any }? = nil
	if part.ClassName == "WedgePart" then
		real = {}
		for _, n in { { 0, -1, 0 }, { 0, 0, 1 }, { 1, 0, 0 }, { -1, 0, 0 } } do
			-- normal no espaço do terreno = R * n
			local w = { 0, 0, 0 }
			for i = 1, 3 do
				w[i] = R[i][1] * n[1] + R[i][2] * n[2] + R[i][3] * n[3]
			end
			for i = 1, 3 do
				if math.abs(w[i]) > 0.5 then
					real[i * 2 + (if w[i] > 0 then 1 else 0)] = true
				end
			end
		end
	end
	local list = {}
	for axis = 1, 3 do
		for _, sign in { -1, 1 } do
			if not real or real[axis * 2 + (if sign > 0 then 1 else 0)] then
				local others = {}
				for k = 1, 3 do
					if k ~= axis then
						table.insert(others, { c[k] - h[k], c[k] + h[k] })
					end
				end
				table.insert(list, { axis = axis, sign = sign, plane = c[axis] + sign * h[axis], spans = others })
			end
		end
	end
	return list
end

-- pares de faces coplanares, viradas para o mesmo lado, com área em comum (como o check_overlaps do gerador)
local function overlaps(entries: { any }): { string }
	local buckets: { [string]: { any } } = {}
	for _, e in entries do
		for _, f in e.faces do
			local key = ("%d|%d|%.3f"):format(f.axis, f.sign, round(f.plane))
			buckets[key] = buckets[key] or {}
			table.insert(buckets[key], { f = f, name = e.name })
		end
	end
	local problems, seen = {}, {}
	for key, list in buckets do
		if #list >= 2 then
			table.sort(list, function(a, b)
				return a.f.spans[1][1] < b.f.spans[1][1]
			end)
			for i = 1, #list do
				local a = list[i]
				for j = i + 1, #list do
					local b = list[j]
					if b.f.spans[1][1] >= a.f.spans[1][2] - EPS then
						break
					end
					local o2 = math.min(a.f.spans[2][2], b.f.spans[2][2]) - math.max(a.f.spans[2][1], b.f.spans[2][1])
					local msg = ("%s x %s (face %s)"):format(a.name, b.name, key)
					if o2 > EPS and not seen[msg] then
						seen[msg] = true
						table.insert(problems, msg)
					end
				end
			end
		end
	end
	table.sort(problems)
	return problems
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local CombatRules = t.require("ReplicatedStorage/Shared/CombatRules")
	-- a peça vista pelo Combat (CombatRules.SeeThrough): golpe e tiro passam?
	local function seeThrough(part: any): boolean
		return CombatRules.SeeThrough({
			IsPart = true,
			Gate = part:GetAttribute("GatePlot") ~= nil,
			Transparency = part.Transparency,
			CanCollide = part.CanCollide,
			Character = false,
		})
	end
	local Shim = luau.load(fs.readFile("avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })()
	local sources = { PlotBuilder = fs.readFile(BUILDER) }
	for _, entry in fs.readDir(SHARED) do
		if string.sub(entry, -5) == ".luau" then
			sources[string.sub(entry, 1, -6)] = fs.readFile(SHARED .. "/" .. entry)
		end
	end
	local builder = Shim.Load(sources)
	t.check(fs.isFile(PLACE), "falta o lugar gerado (python3 avenida/builder/build.py)")
	local game = roblox.deserializePlace(fs.readFile(PLACE))
	local plots = game:GetService("Workspace"):FindFirstChild("Plots")
	local function plotModel(i: number): any
		for _, p in plots:GetChildren() do
			if p:GetAttribute("Index") == i then
				return p
			end
		end
		return nil
	end

	local P = Config.Pistons
	local Sink = Config.Invasion.PistonSink
	local Look = Config.PlotLook
	local farms = { 1, 5, 10 }
	local machinesFor = { [1] = 1, [5] = 2, [10] = 3 }
	local checkedTotal = 0
	local maxParts, maxAt = 0, ""
	local combo = 0

	for house = 1, 4 do
		for fence = 0, 3 do
			combo += 1
			local index = (combo - 1) % Config.Map.PlotCount + 1
			local plot = plotModel(index)
			t.check(plot ~= nil, "terreno " .. index .. " no lugar")
			if not plot then
				continue
			end
			local farm = farms[(combo - 1) % 3 + 1]
			local data = { House = house, Fence = fence, Farm = farm, Pistons = { Ferro = 2, Aco = 1, Blindado = 1 } }
			local label = ("casa %d, cercado %d, farm %d (terreno %d)"):format(house, fence, farm, index)
			local built = Shim.Build(builder, plot, index, data)
			t.check(built ~= nil and built.Name == "Built" and built:IsA("Folder"), label .. ": pasta Built")
			if not built then
				continue
			end
			local base = plot:FindFirstChild("Anchors").CFrame
			local slots = Config.House[house].Slots

			-- nomes e atributos
			local door = built:FindFirstChild("Door")
			t.check(door and door:IsA("BasePart"), label .. ": Door")
			if door then
				t.eq(door:GetAttribute("PlotIndex"), index, label .. ": Door.PlotIndex")
				t.eq(door.CollisionGroup, Config.Plots.Groups.Door .. index, label .. ": grupo da porta")
				t.check(door.CanCollide and door.Anchored and door.Transparency == 0, label .. ": porta sólida, ancorada e visível")
			end
			local lastPoints = math.huge
			for k = 1, slots do
				local pis = built:FindFirstChild("Piston" .. k)
				t.check(pis and pis:IsA("BasePart"), ("%s: Piston%d"):format(label, k))
				if pis then
					local id = pis:GetAttribute("PistonId")
					t.check(P[id] ~= nil and P[id].Enabled, ("%s: Piston%d.PistonId = %s"):format(label, k, tostring(id)))
					local pts = P[id] and P[id].Points or 0
					t.check(pts <= lastPoints, label .. ": pistões melhores primeiro")
					lastPoints = pts
				end
			end
			t.check(built:FindFirstChild("Piston" .. (slots + 1)) == nil, label .. ": nenhuma trava além das vagas")
			local vault = built:FindFirstChild("Vault")
			t.check(vault and vault:IsA("BasePart") and vault:GetAttribute("PlotIndex") == index, label .. ": Vault com PlotIndex")
			t.check(vault and vault.CanCollide and vault.Transparency == 0, label .. ": cofre sólido e visível (como antes)")
			local gate = built:FindFirstChild("Gate")
			if fence == 0 then
				t.check(gate == nil, label .. ": sem cercado, sem portão")
			else
				t.check(gate and gate:IsA("BasePart"), label .. ": Gate")
				if gate then
					t.eq(gate:GetAttribute("GatePlot"), index, label .. ": Gate.GatePlot")
					t.eq(gate.CollisionGroup, Config.Plots.Groups.Gate .. index, label .. ": grupo do portão")
					t.check(gate.CanCollide and gate.CanQuery, label .. ": portão sólido e consultável (golpes)")
					t.check(not seeThrough(gate), label .. ": o portão segura golpe e tiro")
				end
				local fenceModel = built:FindFirstChild("Fence")
				for _, name in { "FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR" } do
					local piece = fenceModel and fenceModel:FindFirstChild(name)
					t.check(piece and piece.CanCollide and piece.CollisionGroup == Config.Plots.Groups.Gate .. index, label .. ": " .. name .. " no grupo do portão")
					if piece then
						-- linha de visão (decisão R18): madeira e alambrado deixam golpe e tiro passar (caixa invisível,
						-- os vãos que se vê), o muro de tijolo segura; a caixa nunca é portão
						t.check(piece:GetAttribute("GatePlot") == nil, label .. ": " .. name .. " não é portão")
						if fence <= 2 then
							t.check(piece.Transparency >= Config.Combat.SeeThrough and piece.CanCollide, label .. ": " .. name .. " invisível e sólida")
							t.check(seeThrough(piece), label .. ": golpe e tiro passam por " .. name)
						else
							t.check(piece.Transparency < Config.Combat.SeeThrough and piece.CanCollide, label .. ": " .. name .. " (muro) visível e sólido")
							t.check(not seeThrough(piece), label .. ": o muro " .. name .. " segura golpe e tiro")
						end
						-- a linha do cercado não mudou (o Plots mede "dentro" por Config.PlotLook.Wall)
						local rel = base:ToObjectSpace(piece.CFrame).Position
						local thick = if name == "FenceL" or name == "FenceR" then piece.Size.X else piece.Size.Z
						t.check(math.abs(thick - Look.Wall) < EPS, label .. ": " .. name .. " com a espessura do Wall")
						if name == "FenceL" or name == "FenceR" then
							t.check(math.abs(math.abs(rel.X) - (Config.Map.PlotWidth / 2 - Look.Wall / 2)) < EPS, label .. ": " .. name .. " na borda")
						elseif name == "FenceBack" then
							t.check(math.abs(rel.Z + (Config.Map.PlotDepth / 2 - Look.Wall / 2)) < EPS, label .. ": FenceBack na borda")
						end
					end
				end
			end
			for k = 1, 3 do
				local machine = built:FindFirstChild("FarmMachine" .. k)
				t.check((machine ~= nil) == (k <= machinesFor[farm]), ("%s: FarmMachine%d"):format(label, k))
			end

			-- peças: dentro do terreno, quantidade, enfeite sem colisão, soldas
			local parts = Shim.Parts(built)
			if #parts > maxParts then
				maxParts, maxAt = #parts, label
			end
			t.check(#parts <= MAX_PARTS, ("%s: %d peças (máximo %d)"):format(label, #parts, MAX_PARTS))
			local entries = {}
			local outside, flags, welds = {}, {}, {}
			for _, part in parts do
				local R, pos, aligned = localFrame(base, part.CFrame)
				local h = halfExtents(R, part.Size)
				if math.abs(pos.X) + h[1] > Config.Map.PlotWidth / 2 + EPS or math.abs(pos.Z) + h[3] > Config.Map.PlotDepth / 2 + EPS then
					table.insert(outside, fullName(part))
				end
				if part.CanCollide and not STRUCTURE[part.Name] then
					table.insert(flags, fullName(part) .. " colide")
				end
				if not part.CanCollide and (part.CanQuery or part.CanTouch) then
					table.insert(flags, fullName(part) .. " entra em consulta/toque")
				end
				local weld = part:FindFirstChildOfClass("WeldConstraint")
				if part.Anchored then
					t.check(weld == nil, fullName(part) .. ": ancorada e soldada")
				else
					local root = weld and weld.Part0
					local ok = weld ~= nil and weld.Part1 == part and root ~= nil and root.Anchored
						and (root == door or string.match(root.Name, "^Piston%d+$") ~= nil)
					if not ok then
						table.insert(welds, fullName(part))
					end
				end
				local round_ = part.ClassName == "Part" and part.Shape ~= roblox.Enum.PartType.Block
				if part.Transparency < 1 and aligned and not round_ then
					table.insert(entries, { name = fullName(part), faces = faces(part, R, pos, part.Size) })
				end
			end
			t.check(#outside == 0, label .. ": fora do terreno: " .. table.concat(outside, ", ", 1, math.min(#outside, 6)))
			t.check(#flags == 0, label .. ": enfeites: " .. table.concat(flags, ", ", 1, math.min(#flags, 6)))
			t.check(#welds == 0, label .. ": soltas sem solda na porta/trava: " .. table.concat(welds, ", ", 1, math.min(#welds, 6)))
			checkedTotal += #entries

			-- os pisos do próprio terreno entram no teste de cintilação
			for _, part in plot:GetChildren() do
				if part:IsA("BasePart") and part.Transparency < 1 then
					local R, pos, aligned = localFrame(base, part.CFrame)
					if aligned then
						table.insert(entries, { name = "terreno." .. part.Name, faces = faces(part, R, pos, part.Size) })
					end
				end
			end
			local problems = overlaps(entries)
			t.check(#problems == 0, label .. ": faces coplanares: " .. table.concat(problems, "; ", 1, math.min(#problems, 12)))

			-- a porta gira como no Invasion e os enfeites dela vão junto (soldados)
			if door then
				local decor = 0
				for _, d in door:GetChildren() do
					if d:IsA("BasePart") then
						decor += 1
					end
				end
				t.check(decor >= 2, label .. ": enfeites da porta soldados nela")
			end
			-- travas: fechadas atravessam a porta; recolhidas (Invasion: desce PistonSink do Y local) saem do vão
			-- e a haste fica dentro do cilindro
			if door then
				local dl = base:ToObjectSpace(door.CFrame).Position
				local half = door.Size.X / 2
				for k = 1, slots do
					local root = built:FindFirstChild("Piston" .. k)
					if root then
						local closed = root.CFrame
						local open = closed * roblox.CFrame.new(0, -root.Size.Y * Sink, 0)
						local function ends(cf: any): (number, number)
							local a = base:ToObjectSpace(cf * roblox.CFrame.new(0, -root.Size.Y / 2, 0)).Position.X
							local b = base:ToObjectSpace(cf * roblox.CFrame.new(0, root.Size.Y / 2, 0)).Position.X
							return math.min(a, b), math.max(a, b)
						end
						local c0, c1 = ends(closed)
						local o0, o1 = ends(open)
						t.check(c0 < dl.X - half and c1 > dl.X + half - 0.3, label .. ": trava fechada atravessa a porta")
						t.check(o1 < dl.X - half + 0.5, ("%s: trava %d recolhida sai do vão (ponta em %.2f)"):format(label, k, o1 - dl.X))
						-- a haste recolhida fica dentro do cilindro (o mais à esquerda das peças da trava)
						local locks = built:FindFirstChild("Locks")
						local barrelLeft = math.huge
						for _, b in locks and locks:GetChildren() or {} do
							if b.Name == "Barrel" then
								local bp = base:ToObjectSpace(b.CFrame).Position
								if math.abs(bp.Y - base:ToObjectSpace(closed).Position.Y) < 0.01 then
									barrelLeft = math.min(barrelLeft, bp.X - b.Size.X / 2)
								end
							end
						end
						t.check(o0 >= barrelLeft - EPS, label .. ": haste recolhida dentro do cilindro")
						local rod = root:FindFirstChild("Rod")
						t.check(rod ~= nil and rod:FindFirstChildOfClass("WeldConstraint") ~= nil, label .. ": haste soldada na trava")
					end
				end
			end
		end
	end
	-- o pior caso de peças: cada casa com cada cercado, farm 10 (3 máquinas) e todas as vagas ocupadas
	for house = 1, 4 do
		for fence = 0, 3 do
			local built = Shim.Build(builder, plotModel(4), 4, { House = house, Fence = fence, Farm = 10, Pistons = { Blindado = 6 } })
			local n = #Shim.Parts(built)
			if n > maxParts then
				maxParts, maxAt = n, ("casa %d, cercado %d, farm 10"):format(house, fence)
			end
			t.check(n <= MAX_PARTS, ("casa %d, cercado %d, farm 10: %d peças (máximo %d)"):format(house, fence, n, MAX_PARTS))
		end
	end
	-- piso: o teste não pode ir encolhendo sem ninguém ver (Task 22: 2969 conferidas)
	t.check(checkedTotal > 2800, "peças conferidas no teste de cintilação: " .. checkedTotal)
	print(("     plotbuilder: maior base %d peças (%s), %d peças conferidas na cintilação"):format(maxParts, maxAt, checkedTotal))

	-- sem pistões: porta e luzes, nenhuma trava; o mesmo terreno sai igual duas vezes
	local plot = plotModel(1)
	local data = { House = 2, Fence = 1, Farm = 1, Pistons = {} }
	local a = Shim.Build(builder, plot, 1, data)
	t.check(a:FindFirstChild("Piston1") == nil and a:FindFirstChild("Door") ~= nil, "sem pistões: porta sem trava")
	local colorsA = {}
	for _, p in Shim.Parts(a) do
		table.insert(colorsA, ("%s %s %s"):format(p.Name, tostring(p.Color), tostring(p.CFrame.Position)))
	end
	local b = Shim.Build(builder, plot, 1, data)
	local colorsB = {}
	for _, p in Shim.Parts(b) do
		table.insert(colorsB, ("%s %s %s"):format(p.Name, tostring(p.Color), tostring(p.CFrame.Position)))
	end
	t.eq(table.concat(colorsA, "\n"), table.concat(colorsB, "\n"), "mesmo terreno, mesmos níveis: mesma base")
	b:Destroy()

	-- R18 com modelo 3D: se existir um Cerca3 em Models3D, as caixas do muro continuam segurando golpe e tiro
	-- (quase invisíveis, mas abaixo do SeeThrough); a madeira (1) com modelo continua com caixas que deixam passar
	local models = roblox.Instance.new("Folder")
	models.Name = "Models3D"
	for _, name in { "Cerca1", "Cerca2", "Cerca3" } do
		local template = roblox.Instance.new("Part")
		template.Name = name
		template.Parent = models
	end
	local builderModels = Shim.Load(sources, models)
	for fence = 1, 3 do
		local built = Shim.Build(builderModels, plot, 1, { House = 2, Fence = fence, Farm = 1, Pistons = {} })
		local fenceModel = built:FindFirstChild("Fence")
		t.check(fenceModel and fenceModel:FindFirstChild("Cerca" .. fence) ~= nil, "cerca " .. fence .. ": o modelo 3D entrou")
		for _, name in { "FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR" } do
			local piece = fenceModel and fenceModel:FindFirstChild(name)
			t.check(piece ~= nil and piece.CanCollide, "cerca " .. fence .. " com modelo: " .. name .. " sólida")
			if piece then
				if fence == 3 then
					t.check(not seeThrough(piece), "muro com modelo 3D: " .. name .. " segura golpe e tiro (R18)")
					t.check(piece.Transparency > 0.5, "muro com modelo 3D: " .. name .. " não aparece por cima do modelo")
				else
					t.check(seeThrough(piece), "cerca " .. fence .. " com modelo: golpe e tiro passam por " .. name)
				end
			end
		end
		built:Destroy()
	end
end
