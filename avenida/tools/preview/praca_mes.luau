--[=[
	A Praça do mês (Config.PlazaMonth) para a prévia: lê do Config EMBUTIDO no lugar o que um tema põe no mapa, com a data que for.
	Usado pelo export.py --praca=<Id>.

	  lune run avenida/tools/preview/praca_mes.luau <Config.luau> <Id do tema> <saída.json>

	JSON: stage = o modelo no lugar do chafariz, scene = [[modelo, x, y, z, giro, escala]] e lights (no formato das do export.py).
]=]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local args = process.args
if #args < 3 then
	print("uso: lune run praca_mes.luau <Config.luau> <Id> <saída.json>")
	process.exit(1)
end

local Config = luau.load(fs.readFile(args[1]), { debugName = "Config" })()
for _, theme in Config.PlazaMonth.Themes do
	if theme.Id == args[2] then
		local out = { stage = theme.Stage, scene = {}, lights = {} }
		for _, s in theme.Scene do
			table.insert(out.scene, { s[1], s[2], s[3], s[4], s[5] or 0, s[6] or 1 })
		end
		local lamps = theme.Lights
		for _, at in lamps.At do
			table.insert(out.lights, { at[1], at[2], at[3], lamps.Color[1] * 65536 + lamps.Color[2] * 256 + lamps.Color[3], lamps.Range, lamps.Brightness, 1 })
		end
		fs.writeFile(args[3], serde.encode("json", out))
		return
	end
end
print("não há tema " .. args[2])
process.exit(1)
