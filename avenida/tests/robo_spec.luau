-- O DELEGADO ROBÔ (Shared/RoboRules, Config.Robo): quando ele vem, a vida, os golpes avisados, a hora boa, o prêmio e as peças
return function(t)
	local R = t.require("ReplicatedStorage/Shared/RoboRules")
	local A = t.require("ReplicatedStorage/Shared/ArmoredRules")
	local Race = t.require("ReplicatedStorage/Shared/RaceRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local C = Config.Robo
	local HOUR, DAY = 3600, 86400

	-- 2026-12-26 é sábado. 00:00 em Brasília = 03:00 UTC
	local SATURDAY = 1798254000
	t.eq((SATURDAY - 3 * HOUR) % DAY, 0, "a meia-noite de Brasília")
	t.check(C.Test == false and C.Enabled == true, "o modo de teste nunca vai ligado")

	---------------------------------------------------------------------
	-- quando ele vem
	---------------------------------------------------------------------
	t.check(R.Saturday(SATURDAY) and R.Saturday(SATURDAY + DAY - 1), "o sábado inteiro")
	t.check(not R.Saturday(SATURDAY - 1) and not R.Saturday(SATURDAY + DAY), "nem a sexta, nem o domingo")
	t.eq(R.Day(SATURDAY), R.Day(SATURDAY - 1) + 1, "o dia vira à meia-noite de Brasília")
	t.eq(R.Day(SATURDAY), Race.Day(SATURDAY), "o mesmo dia das missões e da corrida")

	local came = {}
	for at = A.Next(SATURDAY - 2 * DAY), SATURDAY + 9 * DAY, 600 do
		if R.Takes(at) then
			table.insert(came, at)
		end
	end
	t.eq(#came, 28 * 2, "dois sábados, 28 vezes em cada um (das 9h às 23h, de meia em meia hora)")
	for i, at in came do
		local hour = ((at - 3 * HOUR) % DAY) / HOUR
		t.check(R.Saturday(at) and hour >= 9 and hour < 23, "só no sábado, das 9h às 23h: " .. hour)
		t.eq(at % C.Every, 150, "na hora de um carro-forte")
		if i % 28 ~= 1 then
			t.eq(at - came[i - 1], 1800, "a cada 30 minutos")
		end
	end
	t.eq(((came[1] - 3 * HOUR) % DAY) // 60, 9 * 60 + 2, "o primeiro é logo depois das 9h")
	-- a próxima vinda é sempre a mesma da lista, venha a pergunta de onde vier (viradas de dia e de semana)
	for _, now in { SATURDAY - 2 * DAY, SATURDAY - 1, SATURDAY, SATURDAY + 9 * HOUR, came[1] - 0.01, came[1], came[1] + 1, came[28] - 1, came[28], came[28] + 1, SATURDAY + DAY - 1, SATURDAY + DAY, SATURDAY + 4 * DAY + 7777.7 } do
		local want = nil
		for _, at in came do
			if at > now then
				want = at
				break
			end
		end
		t.eq(R.Next(now), want, "a próxima, perguntando em " .. now - SATURDAY)
	end
	-- nunca junto com a corrida nem com o clima
	local clima = Config.Clima
	t.check(C.Offset == Config.Armored.Offset and C.Every == Config.Armored.Every, "o relógio é o do carro-forte")
	t.check(R.Long() <= C.Out and C.Offset + C.Out <= 430, "acaba sempre até o 430: " .. C.Offset + R.Long())
	t.check(C.Offset + C.Out < Config.Race.Offset and C.Offset + C.Out < (clima.Offset or 570), "antes da corrida e do clima")
	-- o carro-forte só perde a vez dele
	for at = A.Next(SATURDAY + 10 * HOUR), SATURDAY + 11 * HOUR, 600 do
		local n = (at - 150) / 600
		t.eq(R.Takes(at), n % 3 == 0, "uma em cada três")
	end
	t.eq(R.Truck(came[1] - 1), came[1] + 600, "a próxima do carro-forte pula a do robô")
	t.eq(R.Truck(came[1]), came[1] + 600)
	t.eq(R.Truck(SATURDAY - DAY), A.Next(SATURDAY - DAY), "nos outros dias, igual sempre")
	-- o que o mural diz
	t.eq(R.Board(SATURDAY - 1), "week")
	t.eq(R.Board(SATURDAY + 8 * HOUR), "today")
	t.eq(R.Board(came[28] - 5), "today")
	t.eq(R.Board(came[28] + 5), "week", "depois do último, só no outro sábado")
	local test = C.Test
	C.Test = true
	t.check(R.Takes(150 + 1800 * 4000) and not R.Takes(150 + 1800 * 4000 + 600), "o teste vale em qualquer dia, uma em cada três")
	C.Test = test
	C.Enabled = false
	t.check(not R.Takes(came[1]) and R.Next(SATURDAY) == math.huge and R.Truck(came[1] - 1) == came[1], "desligado: o carro-forte vem em todas")
	C.Enabled = true

	---------------------------------------------------------------------
	-- a briga
	---------------------------------------------------------------------
	local seed = 11
	local function roll(): number
		seed = (seed * 48271) % 2147483647
		return seed / 2147483647
	end
	local X0, Z0 = C.At[1], C.At[2]

	-- a briga inteira, com gente espalhada: olha cada golpe
	local function watch(people, life)
		local run = R.New(1000)
		local now, before = 1000, 1000
		local acts, kinds, last, hits = {}, {}, nil, {}
		if life then
			run.Life = life
		end
		while now < 1000 + 400 do
			before, now = now, now + 0.1
			local what = R.Tick(run, now, people, roll)
			if what == "act" then
				local act = run.Act
				table.insert(acts, { Act = act, Now = now, Rest = last and act.At - last.Over or nil })
				table.insert(kinds, act.Kind)
				t.check(last == nil or act.At >= last.Over, "nunca dois golpes ao mesmo tempo")
				last = act
			elseif what == "gone" then
				break
			end
			for _, hit in R.Catch(run, before, now, people) do
				table.insert(hits, { Id = hit.Id, What = hit.What, Now = now, Act = run.Act })
			end
		end
		return run, acts, kinds, hits, now - 1000
	end
	local crowd = {}
	for i = 1, 7 do
		local a = i / 7 * math.pi * 2
		crowd[i] = { Id = i, X = X0 + math.cos(a) * (7 + i * 2), Z = Z0 + math.sin(a) * (7 + i * 2), Y = 0 }
	end
	local _, acts, kinds, hits, long = watch(crowd)
	t.check(long <= C.Out, "acaba dentro do tempo: " .. long)
	t.check(#acts >= 15, "golpes: " .. #acts)
	for i, one in acts do
		local act = one.Act
		t.check(act.Warn >= 1.1, "avisado por 1,1 s ou mais: " .. act.Kind .. " " .. act.Warn)
		t.eq(act.Kind, C.Order[(i - 1) % #C.Order + 1], "a ordem dos golpes")
		t.check(math.sqrt((act.X - X0) ^ 2 + (act.Z - Z0) ^ 2) <= C.Stomp.Roam + 1e-6, "ele não sai do meio da arena")
		t.check(one.Rest == nil or one.Rest >= C.Rest[1] - 0.11, "e descansa entre um e outro")
	end
	t.check(#hits > 5, "pega gente parada: " .. #hits)
	local lastHit = {}
	for _, hit in hits do
		t.check(hit.Now - hit.Act.At >= hit.Act.Warn - 1e-6, "ninguém leva antes do fim do aviso: " .. hit.What)
		local before = lastHit[hit.Id]
		t.check(before == nil or hit.Now - before >= C.Caught[hit.What] + C.Calm - 0.11, "quem acabou de levar tem uma folga")
		lastHit[hit.Id] = hit.Now
	end
	-- mais bravo, mais rápido, e sempre avisado
	local _, angry = watch(crowd, 0.1)
	t.check(#angry > #acts, "com pouca vida os golpes vêm mais rápido: " .. #angry .. " contra " .. #acts)
	for _, one in angry do
		t.check(one.Act.Warn >= 1.1, "bravo, mas avisa: " .. one.Act.Warn)
	end
	t.check(R.Mad(1) == 0 and R.Mad(0.6) == 0 and R.Mad(0.59) == 1 and R.Mad(0.25) == 1 and R.Mad(0.24) == 2, "bravo com 60% e com 25%")
	-- sozinho ou sem ninguém ele também golpeia (e ninguém dá erro)
	watch({})
	watch({ crowd[1] })

	-- o golpe viaja num texto só, do servidor para a tela
	for _, one in acts do
		local back = R.Unpack(R.Pack(one.Act))
		t.eq(back.Kind, one.Act.Kind)
		for _, key in { "At", "Warn", "Over", "X", "Z", "Yaw", "FromX", "FromZ", "FromYaw", "SX", "SZ", "Side", "Angle", "Dir" } do
			t.check(math.abs((back[key] or 0) - (one.Act[key] or 0)) < 0.002, "o golpe chega inteiro: " .. key)
		end
		t.eq(#back.Spots, #one.Act.Spots)
		for i, spot in one.Act.Spots do
			for key, value in spot do
				t.check(math.abs(back.Spots[i][key] - value) < 0.002, "a rosquinha chega inteira: " .. key)
			end
		end
	end
	t.eq(R.Unpack(nil), nil)
	t.eq(R.Unpack("lixo"), nil)

	-- 1. a pisada: quem saiu da sombra não leva; quem ficou, leva uma vez
	local function act(kind, people, x, z)
		local run = R.New(0)
		R.Tick(run, C.Enter + 0.1, {}, roll)
		run.X, run.Z = x or X0, z or Z0
		run.N = table.find(C.Order, kind) - 1
		R.Tick(run, C.Enter + C.First + 0.2, people, roll)
		return run, run.Act
	end
	local function catch(run, people, from, to)
		local got = {}
		local before = from
		while before < to - 1e-9 do
			local now = math.min(before + 0.1, to)
			for _, hit in R.Catch(run, before, now, people) do
				table.insert(got, hit)
			end
			before = now
		end
		return got
	end
	local me = { Id = 7, X = X0 + 12, Z = Z0 + 6, Y = 0 }
	local run, stomp = act("Stomp", { me })
	t.eq(stomp.Kind, "Stomp")
	t.check(math.sqrt((stomp.SX - me.X) ^ 2 + (stomp.SZ - me.Z) ^ 2) < C.Stomp.Radius, "a sombra vai atrás da pessoa")
	local fx, fz = R.Foot(stomp)
	t.check(math.abs(fx - stomp.SX) < 1e-6 and math.abs(fz - stomp.SZ) < 1e-6, "o pé cai no meio da sombra")
	local got = catch(run, { me }, stomp.At, stomp.Over)
	t.eq(#got, 1, "leva uma vez só")
	t.eq(got[1] and got[1].What, "Stomp")
	run, stomp = act("Stomp", { me })
	local out = { Id = 7, X = stomp.SX + C.Stomp.Radius + 0.5, Z = stomp.SZ, Y = 0 }
	t.eq(#catch(run, { out }, stomp.At, stomp.Over), 0, "fora da sombra, nada")
	-- a praça é lugar seguro, e fora da arena também
	local plaza = { Id = 1, X = 40, Z = 0, Y = 0 }
	run, stomp = act("Stomp", { plaza })
	stomp.SX, stomp.SZ = 40, 0
	t.eq(#catch(run, { plaza }, stomp.At, stomp.Over), 0, "na praça ninguém leva")
	t.check(R.Inside(X0, Z0) and R.Inside(X0 + C.Radius - 0.1, Z0) and not R.Inside(X0 + C.Radius + 0.1, Z0) and not R.Inside(44, 0), "a arena")
	t.check(X0 - C.Radius > Config.Map.PlazaRadius, "a arena não encosta na praça")

	-- 2. as rosquinhas: três círculos separados, avisados, que rolam sem sair da arena
	local run2, donut = act("Donut", { me, crowd[2], crowd[3] })
	t.eq(#donut.Spots, 3)
	for i, spot in donut.Spots do
		t.check(spot.At >= 1.1, "cada círculo avisa: " .. spot.At)
		for k = i + 1, 3 do
			t.check(math.sqrt((spot.X - donut.Spots[k].X) ^ 2 + (spot.Z - donut.Spots[k].Z) ^ 2) > C.Donut.Radius * 1.5, "um longe do outro")
		end
		for step = 0, 40 do
			local x, z = R.Donut(spot, spot.At + step * 0.1)
			t.check(x and math.sqrt((x - X0) ^ 2 + (z - Z0) ^ 2) < C.Radius, "a rosquinha não sai da arena")
		end
		t.check(R.Donut(spot, spot.At - 0.01) == nil, "antes de cair ela está no ar")
	end
	t.check(#catch(run2, { me }, donut.At, donut.Over) == 1, "quem fica no círculo escorrega")
	-- parada, dá para comer uma vez só
	run2, donut = act("Donut", { me })
	local spot = donut.Spots[1]
	local x, z = R.Donut(spot, 99)
	t.eq(R.Eat(run2, donut.At + spot.At + 0.5, x, z), nil, "rolando não se come")
	R.Tick(run2, donut.Over + 0.01, {}, roll)
	t.eq(R.Eat(run2, donut.Over + 0.5, x + 30, z), nil, "de longe também não")
	t.check(R.Eat(run2, donut.Over + 0.5, x, z) ~= nil, "parada, come")
	t.eq(R.Eat(run2, donut.Over + 0.6, x, z), nil, "uma vez só")
	t.eq(R.Eat(run2, donut.Over + C.Donut.Lie + 1, (R.Donut(donut.Spots[2], 99)), (select(2, R.Donut(donut.Spots[2], 99)))), nil, "e ela some")

	-- 3. o facho: meia volta, pega cada um uma vez, e dá para pular
	local run3, siren = act("Siren", { me })
	t.eq(siren.Kind, "Siren")
	t.check(R.Beam(siren, siren.At + siren.Warn - 0.01) == nil and R.Beam(siren, siren.At + siren.Warn + 0.01) ~= nil, "o facho só varre depois do aviso")
	local a, b = R.Beam(siren, siren.At + siren.Warn), R.Beam(siren, siren.At + siren.Warn + siren.Sweep - 1e-6)
	t.check(math.abs(math.abs(b - a) - math.pi) < 0.01, "meia volta")
	got = catch(run3, { me }, siren.At, siren.Over)
	t.eq(#got, 1, "pega quem está na meia volta, uma vez")
	t.eq(got[1] and got[1].What, "Siren")
	run3, siren = act("Siren", { me })
	t.eq(#catch(run3, { { Id = 7, X = me.X, Z = me.Z, Y = 3 } }, siren.At, siren.Over), 0, "pulou: não pega")
	run3, siren = act("Siren", { me })
	t.eq(#catch(run3, { { Id = 7, X = X0 * 2 - me.X, Z = Z0 * 2 - me.Z, Y = 0 } }, siren.At, siren.Over), 0, "do outro lado: não pega")

	---------------------------------------------------------------------
	-- a hora boa e a vida
	---------------------------------------------------------------------
	run, stomp = act("Stomp", { me })
	local land = stomp.At + stomp.Warn
	t.check(not R.Open(run, land - 0.1) and R.Open(run, land + 1) and R.Open(run, land + C.Stomp.Stuck - 0.1) and not R.Open(run, stomp.Over), "a portinha abre com o pé preso")
	t.eq(C.Stomp.Stuck, 3.5)
	local bx, bz = R.Back(stomp.X, stomp.Z, stomp.Yaw, 6)
	local gx, gz = R.Back(stomp.X, stomp.Z, stomp.Yaw, -6)
	local ok, broke, good = R.Strike(run, 7, "Soco", 5, land + 1, bx, bz)
	t.check(ok and good and not broke, "nas costas, com a portinha aberta: a hora boa")
	local lost = 1 - run.Life
	local mine = run.Hits[7].Seconds
	run.Life = 1
	ok, broke, good = R.Strike(run, 7, "Soco", 5, land + 2, gx, gz)
	t.check(ok and not good, "de frente, uma pancada comum")
	t.check(math.abs(lost / (1 - run.Life) - 3) < 1e-6, "ali cada pancada vale por três")
	t.check(math.abs(mine / (run.Hits[7].Seconds - mine) - 3) < 1e-6, "e conta por três para quem mais bateu")
	run.Life = 1
	ok, _, good = R.Strike(run, 7, "Soco", 5, stomp.Over + 0.1, bx, bz)
	t.check(ok and not good, "portinha fechada: comum")
	local young = R.New(0)
	t.check(not R.Strike(young, 7, "Soco", 5, 1, X0, Z0), "na entrada ele não leva dano")

	-- alguém jogando de verdade: bate numa parte do tempo, corre para as costas na hora boa
	local function battle(weapons, uptime, clever, seed2)
		seed = seed2 or 5
		local r = R.New(0)
		local now, soon, people = 0, {}, {}
		for i in weapons do
			soon[i] = C.Enter + i * 0.13
			people[i] = { Id = i, X = X0 + 6 + i, Z = Z0 + i, Y = 0 }
		end
		while now < 400 do
			now += 0.05
			local what = R.Tick(r, now, people, roll)
			if what == "leave" then
				return nil, r
			end
			for i, weapon in weapons do
				if now >= soon[i] then
					local def = Config.Weapons[weapon]
					soon[i] = now + def.Cooldown + (if def.Magazine then def.Reload / def.Magazine else 0)
					local open = R.Open(r, now)
					if roll() < (if open then clever else uptime) then
						local px, pz, yaw = R.Place(r, now)
						local hx, hz = R.Back(px, pz, yaw, if open then 6 else -6)
						local _, down = R.Strike(r, i, weapon, def.Damage, now, hx, hz)
						if down then
							return now - C.Enter, r
						end
					end
				end
			end
		end
		return nil, r
	end
	local function mean(weapons, uptime, clever)
		local all = 0
		for k = 1, 12 do
			local time = battle(weapons, uptime, clever, k * 977)
			t.check(time ~= nil, "alguém perdeu uma briga que dava para ganhar")
			all += time or C.Long
		end
		return all / 12
	end
	for _, weapon in { "Soco", "Chinelo", "TacoMadeira", "Pistola", "Estilingue" } do
		local alone = mean({ weapon }, 0.5, 0.65)
		t.check(alone > 60 and alone < 90, string.format("sozinho, com %s: %.0f s", weapon, alone))
	end
	local seven = mean({ "Soco", "Chinelo", "Chinelo", "TacoMadeira", "Soco", "PeDeCabra", "Estilingue" }, 0.5, 0.65)
	t.check(seven > 58 and seven < 84, "com sete: " .. seven)
	local kid = mean({ "Soco" }, 0.28, 0.3)
	t.check(kid < C.Long - 10, "uma criança que erra muito ainda ganha: " .. kid)
	local best = battle({ "Soco" }, 1, 1)
	t.check(best and best > 34, "nem o melhor do mundo acaba na primeira hora boa: " .. tostring(best))
	t.check(battle({ "Soco" }, 0.05, 0.05) == nil, "sem bater, ele vai embora")

	---------------------------------------------------------------------
	-- o prêmio
	---------------------------------------------------------------------
	local P = C.Prize
	local day = R.Day(SATURDAY)
	t.eq(#C.Parts, 5)
	local save = { Parts = 0, Day = 0 }
	local income = Config.Farm.Income[5]
	for part = 1, 5 do
		local prize = R.Prize(save, day + part * 7, true, income, 3)
		t.eq(prize.Part, part, "a próxima que falta")
		t.eq(prize.Left, 5 - part, "quantas faltam")
		t.eq(prize.Money, P.First * 60 * income, "oito minutos da máquina")
		R.Keep(save, day + part * 7, prize)
		t.eq(save.Parts, part)
		local again = R.Prize(save, day + part * 7, true, income, 3)
		t.eq(again.Part, nil, "uma peça por dia")
		t.eq(again.Money, P.Again * 60 * income, "de novo no mesmo sábado: quatro minutos")
		R.Keep(save, day + part * 7, again)
		t.eq(save.Parts, part)
	end
	local full = R.Prize(save, day + 70, true, income, 3)
	t.check(full.Part == nil and full.Left == 0 and full.Money == P.First * 60 * income, "com as cinco, só o dinheiro")
	-- não deu tempo: metade, sem peça, e o dia não é gasto
	save = { Parts = 2, Day = 0 }
	local half = R.Prize(save, day, false, income, 3)
	t.check(half.Part == nil and half.Money == P.First * 60 * income / 2 and half.Left == 3, "ele foi embora: metade")
	R.Keep(save, day, half)
	t.check(save.Day == 0 and save.Parts == 2, "e a peça do dia continua esperando")
	-- piso e teto, pela zona da pessoa
	local low = R.Prize({ Parts = 0, Day = 0 }, day, true, 0, 1)
	t.check(low.Money > 0, "tem piso")
	local high = R.Prize({ Parts = 0, Day = 0 }, day, true, 1249, 1)
	t.check(high.Money < 1e6 and high.Money == R.Prize({ Parts = 0, Day = 0 }, day, true, 1200, 1).Money, "e tem teto: " .. high.Money)
	-- piso e teto são em preço de loja: do nível 11 em diante crescem com a base, como o que se rouba
	local LevelRules = t.require("ReplicatedStorage/Shared/LevelRules")
	local far = R.Prize({ Parts = 0, Day = 0 }, day, true, Config.Farm.Income[20], 1)
	t.check(math.abs(far.Money / (high.Money * LevelRules.Loot(20)) - 1) < 1e-6, "no nível 20 o teto subiu junto")
	-- save quebrado não quebra ninguém
	for _, bad in { {}, { Parts = -3, Day = 0 / 0 }, { Parts = "x", Day = "y" }, { Parts = 99, Day = 1 } } do
		local prize = R.Prize(bad, day, true, income, 3)
		t.check(prize.Money > 0 and prize.Left >= 0 and prize.Left <= 5 and (prize.Part == nil or prize.Part <= 5), "save estranho")
	end
	-- quem recebe: quem bateu pelo menos um pouco; e uma vez só
	local _, won = battle({ "Soco", "Chinelo" }, 0.9, 0.9)
	won.Hits[3] = { Seconds = P.Part - 0.1, Count = 1, Last = 0, Rate = 1 }
	local list = R.Settle(won)
	t.check(list ~= nil and #list == 2, "quem mal encostou não recebe")
	t.eq(R.Settle(won), nil, "o prêmio sai uma vez só")
	t.eq(R.Top(won), if won.Hits[1].Seconds >= won.Hits[2].Seconds then 1 else 2)

	---------------------------------------------------------------------
	-- as poses (Shared/RoboPose), com as juntas do de peças redondas e com as do modelo do Blender
	---------------------------------------------------------------------
	local roblox = require("@lune/roblox")
	t.env.CFrame, t.env.Vector3 = roblox.CFrame, roblox.Vector3
	local V3 = roblox.Vector3
	local Body = t.require("ReplicatedStorage/Shared/RoboBody")
	local Pose = t.require("ReplicatedStorage/Shared/RoboPose")
	local E, Q = Pose.Enter, Pose.Down
	local names = {}
	for name in Body.Joints do
		table.insert(names, name)
		t.check(C.Look.Joints[name] ~= nil, "o modelo do Blender tem a junta " .. name)
	end
	t.eq(#names, 20, "as vinte partes do contrato")
	for _, piece in Body.Pieces do
		t.check(Body.Joints[piece.Joint] ~= nil, "peça sem junta: " .. tostring(piece.Joint))
	end

	local function act(kind: string, side: number): any
		local spots = {}
		for i = 1, C.Donut.Count do
			spots[i] = { X = 10, Z = -12, DX = 0, DZ = 1, Long = 12, At = 1.5 + (i - 1) * C.Donut.Next }
		end
		return { Kind = kind, At = 0, Warn = 1.5, Over = 9, FromX = 0, FromZ = 0, FromYaw = 0, X = 0, Z = 0, Yaw = 0, SX = 3, SZ = -5, Side = side, Angle = -math.pi / 2, Dir = 1, Sweep = 4, Spots = spots }
	end
	local exit = { 9, 27 }
	local function at(phase: string, second: number, a: any?): any
		return { Phase = phase, T = second, Act = a, Now = if a then second else nil, Mad = 2, Look = 40, Hop = second % 1, Clock = second, Exit = exit }
	end
	for which, joints in { Body.Joints, C.Look.Joints } do
		local function p(v: { number }): any
			return V3.new(v[1], v[2], v[3])
		end
		local function whole(state: any, what: string): any
			local pose, extra = Pose.At(state)
			local frames = Pose.Solve(pose, joints)
			for _, name in names do
				local cf = frames[name]
				t.check(cf ~= nil and cf.Position.Magnitude < 260 and cf.Position.X == cf.Position.X, `{what}: a junta {name}`)
				t.check(math.abs(cf.XVector:Cross(cf.YVector):Dot(cf.ZVector) - 1) < 1e-3, `{what}: {name} não estica nem vira do avesso`)
			end
			for _, side in { "E", "D" } do -- o joelho e o tornozelo não se soltam
				local knee, ankle = p(joints["Canela" .. side].At), p(joints["Pe" .. side].At)
				t.check((frames["Coxa" .. side] * knee - frames["Canela" .. side] * knee).Magnitude < 0.02, `{what}: o joelho {side}`)
				t.check((frames["Canela" .. side] * ankle - frames["Pe" .. side] * ankle).Magnitude < 0.02, `{what}: o tornozelo {side}`)
				t.check((frames["Coxa" .. side] * p(joints["Coxa" .. side].At) - frames.Quadril * p(joints["Coxa" .. side].At)).Magnitude < 0.02, `{what}: a perna no quadril {side}`)
			end
			return frames, extra
		end
		for second = 0, 8, 0.05 do
			for _, phase in { "enter", "down", "leave" } do
				whole(at(phase, second), `{which} {phase} {second}`)
			end
			for _, kind in { "Stomp", "Donut", "Siren" } do
				whole(at("fight", second, act(kind, if second % 0.1 < 0.05 then 1 else -1)), `{which} {kind} {second}`)
			end
			whole(at("fight", second), `{which} parado {second}`)
		end
		-- em pé: os dois pés no chão
		local stand = whole({ Phase = "fight", T = 0, Mad = 0, Clock = 0 }, "em pé")
		t.check(math.abs(stand.PeE.Position.Y) < 0.02 and math.abs(stand.PeD.Position.Y) < 0.02, "os pés no chão")
		-- a pisada: o pé sobe no aviso, e na hora exata está embaixo, no buraco
		local lifted = whole(at("fight", 1.1, act("Stomp", 1)), "o pé no alto")
		t.check(lifted.PeD.Position.Y > 4, "o pé no alto: " .. lifted.PeD.Position.Y)
		local slam = whole(at("fight", 1.5, act("Stomp", 1)), "a pisada")
		t.check(slam.PeD.Position.Y < 0.1, "pisou: " .. slam.PeD.Position.Y)
		local left = whole(at("fight", 1.5, act("Stomp", -1)), "a pisada do outro pé")
		t.check(left.PeE.Position.Y < 0.1 and left.PeD.Position.Y > slam.PeD.Position.Y, "com o outro pé, o espelho")
		-- a hora boa: a portinha aberta e baixa, com o pé preso o tempo todo
		for second = C.Stomp.Open + 0.1, C.Stomp.Stuck - 0.25, 0.1 do
			local frames, extra = whole({ Phase = "fight", T = 0, Act = act("Stomp", 1), Now = 1.5 + second, Mad = 0, Clock = 0 }, "preso")
			t.check(extra.Door > 95, "a portinha aberta: " .. extra.Door)
			t.check(frames.PeD.Position.Y < -0.5, "o pé no buraco")
			local cell = frames.Bateria * p(joints.Bateria.At)
			t.check(cell.Y > 3 and cell.Y < 10.6 and cell.Z > 1, `{which}: a bateria ao alcance da turma, atrás: {cell}`)
		end
		local _, shut = whole({ Phase = "fight", T = 0, Act = act("Donut", 1), Now = 2, Mad = 0, Clock = 0 }, "rosquinha")
		t.eq(shut.Door, 0, "fora da hora boa, fechada")
		-- a entrada: no céu, no chão na hora certa, e acaba em pé
		t.check(whole(at("enter", E.Drop), "no céu").Tronco.Position.Y > 100, "nasce lá no alto")
		t.check(math.abs(whole(at("enter", E.Land), "o pouso").Root.Position.Y) < 0.5, "encosta no chão no pouso")
		local up = whole({ Phase = "enter", T = C.Enter, Clock = 0 }, "o fim da entrada")
		t.check(math.abs(up.PeE.Position.Y) < 0.02 and up.Tronco.YVector.Y > 0.98, "acaba em pé")
		-- a queda: deitado no chão, a cabeça solta anda até o bueiro e some lá dentro; o corpo afunda no fim
		t.check(math.abs(whole(at("down", Q.Land + 0.8), "caído").Tronco.YVector.Y) < 0.25, "deitado")
		local neck = p(joints.Cabeca.At)
		local seconds = Pose.Trip(exit)
		local there = whole(at("down", Q.Walk + seconds), "no bueiro").Cabeca * neck
		t.check(math.abs(there.X - exit[1]) < 0.6 and math.abs(there.Z - exit[2]) < 0.6 and there.Y > 0.5, `a cabeça chega no bueiro: {there}`)
		t.check((whole(at("down", Q.Walk + seconds + Q.Dive), "sumiu").Cabeca * neck).Y < -7, "e some lá dentro")
		t.check(Q.Walk + seconds + Q.Dive < C.Down - Q.Sink, "antes de o corpo afundar")
		t.check((whole(at("down", C.Down), "o fim").Tronco * p(joints.Tronco.At)).Y < -4, "o corpo afundou")
		t.check(not select(2, Pose.At(at("down", Q.Pop - 0.05))).Loose and select(2, Pose.At(at("down", Q.Pop + 0.05))).Loose, "a cabeça se solta depois do tombo")
	end
	-- a queda é sempre no meio da arena, de frente para a praça, de onde quer que ele estivesse: chega aos pulinhos, sem nunca furar o chão
	for x = -C.Stomp.Roam, C.Stomp.Roam, 11 do
		for z = -C.Stomp.Roam, C.Stomp.Roam, 11 do
			for yaw = -7, 7, 1.7 do
				local x0, z0, yaw0, lift0 = Pose.Stagger(0, C.At[1] + x, C.At[2] + z, yaw)
				t.check(x0 == C.At[1] + x and z0 == C.At[2] + z and yaw0 == yaw and lift0 == 0, "começa onde ele estava")
				local x1, z1, yaw1, lift1 = Pose.Stagger(Q.Hops, C.At[1] + x, C.At[2] + z, yaw)
				t.check(math.abs(x1 - C.At[1]) < 1e-6 and math.abs(z1 - C.At[2]) < 1e-6 and math.abs(math.sin((yaw1 - math.pi / 2) / 2)) < 1e-6 and lift1 < 1e-6, "acaba no meio, de frente para a praça")
				t.check(math.abs(yaw1 - yaw) <= math.pi + 1e-6, "vira pelo lado mais curto")
				for second = 0, Q.Hops, 0.05 do
					local _, _, _, lift = Pose.Stagger(second, C.At[1] + x, C.At[2] + z, yaw)
					t.check(lift >= 0 and lift <= Q.Hop, "o pulinho")
				end
			end
		end
	end
	t.check(Q.Hops < Q.Tip, "já está no meio quando começa a tombar")
	-- a cena da queda mostra a cabeça ir embora até o pulo no bueiro
	local home = Pose.Trip({ C.At[2] - C.Look.Manhole[2], C.Look.Manhole[1] - C.At[1] })
	t.check(Q.Walk + home + Q.Dive * 0.5 <= C.Look.Scenes.DownTime, `a cena acaba depois de ela chegar: {Q.Walk + home}`)
	-- o bigode torto fica pendurado pela outra ponta: ela não sai do lugar, e a solta desce (não tapa os olhos)
	local tilt = Pose.At({ Phase = "down", T = 0.45, Clock = 0 }).Bigode
	local turn = math.rad(tilt[3])
	local heldX, heldY = tilt[4] - 3.5 * math.cos(turn), tilt[5] - 3.5 * math.sin(turn)
	t.check(math.abs(heldX + 3.5) < 0.05 and math.abs(heldY) < 0.05 and tilt[5] + 3.5 * math.sin(turn) < -2, `o bigode pendurado: {heldX}, {heldY}`)
	-- o MINI DELEGADO, de guarda no salão da casa: leva um susto e bate continência para quem chega; no resto do tempo fica em pé, seguindo com a cabeça
	local H = C.Look.Home
	for _, joints in { Body.Joints, C.Look.Joints } do
		for second = -0.2, H.Salute + 0.4, 0.05 do
			local frames = Pose.Solve(Pose.Mini(second, second, 20, H.Salute), joints)
			for joint, frame in frames do
				t.check(frame.Position.Magnitude < 60, `o mini, {joint}, {second}`)
			end
			t.check(frames.PeE.Position.Y > -0.05 and frames.PeD.Position.Y > -0.05, "os pés do mini não furam o chão")
		end
	end
	-- a continência do grande no desenho do Blender: a mão dele, no fim do antebraço direito, chega na altura da testa
	local made = Pose.Solve(Pose.At({ Phase = "enter", T = (Pose.Enter.Salute + C.Enter) / 2, Salute = C.Look.Salute }), C.Look.Joints)
	local hand = made.AntebracoD * V3.new(8.8, 7.6, -1.4)
	t.check(hand.Y > 15.5 and hand.X > 1, `a mão do robô do Blender sobe até a cabeça: {hand}`)
	-- o desenho próprio dele, do Blender: outras juntas, sem pernas, e as poses que vieram com ele
	for second = -0.2, H.Salute + 0.4, 0.05 do
		local frames = Pose.Solve(Pose.Mini(second, second, 20, H.Salute, C.Look.MiniPoses), C.Look.MiniJoints)
		for joint in C.Look.MiniJoints do
			t.check(frames[joint] ~= nil and frames[joint].Position.Magnitude < 3, `o mini do Blender, {joint}, {second}`)
		end
	end
	local salute = Pose.Solve(Pose.Mini(H.Salute * 0.6, 0, 0, H.Salute, C.Look.MiniPoses), C.Look.MiniJoints)
	local palm = salute.AntebracoD * V3.new(0.7, 0.45, 0) -- a mão dele, no fim do antebraço direito
	t.check(palm.Y > 1.3, `a mão do mini sobe até a testa: {palm}`)
	-- a fumaça sai dos canos e a rosquinha da boca do lançador, nos dois desenhos: os canos nas costas, a boca na ponta do braço esquerdo
	for name, spots in { blocos = Body.Spots, Blender = C.Look.Spots } do
		t.check(#spots.Pipes >= 1 and #spots.Mouth == 3, name .. ": os canos e a boca")
		for _, at in spots.Pipes do
			t.check(at[2] > 17 and at[3] > 2, name .. ": o cano sai em cima, nas costas")
		end
		t.check(spots.Mouth[1] < -5 and spots.Mouth[2] < 7.5, name .. ": a boca fica na ponta do braço esquerdo")
	end
	-- os modelos de evento ficam no servidor até a hora; o mini e as peças, que moram nas casas, chegam a todas as telas com a pessoa já jogando
	local Names = t.require("ReplicatedStorage/Shared/ModelNames")
	for _, name in C.Lend do
		t.check(Names.ServerOnly(name) and not Names.Late(name), name .. ": só com o robô")
	end
	t.eq(#C.Lend, 4, "o robô, a rosquinha e os dois buracos")
	t.check(Names.Late(C.Look.Mini), "o mini vai para todos")
	for _, name in C.Parts do
		t.check(Names.Late("Peca" .. name), "a peça " .. name)
	end
	local rest, there, later = Pose.Mini(-1, 0, 0, H.Salute), Pose.Mini(H.Salute * 0.6, 0, 0, H.Salute), Pose.Mini(H.Salute + 0.01, 0, 0, H.Salute)
	t.check(rest.Cassetete == nil and later.Cassetete == nil and math.abs(rest.OmbroD[1] - later.OmbroD[1]) < 0.01, "o mini em pé, antes e depois")
	t.check(there.OmbroD[1] > 90 and there.AntebracoD[1] > 90 and there.Cassetete ~= nil, "a continência do mini")
	t.check(Pose.Mini(0.13, 0, 0, H.Salute).Root[5] > 1 and Pose.Mini(0.5, 0, 0, H.Salute).Root[5] < 0.01, "o susto é um pulinho só")
	t.check(select(2, Pose.Mini(1, 0, 0, H.Salute)).Lit > 0.4 and select(2, Pose.Mini(-1, 0, 0, H.Salute)).Lit < 0.4, "a sirene dele só pisca na continência")
	t.check(Pose.Mini(-1, 0, 170, H.Salute).Cabeca[2] <= 60 and Pose.Mini(-1, 0, -170, H.Salute).Cabeca[2] >= -60, "a cabeça não dá a volta")
	-- o espantalho que guarda as peças enquanto não são as cinco: um lugar para cada uma, tudo em cima da base
	t.eq(#Body.Perch, #C.Parts, "um lugar para cada peça")
	for i, spot in Body.Perch do
		t.check(math.abs(spot[1]) < 1.1 and spot[2] > 0.2 and spot[2] < 3.3 and math.abs(spot[3]) < 1.1 and spot[7] >= 0.45 and spot[7] <= 1.2, `o lugar da peça {C.Parts[i]}`)
	end
	for _, list in { Body.Plinth, Body.Stand } do
		for _, piece in list do
			t.check(math.abs(piece.At[1]) < 1.4 and math.abs(piece.At[3]) < 1.4 and piece.At[2] > 0 and piece.At[2] < 3, "o espantalho é pequeno")
		end
	end
	-- levou um golpe dele, cai do veículo da corrida e do skate: quem derruba é o Escape.OnHit, e o Combat (que o chama nas outras brigas) não passa por aqui
	local server = t.readFile("avenida/src/ServerScriptService/Game/Robo.luau")
	local from = string.find(server, "local function caught(", 1, true)
	local till = from and string.find(server, "\nend\n", from, true)
	t.check(from ~= nil and till ~= nil and string.find(string.sub(server, from :: number, till), 'try("a queda do veículo", Registry.Escape.OnHit, who.Player)', 1, true) ~= nil, "o golpe do robô derruba do veículo e do skate")
	-- cada som novo tem um que já existe para tocar no lugar
	for what, sound in C.Look.Sounds do
		local other = Config.Sounds[sound[2]]
		t.check(type(other) == "string" and other ~= "", `o som {what} toca {sound[2]}`)
		t.check(Config.Sounds[sound[1]] ~= nil, "e o dele está no Config.Sounds")
	end
end
