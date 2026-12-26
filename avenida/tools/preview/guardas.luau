--[[
	Os guardas da casa (Shared/DogMoves, DogBox, TossActs) em números, para o guardas.py montar as fotos e os filmes de estudo fora do Roblox: as mesmas
	contas do jogo.
	  lune run avenida/tools/preview/guardas entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { dog = nível, state, t, clock?, phase?, left?, mix? = { state, t, w } }, { box = nível, t }, { toss = t }, { inside = t, fallen, guard, tall },
	           { keeper = "CasaZe", act = "Idle" | "Wake" | "Dust", t } ]
	saída, na mesma ordem: dog -> { moves = { [rótulo] = CFrame }, mouth, crown }; box -> { caixa?, scale, dog? = { at, moves, mouth }, cam };
	  toss -> { at, pose, weight, cam }; inside -> { cam }; keeper -> { pose, look = a ficha do Config.GuardLook.Kinds, gear = { { name, part, offset, rot, both } } }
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

local DogMoves, DogBox, TossActs, KeeperActs, Config = load("DogMoves"), load("DogBox"), load("TossActs"), load("KeeperActs"), load("Config")

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end
local function vec(v: any): { number }
	return { v.X, v.Y, v.Z }
end
local function cam(eye: any, look: any, lens: number): { number }
	return { eye.X, eye.Y, eye.Z, look.X, look.Y, look.Z, lens }
end
local function drawn(level: number, pose: any): any
	local frames = DogMoves.Frames(level, pose)
	local moves = {}
	for label, cf in frames do
		moves[label] = nums(cf)
	end
	return { moves = moves, mouth = nums(DogMoves.Mouth(level, frames)), crown = vec(DogMoves.Crown(level, frames)) }
end

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local row: any = nil
	if ask.dog then
		local pose = DogMoves.Pose(ask.dog, ask.state, ask.t, { Clock = ask.clock, Phase = ask.phase, Left = ask.left })
		if ask.mix then
			pose = DogMoves.Mix(pose, DogMoves.Pose(ask.dog, ask.mix.state, ask.mix.t, { Clock = ask.clock, Phase = ask.phase, Left = ask.left }), ask.mix.w)
		end
		row = drawn(ask.dog, pose)
	elseif ask.box then
		local r = DogBox.At(ask.box, ask.t)
		row = { scale = r.Scale, cam = cam(DogBox.Cam(ask.box, ask.t)) }
		if r.Caixa then
			row.caixa = { Caixa = nums(r.Caixa), TampaE = nums(r.TampaE), TampaD = nums(r.TampaD) }
		end
		if r.Dog then
			row.dog = drawn(ask.box, r.Dog.Pose)
			row.dog.at = nums(r.Dog.At)
		end
	elseif ask.toss then
		local at, pose, weight = TossActs.Body(ask.toss)
		local S = Config.Home.Scene
		local shut = TossActs.Beats.Slam - S.Shut
		row = {
			at = nums(at), pose = pose, weight = weight, cam = cam(TossActs.Cam(ask.toss)),
			door = math.clamp(ask.toss / 0.065, 0, 1) * (1 - math.clamp((ask.toss - shut) / S.Shut, 0, 1) ^ 2), swing = Config.Invasion.DoorSwing, plane = S.Light.Plane, -- como o DoorFX.Pass
		}
	elseif ask.keeper then
		local look = Config.GuardLook.Kinds[ask.keeper]
		local gear = {}
		for _, name in look.Gear do
			local g = Config.GuardLook.Gear[name]
			table.insert(gear, { name = name, part = g.Part, offset = g.Offset, rot = g.Rot, both = g.Both, base = Config.GuardLook.R15[g.Part] })
		end
		local pose = KeeperActs[ask.act](if ask.act == "Dust" then ask.t else ask.keeper, ask.t)
		-- Loom: os primeiros instantes são do golpe; no estudo, o braço ainda descendo
		row = { pose = pose, look = look, gear = gear }
	else
		local f, g = ask.fallen, ask.guard
		row = { cam = cam(TossActs.Inside(ask.inside, roblox.Vector3.new(f[1], f[2], f[3]), roblox.Vector3.new(g[1], g[2], g[3]), ask.tall)) }
	end
	table.insert(out, row)
end
fs.writeFile(process.args[2], serde.encode("json", out))
