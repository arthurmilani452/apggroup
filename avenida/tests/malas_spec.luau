-- As malas trancadas: as contas (Shared/MalaRules), o servidor (Game/Malas, com perfil e envios de mentira) e onde elas entram no jogo.
return function(t)
	local M = t.require("ReplicatedStorage/Shared/MalaRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.Malas
	local HOUR = 3600
	local T0 = 1798100000

	-- o sorteio de mentira: devolve os números da lista, em ordem (e reclama se pedirem mais)
	local function dice(...)
		local list, i = { ... }, 0
		return function()
			i += 1
			assert(list[i], "pediu um sorteio a mais")
			return list[i]
		end
	end
	local function box(over)
		local state = { List = {}, Dry = 0, Given = 2, Found = {} }
		for k, v in over or {} do
			state[k] = v
		end
		return state
	end
	local function bag(shop, over)
		local m = { Kind = "shop", Amount = 60, ShopId = shop or "Pastelaria" }
		for k, v in over or {} do
			m[k] = v
		end
		return m
	end

	-- os números do dono -------------------------------------------------------------------------------------------------
	t.eq(table.concat(C.Order, " "), "Comum Rara Epica Lendaria", "as quatro malas")
	for kind, want in { Comum = { 1, 30 * 60, 0.15 }, Rara = { 2, 2 * HOUR, 0.35 }, Epica = { 3, 6 * HOUR, 0.7 }, Lendaria = { 3, 12 * HOUR, 1 } } do
		local def = C.Kinds[kind]
		t.eq(def.Locks, want[1], kind .. ": cadeados")
		t.eq(def.Time, want[2], kind .. ": tempo")
		t.eq(def.Find, want[3], kind .. ": chance do achado")
	end
	t.eq(C.Slots, 3, "três lugares na bancada")
	t.eq(C.Chance, 1 / 8, "uma em oito")
	t.eq(C.Pity, 12, "depois de doze sem mala, vem")
	t.eq(#C.Zones, Config.Map.ActiveZones, "um peso por zona aberta")
	for zone, weights in C.Zones do
		local sum = 0
		for _, w in weights do sum += w end
		t.eq(sum, 100, "zona " .. zone .. ": os pesos somam 100")
		t.eq(#weights, #C.Order, "zona " .. zone .. ": um peso por mala")
	end
	t.eq(table.concat(C.Zones[1], "/"), "75/24/1/0", "zona 1")
	t.eq(table.concat(C.Zones[5], "/"), "30/42/21/7", "zona 5")
	t.eq(table.concat(C.Big.MuseuSol, "/"), "0/40/45/15", "Museu do Sol")
	t.eq(table.concat(C.Big.Cofrao, "/"), "0/0/60/40", "o Banco")
	t.check(Config.BigHeists.MuseuSol ~= nil, "o museu existe com este nome")
	-- a conta de quanto o jogo encurta foi feita com ESTES minutos (menos de 3% no pior jeito de jogar). Mudou um? refaça a conta
	t.eq(table.concat({ C.Kinds.Comum.Minutes, C.Kinds.Rara.Minutes, C.Kinds.Epica.Minutes, C.Kinds.Lendaria.Minutes }, "/"), "1/3/8/20", "minutos da máquina")
	t.eq(table.concat({ C.Kinds.Comum.Floor, C.Kinds.Rara.Floor, C.Kinds.Epica.Floor, C.Kinds.Lendaria.Floor }, "/"), "0.5/1/2/4", "o piso, em caixas da loja")
	-- os oito achados: dois por raridade, com nome, piada e desenho nos dois idiomas
	t.eq(#C.Finds, 8, "oito achados")
	local perKind, names = {}, {}
	for _, find in C.Finds do
		perKind[find.Kind] = (perKind[find.Kind] or 0) + 1
		t.check(names[find.Id] == nil, "achado repetido: " .. find.Id)
		names[find.Id] = true
		for _, lang in { "pt", "en" } do
			for _, key in { "ACHADO_" .. find.Id, "ACHADO_SAY_" .. find.Id } do
				t.check((Strings :: any)[lang][key] ~= nil, "falta " .. lang .. "." .. key)
			end
		end
	end
	for _, kind in C.Order do
		t.eq(perKind[kind], 2, kind .. ": dois achados")
		t.check(Strings.pt["MALA_NAME_" .. kind] ~= nil and Strings.en["MALA_NAME_" .. kind] ~= nil, "nome da mala " .. kind)
	end
	for _, id in { "MeiaDaSorte", "CanecaDoChefe", "DentaduraDeOuro", "PatoReal", "PerucaDoPrefeito", "ChuleEngarrafado", "OvoFritoDeCristal", "CoxinhaDeDiamante" } do
		t.check(names[id], "achado do contrato: " .. id)
	end

	-- o sorteio ------------------------------------------------------------------------------------------------------------
	local function roll(state, m, delivered, ...)
		local got = M.Roll(state, m, delivered, dice(...))
		return if got then got.Kind .. (if got.Start then ":" .. got.Start else "") else "nada"
	end
	t.eq(roll(box(), bag(), 50, 0.2), "nada", "não saiu")
	t.eq(roll(box(), bag(), 50, 0.1249, 0), "Comum", "saiu, a mais comum")
	t.eq(roll(box(), bag(), 50, 0.125), "nada", "na risca: não")
	t.eq(roll(box(), bag("Pastelaria"), 50, 0, 0.76), "Rara", "zona 1: rara")
	t.eq(roll(box(), bag("Pastelaria"), 50, 0, 0.9999), "Epica", "zona 1: nunca a de ouro")
	t.eq(roll(box(), bag("Joalheria"), 50, 0, 0.94), "Lendaria", "zona 5: a de ouro")
	t.eq(roll(box(), bag("Relojoaria"), 50, 0, 0.94), "Lendaria", "a lojinha da zona 5 também")
	t.eq(roll(box(), { Kind = "loot", ShopId = "Joalheria", Item = "x" }, 50, 0, 0.5), "Rara", "vitrine")
	t.eq(roll(box({ Dry = 11 }), bag(), 50, 0.9), "nada", "onze sem mala: ainda é sorte")
	t.eq(roll(box({ Dry = 12 }), bag(), 50, 0), "Comum", "doze sem mala: vem, sem sortear se vem")
	-- o museu e o Banco: sempre
	t.eq(roll(box(), bag("MuseuSol"), 50, 0), "Rara", "museu: sempre, da rara para cima")
	t.eq(roll(box(), bag("MuseuSol"), 50, 0.9), "Lendaria", "museu: a de ouro")
	t.eq(roll(box(), bag("Cofrao"), 50, 0.59), "Epica", "banco: a roxa")
	t.eq(roll(box(), { Kind = "Cofrao", Amount = 1 }, 50, 0.61), "Lendaria", "banco com o Kind dele")
	t.eq(roll(box(), { Kind = "novo", Amount = 1, ShopId = "Prefeitura" }, 50), "nada", "golpe que ninguém conhece: nada, sem erro")
	-- quem não ganha
	t.eq(roll(box(), { Kind = "invasion", Amount = 900, VictimId = 7 }, 50), "nada", "invasão de casa nunca dá mala")
	local full = box({ List = { { Slot = 1, Kind = "Rara", Ready = T0 }, { Slot = 2, Kind = "Rara", Ready = T0 }, { Slot = 3, Kind = "Comum", Ready = T0 } } })
	t.eq(roll(full, bag("MuseuSol"), 50), "nada", "bancada cheia: nem sorteia")
	t.eq(roll(box({ Dry = 99, List = full.List }), bag(), 50), "nada", "cheia, nem a devida")
	t.eq(roll(box(), bag(nil, { Mala = "Rara" }), 50), "nada", "um malote só leva uma")
	-- o começo: a 2ª entrega da vida e a 5ª
	t.eq(roll(box({ Given = 0 }), bag(), 0), "nada", "o primeiro roubo da vida: só o malote")
	t.eq(roll(box({ Given = 0 }), bag(), 1), "Comum:1", "o segundo: a primeira mala")
	t.eq(roll(box({ Given = 1 }), bag(), 2, 0.5), "nada", "o terceiro: sorte normal")
	t.eq(roll(box({ Given = 1 }), bag(), 3, 0, 0), "Comum", "o quarto: sorte normal, e saiu")
	t.eq(roll(box({ Given = 1 }), bag(), 4), "Rara:2", "o quinto: a rara")
	t.eq(roll(box({ Given = 0 }), bag("Joalheria"), 800), "Comum:1", "quem já joga há tempo também ganha a primeira")
	t.eq(roll(box({ Given = 1 }), bag("Joalheria"), 801), "Rara:2", "e a segunda")
	t.eq(roll(box({ Given = 0 }), bag("MuseuSol"), 800, 0.9), "Lendaria", "no museu vale o sorteio do museu; a do começo continua esperando")

	-- a chance de verdade, com muitos sorteios: uma a cada 6,6 entregas (o 1 em 8 e a garantida depois de 12)
	do
		local rng = t.require("ReplicatedStorage/Shared/Rng").new(20261225)
		local state = box()
		local count, gap, worst = 0, 0, 0
		for _ = 1, 40000 do
			local got = M.Roll(state, bag("Joalheria"), 50, function() return rng:NextFloat() end)
			local m = bag("Joalheria", { Mala = got and got.Kind })
			M.Deliver(state, m, 1, T0)
			state.List = {}
			gap += 1
			if got then
				count += 1
				worst, gap = math.max(worst, gap), 0
			end
		end
		t.check(math.abs(40000 / count - 6.59) < 0.2, "uma mala a cada " .. 40000 / count .. " entregas")
		t.eq(worst, 13, "nunca mais de doze entregas sem mala")
	end

	-- entregar -------------------------------------------------------------------------------------------------------------
	local state = box()
	local got = M.Deliver(state, bag(nil, { Mala = "Rara" }), 1, T0)
	t.eq(got.Slot .. " " .. got.Kind .. " " .. got.Ready - T0, "1 Rara 7200", "a rara no primeiro lugar, por 2 horas")
	t.eq(#state.List .. " " .. state.Dry, "1 0", "na bancada")
	t.eq(M.Deliver(state, bag(), 1, T0), nil, "entrega sem mala")
	t.eq(state.Dry, 1, "conta uma sem mala")
	got = M.Deliver(state, bag(nil, { Mala = "Lendaria" }), 1, T0 + 5)
	t.eq(got.Slot .. " " .. got.Ready - T0 - 5, "2 43200", "a de ouro no segundo, por 12 horas")
	t.eq(state.Dry, 0, "e a conta zera")
	M.Deliver(state, bag(nil, { Mala = "Comum" }), 1, T0)
	t.eq(state.List[3].Slot, 3, "a terceira")
	got = M.Deliver(state, bag(nil, { Mala = "Epica" }), 1, T0)
	t.check(got.Full == true and #state.List == 3, "cheia (malote que caiu de outro): não entra, e a tela avisa")
	t.eq(M.Deliver(state, bag(), 1, T0), nil, "cheia e sem mala")
	t.eq(state.Dry, 0, "com a bancada cheia ninguém sorteou: não conta")
	t.eq(M.Deliver(box(), { Kind = "invasion", Amount = 5 }, 1, T0), nil, "invasão")
	t.eq(M.Deliver(box(), bag(nil, { Mala = "Dourada" }), 1, T0), nil, "mala que não existe")
	-- o primeiro lugar livre é o do buraco, e as outras não mudam de lugar
	table.remove(state.List, 2)
	t.eq(M.Free(state), 2, "abriu a do meio: o lugar livre é o do meio")
	t.eq(M.Deliver(state, bag(nil, { Mala = "Rara" }), 1, T0).Slot, 2, "e a nova vai para lá")
	-- a do começo: abre em 3 minutos só para quem a ganhou
	state = box({ Given = 1 })
	got = M.Deliver(state, bag(nil, { Mala = "Comum", MalaStart = 1, MalaFor = 1 }), 1, T0)
	t.eq(got.Ready - T0 .. " " .. state.Given, "180 1", "a primeira abre em 3 minutos, e entregar não conta de novo")
	state = box({ Given = 0 })
	got = M.Deliver(state, bag(nil, { Mala = "Comum", MalaStart = 1, MalaFor = 1 }), 2, T0)
	t.eq(got.Ready - T0 .. " " .. state.Given, "1800 0", "outra pessoa pegou do chão: é uma mala comum, e a conta dela não anda")

	-- a garantida conta quando é DADA, não quando chega em casa: nas mãos de outra conta ela não se repete ---------------------
	state = box({ Given = 0 })
	t.eq(roll(state, bag(), 1) .. " " .. state.Given, "Comum:1 1", "a primeira já conta na mão")
	t.eq(roll(state, bag(), 1, 0.5), "nada", "o malote foi com outra pessoa: o roubo seguinte é sorte normal")
	t.eq(roll(state, bag(), 4) .. " " .. state.Given, "Rara:2 2", "a segunda também")
	t.eq(roll(state, bag(), 4, 0.5), "nada", "e não há terceira")
	state = box({ Dry = 12 })
	t.eq(roll(state, bag(), 50, 0) .. " " .. state.Dry, "Comum 0", "a devida depois de doze entregas também conta na mão")
	t.eq(roll(state, bag(), 50, 0.9), "nada", "e não vem outra em seguida")
	state = box({ Dry = 5 })
	t.eq(roll(state, bag(), 50, 0.9) .. " " .. state.Dry, "nada 5", "sem mala, o sorteio não mexe em nada")
	-- sumiu sem ninguém ficar com ela (a polícia, o tempo no chão): a vez volta para quem a ganhou, como sempre foi
	state = box({ Given = 0, Dry = 3 })
	got = M.Roll(state, bag(), 1, dice())
	M.Back(state, { Mala = got.Kind, MalaStart = got.Start, MalaDry = got.Dry })
	t.eq(state.Given .. " " .. state.Dry, "0 3", "a do começo ainda vem")
	state = box({ Dry = 14 })
	got = M.Roll(state, bag(), 50, dice(0))
	state.Dry = 2 -- entregou dois malotes sem mala antes de a do chão sumir
	M.Back(state, { Mala = got.Kind, MalaDry = got.Dry })
	t.eq(state.Given .. " " .. state.Dry, "2 14", "a devida também")
	state = box({ Given = 0 })
	M.Back(state, { Mala = "Comum", MalaStart = 1, MalaDry = "lixo" })
	t.eq(state.Given .. " " .. state.Dry, "0 0", "nunca fica abaixo de zero")

	-- um golpe, um sorteio: o malote seguinte do mesmo lugar, com o primeiro ainda na rua, é o mesmo golpe ----------------------
	local heists = {}
	t.eq(M.Once(heists, bag("Cofrao"), T0), true, "banco: a primeira pilha")
	t.eq(M.Once(heists, bag("Cofrao"), T0 + 8), false, "perdeu o malote lá dentro e pegou o resto: o mesmo golpe")
	t.eq(M.Once(heists, bag("Cofrao"), T0 + Config.BigHeists.Cofrao.Reopen), true, "o cofre reabriu: outro golpe")
	t.eq(M.Once(heists, bag("Pastelaria"), T0), true, "o caixa")
	t.eq(M.Once(heists, { Kind = "loot", ShopId = "Pastelaria", Item = "x" }, T0 + 5), false, "a vitrine dela, com o malote do caixa perdido: o mesmo roubo")
	t.eq(M.Once(heists, bag("Relojoaria"), T0 + 5), true, "outra loja: outro roubo")
	t.eq(M.Once(heists, bag("Pastelaria"), T0 + Config.Shops.Pastelaria.Reopen), true, "a loja reabriu: outro roubo")
	t.eq(M.Once(heists, bag("Joalheria"), T0), true, "a joalheria")
	M.Home(heists, bag("Joalheria"))
	t.eq(M.Once(heists, { Kind = "loot", ShopId = "Joalheria", Item = "x" }, T0 + 40), true, "entregou o malote: a vitrine é outro roubo, e sorteia")
	t.eq(M.Once(heists, { Kind = "invasion", Amount = 5 }, T0), false, "invasão não é golpe de dar mala")
	for _, id in { "MuseuSol", "Cofrao", "Pastelaria", "Relojoaria" } do
		t.check((t.require("ReplicatedStorage/Shared/ShopBook").Any(id).Reopen or 0) > 0, id .. ": tem hora de reabrir")
	end

	-- abrir ----------------------------------------------------------------------------------------------------------------
	local function open(st, slot, now, ...)
		return M.Open(st, slot, now, 100, 1, dice(...))
	end
	state = box({ List = { { Slot = 2, Kind = "Rara", Ready = T0 } } })
	local prize, why = open(state, 2, T0 - 1)
	t.eq(tostring(prize) .. " " .. why, "nil MALA_WAIT", "um segundo antes: não")
	prize, why = open(state, 1, T0)
	t.eq(tostring(prize) .. " " .. why, "nil MALA_NONE", "lugar vazio")
	for _, slot in { 0, 4, 2.5, "2", 0 / 0 } :: { any } do
		t.eq((open(state, slot, T0)), nil, "lugar torto: " .. tostring(slot))
	end
	t.eq(#state.List, 1, "e a mala continua lá")
	prize = open(state, 2, T0, 0.35)
	t.eq(prize.Kind .. " " .. prize.Money .. " " .. tostring(prize.Find), "Rara 18000 nil", "3 minutos da máquina, sem achado")
	t.eq(#state.List, 0, "saiu da bancada")
	t.eq(select(2, open(state, 2, T0)), "MALA_NONE", "de novo: nada")
	-- o achado: o mais raro que falta, até a raridade da mala
	state = box({ List = { { Slot = 1, Kind = "Lendaria", Ready = 0 } } })
	prize = open(state, 1, T0, 0.5, 0)
	t.eq(prize.Find, "OvoFritoDeCristal", "a de ouro traz o de ouro")
	t.eq(prize.New, true, "novo")
	t.eq(prize.Money, 20 * 60 * 100, "20 minutos da máquina")
	t.eq(prize.Extra, M.FindMoney("Lendaria", 100, 1), "e o prêmio de uma vez só dele")
	t.eq(state.Found.OvoFritoDeCristal, true, "no gancho")
	state = box({ List = { { Slot = 1, Kind = "Comum", Ready = 0 } }, Found = { MeiaDaSorte = true } })
	t.eq(open(state, 1, T0, 0.14, 0.99).Find, "CanecaDoChefe", "o outro da comum")
	state = box({ List = { { Slot = 1, Kind = "Comum", Ready = 0 } }, Found = { MeiaDaSorte = true, CanecaDoChefe = true } })
	prize = open(state, 1, T0, 0.14)
	t.eq(tostring(prize.Find) .. " " .. prize.Money .. " " .. tostring(prize.Rich), "nil 9000 true", "já tem os da raridade dela: metade a mais")
	t.eq(state.Found.PatoReal, nil, "e a comum nunca traz um raro")
	state = box({ List = { { Slot = 1, Kind = "Rara", Ready = 0 } }, Found = { DentaduraDeOuro = true, PatoReal = true, MeiaDaSorte = true } })
	t.eq(open(state, 1, T0, 0, 0).Find, "CanecaDoChefe", "sem os dela, um de baixo")
	-- os oito: a bancada dourada, uma vez
	local all = {}
	for i = 2, 8 do all[C.Finds[i].Id] = true end
	state = box({ List = { { Slot = 1, Kind = "Lendaria", Ready = 0 }, { Slot = 2, Kind = "Lendaria", Ready = 0 } }, Found = all })
	t.eq(M.Golden(state.Found), false, "sete: ainda não")
	prize = open(state, 1, T0, 0, 0)
	t.eq(prize.Find .. " " .. tostring(prize.All), "MeiaDaSorte true", "o oitavo fecha a coleção")
	t.eq(M.Golden(state.Found), true, "bancada dourada")
	prize = open(state, 2, T0, 0.9)
	t.eq(prize.Money .. " " .. tostring(prize.All), 1.5 * 120000 .. " false", "completa: metade a mais, e a festa foi só uma")

	-- o dinheiro: minutos da máquina, com o piso da zona da arma dela
	t.eq(M.Money("Comum", 2, 1), 120, "barraco: $120, dois roubos na Pastelaria")
	t.eq(M.Money("Lendaria", 2, 5), 160000, "máquina fraca com arma boa: quatro caixas da Joalheria")
	t.eq(M.Money("Lendaria", 650, 5), 780000, "a máquina no máximo")
	for level = 1, Config.Farm.MaxLevel do
		local last = 0
		for _, kind in C.Order do
			local money = M.Money(kind, Formulas.FarmIncome(level), 1)
			t.check(money > last, "nível " .. level .. ": quanto mais rara, mais vale")
			last = money
			if level < Config.Farm.MaxLevel then
				t.check(level < 5 or money < Formulas.FarmCost(level + 1), "nível " .. level .. ": da máquina 5 em diante, nem a de ouro paga sozinha o próximo nível")
			end
		end
	end
	t.eq(M.Zone({ Soco = 1 }), 1, "a zona da arma: soco")
	t.eq(M.Zone({ Soco = 1, Estilingue = 1 }), 5, "estilingue")
	t.eq(M.Zone(nil), 1, "sem armas no save")

	-- o save: antigo, estragado e do futuro ------------------------------------------------------------------------------------
	for name, raw in { nada = false, texto = "lixo", vazio = {}, torto = { List = "x", Dry = 0 / 0, Given = -3, Found = 7 } } :: { [string]: any } do
		local clean = M.Clean(if raw == false then nil else raw)
		t.eq(#clean.List .. " " .. clean.Dry .. " " .. clean.Given .. " " .. tostring(next(clean.Found)), "0 0 0 nil", "save " .. name)
	end
	local clean = M.Clean({
		List = {
			{ Kind = "Rara", Ready = T0 }, -- sem lugar (o formato do contrato)
			{ Slot = 1, Kind = "Epica", Ready = 0 / 0 }, -- hora estragada: pronta
			{ Slot = 1, Kind = "Comum", Ready = T0 }, -- lugar repetido
			{ Slot = 2, Kind = "Dourada", Ready = T0 }, -- não existe
			{ Slot = 9, Kind = "Comum", Ready = T0 }, -- a quarta
		},
		Dry = 3.7, Given = 99, Found = { MeiaDaSorte = true, Inventado = true, PatoReal = false },
	})
	t.eq(#clean.List, 3, "no máximo três, todas de verdade")
	local slots = {}
	for _, one in clean.List do
		slots[one.Slot] = one.Kind
	end
	t.check(slots[1] and slots[2] and slots[3], "cada uma no seu lugar")
	t.eq(clean.Dry .. " " .. clean.Given, "3 2", "os números voltam ao normal")
	t.eq(tostring(clean.Found.MeiaDaSorte) .. " " .. tostring(clean.Found.Inventado) .. " " .. tostring(clean.Found.PatoReal), "true nil nil", "só achado de verdade")

	-- o atributo do terreno: qualquer um que entra na casa vê a mesma bancada
	state = box({ List = { { Slot = 3, Kind = "Lendaria", Ready = T0 }, { Slot = 1, Kind = "Comum", Ready = T0 + 60 } }, Found = { PatoReal = true } })
	local seen = M.Decode(M.Encode(state))
	t.eq(seen.List[1].Kind .. " " .. seen.List[1].Slot .. " " .. seen.List[1].Ready - T0, "Comum 1 60", "a do primeiro lugar")
	t.eq(seen.List[2].Kind .. " " .. seen.List[2].Slot, "Lendaria 3", "a do terceiro")
	t.eq(tostring(seen.Found.PatoReal) .. " " .. tostring(seen.Found.MeiaDaSorte), "true nil", "os achados")
	for _, bad in { nil, "", "|", "1:9:9|1", "x", 5, "1:2|zzzzzzzz" } :: { any } do
		t.eq(#M.Decode(bad).List, 0, "texto torto: nada")
	end

	-- o relógio na tela
	t.eq(M.Clock(12 * HOUR), "12:00:00", "12 horas")
	t.eq(M.Clock(1 * HOUR + 42 * 60 + 9.2), "1:42:10", "horas, minutos e segundos: arredonda para cima, nunca mostra zero antes da hora")
	t.eq(M.Clock(HOUR), "1:00:00", "uma hora")
	t.eq(M.Clock(HOUR - 1), "59:59", "menos de uma hora: sem o zero na frente")
	t.eq(M.Clock(29 * 60 + 41), "29:41", "minutos e segundos")
	t.eq(M.Clock(5), "0:05", "os últimos segundos")
	t.eq(M.Clock(0.2), "0:01", "quase")
	t.eq(M.Clock(-4), "0:00", "pronta")
	t.eq(M.Clock(nil), "0:00", "torto")

	-- a placa da bancada: um número só, o da mala que abre primeiro
	local function board(list)
		local one = M.Next(box({ List = list }))
		return if one then one.Kind .. " " .. one.Slot else "nenhuma"
	end
	t.eq(board({}), "nenhuma", "bancada vazia")
	t.eq(board({ { Slot = 1, Kind = "Lendaria", Ready = T0 + 900 }, { Slot = 2, Kind = "Comum", Ready = T0 + 60 }, { Slot = 3, Kind = "Rara", Ready = T0 + 70 } }), "Comum 2", "a que abre primeiro")
	t.eq(board({ { Slot = 3, Kind = "Rara", Ready = T0 }, { Slot = 1, Kind = "Epica", Ready = T0 } }), "Epica 1", "empate: a do primeiro lugar")

	-- o servidor, com o perfil e os envios de mentira --------------------------------------------------------------------------
	local Malas = t.require("ServerScriptService/Game/Malas")
	Malas.Warn = function() end
	local function world(over)
		local w: any = { log = {}, allow = true, near = true, bonus = 1, now = T0, rolls = {} }
		w.data = { Wallet = 100, Farm = 1, Weapons = { Soco = 1 }, Stats = { Delivered = 10 }, Malas = { List = {}, Dry = 0, Given = 2, Found = {} } }
		for k, v in over or {} do
			w.data[k] = v
		end
		w.profile = { Data = w.data, CanSave = true, Final = false }
		w.system = Malas.Make({
			Profile = function(player) return if player.UserId == 1 then w.profile else w.other end,
			Owner = function(id) return if w.gone then nil elseif id == 1 then { UserId = 1 } else nil end,
			Allow = function() return w.allow end,
			Near = function() return w.near end,
			Now = function() return w.now end,
			Rand = function() return table.remove(w.rolls, 1) or error("sorteio a mais") end,
			Pay = function(_, amount) return amount * w.bonus end,
			Kept = function(_, got)
				table.insert(w.log, "guardou " .. got.Kind .. got.Slot)
				if w.broken then error("caiu") end
			end,
			Done = function(_, out)
				table.insert(w.log, "abriu " .. out.Kind .. " " .. out.Money + out.Extra)
				if w.broken then error("caiu") end
			end,
		})
		function w.open(slot, ...)
			w.rolls = { ... }
			local ok, out = w.system.Open({ UserId = 1 }, slot)
			return if ok then "sim " .. out.Money .. " " .. tostring(out.Find) else "nao " .. tostring(out)
		end
		return w
	end
	local P = { UserId = 1 }
	-- do roubo até a bancada: a mala viaja no registro do malote
	local w = world()
	w.rolls = { 0, 0.8 }
	local m = bag()
	t.eq(w.system.Roll(P, m), "Rara", "saiu uma rara")
	t.eq(m.Mala .. " " .. tostring(m.MalaStart) .. " " .. m.MalaFor, "Rara nil 1", "escrita no malote")
	got = w.system.OnDelivered(P, m)
	t.eq(got.Kind .. got.Slot .. " " .. got.Ready - T0, "Rara1 7200", "na bancada")
	t.eq(w.data.Malas.List[1].Kind, "Rara", "no save")
	t.eq(table.concat(w.log, ","), "guardou Rara1", "o jogo fica sabendo")
	t.eq(w.system.OnDelivered(P, bag()), nil, "entrega sem mala: nada para contar")
	t.eq(w.data.Malas.Dry, 1, "mas conta no save")
	w.rolls = {}
	t.eq(w.system.Roll(P, { Kind = "invasion", Amount = 5 }), nil, "invasão")
	-- abrir: a hora, o lugar, a distância e a taxa
	t.eq(w.open(1), "nao MALA_WAIT", "antes da hora")
	w.now = T0 + 7200
	w.near = false
	t.eq(w.open(1), "nao MALA_FAR", "da rua não abre")
	w.near, w.allow = true, false
	t.eq(w.open(1), "nao nil", "pedidos demais")
	w.allow = true
	t.eq(w.open(2), "nao MALA_NONE", "lugar vazio")
	t.eq(w.open("1"), "nao MALA_NONE", "texto no lugar do número")
	w.bonus = 2
	t.eq(w.open(1, 0.9), "sim 720 nil", "3 minutos da máquina 1, em dobro com o passe")
	t.eq(w.data.Wallet, 820, "na carteira")
	t.eq(#w.data.Malas.List, 0, "a mala foi embora")
	t.eq(w.open(1), "nao MALA_NONE", "dois pedidos juntos: só o primeiro acha")
	t.eq(w.data.Wallet, 820, "e paga uma vez")
	-- com achado: o prêmio dele cai junto, uma vez
	w = world({ Malas = { List = { { Slot = 2, Kind = "Epica", Ready = T0 }, { Slot = 3, Kind = "Lendaria", Ready = T0 } }, Dry = 0, Given = 2, Found = {} } })
	t.eq(w.open(2, 0.6, 0.9), "sim 960 ChuleEngarrafado", "a roxa")
	t.eq(w.data.Wallet, 100 + 960 + M.FindMoney("Epica", 2, 1), "dinheiro e o prêmio do achado")
	t.eq(w.data.Malas.Found.ChuleEngarrafado, true, "no gancho")
	-- o depois quebrado não desfaz nem repete
	w.broken = true
	t.eq(w.open(3, 0.2, 0.2), "sim 2400 OvoFritoDeCristal", "abre mesmo com o placar caído")
	t.eq(w.open(3), "nao MALA_NONE", "e não repete")
	m = bag(nil, { Mala = "Comum" })
	t.eq(w.system.OnDelivered(P, m).Slot, 1, "guardar também não depende do depois")
	-- quem não salva: não sorteia, não guarda, não abre
	for _, bad in { { CanSave = false }, { Final = true } } :: { any } do
		w = world({ Malas = { List = { { Slot = 1, Kind = "Rara", Ready = 0 } }, Dry = 99, Given = 2, Found = {} } })
		for k, v in bad do w.profile[k] = v end
		m = bag()
		t.eq(tostring(w.system.Roll(P, m)) .. tostring(m.Mala), "nilnil", "perfil que não salva: sem mala")
		t.eq(w.system.OnDelivered(P, bag(nil, { Mala = "Rara" })), nil, "nem guarda")
		t.eq(w.open(1), "nao nil", "nem abre")
		t.eq(w.system.State(P), nil, "nem State")
		t.eq(#w.data.Malas.List, 1, "e o save fica como estava")
	end
	w = world()
	w.profile = nil
	t.eq(w.system.Roll(P, bag()), nil, "sem perfil")
	-- save antigo (sem o campo) e estragado: funciona do mesmo jeito
	w = world({ Malas = "lixo", Stats = { Delivered = 300 } })
	m = bag("Joalheria")
	t.eq(w.system.Roll(P, m), "Comum", "quem já joga há tempo ganha a primeira")
	t.eq(w.system.OnDelivered(P, m).Ready - T0, 180, "que abre em 3 minutos")
	t.eq(w.data.Malas.Given, 1, "e o save fica certo")
	-- duas contas: a garantida que outra pessoa leva para casa já contou, e não se repete
	local function fresh()
		w = world({ Malas = { List = {}, Dry = 0, Given = 0, Found = {} }, Stats = { Delivered = 1 } })
		w.other = { Data = { Wallet = 0, Farm = 1, Weapons = {}, Stats = { Delivered = 9 }, Malas = { List = {}, Dry = 4, Given = 2, Found = {} } }, CanSave = true, Final = false }
		m = bag()
		return w.system.Roll(P, m)
	end
	local Q = { UserId = 2 }
	t.eq(fresh() .. " " .. w.data.Malas.Given, "Comum 1", "a primeira mala entra no save na hora em que é dada")
	t.eq(w.system.OnDelivered(Q, m).Ready - T0 .. " " .. #w.other.Data.Malas.List, "1800 1", "a outra conta leva para casa uma comum como as outras")
	w.now += 60 -- a loja reabriu
	w.rolls = { 0.5 }
	t.eq(w.system.Roll(P, bag()), nil, "e quem a ganhou não ganha a mesma de novo")
	t.eq(w.data.Malas.Given .. " " .. w.other.Data.Malas.Given, "1 2", "cada um com a sua conta")
	-- sumiu sem ninguém ficar com ela: volta a valer para quem a ganhou, uma vez só
	fresh()
	w.system.Gone(m)
	t.eq(w.data.Malas.Given .. " " .. tostring(m.Mala), "0 nil", "a polícia levou: a vez dela volta")
	w.data.Malas.Given = 2
	w.system.Gone(m)
	t.eq(w.data.Malas.Given, 2, "o mesmo malote não devolve duas vezes")
	fresh()
	w.gone = true
	w.system.Gone(m)
	t.eq(w.data.Malas.Given, 1, "quem já saiu do servidor não é procurado")
	fresh()
	w.gone = true
	w.system.Gone(m, P)
	t.eq(w.data.Malas.Given, 0, "saindo do jogo com a própria mala na mão: na volta ela vem")
	fresh()
	w.other.Data.Malas.List = { { Slot = 1, Kind = "Rara", Ready = 0 }, { Slot = 2, Kind = "Rara", Ready = 0 }, { Slot = 3, Kind = "Rara", Ready = 0 } }
	t.eq(w.system.OnDelivered(Q, m).Full, true, "bancada cheia")
	t.eq(w.data.Malas.Given .. " " .. #w.other.Data.Malas.List, "0 3", "não coube em ninguém: a vez volta também")
	w.system.Gone({ Kind = "shop", Amount = 5 })
	w.system.Gone(nil)
	t.eq(w.data.Malas.Given, 0, "malote sem mala: nada")

	-- um golpe, um sorteio, no servidor
	w = world()
	w.rolls = { 0.5, 0.7, 0.5 }
	m = bag("Cofrao")
	t.eq(w.system.Roll(P, m), "Epica", "banco: a primeira pilha dá a mala")
	w.now += 6
	local again = bag("Cofrao")
	t.eq(tostring(w.system.Roll(P, again)) .. " " .. tostring(again.Mala), "nil nil", "perdeu o malote e pegou outra pilha: sem outra mala")
	w.other = { Data = { Wallet = 0, Farm = 1, Weapons = {}, Stats = { Delivered = 9 }, Malas = { List = {}, Dry = 0, Given = 2, Found = {} } }, CanSave = true, Final = false }
	t.eq(w.system.Roll(Q, bag("Cofrao")), "Lendaria", "outra pessoa no mesmo cofre: a primeira pilha dela")
	w.now += Config.BigHeists.Cofrao.Reopen
	t.eq(w.system.Roll(P, bag("Cofrao")), "Epica", "o golpe seguinte: outra")
	w = world()
	w.rolls = { 0.9, 0, 0 }
	m = bag("Joalheria")
	t.eq(w.system.Roll(P, m), nil, "caixa sem mala")
	t.eq(w.system.Roll(P, { Kind = "loot", ShopId = "Joalheria", Item = "x", Amount = 1 }), nil, "largou o malote para tentar na vitrine: não sorteia de novo")
	w.system.OnDelivered(P, m)
	t.eq(w.system.Roll(P, { Kind = "loot", ShopId = "Joalheria", Item = "x", Amount = 1 }), "Comum", "entregou e voltou: sorteia")

	-- o que cada mala paga, para o painel (com o bônus dela)
	w = world({ Malas = "lixo", Stats = { Delivered = 300 } })
	w.bonus = 2
	local worth = w.system.State(P).Worth
	t.eq(worth.Comum .. " " .. worth.Lendaria, "240 4800", "o painel mostra o que vai cair")

	-- onde entra no jogo -----------------------------------------------------------------------------------------------------------
	local function code(path)
		return (string.gsub(t.readFile("avenida/src/" .. path), "%-%-[^\n]*", ""))
	end
	local function has(path, text, msg)
		t.check(string.find(code(path), text, 1, true) ~= nil, msg)
	end
	local carry = code("ServerScriptService/Game/Carry.luau")
	local give = string.match(carry, "function Carry%.Give.-\nend\n")
	t.check(string.find(give, "Registry.Malas.Roll", 1, true) ~= nil, "o Carry.Give sorteia (caixa, vitrine, museu e os golpes que vierem)")
	t.check(string.find(give, "m.PickedAt == nil", 1, true) ~= nil, "só no roubo: malote pego do chão não sorteia de novo")
	t.check(string.find(string.match(carry, "local function deliver%(.-\nend\n"), "Registry.Malas.OnDelivered, player, m", 1, true) ~= nil, "a entrega guarda")
	-- os fins sem dono: a polícia, o tempo no chão e quem sai do jogo com ela na mão
	t.check(string.find(string.match(carry, "local function loseMala.-\nend\n") or "", "Registry.Malas.Gone", 1, true) ~= nil, "o malote que sumiu avisa as malas")
	for name, body in { policia = string.match(carry, "function Carry%.Drop.-\nend\n"), chao = string.match(carry, "local function expireDropped.-\nend\n"), saiu = string.match(carry, "function Carry%.OnPlayerRemoving.-\nend\n") } do
		t.check(string.find(body, "loseMala(", 1, true) ~= nil, "sumiu sem ninguém ficar com ela: " .. name)
	end
	t.check(string.find(string.match(carry, "local function releaseVisuals.-\nend\n"), 'SetAttribute("Mala", nil)', 1, true) ~= nil, "sem malote, sem mala na mão")
	t.check(string.find(string.match(carry, "local function spawnDropped.-\nend\n"), 'SetAttribute("Mala", m.Mala)', 1, true) ~= nil, "no chão, ela aparece ao lado do malote")
	has("ServerScriptService/Game/Data.luau", "Malas = { List = {}, Dry = 0, Given = 0, Found = {} }", "o campo novo tem padrão no save")
	has("ServerScriptService/Game/Plots.luau", 'plot:SetAttribute("Malas", MalaRules.Encode(data.Malas))', "quem visita vê a bancada")
	has("ServerScriptService/Game/Plots.luau", 'table.insert(SIGN_ATTRIBUTES, "Malas")', "terreno vazio não fica com a bancada de quem saiu")
	has("ServerScriptService/Main.server.luau", '"Malas"', "o Main liga as malas")
	has("ServerScriptService/Game/Remotes.luau", 'Remotes.Malas = make("RemoteFunction", "Malas")', "o pedido de abrir")
	-- a ficha limpa não mexe nelas, e a invasão nem sabe que existem
	for _, field in t.require("ReplicatedStorage/Shared/RebirthRules").Reset do
		t.check(field ~= "Malas", "a ficha limpa não zera as malas")
	end
	has("ServerScriptService/Game/Malas.luau", "Kind", "o módulo existe")
	t.check(string.find(code("ServerScriptService/Game/Invasion.luau"), "Mala", 1, true) == nil, "a invasão não conhece as malas")
	-- nada à venda
	for id in Config.Store.Items do
		t.check(string.find(string.lower(id), "mala") == nil or string.find(string.lower(id), "malandro") ~= nil, "nenhuma mala na loja de Robux: " .. id)
	end
end
