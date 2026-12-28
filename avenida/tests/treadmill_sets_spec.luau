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
			local glow = byKey(Sets.Scene(game, {}, item.At - P.Laser.Early))["clarao" .. n].Color
			local tone = if item.Lane > 0 then L.Red else L.Blue
			t.check(near(glow[1], tone[1], 1) and near(glow[2], tone[2], 1) and near(glow[3], tone[3], 1), "vermelho pula, azul abaixa: na hora de tocar a cor já é a certa")
			if item.Flip then
				local before = byKey(Sets.Scene(game, {}, item.At - P.Fly * (1 - P.Laser.FlipAt) - 0.01))["miolo" .. n]
				t.check(near(before.At[2], TOP + (if item.Lane > 0 then L.High else L.Low), 0.001), "o que troca sai na outra altura")
			end
		end
	end

	do -- a faixa de pedestre dele: do tamanho do tempo que vale, e acende quando é a hora
		local game = Play.Make("Laser", 3)
		-- a luz do feixe corre na lona, embaixo dele e na cor dele: diz onde ele está mesmo com as pernas na frente; a do feixe de baixo é a mais forte
		local strong: { [boolean]: number } = {}
		for n, item in game.Items do
			for _, before in { 0.9, 0.6, 0.3 } do
				local scene = byKey(Sets.Scene(game, {}, item.At - before))
				local lit, glow = scene["luz" .. n], scene["clarao" .. n]
				t.check(lit and glow and near(lit.At[1], glow.At[1]) and same(lit.Color, glow.Color) and lit.Neon, "a luz na lona, embaixo do feixe")
				t.check(lit.At[2] - lit.Size[2] / 2 > TOP - 0.03 and lit.At[2] + lit.Size[2] / 2 < TOP + 0.12 and lit.Size[3] > 1.6 * L.Half and lit.Size[3] <= 2 * L.Half, "fina e de lado a lado")
			end
			strong[item.Lane > 0] = byKey(Sets.Scene(game, {}, item.At - 0.3))["luz" .. n].Alpha
		end
		t.check(strong[true] < 0.3 and strong[false] > strong[true] + 0.2, "a do de baixo é a mais forte")
		local item = game.Items[1]
		local a, b = Play.Zone(game)
		t.check(near(Play.Way(item.At - P.Laser.Early, item, game.RunX).X, a) and near(Play.Way(item.At + P.Laser.Late, item, game.RunX).X, b), "a faixa é o tempo que vale")
		local rest, now = byKey(Sets.Scene(game, {}, item.At - P.Laser.Early - 0.05)).faixa1, byKey(Sets.Scene(game, {}, item.At - P.Laser.Early + 0.02)).faixa1
		t.check(near(now.At[1], (a + b) / 2) and near(now.Size[1], b - a) and now.At[2] < TOP + 0.1, "deitada na lona")
		t.check(same(rest.Color, V.Cross.Color) and same(now.Color, V.Cross.Now), "acende na hora do toque")
		t.eq(byKey(Sets.Scene(game, {}, Play.EndsAt(game, {}) - 0.01)).faixa1, nil)
	end

	---------------------------------------------------------------------
	-- COFRE!: o ponteiro e o verde estão onde a regra diz; a porta só abre no fim
	---------------------------------------------------------------------
	local K = S.Safe
	t.check(near(K.Y, 6 * K.Size, 0.01), "o porco-cofre pisa na lona (o modelo tem 6 studs do pé ao meio da porta: SAFE_Y do Minijogos.py)")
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
			t.check(map.porta and near(map.porta.At[5] % 360, 270) and near(map.porta.At[1], K.X), "fechada enquanto tem trava")
			t.check(Play.Accept(game, presses, goal, 0), "no meio do verde")
			t.eq(Play.Run(game, presses).Results[n].Hit, true)
		end
		local over = Play.OverAt(game, presses)
		local shut = byKey(Sets.Scene(game, presses, over + 0.5)).porta.At
		t.check(near(shut[1], K.X, 0.01) and near(shut[2], TOP + K.Y, 0.2) and near(shut[3], 0, 0.01), "o volante gira antes de a tampa saltar")
		local wide = byKey(Sets.Scene(game, presses, over + K.OpenAt + K.Fly + K.Hop + 0.05))
		t.check(near(wide.porta.At[1], K.Land[1], 0.01) and near(wide.porta.At[2], K.Land[2], 0.05) and near(wide.porta.At[3], K.Land[3], 0.01), "e aí ela cai na beirada do palco, do lado")
		t.check(math.sqrt((wide.porta.At[2] - TOP - K.Y) ^ 2 + (wide.porta.At[3]) ^ 2) > 2 * 3.1 * K.Size, "e o buraco fica livre")
		t.check(wide.monte1 and wide.monte2 and wide.monte3, "as cinco: todo o ouro lá dentro")
		-- no voo ela não encosta em quem corre (1 stud para cada lado, até a cabeça) nem entra na lona
		for i = 0, 60 do
			local map = byKey(Sets.Scene(game, presses, over + K.OpenAt + (K.Fly + K.Hop) * i / 60))
			local at = map.porta.At
			local rx, ry = math.rad(at[4]), math.rad(at[5])
			for a = 0, 345, 15 do
				for _, r in { 1.6 * K.Size, 3.1 * K.Size } do
					local lx, ly = r * math.sin(math.rad(a)), r * math.cos(math.rad(a))
					local y1, z1 = ly * math.cos(rx), ly * math.sin(rx)
					local x, y, z = at[1] + lx * math.cos(ry) + z1 * math.sin(ry), at[2] + y1, at[3] - lx * math.sin(ry) + z1 * math.cos(ry)
					local dx, dz = math.max(0, math.abs(x - game.RunX) - 0.9), math.max(0, math.abs(z) - 1)
					t.check(dx > 0 or dz > 0 or y > TOP + 5.6, string.format("a tampa não passa por dentro dele (%.2f: %.1f %.1f %.1f)", i / 60, x, y, z))
					t.check(y > TOP or math.abs(z) > BELT.Half, "nem da lona")
				end
			end
		end
		-- com "menos movimento" ela só desce
		local calm = byKey(Sets.Scene(game, presses, over + K.OpenAt + K.Fly, true)).porta.At
		t.check(near(calm[1], K.X, 0.6) and near(calm[3], 0, 0.01) and calm[2] < TOP + K.Y - 6 * K.Size, "sem voo com menos movimento")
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
		t.check(same(what, { Miss = 5, Bolt = 5, Moth = 1, Clang = 1 }), "cinco erros, cinco travas que espirram, a traça e a tampa no chão")
	end

	---------------------------------------------------------------------
	-- CHINELADA!: os bueiros moram no palco, longe da lona e dos holofotes (a placa de melhorar o treino sai de cena durante o jogo: TreadmillRun); a
	-- cabeça fica para fora enquanto vale
	---------------------------------------------------------------------
	local C = S.Slap
	t.eq(C.Many, P.Slap.Holes)
	for h = 1, C.Many do
		local x, z = Sets.Hole(h)
		t.check(math.sqrt((x + 2.5) ^ 2 + z * z) + C.R + 0.25 <= 8.8, "dentro do tampo do palco")
		t.check(math.abs(z) - C.R - 0.25 > BELT.Half + 1.4, "fora da lona e das hastes dela")
		t.eq(math.sign(z), if h <= 3 then 1 else -1)
		for _, foot in { { -6.9, 8.26 }, { -6.9, -8.26 }, { -2.5, 9.35 }, { -2.5, -9.35 }, { 1.9, 8.26 }, { 1.9, -8.26 }, { V.Board.Post[1], V.Board.Post[2] } } do -- os holofotes e o poste do placar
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
			for _, part in { 0.45, 0.75 } do -- no meio do tempo dele, a cabeça está toda para fora
				local head = byKey(Sets.Scene(game, {}, item.At + item.Stay * part, true))["cara" .. n]
				t.check(head and near(head.At[1], x) and near(head.At[3], z), "no bueiro da regra")
				t.check(near(head.At[2], 0, 0.05), "para fora por inteiro")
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
		t.check(math.abs(last.At[1] - x) < 0.8 and math.abs(last.At[3] - z) < 0.8 and near(last.At[2], C.High[1] - 0.5, 0.2), "e chega na cara")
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
	-- o corpo das esteiras com tema (tests/treadmill_theme.luau)
	local Body = luau.load(t.readFile("avenida/tests/treadmill_theme.luau"))()
	local reach = Body.Reach
	local function eyeOf(view)
		local p, a = math.rad(-view.Pitch), math.rad(view.Yaw)
		return view.X + view.Far * math.cos(p) * math.cos(a), TOP + view.Y + view.Far * math.sin(p), view.Z + view.Far * math.cos(p) * math.sin(a)
	end
	local function hidden(view, x, y, z, slack)
		return Body.Hidden({ eyeOf(view) }, x, y, z, slack)
	end
	-- a ponta do cabelo no alto do pulo: em pé são 5,3 de cabeça e 0,3 de cabelo; o resto é o que o BeltHop levanta
	local JUMP = 5.6
	do
		local up = 0
		for _, key in t.require("ReplicatedStorage/Shared/BeltClips").BeltHop.Keys do
			up = math.max(up, key.Pose.Root[5])
		end
		t.check(up > 2, "o BeltHop levanta o corpo")
		JUMP += up
	end
	local SCREENS = { { 812, 375, 0.76 }, { 390, 844, 0.8 }, { 1920, 1080, 0.82 }, { 1280, 720, 0.82 }, { 1024, 768, 0.82 } }
	-- onde um ponto cai na tela (0 a 1 em cada lado), pela conta da câmera
	local function onScreen(view, aspect, x, y, z)
		local high, depth = Play.Height(view, x, y - TOP, z)
		local ry = math.rad(view.Yaw)
		local right = (x - view.X) * math.sin(ry) - (z - view.Z) * math.cos(ry)
		return 0.5 + right / (2 * depth * math.tan(math.rad(view.Fov) / 2) * aspect), high, depth
	end
	-- no tablet a lente abre: para os lados cabe o mesmo tanto da tela larga, e o placar não precisa encolher
	for _, kind in Play.Kinds do
		local wide, square = Play.View(kind, 14, 1, V.Board.Wide), Play.View(kind, 14, 1, 4 / 3)
		t.check(near(math.tan(math.rad(square.Fov) / 2) * 4 / 3, math.tan(math.rad(wide.Fov) / 2) * V.Board.Wide), kind .. ": no tablet cabe o mesmo tanto de lado")
		t.eq(Sets.Board(Play.Make(kind, 2), {}, 4, 4 / 3).K, Sets.Board(Play.Make(kind, 2), {}, 4, V.Board.Wide).K)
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
				local _, top = fits("Slap", view, "a cabeça " .. hole, x, C.High[1] + 0.2, z)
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
				local r = (K.Ring[1] + 0.4) * K.Size
				fits("Safe", view, "a porta", K.X, TOP + K.Y + r * math.cos(math.rad(a)), -r * math.sin(math.rad(a)))
			end
			local _, hat = fits("Safe", view, "a cabeça dele", V.RunX.Safe, TOP + 5.9, 0, 0.97)
			local _, chin = fits("Safe", view, "o queixo do porco", K.X + 0.3, TOP + K.Y - 1.3 * K.Size, 0)
			t.check(hat > chin, string.format("%dx%d: o cabelo dele não tapa a cara do porco (%.0f, %.0f)", w, h, hat, chin))
		end
		do -- LASER!: o feixe de baixo e o de cima, e ele inteiro
			local view = Play.View("Laser", 14, 1, aspect, ledge)
			fits("Laser", view, "o pé dele", V.RunX.Laser, TOP, 0)
			fits("Laser", view, "a cabeça dele no pulo", V.RunX.Laser, TOP + JUMP, 0)
			fits("Hop", Play.View("Hop", 14, 1, aspect, ledge), "a cabeça dele no pulo", V.RunX.Hop, TOP + JUMP, 0)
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
			-- a placa fica pregada no guindaste, na frente dele: deitado, no mastro (de 5,3 a 6,1 da ponta), sem tapar o guaxinim da cabine; em pé, na lança
			local spot = Sets.Board(Play.Make("Stack", 2), {}, 4, aspect)
			local half, x = V.Board.W * spot.K / 2, spot.X - B.At[1]
			t.check(spot.Z - V.Board.Thick * spot.K / 2 > B.At[2] + 0.52, `{w}x{h}: a placa fica na frente do mastro ({spot.Z})`)
			t.check(aspect < 1 or x - half < 5.3 and x + half > 6.1, `{w}x{h}: e encosta nele ({x - half}, {x + half})`)
		end
		-- o que vale o jogo: aparece com qualquer esteira
		local WATCH = {
			Hop = { { 2, 0 }, { 1, 0 }, { 0, 0 }, { 2, 1.5 }, { 1, 1.5 }, { 2, -1.5 }, { 1, -1.5 } },
			Catch = { { 2, 0 }, { 0, 0 }, { -2, 0 }, { 2, 1.55 }, { 0, 1.55 }, { -2, 1.55 }, { 2, -1.55 }, { 0, -1.55 }, { -2, -1.55 } },
			Laser = { { 2, 1.9 }, { 1, 1.9 }, { 0, 1.9 }, { -1, 1.9 }, { 2, -1.9 }, { 1, -1.9 }, { 0, -1.9 }, { -1, -1.9 } },
		}
		for kind, spots_ in WATCH do
			for _, zoom in { 12.5, 16 } do
				local view = Play.View(kind, zoom, 1, aspect, ledge)
				for _, spot in spots_ do
					t.check(not hidden(view, spot[1], TOP + (if kind == "Laser" then L.Low else 0.2), spot[2]), string.format("%s %dx%d: a esteira não tapa a lona em (%.1f, %.1f)", kind, w, h, spot[1], spot[2]))
				end
			end
		end
		-- PULA!: o corpo dele não esconde o que vem: do meio do caminho até perto dele, a coisa aparece do lado dele ou por cima do chapéu
		for _, look in { 1, -1 } do
			local view = Play.View("Hop", 14, look, aspect, ledge)
			local ex, ey, ez = eyeOf(view)
			for _, ahead in { 4.6, 3.6, 2.6 } do
				local dx, dz = V.RunX.Hop - ahead - ex, -ez
				local flat = math.sqrt(dx * dx + dz * dz)
				local along = ((V.RunX.Hop - ex) * dx + -ez * dz) / flat
				local aside = math.abs((V.RunX.Hop - ex) * dz + ez * dx) / flat
				local over = ey + (TOP + 0.7 - ey) * along / flat - (TOP + 5.6)
				t.check(aside > (if aspect < 1 then 1.2 else 1.45) or over > 0, string.format("%dx%d: ele tapa o que vem a %.1f dele (%.2f de lado)", w, h, ahead, aside))
			end
		end
		for hole = 1, 6 do
			local x, z = Sets.Hole(hole)
			t.check(not hidden(Play.View("Slap", 14, 1, aspect, ledge), x, 1.8, z), `{w}x{h}: a esteira não tapa a cara do bueiro {hole}`)
		end
		for a = 0, 330, 30 do
			local r = K.Track * K.Size
			t.check(not hidden(Play.View("Safe", 14, 1, aspect, ledge), K.X, TOP + K.Y + r * math.cos(math.rad(a)), r * math.sin(math.rad(a))), `{w}x{h}: a esteira não tapa a trilha do cofre a {a} graus`)
		end
		-- o placar aparece inteiro, na frente do arco (nada atravessa ele), e não tapa quem corre nem o jogo. Do outro lado da câmera, é o espelho
		for _, kind in Play.Kinds do
			for _, case in { { 1, 12.5 }, { 1, 16 }, { -1, 14 } } do
				local look = case[1]
				local view = Play.View(kind, case[2], look, aspect, ledge)
				local game = Play.Make(kind, 2)
				local spot = Sets.Board(game, {}, 4, aspect, look)
				local sx, sy, depth = onScreen(view, aspect, spot.X, spot.Y, spot.Z)
				local k = math.min(spot.K, Play.Fit(V.Board.W, depth, view.Fov, aspect))
				local tall = 2 * depth * math.tan(math.rad(view.Fov) / 2)
				local halfW, halfH = V.Board.W * k / 2 / (tall * aspect), V.Board.H * k / 2 / tall
				local name = string.format("%s %dx%d%s", kind, w, h, if look < 0 then " do outro lado" else "")
				t.check(sx - halfW > 0.02 and sx + halfW < 0.98, string.format("%s: o placar cabe de lado a lado (%.2f..%.2f)", name, sx - halfW, sx + halfW))
				local roof = if aspect < 1 then 0.165 elseif w <= 900 then 0.02 else 0.05 -- em pé, embaixo dos botões do alto da tela
				t.check(sy - halfH > roof and sy + halfH < 0.6, string.format("%s: e de cima a baixo (%.2f..%.2f)", name, sy - halfH, sy + halfH))
				t.check(halfW * 2 * w > 120, name .. ": e dá para ler")
				if aspect > 1 then
					t.check(sx - halfW > 0.12, name .. ": longe dos botões da esquerda da tela")
				end
				-- o poste sobe por trás dela: na frente, o braço dele cortava as letras
				if spot.StemX and spot.StemZ then
					local yaw, pitch = math.rad(view.Yaw), math.rad(-view.Pitch)
					local behind = ((spot.StemX - spot.X) * math.cos(yaw) + (spot.StemZ - spot.Z) * math.sin(yaw)) * math.cos(pitch) - 0.6 * math.sin(pitch)
					t.check(behind < -(V.Board.Thick + V.Board.Post[3]) / 2 * k, string.format("%s: o poste passa na frente do placar (%.2f)", name, behind))
					t.check(math.sqrt((spot.StemX + 2.5) ^ 2 + spot.StemZ ^ 2) < 9.95, name .. ": o pé do poste fica na beirada do palco")
					if aspect < 1 then -- em pé a placa toma a tela de lado a lado: o poste fica de fora, e o braço entra deitado, pelo lado
						local ex, ey = onScreen(view, aspect, spot.StemX, spot.Y - 0.6, spot.StemZ)
						t.check(math.abs(ex - 0.5) > 0.55 and math.abs(ey - sy) * h < 0.3 * math.abs(ex - sx) * w, string.format("%s: o braço entra deitado, pelo lado da tela (%.2f, %.2f)", name, ex, ey))
					end
				end
				-- a placa no mundo, virada para o olho
				local ex, ey, ez = eyeOf(view)
				local fx, fy, fz = ex - spot.X, ey - spot.Y, ez - spot.Z
				local flat = math.sqrt(fx * fx + fz * fz)
				local far = math.sqrt(flat * flat + fy * fy)
				for _, a in { -1, -0.5, 0, 0.5, 1 } do
					for _, b in { -1, 0, 1 } do
						local u, v = a * V.Board.W * k / 2, b * V.Board.H * k / 2
						local x, y, z = spot.X - fz / flat * u - fx / flat * fy / far * v, spot.Y + flat / far * v, spot.Z + fx / flat * u - fz / flat * fy / far * v
						-- ela vira para quem olha: a ponta de fora chega mais perto da câmera do que a conta de cima diz
						local px, py = onScreen(view, aspect, x, y, z)
						t.check(px > 0.012 and px < 0.988 and py > 0.01, string.format("%s: a ponta da placa sai da tela (%.2f, %.2f)", name, px, py))
						if kind == "Stack" and aspect > 1 then -- e, virada, ela inteira passa na frente do mastro: senão ele risca o primeiro número
							local B = S.Stack
							local across = u / math.max(1e-6, V.Board.W * k / 2) -- de -1 a 1 na largura
							if x < B.At[1] + 6.4 then
								t.check(z - V.Board.Thick * k > B.At[2] + 0.52, string.format("%s: o mastro passa na frente do placar (%.1f da largura, z %.2f)", name, across, z))
							end
						end
						if kind == "Stack" then -- o da PILHA! fica pendurado no guindaste, do lado: mais para fora que a asa de qualquer um
							t.check(x > reach(y, z) and x > -4 or z > 6.7, string.format("%s: a esteira não atravessa o placar (%.1f, %.1f, %.1f)", name, x, y, z))
						else
							t.check(x > reach(y, z), string.format("%s: a esteira não atravessa o placar (%.1f, %.1f, %.1f)", name, x, y, z))
							if look > 0 or view.Yaw == 0 then -- visto do lado de lá, o bico do tucano pode ficar na frente de um canto
								t.check(not hidden(view, x, y, z, 0.05), string.format("%s: nem fica na frente dele (%.1f, %.1f, %.1f)", name, x, y, z))
							end
						end
					end
				end
				local function clear(what, x, y, z)
					local px, py = onScreen(view, aspect, x, y, z)
					t.check(px < sx - halfW or px > sx + halfW or py < sy - halfH or py > sy + halfH, string.format("%s: o placar não tapa %s (%.2f, %.2f)", name, what, px, py))
				end
				clear("ele", V.RunX[kind], TOP + 5.4, 0)
				if WATCH[kind] then
					for _, at in WATCH[kind] do
						clear("a lona", at[1], TOP + (if kind == "Laser" then L.High else 1.4), at[2] * look)
					end
				elseif kind == "Slap" then
					for hole = 1, 6 do
						local x, z = Sets.Hole(hole)
						clear("a cabeça " .. hole, x, C.High[1] - 0.6, z)
					end
				elseif kind == "Safe" then
					for a = 0, 330, 30 do
						clear("a porta", K.X, TOP + K.Y + 3.4 * K.Size * math.cos(math.rad(a)), -3.4 * K.Size * math.sin(math.rad(a)))
					end
				elseif kind == "Stack" then
					for _, side in { -1, 0, 1 } do
						clear("a sacola", B.At[1] + side * (P.Stack.Reach + B.Wide / 2), B.Bed + B.Clear + B.High / 2, B.At[2])
					end
				end
			end
		end
	end
	---------------------------------------------------------------------
	-- o que a tela vai buscar existe: som, clipe, letra, e os modelos
	---------------------------------------------------------------------
	local Belt, Body, Toys = t.require("ReplicatedStorage/Shared/BeltClips"), t.require("ReplicatedStorage/Shared/BodyClips"), t.require("ReplicatedStorage/Shared/TreadmillToys")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	for _, kind in NEW do
		t.check(S.Cues[kind] ~= nil, kind .. ": sem acontecimentos")
		for what, cue in S.Cues[kind] do
			if cue.Sound then
				t.check(Config.Sounds[cue.Sound[1]] ~= nil and Config.Sounds[cue.Sound[1]] ~= "", `{kind} {what}: o som {cue.Sound[1]} não existe ou é mudo`)
				t.check(cue.Sound[2] <= 0.4, `{kind} {what}: toque curto e baixo ({cue.Sound[2]})`)
			end
			for _, clip in (if type(cue.Clip) == "table" then cue.Clip else { cue.Clip }) do
				t.check(Belt[clip] ~= nil or Body[clip] ~= nil or (Body.Clips and Body.Clips[clip] ~= nil), `{kind} {what}: o clipe {clip} não existe`)
			end
		end
		for seed = 1, 12 do -- e todo acontecimento que o jogo solta tem o que fazer
			local game = Play.Make(kind, seed)
			for _, cue in Sets.Cues(game, clumsy(game, seed)) do
				t.check(S.Cues[kind][cue.What] ~= nil, `{kind}: ninguém trata o {cue.What}`)
			end
		end
	end
	for _, lang in { "pt", "en" } do
		for _, key in { "HOP", "CATCH", "LASER", "SAFE", "SLAP", "STACK", "PERFECT", "RECORD" } do
			local word = Strings[lang]["TREAD_PLAY_" .. key]
			t.check(Toys.Has(word) and V.Board.Room / Toys.Text(word, V.Word).Width * V.Word.Tall > 0.8, lang .. ": falta letra no placar, ou fica miúda: " .. word)
		end
	end
	local rows = t.readFile("avenida/art/blender/out/models.json")
	for _, name in { "JogoBueiro", "JogoCabecas", "JogoCaminhao", "JogoCofre", "JogoFocinho", "JogoGuindaste", "JogoLente", "JogoPilar", "JogoPonteiro", "JogoPorta", "JogoSacola", "JogoTampa", "JogoTrava", "QuadroJogos" } do
		t.check(Config.Models[name] ~= nil and rows:find('"' .. name .. '"', 1, true) ~= nil, name .. ": falta no Config.Models ou no models.json")
	end
	-- a tela nunca oferece o quadro de onde o servidor recusa
	t.check(Config.FX.TreadmillMenu.Reach < P.Pick.Near, "o alcance do quadro na tela é menor que o do servidor")
	-- ninguém tocou em nada: o jogo vai embora sozinho
	for _, kind in Play.Kinds do
		t.check(near(Play.EndsAt(Play.Make(kind, 5), {}), P.Idle), kind .. ": sem nenhum toque, acaba no Idle")
	end

	-- o braço do poste acaba nas costas da placa: encosta nela e nunca fura a frente, venha de onde vier
	for _, k in { 0.4, 0.55, 0.8, 1 } do
		for _, along in { -1, -0.7, -0.3, 0, 0.3, 0.7, 1 } do
			local tip = Sets.Grip(k, along) + V.Board.Post[3] / 2 * math.sqrt(1 - along * along)
			t.check(tip < -0.12 * k - 0.05 and tip > -(0.12 + V.Board.Thick) * k, `o braço encosta na placa sem furar ({k}, {along}: {tip})`)
		end
	end
	-- CHINELADA!: quem sai do bueiro olha para cima, para ele: o olho não fica escondido embaixo da aba do quepe na câmera de cima
	for _, thing in { "PolBigode", "PolCoxinha", "PolLurdinha", "PolNovato", "PolMagrela", "CaraCaramelo" } do
		local rows = Toys.Rows(thing)
		local down = math.rad(-V.Camera.Slap.Pitch)
		local eyes, brim = {}, nil
		for _, piece in rows do
			if near(piece.Size[1], 0.2) or thing == "CaraCaramelo" and near(piece.Size[1], 0.36) then
				table.insert(eyes, piece.At)
			elseif near(piece.Size[2], 0.14) and piece.Shape == "Block" then
				brim = piece
			end
		end
		t.eq(#eyes, 2, thing .. ": dois olhos")
		for _, at in eyes do
			t.check(at[3] < 0, thing .. ": o rosto olha para a frente")
			if brim then -- a ponta da aba, na linha do olho até a câmera
				local a = math.rad(brim.At[4])
				local y, z = brim.At[2] + brim.Size[3] / 2 * math.sin(a), brim.At[3] - brim.Size[3] / 2 * math.cos(a)
				t.check((y - at[2]) * math.cos(down) - (at[3] - z) * math.sin(down) > 0.12, thing .. ": a aba não tapa o olho")
			end
		end
	end
	-- o porco-cofre fica na frente do arco da esteira: nada dela passa pela porta (por fora dela, os corrimãos podem abraçar o cofre)
	for y = TOP + K.Y - 2.8 * K.Size, TOP + K.Y + 2.8 * K.Size, 0.1 do
		local wide = math.sqrt(math.max(0, (2.8 * K.Size) ^ 2 - (y - TOP - K.Y) ^ 2))
		for z = 0, wide, 0.1 do
			t.check(reach(y, z) <= K.X, string.format("a esteira não atravessa a porta (y %.1f, z %.1f: %.1f)", y, z, reach(y, z)))
		end
	end
end
