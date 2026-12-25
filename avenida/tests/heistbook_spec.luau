-- A lista de golpes do celular (HeistBook): ordem, estado de cada um e a sugestão
return function(t)
	local HB = t.require("ReplicatedStorage/Shared/HeistBook")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local list = HB.List()
	local ids = {}
	for i, h in list do
		ids[i] = h.Id
		t.check(i == 1 or h.Money > list[i - 1].Money, "do mais fácil ao mais rico")
		t.check(h.Danger >= 1 and h.Danger <= Config.Stars.Max, "perigo de 1 a 5")
		t.check(h.At.X > 0 and Config.Weapons[h.Weapon] ~= nil, h.Id .. " tem lugar e arma")
	end
	t.eq(table.concat(ids, " "), "Pastelaria Quiosque MuseuSol Posto Eletronicos Joalheria Cofrao")
	for id, shop in Config.Shops do
		t.eq(HB.Find(id) ~= nil, shop.Enabled == true, id .. " na lista só se está aberta no jogo")
	end
	t.eq(HB.Find("Nada"), nil)

	-- o estado: (tipo, segundos que faltam, estoque)
	local shop, museum = HB.Find("Posto"), HB.Find("MuseuSol")
	local kind, left, stock = HB.State(shop, { Now = 100, Stock = 2, Closed = false, RoundEndsAt = 250 })
	t.eq(kind, "open")
	t.eq(stock, 2)
	kind, left = HB.State(shop, { Now = 100, Stock = 0, Closed = true, RoundEndsAt = 250 })
	t.eq(kind, "closed")
	t.eq(left, 150)
	kind, left = HB.State(shop, { Now = 100, Stock = 2, RoundEndsAt = 250, Cooldown = 142 })
	t.eq(kind, "wait")
	t.eq(left, 42)
	kind, left = HB.State(shop, { Now = 100, Stock = 0, Closed = true, RoundEndsAt = 110, Cooldown = 142 })
	t.eq(kind, "closed", "sem estoque vem antes")
	t.eq(left, 42, "e vale o que demorar mais")
	t.eq((HB.State(shop, { Now = 100, Stock = 2, Cooldown = 99 })), "open")
	t.eq((HB.State(shop, { Now = 100 })), "open", "sem notícia do servidor não diz que fechou")
	t.eq((HB.State(museum, { Now = 100, HeldBy = 7, UserId = 1 })), "busy")
	t.eq((HB.State(museum, { Now = 100, HeldBy = 1, UserId = 1 })), "open", "sou eu")
	t.eq((HB.State(museum, { Now = 100, HeldBy = 0, UserId = 1, Cooldown = 160 })), "wait")
	-- o golpe do servidor inteiro (o Banco Cofrão) tem uma hora só de reabrir, a mesma para todos
	kind, left = HB.State(museum, { Now = 100, ReopenAt = 180 })
	t.eq(kind, "wait", "trancado para o servidor inteiro")
	t.eq(left, 80)
	kind, left = HB.State(museum, { Now = 100, ReopenAt = 180, Cooldown = 220 })
	t.eq(left, 120, "e vale o que demorar mais")
	t.eq((HB.State(museum, { Now = 200, ReopenAt = 180 })), "open")

	-- a sugestão: o mais rico aberto para a arma que a pessoa tem
	local function pick(weapons, closed)
		local h = HB.Pick(weapons, function(e)
			return not (closed and closed[e.Id])
		end)
		return h and h.Id
	end
	t.eq(pick({ Soco = 1 }), "Pastelaria")
	t.eq(pick({ Soco = 1, Chinelo = 1 }), "Quiosque", "saindo do tutorial, a loja seguinte")
	t.eq(pick({ Soco = 1, Chinelo = 1 }, { Quiosque = true }), "Pastelaria")
	t.eq(pick({ Soco = 1, TacoMadeira = 1 }), "Posto")
	t.eq(pick({ Soco = 1, TacoMadeira = 1 }, { Posto = true }), "MuseuSol")
	t.eq(pick({ Pistola = 1 }), "Cofrao", "o maior de todos: o Banco")
	t.eq(pick({ Pistola = 1 }, { Cofrao = true }), "Joalheria", "enquanto o Banco não reabre")
	t.eq(pick(nil), "Pastelaria", "sem State, o primeiro")
	local all = {}
	for _, id in ids do
		all[id] = true
	end
	t.eq(pick({ Pistola = 1 }, all), nil, "tudo fechado: nenhuma")
	-- a arma certa ou melhor
	t.eq(HB.Ready(shop, { Soco = 1, TacoMadeira = 1 }), true)
	t.eq(HB.Ready(shop, { Soco = 1, Estilingue = 1 }), true)
	t.eq(HB.Ready(shop, { Soco = 1, Chinelo = 3 }), false)
end
