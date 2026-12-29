-- Os 30 níveis da base (Shared/LevelBook e LevelRules, Config.Farm)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/LevelRules")
	local Book = t.require("ReplicatedStorage/Shared/LevelBook")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local costs, income = Config.Farm.Costs, Config.Farm.Income
	t.eq(#costs, 30, "trinta níveis")
	t.eq(#income, 30, "e trinta rendas")
	for n = 2, 30 do
		t.check(costs[n] > costs[n - 1] and income[n] > income[n - 1], "o " .. n .. " custa e rende mais que o anterior")
	end
	t.eq(costs[30], 1e21, "o último custa um sextilhão")
	t.check(Book.Open >= 10 and Book.Open <= 30, "quantos estão abertos")

	-- os minérios: em ordem, três ou quatro níveis cada, um muro para cada um
	local levels = 0
	for i, ore in Book.Ores do
		local steps = R.Steps(i)
		t.check(steps == 3 or steps == 4, ore.Id .. " tem " .. steps .. " níveis")
		levels += steps
		local got, index, step = R.Ore(ore.From)
		t.check(got == ore and index == i and step == 1, ore.Id .. " começa no " .. ore.From)
		t.check(Config.Fence[i].Gate == ore.Gate and Config.Fence[i].Height == ore.High, "o muro de " .. ore.Id .. " é o do Config")
		if i > 1 then
			t.check(ore.Gate > Book.Ores[i - 1].Gate and ore.High >= Book.Ores[i - 1].High and ore.House >= Book.Ores[i - 1].House, ore.Id .. " nunca é pior que o de antes")
		end
	end
	t.eq(levels, 30, "os minérios cobrem os 30")

	-- o próximo e o último que está aberto
	local up, price = R.Next(1)
	t.check(up == 2 and price == 100, "o segundo nível custa 100")
	t.eq(R.Next(Book.Open), nil, "no último aberto não há próximo")
	for _, bad in { 0, -3, 1.9, 0 / 0, "x" } do
		t.eq(R.Level({ Farm = bad }), 1, "save estranho é o nível 1")
	end
	t.eq(R.Level({ Farm = 99 }), 30, "e nunca passa do 30")

	-- subir nunca baixa nada
	local save = { Farm = 7, House = 4, Fence = 0, Treadmill = { Tier = 5, Level = 12, Bar = 3 } }
	R.Raise(save)
	t.check(save.House == 4 and save.Fence == 3 and save.Treadmill.Tier == 5 and save.Treadmill.Level == 12, "a casa e a esteira melhores ficam, e o muro é o do minério")
	local last = { House = 0, Fence = 0, Tier = 0 }
	for n = 1, 30 do
		local g = R.Gives(n)
		t.check(g.House >= last.House and g.Fence >= last.Fence and g.Tier >= last.Tier, "o nível " .. n .. " nunca dá menos")
		t.check(Config.House[g.House].Enabled and Config.Treadmill.Tiers[g.Tier] ~= nil, "e o que ele dá existe")
		last = g
	end
	t.eq(last.Tier, #Config.Treadmill.Tiers, "a última esteira sai no caminho")

	-- quem já jogava: o que gastou vira nível, uma vez só
	local new = { Farm = 1, House = 1, Fence = 0, Levels = 0, Treadmill = { Tier = 1, Level = 0, Bar = 0 } }
	t.check(R.Migrate(new) and new.Farm == 1 and new.Levels == 1, "quem não comprou nada continua no 1")
	t.check(not R.Migrate(new), "e a conta não se repete")
	local rich = { Farm = 3, House = 4, Fence = 3, Levels = 0, Treadmill = { Tier = 1, Level = 0, Bar = 0 } }
	R.Migrate(rich)
	t.eq(rich.Farm, 8, "Sobrado e muro de tijolo com a máquina no 3: 3,3 milhões gastos são o nível 8")
	t.eq(rich.House, 4, "e o Sobrado fica")
	local full = { Farm = 10, House = 4, Fence = 3, Levels = 0, Treadmill = { Tier = 5, Level = 80, Bar = 0 } }
	R.Migrate(full)
	t.check(full.Farm >= 10 and full.Farm <= math.max(10, Book.Open), "a base completa de antes não passa do que está aberto")
	for farm = 1, 10 do
		local one = { Farm = farm, House = 1, Fence = 0, Levels = 0 }
		R.Migrate(one)
		t.eq(one.Farm, farm, "só a máquina no " .. farm .. ": o mesmo nível")
	end

	-- o que cresce junto
	t.check(R.Scale(10) == 1 and R.Loot(10) == 1 and R.Loot(1) == 1, "até o 10, os preços das lojas são os de sempre")
	for n = 11, 30 do
		t.check(R.Loot(n) > R.Loot(n - 1) and R.Scale(n) > R.Scale(n - 1), "no " .. n .. " roubar rende mais")
		t.check(math.abs(R.Loot(n) * Book.RobHour / (income[n] * 3600) - 1) < 1e-9, "uma hora roubando vale uma hora da máquina")
	end
	t.eq(R.Stolen(1000, 5, 5), 1000, "do mesmo nível: o dinheiro é o mesmo")
	t.check(R.Stolen(4.4e18, 30, 1) == 100, "um novato que rouba o mais rico leva os mesmos segundos, da máquina dele")
	t.check(R.Stolen(100, 1, 30) == 4.4e18, "e o rico que rouba um novato também")
	-- os tesouros e os passes do dono entram na conta: o cofre dele é maior por causa deles, e não pode valer mais minutos da máquina de quem leva
	local plain, full = R.Stolen(240, 1, 10, 2), R.Stolen(240 * 13, 1, 10, 26)
	t.eq(plain, 78000, "sem tesouros: dois minutos da máquina do ladrão")
	t.eq(full, plain, "com 24 por segundo de tesouros: o cofre é 13 vezes maior, e continuam sendo dois minutos")
	t.check(R.Stolen(240, 1, 10) == plain and R.Stolen(240, 1, 10, 0 / 0) == plain and R.Stolen(240, 1, 10, 0) == plain, "sem saber quanto rende, vale a máquina do nível")
	t.eq(R.Bag({ Kind = "invasion", Amount = 240 * 13, Level = 1, Flow = 26 }, 10), plain, "é a conta do malote")
	t.check(R.Stolen(120, 10, 1) == 1 and R.Stolen(0, 10, 1) == 0, "um cofre quase vazio nunca vira um malote de zero: o jogo acharia que ele não leva nada")
	t.check(R.Kmh(100, 10) == 100 and R.Kmh(100, 12) == 225 and R.Legs(10) == 0 and R.Legs(30) == 3, "o número da velocidade voa, as pernas quase não")

	-- o prédio
	t.eq(#R.Floors(1), 0, "o barraco não tem puxadinho")
	t.check(#R.Floors(2) == 1 and R.Floors(2)[1].Step == 2 and R.Floors(3)[1].Step == 3, "o puxadinho chega no 2 e o andar de cima no 3")
	for n = 4, 30 do
		local floors = R.Floors(n)
		local _, index, step = R.Ore(n)
		t.eq(#floors, index - 1, "no " .. n .. " um pavimento por minério")
		local ground = 0
		for i, f in floors do
			t.check(math.abs(f.Y - ground) < 1e-9, "um em cima do outro")
			t.eq(f.More, f.Step - 1, "e um pavimento a mais por nível dentro do minério")
			ground += R.Tall(f)
			t.eq(f.Top, i == #floors, "só o último tem o enfeite do telhado")
			t.eq(f.Step, if f.Top then step else R.Steps(f.Index), "os de baixo estão completos")
		end
	end

	-- a base cresce em TODO nível (dono, 29/12: "tem que ir aumentando a cada nível"), e ninguém passa por dentro dela
	for n = 5, 30 do
		local a, b = R.Masses(n - 1, -2), R.Masses(n, -2)
		t.check(b[2][3] >= a[2][3] + Book.Tower.Extra - 1e-9, "o " .. n .. " é mais alto que o " .. n - 1)
	end
	for n = 4, 30 do
		local roof, box = R.Roof(n), R.Masses(n, -2)
		t.check(roof > box[2][3] and roof < 230, "no " .. n .. " o telhado fica em cima do corpo")
		t.check(R.IsTower(n) and R.Within(n, -2, 0, 3, -3) and R.Within(n, -2, 14, 3, -20) and not R.Within(n, -2, 0, 3, 2) and not R.Within(n, -2, 14, 3, -3), "no " .. n .. ": a portaria e o prédio ocupam o lugar da casa")
	end
	t.check(not R.IsTower(3) and R.Roof(3) == 0 and #R.Masses(3, -2) == 1, "na madeira ainda é o barraco")
	-- o que cresce atrás da casa também não engole ninguém: quem sobe de nível de pé no quintal de trás sai para a frente da porta (Game/Home)
	t.check(not R.Behind(1, -2, 0, 3, -26), "no 1 o quintal de trás é livre")
	for n = 2, 3 do
		t.check(R.Behind(n, -2, 0, 3, -26) and R.Behind(n, -2, 9, 3, -30) and not R.Behind(n, -2, 11, 3, -26) and not R.Behind(n, -2, 0, 3, -10), "no " .. n .. " o puxadinho ocupa o meio do quintal")
	end
	t.check(not R.Behind(4, -2, 0, 3, -36) and R.Behind(5, -2, 0, 3, -36) and not R.Behind(5, -2, 12, 3, -36), "e o anexo do prédio, do 5 em diante")
	t.check(R.CrossesBack(2) and not R.CrossesBack(4) and R.CrossesBack(5) and not R.CrossesBack(1), "o muro de trás abre só quando algo passa por ele")

	-- as peças do modelo que cada passo mostra
	t.check(R.Keeps("Corpo_AABBCC", 1, false) and R.Keeps("P2_Sacada_AABBCC", 2, false) and R.Keeps("Topo3_Caixa_AABBCC_Metal", 3, true), "o que já chegou fica")
	t.check(not R.Keeps("P3_Anexo_AABBCC", 2, true) and not R.Keeps("Topo_Laje_AABBCC", 4, false) and not R.Keeps("Topo4_Mascote_AABBCC", 3, true), "o que falta sai")
	t.check(R.Keeps("P_AABBCC", 1, false) and R.Keeps("Topografia_AABBCC", 1, false), "só o prefixo exato conta")

	-- o malote vale na escala de quem entrega
	t.eq(R.Bag({ Kind = "shop", Amount = 60 }, 3), 60, "nos níveis de sempre, o preço da rua")
	t.eq(R.Bag({ Kind = "loot", Amount = 1000 }, 30), math.floor(1000 * R.Loot(30) + 0.5), "no 30, o mesmo roubo vale na escala dele")
	t.eq(R.Bag({ Kind = "invasion", Amount = 12.5, Level = 4 }, 4), 12.5, "cofre de alguém do mesmo nível: o valor exato")
	t.eq(R.Bag({ Kind = "invasion", Amount = 1000, Level = 2 }, 1), 500, "e o de alguém acima, os mesmos segundos da máquina dele")
	t.eq(R.Bag({ Kind = "invasion", Amount = 100, Level = 2, Neighbor = true }, 1), 100, "vizinho que está fora: é preço de loja")
	t.eq(R.Bag({ Kind = "treasure", Amount = 1 }, 30), 1, "tesouro não é dinheiro")
	t.check(R.Income(650) == 1 and math.abs(R.Income(income[20]) - R.Loot(20)) < 1e-6 and R.Income(0 / 0) == 1, "a mesma conta só com a renda")

	-- a foto da delegacia e a cela dizem o mesmo valor que a entrega pagaria: do cofre de alguém de outro nível, do tesouro de um andar, de um vizinho e de uma loja
	for name, m in {
		cofre = { Kind = "invasion", Amount = 1.92e9, Level = 15, Flow = 4.1e6, VictimId = 9, PickPos = "longe" },
		andar = { Kind = "invasion", Floor = 8, Amount = 1650000, Rate = 240 / 1650000, Per = 1 / 1650000, Level = 30 },
		vizinho = { Kind = "invasion", Neighbor = true, Amount = 40000, Level = 12 },
		loja = { Kind = "shop", ShopId = "Joalheria", Amount = 60000 },
		item = { Kind = "loot", ShopId = "Joalheria", Item = "RelogioOuro", Amount = 90000 },
	} do
		for _, level in { 1, 3, 10, 15, 22, 30 } do
			t.eq(R.Bag(R.Slip(m), level), R.Bag(m, level), name .. " para quem está no " .. level)
		end
		local slip = R.Slip(m)
		t.check(slip.Kind == m.Kind and slip.ShopId == m.ShopId and slip.Item == m.Item and slip.VictimId == nil and slip.PickPos == nil, name .. ": o crime vai junto, e nada do que é só do servidor")
	end
	local combat = t.readFile("avenida/src/ServerScriptService/Game/Combat.luau")
	t.check(string.find(combat, "LevelRules.Slip(bag)", 1, true) ~= nil and string.find(combat, "local LevelRules = require", 1, true) ~= nil, "é isso que o nocaute conta à tela")
end
