--[[
	A cena do BOA NOITE, LADRÃO (Shared/BedtimeActs) em números, para o boanoite.py fotografar fora do Roblox: as mesmas contas do jogo, no boneco R15 padrão.
	  lune run avenida/tools/preview/boanoite entrada.json saida.json     (rode da pasta do repositório)
	entrada: { times, aspect, size = 1 a 4 }; saída: { rows = { { parts = { peça = 12 números }, models = { { nome, cf, escala } }, cam, look, up, fov, dim, zzz } }, book }
	tudo no quadro do salão (Shared/HomeLayout)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local cache: { [string]: any } = {}
local function load(name: string): any
	if cache[name] == nil then
		local env = setmetatable({ CFrame = CFrame, Vector3 = Vector3, script = { Parent = setmetatable({}, { __index = function(_, k) return k end }) }, require = load }, { __index = getfenv() })
		cache[name] = luau.load(luau.compile(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau")), { debugName = name, environment = env :: any })()
	end
	return cache[name]
end
local Acts, Book = load("BedtimeActs"), load("BedtimeBook")
local ask: any = serde.decode("json", fs.readFile(process.args[1]))
local rig = serde.decode("json", fs.readFile("avenida/tools/preview/boneco_r15.json")) :: any

local function twelve(cf: any): { number }
	return { cf:GetComponents() }
end
local function body(root: any, pose: any): { [string]: any }
	local at = { HumanoidRootPart = root }
	local left = table.clone(rig.joints)
	while next(left) do
		local moved = false
		for name, j in left do
			if at[j[1]] then
				local v = pose[name] or { 0, 0, 0 }
				at[j[2]] = at[j[1]] * CFrame.new(j[3][1], j[3][2], j[3][3]) * CFrame.Angles(math.rad(v[1]), math.rad(v[2]), math.rad(v[3])) * CFrame.new(j[4][1], j[4][2], j[4][3]):Inverse()
				left[name], moved = nil, true
			end
		end
		assert(moved, "junta solta no boneco_r15.json")
	end
	return at
end

local bed = CFrame.new(Book.Bed.X, 0, Book.Bed.Z)
local scale = Book.Scales[ask.size]
local rows = {}
for _, t in ask.times do
	local root, pose = Acts.Body(t, scale, 1)
	local at = body(bed * root, pose)
	if process.env.VER then print(t, "cabeca", at.Head.Position, "tronco", at.UpperTorso.Position, "quadril", at.LowerTorso.Position, "pe", at.RightFoot.Position) end
	local parts = {}
	for name, cf in at do
		parts[name] = twelve(cf)
	end
	local models = { { "CamaGrana", twelve(bed), scale }, { "Malote", twelve(bed * Acts.Sack(scale)), Acts.Pillow }, { "CobertaLadrao", twelve(bed * Acts.Cover(t, scale)), 1 } }
	for _, name in { "ToucaDormir", "TapaOlho" } do
		table.insert(models, { name, twelve(at.Head * Acts.Wear(name, t)), 1 })
	end
	for _, p in Book.Piles do
		if ask.size >= p[5] then
			table.insert(models, { "PilhaGrana" .. p[3], twelve(bed * CFrame.new(p[1], 0, p[2]) * CFrame.Angles(0, math.rad(p[4]), 0)), 1 })
		end
	end
	local cam, fov = Acts.Camera(t, ask.aspect, ask.still)
	cam = bed * cam
	local lift, tilt = Acts.Bill(t)
	local mouth = at.Head * Acts.Mouth
	table.insert(rows, {
		parts = parts, models = models, cam = { cam.X, cam.Y, cam.Z }, look = { (cam * CFrame.new(0, 0, -10)).X, (cam * CFrame.new(0, 0, -10)).Y, (cam * CFrame.new(0, 0, -10)).Z },
		fov = fov, dim = Acts.Dim(t) * Book.Dim, bill = if t > Acts.Down + 0.6 then twelve(mouth + Vector3.new(0, lift, 0)) else nil, tilt = tilt,
	})
end
fs.writeFile(process.args[2], serde.encode("json", { rows = rows, bed = twelve(bed), moon = Book.Moon, warm = Book.Warm }))
