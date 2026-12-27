-- A ligação com o DISCORD OFICIAL: a senha do dia calculada pela data (CodeRules.OfDay) e o recado que o robô de lá lê pela Open Cloud (Game/DiscordInfo),
-- com DataStore e relógio de mentira. Nada aqui grava em lugar nenhum.
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Rules = t.require("ReplicatedStorage/Shared/CodeRules")
	local Robo = t.require("ReplicatedStorage/Shared/RoboRules")
	local Info = t.require("ServerScriptService/Game/DiscordInfo")
	local Daily = t.require("ServerScriptService/Game/DailyCode")
	local C, D = Config.DailyCode, Config.Discord
	local MIDNIGHT = 1798426800 -- segunda, 28/12/2026, 00:00 de Brasília (03:00 UTC)
	local MONDAY = Rules.Day(MIDNIGHT)
	local HOUR, DAY = 3600, 86400

	---------------------------------------------------------------------
	-- a conta da senha: o robô do Discord foi escrito com estes números, então eles não mudam mais
	---------------------------------------------------------------------
	t.eq(tostring(C.From) .. " " .. table.concat(C.Formula, " "), "20815 7919 5413 1000003", "a conta combinada com o robô do Discord, e desde quando")
	t.eq(MONDAY, 20815, "28/12/2026 é o dia 20815 desde 1970")
	t.check(Rules.Fixed(MONDAY) and Rules.Fixed(MONDAY + 4000) and not Rules.Fixed(MONDAY - 1), "a conta vale desse dia em diante; antes, a sorteada")
	-- contas feitas à parte, em JavaScript e em Python (o arquivo que o dono passou para quem monta o robô)
	for day, code in { [20812] = "4837", [20813] = "6187", [20814] = "3874", [20815] = "3471", [20816] = "8567", [20819] = "3184", [20820] = "5362", [21180] = "4785" } do
		t.eq(Rules.OfDay(day), code, "a senha do dia " .. day)
	end
	local seen, kinds, last, before = {}, 0, "", ""
	for day = MONDAY, MONDAY + 3650 do
		local code = Rules.OfDay(day)
		t.check(Rules.Is(code), "senha torta no dia " .. day .. ": " .. code)
		t.check(code ~= last and code ~= before, "a mesma senha em dias colados: " .. day)
		before, last = last, code
		if not seen[code] then
			seen[code] = true
			kinds += 1
		end
	end
	t.check(kinds > 1300, "em dez anos saem quase todas as 1.680: " .. kinds)

	---------------------------------------------------------------------
	-- o recado
	---------------------------------------------------------------------
	t.eq(#D.Names, #C.Signs, "um nome escrito para cada desenho")
	t.eq(D.Store .. ":" .. D.Key, "DiscordInfo:hoje", "o DataStore e a chave que o robô lê (nunca mudam)")
	local info = Info.Of(MONDAY, "3471", MIDNIGHT + 5)
	t.eq(info.dia .. " " .. info.diaNumero, "2026-12-28 20815", "o dia de Brasília")
	t.eq(info.senha, "Pombo, Diamante, Máscara, Coxinha", "a senha por extenso, na ordem das janelas")
	t.eq(table.concat(info.senhaDesenhos, "+") .. " " .. info.senhaNumeros, "Pombo+Diamante+Máscara+Coxinha 3471", "em lista e em números")
	t.eq(info.senhaMudaUnix, MIDNIGHT + DAY, "vale até a meia-noite seguinte")
	local first = MIDNIGHT + 5 * DAY + 9 * HOUR + 150 -- sábado, 2/1/2027, 9:02:30
	t.eq(info.proximoDelegado .. " " .. info.proximoDelegadoUnix, "2027-01-02T09:02:30-03:00 " .. first, "o Delegado vem no sábado, às 9:02:30")
	t.eq(info.ultimoDelegado .. " " .. info.ultimoDelegadoUnix, "2027-01-02T22:32:30-03:00 " .. first + 27 * 1800, "a última vinda do dia")
	t.eq(info.delegadoCadaMinutos, 30, "de meia em meia hora")
	t.eq(info.proximoDelegadoUnix, Robo.Next(MIDNIGHT), "é a conta do próprio Delegado")
	local saturday = Info.Of(MONDAY + 5, "3184", first + 10)
	t.eq(saturday.proximoDelegado .. " " .. saturday.ultimoDelegado, "2027-01-02T09:32:30-03:00 2027-01-02T22:32:30-03:00", "no sábado, depois da primeira: a seguinte")
	local night = Info.Of(MONDAY + 5, "3184", first + 14 * HOUR)
	t.eq(night.proximoDelegado, "2027-01-09T09:02:30-03:00", "sábado à noite, depois da última: só no outro")
	Config.Robo.Enabled = false
	t.eq(Info.Of(MONDAY, "3471", MIDNIGHT).proximoDelegado, nil, "sem o Delegado, o recado sai sem ele")
	Config.Robo.Enabled = true

	---------------------------------------------------------------------
	-- quem grava por cima de quem
	---------------------------------------------------------------------
	t.check(Info.Newer(nil, info) and Info.Newer("lixo", info) and Info.Newer({}, info), "nada lá, ou lixo: grava")
	t.check(not Info.Newer(info, info), "o mesmo recado: não grava de novo")
	t.check(Info.Newer(info, saturday) and not Info.Newer(saturday, info), "só anda para a frente: relógio atrasado não volta o dia")
	t.check(Info.Newer(info, Info.Of(MONDAY, "1234", MIDNIGHT + 5)), "outra senha no mesmo dia: vale a de agora")
	t.check(Info.Newer(Info.Of(MONDAY + 5, "3184", MIDNIGHT + 5 * DAY), saturday), "no sábado, o próximo Delegado anda depois de cada vinda")

	---------------------------------------------------------------------
	-- o servidor
	---------------------------------------------------------------------
	local warned = 0
	Info.Warn = function() warned += 1 end
	local function cloud()
		local w = { value = nil, down = false, writes = 0, calls = 0 }
		w.store = {
			UpdateAsync = function(_, key, change)
				t.eq(key, "hoje", "só mexe nesta chave")
				w.calls += 1
				if w.down then
					error("502 DataStore fora do ar")
				end
				local new = change(w.value)
				if new ~= nil then
					w.value = new
					w.writes += 1
				end
			end,
		}
		return w
	end
	local function server(net, now)
		local s = { now = now }
		s.sys = Info.Make({ Store = function() return net.store end, Now = function() return s.now end, Later = function(fn) fn() end })
		return s
	end
	local net = cloud()
	local a, b = server(net, MIDNIGHT + 3), server(net, MIDNIGHT + 4)
	t.eq(a.sys.Write(), true, "antes de saber a senha, nada a fazer")
	t.eq(net.calls, 0, "e nem pergunta")
	a.sys.Day(MONDAY, "3471")
	t.eq(net.writes .. " " .. net.value.senhaNumeros, "1 3471", "o primeiro servidor grava")
	b.sys.Day(MONDAY, "3471")
	t.eq(net.writes, 1, "o segundo vê que já está lá")
	local calls = net.calls
	for _ = 1, 30 do
		a.now += 120
		a.sys.Write()
	end
	t.eq(net.calls, calls, "o dia inteiro sem perguntar de novo")
	a.now = MIDNIGHT + DAY + 60
	a.sys.Write()
	t.eq(net.calls, calls, "virou o dia: espera a senha nova, não grava a velha")
	net.down = true
	a.sys.Day(MONDAY + 1, "8567")
	t.eq(net.value.dia .. " " .. warned, "2026-12-28 1", "a rede caiu: avisa no log")
	net.down = false
	a.sys.Write()
	t.eq(net.value.dia .. " " .. net.value.senhaNumeros, "2026-12-29 8567", "e grava na volta seguinte")
	b.sys.Write()
	t.eq(net.value.dia, "2026-12-29", "o servidor que ficou para trás não volta o recado")
	-- a gravação de hoje falhou e a resposta de ontem chegou atrasada: este servidor continua cuidando do dia de hoje
	local slow = cloud()
	local late = server(slow, MIDNIGHT + DAY + 2)
	slow.down = true
	late.sys.Day(MONDAY + 1, "8567")
	late.sys.Day(MONDAY, "3471")
	slow.down = false
	late.sys.Write()
	t.eq(slow.value and slow.value.dia, "2026-12-29", "a resposta de ontem não segura o recado de hoje")
	-- sábado: depois de cada vinda, a próxima
	a.now = MIDNIGHT + 5 * DAY + 1
	a.sys.Day(MONDAY + 5, "3184")
	t.eq(net.value.proximoDelegadoUnix, first, "de manhã, a das 9:02")
	a.now = first + 60
	a.sys.Write()
	t.eq(net.value.proximoDelegadoUnix, first + 1800, "depois dela, a das 9:32")

	---------------------------------------------------------------------
	-- a senha do dia no servidor, com a conta da data
	---------------------------------------------------------------------
	local function world()
		local w = { data = {}, down = false }
		w.store = {
			UpdateAsync = function(_, key, change)
				if w.down then
					error("502 DataStore fora do ar")
				end
				local new = change(w.data[key])
				if new ~= nil then
					w.data[key] = new
				end
				return w.data[key]
			end,
			GetAsync = function(_, key)
				if w.down then
					error("502 DataStore fora do ar")
				end
				return w.data[key]
			end,
		}
		return w
	end
	local quiet = Daily.Warn
	Daily.Warn = function() end
	local function daily(sky, now)
		local s = { now = now or MIDNIGHT + HOUR, told = {}, queue = {} }
		s.sys = Daily.Make({
			Store = function() return sky.store end, Now = function() return s.now end,
			Rand = function()
				t.check(not Rules.Fixed(Rules.Day(s.now)), "com a conta da data ninguém sorteia")
				return 0.99
			end,
			Wait = function() end, Later = function(_, fn) table.insert(s.queue, fn) end,
			Profile = function(p) return p.profile end, Allow = function() return true end, Refuse = function() return nil end, Pay = function(_, n) return n end,
			Rain = function() return true end, Give = function() end, Paid = function() end, Done = function() end, Turned = function() end,
			Known = function(day, code) table.insert(s.told, day .. "=" .. code) end,
		})
		function s.run()
			while #s.queue > 0 do
				table.remove(s.queue, 1)()
			end
		end
		function s.join()
			return { profile = { CanSave = true, Data = { Wallet = 0, Farm = 1, Weapons = { Soco = 1 }, Tutorial = Config.Tutorial.Steps + 1 } } }
		end
		s.sys.Turn()
		s.run()
		return s
	end
	local function list(code)
		local out = {}
		for i = 1, #code do
			out[i] = tonumber(string.sub(code, i, i))
		end
		return out
	end
	local key = Rules.Key(MONDAY)
	local sky = world()
	local one = daily(sky)
	t.eq(sky.data[key].Code .. " " .. table.concat(one.told, ","), "3471 20815=3471", "a senha gravada é a da conta, e o recado do Discord fica sabendo")
	-- a rede caiu na virada: cada servidor chega sozinho na mesma senha, e o placar do mundo não perde ninguém
	sky = world()
	sky.down = true
	local x, y = daily(sky), daily(sky)
	local ana, bia = x.join(), y.join()
	t.check(x.sys.Try(ana, MONDAY, list("3471")).Result.Won and y.sys.Try(bia, MONDAY, list("3471")).Result.Won, "sem DataStore, os dois servidores têm a mesma senha")
	t.eq(#x.told, 0, "sem rede não há recado")
	t.eq(x.sys.State(ana).World, nil, "nem a linha do mundo")
	sky.down = false
	x.sys.Flush()
	y.sys.Flush()
	t.eq(sky.data[key].Code .. " " .. sky.data[key].Opened, "3471 2", "a rede voltou: a senha é a mesma, e os dois que abriram contam")
	t.eq(table.concat(x.told, ",") .. " " .. x.sys.State(ana).World, "20815=3471 1", "e aí o recado sai")
	-- a rede só volta quando o servidor está fechando: quem abriu nele também conta
	sky = world()
	sky.down = true
	x = daily(sky)
	x.sys.Try(x.join(), MONDAY, list("3471"))
	sky.down = false
	x.sys.Close()
	t.eq(sky.data[key].Code .. " " .. sky.data[key].Opened, "3471 1", "o servidor que fecha entrega a conta dele")
	-- o dia em que esta versão entra no ar (a véspera do From): a senha sorteada pela versão de antes já está lá, e continua valendo até a meia-noite
	local eve = Rules.Key(MONDAY - 1)
	sky = world()
	sky.data[eve] = { Code = "8125", Opened = 9 }
	one = daily(sky, MIDNIGHT - 2 * HOUR)
	local caio = one.join()
	t.check(one.sys.Try(caio, MONDAY - 1, list("8125")).Result.Won, "no dia da troca vale a que já estava no mundo")
	t.eq(one.told[1] .. " " .. sky.data[eve].Code, "20814=8125 8125", "e é ela que vai no recado")
	one.now = MIDNIGHT + 1
	one.sys.Turn()
	one.run()
	t.eq(sky.data[key].Code .. " " .. one.told[2] .. " " .. sky.data[eve].Opened, "3471 20815=3471 10", "na virada, a conta da data")
	-- alguém gravou outra senha num dia da conta (uma conferência antiga, uma versão de antes): vale a da data, e o placar não se perde
	sky = world()
	sky.data[key] = { Code = "5182", Opened = 7 }
	one = daily(sky)
	caio = one.join()
	t.eq(sky.data[key].Code .. " " .. sky.data[key].Opened .. " " .. one.told[1], "3471 7 20815=3471", "a senha errada é consertada, com o placar")
	t.check(not one.sys.Try(caio, MONDAY, list("5182")).Result.Won and one.sys.Try(caio, MONDAY, list("3471")).Result.Won, "e quem abre o porco é a da data")
	sky.data[key].Code = "5182" -- de novo, no meio do dia
	one.sys.Flush()
	t.eq(sky.data[key].Code .. " " .. sky.data[key].Opened, "3471 8", "quem soma no placar também conserta")
	-- caiu, alguém tentou com a da conta, e lá estava outra: ninguém troca de senha no meio do jogo
	sky = world()
	sky.down = true
	one = daily(sky)
	caio = one.join()
	one.sys.Try(caio, MONDAY, list("1234"))
	sky.down = false
	sky.data[key] = { Code = "8125", Opened = 9 }
	one.sys.Flush()
	t.check(one.sys.Try(caio, MONDAY, list("3471")).Result.Won, "quem já começou com uma senha termina com ela")
	one.sys.Flush()
	t.eq(sky.data[key].Code .. " " .. sky.data[key].Opened, "3471 10", "e conta no mundo")
	Daily.Warn = quiet

	---------------------------------------------------------------------
	-- quem liga o quê
	---------------------------------------------------------------------
	local main = t.readFile("avenida/src/ServerScriptService/Main.server.luau")
	local at, after = string.find(main, 'table.insert(SYSTEMS, "DiscordInfo")', 1, true), string.find(main, 'table.insert(SYSTEMS, "DailyCode")', 1, true)
	t.check(at ~= nil and after ~= nil and at < after, "o recado liga antes da senha, que avisa a ele")
	local live = t.readFile("avenida/src/ServerScriptService/Game/DiscordInfo.luau")
	t.check(string.find(live, "Registry.DailyCode.StoreSuffix", 1, true) ~= nil, "nas conferências, o mesmo DataStore de mentira da senha")
	t.check(string.find(live, "UserId", 1, true) == nil and string.find(live, "GetPlayers", 1, true) == nil, "nada de jogador nenhum no recado")
end
