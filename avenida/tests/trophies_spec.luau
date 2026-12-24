-- A estante de troféus: as contas (Shared/TrophyRules), o servidor (Game/Trophies, com perfil de mentira) e onde ela entra no jogo.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/TrophyRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Big = t.require("ReplicatedStorage/Shared/LootSpots")
	local Small = t.require("ReplicatedStorage/Shared/SmallLootSpots")
	local C = Config.Trophies

	-- a lista ---------------------------------------------------------------------------------------------------------
	t.eq(#R.List, #Big + #Small, "todos os itens das vitrines, das lojas e das lojinhas")
	t.eq(#R.List, 41, "são 41")
	t.eq(R.Zones, 5, "uma prateleira por zona")
	local seen, models = {}, {}
	for i, trophy in R.List do
		t.eq(trophy.Index, i, "em ordem")
		t.check(not seen[trophy.Item], "nenhum nome repetido: " .. trophy.Item)
		seen[trophy.Item] = true
		models[trophy.Model] = true
		t.check(Config.Models[trophy.Model] ~= nil, "o modelo já existe: " .. trophy.Model)
		if i > 1 then
			t.check(trophy.Zone >= R.List[i - 1].Zone, "zona por zona")
		end
	end
	t.eq(R.List[1].Item, "Coxinha", "começa na Pastelaria")
	t.eq(R.List[1].Model, "ItemCoxinha", "nas lojas grandes o modelo leva Item na frente")
	t.eq(R.Of("PaoFrances").Model, "PaoFrances", "nas lojinhas, não")
	t.eq(R.Of("Malote"), nil, "o que não é de vitrine não entra")
	t.eq(R.Of(nil), nil, "nada")
	t.eq(R.Of({}), nil, "tipo errado")

	-- os lugares: ninguém em cima de ninguém, e tudo dentro da prateleira
	for zone = 1, R.Zones do
		local shelf = R.Zone(zone)
		t.check(#shelf == 8 or #shelf == 9, "zona " .. zone .. ": cabem 9, tem " .. #shelf)
		for i, a in shelf do
			local x, z, back = R.Spot(a)
			t.check(math.abs(x) + C.Mini[1] / 2 <= 3.25, a.Item .. " dentro da prateleira")
			t.eq(z, if back then C.Back else C.Front, "na fila dele")
			for j = i + 1, #shelf do
				local bx, bz = R.Spot(shelf[j])
				t.check(math.abs(x - bx) >= C.Mini[1] or math.abs(z - bz) >= C.Mini[3], a.Item .. " não bate em " .. shelf[j].Item)
			end
			if a.Rarity == "Lendario" then
				t.check(back, "o Lendário fica no degrau: " .. a.Item)
			end
		end
	end
	for i = 2, #C.Tops do
		t.check(C.Tops[i] - C.Tops[i - 1] - 0.16 >= C.Step + C.Mini[2], "prateleira " .. (i - 1) .. ": a miniatura de trás cabe embaixo da de cima")
	end

	-- somar -----------------------------------------------------------------------------------------------------------
	local items = {}
	t.eq(R.Add(items, "Coxinha"), "novo", "a primeira")
	t.eq(R.Add(items, "Coxinha"), nil, "a segunda não conta")
	t.eq(items.Coxinha, 1, "normal")
	t.eq(R.Add(items, "Coxinha", "Ouro"), "melhor", "dourada: troca")
	t.eq(R.Add(items, "Coxinha", "Ouro"), nil, "dourada de novo: nada")
	t.eq(R.Add(items, "Coxinha", "ArcoIris"), "melhor", "arco-íris: troca")
	t.eq(R.Add(items, "Coxinha", "Ouro"), nil, "a dourada não tira a arco-íris")
	t.eq(R.Add(items, "Coxinha"), nil, "nem a normal")
	t.eq(items.Coxinha, 3, "fica a melhor")
	t.eq(R.Add(items, "Coco", "Ouro"), "novo", "já chega dourado")
	t.eq(R.Add(items, "Malote"), nil, "item que não existe")
	t.eq(R.Add(items, nil), nil, "nada")
	t.eq(R.Add(items, "Pneu", 77), "novo", "acabamento estranho vale o normal")
	t.eq(items.Pneu, 1, "normal")
	t.eq(R.Add(items, "Fone", "Plutonio"), "novo", "acabamento desconhecido vale o normal")
	t.eq(R.Count(items), 4, "quatro no total")
	t.eq(R.Count(items, 1), 1, "um na zona 1")

	-- o texto que a tela lê
	local text = R.Encode(items)
	t.eq(#text, 41, "um algarismo por troféu")
	t.eq(string.sub(text, 1, 1), "3", "a coxinha arco-íris")
	local back = R.Decode(text)
	t.eq(back.Coxinha, 3, "volta igual")
	t.eq(back.Coco, 2, "volta igual")
	t.eq(back.PastelQueijo, nil, "o que falta não volta")
	t.eq(R.Count(back), 4, "volta com os quatro")
	t.eq(R.Encode(nil), string.rep("0", 41), "save sem a estante: vazia")
	t.eq(R.Count(R.Decode(nil)), 0, "sem texto")
	t.eq(R.Count(R.Decode("9x-a")), 0, "texto estranho não inventa troféu")
	t.eq(R.Count({ Coxinha = "sim", Coco = -1, Pneu = 0 / 0, Fone = 9 }), 0, "save estranho não inventa troféu")

	-- completa
	local full = {}
	for i, trophy in R.Zone(2) do
		t.eq(R.Done(full, 2), false, "ainda falta")
		R.Add(full, trophy.Item)
	end
	t.eq(R.Done(full, 2), true, "a Praia fechou")
	t.eq(R.Done(full, 1), false, "o Bairro, não")
	t.eq(R.Done(full), false, "a estante, não")
	t.eq(R.Done(full, 77), false, "zona que não existe nunca fecha")

	-- quanto paga: até uma viagem da zona -------------------------------------------------------------------------------
	t.eq(#C.Prize, R.Zones, "um prêmio por zona")
	for _, shop in Config.Shops do
		if shop.Enabled then
			t.check(C.Prize[shop.Zone] <= shop.Money, "zona " .. shop.Zone .. ": no máximo o caixa da loja grande")
		end
	end

	-- o servidor --------------------------------------------------------------------------------------------------------
	local Trophies = t.require("ServerScriptService/Game/Trophies")
	local profiles, done, warned = {}, {}, 0
	local fail = false
	Trophies.Warn = function() warned += 1 end
	local system = Trophies.Make({
		Profile = function(player) return profiles[player] end,
		Done = function(_, news)
			table.insert(done, news)
			if fail then
				error("quebrou")
			end
		end,
	})
	local function new(extra)
		local profile = { CanSave = true, Final = false, Data = { Wallet = 100, Trophies = { Items = {}, Paid = {} } } }
		for k, v in extra or {} do
			(profile :: any)[k] = v
		end
		return profile
	end
	profiles.a = new()
	local news = system.OnDelivered("a", "Coxinha")
	t.eq(news.item, "Coxinha", "o recado diz o item")
	t.eq(news.zone, 1, "a zona")
	t.eq(news.have, 1, "quantos na zona")
	t.eq(news.all, 8, "de quantos")
	t.eq(news.total, 1, "e no total")
	t.eq(news.prize, 0, "sem prêmio ainda")
	t.eq(news.better, false, "é novo")
	t.eq(#done, 1, "avisou o resto do jogo")
	t.eq(system.OnDelivered("a", "Coxinha"), nil, "repetido: nada")
	t.eq(system.OnDelivered("a", "Malote"), nil, "malote: nada")
	t.eq(#done, 1, "e não refaz nada à toa")
	t.eq(system.OnDelivered("a", "Coxinha", "Ouro").better, true, "a versão dourada")
	t.eq(profiles.a.Data.Wallet, 100, "nada disso paga")
	for _, trophy in R.Zone(1) do
		news = system.OnDelivered("a", trophy.Item) or news
	end
	t.eq(news.done, true, "a prateleira do Bairro fechou")
	t.eq(news.prize, C.Prize[1], "com o prêmio")
	t.eq(profiles.a.Data.Wallet, 100 + C.Prize[1], "que caiu na carteira")
	t.eq(profiles.a.Data.Trophies.Paid["1"], true, "marcado no save")
	-- uma vez na vida: trocar por versões melhores não paga de novo
	for _, trophy in R.Zone(1) do
		local again = system.OnDelivered("a", trophy.Item, "ArcoIris")
		t.eq(again and again.prize, 0, "a arco-íris não paga a zona outra vez")
	end
	t.eq(profiles.a.Data.Wallet, 100 + C.Prize[1], "continua igual")
	-- a estante inteira
	local before, sum = profiles.a.Data.Wallet, 0
	for _, trophy in R.List do
		news = system.OnDelivered("a", trophy.Item) or news
	end
	for zone = 2, R.Zones do
		sum += C.Prize[zone]
	end
	t.eq(news.full, true, "tudo completo")
	t.eq(profiles.a.Data.Wallet, before + sum, "as outras quatro zonas pagaram uma vez cada")
	t.eq(system.State("a"), string.rep("3", 8) .. string.rep("1", 33), "o texto do State")
	-- um erro no depois não tira o troféu nem o prêmio
	profiles.b = new()
	fail = true
	t.eq(system.OnDelivered("b", "Coco").total, 1, "com o depois quebrado, o troféu fica")
	fail = false
	-- quem não salva
	profiles.c = new({ CanSave = false })
	t.eq(system.OnDelivered("c", "Coco"), nil, "só-leitura: não entra (sumiria)")
	profiles.d = new({ Final = true })
	t.eq(system.OnDelivered("d", "Coco"), nil, "saindo: não entra")
	t.eq(system.OnDelivered("z", "Coco"), nil, "sem perfil")
	t.eq(system.State("z"), nil, "sem perfil, sem texto")

	-- onde entra --------------------------------------------------------------------------------------------------------
	local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
	t.check(string.find(carry, "Registry.Trophies.OnDelivered(player, m.Item, m.Shine)", 1, true) ~= nil, "a entrega avisa a estante, com o acabamento")
	local data = t.readFile("avenida/src/ServerScriptService/Game/Data.luau")
	t.check(string.find(data, "Trophies = { Items = {}, Paid = {} }", 1, true) ~= nil, "o save começa vazio para todo mundo")
	local plots = t.readFile("avenida/src/ServerScriptService/Game/Plots.luau")
	t.check(string.find(plots, 'plot:SetAttribute("Trophies", TrophyRules.Encode(', 1, true) ~= nil, "os outros veem")
	t.check(string.find(plots, '"Alarm", "Trophies" }', 1, true) ~= nil, "e o terreno vazio não fica com a estante de quem saiu")
	local bonus = t.readFile("avenida/src/ServerScriptService/Game/Trophies.luau")
	t.check(string.find(bonus, "Bonus.Pay", 1, true) == nil, "o prêmio fica fora do bônus de dinheiro")
end
