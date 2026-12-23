--[[
	Os quadros da cena de abertura (Config.Opening) em números, para o abertura.py montar as fotos de estudo fora do Roblox: as mesmas contas
	do jogo (Shared/OpeningRules e Shared/BodyClips).
	  lune run avenida/tools/preview/abertura entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ [quadro, segundo, largura/altura], ... ]     saída: a câmera, a lente, os atores, os modelos, a casa, as notas e o dinheiro de cada um
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local function shared(name: string): any
	return luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"))()
end
local Rules, Config = shared("OpeningRules"), shared("Config")
local O = Config.Opening

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local shot, t, aspect = O.Shots[ask[1]], ask[2], ask[3] or 16 / 9
	local home = if shot.Stage then O.Stage else { 0, 0, 0 }
	local function world(p)
		return { p[1] + home[1], p[2] + home[2], p[3] + home[3] }
	end
	local pos, look = Rules.Camera(shot, t / shot.Time, false)
	local fov = Rules.Fov(shot.Fov or O.Fov, aspect)
	if shot.Star then
		look = Rules.Aim(pos, look, shot.Star, fov, aspect)
	end
	local row: any = { id = shot.Id, t = t, pos = world(pos), look = world(look), fov = fov, home = home, stage = shot.Stage == true,
		verb = shot.Verb, actors = {}, props = {}, notes = {}, hills = O.Hills, set = {} }
	for _, actor in shot.Actors do
		local at, yaw, speed = Rules.Walk(actor.Path, t, actor.Yaw)
		if speed < 1 and actor.Face then
			yaw = Rules.Toward(at, actor.Face)
		end
		local clip = nil
		for _, c in actor.Clips or {} do
			if t >= c.T then
				clip = { name = c.Name, t = t - c.T, seconds = c.Seconds }
			end
		end
		table.insert(row.actors, { who = actor.Who, at = world(at), yaw = yaw, speed = speed, clip = clip, crown = actor.Crown })
	end
	for _, prop in shot.Props or {} do
		local at, yaw = Rules.Walk(prop.Path, t)
		table.insert(row.props, { model = prop.Model, at = world(at), yaw = yaw + (prop.Turn or 0) })
	end
	if shot.Take then
		local k = shot.Take
		local at = if t < k.Leave then k.At else Rules.Arc(k.At, k.To, k.Lift, (t - k.Leave) / (k.Land - k.Leave))
		if t < k.Land then
			table.insert(row.props, { model = k.Model, at = at, yaw = 180, scale = if t < k.Leave then 1 else 1 - 0.5 * (t - k.Leave) / (k.Land - k.Leave) })
		end
	end
	if shot.Houses then
		local i, age = Rules.Step(shot.Houses, t)
		row.house = { model = shot.Houses[i].Model, scale = Rules.Pop(age), at = world({ 0, 0, 0 }) }
		for _, item in shot.Set do
			table.insert(row.set, { item[1], item[2], item[3], item[4], item[5] * Rules.Pop(if item[6] > 0 then t - item[6] else 9) })
		end
		row.money = Rules.Money(t / (shot.Time - 0.4), shot.Money)
		for n = 1, O.Notes.Count do
			local x, y, z, spin = Rules.Note(n, t, O.Notes)
			table.insert(row.notes, { x + home[1], y + home[2], z + home[3], spin })
		end
	end
	table.insert(out, row)
end
fs.writeFile(process.args[2], serde.encode("json", out))
