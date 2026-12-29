-- As lojinhas (Config.SmallShops), as cinco primeiras e as de 27/12: números, dinheiro por minuto contra a loja grande da zona, estoque de 2, itens, celular
-- e rota. A segunda lojinha de uma zona tem a mesma conta da primeira
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local StockRules = t.require("ReplicatedStorage/Shared/StockRules")
	local LootRules = t.require("ReplicatedStorage/Shared/LootRules")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")
	local RouteRules = t.require("ReplicatedStorage/Shared/RouteRules")
	local Drops = t.require("ReplicatedStorage/Shared/Drops")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local LootSpots = t.require("ReplicatedStorage/Shared/LootSpots")
	local SmallSpots = t.require("ReplicatedStorage/Shared/SmallLootSpots")
	local SS = Config.SmallShop

	-- quem é a loja grande de cada zona
	local bigOf = {}
	for id, shop in Config.Shops do
		if shop.Enabled then
			bigOf[shop.Zone] = id
		end
	end
	t.eq(bigOf[6], nil, "no Centro Financeiro a grande é o Cofrão, que não é loja de caixa")
	bigOf[6] = "Banco" -- a do papel (desligada): é dela a escada de dinheiro, de segurar e de espera
	local Vault = Config.BigHeists.Cofrao
	local first = { "Padaria", "Sorveteria", "Brinquedos", "Arcade", "Relojoaria" }
	local later = { PetShop = 1, Surf = 2, Fosseis = 3, Tenis = 4, Antiquario = 5, Cambio = 6 } -- as de 27/12 e a zona de cada uma
	local money = { 35, 495, 1900, 4400, 22000, 80000 }
	local ids, zoneOf = table.clone(first), {}
	for zone, id in first do
		zoneOf[id] = zone
	end
	for id, zone in later do
		table.insert(ids, id)
		zoneOf[id] = zone
	end
	local count = 0
	for id in Config.SmallShops do
		count += 1
		t.check(zoneOf[id] ~= nil, id .. " não é uma das combinadas")
		t.eq(Config.Shops[id], nil, id .. " fica fora de Config.Shops (uma loja grande por zona)")
		t.eq(Config.BigHeists[id], nil)
	end
	t.eq(count, #ids)

	-- um número por zona, na conta combinada: 55% do dinheiro, 60% do segurar, a mesma arma e a mesma espera
	for _, id in ids do
		local zone = zoneOf[id]
		local small, big = Config.SmallShops[id], Config.Shops[bigOf[zone]]
		t.eq(small.Zone, zone, id .. " na zona " .. zone)
		t.eq(small.Enabled, true)
		t.eq(small.Money, money[zone])
		t.check(math.abs(small.Hold - big.Hold * 0.6) < 1e-9, id .. ": segurar 60% da loja grande")
		t.eq(small.Reopen, big.Reopen)
		t.eq(small.Weapon, if zone == 6 then Vault.Weapon else big.Weapon)
		t.check(small.Side == 1 or small.Side == -1)
		t.check(small.Start > Config.Map.ZoneLength * (zone - 1) and small.Start < Config.Map.ZoneLength * zone, id .. " dentro da zona")
	end
	t.eq(SS.PerRound, 2, "2 roubos por rodada")
	t.check(SS.PromptDistance < Config.Robbery.PromptDistance, "alcance menor: o prédio é pequeno")

	-- dinheiro por minuto: a lojinha nunca paga mais que a loja grande da zona, em nenhuma conta
	local walk, carry = Config.Player.WalkSpeed, Config.Player.WalkSpeed * Config.Carry.SpeedMult
	local function rates(def, per, spots)
		local x = Config.Map.AvenueStartX + def.Start
		local trip = x / walk + def.Hold + x / carry
		local cash = per * def.Money
		local items, holdItems = 0, 0
		for _, spot in spots do
			if spot.Rarity ~= "Lendario" then
				items += LootRules.Value(def.Money, spot.Rarity)
				holdItems += LootRules.Hold(spot.Rarity)
			end
		end
		local minutes = Config.ShopStock.Round / 60
		return {
			segurando = def.Money / def.Hold * 60,
			reabre = def.Money / (def.Hold + def.Reopen) * 60,
			corrida = def.Money / math.max(trip, def.Hold + def.Reopen) * 60,
			rodada = cash / minutes,
			rodadaComItens = (cash + items) / minutes,
			vitrineSegurando = items / holdItems * 60,
		}
	end
	local function spotsOf(list, id)
		local out = {}
		for _, spot in list do
			if spot.ShopId == id then
				table.insert(out, spot)
			end
		end
		return out
	end
	for _, id in ids do
		local big = bigOf[zoneOf[id]]
		local a = rates(Config.SmallShops[id], ShopBook.PerRound(id), spotsOf(SmallSpots, id))
		-- (a do papel não tem vitrine: entram as da grande da zona 5, com o dinheiro da zona 6)
		local b = rates(Config.Shops[big], ShopBook.PerRound(big), spotsOf(LootSpots, if zoneOf[id] == 6 then bigOf[5] else big))
		if zoneOf[id] == 6 then
			t.check(a.rodada < Vault.Full / (Vault.Reopen / 60), id .. ": o caixa dela por minuto fica abaixo do Cofrão cheio")
		end
		for name, value in a do
			t.check(value <= b[name], string.format("%s paga mais por minuto que %s (%s: %.1f contra %.1f)", id, big, name, value, b[name]))
			t.check(value > 0, id .. ": " .. name)
		end
	end

	-- prêmios: só Peças e Decodificador Comum, com chance e quantidade até as da loja grande
	for _, id in ids do
		local zone = zoneOf[id]
		local best = { Decoder = 0, Parts = 0 }
		local most = 0
		for _, d in Config.Shops[bigOf[zone]].Drops do
			if best[d.Kind] then
				best[d.Kind] = math.max(best[d.Kind], d.Chance)
			end
			if d.Kind == "Parts" then
				most = d.Count
			end
		end
		for _, d in Config.SmallShops[id].Drops do
			t.check(d.Kind == "Parts" or (d.Kind == "Decoder" and d.Id == "Comum" and d.Count == 1), id .. ": prêmio que não pode cair")
			t.check(d.Chance > 0 and d.Chance <= best[d.Kind], id .. ": chance de " .. d.Kind .. " maior que a da loja grande")
			t.check(d.Kind ~= "Parts" or d.Count <= most, id .. ": Peças demais")
		end
		local out = Drops.Roll(id, Rng.new(7, 1), { Weapons = {}, Blueprints = {} })
		t.eq(next(out.Pistons), nil)
		t.eq(next(out.Blueprints), nil)
	end

	-- ShopBook: quem é quem
	t.eq(ShopBook.Folder("Padaria"), "SmallShops")
	t.eq(ShopBook.Folder("Pastelaria"), "Shops")
	t.eq(ShopBook.Folder("MuseuSol"), "BigHeists")
	t.eq(ShopBook.Folder("Nada"), nil)
	t.eq(ShopBook.Find("Padaria"), Config.SmallShops.Padaria)
	t.eq(ShopBook.Find("Pastelaria"), Config.Shops.Pastelaria)
	t.eq(ShopBook.Find("MuseuSol"), nil, "o museu não tem caixa nem estoque")
	t.eq(ShopBook.Any("MuseuSol"), Config.BigHeists.MuseuSol)
	t.eq(ShopBook.PerRound("Padaria"), 2)
	t.eq(ShopBook.PerRound("Posto"), 3)
	t.eq(ShopBook.PromptDistance("Padaria"), SS.PromptDistance)
	t.eq(ShopBook.PromptDistance("Posto"), Config.Robbery.PromptDistance)
	-- a linha do estoque na tela mostra uma lojinha por zona: a primeira, sempre a mesma
	for zone, id in first do
		t.eq(ShopBook.InZone(zone), id)
		t.eq(ShopBook.SmallIn(zone)[1], id)
	end
	for id, zone in later do
		t.check(table.find(ShopBook.SmallIn(zone), id) == #ShopBook.SmallIn(zone), id .. ": a última da zona dela")
	end
	t.eq(ShopBook.InZone(7), nil)
	t.eq(ShopBook.ItemModel("Padaria", "PaoFrances"), "PaoFrances")
	t.eq(ShopBook.ItemModel("Pastelaria", "Coxinha"), "ItemCoxinha")
	t.eq(ShopBook.ItemModel(nil, "Coxinha"), "ItemCoxinha")
	local open = ShopBook.Ids()
	t.eq(#open, 5 + #ids, "as cinco grandes abertas e as lojinhas")
	t.eq(table.find(open, "Banco"), nil, "loja desligada fica fora")

	-- o estoque: a grande 3, a lojinha 2, na mesma rodada; devolver nunca passa do cheio de cada uma
	local per = {}
	for _, id in open do
		per[id] = ShopBook.PerRound(id)
	end
	local s = StockRules.New(4, 3, open, per)
	t.eq(StockRules.Left(s, "Padaria"), 2)
	t.eq(StockRules.Left(s, "Pastelaria"), 3)
	t.check(StockRules.Take(s, "Padaria", false))
	t.check(StockRules.Take(s, "Padaria", false))
	t.eq(StockRules.Take(s, "Padaria", false), false, "o terceiro roubo é recusado")
	t.eq(StockRules.Left(s, "Pastelaria"), 3, "a loja grande não muda")
	for _ = 1, 4 do
		StockRules.Put(s, "Padaria", false)
		StockRules.Put(s, "Pastelaria", false)
	end
	t.eq(StockRules.Left(s, "Padaria"), 2)
	t.eq(StockRules.Left(s, "Pastelaria"), 3)
	StockRules.Take(s, "Padaria", false)
	local n, turned = StockRules.Roll(s, 5 * 300, 300, 3, open, per)
	t.check(turned)
	t.eq(StockRules.Left(n, "Padaria"), 2, "a rodada nova enche a lojinha com 2")
	t.eq(StockRules.Left(n, "Pastelaria"), 3)

	-- os itens: três por lojinha, um de cada raridade, sem Lendário (nem sorteado, nem anunciado)
	for _, id in ids do
		local names = {}
		for _, spot in spotsOf(SmallSpots, id) do
			table.insert(names, spot.Rarity)
		end
		t.eq(table.concat(names, " "), "Comum Raro Epico", id)
	end
	t.eq(#SmallSpots, 3 * #ids)
	local all = table.clone(LootSpots)
	table.move(SmallSpots, 1, #SmallSpots, #all + 1, all)
	for index = 1, 40 do
		local state, before = LootRules.New(index, all), LootRules.New(index, LootSpots)
		for _, id in ids do
			t.eq(state.Legendary[id], nil, id .. " não sorteia Lendário")
			t.check(LootRules.CanTake(state, id, 1) and LootRules.CanTake(state, id, 2) and LootRules.CanTake(state, id, 3))
		end
		for _, shop in bigOf do
			t.eq(state.Legendary[shop], before.Legendary[shop], "o sorteio das lojas grandes não muda")
		end
	end
	local state = LootRules.New(3, all)
	t.check(LootRules.Take(state, "Arcade", 3))
	t.eq(LootRules.Take(state, "Arcade", 3), false, "um por rodada")
	t.check(LootRules.Restore(state, "Arcade", 3, 3), "a polícia devolve")
	t.eq(LootRules.Value(Config.SmallShops.Arcade.Money, "Epico"), 17600)

	-- o celular: todos os golpes em ordem de prêmio (as duas lojinhas da zona pagam igual: primeiro a mais perto da praça); a lista de antes e a sugestão
	-- continuam só com os golpes de antes
	local list, names = HeistBook.All(), {}
	for i, h in list do
		names[i] = h.Id
		local last = list[i - 1]
		t.check(i == 1 or h.Money > last.Money or (h.Money == last.Money and h.At.X > last.At.X), "do que paga menos ao que paga mais: " .. h.Id)
		t.eq(h.Folder, ShopBook.Folder(h.Id))
		t.eq(h.Small == true, Config.SmallShops[h.Id] ~= nil)
	end
	local want = "Padaria PetShop Pastelaria Sorveteria Surf Quiosque Brinquedos Fosseis MuseuSol Posto Arcade Tenis Eletronicos Relojoaria Antiquario Joalheria Cambio Cofrao"
	t.eq(table.concat(names, " "), want)
	t.eq(#HeistBook.List(), 7, "as cinco lojas grandes, o Museu e o Banco")
	-- cada golpe tem o seu desenho, e o desenho existe no Roblox; o das lojas de 27/12 (loja_<nome>) ainda espera o envio: até lá, o de loja
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local seen = {}
	for _, heist in list do
		t.check((AssetIds[heist.Icon] or "") ~= "", heist.Icon)
		if later[heist.Id] and AssetIds["loja_" .. string.lower(heist.Id)] == "" then
			t.eq(heist.Icon, "loja", heist.Id .. ": sem o desenho dela, o de loja")
		else
			t.eq(seen[heist.Icon], nil)
			seen[heist.Icon] = true
		end
	end
	local arcade = HeistBook.Find("Arcade")
	t.eq(arcade.Money, 4400)
	t.eq(arcade.Danger, 4)
	t.eq(arcade.Big, false)
	t.eq((HeistBook.State(arcade, { Now = 100, Stock = 0, Closed = true, RoundEndsAt = 250 })), "closed")
	t.eq((HeistBook.State(arcade, { Now = 100, Stock = 1, RoundEndsAt = 250 })), "open")
	local pick = HeistBook.Pick({ PeDeCabra = 1 }, function()
		return true
	end)
	t.eq(pick.Id, "Eletronicos", "a sugestão continua sendo a loja grande")
	for _, id in ids do
		local h = HeistBook.Find(id)
		t.eq(h.At.X, Config.Map.AvenueStartX + Config.SmallShops[id].Start)
		t.eq(h.At.Z, Config.SmallShops[id].Side * SS.RegisterZ, id .. ": o caixa")
	end

	-- a rota: entra e sai pela porta da lojinha; de fora dela, ninguém é mandado para a porta errada
	t.eq(#RouteRules.Doors(), 7)
	local doors = RouteRules.AllDoors()
	t.eq(#doors, 7 + #ids)
	local lane = Config.Route.Lane
	for _, id in ids do
		local at = HeistBook.Find(id).At
		local path = RouteRules.Path({ X = 60, Z = 0 }, at, doors)
		local before = path[#path - 1]
		t.eq(before.X, at.X, id .. ": chega pela porta")
		t.eq(before.Z, math.sign(at.Z) * lane)
		-- encostado na parede do lado, dentro da loja: sai pela porta
		local out = RouteRules.Path({ X = at.X + 14, Z = at.Z }, { X = 60, Z = 0 }, doors)
		t.eq(out[2].X, at.X, id .. ": sai pela porta")
	end
	t.eq(RouteRules.Path({ X = 695, Z = -56 }, { X = 100, Z = 0 }, doors)[2].X, 680, "o Museu continua saindo pela porta dele")
	t.eq(RouteRules.Path({ X = 210, Z = 71 }, HeistBook.Find("Quiosque").At, doors)[2].X, 195)
	-- quem está atrás do prédio, a 30 studs da porta da lojinha, não está dentro dela
	local far = HeistBook.Find("Brinquedos").At
	t.eq(RouteRules.Path({ X = far.X - 30, Z = -56 }, { X = 60, Z = 0 }, doors)[2].X, far.X - 30)

	-- os nomes na tela, nas duas línguas
	for _, id in ids do
		for _, lang in { "pt", "en" } do
			t.check(type(Strings[lang]["SHOP_" .. id]) == "string", lang .. " SHOP_" .. id)
			t.check(type(Strings[lang]["SIGN_" .. id]) == "string", lang .. " SIGN_" .. id)
		end
	end
	for _, spot in SmallSpots do
		t.check(Strings.pt["ITEM_" .. spot.Item] ~= nil and Strings.en["ITEM_" .. spot.Item] ~= nil, "ITEM_" .. spot.Item)
	end
end
