--[[
	Os mini-jogos da esteira em números, para o esteira.py montar as fotos de estudo fora do Roblox: as mesmas contas do jogo (Shared/TreadmillPlay e
	TreadmillToys).
	  lune run avenida/tools/preview/esteira entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { kind = "Hop" | "Catch", seed, t, lang = "pt" | "en", play = "certo" | "nada" }, ... ]  (t = segundos desde o começo do jogo)
	saída: { fixos, quadros = [ { things = [ { model, scale, lift, at } | { pieces, at } ], word, digit, press = o último toque, lane, ... } ] }, tudo no
	frame da esteira
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")

local loaded: { [string]: any } = {}
local function shared(name: string): any
	if loaded[name] == nil then
		local source = fs.readFile("avenida/src/ReplicatedStorage/Shared/" .. name .. ".luau")
		local env: any = { script = { Parent = setmetatable({}, { __index = function(_, key) return key end }) }, require = function(key) return shared(key) end }
		loaded[name] = luau.load(source, { environment = env, injectGlobals = true })()
	end
	return loaded[name]
end
local Config, Play, Toys = shared("Config"), shared("TreadmillPlay"), shared("TreadmillToys")
local P, V = Config.TreadmillPlay, Config.FX.TreadmillPlay
local WORDS = { pt = { Hop = "PULA!", Catch = "PEGA!", Perfect = "PERFEITO!" }, en = { Hop = "JUMP!", Catch = "GRAB!", Perfect = "PERFECT!" } }

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local game, t = Play.Make(ask.kind, ask.seed), ask.t
	local presses, lane = {}, 0
	if ask.play ~= "nada" then
		for _, item in game.Items do
			if ask.kind == "Hop" then
				Play.Accept(game, presses, item.At - 0.27, 0)
			elseif not item.Bad and item.Lane ~= lane then
				Play.Accept(game, presses, item.At - 0.32, item.Lane)
				lane = item.Lane
			end
		end
	end
	local row: any = { things = {}, kind = ask.kind, t = t, lane = Play.LaneAt(presses, t), zone = { Play.Zone(game) }, hits = {}, good = game.Good, last = game.Last }
	for _, press in presses do
		if press.T <= t then
			row.press = press
		end
	end
	local near = false
	for n, item in game.Items do
		local way = Play.Way(t, item, game.RunX)
		local result = if t >= Play.JudgeAt(game, item) then Play.Judge(game, item, presses) else nil
		if result then
			row.hits[n] = { thing = item.Thing, at = item.At, result = result }
		end
		if ask.kind == "Hop" and t >= item.At - P.Hop.Early and t <= item.At + P.Hop.Late then
			near = true
		end
		local gone = ask.kind == "Catch" and result == "Hit"
		if way.S > 0 and way.X < V.Out + 0.6 and not gone then
			local model = Toys.Models[item.Thing]
			table.insert(row.things, {
				thing = item.Thing, at = Toys.Place(item, way, n, t, ask.look or 1), s = way.S,
				model = model and model.Model, scale = model and model.Scale, lift = model and model.Lift,
				pieces = if model then nil else Toys.Rows(item.Thing),
			})
		end
	end
	row.near = near
	local words = WORDS[ask.lang or "pt"]
	local count = Play.Count(t)
	if count then
		local look = table.clone(V.Digit)
		look.Color, look.Edge = V.Digit.Colors[count], V.Word.Edge
		row.digit = Toys.Text(tostring(count), look)
	end
	if t < P.Beat * 3 + 0.3 then
		row.word = Toys.Text(words[ask.kind], V.Word)
	elseif t > game.Last + 0.35 and ask.play ~= "nada" then
		row.word = Toys.Text(words.Perfect, V.Word)
	end
	row.view, row.runX, row.center = Play.View(ask.kind, ask.far or 12.5, ask.look or 1, ask.aspect or 16 / 9), game.RunX, Play.Spot(ask.kind, ask.aspect or 16 / 9)
	for key, spec in { word = V.Word, digit = V.Digit } :: { [string]: any } do
		if row[key] then
			local k, rise = Play.Fit(row[key].Width, row.view.Far - V.Near, row.view.Fov, ask.aspect or 16 / 9)
			row[key].Scale, row[key].Rise = k, rise - (spec.Under or 0) * k
		end
	end
	table.insert(out, row)
end
fs.writeFile(process.args[2], serde.encode("json", { fixos = { V = V, P = { Hop = P.Hop, Catch = P.Catch, Beat = P.Beat }, Belt = Config.PlotLook.Treadmill.Belt }, quadros = out }))
