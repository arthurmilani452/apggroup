--[[
	Monta as 7 bases do lugar com o PlotBuilder EMBUTIDO no lugar (o mesmo código que o servidor roda) e
	escreve as peças no formato do export.py, para a prévia mostrar as casas, cercas, farm e pistões.

	  lune run avenida/tools/preview/plots.luau <lugar.rbxlx> <saída.json> [<pasta dos FBX>]

	Com a pasta dos FBX (avenida/art/blender/out), cada Casa<n>.fbx que existir entra como um modelo de mentira em Models3D
	(só a peça Pivot): o PlotBuilder monta a casa como no jogo com o modelo (a estrutura quase invisível, sem enfeites em
	blocos, as luzes da planta) e o JSON ganha swaps = [{ name, model, pos, yaw, scale, colors, alphas }] no frame da casa
	(o mesmo formato das âncoras do export.py): a prévia põe o FBX ali. Task 27: o mesmo para os outros modelos que o
	PlotBuilder troca na hora (Cerca1..3, Farm, PlacaDono, Esteira), cada um no frame em que o PlotBuilder o pôs (o pivô do
	clone); a moldura da placa do dono leva Color_Neon na cor do terreno, a tela do alambrado o alpha da tela e o portão de
	um terreno sendo invadido o alpha do portão aberto.

	Cada terreno ganha um nível diferente (LEVELS abaixo): do Barraco sem cerca (1) ao Sobrado com muro (4).
	O terreno 6 aparece sendo invadido (Open: porta girada, travas recolhidas e portão quebrado, com as contas do
	Invasion), para ver a base aberta.
	Lugar antigo (outro PlotBuilder) também serve: é assim que a prévia "antes" sai do commit anterior.
	JSON: parts e lights (formato do export.py), swaps e plots = [{ index, house, fence, farm, pistons, parts }].
]]

local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Shim = require("./plotshim")

-- terreno -> níveis (House, Fence, Farm, Pistons)
local LEVELS = {
	[1] = { House = 1, Fence = 0, Farm = 1, Pistons = {} },
	[2] = { House = 2, Fence = 1, Farm = 3, Pistons = { Ferro = 1 } },
	[3] = { House = 3, Fence = 2, Farm = 6, Pistons = { Ferro = 1, Aco = 2 } },
	[4] = { House = 4, Fence = 3, Farm = 10, Pistons = { Ferro = 1, Aco = 1, Blindado = 2 } },
	[5] = { House = 2, Fence = 3, Farm = 5, Pistons = { Aco = 2 } },
	[6] = { House = 3, Fence = 1, Farm = 9, Pistons = { Blindado = 1, Ferro = 1 }, Open = true },
	[7] = { House = 4, Fence = 2, Farm = 7, Pistons = { Ferro = 4 } },
}

local args = process.args
if #args < 2 then
	print("uso: lune run plots.luau <lugar.rbxlx> <saída.json>")
	process.exit(1)
end

local game = roblox.deserializePlace(fs.readFile(args[1]))

-- textos dos módulos embutidos no lugar: tudo de ReplicatedStorage.Shared e o PlotBuilder
local sources: { [string]: string } = {}
local shared = game:GetService("ReplicatedStorage"):FindFirstChild("Shared")
for _, m in shared:GetChildren() do
	if m:IsA("ModuleScript") then
		sources[m.Name] = m.Source
	end
end
for _, d in game:GetService("ServerScriptService"):GetDescendants() do
	if d:IsA("ModuleScript") and d.Name == "PlotBuilder" then
		sources.PlotBuilder = d.Source
	end
end
assert(sources.PlotBuilder, "o lugar não tem o PlotBuilder")

-- os modelos do Blender das bases que existem: um Model de mentira (só a Pivot, na origem) em Models3D
local models = roblox.Instance.new("Folder")
models.Name = "Models3D"
local fbx = if sources.HouseLayout then args[3] else nil -- lugar antigo (sem a planta das casas): só os blocos
local RUNTIME = { "Casa1", "Casa2", "Casa3", "Casa4", "Cerca1", "Cerca2", "Cerca3", "Farm", "PlacaDono", "Esteira" }
for _, name in RUNTIME do
	if fbx and fs.isFile(fbx .. "/" .. name .. ".fbx") then
		local m = roblox.Instance.new("Model")
		m.Name = name
		local pivot = roblox.Instance.new("Part")
		pivot.Name = "Pivot"
		pivot.Parent = m
		if string.sub(name, 1, 5) == "Cerca" then
			-- uma folha do portão de mentira (invisível): o PlotBuilder põe na peça Gate e deixa a caixa do portão invisível,
			-- como com o modelo de verdade (as folhas aparecem pelo FBX)
			local leaf = roblox.Instance.new("Part")
			leaf.Name = "Portao_000000"
			leaf.Transparency = 1
			leaf.Parent = m
		end
		m.Parent = models
	end
