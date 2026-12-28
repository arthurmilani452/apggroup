--[[
	Os veículos da corrida em números, para o veiculos.py montar as fotos e o filme de estudo fora do Roblox. As contas são as do jogo: Shared/RideMoves.
	  lune run avenida/tools/preview/veiculos entrada.json saida.json     (rode da pasta do repositório)
	entrada: { rides = { { id, seed?, mount?, dt, every, input = { { speed, turn, rise, ground (0 ou 1), height } } } }, scene? = { dt, aspect } }
	saída:   { rides = { { frames = { { parts = { peça do corpo = 12 números, vista da raiz }, moves = { rótulo = 12 números, no quadro do modelo }, base, miss, go, fast, jet? } },
	           events = { { passo, nome, força } }, mouth? = { at, on } (o bico do jato e a peça dele) } }, feet, jet = Config.FX.Rides.Jet,
	           sound = { events, loops, hush (os nomes do Config.FX.Rides), volume, loop },
	           scene? = { mount, land, burst, back, frames = { { eye = { olho, alvo e lente }, parts, crate? = { at, scale, moves }, ride?, size, bits } } } }
	A cena é a de quem abriu um veículo (Shared/RideCut), no quadro da pessoa: a origem no chão embaixo dela.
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
			WaitForChild = function(_, k: string)
				return k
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
			table.insert(frames, { parts = parts(pose.Joints), moves = moves, base = nums(home:Inverse() * pose.Base * home), miss = math.max(pose.Miss, pose.HandMiss), go = rider.Go, fast = rider.Fast, jet = rider.own.jet })
		end
	end
	local mouth = (load("RideMovesKit").Shape(one.id) :: any).Points.Jato
	rides[i] = { frames = frames, events = events, mouth = if mouth then { at = mouth.At, on = mouth.On } else nil }
end

-- a caixa que cai do céu, o veículo que pula dela, o susto da pessoa, a palha e a câmera
local function scene(one: any): any
	local Cut, Clips, Bits, Opening, Vector3 = load("RideCut"), load("BodyClips"), load("RaceCut"), load("OpeningRules"), roblox.Vector3
	local S, SCENE = Config.FX.Rides.Scene, Config.Rides.Scene
	local clip = Cut.Clip(S, SCENE.Mount)
	local frames = {}
	for k = 0, math.floor(SCENE.Time / one.dt + 0.5) do
		local at = k * one.dt
		local eye, look, lens = Cut.Eye(at, S)
		local joints = {}
		for name, v in Clips.Sample(clip, math.min(at, SCENE.Mount), {}) do
			joints[name] = CFrame.Angles(v[1], v[2], v[3])
			if name == "Root" then
				joints[name] = CFrame.new(v[4], v[5], v[6]) * joints[name]
			end
		end
		local row = { eye = { eye.X, eye.Y, eye.Z, look.X, look.Y, look.Z, Opening.Fov(lens, one.aspect) }, parts = parts(joints), bits = {} } :: any
		local c = Cut.Crate(at, S)
		local moves = {}
		for label, cf in c.Moves do
			if c.Up or not table.find({ "Tampa", "Sol", "Mico" }, label) then
				moves[label] = nums(cf)
			end
		end
		if moves.Sol then -- o pano fechado: esticado a partir de onde ele fica pendurado
			local hang, by = c.Moves.Sol * CFrame.new(Cut.Top), Vector3.new(c.Sun, 1 + math.max(0, 1 - c.Sun) * 0.8, c.Sun)
			local v = nums(hang)
			for r = 0, 2 do
				v[4 + r * 3], v[5 + r * 3], v[6 + r * 3] = v[4 + r * 3] * by.X, v[5 + r * 3] * by.Y, v[6 + r * 3] * by.Z
				v[1 + r] -= v[4 + r * 3] * Cut.Top.X + v[5 + r * 3] * Cut.Top.Y + v[6 + r * 3] * Cut.Top.Z
			end
			moves.Sol = v
		end
		row.crate = { at = nums(c.At), scale = { c.Fat, c.Tall, c.Fat }, moves = moves, up = c.Up }
		local ride, size = Cut.Ride(at, S)
		row.ride, row.size = if ride then nums(ride) else nil, size
		for i = 1, if at > S.Burst then S.Bits.Count else 0 do
			local out, y, _, a, b = Bits.Bit(i, at - S.Burst, S.Bits)
			local way = i * 2.39996
			table.insert(row.bits, { S.Bits.Colors[(i - 1) % #S.Bits.Colors + 1], nums(CFrame.new(math.cos(way) * out, math.max(0.06, 3 + y), S.Back + math.sin(way) * out) * CFrame.Angles(a, b, 0)) })
		end
		frames[k + 1] = row
	end
	return { mount = SCENE.Mount, land = S.Land, burst = S.Burst, out = S.Out, back = S.Back, slide = S.Slide, bit = S.Bits.Size, frames = frames }
end

local X = Config.FX.Rides
fs.writeFile(process.args[2], serde.encode("json", {
	rides = rides, feet = FEET, jet = X.Jet, scene = if ask.scene then scene(ask.scene) else nil,
	sound = { events = X.Sounds, loops = X.Loops, hush = X.Hush, volume = Config.Sounds.Volume, loop = Config.Sounds.LoopVolume },
}))
