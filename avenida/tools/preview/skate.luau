--[[
	O skate em números, para o skate.py montar as fotos e o filme de estudo fora do Roblox. As contas são as do jogo: Shared/SkateRules (o andar novo) e
	Shared/BodyClips (a pose de antes, com o tombo do BodyAnim).
	  lune run avenida/tools/preview/skate entrada.json saida.json     (rode da pasta do repositório)
	entrada: { rides = { { style, seed?, mount?, dt, every, input = { { speed, turn, rise, ground (0 ou 1), height, carry (0 ou 1) } } } },
	           poses? = { { move, t, lean? } } = um movimento sozinho, old? = { { clip, t, lean } } = a pose de antes }
	saída:   { rides = { { frames = { { parts = { peça = 12 números }, wheels, deck, miss, state } }, events = { { passo, nome, força } } } }, poses, old, ground }
	(peças e prancha vistas da raiz do boneco; wheels e deck = o que multiplica o lugar de sempre)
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
		local parent = setmetatable({}, {
			__index = function(_, k: string)
				return k
			end,
		})
		local env = setmetatable({ CFrame = roblox.CFrame, Vector3 = roblox.Vector3, script = { Parent = parent }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile(SHARED .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local BodyClips, SkateRules, Config = load("BodyClips"), load("SkateRules"), load("Config")
local body = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local links = {}
for name, j in body.joints do
	links[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]) }
end
local SOLE = 0.262 -- do tornozelo à sola
local GROUND = -(body.hip + 1 + 1) -- o chão com o skate montado: a raiz sobe um stud (Escape.mount)
local rig = SkateRules.Rig(links, SkateRules.Board(Vector3.new(0, GROUND, 0), Vector3.new(1.32, 0.5, 4.6), 0.74), SOLE)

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

local function shot(rider: any): any
	local pose = SkateRules.Solve(rig, rider)
	return { parts = parts(pose.Joints), wheels = nums(pose.Wheels), deck = nums(pose.Deck), miss = pose.Miss }
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local rides, poses, old = {}, {}, {}
for i, one in ask.rides or {} do
	local rider = SkateRules.New(one.seed)
	if one.mount then
		SkateRules.Mount(rider)
	end
	local frames, events = {}, {}
	for k, row in one.input do
		local input = { Speed = row[1], Turn = row[2], Rise = row[3], Ground = row[4] > 0, Height = row[5], Carry = row[6] > 0 }
		SkateRules.Step(rider, input, one.dt, one.style, Config.FX.Escape.Skate)
		for name, v in rider.Events do
			table.insert(events, { k, name, if type(v) == "number" then v else 1 })
		end
		if (k - 1) % one.every == 0 then
			local frame = shot(rider)
			frame.state = if rider.on then "On" elseif rider.air then "Air" elseif rider.land then "Land" elseif rider.brake then "Brake" elseif rider.kick then "Kick"
				elseif rider.push then "Push" elseif rider.moving then "Glide" else "Idle"
			table.insert(frames, frame)
		end
	end
	rides[i] = { frames = frames, events = events }
end
for i, one in ask.poses or {} do
	poses[i] = shot(SkateRules.Pose(one.move, one.t, one.lean))
end
for i, one in ask.old or {} do
	local clip = BodyClips.Get(one.clip)
	local joints = {}
	for joint, v in BodyClips.Sample(clip, if clip.Looped then one.t % clip.Length else math.min(one.t, clip.Length)) do
		joints[joint] = CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
	end
	joints.Root = CFrame.new(0, -2.2, 0) * CFrame.Angles(0, 0, one.lean or 0) * CFrame.new(0, 2.2, 0) * (joints.Root or CFrame.new())
	old[i] = { parts = parts(joints), wheels = nums(CFrame.new()), deck = nums(CFrame.new()), miss = 0 }
end
fs.writeFile(process.args[2], serde.encode("json", { rides = rides, poses = poses, old = old, ground = GROUND, styles = Config.Store.Skates.Styles }))
