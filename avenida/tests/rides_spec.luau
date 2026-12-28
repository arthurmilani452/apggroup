--[[
	Os VEÍCULOS DA CORRIDA (Config.Rides): as contas das taças (Shared/RideRules) e o servidor (Game/Rides.Make) com corpo, save e envios falsos.
	O corpo de verdade, no servidor do Roblox, é do tools/smoke/veiculos_check.py; o jeito de andar, do rides_moves_spec.
]]
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/RideRules")
	local pt, en = t.require("ReplicatedStorage/Shared/Strings").pt, t.require("ReplicatedStorage/Shared/Strings").en
	local C = Config.Rides
	local IDS = { "Bicicleta", "Patinete", "Rolima", "Hoverboard", "Carrinho", "Capivara" }

	-------------------------------------------------------------------
	-- os números combinados
	-------------------------------------------------------------------
	t.eq(table.concat(C.Order, " "), table.concat(IDS, " "), "os seis, do primeiro ao sonho")
	for i, cups in { 1, 3, 7, 12, 20, 30 } do
		t.eq(C.List[IDS[i]].Cups, cups, "taças: " .. IDS[i])
	end
	t.eq(R.Cups(1), 3, "primeiro lugar"); t.eq(R.Cups(2), 2, "pódio"); t.eq(R.Cups(3), 2, "pódio"); t.eq(R.Cups(4), 1, "chegou"); t.eq(R.Cups(12), 1)
	for _, junk in { 0, -1, 0 / 0, "1", false } :: { any } do
		t.eq(R.Cups(junk), 0, "lugar que não existe não dá taça")
	end
	t.eq(R.Cups(nil), 0, "não chegou: nada")
	-- cada um anda um pouco mais que o anterior, e nenhum passa do skate que se vende
	local last = 0
	for _, id in IDS do
		local bonus = R.Bonus(id)
		t.check(bonus > last and bonus >= 4 and bonus <= 8 and bonus < Config.Escape.Skate.Bonus, "a velocidade: " .. id)
		last = bonus
	end
	t.eq(R.Bonus("Skate"), 0, "o do skate é da fuga"); t.eq(R.Bonus("Foguete"), 0); t.eq(R.Bonus(nil), 0)
	-- do tamanho da pessoa: o boneco padrão fica com o do desenho, e ninguém ganha um gigante nem um de brinquedo
	t.eq(R.Scale(C.Feet), 1); t.check(R.Scale(C.Feet * 1.1) > 1.09 and R.Scale(C.Feet * 0.9) < 0.91, "o tamanho acompanha a perna")
	t.eq(R.Scale(20), C.Fit[2]); t.eq(R.Scale(0.1), C.Fit[1]); t.eq(R.Scale(0 / 0), 1)
	-- os textos e o modelo de cada um
	for _, id in IDS do
		for _, key in { "RIDE_" .. id, "RIDE_TO_" .. id, "RIDE_ON_" .. id } do
			t.check(pt[key] ~= nil and en[key] ~= nil, "falta o texto " .. key)
		end
		t.check(Config.Models[C.List[id].Model] ~= nil, "falta o modelo no Config.Models: " .. id)
	end

	-------------------------------------------------------------------
	-- as taças abrem, uma verdade só
	-------------------------------------------------------------------
	t.check(not R.Open(0, "Bicicleta") and R.Open(1, "Bicicleta"), "a primeira corrida já abre a bicicleta")
	t.check(R.Open(29, "Carrinho") and not R.Open(29, "Capivara") and R.Open(30, "Capivara"), "a capivara é no 30")
	t.check(not R.Open(99, "Foguete"), "o que não existe nunca abre")
	t.eq(table.concat(R.Fresh(0, 1), " "), "Bicicleta"); t.eq(table.concat(R.Fresh(0, 3), " "), "Bicicleta Patinete", "ganhou a primeira corrida: dois de uma vez")
	t.eq(#R.Fresh(1, 2), 0); t.eq(#R.Fresh(3, 3), 0); t.eq(table.concat(R.Fresh(28, 31), " "), "Capivara")
	local id, left = R.Next(0)
	t.eq(id, "Bicicleta"); t.eq(left, 1)
	id, left = R.Next(10)
	t.eq(id, "Hoverboard", "o próximo à vista"); t.eq(left, 2, "faltam 2 taças para o hoverboard")
	id, left = R.Next(30)
	t.eq(id, nil); t.eq(left, 0, "garagem completa")
	t.eq(R.Share(0), 0); t.eq(R.Share(5), 0.5, "de 3 a 7, com 5"); t.eq(R.Share(7), 0, "abriu: a barra recomeça"); t.eq(R.Share(30), 1)

	-- o save torto não derruba nada, e o que não existe sai dele
	for _, junk in { false, 7, "x", {}, { Cups = "3", Using = 9, Seen = 1 }, { Cups = -4, Using = "Foguete", Seen = { Foguete = true } }, { Cups = 0 / 0 }, { Cups = math.huge } } :: { any } do
		local save = R.Clean(junk)
		t.eq(save.Cups, 0); t.eq(save.Using, ""); t.eq(next(save.Seen), nil)
	end
	local save = R.Clean({ Cups = 7.9, Using = "Rolima", Seen = { Bicicleta = true, Patinete = 1 } })
	t.eq(save.Cups, 7); t.eq(save.Using, "Rolima"); t.eq(save.Seen.Bicicleta, true); t.eq(save.Seen.Patinete, nil)

	-- o estado que a tela recebe
	local state = R.State({ Cups = 5, Using = "Patinete", Seen = { Bicicleta = true } }, false)
	t.eq(state.Cups, 5); t.eq(state.Using, "Patinete"); t.eq(state.Next, "Rolima"); t.eq(state.Left, 2); t.eq(state.Share, 0.5)
	t.eq(#state.List, 7, "os seis e o skate")
	t.eq(state.List[1].Id, "Bicicleta"); t.eq(state.List[1].Cups, 1); t.eq(state.List[1].Open, true); t.eq(state.List[1].New, false)
	t.eq(state.List[2].New, true, "abriu e ainda não viu na garagem"); t.eq(state.List[3].Open, false); t.eq(state.List[3].New, false)
	t.eq(state.List[7].Id, "Skate", "o skate é mais um da garagem"); t.eq(state.List[7].Open, false)
	t.eq(R.State({ Cups = 5, Using = "Patinete", Seen = {} }, true).List[7].Open, true)

	-- quem é a vez da tecla
	t.eq(R.Key({ Cups = 0, Using = "", Seen = {} }, false, false), nil, "sem nada: a tecla é do skate, que manda comprar")
	t.eq(R.Key({ Cups = 0, Using = "", Seen = {} }, true, false), nil)
	t.eq(R.Key({ Cups = 5, Using = "Patinete", Seen = {} }, false, false), "Patinete")
	t.eq(R.Key({ Cups = 5, Using = "Patinete", Seen = {} }, true, false), "Patinete", "escolheu na garagem: vale o escolhido")
	t.eq(R.Key({ Cups = 5, Using = "Patinete", Seen = {} }, true, true), nil, "com o malote, o skate de quem tem continua valendo")
	t.eq(R.Key({ Cups = 5, Using = "Patinete", Seen = {} }, false, true), "Patinete", "sem skate: a tecla explica que é a pé")
	t.eq(R.Key({ Cups = 5, Using = "Skate", Seen = {} }, true, false), nil)
	t.eq(R.Key({ Cups = 5, Using = "Skate", Seen = {} }, false, false), "Patinete", "o skate acabou: volta para o melhor que ele tem")
	t.eq(R.Key({ Cups = 5, Using = "Capivara", Seen = {} }, false, false), "Patinete", "nunca um que não abriu")
	t.eq(R.Key({ Cups = 5, Using = "", Seen = {} }, true, false), nil, "nunca escolheu e tem o skate: o skate")

	-- onde não anda
	local street = { Same = true, Down = false, Bag = false, Base = false, Inside = false, Busy = false }
	local function look(field: string?, value: any): any
		local q = table.clone(street)
		if field then
			q[field] = value
		end
		return q
	end
	t.eq(R.Refuse(look()), nil, "na rua pode")
	t.eq(R.Refuse(look("Down", true)), "ESCAPE_KNOCKED"); t.eq(R.Refuse(look("Bag", true)), "RIDE_BAG"); t.eq(R.Refuse(look("Base", true)), "RIDE_NOT_HERE")
	t.eq(R.Refuse(look("Inside", true)), "RIDE_NOT_HERE"); t.eq(R.Refuse(look("Busy", true)), "RIDE_BUSY"); t.eq(R.Refuse(look("Same", false)), "RIDE_BUSY")
	t.eq(R.Off(look()), nil)
	t.eq(R.Off(look("Bag", true)), "bag"); t.eq(R.Off(look("Down", true)), "down"); t.eq(R.Off(look("Base", true)), "in"); t.eq(R.Off(look("Inside", true)), "in")
	t.eq(R.Off(look("Busy", true)), "busy"); t.eq(R.Off(look("Same", false)), "gone")
	for _, key in { "RIDE_BAG", "RIDE_NOT_HERE", "RIDE_BUSY", "RIDE_LOCKED", "SKATE_NONE", "RIDE_WAIT", "RIDE_FELL" } do
		t.check(pt[key] ~= nil and en[key] ~= nil, "falta o texto " .. key)
	end

	-------------------------------------------------------------------
	-- o servidor
	-------------------------------------------------------------------
	local warned = {}
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Rides = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Rides.luau"), {
		debugName = "Rides",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" or name == "RideModel" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function(...) table.insert(warned, table.concat({ ... }, " ")) end,
		}, { __index = getfenv() }) :: any,
	})()

	local function world(over: any?): any
		local w: any = { now = 100, skate = false, look = look(), on = nil, saves = { Cups = 0, Using = "", Seen = {} }, refresh = 0, pushes = 0, told = {}, shown = {}, sent = {}, logs = {}, mounts = 0, may = true, watch = true }
		for k, v in over or {} do
			w[k] = v
		end
		w.who = { UserId = 7 }
		w.sys = Rides.Make({
			Now = function() return w.now end,
			Save = function() return w.saves end,
			Skate = function() return w.skate end,
			Look = function() return w.look end,
			Mount = function(_, ride)
				if not w.may then
					return false
				end
				t.eq(w.on, nil, "dois veículos ao mesmo tempo")
				w.on, w.mounts = ride, w.mounts + 1
				return true
			end,
			Unmount = function() w.on = nil end,
			SkateOff = function() w.skateOff = true end,
			Refresh = function() w.refresh += 1 end,
			Push = function() w.pushes += 1 end,
			Tell = function(_, key, args, kind) table.insert(w.told, { key = key, args = args, kind = kind }) end,
			Show = function(_, kind, data) table.insert(w.shown, { kind = kind, data = data }) end,
			Scene = function(_, data) table.insert(w.sent, data) end,
			Watching = function() return w.watch end,
			Log = function(_, event, fields) table.insert(w.logs, { event = event, ride = fields.ride }) end,
		})
		return w
	end
	local function lastShown(w: any): string?
		return if #w.shown > 0 then w.shown[#w.shown].kind else nil
	end

	-- a primeira corrida da vida: uma taça, a bicicleta, a cena, e sai pedalando
	local w = world()
	local won = w.sys.Won(w.who, 5)
	t.eq(w.saves.Cups, 1, "a taça entra na hora, no save"); t.eq(won.Got, 1); t.eq(won.Cups, 1); t.eq(won.Id, "Bicicleta"); t.check(w.pushes > 0, "a tela fica sabendo")
	t.eq(#w.logs, 1); t.eq(w.logs[1].event, "veiculo"); t.eq(w.logs[1].ride, "Bicicleta")
	t.eq(#w.sent, 0, "a cena espera o pódio"); t.eq(w.on, nil)
	w.sys.Show(w.who)
	t.eq(#w.sent, 1); t.eq(w.sent[1].Id, "Bicicleta"); t.eq(w.sent[1].Got, 1); t.eq(w.sent[1].Cups, 1); t.eq(w.sent[1].Next, "Patinete"); t.eq(w.sent[1].Left, 2); t.eq(w.sent[1].Watch, true)
	t.eq(w.saves.Using, "Bicicleta", "o novo já fica escolhido")
	t.eq(w.skateOff, true, "de pé para a cena: o skate sai")
	w.now += C.Scene.Mount - 0.05
	w.sys.Step(w.now)
	t.eq(w.on, nil, "primeiro a caixa abre")
	w.now += 0.1
	w.sys.Step(w.now)
	t.check(C.Scene.Mount < C.Scene.Time and C.Scene.Time <= 3, "sobe ainda dentro da cena, e ela tem até três segundos")
	t.eq(w.on, "Bicicleta", "a caixa abriu: já está em cima"); t.eq(w.sys.On(w.who), "Bicicleta"); t.eq(w.sys.Bonus(w.who), R.Bonus("Bicicleta")); t.check(w.refresh > 0, "a velocidade nova")
	w.sys.Show(w.who)
	t.eq(#w.sent, 1, "a cena é uma vez só")

	-- ganhou a primeira corrida da vida: abrem dois, e a cena e a tecla são da bicicleta (o prometido é sair pedalando); o patinete vem junto, como novo
	w = world()
	won = w.sys.Won(w.who, 1)
	t.eq(w.saves.Cups, 3); t.eq(won.Id, "Bicicleta"); t.eq(table.concat(won.Also, " "), "Patinete"); t.eq(#w.logs, 2, "os dois contam")
	w.sys.Show(w.who)
	t.eq(w.sent[1].Id, "Bicicleta"); t.eq(table.concat(w.sent[1].Also, " "), "Patinete"); t.eq(w.sent[1].Next, "Rolima", "e o próximo é o que ainda falta")
	t.eq(w.saves.Using, "Bicicleta", "a tecla é dela")
	local garage = w.sys.State(w.who).List
	t.eq(garage[2].Id, "Patinete"); t.eq(garage[2].Open, true); t.eq(garage[2].New, true, "na garagem ele está com NOVO!")
	-- PULAR: a tela avisa, e ele sobe na hora
	t.eq((w.sys.Go(w.who)), true); t.eq(w.on, "Bicicleta")
	w.now += 10
	w.sys.Step(w.now)
	t.eq(w.mounts, 1, "uma vez só")
	t.eq((w.sys.Go(w.who)), false, "o pedido de subir só vale na cena")
	-- e da segunda corrida em diante é o que acabou de abrir
	w = world({ saves = { Cups = 1, Using = "Bicicleta", Seen = {} } })
	won = w.sys.Won(w.who, 1)
	t.eq(w.saves.Cups, 4); t.eq(won.Id, "Patinete"); t.eq(#won.Also, 0)
	w.sys.Show(w.who)
	t.eq(w.saves.Using, "Patinete")
	-- saiu do jogo antes do pódio da primeira: volta com a bicicleta
	w = world()
	w.sys.Won(w.who, 1)
	w.sys.OnPlayerRemoving(w.who)
	t.eq(w.saves.Using, "Bicicleta"); t.eq(w.saves.Cups, 3)

	-- não abriu nada: só o cartão das taças, com o próximo
	w = world({ saves = { Cups = 8, Using = "Rolima", Seen = {} } })
	won = w.sys.Won(w.who, 2)
	t.eq(won.Id, nil); t.eq(w.saves.Cups, 10); t.eq(#w.logs, 0)
	w.sys.Show(w.who)
	t.eq(w.sent[1].Id, nil); t.eq(w.sent[1].Next, "Hoverboard"); t.eq(w.sent[1].Left, 2); t.eq(w.sent[1].Got, 2)
	w.now += 10
	w.sys.Step(w.now)
	t.eq(w.on, nil, "sem veículo novo ninguém o põe em cima de nada")

	-- já andava no de antes quando o pódio acabou: desce dele, e a cena é do novo
	w = world({ saves = { Cups = 2, Using = "Bicicleta", Seen = {} } })
	w.sys.Won(w.who, 4)
	t.eq((w.sys.Toggle(w.who)), true); t.eq(w.on, "Bicicleta")
	w.sys.Show(w.who)
	t.eq(w.on, nil, "de pé, esperando a caixa"); t.eq(lastShown(w), "RideOff"); t.eq(w.sent[1].Id, "Patinete")
	w.now += C.Scene.Mount + 0.05
	w.sys.Step(w.now)
	t.eq(w.on, "Patinete"); t.eq(w.mounts, 2)

	-- longe do pódio, com malote ou caído: abre do mesmo jeito, sem mexer na câmera nem no corpo
	w = world({ watch = false })
	w.sys.Won(w.who, 4)
	w.sys.Show(w.who)
	t.eq(w.sent[1].Watch, false); t.eq(w.saves.Using, "Bicicleta")
	w.now += 10
	w.sys.Step(w.now)
	t.eq(w.on, nil)
	-- pegou o malote no meio da cena: não sobe
	w = world()
	w.sys.Won(w.who, 4)
	w.sys.Show(w.who)
	w.look = look("Bag", true)
	w.now += 10
	w.sys.Step(w.now)
	t.eq(w.on, nil)
	-- saiu do jogo antes do pódio: o veículo novo fica escolhido
	w = world()
	w.sys.Won(w.who, 4)
	w.sys.OnPlayerRemoving(w.who)
	t.eq(w.saves.Using, "Bicicleta"); t.eq(w.saves.Cups, 1)
	-- sem save (não carregou, já está saindo): nada
	w = world()
	w.saves = nil
	t.eq(w.sys.Won(w.who, 1), nil); w.sys.Show(w.who); t.eq(#w.sent, 0); t.eq(w.sys.State(w.who), nil); t.eq((w.sys.Use(w.who, "Bicicleta")), false)

	-- a garagem: escolher
	w = world({ saves = { Cups = 7, Using = "Rolima", Seen = {} } })
	local function use(value: any): any
		local _, why = w.sys.Use(w.who, value)
		return why
	end
	t.eq((w.sys.Use(w.who, "Bicicleta")), true); t.eq(w.saves.Using, "Bicicleta"); t.eq(w.on, "Bicicleta", "na rua, já aparece embaixo dele")
	t.eq((w.sys.Use(w.who, "Patinete")), true); t.eq(w.on, "Patinete", "trocou: um por vez"); t.eq(w.mounts, 2)
	t.eq((w.sys.Use(w.who, "Capivara")), false); t.eq(use("Capivara"), "RIDE_LOCKED"); t.eq(w.saves.Using, "Patinete", "o que não abriu não entra")
	t.eq(use("Skate"), "SKATE_NONE")
	for _, junk in { 1, "", "Foguete", {}, false } :: { any } do
		t.eq((w.sys.Use(w.who, junk)), false, "lixo no pedido")
	end
	t.eq((w.sys.Use(w.who, nil)), false)
	w.skate = true
	t.eq((w.sys.Use(w.who, "Skate")), true); t.eq(w.saves.Using, "Skate"); t.eq(w.on, nil, "escolheu o skate: o outro some"); t.eq(w.sys.Takes(w.who), false, "e a tecla é do skate")
	-- dentro da base só escolhe
	w = world({ saves = { Cups = 7, Using = "Rolima", Seen = {} }, look = look("Base", true) })
	t.eq((w.sys.Use(w.who, "Bicicleta")), true); t.eq(w.saves.Using, "Bicicleta"); t.eq(w.on, nil); t.eq(#w.told, 0, "sem bronca: escolher pode em qualquer lugar")
	-- viu a garagem: o NOVO! some
	w.sys.Seen(w.who)
	for _, item in w.sys.State(w.who).List do
		t.eq(item.New, false)
	end
	t.eq(w.saves.Seen.Rolima, true); t.eq(w.saves.Seen.Hoverboard, nil, "o que ainda não abriu não foi visto")

	-- a tecla: sobe e desce
	w = world({ saves = { Cups = 1, Using = "Bicicleta", Seen = {} } })
	t.eq(w.sys.Takes(w.who), true)
	t.eq((w.sys.Toggle(w.who)), true); t.eq(w.on, "Bicicleta"); t.eq(lastShown(w), "RideOn"); t.eq(w.shown[#w.shown].data.Ride, "Bicicleta")
	t.eq(w.sys.Takes(w.who), true, "em cima dele, a tecla continua dele")
	t.eq((w.sys.Toggle(w.who)), true); t.eq(w.on, nil); t.eq(lastShown(w), "RideOff"); t.eq(w.sys.Bonus(w.who), 0); t.eq(w.sys.On(w.who), nil)
	-- a dica sai uma vez por veículo, não a cada subida
	local hints = 0
	for _ = 1, 3 do
		w.sys.Toggle(w.who); w.sys.Toggle(w.who)
	end
	for _, item in w.told do
		hints += if item.key == "RIDE_ON_Bicicleta" then 1 else 0
	end
	t.eq(hints, 1)
	-- onde não pode, a tecla diz por quê
	for field, key in { Bag = "RIDE_BAG", Base = "RIDE_NOT_HERE", Inside = "RIDE_NOT_HERE", Down = "ESCAPE_KNOCKED", Busy = "RIDE_BUSY" } do
		w.look = look(field, true)
		local ok, why = w.sys.Toggle(w.who)
		t.eq(ok, false); t.eq(why, key)
		t.eq(w.on, nil)
	end
	-- o modelo não pôde nascer: não fica com a velocidade de graça
	w = world({ saves = { Cups = 1, Using = "Bicicleta", Seen = {} }, may = false })
	t.eq((w.sys.Toggle(w.who)), false); t.eq(w.sys.On(w.who), nil); t.eq(w.sys.Bonus(w.who), 0)

	-- pegou a mala, entrou na loja, na base, na roda-gigante, caiu: o laço tira
	for field, why in { Bag = "bag", Base = "in", Inside = "in", Busy = "busy", Down = "down" } do
		w = world({ saves = { Cups = 1, Using = "Bicicleta", Seen = {} } })
		w.sys.Toggle(w.who)
		local speeds = w.refresh
		w.look = look(field, true)
		w.sys.Step(w.now)
		t.eq(w.on, nil, field .. " não tirou o veículo"); t.eq(lastShown(w), "RideOff"); t.eq(w.shown[#w.shown].data.Why, why); t.check(w.refresh > speeds, "a velocidade volta")
		w.look = look()
		w.now += 60
		w.sys.Step(w.now)
		t.eq(w.on, nil, "não volta sozinho")
	end
	-- nasceu de novo: some calado (o corpo velho já se foi)
	w = world({ saves = { Cups = 1, Using = "Bicicleta", Seen = {} } })
	w.sys.Toggle(w.who)
	local before = #w.shown
	w.look = look("Same", false)
	w.sys.Step(w.now)
	t.eq(w.on, nil); t.eq(#w.shown, before); t.eq(w.sys.On(w.who), nil)

	-- levou um golpe: cai, e só sobe de novo depois do tombo
	w = world({ saves = { Cups = 1, Using = "Bicicleta", Seen = {} } })
	w.sys.Hit(w.who)
	t.eq(#w.shown, 0, "a pé, o golpe não é daqui")
	w.sys.Toggle(w.who)
	w.sys.Hit(w.who)
	t.eq(w.on, nil); t.eq(lastShown(w), "RideFall"); t.eq(w.told[#w.told].key, "RIDE_FELL"); t.eq(w.sys.Bonus(w.who), 0)
	local ok, why = w.sys.Toggle(w.who)
	t.eq(ok, false); t.eq(why, "RIDE_WAIT")
	w.now += C.FallTime + 0.01
	t.eq((w.sys.Toggle(w.who)), true)

	-- a corrida, a cadeia, o bueiro mandam descer
	w.sys.Off(w.who, true)
	t.eq(w.on, nil); t.eq(w.sys.On(w.who), nil)
	w.sys.Off(w.who, true) -- de novo não é erro
	-- desligado no Config: nem taça, nem veículo
	C.On = false
	w = world({ saves = { Cups = 4, Using = "Bicicleta", Seen = {} } })
	t.eq(w.sys.Won(w.who, 1), nil); t.eq(w.saves.Cups, 4); t.eq(w.sys.Takes(w.who), false); t.eq(w.sys.State(w.who), nil)
	C.On = true

	-- um envio que falha não tira a taça nem trava o resto
	w = world()
	local sys = Rides.Make({
		Now = function() return 1 end, Save = function() return w.saves end, Skate = function() return false end, Look = function() return look() end,
		Mount = function() error("sem corpo") end, Unmount = function() error("x") end, SkateOff = function() error("x") end, Refresh = function() error("x") end, Push = function() error("x") end,
		Tell = function() error("x") end, Show = function() error("x") end, Scene = function() error("x") end, Watching = function() error("x") end, Log = function() error("x") end,
	})
	t.eq(sys.Won(w.who, 1).Cups, 3); t.eq(w.saves.Cups, 3)
	sys.Show(w.who); t.eq((sys.Toggle(w.who)), false); sys.Off(w.who, true); sys.Step(99); sys.OnPlayerRemoving(w.who)
	t.check(#warned > 0, "avisou no Output")

	-------------------------------------------------------------------
	-- os ganchos nos outros sistemas (o texto do código: os módulos usam serviços do Roblox)
	-------------------------------------------------------------------
	local function has(path: string, piece: string, why: string)
		t.check(string.find(t.readFile("avenida/src/ServerScriptService/" .. path), piece, 1, true) ~= nil, why)
	end
	has("Game/Data.luau", 'Rides = { Cups = 0, Using = "", Seen = {} }', "o save novo tem os veículos")
	has("Game/Economy.luau", "Registry.Rides.State(player)", "o State leva a garagem")
	has("Game/Race.luau", "Registry.Rides.Won", "a chegada dá a taça"); has("Game/Race.luau", "Registry.Rides.Show", "a cena é depois do pódio")
	has("Game/Escape.luau", "Registry.Rides.Toggle", "a mesma tecla do skate"); has("Game/Escape.luau", "Registry.Rides.Hit", "o golpe derruba")
	has("Main.server.luau", '"Rides"', "o sistema liga sozinho"); has("Game/Remotes.luau", 'Remotes.Rides = make("RemoteFunction", "Rides")', "o remoto")
end
