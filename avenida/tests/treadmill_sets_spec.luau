-- O cenário dos quatro mini-jogos novos da esteira (Shared/TreadmillSets): o que aparece é o que a regra diz (o ponteiro, o feixe, a cabeça, a sacola), tudo
-- entra e sai do palco, cabe na tela do celular deitado e em pé, e o que acontece uma vez só não muda quando chega um toque novo
return function(t)
	local Play = t.require("ReplicatedStorage/Shared/TreadmillPlay")
	local Sets = t.require("ReplicatedStorage/Shared/TreadmillSets")
	local Toys = t.require("ReplicatedStorage/Shared/TreadmillToys")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local luau = require("@lune/luau")
	local Bot = luau.load(t.readFile("avenida/tests/treadmill_bot.luau"))()(Play)
	local P, V, S = Config.TreadmillPlay, Config.FX.TreadmillPlay, Config.FX.TreadmillSets
	local BELT = Config.PlotLook.Treadmill.Belt
	local TOP = BELT.Top
	local NEW = { "Laser", "Safe", "Slap", "Stack" }

	local function near(a, b, slack)
		return math.abs(a - b) < (slack or 1e-6)
	end
	local function same(a, b)
		if type(a) ~= "table" or type(b) ~= "table" then
			return a == b
		end
		for k, v in a do
			if not same(v, b[k]) then
				return false
			end
		end
		for k in b do
			if a[k] == nil then
				return false
			end
		end
		return true
	end
	local function byKey(nodes)
		local map = {}
		for _, node in nodes do
			t.check(map[node.Key] == nil, "nada repetido na cena: " .. node.Key)
			map[node.Key] = node
		end
		return map
	end
	-- quem aperta qualquer coisa, sem saber jogar
	local function clumsy(game, seed)
		local presses = {}
		local at, k = 3, seed
		while at < 40 do
			k = (k * 1103515245 + 12345) % 2147483648
			at += 0.35 + (k % 1000) / 1000 * 1.2
			local v = if game.Kind == "Laser" then (if k % 2 == 0 then 1 else -1) elseif game.Kind == "Slap" then k % 6 + 1 else 0
			Play.Accept(game, presses, at, v)
		end
		return presses
	end

	---------------------------------------------------------------------
	-- qualquer jogo, em qualquer instante: números de verdade, peças que existem, uma conta que cabe no celular
	---------------------------------------------------------------------
	local most = {}
	for _, kind in NEW do
		most[kind] = 0
		for seed = 1, 12 do
			local game = Play.Make(kind, seed)
			for _, presses in { {}, Bot.Plan(game), clumsy(game, seed) } do
				for k = -2, 480 do
					local now = k * 0.083
					local nodes = Sets.Scene(game, presses, now, k % 3 == 0)
					byKey(nodes)
					most[kind] = math.max(most[kind], #nodes)
					for _, node in nodes do
						t.eq(#node.At, 6)
						for _, list in { node.At, node.Stretch or {}, node.Size or {} } do
							for _, x in list do
								t.check(x == x and math.abs(x) < 1e5, kind .. ": número de verdade em " .. node.Key)
							end
						end
						for _, x in node.Size or {} do
							t.check(x > 0, "tamanho maior que zero em " .. node.Key)
						end
						for _, x in node.Stretch or {} do
							t.check(x > 0, "nada estica para menos que nada: " .. node.Key)
						end
						t.check((node.Scale or 1) > 0 and (node.Scale or 1) < 2.5, "escala boa em " .. node.Key)
						if node.Thing then
							t.check(Toys.Known(node.Thing), "existe um desenho de " .. node.Thing)
						else
							t.check(node.Shape ~= nil and node.Size ~= nil and node.Color ~= nil, "a peça solta diz como é: " .. node.Key)
						end
					end
				end
			end
		end
	end
	t.check(most.Laser <= 60 and most.Safe <= 45 and most.Slap <= 34 and most.Stack <= 28, `poucas coisas ao mesmo tempo ({most.Laser}, {most.Safe}, {most.Slap}, {most.Stack})`)
	t.eq(#Sets.Scene(Play.Make("Hop", 1), {}, 5), 0)
	t.eq(#Sets.Cues(Play.Make("Catch", 1), {}), 0)

	---------------------------------------------------------------------
	-- entra e sai: antes de começar e depois de acabar não tem nada em cima do palco
	---------------------------------------------------------------------
	for _, kind in { "Safe", "Slap", "Stack" } do
		local game = Play.Make(kind, 5)
		local presses = Bot.Plan(game)
		t.eq(#Sets.Scene(game, presses, 0), 0)
		t.check(#Sets.Scene(game, presses, 2.4) > 0, kind .. " já subiu quando começa")
		t.eq(#Sets.Scene(game, presses, Play.EndsAt(game, presses) + 0.02), 0)
	end

	---------------------------------------------------------------------
	-- LASER!: o feixe chega nele na hora da regra, na altura da regra, e a troca acaba antes de dar para tocar
	---------------------------------------------------------------------
	local L = S.Laser
	t.check(P.Laser.FlipAt + L.Slide <= 1 - P.Laser.Early / P.Fly + 1e-6, "a troca de altura acaba antes da hora do toque")
	t.check(L.Low < 1.6 and L.High - L.Thick[2] / 2 > 3.4, "o de baixo dá para pular e o de cima dá para passar por baixo")
	for seed = 1, 10 do
		local game = Play.Make("Laser", seed)
		for n, item in game.Items do
			local ray = byKey(Sets.Scene(game, {}, item.At - 0.001))["miolo" .. n]
			t.check(ray and near(ray.At[1], game.RunX, 0.02), "chega nele na hora")
			t.check(near(ray.At[2], TOP + (if item.Lane > 0 then L.Low else L.High), 0.001), "na altura certa")
			if item.Flip then
				local before = byKey(Sets.Scene(game, {}, item.At - P.Fly * (1 - P.Laser.FlipAt) - 0.01))["miolo" .. n]
				t.check(near(before.At[2], TOP + (if item.Lane > 0 then L.High else L.Low), 0.001), "o que troca sai na outra altura")
			end
		end
	end

	---------------------------------------------------------------------
	-- COFRE!: o ponteiro e o verde estão onde a regra diz; a porta só abre no fim
	---------------------------------------------------------------------
	local K = S.Safe
	-- o ângulo, na porta fechada, de uma coisa da cena (0 = no alto, sentido do relógio para quem joga)
	local function turnOf(node)
		return math.deg(math.atan2(-node.At[3], node.At[2] - TOP - K.Y)) % 360
	end
	for seed = 1, 12 do
		local game = Play.Make("Safe", seed)
		local presses = {}
		for n, lock in game.Items do
			local run = Play.Run(game, presses)
			for _, u in { 0.2, 0.7, 1.4 } do
				local map = byKey(Sets.Scene(game, presses, run.Since + u))
				t.check(near((map.ponteiro.At[6] - Play.Pointer(lock, u) + 180) % 360 - 180, 0, 1e-3), "o ponteiro é o da regra")
			end
			local goal = run.Since + lock.Aim / lock.Speed
			local map = byKey(Sets.Scene(game, presses, goal, true))
			local many, sx, sy = 0, 0, 0
			for key, node in map do
				if string.find(key, "^verde") then
					local a = math.rad(turnOf(node))
					many, sx, sy = many + 1, sx + math.sin(a), sy + math.cos(a)
					local off = math.abs((turnOf(node) - lock.Lane * lock.Aim + 180) % 360 - 180)
					t.check(off <= lock.Half + 0.01, "nenhum pedaço fora do verde que vale")
					t.eq(node.Color, K.Now)
				end
			end
			t.check(many >= 3 and near((math.deg(math.atan2(sx, sy)) - lock.Lane * lock.Aim + 180) % 360 - 180, 0, 0.5), "o meio do verde é o da regra")
			t.check(map.porta and near(map.porta.At[5] % 360, 270), "fechada enquanto tem trava")
			t.check(Play.Accept(game, presses, goal, 0), "no meio do verde")
			t.eq(Play.Run(game, presses).Results[n].Hit, true)
		end
		local over = Play.OverAt(game, presses)
		t.check(near(byKey(Sets.Scene(game, presses, over + 0.5)).porta.At[5] % 360, 270), "o volante gira antes de a porta abrir")
		local wide = byKey(Sets.Scene(game, presses, over + K.OpenAt + K.OpenTime + 0.1))
		t.check(near(wide.porta.At[5], -90 - K.Open, 0.01), "e aí ela abre inteira")
		t.check(wide.monte1 and wide.monte2 and wide.monte3, "as cinco: todo o ouro lá dentro")
	end
	do -- nenhuma trava: abre do mesmo jeito, vazio, e as travas espirram
		local game = Play.Make("Safe", 3)
		local presses = {}
		for _ = 1, #game.Items do
			t.check(Play.Accept(game, presses, Play.Run(game, presses).Since + 0.05, 0), "tocou cedo demais")
		end
		t.eq(Play.Run(game, presses).Hits, 0)
		local map = byKey(Sets.Scene(game, presses, Play.OverAt(game, presses) + K.OpenAt + 0.3))
		t.check(map.monte1 == nil and map.trava1 == nil and map.trava5 == nil, "sem ouro e sem trava")
		local what = {}
		for _, cue in Sets.Cues(game, presses) do
			what[cue.What] = (what[cue.What] or 0) + 1
		end
		t.check(same(what, { Miss = 5, Bolt = 5, Moth = 1 }), "cinco erros, cinco travas que espirram e a traça")
	end

	---------------------------------------------------------------------
	-- CHINELADA!: os bueiros moram no palco, longe da lona, das placas e dos holofotes; a cabeça fica para fora enquanto vale
	---------------------------------------------------------------------
	local C = S.Slap
	t.eq(C.Many, P.Slap.Holes)
	for h = 1, C.Many do
		local x, z = Sets.Hole(h)
		t.check(math.sqrt((x + 2.5) ^ 2 + z * z) + C.R + 0.25 <= 8.8, "dentro do tampo do palco")
		t.check(math.abs(z) - C.R - 0.25 > BELT.Half + 1.4, "fora da lona e das hastes dela")
		t.eq(math.sign(z), if h <= 3 then 1 else -1)
		for _, foot in { { -1.25, -7.45 }, { 1.75, -8.55 }, { -6.9, 8.26 }, { -6.9, -8.26 }, { 1.9, 8.26 }, { 1.9, -8.26 } } do -- os pés da placa e os holofotes
			t.check(math.sqrt((x - foot[1]) ^ 2 + (z - foot[2]) ^ 2) > C.R + 0.3, `o bueiro {h} não pisa em nada`)
		end
		for other = h + 1, C.Many do
			local ox, oz = Sets.Hole(other)
			t.check(math.sqrt((x - ox) ^ 2 + (z - oz) ^ 2) > 2 * C.R + 0.6, "nem um no outro")
		end
	end
	t.check(same({ Sets.Toward(-1, 1), Sets.Toward(0, 1), Sets.Toward(1, 1), Sets.Toward(-1, -1), Sets.Toward(0, -1), Sets.Toward(1, -1) }, { 1, 2, 3, 4, 5, 6 }), "a alavanca aponta cada bueiro")
	local spots = { { X = 0, Y = 0 }, { X = 100, Y = 0 }, { X = 200, Y = 0 } }
	t.eq(Sets.Aim(90, 10, spots, 60), 2)
	t.eq(Sets.Aim(149, 0, spots, 60), 2)
	t.eq(Sets.Aim(100, 300, spots, 60), nil)
	for seed = 1, 10 do
		local game = Play.Make("Slap", seed)
		for n, item in game.Items do
			local x, z = Sets.Hole(item.Lane)
			t.eq(byKey(Sets.Scene(game, {}, item.At - 0.1))["cara" .. n], nil)
			local show = if item.Bad then C.Show[2] else C.Show[1]
			local tall = C.Tall[item.Thing]
			for _, part in { 0.45, 0.75 } do -- no meio do tempo dele, a cabeça está toda para fora
				local head = byKey(Sets.Scene(game, {}, item.At + item.Stay * part, true))["cara" .. n]
				t.check(head and near(head.At[1], x) and near(head.At[3], z), "no bueiro da regra")
				t.check(near(head.At[2] + tall * head.Stretch[2] * head.Scale, show, 0.15), "para fora por inteiro")
			end
			t.eq(byKey(Sets.Scene(game, {}, item.At + item.Stay + C.Down))["cara" .. n], nil)
		end
	end
	do -- a conta só muda quando a chinela chega, e a chinela vai da mão dele até a cara
		local game = Play.Make("Slap", 4)
		local item = game.Items[1]
		local presses = {}
		local at = item.At + 0.4
		t.check(Play.Accept(game, presses, at, item.Lane), "acertou")
		t.check(same({ Sets.Score(game, presses, at + C.Fly - 0.01), Sets.Score(game, presses, at + C.Fly + 0.01) }, { 0, 1 }), "conta quando a chinela bate")
		local x, z = Sets.Hole(item.Lane)
		local first, last = byKey(Sets.Scene(game, presses, at + 0.001)).chinela1, byKey(Sets.Scene(game, presses, at + C.Fly - 0.001)).chinela1
		t.check(near(first.At[1], game.RunX - 0.4, 0.2) and math.abs(first.At[3]) < 1.2, "sai da mão dele")
		t.check(math.abs(last.At[1] - x) < 0.8 and math.abs(last.At[3] - z) < 0.8 and near(last.At[2], C.Show[1] - 0.5, 0.2), "e chega na cara")
		t.check(byKey(Sets.Scene(game, presses, at + C.Fly + 0.1)).estrela1 ~= nil, "vê estrela")
		t.eq(byKey(Sets.Scene(game, presses, at + C.Fly + C.Stun + C.Down + 0.05)).cara1, nil)
		t.eq(byKey(Sets.Scene(game, presses, at + 0.1)).namao, nil) -- a mão fica vazia até a próxima
		t.check(byKey(Sets.Scene(game, presses, at + P.Slap.Quick + 0.1)).namao ~= nil, "e já tem outra")
	end
	do -- o caramelo: a conta desce, e ele fica com a chinela na boca
		local game = Play.Make("Slap", 9)
		local presses, dog = {}, nil
		for n, item in game.Items do
			if item.Bad and not dog then
				dog = n
			elseif not item.Bad and not dog then
				Play.Accept(game, presses, item.At + 0.4, item.Lane)
			end
		end
		local item = game.Items[dog]
		local before = Sets.Score(game, presses, item.At)
		t.check(before >= 2, "já tinha acertado")
		t.check(Play.Accept(game, presses, item.At + 0.4, item.Lane), "a chinela entra")
		t.eq(Sets.Score(game, presses, item.At + 0.4 + C.Fly + 0.01), before - 1)
		local map = byKey(Sets.Scene(game, presses, item.At + 0.4 + C.Fly + 0.3))
		t.check(map["cara" .. dog] and map["chinela" .. #presses] and map["estrela" .. dog] == nil, "sem estrela: está feliz com a chinela")
	end

	---------------------------------------------------------------------
	-- PILHA!: a sacola balança onde a regra diz, e a pilha é a da regra
	---------------------------------------------------------------------
	local B = S.Stack
	t.eq(B.Wide, P.Stack.Wide)
	t.check(B.Rope > P.Stack.Reach + 0.5, "a corda alcança as pontas")
	t.check(B.Fall < P.Stack.Gap - B.Show, "a de antes já caiu quando a nova aparece")
	for seed = 1, 10 do
		local game = Play.Make("Stack", seed)
		for _, presses in { Bot.Plan(game), clumsy(game, seed) } do
			local over = Play.OverAt(game, presses)
			for k = 0, 300 do
				local now = 3.1 + k * 0.1
				if now >= over then
					break
				end
				local run = Play.Run(game, presses, now)
				local map = byKey(Sets.Scene(game, presses, now, true))
				local bag = game.Items[run.Stage]
				if bag and now >= run.Since + 0.05 then
					t.check(near(map.gancho.At[1], B.At[1] + Play.Swing(bag, now - run.Since), 1e-3), "a sacola está onde a regra diz")
					local high = map.sacola.At[2] - B.Bed - B.High * #run.Floors
					t.check(high > 0.4, "a sacola pendurada passa por cima da pilha")
				end
				for n, floor in run.Floors do
					if now >= floor.At + B.Fall + 0.01 then
						local node = map["andar" .. n]
						t.check(node and near(node.At[1], B.At[1] + floor.X, 1e-6) and near(node.Stretch[1] * B.Wide, floor.W, 1e-6), "o andar é o da regra")
						t.check(near(node.At[2], B.Bed + (n - 1) * B.High, 1e-6), "um em cima do outro")
					end
				end
			end
			t.eq(Sets.Score(game, presses, over + B.Fall + 0.01), Play.Run(game, presses).Hits)
			t.check(near(Sets.Lift(game, presses, over + 1), B.High * #Play.Run(game, presses).Floors), "a câmera subiu com ela")
		end
	end
	t.eq(Sets.Lift(Play.Make("Safe", 1), {}, 9), 0)

	---------------------------------------------------------------------
	-- o que acontece uma vez só: na ordem, sem repetir, e um toque novo não mexe no que já foi
	---------------------------------------------------------------------
	for _, kind in NEW do
		for seed = 1, 8 do
			local game = Play.Make(kind, seed)
			local all = clumsy(game, seed)
			local presses = {}
			local past = {}
			for _, press in all do
				table.insert(presses, press)
				local cues, seen, last = Sets.Cues(game, presses), {}, -1
				for _, cue in cues do
					t.check(not seen[cue.Key], "uma vez só: " .. cue.Key)
					t.check(cue.At >= last, "na ordem")
					seen[cue.Key], last = cue, cue.At
				end
				for key, cue in past do
					if cue.At < press.T then
						t.check(seen[key] and near(seen[key].At, cue.At) and seen[key].What == cue.What, kind .. ": o que já foi não muda: " .. key)
					end
				end
				past = seen
			end
		end
	end

	---------------------------------------------------------------------
	-- cabe na tela: deitado (812 x 375) e em pé (390 x 844), com a barra e o dinheiro embaixo
	---------------------------------------------------------------------
	local SCREENS = { { 812, 375, 0.76 }, { 390, 844, 0.8 }, { 1920, 1080, 0.82 } }
	-- onde um ponto cai na tela (0 a 1 em cada lado), pela conta da câmera
	local function onScreen(view, aspect, x, y, z)
		local high, depth = Play.Height(view, x, y - TOP, z)
		local ry = math.rad(view.Yaw)
		local right = (x - view.X) * math.sin(ry) - (z - view.Z) * math.cos(ry)
		return 0.5 + right / (2 * depth * math.tan(math.rad(view.Fov) / 2) * aspect), high, depth
	end
	for _, screen in SCREENS do
		local w, h, ledge = screen[1], screen[2], screen[3]
		local aspect = w / h
		local function fits(kind, view, name, x, y, z, low)
			local sx, sy, depth = onScreen(view, aspect, x, y, z)
			t.check(depth > 3, `{kind} {w}x{h}: {name} na frente da câmera`)
			t.check(sx > 0.015 and sx < 0.985 and sy > 0.015 and sy < (low or ledge), string.format("%s %dx%d: %s na tela (%.2f, %.2f)", kind, w, h, name, sx, sy))
			return sx * w, sy * h
		end
		do -- CHINELADA!: as seis cabeças, longe uma da outra o bastante para um dedo
			local view = Play.View("Slap", 14, 1, aspect, ledge)
			local at = {}
			for hole = 1, 6 do
				local x, z = Sets.Hole(hole)
				local px, py = fits("Slap", view, "o bueiro " .. hole, x, 0, z, 0.97)
				local _, top = fits("Slap", view, "a cabeça " .. hole, x, C.Show[1] + 0.2, z)
				at[hole] = { X = px, Y = (py + top) / 2 }
			end
			for a = 1, 6 do
				for b = a + 1, 6 do
					local far = math.sqrt((at[a].X - at[b].X) ^ 2 + (at[a].Y - at[b].Y) ^ 2)
					t.check(far >= 44, string.format("%dx%d: os bueiros %d e %d a %d px", w, h, a, b, far))
				end
			end
		end
		do -- COFRE!: a porta inteira com as travas
			local view = Play.View("Safe", 14, 1, aspect, ledge)
			for a = 0, 330, 30 do
				local r = K.Ring[1] + 0.4
				fits("Safe", view, "a porta", K.X, TOP + K.Y + r * math.cos(math.rad(a)), -r * math.sin(math.rad(a)))
			end
			fits("Safe", view, "a cabeça dele", 3.4, TOP + 5.4, 0, 0.97)
		end
		do -- LASER!: o feixe de baixo e o de cima, e ele inteiro
			local view = Play.View("Laser", 14, 1, aspect, ledge)
			fits("Laser", view, "o pé dele", V.RunX.Laser, TOP, 0)
			fits("Laser", view, "a cabeça dele no pulo", V.RunX.Laser, TOP + 7.6, 0)
			for _, k in { -1, 1 } do
				fits("Laser", view, "o pilar", V.RunX.Laser, TOP + L.High + 0.4, k * L.Half)
				fits("Laser", view, "o pé do pilar", V.RunX.Laser, TOP, k * L.Half, 0.9)
				fits("Laser", view, "de onde vem", -3, TOP + L.High, k * L.Half)
			end
		end
		do -- PILHA!: do caminhão ao guindaste, no começo e com a pilha crescida
			local view = Play.View("Stack", 14, 1, aspect, ledge)
			t.eq(Play.View("Stack", 14, -1, aspect, ledge).Yaw, view.Yaw)
			for _, side in { -1, 1 } do
				fits("Stack", view, "a sacola na ponta", B.At[1] + side * (P.Stack.Reach + B.Wide / 2 - 0.3), B.Bed + B.Clear + B.High, B.At[2])
				fits("Stack", view, "a carroceria", B.At[1] + side * 1.9, 1.2, B.At[2] + 1)
			end
			fits("Stack", view, "o gancho", B.At[1], B.Bed + B.Clear + B.High + 1.5, B.At[2])
		end
		-- o placar aparece inteiro, e não tapa ele nem o jogo
		for _, kind in NEW do
			local view = Play.View(kind, 14, 1, aspect, ledge)
			local game = Play.Make(kind, 2)
			local spot = Sets.Board(game, {}, 4, aspect)
			local sx, sy, depth = onScreen(view, aspect, spot.X, spot.Y, spot.Z)
			local k = Play.Fit(V.Board.W, depth, view.Fov, aspect)
			local tall = 2 * depth * math.tan(math.rad(view.Fov) / 2)
			local halfW, halfH = V.Board.W * k / 2 / (tall * aspect), V.Board.H * k / 2 / tall
			t.check(sx - halfW > 0 and sx + halfW < 1 and sy - halfH > 0 and sy + halfH < 1, string.format("%s %dx%d: o placar cabe (%.2f..%.2f, %.2f..%.2f)", kind, w, h, sx - halfW, sx + halfW, sy - halfH, sy + halfH))
			local function clear(name, x, y, z)
				local px, py = onScreen(view, aspect, x, y, z)
				t.check(px < sx - halfW or px > sx + halfW or py < sy - halfH or py > sy + halfH, string.format("%s %dx%d: o placar não tapa %s (%.2f, %.2f)", kind, w, h, name, px, py))
			end
			clear("ele", V.RunX[kind], TOP + 5, 0)
			if kind == "Slap" then
				for hole = 1, 6 do
					local x, z = Sets.Hole(hole)
					clear("a cabeça " .. hole, x, C.Show[1] - 0.6, z)
				end
			elseif kind == "Safe" then
				for a = 0, 330, 30 do
					clear("a porta", K.X, TOP + K.Y + 3.4 * math.cos(math.rad(a)), -3.4 * math.sin(math.rad(a)))
				end
			elseif kind == "Stack" then
				for _, side in { -1, 0, 1 } do
					clear("a sacola", B.At[1] + side * (P.Stack.Reach + B.Wide / 2), B.Bed + B.Clear + B.High / 2, B.At[2])
				end
			end
		end
	end
end
