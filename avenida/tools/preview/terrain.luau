--[[
	Despeja o chão de terreno (Shared/TerrainPlan) visto de cima, em JSON: o mesmo plano que o servidor monta.
	Usado pela prévia do mapa (export.py) e pelo pytest (pisos lisos em cima de chão sem grama animada).

	  lune run avenida/tools/preview/terrain.luau <Config.luau> <TerrainPlan.luau> <saída.json>

	JSON: cell (studs), materials (nomes), cells = [ix, iz, superfície do sólido ou false, índice do material (1..) ou 0, superfície da água ou false],
	colors (Config.Terrain.Colors), water (Config.Terrain.Water), top, bottom, items (blocos do plano), voxels (estimativa).
	A coluna ix, iz vai de ix * cell a (ix + 1) * cell em X (idem em Z).
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local args = process.args
if #args < 3 then
	print("uso: lune run terrain.luau <Config.luau> <TerrainPlan.luau> <saída.json>")
	process.exit(1)
end

local function load(path: string): any
	return luau.load(fs.readFile(path), { debugName = path })()
end

local function round(v: number?): any
	if v == nil then
		return false
	end
	return math.floor(v * 1000 + 0.5) / 1000
end

local Config = load(args[1])
local TerrainPlan = load(args[2])
local T = Config.Terrain
local plan = TerrainPlan.Build(Config)
local grid = TerrainPlan.Rasterize(plan, T.Voxel, T.SurfaceLift)

local materials: { string } = {}
local index: { [string]: number } = {}
local cells = {}
for ix, row in grid.Cols do
	for iz, col in row do
		local mi = 0
		if col.Material then
			if not index[col.Material] then
				table.insert(materials, col.Material)
				index[col.Material] = #materials
			end
			mi = index[col.Material]
		end
		table.insert(cells, { ix, iz, round(col.Top), mi, round(col.Water) })
	end
end

local out = {
	cell = grid.Cell,
	materials = materials,
	cells = cells,
	colors = T.Colors,
	water = T.Water,
	top = T.Top,
	bottom = T.Bottom,
	items = #plan,
	voxels = TerrainPlan.VoxelEstimate(plan),
}
fs.writeFile(args[3], serde.encode("json", out))
print(("%s: %d blocos no plano, %d colunas, ~%d voxels"):format(args[3], #plan, #cells, out.voxels))
