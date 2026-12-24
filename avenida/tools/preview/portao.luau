--[[
	O portão da base em números, para o portao.py montar as fotos e o filme de estudo fora do Roblox: a tela de verdade (GateFX, pelo
	telaportao.luau), com as pessoas andando no caminho pedido.
	  lune run avenida/tools/preview/portao entrada.json saida.json     (rode da pasta do repositório)
	entrada: { fps, scenes = { { level, seconds, at = o portão no mundo (12 números do CFrame), pieces = { [nome] = { x, y, z } },
	         people = { { id (1 = o dono), path = { { segundo, x, z }, ... } } }, events = { { t, hp = a parte da vida } ou { t, open = bool } } } } }
	saída:   { { rows = { { t, parts = { [rótulo] = 12 números, no frame do portão }, people = { { x, z, vx, vz } } } }, sounds = { { t, name, volume,
	         speed } }, puffs = { { t, at, look, kind, share } } } }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

local SUB = 5 -- passos da tela por quadro do filme
local LABELS = { "FolhaE", "FolhaD", "PertoCadeado", "PertoArgola" }
local cache: { [string]: any } = {}
local function load(name: string): any
	if cache[name] == nil then
		local parent = setmetatable({}, {
			__index = function(_, k: string)
				return k
			end,
		})
		local env = setmetatable({ script = { Parent = parent }, require = load, CFrame = CFrame, Vector3 = Vector3 }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end
local Tela = luau.load(fs.readFile("avenida/tools/preview/telaportao.luau"), { debugName = "telaportao" })()

local function rounded(...: number): { number }
	local out = { ... }
	for i, v in out do
		out[i] = math.round(v * 1e5) / 1e5
	end
	return out
end

-- onde a pessoa está no segundo t (reto entre um ponto e o outro)
local function along(path: any, t: number): (number, number)
	for i = #path, 1, -1 do
		local a, b = path[i], path[i + 1]
		if t >= a[1] or i == 1 then
			local u = if b then math.clamp((t - a[1]) / math.max(1e-3, b[1] - a[1]), 0, 1) else 0
			return a[2] + (if b then (b[2] - a[2]) * u else 0), a[3] + (if b then (b[3] - a[3]) * u else 0)
		end
	end
	return 0, 0
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local out = {}
for _, scene in ask.scenes do
	local frame = CFrame.new(table.unpack(scene.at))
	local pieces = {}
	for name, at in scene.pieces do
		pieces[name] = { pos = at, size = { 0.4, 0.4, 0.4 } }
	end
	local w = Tela(fs.readFile, load, { level = scene.level, frame = frame, pieces = pieces })
	local dt = 1 / ask.fps / SUB
	local people = {}
	for i, one in scene.people do
		people[i] = { UserId = one.id, at = Vector3.new(0, 0, 0), velocity = Vector3.new(0, 0, 0) }
	end
	w.people = people
	local rows, done = {}, 0
	local function put(t: number)
		for i, one in scene.people do
			local x, z = along(one.path, t)
			local nx, nz = along(one.path, t + dt)
			people[i].at = frame * Vector3.new(x, 3.1, z)
			people[i].velocity = frame:VectorToWorldSpace(Vector3.new((nx - x) / dt, 0, (nz - z) / dt))
		end
	end
	put(0)
	w.scan()
	for i = 0, math.floor(scene.seconds * ask.fps + 0.5) do
		local row = { t = i / ask.fps, parts = {}, people = {} }
		for _, label in LABELS do
			row.parts[label] = rounded(w.frameOf(label):GetComponents())
		end
		for k, one in scene.people do
			local x, z = along(one.path, row.t)
			local v = frame:VectorToObjectSpace(people[k].velocity)
			row.people[k] = rounded(x, z, v.X, v.Z)
		end
		table.insert(rows, row)
		for s = 1, SUB do
			local t = row.t + s * dt
			while scene.events[done + 1] and scene.events[done + 1].t <= t do
				done += 1
				local e = scene.events[done]
				if e.hp then
					w.gate:SetAttribute("HP", w.gate:GetAttribute("MaxHP") * e.hp)
				end
				if e.open ~= nil then
					w.gate:SetAttribute("Open", e.open)
				end
			end
			put(t)
			w.step(dt)
		end
	end
	local puffs = {}
	for _, p in w.puffs do
		table.insert(puffs, { t = p.t, at = rounded(p.at.X, p.at.Y, p.at.Z), look = rounded(p.at.LookVector.X, p.at.LookVector.Y, p.at.LookVector.Z), kind = p.kind, share = p.share })
	end
	local sounds = {}
	for _, s in w.sounds do
		table.insert(sounds, { t = s.t, name = s.name, volume = s.volume, speed = s.speed })
	end
	assert(#w.warns == 0, table.concat(w.warns, "; "))
	table.insert(out, { rows = rows, sounds = sounds, puffs = puffs })
end
fs.writeFile(process.args[2], serde.encode("json", out))
