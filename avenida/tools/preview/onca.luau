--[[
	A onça da tropa fora do Roblox: as poses dos clipes dela (Shared/BeastClips) nos ossos do Config.BeastLook, para as fotos do onca.py.
	lune run avenida/tools/preview/onca entrada.json saida.json     (rode da pasta do repositório)
	entrada: { "asks": [ { "kind": "Run", "t": 0.2, "under": { "kind": "Run", "t": 0.1 } } ] }: t em segundos (o laço dá a volta); under = o clipe que toca por baixo, nas
	pernas (a patada no meio da corrida). Sem kind, em pé
	saída:   { "poses": [ { osso: [x, y, z, r00..r22] } ], "clips": { tipo: segundos } }: o quanto cada osso saiu do lugar do bicho em pé
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local loaded: { [string]: any } = {}
local function rules(name: string): any
	if not loaded[name] then
		local parent = setmetatable({}, { __index = function(_, other) return other end })
		loaded[name] = luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"), { debugName = name, environment = { script = { Parent = parent }, require = rules } :: any })()
	end
	return loaded[name]
end

local BodyClips, BeastRig, BeastClips = rules("BodyClips"), rules("BeastRig"), rules("BeastClips")
local LOOK = rules("Config").BeastLook
BeastClips.Register(BodyClips.Clips, LOOK)

-- o osso com o nome do rótulo do modelo
local BONES: { [string]: string } = {}
for _, label in { "Torso", "Hip", "Head", "Jaw", "TailA", "TailB", "ArmR", "ArmL", "ForeR", "ForeL", "HandR", "HandL", "LegR", "LegL", "ShinR", "ShinL", "FootR", "FootL" } do
	BONES[(BeastRig.Bone(label)) :: string] = label
end
local LEGS = { "Front", "Fore", "Paw", "Hind", "Shank", "Hock" }

local function sample(ask: any): { [string]: { number } }
	local pose: { [string]: { number } } = {}
	if ask.kind and ask.kind ~= "" then
		local clip = BodyClips.Get(BeastClips.Name("Onca", ask.kind)) or error("clipe que não existe: " .. tostring(ask.kind))
		local t = if clip.Looped then ask.t % clip.Length else math.min(ask.t, clip.Length)
		for joint, v in BodyClips.Sample(clip, t) do
			pose[joint] = { math.deg(v[1]), math.deg(v[2]), math.deg(v[3]), v[4] or 0, v[5] or 0, v[6] or 0 }
		end
	end
	return pose
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local poses, clips = {}, {}
for _, a in ask.asks do
	local pose = sample(a)
	if a.under then -- correndo, as pernas e o corpo são da corrida: do golpe ficam a cabeça e o rabo
		local under = sample(a.under)
		pose.RootJoint, pose.Spine = under.RootJoint, under.Spine
		for _, joint in LEGS do
			for _, side in { "R", "L" } do
				pose[joint .. side] = under[joint .. side]
			end
		end
	end
	local out = {}
	for bone, frame in BeastRig.Frames(LOOK.Rig, pose) do
		if BONES[bone] then
			out[BONES[bone]] = frame
		end
	end
	table.insert(poses, out)
end
for kind in BeastClips.Kinds do
	clips[kind] = BodyClips.Get(BeastClips.Name("Onca", kind)).Length
end
fs.writeFile(process.args[2], serde.encode("json", { poses = poses, clips = clips }))
