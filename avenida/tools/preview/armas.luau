--[[
	Os movimentos das armas (Shared/WeaponMoves) em números, para o golpes.py montar as fotos e o filme de estudo fora do Roblox. As contas são as do
	jogo: o clipe passa pelo BodyClips (como no BodyAnim) e a arma fica no RightGrip girado pelo WeaponMoves.Grip (como no WeaponFX).
	  lune run avenida/tools/preview/armas entrada.json saida.json     (rode da pasta do repositório)
	entrada: { asks = { { move?, t?, base? = { junta = { graus } }, legs? = as pernas do movimento também, under? = { move, t } (por baixo),
	                      plays? = { { move, start, stop?, at?, legs? } }, now? = o segundo do filme: as camadas com o peso que têm no jogo } },
	           fx? = { { swing?|hit?|knock?|look?|stretch?|cap? = os argumentos dessa função do HitShow } } = as peças dos golpes, a mesma lista que o jogo desenha }
	saída:   { frames = { { parts = { peça = 12 números }, tool, pull } }, kits, moves,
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
local frames, moves = {}, {}
for i, a in ask.asks or {} do
	frames[i] = pose(a)
end
for name, m in WeaponMoves.Moves do
	moves[name] = { Length = m.Length, Hit = m.Hit, Weapon = m.Weapon, Looped = m.Looped == true, Legs = WeaponMoves.Legs[name] ~= nil, Lead = m.Lead }
end
local fx = {}
for i, f in ask.fx or {} do
	local kind, args = next(f)
	local call = ({ swing = "Swing", hit = "Hit", knock = "Knock", look = "Look", stretch = "Stretch", cap = "Cap", fly = "Fly", land = "Land", net = "Net", foam = "Foam" } :: { [string]: string })[kind]
	local out = (HitShow :: any)[call](table.unpack(args))
	if table.find({ "swing", "hit", "knock", "fly", "land", "net", "foam" }, kind) and out then
		for k, p in out do
			out[k] = { name = p.Name, at = nums(p.CF), size = { p.Size.X, p.Size.Y, p.Size.Z }, alpha = p.Alpha, face = p.Face, on = p.On, color = p.Color, flap = p.Flap }
		end
	end
	fx[i] = if out == nil then {} elseif typeof(out) == "Vector3" then { out.X, out.Y, out.Z } else out
end

-- as armas de um degrau e as peças de efeito que ainda não têm o modelo do Blender: as versões de código do WeaponBuilder e do HitPieces, em peças
-- arms = { { id, degrau } } -> arms = { { peça = { forma, 12 números, tamanho, cor } } }; reserve = { nome } -> reserve = { nome = { peças } }
local function shape(p: any): any
	local round = p:FindFirstChildOfClass("SpecialMesh") ~= nil or p.Shape == roblox.Enum.PartType.Ball
	return { if round then "Ball" elseif p.Shape == roblox.Enum.PartType.Cylinder then "Cylinder" else "Block", nums(p.CFrame), { p.Size.X, p.Size.Y, p.Size.Z }, string.upper(p.Color:ToHex()), p.Material.Name }
end
local function dump(model: any): { any }
	local list = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 1 then
			table.insert(list, shape(d))
		end
	end
	return list
end
local world: any = { script = { Parent = setmetatable({}, { __index = function(_, k) return k end }) }, require = load, game = { GetService = function() return { FindFirstChild = function() return nil end, WaitForChild = function() return { WaitForChild = function(_, k) return k end } end } end } }
for _, class in { "Instance", "Vector3", "CFrame", "Color3", "Enum" } do
	world[class] = (roblox :: any)[class]
end
local arms, reserves = {}, {}
if ask.arms then
	local Builder = luau.load(luau.compile(fs.readFile(SHARED .. "WeaponBuilder.luau")), { debugName = "WeaponBuilder", environment = setmetatable(world, { __index = getfenv() }) :: any })()
	for i, a in ask.arms do
		arms[i] = dump((Builder.Weapon(a[1], nil, a[2])))
	end
end
if ask.reserve then
	local folder = roblox.Instance.new("Folder")
	local env = table.clone(world)
	env.workspace = { CurrentCamera = nil }
	env.script = { Parent = { WaitForChild = function(_, k) return k end } }
	env.require = function(name)
		return if name == "FX" then { Folder = function() return folder end, Prop = function() return nil end, Block = function(parent, size, color)
			local p = roblox.Instance.new("Part")
			p.Size, p.Color, p.Parent = size, roblox.Color3.fromRGB(color[1], color[2], color[3]), parent
			return p
		end } else load(name)
	end
	local Pieces = luau.load(luau.compile(fs.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/HitPieces.luau")), { debugName = "HitPieces", environment = setmetatable(env, { __index = getfenv() }) :: any })()
	for _, name in ask.reserve do
		local board = Pieces.Board()
		board.Draw(CFrame.new(), { { Name = name, CF = CFrame.new(), Size = roblox.Vector3.new(1, 1, 1), Alpha = 0 } })
		reserves[name] = dump(folder)
		board.Clear()
	end
end
fs.writeFile(process.args[2], serde.encode("json", { arms = arms, reserve = reserves, frames = frames, moves = moves, kits = WeaponMoves.Kits, fx = fx, bones = HitShow.Bones }))
