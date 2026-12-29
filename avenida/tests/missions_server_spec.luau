-- Missões do dia e cartão de 7 carimbos no servidor (Game/Missions) com um mundo falso: paga uma vez só, a virada do dia, o prêmio
-- esquecido, quem não pode receber, os saves antigos, a fuga da polícia, a esteira e os dois lados do dia 7 de janeiro
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local Rules = t.require("ReplicatedStorage/Shared/MissionRules")
	local C = Config.Missions

	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Missions = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Missions.luau"), {
		debugName = "Missions",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function() end,
		}, { __index = getfenv() }) :: any,
	})()

	-- segundos Unix de uma hora de Brasília, contando de 7 de janeiro de 2027 (o fim do Natal)
	local function at(day: number, hour: number, minute: number?): number
		return Config.Natal.Until + (day - 7) * 86400 + hour * 3600 + (minute or 0) * 60
	end
	local function dayOf(day: number): number
		return Rules.Day(C, at(day, 12))
	end

	local INCOME = Formulas.FarmIncome(5)
	local PAY = Rules.Money(C.PaySeconds, INCOME)
	local FULL = Rules.Money(C.FullSeconds, INCOME) -- a ferramenta que não cabe

	local function save(over: any?): any
		local data: any = {
			Wallet = 1000, Vault = 0, Parts = 0, House = 1, Fence = 0, Farm = 5, Stamina = 0, Treadmill = { Tier = 1, Level = 20, Bar = 0 }, -- (120 km/h: o deserto)
			Pistons = {}, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Blueprints = {}, Weapons = { Soco = 1, Chinelo = 1, TacoMadeira = 1 },
			Escape = { Smoke = 0, Banana = 0, Skate = false }, Stats = {}, Tutorial = Config.Tutorial.Steps + 1,
		}
		for k, v in over or {} do
			data[k] = v
		end
		return data
	end
	local function m(kind: string, goal: number, have: number, paid: boolean?): any
		return { Kind = kind, Goal = goal, Have = have, Paid = paid == true }
	end
	-- uma lista de hoje (10 de janeiro, a data do mundo falso), com estas missões
	local function list(missions: { any }, day: number?, kit: boolean?): any
		return { Day = dayOf(day or 10), List = missions, Kit = kit == true }
	end

	local function world(data: any?, over: any?): any
		local w: any = { now = at(10, 15), clock = 100, body = {}, allow = true, sent = {}, pushes = 0, earned = 0, logs = {} }
		w.profile = { Data = data or save(), CanSave = true, Final = false }
		for k, v in over or {} do
			w[k] = v
		end
		w.player = {}
		w.sys = Missions.Make({
			Now = function() return w.now end,
			Clock = function() return w.clock end,
			Profile = function() return w.profile end,
			Body = function() return w.body end,
			Allow = function() return w.allow end,
			Send = function(_, kind, payload) table.insert(w.sent, { kind = kind, data = payload }) end,
			Push = function()
				w.pushes += 1
				if w.onPush then
					w.onPush()
				end
			end,
			Earned = function(_, money) w.earned += money end,
			Log = function(_, event, value, fields) table.insert(w.logs, event .. "=" .. value .. (if fields then "/" .. fields.kind .. "/" .. fields.zone else "")) end,
		})
		w.take = function(which) return (w.sys.Take(w.player, which)) end
		w.tick = function() w.sys.Tick({ w.player }) end
		return w
	end
	local function items(list: any): string
		local out = {}
		for _, item in list do
			table.insert(out, item.kind .. "=" .. item.amount .. (if item.id then "/" .. item.id else ""))
		end
		return table.concat(out, " ")
	end
	local function kinds(w: any): string
		local out = {}
		for _, s in w.sent do
			table.insert(out, s.kind)
		end
		return table.concat(out, " ")
	end

	---------------------------------------------------------------------
	-- pagar uma vez
	---------------------------------------------------------------------
	local w = world(save({ Missions = list({ m("Caixas", 3, 2), m("Dinheiro", 6000, 0), m("Esteira", 60, 0) }) }))
	t.eq(w.take(1), false, "ainda não terminou: nada")
	w.sys.Count(w.player, "Caixas", 1)
	t.eq(kinds(w), "MissionDone", "terminou: um aviso")
	t.eq(w.sent[1].data.Money .. ":" .. w.sent[1].data.Goal .. ":" .. w.sent[1].data.Icon, PAY .. ":3:posto", "o aviso diz o prêmio, a meta e a loja da zona da pessoa")
	t.eq(w.logs[1], "missao_cumprida=1/Caixas/3", "registra o tipo e a zona")
	w.sys.Count(w.player, "Caixas", 1)
	t.eq(#w.sent, 1, "a quarta vez não avisa de novo")
	t.eq(w.profile.Data.Wallet, 1000, "terminar não paga sozinho")
	local ok, got = w.sys.Take(w.player, 1)
	t.eq(tostring(ok) .. " " .. items(got.items), "true Money=" .. PAY, "pegou")
	t.eq(w.take(1), false, "o segundo toque não paga")
	t.eq(w.profile.Data.Wallet .. ":" .. w.earned, 1000 + PAY .. ":" .. PAY, "dois minutos da renda, uma vez, e contou no placar")

	-- dois pedidos juntos: o segundo chega de dentro do primeiro, que ainda está avisando a tela
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 1), m("Esteira", 60, 60) }) }))
	for _, which in { 1, "Kit", "Card" } :: { any } do
		local inside
		w.onPush = function()
			w.onPush = nil
			inside = w.take(which)
		end
		t.eq(tostring(w.take(which)) .. tostring(inside), "truefalse", "o mesmo prêmio, pedido de dentro do outro, não sai de novo: " .. which)
	end
	t.eq(w.profile.Data.Wallet .. ":" .. w.profile.Data.Escape.Smoke .. ":" .. w.profile.Data.Escape.Banana, 1000 + 2 * PAY .. ":1:1", "a missão e o carimbo do dia 1, uma vez; o kit, uma vez")
	-- um erro nos avisos não desfaz nem repete
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 0), m("Esteira", 60, 0) }) }))
	w.onPush = function() error("a rede caiu") end
	t.eq(tostring(w.take(1)) .. tostring(w.take(1)) .. w.profile.Data.Wallet, "truefalse" .. 1000 + PAY, "pagou uma vez, mesmo com o aviso falhando")

	-- pedidos sem pé nem cabeça
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 1), m("Esteira", 60, 59) }) }))
	for _, which in { 0, 4, -1, 1.5, 0 / 0, math.huge, "1", "kit", "Stamp", true, {} } :: { any } do
		t.eq(w.take(which), false, "pedido estranho: " .. tostring(which))
	end
	t.eq(w.take(nil), false, "pedido vazio")
	t.eq(w.take("Kit"), false, "o kit só com as três prontas")
	w.allow = false
	t.eq(w.take(1), false, "pedidos demais")
	t.eq(w.profile.Data.Wallet, 1000, "nada foi pago")

	---------------------------------------------------------------------
	-- o kit e a mochila cheia
	---------------------------------------------------------------------
	local three = { m("Caixas", 3, 3, true), m("Fuga", 1, 1, true), m("Esteira", 60, 60, true) }
	w = world(save({ Missions = list(three), Escape = { Smoke = Config.Escape.Smoke.Max, Banana = 1, Skate = true } }))
	ok, got = w.sys.Take(w.player, "Kit")
	t.eq(items(got.items), "Money=" .. FULL .. " Banana=1", "a fumaça que não cabe vira 30 s de renda; a banana entra")
	t.eq(w.profile.Data.Escape.Smoke .. ":" .. w.profile.Data.Escape.Banana .. ":" .. tostring(w.profile.Data.Escape.Skate), Config.Escape.Smoke.Max .. ":2:true", "a mochila não passa do máximo e o skate fica")
	t.eq(w.take("Kit"), false, "um kit por dia")
	t.eq(w.logs[1], "missao_kit=1", "registra o kit")
	-- para quem já é rico, os 30 s passariam do preço da loja: vale o preço
	w = world(save({ Farm = 10, Missions = list({ m("Caixas", 3, 3, true), m("Fuga", 1, 1, true), m("Esteira", 60, 60, true) }), Escape = { Smoke = 3, Banana = 3 } }))
	w.take("Kit")
	t.eq(w.profile.Data.Wallet, 1000 + Config.Escape.Smoke.Price + Config.Escape.Banana.Price, "nunca mais que o preço da loja")

	---------------------------------------------------------------------
	-- quem não pode: nada na tela, nada contado, nada pago
	---------------------------------------------------------------------
	local function blocked(msg: string, change: (any) -> ())
		local x = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 0), m("Esteira", 60, 0) }) }))
		change(x)
		x.sys.Count(x.player, "Fuga", 1)
		x.sys.Run(x.player, 5)
		x.tick()
		t.eq(tostring(x.take(1)) .. tostring(x.take("Card")), "falsefalse", msg .. ": não paga")
		t.eq(tostring(x.sys.State(x.player)) .. tostring(x.sys.Card(x.player)) .. #x.sent, "nilnil0", msg .. ": nada na tela")
		if x.profile then
			local data = x.profile.Data
			t.eq(data.Wallet .. ":" .. data.Missions.List[2].Have .. ":" .. data.Missions.List[3].Have .. ":" .. tostring(data.Card), "1000:0:0:nil", msg .. ": o save fica")
		end
	end
	blocked("perfil ainda não carregado", function(x) x.profile = nil end)
	blocked("perfil só-leitura", function(x) x.profile.CanSave = false end)
	blocked("já saindo (o último save já foi)", function(x) x.profile.Final = true end)
	blocked("no último passo do tutorial", function(x) x.profile.Data.Tutorial = Config.Tutorial.Steps end)
	blocked("jogador novo", function(x) x.profile.Data.Tutorial = 0 end)

	-- saiu no meio: o pedido que chega depois do último save não paga
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 1), m("Esteira", 60, 0) }) }))
	t.eq(w.take(1), true, "pegou a primeira")
	w.profile.Final = true
	t.eq(w.take(2), false, "a segunda chegou tarde: fica pronta no save, para a próxima visita")
	t.eq(tostring(w.profile.Data.Missions.List[2].Paid) .. w.profile.Data.Wallet, "false" .. 1000 + PAY, "sem marca e sem dinheiro")

	-- terminou o tutorial jogando: o laço sorteia e manda o State
	w = world(save({ Tutorial = Config.Tutorial.Steps }))
	w.sys.OnLoaded(w.player)
	w.tick()
	t.eq(tostring(w.profile.Data.Missions) .. w.pushes, "nil0", "no tutorial nem lista tem")
	w.profile.Data.Tutorial += 1
	w.tick()
	t.eq(#w.sys.State(w.player).List .. ":" .. w.pushes .. ":" .. #w.sent, "3:1:0", "terminou: as três chegam sem nenhum aviso na tela")
	w.tick()
	t.eq(w.pushes, 1, "o laço não manda nada à toa")

	---------------------------------------------------------------------
	-- os saves antigos e os estragados
	---------------------------------------------------------------------
	for name, old in ({ ["sem o campo"] = false, ["o padrão"] = { Day = 0, List = {}, Kit = false }, ["texto"] = "x", ["lista sem tipo"] = list({ m("Caixas", 3, 1), {} }) :: any,
		["tipo que saiu do jogo"] = list({ m("Foguete", 3, 3), m("Fuga", 1, 0), m("Esteira", 60, 0) }), ["número estranho"] = list({ m("Caixas", 3, 0 / 0) }),
		["meta zero"] = list({ m("Caixas", 0, 0) }), ["missões demais"] = list({ m("Caixas", 3, 3), m("Fuga", 1, 1), m("Esteira", 60, 60), m("Vitrine", 2, 2) }),
		["dia no futuro"] = list({ m("Caixas", 3, 3) }, 25) } :: any) do
		w = world(save({ Missions = if old == false then nil else old }))
		w.sys.OnLoaded(w.player)
		local state = w.sys.State(w.player)
		t.eq(#state.List .. ":" .. state.Kit .. ":" .. w.profile.Data.Wallet, "3:wait:1000", "sorteia de novo, sem erro e sem pagar: " .. name)
		t.eq(w.profile.Data.Missions.Day, dayOf(10), "a de hoje: " .. name)
	end
	-- a de hoje estragou depois de paga: a troca não paga de novo
	w = world(save({ Missions = { Day = dayOf(10), Kit = true, List = { m("Foguete", 3, 3, true), m("Fuga", 1, 1, true), m("Esteira", 60, 60, true) } } }))
	w.sys.OnLoaded(w.player)
	t.eq(tostring(w.take(1)) .. tostring(w.take(2)) .. tostring(w.take(3)) .. tostring(w.take("Kit")), "falsefalsefalsefalse", "tudo continua pago")
	t.eq(w.sys.State(w.player).Kit, "paid", "e o kit também")
	for _, row in w.sys.State(w.player).List do
		t.eq(tostring(row.Paid) .. row.Have, "true" .. row.Goal, "na tela aparecem como feitas")
	end

	---------------------------------------------------------------------
	-- a virada do dia
	---------------------------------------------------------------------
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 1, true), m("Esteira", 60, 60) }) }), { now = at(10, 23, 59) })
	w.tick()
	t.eq(w.pushes .. ":" .. w.sys.State(w.player).Left, "0:60", "um minuto antes: nada muda")
	w.now = at(11, 0)
	t.eq(w.take(1), false, "o toque que atravessa a meia-noite não paga pela lista velha")
	t.eq(w.profile.Data.Wallet, 1000 + 2 * PAY + 0, "as duas que faltava pegar entraram sozinhas, uma vez")
	t.eq(w.profile.Data.Escape.Smoke .. ":" .. w.profile.Data.Escape.Banana, "1:1", "com o prêmio das três")
	t.eq(w.profile.Data.Missions.Day .. ":" .. tostring(w.profile.Data.Missions.Kit), dayOf(11) .. ":false", "e a lista é a de hoje")
	w.tick()
	t.eq(kinds(w) .. " " .. items(w.sent[1].data.items), "MissionLate Money=" .. 2 * PAY .. " Smoke=1 Banana=1", "a pessoa fica sabendo, num aviso só")
	w.tick()
	t.eq(#w.sent, 1, "uma vez")
	-- voltou dias depois: o prêmio pronto entra na entrada, e o aviso espera o personagem
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 0), m("Esteira", 60, 31) }, 8) }))
	w.body = nil
	w.sys.OnLoaded(w.player)
	w.sys.OnLoaded(w.player)
	w.tick()
	t.eq(w.profile.Data.Wallet .. ":" .. #w.sent, 1000 + PAY .. ":0", "pagou uma vez; sem personagem ainda não avisa")
	w.body = {}
	w.tick()
	t.eq(kinds(w), "MissionLate", "com o personagem, avisa")
	t.eq(w.profile.Data.Missions.List[1].Have, 0, "as novas começam do zero")
	-- nada pronto: troca quieto
	w = world(save({ Missions = list({ m("Caixas", 3, 2), m("Fuga", 1, 1, true), m("Esteira", 60, 0) }, 9) }))
	w.sys.OnLoaded(w.player)
	w.tick()
	t.eq(w.profile.Data.Wallet .. ":" .. #w.sent, "1000:0", "sem prêmio esperando, sem aviso")
	-- o relógio que volta (outro servidor um pouco adiantado) não troca a lista nem paga
	w = world(save({ Missions = list({ m("Caixas", 3, 3), m("Fuga", 1, 0), m("Esteira", 60, 0) }) }), { now = at(9, 23, 59) })
	w.sys.OnLoaded(w.player)
	w.tick()
	t.eq(w.profile.Data.Missions.Day .. ":" .. w.profile.Data.Wallet, dayOf(10) .. ":1000", "a de amanhã fica")
	t.eq(tostring(w.take(1)) .. tostring(w.take(1)), "truefalse", "e o que está pronto dela sai uma vez")

	---------------------------------------------------------------------
	-- o que conta
	---------------------------------------------------------------------
	local function delivered(...: any): string
		local x = world(save({ Missions = list({ m("Vitrine", 2, 0), m("Dinheiro", 6000, 0), m("Melhorar", 1, 0) }) }))
		for _, bag in { ... } do
			x.sys.Delivered(x.player, bag, bag.Amount)
		end
		local l = x.profile.Data.Missions.List
		return l[1].Have .. ":" .. l[2].Have
	end
	t.eq(delivered({ Kind = "shop", ShopId = "Posto", Amount = 1500 }), "0:1500", "o malote do caixa: só o dinheiro")
	t.eq(delivered({ Kind = "loot", ShopId = "Posto", Amount = 900 }), "1:900", "o item da vitrine: o item e o dinheiro")
	t.eq(delivered({ Kind = "invasion", Amount = 50000, VictimId = 7 }), "0:0", "da base de outro jogador: nada")
	t.eq(delivered({ Kind = "invasion", Amount = 800, VictimId = 7, Neighbor = true }), "0:800", "da casa de um vizinho que está fora do jogo: o dinheiro, que é o jogo que paga")
	t.eq(delivered({ Kind = "shop", Amount = 50000 }), "0:0", "sem loja: nada")
	t.eq(delivered({ Kind = "loot", ShopId = "Posto", Amount = 9000 }, { Kind = "loot", ShopId = "Posto", Amount = 9000 }), "2:6000", "para na meta")
	w = world(save({ Missions = list({ m("Caixas", 3, 0), m("Esteira", 60, 0), m("Melhorar", 1, 0) }) }))
	w.sys.Count(w.player, "Foguete", 1)
	w.sys.Count(w.player, "Vitrine", 1)
	t.eq(w.pushes, 0, "o que não está na lista não manda nada")
	w.sys.Count(w.player, "Melhorar", 1)
	t.eq(w.sent[1].data.Kind, "Melhorar", "melhorou a base")
	-- a esteira: passos quebrados somam segundos inteiros
	for _ = 1, 4 * 59 + 3 do
		w.sys.Run(w.player, 0.25)
	end
	t.eq(w.sys.State(w.player).List[2].Have .. ":" .. #w.sent, "59:1", "quase um minuto")
	w.sys.Run(w.player, 0.25)
	t.eq(w.sys.State(w.player).List[2].Have .. ":" .. #w.sent, "60:2", "um minuto correndo")

	---------------------------------------------------------------------
	-- despistar a polícia
	---------------------------------------------------------------------
	-- passos: { segundos, perseguido?, corpo? (false = caído) }
	local function chase(...: any): number
		local x = world(save({ Missions = list({ m("Fuga", 1, 0), m("Caixas", 3, 0), m("Esteira", 60, 0) }) }))
		local body = x.body
		for _, step in { ... } do
			for _ = 1, step[1] * 4 do
				x.clock += 0.25
				x.body = if step[3] == false then nil elseif step[3] then step[3] else body
				x.sys.Chased(if step[2] then { [x.player] = true } else {})
			end
		end
		return x.profile.Data.Missions.List[1].Have
	end
	t.eq(chase({ 5, true }, { 3, false }), 1, "correu, a polícia desistiu: conta")
	t.eq(chase({ 5, true }, { 1, false }), 0, "ainda pode ser que ela volte")
	t.eq(chase({ 1, true }, { 5, false }), 0, "um susto de um segundo não conta")
	t.eq(chase({ 2, true }, { 1, false }, { 2, true }, { 3, false }), 1, "perdeu de vista um instante: é a mesma perseguição")
	t.eq(chase({ 5, true }, { 1, true, false }, { 5, false }), 0, "caiu: não conta")
	t.eq(chase({ 5, true }, { 1, false, false }, { 5, false }), 0, "caiu logo depois: não conta")
	t.eq(chase({ 5, true }, { 5, false, {} }), 0, "voltou com outro personagem: não conta")
	t.eq(chase({ 5, true, false }, { 5, false }, { 5, true }, { 3, false }), 1, "caiu numa, despistou na outra")
	t.eq(chase({ 5, true }), 0, "sendo perseguido ainda")
	w = world(save({ Missions = list({ m("Fuga", 1, 0), m("Caixas", 3, 0), m("Esteira", 60, 0) }) }))
	w.sys.Chased({ [w.player] = true })
	w.clock += 5
	w.sys.Chased({ [w.player] = true })
	w.sys.Forget(w.player)
	w.clock += 5
	w.sys.Chased({})
	t.eq(w.profile.Data.Missions.List[1].Have, 0, "saiu do jogo no meio: não conta")

	---------------------------------------------------------------------
	-- o cartão de 7 carimbos: os dois lados do dia 7 de janeiro
	---------------------------------------------------------------------
	w = world(save(), { now = Config.Natal.Until - 1 })
	t.eq(tostring(w.sys.Card(w.player)) .. tostring(w.take("Card")) .. tostring(w.profile.Data.Card), "nilfalsenil", "no último segundo do Natal: nada")
	w.tick()
	local before = w.pushes
	w.now += 1
	w.tick()
	t.eq(w.pushes, before + 1, "na virada o State vai de novo, com o cartão")
	t.eq(w.sys.Card(w.player).Stamp .. ":" .. w.sys.Card(w.player).Income, "0:" .. INCOME, "no primeiro segundo do dia 7 ele abre, vazio")
	w = world(save(), { now = at(-2, 12) })
	t.eq(tostring(w.sys.Card(w.player)), "nil", "29 de dezembro: nada")
	-- a fila dos dias da tela: só leitura, e continua sabendo quantos são depois do carimbo de hoje
	local function days7(): string
		w.sys.OnLoaded(w.player)
		local week = w.sys.State(w.player).Days
		return if week then week.Stamp .. ":" .. tostring(week.Open) else "nil"
	end
	t.eq(days7(), "nil", "no Natal a fila é a do Noel")
	-- uma semana inteira, com uma falta no meio
	w = world(save())
	local days, total = {}, 0
	for i, day in { 7, 8, 9, 13, 14, 15, 16, 17 } do
		w.now = at(day, 9)
		t.eq(w.sys.Card(w.player).Stamp, (i - 1) % 7, "quantos já tem antes do carimbo")
		t.eq(days7(), (i - 1) % 7 .. ":true", "a fila dos dias, antes")
		ok, got = w.sys.Take(w.player, "Card")
		t.eq(tostring(ok) .. got.stamp, "true" .. (i - 1) % 7 + 1, "carimba o próximo")
		t.eq(tostring(w.take("Card")) .. tostring(w.sys.Card(w.player)), "falsenil", "um por dia")
		t.eq(days7(), (i - 1) % 7 + 1 .. ":false", "e depois")
		table.insert(days, items(got.items))
		total += 1
	end
	local function secs(n: number): string
		return "Money=" .. Rules.Money(n, INCOME)
	end
	t.eq(table.concat(days, " | "), table.concat({ secs(120), "Banana=2", secs(180), "Smoke=2", secs(300), "Parts=10", secs(600) .. " Decoder=1/Raro", secs(120) }, " | "), "os sete prêmios, e o oitavo dia começa outro cartão")
	t.eq(w.profile.Data.Decoders.Raro .. ":" .. w.profile.Data.Parts, "1:10", "o decodificador e as peças entraram")
	t.eq(w.logs[total], "cartao_dia=1", "registra o número do carimbo")
	w.now = at(12, 9)
	t.eq(tostring(w.sys.Card(w.player)) .. tostring(w.take("Card")), "nilfalse", "relógio para trás não dá outro")
	for _, old in { "x", { Day = "ontem", Stamp = 0 / 0 }, { Day = 0, Stamp = 99 }, { Day = 0, Stamp = -4 } } :: { any } do
		w = world(save({ Card = old }))
		ok, got = w.sys.Take(w.player, "Card")
		t.eq(tostring(ok) .. got.stamp, "true1", "cartão estragado no save: começa outro")
	end

	---------------------------------------------------------------------
	-- sem o Init, os ganchos não fazem nada; e eles estão nos lugares
	---------------------------------------------------------------------
	Missions.Count({}, "Caixas", 1)
	t.eq(tostring(Missions.State({})) .. tostring(Missions.Card({})) .. tostring((Missions.Take({}, 1))), "nilnilfalse", "sem o Init")
	local function has(path: string, text: string)
		t.check(string.find(t.readFile("avenida/src/ServerScriptService/" .. path), text, 1, true) ~= nil, path .. " tem " .. text)
	end
	has("Game/Shops.luau", 'Registry.Missions.Count(player, "Caixas", 1)')
	has("Game/Museum.luau", 'Registry.Missions.Count(r.player, "Caixas", 1)')
	has("Game/Economy.luau", 'Registry.Missions.Count(player, "Melhorar", 1)')
	has("Game/Carry.luau", "Registry.Missions.Delivered(player, m, math.floor(m.Amount))")
	has("Game/Treadmill.luau", "Registry.Missions.Run(player, ran * twice)")
	has("Game/Police.luau", "Registry.Missions.Chased(set)")
	has("Game/Data.luau", "Missions = { Day = 0, List = {}, Kit = false }")
	has("Game/Data.luau", "Card = { Day = 0, Stamp = 0 }")
	has("Main.server.luau", '"Tutorial", "Missions"')
end
