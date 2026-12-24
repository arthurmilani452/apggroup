--[[
	A cena de entrar em casa (Config.Home.Scene) e o salão, em números, para o casa.py montar as fotos e o filme de estudo fora do Roblox: as mesmas
	contas do jogo (Shared/HomeSceneRules, HomeRooms e Config).
	  lune run avenida/tools/preview/casa entrada.json saida.json     (rode da pasta do repositório)
	entrada: { kind = "Own" | "Raid" | "Leave", time = o tempo de andar, first = a primeira visita, from = { x, z } de quem anda, back = a distância da
	câmera do jogador, level, times = { segundos desde o pedido aceito }, w, h = a tela }
	saída: { rows = um por segundo pedido, parts, lights, moves = o salão do nível, world = o mundo dele, fixed = os números que a foto usa }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local function shared(name: string): any
	return luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"))()
end
local Rules, Rooms, Config, Layout, Strings = shared("HomeSceneRules"), shared("HomeRooms"), shared("Config"), shared("HomeLayout"), shared("Strings")
local ask: any = serde.decode("json", fs.readFile(process.args[1]))
local S = Config.Home.Scene
local def = S[ask.kind]
local T = ask.time
local open = if ask.kind == "Raid" then S.Open.Raid elseif ask.first then S.Open.First else S.Open.Short

local keys = table.clone(S.Fly)
local eye, look = Rules.Behind(Layout.Enter[1], Layout.Enter[2], ask.back, S.Behind.Tilt)
keys[#keys] = { keys[#keys][1], eye, look, S.Behind.Lens }

local rows = {}
for _, t in ask.times do
	local u = t / T
	local row: any = { t = t, u = u }
	if t < T then
		local v = math.max(u, 0)
		row.where = "fora"
		row.x, row.z = Rules.Walk(def, v, ask.from[1], ask.from[2])
		row.door = Rules.Door(def, v)
		row.locks = {}
		for k = 1, 5 do
			row.locks[k] = Rules.Lock(def, v, k, ask.locks or 1)
		end
		row.eye = { Rules.Eye(def, v) }
		row.lead = math.clamp(v / def.Lead, 0, 1)
		row.glow = Rules.Span(def.Glow or { 0, 1 }, v)
		row.key = if def.Key then Rules.Span(def.Key, v) else 1
		row.plate = Rules.Span(def.Plate, v)
		row.red = math.floor(math.max(t, 0) / S.Red.Every) % 2 == 0
	else
		local after = t - T
		row.where = "dentro"
		row.x, row.z = Layout.Enter[1], Layout.Enter[2]
		row.after = after
		row.open = math.clamp(after / open, 0, 1)
		if row.open < 1 then
			if ask.kind == "Raid" then
				row.torch = { Rules.Torch(row.open, ask.w, ask.h) }
			else
				row.hole = { Rules.Hole(row.open, ask.w, ask.h) }
			end
		end
		if ask.first and ask.kind == "Own" then
			row.eye = { Rules.Fly(keys, after) }
		else
			row.eye = { eye[1], eye[2], eye[3], look[1], look[2], look[3], S.Behind.Lens }
		end
		row.red = math.floor(after / S.Red.Every) % 2 == 0
	end
	table.insert(rows, row)
end

local texts = {}
for lang, list in Strings do
	if type(list) == "table" and list.HOME_NAME_1 then
		texts[lang] = {}
		for key, text in list do
			if string.sub(key, 1, 5) == "HOME_" or key == "TITLE_SKIP" then
				texts[lang][key] = text
			end
		end
	end
end
fs.writeFile(process.args[2], serde.encode("json", {
	rows = rows, parts = Rooms.Parts(ask.level), lights = Rooms.Lights(ask.level), moves = Rooms.Moves(ask.level), world = Config.Home.Worlds[ask.level], texts = texts,
	fixed = {
		open = open,
		scene = { Name = S.Name, NameColors = S.NameColors, RaidColor = S.RaidColor, Color = def.Color or def.Day, Core = def.Core, Rim = def.Rim, Dust = def.Dust, Count = S.Dust, Ring = S.Ring, Steps = S.Steps, Light = S.Light, Red = S.Red, Torch = S.Torch, Flash = S.Flash, Open = open },
		layout = Layout, scale = Config.UI.Scale, pull = Config.PlotLook.Piston.Pull, swing = Config.Invasion.DoorSwing, colors = Config.UI.Colors, inside = Config.Home.Inside, bar = Config.Cutscenes.BarFrac,
	},
}))
