return function(t)
	local PR = t.require("ReplicatedStorage/Shared/PurchaseRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")

	local function fresh()
		return { Wallet = 600, Parts = 0, House = 1, Fence = 0, Farm = 1, Treadmill = { Tier = 1, Level = 0, Bar = 0 }, Stamina = 0, Pistons = { Ferro = 0, Aco = 0, Blindado = 0 }, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Blueprints = {}, Weapons = { Soco = 1 } }
	end
	local p = fresh()
	t.check(PR.Apply(p, "Weapon", "Chinelo")); t.eq(p.Wallet, 450); t.eq(p.Weapons.Chinelo, 1)
	t.eq(select(2, PR.Apply(p, "Weapon", "Chinelo")), "OWNED")
	t.eq(select(2, PR.Apply(p, "Weapon", "PeDeCabra")), "NEED_BLUEPRINT")
	p.Weapons.TacoMadeira = 8; p.Wallet = 1e22; p.Parts = 1e6
	t.eq(select(2, PR.Apply(p, "Star", "TacoMadeira")), "MAX_LEVEL", "o Diamante é o último")
	t.eq(select(2, PR.Apply(p, "Decoder", "Raro")), "NOT_FOR_SALE")
	p.Wallet = 10; for _ = 1, 5 do PR.Apply(p, "Stamina") end; t.eq(p.Stamina, 0); t.check(p.Wallet >= 0)
	for _ = 1, 5 do PR.Apply(p, "Level") end; t.eq(p.Farm, 1); t.eq(p.Wallet, 10)
	-- nível ou contador ausente conta como 0 (Task 24): compra sem erro depois de cobrar
	p = fresh(); p.Stamina = nil; p.Farm = nil; p.Treadmill = nil; p.Pistons.Ferro = nil; p.Wallet = 10^6
	t.check(PR.Apply(p, "Stamina"), "Stamina ausente compra"); t.eq(p.Stamina, 1, "Stamina ausente vira 1")
	t.check(PR.Apply(p, "Level"), "nível ausente compra"); t.eq(p.Farm, 2, "vira o 2"); t.eq(p.Treadmill.Tier, 1, "e a esteira ausente vira a 1")
	t.check(PR.Apply(p, "Piston", "Ferro"), "Ferro ausente compra"); t.eq(p.Pistons.Ferro, 1, "Ferro ausente vira 1")

	-- Validate devolve o custo
	p = fresh(); p.Wallet = 900
	local ok, cost = PR.Validate(p, "Stamina")
	t.check(ok); t.eq(cost.Money, 800); t.eq(cost.Parts, 0)
	p.Farm = 3
	t.eq(select(3, PR.Validate(p, "Level")), "NO_MONEY", "o nível 4 custa 2500")
	p.Wallet = 100
	t.eq(select(3, PR.Validate(p, "Stamina")), "NO_MONEY")
	for _, kind in { "House", "Fence", "Farm", "Treadmill" } do
		t.eq(select(3, PR.Validate(p, kind)), "NOT_FOR_SALE", kind .. " sobe com a base")
	end
	t.eq(select(3, PR.Validate(p, "Speed")), "NOT_FOR_SALE", "a Velocidade saiu (D-1)")

	-- ordem e motivos
	t.eq(select(3, PR.Validate(p, "Weapon", "Banana")), "NOT_FOR_SALE", "id desconhecido")
	t.eq(select(3, PR.Validate(p, "Foo", "x")), "NOT_FOR_SALE", "tipo desconhecido")
	t.eq(select(3, PR.Validate(p, "Weapon", "LancaRede")), "NO_MONEY", "as três novas estão à venda")
	t.eq(select(3, PR.Validate(p, "Piston", "Titanio")), "DISABLED")
	t.eq(select(3, PR.Validate(p, "Piston", "Quantico")), "DISABLED", "desligado vem antes de não à venda")
	t.eq(select(3, PR.Validate(p, "Weapon", "Soco")), "OWNED")
	t.eq(select(3, PR.Validate(p, "Star", "Chinelo")), "NOT_OWNED")
	p.Blueprints.PeDeCabra = true
	t.eq(select(3, PR.Validate(p, "Weapon", "PeDeCabra")), "NO_MONEY", "tem planta, falta dinheiro")

	-- Planta consumida
	p.Wallet = 30000
	t.check(PR.Apply(p, "Weapon", "PeDeCabra"))
	t.eq(p.Wallet, 5000); t.eq(p.Blueprints.PeDeCabra, nil); t.eq(p.Weapons.PeDeCabra, 1)

	-- Estrela: dinheiro e peças
	p = fresh(); p.Weapons.Chinelo = 1; p.Wallet = 1000; p.Parts = 0
	t.eq(select(3, PR.Validate(p, "Star", "Chinelo")), "NO_PARTS", "tem dinheiro, faltam peças")
	p.Parts = 10
	t.check(PR.Apply(p, "Star", "Chinelo"))
	t.eq(p.Weapons.Chinelo, 2); t.eq(p.Wallet, 900); t.eq(p.Parts, 6)
	-- Punho
	t.check(PR.Apply(p, "Star", "Soco")); t.eq(p.Weapons.Soco, 2); t.eq(p.Wallet, 860)

	-- Upgrades
	p = fresh(); p.Wallet = 100 + 500 + 2500 + 40; p.MintLook = 12
	t.check(PR.Apply(p, "Level")); t.eq(p.Farm, 2); t.eq(p.Wallet, 3040); t.eq(p.MintLook, 0, "a máquina nova aparece")
	t.check(PR.Apply(p, "Level")); t.check(PR.Apply(p, "Level")); t.eq(p.Farm, 4); t.eq(p.Wallet, 40)
	t.eq(p.House .. " " .. p.Fence .. " " .. p.Treadmill.Tier, "2 2 1", "a Pedra traz a casa e o muro novos")
	t.eq(select(2, PR.Apply(p, "Level")), "NO_MONEY")
	p.Wallet = 1e22; p.Farm = t.require("ReplicatedStorage/Shared/LevelBook").Open
	t.eq(select(2, PR.Apply(p, "Level")), "MAX_LEVEL", "o último que está aberto"); t.eq(p.Wallet, 1e22)
	p.Stamina = 5
	t.eq(select(2, PR.Apply(p, "Stamina")), "MAX_LEVEL")

	-- Pistão e decodificador (sem teto de contagem)
	p = fresh(); p.Wallet = 20000
	t.check(PR.Apply(p, "Piston", "Ferro")); t.check(PR.Apply(p, "Piston", "Ferro"))
	t.eq(p.Pistons.Ferro, 2); t.eq(p.Wallet, 14000)
	t.check(PR.Apply(p, "Decoder", "Comum")); t.eq(p.Decoders.Comum, 1); t.eq(p.Wallet, 9000)
	t.eq(select(3, PR.Validate(p, "Piston", "Aco")), "NO_MONEY")

	-- nunca negativo
	p = fresh(); p.Wallet = 3000
	for _ = 1, 5 do PR.Apply(p, "Piston", "Ferro") end
	t.eq(p.Pistons.Ferro, 1); t.eq(p.Wallet, 0)

	-- textos dos motivos
	for _, k in { "DISABLED", "NOT_FOR_SALE", "OWNED", "NOT_OWNED", "MAX_LEVEL", "NEED_BLUEPRINT", "NO_MONEY", "NO_PARTS" } do
		t.check(Strings.pt[k] ~= nil and Strings.en[k] ~= nil, "string " .. k)
	end

	-- ferramentas de fuga
	p = fresh(); p.Wallet = 10^6 -- um save antigo, sem Escape, lê como zerado
	for n = 1, 3 do
		local before = p.Wallet
		t.check(PR.Apply(p, "Escape", "Smoke"), "fumaça " .. n); t.eq(p.Escape.Smoke, n); t.eq(before - p.Wallet, 2500, "a fumaça custa 2.500")
	end
	t.eq(select(2, PR.Apply(p, "Escape", "Smoke")), "ESCAPE_MAX", "a quarta fumaça"); t.eq(p.Escape.Smoke, 3)
	local had = p.Wallet
	for _ = 1, 3 do t.check(PR.Apply(p, "Escape", "Banana")) end
	t.eq(had - p.Wallet, 2400, "três cascas a 800"); t.eq(select(2, PR.Apply(p, "Escape", "Banana")), "ESCAPE_MAX")
	had = p.Wallet
	t.check(PR.Apply(p, "Escape", "Skate"), "skate"); t.eq(had - p.Wallet, 60000); t.eq(p.Escape.Skate, true)
	t.eq(select(2, PR.Apply(p, "Escape", "Skate")), "ESCAPE_OWNED", "o skate é um só"); t.eq(p.Wallet, had - 60000, "a recusa não cobra")
	p = fresh(); p.Wallet = 2499
	t.eq(select(3, PR.Validate(p, "Escape", "Smoke")), "NO_MONEY")
	for _, id in { "Hide", "Sewer", "Keys", "Order", "x" } do t.eq(select(3, PR.Validate(p, "Escape", id)), "NOT_FOR_SALE", id) end
	t.eq(select(3, PR.Validate(p, "Escape", nil)), "NOT_FOR_SALE", "sem id")
end
