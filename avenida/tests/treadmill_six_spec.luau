-- Os seis mini-jogos da esteira (Shared/TreadmillPlay): as regras dos quatro novos (LASER!, COFRE!, CHINELADA! e PILHA!), a conta única de acertos
-- que o juiz e as telas usam, as medalhas, o sorteio e o que vai para o save
return function(t)
	local Play = t.require("ReplicatedStorage/Shared/TreadmillPlay")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local P = Config.TreadmillPlay
	local SEEDS = 200

	local function near(a, b)
		return math.abs(a - b) < 1e-6
	end
	local function same(a: any, b: any): boolean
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

	-- quem joga certinho: a lista de toques de um jogo inteiro
	local function plays(game: any): { any }
		local presses = {}
		if game.Kind == "Safe" then
			for n, lock in game.Items do
				local run = Play.Run(game, presses)
				t.eq(run.Stage, n)
				t.check(Play.Accept(game, presses, run.Since + lock.Aim / lock.Speed, 0), "o toque no verde entra")
			end
		elseif game.Kind == "Stack" then
			for n, bag in game.Items do
				local run = Play.Run(game, presses)
				t.eq(run.Stage, n)
				t.check(Play.Accept(game, presses, run.Since + math.pi / 2 / bag.Speed, 0), "soltar no meio entra")
			end
		else
			local lane = 0
			for _, item in game.Items do
				if game.Kind == "Catch" then
					if not item.Bad and item.Lane ~= lane then
						t.check(Play.Accept(game, presses, item.At - 0.25, item.Lane), "a troca vale")
						lane = item.Lane
					end
				elseif game.Kind == "Slap" then
					if not item.Bad then
						t.check(Play.Accept(game, presses, item.At + item.Stay * 0.5, item.Lane), "a chinela entra")
					end
				else
					t.check(Play.Accept(game, presses, item.At - 0.2, item.Lane), "o toque na hora entra")
				end
			end
		end
		return presses
	end
	local LATE = 1e4

	-- os seis, na ordem do quadro
	t.eq(table.concat(Play.Kinds, " "), "Hop Catch Laser Safe Slap Stack")

	for _, kind in Play.Kinds do
		for seed = 1, SEEDS do
			local game = Play.Make(kind, seed)
			t.eq(game.Kind, kind)
			t.check(same(game, Play.Make(kind, seed)), kind .. ": a mesma semente tem de dar o mesmo jogo")
			t.eq(game.Good, Play.Top(kind))
			t.check(game.Items[1].At >= P.Beat * 3 + 0.8, kind .. ": atropela o 3, 2, 1")
			t.check(game.Length <= 35, kind .. ": comprido demais: " .. game.Length)

			-- jogando certinho: tudo, PERFEITO!, ouro, e o jogo dura de 20 a 35 s com a festa
			local presses = plays(game)
			local all = Play.Tally(game, presses, LATE)
			t.eq(all.Hits, game.Good, kind)
			t.check(all.Over and all.Bad == 0 and Play.Perfect(game, all) and Play.Score(game, all) == game.Good, kind .. ": acertou tudo e não é PERFEITO!")
			t.eq(Play.Medal(kind, Play.Score(game, all)), 3, kind)
			local ends = Play.EndsAt(game, presses)
			t.check(ends >= 19.8 and ends <= 35 and ends <= game.Length + 1e-9, `{kind}: acertando tudo dura {ends}`)

			-- a conta só cresce com o tempo (o juiz paga a diferença), e no fim é a mesma
			local hits, done = 0, 0
			for k = 0, 70 do
				local now = Play.Tally(game, presses, k * 0.5)
				t.check(now.Hits >= hits and now.Done >= done, kind .. ": a conta andou para trás")
				hits, done = now.Hits, now.Done
			end
			t.eq(hits, game.Good, kind)
			t.check(Play.Tally(game, presses, 0).Done == 0 and not Play.Tally(game, presses, 0).Over, kind .. ": antes de começar não tem conta")

			-- ninguém tocou: pouca coisa ou nada, nunca PERFEITO!, e o jogo sai sozinho cedo; quem tocou uma vez fica até o fim
			local none = Play.Tally(game, {}, LATE)
			t.check(none.Over and not Play.Perfect(game, none) and Play.Medal(kind, Play.Score(game, none)) == 0, kind .. ": parado ganhou medalha")
			t.check(not Play.Idle({}, P.Idle - 0.01) and Play.Idle({}, P.Idle) and not Play.Idle({ presses[1] }, P.Idle + 5), "ninguém quis jogar")
		end
		t.check(P.Idle > Play.Make(kind, 1).Items[1].At + 3, "dá tempo de entender o jogo antes de ele ir embora")
	end

	-- a rede manda o toque com a hora dele: lixo, hora de fora e lista cheia não entram em nenhum
	for _, kind in Play.Kinds do
		local game = Play.Make(kind, 5)
		local good = plays(game)[1]
		for _, bad in { { 0 / 0, good.V }, { good.T, 0 / 0 }, { "1", good.V }, { good.T, "1" }, { -1, good.V }, { game.Length + 1, good.V }, { math.huge, good.V }, { good.T, 0.5 }, { good.T, 99 }, { good.T, -99 }, { good.T, nil }, { good.T, {} } } do
			local list = {}
			t.check(not Play.Accept(game, list, bad[1], bad[2]) and #list == 0, `{kind}: toque ruim entrou: {bad[1]}, {bad[2]}`)
		end
		local list = { good }
		t.check(not Play.Accept(game, list, good.T - 0.1, good.V) and #list == 1, kind .. ": fora de ordem")
	end

	---------------------------------------------------------------------
	-- LASER!
	---------------------------------------------------------------------
	local L = P.Laser
	local lows, flips = 0, 0
	for seed = 1, SEEDS do
		local game = Play.Make("Laser", seed)
		t.eq(#game.Items, L.Count)
		local run, both = 1, { [1] = 0, [-1] = 0 }
		for n, beam in game.Items do
			t.check(math.abs(beam.Lane) == 1 and beam.Thing == (if beam.Lane == 1 then "Baixo" else "Alto"), "o feixe é em cima ou embaixo")
			both[beam.Lane] += 1
			lows += if beam.Lane == 1 then 1 else 0
			flips += if beam.Flip then 1 else 0
			t.check(not beam.Flip or n > 6, "o que troca de altura só vem depois de aprender")
			local before = game.Items[n - 1]
			if before then
				run = if before.Lane == beam.Lane then run + 1 else 1
				t.check(run <= 3, "quatro iguais seguidos")
				t.check(beam.At - before.At > L.Cooldown + 0.2, "não dá tempo de fazer o outro")
			end
		end
		t.check(both[1] >= 4 and both[-1] >= 4, "tem dos dois")
		t.check(game.Items[L.Count].At - game.Items[L.Count - 1].At < game.Items[2].At - game.Items[1].At, "o ritmo acelera")
		-- pular no de cima e abaixar no de baixo: pega em todos
		local wrong = {}
		for _, beam in game.Items do
			t.check(Play.Accept(game, wrong, beam.At - 0.2, -beam.Lane), "o toque errado também entra")
		end
		t.eq(Play.Tally(game, wrong, LATE).Hits, 0)
	end
	t.check(lows / SEEDS / L.Count > 0.35 and lows / SEEDS / L.Count < 0.65 and flips / SEEDS >= 1, "de tudo um pouco")
	local laser = Play.Make("Laser", 9)
	local beam = laser.Items[1]
	for _, case in { { -L.Early - 0.01, "Miss" }, { -L.Early + 0.001, "Hit" }, { L.Late - 0.001, "Hit" }, { L.Late + 0.01, "Miss" } } do
		t.eq(Play.Judge(laser, beam, { { T = beam.At + case[1], V = beam.Lane } }), case[2])
	end
	-- só pular, ou martelar um de cada vez sem olhar, não dá nem prata
	for _, trick in { "pula", "alterna" } do
		for seed = 1, SEEDS do
			local game, presses = Play.Make("Laser", seed), {}
			for k = 0, 1000 do
				Play.Accept(game, presses, k / 30, if trick == "pula" or #presses % 2 == 0 then 1 else -1)
			end
			t.check(Play.Medal("Laser", Play.Score(game, Play.Tally(game, presses, LATE))) < 3, trick .. " deu ouro no LASER!")
		end
	end

	---------------------------------------------------------------------
	-- COFRE!
	---------------------------------------------------------------------
	local S = P.Safe
	local back = 0
	for seed = 1, SEEDS do
		local game = Play.Make("Safe", seed)
		t.eq(#game.Items, S.Locks)
		local turned = 0
		for n, lock in game.Items do
			local before = game.Items[n - 1]
			t.check(math.abs(lock.Lane) == 1 and lock.Aim >= S.Aim[1] and lock.Aim <= S.Aim[2], "o verde fica longe de onde o ponteiro sai")
			t.check(lock.Aim - lock.Half > 90 and lock.Aim + lock.Half < 360 - 5, "o ponteiro não pode sair de dentro do verde")
			turned += if lock.Lane < 0 then 1 else 0
			if before then
				t.check(lock.Speed > before.Speed and lock.Half < before.Half, "cada trava é mais rápida e mais estreita")
			else
				t.eq(lock.Lane, 1)
			end
		end
		t.check(turned >= 1 and turned < S.Locks, "às vezes ao contrário")
		back += turned
		-- na segunda volta também vale; do lado de fora do verde, não; e a próxima começa S.Gap depois
		local lock = game.Items[1]
		local since = Play.Run(game, {}).Since
		t.eq(since, lock.At)
		for _, case in { { 0, true }, { lock.Half - 0.5, true }, { -lock.Half + 0.5, true }, { lock.Half + S.Slack * lock.Speed + 1, false }, { -lock.Half - 1, false }, { 360, true }, { 180, false } } do
			local presses = {}
			local at = since + (lock.Aim + case[1]) / lock.Speed
			t.check(Play.Accept(game, presses, at, 0), "o toque entra")
			local run = Play.Run(game, presses)
			t.eq(run.Results[1].Hit, case[2], "ponteiro a " .. case[1])
			t.check(run.Stage == 2 and near(run.Since, at + S.Gap), "a próxima trava")
			-- na pausa entre uma e outra o toque não conta (dois toques sem querer)
			t.check(not Play.Accept(game, presses, at + S.Gap - 0.01, 0) and #presses == 1, "toque na pausa")
		end
	end
	t.check(back / SEEDS > 1.2, "o ponteiro ao contrário aparece")
	-- martelar: quase nunca abre as cinco
	local opened = 0
	for seed = 1, SEEDS do
		local game, presses = Play.Make("Safe", seed), {}
		for k = 0, 1100 do
			Play.Accept(game, presses, k / 30, 0)
		end
		t.check(#presses <= S.Locks, "um toque por trava")
		opened += Play.Tally(game, presses, LATE).Hits
	end
	t.check(opened / SEEDS < 0.5, "martelar abriu " .. opened / SEEDS)
	-- o tempo acaba: o que faltou não abre, e o jogo acaba também
	local slow = Play.Make("Safe", 3)
	local open = {}
	Play.Accept(slow, open, slow.Items[1].At + slow.Items[1].Aim / slow.Items[1].Speed, 0)
	local over = Play.Tally(slow, open, slow.Items[1].At + S.Time)
	t.check(over.Over and over.Hits == 1 and near(Play.EndsAt(slow, open), slow.Items[1].At + S.Time + S.Tail), "o tempo acabou")
	t.check(not Play.Accept(slow, open, slow.Items[1].At + S.Time + 0.01, 0), "depois do tempo não vale")
	t.check(not Play.Tally(slow, open, slow.Items[1].At + S.Time - 0.01).Over, "ainda dava tempo")

	---------------------------------------------------------------------
	-- CHINELADA!
	---------------------------------------------------------------------
	local C = P.Slap
	for seed = 1, SEEDS do
		local game = Play.Make("Slap", seed)
		t.eq(#game.Items, C.Count + C.Dogs)
		local dogs, busy = 0, {}
		for n, head in game.Items do
			dogs += if head.Bad then 1 else 0
			t.check((head.Thing == "Caramelo") == head.Bad, "o caramelo é o que não pode")
			t.check(head.Lane >= 1 and head.Lane <= C.Holes and head.Lane % 1 == 0, "bueiro que não existe")
			t.check(head.At >= (busy[head.Lane] or 0) + C.Rest - 1e-9, "dois no mesmo bueiro")
			t.check(head.Stay >= 0.7 and head.Stay <= 2, "dá tempo de ver e de acertar")
			busy[head.Lane] = head.At + head.Stay
			local before = game.Items[n - 1]
			if before then
				t.check(head.At > before.At and not (head.Bad and before.Bad), "um de cada vez, e nunca dois caramelos seguidos")
				t.check(head.Lane ~= before.Lane, "o mesmo bueiro duas vezes seguidas")
			end
		end
		t.check(dogs == C.Dogs and not game.Items[1].Bad and not game.Items[2].Bad, "os caramelos, nunca logo no começo")
		t.check(game.Items[#game.Items].Stay < game.Items[1].Stay, "o ritmo acelera")
	end
	local slap = Play.Make("Slap", 4)
	local cop = slap.Items[1]
	local bark
	for _, head in slap.Items do
		if head.Bad then
			bark = head
			break
		end
	end
	for _, case in { { -0.01, "Miss" }, { 0.01, "Hit" }, { cop.Stay - 0.01, "Hit" }, { cop.Stay + 0.01, "Miss" } } do
		t.eq(Play.Judge(slap, cop, { { T = cop.At + case[1], V = cop.Lane } }), case[2])
	end
	t.eq(Play.Judge(slap, cop, { { T = cop.At + 0.3, V = cop.Lane % C.Holes + 1 } }), "Miss")
	t.check(Play.Judge(slap, bark, {}) == "Clear" and Play.Judge(slap, bark, { { T = bark.At + 0.3, V = bark.Lane } }) == "Miss", "o caramelo: deixar em paz é o certo")
	-- acertou o caramelo: perde um ponto e o PERFEITO!, mesmo pegando todos os guardas
	local naughty = {}
	for _, head in slap.Items do
		Play.Accept(slap, naughty, head.At + head.Stay * 0.5, head.Lane)
	end
	local tally = Play.Tally(slap, naughty, LATE)
	t.check(tally.Hits == slap.Good and tally.Bad == C.Dogs and Play.Score(slap, tally) == slap.Good - C.Dogs and not Play.Perfect(slap, tally), "chinelada no caramelo")
	-- a chinela que não acertou ninguém demora mais para voltar; a que acertou, quase nada
	local list = {}
	t.check(Play.Accept(slap, list, cop.At + 0.1, cop.Lane), "acertou")
	t.check(not Play.Accept(slap, list, cop.At + 0.1 + C.Quick - 0.01, 1) and Play.Accept(slap, list, cop.At + 0.1 + C.Quick + 0.01, cop.Lane), "a chinela volta")
	t.check(not Play.Accept(slap, list, cop.At + 0.1 + C.Quick + C.Lost - 0.02, 2), "a segunda no mesmo guarda se perde: demora")
	-- martelar todos os bueiros em volta não dá medalha
	for seed = 1, SEEDS do
		local game, presses = Play.Make("Slap", seed), {}
		for k = 0, 1100 do
			Play.Accept(game, presses, k / 30, #presses % C.Holes + 1)
		end
		t.check(#presses <= P.Most and Play.Medal("Slap", Play.Score(game, Play.Tally(game, presses, LATE))) < 2, "martelar deu medalha na CHINELADA!")
	end

	---------------------------------------------------------------------
	-- PILHA!
	---------------------------------------------------------------------
	local K = P.Stack
	t.eq(K.Count, 12)
	for seed = 1, SEEDS do
		local game = Play.Make("Stack", seed)
		t.eq(#game.Items, K.Count)
		for n, bag in game.Items do
			local before = game.Items[n - 1]
			t.check(math.abs(bag.Lane) == 1 and near(Play.Swing(bag, 0), bag.Lane * K.Reach) and math.abs(Play.Swing(bag, 1.234)) <= K.Reach + 1e-9, "a sacola sai da ponta")
			t.check(near(Play.Swing(bag, math.pi / 2 / bag.Speed), 0), "e passa pelo meio")
			if before then
				t.check(bag.Speed > before.Speed and bag.Lane == -before.Lane, "cada vez mais rápido, um lado de cada vez")
			end
		end
	end
	-- a conta do andar: solta a `off` do meio, no mesmo jogo
	local stack = Play.Make("Stack", 8)
	local function drop(presses: { any }, off: number)
		local run = Play.Run(stack, presses)
		local bag = stack.Items[run.Stage]
		-- a hora em que ela passa por off, na primeira ida
		local u = math.acos(math.clamp(off / (bag.Lane * K.Reach), -1, 1)) / bag.Speed
		t.check(Play.Accept(stack, presses, run.Since + u, 0), "solta")
		return Play.Run(stack, presses)
	end
	local pile = {}
	local run = drop(pile, 0)
	t.check(#run.Floors == 1 and near(run.Floors[1].W, K.Wide) and near(run.Floors[1].X, 0) and run.Floors[1].Perfect and run.Streak == 1, "o primeiro andar inteiro")
	run = drop(pile, 0.8)
	t.check(#run.Floors == 2 and near(run.Floors[2].W, K.Wide - 0.8) and near(run.Floors[2].X, 0.4) and not run.Floors[2].Perfect and run.Streak == 0, "o que ficou para fora cai")
	t.check(near(run.Results[2].Off, 0.8) and near(run.Results[2].Cut, 0.8), "o pedaço que caiu")
	run = drop(pile, 0.4 + K.Perfect * 0.9)
	t.check(#run.Floors == 3 and near(run.Floors[3].W, K.Wide - 0.8) and near(run.Floors[3].X, 0.4) and run.Floors[3].Perfect, "quase no meio encaixa certinho")
	run = drop(pile, 0.4 - K.Wide + 0.8 + K.Least * 0.5)
	t.check(#run.Floors == 3 and run.Results[4].Hit == false and run.Stage == 5, "errou inteira: ela cai e a pilha fica como estava")
	for _ = 1, K.Streak do
		run = drop(pile, 0.4)
	end
	t.check(near(run.Floors[#run.Floors].W, K.Wide - 0.8) and run.Streak == K.Streak, "certinha: do mesmo tamanho")
	run = drop(pile, 0.4)
	t.check(#run.Floors == 4 + K.Streak and near(run.Floors[#run.Floors].W, math.min(K.Wide, K.Wide - 0.8 + K.Grow)), "depois de três seguidas, a sacola engorda")
	t.eq(Play.Tally(stack, pile, LATE).Hits, 4 + K.Streak)
	-- soltar sem olhar não faz a pilha
	local lucky = 0
	for seed = 1, SEEDS do
		local game, presses = Play.Make("Stack", seed), {}
		for k = 0, 1100 do
			Play.Accept(game, presses, k / 30, 0)
		end
		lucky = math.max(lucky, Play.Medal("Stack", Play.Tally(game, presses, LATE).Hits))
	end
	t.eq(lucky, 0, "martelar deu medalha na PILHA!")
	-- errar um pouco (40 ms para cada lado, como gente boa de dedo) chega na prata; bem mais que isso, não faz os doze
	local function shaky(seed: number, ms: number): number
		local game, presses = Play.Make("Stack", seed), {}
		local rng = t.require("ReplicatedStorage/Shared/Rng").new(seed)
		while true do
			local now = Play.Run(game, presses)
			local bag = game.Items[now.Stage]
			if not bag then
				break
			end
			local top = now.Floors[#now.Floors]
			local u = math.acos(math.clamp((if top then top.X else 0) / (bag.Lane * K.Reach), -1, 1)) / bag.Speed
			if not Play.Accept(game, presses, now.Since + u + rng:NextNumber(-ms, ms) / 1000, 0) then
				break
			end
		end
		return Play.Tally(game, presses, LATE).Hits
	end
	local fine, poor = 0, 0
	for seed = 1, SEEDS do
		fine += shaky(seed, 60)
		poor += shaky(seed, 160)
	end
	t.check(fine / SEEDS > 9.5 and poor / SEEDS < 9.5 and poor / SEEDS > 3, `a pilha de quem é bom ({fine / SEEDS}) e de quem está aprendendo ({poor / SEEDS})`)

	---------------------------------------------------------------------
	-- as medalhas, o sorteio, os toques que vão para os vizinhos e o save
	---------------------------------------------------------------------
	for _, kind in Play.Kinds do
		local bronze, silver, gold = Play.Goals(kind)
		t.check(bronze >= 2 and bronze < silver and silver < gold and gold == Play.Top(kind), kind .. ": os degraus das medalhas")
		t.check(Play.Medal(kind, bronze - 1) == 0 and Play.Medal(kind, bronze) == 1 and Play.Medal(kind, silver - 1) == 1 and Play.Medal(kind, silver) == 2 and Play.Medal(kind, gold - 1) == 2 and Play.Medal(kind, gold) == 3, kind .. ": a medalha")
	end
	t.eq(Play.Medal("Hop", nil), 0)

	-- o sorteio: todos vêm, e nunca o mesmo duas vezes seguidas
	local seen: { [string]: number }, last = {}, nil
	local luck = t.require("ReplicatedStorage/Shared/Rng").new(1)
	for _ = 1, 600 do
		local kind = Play.Draw(last, luck:NextFloat())
		t.check(kind ~= last and table.find(Play.Kinds, kind) ~= nil, "o mesmo jogo duas vezes seguidas")
		seen[kind], last = (seen[kind] or 0) + 1, kind
	end
	for _, kind in Play.Kinds do
		t.check((seen[kind] or 0) > 50, kind .. " quase não vem: " .. tostring(seen[kind]))
	end
	t.check(Play.Draw(nil, 0) == "Hop" and Play.Draw(nil, 0.9999) == "Stack" and Play.Draw(nil, 1) == "Stack" and Play.Draw("Stack", 1) == "Slap", "as pontas do sorteio")

	-- quando o jogo escolhido paga: só Every depois do começo do último que pagou
	t.check(near(Play.PaysAt(100, 0), 100 + P.Every[1]) and near(Play.PaysAt(100, 1), 100 + P.Every[2]) and Play.PaysAt(nil, 0.5) == 0, "quando paga de novo")

	-- o atributo dos toques vai e volta; texto estragado vira lista vazia, e a hora fica com milésimos
	for _, kind in Play.Kinds do
		local presses = plays(Play.Make(kind, 21))
		local back2 = Play.DecodePresses(Play.EncodePresses(presses))
		t.eq(#back2, #presses)
		for i, press in presses do
			t.check(math.abs(back2[i].T - press.T) <= 0.00051 and back2[i].V == press.V, kind .. ": o toque mudou no caminho")
		end
		t.check(#Play.EncodePresses(presses) < 600, "o atributo ficou grande")
		t.check(Play.Decode(Play.Encode(3, kind, 77, 1766600000.5)).Kind == kind, kind .. ": o atributo do jogo")
	end
	for _, bad in { "", "x", "1:2:3", ";;", 7, {} } :: { any } do
		t.eq(#Play.DecodePresses(bad), 0)
	end
	t.eq(#Play.DecodePresses(nil), 0)

	-- o save: só os seis, inteiros, até o teto de cada um; o resto some
	local clean = Play.Clean({ Best = { Hop = 5.7, Catch = 1e9, Laser = -3, Safe = 0 / 0, Slap = "9", Dance = 4 }, Gold = { Hop = true, Catch = 1, Dance = 1, All = 7, Safe = 0 }, Lixo = 1 })
	t.check(same(clean, { Best = { Hop = 5, Catch = Play.Top("Catch") }, Gold = { Hop = 1, Catch = 1, All = 1 } }), "o save saneado")
	for _, bad in { "x", 5, {}, { Best = 3, Gold = "a" } } :: { any } do
		t.check(same(Play.Clean(bad), { Best = {}, Gold = {} }), "save estragado vira vazio")
	end
	t.check(same(Play.Clean(nil), { Best = {}, Gold = {} }), "save novo")

	-- o fim de um jogo no save: o recorde só sobe; o primeiro ouro de cada jogo dá o prêmio uma vez na vida, e o sexto dá também o grande
	local toys = Play.Clean(nil)
	local won = Play.Finish(toys, "Hop", 3)
	t.check(toys.Best.Hop == 3 and won.Record and won.Medal == Play.Medal("Hop", 3) and not won.First and not won.All, "o primeiro recorde")
	won = Play.Finish(toys, "Hop", 2)
	t.check(toys.Best.Hop == 3 and not won.Record, "o recorde não desce")
	t.check(not Play.Finish(toys, "Hop", 0).Record, "zero não é recorde")
	for n, kind in Play.Kinds do
		won = Play.Finish(toys, kind, Play.Top(kind))
		t.check(won.First and won.Up and won.Medal == 3 and won.All == (n == #Play.Kinds), kind .. ": o primeiro ouro")
		won = Play.Finish(toys, kind, Play.Top(kind))
		t.check(not won.First and not won.All and not won.Up and not won.Record, kind .. ": o ouro de novo não dá nada")
	end
	t.eq(toys.Gold.All, 1)
	t.check(not Play.Finish(Play.Clean(toys), "Hop", Play.Top("Hop")).First, "nem depois de salvar e carregar")
	t.check(not Play.Finish(toys, "Dance", 5).Record and toys.Best.Dance == nil, "jogo que não existe não entra no save")

	-- o que a base mostra: um atributo curto no modelo da esteira, com os recordes (deles saem as medalhas) e a coroa
	local shown = Play.DecodeToys(Play.EncodeToys(toys))
	for _, kind in Play.Kinds do
		t.check(shown.Medal[kind] == 3 and shown.Best[kind] == Play.Top(kind), kind .. ": o ouro no quadro")
	end
	t.check(shown.Crown == true, "os seis de ouro: a coroa")
	t.eq(Play.EncodeToys({ Best = { Safe = 3, Hop = 2 } }), "2;0;0;3;0;0;0")
	shown = Play.DecodeToys("2;0;0;3;0;0;0")
	t.check(shown.Best.Safe == 3 and shown.Medal.Safe == Play.Medal("Safe", 3) and shown.Medal.Hop == 0 and shown.Best.Hop == 2 and shown.Crown == false, "só o que ele tem")
	-- se um dia o jogo ficar mais comprido, quem já ganhou o ouro continua com ele
	t.eq(Play.DecodeToys(Play.EncodeToys({ Best = { Hop = 3 }, Gold = { Hop = 1 } })).Medal.Hop, 3)
	for _, bad in { "", "zzz", 5, "1;2", "1;2;3;4;5;6;7;8", ";;;;;;" } :: { any } do
		local none = Play.DecodeToys(bad)
		t.check(none.Medal.Hop == 0 and none.Medal.Stack == 0 and none.Best.Safe == 0 and none.Crown == false, "atributo estragado: sem medalha")
	end
	t.eq(Play.EncodeToys("lixo"), "0;0;0;0;0;0;0")
end
