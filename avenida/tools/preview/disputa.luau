--[[
	As contas da DISPUTA (Shared/CrownRules, TapRules e DisputeRules) para o disputa.py montar as fotos de estudo fora do Roblox: ele pergunta, aqui
	responde a regra de verdade do jogo.
	  lune run avenida/tools/preview/disputa entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ [ "CrownRules", "Arc", 1, 2, ... ], [ "Config", "Crown" ], ... ]     um pedido por linha: o módulo, o nome e, se for função, o que ela recebe
	saída:   [ [ o que ela devolveu, ... ], ... ]
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local loaded: { [string]: any } = {}
local function shared(name: string): any
	if loaded[name] == nil then
		local source = fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau")
		local env: any = { script = { Parent = setmetatable({}, { __index = function(_, key) return key end }) }, require = function(key) return shared(key) end }
		loaded[name] = luau.load(source, { environment = env, injectGlobals = true })()
	end
	return loaded[name]
end

local out = {}
for i, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local thing = shared(ask[1])[ask[2]]
	out[i] = if type(thing) == "function" then table.pack(thing(table.unpack(ask, 3))) else { thing }
	out[i].n = nil
end
fs.writeFile(process.args[2], serde.encode("json", out))
