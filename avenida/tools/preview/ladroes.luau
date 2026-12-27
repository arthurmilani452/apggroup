--[[
	Os três ladrões rivais fora do Roblox: as poses dos clipes no boneco de cada um (Config.RivalLook, Shared/PedRig, Shared/RivalClips) e a ficha dele, para as
	fotos do ladroes.py.   lune run avenida/tools/preview/ladroes entrada.json saida.json     (rode da pasta do repositório)
	entrada: { "asks": [ { "person": 1, "clip": "nome", "t": 0.2, "base": { junta: [x, y, z em graus, px, py, pz] } } ] }
	saída:   { "look": o Config.RivalLook, "pieces": as peças do PedCorpo de cada um, "poses": [ { membro: [x, y, z, r00..r22] } ], "clips": { nome: segundos } }
	para o filme da chegada (ladroes_bueiro.py), se pedidos: "lids": [ [Id, "Rise", 0 a 1] ] -> [ [x, y, z, rx, ry, rz] ] (a tampa do bueiro); "clouds": [ [segundo, dura] ] ->
	[ [ [x, y, z, largura, camada, transparência] ] ] (a nuvem, raio 1); "falls": [segundos] -> [ { lift, tall, wide, landed } ] (a casa caindo do céu, BaseUpRules.New)
	e sempre "beats" (RivalClips.Beats de cada um) e "show" (Config.Rivals.Show.Sewer)
	"under": { "clip": "nome", "t": 0.2 } num pedido = o clipe que toca por baixo (a corrida embaixo do golpe): o de cima entra e sai com o peso dele, como no jogo
	"gaze": [x, y em graus] num pedido = quanto a cabeça acompanha alguém por cima do clipe (o Gaze do Clerks)
	outra turma feita do mesmo jeito (ladroes.py, TURMAS): "look" = o nome da ficha no Config e "clips" = o módulo dos clipes (tem Register(clips, look))
	se esse módulo tem Hat(id, kind, u), sai também "hats": { "número do pedido": [quanto o chapéu sobe, quanto inclina] }
]]

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local SHARED = "avenida/src/ReplicatedStorage/Shared/"
local function shared(name: string): any
	return luau.load(fs.readFile(SHARED .. name .. ".luau"), { debugName = name })()
end
-- os que chamam outros módulos do Shared
local function rules(name: string): any
	local parent = setmetatable({}, { __index = function(_, other) return other end })
	return luau.load(fs.readFile(SHARED .. name .. ".luau"), { debugName = name, environment = { script = { Parent = parent }, require = rules } :: any })()
end

local BodyClips = shared("BodyClips")
local PedRig = shared("PedRig")
local Config = shared("Config")
local RivalClips = rules("RivalClips")
local ask = serde.decode("json", fs.readFile(process.args[1])) :: any
local LOOK = Config[ask.look or "RivalLook"]
RivalClips.Register(BodyClips.Clips, Config.RivalLook)
LOOK.Often = nil -- o povo da rua: a tabela que começa no 6 não vira JSON, e a foto não precisa dela
local other: any = nil
if ask.clips and ask.clips ~= "RivalClips" then
	other = rules(ask.clips)
	other.Register(BodyClips.Clips, LOOK)
end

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

local function pose(v: { number }, tall: number): CF
	local cx, sx, cy, sy, cz, sz = math.cos(v[1]), math.sin(v[1]), math.cos(v[2]), math.sin(v[2]), math.cos(v[3]), math.sin(v[3])
	-- o deslocamento do clipe é do boneco padrão: o BodyAnim multiplica pela altura da pessoa
	return mul(mul({ v[4] * tall, v[5] * tall, v[6] * tall, 1, 0, 0, 0, cx, -sx, 0, sx, cx }, { 0, 0, 0, cy, 0, sy, 0, 1, 0, -sy, 0, cy }), { 0, 0, 0, cz, -sz, 0, sz, cz, 0, 0, 0, 1 })
end

