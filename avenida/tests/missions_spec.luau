-- Missões do dia e cartão de 7 carimbos: o sorteio, as metas, o tamanho dos prêmios e a virada do dia
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Natal = t.require("ReplicatedStorage/Shared/NatalRules")
	local Rules = t.require("ReplicatedStorage/Shared/MissionRules")
	local C = Config.Missions

	local GUNS = { "Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue" } -- a arma sugerida de cada zona
	local RUNS = { 0, 5, 20, 33, 45 } -- e o nível de esteira que ela pede
	local function profile(zone: number, farm: number, over: any?)
		local p: any = { Wallet = 0, Vault = 0, Parts = 0, House = 1, Fence = 0, Farm = farm, Stamina = 0, Treadmill = { Tier = 1, Level = RUNS[zone], Bar = 0 }, Pistons = {}, Decoders = {}, Blueprints = {}, Weapons = {}, Stats = {} }
		for i = 1, zone do
			p.Weapons[GUNS[i]] = 1
		end
		for k, v in over or {} do
			p[k] = v
		end
		return p
	end

	-- a virada do dia é a do Natal: meia-noite de Brasília
	local noon = Config.Natal.Until + 12 * 3600
	t.eq(Rules.Day(C, noon), Natal.Day(Config.Natal, noon), "o mesmo dia do Natal")
	t.eq(Rules.NextAt(C, noon), Config.Natal.Until + 86400, "a próxima virada é 0h de Brasília")
	t.eq(Rules.Day(C, Rules.NextAt(C, noon) - 1), Rules.Day(C, noon), "um segundo antes ainda é o mesmo dia")

	-- um ano de sorteios, do novato (fez o tutorial: farm 2 e o Chinelo) ao rico com tudo no máximo
	local maxed = { House = 4, Fence = 3, Stamina = Config.Stamina and Config.Stamina.MaxLevel or 99, Treadmill = { Tier = 5, Level = 80, Bar = 0 } }
	local seen = {}
	for zone = 1, 5 do
		for farm = 1, 10, 3 do
			for _, over in { {}, maxed } do
				local p = profile(zone, farm, over)
				local income = Formulas.FarmIncome(farm)
				for day = 20000, 20364 do
					local list = Rules.Draw(C, day, p, income)
					t.eq(#list, 3, "sempre três")
					local kinds, heists = {}, 0
					for _, m in list do
						t.check(not kinds[m.Kind], "três diferentes")
						kinds[m.Kind] = true
						seen[m.Kind] = (seen[m.Kind] or 0) + 1
						heists += if C.Kinds[m.Kind].Heist then 1 else 0
						t.check(m.Goal > 0 and m.Have == 0 and m.Paid == false, "começa do zero")
						t.check(m.Kind ~= "Fuga" or zone >= 2, "sem polícia na zona 1: fugir não sai")
						t.check(m.Kind ~= "Melhorar" or (Rules.Cheapest(p) :: number) <= C.UpgradeSeconds * income, "melhorar só quando dá para pagar")
					end
					t.check(heists <= C.MaxHeists or #list == 3 and heists <= 3, "no máximo duas de roubar")
				end
			end
		end
	end
	for _, kind in C.Order do
		t.check((seen[kind] or 0) > 0, "saiu alguma vez: " .. kind)
	end
	t.eq(Rules.Draw(C, 20700, profile(3, 5), 13.1)[1].Kind, Rules.Draw(C, 20700, profile(3, 5), 13.1)[1].Kind, "o mesmo dia dá as mesmas")

	-- as metas acompanham a zona
	local want = { 240, 3600, 14000, 32000, 160000 }
	for zone = 1, 5 do
		t.eq(Rules.Zone(profile(zone, 1).Weapons), zone, "a zona de quem tem a arma dela")
		t.eq(Rules.Goal(C, "Dinheiro", profile(zone, 1)), want[zone], "quatro caixas da loja da pessoa")
	end

	-- contar: para no fim, avisa uma vez só
	local list = { { Kind = "Caixas", Goal = 3, Have = 0, Paid = false } }
	t.eq(#Rules.Count(list, "Vitrine", 1), 0, "outra coisa não conta")
	Rules.Count(list, "Caixas", 1)
	t.eq(#Rules.Count(list, "Caixas", 1), 0, "duas de três")
	t.eq(Rules.Count(list, "Caixas", 1)[1], 1, "a terceira termina")
	t.eq(#Rules.Count(list, "Caixas", 1), 0, "a quarta não termina de novo")
	t.eq(list[1].Have, 3, "não passa da meta")

	-- as missões abrem quando o tutorial acaba: quem acabou de sair dele ganha um aviso, uma vez. Quem já entrou sem ele, não
	local missions, STEPS = { List = {} }, Config.Tutorial.Steps
	local learning, news = Rules.News(false, 3, STEPS, nil)
	t.check(learning and not news, "no tutorial ainda não")
	learning, news = Rules.News(learning, STEPS + 1, STEPS, nil)
	t.check(learning and not news, "acabou, mas a lista ainda não chegou: espera")
	learning, news = Rules.News(learning, STEPS + 1, STEPS, missions)
	t.check(not learning and news, "chegou: agora")
	learning, news = Rules.News(learning, STEPS + 1, STEPS, missions)
	t.check(not learning and not news, "uma vez só")
	learning, news = Rules.News(false, STEPS + 1, STEPS, missions)
	t.check(not learning and not news, "quem entra já formado conhece o celular")
	learning, news = Rules.News(true, nil, STEPS, missions)
	t.check(learning and not news, "um State sem o passo não muda nada")

	-- o tamanho dos prêmios, em segundos da renda de cada um
	local card = 0
	for _, row in C.Card do
		card += row.Seconds or 0
	end
	local natal = 0
	for _, gift in Config.Natal.Gifts do
		natal += gift.Money * Config.Natal.FarmSeconds
	end
	t.eq(#C.Card, 7, "sete carimbos")
	t.eq(C.PerDay * C.PaySeconds, 360, "as três do dia: 6 minutos de renda")
	t.check(card / 7 < natal / 5, "o cartão dá menos por dia que o Natal")
	t.check(C.PerDay * C.PaySeconds + card / 7 < 10 * 60, "tudo junto num dia: menos de 10 minutos de renda")

	-- o cartão: só depois do Natal, um por dia, faltar não zera, depois do 7 volta ao 1
	local state: any = nil
	t.check(not Rules.CanStamp(C, Config.Natal, state, Config.Natal.Until - 1), "no Natal não")
	local now = Config.Natal.Until
	for i = 1, 8 do
		t.check(Rules.CanStamp(C, Config.Natal, state, now), "carimbo do dia")
		state = Rules.Stamp(state, Rules.Day(C, now))
		t.eq(state.Stamp, (i - 1) % 7 + 1, "um depois do outro")
		t.check(not Rules.CanStamp(C, Config.Natal, state, now + 3600), "só um por dia")
		now += 86400 * (if i == 3 then 5 else 1) -- some quatro dias depois do terceiro: continua no quarto
	end
	t.check(not Rules.CanStamp(C, Config.Natal, state, now - 3 * 86400), "relógio para trás não dá outro")

	-- a fila dos dias na tela das missões: o cartão de sete, com o de hoje aceso
	local event = Config.Natal
	local function row(week: any): string
		local parts = {}
		for _, d in week.List do
			table.insert(parts, d.Day .. ({ taken = "x", today = "!", next = "" })[d.State] .. (if d.Lit then "*" else "") .. (if d.Tomorrow then "+" else "") .. (if d.Last then "$" else ""))
		end
		return table.concat(parts, " ")
	end
	local function seven(card: any, at: number): string
		return row(Rules.Week(C, event, Rules.Days(C, event, card, at), nil, 100))
	end
	local at = event.Until + 40 * 86400
	local today = Rules.Day(C, at)
	t.eq(seven(nil, at), "1!* 2+ 3 4 5 6 7$", "o primeiro dia")
	t.eq(seven({ Day = today - 1, Stamp = 3 }, at), "1x 2x 3x 4!* 5+ 6 7$", "três carimbados, e o de hoje esperando")
	t.eq(seven({ Day = today, Stamp = 4 }, at), "1x 2x 3x 4x* 5+ 6 7$", "o de hoje já foi")
	t.eq(seven({ Day = today, Stamp = 7 }, at), "1x 2x 3x 4x 5x 6x 7x*$", "o último do cartão")
	t.eq(seven({ Day = today - 9, Stamp = 7 }, at), "1!* 2+ 3 4 5 6 7$", "depois do sétimo, outro cartão, e faltar não zera")
	t.eq(tostring(Rules.Days(C, event, nil, event.Until - 1)), "nil", "no Natal a fila é a do Noel")
	t.eq(tostring(Rules.Week(C, event, nil, nil, 100)), "nil", "sem os dois, sem fila")
	local last = Rules.Week(C, event, { Stamp = 6, Open = true }, nil, 100).List[7].Gift
	t.eq(last.Money .. " " .. tostring(last.Decoder), "60000 Raro", "o que o sétimo dá é o que o servidor paga")

	-- no Natal: os presentes do Noel, de cinco em cinco, e nunca um que não dá mais tempo de pegar
	local function noel(count: number, when: number): string
		local state = Natal.State(event, { Count = count, Day = 0 }, when)
		return row(Rules.Week(C, event, nil, state, 100))
	end
	local function got(count: number, when: number): string
		return row(Rules.Week(C, event, nil, Natal.State(event, { Count = count, Day = Natal.Day(event, when) }, when), 100))
	end
	local first = event.From + 3600
	t.eq(noel(0, first), "1!* 2+ 3 4 5$", "o primeiro presente")
	t.eq(got(1, first), "1x* 2+ 3 4 5$", "pegou o de hoje")
	t.eq(noel(5, first + 5 * 86400), "6!* 7+ 8 9 10$", "a roda recomeça e o número segue")
	t.eq(noel(1, event.Until - 3600), "1x 2!*", "no último dia do evento, só o de hoje")
	t.eq(got(2, event.Until - 3600), "1x 2x*", "e nada de amanhã")
	t.eq(noel(1, event.Until - 86400 - 3600), "1x 2!* 3+", "na véspera, só mais um")
	for i, d in Rules.Week(C, event, nil, Natal.State(event, { Count = 0, Day = 0 }, first), 100).List do
		local gift = Natal.Gift(event, i - 1, 100)
		t.eq(d.Gift.Money .. d.Gift.Smoke .. d.Gift.Parts .. tostring(d.Gift.Decoder), gift.Money .. gift.Smoke .. gift.Parts .. tostring(gift.Decoder), "o prêmio mostrado é o do Noel: " .. i)
	end
end
