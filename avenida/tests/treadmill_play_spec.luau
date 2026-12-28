-- Os mini-jogos da esteira (Shared/TreadmillPlay): a mesma semente dá o mesmo jogo, dá para acertar tudo, segurar o botão não ganha, e o prêmio tem teto
return function(t)
	local Play = t.require("ReplicatedStorage/Shared/TreadmillPlay")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local P, V = Config.TreadmillPlay, Config.FX.TreadmillPlay

	local function near(a, b)
		return math.abs(a - b) < 1e-6
	end

	for seed = 1, 400 do
		for _, kind in { "Hop", "Catch" } do
			local g, same = Play.Make(kind, seed), Play.Make(kind, seed)
			t.eq(#g.Items, #same.Items)
			for i, item in g.Items do
				t.check(item.At == same.Items[i].At and item.Thing == same.Items[i].Thing and item.Lane == same.Items[i].Lane, "a mesma semente tem de dar o mesmo jogo")
			end
			-- começa depois do 3, 2, 1 (a primeira já sai do painel com o "1" na tela) e dura de 20 a 25 s com a festa
			t.check(g.Items[1].At >= P.Beat * 3 + 0.8 and g.Items[1].At - P.Fly > 0, "a primeira coisa não pode atropelar o 3, 2, 1")
			t.check(g.Length > 19.8 and g.Length < 25, kind .. ": duração " .. g.Length)
		end
	end

	-- PULA!: começa no cone, o caramelo dorme Naps vezes (nunca no começo), nunca duas iguais seguidas, o pulo inteiro cabe entre uma e outra, e acelera
	for seed = 1, 400 do
		local g = Play.Make("Hop", seed)
		t.eq(#g.Items, P.Hop.Count)
		t.eq(g.Good, P.Hop.Count)
		t.eq(g.Items[1].Thing, "Cone")
		t.check(g.Items[2].Thing ~= "Caramelo", "o caramelo, só depois de aprender")
		local dogs, kinds, count = 0, {}, 0
		for i, item in g.Items do
			dogs += if item.Thing == "Caramelo" then 1 else 0
			count += if kinds[item.Thing] then 0 else 1
			kinds[item.Thing] = true
			if i > 1 then
				t.check(item.Thing ~= g.Items[i - 1].Thing, "duas iguais seguidas")
				t.check(item.At - g.Items[i - 1].At > P.Hop.Cooldown + 0.2, "não dá tempo de pular de novo")
			end
		end
		t.eq(dogs, P.Hop.Naps)
		t.check(count >= 4, "variedade: " .. count)
		local n = #g.Items
		t.check(g.Items[n].At - g.Items[n - 3].At < g.Items[4].At - g.Items[1].At - 0.6, "o ritmo acelera")
		-- na hora certa, todos; ninguém tocou, nenhum
		local presses = {}
		for _, item in g.Items do
			t.check(Play.Accept(g, presses, item.At - 0.2, 0), "o toque na hora vale")
		end
		for _, item in g.Items do
			t.eq(Play.Judge(g, item, presses), "Hit")
			t.eq(Play.Judge(g, item, {}), "Miss")
		end
	end
	-- cedo ou tarde demais não vale; a beirada vale
	local g = Play.Make("Hop", 7)
	local first = g.Items[1]
	for _, case in { { -P.Hop.Early - 0.01, "Miss" }, { -P.Hop.Early + 0.001, "Hit" }, { P.Hop.Late - 0.001, "Hit" }, { P.Hop.Late + 0.01, "Miss" } } do
		t.eq(Play.Judge(g, first, { { T = first.At + case[1], V = 0 } }), case[2])
	end
	-- segurar o botão (um toque a cada pulo) quase nunca dá PERFEITO!
	local lucky = 0
	for seed = 1, 400 do
		local game = Play.Make("Hop", seed)
		local presses, all = {}, true
		for k = 0, 400 do
			Play.Accept(game, presses, k / 30, 0)
		end
		t.check(#presses <= math.ceil(game.Length / P.Hop.Cooldown) + 1, "segurar o botão não pode virar metralhadora")
		for _, item in game.Items do
			all = all and Play.Judge(game, item, presses) == "Hit"
		end
		lucky += if all then 1 else 0
	end
	t.check(lucky / 400 < 0.2, "segurar o botão deu PERFEITO! em " .. lucky .. " de 400")

	---------------------------------------------------------------------
	-- martelar não é jogar: o pulo no vazio demora mais para sair outro. Medido em muitos sorteios, em todo ritmo de martelar
	---------------------------------------------------------------------
	do
		local SEEDS = 240
		local function share(kind, press)
			local sum, top = 0, 0
			for seed = 1, SEEDS do
				local g, presses = Play.Make(kind, seed), {}
				press(g, presses, seed)
				local part = Play.Tally(g, presses, g.Length + 5).Hits / Play.Top(kind)
				sum, top = sum + part, math.max(top, part)
			end
			return sum / SEEDS, top
		end
		for _, kind in { "Hop", "Laser" } do
			local W = P[kind]
			local span = W.Early + W.Late
			-- quem tenta de verdade, com a mão bem ruim: erra a hora por até um terço de segundo para cada lado, sem viés
			local clumsy = share(kind, function(g, presses, seed)
				for i, item in g.Items do
					local off = ((seed * 7919 + i * 104729) % 1000 / 1000 - 0.5) * 0.66
					Play.Accept(g, presses, item.At - W.Early + span / 2 + off, item.Lane)
				end
			end)
			t.check(clumsy > 0.62, string.format("%s: quem tenta com a mão ruim ainda acerta a maioria (%.2f)", kind, clumsy))
			for _, rate in { 60, 30, 10, 6, 4, 2.5, 1.4 } do
				for _, swap in if kind == "Laser" then { false, true } else { false } do
					local mean, top = share(kind, function(g, presses, seed)
						local n = 0
						for at = (seed % 17) / 17 / rate, g.Length, 1 / rate do
							n += 1
							Play.Accept(g, presses, at, if kind == "Hop" then 0 elseif swap and n % 2 == 0 then -1 else 1)
						end
					end)
					local name = string.format("%s martelado %g por segundo%s", kind, rate, if swap then ", trocando" else "")
					t.check(mean < 0.45, string.format("%s: acerta pouco (%.2f)", name, mean))
					t.check(mean < clumsy * 0.7, string.format("%s: bem menos que a mão ruim (%.2f de %.2f)", name, mean, clumsy))
					t.check(top < P.Medals[2], string.format("%s: nunca chega na prata (%.2f)", name, top))
				end
			end
			-- e quem errou de boa-fé não paga em dobro: pulou cedo demais, ou um tiquinho atrasado, a coisa seguinte sempre dá para salvar
			for seed = 1, 40 do
				local g = Play.Make(kind, seed)
				for i = 1, #g.Items - 1 do
					local this, after = g.Items[i], g.Items[i + 1]
					for _, off in { -W.Early - 0.3, -W.Early - 0.02, W.Late + 0.02, W.Late + 0.15 } do
						local presses = {}
						t.check(Play.Accept(g, presses, this.At + off, this.Lane), kind .. ": o pulo errado sai")
						t.check(Play.Accept(g, presses, after.At + W.Late - 0.02, after.Lane), string.format("%s: errou por %.2f e não deu para salvar o seguinte (semente %d, %d)", kind, off, seed, i))
					end
				end
			end
			-- no vazio, o outro pulo só sai em Lost; no que valeu, em Cooldown
			local g = Play.Make(kind, 3)
			local first = g.Items[1]
			local presses = {}
			t.check(Play.Accept(g, presses, first.At - W.Early - 0.5, first.Lane), "no vazio")
			t.check(not Play.Accept(g, presses, first.At - W.Early - 0.5 + W.Lost - 0.02, first.Lane), kind .. ": cedo para outro")
			t.check(Play.Accept(g, presses, first.At - W.Early - 0.5 + W.Lost + 0.01, first.Lane), kind .. ": agora sai")
			presses = {}
			t.check(Play.Accept(g, presses, first.At - 0.2, first.Lane) and Play.Accept(g, presses, first.At - 0.2 + W.Cooldown + 0.01, first.Lane), kind .. ": o que valeu descansa o de sempre")
		end
	end

	-- PEGA!: dá para pegar tudo trocando uma faixa por vez, e quem pega tudo nunca leva boleto; parado no meio leva
	local bumped, still = 0, 0
	for seed = 1, 400 do
		local game = Play.Make("Catch", seed)
		t.eq(game.Good, P.Catch.Lines * P.Catch.Line + P.Catch.Rows - P.Catch.Lines)
		local presses, lane, bills = {}, 0, 0
		for i, item in game.Items do
			t.check(math.abs(item.Lane) <= 1, "faixa que não existe")
			bills += if item.Bad then 1 else 0
			if not item.Bad and item.Lane ~= lane then
				t.eq(math.abs(item.Lane - lane), 1, "de uma faixa para a do lado")
				t.check(Play.Accept(game, presses, item.At - 0.3, item.Lane), "a troca vale")
				lane = item.Lane
			end
		end
		t.eq(bills, P.Catch.Bills)
		for _, item in game.Items do
			t.eq(Play.Judge(game, item, presses), if item.Bad then "Clear" else "Hit")
			if Play.Judge(game, item, {}) == "Miss" and item.Bad then
				bumped += 1
			elseif not item.Bad and Play.Judge(game, item, {}) == "Hit" then
				still += 1
			end
		end
		t.check(still < game.Good * seed, "parado não pega tudo")
		t.check(Play.Tally(game, {}, 1e4).Hits <= game.Good * 0.5, "parado no meio leva metade")
	end
	t.check(bumped > 200, "o boleto tem de passar pelo meio também")

	-- toque estragado, fora do jogo, fora de ordem, pulando faixa ou repetido não entra
	local c = Play.Make("Catch", 3)
	for _, bad in { { 0 / 0, 1 }, { 1, 0 / 0 }, { "1", 1 }, { 1, "1" }, { -1, 1 }, { c.Length + 1, 1 }, { 1, 2 }, { 1, 0 }, { 1, 0.5 }, { math.huge, 1 }, { 1, nil } } do
		local list = {}
		t.check(not Play.Accept(c, list, bad[1], bad[2]) and #list == 0, "toque ruim entrou: " .. tostring(bad[1]) .. ", " .. tostring(bad[2]))
	end
	local list = {}
	t.check(Play.Accept(c, list, 4, 1) and not Play.Accept(c, list, 3.9, 0) and not Play.Accept(c, list, 5, -1), "fora de ordem ou pulando faixa")
	t.eq(Play.LaneAt(list, 4), 0)
	t.eq(Play.LaneAt(list, 4 + P.Catch.Step + 0.001), 1)
	for k = 1, 500 do
		Play.Accept(c, list, 4 + k * 0.01, k % 2)
	end
	t.check(#list <= P.Most, "toques demais")

	-- o prêmio: acertar tudo dá Hit + Perfect, que é menos de 10% do que se corre entre um jogo e outro
	for _, kind in { "Hop", "Catch" } do
		local game = Play.Make(kind, 11)
		local each, perfect = Play.Worth(game)
		t.check(near(each * game.Good + perfect, P.Hit + P.Perfect), "o prêmio inteiro")
	end
	t.check((P.Hit + P.Perfect) / P.Every[1] <= 0.1 + 1e-9, "no máximo 10% a mais")

	-- a hora do próximo: sair e voltar não adianta
	t.eq(Play.NextAt(100, nil, 0.5), 100 + P.First)
	t.eq(Play.NextAt(100, 95, 0), 95 + P.Every[1])
	t.eq(Play.NextAt(100, 95, 1), 95 + P.Every[2])
	t.eq(Play.NextAt(200, 95, 1), 200 + P.First)

	-- o atributo vai e volta; texto estragado não vira jogo
	local call = Play.Decode(Play.Encode(12, "Catch", 2147483646, 1766600000.125))
	t.check(call.Id == 12 and call.Kind == "Catch" and call.Seed == 2147483646 and near(call.Start, 1766600000.125), "vai e volta")
	for _, bad in { "", "1;Hop;2", "x;Hop;2;3", "1;Dance;2;3", 5 } do
		t.eq(Play.Decode(bad), nil)
	end
	t.eq(Play.Decode(nil), nil)

	-- 3, 2, 1
	t.check(Play.Count(-0.1) == nil and Play.Count(0) == 3 and Play.Count(P.Beat + 0.01) == 2 and Play.Count(P.Beat * 3 - 0.01) == 1 and Play.Count(P.Beat * 3) == nil, "3, 2, 1")

	-- o caminho: sai de dentro do painel, chega no pé dele na hora, no chão, sem pular de lugar; a faixa de pedestre é o tempo que vale
	local item = { At = 5, Thing = "Cone", Lane = 0, Bad = false }
	t.check(near(Play.Way(5, item, 2.5).X, 2.5) and near(Play.Way(5 - P.Fly, item, 2.5).X, V.From), "as pontas do caminho")
	t.eq(Play.Way(5, item, 2.5).Y, 0)
	local last = Play.Way(5 - P.Fly, item, 2.5)
	for k = 1, 200 do
		local way = Play.Way(5 - P.Fly + k * P.Fly / 200, item, 2.5)
		t.check(way.X > last.X and math.abs(way.Y - last.Y) < 0.2 and way.Y >= -1e-9 and way.Landed >= last.Landed, "o caminho é contínuo")
		last = way
	end
	t.eq(last.Landed, #V.Bounce)
	local a, b = Play.Zone(g)
	t.check(near(Play.Way(5 - P.Hop.Early, item, g.RunX).X, a) and near(Play.Way(5 + P.Hop.Late, item, g.RunX).X, b), "a faixa é o tempo que vale")
	t.check(a > Config.PlotLook.Treadmill.Belt.X0 + 1 and b < Config.PlotLook.Treadmill.Belt.X1, "e cabe na lona")

	-- a lona segura no lugar, mais forte quanto mais longe, para os dois lados
	t.eq(Play.Pull(0), 0)
	t.check(Play.Pull(1) == -Play.Pull(-1) and math.abs(Play.Pull(1)) > math.abs(Play.Pull(0.5)) and math.abs(Play.Pull(50)) <= V.PullMax + 1e-9, "a força da lona")

	-- a câmera, dos dois lados e em toda tela: a conta é toda no frame da esteira (o que tem em volta é o desenho que confere, com uma linha até a
	-- câmera); longe demais ou em primeira pessoa fica como está
	for _, kind in { "Hop", "Catch" } do
		for _, far in { 2.5, 8, 12.5, 16, 26 } do
			for _, aspect in { 2.16, 16 / 9, 4 / 3, 0.46 } do
				for _, side in { 1, -1 } do
					for _, ledge in { 1, 0.82, 0.72 } do
						local view = Play.View(kind, far, side, aspect, ledge)
						t.check(view.Far >= V.Camera.Near and view.Far <= V.Camera.Most, "a distância")
						t.check(near(math.abs(view.Yaw), Play.Spot(kind, aspect).Yaw) and view.Yaw * side >= 0 and view.Pitch < 0 and view.Fov >= 40 and view.Fov <= 70, "o lado e a lente")
						-- o meio da tela é o centro dela; em cima do que mora embaixo na tela cabem os pés dele e o meio da faixa de pedestre, com ele
						-- ainda inteiro na tela e no lugar em que as coisas nascem
						t.check(near(Play.Height(view, view.X, view.Y, view.Z), 0.5), "o centro da tela")
						t.check(Play.Height(view, V.RunX[kind], 0, 0) < ledge + 0.02, kind .. ": os pés atrás da barra")
						if kind == "Hop" then
							local a, b = Play.Zone(g)
							t.check(Play.Height(view, (a + b) / 2, 0, side * ((V.Cross.Bars - 1) / 2 * V.Cross.Step + V.Cross.Width / 2)) < ledge + 0.02, "a faixa atrás da barra")
						end
						t.check(Play.Height(view, V.RunX[kind], V.Tall, 0) > 0.28 and Play.Height(view, V.From, V.High, 0) > 0.12, kind .. ": a cabeça ou o painel saem por cima")
					end
				end
			end
		end
		t.check(Play.View(kind, 12.5, 1, 16 / 9).Y == V.Camera[kind].Y, "sem nada embaixo, a câmera não desce")
		t.check(Play.View(kind, V.Camera.Far + 1, 1, 1.7) == nil and Play.View(kind, 0.5, 1, 1.7) == nil, "de longe ou em primeira pessoa, nada muda")
	end

	-- gente parada na frente da câmera: em cima da lona e, no PULA!, do lado em que a câmera está; do outro lado e longe, ninguém some
	for _, side in { 1, -1 } do
		for _, case in {
			{ "Hop", 16 / 9, 2, 0, true }, { "Hop", 16 / 9, 2, 5, true }, { "Hop", 16 / 9, 7, 4, true }, { "Hop", 16 / 9, 2, -4, false }, { "Hop", 16 / 9, 2, 9, false }, { "Hop", 16 / 9, 9, 4, false }, { "Hop", 16 / 9, -6, 3, false },
			{ "Catch", 16 / 9, 2, 0, true }, { "Catch", 16 / 9, 7, 1, true }, { "Catch", 16 / 9, 2, 4, false }, { "Catch", 16 / 9, 2, -4, false }, { "Hop", 0.46, 7, 1, true }, { "Hop", 0.46, 2, 4, true }, { "Hop", 0.46, 2, -4, false },
		} do
			t.check(Play.InTheWay(case[1], case[2], side, case[3], case[4] * side) == case[5], `{case[1]} {case[2]}: quem está em {case[3]}, {case[4]}`)
		end
	end

	-- o placar: tudo que se escreve nele tem desenho, nos dois idiomas, e cabe entre a moldura; a palavra e o 3, 2, 1 lado a lado, sem se encostar
	local Toys, Sets = t.require("ReplicatedStorage/Shared/TreadmillToys"), t.require("ReplicatedStorage/Shared/TreadmillSets")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local B = V.Board
	local function span(shape, fat: number, x: number, fit: number): (number, number)
		local left, right = math.huge, -math.huge
		for _, glyph in shape.Glyphs do
			t.check(#glyph.Rows > 0, "letra vazia")
			for _, piece in glyph.Rows do
				left, right = math.min(left, x + (glyph.X + piece.At[1] - fat / 2) * fit), math.max(right, x + (glyph.X + piece.At[1] + fat / 2) * fit)
			end
		end
		return left, right
	end
	t.check(B.Room <= B.W - 2 * B.Rim and V.Word.Tall + V.Word.Fat < B.H - 2 * B.Rim + 0.05 and V.Score.Tall + V.Score.Fat < B.H - 2 * B.Rim + 0.05, "as letras entram na moldura")
	local three = Toys.Text("3", V.Digit)
	for _, lang in { "pt", "en" } do
		for _, key in { "TREAD_PLAY_HOP", "TREAD_PLAY_CATCH", "TREAD_PLAY_PERFECT" } do
			local word = Strings[lang][key]
			t.check(Toys.Has(word), "sem letra para " .. word)
			local shape = Toys.Text(word, V.Word)
			t.check(#shape.Glyphs == #word, word)
			local left, right = span(shape, V.Word.Fat, 0, 1)
			t.check(math.abs(left + right) < 0.02 and math.abs(right - left - shape.Width) < 0.02, word .. " não está no meio")
			t.check(math.min(1, B.Room / shape.Width) * V.Word.Tall > 0.85, word .. " fica miúda")
			if key ~= "TREAD_PLAY_PERFECT" then
				local at, beside = Toys.Beside(shape.Width, three.Width, V.Digit.Space)
				local a, b = span(shape, V.Word.Fat, at, 1)
				local c, d = span(three, V.Digit.Fat, beside, 1)
				t.check(a >= -B.Room / 2 - 0.02 and d <= B.Room / 2 + 0.02 and math.abs(a + d) < 0.02 and c - b > 0.3, `{word} 3: não cabe no placar ({a} a {b}, {c} a {d})`)
			end
		end
	end
	for good = 1, 24 do
		for hits = 0, good do
			local score = hits .. "/" .. good
			t.check(Toys.Has(score) and Toys.Text(score, V.Score).Width <= B.Room, "a conta não cabe: " .. score)
		end
	end
	t.check(Toys.Has("0123456789/") and not Toys.Has("ÇÃO") and not Toys.Has(""), "Has")
	local plate, bulbs = Toys.Board(B)
	t.check(#plate == 9 and #bulbs == 2 * (B.Bulbs[1] + B.Bulbs[2]), "a placa e as lâmpadas")
	for n, bulb in bulbs do -- na ordem, em volta: cada uma perto da outra
		local after = bulbs[n % #bulbs + 1]
		t.check(math.abs(math.abs(bulb.At[1]) - (B.W - B.Rim) / 2) < 1e-6 or math.abs(math.abs(bulb.At[2]) - (B.H - B.Rim) / 2) < 1e-6, "lâmpada fora da moldura")
		t.check(math.sqrt((bulb.At[1] - after.At[1]) ^ 2 + (bulb.At[2] - after.At[2]) ^ 2) < 1.4, "as lâmpadas correm em volta")
	end

	-- onde ele fica na tela, dos dois lados e no celular: inteiro, sem tapar a cabeça de quem corre nem o lugar de onde as coisas saem
	for _, kind in { "Hop", "Catch" } do
		for _, case in { { 2.16, 0.82 }, { 2.16, 0.72 }, { 16 / 9, 0.82 }, { 4 / 3, 0.82 }, { 0.46, 0.8 } } do
			for _, far in { 12.5, 16 } do
				local aspect = case[1]
				local view = Play.View(kind, far, 1, aspect, case[2])
				local place = Sets.Board(Play.Make(kind, 3), {}, 4, aspect, 1)
				local spot = { place.X, place.Y - Config.PlotLook.Treadmill.Belt.Top, place.Z } -- x, altura acima da lona e z
				local at, depth = Play.Height(view, spot[1], spot[2], spot[3])
				local lens = 2 * depth * math.tan(math.rad(view.Fov) / 2)
				local k = math.min(place.K, Play.Fit(B.W, depth, view.Fov, aspect))
				local high, wide = B.H * k / lens / 2, B.W * k / lens / aspect / 2
				local yaw, pitch = math.rad(math.abs(view.Yaw)), math.rad(math.abs(view.Pitch))
				local x = 0.5 + ((spot[1] - view.X) * math.sin(yaw) - (spot[3] - view.Z) * math.cos(yaw)) / (lens * aspect)
				local name = `{kind} {aspect} {case[2]} {far}`
				-- girado para a câmera, a ponta dele não entra no painel (os enfeites ficam do -4 para a frente) nem no meio da lona
				t.check(math.abs(spot[3]) - B.W * k / 2 * math.cos(yaw) > 3 or spot[1] - B.W * k / 2 * math.sin(yaw) > -4 and spot[2] - B.H / 2 > 4.3, name .. ": o placar entra no painel")
				-- o alto do poste, atrás da placa para quem olha (senão o braço passa na frente das letras)
				local behind = ((place.StemX - spot[1]) * math.cos(yaw) + (place.StemZ - spot[3]) * math.sin(yaw)) * math.cos(pitch) - 0.6 * math.sin(pitch)
				t.check(behind < -(B.Thick + B.Post[3]) / 2 * k, `{name}: o poste passa na frente do placar ({behind})`)
				-- a luz de noite do palco (NightSpot, no meio da esteira, 6,3 acima da âncora) também: colada na frente da placa, ela faz uma mancha
				local spotlight = ((-2.5 - spot[1]) * math.cos(yaw) - spot[3] * math.sin(yaw)) * math.cos(pitch) + (6.3 - Config.PlotLook.Treadmill.Belt.Top - spot[2]) * math.sin(pitch)
				t.check(spotlight < -(B.Thick / 2 + 0.1) or math.abs(spot[3]) > 5, `{name}: a luz do palco fica na frente do placar ({spotlight})`)
				t.check(2 * wide > (if aspect < 1 then 0.8 else 0.15) and at - high > 0.02 and x - wide > 0.02 and x + wide < 0.98, name .. ": o placar sai da tela")
				local head, near_ = Play.Height(view, V.RunX[kind], V.Tall, 0)
				local side = 0.5 + ((V.RunX[kind] - view.X) * math.sin(yaw) + view.Z * math.cos(yaw)) / (2 * near_ * math.tan(math.rad(view.Fov) / 2) * aspect)
				t.check(at + high < head or x + wide < side - 0.02, name .. ": o placar tapa a cabeça dele")
				t.check(1.2 * V.Word.Tall * k / lens > 0.04, name .. ": letra miúda")
			end
		end
	end

	-- as coisas: todas têm modelo ou peças, nada entra na lona no caminho e o caramelo fica deitado quietinho
	local made: { [string]: boolean } = {}
	for _, kind in { "Hop", "Catch" } do
		for seed = 1, 40 do
			for n, thing in Play.Make(kind, seed).Items do
				made[thing.Thing] = true
				local runX = if kind == "Hop" then V.RunX.Hop else V.RunX.Catch
				for k = 0, 40 do
					local now = thing.At - P.Fly * (1 - k / 40)
					local at = Toys.Place(thing, Play.Way(now, thing, runX), n, now, 1)
					t.check(#at == 6 and at[1] >= V.From - 1e-6 and at[1] <= runX + 1e-6 and at[2] > -0.1 and at[2] < 5, thing.Thing .. ": fora do caminho")
					t.check(math.abs(at[3]) <= P.Catch.Lane + 1e-9, "faixa")
				end
			end
		end
	end
	for thing in made do
		t.check(#Toys.Rows(thing) > 0 and (Toys.Models[thing] == nil or Config.Models[Toys.Models[thing].Model] ~= nil), thing .. ": modelo que não existe")
	end
	for _, thing in { "Cone", "Chinelo", "Banana", "Pneu", "Siri", "Caramelo", "Nota", "Coxinha", "Pastel", "Moeda", "Boleto" } do
		t.check(made[thing], thing .. " nunca aparece")
	end
	for _, piece in Toys.Rows("Boleto") do
		t.check(math.abs(piece.At[1]) + piece.Size[1] / 2 < 1.05, "o boleto é da largura de uma faixa")
	end
	t.eq(Toys.Rows("Boleto")[1].Size[1], Toys.Rows("Boleto")[1].Size[1]) -- fazer duas vezes não encolhe o desenho
	local once, twice = Toys.Rows("Boleto"), Toys.Rows("Boleto")
	for i, piece in once do
		t.check(near(piece.Size[1], twice[i].Size[1]) and near(piece.At[2], twice[i].At[2]), "o boleto muda de tamanho")
	end

	-- o corpo: os clipes novos usam as juntas que o BodyAnim conhece, em ordem, e o pulinho cabe entre um pulo e outro
	local Belt, Body = t.require("ReplicatedStorage/Shared/BeltClips"), t.require("ReplicatedStorage/Shared/BodyClips")
	local joints: { [string]: boolean } = {}
	for _, clip in Body.Clips do
		for _, key in clip.Keys or {} do -- (os clipes dos guardas e dos atendentes só têm quadros quando alguém os toca)
			for joint in key.Pose do
				joints[joint] = true
			end
		end
	end
	for name, clip in Belt do
		t.check(Body.Clips[name] == nil, name .. " já existe no BodyClips")
		local before = -1
		for _, key in clip.Keys do
			t.check(key.T > before, name .. ": fora de ordem")
			before = key.T
			for joint, pose in key.Pose do
				t.check(joints[joint] and (#pose == 3 or #pose == 6), name .. ": " .. joint)
			end
		end
		t.check(near(clip.Keys[1].T, 0) and near(before, clip.Length), name .. ": a ponta")
	end
	t.check(Belt.BeltHop.Length <= P.Hop.Cooldown and Body.Clips.Escaped ~= nil, "o pulinho cabe")
end
