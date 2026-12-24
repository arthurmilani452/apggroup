-- Ficha limpa, o renascer (Shared/RebirthRules e Game/Rebirth): o que volta ao começo, o que fica, o bônus, o tempo do carimbo e, com o Data de
-- verdade em cima de um DataStore de mentira, a troca que é inteira ou não é.
return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Formulas = t.require("ReplicatedStorage/Shared/Formulas")
	local R = t.require("ReplicatedStorage/Shared/RebirthRules")
	local luau = require("@lune/luau")
	local C = Config.Rebirth

	t.eq(C.Enabled, false, "desligada até o dono aprovar as regras")

	-- as peças da regra ---------------------------------------------------------------------------------------------------
	t.eq(#C.Price, C.Max, "um preço por vez")
	t.eq(#C.Pieces, C.Max, "uma peça de ouro por vez")
	for i = 2, C.Max do
		t.check(C.Price[i] >= 2 * C.Price[i - 1], "a " .. i .. "ª custa pelo menos o dobro da anterior")
	end
	for kind, need in C.Need do
		t.eq(Formulas.UpgradeCost(kind, need + 1), nil, kind .. ": a ficha pede o topo do que está à venda hoje")
		t.check(Formulas.UpgradeCost(kind, need) ~= nil, kind .. ": e o topo dá para comprar")
	end

	local function deep(v)
		if type(v) ~= "table" then
			return v
		end
		local out = {}
		for k, x in v do
			out[k] = deep(x)
		end
		return out
	end
	-- nil se são iguais por dentro; senão o caminho da primeira diferença
	local function differs(a, b, at)
		at = at or "save"
		if type(a) ~= "table" or type(b) ~= "table" then
			return if a == b then nil else at .. " (" .. tostring(a) .. " e " .. tostring(b) .. ")"
		end
		for k, x in a do
			local bad = differs(x, b[k], at .. "." .. tostring(k))
			if bad then
				return bad
			end
		end
		for k in b do
			if a[k] == nil then
				return at .. "." .. tostring(k) .. " sobrando"
			end
		end
		return nil
	end

	-- o Data de verdade, com relógio e DataStore de mentira -----------------------------------------------------------------
	local Shared = setmetatable({}, { __index = function(_, name) return name end })
	local function load(path, env)
		env.game = env.game or { GetService = function() return { Shared = Shared } end }
		env.require = function(name)
			return if name == "Registry" then {} elseif name == "Locale" then { T = function(key) return key end } else t.require("ReplicatedStorage/Shared/" .. name)
		end
		return luau.load(t.readFile("avenida/src/ServerScriptService/Game/" .. path .. ".luau"), { debugName = path, environment = setmetatable(env, { __index = getfenv() } :: any) })()
	end
	local docs -- o que está gravado no Roblox: sobra de um servidor para o outro
	local function server(job)
		local w: any = { now = 5000, down = 0, later = {}, kicked = false }
		local store = {
			UpdateAsync = function(_, key, fn)
				local hook = w.hook
				w.hook = nil
				if hook then
					hook() -- o que acontece enquanto a rede não responde
				end
				if w.down > 0 then
					w.down -= 1
					error("DataStore fora do ar")
				end
				local new = fn(deep(docs[key]))
				if new ~= nil then
					docs[key] = deep(new)
				end
			end,
		}
		local services = { DataStoreService = { GetDataStore = function() return store end }, ReplicatedStorage = { Shared = Shared }, RunService = { IsStudio = function() return false end } }
		w.Data = load("Data", {
			script = { Parent = {} },
			game = { JobId = job, GetService = function(_, name) return services[name] end },
			os = setmetatable({ time = function() return w.now end }, { __index = os }),
			task = { wait = function(s) w.now += s or 0.03 return s or 0.03 end },
			warn = function() end,
		})
		w.player = { UserId = 7, Name = "Teste", Parent = true, Kick = function() w.kicked = true end }
		w.clock, w.why, w.allow, w.done = 100, nil, true, {}
		local Rebirth = load("Rebirth", { script = { Parent = { Registry = "Registry" } }, warn = function() end })
		Rebirth.Warn = function() w.warned = (w.warned or 0) + 1 end
		w.system = Rebirth.Make({
			Clock = function() return w.clock end,
			Profile = function(player) return w.Data.Get(player) end,
			Default = function() return w.Data.Default() end,
			Allow = function() return w.allow end,
			Block = function() return w.why end,
			Done = function(player, count)
				table.insert(w.done, count)
				table.insert(w.later, function() w.Data.Save(player) end) -- o task.spawn do jogo
				if w.broken then
					error("a base não quis refazer")
				end
			end,
		})
		function w.flush()
			local list = w.later
			w.later = {}
			for _, fn in list do
				fn()
			end
		end
		function w.hold(seconds)
			local ok, why = w.system.Start(w.player)
			if not ok then
				return ok, why
			end
			w.clock += seconds or C.Hold
			return w.system.Stamp(w.player)
		end
		return w
	end

	-- quem tem tudo, com todo campo do save mexido
	local function rich(w, over)
		local data = w.Data.Default()
		data.Wallet, data.Vault, data.LastSeen = 1234567, 890.5, 4000
		data.House, data.Fence, data.Farm, data.MintLook = 4, 3, 10, 12
		data.Treadmill = { Tier = 4, Level = 63, Bar = 11.5 }
		data.Stamina = 7
		data.Pistons = { Ferro = 3, Aco = 2, Blindado = 4 }
		data.Decoders = { Comum = 5, Raro = 2, Epico = 1 }
		data.Parts = 37
		data.Blueprints = { PeDeCabra = true, Pistola = true }
		data.Weapons = { Soco = 1, Chinelo = 3, TacoMadeira = 2, Pistola = 1 }
		data.Escape = { Smoke = 4, Banana = 6, Skate = true }
		data.PlayTime, data.ProtectedUntil, data.ShieldUntil = 90000, 12, 34
		data.Tutorial, data.Trail = 99, 255
		data.Stats = { Robberies = 400, Invasions = 12, Loot = 350, Delivered = 377, InvasionTries = 20, FirstHeistLogged = true, FirstInvasionLogged = true, ShopsRobbed = { Pastelaria = 40, Joalheria = 9 } }
		data.Week = { Key = "2026-52", Earned = 5550000 }
		data.Store = { Style = "Neon", Owed = 2, Receipts = { "r1", "r2" } }
		data.Natal = { Day = 24, Count = 6 }
		data.Trophies = { Items = { Coxinha = 1, Coroa = 3 }, Paid = { ["1"] = true } }
		data.Night = { Money = 777, Away = 3600 }
		data.OutraFrente = { Coisa = { 1, 2, 3 } } -- um campo que ainda não existe hoje (o cartão das missões, por exemplo)
		for k, v in over or {} do
			data[k] = v
		end
		return data
	end
	local KEPT = { SaveSeq = true, LastSeen = true, PlayTime = true, Session = true } -- os que todo save muda
	-- "velha", "nova" ou o que está misturado
	local function which(doc, before, default)
		doc = deep(doc)
		local old, new = deep(before), deep(before)
		for _, key in R.Reset do
			new[key] = deep(default[key])
		end
		new.Rebirth = { Count = before.Rebirth.Count + 1, Left = before.Rebirth.Left + math.floor(before.Wallet + before.Vault) }
		for key in KEPT do
			doc[key], old[key], new[key] = nil, nil, nil
		end
		local a, b = differs(doc, old), differs(doc, new)
		return if a == nil then "velha" elseif b == nil then "nova" else "MISTURADA: " .. b
	end
	local function join(w, data)
		if data then
			docs = { u_7 = deep(data) }
		end
		w.Data.Load(w.player)
		return w.Data.Get(w.player).Data
	end

	-- desligada -----------------------------------------------------------------------------------------------------------
	docs = {}
	local w = server("A")
	local data = join(w, rich(w))
	local before = deep(data)
	local ok, why = w.hold()
	t.eq(ok, false, "desligada: não carimba")
	t.eq(why, "REBIRTH_OFF", "e diz por quê")
	t.eq(differs(data, before), nil, "desligada: nada muda")
	t.eq(w.system.State(w.player), nil, "desligada: a tela nem fica sabendo")
	t.eq(R.Times(3), 1, "desligada: ninguém ganha bônus")

	C.Enabled = true

	-- as contas -------------------------------------------------------------------------------------------------------------
	t.eq(R.Count(nil), 0, "sem save")
	t.eq(R.Count({}), 0, "save antigo, sem o campo")
	t.eq(R.Count({ Rebirth = { Count = 0 / 0 } }), 0, "NaN")
	t.eq(R.Count({ Rebirth = { Count = 99 } }), C.Max, "nunca passa do máximo")
	t.eq(R.Count({ Rebirth = { Count = -3 } }), 0, "nem fica negativo")
	t.eq(R.Times(0), 1, "ficha suja: nada a mais")
	t.eq(R.Times(1), 1.25, "+25% na primeira")
	t.eq(R.Times(5), 2.25, "+125% na quinta")
	t.eq(R.Times(50), 2.25, "e para por aí")
	t.eq(R.Price(0), C.Price[1], "o preço da primeira")
	t.eq(R.Price(C.Max), nil, "depois da última não tem")
	local steps = R.Steps({ House = 4, Fence = 1, Farm = 22, Wallet = 500 })
	t.eq(#steps, 4, "casa, cercado, máquina e dinheiro")
	t.eq(steps[1].Ok, true, "a casa está pronta")
	t.eq(steps[2].Ok, false, "o cercado não")
	t.eq(steps[2].Have .. "/" .. steps[2].Need, "1/3", "1 de 3")
	t.eq(steps[3].Have, 10, "a conta da máquina para no que pede")
	t.eq(steps[4].Have, 500, "o dinheiro que tem")
	for _, case in {
		{ "REBIRTH_NEED", { House = 3 } }, { "REBIRTH_NEED", { Fence = 2 } }, { "REBIRTH_NEED", { Farm = 9 } }, { "NO_MONEY", { Wallet = C.Price[1] - 1 } },
		{ "REBIRTH_MAX", { Rebirth = { Count = C.Max, Left = 0 } } }, { "NO_MONEY", { Rebirth = { Count = 1, Left = 0 } } },
	} do
		w = server("A")
		data = join(w, rich(w, case[2]))
		before = deep(data)
		ok, why = w.hold()
		t.eq(tostring(ok) .. " " .. tostring(why), "false " .. case[1], "falta alguma coisa: " .. case[1])
		t.eq(differs(data, before), nil, "e nada muda")
		t.eq(#w.done, 0, "e nada é avisado")
	end

	-- o carimbo -------------------------------------------------------------------------------------------------------------
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	t.eq(select(2, w.system.Stamp(w.player)), "REBIRTH_HOLD", "carimbar sem segurar não vale")
	t.eq(select(2, w.hold(C.Hold * C.Slack - 0.05)), "REBIRTH_HOLD", "soltou cedo")
	t.eq(select(2, w.hold(C.Ask + 1)), "REBIRTH_HOLD", "um pedido esquecido caduca")
	w.why = "GO_HOME"
	t.eq(select(2, w.hold()), "GO_HOME", "fora da base não começa")
	w.why = nil
	t.eq(w.system.Start(w.player), true, "começou a segurar")
	w.clock += C.Hold
	w.why = "REBIRTH_CARRY"
	t.eq(select(2, w.system.Stamp(w.player)), "REBIRTH_CARRY", "pegou um roubo no meio: confere de novo no fim")
	w.why = nil
	t.eq(select(2, w.system.Stamp(w.player)), "REBIRTH_HOLD", "e o começo já foi gasto")
	w.allow = false
	t.eq(select(2, w.hold()), "REBIRTH_NOT_NOW", "pedidos demais")
	w.allow = true
	t.eq(w.system.Start(w.player), true, "começou de novo")
	w.system.OnPlayerRemoving(w.player)
	w.clock += C.Hold
	t.eq(select(2, w.system.Stamp(w.player)), "REBIRTH_HOLD", "saiu segurando: não vale")
	t.eq(differs(data, before), nil, "até aqui, nada mudou no save")
	t.eq(#w.done, 0, "nem foi avisado")

	-- valeu: tudo que recomeça, recomeça; o resto fica igualzinho ---------------------------------------------------------------
	local count
	ok, why, count = w.hold()
	t.eq(ok, true, "carimbou")
	t.eq(count, 1, "a primeira")
	t.eq(which(data, before, w.Data.Default()), "nova", "o save é o do começo, com tudo que fica")
	t.eq(data.Wallet, 0, "sem dinheiro na mão")
	t.eq(data.Treadmill.Level, 63, "a esteira fica")
	t.eq(data.Store.Style, "Neon", "o que é da loja de Robux fica")
	t.eq(data.Trophies.Items.Coroa, 3, "a estante fica")
	t.eq(data.Week.Earned, 5550000, "a semana do ranking fica")
	t.eq(data.Natal.Count, 6, "o presente do Natal fica")
	t.eq(data.OutraFrente.Coisa[3], 3, "e um campo novo, como o das missões, também")
	t.eq(data.Rebirth.Left, 1234567 + 890, "e o painel dos mais ricos conta o que ficou para trás")
	t.eq(w.system.Times(w.player), 1.25, "o bônus já vale")
	t.eq(w.system.State(w.player).Count, 1, "e vai para a tela")
	t.eq(table.concat(w.done, " "), "1", "um aviso só")
	t.eq(select(2, w.hold()), "REBIRTH_NEED", "de novo: falta tudo")
	-- o começo de um não é a tabela do outro
	data.Pistons.Ferro = 9
	t.eq(w.Data.Default().Pistons.Ferro, 0, "o save do começo não é mexido")

	-- o que está gravado é a ficha velha inteira ou a nova inteira ---------------------------------------------------------------
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	t.eq(which(docs.u_7, before, w.Data.Default()), "velha", "gravado: a velha")
	t.eq(w.hold(), true, "carimbou")
	t.eq(which(docs.u_7, before, w.Data.Default()), "velha", "o servidor cai antes de gravar: a velha está inteira")
	docs.u_7.Session = nil -- a trava do servidor que caiu, depois de vencer
	local back = join(server("B"))
	t.eq(which(back, before, w.Data.Default()), "velha", "e volta com tudo que tinha")
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	w.hold()
	w.flush()
	t.eq(which(docs.u_7, before, w.Data.Default()), "nova", "gravou: a nova está inteira")
	-- um save já a caminho quando ela carimba
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	w.hook = function()
		t.eq(w.hold(), true, "carimbou com outro save no meio da rede")
	end
	t.eq(w.Data.Save(w.player), true, "o save que já ia")
	t.eq(which(docs.u_7, before, w.Data.Default()), "velha", "leva a velha inteira, nunca uma mistura")
	w.flush()
	t.eq(which(docs.u_7, before, w.Data.Default()), "nova", "e o seguinte, a nova inteira")
	-- carimba e sai na hora: a saída espera e grava a nova
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	w.hold()
	w.system.OnPlayerRemoving(w.player)
	t.eq(w.Data.Save(w.player, true), true, "o save da saída")
	w.flush()
	t.eq(which(docs.u_7, before, w.Data.Default()), "nova", "saiu logo depois: a nova")
	t.eq(docs.u_7.Session, nil, "e a trava soltou")
	t.eq(select(2, w.hold()), "REBIRTH_NOT_NOW", "saindo: não começa outra")
	-- o DataStore fora do ar o tempo todo
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	w.down = 999
	t.eq(w.hold(), true, "carimbou com o DataStore caído")
	w.flush()
	t.eq(w.Data.Save(w.player, true), false, "nada gravou")
	t.eq(which(docs.u_7, before, w.Data.Default()), "velha", "a velha está inteira: ninguém perdeu nada")
	-- entrou sem carregar (só-leitura)
	w = server("A")
	w.down = 999
	w.Data.Load(w.player)
	t.eq(select(2, w.hold()), "REBIRTH_NOT_NOW", "sem save, sem ficha limpa")
	-- a base que não refaz não desfaz nem repete
	w = server("A")
	data = join(w, rich(w))
	before = deep(data)
	w.broken = true
	t.eq(w.hold(), true, "vale mesmo se o depois quebrar")
	t.eq(w.warned, 1, "e avisa")
	t.eq(which(data, before, w.Data.Default()), "nova", "inteira")
	-- um erro na conta não encosta no save
	data = rich(w)
	before = deep(data)
	local broken = w.Data.Default()
	broken.Pistons = nil
	t.eq(pcall(R.Apply, data, broken), false, "faltou um campo no save do começo: dá erro")
	t.eq(differs(data, before), nil, "antes de escrever qualquer coisa")

	-- as cinco, uma atrás da outra ---------------------------------------------------------------------------------------------
	w = server("A")
	data = join(w, rich(w))
	local left = 0
	for i = 1, C.Max do
		data.House, data.Fence, data.Farm, data.Wallet, data.Vault = 4, 3, 10, C.Price[i] + i, 0
		left += C.Price[i] + i
		ok, why, count = w.hold()
		t.eq(count, i, "a " .. i .. "ª")
		t.eq(data.Wallet + data.Pistons.Aco, 0, "zerou de novo")
	end
	t.eq(data.Rebirth.Left, left, "tudo que ficou para trás")
	data.House, data.Fence, data.Farm, data.Wallet = 4, 3, 10, 1e12
	t.eq(select(2, w.hold()), "REBIRTH_MAX", "a sexta não existe")
	t.eq(data.Wallet, 1e12, "e não cobra")

	-- mil saves sorteados: o que não está na lista nunca muda ------------------------------------------------------------------------
	local rng = 12345
	local function random(n)
		rng = (rng * 1103515245 + 12345) % 2147483648
		return rng % n
	end
	local default = w.Data.Default()
	for _ = 1, 1000 do
		local save = rich(w, { Wallet = C.Price[1] + random(9e6), Vault = random(200000) / 7, MintLook = random(16), Parts = random(500), Stamina = random(9), Rebirth = { Count = 0, Left = random(1e6) } })
		save["Campo" .. random(99)] = { random(9), { random(9) } }
		save.Pistons.Blindado, save.Weapons.TacoAluminio = random(20), 1 + random(5)
		local was = deep(save)
		t.eq(R.Apply(save, default), true, "sorteado: vale")
		t.eq(which(save, was, default), "nova", "sorteado: inteira")
	end
	C.Enabled = false

	-- onde entra no jogo ----------------------------------------------------------------------------------------------------
	local function code(path)
		return (string.gsub(t.readFile("avenida/src/ServerScriptService/" .. path), "%-%-[^\n]*", ""))
	end
	local function has(path, text, what)
		t.check(string.find(code(path), text, 1, true) ~= nil, what)
	end
	has("Main.server.luau", '"Trophies", "Rebirth"', "o Main liga a ficha limpa depois do dinheiro")
	has("Game/Economy.luau", "Registry.Rebirth.State(player)", "o State leva a conta")
	has("Game/Rebirth.luau", 'Registry.Bonus.Add("Renascer"', "o bônus entra pelo lugar de todos")
	has("Game/Ranking.luau", 'save("Now", "", id, richOf(data))', "o painel dos mais ricos soma o que ficou para trás")
	has("Game/Ranking.luau", "deps.SetStat(player, moneyOf(data))", "a lista do canto mostra só o dinheiro de verdade")
	has("Game/Data.luau", "Rebirth = { Count = 0, Left = 0 }", "o campo novo tem padrão")
	-- dentro da troca nada pode esperar (um save no meio gravaria metade)
	local apply = string.match(t.readFile("avenida/src/ReplicatedStorage/Shared/RebirthRules.luau"), "function RebirthRules%.Apply.-\nend\n")
	for _, word in { "wait", "Async", "spawn", "defer", "FireClient", "pcall" } do
		t.check(string.find(apply, word, 1, true) == nil, "a troca não tem " .. word)
	end
end
