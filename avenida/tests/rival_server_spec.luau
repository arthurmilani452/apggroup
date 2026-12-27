-- Os ladrões rivais no servidor (Game/Rivals.Make) com relógio, pessoas, casas e sorte falsos: a volta inteira de um roubo, a queda, a fumaça, a casa de alguém e a mudança.
local function spec(t)
	local Rivals = t.require("ServerScriptService/Game/Rivals")
	local Rules = t.require("ReplicatedStorage/Shared/RivalRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Rivals
	Rivals.Warn = function(...)
		error(table.concat({ ... }, " "), 0) -- no teste um aviso é um erro
	end

	-- os sete terrenos do mapa e trilhas retas: da frente de cada casa ao meio da praça, dali ao caixa
	local plots, lines = {}, {}
	for i, degrees in Config.Map.PlotAngles do
		local a = math.rad(degrees)
		local bx, bz = -math.cos(a), -math.sin(a)
		plots[i] = { X = 160 * math.cos(a), Y = 0, Z = 160 * math.sin(a), Rx = bz, Rz = -bx, Bx = bx, Bz = bz }
		lines["Casa" .. i] = { { plots[i].X + bx * 45, 0.2, plots[i].Z + bz * 45 }, { 54, 0.2, 0 } }
	end
	for i = 1, 7 do
		for j = 1, 7 do
			lines["Casa" .. i .. "_" .. j] = if j ~= i then { lines["Casa" .. i][1], lines["Casa" .. j][1] } else nil
		end
	end
	for _, id in t.require("ReplicatedStorage/Shared/ShopBook").Ids() do
		local shop = t.require("ReplicatedStorage/Shared/ShopBook").Find(id)
		lines["Loja_" .. id] = { { 54, 0.2, 0 }, { 45 + shop.Start, 0.2, 13 }, { 45 + shop.Start, 1.2, 50 } }
	end
	lines.Bueiro = { { 54, 0.2, 0 }, { 137, 0.1, -9 }, { 142, 0.1, -9 } }

	local function world(people, map)
		local w = { now = 1000, people = people, roll = 0.5, log = {}, houses = {}, vacant = { [7] = true, [6] = true, [5] = true, [4] = true, [3] = true, [2] = true }, busy = {}, spilled = {}, body = {},
			doors = {}, sirens = {}, vault = {}, gone = {}, raise = true, hole = 0 }
		local function note(...)
			table.insert(w.log, table.concat({ ... }, " "))
		end
		w.sys = Rivals.Make({
			Now = function() return w.now end,
			Random = function() return w.roll end,
			Book = function() return { Lines = map or lines, Plots = plots } end,
			People = function() return w.people end,
			Lodge = function(who)
				for i = 7, 1, -1 do
					if w.vacant[i] then
						w.vacant[i] = nil
						note("mora", who.Id, tostring(i))
						return i
					end
				end
				return nil
			end,
			Raise = function(i, who)
				if w.raise then
					note("levanta", who.Id, tostring(i))
				end
				return w.raise
			end,
			Vacate = function(i, who)
				w.vacant[i] = true
				note("muda", who.Id, tostring(i))
			end,
			Draw = function(a, x, y, z) w.body[a.Who.Id] = { Kind = a.Kind, X = x, Y = y, Z = z, Bag = a.Bag, V = a.V, A = a } end,
			Remove = function(a) w.gone[a.Who.Id] = true; w.body[a.Who.Id] = nil end,
			Busy = function(id) return w.busy[id] == true end,
			Door = function(id) w.doors[id] = true end,
			Alarm = function(id) note("alarme", id) end,
			Spill = function(m, x, y, z) table.insert(w.spilled, { m, x, y, z }) end,
			House = function(p) return w.houses[p] end,
			Siren = function(p, who, on) w.sirens[p] = on; note("sirene", p, tostring(on)) end,
			Take = function(p, amount)
				w.vault[p] = (w.vault[p] or 0) - amount
				return amount
			end,
			Back = function(p, amount) w.vault[p] = (w.vault[p] or 0) + amount end,
			Tell = function(p, what, who, value)
				note("recado", p, what, who.Id, tostring(value))
				if what == w.trip then
					error("de propósito")
				end
			end,
		})
		function w.run(seconds, each)
			local till = w.now + seconds
			while w.now < till - 1e-6 do
				w.now += C.Tick
				w.sys.Step()
				local inside = 0
				for k = 1, 3 do
					local a = w.sys.Actor(k)
					inside += if a and (a.Kind == "rise" or a.Kind == "dive") then 1 else 0
				end
				w.hole = math.max(w.hole, inside) -- quantos no bueiro ao mesmo tempo
				if each and each() then
					return true
				end
			end
			return false
		end
		-- até o rival k ficar deste jeito
		function w.till(k, kind, most)
			return w.run(most or 200, function()
				local a = w.sys.Actor(k)
				return a ~= nil and a.Kind == kind
			end)
		end
		function w.said(text)
			local n = 0
			for _, line in w.log do
				if string.find(line, text, 1, true) then
					n += 1
				end
			end
			return n
		end
		return w
	end
	local function person(id, x, z, speed, zone, ready)
		return { Id = id, X = x, Z = z, Speed = speed or 24, Zone = zone or 1, Done = ready ~= false, Ready = ready ~= false }
	end

	-- só aparecem quando alguém já terminou a lição ----------------------------------------------------------------------------
	local w = world({ person("ana", 200, 40, 24, 1, false) })
	w.run(30)
	t.eq(w.sys.Actor(1), nil, "na lição, a praça fica só da pessoa")
	w.people[1].Done, w.people[1].Ready = true, true
	w.run(C.Arrive.First - 0.5)
	t.eq(w.sys.Actor(1), nil, "acabou a lição: um respiro antes")

	-- ninguém aparece do nada: sai do bueiro, corre até o terreno vago, e a casa levanta quando ele está chegando ----------------------------
	w.run(1)
	local a = w.sys.Actor(1)
	t.eq(a and a.Kind, "rise", "o primeiro sai do bueiro")
	t.near = function(x, y, slack, msg) t.check(math.abs(x - y) <= slack, msg .. ": " .. x .. " e " .. y) end
	t.near(w.body.MaoLeve.X, 142, 0.01, "na beirada dele")
	t.near(w.body.MaoLeve.Z, -9, 0.01, "no meio da pista")
	t.eq(a.Home, 7, "o primeiro fica com o último terreno")
	t.eq(w.said("mora MaoLeve 7"), 1, "que já está guardado para ele")
	t.eq(w.said("levanta"), 0, "mas ainda sem casa")
	t.eq(w.said("recado ana RIVAL_COMES MaoLeve"), 1, "e a pessoa fica sabendo")
	t.eq(w.sys.Hurt(1, 5, "ana"), false, "saindo do buraco ninguém bate nele")
	t.eq(w.sys.Actor(2), nil, "um de cada vez")
	t.check(w.till(1, "come", C.Arrive.Rise + 0.3), "pula para fora e vem correndo")
	t.check(a.V <= -C.People[1].Out, "no passo dele")
	t.check(w.run(30, function() return w.said("levanta MaoLeve 7") == 1 end), "a casa levanta")
	local s = Rules.Where(a.Route, a.S, a.V, w.now - a.T)
	t.check(s > a.Route.Street and s <= a.Route.Street + C.Arrive.Near, "quando ele está quase na calçada dela: " .. s)
	t.check(w.till(1, "rest", 10), "e ele chega em casa")
	t.near(w.body.MaoLeve.X, a.Route.Points[1][1], 0.01, "no canto dele")
	w.run(40)
	for k = 2, 3 do
		t.check(w.sys.Actor(k) ~= nil, "sozinha no servidor: o rival " .. k .. " também vem")
	end
	t.eq(w.said("mora"), 3, "três terrenos")
	t.eq(w.said("levanta"), 3, "três casas")
	t.eq(w.said("RIVAL_COMES"), 1, "e um aviso só")
	t.eq(w.hole, 1, "nunca dois no bueiro ao mesmo tempo")

	-- apanhou no caminho de casa: perde o passo e chega do mesmo jeito
	w = world({ person("ana", 195, 50, 40) })
	w.till(1, "come")
	t.eq(w.sys.Hurt(1, 5, "ana"), true, "no caminho dá para acertar")
	w.run(1)
	t.eq(w.sys.Actor(1).Kind, "run", "ele corre")
	t.check(w.till(1, "rest", 30), "até em casa")
	t.eq(w.said("levanta MaoLeve"), 1, "que levantou do mesmo jeito")
	t.eq(#w.spilled, 0, "sem saco nenhum")
	w = world({ person("ana", 195, 50, 40) })
	w.till(1, "come")
	w.sys.Hurt(1, 100, "ana")
	w.sys.Hurt(1, 100, "ana")
	t.check(w.till(1, "angry", 8), "caiu e levantou bravo")
	t.check(w.till(1, "rest", 30), "e chega em casa também")

	-- a casa não levantou: ele dá meia-volta
	w = world({ person("ana", 195, 50, 40) })
	w.raise = false
	t.check(w.till(1, "gone"), "sem casa ele volta para o bueiro")
	t.check(w.till(1, "dive", 30), "e entra nele")
	t.eq(w.said("muda MaoLeve 7"), 1, "o terreno fica livre")
	w.run(C.Arrive.Dive + 0.2)
	t.check(w.gone.MaoLeve, "e ele some lá dentro")
	w = world({ person("ana", 195, 50, 24) })
	w.till(1, "rest")

	-- a volta inteira do Mão Leve: sai, rouba, foge, e some com o saco se ninguém o alcança ----------------------------------------
	t.check(w.till(1, "jog"), "ele sai de casa")
	a = w.sys.Actor(1)
	t.check(string.find(a.Key, "loja:7:") == 1, "por uma rota de loja: " .. a.Key)
	t.check(w.till(1, "sneak"), "chega na ponta dos pés")
	t.check(w.till(1, "grab"), "mexe no caixa")
	t.check(a.Bag == nil, "sem saco ainda")
	local shop = a.Shop
	t.check(w.doors[shop] == true, "a porta da loja abriu para ele")
	t.check(w.till(1, "haul"), "e foge")
	t.eq(w.said("alarme " .. shop), 1, "o alarme tocou uma vez")
	t.eq(a.Bag.Kind, "shop", "um saco de loja")
	t.eq(a.Bag.Amount, Rules.Worth(C.People[1], shop), "que vale metade da loja")
	t.eq(a.Bag.Plain, true, "sem peças dentro")
	t.eq(a.Bag.Rival, "MaoLeve", "com o nome de quem levava")
	t.check(a.V < 0, "correndo para casa")
	t.check(w.till(1, "won"), "chegou em casa")
	t.eq(a.Bag, nil, "o saco foi para o monte dele")
	t.eq(a.Pile, 1, "que cresceu")
	t.check(w.till(1, "rest"), "e descansa")
	t.eq(#w.spilled, 0, "nada caiu na rua")

	-- a pessoa perto da loja recebe um recado, e só um a cada tanto ----------------------------------------------------------------
	local near = world({ person("ana", 195, 50) })
	near.run(120)
	t.check(near.said("recado ana RIVAL_ROB") >= 1, "quem está perto fica sabendo")
	t.check(near.said("recado ana RIVAL_ROB") <= 120 / C.Tell + 1, "sem encher: " .. near.said("recado ana RIVAL_ROB"))

	-- alcançado: apanha, perde o passo, cai, larga o saco e volta bravo ---------------------------------------------------------------
	w = world({ person("ana", 195, 50, 40) })
	t.check(w.till(1, "haul"), "o Mão Leve foge com o saco")
	a = w.sys.Actor(1)
	t.eq(a.V, -40 * C.People[1].Flee, "na velocidade de quem está perto, com desconto")
	t.eq(w.sys.Hurt(1, 5, "ana"), true, "a primeira pancada pega")
	t.eq(a.Kind, "hit", "ele perde o passo")
	t.check(a.V > -40 * C.People[1].Flee, "e fica mais devagar")
	w.run(C.Stagger.Time + 0.2)
	t.eq(a.Kind, "haul", "mas continua com o saco")
	t.eq(w.sys.Hurt(1, 5, "ana"), true, "a segunda")
	t.eq(a.Kind, "down", "derruba")
	t.eq(#w.spilled, 1, "o saco caiu")
	t.eq(w.spilled[1][1].Rival, "MaoLeve", "o dele")
	t.near(w.spilled[1][2], w.body.MaoLeve.X, 0.01, "onde ele estava")
	t.eq(w.said("recado ana RIVAL_FELL"), 1, "e quem derrubou sabe que é dela")
	t.eq(w.sys.Hurt(1, 5, "ana"), false, "caído não apanha")
	t.eq(w.sys.Down(1), true, "nem é alvo")
	t.check(w.till(1, "up", 6), "levanta")
	t.check(w.till(1, "angry", 3), "fica bravo")
	local stood = w.body.MaoLeve.X
	w.run(C.Angry - 0.3)
	t.near(w.body.MaoLeve.X, stood, 0.01, "parado, batendo o pé")
	t.check(w.till(1, "run", 1), "e vai embora")
	t.eq(a.Health, C.People[1].Health, "inteiro outra vez")
	t.check(w.till(1, "rest"), "até em casa")
	t.eq(#w.spilled, 1, "sem inventar outro saco")
	t.eq(w.sys.Hurt(1, 5, "ana"), false, "em casa ninguém bate nele")

	-- arma forte vale por duas: o Mão Leve cai de uma vez
	w = world({ person("ana", 195, 50, 40) })
	w.till(1, "haul")
	w.sys.Hurt(1, C.Heavy, "ana")
	t.eq(w.sys.Actor(1).Kind, "down", "o pé de cabra derruba de uma vez")

	-- apanhou antes de roubar: desiste, e não há saco
	w = world({ person("ana", 195, 50, 40) })
	w.till(1, "sneak")
	w.sys.Hurt(1, 5, "ana")
	w.run(1)
	t.eq(w.sys.Actor(1).Kind, "run", "foi pego no caminho: volta")
	w.till(1, "rest")
	t.eq(#w.spilled, 0, "sem saco")

	-- a casca de banana derruba com saco e tudo
	w = world({ person("ana", 195, 50, 40) })
	w.till(2, "haul")
	t.eq(w.sys.Slip(2), true, "a Dona Fumaça escorrega")
	t.eq(w.sys.Actor(2).Kind, "down", "e cai")
	t.eq(#w.spilled, 1, "o saco também")
	t.eq(w.sys.Slip(2), false, "caída não escorrega")

	-- a fumaça: uma vez por fuga, some, e aparece mais adiante sem ninguém poder acertar por um instante --------------------------------
	w = world({ person("ana", 4000, 0, 40, 1) })
	w.till(2, "haul")
	a = w.sys.Actor(2)
	w.run(2)
	t.eq(a.Kind, "haul", "sem ninguém perto, ela só corre")
	t.eq(a.V, -C.Speed.Alone, "no passo dela")
	w.people[1].X, w.people[1].Z = w.body.Fumaca.X, w.body.Fumaca.Z
	local before = Rules.Where(a.Route, a.S, a.V, w.now - a.T)
	w.run(0.2)
	t.eq(a.Kind, "smoke", "chegou perto: some na fumaça")
	t.eq(w.sys.Hurt(2, 5, "ana"), false, "e o golpe pega no vento")
	w.run(C.Smoke.Time + 0.1)
	t.eq(a.Kind, "haul", "aparece")
	local after = Rules.Where(a.Route, a.S, a.V, w.now - a.T)
	t.check(before - after > C.Smoke.Jump * 0.9, "mais adiante no caminho de casa")
	t.eq(w.sys.Hurt(2, 5, "ana"), false, "um instante sem apanhar")
	w.run(C.Smoke.Safe)
	w.people[1].X, w.people[1].Z = w.body.Fumaca.X, w.body.Fumaca.Z
	w.run(0.2)
	t.eq(a.Kind, "haul", "a segunda vez não tem fumaça")
	t.eq(w.sys.Hurt(2, 5, "ana"), true, "e agora pega")

	-- a loja onde alguém está roubando ele deixa em paz
	w = world({ person("ana", 195, 50) })
	w.busy.Pastelaria = true
	w.run(150)
	t.eq(w.said("alarme Pastelaria"), 0, "ninguém rouba a loja que a pessoa está roubando")
	t.check(w.said("alarme Padaria") > 0, "vai na outra")

	-- a casa de alguém -------------------------------------------------------------------------------------------------------------------
	local function raid(house, roll)
		local r = world({ person("ana", 195, 50, 40) })
		r.houses.ana = { Plot = 1, Fence = 2, Level = 2, Vault = 1e5, Income = 100, Security = 10, Dog = 0, Guard = 0, Inside = false }
		for key, value in house do
			r.houses.ana[key] = value
		end
		r.vault.ana = 0
		r.roll = roll or 0.99
		r.sys.Step()
		r.sys.Due("ana")
		local found = r.run(90, function()
			for k = 1, 3 do
				local one = r.sys.Actor(k)
				if one and one.Goal == "ana" then
					r.k = k
					return true
				end
			end
			return false
		end)
		t.check(found, "um deles vai para a casa da Ana")
		return r
	end

	-- sem cachorro nem segurança: entra, leva pouco, e foge
	local house = raid({})
	t.check(house.till(house.k, "pry"), "força a porta")
	t.eq(house.sirens.ana, true, "a sirene avisa a dona")
	a = house.sys.Actor(house.k)
	local began = house.now
	t.check(house.till(house.k, "inside"), "abre")
	t.near(house.now - began, Rules.Pry(10), 0.25, "no tempo que a segurança pede")
	t.check(house.till(house.k, "haul"), "sai com o saco")
	t.eq(house.sirens.ana, false, "a sirene para")
	t.eq(house.vault.ana, -5000, "5% do cofre")
	t.eq(a.Bag.Amount, 5000, "é o que há no saco")
	t.eq(a.Bag.Kind, "invasion", "um saco de casa")
	t.eq(a.Bag.VictimId, "ana", "da Ana")
	t.eq(house.said("recado ana RIVAL_STOLE"), 1, "e ela fica sabendo")
	house.sys.Hurt(house.k, 100, "ana")
	house.run(1)
	house.sys.Hurt(house.k, 100, "ana")
	t.eq(#house.spilled, 1, "derrubado na rua: o saco cai")
	t.eq(house.spilled[1][1].VictimId, "ana", "o dela")
	t.eq(house.vault.ana, -5000, "e só volta quando alguém pega")
	house.sys.Due("bia")
	t.check(house.till(house.k, "rest"), "ele volta para casa")

	-- ninguém o alcançou: perdeu
	house = raid({})
	t.check(house.till(house.k, "won"), "chegou em casa com o saco")
	t.eq(house.said("recado ana RIVAL_LOST"), 1, "a dona fica sabendo quanto foi")

	-- a renda pequena manda no limite
	house = raid({ Income = 10 })
	house.till(house.k, "haul")
	t.eq(house.vault.ana, -600, "no máximo um minuto da renda")

	-- o cachorro: percebe (ou não), o HomeGuards corre atrás com as pernas dele, e a mordida acaba com o plano
	house = raid({ Dog = 1 }, 0.99)
	t.check(house.till(house.k, "pry"), "o cachorro não percebeu: ele chega na porta")
	t.eq(#house.sys.Yard(1), 0, "e ninguém corre atrás dele")
	house = raid({ Dog = 1 }, 0.3)
	t.eq(#house.sys.Yard(1), 0, "na rua o cachorro não faz nada")
	t.check(house.run(60, function() return #house.sys.Yard(1) > 0 end), "pisou no quintal: o cachorro percebeu")
	local prey = house.sys.Yard(1)[1]
	t.eq(prey.Id, C.People[house.k].User, "é ele")
	t.near(prey.X, house.body[C.People[house.k].Id].X, 0.01, "onde ele está")
	t.eq(#house.sys.Yard(2), 0, "só no quintal da Ana")
	t.eq(house.sys.Bitten(-999), false, "morder quem não está ali não faz nada")
	t.check(house.till(house.k, "pry"), "ele ainda chega na porta")
	t.eq(house.sirens.ana, true, "e a sirene toca")
	t.eq(house.sys.Bitten(prey.Id), true, "a mordida pega")
	t.eq(house.sys.Actor(house.k).Kind, "bitten", "ele arrasta o cachorro")
	t.eq(house.sirens.ana, false, "a sirene para")
	t.eq(house.said("recado ana RIVAL_DOG"), 1, "e a dona sabe")
	t.eq(house.sys.Bitten(prey.Id), false, "uma mordida só")
	t.check(house.till(house.k, "run", 5), "ele foge sem nada")
	t.eq(#house.sys.Yard(1), 0, "e o cachorro sossega")
	t.eq(house.vault.ana, 0, "o cofre fica inteiro")
	house.till(house.k, "rest")
	t.eq(#house.spilled, 0, "sem saco nenhum")

	-- o segurança
	house = raid({ Guard = 1 }, 0.3)
	t.check(house.till(house.k, "thrown"), "o segurança joga ele para fora")
	t.eq(house.said("recado ana RIVAL_GUARD"), 1, "e a dona sabe")
	t.eq(house.vault.ana, 0, "o cofre fica inteiro")
	t.check(house.till(house.k, "down", 5), "cai no quintal")
	t.check(house.till(house.k, "angry", 8), "levanta bravo")
	t.check(house.till(house.k, "run", 3), "e vai embora")

	-- a dona no salão
	house = raid({ Inside = true })
	t.check(house.till(house.k, "scare"), "deu de cara com a dona")
	t.eq(house.said("recado ana RIVAL_SCARED"), 1, "e ela sabe")
	t.eq(house.vault.ana, 0, "o cofre fica inteiro")
	house = raid({ Inside = true }) -- o susto é na entrada: sair do salão depois não muda nada
	house.till(house.k, "inside")
	house.houses.ana.Inside = false
	t.check(house.till(house.k, "scare"), "viu a dona ao entrar: fugiu do mesmo jeito")

	-- a casa deixou de valer no meio do caminho (proteção, outra invasão, a dona saiu)
	house = raid({})
	house.till(house.k, "pry")
	house.houses.ana = nil
	house.run(0.2)
	t.eq(house.sys.Actor(house.k).Kind, "run", "desiste na hora")
	t.eq(house.sirens.ana, false, "e a sirene para")

	-- apanhou na porta
	house = raid({})
	house.till(house.k, "pry")
	house.sys.Hurt(house.k, 5, "ana")
	t.eq(house.sirens.ana, false, "apanhou na porta: a sirene para")
	house.run(1)
	t.eq(house.sys.Actor(house.k).Kind, "run", "e ele desiste")

	-- a dona saiu do jogo com o dinheiro na mão dele: volta tudo
	house = raid({})
	house.till(house.k, "haul")
	t.eq(house.vault.ana, -5000, "o dinheiro está com ele")
	house.sys.OnLeave("ana")
	t.eq(house.vault.ana, 0, "saiu: volta antes de gravar")
	house.people = { person("bia", 195, 50) }
	house.till(house.k, "rest")
	t.eq(#house.spilled, 0, "e não sobra saco")

	-- derrubado bem em cima do portão, ele cai no chão: ninguém fica deitado no ar
	local function high(r) -- no meio do salto?
		local who = r.sys.Actor(r.k)
		local at, hop = Rules.Where(who.Route, who.S, who.V, r.now - who.T), who.Route.Hop
		return hop ~= nil and at > hop[1] + 4 and at < hop[2] - 4, at, hop
	end
	local function floor(r)
		local who = r.sys.Actor(r.k)
		return r.body[who.Who.Id].Y
	end
	house = raid({ Fence = 3 })
	t.check(house.run(60, function() return (high(house)) end), "vai pular o portão")
	t.check(floor(house) > 5, "e está lá no alto: " .. floor(house))
	t.eq(house.sys.Slip(house.k), true, "uma banana, bem ali")
	local _, spot, gap = high(house)
	t.check(spot == gap[1] or spot == gap[2], "cai de um lado ou do outro do portão")
	t.check(floor(house) < 1, "no chão: " .. floor(house))
	house = raid({ Fence = 3 })
	house.run(60, function() return (high(house)) end)
	local pace = house.sys.Actor(house.k).V
	house.sys.Actor(house.k).Health = 9
	house.sys.Hurt(house.k, 5, "ana")
	t.eq(house.sys.Actor(house.k).V, pace, "apanhou no meio do salto: não fica parado no ar")

	-- voou pela porta: para no quintal, e não no meio do salto
	house = raid({ Guard = 1, Fence = 3 }, 0.3)
	t.check(house.till(house.k, "down", 90), "o segurança joga, e ele cai")
	t.check(floor(house) < 1, "no chão: " .. floor(house))

	-- a mordida logo depois do portão: ele arrasta o cachorro sem subir pelo portão
	house = raid({ Dog = 1, Fence = 3 }, 0.3)
	t.check(house.run(60, function() return #house.sys.Yard(1) > 0 end), "caiu no quintal")
	t.eq(house.sys.Bitten(house.sys.Yard(1)[1].Id), true, "e o cachorro já pega")
	local worst = 0
	house.run(C.Raid.Bite - 0.15, function() worst = math.max(worst, floor(house)) return false end)
	t.eq(house.sys.Actor(house.k).Kind, "bitten", "com ele na calça")
	t.check(worst < 1, "os dois no chão: " .. worst)

	-- um erro no meio do caminho nunca some com o dinheiro de ninguém, nem deixa a sirene tocando
	local strict, warned = Rivals.Warn, 0
	Rivals.Warn = function() warned += 1 end
	house = raid({})
	house.trip = "RIVAL_STOLE"
	t.check(house.run(60, function() return house.said("RIVAL_STOLE") > 0 end), "tirou do cofre, e aí deu erro")
	t.eq(warned, 1, "que fica registrado")
	t.eq(house.vault.ana, 0, "o dinheiro volta na hora")
	t.eq(house.sirens.ana, false, "a sirene para")
	t.eq(house.sys.Actor(house.k).Kind, "rest", "e ele volta ao canto dele")
	house.run(30)
	t.eq(#house.spilled, 0, "sem saco nenhum")
	Rivals.Warn = strict

	-- nunca antes da hora, e nunca com o cofre vazio
	w = world({ person("ana", 195, 50, 40) })
	w.houses.ana = { Plot = 1, Fence = 2, Vault = 1e5, Income = 100, Security = 10, Dog = 0, Guard = 0, Inside = false }
	w.run(C.Raid.After * 60 - 5)
	t.eq(w.said("sirene"), 0, "nos primeiros minutos ninguém mexe na casa dela")
	w.run(300)
	t.check(w.said("sirene ana true") >= 1, "depois, um dia acontece")
	t.check(w.said("sirene ana true") <= 1, "e não outra vez logo em seguida")
	w = world({ person("ana", 195, 50, 40) })
	w.houses.ana = { Plot = 1, Fence = 2, Vault = 100, Income = 100, Security = 10, Dog = 0, Guard = 0, Inside = false }
	w.run(1)
	w.sys.Due("ana")
	w.run(100)
	t.eq(w.said("sirene"), 0, "cofre quase vazio: não vale a pena")

	-- a mudança: chega gente, eles vão embora ------------------------------------------------------------------------------------------------
	w = world({ person("ana", 195, 50) })
	w.till(3, "rest")
	table.insert(w.people, person("bia", 300, 10))
	w.run(0.2)
	a = w.sys.Actor(3)
	t.eq(a.Kind, "gone", "duas pessoas: o Pantufa se muda (estava em casa)")
	t.check(a.V > 0 and not w.vacant[5], "sai correndo, e a casa ainda está lá")
	t.check(w.run(20, function() return w.vacant[5] == true end), "a casa some")
	s = Rules.Where(a.Route, a.S, a.V, w.now - a.T)
	t.check(s >= a.Route.Street + C.Arrive.Away, "quando ele já se afastou: " .. s)
	t.check(w.sys.Actor(3) ~= nil and not w.gone.Pantufa, "e ele continua na rua")
	t.check(w.till(3, "dive", 30), "mergulha no bueiro")
	t.near(w.body.Pantufa.X, 142, 0.01, "no mesmo por onde veio")
	w.run(C.Arrive.Dive + 0.2)
	t.eq(w.sys.Actor(3), nil, "e foi embora")
	t.check(w.gone.Pantufa, "o corpo some lá dentro")
	t.check(w.sys.Actor(2) ~= nil, "os outros dois ficam")
	t.check(w.till(1, "haul"), "o Mão Leve está na rua")
	table.insert(w.people, person("caio", 300, 10))
	table.insert(w.people, person("duda", 300, 10))
	w.run(0.5)
	t.check(w.sys.Actor(1) ~= nil, "quatro pessoas: quem está fugindo termina a fuga")
	w.run(240)
	t.eq(w.sys.Actor(1), nil, "depois se muda")
	t.eq(w.sys.Actor(2), nil, "ela também")
	t.eq(w.said("muda"), 3, "três casas devolvidas")

	-- os três juntos: um entra de cada vez, e quem chega com o bueiro ocupado bate o pé e espera
	w = world({ person("ana", 195, 50) })
	w.till(3, "rest")
	w.run(60, function()
		local home = 0
		for k = 1, 3 do
			home += if w.sys.Actor(k).Kind == "rest" then 1 else 0
		end
		return home == 3
	end)
	for i = 1, 3 do
		table.insert(w.people, person("p" .. i, 300, 10))
	end
	w.hole = 0
	w.run(200)
	t.eq(w.hole, 1, "nunca dois no bueiro")
	for k = 1, 3 do
		t.eq(w.sys.Actor(k), nil, "e todos foram: " .. k)
	end
	t.eq(w.said("RIVAL_COMES"), 1, "sem outro aviso")
	w.people = { w.people[1] }
	t.check(w.till(1, "rise", C.Arrive.First + 1), "ficou sozinha de novo: eles voltam")
	t.eq(w.said("RIVAL_COMES"), 2, "e agora avisa")

	-- precisam da casa já
	w = world({ person("ana", 195, 50, 40) })
	w.till(3, "haul")
	t.eq(w.sys.Yield(), 5, "a casa do último é devolvida na hora")
	t.eq(w.sys.Actor(3), nil, "ele some")
	t.eq(#w.spilled, 1, "e o saco fica na rua")
	t.eq(w.sys.Yield(), 6, "depois a do segundo")
	t.eq(w.sys.Yield(), 7, "e a do primeiro")
	t.eq(w.sys.Yield(), nil, "e acabou")

	-- ... e quem estava em casa sai a pé, sem ela; quem vinha dá meia-volta; quem mal saiu do bueiro entra de novo
	w = world({ person("ana", 195, 50), person("bia", 300, 10) })
	w.till(1, "rest")
	t.eq(w.sys.Actor(2).Kind, "come", "a segunda está a caminho")
	t.eq(w.sys.Yield(), 6, "quem vinha devolve o terreno")
	t.eq(w.sys.Actor(2).Kind, "gone", "e dá meia-volta")
	t.eq(w.said("levanta Fumaca"), 0, "a casa dela nem levantou")
	t.eq(w.sys.Yield(), 7, "quem estava em casa também")
	t.eq(w.sys.Actor(1).Kind, "gone", "e vai embora a pé")
	t.eq(w.said("muda"), 2, "os dois terrenos já estão livres")
	t.check(w.till(1, "dive", 40), "até o bueiro")
	w = world({ person("ana", 195, 50) })
	w.till(1, "rise")
	t.eq(w.sys.Yield(), 7, "mal saiu e a vaga acabou")
	t.eq(w.sys.Actor(1).Kind, "rise", "ele termina de sair")
	t.check(w.till(1, "dive", C.Arrive.Rise + 0.3), "e entra de novo")

	-- quem está renascendo fica um instante sem corpo: a turma não faz as malas por isso
	w = world({ person("ana", 195, 50) })
	w.run(40)
	t.eq(w.said("levanta"), 3, "os três moram aqui")
	w.people[1].Ready = false
	w.run(8)
	t.eq(w.said("muda"), 0, "ninguém se muda")
	t.eq(w.said("RIVAL_COMES"), 1, "e ninguém avisa que chegou de novo")
	w.people[1].Ready = true

	-- um mapa sem o caminho do bueiro: não fica montando e desmontando
	w = world({ person("ana", 195, 50) }, {})
	w.run(60)
	t.eq(w.sys.Actor(1), nil, "sem caminho, sem ladrão")
	t.check(w.said("mora") <= 60 / C.Arrive.First + 1, "e tenta só de vez em quando: " .. w.said("mora"))

	-- sem casa vaga ninguém aparece
	w = world({ person("ana", 195, 50) })
	w.vacant = {}
	w.run(5)
	t.eq(w.sys.Actor(1), nil, "praça cheia: nenhum rival")
	t.eq(w.sys.Hurt(1, 5, "ana"), false, "e bater em ninguém não faz nada")
	t.eq(w.sys.Slip(1), false, "nem a banana")
end

-- desligados no jogo (rivais_desligados_spec.luau): aqui eles ligam só durante o teste, para as regras continuarem inteiras se um dia voltarem
return function(t)
	local C = t.require("ReplicatedStorage/Shared/Config").Rivals
	local was = C.On
	C.On = true
	local ok, err = pcall(spec, t)
	C.On = was
	if not ok then
		error(err, 0)
	end
end
