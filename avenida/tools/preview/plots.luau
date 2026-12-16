--[[
	Monta as 7 bases do lugar com o PlotBuilder EMBUTIDO no lugar (o mesmo código que o servidor roda) e
	escreve as peças no formato do export.py, para a prévia mostrar as casas, cercas, farm e pistões.

	  lune run avenida/tools/preview/plots.luau <lugar.rbxlx> <saída.json>

	Cada terreno ganha um nível diferente (LEVELS abaixo): do Barraco sem cerca (1) ao Sobrado com muro (4).
	O terreno 6 aparece sendo invadido (Open: porta girada, travas recolhidas e portão quebrado, com as contas do
	Invasion), para ver a base aberta.
	Lugar antigo (outro PlotBuilder) também serve: é assim que a prévia "antes" sai do commit anterior.
	JSON: parts e lights (formato do export.py) e plots = [{ index, house, fence, farm, pistons, parts }].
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

local builder, load = Shim.Load(sources)
local Config = load("Config")
local plots = game:GetService("Workspace"):FindFirstChild("Plots")
local parts, lights, info = {}, {}, {}
for _, plot in plots:GetChildren() do
	local index = plot:GetAttribute("Index")
	local data = index and LEVELS[index]
	if data then
		local built = Shim.Build(builder, plot, index, data)
		local count = 0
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
fs.writeFile(args[2], serde.encode("json", { parts = parts, lights = lights, plots = info }))
local summary = {}
for _, p in info do
	table.insert(summary, ("%d:%d"):format(p.index, p.parts))
end
print(("%s: %d peças visíveis, %d luzes (peças por terreno %s)"):format(args[2], #parts, #lights, table.concat(summary, " ")))
