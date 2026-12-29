-- O cartão do ladrão (Shared/CardRules, Config.Card): as portas, quem é o dono de cada zona, os prêmios uma vez por dia, o próximo prêmio mais perto,
-- os 12 desenhos e a hora do arremesso
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/CardRules")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")
	local MissionRules = t.require("ReplicatedStorage/Shared/MissionRules")
	local ShopBook = t.require("ReplicatedStorage/Shared/ShopBook")
	local C = Config.Card
	-- compara tabelas pelo que tem dentro
	local function show(v: any): string
		if type(v) ~= "table" then
			return if type(v) == "number" then string.format("%.6g", v) else tostring(v)
		end
		local keys, out = {}, {}
		for key in v do
			table.insert(keys, key)
		end
		table.sort(keys, function(a, b)
			return tostring(a) < tostring(b)
		end)
		for _, key in keys do
			table.insert(out, `{key}={show(v[key])}`)
		end
		return "{" .. table.concat(out, ", ") .. "}"
	end
	local function eq(a: any, b: any, msg: string?)
		t.eq(show(a), show(b), msg)
	end
	local function part(name: string, run: () -> ())
		local ok, err = pcall(run)
		t.check(ok, name .. ": " .. tostring(err))
	end
	local ANA, BIA = { UserId = 1, Name = "Ana", Style = "Pombo" }, { UserId = 2, Name = "Bia", Style = "Gato" }
	local function mark(props: any?): any
		local m = { Style = "Pombo", Own = {}, Counts = {}, Day = 0, Zones = 0 }
		for key, value in props or {} do
			(m :: any)[key] = value
		end
		return m
	end
	local function near(a: number, b: number, what: string)
		t.check(math.abs(a - b) < 0.01, string.format("%s: esperado %.2f, veio %.2f", what, b, a))
	end

	-- as lojas de 27/12, na zona de cada uma; com elas a zona e a avenida pedem mais portas
	local LATER = { PetShop = 1, Surf = 2, Fosseis = 3, Tenis = 4, Antiquario = 5, Cambio = 6 }
	local ALL = 12
	for _ in LATER do
		ALL += 1
	end
	local function take(owners: any, zone: number, who: any): any
		local last = nil
		for _, id in R.Zone(zone) do
			last = R.Put(owners, id, who)
		end
		return last
	end

	part("uma porta por golpe: as cinco lojas grandes, as lojinhas, o Museu e o Banco, cada uma na zona dela", function()
		local doors = R.Doors()
		eq(#doors, ALL)
		local ids = {}
		for i, door in doors do
			eq(ids[door.Id], nil, door.Id .. " duas vezes")
			ids[door.Id] = true
			t.check(HeistBook.Find(door.Id) ~= nil, door.Id)
			eq(door.Zone, ShopBook.Any(door.Id).Zone, "a zona de " .. door.Id)
			t.check(i == 1 or doors[i - 1].Zone <= door.Zone, "na ordem da avenida")
			eq(R.Door(door.Id), door)
		end
		for _, heist in HeistBook.All() do
			t.check(ids[heist.Id], "todo golpe aberto tem plaquinha: " .. heist.Id)
		end
		eq(R.Zone(1), { "Pastelaria", "Padaria", "PetShop" })
		for id, zone in LATER do
			t.check(table.find(R.Zone(zone), id) ~= nil, id .. ": na zona dela")
		end
		eq(R.Zone(3), { "Posto", "Brinquedos", "Fosseis", "MuseuSol" })
		eq(R.Zone(6), { "Cambio", "Cofrao" })
		eq(R.Total(), ALL)
		eq(R.Total(3), 4)
	end)

	part("a plaquinha fica do lado da porta, na altura do peito, e olha para a rua", function()
		for _, door in R.Doors() do
			local low, high = door.Y - C.Board.H / 2, door.Y + C.Board.H / 2
			t.check(low > 2.4 and high < 8, `{door.Id}: de {low} a {high}`)
			near(door.OutX * door.OutX + door.OutZ * door.OutZ, 1, "a saída tem tamanho 1: " .. door.Id)
			-- um passo para fora da loja fica mais perto do meio da rua
			t.check(math.abs(door.Z + door.OutZ) < math.abs(door.Z), door.Id .. " olha para a rua")
		end
		local shop = R.Door("Pastelaria") :: any
		near(shop.OutZ, -1, "a Pastelaria fica do lado de lá")
		near(shop.Turn, 0, "a frente dela é o -Z")
		near((R.Door("Quiosque") :: any).Turn, 180, "o Quiosque olha para o outro lado")
	end)

	part("quem roubou por último é o dono da porta; a zona e a avenida são de quem tem todas", function()
		local owners = {}
		eq(R.Count(owners, 1), 0)
		local put = R.Put(owners, "Pastelaria", ANA)
		eq(put, { Zone = nil, Avenue = false, Marks = 1 }, "um pedaço do Bairro ainda não é a zona")
		put = R.Put(owners, "Padaria", ANA)
		eq(put.Zone, nil, "falta a loja nova")
		put = R.Put(owners, "PetShop", ANA)
		eq(put.Zone, 1, "as três do Bairro")
		eq(put.Marks, 3)
		eq(R.King(owners, 1), 1)
		put = R.Put(owners, "Padaria", ANA)
		eq(put.Zone, 1, "roubar de novo a que já é sua não tira nada")
		eq(put.Before, nil, "e não avisa ninguém")
		put = R.Put(owners, "Padaria", BIA)
		eq((put.Before :: any).UserId, 1, "a Bia cobriu a marca da Ana")
		eq(put.Zone, nil)
		eq(R.King(owners, 1), nil)
		eq(R.Count(owners, 1), 2)
		eq(R.Count(owners, 2), 1)
		eq(R.Count(owners, 2, 1), 1)
		eq(R.Count(owners, 2, 2), 0)
		eq(R.Put(owners, "LojaQueNaoExiste", ANA), nil)
		eq(owners.LojaQueNaoExiste, nil)
	end)

	part("todas ao mesmo tempo: DONO DA AVENIDA, até alguém cobrir uma", function()
		local owners, last = {}, nil :: any
		for i, door in R.Doors() do
			eq(R.King(owners), nil, "com " .. (i - 1))
			last = R.Put(owners, door.Id, ANA)
		end
		eq(last.Avenue, true)
		eq(last.Marks, ALL)
		eq(R.King(owners), 1)
		R.Put(owners, "Quiosque", BIA)
		eq(R.King(owners), nil)
		eq(R.Put(owners, "Quiosque", ANA).Avenue, true, "cobriu de volta, é dela de novo")
	end)

	part("o dono da zona ganha 2 minutos da máquina, uma vez por zona por dia; o da avenida, 15", function()
		eq(C.Prize.Zone.Minutes, 2)
		eq(C.Prize.Avenue.Minutes, 15)
		local m = mark()
		eq(R.Paid(m, 100, 1), false)
		eq(R.Pay(m, 100, 1, 8), 960, "2 minutos a $8 por segundo")
		eq(R.Paid(m, 100, 1), true)
		eq(R.Pay(m, 100, 1, 8), nil, "só uma vez hoje")
		eq(R.Pay(m, 100, 2, 8), 960, "a outra zona é outro prêmio")
		eq(R.Pay(m, 100, "Avenue", 100), 90000, "15 minutos a $100")
		eq(R.Pay(m, 100, "Avenue", 100), nil)
		eq(R.Pay(m, 101, 1, 8), 960, "amanhã vale de novo")
		eq(R.Paid(m, 101, "Avenue"), false)
		eq(m.Day, 101)
		eq(R.Pay(m, 101, 9, 8), nil, "não existe zona 9")
	end)

	part("o piso e o teto do prêmio", function()
		local shop = Config.Shops.Joalheria.Money
		eq(R.Pay(mark(), 1, 5, 2), math.floor(C.Prize.Zone.Floor * shop + 0.5), "máquina parada no nível 1: metade do caixa da loja grande da zona")
		eq(R.Pay(mark(), 1, 6, 2), math.floor(C.Prize.Zone.Floor * shop + 0.5), "a zona do Banco usa o da Joalheria")
		eq(R.Pay(mark(), 1, "Avenue", 2), math.floor(C.Prize.Avenue.Floor * shop + 0.5))
		eq(R.Pay(mark(), 1, 1, 1200), C.Prize.Zone.Cap)
		eq(R.Pay(mark(), 1, "Avenue", 1200), C.Prize.Avenue.Cap)
		-- o teto e o piso são em preço de loja: do nível 11 em diante crescem com a base, como o que se rouba
		local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
		for level = 11, 30 do
			local far = Config.Farm.Income[level]
			local pay = R.Pay(mark(), 1, 1, far) :: number
			eq(pay == math.floor(math.min(2 * 60 * far, C.Prize.Zone.Cap * LevelRules.Loot(level)) + 0.5), true, "no nível " .. level)
		end
		-- até o nível 10 o teto não corta ninguém: recebe os minutos inteiros
		local income = Config.Farm.Income[10]
		eq(R.Pay(mark(), 1, 1, income), 2 * 60 * income)
		eq(R.Pay(mark(), 1, "Avenue", income), 15 * 60 * income)
		eq(R.Pay(mark(), 1, 1, 0 / 0), math.floor(C.Prize.Zone.Floor * Config.Shops.Pastelaria.Money + 0.5), "renda estragada não vira prêmio estragado")
	end)

	part("o dia é o de Brasília, o mesmo das missões", function()
		eq(R.Day(1.7e9), MissionRules.Day(Config.Missions, 1.7e9))
	end)

	part("o próximo prêmio é sempre o que falta menos", function()
		local owners = {}
		local nxt = R.Next(owners, 1, mark(), 100) :: any
		eq({ nxt.Zone, nxt.Left, nxt.Ids }, { 6, R.Total(6), R.Zone(6) }, "sem marca nenhuma, a zona de menos portas")
		take(owners, 1, ANA)
		owners.Padaria = nil
		nxt = R.Next(owners, 1, mark(), 100) :: any
		eq({ nxt.Zone, nxt.Left, nxt.Ids }, { 1, 1, { "Padaria" } }, "empate: a zona em que já tem marca")
		R.Put(owners, "Padaria", ANA)
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 1 }), 100) :: any
		eq(nxt.Zone, 6)
		take(owners, 6, ANA)
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 33 }), 100) :: any
		local least = 2 -- a zona inteira de menos portas, fora o Bairro e o Centro (empate: a primeira)
		for zone = 3, 5 do
			least = if R.Total(zone) < R.Total(least) then zone else least
		end
		eq({ nxt.Zone, nxt.Left }, { least, R.Total(least) }, "a zona inteira de menos portas")
		-- cobriram a Padaria com o prêmio do Bairro já pago hoje: o que falta é o prêmio que ainda não veio
		R.Put(owners, "Padaria", BIA)
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 33 }), 100) :: any
		eq(nxt.Zone, least)
		-- as seis zonas pagas: a conta vira a da avenida
		local left = ALL - R.Total(1) - R.Total(6) + 1
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 63 }), 100) :: any
		eq({ nxt.Zone, nxt.Left, nxt.Avenue }, { nil, left, true })
		-- tudo pago hoje: continua dizendo o que falta para ser dono da rua
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 319 }), 100) :: any
		eq({ nxt.Left, nxt.Avenue }, { left, true })
		for _, door in R.Doors() do
			R.Put(owners, door.Id, ANA)
		end
		eq(R.Next(owners, 1, mark(), 100), nil, "a rua inteira é dela")
		-- a última porta fecha a zona e a avenida juntas: na tela vai o prêmio maior, que está à mesma distância
		R.Put(owners, "Quiosque", BIA)
		nxt = R.Next(owners, 1, mark(), 100) :: any
		eq({ nxt.Zone, nxt.Avenue, nxt.Left, nxt.Ids }, { nil, true, 1, { "Quiosque" } }, "falta uma porta para a avenida")
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 256 }), 100) :: any
		eq({ nxt.Zone, nxt.Left }, { 2, 1 }, "a avenida já veio hoje: o que falta é o da Praia")
	end)

	part("o próximo prêmio é um que a arma dela encara", function()
		local owners, soco, taco = {}, { Soco = 1 }, { Soco = 1, Chinelo = 1, TacoMadeira = 1, TacoAluminio = 1 }
		local nxt = R.Next(owners, 1, mark(), 100, soco) :: any
		eq({ nxt.Zone, nxt.Left }, { 1, R.Total(1) }, "quem está começando vai para o Bairro, e não para o Banco")
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 1 }), 100, soco) :: any
		eq({ nxt.Zone, nxt.Left }, { 2, R.Total(2) }, "o Bairro já veio hoje: a primeira zona adiante, a Praia")
		nxt = R.Next(owners, 1, mark(), 100, taco) :: any
		eq({ nxt.Zone, nxt.Left }, { 6, R.Total(6) }, "com a arma do Banco na mão, a de menos portas")
		nxt = R.Next(owners, 1, mark({ Day = 100, Zones = 63 }), 100, soco) :: any
		eq({ nxt.Avenue, nxt.Left }, { true, ALL }, "com as zonas pagas, a rua inteira continua o alvo")
	end)

	part("a linha do próximo prêmio: só o que ainda paga hoje", function()
		local owners = {}
		local all = R.Total(1)
		take(owners, 1, ANA)
		owners.Padaria = nil
		local snap = { Mark = { Zones = 0 }, Weapons = { Soco = 1 } }
		local line = R.Line(owners, 1, snap, 100, 30, 60) :: any
		eq({ line.Id, line.Key, line.N, line.Have, line.Need, line.Seconds }, { "Mark1", "MARK_LINE_ONE", 1, all - 1, all, 60 }, "falta a Padaria")
		eq(line.Money, R.Worth(1, 30), "o mesmo prêmio que o servidor paga")
		eq(line.Ids, { "Padaria" })
		line = R.Line({}, 1, snap, 100, 30, 60) :: any
		eq({ line.Id, line.Key, line.N, line.Have, line.Seconds }, { "Mark1", "MARK_LINE_MANY", all, 0, 60 * all })
		line = R.Line(owners, 1, { Mark = { Zones = 63 }, Weapons = { Soco = 1 } }, 100, 30, 60) :: any
		eq({ line.Id, line.N, line.Need }, { "MarkAvenue", ALL - all + 1, ALL })
		eq(R.Line(owners, 1, { Mark = { Zones = 319 } }, 100, 30, 60), nil, "os prêmios de hoje já vieram: a linha não promete nada")
		eq(R.Line(owners, 1, {}, 100, 30, 60), nil, "servidor antigo, sem o cartão")
	end)

	part("os 12 desenhos, cada um com o feito dele", function()
		eq(#C.Styles, 12)
		local goals = {}
		for _, style in C.Styles do
			goals[style.Id] = style.Goal
			eq(R.Style(style.Id), style)
		end
		eq(goals, { Pombo = 0, Coxinha = 10, Capivara = 1, Raio = 1, Coroa = 1, Fantasma = 10, Porco = 1, Sol = 1, Tatu = 5, Gato = 25, Fogo = 100, Diamante = 1 })
		eq(C.Paid, {}, "desenho pago não existe: só o dono do jogo decide")
	end)

	part("a conta de cada feito sai do que o save já tem ou de um contador pequeno", function()
		local data = {
			Mark = mark({ Counts = { Pastelaria = 7, Fuga = 3, Bueiro = 9, Hacker = 1 } }),
			Stats = { Robberies = 60, Loot = 30, ShopsRobbed = { MuseuSol = true } },
			Race = { Best = 0 }, Trophies = { Items = {} },
		}
		eq(R.Have(data, "Pombo"), 0)
		eq(R.Have(data, "Coxinha"), 7)
		eq(R.Have(data, "Capivara"), 0)
		eq(R.Have(data, "Raio"), 1)
		eq(R.Have(data, "Coroa"), 0)
		eq(R.Have(data, "Porco"), 0)
		eq(R.Have(data, "Sol"), 1)
		eq(R.Have(data, "Tatu"), 5, "não passa da conta")
		eq(R.Have(data, "Gato"), 0)
		eq(R.Have(data, "Fogo"), 90, "os caixas e os itens de vitrine")
		data.Race.Best = 31.4
		eq(R.Have(data, "Capivara"), 1)
		local legend = nil
		for _, trophy in t.require("ReplicatedStorage/Shared/TrophyRules").List do
			if trophy.Rarity == "Lendario" then
				legend = trophy.Item
			end
		end
		data.Trophies.Items[legend] = 1
		eq(R.Have(data, "Coroa"), 1)
		eq(R.Have({}, "Fogo"), 0, "save vazio não quebra")
		eq(R.Have({ Mark = { Counts = { Fuga = "x" } } }, "Fantasma"), 0)
	end)

	part("o que ficou pronto entra na coleção uma vez só", function()
		local data = { Mark = mark({ Counts = { Pastelaria = 10, Bueiro = 5 } }), Stats = { Robberies = 0, Loot = 0, ShopsRobbed = {} } }
		eq(R.Earned(data), { "Coxinha", "Tatu" })
		eq(data.Mark.Own, { Coxinha = true, Tatu = true })
		eq(R.Earned(data), {})
		eq(R.Owns(data.Mark, "Pombo"), true, "o Pombo já vem")
		eq(R.Owns(data.Mark, "Coxinha"), true)
		eq(R.Owns(data.Mark, "Gato"), false)
		eq(R.Owns(data.Mark, "Inventado"), false)
	end)

	part("trocar o desenho: só o que é seu", function()
		local m = mark({ Own = { Tatu = true, Lixo = true } })
		eq({ R.Pick(m, "Gato") }, { false, "MARK_LOCKED" })
		eq(m.Style, "Pombo")
		eq({ R.Pick(m, "Tatu") }, { true })
		eq(m.Style, "Tatu")
		eq({ R.Pick(m, "Pombo") }, { true })
		eq({ R.Pick(m, "Lixo") }, { false, "MARK_LOCKED" })
		eq({ R.Pick(m, nil) }, { false, "MARK_LOCKED" })
		eq(R.Current(mark({ Style = "Gato" })), "Pombo", "save com desenho que a pessoa não tem: o Pombo")
		eq(R.Current(nil), "Pombo")
	end)

	part("os contadores", function()
		local m = mark()
		eq(R.Bump(m, "Fuga", 1), 1)
		eq(R.Bump(m, "Fuga", 1), 2)
		eq(m.Counts, { Fuga = 2 })
		m.Counts.Fuga = "estragado"
		eq(R.Bump(m, "Fuga", 1), 1)
		for _, style in C.Styles do
			if style.Count then
				t.check(R.Counts()[style.Count], style.Count)
			end
		end
		eq(R.Bump(m, "Inventado", 1), 0, "só os contadores da lista vão para o save")
		eq(m.Counts.Inventado, nil)
		m.Counts.Fuga = 1e6
		t.check(R.Bump(m, "Fuga", 1) <= 1e6, "o contador não cresce para sempre")
	end)

	part("a hora do arremesso: já do lado de fora e perto da plaquinha", function()
		for _, door in R.Doors() do
			local function at(out: number, side: number): string?
				return R.When(door, door.X + door.OutX * out - door.OutZ * side, door.Z + door.OutZ * out + door.OutX * side)
			end
			eq(at(-6, 10), nil, door.Id .. ": ainda dentro da loja")
			eq(at(-60, 30), nil, door.Id .. ": lá no fundo do prédio")
			eq(at(3, 10), "throw", door.Id .. ": saiu pela porta")
			eq(at(3, -20), "throw", door.Id .. ": saiu para o outro lado")
			eq(at(20, C.Throw.Reach + 20), "stick", door.Id .. ": saiu longe (o bueiro, o tubo): o cartão aparece sem voar")
			eq(at(-C.Throw.Far - 5, 0), "stick", door.Id .. ": longe por qualquer lado, não está mais lá dentro")
		end
		t.check(C.Throw.Time == 0.7)
	end)

	part("o que vai para a tela", function()
		local data = { Mark = mark({ Own = { Tatu = true }, Style = "Tatu", Counts = { Fuga = 4 }, Day = 100, Zones = 257 }), Stats = { Robberies = 3, Loot = 1 } }
		local state = R.State(data, 100)
		eq(state.Style, "Tatu")
		eq(state.Own, { Tatu = true })
		eq(state.Have.Fantasma, 4)
		eq(state.Have.Fogo, 4)
		eq(state.Have.Coxinha, nil, "só vai o que passou de zero")
		eq(state.Zones, 257)
		eq(R.State(data, 101).Zones, 0, "outro dia, os prêmios voltam")
		eq(R.State({}, 100).Style, "Pombo")
	end)
end
