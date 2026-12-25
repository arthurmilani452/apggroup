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
	state = box({ Given = 0 })
	got = M.Deliver(state, bag(nil, { Mala = "Comum", MalaStart = 1, MalaFor = 1 }), 1, T0)
	t.eq(got.Ready - T0 .. " " .. state.Given, "180 1", "a primeira abre em 3 minutos")
	state = box({ Given = 0 })
	got = M.Deliver(state, bag(nil, { Mala = "Comum", MalaStart = 1, MalaFor = 1 }), 2, T0)
	t.eq(got.Ready - T0 .. " " .. state.Given, "1800 0", "outra pessoa pegou do chão: é uma mala comum, e a dela ainda vem")
	state = box({ Given = 1 })
	M.Deliver(state, bag(nil, { Mala = "Rara", MalaStart = 2, MalaFor = 1 }), 1, T0)
	t.eq(state.Given, 2, "a segunda entregue")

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
	t.eq(M.Clock(12 * HOUR), "12h", "12h")
	t.eq(M.Clock(5 * HOUR + 7 * 60 + 40), "5h 08min", "horas: arredonda para cima, nunca mostra zero antes da hora")
	t.eq(M.Clock(29 * 60 + 41), "29:41", "minutos e segundos")
	t.eq(M.Clock(5), "0:05", "os últimos segundos")
	t.eq(M.Clock(0.2), "0:01", "quase")
	t.eq(M.Clock(-4), "0:00", "pronta")
	t.eq(M.Clock(nil), "0:00", "torto")
end
