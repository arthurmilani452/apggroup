--[[
	Os movimentos das armas (Shared/WeaponMoves) em números, para o armas.py montar as fotos e o filme de estudo fora do Roblox. As contas são as do
	jogo: o clipe passa pelo BodyClips (como no BodyAnim) e a arma fica no RightGrip girado pelo WeaponMoves.Grip (como no WeaponFX).
	  lune run avenida/tools/preview/armas entrada.json saida.json     (rode da pasta do repositório)
	entrada: { asks = { { move?, t?, base? = { junta = { graus } }, legs? = as pernas do movimento também, under? = { move, t } (por baixo),
	                      plays? = { { move, start, stop?, at?, legs? } }, now? = o segundo do filme: as camadas com o peso que têm no jogo } },
	           shows? = { { arma, t } } = o adesivo dela no segundo t, paths? = { { move, d, from, to, n } },
	           fx? = { { swing?|hit?|knock?|look?|stretch?|cap?|word? = os argumentos dessa função do HitShow } } = as peças dos golpes, a mesma lista que o jogo desenha }
	saída:   { frames = { { parts = { peça = 12 números }, tool, pull } }, shows = { { tamanho, giro } }, paths = { { { x, y, z, vx, vy, vz } } }, kits, moves,
	           fx = { a resposta de cada pedido; peça = { name, at = 12 números, size = { x, y, z }, alpha, face, on, color, flap } }, bones }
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

local CFrame = roblox.CFrame
local BodyClips, WeaponMoves, HitShow = load("BodyClips"), load("WeaponMoves"), load("HitShow")
BodyClips.Add(WeaponMoves.Clips)
local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any
local GRIP = CFrame.new(0, -0.15, 0) * CFrame.Angles(-math.pi / 2, 0, 0)

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end

local function cframe(v: { number }): any
	return CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3])
end

local function pose(ask: any): any
	local joints: { [string]: any } = {}
	for joint, v in ask.base or {} do
		joints[joint] = CFrame.new(v[4] or 0, v[5] or 0, v[6] or 0) * CFrame.Angles(math.rad(v[1]), math.rad(v[2]), math.rad(v[3]))
	end
	local grip = nil
	local function lay(name: string, t: number, legs: boolean?)
		local clip = BodyClips.Get(name)
		assert(clip, "sem clipe: " .. tostring(name))
		local at = if clip.Looped then t % clip.Length else math.min(t, clip.Length)
		for joint, v in BodyClips.Sample(clip, at) do
			joints[joint] = cframe(v)
		end
		local g = WeaponMoves.Grip(name)
		if g then
			grip = cframe(BodyClips.Sample(g, at).Grip)
		end
		if legs and WeaponMoves.Legs[name] then
			lay(WeaponMoves.Legs[name], t)
		end
	end
	if ask.under then
		lay(ask.under.move, ask.under.t)
	end
	local pull = 0
	if ask.plays then -- como no BodyAnim: por Priority e depois pela ordem, cada camada por cima com o seu peso
		local plays = {}
		for i, p in ask.plays do
			table.insert(plays, { p = p, clip = BodyClips.Get(p.move), order = i })
			if p.legs and WeaponMoves.Legs[p.move] then
				table.insert(plays, { p = p, clip = BodyClips.Get(WeaponMoves.Legs[p.move]), order = i + 0.5, only = true })
			end
		end
		table.sort(plays, function(a, b)
			if a.clip.Priority ~= b.clip.Priority then
				return a.clip.Priority < b.clip.Priority
			end
			return a.order < b.order
		end)
		for _, one in plays do
			local p, clip = one.p, one.clip
			if ask.now >= p.start then
				local t, w, done = BodyClips.Cursor(clip, p.at or ask.now - p.start)
				if p.stop and ask.now >= p.stop then
					w *= math.max(0, 1 - (ask.now - p.stop) / math.max(0.05, clip.Out))
				end
				if not done and w > 0 then
					for joint, v in BodyClips.Sample(clip, t) do
						joints[joint] = (joints[joint] or CFrame.new()):Lerp(cframe(v), w)
					end
					local g = if one.only then nil else WeaponMoves.Grip(p.move)
					if g then
						grip = (grip or CFrame.new()):Lerp(cframe(BodyClips.Sample(g, t).Grip), w)
						if w > 0.5 then
							pull = WeaponMoves.Pull(p.move, t)
						end
					end
				end
			end
		end
	end
	if ask.move then
		lay(ask.move, ask.t, ask.legs)
	end
	local out = { HumanoidRootPart = CFrame.new() }
	local left = table.clone(rig.joints)
	while next(left) do
		local moved = false
		for name, j in left do
			local base = out[j[1]]
			if base then
				local at = joints[name] or CFrame.new()
				out[j[2]] = base * CFrame.new(j[3][1], j[3][2], j[3][3]) * at * CFrame.new(j[4][1], j[4][2], j[4][3]):Inverse()
				left[name] = nil
				moved = true
				break
			end
		end
		assert(moved, "junta solta no boneco_r15.json")
	end
	local parts = {}
	for name, cf in out do
		parts[name] = nums(cf)
	end
	return { parts = parts, tool = nums(out.RightHand * GRIP * (grip or CFrame.new())), pull = pull }
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local frames, paths, moves = {}, {}, {}
for i, a in ask.asks or {} do
	frames[i] = pose(a)
end
for i, p in ask.paths or {} do
	local list = {}
	for k, v in WeaponMoves.Path(p.move, p.d, p.from, p.to, p.n) do
		list[k] = { v[1].X, v[1].Y, v[1].Z, v[2].X, v[2].Y, v[2].Z }
	end
	paths[i] = list
end
for name, m in WeaponMoves.Moves do
	moves[name] = { Length = m.Length, Hit = m.Hit, Weapon = m.Weapon, Looped = m.Looped == true, Legs = WeaponMoves.Legs[name] ~= nil, Show = m.Show, Trail = m.Trail, Lead = m.Lead }
end
local shows = {}
for i, s in ask.shows or {} do
	local kit = WeaponMoves.Kits[s[1]]
	local size, spin = WeaponMoves.Show(kit.Mark.Show, s[2])
	shows[i] = { size, spin }
end
local fx = {}
for i, f in ask.fx or {} do
	local kind, args = next(f)
	local call = ({ swing = "Swing", hit = "Hit", knock = "Knock", look = "Look", stretch = "Stretch", cap = "Cap", word = "Word" } :: { [string]: string })[kind]
	local out = (HitShow :: any)[call](table.unpack(args))
	if kind == "swing" or kind == "hit" or kind == "knock" then
		for k, p in out do
			out[k] = { name = p.Name, at = nums(p.CF), size = { p.Size.X, p.Size.Y, p.Size.Z }, alpha = p.Alpha, face = p.Face, on = p.On, color = p.Color, flap = p.Flap }
		end
	end
	fx[i] = if typeof(out) == "Vector3" then { out.X, out.Y, out.Z } else out
end
fs.writeFile(process.args[2], serde.encode("json", { frames = frames, paths = paths, moves = moves, shows = shows, kits = WeaponMoves.Kits, fx = fx, bones = HitShow.Bones }))
