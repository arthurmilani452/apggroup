--[[
	O malote nas costas em números, para o malote.py montar as fotos e o filme de estudo fora do Roblox: as contas do jogo (Shared/BagRules) no
	boneco R15 padrão (boneco_r15.json), com uma corrida desenhada aqui (no jogo é a animação de correr do Roblox).
	  lune run avenida/tools/preview/malote entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { amount, item? = { x, y, z, mx, my, mz } (o tamanho do item nas costas e o meio dele visto da origem do modelo), old? = o jeito de antes,
	low? = "menos movimento", times = { ... }, path = { { t, x, y, z, giro em graus, corre (0 a 1) }, ... }, air? = { de, até, altura }, hitch? = { t, ... },
	notes? = true, fire? = o degrau da mão quente } ]
	saída:   por pedido, por instante: as peças do corpo, a raiz, o saco (o quadro do modelo e a escala), a corda, as notas no ar e o quanto ele balançou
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
local BagRules = load("BagRules")
local HotFire = load("HotFire")
local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local joints = {}
for name, j in rig.joints do
	joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
end
local size = rig.parts.UpperTorso
local TORSO = Vector3.new(size[1], size[2], size[3])

local function deg(x: number, y: number, z: number): any
	return CFrame.Angles(math.rad(x), math.rad(y), math.rad(z))
end

-- a corrida (go = 1) e o parado (go = 0), por cima um do outro
local function gait(phase: number, go: number): { [string]: any }
	local s, c = math.sin(phase), math.cos(phase)
	local g = go
	return {
		Root = CFrame.new(0, 0.12 * math.abs(c) * g, 0) * deg(-8 * g, 0, 0),
		Waist = deg(-6 * g, 10 * s * g, 0),
		Neck = deg(10 * g, -8 * s * g, 0),
		RightHip = deg((18 + 52 * s) * g, 0, 0),
		RightKnee = deg(-(24 + 66 * math.max(0, -s) + 20 * math.max(0, c)) * g, 0, 0),
		LeftHip = deg((18 - 52 * s) * g, 0, 0),
		LeftKnee = deg(-(24 + 66 * math.max(0, s) + 20 * math.max(0, -c)) * g, 0, 0),
		RightShoulder = deg(-58 * s * g + 4 * (1 - g), 0, 8),
		RightElbow = deg(84 * g + 10 * (1 - g), 0, 0),
		LeftShoulder = deg(58 * s * g + 4 * (1 - g), 0, -8),
		LeftElbow = deg(84 * g + 10 * (1 - g), 0, 0),
	}
end

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end

local function solve(root: any, pose: { [string]: any }): { [string]: any }
	local out = { HumanoidRootPart = root }
	local left = table.clone(joints)
	while next(left) do
		local moved = false
		for name, j in left do
			local base = out[j.From]
			if base then
				out[j.To] = base * j.C0 * (pose[name] or CFrame.new()) * j.C1:Inverse()
				left[name] = nil
				moved = true
				break
			end
		end
		assert(moved, "junta solta no boneco_r15.json")
	end
	return out
end

-- o caminho: de quadro a quadro em linha reta (com a curva suave quando pedem)
local function along(path: any, t: number): (any, number, number)
	local a, b = path[1], path[#path]
	for i = 1, #path - 1 do
		if t >= path[i][1] and t <= path[i + 1][1] then
			a, b = path[i], path[i + 1]
			break
		end
	end
	if t <= path[1][1] then
		b = a
	elseif t >= path[#path][1] then
		a = b
	end
	local u = if b[1] > a[1] then (t - a[1]) / (b[1] - a[1]) else 0
	local function m(k: number): number
		return a[k] + (b[k] - a[k]) * u
	end
	return CFrame.new(m(2), m(3), m(4)) * CFrame.Angles(0, math.rad(m(5)), 0), m(6), u
end

local OLD = { Waist = { -20, 0, 0 }, Neck = { 15, 0, 0 }, RightShoulder = { 24, 0, 5 }, RightElbow = { 129, 0, 0 }, LeftShoulder = { 24, 0, -5 }, LeftElbow = { 129, 0, 0 }, RightWrist = { -8, 0, 0 }, LeftWrist = { -8, 0, 0 } }

-- os pedaços da corda, no mundo: { de, até } de cada um, como o BagLife põe
local function cords(torso: any, seat: any, bag: any): any
	local list = {}
	local function add(frame: any, a: any, b: any)
		local p, q = frame * a, frame * b
		table.insert(list, { p.X, p.Y, p.Z, q.X, q.Y, q.Z })
	end
	-- um nó: o 7º número é o tamanho dele, em grossuras da corda
	local function knot(frame: any, at: any, size: number)
		local p = frame * at
		table.insert(list, { p.X, p.Y, p.Z, p.X, p.Y, p.Z, size })
	end
	for _, side in if seat.Kind == "Item" then { 1, -1 } else { 1 } do
		local p = BagRules.Cord(seat, side)
		local way = (p[2] - p[1]).Unit
		add(torso, p[1] - way * BagRules.Tail, p[2])
		add(torso, p[2], p[3])
		knot(torso, p[1] - way * BagRules.Tail, 1.6)
		if seat.Kind == "Item" then
			local top, tie = BagRules.Tie(seat, side)
			add(torso * bag, top, tie)
			knot(torso * bag, tie, 1.7)
		else
			add(torso * bag, Vector3.zero, Vector3.new(0, -0.3 * seat.Size, 0))
		end
	end
	return list
end

local function notesAt(flying: any, t: number): any
	local list = {}
	for _, note in flying do
		local age = t - note.start
		if age < BagRules.NoteLife then
			local at, turn, fade = BagRules.Note(note.seed, age)
			local row = nums(note.from * CFrame.new(at) * turn)
			row[13] = fade
			table.insert(list, row)
		end
	end
	return list
end

-- o fogo da mão quente, no mundo: o pé de cada chama e a altura dela, como o HotBag põe
local function fireAt(step: number, joint: any, seat: any, t: number, pace: number): any
	local list = {}
	for i, flame in HotFire.Flames(step, seat.Size * seat.Tall, seat.Kind == "Item") do
		local row = nums(joint * flame.At * HotFire.Sway(i, t, 0, pace))
		row[13] = flame.Tall
		table.insert(list, row)
	end
	return list
end

local function run(ask: any): any
	local rows = {}
	local w = BagRules.Weight(ask.amount)
	local seat = if ask.item then BagRules.Item(TORSO, Vector3.new(ask.item[1], ask.item[2], ask.item[3]), w, Vector3.new(ask.item[4], ask.item[5], ask.item[6])) else BagRules.Sack(TORSO, w)
	-- a origem do modelo do Blender vista do pivô do jogo (o meio da caixa)
	local origin = if ask.item then CFrame.new() else CFrame.new(0, -0.073 * seat.Size, 0)
	local flying, ran, nextNote, seeds = {}, 0, 0, 1
	local swing = BagRules.New()
	local dt, phase, last = 1 / 60, 0, nil :: any
	local next_, times = 1, ask.times
	local t = ask.path[1][1]
	local hitch = -9
	while next_ <= #times do
		local ground, go = along(ask.path, t)
		local lift, air = 0, false
		if ask.air and t > ask.air[1] and t < ask.air[2] then
			local u = (t - ask.air[1]) / (ask.air[2] - ask.air[1])
			lift, air = 4 * ask.air[3] * u * (1 - u), true
		end
		local root = ground * CFrame.new(0, rig.hip + 1 + lift, 0)
		local speed = if last then (root.Position - last.Position).Magnitude / dt else 0
		phase += (if air then 0.25 else 1) * math.min(speed, 24) * dt * 0.62
		last = root
		local pose = gait(phase, go)
		local stride = math.sin(phase) * go
		if air then
			pose.RightHip, pose.LeftHip, pose.RightKnee, pose.LeftKnee = deg(38, 0, 0), deg(-6, 0, 0), deg(-66, 0, 0), deg(-24, 0, 0)
		end
		for _, at in ask.hitch or {} do
			if t >= at and t - dt < at then
				hitch = t
			end
		end
		local sink, up = BagRules.Hitch(t - hitch)
		if t - hitch >= BagRules.HitchAt and t - hitch - dt < BagRules.HitchAt then
			swing.v += Vector3.new(0, BagRules.HitchKick[seat.Kind] * seat.Reach, 0)
		end
		BagRules.Step(swing, seat, root, dt, { Air = air, Stride = stride, Still = ask.low })
		local bag, swung = nil :: any, nil :: any
		if ask.old then
			for name, v in OLD do
				pose[name] = deg(v[1], v[2], v[3])
			end
		else
			local look = BagRules.Body(seat, swing, stride, sink * 0.12)
			local transform, pull = BagRules.Transform(seat, swing)
			pull += up * 0.08
			pose.Waist = CFrame.Angles(look.Waist[1], look.Waist[2], look.Waist[3])
			pose.Neck = CFrame.Angles(look.Neck[1], look.Neck[2], look.Neck[3])
			local arms, share = BagRules.Arms(joints, seat, look, pull)
			for name, cf in arms do
				pose[name] = (pose[name] or CFrame.new()):Lerp(cf, share[name] or 1)
			end
			pose.Root *= CFrame.new(0, -look.Sink, 0)
			for _, side in { "Right", "Left" } do
				pose[side .. "Hip"] *= CFrame.Angles(look.Hip, 0, 0)
				pose[side .. "Knee"] = (pose[side .. "Knee"] or CFrame.new()) * CFrame.Angles(-2 * look.Hip, 0, 0)
				pose[side .. "Ankle"] = CFrame.Angles(look.Hip, 0, 0)
			end
			bag = seat.C0 * transform
			-- as notas que escapam, na mesma conta do BagLife
			ran = if swing.pace > 8 then ran + dt else math.max(0, ran - 3 * dt)
			if ask.notes and ran > BagRules.NoteEvery[1] and t >= nextNote then
				nextNote = t + BagRules.NoteEvery[2] + (BagRules.NoteEvery[3] - BagRules.NoteEvery[2]) * w
				seeds += 7
				local mouth = root * CFrame.new(0, 0.4, 0) * bag * seat.Model * CFrame.new(0, BagRules.Mouth * seat.Size, 0)
				local _, yaw = root:ToEulerAnglesYXZ()
				table.insert(flying, { from = CFrame.new(mouth.Position) * CFrame.Angles(0, yaw, 0), start = t, seed = seeds })
			end
			swung = BagRules.Offset(seat, swing)
		end
		if t + dt / 2 >= times[next_] then
			local parts = solve(root, pose)
			local list = {}
			for name, cf in parts do
				list[name] = nums(cf)
			end
			local model
			if ask.old then
				model = parts.UpperTorso * CFrame.new(0, 0, 1)
			else
				model = parts.UpperTorso * bag * seat.Model * origin
			end
			local palm = parts.RightHand
			table.insert(rows, {
				t = t, parts = list, bag = nums(model), scale = if ask.old then 1 else seat.Size, root = nums(root), stand = rig.hip + 1, yaw = math.deg(select(2, root:ToEulerAnglesYXZ())), air = air, stride = stride, speed = speed,
				swung = if swung then { swung.X, swung.Y, swung.Z } else nil, weight = w,
				grip = if bag then (parts.UpperTorso:PointToObjectSpace(palm.Position) - BagRules.Cord(seat, 1)[1]).Magnitude else nil,
				cords = if bag then cords(parts.UpperTorso, seat, bag) else nil,
				notes = notesAt(flying, t),
				fire = if ask.fire and bag then fireAt(ask.fire, parts.UpperTorso * bag, seat, t, speed) else nil,
			})
			next_ += 1
		end
		t += dt
	end
	return rows
end

local out = {}
for i, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	out[i] = run(ask)
end
fs.writeFile(process.args[2], serde.encode("json", out))
