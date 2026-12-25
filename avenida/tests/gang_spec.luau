-- As contas das quadrilhas (Shared/GangRules): o nome, os pontos, os baús, a ficha do bando e a semana de cada pessoa. O servidor é o gang_server_spec.
return function(t)
	local Rules = t.require("ReplicatedStorage/Shared/GangRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local C = Config.Gang
	local MONDAY = 1797811200 + 3 * 3600 -- 2026-12-21 00:00 de Brasília: começa a semana 2026-52
	local WEEK = 7 * 86400

	-- a semana
	t.eq(Rules.Week(MONDAY), "2026-52", "segunda 00:00 de Brasília")
	t.eq(Rules.Week(MONDAY - 1), "2026-51", "um segundo antes ainda é a outra")
	t.eq(Rules.LastWeek(MONDAY), "2026-51", "a passada")
	t.eq(Rules.LastWeek(MONDAY + WEEK - 1), "2026-51", "a passada, no último segundo")
	for _, at in { MONDAY, MONDAY + 1, MONDAY + 3 * 86400 + 777, MONDAY + WEEK - 1 } do
		t.eq(Rules.WeekStart(at), MONDAY, "o começo da semana")
		t.eq(Rules.WeekLeft(at), MONDAY + WEEK - at, "o que falta")
	end
	t.eq(Rules.Week(MONDAY + 2 * WEEK), "2027-01", "virou o ano")
	t.check(Rules.Week(MONDAY + 2 * WEEK) > Rules.Week(MONDAY + WEEK), "a chave cresce com o tempo")

	-- o nome: só das listas, nas duas línguas, sem repetir e curto o bastante para o painel
	t.check(#C.First >= 14 and #C.Second >= 18, "14 x 18 nomes")
	t.eq(#C.Emblems, 12, "12 emblemas")
	t.eq(#C.Colors, 8, "8 cores")
	for language, texts in Strings do
		local seen, longest = {}, 0
		for _, a in C.First do
			for _, b in C.Second do
				local one, two = texts["GANG_A_" .. a], texts["GANG_B_" .. b]
				t.check(type(one) == "string" and type(two) == "string", language .. ": falta o texto de " .. a .. " ou " .. b)
				local name = string.gsub(string.gsub(texts.GANG_NAME, "{a}", one), "{b}", two)
				t.check(not seen[name], language .. ": nome repetido " .. name)
				seen[name] = true
				longest = math.max(longest, utf8.len(name))
			end
		end
		t.check(longest <= 24, language .. ": nome comprido demais (" .. longest .. ")")
	end
	local look = Rules.Look("Bonde", "Pastel", "Pombo", 3)
	t.check(look ~= nil, "um nome das listas")
	for _, bad in { { "Bobo", "Pastel", "Pombo", 3 }, { "Bonde", "Feio", "Pombo", 3 }, { "Bonde", "Pastel", "Cavalo", 3 }, { "Bonde", "Pastel", "Pombo", 9 }, { "Bonde", "Pastel", "Pombo", 0 }, { "Bonde", "Pastel", "Pombo", 1.5 }, { {}, "Pastel", "Pombo", 3 } } do
		t.eq(Rules.Look(bad[1], bad[2], bad[3], bad[4]), nil, "fora das listas não vale")
	end
	t.eq(Rules.Encode(look), "Bonde,Pastel,Pombo,3", "o texto do atributo")
	t.eq(Rules.Encode(Rules.Decode("Bonde,Pastel,Pombo,3")), "Bonde,Pastel,Pombo,3", "vai e volta")
	for _, bad in { "", "Bonde", "Bonde,Pastel,Pombo,99", 7 } do
		t.eq(Rules.Decode(bad), nil, "texto torto")
	end
	t.eq(Rules.Decode(nil), nil, "sem texto")

	-- os pontos: iguais para rico e pobre (nem o valor nem o tempo entram na conta)
	local function zoneOf(id)
		local shop = ShopBook.Any(id)
		return shop and shop.Zone
	end
	local function worth(m)
		return Rules.Points(Rules.Kind(m, zoneOf))
	end
	for id, shop in Config.Shops do
		if shop.Enabled then
			t.eq(worth({ Kind = "shop", ShopId = id, Amount = 1 }), math.min(shop.Zone, C.Zones), "o caixa vale a zona: " .. id)
			t.eq(worth({ Kind = "loot", ShopId = id, Amount = 1e9 }), math.min(shop.Zone, C.Zones), "o item da vitrine também: " .. id)
		end
	end
	for id, shop in Config.SmallShops do
		if shop.Enabled then
			t.eq(worth({ Kind = "shop", ShopId = id }), math.min(shop.Zone, C.Zones), "a lojinha vale a zona: " .. id)
		end
	end
	t.eq(worth({ Kind = "shop", ShopId = "MuseuSol" }), 6, "Museu")
	t.eq(worth({ Kind = "shop", ShopId = "Cofrao" }), 10, "Banco")
	t.eq(worth({ Kind = "invasion", VictimId = 5 }), 3, "invasão")
	t.eq(worth({ Kind = "invasion", VictimId = 5, Revenge = 900 }), 4, "vingança")
	t.eq(worth({ Kind = "invasion", VictimId = 5, Revenge = 0 }), 3, "sem o extra é invasão comum")
	t.eq(worth({ Kind = "invasion", VictimId = 5, Revenge = { For = 1, Extra = 900, Done = true } }), 4, "a vingança que pagou")
	t.eq(worth({ Kind = "invasion", VictimId = 5, Revenge = { For = 1, Extra = 900 } }), 3, "o malote da vingança de outra pessoa é invasão comum")
	t.eq(Rules.Points("Armored"), 5, "carro-forte")
	t.eq(Rules.Points("Jail"), 2, "fuga da cadeia")
	t.eq(Rules.Points("Robot"), 10, "Delegado Robô")
	for _, m in { { Kind = "shop" }, { Kind = "shop", ShopId = "Nada" }, {}, 7 } do
		t.eq(worth(m), 0, "o que não é golpe não conta")
	end
	t.eq(Rules.Points("Shop", 0 / 0), 0, "zona torta")
	t.eq(Rules.Points("Bobagem"), 0, "tipo que não existe")

	-- os baús
	local want = { { 0, 0 }, { 24, 0 }, { 25, 1 }, { 69, 1 }, { 70, 2 }, { 149, 2 }, { 150, 3 }, { 279, 3 }, { 280, 4 }, { 449, 4 }, { 450, 5 }, { 9999, 5 } }
	for _, w in want do
		t.eq(Rules.Level(w[1]), w[2], w[1] .. " pontos")
	end
	local goal, left = Rules.Next(21)
	t.eq(goal .. ":" .. left, "25:4", "faltam 4")
	goal, left = Rules.Next(450)
	t.eq(tostring(goal) .. ":" .. left, "nil:0", "o baú inteiro")
	-- o próximo baú na linha do PRÓXIMO PRÊMIO: o que falta para ELA, no passo dela, e nunca pressa inventada
	local function line(points, mine, took, zone)
		local p = Rules.Prize({ Points = points, Mine = mine, Took = took }, zone or 2, 60)
		return if p then ("%s %s %d %d/%d %ds"):format(p.Id, p.Key, p.N, p.Have, p.Need, p.Seconds) else "nada"
	end
	t.eq(Rules.Prize(nil, 2, 60), nil, "antes do estado chegar")
	t.eq(Rules.Prize({ Need = 0, Left = 5 }, 2, 60), nil, "sem bando")
	t.eq(line(0, 0, 0), "BauQuadrilha1 GANG_LEFT 25 0/25 780s", "13 voltas de 2 pontos")
	t.eq(line(21, 9, 0), "BauQuadrilha1 GANG_LEFT 4 21/25 120s", "faltam 4")
	t.eq(line(24, 9, 0, 5), "BauQuadrilha1 GANG_LEFT_ONE 1 24/25 60s", "falta 1: uma volta")
	t.eq(line(118, 46, 2, 5), "BauQuadrilha3 GANG_LEFT 32 48/80 420s", "a barra vai de um baú ao outro")
	t.eq(line(23, 1, 0), "BauQuadrilha1 GANG_LEFT 4 21/25 120s", "faltam 2 do bando, mas 4 dela: vale o que falta para ela")
	t.eq(line(30, 2, 0), "BauQuadrilha1 GANG_LEFT 3 2/5 120s", "já abriu para o bando e só espera os pontos dela")
	t.eq(line(30, 5, 1), "BauQuadrilha2 GANG_LEFT 40 5/45 1200s", "recebeu: o próximo")
	t.eq(line(460, 1, 0), "BauQuadrilha1 GANG_LEFT 4 1/5 120s", "os cinco abertos, e ela ainda não ganhou nenhum")
	t.eq(line(460, 80, 5), "nada", "os cinco já são dela")
	t.eq(line(0, 0, 0, 0), "BauQuadrilha1 GANG_LEFT 25 0/25 1500s", "zona torta conta 1 ponto por volta")
	local minutes = { 3, 5, 8, 12, 20 }
	for level, n in minutes do
		t.eq(Rules.Money(level, 100, 1), n * 60 * 100, "minutos da máquina no baú " .. level)
		t.check(Rules.Money(level, 0, 5) > 0 and Rules.Money(level, 0, 5) == Rules.Money(level, 0 / 0, 5), "o piso no baú " .. level)
	end
	local top = Config.Farm.Income[#Config.Farm.Income]
	t.eq(Rules.Money(5, 1e12, 1), 20 * 60 * top, "o teto é a máquina no último nível")
	t.eq(Rules.Money(5, Formulas.FarmIncome(99), 1), 20 * 60 * top, "a renda de verdade nunca passa dele")
	t.eq(Rules.Money(6, 100, 1), 0, "não há baú 6")

	-- a ficha
	local gang = Rules.New("g1", look, 10, "Ana", MONDAY + 60)
	t.eq(gang.Boss, 10, "quem monta é o dono")
	t.eq(gang.Week, "2026-52", "a semana de agora")
	for i = 2, C.Size do
		t.eq(Rules.Join(gang, 10 * i, "P" .. i, MONDAY + 60 * i), true, "entra o " .. i)
	end
	local ok, why = Rules.Join(gang, 99, "Zé", MONDAY + 999)
	t.eq(tostring(ok) .. ":" .. tostring(why), "false:GANG_FULL", "o sétimo não entra")
	t.eq(Rules.Join(gang, 20, "P2", MONDAY + 999), true, "quem já está não entra de novo nem dá erro")
	t.eq(#gang.Members, C.Size, "seis")
	ok, why = Rules.Kick(gang, 20, 30)
	t.eq(tostring(ok) .. ":" .. tostring(why), "false:GANG_NOT_BOSS", "só o dono tira")
	t.eq((Rules.Kick(gang, 10, 10)), false, "o dono não tira a si mesmo")
	t.eq((Rules.Kick(gang, 10, 30)), true, "o dono tira")
	t.eq(Rules.Member(gang, 30), nil, "saiu")
	Rules.Leave(gang, 10)
	t.eq(gang.Boss, 20, "o dono saiu: passa para o mais antigo")
	Rules.Leave(gang, 777) -- quem não está: nada
	t.eq(#gang.Members, 4, "quatro")
	for _, id in { 20, 40, 50, 60 } do
		Rules.Leave(gang, id)
	end
	t.eq(gang.Boss .. ":" .. #gang.Members, "0:0", "acabou o bando")
	ok, why = Rules.Join(gang, 5, "Eva", MONDAY)
	t.eq(tostring(ok) .. ":" .. tostring(why), "false:GANG_GONE", "ninguém entra num bando que acabou")

	-- somar: fica o maior de cada pessoa. A ordem e a repetição não mudam nada
	local function fresh()
		return Rules.New("g1", look, 10, "Ana", MONDAY + 60)
	end
	local now = MONDAY + 3600
	local parts = { { ["2026-52"] = { ["10"] = 5 } }, { ["2026-52"] = { ["20"] = 7 } }, { ["2026-52"] = { ["10"] = 9 } } }
	for _, order in { { 1, 2, 3 }, { 3, 2, 1 }, { 2, 3, 1, 1, 2, 3, 3 } } do
		local g = fresh()
		for _, i in order do
			Rules.Merge(g, parts[i], now)
		end
		t.eq(Rules.Of(g, "2026-52"), 16, "9 + 7 em qualquer ordem")
	end
	-- a semana vira: a que acabou fica guardada, e o ponto atrasado dela ainda entra
	local g = fresh()
	Rules.Merge(g, parts[2], now)
	Rules.Merge(g, { ["2026-52"] = { ["10"] = 20 }, ["2026-53"] = { ["10"] = 3 } }, MONDAY + WEEK + 5)
	t.eq(g.Week .. ":" .. Rules.Of(g, "2026-53") .. ":" .. Rules.Of(g, "2026-52"), "2026-53:3:27", "as duas semanas numa gravação só")
	Rules.Merge(g, { ["2026-52"] = { ["20"] = 8 } }, MONDAY + WEEK + 50)
	t.eq(Rules.Of(g, "2026-52"), 28, "o atrasado da semana que acabou")
	Rules.Merge(g, { ["2026-51"] = { ["20"] = 800 }, ["2027-09"] = { ["20"] = 800 } }, MONDAY + WEEK + 60)
	t.eq(Rules.Of(g, "2026-51") + Rules.Of(g, "2027-09"), 0, "nem velho demais nem do futuro")
	Rules.Merge(g, {}, MONDAY + 3 * WEEK)
	t.eq(Rules.Of(g, "2026-52"), 0, "duas semanas depois ninguém recebe mais")

	-- Clean: conserta sem mexer na de fora
	local raw = { Id = "g9", Look = { A = "Bonde", B = "Pastel", Emblem = "Pombo", Color = 3 }, Boss = 77, Members = { { Id = 2, At = 9, Name = 5 }, { Id = 1, At = 3, Name = "Lia" }, { Id = 1, At = 4 }, { Id = "x" }, 8 },
		Week = "2026-52", By = { ["1"] = 4.9, ["2"] = -3, x = 9, ["3"] = 0 / 0 }, Last = 5 }
	local clean = Rules.Clean(raw)
	t.eq(#clean.Members .. ":" .. clean.Members[1].Name .. ":" .. clean.Boss, "2:Lia:1", "gente repetida ou torta sai; dono que não está passa para o mais antigo")
	t.eq(Rules.Of(clean, "2026-52"), 4, "só número de verdade")
	t.eq(#raw.Members, 5, "a de fora não muda")
	t.eq(Rules.Clean({ Id = "g", Look = { A = "PalavraNova", B = "Pastel", Emblem = "Pombo", Color = 3 } }).Id, "g", "uma palavra de uma versão mais nova do jogo não acaba com o bando")
	for _, bad in { {}, 5, { Id = "g", Look = { A = 1, B = "Pastel", Emblem = "Pombo", Color = 3 } }, { Id = "", Look = raw.Look } } do
		t.eq(Rules.Clean(bad), nil, "não é uma ficha")
	end
	t.eq(Rules.Clean(nil), nil, "nada")
	local again = Rules.Clean(Rules.Clean(g))
	t.eq(Rules.Of(again, again.Week) .. ":" .. #again.Members, Rules.Of(g, g.Week) .. ":" .. #g.Members, "limpar uma boa não muda nada")

	-- a semana da pessoa
	local function mine(week, points, took, id)
		return { Id = id or "g1", Week = week, Points = points, Took = took, NoInvite = false }
	end
	local function with(by, last)
		local one = fresh()
		one.By = by
		one.Last = { Week = "2026-51", By = last or {} }
		return one
	end
	local function paid(levels)
		return table.concat(levels, ",")
	end
	local me = mine("2026-52", 6, 0)
	t.eq(paid(Rules.Collect(me, 10, with({ ["10"] = 6, ["20"] = 70 }), now)), "1,2", "76 pontos: dois baús de uma vez")
	t.eq(paid(Rules.Collect(me, 10, with({ ["10"] = 6, ["20"] = 70 }), now)), "", "e nunca de novo")
	t.eq(me.Took, 2, "marcados")
	me = mine("2026-52", 4, 0)
	t.eq(paid(Rules.Collect(me, 10, with({ ["10"] = 4, ["20"] = 70 }), now)), "", "com 4 pontos ainda não ganha do baú")
	me.Points = 5
	t.eq(paid(Rules.Collect(me, 10, with({ ["10"] = 5, ["20"] = 70 }), now)), "1,2", "com 5, ganha todos os abertos")
	-- a máquina caiu entre as duas gravações: vale o lado que sabe mais
	me = mine("2026-52", 4, 0)
	t.eq(Rules.Heal(me, 10, with({ ["10"] = 9 })), false, "a ficha sabia mais que o save: nada a gravar nela")
	t.eq(me.Points, 9, "e o save aprende")
	local g2 = with({ ["10"] = 2 })
	me = mine("2026-52", 8, 0)
	t.eq(Rules.Heal(me, 10, g2), true, "o save sabia mais que a ficha: falta gravar")
	t.eq(Rules.Of(g2, "2026-52"), 8, "e a cópia daqui já conta")
	-- voltou na semana seguinte com baú por pegar
	me = mine("2026-51", 12, 1)
	local owed = with({}, { ["10"] = 12, ["20"] = 140 })
	t.eq(Rules.Ready(me, owed, MONDAY + 5, MONDAY + 5), false, "virou agora: outra máquina ainda pode estar gravando")
	t.eq(Rules.Ready(me, owed, MONDAY + 500, MONDAY + 5), false, "a ficha é de antes")
	t.eq(Rules.Ready(me, owed, MONDAY + 500, MONDAY + C.Grace), true, "lida depois da espera")
	t.eq(Rules.Ready(me, nil, MONDAY + 500, 0), false, "sem a ficha o save fica como está")
	owed.By["10"] = 3 -- o que fez na semana nova enquanto o baú da outra esperava
	t.eq(paid(Rules.Collect(me, 10, owed, MONDAY + 500)), "2,3", "os da semana passada que faltavam")
	t.eq(me.Week .. ":" .. me.Points .. ":" .. me.Took, "2026-52:3:0", "e a semana nova começa com o que fez na espera")
	owed.By["10"] = nil
	me = mine("2026-51", 4, 0)
	t.eq(Rules.Ready(me, owed, MONDAY + 5, MONDAY + 5), true, "sem nada a receber não espera")
	t.eq(paid(Rules.Collect(me, 10, owed, MONDAY + 5)), "", "com 4 pontos na semana passada, nada")
	me = mine("2026-50", 90, 0)
	owed = with({}, { ["10"] = 12, ["20"] = 140 })
	t.eq(paid(Rules.Collect(me, 10, owed, MONDAY + 5)), "", "duas semanas depois já era")
	t.eq(me.Week .. ":" .. me.Points, "2026-52:0", "zera")
	-- sem bando: só vira a semana; o Took de quem trocou de bando fica
	me = mine("2026-52", 0, 3, "")
	t.eq(Rules.Ready(me, nil, now, 0), true, "sem bando nada espera")
	Rules.Collect(me, 10, nil, now)
	t.eq(me.Took, 3, "a mesma semana: os baús já pegos continuam pegos")
	me.Id = "g1"
	local new = with({ ["10"] = 5, ["20"] = 445 })
	Rules.Heal(me, 10, new)
	t.eq(paid(Rules.Collect(me, 10, new, now)), "4,5", "no bando novo só o que ainda não pegou nesta semana")

	-- o placar
	local rows = {}
	for i = 1, C.Top do
		rows[i] = { Id = "b" .. i, Value = 100 - i }
	end
	local place, need = Rules.Place(rows, "eu", 95)
	t.eq(tostring(place) .. ":" .. need, "6:0", "empatou com o quinto: fica embaixo dele")
	place, need = Rules.Place(rows, "b3", 97)
	t.eq(tostring(place) .. ":" .. need, "3:0", "já está na lista")
	place, need = Rules.Place(rows, "eu", 80)
	t.eq(tostring(place) .. ":" .. need, "nil:11", "faltam 11 para passar o décimo")
	place, need = Rules.Place({}, "eu", 0)
	t.eq(tostring(place) .. ":" .. need, "nil:1", "placar vazio: um ponto e entra")
	place = Rules.Place({}, "eu", 1)
	t.eq(place, 1, "o primeiro da semana")
end
