--[[
	Os mini-jogos da esteira em números, para o esteira.py montar as fotos de estudo fora do Roblox: as mesmas contas do jogo (Shared/TreadmillPlay,
	TreadmillSets e TreadmillToys).
	  lune run avenida/tools/preview/esteira entrada.json saida.json     (rode da pasta do repositório)
	entrada: [ { kind = um dos seis, seed, t, lang = "pt" | "en", play = "certo" | "misto" | "nada", screen = { W, H, toque }, limbs = o boneco }, ... ]  (t =
	segundos desde o começo do jogo; screen = a tela, em pixels: o que mora embaixo nela empurra a câmera, HudLayout; misto = erra de vez em quando)
	saída: { fixos, quadros = [ { things = [ { model, scale, lift, at } | { pieces, at } ], nodes = o cenário dos quatro novos, cues = o que acabou de
	acontecer, clip = o corpo dele, board = o placar, press = o último toque, lane, ... } ] }, tudo no frame da esteira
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
local Sets = shared("TreadmillSets")
local Bot = luau.load(fs.readFile("avenida/tests/treadmill_bot.luau"))()(Play)
local P, V, S4 = Config.TreadmillPlay, Config.FX.TreadmillPlay, Config.FX.TreadmillSets
local WORDS = {
	pt = { Hop = "PULA!", Catch = "PEGA!", Laser = "LASER!", Safe = "COFRE!", Slap = "CHINELADA!", Stack = "PILHA!", Perfect = "PERFEITO!" },
	en = { Hop = "JUMP!", Catch = "GRAB!", Laser = "LASER!", Safe = "VAULT!", Slap = "WHACK!", Stack = "STACK!", Perfect = "PERFECT!" },
}
local PARTY = { Hop = 0.3, Catch = 0.35, Laser = 0.3, Safe = S4.Safe.OpenAt + 0.25, Slap = 0.35, Stack = S4.Stack.Fall + 0.35 } -- (a do TreadmillGames)

-- os toques dos quatro novos: tudo certo, ou errando de vez em quando
local function plan(game: any, how: string): { any }
	local presses: { any } = {}
	if how == "nada" then
		return presses
	end
	local slips = 0
	while #presses < 60 do
		local press = Bot.Next(game, presses)
		if not press then
			break
		end
		local n = #presses + slips + 1
		if how == "misto" and n % 4 == 0 then
			slips += 1
			if game.Kind == "Safe" then
				press.T += 0.3
			elseif game.Kind == "Stack" then
				press.T += 0.12
			elseif game.Kind == "Laser" then
				press.V = -press.V
			end
		end
		for _, item in if how == "misto" and game.Kind == "Slap" then game.Items else {} do -- no caramelo também
			local at = item.At + item.Stay * 0.5
			if item.Bad and at < press.T and (#presses == 0 or at > presses[#presses].T + 0.65) and slips < 2 then
				slips += 1
				press = { T = at, V = item.Lane }
				break
			end
		end
		if not Play.Accept(game, presses, press.T, press.V) then
			table.insert(presses, press)
			table.remove(presses)
			break
		end
	end
	return presses
end

-- uma coisa do cenário, do jeito que o esteira.py desenha: o modelo (se ele já foi feito) ou as peças
local function told(node: any): any
	local row: any = { at = node.At, scale = node.Scale or 1, stretch = node.Stretch, hand = node.Hand, alpha = node.Alpha }
	if node.Thing then
		local model = Toys.Models[node.Thing]
		row.thing, row.pieces = node.Thing, Toys.Rows(node.Thing)
		if model then
			row.model, row.base, row.lift, row.only = model.Model, model.Scale, model.Lift, model.Only
		end
	else
		row.pieces = { { Shape = node.Shape, Size = node.Size, Color = node.Color, Neon = node.Neon, At = { 0, 0, 0, 0, 0, 0 } } }
	end
	return row
end

local out = {}
for _, ask in serde.decode("json", fs.readFile(process.args[1])) :: any do
	local game, t = Play.Make(ask.kind, ask.seed), ask.t
	local presses, lane = {}, 0
	local staged = ask.kind ~= "Hop" and ask.kind ~= "Catch"
	if staged then
		presses = plan(game, ask.play)
	elseif ask.play ~= "nada" then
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
	if staged then
		row.nodes, row.cues, row.lift = {}, {}, Sets.Lift(game, presses, t)
		for _, node in Sets.Scene(game, presses, t, false) do
			table.insert(row.nodes, told(node))
		end
		for _, cue in Sets.Cues(game, presses) do
			local what, age = S4.Cues[ask.kind][cue.What], t - cue.At
			if age >= 0 and age < 1.8 then
				table.insert(row.cues, { what = cue.What, key = cue.Key, age = age, at = { cue.X, cue.Y, cue.Z }, puff = what.Puff, n = cue.N, side = cue.Side, seed = cue.At })
				local clip = if type(what.Clip) == "table" then what.Clip[if (cue.Side or 1) > 0 then 2 else 1] else what.Clip
				if clip then
					row.clip = { name = clip, t = age }
				end
				if cue.What == "Zap" and age < S4.Laser.Zap and math.floor(age / 0.11) % 2 == 0 then
					row.bones = {}
					for limb, size in ask.limbs do
						if limb ~= "HumanoidRootPart" then
							row.bones[limb] = Toys.Bones(limb, size)
						end
					end
				end
			end
		end
	end
	for n, item in if staged then {} else game.Items do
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
	-- o placar: a palavra com o 3, 2, 1 do lado, a conta dos acertos, ou PERFEITO!
	local words, count = WORDS[ask.lang or "pt"], Play.Count(t)
	local function write(text: string, spec: any, tone: any, x: number, medal: number?)
		local look = table.clone(spec)
		look.Color = tone
		local shape = Toys.Text(text, look)
		if medal and medal > 0 then
			shape = Toys.WithMedal(shape, medal, spec.Tall)
		end
		table.insert(row.board.texts, { x = x, fit = math.min(1, V.Board.Room / shape.Width), tall = spec.Tall, glyphs = shape.Glyphs })
	end
	local plate, bulbs = Toys.Board(V.Board)
	row.board = { plate = plate, bulbs = bulbs, texts = {} }
	local good = Sets.Score(game, presses, t)
	local over = #presses > 0 and t >= Play.OverAt(game, presses) + PARTY[ask.kind]
	local perfect = over and good >= game.Good
	row.over = if over then t - Play.OverAt(game, presses) - PARTY[ask.kind] else nil
	row.perfect = perfect
	for n, bulb in bulbs do
		bulb.Color = if (n + math.floor(t * V.Board.Pace)) % 2 == 0 then (if perfect then V.Board.Good else V.Board.On) else (if perfect then V.Board.On else V.Board.Off)
	end
	if t < P.Beat * 3 then
		local at, beside = Toys.Beside(Toys.Text(words[ask.kind], V.Word).Width, Toys.Text("3", V.Digit).Width, V.Digit.Space)
		write(words[ask.kind], V.Word, V.Word.Color, at)
		if count then
			write(tostring(count), V.Digit, V.Digit.Colors[count], beside)
		end
	elseif perfect then
		write(words.Perfect, V.Word, V.Word.Color, 0, 3)
	else
		write(good .. "/" .. game.Good, V.Score, V.Score.Color, 0, if over then Play.Medal(ask.kind, good) else nil)
	end
	local w, h, touch = ask.screen[1], ask.screen[2], ask.screen[3]
	local S, BAR = Config.UI.Scale, Config.FX.Treadmill.Bar
	local pile = HudLayout.Of({
		W = w, H = h, Touch = touch, Scale = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max), Inset = Config.UI.TopInset, Menu = 3, Small = 2, Dock = BAR.H, DockW = BAR.W,
	}).Breath
	row.view, row.runX = Play.View(ask.kind, ask.far or 12.5, ask.look or 1, w / h, (pile.Y + pile.H) / h), game.RunX
	if row.view then
		row.view.Y += row.lift or 0
	end
	local spot = Sets.Board(game, presses, t, w / h) -- a altura é do palco
	local _, depth = Play.Height(row.view, spot.X, spot.Y - Config.PlotLook.Treadmill.Belt.Top, spot.Z)
	row.board.at, row.board.k = { spot.X, spot.Y, spot.Z, spot.StemX, spot.StemZ }, Play.Fit(V.Board.W, depth, row.view.Fov, w / h)
	row.board.stem = spot.StemX ~= nil
	row.board.stemZ = spot.StemZ
	table.insert(out, row)
end
local loose = {} -- o que a tela joga no ar
for _, thing in { "JogoTrava", "Moeda", "Nota" } do
	loose[thing] = told({ Thing = thing, At = { 0, 0, 0, 0, 0, 0 } })
end
fs.writeFile(process.args[2], serde.encode("json", { fixos = { V = V, Toys = loose, P = { Hop = P.Hop, Catch = P.Catch, Beat = P.Beat }, Belt = Config.PlotLook.Treadmill.Belt }, quadros = out }))
