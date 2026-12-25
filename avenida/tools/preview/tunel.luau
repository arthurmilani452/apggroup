--[[
	A obra do Doutor Tatu (Shared/TunnelLook e TunnelPose) em números, para o tunel.py montar as fotos de estudo fora do Roblox: as mesmas contas do jogo.
	  lune run avenida/tools/preview/tunel entrada.json saida.json     (rode da pasta do repositório)
	entrada: { mode = "salao" | "peca" | "viagem", times = { ... }, made = { nomes que já têm FBX }, boxes = { nome = caixa } } e
	  o salão:   { state = { Digging, News, Full, Hidden, Level, Share }, look? = { x, z, desde }, depart? = true (os segundos são desde o embarque) }
	  a peça:    { name }                       uma peça sozinha, na origem
	  a viagem:  { gold? }                      os instantes da cena (Shared/TunnelPose.Ride)
	saída: { rows = por instante: parts, models, lights, cam?, body?; texts }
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
local TunnelPose, TunnelLook = load("TunnelPose"), load("TunnelLook")
local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local L = load("HomeLayout").Tunnel
-- a tábua do mapa, na parede da porta, no quadro do alçapão
local MAP = (CFrame.new(L.X, 0, L.Z) * CFrame.Angles(0, math.rad(L.Yaw), 0)):Inverse() * CFrame.new(L.Map.X, L.Map.Y, L.Map.Z[ask.level] or L.Map.Z[3]) * CFrame.Angles(0, math.pi, 0)
local made = {}
for _, name in ask.made or {} do
	made[name] = true
end
local SHAPE = { Ball = 0, Block = 1, Cylinder = 2 }

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end

type Row = { parts: { any }, models: { any }, lights: { any }, [string]: any }

local function put(row: Row, shape: string, cf: any, size: any, color: number, material: string?, alpha: number?, shadow: boolean?)
	local line = { SHAPE[shape] :: any }
	table.move(nums(cf), 1, 12, 2, line)
	table.move({ size.X, size.Y, size.Z, color, material or "SmoothPlastic", alpha or 0, if shadow and material ~= "Neon" then 1 else 0 } :: { any }, 1, 7, 14, line)
	table.insert(row.parts, line)
end

local function turned(t: { number }): any
	return CFrame.Angles(math.rad(t[1]), math.rad(t[2]), math.rad(t[3]))
end

-- o modelo inteiro naquele lugar: o do Blender, ou as peças do TunnelLook; moves = o quanto cada rótulo saiu do lugar (false = sumiu)
local function model(row: Row, name: string, at: any, moves: { [string]: any }?, tint: { [string]: number }?, scale: number?)
	local k = scale or 1
	if made[name] then
		local list = {}
		for label, cf in moves or {} do
			list[label] = nums(if cf == false then CFrame.new(0, -900, 0) else cf)
		end
		table.insert(row.models, { name = name, at = nums(at), scale = k, moves = list })
		return
	end
	for _, p in TunnelLook.Get(name) or {} do
		local move = moves and moves[p.Label]
		if move ~= false then
			local color = if tint and tint[p.Label] and p.Material ~= "Neon" then tint[p.Label] else p.Color
			put(row, p.Shape, at * (move or CFrame.new()) * CFrame.new(p.At[1] * k, p.At[2] * k, p.At[3] * k) * turned(p.Turn), Vector3.new(p.Size[1], p.Size[2], p.Size[3]) * k, color, p.Material, 0, true)
		end
	end
end

local function extras(row: Row, base: any, list: { any })
	for _, e in list do
		put(row, e.Shape, base * e.At, e.Size, e.Color, e.Material, e.Alpha, (e.Alpha or 0) < 0.2)
	end
end

-- a caixa do modelo ou de um rótulo: a medida de verdade, se veio, ou a das peças simples
local function box(name: string, label: string?): (any, any)
	local real = ask.boxes and ask.boxes[name]
	local one = real and (if label then real.labels and real.labels[label] else real)
	if one then
		return Vector3.new(one[1], one[2], one[3]), Vector3.new(one[4], one[5], one[6])
	end
	local low, high = { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge }
	for _, p in TunnelLook.Get(name) or {} do
		if not label or p.Label == label then
			local spin = turned(p.Turn)
			local axes = { spin.RightVector * p.Size[1] / 2, spin.UpVector * p.Size[2] / 2, spin.LookVector * p.Size[3] / 2 }
			for i, k in { "X", "Y", "Z" } do
				local reach = math.abs(axes[1][k]) + math.abs(axes[2][k]) + math.abs(axes[3][k])
				low[i], high[i] = math.min(low[i], p.At[i] - reach), math.max(high[i], p.At[i] + reach)
			end
		end
	end
	if low[1] > high[1] then
		return nil, nil
	end
	return Vector3.new(high[1] - low[1], high[2] - low[2], high[3] - low[3]), Vector3.new((high[1] + low[1]) / 2, (high[2] + low[2]) / 2, (high[3] + low[3]) / 2)
end

-- o boneco padrão em pé em `floor`, com a pose { junta = graus }
local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local function doll(floor: any, angles: { [string]: { number } }): { [string]: { number } }
	local body: { [string]: any } = { HumanoidRootPart = floor * CFrame.new(0, rig.hip + 1, 0) }
	local left = {}
	for name, j in rig.joints do
		left[name] = { C0 = CFrame.new(j[3][1], j[3][2], j[3][3]), C1 = CFrame.new(j[4][1], j[4][2], j[4][3]), From = j[1], To = j[2] }
	end
	while next(left) do
		for name, j in left do
			if body[j.From] then
				body[j.To] = body[j.From] * j.C0 * (if angles[name] then turned(angles[name]) else CFrame.new()) * j.C1:Inverse()
				left[name] = nil
				break
			end
		end
	end
	local list = {}
	for name, cf in body do
		list[name] = nums(cf)
	end
	return list
end
local STAND = { RightShoulder = { 24, 0, 8 }, RightElbow = { 84, 0, 0 }, LeftShoulder = { -6, 0, -9 }, LeftElbow = { 16, 0, 0 }, Neck = { -9, -6, 0 }, RightHip = { 3, 0, 3 }, LeftHip = { -3, 0, -4 } } -- em pé, à vontade

local rows = {}
local out: any = { rows = rows, map = nums(MAP), mapScale = L.Map.Scale }
if ask.mode == "peca" then
	local row: Row = { parts = {}, models = {}, lights = {}, t = 0 }
	model(row, ask.name, CFrame.new())
	table.insert(rows, row)
	local size, mid = box(ask.name)
	out.size, out.mid = { size.X, size.Y, size.Z }, { mid.X, mid.Y, mid.Z }
	out.count = #(TunnelLook.Get(ask.name) or {})
elseif ask.mode == "salao" then
	local J = TunnelPose.Joints(box)
	local state = ask.state
	for _, t in ask.times do
		local row: Row = { parts = {}, models = {}, lights = {}, t = t }
		local look = ask.look and { X = ask.look[1], Z = ask.look[2], W = 1, Since = ask.look[3] or 9 }
		local pose = if ask.depart then TunnelPose.Depart(t, state.Digging) else TunnelPose.Idle(t, state, look)
		local f = TunnelPose.Frames(pose, J)
		model(row, "Alcapao", CFrame.new(), f.Hatch)
		model(row, "DoutorTatu", f.At, f.Moves, if state.Full then { Capacete = 0xFFC634 } else nil)
		if state.Digging then
			extras(row, CFrame.new(), TunnelPose.Site(state.Share or 0.5))
			if not ask.depart then
				extras(row, CFrame.new(), TunnelPose.Clods(t))
			end
		end
		local lamp = f.Hatch.Lanterna * (J.Lanterna - Vector3.new(0, 0.56, 0))
		table.insert(row.lights, { lamp.X, lamp.Y, lamp.Z, 0xFFC46B, 13, 1.3 })
		if (pose.Lid or 0) > 30 then
			table.insert(row.lights, { 0, 1.7, 0.9, 0xFFA94D, 9, 0.9 })
		end
		row.lid = nums(f.Hatch.Tampa)
		if ask.look then -- quem está na frente do alçapão, olhando para ele
			local x, z = ask.look[1], ask.look[2]
			row.body = doll(CFrame.new(x, 0, z) * CFrame.Angles(0, math.atan2(x, z), 0), STAND)
		end
		model(row, "MapaLinhas", MAP, nil, nil, L.Map.Scale)
		table.insert(rows, row)
	end
	local real = made.Alcapao and TunnelPose.Boards(box)
	out.sign, out.under = if real then real.Sign else TunnelPose.Sign, if real then real.Lid else TunnelPose.Lid
end
if ask.mode == "viagem" then
	local J = TunnelPose.Joints(box)
	local hips = rig.hip + 1 - 1 -- do chão ao meio do quadril do boneco padrão
	local stage = CFrame.new(0, 90, 0) -- o túnel, longe do salão
	local colors = load("TunnelRules").Color
	for _, t in ask.times do
		local r = TunnelPose.Ride(t, Vector3.new(0.2, 0, 3.6), hips)
		local row: Row = { parts = {}, models = {}, lights = {}, t = t, fov = r.Fov, glare = r.Flash, tint = 0xFFF2D8 }
		local base = CFrame.new()
		if r.Phase == "Hall" then
			local f = TunnelPose.Frames(TunnelPose.Depart(t, false), J)
			model(row, "Alcapao", CFrame.new(), f.Hatch)
			model(row, "DoutorTatu", f.At, f.Moves)
			model(row, "MapaLinhas", MAP, nil, nil, L.Map.Scale)
			table.insert(row.lights, { -2.4, 2.8, -1.7, 0xFFC46B, 13, 1.3 })
		elseif r.Phase == "Tunnel" then
			base, row.alone, row.dim = stage, true, 0
			local z = r.Camera.Position.Z
			local first = TunnelPose.Slot(z)
			for k = first, first + 5 do
				model(row, "TunelTrecho", stage * CFrame.new(0, 0, -12 * k))
				local lamp = stage * Vector3.new(-1.75, 3.5, -12 * k)
				if k < first + 4 then
					table.insert(row.lights, { lamp.X, lamp.Y, lamp.Z, 0xFFB45A, 19, 2.4 })
				end
			end
			put(row, "Block", stage * CFrame.new(0, 3, -12 * (first + 5) - 7), Vector3.new(14, 14, 1), 0x050302)
			local wheel = CFrame.Angles(math.rad(-r.Spin * 57.3 % 360), 0, 0)
			local function axle(zz: number): any
				return CFrame.new(0, 0.4, zz) * wheel * CFrame.new(0, -0.4, -zz)
			end
			model(row, if ask.gold then "CarrinhoOuro" else "Carrinho", stage * r.Cart, { RodaF = axle(-1), RodaT = axle(1) })
			local g = TunnelPose.Frames(r.Wave, J)
			model(row, "DoutorTatu", stage * r.Guide * CFrame.new(0, r.Wave.Y, 0), g.Moves)
			extras(row, stage * r.Cart, TunnelPose.Sparks(t, r.Brake, r.U))
			local lamp = stage * r.Cart * Vector3.new(0, 2.2, -5)
			table.insert(row.lights, { lamp.X, lamp.Y, lamp.Z, 0xFFE9B0, 22, 1.8 })
			-- a placa da parada
			local sign = stage * r.Sign
			put(row, "Cylinder", sign * CFrame.Angles(0, math.rad(90), 0), Vector3.new(0.3, 3.5, 3.5), colors[ask.stop], "SmoothPlastic", 0, true)
			put(row, "Cylinder", sign * CFrame.new(0, 0, 0.12) * CFrame.Angles(0, math.rad(90), 0), Vector3.new(0.3, 2.7, 2.7), 0xFFF4E2, "SmoothPlastic", 0, true)
			put(row, "Block", sign * CFrame.new(0, 0, 0.24), Vector3.new(4.9, 1.1, 0.3), 0x20264F, "SmoothPlastic", 0, true)
			row.sign = nums(sign * CFrame.new(0, 0, 0.45))
		else
			row.alone = true
			base = CFrame.new(0, 200, 0)
			put(row, "Block", base * CFrame.new(0, -0.5, 0), Vector3.new(60, 1, 60), 0x4A4E60)
			put(row, "Cylinder", base * CFrame.Angles(0, 0, math.rad(90)), Vector3.new(0.3, 2.9, 2.9), 0xA2A4AC, "Metal")
			table.insert(row.lights, { 0, 208, 4, 0xFFFFFF, 40, 2 })
		end
		row.cam = nums(base * r.Camera)
		if r.Floor then
			row.body = doll(base * r.Floor, r.Body)
		end
		table.insert(rows, row)
	end
end
fs.writeFile(process.args[2], serde.encode("json", out))
