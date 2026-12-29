-- Os guardas da casa no servidor (Game/HomeGuards.Make) com jogadores, relógio e corpos falsos: quem é mordido, quem é posto para fora, e quem nunca é.
return function(t)
	local HomeGuards = t.require("ServerScriptService/Game/HomeGuards")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.HomeGuards
	HomeGuards.Warn = function(...)
		error(table.concat({ ... }, " "), 0) -- no teste um aviso é um erro
	end

	local function world()
		local w = { now = 100, owner = { [1] = "ana", [2] = "bia" }, saves = { ana = { Dog = 1, Guard = 1, Name = 0, Out = 0 }, bia = {} }, yard = {}, hall = {}, friends = {}, later = {}, drawn = {}, hired = {}, door = {},
			bitten = {}, tossed = {}, done = {}, chased = {}, bites = true, tossOk = true, draws = 0,
			looks = { ana = { Cookies = 4, Own = {}, On = "" } } }
		w.sys = HomeGuards.Make({
			Now = function() return w.now end,
			Indexes = function() return { 1, 2 } end,
			Owner = function(i) return w.owner[i] end,
			Save = function(p) return w.saves[p] end,
			Looks = function(p, new)
				if new then
					w.looks[p] = new
				end
				return w.looks[p]
			end,
			House = function() return 1 end,
			Yard = function(i) return w.yard[i] or {} end,
			Crowd = function(i, owner)
				local list = {}
				for _, p in w.hall[i] or {} do
					if p ~= owner then
						table.insert(list, p)
					end
				end
				return #(w.hall[i] or {}) > 0, list
			end,
			Same = function(a, b) return w.friends[a .. b] == true or w.friends[b .. a] == true end,
			Draw = function(i, dog, save, fresh)
				w.drawn[i] = if dog then { Level = dog.Level, State = dog.State, Fresh = fresh or (w.drawn[i] and w.drawn[i].Fresh), Name = save.Name } else nil
				w.draws += 1
			end,
			Bite = function(p, i, level)
				table.insert(w.bitten, { p, i, level })
				return w.bites
			end,
			Hire = function(i, level, seen) w.hired[i], w.door[i] = level, seen end,
			Toss = function(p, i)
				table.insert(w.tossed, { p, i })
				return w.tossOk
			end,
			Chased = function(set) w.chased = set end,
			Done = function(p, what, value) table.insert(w.done, { p, what, value }) end,
			Later = function(seconds, fn) table.insert(w.later, { w.now + seconds, fn }) end,
		})
		function w.run(seconds)
			local till = w.now + seconds
			while w.now < till do
				w.now += C.Dog.Tick
				for i = #w.later, 1, -1 do
					if w.now >= w.later[i][1] then
						local fn = w.later[i][2]
						table.remove(w.later, i)
						fn()
					end
				end
				w.sys.Step()
			end
		end
		return w
	end

	-- quem tem cachorro tem; quem não tem não vê nada
	local w = world()
	w.sys.OnPlot("ana")
	w.sys.OnPlot("bia")
	t.eq(w.drawn[1] and w.drawn[1].Level, 1, "o cachorro da Ana nasce com a base")
	t.eq(w.drawn[2], nil, "a Bia ainda não tem")
	w.run(1)
	t.eq(#w.bitten, 0, "sem ninguém no quintal, sossego")

	-- entrou alguém
	w.yard[1] = { { Id = "caio", X = 0, Z = 24, Fx = 0, Fz = -1 } }
	w.run(0.5)
	t.eq(w.drawn[1].State, "warn", "rosna primeiro")
	t.eq(w.chased.caio, true, "e a tela da pessoa já sabe")
	w.run(2.5)
	t.eq(w.bitten[1] and w.bitten[1][1], "caio", "depois morde")
	t.eq(w.bitten[1][2], 1, "o da base 1")
	t.eq(w.bitten[1][3], 1, "com a força do nível dele")
	w.yard[1] = {}
	w.run(0.3)
	t.eq(w.chased.caio, nil, "saiu para a rua: ninguém mais o persegue")

	-- escapou da mordida: solta na hora
	w = world()
	w.sys.OnPlot("ana")
	w.bites = false
	w.yard[1] = { { Id = "caio", X = 0, Z = 24, Fx = 0, Fz = -1 } }
	w.run(4)
	t.check(#w.bitten >= 2, "tenta de novo")
	t.check(w.drawn[1].State ~= "hold", "e não fica pendurado em quem não foi mordido")

	-- a compra: aparece na hora e com a festa da chegada
	w = world()
	w.saves.bia.Dog = 1
	w.sys.OnBought("bia", "Dog")
	t.eq(w.drawn[2].Fresh, true, "comprou: a caixa da chegada")
	w.saves.bia.Dog = 2
	w.sys.OnBought("bia", "Dog")
	t.eq(w.drawn[2].Level, 2, "subiu: outro cachorro")
	w.sys.OnRelease(2)
	t.eq(w.drawn[2], nil, "o dono saiu: o cachorro vai junto")
	w.owner[2] = nil
	w.run(1)
	t.eq(w.drawn[2], nil, "e não volta sozinho")

	-- pancadas, casca de banana e portão
	w = world()
	w.sys.OnPlot("ana")
	t.eq(w.sys.Hurt(1, 19), true, "o golpe acerta")
	t.eq(w.sys.Hurt(1, 19), true, "o segundo")
	t.eq(w.sys.Hurt(1, 19), true, "e o terceiro derruba")
	t.eq(w.drawn[1].State, "down", "caiu")
	t.eq(w.sys.Hurt(1, 19), false, "caído não apanha")
	t.eq(w.sys.Hurt(2, 19), false, "base sem cachorro")
	t.eq(w.sys.Slip(1, 2), false, "nem escorrega caído")
	w.run(C.Dog.Down + 20)
	t.eq(w.drawn[1].State, "home", "volta para casa")
	t.eq(w.sys.Slip(1, 2), true, "a casca de banana derruba")
	w.run(12)
	w.sys.OnGate(1)
	w.sys.OnGate(2)
	w.run(3)
	t.eq(w.drawn[1].State, "bark", "late no portão")

	-- o segurança: só com gente no salão, e vai embora depois que esvazia
	w = world()
	w.sys.OnPlot("ana")
	w.run(1)
	t.eq(w.hired[1], nil, "casa vazia: ninguém em pé lá dentro")
	w.hall[1] = { "ana" }
	w.run(0.2)
	t.eq(w.hired[1], 1, "o dono entrou: ele está lá")
	t.eq(w.door[1], false, "no posto, e não chegando")
	w.saves.ana.Guard = 3
	w.run(0.2)
	t.eq(w.hired[1], 3, "melhorou com o dono lá dentro: troca na hora")
	w.run(C.Guard.Door.After + 0.2)
	w.saves.ana.Guard = 4
	w.run(0.2)
	t.check(w.hired[1] == 4 and w.door[1] == true, "e, com o dono olhando, o novo chega pela porta")
	w.hall[1] = {}
	w.run(1)
	t.eq(w.hired[1], 4, "esvaziou: espera um pouco")
	w.run(C.Guard.Linger)
	t.eq(w.hired[1], nil, "e sai")
	w.hall[2] = { "caio" }
	w.run(0.5)
	t.eq(w.hired[2], nil, "quem não comprou não tem")
	w.run(2)
	w.saves.bia.Guard = 1
	w.run(0.2)
	t.check(w.hired[2] == 1 and w.door[2] == true, "o primeiro da casa, contratado com gente lá dentro, também chega pela porta")
	w.hall[1] = { "caio" }
	w.run(0.2)
	w.sys.OnRelease(1)
	t.eq(w.hired[1], nil, "o dono saiu do jogo: ele também")

	-- posto para fora
	w = world()
	w.sys.OnKnock("caio", 1)
	t.eq(#w.tossed, 0, "ainda não: o susto primeiro")
	w.run(C.Toss.At + 0.2)
	t.eq(#w.tossed, 1, "e voa pela porta")
	t.eq(w.done[1] and w.done[1][1], "ana", "o dono fica sabendo")
	t.eq(w.done[1][2], "toss", "do que aconteceu")
	t.eq(w.done[1][3], "caio", "e com quem")
	w.tossOk = false
	w.sys.OnKnock("caio", 1)
	w.run(2)
	t.eq(#w.done, 1, "já tinha saído da casa: nada para contar")
	w.owner[1] = nil
	w.sys.OnKnock("caio", 1)
	w.run(2)
	t.eq(#w.done, 1, "sem dono também não")

	-- o dono e o bando não batem nos próprios guardas
	w = world()
	w.friends.anacaio = true
	t.eq(w.sys.Spares(1, "ana"), true, "a dona")
	t.eq(w.sys.Spares(1, "caio"), true, "o amigo do bando")
	t.eq(w.sys.Spares(1, "dudu"), false, "os outros batem")
	w.owner[1] = nil
	t.eq(w.sys.Spares(1, "ana"), false, "base sem dono")

	-- carinho e nome
	w = world()
	w.sys.OnPlot("ana")
	t.eq(w.sys.Pet("ana"), true, "carinho")
	w.run(0.2)
	t.eq(w.drawn[1].State, "pet", "de barriga para cima")
	local ok, why = w.sys.Pet("ana")
	t.eq(ok, false, "um de cada vez")
	t.eq(why, nil, "sem bronca")
	t.eq(w.sys.Pet("bia"), false, "sem cachorro, sem carinho")
	t.eq(w.sys.Pet("caio"), false, "sem base também")
	w.run(12)
	w.yard[1] = { { Id = "caio", X = 0, Z = 24, Fx = 0, Fz = -1 } }
	w.run(0.3)
	ok, why = w.sys.Pet("ana")
	t.eq(ok, false, "trabalhando")
	t.eq(why, "DOG_BUSY", "e a pessoa fica sabendo por quê")
	t.eq(w.sys.Rename("ana", 3), true, "nome novo")
	t.eq(w.saves.ana.Name, 3, "vai para o save")
	t.eq(w.sys.Rename("ana", 999), false, "nome que não existe")
	t.eq(w.sys.Rename("ana", "Rex"), false, "texto da tela não vale")
	t.eq(w.sys.Rename("ana", 0 / 0), false, "nem número estragado")
	t.eq(w.sys.Rename("ana", 0), true, "volta ao nome de fábrica")
	t.eq(w.sys.Rename("bia", 3), false, "sem cachorro não há o que batizar")

	-- a compra (PurchaseRules): em ordem, com o preço da lista, e nunca além do último
	local P = t.require("ReplicatedStorage/Shared/PurchaseRules")
	local profile = { Wallet = 1e9, Parts = 0, House = 1, Guards = nil :: any }
	for kind, list in { Dog = C.Dog.Levels, Guard = C.Guard.Levels } do
		for i, def in list do
			local before = profile.Wallet
			local good, cost = P.Validate(profile, kind)
			t.eq(good, true, kind .. " " .. i .. " está à venda")
			t.eq(cost.Money, def.Price, kind .. " " .. i .. " custa o da lista")
			P.Apply(profile, kind)
			t.eq(profile.Guards[kind], i, kind .. " subiu um")
			t.check(profile.Wallet <= before, "sem dinheiro de graça")
		end
		local good, _, reason = P.Validate(profile, kind)
		t.eq(good, false, kind .. ": não há sexto")
		t.eq(reason, "MAX_LEVEL", "e diz por quê")
	end
	local poor = { Wallet = 10, Parts = 0, Guards = { Dog = 0, Guard = 0, Name = 0, Out = 0 } }
	t.eq((P.Validate(poor, "Dog")), false, "sem dinheiro não leva")

	-- os visuais raros: compra com biscoito, veste de graça o que já é dele, e a força não muda
	w = world()
	w.sys.OnPlot("ana")
	t.eq(w.sys.Look("ana", "Cristal"), true, "com 4 biscoitos leva o primeiro")
	t.eq(w.looks.ana.Cookies, 1, "e paga 3")
	t.eq(w.looks.ana.On, "Cristal", "já vestido")
	t.eq(w.done[#w.done][3].Bought, true, "avisa que comprou")
	local count = #w.done
	t.eq(w.sys.Look("ana", "Cristal"), false, "tocar de novo não faz nada")
	t.eq(#w.done, count, "nem avisa")
	local fine, reason = w.sys.Look("ana", "Anjo")
	t.eq(fine, false, "sem biscoito não leva o segundo")
	t.eq(reason, "LOOK_SHORT", "e a tela sabe o motivo")
	t.eq(w.sys.Look("ana", ""), true, "volta ao de sempre")
	t.eq(w.done[#w.done][3].Bought, false, "sem comprar nada")
	t.eq(w.sys.Look("ana", "Cristal"), true, "e veste de novo")
	t.eq(w.looks.ana.Cookies, 1, "de graça")
	for _, wrong in { 3, {}, "Nada", 0 / 0 } :: { any } do
		t.eq((w.sys.Look("ana", wrong)), false, "pedido torto não vale")
	end
	t.eq((w.sys.Look("bia", "Cristal")), false, "sem save que grave, nada")
	w.looks.bia = { Cookies = 50, Own = {}, On = "" }
	fine, reason = w.sys.Look("bia", "Cristal")
	t.eq(fine, false, "sem cachorro, não veste")
	t.eq(reason, "LOOK_NODOG", "a tela diz que falta o cachorro")
	t.eq(w.looks.bia.Cookies, 50, "e o biscoito fica")
	t.eq(w.drawn[1].Level, 1, "o nível do cachorro é o mesmo")
end
