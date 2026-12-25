--[[
	A bancada do Zé Gazua e as cenas de abrir mala (Shared/MalaPose, MalaLook, MalaActs) em números, para o mala.py montar as fotos e o filme de estudo
	fora do Roblox: as mesmas contas do jogo, no boneco R15 padrão (boneco_r15.json).
	  lune run avenida/tools/preview/mala entrada.json saida.json     (rode da pasta do repositório)
	entrada: { made = { nomes que já têm FBX }, malas = { { Slot, Kind, Ready = true?, Left? = segundos que faltam } }, found = { ids }, times = { ... } } e
	  a bancada:  { clock = o relógio do primeiro instante, look? = { x, z } }     job? = força o serviço ("Ouvir", "Cochilo"...)
	  a cena:     { kind, slot, find? = id do achado, aspect, home = { x, y, z, giro } (frame da cena), less? = menos movimento, low? = gráficos leves }
	saída: { rows = por instante, tudo no frame da bancada: parts, models, shafts, lights, dim, cam?, fov?, body?; beats, length, sounds;
	  sign, board = onde ficam os escritos do letreiro e da placa; count = { Key = texto do Strings } ou { Text, Kind } da placa }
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
local MalaPose, MalaLook, MalaRules = load("MalaPose"), load("MalaLook"), load("MalaRules")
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

local function turned(t: { number }): any
	return CFrame.Angles(math.rad(t[1]), math.rad(t[2]), math.rad(t[3]))
end

local DARK = 0x1B2145 -- a cor do vulto (a do MalaBench)
-- o modelo inteiro naquele lugar: o do Blender, ou as peças do MalaLook; moves = o quanto cada rótulo saiu do lugar (false = sumiu)
local function model(row: Row, name: string, at: any, moves: { [string]: any }?, scale: number?, gold: boolean?, dark: boolean?)
	local k = scale or 1
	if made[name] then
		local list, gone = {}, {}
		for label, cf in moves or {} do
			if cf == false then
				gone[label] = 1
				list[label] = nums(CFrame.new(0, -900, 0))
			else
				list[label] = nums(cf)
			end
		end
		table.insert(row.models, { name = name, at = nums(at), scale = k, moves = list, gold = gold, dark = dark })
		return
	end
	for _, p in MalaLook.Get(name) or {} do
		local move = moves and moves[p.Label]
		if move ~= false then
			local piece = CFrame.new(p.At[1] * k, p.At[2] * k, p.At[3] * k) * turned(p.Turn)
			local shift = if move then CFrame.new(move.Position * k) * move.Rotation else CFrame.new()
			put(row, p.Shape, at * shift * piece, Vector3.new(p.Size[1], p.Size[2], p.Size[3]) * k, if dark then DARK else p.Color, if dark then nil else p.Material, if p.Material == "Glass" and not dark then 0.35 else 0, true)
		end
	end
end

-- uma mala, e o vulto do achado na janela da do amanhã (find; some quando a tranca sai)
local function case(row: Row, kind: string, at: any, moves: { [string]: any }?, find: string?, scale: number?)
	local k = scale or 1
	model(row, "Mala" .. kind, at, moves, k)
	if kind == "Amanha" and find and not (moves and moves.Cadeado1 ~= nil) then
		local spot, small = MalaPose.Shade(MalaPose.Box(MalaLook, ask.boxes, "Achado" .. find))
		model(row, "Achado" .. find, at * CFrame.new(spot.Position * k), nil, small * k, nil, true)
	end
end

local function extras(row: Row, base: any, list: { any })
	for _, e in list do
		put(row, e.Shape, base * e.At, e.Size, e.Color, e.Material, e.Alpha, (e.Alpha or 0) < 0.2)
	end
end

local function keeper(row: Row, pose: any, tool: string?)
	local ze = MalaPose.Frames(pose, tool)
	model(row, "ZeGazua", ze.At, ze.Moves)
	if ze.Tool and tool then
		model(row, tool, ze.Tool)
	end
	extras(row, CFrame.new(), ze.Extra)
	return ze
end

-- o que fica parado: a bancada e os achados já pendurados (o meio da caixa de cada um no gancho)
local function bench(row: Row, golden: boolean?)
	model(row, "MalaBancada", CFrame.new(), nil, 1, golden)
	for _, id in ask.found or {} do
		if id ~= ask.hide then
			local size, mid = MalaPose.Box(MalaLook, ask.boxes, "Achado" .. id)
			local k = math.min(1, 1.25 / math.max(size.X, size.Y, size.Z))
			model(row, "Achado" .. id, MalaPose.Hook(MalaRules.Hook[id]) * CFrame.new(-mid * k) * CFrame.new(0, 0, -size.Z * k / 2 - 0.05), nil, k)
		end
	end
end

local rows = {}
local out: any = { rows = rows, sign = MalaPose.Sign, board = MalaPose.Board, tag = MalaPose.Tag, slots = MalaPose.Slots, count = { Key = "MALA_SIGN_JOB" } }
do -- a placa, como no MalaBench: a mala que abre primeiro
	local state = { List = {}, Dry = 0, Given = 0, Found = {} }
	for _, m in ask.malas or {} do
		table.insert(state.List, { Slot = m.Slot, Kind = m.Kind, Ready = if m.Ready then 0 else m.Left })
	end
	local first = MalaRules.Next(state)
	if first then
		out.count = if first.Ready <= 0 then { Key = "MALA_DONE" } else { Text = MalaRules.Clock(first.Ready), Kind = first.Kind }
	end
end
if ask.kind then
	local MalaActs, RobPose = load("MalaActs"), load("RobPose")
	local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
	local joints = {}
	for name, j in rig.joints do
		joints[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
	end
	local prize = if ask.find then "Achado" .. ask.find else "MalaBolada"
	local size, mid = MalaPose.Box(MalaLook, ask.boxes, prize)
	local big = MalaActs.Big[ask.kind] / math.max(size.X, size.Y, size.Z)
	local RIG = { Stand = rig.hip + 1, Scale = 1, Joints = joints, Item = size * big }
	local home = CFrame.new(ask.home[1], ask.home[2], ask.home[3]) * CFrame.Angles(0, math.rad(ask.home[4]), 0)
	local C = MalaPose.Slot(2) -- a cena é sempre no lugar do meio
	local opts = { Slot = ask.slot, Rig = RIG, Home = home, Aspect = ask.aspect or 16 / 9, Less = ask.less, Low = ask.low, Prize = size * big }
	for _, t in ask.times do
		local s = MalaActs.At(ask.kind, t, opts)
		local row: Row = { parts = {}, models = {}, shafts = {}, lights = {}, t = t, dim = s.Dim, tint = s.Tint, glare = s.Glare }
		bench(row, ask.golden)
		for _, m in ask.malas or {} do
			if m.Slot ~= ask.slot then
				case(row, m.Kind, if m.Slot == 2 then C * s.Other else MalaPose.Slot(m.Slot), MalaPose.Still(m.Kind, false), m.Find)
			end
		end
		case(row, ask.kind, C * s.Case, s.Moves, ask.find)
		keeper(row, s.Ze, s.Tool)
		if s.Prize then
			model(row, prize, C * s.Prize * CFrame.new(-Vector3.new(mid.X, mid.Y - size.Y / 2, mid.Z) * big * s.PrizeScale), nil, big * s.PrizeScale)
		end
		for _, p in s.Draw.Parts do
			if p.Tool then -- a ferramenta que voou da pata do Zé
				model(row, p.Tool, C * p.At)
			else
				put(row, p.Shape, C * p.At, p.Size, p.Color, p.Material, p.Alpha, false)
			end
		end
		for _, b in s.Draw.Shafts do
			local a, z = C * b[1], C * b[2]
			table.insert(row.shafts, { a.X, a.Y, a.Z, z.X, z.Y, z.Z, b[3], b[4], b[5], b[6], b[7] })
		end
		for _, l in s.Draw.Lamps do
			local a = C * l[1]
			table.insert(row.lights, { a.X, a.Y, a.Z, l[2], l[3], l[4] })
		end
		if s.Body then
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
				row.body[name] = nums(C * cf)
			end
			row.miss = s.Body.Miss
		end
		row.cam, row.fov = nums(C * s.Camera), s.Fov
		table.insert(rows, row)
	end
	out.beats, out.length, out.sounds, out.grab = MalaActs.Beats[ask.kind], MalaActs.Length[ask.kind], MalaActs.Sounds, MalaActs.Grab[ask.kind]
else
	local waiting, ready = {}, {}
	for _, m in ask.malas or {} do
		if m.Slot > 0 then
			table.insert(if m.Ready then ready else waiting, m.Slot)
		end
	end
	for i, t in ask.times do
		local row: Row = { parts = {}, models = {}, shafts = {}, lights = {}, t = t }
		bench(row, ask.golden)
		for _, m in ask.malas or {} do
			if m.Slot > 0 then
				case(row, m.Kind, MalaPose.Slot(m.Slot), MalaPose.Still(m.Kind, m.Ready == true), m.Find)
				if m.Kind == "Amanha" then
					model(row, "MalaEtiqueta", CFrame.new(MalaPose.Slots[m.Slot], MalaPose.Tag[1], MalaPose.Tag[2]))
				end
			end
		end
		local clock = (ask.clock or 0) + t
		if ask.jobs then -- cada foto um serviço, do meio dele
			for n = 0, 400 do
				local name = MalaPose.Job(n, waiting, ready)
				if name == ask.jobs[i] then
					clock = n * MalaPose.Cycle + 0.9 + t
					break
				end
			end
		end
		local look = ask.look and { X = ask.look[1], Z = ask.look[2], W = 1, Since = ask.look[3] or 0.5 }
		local ze = keeper(row, MalaPose.Idle(clock, waiting, ready, look))
		for _, m in ask.malas or {} do -- a que espera na cabeça dele
			if m.Slot == 0 then
				case(row, m.Kind, ze.At * MalaPose.Crown(ze.Moves), MalaPose.Still(m.Kind, m.Ready == true), m.Find, MalaPose.Held[4])
			end
		end
		table.insert(rows, row)
	end
end
fs.writeFile(process.args[2], serde.encode("json", out))
