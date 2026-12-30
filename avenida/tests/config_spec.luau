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
	-- botões de toque no celular deitado (844 x 390): a escala cai ao mínimo e o botão tem de ficar >= 44 pt de altura
	local phone = math.clamp(math.min(844 / C.UI.Scale.RefW, 390 / C.UI.Scale.RefH), C.UI.Scale.Min, C.UI.Scale.Max)
	t.check(C.UI.Attack.Small.Px >= 70, "o botao de atacar no celular nao menor que o pulo (70 pt)")
	t.check(46 * phone * C.UI.Scale.SkipMul >= 44, "Pular no celular com 44 pt ou mais")
	t.check(88 * phone >= 44, "JOGAR no celular com 44 pt ou mais")
	-- o botão dos lugares (PromptUI): o dedo acerta, o texto dá para ler, e cada ação da lista de cores existe nos textos e na paleta das telas
	local P = C.UI.Prompt
	local pt = t.require("ReplicatedStorage/Shared/Strings").pt
	local palette = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/UIKit.luau")
	t.check(P.TouchPx >= 45 and P.Place >= 22 and P.Verb >= P.Place, "botao dos lugares: 45 px no toque e texto de 22 para cima")
	t.check(P.DockOrder > C.Cutscenes.DisplayOrder + 1, "preso embaixo, o botao fica em cima das faixas da cena")
	for key, color in P.Colors do
		t.check(pt[key] ~= nil, "acao sem texto: " .. key)
		t.check(string.find(palette, "\n\t" .. color .. " = hex(", 1, true) ~= nil, "cor fora da paleta: " .. color)
	end
	for _, id in { "Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola", "LancaRede", "EscopetaEspuma", "BazucaGrana" } do
		t.check(C.Weapons[id].Enabled == true, id .. " ligada")
	end
	local byIndex = {}
	for id, w in C.Weapons do byIndex[w.Index] = id end
	for i = 1, 10 do t.check(byIndex[i] ~= nil, "arma numero " .. i) end
	t.eq(#C.Zones, 8, "8 zonas")
	t.eq(C.Map.PlotRadius, 160)
	t.eq(C.Stars.MoneyPct, 0.2); t.eq(C.Stars.PartsPerStar, 2)
	t.eq(C.Decoders.Comum.Points, 1); t.eq(C.Pistons.Blindado.Points, 3)

	-- números do GDD: mudar um deles sem mudar o GDD quebra este teste de propósito
	local function pin(tbl: any, expected: { [string]: any }, label: string)
		t.check(tbl ~= nil, label .. " existe")
		if tbl == nil then
			return
		end
		for key, value in expected do
			t.eq(tbl[key], value, label .. "." .. key)
		end
	end

	-- 5.1 Casa (Slots = vagas de pistão, Minutes = cofre em minutos de renda)
	pin(C.House[1], { Slots = 1, Minutes = 5, Cost = 0, Enabled = true }, "House[1]")
	pin(C.House[2], { Slots = 2, Minutes = 10, Cost = 2000, Enabled = true }, "House[2]")
	pin(C.House[3], { Slots = 3, Minutes = 15, Cost = 60000, Enabled = true }, "House[3]")
	pin(C.House[4], { Slots = 4, Minutes = 20, Cost = 2000000, Enabled = true }, "House[4]")
	pin(C.House[5], { Enabled = false }, "House[5]")
	pin(C.House[6], { Enabled = false }, "House[6]")
	-- 5.2 Cercado e portão
	for i, want in { { 100, 4 }, { 250, 9 }, { 600, 10 }, { 1000, 11 }, { 1500, 12 }, { 2200, 12 }, { 3000, 12 }, { 4000, 12 } } do -- um muro por minério: ninguém o compra
		pin(C.Fence[i], { Gate = want[1], Height = want[2], Cost = 0, Enabled = true }, "Fence[" .. i .. "]")
	end
	pin(C.Gate, { OpenFor = 30, RegenIdle = 10, RegenPercent = 0.05, AlarmEvery = 20 }, "Gate")
	-- 5.3 Farm
	pin(C.Farm, { MaxLevel = 30, CollectHold = 0.5 }, "Farm")
	-- 5.4 Pistões e 6.1 Decodificadores
	pin(C.Pistons.Ferro, { Points = 1, Price = 3000, Enabled = true }, "Pistons.Ferro")
	pin(C.Pistons.Aco, { Points = 2, Price = 40000, Enabled = true }, "Pistons.Aco")
	pin(C.Pistons.Blindado, { Points = 3, Price = 1500000, Enabled = true }, "Pistons.Blindado")
	pin(C.Pistons.Titanio, { Points = 4, Enabled = false }, "Pistons.Titanio")
	pin(C.Pistons.Quantico, { Points = 6, Enabled = false }, "Pistons.Quantico")
	pin(C.Decoders.Comum, { Points = 1, Price = 5000, Enabled = true }, "Decoders.Comum")
	pin(C.Decoders.Raro, { Points = 2, Enabled = true }, "Decoders.Raro")
	pin(C.Decoders.Epico, { Points = 4, Enabled = true }, "Decoders.Epico")
	pin(C.Decoders.Lendario, { Points = 7, Enabled = false }, "Decoders.Lendario")
	-- 6.2 / 6.3 Invasão e proteções
	pin(C.Invasion, {
		SecondsPerPoint = 1.5, StayRadius = 10, ResetAfter = 45, OpenFor = 25, StealHold = 3, StealCut = 0.4,
		ProtectAfterSteal = 180, NewbieShield = 600,
	}, "Invasion")
	-- 7.1 / 7.2 Estabelecimentos ligados (Start, Hold, Money, Reopen) e alarme de 30 s
	pin(C.Shops.Pastelaria, { Start = 150, Hold = 3, Money = 60, Reopen = 20, Weapon = "Soco" }, "Shops.Pastelaria")
	pin(C.Shops.Quiosque, { Start = 430, Hold = 4, Money = 900, Reopen = 40, Weapon = "Chinelo" }, "Shops.Quiosque")
	pin(C.Shops.Posto, { Start = 670, Hold = 6, Money = 3500, Reopen = 60, Weapon = "TacoMadeira" }, "Shops.Posto")
	pin(C.Shops.Eletronicos, { Start = 910, Hold = 8, Money = 8000, Reopen = 90, Weapon = "PeDeCabra" }, "Shops.Eletronicos")
	pin(C.Shops.Joalheria, { Start = 1150, Hold = 10, Money = 40000, Reopen = 120 }, "Shops.Joalheria")
	t.check(type(C.Alarm) == "table", "Config.Alarm existe")
	t.eq(C.Alarm and C.Alarm.Duration, 30, "Alarm.Duration")
	-- "dentro do cercado" exige passar da face de dentro do cercado por pelo menos 1,5 stud (portão por fora não conta)
	t.check(type(C.Plots.FenceInside) == "number" and C.Plots.FenceInside >= 1.5, "Plots.FenceInside >= 1.5")
	-- 7.3 Seguranças, câmeras e lasers
	pin(C.Guards.Pasteleiro, { Damage = 0 }, "Guards.Pasteleiro")
	pin(C.Guards.SalvaVidas, { Health = 60, Damage = 15, Cooldown = 1.4, Speed = 19.5 }, "Guards.SalvaVidas")
	pin(C.Guards.Posto, { Health = 68, Damage = 20, Cooldown = 1.2, Speed = 27 }, "Guards.Posto")
	pin(C.Guards.Eletronicos, { Health = 76, Damage = 25, Cooldown = 1.1, Speed = 31.5 }, "Guards.Eletronicos")
	pin(C.Guards.Joalheria, { Health = 140, Damage = 34, Cooldown = 1.0, Speed = 34.5 }, "Guards.Joalheria")
	pin(C.GuardAI, { ChaseRadius = 40, LeashRadius = 60, DownTime = 20 }, "GuardAI")
	pin(C.Cameras, { SeeTime = 2, MaxExtra = 2 }, "Cameras")
	pin(C.Lasers, { Period = 2, Damage = 15 }, "Lasers")
	-- 8 Malote
	pin(C.Carry, {
		SpeedMult = 0.75, DropTime = 20, PickHold = 0.5, MaxCarry = 180, CheckEvery = 0.15,
		TeleportSpeedMult = 2, TeleportBase = 30, TeleportExtra = 8, TeleportStrikes = 2,
	}, "Carry")
	-- 9.1 Armas 1 a 7
	pin(C.Weapons.Soco, { Index = 1, Kind = "Melee", Damage = 13, Gate = 5, Range = 5, Cooldown = 0.5, Price = 0 }, "Weapons.Soco")
	pin(C.Weapons.Chinelo, { Index = 2, Kind = "Ranged", Damage = 21, Gate = 8, Range = 15, Cooldown = 0.7, Price = 100, Returns = true }, "Weapons.Chinelo")
	pin(C.Weapons.TacoMadeira, { Index = 3, Kind = "Melee", Damage = 27, Gate = 15, Range = 6, Cooldown = 0.8, Price = 5000, Knockback = 10 }, "Weapons.TacoMadeira")
	pin(C.Weapons.PeDeCabra, { Index = 4, Kind = "Melee", Damage = 34, Gate = 66, Range = 6, Cooldown = 0.8, Price = 25000, Blueprint = true }, "Weapons.PeDeCabra")
	pin(C.Weapons.Estilingue, { Index = 5, Kind = "Ranged", Damage = 30, Gate = 18, Range = 60, Cooldown = 0.9, Price = 80000 }, "Weapons.Estilingue")
	pin(C.Weapons.TacoAluminio, { Index = 6, Kind = "Melee", Damage = 50, Gate = 40, Range = 7, Cooldown = 1.0, Price = 1200000, Radius = 7 }, "Weapons.TacoAluminio")
	pin(C.Weapons.Pistola, { Index = 7, Kind = "Ranged", Damage = 38, Gate = 35, Range = 100, Cooldown = 0.4, Price = 4000000, Magazine = 8, Reload = 1.5, Blueprint = true }, "Weapons.Pistola")
	-- 9.2 Estrelas
	pin(C.Weapons.LancaRede, { Index = 8, Kind = "Ranged", Damage = 34, Gate = 10, Range = 50, Cooldown = 6, Price = 15000000, Root = 2, Free = 8 }, "Weapons.LancaRede")
	pin(C.Weapons.EscopetaEspuma, { Index = 9, Kind = "Ranged", Damage = 55, Gate = 45, Range = 20, Cooldown = 1.2, Price = 60000000 }, "Weapons.EscopetaEspuma")
	pin(C.Weapons.BazucaGrana, { Index = 10, Kind = "Ranged", Damage = 62, Gate = 60, Range = 120, Cooldown = 1.6, Price = 250000000, Radius = 12 }, "Weapons.BazucaGrana")
	for id, w in C.Weapons do -- a Planta de cada arma cai em alguma loja aberta: sem isso ninguém a compra
		local found = not w.Blueprint
		for _, shop in C.Shops do
			for _, d in if shop.Enabled then shop.Drops else {} do
				found = found or (d.Kind == "Blueprint" and d.Id == id)
			end
		end
		t.check(found, id .. ": dá para achar a Planta")
	end
	pin(C.Stars, { Old = 3, Max = 5, DamagePerStar = 0.15, DamagePerOre = 0.06, PunchPrice = 200, MoneyPct = 0.2, PartsPerStar = 2 }, "Stars")
	-- 10 Combate
	pin(C.Combat, { Regen = 10, RegenDelay = 4, KnockTime = 3, GetUpProtect = 2, MeleeCone = 70, OwnerHomeMult = 0.5 }, "Combat")
	-- 11 Personagem
	-- a Velocidade saiu (parte D, D-1): a esteira dá a velocidade (D-2)
	t.eq(C.Upgrades.Speed, nil, "Upgrades.Speed saiu")
	pin(C.Treadmill, { Base = 24, Per = 0.6, Kmh = 10 / 3, MaxLevel = 80, NeedBase = 30, NeedGrowth = 1.08, FillPerSecond = 1 }, "Treadmill")
	for i, row in { { Price = 0, Rate = 1 }, { Price = 25000, Rate = 1.5 }, { Price = 250000, Rate = 2 }, { Price = 2500000, Rate = 3 }, { Price = 25000000, Rate = 4 } } do
		pin(C.Treadmill.Tiers[i], row, "Treadmill.Tiers[" .. i .. "]")
	end
	pin(C.Upgrades.Stamina, { Base = 100, Per = 20, Max = 5, CostBase = 800, CostGrowth = 2.4, Level = 10, Follow = 0.5 }, "Upgrades.Stamina")
	-- 4 Mapa
	pin(C.Map, { PlazaRadius = 45, PlotWidth = 60, PlotDepth = 70, PlotCount = 7, AvenueLength = 1920, AvenueWidth = 48, ZoneLength = 240, ZoneWidth = 262, ZoneCount = 8, ActiveZones = 6 }, "Map")
end
