return function(t)
	local C = t.require("ReplicatedStorage/Shared/Config")
	local onShop = { Pastelaria = true, Quiosque = true, Posto = true, Eletronicos = true, Joalheria = true }
	local count = 0
	for id, shop in C.Shops do
		count += 1
		t.eq(shop.Enabled, onShop[id] == true, "Enabled da loja " .. id)
		t.check(C.Weapons[shop.Weapon] ~= nil, "arma recomendada " .. id)
		t.check(shop.Start ~= nil and shop.Hold ~= nil and shop.Money ~= nil, "campos " .. id)
		for _, d in shop.Drops do
			t.check(d.Chance > 0 and d.Chance <= 1, "chance " .. id)
			local ok
			if d.Kind == "Decoder" then ok = C.Decoders[d.Id] ~= nil
			elseif d.Kind == "Piston" then ok = C.Pistons[d.Id] ~= nil
			elseif d.Kind == "Blueprint" then ok = C.Weapons[d.Id] ~= nil
			elseif d.Kind == "Parts" then ok = d.Id == "Parts" and d.Chance == 1 and d.Count >= 1
			end
			t.check(ok == true, "drop invalido em " .. id .. ": " .. tostring(d.Id))
		end
	end
	t.eq(count, 8, "8 lojas")
	for _, id in { "Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola" } do
		t.check(C.Weapons[id].Enabled == true, id .. " ligada")
	end
	for _, id in { "LancaRede", "EscopetaEspuma", "BazucaGrana" } do
		t.check(C.Weapons[id].Enabled == false, id .. " desligada")
	end
	local byIndex = {}
	for id, w in C.Weapons do byIndex[w.Index] = id end
	for i = 1, 10 do t.check(byIndex[i] ~= nil, "arma numero " .. i) end
	t.eq(#C.Zones, 8, "8 zonas")
	t.eq(C.Map.PlotRadius, 160)
	t.eq(C.Stars.MaxTest, 3)
	t.eq(C.Stars.MoneyPct, 0.2); t.eq(C.Stars.PartsPerStar, 2)
	t.eq(C.Decoders.Comum.Points, 1); t.eq(C.Pistons.Blindado.Points, 3)
	t.check(type(C.Alarm) == "table", "Config.Alarm existe")
	t.eq(C.Alarm and C.Alarm.Duration, 30, "Alarm.Duration")
	-- "dentro do cercado" exige passar da face de dentro do cercado por pelo menos 1,5 stud (portão por fora não conta)
	t.check(type(C.Plots.FenceInside) == "number" and C.Plots.FenceInside >= 1.5, "Plots.FenceInside >= 1.5")
end
