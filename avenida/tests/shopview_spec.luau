return function(t)
	local v = t.require("ReplicatedStorage/Shared/ShopView")
	local config = t.require("ReplicatedStorage/Shared/Config")
	local strings = t.require("ReplicatedStorage/Shared/Strings")
	local profile = { Wallet = 0, Parts = 0, Weapons = { Soco = 1 }, Blueprints = {} }
	local function expect(id, text, enabled, missing, plan)
		local view = v.Action(profile, "Weapon", id)
		t.eq(strings.pt[view.Key]:gsub("{n}", tostring(view.Missing)), text, "texto de " .. id)
		t.check(type(strings.en[view.Key]) == "string", "tradução " .. view.Key)
		t.eq(view.Enabled, enabled, "ação disponível")
		t.eq(view.Missing, missing or 0, "diferença")
		t.eq(view.Plan, plan, "linha da planta")
	end
	local price = config.Weapons.PeDeCabra.Price
	profile.Wallet = price - 17
	expect("PeDeCabra", "Faltam $17", false, 17, "SHOP_PLAN_HINT")
	profile.Blueprints.PeDeCabra = true
	expect("PeDeCabra", "Faltam $17", false, 17, "SHOP_PLAN_OK")
	profile.Wallet = price
	expect("PeDeCabra", "COMPRAR", true, nil, "SHOP_PLAN_OK")
	profile.Blueprints.PeDeCabra = nil
	expect("PeDeCabra", "Falta a Planta", false, nil, "SHOP_PLAN_HINT")
	expect("Chinelo", "COMPRAR", true)
	profile.Weapons.PeDeCabra = 1
	local cost = v.Action(profile, "Weapon", "PeDeCabra")
	expect("PeDeCabra", "Faltam " .. cost.Parts .. " Peças", false, cost.Parts)
	profile.Parts = cost.Parts
	expect("PeDeCabra", "SUBIR ESTRELA", true)
	t.eq(cost.Kind, "Star", "troca de ação")
	profile.Weapons.PeDeCabra = config.Stars.MaxTest
	expect("PeDeCabra", "No máximo", false)
	t.eq(v.Action(profile, "Decoder", "Raro").Key, "SHOP_ONLY_HEIST", "sem preço")
	t.eq(v.Action(profile, "Piston", "Ferro").Enabled, true, "pistão")
	t.eq(v.Delta(3, 0.7, 0.4), 1, "menos espera é melhor")
	t.eq(v.Delta(1, 8, 5), -1, "menos dano é pior")
	t.eq(v.Delta(2, 6, 6), 0, "sem diferença")
	t.check(v.Stats(profile, "Soco", true)[1] > v.Stats(profile, "Soco", false)[1], "prevê a próxima estrela")
	t.eq(profile.Weapons.Soco, 1, "não muda o perfil")
end
