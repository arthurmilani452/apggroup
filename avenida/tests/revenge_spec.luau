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
end
