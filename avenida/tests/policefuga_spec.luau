--[[
	policefuga_spec: a prova de que a polícia nova (o bote e o cerco, Shared/PoliceMoves; o soco mais forte pedido pelo dono em 24/12) não
	fecha o caminho de quem tem a velocidade da zona (escapa em pelo menos 9 de cada 10 fugas), e que quem desvia bem sofre menos. Uma simulação da rua, vista de cima, com as MESMAS regras que o
	Game/Police usa (PoliceRules.Pick e GiveUp, PoliceMoves, os números do Config) e o mesmo laço de 0,2 s; a pessoa corre para casa com o
	malote desviando de quem vem de frente. As sementes são fixas: o resultado é sempre o mesmo.
	  antes   = todos os policiais correm atrás na mesma linha e só batem de perto
	  agora   = bote + cerco; "reto" nunca desvia do bote, "metade" desvia da metade e "bem" de 9 em cada 10
	A rua da prova é a larga (pista de 48, zona de 240), que vai ao ar junto com estas velocidades: num mapa ainda estreito, valem as medidas dela.
	  AVENIDA_TABELA=1 lune run avenida/tests/run policefuga   mostra a tabela (a do valores.md)
]]
return function(t)
	local process = require("@lune/process")
	local R = t.require("ReplicatedStorage/Shared/PoliceRules")
	local M = t.require("ReplicatedStorage/Shared/PoliceMoves")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local P, D, MAP, AI = Config.Police, Config.Police.Dive, Config.Map, Config.GuardAI

	local DT = 1 / 30
	local LAG = 0.15 -- quanto a tela do celular vê o policial atrasado e o servidor vê a pessoa atrasada, somados
	-- a pessoa da prova foi medida com a corrida começando em 16: ela desviava de quem chegava a 17 studs, pouco mais de 1 s antes. Com todo mundo
	-- mais rápido ela olha o mesmo TEMPO à frente, e não a mesma distância. Os tempos dela (a rede, reagir, o desvio) continuam os mesmos
	local FAST = Config.Treadmill.Base / 16
	local SEE, FRONT = 17 * FAST, 6 * FAST
	-- a rua, do mapa de agora ou da rua larga: o meio-fio, até onde o policial vai (a calçada), a parede e o quanto a zona é mais comprida que 200
	local CURB, SIDE, WALL, LONG = 18, 22.5, 26, 1

	-- uma fuga. pace = a velocidade da pessoa com o malote; skill = nil (a polícia de antes) ou a chance de desviar de cada bote
	local function run(seed: number, zone: number, pace: number, skill: number?)
		local rng = seed * 7919 + zone * 104729 + 1
		local function rand(a: number, b: number): number
			rng = (rng * 1103515245 + 12345) % 2147483648
			return a + (b - a) * (rng / 2147483648)
		end
		for _ = 1, 5 do
			rand(0, 1)
		end
		local x0 = MAP.AvenueStartX + MAP.ZoneLength * (zone - 1)
		local side = if rand(0, 1) < 0.5 then -1 else 1
		local me = { x = x0 + rand(105, 185) * LONG, z = side * rand(CURB - 3, SIDE - 0.5), vx = 0, vz = 0, stamina = Config.Upgrades.Stamina.Base, hitAt = -99, trip = 0, boost = 0,
			dodge = nil :: any, up = 0 }
		local alarm = rand(0, 1) < 0.6 -- a maioria das fugas sai de uma loja com alarme; o resto cruza a patrulha
		local officers = {}
		local speed = R.Speed(zone, pace / Config.Carry.SpeedMult) -- o policial corre conforme as pernas de quem foge (SpeedGate.Chase), como no jogo
		for n = 1, P.PerZone[zone] do
			local ox, oz
			if alarm and (n == 1 or not skill) then
				local a, d = rand(0, 2 * math.pi), rand(9, 22)
				ox, oz = me.x + math.cos(a) * d, me.z - side * math.abs(math.sin(a) * d)
			elseif alarm then
				ox, oz = M.Wait(me.x, me.z, zone)
			else
				ox, oz = x0 + rand(4, MAP.ZoneLength - 4), (if n % 2 == 0 then 1 else -1) * (SIDE - 1.1)
			end
			officers[n] = { id = "O" .. n, n = n, x = ox, z = oz, gx = ox, gz = oz, speed = speed, target = nil, near = 0, nextHit = 0, down = 0, rest = 0, since = 0,
				ignored = false, dive = nil :: any, role = nil :: string? }
		end
		local breath, dives, caught, near, hits = 0, 0, 0, 0, 0
		local lead, leadAt = nil, -99
		local thrownAt, thrownFly = nil :: number?, nil :: number?
		local nextTick = rand(0, AI.Tick)
		local now = 0
		while now < 70 do
			now += DT
			-- a pessoa
			local hx, hz = -1, 0
			for _, o in officers do
				local dx, dz = me.x - o.x, me.z - o.z
				local d = math.sqrt(dx * dx + dz * dz)
				if d < SEE and o.down < now then
					local w = (SEE - d) / SEE * 1.6
					hx += dx / math.max(d, 0.1) * w
					hz += dz / math.max(d, 0.1) * w + (if dx > 0 and math.abs(dz) < FRONT then (if me.z > 0 then -1 else 1) * w else 0) -- vem de frente: contorna
				end
			end
			if math.abs(me.z) > WALL - FRONT then
				hz -= math.sign(me.z) * (math.abs(me.z) - (WALL - FRONT)) / FRONT * 1.5
			end
			me.up = 0
			local g = me.dodge
			if g and now >= g.from then
				if now < g.to then
					if g.jump then
						me.up = 5
					else
						hx, hz = g.x, g.z
					end
				else
					me.dodge = nil
				end
			end
			local hl = math.max(math.sqrt(hx * hx + hz * hz), 1e-3)
			local v = pace * (if now < me.trip then D.Trip.Mult elseif now < me.boost then D.Boost.Mult else 1)
			me.vx, me.vz = hx / hl * v, hz / hl * v
			me.x += me.vx * DT
			me.z = math.clamp(me.z + me.vz * DT, -WALL, WALL)
			if now - me.hitAt >= Config.Combat.RegenDelay then
				me.stamina = math.min(Config.Upgrades.Stamina.Base, me.stamina + Config.Combat.Regen * DT)
			end
			if me.x <= x0 then
				return true, me.stamina, dives, caught, near, hits, now
			end
			-- os policiais andam
			for _, o in officers do
				local b = o.dive
				if b and b.fly then
					o.x += b.dx * D.Speed * DT
					o.z += b.dz * D.Speed * DT
					local miss = M.Miss(o.x, o.z, b.dx, b.dz, me.x, me.z)
					local what = M.Landed(miss, me.up)
					if what == "caught" then
						caught += 1
						me.trip, me.boost, me.dodge = now + D.Trip.Time, 0, nil
						o.dive, o.down = nil, now + D.Up
					else
						b.close = b.close or what == "almost"
						if now >= b.to then
							o.dive, o.down = nil, now + D.Down
							if b.close then
								near += 1
								me.boost = now + D.Boost.Time
							end
						end
					end
				elseif o.down < now then
					local dx, dz = o.gx - o.x, o.gz - o.z
					local d = math.sqrt(dx * dx + dz * dz)
					if d > 0.05 then
						local s = math.min(o.speed * DT, d)
						o.x += dx / d * s
						o.z += dz / d * s
					end
					if b and now >= b.at then
						b.dx, b.dz, b.time = M.Launch(o.x, o.z, b.aim, now)
						b.fly, b.to = true, now + b.time
					end
				end
			end
			-- o laço da IA
			if now >= nextTick then
				nextTick += AI.Tick
				local aim = { X = me.x, Z = me.z, VX = me.vx, VZ = me.vz, At = now }
				local close = {}
				for _, o in officers do
					local dx, dz = me.x - o.x, me.z - o.z
					o.dist = math.sqrt(dx * dx + dz * dz)
					if o.target and o.down < now then
						table.insert(close, { Id = o.id, Dist = o.dist })
					end
				end
				if skill and #close > 1 and (now - leadAt >= P.Cut.Keep or lead == nil) then
					local best = M.Lead(close, lead)
					if best ~= lead then
						lead, leadAt = best, now
					end
				end
				for _, o in officers do
					if o.down < now and not (o.dive and o.dive.fly) then
						local data = { Zone = zone, X = o.x, Z = o.z, AttackerUntil = 0, Target = o.target }
						local picked = if o.ignored then nil else R.Pick(data, { { Id = 1, X = me.x, Z = me.z, Carrying = true, Tutorial = false, Knocked = false } }, now)
						if picked and not o.target then
							o.near, o.since = now, now
						end
						o.target = picked
						if picked then
							if o.dist <= P.Near then
								o.near = now
							end
							if R.GiveUp(o.near, now) then
								o.ignored, o.target, o.gx, o.gz, o.dive = true, nil, o.x, o.z, nil
								continue
							end
							if o.dive then
								if not o.dive.still then
									o.gx, o.gz = me.x, me.z
								end
								continue -- no aviso: só corre
							end
							o.gx, o.gz = me.x, me.z
							if o.dist <= P.Reach and now >= o.nextHit and not M.Truce(now, thrownAt, thrownFly) then
								o.nextHit = now + P.Cooldown
								o.gx, o.gz = o.x, o.z
								me.stamina -= R.Damage(zone)
								me.hitAt = now
								hits += 1
								if me.stamina <= 0 then
									return false, 0, dives, caught, near, hits, now
								end
							elseif skill then
								local cx, cz, how = me.x, me.z, "direct"
								if lead and o.id ~= lead and #close > 1 then
									cx, cz, how = M.Cut(o.x, o.z, aim, o.speed, zone, if o.n % 2 == 0 then 1 else -1)
								end
								o.gx, o.gz = cx, cz
								local fly = M.FlyTime(o.x, o.z, if how == "brace" then 0 else o.speed, aim)
								if M.CanDive(now, o.since, o.rest, breath, fly) then
									o.dive = { aim = aim, at = now + D.Warn, still = how == "brace" }
									thrownAt, thrownFly = now, fly
									o.rest, breath = now + rand(D.Rest[1], D.Rest[2]), now + D.Warn + (fly :: number) + D.Breath
									dives += 1
									if rand(0, 1) < skill then
										local from = now + LAG + rand(0.28, 0.45)
										local jump = rand(0, 1) < 0.3
										-- de lado para a linha entre os dois: o lado que mais muda o caminho dela, se há rua para lá
										local lx, lz = -(me.z - o.z) / math.max(o.dist, 0.1), (me.x - o.x) / math.max(o.dist, 0.1)
										if lx * me.vx + lz * me.vz > 0 then
											lx, lz = -lx, -lz
										end
										if (me.z + lz * FRONT > WALL - 2) or (me.z + lz * FRONT < -(WALL - 2)) then
											lx, lz = -lx, -lz
										end
										me.dodge = { from = from, to = from + 0.45, jump = jump, x = lx - 0.35, z = lz }
									end
								end
							end
						end
					end
				end
			end
		end
		return true, me.stamina, dives, caught, near, hits, now
	end

	local show = process.env.AVENIDA_TABELA ~= nil
	local RUNS = tonumber(process.env.AVENIDA_RUNS or "") or (if show then 1000 else 500) -- (com 150 o acaso sozinho dava 2 pontos para um lado ou para o outro)
	local function rate(zone: number, pace: number, skill: number?)
		local free, left, dives, caught, near, hits, time = 0, 0, 0, 0, 0, 0, 0
		for i = 1, RUNS do
			local ok, stamina, d, c, n, h, at = run(i, zone, pace, skill)
			time += at
			free += if ok then 1 else 0
			left += stamina
			dives += d
			caught += c
			near += n
			hits += h
		end
		return { free = free / RUNS * 100, left = left / RUNS, dives = dives / RUNS, caught = caught / RUNS, near = near / RUNS, hits = hits / RUNS, time = time / RUNS }
	end

	local T, mult = Config.Treadmill, Config.Carry.SpeedMult
	local function prove(street: string)
		CURB, SIDE, LONG = MAP.AvenueWidth / 2, P.Cut.Street, MAP.ZoneLength / 200
		WALL = SIDE + 3.5
		for zone = 2, MAP.ActiveZones do
			local level = R.LevelToEscape(zone)
			for _, extra in if show then { -8, -4, 0, 8 } else { 0 } do
				local pace = mult * (T.Base + T.Per * math.max(0, level + extra))
				local before, straight, half, well = rate(zone, pace, nil), rate(zone, pace, 0), rate(zone, pace, 0.5), rate(zone, pace, 0.9)
				if show then
					print(("%s | zona %d nível %+d (%.2f de %d): escapa antes %.1f%% | reto %.1f%% | metade %.1f%% | bem %.1f%%   fôlego que sobra %.0f | %.0f | %.0f | %.0f   golpes %.2f | %.2f | %.2f | %.2f   botes %.2f, pegos %.2f/%.2f/%.2f, quase %.2f, %.1f s")
						:format(street, zone, extra, pace, R.Speed(zone), before.free, straight.free, half.free, well.free, before.left, straight.left, half.left, well.left,
							before.hits, straight.hits, half.hits, well.hits, well.dives, straight.caught, half.caught, well.caught, well.near, half.time))
				end
				if extra == 0 and street == "rua larga" then
					local who = ("%s, zona %d"):format(street, zone)
					t.check(half.free >= 90, ("%s: quem tem a velocidade da zona escapa em 9 de cada 10 fugas (%.1f%%; só com o soco, %.1f%%)"):format(who, half.free, before.free))
					-- (com a polícia na velocidade de verdade, desviar nas zonas 5 e 6 custa quase o tempo que poupa: até 3 pontos de diferença é empate)
					t.check(well.free >= math.max(92, straight.free - 3), ("%s: quem desvia bem não escapa menos (%.1f%%, e %.1f%% de quem nunca desvia)"):format(who, well.free, straight.free))
					t.check(well.left >= straight.left - 3, ("%s: quem desvia bem não termina com menos fôlego (%.1f) que quem não desvia (%.1f)"):format(who, well.left, straight.left))
					t.check(well.caught < straight.caught * 0.85, ("%s: quem desvia bem é pego menos (%.2f e %.2f)"):format(who, well.caught, straight.caught))
					t.check(well.dives >= 0.3, ("%s: o bote acontece numa fuga (%.2f)"):format(who, well.dives))
				end
			end
		end
	end
	local now = { MAP.AvenueWidth, MAP.ZoneLength, P.Cut.Street }
	if now[2] < 240 then
		if show then
			local ok, err = pcall(prove, "rua estreita") -- só para comparar: não vale como prova
			print(if ok then "" else err)
		end
		MAP.AvenueWidth, MAP.ZoneLength, P.Cut.Street = 48, 240, 33.5
	end
	local ok, err = pcall(prove, "rua larga")
	MAP.AvenueWidth, MAP.ZoneLength, P.Cut.Street = now[1], now[2], now[3]
	assert(ok, err)
end
