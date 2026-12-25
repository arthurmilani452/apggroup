-- Praça do mês: o calendário (que tema vale em cada data), o presente do dia, o prêmio do 3º dia, o Config, os textos e o servidor com um
-- mundo falso (o irmão do natal_spec)
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local Natal = t.require("ReplicatedStorage/Shared/NatalRules")
	local Rules = t.require("ReplicatedStorage/Shared/PlazaMonthRules")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local StoreRules = t.require("ReplicatedStorage/Shared/StoreRules")
	local AmbienceRules = t.require("ReplicatedStorage/Shared/AmbienceRules")
	local C, N = Config.PlazaMonth, Config.Natal
	local HOUR, DAY = 3600, 86400

	---------------------------------------------------------------------
	-- a data: dia, mês e ano no horário de Brasília viram segundos Unix
	---------------------------------------------------------------------
	local function at(y, m, d, hour, minute, second)
		return Rules.Stamp(C, { y, m, d }) + (hour or 0) * HOUR + (minute or 0) * 60 + (second or 0)
	end
	for _, row in { -- contas feitas fora do jogo (Python)
		{ 1970, 1, 1, 10800 }, { 2000, 2, 29, 951793200 }, { 2026, 12, 31, 1798686000 }, { 2027, 1, 1, 1798772400 }, { 2027, 2, 9, 1802142000 },
		{ 2027, 3, 1, 1803870000 }, { 2028, 2, 28, 1835319600 }, { 2028, 2, 29, 1835406000 }, { 2028, 3, 1, 1835492400 }, { 2100, 3, 1, 4107553200 },
	} do
		t.eq(at(row[1], row[2], row[3]), row[4], ("%d/%d/%d 0h de Brasília"):format(row[3], row[2], row[1]))
	end
	t.eq(at(2027, 1, 7), N.Until, "o mesmo fuso do Natal: ele acaba em 7/1/2027 0h")
	-- de 2026 a 2041, um dia por vez: nenhum se perde nem se repete (fim de mês, de ano e fevereiro de 29)
	local LONG = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 }
	local want, wrong = at(2026, 1, 1), 0
	for y = 2026, 2041 do
		for m = 1, 12 do
			for d = 1, if m == 2 and y % 4 == 0 then 29 else LONG[m] do
				wrong += if at(y, m, d) ~= want then 1 else 0
				want += DAY
			end
		end
	end
	t.eq(wrong, 0, "dezesseis anos de dias seguidos")
	t.eq(Rules.Stamp(C, { 2027, 2, 29 }), nil, "2027 não tem 29 de fevereiro")
	t.check(Rules.Stamp(C, { 2028, 2, 29 }) ~= nil and Rules.Stamp(C, { 2100, 2, 29 }) == nil and Rules.Stamp(C, { 2000, 2, 29 }) ~= nil, "2028 e 2000 têm; 2100, não")
	t.check(Rules.Stamp(C, { 2027, 13, 1 }) == nil and Rules.Stamp(C, { 2027, 4, 31 }) == nil and Rules.Stamp(C, { 2027, 0, 1 }) == nil and Rules.Stamp(C, { 2027, 1, 0 }) == nil, "mês e dia que não existem")
	t.check(Rules.Stamp(C, nil) == nil and Rules.Stamp(C, { 2027, 2 }) == nil and Rules.Stamp(C, { 2027, 2, 1.5 }) == nil, "data torta")

	---------------------------------------------------------------------
	-- que tema vale agora
	---------------------------------------------------------------------
	local function id(now, cfg, natal)
		local theme = Rules.Theme(cfg or C, natal or N, now)
		return if theme then theme.Id else "nenhum"
	end
	t.eq(C.Test, nil, "Test nunca vai ligado")
	local carnaval = C.Themes[1]
	t.eq(carnaval.Id, "Carnaval2027", "começa no Carnaval")
	t.eq(id(at(2027, 2, 8, 23, 59, 59)), "nenhum", "um segundo antes, o chafariz")
	t.eq(id(at(2027, 2, 9)), "Carnaval2027", "9 de fevereiro, 0h de Brasília")
	t.eq(id(at(2027, 2, 9) - 3 * HOUR), "nenhum", "0h de Greenwich do dia 9 ainda é dia 8 aqui")
	t.eq(id(at(2027, 2, 28, 23, 59, 59)), "Carnaval2027", "28 de fevereiro inteiro")
	t.eq(id(at(2027, 3, 1)), "nenhum", "1º de março: saiu inteiro")
	t.eq(id(at(2027, 1, 20)), "nenhum", "entre o Natal e o Carnaval, a praça de sempre")
	t.eq(id(N.From) .. id(N.Until - 1), "nenhumnenhum", "no Natal, nunca")
	t.eq(id(0) .. id(1e12), "nenhumnenhum", "antes e depois de tudo")
	t.check(Rules.Theme(nil, N, 0) == nil and Rules.Theme({ UtcOffset = -3, Themes = {} }, N, at(2027, 2, 10)) == nil, "sem calendário")

	-- um calendário de mentira cheio de viradas: mês com mês, ano com ano, fevereiro de 29, um de um dia só e um em cima do Natal
	local function theme(name, from, to, over)
		local row = { Id = name, From = from, To = to, Stage = "Palco", Gifts = { { Money = 1 } }, Prize = "Premio" .. name }
		for k, v in over or {} do
			row[k] = v
		end
		return row
	end
	local year = table.clone(C)
	year.Themes = {
		theme("Jan", { 2028, 1, 7 }, { 2028, 1, 31 }), theme("Fev", { 2028, 2, 1 }, { 2028, 2, 29 }), theme("Mar", { 2028, 3, 1 }, { 2028, 3, 31 }),
		theme("UmDia", { 2028, 4, 1 }, { 2028, 4, 1 }), theme("Virada", { 2028, 12, 30 }, { 2029, 1, 2 }),
	}
	t.eq(id(at(2028, 1, 31, 23, 59, 59), year) .. ">" .. id(at(2028, 2, 1), year), "Jan>Fev", "a virada do mês")
	t.eq(id(at(2028, 2, 29, 23, 59, 59), year) .. ">" .. id(at(2028, 3, 1), year), "Fev>Mar", "29 de fevereiro é do tema dele")
	t.eq(id(at(2028, 3, 31, 23, 59, 59), year) .. ">" .. id(at(2028, 4, 1), year) .. ">" .. id(at(2028, 4, 2), year), "Mar>UmDia>nenhum", "um dia só")
	t.eq(id(at(2028, 12, 31, 23, 59, 59), year) .. ">" .. id(at(2029, 1, 1), year), "Virada>Virada", "a virada do ano")
	-- de hora em hora, o ano inteiro: em cada hora vale no máximo um, o da data
	local twice = 0
	for hour = 0, 400 * 24 do
		local now, on = at(2028, 1, 1) + hour * HOUR, 0
		for _, row in year.Themes do
			on += if now >= Rules.Stamp(C, row.From) and now < Rules.Stamp(C, row.To) + DAY then 1 else 0
		end
		twice += if on > 1 or (on == 1) ~= (id(now, year) ~= "nenhum") then 1 else 0
	end
	t.eq(twice, 0, "nunca dois ao mesmo tempo")
	local over = table.clone(C)
	over.Themes = { theme("Invasor", { 2026, 12, 1 }, { 2027, 1, 31 }) }
	t.eq(id(N.From - 1, over) .. ">" .. id(N.From, over) .. ">" .. id(N.Until - 1, over) .. ">" .. id(N.Until, over), "Invasor>nenhum>nenhum>Invasor", "em cima do Natal, o Natal ganha")
	over.Themes = { theme("Rascunho", { 2027, 5, 1 }, { 2027, 5, 31 }, { Stage = false }) }
	t.eq(id(at(2027, 5, 10), over), "nenhum", "sem modelo é rascunho: não aparece")

	-- Test: um tema pelo nome, fora da data; no Natal nem assim
	local test = table.clone(C)
	test.Test = "Carnaval2027"
	t.eq(id(at(2030, 6, 1), test) .. id(at(2027, 2, 10), test), "Carnaval2027Carnaval2027", "Test liga fora da data")
	t.eq(id(N.From, test), "nenhum", "no Natal, nem com o Test")
	test.Test = "NaoExiste"
	t.eq(id(at(2027, 2, 10), test), "nenhum", "Test com um nome errado não mostra outro tema")

	-- tem tema agora ou mais para a frente? (senão o servidor nem liga a praça do mês)
	t.eq(tostring(Rules.Ahead(C, 0)) .. tostring(Rules.Ahead(C, at(2027, 2, 28, 23))) .. tostring(Rules.Ahead(C, at(2030, 1, 1))), "truetruefalse", "até o último dia do último tema")
	t.eq(tostring(Rules.Ahead(test, at(2030, 1, 1))) .. tostring(Rules.Ahead(over, 0)), "truefalse", "com o Test, sempre; só com rascunho, nunca")

	-- os modelos que o servidor nem carrega: fora da época, nada da praça do mês ocupa o mapa nem a memória do celular
	local ALL = "GiganteLadrao GigantePolicial MascaraPenas Serpentina TrioEletrico"
	local pieces = { Penas = { Head = "MascaraPenas" }, Vovo = { Head = "VovoCabelo" } }
	local function asleep(now, cfg)
		local list = {}
		for name in Rules.Asleep(cfg or C, N, pieces, now) do
			table.insert(list, name)
		end
		table.sort(list)
		return table.concat(list, " ")
	end
	t.eq(asleep(at(2027, 1, 20)), ALL, "entre o Natal e o Carnaval: tudo de fora, a máscara também (ninguém tem ainda)")
	t.eq(asleep(N.From + 60), ALL, "no Natal também")
	t.eq(asleep(at(2027, 2, 8, 23, 59, 59)), ALL, "até um segundo antes")
	t.eq(asleep(at(2027, 2, 9)), "", "do primeiro ao último segundo, tudo dentro")
	t.eq(asleep(at(2027, 2, 28, 23, 59, 59)), "", "o último segundo")
	t.eq(asleep(at(2027, 3, 1)), "GiganteLadrao GigantePolicial Serpentina TrioEletrico", "depois sai tudo; só fica a máscara, que é de quem ganhou")
	t.eq(asleep(at(2030, 1, 1)), "GiganteLadrao GigantePolicial Serpentina TrioEletrico", "e em qualquer ano depois")
	-- com o Config que vai para o ar, a praça fica como é (a árvore até 6 de janeiro, depois o chafariz) em toda hora até a véspera do Carnaval
	local early = nil
	for now = N.From, at(2027, 2, 8, 23), HOUR do
		if Rules.Theme(C, N, now) or Rules.CanClaim(C, N, nil, now) or asleep(now) ~= ALL then
			early = early or now
		end
	end
	t.eq(tostring(C.Test) .. " " .. tostring(early), "nil nil", "nem tema, nem presente, nem modelo da praça do mês antes de 9 de fevereiro")
	t.eq(Rules.Theme(C, N, at(2027, 2, 9)).Id, "Carnaval2027", "e à meia-noite do dia 9 ele acorda")
	local forced = table.clone(C)
	forced.Test = "Carnaval2027"
	t.eq(asleep(at(2027, 1, 20), forced), "", "com o Test, tudo dentro")
	t.eq(asleep(N.From + 60, forced), "GiganteLadrao GigantePolicial Serpentina TrioEletrico", "no Natal o Test não monta a praça")
	local two = table.clone(C)
	two.Themes = {
		theme("A", { 2027, 5, 1 }, { 2027, 5, 9 }, { Stage = "PalcoA", Scene = { { "Fita", 0, 0, 0 }, { "BonecoA", 0, 0, 0 } }, Prize = "Penas" }),
		theme("B", { 2027, 6, 1 }, { 2027, 6, 9 }, { Stage = "PalcoB", Scene = { { "Fita", 0, 0, 0 } }, Prize = "Nada" }),
		theme("Rascunho", { 2027, 7, 1 }, { 2027, 7, 9 }, { Stage = false }),
	}
	t.eq(asleep(at(2027, 5, 2), two), "PalcoB", "a peça que dois temas usam fica se um deles vale")
	t.eq(asleep(at(2027, 6, 2), two), "BonecoA PalcoA", "o tema velho sai quando o novo entra")
	t.eq(asleep(at(2027, 5, 20), two), "BonecoA Fita PalcoA PalcoB", "no meio dos dois, nenhum")
	two.Themes = { theme("A", { 2027, 5, 1 }, { 2027, 5, 9 }, { Prize = "Penas" }), theme("B", { 2028, 5, 1 }, { 2028, 5, 9 }, { Prize = "Penas" }) }
	t.eq(asleep(at(2027, 8, 1), two), "Palco", "o mesmo prêmio em dois anos: acordou no primeiro, não dorme mais")
	local models = t.readFile("avenida/src/ServerScriptService/Game/Models.luau")
	t.check(string.find(models, "PlazaMonthRules.Asleep(Config.PlazaMonth, Config.Natal, Costume.Pieces, os.time())", 1, true) ~= nil
		and string.find(models, "if not asleep[name] then", 1, true) ~= nil, "o Models não carrega o que dorme")

	-- o calendário de verdade não tem erro, e o Check acha os de um errado
	local function wrongs(cfg, natal)
		return table.concat(Rules.Check(cfg, natal or N), " | ")
	end
	t.eq(wrongs(C), "", "o calendário publicado")
	t.eq(wrongs(year), "UmDia: dura menos que os 3 dias do prêmio", "o de mentira só peca no de um dia")
	local function bad(rows)
		local cfg = table.clone(C)
		cfg.Themes = rows
		return wrongs(cfg)
	end
	t.eq(bad({ theme("A", { 2027, 5, 1 }, { 2027, 5, 20 }), theme("B", { 2027, 5, 20 }, { 2027, 5, 30 }) }), "B: começa antes de o A acabar", "dois no mesmo dia")
	t.eq(bad({ theme("B", { 2027, 6, 1 }, { 2027, 6, 20 }), theme("A", { 2027, 5, 1 }, { 2027, 5, 20 }) }), "A: começa antes de o B acabar", "fora de ordem")
	t.eq(bad({ theme("A", { 2027, 2, 9 }, { 2027, 2, 29 }) }), "A: data que não existe", "29/2/2027")
	t.eq(bad({ theme("A", { 2027, 5, 20 }, { 2027, 5, 10 }) }), "A: acaba antes de começar", "ao contrário")
	t.eq(bad({ theme("A", { 2027, 1, 6 }, { 2027, 1, 20 }) }), "A: cai em cima do Natal", "o último dia do Natal é 6 de janeiro")
	t.eq(bad({ theme("A", { 2027, 1, 7 }, { 2027, 1, 20 }) }), "", "no dia 7 pode")
	t.eq(bad({ theme("A", { 2027, 5, 1 }, { 2027, 5, 9 }), theme("A", { 2027, 6, 1 }, { 2027, 6, 9 }) }), "A: nome repetido", "o mesmo nome continuaria a conta dos dias")

	---------------------------------------------------------------------
	-- pode pegar?
	---------------------------------------------------------------------
	local ten = at(2027, 2, 10, 10)
	local today = Rules.Day(C, ten)
	local function can(state, now)
		local ok, why = Rules.CanClaim(C, N, state, now)
		return tostring(ok) .. ":" .. tostring(why)
	end
	t.eq(can({ Theme = "", Day = 0, Count = 0 }, ten), "true:nil", "nunca pegou")
	t.eq(can({ Theme = "Carnaval2027", Day = today, Count = 1 }, at(2027, 2, 10, 23, 59, 59)), "false:PLAZA_TODAY", "já pegou hoje")
	t.eq(can({ Theme = "Carnaval2027", Day = today, Count = 1 }, at(2027, 2, 11)), "true:nil", "na virada de Brasília, de novo")
	t.eq(can({ Theme = "Carnaval2027", Day = today, Count = 1 }, at(2027, 2, 10, 21)), "false:PLAZA_TODAY", "21h (0h de Greenwich) não vira o dia")
	t.eq(can({ Theme = "Carnaval2027", Day = today, Count = 1 }, at(2027, 2, 9, 12)), "false:PLAZA_TODAY", "relógio para trás não paga")
	t.eq(can({ Theme = "Outro", Day = today, Count = 1 }, ten), "false:PLAZA_TODAY", "um presente por dia, mesmo trocando de tema")
	t.eq(can({ Day = 0 }, at(2027, 3, 1)), "false:PLAZA_OVER", "acabou")
	t.eq(can({ Day = 0 }, at(2027, 2, 8, 23)), "false:PLAZA_OVER", "ainda não começou")
	t.eq(can(nil, ten) .. can({ Day = 0 / 0, Count = "x", Theme = 7 }, ten), "true:niltrue:nil", "save sem o campo ou estragado conta como nunca")

	---------------------------------------------------------------------
	-- o presente e o prêmio do 3º dia
	---------------------------------------------------------------------
	local income = Formulas.FarmIncome(1)
	local function look(g)
		return if g then ("%d/%d|%d|%d|%d|%s"):format(g.Number, g.Of, g.Money, g.Smoke, g.Banana, tostring(g.Prize)) else "nil"
	end
	t.eq(C.FarmSeconds, N.FarmSeconds, "dinheiro pequeno, pela regra do Natal")
	t.eq(look(Rules.Gift(C, carnaval, 0, income, {})), "1/3|360|0|1|nil", "dia 1 de 3: 3 minutos da máquina e uma casca")
	t.eq(look(Rules.Gift(C, carnaval, 1, income, {})), "2/3|360|1|0|nil", "dia 2 de 3: uma fumaça")
	t.eq(look(Rules.Gift(C, carnaval, 2, income, {})), "3/3|360|0|1|Penas", "dia 3 de 3: e a máscara")
	t.eq(look(Rules.Gift(C, carnaval, 3, income, { Penas = true })), "4/3|360|1|0|nil", "depois, o presente segue")
	t.eq(look(Rules.Gift(C, carnaval, 2, income, { Penas = true })), "3/3|360|0|1|nil", "quem já tem não ganha outra")
	t.eq(look(Rules.Gift(C, carnaval, 5, income, {})), "6/3|360|1|0|Penas", "quem ficou sem ela por um erro ganha no próximo")
	t.eq(Rules.Gift(C, carnaval, 0, 0 / 0, {}).Money, 0, "renda estranha não vira dinheiro estranho")
	for _, row in C.Themes do
		t.check(#row.Gifts > 0, row.Id .. " dá alguma coisa")
		for _, g in row.Gifts do
			t.check((g.Smoke or 0) + (g.Banana or 0) == 1 and g.Money == 1, row.Id .. ": dinheiro e um item da fuga por dia")
		end
	end

	local function save(over_)
		local data = {
			Wallet = 100, Farm = 1, Tutorial = Config.Tutorial.Steps + 1, Escape = { Smoke = 0, Banana = 0, Skate = false },
			Natal = { Day = 5, Count = 6 }, Store = { Outfit = "" }, Plaza = { Theme = "", Day = 0, Count = 0, Own = {} },
		}
		for k, v in over_ or {} do
			data[k] = v
		end
		return data
	end
	local function apply(data, now)
		return look(Rules.Apply(C, N, Config, data, now, income))
	end
	local d = save()
	t.eq(apply(d, ten), "1/3|360|0|1|nil", "o que foi dado")
	t.eq(d.Wallet .. ":" .. d.Escape.Smoke .. ":" .. d.Escape.Banana .. ":" .. tostring(d.Escape.Skate), "460:0:1:false", "dinheiro e casca, e o skate como estava")
	t.eq(d.Plaza.Theme .. ":" .. d.Plaza.Day .. ":" .. d.Plaza.Count, "Carnaval2027:" .. today .. ":1", "marca o tema, o dia e a conta")
	t.eq(d.Natal.Day .. ":" .. d.Natal.Count, "5:6", "o Natal dele fica como estava")
	t.eq(apply(d, ten) .. apply(d, at(2027, 2, 9)), "nilnil", "o segundo pedido do dia não dá nada, nem com o relógio para trás")
	t.eq(d.Wallet .. ":" .. d.Escape.Banana .. ":" .. d.Plaza.Count, "460:1:1", "e não mexe no save")
	t.eq(apply(d, at(2027, 2, 15)), "2/3|360|1|0|nil", "faltou quatro dias: segue do segundo (dias diferentes, não seguidos)")
	t.eq(next(d.Plaza.Own), nil, "ainda sem a máscara")
	t.eq(apply(d, at(2027, 2, 16)), "3/3|360|0|1|Penas", "no terceiro, a máscara")
	t.eq(d.Plaza.Own.Penas, true, "é dele para sempre")
	t.eq(apply(d, at(2027, 2, 17)), "4/3|360|1|0|nil", "e o presente do dia continua")
	t.eq(apply(d, at(2027, 3, 1)), "nil", "acabou")

	-- no ano que vem: outro nome, a conta recomeça e a máscara fica
	local nextYear = table.clone(C)
	nextYear.Themes = { theme("Carnaval2028", { 2028, 2, 20 }, { 2028, 3, 5 }, { Gifts = carnaval.Gifts, Prize = "Penas" }) }
	t.eq(look(Rules.Apply(nextYear, N, Config, d, at(2028, 2, 29), income)), "1/3|360|0|1|nil", "tema novo: dia 1 de 3 outra vez")
	t.eq(d.Plaza.Theme .. d.Plaza.Count .. tostring(d.Plaza.Own.Penas), "Carnaval20281true", "o que ganhou fica")

	-- mochila cheia: a ferramenta que não cabe vira dinheiro pelo preço dela
	local E = Config.Escape
	d = save({ Escape = { Smoke = 0, Banana = E.Banana.Max, Skate = true } })
	t.eq(apply(d, ten), ("1/3|%d|0|0|nil"):format(360 + E.Banana.Price), "a casca virou dinheiro")
	t.eq(d.Wallet .. ":" .. d.Escape.Banana .. ":" .. tostring(d.Escape.Skate), (460 + E.Banana.Price) .. ":" .. E.Banana.Max .. ":true", "nunca passa do limite")
	-- save antigo ou estragado
	d = { Wallet = 5, Farm = 1 }
	t.eq(apply(d, ten), "1/3|360|0|1|nil", "save sem os campos")
	t.eq(d.Wallet .. ":" .. d.Escape.Banana .. ":" .. d.Plaza.Count, "365:1:1", "ganha do mesmo jeito")
	d = save({ Plaza = { Theme = "Carnaval2027", Day = 0, Count = 2, Own = "x" } })
	t.eq(apply(d, ten) .. tostring(d.Plaza.Own.Penas), "3/3|360|0|1|Penastrue", "lista de prêmios estragada recomeça vazia")

	---------------------------------------------------------------------
	-- o que a tela recebe
	---------------------------------------------------------------------
	local function items(list)
		local out = {}
		for _, i in list do
			table.insert(out, i.kind .. "=" .. i.amount)
		end
		return table.concat(out, " ")
	end
	t.eq(items(Rules.Items(Rules.Gift(C, carnaval, 0, income, {}))), "Money=360 Banana=1", "a lista do dia 1")
	t.eq(items(Rules.Items(Rules.Gift(C, carnaval, 2, income, {}))), "Money=360 Banana=1", "a máscara vai à parte")
	t.eq(Rules.NextAt(C, N, ten), at(2027, 2, 11), "o próximo é na meia-noite de Brasília")
	t.eq(Rules.NextAt(C, N, at(2027, 2, 28, 12)), nil, "no último dia não há amanhã")
	t.eq(Rules.NextAt(C, N, at(2027, 2, 27, 23)), at(2027, 2, 28), "na véspera há")
	t.eq(Rules.NextAt(year, N, at(2028, 1, 31, 12)), nil, "o de amanhã é de outro tema")
	local function state(s, now, cfg)
		local r = Rules.State(cfg or C, N, s, now)
		return if r then ("%s %d/%d %s %s %s"):format(r.Theme, r.Count, r.Of, tostring(r.Ready), tostring(r.Mine), tostring(r.Reach)) else "nil"
	end
	t.eq(state(nil, ten), "Carnaval2027 0/3 true false true", "presente esperando")
	t.eq(state({ Theme = "Carnaval2027", Day = today, Count = 1, Own = {} }, ten), "Carnaval2027 1/3 false false true", "já pegou hoje")
	t.eq(state({ Theme = "Carnaval2027", Day = today, Count = 3, Own = { Penas = true } }, ten), "Carnaval2027 3/3 false true true", "a máscara é dele")
	t.eq(state({ Theme = "Outro", Day = 0, Count = 2, Own = {} }, ten), "Carnaval2027 0/3 true false true", "a conta é só deste tema")
	t.eq(state(nil, at(2027, 3, 1)), "nil", "fora da época a tela não recebe nada")
	-- "dia 1 de 3" só promete a máscara se ainda dá tempo
	t.eq(state(nil, at(2027, 2, 26, 12)), "Carnaval2027 0/3 true false true", "26, 27 e 28: dá")
	t.eq(state(nil, at(2027, 2, 27)), "Carnaval2027 0/3 true false false", "faltam dois dias: não dá mais")
	t.eq(state({ Theme = "Carnaval2027", Day = today + 16, Count = 1, Own = {} }, at(2027, 2, 26, 12)), "Carnaval2027 1/3 false false true", "pegou no dia 26: ainda faltam o 27 e o 28")
	t.eq(state({ Theme = "Carnaval2027", Day = today + 17, Count = 1, Own = {} }, at(2027, 2, 27, 12)), "Carnaval2027 1/3 false false false", "começou no 27: não dá")
	t.eq(state({ Theme = "Carnaval2027", Day = 0, Count = 2, Own = {} }, at(2027, 2, 28, 23)), "Carnaval2027 2/3 true false true", "no último dia, o terceiro")

	-- o som da praça: sem a água do chafariz (só com o cenário no lugar dele)
	t.eq(AmbienceRules.Key(Config, 0, false, "Carnaval2027"), carnaval.PlazaSound, "com o tema")
	t.eq(AmbienceRules.Key(Config, 0, false, nil), Config.Ambience.Zones[0], "sem o tema, a água de sempre")
	t.eq(AmbienceRules.Key(Config, 0, false, "NaoExiste"), Config.Ambience.Zones[0], "tema que a tela não conhece")
	t.eq(AmbienceRules.Key(Config, 1, false, "Carnaval2027"), Config.Ambience.Zones[1], "só na praça")
	t.eq(AmbienceRules.Key(Config, 0, true, nil), N.PlazaSound, "o Natal como era")

	---------------------------------------------------------------------
	-- a banda no ritmo: quanto cada peça sai do lugar, pelas batidas da música
	---------------------------------------------------------------------
	local function moved(move, beats)
		return math.floor(Rules.Motion(move, beats) * 100 + 0.5) / 100
	end
	local sway = { Turn = 6, Beats = 4, Move = "Sway" }
	t.eq(moved(sway, 0) .. " " .. moved(sway, 1) .. " " .. moved(sway, 2) .. " " .. moved(sway, 3) .. " " .. moved(sway, 4), "0 6 0 -6 0", "Sway balança para os dois lados")
	local up = { Turn = 10, Beats = 1, Move = "Up" }
	t.eq(moved(up, 7) .. " " .. moved(up, 7.5) .. " " .. moved(up, 8), "0 10 0", "Up: desenhado já encostado, sai do lugar no meio e encosta no tempo")
	local down = { Turn = 50, Beats = 2, Move = "Down" }
	t.eq(moved(down, 0) .. " " .. moved(down, 1) .. " " .. moved(down, 2), "50 0 50", "Down: desenhado no alto, bate no tempo")
	local kick = { Slide = 0.2, Beats = 1, Move = "Kick" }
	t.eq(moved(kick, 3) .. " " .. moved(kick, 3.5) .. " " .. moved(kick, 3.99), "0.2 0.05 0", "Kick: o pulo do alto-falante, no tempo")
	t.eq(moved({ Turn = 6, Beats = 4, Move = "Sway", Phase = 0.25 }, 0), 6, "Phase adianta a volta")
	for _, row in C.Themes do
		t.check(row.Beat > 40 and row.Beat < 200, row.Id .. ": batidas por minuto")
		for label, move in row.Movers do
			t.check(({ Sway = true, Up = true, Down = true, Kick = true })[move.Move] == true, label .. ": um jeito de se mexer que existe")
			t.check((move.Turn == nil) ~= (move.Slide == nil), label .. ": gira ou desliza, um dos dois")
			local worst, seam = 0, 0
			for i = 0, 400 do
				worst = math.max(worst, math.abs(Rules.Motion(move, i / 50)))
				seam = math.max(seam, if move.Move == "Kick" then 0 else math.abs(Rules.Motion(move, i / 50 + 0.001) - Rules.Motion(move, i / 50)))
			end
			local most = math.abs(move.Turn or move.Slide)
			t.check(worst <= most + 1e-6 and worst > most * 0.9, label .. ": nunca passa do que o Config diz")
			t.check(seam < most * 0.05, label .. ": sem pulo no meio")
		end
		for _, hit in row.Hits do
			t.check(#hit == 6 or #hit == 7 and hit[7] == 1 and hit[4] == hit[6], row.Id .. ": colisão { x, y, z, sx, sy, sz[, 1 = cilindro em pé] }")
			t.check(hit[2] - hit[5] / 2 >= 0.99, row.Id .. ": em cima da base (o chão do palco continua liso)")
			t.check(math.sqrt((math.abs(hit[1]) + hit[4] / 2) ^ 2 + (math.abs(hit[3]) + hit[6] / 2) ^ 2) <= 11.05, row.Id .. ": dentro do lugar do chafariz")
		end
	end

	---------------------------------------------------------------------
	-- textos, modelos e a lista de enfeites
	---------------------------------------------------------------------
	local keys = { "PLAZA_PROMPT", "PLAZA_READY", "PLAZA_WAIT", "PLAZA_CALL", "PLAZA_DAY", "PLAZA_THANKS", "PLAZA_TOMORROW", "PLAZA_LAST", "PLAZA_TODAY", "PLAZA_OVER", "PLAZA_TUTORIAL", "PLAZA_PRIZE", "PLAZA_WEAR" }
	for _, row in C.Themes do
		table.insert(keys, row.Name)
		table.insert(keys, row.Giver)
		table.insert(keys, "STORE_" .. row.Prize)
		table.insert(keys, "STORE_" .. row.Prize .. "_WHAT")
		local prize = Config.Store.Items[row.Prize]
		t.check(prize ~= nil and prize.Kind == "Prize" and prize.Type == "Outfit", row.Id .. ": o prêmio é um enfeite de vestir")
		t.check(table.find(Config.Store.Groups.Outfits, row.Prize) ~= nil, row.Id .. ": e aparece com as fantasias de quem tem")
		t.check(type(Config.Models[row.Stage]) == "number", row.Stage .. " está no Config.Models (0 = não enviado)")
		t.check(#row.Scene <= 8, row.Id .. ": poucos enfeites (no máximo 8)")
		for _, piece in row.Scene do
			t.check(type(Config.Models[piece[1]]) == "number", piece[1] .. " está no Config.Models")
		end
	end
	for _, lang in { "pt", "en" } do
		for _, key in keys do
			t.check(type(Strings[lang][key]) == "string" and #Strings[lang][key] > 0, lang .. "." .. key)
		end
		t.check(string.find(Strings[lang].PLAZA_DAY, "{n}", 1, true) ~= nil and string.find(Strings[lang].PLAZA_DAY, "{of}", 1, true) ~= nil, lang .. ": dia {n} de {of}")
	end
	t.eq(type(Config.Analytics.PlazaGift), "string", "o painel sabe quem voltou")

	---------------------------------------------------------------------
	-- o servidor com um mundo falso
	---------------------------------------------------------------------
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Server = luau.load(t.readFile("avenida/src/ServerScriptService/Game/PlazaMonth.luau"), {
		debugName = "PlazaMonth",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			Color3 = roblox.Color3,
			warn = function() end, -- o caso do erro no salvar avisa de propósito
		}, { __index = getfenv() }),
	})() :: any
	local function world(over_)
		local w: any = { now = ten, near = true, allow = true, sent = {}, told = {}, won = {}, saves = 0, earned = 0 }
		w.profile = { Data = save(), CanSave = true, Final = false }
		for k, v in over_ or {} do
			w[k] = v
		end
		w.deps = {
			Now = function() return w.now end,
			Profile = function() return w.profile end,
			Near = function() return w.near end,
			Allow = function() return w.allow end,
			Send = function(_, payload) table.insert(w.sent, payload) end,
			Notify = function(_, key) table.insert(w.told, key) end,
			Done = function(_, gift)
				w.saves += 1
				w.earned += gift.Money
				table.insert(w.won, gift.Prize or "-")
			end,
		}
		w.sys = Server.Make(w.deps)
		w.claim = function()
			local ok, why = w.sys.Claim({})
			return tostring(ok) .. ":" .. tostring(why)
		end
		return w
	end
	local w = world()
	t.eq(w.claim(), "true:nil", "pega o presente")
	t.eq(w.claim(), "false:PLAZA_TODAY", "o segundo pedido no mesmo instante não paga")
	t.eq(w.profile.Data.Wallet .. ":" .. #w.sent .. ":" .. w.saves .. ":" .. w.earned, "460:1:1:360", "pagou, mandou e salvou uma vez só")
	t.eq(w.told[1], "PLAZA_TODAY", "o aviso do segundo")
	local p = w.sent[1]
	t.eq(("%s %d/%d %s %s %s"):format(p.theme, p.number, p.of, items(p.items), tostring(p.prize), tostring(p.mine)), "Carnaval2027 1/3 Money=360 Banana=1 nil false", "o cartão")
	t.eq(tostring(p.reach) .. p.day, "true" .. today, "dá tempo de ganhar a máscara; e o dia")
	t.eq(items(p.next), "Money=360 Smoke=1", "o de amanhã")
	w.now = at(2027, 2, 9, 10)
	t.eq(w.claim(), "false:PLAZA_TODAY", "relógio para trás")
	w.now = at(2027, 2, 11)
	t.eq(w.claim() .. w.sent[2].number, "true:nil2", "na virada do dia, o segundo")
	w.now = at(2027, 2, 14)
	t.eq(w.claim(), "true:nil", "o terceiro")
	t.eq(tostring(w.sent[3].prize) .. tostring(w.sent[3].mine) .. table.concat(w.won, ","), "Penastrue-,-,Penas", "a máscara, uma vez")
	w.now = at(2027, 2, 15)
	t.eq(w.claim() .. tostring(w.sent[4].prize) .. tostring(w.sent[4].mine), "true:nilniltrue", "no quarto não vem outra")

	-- dois pedidos em que o primeiro ainda está mandando para a tela; um erro depois não desfaz
	local inside
	w = world()
	w.deps.Send = function()
		if not inside then
			inside = tostring((w.sys.Claim({})))
		end
	end
	w.deps.Done = function() error("salvar falhou") end
	t.eq(w.claim() .. "/" .. tostring(inside), "true:nil/false", "o pedido de dentro do outro não paga")
	t.eq(w.profile.Data.Wallet .. ":" .. w.profile.Data.Plaza.Count, "460:1", "um presente")

	-- quem não recebe
	local function refused(over_, msg, expect)
		local x = world(over_)
		t.eq(x.claim(), "false:" .. tostring(expect), msg)
		t.eq(#x.sent + x.saves, 0, msg .. ": nada enviado nem salvo")
		if x.profile then
			t.eq(x.profile.Data.Wallet .. ":" .. x.profile.Data.Plaza.Count, "100:0", msg .. ": o save fica")
		end
	end
	w = world()
	w.profile = nil
	t.eq(w.claim() .. #w.sent, "false:nil0", "perfil ainda não carregado")
	refused({ profile = { Data = save(), CanSave = false } }, "perfil só-leitura")
	refused({ profile = { Data = save(), CanSave = true, Final = true } }, "já saindo (o último save já foi)")
	refused({ near = false }, "longe, caído ou sem corpo")
	refused({ allow = false }, "pedidos demais")
	refused({ now = at(2027, 3, 1) }, "depois do fim", "PLAZA_OVER")
	refused({ now = at(2027, 2, 8, 23, 59, 59) }, "antes do começo", "PLAZA_OVER")
	refused({ now = N.From + 60 }, "no Natal quem dá é o Ladrão Noel", "PLAZA_OVER")
	refused({ profile = { Data = save({ Tutorial = Config.Tutorial.Steps }), CanSave = true } }, "no último passo do tutorial", "PLAZA_TUTORIAL")
	refused({ profile = { Data = save({ Tutorial = 0 }), CanSave = true } }, "jogador novo", "PLAZA_TUTORIAL")

	-- o State e as viradas: o presente segue a data certa, mesmo no servidor que ligou antes ou que atravessou o fim
	w = world({ now = at(2027, 2, 8, 23, 59) })
	t.eq(tostring(w.sys.State({})) .. tostring(w.sys.Theme() ~= nil), "nilfalse", "o servidor ligou na véspera")
	w.now = at(2027, 2, 9)
	t.eq(tostring(w.sys.Turned()) .. tostring(w.sys.Turned()) .. tostring(w.sys.Theme() ~= nil) .. w.sys.State({}).Theme, "truefalsetrueCarnaval2027", "à meia-noite o presente começa sozinho")
	t.eq(w.claim() .. tostring(w.sys.State({}).Ready), "true:nilfalse", "e dá para pegar")
	w.now = at(2027, 2, 10)
	t.eq(tostring(w.sys.Turned()) .. tostring(w.sys.State({}).Ready), "truetrue", "outro dia, esperando de novo")
	w.now = at(2027, 3, 1)
	t.eq(tostring(w.sys.Turned()) .. tostring(w.sys.Theme() ~= nil) .. tostring(w.sys.State({})), "truefalsenil", "acabou: avisa e a tela fica sem")
	w.profile = nil
	t.eq(w.sys.State({}), nil, "sem perfil")

	-- sem o Init nada acontece
	t.eq(Server.State({} :: any), nil, "State sem o servidor ligado")
	t.eq(tostring((Server.Claim({} :: any))), "false", "Claim sem o servidor ligado")

	---------------------------------------------------------------------
	-- o enfeite: é da pessoa pelo save, sem loja nem Robux, e só enfeita
	---------------------------------------------------------------------
	local S = Config.Store
	t.check(not StoreRules.ForSale(S, "Penas") and not StoreRules.Owns(S, {}, "Penas") and StoreRules.Owns(S, { Penas = true }, "Penas"), "não se vende; só quem ganhou tem")
	t.eq(table.concat(StoreRules.Prizes(S, { Plaza = { Own = { Penas = true, NaoExiste = true, Money = true } } }), ","), "Penas", "do save saem só prêmios que existem (nunca um passe)")
	t.eq(#StoreRules.Prizes(S, {}) + #StoreRules.Prizes(S, { Plaza = { Own = 3 } }) + #StoreRules.Prizes(S, { Plaza = { Own = { Penas = false } } }), 0, "sem o campo, estragado ou falso: nada")
	for key, item in S.Items do
		if item.Kind == "Prize" then
			t.check(item.Id == nil and item.Price == nil, key .. " não tem preço")
			for _, what in { "Rob", "Farm", "Train", "Gives", "Turbos", "Speed" } do
				t.eq(item[what], nil, key .. " não dá vantagem: " .. what)
			end
		end
	end

	---------------------------------------------------------------------
	-- o save e a ordem de ligar
	---------------------------------------------------------------------
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Game/Data.luau"), 'Plaza = { Theme = "", Day = 0, Count = 0, Own = {} }', 1, true) ~= nil, "defaultData tem a Praça do mês")
	t.check(string.find(t.readFile("avenida/src/ServerScriptService/Main.server.luau"), '"Models", "Natal", "PlazaMonth", "Swaps"', 1, true) ~= nil, "Main liga depois do Natal e antes do Swaps")
	t.eq(Natal.Day(N, ten), today, "o dia é o mesmo do Natal")
end
