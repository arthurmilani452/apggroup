-- O AMANHÃ (Config.Tomorrow, Shared/TomorrowRules, Game/Tomorrow e a mala "Amanha" do MalaRules): a mala da terceira entrega, os dias de quem volta,
-- o bilhete e a ordem da chegada.
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local M = t.require("ReplicatedStorage/Shared/MalaRules")
	local R = t.require("ReplicatedStorage/Shared/TomorrowRules")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local C, T = Config.Malas, Config.Tomorrow
	local HOUR, DAY = 3600, 86400
	-- 25/12/2026, 15:00 em Brasília (18:00 UTC)
	local AT = 1798221600
	local function brt(h, m, day) -- uma hora de Brasília neste dia (day = quantos dias depois)
		return AT + ((h - 15) * 60 + (m or 0)) * 60 + (day or 0) * DAY
	end
	local function box(over)
		local state = { List = {}, Dry = 0, Given = 2, Found = {} }
		for k, v in over or {} do
			state[k] = v
		end
		return state
	end

	-- a mala nova no Config: fora do sorteio e sem mudar as quatro ----------------------------------------------------------
	t.eq(table.concat(C.Order, " "), "Comum Rara Epica Lendaria", "as quatro do sorteio continuam as mesmas")
	t.eq(table.concat(C.Extra, " "), "Amanha", "a do amanhã é à parte")
	t.eq(M.Rank.Amanha, 5, "o número dela no atributo vem depois das quatro")
	t.eq(table.concat(M.Kinds, " "), "Comum Rara Epica Lendaria Amanha", "todas, para quem mostra")
	local def = C.Kinds.Amanha
	t.eq(def.Time .. " " .. def.Minutes .. " " .. def.Floor .. " " .. def.Find .. " " .. def.Locks, "43200 8 2 1 1", "12 h, 8 minutos da máquina, achado certo, uma tranca")
	t.eq(T.At, 3, "na terceira entrega da vida")
	for zone, weights in C.Zones do
		t.eq(#weights, 4, "zona " .. zone .. ": o sorteio nunca dá a do amanhã")
	end
	local ids, seen = {}, {}
	for _, find in C.Finds do ids[find.Id] = true end
	for _, id in T.Finds do
		t.check(ids[id] and not seen[id], "a ordem dela só tem achado de verdade: " .. id)
		seen[id] = true
	end
	t.eq(#T.Finds, #C.Finds, "e tem os oito")

	-- a hora: 12 h, e nunca no mesmo dia ------------------------------------------------------------------------------------
	local function when(h, m)
		return (R.Ready(brt(h, m)) - brt(h, m)) / HOUR
	end
	t.eq(when(15), 12, "três da tarde: três da manhã, dormindo")
	t.eq(when(20, 30), 12, "oito e meia da noite: oito e meia da manhã")
	t.eq(when(12), 12, "meio-dia: meia-noite")
	t.eq(when(9), 15, "nove da manhã: só na virada, nunca no mesmo dia")
	t.eq(when(5), 19, "quem acordou cedo")
	t.eq(when(1), 12, "uma da manhã é a noite de ontem: depois de dormir")
	t.eq(when(4, 59), 12, "até antes das cinco")
	t.eq(R.Ready(brt(9)), brt(0, 0, 1), "a virada é a de Brasília")

	-- o achado prometido: o primeiro que falta, na ordem que mais agrada --------------------------------------------------
	t.eq(R.Find({}, {}), T.Finds[1], "coleção vazia")
	t.eq(R.Find({ [T.Finds[1]] = true }, {}), T.Finds[2], "o primeiro já é dele")
	t.eq(R.Find({ [T.Finds[1]] = true }, { [T.Finds[2]] = true }), T.Finds[3], "e nunca um já prometido")
	local all = {}
	for id in ids do all[id] = true end
	t.eq(R.Find(all, {}), nil, "tem os oito")
	t.eq(R.Find(nil, nil), T.Finds[1], "save torto")

	-- dar: no primeiro lugar livre; cheia, na mão do Zé, com o relógio já andando -------------------------------------------
	local state = box({ List = { { Slot = 1, Kind = "Comum", Ready = AT } } })
	local got = M.Give(state, "Amanha", AT + 12 * HOUR, "PatoReal")
	t.eq(got.Kind .. got.Slot .. " " .. got.Ready - AT .. " " .. got.Find, "Amanha2 43200 PatoReal", "ao lado da outra")
	t.eq(#state.List, 2, "na bancada")
	state = box({ List = { { Slot = 1, Kind = "Comum", Ready = AT }, { Slot = 2, Kind = "Rara", Ready = AT + 5 }, { Slot = 3, Kind = "Rara", Ready = AT + 9 } } })
	got = M.Give(state, "Amanha", AT + 12 * HOUR, "PatoReal")
	t.eq(got.Slot, 0, "cheia: o Zé segura")
	t.eq(M.Free(state), nil, "e a bancada continua cheia")
	local clean = M.Clean(state)
	t.eq(#clean.List .. " " .. clean.List[4].Slot .. " " .. clean.List[4].Find, "4 0 PatoReal", "o save guarda as quatro")
	local prize = M.Open(state, 2, AT + 6, 2, 1, function() return 0.99 end)
	t.eq(prize.Kind, "Rara", "abriu a do meio")
	t.eq(M.At(state, 2).Kind .. " " .. M.At(state, 2).Ready - AT, "Amanha 43200", "e ela desce para o lugar que vagou, com a mesma hora")
	t.eq(M.At(state, 0), nil, "a mão do Zé ficou livre")
	-- duas de Slot 0 (save estragado), uma comum sem lugar e um achado que não existe
	clean = M.Clean({ List = {
		{ Slot = 1, Kind = "Comum", Ready = 1 }, { Slot = 2, Kind = "Comum", Ready = 1 }, { Slot = 3, Kind = "Comum", Ready = 1 },
		{ Slot = 0, Kind = "Amanha", Ready = AT, Find = "Inventado" }, { Slot = 0, Kind = "Amanha", Ready = AT }, { Slot = 0, Kind = "Rara", Ready = AT },
	} })
	t.eq(#clean.List .. " " .. tostring(clean.List[4].Find), "4 nil", "na mão só cabe uma, só a do amanhã, e o achado inventado sai")
	clean = M.Clean({ List = { { Slot = 0, Kind = "Amanha", Ready = AT, Find = "PatoReal" } } })
	t.eq(clean.List[1].Slot .. " " .. clean.List[1].Find, "1 PatoReal", "com lugar, ela vai para ele")
	clean = M.Clean({ List = { { Slot = 1, Kind = "Rara", Ready = AT, Find = "PatoReal" } } })
	t.eq(clean.List[1].Find, nil, "só a do amanhã promete achado")

	-- abrir: o achado prometido, novo, com o prêmio dele --------------------------------------------------------------------
	state = box({ List = { { Slot = 1, Kind = "Amanha", Ready = AT, Find = "PatoReal" } } })
	t.eq(select(2, M.Open(state, 1, AT - 1, 100, 1, function() return 0 end)), "MALA_WAIT", "um segundo antes: não")
	prize = M.Open(state, 1, AT, 100, 1, function() return 0.999 end)
	t.eq(prize.Find .. " " .. tostring(prize.New) .. " " .. prize.Money, "PatoReal true 48000", "8 minutos da máquina e o pato")
	t.eq(prize.Extra, M.FindMoney("Rara", 100, 1), "e o prêmio de achado novo, o da raridade dele")
	t.eq(state.Found.PatoReal, true, "no gancho")
	state = box({ List = { { Slot = 1, Kind = "Amanha", Ready = AT } }, Found = table.clone(all) })
	prize = M.Open(state, 1, AT, 100, 1, function() return 0.5 end)
	t.eq(tostring(prize.Find) .. " " .. prize.Money .. " " .. tostring(prize.Rich), "nil 72000 true", "quem tem os oito leva metade a mais")
	-- as outras nunca entregam o que ela prometeu
	state = box({ List = { { Slot = 1, Kind = "Rara", Ready = AT }, { Slot = 2, Kind = "Amanha", Ready = AT + 1, Find = "PatoReal" } } })
	t.eq(M.Open(state, 1, AT, 100, 1, function() return 0 end).Find, "DentaduraDeOuro", "a rara traz a outra rara")
	state = box({ List = { { Slot = 1, Kind = "Rara", Ready = AT }, { Slot = 2, Kind = "Amanha", Ready = AT + 1, Find = "PatoReal" } }, Found = { DentaduraDeOuro = true, MeiaDaSorte = true, CanecaDoChefe = true } })
	prize = M.Open(state, 1, AT, 100, 1, function() return 0 end)
	t.eq(tostring(prize.Find) .. " " .. tostring(prize.Rich), "nil true", "só faltava o prometido: vem dinheiro, e o pato continua esperando")
	t.eq(state.Found.PatoReal, nil, "o prometido só sai da mala dele")

	-- o atributo do terreno leva o achado e a da mão do Zé ------------------------------------------------------------------
	state = box({ List = { { Slot = 0, Kind = "Amanha", Ready = AT, Find = "PatoReal" }, { Slot = 1, Kind = "Comum", Ready = AT + 60 }, { Slot = 2, Kind = "Rara", Ready = AT }, { Slot = 3, Kind = "Rara", Ready = AT } } })
	local text = M.Encode(state)
	t.check(string.find(text, "0:5:" .. AT .. ":" .. M.Hook.PatoReal, 1, true) ~= nil, "o texto: " .. text)
	local back = M.Decode(text)
	t.eq(#back.List .. " " .. back.List[1].Slot .. " " .. back.List[1].Kind .. " " .. back.List[1].Find, "4 0 Amanha PatoReal", "quem visita vê a mesma coisa")
	t.eq(back.List[2].Kind .. " " .. tostring(back.List[2].Find), "Comum nil", "as outras não contam o que têm")
	t.eq(#M.Decode("0:1:9|1").List, 0, "comum na mão do Zé: não existe")
	t.eq(M.Decode("1:5:9:99|1").List[1].Find, nil, "achado que não existe")
	t.eq(M.Money("Amanha", 2, 1), 960, "máquina 1: $960, oito caixas de pastelaria")

	-- a vez dele: a terceira entrega da vida, uma vez, e só com a casa por dentro ligada --------------------------------------
	local function due(delivered, tomorrow, home)
		return R.Due({ Stats = { Delivered = delivered }, Tomorrow = tomorrow }, home ~= false)
	end
	t.eq(due(2, nil), false, "duas: ainda não")
	t.eq(due(3, nil), true, "a terceira")
	t.eq(due(900, { Mala = false }), true, "quem já joga há tempo ganha na próxima")
	t.eq(due(900, { Mala = true }), false, "uma vez por pessoa")
	t.eq(due(3, nil, false), false, "sem a bancada não há onde abrir")
	t.eq(R.Due({}, true), false, "save sem as contas")

	-- os dias da pessoa: somam para sempre, faltar não tira nada ---------------------------------------------------------------
	local function visit(s, last, now)
		local out, again = R.Visit(s, last, now)
		return out.Days .. " " .. tostring(again), out
	end
	local text1, s = visit(nil, 0, AT)
	t.eq(text1, "1 false", "o primeiro dia: não voltou de lugar nenhum")
	text1, s = visit(s, AT, AT + HOUR)
	t.eq(text1, "1 false", "saiu e entrou no mesmo dia")
	text1, s = visit(s, AT, AT + DAY)
	t.eq(text1, "2 true", "no dia seguinte: voltou")
	text1, s = visit(s, AT, AT + 30 * DAY)
	t.eq(text1, "3 true", "um mês depois: o terceiro dia, sem castigo")
	text1, s = visit(s, AT, AT + 20 * DAY)
	t.eq(text1, "3 false", "relógio que andou para trás não conta")
	t.eq((visit(nil, AT - DAY, AT)), "2 true", "quem já jogava antes de o contador existir")
	t.eq((visit(nil, AT - HOUR, AT)), "1 false", "e quem jogou hoje mais cedo")
	t.eq((visit("lixo", 0 / 0, AT)), "1 false", "save torto")
	t.eq((visit({ Days = 0 / 0, Last = "x", Mala = 1 }, 0, AT)), "1 false", "números tortos")
	t.eq(R.Visit({ Mala = true, Days = 4, Last = 1 }, 0, AT).Mala, true, "e a mala já dada continua dada")
	t.eq((visit(nil, 0, brt(23, 59))), "1 false", "23:59")
	t.eq(R.Visit(R.Visit(nil, 0, brt(23, 59)), 0, brt(0, 1, 1)).Days, 2, "a virada é a de Brasília, a mesma das missões")

	-- o presente de amanhã: o do Noel até 6/1, o carimbo depois ----------------------------------------------------------------
	local function gift(data, now, income)
		local g = R.Gift(Config, data, now, income)
		local parts = {}
		for _, item in g.Items do
			table.insert(parts, item.kind .. item.amount .. (item.id or ""))
		end
		return g.Kind .. ": " .. table.concat(parts, " ")
	end
	t.eq(gift({ Natal = { Day = 0, Count = 0 } }, AT, 100), "Natal: Money18000 Smoke1 Banana1", "o primeiro do Noel")
	t.eq(gift({ Natal = { Day = 0, Count = 1 } }, AT, 100), "Natal: Money18000 Decoder1Comum", "o segundo")
	t.eq(gift({ Natal = { Day = 0, Count = 9 }, Card = { Day = 0, Stamp = 0 } }, Config.Natal.Until - HOUR, 100), "Carimbo: Money12000", "6/1: amanhã já é o carimbo")
	t.eq(gift({ Card = { Day = 5, Stamp = 6 } }, Config.Natal.Until + DAY, 100), "Carimbo: Money60000 Decoder1Raro", "o sétimo é o grande")
	t.eq(gift({ Card = { Day = 5, Stamp = 7 } }, Config.Natal.Until + DAY, 100), "Carimbo: Money12000", "depois do sétimo, o cartão novo")
	t.eq(gift({}, AT, 0 / 0), "Natal: Smoke1 Banana1", "sem máquina: as peças")

	-- as três linhas do bilhete --------------------------------------------------------------------------------------------------
	local function lines(over)
		local world = { Tomorrow = { Gift = { Kind = "Natal", Items = { { kind = "Money", amount = 5 } } }, Night = 2880, Turn = brt(0, 0, 1) }, Malas = { List = {}, Found = {} } }
		for k, v in over or {} do world[k] = v end
		local out = {}
		for _, line in R.Lines(world.Tomorrow, world.Malas, AT) do
			table.insert(out, line.Id .. (if line.Mala then ":" .. line.Mala.Kind else ""))
		end
		return table.concat(out, " ")
	end
	t.eq(lines(), "Gift Turn Night", "sem mala: o presente, o que muda na virada e o cofre da noite")
	t.eq(lines({ Malas = { List = { { Slot = 1, Kind = "Epica", Ready = AT + 5 }, { Slot = 2, Kind = "Amanha", Ready = AT + 9, Find = "PatoReal" } }, Found = {} } }), "Gift Mala:Amanha Night", "a do amanhã na frente")
	t.eq(lines({ Malas = { List = { { Slot = 1, Kind = "Comum", Ready = AT + 5 }, { Slot = 2, Kind = "Lendaria", Ready = AT + 9 }, { Slot = 3, Kind = "Rara", Ready = AT + 9 } }, Found = {} } }), "Gift Mala:Lendaria Night", "sem ela, a melhor que ainda não abriu")
	t.eq(lines({ Malas = { List = { { Slot = 1, Kind = "Lendaria", Ready = AT } }, Found = {} } }), "Gift Turn Night", "a que já abriu não é do amanhã")
	t.eq(lines({ Tomorrow = { Gift = nil, Night = 0, Turn = brt(0, 0, 1) } }), "Turn", "sem presente e sem máquina: só o que é certo")
	t.eq(#R.Lines(nil, nil, AT), 0, "sem o State: nada")

	-- a hora no relógio da pessoa -------------------------------------------------------------------------------------------------
	local function clock(at, offset, lang)
		local w = R.When(at, AT, offset, lang)
		return w.Key .. " " .. w.Time
	end
	t.eq(clock(brt(8, 30, 1), -3 * HOUR, "pt"), "TOMORROW_NEXT 8:30", "em Brasília, amanhã às 8:30")
	t.eq(clock(brt(23, 5), -3 * HOUR, "pt"), "TOMORROW_TODAY 23:05", "ainda hoje")
	t.eq(clock(brt(0, 0, 1), -4 * HOUR, "pt"), "TOMORROW_TODAY 23:00", "em Manaus a virada é às 23 de hoje")
	t.eq(clock(brt(0, 0, 1), 0, "en"), "TOMORROW_NEXT 3:00 AM", "em Londres, às três da manhã")
	t.eq(clock(brt(12, 0, 1), -3 * HOUR, "en"), "TOMORROW_NEXT 12:00 PM", "meio-dia em inglês")
	t.eq(clock(brt(0, 0, 1), -3 * HOUR, "en"), "TOMORROW_NEXT 12:00 AM", "meia-noite em inglês")
	t.eq(clock(brt(8, 29) + DAY + 1, -3 * HOUR, "pt"), "TOMORROW_NEXT 8:30", "arredonda para cima: nunca promete antes")
	t.eq(clock(brt(8, 0, 2), -3 * HOUR, "pt"), "TOMORROW_LATER 8:00", "depois de amanhã")

	-- quando o bilhete aparece sozinho: uma vez por entrada, depois de uma entrega, com 4 minutos de jogo (a partida comum tem de 4 a 5) ---------
	t.eq(T.Note.After, 240, "4 minutos")
	t.eq(T.Note.Stay, 5, "5 segundos")
	local function show(shown, played, count)
		return R.Show(shown, played, count)
	end
	t.eq(show(false, 239, 3), false, "três minutos e pouco")
	t.eq(show(false, 240, 3), true, "quatro")
	t.eq(show(true, 9999, 3), false, "uma vez por entrada")
	t.eq(show(false, 900, 0), false, "sem nada certo para mostrar, não aparece")

	-- nunca encosta em outro cartãozinho do canto: a mala do amanhã, a oferta da loja (a primeira aos 330 s) e a nota rápida (aos 360 s) ----------
	local Turn = t.require("ReplicatedStorage/Shared/NatalScreenRules")
	t.eq(T.Note.Apart, 60, "um minuto entre um e outro")
	local function rested(left, now, mine)
		return Turn.Rested(left, now, T.Note.Apart, mine)
	end
	t.eq(rested({}, 0), true, "nenhum saiu ainda")
	t.eq(rested({ AvenidaAmanha = 200 }, 259), false, "59 s depois do cartão da mala do amanhã: ainda não")
	t.eq(rested({ AvenidaAmanha = 200 }, 260), true, "60 s: pode")
	t.eq(rested({ AvenidaAmanha = 100, AvenidaOffer = 344 }, 360), false, "a oferta da loja acabou de sair")
	t.eq(rested({ AvenidaAmanha = 100, AvenidaRate = 372 }, 400), false, "a nota rápida acabou de sair")
	t.eq(rested({ AvenidaAmanha = 325 }, 330, "AvenidaOffer"), false, "a primeira oferta não vem logo atrás do bilhete")
	t.eq(rested({ AvenidaAmanha = 325 }, 360, "AvenidaRate"), false, "nem a nota rápida")
	t.eq(rested({ AvenidaOffer = 325 }, 330, "AvenidaOffer"), true, "nenhuma tela espera por ela mesma: a oferta tem o respiro dela")

	-- e a volta vem antes: enquanto houver prêmio para se abrir sozinho, ou o último acabou de fechar, o bilhete espera
	local coming = R.Queue(true)
	t.eq(R.Idle(coming, { "Night", "Noel" }, 240), false, "o cofre da noite ainda não abriu")
	R.Came(coming, "Night", 100)
	t.eq(R.Idle(coming, { "Noel" }, 240), false, "falta o Noel")
	R.Came(coming, "Noel", 190)
	t.eq(R.Idle(coming, {}, 190 + T.Back.Gap - 1), false, "o Noel acabou de sair")
	t.eq(R.Idle(coming, { "Wanted" }, 190 + T.Back.Gap), true, "a vingança não se abre sozinha: não segura o bilhete")
	t.eq(R.Idle(R.Queue(false), { "Noel" }, 240), true, "num dia comum não há fila")

	-- a chegada: primeiro o maior, e um por vez -------------------------------------------------------------------------------------
	local function arrive(w)
		local list = {}
		for _, one in R.Arrival(w) do
			table.insert(list, one)
		end
		return table.concat(list, " ")
	end
	local every = { Night = 2880, Stamp = 200, Noel = true, Mala = 960, Wanted = true }
	t.eq(arrive(every), "Night Stamp Mala Noel Wanted", "tudo ao mesmo tempo: o cofre da noite na frente")
	t.eq(arrive({ Night = 50, Stamp = 1200, Mala = 960 }), "Stamp Night Mala", "carimbo maior que a noite curta")
	t.eq(arrive({ Mala = 960, Noel = true }), "Mala Noel", "sem cartão para tocar: a mala")
	t.eq(arrive({}), "", "nada esperando")
	t.eq(arrive({ Night = 0, Stamp = 0, Mala = 0 }), "", "zero não é prêmio")

	-- o servidor, com o perfil e o relógio de mentira ------------------------------------------------------------------------------
	local Tomorrow = t.require("ServerScriptService/Game/Tomorrow")
	Tomorrow.Warn = function() end
	local P = { UserId = 1 }
	local function world(over)
		local w: any = { log = {}, now = AT, bonus = 1, home = true }
		w.data = {
			Farm = 1, Stats = { Delivered = 2 }, LastSeen = 0, Malas = { List = {}, Dry = 0, Given = 1, Found = {} }, Natal = { Day = 0, Count = 0 },
			Card = { Day = 0, Stamp = 0 }, Tomorrow = { Mala = false, Days = 0, Last = 0 },
		}
		for k, v in over or {} do w.data[k] = v end
		w.profile = { Data = w.data, CanSave = true, Final = false }
		w.system = Tomorrow.Make({
			Profile = function() return w.profile end,
			Now = function() return w.now end,
			Home = function() return w.home end,
			Pay = function(_, amount) return amount * w.bonus end,
			Kept = function(_, g)
				table.insert(w.log, g.Kind .. g.Slot)
				if w.broken then error("caiu") end
			end,
		})
		function w.deliver()
			w.data.Stats.Delivered += 1
			local g = w.system.OnDelivered(P)
			return if g then g.Kind .. g.Slot .. " " .. g.Find else "nada"
		end
		return w
	end
	local w = world({ Stats = { Delivered = 0 } })
	t.eq(w.deliver() .. " " .. w.deliver(), "nada nada", "a primeira e a segunda entrega")
	t.eq(w.deliver(), "Amanha1 " .. T.Finds[1], "a terceira dá a mala")
	t.eq(w.data.Tomorrow.Mala, true, "no save")
	t.eq(w.data.Malas.List[1].Ready - AT .. " " .. w.data.Malas.List[1].Find, "43200 " .. T.Finds[1], "com a hora e o achado")
	t.eq(table.concat(w.log, ","), "Amanha1", "e o jogo fica sabendo")
	for _ = 1, 30 do
		t.eq(w.deliver(), "nada", "uma vez só")
	end
	t.eq(#w.data.Malas.List, 1, "uma mala só")
	-- quem já joga há tempo, com a bancada cheia
	w = world({ Stats = { Delivered = 400 }, Malas = { List = { { Slot = 1, Kind = "Rara", Ready = AT }, { Slot = 2, Kind = "Rara", Ready = AT }, { Slot = 3, Kind = "Rara", Ready = AT } }, Dry = 3, Given = 2, Found = { [T.Finds[1]] = true } } })
	t.eq(w.deliver(), "Amanha0 " .. T.Finds[2], "na mão do Zé, com o achado que falta")
	t.eq(w.data.Malas.Dry .. " " .. w.data.Malas.Given, "3 2", "sem mexer nas contas do sorteio")
	-- tem os oito: sem achado, mas a mala vem
	w = world({ Stats = { Delivered = 400 }, Malas = { List = {}, Dry = 0, Given = 2, Found = table.clone(all) } })
	w.data.Stats.Delivered += 1
	t.eq(tostring(w.system.OnDelivered(P).Find), "nil", "coleção completa")
	-- a casa por dentro desligada: não dá, e não gasta a vez
	w = world()
	w.home = false
	t.eq(w.deliver() .. " " .. tostring(w.data.Tomorrow.Mala), "nada false", "sem bancada")
	w.home = true
	t.eq(w.deliver(), "Amanha1 " .. T.Finds[1], "quando ela volta, ele ganha")
	-- quem não salva não ganha
	for _, bad in { { CanSave = false }, { Final = true } } :: { any } do
		w = world()
		for k, v in bad do w.profile[k] = v end
		t.eq(w.deliver() .. " " .. tostring(w.data.Tomorrow.Mala) .. " " .. tostring(w.system.State(P)), "nada false nil", "perfil que não salva")
	end
	w = world()
	w.profile = nil
	t.eq(w.system.OnDelivered(P), nil, "sem perfil")
	w.system.OnLoaded(P)
	-- o depois quebrado não repete
	w = world()
	w.broken = true
	t.eq(w.deliver() .. " " .. w.deliver(), "Amanha1 " .. T.Finds[1] .. " nada", "o placar caiu, a mala ficou")
	-- save antigo, sem o campo
	w = world({ Tomorrow = false, Malas = "lixo", Stats = { Delivered = 50 }, LastSeen = AT - 3 * DAY })
	w.system.OnLoaded(P)
	t.eq(w.data.Tomorrow.Days .. " " .. tostring(w.system.State(P).Back), "2 true", "voltou: o segundo dia que o jogo viu")
	t.eq(w.deliver(), "Amanha1 " .. T.Finds[1], "e a mala dele vem na próxima entrega")

	-- os dias e o State
	w = world()
	w.system.OnLoaded(P)
	local st = w.system.State(P)
	t.eq(st.Days .. " " .. tostring(st.Back), "1 false", "primeiro dia")
	t.eq(st.Night .. " " .. st.Turn - AT, 2880 .. " " .. 9 * HOUR, "uma noite inteira na máquina 1, e a virada de Brasília")
	t.eq(st.Gift.Kind, "Natal", "amanhã tem Noel")
	w.bonus = 2
	t.eq(w.system.State(P).Night, 5760, "com o bônus de dinheiro dele")
	t.eq(w.system.State(P).Gift.Items[1].amount, 360, "o do Noel não tem bônus: 3 minutos da máquina 1, o que vai cair de verdade")
	w.now = AT + DAY
	w.system.OnLoaded(P)
	t.eq(w.system.State(P).Days .. " " .. tostring(w.system.State(P).Back), "2 true", "voltou no dia seguinte")
	w.system.OnPlayerRemoving(P)
	t.eq(w.system.State(P).Back, false, "o aviso é desta entrada, não fica para a outra")
	w.system.OnLoaded(P)
	t.eq(w.system.State(P).Days .. " " .. tostring(w.system.State(P).Back), "2 false", "entrou de novo no mesmo dia: sem festa repetida")
	-- quem joga na virada: o dia novo conta numa entrega, sem o "voltou"
	w.now = AT + 2 * DAY
	w.deliver()
	t.eq(w.data.Tomorrow.Days .. " " .. tostring(w.system.State(P).Back), "3 false", "atravessou a meia-noite jogando")

	-- onde entra no jogo -------------------------------------------------------------------------------------------------------------
	local function code(path)
		return (string.gsub(t.readFile("avenida/src/" .. path), "%-%-[^\n]*", ""))
	end
	local function has(path, text2, msg)
		t.check(string.find(code(path), text2, 1, true) ~= nil, msg)
	end
	has("ServerScriptService/Game/Data.luau", "Tomorrow = { Mala = false, Days = 0, Last = 0 }", "o campo novo tem padrão no save")
	has("ServerScriptService/Main.server.luau", '"Tomorrow"', "o Main liga")
	local main = code("ServerScriptService/Main.server.luau")
	local mine, eco = string.find(main, "Registry.Tomorrow.OnLoaded", 1, true), string.find(main, "Registry.Economy.OnLoaded", 1, true)
	t.check(mine ~= nil and eco ~= nil and (mine :: number) < (eco :: number), "os dias contam antes de o LastSeen mudar")
	local deliver = string.match(code("ServerScriptService/Game/Carry.luau"), "local function deliver%(.-\nend\n")
	local a, b = string.find(deliver, "Registry.Malas.OnDelivered", 1, true), string.find(deliver, "Registry.Tomorrow.OnDelivered", 1, true)
	t.check(a ~= nil and b ~= nil and (a :: number) < (b :: number), "a mala do próprio malote pega o lugar primeiro")
	has("ServerScriptService/Game/Economy.luau", "Registry.Tomorrow.State(player)", "vai no State")
	for _, field in t.require("ReplicatedStorage/Shared/RebirthRules").Reset do
		t.check(field ~= "Tomorrow", "a ficha limpa não zera os dias")
	end
	for id in Config.Store.Items do
		t.check(string.find(string.lower(id), "amanha") == nil, "nada do amanhã à venda: " .. id)
	end
	t.check(Formulas.FarmIncome(1) == 2, "a conta usa a máquina de verdade")
end
