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
	local names = {}
	for key in C.Items do
		table.insert(names, key)
	end
	table.sort(names)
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
	t.eq(keys(Rules.Pages(C)), "Forte=Kit,Money,Train,Turbo,Party Estilo=Vip,Skate,Outfits,Dances,Trails", "a LOJA mostra tudo o que existe no Roblox, em duas páginas")
	local approved = { -- os preços que o dono aprovou (os três primeiros em 23/12/2026, os outros em 24/12/2026)
		Vip = 149, Skate = 99, Party = 49, Private = 49, Money = 199, Train = 149, Turbo = 29, Kit = 79, DancePack = 129, Britadeira = 49, Sanfona = 49,
		Pombo = 49, Posto = 49, Vovo = 69, Ninja = 69, Caramelo = 69, Rabiola = 39, Troco = 39,
	}
	local seenId = {}
	for _, key in names do
		local item = C.Items[key]
		t.eq(item.Price, approved[key], key .. ": o preço que o dono aprovou")
		if item.Kind == "Pass" or item.Kind == "Product" then
			t.check(Rules.ForSale(C, key), key .. " tem ID: publicar com Id = 0 fecharia a venda")
			t.check(item.Id > 1e8 and item.Id % 1 == 0 and not seenId[item.Id], key .. ": o número de verdade, e só dele")
			seenId[item.Id] = true
		end
	end
	t.eq(keys(Rules.Pages(N)), "Tudo=Vip,Skate,Party", "sem os IDs novos, só as três primeiras, numa página só")
	for _, key in names do
		if N.Items[key].Id == 0 then
			t.check(not Rules.ForSale(N, key), key .. " sem ID: invisível")
		end
	end
	t.eq(
		keys(Rules.Pages(T)),
		"Forte=Kit,Money,Train,Turbo,Party Estilo=Vip,Skate,Outfits,Dances,Trails,Private",
		"com tudo criado, duas páginas"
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
		for _, power in { "Damage", "Shield", "Wallet", "Parts", "Weapon", "Chance", "Random" } do
			t.eq(tostring(item[power]), "nil", key .. " não dá " .. power)
		end
		t.check((item.Rob or 1) <= 2 and (item.Farm or 1) <= 2 and (item.Train or 1) <= 2 and (item.Speed or 1) <= 2, key .. ": no máximo o dobro")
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
			asks = 0, askFails = 0, now = 0, tasks = {}, poseOk = true, allow = true, bought = {}, over = 0, dressed = 0, dances = {}, speeds = {}, free = true, day = 9,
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
