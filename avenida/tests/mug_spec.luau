-- A foto da delegacia (Shared/MugRules): quando ela sai, o crime de cada item e de cada loja nas duas línguas, e onde a letra cai no papelão
return function(t)
	local M = t.require("ReplicatedStorage/Shared/MugRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.MugShot

	local bag = { Kind = "loot", ShopId = "Pastelaria", Item = "Coxinha", Amount = 100 }
	t.eq(M.May("police", bag, 10, nil), true)
	t.eq(M.May("guard", bag, 10, nil), true)
	t.eq(M.May(nil, bag, 10, nil), false, "derrubado por outro jogador: sem foto")
	t.eq(M.May("police", nil, 10, nil), false, "sem malote: sem foto")
	t.eq(M.May("police", { Kind = "shop", ShopId = "Posto", Amount = 0 }, 10, nil), false)
	t.eq(M.May("police", bag, 10 + C.Every - 1, 10), false, "cedo demais")
	t.eq(M.May("police", bag, 10 + C.Every, 10), true)
	t.check(C.Every >= 120, "no máximo uma a cada poucos minutos")
	t.check(C.Wait + C.Life + C.Out < Config.Combat.KnockTime, "a foto sai da tela antes de a pessoa levantar")

	-- um crime para cada item que existe nas vitrines e para cada loja, curto o bastante para o papelão
	local wanted, seen = { CRIME_COFRE = true, CRIME_NADA = true }, { pt = {}, en = {} }
	for key in Strings.pt do
		local item = string.match(key, "^ITEM_(%w+)$")
		if item then
			wanted["CRIME_" .. item] = true
			t.eq(M.Crime({ Kind = "loot", Item = item }), "CRIME_" .. item)
		end
	end
	for _, list in { Config.Shops, Config.SmallShops } do
		for id, def in list do
			if type(def) == "table" and def.Enabled ~= false then
				wanted["CRIME_" .. id] = true
				t.eq(M.Crime({ Kind = "shop", ShopId = id }), "CRIME_" .. id)
			end
		end
	end
	wanted.CRIME_MuseuSol = true
	t.eq(M.Crime({ Kind = "invasion" }), "CRIME_COFRE")
	t.eq(M.Crime({ Kind = "???" }), "CRIME_NADA")
	for _, lang in { "pt", "en" } do
		for key in wanted do
			local text = Strings[lang][key]
			t.check(type(text) == "string", lang .. ": falta " .. key)
			t.check(#text <= 40, lang .. ": comprido demais: " .. text)
			t.check(seen[lang][text] == nil, lang .. ": crime repetido: " .. text)
			seen[lang][text] = true
		end
		for key in Strings[lang] do
			t.check(string.sub(key, 1, 6) ~= "CRIME_" or wanted[key], "crime de coisa que não existe: " .. key)
		end
	end

	t.eq(M.Tall(5.5), 11, "o boneco padrão tem 11 coxinhas")
	t.eq(M.Tall(0), 1)
	-- a projeção: o meio da câmera é o meio da foto; mais para cima, menos y
	local x, y = M.Project(0, 0, 10, 24, 1.4)
	t.eq(x, 0.5)
	t.eq(y, 0.5)
	local half = 10 * math.tan(math.rad(12))
	x, y = M.Project(half * 1.4, half, 10, 24, 1.4)
	t.check(math.abs(x - 1) < 1e-9 and math.abs(y) < 1e-9, "a ponta da foto")
end
