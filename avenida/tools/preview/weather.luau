--[=[
	O clima de cada zona (Task 30) para a prévia: roda o Config e o Shared/WeatherRules EMBUTIDOS no lugar (o mesmo código da tela,
	StarterPlayerScripts/Weather) e escreve o efeito de cada zona. Usado pelo export.py.

	  lune run avenida/tools/preview/weather.luau <Config.luau> <WeatherRules.luau> <saída.json>

	JSON: box = [x, y, z] (a caixa em volta da câmera) e zones = { ["<zona>"] = { kind, rate, lowRate, color (0xRRGGBB), size = [de, até],
	life, speed, wind, drop } } só das zonas com clima.
]=]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local args = process.args
if #args < 3 then
	print("uso: lune run weather.luau <Config.luau> <WeatherRules.luau> <saída.json>")
	process.exit(1)
end

local function load(path: string): any
	return luau.load(fs.readFile(path), { debugName = path })()
end

local Config = load(args[1])
local Rules = load(args[2])
local out = { box = Config.Weather.Box, zones = {} }
for n in Config.Zones do
	local fx = Rules.For(Config, n)
	if fx then
		out.zones[tostring(n)] = {
			kind = fx.Kind,
			rate = Rules.Rate(Config, fx, false),
			lowRate = Rules.Rate(Config, fx, true),
			color = fx.Color[1] * 65536 + fx.Color[2] * 256 + fx.Color[3],
			size = fx.Size,
			life = fx.Life,
			speed = fx.Speed,
			wind = fx.Wind,
			drop = fx.Drop,
		}
	end
end
fs.writeFile(args[3], serde.encode("json", out))
