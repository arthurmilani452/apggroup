--[[
	Os quadros da cena de abertura (Config.Opening) em números, para o abertura.py montar as fotos de estudo fora do Roblox: as mesmas contas
	do jogo (Shared/OpeningRules).
	  lune run avenida/tools/preview/abertura entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ [quadro, segundo, largura/altura], ... ]     saída: { fixos = os números do Config que a foto usa; quadros = a câmera, os atores,
	os modelos, a tampa, as luzes, a fumaça, as faíscas e as notas de cada um }
	(nos quadros da base, tudo no lugar do terreno: quem põe no mapa é o abertura.py)
	o ator que é policial leva também "cop" = { id = quem é (Config.Opening.Crew), limbs = { membro: [x, y, z, r00..r22], do corpo em pé até onde ele está }, shut =
	se está piscando }: a corrida é a dele (PoliceClips), no segundo que o Opening.luau toca
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame = roblox.CFrame
local loaded: { [string]: any } = {}
local function shared(name: string): any -- cada módulo uma vez só: os clipes entram no BodyClips que todos leem
	if loaded[name] == nil then
		local parent = setmetatable({}, { __index = function(_, other) return other end })
		loaded[name] = luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"), { debugName = name, environment = { script = { Parent = parent }, require = shared } :: any })()
	end
	return loaded[name]
end
local Rules, Config, Strings, StartRules = shared("OpeningRules"), shared("Config"), shared("Strings"), shared("StartRules")
local BodyClips, PedRig, PoliceClips = shared("BodyClips"), shared("PedRig"), shared("PoliceClips")
local O, LOOK = Config.Opening, Config.PoliceLook
PoliceClips.Register(BodyClips.Clips, LOOK)

---------------------------------------------------------------------
-- os policiais
---------------------------------------------------------------------

type Pose = { [string]: { number } }

-- parado, por baixo de tudo, é a animação do Roblox: aqui, de braços soltos (a mesma do abertura.py)
local STAND: Pose = { RightShoulder = { 0.07, 0, 0.1 }, LeftShoulder = { 0.07, 0, -0.1 }, RightElbow = { 0.17, 0, 0 }, LeftElbow = { 0.17, 0, 0 } }

local function over(low: Pose, high: Pose, weight: number): Pose
	local out = table.clone(low)
	for joint, v in high do
		local was, now = low[joint] or {}, {}
		for k = 1, 6 do
			now[k] = (was[k] or 0) + ((v[k] or 0) - (was[k] or 0)) * weight
		end
		out[joint] = now
	end
	return out
end

-- os 15 membros, do lugar deles no corpo em pé até onde a pose os põe
local function limbs(person: any, pose: Pose): { [string]: { number } }
	local at: { [string]: any }, out = { HumanoidRootPart = CFrame.new() }, {}
	local tall = person.Scale[1]
	for _, j in PedRig.Joints(LOOK.Rig) do
		local x, y, z = PedRig.Place(LOOK, person, "UpperTorso", j.at)
		local v = pose[j.name] or {}
		local bend = CFrame.new((v[4] or 0) * tall, (v[5] or 0) * tall, (v[6] or 0) * tall) * CFrame.Angles(v[1] or 0, v[2] or 0, v[3] or 0)
		at[j.child] = at[j.parent] * CFrame.new(x, y, z) * bend * CFrame.new(-x, -y, -z)
		out[j.child] = { at[j.child]:GetComponents() }
	end
	return out
end

-- o policial neste instante, como o Opening.luau o deixa: a corrida dele no segundo da distância andada (sai aos poucos quando ele para) e os clipes da cena por cima
local function police(shot: any, actor: any, t: number): any
	local person = nil
	for _, one in LOOK.People do
		if one.Id == O.Crew[tonumber(string.match(actor.Who, "%d+")) :: number] then
			person = one
		end
	end
	local run = BodyClips.Get(PoliceClips.Name(person.Id, "Run"))
	local since = 0 -- há quanto tempo está parado
	while since < run.Out and since <= t and select(3, Rules.Place(shot, actor.Who, t - since)) <= 1 do
		since += 1 / 60
	end
	local pose = over(STAND, BodyClips.Sample(run, Rules.Beat(shot, actor.Who, t, PoliceClips.Rate(person, "Run", 20) / 20) % run.Length), math.clamp(1 - since / run.Out, 0, 1))
	for _, c in actor.Clips or {} do
		if t >= c.T and t < c.T + (c.Seconds or 1e9) then
			local clip = BodyClips.Get(c.Name)
			local at, weight = BodyClips.Cursor(clip, t - c.T, c.Seconds)
			pose = over(pose, BodyClips.Sample(clip, at), math.clamp(weight, 0, 1))
		end
	end
	return { id = person.Id, limbs = limbs(person, pose), shut = Rules.Blink(actor.Who, t) }
end

---------------------------------------------------------------------

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local shot, t, aspect = O.Shots[ask[1]], ask[2], ask[3] or 16 / 9
	local pos, look, fov, roll = Rules.Camera(shot, t)
	fov = Rules.Fov(fov, aspect)
	if shot.Star then
		look = Rules.Aim(pos, look, shot.Star, fov, aspect)
	end
	local row: any = {
		id = shot.Id, t = t, pos = pos, look = look, fov = fov, roll = roll, base = shot.Base == true,
		alarm = shot.Alarm ~= nil and t >= shot.Alarm, lamps = shot.Lamps, first = math.floor(t / O.Siren) % 2 == 0,
		actors = {}, props = {}, puffs = Rules.Puffs(shot, t), sparks = Rules.Sparks(shot, t), cash = Rules.Cash(shot, t),
		lid = if shot.Lid then { Rules.Lid(shot.Lid, t) } else nil, hole = if shot.Lid then shot.Lid.At else nil,
		caption = if shot.Caption and t >= shot.Caption[1] and t < shot.Caption[2] then Strings.pt.OPENING_LAST else nil,
	}
	local swapped = shot.Swap ~= nil and t >= shot.Swap + O.Cover -- daqui em diante é o boneco de verdade: sem a máscara e sem o saco
	for _, actor in shot.Actors do
		local at, yaw, speed = Rules.Place(shot, actor.Who, t)
		local clip = nil
		for _, c in actor.Clips or {} do
			if t >= c.T and t < c.T + (c.Seconds or 1e9) then
				clip = { name = c.Name, t = t - c.T, seconds = c.Seconds }
			end
		end
		table.insert(row.actors, { who = actor.Who, at = at, yaw = yaw, speed = speed, clip = if swapped then nil else clip, bare = swapped,
			cop = if string.sub(actor.Who, 1, 3) == "Cop" then police(shot, actor, t) else nil })
	end
	for _, prop in shot.Props or {} do
		local at, yaw = Rules.Walk(prop.Path, t)
		local moves = {}
		for _, s in prop.Spin or {} do
			table.insert(moves, { label = s[1], pivot = s[2], axis = s[3], deg = (t * s[4] * 360) % 360 })
		end
		table.insert(row.props, { key = prop.Id or prop.Model, model = prop.Model, at = at, yaw = yaw, turn = prop.Turn or 0, tilt = prop.Tilt, siren = prop.Siren, moves = moves, scale = O.Scale[prop.Model] or 1 })
	end
	if shot.Beam then
		row.beam = { who = shot.Beam.Who, at = shot.Beam.At, to = Rules.Curve(shot.Beam.Path, t, 3), wide = shot.Beam.Wide }
	end
	local star = Rules.Place(shot, shot.Light or "Robber", t)
	if star and not shot.Base then
		row.fill = Rules.Fill(star, pos)
	end
	row.flood = shot == O.Shots[1]
	table.insert(out, row)
end
local fixed = { clock = O.Clock, bar = O.Bar, bag = O.Bag, note = O.Note, fill = O.Fill, flood = O.Flood, glow = O.Glow, born = { StartRules.Born().X, Config.Start.Born.Floor, StartRules.Born().Z, select(2, StartRules.Born()) }, caption = O.Caption, scale = Config.UI.Scale }
fs.writeFile(process.args[2], serde.encode("json", { fixos = fixed, quadros = out }))
