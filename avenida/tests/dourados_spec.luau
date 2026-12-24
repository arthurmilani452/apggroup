-- Itens dourados e arco-íris (Config.Loot.Shine): o sorteio, o preço, o teto e o ganho médio (nunca acima de 15%), os nomes e a cor
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local LR = t.require("ReplicatedStorage/Shared/LootRules")
	local SR = t.require("ReplicatedStorage/Shared/ShineRules")
	local Book = t.require("ReplicatedStorage/Shared/ShopBook")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Spots = table.clone(t.require("ReplicatedStorage/Shared/LootSpots"))
	local Small = t.require("ReplicatedStorage/Shared/SmallLootSpots")
	table.move(Small, 1, #Small, #Spots + 1, Spots)
	local S = Config.Loot.Shine

	-- o que é um acabamento
	t.eq(SR.Of("Ouro"), "Ouro")
	t.eq(SR.Of("ArcoIris"), "ArcoIris")
	for _, other in { "Prata", "", 1, true, {} } :: { any } do
		t.eq(SR.Of(other), nil, "só os dois valem")
	end
	t.eq(SR.Of(nil), nil)

	-- o preço: 2,5 e 6 vezes, com o teto; sem acabamento, o de sempre
	t.eq(LR.Value(60, "Comum"), 30)
	t.eq(LR.Value(60, "Comum", "Ouro"), 75)
	t.eq(LR.Value(60, "Comum", "ArcoIris"), 180)
	t.eq(LR.Value(1500, "Epico", "Ouro"), 15000)
	t.eq(LR.Value(1500, "Epico", "ArcoIris"), 36000)
	t.eq(LR.Value(40000, "Lendario", "Ouro"), 40000 * 30)
	t.eq(LR.Value(40000, "Lendario", "ArcoIris"), 40000 * S.Cap, "o teto segura o Lendário arco-íris")
	t.eq(LR.Value(60, "Raro", "Prata" :: any), 90, "acabamento que não existe não muda o preço")
	for rarity, times in Config.Loot.Value do
		for _, shine in { "Ouro", "ArcoIris" } do
			t.check(LR.Value(10000, rarity, shine) > LR.Value(10000, rarity), rarity .. " " .. shine .. " vale mais que o de sempre")
			t.check(LR.Value(10000, rarity, shine) <= 10000 * math.max(S.Cap, times), "e nunca passa do teto")
		end
	end

	-- o sorteio: o mesmo para a mesma rodada, loja, lugar e servidor; outro servidor, outra sorte
	local count = { Ouro = 0, ArcoIris = 0 }
	local differ, total = 0, 0
	for index = 1, 4000 do
		for slot = 1, 5 do
			local a, b = SR.Roll(index, "Pastelaria", slot, 77), SR.Roll(index, "Pastelaria", slot, 78)
			total += 1
			if a then
				count[a] += 1
				t.eq(SR.Roll(index, "Pastelaria", slot, 77), a, "Roll determinístico")
			end
			if a ~= b then
				differ += 1
			end
		end
	end
	t.check(math.abs(count.Ouro / total - S.Ouro.Chance) < 0.008, "ouro perto de 1 em 20: " .. count.Ouro / total)
	t.check(math.abs(count.ArcoIris / total - S.ArcoIris.Chance) < 0.003, "arco-íris perto de 1 em 150: " .. count.ArcoIris / total)
	t.check(differ > total * 0.06, "a semente do servidor muda o sorteio")

	-- a rodada: sem semente não há sorteio; o Lendário que não saiu nunca brilha; a polícia devolveu, ele volta como era
	local plain = LR.New(9, Spots)
	t.eq(next(plain.Shine), nil, "sem a semente do servidor, tudo comum")
	local shiny, checked, restored = 0, 0, false
	for index = 1, 600 do
		local state = LR.New(index, Spots, 12345)
		for _, spot in Spots do
			local shine = LR.Shine(state, spot.ShopId, spot.Slot)
			checked += 1
			if shine then
				shiny += 1
				t.check(LR.IsLive(state, spot.ShopId, spot.Slot), "brilha só o que está na vitrine")
				if not restored then
					t.check(LR.Take(state, spot.ShopId, spot.Slot))
					t.check(LR.Restore(state, spot.ShopId, spot.Slot, index), "devolvido na mesma rodada")
					t.eq(LR.Shine(state, spot.ShopId, spot.Slot), shine, "devolvido, continua dourado")
					restored = true
				end
			end
		end
	end
	t.check(restored and shiny > 0 and shiny < checked * 0.08)
	t.eq(LR.Shine(plain, "Nenhuma", 1), nil)

	-- o ganho: a média das vitrines e a de quem só leva o melhor da zona dele, no máximo 15% a mais
	local rounds = 12000
	for zone = 1, 5 do
		local shops: { [string]: number } = {}
		for id, def in Config.Shops do
			if def.Zone == zone and def.Enabled then
				shops[id] = def.Money
			end
		end
		local small = Book.InZone(zone)
		if small then
			shops[small] = Book.Find(small).Money
		end
		local here = {}
		for _, spot in Spots do
			if shops[spot.ShopId] then
				table.insert(here, spot)
			end
		end
		t.check(#here >= 8, "zona " .. zone .. " tem vitrines")
		local before, after = 0, 0
		local pick = { [2] = { 0, 0 }, [4] = { 0, 0 }, [8] = { 0, 0 } }
		for index = 1, rounds do
			local state = LR.New(index, here, 4242)
			local a, b = {}, {}
			for id, money in shops do
				for _ = 1, Book.PerRound(id) do -- os caixas entram na escolha
					table.insert(a, money)
					table.insert(b, money)
				end
			end
			for _, spot in here do
				if LR.IsLive(state, spot.ShopId, spot.Slot) then
					local old = LR.Value(shops[spot.ShopId], spot.Rarity)
					local new = LR.Value(shops[spot.ShopId], spot.Rarity, LR.Shine(state, spot.ShopId, spot.Slot))
					before += old
					after += new
					table.insert(a, old)
					table.insert(b, new)
				end
			end
			table.sort(a, function(x, y)
				return x > y
			end)
			table.sort(b, function(x, y)
				return x > y
			end)
			for trips, sums in pick do
				for i = 1, math.min(trips, #a) do
					sums[1] += a[i]
					sums[2] += b[i]
				end
			end
		end
		local mean = after / before - 1
		t.check(mean > 0.04 and mean <= 0.15, string.format("zona %d: as vitrines rendem %.1f%% a mais", zone, mean * 100))
		for trips, sums in pick do
			local gain = sums[2] / sums[1] - 1
			t.check(gain <= 0.15, string.format("zona %d, só as %d melhores viagens: %.1f%% a mais", zone, trips, gain * 100))
		end
	end

	-- os nomes, nas duas línguas
	for _, lang in { "pt", "en" } do
		local function T(key: string, args: any): string
			local text = Strings[lang][key]
			t.check(text ~= nil, lang .. " sem " .. key)
			return (string.gsub(text, "{(%w+)}", function(name)
				return args[name]
			end))
		end
		for _, spot in Spots do
			local plainName = SR.Name(T, spot.Item, nil)
			t.eq(plainName, Strings[lang]["ITEM_" .. spot.Item])
			for _, shine in { "Ouro", "ArcoIris" } do
				local name = SR.Name(T, spot.Item, shine)
				t.check(#name > 4 and name ~= plainName and not string.find(name, "[{}]"), lang .. ": " .. name)
				t.check(not string.find(string.lower(name), "ouro de ouro") and not string.find(string.lower(name), "prata de ouro"), name)
			end
		end
		for _, key in { "LOOT_RAINBOW", "SHINE_TODAY", "SHINE_GONE", "SHINE_JOKE_1", "SHINE_JOKE_2", "SHINE_JOKE_3" } do
			t.check(#Strings[lang][key] > 0, lang .. " " .. key)
		end
	end
	local pt = function(key: string, args: any)
		return (string.gsub(Strings.pt[key], "{(%w+)}", args or {}))
	end
	t.eq(SR.Name(pt, "Coxinha", "Ouro"), "Coxinha de ouro")
	t.eq(SR.Name(pt, "RoboOuro", "Ouro"), "Robô de ouro maciço")
	t.eq(SR.Name(pt, "AnelPrata", "Ouro"), "Anel de ouro")
	t.eq(SR.Name(pt, "Picole", "ArcoIris"), "Picolé arco-íris")

	-- as cores: o ouro fica mais claro onde a peça era mais clara, e o arco-íris roda sem sair do lugar
	local last = -1
	for i = 0, 10 do
		local r, g, b = SR.Gold(i / 10)
		local light = SR.Light(r, g, b)
		t.check(light >= last - 1e-6, "o claro e o escuro da peça continuam")
		t.check(r >= g and g >= b and r <= 1 and b >= 0, "é ouro: mais vermelho que verde, mais verde que azul")
		last = light
	end
	for i = 0, 40 do
		local hue, sat, value = SR.Rainbow(i / 40, 0.5, i * 3.7)
		t.check(hue >= 0 and hue < 1 and sat > 0.4 and sat <= 1 and value > 0.5 and value <= 1, "cor viva")
		local r, g, b = SR.Glow("ArcoIris", i * 0.9)
		t.check(math.max(r, g, b) > 0.99 and math.min(r, g, b) >= 0, "a luz do arco-íris é forte")
	end
	t.check((SR.Rainbow(0, 0.5, 0)) ~= (SR.Rainbow(1, 0.5, 0)), "embaixo e em cima têm cores diferentes")
	t.eq((SR.Rainbow(0.3, 0.5, 5, 0)), (SR.Rainbow(0.3, 0.5, 50, 0)), "sem giro, parado")

	-- a rua: todo estabelecimento com vitrine tem o lugar do boneco e o do cavalete, do lado dele da avenida
	local W = S.Street
	for _, id in Book.Ids() do
		local spot = W.Spots[id]
		t.check(spot ~= nil, id .. " sem lugar na rua")
		if spot then
			local side = if spot.Roof[3] > 0 then 1 else -1
			t.check(spot.Roof[2] > 12 and math.abs(spot.Roof[3]) >= 30, id .. ": em cima da loja")
			t.check(side * spot.Board[2] > Config.Map.AvenueWidth / 2 and side * spot.Board[2] < 27, id .. ": na calçada")
			t.check(math.abs(spot.Board[1] - spot.Roof[1]) < 40, id .. ": perto da loja")
		end
	end
	t.check(W.Big[1] <= 16 and W.Big[2] < W.Big[1], "o boneco não passa do tamanho da fachada")
	t.check(W.Gone + 1 < Config.ShopStock.Round, "o cartaz sai antes da rodada seguinte")

	-- o fio de ponta a ponta: o servidor grava, a entrega leva, a tela mostra
	local loot = t.readFile("avenida/src/ServerScriptService/Game/Loot.luau")
	local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
	t.check(string.find(loot, "LootRules.New(index, SPOTS, SEED)", 1, true) ~= nil, "o servidor sorteia com a semente dele")
	t.check(string.find(loot, "Shine = shine", 1, true) ~= nil, "o malote leva o acabamento")
	t.check(string.find(carry, "payload.shine", 1, true) ~= nil, "a entrega leva o acabamento")
	local client = "avenida/src/StarterPlayer/StarterPlayerScripts/"
	t.check(string.find(t.readFile(client .. "DeliveryCard.luau"), "data.shine", 1, true) ~= nil, "o cartão mostra")
	t.check(string.find(t.readFile(client .. "RobStage.luau"), "ShineFX.Dress", 1, true) ~= nil, "a cena do roubo mostra")
	t.check(string.find(t.readFile(client .. "ClientMain.client.luau"), "ShineStreet = ShineStreet.Start", 1, true) ~= nil, "a rua mostra")
end
