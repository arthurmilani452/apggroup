--[[
	As contas da DISPUTA (Shared/CrownRules, TapRules, TapActs e DisputeRules) para o disputa.py montar as fotos de estudo fora do Roblox: ele pergunta, aqui
	responde a regra de verdade do jogo.
	  lune run avenida/tools/preview/disputa entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ [ "CrownRules", "Arc", 1, 2, ... ], [ "Config", "Crown" ], ... ]     um pedido por linha: o módulo, o nome e, se for função, o que ela recebe
	saída:   [ [ o que ela devolveu, ... ], ... ]     um CFrame vira 12 números (a posição e o giro por linhas)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local loaded: { [string]: any } = {}
local function shared(name: string): any
	if loaded[name] == nil then
		local source = fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau")
		local env: any = { CFrame = roblox.CFrame, Vector3 = roblox.Vector3, script = { Parent = setmetatable({}, { __index = function(_, key) return key end }) }, require = function(key) return shared(key) end }
		loaded[name] = luau.load(source, { environment = env, injectGlobals = true })()
	end
	return loaded[name]
end

local function plain(value: any): any
	if type(value) == "userdata" then
		local ok, x, y, z, a, b, c, d, e, f, g, h, i = pcall(value.GetComponents, value)
		return if ok then { x, y, z, a, b, c, d, e, f, g, h, i } else { value.X, value.Y, value.Z }
	elseif type(value) == "table" then
		local copy = {}
		for key, one in value do
			copy[key] = plain(one)
		end
		return copy
	end
	return value
end

local out = {}
for i, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	for k = 3, #ask do
		if type(ask[k]) == "table" and #ask[k] == 12 then -- 12 números = um CFrame
			ask[k] = roblox.CFrame.new(table.unpack(ask[k]))
		end
	end
	local thing = shared(ask[1])[ask[2]]
	out[i] = if type(thing) == "function" then table.pack(thing(table.unpack(ask, 3))) else { thing }
	out[i].n = nil
	out[i] = plain(out[i])
end
fs.writeFile(process.args[2], serde.encode("json", out))
