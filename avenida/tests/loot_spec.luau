-- Itens das vitrines com raridade (parte D, Task 4): as contas puras (tempo de segurar, valor, o Lendário da rodada, pegar uma vez)
return function(t)
	local LR = t.require("ReplicatedStorage/Shared/LootRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Spots = t.require("ReplicatedStorage/Shared/LootSpots")

	-- Config.Loot
	local L = Config.Loot
	t.eq(L.LegendaryChance, 0.2)
	t.eq(L.Hold.Comum, 1.5)
	t.eq(L.Hold.Raro, 2.5)
	t.eq(L.Hold.Epico, 4)
	t.eq(L.Value.Lendario, 12)
	t.eq(L.Glow.Lendario[2], 200, "brilho dourado")

	-- segurar e valor
	t.eq(LR.Hold("Lendario"), 6)
	t.eq(LR.Hold("Comum"), 1.5)
	t.eq(LR.Value(60, "Comum"), 30)
	t.eq(LR.Value(60, "Raro"), 90)
	t.eq(LR.Value(40000, "Lendario"), 480000)
	t.eq(LR.Value(1500, "Epico"), 6000)
	t.eq(LR.Value(1, "Comum"), 0, "arredonda para baixo")

	-- o sorteio do Lendário: o mesmo para a mesma rodada e loja
	for index = 1, 50 do
		t.eq(LR.Roll(index, "Posto"), LR.Roll(index, "Posto"), "Roll determinístico")
	end
	local hits, total = 0, 10000
	for index = 1, total do
		if LR.Roll(index, "Pastelaria") then
			hits += 1
		end
	end
	local rate = hits / total
	t.check(rate >= 0.18 and rate <= 0.22, "taxa do Lendário perto de 20%: " .. rate)
	local differ = false
	for index = 1, 200 do
		if LR.Roll(index, "Pastelaria") ~= LR.Roll(index, "Quiosque") then
			differ = true
		end
	end
	t.check(differ, "lojas diferentes não sorteiam todas iguais")

	-- o estado de uma rodada: acha uma rodada com Lendário e uma sem, na Pastelaria
	local with, without
	for index = 1, 200 do
		if LR.Roll(index, "Pastelaria") then
			with = with or index
		else
			without = without or index
		end
	end
	t.check(with ~= nil and without ~= nil)
	local legSlot, comSlot
	for _, spot in Spots do
		if spot.ShopId == "Pastelaria" then
			if spot.Rarity == "Lendario" then
				legSlot = spot.Slot
			elseif spot.Rarity == "Comum" then
				comSlot = spot.Slot
			end
		end
	end
	t.check(legSlot ~= nil and comSlot ~= nil, "a Pastelaria tem Lendário e Comum")

	local s = LR.New(without, Spots)
	t.check(not LR.CanTake(s, "Pastelaria", legSlot), "Lendário sem sorteio não pode ser pego")
	t.eq(LR.Take(s, "Pastelaria", legSlot), false, "Take recusa o Lendário ausente")
	t.check(LR.CanTake(s, "Pastelaria", comSlot), "o Comum pode")
	t.check(LR.Take(s, "Pastelaria", comSlot), "1º Take")
	t.eq(LR.Take(s, "Pastelaria", comSlot), false, "item já pego devolve false")
	t.check(not LR.CanTake(s, "Pastelaria", comSlot))
	t.check(LR.CanTake(s, "Quiosque", 1), "outra loja não muda")
	t.eq(LR.CanTake(s, "Pastelaria", 99), false, "lugar que não existe")
	t.eq(LR.CanTake(s, "Nenhuma", 1), false, "loja que não existe")

	local s2 = LR.New(with, Spots)
	t.check(LR.Take(s2, "Pastelaria", legSlot), "com sorteio o Lendário pode ser pego")
	t.eq(LR.Take(s2, "Pastelaria", legSlot), false, "e só uma vez")
	t.check(LR.IsLive(s2, "Pastelaria", legSlot) == false, "pego: não está na vitrine")
	t.check(LR.IsLive(LR.New(with, Spots), "Pastelaria", legSlot), "rodada nova: de volta")
	t.check(not LR.IsLive(s, "Pastelaria", legSlot), "Lendário ausente não está na vitrine")

	-- a polícia devolve o item (parte C, Task 5): Restore só vale na rodada do item e com ele pego
	local rs = LR.New(with, Spots)
	local round = rs.Index
	t.eq(LR.Restore(rs, "Pastelaria", comSlot, round), false, "item que ninguém pegou: nada a devolver")
	t.check(LR.Take(rs, "Pastelaria", comSlot), "pego")
	t.check(not LR.CanTake(rs, "Pastelaria", comSlot), "pego não pode de novo")
	t.eq(LR.Restore(rs, "Pastelaria", comSlot, round + 1), false, "recuperado na rodada errada (a seguinte)")
	t.eq(LR.Restore(rs, "Pastelaria", comSlot, round - 1), false, "recuperado na rodada errada (a anterior)")
	t.eq(LR.Restore(rs, "Pastelaria", comSlot, nil :: any), false, "sem rodada no registro: não volta")
	t.check(not LR.CanTake(rs, "Pastelaria", comSlot), "a rodada errada não devolveu nada")
	t.check(LR.Restore(rs, "Pastelaria", comSlot, round), "na mesma rodada devolve true")
	t.check(LR.CanTake(rs, "Pastelaria", comSlot), "e o item volta a poder ser pego")
	t.eq(LR.Restore(rs, "Pastelaria", comSlot, round), false, "devolver duas vezes não vale (nada de item em dobro)")
	t.check(LR.Take(rs, "Pastelaria", comSlot), "pego de novo")
	t.eq(LR.Restore(rs, "Pastelaria", 99, round), false, "lugar que não existe")
	t.eq(LR.Restore(rs, "Nenhuma", 1, round), false, "loja que não existe")
	-- o Lendário que não saiu nunca volta (mesmo que o estado diga pego)
	s.Taken["Pastelaria:" .. legSlot] = true
	t.eq(LR.Restore(s, "Pastelaria", legSlot, s.Index), false, "Lendário ausente nunca volta")

	-- os textos
	for lang, strings in { pt = Strings.pt, en = Strings.en } do
		t.check(strings.PROMPT_GRAB and strings.LOOT_LEGENDARY and strings.LOOT_TAKEN, lang .. " textos do item")
		t.check(string.find(strings.LOOT_LEGENDARY, "{shop}", 1, true) ~= nil, lang .. " LOOT_LEGENDARY leva a loja")
		for _, spot in Spots do
			t.check(strings["ITEM_" .. spot.Item] ~= nil, lang .. " ITEM_" .. spot.Item)
		end
	end
end
