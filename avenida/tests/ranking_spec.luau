-- Ranking dos mais ricos: as regras puras (semana de Brasília, ganho, valor curto, quem fica de fora, quem entrou)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/RankingRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Ranking

	-- números do plano (os nomes dos DataStores nunca mudam depois de publicar)
	t.eq(C.NowStore, "RicosAgora_v1", "store do dinheiro de agora")
	t.eq(C.ThievesPrefix, "LadroesSemana_v1_", "store dos roubos da semana")
	t.eq(C.TimeStore, "TempoDeJogo_v1", "store do tempo de jogo")
	t.eq(C.LiveEvery, 5, "o que se sabe de quem está aqui vai para os painéis a cada")
	t.eq(C.Top, 10, "Top 10")
	t.eq(C.UtcOffset, -3, "horário de Brasília")
	t.eq(C.StatName, "$", "nome na lista do canto: o mesmo para todos, em qualquer idioma")
	t.eq(type(C.Exclude), "table", "lista de fora")
	t.eq(Config.Analytics.TopNow, "top10_geral", "evento do Top 10")
	t.eq(Config.Analytics.TopWeek, "top10_semana", "evento do Top 10 da semana")
	t.eq(Config.Analytics.TopTime, "top10_tempo", "evento do Top 10 de tempo de jogo")

	-- WeekKey: a semana vira na segunda 00:00 de Brasília (03:00 UTC)
	local MONDAY = 1797811200 -- 2026-12-21 00:00 UTC (segunda)
	t.eq(R.WeekKey(MONDAY + 2 * 3600 + 59 * 60, -3), "2026-51", "segunda 02:59 UTC ainda é a semana anterior")
	t.eq(R.WeekKey(MONDAY + 3 * 3600, -3), "2026-52", "segunda 03:00 UTC é a semana nova")
	t.eq(R.WeekKey(MONDAY, 0), "2026-52", "sem fuso, vira à meia-noite UTC")
	t.eq(R.WeekKey(1798675200 + 12 * 3600, -3), "2026-53", "31/12/2026")
	t.eq(R.WeekKey(1798761600 + 12 * 3600, -3), "2026-53", "1/1/2027 é a mesma semana de 31/12/2026")
	t.eq(R.WeekKey(1798761600 + 3 * 86400 + 3 * 3600, -3), "2027-01", "segunda 4/1/2027 é a semana 1")
	t.eq(R.WeekKey(1735603200 + 12 * 3600, -3), "2025-01", "31/12/2024 já é a semana 1 de 2025 (ISO)")
	t.eq(R.WeekKey(1767225600 + 12 * 3600, -3), "2026-01", "1/1/2026")

	-- AddEarned
	local week = { Key = "2026-51", Earned = 0 }
	R.AddEarned(week, 100, "2026-51")
	R.AddEarned(week, 50.9, "2026-51")
	t.eq(week.Earned, 150, "soma, sem centavos")
	R.AddEarned(week, 0, "2026-51")
	R.AddEarned(week, -40, "2026-51")
	R.AddEarned(week, 0 / 0, "2026-51")
	R.AddEarned(week, math.huge, "2026-51")
	t.eq(week.Earned, 150, "0, negativo, NaN e infinito não mexem")
	R.AddEarned(week, 30, "2026-52")
	t.eq(week.Key, "2026-52", "virada da semana: a chave troca")
	t.eq(week.Earned, 30, "virada da semana: zera e conta só o ganho novo")
	R.AddEarned(week, 0, "2026-53")
	t.eq(week.Key .. ":" .. week.Earned, "2026-53:0", "virada da semana sem ganho: zera do mesmo jeito")
	local broken = { Key = "2026-52", Earned = "muito" } :: any
	R.AddEarned(broken, 5, "2026-52")
	t.eq(broken.Earned, 5, "ganho estragado no save vira número")

	-- Short: vírgula decimal, uma casa, sem arredondar para cima
	for n, text in {
		[0] = "$0", [950] = "$950", [999.9] = "$999", [1000] = "$1K", [12500] = "$12,5K", [999999] = "$999,9K", [1200000] = "$1,2M",
		[3450000000] = "$3,4B", [2000000] = "$2M", [7.5e12] = "$7,5T", [3.4e19] = "$34Qi", [8.8e16] = "$88Qa", [1.25e21] = "$1,2Sx", [1e24] = "$1Sp",
	} do
		t.eq(R.Short(n), text, "Short " .. n)
	end
	t.eq(R.Short(-5), "$0", "negativo vira 0")
	t.eq(R.Short(0 / 0), "$0", "NaN vira 0")

	-- Clean
	local rows = {}
	for i = 1, 14 do
		rows[i] = { Id = i, Value = i * 100 }
	end
	rows[15] = { Id = 77, Value = 1e9 } -- a conta de teste do dono, a mais rica
	rows[16] = { Id = 50, Value = 1400 } -- empata com a 14
	local top = R.Clean(rows, { 77 }, 10)
	t.eq(#top, 10, "corta em 10")
	for _, row in top do
		t.check(row.Id ~= 77, "fica de fora: a conta de teste não aparece")
	end
	t.eq(top[1].Id, 14, "empate: o menor Id vem primeiro")
	t.eq(top[2].Id, 50, "empate: o maior Id vem depois")
	t.eq(top[10].Id, 6, "o décimo")
	t.eq(#rows, 16, "não mexe na lista de entrada")
	t.eq(#R.Clean({}, {}, 10), 0, "lista vazia")

	-- Entered
	t.eq(#R.Entered(nil, { 1, 2 }), 0, "primeira leitura: ninguém entrou")
	local entered = R.Entered({ 1, 2 }, { 3, 1, 4 })
	t.eq(table.concat(entered, ","), "3,4", "só quem não estava")
	t.eq(#R.Entered({ 1, 2 }, { 2, 1 }), 0, "trocar de posição não é entrar")
	t.eq(#R.Entered({}, { 9 }), 1, "a lista estava vazia: entrou")

	-- a semana virou: o ganho e os roubos zeram juntos, venha um ou outro primeiro
	local both = { Key = "2026-51", Earned = 900, Heists = 7 }
	t.eq(R.Heists(both, "2026-51"), 7, "roubos da semana")
	t.eq(R.Heists(both, "2026-52"), 0, "roubos de outra semana não valem")
	R.AddHeist(both, "2026-51")
	t.eq(both.Heists .. ":" .. both.Earned, "8:900", "mais um roubo não mexe no ganho")
	R.AddHeist(both, "2026-52")
	t.eq(both.Key .. ":" .. both.Heists .. ":" .. both.Earned, "2026-52:1:0", "semana nova: começa do um, e o ganho zera")
	R.AddEarned(both, 50, "2026-53")
	t.eq(both.Heists, 0, "o ganho também zera os roubos")
	local save = { Key = "2026-52", Earned = 10 } :: any -- um save de antes deste campo
	R.AddHeist(save, "2026-52")
	t.eq(save.Heists, 1, "save sem o campo: começa do um")
	save.Heists = "muitos"
	t.eq(R.Heists(save, "2026-52"), 0, "campo estragado vale zero")
	t.eq(R.Heists(nil, "2026-52"), 0, "sem a semana no save vale zero")

	-- Merge: o que foi lido e o que o servidor já sabe
	local read = { { Id = 1, Value = 900 }, { Id = 2, Value = 800 }, { Id = 3, Value = 700 } }
	local merged = R.Merge(read, { [3] = 850, [9] = 5000, [2] = 100, [8] = 0 }, {}, 10)
	local names = {}
	for i, row in merged do
		names[i] = row.Id .. "=" .. row.Value
	end
	t.eq(table.concat(names, " "), "9=5000 1=900 3=850 2=100", "quem passou sobe, quem gastou desce, quem é novo entra, zerado não entra")
	t.eq(#R.Merge(read, { [1] = 0 }, {}, 10), 2, "quem ficou sem nada sai")
	t.eq(R.Merge(read, { [9] = 5000 }, { 9 }, 10)[1].Id, 1, "conta de fora não entra nem ao vivo")
	t.eq(#R.Merge(read, { [9] = 5000 }, {}, 2), 2, "corta no Top")
	t.eq(read[1].Value, 900, "não mexe na lista lida")

	-- os tempos
	for seconds, text in { [0] = "0min", [59] = "0min", [60] = "1min", [3599] = "59min", [3600] = "1h 00min", [11100] = "3h 05min", [3599940] = "999h 59min", [4334400] = "1.204h", [3600000] = "1.000h" } do
		t.eq(R.Played(seconds), text, "Played " .. seconds)
	end
	t.eq(R.Played(0 / 0), "0min", "tempo estranho vale zero")
	for seconds, text in { [1] = "1min", [540] = "9min", [3600] = "1h 0min", [15100] = "4h 12min", [86400] = "1d 0h", [273600] = "3d 4h", [-5] = "1min" } do
		t.eq(R.Left(seconds), text, "Left " .. seconds)
	end

	-- Chase: quanto falta
	local place, gap = R.Chase(read, 2, 800, 3)
	t.eq(place .. ":" .. gap, "2:100", "está na lista: o lugar e quanto falta para o de cima")
	place, gap = R.Chase(read, 1, 900, 3)
	t.eq(place .. ":" .. gap, "1:0", "o primeiro não persegue ninguém")
	place, gap = R.Chase(read, 9, 550, 3)
	t.eq(tostring(place) .. ":" .. gap, "nil:150", "fora da lista: quanto falta para o último dela")
	place, gap = R.Chase(read, 9, 0, 10)
	t.eq(tostring(place) .. ":" .. gap, "nil:1", "lista com lugar sobrando: falta um")
	place, gap = R.Chase({ { Id = 1, Value = 5 }, { Id = 2, Value = 5 } }, 2, 5, 10)
	t.eq(place .. ":" .. gap, "2:1", "empatado: falta um")

	-- a conta dos limites do Roblox (GetSortedAsync por minuto): por servidor 5 + 2 x jogadores; no jogo inteiro 300 + 2 x jogadores. Somando os
	-- três placares daqui e o das quadrilhas (e, nas primeiras horas da semana, o da campeã da semana passada)
	for players = 1, 7 do
		local mine = 3 * 60 / R.ReadEvery(players, C)
		local gangs = 2 * 60 / Config.Gang.ReadEvery
		t.check(mine + gangs <= 0.6 * (5 + 2 * players), "leituras por minuto com " .. players .. ": " .. mine + gangs)
		t.check(mine + gangs / 2 <= 2 * players + 1, "e no jogo inteiro, com muitos servidores iguais, com " .. players)
		-- as gravações (SetAsync num OrderedDataStore): 30 + 5 x jogadores por servidor; 300 + 20 x jogadores no jogo inteiro
		local writes = (3 * 60 / C.WriteEvery + 60 / Config.Gang.WriteEvery) * players
		t.check(writes <= 0.6 * (30 + 5 * players) and writes <= 20 * players, "gravações por minuto com " .. players .. ": " .. writes)
	end

	-- números que não cabem no placar do Roblox: guardados comprimidos, na mesma ordem, e o que já estava lá continua valendo
	for _, n in { 0, 1, 950, 1246875, 8.6e6, 1e12, 999999999999999, 1e15 } do
		t.check(R.Pack(n) == n and R.Unpack(n) == n, "até um quatrilhão é o próprio número: " .. n)
	end
	local last = R.Pack(1e15)
	for e = 15, 40 do
		for _, k in { 1.0001, 2, 5, 9.999 } do
			local v = R.Pack(k * 10 ^ e)
			t.check(v > last and v < 9.2e18 and v % 1 == 0, "inteiro, maior que o anterior e dentro do que cabe: " .. k .. "e" .. e)
			t.check(math.abs(R.Unpack(v) / (k * 10 ^ e) - 1) < 1e-9, "e volta igual: " .. k .. "e" .. e)
			last = v
		end
	end
	t.check(R.Pack(0 / 0) == 0 and R.Pack(-5) == 0 and R.Pack(math.huge) == 0, "número estranho vale zero")
end
