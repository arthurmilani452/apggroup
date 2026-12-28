-- O CARTÃO DO LADRÃO no servidor (Game/Cards), com o relógio, as pessoas, o save e os envios de mentira: o arremesso só na saída, a marca que troca de
-- mão, dono da zona e da avenida, os avisos com limite, os contadores dos desenhos, a troca de desenho e onde ele entra no jogo.
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/CardRules")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Cards = t.require("ServerScriptService/Game/Cards")
	local C = Config.Card

	local function world()
		local w = { clock = 1000, now = 1766700000, people = {}, shown = {}, king = nil, paid = {}, sent = {}, shouts = {}, logs = {}, pushes = 0, night = false }
		function w.add(id: number, name: string, extra: any?)
			local player = { UserId = id, DisplayName = name, x = 0, z = 0, up = true, here = true }
			player.profile = { CanSave = true, Final = false, Data = { Farm = 1, Tutorial = 99, Stats = { Robberies = 0, Loot = 0, ShopsRobbed = {} }, Mark = { Style = "Pombo", Own = {}, Counts = {}, Day = 0, Zones = 0 } } }
			for k, v in extra or {} do
				player.profile.Data[k] = v
			end
			w.people[id] = player
			return player
		end
		w.system = Cards.Make({
			Clock = function() return w.clock end,
			Now = function() return w.now end,
			Profile = function(player) return player.profile end,
			Place = function(player)
				if player.up and player.here then
					return player.x, player.z
				end
				return nil, nil
			end,
			Show = function(id, who, stick) table.insert(w.shown, { Id = id, UserId = who.UserId, Name = who.Name, Style = who.Style, Stick = stick }) end,
			King = function(id) w.king = id end,
			Find = function(id)
				local player = w.people[id]
				return if player and player.here then player else nil
			end,
			Pay = function(player, money)
				w.paid[player.UserId] = (w.paid[player.UserId] or 0) + money
			end,
			Send = function(player, data) table.insert(w.sent, { To = player.UserId, Data = data }) end,
			Shout = function(player, money) table.insert(w.shouts, { player.UserId, money }) end,
			Log = function(_, event, value) table.insert(w.logs, { event, value }) end,
			Push = function() w.pushes += 1 end,
			Night = function() return w.night end,
		})
		-- anda `s` segundos, com os passos do servidor
		function w.run(s: number)
			local till = w.clock + s
			while w.clock < till do
				w.clock += C.Throw.Tick
				w.system.Step()
			end
		end
		function w.go(player, id: string, out: number, side: number?)
			local door = R.Door(id)
			player.x = door.X + door.OutX * out - door.OutZ * (side or 0)
			player.z = door.Z + door.OutZ * out + door.OutX * (side or 0)
		end
		-- rouba e sai pela porta
		function w.rob(player, id: string)
			w.go(player, id, -20)
			w.system.Robbed(player, id)
			w.run(0.5)
			w.go(player, id, 4)
			w.run(1.2)
		end
		-- os recados de um tipo para uma pessoa
		function w.told(player, what: string)
			local list = {}
			for _, m in w.sent do
				if m.To == player.UserId and m.Data.What == what then
					table.insert(list, m.Data)
				end
			end
			return list
		end
		return w
	end

	-- o arremesso: nada lá dentro; na saída, o cartão voa e gruda 0,7 s depois ----------------------------------------------
	local w = world()
	local ana = w.add(1, "Ana", { Weapons = { Soco = 1 } })
	w.go(ana, "Pastelaria", -20)
	w.system.Robbed(ana, "Pastelaria")
	w.run(3)
	t.eq(#w.shown, 0, "ainda dentro da loja: nada")
	w.go(ana, "Pastelaria", 4)
	w.run(0.2)
	t.eq(#w.shown, 1, "saiu: o cartão voa")
	t.check(math.abs(w.shown[1].Stick - (w.clock + C.Throw.Time)) < 0.4 and w.shown[1].Stick > w.clock, "a hora de grudar é daqui a 0,7 s")
	t.eq(w.shown[1].Name, "Ana")
	t.eq(w.shown[1].Style, "Pombo")
	t.eq(#w.sent, 0, "o recado espera grudar")
	w.run(1)
	local news = w.told(ana, "Stuck")
	t.eq(#news, 1, "grudou: um recado")
	t.eq(news[1].Shop, "Pastelaria")
	t.eq(news[1].Marks, 1)
	local ALL, BAIRRO = #R.Doors(), R.Total(1)
	t.eq(news[1].Total, ALL)
	t.eq(news[1].Next.Left, BAIRRO - 1, "o que falta para fechar o Bairro")
	t.eq(news[1].Next.Zone, 1)
	t.eq(w.king, 0, "a rua não é de ninguém")
	t.eq(ana.profile.Data.Mark.Counts.Pastelaria, 1, "a conta da Coxinha")
	w.run(5)
	t.eq(#w.shown, 1, "um roubo, um cartão")

	-- caiu, demorou, saiu longe -------------------------------------------------------------------------------------------
	w.go(ana, "Padaria", -10)
	w.system.Robbed(ana, "Padaria")
	w.run(0.5)
	ana.up = false
	w.run(0.5)
	ana.up = true
	w.go(ana, "Padaria", 4)
	w.run(2)
	t.eq(#w.shown, 1, "caiu com o malote: não tem cartão")
	w.go(ana, "Padaria", -10)
	w.system.Robbed(ana, "Padaria")
	w.run(C.Throw.Wait + 2)
	w.go(ana, "Padaria", 4)
	w.run(2)
	t.eq(#w.shown, 1, "ficou lá dentro tempo demais: não tem cartão")
	w.go(ana, "Padaria", -10)
	w.system.Robbed(ana, "Padaria")
	w.go(ana, "Padaria", 6, 200)
	w.run(0.2)
	t.eq(#w.shown, 2, "saiu longe da porta")
	t.check(w.shown[2].Stick <= w.clock, "o cartão aparece, sem voar")
	w.run(0.2)

	-- a zona inteira ------------------------------------------------------------------------------------------------------
	news = w.told(ana, "Stuck")
	local zone = R.Door("Pastelaria").Zone
	t.eq(R.Total(zone), 3, "no Bairro são três portas")
	t.eq(news[2].Zone, nil, "com duas, ainda não")
	t.eq(news[2].Next.Left, 1, "falta uma")
	w.rob(ana, "PetShop")
	news = w.told(ana, "Stuck")
	t.eq(news[3].Zone, zone, "as três do Bairro: dona da zona")
	local prize = R.Worth(zone, Formulas.FarmIncome(1))
	t.eq(news[3].ZoneMoney, prize)
	t.eq(w.paid[1], prize, "e o dinheiro entra uma vez")
	w.rob(ana, "Padaria")
	news = w.told(ana, "Stuck")
	t.eq(#news, 4)
	t.eq(news[4].Again, true, "a porta já era dela")
	t.eq(news[4].Zone, nil, "sem repetir a festa")
	t.eq(w.paid[1], prize, "nem o prêmio")
	w.now += 86400
	w.rob(ana, "Padaria")
	news = w.told(ana, "Stuck")
	t.eq(news[5].Zone, zone, "outro dia, com a zona ainda dela: vale de novo")
	t.eq(w.paid[1], prize * 2)

	-- cobriram a sua marca: um aviso, no máximo um a cada minuto ------------------------------------------------------------
	local beto = w.add(2, "Beto", { Mark = { Style = "Tatu", Own = { Tatu = true }, Counts = {}, Day = 0, Zones = 0 } })
	w.rob(beto, "Pastelaria")
	local covered = w.told(ana, "Covered")
	t.eq(#covered, 1)
	t.eq(covered[1].Shop, "Pastelaria")
	t.eq(covered[1].Name, "Beto")
	t.eq(w.shown[#w.shown].Style, "Tatu", "o desenho de quem cobriu")
	w.rob(beto, "Padaria")
	t.eq(#w.told(ana, "Covered"), 1, "o segundo no mesmo minuto não apita")
	w.run(C.Covered + 1)
	w.rob(ana, "Pastelaria")
	w.rob(beto, "Pastelaria")
	t.eq(#w.told(ana, "Covered"), 2, "passou um minuto: avisa de novo")
	ana.here = false
	w.rob(beto, "Quiosque")
	w.system.Forget(ana)
	local before = #w.sent
	w.rob(beto, "Sorveteria")
	t.eq(#w.sent, before + 1, "quem saiu do jogo não recebe nada")

	-- a avenida toda ------------------------------------------------------------------------------------------------------
	w = world()
	local lia = w.add(7, "Lia", { Farm = 10 })
	for i, door in R.Doors() do
		t.eq(#w.shouts, 0, "antes da última, silêncio")
		w.rob(lia, door.Id)
		t.eq(w.king, if i == ALL then 7 else 0, "a moldura dourada só com todas: " .. door.Id)
	end
	news = w.told(lia, "Stuck")
	t.eq(#news, ALL)
	t.eq(news[ALL].Avenue, true)
	t.eq(news[ALL].Next, nil, "não falta mais nada")
	local income = Formulas.FarmIncome(10)
	t.eq(news[ALL].AvenueMoney, R.Worth("Avenue", income))
	t.eq(#w.shouts, 1, "o servidor inteiro fica sabendo")
	t.eq(w.shouts[1][2], news[ALL].AvenueMoney)
	local sum = R.Worth("Avenue", income)
	for _, z in R.Zones() do
		sum += R.Worth(z, income)
	end
	t.eq(w.paid[7], sum, "as zonas e a avenida, uma vez cada")
	t.eq(lia.profile.Data.Mark.Counts.Avenida, 1, "a conta do Diamante")
	local gil = w.add(8, "Gil")
	w.rob(gil, "Posto")
	t.eq(w.king, 0, "cobriram uma: a moldura volta ao normal")
	local again = w.system.Next(lia)
	t.eq(again.Ids[1], "Posto", "a tela mostra a porta que falta")
	t.eq(again.Money, nil, "mas os prêmios de hoje já vieram: não promete outro")
	w.rob(lia, "Posto")
	t.eq(w.king, 7)
	t.eq(#w.shouts, 1, "o aviso para o servidor é um por dia")
	t.eq(w.paid[7], sum, "e o prêmio também")
	t.eq(w.told(lia, "Stuck")[ALL + 1].Avenue, true, "mas ela vê que a rua voltou a ser dela")
	-- dois no mesmo instante: vale quem ficou por último
	w.go(lia, "Arcade", -5)
	w.go(gil, "Arcade", -5)
	w.system.Robbed(gil, "Arcade")
	w.system.Robbed(lia, "Arcade")
	w.go(gil, "Arcade", 4)
	w.run(0.3)
	w.go(lia, "Arcade", 5)
	w.run(1.5)
	t.eq(w.shown[#w.shown].UserId, 7)
	t.eq(w.king, 7)

	-- os contadores e o desenho novo ----------------------------------------------------------------------------------------
	w = world()
	local rui = w.add(3, "Rui")
	for _ = 1, 5 do
		w.system.Count(rui, "Bueiro")
	end
	w.system.Count(rui, "Nada")
	w.system.Check({ rui })
	local style = w.told(rui, "Style")
	t.eq(#style, 1)
	t.eq(table.concat(style[1].Ids, ","), "Tatu", "cinco bueiros: o Tatu")
	t.check(w.pushes > 0, "a tela recebe o estado novo")
	w.system.Check({ rui })
	t.eq(#w.told(rui, "Style"), 1, "uma vez só")
	rui.profile.Data.Stats.Robberies = 100
	rui.profile.Data.Stats.ShopsRobbed.Cofrao = true
	rui.up = false
	w.system.Check({ rui })
	t.eq(#w.told(rui, "Style"), 1, "sem o boneco de pé (a tela pode nem existir), espera")
	rui.up = true
	w.system.Check({ rui })
	t.eq(table.concat(w.told(rui, "Style")[2].Ids, ","), "Porco,Fogo", "dois de uma vez: um recado só")
	local nina = w.add(4, "Nina", { Tutorial = 1 })
	nina.profile.Data.Stats.ShopsRobbed.Cofrao = true
	w.system.Check({ nina })
	t.eq(#w.told(nina, "Style"), 0, "no tutorial, nada de recado")
	w.rob(nina, "Pastelaria")
	t.eq(w.told(nina, "Stuck")[1].Quiet, true, "e o cartão voa, mas sem aviso por cima do tutorial")
	-- a entrega de noite
	for _, row in { { "loot", "Posto", 1 }, { "shop", "Posto", 2 }, { "invasion", nil, 2 }, { "shop", nil, 2 } } do
		w.night = true
		w.system.Delivered(rui, { Kind = row[1], ShopId = row[2] })
		t.eq(rui.profile.Data.Mark.Counts.Noite, row[3], "só o que veio das lojas conta")
	end
	w.night = false
	w.system.Delivered(rui, { Kind = "shop", ShopId = "Posto" })
	t.eq(rui.profile.Data.Mark.Counts.Noite, 2, "de dia não conta")

	-- trocar o desenho: os cartões que já estão na rua trocam junto -----------------------------------------------------------
	w.rob(rui, "Joalheria")
	w.rob(rui, "Relojoaria")
	local shown = #w.shown
	local ok, why = w.system.Pick(rui, "Diamante")
	t.eq(ok, false)
	t.eq(why, "MARK_LOCKED")
	t.eq(#w.shown, shown, "nada muda")
	ok = w.system.Pick(rui, "Porco")
	t.eq(ok, true)
	t.eq(#w.shown, shown + 2, "as duas portas dele")
	t.eq(w.shown[#w.shown].Style, "Porco")
	t.eq(w.shown[#w.shown].Stick, nil, "sem voar de novo")
	t.eq(w.system.State(rui).Style, "Porco")
	local nxt = w.system.Next(rui)
	t.check(nxt.Left > 0 and nxt.Money == R.Worth(nxt.Zone or "Avenue", Formulas.FarmIncome(1)), "o próximo prêmio, com quanto vale")

	-- sem save carregado: o cartão voa (é só a marca), sem prêmio e sem erro
	w = world()
	local zeca = w.add(5, "Zeca")
	zeca.profile = nil
	w.rob(zeca, "Pastelaria")
	w.rob(zeca, "Padaria")
	t.eq(#w.shown, 2)
	t.eq(w.paid[5], nil)
	t.eq((w.system.Pick(zeca, "Pombo")), false)
	t.eq(w.system.State(zeca), nil)
	w.system.Robbed(zeca, "Lugar que não existe")
	w.run(1)

	-- onde entra --------------------------------------------------------------------------------------------------------------
	local function has(path: string, text: string, why2: string)
		t.check(string.find(t.readFile("avenida/src/" .. path), text, 1, true) ~= nil, path .. ": " .. why2)
	end
	has("ServerScriptService/Game/Shops.luau", "Registry.Cards.Robbed(player, shopId)", "o gancho único de todos os lugares")
	has("ServerScriptService/Game/Hacker.luau", 'Registry.Cards.Count(r.player, "Hacker")', "hacker sem erro")
	has("ServerScriptService/Game/Missions.luau", 'Registry.Cards.Count(player, "Fuga")', "a fuga da polícia")
	has("ServerScriptService/Game/Escape.luau", 'Registry.Cards.Count(player, "Bueiro")', "o bueiro")
	has("ServerScriptService/Game/Carry.luau", "Registry.Cards.Delivered(player, m)", "a entrega")
	has("ServerScriptService/Game/Data.luau", 'Mark = { Style = "Pombo", Own = {}, Counts = {}, Day = 0, Zones = 0 }', "o campo do contrato")
	has("ServerScriptService/Game/Economy.luau", "Mark = if Registry.Cards then Registry.Cards.State(player) else nil", "o State")
	has("ServerScriptService/Main.server.luau", 'table.insert(SYSTEMS, "Cards")', "liga sozinho")
end
