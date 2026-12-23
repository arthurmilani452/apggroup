-- Ranking dos mais ricos: as regras puras (semana de Brasília, ganho, valor curto, quem fica de fora, quem entrou)
return function(t)
	local R = t.require("ReplicatedStorage/Shared/RankingRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Ranking

	-- números do plano (os nomes dos DataStores nunca mudam depois de publicar)
	t.eq(C.NowStore, "RicosAgora_v1", "store do dinheiro de agora")
	t.eq(C.WeekPrefix, "RicosSemana_v1_", "store da semana")
	t.eq(C.WriteEvery, 120, "gravar a cada")
	t.eq(C.ReadEvery, 180, "ler a cada")
	t.eq(C.Top, 10, "Top 10")
	t.eq(C.UtcOffset, -3, "horário de Brasília")
	t.eq(C.StatName, "Dinheiro", "nome na lista do canto")
	t.eq(type(C.Exclude), "table", "lista de fora")
	t.eq(Config.Analytics.TopNow, "top10_geral", "evento do Top 10")
	t.eq(Config.Analytics.TopWeek, "top10_semana", "evento do Top 10 da semana")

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
		[3450000000] = "$3,4B", [2000000] = "$2M", [7.5e12] = "$7500B",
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

	-- a lista de jogadores do Roblox (canto de cima à direita) não cobre o HUD: onde ela começa aberta, os contadores saem de lá
	t.eq(R.ListShown(false, 1280, 720), true, "computador")
	t.eq(R.ListShown(false, 800, 450), true, "janela pequena no computador")
	t.eq(R.ListShown(true, 1375, 1032), true, "tablet")
	t.eq(R.ListShown(true, 844, 390), false, "celular deitado")
	t.eq(R.ListShown(true, 390, 844), false, "celular em pé")
	local L, S = Config.UI.Hud, Config.UI.Scale
	for _, view in { { 1280, 720 }, { 1920, 1080 }, { 1366, 768 }, { 1024, 768 }, { 800, 450 } } do
		local scale = math.clamp(math.min(view[1] / S.RefW, view[2] / S.RefH), S.Min, S.Max)
		-- em tela alta os três desenhos grandes ficam em pé; na baixa, deitados; embaixo vêm os pequenos e uma fileira de fichas
		local left = L.Top + (if view[2] >= L.TallView then 3 * L.Step else L.Step) + L.Small + L.Gap
		local bottom = Config.UI.TopInset + L.Margin + (left + L.CounterH) * scale
		t.check(bottom <= view[2] * 0.87, ("%dx%d: a coluna da esquerda cabe na tela (%d)"):format(view[1], view[2], bottom))
	end
end
