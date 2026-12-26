--[[
	A arma rara aparecendo (Shared/RareActs) em números, para o raras.py montar as fotos e os filmes de estudo fora do Roblox e para o tests/test_armas_raras.py conferir a cena
	com o modelo de verdade: as mesmas contas do jogo.
	  lune run avenida/tools/preview/raras entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { n = a arma (1 a 8), t = o segundo, lado? = 1 ou -1, leve? = true } ]
	saída: { rows = na mesma ordem, { bag? = { at, stretch, open }, arm? = { at, scale, glow, held, moves = { rótulo -> os 12 números, ou false } }, person?, body = { peça do boneco padrão -> 12 números,
	  a partir do meio do corpo }, cam = { olho, alvo, lente }, bits = { { kind, shape, at, size, color, alpha, neon } }, rays = { { 6 números, largura, no fim, cor, transparência, no fim } } } },
	  kinds = { por arma: { id, kind, length, beats, dust = { { t, at, puff } } } }, puffs }
	  (na mão, a arma segue a mão do boneco, como a cena tem de fazer com a de quem joga)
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
		local env = setmetatable({ CFrame = roblox.CFrame, Vector3 = roblox.Vector3, Color3 = roblox.Color3, script = { Parent = parent }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile(SHARED .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end

local CFrame = roblox.CFrame
local RareActs, BodyClips, SackMouth = load("RareActs"), load("BodyClips"), load("SackMouth")
BodyClips.Add(load("GiftClips"))
BodyClips.Add(RareActs.Clips)
local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any

local function nums(cf: any): { number }
	return { cf:GetComponents() }
end
local function vec(v: any): { number }
	return { v.X, v.Y, v.Z }
end

local plays: { [number]: { any } } = {} -- quando começa cada pose, de cada arma: { nome, segundo }
local function playsOf(n: number): { any }
	if not plays[n] then
		local list, last = {}, nil :: string?
		for i = 0, math.floor(RareActs.Length(n) * 60) do
			local name = RareActs.At(n, i / 60).Person
			if name ~= last then
				last = name
				if name then
					table.insert(list, { name, i / 60 })
				end
			end
		end
		plays[n] = list
	end
	return plays[n]
end

-- o corpo no segundo t: cada pose entra e sai aos poucos por cima da anterior, como no BodyAnim; quando começou cada uma vem da própria RareActs
local function body(n: number, t: number): { [string]: any }
	local joints: { [string]: any } = {}
	for joint, v in { RightShoulder = { 4, 0, 4 }, LeftShoulder = { 4, 0, -4 }, RightElbow = { 14, 0, 0 }, LeftElbow = { 14, 0, 0 } } do
		joints[joint] = CFrame.Angles(math.rad(v[1]), 0, math.rad(v[3]))
	end
	for _, play in playsOf(n) do
		if t >= play[2] then
			local clip = BodyClips.Get(play[1])
			local where, weight, done = BodyClips.Cursor(clip, t - play[2], if play[1] == "RareCatch" then 9 else nil)
			if not done and weight > 0 then
				for joint, v in BodyClips.Sample(clip, where) do
					joints[joint] = (joints[joint] or CFrame.new()):Lerp(CFrame.new(v[4], v[5], v[6]) * CFrame.Angles(v[1], v[2], v[3]), weight)
				end
			end
		end
	end
	local out: { [string]: any } = { HumanoidRootPart = CFrame.new() }
	local left = table.clone(rig.joints)
	while next(left) do
		local moved = false
		for name, j in left do
			local base = out[j[1]]
			if base then
				out[j[2]] = base * CFrame.new(j[3][1], j[3][2], j[3][3]) * (joints[name] or CFrame.new()) * CFrame.new(j[4][1], j[4][2], j[4][3]):Inverse()
				left[name] = nil
				moved = true
				break
			end
		end
		assert(moved, "junta solta no boneco_r15.json")
	end
	return out
end

local rows = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local side, low = ask.lado or 1, ask.leve == true
	local row = RareActs.At(ask.n, ask.t, side)
	local eye, aim, lens = RareActs.Cam(ask.n, ask.t, side)
	local one: any = { person = row.Person, cam = { eye.X, eye.Y, eye.Z, aim.X, aim.Y, aim.Z, lens }, body = {}, bits = {}, rays = {} }
	local parts = body(ask.n, ask.t)
	for name, cf in parts do
		one.body[name] = nums(cf)
	end
	if row.Bag then
		one.bag = { at = nums(row.Bag.At), stretch = vec(row.Bag.Stretch), open = row.Bag.Open }
		local light = row.Bag.Open * (1 - math.clamp((ask.t - RareActs.Beats(ask.n).Act) / 0.4, 0, 1))
		local rgb = RareActs.Rarity[RareActs.Kind[ask.n]]
		for _, b in SackMouth.Bits(row.Bag, light, tonumber(rgb:ToHex(), 16)) do
			table.insert(one.bits, { kind = "Mouth", shape = b.Shape, at = nums(b.At), size = vec(b.Size), color = b.Color, alpha = b.Alpha, neon = b.Neon })
		end
	end
	if row.Arm then
		local at = row.Arm.At
		if row.Arm.Held then
			local base = CFrame.new(RareActs.Person + roblox.Vector3.new(0, 3.1, 0)) * CFrame.Angles(0, math.pi, 0)
			at = CFrame.new((base * parts.RightHand * CFrame.new(0, -0.15, 0)).Position) * row.Arm.Grip
		end
		one.arm = { at = nums(at), plan = nums(row.Arm.At), scale = row.Arm.Scale, glow = row.Arm.Glow, held = row.Arm.Held, moves = {} }
		for label, cf in row.Arm.Frames do
			one.arm.moves[label] = if cf == false then false else nums(cf)
		end
	end
	for _, b in RareActs.Bits(ask.n, ask.t, low, side) do
		table.insert(one.bits, { kind = b.Kind, shape = b.Shape, at = nums(b.At), size = vec(b.Size), color = b.Color, alpha = b.Alpha, neon = b.Neon })
	end
	for _, r in RareActs.Rays(ask.n, ask.t, low, side) do
		table.insert(one.rays, { r[1].X, r[1].Y, r[1].Z, r[2].X, r[2].Y, r[2].Z, r[3], r[4], r[5], r[6], r[7] })
	end
	table.insert(rows, one)
end
local kinds = {}
for n, id in RareActs.Ids do
	local dust = {}
	for _, d in RareActs.Dust(n) do
		table.insert(dust, { t = d.T, at = vec(d.At), puff = d.Puff })
	end
	table.insert(kinds, { id = id, kind = RareActs.Kind[n], length = RareActs.Length(n), beats = RareActs.Beats(n), dust = dust })
end
fs.writeFile(process.args[2], serde.encode("json", { rows = rows, kinds = kinds, puffs = RareActs.Puffs }))
