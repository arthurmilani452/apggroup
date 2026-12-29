-- A ENTREGA PREMIADA (dono, 29/12): a mão quente, a entrega marcada e o primeiro roubo do dia em dobro (Shared/HaulBook e HaulRules, Game/Haul)
return function(t)
	local function shared(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Book, R, ArmRules, MissionRules = shared("Config"), shared("HaulBook"), shared("HaulRules"), shared("ArmRules"), shared("MissionRules")
	local H, M = Book.Hot, Book.Marks

	-- o que entra na conta: o caixa e o item das lojas, e mais nada
	for id in Config.Shops do
		t.check(R.Counts({ Kind = "shop", ShopId = id }), "o caixa de " .. id)
	end
	t.check(R.Counts({ Kind = "loot", ShopId = "Surf", Item = "Prancha" }), "o item de uma lojinha")
	for name, m in {
		invasao = { Kind = "invasion", Amount = 9 }, andar = { Kind = "invasion", Floor = 3 }, tesouro = { Kind = "treasure", Item = "Coxinha" }, banco = { Kind = "shop", ShopId = "Cofrao" },
		museu = { Kind = "shop", ShopId = "MuseuSol" }, sobra = { Kind = "shop", ShopId = "Posto", Plain = true }, semLoja = { Kind = "shop" }, torto = { Kind = "shop", ShopId = "Nada" },
	} do
		t.eq(R.Counts(m), false, name .. " não entra")
	end
	t.eq(R.Counts(nil), false)

	-- os degraus: sobem devagar até a metade a mais, e nunca passam dela
	t.eq(#H.Steps, 5, "cinco degraus de fogo")
	t.eq(R.Percent(#H.Steps), 50, "o teto que o dono aprovou")
	for step = 1, #H.Steps do
		t.check(R.Percent(step) > R.Percent(step - 1), "cada degrau paga mais")
	end
	t.eq(R.Percent(0), 0); t.eq(R.Percent(99), 0); t.eq(R.Percent(nil), 0)
	local lit = R.Lit(R.Clean(nil), 100, 0)
	t.eq(R.Step(lit, 0), 0, "o primeiro saco vai sem fogo")
	t.eq(R.Step(lit, 1), 1); t.eq(R.Step(lit, 40), 5, "no alto ele fica")
	-- esfria sem relógio na tela: um degrau a cada tanto
	t.eq(R.Streak(4, 1000, 1000 + H.Cool - 1), 4, "ainda quente")
	t.eq(R.Streak(4, 1000, 1000 + H.Cool), 3); t.eq(R.Streak(4, 1000, 1000 + 99 * H.Cool), 0, "e apaga")
	t.check(H.Cool >= 2 * Config.NextPrize.TripMax, "nem a volta mais longa, nem uma esteira no meio, apagam sozinhas")
	-- o descanso: tantos sacos, e só no dia seguinte ou depois de uma hora de jogo
	lit.Used = H.Fuel
	t.eq(R.Step(lit, 3), 0, "descansando")
	t.eq(R.Lit(lit, 100, H.Refill - 1).Used, H.Fuel, "ainda descansa")
	t.eq(R.Lit(R.Clean(lit), 100, H.Refill).Used, 0, "uma hora de jogo depois acende")
	t.eq(R.Lit(R.Clean(lit), 101, 10).Used, 0, "ou no outro dia")
	t.eq(R.Lit(R.Clean({ Day = 101, Used = 5, From = 0 }), 100, 10).Used, 5, "o relógio do outro servidor adiantado não acende de novo")

	-- o dobro do dia
	local s = R.Clean({ Twice = 99 })
	t.check(R.Double(s, 100, 2, 100), "no segundo dia já vale")
	t.eq(R.Double(s, 100, 1, 100), false, "no primeiro dia da vida, não")
	t.check(R.Double(s, 100, 1, 99), "hoje é o segundo, mesmo antes de a entrega contar o dia")
	t.eq(R.Double(R.Clean({ Twice = 100 }), 100, 9, 100), false, "uma vez por dia")
	t.eq(R.Double(s, 100, nil, nil), false, "save sem o contador de dias")

	-- a conta: cada a mais sobre o que o malote já pagaria. Somam, nunca se multiplicam
	local hot, twice = R.Extra(1000, 5, true)
	t.eq(hot .. " " .. twice, "500 1000")
	hot, twice = R.Extra(1000, 0, false)
	t.eq(hot + twice, 0)
	local worst = 40000 * 36 * 1e13 * Config.Bonus.Max -- o Lendário arco-íris no nível 30, com todos os bônus do jogo
	hot, twice = R.Extra(worst, 5, true)
	t.check((worst + hot + twice) / worst <= 2.5 + 1e-9, "no pior caso, duas vezes e meia: não explode")
	for _, bad in { 0, -5, 0 / 0, math.huge } do
		hot, twice = R.Extra(bad, 5, true)
		t.eq(hot + twice, 0, "número estranho não vira dinheiro")
	end

	-- as marcas: em ordem, cada vez mais longe, e para sempre
	t.eq(M.List[1].At .. " " .. M.List[2].At .. " " .. M.List[3].At, "5 10 25", "as que o dono aprovou")
	local last, gap = 0, 0
	local mark = 0
	for _ = 1, 40 do
		local at, row = R.Next(mark)
		t.check(at > last, "a seguinte")
		t.check(at - last >= math.min(5, gap) and at - last <= M.Every, "nunca mais longe que " .. M.Every)
		t.check(row.Parts or row.Decoder or row.Cookies or row.Arm, "e com prêmio")
		gap, last, mark = at - last, at, at
	end
	t.check(last > 5000, "não acaba: " .. last)
	for _, start in Config.Malas.Start do
		for _, row in M.List do
			t.check(row.At ~= start.At or row.Parts ~= nil, "na entrega da mala " .. start.Kind .. " o prêmio daqui é pequeno")
		end
	end
	t.eq(R.Due(0, 4), nil); t.eq(R.Due(0, 5), 5); t.eq(R.Due(5, 6), nil); t.eq(R.Due(5, 60), 50, "passou de várias: só a última"); t.eq(R.Due(1000, 1250), 1250)
	-- quem já jogava antes: a próxima, sem chuva de prêmios atrasados
	t.eq(R.Seal(R.Clean(nil), 300).Mark, 300); t.eq(R.Seal(R.Clean(nil), 299).Mark, 200); t.eq(R.Seal(R.Clean(nil), 0).Mark, 0); t.eq(R.Seal(R.Clean({ Mark = 10 }), 12).Mark, 10)
	t.eq(R.Seal(R.Clean(nil), "torto").Mark, 0)

	-- os prêmios existem no jogo
	local all = {}
	for _, def in Config.RareArms.List do
		all[def.Id] = true
	end
	for _, list in { M.List, M.Loop } do
		for _, row in list do
			local prize = R.Prize(row, nil, { Soco = 1 })
			t.check(prize.amount >= 1, "quantos")
			t.check(prize.kind ~= "Decoder" or Config.Decoders[prize.id] ~= nil and Config.Decoders[prize.id].Enabled, "decodificador de verdade")
		end
	end
	t.eq(R.Prize({ Arm = true }, nil, { Soco = 1, Estilingue = 1 }).id, "Galaxia", "a arma rara é de uma arma que ela já tem")
	t.eq(R.Prize({ Arm = true }, nil, { Soco = 1 }).id, "Pastel", "ou a primeira")
	t.eq(R.Prize({ Arm = true }, { Own = all }, {}).kind, "Decoder", "tem todas: outro prêmio")
	local p: any = { Parts = 3, Decoders = { Raro = 1 }, Looks = nil, Arms = nil }
	R.Give(p, { kind = "Parts", amount = 10 }); R.Give(p, { kind = "Decoder", amount = 1, id = "Raro" }); R.Give(p, { kind = "Cookie", amount = 3 }); R.Give(p, { kind = "Arm", amount = 1, id = "Cuco" })
	t.eq(p.Parts .. " " .. p.Decoders.Raro .. " " .. p.Looks.Cookies .. " " .. tostring(p.Arms.Own.Cuco) .. " " .. p.Arms.On.TacoAluminio, "13 2 3 true Cuco")

	-----------------------------------------------------------------
	-- o servidor
	-----------------------------------------------------------------
	local Haul = t.require("ServerScriptService/Game/Haul")
	local ME, SHOP, BANK = { UserId = 7 }, { Kind = "shop", ShopId = "Posto", Amount = 3500 }, { Kind = "shop", ShopId = "Cofrao", Amount = 9e5 }
	local DAY = 86400
	local function world(over: any?)
		local w: any = { now = 1.8e9, clock = 500, played = 4000, ready = true, logs = {}, dressed = 0 }
		w.today = MissionRules.Day(Config.Missions, w.now)
		w.profile = { CanSave = true, Final = false, Data = { Stats = { Delivered = 40 }, Tomorrow = { Days = 3, Last = w.today }, Weapons = { Soco = 1 }, Parts = 0, Decoders = {}, Haul = { Mark = 25, Twice = w.today } } }
		for key, value in over or {} do
			w.profile.Data[key] = value
		end
		w.data = w.profile.Data
		w.sys = Haul.Make({
			Profile = function() return w.profile end, Ready = function() return w.ready end, Now = function() return w.now end, Clock = function() return w.clock end,
			Played = function() return w.played end, Dress = function() w.dressed += 1 if w.boom then error("deu ruim") end end,
			Log = function(_, event, value) table.insert(w.logs, event .. ":" .. value) end,
			Warn = function() w.warned = (w.warned or 0) + 1 end, -- (o erro de propósito não suja o Output do servidor de teste)
		})
		-- um roubo inteiro: pega, anda, entrega. Devolve o degrau e o a mais
		function w.trip(m: any?)
			local bag = m or SHOP
			local run = w.sys.Begin(ME, bag)
			w.clock += 60
			w.played += 60
			local paid = w.sys.Pay(ME, bag, run, 1000)
			w.data.Stats.Delivered += 1
			return if run then run.Step else -1, if paid then paid.Extra else 0, paid
		end
		return w
	end

	local w = world()
	local seen = {}
	for _ = 1, 8 do
		local step, extra = w.trip()
		table.insert(seen, step .. "=" .. extra)
	end
	t.eq(table.concat(seen, " "), "0=0 1=100 2=200 3=300 4=400 5=500 0=0 0=0", "sobe, chega à metade a mais e o fogo descansa")
	t.eq(w.data.Haul.Used, H.Fuel, "no save: sair e voltar não acende de novo")
	w.played += H.Refill
	t.eq((w.trip()), 5, "uma hora de jogo depois ele volta, com a mão ainda quente")
	-- o último saco quente avisa que o fogo vai descansar
	w = world()
	local rest = {}
	for _ = 1, 6 do
		local _, _, paid = w.trip()
		table.insert(rest, tostring(paid and paid.Hot and paid.Hot.Rest))
	end
	t.eq(table.concat(rest, " "), "nil false false false false true")
	-- preso: zera; e zera também quando a polícia o pega com o saco do Banco
	for _, m in { SHOP, BANK } do
		w = world()
		w.trip(); w.trip(); w.trip()
		w.sys.Lost(ME, m, "police")
		t.eq((w.trip()), 0, "preso: começa do zero")
		t.eq((w.trip()), 1, "e esquenta de novo")
	end
	w = world()
	w.trip(); w.trip()
	w.sys.Lost(ME, { Kind = "invasion", Amount = 5 }, "knocked")
	t.eq((w.trip()), 2, "perder o que era da casa de outro não esfria a mão")
	w.sys.Lost(ME, SHOP, "knocked")
	t.eq((w.trip()), 0, "perder o saco da loja, sim (caiu, morreu ou resetou)")
	-- o Banco no meio não soma, não paga a mais e não zera
	w = world()
	w.trip()
	t.eq((w.trip(BANK)), -1, "o Banco fica de fora")
	t.eq((w.trip()), 1, "e a sequência continua")
	-- sair do servidor zera; e na lição não há fogo
	w.sys.OnPlayerRemoving(ME)
	t.eq((w.trip()), 0)
	w = world()
	w.ready = false
	w.trip()
	t.eq((w.trip()), 0, "no meio da lição, sem fogo")
	-- o que a pessoa viu no saco é o que vale: esfriar no caminho não tira
	w = world()
	w.trip(); w.trip()
	local run = w.sys.Begin(ME, SHOP)
	w.clock += 170
	t.eq(w.sys.Pay(ME, SHOP, run, 1000).Hot.Percent, 20)

	-- o dobro do dia: uma vez, some com a entrega, e não se perde com o saco
	w = world({ Haul = { Mark = 25, Twice = 0 } })
	t.eq(w.sys.State(ME).Double, true, "o bilhete já conta")
	run = w.sys.Begin(ME, SHOP)
	t.eq(run.Double, true, "e o aviso do roubo também")
	w.sys.Lost(ME, SHOP, "police")
	t.eq(w.sys.State(ME).Double, true, "perdeu o saco: o próximo ainda é o do dia")
	local _, extra, paid = w.trip()
	t.eq(extra .. " " .. tostring(paid.Twice), "1000 1000", "paga em dobro")
	t.eq(w.sys.State(ME).Double, false)
	_, extra = w.trip()
	t.eq(extra, 100, "o segundo do dia só tem a mão quente")
	-- (dois sacos decididos como dobro nunca pagam dois)
	w = world({ Haul = { Mark = 25, Twice = 0 } })
	local a, b = w.sys.Begin(ME, SHOP), w.sys.Begin(ME, SHOP)
	w.sys.Pay(ME, SHOP, a, 1000)
	paid = w.sys.Pay(ME, SHOP, b, 1000)
	t.eq(paid, nil, "uma vez por dia, haja o que houver")
	w = world({ Haul = { Mark = 0, Twice = 0 }, Tomorrow = { Days = 1, Last = MissionRules.Day(Config.Missions, 1.8e9) } })
	t.eq(w.sys.State(ME).Double, false, "no primeiro dia da vida não há dobro")
	w.now += DAY
	t.eq(w.sys.State(ME).Double, true, "no seguinte, sim")

	-- as marcas
	w = world({ Stats = { Delivered = 48 }, Haul = { Mark = 25 } })
	w.trip()
	local news = w.sys.Delivered(ME)
	t.eq(news.At .. " " .. news.Left .. " " .. news.Items[1].id .. " " .. tostring(news.Won), "50 1 Epico nil", "falta uma, e já se sabe o que é")
	w.trip()
	news = w.sys.Delivered(ME)
	t.eq(news.Number .. " " .. news.Won.kind .. " " .. w.data.Decoders.Epico .. " " .. w.data.Haul.Mark, "50 Decoder 1 50", "saiu o que estava prometido")
	t.eq(news.At .. " " .. news.Left, "75 25", "e a próxima já aparece")
	t.eq(w.sys.Delivered(ME).Won, nil, "a mesma entrega não paga duas vezes")
	-- quem já jogava antes disto
	w = world({ Stats = { Delivered = 320 }, Haul = { Mark = 0 } })
	w.sys.OnLoaded(ME)
	w.trip()
	news = w.sys.Delivered(ME)
	t.eq(tostring(news.Won) .. " " .. news.At .. " " .. news.Left, "nil 400 79", "só a próxima, sem os atrasados")
	-- a arma rara: na mão na hora, e um erro ao vestir não desfaz o prêmio
	w = world({ Stats = { Delivered = 99 }, Haul = { Mark = 75 }, Weapons = { Soco = 1, Pistola = 1 } })
	w.boom = true
	w.trip()
	news = w.sys.Delivered(ME)
	t.eq(news.Won.id .. " " .. tostring(w.data.Arms.Own.Arara) .. " " .. w.dressed .. " " .. tostring(news.Buy), "Arara true 1 nil")
	-- sem poder salvar, nada muda
	w = world()
	w.profile.CanSave = false
	t.eq(w.sys.Begin(ME, SHOP), nil); t.eq(w.sys.Delivered(ME), nil); t.eq(w.sys.State(ME), nil); t.eq(w.sys.Pay(ME, SHOP, { Step = 5, Double = true }, 1000), nil)

	-----------------------------------------------------------------
	-- ligado no jogo
	-----------------------------------------------------------------
	local function has(source: string, part: string, msg: string)
		t.check(string.find(source, part, 1, true) ~= nil, msg)
	end
	local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
	local paidAt, albumAt = string.find(carry, "Registry.Haul.Pay(player, m, state.run, paid)", 1, true), string.find(carry, "Registry.Album.Extra(player, value)", 1, true)
	t.check(paidAt ~= nil and albumAt ~= nil and paidAt > albumAt, "a conta vem depois dos bônus e do álbum")
	t.check((string.find(carry, "Economy.AddWallet(player, paid)", 1, true) or 0) > (paidAt or math.huge), "e antes da carteira")
	has(carry, "Registry.Haul.Lost(player, state.m, reason)", "toda perda de saco passa por aqui")
	has(t.readFile("avenida/src/ServerScriptService/Main.server.luau"), 'table.insert(SYSTEMS, "Haul")', "o servidor liga")
	has(t.readFile("avenida/src/ServerScriptService/Game/Data.luau"), "Haul = { Mark = 0, Twice = 0, Day = 0, Used = 0, From = 0 }", "o campo do save")
	has(t.readFile("avenida/src/ServerScriptService/Game/Economy.luau"), "Registry.Haul.State(player)", "vai no State")
end
