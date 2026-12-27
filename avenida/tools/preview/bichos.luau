--[[
	Os bichos com juntas (Config.CritterLook) para a prévia e para os testes: as poses saem do Shared/CritterMoves de verdade.

	  lune run avenida/tools/preview/bichos.luau <pedidos.json> <saída.json>      (da pasta do repositório)

	pedidos = [ { kind, acts = [ [estado, t, speed], ... ] } ]: os estados de um pedido vão um por cima do outro (parado, o pombo é um Walk e um Peck).
	saída = { looks = Config.CritterLook, frames = [ { ["<rótulo>"] = os 12 números do CFrame (x, y, z e a rotação por linha), no quadro do modelo } ],
	stride = { ["<bicho>"] = { ["<estado>"] = studs } } }
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local SHARED = "avenida/src/ReplicatedStorage/Shared/"
local CFrame = roblox.CFrame

local cache: { [string]: any } = {}
local load: (string) -> any
local parent = setmetatable({}, {
	__index = function(_, key)
		return key
	end,
})
load = function(name: string): any
	if cache[name] == nil then
		cache[name] = luau.load(fs.readFile(SHARED .. name .. ".luau"), {
			debugName = name,
			environment = setmetatable({ script = { Parent = parent }, require = load, CFrame = CFrame, Vector3 = roblox.Vector3 }, { __index = _G }) :: any,
		})()
	end
	return cache[name]
end

local LOOK, CM = load("Config").CritterLook, load("CritterMoves")
local out = { looks = LOOK, frames = {}, stride = {} }
for _, row in serde.decode("json", fs.readFile(process.args[1])) do
	local joints = LOOK[row.kind].Joints
	local pose, at = {}, {}
	for _, j in joints do
		pose[j.Label] = CFrame.new()
	end
	for _, act in row.acts do
		CM.Pose(row.kind, act[1], act[2], act[3] or 0, pose)
	end
	local frame = {}
	for _, j in joints do
		local spot = CFrame.new(j.At[1], j.At[2], j.At[3])
		at[j.Label] = (if j.Parent then at[j.Parent] else CFrame.new()) * spot * pose[j.Label] * spot:Inverse()
		frame[j.Label] = { at[j.Label]:GetComponents() }
	end
	table.insert(out.frames, frame)
end
for kind, look in LOOK do
	if type(look) == "table" then
		out.stride[kind] = {}
		for _, state in { "Walk", "Trot" } do
			if CM.Has(kind, state) then
				out.stride[kind][state] = CM.Stride(kind, state)
			end
		end
	end
end
fs.writeFile(process.args[2], serde.encode("json", out))
