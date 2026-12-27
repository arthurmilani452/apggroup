-- As armas raras: as regras (Shared/ArmRules) e o servidor (Game/RareArms) com o save e o sorteio de mentira.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/ArmRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local C = Config.RareArms

	-- a lista: oito, cada uma de um lugar que existe e está aberto, para uma arma que se vende; a ordem e os Ids são os combinados
	local ids = {}
	for i, def in C.List do
		table.insert(ids, def.Id)
		local shop, weapon = ShopBook.Any(def.Shop), Config.Weapons[def.Weapon]
		t.check(shop ~= nil and shop.Zone <= Config.Map.ActiveZones, def.Id .. " sai de um lugar da avenida")
		t.check(weapon ~= nil and weapon.Enabled == true and def.Weapon ~= "Soco", def.Id .. " veste uma arma ligada")
		t.check(C.Odds[def.Rarity] ~= nil and Config.Loot.Glow[def.Rarity] ~= nil, def.Id .. " tem raridade com cor")
		t.eq(R.Number(def.Id), i, "o número dele")
		t.eq(R.From(def.Shop), def, "o lugar leva a ele")
	end
	t.eq(table.concat(ids, " "), "Pastel Picole Brasa Cabra Galaxia Cuco Arara Porco", "a ordem publicada não muda")
	t.eq(R.From("Padaria"), nil, "a Padaria não tem")
	t.eq(R.Def("Nada"), nil, "um que não existe")
	t.eq(#R.Of("Chinelo"), 2, "o chinelo tem dois")
	t.eq(#R.Of("Soco"), 0, "o soco não tem")

	local ids_ = { rara_1 = "p", rara_2 = "", chinelo = "c", taco_madeira = "t" }
	t.eq(R.Picture(ids_, "Pastel", "chinelo"), "p", "a figurinha do raro")
	t.eq(R.Picture(ids_, "Picole", "taco_madeira"), "t", "sem ela enviada, a da arma")
	t.eq(R.Picture(ids_, nil, "chinelo"), "c", "sem visual, a da arma")
	t.eq(R.Picture(ids_, "Pastel", "nada"), "p", "não depende da comum")

	-- a chance: nunca desce, começa na combinada e chega à certeza na hora combinada; o mais raro demora mais
	local mean = {}
	for rarity, odds in C.Odds do
		local last, left, sum = 0, 1, 0
		for n = 1, odds.Sure do
			local p = R.Chance(rarity, n)
			t.check(p >= last and p <= 1, rarity .. ": a chance não desce")
			sum += n * left * p
			left *= 1 - p
			last = p
		end
		t.eq(R.Chance(rarity, 1), odds.Chance, rarity .. ": a primeira")
		t.eq(last, 1, rarity .. ": a certeza")
		mean[rarity] = sum
	end
	t.check(mean.Raro > 6 and mean.Raro < 11, "um raro leva umas " .. mean.Raro .. " entregas")
	t.check(mean.Epico > 13 and mean.Epico < 22, "um épico, " .. mean.Epico)
	t.check(mean.Lendario > 27 and mean.Lendario < 44, "um lendário, " .. mean.Lendario)

	-- que malote conta
	t.check(R.Counts({ Kind = "shop", ShopId = "Pastelaria" }), "o do caixa")
	t.check(R.Counts({ Kind = "loot", ShopId = "Pastelaria" }), "o item da vitrine")
	t.check(R.Counts({ Kind = "shop", Plain = true, Rival = -101 }), "o saco tomado do rival")
	t.check(not R.Counts({ Kind = "shop", Plain = true }), "o troco da cadeia não")
	t.check(not R.Counts({ Kind = "invasion" }), "o cofre dos outros não")

	-- o save torto vira direito; o que esta versão não conhece fica guardado
	local odd = R.Clean({ Own = { Pastel = true, Futuro = true, Brasa = 1 }, On = { Chinelo = "Pastel", Pistola = "Pastel", TacoMadeira = "Picole" }, Miss = { Pastel = 4, Cabra = 7.9, Cuco = -2, Porco = 0 / 0 } })
	t.check(odd.Own.Pastel and odd.Own.Futuro and not odd.Own.Brasa, "só o que é mesmo dele")
	t.eq(odd.On.Chinelo, "Pastel", "o que está usando")
	t.eq(odd.On.Pistola, nil, "um visual não veste outra arma")
	t.eq(odd.On.TacoMadeira, nil, "nem o que não é dele")
	t.eq(odd.Miss.Pastel, nil, "o que já saiu não conta mais")
	t.eq(odd.Miss.Cabra, 7, "a conta sem fração")
	t.eq(odd.Miss.Cuco, nil, "nem conta negativa")
	t.eq(odd.Miss.Porco, nil, "nem conta quebrada")
	t.eq(next(R.Clean(nil).Own), nil, "sem save, vazio")

	-- as entregas: conta, e na certeza sai mesmo com o pior sorteio
	local save = R.Clean(nil)
	for n = 1, C.Odds.Raro.Sure - 1 do
		local news = R.Roll(save, "Pastelaria", 0.9999)
		t.check(news ~= nil and not news.Won and news.Have == n and news.Need == C.Odds.Raro.Sure, "a entrega " .. n)
	end
	t.eq(R.Roll(save, "Padaria", 0), nil, "de onde não sai nada")
	local last = R.Roll(save, "Pastelaria", 0.9999)
	t.check(last ~= nil and last.Won and save.Own.Pastel and save.On.Chinelo == "Pastel" and save.Miss.Pastel == nil, "na certeza sai, e já veste")
	t.eq(R.Roll(save, "Pastelaria", 0), nil, "uma vez só")
	t.eq(R.Worn(save, "Chinelo").Model, "RaraPastel", "a cara de agora")
	t.eq(R.Worn(save, "Pistola"), nil, "as outras, a de sempre")
	t.eq(R.Worn(nil, "Chinelo"), nil, "sem save, a de sempre")
	t.check(not R.Wear(save, "Chinelo", "Brasa") and save.On.Chinelo == "Pastel", "não veste o que não tem")
	t.check(not R.Wear(save, "Pistola", "Pastel"), "nem na arma errada")
	t.check(not R.Wear(save, "Soco", ""), "nem no soco")
	t.check(R.Wear(save, "Chinelo", "") and R.Worn(save, "Chinelo") == nil, "volta à de sempre")
	t.check(R.Wear(save, "Chinelo", "Pastel") and R.Worn(save, "Chinelo").Id == "Pastel", "e veste de novo")

	-- o servidor ---------------------------------------------------------------------------------------------------------------
	local RareArms = t.require("ServerScriptService/Game/RareArms")
	local data: any, dice, notes = { Arms = nil }, 0.9, {}
	local allow, open, ready, owns = true, true, true, false
	local system = RareArms.Make({
		Ready = function()
			return ready
		end,
		Save = function(_, new)
			if not open then
				return nil
			end
			data.Arms = new or data.Arms
			return data.Arms or {}
		end,
		Owns = function(_, weapon)
			return owns and weapon == "Pistola"
		end,
		Random = function()
			return dice
		end,
		Allow = function()
			return allow
		end,
		Dress = function()
			table.insert(notes, "veste")
		end,
		Push = function()
			table.insert(notes, "estado")
		end,
		Log = function(_, event, value, fields)
			table.insert(notes, event .. " " .. value .. " " .. fields.arma)
		end,
	})
	local bag = { Kind = "loot", ShopId = "Joalheria", Item = "Anel" }
	ready = false
	t.check(system.OnDelivered("ana", bag) == nil and data.Arms == nil, "na lição, nada sai nem conta")
	ready = true
	local first = system.OnDelivered("ana", bag)
	t.check(first ~= nil and first.Id == "Arara" and not first.Won and first.Have == 1 and first.Need == 60, "a primeira da Joalheria")
	t.eq(data.Arms.Miss.Arara, 1, "guardada")
	t.eq(#notes, 0, "sem barulho")
	t.eq(first.Buy, nil, "não saiu: nada a comprar")
	dice = 0
	local won = system.OnDelivered("ana", bag)
	t.check(won ~= nil and won.Won and won.Have == 2, "saiu na segunda")
	t.eq(won.Buy, "Pistola", "sem a pistola, o aviso diz o que comprar")
	t.eq(table.concat(notes, ", "), "veste, arma_rara 2 Arara", "a arma muda na mão e o painel fica sabendo")
	t.eq(system.Worn("ana", "Pistola").Model, "RaraArara", "o Combat pergunta")
	t.eq(system.OnDelivered("ana", { Kind = "invasion", ShopId = nil }), nil, "o de uma casa não")
	table.clear(notes)
	t.check(system.Wear("ana", "Pistola", "") and system.Worn("ana", "Pistola") == nil, "tira")
	t.eq(table.concat(notes, ", "), "veste, estado", "e a tela sabe")
	t.check(not system.Wear("ana", "Pistola", "Porco") and not system.Wear("ana", {}, 5) and not system.Wear("ana", nil, nil), "pedido torto")
	allow = false
	t.check(not system.Wear("ana", "Pistola", "Arara"), "pedidos demais")
	allow, open = true, false
	t.check(not system.Wear("ana", "Pistola", "Arara") and system.OnDelivered("ana", bag) == nil, "sem save que grave, nada")
	open, owns, data.Arms = true, true, nil
	t.check(system.OnDelivered("ana", bag).Won and system.OnDelivered("ana", bag) == nil and data.Arms.On.Pistola == "Arara", "com a pistola, já veste")
	data.Arms = nil
	t.eq(system.OnDelivered("ana", bag).Buy, nil, "e não há nada a comprar")
end
