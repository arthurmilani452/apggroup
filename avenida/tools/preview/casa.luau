--[[
	A cena de entrar em casa (Config.Home.Scene) e o salão, em números, para o casa.py montar as fotos e o filme de estudo fora do Roblox: as mesmas
	contas do jogo (Shared/HomeSceneRules, HomeRooms e Config).
	  lune run avenida/tools/preview/casa entrada.json saida.json     (rode da pasta do repositório)
	entrada: { kind = "Own" | "Raid" | "Leave", time = o tempo de andar, first = a primeira visita, from = { x, z } de quem anda, back = a distância da
	câmera do jogador, level, times = { segundos desde o pedido aceito }, w, h = a tela, neon = as peças de neon do cenário do Blender }
	saída: { rows = um por segundo pedido, parts, lights, moves = o salão do nível, world = o mundo dele, dusk = a cor do neon na casa invadida, beats = os sons
	{ t, name, volume, speed, loop } para o filme, fixed = os números que a foto usa }
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local function shared(name: string): any
	return luau.load(fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau"))()
end
local Rules, Rooms, Config, Layout, Strings = shared("HomeSceneRules"), shared("HomeRooms"), shared("Config"), shared("HomeLayout"), shared("Strings")
Layout.Globes = nil -- chaves de texto e de número juntas não cabem no JSON, e a foto não usa
local ask: any = serde.decode("json", fs.readFile(process.args[1]))
local S = Config.Home.Scene
local def = S[ask.kind]
local T = ask.time
local open = if ask.kind == "Raid" then S.Open.Raid elseif ask.first then S.Open.First else S.Open.Short

local keys = table.clone(S.Fly)
local eye, look = Rules.Behind(Layout.Enter[1], Layout.Enter[2], ask.back, S.Behind.Tilt)
keys[#keys] = { keys[#keys][1], eye, look, S.Behind.Lens }

-- de madrugada, na casa invadida: a cor de cada peça de neon do cenário do Blender (o que o HomeInside faz)
local BRIGHT = { "Pisca", "Luz", "Estrela", "Lua", "Janela", "Farol", "Ceu_Janela", "Ceu_Farol", "Ceu_Lua" }
local dusk = {}
for _, name in ask.neon or {} do
	local keep = false
	for _, one in BRIGHT do
		keep = keep or string.sub(name, 1, #one) == one
	end
	local n = tonumber(string.match(name, "_(%x%x%x%x%x%x)$"), 16) :: number
	if string.sub(name, 1, 3) == "Luz" then -- a lâmpada do cenário apagada
		local function off(v: number, to: number): number
			return math.round(v + (to - v) * 0.72)
		end
		dusk[name] = string.format("%02X%02X%02X", off(n // 65536, 15), off(n // 256 % 256, 15), off(n % 256, 26))
	elseif not keep then
		local r, g, b = Rules.Dusk(n // 65536 / 255, n // 256 % 256 / 255, n % 256 / 255, string.sub(name, 1, 3) == "Ceu", Config.Home.Inside.Raid.Night)
		dusk[name] = string.format("%02X%02X%02X", math.round(r * 255), math.round(g * 255), math.round(b * 255))
	end
end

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
			if ask.kind == "Raid" and after > open then -- já com o controle: vai entrando na ponta dos pés, com a câmera de sempre atrás
				row.z = math.max(row.z - (after - open) * 7, -24)
			end
			local e, l = Rules.Behind(row.x, row.z, ask.back, S.Behind.Tilt)
			row.eye = { e[1], e[2], e[3], l[1], l[2], l[3], S.Behind.Lens }
		end
		row.red = math.floor(after / S.Red.Every) % 2 == 0
	end
	table.insert(rows, row)
end

-- os sons do filme, na hora deles: os da cena, as travas e a porta (o DoorFX), a chegada e o som de fundo do lugar
local beats = {}
local function beat(t: number, name: string, volume: number, speed: number, loop: boolean?)
	table.insert(beats, { t = t, name = name, volume = volume, speed = speed, loop = loop == true })
end
for _, b in S.Beats[ask.kind] do
	beat(b[1] * T, b[2], b[3], b[4])
end
local D = Config.FX.Door
if def.Locks then
	local count = math.max(ask.locks or 1, 1)
	local long = (def.Locks[2] - def.Locks[1]) * T
	for k = 1, count do
		beat(def.Locks[1] * T + (1 - def.LockFor) * long * (k - 1) / math.max(count - 1, 1), D.Out.Name, D.Out.Volume, D.Out.Speed * (1 + D.Pitch * (k - 1)))
	end
end
beat(def.Door[1] * T, D.Open.Name, D.Open.Volume, D.Open.Speed)
if ask.kind == "Own" then
	beat(T + 0.02, "LevelUp", if ask.first then 0.4 else 0.18, 0.85)
end
local W = Config.Home.Worlds[ask.level]
beat(T, W.Sound, W.Volume, W.Speed, true)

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
local real = (Layout :: any).Lights and (Layout :: any).Lights[ask.level] -- as lâmpadas de verdade do salão, como o HomeInside
fs.writeFile(process.args[2], serde.encode("json", {
	rows = rows, dusk = dusk, beats = beats, parts = Rooms.Parts(ask.level), lights = real or Rooms.Lights(ask.level), real = real ~= nil, moves = Rooms.Moves(ask.level), world = Config.Home.Worlds[ask.level], texts = texts,
	fixed = {
		open = open,
		scene = { Name = S.Name, NameColors = S.NameColors, RaidColor = S.RaidColor, Color = def.Color or def.Day, Core = def.Core, Rim = def.Rim, Dust = def.Dust, Count = S.Dust, Ring = S.Ring, Steps = S.Steps, Light = S.Light, Red = S.Red, Torch = S.Torch, Flash = S.Flash, Open = open },
		layout = Layout, scale = Config.UI.Scale, pull = Config.PlotLook.Piston.Pull, swing = Config.Invasion.DoorSwing, colors = Config.UI.Colors, inside = Config.Home.Inside, bar = Config.Cutscenes.BarFrac,
	},
}))
