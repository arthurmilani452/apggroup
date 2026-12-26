--[[
	Os guardas da casa (Shared/DogMoves, DogBox, DogChange, TossActs) em números, para o guardas.py montar as fotos e os filmes de estudo fora do Roblox: as mesmas
	contas do jogo.
	  lune run avenida/tools/preview/guardas entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { dog = nível, state, t, clock?, phase?, left?, mix? = { state, t, w } }, { box = nível, t }, { change = { de, para }, t },
	           { after = { de, para }, t, last, turn }, { toss = t }, { inside = t, fallen, guard, tall },
	           { keeper = "CasaZe", act = "Idle" | "Wake" | "Dust", t } ]
	saída, na mesma ordem: dog -> { moves = { [rótulo] = CFrame }, mouth, crown }; box -> { caixa?, scale, dog? = { at, moves, mouth }, cam };
	  after (o novo em casa, depois de transformado, e a câmera dando uma volta de `turn` graus nele em `last` segundos) -> { cam, new };
	  change -> { cam, tint, old?, new? = { at, scale, moves }, biscuit?, glow? = { at, size, alpha }, ring? = { size, alpha },
	    sparks = { { at, size, alpha, color?, matte?, extra? } } };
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

local DogLook, DogMoves, DogBox, DogChange = load("DogLook"), load("DogMoves"), load("DogBox"), load("DogChange")
local TossActs, KeeperActs, Config = load("TossActs"), load("KeeperActs"), load("Config")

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
	elseif ask.change then
		local from, to = ask.change[1], ask.change[2]
		local r = DogChange.At(from, to, ask.t)
		row = { cam = cam(DogChange.Cam(from, to, ask.t)), tint = DogLook.Rigs[to].Tint, biscuit = if r.Biscuit then nums(r.Biscuit) else nil }
		row.ring = if r.Ring then { size = r.Ring.Size, alpha = r.Ring.Alpha } else nil
		row.glow = if r.Glow then { at = vec(r.Glow.At), size = r.Glow.Size, alpha = r.Glow.Alpha } else nil
		row.sparks = {}
		for _, s in r.Sparks do
			table.insert(row.sparks, { at = vec(s.At), size = s.Size, alpha = s.Alpha, color = s.Color, matte = s.Matte, extra = s.Extra })
		end
		for name, one in { old = { from, r.Old }, new = { to, r.New } } do
			if one[2] then
				row[name] = drawn(one[1], one[2].Pose)
				row[name].at, row[name].scale = nums(one[2].At), one[2].Scale
			end
		end
	elseif ask.after then
		local from, to = ask.after[1], ask.after[2]
		local function ease(x: number): number
			local k = math.clamp(x, 0, 1)
			return k * k * (3 - 2 * k)
		end
		local last = DogChange.At(from, to, DogChange.Length).New
		row = { new = drawn(to, DogMoves.Mix(last.Pose, DogMoves.Pose(to, "home", ask.t, { Clock = ask.t }), ease(ask.t / 0.5))) }
		row.new.at, row.new.scale = nums(last.At), 1
		local eye, look, lens = DogChange.Cam(from, to, DogChange.Length)
		local k = ease(ask.t / ask.last)
		row.cam = cam(look + roblox.CFrame.Angles(0, math.rad(ask.turn * k), 0) * (eye - look) + roblox.Vector3.new(0, 1.1 * k, 0), look, lens) -- e sobe um pouco
	elseif ask.beats then
		row = { beats = DogChange.Beats, length = DogChange.Length, voice = Config.HomeGuards.Dog.Show.Voice }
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
