-- A VINGANÇA: as contas (Shared/RevengeRules), o servidor (Game/Revenge, com perfis e envios de mentira) e onde ela entra no jogo.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/RevengeRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C = Config.Revenge
	local HOUR = 3600
	local DAY = 24 * HOUR
	local T0 = 1798200000

	local function box(over)
		local state = { List = {}, Paid = {}, Count = 0, Day = 0, Today = 0 }
		for k, v in over or {} do
			state[k] = v
		end
		return state
	end
	local function mark(id, took, untilAt, name)
		return { Id = id, Name = name or ("P" .. id), Took = took, Until = untilAt or T0 + DAY }
	end
	local function ids(state)
		local out = {}
		for _, one in state.List do
			table.insert(out, one.Id)
		end
		return table.concat(out, " ")
	end

	-- os números do contrato -------------------------------------------------------------------------------------------------
	t.eq(C.Hours, 24, "24 horas")
	t.eq(C.Share, 0.5, "paga metade a mais")
	t.eq(C.Minutes, 8, "nunca mais que 8 minutos da máquina")
	t.eq(C.Max, 5, "no máximo 5 marcados")
	t.eq(C.PerDay, 5, "5 vinganças pagas por dia")
	t.eq(C.GateStay, 600, "o carimbo fica 10 minutos no portão")
	local tiers = {}
	for i, stamp in C.Stamps do
		table.insert(tiers, stamp.Id .. " " .. stamp.At)
		t.check(#stamp.Color == 3, stamp.Id .. ": uma cor")
		t.check(i == 1 or stamp.At > C.Stamps[i - 1].At, stamp.Id .. ": cada um pede mais que o anterior")
		for _, lang in { "pt", "en" } do
			t.check((Strings :: any)[lang]["REVENGE_STAMP_" .. stamp.Id] ~= nil, "falta " .. lang .. ".REVENGE_STAMP_" .. stamp.Id)
		end
	end
	t.eq(table.concat(tiers, ", "), "Madeira 1, Ferro 5, Ouro 15, Fogo 40", "os quatro carimbos")

	-- marcar -------------------------------------------------------------------------------------------------------------------
	local state = box()
	local one = R.Mark(state, 7, "Zeca", 500, T0)
	t.eq(one.Id .. " " .. one.Name .. " " .. one.Took .. " " .. one.Until - T0, "7 Zeca 500 86400", "marcado por 24 horas")
	t.eq(ids(state), "7", "na lista")
	one = R.Mark(state, 7, "Zeca Novo", 120, T0 + 100)
	t.eq(#state.List .. " " .. one.Name .. " " .. one.Took .. " " .. one.Until - T0, "1 Zeca Novo 620 86500", "o mesmo ladrão renova: soma o que ele levou e o relógio volta para 24 h")
	one = R.Mark(state, 7, "Zeca", 90, T0 + 100 + DAY)
	t.eq(one.Took, 90, "a marca velha já tinha acabado: começa outra, só com o de agora")
	for _, bad in { 0, -5, 0 / 0, math.huge, "9" } :: { any } do
		t.eq(R.Mark(box(), 7, "Zeca", bad, T0), nil, "levou " .. tostring(bad) .. ": não marca")
	end
	for _, bad in { 0, 0 / 0, 1.5, "7", math.huge } :: { any } do
		t.eq(R.Mark(box(), bad, "Zeca", 10, T0), nil, "id torto: " .. tostring(bad))
	end
	t.eq(R.Mark(box(), -2, "Player2", 10, T0).Id, -2, "o servidor de teste do Studio usa ids negativos")
	-- cinco no máximo: o sexto tira o que ia acabar primeiro
	state = box()
	for i = 1, 5 do
		R.Mark(state, i, "P" .. i, 10, T0 + i)
	end
	R.Mark(state, 1, "P1", 10, T0 + 50) -- o 1 renovou: agora quem acaba primeiro é o 2
	R.Mark(state, 6, "P6", 10, T0 + 60)
	t.eq(#state.List, 5, "cinco")
	t.eq(ids(state), "1 3 4 5 6", "saiu o que ia acabar primeiro")

	-- quanto paga a mais -------------------------------------------------------------------------------------------------------
	local function extra(stateNow, id, stolen, income, now)
		return R.Extra(stateNow, id, stolen, income, now or T0)
	end
	t.eq(extra(box({ List = { mark(7, 1000) } }), 7, 600, 100), 300, "metade do que ela tirou dele")
	t.eq(extra(box({ List = { mark(7, 200) } }), 7, 600, 100), 200, "nunca mais do que ele levou dela")
	t.eq(extra(box({ List = { mark(7, 1e9) } }), 7, 1e9, 100), 48000, "nunca mais que 8 minutos da máquina dela")
	t.eq(extra(box({ List = { mark(7, 1000) } }), 7, 601, 100), 300, "dólar inteiro, para baixo")
	t.eq(extra(box({ List = { mark(7, 1000) } }), 7, 1, 100), 0, "menos de um dólar: nada")
	t.eq(extra(box({ List = { mark(7, 1000) } }), 8, 600, 100), 0, "quem não está marcado")
	t.eq(extra(box({ List = { mark(7, 1000, T0) } }), 7, 600, 100), 0, "as 24 h acabaram")
	t.eq(extra(box({ List = { mark(7, 1000, T0 + 1) } }), 7, 600, 100), 300, "no último segundo ainda vale")
	for _, bad in { 0 / 0, math.huge, -4, "600" } :: { any } do
		t.eq(extra(box({ List = { mark(7, 1000) } }), 7, bad, 100), 0, "roubo torto: " .. tostring(bad))
		t.check(extra(box({ List = { mark(7, 1000) } }), 7, 600, bad) == 0, "renda torta: " .. tostring(bad))
	end
	for level = 1, Config.Farm.MaxLevel do
		local income = Formulas.FarmIncome(level)
		t.check(extra(box({ List = { mark(7, 1e12) } }), 7, 1e12, income) <= 8 * 60 * income, "nível " .. level .. ": o teto segura")
	end

	-- pagar: uma vez por marcado a cada 24 h, cinco por dia ---------------------------------------------------------------------
	state = box({ List = { mark(7, 1000), mark(8, 1000) } })
	local paid = R.Pay(state, 7, 300, 100, T0)
	t.eq(paid.Extra .. " " .. paid.Count .. " " .. paid.Stamp .. " " .. tostring(paid.New), "300 1 1 true", "a primeira: carimbo de madeira")
	t.eq(ids(state) .. " " .. state.Count .. " " .. state.Today, "8 1 1", "a marca dele sai, a do outro fica")
	t.eq(state.Paid["7"] - T0, DAY, "e ele só paga de novo daqui a 24 h")
	t.eq(R.Pay(state, 7, 300, 100, T0 + 1), nil, "de novo: nada")
	t.eq(state.Count .. " " .. state.Today, "1 1", "e não conta")
	-- o amigo rouba de novo na mesma hora: marca, mas não paga antes das 24 h
	R.Mark(state, 7, "P7", 5000, T0 + 60)
	t.eq(extra(state, 7, 5000, 100, T0 + 120), 0, "marcado de novo pelo amigo: sem extra")
	t.eq(R.From(state, 7, T0 + 120), T0 + DAY, "a tela sabe desde quando ele volta a pagar")
	t.eq(extra(state, 7, 5000, 100, T0 + DAY), 2500, "passadas as 24 h, vale (a marca nova ainda está de pé)")
	t.eq(R.From(state, 7, T0 + DAY), T0 + DAY, "e pode já")
	-- cinco amigos no mesmo dia: o sexto não paga até o dia virar
	local day = R.Day(T0)
	state = box({ List = {}, Day = day, Today = 0 })
	for i = 11, 15 do
		R.Mark(state, i, "P" .. i, 1000, T0)
		t.check(R.Pay(state, i, 100, 100, T0) ~= nil, "vingança " .. i - 10 .. " do dia")
	end
	t.eq(state.Today .. " " .. state.Count, "5 5", "cinco no dia")
	R.Mark(state, 16, "P16", 1000, T0)
	t.eq(extra(state, 16, 1000, 100, T0), 0, "a sexta do dia não paga")
	t.eq(R.Pay(state, 16, 500, 100, T0), nil, "nem se o malote já estava na rua")
	t.eq(ids(state), "16", "e a marca continua")
	local nextDay = R.NextDay(T0)
	t.check(nextDay > T0 and nextDay <= T0 + DAY, "o dia vira nas próximas 24 h")
	t.eq(R.From(state, 16, T0), nextDay, "a tela sabe que volta a pagar quando o dia virar")
	t.eq(R.Day(nextDay), day + 1, "e vira mesmo")
	t.eq(extra(state, 16, 1000, 100, nextDay), 500, "no dia seguinte paga")
	-- a marca acabou com o malote na rua: quem invadiu a tempo recebe
	state = box({ List = { mark(7, 1000, T0 + 30) } })
	t.eq(R.Pay(state, 7, 300, 100, T0 + 90).Extra, 300, "invadiu dentro das 24 h: a entrega vale")
	-- a conta do extra é refeita na entrega: nunca passa do teto da máquina
	state = box({ List = { mark(7, 1000) } })
	t.eq(R.Pay(state, 7, 1e9, 1, T0).Extra, 480, "o registro do malote não manda: o teto da máquina vale na entrega")
	for _, bad in { 0, -1, 0 / 0, "300" } :: { any } do
		t.eq(R.Pay(box({ List = { mark(7, 1000) } }), 7, bad, 100, T0), nil, "extra torto: " .. tostring(bad))
	end

	-- dois amigos se roubando sem parar por um dia inteiro: cada lado recebe UMA vez, e nunca mais do que perdeu
	do
		local a, b = box(), box()
		local got = { a = 0, b = 0 }
		local lost = { a = 0, b = 0 }
		for i = 0, 200 do
			local now = T0 + i * 240 -- a proteção depois do roubo é de 3 minutos
			if now >= T0 + DAY then
				break
			end
			-- A rouba B
			local e = R.Extra(a, 2, 900, 650, now)
			lost.b += 900
			R.Mark(b, 1, "A", 900, now)
			local p = if e > 0 then R.Pay(a, 2, e, 650, now + 60) else nil
			got.a += if p then p.Extra else 0
			-- B rouba A
			e = R.Extra(b, 1, 900, 650, now + 120)
			lost.a += 900
			R.Mark(a, 2, "B", 900, now + 120)
			p = if e > 0 then R.Pay(b, 1, e, 650, now + 170) else nil
			got.b += if p then p.Extra else 0
		end
		t.eq(got.a .. " " .. got.b, "450 450", "dois amigos: uma vingança para cada um por dia, metade de um roubo")
		t.check(got.a <= lost.a and got.b <= lost.b, "e nunca mais do que perdeu")
	end
	-- o servidor cheio de amigos (7 bases): ninguém passa de 5 x 8 minutos da máquina num dia
	do
		local all = {}
		for i = 1, 7 do
			all[i] = { state = box(), got = 0, times = 0 }
		end
		for round = 0, 90 do
			local now = R.NextDay(T0) + round * 900
			if R.Day(now) ~= R.Day(R.NextDay(T0)) then
				break
			end
			for i, me in all do
				for j, other in all do
					if i ~= j then
						local e = R.Extra(me.state, j, 1e9, 650, now)
						local p = if e > 0 then R.Pay(me.state, j, e, 650, now + 60) else nil
						me.got += if p then p.Extra else 0
						me.times += if p then 1 else 0
						R.Mark(other.state, i, "P" .. i, 1e9, now + 60)
					end
				end
			end
		end
		for i, me in all do
			t.check(me.times <= 5, "amigo " .. i .. ": no máximo cinco por dia (" .. me.times .. ")")
			t.check(me.got <= 5 * 8 * 60 * 650, "amigo " .. i .. ": no máximo 40 minutos da máquina por dia")
		end
	end

	-- os carimbos: só mais uma ---------------------------------------------------------------------------------------------------
	local function stamp(count)
		local near = R.Next(count)
		return R.Stamp(count) .. " " .. (if near then near.Left .. " " .. near.Id else "fim")
	end
	t.eq(stamp(0), "0 1 Madeira", "nenhuma ainda: falta 1 para o de madeira")
	t.eq(stamp(1), "1 4 Ferro", "madeira")
	t.eq(stamp(3), "1 2 Ferro", "faltam 2 para o carimbo de ferro")
	t.eq(stamp(5), "2 10 Ouro", "ferro")
	t.eq(stamp(14), "2 1 Ouro", "falta 1 para o de ouro")
	t.eq(stamp(15), "3 25 Fogo", "ouro")
	t.eq(stamp(40), "4 fim", "fogo: o último")
	t.eq(stamp(999), "4 fim", "e fica nele")
	t.eq(stamp(0 / 0 :: any), "0 1 Madeira", "conta torta: do começo")
	state = box({ List = { mark(7, 1000) }, Count = 4 })
	paid = R.Pay(state, 7, 300, 100, T0)
	t.eq(paid.Stamp .. " " .. tostring(paid.New), "2 true", "a quinta: carimbo de ferro, novo")
	R.Mark(state, 8, "P8", 1000, T0)
	t.eq(tostring(R.Pay(state, 8, 300, 100, T0).New), "false", "a sexta usa o mesmo")

	-- o save: antigo, estragado e do futuro -----------------------------------------------------------------------------------------
	for name, raw in { nada = false, texto = "lixo", vazio = {}, torto = { List = "x", Paid = 7, Count = 0 / 0, Day = "hoje", Today = -3 } } :: { [string]: any } do
		local clean = R.Clean(if raw == false then nil else raw, T0)
		t.eq(#clean.List .. " " .. tostring(next(clean.Paid)) .. " " .. clean.Count .. " " .. clean.Day .. " " .. clean.Today, "0 nil 0 0 0", "save " .. name)
	end
	local clean = R.Clean({
		List = {
			mark(1, 100, T0 - 1), -- acabou
			mark(2, 100, T0 + 5 * DAY), -- relógio do futuro: no máximo 24 h
			mark(2, 900), -- repetido
			{ Id = 3, Took = 50, Until = T0 + 60 }, -- sem nome
			{ Id = "4", Name = "P4", Took = 50, Until = T0 + 60 },
			mark(5, 0 / 0),
			mark(6, 10), mark(7, 10), mark(8, 10), mark(9, 10), mark(10, 10),
			"lixo",
		},
		Paid = { ["7"] = T0 + 60, ["8"] = T0 - 1, ["9"] = T0 + 9 * DAY, ["10"] = "x" },
		Count = 12.8, Day = 5, Today = 99,
	}, T0)
	t.eq(#clean.List, 5, "no máximo cinco, todos de verdade")
	t.eq(clean.List[1].Id .. " " .. clean.List[1].Until - T0, "2 86400", "24 h no máximo")
	t.eq(clean.List[2].Id .. " " .. clean.List[2].Name, "3 ???", "sem nome: três interrogações")
	t.eq(clean.Paid["7"] - T0, 60, "quem já pagou")
	t.eq(tostring(clean.Paid["8"]) .. " " .. clean.Paid["9"] - T0 .. " " .. tostring(clean.Paid["10"]), "nil 86400 nil", "só o que ainda vale")
	t.eq(clean.Count, 12, "conta inteira")
	t.eq(R.Clean({ Day = R.Day(T0), Today = 3 }, T0).Today, 3, "as de hoje")
	t.eq(R.Clean({ Day = R.Day(T0) - 1, Today = 3 }, T0).Today, 0, "as de ontem não contam hoje")
	-- limpar não muda o que veio: quem lê o save para a tela não mexe nele
	local raw = box({ List = { mark(1, 100, T0 - 1) } })
	R.Clean(raw, T0)
	t.eq(#raw.List, 1, "o save de verdade só muda quando o servidor escreve")

	-- quem invadiu com a pessoa fora do jogo (o recado dos vizinhos): quem pagou foi o jogo. Away = quanto do Took foi assim; o Took continua sendo o
	-- teto da vingança, e Lost é o que saiu mesmo do cofre dela, o único número que a tela pode mostrar ------------------------------------------------
	state = box()
	one = R.Mark(state, 7, "Zeca", 4400, T0, true)
	t.eq(one.Took .. " " .. tostring(one.Away) .. " " .. R.Lost(one), "4400 4400 0", "invadiu com ela fora: dela não saiu nada")
	t.eq(R.Extra(state, 7, 1000, 1e6, T0), 500, "e a vingança paga o mesmo de sempre")
	t.eq(R.Extra(state, 7, 1e6, 1e6, T0), 4400, "com o mesmo teto")
	one = R.Mark(state, 7, "Zeca", 600, T0 + 60, true)
	t.eq(one.Took .. " " .. tostring(one.Away) .. " " .. R.Lost(one), "5000 5000 0", "veio de novo com ela fora: continua sem ter levado nada")
	one = R.Mark(state, 7, "Zeca", 500, T0 + 120)
	t.eq(one.Took .. " " .. R.Lost(one), "5500 500", "roubou de verdade depois: a tela diz só o que saiu do cofre dela")
	one = R.Mark(state, 7, "Zeca", 90, T0 + 120 + DAY)
	t.eq(tostring(one.Away) .. " " .. R.Lost(one), "nil 90", "a marca velha acabou, e o que era dela também")
	state = box()
	R.Mark(state, 7, "Zeca", 500, T0)
	one = R.Mark(state, 7, "Zeca", 4400, T0 + 60, true)
	t.eq(R.Lost(one), 500, "roubou de verdade e depois invadiu com ela fora: o de verdade não some")
	-- ida e volta do save, e o save de antes desta conta
	local serde = require("@lune/serde")
	local kept = R.Clean(serde.decode("json", serde.encode("json", state)), T0 + 60)
	t.eq(kept.List[1].Took .. " " .. tostring(kept.List[1].Away) .. " " .. R.Lost(kept.List[1]), "4900 4400 500", "o Away volta do save")
	kept = R.Clean({ List = { mark(7, 300) } }, T0)
	t.eq(tostring(kept.List[1].Away) .. " " .. R.Lost(kept.List[1]), "nil 300", "save antigo, sem o campo: levou o que levou")
	for name, bad in { texto = "x", nan = 0 / 0, negativo = -5, sim = true } :: { [string]: any } do
		local bent = mark(7, 300) :: any
		bent.Away = bad
		t.eq(R.Lost(R.Clean({ List = { bent } }, T0).List[1]), 300, "Away torto no save: " .. name)
	end
	local huge = mark(7, 300) :: any
	huge.Away = 1e9
	t.eq(R.Lost(R.Clean({ List = { huge } }, T0).List[1]), 0, "nunca menos que nada")

	-- o servidor, com os perfis e os envios de mentira -------------------------------------------------------------------------------
	local Revenge = t.require("ServerScriptService/Game/Revenge")
	Revenge.Warn = function() end
	local A, B, X = { UserId = 1, DisplayName = "Ana" }, { UserId = 2, DisplayName = "Beto" }, { UserId = 3, DisplayName = "Xico" }
	local function world()
		local w: any = { log = {}, now = T0, gang = false }
		w.profiles = {}
		for _, who in { A, B, X } do
			w.profiles[who.UserId] = { Data = { Wallet = 100, Vault = 1000, Farm = 1, Revenge = { List = {}, Paid = {}, Count = 0, Day = 0, Today = 0 } }, CanSave = true, Final = false }
		end
		w.system = Revenge.Make({
			Profile = function(who) return w.profiles[who.UserId] end,
			Now = function() return w.now end,
			Same = function() return w.gang end,
			Marked = function(victim, thief, one, state)
				table.insert(w.log, victim.DisplayName .. " quer " .. thief.DisplayName .. " " .. one.Took .. " " .. state.Count)
				if w.broken then error("caiu") end
			end,
			Paid = function(who, paid, m)
				table.insert(w.log, who.DisplayName .. " recebeu " .. paid.Extra .. " de " .. m.Revenge.Id)
				if w.broken then error("caiu") end
			end,
		})
		-- o que o Invasion e o Carry fazem: tira do cofre, põe o extra no registro, marca; na entrega, paga o normal e depois o extra
		function w.rob(thief, victim, amount)
			local m = { Kind = "invasion", Amount = amount, VictimId = victim.UserId, Revenge = w.system.Extra(thief, victim, amount) }
			w.system.Stolen(thief, victim, amount)
			return m
		end
		function w.home(who, m)
			w.profiles[who.UserId].Data.Wallet += m.Amount
			return w.system.OnDelivered(who, m)
		end
		function w.wallet(who)
			return w.profiles[who.UserId].Data.Wallet
		end
		function w.save(who)
			return w.profiles[who.UserId].Data.Revenge
		end
		return w
	end

	local w = world()
	local m = w.rob(A, B, 400)
	t.eq(m.Revenge, nil, "a Ana roubou o Beto: ela não tem nada contra ele, sem extra")
	t.eq(w.save(B).List[1].Id .. " " .. w.save(B).List[1].Name .. " " .. w.save(B).List[1].Took, "1 Ana 400", "e fica marcada no save dele")
	t.eq(#w.save(A).List, 0, "no dela, nada")
	t.eq(table.concat(w.log, ","), "Beto quer Ana 400 0", "o cartaz cai na tela dele")
	t.eq(w.home(A, m), nil, "a entrega dela é a de sempre")
	-- a vingança: o extra vai no malote, e a carteira só muda na entrega
	w.now += 600
	m = w.rob(B, A, 300)
	t.eq(m.Amount .. " " .. m.Revenge.Extra .. " " .. m.Revenge.For .. " " .. m.Revenge.Id .. " " .. m.Revenge.Stamp, "300 150 2 1 1", "o malote leva o normal e, à parte, a metade a mais")
	t.eq(w.wallet(B), 100, "na mão ainda não vale nada")
	local got = w.home(B, m)
	t.eq(got.Extra .. " " .. got.Count .. " " .. got.Stamp .. " " .. tostring(got.New) .. " " .. got.Name, "150 1 1 true Ana", "chegou em casa: o extra e o carimbo")
	t.eq(w.wallet(B), 100 + 300 + 150, "na carteira")
	t.eq(w.save(B).Count .. " " .. #w.save(B).List, "1 0", "no save")
	t.eq(w.system.OnDelivered(B, m), nil, "o mesmo malote de novo: nada")
	t.eq(w.wallet(B), 550, "paga uma vez só")
	t.eq(m.Revenge.Done, true, "o registro diz que foi uma vingança paga (a quadrilha pergunta)")
	t.eq(#w.save(A).List .. " " .. w.save(A).List[1].Id, "1 2", "e agora é a Ana que quer o Beto")
	-- logo depois, os dois se roubando: nada a mais até passarem as 24 h
	w.now += 600
	w.home(A, w.rob(A, B, 200))
	m = w.rob(B, A, 200)
	t.eq(m.Revenge, nil, "o Beto já recebeu dela hoje")
	t.eq(w.wallet(A), 100 + 400 + 200 + 100, "a vingança dela, uma vez")
	w.now += DAY
	t.eq(w.rob(B, A, 200).Revenge, nil, "a marca de ontem acabou")

	-- a polícia pegou: perdeu o extra, a marca continua
	w = world()
	w.rob(A, B, 400)
	m = w.rob(B, A, 300)
	t.eq(m.Revenge.Extra, 150, "saiu com o extra")
	-- (o malote some com a polícia: ninguém chama OnDelivered)
	t.eq(w.wallet(B) .. " " .. w.save(B).Count .. " " .. #w.save(B).List, "100 0 1", "sem entrega: sem extra, sem carimbo, e a marca continua")
	w.now += 300
	t.eq(w.rob(B, A, 100).Revenge.Extra, 50, "e dá para tentar de novo")
	-- outra pessoa pegou o malote do chão: o extra não é dela
	t.eq(w.home(X, m), nil, "o Xico levou o malote: só o normal")
	t.eq(w.wallet(X) .. " " .. w.save(X).Count, "400 0", "sem extra e sem carimbo")
	t.eq(w.home(B, m).Extra, 150, "voltou para a mão do Beto: vale")
	-- dois malotes de vingança contra a mesma pessoa: só o primeiro que chega paga
	w = world()
	w.rob(A, B, 400)
	local first, second = w.rob(B, A, 300), w.rob(B, A, 300)
	t.eq(w.home(B, first).Extra, 150, "o primeiro")
	t.eq(w.home(B, second), nil, "o segundo: já foi pago")
	t.eq(w.wallet(B), 100 + 600 + 150, "uma vez só")
	-- quadrilha
	w = world()
	w.gang = true
	w.rob(A, B, 400)
	t.eq(#w.save(B).List .. " " .. #w.log, "0 0", "da mesma quadrilha: não marca nem avisa")
	-- o ladrão que entra para a quadrilha depois de marcado não rende o extra
	w = world()
	w.rob(A, B, 400)
	w.gang = true
	t.eq(w.rob(B, A, 300).Revenge, nil, "agora são da mesma quadrilha: sem extra")
	-- nem se entrou com o malote na mão
	w = world()
	w.rob(A, B, 400)
	m = w.rob(B, A, 300)
	w.gang = true
	t.eq(w.home(B, m).Extra, 150, "o malote que já estava na rua vale: ele já tinha se vingado")
	-- quem não salva: não marca, não leva extra, não recebe
	for _, bad in { { CanSave = false }, { Final = true } } :: { any } do
		w = world()
		for k, v in bad do w.profiles[2][k] = v end
		w.rob(A, B, 400)
		t.eq(#w.save(B).List .. " " .. #w.log, "0 0", "perfil que não salva: sem marca")
		w = world()
		w.rob(A, B, 400)
		m = w.rob(B, A, 300)
		for k, v in bad do w.profiles[2][k] = v end
		t.eq(w.home(B, m), nil, "nem extra")
		t.eq(w.save(B).Count, 0, "nem conta")
	end
	w = world()
	w.profiles[2] = nil
	t.eq(w.system.Extra(B, A, 300), nil, "sem perfil: sem extra")
	w.system.Stolen(A, B, 300)
	t.eq(w.system.State(B), nil, "e sem State")
	-- o depois quebrado não desfaz nem repete
	w = world()
	w.broken = true
	w.rob(A, B, 400)
	t.eq(#w.save(B).List, 1, "marcado mesmo com o aviso caído")
	m = w.rob(B, A, 300)
	t.eq(w.home(B, m).Extra .. " " .. w.wallet(B), "150 550", "pago mesmo com o carimbo caído")
	t.eq(w.home(B, m), nil, "e uma vez só")
	-- save antigo (sem o campo): funciona do mesmo jeito
	w = world()
	w.profiles[2].Data.Revenge = nil
	w.rob(A, B, 400)
	t.eq(w.save(B).List[1].Id, 1, "save antigo: marca")
	-- o malote de outra coisa, sem extra ou com lixo no lugar dele
	for _, other in { { Kind = "shop", Amount = 5 }, { Kind = "invasion", Amount = 5, Revenge = "lixo" }, { Kind = "invasion", Amount = 5, Revenge = { For = 2, Id = 1, Extra = 0 / 0 } } } :: { any } do
		t.eq(w.system.OnDelivered(B, other), nil, "malote comum: nada")
	end
	-- o que vai para a tela
	w = world()
	w.rob(A, B, 400)
	local seen = w.system.State(B)
	t.eq(seen.Count .. " " .. #seen.List .. " " .. seen.List[1].Id .. " " .. seen.List[1].Name .. " " .. seen.List[1].Took, "0 1 1 Ana 400", "a marca")
	t.eq(seen.List[1].Until - T0 .. " " .. seen.List[1].From - T0, "86400 0", "até quando, e que já paga")
	w.home(B, w.rob(B, A, 100))
	w.rob(A, B, 50)
	seen = w.system.State(B)
	t.eq(seen.Count .. " " .. seen.List[1].From - T0, "1 86400", "marcada de novo: a tela sabe que só volta a pagar amanhã")
	t.eq(#w.log, 3, "sem cartaz desta vez: marcou, marcou, pagou (o último roubo não promete nada)")
	t.eq(w.save(B).List[1].Until, T0 + DAY, "o State não muda o save")
	-- quem invadiu com ele fora: a tela recebe o Away, e um roubo de verdade depois mostra só o de verdade
	w = world()
	R.Mark(w.save(B), 1, "Ana", 4400, T0, true)
	t.eq(R.Lost(w.system.State(B).List[1]), 0, "o State leva o Away")
	t.eq(R.Lost(R.Live(w.system.State(B).List, T0, { [1] = 3 })[1]), 0, "e a lista da tela também")
	w.rob(A, B, 500)
	t.eq(R.Lost(R.Live(w.system.State(B).List, T0, { [1] = 3 })[1]), 500, "roubou de verdade: LEVOU $500")

	-- o que a tela usa ---------------------------------------------------------------------------------------------------------------
	local function live(list, plots)
		local out = {}
		for _, one in R.Live(list, T0, plots) do
			table.insert(out, one.Id .. "@" .. one.Plot)
		end
		return table.concat(out, " ")
	end
	local marks = {
		{ Id = 7, Name = "Zeca", Took = 300, Until = T0 + 50, From = T0 - 9 },
		{ Id = 8, Name = "Bia", Took = 900, Until = T0 + 50, From = T0 },
		{ Id = 9, Name = "Caio", Took = 999, Until = T0 + 50, From = T0 + 30 },
		{ Id = 10, Name = "Duda", Took = 999, Until = T0, From = T0 - 9 },
		{ Id = 11, Name = "Edu", Took = 999, Until = T0 + 50, From = T0 - 9 },
	}
	t.eq(live(marks, { [7] = 2, [8] = 5, [9] = 1, [10] = 3 }), "8@5 7@2", "só quem paga agora e está no servidor, o que levou mais primeiro (9 já pagou hoje, 10 venceu, 11 saiu)")
	t.eq(live(marks, {}), "", "ninguém aqui: nada")
	for _, bad in { false, "lixo", { "lixo", { Id = 7 } } } :: { any } do
		t.eq(live(bad or nil, { [7] = 2 }), "", "lixo no State: nada")
	end
	t.eq(R.Sealed(R.Seal(3, T0 + 600), T0), 3, "o carimbo do portão vai e volta")
	t.eq(R.Sealed(R.Seal(3, T0 + 600), T0 + 600), nil, "dez minutos depois, some")
	for _, bad in { false, "", "9|" .. T0 + 60, "0|" .. T0 + 60, "2", "2|x", 5 } :: { any } do
		t.eq(R.Sealed(bad or nil, T0), nil, "carimbo torto: " .. tostring(bad))
	end

	-- onde entra no jogo -------------------------------------------------------------------------------------------------------------
	local function code(path)
		return (string.gsub(t.readFile("avenida/src/" .. path), "%-%-[^\n]*", ""))
	end
	local function has(path, text, msg)
		t.check(string.find(code(path), text, 1, true) ~= nil, msg)
	end
	has("ServerScriptService/Game/Revenge.luau", "took = Rules.Lost(mark)", "o cartaz de PROCURADO também só diz o que saiu do cofre dela")
	local invasion = code("ServerScriptService/Game/Invasion.luau")
	local give = string.match(invasion, "local function giveBag.-\nend\n") or ""
	t.check(string.find(give, 'Revenge = hook("Revenge", "Extra", player, owner, worth(player, amount, owner))', 1, true) ~= nil, "o extra entra no registro do malote")
	local steal = string.match(invasion, "local function tryVaultSteal.-\nend\n") or ""
	local at1, at2 = string.find(steal, "if not giveBag", 1, true), string.find(steal, 'hook("Revenge", "Stolen", player, st.owner, amount)', 1, true)
	t.check(at1 ~= nil and at2 ~= nil and at2 > at1, "e só marca depois que o malote saiu")
	local carry = code("ServerScriptService/Game/Carry.luau")
	local deliver = string.match(carry, "local function deliver%(.-\nend\n") or ""
	t.check(string.find(deliver, "Registry.Revenge.OnDelivered, player, m", 1, true) ~= nil, "a entrega paga")
	local _, calls = string.gsub(carry, "Registry%.Revenge", "")
	t.eq(calls, 2, "e em nenhum outro lugar do malote (a conferência e a chamada, na entrega)")
	t.check(string.find(string.match(carry, "local function releaseVisuals.-\nend\n"), 'SetAttribute("Juros", nil)', 1, true) ~= nil, "sem malote, sem carimbo nele")
	t.check(string.find(string.match(carry, "function Carry%.Give.-\nend\n"), "record.Revenge.For == player.UserId then record.Revenge.Stamp", 1, true) ~= nil, "o carimbo só bate no malote de quem se vinga")
	has("ServerScriptService/Game/Data.luau", "Revenge = { List = {}, Paid = {}, Count = 0, Day = 0, Today = 0 }", "o campo novo tem padrão no save")
	has("ServerScriptService/Main.server.luau", '"Revenge"', "o Main liga a vingança")
	has("ServerScriptService/Game/Economy.luau", "Registry.Revenge.State(player)", "a tela recebe as marcas")
	for _, field in t.require("ReplicatedStorage/Shared/RebirthRules").Reset do
		t.check(field ~= "Revenge", "a ficha limpa não apaga os carimbos")
	end
	-- o lugar das duas peças no portão: fora do alcance das folhas abertas (o quanto elas chegam do meio, por nível da cerca) e sem entrar no chão; e o
	-- recado que cabe no malote
	do
		local Gate = Config.RevengeLook.Gate
		local HALF, TALL = 1.2, 1.55 -- a meia largura (torto) e a meia altura da maior das duas
		-- (as folhas de cada PortaoMinerio, abertas até o batente, na altura e no fundo das peças: 4 na Madeira, até 4,46 no Diamante)
		for level = 0, #t.require("ReplicatedStorage/Shared/LevelBook").Ores do
			local where, leaf = Gate.Spots[math.min(level, #Gate.Spots)], if level == 0 then 0 elseif level == 1 then 4.35 else 4.5
			t.check(where.X - HALF >= leaf, "a folha do portão não bate no cartaz, nível " .. level)
			t.check(where.Y - TALL >= 0.5, "nem entra no canteiro, nível " .. level)
			t.check(where.Z > 0, "do lado da rua, nível " .. level)
		end
		local Slam = Config.RevengeLook.Slam
		t.check(Slam.Cover <= 0.7 and Slam.In + Slam.Hold + Slam.Out < 1, "o recado cabe no malote, e o carimbo gigante sai logo da frente")
	end
	-- nada à venda
	for id in Config.Store.Items do
		t.check(string.find(string.lower(id), "ving") == nil and string.find(string.lower(id), "reveng") == nil, "nada de vingança na loja de Robux: " .. id)
	end
	for _, lang in { "pt", "en" } do
		for _, key in { "WARN", "WANTED", "TOOK", "PAYS", "GO", "NEXT", "NEXT_1", "TAG", "ROUTE", "BAG", "SEAL", "PAID", "NEW" } do
			t.check((Strings :: any)[lang]["REVENGE_" .. key] ~= nil, "falta " .. lang .. ".REVENGE_" .. key)
		end
	end
end
