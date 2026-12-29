-- O que o Ferro-Velho escreve (ShopView): os textos do botão principal, a comparação e a arma em que a loja abre
return function(t)
	local V = t.require("ReplicatedStorage/Shared/ShopView")
	local PurchaseRules = t.require("ReplicatedStorage/Shared/PurchaseRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")

	local function snap(over)
		local s = { Wallet = 0, Parts = 0, Weapons = { Soco = 1 }, Blueprints = {}, Pistons = {}, Decoders = {}, House = 1, Fence = 1, Farm = 1, Stamina = 1 }
		for k, v in over or {} do
			s[k] = v
		end
		return s
	end

	-- os seis textos
	local b = V.Button(snap({ Wallet = 150 }), "Weapon", "Chinelo")
	t.eq(b.Ok, true) t.eq(b.Key, "SHOP_BTN_BUY") t.eq(b.Kind, "Weapon") t.eq(b.Money, 150) t.eq(b.Note, nil)
	b = V.Button(snap({ Wallet = 149 }), "Weapon", "Chinelo")
	t.eq(b.Ok, false) t.eq(b.Key, "SHOP_BTN_MONEY") t.eq(b.Args.amount, 1)
	b = V.Button(snap({ Wallet = 100, Parts = 4, Weapons = { Soco = 1, Chinelo = 1 } }), "Weapon", "Chinelo")
	t.eq(b.Ok, true) t.eq(b.Key, "SHOP_BTN_STAR") t.eq(b.Kind, "Star", "a arma que ele já tem pede a estrela") t.eq(b.Money, 100) t.eq(b.Parts, 4)
	b = V.Button(snap({ Wallet = 100, Parts = 1, Weapons = { Soco = 1, Chinelo = 1 } }), "Weapon", "Chinelo")
	t.eq(b.Key, "SHOP_BTN_PARTS") t.eq(b.Args.n, 3)
	b = V.Button(snap({ Wallet = 100, Parts = 3, Weapons = { Soco = 1, Chinelo = 1 } }), "Weapon", "Chinelo")
	t.eq(b.Key, "SHOP_BTN_PART", "falta uma: no singular")
	b = V.Button(snap({ Wallet = 0, Parts = 0, Weapons = { Soco = 1, Chinelo = 1 } }), "Weapon", "Chinelo")
	t.eq(b.Key, "SHOP_BTN_MONEY", "faltam dinheiro e Peças: o dinheiro primeiro")
	b = V.Button(snap({ Wallet = 1e9, Parts = 1e9, Weapons = { Soco = 3 } }), "Weapon", "Soco")
	t.eq(b.Ok, true) t.eq(b.Key, "SHOP_BTN_STAR", "com os 30 níveis abertos, o Aço se compra")
	local Book = t.require("ReplicatedStorage/Shared/LevelBook")
	local open = Book.Open
	Book.Open = 10 -- (num pacote que só vai até o Ferro)
	b = V.Button(snap({ Wallet = 1e9, Parts = 1e9, Weapons = { Soco = 3 } }), "Weapon", "Soco")
	t.eq(b.Ok, false) t.eq(b.Key, "SHOP_BTN_ORE", "o Aço ainda não abriu") t.eq(b.Ore, "ORE_Aco") t.eq(b.Money, 0)
	Book.Open = open
	b = V.Button(snap({ Wallet = 1e22, Parts = 1e9, Weapons = { Soco = 8 } }), "Weapon", "Soco")
	t.eq(b.Ok, false) t.eq(b.Key, "SHOP_BTN_MAX", "no Diamante acabou") t.eq(b.Ore, nil)

	-- com e sem a Planta
	b = V.Button(snap({ Wallet = 25000 }), "Weapon", "PeDeCabra")
	t.eq(b.Ok, false) t.eq(b.Key, "SHOP_BTN_BLUEPRINT") t.eq(b.Note, nil)
	b = V.Button(snap({ Wallet = 5000 }), "Weapon", "PeDeCabra")
	t.eq(b.Key, "SHOP_BTN_MONEY") t.eq(b.Args.amount, 20000) t.eq(b.Note, "SHOP_NOTE_BLUEPRINT")
	b = V.Button(snap({ Wallet = 25000, Blueprints = { PeDeCabra = true } }), "Weapon", "PeDeCabra")
	t.eq(b.Ok, true) t.eq(b.Key, "SHOP_BTN_BUY")
	b = V.Button(snap({ Wallet = 1, Blueprints = { PeDeCabra = true } }), "Weapon", "PeDeCabra")
	t.eq(b.Key, "SHOP_BTN_MONEY") t.eq(b.Note, nil, "já tem a Planta")

	-- pistões e decodificadores
	t.eq(V.Button(snap({ Wallet = 3000 }), "Piston", "Ferro").Key, "SHOP_BTN_BUY")
	t.eq(V.Button(snap({ Wallet = 2000 }), "Piston", "Ferro").Args.amount, 1000)
	t.eq(V.Button(snap({ Wallet = 1e9 }), "Decoder", "Raro").Key, "SHOP_ONLY_HEIST")

	-- o texto nunca discorda da regra do servidor: para toda arma e vários bolsos, Ok é o mesmo do Validate
	for _, id in V.Weapons() do
		for _, wallet in { 0, 99, 500, 24999, 25000, 4000000, 1e9 } do
			for _, parts in { 0, 3, 1000 } do
				for star = 0, 8 do
					for _, plan in { false, true } do
						local s = snap({ Wallet = wallet, Parts = parts, Weapons = { [id] = if star > 0 then star else nil }, Blueprints = { [id] = plan or nil } })
						local view = V.Button(s, "Weapon", id)
						t.eq(view.Ok, (PurchaseRules.Validate(s, view.Kind, id)))
						t.check(Strings.pt[view.Key] ~= nil and Strings.en[view.Key] ~= nil, "sem texto: " .. view.Key)
						t.check(view.Args.amount == nil or view.Args.amount > 0, "falta de dinheiro zerada")
					end
				end
			end
		end
	end

	-- a comparação: verde melhora, laranja piora; na espera menos é melhor
	local s = snap({ Weapons = { Soco = 1, Chinelo = 1 } })
	local rows, shown = V.Compare(s, "Chinelo", "TacoMadeira")
	t.eq(shown, 1)
	t.eq(rows[1].Now, 19) t.eq(rows[1].New, 27) t.eq(rows[1].Better, 1)
	t.eq(rows[2].Now, 15) t.eq(rows[2].New, 6) t.eq(rows[2].Better, -1)
	t.eq(rows[3].Now, 0.7) t.eq(rows[3].New, 0.8) t.eq(rows[3].Better, -1, "esperar mais é pior")
	t.eq(V.Compare(s, "TacoMadeira", "Pistola")[3].Better, 1, "esperar menos é melhor")
	-- a arma em uso contra ela mesma mostra o que a próxima estrela dá
	rows, shown = V.Compare(s, "Chinelo", "Chinelo")
	t.eq(shown, 2)
	t.eq(rows[1].Better, 1) t.eq(rows[2].Better, 0) t.eq(rows[3].Better, 0)
	rows, shown = V.Compare(snap({ Weapons = { Chinelo = 3 } }), "Chinelo", "Chinelo")
	t.eq(shown, 4) t.eq(rows[1].Better, 1)
	rows, shown = V.Compare(snap({ Weapons = { Chinelo = 8 } }), "Chinelo", "Chinelo")
	t.eq(shown, 8, "no Diamante não há próximo") t.eq(rows[1].Better, 0)
	for _, using in V.Weapons() do
		for _, id in V.Weapons() do
			for _, r in (V.Compare(s, using, id)) do
				t.check(r.FillNow > 0 and r.FillNow <= 1 and r.FillNew > 0 and r.FillNew <= 1, "barra fora de 0 a 1")
			end
		end
	end

	-- onde a loja abre e a arma em uso
	t.eq(V.First(snap()), "Chinelo")
	t.eq(V.First(s), "TacoMadeira")
	t.eq(V.Best(s), "Chinelo")
	t.eq(V.Best(snap({ Weapons = {} })), "Soco")
	local all = {}
	for _, id in V.Weapons() do
		all[id] = 1
	end
	t.eq(V.First(snap({ Weapons = all })), "BazucaGrana", "tem todas: abre na melhor")
	t.eq(#V.Weapons(), 10)
	-- a escada dos oito minérios: o que já subiu, o próximo, e os que ainda não abriram
	local function ladder(): string
		local states = {}
		for i, step in V.Ladder(snap({ Weapons = { Chinelo = 2 } }), "Chinelo") do
			states[i] = step.State
		end
		return table.concat(states, " ")
	end
	t.eq(ladder(), "own own next later later later later later", "com os 30 níveis abertos")
	Book.Open = 10
	t.eq(ladder(), "own own next shut shut shut shut shut", "num pacote que só vai até o Ferro")
	Book.Open = open
	for i, s2 in V.Ladder(snap({ Weapons = { Chinelo = 2 } }), "Chinelo") do
		t.eq(s2.Star, i)
		t.check(Strings.pt[s2.Ore] ~= nil and Strings.en[s2.Ore] ~= nil, "o nome do minério: " .. s2.Ore)
	end
	t.eq(V.Ladder(snap(), "Chinelo")[1].State, "next", "sem a arma, o próximo é a de madeira")
	t.eq(V.Ladder(snap(), "Chinelo")[2].State, "later")
	t.eq(V.Tone(8)[1], "#9FDDF2")
	t.eq(V.Weapons()[1], "Soco")

	-- cada arma e peça tem cor de fundo e uma frase do mecânico nos dois idiomas
	for _, id in V.Weapons() do
		t.check(type(Config.UI.Panel.Shop.CardColors[id]) == "string", "sem cor: " .. id)
		t.check(Strings.pt["SHOP_SAY_" .. id] ~= nil and Strings.en["SHOP_SAY_" .. id] ~= nil, "sem frase: " .. id)
	end

	-- a aba Fuga
	b = V.Button(snap({ Wallet = 2500 }), "Escape", "Smoke")
	t.eq(b.Ok, true) t.eq(b.Key, "SHOP_BTN_BUY") t.eq(b.Money, 2500)
	b = V.Button(snap({ Wallet = 300 }), "Escape", "Banana")
	t.eq(b.Key, "SHOP_BTN_MONEY") t.eq(b.Args.amount, 500)
	b = V.Button(snap({ Wallet = 1e9, Escape = { Smoke = 3, Banana = 0, Skate = true } }), "Escape", "Smoke")
	t.eq(b.Ok, false) t.eq(b.Key, "SHOP_BTN_MAX")
	b = V.Button(snap({ Wallet = 1e9, Escape = { Smoke = 3, Banana = 0, Skate = true } }), "Escape", "Skate")
	t.eq(b.Ok, false) t.eq(b.Key, "SHOP_YOURS")
end
