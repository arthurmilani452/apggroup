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

	-- os dois entraram na mesma quadrilha com o gato na máquina: amigo não puxa luz de amigo
	do
		local w = world()
		w.system.Put(A, 2)
		w.go(60)
		local had = w.vault[1] - 100 * 60
		near(had, 20 * 60, "um minuto puxando")
		w.log = {}
		w.gang = { [1] = "Turma", [2] = "Turma" }
		w.go(1)
		t.eq(w.system.On(2), false, "no passo seguinte o gatinho vai embora")
		t.eq(w.ended, "2 gone", "sem fuga e sem faísca: ninguém o arrancou")
		t.eq(table.concat(w.log, ","), "Ana:TAP_MATE:Beto,Beto:TAP_MATE:Ana", "cada um lê o nome do outro, uma vez")
		t.eq(w.system.Pull(B, 100, 1), 0, "e nada mais sai da máquina dele")
		near(w.save(A).Brought, had, "o que ele já trouxe é dela")
		t.check(w.save(A).Ready > w.now, "e ele descansa como sempre")
		w.go(5)
		t.eq(#w.log, 2, "sem repetir")
		-- a quadrilha de um terceiro não muda nada
		w = world()
		w.system.Put(A, 2)
		w.gang = { [1] = "Turma", [3] = "Turma" }
		w.go(5)
		t.eq(w.system.On(2), true, "a Ana e o Xico são da mesma quadrilha: o gato do Beto fica")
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
	t.eq(#C.Box, #Config.PlotLook.House + 1, "um lugar na parede de cada casa e, no fim, o da portaria do prédio")
	local porch, spot = t.require("ReplicatedStorage/Shared/LevelBook").Porch, C.Box[#C.Box]
	t.check(math.abs(spot[1]) + C.BoxSize[1] / 2 <= porch.W / 2 and spot[2] <= 7.6, "portaria: cabe na parede, ao alcance")
	for ore = 2, 8 do -- a lanterna e a coluna de cada minério
		local lamp, side = porch.Lamps[ore], porch.Sides[ore]
		t.check(spot[2] + C.BoxSize[2] / 2 <= lamp[2] - 0.6 and math.abs(spot[1]) + C.BoxSize[1] / 2 <= side[1] - side[3], "portaria " .. ore .. ": embaixo da lanterna, sem encostar na coluna")
	end
	for _, clear in Layout.Clear(#Config.PlotLook.House) do -- a porta e as travas são as de sempre
		local w2, h2 = C.BoxSize[1] / 2, C.BoxSize[2] / 2
		local door = string.find(clear.Name, "Trava") ~= nil or string.find(clear.Name, "Porta") ~= nil
		t.check(not door or clear.Max[3] < 0 or spot[1] + w2 <= clear.Min[1] or spot[1] - w2 >= clear.Max[1] or spot[2] - h2 >= clear.Max[2], "portaria: longe de " .. clear.Name)
	end
	for lv = 1, #Config.PlotLook.House do
		local at = C.Box[lv]
		local house, w2, h2 = Layout.Shell(lv), C.BoxSize[1] / 2, C.BoxSize[2] / 2
		t.check(math.abs(at[1]) + w2 <= house.W / 2, "nível " .. lv .. ": cabe na parede")
		t.check(at[2] + h2 <= house.H - 0.4, "nível " .. lv .. ": embaixo do beiral")
		for _, clear in Layout.Clear(lv) do
			local out = at[1] + w2 <= clear.Min[1] or at[1] - w2 >= clear.Max[1] or at[2] + h2 <= clear.Min[2] or at[2] - h2 >= clear.Max[2]
			t.check(out or clear.Max[3] < 0, "nível " .. lv .. ": longe de " .. clear.Name)
		end
		t.check(at[2] <= 7.6, "nível " .. lv .. ": quem está no chão alcança")
	end

	-- o fio: da caixinha da parede, pelo chão, até a casa de quem pôs o gato ------------------------------------------------------------------------
	local function plot(n: number): any -- como o Workspace.Plots: num círculo de 160, virados para o meio da praça
		local a = math.rad(60 + 30 * n)
		return { X = 160 * math.cos(a), Z = 160 * math.sin(a), Fx = -math.cos(a), Fz = -math.sin(a) }
	end
	local function inside(p: any, base: any): (number, number) -- um ponto do mundo, no terreno: (para o lado, para a praça)
		local dx, dz = p.X - base.X, p.Z - base.Z
		return dx * base.Fz - dz * base.Fx, dx * base.Fx + dz * base.Fz
	end
	-- o que há em pé na praça (builder/plaza.py): { r, ângulo, o raio dele }
	local THINGS = { { 0, 0, 11.6 }, { 28, 90, 5.05 }, { 36.2, 135, 2.7 }, { 29.5, 45, 3.5 }, { 29.5, 225, 3.5 } }
	for _, a in { 105, 165, 195, 225, 255 } do -- os bancos, de costas para a grama: o assento, em três pedaços
		for side = -2.6, 2.6, 2.6 do
			table.insert(THINGS, { math.sqrt(37.4 ^ 2 + side ^ 2), a + math.deg(math.atan2(side, 37.4)), 1.2 })
		end
	end
	for _, a in { 105, 135, 165, 195, 225, 255, 30, 75, 285 } do -- os postes
		table.insert(THINGS, { 41.6, a, 0.8 })
	end
	local W = C.Wire
	local laps: { [number]: { any } } = {}
	for from = 1, 7 do
		for to = 1, 7 do
			if from ~= to then
				for level = 1, #C.Box do
					local label = `{from} para {to}, casa {level}`
					local a, b = plot(from), plot(to)
					local route = R.Route(a, b, level, from)
					local pts = route.Points
					local x, z = inside(pts[1], a)
					local box = C.Box[level]
					t.check(math.abs(x - box[1]) <= C.BoxSize[1] / 2 and math.abs(pts[1].Y - box[2]) <= C.BoxSize[2] / 2 and math.abs(z + 2) < 1, label .. ": sai da caixinha")
					x, z = inside(pts[#pts], b)
					t.check(math.abs(x - W.In[1]) < 0.01 and z < -2 and pts[#pts].Y == W.In[2] and not pts[#pts].Floor, label .. ": entra na parede da casa do ladrão")
					local floor, turns, corner = 0, 0, 0
					for i, p in pts do
						if i > 1 and i < #pts and not (p.Floor and pts[i - 1].Floor and pts[i + 1].Floor) then -- na parede, onde se vê de perto: o fio dobra, não quebra
							local q, n = pts[i - 1], pts[i + 1]
							local function high(at) -- no chão do quintal o fio anda por cima do piso
								return if at.Floor then 0.1 + W.Radius else at.Y
							end
							local ax, ay, az, bx, by, bz = p.X - q.X, high(p) - high(q), p.Z - q.Z, n.X - p.X, high(n) - high(p), n.Z - p.Z
							local size = math.sqrt((ax * ax + ay * ay + az * az) * (bx * bx + by * by + bz * bz))
							corner = math.max(corner, math.deg(math.acos(math.clamp((ax * bx + ay * by + az * bz) / size, -1, 1))))
						end
						if i > 1 and i < #pts then
							local q, n = pts[i - 1], pts[i + 1]
							local step = math.sqrt((p.X - q.X) ^ 2 + (p.Z - q.Z) ^ 2 + (if p.Floor ~= q.Floor then 0 else (p.Y - q.Y) ^ 2))
							t.check(step <= W.Step + 0.01, label .. ": os pontos são seguidos")
							if p.Floor and q.Floor and n.Floor then
								local one = math.atan2(p.Z - q.Z, p.X - q.X)
								local two = math.atan2(n.Z - p.Z, n.X - p.X)
								local turn = math.abs(math.deg(math.atan2(math.sin(two - one), math.cos(two - one))))
								turns = math.max(turns, turn)
							end
						end
						if p.Floor then
							floor += 1
							local r, angle = math.sqrt(p.X * p.X + p.Z * p.Z), math.deg(math.atan2(p.Z, p.X)) % 360
							if r < 45.1 then -- na praça: só do lado das casas, sem encostar em nada
								t.check(r > 30.2 and angle > 82 and angle < 278, `{label}: na volta da praça ({r}, {angle})`)
								for _, one in THINGS do
									local ox, oz = one[1] * math.cos(math.rad(one[2])), one[1] * math.sin(math.rad(one[2]))
									t.check(math.sqrt((p.X - ox) ^ 2 + (p.Z - oz) ^ 2) >= one[3] + W.Radius, `{label}: atravessa o que está em {one[1]}, {one[2]}`)
								end
							else -- no caminho ou no quintal de uma das duas casas, e do lado dela
								local x1, z1 = inside(p, a)
								local x2, z2 = inside(p, b)
								local mine = math.abs(x1) < 8 and z1 > -2.1 and z1 < 118
								local his = math.abs(x2) < 8 and z2 > -2.1 and z2 < 118
								t.check(mine or his, label .. ": nem na grama dos outros")
								local side, far = if mine then x1 else x2, if mine then z1 else z2
								t.check(if mine then side < -3 else side > 3, label .. ": sai de um lado e entra do outro: os dois fios de uma casa não se encostam")
								if far > 9 then
									t.check(math.abs(side) + W.Radius <= 3.98 and math.abs(side) > 3, label .. ": rente à beirada do caminho: " .. side)
								end
								t.check(math.sqrt((math.abs(side) - 5.7) ^ 2 + (far - 0.6) ^ 2) > 0.8, label .. ": longe da lâmpada do quintal")
							end
						end
					end
					t.check(turns < 40, `{label}: sem quina ({turns} graus)`)
					t.check(corner < 48, `{label}: nem na parede ({corner} graus)`)
					t.check(floor > 0.9 * #pts and #pts * W.Step < 420, label .. ": pelo chão")
					if level == 1 then
						laps[from * 10 + to] = pts
					end
				end
			end
		end
	end
	-- dois gatos ao mesmo tempo: na volta da praça cada casa tem a faixa dela, e eles só se tocam onde um cruza o outro
	for one, list in laps do
		for two, other in laps do
			if one < two and one // 10 ~= two // 10 and one % 10 ~= two % 10 then
				local stuck = 0
				for _, p in list do
					if p.Floor and p.X * p.X + p.Z * p.Z < 1300 then
						for _, q in other do
							if q.Floor and (p.X - q.X) ^ 2 + (p.Z - q.Z) ^ 2 < 0.09 then
								stuck += 1
								break
							end
						end
					end
				end
				t.check(stuck * W.Step <= 6, `{one} e {two}: um em cima do outro por {stuck * W.Step} studs`)
			end
		end
	end
	-- a notinha anda por ele: do gato para a casa do ladrão, sem dar pulo
	local route = R.Route(plot(2), plot(6), 3, 2)
	t.check(math.abs(route.Length - (#route.Points - 1) * W.Step) <= W.Step, "o comprimento")
	local before, moved = nil, 0
	for s = 0, route.Length, 0.4 do
		local x, y, z, floor, dx, dz = R.Along(route, s)
		if before then
			moved = math.max(moved, math.sqrt((x - before[1]) ^ 2 + (z - before[2]) ^ 2))
		end
		t.check(floor == true or y > 0, "na parede ele diz a altura")
		t.check(math.abs(dx * dx + dz * dz) <= 1.0001, "e para onde ela aponta")
		before = { x, z }
	end
	t.check(moved <= 0.45, "sem pulo: " .. moved)
	local x0, _, z0 = R.Along(route, -5)
	local x9, _, z9 = R.Along(route, route.Length + 5)
	t.check(x0 == route.Points[1].X and z0 == route.Points[1].Z and x9 == route.Points[#route.Points].X and z9 == route.Points[#route.Points].Z, "nas pontas ela para")

	-- os pedaços retos do fio: poucos, um emendado no outro, e nenhum foge do caminho
	local function pieces(points, loose, most)
		local list = R.Pieces(points, loose, most)
		local want, worst, longest = 1, 0, 0
		for _, p in list do
			t.eq(p[1], want, "cada pedaço começa onde o outro acabou")
			t.check(p[2] > p[1], "e anda para a frente")
			want = p[2]
			local a, b = points[p[1]], points[p[2]]
			local dx, dy, dz = b[1] - a[1], b[2] - a[2], b[3] - a[3]
			local size = math.sqrt(dx * dx + dy * dy + dz * dz)
			longest = math.max(longest, size)
			for i = p[1] + 1, p[2] - 1 do
				local px, py, pz = points[i][1] - a[1], points[i][2] - a[2], points[i][3] - a[3]
				local k = math.clamp((px * dx + py * dy + pz * dz) / (size * size), 0, 1)
				worst = math.max(worst, math.sqrt((px - dx * k) ^ 2 + (py - dy * k) ^ 2 + (pz - dz * k) ^ 2))
			end
		end
		t.eq(want, #points, "até a outra ponta")
		return #list, worst, longest
	end
	local line = {}
	for i = 0, 20 do
		table.insert(line, { i * 1.5, 0.3, 0 })
	end
	local n, _, long = pieces(line, 0.05, 12)
	t.eq(n, 3, "reto: um pedaço comprido depois do outro")
	t.check(long <= 12, "sem passar do maior")
	local most, light = 0, 0
	for from = 1, 7 do
		for to = 1, 7 do
			if from ~= to then
				local points = {}
				for _, at in R.Route(plot(from), plot(to), 4, from).Points do
					table.insert(points, { at.X, if at.Floor then 0.4 else at.Y, at.Z })
				end
				local many, off = pieces(points, W.Loose[1], W.Piece)
				local few, far = pieces(points, W.Loose[2], W.Piece)
				t.check(off <= W.Loose[1] and far <= W.Loose[2], "nenhum foge do caminho")
				most, light = math.max(most, many), math.max(light, few)
			end
		end
	end
	t.check(most <= 130, "o fio mais comprido em poucas peças: " .. most)
	t.check(light <= 0.75 * most, "e em menos ainda nos gráficos leves: " .. light)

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
