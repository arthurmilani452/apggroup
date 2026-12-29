-- A linha do PRÓXIMO PRÊMIO (Shared/NextRules): o que falta, em quanto tempo sai, qual aparece e quando troca. Nada de contagem de mentira
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local MissionRules = t.require("ReplicatedStorage/Shared/MissionRules")
	local Rules = t.require("ReplicatedStorage/Shared/NextRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local TrophyRules = t.require("ReplicatedStorage/Shared/TrophyRules")
	local C = Config.NextPrize
	local NOW = Config.Natal.Until + 12 * 3600 -- meio-dia de um dia depois do Natal

	local function snap(over: any?)
		local s: any = {
			Wallet = 0, Vault = 0, VaultCap = 1200, Income = 4, Parts = 0, House = 1, Fence = 0, Farm = 2, Stamina = 0, Treadmill = { Tier = 1, Level = 80, Bar = 0 }, -- (corre o que qualquer zona pede: aqui quem escolhe a loja é a arma)
			Weapons = { Soco = 1, Chinelo = 1 }, Blueprints = {}, Trophies = TrophyRules.Encode({}), Tutorial = 6, Delivered = 5,
		}
		for k, v in over or {} do
			s[k] = v
		end
		return s
	end
	local function mission(kind: string, goal: number, have: number, paid: boolean?)
		return { Kind = kind, Goal = goal, Have = have, Paid = paid == true, Money = 480, Icon = nil }
	end
	local function missions(list: { any }, kit: string?)
		return { Left = 6 * 3600, Kit = kit or "wait", List = list }
	end
	local function find(list: { any }, id: string): any
		for _, one in list do
			if one.Id == id then
				return one
			end
		end
		return nil
	end
	local function pace(over: any?)
		return Rules.Pace(snap(over), {})
	end

	---------------------------------------------------------------------
	-- O passo da pessoa: o que ela ganha por minuto de jogo, no jeito dela
	---------------------------------------------------------------------
	local x = Rules.Pace(snap(), {})
	t.eq(x.Trip, C.Trip + C.TripZone, "sem entrega nesta visita, a volta comum até a praia (o Chinelo)")
	t.eq(x.Take, Config.Shops.Quiosque.Money, "e o caixa da melhor loja para a arma dela")
	t.eq(x.Rate, 4 + x.Take / x.Trip, "por segundo: a máquina e os roubos")
	x = Rules.Pace(snap({ Weapons = { Soco = 1 } }), {})
	t.eq(x.Trip .. " " .. x.Take, C.Trip .. " " .. Config.Shops.Pastelaria.Money, "só com o soco, a Pastelaria")
	x = Rules.Pace(snap({ Treadmill = { Tier = 1, Level = 4, Bar = 0 } }), {})
	t.eq(x.Trip .. " " .. x.Take, C.Trip .. " " .. Config.Shops.Pastelaria.Money, "com o Chinelo, mas correndo 88 km/h: a praia pede 90, e a conta é a da Pastelaria")
	x = Rules.Pace(snap(), { { At = 100, Money = 60 }, { At = 160, Money = 240 }, { At = 200, Money = 60 } })
	t.eq(x.Trip, 50, "a média das voltas dela")
	t.eq(x.Take, 120, "a média do que ela trouxe")
	x = Rules.Pace(snap(), { { At = 0, Money = 60 }, { At = 2000, Money = 60 } })
	t.eq(x.Trip, C.TripMax, "meia hora na esteira não é uma volta")
	x = Rules.Pace(snap(), { { At = 0, Money = 60 }, { At = 1, Money = 60 } })
	t.eq(x.Trip, C.TripMin, "nem duas entregas grudadas")
	x = Rules.Pace({}, {})
	t.check(x.Rate > 0 and x.Rate < math.huge, "sem o State o passo ainda é um número")

	---------------------------------------------------------------------
	-- O dinheiro que falta: a conta é com a carteira, a mesma do painel; o cofre da casa também é da pessoa
	---------------------------------------------------------------------
	local farm3 = Formulas.UpgradeCost("Level", 3) :: number
	local all = Rules.All(snap({ Wallet = farm3 - 300 }), pace(), NOW)
	local farm = find(all, "Level3")
	t.check(farm ~= nil, "o próximo nível da base é um prêmio")
	t.eq(farm.Key, "NEXT_MONEY", "falta dinheiro")
	t.eq(farm.Money, 300, "faltam $300")
	t.eq(farm.Have .. "/" .. farm.Need, (farm3 - 300) .. "/" .. farm3, "a barra é o que ela tem na carteira")
	t.check(math.abs(farm.Seconds - 300 / pace().Rate) < 0.01, "em quanto tempo sai")
	t.check(not farm.Ready, "ainda não está pronto")
	t.eq(farm.What[1] .. " " .. farm.What[2], "BASE_ROW_Level 3", "BASE NÍVEL 3")

	farm = find(Rules.All(snap({ Wallet = farm3 - 300, Vault = 200 }), pace(), NOW), "Level3")
	t.eq(farm.Money, 300, "com dinheiro no cofre, o número ainda é o da carteira (o do painel da base)")
	t.check(math.abs(farm.Seconds - 100 / pace().Rate) < 0.01, "mas o cofre encurta o tempo")
	farm = find(Rules.All(snap({ Wallet = farm3 - 300, Vault = 300 }), pace(), NOW), "Level3")
	t.eq(farm.Key, "NEXT_VAULT", "o resto já está no cofre: é ir lá pegar")
	t.check(farm.Ready and farm.Have == farm.Need and farm.Go == "Vault" and farm.Icon == "cofre", "barra cheia, o desenho do cofre e o toque leva para casa")
	farm = find(Rules.All(snap({ Wallet = farm3 }), pace(), NOW), "Level3")
	t.eq(farm.Key, "NEXT_DONE", "deu: PRONTO!")
	t.check(farm.Ready and farm.Seconds == 0 and farm.Have == farm.Need and farm.Go == "Base", "e o toque leva à base")

	-- da base entra uma linha só, a do próximo nível; no último que está aberto, nenhuma
	all = Rules.All(snap(), pace(), NOW)
	for _, id in { "House2", "Fence1", "Farm3", "Treadmill2" } do
		t.eq(find(all, id), nil, id .. ": sobe junto com a base")
	end
	all = Rules.All(snap({ Farm = t.require("ReplicatedStorage/Shared/LevelBook").Open }), pace(), NOW)
	for _, one in all do
		t.check(string.find(one.Id, "^Level%d") == nil, "no máximo não falta nada: " .. one.Id)
	end

	-- a arma seguinte, pulando a que pede planta que ela não tem (não há como dizer quando sai)
	local bat = find(Rules.All(snap({ Wallet = 1000 }), pace(), NOW), "TacoMadeira")
	t.check(bat ~= nil and bat.Go == "JunkShop" and bat.Icon == "taco_madeira", "o Taco de Madeira, no Ferro-Velho")
	t.eq(bat.Money, Config.Weapons.TacoMadeira.Price - 1000, "quanto falta para ele")
	local own = { Soco = 1, Chinelo = 1, TacoMadeira = 1 }
	all = Rules.All(snap({ Weapons = own }), pace(), NOW)
	t.check(find(all, "PeDeCabra") == nil and find(all, "Estilingue") ~= nil, "sem a planta do Pé de Cabra, a próxima é o Estilingue")
	all = Rules.All(snap({ Weapons = own, Blueprints = { PeDeCabra = true } }), pace(), NOW)
	t.check(find(all, "PeDeCabra") ~= nil and find(all, "Estilingue") == nil, "com a planta, é ele")
	local every = {}
	for id in Config.Weapons do
		every[id] = 1
	end
	for _, one in Rules.All(snap({ Weapons = every }), pace(), NOW) do
		t.check(one.Go ~= "JunkShop", "com todas as armas, o Ferro-Velho sai da linha")
	end

	---------------------------------------------------------------------
	-- As missões do dia
	---------------------------------------------------------------------
	local TRIP = pace().Trip
	local list = { mission("Caixas", 3, 2), mission("Vitrine", 2, 0), mission("Esteira", 60, 20) }
	all = Rules.All(snap({ Missions = missions(list) }), pace(), NOW)
	local one = find(all, "Caixas")
	t.eq(one.Key .. " " .. one.N, "NEXT_HEIST 1", "FALTA 1 ASSALTO")
	t.eq(one.Seconds, TRIP, "uma volta")
	t.eq(one.Have .. "/" .. one.Need, "2/3", "a barra")
	one = find(all, "Vitrine")
	t.eq(one.Key .. " " .. one.N, "NEXT_LOOTS 2", "FALTAM 2 VITRINES")
	t.eq(one.Seconds, 2 * TRIP, "duas voltas")
	one = find(all, "Esteira")
	t.eq(one.Key .. " " .. one.N, "NEXT_RUN 40", "40 s na esteira")
	t.eq(one.Seconds, 40 + C.Home, "o que falta correr e ir para casa")
	all = Rules.All(snap({ Missions = missions({ mission("Dinheiro", 1200, 100), mission("Fuga", 1, 0), mission("Melhorar", 1, 0) }) }), pace(), NOW)
	one = find(all, "Dinheiro")
	t.eq(one.Key .. " " .. one.Money, "NEXT_BRING 1100", "LEVE MAIS $1.100")
	t.eq(one.Seconds, 4 * TRIP, "quatro caixas de $300")
	t.eq(find(all, "Fuga").Key, "NEXT_ESCAPE", "despistar a polícia")
	one = find(all, "Melhorar")
	t.eq(one.Key, "NEXT_UPGRADE", "melhorar algo na base")
	local cheap = MissionRules.Cheapest(snap()) :: number
	t.check(math.abs(one.Seconds - (cheap / pace().Rate + C.Home)) < 0.01, "com a melhoria mais barata")
	-- prontas: espera o prêmio no celular; pagas: saem da linha
	all = Rules.All(snap({ Missions = missions({ mission("Caixas", 3, 3), mission("Vitrine", 2, 2, true), mission("Esteira", 60, 0) }) }), pace(), NOW)
	one = find(all, "Caixas")
	t.check(one.Ready and one.Key == "NEXT_DONE" and one.Go == "Missions" and one.What[1] == "NEXT_MISSION" and one.What[2] == 480, "PRONTO! MISSÃO +$480")
	t.eq(find(all, "Vitrine"), nil, "a paga sai")
	t.eq(find(all, "Kit"), nil, "o kit espera as três")
	one = find(Rules.All(snap({ Missions = missions({ mission("Caixas", 3, 3, true) }, "ready") }), pace(), NOW), "Kit")
	t.check(one and one.Ready and one.Go == "Missions", "as três prontas: o kit")
	t.eq(find(Rules.All(snap({ Missions = missions({ mission("Caixas", 3, 3, true) }, "paid") }), pace(), NOW), "Kit"), nil, "o kit pago sai")
	-- missão nova, de um tipo que esta conta não conhece: aparece com o nome dela, sem inventar tempo curto
	one = find(Rules.All(snap({ Missions = missions({ mission("Inventada", 4, 1) }) }), pace(), NOW), "Inventada")
	t.check(one and one.Key == "NEXT_OTHER" and one.What[1] == "MISSION_NAME_Inventada" and one.Seconds >= TRIP, "missão de outro tipo")

	---------------------------------------------------------------------
	-- A mala na bancada: o relógio é o do servidor
	---------------------------------------------------------------------
	one = Rules.Mala({ Slot = 1, Kind = "Comum", Ready = NOW + 80 }, NOW, 180)
	t.eq(one.Key .. " " .. one.Time, "NEXT_MALA 80", "MALA ABRE EM 1:20")
	t.eq(one.Seconds, 80, "o relógio de verdade")
	t.eq(one.Have .. "/" .. one.Need, "100/180", "a barra é o tempo que já passou")
	t.eq(one.Icon, "mala_comum", "o desenho dela")
	one = Rules.Mala({ Slot = 1, Kind = "Rara", Ready = NOW + 3600 }, NOW)
	t.eq(one.Have .. "/" .. one.Need, "3600/7200", "sem saber quando entrou, o tempo do tipo dela")
	one = Rules.Mala({ Slot = 1, Kind = "Comum", Ready = NOW }, NOW, 180)
	t.check(one.Ready and one.Key == "NEXT_DONE" and one.Go == "Bench" and one.What[1] == "MALA_NAME_Comum" and one.Have == one.Need, "abriu: PRONTO!")
	t.eq(Rules.Mala(nil, NOW), nil, "sem mala")

	---------------------------------------------------------------------
	-- A prateleira da estante: a que fecha primeiro, só das zonas que a arma dela encara
	---------------------------------------------------------------------
	local items = {}
	for _, trophy in TrophyRules.Zone(1) do
		items[trophy.Item] = 1
	end
	items.PaoFrances, items.BoloMorango = nil, nil
	one = find(Rules.All(snap({ Trophies = TrophyRules.Encode(items) }), pace(), NOW), "Shelf1")
	t.eq(one.Key .. " " .. one.N, "NEXT_SHELFS 2", "FALTAM 2")
	t.eq(one.What[1], "NEXT_SHELF_1", "do bairro")
	local shelf = #TrophyRules.Asked(1)
	t.eq(one.Have .. "/" .. one.Need, (shelf - 2) .. "/" .. shelf, "a barra")
	t.eq(one.Seconds, 2 * TRIP, "duas voltas")
	-- as peças da loja nova não entram na conta: faltando elas também, continuam faltando as mesmas duas
	local short = table.clone(items)
	for _, trophy in TrophyRules.Zone(1) do
		if table.find(Config.Trophies.Later, trophy.ShopId) then
			short[trophy.Item] = nil
		end
	end
	one = find(Rules.All(snap({ Trophies = TrophyRules.Encode(short) }), pace(), NOW), "Shelf1")
	t.eq(one.Key .. " " .. one.N .. " " .. one.Have .. "/" .. one.Need, "NEXT_SHELFS 2 " .. (shelf - 2) .. "/" .. shelf, "só o que o prêmio pede")
	items.PaoFrances = 1
	one = find(Rules.All(snap({ Trophies = TrophyRules.Encode(items) }), pace(), NOW), "Shelf1")
	t.eq(one.Key .. " " .. one.N, "NEXT_SHELF 1", "FALTA 1")
	items.BoloMorango, items.TachoOuro = 1, nil
	one = find(Rules.All(snap({ Trophies = TrophyRules.Encode(items) }), pace(), NOW), "Shelf1")
	t.eq(one.Seconds, C.Locked * TRIP, "o item trancado demora mais")
	items.TachoOuro = 1
	all = Rules.All(snap({ Trophies = TrophyRules.Encode(items) }), pace(), NOW)
	for _, each in all do
		t.check(string.sub(each.Id, 1, 5) ~= "Shelf" or each.Id == "Shelf2", "o bairro fechou: só a praia, que o Chinelo encara")
	end
	t.eq(find(Rules.All(snap({ Weapons = { Soco = 1 }, Trophies = TrophyRules.Encode(items) }), pace(), NOW), "Shelf2"), nil, "só com o soco, a praia ainda não")
	t.eq(find(Rules.All(snap({ Treadmill = { Tier = 1, Level = 4, Bar = 0 }, Trophies = TrophyRules.Encode(items) }), pace(), NOW), "Shelf2"), nil, "nem com o chinelo, enquanto não corre os 90 km/h que ela pede")
	-- a que estava na linha fechou: a lista já não a traz, mas a barra cheia aparece uma vez, e o toque leva à estante
	local full = snap({ Trophies = TrophyRules.Encode(items) })
	local closed = Rules.Closed(one, full)
	t.check(closed ~= nil and closed.Id == "Shelf1" and closed.Key == "NEXT_DONE" and closed.What[1] == "NEXT_SHELF_1", "PRONTO! TROFÉU DO BAIRRO")
	t.check(closed.Ready and closed.Seconds == 0 and closed.Have == closed.Need and closed.Go == "Shelf", "barra cheia, e o toque leva à estante")
	t.eq(Rules.Closed(closed, full).Id, "Shelf1", "enquanto ela estiver na linha")
	t.eq(Rules.Closed(one, snap({ Trophies = TrophyRules.Encode({ Broa = 1 }) })), nil, "faltando item, não")
	-- quem fechou o bairro antes da loja nova: já ganhou o prêmio, então as peças dela não viram objetivo
	items.PaoFrances = nil
	local old = snap({ Trophies = TrophyRules.Encode(items, { ["1"] = true }) })
	t.eq(find(Rules.All(old, pace(), NOW), "Shelf1"), nil, "a que já pagou não volta para a lista")
	t.check(find(Rules.All(old, pace(), NOW), "Shelf2") ~= nil, "a lista segue para a praia")
	t.eq(Rules.Closed(one, old).Id, "Shelf1", "e continua contando como fechada")
	items.PaoFrances = 1
	t.eq(Rules.Closed(farm, full), nil, "os outros prêmios já dizem sozinhos que ficaram prontos")
	t.eq(Rules.Closed(nil, full), nil, "sem linha")
	t.eq(Rules.Closed(one, nil), nil, "nem sem o State")
	for _, each in Rules.All(snap({ Trophies = false }), pace(), NOW) do
		t.check(string.sub(each.Id, 1, 5) ~= "Shelf", "sem a lista da estante, ela não aparece")
	end

	---------------------------------------------------------------------
	-- O carimbo de amanhã: é o que sobra quando não há nada mais perto
	---------------------------------------------------------------------
	one = find(Rules.All(snap({ Missions = missions({}) }), pace(), NOW), "Card")
	t.check(one and one.Key == "NEXT_CARD" and one.Time == 6 * 3600 and one.Seconds == 6 * 3600, "CARIMBO NOVO EM 6 h")
	t.eq(one.Have .. "/" .. one.Need, (18 * 3600) .. "/" .. (24 * 3600), "a barra é o dia que já passou")
	t.eq(find(Rules.All(snap({ Missions = missions({}), Card = { Stamp = 2, Income = 4 } }), pace(), NOW), "Card"), nil, "o de hoje ainda não foi dado: o cartão abre sozinho")
	t.eq(find(Rules.All(snap({ Missions = missions({}) }), pace(), Config.Natal.Until - 3600), "Card"), nil, "no Natal o cartão não corre")
	t.eq(#Rules.All({}, Rules.Pace({}, {}), NOW), 0, "sem State não inventa nada")
	t.eq(#Rules.All(nil, Rules.Pace(nil, {}), NOW), 0, "nem com nil")

	---------------------------------------------------------------------
	-- Qual aparece: o que sai primeiro em tempo de jogo; não troca toda hora
	---------------------------------------------------------------------
	local function prize(id: string, seconds: number, ready: boolean?): any
		return { Id = id, Seconds = seconds, Ready = ready, Have = 0, Need = 1, Icon = "casa", Color = "Blue", Key = "NEXT_MONEY" }
	end
	local memory: any = {}
	t.eq(Rules.Pick({}, memory, 0), nil, "sem prêmio, sem linha")
	t.eq(Rules.Pick({ prize("A", 90), prize("B", 40) }, memory, 0).Id, "B", "o mais perto")
	t.eq(Rules.Pick({ prize("A", 5), prize("B", 40) }, memory, C.Hold - 0.5).Id, "B", "segura pelo menos " .. C.Hold .. " s")
	t.eq(Rules.Pick({ prize("A", 5), prize("B", 40) }, memory, C.Hold).Id, "A", "depois passa para o mais perto")
	t.eq(Rules.Pick({ prize("A", 40), prize("B", 38) }, memory, C.Hold * 3).Id, "A", "por pouco não troca")
	t.eq(Rules.Pick({ prize("A", 40), prize("B", 33) }, memory, C.Hold * 3).Id, "A", "nem por menos de um quinto")
	t.eq(Rules.Pick({ prize("A", 40), prize("B", 20) }, memory, C.Hold * 3).Id, "B", "por muito, troca")
	t.eq(Rules.Pick({ prize("A", 40) }, memory, C.Hold * 3 + 1).Id, "A", "o que saiu da lista (comprou, recebeu) dá a vez na hora")
	-- pronto: fica um pouco, dá a vez e volta
	memory = {}
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 40) }, memory, 0).Id, "A", "o pronto vem na frente")
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 40) }, memory, C.Stay - 1).Id, "A", "fica um pouco")
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 40) }, memory, C.Stay).Id, "B", "não foi buscar: dá a vez, sem gritar")
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 40) }, memory, C.Stay + C.Rest - 1).Id, "B", "descansa")
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 40) }, memory, C.Stay + C.Rest).Id, "A", "e volta a lembrar")
	memory = {}
	Rules.Pick({ prize("A", 0, true) }, memory, 0)
	t.eq(Rules.Pick({ prize("A", 0, true) }, memory, C.Stay + 1).Id, "A", "sem outro, o pronto continua")
	-- ficou pronto na tela: conta o tempo dele a partir dali
	memory = {}
	Rules.Pick({ prize("A", 10), prize("B", 400) }, memory, 0)
	Rules.Pick({ prize("A", 0, true), prize("B", 400) }, memory, 30)
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 400) }, memory, 30 + C.Stay - 1).Id, "A", "o PRONTO! dele fica o tempo inteiro")
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 400) }, memory, 30 + C.Stay).Id, "B", "e depois dá a vez")
	-- o que chega pronto não espera os 12 s? espera: a linha nunca pisca
	memory = {}
	Rules.Pick({ prize("B", 40) }, memory, 0)
	t.eq(Rules.Pick({ prize("A", 0, true), prize("B", 38) }, memory, 2).Id, "B", "nem o pronto fura os " .. C.Hold .. " s")
	t.check(C.Hold >= 12, "o combinado: segura pelo menos 12 s")
	-- tocou nele: fica na linha até a pessoa chegar, mesmo com outro na frente e mesmo que demore
	memory = {}
	Rules.Pick({ prize("A", 25, true), prize("B", 400) }, memory, 0)
	t.eq(Rules.Pick({ prize("A", 25, true), prize("B", 0, true) }, memory, C.Stay * 4, "A").Id, "A", "o que ela foi buscar não dá a vez no meio do caminho")
	t.eq(Rules.Pick({ prize("A", 25, true), prize("B", 0, true) }, memory, C.Stay * 4 + 1).Id, "A", "chegou: ainda fica um pouco")
	t.eq(Rules.Pick({ prize("A", 25, true), prize("B", 0, true) }, memory, C.Stay * 5 + 1).Id, "B", "e aí dá a vez")
	t.eq(Rules.Pick({ prize("B", 0, true) }, memory, C.Stay * 5 + 2, "A").Id, "B", "pegou: o que ela foi buscar saiu da lista")

	t.eq(Rules.Fill({ Have = 3, Need = 4 }), 0.75, "a barra")
	t.eq(Rules.Fill({ Have = 9, Need = 4 }), 1, "nunca passa do fim")
	t.eq(Rules.Fill({ Have = -1, Need = 0 }), 0, "nem quebra com número torto")

	---------------------------------------------------------------------
	-- Os textos e os desenhos: existem, são curtos nas duas línguas e não vendem nada
	---------------------------------------------------------------------
	local shown = {}
	local function use(prizes: { any })
		for _, each in prizes do
			table.insert(shown, each)
		end
	end
	use(Rules.All(snap({ Missions = missions({ mission("Caixas", 3, 2), mission("Vitrine", 2, 0), mission("Esteira", 60, 0) }) }), pace(), NOW))
	use(Rules.All(snap({ Missions = missions({ mission("Caixas", 3, 0), mission("Vitrine", 2, 1), mission("Dinheiro", 99999, 0) }), Weapons = own, Blueprints = { PeDeCabra = true } }), pace(), NOW))
	use(Rules.All(snap({ Missions = missions({ mission("Fuga", 1, 0), mission("Melhorar", 1, 0), mission("Dinheiro", 240, 240) }, "ready"), Wallet = 1e6, Weapons = own }), pace(), NOW))
	use(Rules.All(snap({ Farm = 9, House = 3, Treadmill = { Tier = 4, Level = 0, Bar = 0 }, Vault = 9e7, Trophies = TrophyRules.Encode(items) }), pace(), NOW))
	for zone = 1, #Config.Trophies.Prize do
		local done = {}
		for _, trophy in TrophyRules.Zone(zone) do
			done[trophy.Item] = 1
		end
		use({ Rules.Closed({ Id = "Shelf" .. zone, Icon = "vitrine", What = { "NEXT_SHELF_" .. zone }, Need = 8 }, snap({ Trophies = TrophyRules.Encode(done) })) })
	end
	for _, kind in Config.Malas.Order do
		use({ Rules.Mala({ Slot = 1, Kind = kind, Ready = NOW + 5000 }, NOW), Rules.Mala({ Slot = 1, Kind = kind, Ready = NOW - 5 }, NOW) })
	end
	local GOES = { Base = true, Vault = true, Bench = true, Shelf = true, JunkShop = true, Missions = true }
	for _, lang in { "pt", "en" } do
		local words = Strings[lang]
		for _, each in shown do
			local text = words[each.Key]
			t.check(text ~= nil, lang .. " sem " .. each.Key)
			local name = if each.What then words[each.What[1]] else ""
			t.check(name ~= nil, lang .. " sem " .. tostring(each.What and each.What[1]))
			if each.What and each.What[2] and each.What[1] ~= "NEXT_MISSION" then
				name = name .. " " .. each.What[2]
			end
			text = string.gsub(tostring(text), "{(%w+)}", { n = tostring(each.N or ""), money = "$" .. (if (each.Money or each.What and each.What[2] or 0) >= 1e5 then "12.5M" else "99,999"), time = "1:23:20", name = name })
			text = string.gsub(text, "{(%w+)}", { n = "", money = "$2,400" })
			local size = utf8.len(text) :: number
			t.check(size <= C.Letters, ("%s: %q tem %d letras (cabe até %d)"):format(lang, text, size, C.Letters))
			t.check(not string.find(string.lower(text), "robux") and not string.find(text, "R%$"), "nada de Robux na linha")
			t.check(AssetIds[each.Icon] ~= nil and AssetIds[each.Icon] ~= "", "o desenho existe: " .. tostring(each.Icon))
			t.check(each.Go == nil or GOES[each.Go] or Config.Shops[each.Go] ~= nil or Config.SmallShops[each.Go] ~= nil, "o toque leva a um lugar que existe: " .. tostring(each.Go))
			t.check(each.Seconds >= 0 and each.Seconds < math.huge and each.Need > 0, "um tempo de verdade: " .. each.Id)
		end
	end
	t.check(#shown > 25, "passou por todos os textos (" .. #shown .. ")")
end
