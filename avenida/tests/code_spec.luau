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
	t.eq(try(one, "1234", "4321"), "Same", "a mesma de novo não gasta tentativa")
	t.eq(#one.Tries, 1, "e não entra na lista")
	t.eq(try(one, "1234", "1235"), "2220|2|false|false|0+0", "quase")
	t.eq(try(one, "1234", "1234"), "2222|3|true|true|10+0", "abriu na terceira: dez minutos")
	t.eq(show(one), TODAY .. "|4321,1235,1234|true|1|0", "um cofre aberto")
	t.eq(try(one, "1234", "1235"), "Over", "quem abriu não tenta de novo")
	t.eq(try(one, "1234", "1234"), "Over", "nem acerta duas vezes")
	t.eq(one.Total, 1, "nem soma duas vezes")
	t.eq(try(save({ Day = TODAY - 1 }), "1234", "1234"), "Day", "a senha é de outro dia: a tela pede de novo")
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
	t.eq(try(one, "8765", "8765"), "Over", "e acabou por hoje")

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
		for _, pig in { "Bronze", "Prata", "Ouro" } do
			t.check(type(texts["CODE_PIG_" .. pig]) == "string", lang .. ": falta o porquinho de " .. pig)
		end
		for _, key in { "PROMPT_CODE", "PROMPT_CODE_NAME", "CODE_LEFT_ONE", "CODE_LEFT", "CODE_NEW_IN", "CODE_WORLD", "CODE_WORLD_ONE", "CODE_OPENED_IN", "CODE_FAST" } do
			t.check(type(texts[key]) == "string", lang .. ": falta " .. key)
		end
	end
	t.eq(Strings.pt.PROMPT_CODE, "Tentar a senha", "o botão do porco")

	---------------------------------------------------------------------
	-- a tela abre agora? Quem tem lugar na corrida, não: na largada o corpo dela vai para o fim da avenida, e a contagem ficaria atrás da câmera do porco
	---------------------------------------------------------------------
	do
		local after = Config.Tutorial.Steps + 1
		local function why(change: { [string]: any }): string?
			local who: { [string]: any } = { Ready = true, Tutorial = after, Carrying = 0, Chased = false, RaceIn = nil }
			for key, value in change do
				who[key] = value
			end
			return Rules.Refusal(who)
		end
		t.eq(why({}), nil, "sossegada, abre")
		t.eq(why({ RaceIn = NOON }), "CODE_NO_RACE", "inscrita na corrida, não abre")
		t.eq(why({ Ready = false }), "CODE_WAIT", "a senha ainda não chegou")
		t.eq(why({ Tutorial = after - 1 }), "CODE_NO_TUTORIAL", "na lição, não")
		t.eq(why({ Tutorial = "x" }), "CODE_NO_TUTORIAL", "nem com a lição estragada")
		t.eq(why({ Carrying = 2 }), "CODE_NO_CARRYING", "com o malote, não")
		t.eq(why({ Chased = true, RaceIn = NOON }), "CODE_NO_CHASED", "fugindo, não: e o motivo é a polícia")

		-- a tela de verdade (CodeGame), no estúdio, com o porco e o desenho de mentira
		local Telas = luau.load(t.readFile("avenida/tools/preview/telas.luau"), { debugName = "telas" })()
		local function none() end
		local function dummy(): any -- aceita qualquer pedido e não faz nada
			return setmetatable({}, { __index = function()
				return none
			end })
		end
		local function pig(marks: { [string]: any }): (any, { string }, any)
			local w = Telas(t.readFile, { lang = "pt" })
			local film: any = nil
			w.fakes.CodePig, w.fakes.FX, w.fakes.Wayfinder = dummy(), dummy(), dummy()
			w.fakes.CodePig.Ready = function()
				return true
			end
			w.fakes.CodeScreen = { Build = dummy }
			w.fakes.Cutscenes = { Film = function(_, opts)
				film = opts
			end, Busy = function()
				return film ~= nil
			end }
			w.player:SetAttribute("Tutorial", after)
			for key, value in marks do
				w.player:SetAttribute(key, value)
			end
			local Game, said = w.client("CodeGame"), {}
			Game.Start(function(text: string)
				table.insert(said, text)
			end)
			Game.SetSnapshot(Rules.State(save({ Day = TODAY }), TODAY, "1234", NOON))
			return Game, said, w
		end
		local Game, said, w = pig({})
		t.check(Game.Open() and #said == 0 and w.find("AvenidaCode", w.gui) ~= nil, "sem lugar na corrida, a tela da senha abre")
		Game.Close()
		t.eq(w.find("AvenidaCode", w.gui), nil, "e fecha")
		w.player:SetAttribute("RaceIn", NOON)
		t.eq(Game.Open(), false, "com lugar na corrida ela não abre")
		t.eq(w.find("AvenidaCode", w.gui), nil, "nem fica nada na tela")
		t.eq(table.concat(said, "|"), Strings.pt.CODE_NO_RACE, "e o aviso diz por quê")
		w.player:SetAttribute("RaceIn", nil)
		t.check(Game.Open(), "a corrida passou (ou ela desistiu): abre de novo")

		-- a reserva: a inscrição leva um instante para voltar do servidor. Se mesmo assim a largada pegar a senha (ou a roda de danças) aberta, ela fecha as duas
		w = Telas(t.readFile, { lang = "pt" })
		local closed = {}
		for _, name in { "Cutscenes", "FX", "Hud", "Juice", "SceneKit" } do
			w.fakes[name] = dummy()
		end
		w.fakes.Hud.Screen = function()
			return { W = 812, H = 375, Touch = true, Scale = Config.UI.Scale.Min, Inset = Config.UI.TopInset, Dock = 0, DockW = 0 }
		end
		for _, name in { "CodeGame", "DanceWheel" } do
			w.fakes[name] = { Close = function()
				table.insert(closed, name)
			end }
		end
		w.client("RaceScreen").Start()
		w.services.ReplicatedStorage.Remotes.Event.OnClientEvent:Fire("RaceStart", { Start = NOON, Best = 60, List = {} })
		table.sort(closed)
		t.eq(table.concat(closed, " "), "CodeGame DanceWheel", "a largada fecha a senha e a roda de danças")
	end

	---------------------------------------------------------------------
	-- O SERVIDOR (Game/DailyCode.Make), com DataStore, relógio e gente de mentira. Aqui, com a senha sorteada (From = nil), que é o caso difícil: cada
	-- servidor tiraria uma. Com a conta da data, que é como o jogo está, quem confere é o discord_spec
	---------------------------------------------------------------------
	local from = C.From
	t.eq(from, 20815, "no jogo, desde 28/12/2026 a senha sai da data")
	C.From = nil
	local Server = t.require("ServerScriptService/Game/DailyCode")
	local INCOME = Formulas.FarmIncome(5) -- a máquina de quem joga nestes testes
	local warned = {}
	Server.Warn = function(...)
		table.insert(warned, tostring((...)))
	end

	-- o DataStore do mundo: um só para todos os servidores. down = fora do ar; clash = outro servidor grava no meio do primeiro UpdateAsync
	local function cloud()
		local w = { data = {}, down = false, writes = 0, reads = 0, clash = nil }
		w.store = {
			UpdateAsync = function(_, key, change)
				if w.down then
					error("502 DataStore fora do ar")
				end
				w.reads += 1
				local new = change(w.data[key])
				local clash = w.clash
				if clash then -- chegou antes: o Roblox chama a função de novo, com o que está lá agora
					w.clash = nil
					w.data[key] = clash
					new = change(w.data[key])
				end
				if new ~= nil then
					w.writes += 1
					w.data[key] = table.clone(new)
				end
				return w.data[key]
			end,
			GetAsync = function(_, key)
				if w.down then
					error("502 DataStore fora do ar")
				end
				w.reads += 1
				return w.data[key]
			end,
		}
		return w
	end

	-- um servidor. As esperas não esperam (contam); o que é para depois fica numa fila com hora, que o tick anda
	local function server(net, seed, over)
		local s = { now = NOON, players = {}, waits = 0, rains = {}, gave = {}, done = {}, paid = 0, turned = 0, queue = {}, refuse = nil, rainOk = true }
		local rng = Rng.new(seed)
		local deps = {
			Store = function()
				return net.store
			end,
			Now = function() return s.now end,
			Rand = function() return rng:NextFloat() end,
			Wait = function(seconds)
				s.waits += seconds
				if s.onWait then
					s.onWait()
				end
			end,
			Later = function(seconds, fn)
				table.insert(s.queue, { At = s.now + seconds, Fn = fn })
			end,
			Profile = function(player) return player.profile end,
			Allow = function(player) return player.fast ~= true end,
			Refuse = function() return s.refuse end,
			Pay = function(_, amount) return amount end,
			Rain = function(player, coins, gold, got)
				if s.rainOk == "erro" then
					error("sem NoteRain")
				end
				table.insert(s.rains, { player = player, coins = coins, gold = gold, got = got })
				return s.rainOk
			end,
			Give = function(player, amount)
				player.profile.Data.Wallet += amount
				table.insert(s.gave, amount)
			end,
			Paid = function() s.paid += 1 end,
			Done = function(player, result, money) table.insert(s.done, player.name .. ":" .. result.N .. ":" .. tostring(result.Won) .. ":" .. money) end,
			Turned = function() s.turned += 1 end,
		}
		for k, v in over or {} do
			deps[k] = v
		end
		s.sys = Server.Make(deps)
		function s.tick(seconds) -- anda o relógio e faz o que estava marcado, na ordem
			local stop = s.now + (seconds or 0)
			while true do
				local best
				for i, one in s.queue do
					if one.At <= stop and (not best or one.At < s.queue[best].At) then
						best = i
					end
				end
				if not best then
					break
				end
				local one = table.remove(s.queue, best)
				s.now = math.max(s.now, one.At)
				one.Fn()
			end
			s.now = stop
		end
		function s.join(name, code, extra)
			local data = { Wallet = 0, Farm = 5, Weapons = { Soco = 1 }, Tutorial = Config.Tutorial.Steps + 1, Code = code or save() }
			for k, v in extra or {} do
				data[k] = v
			end
			local p = { name = name, profile = { CanSave = true, Final = false, Data = data } }
			table.insert(s.players, p)
			return p
		end
		s.sys.Turn()
		s.tick(0)
		return s
	end
	local function list(code)
		local out = {}
		for i = 1, #code do
			out[i] = tonumber(string.sub(code, i, i))
		end
		return out
	end
	local function wrong(code) -- um palpite errado qualquer: a senha andada uma casa
		return string.sub(code, 2) .. string.sub(code, 1, 1)
	end
	local function guesses(code) -- cinco palpites diferentes que não abrem
		local out, spare = {}, ""
		for i = 1, 8 do
			if not string.find(code, tostring(i), 1, true) then
				spare ..= i
			end
		end
		for i = 1, 4 do
			out[i] = string.sub(code, 1, i - 1) .. string.sub(spare, i, i) .. string.sub(code, i + 1)
		end
		out[5], out[6] = wrong(code), spare
		return out
	end

	-- dois servidores no mesmo dia: a mesma senha, e o segundo não grava nada
	do
		local net = cloud()
		local a = server(net, 1)
		local key = Rules.Key(TODAY)
		t.check(Rules.Is(net.data[key].Code), "o primeiro servidor do dia grava a senha")
		t.eq(net.data[key].Opened, 0, "e o placar do mundo começa em zero")
		local code, writes = net.data[key].Code, net.writes
		local b = server(net, 2)
		t.eq(net.data[key].Code, code, "o segundo não muda a senha")
		t.eq(net.writes, writes, "nem grava")
		local ana, bia = a.join("Ana"), b.join("Bia")
		t.eq(row(a.sys.Try(ana, TODAY, list(code)).Result.Marks), "2222", "abre no primeiro")
		t.eq(row(b.sys.Try(bia, TODAY, list(code)).Result.Marks), "2222", "e abre no segundo: a mesma")
		-- lê uma vez por dia: o relógio anda e ninguém pergunta de novo
		local reads = net.reads
		for _ = 1, 50 do
			a.sys.Turn()
			a.sys.State(ana)
			a.tick(5)
		end
		t.eq(net.reads, reads, "leu uma vez, não pergunta mais")
		-- dois servidores ligando no mesmo instante: vale o que gravou primeiro
		local race = cloud()
		race.clash = { Code = "8765", Opened = 7 }
		local c = server(race, 3)
		local caio = c.join("Caio")
		t.eq(row(c.sys.Try(caio, TODAY, list("8765")).Result.Marks), "2222", "outro gravou no meio: vale a dele")
		t.eq(race.data[key].Code, "8765", "e ninguém passa por cima")
	end

	-- a senha nunca vai para a tela antes do fim: tudo que o servidor manda, olhado por dentro
	do
		local net = cloud()
		local s = server(net, 11)
		local code = net.data[Rules.Key(TODAY)].Code
		local p = s.join("Ana")
		t.check(not leaks(s.sys.State(p), code), "no estado, antes de tentar")
		for i, guess in guesses(code) do
			local out = s.sys.Try(p, TODAY, list(guess))
			if i < 6 then
				t.check(out.Ok and not leaks(out, code), "nem na resposta do palpite " .. i)
				t.check(not leaks(s.sys.State(p), code), "nem no estado depois dele")
			else
				t.eq(out.State.Code, code, "acabaram as seis: a senha aparece")
				t.eq(tostring(out.Result.Over) .. ":" .. tostring(out.Result.Won), "true:false", "e ele não abriu")
			end
		end
		-- quem abriu em outro servidor e quem não abriu veem a mesma coisa quando voltam
		t.eq(#s.sys.State(p).Tries, 6, "os seis palpites continuam lá")
	end

	-- o prêmio sai uma vez só, e cada dólar também: na chuva ou, o que sobrou, na carteira
	do
		local net = cloud()
		local s = server(net, 21)
		local code = net.data[Rules.Key(TODAY)].Code
		local p = s.join("Ana")
		t.eq(s.sys.Try(p, TODAY, list(wrong(code))).Money, 0, "errou: nada")
		local out = s.sys.Try(p, TODAY, list(code))
		local prize = 12 * 60 * INCOME
		t.eq(out.Money, prize, "na segunda: doze minutos da máquina")
		t.eq(p.profile.Data.Wallet, 0, "o dinheiro sai no espirro, não antes")
		t.eq(s.sys.Try(p, TODAY, list(code)).Ok, false, "abrir de novo não vale")
		t.eq(#s.rains, 0, "a chuva espera a cena")
		s.tick(C.Rain.Delay)
		t.eq(#s.rains, 1, "uma chuva")
		local rain = s.rains[1]
		local sum = 0
		for _, coin in rain.coins do
			sum += coin
		end
		t.eq(#rain.coins .. ":" .. sum .. ":" .. rain.gold, C.Rain.Coins .. ":" .. prize .. ":0", "as moedas somam o prêmio, nenhuma dourada")
		for i = 1, 5 do -- ela pega cinco
			p.profile.Data.Wallet += rain.coins[i]
			rain.got(rain.coins[i])
		end
		s.tick(C.Rain.Seconds + 2)
		t.eq(p.profile.Data.Wallet, prize, "o que ficou no chão vai para a carteira: nem um dólar a mais ou a menos")
		t.eq(#s.gave .. ":" .. s.paid, "1:1", "de uma vez, e aí grava")
		s.sys.OnPlayerRemoving(p)
		s.sys.SettleAll()
		s.tick(100)
		t.eq(p.profile.Data.Wallet, prize, "sair depois não paga de novo")
		t.eq(table.concat(s.done, " "), "Ana:1:false:0 Ana:2:true:" .. prize, "o que os outros sistemas ficam sabendo")
	end
	do -- pegou todas: grava na hora, sem esperar o tempo da chuva, e uma vez só
		local net = cloud()
		local s = server(net, 27)
		local p = s.join("Ana")
		s.sys.Try(p, TODAY, list(net.data[Rules.Key(TODAY)].Code))
		s.tick(C.Rain.Delay)
		for i, coin in s.rains[1].coins do
			t.eq(s.paid, 0, "ainda tem moeda no chão")
			p.profile.Data.Wallet += coin
			s.rains[1].got(coin)
			t.eq(s.paid, if i == #s.rains[1].coins then 1 else 0, "a última moeda grava o save")
		end
		s.tick(C.Rain.Seconds + 5)
		s.sys.OnPlayerRemoving(p)
		t.eq(p.profile.Data.Wallet .. ":" .. #s.gave .. ":" .. s.paid, 12 * 60 * INCOME .. ":0:1", "e nada mais sai depois")
	end
	do -- sai no meio: recebe na saída, e a chuva não sai para quem já foi
		local net = cloud()
		local s = server(net, 22)
		local code = net.data[Rules.Key(TODAY)].Code
		local a, b, c = s.join("Ana"), s.join("Bia"), s.join("Caio")
		for _, p in { a, b, c } do
			s.sys.Try(p, TODAY, list(code))
		end
		s.sys.OnPlayerRemoving(a) -- antes do espirro
		t.eq(a.profile.Data.Wallet, 12 * 60 * INCOME, "saiu durante a cena: leva tudo")
		s.tick(C.Rain.Delay)
		t.eq(#s.rains, 2, "e não chove para quem saiu")
		s.rains[1].got(s.rains[1].coins[1])
		b.profile.Data.Wallet += s.rains[1].coins[1]
		s.sys.OnPlayerRemoving(b) -- com moedas no chão
		t.eq(b.profile.Data.Wallet, 12 * 60 * INCOME, "saiu com moedas no chão: leva o resto")
		s.sys.SettleAll() -- o servidor fechou
		t.eq(c.profile.Data.Wallet, 12 * 60 * INCOME, "o servidor fechou: quem ficou recebe")
		s.tick(100)
		t.eq(a.profile.Data.Wallet + b.profile.Data.Wallet + c.profile.Data.Wallet, 3 * 12 * 60 * INCOME, "e nada sai duas vezes")
		t.eq(s.paid, 0, "quem sai é gravado pela saída, não por aqui")
	end
	do -- o servidor fecha com moedas no chão: o Main paga primeiro e só depois tira a foto do save (roda o pedaço de verdade do Main)
		local net = cloud()
		local s = server(net, 28)
		local code = net.data[Rules.Key(TODAY)].Code
		local a, b = s.join("Ana"), s.join("Bia")
		s.sys.Try(a, TODAY, list(code))
		s.tick(C.Rain.Delay)
		s.sys.Try(b, TODAY, list(code)) -- a Bia ainda está vendo a cena
		s.rains[1].got(s.rains[1].coins[1])
		a.profile.Data.Wallet += s.rains[1].coins[1]
		local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
		local at = string.find(main, "game:BindToClose(function()", 1, true)
		local close
		local saved = {}
		luau.load(string.sub(main, at), {
			debugName = "MainClose",
			environment = {
				SYSTEMS = { "Quebrado", "Plots", "DailyCode" },
				Registry = {
					Quebrado = { OnClosing = function() error("um sistema quebrado não segura os outros") end },
					Plots = {},
					DailyCode = { OnClosing = s.sys.SettleAll },
					Data = {
						Save = function(player, final) saved[player.name] = player.profile.Data.Wallet .. ":" .. tostring(final) end,
						ActiveSaves = function() return 0 end,
					},
				},
				Players = { GetPlayers = function() return { a, b } end },
				game = { BindToClose = function(_, fn) close = fn end },
				task = { spawn = function(fn) fn() end, wait = function() end },
				os = os, type = type, pcall = pcall, error = error, warn = function() end,
			},
		})()
		close()
		local prize = 12 * 60 * INCOME .. ":true"
		t.eq(saved.Ana .. " " .. saved.Bia, prize .. " " .. prize, "o save do fechamento já leva as moedas que ficaram no chão")
	end
	for _, bad in { false, "erro" } do -- a chuva não saiu: o dinheiro vai direto
		local net = cloud()
		local s = server(net, 23)
		local p = s.join("Ana")
		s.rainOk = bad
		s.sys.Try(p, TODAY, list(net.data[Rules.Key(TODAY)].Code))
		s.tick(C.Rain.Delay + 0.01)
		t.eq(p.profile.Data.Wallet, 12 * 60 * INCOME, "sem chuva, na carteira")
	end
	do -- o marco: as douradas são o dinheiro dele, e o consolo são poucas moedas
		local net = cloud()
		local s = server(net, 24)
		local code = net.data[Rules.Key(TODAY)].Code
		local p, q = s.join("Ana", save({ Day = TODAY - 5, Total = 6, Marks = 1 })), s.join("Bia")
		local out = s.sys.Try(p, TODAY, list(code))
		t.eq(out.Money, (12 + 10) * 60 * INCOME, "o prêmio do dia e o do marco")
		t.eq(out.Result.Mark .. ":" .. tostring(out.Result.Pig), "7:Bronze", "o porquinho de bronze")
		for _, guess in guesses(code) do
			out = s.sys.Try(q, TODAY, list(guess))
		end
		t.eq(out.Money, 60 * INCOME, "um minuto de consolo")
		s.tick(10)
		table.sort(s.rains, function(a, b)
			return #a.coins > #b.coins
		end)
		local gold = 0
		for i = #s.rains[1].coins - C.Rain.Gold + 1, #s.rains[1].coins do
			gold += s.rains[1].coins[i]
		end
		t.eq(#s.rains[1].coins .. ":" .. s.rains[1].gold .. ":" .. gold, C.Rain.Coins .. ":" .. C.Rain.Gold .. ":" .. 10 * 60 * INCOME, "as últimas são douradas e valem o marco")
		t.eq(#s.rains[2].coins .. ":" .. s.rains[2].gold, C.Rain.Lost .. ":0", "o consolo cabe na mão")
		t.check(C.Rain.Coins <= Config.NoteRain.Most, "cabem numa chuva só")
	end

	-- quem não pode tentar, e o que não vale
	do
		local net = cloud()
		local s = server(net, 31)
		local code = net.data[Rules.Key(TODAY)].Code
		local p = s.join("Ana")
		local function why(player, day, guess)
			local out = s.sys.Try(player, day, guess)
			return if out == nil then "nada" else tostring(out.Ok) .. ":" .. tostring(out.Why)
		end
		t.eq(why(s.join("Novo", nil, { Tutorial = 1 }), TODAY, list(code)), "false:CODE_NO_TUTORIAL", "no tutorial, não")
		s.refuse = "CODE_NO_FAR"
		t.eq(why(p, TODAY, list(code)), "false:CODE_NO_FAR", "de longe, não")
		s.refuse = nil
		for _, bad in { "1234", { 1, 1, 2, 3 }, { 1, 2, 3 }, { "1", "2", "3", "4" }, { 1, 2, 3, 99 }, {} } do
			t.eq(why(p, TODAY, bad), "false:nil", "palpite torto não gasta tentativa")
		end
		t.eq(why(p, TODAY, nil), "false:nil", "nem o vazio")
		for _, day in { TODAY - 1, TODAY + 1, "hoje", 0 / 0 } do
			t.eq(why(p, day, list(code)), "false:CODE_CHANGED", "de outro dia, não")
		end
		t.eq(#p.profile.Data.Code.Tries, 0, "nada disso entrou no save")
		t.eq(why(p, TODAY, list(wrong(code))), "true:nil", "um palpite de verdade")
		t.eq(why(p, TODAY, list(wrong(code))), "false:CODE_SAME", "o mesmo de novo")
		p.fast = true
		t.eq(why(p, TODAY, list(code)), "nada", "pedidos demais por segundo")
		p.fast = nil
		p.profile.CanSave = false
		t.eq(why(p, TODAY, list(code)), "nada", "save só de leitura: o prêmio se perderia")
		t.eq(s.sys.State(p), nil, "e nem o estado")
		p.profile.CanSave, p.profile.Final = true, true
		t.eq(why(p, TODAY, list(code)), "nada", "já está saindo")
		p.profile.Final = false
		p.profile.Data.Code = nil
		t.eq(why(p, TODAY, list(code)), "true:nil", "save sem o campo: joga do mesmo jeito")
		t.eq(p.profile.Data.Code.Total, 1, "e conta")
	end

	-- o DataStore caiu: ninguém fica sem jogar, e a senha daqui não entra na conta do mundo
	do
		local net = cloud()
		net.down = true
		local s = server(net, 41)
		t.eq(s.waits, 2 + 5 + 10, "tenta de novo três vezes, cada vez mais devagar")
		local p = s.join("Ana")
		local state = s.sys.State(p)
		t.eq(tostring(state.Wait) .. ":" .. tostring(state.World), "nil:nil", "joga com uma senha só daqui, sem a linha do mundo")
		local guess = "1234"
		local out = s.sys.Try(p, TODAY, list(guess))
		t.check(out.Ok, "e o jogo segue")
		net.down = false
		s.sys.Flush()
		t.eq(next(net.data), nil, "alguém já tentou com ela: fica até a meia-noite, e nada dela vai para o mundo")
		s.now = MIDNIGHT + 5
		s.sys.Turn()
		s.tick(0)
		t.check(Rules.Is(net.data[Rules.Key(TODAY + 1)].Code), "no dia seguinte volta a ser a do mundo")
		-- caiu e voltou antes de alguém tentar: passa a valer a do mundo
		net = cloud()
		net.down = true
		s = server(net, 42)
		net.down = false
		net.data[Rules.Key(TODAY)] = { Code = "8765", Opened = 40 }
		s.sys.Flush()
		p = s.join("Bia")
		t.eq(s.sys.State(p).World, 40, "voltou: a linha do mundo aparece")
		t.eq(row(s.sys.Try(p, TODAY, list("8765")).Result.Marks), "2222", "e a senha é a de todo mundo")
		-- cai só na primeira: a segunda tentativa acerta
		net = cloud()
		net.down = true
		s = server(net, 43, { Wait = function()
			net.down = false
		end })
		t.check(Rules.Is(net.data[Rules.Key(TODAY)].Code), "a nova tentativa resolve")
		-- lixo na chave do dia: não vale como senha
		net = cloud()
		net.data[Rules.Key(TODAY)] = { Code = "1123", Opened = "x" }
		s = server(net, 44)
		t.check(Rules.Is(net.data[Rules.Key(TODAY)].Code), "senha torta na nuvem é trocada")
	end
	do -- enquanto a senha não chega, a tela espera, e tentar não gasta nada
		local net = cloud()
		local s
		local seen
		net.down = true
		s = server(net, 45, { Wait = function()
			if s and not seen then
				seen = true
			end
		end })
		local slow = { now = NOON }
		local hold = {}
		local sys = Server.Make({ Store = function() return net.store end, Now = function() return slow.now end, Rand = function() return 0.3 end, Wait = function() end,
			Later = function(_, fn) table.insert(hold, fn) end, Profile = function(p) return p.profile end, Allow = function() return true end, Refuse = function() return nil end,
			Pay = function(_, n) return n end, Rain = function() return true end, Give = function() end, Paid = function() end, Done = function() end, Turned = function() end })
		local p = s.join("Ana")
		t.eq(sys.State(p).Wait, true, "a senha ainda não veio: a tela espera")
		local out = sys.Try(p, TODAY, { 1, 2, 3, 4 })
		t.eq(tostring(out.Ok) .. ":" .. out.Why .. ":" .. #p.profile.Data.Code.Tries, "false:CODE_WAIT:0", "e tentar não gasta nada")
	end

	-- a meia-noite no meio do jogo
	do
		local net = cloud()
		local s = server(net, 51)
		local code = net.data[Rules.Key(TODAY)].Code
		local p, q = s.join("Ana", save({ Day = TODAY - 1, Total = 4, Marks = 1 })), s.join("Bia")
		s.sys.Try(p, TODAY, list(wrong(code)))
		s.sys.Try(q, TODAY, list(code))
		s.now = MIDNIGHT + 1
		local out = s.sys.Try(p, TODAY, list(code)) -- a tela dela ainda está no dia de ontem
		t.eq(tostring(out.Ok) .. ":" .. out.Why, "false:CODE_CHANGED", "o Barão trocou a senha: a tentativa não se perde")
		t.eq(out.State.Day .. ":" .. #out.State.Tries .. ":" .. out.State.Total, (TODAY + 1) .. ":0:4", "a tela recebe o dia novo, limpo, com os cofres dela")
		s.tick(0)
		local new = net.data[Rules.Key(TODAY + 1)].Code
		t.check(Rules.Is(new), "a senha nova está no mundo")
		t.eq(net.data[Rules.Key(TODAY)].Opened, 1, "e quem abriu ontem entrou na conta de ontem")
		t.check(s.turned >= 2, "todo mundo fica sabendo")
		out = s.sys.Try(p, TODAY + 1, list(new))
		t.eq(out.Result.N .. ":" .. tostring(out.Result.Won) .. ":" .. out.State.Total, "1:true:5", "e ela joga a de hoje desde a primeira")
		t.eq(s.sys.Try(q, TODAY + 1, list(new)).State.Total, 2, "quem abriu ontem abre hoje também")
	end

	-- o placar do mundo
	do
		local net = cloud()
		local a, b = server(net, 61), server(net, 62)
		local key = Rules.Key(TODAY)
		local code = net.data[key].Code
		for i = 1, 3 do
			a.sys.Try(a.join("A" .. i), TODAY, list(code))
		end
		b.sys.Try(b.join("B"), TODAY, list(code))
		local seer = a.join("Vera")
		t.eq(a.sys.State(seer).World, 3, "os daqui já aparecem")
		a.sys.Flush()
		b.sys.Flush()
		a.sys.Flush()
		t.eq(net.data[key].Opened, 4, "cada servidor soma só a parte dele")
		t.eq(net.data[key].Code, code, "e a senha continua lá")
		t.eq(a.sys.State(seer).World .. ":" .. b.sys.State(b.join("Olga")).World, "4:4", "os dois veem o mundo")
		net.down = true
		a.sys.Try(a.join("A4"), TODAY, list(code))
		a.sys.Flush()
		t.eq(a.sys.State(seer).World, nil, "falhou: a linha some, nunca um número inventado")
		net.down = false
		a.sys.Flush()
		t.eq(net.data[key].Opened, 5, "e na próxima volta soma o que faltou, uma vez")
		t.eq(a.sys.State(seer).World, 5, "e a linha volta")
		a.sys.Try(a.join("A5"), TODAY, list(code))
		net.down = true
		a.onWait = function()
			net.down = false
		end
		a.sys.Close()
		t.eq(net.data[key].Opened .. ":" .. a.sys.Pending(), "6:0", "o servidor fechando insiste e soma")
		local writes = net.writes
		a.sys.Close()
		a.sys.Flush()
		t.eq(net.writes, writes, "sem ninguém novo, não grava")
	end
	t.check(#warned > 0, "as falhas do DataStore avisam no log")
	C.From = from

	-- o porco se mexendo: toda cena começa e acaba com ele parado no lugar, sem pulo no meio, e a cartola volta para a cabeça
	do
		local function size(pose)
			local most = 0
			for _, v in pose do
				most = math.max(most, math.abs(((v[1] + 180) % 360) - 180) / 40, math.abs(v[2]), math.abs(v[3]), math.abs(v[4]))
			end
			return most
		end
		for _, act in { "Blink", "Twitch", "Laugh", "Gulp", "Sneeze" } do
			for _, calm in { false, true } do
				local long = Rules.Length(act)
				t.check(long > 0 and long <= 3, act .. " cabe em 3 s")
				for _, at in { 0, long, long + 1 } do
					local pose, cheeks, sweat = Rules.Pose(act, at, calm)
					t.check(size(pose) < 0.01 and cheeks < 0.01 and sweat < 0.01, act .. " parado em " .. at)
				end
				local old = Rules.Pose(act, 0, calm)
				for k = 1, 60 * long do
					local pose = Rules.Pose(act, k / 60, calm)
					for label, v in pose do
						local was = old[label] or { 0, 0, 0, 0 }
						t.check(math.abs(v[3] - was[3]) < 0.4 and math.abs(v[4] - was[4]) < 0.45, act .. ": " .. label .. " não pula de um quadro para o outro")
						t.check(v[1] == v[1] and v[2] == v[2], "número de verdade")
					end
					old = pose
				end
			end
		end
		local high, cheek = 0, 0
		for k = 0, 180 do
			local pose, cheeks = Rules.Pose("Sneeze", k / 60)
			high, cheek = math.max(high, pose.Cartola[3]), math.max(cheek, cheeks)
			t.check(pose.Cartola[3] >= -0.02, "a cartola nunca entra na cabeça")
		end
		t.check(high > 2 and high < 3.2, "a cartola voa alto: " .. high)
		t.check(cheek > 0.95, "a bochecha enche inteira")
		t.eq(next((Rules.Pose("Nada", 0.3))), nil, "cena que não existe: parado")
	end

	-- a câmera, na conta de verdade (a perspectiva): a faixa do porco cai inteira em cima das teclas, ou no pedaço livre ao lado do cartão (free = a parte da
	-- largura que sobra), no celular deitado, no computador e em pé; sem encostar nele nem no meio da praça, e nunca rente ao chão
	for _, screen in { { 812, 375, 0.4 }, { 1280, 720, 0.36 }, { 1920, 1080, 0.36 }, { 667, 375, 0.33 }, { 1024, 768, 0.36 }, { 390, 844 }, { 375, 812 }, { 768, 1024 } } do
		local aspect, free = screen[1] / screen[2], screen[3]
		local name = screen[1] .. "x" .. screen[2]
		for k, room in if free then { C.View.Wide, C.View.Card } else { C.View.Tall, C.View.TallCard } do
			local side = if k == 2 then free else nil
			local eye, far, turn, tilt = Rules.Shot(aspect, room, side)
			local lens = math.tan(math.rad(C.View.Lens / 2))
			local function seen(x, y) -- onde o ponto da frente dele aparece: de 0 a 1, da esquerda e do alto
				local right, up, ahead = -x, y - eye, far
				right, ahead = right * math.cos(turn) - ahead * math.sin(turn), ahead * math.cos(turn) + right * math.sin(turn)
				up, ahead = up * math.cos(tilt) + ahead * math.sin(tilt), ahead * math.cos(tilt) - up * math.sin(tilt)
				return 0.5 + right / ahead / lens / aspect / 2, 0.5 - up / ahead / lens / 2
			end
			for _, x in { -2.53, 0, 2.53 } do
				local left, top = seen(x, C.View.High)
				local _, low = seen(x, C.View.Low)
				t.check(left > 0 and left < (side or 1), name .. ": de lado ele cabe: " .. left)
				if x == 0 or not side then
					t.check(top >= room.Roof - 0.001 and low <= room.Floor + 0.001, name .. ": em pé ele cabe: " .. top .. " a " .. low)
				end
			end
			t.check(far > 6 and far <= C.View.Far, name .. ": nem em cima dele nem no meio da praça: " .. far)
			t.check(eye > 2, name .. ": a câmera não fica rente ao chão: " .. eye)
			t.check(tilt >= 0 and tilt < math.rad(16), name .. ": quase de frente para as janelas")
			t.check((turn > 0) == (side ~= nil), name .. ": só vira de lado para dar lugar ao cartão")
		end
	end

	-- as teclas mostram a melhor cor de cada desenho
	local known, words = Rules.Known({ { Guess = "1234", Marks = { 0, 1, 2, 0 } }, { Guess = "2568", Marks = { 2, 0, 1, 0 } } }), {}
	for sign = 1, #C.Signs do
		words[sign] = tostring(known[sign] or "-")
	end
	t.eq(table.concat(words, " "), "0 2 2 0 0 1 - 0", "o que já se sabe de cada desenho")
	t.eq(next(Rules.Known({})), nil, "sem palpite, nada")

	-- os porquinhos em cima do cofre da casa: os que ela ganhou e, depois do primeiro, a sombra dos que faltam
	do
		local function shelf(best)
			local words = {}
			for _, one in Rules.Shelf(best) do
				table.insert(words, one.Pig .. (if one.Got then "+" else "-"))
			end
			return table.concat(words, " ")
		end
		t.eq(shelf(nil), "", "sem marco, nada em cima do cofre")
		t.eq(shelf("Nada"), "", "nome que não existe: nada")
		t.eq(shelf("Bronze"), "Bronze+ Prata- Ouro-", "com 7 cofres")
		t.eq(shelf("Prata"), "Bronze+ Prata+ Ouro-", "com 30")
		t.eq(shelf("Ouro"), "Bronze+ Prata+ Ouro+", "com 60")
		local Layout = t.require("ReplicatedStorage/Shared/HomeLayout")
		local top = Layout.Stage.Top + 3.35 * Layout.Vault.Scale -- o tampo do cofre (o modelo Cofre: 3,35 do pé ao tampo, com o pé do HomeInside)
		local half, deep = 1.6 * Layout.Vault.Scale, 1.2 * Layout.Vault.Scale
		local places = {}
		for _, one in Rules.Shelf("Ouro") do
			local at = Layout.Pigs[one.Pig]
			local wide = 0.6 * at.Scale
			t.check(math.abs(at.Y - top) < 0.03, one.Pig .. ": em pé no tampo do cofre")
			t.check(math.abs(at.X - Layout.Vault.X) + wide < half and math.abs(at.Z - Layout.Vault.Z) + wide < deep, one.Pig .. ": inteiro em cima dele")
			t.check(at.Y + 1.76 * at.Scale < Layout.Room.H - 6, one.Pig .. ": longe do teto")
			for _, other in places do
				t.check(math.abs(at.X - other[1]) > wide + other[2] + 0.2, one.Pig .. ": sem encostar no vizinho")
			end
			table.insert(places, { at.X, wide })
			t.eq(#C.Pigs[one.Pig], 3, one.Pig .. ": tem a cor dele")
		end
		t.check(Layout.Pigs.Ouro.X == Layout.Vault.X and Layout.Pigs.Ouro.Scale > Layout.Pigs.Prata.Scale, "o de ouro é o do meio, e o maior")
	end

	-- o campo do save, no padrão do Data, e quem liga o quê
	local function source(path)
		return t.readFile("avenida/src/" .. path)
	end
	t.check(string.find(source("ServerScriptService/Game/Data.luau"), "Code = { Day = 0, Tries = {}, Won = false, Total = 0, Marks = 0 }", 1, true) ~= nil, "o save tem o campo novo")
	t.check(string.find(source("ServerScriptService/Main.server.luau"), 'table.insert(SYSTEMS, "DailyCode")', 1, true) ~= nil, "o servidor liga a senha")
	local live = source("ServerScriptService/Game/DailyCode.luau")
	t.check(string.find(live, "Random.new():NextNumber()", 1, true) ~= nil, "o sorteio, quando ligado, não tem semente: o código é público")
	t.check(string.find(live, 'StoreSuffix = "_check"', 1, true) ~= nil, "no Studio, outro DataStore")
	t.check(string.find(live, "DailyCode.OnClosing = system.SettleAll", 1, true) ~= nil, "e é por ele que o Main paga as moedas do chão ao fechar")
	t.check(string.find(live, "AvenidaDoAssalto_v1", 1, true) == nil and string.find(live, "Config.DataStoreName", 1, true) == nil, "e nunca o dos saves")
end
