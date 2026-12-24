-- O dinheiro a mais (Game/Bonus): as contas se multiplicam, têm teto, e um sistema quebrado nunca tira nem inventa dinheiro
return function(t)
	local Bonus = t.require("ServerScriptService/Game/Bonus")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local warned = 0
	Bonus.Warn = function() warned += 1 end
	t.eq(Bonus.Of("a", "Rob"), 1, "sem ninguém, nada a mais")
	Bonus.Add("Passe", function(player, _) return if player == "a" then 2 else 1 end)
	Bonus.Add("Renascer", function(_, kind) return if kind == "Rob" then 1.5 else 1.25 end)
	t.eq(Bonus.Of("a", "Rob"), 3, "um multiplica o outro")
	t.eq(Bonus.Of("a", "Farm"), 2.5, "a máquina tem a conta dela")
	t.eq(Bonus.Of("b", "Rob"), 1.5, "cada um com o seu")
	t.eq(Bonus.Pay("a", "Rob", 35), 105, "o dinheiro sai inteiro")
	t.eq(Bonus.Pay("b", "Farm", 3), 4, "3,75 arredonda para 4")
	Bonus.Add("Renascer", function() error("quebrou") end)
	t.eq(Bonus.Of("a", "Rob"), 2, "o mesmo nome troca a conta; com erro vale 1")
	t.eq(warned, 1, "e avisa")
	for _, bad in { 0 / 0, math.huge, 0, -4, 0.5, "2", false } do
		Bonus.Add("Renascer", function() return bad :: any end)
		t.eq(Bonus.Of("a", "Rob"), 2, "número estranho (" .. tostring(bad) .. ") vale 1")
	end
	Bonus.Add("Renascer", function() return 1000 end)
	t.eq(Bonus.Of("a", "Rob"), Config.Bonus.Max, "tem teto")

	-- quem paga pergunta ao Bonus; o cofre roubado de outro jogador fica de fora
	local carry = t.readFile("avenida/src/ServerScriptService/Game/Carry.luau")
	t.check(string.find(carry, 'm.Kind ~= "invasion" then Registry.Bonus.Pay(player, "Rob", m.Amount)', 1, true) ~= nil, "a entrega paga com o bônus, menos a invasão")
	local economy = t.readFile("avenida/src/ServerScriptService/Game/Economy.luau")
	t.eq(select(2, string.gsub(economy, "Formulas%.FarmIncome", "")), 1, "o Economy só faz a conta da renda num lugar, com o bônus")
end
