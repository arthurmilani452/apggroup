-- Estoque das lojas (parte D, Task 1): a rodada de 5 minutos do servidor e os 3 roubos por loja em cada rodada
return function(t)
	local SR = t.require("ReplicatedStorage/Shared/StockRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")

	t.eq(Config.ShopStock.Round, 300, "rodada de 5 minutos")
	t.eq(Config.ShopStock.PerRound, 3, "3 roubos por loja em cada rodada")

	-- a rodada: contada de 0 em now // round, acaba no começo da seguinte
	local i, ends = SR.RoundAt(0, 300)
	t.eq(i, 0, "RoundAt(0) índice")
	t.eq(ends, 300, "RoundAt(0) fim")
	i, ends = SR.RoundAt(299.9, 300)
	t.eq(i, 0, "RoundAt(299,9) ainda na 0")
	t.eq(ends, 300, "RoundAt(299,9) fim")
	i, ends = SR.RoundAt(300, 300)
	t.eq(i, 1, "RoundAt(300) já é a 1")
	t.eq(ends, 600, "RoundAt(300) fim")
	i, ends = SR.RoundAt(1765843210.25, 300) -- relógio do servidor (segundos Unix)
	t.eq(i, math.floor(1765843210.25 / 300))
	t.eq(ends, (i + 1) * 300)

	local shops = { "Pastelaria", "Quiosque" }

	-- três roubos deixam a loja sem estoque; o quarto é recusado; as outras lojas não mudam
	local s = SR.New(0, 3, shops)
	t.eq(s.Index, 0)
	t.eq(SR.Left(s, "Pastelaria"), 3, "começa cheia")
	t.check(SR.CanTake(s, "Pastelaria", false))
	t.check(SR.Take(s, "Pastelaria", false), "1º")
	t.check(SR.Take(s, "Pastelaria", false), "2º")
	t.check(SR.Take(s, "Pastelaria", false), "3º")
	t.eq(SR.Left(s, "Pastelaria"), 0, "três roubos: sem estoque")
	t.check(not SR.CanTake(s, "Pastelaria", false), "fechada")
	t.eq(SR.Take(s, "Pastelaria", false), false, "o quarto é recusado")
	t.eq(SR.Left(s, "Pastelaria"), 0, "não fica negativo")
	t.eq(SR.Left(s, "Quiosque"), 3, "a outra loja não muda")

	-- tutorial na Pastelaria (exempt): nunca bloqueia nem gasta
	t.check(SR.CanTake(s, "Pastelaria", true), "isento passa com a loja fechada")
	t.check(SR.Take(s, "Pastelaria", true), "isento leva com a loja fechada")
	t.eq(SR.Left(s, "Pastelaria"), 0)
	local q = SR.New(0, 3, shops)
	t.check(SR.Take(q, "Pastelaria", true))
	t.eq(SR.Left(q, "Pastelaria"), 3, "Take isento não gasta")

	-- loja fora da lista (desligada no Config): sem estoque, só o isento passa
	t.eq(SR.Left(s, "Banco"), 0)
	t.check(not SR.CanTake(s, "Banco", false))
	t.eq(SR.Take(s, "Banco", false), false)

	-- último estoque: dois jogadores no mesmo instante, só o primeiro leva; o outro não tira nada de ninguém
	local last = SR.New(7, 3, shops)
	SR.Take(last, "Quiosque", false)
	SR.Take(last, "Quiosque", false)
	t.eq(SR.Left(last, "Quiosque"), 1)
	t.eq(SR.Take(last, "Quiosque", false), true, "último estoque: o primeiro leva")
	t.eq(SR.Take(last, "Quiosque", false), false, "último estoque: o segundo recebe FECHADA")
	t.eq(SR.Left(last, "Quiosque"), 0)

	-- devolver (o malote não saiu depois do Take): volta 1, nunca passa do cheio, isento não mexe
	t.check(SR.Put(last, "Quiosque", false))
	t.eq(SR.Left(last, "Quiosque"), 1, "devolveu 1")
	SR.Put(last, "Quiosque", false)
	SR.Put(last, "Quiosque", false)
	SR.Put(last, "Quiosque", false)
	t.eq(SR.Left(last, "Quiosque"), 3, "não passa do cheio")
	SR.Take(last, "Quiosque", false)
	t.eq(SR.Put(last, "Quiosque", true), false, "isento não devolve (não gastou)")
	t.eq(SR.Left(last, "Quiosque"), 2)

	-- virada no meio: a rodada seguinte começa cheia; Roll troca o estado só quando a rodada do instante mudou
	local old = SR.New(0, 3, shops)
	for _ = 1, 3 do
		SR.Take(old, "Pastelaria", false)
	end
	t.eq(SR.Left(SR.New(1, 3, shops), "Pastelaria"), 3, "New da rodada seguinte volta a 3")
	local same, turned = SR.Roll(old, 299.99, 300, 3, shops)
	t.check(same == old and not turned, "ainda na mesma rodada: o mesmo estado")
	t.check(not SR.CanTake(same, "Pastelaria", false), "e ainda fechada")
	-- começou a segurar E na rodada 0 (fechada para os outros) e o Triggered chega depois da virada: vale a rodada do instante
	local now, turned2 = SR.Roll(old, 300.01, 300, 3, shops)
	t.check(turned2, "virou")
	t.eq(now.Index, 1)
	t.eq(SR.Left(now, "Pastelaria"), 3, "virada no meio: cheia de novo")
	t.check(SR.Take(now, "Pastelaria", false), "o Triggered depois da virada leva")
	t.eq(SR.Left(now, "Pastelaria"), 2)
	t.eq(SR.Left(old, "Pastelaria"), 0, "o estado velho não muda")
	-- o contrário: com estoque na rodada 0, o Triggered da rodada 1 gasta da rodada 1 (a 0 não conta mais)
	local before = SR.New(0, 3, shops)
	local after = SR.Roll(before, 600.5, 300, 3, shops)
	t.eq(after.Index, 2, "pulou duas rodadas (servidor parado): a do instante")
	SR.Take(after, "Quiosque", false)
	t.eq(SR.Left(before, "Quiosque"), 3)
	t.eq(SR.Left(after, "Quiosque"), 2)
end
