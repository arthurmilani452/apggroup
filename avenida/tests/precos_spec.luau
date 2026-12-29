-- Os preços acompanham a base (dono, 29/12: "tudo vai ter que acompanhar a economia"): o que tem preço de loja custa sempre os mesmos minutos da máquina
-- (LevelRules.Price); o preço que a tela mostra, o que o servidor cobra e o do bilhete do próximo prêmio saem da mesma função
return function(t)
	local function shared(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, L, PR = shared("Config"), shared("LevelRules"), shared("PurchaseRules")
	local ShopView, Tunnel, NextMore, Missions = shared("ShopView"), shared("TunnelRules"), shared("NextMore"), shared("MissionRules")
	local INCOME = Config.Farm.Income

	local function save(level: number, more: any?): any
		local s = {
			Farm = level, House = 4, Wallet = 1e30, Vault = 0, Parts = 1e6, Stamina = 0, Guards = { Dog = 0, Guard = 0, Name = 0, Out = 0 },
			Pistons = { Ferro = 2, Aco = 1, Blindado = 1 }, Decoders = { Comum = 3 }, Escape = { Smoke = 1, Banana = 0, Skate = false },
			Weapons = { Soco = 1 }, Blueprints = {}, Tunnel = { Level = 0, Digging = 0 },
		}
		for key, value in more or {} do
			s[key] = value
		end
		return s
	end

	-- a conta: até o nível 10 é a da tabela; depois, os mesmos minutos da máquina (a folga é a dos dois algarismos), e nunca desce
	for _, price in { 800, 2500, 60000, 1500000, 25000000 } do
		for level = 1, 10 do
			t.eq(L.Price(price, level), price, "no nível " .. level .. " nada muda")
		end
		for level = 11, 30 do
			local now, minutes = L.Price(price, level), price / INCOME[10]
			t.check(math.abs(now / INCOME[level] / minutes - 1) <= 0.051, price .. " no nível " .. level .. ": " .. now / INCOME[level] .. " s da máquina, e não " .. minutes)
			t.check(now > L.Price(price, level - 1), "sobe a cada nível")
			t.eq(now, math.floor(now), "sem centavos")
		end
	end
	t.eq(L.Price(2500, 11), 27000, "dois algarismos: $27 mil")
	t.eq(L.Price(0, 30), 0)
	t.eq(L.Price(800, 0 / 0), 800, "um nível torto é o primeiro")

	-- tudo o que tem preço de loja: o da tela é o que o servidor cobra
	local things = { { "Piston", "Ferro" }, { "Piston", "Aco" }, { "Piston", "Blindado" }, { "Decoder", "Comum" }, { "Escape", "Smoke" }, { "Escape", "Banana" }, { "Escape", "Skate" }, { "Stamina" }, { "Dog" }, { "Guard" } }
	for _, thing in things do
		local kind, id = thing[1], thing[2]
		local name = kind .. " " .. (id or "")
		local at10 = PR.Price(save(10), kind, id)
		t.eq(PR.Price(save(1), kind, id), at10, name .. ": igual do 1 ao 10")
		for _, level in { 1, 10, 11, 15, 20, 30 } do
			local s = save(level)
			local price = PR.Price(s, kind, id)
			t.eq(price, L.Price(at10, level), name .. " no nível " .. level)
			local ok, cost = PR.Validate(s, kind, id)
			t.check(ok and cost.Money == price, name .. ": o Validate cobra o mesmo")
			if id then
				t.eq(ShopView.Button(s, kind, id).Money, price, name .. ": o botão da loja mostra o mesmo")
			end
			s.Wallet = price
			t.check(PR.Apply(s, kind, id), name .. ": com o dinheiro certinho, compra")
			t.eq(s.Wallet, 0, name .. ": saiu o preço inteiro")
			s = save(level, { Wallet = price * 0.99 })
			t.eq(select(2, PR.Apply(s, kind, id)), "NO_MONEY", name .. ": faltando um pouco, não")
		end
	end
	t.eq(PR.Price(save(30), "Decoder", "Raro"), nil, "o que só cai continua sem preço")
	t.eq(PR.Price(save(30), "Escape", "Hide"), nil)
	t.eq(PR.Price(save(30), "Escape", "Order"), nil)
	t.eq(PR.Price(save(30), "Weapon", "Pistola"), nil, "a arma tem a conta dela")
	t.eq(PR.Price(save(30, { Stamina = Config.Upgrades.Stamina.Max }), "Stamina"), nil, "o fôlego no máximo")

	-- quem já comprou não perde nada, e o que é um só continua um só
	local rich = save(20, { Escape = { Smoke = 3, Banana = 3, Skate = true }, Guards = { Dog = 5, Guard = 5 }, Stamina = 5, Tunnel = { Level = 6, Digging = 0 } })
	t.eq(select(3, PR.Validate(rich, "Escape", "Skate")), "ESCAPE_OWNED")
	t.eq(select(3, PR.Validate(rich, "Dog")), "MAX_LEVEL")
	t.check(PR.Apply(rich, "Level"))
	t.check(rich.Pistons.Blindado == 1 and rich.Escape.Skate == true and rich.Guards.Dog == 5 and rich.Tunnel.Level == 6, "subir de nível não mexe no que é dele")

	-- o túnel: o preço da parada, o que a obra cobra e o do bilhete
	for _, level in { 1, 10, 11, 20, 30 } do
		for stop, def in Config.Tunnel.Stops do
			local price = Tunnel.Price(stop, level)
			t.eq(price, L.Price(def.Price, level), "a parada " .. stop .. " no nível " .. level)
			local state = { Level = stop - 1, Digging = 0 }
			t.eq(select(2, Tunnel.Dig(state, stop, 4, price - price / 100, 1e9, level)), "NO_MONEY")
			t.eq(Tunnel.Dig(state, stop, 4, price, 1e9, level), price, "a obra cobra o que a tela mostra")
		end
	end
	local poor = save(20, { Wallet = 1000 })
	local ticket = NextMore.Tunnel(poor, { Rate = 1, Trips = 1 }, 1e9)
	t.eq(ticket and ticket.Money, Tunnel.Price(1, 20) - 1000, "o bilhete diz quanto falta do preço de verdade")

	-- a ferramenta que não cabe na mochila vira dinheiro: nunca mais do que custa, e nunca mais de uns segundos da máquina
	for _, level in { 1, 5, 10, 11, 15, 20, 30 } do
		local income = INCOME[level]
		for _, id in { "Smoke", "Banana" } do
			local full = save(level, { Wallet = 0, Escape = { Smoke = 3, Banana = 3, Skate = false } })
			local gift = Missions.Give(Config.Missions, Config.Escape, full, { Seconds = 0, [id] = 1 }, income)
			local price = PR.Price(save(level), "Escape", id)
			t.check(gift.Money <= price, id .. " no nível " .. level .. ": comprar para trocar não dá lucro")
			if level >= 10 then
				t.check(gift.Money / income >= 1 and gift.Money / income <= 4.1, id .. " no nível " .. level .. ": " .. gift.Money / income .. " s da máquina, como no 10")
			end
		end
	end
	-- (o caminho por extenso em cada readFile: é assim que o game_check acha os arquivos para levar ao Roblox)
	for file, text in {
		NatalRules = t.readFile("avenida/src/ReplicatedStorage/Shared/NatalRules.luau"), PlazaMonthRules = t.readFile("avenida/src/ReplicatedStorage/Shared/PlazaMonthRules.luau"),
	} do
		t.check(string.find(text, "LevelRules.Price(config.Escape[id].Price, LevelRules.Level(data))", 1, true) ~= nil, file .. ": o que não cabe vale o preço da base dele")
	end

	-- ninguém lê o preço da tabela por fora: nem a tela, nem o servidor
	for _, one in {
		{ "TunnelMap", "%f[%w]def%.Price", t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/TunnelMap.luau") },
		{ "GuardPanel", "after%.Price", t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/GuardPanel.luau") },
		{ "JunkShop", "Defs%[id%]%.Price", t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/JunkShop.luau") },
		{ "BasePanel", "UpgradeCost", t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/BasePanel.luau") },
		{ "Tunnel", "%]%.Price", t.readFile("avenida/src/ServerScriptService/Game/Tunnel.luau") },
		{ "Economy", "Escape%[id%]%.Price", t.readFile("avenida/src/ServerScriptService/Game/Economy.luau") },
		{ "NextMore", "def%.Price", t.readFile("avenida/src/ReplicatedStorage/Shared/NextMore.luau") },
	} do
		t.eq(string.match(one[3], one[2]), nil, one[1] .. " não pega o preço da tabela")
		t.eq(string.match(one[3], "Stops%[[^%]]+%]%.Price"), nil, one[1] .. " nem o da parada")
	end
	local hole = t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/TunnelHole.luau")
	t.check(string.find(hole, 'GetAttribute("BaseLevel")', 1, true) ~= nil and string.find(hole, "digging, level)", 1, true) ~= nil, "o mapa na parede mostra o preço da base do dono dela")
end
