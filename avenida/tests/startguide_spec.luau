-- O guia do começo (StartRules.Guide): para onde a seta leva e o que a pílula diz. Nunca manda a uma loja em que a pessoa não pode comprar nada,
-- e conta que o cofre da casa também é dinheiro dela. E o aviso do fim do turbo (StartRules.Tell), que espera ela sair para a rua
return function(t)
	local S = t.require("ReplicatedStorage/Shared/StartRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local F = t.require("ReplicatedStorage/Shared/Formulas")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local T, C = Config.Tutorial, Config.Start
	local machine, slipper, register = F.FarmCost(T.FarmLevel), Config.Weapons[T.WeaponId].Price, Config.Shops[T.TargetShop].Money

	-- uma pergunta: o passo, o malote, a carteira, o cofre, está em casa?, está na avenida?, quantas entregas e se tem item na vitrine
	local function ask(step, x, memory)
		local all = { Step = step, Carrying = false, Wallet = 0, Vault = 0, Home = false, Away = false, Delivered = 1, Item = true }
		for key, value in x or {} do
			all[key] = value
		end
		return S.Guide(all, memory or {})
	end
	local function goal(step, x, memory)
		local got = ask(step, x, memory)
		return got and got.Goal .. " " .. got.Text
	end

	-- os três primeiros passos são os de sempre
	t.eq(goal(1, { Delivered = 0 }), T.TargetShop .. " TUT_1")
	t.eq(goal(2, { Delivered = 0 }), T.TargetShop .. " TUT_2")
	t.eq(goal(3, { Delivered = 0, Carrying = true }), "Base TUT_3")
	t.eq(goal(3, { Delivered = 0 }), T.TargetShop .. " TUT_2", "perdeu o malote no caminho: volta ao caixa, em vez de ir para casa de mãos vazias")
	t.eq(S.Guide({ Step = 0 }, {}), nil)
	t.eq(S.Guide({ Step = T.Steps + 1 }, {}), nil, "acabou o tutorial: o guia se cala")

	-- com o malote na mão, em qualquer passo, só a casa
	t.eq(goal(4, { Carrying = true, Wallet = 999 }), "Base TUT_3")
	t.eq(goal(5, { Carrying = true, Wallet = 999 }), "Base TUT_3")

	-- o passo 4 (a máquina): com o dinheiro na mão, o botão da Base em casa e a seta para casa na rua
	local home = ask(4, { Wallet = machine, Home = true })
	t.check(home.Goal == "Base" and home.Text == "TUT_4" and home.Button == true, "em casa, a seta é a do botão")
	local street = ask(4, { Wallet = machine })
	t.check(street.Goal == "Base" and street.Text == "TUT_4" and not street.Button, "na rua o botão não abre nada: a seta leva para casa")
	-- faltou nota no chão: o que falta está no cofre dela
	t.eq(goal(4, { Wallet = machine - 2, Vault = 60, Home = true }), "Vault TUT_VAULT")
	t.eq(goal(4, { Wallet = 10, Vault = 20, Item = false }), T.TargetShop .. " TUT_ROB", "nem com o cofre dá: mais um roubo")

	-- o passo 5 (o Chinelo): nunca ao Ferro-Velho sem poder comprar
	t.eq(goal(5, { Wallet = slipper }), "JunkShop TUT_5")
	t.eq(goal(5, { Wallet = slipper, Home = true, Vault = 5000 }), "JunkShop TUT_5", "já dá: direto comprar")
	for wallet = 0, slipper - 1, 20 do
		for vault = 0, 1200, 60 do
			for _, place in { "Home", "Away", "Plaza" } do
				local got = goal(5, { Wallet = wallet, Vault = vault, Home = place == "Home", Away = place == "Away" })
				t.check(got ~= "JunkShop TUT_5", "com $" .. wallet .. " na carteira, o Ferro-Velho não")
			end
		end
	end
	-- em casa e com o cofre valendo um roubo: primeiro ele
	t.eq(goal(5, { Wallet = 0, Vault = register, Home = true }), "Vault TUT_VAULT")
	t.eq(goal(5, { Wallet = 0, Vault = register - 1, Home = true }), "Loot TUT_LOOT")
	-- o cofre enche sozinho: esvaziou, ele não chama de novo até ela dar uma volta na rua
	local memory = {}
	t.eq(goal(5, { Wallet = 0, Vault = 62, Home = true }, memory), "Vault TUT_VAULT")
	t.eq(goal(5, { Wallet = 30, Vault = 0, Home = true }, memory), "Loot TUT_LOOT")
	t.eq(goal(5, { Wallet = 30, Vault = 65, Home = true }, memory), "Loot TUT_LOOT", "ficou em casa: continua mandando para a rua")
	t.eq(goal(5, { Wallet = 30, Vault = 65, Home = false }, memory), "Loot TUT_LOOT")
	t.eq(goal(5, { Wallet = 30, Vault = 65, Home = true, Delivered = 2 }, memory), "Vault TUT_VAULT", "voltou de um roubo: o cofre encheu de novo")
	t.eq(goal(5, { Wallet = 60, Vault = slipper - 60, Home = true }, { Full = false }), "Vault TUT_VAULT", "com o cofre já dá para comprar: vai buscar")
	-- na rua: com o cofre dá; mas quem já está na avenida termina o roubo antes
	t.eq(goal(5, { Wallet = 80, Vault = 90 }), "Vault TUT_VAULT")
	t.eq(goal(5, { Wallet = 80, Vault = 90, Away = true }), "Loot TUT_LOOT")
	-- a segunda volta traz uma coisa nova: a vitrine. Da terceira em diante, ou sem item, o caixa
	t.eq(goal(5, { Wallet = 80, Delivered = 1 }), "Loot TUT_LOOT")
	t.eq(goal(5, { Wallet = 80, Delivered = 1, Item = false }), T.TargetShop .. " TUT_ROB")
	t.eq(goal(5, { Wallet = 80, Delivered = 2 }), T.TargetShop .. " TUT_ROB")
	-- a conta do começo: o primeiro caixa e as notas pagam o Chinelo. Da festa da entrega ela já vai comprar, sem outra volta antes
	-- (a 150 faltavam uns 50, e era preciso ir ao cofre ou à rua de novo)
	local pocket = register + C.Notes * C.Value
	t.eq(pocket, slipper, "da primeira entrega à primeira arma, sem sobra nem falta")
	t.eq(goal(5, { Wallet = pocket, Vault = 0, Home = true }), "JunkShop TUT_5")

	-- o número da pílula: começa no 1, nunca volta e acaba no último
	local before = 1
	for step = 1, T.Steps do
		t.check(T.Count[step] >= before and T.Count[step] <= before + 1, "passo " .. step)
		before = T.Count[step]
	end
	t.check(T.Count[1] == 1 and T.Count[2] == 1 and T.Count[3] == 2 and T.Count[T.Steps] == 3 and #T.Count == T.Steps, "roubar, levar e se armar")

	-- tudo o que ele responde existe: o texto nos dois idiomas (no máximo 4 palavras depois do número, como sempre) e o desenho
	for step = 1, T.Steps do
		for _, x in { {}, { Carrying = true }, { Home = true, Vault = 200 }, { Wallet = 999 }, { Item = false }, { Wallet = 999, Home = true } } do
			local got = ask(step, x)
			t.check(Strings.pt[got.Text] and Strings.en[got.Text], got.Text .. " nos dois idiomas")
			t.check(type(AssetIds[got.Icon]) == "string" and AssetIds[got.Icon] ~= "", "desenho " .. got.Icon)
		end
	end
	for _, language in { "pt", "en" } do
		for _, key in { "TUT_ROB", "TUT_LOOT" } do
			local _, spaces = Strings[language][key]:gsub(" ", "")
			t.check(spaces <= 3 and utf8.len(Strings[language][key]) <= 18, key .. ": curto, cabe na pílula do progresso")
		end
		-- o cofre conta quanto já tem lá: é o que faz a pessoa querer ir. Nele a pílula não mostra o progresso, e o texto fica com o lugar dele
		local vault = Strings[language].TUT_VAULT
		t.check(vault:find("{money}", 1, true) ~= nil, "TUT_VAULT diz quanto tem no cofre")
		t.check(utf8.len((vault:gsub("{money}", "$1.200"))) <= 32, "TUT_VAULT cabe na pílula sem o progresso")
	end

	-- qual item da vitrine: o que vale mais, fora o Lendário (tem a tranca) e o que já saiu
	t.eq(S.Item({ { Slot = 1, Rarity = "Comum" }, { Slot = 3, Rarity = "Raro" }, { Slot = 4, Rarity = "Epico" }, { Slot = 5, Rarity = "Lendario" } }), 4)
	t.eq(S.Item({ { Slot = 1, Rarity = "Comum" }, { Slot = 3, Rarity = "Raro" } }), 3)
	t.eq(S.Item({ { Slot = 2, Rarity = "Comum" }, { Slot = 1, Rarity = "Comum" } }), 1, "empate: o primeiro lugar")
	t.eq(S.Item({ { Slot = 5, Rarity = "Lendario" } }), nil)
	t.eq(S.Item({}), nil)

	-- o aviso do fim do turbo: depois da festa da entrega, e só na rua (é lá que ela sente falta dele). Em casa ele cairia em cima da compra da
	-- máquina, da ida ao cofre ou da cena da porta, que são outras ordens: ali ele espera o tempo que for
	t.check(not S.Tell(C.EndDelay - 0.1, 5, true), "a festa da primeira entrega vem antes")
	t.check(S.Tell(C.EndDelay, 5, true), "saiu para a rua")
	t.check(S.Tell(C.EndDelay, T.Steps + 1, true), "quem já tem tudo também recebe")
	for _, since in { C.EndDelay, C.EndWait, 600 } do
		t.check(not S.Tell(since, 4, false) and not S.Tell(since, 5, false), "em casa não, nem depois de " .. since .. " s")
	end
	t.check(not S.Tell(C.EndWait - 0.1, 4, true) and S.Tell(C.EndWait, 4, true), "foi para a rua sem comprar a máquina: espera um pouco e conta")
	t.check(C.EndWait > C.EndDelay and C.EndWait <= 90, "sem demorar demais")
end
