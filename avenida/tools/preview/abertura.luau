--[[
	Os quadros da cena de abertura (Config.Opening) em números, para o abertura.py montar as fotos de estudo fora do Roblox: as mesmas contas
	do jogo (Shared/OpeningRules).
	  lune run avenida/tools/preview/abertura entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ [quadro, segundo, largura/altura], ... ]     saída: { fixos = os números do Config que a foto usa; quadros = a câmera, os atores,
	os modelos, a tampa, as luzes, a fumaça, as faíscas e as notas de cada um }
	(nos quadros da base, tudo no lugar do terreno: quem põe no mapa é o abertura.py)
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local function shared(name: string): any
	return luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"))()
end
local Rules, Config, Strings = shared("OpeningRules"), shared("Config"), shared("Strings")
local O = Config.Opening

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
		caption = if shot.Caption and t >= shot.Caption[1] and t < shot.Caption[2] then Strings.pt.OPENING_BASE else nil,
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
		table.insert(row.actors, { who = actor.Who, at = at, yaw = yaw, speed = speed, clip = if swapped then nil else clip, bare = swapped })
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
local fixed = { clock = O.Clock, bar = O.Bar, bag = O.Bag, note = O.Note, fill = O.Fill, flood = O.Flood, glow = O.Glow, caption = O.Caption, scale = Config.UI.Scale }
fs.writeFile(process.args[2], serde.encode("json", { fixos = fixed, quadros = out }))
