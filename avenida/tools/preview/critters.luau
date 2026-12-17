--[=[
	Os bichinhos (Task 35) para a prévia: roda o Shared/CritterRules, o WalkPlan e o Config EMBUTIDOS no lugar (as mesmas contas
	da tela, StarterPlayerScripts/Critters) nas peças da pasta Workspace.Map.Critters e nas pistas do Map.Walkways, e escreve
	onde cada bicho está numa foto parada. Usado pelo export.py.

	  lune run avenida/tools/preview/critters.luau <lugar.rbxlx> <saída.json>

	JSON: hinge (a dobradiça da asa direita do pombo, Config.Critters.Pigeons.Hinge); bodies = [{ kind, x, y, z, yaw, pitch, wing }]
	(os pombos de cada bando, bicando o chão no instante T, menos o 1º bando, que um jogador espantou há SCARED s, e os caranguejos
	depois de CRAB_T s andando); players = [{ x, y, z }] (o jogador que espantou o bando, para a prévia marcar); pets = { ["<zona>"] =
	[{ kind, walker, x, y, z, yaw }] } (o cachorro ou o gato de cada pedestre que tem um, para quem está na zona: walker é o número
	dele na lista do pedestrians.luau). Lugar sem CritterRules ou sem Map.Critters: listas vazias.
]=]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local T = 40 -- o instante da foto (s)
local CRAB_T = 6 -- os caranguejos: há quanto tempo andam (s; começam espalhados no trecho)
local SCARED = 0.45 -- há quanto tempo o jogador chegou perto do 1º bando (s): os pombos estão subindo
local CRAB_SEED = 20261218 -- o mesmo da tela (Critters.luau)

local args = process.args
if #args < 2 then
	print("uso: lune run critters.luau <lugar.rbxlx> <saída.json>")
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

local out = { hinge = {}, bodies = {}, players = {}, pets = {} }
local map = game:GetService("Workspace"):FindFirstChild("Map")
local spots = map and map:FindFirstChild("Critters")
local walkways = map and map:FindFirstChild("Walkways")
if not (sources.CritterRules and sources.WalkPlan and sources.Config and spots and walkways) then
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
local CR = load("CritterRules")
local WalkPlan = load("WalkPlan")
local Rng = load("Rng")
local C = Config.Critters
local P, K = C.Pigeons, C.Crabs
out.hinge = P.Hinge

local function spec(p: any): any
	local cf = p.CFrame
	local look = cf.LookVector
	return { Pos = { cf.Position.X, cf.Position.Y, cf.Position.Z }, Size = { p.Size.X, p.Size.Y, p.Size.Z }, Yaw = math.atan2(-look.X, -look.Z) }
end

-- os lugares na ordem da tela (pelo X e depois pelo Z)
local pigeons, sands = {}, {}
for _, p in spots:GetChildren() do
	if p:IsA("BasePart") and (p.Name == "Pombos" or p.Name == "Areia") then
		table.insert(if p.Name == "Pombos" then pigeons else sands, spec(p))
	end
end
local function order(a: any, b: any): boolean
	return if a.Pos[1] ~= b.Pos[1] then a.Pos[1] < b.Pos[1] else a.Pos[3] < b.Pos[3]
end
table.sort(pigeons, order)
table.sort(sands, order)

local function add(kind: string, x: number, y: number, z: number, yaw: number, pitch: number, wing: number)
	table.insert(out.bodies, { kind = kind, x = x, y = y, z = z, yaw = yaw, pitch = pitch, wing = wing })
end

-- os bandos: bicando no instante T; o 1º com um jogador chegando a 6 studs do pombo mais perto, SCARED s antes
for k, area in CR.Areas(pigeons) do
	local f = CR.Flock(area, P.PerFlock, k, P)
	local now, dt = 0, 1 / 30
	local scare = nil
	while now < T do
		now += dt
		if k == 1 and not scare and now >= T - SCARED then
			-- o jogador vem do lado de fora da praça na direção do meio do lugar
			local d = math.sqrt(area.X * area.X + area.Z * area.Z)
			local r = math.min(area.HalfX, area.HalfZ) + 4
			scare = { area.X + area.X / d * r, area.Y + 3, area.Z + area.Z / d * r }
			table.insert(out.players, { x = scare[1], y = area.Y, z = scare[3] })
		end
		CR.FlockStep(f, if scare then { scare } else {}, now, dt, P)
	end
	for i = 1, #f.Birds do
		add("Pombo", CR.Pigeon(f, i, now, P))
	end
end

-- os caranguejos: CRAB_T s andando de lado na areia
for k, area in CR.Areas(sands) do
	local rng = Rng.new(CRAB_SEED + k)
	local function rand(a: number, b: number): number
		return rng:NextNumber(a, b)
	end
	local crabs = CR.Crabs(area, K.PerArea, CRAB_SEED + k, K)
	local x, y, z, yaw = 0, 0, 0, 0
	for _, c in crabs do
		local now = 0
		while now < CRAB_T do
			now += 1 / 30
			x, y, z, yaw = CR.CrabStep(c, area, 1 / 30, rand, K)
		end
		add("Caranguejo", x, y, z, yaw, 0, 0)
	end
end

-- os cachorros e gatos dos pedestres de quem está em cada zona (o mesmo Spawn do pedestrians.luau: walker k = a vaga k)
local parts = {}
for _, p in walkways:GetChildren() do
	if p:IsA("BasePart") and type(p:GetAttribute("Zone")) == "number" then
		local s = spec(p)
		s.Zone = p:GetAttribute("Zone")
		s.PetSide, s.PetBlocks = p:GetAttribute("PetSide"), p:GetAttribute("PetBlocks")
		table.insert(parts, s)
	end
end
local lanes = WalkPlan.Lanes(parts)
local PED = Config.Pedestrians
for zone = 0, Config.Map.ActiveZones do
	local list = {}
	for k, w in WalkPlan.Spawn(lanes, WalkPlan.Near(lanes, zone), PED.PerPlayer, WalkPlan.Seed(zone), PED) do
		local kind = CR.PetFor(k, C.Pets)
		if kind then
			local x, y, z, yaw = CR.PetSpot(w, lanes[w.Lane], C.Pets)
			table.insert(list, { kind = kind, walker = k, x = x, y = y, z = z, yaw = yaw })
		end
	end
	out.pets[tostring(zone)] = list
end
fs.writeFile(args[2], serde.encode("json", out))
