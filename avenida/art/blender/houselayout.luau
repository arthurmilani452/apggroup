--[[
	Exporta a planta das casas das bases (Shared/HouseLayout) em JSON para o Blender (CasasBase.py) e para o pytest, com a
	casa em blocos de cada nível montada pelo PlotBuilder de verdade (no Lune, pelo shim da prévia), no frame da casa.

	  lune run avenida/art/blender/houselayout.luau <raiz do repositório> <saída.json>

	JSON: vault, glassAlpha, flat, floorTop, look (Config.PlotLook: Lamp, Door, Roof, Window, Piston, Wall, FloorSlab) e
	levels = [{ level, name, slots, look (Config.PlotLook.House[n]), shell, items (com box = { centro, tamanho }), lights,
	clear, blocks, box }]. blocks: as peças da casa em blocos (Built.House) no frame da casa (origem na âncora Door, no
	chão): { name, class, shape, pos, rot (9, por linhas), size, color, material, alpha, solid }; box: a caixa das peças
	visíveis da casa em blocos ({ min, max }). As cores saem sem a variação de brilho por peça (Config.PlotLook.Jitter = 0).
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local args = process.args
if #args < 2 then
	print("uso: lune run houselayout.luau <raiz do repositório> <saída.json>")
	process.exit(1)
end
local ROOT = args[1]
local SHARED = ROOT .. "/avenida/src/ReplicatedStorage/Shared"

local sources: { [string]: string } = {
	PlotBuilder = fs.readFile(ROOT .. "/avenida/src/ServerScriptService/Game/PlotBuilder.luau"),
}
for _, entry in fs.readDir(SHARED) do
	if string.sub(entry, -5) == ".luau" then
		sources[string.sub(entry, 1, -6)] = fs.readFile(SHARED .. "/" .. entry)
	end
end
local Shim = luau.load(fs.readFile(ROOT .. "/avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })()
local builder, load = Shim.Load(sources)
local Config = load("Config")
local L = load("HouseLayout")
local Look = Config.PlotLook
-- as cores exatas do Config, sem a variação de brilho por peça: o modelo junta as peças da mesma cor numa MeshPart só
Look.Jitter = 0

local function round(v: number): number
	return math.floor(v * 1000 + 0.5) / 1000
end

-- um terreno de mentira com a âncora Door na origem: as peças saem já no frame da casa
local plot = roblox.Instance.new("Model")
plot.Name = "Plot"
local anchors = roblox.Instance.new("Part")
anchors.Name = "Anchors"
anchors.CFrame = roblox.CFrame.identity
anchors.Parent = plot
for name, at in { Door = { 0, 0, 0 }, House = { 0, 0, L.Vault[2] }, Vault = { L.Vault[1], 1, L.Vault[2] }, Farm = { -20, 0, 10 }, Gate = { 0, 0, 36 } } do
	local att = roblox.Instance.new("Attachment")
	att.Name = name
	att.CFrame = roblox.CFrame.new(at[1], at[2], at[3])
	att.Parent = anchors
end

local function blocksOf(lv: number): ({ any }, any)
	local built = Shim.Build(builder, plot, 1, { House = lv, Fence = 0, Farm = 1, Pistons = {} })
	local list = {}
	local lo, hi = { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge }
	for _, part in Shim.Parts(built:FindFirstChild("House")) do
		local c = { part.CFrame:GetComponents() }
		local rot = {}
		for i = 4, 12 do
			table.insert(rot, round(c[i]))
		end
		local s = part.Size
		local shape = "Block"
		if part.ClassName == "Part" then
			shape = part.Shape.Name
		end
		table.insert(list, {
			name = part.Name,
			class = part.ClassName,
			shape = shape,
			pos = { round(c[1]), round(c[2]), round(c[3]) },
			rot = rot,
			size = { round(s.X), round(s.Y), round(s.Z) },
			color = { math.floor(part.Color.R * 255 + 0.5), math.floor(part.Color.G * 255 + 0.5), math.floor(part.Color.B * 255 + 0.5) },
			material = part.Material.Name,
			alpha = round(part.Transparency),
			solid = part.CanCollide,
		})
		if part.Transparency < 1 then
			local half = { s.X / 2, s.Y / 2, s.Z / 2 }
			for a = 1, 3 do
				local ext = math.abs(rot[a * 3 - 2]) * half[1] + math.abs(rot[a * 3 - 1]) * half[2] + math.abs(rot[a * 3]) * half[3]
				lo[a] = math.min(lo[a], c[a] - ext)
				hi[a] = math.max(hi[a], c[a] + ext)
			end
		end
	end
	built:Destroy()
	return list, { min = { round(lo[1]), round(lo[2]), round(lo[3]) }, max = { round(hi[1]), round(hi[2]), round(hi[3]) } }
end

local levels = {}
for lv = 1, 4 do
	local items = {}
	for _, it in L.Items[lv] do
		local c, s = L.Box(lv, it)
		local row = table.clone(it)
		row.Box = { c, s }
		table.insert(items, row)
	end
	local blocks, box = blocksOf(lv)
	table.insert(levels, {
		level = lv,
		name = Config.House[lv].Name,
		slots = Config.House[lv].Slots,
		look = Look.House[lv],
		shell = L.Shell(lv),
		items = items,
		lights = L.Lights[lv],
		clear = L.Clear(lv),
		blocks = blocks,
		box = box,
	})
end

local out = {
	vault = L.Vault,
	glassAlpha = L.GlassAlpha,
	flat = L.Flat,
	floorTop = Look.FloorTop,
	look = {
		Lamp = Look.Lamp,
		Door = Look.Door,
		Roof = Look.Roof,
		Window = Look.Window,
		Piston = Look.Piston,
		Wall = Look.Wall,
		FloorSlab = Look.FloorSlab,
		Floor = Look.Floor,
	},
	levels = levels,
}
fs.writeFile(args[2], serde.encode("json", out))
print(("%s: %d níveis"):format(args[2], #levels))
