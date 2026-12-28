-- O juiz dos mini-jogos da esteira (Game/TreadmillReferee) com um relógio falso: a hora de cada jogo, o que vem do quadro, o prêmio inteiro de quem
-- acerta tudo, as medalhas no save (o prêmio delas uma vez na vida), e quem trapaceia, sai no meio, muda de esteira ou já está no nível máximo
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Play = t.require("ReplicatedStorage/Shared/TreadmillPlay")
	local Bot = luau.load(t.readFile("avenida/tests/treadmill_bot.luau"), { debugName = "treadmill_bot" })()(Play)
	local P = Config.TreadmillPlay
	local source = t.readFile("avenida/src/ServerScriptService/Game/TreadmillReferee.luau")
	local dt = Config.Treadmill.CheckEvery

	local function model(): any
		local m: any = { Parent = "mapa", attrs = {} }
		function m:SetAttribute(name, value)
			self.attrs[name] = value
		end
		return m
	end
	local function save(over: any?): any
		local profile: any = { CanSave = true, Final = false, Data = { Toys = { Best = {}, Gold = {} }, Decoders = { Comum = 0, Raro = 0, Epico = 0 } } }
		for k, v in over or {} do
			profile[k] = v
		end
		return profile
	end

	-- um servidor de mentira: w.go(segundos) anda o relógio de quadro em quadro, com um Step a cada CheckEvery para cada pessoa da lista w.people
	local function world(over: any?): any
		local Shared = setmetatable({}, { __index = function(_, name) return name end })
		local w: any = { now = 1000, allow = true, tick = 0, logs = {}, notices = {}, pushes = 0, people = {} }
		local saves: { [any]: any } = {}
		local Registry = {
			RateLimit = { Allow = function() return w.allow end },
			Data = { Get = function(player) return saves[player] end },
			Economy = { Push = function() w.pushes += 1 end },
			Analytics = { Log = function(player, event, value, fields) table.insert(w.logs, { player = player, event = event, value = value, fields = fields }) end },
			Remotes = { NotifyPlayer = function(player, key, args, kind) table.insert(w.notices, { player = player, key = key, args = args, kind = kind }) end },
		}
		w.referee = luau.load(source, {
			debugName = "TreadmillReferee",
			environment = setmetatable({
				script = { Parent = { Registry = "Registry" } },
				game = { GetService = function() return { Shared = Shared } end },
				Random = { new = function() return { NextInteger = function(_, a, b) return math.random(a, b) end, NextNumber = function() return math.random() end } end },
				require = function(name) return if name == "Registry" then Registry else t.require("ReplicatedStorage/Shared/" .. name) end,
				warn = function(...) table.insert(w.logs, { event = "warn", fields = { ... } }) end,
			}, { __index = getfenv() }) :: any,
		})()
		w.referee.Now = function() return w.now end
		-- uma pessoa: bot = joga certinho, com o toque chegando lag segundos depois (skip = deixa passar o toque n)
		function w.join(more: any?): any
			local p: any = { player = {}, model = model(), running = true, top = false, gain = 0, games = {}, line = {}, lag = 0.05 }
			for k, v in more or {} do
				p[k] = v
			end
			p.save = p.save or save()
			saves[p.player] = p.save
			function p.call()
				return Play.Decode(p.model.attrs.Game)
			end
			function p.step()
				p.gain += w.referee.Step(p.player, p.model, p.running, p.top)
			end
			-- escolheu no quadro (o Treadmill dá um passo na hora)
			function p.pick(kind: any): boolean
				local ok = w.referee.Pick(p.player, kind)
				p.step()
				return ok
			end
			table.insert(w.people, p)
			return p
		end
		local function touch(p: any)
			local call = p.call()
			if call and p.id ~= call.Id then
				p.id, p.n, p.at = call.Id, 0, call
				p.plan = Bot.Plan(Play.Make(call.Kind, call.Seed))
				table.insert(p.games, call)
			end
			while p.bot and call and p.plan[p.n + 1] and w.now >= call.Start + p.plan[p.n + 1].T do
				p.n += 1
				local press = p.plan[p.n]
				if p.n ~= p.skip then
					table.insert(p.line, { At = w.now + p.lag, Id = call.Id, T = call.Start + press.T, V = press.V })
				end
			end
			while p.line[1] and p.line[1].At <= w.now do
				local press = table.remove(p.line, 1)
				w.referee.OnPress(p.player, press.Id, press.T, press.V)
			end
		end
		function w.go(seconds: number, each: any?)
			for _ = 1, math.floor(seconds * 60 + 0.5) do
				w.now += 1 / 60
				for _, p in w.people do
					touch(p)
				end
				if each then
					each()
				end
				w.tick += 1 / 60
				if w.tick >= dt then
					w.tick -= dt
					for _, p in w.people do
						p.step()
					end
				end
			end
		end
		-- até o jogo de agora sair
		function w.finish(p: any, each: any?): number
			local from = w.now
			while p.call() and w.now - from < 60 do
				w.go(0.25, each)
			end
			return w.now - from
		end
		for k, v in over or {} do
			w[k] = v
		end
		return w
	end
	local ALL = P.Hit + P.Perfect
	local function near(a: number, b: number): boolean
		return math.abs(a - b) < 1e-6
	end

	-- uma hora correndo e acertando tudo, com a rede ruim: um jogo de cada vez, sorteado (nunca o mesmo duas vezes seguidas), 3,5 s cada um, menos de 10%
	-- a mais
	local w = world()
	local p = w.join({ bot = true, lag = 0.35 })
	w.go(3600)
	t.check(p.games[1].Start - 1000 > P.First - 0.1 and p.games[1].Start - 1000 < P.First + P.Lead + 2 * dt + 0.1, "o primeiro jogo vem uns 12 s depois")
	local seen = {}
	for i, call in p.games do
		seen[call.Kind] = (seen[call.Kind] or 0) + 1
		if i > 1 then
			local gap = call.Start - p.games[i - 1].Start
			t.check(gap >= P.Every[1] - 1e-3 and gap <= 35 + P.First + 3, "de um jogo ao outro: " .. gap)
			t.check(call.Kind ~= p.games[i - 1].Kind, "o mesmo duas vezes seguidas")
		end
	end
	for _, kind in Play.Kinds do
		t.check((seen[kind] or 0) >= 3, kind .. " não veio")
	end
	t.check(#p.games >= 75 and math.abs(p.gain - ALL * #p.games) <= ALL + 1e-6 and p.gain >= ALL * (#p.games - 1) - 1e-6, "acertar tudo vale tudo: " .. p.gain .. " em " .. #p.games)
	t.check(p.gain / 3600 > 0.07 and p.gain / 3600 <= 0.1, "a mais em uma hora: " .. p.gain / 3600)
	-- os seis de ouro nessa hora: seis raros e um épico, e nunca mais nenhum
	t.check(p.save.Data.Decoders.Raro == 6 and p.save.Data.Decoders.Epico == 1 and p.save.Data.Decoders.Comum == 0, "os prêmios da hora inteira")

	-- ninguém toca: o jogo vai embora logo, não paga nada e não vem mais vezes por isso
	w = world()
	p = w.join()
	w.go(600)
	t.check(p.gain == 0 and #p.games >= 10, "parado não paga")
	for i, call in p.games do
		t.check(i == 1 or call.Start - p.games[i - 1].Start >= P.Every[1] - 1e-3, "nem vem antes da hora")
	end
	t.check(next(p.save.Data.Toys.Best) == nil and #w.logs == 0, "nem vira recorde")
	p.pick("Hop")
	t.check(w.finish(p) <= P.Lead + P.Idle + P.Wait + 2 * dt, "o jogo que ninguém quis sai cedo")

	-- errou uma: sem o PERFEITO!, e só a dela não conta
	w = world()
	p = w.join({ bot = true, skip = 2 })
	t.check(p.pick("Hop") == true and p.call().Kind == "Hop", "o do quadro começa na hora")
	w.finish(p)
	t.check(near(p.gain, P.Hit * (P.Hop.Count - 1) / P.Hop.Count), "errou uma: " .. p.gain)
	t.check(p.save.Data.Toys.Best.Hop == P.Hop.Count - 1 and p.save.Data.Decoders.Raro == 0, "o recorde sem o ouro")
	t.eq(w.logs[1].event, Config.Analytics.Toy)
	t.check(w.logs[1].value == P.Hop.Count - 1 and w.logs[1].fields.jogo == "Hop" and w.logs[1].fields.medalha == "prata" and w.logs[1].fields.veio == "quadro" and #w.logs == 1, "o registro do jogo")

	---------------------------------------------------------------- o quadro
	-- os seis pagam igual, um por vez; escolher de novo antes da hora é só por diversão, e o recorde vale do mesmo jeito
	for _, kind in Play.Kinds do
		w = world()
		p = w.join({ bot = true })
		t.check(p.pick(kind) == true, kind .. ": escolheu")
		w.finish(p)
		t.check(near(p.gain, ALL), `{kind} do quadro paga {p.gain}`)
		t.check(p.save.Data.Toys.Best[kind] == Play.Top(kind) and p.save.Data.Decoders.Raro == 1, kind .. ": o primeiro ouro")
		local pushes = w.pushes
		p.pick(kind)
		w.finish(p)
		t.check(near(p.gain, ALL), kind .. ": de novo na mesma hora não paga")
		t.check(p.save.Data.Decoders.Raro == 1 and #w.notices == 1 and w.pushes == pushes, kind .. ": nem dá o prêmio de novo")
		t.eq(#w.logs, 2, kind)
	end
	-- uma hora só escolhendo no quadro, emendando um no outro: o prêmio continua no máximo o de sempre
	w = world()
	p = w.join({ bot = true })
	local n = 0
	w.go(3600, function()
		if not p.call() then
			n += 1
			p.pick(Play.Kinds[n % 6 + 1])
		end
	end)
	t.check(n > 120 and p.gain / 3600 > 0.05 and p.gain / 3600 <= 0.1, `emendando {n} jogos do quadro: {p.gain / 3600}`)
	-- quem não acertou nada no último não perdeu a vez de ganhar
	w = world()
	p = w.join()
	p.pick("Safe")
	local lock = Play.Make("Safe", p.call().Seed).Items[1]
	w.go(P.Lead + lock.At + 0.1)
	w.referee.OnPress(p.player, p.call().Id, p.call().Start + lock.At + 0.05, 0) -- longe do verde
	w.finish(p)
	t.check(p.gain == 0 and #w.logs == 1, "não abriu nenhuma trava")
	p.bot = true
	p.pick("Safe")
	w.finish(p)
	t.check(near(p.gain, ALL), "o seguinte paga: " .. p.gain)
	-- trocar no meio: o jogo de antes acaba ali, o novo começa do zero, e o de sozinho não se mete
	w = world()
	p = w.join({ bot = true })
	p.pick("Hop")
	w.go(12)
	local half = p.gain
	t.check(half > 0 and half < ALL, "no meio do primeiro")
	p.pick("Laser")
	t.check(p.call().Kind == "Laser" and p.model.attrs.Act == nil, "o novo entrou no lugar")
	w.finish(p)
	t.check(p.gain - half <= P.Hit / P.Hop.Count + 1e-6 and p.save.Data.Toys.Best.Hop == nil and p.save.Data.Toys.Best.Laser == P.Laser.Count, "o trocado não vira recorde e o novo não paga")
	-- a festa do fim: escolheu outro antes de o juiz fechar o de agora, e a medalha dele não se perde
	w = world()
	p = w.join({ bot = true })
	p.pick("Slap")
	local game = Play.Make("Slap", p.call().Seed)
	local last = 0
	for _, item in game.Items do
		last = math.max(last, Play.JudgeAt(game, item))
	end
	w.go(P.Lead + last + 0.05)
	p.pick("Hop")
	t.check(p.save.Data.Toys.Best.Slap == Play.Top("Slap") and near(p.gain, ALL), "emendou na festa: o ouro contou")

	-- fora da lona: a escolha espera ele subir, uns segundos só; e a última é a que vale
	w = world()
	p = w.join({ running = false })
	t.check(p.pick("Stack") == true and p.call() == nil, "fora da lona ainda não começa")
	w.go(1)
	p.pick("Catch")
	w.go(1)
	p.running = true
	w.go(2 * dt)
	t.check(p.call() ~= nil and p.call().Kind == "Catch", "subiu: começa o último que ele escolheu")
	w = world()
	p = w.join({ running = false })
	p.pick("Stack")
	w.go(P.Pick.Wait + 1)
	p.running = true
	w.go(3)
	t.check(p.call() == nil, "a escolha velha não vale mais")
	-- lixo pelo remoto, e quem pede demais
	w = world()
	p = w.join()
	for _, bad in { "Dance", "hop", "", 1, true, {}, 0 / 0 } :: { any } do
		t.check(p.pick(bad) == false and p.call() == nil, "escolha que não existe: " .. tostring(bad))
	end
	t.check(w.referee.Pick(p.player, nil) == false, "sem nada")

	-- trapaça: número errado, hora velha, hora do futuro, lixo e metralhadora não pagam mais que jogar
	for _, trick in { "numero", "velho", "futuro", "lixo", "vizinho", "metralhadora", "limite", "repetido" } do
		for _, kind in Play.Kinds do
			local sum, rounds = 0, if trick == "metralhadora" then 12 else 1 -- quem martela vive de sorte: várias rodadas, sempre os mesmos sorteios
			for round = 1, rounds do
				math.randomseed(1000 + round)
				w = world({ allow = true })
				p = w.join({ bot = trick == "repetido" })
				local other = {}
				p.pick(kind)
				w.allow = trick ~= "limite"
				w.finish(p, function()
					local id = if p.call() then p.call().Id else 1
					if trick == "numero" then
						w.referee.OnPress(p.player, id + 1, w.now, 0)
					elseif trick == "velho" then
						w.referee.OnPress(p.player, id, w.now - P.Lag - 0.01, 0)
					elseif trick == "futuro" then
						w.referee.OnPress(p.player, id, w.now + P.Ahead + 0.01, 0)
					elseif trick == "vizinho" then -- outra pessoa, mesmo em cima da minha lona, não joga o meu jogo
						w.referee.OnPress(other, id, w.now, 0)
					elseif trick == "lixo" then
						for _, bad in { "x", 0 / 0, math.huge, {}, true } :: { any } do
							w.referee.OnPress(p.player, id, bad, 0)
							w.referee.OnPress(p.player, id, w.now, bad)
							w.referee.OnPress(p.player, bad, w.now, 0)
						end
						w.referee.OnPress(p.player, id, w.now, 7)
						w.referee.OnPress(p.player, id, w.now, 0.5)
					elseif trick == "repetido" then -- manda de novo cada toque que já mandou
						for i = 1, p.n or 0 do
							w.referee.OnPress(p.player, id, p.at.Start + p.plan[i].T, p.plan[i].V)
						end
					else
						for v = -1, 6 do
							w.referee.OnPress(p.player, id, w.now, v)
						end
					end
				end)
				-- (martelando, algum acerto por acaso é da conta; prata e ouro, nunca)
				sum += p.gain
				local most = if trick == "metralhadora" then P.Hit * P.Medals[2] - 1e-6 elseif trick == "repetido" then ALL + 1e-6 else 0
				t.check(p.gain <= most, `{trick} no {kind} ganhou {p.gain}`)
				t.check(trick == "repetido" or p.save.Data.Decoders.Raro == 0, `{trick} no {kind} levou o prêmio do ouro`)
				t.check(trick ~= "repetido" or near(p.gain, ALL), `{kind}: repetir o toque atrapalhou: {p.gain}`)
			end
			t.check(sum / rounds <= P.Hit * 0.45 or trick == "repetido", `{trick} no {kind} ganhou {sum / rounds} em média`)
		end
	end

	-- saiu da lona no meio: o jogo acaba ali e nada mais é pago; voltar logo não traz outro antes da hora
	w = world()
	p = w.join({ bot = true })
	w.go(P.First + 10)
	local first = p.games[1]
	t.check(p.call() ~= nil and p.gain > 0, "o jogo estava rolando")
	p.running = false
	w.go(P.Grace * 0.5)
	t.check(p.call() ~= nil, "um tropeço da rede não acaba o jogo")
	w.go(P.Grace + 2 * dt)
	t.check(p.call() == nil and p.model.attrs.Act == nil, "saiu: o jogo acaba")
	t.check(next(p.save.Data.Toys.Best) == nil and #w.logs == 0, "jogo largado no meio não vira recorde")
	local paid = p.gain
	p.running = true
	w.go(P.Every[1] - 12 - 10)
	t.check(#p.games == 1 and p.gain == paid, "voltar não traz outro antes")
	w.go(P.Every[2])
	t.check(#p.games == 2 and p.games[2].Start - first.Start >= P.Every[1], "o próximo vem na hora dele")
	-- saiu correndo na hora da festa: a medalha fica
	w = world()
	p = w.join({ bot = true })
	p.pick("Safe")
	while p.call() and #Play.DecodePresses(p.model.attrs.Act) < P.Safe.Locks do
		w.go(1 / 60)
	end
	p.running = false
	w.go(P.Grace + 2 * dt)
	t.check(p.call() == nil and p.save.Data.Toys.Best.Safe == P.Safe.Locks and near(p.gain, ALL), "abriu o cofre e pulou fora: valeu")

	---------------------------------------------------------------- o prêmio das medalhas
	-- quem já tinha cinco ouros: o sexto dá o raro dele e o épico dos seis, com os avisos; carregar o save e fazer tudo de novo não dá mais nada
	local old = save()
	for _, kind in Play.Kinds do
		if kind ~= "Laser" then
			old.Data.Toys.Best[kind], old.Data.Toys.Gold[kind] = Play.Top(kind), 1
		end
	end
	w = world()
	p = w.join({ bot = true, save = old })
	p.pick("Laser")
	w.finish(p)
	t.check(old.Data.Decoders.Raro == 1 and old.Data.Decoders.Epico == 1 and old.Data.Toys.Gold.All == 1, "o sexto ouro")
	t.check(#w.notices == 2 and w.notices[1].player == p.player and w.notices[1].kind == "good" and w.notices[1].key ~= w.notices[2].key and w.pushes >= 1, "os dois avisos e o State")
	for _, notice in w.notices do
		t.check(type(notice.key) == "string" and #notice.key > 0, "o aviso tem chave")
	end
	w = world()
	p = w.join({ bot = true, save = old })
	for _, kind in Play.Kinds do
		p.pick(kind)
		w.finish(p)
	end
	t.check(old.Data.Decoders.Raro == 1 and old.Data.Decoders.Epico == 1 and #w.notices == 0, "uma vez na vida")
	-- quem não vai ser salvo (o perfil não carregou, ou já está saindo) joga e enche a barra, mas não mexe no save nem leva prêmio
	for _, off in { { CanSave = false }, { Final = true } } do
		w = world()
		p = w.join({ bot = true, save = save(off) })
		p.pick("Hop")
		w.finish(p)
		t.check(near(p.gain, ALL) and next(p.save.Data.Toys.Best) == nil and p.save.Data.Decoders.Raro == 0 and #w.notices == 0, "sem save não tem prêmio")
	end
	-- save estragado não derruba o jogo
	w = world()
	p = w.join({ bot = true, save = { CanSave = true, Data = { Toys = "x", Decoders = 7 } } })
	p.pick("Hop")
	w.finish(p)
	t.check(near(p.gain, ALL) and p.save.Data.Toys.Best.Hop == P.Hop.Count and p.save.Data.Decoders.Raro == 1, "save estragado")

	-- duas pessoas ao mesmo tempo, cada uma na sua: um jogo não mexe no do outro
	w = world()
	local ana, beto = w.join({ bot = true }), w.join({ bot = true, skip = 1 })
	ana.pick("Stack")
	w.go(1)
	beto.pick("Laser")
	t.check(ana.call().Kind == "Stack" and beto.call().Kind == "Laser" and ana.call().Id ~= beto.call().Id, "cada um com o seu")
	w.go(3)
	w.referee.OnPress(beto.player, ana.call().Id, w.now, 0)
	w.finish(ana)
	w.finish(beto)
	t.check(near(ana.gain, ALL) and beto.gain > 0 and beto.gain < P.Hit, `as duas contas: {ana.gain} e {beto.gain}`)
	t.check(ana.save.Data.Decoders.Raro == 1 and beto.save.Data.Decoders.Raro == 0 and beto.save.Data.Toys.Best.Stack == nil, "os saves não se misturam")

	-- nível máximo: nenhum vem sozinho, mas no quadro ele joga pela medalha, sem barra
	w = world()
	p = w.join({ bot = true, top = true })
	w.go(60)
	t.eq(#p.games, 0)
	p.pick("Hop")
	w.finish(p)
	t.check(#p.games == 1 and p.gain == 0 and p.save.Data.Toys.Best.Hop == P.Hop.Count and p.save.Data.Decoders.Raro == 1, "no máximo, por diversão")
	-- trocou a esteira ou saiu do jogo do Roblox: o atributo não fica para trás
	w = world()
	p = w.join({ bot = true })
	p.pick("Hop")
	w.go(3)
	local gone = p.model
	p.model = model()
	w.go(1)
	t.check(gone.attrs.Game == nil and p.call() == nil, "a esteira trocada")
	w = world()
	p = w.join({ bot = true })
	p.pick("Hop")
	w.go(3)
	w.people = {}
	w.referee.Forget(p.player)
	t.check(p.call() == nil, "saiu do jogo do Roblox")
	w.referee.OnPress(p.player, 1, w.now, 0) -- toque de quem já foi não quebra nada
	for _, log in w.logs do
		t.check(log.event ~= "warn", "aviso de erro: " .. tostring(log.fields and log.fields[1]))
	end
end
