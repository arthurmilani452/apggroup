-- Os vizinhos: as contas (Shared/NeighborRules), os DataStores (Game/NeighborStore) e o servidor (Game/Neighbors.Make) com relógio, terrenos e
-- DataStores falsos. No servidor do Roblox quem confere é o tools/smoke/vizinhos_check.py
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local MintLook = t.require("ReplicatedStorage/Shared/MintLook")
	local RevengeRules = t.require("ReplicatedStorage/Shared/RevengeRules")
	local Rules = t.require("ReplicatedStorage/Shared/NeighborRules")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local NeighborStore = t.require("ServerScriptService/Game/NeighborStore")
	local Neighbors = t.require("ServerScriptService/Game/Neighbors")
	local C = Config.Neighbors
	local NOW = 1798400000
	local DAY = 86400

	local function deep(v)
		if type(v) ~= "table" then
			return v
		end
		local out = {}
		for k, x in v do
			out[k] = deep(x)
		end
		return out
	end
	local function save(over)
		local data = {
			Wallet = 5000, Vault = 777, House = 2, Fence = 1, Farm = 3, MintLook = 0, PlayTime = 4000, Treadmill = { Tier = 2, Level = 14, Bar = 3 },
			Pistons = { Ferro = 2, Aco = 0, Blindado = 0 }, Decoders = { Comum = 4 }, Guards = { Dog = 1, Guard = 0, Name = 3, Out = 9 },
			Stats = { Delivered = 12, ShopsRobbed = {} }, Neighbors = { Day = 0, Done = {} }, Revenge = { List = {}, Paid = {}, Count = 0, Day = 0, Today = 0 },
		}
		for k, v in over or {} do
			data[k] = v
		end
		return data
	end
	local function record(id, over)
		local r = Rules.Record(id, "Fulano" .. id, save(over), 4000, NOW)
		t.check(r ~= nil, "a ficha " .. id .. " saiu")
		return r
	end
	local function ids(list)
		local out = {}
		for i, one in list do
			out[i] = tostring(one.Id)
		end
		return table.concat(out, " ")
	end

	-- A FICHA: só o que se vê da rua ------------------------------------------------------------------------------------------
	local one = record(7)
	local fields = {}
	for key in one do
		table.insert(fields, key)
	end
	table.sort(fields)
	t.eq(table.concat(fields, " "), "At Dog Farm Fence Guard House Id Look Name Pistons Speed Tier", "a ficha tem só estes campos: nada de dinheiro, nada do save")
	t.eq(one.Look, 3, "sem escolha, o visual é o do nível")
	t.eq(record(7, { MintLook = 2 }).Look, 2, "e o escolhido, se já abriu")
	t.eq(record(7, { MintLook = 9 }).Look, 3, "o que não abriu não aparece")
	t.eq(Rules.Record(7, "Fulano", save(), Config.Invasion.NewbieShield - 1, NOW), nil, "novato no escudo não vira vizinho")
	t.eq(Rules.Record(7, "Fulano", nil, 9999, NOW), nil, "sem save, nada")
	t.eq(Rules.Record(0, "Fulano", save(), 9999, NOW), nil, "sem id, nada")
	t.eq(Rules.Record(7, "", save(), 9999, NOW), nil, "sem nome, nada")

	-- o que veio do DataStore nunca quebra a casa
	local wild = Rules.Clean({ Id = 9, Name = "Beto", House = 99, Fence = -3, Farm = 0 / 0, Look = "x", Tier = math.huge, Speed = 1e9, Pistons = { Ferro = 1e12, Quantico = 5, Lixo = 3 }, Dog = "3", Guard = -1, At = NOW }, NOW)
	t.check(wild ~= nil, "a ficha torta é consertada")
	t.eq(wild.House, 4, "casa: o último nível à venda")
	t.eq(wild.Fence, 0)
	t.eq(wild.Farm, 1)
	t.eq(wild.Look, 1)
	t.eq(wild.Tier, 1)
	t.eq(wild.Speed, Config.Treadmill.MaxLevel)
	t.eq(wild.Pistons.Ferro, Config.House[4].Slots, "nunca mais pistões que vagas")
	t.eq(wild.Pistons.Quantico, nil, "o que não está à venda não aparece")
	t.eq(wild.Dog + wild.Guard, 0)
	for _, bad in { 5, "x", {}, { Id = 1.5, Name = "a", At = NOW }, { Id = 3, Name = 7, At = NOW }, { Id = 3, Name = string.rep("a", 81), At = NOW }, { Id = 3, Name = "a" }, { Id = 3, Name = "a", At = NOW + DAY }, { Id = 3, Name = "a", At = NOW - (C.Days + 1) * DAY } } do
		t.eq(Rules.Clean(bad, NOW), nil, "ficha que não serve")
	end

	-- a casa: os mesmos níveis, no formato do save, e o visual da máquina sai igual
	for stage = 1, #Config.PlotLook.Mint.Stages do
		local r = Rules.Clean({ Id = 3, Name = "a", Farm = math.min(stage, 10), Look = stage, At = NOW }, NOW)
		local home = Rules.Home(r)
		t.eq(MintLook.Stage(home.Farm, home.MintLook, home.Stats.Delivered), stage, "visual " .. stage)
	end
	local home = Rules.Home(one)
	t.eq(home.Wallet, nil, "a casa não tem carteira")
	t.eq(home.Vault, nil, "nem cofre")
	t.eq(home.Rival, nil, "e não é a de um ladrão rival: tem esteira, estante e cachorro")
	t.eq(Formulas.Security(home.Pistons, Config.House[home.House].Slots), 2, "a tranca é a dele")
	t.eq(Rules.Power(one), Rules.Power(save()), "a força da ficha é a do save")
	t.check(Rules.Power(record(1, { Farm = 4 })) > Rules.Power(record(1, { House = 3 })), "a máquina pesa mais que a casa")

	-- AS FAIXAS -----------------------------------------------------------------------------------------------------------------
	t.eq(Rules.Band(3), "m3")
	t.eq(Rules.Band("x"), "m1")
	t.eq(table.concat(Rules.Bands(3), " "), "3 4 2 5 1 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30", "da mais perto para a mais longe, a de cima primeiro")
	t.eq(table.concat(Rules.Bands(30), " "), "30 29 28 27 26 25 24 23 22 21 20 19 18 17 16 15 14 13 12 11 10 9 8 7 6 5 4 3 2 1")
	local band = {}
	for i = 1, C.Keep + 5 do
		local r = record(i)
		r.At = NOW - 1000 + i
		band = Rules.Push(band, r, NOW)
	end
	t.eq(#band, C.Keep, "guarda só as últimas " .. C.Keep)
	t.eq(band[1].Id, C.Keep + 5, "a mais nova na frente")
	local again = record(20)
	band = Rules.Push(band, again, NOW)
	t.eq(#band, C.Keep, "a mesma pessoa não ocupa dois lugares")
	t.eq(band[1].Id, 20)
	t.eq(#Rules.Drop(band, 20, NOW), C.Keep - 1, "mudou de nível: sai")
	t.eq(#Rules.List(band, NOW + (C.Days + 1) * DAY), 0, "venceu: some sozinha")
	t.eq(#Rules.List("lixo", NOW), 0)
	t.eq(ids(Rules.List({ { Id = 1, Name = "a", At = NOW - 5 }, { Id = 1, Name = "novo", At = NOW }, 3, { Id = 2, Name = "b", At = NOW - 1 } }, NOW)), "1 2", "repetida: fica a mais nova")

	-- QUANTOS, QUEM E ONDE --------------------------------------------------------------------------------------------------------
	local plots = Config.Map.PlotCount
	for people = 1, plots do
		local n = Rules.Count(people, plots)
		t.check(n >= 0 and people + n <= math.max(people, plots - 1), people .. " pessoas e " .. n .. " vizinhos: sobra um terreno para quem chega")
		t.check(people > 2 or n >= 2, "com pouca gente, a praça tem vizinho")
		t.check(people < 6 or n == 0, "cheia, nenhum")
	end
	t.eq(Rules.Count(0, plots), 0)
	local pool = {}
	for farm = 1, 10 do
		table.insert(pool, record(100 + farm, { Farm = farm }))
	end
	local me = Rules.Power(save({ Farm = 5 }))
	local first = function() return 1 end
	local last = function(n) return n end
	for _, dice in { first, last } do
		local better, same, weak = Rules.Pick(pool, me, 1, dice), Rules.Pick(pool, me, 2, dice), Rules.Pick(pool, me, 3, dice)
		t.check(Rules.Power(better) > me, "o melhor é maior")
		t.check(math.abs(Rules.Power(same) - me) <= 2 * C.Weight.Farm, "o parecido é parecido")
		t.check(Rules.Power(weak) < me, "o fraco é menor")
	end
	t.eq(Rules.Pick(pool, me, 1, first).Id, 106, "o que dá vontade de passar: um degrau acima")
	t.eq(Rules.Pick(pool, me, 3, first).Id, 104)
	t.eq(Rules.Pick({}, me, 1, first), nil, "sem ninguém, nada")
	local top = Rules.Power(save({ Farm = 10 }))
	t.eq(Rules.Pick(pool, top, 1, first).Id, 110, "ninguém acima dele: o mais perto")

	-- um do lado, e os outros espalhados
	t.eq(Rules.Spot({ 2, 3, 4, 5, 6, 7 }, { 1 }, { 1 }), 2, "o primeiro mora do lado")
	t.eq(Rules.Spot({ 3, 4, 5, 6, 7 }, { 1 }, { 1, 2 }), 7, "o segundo, do outro lado da praça")
	t.eq(Rules.Spot({ 3, 4, 5, 6 }, { 1 }, { 1, 2, 7 }), 4, "o terceiro, no meio")
	t.eq(Rules.Spot({ 5, 6, 7 }, { 1 }, { 1 }), 7, "com gente parada na vaga do lado, a mais longe")
	t.eq(Rules.Spot({}, { 1 }, { 1 }), nil)
	t.eq(Rules.Farthest({ 2, 4, 7 }, { 1, 3 }), 7, "quem devolve o terreno é o mais longe")
	t.eq(Rules.Farthest({ 2, 4 }, { 3 }), 4, "empate: o de número maior")
	t.eq(Rules.Farthest({}, { 3 }), nil)

	-- A INVASÃO: quanto paga e os limites -------------------------------------------------------------------------------------------
	t.eq((Rules.Loot(save())), Config.SmallShops.Padaria.Money, "quem nunca roubou loja: a primeira")
	for zone = 1, 6 do
		local id = ShopBook.InZone(zone)
		local money, at = Rules.Loot(save({ Stats = { ShopsRobbed = { [id] = true } } }))
		t.eq(money, Config.SmallShops[id].Money, "zona " .. zone)
		t.eq(at, zone)
	end
	t.eq((Rules.Loot(save({ Stats = { ShopsRobbed = { Joalheria = true } } }))), Config.SmallShops.Relojoaria.Money, "a loja grande também abre a zona")
	t.eq((Rules.Loot(save({ Stats = { ShopsRobbed = { Cofrao = true } } }))), Config.SmallShops.Cambio.Money, "e o Banco abre a do Centro")
	t.eq((Rules.Loot(save({ Stats = { ShopsRobbed = { Lixo = true, Arcade = 3 } } }))), Config.SmallShops.Padaria.Money, "save torto")
	t.eq((Rules.Loot(nil)), Config.SmallShops.Padaria.Money)
	local state: any = { Day = 0, Done = {} }
	for i = 1, C.PerDay do
		t.eq(Rules.Refuse(state, i, NOW), nil, "vizinho " .. i .. " do dia")
		state = Rules.Mark(state, i, NOW)
		t.eq(Rules.Refuse(state, i, NOW), "NEIGHBOR_DONE", "cada um uma vez por dia")
	end
	t.eq(#Rules.Mark(state, 1, NOW).Done, C.PerDay, "marcar de novo não conta dois")
	t.eq(Rules.Refuse(state, 99, NOW), "NEIGHBOR_LIMIT", "e no máximo " .. C.PerDay .. " por dia")
	t.eq(Rules.Refuse(state, 1, NOW + DAY), nil, "amanhã abre tudo de novo")
	t.eq(Rules.Refuse("lixo", 1, NOW), nil)
	t.eq(Rules.Refuse({ Day = Rules.Today(nil, NOW).Day, Done = { "a", 1.5, 3, 3 } }, 3, NOW), "NEIGHBOR_DONE", "save torto não quebra")

	-- OS RECADOS ---------------------------------------------------------------------------------------------------------------------
	local notes = {}
	for i = 1, C.Recados + 2 do
		notes = Rules.AddNote(notes, { Id = i, Name = "Ladrao" .. i, Took = 35, At = NOW + i }, NOW + i)
	end
	t.eq(#notes, C.Recados, "no máximo " .. C.Recados .. " recados")
	t.eq(notes[1].Id, C.Recados + 2, "o mais novo primeiro")
	notes = Rules.AddNote(notes, { Id = 5, Name = "Ladrao5", Took = 165, At = NOW + 50 }, NOW + 50)
	t.eq(#notes, C.Recados)
	t.eq(notes[1].Took, 200, "a mesma pessoa de novo: um recado só, com a soma")
	t.eq(#Rules.Notes({ 1, "x", { Id = 1, Name = "a", Took = 0, At = NOW }, { Id = 1, Name = "a", Took = 0 / 0, At = NOW }, { Id = 2, Name = "b", Took = 5, At = NOW - (C.Days + 1) * DAY } }, NOW), 0, "recado torto ou vencido não aparece")

	-- OS DATASTORES (falsos: guardam cópia, como o de verdade, e caem quando a gente quer) ---------------------------------------------
	local function shop()
		local d: any = { data = {}, fail = false, reads = 0, writes = 0, log = 0, names = {}, tags = {} }
		local function guard()
			if d.fail then
				error("502 DataStore fora do ar")
			end
		end
		function d.Open(name)
			guard()
			d.data[name] = d.data[name] or {}
			d.names[name] = true
			local box = d.data[name]
			return {
				GetAsync = function(_, key)
					guard()
					d.reads += 1
					return deep(box[key])
				end,
				UpdateAsync = function(_, key, fn)
					guard()
					d.writes += 1
					local new, tag = fn(deep(box[key]))
					if new == nil then
						return nil
					end
					box[key] = deep(new)
					d.tags[name .. "|" .. key] = tag
					return deep(new)
				end,
				RemoveAsync = function(_, key)
					guard()
					d.writes += 1
					local old = box[key]
					box[key] = nil
					return old
				end,
			}
		end
		return d
	end
	local function storeOn(d, clock)
		return NeighborStore.Make({ Open = d.Open, Now = clock, Wait = function() end, Log = function() d.log += 1 end })
	end
	local now = NOW
	local clock = function() return now end
	local d = shop()
	local store = storeOn(d, clock)
	t.eq(store.Save(record(7)), true)
	t.eq(d.data[C.Store].u_7.Id, 7, "a chave da pessoa")
	t.eq(#d.data[C.Store].m3, 1, "e a faixa do nível da máquina")
	t.eq(d.tags[C.Store .. "|u_7"][1], 7, "a chave da pessoa diz de quem é")
	t.eq(d.tags[C.Store .. "|m3"], nil)
	store.Save(record(7, { Farm = 4 }))
	t.eq(#d.data[C.Store].m3, 0, "subiu de nível: sai da faixa antiga")
	t.eq(d.data[C.Store].m4[1].Id, 7)
	t.eq(d.names["PlayerData"], nil)
	local count = 0
	for name in d.names do
		count += 1
		t.check(name == C.Store or name == C.Notes, "só mexe nos DataStores novos: " .. name)
	end
	t.eq(count, 1)
	t.check(C.Store ~= C.Notes and C.Store ~= Config.DataStoreName and C.Notes ~= Config.DataStoreName, "nomes próprios")

	local other = storeOn(d, clock) -- outro servidor
	local budget = { Left = 2 }
	t.eq(ids(other.Band(4, budget)), "7", "outro servidor acha a casa")
	other.Band(4, budget)
	t.eq(budget.Left, 1, "o que foi lido há pouco não lê de novo")
	t.eq(#other.Band(3, budget), 0, "faixa vazia não é erro")
	t.eq(other.Band(5, budget), nil, "acabou o saldo: não lê")
	t.eq(other.Find(7, budget), nil)
	budget.Left = 3
	t.eq(other.Find(7, budget).Name, "Fulano7", "a casa de uma pessoa só")
	t.eq(other.Find(8, budget), nil, "quem nunca foi guardado")
	other.Find(8, budget)
	t.eq(budget.Left, 1, "e a resposta vale um tempo")
	now += C.Cache + 1
	other.Band(4, budget)
	t.eq(budget.Left, 0, "depois lê de novo")

	d.fail = true
	now += C.Cache + 1
	budget.Left = 3
	t.eq(other.Band(4, budget), nil, "fora do ar: nada, sem erro")
	t.eq(budget.Left, 0, "e não insiste nesta busca")
	t.eq(other.Save(record(7), 3), false)
	t.eq(other.Tell(7, { Id = 1, Name = "a", Took = 5, At = now }), false)
	t.eq(#other.Take(7), 0)
	d.fail = false
	store.Tell(7, { Id = 1, Name = "Ana", Took = 35, At = now })
	store.Tell(7, { Id = 2, Name = "Bia", Took = 165, At = now + 1 })
	t.eq(ids(other.Take(7)), "2 1", "os recados esperam por quem está fora")
	t.eq(#other.Take(7), 0, "e são lidos uma vez só")
	t.eq(d.data[C.Notes].u_7, nil)
	-- gente inventada (os ids de teste são negativos) nunca entra nos DataStores do jogo
	local picky = NeighborStore.Make({ Open = d.Open, Now = clock, Wait = function() end, Log = function() d.log += 1 end, Real = function(id) return id > 0 end })
	d.writes = 0
	t.eq(picky.Save(Rules.Record(-7, "Teste", save(), 9999, now)), true, "para quem chama, deu certo")
	t.eq(picky.Tell(-7, { Id = 1, Name = "Ana", Took = 35, At = now }), true)
	t.eq(picky.Tell(7, { Id = -1, Name = "Teste", Took = 35, At = now }), true)
	t.eq(d.writes, 0, "e nada foi gravado")
	picky.Save(record(7))
	t.check(d.writes > 0, "gente de verdade é")

	-- O SERVIDOR ----------------------------------------------------------------------------------------------------------------------
	Neighbors.Warn = function(...)
		error(table.concat({ ... }, " "))
	end
	local function world(d2)
		local w: any = { now = NOW, players = {}, owners = {}, houses = {}, inside = {}, near = {}, mates = {}, told = {}, events = {}, vacated = {}, later = {}, hold = false }
		w.d = d2 or shop()
		w.sys = Neighbors.Make({
			Now = function() return w.now end,
			People = function()
				local list = {}
				for _, p in w.players do
					if p.plot then
						table.insert(list, { Player = p, Id = p.UserId, Name = p.DisplayName, Plot = p.plot, Data = p.profile.Data })
					end
				end
				return list
			end,
			Profile = function(p) return p.profile end,
			Played = function(p) return p.profile.Data.PlayTime end,
			Lots = function()
				local free = {}
				for i = 1, plots do
					if not w.owners[i] and not w.houses[i] then
						table.insert(free, i)
					end
				end
				return free, plots
			end,
			Settle = function(index, ghost)
				t.check(w.owners[index] == nil and w.houses[index] == nil, "a casa sobe num terreno vago")
				t.check(not w.inside[index] and not w.near[index], "e sem gente em cima, nem encostada no portão ou no palco da esteira")
				w.houses[index] = ghost
				return true
			end,
			Vacate = function(index)
				w.houses[index] = nil
				table.insert(w.vacated, index)
			end,
			Inside = function(index) return w.inside[index] == true end,
			Near = function(index) return w.near[index] == true or w.inside[index] == true end,
			Mates = function(p) return w.mates[p] or {} end,
			Random = function() return 1 end,
			Later = function(fn)
				if w.hold then
					table.insert(w.later, fn)
				else
					fn()
				end
			end,
			Told = function(p) table.insert(w.told, p.UserId) end,
			Event = function(p, name, value, fields) table.insert(w.events, name .. ":" .. p.UserId .. ":" .. value .. (if fields then ":" .. fields.zona else "")) end,
			Store = storeOn(w.d, function() return w.now end),
		})
		function w.join(id, over)
			local p: any = { UserId = id, DisplayName = "Jogador" .. id, profile = { CanSave = true, Data = save(over) } }
			table.insert(w.players, p)
			w.sys.OnLoaded(p)
			local free: number? = nil
			for i = plots, 1, -1 do
				if not w.owners[i] and not w.houses[i] then
					free = i
				end
			end
			p.plot = free or w.sys.Yield()
			if p.plot then
				t.eq(w.houses[p.plot], nil, "o terreno veio limpo")
				w.owners[p.plot] = p
			end
			return p
		end
		function w.quit(p)
			w.sys.OnPlayerRemoving(p)
			w.owners[p.plot] = nil
			table.remove(w.players, table.find(w.players, p))
		end
		function w.run(seconds)
			for _ = 1, math.ceil(seconds / C.Tick) do
				w.now += C.Tick
				w.sys.Step()
			end
		end
		function w.list()
			local out = {}
			for _, base in w.sys.Bases() do
				table.insert(out, base.Plot .. "=" .. base.Id)
			end
			return table.concat(out, " ")
		end
		return w
	end
	-- uma cidade com gente de todo nível que já passou por ela
	local function town()
		local d2 = shop()
		local s = storeOn(d2, function() return NOW - 100 end)
		for farm = 1, 10 do
			for k = 1, 3 do
				s.Save(Rules.Record(farm * 10 + k, "Vizinho" .. farm .. k, save({ Farm = farm, House = math.min(4, 1 + farm // 3) }), 9999, NOW - 100))
			end
		end
		d2.reads = 0
		return d2
	end

	local w = world(town())
	local ana = w.join(1, { Farm = 5 })
	t.eq(ana.plot, 1)
	w.run(10)
	local bases = w.sys.Bases()
	t.eq(#bases, 3, "sozinha no servidor: três vizinhos na praça")
	t.check(w.d.reads <= 3 + 1, "com até três leituras (e a dos recados): " .. w.d.reads)
	local seenBetter, seenWeak = false, false
	for _, base in bases do
		local ghost = w.houses[base.Plot]
		t.eq(ghost.UserId, base.Id)
		t.eq(ghost.Neighbor, true)
		t.eq(base.Name, ghost.DisplayName)
		t.eq(base.Income, Formulas.FarmIncome(ghost.Data.Farm), "a renda da máquina dele, para a coroa")
		t.eq(base.Level, 14, "e o nível da esteira, para o sapato de ouro")
		t.check(ghost.Data.Vault >= Config.Invasion.MinVault, "tem o que roubar")
		seenBetter = seenBetter or Rules.Power(ghost.Data) > Rules.Power(ana.profile.Data)
		seenWeak = seenWeak or Rules.Power(ghost.Data) < Rules.Power(ana.profile.Data)
	end
	t.check(seenBetter and seenWeak, "um melhor e um mais fraco")
	t.check(w.houses[2] ~= nil and w.houses[7] ~= nil, "um do lado e um do outro lado da praça")
	local before = w.list()
	w.run(600)
	t.eq(w.list(), before, "e ficam: ninguém troca de casa sem motivo")

	-- chega gente: a vaga é de quem chega
	local beto = w.join(2)
	t.eq(beto.plot, 3, "o terreno livre primeiro")
	w.run(60)
	t.eq(#w.sys.Bases(), 3)
	w.join(3)
	w.near[2], w.near[4], w.near[7] = true, true, true
	w.run(60)
	t.eq(#w.sys.Bases(), 3, "com gente por perto nenhum some")
	w.near = {}
	w.run(60)
	t.eq(#w.sys.Bases(), 2, "com três pessoas, dois vizinhos")
	local n4, n5 = w.join(4), w.join(5)
	t.check(n4.plot and n5.plot, "todos têm terreno")
	local n6 = w.join(6)
	t.check(n6.plot ~= nil, "encheu de uma vez: um vizinho sai na hora")
	local n7 = w.join(77)
	t.check(n7.plot ~= nil, "e o outro também")
	t.eq(#w.sys.Bases(), 0)
	t.eq(w.sys.Yield(), nil, "sem vizinho, nada a devolver")
	for _, p in { n4, n5, n6, n7, beto } do
		w.quit(p)
	end
	w.run(60)
	t.check(#w.sys.Bases() >= 2, "saiu gente: eles voltam")

	-- o dono chegou: a casa dele de mentira vai embora antes do terreno de verdade
	local w2 = world(town())
	w2.join(1, { Farm = 5 })
	w2.run(10)
	local id = w2.sys.Bases()[1].Id
	local owner = w2.join(id)
	t.check(owner.plot ~= nil and w2.sys.PlotOf(id) == nil, "ninguém tem duas casas na praça")
	w2.run(120)
	t.eq(w2.sys.PlotOf(id), nil, "e ela não volta enquanto ele está aqui")

	-- Yield: quem está com gente dentro sai por último
	local w3 = world(town())
	w3.join(1)
	w3.run(10)
	w3.inside[7] = true
	t.check(w3.sys.Yield() ~= 7, "o que tem gente dentro fica por último")
	w3.sys.Yield()
	t.eq(w3.sys.Yield(), 7, "mas se é o que sobrou, sai")

	-- da mesma quadrilha não é vizinho
	local w4 = world(town())
	local p4 = w4.join(1, { Farm = 5 })
	local crew = {}
	for farm = 1, 10 do
		for k = 1, 3 do
			crew[farm * 10 + k] = not (farm == 5 and k == 3)
		end
	end
	for key, on in crew do
		crew[key] = if on then true else nil
	end
	w4.mates[p4] = crew
	w4.run(200)
	t.eq(w4.list(), "2=53", "só quem não é do bando dela")
	t.eq(w4.sys.Friend(p4, { UserId = 52 }), true)
	t.eq(w4.sys.Friend(p4, { UserId = 53 }), false)

	-- entrou alguém do bando de um vizinho (ou alguém daqui entrou para o bando dele): aquela casa ninguém dele pode invadir, então dá lugar a outra
	local wm = world(town())
	wm.join(1, { Farm = 5 })
	wm.run(10)
	local pal = wm.sys.Bases()[1]
	local mate = wm.join(2)
	wm.mates[mate] = { [pal.Id] = true }
	wm.near[pal.Plot] = true
	wm.run(60)
	t.eq(wm.sys.PlotOf(pal.Id), pal.Plot, "com gente por perto, espera")
	wm.near = {}
	wm.run(60)
	t.eq(wm.sys.PlotOf(pal.Id), nil, "a casa do colega sai da praça")
	t.eq(#wm.sys.Bases(), 3, "e vem outra")
	-- e quem virou colega enquanto esperava a vez de levantar não levanta
	local wq = world(town())
	local solo = wq.join(1, { Farm = 5 })
	wq.run(C.Tick) -- a busca achou os três, e nenhuma casa subiu ainda
	t.eq(#wq.sys.Bases(), 0)
	local all = {}
	for farm = 1, 10 do
		for k = 1, 3 do
			all[farm * 10 + k] = true
		end
	end
	wq.mates[solo] = all
	wq.now += 10 -- (a lista da quadrilha vale alguns segundos)
	wq.run(60)
	t.eq(#wq.sys.Bases(), 0, "da quadrilha dela não é vizinho, nem quem já estava na fila")

	-- DataStore fora do ar: as vagas ficam vazias, como hoje, e ninguém sente
	local w5 = world(town())
	w5.d.fail = true
	local p5 = w5.join(1)
	w5.run(300)
	t.eq(#w5.sys.Bases(), 0, "sem DataStore, sem vizinho")
	w5.quit(p5)
	t.eq(w5.sys.Pending(), 0)
	w5.d.fail = false
	w5.join(1)
	w5.run(120)
	t.eq(#w5.sys.Bases(), 3, "voltou: eles aparecem")

	-- A INVASÃO e o recado: o dono não perde nada e fica sabendo
	local w6 = world(town())
	local thief = w6.join(1, { Farm = 5, Stats = { Delivered = 9, ShopsRobbed = { Sorveteria = true } } })
	w6.run(10)
	local target = w6.sys.Bases()[1]
	local ghost = w6.houses[target.Plot]
	t.eq(w6.sys.Refuse(thief, ghost), nil)
	t.eq(w6.sys.Loot(thief), Config.SmallShops.Sorveteria.Money, "paga o caixa da lojinha da zona dele")
	local pile = ghost.Data.Vault
	w6.sys.Stolen(thief, ghost, 165)
	t.eq(w6.sys.Refuse(thief, ghost), "NEIGHBOR_DONE")
	t.eq(thief.profile.Data.Neighbors.Done[1], target.Id, "a conta fica no save de quem invadiu")
	t.check(ghost.Data.Vault < pile and ghost.Data.Vault >= Config.Invasion.MinVault, "a pilha que se vê baixa")
	t.eq(w6.events[1], "vizinho:1:165:2")
	t.eq(w6.d.data[C.Notes]["u_" .. target.Id][1].Took, 165, "o recado espera por ele")
	t.eq(w6.d.data[C.Store]["u_" .. target.Id].Farm, ghost.Data.Farm, "a ficha dele não muda")

	-- ele troca de lugar depois de um tempo, sem ninguém por perto
	w6.near[target.Plot] = true
	w6.run(C.Swap + 60)
	t.eq(w6.sys.PlotOf(target.Id), target.Plot, "com gente por perto, espera")
	w6.near = {}
	w6.run(60)
	t.eq(w6.sys.PlotOf(target.Id), nil, "o que ela já invadiu dá lugar a outro")
	t.eq(#w6.sys.Bases(), 3)

	-- o dono volta, em outro servidor: a linha do cartão, a marca, e a casa do ladrão na praça dele
	w6.quit(thief)
	t.eq(w6.d.data[C.Store].u_1.Name, "Jogador1", "saiu: a ficha dele foi guardada")
	local w7 = world(w6.d)
	w7.now = w6.now + 3600
	local victim = w7.join(target.Id, { Farm = 5 })
	t.eq(w7.told[1], target.Id)
	t.eq(w7.sys.Back(victim)[1].Name, "Jogador1", "ele fica sabendo quem foi")
	local mark = RevengeRules.Find(RevengeRules.Clean(victim.profile.Data.Revenge, w7.now), 1, w7.now)
	t.check(mark ~= nil and mark.Took == 165, "a marca da vingança, pelas regras de sempre")
	t.eq(tostring(victim.profile.Data.Revenge.List[1].Away) .. " " .. RevengeRules.Lost(mark), "165 0", "e o save diz que foi com ele fora: a tela não pode dizer que levou")
	t.eq(victim.profile.Data.Wallet, 5000, "não perdeu nada")
	t.eq(victim.profile.Data.Vault, 777)
	w7.run(30)
	t.check(w7.sys.PlotOf(1) ~= nil, "a casa de quem invadiu aparece na praça dele")
	t.eq(w7.sys.PlotOf(1), 2, "do lado")
	local m = { Kind = "invasion", Neighbor = true, Revenge = { Extra = 82, Done = true } }
	w7.sys.Avenged(victim, m)
	t.eq(w7.events[1], "vizinho_vinganca:" .. target.Id .. ":82")
	w7.sys.Avenged(victim, { Kind = "invasion", Revenge = { Extra = 82, Done = true } })
	w7.sys.Avenged(victim, { Kind = "invasion", Neighbor = true })
	t.eq(#w7.events, 1, "só a vingança num vizinho conta aqui")

	-- o ladrão saiu com a vítima ainda no servidor: a casa dele vem na hora, no lugar de um comum
	local w8 = world(town())
	local a8, b8 = w8.join(1), w8.join(2)
	w8.run(20)
	t.eq(#w8.sys.Bases(), 3)
	local st = RevengeRules.Clean(nil, w8.now)
	RevengeRules.Mark(st, 2, "Jogador2", 400, w8.now)
	a8.profile.Data.Revenge = st
	w8.run(60)
	t.eq(w8.sys.PlotOf(2), nil, "com ele aqui, a casa é a de verdade")
	w8.quit(b8)
	w8.run(20)
	t.check(w8.sys.PlotOf(2) ~= nil, "saiu: dá para ir atrás do mesmo jeito")
	t.eq(#w8.sys.Bases(), 3)
	a8.profile.Data.Neighbors = Rules.Mark(nil, 2, w8.now)

	-- quem saiu no meio de uma busca não deixa nada para trás
	local w9 = world(town())
	w9.hold = true
	local p9 = w9.join(1)
	w9.run(10)
	w9.quit(p9)
	for _, fn in w9.later do
		fn()
	end
	w9.run(10)
	t.eq(#w9.sys.Bases(), 0, "sem ninguém, nenhuma casa")
	t.eq(w9.sys.Pending(), 0)

	-- só-leitura (o save não carregou): não guarda, não marca, não paga
	local w10 = world(town())
	local p10 = w10.join(1)
	p10.profile.CanSave = false
	w10.sys.Stolen(p10, { UserId = 51, Index = 2, Data = { Vault = 100 } }, 35)
	t.eq(#w10.events, 0)
	w10.quit(p10)
	t.eq(w10.d.data[C.Store].u_1, nil)

	-- quem joga também é guardado de tempos em tempos
	local w11 = world()
	w11.join(1)
	w11.run(C.Every + 10)
	t.check(w11.d.data[C.Store].u_1 ~= nil, "o servidor pode cair: a ficha já está lá")
	t.eq(#w11.sys.Bases(), 0, "e a própria casa nunca vira vizinha")

	-- a casa só nasce num terreno sem ninguém por perto: a esteira e a placa ficam fora do muro, e há quem treine no palco de uma vaga
	local w12 = world(town())
	w12.join(1, { Farm = 5 })
	for i = 2, plots do
		w12.near[i] = i ~= 5
	end
	w12.run(60)
	t.eq(#w12.sys.Bases(), 1, "só sobe onde não há ninguém")
	t.eq(w12.sys.Bases()[1].Plot, 5)
	w12.near = {}
	w12.run(120)
	t.eq(#w12.sys.Bases(), 3, "saiu gente: as outras sobem")
	local w13 = world(town())
	w13.join(1, { Farm = 5 })
	for i = 2, plots do
		w13.near[i] = true
	end
	w13.run(120)
	t.eq(#w13.sys.Bases(), 0, "com gente perto de todas as vagas, nenhuma")
	w13.near = {}
	w13.run(60)
	t.eq(#w13.sys.Bases(), 3, "e elas voltam a ser procuradas")

	-- NO JOGO: o que ficou ligado nos outros arquivos ----------------------------------------------------------------------------------
	t.eq(#Neighbors.Bases(), 0, "sem o Init, nenhuma casa")
	t.eq(Neighbors.Yield(), nil)
	-- dono, 28/12: "Tirar essas casas". Desligado, o jogo responde como se não houvesse ninguém fora, e nada abre os DataStores
	t.eq(C.On, false, "as casas de quem está fora saíram da praça")
	local opened = 0
	local open = Neighbors.Open
	Neighbors.Open = function() opened += 1 end
	Neighbors.Init()
	Neighbors.OnLoaded({}) Neighbors.OnPlayerRemoving({}) Neighbors.Step()
	t.eq(#Neighbors.Bases(), 0, "desligado, nenhuma casa"); t.eq(Neighbors.PlotOf(1), nil); t.eq(Neighbors.Back({}), nil, "nenhum recado"); t.eq(opened, 0, "e nenhum DataStore aberto")
	Neighbors.Open = open
	local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
	local loaded, assign = string.find(main, "Registry.Neighbors.OnLoaded(player)", 1, true), string.find(main, 'step("Plots.Assign"', 1, true)
	t.check(loaded ~= nil and assign ~= nil and loaded < assign, "a casa dele sai antes de ele ganhar o terreno")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Data.luau"), "Neighbors = { Day = 0, Done = {} }", 1, true) ~= nil, "o campo do save tem padrão")
	t.eq(Neighbors.StoreSuffix, "", "no jogo, os nomes de verdade")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Neighbors.luau"), 'return id > 0 or Neighbors.StoreSuffix ~= ""', 1, true) ~= nil, "e só gente de verdade neles")
	local function has(path, scope, text, msg)
		local code = string.gsub(t.readFile("avenida/src/ServerScriptService/Game/" .. path), "%-%-[^\n]*", "")
		local body = string.match(code, "function " .. scope .. "%(.-\nend\n")
		t.check(body ~= nil and string.find(body, text, 1, true) ~= nil, path .. ": " .. msg)
	end
	has("Invasion.luau", "giveBag", "Neighbor = if NeighborRules.Away(owner) then true else nil", "o malote diz que a casa era de quem está fora")
	has("Invasion.luau", "tryVaultSteal", "amount = Registry.Neighbors.Loot(player)", "é o jogo que paga")
	has("Invasion.luau", "tryVaultSteal", "Registry.Neighbors.Stolen(player, st.owner, amount)", "a conta do dia e o recado")
	has("Invasion.luau", "blockedBy", "tired(player, st)", "o portão e o cofre respeitam o limite do dia")
	has("Invasion.luau", "onDoorTriggered", "tired(player, st)", "e a porta também, antes de gastar o decodificador")
	has("Carry.luau", "deliver", "Registry.Neighbors.Avenged(player, m)", "a vingança num vizinho é medida")
	has("Carry.luau", "spawnDropped", 'SetAttribute("Neighbor", m.Neighbor)', "o malote no chão também sabe")
	has("Home.luau", "sweep", 'bag:GetAttribute("Neighbor") == true', "e não fica trancado dentro da casa")
	has("Revenge.luau", "stampGate", "Registry.Neighbors.PlotOf(userId)", "o DEVOLVIDO COM JUROS também no portão de quem está fora")
	has("Plots.luau", "Plots.Assign", "Registry.Neighbors.Yield()", "a vaga é de quem chega")
end
