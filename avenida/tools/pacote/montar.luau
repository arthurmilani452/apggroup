--[[
	Monta o pacote (.rbxm) do jogo a partir do lugar gerado (Lune).
	    lune run avenida/tools/pacote/montar.luau <lugar.rbxlx> <Instalar.luau> <saida.rbxm>
	O pacote é uma pasta AvenidaPacote com uma pasta por destino (Lighting, ReplicatedFirst, ReplicatedStorage,
	ServerScriptService, StarterPlayerScripts, Workspace sem Terrain e Camera) e o ModuleScript Instalar, que põe tudo no lugar aberto no Studio.
]]
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local Instance = roblox.Instance

local src, installer, dst = process.args[1], process.args[2], process.args[3]
assert(src and installer and dst, "uso: montar.luau <lugar.rbxlx> <Instalar.luau> <saida.rbxm>")
local game = roblox.deserializePlace(fs.readFile(src))

local root = Instance.new("Folder")
root.Name = "AvenidaPacote"
local counts = {}
local function pack(key: string, from: any, skip: { [string]: boolean }?)
	local folder = Instance.new("Folder")
	folder.Name = key
	local n = 0
	for _, child in from:GetChildren() do
		if not (skip and skip[child.ClassName]) then
			child.Parent = folder
			n += 1
		end
	end
	folder.Parent = root
	table.insert(counts, key .. "=" .. n)
end
pack("Lighting", game:GetService("Lighting"))
pack("ReplicatedFirst", game:GetService("ReplicatedFirst"))
pack("ReplicatedStorage", game:GetService("ReplicatedStorage"))
pack("ServerScriptService", game:GetService("ServerScriptService"))
pack("StarterPlayerScripts", game:GetService("StarterPlayer"):FindFirstChildOfClass("StarterPlayerScripts"))
pack("Workspace", game:GetService("Workspace"), { Terrain = true, Camera = true })

local module = Instance.new("ModuleScript")
module.Name = "Instalar"
module.Source = fs.readFile(installer)
module.Parent = root

local bytes = roblox.serializeModel({ root })
fs.writeFile(dst, bytes)
print("ok", #bytes, table.concat(counts, " "))
