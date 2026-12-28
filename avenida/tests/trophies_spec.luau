-- A estante de troféus: as contas (Shared/TrophyRules), o servidor (Game/Trophies, com perfil de mentira) e onde ela entra no jogo.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/TrophyRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Big = t.require("ReplicatedStorage/Shared/LootSpots")
	local Small = t.require("ReplicatedStorage/Shared/SmallLootSpots")
	local C = Config.Trophies

	-- a lista ---------------------------------------------------------------------------------------------------------
	t.eq(#R.List, #Big + #Small, "todos os itens das vitrines, das lojas e das lojinhas")
	local OLD = 41 -- os que já estavam na folha de desenhos (toy_trofeus): a ordem deles nunca muda
	local LATER = { "PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio" } -- as lojas de 27/12, na ordem em que entram
	t.eq(#R.List, OLD + 3 * #LATER, "os 41 de sempre e três de cada loja nova")
	local five = #C.Tops
	t.eq(five, 5, "cinco prateleiras; a do Centro Financeiro são as moedas do lado")
	local hash = {}
	for i = 1, OLD do
		hash[i] = R.List[i].Item
	end
	t.eq(
		table.concat(hash, " "),
		"Coxinha PastelQueijo PastelGigante CaldoCana TachoOuro PaoFrances BoloMorango SonhoOuro Coco Chinelo Prancha BoiaFlamingo CocoDourado Picole MilkShake SorveteDiamante Galao Pneu PneuCromado MotorTurbo GalaoDourado Piao RoboCorda UrsoGigante Fone Celular Videogame NotebookGamer RoboOuro FichasArcade CartuchoRaro PeluciaGarra AnelPrata ColarPerolas RelogioOuro Cetro Coroa DiamanteGigante Despertador RelogioCuco RelogioBolso",
		"os quadros da imagem continuam certos"
	)
	local seen, models = {}, {}
	for i, trophy in R.List do
		t.eq(trophy.Index, i, "em ordem")
		t.check(not seen[trophy.Item], "nenhum nome repetido: " .. trophy.Item)
		seen[trophy.Item] = true
		models[trophy.Model] = true
		if i <= OLD then
			t.check(Config.Models[trophy.Model] ~= nil, "o modelo já existe: " .. trophy.Model)
			t.eq(trophy.Icon, nil, trophy.Item .. ": um quadro da folha")
		else
			local ids = t.require("ReplicatedStorage/Shared/AssetIds")
			t.check(table.find(LATER, trophy.ShopId) ~= nil and table.find(C.Later, trophy.ShopId) ~= nil, trophy.Item .. ": só as lojas novas entram depois")
			t.check(trophy.Icon ~= nil and ids[trophy.Icon :: string] ~= nil, trophy.Item .. ": o desenho dela, " .. tostring(trophy.Icon))
		end
		if i > 1 and i ~= OLD + 1 then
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
		t.check(#shelf >= 3 and #shelf <= 12, "zona " .. zone .. ": cabem 12, tem " .. #shelf)
		for i, a in shelf do
			local x, z, back, foot = R.Spot(a)
			for j = i + 1, #shelf do
				local bx, bz, _, high = R.Spot(shelf[j])
				t.check(math.abs(x - bx) >= C.Mini[1] or math.abs(z - bz) >= C.Mini[3] or math.abs(foot - high) >= C.Mini[2] + C.Side.Coin[2] * 2, a.Item .. " não bate em " .. shelf[j].Item)
			end
			if zone > five then -- do lado da estante, cada um na sua moeda, sem encostar no pé nem na parede do vão
				t.check(math.abs(x) - C.Side.Coin[1] / 2 >= C.Body[2] - 0.1 and math.abs(x) + C.Side.Coin[1] / 2 <= 4.85, a.Item .. ": do lado, dentro do vão da estante")
				continue
			end
			t.check(math.abs(x) + C.Mini[1] / 2 <= 3.26, a.Item .. " dentro da prateleira")
			t.eq(z, if back then C.Back else C.Front, "na fila dele")
			t.eq(foot, C.Tops[zone] + (if back then C.Step else 0), a.Item .. ": em cima do tampo, ou do degrau")
			if back then
				t.check(math.abs(x) <= 2.75 - C.Mini[1] / 4, a.Item .. ": o pé dele cabe no degrau")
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
	t.eq(#text, #R.List + R.Zones, "um algarismo por troféu e um por zona")
	t.eq(string.sub(text, 1, 1), "3", "a coxinha arco-íris")
	local back = R.Decode(text)
	t.eq(back.Coxinha, 3, "volta igual")
	t.eq(back.Coco, 2, "volta igual")
	t.eq(back.PastelQueijo, nil, "o que falta não volta")
	t.eq(R.Count(back), 4, "volta com os quatro")
	t.eq(R.Encode(nil), string.rep("0", #R.List + R.Zones), "save sem a estante: vazia")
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
	-- o prêmio pede as peças de antes: as das lojas novas são só da coleção. A zona que só tem loja nova pede todas
	for zone = 1, R.Zones do
		local old = {}
		for _, trophy in R.Zone(zone) do
			if trophy.Index <= OLD then
				table.insert(old, trophy.Item)
			end
		end
		local want = {}
		for _, trophy in R.Asked(zone) do
			table.insert(want, trophy.Item)
		end
		t.eq(#want, if #old > 0 then #old else #R.Zone(zone), "zona " .. zone .. ": quantas o prêmio pede")
		t.check(#old == 0 or table.concat(want, " ") == table.concat(old, " "), "zona " .. zone .. ": as de antes")
		t.eq(R.Left({}, zone), #want, "zona " .. zone .. ": sem nada, faltam todas")
	end
	t.eq(R.Left(full, 2), 0, "a Praia, nenhuma")
	t.eq(R.Left(full, 77), 0, "zona que não existe não pede nada")

	-- quem já tinha completado antes das lojas novas: continua fechada (o enfeite e a estante de ouro), com as peças novas por achar
	local mine, paid = {}, {}
	for i = 1, OLD do
		mine[R.List[i].Item] = 1
		paid[tostring(R.List[i].Zone)] = true
	end
	for zone = 1, five do
		t.eq(R.Closed(mine, paid, zone), true, "zona " .. zone .. ": já tinha ganhado o prêmio")
		t.eq(R.Closed(mine, {}, zone), R.Done(mine, zone), "zona " .. zone .. ": sem o prêmio, só completando")
	end
	t.eq(R.Closed(mine, paid), true, "a estante de ouro não some")
	-- e a plaquinha dela diz a mesma coisa que os enfeites
	t.eq(R.Sign(R.Encode(mine, paid), true), "SHELF_COUNT_ALL", "a plaquinha da estante de ouro continua completa")
	t.eq(R.Sign(R.Encode(mine, paid)), "SHELF_COUNT_ALL", "também para a visita")
	local key, count = R.Sign(R.Encode(mine), true)
	t.eq(key .. " " .. count.n .. "/" .. count.all, "SHELF_COUNT_MINE " .. OLD .. "/" .. #R.List, "sem nenhum prêmio pago, ela conta quantos faltam")
	t.eq(R.Sign(R.Encode(mine)), "SHELF_COUNT", "e fala com a visita do jeito dela")
	local whole = {}
	for _, trophy in R.List do
		whole[trophy.Item] = 1
	end
	t.eq(R.Sign(R.Encode(whole), true), "SHELF_COUNT_ALL", "com tudo, completa")
	t.eq(R.Sign(nil), "SHELF_COUNT", "sem texto, vazia")
	t.eq(R.Closed({}, {}, 1), false, "vazia: aberta")
	t.eq(R.Closed(nil, nil), false, "save sem a estante: aberta")
	paid["3"] = nil
	mine.Pneu = nil
	t.eq(R.Closed(mine, paid), false, "faltando uma, ainda não é de ouro")
	-- a tela sabe pelo mesmo texto
	local line = R.Encode(mine, paid)
	t.eq(R.Paid(line)["1"], true, "o texto leva as zonas pagas")
	t.eq(R.Paid(line)["3"], nil, "e só elas")
	t.eq(R.Closed(R.Decode(line), R.Paid(line), 2), true, "a tela chega na mesma conta")
	t.eq(next(R.Paid(nil)), nil, "sem texto, nenhuma")
	t.eq(next(R.Paid(R.Encode(mine))), nil, "sem as pagas, nenhuma")

	-- os que mais valem: os três dos pedestais do salão
	local Loot = t.require("ReplicatedStorage/Shared/LootRules")
	local function top(items, n)
		local out = {}
		for i, best in R.Top(items, n) do
			out[i] = best.Trophy.Item .. best.Finish
		end
		return table.concat(out, " ")
	end
	t.eq(R.Worth(R.Of("Coxinha")), Loot.Value(Config.Shops.Pastelaria.Money, R.Of("Coxinha").Rarity), "vale o que pagou na entrega")
	t.eq(R.Worth(R.Of("Coxinha"), 2), math.floor(R.Worth(R.Of("Coxinha")) * 2.5), "dourada: 2,5 vezes")
	t.eq(R.Worth(R.Of("Coxinha"), 3), R.Worth(R.Of("Coxinha")) * 6, "arco-íris: 6 vezes")
	for _, trophy in R.List do
		t.check(R.Worth(trophy, 3) >= R.Worth(trophy, 2) and R.Worth(trophy, 2) > R.Worth(trophy, 1), trophy.Item .. ": arco-íris acima do ouro, ouro acima do normal")
		t.check(R.Worth(trophy, 3) <= 36 * Config[if Config.Shops[trophy.ShopId] then "Shops" else "SmallShops"][trophy.ShopId].Money, trophy.Item .. ": com o mesmo teto dos dourados")
	end
	t.eq(top(R.Encode({}), 3), "", "estante vazia: nenhum")
	t.eq(top(nil, 3), "", "sem texto: nenhum")
	t.eq(top({ Coxinha = 1 }, 3), "Coxinha1", "tem um só: um")
	local all = {}
	for _, trophy in R.List do
		all[trophy.Item] = 1
	end
	local three = R.Top(R.Encode(all), 3)
	t.eq(#three, 3, "três")
	t.check(three[1].Worth >= three[2].Worth and three[2].Worth >= three[3].Worth, "do mais caro para o mais barato")
	for _, trophy in R.List do
		t.check(R.Worth(trophy) <= three[1].Worth, "nenhum vale mais que o primeiro")
	end
	t.check(three[1].Trophy.Rarity == "Lendario" or three[1].Trophy.ShopId == "Cambio", "o do meio é o Lendário da última zona")
	t.eq(top(all, 3), top(R.Encode(all), 3), "o texto e a tabela dão o mesmo")
	local cheap = R.Zone(1)[1].Item
	t.eq(top({ [cheap] = 3, [R.Zone(1)[2].Item] = 1 }, 1), cheap .. "3", "a mesma loja: o arco-íris passa na frente")

	-- onde ela fica
	local Layout = t.require("ReplicatedStorage/Shared/HomeLayout")
	t.eq(table.concat({ R.At() }, " "), table.concat({ Layout.Shelf.X, Layout.Up, Layout.DoorZ + Layout.Shelf.Z, Layout.Shelf.Yaw }, " "), "na casa por dentro: a parede do salão")
	Config.Home.On = false
	t.eq(table.concat({ R.At() }, " "), table.concat({ C.At[1], 0, C.At[2], 0 }, " "), "com ela desligada: ao lado da porta")
	Config.Home.On = true

	-- quanto paga: até uma viagem da zona -------------------------------------------------------------------------------
	t.eq(#C.Prize, 6, "um prêmio por zona")
	t.eq(C.Prize[6], Config.BigHeists.Cofrao.Register, "a do Centro Financeiro segue a escada: o caixa do golpe grande da zona")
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
	t.eq(news.all, #R.Zone(1), "de quantos")
	t.eq(news.total, 1, "e no total")
	t.eq(news.prize, 0, "sem prêmio ainda")
	t.eq(news.better, false, "é novo")
	t.eq(#done, 1, "avisou o resto do jogo")
	t.eq(system.OnDelivered("a", "Coxinha"), nil, "repetido: nada")
	t.eq(system.OnDelivered("a", "Malote"), nil, "malote: nada")
	t.eq(#done, 1, "e não refaz nada à toa")
	t.eq(system.OnDelivered("a", "Coxinha", "Ouro").better, true, "a versão dourada")
	t.eq(profiles.a.Data.Wallet, 100, "nada disso paga")
	-- a oitava peça de antes paga, com as da loja nova ainda por achar: quem estava a uma do prêmio continua a uma
	local eight = R.Asked(1)
	t.eq(#eight, 8, "o Bairro pede oito, como sempre pediu")
	for i, trophy in eight do
		if i > 1 then
			t.eq(profiles.a.Data.Trophies.Paid["1"], nil, "ainda não")
			news = system.OnDelivered("a", trophy.Item)
			t.eq(news.done, i == #eight, trophy.Item .. ": só a última fecha")
		end
	end
	t.eq(news.prize, C.Prize[1], "com o prêmio")
	t.eq(profiles.a.Data.Wallet, 100 + C.Prize[1], "que caiu na carteira")
	t.eq(profiles.a.Data.Trophies.Paid["1"], true, "marcado no save: a versão de antes também não paga de novo")
	t.eq(R.Closed(profiles.a.Data.Trophies.Items, profiles.a.Data.Trophies.Paid, 1), true, "e a prateleira fica com o enfeite")
	for _, trophy in R.Zone(1) do
		if trophy.Index > OLD then
			news = system.OnDelivered("a", trophy.Item)
			t.eq(news.prize .. " " .. tostring(news.done), "0 false", trophy.Item .. ": entra na estante sem pagar de novo")
		end
	end
	t.eq(R.Done(profiles.a.Data.Trophies.Items, 1), true, "e a prateleira ficou cheia")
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
	local gold = 0
	for _, one in done do
		gold += if one.full then 1 else 0
	end
	t.eq(gold, 1, "a estante virou de ouro uma vez")
	t.eq(profiles.a.Data.Wallet, before + sum, "as outras zonas pagaram uma vez cada")
	local want = {}
	for i, trophy in R.List do
		want[i] = if trophy.Zone == 1 then "3" else "1"
	end
	t.eq(system.State("a"), table.concat(want) .. string.rep("1", R.Zones), "o texto do State: os troféus e as zonas pagas")
	-- quem fechou o Bairro antes da loja nova: a peça nova entra na estante e não paga outra vez
	profiles.old = new()
	for i = 1, OLD do
		if R.List[i].Zone == 1 then
			profiles.old.Data.Trophies.Items[R.List[i].Item] = 1
		end
	end
	profiles.old.Data.Trophies.Paid["1"] = true
	for _, trophy in R.Zone(1) do
		local extra = system.OnDelivered("old", trophy.Item)
		t.eq(extra ~= nil, trophy.Index > OLD, trophy.Item .. ": só a que faltava")
		t.eq(extra and extra.done or false, false, "sem festa de prateleira nova")
	end
	t.eq(profiles.old.Data.Wallet, 100, "e sem prêmio repetido")
	-- quem tinha as oito sem a marca do prêmio (o jogo voltou de versão no meio): a próxima peça da zona paga
	profiles.back = new()
	for _, trophy in eight do
		profiles.back.Data.Trophies.Items[trophy.Item] = 1
	end
	t.eq(system.OnDelivered("back", eight[1].Item, "Ouro").prize, C.Prize[1], "o prêmio que ficou para trás cai na entrega seguinte")
	t.eq(profiles.back.Data.Wallet, 100 + C.Prize[1], "uma vez")
	-- um erro no depois não tira o troféu nem o prêmio
	profiles.b = new()
	fail = true
	t.eq(system.OnDelivered("b", "Coco").total, 1, "com o depois quebrado, o troféu fica")
	t.eq(warned, 1, "e o servidor avisa")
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
	t.check(string.find(plots, "data.Trophies and data.Trophies.Paid", 1, true) ~= nil, "com as zonas já pagas")
	t.check(string.find(plots, '"Alarm", "Trophies" }', 1, true) ~= nil, "e o terreno vazio não fica com a estante de quem saiu")
	local base = t.readFile("avenida/src/ServerScriptService/Game/PlotBuilder.luau")
	t.check(string.find(base, "TrophyRules.Done", 1, true) == nil and string.find(base, "TrophyRules.Closed(items, paid", 1, true) ~= nil, "o enfeite da base segue o prêmio já pago")
	local bonus = t.readFile("avenida/src/ServerScriptService/Game/Trophies.luau")
	t.check(string.find(bonus, "Bonus.Pay", 1, true) == nil, "o prêmio fica fora do bônus de dinheiro")
end
