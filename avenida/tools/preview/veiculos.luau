--[[
	Os veículos da corrida em números, para o veiculos.py montar as fotos e o filme de estudo fora do Roblox. As contas são as do jogo: Shared/RideMoves.
	  lune run avenida/tools/preview/veiculos entrada.json saida.json     (rode da pasta do repositório)
	entrada: { rides = { { id, seed?, mount?, dt, every, input = { { speed, turn, rise, ground (0 ou 1), height } } } } }
	saída:   { rides = { { frames = { { parts = { peça do corpo = 12 números, vista da raiz }, moves = { rótulo = 12 números, no quadro do modelo }, base, miss } },
	           events = { { passo, nome, força } }, joints = { rótulo } } }, feet }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local SHARED = "avenida/src/ReplicatedStorage/Shared/"
local cache: { [string]: any } = {}
local function load(name: string): any
	if cache[name] == nil then
		local parent = setmetatable({
			FindFirstChild = function(_, k: string)
				return if fs.isFile(SHARED .. k .. ".luau") then k else nil
			end,
		}, {
			__index = function(_, k: string)
				return k
			end,
		})
		local env = setmetatable({ CFrame = roblox.CFrame, Vector3 = roblox.Vector3, script = { Parent = parent }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile(SHARED .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end

local CFrame = roblox.CFrame
local RideMoves, Config = load("RideMoves"), load("Config")
local body = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local links = {}
for name, j in body.joints do
	links[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]) }
end
local FEET = Config.Rides.Feet
local rig = RideMoves.Rig(links, FEET, 0.262)
local home = CFrame.new(0, -FEET, 0)

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end

local function parts(joints: { [string]: any }): any
	local out = { HumanoidRootPart = CFrame.new() }
	local left = table.clone(body.joints)
	while next(left) do
		local moved = false
		for name, j in left do
			local base = out[j[1]]
			if base then
				out[j[2]] = base * links[name].C0 * (joints[name] or CFrame.new()) * links[name].C1:Inverse()
				left[name] = nil
				moved = true
				break
			end
		end
		assert(moved, "junta solta no boneco_r15.json")
	end
	local list = {}
	for name, cf in out do
		list[name] = nums(cf)
	end
	return list
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local rides = {}
for i, one in ask.rides do
	local rider = RideMoves.New(one.id, one.seed)
	if one.mount then
		RideMoves.Mount(rider)
	end
	local frames, events = {}, {}
	for k, row in one.input do
		RideMoves.Step(rider, { Speed = row[1], Turn = row[2], Rise = row[3], Ground = row[4] > 0, Height = row[5] }, one.dt, Config.FX.Rides)
		for name, v in rider.Events do
			table.insert(events, { k - 1, name, if type(v) == "number" then v else 1 })
		end
		if (k - 1) % one.every == 0 then
			local pose = RideMoves.Solve(rig, rider)
			local moves = {}
			for label, cf in pose.Moves do
				moves[label] = nums(home:Inverse() * cf * home)
			end
			table.insert(frames, { parts = parts(pose.Joints), moves = moves, base = nums(home:Inverse() * pose.Base * home), miss = math.max(pose.Miss, pose.HandMiss) })
		end
	end
	rides[i] = { frames = frames, events = events }
end
fs.writeFile(process.args[2], serde.encode("json", { rides = rides, feet = FEET }))
