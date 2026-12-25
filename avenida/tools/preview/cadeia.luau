--[[
	A cadeia (Shared/JailLook, JailActs e JailRules) em números, para o cadeia.py montar as fotos e o filme de estudo fora do Roblox: as mesmas contas
	do jogo, no boneco R15 padrão (boneco_r15.json).
	  lune run avenida/tools/preview/cadeia entrada.json saida.json     (rode da pasta do repositório)
	entrada: { made = { nomes que já têm FBX }, scene = "Enter", "Dig", "Saw", "Key", "OutDig", "OutSaw", "OutKey" ou "Fail", times = { ... }, aspect,
	  spoon = 1 a 4, escapes = as fugas da pessoa (os risquinhos), less?, low?, seed?, easy?, taps? = { { At, Down } } ou nil = joga sozinho }
	saída: { rows = por instante, no quadro da cela: parts, models, shafts, lights, cam, fov, body, play; beats, length, sounds; board, marks }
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
local JailActs, JailLook, JailRules, Config = load("JailActs"), load("JailLook"), load("JailRules"), load("Config")
local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local made = {}
for _, name in ask.made or {} do
	made[name] = true
end
local SHAPE = { Ball = 0, Block = 1, Cylinder = 2 }

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end

type Row = { parts: { any }, models: { any }, shafts: { any }, lights: { any }, [string]: any }

local function put(row: Row, shape: string, cf: any, size: any, color: number, material: string?, alpha: number?, shadow: boolean?)
	local line = { SHAPE[shape] :: any }
	table.move(nums(cf), 1, 12, 2, line)
	table.move({ size.X, size.Y, size.Z, color, material or "SmoothPlastic", alpha or 0, if shadow and material ~= "Neon" then 1 else 0 } :: { any }, 1, 7, 14, line)
	table.insert(row.parts, line)
end

local function model(row: Row, name: string, at: any, moves: { [string]: any }?)
	if made[name] then
		local list = {}
		for label, cf in moves or {} do
			list[label] = nums(if cf == false then CFrame.new(0, -900, 0) else cf)
		end
		table.insert(row.models, { name = name, at = nums(at), scale = 1, moves = list })
		return
	end
	for _, p in JailLook.Get(name) or {} do
		local move = moves and moves[p.Label]
		if move ~= false then
			local piece = CFrame.new(p.At[1], p.At[2], p.At[3]) * CFrame.Angles(math.rad(p.Turn[1]), math.rad(p.Turn[2]), math.rad(p.Turn[3]))
			put(row, p.Shape, at * (move or CFrame.new()) * piece, Vector3.new(p.Size[1], p.Size[2], p.Size[3]), p.Color, p.Material, 0, true)
		end
	end
end

local boneco = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local joints = {}
for name, j in boneco.joints do
	joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
end
local RIG = { Stand = boneco.hip + 1, Scale = 1, Joints = joints }

local seconds = JailRules.Time(ask.escapes or 0)
local kind = string.gsub(ask.scene, "^Out", "")
local round, taps = nil :: any, ask.taps or {}
if table.find(Config.Jail.Kinds, kind) then
	round = JailRules.New(kind, ask.seed or 7, ask.easy, seconds)
	if not ask.taps then -- joga sozinho: um toque bom de cada vez, com um erro no meio (ask.slip)
		taps = {}
		if kind == "Dig" then
			for i = 1, 8 do
				local s = JailRules.Play(round, taps, 1e3)
				local ring = JailRules.Play(round, taps, if #taps > 0 then taps[#taps].At + 0.3 else 0).Ring
				if s.Won or not ring then
					break
				end
				table.insert(taps, { At = if i == ask.slip then ring.To - 0.5 else ring.To + 0.02, Down = true })
			end
		elseif kind == "Saw" then
			for i = 1, 60 do
				table.insert(taps, { At = i * (ask.pace or 0.26), Down = true })
			end
		else
			table.insert(taps, { At = 0.1, Down = true })
			for i, w in round.Wakes do
				if i ~= ask.slip then
					table.insert(taps, { At = w.Ear + 0.3, Down = false })
				else
					table.insert(taps, { At = w.Shut - 0.02, Down = false })
				end
				table.insert(taps, { At = w.Shut + 0.05, Down = true })
			end
		end
	end
end

local rows = {}
for _, t in ask.times do
	local opts = { Rig = RIG, Aspect = ask.aspect or 16 / 9, Less = ask.less, Low = ask.low, Spoon = ask.spoon or 1, Seconds = seconds, From = ask.from, Set = round and round.Set }
	local play = nil
	if round and not JailActs.Length[ask.scene] then
		play = JailRules.Play(round, taps, t)
		opts.Play = play
		for _, w in round.Wakes or {} do
			if t >= w.Ear and t < w.Shut then
				opts.EarAge, opts.OpenAge = t - w.Ear, t - w.Open
			end
		end
	end
	local s = JailActs.At(ask.scene, t, opts)
	local row: Row = { parts = {}, models = {}, shafts = {}, lights = {}, t = t, play = play }
	model(row, "Cela", CFrame.new(), s.Cell)
	model(row, "SargentoBigode", s.Dog, s.DogMoves)
	for _, tool in s.Tools do
		model(row, tool.Name, tool.At)
	end
	for _, m in JailActs.Chalk(ask.escapes or 0) do
		put(row, "Block", m.At, m.Size, 0xF4F1E6, nil, 0, false)
	end
	for _, p in s.Draw.Parts do
		put(row, p.Shape, p.At, p.Size, p.Color, p.Material, p.Alpha, false)
	end
	for _, b in s.Draw.Shafts do
		local a, z = b[1], b[2]
		table.insert(row.shafts, { a.X, a.Y, a.Z, z.X, z.Y, z.Z, b[3], b[4], b[5], b[6], b[7] })
	end
	for _, l in s.Draw.Lamps do
		table.insert(row.lights, { l[1].X, l[1].Y, l[1].Z, l[2], l[3], l[4] })
	end
	if s.Body and ask.body ~= false then
		local body = { HumanoidRootPart = s.Body.Root }
		local left = table.clone(joints)
		while next(left) do
			for name, j in left do
				if body[j.From] then
					body[j.To] = body[j.From] * j.C0 * (s.Body.Joints[name] or CFrame.new()) * j.C1:Inverse()
					left[name] = nil
					break
				end
			end
		end
		row.body = {}
		for name, cf in body do
			row.body[name] = nums(cf)
		end
		row.miss = s.Body.Miss
	end
	row.cam, row.fov = nums(s.Camera), s.Fov
	table.insert(rows, row)
end
local _, now, left, coming = JailRules.Spoon(ask.escapes or 0)
fs.writeFile(process.args[2], serde.encode("json", {
	rows = rows, beats = JailActs.Beats[ask.scene], length = JailActs.Length[ask.scene] or seconds, sounds = JailActs.Sounds, board = JailLook.Board, marks = JailLook.Marks,
	light = JailActs.Light, spoon = { 0, now, left or 0, coming or 0 }, left = left, seconds = seconds,
}))
