-- O álbum de figurinhas: as contas (Shared/AlbumRules), o servidor (Game/Album, com perfil de mentira) e onde ele entra no jogo.
return function(t)
	local A = t.require("ReplicatedStorage/Shared/AlbumRules")
	local R = t.require("ReplicatedStorage/Shared/TrophyRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Big = t.require("ReplicatedStorage/Shared/LootSpots")
	local Small = t.require("ReplicatedStorage/Shared/SmallLootSpots")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local C = Config.Album

	-- as páginas: tiradas das vitrines, sem lista à mão -------------------------------------------------------------------
	local shops, count = {}, 0
	for _, spots in { Big, Small } do
		for _, spot in spots do
			if not shops[spot.ShopId] then
				shops[spot.ShopId] = {}
				count += 1
			end
			table.insert(shops[spot.ShopId], spot.Item)
		end
	end
	t.eq(#A.Pages, count, "uma página por loja com vitrine")
	local seen, zone = {}, 0
	for i, page in A.Pages do
		t.eq(page.Index, i, "em ordem")
		t.check(page.Zone >= zone, "zona por zona: " .. page.ShopId)
		t.check(page.Zone > zone or not page.Big, "a loja grande abre a zona: " .. page.ShopId)
		zone = page.Zone
		t.eq(page.Zone, ShopBook.Find(page.ShopId).Zone, "a zona da loja")
		t.eq(page.Big, Config.Shops[page.ShopId] ~= nil, "grande ou lojinha")
		t.eq(#page.Items, #shops[page.ShopId], page.ShopId .. ": todos os itens dela")
		for at, trophy in page.Items do
			t.eq(trophy.Item, shops[page.ShopId][at], page.ShopId .. ": na ordem da vitrine")
			t.check(not seen[trophy.Item], "nenhuma figurinha em duas páginas: " .. trophy.Item)
			seen[trophy.Item] = true
			t.eq(A.Of(trophy.Item), page, "a página de " .. trophy.Item)
		end
		t.eq(A.Page(page.ShopId), page, "acha pela loja")
	end
	for _, trophy in R.List do
		t.check(seen[trophy.Item], "nenhuma de fora: " .. trophy.Item)
	end
	t.eq(A.Of("Malote"), nil, "o que não é de vitrine não tem página")
	t.eq(A.Page("Banco"), nil, "loja sem vitrine, também não")
	t.eq(A.Page(nil), nil, "nada")

	-- loja nova vira página sozinha: duas lojinhas na mesma zona (com os lugares misturados) e uma zona que só tem lojinha
	local function one(index, z, shop, item)
		return { Index = index, Zone = z, Place = 1, ShopId = shop, Item = item, Rarity = "Comum", Model = item }
	end
	local made = A.Build({ one(1, 1, "Pastelaria", "a"), one(2, 1, "Padaria", "b"), one(3, 1, "PetShop", "c"), one(4, 1, "Padaria", "d"), one(5, 1, "PetShop", "e"), one(6, 6, "Cambio", "f") })
	local names = {}
	for i, page in made do
		names[i] = page.ShopId .. #page.Items .. (if page.Big then "G" else "")
	end
	t.eq(table.concat(names, " "), "Pastelaria1G Padaria2 PetShop2 Cambio1", "cada loja na página dela, na ordem em que aparece")
	t.check(Config.Decoders[A.Prize(made[4])] ~= nil, "a zona que ainda não tem prêmio no Config usa o último")
	-- a loja que chega depois entra no fim da lista dos troféus (o save é por lugar), mas a página dela fica na zona dela
	made = A.Build({ one(1, 1, "Pastelaria", "a"), one(2, 1, "Padaria", "b"), one(3, 2, "Quiosque", "c"), one(4, 6, "Cambio", "d"), one(5, 1, "PetShop", "e"), one(6, 1, "PetShop", "f") })
	names = {}
	for i, page in made do
		t.eq(page.Index, i, "o número acompanha")
		names[i] = page.ShopId .. #page.Items
	end
	t.eq(table.concat(names, " "), "Pastelaria1 Padaria1 PetShop2 Quiosque1 Cambio1", "por zona, venha a lista como vier")

	-- quanto falta numa página ----------------------------------------------------------------------------------------------
	local function look(page, items)
		local x = A.Look(page, items)
		return table.concat({ x.Have, x.All, x.Gold, tostring(x.Full), tostring(x.Golden), x.Percent }, " ")
	end
	local first = A.Page("Pastelaria")
	local all = #first.Items
	t.eq(look(first, {}), "0 " .. all .. " 0 false false 0", "vazia")
	local items = {}
	for i, trophy in first.Items do
		t.eq(A.Look(first, items).Full, false, "ainda falta")
		R.Add(items, trophy.Item)
	end
	t.eq(look(first, items), table.concat({ all, all, 0, "true", "false", C.Page.Big }, " "), "fechou: rende o dela")
	for i, trophy in first.Items do
		t.eq(A.Look(first, items).Golden, false, "falta dourar")
		R.Add(items, trophy.Item, if i % 2 == 0 then "Ouro" else "ArcoIris")
	end
	t.eq(look(first, items), table.concat({ all, all, all, "true", "true", C.Page.Big + C.Gold }, " "), "toda dourada (o arco-íris conta): rende mais")
	t.eq(look(first, nil), "0 " .. all .. " 0 false false 0", "sem save")
	t.eq(look(first, { Coxinha = "sim", PastelQueijo = -1, PastelGigante = 0 / 0, CaldoCana = 9 }), "0 " .. all .. " 0 false false 0", "save estranho não cola figurinha")
	t.eq(look(A.Page("Padaria"), items), "0 3 0 false false 0", "uma página não mexe na outra")

	-- o que o álbum paga ----------------------------------------------------------------------------------------------------
	-- os números saíram da simulação do caminho até a base completa: com 2% também nas lojinhas quem joga bem e escolhe as figurinhas encurtava 3% a 4%
	t.eq(C.Page.Big, 2, "página de loja grande: 2%")
	t.eq(C.Page.Small, 1, "de lojinha, que tem três figurinhas e nenhum Lendário: 1%")
	t.eq(C.Gold, 1, "toda dourada: mais 1%")
	t.eq(C.Cap, 25, "o teto")
	t.eq(A.Bonus({}), 0, "álbum vazio não paga")
	t.eq(A.Bonus(nil), 0, "sem save, também não")
	local full, sum = {}, 0
	for _, page in A.Pages do
		for i, trophy in page.Items do
			if i == #page.Items then
				t.eq(A.Bonus(full), math.min(C.Cap, sum), "só conta quando fecha: " .. page.ShopId)
			end
			R.Add(full, trophy.Item)
		end
		sum += if page.Big then C.Page.Big else C.Page.Small
		t.eq(A.Bonus(full), math.min(C.Cap, sum), "soma a " .. page.ShopId)
	end
	for _, trophy in R.List do
		R.Add(full, trophy.Item, "Ouro")
	end
	t.eq(A.Bonus(full), math.min(C.Cap, sum + #A.Pages * C.Gold), "tudo dourado: nunca passa do teto")
	t.check(A.Bonus(full) <= C.Cap, "o teto")

	t.eq(A.Extra(1000, {}), 0, "sem página, nada a mais")
	t.eq(A.Extra(1000, items), 1000 * (C.Page.Big + C.Gold) / 100, "a página dourada da Pastelaria")
	t.eq(A.Extra(33, items), 0, "menos de um dólar não aparece")
	t.eq(A.Extra(-500, items), 0, "nunca tira")
	t.eq(A.Extra(0 / 0, items), 0, "conta estranha não paga")
	t.eq(A.Extra("mil", items), 0, "tipo errado")
	t.eq(A.Extra(480000, full), math.floor(480000 * A.Bonus(full) / 100), "no diamante gigante, com o álbum cheio")

	-- o prêmio da página --------------------------------------------------------------------------------------------------
	local rank = { Comum = 1, Raro = 2, Epico = 3 }
	local lastBig, lastSmall = 0, 0
	for _, page in A.Pages do
		local prize = A.Prize(page)
		t.check(Config.Decoders[prize] ~= nil and Config.Decoders[prize].Enabled, page.ShopId .. ": um decodificador que existe e está ligado")
		t.check(rank[prize] ~= nil, page.ShopId .. ": um que o save guarda")
		if page.Big then
			t.check(rank[prize] >= lastBig, "zona mais longe nunca dá um pior")
			lastBig = rank[prize]
		else
			t.check(rank[prize] >= lastSmall, "lojinha mais longe, também não")
			lastSmall = rank[prize]
		end
	end
	local half = {}
	R.Add(half, "Coxinha")
	for _, trophy in A.Page("Padaria").Items do
		R.Add(half, trophy.Item)
	end
	local function waiting(have, took)
		local out = {}
		for i, page in A.Waiting(have, took) do
			out[i] = page.ShopId
		end
		return table.concat(out, " ")
	end
	t.eq(waiting({}, {}), "", "nada fechado, nada esperando")
	t.eq(waiting(half, {}), "Padaria", "a página fechada espera")
	t.eq(waiting(half, nil), "Padaria", "save sem o álbum: espera também")
	t.eq(waiting(half, { Padaria = true }), "", "já pegou")
	t.eq(waiting(half, { Pastelaria = true }), "Padaria", "marca de outra não atrapalha")
	t.eq(#A.Waiting(full, {}), #A.Pages, "quem já tinha a estante cheia acha todos os prêmios")
	t.eq(next(A.Took(nil)), nil, "sem save, nada pego")
	t.eq(next(A.Took({ Took = "Padaria" })), nil, "save estranho")
	local took = A.Took({ Took = { Padaria = true, Pastelaria = 1, LojaQueSumiu = true } })
	t.eq(tostring(took.Padaria) .. tostring(took.Pastelaria) .. tostring(took.LojaQueSumiu), "truenilnil", "só o que é verdade, e de loja que existe")

	-- a capa ----------------------------------------------------------------------------------------------------------------
	local cover = A.Cover(half)
	t.eq(cover.Have .. "/" .. cover.All, "4/" .. #R.List, "as figurinhas")
	t.eq(cover.Full .. "/" .. cover.Of, "1/" .. #A.Pages, "as páginas")
	t.eq(cover.Percent, C.Page.Small, "o que rende")
	t.eq(A.Cover(full).Golden, #A.Pages, "todas douradas")
	-- a página que chama: a que tem prêmio; senão a que falta menos (com alguma colada); senão a primeira que falta
	t.eq(A.First({}, {}), 1, "vazio: a primeira")
	t.eq(A.First(half, {}), A.Page("Padaria").Index, "a do prêmio esperando")
	t.eq(A.First(half, { Padaria = true }), A.Page("Pastelaria").Index, "senão a mais adiantada")
	local near = table.clone(half)
	R.Add(near, "Piao")
	R.Add(near, "RoboCorda")
	t.eq(A.First(near, { Padaria = true }), A.Page("Brinquedos").Index, "a que falta uma só")
	local every = {}
	for _, page in A.Pages do
		every[page.ShopId] = true
	end
	t.eq(A.First(full, every), 1, "tudo pronto: a primeira")

	-- o servidor -------------------------------------------------------------------------------------------------------------
	local Album = t.require("ServerScriptService/Game/Album")
	local Trophies = t.require("ServerScriptService/Game/Trophies")
	local profiles, done, closed, warned = {}, {}, {}, 0
	local fail, allow = false, true
	Album.Warn = function() warned += 1 end
	local deps = {
		Profile = function(player) return profiles[player] end,
		Allow = function() return allow end,
		Closed = function(player, news) table.insert(closed, player .. ":" .. news.shop .. (if news.golden then "*" else "")) end,
		Done = function(player, page, prize)
			table.insert(done, player .. ":" .. page.ShopId .. ":" .. prize)
			if fail then
				error("quebrou")
			end
		end,
	}
	local system = Album.Make(deps)
	local shelf = Trophies.Make({ Profile = deps.Profile, Done = function() end })
	local function new(over: any?)
		local profile: any = { CanSave = true, Final = false, Data = { Wallet = 0, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Trophies = { Items = {}, Paid = {} }, Album = { Took = {} } } }
		for k, v in over or {} do
			profile[k] = v
		end
		return profile
	end
	-- a ordem do Carry: quanto paga (com o álbum de antes), a estante, e o recado do álbum
	local function deliver(player, item, shine: string?)
		local extra = system.Extra(player, 1000)
		return system.OnDelivered(player, shelf.OnDelivered(player, item, shine)), extra
	end

	profiles.a = new()
	local news, extra = deliver("a", "PaoFrances")
	t.eq(extra, 0, "sem página, nada a mais")
	t.eq(news.shop .. news.item .. news.have .. "/" .. news.all, "PadariaPaoFrances1/3", "o recado diz a página e quantas tem")
	t.eq(tostring(news.closed) .. tostring(news.golden) .. news.percent .. news.up, "falsefalse00", "ainda não fechou")
	t.eq(news.prize, nil, "sem prêmio ainda")
	t.eq(news.total .. "/" .. news.of, "1/" .. #R.List, "e o álbum inteiro")
	t.eq(deliver("a", "PaoFrances"), nil, "figurinha repetida: nada")
	t.eq(system.OnDelivered("a", nil), nil, "sem troféu, nada")
	deliver("a", "BoloMorango")
	news, extra = deliver("a", "SonhoOuro")
	t.eq(extra, 0, "a entrega que fecha a página ainda paga o de antes")
	t.eq(tostring(news.closed) .. news.percent .. news.up, "true" .. C.Page.Small .. C.Page.Small, "fechou: rende mais dali em diante")
	t.eq(news.prize, A.Prize(A.Page("Padaria")), "com o prêmio esperando")
	t.eq(system.Extra("a", 1000), 1000 * C.Page.Small / 100, "a próxima já paga mais")
	t.eq(table.concat(closed, " "), "a:Padaria", "e avisou uma vez")
	-- dourar a página inteira
	deliver("a", "PaoFrances", "Ouro")
	news = deliver("a", "BoloMorango", "ArcoIris")
	t.eq(news.better, true, "trocou por uma que brilha")
	t.eq(tostring(news.closed) .. tostring(news.golden) .. news.gold .. news.up, "falsefalse20", "falta uma para dourar")
	news = deliver("a", "SonhoOuro", "Ouro")
	t.eq(tostring(news.closed) .. tostring(news.golden) .. news.gold .. news.up, "falsetrue3" .. C.Gold, "dourou agora")
	t.eq(system.Extra("a", 1000), 1000 * (C.Page.Small + C.Gold) / 100, "paga mais ainda")
	news = deliver("a", "SonhoOuro", "ArcoIris")
	t.eq(tostring(news.golden) .. news.up, "false0", "já era dourada: não faz festa de novo")
	t.eq(table.concat(closed, " "), "a:Padaria a:Padaria*", "avisou quando fechou e quando dourou")

	-- o prêmio: uma vez na vida
	local state = system.State("a")
	t.eq(state.Wait .. " " .. state.Percent .. " " .. tostring(next(state.Took)), "1 " .. (C.Page.Small + C.Gold) .. " nil", "o State: um prêmio esperando")
	local ok, got = system.Take("a", "Pastelaria")
	t.eq(tostring(ok) .. tostring(got), "falseALBUM_NOT_FULL", "página que não fechou não dá")
	ok, got = system.Take("a", "LojaQueNaoExiste")
	t.eq(ok, false, "loja que não existe")
	for _, odd in { 1, {}, true } do
		t.eq(system.Take("a", odd), false, "pedido estranho")
	end
	t.eq(system.Take("a", nil), false, "pedido vazio")
	allow = false
	t.eq(system.Take("a", "Padaria"), false, "pedindo rápido demais")
	allow = true
	t.eq(profiles.a.Data.Decoders.Comum, 0, "nada caiu ainda")
	ok, got = system.Take("a", "Padaria")
	t.eq(tostring(ok) .. got.prize, "true" .. A.Prize(A.Page("Padaria")), "pegou")
	t.eq(profiles.a.Data.Decoders[got.prize], 1, "um decodificador")
	t.eq(profiles.a.Data.Album.Took.Padaria, true, "marcado no save")
	t.eq(system.State("a").Wait, 0, "o selo apaga")
	t.eq(system.State("a").Took.Padaria, true, "a tela sabe que já pegou")
	ok, got = system.Take("a", "Padaria")
	t.eq(tostring(ok) .. tostring(got), "falseALBUM_TOOK", "a segunda vez não dá")
	t.eq(profiles.a.Data.Decoders.Comum, 1, "continua um")
	t.eq(#done, 1, "e só avisou uma vez")

	-- o save de quem já jogava: a estante cheia vale desde a primeira entrada, e sem o campo do álbum
	local veteran: any = new()
	veteran.Data.Album = nil
	for _, trophy in R.List do
		R.Add(veteran.Data.Trophies.Items, trophy.Item)
	end
	profiles.b = veteran
	t.eq(system.State("b").Wait, #A.Pages, "todos os prêmios esperando")
	t.eq(system.Extra("b", 1000), 10 * A.Bonus(veteran.Data.Trophies.Items), "e o a mais já valendo")
	fail = true
	ok = system.Take("b", "Joalheria")
	t.eq(tostring(ok) .. tostring(veteran.Data.Album.Took.Joalheria) .. veteran.Data.Decoders.Epico, "truetrue1", "com o depois quebrado, a marca e o prêmio ficam juntos")
	t.eq(warned, 1, "e o servidor avisa")
	fail = false
	veteran.Data.Album = { Took = "Padaria" }
	veteran.Data.Decoders = nil
	ok = system.Take("b", "Padaria")
	t.eq(tostring(ok) .. veteran.Data.Decoders.Comum, "true1", "save estranho não tranca o prêmio")
	-- marca de uma loja que não está mais no jogo continua no save: se ela voltar, não paga de novo
	veteran.Data.Album.Took.LojaQueSumiu = true
	system.Take("b", "Pastelaria")
	t.eq(veteran.Data.Album.Took.LojaQueSumiu, true, "fica guardada")
	t.eq(system.State("b").Took.LojaQueSumiu, nil, "sem ir para a tela")

	-- quem não salva: não paga a mais nem dá prêmio (sumiria)
	profiles.c = new({ CanSave = false })
	profiles.c.Data.Trophies.Items = veteran.Data.Trophies.Items
	t.eq(system.Take("c", "Padaria"), false, "só-leitura")
	profiles.d = new({ Final = true })
	profiles.d.Data.Trophies.Items = veteran.Data.Trophies.Items
	t.eq(system.Take("d", "Padaria"), false, "saindo")
	t.eq(system.Take("z", "Padaria"), false, "sem perfil")
	t.eq(system.Extra("z", 1000), 0, "sem perfil não paga a mais")
	t.eq(system.State("z"), nil, "sem perfil, sem estado")

	-- onde entra --------------------------------------------------------------------------------------------------------------
	local function code(name: string): string
		return t.readFile("avenida/src/ServerScriptService/" .. name .. ".luau")
	end
	local function has(name: string, text: string, why: string)
		t.check(string.find(code(name), text, 1, true) ~= nil, why)
	end
	has("Game/Carry", 'm.Kind == "loot" and Registry.Album then Registry.Album.Extra(player, m.Amount)', "só o item de vitrine paga a mais: nunca o caixa nem o cofre de outra pessoa")
	has("Game/Carry", "Registry.Album.OnDelivered(player, payload.trophy)", "e a tela recebe a figurinha")
	has("Game/Data", "Album = { Took = {} }", "o save começa sem prêmio pego")
	has("Game/Economy", "Registry.Album.State(player)", "vai no State")
	has("Game/Remotes", 'Remotes.Album = make("RemoteFunction", "Album")', "o pedido de pegar")
	has("Main.server", 'table.insert(SYSTEMS, "Album")', "o Main liga")
	t.check(table.find(t.require("ReplicatedStorage/Shared/RebirthRules").Reset, "Album") == nil, "limpar a ficha não apaga o álbum: o prêmio não sai duas vezes")
end