end

local builder, load = Shim.Load(sources, if #models:GetChildren() > 0 then models else nil)
local Config = load("Config")
local glass = sources.HouseLayout and load("HouseLayout").GlassAlpha
local plots = game:GetService("Workspace"):FindFirstChild("Plots")
local parts, lights, info, swaps = {}, {}, {}, {}
for _, plot in plots:GetChildren() do
	local index = plot:GetAttribute("Index")
	local data = index and LEVELS[index]
	if data then
		local built = Shim.Build(builder, plot, index, data)
		local count = 0
		local house = built and built:FindFirstChild("Casa" .. data.House)
		if house then
			-- o frame da casa (HouseLayout): na âncora Door do terreno, no chão
			local anchors = plot:FindFirstChild("Anchors")
			local door = anchors:FindFirstChild("Door").CFrame.Position
			local frame = anchors.CFrame * roblox.CFrame.new(door.X, 0, door.Z)
			local c = { frame:GetComponents() }
			table.insert(swaps, {
				name = house.Name,
				model = "Plot" .. index .. "/Built/" .. house.Name,
				pos = { c[1], c[2], c[3] },
				yaw = math.deg(math.atan2(c[6], c[4])),
				scale = 1,
				colors = {},
				alphas = { Vidro = glass },
			})
		end
		-- Task 27: os outros modelos que o PlotBuilder pôs (o frame é o pivô do clone)
		local function swap(name: string, clone: any, path: string, colors: any, alphas: any)
			local c = { clone.WorldPivot:GetComponents() }
			table.insert(swaps, {
				name = name,
				model = "Plot" .. index .. "/Built/" .. path,
				pos = { c[1], c[2], c[3] },
				yaw = math.deg(math.atan2(c[6], c[4])),
				scale = 1,
				colors = colors,
				alphas = alphas,
			})
		end
		if built then
			local fence = built:FindFirstChild("Fence")
			local cerca = fence and fence:FindFirstChild("Cerca" .. data.Fence)
			if cerca then
				local alphas = {}
				if data.Fence == 2 then
					-- a tela da cerca (Tela) e a do portão (a peça Portao na cor da tela) translúcidas, como o PlotBuilder deixa
					local look = Config.PlotLook.Fence[2]
					alphas.Tela = look.MeshAlpha
					alphas[("Portao_%02X%02X%02X"):format(look.Mesh[1], look.Mesh[2], look.Mesh[3])] = look.MeshAlpha
				end
				if data.Open then
					alphas.Portao = Config.Gate.OpenTransparency
				end
				swap(cerca.Name, cerca, "Fence/" .. cerca.Name, {}, alphas)
			end
			for k = 1, 3 do
				local machine = built:FindFirstChild("FarmMachine" .. k)
				local clone = machine and machine:FindFirstChild("Model3D")
				if clone then
					swap("Farm", clone, machine.Name .. "/Model3D", {}, {})
				end
			end
			local sign = built:FindFirstChild("NameSign")
			local placa = sign and sign:FindFirstChild("PlacaDono")
			if placa then
				local rgb = Config.PlotLook.Colors[index]
				swap("PlacaDono", placa, "NameSign/PlacaDono", { Neon = ("%02X%02X%02X"):format(rgb[1], rgb[2], rgb[3]) }, {})
			end
			local tread = built:FindFirstChild("Treadmill")
			local esteira = tread and tread:FindFirstChild("Esteira")
			if esteira then
				swap("Esteira", esteira, "Treadmill/Esteira", {}, {})
			end
		end
		if built and data.Open then
			Shim.Open(built, Config)
		end
		if built then
			for _, part in Shim.Parts(built) do
				count += 1
				local row = Shim.Row(part)
				if row then
					table.insert(parts, row)
				end
			end
			for _, light in Shim.Lights(built) do
				table.insert(lights, light)
			end
		end
		table.insert(info, { index = index, house = data.House, fence = data.Fence, farm = data.Farm, pistons = data.Pistons, open = data.Open == true, parts = count })
	end
end
table.sort(info, function(a, b)
	return a.index < b.index
end)
-- (sem casas do Blender, sem a chave: a tabela vazia sairia como objeto no JSON)
fs.writeFile(args[2], serde.encode("json", { parts = parts, lights = lights, plots = info, swaps = if #swaps > 0 then swaps else nil }))
local summary = {}
for _, p in info do
	table.insert(summary, ("%d:%d"):format(p.index, p.parts))
end
print(("%s: %d peças visíveis, %d luzes (peças por terreno %s)"):format(args[2], #parts, #lights, table.concat(summary, " ")))
