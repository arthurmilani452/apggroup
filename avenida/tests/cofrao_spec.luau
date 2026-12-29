-- Banco Cofrão (o golpe da zona 6): a conta do dinheiro, as fases, a furadeira que esquenta, as pilhas de cada um e os lugares do prédio
local roblox = require("@lune/roblox")

return function(t)
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3 -- o BagRules faz conta com eles
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local R = t.require("ReplicatedStorage/Shared/CofraoRules")
	local NoteRules = t.require("ReplicatedStorage/Shared/NoteRules")
	local Drops = t.require("ReplicatedStorage/Shared/Drops")
	local Rng = t.require("ReplicatedStorage/Shared/Rng")
	local HeistBook = t.require("ReplicatedStorage/Shared/HeistBook")
	local BagRules = t.require("ReplicatedStorage/Shared/BagRules")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local C, H = Config.Cofrao, Config.BigHeists.Cofrao

	---------------------------------------------------------------------
	-- O dinheiro, na mesma escada das zonas 1 a 5
	---------------------------------------------------------------------
	local ladder = { "Pastelaria", "Quiosque", "Posto", "Eletronicos", "Joalheria" }
	local S = Config.Shops
	local step = (S.Joalheria.Money / S.Pastelaria.Money) ^ (1 / 4)
	t.check(math.abs(H.Register / (S.Joalheria.Money * step) - 1) < 0.03, "o caixa da zona 6 segue a escada dos caixas")
	t.eq(H.Full, 3 * H.Register, "o golpe cheio vale três caixas")
	t.eq(H.Money, H.Full / 2, "o básico é a metade")
	local sum = 0
	for _, value in R.Values do
		sum += value
	end
	t.eq(sum, H.Full, "as 14 pilhas somam o golpe cheio")
	-- por minuto: ida, segurar, 6 s de folga e a volta com o malote, na velocidade de quem está em cada zona (o nível da esteira)
	local LEVEL = { 0, 7, 20, 34, 47 }
	local function perMinute(money: number, start: number, hold: number, level: number): number
		local speed = Config.Treadmill.Base + Config.Treadmill.Per * level
		local far = Config.Map.PlotRadius + start + 35
		return money * 60 / (far / speed + hold + 6 + far / (speed * Config.Carry.SpeedMult))
	end
	local rate = {}
	for i, id in ladder do
		rate[i] = perMinute(S[id].Money, S[id].Start, S[id].Hold, LEVEL[i])
	end
	local target = rate[5] * (rate[5] / rate[1]) ^ (1 / 4)
	local cycle = (H.Reopen + C.Drill.Seconds + C.Scene + C.Open + C.Closing) / 60
	-- com a corrida de 25/12 as lojas rendem uns 40% a mais por minuto (a ida e a volta encurtaram) e o Banco, que espera a furadeira e a porta, não: o
	-- prêmio e os tempos dele ficaram os de sempre, e a parte dele na escada desceu de 0,8 para perto de 0,6
	local share = 0.75 * H.Full / cycle / target
	t.check(share > 0.55 and share < 1.25, ("três de cada quatro pilhas: perto do que a zona 6 pede por minuto (%.2f)"):format(share))
	t.check(H.Full / cycle < 1.5 * target, "nem quem pega tudo dispara na frente da escada")
	t.check(H.Reopen >= 240 and H.Reopen <= 300, "reabre de 4 a 5 minutos")
	for _ = 1, 40 do
		local out = Drops.Roll("Cofrao", Rng.new(_), { Weapons = {}, Blueprints = {} })
		t.check(out.Parts >= 1, "a entrega sorteia os achados do Banco")
	end

	-- só aparece na lista de golpes com a zona 6 aberta
	local listed = HeistBook.Find("Cofrao")
	t.eq(listed ~= nil, Config.Map.ActiveZones >= H.Zone, "o Banco só está no celular quando a zona dele abre")
	if listed then
		t.eq(listed.At.X, Config.Map.AvenueStartX + H.Zone * Config.Map.ZoneLength - H.Back)
		t.eq(listed.At.Z, H.Side * (Config.Route.ShopZ + H.Deep))
		t.check(listed.At.Out ~= nil, "a porta não olha de frente para a rua")
	end

	---------------------------------------------------------------------
	-- A furadeira
	---------------------------------------------------------------------
	t.eq(R.Speed(0), 0)
	t.eq(R.Speed(1), 1)
	t.eq(R.Speed(2), 1.5)
	t.eq(R.Speed(4), 2.5)
	t.eq(R.Speed(9), 2.5, "no máximo duas vezes e meia")

	-- anda até `untilAt` de décimo em décimo; toca o ESFRIAR quando o calor passa de `cool` (nil = nunca)
	local function play(run: any, from: number, untilAt: number, crew: number, cool: number?): ({ string }, number)
		local seen, now = {}, from
		while now < untilAt and run.Phase == "Drilling" do
			now += 0.1
			for _, what in R.Step(run, now, crew) do
				table.insert(seen, what)
			end
			if cool and run.Heat >= cool then
				R.Cool(run, now)
			end
		end
		return seen, now
	end

	local run = R.New(0)
	t.eq(run.Phase, "Ready")
	t.eq(R.Start(run, 0), true)
	t.eq(R.Start(run, 0), false, "já está furando: outro E não recomeça")
	local seen, done = play(run, 0, 60, 1, 0.75)
	t.eq(table.concat(seen, ","), "opening", "esfriando na hora certa não ferve nunca")
	t.check(math.abs(done - 20) < 0.25, "sozinho: 20 segundos")

	run = R.New(0)
	R.Start(run, 0)
	seen, done = play(run, 0, 60, 2, 0.75)
	t.check(math.abs(done - 20 / 1.5) < 0.25, "de dois: uma vez e meia mais depressa")

	run = R.New(0)
	R.Start(run, 0)
	seen, done = play(run, 0, 90, 1)
	t.check(#seen >= 3 and seen[1] == "boil" and seen[#seen] == "opening", "sem ninguém tocar: ferve, engasga e termina assim mesmo")
	t.check(done > 23 and done < 32, "ferver atrasa, nunca quebra")

	-- o toque: no verde não muda nada; no amarelo e no vermelho zera; fervendo, tarde demais
	run = R.New(0)
	R.Start(run, 0)
	play(run, 0, 2, 1)
	local before = run.Heat
	local ok, why = R.Cool(run, 2)
	t.eq(ok, false)
	t.eq(why, "cold")
	t.eq(run.Heat, before, "tocar cedo não atrapalha")
	play(run, 2, C.Heat.Boil * C.Heat.Yellow + 0.2, 1)
	t.eq(R.Zone(run.Heat), "Yellow")
	t.eq(R.Cool(run, 4), true)
	t.eq(run.Heat, 0)
	seen = play(run, 4, 4 + C.Heat.Boil + C.Heat.Slack + 0.2, 1)
	t.eq(seen[1], "boil")
	local p = run.Progress
	ok, why = R.Cool(run, run.At)
	t.eq(why, "stall")
	play(run, run.At, run.StallUntil - 0.15, 1)
	t.eq(run.Progress, p, "fervendo a broca não anda")
	play(run, run.At, run.At + 1, 1)
	t.check(run.Progress > p, "depois do engasgo ela volta sozinha, sem pedir de novo")

	-- sem ninguém perto: para, espera, e quem volta continua de onde estava; ninguém volta: vai embora
	run = R.New(0)
	R.Start(run, 0)
	play(run, 0, 5, 1)
	p = run.Progress
	seen = play(run, 5, 5 + C.Drill.Alone - 1, 0)
	t.eq(table.concat(seen, ","), "alone")
	t.eq(run.Progress, p, "o que já furou não volta")
	seen = play(run, run.At, run.At + 1, 1)
	t.eq(seen[1], "back")
	t.check(run.Progress > p)
	seen = play(run, run.At, run.At + C.Drill.Alone + 1, 0)
	t.eq(table.concat(seen, ","), "alone,reset")
	t.eq(run.Phase, "Ready")
	t.eq(run.Progress, 0)

	-- um engasgo do servidor não termina a porta nem ferve no susto
	run = R.New(0)
	R.Start(run, 0)
	R.Step(run, 19, 1)
	t.eq(run.Phase, "Drilling")
	t.check(run.Progress < 0.1)

	---------------------------------------------------------------------
	-- As fases com hora marcada
	---------------------------------------------------------------------
	run = R.New(100, 30)
	t.eq(run.Phase, "Closed")
	t.eq(R.Start(run, 101), false, "fechado não começa")
	t.eq(#R.Step(run, 129.9, 3), 0)
	t.eq(R.Step(run, 130, 0)[1], "ready")
	R.Start(run, 130)
	run.Progress = 0.9999
	t.eq(R.Step(run, 130.1, 1)[1], "opening")
	t.check(math.abs(run.Until - 133.3) < 1e-6, "a cena da porta")
	t.eq(R.Step(run, 133.3, 1)[1], "open")
	t.check(math.abs(run.Until - 145.3) < 1e-6, "doze segundos certos, mesmo que o laço atrase")
	t.eq(#R.Step(run, 145.2, 0), 0)
	t.eq(R.Step(run, 145.35, 0)[1], "closing")
	t.eq(R.Step(run, 147.8, 0)[1], "closed")
	t.check(math.abs(run.Until - (147.7 + H.Reopen)) < 1e-6)
	t.eq(table.concat(R.Step(run, 147.7 + H.Reopen + 5, 0), ","), "ready")
	t.eq(R.Cool(run, 500), false)

	---------------------------------------------------------------------
	-- O que a tela completa sozinha
	---------------------------------------------------------------------
	run = R.New(0)
	R.Start(run, 0)
	R.Step(run, 0.1, 3)
	local view = R.View(run)
	t.eq(view.Crew, 3)
	local progress, heat = R.At(view, 2.1)
	for i = 2, 21 do
		R.Step(run, i / 10, 3)
	end
	t.check(math.abs(progress - run.Progress) < 1e-6 and math.abs(heat - run.Heat) < 1e-6, "a tela chega no mesmo número do servidor")
	progress, heat = R.At(view, 900)
	t.check(progress == 1 and heat == 1, "sem notícia do servidor, para no fim do mostrador")
	run.Heat, run.StallUntil = 1, run.At + 3
	view = R.View(run)
	t.eq(view.Rate, 0, "fervendo o progresso para")
	progress, heat = R.At(view, run.At + 1.5)
	t.check(math.abs(heat - 0.5) < 1e-6, "e o ponteiro desce no tempo do engasgo")
	t.eq(R.Zone(0.2) .. R.Zone(C.Heat.Yellow) .. R.Zone(C.Heat.Red), "GreenYellowRed")

	---------------------------------------------------------------------
	-- As pilhas
	---------------------------------------------------------------------
	t.eq(#C.Piles, 14)
	t.check(#C.Piles <= Config.NoteRain.Most, "uma marca de bits dá conta")
	local tube = C.Tube.In
	for i, pile in C.Piles do
		local x, z = pile[2], pile[3]
		t.check(C.Models[pile[1]] ~= nil and C.Values[pile[1]] ~= nil, "pilha sem modelo ou valor: " .. tostring(pile[1]))
		t.check(R.InVault(x, 0, z) and math.abs(x) <= 17.5 and z <= 62 and z >= 37, "pilha fora do cofre: " .. i)
		t.check(math.abs(x) >= 4.5, "o corredor do meio fica livre: " .. i)
		t.check(math.sqrt((x - tube[1]) ^ 2 + (z - tube[3]) ^ 2) >= 5, "na boca do tubo: " .. i)
		for j = i + 1, #C.Piles do
			t.check(math.sqrt((x - C.Piles[j][2]) ^ 2 + (z - C.Piles[j][3]) ^ 2) >= 6, ("pilhas %d e %d coladas"):format(i, j))
		end
	end
	-- a volta inteira dá tempo: nem de graça, nem impossível para quem ainda anda devagar (era 0,7 do tempo da porta com a corrida de antes de 25/12)
	local path, at = 0, { X = 0, Z = 32 }
	for _, i in { 1, 2, 3, 4, 5, 6, 7, 14, 13, 12, 11, 10, 9, 8 } do
		local q = R.Points[i]
		path += math.sqrt((q.X - at.X) ^ 2 + (q.Z - at.Z) ^ 2)
		at = q
	end
	local slow = Config.Treadmill.Base * Config.Carry.SpeedMult
	t.check(path / slow < C.Open and path / slow > 0.5 * C.Open, ("a volta das 14 leva %.1f s na velocidade mais baixa"):format(path / slow))

	local mask = 0
	local got = R.Touch(mask, { X = 0, Z = 38.5 }, { X = -14, Z = 38.5 }, C.Reach)
	t.check(table.find(got, 1) ~= nil, "passou por cima da primeira")
	for _, i in got do
		mask = NoteRules.Add(mask, i)
	end
	t.eq(#R.Touch(mask, { X = 0, Z = 38.5 }, { X = -14, Z = 38.5 }, C.Reach), 0, "cada lugar uma vez só")
	t.eq(#R.Touch(0, { X = 0, Z = 34 }, { X = 0, Z = 62 }, C.Reach), 0, "pelo corredor não se pega nada")
	t.eq(R.Total(0), 0)
	t.eq(R.Total(2 ^ 14 - 1), H.Full)
	t.eq(R.Total(1), C.Values.Nota)

	-- o malote cresce, sempre para cima, do primeiro ao último, dentro do que o saco aguenta
	local last, size = R.Weight(C.Values.Nota)
	t.eq(size, 1)
	for amount = 60000, H.Full, 30000 do
		local weight, now = R.Weight(amount)
		t.check(weight >= last and now >= size, "o malote nunca encolhe")
		last, size = weight, now
	end
	t.eq(size, C.Bag)
	t.eq(last, 1)
	t.check(BagRules.Scale(last) > 1.4 * BagRules.Scale((R.Weight(1))), "dá para ver que encheu")

	---------------------------------------------------------------------
	-- Os lugares, os robôs e a porta
	---------------------------------------------------------------------
	t.check(R.AtDoor(0, 3, 27) and R.AtDoor(-7, 3, 25), "na frente da porta")
	t.check(not R.AtDoor(0, 3, 14) and not R.AtDoor(0, 3, 36), "longe, ou do lado de dentro, não ajuda")
	t.check(not R.AtDoor(0, 16, 27), "nem de cima")
	t.check(R.InVault(0, 3, 32) and R.InVault(19, 3, 63) and not R.InVault(0, 3, 29), "o vão da porta já é cofre")
	t.check(R.InRoom(C.Sewer.Room[1], 3, C.Sewer.Room[3]) and not R.InLobby(C.Sewer.Room[1], 3, C.Sewer.Room[3]))
	t.check(R.InLobby(0, 3, 14) and not R.InLobby(0, 3, -3), "os robôs não descem os degraus")
	t.eq(R.Noticed(10, false, 10.5), false)
	t.eq(R.Noticed(10, false, 11), true)
	t.eq(R.Noticed(10, true, 15), false, "quem veio pelo bueiro ganha um tempo")
	t.eq(R.Noticed(10, true, 10 + C.Robots.Sneak), true)
	t.eq(R.DoorTurn("Ready", 0), 0)
	t.eq(R.DoorTurn("Opening", C.Scene), 0)
	t.eq(R.DoorTurn("Opening", C.Scene * 0.6), 0, "primeiro as trancas e o volante")
	t.eq(R.DoorTurn("Opening", 0), 1)
	t.eq(R.DoorTurn("Open", 5), 1)
	t.eq(R.DoorTurn("Closing", C.Closing), 1)
	t.eq(R.DoorTurn("Closing", 0.1), 0)
	-- o tubo solta a pessoa na praça, longe do prédio
	t.eq(C.Tube.Land[2], C.Plaza)
	t.check(C.Tube.Land[3] - C.Tube.Spread < -12 and not R.InLobby(C.Tube.Land[1], 3, C.Tube.Land[3]))
	-- cuspido: cada um cai num lugar, sem bater na coluna de moedas (x 25,8, raio 3,2) nem voltar na parede
	local seen = {}
	for n = 1, 4 do
		local vx, vy, vz = R.Launch(n, 196.2)
		local x, y, z, age = C.Tube.Out[1], C.Tube.Out[2], C.Tube.Out[3] - C.Tube.Clear, 0
		while y > C.Plaza + 3 or vy > 0 do
			x, y, z, vy, age = x + vx / 240, y + vy / 240, z + vz / 240, vy - 196.2 / 240, age + 1 / 240
			t.check(math.sqrt((x - 25.8) ^ 2 + (z + 4.6) ^ 2) > 3.2 + 1.2, "longe da coluna")
		end
		t.check(math.abs(z - C.Tube.Land[3]) < 0.6 and math.abs(x - C.Tube.Land[1]) <= C.Tube.Spread + 0.3, "cai em Land")
		t.check(age > 0.3 and age < 0.7, "um pulo curto")
		seen[n] = math.floor(x + 0.5)
	end
	t.check(seen[1] ~= seen[2] and seen[2] ~= seen[3] and seen[1] ~= seen[3], "um não cai em cima do outro")
	t.eq(seen[4], seen[1])
	t.check(C.Tube.Gap * 3 > 0.7, "o quarto só sai quando o primeiro já caiu")
	t.eq(C.Sewer.Street[2], C.Plaza)
	t.check(Config.Weapons[C.Sewer.Weapon] ~= nil and Config.Weapons[H.Weapon] ~= nil)
	local guard = Config.Guards[C.Robots.Kind]
	t.check(guard ~= nil and Config.GuardLook.Kinds[C.Robots.Kind] ~= nil, "o robô tem corpo e força")
	local worst = 2 * guard.Damage / guard.Cooldown * (guard.Health / Config.Weapons.TacoAluminio.Damage) * Config.Weapons.TacoAluminio.Cooldown
	t.check(worst < Config.Upgrades.Stamina.Base, "com o taco de alumínio dá para derrubar os dois sozinho")

	---------------------------------------------------------------------
	-- A tela e a cena: as contas do que se vê
	---------------------------------------------------------------------
	-- quanto falta para a porta abrir, no passo de agora
	run = R.New(0)
	R.Start(run, 0)
	R.Step(run, 0.1, 1)
	view = R.View(run)
	t.check(math.abs(R.Left(view, 0.1) - (C.Drill.Seconds - 0.1)) < 1e-6 and math.abs(R.Left(view, 5.1) - (C.Drill.Seconds - 5.1)) < 1e-6, "de um em um, no relógio de verdade")
	R.Step(run, 0.2, 2)
	t.check(R.Left(R.View(run), 0.2) < 0.7 * C.Drill.Seconds, "chegou mais um: a conta cai na hora")
	run.Heat, run.StallUntil = 1, 3.2
	view = R.View(run)
	t.check(math.abs(R.Left(view, 0.2) - R.Left(view, 1.2) - 1) < 1e-6, "fervendo, o engasgo entra na conta")
	R.Step(run, 4, 0)
	view = R.View(run)
	t.eq(R.Left(view, 4), R.Left(view, 9), "sem ninguém na porta a conta para")

	-- a porta abrindo: a furadeira sai da frente e as trancas recolhem em roda antes de a porta girar; no fim, as trancas batem
	local L = Config.CofraoLook
	local spins, opened = nil, 0
	for i = 0, 64 do
		local left = C.Scene * (1 - i / 64)
		local turn, wheel = R.DoorTurn("Opening", left), R.Wheel("Opening", left)
		for pin = 1, C.Door.Pins do
			local out = R.Pin(pin, "Opening", left)
			t.check(out >= 0 and out <= 1 and (turn == 0 or out == 1), "a porta só gira com as doze trancas recolhidas")
			t.check(pin == 1 or out <= R.Pin(pin - 1, "Opening", left), "uma depois da outra")
		end
		t.check(turn == 0 or R.Aside("Opening", left) >= 0.98, "a furadeira já saiu da frente")
		t.check(spins == nil or math.abs(wheel) >= math.abs(spins) - 1e-9, "o volante não volta no meio")
		spins, opened = wheel, turn
	end
	t.eq(opened, 1)
	t.check(math.abs(spins :: number) >= 270, "o volante roda para valer")
	t.eq(R.Pin(5, "Drilling", 0) + R.Aside("Drilling", 0) + R.Wheel("Drilling", 0), 0)
	t.eq(R.Pin(12, "Open", 3), 1)
	t.eq(R.Aside("Open", 3), 1)
	for i = 0, 24 do
		local left = C.Closing * (1 - i / 24)
		if R.Pin(1, "Closing", left) < 1 then
			t.eq(R.DoorTurn("Closing", left), 0, "a tranca só bate com a porta no lugar")
		end
	end
	t.eq(R.Pin(12, "Closing", 0), 0)
	t.eq(R.Wheel("Closing", 0), 0)

	-- quem está onde a porta passa é levado para fora do caminho dela, e só ele
	local hinge = C.Door.Hinge
	local function off(x: number, z: number): number
		return math.sqrt((x - hinge[1]) ^ 2 + (z - hinge[3]) ^ 2)
	end
	for _, p in { { 0, 24 }, { -3.4, 22.6 }, { 3, 21 }, { -6.5, 27.5 }, { 8, 20 }, { 5, 28.5 } } do
		local x, z = R.Clear(p[1], p[2])
		t.check(off(x, z) >= L.Sweep - 1e-6, "ainda está no caminho da porta")
		t.check(x > C.Lobby[1] + 2 and x < C.Lobby[2] - 2 and z > 3 and z < 29.5, "saiu para dentro da parede")
	end
	for _, p in { { -14, 25 }, { 0, 6 }, { 20, 26 }, { 0, 40 }, { -34, 14 } } do
		local x, z = R.Clear(p[1], p[2])
		t.check(x == p[1] and z == p[2], "quem está fora do caminho não se mexe")
	end
	local ax, _, az = L.Drill.Aside[1], 0, L.Drill.Aside[3]
	t.check(off(ax, az) > L.Sweep + 3, "a furadeira espera fora do caminho da porta")

	-- as moedas rolam do cofre para o saguão, param e caem
	for i = 1, L.Coins.Count do
		local before
		for step = 0, 70 do
			local coin = R.Coin(i, step / 10)
			if coin then
				t.check(coin.X > C.Lobby[1] + 1 and coin.X < C.Lobby[2] - 1 and coin.Z > 2 and coin.Z <= 36, "moeda na parede")
				t.check(before == nil or coin.Z <= before + 1e-6, "sempre para fora")
				before = coin.Z
			end
		end
		local lying = R.Coin(i, 7)
		t.check(lying ~= nil and lying.Tilt == 1, "no fim, deitada")
	end

	-- o tubo: sai de dentro do cofre, sobe, dá a volta e acaba na boca da fachada, sem pulo no caminho
	local x0, y0, z0 = R.Tube(0)
	t.check(math.abs(x0 - C.Tube.In[1]) < 0.01 and math.abs(z0 - C.Tube.In[3]) < 0.01 and y0 < 4, "começa na cabine do cofre")
	local x1, y1, z1, dx, dy, dz = R.Tube(1)
	t.check(math.abs(x1 - C.Tube.Out[1]) < 0.01 and math.abs(y1 - C.Tube.Out[2]) < 0.01 and math.abs(z1 - C.Tube.Out[3]) < 0.01, "acaba na boca da rua")
	t.check(dz < -0.99 and math.abs(dx) < 0.05 and math.abs(dy) < 0.1, "sai olhando para a praça")
	local px, py, pz = x0, y0, z0
	local long = 0
	for i = 1, 200 do
		local x, y, z = R.Tube(i / 200)
		local step200 = math.sqrt((x - px) ^ 2 + (y - py) ^ 2 + (z - pz) ^ 2)
		t.check(step200 < 0.8, "um pulo no tubo")
		long += step200
		px, py, pz = x, y, z
	end
	t.check(long > 60 and long < 110, "o cano inteiro")

	-- as tomadas da cena: dentro do saguão, longe da porta que gira, e o alvo cabe também no celular em pé
	local total = 0
	for _, shot in L.Scene.Shots do
		total += shot.For
	end
	t.check(math.abs(total - C.Scene) < 1e-6, "as tomadas somam a cena")
	for i = 0, 63 do
		local now = C.Scene * i / 64
		for _, aspect in { 16 / 9, 844 / 390, 390 / 844 } do
			local eye, look, lens = R.Shot(now, aspect)
			t.check(R.InLobby(eye[1], eye[2], eye[3]) and eye[1] > -25 and eye[1] < 25 and eye[3] > 3 and eye[2] > 2 and eye[2] < 18, "a câmera entrou na parede")
			t.check(lens >= 30 and lens <= 95 and look[3] > eye[3] + 5, "a câmera olha para o cofre")
			t.check(R.DoorTurn("Opening", C.Scene - now) == 0 or off(eye[1], eye[3]) > L.Sweep, "a porta bate na câmera")
		end
	end

	-- a placa no pé da tela: em nenhum aparelho ela cobre as armas, o dinheiro, os dois botões, o de atacar, os da fuga nem os do Roblox, e o meio da
	-- tela continua do jogo (as mesmas contas do hudlayout_spec). Só com o celular em pé ela fica no lugar dos dois botões, que o Hud esconde enquanto
	-- ela está ali (menu_tela_spec): furando o cofre, o MENU não abre mesmo
	local HudLayout = t.require("ReplicatedStorage/Shared/HudLayout")
	local UI = Config.UI
	local plate = L.Plate
	for _, view in {
		{ 812, 375, true }, { 750, 381, true }, { 667, 375, true }, { 640, 360, true }, { 800, 360, true }, { 832, 440, true }, { 390, 844, true }, { 360, 640, true },
		{ 1180, 820, true }, { 1375, 1032, true }, { 820, 1180, true }, { 1280, 720, false }, { 1366, 657, false }, { 800, 450, false }, { 1920, 1080, false }, { 2560, 1080, false },
	} do
		local w, h, touch = view[1], view[2], view[3]
		local k = math.clamp(math.min(w / UI.Scale.RefW, h / UI.Scale.RefH), UI.Scale.Min, UI.Scale.Max)
		local screen = { W = w, H = h, Touch = touch, Scale = k, Inset = UI.TopInset, Dock = HudLayout.Slot(touch, k) + UI.Weapons.Rise, DockW = HudLayout.DockWidth(7, touch, k) }
		local at = HudLayout.Of(screen)
		local small = math.min(w, h) <= UI.Escape.SmallScreen
		local free = { at.Stats, at.Dock, HudLayout.EscapeRect(screen, 3) }
		if not at.Upright then
			table.insert(free, at.Row)
		end
		if touch then
			table.insert(free, HudLayout.Attack(screen))
			table.insert(free, if small then { X = 29, Y = h - 93, W = 74, H = 74 } else { X = 58, Y = h - 186, W = 148, H = 148 })
			table.insert(free, if small then { X = w - 95, Y = h - 90, W = 70, H = 70 } else { X = w - 170, Y = h - 210, W = 120, H = 120 })
		end
		for _, size in { { plate.W, plate.H }, { plate.Slim, plate.H }, { L.Rest.W, L.Rest.H } } do
			local foot = (at.Ledge or at.Breath.Y + at.Breath.H) - plate.Gap * k
			local x, mul = HudLayout.Plate(screen, foot, size[1], size[2])
			local rect = { X = x - size[1] * k * mul / 2, Y = foot - size[2] * k * mul, W = size[1] * k * mul, H = size[2] * k * mul }
			local where = ("%dx%d: a placa de %d (%d,%d %dx%d)"):format(w, h, size[1], rect.X, rect.Y, rect.W, rect.H)
			t.check(mul >= 0.85 and mul <= 1 and rect.X >= 0 and rect.X + rect.W <= w, where .. " sai da tela ou encolhe demais")
			for i, r in free do
				t.check(rect.X >= r.X + r.W or r.X >= rect.X + rect.W or rect.Y >= r.Y + r.H - 0.5 or r.Y >= rect.Y + rect.H - 0.5, where .. " cobre o " .. i)
			end
			local half = math.max(w * 0.1, h * 0.07)
			local low = if h > w and h < 700 then 0.59 else 0.66 -- (no menor celular, em pé, ela encosta nos pés do boneco: não cabe mais embaixo)
			t.check(rect.Y >= h * low or rect.X >= w / 2 + half or rect.X + rect.W <= w / 2 - half, where .. " fica no meio da tela")
		end
	end

	-- a montanha do fundo some de cima para baixo com as pilhas de cada um
	t.eq(R.Layers(0), 4)
	t.eq(R.Layers(14), 0)
	for n = 1, 14 do
		t.check(R.Layers(n) <= R.Layers(n - 1), "a montanha não volta")
	end
	t.eq(R.Taken(2 ^ 14 - 1), 14)
	t.eq(R.Taken(nil), 0)
	t.eq(R.Taken(5), 2)

	---------------------------------------------------------------------
	-- Quem leva dinheiro do Banco: o tutorial terminado e a arma que ele pede (ou uma melhor). Furar, qualquer um fura
	---------------------------------------------------------------------
	local DONE = Config.Tutorial.Steps + 1
	local function own(...: string): { [string]: number }
		local list = { Soco = 1 }
		for _, id in { ... } do
			list[id] = 1
		end
		return list
	end
	local FAST = { Level = 60 } -- a esteira que dá os 200 km/h que a zona 6 pede
	local function ask(want: boolean, key: string?, step: any, weapons: any, what: string, tread: any?)
		local ok, why = R.May({ Tutorial = step, Weapons = weapons, Treadmill = tread or FAST })
		t.eq(ok, want, what)
		t.eq(why, key, what .. ": o motivo")
	end
	ask(false, "COFRAO_TUTORIAL", 0, own(), "a conta recém-criada não leva nada")
	for step = 1, Config.Tutorial.Steps do
		ask(false, "COFRAO_TUTORIAL", step, own("TacoAluminio", "Pistola"), "no passo " .. step .. " do tutorial, nem com a arma")
	end
	-- arma por arma, só com o Soco de companhia
	local LETS = { Soco = false, Chinelo = false, TacoMadeira = false, PeDeCabra = false, Estilingue = false, TacoAluminio = true, Pistola = true, LancaRede = true, EscopetaEspuma = true, BazucaGrana = true }
	for id, def in Config.Weapons do
		t.check(LETS[id] ~= nil, "arma nova no jogo: diga aqui se ela abre o Banco (" .. id .. ")")
		ask(LETS[id], if LETS[id] then nil else "COFRAO_WEAPON", DONE, own(id), id)
		t.eq(LETS[id], def.Index >= Config.Weapons[H.Weapon].Index, id .. ": a que o golpe pede, ou uma melhor")
	end
	ask(false, "COFRAO_WEAPON", DONE, own("Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue"), "todas as de antes juntas não valem uma")
	ask(true, nil, DONE, own("Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio"), "quem jogou até a zona 5")
	ask(false, "COFRAO_SPEED", DONE, own("TacoAluminio"), "com a arma, correndo a 198 km/h", { Level = 59 })
	ask(false, "COFRAO_WEAPON", DONE, own("Estilingue"), "sem a arma e devagar: primeiro a arma", { Level = 0 })
	-- save estranho não abre a porta nem derruba o servidor
	ask(false, "COFRAO_TUTORIAL", nil, own("TacoAluminio"), "sem o passo do tutorial")
	ask(false, "COFRAO_WEAPON", DONE, nil, "sem a lista de armas")
	ask(false, "COFRAO_WEAPON", DONE, { TacoAluminio = 0 }, "arma no nível 0 não é arma")
	ask(false, "COFRAO_WEAPON", DONE, "TacoAluminio", "lista torta")
	t.eq(select("#", R.May(nil)), 2)
	t.eq((R.May(nil)), false, "o save ainda não chegou: não leva")
	t.eq(select(2, R.May(nil)), nil, "e não há o que dizer")
	-- o malote do Banco que outra pessoa derrubou: a mesma pergunta. Os das lojas e das invasões seguem como sempre
	local bag = { Kind = "shop", ShopId = C.Id, Amount = H.Full }
	local new, bare, armed = { Tutorial = 0, Weapons = own() }, { Tutorial = DONE, Weapons = own("Estilingue") }, { Tutorial = DONE, Weapons = own(H.Weapon), Treadmill = FAST }
	for i, row in { { new, false, "COFRAO_TUTORIAL" }, { bare, false, "COFRAO_WEAPON" }, { armed, true, nil } } :: { { any } } do
		local ok, why = R.MayPick(bag, row[1])
		t.eq(ok, row[2], "o malote do Banco no chão, pessoa " .. i)
		t.eq(why, row[3], "o motivo, pessoa " .. i)
		for _, other in { { Kind = "shop", ShopId = "Joalheria", Amount = 40000 }, { Kind = "invasion", VictimId = 7, Amount = 90 }, { Kind = "loot", ShopId = "Joalheria", Item = "Coroa" } } do
			t.eq((R.MayPick(other, row[1])), true, "o malote de sempre continua livre, pessoa " .. i)
		end
	end
	-- o aviso diz o que falta pelo nome
	for _, lang in { "pt", "en" } do
		t.check(string.find(Strings[lang].COFRAO_WEAPON, Strings[lang]["WEAPON_" .. H.Weapon], 1, true) ~= nil, lang .. ": o aviso não diz o nome da arma que o golpe pede")
		t.check(string.find(string.lower(Strings[lang].COFRAO_TUTORIAL), "tutorial", 1, true) ~= nil, lang .. ": o aviso não fala do tutorial")
		for _, key in { "COFRAO_WEAPON", "COFRAO_TUTORIAL" } do
			t.check((utf8.len(Strings[lang][key]) or 999) <= 62, lang .. "." .. key .. ": comprido demais para um aviso")
		end
	end

	-- o miolo que o servidor empresta às telas durante o golpe: todo modelo do Banco que não vai para todos, menos as peças dos robôs, que ele
	-- mesmo veste
	local Names = t.require("ReplicatedStorage/Shared/ModelNames")
	local inside = {}
	for _, name in C.Inside do
		inside[name] = true
		t.check(Config.Models[name] ~= nil, name .. " não está no Config.Models")
	end
	for name in Config.Models do
		if string.match(name, "^Cofrao") then
			t.eq(inside[name] == true, Names.ServerOnly(name) and string.match(name, "^CofraoRobo") == nil, name .. ": está no Config.Cofrao.Inside?")
		end
	end
	t.check(inside[Config.CofraoLook.Drill.Model], "a furadeira que a tela desenha é emprestada")
	for kind, name in C.Models do
		t.check(inside[name], "a pilha que a tela desenha é emprestada: " .. kind)
	end

	-- os textos, nas duas línguas
	for _, lang in { "pt", "en" } do
		for _, key in {
			"SHOP_Cofrao", "PROMPT_COFRAO", "COFRAO_DOOR", "COFRAO_COOL", "COFRAO_BOIL", "COFRAO_OPEN", "COFRAO_SIGN", "COFRAO_ALONE", "COFRAO_RESET", "COFRAO_TUBE",
			"COFRAO_CROWBAR", "COFRAO_FULL", "COFRAO_DRILL", "COFRAO_CREW", "COFRAO_LEFT", "COFRAO_CLOSED", "COFRAO_CLOSING", "COFRAO_HELP",
		} do
			t.check(type(Strings[lang][key]) == "string" and Strings[lang][key] ~= "", lang .. "." .. key)
		end
	end
end