local function solve(person: any, angles: { [string]: { number } }, gaze: { number }?): { [string]: CF }
	local out: { [string]: CF } = { HumanoidRootPart = at(0, 0, 0) }
	for _, j in PedRig.Joints(LOOK.Rig) do
		local x, y, z = PedRig.Place(LOOK, person, "UpperTorso", j.at)
		local cf = mul(out[j.parent], at(x, y, z))
		if angles[j.name] then
			cf = mul(cf, pose(angles[j.name], person.Scale[1]))
		end
		if gaze and j.name == "Neck" then
			cf = mul(cf, pose({ math.rad(gaze[1]), math.rad(gaze[2]), 0, 0, 0, 0 }, 1))
		end
		out[j.child] = mul(cf, at(-x, -y, -z))
	end
	return out
end

local poses, pieces, clips, hats = {}, {}, {}, {}
for i, person in LOOK.People do
	pieces[i] = PedRig.Pieces(LOOK, person)
end
for name, clip in BodyClips.Clips do
	clips[name] = clip.Length
end
for i, a in ask.asks do
	local person = LOOK.People[a.person]
	local angles: { [string]: { number } } = {}
	for joint, v in a.base or {} do
		angles[joint] = { math.rad(v[1]), math.rad(v[2]), math.rad(v[3]), v[4] or 0, v[5] or 0, v[6] or 0 }
	end
	if a.clip and a.clip ~= "" then
		local clip = BodyClips.Get(a.clip) or error("clipe que não existe: " .. tostring(a.clip))
		local t = if a.seconds then (BodyClips.Cursor(clip, a.t, a.seconds)) elseif clip.Looped then a.t % math.max(clip.Length, 1e-3) else math.min(a.t, clip.Length)
		local weight = 1
		if a.under then
			local low = BodyClips.Get(a.under.clip) or error("clipe que não existe: " .. tostring(a.under.clip))
			angles = BodyClips.Sample(low, a.under.t % math.max(low.Length, 1e-3))
			local _, w = BodyClips.Cursor(clip, a.t, a.seconds)
			weight = w
		end
		for joint, v in BodyClips.Sample(clip, t) do
			local from = angles[joint]
			if weight < 1 then
				local mixed = table.create(6, 0)
				for i = 1, 6 do
					local old = if from then from[i] or 0 else 0
					mixed[i] = old + ((v[i] or 0) - old) * weight
				end
				v = mixed
			end
			angles[joint] = v
		end
		if other and other.Hat then
			hats[tostring(i)] = { other.Hat(person.Id, string.sub(a.clip, #other.Name(person.Id, "") + 1), t / math.max(clip.Length, 1e-3)) }
		end
	end
	table.insert(poses, solve(person, angles, a.gaze))
end
local lids, clouds, falls, beats = {}, {}, {}, {}
for i, v in ask.lids or {} do
	lids[i] = RivalClips.Lid(v[1], v[2], v[3])
end
local Escape = rules("EscapeFxRules")
local smoke, list = Config.FX.Escape.Smoke, Escape.Cloud(Config.FX.Escape.Smoke.Balls)
for i, v in ask.clouds or {} do
	local balls = {}
	for k, b in list do
		local size, gone = Escape.Puff(v[1], v[2], b.Order * smoke.Stagger, smoke, false)
		balls[k] = { b.X, b.Y * (0.6 + 0.4 * size) + gone * 0.25, b.Z, 2 * b.R * size, b.Layer, if size <= 0 then 1 else smoke.Alpha + (1 - smoke.Alpha) * gone }
	end
	clouds[i] = balls
end
local BaseUpRules = rules("BaseUpRules")
local guest = Config.BaseUp.Guest
for i, t in ask.falls or {} do
	falls[i] = BaseUpRules.New(BaseUpRules.Drop() + t, guest.Height, guest.Hop, guest.Spread, false)
end
for _, person in Config.RivalLook.People do
	beats[person.Id] = { Rise = RivalClips.Beats(person.Id, "Rise"), Dive = RivalClips.Beats(person.Id, "Dive") }
end
fs.writeFile(process.args[2], serde.encode("json", { look = LOOK, pieces = pieces, poses = poses, clips = clips, hats = hats, lids = lids, clouds = clouds, falls = falls, beats = beats,
	show = Config.Rivals.Show, fall = Config.BaseUp.Fall, guest = guest, sounds = Config.Rivals.Show.Sewer.Beats }))
