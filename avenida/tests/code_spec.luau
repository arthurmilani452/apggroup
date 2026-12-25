-- A SENHA DO DIA: as contas puras (Shared/CodeRules), o Config, os textos e o servidor (Game/DailyCode) com um mundo falso: DataStore, relógio e
-- gente de mentira. Nada aqui grava em lugar nenhum.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/CodeRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local C = Config.DailyCode
	local NOON = 1797994800 + 2 * 86400 + 12 * 3600 -- 25/12/2026, meio-dia de Brasília
	local MIDNIGHT = NOON + 12 * 3600
	local TODAY = Rules.Day(NOON)

	local function row(marks)
		return table.concat(marks, "")
	end

	---------------------------------------------------------------------
	-- o pedido do dono, em números
	---------------------------------------------------------------------
	t.eq(table.concat(C.Signs, " "), "Coxinha Pastel Pombo Diamante Chave Colher Mascara Nota", "os oito desenhos")
	t.eq(C.Slots .. ":" .. C.Tries, "4:6", "quatro janelas, seis tentativas")
	t.eq(C.Store, "SenhaDoDia_v1", "o DataStore da senha (nunca muda)")
	t.eq(table.concat(C.Minutes, " "), "12 12 10 8 6 5", "o prêmio de cada tentativa, em minutos da máquina")
	t.eq(C.Lose, 1, "não abriu: um minuto de consolo")
	local marks = {}
	for i, m in C.Marks do
		marks[i] = m.At .. "=" .. m.Minutes .. (m.Pig or "")
	end
	t.eq(table.concat(marks, " "), "3=5 7=10Bronze 15=20 30=40Prata 60=60Ouro", "os marcos dos cofres abertos")

	---------------------------------------------------------------------
	-- a resposta das janelas: 2 verde, 1 amarelo, 0 cinza
	---------------------------------------------------------------------
	t.eq(row(Rules.Mark("1234", "1234")), "2222", "tudo certo")
	t.eq(row(Rules.Mark("1234", "4321")), "1111", "tem os quatro, todos fora do lugar")
	t.eq(row(Rules.Mark("1234", "5678")), "0000", "nenhum")
	t.eq(row(Rules.Mark("1234", "1352")), "2101", "um certo, dois fora do lugar, um que não tem")
	t.eq(row(Rules.Mark("8265", "8256")), "2211", "dois trocados")
	t.check(Rules.Right({ 2, 2, 2, 2 }) and not Rules.Right({ 2, 2, 2, 1 }), "só abre com as quatro verdes")
	t.check(Rules.Near({ 2, 2, 2, 0 }) and Rules.Near({ 1, 1, 2, 2 }), "quase: três no lugar, ou os quatro desenhos certos")
	t.check(not Rules.Near({ 2, 2, 0, 0 }) and not Rules.Near({ 1, 1, 1, 0 }) and not Rules.Near({ 2, 2, 2, 2 }), "não é quase (e quem abriu não é quase)")

	---------------------------------------------------------------------
	-- o palpite que chega da tela
	---------------------------------------------------------------------
	t.eq(Rules.Clean({ 1, 3, 5, 2 }), "1352", "quatro desenhos diferentes")
	t.eq(Rules.Clean({ 8, 7, 6, 5 }), "8765", "até o oitavo")
	for name, bad in {
		repetido = { 1, 1, 2, 3 }, falta = { 1, 2, 3 }, sobra = { 1, 2, 3, 4, 5 }, zero = { 0, 1, 2, 3 }, nove = { 9, 1, 2, 3 }, quebrado = { 1.5, 2, 3, 4 },
		texto = { "1", 2, 3, 4 }, nan = { 0 / 0, 2, 3, 4 }, infinito = { math.huge, 2, 3, 4 }, chave = { a = 1, b = 2, c = 3, d = 4 }, buraco = { 1, nil, 3, 4 },
		mais = { 1, 2, 3, 4, x = 5 }, palavra = "1234", numero = 1234, nada = false,
	} do
		t.eq(Rules.Clean(bad), nil, "palpite inválido: " .. name)
	end
	t.eq(Rules.Clean(nil), nil, "palpite que não veio")
	t.check(Rules.Is("1234") and Rules.Is("8567"), "é uma senha")
	for _, bad in { "1123", "123", "12345", "0123", "9123", "abcd", "", 1234, {}, false } do
		t.check(not Rules.Is(bad), "não é uma senha: " .. tostring(bad))
	end

	---------------------------------------------------------------------
	-- o sorteio: quatro desenhos sem repetir, qualquer senha igualmente possível
	---------------------------------------------------------------------
	do
		local rng = Rng.new(2026)
		local function rand()
			return rng:NextFloat()
		end
		local seen, count, place = {}, 0, {}
		for _ = 1, 20000 do
			local code = Rules.Draw(rand)
			t.check(Rules.Is(code), "senha torta: " .. tostring(code))
			if not seen[code] then
				seen[code] = true
				count += 1
			end
			for i = 1, 4 do
				local key = i .. string.sub(code, i, i)
				place[key] = (place[key] or 0) + 1
			end
		end
		t.eq(count, 1680, "as 1.680 senhas saem todas")
		for key, n in place do
			t.check(math.abs(n / 20000 - 1 / 8) < 0.02, "o desenho " .. key .. " sai mais que os outros: " .. n)
		end
		t.check(Rules.Is(Rules.Draw(function() return 0 end)) and Rules.Is(Rules.Draw(function() return 0.9999999 end)), "as pontas do sorteio")
	end

	---------------------------------------------------------------------
	-- o dia: vira à meia-noite de Brasília, como as missões
	---------------------------------------------------------------------
	t.eq(Rules.Day(MIDNIGHT - 1), TODAY, "23:59:59 ainda é hoje")
	t.eq(Rules.Day(MIDNIGHT), TODAY + 1, "meia-noite: dia novo")
	t.eq(Rules.Left(NOON), 12 * 3600, "ao meio-dia faltam doze horas")
	t.eq(Rules.Left(MIDNIGHT), 86400, "na virada, um dia inteiro")
	t.eq(Rules.Key(TODAY), "2026-12-25", "a chave do dia no DataStore")
	t.eq(Rules.Key(TODAY + 7), "2027-01-01", "virou o ano")
	local h, m = Rules.Clock(5 * 3600 + 12 * 60 + 1)
	t.eq(h .. ":" .. m, "5:13", "SENHA NOVA EM 5H 13M: arredonda para cima, nunca promete antes da hora")
	h, m = Rules.Clock(3)
	t.eq(h .. ":" .. m, "0:1", "nunca mostra zero antes da virada")
	h, m = Rules.Clock(3599)
	t.eq(h .. ":" .. m, "1:0", "59 min 59 s é uma hora")

	---------------------------------------------------------------------
	-- o save: limpa o que veio estragado e começa o dia
	---------------------------------------------------------------------
	local function save(over)
		local one = { Day = 0, Tries = {}, Won = false, Total = 0, Marks = 0 }
		for k, v in over or {} do
			one[k] = v
		end
		return one
	end
	local function show(s)
		return ("%d|%s|%s|%d|%d"):format(s.Day, table.concat(s.Tries, ","), tostring(s.Won), s.Total, s.Marks)
	end
	local one = save({ Day = TODAY - 1, Tries = { "1234", "5678" }, Won = true, Total = 4, Marks = 1 })
	Rules.Start(one, TODAY)
	t.eq(show(one), TODAY .. "||false|4|1", "dia novo: zera os palpites, nunca os cofres abertos")
	one = save({ Day = TODAY, Tries = { "1234" }, Total = 4, Marks = 1 })
	Rules.Start(one, TODAY)
	t.eq(show(one), TODAY .. "|1234|false|4|1", "o mesmo dia: volta no meio")
	one = save({ Day = TODAY + 3, Tries = { "1234" }, Won = true, Total = 4, Marks = 1 })
	Rules.Start(one, TODAY)
	t.eq(show(one), (TODAY + 3) .. "|1234|true|4|1", "relógio que volta não dá outra vez")
	one = { Day = 0 / 0, Tries = { "1123", 5, "1234", "1234", "2345", "3456", "4567", "5678", "6781" }, Won = "sim", Total = -3, Marks = 99.5 }
	Rules.Start(one, TODAY)
	t.eq(show(one), TODAY .. "||false|0|5", "save estragado conta como novo")
	one = { Day = TODAY, Tries = { "1123", 5, "1234", "1234", "2345", "3456", "4567", "5678", "6781" }, Won = "sim", Total = 2.7, Marks = 0 }
	Rules.Start(one, TODAY)
	t.eq(show(one), TODAY .. "|1234,2345,3456,4567,5678,6781|false|2|0", "fica só o que é palpite, sem repetir, até seis")

	---------------------------------------------------------------------
	-- tentar
	---------------------------------------------------------------------
	local function try(s, code, guess, day)
		local r, why = Rules.Try(s, day or TODAY, code, guess)
		return if r then ("%s|%d|%s|%s|%d+%d"):format(row(r.Marks), r.N, tostring(r.Won), tostring(r.Over), r.Minutes, r.Extra) else why
	end
	one = save({ Day = TODAY })
	t.eq(try(one, "1234", "4321"), "1111|1|false|false|0+0", "errou a primeira: nenhum prêmio ainda")
	t.eq(try(one, "1234", "4321"), "SAME", "a mesma de novo não gasta tentativa")
	t.eq(#one.Tries, 1, "e não entra na lista")
	t.eq(try(one, "1234", "1235"), "2220|2|false|false|0+0", "quase")
	t.eq(try(one, "1234", "1234"), "2222|3|true|true|10+0", "abriu na terceira: dez minutos")
	t.eq(show(one), TODAY .. "|4321,1235,1234|true|1|0", "um cofre aberto")
	t.eq(try(one, "1234", "1235"), "OVER", "quem abriu não tenta de novo")
	t.eq(try(one, "1234", "1234"), "OVER", "nem acerta duas vezes")
	t.eq(one.Total, 1, "nem soma duas vezes")
	t.eq(try(save({ Day = TODAY - 1 }), "1234", "1234"), "DAY", "a senha é de outro dia: a tela pede de novo")
	for n, guess in { "1234", "1235", "1236", "1237", "1238", "1243" } do
		local s = save({ Day = TODAY })
		for k = 1, n - 1 do
			Rules.Try(s, TODAY, "8765", ({ "1234", "1235", "1236", "1237", "1238" })[k])
		end
		t.eq(try(s, guess, if n == 1 then guess else "4321"), if n == 1 then "2222|1|true|true|12+0" else (row(Rules.Mark(guess, "4321")) .. "|" .. n .. "|false|" .. tostring(n == 6) .. "|" .. (if n == 6 then "1+0" else "0+0")), "tentativa " .. n)
	end
	for n = 1, 6 do
		local s = save({ Day = TODAY })
		for k = 1, n - 1 do
			Rules.Try(s, TODAY, "8765", ({ "1234", "1235", "1236", "1237", "1238" })[k])
		end
		local r = Rules.Try(s, TODAY, "8765", "8765")
		t.eq(r.Minutes, C.Minutes[n], "abriu na tentativa " .. n)
	end
	one = save({ Day = TODAY, Total = 9, Marks = 2 })
	for _, guess in { "1234", "1235", "1236", "1237", "1238" } do
		Rules.Try(one, TODAY, "8765", guess)
	end
	t.eq(try(one, "8765", "1243"), "0000|6|false|true|1+0", "acabaram as seis: o minuto de consolo")
	t.eq(show(one), TODAY .. "|1234,1235,1236,1237,1238,1243|false|9|2", "errar não tira nada do que ela já tem")
	t.eq(try(one, "8765", "8765"), "OVER", "e acabou por hoje")

	---------------------------------------------------------------------
	-- os marcos: cada um uma vez, e faltar um dia não zera nada
	---------------------------------------------------------------------
	do
		local s, day, got, minutes = save(), TODAY, {}, 0
		for n = 1, 70 do
			day += if n % 4 == 0 then 3 else 1 -- falta dois dias de vez em quando
			Rules.Start(s, day)
			local r = Rules.Try(s, day, "8765", "8765")
			t.eq(r.Minutes, 12, "todo dia paga")
			minutes += r.Extra
			if r.Extra > 0 then
				table.insert(got, r.Mark .. "=" .. r.Extra .. (r.Pig or ""))
			end
		end
		t.eq(table.concat(got, " "), "3=5 7=10Bronze 15=20 30=40Prata 60=60Ouro", "cada marco paga uma vez")
		t.eq(minutes, 135, "todos juntos: 135 minutos da máquina")
		t.eq(s.Total .. ":" .. s.Marks, "70:5", "e os cofres continuam somando")
	end
	do -- um save que já passou de um marco sem receber recebe tudo de uma vez (o número do marco muda no Config, por exemplo)
		local s = save({ Day = TODAY, Total = 7 })
		local r = Rules.Try(s, TODAY, "8765", "8765")
		t.eq(r.Extra .. ":" .. tostring(r.Pig) .. ":" .. s.Marks, "15:Bronze:2", "os marcos atrasados")
	end
	local function nextOf(total)
		local n = Rules.Next(total)
		return if n then ("%d|%d|%d|%s"):format(n.At, n.Left, n.Minutes, tostring(n.Pig)) else "nil"
	end
	t.eq(nextOf(0), "3|3|5|nil", "do zero: faltam três")
	t.eq(nextOf(2), "3|1|5|nil", "falta 1 para o próximo prêmio")
	t.eq(nextOf(3), "7|4|10|Bronze", "ganhou um, já aparece o outro")
	t.eq(nextOf(59), "60|1|60|Ouro", "o último")
	t.eq(nextOf(60), "nil", "depois do ouro, só os cofres")
	t.eq(tostring(Rules.Pig(6)) .. Rules.Pig(7) .. Rules.Pig(29) .. Rules.Pig(30) .. Rules.Pig(60) .. Rules.Pig(999), "nilBronzeBronzePrataOuroOuro", "o porquinho do salão")

	---------------------------------------------------------------------
	-- o dinheiro: minutos da máquina, com piso pela zona da arma
	---------------------------------------------------------------------
	t.eq(Rules.Money(12, 100, 1), 72000, "doze minutos da máquina")
	t.eq(Rules.Money(12, 2, 5), math.floor(12 * C.Floor * Config.Shops.Joalheria.Money + 0.5), "máquina fraca com arma da zona 5: vale o piso")
	t.eq(Rules.Money(1, Formulas.FarmIncome(1), 1), 120, "o consolo de quem está começando")
	t.eq(Rules.Money(0, 100, 5), 0, "sem prêmio, sem piso")
	t.check(Rules.Money(12, 0 / 0, 1) >= 0 and Rules.Money(12, 0 / 0, 1) < 1e6, "renda estranha não vira dinheiro estranho")
	for _, minutes in C.Minutes do -- o piso é só para quem tem a arma e ainda não tem a máquina: nunca passa da máquina no máximo
		t.check(Rules.Money(minutes, Formulas.FarmIncome(Config.Farm.MaxLevel), 5) == minutes * 60 * Formulas.FarmIncome(Config.Farm.MaxLevel), "o piso não passa da máquina cheia")
	end

	---------------------------------------------------------------------
	-- o que a tela pode saber: a senha, nunca antes do fim
	---------------------------------------------------------------------
	local function leaks(value, code)
		if type(value) == "table" then
			for k, v in value do
				if leaks(k, code) or leaks(v, code) then
					return true
				end
			end
			return false
		end
		return string.find(tostring(value), code, 1, true) ~= nil
	end
	one = save({ Day = TODAY, Total = 5, Marks = 1 })
	Rules.Try(one, TODAY, "8265", "8256")
	local state = Rules.State(one, TODAY, "8265", NOON, 1284)
	t.eq(state.Code, nil, "no meio do jogo a tela não recebe a senha")
	t.check(not leaks(state, "8265"), "nem escondida em outro lugar")
	t.eq(state.Tries[1].Guess .. ":" .. row(state.Tries[1].Marks), "8256:2211", "os palpites de hoje, com as cores")
	t.eq(("%d|%d|%s|%s|%d|%d|%d"):format(state.Day, state.Left, tostring(state.Won), tostring(state.Over), state.Total, state.Next.Left, state.World), TODAY .. "|43200|false|false|5|2|1284", "o resto")
	Rules.Try(one, TODAY, "8265", "8265")
	state = Rules.State(one, TODAY, "8265", NOON, nil)
	t.eq(state.Code .. ":" .. tostring(state.Over) .. ":" .. tostring(state.World), "8265:true:nil", "abriu: aí sim (e sem o placar do mundo a linha some)")
	t.eq(state.Pig, nil, "ainda sem porquinho")
	-- quem abriu e entra em outro servidor, com outra senha (o DataStore caiu lá): o cartão continua o dela
	state = Rules.State(one, TODAY, "1234", NOON, nil)
	t.eq(state.Code .. ":" .. row(state.Tries[1].Marks) .. ":" .. row(state.Tries[2].Marks), "8265:2211:2222", "o cartão de quem abriu não muda de servidor para servidor")
	-- ontem ela abriu; hoje o estado já é o de um dia novo, sem mexer no save
	local before = show(one)
	state = Rules.State(one, TODAY + 1, "4321", NOON + 86400, nil)
	t.eq(#state.Tries .. ":" .. tostring(state.Over) .. ":" .. tostring(state.Code) .. ":" .. state.Total, "0:false:nil:6", "amanhã começa limpo")
	t.eq(show(one), before, "olhar o estado não mexe no save")
	-- a senha deste servidor ainda não chegou: a tela sabe que é para esperar
	state = Rules.State(save({ Day = TODAY }), TODAY, nil, NOON, nil)
	t.eq(tostring(state.Wait) .. ":" .. tostring(state.Code), "true:nil", "sem a senha, espera")

	---------------------------------------------------------------------
	-- quantas pessoas abrem em seis? Um modelo de jeitos de jogar (não medido com gente de verdade): a meta é uns 80%
	---------------------------------------------------------------------
	do
		local rng = Rng.new(77)
		local all = {}
		for a = 1, 8 do
			for b = 1, 8 do
				for c = 1, 8 do
					for d = 1, 8 do
						local code = a .. b .. c .. d
						if Rules.Is(code) then
							table.insert(all, code)
						end
					end
				end
			end
		end
		-- o que cada um lembra dos palpites de antes. Atenta: tudo. Normal: usa o amarelo, mas esquece onde ele já esteve. Pequena: guarda os verdes
		-- e não repete os cinzas. Distraída: só guarda os verdes
		local WAYS = {
			{ Part = 0.2, Name = "atenta", Yellow = true, Gray = true, Spot = true }, { Part = 0.4, Name = "normal", Yellow = true, Gray = true },
			{ Part = 0.2, Name = "pequena", Gray = true }, { Part = 0.2, Name = "distraida" },
		}
		local function fits(way, guess, history)
			for _, old in history do
				if old.Guess == guess then
					return false
				end
				for i = 1, 4 do
					local sign = string.sub(old.Guess, i, i)
					local mark, here = old.Marks[i], string.find(guess, sign, 1, true)
					if mark == 2 and here ~= i or mark == 0 and way.Gray and here or mark == 1 and way.Yellow and (not here or way.Spot and here == i) then
						return false
					end
				end
			end
			return true
		end
		local opened, minutes = 0, 0
		for _, way in WAYS do
			local won = 0
			for _ = 1, 250 do
				local code, history = all[rng:NextInt(1, #all)], {}
				for n = 1, C.Tries do
					local guess
					for _ = 1, 4000 do -- a primeira que serve, olhando ao acaso
						guess = all[rng:NextInt(1, #all)]
						if fits(way, guess, history) then
							break
						end
					end
					local answer = Rules.Mark(code, guess)
					table.insert(history, { Guess = guess, Marks = answer })
					if Rules.Right(answer) then
						won += 1
						minutes += C.Minutes[n] * way.Part / 250
						break
					elseif n == C.Tries then
						minutes += C.Lose * way.Part / 250
					end
				end
			end
			opened += way.Part * won / 250
			print(("  [senha] %s: %.0f%% abrem em seis"):format(way.Name, 100 * won / 250))
		end
		print(("  [senha] todos juntos: %.0f%% abrem; prêmio médio do dia: %.1f minutos da máquina"):format(100 * opened, minutes))
		t.check(opened > 0.72 and opened < 0.9, "a meta é uns 80%: deu " .. opened)
	end

	---------------------------------------------------------------------
	-- os textos
	---------------------------------------------------------------------
	for lang, texts in Strings do
		for _, sign in C.Signs do
			t.check(type(texts["CODE_SIGN_" .. sign]) == "string", lang .. ": falta o nome do desenho " .. sign)
		end
		for _, key in { "CODE_NAME", "PROMPT_CODE", "PROMPT_CODE_NAME", "CODE_LEFT_ONE", "CODE_LEFT", "CODE_NEW_IN", "CODE_WORLD", "CODE_WORLD_ONE", "CODE_OPENED_IN", "CODE_FAST" } do
			t.check(type(texts[key]) == "string", lang .. ": falta " .. key)
		end
	end
	t.eq(Strings.pt.PROMPT_CODE, "Tentar a senha", "o botão do porco")

	t.check(luau ~= nil, "lune")
end
