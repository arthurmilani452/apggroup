-- A loja de Robux: as regras puras (o que está à venda, o recibo, o estilo do skate), o Config, os textos e o servidor com um mundo falso
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Rules = t.require("ReplicatedStorage/Shared/StoreRules")
	local C = Config.Store

	-- a tabela com IDs de mentira: a de verdade só ganha ID quando o dono criar os itens no Roblox
	local S = table.clone(C)
	S.Items = {}
	for key, item in C.Items do
		S.Items[key] = table.clone(item)
	end
	S.Items.Vip.Id, S.Items.Skate.Id, S.Items.Party.Id, S.Items.Private.On = 101, 102, 201, true

	---------------------------------------------------------------------
	-- o que está à venda
	---------------------------------------------------------------------
	t.eq(table.concat(C.Order, ","), "Vip,Skate,Party,Private", "as quatro que o dono aprovou, e só elas")
	t.eq(C.Items.Vip.Price .. "," .. C.Items.Skate.Price .. "," .. C.Items.Party.Price .. "," .. C.Items.Private.Price, "149,99,49,49", "os preços aprovados")
	t.check(Rules.ForSale(C, "Vip") and Rules.ForSale(C, "Skate") and Rules.ForSale(C, "Party"), "os três itens criados no Roblox têm ID: publicar com Id = 0 fecharia a LOJA")
	t.eq(C.Items.Vip.Kind .. "," .. C.Items.Skate.Kind .. "," .. C.Items.Party.Kind .. "," .. C.Items.Private.Kind, "Pass,Pass,Product,Page", "passe, passe, produto e página")
	t.check(Rules.ForSale(S, "Vip") and Rules.ForSale(S, "Party") and Rules.ForSale(S, "Private"), "com ID está à venda")
	t.check(not Rules.ForSale(S, "Moto") and not Rules.ForSale(S, nil) and not Rules.ForSale(nil, "Vip"), "o que não existe não está à venda")
	local shut = { Order = C.Order, Items = { Vip = { Kind = "Pass", Id = 0 }, Skate = { Kind = "Pass", Id = -3 }, Party = { Kind = "Product", Id = 1.5 }, Private = { Kind = "Page", On = false } } }
	for _, key in C.Order do
		t.check(not Rules.ForSale(shut, key), key .. " sem ID de verdade não está à venda")
	end
	t.check(Rules.Open(S) and not Rules.Open(shut), "a LOJA só abre com alguma coisa à venda")
	t.eq(Rules.ById(S, "Pass", 102), "Skate", "o passe pelo número")
	t.eq(Rules.ById(S, "Product", 201), "Party", "o produto pelo número")
	t.eq(tostring(Rules.ById(S, "Product", 101)), "nil", "o número de um passe não é um produto")
	t.eq(tostring(Rules.ById(shut, "Pass", 0)), "nil", "ID 0 não casa com nada")

	---------------------------------------------------------------------
	-- nada do que se vende mexe no jogo: só visual
	---------------------------------------------------------------------
	for key, item in C.Items do
		for _, power in { "Money", "Speed", "Damage", "Shield", "Bonus", "Wallet", "Parts", "Chance" } do
			t.eq(tostring(item[power]), "nil", key .. " não dá " .. power)
		end
	end

	---------------------------------------------------------------------
	-- o recibo da festa: uma vez só
	---------------------------------------------------------------------
	local data = {}
	t.check(not Rules.HasReceipt(data, "a"), "save sem o campo: nada comprado")
	t.check(Rules.AddParty(S, data, "a"), "o primeiro entra")
	t.eq(data.Store.Owed, 1, "uma festa a dar")
	t.check(Rules.HasReceipt(data, "a") and not Rules.HasReceipt(data, "b"), "guardou o número da compra")
	t.check(not Rules.AddParty(S, data, "a"), "o mesmo recibo de novo não dá outra festa")
	t.eq(data.Store.Owed, 1, "e a conta fica como estava")
	t.check(not Rules.AddParty(S, data, "") and not Rules.AddParty(S, data, nil), "recibo sem número não entra")
	t.check(Rules.AddParty(S, data, "b"), "outra compra, outra festa")
	t.check(Rules.TakeParty(data) and Rules.TakeParty(data) and not Rules.TakeParty(data), "saem as duas, e mais nenhuma")
	t.check(Rules.HasReceipt(data, "a"), "o recibo fica depois da festa")
	for i = 1, S.Items.Party.Keep + 5 do
		Rules.AddParty(S, data, "n" .. i)
	end
	t.eq(#data.Store.Receipts, S.Items.Party.Keep, "a lista de recibos tem tamanho")
	t.check(Rules.HasReceipt(data, "n" .. S.Items.Party.Keep + 5) and not Rules.HasReceipt(data, "a"), "saem os mais velhos")
	local broken = { Store = { Owed = 0 / 0, Receipts = "x", Style = 7 } }
	t.eq(Rules.Owed(broken), 0, "save estragado não deve festa")
	t.check(Rules.AddParty(S, broken, "z") and broken.Store.Owed == 1, "e a compra nova entra mesmo assim")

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

	---------------------------------------------------------------------
	-- textos nos dois idiomas
	---------------------------------------------------------------------
	for _, key in C.Order do
		for _, part in { "STORE_" .. key, "STORE_" .. key .. "_WHAT" } do
			t.check(type(Strings.pt[part]) == "string" and type(Strings.en[part]) == "string", "falta " .. part)
		end
	end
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
			asks = 0, askFails = 0, now = 0, tasks = {}, poseOk = true, allow = true,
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
			Prompt = function(player, kind, id) table.insert(w.prompts, player.UserId .. ":" .. kind .. ":" .. id) end,
			Allow = function() return w.allow end,
			Changed = function() w.changed += 1 end,
			Granted = function(player, key) table.insert(w.granted, player.UserId .. ":" .. key) end,
			Party = w.party or function(player, seconds) table.insert(w.parties, player.UserId .. ":" .. seconds) end,
			Notify = function(player, key) table.insert(w.notices, player.UserId .. ":" .. key) end,
			Pose = function() if w.poseOk then w.poses += 1 end return w.poseOk end,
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
	w.pass(500)
	t.eq(#w.parties, 1, "sem outra festa")

	-- o save falhou: não confirma, não faz festa; na volta confirma e faz uma só
	w = world({ saveOk = false })
	w.join(1)
	t.check(buy(w, 1, "x1") == false, "sem gravar não confirma")
	t.eq(#w.parties, 0, "nem faz a festa")
	t.check(buy(w, 1, "x1") == false, "ainda sem gravar: continua sem confirmar, mesmo com o recibo na memória")
	w.saveOk = true
	t.check(buy(w, 1, "x1") == true, "agora sim")
	w.pass(500)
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
	w.pass(500)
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
	w.pass(500)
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
	w.pass(500)
	t.eq(w.asks, asked, "saiu: parou de perguntar")

	-- comprou na hora: o servidor confere com o Roblox, não com o aviso
	w = world()
	ana = w.join(1)
	w.sys.OnPass(ana, 101, true)
	t.eq(#w.granted, 0, "aviso de compra sem o passe de verdade não dá nada")
	w.pass(500)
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

	-- tudo desligado (como está hoje): ninguém pergunta nada ao Roblox
	w = world({ cfg = shut })
	ana = w.join(1)
	w.sys.OnLoaded(ana)
	t.eq(w.asks, 0, "sem ID, sem pergunta")
	t.eq(ask(ana, "Buy", "Vip"), "false:STORE_SOON", "nem venda")
	t.check(w.sys.Receipt({ PlayerId = 1, ProductId = 0, PurchaseId = "x" }) == false, "nem recibo")
end
