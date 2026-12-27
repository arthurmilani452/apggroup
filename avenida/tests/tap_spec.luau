-- O GATO DA MÁQUINA: as contas (Shared/TapRules), o servidor (Game/Tap, com casas, relógio e envios de mentira) e onde ele entra no jogo.
return function(t)
	local R = t.require("ReplicatedStorage/Shared/TapRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Tap
	local T0 = 1798200000
	local function near(a, b, msg)
		t.check(type(a) == "number" and math.abs(a - b) < 1e-6, msg .. ": esperado " .. b .. ", veio " .. tostring(a))
	end

	-- os números do contrato -------------------------------------------------------------------------------------------------
	t.eq(C.Share, 0.2, "20% do que a máquina da vítima imprime")
	t.eq(C.Cap, 0.4, "no máximo 40% do que a máquina do próprio ladrão rende")
	t.eq(C.Last, 300, "5 minutos")
	t.eq(C.Hold, 2, "segura 2 s para pôr")
	t.eq(C.CutHold, 1, "e 1 s para arrancar")
	t.check(C.MinWind > Config.Invasion.OpenFor, "um por invasão: ele não volta a tempo na mesma porta aberta")
	t.check(1 / C.Wind <= 0.025, "sem parar, os gatos rendem no máximo 2,5% da própria máquina (a base completa: menos de 1%)")

	-- quanto ele puxa ---------------------------------------------------------------------------------------------------------------
	near(R.Rate(100, 100), 20, "máquinas iguais: 20%")
	near(R.Rate(190, 100), 38, "uma melhor que a minha")
	near(R.Rate(650, 2), 0.8, "o novato na mansão: 40% da máquina DELE, e não da mansão")
	near(R.Rate(2, 650), 0.4, "e o rico na casa do novato leva migalha")
	for _, bad in { 0, -5, 0 / 0, math.huge, "9" } :: { any } do
		t.eq(R.Rate(bad, 100), 0, "vítima torta: " .. tostring(bad))
		t.eq(R.Rate(100, bad), 0, "ladrão torto: " .. tostring(bad))
	end

	-- a corda: descansa conforme o que trouxe --------------------------------------------------------------------------------------------
	t.eq(R.Wind(120), 4800, "cinco minutos no teto: 80 minutos de corda")
	t.eq(R.Wind(60), 2400, "de um vizinho igual: 40 minutos")
	t.eq(R.Wind(12), 480, "arrancado no primeiro minuto: 8 minutos")
	t.eq(R.Wind(0), C.MinWind, "arrancado na hora: só o mínimo")
	t.eq(R.Wind(0 / 0), C.MinWind, "conta torta: o mínimo")
	t.eq(R.Wind(1e9), 4800, "e nunca mais que o cheio")

	-- o save --------------------------------------------------------------------------------------------------------------------------------
	for name, raw in { nada = false, texto = "lixo", vazio = {}, torto = { Put = -3, Brought = 0 / 0, Ready = "x" } } :: { [string]: any } do
		local c = R.Clean(if raw == false then nil else raw, T0)
		t.eq(c.Put .. " " .. c.Brought .. " " .. c.Ready, "0 0 0", "save " .. name)
	end
	local c = R.Clean({ Put = 3.9, Brought = 120.5, Ready = T0 + 60 }, T0)
	t.eq(c.Put .. " " .. c.Brought .. " " .. c.Ready - T0, "3 120.5 60", "o que presta fica")
	t.eq(R.Clean({ Ready = T0 + 99999 }, T0).Ready - T0, 4800 + C.Last, "relógio do futuro: no máximo um gato cheio e a corda dele")

	-- o que vai para as telas ----------------------------------------------------------------------------------------------------------------
	local list = { { Plot = 3, From = 5, At = T0 + 0.25, Until = T0 + 300 }, { Plot = 1, From = 2, At = T0 + 7, Until = T0 + 307 } }
	local text = R.Encode(list)
	local back = R.Decode(text)
	t.eq(#back, 2, "vai e volta")
	t.eq(back[1].Plot .. " " .. back[1].From .. " " .. back[1].Until - T0, "1 2 307", "em ordem de terreno")
	near(back[2].At - T0, 0.25, "com o começo certo")
	t.eq(R.Encode({}), "", "nenhum")
	for _, bad in { "", "lixo", "1:2:3", "1:1:5:9", ";;", 7, false } :: { any } do
		t.eq(#R.Decode(bad), 0, "texto torto: " .. tostring(bad))
	end

	-- o servidor ---------------------------------------------------------------------------------------------------------------------------------
	local Tap = t.require("ServerScriptService/Game/Tap")
	Tap.Warn = function() end
	local A, B, X, Y = { UserId = 1, DisplayName = "Ana" }, { UserId = 2, DisplayName = "Beto" }, { UserId = 3, DisplayName = "Xico" }, { UserId = 4, DisplayName = "Yara" }
	local function world()
		local w: any = { log = {}, now = T0, income = { [1] = 100, [2] = 100, [3] = 4, [4] = 650 }, room = {}, gang = {}, why = nil, near = true, gone = {} }
		w.profiles, w.vault = {}, {}
		for _, who in { A, B, X, Y } do
			w.profiles[who.UserId] = { Data = { Tap = { Put = 0, Brought = 0, Ready = 0 } }, CanSave = true, Final = false }
			w.vault[who.UserId] = 0
		end
		w.neighbor = { Id = 900, Name = "Vizinho", Income = 200 } -- mora no terreno 7
		w.system = Tap.Make({
			Profile = function(who) return w.profiles[who.UserId] end,
			Now = function() return w.now end,
			Victim = function(plot)
				for _, who in { A, B, X, Y } do
					if who.UserId == plot and not w.gone[plot] then
						return { Id = who.UserId, Name = who.DisplayName, Player = who, Income = w.income[plot] }
					end
				end
				return if plot == 7 then w.neighbor else nil
			end,
			PlotOf = function(who) return if w.gone[who.UserId] then nil else who.UserId end,
			Income = function(who) return w.income[who.UserId] end,
			Same = function(a, b)
				local x, y = if type(a) == "table" then a.UserId else a, if type(b) == "table" then b.UserId else b
				return w.gang[x] ~= nil and w.gang[x] == w.gang[y]
			end,
			Can = function() return w.why == nil, w.why end,
			Near = function() return w.near end,
			Pay = function(who, amount)
				local fit = math.min(amount, w.room[who.UserId] or math.huge)
				if w.room[who.UserId] then w.room[who.UserId] -= fit end
				w.vault[who.UserId] += fit
				return fit
			end,
			Show = function(taps)
				w.shown = R.Encode(taps)
				if w.broken then error("caiu") end
			end,
			Tell = function(who, key, args)
				table.insert(w.log, who.DisplayName .. ":" .. key .. (if args and args.name then ":" .. args.name else ""))
				if w.broken then error("caiu") end
			end,
			Ended = function(tap, how) w.ended = tap.Plot .. " " .. how end,
		})
		-- o que o Economy faz a cada segundo: cada máquina imprime, e o gato tira a parte dele antes de cair no cofre do dono
		function w.go(seconds)
			for _ = 1, seconds do
				w.now += 1
				w.system.Tick(1)
				for _, who in { A, B, X, Y } do
					if not w.gone[who.UserId] then
						local income = w.income[who.UserId]
						w.vault[who.UserId] += income - w.system.Pull(who, income, 1)
					end
				end
			end
		end
		function w.save(who) return w.profiles[who.UserId].Data.Tap end
		return w
	end

	-- a Ana põe um gato na máquina do Beto: cinco minutos, 20%
	local w = world()
	t.eq(w.system.Put(A, 2), true, "pôs")
	t.eq(table.concat(w.log, ","), "Ana:TAP_PUT:Beto,Beto:TAP_IN:Ana", "ela sabe, e ele também")
	t.check(string.sub(w.shown, 1, 4) == "2:1:", "a tela liga o terreno 2 ao 1: " .. tostring(w.shown))
	w.go(300)
	near(w.vault[1], 100 * 300 + 20 * 300, "a máquina dela e 20% da dele")
	near(w.vault[2], 80 * 300, "ele ficou com 80%")
	near(w.vault[1] + w.vault[2], 200 * 300, "nenhum dinheiro inventado: o que entrou aqui saiu dali")
	w.go(1)
	t.eq(w.shown, "", "acabou o tempo")
	t.eq(w.ended, "2 time", "o gatinho voltou sozinho")
	t.eq(w.log[#w.log], "Ana:TAP_DONE:Beto", "ela sabe quanto ele trouxe")
	near(w.save(A).Brought, 6000, "no save")
	t.eq(w.save(A).Put, 1, "um gato posto na vida")
	t.check(math.abs(w.save(A).Ready - w.now - 2400) <= 2, "e 40 minutos de corda")
	t.eq(select(2, w.system.Put(A, 3)), "TAP_WIND", "ainda dando corda")
	w.go(2402)
	t.eq(w.system.Put(A, 3), true, "deu corda: pode de novo")
	near(R.Rate(4, 100), 0.8, "na casa do Xico, migalha")

	-- o teto: o novato na mansão
	w = world()
	w.system.Put(X, 4)
	w.go(300)
	near(w.vault[3], 4 * 300 + 1.6 * 300, "40% da máquina do Xico")
	near(w.vault[4], (650 - 1.6) * 300, "e só isso sai da Yara")

	-- um por vítima, um por ladrão
	w = world()
	w.system.Put(A, 2)
	t.eq(select(2, w.system.Put(A, 3)), "TAP_BUSY", "a Ana já tem um trabalhando")
	t.eq(select(2, w.system.Put(X, 2)), "TAP_TAKEN", "a máquina do Beto já tem um")
	t.eq(w.system.Put(X, 4), true, "outro ladrão em outra casa: pode")
	t.eq(select(2, w.system.Put(B, 2)), nil, "na própria máquina, nada")
	t.eq((w.system.Put(B, 2)), false, "nunca")
	t.eq((w.system.Put(B, 6)), false, "terreno vazio")
	-- as travas da invasão valem para ele
	w = world()
	w.why = "BASE_SHIELD"
	t.eq(select(2, w.system.Put(A, 2)), "BASE_SHIELD", "de escudo, protegida, porta fechada, da quadrilha: não")
	t.eq(w.save(A).Ready, 0, "e a corda não gasta")
	-- cheio: o que não cabe no cofre do ladrão não sai da vítima
	w = world()
	w.room[1] = 50
	w.system.Put(A, 2)
	w.go(10)
	near(w.vault[1], 100 * 10 + 50, "o cofre dela encheu")
	near(w.vault[2], 100 * 10 - 50, "e ele só perdeu o que coube")

	-- arrancar: só o dono ou a quadrilha dele, perto da caixinha
	w = world()
	w.system.Put(A, 2)
	w.go(60)
	t.eq(w.system.Cut(A, 2), false, "a Ana não arranca o próprio gato")
	t.eq(w.system.Cut(X, 2), false, "nem o Xico, que passou na rua")
	w.near = false
	t.eq(w.system.Cut(B, 2), false, "de longe não vale")
	w.near = true
	w.log = {}
	t.eq(w.system.Cut(B, 2), true, "o Beto arrancou")
	t.eq(table.concat(w.log, ","), "Ana:TAP_CUT:Beto,Beto:TAP_OFF:Ana", "os dois sabem")
	t.eq(w.ended .. w.shown, "2 cut", "e o fio some da praça")
	near(w.save(A).Brought, 20 * 60, "ela fica com o que ele já tinha trazido")
	t.check(math.abs(w.save(A).Ready - w.now - 480) <= 2, "arrancado cedo: 8 minutos de corda")
	w.go(10)
	near(w.vault[2], 80 * 60 + 100 * 10, "a máquina dele voltou inteira")
	t.eq(w.system.Cut(B, 2), false, "não há mais o que arrancar")
	w = world()
	w.system.Put(A, 2)
	w.gang = { [2] = "Q", [3] = "Q" }
	t.eq(w.system.Cut(X, 2), true, "o Xico é da quadrilha do Beto: ajuda")
	t.eq(w.log[#w.log], "Beto:TAP_OFF_BY:Xico", "e o Beto sabe quem foi")

	-- o vizinho que não está jogando: não perde nada, quem paga é o jogo, com o mesmo teto
	w = world()
	t.eq(w.system.Put(A, 7), true, "na casa do vizinho também dá")
	w.go(300)
	near(w.vault[1], 100 * 300 + 40 * 300, "20% da máquina dele, no teto da dela")
	t.eq(w.system.Cut(B, 7), false, "ninguém arranca por ele")
	w.system.OnPlotGone(7)
	t.eq(w.shown, "", "o vizinho foi embora: o gato volta")
	-- sair do jogo
	w = world()
	w.system.Put(A, 2)
	w.go(30)
	w.gone[2] = true
	w.system.OnPlayerRemoving(B)
	t.eq(w.shown .. w.log[#w.log], "Ana:TAP_GONE:Beto", "a vítima saiu: o gato volta com o que tem")
	w = world()
	w.system.Put(A, 2)
	w.go(30)
	w.system.OnPlayerRemoving(A)
	t.eq(w.shown, "", "o ladrão saiu: o fio some")
	t.check(w.save(A).Ready > w.now, "e a corda fica no save: sair e voltar não a dá de graça")
	w.go(5)
	near(w.vault[2], 80 * 30 + 100 * 5, "e a máquina do Beto volta inteira")
	-- o servidor caiu no meio: o save já tinha a corda cheia
	w = world()
	w.system.Put(A, 2)
	t.eq(w.save(A).Ready - T0, C.Last + 4800, "desde a hora em que pôs, até ele voltar")
	-- save só de leitura
	w = world()
	w.profiles[1].CanSave = false
	t.eq((w.system.Put(A, 2)), false, "save só de leitura: não põe")
	-- o envio caiu: a regra não
	w = world()
	w.broken = true
	t.eq(w.system.Put(A, 2), true, "pôs mesmo assim")
	w.go(10)
	near(w.vault[2], 80 * 10, "e puxa")
	t.eq(w.system.Cut(B, 2), true, "e arranca")

	-- quem começa a segurar o botão já fica sabendo se vai dar: perguntar não põe nada
	w = world()
	t.eq((w.system.Check(A, 2)), true, "pode")
	t.eq(w.save(A).Put .. " " .. tostring(w.shown), "0 nil", "e nada mudou")
	w.system.Put(A, 2)
	t.eq(select(2, w.system.Check(X, 2)), "TAP_TAKEN", "já tem um nesta máquina")
	t.eq(select(2, w.system.Check(A, 3)), "TAP_BUSY", "e ela já tem um trabalhando")

	-- o que a janela mostra
	w = world()
	t.eq(w.system.State(A).Ready .. " " .. tostring(w.system.State(A).On), "0 nil", "pronto para usar")
	w.system.Put(A, 2)
	w.go(60)
	local mine, his = w.system.State(A), w.system.State(B)
	t.eq(mine.On.Plot .. " " .. mine.On.Name .. " " .. mine.On.Until - T0 .. " " .. mine.On.Got, "2 Beto 300 1200", "o dela: onde, até quando e quanto já trouxe")
	t.eq(his.Bite.Name .. " " .. his.Bite.Until - T0, "Ana 300", "o que está na máquina dele")

	-- a caixinha da parede: do lado de fora, à vista de quem chega pelo portão, sem tapar porta, trava nem beiral ------------------------------------
	local Layout = t.require("ReplicatedStorage/Shared/HouseLayout")
	t.eq(#C.Box, #Config.PlotLook.House, "um lugar na parede de cada casa")
	for lv, at in C.Box do
		local house, w2, h2 = Layout.Shell(lv), C.BoxSize[1] / 2, C.BoxSize[2] / 2
		t.check(math.abs(at[1]) + w2 <= house.W / 2, "nível " .. lv .. ": cabe na parede")
		t.check(at[2] + h2 <= house.H - 0.4, "nível " .. lv .. ": embaixo do beiral")
		for _, clear in Layout.Clear(lv) do
			local out = at[1] + w2 <= clear.Min[1] or at[1] - w2 >= clear.Max[1] or at[2] + h2 <= clear.Min[2] or at[2] - h2 >= clear.Max[2]
			t.check(out or clear.Max[3] < 0, "nível " .. lv .. ": longe de " .. clear.Name)
		end
		t.check(at[2] <= 7.6, "nível " .. lv .. ": quem está no chão alcança")
	end

	-- onde ele entra no jogo -------------------------------------------------------------------------------------------------------------------------
	local function code(path)
		return t.readFile("avenida/src/" .. path)
	end
	local economy = code("ServerScriptService/Game/Economy.luau")
	local farm = string.match(economy, "local function farmTick.-\nend\n") or ""
	t.check(string.find(farm, "Registry.Tap.Pull", 1, true) ~= nil, "a máquina da vítima passa por ele")
	t.check(string.find(farm, "pcall(Registry.Tap.Pull", 1, true) ~= nil, "e um erro dele nunca para a máquina")
	t.check(string.find(economy, "Tap = if Registry.Tap and Registry.Tap.State then Registry.Tap.State(player) else nil", 1, true) ~= nil, "e vai no State")
	t.check(string.find(code("StarterPlayer/StarterPlayerScripts/PromptFilter.luau"), 'who == "Home"', 1, true) ~= nil, "o ARRANCAR só aparece para o dono e a quadrilha dele")
	local invasion = code("ServerScriptService/Game/Invasion.luau")
	local attach = string.match(invasion, "local function attachPrompts.-\nend\n") or ""
	t.check(string.find(attach, 'hook("Tap", "OnPlot", index)', 1, true) ~= nil, "o botão volta a cada casa refeita")
	local can = string.match(invasion, "function Invasion.CanTap.-\nend\n") or ""
	for _, need in { "blockedBy(", "isKnocked(", "racing(", "IsInside(", "OpenUntil", "DistanceSlack" } do
		t.check(string.find(can, need, 1, true) ~= nil, "a mesma trava do cofre: " .. need)
	end
	local main = code("ServerScriptService/Main.server.luau")
	local at, reset = string.find(main, 'table.insert(SYSTEMS, "Tap")', 1, true), string.find(main, 'table.insert(SYSTEMS, "Reset")', 1, true)
	t.check(at ~= nil and reset ~= nil and at < reset, "liga antes do Reset, que é o último")
	t.check(string.find(code("ServerScriptService/Game/Data.luau"), "Tap = { Put = 0, Brought = 0, Ready = 0 }", 1, true) ~= nil, "o campo novo do save tem padrão")
end
