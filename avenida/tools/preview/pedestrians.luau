--[=[
	Os pedestres das calçadas (Task 34) para a prévia: roda o Shared/WalkPlan e o Config EMBUTIDOS no lugar (o mesmo código da
	tela, StarterPlayerScripts/Pedestrians) nas peças Lane do Workspace.Map.Walkways e escreve, para quem está em cada zona (0
	a 5), onde cada pedestre começa (o WalkPlan.Spawn com Config.Pedestrians.PerPlayer e a semente WalkPlan.Seed da zona), quem
	ele é (o Shared/PedRig escolhe entre as pessoas daquela rua) e as cores da roupa (Config.PedestrianLook). Usado pelo export.py.

	  lune run avenida/tools/preview/pedestrians.luau <lugar.rbxlx> <saída.json>

	JSON: lanes = [[ax, ay, az, bx, by, bz, zona]] (o pé no chão) e zones = { ["<zona>"] = [{ x, y, z, yaw, outfit, person, shirt,
	pants, skin, hair }] } (cores em 0xRRGGBB). Lugar sem WalkPlan, sem PedRig ou sem Walkways: lanes e zones vazios.
]=]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local args = process.args
if #args < 2 then
	print("uso: lune run pedestrians.luau <lugar.rbxlx> <saída.json>")
	process.exit(1)
end

local game = roblox.deserializePlace(fs.readFile(args[1]))
local shared = game:GetService("ReplicatedStorage"):FindFirstChild("Shared")
local sources: { [string]: string } = {}
for _, m in if shared then shared:GetChildren() else {} do
	if m:IsA("ModuleScript") then
		sources[m.Name] = m.Source
	end
end

local out = { lanes = {}, zones = {} }
local map = game:GetService("Workspace"):FindFirstChild("Map")
local walkways = map and map:FindFirstChild("Walkways")
if not (sources.WalkPlan and sources.PedRig and sources.Config and walkways) then
	fs.writeFile(args[2], serde.encode("json", out))
	return
end

-- o require dos módulos do Shared pelo texto deles (script.Parent.<Nome>)
local MARK = {}
local cache: { [string]: any } = {}
local parent = setmetatable({}, {
	__index = function(_, key)
		return setmetatable({ Module = key }, MARK)
	end,
})
local load: (string) -> any
local env = setmetatable({
	script = { Parent = parent },
	require = function(target: any): any
		return load(target.Module)
	end,
}, { __index = _G })
load = function(name: string): any
	if cache[name] == nil then
		cache[name] = luau.load(sources[name], { debugName = name, environment = env })()
	end
	return cache[name]
end

local Config = load("Config")
local PedRig = load("PedRig")
local WalkPlan = load("WalkPlan")
local P, LOOK = Config.Pedestrians, Config.PedestrianLook

local parts = {}
for _, p in walkways:GetChildren() do
	if p:IsA("BasePart") and type(p:GetAttribute("Zone")) == "number" then
		local cf = p.CFrame
		local look = cf.LookVector
		table.insert(parts, {
			Pos = { cf.Position.X, cf.Position.Y, cf.Position.Z },
			Size = { p.Size.X, p.Size.Y, p.Size.Z },
			Yaw = math.atan2(-look.X, -look.Z),
			Zone = p:GetAttribute("Zone"),
		})
	end
end
local lanes = WalkPlan.Lanes(parts)

local function hex(c: { number }): number
	return c[1] * 65536 + c[2] * 256 + c[3]
end

for _, lane in lanes do
	table.insert(out.lanes, { lane.A[1], lane.A[2], lane.A[3], lane.B[1], lane.B[2], lane.B[3], lane.Zone })
end
-- as cores de uma pessoa no boneco simples da prévia: a do tronco, a da perna, a da pele e a da primeira peça da cabeça
local function paint(person: any): { [string]: number }
	local limbs: { [string]: { number } } = {}
	for _, piece in PedRig.Pieces(LOOK, person) do
		if piece.main then
			limbs[piece.limb] = piece.color
		end
	end
	local hair = limbs.Head
	for _, row in person.Extras do
		if string.sub(row[1], 1, 4) == "Head" then
			hair = row[5]
			break
		end
	end
	return { shirt = hex(limbs.UpperTorso), pants = hex(limbs.RightUpperLeg), skin = hex(limbs.Head), hair = hex(hair) }
end

for zone = 0, Config.Map.ActiveZones do
	local list = {}
	local used: { [number]: number } = {}
	for _, w in WalkPlan.Spawn(lanes, WalkPlan.Near(lanes, zone), P.PerPlayer, WalkPlan.Seed(zone), P) do
		local x, y, z, yaw = WalkPlan.At(w, lanes[w.Lane])
		local who = PedRig.Pick(LOOK, lanes[w.Lane].Zone, w.Outfit, used) -- como a tela: a pessoa daquela rua que menos aparece
		used[who] = (used[who] or 0) + 1
		local colors = paint(LOOK.People[who])
		table.insert(list, {
			x = x, y = y, z = z, yaw = yaw, outfit = who, person = LOOK.People[who].Id,
			shirt = colors.shirt, pants = colors.pants, hair = colors.hair, skin = colors.skin,
		})
	end
	out.zones[tostring(zone)] = list
end
fs.writeFile(args[2], serde.encode("json", out))
