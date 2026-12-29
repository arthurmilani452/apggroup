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
	- o mesmo terreno com os mesmos níveis sai igual (cores e posições);
	- Task 16: a planta das casas (Shared/HouseLayout) bate com a casa em blocos e com as âncoras do lugar, e com um
	  Casa<n> falso em Models3D a estrutura em blocos fica quase invisível e colidindo, o modelo entra sem colisão no frame
	  da porta (pela peça Pivot), cada móvel grande ganha a Hitbox dele e a porta gira sem bater em móvel.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local SHARED = "avenida/src/ReplicatedStorage/Shared"
local BUILDER = "avenida/src/ServerScriptService/Game/PlotBuilder.luau"
local MAX_PARTS = 416 -- sem os modelos 3D no lugar dos blocos (com eles são bem menos); os 8 a mais são o mostruário dos tesouros
local EPS = 1e-3

-- só estas peças colidem (o resto é enfeite)
local STRUCTURE = { Column = true, Sky = true, SkyL = true, SkyR = true, SkyBack = true, SkyFrontL = true, SkyFrontR = true,
	WallL = true, WallR = true, WallBack = true, WallFrontL = true, WallFrontR = true, Lintel = true, Floor = true,
	Floor2 = true, Threshold = true, Gable = true, Roof = true, Landing = true, Balcony = true, Door = true, Gate = true,
	FenceL = true, FenceR = true, FenceBack = true, FenceFrontL = true, FenceFrontR = true, Base = true, Body = true, Annex = true,
	Vault = true,
	Belt = true, Console = true, -- Task 27: a lona e o painel da esteira
}
local PLATE = 6.2 -- (studs) a placa do vizinho fica desta distância do meio do portão para lá: o caminho, o cartaz da vingança e o selo dos juros são de antes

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
			Hitbox = part.Name == "Hitbox",
		})
	end
	local Shim = luau.load(fs.readFile("avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })()
	local sources = { PlotBuilder = fs.readFile(BUILDER) }
	for _, entry in fs.readDir(SHARED) do
		if string.sub(entry, -5) == ".luau" then
			sources[string.sub(entry, 1, -6)] = fs.readFile(SHARED .. "/" .. entry)
		end
	end
	local builder, loadModule = Shim.Load(sources)
	-- a casa por dentro (Config.Home): o Config que este PlotBuilder vê, para ligar e desligar
	local HomeOf, HomeLayout, HomeRules = loadModule("Config").Home, loadModule("HomeLayout"), loadModule("HomeRules")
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
	local checkedTotal = 0
	local maxParts, maxAt = 0, ""
	local combo = 0

	-- cada casa com quatro níveis da base: os oito minérios, e o primeiro e o último passo deles
	local LEVELS = { { 1, 5, 10, 27 }, { 2, 7, 14, 30 }, { 3, 8, 15, 22 }, { 4, 6, 19, 26 } }
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local LevelBook = t.require("ReplicatedStorage/Shared/LevelBook")
	for house = 1, 4 do
		for _, farm in LEVELS[house] do
			local _, fence = LevelRules.Ore(farm)
			combo += 1
			local index = (combo - 1) % Config.Map.PlotCount + 1
			local plot = plotModel(index)
			t.check(plot ~= nil, "terreno " .. index .. " no lugar")
			if not plot then
				continue
			end
			local data = { House = house, Fence = fence, Farm = farm, Pistons = { Ferro = 2, Aco = 1, Blindado = 1 } }
			local label = ("casa %d, cercado %d, farm %d (terreno %d)"):format(house, fence, farm, index)
			HomeOf.On = combo % 2 == 0 -- metade com a casa por dentro (o cofre no salão), metade como era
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
			if vault and HomeOf.On then
				local at = (base * roblox.CFrame.new(0, HomeLayout.Up, HomeLayout.DoorZ)):PointToObjectSpace(vault.CFrame.Position)
				local size, center = HomeRules.Vault()
				t.check(vault.CanCollide and vault.Transparency == 1, label .. ": cofre do salão sólido e invisível (o desenho é da tela)")
				t.check((at - roblox.Vector3.new(center[1], center[2], center[3])).Magnitude < 0.01, label .. ": cofre no palco do salão")
				t.check((vault.Size - roblox.Vector3.new(size[1], size[2], size[3])).Magnitude < 0.01, label .. ": cofre do tamanho grande")
				t.check(built:FindFirstChild("Safe") == nil and built:FindFirstChild("Cofre") == nil, label .. ": nenhum cofre desenhado no servidor")
			else
				t.check(vault and vault.CanCollide and vault.Transparency == 0, label .. ": cofre sólido e visível (como antes)")
			end
			local gate = built:FindFirstChild("Gate")
			do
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
					t.check(piece and piece.CanCollide and piece.CollisionGroup == "Default", label .. ": " .. name .. " segura todo mundo, o dono também")
					if piece then
						-- linha de visão (decisão R18): a cerca de madeira e a FRENTE de grade deixam golpe e tiro passar (caixa invisível,
						-- os vãos que se vê), os lados e o fundo do muro seguram; a caixa nunca é portão
						t.check(piece:GetAttribute("GatePlot") == nil, label .. ": " .. name .. " não é portão")
						if fence == 1 or string.sub(name, 1, 10) == "FenceFront" then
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
			for _, name in { "SkyL", "SkyR", "SkyBack", "SkyFrontL", "SkyFrontR", "Sky" } do
				local piece = if name == "Sky" then gate and gate:FindFirstChild(name) else built.Fence:FindFirstChild(name)
				t.check(piece and piece.CanCollide and piece.Transparency == 1 and seeThrough(piece), label .. ": " .. name .. " segura quem pula e deixa ver e atirar")
				if piece then
					local rel = base:ToObjectSpace(piece.CFrame).Position
					t.check(math.abs(rel.Y - piece.Size.Y / 2 - Config.Fence[fence].Height) < EPS, label .. ": " .. name .. " começa onde o cercado acaba")
					t.check(math.abs(rel.Y + piece.Size.Y / 2 - Config.Plots.Sky) < EPS, label .. ": " .. name .. " vai até o alto")
					t.eq(piece.CollisionGroup, if name == "Sky" then Config.Plots.Groups.Gate .. index else "Default", label .. ": grupo de " .. name)
				end
			end
			for k = 1, 3 do
				local machine = built:FindFirstChild("FarmMachine" .. k)
				t.check((machine ~= nil) == (k <= (if farm >= 10 then 3 elseif farm >= 5 then 2 else 1)), ("%s: FarmMachine%d"):format(label, k))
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
				-- a esteira fica do lado de fora do muro, no palco dela (o bases_spec confere que cabe nele); o resto, dentro do terreno
				-- o prédio (Tower) fica no lugar da casa e passa do muro de trás: no meio, sem chegar aos vizinhos nem à portaria
				local out = if string.sub(fullName(part), 1, 6) == "Tower." then math.abs(pos.X) + h[1] > 16 or pos.Z - h[3] < -64 or pos.Z + h[3] > -7
					elseif string.sub(fullName(part), 1, 10) == "Treadmill."
					then pos.Z - h[3] < Config.Map.PlotDepth / 2 or math.abs(pos.X) + h[1] > Config.Map.PlotWidth / 2 + EPS
					else math.abs(pos.X) + h[1] > Config.Map.PlotWidth / 2 + EPS or math.abs(pos.Z) + h[3] > Config.Map.PlotDepth / 2 + EPS
				if out then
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
		for farm = 1, 30 do
			local built = Shim.Build(builder, plotModel(4), 4, { House = house, Farm = farm, Pistons = { Blindado = 6 } })
			local n = #Shim.Parts(built)
			if n > maxParts then
				maxParts, maxAt = n, ("casa %d, nível %d"):format(house, farm)
			end
			t.check(n <= MAX_PARTS, ("casa %d, nível %d: %d peças (máximo %d)"):format(house, farm, n, MAX_PARTS))
		end
	end
	-- piso: o teste não pode ir encolhendo sem ninguém ver (Task 22: 2969 conferidas; 2423 desde que o prédio tomou o lugar da casa: a
	-- portaria tem bem menos peças que ela)
	t.check(checkedTotal > 2350, "peças conferidas no teste de cintilação: " .. checkedTotal)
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

	-- as moedas do lado da estante (a prateleira do Centro Financeiro): uma por troféu da zona 6, e nenhuma se a zona não tiver vitrine para encher
	local Trophy, Tops = loadModule("TrophyRules"), loadModule("Config").Trophies
	local side = #Tops.Tops + 1
	local function coins(): number
		local built = Shim.Build(builder, plot, 1, data)
		local n = 0
		for _, part in Shim.Parts(built:FindFirstChild("Shelf")) do
			n += if part.Name == "Coin" then 1 else 0
		end
		built:Destroy()
		return n
	end
	t.eq(coins(), if #Trophy.Zone(side) > 0 then #Tops.Side.Tops else 0, "as moedas da estante só com a loja da zona aberta")
	t.check(#Trophy.Zone(side) == 0 or #Trophy.Zone(side) == #Tops.Side.Tops, "uma moeda por troféu")
	local zoneOf = Trophy.Zone
	Trophy.Zone = function(zone: number)
		return if zone == side then {} else zoneOf(zone)
	end
	t.eq(coins(), 0, "sem a loja, nenhuma moeda de papelão vazia na casa dos outros")
	Trophy.Zone = zoneOf

	-- a casa de um vizinho que está fora do jogo (data.Plate; Game/Neighbors): a placa do portão, por fora do muro e fora do caminho. Só a caixa dela segura quem
	-- passa, nada cintila e ela sai igual em toda casa. O resto da base é a mesma, menos a estante de troféus (deles ninguém sabe)
	local wasHome = HomeOf.On
	HomeOf.On = true -- como no jogo: o cofre fica no salão
	for fence, farm in { 1, 5, 10, 30 } do
		local label = "placa do vizinho, nível " .. farm
		local mine = { House = 4, Fence = fence, Farm = farm, Pistons = { Blindado = 6 }, HomeGuards = { Dog = 3, Name = 2 } }
		local theirs = table.clone(mine)
		theirs.Plate = { Name = "DUDA", Id = 77 }
		local at = plotModel(fence + 2)
		local base = at:FindFirstChild("Anchors").CFrame
		local function list(built: any): string
			local rows = {}
			for _, part in Shim.Parts(built) do
				local full = fullName(part)
				if string.sub(full, 1, 6) ~= "Plate." and string.sub(full, 1, 6) ~= "Shelf." and string.sub(full, 1, 10) ~= "Treasures." then
					table.insert(rows, ("%s %s %s"):format(full, tostring(part.Color), tostring(part.CFrame.Position)))
				end
			end
			return table.concat(rows, "\n")
		end
		local own = list(Shim.Build(builder, at, fence + 2, mine))
		t.check(at:FindFirstChild("Built"):FindFirstChild("Plate") == nil and at:FindFirstChild("Built"):FindFirstChild("Shelf") ~= nil, label .. ": a base de quem está aqui não tem a placa e tem a estante")
		local built = Shim.Build(builder, at, fence + 2, theirs)
		t.eq(list(built), own, label .. ": o resto da base não muda")
		t.check(built:FindFirstChild("Shelf") == nil, label .. ": sem a estante")
		local plate = built:FindFirstChild("Plate")
		t.check(plate ~= nil, label .. ": a placa")
		if plate then
			local body = plate:FindFirstChild("Body")
			t.check(body ~= nil and body.CanCollide and seeThrough(body) == false, label .. ": a caixa segura quem passa, golpe e tiro")
			local entries, frame = {}, body.CFrame
			for _, part in Shim.Parts(plate) do
				local R, pos = localFrame(base, part.CFrame)
				local h = halfExtents(R, part.Size)
				t.check(pos.X + h[1] < -PLATE and pos.X - h[1] > -Config.Map.PlotWidth / 2, label .. ": " .. part.Name .. " fora do caminho do portão")
				t.check(pos.Z - h[3] > Config.Map.PlotDepth / 2 - 0.05, label .. ": " .. part.Name .. " do lado de fora do muro")
				t.check(part.Anchored and (part == body or not (part.CanCollide or part.CanQuery or part.CanTouch)), label .. ": " .. part.Name .. " é só enfeite")
				local mine_, own_, aligned = localFrame(frame, part.CFrame)
				if part.Transparency < 1 and aligned and (part.ClassName ~= "Part" or part.Shape == roblox.Enum.PartType.Block) then
					table.insert(entries, { name = part.Name, faces = faces(part, mine_, own_, part.Size) })
				end
			end
			local problems = overlaps(entries)
			t.check(#problems == 0, label .. ": faces coplanares: " .. table.concat(problems, "; "))
			local name, away = plate:FindFirstChild("Name"), plate:FindFirstChild("Away")
			local writing = name and name:FindFirstChild("Writing")
			t.check(writing ~= nil and away ~= nil, label .. ": as duas folhas escritas")
			if writing and away then
				t.eq(writing:FindFirstChild("Who").Text, "DUDA", label .. ": o nome de quem mora ali")
				t.eq(writing:FindFirstChild("Of"):GetAttribute("TextKey"), "NEIGHBOR_PLATE", label .. ": CASA DE, no idioma de cada tela")
				t.eq(away:FindFirstChild("Writing"):FindFirstChild("Text"):GetAttribute("TextKey"), "NEIGHBOR_AWAY", label .. ": saiu pro rolê, no idioma de cada tela")
				t.check(string.find(writing:FindFirstChild("Portrait").Image, "id=77&", 1, true) ~= nil, label .. ": o retrato é dele")
				t.check(writing:FindFirstChild("Who"):GetAttribute("TextKey") == nil, label .. ": o nome não é traduzido")
			end
		end
		t.check(#Shim.Parts(built) <= MAX_PARTS, ("%s: %d peças"):format(label, #Shim.Parts(built)))
		built:Destroy()
	end
	HomeOf.On = wasHome

	-- R18 com modelo 3D: com a Muralha<n> em Models3D, as caixas dos lados e do fundo continuam segurando golpe e tiro (opacas, dentro do modelo); a cerca de
	-- madeira e a frente de grade continuam deixando passar. E as peças do modelo: só as do passo, e o meio do muro de trás sai quando há prédio
	local models = roblox.Instance.new("Folder")
	models.Name = "Models3D"
	local function template(name: string, pieces: { string })
		local m = roblox.Instance.new("Model")
		m.Name = name
		for _, label in { "Pivot", table.unpack(pieces) } do
			local part = roblox.Instance.new("Part")
			part.Name = label
			part.Parent = m
		end
		m.Parent = models
	end
	for n = 1, 8 do
		template("Muralha" .. n, { "Muro_AABBCC", "Fundo_AABBCC", "P2_Lampiao_AABBCC", "P3_Faixa_AABBCC", "P4_Emblema_AABBCC" })
		template("PortaoMinerio" .. n, { "FolhaE_AABBCC", "FolhaD_AABBCC", "P3_FolhaE_AABBCC" })
		template("Andar" .. n, { "Parede_AABBCC", "Janela_AABBCC" })
		if n >= 2 then
			template("Portaria" .. n, { "Parede_AABBCC", "Cor_AABBCC", "Vidro_AABBCC", "Lampada_AABBCC", "P2_Vaso_AABBCC", "P3_Raio_AABBCC", "P4_Coroa_AABBCC" })
		end
		template("Predio" .. n, { "Corpo_AABBCC", "Topo_Laje_AABBCC", "P2_Sacada_AABBCC", "P3_Anexo_AABBCC", "Topo3_Caixa_AABBCC", "Topo4_Mascote_AABBCC" })
	end
	local builderModels = Shim.Load(sources, models)
	local function has(root: any, name: string): boolean
		return root ~= nil and root:FindFirstChild(name .. "_AABBCC", true) ~= nil
	end
	for farm = 1, 30 do
		local built = Shim.Build(builderModels, plot, 1, { House = 2, Farm = farm, Pistons = {} })
		local _, ore, step = LevelRules.Ore(farm)
		local label = "nível " .. farm .. " com modelos"
		local fenceModel = built:FindFirstChild("Fence")
		local wall = fenceModel and fenceModel:FindFirstChild("Muralha" .. ore)
		t.check(wall ~= nil and has(wall, "Muro"), label .. ": o muro do minério entrou")
		t.check(has(wall, "P2_Lampiao") == (step >= 2) and has(wall, "P3_Faixa") == (step >= 3) and has(wall, "P4_Emblema") == (step >= 4), label .. ": só os passos que já chegaram")
		t.eq(has(wall, "Fundo"), not LevelRules.CrossesBack(farm), label .. ": o meio do muro de trás sai quando algo passa por ele")
		for _, name in { "FenceL", "FenceR", "FenceBack", "FenceFrontL", "FenceFrontR" } do
			local piece = fenceModel and fenceModel:FindFirstChild(name)
			t.check(piece ~= nil and piece.CanCollide, label .. ": " .. name .. " sólida")
			if piece then
				if ore > 1 and string.sub(name, 1, 10) ~= "FenceFront" then
					t.check(not seeThrough(piece), label .. ": " .. name .. " segura golpe e tiro (R18)")
					t.eq(piece.Transparency, 0, label .. ": " .. name .. " opaca, dentro do modelo (a câmera não passa para trás do muro)")
				else
					t.check(seeThrough(piece), label .. ": golpe e tiro passam por " .. name)
				end
			end
		end
		local skin = built:FindFirstChild("Gate"):FindFirstChild("PortaoMinerio" .. ore)
		t.check(has(skin, "FolhaE") and has(skin, "FolhaD") and has(skin, "P3_FolhaE") == (step >= 3), label .. ": as folhas do portão do minério")
		t.eq(built:FindFirstChild("Gate"):GetAttribute("Level"), ore, label .. ": o Gate diz o minério")
		local tower = built:FindFirstChild("Tower")
		local floors = LevelRules.Floors(farm)
		local front = built:FindFirstChild("House")
		t.check(front ~= nil and (front:FindFirstChild("WallBack") ~= nil) == not LevelRules.IsTower(farm), label .. ": as paredes da casa só no barraco de madeira")
		if LevelRules.IsTower(farm) then
			for lv = 1, 4 do
				t.check(built:FindFirstChild("Casa" .. lv) == nil, label .. ": sem a casinha: a base é o prédio")
			end
			local depth = LevelRules.Masses(farm, -2)
			t.check(depth[2][5] < depth[1][4] + 0.05, label .. ": a portaria encosta na parede do prédio")
			for _, name in { "WallFrontL", "WallFrontR", "Lintel", "Floor" } do
				local piece = front and front:FindFirstChild(name)
				t.check(piece and piece.CanCollide and not seeThrough(piece), label .. ": a portaria segura o corpo e o golpe (" .. name .. ")")
			end
			local skinned = built:FindFirstChild("Portaria" .. ore)
			t.check(has(skinned, "Parede") and has(skinned, "P2_Vaso") == (step >= 2) and has(skinned, "P3_Raio") == (step >= 3) and has(skinned, "P4_Coroa") == (step >= 4), label .. ": a portaria do minério, só com os passos que já chegaram")
			local columns, lamps = 0, 0
			for _, piece in front and front:GetChildren() or {} do
				if piece.Name == "Column" then
					columns += 1
					t.check(piece.CanCollide and not seeThrough(piece), label .. ": a coluna segura o corpo")
				elseif piece.Name == "Light" then
					lamps += 1
				end
			end
			t.eq(columns .. "/" .. lamps, "2/3", label .. ": as duas colunas, as duas lanternas e a luz do hall")
		end
		t.eq(tower ~= nil, #floors > 0, label .. ": o prédio")
		t.eq(if tower then #tower:GetChildren() else 0, #floors, label .. ": um modelo por pavimento")
		for _, f in floors do
			local m = tower:FindFirstChild("Predio" .. f.Index)
			local clone = m and m:FindFirstChild("Predio" .. f.Index)
			t.check(clone ~= nil and has(clone, "Corpo"), label .. ": o pavimento de " .. f.Ore.Id)
			t.check(has(clone, "Topo_Laje") == f.Top and has(clone, "Topo4_Mascote") == (f.Top and f.Step >= 4) and has(clone, "P3_Anexo") == (f.Step >= 3), label .. ": o telhado só no de cima")
			local extras = {}
			for _, extra in m:GetChildren() do
				if extra.Name == "Andar" .. f.Index then
					extras[extra:GetAttribute("Extra")] = extra
				end
			end
			t.eq(#extras, f.More, label .. ": um pavimento a mais por nível dentro do minério")
			local low = (plot:FindFirstChild("Anchors") :: any).CFrame.Position.Y
			for k, extra in extras do
				local want = low + f.Y + LevelRules.Tall(f) - (f.More - k + 1) * LevelBook.Tower.Extra
				t.check(math.abs(extra.WorldPivot.Position.Y - want) < 0.01, label .. ": o pavimento " .. k .. " em cima do outro")
			end
			local body = m and m:FindFirstChild("Body")
			t.check(body ~= nil and math.abs(body.CFrame.Position.Y + body.Size.Y / 2 - (low + f.Y + LevelRules.Tall(f) + 0.02)) < 0.01, label .. ": a caixa vai até o alto")
			t.check(body ~= nil and body.CanCollide and not seeThrough(body) and body.Transparency > 0.9, label .. ": a caixa do pavimento segura, quase invisível")
			t.check(m:FindFirstChild("Window") == nil, label .. ": sem as janelas em blocos")
		end
		built:Destroy()
	end
	-- o prédio já chegou e o pavimento simples ainda não (ou falhou): no lugar dele entra o de blocos, e o telhado não fica voando
	models:FindFirstChild("Andar3"):Destroy()
	do
		local built = Shim.Build(builderModels, plot, 1, { House = 3, Farm = 9, Pistons = {} })
		local low = (plot:FindFirstChild("Anchors") :: any).CFrame.Position.Y
		for _, f in LevelRules.Floors(9) do
			local m = built:FindFirstChild("Tower"):FindFirstChild("Predio" .. f.Index)
			local holes, filled = if f.Index == 3 then f.More else 0, 0
			for _, piece in m:GetChildren() do
				if piece.Name == "Storey" then
					filled += 1
					local at = piece.CFrame.Position.Y - low - f.Y - (LevelRules.Tall(f) - f.More * LevelBook.Tower.Extra)
					t.check(piece.Transparency == 0 and not piece.CanCollide and math.abs(piece.Size.Y - LevelBook.Tower.Extra) < 0.1 and at > 0 and at < f.More * LevelBook.Tower.Extra, "nível 9 sem o Andar3: o pavimento em blocos no vão")
				end
			end
			t.eq(filled, holes, "nível 9 sem o Andar3: um por pavimento que falta (" .. f.Ore.Id .. ")")
		end
		built:Destroy()
	end

	-- os pavimentos dos níveis (Andar<n>) que ainda não chegaram, com o resto do prédio já no lugar: um bloco em cada um, encostado no de baixo, e o telhado em cima
	for n = 1, 8 do
		local simple = models:FindFirstChild("Andar" .. n)
		if simple then -- (o 3 já saiu, aqui em cima)
			simple:Destroy()
		end
	end
	for _, farm in { 4, 6, 10, 30 } do
		local built = Shim.Build(builderModels, plot, 1, { House = 2, Farm = farm, Pistons = {} })
		local low, label = (plot:FindFirstChild("Anchors") :: any).CFrame.Position.Y, "nível " .. farm .. " sem os pavimentos"
		for _, f in LevelRules.Floors(farm) do
			local m, tops = built:FindFirstChild("Tower"):FindFirstChild("Predio" .. f.Index), {}
			for _, part in m:GetChildren() do
				if part.Name == "Storey" then
					t.check(part.Transparency == 0 and not part.CanCollide, label .. ": o bloco aparece, e quem segura é a caixa do prédio")
					table.insert(tops, part.CFrame.Position.Y + part.Size.Y / 2 - low)
				end
			end
			table.sort(tops)
			t.eq(#tops, f.More, label .. ": um bloco por pavimento de " .. f.Ore.Id)
			for k, top in tops do
				t.check(math.abs(top - (f.Y + LevelRules.Tall(f) - (f.More - k) * LevelBook.Tower.Extra)) < 0.1, label .. ": o bloco " .. k .. " no lugar dele")
			end
		end
		built:Destroy()
	end

	-- revisão final (M4): o Build anota no Built (WaitingModels) os modelos com ID em Config.Models que ainda não estavam em
	-- Models3D, e o Plots refaz o terreno quando um deles chega (PlotBuilder.Waits)
	do
		HomeOf.On = true
		local inHall = Shim.Build(builder, plot, 1, { House = 2, Fence = 3, Farm = 7, Pistons = {} })
		t.check(not builder.Waits(inHall, "Cofre") and builder.Waits(inHall, "Porta"), "com a casa por dentro o terreno não espera o Cofre")
		t.check(not builder.Waits(inHall, "Casa2"), "da Pedra em diante a base é o prédio: não espera a casa")
		inHall:Destroy()
		local shack = Shim.Build(builder, plot, 1, { House = 1, Fence = 1, Farm = 2, Pistons = {} })
		t.check(builder.Waits(shack, "Casa1") and not builder.Waits(shack, "Casa2"), "o barraco espera a casa dele, e só ela")
		shack:Destroy()
		HomeOf.On = false
		local plain = Shim.Build(builder, plot, 1, { House = 2, Fence = 3, Farm = 7, Pistons = {} })
		HomeOf.On = true
		local expected = 0
		for _, name in { "Muralha3", "PortaoMinerio3", "Predio2", "Predio3", "Cofre", "Porta", "Farm", "Esteira" } do
			local id = Config.Models[name]
			if type(id) == "number" and id > 0 then
				expected += 1
				t.check(builder.Waits(plain, name), "sem Models3D, o terreno espera o " .. name)
			end
		end
		t.check(expected >= 4, "os modelos da base têm ID em Config.Models")
		t.check(not builder.Waits(plain, "Banco"), "um modelo que o terreno não usa não é esperado")
		t.check(not builder.Waits(plain, "Port"), "o nome inteiro, não um pedaço")
		t.check(not builder.Waits(plain, "Casa1") and not builder.Waits(plain, "Casa2"), "o prédio não espera casa nenhuma")
		plain:Destroy()
		local withFence = Shim.Build(builderModels, plot, 1, { House = 2, Fence = 3, Farm = 7, Pistons = {} })
		t.check(not builder.Waits(withFence, "Muralha3"), "com a Muralha3 em Models3D, não espera o muro")
		t.check(builder.Waits(withFence, "Porta"), "mas ainda espera a porta")
		withFence:Destroy()
		local plotsSrc = fs.readFile("avenida/src/ServerScriptService/Game/Plots.luau")
		t.check(string.find(plotsSrc, "models3d.ChildAdded:Connect", 1, true) ~= nil
			and string.find(plotsSrc, "task.defer(came, template.Name)", 1, true) ~= nil
			and string.find(plotsSrc, "PlotBuilder.Waits(built :: Instance, name)", 1, true) ~= nil
			and string.find(plotsSrc, 'redo("o terreno", Plots.Rebuild, player)', 1, true) ~= nil,
			"o Plots refaz o terreno quando o modelo esperado chega")

		-- a base do nível 30 num servidor que acabou de ligar: quantos modelos ela espera, e quantas vezes ela se refaz com eles chegando um a um. A regra de verdade
		-- (Game/LateModels) com o relógio de mentira: chegando em fila, a cada 0,2 s, era uma refeita por modelo
		local LateModels = t.require("ServerScriptService/Game/LateModels")
		local top = Shim.Build(builder, plot, 1, { House = 4, Fence = 8, Farm = 30, Pistons = {}, Treadmill = { Tier = 5, Level = 40, Bar = 0 } })
		local queue = string.split(top:GetAttribute("WaitingModels"), ",")
		top:Destroy()
		t.check(#queue >= 15, "a base do nível 30 espera muitos modelos (deu " .. #queue .. ")") -- 28 em 29/12: eram 28 refeitas por base
		local function run(gap: number, noise: boolean?): (number, number, number)
			local now, timers, missing, redone, lastAt = 0, {}, {}, 0, 0
			for _, name in queue do
				missing[name] = true
			end
			local got = LateModels.Make({
				Now = function() return now end,
				Later = function(seconds, fn) table.insert(timers, { At = now + seconds, Run = fn }) end,
				Wanted = function(name) return missing[name] == true end,
				Redo = function(names)
					redone += 1
					lastAt = now
					for name in names do
						t.check(missing[name] == true, name .. " refez a base duas vezes")
						missing[name] = nil
					end
				end,
			})
			local at = 1
			while (at <= #queue or #timers > 0) and now < 600 do
				now += 0.05
				if at <= #queue and now >= at * gap then
					got(queue[at])
					at += 1
				end
				if noise then
					got("ArmaPistola5") -- os outros mil modelos chegando: nenhuma base espera por eles
				end
				for i = #timers, 1, -1 do
					if timers[i].At <= now then
						table.remove(timers, i).Run()
					end
				end
			end
			t.eq(next(missing), nil, "chegaram todos, e a base ficou completa")
			return redone, lastAt, #queue * gap
		end
		for _, case in { { 0.05, 1 }, { 0.2, 1 }, { 0.6, 3 } } do
			local times, done, all = run(case[1], true)
			t.check(times <= case[2], ("um modelo a cada %.2f s: a base se refez %d vezes (no máximo %d)"):format(case[1], times, case[2]))
			t.check(done - all <= LateModels.Quiet + 0.2, "e ficou pronta logo depois do último")
		end
		local slow = run(3)
		t.eq(slow, #queue, "um a cada 3 s, cada um entra assim que chega: ninguém espera o próximo")
	end

	-- a esteira diz de que modelo ela é (Skin, no Treadmill): o nome e as cores na tela seguem ele (TreadmillLook.NameKey). A do tema que tem
	-- número mas não chegou não conta, nem na base, nem na troca de nível, nem na promessa da próxima (TreadmillModel)
	do
		local came = roblox.Instance.new("Folder")
		came.Name = "Models3D"
		local maker, loadIt = Shim.Load(sources, came)
		local look, ids, stages = loadIt("TreadmillLook"), loadIt("Config").Models, Config.Treadmill.Stages
		for n = 3, 5 do
			ids["EsteiraTema" .. n], ids["EsteiraNova" .. n] = 78, 77
		end
		local function bring(...: string)
			for _, name in { ... } do
				local template = roblox.Instance.new("Part")
				template.Name, template.Parent = name, came
			end
		end
		local built: any, tread: any = nil, nil
		local function home(stage: number)
			if built then
				built:Destroy()
			end
			built = Shim.Build(maker, plot, 1, { House = 1, Fence = 0, Farm = 1, Pistons = {}, Treadmill = { Tier = 1, Level = stages[stage].Level, Bar = 0 } })
			tread = built:FindFirstChild("Treadmill")
		end
		local function name(stage: number): string
			return look.NameKey(stage, nil, tread:GetAttribute("Skin") or "")
		end
		home(3)
		t.eq(tread:GetAttribute("Skin"), nil, "esteira em blocos: nenhum modelo entrou")
		t.eq(name(3), "TREAD_OLD_3", "em blocos, o nome de antes")
		t.eq(maker.TreadmillModel(4), "", "e nenhuma próxima para prometer")
		bring("Esteira3", "EsteiraNova3", "Esteira4", "EsteiraNova4")
		home(3)
		t.eq(tread:GetAttribute("Skin"), "EsteiraNova3", "a do tema tem número e não chegou: entrou a de antes")
		t.eq(name(3), "TREAD_OLD_3", "com o nome de antes")
		t.check(maker.Waits(built, "EsteiraTema3"), "e a base espera a do tema chegar")
		t.eq(maker.TreadmillModel(4), "EsteiraNova4", "a próxima também é a de antes")
		t.check(maker.SkinTreadmill(built, stages[4].Level), "subiu de nível: trocou o modelo")
		t.eq(tread:GetAttribute("Skin"), "EsteiraNova4", "a troca de nível também diz qual entrou")
		t.eq(name(4), "TREAD_OLD_4", "e o nome é o dela")
		t.check(not maker.SkinTreadmill(built, stages[5].Level) and tread:GetAttribute("Skin") == "EsteiraNova4", "a 5 não veio de jeito nenhum: fica a que está lá, com o nome dela")
		bring("EsteiraTema3", "EsteiraTema4")
		for _, name in { "EsteiraTema3", "EsteiraNova4" } do -- a lanterna de vidro e a lataria do lado
			for label, material in { Vidro = "Glass", Lata = "Metal" } do
				local piece = roblox.Instance.new("Part")
				piece.Name, piece.Material, piece.Parent = label, roblox.Enum.Material[material], came:FindFirstChild(name)
			end
		end
		t.eq(maker.TreadmillModel(4), "EsteiraTema4", "a do tema chegou: agora a próxima é ela")
		home(3)
		t.eq(tread:GetAttribute("Skin"), "EsteiraTema3", "a base refeita entra com a do tema")
		t.eq(name(3), "TREAD_NAME_3", "e aí sim o nome é o dela")
		t.check(math.abs(tread:FindFirstChild("Vidro", true).Transparency - Config.PlotLook.Treadmill.GlassAlpha) < 1e-3, "o vidro da esteira do tema deixa ver a luz de dentro")
		t.eq(tread:FindFirstChild("Lata", true).Transparency, 0, "e o resto dela é cheio")
		t.eq(tread:FindFirstChild("EsteiraTema3"):GetAttribute("Model3D"), tread:GetAttribute("Skin"), "o mesmo que o modelo diz")
		built:Destroy()
	end

	-- Task 16: as casas do Blender (Casa1..4). A planta (HouseLayout) bate com a casa em blocos e com as âncoras do lugar
	local HouseLayout = loadModule("HouseLayout")
	for _, p in plots:GetChildren() do
		local anchors = p:FindFirstChild("Anchors")
		local door = anchors and anchors:FindFirstChild("Door")
		local vaultAtt = anchors and anchors:FindFirstChild("Vault")
		if door and vaultAtt then
			local d = vaultAtt.CFrame.Position - door.CFrame.Position
			t.check(math.abs(d.X - HouseLayout.Vault[1]) < EPS and math.abs(d.Z - HouseLayout.Vault[2]) < EPS,
				p.Name .. ": o cofre fica onde a HouseLayout diz (no frame da porta)")
		end
	end
	local plain = Shim.Load(sources)
	for lv = 1, 4 do
		local sh = HouseLayout.Shell(lv)
		local built = Shim.Build(plain, plot, 1, { House = lv, Fence = 0, Farm = 1, Pistons = {} })
		local base = plot:FindFirstChild("Anchors").CFrame
		local doorAt = plot:FindFirstChild("Anchors"):FindFirstChild("Door").CFrame.Position
		local house = built:FindFirstChild("House")
		-- a caixa de uma peça no frame da porta (x0, x1, y0, y1, z0, z1)
		local function span(name: string): { number }?
			local part = house and house:FindFirstChild(name)
			if not part then
				return nil
			end
			local R, pos = localFrame(base, part.CFrame)
			local h = halfExtents(R, part.Size)
			local x, z = pos.X - doorAt.X, pos.Z - doorAt.Z
			return { x - h[1], x + h[1], pos.Y - h[2], pos.Y + h[2], z - h[3], z + h[3] }
		end
		local label = "casa " .. lv .. " em blocos x HouseLayout.Shell"
		local wl, wr, wb, fl, fr = span("WallL"), span("WallR"), span("WallBack"), span("WallFrontL"), span("WallFrontR")
		local floor, lintel = span("Floor"), span("Lintel")
		t.check(wl and wr and wb and fl and fr and floor and lintel, label .. ": paredes, piso e verga")
		if wl and wr and wb and fl and fr and floor and lintel then
			local near = function(a: number, b: number): boolean
				return math.abs(a - b) < 1e-3
			end
			t.check(near(wl[2], sh.Inside[1]) and near(wr[1], sh.Inside[2]), label .. ": paredes dos lados")
			t.check(near(wb[6], sh.Inside[3]) and near(fl[5], sh.Inside[4]), label .. ": fundo e frente por dentro")
			t.check(near(wl[1], -sh.W / 2) and near(fl[6], sh.Front) and near(wl[5], sh.Back), label .. ": a caixa de fora")
			t.check(near(fl[2], -sh.DoorWidth / 2) and near(fr[1], sh.DoorWidth / 2), label .. ": o vão da porta")
			t.check(near(lintel[3], sh.DoorTop) and near(floor[4], sh.FloorTop), label .. ": topo do vão e piso")
			local ceiling = if lv == 4 then span("Floor2") else span("Gable")
			t.check(ceiling ~= nil and near(ceiling[3], sh.Ceiling), label .. ": teto do térreo")
		end
		built:Destroy()
	end

	-- com um Casa<n> falso em Models3D: a estrutura em blocos fica quase invisível e colidindo (segura golpe e tiro, como o
	-- muro com modelo, R18), os enfeites em blocos saem, o modelo entra sem colisão no frame da porta (pela peça Pivot, não
	-- pelo pivô no centro da caixa que o Models.Prepare põe), cada móvel grande da planta ganha uma Hitbox, cada luz uma
	-- PointLight, o vidro fica transparente; a porta, as travas e o cofre ficam como estavam e a porta gira sem bater em
	-- móvel nenhum
	local houseModels = roblox.Instance.new("Folder")
	houseModels.Name = "Models3D"
	local PIVOT_AT = roblox.CFrame.new(37, 12, -5) * roblox.CFrame.Angles(0, math.rad(30), 0) -- onde o asset chega
	local WALL_AT, GLASS_AT = roblox.CFrame.new(1.5, 4, -6), roblox.CFrame.new(5.2, 3.6, -0.3)
	for lv = 1, 4 do
		local m = roblox.Instance.new("Model")
		m.Name = "Casa" .. lv
		for _, spec in { { "Pivot", roblox.CFrame.identity }, { "Parede_C8B4A0", WALL_AT }, { "Vidro_AADDFF_Glass", GLASS_AT } } do
			local part = roblox.Instance.new("Part")
			part.Name = spec[1]
			part.Size = roblox.Vector3.new(1, 1, 1)
			part.CFrame = PIVOT_AT * spec[2]
			part.Anchored = false
			part.Parent = m
		end
		m.Parent = houseModels
	end
	local builderHouses = Shim.Load(sources, houseModels)
	local hidden = Config.Combat.WallModelAlpha
	local modelStructure = table.clone(STRUCTURE)
	modelStructure.Hitbox = true
	for lv = 1, 4 do
		local label = "casa " .. lv .. " com modelo"
		local slots = Config.House[lv].Slots
		local built = Shim.Build(builderHouses, plot, 1, { House = lv, Fence = 2, Farm = 1, Pistons = { Ferro = 2, Aco = 1, Blindado = 1 } })
		local base = plot:FindFirstChild("Anchors").CFrame
		local doorAt = plot:FindFirstChild("Anchors"):FindFirstChild("Door").CFrame.Position
		local frame = base * roblox.CFrame.new(doorAt.X, 0, doorAt.Z) -- o frame da casa (HouseLayout)
		local clone = built:FindFirstChild("Casa" .. lv)
		t.check(clone ~= nil, label .. ": o modelo entrou")
		if clone then
			t.check(clone:FindFirstChild("Pivot", true) == nil, label .. ": a peça Pivot sai")
			local wall = clone:FindFirstChild("Parede_C8B4A0", true)
			local glass = clone:FindFirstChild("Vidro_AADDFF_Glass", true)
			local rel = wall and frame:ToObjectSpace(wall.CFrame)
			t.check(rel ~= nil and (rel.Position - WALL_AT.Position).Magnitude < 1e-3 and rel.LookVector:Dot(roblox.Vector3.new(0, 0, -1)) > 0.9999,
				label .. ": o modelo no frame da porta pela peça Pivot (" .. tostring(rel and rel.Position) .. ")")
			t.check(glass ~= nil and math.abs(glass.Transparency - HouseLayout.GlassAlpha) < EPS, label .. ": vidro transparente")
			for _, part in Shim.Parts(clone) do
				t.check(not part.CanCollide and not part.CanQuery and not part.CanTouch and part.Anchored,
					label .. ": peça do modelo " .. part.Name .. " sem colisão, sem consulta, ancorada")
			end
		end
		local house = built:FindFirstChild("House")
		local hitboxes, lights, structure, globes = {}, {}, 0, 0
		for _, part in Shim.Parts(house) do
			if part.Name == "Hitbox" then
				table.insert(hitboxes, part)
				t.check(part.Transparency >= 1 and part.CanCollide and part.CanQuery and not part.CanTouch and part.Anchored,
					label .. ": Hitbox invisível, sólida, consultável e sem toque")
			elseif part.Name == "Light" then
				table.insert(lights, part)
				t.check(part.Transparency >= 1 and not part.CanCollide and not part.CanQuery and not part.CanTouch,
					label .. ": a luz sem peça que apareça ou colida")
				local pl = part:FindFirstChildOfClass("PointLight")
				t.check(pl ~= nil and pl.Range == Look.Lamp.Range, label .. ": PointLight na luz")
			elseif part.Name == "LampGlass" then
				globes += 1 -- o vidro em volta da lanterna da porta: aparece, transparente, e não atrapalha ninguém
				local g = Look.Lamp.Glass
				t.check(math.abs(part.Transparency - g.Alpha) < EPS and string.find(tostring(part.Material), "Glass", 1, true) ~= nil and not part.CastShadow, label .. ": globo de vidro transparente")
				t.check(not part.CanCollide and not part.CanQuery and not part.CanTouch, label .. ": o globo não colide")
			elseif STRUCTURE[part.Name] then
				structure += 1
				t.check(part.CanCollide and part.CanQuery, label .. ": " .. part.Name .. " continua colidindo")
				t.check(math.abs(part.Transparency - hidden) < EPS and not part.CastShadow, label .. ": " .. part.Name .. " quase invisível e sem sombra")
				t.check(not seeThrough(part), label .. ": " .. part.Name .. " segura golpe e tiro")
			else
				t.check(false, label .. ": enfeite em blocos que ficou: " .. part.Name)
			end
		end
		t.check(structure >= 10, label .. ": a estrutura em blocos ficou (" .. structure .. " peças)")
		t.eq(globes, 1, label .. ": um globo de vidro, na lanterna da porta")
		-- uma Hitbox por móvel grande, na caixa dele (a escada é uma rampa, WedgePart, que sobe para o lado da Ramp)
		local want = {}
		for _, it in HouseLayout.Items[lv] do
			if it.Solid then
				table.insert(want, it)
			end
		end
		t.eq(#hitboxes, #want, label .. ": Hitbox por móvel grande")
		local DIRS = { ["+x"] = roblox.Vector3.new(1, 0, 0), ["-x"] = roblox.Vector3.new(-1, 0, 0), ["+z"] = roblox.Vector3.new(0, 0, 1), ["-z"] = roblox.Vector3.new(0, 0, -1) }
		local boxes = {}
		for _, it in want do
			local c, size = HouseLayout.Box(lv, it)
			local found = nil
			for _, hb in hitboxes do
				local rel = frame:ToObjectSpace(hb.CFrame)
				if (rel.Position - roblox.Vector3.new(c[1], c[2], c[3])).Magnitude < 1e-3 then
					found = hb
					local R, _, _ = localFrame(frame, hb.CFrame)
					local h = halfExtents(R, hb.Size)
					t.check(math.abs(2 * h[1] - size[1]) < 1e-3 and math.abs(2 * h[2] - size[2]) < 1e-3 and math.abs(2 * h[3] - size[3]) < 1e-3,
						label .. ": Hitbox de " .. it.Name .. " do tamanho da caixa")
					if it.Ramp then
						local up = (rel * roblox.CFrame.new(0, 0, 1)).Position - rel.Position -- a WedgePart é alta no +Z local
						t.check(hb.ClassName == "WedgePart" and up:Dot(DIRS[it.Ramp]) > 0.999, label .. ": a escada é rampa para " .. it.Ramp)
					else
						t.check(hb.ClassName == "Part", label .. ": Hitbox de " .. it.Name .. " é bloco")
					end
				end
			end
			t.check(found ~= nil, label .. ": falta a Hitbox de " .. it.Name)
			table.insert(boxes, { c = c, s = size })
		end
		t.eq(#lights, #HouseLayout.Lights[lv], label .. ": uma luz por luz da planta")
		-- o resto continua igual: porta visível e sólida, travas, cofre
		local door = built:FindFirstChild("Door")
		t.check(door and door.CanCollide and door.Transparency == 0, label .. ": a porta continua peça do jogo, visível e sólida")
		t.check(built:FindFirstChild("Piston" .. slots) ~= nil and built:FindFirstChild("Vault") ~= nil, label .. ": travas e cofre")
		-- tudo dentro do terreno e no máximo MAX_PARTS peças; só a estrutura, as Hitbox, a porta, o portão e o cofre colidem
		local parts = Shim.Parts(built)
		t.check(#parts <= MAX_PARTS, ("%s: %d peças"):format(label, #parts))
		for _, part in parts do
			if part.CanCollide then
				t.check(modelStructure[part.Name] == true, label .. ": " .. fullName(part) .. " colide")
			elseif part.CanQuery or part.CanTouch then
				t.check(false, label .. ": " .. fullName(part) .. " entra em consulta/toque")
			end
		end
		-- a invasão: a porta gira (as contas do Invasion) sem entrar em Hitbox de móvel
		if door then
			Shim.Open(built, Config, t.require("ReplicatedStorage/Shared/GateRules"))
			local hit = {}
			for i = 0, 8 do
				for j = 0, 6 do
					for _, k in { -1, 1 } do
						local wp = (door.CFrame * roblox.CFrame.new((i / 8 - 0.5) * door.Size.X, (j / 6 - 0.5) * door.Size.Y, k * door.Size.Z / 2)).Position
						local lp = frame:PointToObjectSpace(wp)
						for n, b in boxes do
							if math.abs(lp.X - b.c[1]) < b.s[1] / 2 and math.abs(lp.Y - b.c[2]) < b.s[2] / 2 and math.abs(lp.Z - b.c[3]) < b.s[3] / 2 then
								hit[want[n].Name] = true
							end
						end
					end
				end
			end
			t.check(next(hit) == nil, label .. ": a porta aberta bate em móvel")
		end
		built:Destroy()
	end
end
