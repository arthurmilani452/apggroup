-- As contas da tela dos presentes (Shared/GiftScreenRules): o tempo que a tela conta sozinha, os doze nichos e o que o botão da lateral mostra.
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Screen = t.require("ReplicatedStorage/Shared/GiftScreenRules")
	local LIST = Config.Gifts.List

	local function state(over: any?): any
		local s: any = { Since = 1000, Got = 0, Turn = 100000, Income = 10, Count = 0 }
		for k, v in over or {} do
			s[k] = v
		end
		return s
	end

	-- quem acabou de entrar: o primeiro é o próximo, os outros esperam
	local cells = Screen.Cells(state(), 1030)
	t.eq(#cells, 12, "doze nichos")
	t.eq(cells[1].Look, "next", "o primeiro está chegando")
	t.eq(cells[1].Left, 90, "faltam 90 segundos")
	t.eq(cells[2].Look, "wait", "o segundo espera")
	t.eq(cells[1].Part, 30 / 120, "quanto do caminho até ele já foi")
	-- passou o tempo: pronto, e o próximo é o segundo
	cells = Screen.Cells(state(), 1000 + 130)
	t.eq(cells[1].Look, "ready", "pronto")
	t.eq(cells[2].Look, "next", "agora o segundo")
	t.eq(cells[2].Left, 110, "contando")
	t.check(math.abs(cells[2].Part - 10 / 120) < 1e-6, "do primeiro até o segundo")
	-- pegou
	cells = Screen.Cells(state({ Got = 1 }), 1000 + 130)
	t.eq(cells[1].Look, "taken", "pego")
	-- o que vem em cada um
	t.eq(cells[1].Items[1].kind, "Money", "dinheiro no primeiro")
	t.eq(cells[1].Items[1].amount, LIST[1].Seconds * 10, "pela renda dele")
	t.eq(cells[12].Items[1].kind, "Cookie", "biscoito na caixa dourada")
	-- o dia acabou de virar e o State novo ainda não chegou: nada fica pronto com o tempo de ontem
	cells = Screen.Cells(state({ Turn = 1100 }), 1200)
	t.eq(cells[1].Look, "wait", "espera o servidor virar o dia")
	t.eq(Screen.Button(state({ Turn = 1100 }), 1200).Ready, 0, "e o botão também")

	-- o botão
	local b = Screen.Button(state(), 1030)
	t.eq(b.Text, "1:30", "o tempo do próximo")
	t.eq(b.Ready, 0, "nada pronto")
	b = Screen.Button(state(), 1000 + 250)
	t.eq(b.Ready, 2, "dois esperando")
	t.eq(b.Text, "1:50", "e o terceiro em 1:50")
	b = Screen.Button(state({ Got = 3 }), 1000 + 250)
	t.eq(b.Ready, 0, "pegou os dois")
	b = Screen.Button(state({ Got = 2 ^ 12 - 1 }), 1000 + 9000)
	t.eq(b.Text, "", "acabaram os de hoje: sem tempo")
	t.eq(b.Done, true, "e a tela sabe")
	t.eq(Screen.Button(nil, 5), nil, "sem estado não tem botão (o tutorial)")
	t.eq(Screen.Button({ Since = "x" }, 5), nil, "estado torto também não")

	-- os tempos escritos
	t.eq(Screen.Clock(0), "0:00", "zero")
	t.eq(Screen.Clock(59.2), "1:00", "arredonda para cima: nunca mostra 0:00 antes da hora")
	t.eq(Screen.Clock(720), "12:00", "doze minutos")
	t.eq(Screen.Mark(120), "2 MIN", "a etiqueta do primeiro")
	t.eq(Screen.Mark(3600), "1 H", "e a da caixa dourada")
	t.eq(Screen.Mark(2280), "38 MIN", "a do baú")

	-- o relógio da tela pode estar uns segundos atrás do servidor: nada negativo
	cells = Screen.Cells(state(), 990)
	t.eq(cells[1].Left, 120, "sem tempo negativo")
	t.eq(cells[1].Part, 0, "nem parte negativa")

	-- quem traz: com outro esperando abre no armário; o último vem com o pombo, e a caixa dourada sempre
	t.eq(Screen.Flies(state({ Got = 1 }), 1, 1000 + 250), false, "o 2 ainda espera")
	t.eq(Screen.Flies(state({ Got = 3 }), 2, 1000 + 250), true, "não sobrou nenhum")
	t.eq(Screen.Flies(state({ Got = 2 ^ 11 }), 12, 1000 + 9000), true, "a dourada")
	t.eq(Screen.Flies(nil, 1, 0), true, "sem estado não trava")

	-- o aviso da primeira vez: acabou o tutorial e ele nunca pegou nenhum
	t.eq(Screen.First(nil, state()), true, "o botão acabou de aparecer")
	t.eq(Screen.First(state(), state()), false, "já estava aparecendo")
	t.eq(Screen.First(nil, state({ Count = 3 })), false, "quem já conhece não vê de novo")
	t.eq(Screen.First(nil, nil), false, "sem botão, sem aviso")
end
