-- Os presentes por tempo de jogo no servidor (Game/Gifts.Make) com relógio, perfil e envios falsos: paga uma vez só, quem cai continua de onde parou, a
-- virada do dia, quem ainda está no tutorial, e quem não pode receber.
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local G = Config.Gifts
	local DAY = 86400
	local noon = 20000 * DAY + 15 * 3600

	local warned = {}
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local Gifts = luau.load(t.readFile("avenida/src/ServerScriptService/Game/Gifts.luau"), {
		debugName = "Gifts",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function(...) table.insert(warned, table.concat({ ... }, " ")) end,
		}, { __index = getfenv() }) :: any,
	})()

	local function world(over: any?): any
		local w: any = { now = noon, played = 1000, allow = true, shown = true, sent = {}, pushes = 0, earned = 0, logs = {} }
		w.data = {
			Wallet = 0, Farm = 3, Parts = 0, Escape = { Smoke = 0, Banana = 0, Skate = false }, Decoders = { Comum = 0, Raro = 0, Epico = 0 }, Tutorial = Config.Tutorial.Steps + 1,
			Gifts = { Day = 0, Base = 0, Got = 0, Count = 0 }, Looks = { Cookies = 0, Own = {}, On = "" },
		}
		w.profile = { Data = w.data, CanSave = true, Final = false }
		for k, v in over or {} do
			w[k] = v
		end
		w.who = {}
		w.sys = Gifts.Make({
			Now = function() return w.now end,
			Profile = function() return w.profile end,
			Played = function() return w.played end,
			Ready = function() return w.shown end,
			Allow = function() return w.allow end,
			Send = function(_, kind, data) table.insert(w.sent, { kind = kind, data = data }) end,
			Push = function() w.pushes += 1 end,
			Earned = function(_, money) w.earned += money end,
			Log = function(_, event, value) table.insert(w.logs, { event, value }) end,
		})
		function w.pass(seconds: number) -- jogando
			w.now += seconds
			w.played += seconds
			w.sys.Tick({ w.who })
		end
		return w
	end
	local income = Formulas.FarmIncome(3)

	-- entra e joga: o primeiro sai em dois minutos
	local w = world()
	w.sys.OnLoaded(w.who)
	t.eq(w.data.Gifts.Base, 1000, "o dia dele começa agora")
	t.eq(w.data.Wallet, 0, "sem nada de graça")
	t.eq((w.sys.Take(w.who, 1)), false, "ainda não abriu")
	w.pass(120)
	local ok, got = w.sys.Take(w.who, 1)
	t.eq(ok, true, "abriu")
	t.eq(got.items[1].amount, G.List[1].Seconds * income, "pela renda dele")
	t.eq(w.data.Wallet, G.List[1].Seconds * income, "na carteira")
	t.eq(w.earned, w.data.Wallet, "e no placar da semana")
	t.eq(w.logs[1][1], G.Event, "registrado")
	t.eq((w.sys.Take(w.who, 1)), false, "o mesmo não sai duas vezes")
	t.eq(w.data.Wallet, G.List[1].Seconds * income, "nem paga")

	-- o relógio da tela pode estar um tiquinho na frente do do servidor: quem toca bem na hora em que abriu não ouve um "ainda não"
	do
		local q = world()
		q.sys.OnLoaded(q.who)
		q.pass(G.List[1].At - G.Grace - 1)
		t.eq((q.sys.Take(q.who, 1)), false, "antes da folga, não")
		q.pass(1)
		t.eq((q.sys.Take(q.who, 1)), true, "na folga, já vale")
	end

	-- a tela sabe quanto ele jogou hoje
	local state = w.sys.State(w.who)
	t.eq(w.now - state.Since, 120, "dois minutos de jogo hoje")
	t.eq(state.Got, 1, "o primeiro já foi")
	t.eq(state.Income, income, "para escrever o valor nas etiquetas")
	t.check(state.Turn > w.now and state.Turn - w.now <= DAY, "a hora da virada")

	-- caiu, ficou uma hora fora e voltou: continua de onde parou
	w.now += 3600
	w.sys.OnLoaded(w.who)
	t.eq(w.data.Gifts.Base, 1000, "o mesmo dia")
	t.eq((w.sys.Take(w.who, 2)), false, "o tempo fora não abre presente")
	t.eq(w.now - w.sys.State(w.who).Since, 120, "a tela continua nos dois minutos")
	w.pass(120)
	t.eq((w.sys.Take(w.who, 2)), true, "mais dois minutos jogados e sai o segundo")

	-- a taxa de pedidos, os pedidos tortos
	w.allow = false
	w.pass(120)
	t.eq((w.sys.Take(w.who, 3)), false, "pedidos demais: espera")
	w.allow = true
	for _, wrong in { 0, 13, 2.5, "3", {}, 0 / 0 } :: { any } do
		t.eq((w.sys.Take(w.who, wrong)), false, "pedido torto não vale: " .. tostring(wrong))
	end
	t.eq((w.sys.Take(w.who, 3)), true, "o terceiro")
	t.eq(w.data.Looks.Cookies, 1, "o biscoito de ouro ficou guardado")

	-- a virada do dia: o quarto estava pronto e entra sozinho; a pessoa fica sabendo uma vez
	w.pass(200)
	local money = w.data.Wallet
	w.now += DAY
	w.shown = false
	w.sys.Tick({ w.who })
	t.eq(w.data.Wallet, money + G.List[4].Seconds * income, "o de ontem não se perde")
	t.eq(#w.sent, 0, "sem personagem ainda não avisa")
	w.shown = true
	w.sys.Tick({ w.who })
	t.eq(w.sent[1].kind, "GiftLate", "agora sim")
	t.eq(w.sent[1].data.items[1].amount, G.List[4].Seconds * income, "com o que entrou")
	w.sys.Tick({ w.who })
	t.eq(#w.sent, 1, "uma vez só")
	t.eq(w.data.Gifts.Got, 0, "e doze novos esperando")
	t.eq(w.data.Gifts.Count, 4, "quatro na vida")
	t.eq((w.sys.Take(w.who, 1)), false, "que abrem com o tempo de hoje")

	-- virou o dia com o dedo no botão: o pedido vale para os de hoje, e o de ontem entra
	w = world()
	w.sys.OnLoaded(w.who)
	w.played += 130
	w.now += DAY
	money = w.data.Wallet
	local yes, why = w.sys.Take(w.who, 1)
	t.eq(yes, false, "o de hoje ainda não abriu")
	t.eq(why, "LATE", "e a tela sabe que não foi erro: o aviso do pombo já vem")
	t.eq(w.data.Wallet, money + G.List[1].Seconds * income, "mas o de ontem entrou, uma vez")
	w.sys.Tick({ w.who })
	t.eq(w.sent[1].kind, "GiftLate", "o aviso")
	t.eq(select(2, w.sys.Take(w.who, 1)), nil, "avisado: daí em diante, um \"não\" é só um não")

	-- no tutorial: o tempo já conta, mas ele só vê e pega depois
	w = world()
	w.data.Tutorial = 1
	w.sys.OnLoaded(w.who)
	w.pass(150)
	t.eq(w.sys.State(w.who), nil, "a tela ainda não tem o botão")
	t.eq((w.sys.Take(w.who, 1)), false, "nem dá para pegar")
	w.data.Tutorial = Config.Tutorial.Steps + 1
	t.eq((w.sys.Take(w.who, 1)), true, "acabou o tutorial: o primeiro já estava esperando")

	-- quem não pode receber: sem save, só-leitura ou saindo
	for _, profile in { false, { CanSave = false, Final = false }, { CanSave = true, Final = true } } :: { any } do
		w = world()
		w.sys.OnLoaded(w.who)
		w.played += 130
		local data = w.data
		w.profile = if profile then { Data = data, CanSave = profile.CanSave, Final = profile.Final } else nil
		t.eq((w.sys.Take(w.who, 1)), false, "não paga o que se perderia")
		t.eq(data.Wallet, 0, "nada mudou")
		t.eq(w.sys.State(w.who), nil, "nem mostra")
	end

	-- um erro num envio não desfaz o prêmio nem o dá de novo
	w = world()
	w.sys = Gifts.Make({
		Now = function() return w.now end, Profile = function() return w.profile end, Played = function() return w.played end, Ready = function() return true end,
		Allow = function() return true end, Send = function() error("sem rede") end, Push = function() error("sem rede") end, Earned = function() error("sem placar") end,
		Log = function() error("sem registro") end,
	})
	w.sys.OnLoaded(w.who)
	w.played += 130
	t.eq((w.sys.Take(w.who, 1)), true, "pagou")
	t.eq((w.sys.Take(w.who, 1)), false, "e não paga outra vez")
	t.check(#warned > 0, "só avisa no registro do servidor")

	-- save antigo, sem os campos
	w = world()
	w.data.Gifts, w.data.Looks = nil, nil
	w.sys.OnLoaded(w.who)
	w.played += 400
	t.eq((w.sys.Take(w.who, 3)), true, "funciona no save antigo")
	t.eq(w.data.Looks.Cookies, 1, "e guarda o biscoito")
end
