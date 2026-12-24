-- O juiz dos mini-jogos da esteira (Game/TreadmillReferee) com um relógio falso: a hora de cada jogo, o prêmio inteiro de quem acerta tudo, e
-- quem trapaceia, sai no meio, muda de esteira ou já está no nível máximo
local luau = require("@lune/luau")

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Play = t.require("ReplicatedStorage/Shared/TreadmillPlay")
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

	-- um servidor de mentira: w.go(segundos, bot) anda o relógio de quadro em quadro, com um Step a cada CheckEvery
	local function world(over: any?): any
		local Shared = setmetatable({}, { __index = function(_, name) return name end })
		local w: any = { now = 1000, running = true, top = false, gain = 0, player = {}, other = {}, model = model(), games = {}, allow = true, tick = 0 }
		for k, v in over or {} do
			w[k] = v
		end
		w.referee = luau.load(source, {
			debugName = "TreadmillReferee",
			environment = setmetatable({
				script = { Parent = { Registry = "Registry" } },
				game = { GetService = function() return { Shared = Shared } end },
				Random = { new = function() return { NextInteger = function(_, a, b) return math.random(a, b) end, NextNumber = function() return math.random() end } end },
				require = function(name) return if name == "Registry" then { RateLimit = { Allow = function() return w.allow end } } else t.require("ReplicatedStorage/Shared/" .. name) end,
			}, { __index = getfenv() }) :: any,
		})()
		w.referee.Now = function() return w.now end
		function w.call()
			return Play.Decode(w.model.attrs.Game)
		end
		function w.go(seconds: number, bot: any?)
			for _ = 1, math.floor(seconds * 60 + 0.5) do
				w.now += 1 / 60
				local call = w.call()
				if call and (not w.games[#w.games] or w.games[#w.games].Id ~= call.Id) then
					table.insert(w.games, call)
				end
				if bot then
					bot(call)
				end
				w.tick += 1 / 60
				if w.tick >= dt then
					w.tick -= dt
					w.gain += w.referee.Step(w.player, w.model, w.running, w.top)
				end
			end
		end
		-- quem joga: toca na hora de cada coisa e o toque chega ao servidor lag segundos depois
		function w.bot(lag: number, skip: number?)
			local done: { [string]: boolean }, lane, last, line = {}, 0, nil, {}
			return function(call)
				if call then
					if call.Id ~= last then
						last, lane = call.Id, 0
					end
					local game = Play.Make(call.Kind, call.Seed)
					for n, item in game.Items do
						local key = call.Id .. ":" .. n
						local lead = if call.Kind == "Hop" then 0.25 else 0.3
						if not done[key] and w.now >= call.Start + item.At - lead then
							done[key] = true
							if n ~= skip and not item.Bad and (call.Kind == "Hop" or item.Lane ~= lane) then
								lane = item.Lane
								table.insert(line, { w.now + lag, call.Id, w.now, item.Lane })
							end
						end
					end
				end
				while line[1] and line[1][1] <= w.now do
					local l = table.remove(line, 1)
					w.referee.OnPress(w.player, l[2], l[3], l[4])
				end
			end
		end
		return w
	end
	local ALL = P.Hit + P.Perfect

	-- uma hora correndo e acertando tudo, com a rede ruim: um jogo a cada 35 a 40 s, um de cada vez, 3,5 s cada um, menos de 10% a mais
	local w = world()
	w.go(3600, w.bot(0.35))
	t.check(w.games[1].Start - 1000 > P.First - 0.1 and w.games[1].Start - 1000 < P.First + P.Lead + 2 * dt + 0.1 and w.games[1].Kind == "Hop", "o primeiro jogo vem uns 12 s depois")
	for i, call in w.games do
		if i > 1 then
			local gap = call.Start - w.games[i - 1].Start
			t.check(gap >= P.Every[1] and gap <= P.Every[2] + P.Lead + 2 * dt + 0.1, "de um jogo ao outro: " .. gap)
			t.check(call.Kind ~= w.games[i - 1].Kind, "um de cada vez")
		end
	end
	t.check(math.abs(w.gain - ALL * #w.games) <= ALL + 1e-6 and w.gain >= ALL * (#w.games - 1) - 1e-6, "acertar tudo vale tudo: " .. w.gain .. " em " .. #w.games)
	t.check(w.gain / 3600 > 0.08 and w.gain / 3600 <= 0.1, "a mais em uma hora: " .. w.gain / 3600)

	-- ninguém toca: nada no PULA!; no PEGA!, só o que cai na faixa do meio, onde ele já estava (bem menos da metade)
	w = world()
	w.go(30, function() end)
	t.check(#w.games == 1 and w.gain == 0, "PULA! sem tocar não paga")
	local free, rounds = 0, 0
	for _ = 1, 40 do
		w = world()
		w.go(80, function() end)
		free, rounds = free + w.gain, rounds + 1
		t.check(w.games[2].Kind == "Catch" and w.gain <= ALL * 0.65, "parado no meio: " .. w.gain)
	end
	t.check(free / rounds < ALL * 0.4, "parado no meio, na média: " .. free / rounds)
	-- errou uma: sem o PERFEITO!, e só a dela não conta
	w = world()
	w.go(30, w.bot(0.05, 2))
	t.check(w.games[1].Kind == "Hop" and math.abs(w.gain - P.Hit * (P.Hop.Count - 1) / P.Hop.Count) < 1e-6, "errou uma: " .. w.gain)

	-- trapaça: número errado, hora velha, hora do futuro, lixo e metralhadora não pagam mais que jogar
	for _, trick in { "numero", "velho", "futuro", "lixo", "vizinho", "metralhadora", "limite" } do
		w = world({ allow = trick ~= "limite" })
		w.go(80, function(call)
			local id = if call then call.Id else 1
			if trick == "numero" then
				w.referee.OnPress(w.player, id + 1, w.now, 0)
			elseif trick == "velho" then
				w.referee.OnPress(w.player, id, w.now - P.Lag - 0.01, 0)
			elseif trick == "futuro" then
				w.referee.OnPress(w.player, id, w.now + P.Ahead + 0.01, 0)
			elseif trick == "vizinho" then -- outra pessoa, mesmo em cima da minha lona, não joga o meu jogo
				w.referee.OnPress(w.other, id, w.now, 0)
			elseif trick == "lixo" then
				for _, bad in { "x", 0 / 0, math.huge, {}, true } :: { any } do
					w.referee.OnPress(w.player, id, bad, 0)
					w.referee.OnPress(w.player, id, w.now, bad)
					w.referee.OnPress(w.player, bad, w.now, 0)
				end
				w.referee.OnPress(w.player, id, w.now, 7)
				w.referee.OnPress(w.player, id, w.now, 0.5)
			else
				w.referee.OnPress(w.player, id, w.now, 0)
			end
		end)
		-- (no PEGA!, o que cai na faixa do meio conta mesmo sem toque nenhum)
		t.check(w.gain <= ALL * (if trick == "metralhadora" then 2 else 0.65), trick .. " ganhou " .. w.gain)
	end

	-- saiu da lona no meio: o jogo acaba ali e nada mais é pago; voltar logo não traz outro antes da hora
	w = world()
	w.go(P.First + 6, w.bot(0.05))
	local first = w.games[1]
	t.check(w.call() ~= nil and w.gain > 0, "o jogo estava rolando")
	w.running = false
	w.go(P.Grace * 0.5, w.bot(0.05))
	t.check(w.call() ~= nil, "um tropeço da rede não acaba o jogo")
	w.go(P.Grace + 2 * dt, w.bot(0.05))
	t.check(w.call() == nil and w.model.attrs.Act == nil, "saiu: o jogo acaba")
	local paid = w.gain
	w.running = true
	w.go(P.Every[1] - 12 - 6, w.bot(0.05))
	t.check(#w.games == 1 and w.gain == paid, "voltar não traz outro antes")
	w.go(P.Every[2], w.bot(0.05))
	t.check(#w.games == 2 and w.games[2].Start - first.Start >= P.Every[1], "o próximo vem na hora dele")

	-- nível máximo: nenhum; trocou a esteira ou saiu do jogo do Roblox: o atributo não fica para trás
	w = world({ top = true })
	w.go(60, w.bot(0.05))
	t.eq(#w.games, 0)
	w = world()
	w.go(P.First + 3, w.bot(0.05))
	local old = w.model
	w.model = model()
	w.go(1, w.bot(0.05))
	t.check(old.attrs.Game == nil and w.call() == nil, "a esteira trocada")
	w = world()
	w.go(P.First + 3, w.bot(0.05))
	w.referee.Forget(w.player)
	t.check(w.call() == nil, "saiu do jogo do Roblox")
	w.referee.OnPress(w.player, 1, w.now, 0) -- toque de quem já foi não quebra nada
end
