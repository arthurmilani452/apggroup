--[[
	O povo da rua fora do Roblox: as poses dos clipes no boneco de cada pessoa (Config.PedestrianLook, Shared/PedRig) e a ficha dela, para as fotos do
	pedestres.py.   lune run avenida/tools/preview/pedestres entrada.json saida.json     (rode da pasta do repositório)
	entrada: { "asks": [ { "person": 1, "clip": "nome", "t": 0.2, "base": { junta: [x, y, z em graus, px, py, pz] }, "root": [px, py, pz] } ] }
	saída:   { "look": o Config.PedestrianLook, "pieces": as peças do PedCorpo de cada pessoa, "poses": [ { membro: [x, y, z, r00..r22] } ] }: o quanto cada membro saiu
	do lugar do boneco em pé (o ponto do desenho, já no tamanho da pessoa, vezes esse CFrame)
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local SHARED = "avenida/src/ReplicatedStorage/Shared/"
local function shared(name: string): any
	return luau.load(fs.readFile(SHARED .. name .. ".luau"))()
end

local BodyClips = shared("BodyClips")
local PedRig = shared("PedRig")
local LOOK = shared("Config").PedestrianLook
local PedClips = shared("PedClips")
PedClips.Register(BodyClips.Clips, LOOK)
LOOK.Often = nil -- a tabela que começa no 6 não vira JSON, e a foto não precisa dela

type CF = { number }

local function mul(a: CF, b: CF): CF
	local o = table.create(12, 0)
	for r = 0, 2 do
		local a1, a2, a3 = a[4 + r * 3], a[5 + r * 3], a[6 + r * 3]
		o[1 + r] = a[1 + r] + a1 * b[1] + a2 * b[2] + a3 * b[3]
		for c = 0, 2 do
			o[4 + r * 3 + c] = a1 * b[4 + c] + a2 * b[7 + c] + a3 * b[10 + c]
		end
	end
	return o
end

local function at(x: number, y: number, z: number): CF
	return { x, y, z, 1, 0, 0, 0, 1, 0, 0, 0, 1 }
end

local function pose(v: { number }): CF
	local cx, sx, cy, sy, cz, sz = math.cos(v[1]), math.sin(v[1]), math.cos(v[2]), math.sin(v[2]), math.cos(v[3]), math.sin(v[3])
	return mul(mul({ v[4], v[5], v[6], 1, 0, 0, 0, cx, -sx, 0, sx, cx }, { 0, 0, 0, cy, 0, sy, 0, 1, 0, -sy, 0, cy }), { 0, 0, 0, cz, -sz, 0, sz, cz, 0, 0, 0, 1 })
end

local function solve(person: any, angles: { [string]: { number } }): { [string]: CF }
	local out: { [string]: CF } = { HumanoidRootPart = at(0, 0, 0) }
	for _, j in PedRig.Joints(LOOK.Rig) do
		local x, y, z = PedRig.Place(LOOK, person, "UpperTorso", j.at)
		local cf = mul(out[j.parent], at(x, y, z))
		if angles[j.name] then
			cf = mul(cf, pose(angles[j.name]))
		end
		out[j.child] = mul(cf, at(-x, -y, -z))
	end
	return out
end

local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local poses, pieces, balls = {}, {}, {}
for i, person in LOOK.People do
	pieces[i] = PedRig.Pieces(LOOK, person)
end
for _, a in ask.asks do
	local angles: { [string]: { number } } = {}
	for joint, v in a.base or {} do
		angles[joint] = { math.rad(v[1]), math.rad(v[2]), math.rad(v[3]), v[4] or 0, v[5] or 0, v[6] or 0 }
	end
	if a.clip and a.clip ~= "" then
		local clip = BodyClips.Get(a.clip) or error("clipe que não existe: " .. tostring(a.clip))
		for joint, v in BodyClips.Sample(clip, a.t % math.max(clip.Length, 1e-3)) do
			angles[joint] = v
		end
	end
	table.insert(poses, solve(LOOK.People[a.person], angles))
	local ball: any = false -- a bola do craque
	if LOOK.People[a.person].Ball and a.clip and a.clip ~= "" then
		local kind = if string.find(a.clip, "Anda") then "Walk" elseif string.find(a.clip, "Mania") then "Idle" else "Flee"
		ball = { PedClips.Ball(kind, a.t / BodyClips.Get(a.clip).Length % 1) }
	end
	table.insert(balls, ball)
end
fs.writeFile(process.args[2], serde.encode("json", { look = LOOK, pieces = pieces, poses = poses, balls = balls }))
