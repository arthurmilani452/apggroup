-- O carro-forte (Shared/ArmoredRules, Config.Armored): a hora, o caminho, a pancadaria e o prêmio
return function(t)
	local A = t.require("ReplicatedStorage/Shared/ArmoredRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local N = t.require("ReplicatedStorage/Shared/NoteRules")
	local C = Config.Armored
	local P = C.Path

	-- a hora: a cada 10 minutos, longe da hora em que as lojas enchem
	local first = A.Next(0)
	t.eq(first, C.Offset)
	t.eq(A.Next(first), first + 600, "a saída de agora já é a de agora: a próxima é daqui a 10 minutos")
	for _, now in { 1766600000, 1766600123.7, 1766599999.99 } do
		local at = A.Next(now)
		t.check(at > now and at - now <= 600, "sempre a próxima")
		t.eq((at - C.Offset) % 600, 0)
		t.check(at % 300 >= 60 and at % 300 <= 240, "não cai em cima da rodada das lojas")
	end

	-- o caminho: contínuo, na mão certa, sem encostar nas viaturas (|Z| 15,8), no meio-fio (24) nem no chafariz (raio 11)
	local park, last = A.ParkAt(), A.End()
	local half = C.Size.Wide / 2
	local px, pz = A.At(0)
	t.eq(px, P.Gate, "sai de trás do portão")
	for s = 0, math.floor(last * 2) do
		local x, z, ux, uz = A.At(s / 2)
		t.check(math.sqrt((x - px) ^ 2 + (z - pz) ^ 2) <= 0.62, "sem pulo no caminho em " .. s / 2)
		t.check(math.abs(ux * ux + uz * uz - 1) < 1e-6, "aponta para algum lugar")
		px, pz = x, z
		for _, corner in { { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } } do
			local cx = x + ux * corner[1] * C.Size.Long / 2 - uz * corner[2] * half
			local cz = z + uz * corner[1] * C.Size.Long / 2 + ux * corner[2] * half
			-- na avenida, longe das viaturas; na praça a traseira abre na meia-volta, sem chegar perto dos painéis do ranking
			t.check(math.abs(cz) < (if cx > 46 then 12 elseif cx > 39.5 then 13 else 13.6), string.format("dentro da rua em %.0f (%.1f, %.1f)", s / 2, cx, cz))
			t.check(math.sqrt(cx * cx + cz * cz) > 13, "longe do chafariz")
			t.check(cx > 23.4 or math.abs(cz) < 4.2 or math.abs(cz) > 12.6, string.format("fora dos canteiros (%.1f, %.1f)", cx, cz))
		end
	end
	local _, z500, ux = A.At(P.Gate - 500)
	t.check(z500 < -4 and ux < -0.99, "desce pela mão direita de quem vai para a praça")
	local _, back = A.At(last - P.Gate + 500)
	t.check(back > 4, "e volta pela outra")
	local x, z, vx = A.At(park)
	t.check(math.abs(x - P.Park) < 1e-6 and math.abs(z + P.BayZ) < 1e-6 and vx < -0.99, "na vaga, de costas para a avenida")
	t.check(math.sqrt(x * x + z * z) < Config.Map.PlazaRadius, "para dentro da praça")
	local front, side = A.Local(park, x - 5, z + 2)
	t.check(math.abs(front - 5) < 1e-6 and math.abs(side + 2) < 1e-6, "o ponto visto do carro")
	local gap = A.Gap(300, (A.At(300)) - 10, -5)
	t.check(gap and math.abs(gap - (10 - C.Size.Long / 2)) < 1e-6 and not A.Gap(300, (A.At(300)) - 10, 5) and not A.Gap(300, (A.At(300)) + 12, -5), "gente na frente é só na frente")
	-- alguém parado na rua: ele vê de longe, freia a tempo e chega nela devagar, na ida e na volta (mais depressa)
	for _, case in { { 300, "roll", C.Speed.Road }, { park + math.pi * P.Turn + 500, "leave", C.Speed.Home } } do
		local run, now = A.New(0), 0
		run.S, run.V, run.Phase = case[1], case[3], case[2]
		local px2, pz2 = A.At(case[1] + 90)
		local close = math.huge
		while run.S < case[1] + 90 - C.Size.Long / 2 - 1 and now < 60 do
			now += 0.1
			local ahead = A.Gap(run.S, px2, pz2)
			A.Tick(run, 0.1, now, ahead)
			if ahead and ahead < C.Ahead.Long - 1.5 and run.Wait < C.Ahead.Patience then
				close = math.min(close, C.Speed.Crawl + 1.5 - run.V)
			end
		end
		t.check(close > 0 and close < math.huge, string.format("chega devagar em quem está parado (%s: %.1f)", case[2], close))
		t.check(run.V <= C.Speed.Push + 1e-6, "e nunca passa correndo por ela")
	end

	-- a viagem inteira, sem ninguém: uns 50 s até a praça, a pausa, e embora. O contador bate com a viagem de verdade
	local function ride(blocked)
		local run, now, parked, left = A.New(0), 0, nil, nil
		local worst = 0
		while now < 400 do
			now += 0.1
			local eta = A.Eta(run.S)
			local what = A.Tick(run, 0.1, now, if blocked then blocked(run) else nil)
			if run.Phase == "roll" and not blocked then
				worst = math.max(worst, math.abs(eta + now - 0.1 - A.Eta(0)))
			end
			if what == "parked" then parked = now elseif what == "leave" then left = now elseif what == "gone" then return parked, left, now, worst end
		end
		return parked, left, nil, worst
	end
	local parked, left, gone, worst = ride()
	t.check(parked and parked > 45 and parked < 62, "chega em " .. tostring(parked))
	t.check(math.abs(parked - A.Eta(0)) < 1, "o contador sabe a hora da chegada")
	t.check(worst < 1.2, "e não pula no caminho: " .. worst)
	t.check(math.abs(left - parked - C.Stay) < 0.3 and C.Stay >= 60 and C.Stay <= 75, "a pausa do pastel")
	t.check(gone and gone - left < 45, "volta mais depressa: " .. tostring(gone))
	t.eq(A.Eta(park), 0)
	-- com gente parada na frente ele freia, espera um pouco e segue devagar: nunca fica preso
	local slow, _, over = ride(function(run) return if run.S > 300 and run.S < 330 then 3 else nil end)
	t.check(slow > parked + 2 and slow < parked + 12 and over, "alguém na frente atrasa pouco: " .. slow)
	t.check((ride(function() return 3 end)) ~= nil, "mesmo com gente o caminho inteiro ele chega")
	-- quem fica o tempo todo na frente (ou anda de costas logo fora do alcance do freio, ou entra e sai) não segura ele na rua: Out s depois de sair
	-- ele já sumiu, porque a corrida vem em seguida (Config.Race). E a pausa da praça continua inteira
	t.check(C.Offset + C.Out <= 430, "o teto, no relógio")
	t.check(gone < C.Out - 60, "sem ninguém na frente o teto nem aparece")
	local tick = 0
	for name, block in {
		parado = function() return 3 end,
		["de costas"] = function() return C.Ahead.Long + 0.4 end,
		["entra e sai"] = function()
			tick += 1
			return if tick % 45 < 25 then 2 else nil
		end,
		["na volta"] = function(run) return if run.Phase == "leave" then 1 else nil end,
		["bem na chegada"] = function(run) return if run.S > park - 60 and run.S < park then 0 else nil end,
	} do
		local came, went, over2 = ride(block)
		t.check(came and went and over2 and over2 <= C.Out, string.format("%s: some em %s", name, tostring(over2)))
		t.check(math.abs(went - came - C.Stay) < 0.3, name .. ": a pausa do pastel não encolhe")
	end
	-- estourado no último segundo da pausa, com gente na frente na ida e na volta
	do
		local run, now, last2 = A.New(0), 0, nil
		while now < 400 and not last2 do
			now += 0.1
			local what = A.Tick(run, 0.1, now, 3)
			if run.Phase == "parked" and now - run.Since >= C.Stay - 0.15 then
				run.Phase, run.Since = "cash", now
			end
			last2 = if what == "gone" then now else nil
		end
		t.check(last2 and last2 <= C.Out, "estourado no fim: some em " .. tostring(last2))
	end
	-- servidor engasgado (o passo anda menos que o relógio): na hora do teto ele some onde estiver
	do
		local run, now, last2 = A.New(0), 0, nil
		while now < 400 and not last2 do
			now += 0.5
			last2 = if A.Tick(run, 0.1, now, nil) == "gone" then now else nil
		end
		t.check(last2 and last2 <= C.Out + 0.5, "engasgado: some em " .. tostring(last2))
	end

	-- a pancadaria: um sozinho, com qualquer arma, dá conta dentro da pausa; com 7 dura uns 30 a 45 s
	local function fight(list, uptime, phase)
		local run = A.New(0)
		run.Phase, run.Since = phase or "parked", 0
		local soon = {}
		for i in list do
			soon[i] = i * 0.13
		end
		local now, before, broke = 0, 1, false
		while now < 300 and not broke do
			now += 0.05
			for i, w in list do
				local def = Config.Weapons[w[1]]
				if now >= soon[i] and not broke then
					local cycle = def.Cooldown + (if def.Magazine then def.Reload / def.Magazine else 0)
					soon[i] = now + cycle / uptime
					local ok, done = A.Strike(run, i, w[1], def.Damage * (1 + Config.Stars.DamagePerStar * ((w[2] or 1) - 1)), now)
					t.check(ok, "a pancada contou")
					t.check(run.Life <= before + 1e-9, "a barra nunca volta")
					before, broke = run.Life, done
				end
			end
		end
		return now, run, broke
	end
	for _, w in { "Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola" } do
		local alone = fight({ { w } }, 0.65)
		t.check(alone > 24 and alone < 36, "sozinho de " .. w .. ": " .. alone)
	end
	local full = fight({ { "Soco" }, { "Soco" }, { "Chinelo" }, { "TacoMadeira" }, { "PeDeCabra", 2 }, { "TacoAluminio" }, { "Pistola", 3 } }, 0.65)
	t.check(full >= 30 and full <= 45, "servidor cheio: " .. full)
	t.check(fight({ { "Soco", 5 } }, 0.65) < fight({ { "Soco" } }, 0.65), "estrela na arma adianta")
	-- na rua ele não quebra: a vida para na metade; parado na praça, sim, e uma vez só
	local _, road, brokeRoad = fight({ { "Pistola" } }, 1, "roll")
	t.check(not brokeRoad and math.abs(road.Life - C.Fight.RoadFloor) < 1e-9, "na rua para na metade: " .. road.Life)
	local _, run, broke = fight({ { "TacoMadeira" }, { "Soco" }, { "Soco" } }, 0.7)
	t.check(broke and run.Phase == "cash" and run.Life == 0, "estourou")
	t.check(not A.Strike(run, 1, "Soco", 5, 999), "depois de estourado ninguém bate")
	t.eq(A.Tick(run, 0.1, run.Since + C.Cash + 0.1, false), "leave", "e vai embora mancando")
	t.check(not A.Strike(run, 1, "Soco", 5, 999), "indo embora também não")
	for _, bad in { 0, -3, 0 / 0 } do
		t.check(not A.Strike(A.New(0), 1, "Soco", bad, 0), "dano estranho não conta")
	end

	-- quem mais bateu é por tempo batendo, não por força: soco e pistola disputam de igual para igual
	local duel = A.New(0)
	duel.Phase = "parked"
	for i = 1, 12 do
		A.Strike(duel, 7, "Soco", 5, i)
	end
	for i = 1, 6 do
		A.Strike(duel, 3, "Pistola", 35, i)
	end
	t.eq(A.Top(duel), 7, "bateu mais tempo")
	t.eq(A.Top(A.New(0)), nil, "ninguém bateu")

	-- os amassados
	t.eq(A.Stage(1), 0)
	t.eq(A.Stage(0.74), 1)
	t.eq(A.Stage(0.49), 2)
	t.eq(A.Stage(0.19), 3)
	t.eq(A.Stage(0), 3)

	-- o prêmio: uma viagem de roubo da zona da pessoa, que vem da arma dela; o iniciante tem o mínimo; quem mais bateu, um pouco a mais
	local want = { { {}, 1, C.Prize.Least }, { { Soco = 1 }, 1, C.Prize.Least }, { { Soco = 1, Chinelo = 1 }, 2, 300 }, { { TacoMadeira = 2 }, 3, 1500 }, { { PeDeCabra = 1 }, 4, 8000 }, { { Estilingue = 1 }, 5, 40000 }, { { Pistola = 1 }, 5, 40000 } }
	for _, case in want do
		t.eq(A.Zone(case[1]), case[2])
		local plain, top = A.Prize(case[1], false), A.Prize(case[1], true)
		local sum, more = 0, 0
		for _, v in plain.Values do
			sum += v
			t.check(v >= 1, "toda nota vale alguma coisa")
		end
		for _, v in top.Values do
			more += v
		end
		t.eq(sum, case[3], "zona " .. case[2])
		t.eq(#plain.Values, C.Prize.Notes)
		t.eq(#top.Values, C.Prize.Notes + C.Prize.TopNotes)
		t.check(#top.Values <= Config.NoteRain.Most, "cabem na chuva")
		t.eq(top.Gold, C.Prize.TopNotes)
		t.eq(plain.Gold, 0)
		t.check(more > sum and more <= sum * 1.2 + 1, "o a mais é pequeno")
	end
	t.eq(A.Zone(nil), 1, "sem save não quebra")
	t.check(C.Prize.Least <= 4 * Config.Shops.Pastelaria.Money, "o mínimo não passa de um item épico da Pastelaria")

	-- as notas: em volta das portas de trás, fora do carro, e o desenho muda de pessoa para pessoa
	for seed = 1, 40 do
		local spots = A.Spots(seed * 7919, C.Prize.Notes + C.Prize.TopNotes)
		t.eq(#spots, C.Prize.Notes + C.Prize.TopNotes, "cabem todas")
		for _, p in spots do
			local f, s = A.Local(park, p.X, p.Z)
			t.check(math.abs(f) > C.Size.Long / 2 + 2.5 or math.abs(s) > C.Size.Wide / 2 + 2.5, "ninguém fica com nota dentro do carro")
			t.check(math.abs(p.Z) <= 11.5 and p.X >= 26 and p.X <= 66, "na boca da praça")
		end
	end
	t.check(N.Lands(C.Prize.Notes) < 2, "caem depressa")
end
