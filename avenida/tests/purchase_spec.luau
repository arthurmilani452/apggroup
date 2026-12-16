return function(t)
	local PR = t.require("ReplicatedStorage/Shared/PurchaseRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")

	local function fresh()
		return { Wallet = 600, Parts = 0, House = 1, Fence = 0, Farm = 1, Speed = 0, Stamina = 0, Pistons = { Ferro = 0, Aco = 0, Blindado = 0 }, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Blueprints = {}, Weapons = { Soco = 1 } }
	end
	local p = fresh()
	t.check(PR.Apply(p, "Weapon", "Chinelo")); t.eq(p.Wallet, 100); t.eq(p.Weapons.Chinelo, 1)
	t.eq(select(2, PR.Apply(p, "Weapon", "Chinelo")), "OWNED")
	t.eq(select(2, PR.Apply(p, "Weapon", "PeDeCabra")), "NEED_BLUEPRINT")
	p.Wallet = 10^9; p.Parts = 999; p.Weapons.TacoMadeira = 3
	t.eq(select(2, PR.Apply(p, "Star", "TacoMadeira")), "MAX_LEVEL")
	t.eq(select(2, PR.Apply(p, "Decoder", "Raro")), "NOT_FOR_SALE")
	p.Wallet = 10; for _ = 1, 5 do PR.Apply(p, "Speed") end; t.eq(p.Speed, 0); t.check(p.Wallet >= 0)
	-- nível ou contador ausente conta como 0 (Task 24): compra sem erro depois de cobrar
	p = fresh(); p.Speed = nil; p.Pistons.Ferro = nil; p.Wallet = 10^6
	t.check(PR.Apply(p, "Speed"), "Speed ausente compra"); t.eq(p.Speed, 1, "Speed ausente vira 1")
	t.check(PR.Apply(p, "Piston", "Ferro"), "Ferro ausente compra"); t.eq(p.Pistons.Ferro, 1, "Ferro ausente vira 1")

	-- Validate devolve o custo
	p = fresh()
	local ok, cost = PR.Validate(p, "Speed")
	t.check(ok); t.eq(cost.Money, 500); t.eq(cost.Parts, 0)
	t.eq(select(3, PR.Validate(p, "Fence")), "NO_MONEY", "cerca 1 custa 1000")
	p.Wallet = 100
	t.eq(select(3, PR.Validate(p, "Speed")), "NO_MONEY")

	-- ordem e motivos
	t.eq(select(3, PR.Validate(p, "Weapon", "Banana")), "NOT_FOR_SALE", "id desconhecido")
	t.eq(select(3, PR.Validate(p, "Foo", "x")), "NOT_FOR_SALE", "tipo desconhecido")
	t.eq(select(3, PR.Validate(p, "Weapon", "LancaRede")), "DISABLED")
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
	p = fresh(); p.Wallet = 5000
	t.check(PR.Apply(p, "House")); t.eq(p.House, 2); t.eq(p.Wallet, 3000)
	t.check(PR.Apply(p, "Fence")); t.eq(p.Fence, 1)
	t.check(PR.Apply(p, "Farm")); t.eq(p.Farm, 2)
	p.Wallet = 10^9; p.House = 4
	t.eq(select(2, PR.Apply(p, "House")), "MAX_LEVEL", "Mansão desligada")
	p.Speed = 6
	t.eq(select(2, PR.Apply(p, "Speed")), "MAX_LEVEL")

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
end
