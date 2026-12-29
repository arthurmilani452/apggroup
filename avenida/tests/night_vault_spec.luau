-- O cofre da noite: as contas (Shared/NightRules), o servidor (Game/NightVault, com perfil e envios de mentira) e onde ele entra no jogo.
return function(t)
	local N = t.require("ReplicatedStorage/Shared/NightRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local C = Config.NightVault
	local HOUR = 3600
	local T0 = 1798100000

	-- quanto vale ----------------------------------------------------------------------------------------------------
	t.eq(C.Hours, 8, "até 8 horas")
	local minutes = C.Hours * 60 * C.Share
	t.check(minutes >= 20 and minutes <= 30, "uma noite inteira vale de 20 a 30 minutos da máquina: " .. minutes)
	for level = 1, Config.Farm.MaxLevel do
		local income = Formulas.FarmIncome(level)
		local full = N.Full(C, income)
		t.check(math.abs(full - income * minutes * 60) <= 1, "nível " .. level .. ": 24 minutos da máquina")
		-- não atropela: nenhuma noite paga a última casa, e ela vale no máximo o que a máquina faz em meia hora
		if level < Config.Farm.MaxLevel then
			t.check(level < 7 or full < Config.Farm.Costs[level + 1], "nível " .. level .. ": do Ferro em diante, uma noite não paga o próximo nível")
		end
		t.check(full <= income * 1800, "nível " .. level .. ": no máximo meia hora de máquina")
	end

	-- os segundos que contam: só depois de o cofre da base encher ---------------------------------------------------------
	local income, cap = 2, 600 -- a base nova: enche em 5 minutos
	local function seconds(vault, away)
		return N.Seconds(C, vault, cap, income, T0, T0 + away)
	end
	t.eq(seconds(0, 4 * 60), 0, "o cofre da base ainda está enchendo")
	t.eq(seconds(0, 5 * 60 + 19 * 60), 0, "19 minutos depois de cheio: não vale um cartão")
	t.eq(seconds(0, 5 * 60 + 20 * 60), 20 * 60, "20 minutos depois de cheio: vale")
	t.eq(seconds(600, 20 * 60), 20 * 60, "saiu com o cofre cheio: conta desde a saída")
	t.eq(seconds(300, 2 * HOUR), 2 * HOUR - 150, "pela metade: conta depois que encheu")
	t.eq(seconds(900, HOUR), HOUR, "cofre acima do limite (casa trocada) não cria tempo a mais")
	t.eq(seconds(600, 8 * HOUR), 8 * HOUR, "a noite inteira")
	t.eq(seconds(600, 40 * HOUR), 8 * HOUR, "nunca mais que 8 horas")
	t.eq(seconds(600, 4000 * 24 * HOUR), 8 * HOUR, "nem com o relógio dez anos na frente")
	-- relógio estranho
	t.eq(N.Seconds(C, 0, cap, income, 0, T0), 0, "quem nunca saiu")
	t.eq(N.Seconds(C, 0, cap, income, nil, T0), 0, "sem o dia da saída")
	t.eq(N.Seconds(C, 0, cap, income, T0 + 99999, T0), 0, "saiu no futuro")
	t.eq(N.Seconds(C, 0, cap, income, -5, T0), 0, "dia negativo")
	t.eq(N.Seconds(C, 0, cap, income, 0 / 0, T0), 0, "NaN")
	t.eq(N.Seconds(C, 0, cap, income, T0, 0 / 0), 0, "agora NaN")
	t.eq(N.Seconds(C, 0, cap, income, T0, math.huge), 0, "agora infinito")
	t.eq(N.Seconds(C, 0, cap, 0, T0, T0 + 9 * HOUR), 0, "sem renda")
	t.eq(N.Seconds(C, 0 / 0, cap, income, T0, T0 + 9 * HOUR), 8 * HOUR, "cofre corrompido conta como vazio")

	-- somar ------------------------------------------------------------------------------------------------------------
	local function add(night, away, rate)
		return N.Add(C, night, away, rate or income)
	end
	local one = add(nil, 8 * HOUR)
	t.eq(one.Money, N.Full(C, income), "a noite inteira")
	t.eq(one.Money, income * 24 * 60, "24 minutos da máquina")
	t.eq(one.Away, 8 * HOUR, "8 horas")
	t.eq(add({ Money = 0, Away = 0 }, HOUR).Money, 360, "uma hora: $360")
	local two = add(add(nil, 3 * HOUR), 3 * HOUR)
	t.eq(two.Money, 2160, "duas ausências sem pegar: somam")
	t.eq(two.Away, 6 * HOUR, "e o tempo também")
	local many = one
	for _ = 1, 50 do
		many = add(many, 8 * HOUR)
	end
	t.eq(many.Money, one.Money, "sem pegar, nunca passa de uma noite inteira")
	t.eq(many.Away, 8 * HOUR, "nem de 8 horas")
	t.eq(add({ Money = 50000, Away = HOUR }, 8 * HOUR).Money, 50000, "o que esperava nunca diminui (a máquina ficou menor)")
	t.eq(add({ Money = 900, Away = HOUR }, 0).Money, 900, "voltou logo: o que esperava continua")
	t.eq(add({ Money = 1000, Away = HOUR }, 8 * HOUR, 20).Money, 20 * 1440, "máquina maior: até a noite inteira dela")
	for name, bad in { ["NaN"] = 0 / 0, infinito = math.huge, negativo = -500, texto = "900" } do
		t.eq(add({ Money = bad, Away = bad }, 0).Money, 0, "guardado " .. name .. ": vale 0")
		t.eq(add({ Money = bad, Away = bad }, HOUR).Money, 360, "guardado " .. name .. ": e a conta segue")
	end
	t.eq(add("lixo", HOUR).Money, 360, "campo que não é tabela")

	t.eq(N.Take({ Money = 360.9, Away = 1 }), 360, "dólares inteiros")
	t.eq(N.Take(nil), 0, "nada")
	t.eq(N.Take({ Money = 0 / 0 }), 0, "NaN não se pega")
	t.eq(N.Clock(8 * HOUR), "8h", "8h")
	t.eq(N.Clock(7 * HOUR + 40 * 60 + 12), "7h 40min", "horas e minutos")
	t.eq(N.Clock(HOUR + 5 * 60), "1h 05min", "com o zero")
	t.eq(N.Clock(25 * 60), "25min", "só minutos")
	t.eq(N.Clock(59 * 60 + 40), "1h", "arredonda")
	t.eq(N.Clock(nil), "0min", "torto")

	-- o servidor, com o perfil de mentira. A renda da máquina vem sempre do Config: ela pode mudar sem mexer aqui ---------------------
	local RATE = Formulas.FarmIncome(1)
	local CAP = RATE * 300 -- o cofre da base cheio em 5 minutos
	local NIGHT = math.floor(RATE * 24 * 60) -- a noite inteira: 24 minutos da máquina
	local luau = require("@lune/luau")
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local source = t.readFile("avenida/src/ServerScriptService/Game/NightVault.luau")
	local NightVault = luau.load(source, {
		debugName = "NightVault",
		environment = setmetatable({
			script = { Parent = { Registry = "Registry" } },
			game = { GetService = function() return { Shared = Shared } end },
			require = function(name) return if name == "Registry" then {} else t.require("ReplicatedStorage/Shared/" .. name) end,
			warn = function() end,
		} :: any, { __index = getfenv() } :: any),
	})()

	local function world(over)
		local w: any = { done = {}, allow = true, bonus = 1 }
		w.data = { Wallet = 100, Vault = 0, LastSeen = T0, Farm = 1, House = 1, Night = { Money = 0, Away = 0 } }
		w.profile = { Data = w.data, CanSave = true, Final = false }
		for k, v in over or {} do
			w.data[k] = v
		end
		w.system = NightVault.Make({
			Profile = function() return w.profile end,
			Allow = function() return w.allow end,
			Pay = function(_, amount) return amount * w.bonus end,
			Done = function(_, amount, away)
				table.insert(w.done, amount .. ":" .. away)
				if w.broken then error("caiu") end
			end,
		})
		function w.enter(now) w.system.OnLoaded("p", RATE, CAP, w.data.LastSeen, now) end
		function w.claim() local ok, amount = w.system.Claim("p") return tostring(ok) .. ":" .. tostring(amount) end
		return w
	end

	local w = world()
	w.enter(T0 + 8 * HOUR + 300)
	t.eq(w.data.Vault, 0, "o cofre da base é do Economy: aqui não muda")
	t.eq(w.data.Night.Money, NIGHT, "a noite no save")
	local state = w.system.State("p")
	t.eq(state and state.Money, NIGHT, "o State mostra")
	t.eq(state and state.Away, 8 * HOUR, "com o tempo")
	t.eq(w.claim(), "true:" .. NIGHT, "pega")
	t.eq(w.data.Wallet, 100 + NIGHT, "na carteira")
	t.eq(w.data.Night.Money, 0, "zerado")
	t.eq(table.concat(w.done, " "), NIGHT .. ":28800", "o depois, uma vez")
	t.eq(w.claim(), "false:nil", "de novo: nada")
	t.eq(w.data.Wallet, 100 + NIGHT, "e a carteira fica")
	t.eq(w.system.State("p"), nil, "sem cartão")

	-- dinheiro em dobro: o Roblox confirma o passe depois da entrada, e a noite inteira vale em dobro do mesmo jeito
	w = world()
	w.enter(T0 + 8 * HOUR + 300)
	w.bonus = 2
	local double = 2 * NIGHT
	t.eq(w.data.Night.Money, NIGHT, "espera sem o bônus")
	t.eq(w.system.State("p").Money, double, "a tela já mostra em dobro")
	t.eq(w.claim(), "true:" .. double, "e paga em dobro, uma vez")
	t.eq(w.data.Wallet .. " " .. w.done[1] .. " " .. w.claim(), (100 + double) .. " " .. double .. ":28800 false:nil", "na carteira e no ranking o que entrou")
	-- com a máquina já rendendo em dobro na entrada (a ficha limpa), o cofre da base enche no mesmo tempo e o bônus não entra duas vezes
	w = world()
	w.bonus = 2
	w.system.OnLoaded("p", 2 * RATE, 2 * CAP, T0, T0 + 8 * HOUR + 300)
	t.eq(w.claim(), "true:" .. double, "em dobro uma vez só")

	-- o "depois" que falha não desfaz nem repete
	w = world({ Night = { Money = 500, Away = HOUR } })
	w.broken = true
	t.eq(w.claim() .. " " .. w.claim(), "true:500 false:nil", "paga uma vez mesmo se o placar cair")
	t.eq(w.data.Wallet, 600, "uma vez")

	-- quem não pega: a taxa, sem perfil, só-leitura e saindo (o dinheiro fica guardado)
	w = world({ Night = { Money = 500, Away = HOUR } })
	w.allow = false
	t.eq(w.claim(), "false:nil", "a taxa")
	w.allow = true
	w.profile.CanSave = false
	t.eq(w.claim(), "false:nil", "só-leitura")
	t.eq(w.system.State("p"), nil, "só-leitura: nem mostra")
	w.profile.CanSave, w.profile.Final = true, true
	t.eq(w.claim(), "false:nil", "saindo")
	w.profile.Final = false
	t.eq(w.data.Night.Money, 500, "continua esperando")
	t.eq(w.data.Wallet, 100, "e a carteira igual")
	w.profile = nil
	t.eq(w.claim(), "false:nil", "sem perfil")
	t.eq(w.system.State("p"), nil, "sem perfil, sem State")
	w.enter(T0 + 9 * HOUR)

	-- save antigo (sem o campo) e campo estragado
	w = world()
	w.data.Night = nil
	t.eq(w.system.State("p"), nil, "save antigo: nada")
	t.eq(w.claim(), "false:nil", "save antigo: nada para pegar")
	w.enter(T0 + 2 * HOUR + 300)
	t.eq(w.data.Night.Money, NIGHT / 4, "save antigo: junta na primeira volta")
	w = world({ Night = { Money = 0 / 0, Away = -1 } })
	t.eq(w.claim(), "false:nil", "NaN não vai para a carteira")
	t.eq(w.data.Wallet, 100, "a carteira não vira NaN")

	-- entrar de novo sem ter salvado refaz a mesma conta em cima do mesmo save: não multiplica
	w = world()
	w.enter(T0 + 8 * HOUR + 300)
	local first = w.data.Night.Money
	w = world()
	w.enter(T0 + 8 * HOUR + 400)
	t.eq(w.data.Night.Money, first, "o servidor caiu antes de salvar: a mesma noite, uma vez")

	-- onde entra no jogo --------------------------------------------------------------------------------------------------
	local function code(path)
		return (string.gsub(t.readFile("avenida/src/ServerScriptService/" .. path), "%-%-[^\n]*", ""))
	end
	local economy = code("Game/Economy.luau")
	local load = string.match(economy, "function Economy%.OnLoaded.-\nend\n")
	local at, fill, seen = string.find(load, "NightVault.OnLoaded", 1, true), string.find(load, "data.Vault = Formulas.OfflineVault", 1, true), string.find(load, "data.LastSeen = now", 1, true)
	t.check(at ~= nil and at < fill and fill < seen, "a noite conta antes de o cofre encher e de o LastSeen mudar")
	t.check(string.find(code("Game/Data.luau"), "Night = { Money = 0, Away = 0 }", 1, true) ~= nil, "o campo novo tem padrão no save")
	t.check(string.find(code("Main.server.luau"), '"NightVault"', 1, true) ~= nil, "o Main liga o NightVault")
	t.check(string.find(code("Game/Invasion.luau"), "Night", 1, true) == nil, "a invasão não conhece o cofre da noite")
end
