--[[
	Monta as 7 bases do lugar com o PlotBuilder EMBUTIDO no lugar (o mesmo código que o servidor roda) e
	escreve as peças no formato do export.py, para a prévia mostrar as casas, cercas, farm e pistões.

	  lune run avenida/tools/preview/plots.luau <lugar.rbxlx> <saída.json> [<pasta dos FBX>]

	Com a pasta dos FBX (avenida/art/blender/out), cada Casa<n>.fbx que existir entra como um modelo de mentira em Models3D
	(só a peça Pivot): o PlotBuilder monta a casa como no jogo com o modelo (a estrutura quase invisível, sem enfeites em
	blocos, as luzes da planta) e o JSON ganha swaps = [{ name, model, pos, yaw, scale, colors, alphas }] no frame da casa
	(o mesmo formato das âncoras do export.py): a prévia põe o FBX ali.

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

-- as casas do Blender que existem: um Model de mentira (só a Pivot, na origem) em Models3D
local models = roblox.Instance.new("Folder")
models.Name = "Models3D"
local fbx = if sources.HouseLayout then args[3] else nil -- lugar antigo (sem a planta das casas): só os blocos
for lv = 1, 4 do
	if fbx and fs.isFile(fbx .. "/Casa" .. lv .. ".fbx") then
		local m = roblox.Instance.new("Model")
		m.Name = "Casa" .. lv
		local pivot = roblox.Instance.new("Part")
		pivot.Name = "Pivot"
		pivot.Parent = m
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
