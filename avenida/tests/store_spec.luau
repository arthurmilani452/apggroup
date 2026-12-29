-- A loja de Robux: as regras puras (o que está à venda, o recibo, o estilo do skate), o Config, os textos e o servidor com um mundo falso
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Rules = t.require("ReplicatedStorage/Shared/StoreRules")
	local C = Config.Store

	-- a loja pequena, com IDs de mentira nos três primeiros e os outros sem ID
	local S = table.clone(C)
	S.Items = {}
	for key, item in C.Items do
		S.Items[key] = table.clone(item)
		if item.Kind == "Pass" or item.Kind == "Product" then
			S.Items[key].Id = 0
		end
	end
	S.Items.Vip.Id, S.Items.Skate.Id, S.Items.Party.Id, S.Items.Private.On = 101, 102, 201, true
	local T = table.clone(C) -- a de verdade, com o aviso do servidor só de amigos ligado
	T.Items = table.clone(C.Items)
	T.Items.Private = S.Items.Private
	local names, gifts = {}, {} -- os itens; e os produtos que dão cada um de presente
	for key, item in C.Items do
		table.insert(if item.GiftOf then gifts else names, key)
	end
	table.sort(names)
	-- item aprovado que ainda não foi criado no Roblox entra com Id 0 e o nome aqui. Criou? Ponha o número no Config e tire daqui (os de 29/12/2026 já foram)
	local WAITING = {} :: { [string]: boolean } -- item no código que ainda não existe no Roblox (Id = 0)
	-- a loja inteira, com números de mentira nos que esperam
	local G = table.clone(T)
	G.Items = {}
	local nextId = 900
	for key, item in T.Items do
		local copy = table.clone(item)
		if WAITING[key] or item.GiftOf then
			nextId += 1
			copy.Id = nextId
		end
		G.Items[key] = copy
	end
	-- a loja de antes de 24/12/2026: só as três primeiras com ID (item novo sem ID nunca aparece)
	local first = { Vip = true, Skate = true, Party = true }
	local N = table.clone(C)
	N.Items = {}
	for key, item in C.Items do
		N.Items[key] = table.clone(item)
		if (item.Kind == "Pass" or item.Kind == "Product") and not first[key] then
			N.Items[key].Id = 0
		end
	end
	local function none()
		return {}
	end
	local function keys(pages)
		local out = {}
		for _, page in pages do
			table.insert(out, page.Id .. "=" .. table.concat(page.Items, ","))
		end
		return table.concat(out, " ")
	end

	---------------------------------------------------------------------
	-- o que está à venda
	---------------------------------------------------------------------
	t.eq(keys(Rules.Pages(C)), "Forte=Kit,Money,Train,Turbo,Party Dinheiro=Cash1,Cash2,Cash3,Cash4 Estilo=Vip,Skate,Outfits,Dances,Trails", "a LOJA mostra tudo o que existe no Roblox, em três páginas")
	local approved = { -- os preços que o dono aprovou (os três primeiros em 23/12/2026, os outros em 24/12/2026)
		Vip = 149, Skate = 99, Party = 49, Private = 49, Money = 199, Train = 149, Turbo = 29, Kit = 79, DancePack = 129, Britadeira = 49, Sanfona = 49,
		Pombo = 49, Posto = 49, Vovo = 69, Ninja = 69, Caramelo = 69, Rabiola = 39, Troco = 39,
		Money4 = 399, Train4 = 299, Cash1 = 29, Cash2 = 79, Cash3 = 179, Cash4 = 399, -- 29/12/2026
	}
	local seenId = {}
	for _, key in names do
		local item = C.Items[key]
		t.eq(item.Price, approved[key], key .. ": o preço que o dono aprovou")
		if WAITING[key] then
			t.eq(item.Id, 0, key .. ": ainda não existe no Roblox (nunca inventar um número)")
			t.check(not Rules.ForSale(C, key), key .. ": sem número, não aparece nem é vendido")
		elseif item.Kind == "Pass" or item.Kind == "Product" then
			t.check(Rules.ForSale(C, key), key .. " tem ID: publicar com Id = 0 fecharia a venda")
			t.check(item.Id > 1e8 and item.Id % 1 == 0 and not seenId[item.Id], key .. ": o número de verdade, e só dele")
			seenId[item.Id] = true
		end
	end
	-- o presente: um produto para cada item que se compra, menos a festa e o servidor privado, do mesmo preço
	local giftOf = {}
	for _, key in gifts do
		local item = C.Items[key]
		t.eq(key, "Gift_" .. item.GiftOf, "o nome do produto")
		t.eq(item.Kind, "Product", key .. ": passe não se dá pelo Roblox")
		t.eq(item.Price, approved[item.GiftOf], key .. ": o presente custa o mesmo que o item")
		giftOf[item.GiftOf] = true
		if item.Id == 0 then
			t.eq(tostring(Rules.GiftKey(C, item.GiftOf)), "nil", key .. ": sem número, o botão de presente nem aparece")
		else
			t.check(item.Id > 1e8 and item.Id % 1 == 0 and not seenId[item.Id], key .. ": o número de verdade, e só dele")
			seenId[item.Id] = true
		end
	end
	for _, key in names do
		local kind = C.Items[key].Kind
		t.eq(giftOf[key] == true, (kind == "Pass" or kind == "Product") and key ~= "Party", key .. ": dá para dar de presente?")
		t.eq(tostring(Rules.GiftKey(G, key)), if giftOf[key] then "Gift_" .. key else "nil", key .. ": o produto do presente dele")
	end
	t.eq(tostring(Rules.GiftKey(G, "Gift_Money")) .. tostring(Rules.GiftKey(G, nil)) .. tostring(Rules.GiftKey(G, "Moto")), "nilnilnil", "presente de presente não existe")
	t.eq(
		keys(Rules.Pages(G)),
		"Forte=Kit,Money,Train,Turbo,Party Dinheiro=Cash1,Cash2,Cash3,Cash4 Estilo=Vip,Skate,Outfits,Dances,Trails,Private",
		"com os novos criados, três páginas; o 4x não é outra cartela"
	)
	t.eq(keys(Rules.Pages(N)), "Tudo=Vip,Skate,Party", "sem os IDs novos, só as três primeiras, numa página só")
	for _, key in names do
		if N.Items[key].Id == 0 then
			t.check(not Rules.ForSale(N, key), key .. " sem ID: invisível")
		end
	end
	t.eq(
		keys(Rules.Pages(T)),
		"Forte=Kit,Money,Train,Turbo,Party Dinheiro=Cash1,Cash2,Cash3,Cash4 Estilo=Vip,Skate,Outfits,Dances,Trails,Private",
		"com tudo criado, três páginas"
	)
	t.eq(#Rules.Dances(N, none()), 2, "a roda sem os IDs: as duas de graça")
	t.eq(#Rules.Dances(T, none()), 6, "a roda cheia: seis")
	t.check(not Rules.ForSale(N, "Outfits") and Rules.ForSale(T, "Outfits") and not Rules.ForSale(T, "Dono"), "o grupo aparece com algum dele à venda; o que só vem junto, nunca")
	t.check(Rules.Apart(T, "Kit") > T.Items.Kit.Price * 2, "o kit sai por menos da metade do separado")
	t.eq(Rules.Apart(T, "Kit"), 69 + 39 + 49 + 29, "a conta do separado: fantasia, rastro, dança e turbo")
	t.check(Rules.Apart(T, "DancePack") > T.Items.DancePack.Price, "as quatro juntas saem mais barato")
	local order = Rules.Passes(T)
	t.check(table.find(order, "Money") < table.find(order, "Vovo") and table.find(order, "Vip") < table.find(order, "Rabiola"), "pergunta primeiro os que mexem no dinheiro")
	t.check(Rules.ForSale(S, "Vip") and Rules.ForSale(S, "Party") and Rules.ForSale(S, "Private"), "com ID está à venda")
	t.check(not Rules.ForSale(S, "Moto") and not Rules.ForSale(S, nil) and not Rules.ForSale(nil, "Vip"), "o que não existe não está à venda")
	local shut = table.clone(C)
	shut.Items = table.clone(T.Items)
	for key, item in shut.Items do
		item = table.clone(item)
		item.Id, item.On = if key == "Skate" then -3 elseif key == "Party" then 1.5 else 0, false
		shut.Items[key] = item
	end
	for _, key in names do
		t.check(not Rules.ForSale(shut, key), key .. " sem ID de verdade não está à venda")
	end
	t.check(Rules.Open(S) and not Rules.Open(shut), "a LOJA só abre com alguma coisa à venda")
	t.eq(Rules.ById(S, "Pass", 102), "Skate", "o passe pelo número")
	t.eq(Rules.ById(S, "Product", 201), "Party", "o produto pelo número")
	t.eq(tostring(Rules.ById(S, "Product", 101)), "nil", "o número de um passe não é um produto")
	t.eq(tostring(Rules.ById(shut, "Pass", 0)), "nil", "ID 0 não casa com nada")

	---------------------------------------------------------------------
	-- vende tempo e estilo; nunca arma, escudo, peças ou sorteio
	---------------------------------------------------------------------
	for key, item in C.Items do
		local top = if item.Over then 4 else 2
		for _, power in { "Damage", "Shield", "Wallet", "Parts", "Weapon", "Chance", "Random" } do
			t.eq(tostring(item[power]), "nil", key .. " não dá " .. power)
		end
		t.check((item.Rob or 1) <= top and (item.Farm or 1) <= top and (item.Train or 1) <= top and (item.Speed or 1) <= 2, key .. ": no máximo o dobro; por cima dele, quatro vezes")
		for _, given in item.Gives or {} do
			t.check(C.Items[given] ~= nil and C.Items[given].Type ~= nil, key .. " traz algo que existe: " .. given)
		end
	end

	---------------------------------------------------------------------
	-- ter: comprado, de graça ou vindo junto
	---------------------------------------------------------------------
	t.check(Rules.Owns(T, none(), "Varal") and not Rules.Owns(T, none(), "Pombo") and not Rules.Owns(T, none(), "Dono"), "só as de graça")
	t.check(Rules.Owns(T, { Kit = true }, "Pombo") and Rules.Owns(T, { Kit = true }, "Ninja") and not Rules.Owns(T, { Kit = true }, "Posto"), "o que vem no kit")
	t.check(Rules.Owns(T, { Vip = true }, "Dono") and not Rules.Owns(T, { Vip = false }, "Dono"), "a dança do VIP")
	t.check(not Rules.Owns(T, { Vip = true }, "Moto") and not Rules.Owns(T, { Moto = true }, "Moto"), "o que não existe ninguém tem")
	t.eq(Rules.Times(T, none(), "Rob") .. "," .. Rules.Times(T, { Money = true }, "Rob") .. "," .. Rules.Times(T, { Money = true, Vip = true }, "Farm"), "1,2,2.5", "os passes se multiplicam")
	t.eq(Rules.Times(T, { Train = true }, "Train") .. "," .. Rules.Times(T, { Train = true }, "Rob") .. "," .. Rules.Times(T, { Money = true }, "Speed"), "2,1,1", "cada um na sua conta")
	t.check(Rules.Useless(T, { DancePack = true }, "Posto") and Rules.Useless(T, { Britadeira = true, Sanfona = true, Pombo = true, Posto = true }, "DancePack"), "já tem tudo: não vende")
	t.check(not Rules.Useless(T, { Pombo = true }, "DancePack") and not Rules.Useless(T, none(), "Money"), "falta alguma: vende")
	-- a escadinha: o 4x é o total, com ou sem o 2x
	for _, x in { { "Money", "Money4", "Rob" }, { "Money", "Money4", "Farm" }, { "Train", "Train4", "Train" } } do
		local two, four, what = x[1], x[2], x[3]
		t.eq(Rules.Times(G, { [two] = true }, what) .. "," .. Rules.Times(G, { [four] = true }, what) .. "," .. Rules.Times(G, { [two] = true, [four] = true }, what), "2,4,4", four .. " em " .. what .. ": quatro vezes no total, nunca oito")
		t.eq(Rules.Step(G, none(), two), two, "quem não tem nada vê o 2x")
		t.eq(Rules.Step(G, { [two] = true }, two), four, "quem tem o 2x vê o 4x")
		t.eq(Rules.Step(G, { [four] = true }, two) .. "," .. Rules.Step(G, { [two] = true, [four] = true }, two), four .. "," .. four, "quem tem o 4x vê que é dele")
		local before = table.clone(T) -- como era antes de o 4x existir no Roblox
		before.Items = table.clone(T.Items)
		before.Items[four] = table.clone(T.Items[four])
		before.Items[four].Id = 0
		t.eq(Rules.Step(before, { [two] = true }, two), two, "sem o 4x criado, a cartela continua a do 2x")
		t.check(Rules.Low(G, none(), four) and not Rules.Low(G, { [two] = true }, four) and not Rules.Low(G, none(), two), "o 4x vem depois do 2x")
		t.check(Rules.Useless(G, { [four] = true }, two) and not Rules.Useless(G, { [two] = true }, four), "para quem já tem o 4x o 2x não serve; o contrário serve")
	end
	t.eq(Rules.Times(G, { Money = true, Money4 = true, Vip = true }, "Rob"), 5, "com o VIP, 4 vezes 1,25")
	local M = Config.Friends
	t.check(4 * 1.25 * G.Items.Party.Rob * (1 + M.Each * M.Max) * (1 + Config.Club.Each) <= Config.Bonus.Max, "o teto do bônus não corta o que a pessoa comprou")

	-- as malas de dinheiro, do nível 1 ao 30
	do
		local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
		local Format = t.require("ReplicatedStorage/Shared/Format")
		local income, before = Config.Farm.Income, {}
		for level = 1, Config.Farm.MaxLevel do
			for i, minutes in { 20, 90, 240, 600 } do
				local key = "Cash" .. i
				t.eq(G.Items[key].Minutes, minutes, key .. ": os minutos que o dono aprovou")
				local plain, all = Rules.Cash(G, none(), { Farm = level }, key), Rules.Cash(G, { Money = true, Money4 = true, Vip = true }, { Farm = level }, key)
				t.eq(plain, income[math.max(level, G.CashFloor)] * 60 * minutes, key .. " no nível " .. level)
				t.eq(all, math.floor(plain * 5), key .. " com os passes, no nível " .. level)
				t.check(plain >= (before[key] or 0) and plain % 1 == 0 and all < 1e30, key .. ": nunca cai de um nível para o outro, e é dinheiro inteiro")
				t.check(string.match(Format.Short(all), "^%d[%d%.]*%a?%a?$") ~= nil, key .. " no nível " .. level .. " se lê: " .. Format.Short(all))
				before[key] = plain
			end
			t.check(Rules.Cash(G, none(), { Farm = level }, "Cash4") > Rules.Cash(G, none(), { Farm = level }, "Cash1") * 20, "a maior rende mais por Robux")
		end
		t.check(before.Cash4 > 3e21 and before.Cash4 + 1 > 0, "no fim do jogo são sextilhões")
		t.eq(Rules.Cash(G, none(), {}, "Cash1"), income[G.CashFloor] * 1200, "save novo: o piso")
		t.eq(Rules.Cash(G, none(), { Farm = 5 }, "Turbo") + Rules.Cash(G, none(), { Farm = 5 }, "Moto"), 0, "só mala dá dinheiro")
		t.eq(LevelRules.Level({ Farm = "x" }), 1, "nível estragado conta como o primeiro")
		-- o que entra no save: o dinheiro e o recibo, juntos, uma vez
		local rich = { Wallet = 8e21, Farm = 30 }
		t.check(Rules.Add(G, rich, "Cash4", "c1", { Amount = before.Cash4 }) and not Rules.Add(G, rich, "Cash4", "c1", { Amount = before.Cash4 }), "o recibo vale uma vez")
		t.eq(rich.Wallet, 8e21 + before.Cash4, "o dinheiro entrou inteiro")
		t.eq(Rules.Owed(rich) .. "," .. Rules.Turbo(rich), "0,0", "e nada mais")
		for _, bad in { 0 / 0, math.huge, -5, "mil", false } do
			local save = { Wallet = 100 }
			t.check(Rules.Add(G, save, "Cash1", "c2", { Amount = bad }), "valor estranho não derruba a compra")
			t.eq(save.Wallet, 100, "nem estraga a carteira (" .. tostring(bad) .. ")")
		end
		-- o valor visto fica guardado até a compra
		local save = {}
		t.eq(Rules.Seen(save, "Cash1"), 0, "não viu nada")
		Rules.SetSeen(save, "Cash1", 9600)
		t.eq(Rules.Seen(save, "Cash1") .. "," .. Rules.Seen(save, "Cash2"), "9600,0", "o da mala dela")
		Rules.Add(G, save, "Cash1", "c3", { Amount = 9600 })
		t.eq(Rules.Seen(save, "Cash1"), 0, "comprou: o próximo é visto de novo")
		t.eq(Rules.Seen({ Store = { Seen = 3 } }, "Cash1") + Rules.Seen({ Store = { Seen = { Cash1 = 0 / 0 } } }, "Cash1"), 0, "save torto")
	end

	local worn = {}
	t.check(not Rules.Wear(T, none(), worn, "Outfit", "Vovo") and Rules.Worn(T, none(), worn, "Outfit") == nil, "roupa que não é dele não veste")
	t.check(not Rules.Wear(T, { Vovo = true }, worn, "Trail", "Vovo") and not Rules.Wear(T, { Vovo = true }, worn, "Outfit", {}), "nem no lugar errado")
	t.check(Rules.Wear(T, { Vovo = true }, worn, "Outfit", "Vovo"), "a dele veste")
	t.eq(tostring(Rules.Worn(T, { Vovo = true }, worn, "Outfit")) .. "," .. tostring(Rules.Worn(T, none(), worn, "Outfit")), "Vovo,nil", "e some se o passe for devolvido")
	t.check(Rules.Wear(T, { Vovo = true }, worn, "Outfit", nil) and Rules.Worn(T, { Vovo = true }, worn, "Outfit") == nil, "e tira")

	---------------------------------------------------------------------
	-- o turbo: segundos guardados
	---------------------------------------------------------------------
	local run = {}
	t.eq(Rules.Turbo(run), 0, "sem turbo")
	t.check(Rules.Add(T, run, "Turbo", "t1") and not Rules.Add(T, run, "Turbo", "t1"), "o recibo vale uma vez")
	t.eq(Rules.Turbo(run) .. "," .. Rules.Owed(run), T.Items.Turbo.Seconds .. ",0", "dez minutos, e nenhuma festa")
	t.eq(Rules.SpendTurbo(run, 100), T.Items.Turbo.Seconds - 100, "gasta andando")
	t.eq(Rules.SpendTurbo(run, 1e9), 0, "e nunca fica negativo")
	t.check(Rules.KitTurbo(T, run) and not Rules.KitTurbo(T, run), "o do kit entra uma vez na vida")
	t.eq(Rules.Turbo(run), T.Items.Turbo.Seconds, "e são os mesmos dez minutos")
	for i = 1, 100 do
		Rules.Add(T, run, "Turbo", "m" .. i)
	end
	t.eq(Rules.Turbo(run), T.Items.Turbo.Max, "tem um teto")
	t.eq(Rules.Turbo({ Store = { Turbo = 0 / 0 } }) + Rules.Turbo({ Store = { Turbo = -5 } }) + Rules.Turbo({ Store = 3 }), 0, "save estragado não corre em dobro")
	t.check(not Rules.Add(T, run, "Vip", "v") and not Rules.Add(T, run, "Moto", "v"), "recibo só de produto")
	t.check(not Rules.Quiet(run, 7), "ninguém pediu silêncio")
	Rules.SetQuiet(run, 7)
	t.check(Rules.Quiet(run, 7) and not Rules.Quiet(run, 8), "só por hoje")

	---------------------------------------------------------------------
	-- o recibo da festa: uma vez só
	---------------------------------------------------------------------
	local data = {}
	t.check(not Rules.HasReceipt(data, "a"), "save sem o campo: nada comprado")
	t.check(Rules.Add(S, data, "Party", "a"), "o primeiro entra")
	t.eq(data.Store.Owed, 1, "uma festa a dar")
	t.check(Rules.HasReceipt(data, "a") and not Rules.HasReceipt(data, "b"), "guardou o número da compra")
	t.check(not Rules.Add(S, data, "Party", "a"), "o mesmo recibo de novo não dá outra festa")
	t.eq(data.Store.Owed, 1, "e a conta fica como estava")
	t.check(not Rules.Add(S, data, "Party", "") and not Rules.Add(S, data, "Party", nil), "recibo sem número não entra")
	t.check(Rules.Add(S, data, "Party", "b"), "outra compra, outra festa")
	t.check(Rules.TakeParty(data) and Rules.TakeParty(data) and not Rules.TakeParty(data), "saem as duas, e mais nenhuma")
	t.check(Rules.HasReceipt(data, "a"), "o recibo fica depois da festa")
	for i = 1, S.Items.Party.Keep + 5 do
		Rules.Add(S, data, "Party", "n" .. i)
	end
	t.eq(#data.Store.Receipts, S.Items.Party.Keep, "a lista de recibos tem tamanho")
	t.check(Rules.HasReceipt(data, "n" .. S.Items.Party.Keep + 5) and not Rules.HasReceipt(data, "a"), "saem os mais velhos")
	local broken = { Store = { Owed = 0 / 0, Receipts = "x", Style = 7 } }
	t.eq(Rules.Owed(broken), 0, "save estragado não deve festa")
	t.check(Rules.Add(S, broken, "Party", "z") and broken.Store.Owed == 1, "e a compra nova entra mesmo assim")

	---------------------------------------------------------------------
	-- o estilo do skate
	---------------------------------------------------------------------
	t.eq(C.Skates.Order[1], "Classico", "o primeiro é o de sempre, de graça")
	t.check(#C.Skates.Order >= 5, "estilos de verdade para escolher")
	local seen = {}
	for _, id in C.Skates.Order do
		local style = C.Skates.Styles[id]
		t.check(style ~= nil, "falta o estilo " .. id)
		t.check(#style.Trail.Colors >= 2, id .. ": o rastro tem cores")
		for _, code in { "pt", "en" } do
			t.check(type(Strings[code]["STYLE_" .. id]) == "string", "falta o nome do " .. id .. " em " .. code)
		end
		local look = table.concat({ tostring(style.Colors.Prancha), tostring(style.Colors.Roda), style.Trail.Colors[1] }, "/")
		t.check(not seen[look], id .. " é igual a outro")
		seen[look] = true
	end
	t.eq(Rules.Style(S, true, "Fogo"), "Fogo", "com o passe, o escolhido")
	t.eq(Rules.Style(S, false, "Fogo"), "Classico", "sem o passe, o de sempre")
	t.eq(Rules.Style(S, true, "Foguete"), "Classico", "estilo que não existe vira o de sempre")
	t.eq(Rules.Style(S, true, nil), "Classico", "nunca escolheu")
	t.eq(tostring(Rules.SkateColor(S, "Classico", "Prancha")), "nil", "o clássico fica com as cores do modelo")
	t.eq(Rules.SkateColor(S, "Fogo", "Prancha"), C.Skates.Styles.Fogo.Colors.Prancha, "a prancha do Fogo")
	t.eq(tostring(Rules.SkateColor(S, "Fogo", "Pivot")), "nil", "peça sem cor no estilo não muda")
	t.eq(tostring(Rules.SkateColor(S, "Foguete", "Prancha")), "nil", "estilo que não existe não pinta")

	---------------------------------------------------------------------
	-- o que vai para a tela
	---------------------------------------------------------------------
	local state = Rules.State(S, { Vip = true }, { Store = { Style = "Fogo", Owed = 2, Receipts = { "segredo" } } })
	t.eq(tostring(state.Vip) .. tostring(state.Skate) .. state.Style .. state.Owed, "truefalseClassico2", "só o que ele tem")
	t.eq(tostring(state.Receipts), "nil", "os recibos nunca saem do servidor")
	t.check(state.Own.Vip and state.Own.Dono and state.Own.Varal and not state.Own.Pombo, "e a lista do que é dele")

	---------------------------------------------------------------------
	-- textos nos dois idiomas
	---------------------------------------------------------------------
	local shown = table.clone(names)
	for key in C.Groups do
		table.insert(shown, key)
	end
	for _, key in shown do
		for _, part in { "STORE_" .. key, "STORE_" .. key .. "_WHAT" } do
			t.check(type(Strings.pt[part]) == "string" and type(Strings.en[part]) == "string", "falta " .. part)
		end
	end
	for _, moment in C.Offer.Moments do
		for _, key in moment do
			t.check(type(Strings.pt["OFFER_" .. key]) == "string" and type(Strings.en["OFFER_" .. key]) == "string", "falta a frase da oferta " .. key)
		end
	end
	t.check(string.find(Strings.pt.STORE_Turbo_WHAT, "malote", 1, true) ~= nil, "a cartela do TURBO avisa do malote antes da compra")
	for _, key in { "STORE_TITLE", "STORE_SOON", "STORE_YOURS", "STORE_OWNED", "STORE_FAILED", "STORE_NOT_YOURS", "STORE_THANKS", "PARTY_TITLE", "PARTY_BY", "PARTY_WAIT", "VIP_POSE_WAIT", "VIP_POSE_NOT_NOW" } do
		t.check(type(Strings.pt[key]) == "string" and type(Strings.en[key]) == "string", "falta " .. key)
	end

	---------------------------------------------------------------------
	-- o servidor com um mundo falso
	---------------------------------------------------------------------
	local Store = t.require("ServerScriptService/Game/Store")

	local function world(over)
		local w = {
			players = {}, owns = {}, saves = 0, saveOk = true, parties = {}, prompts = {}, changed = 0, notices = {}, granted = {}, poses = 0,
			asks = 0, askFails = 0, now = 0, tasks = {}, poseOk = true, allow = true, bought = {}, over = 0, dressed = 0, cash = {}, dances = {}, speeds = {}, free = true, day = 9,
		}
		for k, v in over or {} do
			w[k] = v
		end
		function w.join(id, data)
			local player = { UserId = id, DisplayName = "P" .. id, Name = "p" .. id }
			w.players[id] = { player = player, profile = { Data = data or {}, CanSave = true, Final = false } }
			return player
		end
		local function entry(player)
			return w.players[player.UserId]
		end
		w.sys = Store.Make({
			Cfg = w.cfg or S,
			Now = function() return w.now end,
			PlayerById = function(id) return w.players[id] and w.players[id].player end,
			Profile = function(player) return entry(player) and entry(player).profile end,
			Save = function(player)
				w.saves += 1
				if w.onSave then
					w.onSave(player)
				end
				local e = entry(player)
				if w.saveOk and e and not e.profile.Final then
					e.disk = { Owed = e.profile.Data.Store and e.profile.Data.Store.Owed, Receipts = e.profile.Data.Store and table.clone(e.profile.Data.Store.Receipts) }
					return true
				end
				return false
			end,
			Owns = function(player, passId)
				w.asks += 1
				if w.askFails > 0 then
					w.askFails -= 1
					error("rede")
				end
				return w.owns[player.UserId .. ":" .. passId] == true
			end,
			Bought = function(player, passId)
				if w.boughtFails and w.boughtFails > 0 then
					w.boughtFails -= 1
					error("rede")
				end
				return w.bought[player.UserId .. ":" .. passId] == true
			end,
			Prompt = function(player, kind, id) table.insert(w.prompts, player.UserId .. ":" .. kind .. ":" .. id) end,
			Allow = function() return w.allow end,
			Changed = function() w.changed += 1 end,
			Granted = function(player, key) table.insert(w.granted, player.UserId .. ":" .. key) end,
			Party = w.party or function(player, seconds) table.insert(w.parties, player.UserId .. ":" .. seconds) end,
			PartyOver = function() w.over += 1 end,
			Notify = function(player, key) table.insert(w.notices, player.UserId .. ":" .. key) end,
			Pose = function() if w.poseOk then w.poses += 1 end return w.poseOk end,
			Dance = function(player, id) if w.poseOk then table.insert(w.dances, id) end return w.poseOk end,
			Dress = function() w.dressed += 1 end,
			Free = function() return w.free end,
			Speed = function(player, left) table.insert(w.speeds, left) end,
			Day = function() return w.day end,
			Restyle = function(player, style) w.restyled = player.UserId .. ":" .. style end,
			Later = function(seconds, fn) table.insert(w.tasks, { at = w.now + seconds, fn = fn }) end,
			Wait = function(seconds) w.pass(seconds) end,
			Time = function() return 1e9 + w.now end,
			Players = function() local list = {} for _, e in w.players do table.insert(list, e.player) end return list end,
			Peek = function() return true, nil end,
			Cash = function(player, amount) table.insert(w.cash, player.UserId .. ":" .. amount) end,
			Gave = function() end,
		})
		-- anda o relógio de mentira e roda o que venceu
		function w.pass(seconds)
			local to = w.now + seconds
			while true do
				table.sort(w.tasks, function(a, b) return a.at < b.at end)
				local first = w.tasks[1]
				if not first or first.at > to then
					break
				end
				table.remove(w.tasks, 1)
				w.now = first.at
				first.fn()
			end
			w.now = to
		end
		return w
	end
	local P = S.Items.Party
	local function buy(w, id, purchase, product)
		return w.sys.Receipt({ PlayerId = id, ProductId = product or P.Id, PurchaseId = purchase })
	end

	-- a compra comum: grava, confirma e faz a festa
	local w = world()
	local ana = w.join(1)
	t.check(buy(w, 1, "x1") == true, "confirmada")
	t.eq(w.saves, 1, "gravou antes de confirmar")
	t.eq(table.concat(w.players[1].disk.Receipts, ","), "x1", "o recibo está no save")
	t.eq(table.concat(w.parties, " "), "1:" .. P.Seconds, "uma festa")
	t.eq(w.players[1].profile.Data.Store.Owed, 0, "festa dada")
	-- o Roblox pergunta de novo pela mesma compra
	t.check(buy(w, 1, "x1") == true, "a mesma compra: confirma de novo")
	w.pass(5000)
	t.eq(#w.parties, 1, "sem outra festa")

	-- o save falhou: não confirma, não faz festa; na volta confirma e faz uma só
	w = world({ saveOk = false })
	w.join(1)
	t.check(buy(w, 1, "x1") == false, "sem gravar não confirma")
	t.eq(#w.parties, 0, "nem faz a festa")
	t.check(buy(w, 1, "x1") == false, "ainda sem gravar: continua sem confirmar, mesmo com o recibo na memória")
	w.saveOk = true
	t.check(buy(w, 1, "x1") == true, "agora sim")
	w.pass(5000)
	t.eq(#w.parties, 1, "uma festa, não três")

	-- quem não está, quem ainda não carregou, quem está saindo, quem está só-leitura
	w = world()
	t.check(buy(w, 9, "x1") == false, "saiu do jogo: o Roblox tenta de novo quando ele voltar")
	w.join(1)
	w.players[1].profile.CanSave = false
	t.check(buy(w, 1, "x1") == false, "save que não grava")
	w.players[1].profile.CanSave, w.players[1].profile.Final = true, true
	t.check(buy(w, 1, "x1") == false, "já saindo")
	w.players[1].profile = nil
	t.check(buy(w, 1, "x1") == false, "perfil ainda carregando")
	t.eq(w.saves .. ":" .. #w.parties, "0:0", "e nada mexido")
	-- produto que não é nosso, e lixo
	w = world()
	w.join(1)
	t.check(buy(w, 1, "x1", 999) == false, "produto desconhecido não é confirmado")
	t.check(w.sys.Receipt(nil) == false and w.sys.Receipt({}) == false and buy(w, 1, nil) == false, "recibo estragado")
	t.eq(w.saves, 0, "nem grava")

	-- a festa em si quebrou: a compra continua confirmada (o recibo já está gravado)
	w = world({ party = function() error("boom") end })
	w.join(1)
	local loud, said = Store.Warn, 0
	Store.Warn = function() said += 1 end -- o aviso é de propósito: conferido aqui, fora do Output
	t.check(buy(w, 1, "x1") == true, "um erro no enfeite não desfaz a compra")
	Store.Warn = loud
	t.eq(said, 1, "e o erro vai para o Output uma vez")

	-- duas festas: uma de cada vez, na ordem
	w = world()
	w.join(1)
	w.join(2)
	buy(w, 1, "a")
	buy(w, 2, "b")
	buy(w, 1, "c")
	t.eq(#w.parties, 1, "a segunda espera")
	t.eq(table.concat(w.notices, " "), "2:PARTY_WAIT 1:PARTY_WAIT", "e quem comprou sabe que ela está na fila")
	w.pass(P.Seconds + P.Gap)
	t.eq(w.parties[2], "2:" .. P.Seconds, "depois a do outro jogador")
	w.pass(P.Seconds + P.Gap)
	t.eq(w.parties[3], "1:" .. P.Seconds, "e a segunda do primeiro")
	w.pass(5000)
	t.eq(#w.parties, 3, "acabou a fila")

	-- saiu com a festa na fila: ela continua no save e acontece quando ele voltar
	w = world()
	w.join(1)
	local bia = w.join(2)
	buy(w, 1, "a")
	buy(w, 2, "b")
	local saved = w.players[2].profile.Data
	w.sys.Remove(bia)
	w.players[2] = nil
	w.pass(5000)
	t.eq(#w.parties, 1, "sem ele, sem festa")
	t.eq(saved.Store.Owed, 1, "a festa dele está guardada")
	local back = w.join(2, saved)
	w.sys.OnLoaded(back)
	t.eq(#w.parties, 1, "na tela de título ainda não")
	w.sys.OnReady(back)
	t.eq(w.parties[2], "2:" .. P.Seconds, "voltou: a festa acontece")
	t.eq(saved.Store.Owed, 0, "e sai da conta")

	-- os passes: quem já tem, na entrada
	w = world()
	w.owns["1:101"] = true
	ana = w.join(1, { Store = { Style = "Fogo", Owed = 0, Receipts = {} } })
	w.sys.OnLoaded(ana)
	t.eq(table.concat(w.granted, " "), "1:Vip", "o VIP dele")
	t.check(w.sys.Has(ana, "Vip") and not w.sys.Has(ana, "Skate"), "e só ele")
	t.eq(w.sys.StyleOf(ana), "Classico", "sem o passe, o skate de sempre (a escolha antiga fica no save)")
	-- a rede falha: tenta de novo
	w = world({ askFails = 2 })
	w.owns["1:101"], w.owns["1:102"] = true, true
	ana = w.join(1)
	w.sys.OnLoaded(ana)
	t.eq(#w.granted, 0, "a pergunta falhou")
	w.pass(S.CheckWait * S.CheckTries + 1)
	t.eq(#w.granted, 2, "perguntou de novo e achou os dois")
	t.check(w.asks <= 2 * S.CheckTries, "sem insistir para sempre")
	-- saiu no meio das tentativas: ninguém pergunta por ele
	w = world({ askFails = 2 })
	ana = w.join(1)
	w.sys.OnLoaded(ana)
	w.sys.Remove(ana)
	local asked = w.asks
	w.pass(5000)
	t.eq(w.asks, asked, "saiu: parou de perguntar")

	-- comprou na hora: o servidor confere com o Roblox, não com o aviso
	w = world()
	ana = w.join(1)
	w.sys.OnPass(ana, 101, true)
	t.eq(#w.granted, 0, "aviso de compra sem o passe de verdade não dá nada")
	w.pass(5000)
	w.owns["1:101"] = true
	w.sys.OnPass(ana, 101, false)
	t.eq(#w.granted, 0, "fechou a janela sem comprar")
	w.sys.OnPass(ana, 101, true)
	t.eq(table.concat(w.granted, " "), "1:Vip", "comprou: vale na hora")
	w.sys.OnPass(ana, 101, true)
	t.eq(#w.granted, 1, "uma vez só")
	w.sys.OnPass(ana, 555, true)
	t.eq(#w.granted, 1, "passe que não é nosso")

	-- os pedidos da tela
	local function ask(player, ...)
		local ok, why = w.sys.Request(player, ...)
		return tostring(ok) .. ":" .. tostring(why)
	end
	w = world()
	ana = w.join(1)
	t.eq(ask(ana, "Buy", "Vip"), "true:nil", "abre a compra do Roblox")
	t.eq(ask(ana, "Buy", "Party"), "true:nil", "e a da festa")
	t.eq(table.concat(w.prompts, " "), "1:Pass:101 1:Product:201", "cada uma com o número certo")
	t.eq(ask(ana, "Buy", "Private"), "false:STORE_SOON", "o servidor privado se compra na página do jogo")
	t.eq(ask(ana, "Buy", "Moto"), "false:STORE_SOON", "o que não existe")
	t.eq(ask(ana, "Buy", {}), "false:STORE_SOON", "lixo")
	w.owns["1:101"] = true
	t.eq(ask(ana, "Buy", "Vip"), "false:STORE_OWNED", "comprou no site: não cobra de novo")
	t.check(w.sys.Has(ana, "Vip"), "e passa a valer")
	t.eq(#w.prompts, 2, "sem abrir a compra")
	w.players[1].profile.CanSave = false
	t.eq(ask(ana, "Buy", "Party"), "false:STORE_FAILED", "sem poder gravar não vende a festa")
	w.players[1].profile.CanSave = true
	t.eq(ask(ana, "Style", "Fogo"), "false:STORE_NOT_YOURS", "estilo é de quem tem o passe")
	t.eq(tostring(w.restyled), "nil", "e nada muda")
	w.owns["1:102"] = true
	w.sys.OnPass(ana, 102, true)
	t.eq(ask(ana, "Style", "Fogo"), "true:nil", "com o passe escolhe")
	t.eq(w.players[1].profile.Data.Store.Style .. " " .. w.restyled .. " " .. w.sys.StyleOf(ana), "Fogo 1:Fogo Fogo", "fica no save e no skate")
	t.eq(ask(ana, "Style", "Foguete"), "false:STORE_FAILED", "estilo que não existe")
	t.eq(w.sys.StyleOf(ana), "Fogo", "e fica o de antes")
	-- a pose
	t.eq(ask(ana, "Pose"), "true:nil", "o VIP faz a pose")
	t.eq(ask(ana, "Pose"), "false:VIP_POSE_WAIT", "com um respiro entre uma e outra")
	w.pass(S.Vip.PoseEvery)
	w.poseOk = false
	t.eq(ask(ana, "Pose"), "false:VIP_POSE_NOT_NOW", "com o malote, no skate ou caído não dá")
	w.poseOk = true
	t.eq(ask(ana, "Pose"), "true:nil", "e a tentativa que não deu não gasta a espera")
	local rui = w.join(2)
	t.eq(ask(rui, "Pose"), "false:STORE_NOT_YOURS", "a pose é só do VIP")
	t.eq(w.poses, 2, "duas poses, nenhuma de graça")
	w.allow = false
	t.eq(ask(ana, "Buy", "Vip"), "false:nil", "pedidos demais: silêncio")
	w.allow = true
	t.eq(ask(ana, "Robux", 1), "false:nil", "ação que não existe")

	---------------------------------------------------------------------
	-- os itens novos, com tudo criado
	---------------------------------------------------------------------
	local function sell(id, product, purchase)
		return w.sys.Receipt({ PlayerId = id, ProductId = T.Items[product].Id, PurchaseId = purchase })
	end
	local function pass(player, key)
		w.owns[player.UserId .. ":" .. T.Items[key].Id] = true
		w.sys.OnPass(player, T.Items[key].Id, true)
	end
	-- a festa dobra o dinheiro de quem está no jogo, e só enquanto dura
	w = world({ cfg = T })
	ana, rui = w.join(1), w.join(2)
	w.sys.OnReady(ana)
	t.eq(w.sys.PartyTimes(ana, "Rob"), 1, "sem festa, normal")
	sell(1, "Party", "f1")
	t.eq(w.sys.PartyTimes(ana, "Rob") .. "," .. w.sys.PartyTimes(ana, "Farm") .. "," .. w.sys.PartyTimes(rui, "Rob"), "2,2,1", "em dobro; quem ainda está na tela de título, não")
	w.sys.OnReady(rui)
	t.eq(w.sys.PartyTimes(rui, "Rob"), 2, "entrou no jogo: vale para ele também")
	w.pass(P.Seconds)
	t.eq(w.sys.PartyTimes(ana, "Rob") .. "," .. w.over, "1,1", "acabou para todo mundo, na hora")
	-- os passes de dinheiro e de treino
	t.eq(w.sys.Times(ana, "Rob") .. "," .. w.sys.Times(ana, "Train"), "1,1", "sem passe, normal")
	pass(ana, "Money")
	pass(ana, "Train")
	t.eq(w.sys.Times(ana, "Rob") .. "," .. w.sys.Times(ana, "Farm") .. "," .. w.sys.Times(ana, "Train") .. "," .. w.sys.Times(rui, "Rob"), "2,2,2,1", "só o dono do passe")
	-- o turbo: grava, liga, gasta só sem o malote e acaba uma vez
	t.eq(w.sys.SpeedTimes(ana), 1, "anda normal")
	t.check(sell(1, "Turbo", "t1") and sell(1, "Turbo", "t1"), "confirmado, e de novo se o Roblox perguntar")
	local minutes = T.Items.Turbo.Seconds
	t.eq(w.sys.SpeedTimes(ana) .. "," .. w.speeds[#w.speeds] .. "," .. w.sys.State(ana).Turbo, "2," .. minutes .. "," .. minutes, "corre em dobro, dez minutos, uma vez")
	w.sys.Step(60)
	w.free = false
	w.sys.Step(60)
	t.eq(w.sys.State(ana).Turbo, minutes - 60, "com o malote o relógio para")
	w.free = true
	w.sys.Step(minutes)
	t.eq(w.sys.SpeedTimes(ana) .. "," .. w.speeds[#w.speeds], "1,0", "acabou")
	local told = #w.notices
	w.sys.Step(1)
	t.eq(#w.notices, told, "e avisa uma vez só")
	-- o kit: a roupa já sai no corpo, o turbo entra uma vez na vida e só com a compra de verdade
	w = world({ cfg = T, boughtFails = 1 })
	ana = w.join(1)
	pass(ana, "Kit")
	t.eq(w.sys.State(ana).Outfit .. "," .. w.sys.State(ana).Trail .. "," .. tostring(w.sys.Has(ana, "Pombo")), "Ninja,Rabiola,true", "tudo o que vem nele")
	t.eq(w.sys.State(ana).Turbo, 0, "teste grátis não ganha o turbo, que fica para sempre")
	w.bought["1:" .. T.Items.Kit.Id] = true
	w.pass(S.CheckWait)
	t.eq(w.sys.State(ana).Turbo, minutes, "comprou de verdade: ganha")
	local kept = w.players[1].profile.Data
	w.sys.Remove(ana)
	ana = w.join(1, kept)
	w.sys.OnLoaded(ana)
	t.eq(w.sys.State(ana).Turbo, minutes, "voltou outro dia: não ganha outro")
	-- a dança, a roupa e o silêncio
	t.eq(ask(ana, "Dance", "Pombo") .. " " .. ask(ana, "Dance", "Pombo"), "true:nil false:nil", "dança, com um respiro")
	w.pass(5)
	t.eq(ask(ana, "Dance", "Posto") .. " " .. ask(ana, "Dance", "Vovo") .. " " .. ask(ana, "Dance", {}), "false:STORE_NOT_YOURS false:STORE_NOT_YOURS false:STORE_NOT_YOURS", "só as dele, e só dança")
	t.eq(ask(ana, "Dance", "Varal"), "true:nil", "a de graça é de todo mundo")
	w.poseOk = false
	w.pass(5)
	t.eq(ask(ana, "Dance", "Varal"), "false:DANCE_NOT_NOW", "com o malote não")
	t.eq(table.concat(w.dances, ","), "Pombo,Varal", "duas danças")
	t.eq(ask(ana, "Wear", "Ninja") .. "," .. tostring(w.sys.State(ana).Outfit), "true:nil,nil", "tocar na que está usando tira")
	t.eq(ask(ana, "Wear", "Ninja") .. "," .. w.sys.State(ana).Outfit, "true:nil,Ninja", "e de novo põe")
	t.eq(ask(ana, "Wear", "Vovo") .. " " .. ask(ana, "Wear", "Pombo") .. " " .. ask(ana, "Wear", nil), "false:STORE_NOT_YOURS false:nil false:nil", "a dos outros não, e dança não se veste")
	t.eq(tostring(w.sys.State(ana).Quiet) .. "," .. ask(ana, "Quiet") .. "," .. tostring(w.sys.State(ana).Quiet), "false,true:nil,true", "não mostrar mais hoje")
	w.day += 1
	t.eq(w.sys.State(ana).Quiet, false, "amanhã pode de novo")
	-- não cobra pelo que a pessoa já tem dentro de outro
	t.eq(ask(ana, "Buy", "Pombo") .. " " .. ask(ana, "Buy", "Vovo") .. " " .. ask(ana, "Buy", "Dono") .. " " .. ask(ana, "Buy", "Outfits"), "false:STORE_OWNED true:nil false:STORE_SOON false:STORE_SOON", "o que veio no kit já é dele")

	---------------------------------------------------------------------
	-- o 4x e as malas de dinheiro no servidor
	---------------------------------------------------------------------
	w = world({ cfg = G })
	ana, rui = w.join(1, { Farm = 5, Wallet = 70 }), w.join(2)
	w.sys.OnLoaded(ana)
	t.eq(ask(ana, "Buy", "Money4"), "false:STORE_STEP", "o 4x sem o 2x: um degrau por vez")
	pass(ana, "Money")
	pass(ana, "Train")
	t.eq(ask(ana, "Buy", "Money4") .. " " .. ask(ana, "Buy", "Money"), "true:nil false:STORE_OWNED", "com o 2x, o 4x abre; o 2x não se vende de novo")
	t.eq(w.prompts[#w.prompts], "1:Pass:" .. G.Items.Money4.Id, "o número do 4x")
	w.owns["1:" .. G.Items.Money4.Id], w.owns["1:" .. G.Items.Train4.Id], w.owns["2:" .. G.Items.Money4.Id] = true, true, true
	w.sys.OnPass(ana, G.Items.Money4.Id, true)
	w.sys.OnPass(ana, G.Items.Train4.Id, true)
	w.sys.OnPass(rui, G.Items.Money4.Id, true)
	t.eq(w.sys.Times(ana, "Rob") .. "," .. w.sys.Times(ana, "Farm") .. "," .. w.sys.Times(ana, "Train") .. "," .. w.sys.Times(rui, "Farm"), "4,4,4,4", "quatro vezes, com ou sem o 2x")
	t.eq(ask(ana, "Buy", "Money4") .. " " .. ask(rui, "Buy", "Money"), "false:STORE_OWNED false:STORE_OWNED", "quem tem o 4x não compra mais nada desse assunto")

	-- a mala: o valor é o do servidor, com os passes, e o recibo vale uma vez
	local rate = Config.Farm.Income
	local function cash(id, key, purchase)
		return w.sys.Receipt({ PlayerId = id, ProductId = G.Items[key].Id, PurchaseId = purchase })
	end
	local wallet = function() return w.players[1].profile.Data.Wallet end
	t.eq(w.sys.State(ana).Cash.Cash1, rate[5] * 1200 * 4, "a cartela mostra o valor de verdade, com o 4x")
	t.eq(ask(ana, "Buy", "Cash1"), "true:nil", "abre a compra")
	t.check(cash(1, "Cash1", "d1") and cash(1, "Cash1", "d1"), "confirmada, e de novo se o Roblox perguntar")
	t.eq(wallet(), 70 + rate[5] * 1200 * 4, "o dinheiro entrou uma vez")
	t.eq(table.concat(w.cash, " "), "1:" .. rate[5] * 1200 * 4, "e a pessoa vê uma vez")
	-- viu, e subiu de nível no meio da compra: recebe mais
	local had = wallet()
	ask(ana, "Buy", "Cash2")
	w.players[1].profile.Data.Farm = 6
	cash(1, "Cash2", "d2")
	t.eq(wallet() - had, rate[6] * 5400 * 4, "subiu de nível no meio: recebe pelo nível novo")
	-- viu com os passes, e o servidor caiu: na volta o Roblox ainda não respondeu sobre eles
	had = wallet()
	ask(ana, "Buy", "Cash3")
	w.pass(1)
	local kept4 = w.players[1].profile.Data
	t.eq(kept4.Store.Seen.Cash3, rate[6] * 14400 * 4, "o valor visto fica no save")
	w.sys.Remove(ana)
	ana = w.join(1, kept4)
	w.owns = {}
	t.check(cash(1, "Cash3", "d3"), "o recibo que ficou para trás")
	t.eq(wallet() - had, rate[6] * 14400 * 4, "nunca menos do que viu")
	-- desistiu da compra: o valor prometido não fica guardado
	ask(ana, "Buy", "Cash1")
	w.sys.OnProduct(ana, G.Items.Cash1.Id, false)
	t.eq(Rules.Seen(w.players[1].profile.Data, "Cash1"), 0, "desistiu: nada prometido")
	-- acabou de entrar, com o recibo de uma compra feita fora do jogo: espera o Roblox dizer os passes
	w = world({ cfg = G })
	w.owns["1:" .. G.Items.Money.Id] = true
	ana = w.join(1, { Farm = 5 })
	table.insert(w.tasks, { at = 3, fn = function() w.sys.OnLoaded(ana) end })
	t.check(cash(1, "Cash1", "e1"), "confirmada")
	t.eq(w.players[1].profile.Data.Wallet, rate[5] * 1200 * 2, "a conta esperou o 2x dela")
	-- sem gravar não confirma; depois grava e paga uma vez só
	w = world({ cfg = G, saveOk = false })
	ana = w.join(1, { Farm = 1, Wallet = 5 })
	w.sys.OnLoaded(ana)
	t.check(not cash(1, "Cash1", "f1") and not cash(1, "Cash1", "f1"), "sem gravar não confirma")
	w.saveOk = true
	t.check(cash(1, "Cash1", "f1"), "agora sim")
	t.eq(w.players[1].profile.Data.Wallet, 5 + rate[G.CashFloor] * 1200, "pagou uma vez, e quem está no começo tem o piso")
	-- a festa não entra na conta
	w = world({ cfg = G })
	ana = w.join(1, { Farm = 5 })
	w.sys.OnLoaded(ana)
	w.sys.OnReady(ana)
	cash(1, "Party", "g0")
	t.eq(w.sys.PartyTimes(ana, "Farm") .. "," .. w.sys.State(ana).Cash.Cash1, "2," .. rate[5] * 1200, "com a festa rolando, o valor é o de sempre")
	-- o turbo cheio não se vende
	w.players[1].profile.Data.Store.Turbo = G.Items.Turbo.Max
	t.eq(ask(ana, "Buy", "Turbo"), "false:TURBO_FULL", "não cabe mais: ninguém paga por nada")
	t.eq(ask(ana, "Buy", "Gift_Money"), "false:STORE_FAILED", "presente se pede dizendo para quem")
	-- o dinheiro comprado só mexe na carteira: nada de coroa, semana, missão ou álbum
	local source = t.readFile("avenida/src/ServerScriptService/Game/Store.luau") .. t.readFile("avenida/src/ServerScriptService/Game/StoreGifts.luau")
	for _, name in { "Ranking", "Crown", "Missions", "Album", "Trophies", "Stats" } do
		t.check(string.find(source, "Registry." .. name, 1, true) == nil, "a loja não fala com o " .. name)
	end

	-- sem número no Config, nada disso existe
	local bare = table.clone(T)
	bare.Items = {}
	for key, item in T.Items do
		bare.Items[key] = table.clone(item)
		if item.Over or item.Minutes or item.GiftOf then
			bare.Items[key].Id = 0
		end
	end
	w = world({ cfg = bare })
	ana = w.join(1)
	w.sys.OnLoaded(ana)
	pass(ana, "Money")
	t.eq(ask(ana, "Buy", "Money4") .. " " .. ask(ana, "Buy", "Cash1") .. " " .. ask(ana, "Gift", "Money", 2) .. " " .. ask(ana, "Who", "Money"), "false:STORE_SOON false:STORE_SOON false:STORE_SOON false:STORE_SOON", "Id 0 não se vende nem se dá")
	t.eq(tostring(next(w.sys.State(ana).Cash)), "nil", "nem aparece")

	-- tudo desligado: ninguém pergunta nada ao Roblox
	w = world({ cfg = shut })
	ana = w.join(1)
	w.sys.OnLoaded(ana)
	t.eq(w.asks, 0, "sem ID, sem pergunta")
	t.eq(ask(ana, "Buy", "Vip"), "false:STORE_SOON", "nem venda")
	t.check(w.sys.Receipt({ PlayerId = 1, ProductId = 0, PurchaseId = "x" }) == false, "nem recibo")

	---------------------------------------------------------------------
	-- o prêmio do jogo (Kind "Prize", a Praça do mês): ninguém compra, é de quem o save diz
	---------------------------------------------------------------------
	w = world({ cfg = T })
	ana, rui = w.join(1, { Plaza = { Own = { Penas = true, Money = true } } }), w.join(2)
	w.sys.OnLoaded(ana)
	w.sys.OnLoaded(rui)
	t.check(w.sys.Has(ana, "Penas") and not w.sys.Has(ana, "Money") and not w.sys.Has(rui, "Penas"), "na entrada, o que ele já ganhou; um passe nunca vem do save")
	t.eq(tostring(w.sys.State(ana).Outfit) .. ask(ana, "Wear", "Penas") .. tostring(w.sys.State(ana).Outfit), "niltrue:nilPenas", "veste quando quiser")
	t.eq(ask(ana, "Wear", "Penas") .. tostring(w.sys.State(ana).Outfit), "true:nilnil", "e tira")
	t.eq(ask(rui, "Wear", "Penas") .. " " .. ask(rui, "Buy", "Penas"), "false:STORE_NOT_YOURS false:STORE_SOON", "quem não ganhou não veste nem compra")
	t.eq(#w.prompts, 0, "nenhuma janela de compra")
	local before = w.dressed
	w.sys.Win(rui, "Penas")
	t.check(w.sys.State(rui).Outfit == "Penas" and w.dressed > before and w.sys.State(rui).Own.Penas, "ganhou agora: já sai com ela")
	w = world({ cfg = T })
	ana = w.join(1)
	pass(ana, "Vovo")
	t.eq(w.sys.State(ana).Outfit, "Vovo", "comprou a da vovó")
	w.sys.Win(ana, "Penas")
	t.check(w.sys.State(ana).Outfit == "Vovo" and w.sys.Has(ana, "Penas"), "quem está com outra fantasia continua com ela, e o prêmio é dele")
	w.sys.Win(ana, "Money")
	w.sys.Win(ana, "NaoExiste")
	w.sys.Win({ UserId = 99 }, "Penas")
	t.check(not w.sys.Has(ana, "Money"), "só prêmio se ganha assim")
end
