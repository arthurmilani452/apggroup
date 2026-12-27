--[[
	Os bichos com juntas (Config.CritterLook) para a prévia e para os testes: as poses saem do Shared/CritterMoves de verdade.

	  lune run avenida/tools/preview/bichos.luau <pedidos.json> <saída.json>      (da pasta do repositório)

	pedidos = [ { kind, acts = [ [estado, t, speed], ... ], fat } ]: os estados de um pedido vão um por cima do outro (parado, o pombo é um Walk e um Peck);
	fat = o gordo do bando (look.Fat): as peças dele saem esticadas (a rotação vem com o tamanho dentro). [ "Tread", x, z, giro ] = o CritterMoves.Tread do
	caranguejo: as patas pisam e o corpo anda isso, com elas presas no chão.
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

local LOOK, CM, Rig = load("Config").CritterLook, load("CritterMoves"), load("CritterRig")
local out = { looks = LOOK, frames = {}, stride = {} }
for _, row in serde.decode("json", fs.readFile(process.args[1])) do
	local joints = LOOK[row.kind].Joints
	local pose, at = {}, {}
	for _, j in joints do
		pose[j.Label] = CFrame.new()
	end
	for _, act in row.acts do
		if act[1] == "Tread" then
			-- as patas pisam onde estão e o caranguejo sai de cima delas: x, z e giro (a pata presa no limite, como quando ele raspa na beira da areia)
			local c = {}
			CM.Tread(c, 0, 0, 0, 1, pose)
			CM.Tread(c, act[2], act[3], act[4] or 0, 0.001, pose)
		else
			CM.Pose(row.kind, act[1], act[2], act[3] or 0, pose)
		end
	end
	local frame = {}
	for _, j in joints do
		local spot = CFrame.new(j.At[1], j.At[2], j.At[3])
		at[j.Label] = (if j.Parent then at[j.Parent] else CFrame.new()) * spot * pose[j.Label] * spot:Inverse()
		frame[j.Label] = { at[j.Label]:GetComponents() }
	end
	if row.fat then
		-- a conta da tela (Critters.build): o corpo e as asas esticados, e os outros só se afastam
		local fat = LOOK[row.kind].Fat
		local rig = Rig.New(LOOK[row.kind], roblox.Vector3.new(fat.Size[1], fat.Size[2], fat.Size[3]))
		rig.pose = pose
		Rig.Solve(rig, CFrame.new())
		for i, j in joints do
			local wide = table.find(fat.Labels, j.Label) ~= nil
			local n = { (rig.frames[i] * (if wide then CFrame.new(-rig.at[i]) else CFrame.new(-j.At[1], -j.At[2], -j.At[3]))):GetComponents() }
			for k = 4, 12 do
				n[k] *= if wide then fat.Size[(k - 4) % 3 + 1] else 1
			end
			frame[j.Label] = n
		end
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
