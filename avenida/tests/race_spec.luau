-- A corrida do camburão (Shared/RaceRules, Config.Race): a hora, as contagens, a largada por vez, a arrancada, as garrafinhas, a chegada, o prêmio e o
-- recorde do dia
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/RaceRules")
	local A = t.require("ReplicatedStorage/Shared/ArmoredRules")
	local T = t.require("ReplicatedStorage/Shared/TreadmillRules")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local C = Config.Race
	local LONG = C.From - C.To
	local SLOW, FAST = T.Speed(0), T.Speed(Config.Treadmill.MaxLevel)
	local HALF = 1800 -- de meia em meia hora (pedido do dono, 27/12/2026; antes, de 10 em 10 minutos)
	local BASE = 1.7e9 - 1.7e9 % HALF + 600 -- a volta de 10 minutos em que ela cai: o carro-forte aos 150, ela aos 450, o clima aos 570
	local function part(name: string, run: () -> ())
		local ok, err = pcall(run)
		t.check(ok, name .. ": " .. tostring(err))
	end
	local function near(a: number, b: number, tol: number, what: string)
		t.check(math.abs(a - b) <= tol, string.format("%s: esperado %.3f, veio %.3f", what, b, a))
	end

	part("a hora: de meia em meia hora, no meio do caminho entre dois carros-fortes, e sempre a próxima", function()
		t.eq(C.Every, HALF, "pedido do dono: de 30 em 30 minutos")
		t.eq(C.Offset, 1050, "aos 17min30 e aos 47min30 de cada hora")
		t.eq(C.Every % Config.Armored.Every, 0, "o carro-forte continua no horário dele")
		t.eq(C.Every % Config.Clima.Every, 0, "e o clima também")
		t.eq(R.Next(0), 1050)
		t.eq(R.Next(1050), 2850, "na hora, a próxima é daqui a meia hora")
		for _, now in { BASE, BASE + 449.99, BASE + 123.7, BASE + 599.5, BASE - 590, BASE + 1200 } do
			local at = R.Next(now)
			t.check(at > now and at - now <= HALF)
			t.eq((at - C.Offset) % HALF, 0)
		end
		t.eq(R.At(BASE + 449.9), nil, "antes da hora não tem corrida")
		t.eq(R.At(BASE + 450), BASE + 450)
		t.eq(R.At(BASE + 450 + R.Long() - 0.1), BASE + 450)
		t.eq(R.At(BASE + 450 + R.Long()), nil)
		t.eq(R.At(BASE + 450 + 600), nil, "dez minutos depois não tem outra")
		t.eq(R.At(BASE + 450 + 1200), nil, "nem vinte")
		t.eq(R.At(BASE + 450 + HALF), BASE + 450 + HALF, "a seguinte é meia hora depois")
		-- a placa da praça e o celular do jogo: a contagem inteira, de 30:00 para baixo, cabe em cinco letras
		local seen = {}
		for left = 0, HALF do
			local text = R.Clock(R.Eta(BASE + 450 - left, BASE + 450))
			t.check(#text <= 5, text)
			seen[text] = true
		end
		t.check(seen["30:00"] and seen["29:59"] and seen["10:00"] and seen["9:59"] and seen["1:00"] and seen["0:01"], "30:00, 29:59 ... 0:01")
		-- no sábado o robô gigante toma a vez de um carro-forte em cada três: a corrida nunca vem na volta dele, com todo mundo ainda na arena
		local robo = Config.Robo
		t.eq(HALF, robo.Every * robo.Turn, "ele também é de meia em meia hora")
		t.check((C.Offset - robo.Offset) % HALF >= 600 and (robo.Offset - C.Offset) % HALF >= 600, "um longe do outro")
	end)

	-- os três eventos do relógio, com tudo que cada um põe na tela: o aviso, a duração e a sobra. Os números vêm do Config
	part("a corrida, o clima maluco e o carro-forte nunca se encostam", function()
		local F, W = Config.Armored, Config.Clima
		-- quanto o carro-forte fica na rua, do portão até sumir (a viagem inteira, passo a passo)
		local function trip(gap: number?): number
			local run, now = A.New(0), 0
			repeat
				now += 0.1
			until A.Tick(run, 0.1, now, gap) == "gone" or now > 700
			return now
		end
		-- com alguém na frente dele o caminho inteiro, ele ainda some antes de a perua chegar: ninguém segura o carro-forte até a largada
		t.check(trip(3) <= F.Out, "o teto do carro-forte: " .. trip(3))
		t.check(F.Offset + F.Out + 20 <= C.Offset % F.Every, "20 s de folga")
		local spans = {
			{ "corrida", C.Offset - C.Card, C.Offset + C.Line + C.Count + C.Limit + C.Podium.Wait + C.Podium.Time + C.Fold, C.Every },
			{ "clima", W.Offset - W.Warn, W.Offset + W.Long, W.Every },
			{ "carro-forte", F.Offset - F.Warn, F.Offset + trip(nil), F.Every },
		} :: { any }
		t.eq(spans[1][3], C.Offset + R.Long(), "o Long conta tudo: a cena, o 3, 2, 1, os 90 s, o pódio e o murchar")
		for i, one in spans do
			t.check(one[3] - one[2] < 600, one[1])
			for j, other in spans do
				for turn = -8, 8 do -- o mesmo evento das outras voltas do relógio também: cada um no passo dele
					local from, to = other[2] + turn * other[4], other[3] + turn * other[4]
					if i ~= j then
						t.check(one[3] <= from or to <= one[2], string.format("%s (%.0f a %.0f) encosta em %s (%.0f a %.0f)", one[1], one[2], one[3], other[1], from, to))
					end
				end
			end
		end
		-- o contador do clima (o último minuto) também começa depois de o cartão da corrida ter saído da tela
		t.check(W.Offset - W.Counter >= C.Offset % W.Every, "dois relógios contando para a mesma hora")
	end)

	part("o percurso: do fim da zona 5 até a boca da praça, dentro do limite até para quem está no nível 0", function()
		local M = Config.Map
		local last = M.AvenueStartX + 5 * M.ZoneLength
		t.check(C.From < last - 20 and C.From > last - 40, "a largada é no fim da zona 5")
		t.check(C.To > M.AvenueStartX + 20 and C.To < M.AvenueStartX + 40, "a chegada é na boca da praça")
		near(R.Run(SLOW), 47.4, 0.1, "nível 0")
		near(R.Run(FAST), 15.8, 0.1, "nível 80")
		t.check(R.Run(SLOW) + 12 < C.Limit, "dá para chegar no nível 0 mesmo perdendo uns segundos")
		t.check(R.Run(FAST) + C.Handicap.Most + 30 < C.Limit)
	end)

	part("os lugares da largada: atrás da linha, longe um do outro, dentro da pista", function()
		for n = 1, 20 do
			local seen = {}
			for i = 1, n do
				local x, z = R.Spot(i, n)
				t.check(x >= C.From + 2 and x <= C.From + 16, "atrás da linha")
				t.check(math.abs(z) <= Config.Map.AvenueWidth / 2 - 4, "dentro da pista: " .. z)
				for _, p in seen do
					t.check(math.sqrt((p[1] - x) ^ 2 + (p[2] - z) ^ 2) >= 4.5, "um em cima do outro")
				end
				table.insert(seen, { x, z })
			end
		end
		local _, middle = R.Spot(1, 1)
		t.eq(middle, 0, "sozinho, no meio")
	end)

	part("a largada por vez: o mais lento sai no JÁ!, o mais rápido espera um pedaço da diferença, e nunca mais que 9,3 s", function()
		local speeds = { 24, 30, 36, 48, 72 }
		local waits = R.Waits(speeds)
		t.eq(waits[1], 0)
		for i = 2, #speeds do
			local lead = R.Run(speeds[1]) - R.Run(speeds[i])
			t.check(waits[i] >= waits[i - 1] and waits[i] <= C.Handicap.Most, "quem corre mais espera mais")
			t.check(math.abs(waits[i] - math.min(C.Handicap.Most, lead * C.Handicap.Share)) < 0.1, "0,6 da diferença")
			t.check(waits[i] < lead, "a esteira continua valendo: correndo igual, o mais rápido ainda chega na frente")
		end
		t.eq(waits[5], C.Handicap.Most)
		t.eq(R.Waits({ 30 })[1], 0, "sozinho não espera")
		t.eq(#R.Waits({}), 0)
		for _, w in R.Waits({ 22, 22, 22 }) do
			t.eq(w, 0, "iguais saem juntos")
		end
		-- a ordem da lista não muda nada
		local back = R.Waits({ 72, 24, 36 })
		t.eq(back[1], waits[5])
		t.eq(back[2], 0)
		t.eq(back[3], waits[3])
	end)

	part("a contagem até a próxima: o mesmo segundo para a placa, o cartão e o celular, em qualquer tela", function()
		local start = BASE + 450
		t.eq(R.Clock(R.Eta(start - 272, start)), "4:32")
		t.eq(R.Clock(R.Eta(start - 45, start)), "0:45")
		t.eq(R.Clock(R.Eta(start - 44.01, start)), "0:45", "o segundo só troca quando passa inteiro")
		t.eq(R.Clock(R.Eta(start - 0.3, start)), "0:01", "nunca mostra zero antes da hora")
		t.eq(R.Eta(start, start), 0)
		t.eq(R.Eta(start + 5, start), 0)
		-- duas pessoas com relógios de casa diferentes, a mesma hora do servidor: a placa de uma, o cartão da outra e quem entrou agora
		for k = 0, 200 do
			local now = start - 75 + k * 0.37
			local one, two, new = R.Clock(R.Eta(now, R.Next(now))), R.Clock(R.Eta(now, start)), R.Clock(R.Eta(now, R.Next(now - 0.01)))
			t.eq(one, two)
			t.eq(one, new)
			t.eq(R.Card(now, start), start - now <= C.Card and now < start, "o cartão é só do último minuto")
			t.eq(R.Ticks(now, start), start - now <= C.Tick and now < start)
		end
	end)

	part("o 3, 2, 1, JÁ!: cada um tem o seu, e quem sai depois vê quanto falta", function()
		local start = BASE + 450
		local go = R.Go(start)
		t.eq(go, start + C.Line + C.Count)
		local late = go + 8
		t.eq(R.Count(start, go), nil, "durante a câmera ainda não tem número")
		local seen = {}
		for k = 0, 400 do
			local now = go - 3.5 + k * 0.01
			local n = R.Count(now, go)
			if n and seen[#seen] ~= n then
				table.insert(seen, n)
			end
		end
		t.eq(table.concat(seen, " "), "3 2 1 0", "3, 2, 1 e JÁ!")
		t.eq(R.Count(go - 3, go), 3)
		t.eq(R.Count(go - 2, go), 2)
		t.eq(R.Count(go - 0.01, go), 1)
		t.eq(R.Count(go, go), 0)
		t.eq(R.Count(go + 1.2, go), nil, "o JÁ! some")
		-- quem sai 8 s depois: no JÁ! dos outros a tela dele diz 8, e desce até o 3, 2, 1 dele
		t.eq(R.Out(go, late), 8)
		t.eq(R.Out(go + 4.5, late), 4)
		t.eq(R.Out(go + 5, late), nil, "daqui em diante é o 3, 2, 1")
		t.eq(R.Count(go + 5, late), 3)
		t.eq(R.Count(late, late), 0)
		t.eq(R.Out(go - 1, late), 9)
		t.eq(R.Edge(8.4), 8)
		t.eq(R.Edge(0.3), nil, "vantagem que não se sente não vira aviso")
	end)

	part("na tela nunca há mais de um aviso grande por vez, e duas pessoas (ou quem entrou agora) veem o mesmo segundo", function()
		local start = BASE + 450
		local go = R.Go(start)
		-- quem sai primeiro, quem sai 8 s depois e quem só olha
		local first, late = { At = start, Go = go }, { At = start, Go = go + 8 }
		local before = nil
		for k = 0, 1100 do
			local now = start + k * 0.1
			for _, me in { first, late } :: { any } do
				local s = R.Show(now, me)
				t.check(s.Card == nil, "correndo não tem cartão")
				t.eq(s.Big ~= nil, s.Number ~= nil)
				t.check(s.Watch == nil or s.Big == nil or (s.Big == "count" and s.Number == 0), "com o cronômetro andando, no meio só o fim do JÁ!")
				t.check(s.Last == nil or s.Big == nil)
				-- a mesma pessoa em outra tela, ou que acabou de voltar: a conta não guarda nada do passado
				local again = R.Show(now, { At = start, Go = me.Go })
				t.eq(again.Number, s.Number)
				t.eq(again.Watch, s.Watch)
			end
			local a, b = R.Show(now, first), R.Show(now, late)
			if a.Big == "count" and b.Big == "out" then
				t.eq(b.Number, a.Number + 8, "os dois contam no mesmo passo")
			end
			local text = `{a.Big or "-"} {a.Number or "-"}`
			if text ~= before then
				before = text
			end
		end
		t.eq(R.Show(start + 1, late).Big, nil, "na câmera da largada, nada na frente")
		t.eq(R.Show(go - 2.5, late).Big, "out", "enquanto os primeiros contam, o dele diz quanto falta")
		t.eq(R.Show(go - 2.5, late).Number, 11)
		t.eq(R.Show(go + 5, late).Big, "count")
		t.eq(R.Show(go + 5, late).Number, 3)
		t.eq(R.Show(go + 20, first).Watch, 20)
		t.eq(R.Show(go + 20, late).Watch, 12, "cada um tem o seu tempo")
		t.eq(R.Show(R.Over(start) - 14.5, late).Last, 15)
		-- o convite: só no último minuto, só para quem pode, e some na hora
		for _, left in { 61, 60, 45.2, 9.7, 0.4, 0 } do
			local now = start - left
			local s = R.Show(now, { Free = true })
			t.eq(s.Card ~= nil, left <= 60 and left > 0, "cartão a " .. left .. " s")
			t.eq(R.Show(now, { Free = false }).Card, nil, "com malote, na lição ou no meio de uma cena, não")
			t.eq(R.Show(now, {}).Card, nil)
			if s.Card then
				t.eq(R.Clock(s.Card), R.Clock(R.Eta(now, start)), "o mesmo número da placa")
				t.eq(s.Tick, left <= C.Tick)
				t.eq(s.Signed, false)
				t.eq(R.Show(now, { Free = true, In = start }).Signed, true)
				t.eq(R.Show(now, { Free = true, In = start - C.Every }).Signed, false, "o lugar da corrida passada não vale")
			end
			t.check(s.Big == nil and s.Watch == nil)
		end
	end)

	part("o pórtico enche no começo, passa um pouco do ponto, e murcha no fim; quem entra no meio já o vê cheio", function()
		local A = C.Arch
		local at = BASE + 450
		local most = 0
		for u = 0, 1, 0.02 do
			most = math.max(most, R.Air(at + u * A.Time, at))
		end
		t.check(most > 1.02 and most < 1.12, "estufa como balão: " .. most)
		t.eq(R.Air(at, at), A.Flat)
		t.check(math.abs(R.Air(at + A.Time, at) - 1) < 1e-6, "para no ponto")
		t.eq(R.Air(at + 40, at), 1, "no meio da corrida")
		t.check(R.Go(at) - C.Count > at + A.Time, "cheio antes do 3")
		local over, was = at + 60, 2
		for u = 0, 1, 0.05 do
			local air = R.Air(over + u * C.Fold, at, over)
			t.check(air <= was, "só desce")
			was = air
		end
		t.eq(R.Air(over + C.Fold, at, over), A.Flat)
	end)

	part("enquanto o pórtico está de pé, quem anda na calçada passa por fora do pé dele, sem dar um passo de lado", function()
		local A = C.Arch
		for _, line in { C.From, C.To } do
			for _, side in { -1, 1 } do
				for _, lane in { 28.1, 29.1, 30.4 } do
					local z = side * lane
					t.check(math.abs(R.Detour(line, z)) >= 31.5 and math.abs(R.Detour(line, z)) <= 32.5, "longe do pé, dentro da calçada")
					t.check(R.Detour(line, z) * side > 0, "do mesmo lado da rua")
					t.eq(R.Detour(line + A.Foot + A.Curve + 0.1, z), z, "longe dali ele anda na faixa dele")
					local was = R.Detour(line - 30, z)
					for dx = -30, 30, 0.25 do
						local at = R.Detour(line + dx, z)
						t.check(math.abs(at - was) <= 0.25 * 0.5, "a curva é suave: " .. dx)
						was = at
						if math.abs(dx) <= A.Foot - 0.5 then
							t.check(math.abs(at) >= 31.4, "ao lado do pé inteiro")
						end
					end
				end
				t.eq(R.Detour(line, side * 33.5), side * 33.5, "quem já anda por fora não muda")
				t.eq(R.Detour(line, side * 29, 0), side * 29, "sem ar, sem desvio")
				t.check(math.abs(R.Detour(line, side * 29, 0.5) - side * 30.3) < 1e-6, "eles se afastam enquanto o pórtico enche")
				t.eq(R.Detour(line, side * 6), side * 6, "nem quem atravessa a pista")
			end
		end
	end)

	part("os lugares da corrida na tela: o cartão não encosta nos avisos do meio, no botão de atacar nem nos botões do canto", function()
		local H = t.require("ReplicatedStorage/Shared/HudLayout")
		local UI = Config.UI
		local S, D = UI.Scale, UI.Race
		for _, view in {
			{ "celular", 812, 375, true }, { "celular 2", 750, 381, true }, { "celular pequeno", 667, 375, true }, { "android", 640, 360, true }, { "iphone", 844, 390, true }, { "celular em pé", 390, 844, true },
			{ "celular estreito", 360, 640, true }, { "tablet", 1180, 820, true }, { "tablet menor", 1024, 768, true }, { "pc", 1280, 720, false }, { "janela", 800, 450, false }, { "tv", 1920, 1080, false },
		} do
			local name, w, h, touch = view[1], view[2], view[3], view[4]
			local k = math.clamp(math.min(w / S.RefW, h / S.RefH), S.Min, S.Max)
			local slot = H.Slot(touch, k)
			local screen = { W = w, H = h, Touch = touch, Scale = k, Inset = UI.TopInset, Dock = slot + UI.Weapons.Rise, DockW = H.DockWidth(7, touch, k) }
			local card, at = H.Race(screen), H.Of(screen)
			local function hit(a: any, b: any): boolean
				return a.X < b.X + b.W - 0.5 and b.X < a.X + a.W - 0.5 and a.Y < b.Y + b.H - 0.5 and b.Y < a.Y + a.H - 0.5
			end
			t.check(card.X >= 0 and card.Y >= 0 and card.X + card.W <= w and card.Y + card.H <= h, name .. ": dentro da tela")
			t.check(math.abs(card.W / card.H - D.W / D.H) < 1e-6, "sem achatar")
			for id, r in { Botoes = at.Row, Stats = at.Stats, Tokens = at.Tokens, Dock = at.Dock, Breath = at.Breath } do
				t.check(not hit(card, r), name .. ": em cima de " .. id)
			end
			if touch then
				t.check(card.Y + card.H <= UI.TopInset, name .. ": cabe na faixa da barra do Roblox")
				t.check(card.X >= D.Free - 0.01, name .. ": longe dos botões do Roblox, na outra ponta")
				t.check(card.H * 22 / D.H >= 10, name .. ": a letra pequena ainda se lê")
			else
				t.check(card.Y > h * 0.5, name .. ": o alto à direita é da lista de jogadores")
			end
			local toast = { X = (w - UI.Toast.Width * k) / 2, Y = at.CenterTop, W = UI.Toast.Width * k, H = UI.Toast.Height * k }
			t.check(not hit(card, toast), name .. ": em cima do aviso do meio")
			local route = { X = (w - Config.Route.Card.W * k) / 2, Y = at.CenterTop, W = Config.Route.Card.W * k, H = Config.Route.Card.H * k }
			t.check(not hit(card, route), name .. ": em cima do cartão da rota")
			if touch then
				t.check(not hit(card, H.Attack(screen)), name .. ": em cima do botão de atacar")
			end
			t.check(not hit(card, H.EscapeRect(screen, 3)), name .. ": em cima dos botões da fuga")
			-- o boneco, no meio da tela, fica livre
			t.check(not hit(card, { X = w * 0.4, Y = h * 0.36, W = w * 0.2, H = h * 0.3 }), name .. ": no meio")
			-- o cronômetro: no alto, longe do meio
			local top = H.RaceWatch(screen)
			t.check(top >= 0 and top + (D.Watch.H + D.Watch.Goal[2] + D.Watch.Line + 8) * k <= h * 0.3, name .. ": o cronômetro no alto, com a barra do tempo a bater")
			-- a placa do resultado: cabe no alto, com a tarja saindo pela quina, sem descer até o boneco
			local board = D.Watch.Board
			t.check((board.W + 24) * k <= w and top + (board.Y + board.H) * k <= h * 0.3 and top + (board.Y + 25 - board.Tag[2] / 2 - 6) * k >= 0, name .. ": a placa do resultado")
			t.check(board.Left + 4 * D.Watch.Digit + 2 * D.Watch.Dot + 14 + 56 + 80 <= board.W, "o tempo e o dinheiro cabem na mesma linha")
		end
	end)

	part("correndo: o próprio tempo em décimos, e os 15 s finais contam para trás", function()
		t.eq(R.Watch(23.449, "pt"), "0:23,4")
		t.eq(R.Watch(23.449, "en"), "0:23.4")
		t.eq(R.Watch(0, "pt"), "0:00,0")
		t.eq(R.Watch(-3, "pt"), "0:00,0")
		t.eq(R.Watch(83.0, "pt"), "1:23,0")
		t.eq(R.Watch(31.2, "pt"), "0:31,2", "o tempo oficial aparece igual, sem perder um décimo na conta")
		for tenths = 0, 900 do
			local text = R.Watch(tenths / 10, "pt")
			t.eq(text, string.format("%d:%02d,%d", tenths // 600, tenths // 10 % 60, tenths % 10))
		end
		local start = BASE + 450
		local over = R.Over(start)
		t.eq(over, R.Go(start) + C.Limit)
		t.eq(R.Last(over - 15.1, start), nil)
		t.eq(R.Last(over - 15, start), 15)
		t.eq(R.Last(over - 0.4, start), 1)
		t.eq(R.Last(over, start), nil)
	end)

	part("a arrancada: um toque só, em volta do próprio JÁ!, numa janela de 0,35 s", function()
		near(C.Dash.Early + C.Dash.Late, 0.35, 1e-9, "a janela")
		local go = BASE + 460
		local function press(at: number, got: number?): (string?, any)
			local r = R.New(20, go, C.From, 0, go - 3)
			return R.Push(r, at, got or at + 0.08), r
		end
		t.eq(press(go), "hit")
		t.eq(press(go - 0.09), "hit")
		t.eq(press(go + 0.24), "hit")
		t.eq(press(go - 0.2), "early")
		t.eq(press(go + 0.3), "late")
		t.eq(press(go + 0.1, go + 2), "late", "aviso que chega tarde demais não vale: ninguém volta no tempo")
		-- numa rede boa o aviso chega em C.Dash.Lag; no celular lento vale o ping que o servidor mede (nunca o que a tela diz), até C.Dash.Most
		local function lag(late: number, ping: number?): string?
			return R.Push(R.New(20, go, C.From, 0, go - 3), go + 0.1, go + 0.1 + late, ping)
		end
		t.eq(C.Dash.Lag, 0.25)
		t.eq(lag(0.24), "hit")
		t.eq(lag(0.3), "late", "sem ping medido, a folga é a da rede boa")
		t.eq(lag(0.3, 0.05), "late", "ping bom não explica aviso atrasado")
		t.eq(lag(0.45, 0.4), "hit", "celular lento não perde a arrancada")
		t.eq(lag(0.6, 5), "hit")
		t.eq(lag(C.Dash.Most + 0.05, 5), "late", "nem com a pior rede passa disso")
		for _, bad in { 0 / 0, math.huge, -3, "x" } :: { any } do
			t.eq(lag(0.3, bad), "late", "ping estranho não vale nada")
		end
		t.eq(press(go + 0.1, go - 1), "late", "nem do futuro")
		t.eq(press(0 / 0), "late")
		local _, r = press(go)
		t.eq(R.Push(r, go + 0.05, go + 0.1), nil, "é uma chance só")
		near(R.Times(r, go + 0.2), C.Dash.Times, 1e-9, "125%")
		near(R.Times(r, go + 0.08 + C.Dash.Seconds + 0.01), 1, 1e-9, "por 3 s")
		-- tocou um tiquinho antes: o empurrão começa no JÁ!, não antes
		local early = R.New(20, go, C.From, 0, go - 3)
		R.Push(early, go - 0.05, go - 0.02)
		near(R.Times(early, go - 0.01), 1, 1e-9, "antes do JÁ! ninguém corre")
		near(R.Times(early, go + 2.9), C.Dash.Times, 1e-9, "e dura inteiro")
	end)

	part("as garrafinhas: três fileiras por zona, dentro do percurso, iguais para todo mundo e diferentes a cada corrida", function()
		local start = BASE + 450
		local list = R.Bottles(start)
		t.eq(#list, 5 * #C.Bottle.Rows * C.Bottle.PerRow)
		local rows, per = {}, {}
		for i, b in list do
			t.eq(b.Id, i)
			t.check(b.X < C.From - 30 and b.X > C.To + 20, "longe da largada e da chegada")
			t.check(math.abs(b.Z) <= Config.Map.AvenueWidth / 2 - 11, "na pista, longe da viatura parada na beirada")
			rows[b.X] = (rows[b.X] or 0) + 1
			per[b.X .. " " .. b.Z] = (per[b.X .. " " .. b.Z] or 0) + 1
			t.eq(per[b.X .. " " .. b.Z], 1, "duas no mesmo lugar")
		end
		local count, zones = 0, {}
		for x, n in rows do
			count += 1
			t.eq(n, C.Bottle.PerRow)
			local zone = math.floor((x - Config.Map.AvenueStartX) / Config.Map.ZoneLength) + 1
			zones[zone] = (zones[zone] or 0) + 1
		end
		t.eq(count, 15)
		for zone = 1, 5 do
			t.eq(zones[zone], 3, "zona " .. zone)
		end
		local again, other = R.Bottles(start), R.Bottles(start + C.Every)
		local same = 0
		for i, b in list do
			t.eq(again[i].X, b.X)
			t.eq(again[i].Z, b.Z)
			same += if other[i].Z == b.Z then 1 else 0
		end
		t.check(same < #list, "a corrida seguinte tem outro desenho")
	end)

	-- um corredor de mentira: corre no ritmo que o servidor deixa e desvia para a garrafinha mais perto se `smart`
	type Plan = { Speed: number, Wait: number?, Smart: boolean?, Dash: boolean?, Cheat: number?, Stop: { number }?, Step: number? }
	local function race(start: number, plan: Plan): (any, number)
		local go = R.Go(start) + (plan.Wait or 0)
		local x, z = R.Spot(1, 1)
		local r = R.New(plan.Speed, go, x, z, start)
		local bottles = R.Bottles(start)
		local now, dt = start, plan.Step or C.Check
		if plan.Dash then
			now = go + 0.06
			R.See(r, x, z, now, bottles)
			R.Push(r, go + 0.02, now)
		end
		while now < R.Over(start) and not r.Time and not r.Out do
			local was = now
			now += dt
			if now > go then
				local pace = plan.Speed * R.Times(r, was) * (plan.Cheat or 1)
				if plan.Stop and was > go + plan.Stop[1] and was < go + plan.Stop[1] + plan.Stop[2] then
					pace = 0
				end
				local move = pace * math.min(dt, now - go)
				local side = 0
				if plan.Smart then
					local best, gap = nil, math.huge
					for _, b in bottles do
						if b.X < x and x - b.X < 70 and math.abs(b.Z - z) + (x - b.X) * 2 < gap then
							best, gap = b, math.abs(b.Z - z) + (x - b.X) * 2
						end
					end
					side = if best then math.clamp(best.Z - z, -move * 0.5, move * 0.5) else 0
				end
				z += side
				x -= math.sqrt(math.max(0, move * move - side * side))
			end
			R.See(r, x, z, now, bottles)
		end
		return r, now
	end

	part("a chegada: o tempo é o da pessoa, contado da saída dela, em décimos, e não depende de quando o servidor olhou", function()
		local start = BASE + 450
		for _, speed in { SLOW, 20, 31.2, FAST } do
			local real = (LONG + C.Grid.Behind) / speed
			for _, step in { 0.05, 0.1, 0.23, 0.4 } do
				local r = race(start, { Speed = speed, Step = step })
				t.check(r.Time ~= nil, "chegou a " .. speed)
				near(r.Time, real, 0.11, "tempo a " .. speed .. " olhando a cada " .. step)
				t.eq(r.Time, math.floor(r.Time * 10 + 0.5) / 10, "em décimos")
			end
			local late = race(start, { Speed = speed, Wait = 9 })
			near(late.Time, real, 0.11, "quem sai depois não paga pela espera")
			near(late.Cross - R.Go(start), 9 + real, 0.11, "mas chega mais tarde")
		end
	end)

	part("todo mundo que corre de verdade chega a tempo, mesmo sem nenhuma ajuda e perdendo uns segundos", function()
		local start = BASE + 450
		local r = race(start, { Speed = SLOW, Stop = { 20, 10 } })
		t.check(r.Time and r.Time < C.Limit, "nível 0, dez segundos parado: " .. tostring(r.Time))
		t.check(#r.Splits == #R.Marks(), "com as passagens por zona guardadas")
	end)

	part("a arrancada e as garrafinhas valem a pena para o iniciante, sem passar na frente da esteira", function()
		local start = BASE + 450
		local gain = {}
		for _, speed in { SLOW, T.Speed(40), FAST } do
			local plain = race(start, { Speed = speed })
			local good = race(start, { Speed = speed, Smart = true, Dash = true })
			local dash = race(start, { Speed = speed, Dash = true })
			t.check(plain.Time - dash.Time > 0.2 and plain.Time - dash.Time < 1.1, "a arrancada: " .. plain.Time - dash.Time)
			t.check(good.Time < dash.Time, "as garrafinhas ajudam")
			gain[speed] = plain.Time - good.Time
			t.check(good.Time > R.Run(speed) / math.max(C.Dash.Times, C.Bottle.Times), "nunca mais que o empurrão")
			t.check(good.Time > R.Fastest() and R.Fastest() > 10, "o tempo mínimo que se aceita")
		end
		t.check(gain[SLOW] > gain[FAST], "o iniciante ganha mais segundos")
		-- um nível 20 que joga bem passa um nível 40 distraído; o nível 80 distraído ainda chega antes do nível 0 que joga bem
		local function arrive(a: Plan, b: Plan): number
			local waits = R.Waits({ a.Speed, b.Speed })
			a.Wait, b.Wait = waits[1], waits[2]
			return race(start, a).Cross - race(start, b).Cross
		end
		t.check(arrive({ Speed = T.Speed(20), Smart = true, Dash = true }, { Speed = T.Speed(40) }) < 6, "chegada apertada")
		t.check(arrive({ Speed = SLOW, Smart = true, Dash = true }, { Speed = FAST }) > 0, "a esteira continua valendo")
		t.check(arrive({ Speed = T.Speed(10), Smart = true, Dash = true }, { Speed = T.Speed(14) }) < 0, "o de esteira um pouco pior ganha se jogar melhor")
	end)

	part("a garrafinha é uma vez só para cada um, dá 120% por 2,5 s, e uma nova recomeça a conta sem somar", function()
		local start = BASE + 450
		local go = R.Go(start)
		local bottles = { { Id = 1, X = 1195, Z = 0 }, { Id = 2, X = 1185, Z = 0 }, { Id = 3, X = 1185, Z = 5 } }
		local r = R.New(20, go, C.From, 0, go)
		t.eq(R.See(r, 1200, 0, go + 1, bottles).Bottle, nil, "ainda longe")
		local got = R.See(r, 1194, 0.5, go + 1.3, bottles)
		t.eq(got.Bottle, 1)
		near(R.Times(r, go + 1.4), C.Bottle.Times, 1e-9, "120%")
		t.eq(R.See(r, 1194, 0.5, go + 1.4, bottles).Bottle, nil, "a mesma não vale de novo")
		t.eq(R.See(r, 1176, 0.5, go + 2.2, bottles).Bottle, 2, "passou por ela entre um olhar e outro")
		t.check(not r.Taken[3], "a da outra faixa ficou lá")
		near(R.Times(r, go + 2.2 + C.Bottle.Seconds - 0.01), C.Bottle.Times, 1e-9, "a segunda recomeça os 2,5 s")
		near(R.Times(r, go + 2.2 + C.Bottle.Seconds + 0.01), 1, 1e-9, "e acaba")
		-- a garrafinha no meio da arrancada não piora nada
		local d = R.New(20, go, C.From, 0, go)
		R.Push(d, go, go)
		R.See(d, 1194, 0, go + 1.2, bottles)
		near(R.Times(d, go + 1.3), C.Dash.Times, 1e-9, "vale o maior empurrão")
		-- quem corre reto pelo meio da pista não pega nenhuma sem querer: tem de mirar
		local list, line = R.Bottles(start), R.New(20, go, C.From, 0, go)
		R.See(line, C.To + 1, 0, go + 80, list)
		t.eq(next(line.Taken), nil, "de graça")
		-- antes da saída dele ninguém pega nada
		local w = R.New(20, go + 5, C.From, 0, go)
		t.eq(R.See(w, 1195, 0, go + 1, bottles).Bottle, nil)
	end)

	part("quem trapaceia não ganha: pular de lugar, correr demais ou sair antes tira a pessoa da corrida", function()
		local start = BASE + 450
		local go = R.Go(start)
		local jump = R.New(16, go, C.From, 0, go)
		R.See(jump, C.From - 25, 0, go + 1.6, {})
		t.eq(jump.Out, nil)
		t.eq(R.See(jump, C.To - 5, 0, go + 2, {}).Out, "fast")
		t.eq(jump.Time, nil, "o pulo até a chegada não vale tempo")
		t.eq(R.See(jump, C.To - 5, 0, go + 60, {}).Finish, nil, "e não volta a valer depois")
		local fast, when = race(start, { Speed = 20, Cheat = 1.5 })
		t.eq(fast.Out, "fast", "correndo 50% a mais")
		t.check(when < go + 6, "e a juíza vê logo: " .. when - go)
		-- quem corre só um pouquinho a mais não é expulso à toa, mas o relógio dele só para quando as pernas de verdade chegariam
		local little = race(start, { Speed = 20, Cheat = 1.02 })
		near(little.Time or 0, (LONG - C.Loose) / 20, 0.2, "o tempo oficial é o das pernas")
		local before = R.New(16, go + 10, C.From, 0, go)
		t.eq(R.See(before, C.From - 1.5 * C.Slack, 0, go + 3, {}).Out, "fast", "sair antes da vez")
		-- a rede engasgou 3 s e ele reapareceu mais à frente: correndo certo, não acontece nada
		local lag = R.New(48, go, C.From, 0, go)
		R.See(lag, C.From - 48, 0, go + 1, {})
		R.See(lag, C.From - 48, 0, go + 3.9, {})
		t.eq(R.See(lag, C.From - 48 * 4, 0, go + 4, {}).Out, nil)
		-- lugar que não é número (o personagem sumiu no meio) não quebra nem dá prêmio
		R.See(lag, 0 / 0, 0, go + 4.1, {})
		t.check(lag.Out == nil and lag.Time == nil and lag.X == lag.X)
	end)

	part("a perua levou, e uma posição antiga ainda chega do aparelho da pessoa: não é trapaça", function()
		local start = BASE + 450
		local go = R.Go(start)
		local x, z = R.Spot(1, 1)
		-- quem estava na praça, numa loja ou no meio da rua, com a rede de um celular bom e a de um ruim
		for _, old in { -60, 0, 62, 600, 1100, 1190 } do
			for _, slow in { 0.1, 0.5, 1.5, 3 } do
				local r = R.New(20, go, x, z, R.From(start, go))
				local now, at = start, x
				while now < R.Over(start) and not r.Time and not r.Out do
					now += C.Check
					at -= if now > go then 20 * math.min(C.Check, now - go) else 0
					R.See(r, if now - start <= slow then old else at, z, now, {})
				end
				t.eq(r.Out, nil, string.format("estava em %d, %.1f s de atraso", old, slow))
				near(r.Time or 0, (LONG + C.Grid.Behind) / 20, 0.11, "e o tempo é o de sempre")
				t.check(#r.Splits == #R.Marks() and r.Splits[1] > 5, "as passagens também")
			end
		end
		-- quem sai depois dos outros: a espera dele é maior, a folga também
		t.check(R.From(start, go + 14) >= start + C.Settle and R.From(start, go + 14) < go + 14, "olha antes da vez dele")
		t.check(R.From(start, go) >= start + C.Settle and R.From(start, go) < go, "pelo menos a folga da casa")
		-- a folga não ajuda quem sai antes: na vez dele, longe da linha, está fora
		local sly = R.New(20, go, x, z, R.From(start, go))
		R.See(sly, x - 200, z, go - 0.2, {})
		t.eq(sly.Out, "fast")
	end)

	part("desistir antes de correr leva a pessoa de volta: a perua não é carona", function()
		local start = BASE + 450
		local go = R.Go(start)
		local r = R.New(16, go, C.From + 4, 0, start)
		t.eq(R.Back(r), true, "na largada, antes do JÁ!")
		R.See(r, C.From - 40, 0, go + 3, {})
		t.eq(R.Back(r), true, "logo depois do JÁ! também")
		R.See(r, C.From - LONG * C.Prize.JoinPart - 1, 0, go + 40, {})
		t.eq(R.Back(r), false, "quem já correu de verdade fica onde chegou com as próprias pernas")
	end)

	part("a ordem é a de quem cruza primeiro; empate, a de quem correu mais rápido", function()
		local function r(cross: number?, time: number?): any
			return { Cross = cross, Time = time }
		end
		local a, b, c, d = r(100.2, 40), r(99.8, 30), r(nil, nil), r(100.2, 35)
		t.eq(R.Rank({ a, b, c, d }), 3)
		t.eq(b.Place, 1)
		t.eq(d.Place, 2)
		t.eq(a.Place, 3)
		t.eq(c.Place, nil, "quem não chegou não tem lugar")
		local e = r(104, 20)
		R.Rank({ a, b, c, d, e })
		t.eq(e.Place, 4, "quem chega depois não muda o lugar de ninguém")
		t.eq(b.Place, 1)
	end)

	part("o prêmio, em minutos da máquina: cheio nas seis primeiras do dia, um quarto depois", function()
		t.eq(R.Prize(1, false, 0), 2.5)
		t.eq(R.Prize(2, false, 0), 1.8)
		t.eq(R.Prize(3, false, 5), 1.4)
		t.eq(R.Prize(4, false, 0), 0.9)
		t.eq(R.Prize(7, true, 0), 1.4, "bateu o próprio tempo: meio minuto a mais")
		t.eq(R.Prize(1, true, 6), 0.75, "da sétima em diante, um quarto")
		t.eq(R.Prize(nil, false, 0), C.Prize.Join, "não chegou a tempo: participação")
		t.check(C.Prize.Join < C.Prize.Finish and C.Prize.Finish < C.Prize.Places[3])
		t.eq(R.Money(2.5, 10), 1500)
		t.eq(R.Money(0, 10), 0)
		-- não pode ficar fácil. Com uma corrida a cada meia hora são três horas de jogo pagando cheio (antes, meia): quem espera meia hora não recebe um
		-- quarto do prêmio. E ninguém passa a ganhar mais do que ganhava de 10 em 10 minutos com três cheias, jogue quanto jogar, com sorte em tudo
		local most = C.Prize.Places[1] + C.Prize.Own
		local function total(races: number, full: number): number
			return (math.min(races, full) + math.max(0, races - full) * C.Prize.Rest) * most
		end
		for hours = 1, 24 do
			local old, new = total(hours * 6, 3), total(hours * 3600 / C.Every, C.Prize.Full)
			t.check(new < old, string.format("em %d h: %.2f minutos da máquina, e eram %.2f", hours, new, old))
			t.check(new <= hours * 60 * 0.101, string.format("em %d h: %.2f minutos passa de um décimo do que a máquina faz sozinha", hours, new))
		end
		for level = 1, Config.Farm.MaxLevel do
			local income = Formulas.FarmIncome(level)
			t.check(R.Money(R.Prize(4, false, 0), income) >= 1, "sempre vale alguma coisa")
		end
	end)

	part("participar é correr: quem ficou parado na largada não ganha nada", function()
		local go = BASE + 460
		local r = R.New(16, go, C.From, 0, go)
		R.See(r, C.From - 60, 0, go + 5, {})
		t.eq(R.Joined(r), false)
		R.See(r, C.From - LONG * C.Prize.JoinPart - 1, 0, go + 40, {})
		t.eq(R.Joined(r), true)
	end)

	part("o dia vira à meia-noite de Brasília, a conta das corridas volta ao zero e o próprio tempo fica", function()
		local night = 1767236400 -- 1/1/2026 00:00 em Brasília
		t.eq(R.Day(night) - R.Day(night - 1), 1)
		t.eq(R.Until(night - 1), 1)
		t.eq(R.Until(night), 86400)
		local save: any = { Day = 0, Runs = 0, Best = 0 }
		local day = R.Day(night)
		t.eq(R.Runs(save, day), 0)
		local runs, beat = R.Note(save, day, 40.2)
		t.check(runs == 0 and beat == false, "a primeira da vida não tem o que bater")
		runs, beat = R.Note(save, day, 38.9)
		t.check(runs == 1 and beat == true and save.Best == 38.9)
		runs, beat = R.Note(save, day, 38.9)
		t.check(runs == 2 and beat == false, "igual não é bater")
		runs, beat = R.Note(save, day, nil)
		t.check(runs == 3 and beat == false and save.Best == 38.9, "não chegou: conta a corrida, o tempo fica")
		runs = R.Note(save, day + 1, 45)
		t.check(runs == 0 and save.Runs == 1 and save.Best == 38.9, "dia novo")
		-- save estragado não quebra nem dá corrida cheia para sempre
		for _, bad in { {}, { Day = "x", Runs = -5, Best = 0 / 0 }, { Day = day, Runs = 0 / 0, Best = -1 } } :: { any } do
			local n = R.Note(bad, day, 50)
			t.check(n == 0 and bad.Runs == 1 and bad.Best == 50 and bad.Day == day)
		end
	end)

	part("o recorde de hoje: fica o melhor; tempo impossível ou estragado não entra", function()
		local splits = { 6, 12, 18, 24 }
		local a, b = { Time = 31.2, Id = 1, Splits = splits }, { Time = 30.9, Id = 2, Splits = splits }
		t.eq(R.Better(nil, a), a)
		t.eq(R.Better(a, b), b)
		t.eq(R.Better(b, a), nil, "pior não troca")
		t.eq(R.Better(a, { Time = 31.2, Id = 3, Splits = splits }), nil, "igual fica com quem fez primeiro")
		for _, bad in { false, 5, {}, { Time = 3, Id = 9, Splits = splits }, { Time = 0 / 0, Id = 9 }, { Time = 200, Id = 9 }, { Time = 30, Id = "x" } } :: { any } do
			t.eq(R.Better(a, bad), nil, "recorde que não existe")
			t.eq(R.Better(bad, a), a, "o estragado sai")
		end
	end)

	part("o fantasma refaz o caminho do recorde pelas passagens de cada zona", function()
		local start = BASE + 450
		local best = race(start, { Speed = 32, Smart = true, Dash = true })
		local entry = { Time = best.Time, Id = 1, Splits = best.Splits }
		near(R.Ghost(entry, 0), C.From, 1e-6, "sai da linha")
		t.eq(R.Ghost(entry, best.Time + 0.01), nil, "chegou: some")
		near(R.Ghost(entry, best.Time), C.To, 1e-6, "na chegada")
		local before = C.From + 1
		for k = 0, math.floor(best.Time * 10) do
			local x = R.Ghost(entry, k / 10)
			t.check(x <= before, "nunca anda para trás")
			before = x
		end
		for i, mark in R.Marks() do
			near(R.Ghost(entry, best.Splits[i]), mark, 1e-6, "passa na marca " .. i .. " na hora certa")
		end
		-- sem as passagens (ou com elas estragadas), anda no ritmo médio
		near(R.Ghost({ Time = 40, Id = 1 }, 20), (C.From + C.To) / 2, 1e-6, "no meio do tempo, no meio do caminho")
		near(R.Ghost({ Time = 40, Id = 1, Splits = { 30, 10, 0 / 0, 5 } }, 20), (C.From + C.To) / 2, 1e-6, "estragado")
	end)

	part("quem pode entrar: um motivo por vez, o mais claro primeiro", function()
		t.eq(R.Refuse({}), nil)
		t.eq(R.Refuse({ Learning = true, Carrying = true }), "RACE_NO_LEARNING")
		t.eq(R.Refuse({ Carrying = true, Chased = true }), "RACE_NO_CARRYING")
		t.eq(R.Refuse({ Chased = true }), "RACE_NO_CHASED")
		t.eq(R.Refuse({ Invading = true }), "RACE_NO_INVADING")
		t.eq(R.Refuse({ Down = true }), "RACE_NO_DOWN")
		t.eq(R.Refuse({ Busy = true }), "RACE_NO_BUSY")
	end)

	part("o pódio espera quem ainda está correndo, mas não quem parou no meio da rua", function()
		local start = BASE + 450
		local go = R.Go(start)
		local first, second = R.New(48, go, C.From, 0, go), R.New(16, go, C.From, 0, go)
		first.Time, first.Cross = 24.2, go + 24.2
		R.See(second, C.From - 16 * 24, 0, go + 24, {})
		t.eq(R.Waiting({ first, second }, go + 30), true, "o outro ainda vem")
		t.eq(R.Waiting({ first, second }, go + 24 + C.Stall + 0.1), false, "parou faz tempo")
		R.See(second, C.From - 16 * 40, 0, go + 40, {})
		t.eq(R.Waiting({ first, second }, go + 41), true, "voltou a correr")
		second.Out = "left"
		t.eq(R.Waiting({ first, second }, go + 41), false)
		t.eq(R.Waiting({}, go), false)
		-- quem ainda espera a vez de sair não está parado
		local wait = R.New(48, go + 14, C.From, 0, start)
		R.See(wait, C.From + 4, 0, go + 13.9, {})
		t.eq(R.Waiting({ wait }, go + 13.9), true)
		t.eq(R.Waiting({ wait }, go + 14 + C.Stall + 0.1), false)
	end)
end
