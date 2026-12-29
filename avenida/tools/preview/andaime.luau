--[[
	A obra do próximo nível em números, para o andaime.py: as contas são as do jogo (Shared/ScaffoldRules).
	  lune run avenida/tools/preview/andaime.luau entrada.json saida.json     (rode da pasta do repositório)
	  lune run avenida/tools/preview/andaime.luau coroa <nível>                (escreve onde a coroa pousa)
	entrada: uma lista de { level, stage }; saída, na mesma ordem, as peças de cada obra: { name, at = { x, y, z } no quadro do terreno, turned, scale, colors, hide }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local ROOT = "avenida/src/ReplicatedStorage/Shared/"
local loaded: { [string]: any } = {}
local Shared = setmetatable({ WaitForChild = function(_, name) return name end }, { __index = function(_, name) return name end })
local function shared(name: string): any
	if loaded[name] == nil then
		local env = setmetatable({ script = { Parent = Shared }, require = shared }, { __index = getfenv() })
		loaded[name] = luau.load(fs.readFile(ROOT .. name .. ".luau"), { debugName = name, environment = env :: any })()
	end
	return loaded[name]
end
local Rules = shared("ScaffoldRules")

if process.args[1] == "coroa" then -- onde a coroa da avenida pousa numa base deste nível (o CrownFX.Seat): x, y, z e o tamanho
	local level = tonumber(process.args[2]) :: number
	local C, Levels = shared("Config").Crown, shared("LevelRules")
	local roof = Levels.Roof(level)
	local seat = if roof > 0 then C.Seat[#C.Seat] else C.Seat[1]
	print(serde.encode("json", if roof > 0 then { 0, roof + seat[1] + Rules.Crown(level), shared("LevelBook").Tower.Z, shared("CrownRules").Size(seat[3], roof) } else { 0, seat[1], shared("HomeLayout").DoorZ + seat[2], seat[3] }))
	return
end

local function hex(c: { number }): string
	return ("%02X%02X%02X"):format(c[1], c[2], c[3])
end

local out = {}
for i, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local list = {}
	local at = Rules.Place(ask.level)
	local tones = Rules.Tones(ask.level)
	local function put(name: string, up: number, turned: boolean, colors: any, hide: { string }?)
		table.insert(list, { name = name, at = { at.X, at.Y + up * at.Scale, at.Z }, turned = turned, scale = at.Scale, colors = colors, hide = hide or {} })
	end
	if at then
		local brick = { Tijolo = hex(tones.Body), Claro = hex(tones.Other), Tubo = hex(tones.Tube) }
		put("AndaimeBase", 0, false, brick)
		for k = 1, at.Lifts do
			put("AndaimeBase", -k * (Rules.Top - Rules.Foot), false, brick, Rules.Extra)
		end
		for k = 1, ask.stage do
			local up, turned = Rules.Row(k)
			put("AndaimeFileira", up, turned, brick)
		end
		local hide = {}
		for k = 1, Rules.Steps do
			if k > ask.stage then
				table.insert(hide, "Tijolo" .. k)
				table.insert(hide, "Claro" .. k)
			end
			brick["Tijolo" .. k], brick["Claro" .. k] = brick.Tijolo, brick.Claro
		end
		if ask.stage < Rules.Steps then
			table.insert(hide, "Fita")
			table.insert(hide, "FitaEscura")
		end
		brick.Fita, brick.FitaEscura = hex(tones.Ribbon), hex(tones.Knot)
		table.insert(list, { name = "AndaimePalete", at = { Rules.Pallet.X, 0, Rules.Pallet.Z }, turned = false, yaw = Rules.Pallet.Yaw, scale = Rules.Pallet.Scale, colors = brick, hide = hide })
		if ask.stage >= Rules.Steps then
			put("AndaimeLaco", 0, false, { Fita = hex(tones.Ribbon), FitaEscura = hex(tones.Knot) })
		end
	end
	out[i] = list
end
local plain = {} -- as mesmas peças em bloco, bola e cilindro (Shared/ScaffoldLook), para o --pecas
for _, name in shared("ScaffoldLook").Names() do
	plain[name] = shared("ScaffoldLook").Get(name)
end
fs.writeFile(process.args[2], serde.encode("json", { works = out, plain = plain }))
