--[=[
	O Natal (Config.Natal) para a prévia: roda o Config, o NatalRules e o WeatherRules EMBUTIDOS no lugar com o evento ligado (o mesmo
	código do servidor e da tela) e escreve o que muda no mapa. Usado pelo export.py --natal.

	  lune run avenida/tools/preview/natal.luau <pasta com os .luau do Shared> <models.json> <cores.json> <saída.json>

	cores.json: [[modelo, rótulo, "RRGGBB"]] das cores postas pelas âncoras (Color_<Rótulo>); saem em tint, com a neve.

	JSON: scene = [[modelo, x, y, z, giro, escala]] (o Ladrão Noel incluído), ground = { ["<região do xadrez>"] = "montanha" },
	lights (as luzes da árvore, no formato das do export.py), roofs, roof e terrain (as lojas de telhado em bloco nevado, a cor dele e as cores do capim do terreno),
	snow = { [modelo] = { ["<peça>"] = "RRGGBB" } } (só as peças que ganham neve) e weather = { box, zones } (com a zona "0", a praça) e
	hats = { [bicho] = { scale, at, tilt } } (o gorro de cada um).
]=]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local args = process.args
if #args < 4 then
	print("uso: lune run natal.luau <pasta> <models.json> <cores.json> <saída.json>")
	process.exit(1)
end

-- o require dos módulos do Shared pelo texto deles (script.Parent.<Nome>)
local MARK = {}
local cache: { [string]: any } = {}
local parent = setmetatable({}, {
	__index = function(_, key)
		return setmetatable({ Module = key }, MARK)
	end,
})
local load: (string) -> any
local env = setmetatable({
	script = { Parent = parent },
	require = function(target: any): any
		return load(target.Module)
	end,
}, { __index = _G })
load = function(name: string): any
	if cache[name] == nil then
		cache[name] = luau.load(fs.readFile(args[1] .. "/" .. name .. ".luau"), { debugName = name, environment = env })()
	end
	return cache[name]
end

local Config, Rules, Weather, Screen = load("Config"), load("NatalRules"), load("WeatherRules"), load("NatalScreenRules")
local N = Config.Natal
local out = { scene = {}, ground = {}, groundTint = N.Snow.Tint, snow = {}, weather = { box = Config.Weather.Box, zones = {} }, hats = {}, tint = {}, roofs = N.Snow.Roofs, roof = N.Snow.Color, terrain = N.Snow.Terrain, lights = {} }

for _, s in N.Scene do
	table.insert(out.scene, { s[1], s[2], s[3], s[4], s[5] or 0, s[6] or 1 })
end
local g = N.GiverAt
table.insert(out.scene, { "LadraoNoel", g[1], g[2], g[3], N.GiverTurn, 1 })

local lamps = N.TreeLights
for _, at in lamps.At do
	table.insert(out.lights, { at[1], at[2], at[3], lamps.Color[1] * 65536 + lamps.Color[2] * 256 + lamps.Color[3], lamps.Range, lamps.Brightness, 1 })
end

for _, key in N.Snow.Ground do
	out.ground[key] = "montanha"
end

for _, m in serde.decode("json", fs.readFile(args[2])) do
	local painted = {}
	for _, part in m.parts do
		local label, hex = string.match(part, "^([%w]+)_(%x%x%x%x%x%x)")
		if label then
			local snow = Rules.SnowColor(m.name, label, hex)
			if snow then
				painted[part] = snow
			end
		end
	end
	if next(painted) then
		out.snow[m.name] = painted
	end
end

for _, c in serde.decode("json", fs.readFile(args[3])) do
	out.tint[table.concat(c, "|")] = Rules.SnowColor(c[1], c[2], c[3])
end

for kind, hat in Screen.Hats do
	out.hats[kind] = { scale = hat.Scale, at = hat.At, tilt = hat.Tilt }
end

local event = Weather.Event(Config, true)
for n = 0, #Config.Zones do
	local fx = Weather.For(Config, n, event)
	if fx then
		out.weather.zones[tostring(n)] = {
			kind = fx.Kind,
			rate = Weather.Rate(Config, fx, false),
			lowRate = Weather.Rate(Config, fx, true),
			color = fx.Color[1] * 65536 + fx.Color[2] * 256 + fx.Color[3],
			size = fx.Size,
			life = fx.Life,
			speed = fx.Speed,
			wind = fx.Wind,
			drop = fx.Drop,
		}
	end
end
fs.writeFile(args[4], serde.encode("json", out))
