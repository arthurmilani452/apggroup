-- O túnel da casa: as contas (Shared/TunnelRules), o servidor (Game/Tunnel, com perfil, relógio e corpo de mentira) e onde ele entra no jogo.
return function(t)
	local T = t.require("ReplicatedStorage/Shared/TunnelRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local HomeLayout = t.require("ReplicatedStorage/Shared/HomeLayout")
	local C = Config.Tunnel
	local T0 = 1798200000
	local MINUTE, HOUR = 60, 3600

	-- os números do dono -------------------------------------------------------------------------------------------------
	t.eq(#C.Stops, 6, "seis paradas")
	t.eq(#C.Stops, Config.Map.ActiveZones, "uma por zona aberta")
	local PRICES = { 150e3, 600e3, 2e6, 5e6, 12e6, 25e6 }
	local TIMES = { 5 * MINUTE, 20 * MINUTE, HOUR, 3 * HOUR, 6 * HOUR, 10 * HOUR }
	for i, stop in C.Stops do
		t.eq(stop.Zone, i, "a parada " .. i .. " é a da zona " .. i)
		t.eq(stop.Price, PRICES[i], "o preço da parada " .. i)
		t.eq(stop.Time, TIMES[i], "o tempo da parada " .. i)
	end
	t.eq(C.House, 3, "pede a casa de tijolo")
	t.eq(C.Rest, 20, "20 s entre viagens")
	t.eq(C.Safe, 3, "3 s protegido")
	t.eq(C.Ride, 2.6, "a viagem dura 2,6 s")
	t.check(C.Jump > 0 and C.Jump < C.Ride, "o corpo muda de lugar no meio da viagem")
	t.check(C.Prompt < C.Reach, "a tela oferece de mais perto do que o servidor aceita")

	-- o save -------------------------------------------------------------------------------------------------------------
	local function same(got, level, digging, msg)
		t.eq(got.Level, level, msg .. ": paradas")
		t.eq(got.Digging, digging, msg .. ": obra")
	end
	same(T.Clean(nil), 0, 0, "save antigo")
	same(T.Clean("x"), 0, 0, "texto")
	same(T.Clean({ Level = 0 / 0, Digging = math.huge }), 0, 0, "número estragado")
	same(T.Clean({ Level = -3, Digging = -5 }), 0, 0, "negativo")
	same(T.Clean({ Level = 2.7, Digging = T0 + 0.5 }), 2, T0, "quebrado: vira inteiro")
	same(T.Clean({ Level = 99, Digging = T0 }), 6, 0, "com as seis não há obra")
	same(T.Clean({ Level = "4", Digging = "9" }), 0, 0, "texto no lugar do número")
	local raw = { Level = 1, Digging = T0 }
	local clean = T.Clean(raw)
	clean.Level = 5
	t.eq(raw.Level, 1, "a limpeza devolve outra tabela")
	-- uma hora impossível (o relógio estragado) nunca deixa a obra maior do que ela é
	same(T.Clean({ Level = 0, Digging = T0 + 99 * HOUR }, T0), 0, T0 + C.Stops[1].Time, "a obra nunca passa do tempo dela")
	same(T.Clean({ Level = 0, Digging = T0 + 60 }, T0), 0, T0 + 60, "a que está no prazo não muda")

	-- a obra -------------------------------------------------------------------------------------------------------------
	local s = T.Clean(nil)
	t.eq(T.Next(s), 1, "a primeira é o Bairro")
	t.eq(T.Open(s, T0), 0, "nada aberto")
	t.eq(T.Left(s, T0), nil, "ninguém cavando")
	local price, why = T.Dig(s, 1, 2, 1e9, T0)
	t.check(price == nil and why == "TUNNEL_HOUSE", "casa de madeira: não")
	-- o aviso fala da base como ela é hoje (LevelBook): o minério e o nível em que ela ganha essa casa
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local first = 1
	while LevelRules.Gives(first).House < C.House do
		first += 1
	end
	for lang, words in { pt = Strings.pt, en = Strings.en } do
		local ore = string.lower(words["ORE_" .. LevelRules.Ore(first).Id])
		t.check(string.find(string.lower(words.TUNNEL_HOUSE), ore, 1, true) ~= nil and string.find(words.TUNNEL_HOUSE, tostring(first), 1, true) ~= nil, lang .. ": o túnel diz que base ele pede")
	end
	price, why = T.Dig(s, 1, 3, 149999, T0)
	t.check(price == nil and why == "NO_MONEY", "sem dinheiro: não")
	price, why = T.Dig(s, 2, 3, 1e9, T0)
	t.check(price == nil and why == "TUNNEL_ORDER", "fora da ordem: não")
	for _, bad in { 0, -1, 7, 1.5, "1", true, {}, 0 / 0 } do
		price, why = T.Dig(s, bad, 3, 1e9, T0)
		t.check(price == nil and why == "TUNNEL_ORDER", "parada torta: não")
	end
	price, why = T.Dig(s, nil, 3, 1e9, T0)
	t.check(price == nil and why == "TUNNEL_ORDER", "sem dizer a parada: não")
	same(s, 0, 0, "recusado, nada muda")
	price = T.Dig(s, 1, 3, 150000, T0)
	t.eq(price, 150000, "com o dinheiro certinho, começa")
	same(s, 0, T0 + 300, "a obra tem hora para acabar")
	t.eq(T.Left(s, T0), 300, "faltam 5 min")
	t.eq(T.Left(s, T0 + 299), 1, "falta 1 s")
	t.eq(T.Open(s, T0 + 299), 0, "ainda não abriu")
	t.eq(T.News(s, T0 + 299), nil, "sem novidade")
	price, why = T.Dig(s, 1, 3, 1e9, T0 + 1)
	t.check(price == nil and why == "TUNNEL_DIGGING", "o mesmo pedido outra vez: já está cavando")
	price, why = T.Dig(s, 2, 3, 1e9, T0 + 1)
	t.check(price == nil and why == "TUNNEL_DIGGING", "uma obra por vez")
	-- pronta: já leva, mesmo sem a pessoa ter visto
	t.eq(T.Left(s, T0 + 300), nil, "acabou")
	t.eq(T.Open(s, T0 + 300), 1, "abriu")
	t.eq(T.News(s, T0 + 300), 1, "e é novidade")
	t.eq(T.Next(s), 1, "enquanto ela não vê, a próxima da lista ainda é esta")
	t.eq(T.Settle(s, T0 + 299), nil, "antes da hora não inaugura")
	t.eq(T.Settle(s, T0 + 300), 1, "inaugura")
	same(s, 1, 0, "inaugurada")
	t.eq(T.Settle(s, T0 + 300), nil, "uma vez só")
	t.eq(T.News(s, T0 + 300), nil, "vista, não é mais novidade")
	-- cavar a próxima sem ter visto a de antes: as duas coisas de uma vez
	T.Dig(s, 2, 3, 1e9, T0 + 400)
	same(s, 1, T0 + 1600, "a segunda")
	price = T.Dig(s, 3, 3, 1e9, T0 + 1600)
	t.eq(price, 2e6, "a segunda acabou: a terceira pode começar")
	same(s, 2, T0 + 1600 + HOUR, "e a segunda ficou inaugurada")
	-- até o fim
	local clock, spent = T0, 0
	s = T.Clean(nil)
	for i = 1, 6 do
		local cost = T.Dig(s, i, 4, 1e9, clock)
		spent += cost
		clock += C.Stops[i].Time
		t.eq(T.Open(s, clock), i, "parada " .. i .. " aberta")
	end
	T.Settle(s, clock)
	same(s, 6, 0, "linha completa")
	t.check(T.Full(s), "linha completa: o carrinho é de ouro")
	t.eq(T.Next(s), nil, "não há sétima")
	price, why = T.Dig(s, 7, 4, 1e9, clock)
	t.check(price == nil and why == "MAX_LEVEL", "com as seis, acabou")
	t.eq(spent, 44750000, "o que custa a linha toda")
	t.eq(clock - T0, 20 * HOUR + 25 * MINUTE, "e quanto tempo de obra")

	-- as recusas da viagem --------------------------------------------------------------------------------------------------
	local function ask(over)
		local a = { Own = true, Near = true, House = 3, Stop = 2, Open = 3, Wait = 0 }
		for k, v in over or {} do
			a[k] = v
		end
		return a
	end
	t.eq(T.Refuse(ask()), nil, "tudo certo: vai")
	for _, case in
		{
			{ { Own = false }, "TUNNEL_NOT_YOURS", "a casa é de outro" },
			{ { Near = false }, "TUNNEL_FAR", "longe do alçapão" },
			{ { House = 2 }, "TUNNEL_HOUSE", "a casa voltou a ser de madeira (ficha limpa)" },
			{ { Carrying = true }, "TUNNEL_BAG", "com malote" },
			{ { Mala = true }, "TUNNEL_BAG", "com mala" },
			{ { Chased = true }, "TUNNEL_CHASED", "com a polícia atrás" },
			{ { Jailed = true }, "TUNNEL_NOT_NOW", "preso" },
			{ { Knocked = true }, "TUNNEL_NOT_NOW", "no chão" },
			{ { Busy = true }, "TUNNEL_NOT_NOW", "na corrida, na roda" },
			{ { Stop = 4 }, "TUNNEL_CLOSED", "parada que ainda não existe" },
			{ { Stop = 0 }, "TUNNEL_CLOSED", "parada zero" },
			{ { Stop = 1.5 }, "TUNNEL_CLOSED", "meia parada" },
			{ { Stop = "1" }, "TUNNEL_CLOSED", "texto" },
			{ { Wait = 12 }, "TUNNEL_WAIT", "a espera" },
		}
	do
		t.eq(T.Refuse(ask(case[1])), case[2], case[3])
	end
	t.eq(T.Refuse({ Stop = 1, Open = 1 }), "TUNNEL_NOT_YOURS", "sem saber de quem é a casa: não")
	-- o malote manda em qualquer outra coisa: a mensagem que ensina é a dele
	t.eq(T.Refuse(ask({ Carrying = true, Chased = true, Wait = 9, Stop = 6 })), "TUNNEL_BAG", "o motivo que mais ensina vem primeiro")

	-- os bueiros ---------------------------------------------------------------------------------------------------------------
	local sewers = { { X = 420.6, Z = 9, Zone = 2 }, { X = 305, Z = -9, Zone = 2 }, { X = 669.8, Z = 9, Zone = 3 }, { X = 572, Z = -9, Zone = 3 }, { X = 1335, Z = 9, Zone = 6 }, { X = 1463, Z = -9, Zone = 6 } }
	t.eq(T.Middle(1), 165, "o meio do Bairro")
	t.eq(T.Middle(6), 1365, "o meio do Centro Financeiro")
	t.eq(T.Spot(sewers, 2), 1, "Praia: o mais perto do meio")
	t.eq(T.Spot(sewers, 3), 3, "Deserto")
	t.eq(T.Spot(sewers, 6), 5, "Centro Financeiro")
	t.eq(T.Spot(sewers, 1), nil, "sem bueiro na zona: quem chama procura outra tampa")

	-- "CHEGA X s ANTES" ------------------------------------------------------------------------------------------------------------
	local far = T.Saves({ X = 0, Z = 160 }, { X = 1335, Z = 9 }, 22)
	t.check(far > 55 and far < 70, "zona 6 a 22 studs/s: perto de um minuto (deu " .. far .. ")")
	t.check(T.Saves({ X = 0, Z = 160 }, { X = 144, Z = -9 }, 16) > 8, "zona 1 também poupa")
	t.check(T.Saves({ X = 0, Z = 160 }, { X = 1335, Z = 9 }, 32) < far, "quem corre mais poupa menos")
	t.eq(far % 1, 0, "segundos inteiros")
	for _, speed in { 0, -4, 0 / 0, math.huge } do
		t.check(T.Saves({ X = 0, Z = 160 }, { X = 1335, Z = 9 }, speed) >= 0, "velocidade torta não estraga o número")
	end
	local last = 0
	for zone = 1, 6 do
		local n = T.Saves({ X = 0, Z = 160 }, { X = T.Middle(zone), Z = 9 }, 24)
		t.check(n > last, "cada parada poupa mais que a de antes")
		last = n
	end

	-- quanto a obra demora, por extenso
	for _, case in { { 300, "5 min" }, { 1200, "20 min" }, { 3600, "1 h" }, { 3 * HOUR, "3 h" }, { 5400, "1 h 30 min" }, { 20, "1 min" } } do
		t.eq(T.Span(case[1]), case[2], "o tempo da obra: " .. case[1])
	end

	-- o texto do terreno (o que quem visita também vê) ----------------------------------------------------------------------------------
	for _, state in { { Level = 0, Digging = 0 }, { Level = 3, Digging = T0 + 50 }, { Level = 6, Digging = 0 } } do
		local back = T.Decode(T.Encode(state))
		same(back, state.Level, state.Digging, "vai e volta")
	end
	for _, bad in { "", "abc", "9|9|9", 7, false } do
		same(T.Decode(bad), 0, 0, "texto torto")
	end
	same(T.Decode(nil), 0, 0, "sem texto")

	----------------------------------------------------------------------------------------------------------------------------
	-- o servidor
	----------------------------------------------------------------------------------------------------------------------------
	local Server = t.require("ServerScriptService/Game/Tunnel")
	Server.Warn = function() end
	local ME = { UserId = 7 }

	-- um mundo de mentira: o relógio só anda quando o teste manda
	local function world(over)
		local w = {
			now = T0, clock = 1000, allow = true, own = true, near = true, look = {}, went = {}, done = {}, go = true,
			profile = { CanSave = true, Final = false, Data = { Wallet = 1e9, House = 3, Tunnel = { Level = 0, Digging = 0 } } },
		}
		for k, v in over or {} do
			w[k] = v
		end
		w.data = w.profile and w.profile.Data
		w.sys = Server.Make({
			Profile = function() return w.profile end,
			Allow = function() return w.allow end,
			Now = function() return w.now end,
			Clock = function() return w.clock end,
			Where = function() return w.own, w.near end,
			Look = function(_, riding) -- some no alçapão: para o jogo ele está escondido, e a própria viagem não pode se recusar por isso
				local look = table.clone(w.look)
				look.Busy = look.Busy or (w.hidden and not riding) or nil
				return look
			end,
			Go = function(_, stop, may)
				table.insert(w.went, stop)
				w.may = may
				return w.go
			end,
			Saves = function() return { 1, 2, 3, 4, 5, 6 } end,
			Done = function(_, what, value)
				table.insert(w.done, what .. ":" .. tostring(value))
				if w.boom then error("deu ruim") end
			end,
		})
		return w
	end

	-- a compra: cobra uma vez só ----------------------------------------------------------------------------------------------
	local w = world()
	local ok, out = w.sys.Dig(ME, 1)
	t.check(ok == true and out.Stop == 1 and out.Ready == T0 + 300, "começou")
	t.eq(w.data.Wallet, 1e9 - 150000, "cobrou")
	t.eq(w.done[1], "Dig:1", "e avisou o jogo (salvar, placar, State)")
	for _ = 1, 20 do
		ok, out = w.sys.Dig(ME, 1)
		t.check(ok == false and out == "TUNNEL_DIGGING", "o pedido repetido não começa outra")
	end
	t.eq(w.data.Wallet, 1e9 - 150000, "vinte pedidos juntos: cobrou uma vez só")
	t.eq(#w.done, 1, "e avisou uma vez só")
	w.now += 300
	ok, out = w.sys.Dig(ME, 1)
	t.check(ok == false and out == "TUNNEL_ORDER", "um pedido atrasado da parada 1, com ela já pronta, não paga a 2")
	t.eq(w.data.Wallet, 1e9 - 150000, "nem cobra")
	ok = w.sys.Dig(ME, 2)
	t.eq(ok, true, "a parada 2")
	t.eq(w.data.Wallet, 1e9 - 750000, "cobrou a 2")
	same(w.data.Tunnel, 1, T0 + 300 + 1200, "no save")
	-- a base grande paga o preço da base grande (LevelRules.Price): o que o servidor tira é o que ele responde
	w = world()
	w.data.Farm, w.data.Wallet = 20, 1e16
	local price20 = T.Price(1, 20)
	ok, out = w.sys.Dig(ME, 1)
	t.check(ok == true and out.Price == price20 and price20 > 150000 * 1e6, "o preço do nível 20")
	t.eq(w.data.Wallet, 1e16 - price20, "e foi ele que saiu da carteira")
	-- dinheiro contado
	w = world()
	w.data.Wallet = 150000
	t.eq(w.sys.Dig(ME, 1), true, "com o dinheiro certinho")
	t.eq(w.data.Wallet, 0, "zerou")
	w = world()
	w.data.Wallet = 149999
	ok, out = w.sys.Dig(ME, 1)
	t.check(ok == false and out == "NO_MONEY", "faltou um dólar")
	t.eq(w.data.Wallet, 149999, "não cobra")
	-- quem não pode
	for _, case in
		{
			{ { allow = false }, nil, "pedidos demais" },
			{ { own = false }, "TUNNEL_NOT_YOURS", "na casa de outro" },
			{ { near = false }, "TUNNEL_FAR", "longe do alçapão" },
		}
	do
		w = world(case[1])
		ok, out = w.sys.Dig(ME, 1)
		t.check(ok == false and out == case[2], case[3])
		t.eq(w.data.Wallet, 1e9, case[3] .. ": não cobra")
		same(w.data.Tunnel, 0, 0, case[3])
	end
	for _, profile in
		{
			{ CanSave = false, Final = false, Data = { Wallet = 1e9, House = 4 } },
			{ CanSave = true, Final = true, Data = { Wallet = 1e9, House = 4 } },
			{ CanSave = true, Final = false },
		}
	do
		w = world({ profile = profile })
		t.eq(w.sys.Dig(ME, 1), false, "sem poder salvar, não vende")
		if profile.Data then t.eq(profile.Data.Wallet, 1e9, "nem cobra") end
	end
	w = world()
	w.data.Tunnel = nil
	t.eq(w.sys.Dig(ME, 1), true, "save antigo, sem o campo")
	w = world({ boom = true })
	t.eq(w.sys.Dig(ME, 1), true, "um erro no que vem depois não desfaz a compra")
	t.eq(w.data.Wallet, 1e9 - 150000, "que já está paga")

	-- a viagem -----------------------------------------------------------------------------------------------------------------
	local function digger(level, over)
		local one = world(over)
		if one.data then one.data.Tunnel = { Level = level, Digging = 0 } end
		return one
	end
	w = digger(3)
	ok, out = w.sys.Ride(ME, 2)
	t.check(ok == true and out.Stop == 2, "foi para a Praia")
	t.eq(w.went[1], 2, "o corpo também")
	t.eq(w.done[1], "Ride:2", "e o jogo sabe")
	t.eq(w.data.Wallet, 1e9, "viajar é de graça")
	ok, out = w.sys.Ride(ME, 2)
	t.check(ok == false and out == "TUNNEL_WAIT", "de novo, na hora: espera")
	w.clock += 19.9
	ok, out = w.sys.Ride(ME, 1)
	t.check(ok == false and out == "TUNNEL_WAIT", "19,9 s: ainda não")
	t.eq(#w.went, 1, "ninguém saiu do lugar")
	w.clock += 0.2
	t.eq(w.sys.Ride(ME, 1), true, "20 s: vai")
	-- nunca com malote, com polícia, preso, ocupado, nem da casa dos outros
	for _, case in
		{
			{ { look = { Carrying = true } }, "TUNNEL_BAG", "com malote" },
			{ { look = { Mala = true } }, "TUNNEL_BAG", "com mala" },
			{ { look = { Chased = true } }, "TUNNEL_CHASED", "com a polícia atrás" },
			{ { look = { Jailed = true } }, "TUNNEL_NOT_NOW", "preso" },
			{ { look = { Knocked = true } }, "TUNNEL_NOT_NOW", "no chão" },
			{ { look = { Busy = true } }, "TUNNEL_NOT_NOW", "na corrida" },
			{ { own = false }, "TUNNEL_NOT_YOURS", "da casa dos outros" },
			{ { near = false }, "TUNNEL_FAR", "longe" },
			{ { allow = false }, nil, "pedidos demais" },
		}
	do
		w = digger(6, case[1])
		for stop = 1, 6 do
			ok, out = w.sys.Ride(ME, stop)
			t.check(ok == false and out == case[2], case[3] .. ": parada " .. stop)
		end
		t.eq(#w.went, 0, case[3] .. ": o corpo não sai do lugar")
		-- e a recusa não gasta a espera
		w.look, w.own, w.near, w.allow = {}, true, true, true
		t.eq(w.sys.Ride(ME, 1), true, case[3] .. ": resolvido, vai na hora")
	end
	w = digger(6)
	w.data.House = 2
	ok, out = w.sys.Ride(ME, 1)
	t.check(ok == false and out == "TUNNEL_HOUSE", "ficha limpa: o túnel espera a casa de tijolo voltar")
	-- só até onde cavou
	w = digger(2)
	for _, stop in { 3, 6, 0, -1, 7, 1.5, "2", {}, true } do
		ok, out = w.sys.Ride(ME, stop)
		t.check(ok == false and out == "TUNNEL_CLOSED", "parada fechada: " .. tostring(stop))
	end
	ok, out = w.sys.Ride(ME, nil)
	t.check(ok == false and out == "TUNNEL_CLOSED", "sem dizer a parada")
	-- a que está sendo cavada abre na hora certa
	w = digger(0)
	w.data.Tunnel = { Level = 0, Digging = T0 + 10 }
	ok, out = w.sys.Ride(ME, 1)
	t.check(ok == false and out == "TUNNEL_CLOSED", "ainda cavando")
	w.now += 10
	t.eq(w.sys.Ride(ME, 1), true, "pronta: já leva")
	same(w.data.Tunnel, 1, 0, "e quem viajou nela já a viu")
	-- no meio da viagem o servidor pergunta outra vez: pegou um malote no caminho? volta
	w = digger(3)
	w.sys.Ride(ME, 1)
	t.eq(w.may(), true, "no meio: tudo certo")
	w.look = { Carrying = true }
	t.eq(w.may(), false, "pegou malote no caminho: não sai do outro lado")
	w.look = { Chased = true }
	t.eq(w.may(), false, "a polícia o achou no caminho: não sai do outro lado")
	w.look, w.near, w.own = {}, false, false
	t.eq(w.may(), true, "no meio ele não está mais em pé no salão: isso não conta")
	w.hidden = true
	t.eq(w.may(), true, "e está escondido por causa da própria viagem: também não conta")
	w = digger(3, { hidden = true })
	ok, out = w.sys.Ride(ME, 1)
	t.check(ok == false and out == "TUNNEL_NOT_NOW", "escondido numa lixeira ou no bueiro: não viaja")
	-- o corpo não pôde ir (sem corpo, sem a tampa): não gasta a espera nem conta como viagem
	w = digger(3, { go = false })
	ok, out = w.sys.Ride(ME, 1)
	t.check(ok == false and out == "TUNNEL_NOT_NOW", "o corpo não pôde ir")
	t.eq(#w.done, 0, "não conta como viagem")
	w.go = true
	t.eq(w.sys.Ride(ME, 1), true, "e a espera não foi gasta")

	-- a novidade --------------------------------------------------------------------------------------------------------------------
	w = world()
	w.data.Tunnel = { Level = 1, Digging = T0 - 5 }
	t.eq(w.sys.Seen(ME), 2, "abriu o mapa: a parada 2 está inaugurada")
	same(w.data.Tunnel, 2, 0, "no save")
	t.eq(w.sys.Seen(ME), nil, "uma vez só")
	w = world({ own = false })
	w.data.Tunnel = { Level = 1, Digging = T0 - 5 }
	t.eq(w.sys.Seen(ME), nil, "só em casa")
	-- o que vai para a tela
	w = world()
	w.data.Tunnel = { Level = 2, Digging = T0 + 40 }
	local state = w.sys.State(ME)
	t.eq(state.Level, 2, "State: as paradas")
	t.eq(state.Digging, T0 + 40, "State: a hora")
	t.eq(#state.Saves, 6, "State: quanto cada uma poupa")
	t.eq(state.Wait, nil, "sem espera")
	w.sys.Ride(ME, 1)
	state = w.sys.State(ME)
	t.check(state.Wait > 19 and state.Wait <= 20, "State: quanto falta para a próxima viagem")
	w.sys.Leave(ME)
	t.eq(w.sys.State(ME).Wait, nil, "saiu do servidor: nada guardado na memória")
	t.eq(world({ profile = { CanSave = false, Data = {} } }).sys.State(ME), nil, "sem save: sem túnel")

	-- os textos ---------------------------------------------------------------------------------------------------------------------
	for _, lang in { "pt", "en" } do
		for _, key in
			{
				"TUNNEL_NOT_YOURS", "TUNNEL_FAR", "TUNNEL_HOUSE", "TUNNEL_BAG", "TUNNEL_CHASED", "TUNNEL_NOT_NOW", "TUNNEL_CLOSED", "TUNNEL_WAIT", "TUNNEL_ORDER", "TUNNEL_DIGGING",
				"TUNNEL_SIGN_NAME", "TUNNEL_SIGN_JOB", "TUNNEL_FULL", "TUNNEL_SAVES", "TUNNEL_LOOK", "TUNNEL_HATCH",
			}
		do
			t.check(Strings[lang][key] ~= nil, lang .. "." .. key)
		end
		for i = 1, #C.Stops do
			t.check(Strings[lang]["TUNNEL_STOP_" .. i] ~= nil, lang .. ": o nome da parada " .. i)
		end
	end
	t.eq(Strings.pt.TUNNEL_SIGN_NAME, "OBRAS DOUTOR TATU", "a placa")
	t.eq(Strings.pt.TUNNEL_SIGN_JOB, "PRAZO É PRAZO (MAIS OU MENOS)", "o que ela promete")
	t.eq(Strings.pt.TUNNEL_FULL, "LINHA COMPLETA", "com as seis")
	t.check(string.find(Strings.pt.TUNNEL_SAVES, "{n}", 1, true) ~= nil, "CHEGA {n} s ANTES")

	-- o lugar no salão ------------------------------------------------------------------------------------------------------------------
	local L = HomeLayout.Tunnel
	local half = L.Size / 2
	local x0, x1, z0, z1 = L.X - half, L.X + half, L.Z - half, L.Z + half
	local function overlaps(a0, a1, b0, b1)
		return a0 < b1 and b0 < a1
	end
	for i, c in HomeLayout.Clear do
		t.check(not (overlaps(x0, x1, c.X0, c.X1) and overlaps(z0, z1, c.Z0, c.Z1)), "o alçapão não entra na faixa livre " .. i)
	end
	for level = C.House, HomeLayout.Levels do
		for i, s6 in HomeLayout.Solids[level] do
			if s6[3] < 8 then
				t.check(not (overlaps(x0, x1, s6[1], s6[2]) and overlaps(z0, z1, s6[5], s6[6])), "casa " .. level .. ": o alçapão não bate no móvel " .. i)
			end
		end
	end
	local door = HomeLayout.Enter
	t.check(math.abs(L.X - door[1]) > half + 2, "quem entra não cai em cima dele")
	t.check(x1 <= HomeLayout.Room.X1 and z1 <= HomeLayout.Room.Z1 - 1, "dentro do salão")

	-- onde ele entra no jogo ---------------------------------------------------------------------------------------------------------------
	local function has(path, text, msg)
		t.check(string.find(t.readFile("avenida/src/" .. path), text, 1, true) ~= nil, msg)
	end
	has("ServerScriptService/Game/Data.luau", "Tunnel = { Level = 0, Digging = 0 }", "o campo novo tem padrão no save")
	has("ServerScriptService/Game/Economy.luau", "Registry.Tunnel.State(player)", "vai no State")
	has("ServerScriptService/Game/Plots.luau", 'plot:SetAttribute("Tunnel"', "o terreno diz como está a obra")
	has("ServerScriptService/Main.server.luau", '"Tunnel"', "liga com o servidor")
	has("ServerScriptService/Game/Remotes.luau", "Remotes.Tunnel", "o pedido da tela")
	has("ServerScriptService/Game/Tunnel.luau", "To = ", "o aviso diz onde a pessoa vai sair")
	has("StarterPlayer/StarterPlayerScripts/ClientMain.client.luau", "pcall(Tunnel.On, kind, data)", "a tela ouve os avisos")
	has("StarterPlayer/StarterPlayerScripts/ClientMain.client.luau", "module.NightNote(bag)", "a linha no cartão da volta, junto com a da mala")
	has("StarterPlayer/StarterPlayerScripts/ClientMain.client.luau", "pcall(Tunnel.SetSnapshot, snapshot)", "o State chega ao mapa")
end
