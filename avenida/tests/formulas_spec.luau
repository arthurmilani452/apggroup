return function(t)
	local F = t.require("ReplicatedStorage/Shared/Formulas")
	local near = function(a, b) return math.abs(a - b) < 0.05 end
	t.eq(F.FarmIncome(1), 2, "renda 1"); t.eq(F.FarmIncome(5), 30, "renda 5"); t.eq(F.FarmIncome(10), 650, "renda 10")
	t.eq(F.FarmIncome(31), F.FarmIncome(30), "depois do último nível rende o do último")
	t.eq(F.FarmCost(5), 12000, "farm 5"); t.eq(F.FarmCost(10), 8600000, "farm 10"); t.eq(F.FarmCost(1), 0, "farm 1")
	t.eq(F.UpgradeCost("Level", 2), 100); t.eq(F.UpgradeCost("Level", 10), 8600000); t.eq(F.UpgradeCost("Level", 1), nil); t.eq(F.UpgradeCost("Level", 31), nil)
	for _, kind in { "House", "Fence", "Farm", "Treadmill" } do
		t.eq(F.UpgradeCost(kind, 2), nil, kind .. ": sobe com a base, não se compra")
	end
	-- "não pode ser fácil de zerar": cada nível custa bem mais que o anterior, e o começo continua barato (o dono, 24/12)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	t.eq(#Config.Farm.Costs, Config.Farm.MaxLevel, "um preço por nível da máquina")
	t.eq(#Config.Farm.Income, Config.Farm.MaxLevel, "uma renda por nível da máquina")
	local payback = 0
	for level = 2, 10 do
		local more = F.FarmIncome(level) / F.FarmIncome(level - 1)
		t.check(more >= 1.75 and more <= 2, "máquina " .. level .. " rende quase o dobro da anterior (" .. more .. ")")
		if level > 2 then
			local step = F.FarmCost(level) / F.FarmCost(level - 1)
			t.check(step >= 3 and step <= 5, "máquina " .. level .. " custa de 3 a 5 vezes a anterior (" .. step .. ")")
		end
		local alone = F.FarmCost(level) / (F.FarmIncome(level) - F.FarmIncome(level - 1)) -- s até ela sozinha se pagar
		t.check(alone > payback, "máquina " .. level .. " demora mais que a anterior para se pagar (" .. alone .. " s)")
		payback = alone
	end
	t.check(F.FarmCost(2) + F.FarmCost(3) <= 600, "as duas primeiras trocas saem nos primeiros minutos")
	t.check(payback <= 8 * 3600, "e nem a décima é impossível: sozinha, ela se paga em até 8 horas")
	for level = 12, 30 do -- os números gigantes: o preço sobe umas cinco vezes por nível e a renda um tantinho menos, então cada um demora mais
		local step, more = F.FarmCost(level) / F.FarmCost(level - 1), F.FarmIncome(level) / F.FarmIncome(level - 1)
		t.check(step >= 5 and step <= 6.1, "o " .. level .. " custa de 5 a 6 vezes o anterior (" .. step .. ")")
		t.check(more >= 4 and more <= 5.2, "e rende de 4 a 5 vezes mais (" .. more .. ")")
	end
	-- a Velocidade saiu (parte D, D-1): a esteira compra tiers (a 1 vem com a base)
	t.eq(F.UpgradeCost("Speed", 1), nil, "Velocidade não se compra mais")
	t.eq(F.UpgradeCost("Stamina", 4), 11059)
	-- WalkSpeed pelo nível da esteira: +0,6 por nível (era 0,4; antes, 0,2)
	t.eq(F.WalkSpeed(0), 24); t.eq(F.WalkSpeed(60), 60); t.eq(F.WalkSpeed(80), 72); t.eq(F.MaxStamina(5), 200); t.eq(F.MaxStamina(0, 1), 100); t.eq(F.MaxStamina(5, 30), 490); t.eq(F.MaxStamina(0, 0), 100)
	t.eq(F.Blow(40, 100), 40); t.eq(F.Blow(40, 200), 40); t.eq(F.Blow(40, 400), 60)
	t.eq(F.VaultCap(3, 10), 15 * 60 * 650)
	t.eq(F.Security({ Ferro = 5, Aco = 1, Blindado = 1 }, 3), 6, "melhores primeiro")
	t.eq(F.Security({ Ferro = 1 }, 4), 1)
	t.eq(F.Security({ Ferro = 1e12, Blindado = 1 }, 3), 5, "save estragado com contagem enorme: só as vagas contam (e não trava)")
	t.eq(F.Security({ Ferro = 2.7 }, 4), 2, "contagem quebrada conta inteira")
	local m, p = F.StarCost("TacoMadeira", 3); t.eq(m, 2000); t.eq(p, 12)
	local m2 = F.StarCost("Soco", 2); t.eq(m2, 40)
	t.check(near(F.WeaponDamage("TacoMadeira", 3), 35.1), "estrela +15%")
	t.check(near(F.WeaponDamage("Soco", 1), 13), "estrela 1 = base")
	t.eq(F.StealAmount(9), 0); t.eq(F.StealAmount(1000), 400)
	-- OfflineVault: relógio estranho
	t.eq(F.OfflineVault(100, 2, 600, 1000, 900), 100, "LastSeen no futuro não tira nada")
	t.eq(F.OfflineVault(100, 2, 600, 0, 5000), 100, "LastSeen 0 = save novo, sem ganho")
	t.eq(F.OfflineVault(100, 2, 600, 1000, 1000 + 10^7), 600, "limitado ao cofre")
	t.eq(F.OfflineVault(100, 2, 600, 1000, 1100), 300)
	t.eq(F.OfflineVault(700, 2, 600, 1000, 1100), 700, "cofre acima do limite não diminui")
end
