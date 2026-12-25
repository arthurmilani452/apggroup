--[[
	policemoves_spec: as contas do Shared/PoliceMoves (o bote, o cerco, a viatura e as falas) e os números novos de Config.Police.
	A fuga inteira, antes e agora, está no policefuga_spec.
]]
return function(t)
	local M = t.require("ReplicatedStorage/Shared/PoliceMoves")
	local R = t.require("ReplicatedStorage/Shared/PoliceRules")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local P = Config.Police
	local D, C, V = P.Dive, P.Cut, P.Car

	local function near(a: number, b: number, tol: number, msg: string)
		t.check(math.abs(a - b) <= tol, ("%s: esperado %.3f, veio %.3f"):format(msg, b, a))
	end
	local function flat(...: number)
		return math.sqrt((select(1, ...)) ^ 2 + (select(2, ...)) ^ 2)
	end

	-- o que o dono pediu para o bote: dá para ver e reagir com o dedão, e nada muda na velocidade, no dano ou na quantidade
	t.check(D.Warn >= 0.4 and D.Warn <= 0.55, "o aviso do bote é de uns 0,45 s")
	t.check(D.Warn + D.Fly[1] >= 0.75, "do aviso ao encontro há pelo menos 0,75 s para reagir")
	near(D.Down, 2, 0.01, "quem erra fica 2 s no chão")
	t.check(D.Breath >= 4, "há respiro entre um bote e outro")
	t.check(D.Trip.Mult < 1 and D.Trip.Time <= 1 and D.Boost.Mult > 1 and D.Boost.Mult <= 1.25, "o tropeço e o arranque são curtos e pequenos")
	t.check(D.Speed * D.Fly[1] > P.Reach + D.Reach, "o bote é de longe: nunca no lugar do cassetete")
	-- mais rápido que a corrida: a dele, a de quem leva o malote no máximo da esteira e a de quem não leva nada
	local top = R.Speed(6)
	for _, v in { top, Config.Carry.SpeedMult * (Config.Treadmill.Base + Config.Treadmill.Per * Config.Treadmill.MaxLevel), Config.Treadmill.Base + Config.Treadmill.Per * Config.Treadmill.MaxLevel } do
		t.check(D.Speed > v, ("o voo passa de %d studs/s"):format(v))
	end

	-- Meet: o encontro
	near(M.Meet(0, 0, 10, 0, 0, 0, 20), 0.5, 1e-6, "parado: distância sobre velocidade")
	near(M.Meet(0, 0, 10, 0, -10, 0, 20), 1 / 3, 1e-6, "vindo de frente: as velocidades somam")
	near(M.Meet(0, 0, 10, 0, 10, 0, 20), 1, 1e-6, "fugindo: a diferença")
	t.eq(M.Meet(0, 0, 10, 0, 20, 0, 20), nil, "fugindo na mesma velocidade: nunca")
	near(M.Meet(0, 0, 10, 0, -20, 0, 20), 0.25, 1e-6, "na mesma velocidade, de frente")
	t.eq(M.Meet(0, 0, 10, 0, 30, 0, 20), nil, "mais rápida: nunca")
	t.eq(M.Meet(3, 4, 3, 4, 1, 1, 20), 0, "já está em cima")

	-- quem segue reto é pego; quem vira ou pula depois do aviso escapa. Em todas as zonas, de vários ângulos e distâncias
	local function dive(zone: number, dist: number, angle: number, dodge: number?, jump: boolean?): string?
		local run = R.Speed(zone)
		local v = run + 0.1 -- a velocidade da zona, com o malote
		local aim = { X = 0, Z = 0, VX = -v, VZ = 0, At = 0 }
		local ox, oz = math.cos(angle) * dist, math.sin(angle) * dist
		local fly = M.FlyTime(ox, oz, run, aim)
		if not M.CanDive(10, 0, 0, 0, fly) then
			return "none"
		end
		-- o aviso: ele corre atrás dela
		local dt = 1 / 60
		local x, z, vx, vz = 0, 0, -v, 0
		local now, result = 0, nil
		local dx, dz, untilAt
		while now < 3 do
			now += dt
			if dodge and now >= 0.6 and now < 1.3 then -- 0,6 s depois do "!": 0,15 s de rede e 0,45 s para a pessoa reagir
				vx, vz = 0, v * dodge
			end
			x += vx * dt
			z += vz * dt
			if now < D.Warn then
				local d = flat(x - ox, z - oz)
				ox += (x - ox) / d * run * dt
				oz += (z - oz) / d * run * dt
			else
				if untilAt == nil then
					local seconds
					dx, dz, seconds = M.Launch(ox, oz, aim, now)
					near(flat(dx, dz), 1, 1e-6, "a direção do voo é unitária")
					untilAt = now + seconds
				end
				ox += dx * D.Speed * dt
				oz += dz * D.Speed * dt
				local up = if jump and now >= 0.55 and now < 1.25 then 4 else 0
				local what = M.Landed(M.Miss(ox, oz, dx, dz, x, z), up)
				if what == "caught" then
					return "caught"
				end
				result = result or what
				if now >= untilAt then
					return result or "far"
				end
			end
		end
		return "?"
	end
	local straight, dodged, jumped, tried = 0, 0, 0, 0
	for zone = 2, Config.Map.ActiveZones do
		for a = 0, 7 do
			local angle = a / 8 * 2 * math.pi
			for dist = 6, 44, 2 do
				local plain = dive(zone, dist, angle, nil, nil)
				if plain ~= "none" then
					tried += 1
					straight += if plain == "caught" then 1 else 0
					-- desvia para o lado que mais foge da linha dele (o que a pessoa faz ao ver de onde ele vem)
					local side = if math.sin(angle) > 0 then -1 else 1
					dodged += if dive(zone, dist, angle, side, nil) ~= "caught" then 1 else 0
					jumped += if dive(zone, dist, angle, nil, true) ~= "caught" then 1 else 0
				end
			end
		end
	end
	t.check(tried >= 60, ("o bote acontece de vários lugares (%d)"):format(tried))
	t.check(straight >= tried * 0.97, ("quem segue reto é pego (%d de %d)"):format(straight, tried))
	t.check(dodged >= tried * 0.9, ("quem vira 0,6 s depois do aviso escapa (%d de %d)"):format(dodged, tried))
	t.check(jumped >= tried * 0.97, ("quem pula por cima escapa (%d de %d)"):format(jumped, tried))

	-- os descansos
	t.check(M.CanDive(10, 5, 9, 9, D.Fly[1] + 0.05), "tudo certo: pode")
	t.check(not M.CanDive(10, 10 - D.Start + 0.1, 9, 9, D.Fly[1] + 0.05), "começou agora: ainda não")
	t.check(not M.CanDive(10, 5, 11, 9, D.Fly[1] + 0.05), "ele está descansando")
	t.check(not M.CanDive(10, 5, 9, 11, D.Fly[1] + 0.05), "ela tem respiro")
	t.check(not M.CanDive(10, 5, 9, 9, D.Fly[1] - 0.05), "perto demais")
	t.check(not M.CanDive(10, 5, 9, 9, D.Fly[2] + 0.05), "longe demais")
	t.check(not M.CanDive(10, 5, 9, 9, nil), "não alcança")
	-- um golpe por vez: do voo até um instante depois da queda, o cassetete dos outros espera
	t.check(not M.Truce(10, nil, nil), "ninguém se jogou: a briga é a de sempre")
	t.check(not M.Truce(10 + D.Warn - 0.01, 10, 0.5), "no aviso ainda batem")
	t.check(M.Truce(10 + D.Warn, 10, 0.5) and M.Truce(10 + D.Warn + 0.5 + D.Clear - 0.01, 10, 0.5), "no ar e logo depois, não")
	t.check(not M.Truce(10 + D.Warn + 0.5 + D.Clear, 10, 0.5), "passou: voltam a bater")
	t.check(D.Clear <= 0.5 and D.Fly[2] + D.Clear < P.Cooldown, "e nunca segura mais que o descanso de um cassetete")
	t.eq(M.Landed(D.Reach - 0.1, 0), "caught", "no corpo dele: pego")
	t.eq(M.Landed(D.Reach - 0.1, D.Jump + 0.1), "almost", "pulou por cima: quase")
	t.eq(M.Landed(D.Almost - 0.1, 0), "almost", "passou raspando: quase")
	t.eq(M.Landed(D.Almost + 0.1, 0), nil, "longe: nada")

	-- o cerco
	t.eq(M.Lead({}, nil), nil, "ninguém: ninguém persegue")
	t.eq(M.Lead({ { Id = "a", Dist = 20 }, { Id = "b", Dist = 10 } }, nil), "b", "o mais perto persegue")
	t.eq(M.Lead({ { Id = "a", Dist = 12 }, { Id = "b", Dist = 10 } }, "a"), "a", "quem já estava com ela só perde para alguém bem mais perto")
	t.eq(M.Lead({ { Id = "a", Dist = 16 }, { Id = "b", Dist = 10 } }, "a"), "b", "bem mais perto: troca")
	-- os lugares são contados do começo da zona e do meio-fio: a mesma prova vale na rua de qualquer tamanho
	local MAP = Config.Map
	local CURB = MAP.AvenueWidth / 2
	local PARK = CURB - 4.89 -- a vaga da viatura, encostada na sarjeta (builder/police.py)
	local function on(zone: number, x: number): number
		return MAP.AvenueStartX + MAP.ZoneLength * (zone - 1) + x
	end
	local runner = { X = on(3, 100), Z = 6, VX = -15.15, VZ = 0 } -- fugindo para casa no Deserto (zona 3)
	local x, z, how = M.Cut(on(3, 55), -10, runner, 15, 3, 1)
	t.eq(how, "front", "na frente dela: corta o caminho")
	t.check(x < runner.X - 10 and x > on(3, 0), ("o ponto do corte fica na frente dela e na zona (%.0f)"):format(x))
	near(z, runner.Z, 0.5, "na linha em que ela corre")
	t.eq(select(3, M.Cut(on(3, 85), 4, runner, 15, 3, 1)), "brace", "ela está chegando: espera de braços abertos")
	local bx, bz = M.Cut(on(3, 85), 4, runner, 15, 3, 1)
	t.check(bx == on(3, 85) and bz == 4, "parado no lugar")
	local sx, sz, side = M.Cut(on(3, 120), 6, runner, 15, 3, 1)
	t.eq(side, "side", "atrás dela: corre ao lado")
	-- mesmo encostado nela, quem ficou para trás não entra na linha do outro (era assim que os dois corriam juntos)
	t.eq(select(3, M.Cut(on(3, 100 + C.Beside + 1), 6, runner, 15, 3, 1)), "side", "7 studs atrás: ainda ao lado")
	t.eq(select(3, M.Cut(on(3, 102), 12, runner, 15, 3, 1)), "direct", "ombro a ombro: vai nela")
	t.check(sx < runner.X and math.abs(sz - runner.Z) >= C.Side - 0.1, "adiantado e aberto para o lado")
	local other = select(2, M.Cut(on(3, 120), 6, runner, 15, 3, -1))
	t.check((other - runner.Z) * (sz - runner.Z) < 0, "o número dele escolhe o lado quando está bem atrás")
	t.eq(select(3, M.Cut(on(3, 55), -10, { X = on(3, 100), Z = 6, VX = 0, VZ = 0 }, 15, 3, 1)), "direct", "parada: os dois vão nela")
	t.eq(select(3, M.Cut(on(3, 55), -10, { X = on(3, 100), Z = CURB + 22, VX = -15, VZ = 0 }, 15, 3, 1)), "direct", "dentro da loja: vai nela")
	for zone = 2, MAP.ActiveZones do
		local x0 = on(zone, 0)
		for px = 2, MAP.ZoneLength - 2, 14 do
			for _, vx in { -20, 20 } do
				for ox = 2, MAP.ZoneLength - 2, 28 do
					local gx, gz = M.Cut(x0 + ox, 15, { X = x0 + px, Z = -CURB, VX = vx, VZ = 6 }, 15, zone, 1)
					t.check(gx >= x0 and gx <= x0 + MAP.ZoneLength and math.abs(gz) <= C.Street, ("zona %d: o corte fica na rua e na zona (%.0f, %.0f)"):format(zone, gx, gz))
				end
			end
		end
	end
	t.check(C.Street >= CURB + 4, "o cerco também fecha a calçada") -- a rua cresceu? o Cut.Street cresce junto
	local wx, wz = M.Wait(on(3, 100), CURB + 6, 3)
	t.check(wx == on(3, 100) - C.Wait and math.abs(wz) <= V.Lane, "no alarme o segundo espera na rua, do lado da praça")

	-- a viatura
	t.check(not M.WantsCar(V.After - 0.1, false) and M.WantsCar(V.After, false), "perseguição longa chama a viatura")
	t.check(M.WantsCar(V.Rich, true) and not M.WantsCar(V.Rich - 0.1, true), "malote valioso chama antes")
	local fast = R.Speed(MAP.ActiveZones)
	t.check(V.Speed >= 2.5 * fast, "ela passa voando por quem foge, na zona mais rápida")
	t.check(V.Gap / fast >= 1.2, ("quando ela para, quem vem ainda tem tempo de escolher o lado (%.1f s)"):format(V.Gap / fast))
	for zone = 2, MAP.ActiveZones do
		local x0 = on(zone, 0)
		for _, park in { { X = x0 + 60, Z = PARK, Yaw = 90 }, { X = x0 + MAP.ZoneLength - 60, Z = -PARK, Yaw = 270 } } do
			local found = 0
			for px = 20, MAP.ZoneLength - 10, 10 do
				local prey = { X = x0 + px, Z = 8, VX = -(R.Speed(zone) + 0.1), VZ = 0 }
				for _, spot in M.CarSpots(park, prey, zone) do
					found += 1
					t.check(spot.X < prey.X and spot.X > x0, "na frente dela, na mesma zona")
					t.check(math.abs(spot.Z) <= V.Mid, "no meio da pista: sobra passagem dos dois lados")
					local free = CURB - math.abs(spot.Z) - 9.3 * Config.Police.Post.Scale / 2
					t.check(free >= 7, ("sobra pelo menos 7 studs de pista de cada lado, fora a calçada (%.1f)"):format(free))
					local plan = M.CarPlan(park, spot)
					local reach = (prey.X - spot.X) / math.abs(prey.VX)
					t.check(plan.Arrive < reach, ("ela chega antes da pessoa (%.1f s e %.1f s)"):format(plan.Arrive, reach))
				end
			end
			t.check(found >= 6, ("zona %d: há lugar para a viatura (%d)"):format(zone, found))
		end
	end
	local park, spot = { X = on(3, 15), Z = PARK, Yaw = 90 }, { X = on(3, 95), Z = V.Mid, Yaw = 180 }
	for _, goal in { spot, { X = on(3, -45), Z = -V.Mid, Yaw = 0 }, { X = on(3, 17), Z = 0, Yaw = 0 } } do
		local plan = M.CarPlan(park, goal)
		local px, pz, pyaw = M.CarAt(plan, 0)
		t.check(px == park.X and pz == park.Z and pyaw == park.Yaw, "começa na vaga")
		local lastX, lastZ, lastYaw = px, pz, pyaw
		local top = 0
		for i = 1, math.floor(plan.Home / 0.02) + 20 do
			local at = i * 0.02
			local cx, cz, yaw, phase = M.CarAt(plan, at)
			local step = flat(cx - lastX, cz - lastZ)
			top = math.max(top, step / 0.02)
			t.check(math.abs((yaw - lastYaw + 180) % 360 - 180) < 12, ("vira sem pular (%.0f em %.2f s)"):format(yaw - lastYaw, at))
			t.check(math.abs(cz) <= PARK + 0.1, "não sobe na calçada")
			if phase == "stay" then
				t.check(cx == goal.X and cz == goal.Z, "parada no lugar")
			end
			lastX, lastZ, lastYaw = cx, cz, yaw
		end
		t.check(top <= V.Speed * 1.35, ("nunca pula de lugar (%.0f studs/s)"):format(top))
		near(plan.Leave - plan.Arrive, V.Stay, 1e-6, "fica 10 s")
		local hx, hz, hyaw, phase = M.CarAt(plan, plan.Home + 1)
		t.check(hx == park.X and hz == park.Z and hyaw == park.Yaw and phase == "home", "volta para a vaga")
		local ex, ez, eyaw = M.CarAt(plan, plan.Home - 1e-4)
		near(flat(ex - park.X, ez - park.Z), 0, 0.05, "encosta certinho na vaga")
		near(math.abs((eyaw - park.Yaw + 180) % 360 - 180), 0, 0.5, "e virada para o lado certo")
	end

	-- a turma: cada zona com a sua, todos com corpo, e cada momento com o seu desenhinho (ninguém fala com texto)
	local crew = {}
	for zone = 2, MAP.ActiveZones do
		for n = 1, P.PerZone[zone] do
			crew[M.Crew(zone, n)] = true
		end
		if P.PerZone[zone] > 1 then
			t.check(M.Crew(zone, 1) ~= M.Crew(zone, 2), "os dois da mesma zona são diferentes")
		end
	end
	local people = 0
	for who in crew do
		people += 1
		t.check(Config.GuardLook.Kinds[who] ~= nil, who .. ": tem corpo")
	end
	t.check(people >= 5, ("são pelo menos 5 jeitos (%d)"):format(people))
	for _, moment in { "Start", "Chase", "Cut", "Miss", "Caught", "Quit" } do
		t.check(Config.Mood.Icons[P.Moods[moment] or ""] ~= nil, moment .. ": tem desenhinho")
	end
	for _, lang in { "pt", "en" } do
		for key in Strings[lang] do
			t.check(string.match(key, "^POLICE_%u%l+_%u%l+_%d$") == nil, key .. ": policial não fala com texto")
		end
	end
end
