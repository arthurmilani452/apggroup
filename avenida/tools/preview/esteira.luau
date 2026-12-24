--[[
	Os mini-jogos da esteira em números, para o esteira.py montar as fotos de estudo fora do Roblox: as mesmas contas do jogo (Shared/TreadmillPlay e
	TreadmillToys).
	  lune run avenida/tools/preview/esteira entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { kind = "Hop" | "Catch", seed, t, lang = "pt" | "en", play = "certo" | "nada", screen = { W, H, toque } }, ... ]  (t = segundos desde
	o começo do jogo; screen = a tela, em pixels: o que mora embaixo nela empurra a câmera, HudLayout)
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
local Config, Play, Toys, HudLayout = shared("Config"), shared("TreadmillPlay"), shared("TreadmillToys"), shared("HudLayout")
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
		local missed = if result == "Miss" and (ask.kind == "Hop" or item.Bad) then t - Play.JudgeAt(game, item) else nil
		if way.S > 0 and (way.X < V.Out + 0.6 or missed) and not gone then
			local model = Toys.Models[item.Thing]
			if missed then -- bateu nele: daqui para a frente ela é do tropeço (o esteira.py põe na cabeça ou joga longe)
				way = Play.Way(Play.JudgeAt(game, item), item, game.RunX)
			end
			table.insert(row.things, {
				thing = item.Thing, at = Toys.Place(item, way, n, t, ask.look or 1), s = way.S, missed = missed,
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
	local w, h, touch = ask.screen[1], ask.screen[2], ask.screen[3]
	local S, BAR = Config.UI.Scale, Config.FX.Treadmill.Bar
	local pile = HudLayout.Of({
		W = w, H = h, Touch = touch, Scale = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max), Inset = Config.UI.TopInset, Menu = 3, Small = 2, Dock = BAR.H, DockW = BAR.W,
	}).Breath
	row.view, row.runX = Play.View(ask.kind, ask.far or 12.5, ask.look or 1, w / h, (pile.Y + pile.H) / h), game.RunX
	for key, spec in { word = V.Word, digit = V.Digit } :: { [string]: any } do
		local sign = row[key]
		if sign then
			sign.Scale, sign.Rise, sign.Right = Play.Fit(sign.Width, row.view.Far - V.Near, row.view.Fov, w / h, spec.Under, if key == "digit" and row.view.Aside then row.word.Width else nil)
		end
	end
	table.insert(out, row)
end
fs.writeFile(process.args[2], serde.encode("json", { fixos = { V = V, P = { Hop = P.Hop, Catch = P.Catch, Beat = P.Beat }, Belt = Config.PlotLook.Treadmill.Belt }, quadros = out }))
